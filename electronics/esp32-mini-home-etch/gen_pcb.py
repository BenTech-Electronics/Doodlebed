"""Generate the compact home-etchable Doodlebed controller, placed and routed.

A single-sided board meant to be drawn onto copper clad with a resist pen by
the plotter itself, etched and drilled at home:

  * ESP32-S3 Super Mini (18 x 23.5 mm, 2 x 9 pins) plugged into socket strips
  * three TMC2209 stepsticks in sockets (X, Ya, Yb), standalone mode
  * no wire links: the layout is routed by hand (ROUTES below) so that only
    four crossings remain, each bridged by a 0-ohm 1206 resistor (JP1..JP4)
    soldered on the copper side, hopping over exactly one track
  * 1 mm tracks, 0.7 mm gaps, large oval pads, right-angle tracks only

Run with KiCad's bundled Python (needs `pcbnew`, KiCad 9 or 10):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 gen_pcb.py

Coordinates are mm from the top-left corner, component side up. All copper is
on the bottom layer. The copper on the far side of a jumper has its own net
name (GND_X, GND_YA, GND_SV, +12V_IN) so KiCad's rule check covers the hops.
"""
import json
import os
import sys

import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I

HERE = os.path.dirname(os.path.abspath(__file__))
FPLIB = os.environ.get("KICAD_FOOTPRINTS",
                       "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints")
NAME = "doodlebed-mini"
OUT = os.path.join(HERE, NAME + ".kicad_pcb")

W, H = 58.5, 72.5
OX, OY = 100.0, 60.0
HOLES = [(46.0, 3.2), (3.0, 69.5), (37.0, 69.6)]
HOLE_FP = "MountingHole_2.2mm_M2"

TRACK, CLEAR = 1.0, 0.7
JP_PITCH, JP_ALONG, JP_ACROSS = 3.5, 0.9, 1.8      # 0-ohm 1206 hop: pad centres and pad size

SOCK9 = "Connector_PinSocket_2.54mm:PinSocket_1x09_P2.54mm_Vertical"
STICK = "Module:Pololu_Breakout-16_15.2x20.3mm"
HDR3 = "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical"
HDR4 = "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical"
C1206 = "Capacitor_SMD:C_1206_3216Metric_Pad1.33x1.80mm_HandSolder"
JUMPER = "JUMPER"                                  # built here, not a library footprint
BOTTOM = {"C2", "C3", "C4", "D1", "D2"}            # library SMD parts, on the copper side

# ESP32-S3 Super Mini seen from above with the USB-C connector at the top,
# each header listed from the USB end down.
MINI_LEFT = ["TX", "RX", "IO1", "IO2", "IO3", "IO4", "IO5", "IO6", "IO7"]
MINI_RIGHT = ["5V", "GND", "3V3", "IO13", "IO12", "IO11", "IO10", "IO9", "IO8"]
GPIO = {"X_DIR": "IO13", "X_STEP": "IO12", "X_EN": "IO11",
        "YA_DIR": "IO10", "YA_STEP": "IO9", "YA_EN": "IO8",
        "YB_DIR": "IO7", "YB_STEP": "IO6", "YB_EN": "IO5",
        "SERVO1": "RX"}                            # RX is GPIO44; UART0 is not used (USB serial)
MINI = {"GND": "GND", "5V": "5V_MCU", "3V3": "+3V3"}
MINI.update({pin: net for net, pin in GPIO.items()})
A1 = {str(i + 1): MINI[n] for i, n in enumerate(MINI_RIGHT) if n in MINI}
A2 = {str(i + 1): MINI[n] for i, n in enumerate(MINI_LEFT) if n in MINI}
PIN_NAMES = {"A1": MINI_RIGHT, "A2": MINI_LEFT}

MX, MY = 5.5, 8.0                         # top pin of the Super Mini's left header
ROW = 12.7
# left pin of the signal (upper) row of each stepstick: X and Ya stacked on the
# right, Yb on the left under the Super Mini
STICKS = [(31.0, MY + 3 * 2.54), (31.0, MY + 3 * 2.54 + ROW + 12.0), (MX, 37.3)]


def stick(p, gnd):
    """TMC2209 stepstick, standalone. MS1/MS2 are left open (internal pull-downs: 1/8
    microstepping), as are CLK, PDN and the second ground pin, which the module joins itself."""
    return {"2": "+3V3", "3": p + "_1B", "4": p + "_1A", "5": p + "_2A", "6": p + "_2B",
            "7": gnd, "8": "+12V", "9": p + "_EN", "15": p + "_STEP", "16": p + "_DIR"}


def motor(p):          # same order as the stepstick pins right above the header
    return {"1": p + "_1B", "2": p + "_1A", "3": p + "_2A", "4": p + "_2B"}


def driver(i, ref, hdr, cap, p, gnd):
    """Stepstick, its motor header right below, and a 1206 on the copper side under GND/VM."""
    x, y = STICKS[i]
    return [(ref, STICK, "TMC2209 " + p.capitalize(), x, y + ROW, 90, stick(p, gnd)),
            (hdr, HDR4, "Motor " + p.capitalize(), x + 5.08, y + ROW + 3.6, 90, motor(p)),
            (cap, C1206, "10uF 25V", x + 16.51, y + ROW + 3.4, 0, {"1": gnd, "2": "+12V"})]


XR = {"3v3": 50.95, "vm": 52.7, "gnd": 54.45, "5v": 56.2}   # vertical lanes right of the drivers
Y_VM, Y_GND, Y_5V = 62.86, 65.4, 67.94                       # rails along the bottom

# ref, footprint, value, x, y, rotation, {pad: net}
PARTS = [
    ("A1", SOCK9, "ESP32-S3 Super Mini, right header", MX + 15.24, MY, 0, A1),
    ("A2", SOCK9, "ESP32-S3 Super Mini, left header", MX, MY, 0, A2),
    *driver(0, "U2", "J6", "C2", "X", "GND_X"),
    *driver(1, "U3", "J7", "C3", "YA", "GND_YA"),
    *driver(2, "U4", "J8", "C4", "YB", "GND"),
    # power: 12 V in -> D1 (reverse polarity) -> +12V -> buck -> +5V -> D2 -> Super Mini 5V pin
    ("J1", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
     "12V 2A", 8.0, 61.5, 0, {"1": "VIN", "2": "GND"}),            # wire entry faces the bottom edge
    ("D1", "Diode_SMD:D_SMA", "SS34", 13.5, 58.0, 180, {"1": "+12V_IN", "2": "VIN"}),
    ("C1", "Capacitor_THT:CP_Radial_D10.0mm_P5.00mm", "470uF 25V", 30.0, 60.4, -90,
     {"1": "+12V", "2": "GND"}),
    ("U5", "Converter_DCDC:Converter_DCDC_RECOM_R-78E-0.5_THT", "K7805-1000R3", 44.0, Y_VM, -90,
     {"1": "+12V", "2": "GND", "3": "+5V"}),
    ("D2", "Diode_SMD:D_SOD-123", "B5819W", 23.25, 6.0, 0, {"1": "5V_MCU", "2": "+5V"}),
    ("J3", HDR3, "Servo Z", 26.0, 3.0, 90, {"1": "SERVO1", "2": "+5V", "3": "GND_SV"}),
    # the four hops: x, y is the middle, rotation 0 = lying left-right, 90 = up-down
    ("JP1", JUMPER, "0R 1206", XR["vm"], STICKS[0][1] + ROW + 6.0, 0, {"1": "GND_X", "2": "GND"}),
    ("JP2", JUMPER, "0R 1206", XR["vm"], STICKS[1][1] + ROW + 6.0, 0, {"1": "GND_YA", "2": "GND"}),
    ("JP3", JUMPER, "0R 1206", 20.74, 58.0, 0, {"1": "+12V_IN", "2": "+12V"}),
    ("JP4", JUMPER, "0R 1206", 36.0, 6.0, 90, {"1": "GND_SV", "2": "GND"}),
]

# Hand-planned routes. A point is (x, y) in mm or "REF.pad"; consecutive points
# must share x or y. The net is that of the first pad named in the route.
S1, S2, S3 = STICKS
ROUTES = [
    # X driver: straight across from the Super Mini
    ["A1.4", "U2.16"],
    ["A1.5", (S1[0] + 2.54, MY + 4 * 2.54), "U2.15"],
    ["A1.6", (S1[0] + 17.78, MY + 5 * 2.54), "U2.9"],
    # Ya driver: three tracks down the channel between the Super Mini and the drivers
    ["A1.7", (28.9, MY + 6 * 2.54), (28.9, S2[1]), "U3.16"],
    ["A1.8", (27.15, MY + 7 * 2.54), (27.15, S2[1] + 2.54), (S2[0] + 2.54, S2[1] + 2.54), "U3.15"],
    ["A1.9", (25.4, MY + 8 * 2.54), (25.4, S2[1] + 5.08), (S2[0] + 17.78, S2[1] + 5.08), "U3.9"],
    # Yb driver: straight down from the Super Mini's left header
    ["A2.9", "U4.16"],
    ["A2.8", (S3[0] + 2.54, MY + 7 * 2.54), "U4.15"],
    ["A2.7", (10.58, MY + 6 * 2.54), (10.58, 31.4), (S3[0] + 17.78, 31.4), "U4.9"],
    # servo signal: round the top-left corner
    ["A2.2", (2.9, MY + 2.54), (2.9, 3.0), "J3.1"],
    # +3V3 visits the three VIO pins in one chain, entering each driver through its open end
    ["A1.3", (XR["3v3"], MY + 2 * 2.54), (XR["3v3"], S1[1] + ROW - 2.62), (S1[0] + 2.54, S1[1] + ROW - 2.62), "U2.2",
     (S1[0] + 2.54, S1[1] + ROW + 8.4), (XR["3v3"], S1[1] + ROW + 8.4), (XR["3v3"], S2[1] + ROW - 2.62),
     (S2[0] + 2.54, S2[1] + ROW - 2.62), "U3.2"],
    [(S2[0] + 2.54, S2[1] + ROW - 2.62), (28.3, S2[1] + ROW - 2.62), (28.3, 47.2), (S3[0] + 2.54, 47.2), "U4.2"],
    # ground: from the Super Mini along the top, down the right-hand lane, back along the bottom
    ["A1.2", (XR["gnd"], MY + 2.54), (XR["gnd"], Y_GND), (13.08, Y_GND), "J1.2"],
    ["U4.7", "C4.1y", (S3[0] + 15.24, Y_GND)],
    ["U2.7", "C2.1y", (S1[0] + 15.24, S1[1] + ROW + 6.0), "JP1.1"],
    ["U3.7", "C3.1y", (S2[0] + 15.24, S2[1] + ROW + 6.0), "JP2.1"],
    ["JP1.2", (XR["gnd"], S1[1] + ROW + 6.0)],
    ["JP2.2", (XR["gnd"], S2[1] + ROW + 6.0)],
    ["U5.2", (XR["gnd"] - 3.0, Y_GND)],
    ["C1.2", (30.0, Y_GND + 0.01)],
    # +12V: lane down the right, rail along the bottom
    ["U2.8", (XR["vm"], S1[1] + ROW), (XR["vm"], Y_VM), (S3[0] + 17.78, Y_VM), "U4.8"],
    ["U3.8", (XR["vm"], S2[1] + ROW)],
    ["U2.8", "C2.2y"], ["U3.8", "C3.2y"], ["U4.8", "C4.2y"],
    ["C1.1", (30.0, Y_VM)],
    # 12 V input through D1, hopping over the Yb ground track
    ["J1.1", (8.0, 58.0), "D1.2"],
    ["D1.1", "JP3.1"],
    ["JP3.2", (S3[0] + 17.78, 58.0)],
    # +5V: from the regulator along the bottom, up the outer lane, back along the top
    ["U5.3", (XR["5v"], Y_5V), (XR["5v"], 6.0), "D2.2"],
    ["J3.2", (28.54, 6.0)],
    ["D2.1", (20.74, 6.0), "A1.1"],
    # servo ground hops over the +5V track
    ["J3.3", (36.0, 3.0), "JP4.1"],
    ["JP4.2", (36.0, MY + 2.54)],
] + [["U%d.%d" % (u, p), "J%d.%d" % (u + 4, p - 2)] for u in (2, 3, 4) for p in (3, 4, 5, 6)]


def write_project():
    def nclass(name, width):
        return {"name": name, "clearance": CLEAR, "track_width": width, "via_diameter": 2.2,
                "via_drill": 0.8, "microvia_diameter": 0.3, "microvia_drill": 0.1,
                "diff_pair_width": 0.2, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25,
                "wire_width": 6, "bus_width": 12, "line_style": 0, "priority": 2147483647,
                "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)"}
    pro = {
        "board": {"design_settings": {
            "rules": {"min_clearance": CLEAR, "min_track_width": TRACK, "min_copper_edge_clearance": 0.5,
                      "min_hole_clearance": 0.3, "min_hole_to_hole": 0.5,
                      "min_through_hole_diameter": 0.7, "min_via_diameter": 1.8,
                      "min_via_annular_width": 0.35},
            # the modules sit on sockets above other parts, and the jumpers lie over tracks, on purpose
            "rule_severities": {"hole_clearance": "ignore", "solder_mask_bridge": "ignore",
                                "courtyards_overlap": "ignore", "pth_inside_courtyard": "ignore",
                                "npth_inside_courtyard": "ignore", "silk_overlap": "ignore",
                                "silk_over_copper": "ignore", "silk_edge_clearance": "ignore",
                                "lib_footprint_issues": "ignore", "lib_footprint_mismatch": "ignore",
                                "missing_courtyard": "ignore", "text_height": "ignore",
                                "text_thickness": "ignore"}}},
        "net_settings": {"classes": [nclass("Default", TRACK)], "meta": {"version": 4},
                         "netclass_patterns": [], "net_colors": None, "netclass_assignments": None},
        "meta": {"filename": NAME + ".kicad_pro", "version": 3},
    }
    with open(OUT.replace(".kicad_pcb", ".kicad_pro"), "w") as f:
        json.dump(pro, f, indent=2)


def P(x, y):
    return VECTOR2I(FromMM(OX + x), FromMM(OY + y))


def fatten_pads(fp):
    """Pads a resist pen can draw and a hand drill can hit.

    Pads on a 2.54 mm row become ovals, narrow along the row so the gap to the
    neighbour stays 0.84 mm; everything else becomes a generous round pad.
    """
    pads = [p for p in fp.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
    for p in pads:
        c = p.GetPosition()
        near = None
        for q in pads:
            if q is p:
                continue
            d = q.GetPosition() - c
            dist = (ToMM(d.x) ** 2 + ToMM(d.y) ** 2) ** 0.5
            if near is None or dist < near[0]:
                near = (dist, abs(d.x) > abs(d.y))
        drill = min(1.3, max(0.8, round(ToMM(p.GetDrillSize().x), 1)))
        p.SetDrillSize(VECTOR2I(FromMM(drill), FromMM(drill)))
        p.SetOrientationDegrees(0)
        if near and near[0] < 3.0:
            p.SetShape(pcbnew.F_Cu, pcbnew.PAD_SHAPE_OVAL)
            sz = (1.7, 2.6) if near[1] else (2.6, 1.7)      # neighbour left/right -> tall oval
        else:
            p.SetShape(pcbnew.F_Cu, pcbnew.PAD_SHAPE_CIRCLE)
            d = max(2.4, drill + 1.4)
            sz = (d, d)
        p.SetSize(pcbnew.F_Cu, VECTOR2I(FromMM(sz[0]), FromMM(sz[1])))


MODELS = "${KICAD10_3DMODEL_DIR}/"


def add_model(fp, path, x=0.0, rot_z=0.0):
    m = pcbnew.FP_3DMODEL()
    m.m_Filename = MODELS + path
    m.m_Offset = pcbnew.VECTOR3D(x, 0.0, 0.0)
    m.m_Rotation = pcbnew.VECTOR3D(0.0, 0.0, rot_z)
    fp.Models().push_back(m)


def jumper(board, ref, value, x, y, rot):
    """Two pads for a 1206 resistor on the copper side, JP_PITCH apart."""
    fp = pcbnew.FOOTPRINT(board)
    fp.SetReference(ref)
    fp.SetValue(value)
    fp.SetFPID(pcbnew.LIB_ID("doodlebed", "Jumper_1206_hop"))
    fp.SetPosition(P(x, y))
    fp.Reference().SetPosition(P(x + (0 if rot == 0 else 2.6), y + (2.0 if rot == 0 else 0)))
    fp.Reference().SetTextSize(VECTOR2I(FromMM(0.8), FromMM(0.8)))
    fp.Reference().SetTextThickness(FromMM(0.12))
    # built as a top-side part, then flipped to the copper side (which mirrors it left-right)
    for num, sign in (("1", -1), ("2", 1)):
        pad = pcbnew.PAD(fp)
        pad.SetNumber(num)
        pad.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
        pad.SetShape(pcbnew.F_Cu, pcbnew.PAD_SHAPE_RECT)
        sz = (JP_ALONG, JP_ACROSS) if rot == 0 else (JP_ACROSS, JP_ALONG)
        pad.SetSize(pcbnew.F_Cu, VECTOR2I(FromMM(sz[0]), FromMM(sz[1])))
        ls = pcbnew.LSET()
        ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.F_Mask); ls.AddLayer(pcbnew.F_Paste)
        pad.SetLayerSet(ls)
        off = sign * JP_PITCH / 2
        pad.SetPosition(P(x - off, y) if rot == 0 else P(x, y + off))
        fp.Add(pad)
    add_model(fp, "Resistor_SMD.3dshapes/R_1206_3216Metric.step", rot_z=0.0 if rot == 0 else 90.0)
    board.Add(fp)
    fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    return fp


def main():
    board = pcbnew.BOARD()
    board.GetDesignSettings().SetCopperLayerCount(2)
    nets, pads = {}, {}

    def net(name):
        if name not in nets:
            nets[name] = pcbnew.NETINFO_ITEM(board, name)
            board.Add(nets[name])
        return nets[name]

    for ref, fpname, value, x, y, rot, padnets in PARTS:
        if fpname == JUMPER:
            fp = jumper(board, ref, value, x, y, rot)
        else:
            lib, name = fpname.split(":")
            fp = pcbnew.FootprintLoad(os.path.join(FPLIB, lib + ".pretty"), name)
            if fp is None:
                sys.exit("footprint not found: " + fpname)
            fp.SetReference(ref)
            fp.SetValue(value)
            fp.SetFPID(pcbnew.LIB_ID(lib, name))
            board.Add(fp)
            fp.SetPosition(P(x, y))
            if ref in BOTTOM:
                fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
            if fpname == STICK:                    # show the two socket strips in the 3D view
                for dx in (0.0, 12.7):
                    add_model(fp, "Connector_PinSocket_2.54mm.3dshapes/PinSocket_1x08_P2.54mm_Vertical.step", x=dx)
            fp.SetOrientationDegrees(rot)
            fatten_pads(fp)
        for pad in fp.Pads():
            n = padnets.get(pad.GetNumber())
            if n:
                pad.SetNet(net(n))
            pads["%s.%s" % (ref, pad.GetNumber())] = pad
        fp.Value().SetVisible(False)

    def point(p, prev):
        """Resolve a route point. "REF.pad" is the pad centre; "REF.pady" is the point
        on that pad straight below/above the previous point (same x)."""
        if isinstance(p, str):
            only_y = p.endswith("y")
            pos = pads[p[:-1] if only_y else p].GetPosition()
            xy = (ToMM(pos.x) - OX, ToMM(pos.y) - OY)
            return (prev[0], xy[1]) if only_y else xy
        return p

    for route in ROUTES:
        first = next(p for p in route if isinstance(p, str))
        netinfo = pads[first[:-1] if first.endswith("y") else first].GetNet()
        prev = None
        for p in route:
            cur = point(p, prev)
            if prev is not None:
                if abs(cur[0] - prev[0]) > 0.02 and abs(cur[1] - prev[1]) > 0.02:
                    sys.exit("route %s: %s -> %s is not a right-angle step" % (route[0], prev, cur))
                t = pcbnew.PCB_TRACK(board)
                t.SetStart(P(*prev)); t.SetEnd(P(*cur))
                t.SetLayer(pcbnew.B_Cu); t.SetWidth(FromMM(TRACK)); t.SetNet(netinfo)
                board.Add(t)
            prev = cur

    for i, (x, y) in enumerate(HOLES):
        fp = pcbnew.FootprintLoad(os.path.join(FPLIB, "MountingHole.pretty"), HOLE_FP)
        fp.SetReference("H%d" % (i + 1))
        fp.SetFPID(pcbnew.LIB_ID("MountingHole", HOLE_FP))
        fp.Reference().SetVisible(False)
        fp.Value().SetVisible(False)
        board.Add(fp)
        fp.SetPosition(P(x, y))

    corners = [(0, 0), (W, 0), (W, H), (0, H)]
    for i in range(4):
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetStart(P(*corners[i])); seg.SetEnd(P(*corners[(i + 1) % 4]))
        seg.SetLayer(pcbnew.Edge_Cuts); seg.SetWidth(FromMM(0.1))
        board.Add(seg)

    def text(s, x, y, size=1.2, rot=0):
        t = pcbnew.PCB_TEXT(board)
        t.SetText(s); t.SetPosition(P(x, y)); t.SetLayer(pcbnew.F_SilkS)
        t.SetTextSize(VECTOR2I(FromMM(size), FromMM(size))); t.SetTextThickness(FromMM(size * 0.15))
        t.SetTextAngleDegrees(rot)
        board.Add(t)

    for label, (x, y) in zip(("X", "Ya", "Yb"), STICKS):
        text(label, x + 8.9, y + ROW / 2, 2.5)
        text("DIR", x + 0.6, y + 2.6, 0.8); text("EN", x + 17.0, y + 2.6, 0.8)
        text("VM", x + 16.9, y + ROW - 2.6, 0.8)
    text("USB", MX + 7.62, MY, 1.2)
    text("S3 Super Mini", MX + 7.62, MY + 12.0, 1.1)
    text("+12V GND", 10.5, 68.2, 0.8)
    text("S 5V G", 28.5, 0.9, 0.8)

    if "-v" in sys.argv:
        for key in sorted(pads):
            p = pads[key].GetPosition()
            print("%-7s %-8s %6.2f %6.2f" % (key, pads[key].GetNetname(), ToMM(p.x) - OX, ToMM(p.y) - OY))
    write_project()
    pcbnew.SaveBoard(OUT, board)
    print("wrote", OUT, "| nets:", len(nets), "| parts:", len(PARTS), "| routes:", len(ROUTES))


if __name__ == "__main__":
    main()
