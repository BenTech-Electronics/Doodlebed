// img2pl.js - turn a raster image into pen strokes for Doodlebed.
//
// A pen plotter draws lines, not pixels, so a picture has to be re-drawn:
//   squiggle  one wavy line per row; darker = taller and tighter waves (photos)
//   hatch     straight strokes, more directions where the picture is darker (photos)
//   outline   contour lines at one or more brightness levels (logos, line art)
//   fill      outline plus dense hatching of everything dark (solid shapes)
//   line      one stroke along the middle of every drawn line (line drawings, as they are)
//   sketch    the lines as in `line`, plus hatching where the drawing is shaded (pencil drawings)
//   logo      colour-aware: the borders between flat colour areas, plus the middle of thin
//             strokes such as small lettering (logos, clip-art, flat illustrations)
//
// Used by index.html (image input) and wifi.html (the page the plotter serves).
// Plain JavaScript, no dependencies; also loads in Node for testing.

(function (root) {
  "use strict";

  // ---------------------------------------------------------------- image in
  // Draw anything canvas can draw (img, canvas, ImageBitmap) and return its
  // darkness map: Float32Array, 0 = white paper, 1 = full black.
  function fromImage(src, opts) {
    opts = opts || {};
    const maxDim = opts.maxDim || 480;
    const sw = src.naturalWidth || src.width, sh = src.naturalHeight || src.height;
    const k = Math.min(opts.upscale ? 4 : 1, maxDim / Math.max(sw, sh));     // upscale: enlarge a small picture, smoothly
    const w = Math.max(2, Math.round(sw * k)), h = Math.max(2, Math.round(sh * k));
    const cv = document.createElement("canvas");
    cv.width = w; cv.height = h;
    const cx = cv.getContext("2d", { willReadFrequently: true });
    cx.imageSmoothingQuality = "high";
    cx.fillStyle = "white";                       // transparent pixels become paper
    cx.fillRect(0, 0, w, h);
    cx.drawImage(src, 0, 0, w, h);
    const px = cx.getImageData(0, 0, w, h).data;
    const dark = new Float32Array(w * h), rgb = new Uint8Array(w * h * 3);
    for (let i = 0; i < w * h; i++) {
      dark[i] = 1 - (0.299 * px[i * 4] + 0.587 * px[i * 4 + 1] + 0.114 * px[i * 4 + 2]) / 255;
      rgb[i * 3] = px[i * 4]; rgb[i * 3 + 1] = px[i * 4 + 1]; rgb[i * 3 + 2] = px[i * 4 + 2];
    }
    return normalise({ dark, rgb, w, h }, opts);
  }

  // Stretch contrast so the picture uses the whole white..black range.
  function normalise(im, opts) {
    opts = opts || {};
    const d = im.dark, n = d.length;
    if (opts.invert) for (let i = 0; i < n; i++) d[i] = 1 - d[i];
    if (opts.stretch !== false) {
      const hist = new Uint32Array(256);
      for (let i = 0; i < n; i++) hist[Math.min(255, Math.max(0, (d[i] * 255) | 0))]++;
      let lo = 0, hi = 255, acc = 0;
      for (acc = 0; lo < 255 && (acc += hist[lo]) < n * 0.01; lo++);
      for (acc = 0; hi > 0 && (acc += hist[hi]) < n * 0.01; hi--);
      if (hi - lo > 12) {
        const a = lo / 255, s = 255 / (hi - lo);
        for (let i = 0; i < n; i++) d[i] = Math.min(1, Math.max(0, (d[i] - a) * s));
      }
    }
    return im;
  }

  // ------------------------------------------------------------------ sampler
  // Place the image inside an outW x outH area (plotter units), centred and
  // scaled to fit, and return a function giving darkness at any point there.
  function sampler(im, outW, outH) {
    const s = Math.min(outW / im.w, outH / im.h);
    const fw = im.w * s, fh = im.h * s;
    const x0 = (outW - fw) / 2, y0 = (outH - fh) / 2;
    const d = im.dark, w = im.w, h = im.h;
    function at(x, y) {
      const u = (x - x0) / s - 0.5, v = (y - y0) / s - 0.5;
      if (u < -0.5 || v < -0.5 || u > w - 0.5 || v > h - 0.5) return 0;
      const iu = Math.min(w - 1, Math.max(0, Math.floor(u))), iv = Math.min(h - 1, Math.max(0, Math.floor(v)));
      const ju = Math.min(w - 1, iu + 1), jv = Math.min(h - 1, iv + 1);
      const fu = Math.min(1, Math.max(0, u - iu)), fv = Math.min(1, Math.max(0, v - iv));
      const a = d[iv * w + iu], b = d[iv * w + ju], c = d[jv * w + iu], e = d[jv * w + ju];
      return (a * (1 - fu) + b * fu) * (1 - fv) + (c * (1 - fu) + e * fu) * fv;
    }
    return { at, x0, y0, x1: x0 + fw, y1: y0 + fh };
  }

  // ----------------------------------------------------------------- squiggle
  function squiggle(S, spacing) {
    const polys = [];
    const amp = spacing * 0.48;
    const kMin = 2 * Math.PI / (spacing * 5), kMax = 2 * Math.PI / Math.max(6, spacing * 0.45);
    const dx = 1.5;
    let row = 0;
    for (let y = S.y0 + spacing / 2; y < S.y1; y += spacing, row++) {
      let cur = null, phase = 0, lastEmit = -1e9;
      const pts = [];
      for (let x = S.x0; x <= S.x1; x += dx) {
        const d = S.at(x, y);
        const k = kMin + (kMax - kMin) * d * d;
        phase += k * dx;
        if (d < 0.04) {                           // paper white: lift the pen
          if (cur && cur.length > 1) pts.push(cur);
          cur = null;
          continue;
        }
        if (!cur) { cur = []; lastEmit = -1e9; }
        // keep about 8 points per wave, so gentle waves stay light
        if (x - lastEmit >= Math.max(dx, (Math.PI / 4) / k)) {
          cur.push([x, y + Math.sin(phase) * amp * d]);
          lastEmit = x;
        }
      }
      if (cur && cur.length > 1) pts.push(cur);
      if (row % 2) { pts.reverse(); pts.forEach(p => p.reverse()); }   // serpentine
      for (const p of pts) polys.push(p);
    }
    return polys;
  }

  // -------------------------------------------------------------------- hatch
  // Parallel strokes at `angle`, drawn wherever darkness exceeds `thr`.
  function hatchMask(S, spacing, angleDeg, inside) {
    const a = angleDeg * Math.PI / 180;
    const ux = Math.cos(a), uy = Math.sin(a), nx = -uy, ny = ux;
    const cx = (S.x0 + S.x1) / 2, cy = (S.y0 + S.y1) / 2;
    const R = Math.hypot(S.x1 - S.x0, S.y1 - S.y0) / 2 + spacing;
    const dt = 1.5, minLen = Math.max(3, spacing * 0.3);
    const polys = [];
    let row = 0;
    for (let o = -R + (R % spacing); o <= R; o += spacing) {
      const runs = [];
      let start = null, end = null;
      for (let t = -R; t <= R; t += dt) {
        const x = cx + nx * o + ux * t, y = cy + ny * o + uy * t;
        const on = x >= S.x0 && x <= S.x1 && y >= S.y0 && y <= S.y1 && inside(x, y);
        if (on) { if (!start) start = [x, y]; end = [x, y]; }
        else if (start) {
          if (Math.hypot(end[0] - start[0], end[1] - start[1]) >= minLen) runs.push([start, end]);
          start = null;
        }
      }
      if (start && Math.hypot(end[0] - start[0], end[1] - start[1]) >= minLen) runs.push([start, end]);
      if (!runs.length) continue;
      if (row++ % 2) { runs.reverse(); runs.forEach(r => r.reverse()); }
      for (const r of runs) polys.push(r);
    }
    return polys;
  }

  function hatchPass(S, spacing, angleDeg, thr) {
    return hatchMask(S, spacing, angleDeg, (x, y) => S.at(x, y) > thr);
  }

  function hatch(S, spacing, levels) {
    const angles = [45, -45, 0, 90, 22.5, -22.5];
    levels = Math.max(1, Math.min(angles.length, levels));
    let polys = [];
    for (let i = 0; i < levels; i++) {
      polys = polys.concat(hatchPass(S, spacing, angles[i], (i + 0.6) / (levels + 0.6)));
    }
    return polys;
  }

  // ------------------------------------------------------------------ outline
  // Marching squares on a grid of the output area, one set of contours per level.
  function contours(S, cell, thr) {
    const gw = Math.ceil((S.x1 - S.x0) / cell) + 3, gh = Math.ceil((S.y1 - S.y0) / cell) + 3;
    const f = new Float32Array(gw * gh);           // one cell of white margin all round
    for (let j = 0; j < gh; j++) for (let i = 0; i < gw; i++) {
      const x = S.x0 + (i - 1) * cell, y = S.y0 + (j - 1) * cell;
      const inside = i > 0 && j > 0 && i < gw - 1 && j < gh - 1;
      f[j * gw + i] = (inside ? S.at(Math.min(x, S.x1), Math.min(y, S.y1)) : 0) - thr;
    }
    // Every crossing lives on a grid edge; edge id = 2*(node index) + (0 right, 1 down).
    const pos = new Map(), link = new Map();
    function cross(i, j, vert) {
      const id = 2 * (j * gw + i) + (vert ? 1 : 0);
      if (!pos.has(id)) {
        const a = f[j * gw + i], b = vert ? f[(j + 1) * gw + i] : f[j * gw + i + 1];
        const t = a / (a - b);
        const gx = i + (vert ? 0 : t), gy = j + (vert ? t : 0);
        pos.set(id, [Math.min(S.x1, Math.max(S.x0, S.x0 + (gx - 1) * cell)),
                     Math.min(S.y1, Math.max(S.y0, S.y0 + (gy - 1) * cell))]);
      }
      return id;
    }
    function join(a, b) {
      if (!link.has(a)) link.set(a, []);
      if (!link.has(b)) link.set(b, []);
      link.get(a).push(b); link.get(b).push(a);
    }
    for (let j = 0; j < gh - 1; j++) for (let i = 0; i < gw - 1; i++) {
      const tl = f[j * gw + i] > 0, tr = f[j * gw + i + 1] > 0;
      const bl = f[(j + 1) * gw + i] > 0, br = f[(j + 1) * gw + i + 1] > 0;
      const code = (tl ? 8 : 0) | (tr ? 4 : 0) | (br ? 2 : 0) | (bl ? 1 : 0);
      if (code === 0 || code === 15) continue;
      const T = () => cross(i, j, false), B = () => cross(i, j + 1, false);
      const L = () => cross(i, j, true), Rr = () => cross(i + 1, j, true);
      switch (code) {
        case 1: case 14: join(L(), B()); break;
        case 2: case 13: join(B(), Rr()); break;
        case 3: case 12: join(L(), Rr()); break;
        case 4: case 11: join(T(), Rr()); break;
        case 6: case 9: join(T(), B()); break;
        case 7: case 8: join(L(), T()); break;
        case 5: join(L(), T()); join(B(), Rr()); break;
        case 10: join(L(), B()); join(T(), Rr()); break;
      }
    }
    // Walk the links into polylines: open chains first, then closed loops.
    const used = new Set(), polys = [];
    function walk(startId) {
      const line = [pos.get(startId)];
      let prev = -1, cur = startId;
      used.add(cur);
      for (;;) {
        const nb = link.get(cur);
        let nxt = -1;
        for (const n of nb) if (n !== prev && !used.has(n)) { nxt = n; break; }
        if (nxt < 0) {
          if (nb.length === 2 && nb.includes(startId) && line.length > 2) line.push(pos.get(startId));
          break;
        }
        used.add(nxt);
        line.push(pos.get(nxt));
        prev = cur; cur = nxt;
      }
      return line;
    }
    for (const [id, nb] of link) if (nb.length === 1 && !used.has(id)) polys.push(walk(id));
    for (const id of link.keys()) if (!used.has(id)) polys.push(walk(id));
    return polys.map(p => simplify(p, cell * 0.25)).filter(p => p.length > 1 && pathLength(p) > cell * 3);
  }

  function outline(S, spacing, levels) {
    const cell = 2;                                  // 0.18 mm: finer than any pen
    let polys = [];
    for (let i = 1; i <= levels; i++) polys = polys.concat(contours(S, cell, i / (levels + 1)));
    return polys;
  }

  function fill(S, spacing) {
    return contours(S, 2, 0.5).concat(hatchPass(S, spacing, 45, 0.5));
  }

  // --------------------------------------------------------------------- line
  // Follow the middle of every dark stroke: threshold, thin the dark areas down
  // to one-pixel skeletons (Zhang-Suen), then walk the skeletons into polylines.
  // Ends that nearly meet are then joined into one stroke.
  // A shaded drawing (pencil shading, grey areas) is told from clean line art by how much tone
  // it has once every dark feature narrower than about 3 % of the picture is wiped out. In a
  // shaded drawing a stroke is anything narrow that is darker than the area it lies in, plus the
  // places where two tones meet; the areas themselves are not traced down their middle.
  function centreline(im, S) {
    const w = im.w, h = im.h, n = w * h, d = im.dark;
    const g = blur(d, w, h, 1);
    const t = Math.max(3, Math.round(Math.max(w, h) * 0.015));
    const area = extreme(extreme(g, w, h, t, false), w, h, t, true);     // the picture without its thin lines
    const q = w > 800 ? 3 : 2, step = new Uint8Array(n);                 // where two tones meet
    let steps = 0;
    for (let y = q; y < h - q; y++) for (let x = q; x < w - q; x++) {
      const i = y * w + x;
      if (area[i] < 0.9 && Math.max(Math.abs(area[i + q] - area[i - q]), Math.abs(area[i + q * w] - area[i - q * w])) > 0.2) { step[i] = 1; steps++; }
    }
    const shaded = steps > n * 0.004;                                    // a shaded drawing, not clean line art
    const b = new Uint8Array(n);
    if (shaded) {
      for (let i = 0; i < n; i++) if (g[i] > 0.2 && g[i] - area[i] > 0.05 + 0.08 * (1 - area[i])) b[i] = 1;
      const wide = extreme(step, w, h, w > 800 ? 2 : 1, true);           // tone steps too, widened a little so that a
      for (let i = 0; i < n; i++) if (wide[i]) b[i] = 1;                 // step and the pencil line beside it are one stroke
    } else {
      // clean line art: plainly dark, or clearly darker than what is around it (thin grey lines)
      const W = w + 1, sat = new Float64Array(W * (h + 1));              // summed-area table, for the mean around a pixel
      for (let y = 0; y < h; y++) {
        let row = 0;
        for (let x = 0; x < w; x++) { row += d[y * w + x]; sat[(y + 1) * W + x + 1] = sat[y * W + x + 1] + row; }
      }
      const r = Math.max(6, Math.round(w / 40));
      for (let y = 1; y < h - 1; y++) {
        const y0 = Math.max(0, y - r), y1 = Math.min(h, y + r + 1);
        for (let x = 1; x < w - 1; x++) {
          const i = y * w + x, v = d[i];
          if (v < 0.2) continue;
          if (v > 0.5) { b[i] = 1; continue; }
          const x0 = Math.max(0, x - r), x1 = Math.min(w, x + r + 1);
          const mean = (sat[y1 * W + x1] - sat[y0 * W + x1] - sat[y1 * W + x0] + sat[y0 * W + x0]) / ((x1 - x0) * (y1 - y0));
          if (v - mean > 0.14) b[i] = 1;
        }
      }
    }
    const e = w > 800 ? 3 : 2;                                           // edge of a dark area against paper
    if (shaded) for (let y = e; y < h - e; y++) for (let x = e; x < w - e; x++) {
      const i = y * w + x;
      if (b[i] || area[i] <= 0.5 || g[i] < 0.5) continue;
      if (g[i - e] < 0.2 || g[i + e] < 0.2 || g[i - e * w] < 0.2 || g[i + e * w] < 0.2) b[i] = 1;
    }
    const s = (S.x1 - S.x0) / w, gap = Math.max(10, 3 * s);
    if (!shaded) return joinEnds(skeleton(b, w, h, S), gap);
    const least = Math.max(12, (S.x1 - S.x0) * 0.015);                   // pencil grain leaves whiskers and specks: drop them
    return joinEnds(skeleton(b, w, h, S, Math.max(6, Math.round(Math.max(w, h) * 0.016))), gap).filter(p => pathLength(p) >= least);
  }

  // Box blur of radius r (two passes, so close to a soft blur).
  function blur(src, w, h, r) {
    let a = src, o;
    for (let pass = 0; pass < 2; pass++) {
      o = new Float32Array(w * h);
      for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
        let sum = 0, c = 0;
        for (let k = -r; k <= r; k++) { const xx = x + k; if (xx >= 0 && xx < w) { sum += a[y * w + xx]; c++; } }
        o[y * w + x] = sum / c;
      }
      a = o; o = new Float32Array(w * h);
      for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
        let sum = 0, c = 0;
        for (let k = -r; k <= r; k++) { const yy = y + k; if (yy >= 0 && yy < h) { sum += a[yy * w + x]; c++; } }
        o[y * w + x] = sum / c;
      }
      a = o;
    }
    return a;
  }

  // Smallest (or largest) value within r pixels, in a square. Smallest then largest wipes out
  // dark features narrower than 2r and leaves broad areas as they were.
  function extreme(src, w, h, r, largest) {
    const pick = largest ? Math.max : Math.min;
    const a = new Float32Array(w * h), o = new Float32Array(w * h);
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      let v = src[y * w + x];
      for (let xx = Math.max(0, x - r), x1 = Math.min(w - 1, x + r); xx <= x1; xx++) v = pick(v, src[y * w + xx]);
      a[y * w + x] = v;
    }
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      let v = a[y * w + x];
      for (let yy = Math.max(0, y - r), y1 = Math.min(h - 1, y + r); yy <= y1; yy++) v = pick(v, a[yy * w + x]);
      o[y * w + x] = v;
    }
    return o;
  }

  // ------------------------------------------------------------------- sketch
  // A pencil drawing: its lines as in `line`, and its shading re-drawn as hatching. The shading
  // is the picture without its lines, with the tone of the paper taken out so that a grey or
  // unevenly lit sheet stays blank.
  function shading(im) {
    const k = Math.max(1, Math.ceil(Math.max(im.w, im.h) / 420));
    const w = Math.floor(im.w / k), h = Math.floor(im.h / k);
    let d = new Float32Array(w * h);
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      let sum = 0;
      for (let v = 0; v < k; v++) for (let u = 0; u < k; u++) sum += im.dark[(y * k + v) * im.w + x * k + u];
      d[y * w + x] = sum / (k * k);
    }
    const t = Math.max(2, Math.round(Math.max(w, h) * 0.012));
    d = extreme(extreme(d, w, h, t, false), w, h, t, true);              // lines out
    const R = Math.round(Math.max(w, h) * 0.2);                          // paper: what is left without anything narrower than 40 %
    const paper = blur(extreme(extreme(extreme(d, w, h, R, false), w, h, R + 4, true), w, h, 4, false), w, h, 4);
    for (let i = 0; i < w * h; i++) d[i] = Math.max(0, (d[i] - paper[i]) / Math.max(0.3, 1 - paper[i]));
    let top = 0;
    const hist = new Uint32Array(256);
    for (let i = 0; i < w * h; i++) hist[Math.min(255, (d[i] * 255) | 0)]++;
    for (let acc = 0, v = 255; v > 0; v--) { acc += hist[v]; if (acc > w * h * 0.01) { top = v / 255; break; } }
    if (top > 0.15) for (let i = 0; i < w * h; i++) d[i] = Math.min(1, d[i] / top);
    // faint tone that reaches the edge of the picture is the sheet or its shadow, not the drawing
    const stack = [];
    const seed = i => { if (d[i] > 0 && d[i] < 0.22) { d[i] = 0; stack.push(i); } };
    for (let x = 0; x < w; x++) { seed(x); seed((h - 1) * w + x); }
    for (let y = 0; y < h; y++) { seed(y * w); seed(y * w + w - 1); }
    while (stack.length) {
      const i = stack.pop(), x = i % w;
      if (x > 0) seed(i - 1);
      if (x < w - 1) seed(i + 1);
      if (i >= w) seed(i - w);
      if (i < (h - 1) * w) seed(i + w);
    }
    return { dark: extreme(d, w, h, 1, false), w, h };
  }

  function sketch(im, S, outW, outH, spacing, levels) {
    const T = sampler(shading(im), outW, outH);
    const angles = [45, -45, 0, 90];
    levels = Math.max(1, Math.min(angles.length, levels));
    let polys = centreline(im, S);
    for (let i = 0; i < levels; i++) polys = polys.concat(hatchPass(T, spacing, angles[i], (i + 0.5) / (levels + 0.4)));
    return polys;
  }

  // Join strokes whose ends nearly meet and that carry on in about the same direction, so a
  // line that was broken, or split where another line crosses it, is drawn in one go.
  function joinEnds(polys, gap) {
    const n = polys.length;
    if (n < 1 || n > 3000) return polys;
    const ends = [];                                 // end 2i = start of stroke i, 2i+1 = its end
    for (const p of polys) {
      const m = p.length - 1, dir = (a, c) => { const l = Math.hypot(a[0] - c[0], a[1] - c[1]) || 1; return [(a[0] - c[0]) / l, (a[1] - c[1]) / l]; };
      ends.push({ p: p[0], d: dir(p[0], p[1]) }, { p: p[m], d: dir(p[m], p[m - 1]) });
    }
    const cand = [];
    for (let a = 0; a < 2 * n; a++) for (let c = a + 1; c < 2 * n; c++) {
      const A = ends[a], C = ends[c], dist = Math.hypot(A.p[0] - C.p[0], A.p[1] - C.p[1]);
      if (dist > gap) continue;
      const dot = A.d[0] * C.d[0] + A.d[1] * C.d[1];  // -1 = one carries straight on from the other
      if (dot > -0.4) continue;
      if ((a >> 1) === (c >> 1) && pathLength(polys[a >> 1]) < 4 * gap) continue;
      cand.push([dist + gap * (1 + dot), a, c]);
    }
    cand.sort((u, v) => u[0] - v[0]);
    const link = new Int32Array(2 * n).fill(-1);
    for (const [, a, c] of cand) if (link[a] < 0 && link[c] < 0) { link[a] = c; link[c] = a; }
    const used = new Uint8Array(n), out = [];
    function chain(e) {                              // start at end e of a stroke and follow the links
      const line = [];
      for (;;) {
        const i = e >> 1;
        if (used[i]) { line.push(line[0]); break; }  // came back round: a closed loop
        used[i] = 1;
        const q = e & 1 ? polys[i].slice().reverse() : polys[i];
        for (const pt of q) line.push(pt);
        const nxt = link[e ^ 1];
        if (nxt < 0) break;
        e = nxt;
      }
      return line;
    }
    for (let e = 0; e < 2 * n; e++) if (!used[e >> 1] && link[e] < 0) out.push(chain(e));
    for (let i = 0; i < n; i++) if (!used[i]) out.push(chain(2 * i));
    return out;
  }

  // b: Uint8Array mask (1 = stroke), changed in place. Returns polylines in output units.
  // Side branches shorter than `spur` pixels are dropped.
  function skeleton(b, w, h, S, spur) {
    for (let x = 0; x < w; x++) b[x] = b[(h - 1) * w + x] = 0;
    for (let y = 0; y < h; y++) b[y * w] = b[y * w + w - 1] = 0;
    const N = [-w, -w + 1, 1, w + 1, w, w - 1, -1, -w - 1];   // clockwise from north
    let changed = true, live = [];
    for (let i = 0; i < w * h; i++) if (b[i]) live.push(i);
    while (changed) {
      changed = false;
      live = live.filter(i => b[i]);
      for (let pass = 0; pass < 2; pass++) {
        const kill = [];
        for (const i of live) {
          if (!b[i]) continue;
          let n = 0, t = 0;
          for (let k = 0; k < 8; k++) {
            n += b[i + N[k]];
            if (!b[i + N[k]] && b[i + N[(k + 1) % 8]]) t++;
          }
          if (n < 2 || n > 6 || t !== 1) continue;
          const p2 = b[i + N[0]], p4 = b[i + N[2]], p6 = b[i + N[4]], p8 = b[i + N[6]];
          if (pass === 0 ? (p2 * p4 * p6 === 0 && p4 * p6 * p8 === 0) : (p2 * p4 * p8 === 0 && p2 * p6 * p8 === 0)) kill.push(i);
        }
        for (const i of kill) b[i] = 0;
        if (kill.length) changed = true;
      }
    }
    // walk the skeleton: nodes are end points and branch points, everything else is a path
    // (counted as separate arms leaving the pixel, so a staircase step is not mistaken for a branch)
    const deg = i => { let t = 0; for (let k = 0; k < 8; k++) if (!b[i + N[k]] && b[i + N[(k + 1) % 8]]) t++; return t; };
    const node = new Uint8Array(w * h), seen = new Uint8Array(w * h), done = new Set();
    for (let i = 0; i < w * h; i++) if (b[i] && deg(i) !== 2) node[i] = 1;
    const ORDER = [0, 2, 4, 6, 1, 3, 5, 7];           // straight neighbours before diagonal ones
    const s = (S.x1 - S.x0) / w;
    const pt = i => [S.x0 + ((i % w) + 0.5) * s, S.y0 + (Math.floor(i / w) + 0.5) * s];
    const paths = [];
    function walk(start, first) {
      const start0 = node[start] ? -1 : -2;           // (a loop may come back to its own start)
      const line = [start, first];
      let prev = start, cur = first;
      while (!node[cur]) {
        seen[cur] = 1;
        let nxt = -1;
        for (const k of ORDER) {
          const j = cur + N[k];
          if (b[j] && j !== prev && !seen[j] && j !== start0) { nxt = j; break; }
        }
        if (nxt < 0) break;
        line.push(nxt); prev = cur; cur = nxt;
      }
      return line;
    }
    for (let i = 0; i < w * h; i++) {
      if (!node[i]) continue;
      for (const k of ORDER) {
        const j = i + N[k];
        if (!b[j] || seen[j]) continue;
        if (node[j]) {                               // two nodes side by side
          const key = i < j ? i * w * h + j : j * w * h + i;
          if (done.has(key)) continue;
          done.add(key);
          paths.push([i, j]);
        } else {
          paths.push(walk(i, j));
        }
      }
    }
    for (let i = 0; i < w * h; i++) {                 // closed loops with no node on them
      if (!b[i] || node[i] || seen[i]) continue;
      seen[i] = 1;
      let first = -1;
      for (let k = 0; k < 8; k++) if (b[i + N[k]]) { first = i + N[k]; break; }
      if (first < 0) continue;
      const loop = walk(i, first);
      loop.push(i);
      paths.push(loop);
    }
    const minLen = spur || Math.max(6, w / 80);       // drop the little whiskers thinning leaves behind
    return paths.filter(p => p.length >= minLen || (node[p[0]] && node[p[p.length - 1]] && deg(p[0]) > 2 && deg(p[p.length - 1]) > 2 && p.length > 2))
      .map(p => simplify(smooth(p.map(pt), w > 800 ? 3 : 1), s * (w > 800 ? 0.6 : 0.8))).filter(p => p.length > 1);
  }

  // Average each point with its k neighbours on both sides, to take the pixel steps out of a
  // traced line. The two ends stay where they are; a closed loop is smoothed all the way round.
  function smooth(p, k) {
    const n = p.length, closed = n > 2 * k + 2 && p[0][0] === p[n - 1][0] && p[0][1] === p[n - 1][1];
    if (n < 5) return p;
    const out = new Array(n);
    for (let i = 0; i < n; i++) {
      const r = closed ? k : Math.min(k, i, n - 1 - i);
      let x = 0, y = 0;
      for (let j = i - r; j <= i + r; j++) { const q = p[closed ? ((j % (n - 1)) + n - 1) % (n - 1) : j]; x += q[0]; y += q[1]; }
      out[i] = [x / (2 * r + 1), y / (2 * r + 1)];
    }
    return out;
  }

  // --------------------------------------------------------------------- logo
  // Flat-colour artwork: find the handful of colours it is made of, draw every border
  // between two colour areas once, and draw thin strokes (small lettering, fine lines)
  // as a single line down their middle instead of as two borders.
  function logo(im, S, spacing, fillColours) {
    const w = im.w, h = im.h, n = w * h, s = (S.x1 - S.x0) / w;
    let rgb = im.rgb;
    if (!rgb) { rgb = new Uint8Array(n * 3); for (let i = 0; i < n; i++) rgb[i * 3] = rgb[i * 3 + 1] = rgb[i * 3 + 2] = 255 * (1 - im.dark[i]); }

    // 1. palette: the most common colours that are clearly different from each other
    const bins = new Map();
    for (let i = 0; i < n; i++) {
      const r = rgb[i * 3], g = rgb[i * 3 + 1], b = rgb[i * 3 + 2], k = (r >> 4) << 8 | (g >> 4) << 4 | (b >> 4);
      let e = bins.get(k);
      if (!e) bins.set(k, e = [0, 0, 0, 0]);
      e[0]++; e[1] += r; e[2] += g; e[3] += b;
    }
    const pal = [];
    for (const e of [...bins.values()].sort((a, b) => b[0] - a[0])) {
      if (e[0] < n * 0.002 || pal.length >= 7) break;
      const c = [e[1] / e[0], e[2] / e[0], e[3] / e[0]];
      if (pal.every(p => Math.hypot(p[0] - c[0], p[1] - c[1], p[2] - c[2]) > 70)) pal.push(c);
    }
    if (pal.length < 2) return [];

    // 2. label every pixel; pixels that match no colour well (blended edges) start unknown
    const U = 255, lab = new Uint8Array(n);
    for (let i = 0; i < n; i++) {
      let best = 0, bd = Infinity;
      for (let k = 0; k < pal.length; k++) {
        const d = Math.hypot(rgb[i * 3] - pal[k][0], rgb[i * 3 + 1] - pal[k][1], rgb[i * 3 + 2] - pal[k][2]);
        if (d < bd) { bd = d; best = k; }
      }
      lab[i] = bd > 48 ? U : best;
    }
    // unknown pixels take the label of a known neighbour, layer by layer
    function fillUnknown() {
      let front = [];
      for (let i = 0; i < n; i++) if (lab[i] === U) front.push(i);
      while (front.length) {
        const set = [], rest = [];
        for (const i of front) {
          const x = i % w, y = (i - x) / w;
          let l = U;
          if (x > 0 && lab[i - 1] !== U) l = lab[i - 1];
          else if (x < w - 1 && lab[i + 1] !== U) l = lab[i + 1];
          else if (y > 0 && lab[i - w] !== U) l = lab[i - w];
          else if (y < h - 1 && lab[i + w] !== U) l = lab[i + w];
          if (l === U) rest.push(i); else set.push([i, l]);
        }
        if (!set.length) { for (const i of rest) lab[i] = 0; break; }
        for (const [i, l] of set) lab[i] = l;
        front = rest;
      }
    }
    const blended = [];
    for (let i = 0; i < n; i++) if (lab[i] === U) blended.push(i);
    fillUnknown();
    // a blended pixel belongs to whichever of the colours close by it is nearest to, so that an
    // edge lies where the two colours are mixed half and half, not on the nearest whole pixel
    const reach = Math.max(1, Math.min(4, Math.round(Math.max(w, h) / 350))), first = lab.slice();
    for (const i of blended) {
      const x = i % w, y = (i - x) / w;
      let seen = 0, best = lab[i], bd = Infinity;
      for (let v = Math.max(0, y - reach); v <= Math.min(h - 1, y + reach); v++)
        for (let u = Math.max(0, x - reach); u <= Math.min(w - 1, x + reach); u++) {
          const k = first[v * w + u];
          if (seen & (1 << k)) continue;
          seen |= 1 << k;
          const d = Math.hypot(rgb[i * 3] - pal[k][0], rgb[i * 3 + 1] - pal[k][1], rgb[i * 3 + 2] - pal[k][2]);
          if (d < bd) { bd = d; best = k; }
        }
      lab[i] = best;
    }

    // 3. connected areas of one colour, with their size
    function components() {
      const comp = new Int32Array(n).fill(-1), size = [], stack = [];
      for (let i0 = 0; i0 < n; i0++) {
        if (comp[i0] >= 0) continue;
        const id = size.length, l = lab[i0];
        let cnt = 0;
        comp[i0] = id; stack.push(i0);
        while (stack.length) {
          const i = stack.pop(), x = i % w;
          cnt++;
          if (x > 0 && comp[i - 1] < 0 && lab[i - 1] === l) { comp[i - 1] = id; stack.push(i - 1); }
          if (x < w - 1 && comp[i + 1] < 0 && lab[i + 1] === l) { comp[i + 1] = id; stack.push(i + 1); }
          if (i >= w && comp[i - w] < 0 && lab[i - w] === l) { comp[i - w] = id; stack.push(i - w); }
          if (i < n - w && comp[i + w] < 0 && lab[i + w] === l) { comp[i + w] = id; stack.push(i + w); }
        }
        size.push(cnt);
      }
      return { comp, size };
    }
    let C = components();
    const speck = Math.max(6, Math.round(n / 30000));       // dust: merge into the surroundings
    for (let i = 0; i < n; i++) if (C.size[C.comp[i]] < speck) lab[i] = U;
    fillUnknown();
    C = components();

    // 4. how far each pixel is from the edge of its own colour area (chamfer distance)
    const dist = new Float32Array(n).fill(1e9);
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const i = y * w + x, l = lab[i];
      if ((x > 0 && lab[i - 1] !== l) || (x < w - 1 && lab[i + 1] !== l) || (y > 0 && lab[i - w] !== l) || (y < h - 1 && lab[i + w] !== l)) dist[i] = 0.5;
    }
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const i = y * w + x; let d = dist[i];
      if (x > 0) d = Math.min(d, dist[i - 1] + 1);
      if (y > 0) { d = Math.min(d, dist[i - w] + 1); if (x > 0) d = Math.min(d, dist[i - w - 1] + 1.414); if (x < w - 1) d = Math.min(d, dist[i - w + 1] + 1.414); }
      dist[i] = d;
    }
    for (let y = h - 1; y >= 0; y--) for (let x = w - 1; x >= 0; x--) {
      const i = y * w + x; let d = dist[i];
      if (x < w - 1) d = Math.min(d, dist[i + 1] + 1);
      if (y < h - 1) { d = Math.min(d, dist[i + w] + 1); if (x < w - 1) d = Math.min(d, dist[i + w + 1] + 1.414); if (x > 0) d = Math.min(d, dist[i + w - 1] + 1.414); }
      dist[i] = d;
    }
    // 5. an area is a "stroke" when it is thin (under about 1.6 mm on paper) and long
    const maxd = new Float32Array(C.size.length);
    for (let i = 0; i < n; i++) if (dist[i] > maxd[C.comp[i]]) maxd[C.comp[i]] = dist[i];
    const thin = Math.max(1.5, 0.8 / (s * 0.09204));
    const stroke = new Uint8Array(n);
    let any = false;
    for (let i = 0; i < n; i++) {
      const c = C.comp[i], m = maxd[c];
      if (m <= thin && C.size[c] > 9 * m * m) { stroke[i] = 1; any = true; }
    }
    let polys = [];
    if (any) for (let i = 0; i < n; i++) if (stroke[i]) lab[i] = U;   // strokes leave no borders behind
    const fillLab = fillColours ? lab.slice() : null;         // (hatching keeps clear of the strokes)
    if (any) {
      polys = skeleton(stroke, w, h, S, Math.max(5, Math.round(0.4 / (s * 0.09204))));   // keep any arm over 0.4 mm: the bars of small letters
      fillUnknown();
    }
    // optional: shade every colour except the background, darker colours more densely,
    // each colour in its own direction so that neighbours stay distinguishable
    if (fillColours) {
      const edge = new Array(pal.length).fill(0);
      for (let x = 0; x < w; x++) { edge[lab[x]]++; edge[lab[(h - 1) * w + x]]++; }
      for (let y = 0; y < h; y++) { edge[lab[y * w]]++; edge[lab[y * w + w - 1]]++; }
      const bg = edge.indexOf(Math.max(...edge));
      const angles = [45, -45, 0, 90, 22.5, -22.5, 67.5];
      let used = 0;
      for (let k = 0; k < pal.length; k++) {
        if (k === bg) continue;
        const darkness = 1 - (0.299 * pal[k][0] + 0.587 * pal[k][1] + 0.114 * pal[k][2]) / 255;
        if (darkness < 0.1) continue;                         // as good as white
        const sp = spacing / Math.min(1, Math.max(0.35, darkness));
        const lines = hatchMask(S, sp, angles[used++ % angles.length], (x, y) => {
          const px = Math.floor((x - S.x0) / s), py = Math.floor((y - S.y0) / s);
          return px >= 0 && py >= 0 && px < w && py < h && fillLab[py * w + px] === k;
        });
        for (const l of lines) polys.push(l);
      }
    }

    // 6. borders: every crack between two differently coloured pixels, walked into lines
    const W1 = w + 1, right = new Uint8Array(W1 * (h + 1)), down = new Uint8Array(W1 * (h + 1));
    for (let y = 1; y < h; y++) for (let x = 0; x < w; x++) if (lab[(y - 1) * w + x] !== lab[y * w + x]) right[y * W1 + x] = 1;
    for (let y = 0; y < h; y++) for (let x = 1; x < w; x++) if (lab[y * w + x - 1] !== lab[y * w + x]) down[y * W1 + x] = 1;
    const arms = v => {                       // unused crack edges leaving lattice point v: [next point, array, index]
      const out = [], x = v % W1;
      if (right[v] === 1) out.push([v + 1, right, v]);
      if (down[v] === 1) out.push([v + W1, down, v]);
      if (x > 0 && right[v - 1] === 1) out.push([v - 1, right, v - 1]);
      if (v >= W1 && down[v - W1] === 1) out.push([v - W1, down, v - W1]);
      return out;
    };
    const degree = new Uint8Array(W1 * (h + 1));
    for (let v = 0; v < degree.length; v++) degree[v] = arms(v).length;
    const lines = [];
    function follow(v, arm) {
      const line = [v];
      for (;;) {
        arm[1][arm[2]] = 2;                  // mark the edge used
        v = arm[0];
        line.push(v);
        if (degree[v] !== 2) break;
        const nxt = arms(v);
        if (!nxt.length) break;
        arm = nxt[0];
      }
      return line;
    }
    for (let v = 0; v < degree.length; v++) if (degree[v] && degree[v] !== 2) for (const a of arms(v)) if (a[1][a[2]] === 1) lines.push(follow(v, a));
    for (let v = 0; v < degree.length; v++) if (degree[v] === 2) { const a = arms(v); if (a.length) lines.push(follow(v, a[0])); }
    for (const line of lines) {
      if (line.length < 5) continue;                       // a crack around a stray pixel
      const closed = line[0] === line[line.length - 1];
      let p = line.map(v => [v % W1, Math.floor(v / W1)]);
      // the cracks run in pixel-sized steps: take the middle of each step, then smooth
      const mid = [];
      for (let i = 0; i + 1 < p.length; i++) mid.push([(p[i][0] + p[i + 1][0]) / 2, (p[i][1] + p[i + 1][1]) / 2]);
      if (closed) mid.push(mid[0]); else { mid.unshift(p[0]); mid.push(p[p.length - 1]); }
      p = chaikin(simplify(mid, 0.7), closed);
      polys.push(p.map(([x, y]) => [S.x0 + x * s, S.y0 + y * s]));
    }
    return polys;
  }

  // one round of corner cutting, to turn a polygon into a smooth curve
  function chaikin(p, closed) {
    if (p.length < 3) return p;
    const out = closed ? [] : [p[0]];
    const n = closed ? p.length - 1 : p.length - 1;
    for (let i = 0; i < n; i++) {
      const a = p[i], b = p[i + 1];
      if (closed || i > 0) out.push([a[0] * 0.75 + b[0] * 0.25, a[1] * 0.75 + b[1] * 0.25]);
      if (closed || i < n - 1) out.push([a[0] * 0.25 + b[0] * 0.75, a[1] * 0.25 + b[1] * 0.75]);
    }
    if (closed) out.push(out[0]); else out.push(p[p.length - 1]);
    return out;
  }

  // ---------------------------------------------------------------- utilities
  function pathLength(p) {
    let l = 0;
    for (let i = 1; i < p.length; i++) l += Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]);
    return l;
  }

  // Douglas-Peucker, iterative.
  function simplify(p, eps) {
    if (p.length < 3) return p;
    const keep = new Uint8Array(p.length);
    keep[0] = keep[p.length - 1] = 1;
    const stack = [[0, p.length - 1]];
    while (stack.length) {
      const [a, b] = stack.pop();
      const ax = p[a][0], ay = p[a][1], dx = p[b][0] - ax, dy = p[b][1] - ay;
      const l2 = dx * dx + dy * dy;
      let best = -1, bd = eps;
      for (let i = a + 1; i < b; i++) {
        const t = l2 ? Math.max(0, Math.min(1, ((p[i][0] - ax) * dx + (p[i][1] - ay) * dy) / l2)) : 0;
        const d = Math.hypot(p[i][0] - ax - t * dx, p[i][1] - ay - t * dy);
        if (d > bd) { bd = d; best = i; }
      }
      if (best > 0) { keep[best] = 1; stack.push([a, best], [best, b]); }
    }
    return p.filter((_, i) => keep[i]);
  }

  // Greedy nearest-neighbour ordering (either end of each stroke), to cut pen-up travel.
  function order(polys, from) {
    const n = polys.length;
    if (n < 2 || n > 6000) return polys;           // quadratic: skip for huge jobs
    const done = new Uint8Array(n), out = [];
    let px = from ? from[0] : 0, py = from ? from[1] : 0;
    for (let k = 0; k < n; k++) {
      let best = -1, bd = Infinity, flip = false;
      for (let i = 0; i < n; i++) {
        if (done[i]) continue;
        const a = polys[i][0], b = polys[i][polys[i].length - 1];
        const da = (a[0] - px) * (a[0] - px) + (a[1] - py) * (a[1] - py);
        const db = (b[0] - px) * (b[0] - px) + (b[1] - py) * (b[1] - py);
        if (da < bd) { bd = da; best = i; flip = false; }
        if (db < bd) { bd = db; best = i; flip = true; }
      }
      done[best] = 1;
      const p = flip ? polys[best].slice().reverse() : polys[best];
      out.push(p);
      px = p[p.length - 1][0]; py = p[p.length - 1][1];
    }
    return out;
  }

  // ------------------------------------------------------------------ convert
  // im: {dark, w, h} from fromImage(). Returns polylines in 0..outW x 0..outH.
  function convert(im, opts) {
    opts = opts || {};
    const outW = opts.outW || 1500, outH = opts.outH || 800;
    const spacing = Math.max(3, Number(opts.spacing) || 16);
    const levels = Math.max(1, Math.min(6, Math.round(Number(opts.levels) || 3)));
    const S = sampler(im, outW, outH);
    switch (opts.style || "squiggle") {
      case "hatch": return order(hatch(S, spacing, levels));
      case "outline": return order(outline(S, spacing, levels));
      case "fill": return order(fill(S, spacing));
      case "line": return order(centreline(im, S));
      case "sketch": return order(sketch(im, S, outW, outH, spacing, levels));
      case "logo": return order(logo(im, S, spacing, !!opts.fill));
      default: return squiggle(S, spacing);
    }
  }

  // ----------------------------------------------------------------- commands
  // Polylines (plotter units, origin = pen start position) -> plotter commands.
  // Same output as toolpath() in index.html: relative moves, pen up Z150, down Z90.
  function commands(polys, opts) {
    opts = opts || {};
    const up = "Z" + (opts.up == null ? 150 : opts.up), down = "Z" + (opts.down == null ? 90 : opts.down);
    const maxMove = opts.maxMove || 1000;
    const join = opts.join == null ? 5 : opts.join;          // a gap this small (0.5 mm) is drawn across, not lifted over
    const out = [up];
    let lx = 0, ly = 0;
    function move(x, y) {
      let dx = x - lx, dy = y - ly;
      lx = x; ly = y;
      while (Math.abs(dx) + Math.abs(dy) > maxMove) {        // keep single moves short
        const n = Math.ceil((Math.abs(dx) + Math.abs(dy)) / maxMove);
        const hx = Math.trunc(dx / n), hy = Math.trunc(dy / n);
        out.push("l" + hx + "," + hy);
        dx -= hx; dy -= hy;
      }
      if (dx || dy) out.push("l" + dx + "," + dy);
    }
    let penDown = false;
    for (const p of polys) {
      if (p.length < 2) continue;
      const x = Math.round(p[0][0]), y = Math.round(p[0][1]);
      if (penDown && Math.hypot(x - lx, y - ly) > join) { out.push(up); penDown = false; }
      move(x, y);
      if (!penDown) { out.push(down); penDown = true; }
      for (let j = 1; j < p.length; j++) move(Math.round(p[j][0]), Math.round(p[j][1]));
    }
    if (penDown) out.push(up);
    move(0, 0);
    return out.join("\n");
  }

  function stats(polys) {
    let draw = 0, travel = 0, pts = 0, px = 0, py = 0;
    for (const p of polys) {
      travel += Math.hypot(p[0][0] - px, p[0][1] - py);
      draw += pathLength(p);
      pts += p.length;
      px = p[p.length - 1][0]; py = p[p.length - 1][1];
    }
    return { strokes: polys.length, points: pts, draw, travel };
  }

  const api = { fromImage, normalise, convert, commands, order, simplify, stats, contours, skeleton, pathLength };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.img2pl = api;
})(typeof globalThis !== "undefined" ? globalThis : this);
