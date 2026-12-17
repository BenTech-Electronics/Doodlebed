"""Two-pen carriage: two pens side by side, changed by the one pen servo.

The servo sits between two pen holders and carries a straight double arm (the
two-sided horn from the servo bag). Each holder rests on one end of the arm:

    arm level      both pens up, UP_CLEAR above the paper
    arm tilted     the pen on the low side stands on the paper, the other is lifted

What is new
  * the carriage: the standard one plus its mirror image on the far side of the servo.
    It bolts to the same two holes in the X rack. The right-hand screw now lies under
    the arm, so its head sits in a recess and is reached through a hole in the front.
    The servo can no longer slide in from the side, so it goes in from the front and
    is held by two screws through its lugs. The double arm goes in first: upright, from
    below, then turned level; the servo shaft is then pushed into it.
  * two pen holders: the standard holder and its mirror image. The level arm lies just under
    the ledge of both; clamp each pen so that its tip is UP_CLEAR above the paper then
  * the same two holders with the hand knob of build_pen_holder.py

Unchanged: servo, X rack, spring cap (one on each holder, the right one mirrored in
the slicer), knob.

Usage (needs `pip install cadquery`):

    python build_twin_pen.py

Writes  ../stl/twin-pen/6_z_carriage_twin.stl             (prints standing, as it lies)
        ../stl/twin-pen/7_pen_holder_twin_L.stl, _R.stl   (print standing, as they lie)
        ../stl/twin-pen/7_pen_holder_knob_twin_L.stl, _R.stl
        ../stl/twin-pen/7_pen_holder_twin_snug10_L.stl ... (the same four holders with less play: 0.10 or 0.15 mm
                                                           of room on each side instead of 0.2)
        ../step/twin-pen.step                             (on the gantry, pen 1 down)
        ../../app/twin-data.js                            (how the pens move with the arm, for the simulator)

Frame of the model (mm): X = along the gantry, Y = up, Z = towards the front.
"""
import json
import math
import os

import cadquery as cq

import build_pen_holder as ph
import build_spring_cap as sc

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "base.step")
STL = os.path.join(HERE, "..", "stl", "twin-pen")
OUT = os.path.join(HERE, "..", "step", "twin-pen.step")
MOTION = os.path.join(HERE, "..", "..", "app", "twin-data.js")       # what the simulator in the app works from
I_SERVO, I_PEN, I_HORN, I_CARRIAGE, I_RACK, I_BEAM = 0, 6, 7, 9, 10, 14   # solids in base.step

# the standard carriage, as it is in base.step
RACK_HOLES = (-14.0, 26.0)       # x of the two screws into the X rack
HOLE_Y = -12.25
PLATE = (16.0, 20.5)             # back plate of the carriage, z
CUP_R = 11.0                     # outer radius of the cup round the holder
SLOT = (20.5, 24.0)              # z of the slot the arm passes through
SLOT_Y = -15.8                   # lower edge of that slot
LEDGE_Y = -9.8                   # underside of the ledge on the holder that the arm lifts
FRONT = 46.0
BED = -27.7

POCKET_X = 11.0                  # the servo sits between x = 11 and the same distance short of pen 2
LUGS_Y = ((-23.2, -18.2), (4.2, 9.8))    # the two seats the servo lugs lie on
LUG_Z = (30.6, 34.6, 37.2, 41.2) # seat behind the servo lugs (first to second value), wall in front of them (third to fourth)
SERVO_HOLES_Y = (-20.4, 6.8)     # the screw holes in the servo lugs

# the two-pen version
UP_CLEAR = 1.5       # both pens this far above the paper with the arm level
TILT = 20.0          # degrees the arm tilts to put one pen down
MARGIN = 1.0         # the arm must drop at least this far below the ledge of the pen on the paper
SLOT_DEEPER = 1.8    # the slot is cut this much lower, for the arm on its way down
HEAD_D, HEAD_H = 6.2, 3.0        # recess for the head of the right-hand M3 screw
ACCESS_D = 6.4       # hole in the front for that screw and its key
PILOT_D = 1.7        # holes for the two servo screws
SWING_R = 16.3       # room for the arm to swing into place when the servo goes in
PEN_D = 10.0         # pen in the pictures
HOLDER_R = 9.3       # the holder is a slot shape: two half circles of this radius,
HOLDER_Z = (30.0, 35.0)          # with their centres at these two z (pen 1; the cup round it has radius 9.5)
SNUG = (("snug10", 0.10), ("snug15", 0.05))      # tighter holders: 0.10 and 0.15 mm of room on each side instead of 0.2


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def cyl_z(d, z0, z1, x, y):
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(d / 2).extrude(z1 - z0)


def vol(a, b):
    return sum(s.Volume() for s in a.intersect(b).solids().vals())


def load():
    solids = cq.importers.importStep(SRC).solids().vals()
    return {k: cq.Workplane(obj=solids[i]) for k, i in
            (("servo", I_SERVO), ("sleeve", I_PEN), ("horn", I_HORN), ("carriage", I_CARRIAGE),
             ("rack", I_RACK), ("beam", I_BEAM))}


def axis(horn):
    """The servo shaft: x and y of the hub of the arm."""
    b = horn.val().BoundingBox()
    r = (b.ymax - b.ymin) / 2
    return b.xmax - r, (b.ymin + b.ymax) / 2


def mirror(w, ax):
    return w.mirror("YZ", (ax, 0, 0))


def sweep(ax, ay):
    """The room the right end of the arm needs to swing from straight down to level."""
    pts = [(ax, ay)] + [(ax + SWING_R * math.cos(math.radians(a)), ay + SWING_R * math.sin(math.radians(a)))
                        for a in range(-90, 1, 5)]
    fan = cq.Workplane("XY").workplane(offset=SLOT[0]).polyline(pts).close().extrude(SLOT[1] + 0.3 - SLOT[0])
    return fan.union(box(ax - 3.8, ax + 3.8, ay - SWING_R, ay, SLOT[0], SLOT[1] + 0.3))


def carriage(car, ax, ay):
    c = car.union(mirror(car, ax)).cut(sweep(ax, ay))
    x0, x1 = POCKET_X, 2 * ax - POCKET_X
    for y0, y1 in LUGS_Y:                                  # nothing in front of the servo lugs: it goes in from the front
        c = c.cut(box(x0, x1, y0 - 0.2, y1 + 0.2, LUG_Z[2], LUG_Z[3] + 0.2))
    y0, y1 = LUGS_Y[1]                                     # the upper seat as one solid bar, to take a screw
    c = c.union(box(x0, x1, y0 + 0.5, y1, LUG_Z[0], LUG_Z[1]))
    for y in SERVO_HOLES_Y:
        c = c.cut(cyl_z(PILOT_D, LUG_Z[0] - 1, LUG_Z[1] + 1, ax, y))
    for x in RACK_HOLES:                                   # the mirror images of the two rack holes: not used
        c = c.union(cyl_z(3.6, PLATE[0], PLATE[1], 2 * ax - x, HOLE_Y))
    c = c.cut(box(2 * ax + CUP_R, 2 * ax + 40, -40, 40, 0, 60))        # and the lug that held one of them
    deeper = box(9.4, 11.1, SLOT_Y - SLOT_DEEPER, SLOT_Y + 0.1, SLOT[0], SLOT[1])
    c = c.cut(deeper).cut(mirror(deeper, ax))
    x = RACK_HOLES[1]
    c = c.cut(cyl_z(3.3, PLATE[0] - 1, PLATE[1] + 1, x, HOLE_Y))
    c = c.cut(cyl_z(HEAD_D, PLATE[1] - HEAD_H, PLATE[1] + 0.01, x, HOLE_Y))
    c = c.cut(cyl_z(ACCESS_D, PLATE[1], FRONT + 1, x, HOLE_Y)).clean()
    if len(c.solids().vals()) != 1:
        raise RuntimeError("the carriage came out in more than one piece")
    return c


def snug(holder, grow):
    """The holder with its outside `grow` mm larger all round, so that it has less play in the carriage.
    Only the outer skin moves outwards: the inside, the height and the ledge stay as they are."""
    def stadium(r):
        return (cq.Workplane("XZ").workplane(offset=-60).center(0, (HOLDER_Z[0] + HOLDER_Z[1]) / 2)
                .slot2D(HOLDER_Z[1] - HOLDER_Z[0] + 2 * r, 2 * r, 90).extrude(-120))
    skin = holder.cut(stadium(HOLDER_R - 1.0))
    big = 200
    out = holder
    for sign in (-1, 1):                                   # the two straight sides move sideways
        side = skin.intersect(box(min(0, sign * big), max(0, sign * big), -big, big, HOLDER_Z[0], HOLDER_Z[1]))
        out = out.union(side.translate((sign * grow, 0, 0)))
    f = (HOLDER_R + grow) / HOLDER_R
    for z, z0, z1 in ((HOLDER_Z[0], -big, HOLDER_Z[0]), (HOLDER_Z[1], HOLDER_Z[1], big)):   # the round ends move outwards from their centre
        end = skin.intersect(box(-big, big, -big, big, z0, z1))
        m = cq.Matrix([[f, 0, 0, 0], [0, 1, 0, 0], [0, 0, f, (1 - f) * z]])
        out = out.union(cq.Workplane(obj=end.val().transformGeometry(m)))
    arm = box(-big, big, -big, LEDGE_Y + 0.3, -big, SLOT[1] + 0.3)       # where the arm works: exactly as it was
    out = out.cut(arm).union(holder.intersect(arm)).clean()
    if len(out.solids().vals()) != 1:
        raise RuntimeError("the snug holder came out in more than one piece")
    return out


def rest(holder, arm):
    """How high the holder sits when it rests on the arm (0 = as drawn in base.step)."""
    lo, hi = -9.0, 9.0
    for _ in range(14):
        mid = (lo + hi) / 2
        if vol(holder.translate((0, mid, 0)), arm) > 1e-4:
            lo = mid
        else:
            hi = mid
    return hi


def pen(x, lift):
    z = ph.V_APEX + ph.V_RISE * PEN_D / 2
    tip = BED + lift
    body = cq.Workplane("XZ").workplane(offset=-(tip + 8)).center(x, z).circle(PEN_D / 2).extrude(-120)
    cone = cq.Solid.makeCone(0.4, PEN_D / 2, 8, pnt=cq.Vector(x, tip, z), dir=cq.Vector(0, 1, 0))
    return body.union(cq.Workplane(obj=cone))


class Twin:
    def __init__(self):
        p = self.parts = load()
        self.ax, self.ay = axis(p["horn"])
        self.car = carriage(p["carriage"], self.ax, self.ay)
        self.arm0 = p["horn"].union(mirror(p["horn"], self.ax)).clean()
        # The holders are kept where a pen stands on the paper: UP_CLEAR below where the level arm holds them.
        self.low = rest(p["sleeve"], self.arm0) - UP_CLEAR
        place = lambda w: w.translate((0, self.low, 0))
        self.left = place(p["sleeve"])
        self.right = mirror(self.left, self.ax)
        self.knob_left = place(ph.holder(p["sleeve"]))
        self.knob_right = mirror(self.knob_left, self.ax)
        self.snug = {}                                     # name -> (left, right, knob left, knob right)
        for name, grow in SNUG:
            l = snug(p["sleeve"], grow)
            k = place(ph.holder(l))
            l = place(l)
            self.snug[name] = (l, mirror(l, self.ax), k, mirror(k, self.ax))
        x = RACK_HOLES[1]
        self.head = cyl_z(5.5, PLATE[1] - HEAD_H, PLATE[1], x, HOLE_Y)

    def arm(self, deg):
        """deg > 0 lowers the left end (pen 1 down), deg < 0 the right end."""
        return self.arm0.rotate((self.ax, self.ay, 0), (self.ax, self.ay, 1), deg)

    def state(self, deg, left=None, right=None):
        """The arm and the two holders in place. A pen that is down stands on the paper (lift 0)."""
        left, right = left or self.left, right or self.right
        a = self.arm(deg)
        hl, hr = rest(left, a), rest(right, a)
        if deg > 0:
            hl = self.down(hl)
        if deg < 0:
            hr = self.down(hr)
        return a, left.translate((0, hl, 0)), right.translate((0, hr, 0)), hl, hr

    @staticmethod
    def down(h):
        if h > -MARGIN:
            raise RuntimeError("the arm only drops %.1f mm below the pen on the paper" % -h)
        return 0.0

    def check(self):
        p = self.parts
        cap = sc.cap(sc.ARM_T["medium"], p["carriage"])
        caps = cap.union(mirror(cap, self.ax))
        if vol(caps, self.car) > vol(cap, p["carriage"]) * 2 + 0.01 or vol(caps, p["servo"]) > 0.01:
            raise RuntimeError("the spring caps do not fit the two-pen carriage")
        if vol(cap, mirror(cap, self.ax)) > 0.01:
            raise RuntimeError("the two spring caps run into each other")
        if vol(p["servo"], self.car) > 0.01:
            raise RuntimeError("the servo does not fit the carriage")
        for name, (l, r, kl, kr) in self.snug.items():         # the tighter holders: free in the cup over the whole travel,
            for h in (l, r, kl, kr):                           # and resting on the arm at the same height
                for dy in (-3.0, 0.0, 3.0, 6.0):
                    if vol(h.translate((0, dy, 0)), self.car) > 0.01:
                        raise RuntimeError("the %s holder touches the carriage" % name)
            for deg in (-TILT, 0.0, TILT):
                a = self.arm(deg)
                if abs(rest(l, a) - rest(self.left, a)) > 0.01 or abs(rest(r, a) - rest(self.right, a)) > 0.01:
                    raise RuntimeError("the %s holder sits at another height on the arm" % name)
        upright = self.arm(-90)
        for dy in range(-40, 1, 4):                          # fitting: the arm goes in from below, upright,
            if vol(upright.translate((0, dy, 0)), self.car) > 0.01:
                raise RuntimeError("the arm cannot be pushed in from below: it catches %d mm short" % -dy)
        for deg in range(0, 91, 5):                          # is turned level,
            v = vol(self.arm(-deg), self.car)
            if v > 0.01:
                raise RuntimeError("the arm cannot swing into place: it catches at %d degrees (%.2f mm3)" % (deg, v))
        for dz in range(0, 33, 2):                           # and the servo comes in from the front
            if vol(p["servo"].translate((0, 0, dz)), self.car) > 0.01:
                raise RuntimeError("the servo cannot be pushed in from the front: it catches %d mm short" % dz)
        top = 0.0
        for left, right, knob in ((self.left, self.right, False), (self.knob_left, self.knob_right, True)):
            for deg in (0.0, TILT, -TILT):
                a, hl, hr, yl, yr = self.state(deg, left, right)
                top = max(top, yl, yr)
                pairs = [("arm", a, "carriage", self.car), ("arm", a, "screw head", self.head),
                         ("arm", a, "servo", p["servo"]),
                         ("left holder", hl, "carriage", self.car), ("right holder", hr, "carriage", self.car),
                         ("left holder", hl, "screw head", self.head), ("right holder", hr, "screw head", self.head),
                         ("left holder", hl, "servo", p["servo"]), ("right holder", hr, "servo", p["servo"]),
                         ("left holder", hl, "arm", a), ("right holder", hr, "arm", a)]
                if knob:
                    for pen_d in (ph.PEN_MIN, 13.6):
                        s1, k1 = ph.placed(pen_d, yl)
                        s2, k2 = ph.placed(pen_d, yr)
                        k1, k2 = s1.union(k1), mirror(s2.union(k2), self.ax)
                        pairs += [("left knob", k1, "carriage", self.car), ("right knob", k2, "carriage", self.car),
                                  ("left knob", k1, "servo", p["servo"]), ("right knob", k2, "servo", p["servo"]),
                                  ("left knob", k1, "spring cap", caps), ("right knob", k2, "spring cap", caps),
                                  ("left knob", k1, "right knob", k2)]
                for n1, o1, n2, o2 in pairs:
                    v = vol(o1, o2)
                    if v > 0.01:
                        raise RuntimeError("at %+.0f degrees the %s runs into the %s (%.2f mm3)" % (deg, n1, n2, v))
        if top > sc.LIFT_ROOM - self.low - 0.3:
            raise RuntimeError("the parked pen rises %.1f mm: too far for the spring cap" % top)
        return top


    def motion(self, limit=40.0, step=2.5):
        """Measured on the model, for each tilt of the arm: how high each holder rests on it (below 0
        the arm has dropped away under a pen that stands on the paper) and what the arm runs into."""
        p = self.parts
        rows = []
        for i in range(int(round(2 * limit / step)) + 1):
            deg = -limit + i * step
            a = self.arm(deg)
            hit = [n for n, o in (("carriage", self.car), ("servo", p["servo"]), ("screw head", self.head))
                   if vol(a, o) > 0.01]
            rows.append({"deg": deg, "left": round(rest(self.left, a), 2), "right": round(rest(self.right, a), 2),
                         "hits": hit})
        b, ab = self.car.val().BoundingBox(), self.arm0.val().BoundingBox()
        return {"pens_apart": round(2 * self.ax, 2), "shaft": [round(self.ax, 2), round(self.ay, 2)],
                "arm_length": round(ab.xmax - ab.xmin, 2), "paper": BED, "cap_room": round(sc.LIFT_ROOM - self.low, 2),
                "up_clear": UP_CLEAR, "tilt": TILT, "carriage": [round(b.xmin, 2), round(b.xmax, 2)],
                "carriage_y": [round(b.ymin, 2), round(b.ymax, 2)], "ledge": round(LEDGE_Y + self.low, 2),
                "rows": rows}


def standing(w):
    s = w.rotate((0, 0, 0), (1, 0, 0), 90)                 # Y up becomes Z up: the way it prints
    b = s.val().BoundingBox()
    return s.translate((-(b.xmin + b.xmax) / 2, -(b.ymin + b.ymax) / 2, -b.zmin))


def assembly(t, deg):
    a, hl, hr, yl, yr = t.state(deg)
    p = t.parts
    assy = cq.Assembly(name="twin_pen")
    assy.add(t.car, name="pen_carriage_twin", color=cq.Color(0.62, 0.65, 0.7))
    assy.add(p["servo"], name="servo", color=cq.Color(0.2, 0.4, 0.85))
    assy.add(a, name="servo_arm_double", color=cq.Color(0.85, 0.25, 0.2))
    assy.add(hl, name="pen_holder_L", color=cq.Color(0.95, 0.6, 0.2))
    assy.add(hr, name="pen_holder_R", color=cq.Color(0.95, 0.6, 0.2))
    assy.add(pen(0, yl), name="pen_1", color=cq.Color(0.1, 0.6, 0.5))
    assy.add(pen(2 * t.ax, yr), name="pen_2", color=cq.Color(0.8, 0.3, 0.5))
    assy.add(p["rack"], name="x_rack", color=cq.Color(0.85, 0.85, 0.82))
    assy.add(p["beam"], name="beam", color=cq.Color(0.3, 0.32, 0.36))
    return assy


def main():
    t = Twin()
    top = t.check()
    os.makedirs(STL, exist_ok=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    for name, part in (("6_z_carriage_twin", t.car), ("7_pen_holder_twin_L", t.left), ("7_pen_holder_twin_R", t.right),
                       ("7_pen_holder_knob_twin_L", t.knob_left), ("7_pen_holder_knob_twin_R", t.knob_right)):
        cq.exporters.export(standing(part), os.path.join(STL, name + ".stl"), tolerance=0.02, angularTolerance=0.1)
    for tag, (l, r, kl, kr) in t.snug.items():
        for name, part in (("7_pen_holder_twin_%s_L", l), ("7_pen_holder_twin_%s_R", r),
                           ("7_pen_holder_knob_twin_%s_L", kl), ("7_pen_holder_knob_twin_%s_R", kr)):
            cq.exporters.export(standing(part), os.path.join(STL, name % tag + ".stl"), tolerance=0.02, angularTolerance=0.1)
        bb = l.val().BoundingBox()
        print("%s holder: %.2f x %.2f mm outside" % (tag, bb.xmax - bb.xmin, bb.zmax - bb.zmin))
    b = t.car.val().BoundingBox()
    a = t.arm(TILT)
    print("pens %.1f mm apart; carriage %.1f mm wide; a pen on the paper has its holder %.2f mm lower than the one-pen design" % (2 * t.ax, b.xmax - b.xmin, -t.low))
    print("arm level: both pens %.1f mm up; tilted %.0f degrees: one pen down, the other %.1f mm up, "
          "arm %.1f mm below the ledge of the pen that is down" % (UP_CLEAR, TILT, top, -rest(t.left, a)))
    assembly(t, TILT).export(OUT)
    print("wrote", os.path.normpath(OUT))
    with open(MOTION, "w", encoding="utf-8") as f:
        f.write("// Generated by hardware/cad/build_twin_pen.py from the CAD model. Do not edit.\n"
                "// The two-pen carriage, in mm: for each tilt of the servo arm, how high each pen holder rests on it.\n"
                "var TWIN_DATA = " + json.dumps(t.motion(), indent=1) + ";\n"
                "if (typeof module !== \"undefined\" && module.exports) module.exports = TWIN_DATA;\n")
    print("wrote", os.path.normpath(MOTION))


if __name__ == "__main__":
    main()
