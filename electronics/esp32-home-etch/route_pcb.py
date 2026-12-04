"""Route doodlebed-home.kicad_pcb on one copper layer with Freerouting.

Run after gen_pcb.py, with KiCad's bundled Python:

    python3 route_pcb.py [path/to/freerouting]

The bottom layer is the etched copper. The top layer is made very expensive
for the router, so it is only used where a connection cannot be made on the
bottom. Every top-layer path stands for one insulated wire link, soldered on
the copper side between the pads at its ends; the list is written to
doodlebed-home-links.txt. The router is run with several cost settings
and the result with the fewest links is kept.
"""
import os
import re
import shutil
import subprocess
import sys

import pcbnew

from gen_pcb import OUT, POWER, TRACK, POWER_TRACK, CLEAR, LINK_PAD, LINK_DRILL, OX, OY

FREEROUTING = sys.argv[1] if len(sys.argv) > 1 else "/Applications/freerouting.app/Contents/MacOS/freerouting"
DSN = OUT.replace(".kicad_pcb", ".dsn")
SES = OUT.replace(".kicad_pcb", ".ses")
LINKS = OUT.replace(".kicad_pcb", "-links.txt")
VIA = '"Via[0-1]_%d:%d_um"' % (LINK_PAD * 1000, LINK_DRILL * 1000)
# (cost of a link pad, cost factor of top-layer track) settings to try
COSTS = [(400, 12.0), (300, 15.0), (100, 8.0), (1000, 30.0), (50, 20.0), (200, 5.0), (600, 50.0), (150, 12.0)]

SETTINGS = """(autoroute_settings
      (fanout off)
      (autoroute on)
      (postroute on)
      (vias on)
      (via_costs %d)
      (plane_via_costs 5)
      (start_ripup_costs 100)
      (start_pass_no 1)
      (layer_rule F.Cu
        (active on)
        (preferred_direction horizontal)
        (preferred_direction_trace_costs %.1f)
        (against_preferred_direction_trace_costs %.1f)
      )
      (layer_rule B.Cu
        (active on)
        (preferred_direction vertical)
        (preferred_direction_trace_costs 1.0)
        (against_preferred_direction_trace_costs 1.0)
      )
    )"""


def patch_dsn(s, via_cost, top_cost):
    um = lambda mm: int(round(mm * 1000))
    s = s.replace('"Via[0-1]_600:300_um"', VIA)
    s = s.replace("(shape (circle F.Cu 600))", "(shape (circle F.Cu %d))" % um(LINK_PAD))
    s = s.replace("(shape (circle B.Cu 600))", "(shape (circle B.Cu %d))" % um(LINK_PAD))
    s = re.sub(r"\(rule\s*\(width 200\)\s*\(clearance 200\)\s*\(clearance 50 \(type smd_smd\)\)\s*\)",
               "(rule\n      (width %d)\n      (clearance %d)\n    )\n    %s" % (
                   um(TRACK), um(CLEAR), SETTINGS % (via_cost, top_cost, top_cost)),
               s, count=1)
    m = re.search(r'\(class kicad_default(.*?)\(circuit\s*\(use_via ("[^"]*"|[^)\s]*)\)\s*\)\s*\(rule.*?\)\s*\)\s*\)', s, re.S)
    nets = m.group(1).split()
    power = [n for n in nets if n in POWER]
    rest = [n for n in nets if n not in POWER]

    def cls(name, members, width):
        return ("(class %s %s\n      (circuit\n        (use_via %s)\n      )\n"
                "      (rule\n        (width %d)\n        (clearance %d)\n      )\n    )"
                % (name, " ".join(members), VIA, um(width), um(CLEAR)))

    s = s[:m.start()] + cls("kicad_default", rest, TRACK) + "\n    " + cls("Power", power, POWER_TRACK) + s[m.end():]
    open(DSN, "w").write(s)


def links(board):
    """Group top-layer tracks into wire links: [(net, length_mm, [end names])]."""
    mm = pcbnew.ToMM
    top = [t for t in board.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T and t.GetLayer() == pcbnew.F_Cu]
    key = lambda p: (p.x, p.y)
    parent = {}

    def find(a):
        while parent.setdefault(a, a) != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for t in top:
        parent[find(key(t.GetStart()))] = find(key(t.GetEnd()))
    groups = {}
    for t in top:
        g = groups.setdefault(find(key(t.GetStart())), {"net": t.GetNetname(), "len": 0.0, "pts": {}})
        g["len"] += mm(t.GetLength())
        for p in (t.GetStart(), t.GetEnd()):
            g["pts"][key(p)] = g["pts"].get(key(p), 0) + 1
    names = {}
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            names[key(pad.GetPosition())] = "%s pin %s" % (fp.GetReference(), pad.GetNumber())
    n_hole = 0
    for t in board.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T:
            p = t.GetPosition()
            names[key(p)] = "link pad at %.1f, %.1f mm" % (mm(p.x) - OX, mm(p.y) - OY)
    out = []
    for g in groups.values():
        ends = [names.get(k, "?") for k, n in g["pts"].items() if k in names]
        out.append((g["net"], g["len"], sorted(ends)))
    return sorted(out)


def one_try():
    if os.path.exists(SES):
        os.remove(SES)
    subprocess.run([FREEROUTING, "-de", DSN, "-do", SES, "-mp", "60"], check=False,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if not os.path.exists(SES):
        return None
    board = pcbnew.LoadBoard(OUT)
    if not pcbnew.ImportSpecctraSES(board, SES):
        return None
    for t in board.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T:
            t.SetWidth(pcbnew.F_Cu, pcbnew.FromMM(LINK_PAD))
            t.SetDrill(pcbnew.FromMM(LINK_DRILL))
    board.BuildConnectivity()
    ls = links(board)
    score = (board.GetConnectivity().GetUnconnectedCount(True), len(ls), sum(l[1] for l in ls))
    return score, board, ls


def main():
    pristine = open(DSN).read()
    best = None
    for via_cost, top_cost in COSTS:
        patch_dsn(pristine, via_cost, top_cost)
        r = one_try()
        if r is None:
            print("costs %d/%g: router failed" % (via_cost, top_cost))
            continue
        print("costs %d/%g: %d unconnected, %d wire links, %.0f mm" % ((via_cost, top_cost) + r[0]))
        if best is None or r[0] < best[0]:
            best = r
            pcbnew.SaveBoard(OUT + ".best", r[1])
    if best is None:
        sys.exit("no routing result")
    shutil.move(OUT + ".best", OUT)
    board = pcbnew.LoadBoard(OUT)
    mm = pcbnew.ToMM
    bot = [t for t in board.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T and t.GetLayer() == pcbnew.B_Cu]
    thin = [t for t in bot if t.GetWidth() < pcbnew.FromMM(TRACK)]
    print("kept: %d unconnected, %d wire links" % best[0][:2])
    print("bottom copper: %d segments, %.0f mm (%d necked, %.0f mm)" % (
        len(bot), sum(mm(t.GetLength()) for t in bot), len(thin), sum(mm(t.GetLength()) for t in thin)))
    with open(LINKS, "w") as f:
        f.write("Wire links: insulated wire on the copper side, soldered pad to pad.\n\n")
        for i, (net, length, ends) in enumerate(best[2]):
            line = "%d. %-7s %s" % (i + 1, net, "  to  ".join(ends))
            f.write(line + "\n")
            print("  ", line)
    for ext in (".dsn", ".ses"):
        p = OUT.replace(".kicad_pcb", ext)
        if os.path.exists(p):
            os.remove(p)


if __name__ == "__main__":
    main()
