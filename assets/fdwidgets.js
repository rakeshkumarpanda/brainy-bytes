/* ===== Forward Deployed Engineer animations: shared helpers.
   Every animation in this subject is a CW.trace (assets/clearwhy.js): a step by step trace on MLZ.trace with the
   clear-why panels (question card, rule strip, notepad, code line panel, takeaway bar). It starts empty, each press
   of Step adds one piece and explains it in plain words, Reset puts every value back, and the reader's own input
   changes the whole trace. The animations of each section are in assets/fdw-<part>.js (and fdw-<part>2.js).
   Everything runs on tiny made up data inside the page, so nothing is sent anywhere.

   FDZ helpers (z is the widget, every size in canvas pixels):
     FDZ.node(z, x, y, w, h, title, body, o)   a rounded box with a bold title and wrapped body text.
                                               o.on lights it, o.dim greys it, o.col tints it ('green', 'red', ...),
                                               o.tag puts a small pill in the top right corner
     FDZ.link(z, a, b, label, o)               an arrow from box a to box b ({x, y, w, h}), side to side or top to
                                               bottom, with an optional label on a small chip. o.col, o.dash
     FDZ.pill(z, x, y, text, col, o)           a pill label (GAZ.pill), returns its width
     FDZ.meter(z, x, y, w, label, v, max, o)   a labelled bar from 0 to max with the value written after it
     FDZ.banner(z, text, good)                 the result banner across the bottom (CYP.banner)
     FDZ.col(z, name)                          a theme colour by name: green red orange accent purple teal cv ink ink2
     FDZ.tint(z, name, a)                      a soft see-through version of a colour for fills
     FDZ.words(s)                              lower case words of a string, punctuation removed
     FDZ.esc                                   HTML escape for text placed in step messages ===== */
const FDZ = (() => {
  const { D } = MLZ;
  const col = (z, n) => (n && z.col[n]) || n || z.col.cv;
  const tint = (z, n, a = 0.18) => CYP.tint(z, n === 'accent' || n === 'cv' ? 'blue' : n === 'teal' ? 'green' : n, a);
  function node(z, x, y, w, h, title, body, o = {}) {
    const c = z.col;
    MLZ.rr(z.g, x, y, w, h, 10, { fill: o.col ? tint(z, o.col, o.on ? 0.3 : 0.16) : c.surf, stroke: o.on ? col(z, o.col || 'cv') : c.line, w: o.on ? 2.6 : 1.2, dash: o.dash });
    const tw = w - 16 - (o.tag ? MLZ.tw(z.g, o.tag, { s: 10.5, b: true }) + 22 : 0);
    D.text(z.g, title, x + 8, y + 18, { s: MLZ.fit(z.g, title, tw, 12.5, { b: true }), b: true, c: o.dim ? c.ink2 : c.ink });
    if (o.tag) GAZ.pill(z, x + w - MLZ.tw(z.g, o.tag, { s: 10.5, b: true }) - 22, y + 5, o.tag, col(z, o.tagCol || o.col || 'cv'), { s: 10.5 });
    if (body) MLZ.wrap(z.g, body, x + 8, y + 36, w - 16, { s: o.s || 11.5, c: o.dim ? c.ink2 : c.ink2, lh: (o.s || 11.5) + 3.5 });
    return { x, y, w, h };
  }
  function link(z, a, b, label, o = {}) {
    const c = col(z, o.col || 'ink2');
    let x1, y1, x2, y2;
    if (b.x >= a.x + a.w - 2) { x1 = a.x + a.w; y1 = a.y + a.h / 2; x2 = b.x; y2 = b.y + b.h / 2; }
    else if (b.x + b.w <= a.x + 2) { x1 = a.x; y1 = a.y + a.h / 2; x2 = b.x + b.w; y2 = b.y + b.h / 2; }
    else if (b.y >= a.y + a.h) { x1 = a.x + a.w / 2; y1 = a.y + a.h; x2 = b.x + b.w / 2; y2 = b.y; }
    else { x1 = a.x + a.w / 2; y1 = a.y; x2 = b.x + b.w / 2; y2 = b.y + b.h; }
    if (o.dash) D.line(z.g, x1, y1, x2, y2, c, o.w || 2, o.dash);
    D.arrow(z.g, x1, y1, x2, y2, c, o.w || 2);
    if (label) {
      const s = 10.5, w = MLZ.tw(z.g, label, { s, b: true }) + 12, mx = (x1 + x2) / 2, my = (y1 + y2) / 2;
      MLZ.rr(z.g, mx - w / 2, my - 9, w, 18, 6, { fill: z.col.surf, stroke: c, w: 1 });
      D.text(z.g, label, mx, my + 1, { a: 'center', bl: 'middle', s, b: true, c: z.col.ink });
    }
  }
  const pill = (z, x, y, text, c, o) => GAZ.pill(z, x, y, text, col(z, c), o);
  function meter(z, x, y, w, label, v, max, o = {}) {
    const c = z.col, lw = o.lw ?? 110, bw = w - lw - 54;
    D.text(z.g, label, x + lw - 6, y + 12, { a: 'right', s: MLZ.fit(z.g, label, lw - 8, 12), c: c.ink });
    MLZ.rr(z.g, x + lw, y + 2, bw, 14, 5, { fill: c.bg, stroke: c.line, w: 1 });
    const f = Math.max(0, Math.min(1, v / (max || 1)));
    if (f > 0) MLZ.rr(z.g, x + lw, y + 2, Math.max(6, bw * f), 14, 5, { fill: col(z, o.col || 'cv') });
    D.text(z.g, o.fmt ? o.fmt(v) : String(v), x + lw + bw + 6, y + 13, { s: 12, b: true, c: c.ink });
  }
  const banner = (z, text, good) => CYP.banner(z, z.H - 40, text, good);
  const words = s => String(s).toLowerCase().replace(/[^a-z0-9 ]+/g, ' ').split(/\s+/).filter(Boolean);
  return { node, link, pill, meter, banner, col, tint, words, esc: MLZ.esc };
})();
