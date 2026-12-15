# Electronics

The simplest controller needs nothing from this folder: an Arduino Uno with a CNC Shield V3, described in [docs/wiring.md](../docs/wiring.md). That is the tested setup.

This folder holds three ESP32-S3 controller boards for when you want WiFi and Bluetooth, or a tidier machine. They all carry three TMC2209 stepsticks in sockets and run the `doodlebed_esp32` firmware.

**None of these boards has been built yet.** They pass KiCad's design-rule check with nothing unconnected, and the schematic and layout agree, but the first build may still turn up mistakes. Check before you order or etch.

| Board | Folder | Size | Made by | `BOARD` in the sketch |
|---|---|---|---|---|
| Factory board | [`esp32-pcb/`](esp32-pcb/) | 48.5 x 66 mm, two layers | A PCB factory, from the gerber files | 0 |
| Home-etched board | [`esp32-home-etch/`](esp32-home-etch/) | 76 x 82 mm, one layer | You: the plotter draws the resist | 1 |
| Compact home-etched board | [`esp32-mini-home-etch/`](esp32-mini-home-etch/) | 58.5 x 72.5 mm, one layer | You: the plotter draws the resist | 2 |

Rules for all three:

- Switch 12 V off before plugging or unplugging a motor or a driver.
- Check the stepstick orientation against the board markings before applying 12 V. A reversed driver is destroyed at once.
- Set the motor current with the trimmer on each stepstick. The drivers run standalone, without UART.

## Factory board

![Factory board](esp32-pcb/doodlebed-pcb-render.png)

An ESP32-S3-WROOM-1 module, USB-C, a 12 V barrel jack and three stepstick sockets on a two-layer board.

- Files: KiCad project, [schematic PDF](esp32-pcb/doodlebed-pcb-sch.pdf), [gerbers](esp32-pcb/doodlebed-pcb-gerber.zip), [parts list](esp32-pcb/doodlebed-pcb-bom.csv), [placement file](esp32-pcb/doodlebed-pcb-pos.csv).
- A drop-in switching regulator (K7805-1000R3 or similar, 7805 pinout) makes 5 V from 12 V. USB and 12 V can be connected at the same time.
- Microstepping is fixed by the board: 1/16 for X and 1/32 for Y.
- Stepsticks: the VM pin goes to the corner marked `VM`, the DIR pin to the corner marked `DIR`.
- Motor headers J6, J7, J8 read 2B, 2A, 1A, 1B from pin 1: one coil on pins 1-2, the other on 3-4.
- Spare connections: a second servo (GPIO 1) and two limit-switch inputs (GPIO 47, 48). The firmware does not use them yet.
- Four M2 mounting holes. Mount it on spacers of at least 3 mm.
- The surface-mount parts are 0805 and 1206 with hand-solder pads.

## Home-etched board

![Home-etched board](esp32-home-etch/doodlebed-home-layout.png)

Single-sided, all through-hole, 1 mm tracks. An ESP32-S3-DevKitC-1 plugs into socket strips. In the picture, blue is copper and the red lines are wire links.

- Files: KiCad project, [schematic PDF](esp32-home-etch/doodlebed-home-sch.pdf), [parts list](esp32-home-etch/doodlebed-home-bom.csv), [resist job](esp32-home-etch/doodlebed-home-resist.txt) with a [preview](esp32-home-etch/doodlebed-home-resist.png).
- Five wire links, listed in [doodlebed-home-links.txt](esp32-home-etch/doodlebed-home-links.txt): insulated wire soldered from pad to pad on the copper side. The +12V and GND links carry motor current, so use 0.5 mm² wire or thicker for those.
- Pins: X step/dir 12/13, Ya 16/17, Yb 5/4, enable 6, servo 7. Microstepping is wired to 1/8 for X and 1/16 for Y.
- Dev board with the USB connector at the top. A second row of holes fits the wider (25.4 mm) clones.
- Stepsticks: `DIR` and `EN` mark the two ends of the upper row, `VM` the lower right pin. Motor headers read 1B, 1A, 2A, 2B from the left.
- Holes: 1.0 mm for socket strips and pin headers, 0.8 mm for the other parts, 1.3 mm for the screw terminal, 3.2 mm for the four M3 mounting holes.

## Compact home-etched board

![Compact home-etched board](esp32-mini-home-etch/doodlebed-mini-3d-top.png)

The same idea, smaller, with an ESP32-S3 Super Mini (18 x 23.5 mm, two rows of 9 pins, 15.24 mm apart) and **no wire links**.

- Files: KiCad project, [schematic PDF](esp32-mini-home-etch/doodlebed-mini-sch.pdf), [parts list](esp32-mini-home-etch/doodlebed-mini-bom.csv), [layout](esp32-mini-home-etch/doodlebed-mini-layout.png), [resist job](esp32-mini-home-etch/doodlebed-mini-resist.txt) with a [preview](esp32-mini-home-etch/doodlebed-mini-resist.png), and the [underside](esp32-mini-home-etch/doodlebed-mini-3d-bottom.png).
- The four places where tracks would cross are bridged by 0-ohm 1206 resistors (JP1 to JP4) on the copper side, each hopping over one track. Positions are in [doodlebed-mini-jumpers.txt](esp32-mini-home-etch/doodlebed-mini-jumpers.txt).
- Other surface-mount parts on the copper side: three 10 µF 1206 capacitors under the VM pins, an SS34 diode (SMA) and a B5819W diode (SOD-123). Everything else is through-hole.
- Super Mini with the USB-C connector at the top edge. Pins: X step/dir/enable 12/13/11, Ya 9/10/8, Yb 6/7/5, servo on the pin marked RX (GPIO 44).
- The microstep pins are left open, which gives 1/8 on all three drivers.
- Holes: 1.0 mm for the Super Mini sockets and pin headers, 0.8 mm for the stepstick sockets and other leaded parts, 1.3 mm for the screw terminal. Three M2 mounting holes.
- Solder the surface-mount parts and jumpers first, then the through-hole parts.

How to make either home-etched board: [docs/etch-your-own-board.md](../docs/etch-your-own-board.md).

## Changing a board

Each board is written by scripts, run with the Python that comes with KiCad:

| Script | Does |
|---|---|
| `gen_pcb.py` | Places the parts and assigns the nets. For the compact board it also lays every track, from the `ROUTES` list |
| `route_pcb.py` | Routes the factory board and the larger home-etched board with Freerouting |
| `gen_sch.py` | Writes the matching schematic |
| `gen_plot.py` | Turns the copper layer into a resist job for the plotter. Give it the pen's line width in mm. Also writes the copper as a true-size picture, `-copper.svg`; the app's PCB tab uses its outlines, kept in `app/boards.js` |
| `check.sh` | Runs the design-rule check and prints a summary |

On a Mac, KiCad's Python is at `/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3`.
