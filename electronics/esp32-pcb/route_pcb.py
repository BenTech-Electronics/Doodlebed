"""Autoroute doodlebed-pcb.kicad_pcb with Freerouting and fill the ground pours.

Run after gen_pcb.py, with KiCad's bundled Python:

    python3 route_pcb.py [path/to/freerouting]

The Specctra export does not carry KiCad's net classes when scripted, so the
track widths are patched into the .dsn here.
"""
import os
import re
import subprocess
import sys

import pcbnew

from gen_pcb import OUT, POWER, SUPPLY, W, H, OX, OY

FREEROUTING = sys.argv[1] if len(sys.argv) > 1 else "/Applications/freerouting.app/Contents/MacOS/freerouting"
DSN = OUT.replace(".kicad_pcb", ".dsn")
SES = OUT.replace(".kicad_pcb", ".ses")
WIDTHS_UM = {"Main": 1000, "Power": 700, "Supply": 450}
MAIN = ["+12V", "VIN"]


def patch_dsn():
    s = open(DSN).read()
    m = re.search(r'\(class kicad_default(.*?)\(circuit\s*\(use_via ([^)]*)\)\s*\)\s*\(rule.*?\)\s*\)\s*\)', s, re.S)
    nets, via = m.group(1).split(), m.group(2)
    groups = {"Main": [n for n in nets if n in MAIN],
              "Power": [n for n in nets if n in POWER and n not in MAIN],
              "Supply": [n for n in nets if n in SUPPLY and n != "VBUS"]}   # VBUS pads are 0.85 mm pitch
    rest = [n for n in nets if not any(n in g for g in groups.values())]

    def cls(name, members, width):
        return ("(class %s %s\n      (circuit\n        (use_via %s)\n      )\n"
                "      (rule\n        (width %d)\n        (clearance 200)\n      )\n    )"
                % (name, " ".join(members), via, width))

    block = "\n    ".join([cls("kicad_default", rest, 250)] +
                          [cls(k, v, WIDTHS_UM[k]) for k, v in groups.items()])
    s = s[:m.start()] + block + s[m.end():]
    # Drop the ground planes from the router's view so GND is routed as real
    # tracks; the pours are then extra copper rather than the only connection.
    while True:
        i = s.find("(plane ")
        if i < 0:
            break
        depth, j = 0, i
        while True:
            depth += {"(": 1, ")": -1}.get(s[j], 0)
            j += 1
            if depth == 0:
                break
        s = s[:i] + s[j:]
    open(DSN, "w").write(s)


def stitch(board, pitch=2.5, dia=0.7, drill=0.3, gap=0.35):
    """Tie the top and bottom ground pours together with a grid of vias."""
    mm = pcbnew.ToMM
    gnd = board.FindNet("GND")
    r = dia / 2
    boxes, segs = [], []          # keep-away rectangles and track segments, in mm
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            b = pad.GetBoundingBox()
            m = r + gap
            boxes.append((mm(b.GetLeft()) - m, mm(b.GetTop()) - m, mm(b.GetRight()) + m, mm(b.GetBottom()) + m))
    for t in board.GetTracks():
        if t.GetNetCode() == gnd.GetNetCode():
            continue
        a, b = t.GetStart(), t.GetEnd()
        segs.append((mm(a.x), mm(a.y), mm(b.x), mm(b.y), mm(t.GetWidth()) / 2 + r + gap))
    boxes.append((OX + 12.3, OY - 1, OX + 32.7, OY + 7.1))      # antenna keep-out

    def dist(px, py, x1, y1, x2, y2):
        dx, dy = x2 - x1, y2 - y1
        l2 = dx * dx + dy * dy
        t = 0 if l2 == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / l2))
        return ((px - x1 - t * dx) ** 2 + (py - y1 - t * dy) ** 2) ** 0.5

    added = []
    y = 1.2
    while y < H - 1.0:
        x = 1.2
        while x < W - 1.0:
            px, py = OX + x, OY + y
            if (not any(b[0] < px < b[2] and b[1] < py < b[3] for b in boxes)
                    and not any(dist(px, py, *sg[:4]) < sg[4] for sg in segs)):
                v = pcbnew.PCB_VIA(board)
                v.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(px), pcbnew.FromMM(py)))
                v.SetWidth(pcbnew.F_Cu, pcbnew.FromMM(dia))
                v.SetDrill(pcbnew.FromMM(drill))
                v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
                v.SetNet(gnd)
                board.Add(v)
                added.append(v)
            x += pitch
        y += pitch
    # A stitching via only helps where both pours actually reach it: fill, drop
    # the ones left stranded on either layer, and fill again.
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())
    zones = [z for z in board.Zones() if not z.GetIsRuleArea()]
    kept = 0
    for v in added:
        on = [any(z.IsOnLayer(l) and z.HitTestFilledArea(l, v.GetPosition()) for z in zones)
              for l in (pcbnew.F_Cu, pcbnew.B_Cu)]
        if all(on):
            kept += 1
        else:
            board.Remove(v)
    return kept


def main():
    patch_dsn()
    if os.path.exists(SES):
        os.remove(SES)
    subprocess.run([FREEROUTING, "-de", DSN, "-do", SES, "-mp", "40"], check=False)
    if not os.path.exists(SES):
        sys.exit("freerouting produced no session file")
    board = pcbnew.LoadBoard(OUT)
    if not pcbnew.ImportSpecctraSES(board, SES):
        sys.exit("could not import " + SES)
    n_vias = stitch(board)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(OUT, board)
    print("routed:", len(board.GetTracks()), "track segments and vias,", n_vias, "ground stitching vias")


if __name__ == "__main__":
    main()
