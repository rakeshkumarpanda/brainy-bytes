/* ===== System Design animations: shared helpers.
   Every animation in this subject is a CW.trace (assets/clearwhy.js): a step by step trace on MLZ.trace with the
   clear-why panels (question card, rule strip, notepad, code line panel, takeaway bar). It starts empty, each press
   of Step adds one piece and explains it in plain words, Reset puts every value back, and the reader's own input
   changes the whole trace. The animations of each section are in assets/sdw-<part>.js (and sdw-<part>2.js), and
   they may use FDZ (assets/fdwidgets.js: node, link, pill, meter, banner, col, tint) as well as these helpers.

   SDZ helpers (z is the widget, every size in canvas pixels):
     SDZ.lanes(z, names, x0, x1, top, bottom, o)   columns for a sequence diagram: a title chip on top of each and a
                                                   dashed life line down to bottom. Returns the x of each lane
     SDZ.msg(z, xa, xb, y1, y2, label, o)          a message arrow from lane xa at y1 to lane xb at y2 with a label
                                                   on a chip in the middle. o.col, o.dash, o.lost (a red cross)
     SDZ.bar(z, x, y, w, h, frac, o)               a filled bar from 0 to frac (0..1). o.col, o.label inside
     SDZ.ms(v)       '0.5 ms', '120 ms', '1.4 s', '2.3 min'
     SDZ.num(v)      '950', '12.5 K', '3.1 M', '4.2 B'
     SDZ.bytes(v)    '512 B', '1.5 KB', '20 GB', '3.2 TB', '1.1 PB' (powers of 1,000)
     SDZ.dur(s)      seconds as '52.6 min', '8.8 h', '3.7 days'
     SDZ.r(v, d)     round to d decimals (1 when not given) ===== */
const SDZ = (() => {
  const { D } = MLZ;
  const r = (v, d = 1) => Math.round(v * 10 ** d) / 10 ** d;
  function lanes(z, names, x0, x1, top, bottom, o = {}) {
    const n = names.length, xs = names.map((_, i) => n === 1 ? (x0 + x1) / 2 : x0 + (x1 - x0) * i / (n - 1));
    names.forEach((t, i) => {
      const s = MLZ.fit(z.g, t, o.max || 120, 12, { b: true }), w = Math.min(o.max || 120, MLZ.tw(z.g, t, { s, b: true })) + 16;
      MLZ.rr(z.g, xs[i] - w / 2, top, w, 24, 8, { fill: z.col.surf, stroke: FDZ.col(z, o.col || 'cv'), w: 1.4 });
      D.text(z.g, t, xs[i], top + 13, { a: 'center', bl: 'middle', s, b: true, c: z.col.ink });
      D.line(z.g, xs[i], top + 26, xs[i], bottom, z.col.line, 1.2, [4, 4]);
    });
    return xs;
  }
  function msg(z, xa, xb, y1, y2, label, o = {}) {
    const c = FDZ.col(z, o.col || 'accent');
    if (o.lost) {
      const mx = (xa + xb) / 2, my = (y1 + y2) / 2;
      D.line(z.g, xa, y1, mx, my, c, 2, o.dash);
      D.line(z.g, mx - 6, my - 6, mx + 6, my + 6, z.col.red, 2.6); D.line(z.g, mx - 6, my + 6, mx + 6, my - 6, z.col.red, 2.6);
    } else {
      if (o.dash) D.line(z.g, xa, y1, xb, y2, c, 2, o.dash);
      D.arrow(z.g, xa, y1, xb, y2, c, 2);
    }
    if (label) {
      const s = 10.5, mx = (xa + xb) / 2, my = (y1 + y2) / 2 - (o.lost ? 14 : 0);
      const w = Math.min(Math.abs(xb - xa) - 10, MLZ.tw(z.g, label, { s, b: true }) + 12), fs = MLZ.fit(z.g, label, w - 10, s, { b: true });
      MLZ.rr(z.g, mx - w / 2, my - 9, w, 18, 6, { fill: z.col.surf, stroke: c, w: 1 });
      D.text(z.g, label, mx, my + 1, { a: 'center', bl: 'middle', s: fs, b: true, c: z.col.ink });
    }
  }
  function bar(z, x, y, w, h, frac, o = {}) {
    MLZ.rr(z.g, x, y, w, h, Math.min(5, h / 2), { fill: z.col.bg, stroke: z.col.line, w: 1 });
    const f = Math.max(0, Math.min(1, frac));
    if (f > 0) MLZ.rr(z.g, x, y, Math.max(4, w * f), h, Math.min(5, h / 2), { fill: FDZ.col(z, o.col || 'cv') });
    if (o.label) D.text(z.g, o.label, x + 6, y + h / 2 + 1, { bl: 'middle', s: MLZ.fit(z.g, o.label, w - 12, 11, { b: true }), b: true, c: z.col.ink });
  }
  const ms = v => v < 1 ? r(v, 2) + ' ms' : v < 1000 ? r(v, v < 10 ? 1 : 0) + ' ms' : v < 60000 ? r(v / 1000, 1) + ' s' : r(v / 60000, 1) + ' min';
  const num = v => { const a = Math.abs(v); return a >= 1e9 ? r(v / 1e9) + ' B' : a >= 1e6 ? r(v / 1e6) + ' M' : a >= 1e4 ? r(v / 1e3) + ' K' : String(r(v, a < 10 ? 2 : 0)); };
  const bytes = v => { const u = ['B', 'KB', 'MB', 'GB', 'TB', 'PB', 'EB']; let i = 0; while (v >= 1000 && i < u.length - 1) { v /= 1000; i++; } return r(v, v < 10 ? 1 : 0) + ' ' + u[i]; };
  const dur = s => s < 60 ? r(s) + ' s' : s < 3600 ? r(s / 60) + ' min' : s < 86400 * 2 ? r(s / 3600) + ' h' : r(s / 86400) + ' days';
  return { lanes, msg, bar, ms, num, bytes, dur, r };
})();
