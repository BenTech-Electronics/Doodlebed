# Build guide

This guide covers the printed parts, the hardware to buy, and how the machine goes together. Wiring and firmware have their own pages: [wiring.md](wiring.md) and [firmware.md](firmware.md).

![Numbered parts](images/parts.png)

## 1. Choose a version

| | Standard | Medium | Wide |
|---|---|---|---|
| Drawing area | 138 x 74 mm | 204 x 130 mm | 218 x 154 mm |
| Paper | Up to a 6 x 4 in postcard | Up to A4 width; draws 130 mm down the page | Up to A4 width; draws 154 mm down the page |
| Largest printed part | 160 mm | 227 mm | 240 mm (needs a 256 mm print bed) |

Medium is the easier of the two larger versions to print: its bed is 226.6 x 216 mm, against 239.6 x 240 mm for wide.

All versions take NEMA 17 or NEMA 14 motors. Use whichever you have: the printed motor parts differ, everything else is the same.

The NEMA 17 standard machine is the one that has been built and used. See the status table in the [README](../README.md#what-works-today) for the rest.

## 2. What to buy

| Item | Qty | Notes |
|---|---|---|
| NEMA 17 or NEMA 14 stepper motor | 3 | 1.8 degree, 5 mm shaft, 20 to 24 mm of shaft showing |
| SG90 micro servo | 1 | With its single-arm horn. Metal-gear versions (MG90S) also fit |
| Arduino Uno | 1 | Any Uno-compatible board |
| CNC Shield V3 | 1 | The red Uno shield with four driver sockets |
| Stepper driver "stepstick" | 3 | TMC2208 or TMC2209 (quiet), A4988 or DRV8825 (cheaper) |
| 12 V power supply, 2 A or more | 1 | Bare wires or a barrel-to-screw adapter, for the shield's screw terminal |
| Motor cables | 3 | 4-wire, with a 4-pin Dupont plug at the shield end |
| USB cable for the Uno | 1 | |
| Filament | roughly 200 g | PLA is fine. The amount is an estimate |
| Disc magnets, 6 mm across, 1 to 3 mm thick | 8 | Optional, to hold the paper: 4 in the bed and 4 on top, for one paper size. Plus a drop of superglue for each bed magnet |

Screws:

| Screw | Qty | Where |
|---|---|---|
| M3 x 8, socket head | 8 | Y motors to the side plates |
| M3 x 10, socket head | 2 | X motor to the beam, upper pair |
| M3 x 10, countersunk | 2 | X motor to the beam, lower pair |
| M3 x 12 | 8 | Side plates to the beam (3 each), pen carriage to the X rack (2) |
| M3 x 6, grub or socket head | 3 | Pinion clamps |
| M3 nut | 3 | Pinion clamps |
| M2 x 12 | 1 | Servo to the pen carriage |
| M4 x 12 | 2 | Pen clamp. The [pen holder with a knob](../hardware/README.md#pen-holder-with-a-knob) uses one M4 x 16 and one M4 nut instead |

Screw counts come from the design; an assortment box of M2, M3 and M4 screws covers everything.

The controller in this list is the simple one: an Uno with a CNC shield, no soldering. The ESP32 boards in [`electronics/`](../electronics/) are an alternative for later.

## 3. Print the parts

The STL files are in [`hardware/stl/`](../hardware/stl/). Which folders you need depends on the version:

| You are building | Print these |
|---|---|
| Standard, NEMA 17 | everything in `nema17/` and `common/` |
| Standard, NEMA 14 | everything in `nema14/` and `common/` |
| Medium, NEMA 17 | `medium-nema17/` (beam, X rack, bed), plus parts 2, 3, 5, 8, 9 from `nema17/` and parts 6, 7 from `common/` |
| Wide, NEMA 17 | `wide-nema17/` (beam, X rack, bed), plus parts 2, 3, 5, 8, 9 from `nema17/` and parts 6, 7 from `common/` |

The full list of parts with their numbers is in [hardware/README.md](../hardware/README.md).

Print settings:

- 0.2 mm layers, 2 walls, 15% infill. Slicer defaults are fine.
- No supports are needed.
- The files are saved in the position the parts have in the machine, not lying flat. In the slicer, lay each part down on its largest flat face. The racks and the bed go teeth up.
- The wide beam and X rack are 240 mm long: turn them along one axis of a 256 mm bed. The wide bed plate fills most of the plate, so print it on its own. If that is too tight for your printer, build the medium version, or print the wide bed as [four pieces that lock together](../hardware/README.md#bed-in-four-pieces).
- The bed has small round pockets underneath for [paper magnets](../hardware/README.md#paper-magnets). They need no supports.

## 4. Put it together

Before you start, set the servo to its middle position (90 degrees) and push the horn on so that it lies level and points toward the pen holder. That is the pen-down position; from there the horn swings up and lifts the holder. The easiest way to find 90 degrees: wire up the electronics first, connect the app, and send `Z90` from the console.

1. **Pen servo.** Fasten the servo to the pen carriage (6) with the M2 screw.
2. **Pen carriage.** Fasten the pen carriage (6) to the X rack (4) with two M3 x 12 screws.
3. **X motor.** Push the two countersunk M3 x 10 screws through the beam (1) from the rack channel, into the lower holes of the X motor on the back. They must sit below the surface, or the rack will catch on them. Add the two socket-head screws in the upper holes.
4. **X pinion.** Put an M3 nut in the slot of the X pinion (5), push the pinion onto the X motor shaft and clamp it with an M3 x 6 screw.
5. **X rack.** Slide the X rack (4) into the channel of the beam (1) so that its teeth mesh with the pinion. It should slide freely from end to end.
6. **Y motors.** Fit a Y motor to each side plate (2, 3) with four M3 x 8 screws, but leave them loose. The holes are slots, so the motors can move up and down.
7. **Y pinions.** Push the Y pinions (8, 9) onto the Y motor shafts from the inside. Clamp each one with a nut and an M3 x 6 screw through the hole in the top of the side plate.
8. **Side plates.** Fasten each side plate to an end of the beam with three M3 x 12 screws.
9. **Bed.** Set the gantry over the bed (10) so that both Y pinions sit on the toothed edges.
10. **Mesh the Y gears.** Press each Y motor down until its pinion meshes with the bed, and tighten the two upper screws. Lift the gantry off the bed and tighten the two lower ones.
11. **Pen.** Clamp a pen in the pen holder (7) with the two M4 screws and drop the holder into the pen carriage.

## 5. Check it by hand

With the power off:

- Push the bed back and forth. Both sides should move together, without tight spots.
- Push the X rack from end to end. The pen carriage should run smoothly.
- Lift the pen holder and let go. It should drop back under its own weight.

If a gear is tight, loosen that motor's screws, ease it off by a hair and tighten again. A little play is better than a bind.

## 6. Options

- **More pen pressure.** The pen rests on the paper under its own weight. The [pen spring cap](../hardware/README.md#pen-spring-cap) adds a light spring push.
- **Changing the design.** All the motor parts, the medium and wide parts and the spring cap are generated by scripts in [`hardware/cad/`](../hardware/cad/). Tooth counts, clearances and sizes are named values at the top of each script.

Next: [wire the electronics](wiring.md).
