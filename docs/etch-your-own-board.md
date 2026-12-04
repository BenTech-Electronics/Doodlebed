# Etch your own controller board

Two of the controller boards in [`electronics/`](../electronics/) are designed to be made at home, with the plotter itself drawing the pattern. The plotter draws the tracks onto bare copper with a permanent marker. The ink protects the copper underneath while the rest is etched away.

**This has not been tried yet.** The boards and the plot jobs are finished designs; the first real board is still to be made. Do a test on a scrap of copper before you commit a full blank.

## Which board

| | Home-etched | Compact |
|---|---|---|
| Folder | `electronics/esp32-home-etch/` | `electronics/esp32-mini-home-etch/` |
| Board size | 76 x 82 mm | 58.5 x 72.5 mm |
| Drawing size | 79 x 72 mm | 67 x 54 mm |
| Processor board | ESP32-S3-DevKitC-1 | ESP32-S3 Super Mini |
| Soldering | Through-hole only, plus five wire links | Through-hole, plus nine surface-mount parts (1206 size and two diodes). No wire links |

Both fit the standard machine's drawing area.

## You need

- A working Doodlebed. Build it with the Uno and CNC shield first.
- Single-sided copper-clad board, a little larger than the board.
- A fine permanent marker that fits the pen holder. The jobs assume a line 0.5 mm wide.
- Etchant (ferric chloride or similar), a plastic tray, gloves and eye protection.
- A small drill with 0.8, 1.0 and 1.3 mm bits.

## Steps

1. **Check for mirroring.** Plot a word on paper from the Text tab. It must read normally. The resist job is already mirrored for the copper side; an extra mirror would ruin it.
2. **Clean the copper** with fine abrasive and wipe it with alcohol. Do not touch the surface afterwards.
3. **Fix the blank to the bed** with tape, long side along X. Fit the marker and check that it touches the copper with the pen down.
4. **Set the start point.** The drawing starts 1 mm below the pen's start position and is centred on it, left to right. Put the pen at the top centre of the blank and press **Set zero here**.
5. **Open the job.** In the app choose the **File** tab and open `doodlebed-home-resist.txt` or `doodlebed-mini-resist.txt`. The preview should match the `-resist.png` picture in the board's folder.
6. **Trace the frame** to check that the whole drawing lands on the copper, then **Plot**.
7. **Inspect.** Touch up gaps and thin spots by hand with the same marker. A second pass over the same lines gives a thicker coat if the plotter has not been moved.
8. **Etch**, rinse, and clean the ink off with alcohol.
9. **Drill.** Every pad has a bare dot in the middle, which etches into a centre mark for the drill. Hole sizes are listed in [electronics/README.md](../electronics/README.md).
10. **Solder.** For the home-etched board, the wire links go on first. For the compact board, the surface-mount parts and 0-ohm jumpers go on first. Then sockets, headers and the larger parts.
11. **Test before fitting the drivers.** Connect 12 V with no stepsticks and no processor board fitted, and check for 5 V at the servo header. Then fit the boards, with 12 V off.

## Another pen width

The job is made for a 0.5 mm line. For a different marker, regenerate it with the line width in mm:

```bash
cd electronics/esp32-mini-home-etch
/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 gen_plot.py 0.7
```

A thicker line needs fewer strokes but leaves less room between tracks. All tracks are 1 mm wide.
