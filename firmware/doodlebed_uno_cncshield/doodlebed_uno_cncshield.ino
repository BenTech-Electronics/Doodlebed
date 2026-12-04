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
const int SR1     = 11;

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
float MAX_SPEED   = 60.0;    // mm/s
float START_SPEED = 8.0;     // mm/s, speed a move may start/stop at instantly
float ACCEL       = 1000.0;  // mm/s^2
const int STEP_PULSE_US = 4;
const unsigned long IDLE_OFF_MS = 30000;   // release motors after this long idle

const int SERVO_MIN_US = 544;
const int SERVO_MAX_US = 2400;
const unsigned int PERIOD_US = 20000;

// Absolute position, so rounding never accumulates between moves.
long pos_units_x = 0, pos_units_y = 0;   // commanded, protocol units
long pos_ustep_x = 0, pos_ustep_y = 0;   // actual, microsteps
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

void moveby(long ux, long uy){
  pos_units_x += ux;
  pos_units_y += uy;
  long tx = lround(pos_units_x * MM_PER_UNIT * USTEP_PER_MM_X);
  long ty = lround(pos_units_y * MM_PER_UNIT * USTEP_PER_MM_Y);
  long dx = tx - pos_ustep_x;
  long dy = ty - pos_ustep_y;
  pos_ustep_x = tx;
  pos_ustep_y = ty;
  if (dx == 0 && dy == 0) return;

  motors(true);
  digitalWrite(X_DIR,  ((dx > 0) != X_INVERT)  ? HIGH : LOW);
  digitalWrite(YA_DIR, ((dy > 0) != YA_INVERT) ? HIGH : LOW);
  digitalWrite(YB_DIR, ((dy > 0) != YB_INVERT) ? HIGH : LOW);
  delayMicroseconds(20);

  long ax = labs(dx), ay = labs(dy);
  long n = ax > ay ? ax : ay;                  // steps on the dominant axis
  float mmx = ax / USTEP_PER_MM_X, mmy = ay / USTEP_PER_MM_Y;
  float len = sqrt(mmx * mmx + mmy * mmy);     // path length, mm
  float mm_per_tick = len / n;
  float us_mm = mm_per_tick * 1e6;

  long ex = n / 2, ey = n / 2;                 // Bresenham error terms
  for (long i = 0; i < n; i++){
    // trapezoid: limited by distance from the start and distance to the end
    long edge = i < n - 1 - i ? i : n - 1 - i;
    float v = sqrt(START_SPEED * START_SPEED + 2.0 * ACCEL * edge * mm_per_tick);
    if (v > MAX_SPEED) v = MAX_SPEED;

    ex -= ax; if (ex < 0){ ex += n; pulse(X_STEP); }
    ey -= ay; if (ey < 0){ ey += n; pulse(YA_STEP); pulse(YB_STEP); }

    wait_us((unsigned long)(us_mm / v));
  }
  last_move_ms = millis();
}

// Soft pen landing: the servo glides to the new angle over the first SERVO_RAMP of its
// 25 pulses (20 ms each) instead of jumping there, so the pen is set down on the paper
// rather than dropped. A pen move takes 0.5 s either way. 0 = jump, as before.
const int SERVO_RAMP = 12;
int sr_last_us = 0;                            // where the servo is now; 0 = not known yet

void sr_write(int pin, int ang){
  long to = map(ang, 0, 180, SERVO_MIN_US, SERVO_MAX_US);
  long from = sr_last_us ? sr_last_us : to;
  (void)pin;
  for (int i = 0; i < 25; i++){
    unsigned int n = i < SERVO_RAMP ? from + (to - from) * (i + 1) / SERVO_RAMP : to;
    for (int p : SERVO_PINS) digitalWrite(p, HIGH);
    delayMicroseconds(n);
    for (int p : SERVO_PINS) digitalWrite(p, LOW);
    wait_us(PERIOD_US - n);
  }
  sr_last_us = to;
}

const char* parse_run(char* buffer){
  if (buffer[0] == 'l'){
    char *comma = strchr(buffer, ',');
    if (comma != NULL){
      *comma = '\0';
      long x = atol(buffer + 1);
      long y = atol(comma + 1);
      moveby(x, y);
      return "OK";
    }
  }else if (buffer[0] == 'Z'){
    int z = atoi(buffer + 1);
    sr_write(SR1, z);
    return "OK";
  }
  return "ERR";
}

const int BUFFER_SIZE = 48;
char buffer[BUFFER_SIZE];
int bufidx = 0;

void setup() {
  Serial.begin(115200);
  pinMode(EN_PIN, OUTPUT);
  digitalWrite(EN_PIN, HIGH);
  const int outs[] = {X_STEP, X_DIR, YA_STEP, YA_DIR, YB_STEP, YB_DIR, 11, 12, 13};
  for (unsigned int i = 0; i < sizeof(outs) / sizeof(outs[0]); i++) pinMode(outs[i], OUTPUT);
  sr_write(SR1, 150);
}

void loop() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n') {
      buffer[bufidx] = '\0';
      Serial.print(parse_run(buffer));
      Serial.print("\n");
      bufidx = 0;
    }
    else if (c != '\r') {
      if (bufidx < BUFFER_SIZE - 1) {
        buffer[bufidx++] = c;
      } else {
        bufidx = 0;
      }
    }
  }
  if (motors_on && millis() - last_move_ms > IDLE_OFF_MS) motors(false);
}
