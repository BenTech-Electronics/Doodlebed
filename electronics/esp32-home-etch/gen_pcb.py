"""Generate the home-etchable Doodlebed controller (unrouted).

A single-sided, all through-hole board meant to be drawn onto copper clad with
a resist pen by the plotter itself, etched and drilled at home:

  * ESP32-S3-DevKitC-1 plugged into socket strips (no fine-pitch soldering)
  * three TMC2209 stepsticks in sockets (X, Ya, Yb), standalone mode
  * 1 mm tracks, 0.7 mm gaps, large oval pads

Run with KiCad's bundled Python (needs `pcbnew`, KiCad 9 or 10):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 gen_pcb.py

Then route_pcb.py. Coordinates are mm from the top-left corner, component
side up. Only the bottom layer is etched; every top-layer track stands for an
insulated wire link soldered between the pads at its two ends.
"""
import json
import os
import sys

import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I

HERE = os.path.dirname(os.path.abspath(__file__))
FPLIB = os.environ.get("KICAD_FOOTPRINTS",
                       "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints")
NAME = "doodlebed-home"
OUT = os.path.join(HERE, NAME + ".kicad_pcb")

W, H = 76.0, 82.0
OX, OY = 100.0, 60.0
HOLES = [(3.5, 3.5), (W - 3.5, 3.5), (3.5, H - 3.5), (W - 3.5, H - 3.5)]

TRACK, POWER_TRACK, CLEAR = 1.0, 1.5, 0.7
NECK = 0.5                                 # the router may neck a track down to this at a pad
LINK_PAD, LINK_DRILL = 2.2, 0.8            # holes for wire links

SOCK22 = "Connector_PinSocket_2.54mm:PinSocket_1x22_P2.54mm_Vertical"
STICK = "Module:Pololu_Breakout-16_15.2x20.3mm"
HDR3 = "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical"
HDR4 = "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical"
CAP8 = "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm"

# ESP32-S3-DevKitC-1, USB connector at the top of this board. Header J1 of the
# dev board is then the right-hand column; top to bottom it reads:
J1_TOPDOWN = ["GND", "5V", "IO14", "IO13", "IO12", "IO11", "IO10", "IO9", "IO46", "IO3", "IO8",
              "IO18", "IO17", "IO16", "IO15", "IO7", "IO6", "IO5", "IO4", "RST", "3V3", "3V3"]
GPIO = {"X_DIR": 13, "X_STEP": 12, "YA_DIR": 17, "YA_STEP": 16, "YB_DIR": 4, "YB_STEP": 5,
        "DRV_EN": 6, "SERVO1": 7}
DEVKIT = {"GND": "GND", "5V": "5V_MCU", "3V3": "+3V3"}
DEVKIT.update({"IO%d" % g: n for n, g in GPIO.items()})
A1 = {str(i + 1): DEVKIT[n] for i, n in enumerate(J1_TOPDOWN) if n in DEVKIT}

DK_X, DK_Y = 29.4, 9.0                    # top pin of the J1 column
S_X = 39.5                                # left pin of every stepstick row
S_Y = [18.0, 40.2, 62.4]                  # signal (upper) row of X, Ya, Yb
ROW = 12.7


def stick(p, ms):
    """TMC2209 stepstick, standalone. ms: net for both MS1 and MS2."""
    return {"1": "GND", "2": "+3V3", "3": p + "_1B", "4": p + "_1A", "5": p + "_2A", "6": p + "_2B",
            "7": "GND", "8": "+12V", "9": "DRV_EN", "10": ms, "11": ms, "14": "GND",
            "15": p + "_STEP", "16": p + "_DIR"}


def motor(p):          # same order as the stepstick pins right above the header
    return {"1": p + "_1B", "2": p + "_1A", "3": p + "_2A", "4": p + "_2B"}


# ref, footprint, value, x, y, rotation, {pad: net}
PARTS = [
    ("A1", SOCK22, "ESP32-S3-DevKitC-1 (J1 side)", DK_X, DK_Y, 0, A1),
    ("A2", SOCK22, "DevKit J3 side, 22.86 mm wide boards", DK_X - 22.86, DK_Y, 0, {}),
    ("A3", SOCK22, "DevKit J3 side, 25.4 mm wide boards", DK_X - 25.4, DK_Y, 0, {}),
    # X: MS1=MS2=0 -> 1/8.  Y: MS1=MS2=1 -> 1/16; the Y pinion is twice the size,
    # so both axes get the same steps/mm.
    ("U2", STICK, "TMC2209 X", S_X, S_Y[0] + ROW, 90, stick("X", "GND")),
    ("U3", STICK, "TMC2209 Ya", S_X, S_Y[1] + ROW, 90, stick("YA", "+3V3")),
    ("U4", STICK, "TMC2209 Yb", S_X, S_Y[2] + ROW, 90, stick("YB", "+3V3")),
    ("J6", HDR4, "Motor X", S_X + 5.08, S_Y[0] + ROW + 3.6, 90, motor("X")),
    ("J7", HDR4, "Motor Ya", S_X + 5.08, S_Y[1] + ROW + 3.6, 90, motor("YA")),
    ("J8", HDR4, "Motor Yb", S_X + 5.08, S_Y[2] + ROW + 3.6, 90, motor("YB")),
    # power: 12 V in -> D1 (reverse polarity) -> +12V -> buck -> +5V -> D2 -> dev board 5V pin
    ("J1", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
     "12V 2A", 65.08, 7.0, 180, {"1": "VIN", "2": "GND"}),   # wire entry faces the top edge
    ("D1", "Diode_THT:D_DO-201AD_P15.24mm_Horizontal", "1N5822", 71.5, 29.74, 90,
     {"1": "+12V", "2": "VIN"}),
    ("C1", "Capacitor_THT:CP_Radial_D10.0mm_P5.00mm", "470uF 25V", 67.5, 43.0, 90,
     {"1": "+12V", "2": "GND"}),
    ("C2", CAP8, "100uF 25V", 63.0, 26.5, 0, {"1": "+12V", "2": "GND"}),
    ("C3", CAP8, "100uF 25V", 63.0, 52.9, 0, {"1": "+12V", "2": "GND"}),
    ("C4", CAP8, "100uF 25V", 63.0, 70.5, 0, {"1": "+12V", "2": "GND"}),
    ("U5", "Converter_DCDC:Converter_DCDC_RECOM_R-78E-0.5_THT", "K7805-1000R3", 47.0, 7.0, 0,
     {"1": "+12V", "2": "GND", "3": "+5V"}),
    ("C5", CAP8, "100uF 16V", 40.5, 11.5, 180, {"1": "+5V", "2": "GND"}),
    ("D2", "Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal", "1N5819", 24.6, 11.54, 180,
     {"1": "5V_MCU", "2": "+5V"}),
    ("R1", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal", "10k", 25.0,
     DK_Y + 16 * 2.54, 90, {"1": "DRV_EN", "2": "+3V3"}),
    ("J3", HDR3, "Servo Z", 9.0, 76.5, 90, {"1": "GND", "2": "+5V", "3": "SERVO1"}),
]

POWER = ["+12V", "VIN"] + [p + s for p in ("X", "YA", "YB") for s in ("_1A", "_1B", "_2A", "_2B")]


def write_project():
    def nclass(name, width):
        return {"name": name, "clearance": CLEAR, "track_width": width, "via_diameter": LINK_PAD,
                "via_drill": LINK_DRILL, "microvia_diameter": 0.3, "microvia_drill": 0.1,
                "diff_pair_width": 0.2, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25,
                "wire_width": 6, "bus_width": 12, "line_style": 0, "priority": 0,
                "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)"}
    classes = [nclass("Default", TRACK), nclass("Power", POWER_TRACK)]
    classes[0]["priority"] = 2147483647
    pro = {
        "board": {"design_settings": {
            "rules": {"min_clearance": CLEAR, "min_track_width": NECK, "min_copper_edge_clearance": 0.5,
                      "min_hole_clearance": 0.3, "min_hole_to_hole": 0.5,
                      "min_through_hole_diameter": 0.7, "min_via_diameter": 1.8,
                      "min_via_annular_width": 0.35},
            # the dev board and the stepsticks sit on sockets above other parts on purpose
            "rule_severities": {"hole_clearance": "ignore", "solder_mask_bridge": "ignore", "courtyards_overlap": "ignore", "pth_inside_courtyard": "ignore",
                                "npth_inside_courtyard": "ignore", "silk_overlap": "ignore",
                                "silk_over_copper": "ignore", "silk_edge_clearance": "ignore",
                                "lib_footprint_issues": "ignore", "lib_footprint_mismatch": "ignore"}}},
        "net_settings": {"classes": classes, "meta": {"version": 4},
                         "netclass_patterns": [{"netclass": "Power", "pattern": n} for n in POWER],
                         "net_colors": None, "netclass_assignments": None},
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
        drill = max(0.8, round(ToMM(p.GetDrillSize().x), 1))
        drill = min(drill, 1.3)
        p.SetDrillSize(VECTOR2I(FromMM(drill), FromMM(drill)))
        p.SetOrientationDegrees(0)
        if fp.GetReference() in ("A2", "A3"):     # mechanical only, two columns 2.54 mm apart
            p.SetShape(pcbnew.F_Cu, pcbnew.PAD_SHAPE_CIRCLE)
            sz = (1.8, 1.8)
        elif near and near[0] < 3.0:
            p.SetShape(pcbnew.F_Cu, pcbnew.PAD_SHAPE_OVAL)
            sz = (1.7, 2.6) if near[1] else (2.6, 1.7)      # neighbour left/right -> tall oval
        else:
            p.SetShape(pcbnew.F_Cu, pcbnew.PAD_SHAPE_CIRCLE)
            d = max(2.4, drill + 1.4)
            sz = (d, d)
        p.SetSize(pcbnew.F_Cu, VECTOR2I(FromMM(sz[0]), FromMM(sz[1])))


def main():
    board = pcbnew.BOARD()
    board.GetDesignSettings().SetCopperLayerCount(2)
    nets = {}

    def net(name):
        if name not in nets:
            nets[name] = pcbnew.NETINFO_ITEM(board, name)
            board.Add(nets[name])
        return nets[name]

    for ref, fpname, value, x, y, rot, padnets in PARTS:
        lib, name = fpname.split(":")
        fp = pcbnew.FootprintLoad(os.path.join(FPLIB, lib + ".pretty"), name)
        if fp is None:
            sys.exit("footprint not found: " + fpname)
        fp.SetReference(ref)
        fp.SetValue(value)
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        board.Add(fp)
        fp.SetPosition(P(x, y))
        fp.SetOrientationDegrees(rot)
        fatten_pads(fp)
        for pad in fp.Pads():
            n = padnets.get(pad.GetNumber())
            if n:
                pad.SetNet(net(n))
        fp.Value().SetVisible(False)

    for i, (x, y) in enumerate(HOLES):
        fp = pcbnew.FootprintLoad(os.path.join(FPLIB, "MountingHole.pretty"), "MountingHole_3.2mm_M3")
        fp.SetReference("H%d" % (i + 1))
        fp.SetFPID(pcbnew.LIB_ID("MountingHole", "MountingHole_3.2mm_M3"))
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

    for label, y in zip(("X", "Ya", "Yb"), S_Y):
        text(label, S_X + 8.9, y + ROW / 2, 2.5)
        text("DIR", S_X - 0.3, y - 2.4, 0.9); text("EN", S_X + 17.8, y - 2.4, 0.9)
        text("VM", S_X + 19.6, y + ROW + 2.2, 0.9)
    text("USB", DK_X - 11.4, 6.0, 1.5)
    text("ESP32-S3-DevKitC-1", DK_X - 11.4, 40.0, 1.5, 90)
    text("GND  +12V", 62.5, 14.0, 1.0)
    text("G 5V S", 11.5, 79.5, 1.0)

    if "-v" in sys.argv:
        for fp in board.GetFootprints():
            b = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
            pads = " ".join("%s(%.1f,%.1f)" % (p.GetNumber(), ToMM(p.GetPosition().x) - OX,
                                                ToMM(p.GetPosition().y) - OY)
                            for p in list(fp.Pads())[:3] + list(fp.Pads())[-2:])
            print("%-4s x[%6.2f,%6.2f] y[%6.2f,%6.2f]  %s" % (
                fp.GetReference(), ToMM(b.GetLeft()) - OX, ToMM(b.GetRight()) - OX,
                ToMM(b.GetTop()) - OY, ToMM(b.GetBottom()) - OY, pads))
    write_project()
    pcbnew.SaveBoard(OUT, board)
    board = pcbnew.LoadBoard(OUT)
    ok = pcbnew.ExportSpecctraDSN(board, OUT.replace(".kicad_pcb", ".dsn"))
    print("wrote", OUT, "| dsn:", ok, "| nets:", len(nets), "| parts:", len(PARTS))


if __name__ == "__main__":
    main()
