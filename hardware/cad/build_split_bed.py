"""Build a larger bed in four pieces that lock together, for printers too small for the whole bed.

Usage (needs `pip install cadquery`):

    python build_split_bed.py           # the wide bed (239 x 240 mm) as four pieces of about 120 x 120 mm
    python build_split_bed.py medium    # the medium bed (226 x 216 mm) as four pieces

Starts from the bed that build_wide.py makes, magnet pockets included, and cuts it
once down the middle and once across.

How the pieces hold together, without glue:

  keys      Eight I-shaped keys are pressed into pockets underneath that bridge the
            seams. The inner faces of a key's two heads lean in a little, so the key
            pulls the two pieces together as it goes in. Keys come in three fits.
  tabs      Flat tabs in the lower half of the plate reach under the next piece, in
            both directions on every seam, so the bed can be picked up in one piece.

The seam across the bed goes through both racks. It sits exactly in the gap between
two teeth, so no tooth is cut and the tooth spacing carries on across the joint.

Nothing shows on top except two thin straight lines: the key pockets stop 1 mm below
the top face, and the tabs are in the lower half.

Writes  ../stl/<size>-bed-4-piece/*.stl             four bed pieces and the key in three fits
        ../step/doodlebed-<size>-bed-4-piece.step   the assembled bed with its eight keys
"""
import os
import sys

import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_wide as bw
import magnets

box, cyl_y = bw.base.box, bw.base.cyl_y

OUT = os.path.join(HERE, "..", "step", "doodlebed-%s-bed-4-piece.step" % bw.SIZE)
STL = os.path.join(HERE, "..", "stl", "%s-bed-4-piece" % bw.SIZE)

GAP_X = 0.1          # gap left at the lengthwise seam, so print swell does not make the bed wider
                     # (the seam across the bed has none: a slightly wide tooth gap is harmless, a narrow one binds)
FOOT = (0.3, 0.4)    # step cut along every bottom edge that meets another part, for the squashed first layers

# keys and their pockets: an I shape lying across the seam
KEY_T = 2.9          # key thickness
POCKET_T = 3.0       # pocket depth; the plate above it is 1 mm thick
WEB_W = 7.0          # width of the middle bar
HEAD_W = 14.0        # width of the two heads
HEAD_IN = 7.0        # seam to the inner face of a head
HEAD_OUT = 12.0      # seam to the end of the key
SIDE_CLEAR = 0.2     # clearance on the faces that do not do the pulling
# seam to the inner face of a key head, as extra over HEAD_IN: (at the top of the key, at its bottom).
# The top goes in first. Less is tighter.
FITS = {"loose": (0.40, 0.20), "normal": (0.30, 0.10), "tight": (0.20, 0.00)}
PULL_HOLE = 2.6      # hole in the key: turn an M3 screw into it to pull the key out again

# tabs that reach under the next piece
TAB_W, TAB_L, TAB_T = 10.0, 6.0, 2.0
TAB_CLEAR = (0.2, 0.3, 0.15)     # at the sides, at the end, above


def bone(axis, cx, cz, web_w, head_w, l_in, l_out, y0, y1):
    """An I shape lying flat, its long axis along `axis` ("x" or "z"), centred on (cx, cz)."""
    def rect(a0, a1, w):
        if axis == "x":
            return box(cx + a0, cx + a1, y0, y1, cz - w / 2, cz + w / 2)
        return box(cx - w / 2, cx + w / 2, y0, y1, cz + a0, cz + a1)
    return rect(-l_out, l_out, web_w).union(rect(l_in, l_out, head_w)).union(rect(-l_out, -l_in, head_w))


def pocket(axis, cx, cz, y0):
    foot_w, foot_h = FOOT
    main = bone(axis, cx, cz, WEB_W, HEAD_W, HEAD_IN, HEAD_OUT, y0 - 0.01, y0 + POCKET_T)
    mouth = bone(axis, cx, cz, WEB_W + 2 * foot_w, HEAD_W + 2 * foot_w, HEAD_IN - foot_w, HEAD_OUT + foot_w,
                 y0 - 0.01, y0 + foot_h)
    return main.union(mouth)


def key(fit):
    """A key along X, its bottom face on y = 0 and its centre on the origin."""
    top, bottom = FITS[fit]
    end = HEAD_OUT - SIDE_CLEAR
    body = box(-end, end, 0, KEY_T, -(WEB_W / 2 - SIDE_CLEAR), WEB_W / 2 - SIDE_CLEAR)
    head = (cq.Workplane("XY")
            .polyline([(HEAD_IN + bottom, 0), (end, 0), (end, KEY_T), (HEAD_IN + top, KEY_T)]).close()
            .extrude(HEAD_W / 2 - SIDE_CLEAR, both=True))
    body = body.union(head).union(head.mirror("YZ"))
    return body.cut(cyl_y(PULL_HOLE / 2, -1, KEY_T + 1))


def place_key(shape, axis, cx, cz, y0):
    if axis == "z":
        shape = shape.rotate((0, 0, 0), (0, 1, 0), 90)
    return shape.translate((cx, y0, cz))


def tooth_gap_near(bed, z_want):
    """The middle of the gap between two rack teeth that is nearest to z_want."""
    bb = bed.val().BoundingBox()
    probe = box(bb.xmax - 1.5, bb.xmax - 0.5, bb.ymax - 0.9, bb.ymax - 0.7, bb.zmin - 1, bb.zmax + 1)
    centres = sorted(s.Center().z for s in bed.intersect(probe).solids().vals())
    gaps = [(a + b) / 2 for a, b in zip(centres, centres[1:])]
    return min(gaps, key=lambda z: abs(z - z_want))


def build():
    parts = {name: shape for name, shape, colour, changed in bw.build()}
    bed = next(shape for name, shape in parts.items() if name.startswith("10_bed"))
    bed, n_magnets = magnets.add_pockets(bed, bw.SIZE)
    bb = bed.val().BoundingBox()
    y0, zb, width, length = bb.ymin, bb.zmin, bb.xlen, bb.zlen
    zc = tooth_gap_near(bed, (bb.zmin + bb.zmax) / 2)
    foot_w, foot_h = FOOT

    # where the keys go: (axis of the key, x, z)
    spots = [("x", 0.0, zb + length * f) for f in (1 / 8, 3 / 8, 5 / 8, 7 / 8)]
    spots += [("z", width * f, zc) for f in (-0.41, -1 / 8, 1 / 8, 0.41)]
    before = bed.val().Volume()
    cuts = None
    for axis, cx, cz in spots:
        p = pocket(axis, cx, cz, y0)
        cuts = p if cuts is None else cuts.union(p)
    bed = bed.cut(cuts)
    if abs((before - bed.val().Volume()) - cuts.intersect(box(-999, 999, y0, 999, -999, 999)).val().Volume()) > 1.0:
        raise RuntimeError("a key pocket overlaps a magnet pocket")

    # the step along the bottom edges of both seams
    bed = bed.cut(box(-GAP_X / 2 - foot_w, GAP_X / 2 + foot_w, y0 - 0.01, y0 + foot_h, zb - 1, bb.zmax + 1))
    bed = bed.cut(box(bb.xmin - 1, bb.xmax + 1, y0 - 0.01, y0 + foot_h, zc - foot_w, zc + foot_w))

    big = 999.0
    pieces = {
        "back_left": bed.intersect(box(-big, -GAP_X / 2, -big, big, -big, zc)),
        "back_right": bed.intersect(box(GAP_X / 2, big, -big, big, -big, zc)),
        "front_left": bed.intersect(box(-big, -GAP_X / 2, -big, big, zc, big)),
        "front_right": bed.intersect(box(GAP_X / 2, big, -big, big, zc, big)),
    }

    def tab(giver, taker, axis, pos, sign):
        """A tab on `giver` at `pos` along the seam, reaching in direction `sign` under `taker`."""
        side, end, above = TAB_CLEAR
        if axis == "x":      # crosses the lengthwise seam, reaching along X
            a0 = sign * GAP_X / 2
            solid = box(*sorted((a0 - sign * 0.5, a0 + sign * TAB_L)), y0, y0 + TAB_T, pos - TAB_W / 2, pos + TAB_W / 2)
            hole = box(*sorted((a0, a0 + sign * (TAB_L + end))), y0 - 0.01, y0 + TAB_T + above,
                       pos - TAB_W / 2 - side, pos + TAB_W / 2 + side)
        else:                # crosses the seam across the bed, reaching along Z
            solid = box(pos - TAB_W / 2, pos + TAB_W / 2, y0, y0 + TAB_T, *sorted((zc - sign * 0.5, zc + sign * TAB_L)))
            hole = box(pos - TAB_W / 2 - side, pos + TAB_W / 2 + side, y0 - 0.01, y0 + TAB_T + above,
                       *sorted((zc, zc + sign * (TAB_L + end))))
        pieces[giver] = pieces[giver].union(solid)
        pieces[taker] = pieces[taker].cut(hole)

    # lengthwise seam: two tabs on each half, one in each direction
    tab("back_right", "back_left", "x", zb + 0.05 * length, -1)
    tab("back_left", "back_right", "x", zb + 0.25 * length, +1)
    tab("front_left", "front_right", "x", zb + 0.75 * length, +1)
    tab("front_right", "front_left", "x", zb + 0.95 * length, -1)
    # seam across the bed: the same on each side
    for s, side in ((-1, "left"), (1, "right")):
        tab("front_" + side, "back_" + side, "z", s * 0.05 * width, -1)
        tab("back_" + side, "front_" + side, "z", s * 0.27 * width, +1)

    pieces = {name: shape.clean() for name, shape in pieces.items()}
    keys = {fit: key(fit) for fit in FITS}
    placed = [place_key(keys["normal"], axis, cx, cz, y0) for axis, cx, cz in spots]
    return pieces, keys, placed, dict(zc=zc, zb=zb, magnets=n_magnets, spots=spots)


def main():
    pieces, keys, placed, info = build()
    name = "10_bed_%s_" % bw.SIZE
    os.makedirs(STL, exist_ok=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    assy = cq.Assembly(name="doodlebed_%s_bed_4_piece" % bw.SIZE)
    print("seam across the bed at %.2f mm from the back edge; %d magnet pockets" % (info["zc"] - info["zb"], info["magnets"]))
    for part, shape in pieces.items():
        cq.exporters.export(shape, os.path.join(STL, name + part + ".stl"), tolerance=0.02, angularTolerance=0.1)
        assy.add(shape, name=name + part, color=cq.Color(0.6, 0.6, 0.62))
        b = shape.val().BoundingBox()
        print("%-26s %.1f x %.1f x %.1f mm" % (name + part, b.xlen, b.ylen, b.zlen))
    for fit, shape in keys.items():
        cq.exporters.export(shape, os.path.join(STL, "bed_key_%s.stl" % fit), tolerance=0.02, angularTolerance=0.1)
    for i, shape in enumerate(placed):
        assy.add(shape, name="bed_key_%d" % (i + 1), color=cq.Color(0.45, 0.4, 0.8))
    assy.export(OUT)
    print("wrote", os.path.normpath(OUT))


if __name__ == "__main__":
    main()
