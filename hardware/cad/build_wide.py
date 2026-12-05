"""Build the larger Doodlebeds: a bigger bed and a longer X axis, for bigger paper.

Usage (needs `pip install cadquery`):

    python build_wide.py                # wide, NEMA 17 parts (default)
    python build_wide.py medium         # medium, NEMA 17 parts
    python build_wide.py 14             # wide, NEMA 14 parts
    python build_wide.py medium 14      # medium, NEMA 14 parts

Starts from the NEMA build (build_nema17.py or build_nema14.py) and stretches three parts.
How far is set per size in SIZES:

              beam      X rack    bed              drawing area
    medium    227 mm    226 mm    226 x 216 mm     204 x 130 mm
    wide      240 mm    240 mm    239 x 240 mm     218 x 154 mm

Medium is as narrow as it can be with A4 paper (210 mm wide) still lying clear
of the Y gears, and is easier to print on a 256 mm print bed than wide.

Everything else is the same part as in the normal build; the side plates, Y
pinions and Y motors simply sit further out on each side.

Writes  ../step/doodlebed-<size>-nema17.step   full assembly, for viewing
        ../stl/<size>-nema17/*.stl             the three stretched parts

How a part is stretched: it is cut at a plane where its shape repeats, the two
halves are moved apart, and the gap is filled with copies of the slice next to
the cut. For the racks the slice is a whole number of teeth, so the teeth run
on without a break. The bed then gets its magnet pockets from magnets.py.
"""
import importlib
import math
import os
import sys

import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import magnets

SIZES = {            # extra width (mm), extra X rack teeth, extra bed teeth
    "medium": (67.0, 28, 24),
    "wide": (80.0, 34, 34),
}
ARGS = sys.argv[1:]
MOTOR = next((a for a in ARGS if a in ("14", "17")), "17")
SIZE = next((a for a in ARGS if a in SIZES), "wide")
base = importlib.import_module("build_nema" + MOTOR)

OUT = os.path.join(HERE, "..", "step", "doodlebed-%s-nema%s.step" % (SIZE, MOTOR))
STL = os.path.join(HERE, "..", "stl", "%s-nema%s" % (SIZE, MOTOR))
PITCH = base.MODULE * math.pi          # rack tooth pitch, 2.356 mm

EXTRA_X, RACK_PITCHES, BED_PITCHES = SIZES[SIZE]    # RACK_PITCHES and BED_PITCHES must be even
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
    rack = stretch(rack, "x", 31 * PITCH, n * PITCH, 1)        # copies the n teeth before tooth 31
    rack = shift(stretch(rack, "x", -14 * PITCH, n * PITCH, 1), "x", -n * PITCH)   # copies the n teeth before tooth -14

    # bed: a plain plate across the middle, toothed edges all along its length
    bed = get("10_bed")[0]
    z0 = bed.val().BoundingBox().zmin
    bed = stretch(bed, "x", 30.0, half, 2)
    bed = shift(stretch(bed, "x", -half + 10.0, half, 2), "x", -half)
    bed = stretch(bed, "z", z0 + 40 * PITCH, BED_PITCHES * PITCH, 2)

    out = []
    for name, (shape, colour, changed) in parts.items():
        if "1_beam" in name:
            out.append(("1_beam_" + SIZE, beam, colour, True))
        elif "x_rack" in name:
            out.append(("4_x_rack_" + SIZE, rack, colour, True))
        elif "10_bed" in name:
            out.append(("10_bed_" + SIZE, bed, colour, True))
        elif any(k in name for k in ("plate_L", "pinion_48T_L", "pinion_40T_L", "motor_Ya")):
            out.append((name, shift(shape, "x", -half), colour, False))
        elif any(k in name for k in ("plate_R", "pinion_48T_R", "pinion_40T_R", "motor_Yb")):
            out.append((name, shift(shape, "x", half), colour, False))
        else:
            out.append((name, shape, colour, False))
    return out


def main():
    parts = build()
    assy = cq.Assembly(name="doodlebed_" + SIZE)
    os.makedirs(STL, exist_ok=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    for name, shape, colour, changed in parts:
        if name.startswith("10_bed"):
            shape, n = magnets.add_pockets(shape, SIZE)
            print("%s: %d magnet pockets" % (name, n))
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
