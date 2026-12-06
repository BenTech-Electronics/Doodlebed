"""Pen holder with one hand knob, in place of the two M4 clamp screws.

The standard pen holder (the sleeve that slides in the pen carriage) clamps the pen
with two screws that need a screwdriver and cut their own thread in the plastic.
This one is tightened by hand:

  * one M4 x 16 socket-head screw with a printed knob on its head
  * the screw turns in an M4 nut that sits in a six-sided pocket in the sleeve wall,
    so the thread is steel on steel
  * its tip pushes a thin strip, printed as part of the sleeve, and the strip presses
    the pen into the V groove on the other side, without denting it

Nothing else changes: same pen carriage, same servo. The screw passes through the
slot the carriage already has, and the knob stays below the pen spring cap.

Usage (needs `pip install cadquery`):

    python build_pen_holder.py

Writes  ../stl/pen-holder-knob/7_pen_holder_knob.stl   (prints standing, as it lies, no supports)
        ../stl/pen-holder-knob/pen_knob.stl            (prints flat, as it lies)
        ../step/pen-holder-knob.step                   (on the carriage, for viewing)

Pens from PEN_MIN to about 13.5 mm thick fit. Print the sleeve in PETG if you use
pens thinner than 10 mm: the strip bends up to 6 mm, which PLA may not stand for long.

Frame of the model (mm): X = along the gantry, Y = up, Z = towards the front.
"""
import math
import os

import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "base.step")
STL = os.path.join(HERE, "..", "stl", "pen-holder-knob")
OUT = os.path.join(HERE, "..", "step", "pen-holder-knob.step")
I_SERVO, I_PEN, I_HORN, I_CARRIAGE = 0, 6, 7, 9      # solids in base.step

# the sleeve as it is in base.step
WALL_IN, WALL_OUT = 39.75, 44.3     # inner and outer face of the wall the screws go through
OLD_HOLES = (-15.3, 8.7)            # heights of the two old screw holes
OLD_HOLE_D = 3.9
V_APEX, V_RISE = 24.0, 1.13         # the pen's centre sits at V_APEX + V_RISE * radius
BOTTOM, TOP = -23.3, 16.8
CARRIAGE_FRONT = 46.0               # outer face of the carriage wall the screw passes through

# the new clamp
SCREW_Y = -10.0      # height of the screw: low, so the knob stays under the pen spring cap
SCREW_LEN = 16.0     # M4 x 16, socket head
HOLE_D = 4.4
NUT_AF, NUT_T = 7.2, 3.3            # pocket for an M4 nut (7 mm across flats, 3.2 thick)
STRIP_T = 0.8        # thickness of the strip
STRIP_GAP = 0.45     # between the strip and the wall
STRIP_W = 10.0
STRIP_ROOT = 4.0     # the strip is joined to the wall over this height, at the top
KNOB_D, KNOB_H = 16.0, 8.0
KNOB_SEAT = 2.5      # knob material under the screw head
HEAD_D, SHAFT_D = 7.3, 4.3
PEN_MIN = 8.0
LIFT = 6.0           # the sleeve may rise this far


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def cyl_z(d, z0, z1, x=0.0, y=0.0, sides=0):
    w = cq.Workplane("XY").workplane(offset=z0).center(x, y)
    return (w.polygon(sides, d) if sides else w.circle(d / 2)).extrude(z1 - z0)


def holder(sleeve):
    h = sleeve
    for y in OLD_HOLES:                                              # close the two old holes
        h = h.union(cyl_z(OLD_HOLE_D, WALL_IN, WALL_OUT, 0, y))
    h = h.cut(cyl_z(HOLE_D, WALL_IN - 1, WALL_OUT + 1, 0, SCREW_Y))
    h = h.cut(cyl_z(NUT_AF / math.cos(math.pi / 6), WALL_IN - 0.01, WALL_IN + NUT_T, 0, SCREW_Y, 6))
    z1 = WALL_IN - STRIP_GAP
    strip = box(-STRIP_W / 2, STRIP_W / 2, BOTTOM, TOP, z1 - STRIP_T, z1)
    root = box(-STRIP_W / 2, STRIP_W / 2, TOP - STRIP_ROOT, TOP, z1 - STRIP_T, WALL_IN + 0.1)
    h = h.union(strip).union(root).clean()
    if len(h.solids().vals()) != 1:
        raise RuntimeError("the sleeve came out in more than one piece")
    return h


def knob():
    """The knob, its underside on z = 0 and the screw along +Z from below."""
    k = cyl_z(KNOB_D, 0, KNOB_H)
    k = k.cut(cyl_z(HEAD_D, KNOB_SEAT, KNOB_H + 1)).cut(cyl_z(SHAFT_D, -1, KNOB_SEAT + 1))
    for i in range(8):                                               # finger grooves
        a = i * math.pi / 4
        k = k.cut(cyl_z(4.4, -1, KNOB_H + 1, (KNOB_D / 2 + 1.2) * math.cos(a), (KNOB_D / 2 + 1.2) * math.sin(a)))
    return k.clean()


def tip_z(pen_d):
    """Where the screw tip is when it holds a pen of this diameter."""
    return min(WALL_IN - STRIP_GAP, V_APEX + (V_RISE + 1) * pen_d / 2 + STRIP_T)


def placed(pen_d, lift=0.0):
    """Screw and knob in place for a pen of this diameter, with the sleeve lifted by `lift`."""
    t = tip_z(pen_d)
    screw = cyl_z(4.0, t, t + SCREW_LEN, 0, SCREW_Y).union(cyl_z(7.0, t + SCREW_LEN, t + SCREW_LEN + 4, 0, SCREW_Y))
    k = knob().translate((0, SCREW_Y, t + SCREW_LEN - KNOB_SEAT))
    return screw.translate((0, lift, 0)), k.translate((0, lift, 0))


def load():
    solids = cq.importers.importStep(SRC).solids().vals()
    return {k: cq.Workplane(obj=solids[i]) for k, i in
            (("servo", I_SERVO), ("sleeve", I_PEN), ("horn", I_HORN), ("carriage", I_CARRIAGE))}


def check(parts, h):
    """The knob and screw must clear the carriage, the servo and the spring cap for every pen and lift."""
    import build_spring_cap as sc
    cap = sc.cap(sc.ARM_T["medium"], parts["carriage"])
    worst = {}
    for pen_d in (PEN_MIN, 10.0, 12.0, 13.6):
        for lift in (0.0, LIFT):
            screw, k = placed(pen_d, lift)
            for name, other in (("carriage", parts["carriage"]), ("servo", parts["servo"]), ("spring cap", cap)):
                v = sum(s.Volume() for s in screw.union(k).intersect(other).solids().vals())
                worst[name] = max(worst.get(name, 0.0), v)
            gap = tip_z(pen_d) + SCREW_LEN - KNOB_SEAT - CARRIAGE_FRONT
            worst["gap"] = min(worst.get("gap", 99.0), gap)
    for name in ("carriage", "servo", "spring cap"):
        if worst[name] > 0.01:
            raise RuntimeError("the knob or screw runs into the %s (%.1f mm3)" % (name, worst[name]))
    if worst["gap"] < 0.5:
        raise RuntimeError("the knob touches the carriage with the thinnest pen")
    grown = sum(s.Volume() for s in h.intersect(parts["carriage"]).solids().vals())
    before = sum(s.Volume() for s in parts["sleeve"].intersect(parts["carriage"]).solids().vals())
    if grown > before + 0.01:
        raise RuntimeError("the new sleeve does not fit the carriage")
    return worst["gap"]


def main():
    parts = load()
    h, k = holder(parts["sleeve"]), knob()
    gap = check(parts, h)
    os.makedirs(STL, exist_ok=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    standing = h.rotate((0, 0, 0), (1, 0, 0), 90)                   # Y up becomes Z up: the way it prints
    standing = standing.translate((0, 0, -standing.val().BoundingBox().zmin))
    cq.exporters.export(standing, os.path.join(STL, "7_pen_holder_knob.stl"), tolerance=0.02, angularTolerance=0.1)
    cq.exporters.export(k, os.path.join(STL, "pen_knob.stl"), tolerance=0.02, angularTolerance=0.1)
    bend = WALL_IN - STRIP_GAP - tip_z(PEN_MIN)
    reach = TOP - STRIP_ROOT - SCREW_Y
    print("pens %.0f to %.1f mm; strip bends up to %.1f mm (strain %.1f %%); knob clears the carriage by %.1f mm or more"
          % (PEN_MIN, 2 * (WALL_IN - STRIP_GAP - STRIP_T - V_APEX) / (V_RISE + 1), bend,
             100 * 3 * STRIP_T * bend / (2 * reach * reach), gap))
    screw, kp = placed(10.0)
    assy = cq.Assembly(name="pen_holder_with_knob")
    assy.add(parts["carriage"], name="pen_carriage", color=cq.Color(0.6, 0.63, 0.68))
    assy.add(h, name="pen_holder_knob", color=cq.Color(0.95, 0.6, 0.2))
    assy.add(parts["servo"], name="servo", color=cq.Color(0.2, 0.4, 0.85))
    assy.add(parts["horn"], name="servo_arm", color=cq.Color(0.85, 0.25, 0.2))
    assy.add(screw, name="screw_M4x16", color=cq.Color(0.75, 0.75, 0.78))
    assy.add(kp, name="pen_knob", color=cq.Color(0.1, 0.7, 0.45))
    assy.export(OUT)
    print("wrote", os.path.normpath(OUT))


if __name__ == "__main__":
    main()
