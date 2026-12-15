// pcb.js - turn a picture of a board's copper into etch-resist strokes for a marker.
//
// The copper is filled the way you would colour it in by hand: one pass half a marker width
// inside every edge, then more passes further in until the middle is reached. Anything narrower
// than the marker gets a single pass down its middle. Holes in the copper (drill marks) stay bare.
//
// Used by index.html (PCB tab). Needs img2pl.js. Plain JavaScript, no dependencies.

(function (root) {
  "use strict";
  const MM = 20 * 0.75 * Math.PI / 512;             // one plotter step, mm
  const STEP = 0.6;                                 // distance between passes, in marker widths

  // Distance from every copper pixel to the nearest bare pixel, in pixels (Felzenszwalb).
  function distance(mask, w, h) {
    const INF = 1e20, n = Math.max(w, h);
    const g = new Float64Array(w * h), f = new Float64Array(n), d = new Float64Array(n);
    const v = new Int32Array(n), z = new Float64Array(n + 1);
    for (let i = 0; i < w * h; i++) g[i] = mask[i] ? INF : 0;
    function pass(len, get, set) {
      for (let i = 0; i < len; i++) f[i] = get(i);
      let k = 0;
      v[0] = 0; z[0] = -INF; z[1] = INF;
      for (let q = 1; q < len; q++) {
        let s;
        do { const p = v[k]; s = ((f[q] + q * q) - (f[p] + p * p)) / (2 * q - 2 * p); } while (s <= z[k] && --k >= 0);
        k++; v[k] = q; z[k] = s; z[k + 1] = INF;
      }
      k = 0;
      for (let q = 0; q < len; q++) { while (z[k + 1] < q) k++; const p = v[k]; set(q, (q - p) * (q - p) + f[p]); }
    }
    for (let x = 0; x < w; x++) pass(h, i => g[i * w + x], (i, val) => { d[i] = val; }), (() => { for (let i = 0; i < h; i++) g[i * w + x] = d[i]; })();
    for (let y = 0; y < h; y++) pass(w, i => g[y * w + i], (i, val) => { d[i] = val; }), (() => { for (let i = 0; i < w; i++) g[y * w + i] = d[i]; })();
    const out = new Float32Array(w * h);
    for (let i = 0; i < w * h; i++) out[i] = mask[i] ? Math.sqrt(g[i]) - 0.5 : 0;   // the edge lies between two pixels
    return out;
  }

  // src: anything canvas can draw, or { w, h, paths } with SVG path strings in mm. opts: widthMm (board width), heightMm (optional), pen (marker width, mm),
  // invert (copper is the light part), mirror, top (mm from the start row to the picture).
  // Returns { polys, w, h } with polys in plotter steps, x centred on 0, y down; w and h in mm.
  function resist(src, opts) {
    const shapes = src.paths;                      // a built-in board: outlines in mm instead of a picture
    const sw = shapes ? src.w : src.naturalWidth || src.width, sh = shapes ? src.h : src.naturalHeight || src.height;
    if (!sw || !sh) throw new Error("that picture is empty");
    const widthMm = opts.widthMm, heightMm = opts.heightMm || widthMm * sh / sw, pen = opts.pen, top = opts.top == null ? 1 : opts.top;
    const ppm = Math.max(4, Math.min(16, Math.sqrt(3.5e6 / (widthMm * heightMm))));   // pixels per mm
    const w = Math.round(widthMm * ppm) + 2, h = Math.round(heightMm * ppm) + 2;      // one bare pixel all round
    const cv = document.createElement("canvas");
    cv.width = w; cv.height = h;
    const cx = cv.getContext("2d", { willReadFrequently: true });
    cx.fillStyle = opts.invert ? "black" : "white";
    cx.fillRect(0, 0, w, h);
    if (opts.mirror) { cx.translate(w, 0); cx.scale(-1, 1); }
    if (shapes) {
      cx.translate(1, 1); cx.scale((w - 2) / src.w, (h - 2) / src.h);
      cx.fillStyle = "black";
      for (const d of shapes) cx.fill(new Path2D(d), "evenodd");
    } else cx.drawImage(src, 1, 1, w - 2, h - 2);
    cx.setTransform(1, 0, 0, 1, 0, 0);
    const px = cx.getImageData(0, 0, w, h).data, mask = new Uint8Array(w * h);
    let copper = 0;
    for (let i = 0; i < w * h; i++) {
      const dark = (0.299 * px[i * 4] + 0.587 * px[i * 4 + 1] + 0.114 * px[i * 4 + 2]) < 128;
      if (dark !== !!opts.invert) { mask[i] = 1; copper++; }
    }
    for (let x = 0; x < w; x++) mask[x] = mask[(h - 1) * w + x] = 0;
    for (let y = 0; y < h; y++) mask[y * w] = mask[y * w + w - 1] = 0;
    if (!copper) return { polys: [], w: widthMm, h: heightMm, share: 0 };
    const dist = distance(mask, w, h);
    let deepest = 0;
    for (let i = 0; i < w * h; i++) if (dist[i] > deepest) deepest = dist[i];

    const u = 1 / (ppm * MM);                       // plotter steps per pixel
    const S = {
      x0: 0, y0: 0, x1: w * u, y1: h * u,
      at(x, y) {
        const fx = x / u - 0.5, fy = y / u - 0.5;
        const ix = Math.max(0, Math.min(w - 2, Math.floor(fx))), iy = Math.max(0, Math.min(h - 2, Math.floor(fy)));
        const tx = Math.max(0, Math.min(1, fx - ix)), ty = Math.max(0, Math.min(1, fy - iy)), i = iy * w + ix;
        return (dist[i] * (1 - tx) + dist[i + 1] * tx) * (1 - ty) + (dist[i + w] * (1 - tx) + dist[i + w + 1] * tx) * ty;
      }
    };
    let polys = [];
    const cell = Math.max(0.6, u * 0.8);
    for (let k = 0; k < 80; k++) {                  // the passes, from the edge inwards
      const d = (pen / 2 + k * STEP * pen) * ppm;
      if (d >= deepest) break;
      polys = polys.concat(img2pl.contours(S, cell, d));
    }
    // What the passes do not reach gets a pass of its own down its middle:
    //  - copper narrower than the marker, which has no pass at all;
    //  - strips in the middle where two passes only just touch. These are found with the ink
    //    drawn a fifth narrower than it is, so neighbouring passes always overlap on the board.
    const paint = width => {
      const ink = document.createElement("canvas");
      ink.width = w; ink.height = h;
      const ic = ink.getContext("2d", { willReadFrequently: true });
      ic.lineWidth = width; ic.lineCap = ic.lineJoin = "round"; ic.strokeStyle = "#000";
      ic.beginPath();
      for (const p of polys) { ic.moveTo(p[0][0] / u, p[0][1] / u); for (let i = 1; i < p.length; i++) ic.lineTo(p[i][0] / u, p[i][1] / u); }
      ic.stroke();
      return ic.getImageData(0, 0, w, h).data;
    };
    const full = paint(pen * ppm + 1.5), narrow = paint(pen * ppm * 0.8), rest = new Uint8Array(w * h);
    const inner = 0.45 * pen * ppm;
    let left = 0;
    for (let i = 0; i < w * h; i++) {
      if (mask[i] && (full[i * 4 + 3] < 128 || (dist[i] > inner && narrow[i * 4 + 3] < 128))) { rest[i] = 1; left++; }
    }
    if (left) {
      const least = 0.5 * pen / MM;
      polys = polys.concat(img2pl.skeleton(rest, w, h, S, Math.max(4, Math.round(0.6 * pen * ppm))).filter(p => img2pl.pathLength(p) >= least));
    }
    const shiftX = -(w * u) / 2, shiftY = top / MM - u;
    polys = polys.map(p => p.map(([x, y]) => [x + shiftX, y + shiftY]));
    return { polys, w: widthMm, h: heightMm, share: copper / (w * h) };
  }

  root.pcb = { resist };
})(typeof globalThis !== "undefined" ? globalThis : this);
