"""Clip-on spring cap for the Doodlebed pen holder.

The pen sleeve only rests on the paper under its own weight. This cap
presses onto the top of the pen carriage (the fixed guide the sleeve slides in)
and pushes the sleeve down with two thin printed arms, like leaf springs.
Nothing else changes: same sleeve, same carriage, same servo.

Usage (needs `pip install cadquery`):

    python build_spring_cap.py

Writes  ../stl/pen-spring-cap/spring_cap_light.stl, _medium.stl, _firm.stl   (print these, as they lie)
        ../step/pen-spring-cap.step                        (cap on the carriage, for viewing)

How it works
  * a wall wraps round the top 5.5 mm of the carriage and a rim sits on its back wall
  * two arms run forward from that rim, LIFT_ROOM above the carriage top, so the sleeve
    can rise underneath them; they pass either side of the pen (15 mm apart)
  * each arm ends in a post (pad) that reaches PRELOAD below the carriage top; the sleeve's
    top edge pushes the pads up, so the arms press down even with the pen on the paper
  * when the servo lifts the sleeve the arms bend further and push harder

Rough pen force added with the pen down (PETG, calculated, not measured; PLA is about
half as much again), on top of the ~25 g the sleeve and pen weigh:
        light ~15 g    medium ~30 g    firm ~55 g
Print in PETG if you can: the arms bend a lot and PLA may crack, mostly at the firm setting.
Keep the pen lift small (2-3 mm is plenty): the less the arms bend, the longer they last.
The sleeve cannot rise more than LIFT_ROOM; beyond that it hits the arms.

Frame of the model (mm): X = along the gantry, Y = up, Z = towards the front.
"""
import os

import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "base.step")
STL = os.path.join(HERE, "..", "stl", "pen-spring-cap")
I_SERVO, I_PEN, I_HORN, I_CARRIAGE = 0, 6, 7, 9      # solids in base.step

TOP = 16.8            # top of the carriage and, with the pen down, of the sleeve
SKIRT = 5.5           # how far the wall reaches down the carriage
LIFT_ROOM = 6.0       # free height under the arms: the sleeve may rise this far
FIT = 0.25            # clearance to the carriage
PRELOAD = 1.5         # how far the sleeve pushes the pads up with the pen down
ARM_T = {"light": 0.7, "medium": 0.9, "firm": 1.1}   # arm thickness sets the force


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def prism(pts, y0, y1):
    """Polygon given as (x, z) points, extruded from y0 up to y1."""
    return cq.Workplane("XZ").polyline(pts).close().extrude(-(y1 - y0)).translate((0, y0, 0))


# outlines seen from above, as (x, z); the carriage is a box with its front-left corner cut off
OUTER = [(-13.0, 17.0), (13.0, 17.0), (13.0, 48.0), (-4.4, 48.0), (-13.0, 38.4)]
INNER = [(-11.25, 18.75), (11.25, 18.75), (11.25, 46.25), (-3.6, 46.25), (-11.25, 37.6)]


def cap(arm_t, carriage):
    RIM = LIFT_ROOM + arm_t                                      # height of the cap above the carriage top
    a0, a1 = TOP + LIFT_ROOM, TOP + RIM                          # the arms lie in the top face
    body = prism(OUTER, TOP - SKIRT, TOP + RIM).cut(prism(INNER, TOP - SKIRT - 1, TOP + RIM + 1))   # a hollow wall
    for dx, dz in ((0, 0), (FIT, 0), (-FIT, 0), (0, FIT), (0, -FIT)):   # room for the carriage itself
        body = body.cut(carriage.translate((dx, 0, dz)))
    body = body.union(box(-11.3, 11.3, TOP, TOP + RIM, 18.7, 20.2))      # rim on the back wall
    body = body.union(box(-4.4, 11.3, TOP + 0.7, TOP + RIM, 44.9, 46.3))  # bridge over the front
    body = body.cut(box(-4.6, 3.6, TOP - SKIRT - 1, TOP + 0.7, 43.0, 49.0))  # the pen screws pass here

    # right arm: straight, above the right wall, with a pad on the sleeve's front right corner
    body = body.union(box(7.6, 10.6, a0, a1, 20.1, 43.6)).union(box(6.4, 10.6, a0, a1, 40.6, 43.6))
    body = body.union(box(6.4, 9.3, TOP - PRELOAD, a0 + 0.01, 40.6, 43.6))
    # left arm: follows the cut-off corner, pad on the sleeve's slanted front left wall
    left = [(-10.6, 20.1), (-7.6, 20.1), (-7.6, 35.2), (-2.4, 40.2), (-1.2, 40.2), (-1.2, 43.3),
            (-4.2, 43.3), (-10.6, 37.2)]
    body = body.union(prism(left, a0, a1))
    body = body.union(box(-4.0, -1.2, TOP - PRELOAD, a0 + 0.01, 40.4, 43.3))

    # crush ribs front and back: the cap grips the carriage lengthways, where its walls are stiff,
    # and leaves the side walls alone so the sleeve keeps sliding freely
    for x in (-6.0, 6.0):
        body = body.union(box(x - 0.5, x + 0.5, TOP - SKIRT + 0.6, TOP - 0.3, 18.5, 19.1))
    for x in (6.0, 9.5):
        body = body.union(box(x - 0.5, x + 0.5, TOP - SKIRT + 0.6, TOP - 0.3, 45.9, 46.5))
    return body.clean()


def load():
    solids = cq.importers.importStep(SRC).solids().vals()
    return {k: cq.Workplane(obj=solids[i]) for k, i in
            (("servo", I_SERVO), ("sleeve", I_PEN), ("horn", I_HORN), ("carriage", I_CARRIAGE))}


def main():
    parts = load()
    os.makedirs(STL, exist_ok=True)
    caps = {}
    for name, t in ARM_T.items():
        c = caps[name] = cap(t, parts["carriage"])
        # lay it top face down, the way it prints: flat, no supports
        flat = c.rotate((0, 0, 0), (1, 0, 0), -90).translate((0, -32, TOP + LIFT_ROOM + t))
        cq.exporters.export(flat, os.path.join(STL, "spring_cap_%s.stl" % name),
                            tolerance=0.02, angularTolerance=0.1)
        print("%-7s arms %.1f mm  volume %.0f mm3" % (name, t, sum(s.Volume() for s in c.solids().vals())))
    assy = cq.Assembly(name="pen_spring_cap")
    assy.add(parts["carriage"], name="pen_carriage", color=cq.Color(0.6, 0.63, 0.68))
    assy.add(parts["sleeve"], name="pen_sleeve", color=cq.Color(0.95, 0.6, 0.2))
    assy.add(parts["servo"], name="servo", color=cq.Color(0.2, 0.4, 0.85))
    assy.add(parts["horn"], name="servo_arm", color=cq.Color(0.85, 0.25, 0.2))
    assy.add(caps["medium"], name="spring_cap_medium", color=cq.Color(0.1, 0.7, 0.45))
    out = os.path.join(HERE, "..", "step", "pen-spring-cap.step")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    assy.export(out)
    print("wrote", os.path.normpath(out))


if __name__ == "__main__":
    main()
