# Using the app

![The Doodlebed app](images/app.png)

The app is a web page. Nothing is installed and nothing is uploaded: pictures are converted in your browser.

## Start it

```bash
cd app
python3 -m http.server 8000
```

Open `http://localhost:8000` in **Chrome** or **Edge**. Safari and Firefox cannot talk to USB or Bluetooth devices from a web page.

After updating the app files, reload with Cmd+Shift+R (Ctrl+Shift+R on Windows) so the browser does not keep old copies.

## Connect

1. Plug the plotter into USB and switch its 12 V supply on.
2. Choose **USB** next to the Connect button (or Bluetooth or WiFi with the ESP32 firmware).
3. Press **Connect** and pick the plotter's port.

The status next to the button changes from "Not connected" once the plotter answers.

## Set the starting point

The plotter has no end stops, so it does not know where it is. Every drawing starts and ends at the **top centre** of the drawing area.

1. Slide the X rack by hand, or with the **X−** and **X+** buttons, until it sticks out equally on both sides.
2. Move the bed until the pen is at the top edge of where the drawing should go.
3. Press **Set zero here**.

Press **Trace frame** to watch the pen travel round the outline of the drawing with the pen lifted. If it runs off the paper, move the paper or the drawing and try again.

## Choose what to draw

**Picture.** Drop in a photo or drawing, or paste one from the clipboard (Ctrl+V, or Cmd+V on a Mac), and pick a style:

| Style | Good for |
|---|---|
| Line | Line drawings: follows the middle of each line. On a shaded pencil drawing it draws the edges and leaves the shading out |
| Sketch | Pencil drawings and other shaded drawings: the lines as in Line, plus hatching where the drawing is shaded, denser where it is darker |
| Logo | Colour logos and clip-art: outlines each area of colour. Tick "Fill colours with hatching" to shade them |
| Outline | The edges of shapes |
| Hatch | Photos, as shading lines |
| Squiggle | Photos, as wavy lines |
| Fill | Solid black shapes |

"Line spacing" sets how dense the shading is. "Levels" sets how many shades of grey a photo is split into; in Sketch each level adds another direction of hatching.

**SVG.** Open or paste a vector file. Shapes are drawn as outlines.

**Text.** Type a few words. They are drawn in a single-stroke font.

**File.** Open a file of plotter commands, such as a circuit board resist job, or polylines as JSON.

**Make.** Generate a spirograph, a harmonograph, a maze, a tile pattern or a QR code. **Shuffle** gives a new one.

**PCB.** Draws etch resist on a copper board with a permanent marker: one of the two Doodlebed controller boards, or your own board from a picture of its copper. The copper is filled solid at its real size. See [etch-your-own-board.md](etch-your-own-board.md).

## Place it

- Choose a **Paper** size and direction, or leave it at the whole machine area.
- Tick **Paper held by magnets** if you use the [magnet pockets](../hardware/README.md#paper-magnets) in the bed. The preview shows the four magnets, and the drawing stays 10 mm from the paper edges so the pen cannot run into them. If you move or resize the drawing by hand, keep it off the magnets.
- In the preview, drag the drawing to move it, drag a corner to resize it, and drag the round handle to turn it. **Reset placement** undoes this.
- **Mirror** and **Flip** turn the drawing over.
- **Shortest pen travel** reorders the strokes to save time. **Simplify** removes tiny details.

The line under the preview shows the size of the drawing, the length of line and roughly how long it will take.

## Plot

Press **Plot**. The bar shows progress and the time left. **Pause** lifts the pen and waits. **Stop** ends the job.

Keep the browser tab open while plotting over USB or Bluetooth: the app sends the drawing one move at a time.

## Machine settings

Open **Machine settings** at the bottom of the left panel once, when you set the machine up. The settings are remembered in the browser.

- **Machine size**: Standard, Medium or Wide. Set this first, or drawings are scaled for the wrong area.
- **Pen up angle** and **Pen down angle**: servo angles, 110 and 90 by default. The closer together they are, the smaller the pen lift and the faster the drawing, because each lift takes less time. If the pen drags across the paper between lines, raise the pen up angle. The app also keeps the pen down when the next line starts within half a millimetre of the last one.
- **Drawing speed** and **Travel speed**: how fast the pen moves on the paper, and in the air between lines. 60 and 80 mm/s by default, up to 120. Lower the drawing speed if lines come out wobbly. These need the current Uno firmware; an ESP32 board keeps its built-in speed.
- **Reverse X** and **Reverse Y**: tick one if drawings come out mirrored.

## Test tools

The right-hand panel moves the machine directly:

- **Move by hand**: jog in steps of 1 to 50 mm.
- **Pen up** and **Pen down**.
- **Test patterns**: run an axis back and forth, or draw a square or a diagonal, at a size you choose. Tick "Draw with the pen" to put it on paper.
- **Console**: type a command such as `l100,0` or `Z90` and see what the plotter answers.

`app/test.html` is a smaller page with only these tools, for checking a new controller.
