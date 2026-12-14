// Doodlebed firmware for an Arduino Uno with a CNC Shield V3 and step/dir drivers
// (TMC2209, A4988 or DRV8825 stepsticks) on NEMA 14 / NEMA 17 motors.
//
// USB serial only, 115200 baud. Commands are described in docs/protocol.md:
// one unit in an `l` command is 1/512 of a turn of a 20-tooth pinion (0.092 mm).
//
// Shield sockets:  X = X motor,  Y = right Y motor,  Z = left Y motor.
// Pen servo: signal on the "Z+" / "Z-" end-stop pin, plus 5V and GND.
// Motor power: 12 V into the shield's blue screw terminal.

#include <math.h>

// ---------------------------------------------------------------- wiring
const int X_STEP  = 2,  X_DIR  = 5;   // socket X
const int YA_STEP = 3,  YA_DIR = 6;   // socket Y
const int YB_STEP = 4,  YB_DIR = 7;   // socket Z
const int EN_PIN  = 8;                // all drivers, active low
// Pen servo signal. The Z end-stop pin is D11 on CNC Shield V3.0 and D12 on later
// versions, so the signal is sent on both; D13 (the Uno's "L" lamp) flickers along as a check.
const int SERVO_PINS[] = {11, 12, 13};

// The two Y motors face each other, so by default they turn opposite ways.
const bool X_INVERT  = true;          // flip if an axis runs backwards (true: this machine drew mirrored without it)
const bool YA_INVERT = false;
const bool YB_INVERT = true;

// --------------------------------------------------------------- mechanics
// Microstepping is set by the jumpers under each driver. With no jumpers a
// TMC2209 runs at 1/8 (an A4988 or DRV8825 at full steps: set 1 here).
const float MICROSTEPS     = 8;
const float FULL_STEPS     = 200;                  // 1.8 degree motor
#define Y_PINION_TEETH 48                          // 48 for the NEMA 17 parts, 40 for NEMA 14
const float MM_PER_REV_X   = 20 * 0.75 * M_PI;     // 20T module 0.75 pinion
const float MM_PER_REV_Y   = Y_PINION_TEETH * 0.75 * M_PI;
const float MM_PER_UNIT    = MM_PER_REV_X / 512.0; // protocol unit, 0.092 mm
const float USTEP_PER_MM_X = FULL_STEPS * MICROSTEPS / MM_PER_REV_X;
const float USTEP_PER_MM_Y = FULL_STEPS * MICROSTEPS / MM_PER_REV_Y;

// ------------------------------------------------------------------ motion
float MAX_SPEED   = 60.0;    // mm/s, top speed until the app asks for another with the F command
float START_SPEED = 8.0;     // mm/s, speed the machine may start or stop at instantly; also sets how
                             // fast it takes corners (see queue_move)
float ACCEL       = 1000.0;  // mm/s^2, also the most sideways pull allowed in a curve
const float SPEED_LIMIT = 120.0;           // the F command cannot ask for more than this
const int STEP_PULSE_US = 4;
const unsigned long IDLE_OFF_MS = 30000;   // release motors after this long idle

const int SERVO_MIN_US = 544;
const int SERVO_MAX_US = 2400;
const unsigned int PERIOD_US = 20000;

// Absolute position, so rounding never accumulates between moves.
long pos_units_x = 0, pos_units_y = 0;   // commanded, protocol units
long pos_ustep_x = 0, pos_ustep_y = 0;   // commanded, microsteps
unsigned long last_move_ms = 0;
bool motors_on = false;

void motors(bool on){
  digitalWrite(EN_PIN, on ? LOW : HIGH);
  if (on && !motors_on) delay(5);
  motors_on = on;
}

inline void pulse(int pin){
  digitalWrite(pin, HIGH);
  delayMicroseconds(STEP_PULSE_US);
  digitalWrite(pin, LOW);
}

// delayMicroseconds() is only accurate up to about 16 ms on an Uno
void wait_us(unsigned long us){
  if (us > 16000){
    delay(us / 1000);
    us %= 1000;
  }
  if (us > 3) delayMicroseconds((unsigned int)us);
}

// ------------------------------------------------------------- move queue
// Moves wait in a short queue, and the plotter answers OK as soon as a move is in it.
// Knowing the next few moves lets it keep its speed through gentle corners instead of
// stopping at the end of every line. Speeds are kept squared (e = v * v), because then
// accelerating over a distance d is a plain addition: e += 2 * ACCEL * d.
struct Move {
  long dx, dy;        // microsteps
  float len;          // mm
  float ux, uy;       // direction, length 1
  float e_max;        // top speed of this move, squared
  float e_in;         // highest speed, squared, at which this move may be entered
};
const byte QSIZE = 8;
Move q[QSIZE];
byte q_head = 0, q_count = 0;          // q[q_head] is the move being made
// The queue is only filled this far ahead of the pen, so that Stop and Pause in the app
// still act quickly. It is more than the distance needed to brake from top speed.
const float LOOK_AHEAD_MM = 10.0;
float head_left = 0;                   // mm still to go in the move being made
float queued_mm = 0;                   // total length of the moves waiting behind it
float speed_now = MAX_SPEED;           // top speed given to new moves
float cur_e = 0;                       // present speed, squared

// Add a move to the queue. Returns false if it is too short to make a step.
bool queue_move(long ux, long uy){
  pos_units_x += ux;
  pos_units_y += uy;
  long tx = lround(pos_units_x * MM_PER_UNIT * USTEP_PER_MM_X);
  long ty = lround(pos_units_y * MM_PER_UNIT * USTEP_PER_MM_Y);
  long dx = tx - pos_ustep_x;
  long dy = ty - pos_ustep_y;
  pos_ustep_x = tx;
  pos_ustep_y = ty;
  if (dx == 0 && dy == 0) return false;

  Move &m = q[(q_head + q_count) % QSIZE];
  float mmx = dx / USTEP_PER_MM_X, mmy = dy / USTEP_PER_MM_Y;
  m.dx = dx; m.dy = dy;
  m.len = sqrt(mmx * mmx + mmy * mmy);
  m.ux = mmx / m.len; m.uy = mmy / m.len;
  m.e_max = speed_now * speed_now;

  // Corner speed: how fast the machine may be going where the move before meets this one.
  // Two rules, the slower one counts, and it is never less than START_SPEED:
  //  - Turning by an angle t at speed v changes the velocity at once by 2 * v * sin(t / 2).
  //    That jump is kept to START_SPEED, the same jump as starting from rest.
  //  - A curve drawn as many short lines is a string of small corners. Its radius is about
  //    (line length) / (2 * sin(t / 2)), and v * v / radius is kept to ACCEL.
  const float e_start = START_SPEED * START_SPEED;
  float e_in = e_start;
  if (q_count){
    Move &prev = q[(q_head + q_count - 1) % QSIZE];
    float s2 = (1.0 - (prev.ux * m.ux + prev.uy * m.uy)) * 0.5;      // sin(t / 2), squared
    if (s2 < 0.00001) e_in = m.e_max;                                // straight on
    else {
      e_in = e_start / (4.0 * s2);
      float e_curve = ACCEL * (prev.len < m.len ? prev.len : m.len) / (2.0 * sqrt(s2));
      if (e_curve < e_in) e_in = e_curve;
      if (e_in < e_start) e_in = e_start;
    }
    if (e_in > m.e_max) e_in = m.e_max;
    if (e_in > prev.e_max) e_in = prev.e_max;
  }
  m.e_in = e_in;
  if (q_count) queued_mm += m.len; else head_left = m.len;
  q_count++;
  return true;
}

// The speed, squared, at which the move being made may end: the fastest from which the
// machine can still take every corner in the queue and stop at the end of the last move.
float exit_speed(){
  float e = START_SPEED * START_SPEED;
  for (byte k = q_count; k-- > 1; ){
    Move &m = q[(q_head + k) % QSIZE];
    e += 2.0 * ACCEL * m.len;
    if (e > m.e_max) e = m.e_max;
    if (e > m.e_in) e = m.e_in;
  }
  return e;
}

void poll_serial();

// Make the move at the head of the queue, reading the serial port between steps.
void run_move(){
  Move &m = q[q_head];
  motors(true);
  digitalWrite(X_DIR,  ((m.dx > 0) != X_INVERT)  ? HIGH : LOW);
  digitalWrite(YA_DIR, ((m.dy > 0) != YA_INVERT) ? HIGH : LOW);
  digitalWrite(YB_DIR, ((m.dy > 0) != YB_INVERT) ? HIGH : LOW);
  delayMicroseconds(20);

  long ax = labs(m.dx), ay = labs(m.dy);
  long n = ax > ay ? ax : ay;                  // steps on the dominant axis
  float mm_per_tick = m.len / n;
  float us_mm = mm_per_tick * 1e6;
  float gain = 2.0 * ACCEL * mm_per_tick;      // what one step of acceleration adds to e
  const float e_start = START_SPEED * START_SPEED;

  float e_out = exit_speed();
  byte seen = q_count;
  long ex = n / 2, ey = n / 2;                 // Bresenham error terms
  float e_timed = 0;                           // the speed that `wait` was worked out for
  unsigned long wait = 0;                      // microseconds between steps
  unsigned long t = micros();
  for (long i = 0; i < n; i++){
    if (q_count != seen){                      // a new move arrived: we may be allowed to end faster
      e_out = exit_speed();
      seen = q_count;
    }
    float left = n - 1 - i;                    // steps still to go after this one
    head_left = mm_per_tick * left;
    float e = cur_e + gain;                    // speed up ...
    float brake = e_out + gain * left;         // ... but never past what still lets us slow to e_out
    if (e > m.e_max) e = m.e_max;
    if (e > brake) e = brake;
    if (e < e_start) e = e_start;
    cur_e = e;

    ex -= ax; if (ex < 0){ ex += n; pulse(X_STEP); }
    ey -= ay; if (ey < 0){ ey += n; pulse(YA_STEP); pulse(YB_STEP); }

    if (e != e_timed){ wait = (unsigned long)(us_mm / sqrt(e)); e_timed = e; }
    t += wait;                                 // when the next step is due
    do poll_serial(); while ((long)(micros() - t) < 0);
    if ((long)(micros() - t) > 150) t = micros();   // fell behind while reading a command: do not rush to catch up
  }
  q_head = (q_head + 1) % QSIZE;
  q_count--;
  if (q_count > 1){ head_left = q[q_head].len; queued_mm -= head_left; }
  else { head_left = q_count ? q[q_head].len : 0; queued_mm = 0; }      // nothing behind it: clears rounding too
  last_move_ms = millis();
}

// -------------------------------------------------------------- pen servo
// The servo gets its signal all the time, from a timer, so it holds the pen up firmly while the
// machine travels and goes on lifting during the first moments of a travel move.
// A pen move takes as long as the swing needs, so a small pen lift is a quick one.
//  - Lowering is gentle: the servo glides to the new angle at DOWN_MS_PER_DEG, so the pen is
//    set down on the paper rather than dropped, then gets DOWN_SETTLE_MS to come to rest.
//  - Lifting is quick: the servo jumps to the new angle and gets UP_MS_PER_DEG to arrive.
// With a swing of 20 degrees that is about 0.12 s down and 0.12 s up; with 60 degrees, 0.22 and 0.24.
// If lines start faint, raise DOWN_SETTLE_MS. If the pen drags as it leaves a line, raise UP_SETTLE_MS.
const bool PEN_UP_IS_HIGHER = true;            // true: the larger angle is pen up (app default: up 110, down 90)
const float DOWN_MS_PER_DEG = 2.7;             // 0 = jump down too, as servos normally do
const int   DOWN_SETTLE_MS  = 60;
const float UP_MS_PER_DEG   = 3.0;
const int   UP_SETTLE_MS    = 60;
int sr_last_us = 0;                            // where the servo is now; 0 = not known yet

// Timer 1 counts half microseconds and starts a servo pulse every 20 ms.
ISR(TIMER1_COMPA_vect){ for (int p : SERVO_PINS) digitalWrite(p, HIGH); }
ISR(TIMER1_COMPB_vect){ for (int p : SERVO_PINS) digitalWrite(p, LOW); }

void sr_pulse(unsigned int us){                // pulse length from the next pulse on
  noInterrupts();
  OCR1B = us * 2;
  interrupts();
}

void sr_begin(unsigned int us){
  TCCR1A = 0;
  TCCR1B = _BV(WGM12) | _BV(CS11);             // count to OCR1A, 0.5 us per count
  OCR1A = PERIOD_US * 2 - 1;
  OCR1B = us * 2;
  TCNT1 = 0;
  TIMSK1 = _BV(OCIE1A) | _BV(OCIE1B);
}

void sr_write(int ang){
  long to = map(constrain(ang, 0, 180), 0, 180, SERVO_MIN_US, SERVO_MAX_US);
  if (!sr_last_us){                            // first move: it may be a long one
    sr_begin(to);
    delay(500);
    sr_last_us = to;
    return;
  }
  long from = sr_last_us;
  float deg = labs(to - from) * 180.0 / (SERVO_MAX_US - SERVO_MIN_US);
  bool lifting = (to > from) == PEN_UP_IS_HIGHER;
  if (lifting){
    sr_pulse(to);
    delay((unsigned long)(deg * UP_MS_PER_DEG) + UP_SETTLE_MS);
  } else {
    int ramp = (int)ceil(deg * DOWN_MS_PER_DEG / 20.0);                      // 20 ms steps spent gliding
    for (int i = 0; i < ramp; i++){ sr_pulse(from + (to - from) * (i + 1) / ramp); delay(20); }
    sr_pulse(to);
    delay(DOWN_SETTLE_MS);
  }
  sr_last_us = to;
}

// ---------------------------------------------------------------- commands
const int BUFFER_SIZE = 48;
char buffer[BUFFER_SIZE];
int bufidx = 0;
bool line_ready = false;                       // a whole command is in the buffer, not yet answered

void reply(const char* r){
  Serial.print(r);
  Serial.print("\n");
  line_ready = false;
}

// Act on the command in the buffer, if it can be done now. A move needs room in the queue.
// A pen move, or anything else, waits until the queued moves are finished. So does a move
// of no length: `l0,0` is how the app asks "tell me when you have stopped".
void try_line(){
  char c = buffer[0];
  if (c == 'l'){
    char *comma = strchr(buffer, ',');
    if (comma == NULL){ reply("ERR"); return; }
    long dx = atol(buffer + 1), dy = atol(comma + 1);
    if (dx == 0 && dy == 0){
      if (q_count == 0) reply("OK");
      return;
    }
    if (q_count >= QSIZE || (q_count && head_left + queued_mm > LOOK_AHEAD_MM)) return;
    queue_move(dx, dy);
    reply("OK");
  }else if (c == 'F'){                          // top speed for the moves that follow, mm/s
    long v = atol(buffer + 1);
    speed_now = v < 5 ? 5 : v > SPEED_LIMIT ? SPEED_LIMIT : v;
    reply("OK");
  }else{
    if (q_count) return;
    if (c == 'Z'){
      sr_write(atoi(buffer + 1));
      reply("OK");
    }else if (c == 'A'){                        // acceleration, mm/s^2
      long a = atol(buffer + 1);
      ACCEL = a < 50 ? 50 : a > 5000 ? 5000 : a;
      reply("OK");
    }else reply("ERR");
  }
}

// Read at most one character. Called all the time, also between the steps of a move.
void poll_serial(){
  if (line_ready){ try_line(); return; }
  if (!Serial.available()) return;
  char c = Serial.read();
  if (c == '\n'){
    buffer[bufidx] = '\0';
    bufidx = 0;
    line_ready = true;
    try_line();
  }else if (c != '\r'){
    if (bufidx < BUFFER_SIZE - 1) buffer[bufidx++] = c;
    else bufidx = 0;
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(EN_PIN, OUTPUT);
  digitalWrite(EN_PIN, HIGH);
  const int outs[] = {X_STEP, X_DIR, YA_STEP, YA_DIR, YB_STEP, YB_DIR, 11, 12, 13};
  for (unsigned int i = 0; i < sizeof(outs) / sizeof(outs[0]); i++) pinMode(outs[i], OUTPUT);
  sr_write(150);
}

void loop() {
  poll_serial();
  if (q_count) run_move();
  else {
    cur_e = 0;                                  // at rest
    if (motors_on && millis() - last_move_ms > IDLE_OFF_MS) motors(false);
  }
}
