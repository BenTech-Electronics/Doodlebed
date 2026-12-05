"""Magnet pockets in the bed, for holding the paper down.

A 5 mm magnet is glued into a pocket from underneath; a second magnet goes on
top of the paper. The pockets stop short of the top face, so the bed stays
smooth to draw on and a magnet can never be pulled out upward.

The paper lies with its top edge on the pen start line, START mm from the back
edge of the bed, centred left to right. Every paper size in PAPERS gets four
pockets, INSET mm in from its corners. Two things move a pocket away from a
corner:

  - the Y gears pass 0.3 mm above a strip along each side edge, so nothing
    may sit there; pockets are kept clear of it
  - paper longer than the bed hangs over the front edge; its lower magnets
    use a row along the front edge instead

The app places the magnets by the same rule when "Paper held by magnets" is on.
"""
import math

import cadquery as cq

POCKET_D = 5.2       # for 5 mm magnets, 1 to 3 mm thick
SKIN = 0.6           # plate left above a pocket
PLATE = 4.0          # thickness of the bed plate
START = 74.0         # back edge of the bed to the top edge of the paper
INSET = 6.0          # paper edge to pocket centre
GEAR_STRIP = 8.0     # width of the strip the Y gears pass over, from each side edge
SIDE_CLEAR = 6.0     # gear strip to pocket centre, at least
FRONT = 5.5          # front edge of the bed to the centre of the front row

PAPERS = {           # width x length in mm, as the paper lies on the bed
    "standard": [(74, 105), (105, 74), (105, 148), (148, 105)],                  # A7 and A6
    "medium": [(105, 148), (148, 105), (148, 210), (210, 148), (210, 297)],      # A6, A5, A4 upright
    "wide": [(105, 148), (148, 105), (148, 210), (210, 148), (210, 297)],
}


def positions(size, width, length):
    """Pocket centres as (distance from the centre line, distance from the back edge)."""
    out = set()
    for w, h in PAPERS[size]:
        x = min(w / 2 - INSET, width / 2 - GEAR_STRIP - SIDE_CLEAR)
        low = START + min(h - INSET, length - START - FRONT)
        for u in (START + INSET, low):
            out.add((round(x, 1), round(u, 1)))
            out.add((round(-x, 1), round(u, 1)))
    return sorted(out, key=lambda p: (p[1], p[0]))


def add_pockets(bed, size):
    """Cut the pockets for `size` into a bed. Returns the new bed and the pocket count."""
    bb = bed.val().BoundingBox()
    depth = PLATE - SKIN
    spots = positions(size, bb.xlen, bb.zlen)
    before = bed.val().Volume()
    for x, u in spots:
        pocket = cq.Workplane("XZ").circle(POCKET_D / 2).extrude(-depth)      # XZ faces -Y, so this goes up
        bed = bed.cut(pocket.translate((x, bb.ymin, bb.zmin + u)))
    removed = before - bed.val().Volume()
    expected = len(spots) * math.pi * (POCKET_D / 2) ** 2 * depth
    if abs(removed - expected) > 0.01 * expected:
        raise RuntimeError("magnet pockets overlap something: removed %.1f mm3, expected %.1f" % (removed, expected))
    return bed, len(spots)
