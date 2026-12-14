# Troubleshooting

Most of these came up while the first machine was being built.

## Power and connection

**The Uno's light is off although 12 V is connected.**
The 12 V supply only feeds the motors. Plug in the USB cable as well.

**The app will not connect, or the Connect button does nothing.**
Use Chrome or Edge, and open the app from `http://localhost:8000`, not as a file. Only one program can hold the port: close the Arduino IDE's serial monitor and any other tab that is connected.

**Uploading firmware fails with "resource busy".**
The app is still connected. Press **Disconnect**, then upload.

**The app looks the same after an update.**
The browser kept old files. Reload with Cmd+Shift+R (Ctrl+Shift+R on Windows).

## Motors

**A motor buzzes or vibrates but does not turn.**
Almost always the cable. A stepper has two coils, and each coil must land on its own pair of pins. Cables that came with other equipment are often wired differently. Try another cable, or swap the two middle wires at one end. Check this before blaming the motor or the driver: on the first machine a "dead" motor turned out to be its cable.

**A motor does nothing at all.**
Check that 12 V is on, that the driver is pushed fully into its socket and the right way round, and that the current trimmer is not turned all the way down.

**A motor turns the wrong way.**
Turn its plug round on the shield (with 12 V off), or flip its `INVERT` setting in the sketch.

**The bed twists instead of sliding.**
One Y motor is running backwards. Turn that motor's plug round.

**Motors lose their place on fast moves.**
Raise the current a little, or lower the drawing and travel speed in the app (Machine settings). If that is not enough, lower `ACCEL` in the sketch. Also check for a tight spot by sliding the axis by hand with the power off.

**Motors or drivers get very hot.**
Turn the current down. Add the small heatsinks that come with the drivers.

## Pen

**The servo does not move.**
Check the three wires against the picture in [wiring.md](wiring.md). If the wiring is right, try another servo: cheap SG90s do fail, and one was dead on arrival here.

**The servo arm hits the frame or cannot reach.**
The horn is on at the wrong angle. Send `Z90` from the console, pull the horn off, and push it back on so that it lies level, pointing at the pen holder.

**The pen lifts too little, or too much.**
Change the pen up angle under Machine settings in the app.

**Lines are faint, or the pen skips.**
The pen only rests on the paper under its own weight. Try a pen that writes with little pressure (gel pens and fineliners are good, ballpoints are not), or fit the [pen spring cap](../hardware/README.md#pen-spring-cap).

**There is a blob at the start of each line.**
The pen is landing hard. Reduce the pen lift in the app, or raise `DOWN_MS_PER_DEG` in the sketch (2.7 by default).

## Drawings

**The drawing is mirrored.**
Tick **Reverse X** under Machine settings. To make it permanent, change `X_INVERT` in the sketch and untick the box again.

**The drawing is upside down.**
Tick **Reverse Y**, or turn the paper round.

**The drawing is stretched or squashed in one direction.**
`Y_PINION_TEETH` in the sketch does not match the printed parts: 48 for NEMA 17, 40 for NEMA 14.

**Everything is twice or half the right size.**
`MICROSTEPS` in the sketch does not match the drivers.

**The drawing runs off the paper or the pen carriage hits the end.**
The start point was not at the top centre. Set zero again and use **Trace frame** before plotting. Also check that Machine size matches your machine.

**Lines that should meet do not quite meet.**
There is play in a gear. With the power off, feel for slack at each pinion, and press the motor a little closer to its rack.
