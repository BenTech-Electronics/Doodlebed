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
- A fine permanent marker that fits the pen holder. Measure the width of the line it draws; you enter it in the app.
- Etchant (ferric chloride or similar), a plastic tray, gloves and eye protection.
- A small drill with 0.8, 1.0 and 1.3 mm bits.

## Steps

1. **Check for mirroring.** Plot a word on paper from the Text tab. It must read normally. The resist job is already mirrored for the copper side; an extra mirror would ruin it.
2. **Clean the copper** with fine abrasive and wipe it with alcohol. Do not touch the surface afterwards.
3. **Fix the blank to the bed** with tape, long side along X. Fit the marker and check that it touches the copper with the pen down.
4. **Choose the board.** In the app open the **PCB** tab and pick the board. Enter your marker's line width. The preview shows the copper with the ink on it.
5. **Set the pen and the speed.** In Machine settings, set the pen angles so the marker touches the copper with the pen down and clears it with the pen up. The PCB tab has its own drawing speed, 30 mm/s to start with; go slower if the ink comes out thin.
6. **Set the start point.** The drawing starts 1 mm below the pen's start position and is centred on it, left to right. Put the pen at the top centre of the blank and press **Set zero here**.
7. **Trace frame** to check that the whole drawing lands on the copper, then **Plot**.
8. **Inspect.** Touch up gaps and thin spots by hand with the same marker. For a thicker coat tick **Draw everything twice** before plotting, or plot again without moving the board.
9. **Etch**, rinse, and clean the ink off with alcohol.
10. **Drill.** Every pad has a bare dot in the middle, which etches into a centre mark for the drill. Hole sizes are listed in [electronics/README.md](../electronics/README.md).
11. **Solder.** For the home-etched board, the wire links go on first. For the compact board, the surface-mount parts and 0-ohm jumpers go on first. Then sockets, headers and the larger parts.
12. **Test before fitting the drivers.** Connect 12 V with no stepsticks and no processor board fitted, and check for 5 V at the servo header. Then fit the boards, with 12 V off.

## How the copper is filled

The marker goes round every track and pad half a line width inside its edge, then again further in until the middle is covered. Neighbouring passes overlap, and anything narrower than the marker gets one pass down its middle. The passes follow the copper, so a straight track is drawn as straight lines along it.

## Your own board

Choose **My own board, from a picture** in the PCB tab.

- Export the copper layer from your PCB program as a black and white picture, cropped to the copper, at 600 dpi or more. Turn on small drill marks if the program offers them: they are left bare and guide the drill.
- Enter the width that picture has on the real board, in mm. The board is drawn at exactly that size, so measure a known distance on a paper plot before using copper.
- Tick **Copper is the light part** if the picture is white on black.
- Tick **Mirror** if the picture shows the board from the component side. Text on the copper side must read normally in the preview only if it does on the real copper.
- Keep tracks at least twice as wide as the marker line where you can, and leave gaps wider than the line.

## Without the app's PCB tab

Each board folder also holds a ready-made command file for a 0.5 mm line, `doodlebed-home-resist.txt` and `doodlebed-mini-resist.txt`. Open it in the **File** tab. It uses fixed pen angles of 150 and 90. To make it for another line width:

```bash
cd electronics/esp32-mini-home-etch
/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 gen_plot.py 0.7
```

A thicker line needs fewer strokes but leaves less room between tracks. All tracks on the two Doodlebed boards are 1 mm wide.
