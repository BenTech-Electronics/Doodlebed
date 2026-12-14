# Firmware

There are two sketches in [`firmware/`](../firmware/):

| Sketch | Board | Connects by | Status |
|---|---|---|---|
| `doodlebed_uno_cncshield` | Arduino Uno + CNC Shield V3 | USB | Tested on the machine |
| `doodlebed_esp32` | ESP32-S3 on one of the boards in `electronics/` | USB, Bluetooth, WiFi | Written, not yet compiled or run |

Both understand the same commands ([protocol.md](protocol.md)), so the app works with either.

## Arduino Uno + CNC Shield

### Upload with the Arduino IDE

1. Install the [Arduino IDE](https://www.arduino.cc/en/software).
2. Open `firmware/doodlebed_uno_cncshield/doodlebed_uno_cncshield.ino`.
3. Choose **Tools > Board > Arduino Uno** and the Uno's port under **Tools > Port**.
4. Press **Upload**.

No extra libraries are needed.

### Or upload from the command line

```bash
arduino-cli core install arduino:avr
```

```bash
arduino-cli compile --fqbn arduino:avr:uno firmware/doodlebed_uno_cncshield
```

```bash
arduino-cli upload --fqbn arduino:avr:uno -p /dev/cu.usbmodemXXXX firmware/doodlebed_uno_cncshield
```

Replace the port with yours; `arduino-cli board list` shows it.

Only one program can use the Uno's port at a time. If the upload fails with "resource busy", press **Disconnect** in the app first.

### Settings

These are at the top of the sketch. Change them, then upload again.

| Setting | Default | Meaning |
|---|---|---|
| `Y_PINION_TEETH` | 48 | 48 for the NEMA 17 parts, 40 for the NEMA 14 parts |
| `MICROSTEPS` | 8 | Must match the drivers. No jumpers: 8 for TMC2208 and TMC2209, 1 for A4988 and DRV8825 |
| `X_INVERT`, `YA_INVERT`, `YB_INVERT` | true, false, true | Flip one if that motor runs backwards |
| `MAX_SPEED` | 60 | Top speed in mm/s, until the app sets its own (see below) |
| `ACCEL` | 1000 | Acceleration in mm/s². Also how hard the machine may pull sideways in a curve |
| `START_SPEED` | 8 | The speed in mm/s the machine may start or stop at in one go. Lower it if corners look shaky; raise it to take corners faster |
| `DOWN_MS_PER_DEG` | 2.7 | How gently the pen is lowered: milliseconds per degree of swing. 0 makes it jump, as servos normally do |
| `DOWN_SETTLE_MS` | 60 | Time for the pen to come to rest after lowering. Raise it if lines start faint |
| `UP_MS_PER_DEG` | 3.0 | Time allowed for lifting, per degree of swing |
| `UP_SETTLE_MS` | 60 | Extra time after lifting. Raise it if the pen drags as it leaves a line |
| `PEN_UP_IS_HIGHER` | true | True when the pen up angle is the larger one, as in the app's defaults. Set it to false if yours is the other way round |
| `IDLE_OFF_MS` | 30000 | The motors are released after this long without a move |

If drawings come out the wrong size along Y only, `Y_PINION_TEETH` is wrong. If everything is the wrong size, `MICROSTEPS` is wrong.

### Speed

The app sets two speeds each time it plots: **Drawing speed** (60 mm/s by default) and **Travel speed** (80 mm/s), both under Machine settings in the app. The firmware accepts up to 120 mm/s.

The firmware keeps a short list of the moves that come next, so it knows what is ahead:

- Through a curve or a slight bend it keeps its speed.
- At a sharp corner it slows to `START_SPEED`, turns, and speeds up again.
- In a tight curve it slows so that the sideways pull stays under `ACCEL`.
- Before a pen move it always comes to a stop.

A pen move takes as long as its swing needs. The pen is lowered gently and lifted quickly. With the app's default swing of 20 degrees (up 110, down 90), lowering takes about 0.12 s and lifting 0.12 s; with a swing of 60 degrees, 0.24 s each. A small pen lift is therefore also a fast one. The servo gets its signal all the time, from a timer, so it holds the pen up firmly while the machine travels.

This motion code was checked in a simulation (the pen ends exactly where it should, and the speed changes stay within the settings) and has had a first test drawing on the machine. If the motors lose their place, lower the two speeds in the app first.

## ESP32-S3

This sketch has not been compiled or run yet. Treat the steps below as the intended procedure.

1. In the Arduino IDE, install the **esp32** board package by Espressif.
2. Open `firmware/doodlebed_esp32/doodlebed_esp32.ino`.
3. Choose board **ESP32S3 Dev Module**. Set **USB CDC On Boot** to Enabled.
4. Choose a partition scheme with at least 2 MB for the app and a file-system area, for example "8M with spiffs (3MB APP/1.5MB SPIFFS)" with Flash Size 8MB. The ESP32-S3 Super Mini has 4 MB: use "No OTA (2MB APP/2MB SPIFFS)".
5. At the top of the sketch set:
   - `BOARD`: 0 for the factory-made board, 1 for the home-etched board, 2 for the compact home-etched board.
   - `Y_PINION_TEETH`: 40 for NEMA 14 parts, 48 for NEMA 17 parts.
   - `AP_PASS`: your own WiFi password, 8 characters or more.
6. Upload. If the sketch does not fit, set `USE_BLE` to 0.

### WiFi

The plotter starts its own network, named `Doodlebed` (default password `doodlebed123`; change it). Join it with a phone and open `http://192.168.4.1`. Pick a picture, choose a style, move the pen to the top centre of the paper and press Plot. The job is stored on the plotter, so the phone can leave.

To join your home network instead, fill in `HOME_SSID` and `HOME_PASS` and browse to `http://doodlebed.local`.

The page the plotter serves is `app/wifi.html`. After editing it or `app/img2pl.js`, repack it into the firmware:

```bash
python3 app/make_webpage_h.py
```

### Bluetooth

The plotter advertises as `Doodlebed`. In the app choose **Bluetooth** next to the Connect button.
