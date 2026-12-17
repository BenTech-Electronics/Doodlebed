// Checks of the two-pen support, run on the simulated machine:  node sim.test.js
// Each case makes a job the way the app does, plays it on the simulator and looks at the ink.
"use strict";
const img2pl = require("./img2pl.js"), twinpen = require("./twin.js"), plotsim = require("./sim.js"), DATA = require("./twin-data.js");
const MM = plotsim.MM;
let failed = 0;
function check(name, ok, detail) {
  console.log((ok ? "ok    " : "FAIL  ") + name + (detail ? "   (" + detail + ")" : ""));
  if (!ok) failed++;
}
const errors = m => m.problems.filter(p => p.level === "error").map(p => p.text);
const warns = m => m.problems.filter(p => p.level === "warn").map(p => p.text);

// a drawing: pen 1 a square, pen 2 a circle through its corners and a cross in the middle
const mm = v => v / MM;
function drawing(cx) {
  const sq = [[-20, 10], [20, 10], [20, 50], [-20, 50], [-20, 10]].map(([x, y]) => [mm(x + cx), mm(y)]);
  const circle = []; for (let i = 0; i <= 72; i++) circle.push([mm(cx + 28.28 * Math.cos(i * Math.PI / 36)), mm(30 + 28.28 * Math.sin(i * Math.PI / 36))]);
  const c1 = [[mm(cx - 5), mm(30)], [mm(cx + 5), mm(30)]], c2 = [[mm(cx), mm(25)], [mm(cx), mm(35)]];
  circle.pen = 1; c1.pen = 1; c2.pen = 1;
  return [sq, circle, c1, c2];
}
const toMm = polys => polys.map(p => p.map(([x, y]) => [x * MM, y * MM]));
const W = 138, H = 74, OFF = DATA.pens_apart;
const setup = (o) => Object.assign({ both: 150, down: [170, 130], offset: [OFF, 0], real: [OFF, 0] }, o);
function play(polys, o, cmdsIn) {
  const t = setup(o);
  const cmds = cmdsIn || twinpen.commands(polys, { both: t.both, down: t.down, offset: [mm(t.offset[0]), mm(t.offset[1])] }, img2pl.commands);
  const shared = W - Math.abs(t.offset[0]);
  const m = plotsim.run(cmds, { twin: { both: t.both, down: t.down, real: t.real, data: DATA }, single: { up: 110, down: 90 },
    travel: { x0: -shared / 2 - t.offset[0], x1: shared / 2, y0: 0, y1: H } });
  m.cmds = cmds;
  return m;
}

{ // 1. the normal case
  const polys = drawing(0), m = play(polys, {});
  const want = toMm(polys);
  const a = plotsim.miss(want.filter((p, i) => !polys[i].pen), m.ink[0]), b = plotsim.miss(want.filter((p, i) => polys[i].pen), m.ink[1]);
  check("both pens draw where they should", a < 0.1 && b < 0.1, `pen 1 off by ${a.toFixed(3)} mm, pen 2 by ${b.toFixed(3)} mm`);
  check("no problems found", m.problems.length === 0, m.problems.map(p => p.text).join(" | "));
  check("one change of pen", m.sum.changes === 1, m.sum.changes + " changes");
  check("pen 1 draws the square only", Math.abs(m.sum.draw[0] - 160) < 0.5, m.sum.draw[0].toFixed(1) + " mm");
  check("pen 2 draws the circle and the cross", Math.abs(m.sum.draw[1] - (2 * Math.PI * 28.28 + 20)) < 1, m.sum.draw[1].toFixed(1) + " mm");
  check("parked pen stays under its spring cap", m.sum.parked < DATA.cap_room, m.sum.parked.toFixed(1) + " mm of " + DATA.cap_room);
  check("the carriage ends where it started", Math.abs(m.state.x) < 1 && Math.abs(m.state.y) < 1);
  console.log(`      ${m.cmds.length} commands, ${m.time.toFixed(0)} s, arm ${m.sum.gap.toFixed(1)} mm under the ledge of the pen that draws`);
}
{ // 2. the pens are really 0.6 mm further apart than the app was told
  const polys = drawing(0), m = play(polys, { real: [OFF + 0.6, 0.3] });
  const want = toMm(polys), b = plotsim.miss(want.filter((p, i) => polys[i].pen), m.ink[1]);
  check("a wrong pen distance shows as a shift of pen 2", Math.abs(b - Math.hypot(0.6, 0.3)) < 0.1, `pen 2 off by ${b.toFixed(2)} mm`);
}
{ // 3. the same, after typing the measured distance into the app
  const polys = drawing(0), m = play(polys, { real: [OFF + 0.6, 0.3], offset: [OFF + 0.6, 0.3] });
  const b = plotsim.miss(toMm(polys).filter((p, i) => polys[i].pen), m.ink[1]);
  check("and is gone once the measured distance is set", b < 0.1, `pen 2 off by ${b.toFixed(3)} mm`);
}
{ // 4. a job made for the one-pen carriage (Z90 / Z110)
  const cmds = img2pl.commands(drawing(0), { up: 110, down: 90 }).split("\n");
  const m = play(null, {}, cmds);
  check("a one-pen job on the two-pen carriage is caught", errors(m).some(t => /spring cap|runs into/.test(t)), errors(m)[0]);
}
{ // 5. too small a tilt
  const m = play(drawing(0), { down: [157, 143] });
  check("7 degrees of tilt: no pen reaches the paper", errors(m).some(t => /No pen ever/.test(t)) && m.sum.draw[0] + m.sum.draw[1] === 0, warns(m)[0]);
}
{ // 6. tilt on the small side
  const m = play(drawing(0), { down: [166, 134] });
  check("16 degrees of tilt: draws, with a warning", errors(m).length === 0 && warns(m).some(t => /only just/.test(t)), warns(m)[0]);
}
{ // 7. too large a tilt
  const m = play(drawing(0), { down: [176, 124] });
  check("26 degrees of tilt: the arm runs into the carriage", errors(m).some(t => /carriage/.test(t)), errors(m)[0]);
}
{ // 8. the arm was pushed on level at servo angle 90, but the board starts the servo at 150
  const m = play(drawing(0), { both: 90, down: [105, 75] });
  check("arm fitted level at 90: caught at switch-on", errors(m).some(t => /switched on/.test(t)), errors(m)[0]);
}
{ // 9. pen 2 asked to draw at the far left, where only pen 1 reaches
  const m = play(drawing(-45), {});
  check("drawing too far left for pen 2 is caught", errors(m).some(t => /too far left/.test(t)), errors(m)[0]);
}
{ // 10. the pens the other way round on the servo
  const polys = drawing(0), m = play(polys, { down: [130, 170] });
  const b = plotsim.miss(toMm(polys).filter((p, i) => polys[i].pen), m.ink[1]);
  check("servo turning the other way: same drawing", m.problems.length === 0 && b < 0.1);
}
{ // 11. every tilt the app may be set to between 12 and 17 degrees
  let bad = [];
  for (let t = 17; t <= 22; t++) { const m = play(drawing(0), { down: [150 + t, 150 - t] }); if (errors(m).length) bad.push(t + "°: " + errors(m)[0]); }
  check("17 to 22 degrees of tilt all work", bad.length === 0, bad.join(" | "));
}
console.log(failed ? `\n${failed} check(s) failed` : "\nall checks passed");
process.exit(failed ? 1 : 0);
