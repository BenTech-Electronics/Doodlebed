"""Build the wide Doodlebed: a larger bed and a longer X axis, for bigger paper.

Usage (needs `pip install cadquery`):

    python build_wide.py          # NEMA 17 parts (default)
    python build_wide.py 14       # NEMA 14 parts

Starts from the NEMA build (build_nema17.py or build_nema14.py) and stretches three parts:

    beam     longer by EXTRA_X                       -> 240 mm
    X rack   longer by RACK_PITCHES tooth pitches    -> 240 mm
    bed      wider by EXTRA_X, longer by BED_PITCHES -> 239 x 240 mm

Everything else is the same part as in the normal build; the side plates, Y
pinions and Y motors simply sit EXTRA_X / 2 further out on each side.

Drawing area: about 218 x 154 mm (was 138 x 74), enough for A5 paper sideways.
The largest part is 240 mm long, which fits a 256 mm print bed (Bambu Lab A1).

Writes  ../step/doodlebed-wide-nema17.step   full assembly, for viewing
        ../stl/wide-nema17/*.stl             the three stretched parts

How a part is stretched: it is cut at a plane where its shape repeats, the two
halves are moved apart, and the gap is filled with copies of the slice next to
the cut. For the racks the slice is a whole number of teeth, so the teeth run
on without a break.
"""
import importlib
import math
import os
import sys

import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))
MOTOR = sys.argv[1] if len(sys.argv) > 1 else "17"
sys.path.insert(0, HERE)
base = importlib.import_module("build_nema" + MOTOR)

OUT = os.path.join(HERE, "..", "step", "doodlebed-wide-nema%s.step" % MOTOR)
STL = os.path.join(HERE, "..", "stl", "wide-nema%s" % MOTOR)
PITCH = base.MODULE * math.pi          # rack tooth pitch, 2.356 mm

EXTRA_X = 80.0                         # extra width of beam and bed
RACK_PITCHES = 34                      # extra X rack length, in teeth (80.1 mm)
BED_PITCHES = 34                       # extra bed length, in teeth (80.1 mm)
BIG = 400.0


def slab(axis, lo, hi):
    """Everything between lo and hi along one axis."""
    lim = {"x": (-BIG, BIG), "y": (-BIG, BIG), "z": (-BIG, BIG)}
    lim[axis] = (lo, hi)
    return base.box(*lim["x"], *lim["y"], *lim["z"])


def shift(wp, axis, d):
    return wp.translate({"x": (d, 0, 0), "y": (0, d, 0), "z": (0, 0, d)}[axis])


def stretch(wp, axis, cut, extra, pieces):
    """Insert `extra` mm at `cut`, filled with `pieces` copies of the slice just below the cut.
    Everything above the cut moves up by `extra`."""
    t = extra / pieces
    out = wp.intersect(slab(axis, -BIG, cut))
    tile = wp.intersect(slab(axis, cut - t, cut))
    for k in range(1, pieces + 1):
        out = out.union(shift(tile, axis, k * t))
    return out.union(shift(wp.intersect(slab(axis, cut, BIG)), axis, extra)).clean()


def build():
    parts = {name: (shape, colour, changed) for name, shape, colour, changed in base.build()}
    get = lambda key: next(v for k, v in parts.items() if key in k)
    half = EXTRA_X / 2

    # beam: plain between the motor mount (|x| < 28) and the end sockets (|x| > 70)
    beam = get("1_beam")[0]
    beam = stretch(beam, "x", 60.0, half, 2)
    beam = shift(stretch(beam, "x", -40.0, half, 2), "x", -half)

    # X rack: plain teeth from 12 to 33 pitches out on both sides; the pen carriage mount is in the middle
    n = RACK_PITCHES // 2
    rack = get("x_rack")[0]
    rack = stretch(rack, "x", 31 * PITCH, n * PITCH, 1)        # copies teeth 14..31
    rack = shift(stretch(rack, "x", -14 * PITCH, n * PITCH, 1), "x", -n * PITCH)   # copies -31..-14

    # bed: a plain plate across the middle, toothed edges all along its length
    bed = get("10_bed")[0]
    z0 = bed.val().BoundingBox().zmin
    bed = stretch(bed, "x", 30.0, half, 2)
    bed = shift(stretch(bed, "x", -half + 10.0, half, 2), "x", -half)
    bed = stretch(bed, "z", z0 + 40 * PITCH, BED_PITCHES * PITCH, 2)

    out = []
    for name, (shape, colour, changed) in parts.items():
        if "1_beam" in name:
            out.append(("1_beam_wide", beam, colour, True))
        elif "x_rack" in name:
            out.append(("4_x_rack_wide", rack, colour, True))
        elif "10_bed" in name:
            out.append(("10_bed_wide", bed, colour, True))
        elif any(k in name for k in ("plate_L", "pinion_48T_L", "pinion_40T_L", "motor_Ya")):
            out.append((name, shift(shape, "x", -half), colour, False))
        elif any(k in name for k in ("plate_R", "pinion_48T_R", "pinion_40T_R", "motor_Yb")):
            out.append((name, shift(shape, "x", half), colour, False))
        else:
            out.append((name, shape, colour, False))
    return out


def main():
    parts = build()
    assy = cq.Assembly(name="doodlebed_wide")
    os.makedirs(STL, exist_ok=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    for name, shape, colour, changed in parts:
        assy.add(shape, name=name, color=colour)
        if changed:
            cq.exporters.export(shape, os.path.join(STL, name + ".stl"),
                                tolerance=0.02, angularTolerance=0.1)
            b = shape.val().BoundingBox()
            print("%-16s %.1f x %.1f x %.1f mm" % (name, b.xlen, b.ylen, b.zlen))
    assy.export(OUT)
    print("wrote", os.path.normpath(OUT))


if __name__ == "__main__":
    main()
