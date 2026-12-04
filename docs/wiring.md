# Wiring

This page covers the tested controller: an Arduino Uno with a CNC Shield V3. For the ESP32 boards see [electronics/README.md](../electronics/README.md).

**Always switch the 12 V supply off before you plug or unplug a motor or a driver.** Pulling a motor plug with the power on can destroy the driver.

## 1. Shield onto the Uno

Press the CNC shield onto the Uno. All the pins must go into the sockets, with none bent outward.

## 2. Drivers

The shield has four driver sockets: X, Y, Z and A. Doodlebed uses three and leaves A empty.

- Fit a driver in **X**, **Y** and **Z**.
- Orientation matters. The driver's `EN` pin goes to the corner of the socket marked `EN` on the shield. Check the pin names printed on the underside of the driver. A driver fitted the wrong way round is destroyed when 12 V is applied.
- Leave the three small jumper positions under each driver empty. With no jumpers a TMC2208 or TMC2209 runs at 1/8 microstepping, which is what the firmware expects.
- With an A4988 or DRV8825, no jumpers means full steps. Either fit the jumpers for the microstepping you want, or leave them out, and set `MICROSTEPS` in the sketch to match.
- On some shields the extra pins of a TMC2209 touch a capacitor. A TMC2208 does not have them and fits.

## 3. Motors

| Shield socket | Motor |
|---|---|
| X | The X motor, on the back of the beam |
| Y | The right-hand Y motor, seen from the front |
| Z | The left-hand Y motor |

Each motor plugs onto the four pins next to its driver. The plug fits either way round; turning it round reverses the motor.

The two Y motors face each other, so they must turn in opposite directions to move the bed the same way. The firmware already does this. If the bed twists instead of sliding, one Y motor is running the wrong way: turn that plug round, or change `YA_INVERT` or `YB_INVERT` in the sketch.

## 4. Pen servo

![Servo wiring on the CNC shield](images/cnc-shield-servo-wiring.png)

The servo has three wires, and they go to three different places on the shield, so the servo's 3-pin plug cannot be pushed on as it is. Use three jumper wires, or pull the pins out of the plug housing.

| Servo wire | Goes to |
|---|---|
| Orange or yellow, signal | The **Z+** pin of the end-stop block (white row) |
| Red, 5 V | A **5V** pin |
| Brown or black, ground | The black **GND** pin directly below Z+ |

The Z end-stop pin is Arduino pin D11 on shield version 3.0 and D12 on later versions. The firmware sends the servo signal on both, so either version works.

## 5. Power

- **12 V** goes into the shield's blue screw terminal. Check the `+` and `-` marks.
- **USB** goes from the computer to the Uno.

Both are needed. The 12 V supply only feeds the motors; it does not power the Uno. Without USB the Uno's light stays off.

## 6. Set the motor current

Each driver has a small trimmer that sets the motor current. Start low: turn it down, then up a little at a time until the motors move the bed and the pen carriage without missing steps. Motors that are only warm after ten minutes are set about right. Motors too hot to touch have too much current.

## 7. First test

1. Load the firmware: [firmware.md](firmware.md).
2. Open the app and connect: [using-the-app.md](using-the-app.md).
3. Under **Move by hand**, press **X+**. The pen should move to the right. Press **Y+**. The bed should slide so that the pen ends up further down the paper, away from the top edge.
4. Press **Pen down** and **Pen up**.

Then plot a word from the **Text** tab. If it comes out mirrored or upside down, a direction is wrong: tick **Reverse X** or **Reverse Y** under Machine settings in the app, or change `X_INVERT`, `YA_INVERT` and `YB_INVERT` in the sketch to make it permanent.

If a motor only buzzes, or nothing moves at all, see [troubleshooting.md](troubleshooting.md).
