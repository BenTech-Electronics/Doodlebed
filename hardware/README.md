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
| 1 | Beam | `1_beam_*.stl` | `nema17/`, `nema14/` or `wide-nema17/` |
| 2 | Side plate, left | `2_side_plate_L_*.stl` | `nema17/` or `nema14/` |
| 3 | Side plate, right | `3_side_plate_R_*.stl` | `nema17/` or `nema14/` |
| 4 | X rack | `4_x_rack*.stl` | `common/` or `wide-nema17/` |
| 5 | X pinion, 20 teeth | `5_x_pinion_20T_*.stl` | `nema17/` or `nema14/` |
| 6 | Pen carriage | `6_z_carriage.stl` | `common/` |
| 7 | Pen holder | `7_pen_holder.stl` | `common/` |
| 8 | Y pinion, left | `8_y_pinion_*_L_*.stl` | `nema17/` (48 teeth) or `nema14/` (40 teeth) |
| 9 | Y pinion, right | `9_y_pinion_*_R_*.stl` | `nema17/` (48 teeth) or `nema14/` (40 teeth) |
| 10 | Bed | `10_bed*.stl` | `common/` or `wide-nema17/` |

## What to print

| Build | Folders |
|---|---|
| Standard, NEMA 17 | all of `nema17/` and `common/` |
| Standard, NEMA 14 | all of `nema14/` and `common/` |
| Wide, NEMA 17 | all of `wide-nema17/`; parts 2, 3, 5, 8, 9 from `nema17/`; parts 6, 7 from `common/` |
| Wide, NEMA 14 | Run `python build_wide.py 14` in `cad/` to generate the three wide parts, then as above with `nema14/` |

The files are saved in the position the parts have in the machine. Lay each one flat in the slicer. No supports are needed. More in the [build guide](../docs/build-guide.md).

## Sizes

| | Standard | Wide |
|---|---|---|
| Drawing area | 138 x 74 mm | 218 x 154 mm |
| Beam and X rack | 160 mm | 240 mm |
| Bed | 159 x 160 mm | 239 x 240 mm |

The racks are module 0.75. The wide racks are longer by whole teeth, so the tooth pitch is the same and the firmware needs no change.

The NEMA 17 and NEMA 14 sets are not interchangeable: changing motor size means reprinting the beam, the side plates and the pinions.

The Y pinions are larger than the X pinion (48 or 40 teeth against 20) so that the Y motors clear the table. Y therefore moves further per motor turn than X; the firmware allows for it through `Y_PINION_TEETH`.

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
| `python build_spring_cap.py` | `stl/pen-spring-cap/`, `step/pen-spring-cap.step` |

Each script starts from `cad/base.step`, which holds the frame, racks, pen carriage and bed, and reshapes or replaces the parts it needs. Motor size, tooth counts, clearances, extra width and spring thickness are named values at the top of each script.
