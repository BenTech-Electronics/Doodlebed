"""Generate the Doodlebed ESP32-S3 / TMC2209 controller board (unrouted).

Run with KiCad's bundled Python (needs the `pcbnew` module, KiCad 9 or 10):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 gen_pcb.py

Writes doodlebed-pcb.kicad_pcb with all parts placed and nets assigned, plus
doodlebed-pcb.dsn for the Freerouting autorouter. See route.sh for the rest.

Board coordinates below are mm from the top-left corner, component side up.
The lower 45.72 mm of the board carries the same four M2 holes (40.64 mm
square) as the original board; the top 20 mm stands above the beam.
"""
import json
import os
import sys

import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I

HERE = os.path.dirname(os.path.abspath(__file__))
FPLIB = os.environ.get("KICAD_FOOTPRINTS",
                       "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints")
OUT = os.path.join(HERE, "doodlebed-pcb.kicad_pcb")

W, H = 48.5, 66.0
OX, OY = 100.0, 60.0          # board origin on the sheet
HOLES = [(2.86, 22.82), (43.5, 22.82), (2.86, 63.46), (43.5, 63.46)]

C0805 = "Capacitor_SMD:C_0805_2012Metric_Pad1.18x1.45mm_HandSolder"
C1206 = "Capacitor_SMD:C_1206_3216Metric_Pad1.33x1.80mm_HandSolder"
R0805 = "Resistor_SMD:R_0805_2012Metric_Pad1.20x1.40mm_HandSolder"
STICK = "Module:Pololu_Breakout-16_15.2x20.3mm"
HDR3 = "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical"
HDR4 = "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical"
SW = "Button_Switch_SMD:SW_SPST_B3U-1000P"


def stick(prefix, ms2):
    """TMC2209 stepstick (BTT / FYSETC / Watterott pinout), standalone mode."""
    return {"1": "GND", "2": "+3V3", "3": prefix + "_1B", "4": prefix + "_1A",
            "5": prefix + "_2A", "6": prefix + "_2B", "7": "GND", "8": "+12V",
            "9": "DRV_EN", "10": "+3V3", "11": ms2, "14": "GND",
            "15": prefix + "_STEP", "16": prefix + "_DIR"}


def motor(prefix):
    return {"1": prefix + "_2B", "2": prefix + "_2A", "3": prefix + "_1A", "4": prefix + "_1B"}


ESP = {"1": "GND", "2": "+3V3", "3": "EN", "13": "USB_DM", "14": "USB_DP",
       "17": "X_STEP", "18": "X_DIR", "19": "YA_STEP", "20": "YA_DIR",
       "21": "YB_STEP", "22": "YB_DIR", "23": "DRV_EN", "24": "X_MIN", "25": "Y_MIN",
       "27": "BOOT", "38": "SERVO1", "39": "SERVO2", "40": "GND", "41": "GND"}

USB = {"A1": "GND", "A12": "GND", "B1": "GND", "B12": "GND", "SH": "GND",
       "A4": "VBUS", "A9": "VBUS", "B4": "VBUS", "B9": "VBUS",
       "A5": "CC1", "B5": "CC2", "A6": "USB_DP", "B6": "USB_DP", "A7": "USB_DM", "B7": "USB_DM"}

# ref, footprint, value, x, y, rotation, {pad: net}.  x/y is the footprint origin.
PARTS = [
    ("U1", "RF_Module:ESP32-S3-WROOM-1", "ESP32-S3-WROOM-1-N8", 22.5, 12.8, 0, ESP),
    # X: MS1=MS2=1 -> 1/16.  Y: MS1=1, MS2=0 -> 1/32, so both axes get the same steps/mm
    ("U2", STICK, "TMC2209 X", 1.65, 29.67, 0, stick("X", "+3V3")),
    ("U3", STICK, "TMC2209 Ya", 17.4, 29.67, 0, stick("YA", "GND")),
    ("U4", STICK, "TMC2209 Yb", 33.15, 29.67, 0, stick("YB", "GND")),
    ("J6", HDR4, "Motor X", 11.81, 52.2, -90, motor("X")),
    ("J7", HDR4, "Motor Ya", 27.56, 52.2, -90, motor("YA")),
    ("J8", HDR4, "Motor Yb", 43.31, 52.2, -90, motor("YB")),
    # power
    ("J1", "Connector_BarrelJack:BarrelJack_Horizontal", "12V 2A", 43.2, 14.3, -90,
     {"1": "VIN", "2": "GND", "3": "GND"}),
    ("D1", "Diode_SMD:D_SMA", "SS34", 40.0, 18.4, 0, {"1": "+12V", "2": "VIN"}),
    ("C1", "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm", "470uF 25V", 21.6, 59.6, 0,
     {"1": "+12V", "2": "GND"}),
    ("U5", "Converter_DCDC:Converter_DCDC_RECOM_R-78E-0.5_THT", "K7805-1000R3", 9.6, 62.6, 0,
     {"1": "+12V", "2": "GND", "3": "+5V"}),
    ("C2", C1206, "10uF 25V", 30.2, 55.8, 0, {"1": "+12V", "2": "GND"}),
    ("C3", C0805, "22uF", 30.2, 58.4, 0, {"1": "+5V", "2": "GND"}),
    ("D2", "Diode_SMD:D_SOD-123", "B5819W", 30.6, 60.7, 0, {"1": "VSYS", "2": "+5V"}),
    ("D3", "Diode_SMD:D_SOD-123", "B5819W", 4.6, 13.3, 0, {"1": "VSYS", "2": "VBUS"}),
    ("U6", "Package_TO_SOT_SMD:SOT-23-5_HandSoldering", "AP2112K-3.3", 36.3, 56.6, 0,
     {"1": "VSYS", "2": "GND", "3": "VSYS", "5": "+3V3"}),
    ("C4", C0805, "10uF", 36.0, 59.7, 0, {"1": "VSYS", "2": "GND"}),
    ("C5", C0805, "10uF", 40.6, 57.0, 90, {"1": "GND", "2": "+3V3"}),
    # ESP32 support
    ("C6", C0805, "10uF", 10.2, 10.8, 0, {"1": "GND", "2": "+3V3"}),
    ("C7", C0805, "100nF", 10.2, 13.0, 0, {"1": "GND", "2": "+3V3"}),
    ("R1", R0805, "10k", 10.2, 15.2, 0, {"1": "+3V3", "2": "EN"}),
    ("C8", C0805, "1uF", 10.2, 17.4, 0, {"1": "GND", "2": "EN"}),
    ("SW1", SW, "RESET", 4.6, 17.2, 0, {"1": "EN", "2": "GND"}),
    ("SW2", SW, "BOOT", 38.0, 24.4, 0, {"1": "BOOT", "2": "GND"}),
    ("J2", "Connector_USB:USB_C_Receptacle_GCT_USB4085", "USB-C", 8.9, 8.3, 180, USB),
    ("R2", R0805, "5.1k", 2.2, 10.9, 0, {"1": "GND", "2": "CC1"}),
    ("R3", R0805, "5.1k", 6.2, 10.9, 0, {"1": "GND", "2": "CC2"}),
    ("R4", R0805, "10k", 9.5, 21.6, 0, {"1": "+3V3", "2": "DRV_EN"}),
    # servos, limit switches, LED
    ("J3", HDR3, "Servo Z", 34.4, 2.0, 0, {"1": "GND", "2": "VSYS", "3": "SERVO1"}),
    ("J4", HDR3, "Servo 2", 34.4, 10.7, 0, {"1": "GND", "2": "VSYS", "3": "SERVO2"}),
    ("R5", R0805, "10k", 34.2, 20.2, 90, {"1": "GND", "2": "SERVO1"}),
    ("R6", R0805, "10k", 34.2, 24.7, 90, {"1": "GND", "2": "SERVO2"}),
    ("J5", HDR4, "Limits", 38.0, 64.0, -90, {"1": "+3V3", "2": "X_MIN", "3": "Y_MIN", "4": "GND"}),
    ("R7", R0805, "1k", 46.6, 58.3, 90, {"1": "LED_A", "2": "+3V3"}),
    ("LED1", "LED_SMD:LED_0805_2012Metric_Pad1.15x1.40mm_HandSolder", "PWR", 46.6, 54.6, 90,
     {"1": "GND", "2": "LED_A"}),
    # local decoupling, sits under the socketed stepsticks
    ("C9", C1206, "10uF 25V", 8.0, 46.3, 0, {"1": "+12V", "2": "GND"}),
    ("C10", C1206, "10uF 25V", 23.75, 46.3, 0, {"1": "+12V", "2": "GND"}),
    ("C11", C1206, "10uF 25V", 39.5, 46.3, 0, {"1": "+12V", "2": "GND"}),
    ("C12", C0805, "100nF", 6.0, 31.0, 0, {"1": "GND", "2": "+3V3"}),
    ("C13", C0805, "100nF", 21.75, 31.0, 0, {"1": "GND", "2": "+3V3"}),
    ("C14", C0805, "100nF", 37.5, 31.0, 0, {"1": "GND", "2": "+3V3"}),
]

POWER = ["+12V", "VIN"] + [p + s for p in ("X", "YA", "YB") for s in ("_1A", "_1B", "_2A", "_2B")]
SUPPLY = ["+5V", "VSYS", "+3V3", "VBUS"]


def write_project():
    """Design rules and net classes live in the .kicad_pro next to the board."""
    def nclass(name, width, via, drill):
        return {"name": name, "clearance": 0.15, "track_width": width, "via_diameter": via,
                "via_drill": drill, "microvia_diameter": 0.3, "microvia_drill": 0.1,
                "diff_pair_width": 0.2, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25,
                "wire_width": 6, "bus_width": 12, "line_style": 0, "priority": 0,
                "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)"}
    classes = [nclass("Default", 0.25, 0.7, 0.3), nclass("Power", 0.7, 0.8, 0.4),
               nclass("Supply", 0.45, 0.8, 0.4)]
    classes[0]["priority"] = 2147483647
    patterns = ([{"netclass": "Power", "pattern": n} for n in POWER] +
                [{"netclass": "Supply", "pattern": n} for n in SUPPLY])
    pro = {
        "board": {"design_settings": {
            "rules": {"min_clearance": 0.15, "min_track_width": 0.15, "min_copper_edge_clearance": 0.2,
                      "min_hole_clearance": 0.2, "min_hole_to_hole": 0.25,
                      "min_through_hole_diameter": 0.2, "min_via_diameter": 0.5,
                      "min_via_annular_width": 0.1, "min_resolved_spokes": 1},
            # C9-C14 sit under the socketed drivers on purpose, and the module's
            # library courtyard includes an antenna clearance wider than this board
            "rule_severities": {"courtyards_overlap": "warning", "pth_inside_courtyard": "warning",
                                "npth_inside_courtyard": "warning"}}},
        "net_settings": {"classes": classes, "meta": {"version": 4},
                         "netclass_patterns": patterns, "net_colors": None,
                         "netclass_assignments": None},
        "meta": {"filename": "doodlebed-pcb.kicad_pro", "version": 3},
    }
    with open(OUT.replace(".kicad_pcb", ".kicad_pro"), "w") as f:
        json.dump(pro, f, indent=2)


def P(x, y):
    return VECTOR2I(FromMM(OX + x), FromMM(OY + y))


def main():
    board = pcbnew.BOARD()
    bds = board.GetDesignSettings()
    bds.SetCopperLayerCount(2)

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
        for pad in fp.Pads():
            n = padnets.get(pad.GetNumber())
            if n:
                pad.SetNet(net(n))
                # small ground pads join the pour directly; through-hole ones keep thermals
                if n == "GND" and (pad.GetAttribute() == pcbnew.PAD_ATTRIB_SMD or ref == "J2"):
                    pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
        # the library antenna keep-out is far wider than this board; replaced below
        for z in list(fp.Zones()):
            fp.Remove(z)

    for i, (x, y) in enumerate(HOLES):
        fp = pcbnew.FootprintLoad(os.path.join(FPLIB, "MountingHole.pretty"), "MountingHole_2.2mm_M2")
        fp.SetReference("H%d" % (i + 1))
        fp.SetFPID(pcbnew.LIB_ID("MountingHole", "MountingHole_2.2mm_M2"))
        fp.Reference().SetVisible(False)
        board.Add(fp)
        fp.SetPosition(P(x, y))

    # outline
    corners = [(0, 0), (W, 0), (W, H), (0, H)]
    for i in range(4):
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetStart(P(*corners[i])); seg.SetEnd(P(*corners[(i + 1) % 4]))
        seg.SetLayer(pcbnew.Edge_Cuts); seg.SetWidth(FromMM(0.1))
        board.Add(seg)

    def zone(layer_ids, pts, netname=None, keepout=False):
        z = pcbnew.ZONE(board)
        ls = pcbnew.LSET()
        for l in layer_ids:
            ls.AddLayer(l)
        z.SetLayerSet(ls)
        ol = z.Outline(); ol.NewOutline()
        for x, y in pts:
            ol.Append(P(x, y).x, P(x, y).y)
        if keepout:
            z.SetIsRuleArea(True)
            z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True)
            z.SetDoNotAllowZoneFills(True); z.SetDoNotAllowPads(False)
            z.SetDoNotAllowFootprints(False)
        else:
            z.SetNet(net(netname))
            z.SetLocalClearance(FromMM(0.3))
            z.SetMinThickness(FromMM(0.25))
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
            z.SetThermalReliefGap(FromMM(0.3)); z.SetThermalReliefSpokeWidth(FromMM(0.5))
        board.Add(z)

    # antenna keep-out: no copper on either layer under the PCB antenna
    zone([pcbnew.F_Cu, pcbnew.B_Cu], [(12.8, 0), (32.2, 0), (32.2, 6.6), (12.8, 6.6)], keepout=True)
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        zone([layer], corners, "GND")

    # silkscreen labels
    def text(s, x, y, size=0.9, rot=0, layer=pcbnew.F_SilkS):
        t = pcbnew.PCB_TEXT(board)
        t.SetText(s); t.SetPosition(P(x, y)); t.SetLayer(layer)
        t.SetTextSize(VECTOR2I(FromMM(size), FromMM(size))); t.SetTextThickness(FromMM(size * 0.15))
        t.SetTextAngleDegrees(rot)
        if layer == pcbnew.B_SilkS:
            t.SetMirrored(True)
        board.Add(t)

    text("X", 8.0, 38.5, 2.0); text("Ya", 23.75, 38.5, 2.0); text("Yb", 39.5, 38.5, 2.0)
    for x0 in (0.0, 15.75, 31.5):             # orientation marks for each driver socket
        text("VM", x0 + 3.9, 47.45, 0.7); text("DIR", x0 + 11.7, 29.67, 0.7)
    text("Doodlebed / TMC2209", W / 2, 60.0, 1.2, layer=pcbnew.B_SilkS)
    text("12V in, centre +", W / 2, 10.0, 1.0, layer=pcbnew.B_SilkS)

    for fp in board.GetFootprints():       # keep values off the crowded silkscreen
        fp.Value().SetVisible(False)

    if "-v" in sys.argv:
        for fp in board.GetFootprints():
            b = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
            print("%-5s x[%6.2f,%6.2f] y[%6.2f,%6.2f]" % (fp.GetReference(), ToMM(b.GetLeft()) - OX,
                  ToMM(b.GetRight()) - OX, ToMM(b.GetTop()) - OY, ToMM(b.GetBottom()) - OY))
    write_project()
    pcbnew.SaveBoard(OUT, board)
    board = pcbnew.LoadBoard(OUT)          # reload so the project's net classes apply
    ok = pcbnew.ExportSpecctraDSN(board, OUT.replace(".kicad_pcb", ".dsn"))
    print("wrote", OUT, "| dsn:", ok, "| nets:", len(nets), "| parts:", len(PARTS))


if __name__ == "__main__":
    main()
