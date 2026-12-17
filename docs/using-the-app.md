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

With "Fit to the area" ticked, a plain border round the picture is left out, so the drawing itself fills the paper. Small pictures of logos are enlarged before they are traced, but lettering that is only a few pixels high in the picture cannot come out sharp: for a logo, an SVG file gives the best result.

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

While a plot is paused, the app also keeps the motors switched on. Left alone, the firmware lets go of them after 30 seconds, and a nudge would then shift the rest of the drawing.

## Simulate

**Simulate** plays the job on a model of the machine instead of the real one. You do not need to be connected, and nothing is sent to the plotter.

It runs the very commands the plotter would get, and shows:

- the paper from above, with the ink appearing and the carriage moving
- with the two-pen carriage, the servo arm and both pens from the front, to scale
- a list of what it found: a move outside the travel, a pen dragging across the paper, a pen pushed into its spring cap, the arm hitting the carriage

The model follows the firmware's rules and, for the two-pen carriage, the heights measured on the CAD model. It cannot know about play in the printed parts, a servo that does not turn exactly as told, or a pen that sits askew, so the first real plot is still a test.

## Two pens

With the [two-pen carriage](../hardware/README.md#two-pen-carriage) the app draws in two colours without anyone changing the pen. Tick **Two-pen carriage** in Machine settings. A **Two pens** group then appears under Layout.

- **Pen 1 colour** and **Pen 2 colour**: set them to the colours of the pens you have put in. Pen 1 is the left one.
- **Pen 2 draws**:
  - *The parts in its colour*: in a picture or an SVG, every colour goes to the pen whose colour is nearer. A black and red drawing is split into its black lines and its red lines.
  - *Every second stroke*, *Everything* or *Nothing*: for text, patterns and anything else without colours.

The preview shows each pen's lines in its colour. Pen 1 draws all of its lines first, then pen 2.

**Choosing by hand.** A small bar sits in the top left corner of the preview: **Move**, **Pen 1**, **Pen 2**, **Reset**. Press Pen 1 or Pen 2, then click a line to give it to that pen, or drag across several lines to take them all. Press Move again to move, resize or turn the drawing. Reset forgets what you picked. Your picks are kept while you change colours or angles, and are dropped when you load another drawing or change its layout.

What changes with two pens:

- **The drawing area is narrower.** The pens are 33.8 mm apart, and only the part both can reach is used. On the standard size that is 104 mm instead of 138 mm.
- **Start with pen 1** over the top centre of the paper, not with the middle of the carriage.
- **PCB resist and command files** use pen 1 only. A command file made for the one-pen carriage has the wrong servo angles for this one; the app says so next to the preview.

Set it up once, in Machine settings:

1. **Angles.** The board sends the servo to 150 when it starts. Fit the arm level at that angle and leave **Both pens up** at 150. **Pen 1 down** and **Pen 2 down** are 170 and 130: 20 degrees to either side. If the wrong pen goes down, swap the two numbers. Stay between 18 and 22 degrees of tilt: with less the pen does not reach the paper firmly, with more the arm touches the carriage. Clamp each pen with **Both pens up** pressed, its tip about 1.5 mm above the paper.
2. **Distance between the pens.** Put paper in and press the **Two pens** test pattern. Both pens draw a 10 mm cross at the same spot. If the cross of pen 2 lies to the right of the other, add that distance to **Pen 2 is right of pen 1 by**; if it lies lower, add it to **and below it by**. Repeat until the crosses sit on each other. Do this again whenever you change a pen.

Try a setting in **Simulate** before you try it on the machine: it shows at once if an angle would jam the arm.

## Machine settings

Open **Machine settings** at the bottom of the left panel once, when you set the machine up. The settings are remembered in the browser.

- **Machine size**: Standard, Medium or Wide. Set this first, or drawings are scaled for the wrong area.
- **Pen up angle** and **Pen down angle**: servo angles, 110 and 90 by default. The closer together they are, the smaller the pen lift and the faster the drawing, because each lift takes less time. If the pen drags across the paper between lines, raise the pen up angle. The app also keeps the pen down when the next line starts within half a millimetre of the last one.
- **Drawing speed** and **Travel speed**: how fast the pen moves on the paper, and in the air between lines. 60 and 80 mm/s by default, up to 120. Lower the drawing speed if lines come out wobbly. These need the current Uno firmware; an ESP32 board keeps its built-in speed.
- **Reverse X** and **Reverse Y**: tick one if drawings come out mirrored.

## Test tools

The right-hand panel moves the machine directly:

- **Move by hand**: jog in steps of 1 to 50 mm.
- **Pen up** and **Pen down**. With the two-pen carriage: **Pens up**, **Pen 1 down** and **Pen 2 down**.
- **Test patterns**: run an axis back and forth, or draw a square or a diagonal, at a size you choose. Tick "Draw with the pen" to put it on paper.
- **Console**: type a command such as `l100,0` or `Z90` and see what the plotter answers.

`app/test.html` is a smaller page with only these tools, for checking a new controller.
