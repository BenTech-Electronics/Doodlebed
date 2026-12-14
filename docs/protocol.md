# Protocol

The plotter takes short text commands, one per line. You can drive it from your own program with nothing more than a serial port.

## Connection

- USB serial at 115200 baud.
- Each command ends with a newline (`\n`).
- The plotter replies `OK` to every command it understands, and `ERR` to one it does not. Wait for the reply before sending the next command.

## Commands

| Command | Meaning |
|---|---|
| `l<dx>,<dy>` | Move in a straight line by `dx`, `dy` units from where the pen is now |
| `Z<angle>` | Turn the pen servo to this angle in degrees |
| `F<speed>` | Top speed for the moves that follow, in mm/s (5 to 120). Uno firmware only |
| `A<accel>` | Acceleration, in mm/s² (50 to 5000). Uno firmware only |

Numbers are whole numbers. `l` is a lower-case L.

- One unit is 0.092 mm, so about 10.9 units make 1 mm. (It is 1/512 of a turn of the 20-tooth X pinion.)
- X is positive to the right. Y is positive down the page.
- `Z90` lowers the pen and a larger angle lifts it: the app uses `Z110` by default, and `Z150` gives a big lift.

Moves are relative: the plotter has no end stops and no fixed home. Whatever position it is in when you start is the origin.

## When the reply comes

The Uno firmware keeps a short queue of moves, so that it can run through a string of short lines without stopping at each one.

- `l` is answered as soon as the move is in the queue, which is usually before the pen gets there. When the queue holds about 10 mm of drawing, the answer waits until there is room.
- `Z` and `A` wait until every queued move is finished, then act, then answer. The pen never lifts or drops while the machine is moving.
- `l0,0` moves nothing and is answered only once the machine stands still. Send it when you need to know that a drawing is finished.
- `F` is answered at once and applies to the moves sent after it.

Because you still wait for each reply before sending the next command, a program written for the simple "one command, one reply" rule keeps working unchanged.

The ESP32 firmware has no queue: it answers each command when it has finished, and answers `ERR` to `F` and `A`.

## Example

A 10 mm square:

```
Z90
l109,0
l0,109
l-109,0
l0,-109
Z150
```

## Trying it by hand

Open the Arduino IDE's serial monitor, set it to 115200 baud with "Newline" line endings, and type a command. The console in the app does the same.

## From Python

This needs the `pyserial` package (`pip install pyserial`).

```python
import serial

port = serial.Serial("/dev/cu.usbmodemXXXX", 115200, timeout=30)

def send(command):
    port.write((command + "\n").encode())
    return port.readline().decode().strip()   # "OK" or "ERR"

send("Z90")
send("l109,0")
send("Z150")
```

Opening the port resets an Uno; wait two seconds before the first command.

## With the ESP32 firmware

The same commands work over three more routes. This firmware has not been run yet, so take this as the design.

- **Bluetooth (BLE)**: write a command to the characteristic; the plotter overwrites it with `OK` when done. The newline may be left out. A reply of `BUSY` means a stored job is running.
- **WiFi, one command at a time**: `POST /cmd` with the command as the body; the reply is `OK`.
- **WiFi, stored job**: `POST /job` uploads a whole command file, then `POST /start`. `POST /pause` toggles pause, `POST /stop` ends the job, `GET /status` reports progress.
