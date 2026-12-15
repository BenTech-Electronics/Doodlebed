"""Turn the routed board into a pen-plotter job that draws the etch resist.

Run after gen_pcb.py, with KiCad's bundled Python:

    python3 gen_plot.py [pen_width_mm]

Writes
    doodlebed-mini-resist.txt   plotter commands: open it in the app's File tab,
                               or upload it on the plotter's WiFi page
    doodlebed-mini-resist.svg   preview of the pen strokes at pen width
    doodlebed-mini-copper.svg   the copper at true size, for the app's PCB tab

The drawing is the bottom copper seen from the copper side (mirrored), turned
so the board's long side lies along the plotter's X axis. Every copper shape
is filled with concentric pen passes that stay half a pen width inside its
edge, plus the centre line of every track, so thin tracks cannot drop out.
Each pad gets a small bare dot in the middle that etches into a drill guide.

The job starts and ends at the plotter origin (top centre of the work area);
the drawing begins MARGIN below it.
"""
import math
import os
import sys

import pcbnew

from gen_pcb import OUT, OX, OY

PEN = float(sys.argv[1]) if len(sys.argv) > 1 else 0.5   # width of the line the resist pen draws, mm
STEP = 0.6                    # distance between fill passes, in pen widths
DIMPLE = 0.5                  # bare dot in each pad, mm diameter
MM_PER_UNIT = 20 * 0.75 * math.pi / 512                  # one Doodlebed unit, 0.092 mm
WORKW, WORKH = 1500, 800      # plotter work area, steps
MARGIN = 1.0                  # mm between the plotter origin row and the drawing
PEN_UP, PEN_DOWN = 150, 90
TXT = OUT.replace(".kicad_pcb", "-resist.txt")
SVG = OUT.replace(".kicad_pcb", "-resist.svg")

mm, nm = pcbnew.ToMM, pcbnew.FromMM
ERR = nm(0.01)


def circle(poly, centre, r_mm, n=24):
    poly.NewOutline()
    for i in range(n):
        a = 2 * math.pi * i / n
        poly.Append(int(centre.x + nm(r_mm) * math.cos(a)), int(centre.y + nm(r_mm) * math.sin(a)))


def copper(board):
    """Bottom copper as one polygon set, with a dimple cut into every pad."""
    cu = pcbnew.SHAPE_POLY_SET()
    centre_lines, dimples = [], pcbnew.SHAPE_POLY_SET()
    for t in board.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T or t.GetLayer() == pcbnew.B_Cu:
            t.TransformShapeToPolygon(cu, pcbnew.B_Cu, 0, ERR, pcbnew.ERROR_INSIDE)
        if t.Type() == pcbnew.PCB_VIA_T:
            circle(dimples, t.GetPosition(), DIMPLE / 2)
        elif t.GetLayer() == pcbnew.B_Cu:
            centre_lines.append([(t.GetStart().x, t.GetStart().y), (t.GetEnd().x, t.GetEnd().y)])
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
                if pad.IsOnLayer(pcbnew.B_Cu):              # surface-mount pad: copper, no hole
                    pad.TransformShapeToPolygon(cu, pcbnew.B_Cu, 0, ERR, pcbnew.ERROR_INSIDE)
                continue
            if pad.GetAttribute() != pcbnew.PAD_ATTRIB_PTH:
                continue                                    # mounting holes carry no copper
            pad.TransformShapeToPolygon(cu, pcbnew.B_Cu, 0, ERR, pcbnew.ERROR_INSIDE)
            circle(dimples, pad.GetPosition(), DIMPLE / 2)
    cu.Simplify()
    dimples.Simplify()
    cu.BooleanSubtract(dimples)
    return cu, centre_lines


def rings(poly):
    out = []
    for i in range(poly.OutlineCount()):
        chains = [poly.Outline(i)] + [poly.Hole(i, j) for j in range(poly.HoleCount(i))]
        for c in chains:
            pts = [(c.CPoint(k).x, c.CPoint(k).y) for k in range(c.PointCount())]
            if len(pts) > 2:
                out.append(pts + [pts[0]])
    return out


def copper_svg(cu, path):
    """The copper itself, black on white at true size, laid out as the plotter draws it (seen from
    the copper side). The app's PCB tab fills this picture for any marker width."""
    shapes = []
    for i in range(cu.OutlineCount()):
        chains = [cu.Outline(i)] + [cu.Hole(i, j) for j in range(cu.HoleCount(i))]
        shapes.append([[(c.CPoint(k).x, c.CPoint(k).y) for k in range(c.PointCount())] for c in chains])
    pts = [q for sh in shapes for c in sh for q in c]
    x0, x1 = min(q[0] for q in pts), max(q[0] for q in pts)
    y0, y1 = min(q[1] for q in pts), max(q[1] for q in pts)
    w, h = mm(y1 - y0), mm(x1 - x0)                 # board Y along the plotter's X, board X along its Y
    with open(path, "w") as f:
        f.write('<svg xmlns="http://www.w3.org/2000/svg" width="%.3fmm" height="%.3fmm" viewBox="0 0 %.3f %.3f">\n' % (w, h, w, h))
        f.write('<rect width="%.3f" height="%.3f" fill="#fff"/>\n' % (w, h))
        for sh in shapes:
            d = " ".join("M" + " ".join("%.3f %.3f" % (mm(y - y0), mm(x - x0)) for x, y in c) + "Z" for c in sh)
            f.write('<path fill="#000" fill-rule="evenodd" d="%s"/>\n' % d)
        f.write("</svg>\n")
    print("copper: %.2f x %.2f mm -> %s" % (w, h, os.path.basename(path)))


def fill(cu):
    """Concentric passes: half a pen width inside the edge, then every STEP inwards."""
    strokes, k = [], 0
    while True:
        p = pcbnew.SHAPE_POLY_SET(cu)
        p.Deflate(nm(PEN / 2 + k * STEP * PEN), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, ERR)
        if p.OutlineCount() == 0:
            return strokes
        strokes += rings(p)
        k += 1


def simplify(p, eps):
    if len(p) < 3:
        return p
    keep = [False] * len(p)
    keep[0] = keep[-1] = True
    stack = [(0, len(p) - 1)]
    while stack:
        a, b = stack.pop()
        ax, ay = p[a]; dx, dy = p[b][0] - ax, p[b][1] - ay
        l2 = dx * dx + dy * dy
        best, bd = -1, eps
        for i in range(a + 1, b):
            t = max(0, min(1, ((p[i][0] - ax) * dx + (p[i][1] - ay) * dy) / l2)) if l2 else 0
            d = math.hypot(p[i][0] - ax - t * dx, p[i][1] - ay - t * dy)
            if d > bd:
                bd, best = d, i
        if best > 0:
            keep[best] = True
            stack += [(a, best), (best, b)]
    return [q for q, k in zip(p, keep) if k]


def order(strokes):
    """Greedy nearest neighbour. Closed loops may start at any corner, open strokes at either end."""
    left = list(strokes)
    out, x, y = [], 0.0, 0.0
    while left:
        best = None
        for i, s in enumerate(left):
            closed = s[0] == s[-1]
            cands = range(len(s) - 1) if closed else (0, len(s) - 1)
            for j in cands:
                d = (s[j][0] - x) ** 2 + (s[j][1] - y) ** 2
                if best is None or d < best[0]:
                    best = (d, i, j, closed)
        _, i, j, closed = best
        s = left.pop(i)
        if closed:
            s = s[j:-1] + s[:j] + [s[j]]
        elif j:
            s = s[::-1]
        out.append(s)
        x, y = s[-1]
    return out


def commands(strokes):
    out, lx, ly = ["Z%d" % PEN_UP], 0, 0

    def move(x, y):
        nonlocal lx, ly
        dx, dy = x - lx, y - ly
        lx, ly = x, y
        while abs(dx) + abs(dy) > 1000:
            n = math.ceil((abs(dx) + abs(dy)) / 1000)
            hx, hy = int(dx / n), int(dy / n)
            out.append("l%d,%d" % (hx, hy))
            dx -= hx; dy -= hy
        if dx or dy:
            out.append("l%d,%d" % (dx, dy))

    for s in strokes:
        move(*s[0])
        out.append("Z%d" % PEN_DOWN)
        for p in s[1:]:
            move(*p)
        out.append("Z%d" % PEN_UP)
    move(0, 0)
    return out


def main():
    board = pcbnew.LoadBoard(OUT)
    cu, centre = copper(board)
    copper_svg(cu, OUT.replace(".kicad_pcb", "-copper.svg"))
    strokes = fill(cu) + centre
    # board mm (component side, x right, y down) -> plotter mm: the board's Y runs along the
    # plotter's X and the board's X along the plotter's Y. Swapping the axes is a mirror, which
    # is exactly the view from the copper side.
    pts = [q for s in strokes for q in s]
    x0, x1 = min(q[0] for q in pts), max(q[0] for q in pts)
    y0, y1 = min(q[1] for q in pts), max(q[1] for q in pts)
    cy = (y0 + y1) / 2

    def to_plot(q):
        return (mm(q[1] - cy), mm(q[0] - x0) + MARGIN + PEN / 2)

    strokes = [simplify([to_plot(q) for q in s], 0.02) for s in strokes]
    strokes = [[(round(x / MM_PER_UNIT), round(y / MM_PER_UNIT)) for x, y in s] for s in strokes]
    strokes = [[p for i, p in enumerate(s) if i == 0 or p != s[i - 1]] for s in strokes]
    strokes = order([s for s in strokes if len(s) > 1])

    xs = [p[0] for s in strokes for p in s]; ys = [p[1] for s in strokes for p in s]
    half = PEN / 2 / MM_PER_UNIT
    print("drawing: %.1f x %.1f mm, pen %.2f mm" % ((max(xs) - min(xs)) * MM_PER_UNIT + PEN,
                                                   (max(ys) - min(ys)) * MM_PER_UNIT + PEN, PEN))
    if min(xs) - half < -WORKW / 2 or max(xs) + half > WORKW / 2 or min(ys) - half < 0 or max(ys) + half > WORKH:
        sys.exit("drawing does not fit the %dx%d work area" % (WORKW, WORKH))

    cmds = commands(strokes)
    with open(TXT, "w") as f:
        f.write("\n".join(cmds) + "\n")
    draw = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for s in strokes for a, b in zip(s, s[1:])) * MM_PER_UNIT
    travel, x, y = 0.0, 0, 0
    for s in strokes:
        travel += math.hypot(s[0][0] - x, s[0][1] - y)
        x, y = s[-1]
    print("%d strokes, %.1f m of line, %.1f m pen-up travel, %d commands -> %s" % (
        len(strokes), draw / 1000, travel * MM_PER_UNIT / 1000, len(cmds), os.path.basename(TXT)))

    u = MM_PER_UNIT
    with open(SVG, "w") as f:
        f.write('<svg xmlns="http://www.w3.org/2000/svg" width="%.0fmm" height="%.0fmm" viewBox="%.2f 0 %.2f %.2f">\n'
                % (WORKW * u, WORKH * u, -WORKW / 2 * u, WORKW * u, WORKH * u))
        f.write('<rect x="%.2f" y="0" width="%.2f" height="%.2f" fill="#c9834a"/>\n' % (-WORKW / 2 * u, WORKW * u, WORKH * u))
        f.write('<path d="M-3 0H3M0 0V3" stroke="red" stroke-width="0.3"/>\n')
        f.write('<g fill="none" stroke="#111" stroke-width="%.2f" stroke-linecap="round" stroke-linejoin="round">\n' % PEN)
        for s in strokes:
            f.write('<path d="M' + " ".join("%.2f %.2f" % (x * u, y * u) for x, y in s) + '"/>\n')
        f.write("</g>\n</svg>\n")
    print("preview ->", os.path.basename(SVG))


if __name__ == "__main__":
    main()
