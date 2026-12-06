# Hardware

| Folder | Contents |
|---|---|
| [`stl/`](stl/) | Printable parts |
| [`step/`](step/) | Whole machines as STEP assemblies, for viewing or measuring in a CAD program |
| [`cad/`](cad/) | The scripts that generate everything above, and the base model they start from |

## Parts

![Numbered parts](../docs/images/parts.png)

| No. | Part | File | Folder |
|---|---|---|---|
| 1 | Beam | `1_beam_*.stl` | `nema17/`, `nema14/`, `medium-nema17/` or `wide-nema17/` |
| 2 | Side plate, left | `2_side_plate_L_*.stl` | `nema17/` or `nema14/` |
| 3 | Side plate, right | `3_side_plate_R_*.stl` | `nema17/` or `nema14/` |
| 4 | X rack | `4_x_rack*.stl` | `common/`, `medium-nema17/` or `wide-nema17/` |
| 5 | X pinion, 20 teeth | `5_x_pinion_20T_*.stl` | `nema17/` or `nema14/` |
| 6 | Pen carriage | `6_z_carriage.stl` | `common/` |
| 7 | Pen holder | `7_pen_holder.stl` | `common/` |
| 8 | Y pinion, left | `8_y_pinion_*_L_*.stl` | `nema17/` (48 teeth) or `nema14/` (40 teeth) |
| 9 | Y pinion, right | `9_y_pinion_*_R_*.stl` | `nema17/` (48 teeth) or `nema14/` (40 teeth) |
| 10 | Bed | `10_bed*.stl` | `common/`, `medium-nema17/` or `wide-nema17/` |

## What to print

| Build | Folders |
|---|---|
| Standard, NEMA 17 | all of `nema17/` and `common/` |
| Standard, NEMA 14 | all of `nema14/` and `common/` |
| Medium, NEMA 17 | all of `medium-nema17/`; parts 2, 3, 5, 8, 9 from `nema17/`; parts 6, 7 from `common/` |
| Wide, NEMA 17 | all of `wide-nema17/`; parts 2, 3, 5, 8, 9 from `nema17/`; parts 6, 7 from `common/` |
| Wide, on a printer too small for the bed | as Wide, but the bed from `wide-bed-4-piece/`: see [Bed in four pieces](#bed-in-four-pieces) |
| Medium or wide, NEMA 14 | Run `python build_wide.py medium 14` or `python build_wide.py 14` in `cad/` to generate the three larger parts, then as above with `nema14/` |

The files are saved in the position the parts have in the machine. Lay each one flat in the slicer. No supports are needed. More in the [build guide](../docs/build-guide.md).

## Sizes

| | Standard | Medium | Wide |
|---|---|---|---|
| Drawing area | 138 x 74 mm | 204 x 130 mm | 218 x 154 mm |
| Beam and X rack | 160 mm | 227 and 226 mm | 240 mm |
| Bed | 160 x 160 mm | 227 x 216 mm | 240 x 240 mm |
| Clear width between the Y gears | 143 mm | 210 mm | 223 mm |

Medium is as narrow as it can be with A4 paper (210 mm wide) still lying clear of the Y gears. It is easier to print than wide, because it leaves more room around the part on a 256 mm print bed.

The beam, X rack and bed of one size belong together: a bed only fits the beam of its own size.

The racks are module 0.75. The larger racks are longer by whole teeth, so the tooth pitch is the same and the firmware needs no change.

The NEMA 17 and NEMA 14 sets are not interchangeable: changing motor size means reprinting the beam, the side plates and the pinions.

The Y pinions are larger than the X pinion (48 or 40 teeth against 20) so that the Y motors clear the table. Y therefore moves further per motor turn than X; the firmware allows for it through `Y_PINION_TEETH`.

Every bed is drawn exactly as wide as the space between the side plates. A printed bed comes out a little narrower than drawn, and that is enough for it to slide freely without shifting sideways while drawing. If a printed bed binds, sand its two long edges lightly, or raise `SIDE_GAP` in `cad/magnets.py` and rebuild.

## Paper magnets

![Paper held by four magnets](../docs/images/paper-magnets.png)

Every bed has pockets for 6 mm disc magnets, hidden under a smooth top. A magnet glued into a pocket and a second magnet on top of the paper hold a corner of the paper down.

![The pockets, seen from below](../docs/images/magnet-pockets.png)

| Bed | Pockets | Paper they suit |
|---|---|---|
| Standard | 14 | A7 and A6, upright or sideways |
| Medium | 14 | A6 and A5, upright or sideways; A4 upright |
| Wide | 16 | A6 and A5, upright or sideways; A4 upright |

- The pockets are 6.5 mm wide and open underneath, with 0.6 mm of plate left above them. Magnets 1 to 3 mm thick fit. They print without supports.
- Fill only the pockets for the paper you use: four for each size. Glue each magnet in from below, pushed up against the top, and all the same way up. The bed slides on the table, so a loose magnet would drag.
- The paper lies centred, with its top edge 74 mm from the back edge of the bed. The back edge is the one behind the beam, away from the pen. The pockets are 6 mm in from the corners of the paper, so the top magnets find their own places.
- Set the pen on the top edge of the paper, in the middle, and press **Set zero here**, as usual.
- In the app, tick **Paper held by magnets**. The preview then shows the magnets, and the drawing stays 10 mm from the paper edges.
- Keep the top magnets under 4 mm tall: the pen carriage passes 6 mm above the bed.
- Paper longer than the bed hangs over the front edge. Its lower magnets then go on the row of pockets along the front edge.
- Nothing may sit on the 8 mm along each side edge: the Y gears pass 0.3 mm above it. On the standard bed, A6 sideways and postcards are wide enough to reach under the gears, so they must lie flat.

The pocket positions are worked out in `cad/magnets.py` from the list of paper sizes there. The pockets have been checked in CAD. They have not been printed or tested yet.

## Bed in four pieces

![The wide bed in four pieces, seen from underneath](../docs/images/bed-4-piece.png)

The wide bed is 240 x 240 mm, which fills a 256 mm print bed. [`stl/wide-bed-4-piece/`](stl/wide-bed-4-piece/) holds the same bed cut into four pieces of about 126 x 127 mm, with the magnet pockets in the same places. The pieces lock together without glue.

| File | Print |
|---|---|
| `10_bed_wide_back_left.stl`, `..._back_right.stl`, `..._front_left.stl`, `..._front_right.stl` | 1 each |
| `bed_key_normal.stl` | 8 |
| `bed_key_loose.stl`, `bed_key_tight.stl` | only if normal does not fit |

![A key above its pocket](../docs/images/bed-key.png)

How it holds together:

- **Keys.** Eight I-shaped keys press into pockets underneath that bridge the seams. The inner faces of a key's two heads lean in slightly, so the key pulls the two pieces together as it goes in.
- **Tabs.** Flat tabs in the lower half of the plate reach under the next piece, in both directions on every seam, so the bed can be picked up in one piece.
- **The teeth are not cut.** The seam across the bed sits in the gap between two teeth, and the tooth spacing carries on across the joint.

Printing:

- Print all four pieces on the same printer with the same settings and filament, teeth up, no supports. The top is only level across the seams if the pieces are the same thickness.
- Print the keys lying flat, as saved. Print one normal key first and try it in two pieces. It should go in with a firm push. If it drops in, use tight; if it will not go in, use loose.

Putting it together:

1. Lay the four pieces upside down on a flat table.
2. Push the two back pieces together, then the two front pieces, then push the two halves together. The tabs slide under the neighbouring piece.
3. Press a key into each of the eight pockets, with the face that was up on the printer going in first. Push until it sits below the surface: nothing may stand proud, because the bed slides on this side.
4. Turn the bed over. Run a finger across both seams and along both racks. The seams should feel like a scratch, not a step.

To take a key out, turn an M3 screw two turns into the hole in its middle and pull.

The pieces and keys have been checked in CAD: nothing overlaps, the top face is unbroken apart from the two seam lines, and all 101 teeth on each side are whole and evenly spaced. They have not been printed yet, so the fit of the keys and the level of the seams are untested. `python build_split_bed.py medium` makes the same set for the medium bed.

## Pen holder with a knob

![Pen holder with a knob](../docs/images/pen-holder-knob.png)

The standard pen holder clamps the pen with two M4 screws and a screwdriver. This one replaces it and is tightened by hand with one knob. Nothing else changes: it slides in the same pen carriage, and it fits under the pen spring cap.

Files are in [`stl/pen-holder-knob/`](stl/pen-holder-knob/): `7_pen_holder_knob.stl` and `pen_knob.stl`.

- You also need one M4 x 16 socket-head screw and one M4 nut.
- The screw turns in the nut, which sits in a six-sided pocket in the holder wall, so the thread is steel on steel. Its tip pushes a thin strip that is printed as part of the holder, and the strip presses the pen into the V groove. The strip spreads the push, so the pen is not dented.
- Print the holder standing, as it lies in the file, with no supports. Print the knob flat.
- To put it together: push the screw up through the knob until its head sits in the knob, with a drop of superglue under the head. Pass the screw through the hole in the holder from outside. Inside the holder, bend the strip away from the wall, thread the nut onto the screw behind the strip, and pull the knob to seat the nut in its pocket. A drop of superglue keeps the nut there.
- To change a pen: loosen the knob about one turn, swap the pen, rest its tip on the paper, and tighten by hand.
- Pens from 8 to about 13.5 mm thick fit. The standard holder takes pens about 1 mm thicker.
- Print the holder in PETG if you use pens thinner than 10 mm. The strip bends up to 6 mm for an 8 mm pen, which PLA may not stand for long.

Designed and checked in CAD, not printed yet.

## Pen spring cap

![Pen spring cap](../docs/images/pen-spring-cap.png)

The pen normally rests on the paper under its own weight. The spring cap is one extra printed part that presses onto the top of the pen carriage. Two thin arms push the pen holder (the orange sleeve in the picture) down like leaf springs. Nothing else changes.

Files are in [`stl/pen-spring-cap/`](stl/pen-spring-cap/).

- There are three stiffnesses: light, medium and firm, with arms 0.7, 0.9 and 1.1 mm thick. The calculated extra pen force in PETG is about 15, 30 and 55 g, on top of the roughly 25 g of the holder and pen. Start with medium.
- Print it flat as saved, with no supports. PETG is preferred. PLA is stiffer but may crack, mostly in the firm version.
- To fit it: take the pen out, press the cap onto the carriage until it sits flat, and put the pen back.
- It is held by a tight fit only. If it creeps upward, a strip of tape or a drop of glue on the back wall holds it.
- Keep the pen lift small, 2 to 3 mm, using the pen up angle in the app. The arms last longer the less they bend. The holder can rise at most 6 mm under the arms.
- Pens up to about 14 mm thick pass between the arms.

The cap has been checked for fit in CAD. It has not been printed or tested yet, and the forces are calculated, not measured.

## Regenerating the parts

The scripts need Python with [CadQuery](https://cadquery.readthedocs.io/):

```bash
pip install cadquery
```

Then, in `cad/`:

| Script | Writes |
|---|---|
| `python build_nema17.py` | `stl/nema17/`, `stl/common/`, `step/doodlebed-nema17.step` |
| `python build_nema14.py` | `stl/nema14/`, `stl/common/`, `step/doodlebed-nema14.step` |
| `python build_wide.py` (or `build_wide.py 14`) | `stl/wide-nema17/`, `step/doodlebed-wide-nema17.step` |
| `python build_wide.py medium` (or `build_wide.py medium 14`) | `stl/medium-nema17/`, `step/doodlebed-medium-nema17.step` |
| `python build_split_bed.py` (or `build_split_bed.py medium`) | `stl/wide-bed-4-piece/`, `step/doodlebed-wide-bed-4-piece.step` |
| `python build_spring_cap.py` | `stl/pen-spring-cap/`, `step/pen-spring-cap.step` |
| `python build_pen_holder.py` | `stl/pen-holder-knob/`, `step/pen-holder-knob.step` |

Each script starts from `cad/base.step`, which holds the frame, racks, pen carriage and bed, and reshapes or replaces the parts it needs. Motor size, tooth counts, clearances, extra width and spring thickness are named values at the top of each script. `magnets.py` adds the magnet pockets to every bed.
