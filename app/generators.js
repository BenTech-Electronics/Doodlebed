// generators.js - drawings made from nothing but a few numbers, for Doodlebed.
//
// Every generator returns { polys, w, h }: polylines in its own units inside a
// w x h box. The page scales and places them like any other drawing.
// Plain JavaScript, no dependencies; also loads in Node for testing.

(function (root) {
  "use strict";

  // small seeded random generator, so a drawing stays the same until you shuffle it
  function rng(seed) {
    let a = (seed >>> 0) || 1;
    return function () {
      a |= 0; a = a + 0x6D2B79F5 | 0;
      let t = Math.imul(a ^ a >>> 15, 1 | a);
      t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
  }
  const gcd = (a, b) => b ? gcd(b, a % b) : a;

  // ----------------------------------------------------------- spirograph
  // A wheel with `wheel` teeth rolling inside a ring with `ring` teeth; the pen
  // sits `reach` percent of the way from the wheel's centre to its rim.
  function spirograph(o) {
    const R = Math.max(10, Math.round(o.ring || 96)), r = Math.max(3, Math.min(R - 1, Math.round(o.wheel || 52)));
    const d = (o.reach == null ? 70 : o.reach) / 100 * r;
    const turns = r / gcd(R, r), n = Math.min(6000, Math.ceil(turns * 180));
    const p = [];
    for (let i = 0; i <= n; i++) {
      const t = 2 * Math.PI * turns * i / n;
      p.push([(R - r) * Math.cos(t) + d * Math.cos((R - r) / r * t), (R - r) * Math.sin(t) - d * Math.sin((R - r) / r * t)]);
    }
    return boxed([p]);
  }

  // --------------------------------------------------------- harmonograph
  // Two swinging pendulums per axis, slowly running down: one long continuous curve.
  function harmonograph(o) {
    const rnd = rng(o.seed || 1);
    const ratios = [[2, 3], [3, 4], [1, 2], [3, 5], [2, 5], [1, 3], [4, 5]];
    const [a, b] = ratios[Math.floor(rnd() * ratios.length)];
    const det = () => (rnd() - 0.5) * 0.02;                       // slight detune makes it drift
    const f = [a + det(), b + det(), b + det(), a + det()];
    const ph = [rnd() * 6.28, rnd() * 6.28, rnd() * 6.28, rnd() * 6.28];
    const decay = 0.012 + rnd() * 0.02, T = Math.min(180, Math.max(30, o.length || 90));
    const p = [];
    for (let t = 0; t <= T; t += 0.02) {
      const e = Math.exp(-decay * t);
      p.push([e * (Math.sin(f[0] * t + ph[0]) + Math.sin(f[1] * t + ph[1])), e * (Math.sin(f[2] * t + ph[2]) + Math.sin(f[3] * t + ph[3]))]);
    }
    return boxed([p]);
  }

  // ----------------------------------------------------------------- maze
  // A perfect maze (one route between any two cells), with an entrance top left
  // and an exit bottom right. Walls are drawn as long strokes.
  function maze(o) {
    const cols = Math.max(3, Math.min(60, Math.round(o.cols || 18)));
    const rows = Math.max(3, Math.round(cols * (o.aspect || 0.7)));
    const rnd = rng(o.seed || 1);
    const right = new Uint8Array(cols * rows).fill(1), down = new Uint8Array(cols * rows).fill(1);   // walls
    const seen = new Uint8Array(cols * rows), stack = [0];
    seen[0] = 1;
    while (stack.length) {
      const c = stack[stack.length - 1], x = c % cols, y = (c - x) / cols, opts = [];
      if (x > 0 && !seen[c - 1]) opts.push(c - 1);
      if (x < cols - 1 && !seen[c + 1]) opts.push(c + 1);
      if (y > 0 && !seen[c - cols]) opts.push(c - cols);
      if (y < rows - 1 && !seen[c + cols]) opts.push(c + cols);
      if (!opts.length) { stack.pop(); continue; }
      const nx = opts[Math.floor(rnd() * opts.length)];
      if (nx === c + 1) right[c] = 0; else if (nx === c - 1) right[nx] = 0;
      else if (nx === c + cols) down[c] = 0; else down[nx] = 0;
      seen[nx] = 1; stack.push(nx);
    }
    const polys = [];
    polys.push([[1, 0], [cols, 0], [cols, rows - 1]]);            // outer wall, open at the two corners
    polys.push([[cols - 1, rows], [0, rows], [0, 1]]);
    for (let y = 0; y < rows - 1; y++) {                          // horizontal walls, merged into runs
      let start = -1;
      for (let x = 0; x <= cols; x++) {
        const wall = x < cols && down[y * cols + x];
        if (wall && start < 0) start = x;
        if (!wall && start >= 0) { polys.push([[start, y + 1], [x, y + 1]]); start = -1; }
      }
    }
    for (let x = 0; x < cols - 1; x++) {                          // vertical walls
      let start = -1;
      for (let y = 0; y <= rows; y++) {
        const wall = y < rows && right[y * cols + x];
        if (wall && start < 0) start = y;
        if (!wall && start >= 0) { polys.push([[x + 1, start], [x + 1, y]]); start = -1; }
      }
    }
    return { polys, w: cols, h: rows };
  }

  // -------------------------------------------------------------- truchet
  // Square tiles, each carrying two quarter circles, turned at random. The arcs
  // join up across tiles into wandering loops.
  function truchet(o) {
    const cols = Math.max(2, Math.min(40, Math.round(o.cols || 12)));
    const rows = Math.max(2, Math.round(cols * (o.aspect || 0.7)));
    const rnd = rng(o.seed || 1), polys = [];
    const arc = (cx, cy, a0) => { const p = []; for (let i = 0; i <= 8; i++) { const a = a0 + Math.PI / 2 * i / 8; p.push([cx + 0.5 * Math.cos(a), cy + 0.5 * Math.sin(a)]); } return p; };
    for (let y = 0; y < rows; y++) for (let x = 0; x < cols; x++) {
      if (rnd() < 0.5) { polys.push(arc(x, y, 0)); polys.push(arc(x + 1, y + 1, Math.PI)); }
      else { polys.push(arc(x + 1, y, Math.PI / 2)); polys.push(arc(x, y + 1, -Math.PI / 2)); }
    }
    return { polys, w: cols, h: rows };
  }

  // -------------------------------------------------------------- QR code
  // Byte mode, error correction level M, versions 1 to 6 (up to 106 bytes).
  // Returns the module grid; qr() below turns it into pen strokes.
  const QR_VERSIONS = [null, [16, 10, 1], [28, 16, 1], [44, 26, 1], [32, 18, 2], [43, 24, 2], [27, 16, 4]];   // data per block, ecc per block, blocks
  const QR_ALIGN = [null, [], [6, 18], [6, 22], [6, 26], [6, 30], [6, 34]];

  function gfMul(x, y) {
    let z = 0;
    for (let i = 7; i >= 0; i--) { z = (z << 1) ^ ((z >>> 7) * 0x11D); z ^= ((y >>> i) & 1) * x; }
    return z;
  }
  function rsDivisor(degree) {
    const r = new Array(degree).fill(0);
    r[degree - 1] = 1;
    let rootv = 1;
    for (let i = 0; i < degree; i++) {
      for (let j = 0; j < degree; j++) { r[j] = gfMul(r[j], rootv); if (j + 1 < degree) r[j] ^= r[j + 1]; }
      rootv = gfMul(rootv, 2);
    }
    return r;
  }
  function rsRemainder(data, divisor) {
    const r = divisor.map(() => 0);
    for (const b of data) {
      const factor = b ^ r.shift();
      r.push(0);
      divisor.forEach((c, i) => { r[i] ^= gfMul(c, factor); });
    }
    return r;
  }

  function qrMatrix(text) {
    const bytes = Array.from(new TextEncoder().encode(text));
    let ver = 0;
    for (let v = 1; v <= 6; v++) { const [d, , nb] = QR_VERSIONS[v]; if (bytes.length + 2 <= d * nb) { ver = v; break; } }
    if (!ver) throw new Error("that text is too long for a QR code here (106 characters at most)");
    const [perBlock, eccLen, blocks] = QR_VERSIONS[ver], capacity = perBlock * blocks;
    const bits = [];
    const put = (val, len) => { for (let i = len - 1; i >= 0; i--) bits.push((val >>> i) & 1); };
    put(4, 4); put(bytes.length, 8);
    for (const b of bytes) put(b, 8);
    put(0, Math.min(4, capacity * 8 - bits.length));
    while (bits.length % 8) bits.push(0);
    for (let pad = 0xEC; bits.length < capacity * 8; pad ^= 0xEC ^ 0x11) put(pad, 8);
    const data = [];
    for (let i = 0; i < bits.length; i += 8) data.push(bits.slice(i, i + 8).reduce((a, b) => a << 1 | b, 0));
    const div = rsDivisor(eccLen), blk = [], ecc = [];
    for (let b = 0; b < blocks; b++) { blk.push(data.slice(b * perBlock, (b + 1) * perBlock)); ecc.push(rsRemainder(blk[b], div)); }
    const all = [];
    for (let i = 0; i < perBlock; i++) for (let b = 0; b < blocks; b++) all.push(blk[b][i]);
    for (let i = 0; i < eccLen; i++) for (let b = 0; b < blocks; b++) all.push(ecc[b][i]);

    const size = ver * 4 + 17;
    const mod = [], fn = [];
    for (let y = 0; y < size; y++) { mod.push(new Array(size).fill(false)); fn.push(new Array(size).fill(false)); }
    const set = (x, y, dark) => { if (x >= 0 && y >= 0 && x < size && y < size) { mod[y][x] = dark; fn[y][x] = true; } };
    for (let i = 0; i < size; i++) { set(6, i, i % 2 === 0); set(i, 6, i % 2 === 0); }      // timing
    const finder = (cx, cy) => { for (let dy = -4; dy <= 4; dy++) for (let dx = -4; dx <= 4; dx++) { const d = Math.max(Math.abs(dx), Math.abs(dy)); set(cx + dx, cy + dy, d !== 2 && d !== 4); } };
    finder(3, 3); finder(size - 4, 3); finder(3, size - 4);
    const al = QR_ALIGN[ver];
    for (let i = 0; i < al.length; i++) for (let j = 0; j < al.length; j++) {
      if ((i === 0 && j === 0) || (i === 0 && j === al.length - 1) || (i === al.length - 1 && j === 0)) continue;
      for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) set(al[i] + dx, al[j] + dy, Math.max(Math.abs(dx), Math.abs(dy)) !== 1);
    }
    // format information: level M (00) and mask 0, protected by a BCH code
    const fdata = 0;
    let rem = fdata;
    for (let i = 0; i < 10; i++) rem = (rem << 1) ^ ((rem >>> 9) * 0x537);
    const fbits = ((fdata << 10) | rem) ^ 0x5412, fb = i => ((fbits >>> i) & 1) !== 0;
    for (let i = 0; i <= 5; i++) set(8, i, fb(i));
    set(8, 7, fb(6)); set(8, 8, fb(7)); set(7, 8, fb(8));
    for (let i = 9; i < 15; i++) set(14 - i, 8, fb(i));
    for (let i = 0; i < 8; i++) set(size - 1 - i, 8, fb(i));
    for (let i = 8; i < 15; i++) set(8, size - 15 + i, fb(i));
    set(8, size - 8, true);
    // data, in the zigzag from the bottom right, with mask 0 applied
    let k = 0;
    for (let rightc = size - 1; rightc >= 1; rightc -= 2) {
      if (rightc === 6) rightc = 5;
      for (let vert = 0; vert < size; vert++) for (let j = 0; j < 2; j++) {
        const x = rightc - j, upward = ((rightc + 1) & 2) === 0, y = upward ? size - 1 - vert : vert;
        if (fn[y][x]) continue;
        let dark = k < all.length * 8 && ((all[k >>> 3] >>> (7 - (k & 7))) & 1) !== 0;
        k++;
        if ((x + y) % 2 === 0) dark = !dark;
        mod[y][x] = dark;
      }
    }
    return mod;
  }

  // Each dark module is filled with a few pen lines; runs of dark modules share them.
  function qr(o) {
    const m = qrMatrix(o.text || "Doodlebed"), size = m.length, lines = Math.max(1, Math.min(8, Math.round(o.lines || 3)));
    const Q = 4, polys = [];                                      // quiet zone, in modules
    let flip = false;
    for (let y = 0; y < size; y++) for (let l = 0; l < lines; l++) {
      const yy = Q + y + (l + 0.5) / lines, row = [];
      let start = -1;
      for (let x = 0; x <= size; x++) {
        const dark = x < size && m[y][x];
        if (dark && start < 0) start = x;
        if (!dark && start >= 0) { row.push([[Q + start + 0.12, yy], [Q + x - 0.12, yy]]); start = -1; }
      }
      if (flip) { row.reverse(); row.forEach(s => s.reverse()); }
      flip = !flip;
      for (const s of row) polys.push(s);
    }
    return { polys, w: size + 2 * Q, h: size + 2 * Q, modules: m };
  }

  function boxed(polys) {
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (const p of polys) for (const [x, y] of p) { x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y); }
    return { polys: polys.map(p => p.map(([x, y]) => [x - x0, y - y0])), w: x1 - x0, h: y1 - y0 };
  }

  const api = { spirograph, harmonograph, maze, truchet, qr, qrMatrix };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.generators = api;
})(typeof globalThis !== "undefined" ? globalThis : this);
