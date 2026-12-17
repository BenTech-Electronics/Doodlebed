// twin.js - two pens on one carriage (hardware/cad/build_twin_pen.py).
//
// One servo with a double arm sits between the pens. Three servo angles matter:
//   both     the arm is level and both pens are off the paper
//   down[0]  the arm tilts one way: pen 1 stands on the paper, pen 2 is lifted
//   down[1]  the arm tilts the other way: pen 2 stands on the paper
// Pen 2 sits `offset` to the right of pen 1, so to draw a point with pen 2 the carriage
// goes to that point minus the offset. All positions the plotter is told are those of pen 1.
//
// Strokes carry their pen as a property: stroke.pen is 0 (pen 1) or 1 (pen 2).
// Plain JavaScript; the parts that do not need a page also load in Node.

(function (root) {
  "use strict";

  // A pixel seen as ink on white paper: how much ink there is (0..1) and what colour the ink is.
  // Pale pink is a little red ink, mid grey is half black ink.
  function unmix(r, g, b) {
    const a = 1 - Math.min(r, g, b) / 255;
    if (a < 0.02) return { a: 0, ink: [0, 0, 0] };
    const f = v => Math.max(0, Math.min(255, 255 - (255 - v) / a));
    return { a, ink: [f(r), f(g), f(b)] };
  }
  // which of the two pen colours an ink colour is nearer to: 0 or 1
  // The colour itself counts for more than how dark it is: a dark red is still the red pen's, not the black one's.
  function nearest(ink, inks) {
    return lean(ink, inks) > 0 ? 1 : 0;
  }
  // how clearly: from -1 (the colour of pen 1) to 1 (the colour of pen 2), 0 for a colour half-way between them
  function lean(ink, inks) {
    const part = c => { const y = 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]; return [c[0] - y, c[1] - y, c[2] - y, 0.4 * y]; };
    const a = part(ink), d = c => { const b = part(c); return Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2], a[3] - b[3]); };
    const d0 = d(inks[0]), d1 = d(inks[1]);
    return d0 + d1 ? (d0 - d1) / (d0 + d1) : 0;
  }
  // the pen for a colour as the picture or SVG has it; white is paper and counts as pen 1
  function penFor(rgb, inks) {
    const u = unmix(rgb[0], rgb[1], rgb[2]);
    return u.a ? nearest(u.ink, inks) : 0;
  }
  function hexToRgb(hex) {
    const m = /^#?([0-9a-f]{6})$/i.exec(hex || "");
    const n = m ? parseInt(m[1], 16) : 0;
    return [n >> 16, (n >> 8) & 255, n & 255];
  }

  // One picture -> two, one for each pen: what that pen draws in grey on white, the rest left white.
  // Returns [canvas or null, canvas or null]; null where a pen has nothing to draw.
  function splitImage(src, inks, maxDim, upscale) {
    const sw = src.naturalWidth || src.width, sh = src.naturalHeight || src.height;
    const k = Math.min(upscale ? 4 : 1, (maxDim || 1400) / Math.max(sw, sh));
    const w = Math.max(2, Math.round(sw * k)), h = Math.max(2, Math.round(sh * k));
    const first = document.createElement("canvas");
    first.width = w; first.height = h;
    const cx = first.getContext("2d", { willReadFrequently: true });
    cx.fillStyle = "white"; cx.fillRect(0, 0, w, h);
    cx.imageSmoothingQuality = "high";
    cx.drawImage(src, 0, 0, w, h);
    const px = cx.getImageData(0, 0, w, h);
    const second = document.createElement("canvas");
    second.width = w; second.height = h;
    const other = second.getContext("2d").createImageData(w, h);
    const p = px.data, q = other.data, amount = [0, 0], n = w * h;
    const ink = new Float32Array(n), side = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      const u = unmix(p[i * 4], p[i * 4 + 1], p[i * 4 + 2]);
      ink[i] = u.a; side[i] = u.a ? lean(u.ink, inks) : 0;
    }
    // The rim of a coloured shape is often a dull, darker colour (picture compression and thin shadows
    // do that), which would go to the wrong pen and be drawn as a second outline. So a pixel whose colour
    // is not clearly one pen's goes with the pen that has the most ink within about two pixels of the
    // picture as it was loaded.
    const r = Math.max(2, Math.round(2 * k)), vote = new Float32Array(n), row = new Float32Array(n);
    for (let y = 0; y < h; y++) {
      let sum = 0;
      for (let x = -r; x < w + r; x++) {
        if (x + r < w) { const i = y * w + x + r; sum += side[i] * ink[i]; }
        if (x - r - 1 >= 0) { const i = y * w + x - r - 1; sum -= side[i] * ink[i]; }
        if (x >= 0 && x < w) row[y * w + x] = sum;
      }
    }
    for (let x = 0; x < w; x++) {
      let sum = 0;
      for (let y = -r; y < h + r; y++) {
        if (y + r < h) sum += row[(y + r) * w + x];
        if (y - r - 1 >= 0) sum -= row[(y - r - 1) * w + x];
        if (y >= 0 && y < h) vote[y * w + x] = sum;
      }
    }
    for (let j = 0, i = 0; j < n; j++, i += 4) {
      const pen = (Math.abs(side[j]) > 0.7 || Math.abs(vote[j]) < 1e-4 ? side[j] : vote[j]) > 0 ? 1 : 0, grey = Math.round(255 * (1 - ink[j]));
      amount[pen] += ink[j];
      const mine = pen === 0 ? grey : 255, theirs = pen === 1 ? grey : 255;
      p[i] = p[i + 1] = p[i + 2] = mine; p[i + 3] = 255;
      q[i] = q[i + 1] = q[i + 2] = theirs; q[i + 3] = 255;
    }
    cx.putImageData(px, 0, 0);
    second.getContext("2d").putImageData(other, 0, 0);
    const least = w * h * 0.0005;                    // a few stray pixels are not a layer
    return [amount[0] > least ? first : null, amount[1] > least ? second : null];
  }

  // One SVG -> two, by the colour each shape is drawn in (its stroke, or its fill when it has no stroke).
  // Returns [svg text, svg text], or null when the text is not an SVG.
  function splitSvg(txt, inks) {
    const doc = new DOMParser().parseFromString(txt, "image/svg+xml");
    if (!doc.documentElement || doc.documentElement.nodeName.toLowerCase() !== "svg" || doc.querySelector("parsererror")) return null;
    const host = document.createElement("div");
    host.style.cssText = "position:absolute;left:-9999px;top:0;width:10px;height:10px;overflow:hidden";
    const live = document.importNode(doc.documentElement, true);
    host.appendChild(live);
    document.body.appendChild(host);
    const SHAPES = "path,line,polyline,polygon,rect,circle,ellipse";
    const colour = s => { const m = /^rgba?\(\s*(\d+)[,\s]+(\d+)[,\s]+(\d+)/.exec(s || ""); return m ? [Number(m[1]), Number(m[2]), Number(m[3])] : null; };
    const pens = [...live.querySelectorAll(SHAPES)].map(el => {
      const cs = getComputedStyle(el), c = colour(cs.stroke) || colour(cs.fill);
      return c ? penFor(c, inks) : 0;
    });
    const out = [0, 1].map(k => {
      const copy = live.cloneNode(true);
      [...copy.querySelectorAll(SHAPES)].forEach((el, i) => { if (pens[i] !== k) el.remove(); });
      return new XMLSerializer().serializeToString(copy);
    });
    host.remove();
    return out;
  }

  // Which pen a servo angle puts on the paper: 0 = none, 1 or 2.
  function penOf(z, cfg) {
    const d = [Math.abs(z - cfg.both), Math.abs(z - cfg.down[0]), Math.abs(z - cfg.down[1])];
    return d[0] <= d[1] && d[0] <= d[2] ? 0 : d[1] <= d[2] ? 1 : 2;
  }

  // Strokes -> plotter commands: everything pen 1 draws, then everything pen 2 draws.
  // cfg: { both, down: [a1, a2], offset: [x, y] in plotter units, join }; base is img2pl.commands.
  function commands(polys, cfg, base) {
    const out = [];
    for (let k = 0; k < 2; k++) {
      let mine = polys.filter(p => (p.pen || 0) === k);
      if (!mine.length) continue;
      if (k) mine = mine.map(p => p.map(([x, y]) => [x - cfg.offset[0], y - cfg.offset[1]]));
      const part = base(mine, { up: cfg.both, down: cfg.down[k], join: cfg.join }).split("\n");
      if (out.length && part[0] === out[out.length - 1]) part.shift();      // the pens are up already
      for (const c of part) out.push(c);
    }
    return out;
  }

  const api = { unmix, nearest, penFor, hexToRgb, splitImage, splitSvg, penOf, commands };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.twinpen = api;
})(typeof globalThis !== "undefined" ? globalThis : this);
