// sim.js - a Doodlebed on the screen: takes the very commands the app would send and works out
// what the machine does with them, before anything is printed or plotted.
//
// What it is built from
//   * the firmware's rules: the units of an `l` move, the servo going to 150 when the board
//     starts, angles held between 0 and 180, the time a move and a pen swing take
//   * the travel of the machine (set in the app)
//   * for the two-pen carriage, twin-data.js: measured on the CAD model, how high each pen
//     holder rests on the servo arm at every tilt, and what the arm runs into
//
// What it reports: the ink each pen leaves on the paper, how long the job takes, and everything
// that would go wrong (a pen dragging, the arm pushing a pen into its spring cap, the arm
// hitting the carriage, the carriage leaving its travel).
//
// What it cannot know: play in the printed parts, a servo that does not turn exactly as
// told, a pen that sits askew in its holder. Those need the real machine.
//
// Plain JavaScript, no dependencies; loads in a page and in Node.

(function (root) {
  "use strict";

  const MM = 20 * 0.75 * Math.PI / 512;              // one plotter unit in mm
  // the Uno firmware, as in firmware/doodlebed_uno_cncshield
  const FW = { boot: 150, speed: 60, upMsPerDeg: 3.0, upSettle: 60, downMsPerDeg: 2.7, downSettle: 60, firstMove: 500 };
  const DRAG = 1.0;        // mm: a lifted pen closer to the paper than this may touch it on the way
  const SLACK = 0.7;       // mm: the arm should drop at least this far below a pen that is down

  // the two-pen carriage at one tilt of the arm, from the measured table
  function restAt(data, tilt) {
    const rows = data.rows, lo = rows[0].deg, hi = rows[rows.length - 1].deg;
    const t = Math.max(lo, Math.min(hi, tilt));
    let i = 0;
    while (i < rows.length - 2 && rows[i + 1].deg <= t) i++;
    const a = rows[i], b = rows[i + 1], f = (t - a.deg) / (b.deg - a.deg);
    const hits = f < 0.01 ? a.hits : f > 0.99 ? b.hits : [...new Set(a.hits.concat(b.hits))];
    return { rest: [a.left + (b.left - a.left) * f, a.right + (b.right - a.right) * f], hits, beyond: tilt < lo || tilt > hi };
  }

  // cfg: { twin: { both, down: [a1, a2], real: [x, y] mm, data } or null,
  //        single: { up, down },
  //        travel: { x0, x1, y0, y1 } mm of pen 1 from the start point }
  function create(cfg) {
    const tw = cfg.twin;
    const sign = tw ? (tw.down[0] >= tw.both ? 1 : -1) : 1;      // which way the servo tilts the arm
    const S = { x: 0, y: 0, angle: null, speed: FW.speed, t: 0, height: [0, 0], down: [false, false], rest: [0, 0], tilt: 0 };
    const events = [], ink = [[], []], problems = [], seen = new Set();
    const sum = { draw: [0, 0], travel: 0, lifts: 0, changes: 0, parked: 0, gap: Infinity, reach: [0, 0, 0, 0] };
    let last = 0, open = [null, null];

    function problem(level, key, text, at) {
      if (seen.has(key)) return;
      seen.add(key);
      problems.push({ level, text, at });
    }
    const tiltOf = a => tw ? (a - tw.both) * sign : 0;

    // where the pens are at a servo angle
    function pose(a) {
      if (!tw) {
        const down = a <= (cfg.single.up + cfg.single.down) / 2;
        return { tilt: 0, rest: [down ? -1 : 2, 9], height: [down ? 0 : 2, 9], down: [down, false], hits: [], beyond: false };
      }
      const tilt = tiltOf(a), r = restAt(tw.data, tilt);
      return { tilt, rest: r.rest, height: r.rest.map(h => Math.max(0, h)), down: r.rest.map(h => h <= 0), hits: r.hits, beyond: r.beyond };
    }

    function checkPose(a, at, when) {
      const p = pose(a);
      if (!tw) return p;
      const room = tw.data.cap_room, deg = Math.abs(p.tilt).toFixed(0);
      if (p.beyond) problem("error", "beyond", `${when}Servo angle ${a} tilts the arm ${deg}°, far more than the carriage allows.`, at);
      if (p.hits.length) problem("error", "hit" + p.hits.join(), `${when}Servo angle ${a} tilts the arm ${deg}°: it runs into the ${p.hits.join(" and the ")}.`, at);
      p.rest.forEach((h, k) => {
        if (h > room) problem("error", "cap" + k, `${when}Servo angle ${a} pushes pen ${k + 1} up ${h.toFixed(1)} mm, but its spring cap stops it at ${room.toFixed(1)} mm. The servo would stall against it.`, at);
        else if (h > room - 0.3) problem("warn", "capnear" + k, `${when}Servo angle ${a} lifts pen ${k + 1} to ${h.toFixed(1)} mm, just under the ${room.toFixed(1)} mm its spring cap allows.`, at);
      });
      return p;
    }

    function setAngle(a, at, when) {
      a = Math.max(0, Math.min(180, Math.round(a)));
      const from = S.angle, t0 = S.t, was = S.down.slice();
      let dur;
      if (from === null) dur = FW.firstMove / 1000;
      else {
        const deg = Math.abs(a - from);
        dur = (a > from ? deg * FW.upMsPerDeg + FW.upSettle : Math.ceil(deg * FW.downMsPerDeg / 20) * 20 + FW.downSettle) / 1000;
        if (tw) for (let s = Math.min(from, a) + 2.5; s < Math.max(from, a); s += 2.5) checkPose(s, at, when);   // on the way there
      }
      const p = checkPose(a, at, when);
      Object.assign(S, { angle: a, tilt: p.tilt, rest: p.rest, height: p.height, down: p.down, t: t0 + dur });
      const nowDown = p.down[0] ? 1 : p.down[1] ? 2 : 0;
      if (nowDown && !was[nowDown - 1]) { sum.lifts++; if (last && last !== nowDown) sum.changes++; last = nowDown; }
      if (tw) p.down.forEach((d, k) => {
        if (!d) return;
        sum.gap = Math.min(sum.gap, -p.rest[k]);
        sum.parked = Math.max(sum.parked, p.height[1 - k]);
        if (-p.rest[k] < SLACK) problem("warn", "slack" + k, `Servo angle ${a} only just lets pen ${k + 1} down: the arm stays ${(-p.rest[k]).toFixed(1)} mm under its ledge. A bump in the paper could lift the pen off.`, at);
      });
      open = [null, null];
      events.push({ at, kind: "pen", t0, dur, x: S.x * MM, y: S.y * MM, a0: from === null ? a : from, a1: a });
    }

    function move(dx, dy, at) {
      const x0 = S.x * MM, y0 = S.y * MM, t0 = S.t;
      S.x += dx; S.y += dy;
      const x1 = S.x * MM, y1 = S.y * MM, len = Math.hypot(x1 - x0, y1 - y0);
      S.t += len / S.speed;
      const T = cfg.travel, R = sum.reach;
      R[0] = Math.min(R[0], x1); R[1] = Math.max(R[1], x1); R[2] = Math.min(R[2], y1); R[3] = Math.max(R[3], y1);
      if (T && (x1 < T.x0 - 0.2 || x1 > T.x1 + 0.2 || y1 < T.y0 - 0.2 || y1 > T.y1 + 0.2))
        problem("error", "travel", `The carriage is sent ${x1 < T.x0 - 0.2 ? "too far left" : x1 > T.x1 + 0.2 ? "too far right" : y1 < T.y0 - 0.2 ? "above the start row" : "past the end of the bed"}: outside the travel of the machine. There are no end stops, so the motors would skip and the drawing would shift.`, at);
      let drew = false;
      for (let k = 0; k < 2; k++) {
        const off = k && tw ? tw.real : [0, 0];
        if (S.down[k]) {
          if (!open[k]) ink[k].push(open[k] = [[x0 + off[0], y0 + off[1]]]);
          open[k].push([x1 + off[0], y1 + off[1]]);
          sum.draw[k] += len; drew = true;
        } else {
          open[k] = null;
          if (tw && len > 0 && S.height[k] < DRAG) problem("warn", "drag" + k, `Pen ${k + 1} is carried along only ${S.height[k].toFixed(1)} mm above the paper at servo angle ${S.angle}. It may leave a line where none should be.`, at);
        }
      }
      if (S.down[0] && S.down[1]) problem("error", "both", "Both pens are on the paper at the same time.", at);
      if (!drew) sum.travel += len;
      events.push({ at, kind: "move", t0, dur: S.t - t0, x0, y0, x1, y1, down: S.down.slice() });
    }

    function feed(line, at) {
      const c = line[0];
      if (c === "l") {
        const m = /^l(-?\d+),(-?\d+)$/.exec(line);
        if (!m) return problem("error", "bad" + line, `The plotter would not understand "${line}".`, at);
        if (S.angle === null) setAngle(FW.boot, -1, "");
        move(Number(m[1]), Number(m[2]), at);
      } else if (c === "Z") setAngle(Number(line.slice(1)), at, "");
      else if (c === "F") { const v = Number(line.slice(1)); S.speed = Math.max(5, Math.min(120, v)); }
      else if (c !== "A") problem("error", "bad" + line, `The plotter would not understand "${line}".`, at);
    }

    return {
      state: S, events, ink, problems, sum,
      // switching on: the firmware sends the servo to its start angle before the app says anything
      boot() { setAngle(FW.boot, -1, "When the plotter is switched on: "); },
      feed,
      pose,
    };
  }

  // Run a whole job. Returns the machine with its ink, events and problems.
  function run(cmds, cfg) {
    const m = create(cfg);
    m.boot();
    cmds.forEach((c, i) => m.feed(c, i));
    m.time = m.state.t;
    if (Math.abs(m.state.x) > 1 || Math.abs(m.state.y) > 1)
      m.problems.push({ level: "warn", text: `The job ends ${(m.state.x * MM).toFixed(1)}, ${(m.state.y * MM).toFixed(1)} mm away from where it started.`, at: cmds.length - 1 });
    if (m.sum.draw[0] + m.sum.draw[1] === 0 && cmds.some(c => c[0] === "Z") && cmds.some(c => c[0] === "l"))
      m.problems.push({ level: "error", text: "No pen ever reaches the paper: nothing would be drawn. The pen-down angles do not tilt the arm far enough.", at: 0 });
    if (m.state.down[0] || m.state.down[1])
      m.problems.push({ level: "warn", text: "The job ends with a pen still on the paper.", at: cmds.length - 1 });
    return m;
  }

  // How far the ink is from where it was meant to be: the largest distance, in mm, from any corner
  // of the wanted strokes (mm) to the nearest ink of that pen. For checking the app against itself.
  function miss(want, got) {
    let worst = 0;
    for (const p of want) for (const [x, y] of p) {
      let best = Infinity;
      for (const g of got) for (let i = 1; i < g.length; i++) {
        const ax = g[i - 1][0], ay = g[i - 1][1], bx = g[i][0] - ax, by = g[i][1] - ay, l2 = bx * bx + by * by;
        const t = l2 ? Math.max(0, Math.min(1, ((x - ax) * bx + (y - ay) * by) / l2)) : 0;
        best = Math.min(best, Math.hypot(x - ax - t * bx, y - ay - t * by));
      }
      worst = Math.max(worst, best);
    }
    return worst;
  }

  const api = { MM, FW, create, run, restAt, miss };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.plotsim = api;
})(typeof globalThis !== "undefined" ? globalThis : this);
