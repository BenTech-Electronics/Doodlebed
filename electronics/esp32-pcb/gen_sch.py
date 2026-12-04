"""Generate doodlebed-pcb.kicad_sch from the same part/net table as gen_pcb.py.

Every part is drawn as a labelled box and every pin carries a net label, so
the sheet reads as a wiring list rather than a hand-drawn schematic. It exists
so the project opens in KiCad with schematic and board in agreement.

Run with KiCad's bundled Python (it needs pcbnew to read the footprint pads).
"""
import os
import uuid

import pcbnew

from gen_pcb import FPLIB, HERE, PARTS

OUT = os.path.join(HERE, "doodlebed-pcb.kicad_sch")
ROOT = str(uuid.uuid4())

ESP_NAMES = ["GND", "3V3", "EN", "IO4", "IO5", "IO6", "IO7", "IO15", "IO16", "IO17", "IO18", "IO8",
             "IO19/D-", "IO20/D+", "IO3", "IO46", "IO9", "IO10", "IO11", "IO12", "IO13", "IO14",
             "IO21", "IO47", "IO48", "IO45", "IO0", "IO35", "IO36", "IO37", "IO38", "IO39", "IO40",
             "IO41", "IO42", "RXD0", "TXD0", "IO2", "IO1", "GND", "GND(EP)"]
STICK_NAMES = ["GND", "VIO", "M1B", "M1A", "M2A", "M2B", "GND", "VM", "EN", "MS1", "MS2",
               "PDN_UART", "PDN_UART", "CLK", "STEP", "DIR"]
NAMES = {
    "U1": dict((str(i + 1), n) for i, n in enumerate(ESP_NAMES)),
    "U5": {"1": "VIN", "2": "GND", "3": "VOUT"},
    "U6": {"1": "VIN", "2": "GND", "3": "EN", "4": "NC", "5": "VOUT"},
    "J1": {"1": "CENTRE+", "2": "SLEEVE", "3": "SWITCH"},
    "C1": {"1": "+", "2": "-"},
}
for r in ("U2", "U3", "U4"):
    NAMES[r] = dict((str(i + 1), n) for i, n in enumerate(STICK_NAMES))
for r in ("D1", "D2", "D3", "LED1"):
    NAMES[r] = {"1": "K", "2": "A"}

G = 2.54


def q(s):
    return '"' + s.replace('"', "'") + '"'


def uid():
    return str(uuid.uuid4())


def natural(k):
    return [int(t) if t.isdigit() else t for t in __import__("re").split(r"(\d+)", k)]


def main():
    lib, inst, labels = [], [], []
    x, y, colw = 40.0, 30.0, 82.0
    for ref, fpname, value, _x, _y, _rot, padnets in PARTS:
        flib, fname = fpname.split(":")
        fp = pcbnew.FootprintLoad(os.path.join(FPLIB, flib + ".pretty"), fname)
        pads = sorted({p.GetNumber() for p in fp.Pads() if p.GetNumber()}, key=natural)
        names = NAMES.get(ref, {})
        half = (len(pads) + 1) // 2 if len(pads) > 2 else 1
        left, right = pads[:half], pads[half:]
        rows = max(len(left), len(right))
        w, h = 25.4, (rows + 1) * G
        if y + h > 280:
            x, y = x + colw, 30.0
        sym = "doodlebed:" + ref
        pins = []
        for side, plist in (("L", left), ("R", right)):
            for i, num in enumerate(plist):
                py = h / 2 - (i + 1) * G                  # symbol space, y up
                px, ang = (-w / 2 - G, 0) if side == "L" else (w / 2 + G, 180)
                pins.append('(pin passive line (at %.2f %.2f %d) (length 2.54) (name %s (effects (font (size 1 1)))) '
                            '(number %s (effects (font (size 1 1)))))' % (px, py, ang, q(names.get(num, num)), q(num)))
                sx, sy = x + px, y + h / 2 - py           # sheet space, y down
                n = padnets.get(num)
                if n:
                    labels.append('(label %s (at %.2f %.2f %d) (effects (font (size 1.1 1.1)) (justify %s bottom)) (uuid %s))'
                                  % (q(n), sx, sy, 180 if side == "L" else 0, "right" if side == "L" else "left", q(uid())))
                else:
                    labels.append('(no_connect (at %.2f %.2f) (uuid %s))' % (sx, sy, q(uid())))
        lib.append('(symbol %s (pin_names (offset 0.5)) (exclude_from_sim no) (in_bom yes) (on_board yes)\n'
                   '  (property "Reference" %s (at 0 %.2f 0) (effects (font (size 1.27 1.27))))\n'
                   '  (property "Value" %s (at 0 %.2f 0) (effects (font (size 1.27 1.27))))\n'
                   '  (property "Footprint" %s (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
                   '  (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
                   '  (symbol %s (rectangle (start %.2f %.2f) (end %.2f %.2f) (stroke (width 0.254) (type default)) (fill (type background))))\n'
                   '  (symbol %s %s))'
                   % (q(sym), q(ref.rstrip("0123456789")), h / 2 + 3.8, q(value), h / 2 + 1.6, q(fpname),
                      q(ref + "_0_1"), -w / 2, h / 2, w / 2, -h / 2, q(ref + "_1_1"), "\n    ".join(pins)))
        cy = y + h / 2
        inst.append('(symbol (lib_id %s) (at %.2f %.2f 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid %s)\n'
                    '  (property "Reference" %s (at %.2f %.2f 0) (effects (font (size 1.27 1.27))))\n'
                    '  (property "Value" %s (at %.2f %.2f 0) (effects (font (size 1.27 1.27))))\n'
                    '  (property "Footprint" %s (at %.2f %.2f 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
                    '  (property "Datasheet" "" (at %.2f %.2f 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
                    '  %s\n'
                    '  (instances (project "doodlebed-pcb" (path %s (reference %s) (unit 1)))))'
                    % (q(sym), x, cy, q(uid()), q(ref), x, cy - h / 2 - 3.8, q(value), x, cy - h / 2 - 1.6,
                       q(fpname), x, cy, x, cy,
                       " ".join('(pin %s (uuid %s))' % (q(p), q(uid())) for p in pads), q("/" + ROOT), q(ref)))
        y += h + 14

    sch = ('(kicad_sch (version 20231120) (generator "doodlebed_gen") (generator_version "1.0") (uuid %s) (paper "A2")\n'
           '(title_block (title "Doodlebed controller: ESP32-S3 + 3x TMC2209") (rev "1"))\n'
           '(lib_symbols\n%s\n)\n%s\n%s\n(sheet_instances (path "/" (page "1"))))\n'
           % (q(ROOT), "\n".join(lib), "\n".join(labels), "\n".join(inst)))
    open(OUT, "w").write(sch)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
