// simview.js - shows a job running on the simulated machine of sim.js: the paper from above with
// the ink appearing, and (two-pen carriage) the servo arm and the pens seen from the front, to scale.
// Opens over the page; nothing is sent to the plotter.

(function (root) {
  "use strict";
  const CSS = `
  .simback { position: fixed; inset: 0; background: #0008; z-index: 50; display: grid; place-items: center; padding: 16px; }
  .simbox { background: var(--panel); color: var(--ink); border: 1px solid var(--line); border-radius: var(--radius); box-shadow: 0 20px 60px #0006;
            width: min(1180px, 100%); height: min(780px, 100%); display: grid; grid-template-columns: minmax(0, 1fr) 340px; grid-template-rows: auto minmax(0, 1fr) auto; overflow: hidden; }
  @media (max-width: 900px) { .simbox { grid-template-columns: 1fr; overflow: auto; height: 100%; } .simtop { min-height: 300px; } }
  .simhead { grid-column: 1 / -1; display: flex; align-items: center; gap: 10px; padding: 12px 16px; border-bottom: 1px solid var(--line); }
  .simhead b { font-size: 16px; } .simhead span { color: var(--muted); font-size: 12.5px; flex: 1; }
  .simtop { position: relative; background: var(--bg); min-width: 0; min-height: 0; }
  .simtop canvas, .simfront canvas { position: absolute; inset: 0; width: 100%; height: 100%; }
  .simside { border-left: 1px solid var(--line); display: flex; flex-direction: column; min-height: 0; overflow: auto; }
  .simfront { position: relative; height: 250px; flex: none; background: var(--bg); border-bottom: 1px solid var(--line); }
  .simside h3 { font-size: 11px; text-transform: uppercase; letter-spacing: .09em; color: var(--muted); margin: 12px 14px 6px; }
  .simnow { padding: 0 14px; font-variant-numeric: tabular-nums; font-size: 12.5px; line-height: 1.6; }
  .simlist { margin: 0; padding: 0 14px 12px; list-style: none; font-size: 12.5px; }
  .simlist li { padding: 6px 0 6px 20px; position: relative; border-top: 1px solid var(--line); }
  .simlist li:first-child { border-top: 0; }
  .simlist li::before { content: ""; position: absolute; left: 2px; top: 11px; width: 9px; height: 9px; border-radius: 50%; background: var(--ok); }
  .simlist li.error::before { background: var(--bad); } .simlist li.warn::before { background: var(--warn); } .simlist li.note::before { background: var(--muted); }
  .simfoot { grid-column: 1 / -1; display: flex; flex-wrap: wrap; align-items: center; gap: 8px; padding: 10px 16px; border-top: 1px solid var(--line); }
  .simfoot .simbar { flex: 1; min-width: 120px; height: 8px; border-radius: 99px; background: var(--bg); overflow: hidden; }
  .simfoot .simbar div { height: 100%; width: 0; background: var(--accent); }
  .simfoot label { font-size: 12px; color: var(--muted); display: inline-flex; align-items: center; gap: 6px; }
  .simfoot select, .simfoot input { width: auto; }`;

  let styled = false, current = null;
  function el(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text) e.textContent = text; return e; }
  const fmt = s => { s = Math.round(s); const m = Math.floor(s / 60); return m ? `${m} min ${s % 60} s` : `${s} s`; };

  // opts: { cmds, config(real) -> the machine for sim.js, twin: true/false, colors: [c1, c2],
  //         area: { x0, x1, y0, y1 } mm (where drawings go), real: [x, y] mm }
  function open(opts) {
    if (current) current.close();
    if (!styled) { const s = el("style"); s.textContent = CSS; document.head.appendChild(s); styled = true; }
    const back = el("div", "simback"), box = el("div", "simbox");
    const head = el("div", "simhead"), top = el("div", "simtop"), side = el("div", "simside"), foot = el("div", "simfoot");
    head.append(el("b", "", "Simulator"), el("span", "", "The same commands the plotter would get, played on a model of the machine. Nothing is sent to the plotter."));
    const closeBtn = el("button", "btn", "Close"); head.append(closeBtn);
    const cvTop = el("canvas"), cvInk = document.createElement("canvas"); top.append(cvTop);
    const front = el("div", "simfront"), cvFront = el("canvas"); front.append(cvFront);
    const now = el("div", "simnow"), list = el("ul", "simlist");
    if (opts.twin) side.append(front);
    const h1 = el("h3", "", "Right now"), h2 = el("h3", "", "What the simulation found");
    side.append(h1, now, h2, list);
    const playBtn = el("button", "btn primary", "Pause"), againBtn = el("button", "btn", "Start again"), endBtn = el("button", "btn", "Jump to the end");
    const speedSel = el("select");
    for (const [v, t] of [[1, "Real speed"], [5, "5 × faster"], [20, "20 × faster"], [100, "100 × faster"]]) { const o = el("option", "", t); o.value = v; speedSel.append(o); }
    speedSel.value = "5";
    const bar = el("div", "simbar"), fill = el("div"); bar.append(fill);
    foot.append(playBtn, againBtn, endBtn, speedSel, bar);
    let realIn = null;
    if (opts.twin) {
      const lab = el("label", "", "Real distance between the pen tips (mm)");
      realIn = el("input"); realIn.type = "number"; realIn.step = "0.1"; realIn.value = opts.real[0]; realIn.style.width = "5.5em";
      realIn.title = "Change this to see what happens when the pens are not exactly as far apart as the app was told";
      lab.append(realIn); foot.append(lab);
    }
    box.append(head, top, side, foot); back.append(box); document.body.append(back);

    let M, cfg, T = 0, done = 0, playing = true, raf = 0, lastTs = 0, S = { s: 1, ox: 0, oy: 0, d: 1 };
    const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();

    function start() {
      const real = realIn ? [Number(realIn.value) || opts.real[0], opts.real[1]] : opts.real;
      cfg = opts.config(real);
      M = plotsim.run(opts.cmds, cfg);
      T = 0; done = 0; playing = true; playBtn.textContent = "Pause";
      size();
      findings();
    }
    function size() {
      const d = window.devicePixelRatio || 1;
      for (const c of [cvTop, cvFront]) { const r = c.parentNode.getBoundingClientRect(); c.width = Math.max(10, Math.round(r.width * d)); c.height = Math.max(10, Math.round(r.height * d)); }
      cvInk.width = cvTop.width; cvInk.height = cvTop.height;
      const tr = cfg.travel, tw = cfg.twin, car = tw ? tw.data.carriage : [-17, 29];
      const x0 = Math.min(tr.x0 + car[0], opts.area.x0) - 4, x1 = Math.max(tr.x1 + car[1], opts.area.x1) + 4, y0 = tr.y0 - 18, y1 = tr.y1 + 14;
      S.d = d; S.s = Math.min(cvTop.width / (x1 - x0), cvTop.height / (y1 - y0));
      S.ox = (cvTop.width - (x1 - x0) * S.s) / 2 - x0 * S.s; S.oy = (cvTop.height - (y1 - y0) * S.s) / 2 - y0 * S.s;
      const redo = done; done = 0;
      cvInk.getContext("2d").clearRect(0, 0, cvInk.width, cvInk.height);
      inkUpTo(redo);
    }
    const X = x => S.ox + x * S.s, Y = y => S.oy + y * S.s;
    const penXY = (x, y, k) => k && cfg.twin ? [x + cfg.twin.real[0], y + cfg.twin.real[1]] : [x, y];

    function stroke(c, e, f) {                         // the ink of one move, or of its first part f
      for (let k = 0; k < 2; k++) {
        if (!e.down[k]) continue;
        const a = penXY(e.x0, e.y0, k), b = penXY(e.x0 + (e.x1 - e.x0) * f, e.y0 + (e.y1 - e.y0) * f, k);
        c.strokeStyle = opts.colors[k]; c.lineWidth = Math.max(1.2 * S.d, 0.45 * S.s); c.lineCap = c.lineJoin = "round";
        c.beginPath(); c.moveTo(X(a[0]), Y(a[1])); c.lineTo(X(b[0]), Y(b[1])); c.stroke();
      }
    }
    function inkUpTo(n) {
      const c = cvInk.getContext("2d");
      for (; done < n; done++) { const e = M.events[done]; if (e.kind === "move") stroke(c, e, 1); }
    }

    function draw() {
      const ev = M.events;
      let i = done;
      while (i < ev.length && ev[i].t0 + ev[i].dur <= T) i++;
      inkUpTo(i);
      const e = ev[Math.min(i, ev.length - 1)], f = i >= ev.length ? 1 : e.dur ? Math.max(0, Math.min(1, (T - e.t0) / e.dur)) : 1;
      let x, y, angle;
      if (e.kind === "move") { x = e.x0 + (e.x1 - e.x0) * f; y = e.y0 + (e.y1 - e.y0) * f; }
      else { x = e.x; y = e.y; }
      // the servo angle now: that of the last pen move, or part way through this one
      if (e.kind === "pen") angle = e.a0 + (e.a1 - e.a0) * f;
      else { let j = Math.min(i, ev.length - 1); while (j > 0 && ev[j].kind !== "pen") j--; angle = ev[j].a1; }
      const P = M.pose(angle);

      const c = cvTop.getContext("2d"), d = S.d, tr = cfg.travel, A = opts.area;
      c.clearRect(0, 0, cvTop.width, cvTop.height);
      c.fillStyle = css("--paper"); c.strokeStyle = "#0003"; c.lineWidth = d;
      c.beginPath(); c.rect(X(A.x0), Y(A.y0), (A.x1 - A.x0) * S.s, (A.y1 - A.y0) * S.s); c.fill(); c.stroke();
      c.drawImage(cvInk, 0, 0);
      if (i < ev.length && e.kind === "move") stroke(c, e, f);
      c.strokeStyle = "#2f5bea99"; c.setLineDash([6 * d, 5 * d]);                       // how far pen 1 can go
      c.strokeRect(X(tr.x0), Y(tr.y0), (tr.x1 - tr.x0) * S.s, (tr.y1 - tr.y0) * S.s); c.setLineDash([]);
      c.fillStyle = "#2f5bea"; c.font = `${10.5 * d}px ui-sans-serif, system-ui`;
      c.fillText(cfg.twin ? "travel of pen 1" : "travel of the pen", X(tr.x0) + 4 * d, Y(tr.y1) + 12 * d);
      c.strokeStyle = "#e5484d"; c.lineWidth = 2 * d; c.beginPath();                    // start
      c.moveTo(X(0) - 7 * d, Y(0)); c.lineTo(X(0) + 7 * d, Y(0)); c.moveTo(X(0), Y(0) - 7 * d); c.lineTo(X(0), Y(0) + 7 * d); c.stroke();
      c.fillStyle = "#8a8f9a55"; c.fillRect(0, Y(y - 16), cvTop.width, 9 * S.s);         // the beam, behind the pens
      const car = cfg.twin ? cfg.twin.data.carriage : [-17, 29];
      c.fillStyle = "#8a8f9a66"; c.strokeStyle = "#5b616c"; c.lineWidth = d;
      c.beginPath(); c.roundRect(X(x + car[0]), Y(y - 16), (car[1] - car[0]) * S.s, 24 * S.s, 3 * d); c.fill(); c.stroke();
      for (let k = 0; k < (cfg.twin ? 2 : 1); k++) {
        const p = penXY(x, y, k);
        c.beginPath(); c.arc(X(p[0]), Y(p[1]), 4.2 * S.s, 0, 7);
        c.fillStyle = P.down[k] ? opts.colors[k] : "#ffffff"; c.strokeStyle = opts.colors[k]; c.lineWidth = 2 * d; c.fill(); c.stroke();
        c.fillStyle = P.down[k] ? "#fff" : opts.colors[k]; c.font = `700 ${Math.max(9 * d, 4.4 * S.s)}px ui-sans-serif, system-ui`; c.textAlign = "center"; c.textBaseline = "middle";
        c.fillText(String(k + 1), X(p[0]), Y(p[1])); c.textAlign = "left"; c.textBaseline = "alphabetic";
      }
      if (cfg.twin) drawFront(P, angle);

      const say = k => P.down[k] ? "on the paper" : P.height[k].toFixed(1) + " mm up";
      const n = Math.min(i, ev.length - 1), at = ev[n].at;
      now.innerHTML = "";
      const lines = [`Time ${fmt(Math.min(T, M.time))} of ${fmt(M.time)}`, at < 0 ? "Switching on" : `Command ${at + 1} of ${opts.cmds.length}: ${opts.cmds[at]}`,
        `Carriage at X ${x.toFixed(1)}, Y ${y.toFixed(1)} mm`,
        cfg.twin ? `Servo ${angle.toFixed(0)}°, arm ${Math.abs(P.tilt) < 0.5 ? "level" : "tilted " + Math.abs(P.tilt).toFixed(0) + "°"}` : `Servo ${angle.toFixed(0)}°`,
        cfg.twin ? `Pen 1 ${say(0)}, pen 2 ${say(1)}` : `Pen ${P.down[0] ? "on the paper" : "up"}`];
      for (const t of lines) now.append(el("div", "", t));
      fill.style.width = (M.time ? 100 * Math.min(1, T / M.time) : 100).toFixed(1) + "%";
    }

    // the carriage from the front, in mm as in the CAD model: x along the beam, y up
    function drawFront(P, angle) {
      const D = cfg.twin.data, c = cvFront.getContext("2d"), d = S.d, w = cvFront.width, h = cvFront.height;
      const x0 = D.carriage[0] - 5, x1 = D.carriage[1] + 5, y0 = D.paper - 5, y1 = D.carriage_y[1] + 14;
      const s = Math.min(w / (x1 - x0), h / (y1 - y0)), ox = (w - (x1 - x0) * s) / 2 - x0 * s, oy = (h + (y1 - y0) * s) / 2 + y0 * s;
      const FX = x => ox + x * s, FY = y => oy - y * s;
      const rect = (ax, ay, bx, by) => c.rect(FX(ax), FY(by), (bx - ax) * s, (by - ay) * s);
      c.clearRect(0, 0, w, h);
      c.fillStyle = css("--paper"); c.fillRect(0, FY(D.paper), w, 3 * d);                 // the paper
      c.fillStyle = "#8a8f9a40"; c.strokeStyle = "#5b616c"; c.lineWidth = d;
      c.beginPath(); rect(D.carriage[0], D.carriage_y[0], D.carriage[1], D.carriage_y[1]); c.fill(); c.stroke();
      const ax = D.shaft[0], ay = D.shaft[1], half = D.arm_length / 2, apart = D.pens_apart;
      for (let k = 0; k < 2; k++) {                                                      // pens with their holders
        const px = k * apart, lift = P.height[k], tip = D.paper + lift;
        c.fillStyle = "#e9a04b"; c.strokeStyle = "#8a5a1c";                              // holder
        c.beginPath(); rect(px - 8.5, D.carriage_y[0] + lift - 0.1, px + 8.5, D.carriage_y[1] + lift); c.fill(); c.stroke();
        c.fillStyle = opts.colors[k]; c.strokeStyle = opts.colors[k];
        c.beginPath(); c.moveTo(FX(px), FY(tip)); c.lineTo(FX(px - 4), FY(tip + 8)); c.lineTo(FX(px - 4), FY(y1 + 5)); c.lineTo(FX(px + 4), FY(y1 + 5)); c.lineTo(FX(px + 4), FY(tip + 8)); c.closePath(); c.fill();
        c.strokeStyle = "#ffffffaa"; c.lineWidth = d; c.stroke();
        c.fillStyle = css("--ink"); c.font = `600 ${11 * d}px ui-sans-serif, system-ui`; c.textAlign = "center";
        c.fillText(P.down[k] ? "down" : lift.toFixed(1) + " mm", FX(px), FY(D.paper) + 15 * d);
        if (P.rest[k] > D.cap_room) { c.fillStyle = css("--bad"); c.fillText("jammed", FX(px), FY(y1) + 4 * d); }
      }
      c.textAlign = "left";
      c.fillStyle = "#3b6fd6"; c.strokeStyle = "#274c96";                                // servo
      c.beginPath(); rect(11, -23.2, 2 * ax - 11, 9.2); c.fill(); c.stroke();
      const t = P.tilt * Math.PI / 180, cx = Math.cos(t) * half, sy = Math.sin(t) * half;   // tilt > 0 lowers the left end
      c.strokeStyle = P.hits.length ? css("--bad") : "#f2f2f2"; c.lineWidth = 3.7 * s; c.lineCap = "round";
      c.beginPath(); c.moveTo(FX(ax - cx), FY(ay - sy)); c.lineTo(FX(ax + cx), FY(ay + sy)); c.stroke();
      c.strokeStyle = "#444"; c.lineWidth = d; c.fillStyle = "#f2f2f2";
      c.beginPath(); c.arc(FX(ax), FY(ay), 3.4 * s, 0, 7); c.fill(); c.stroke();
      c.fillStyle = css("--muted"); c.font = `${10.5 * d}px ui-sans-serif, system-ui`;
      c.fillText("seen from the front, to scale", 6 * d, 14 * d);
    }

    function findings() {
      list.innerHTML = "";
      const add = (cls, t) => list.append(el("li", cls, t));
      for (const p of M.problems) add(p.level, p.text);
      if (!M.problems.length) add("", "Nothing went wrong: every move stays inside the travel and the pens do what they should.");
      const s = M.sum, mmLen = v => v >= 1000 ? (v / 1000).toFixed(2) + " m" : v.toFixed(0) + " mm";
      if (cfg.twin) {
        add("note", `Pen 1 draws ${mmLen(s.draw[0])} of line, pen 2 ${mmLen(s.draw[1])}. The pen is changed ${s.changes} time${s.changes === 1 ? "" : "s"}.`);
        if (isFinite(s.gap)) add("note", `While a pen draws, the arm is ${s.gap.toFixed(1)} mm clear under its ledge and the other pen is parked ${s.parked.toFixed(1)} mm up (the spring cap allows ${cfg.twin.data.cap_room.toFixed(1)} mm).`);
      } else add("note", `The pen draws ${mmLen(s.draw[0])} of line.`);
      add("note", `About ${fmt(M.time)} on the machine, with ${mmLen(s.travel)} of pen-up travel.`);
      add("note", "Not in the model: play in the printed parts, a servo that does not turn exactly as told, pens that sit askew. Check those on the real machine.");
    }

    function frame(ts) {
      raf = requestAnimationFrame(frame);
      const dt = lastTs ? Math.min(0.1, (ts - lastTs) / 1000) : 0; lastTs = ts;
      if (playing) { T += dt * Number(speedSel.value); if (T >= M.time) { T = M.time; playing = false; playBtn.textContent = "Play"; } }
      draw();
    }
    function close() { cancelAnimationFrame(raf); ro.disconnect(); back.remove(); document.removeEventListener("keydown", key); current = null; }
    function key(e) { if (e.key === "Escape") close(); }
    playBtn.onclick = () => { if (T >= M.time) T = 0, done = 0, cvInk.getContext("2d").clearRect(0, 0, cvInk.width, cvInk.height); playing = !playing; playBtn.textContent = playing ? "Pause" : "Play"; };
    againBtn.onclick = () => start();
    endBtn.onclick = () => { T = M.time; playing = false; playBtn.textContent = "Play"; };
    if (realIn) realIn.onchange = () => start();
    closeBtn.onclick = close;
    back.addEventListener("pointerdown", e => { if (e.target === back) close(); });
    document.addEventListener("keydown", key);
    const ro = new ResizeObserver(() => { if (M) size(); });
    start();
    ro.observe(top);
    raf = requestAnimationFrame(frame);
    current = { close, machine: () => M, jump: () => endBtn.onclick() };
    return current;
  }

  root.simview = { open };
})(typeof globalThis !== "undefined" ? globalThis : this);
