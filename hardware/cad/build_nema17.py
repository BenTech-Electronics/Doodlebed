"""Build the Doodlebed parts for NEMA 17 motors.

Usage (needs `pip install cadquery`):

    python build_nema17.py

Reads   base.step                       the base model (frame, racks, pen carriage, bed)
Writes  ../step/doodlebed-nema17.step   full assembly, for viewing
        ../stl/nema17/*.stl             the parts that depend on the motor size
        ../stl/common/*.stl             the parts every build shares

The bed gets its magnet pockets from magnets.py.

Frame of the model (mm): X = along the gantry, Y = up, Z = along the bed.
The X motor shaft is the Z axis through the origin; the table is at y = -33.5.
"""
import math
import os

import cadquery as cq

import magnets

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "base.step")
OUT = os.path.join(HERE, "..", "step", "doodlebed-nema17.step")
STL = os.path.join(HERE, "..", "stl")

# ---------------------------------------------------------------- parameters
# NEMA 17 motor
BODY = 42.3          # square body size
BODY_LEN = 40.0      # only used for the dummy motor / clearance check
HOLE_PITCH = 31.0    # M3 mounting pattern
PILOT_D = 22.0       # raised boss on the motor face
PILOT_H = 2.0
SHAFT_D = 5.0
SHAFT_LEN = 22.0     # dummy only; 20-24 mm shafts all work

# printed-part clearances
PILOT_CLR_D = PILOT_D + 0.5
M3_CLR_D = 3.4
M3_HEAD_D = 6.4      # socket head counterbore
M3_CSK_D = 6.6       # countersunk head
BORE_D = SHAFT_D + 0.15
NUT_AF = 5.8         # M3 nut pocket width (5.5 AF + clearance)
NUT_T = 2.7          # M3 nut pocket thickness

# gears (measured from the rack: module 0.75, 20 deg)
MODULE = 0.75
PA = math.radians(20)
X_TEETH = 20         # same teeth as the base pinion
Y_TEETH = 48         # 2.4 times the X pinion: lifts the Y shaft so the motor clears the table
Y_RACK_PITCH_Y = -28.5
Y_AXIS_Z = -33.0
Y_AXIS_Y = Y_RACK_PITCH_Y + MODULE * Y_TEETH / 2     # -10.5
MESH_ADJ = 1.5       # +- travel of the Y motor slots

# indices of the solids inside base.step
I_SERVO, I_XPINION, I_BED, I_PEN, I_HORN = 0, 1, 3, 6, 7
I_PLATE_R, I_ZCARR, I_XRACK, I_PLATE_L, I_BEAM = 8, 9, 10, 12, 14


# ------------------------------------------------------------------- helpers
def box(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False)
            .translate((x0, y0, z0)))


def cyl_z(r, z0, z1, x=0.0, y=0.0):
    return cq.Workplane("XY").circle(r).extrude(z1 - z0).translate((x, y, z0))


def cyl_x(r, x0, x1, y=0.0, z=0.0):
    return (cq.Workplane("YZ").circle(r).extrude(x1 - x0).translate((x0, y, z)))


def cyl_y(r, y0, y1, x=0.0, z=0.0):
    # XZ workplane normal is -Y, so extrude negative to go +Y
    return (cq.Workplane("XZ").circle(r).extrude(-(y1 - y0)).translate((x, y0, z)))


def slot_x(r, adj, x0, x1, y, z):
    """Obround hole along X, elongated +-adj in Y."""
    return (cq.Workplane("YZ").center(y, z).slot2D(2 * adj + 2 * r, 2 * r, 0)
            .extrude(x1 - x0).translate((x0, 0, 0)))


def involute_gear(teeth, width, backlash=0.05):
    """Spur gear on the XY plane, axis Z, from z=0 to z=width."""
    rp = MODULE * teeth / 2
    rb = rp * math.cos(PA)
    ra = rp + MODULE
    rf = rp - 1.25 * MODULE
    inv = lambda a: math.tan(a) - a
    half = math.pi / (2 * teeth) - backlash / (2 * rp)   # half tooth angle at pitch
    r_start = max(rb, rf)
    n = 10
    flank = []
    for i in range(n + 1):
        r = r_start + (ra - r_start) * i / n
        a = math.acos(min(1.0, rb / r))
        flank.append((r, half + inv(PA) - inv(a)))       # angle from tooth centre
    V = lambda r, a: cq.Vector(r * math.cos(a), r * math.sin(a), 0)
    edges = []
    for t in range(teeth):
        c = 2 * math.pi * t / teeth
        nxt = c + 2 * math.pi / teeth
        rising = [V(r, c - th) for r, th in flank]
        falling = [V(r, c + th) for r, th in reversed(flank)]
        root_a, root_b = V(rf, c - flank[0][1]), V(rf, c + flank[0][1])
        # with this many teeth the root circle lies outside the base circle, so the
        # flank starts on the root circle and the radial root lines have no length
        if (rising[0] - root_a).Length > 1e-6:
            edges.append(cq.Edge.makeLine(root_a, rising[0]))
        edges.append(cq.Edge.makeSpline(rising))
        edges.append(cq.Edge.makeLine(rising[-1], falling[0]))
        edges.append(cq.Edge.makeSpline(falling))
        if (root_b - falling[-1]).Length > 1e-6:
            edges.append(cq.Edge.makeLine(falling[-1], root_b))
        edges.append(cq.Edge.makeLine(root_b, V(rf, nxt - flank[0][1])))
    face = cq.Face.makeFromWires(cq.Wire.assembleEdges(edges))
    return cq.Workplane(obj=cq.Solid.extrudeLinear(face, cq.Vector(0, 0, width)))


def nema_z():
    """Dummy motor: mounting face on z=0, shaft pointing +Z."""
    m = box(-BODY / 2, BODY / 2, -BODY / 2, BODY / 2, -BODY_LEN, 0)
    m = m.union(cyl_z(PILOT_D / 2, 0, PILOT_H)).union(cyl_z(SHAFT_D / 2, 0, SHAFT_LEN))
    return m


def mirror_x(wp):
    return wp.mirror("YZ")


# ------------------------------------------------------------------ the parts
def build():
    src = cq.importers.importStep(SRC).solids().vals()
    S = lambda i: cq.Workplane(obj=src[i])
    h = HOLE_PITCH / 2

    # --- part 1, main beam: the 28BYJ pocket in the back wall becomes a NEMA 17 face
    beam = S(I_BEAM).union(box(-20, 20, -8.8, 23, -11, -5))       # fill pocket + M4 ear slots
    beam = beam.cut(cyl_z(PILOT_CLR_D / 2, -11.1, -0.3))           # pilot boss / shaft window
    for sx in (-1, 1):
        beam = beam.cut(cyl_z(M3_CLR_D / 2, -11.1, -4.9, sx * h, h))        # upper: socket head
        beam = beam.cut(cyl_z(M3_CLR_D / 2, -11.1, -4.4, sx * h, -h))       # lower: countersunk,
        cone = (cq.Workplane("XY").circle(M3_CLR_D / 2)                    # sits under the rack
                .workplane(offset=(M3_CSK_D - M3_CLR_D) / 2).circle(M3_CSK_D / 2).loft()
                .translate((sx * h, -h, -4.5 - (M3_CSK_D - M3_CLR_D) / 2)))
        beam = beam.cut(cone)
        beam = beam.cut(cyl_z(M3_CSK_D / 2, -4.5, 16.1, sx * h, -h))        # head access past rail

    # --- part 5, X pinion: base teeth, new hub with round bore + M3 clamp screw
    xp = S(I_XPINION).union(cyl_z(4.0, 0, 13)).union(cyl_z(7.5, -4.6, 0.01))
    xp = xp.cut(cyl_z(BORE_D / 2, -5, 14))
    xp = xp.cut(cyl_y(1.6, 0, 8, 0, -2.4))                                   # set screw, radial +Y
    xp = xp.cut(box(-NUT_AF / 2, NUT_AF / 2, 3.3, 3.3 + NUT_T, -4.7, -2.4 + NUT_AF / 2))

    # --- parts 2/3, side plates: tall flange with slotted NEMA 17 pattern
    yy, zz = Y_AXIS_Y, Y_AXIS_Z
    top = yy + h + MESH_ADJ + M3_HEAD_D / 2 + 2.3
    plate = S(I_PLATE_R).union(box(80, 88, -33.5, top, -54, -12.5))
    plate = plate.cut(slot_x(PILOT_CLR_D / 2, MESH_ADJ, 79, 89, yy, zz))
    for dy in (-h, h):
        for dz in (-h, h):
            plate = plate.cut(slot_x(M3_CLR_D / 2, MESH_ADJ, 79, 89, yy + dy, zz + dz))
            plate = plate.cut(slot_x(M3_HEAD_D / 2, MESH_ADJ, 79.9, 83.4, yy + dy, zz + dz))
    plate = plate.cut(cyl_y(2.0, yy, top + 1, 83.0, zz))                      # hex key access
    plate_r, plate_l = plate, mirror_x(plate)

    # --- parts 8/9, Y pinions: new 48T gear, hub sits inside the plate opening
    yp = involute_gear(Y_TEETH, 8.0).rotate((0, 0, 0), (0, 0, 1), 180.0 / Y_TEETH)  # in phase with bed rack
    yp = yp.union(cyl_z(8.0, 7.99, 14.1))
    yp = yp.cut(cyl_z(BORE_D / 2, -1, 15))
    yp = yp.cut(cyl_y(1.6, 0, 9, 0, 11.5))
    yp = yp.cut(box(-NUT_AF / 2, NUT_AF / 2, 3.4, 3.4 + NUT_T, 11.5 - NUT_AF / 2, 14.2))
    # gear axis Z -> X, teeth at x 71.5..79.5, hub 79.5..85.6, set screw up at x=83
    yp = yp.rotate((0, 0, 0), (0, 1, 0), 90).rotate((0, 0, 0), (1, 0, 0), -90)
    ypin_r = yp.translate((71.5, yy, zz))
    ypin_l = mirror_x(ypin_r)

    # --- dummy motors
    mx = nema_z().translate((0, 0, -11))
    my_r = nema_z().rotate((0, 0, 0), (0, 1, 0), -90).translate((88, yy, zz))
    my_l = mirror_x(my_r)

    grey, dark, red, blue = (cq.Color(0.6, 0.63, 0.68), cq.Color(0.2, 0.2, 0.22),
                             cq.Color(0.85, 0.25, 0.2), cq.Color(0.2, 0.4, 0.85))
    parts = [  # name, shape, colour, changed?
        ("1_beam_nema17", beam, grey, True),
        ("2_side_plate_L_nema17", plate_l, grey, True),
        ("3_side_plate_R_nema17", plate_r, grey, True),
        ("4_x_rack", S(I_XRACK), grey, False),
        ("5_x_pinion_20T_nema17", xp, red, True),
        ("6_z_carriage", S(I_ZCARR), grey, False),
        ("7_pen_holder", S(I_PEN), grey, False),
        ("8_y_pinion_48T_L_nema17", ypin_l, red, True),
        ("9_y_pinion_48T_R_nema17", ypin_r, red, True),
        ("10_bed", S(I_BED), grey, False),
        ("servo_horn", S(I_HORN), blue, False),
        ("motor_Z_sg90", S(I_SERVO), blue, False),
        ("motor_X_nema17", mx, dark, False),
        ("motor_Ya_nema17", my_l, dark, False),
        ("motor_Yb_nema17", my_r, dark, False),
    ]
    return parts


def main():
    parts = build()
    assy = cq.Assembly(name="doodlebed_nema17")
    for sub in ("nema17", "common"):
        os.makedirs(os.path.join(STL, sub), exist_ok=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    for name, shape, colour, changed in parts:
        if name == "10_bed":
            shape, n = magnets.add_pockets(shape, "standard")
            print("10_bed: %d magnet pockets" % n)
        assy.add(shape, name=name, color=colour)
        if name[0].isdigit():                       # a printed part (motors and servo are not)
            cq.exporters.export(shape, os.path.join(STL, "nema17" if changed else "common", name + ".stl"),
                                tolerance=0.02, angularTolerance=0.1)
    assy.export(OUT)
    print("wrote", os.path.normpath(OUT))


if __name__ == "__main__":
    main()
