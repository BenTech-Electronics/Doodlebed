# Doodlebed

A small pen plotter you print yourself. It draws pictures, logos, text, SVG files and generated patterns on paper, driven from a web page in your browser.

![Doodlebed, wide version](docs/images/hero.png)

- **Printed frame**: every structural part comes off an ordinary 3D printer with no supports. The pen moves on a toothed rack, and the whole bed slides under it on two more.
- **Real stepper motors**: three NEMA 17 (or NEMA 14) motors and one SG90 servo for the pen.
- **Three sizes**: standard, with a 138 x 74 mm drawing area; medium, with 204 x 130 mm; and wide, with 218 x 154 mm (A5 paper sideways). Medium and wide take paper as wide as A4, and their parts fit a 256 mm print bed.
- **Magnets hold the paper**: the bed has hidden pockets for 6 mm magnets under a smooth top. A second magnet on each corner of the paper keeps it flat.
- **Simple electronics to start**: an Arduino Uno with a CNC Shield V3 and three stepper drivers. No soldering.
- **Two pens, if you want them**: an optional carriage holds two pens and changes between them with the same servo, for drawings in two colours. The one-pen carriage stays the standard.
- **Try it before you plot**: the app plays every job on a model of the machine first and lists what would go wrong.
- **A browser app, nothing to install**: drop a picture in, choose a drawing style, check the preview, press Plot.
- **Room to grow**: ESP32 firmware for WiFi and Bluetooth, and three controller boards, two of which the plotter can draw for you to etch at home.

![The Doodlebed app](docs/images/app.png)

## Choose your size

There are three sizes. They share every part except the beam, the X rack and the bed. The pictures are at the same scale; each shows paper held by four magnets.

| Standard | Medium | Wide |
|:---:|:---:|:---:|
| ![Standard size](docs/images/size-standard.png) | ![Medium size](docs/images/size-medium.png) | ![Wide size](docs/images/size-wide.png) |
| Draws 138 x 74 mm | Draws 204 x 130 mm | Draws 218 x 154 mm |
| Bed 160 x 160 mm | Bed 227 x 216 mm | Bed 240 x 240 mm |
| Paper up to a 6 x 4 in postcard | Paper up to A4 width | Paper up to A4 width |
| Largest part 160 mm | Largest part 227 mm | Largest part 240 mm |
| Built and plotting | Not printed yet | First print in progress |

Which one:

- **Standard** is the one to start with: it is small, quick to print and the only size that has been built so far.
- **Medium** is as narrow as a bed can be with A4-width paper still clear of the gears. It leaves more room on a 256 mm print bed than wide does.
- **Wide** draws the largest picture. Its bed nearly fills a 256 mm print bed, so it also comes as [four pieces that lock together](#bed-in-four-pieces).

All three take NEMA 17 or NEMA 14 motors. More in [hardware/README.md](hardware/README.md#sizes).

## Extras

### Paper magnets

![Paper held by four magnets](docs/images/paper-magnets.png)

Every bed has pockets for 6 mm disc magnets, hidden under a smooth top. Glue a magnet into the pocket under each corner of the paper, lay the paper down, and put a second magnet on top of each corner. Nothing sticks up in the drawing area, and the paper stays flat without tape.

- The pockets open underneath, so the top of the bed stays smooth and the bed prints without supports.
- There are pockets for A7 to A4 paper, upright or sideways, depending on the bed size. You only fill the four you use.
- In the app, tick **Paper held by magnets**: the preview shows the magnets and the pen stays clear of them.

Details: [hardware/README.md](hardware/README.md#paper-magnets).

### Bed in four pieces

![The wide bed in four pieces](docs/images/bed-4-piece.png)

The wide bed nearly fills a 256 mm print bed. For smaller printers, or an easier print, it also comes as four pieces of about 126 x 127 mm. Eight printed keys press in from underneath and pull the pieces together, with no glue, and the teeth are not cut: the seam sits in the gap between two of them. On top there are only two thin lines.

Details: [hardware/README.md](hardware/README.md#bed-in-four-pieces).

### Pen spring cap

![Pen spring cap](docs/images/pen-spring-cap.png)

The pen normally rests on the paper under its own weight, which is too light for some pens. The spring cap is one extra printed part that presses onto the top of the pen carriage. Two thin arms push the pen holder down like leaf springs. Nothing else on the machine changes.

- Three stiffnesses: light, medium and firm, adding roughly 15, 30 and 55 g of pen pressure (calculated, not measured).
- Print it flat with no supports, PETG preferred, and press it on. Start with medium.

Details: [hardware/README.md](hardware/README.md#pen-spring-cap).

### Pen holder with a knob

![Pen holder with a knob](docs/images/pen-holder-knob.png)

A replacement pen holder that is tightened by hand with one knob, instead of two screws and a screwdriver. To change a pen you loosen the knob one turn, swap the pen and tighten again.

- The screw turns in a steel nut hidden in the holder wall, so the thread does not wear out the plastic.
- A thin strip, printed as part of the holder, presses the pen into a V groove without denting it.
- Pens from 8 to about 13.5 mm thick fit.
- It needs one M4 x 16 screw and one M4 nut, and fits the same pen carriage.

Designed and checked in CAD, not printed yet.

Details: [hardware/README.md](hardware/README.md#pen-holder-with-a-knob).

### Two pens (optional)

![Two-pen carriage](docs/images/twin-pen.png)

A wider pen carriage that holds two pens side by side, for drawings in two colours. It is an option: the machine is built with the one-pen carriage, and you can swap this one in later. Nothing else on the machine changes, and the firmware stays the same.

- One servo does everything. It sits between the two pen holders and carries a straight double arm. Arm level: both pens are up. Tilted one way: pen 1 draws. Tilted the other way: pen 2 draws.
- Three printed parts replace two: one carriage and a left and a right pen holder. It bolts to the same two holes in the X rack.
- The app splits a picture or SVG by colour, or you click lines in the preview to give them to a pen. The plotter then changes pens by itself.
- The pens are 33.8 mm apart, so the area both pens can reach is that much narrower.
- Tighter pen holders are included, for a printer whose parts come out loose.

![The three positions](docs/images/twin-pen-positions.png)

![Two pens in the app](docs/images/app-two-pens.png)

The carriage has been printed and has drawn on the machine. The holders have changed since that print and have not been printed in their present form.

Details: [hardware/README.md](hardware/README.md#two-pen-carriage) and [Two pens in the app](docs/using-the-app.md#two-pens).

### Simulator

![The simulator](docs/images/app-simulator.png)

**Simulate** plays a job on a model of the machine instead of the real one. You do not need to be connected. It shows the pen moving and the ink it leaves, and lists what would go wrong: a move outside the travel, a pen that does not reach the paper, a servo angle that would jam the arm. With the two-pen carriage it also shows the servo arm and both pens from the front, to scale.

Details: [docs/using-the-app.md](docs/using-the-app.md#simulate).

### Gentle pen landing

The firmware glides the pen down instead of letting it drop, so the tip should not bounce or leave a dot at the start of each line. Lifting is quick, and both take only as long as the swing needs: with the default 20 degree lift, about a quarter of a second for a lift and a drop together. The speeds are settings in the sketch. See [docs/firmware.md](docs/firmware.md).

### Faster plotting

The Uno firmware reads a few moves ahead. It keeps its speed through curves and gentle bends and only slows down for real corners, instead of stopping at the end of every short line. The pen also travels faster in the air than it draws. Both speeds are set in the app, under Machine settings.

In a simulation of the firmware, the app's spirograph pattern takes 35 seconds instead of 115. It has had a first test drawing on the machine.

## What works today

This is a young project. Some parts are in daily use and some are designs that still need their first build.

| Part | Status |
|---|---|
| NEMA 17 machine, standard size | Built and plotting |
| Arduino Uno + CNC Shield firmware | Tested on the machine. The faster motion and gentle pen landing have had a first test drawing |
| App over USB (pictures, logos, text, SVG, patterns) | Tested on the machine |
| Wide parts (beam, X rack, bed) | Designed and checked in CAD, first print in progress |
| Medium parts (beam, X rack, bed) | Designed and checked in CAD, not printed |
| Magnet pockets in the beds | Designed and checked in CAD, not printed |
| Wide bed in four pieces | Designed and checked in CAD, not printed |
| NEMA 14 parts | Designed and checked in CAD, not built |
| Pen spring cap | Designed and checked in CAD, not printed |
| Pen holder with a knob | Designed and checked in CAD, not printed |
| Two-pen carriage (optional) | Carriage printed and drawing. The pen holders have changed since and are not printed in their present form |
| Tighter pen holders for the two-pen carriage | Designed and checked in CAD, not printed |
| Two colours in the app | Works on the simulated machine in the app. A full two-colour plot on the machine is not confirmed yet |
| Simulator in the app | Works. It follows the firmware's rules and the CAD measurements, not the play in real parts |
| ESP32 firmware (WiFi, Bluetooth, stored jobs) | Written, not yet compiled or run |
| ESP32 controller boards (three designs) | Pass the design-rule check, not yet built |
| App over Bluetooth and WiFi | Needs the ESP32 firmware, so untested |

If you build one of the untested parts, please open an issue and say how it went.

## Build one

1. **Print the parts** and collect the hardware: [docs/build-guide.md](docs/build-guide.md)
2. **Wire the electronics**: [docs/wiring.md](docs/wiring.md)
3. **Load the firmware**: [docs/firmware.md](docs/firmware.md)
4. **Open the app and draw**: [docs/using-the-app.md](docs/using-the-app.md)

When something does not behave: [docs/troubleshooting.md](docs/troubleshooting.md).

## Quick start, if the machine is already built

```bash
git clone https://github.com/BenTech-Electronics/Doodlebed.git
cd Doodlebed/app
python3 -m http.server 8000
```

Open `http://localhost:8000` in Chrome or Edge, press **Connect**, pick the plotter's USB port, put the pen at the top centre of the paper and press **Plot**.

## What the app does

- **Picture**: turns a photo or drawing into pen strokes in seven styles: Line, Sketch, Logo, Outline, Hatch, Squiggle and Fill. A plain border round the picture is left out, and small logos are enlarged before they are traced.
- **SVG**, **Text** and **File**: plot vector files, single-stroke text, or ready-made command files.
- **Make**: built-in generators for a spirograph, a harmonograph, a maze, a tile pattern and a QR code.
- **PCB**: draws etch resist on copper with a marker, for the Doodlebed controller boards or your own board from a picture. Not yet tried on copper.
- **Live preview**: drag the drawing to move it, drag a corner to resize, drag the round handle to turn it.
- **Paper sizes**: A7 to A4, postcard and photo sizes, upright or sideways. With "Paper held by magnets" ticked, the drawing stays clear of the magnets.
- **Machine controls**: move by hand, pen up and down, test patterns, a command console.
- **Plotting**: progress bar with time left, pause, stop, and a frame trace to check the position first.
- **Simulate**: plays the job on a model of the machine first, and lists what would go wrong.
- **Two pens** (optional): with the two-pen carriage, splits a picture or SVG by colour, or you click lines in the preview to give them to a pen. The plotter changes pens by itself. Off by default: tick **Two-pen carriage** in Machine settings.

## What is in this repository

| Folder | Contents |
|---|---|
| [`app/`](app/) | The browser app, a small test bench, and the page the ESP32 serves over WiFi |
| [`firmware/`](firmware/) | Arduino sketches for the Uno + CNC Shield and for the ESP32-S3 |
| [`hardware/`](hardware/) | Printable STL files, STEP assemblies, and the scripts that generate them |
| [`electronics/`](electronics/) | Three ESP32 controller boards as KiCad projects, with the scripts that generate them |
| [`docs/`](docs/) | Build guide, wiring, firmware, app guide, protocol, troubleshooting |

## More

- [How the plotter is commanded](docs/protocol.md), for driving it from your own programs
- [Etch your own controller board](docs/etch-your-own-board.md), drawn by the plotter itself
- [Paper magnets](hardware/README.md#paper-magnets), to hold the paper flat
- [Bed in four pieces](hardware/README.md#bed-in-four-pieces), for smaller printers
- [Pen spring cap](hardware/README.md#pen-spring-cap), for more pen pressure
- [Two-pen carriage](hardware/README.md#two-pen-carriage), for two colours

## Licence

MIT. See [LICENSE](LICENSE).
