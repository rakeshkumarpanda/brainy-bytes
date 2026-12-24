/* ===== Computer Vision animations added in the Dec 2026 gap round (cvwidgets-deep). Framework: assets/cvviz.js. ===== */
(() => {
  const { def, D, f, clamp } = CVZ;

  /* ---------- small helpers shared by the animations in this file ---------- */
  const T = (g, s, x, y, o) => D.text(g, s, x, y, o);
  const mono = (g, s, x, y, c, o = {}) => D.text(g, s, x, y, { mono: true, s: o.s || 11.5, c, b: o.b, a: o.a });
  const IOU = (a, b) => { /* boxes as [x, y, w, h] */
    const x1 = Math.max(a[0], b[0]), y1 = Math.max(a[1], b[1]), x2 = Math.min(a[0] + a[2], b[0] + b[2]), y2 = Math.min(a[1] + a[3], b[1] + b[3]);
    const i = Math.max(0, x2 - x1) * Math.max(0, y2 - y1);
    return i / (a[2] * a[3] + b[2] * b[3] - i || 1);
  };
  const perms = n => { const out = []; const go = (a, used) => { if (a.length === n) { out.push(a.slice()); return; } for (let i = 0; i < n; i++) if (!used[i]) { used[i] = 1; a.push(i); go(a, used); a.pop(); used[i] = 0; } }; go([], []); return out; };
  const softmax = (v, t = 1) => { const m = Math.max(...v.map(x => x / t)); const e = v.map(x => Math.exp(x / t - m)); const s = e.reduce((a, b) => a + b, 0); return e.map(x => x / s); };
  const nums = (s, n, dflt) => { const a = String(s).trim().split(/[\s,]+/).map(Number).filter(x => isFinite(x)); return a.length >= n ? a.slice(0, n) : dflt; };

  /* ================================================================ Chapter 4.2: object tracking */
  const TRK = [
    { id: 1, b: [20, 50, 40, 86], vx: 1.0, vy: 0.1, c: 'cv' },
    { id: 2, b: [112, 64, 40, 86], vx: 0.45, vy: -0.05, c: 'orange' },
    { id: 3, b: [200, 40, 34, 76], vx: -0.7, vy: 0.15, c: 'purple' }
  ];
  def('trkiou', {
    title: 'Tracking by detection: match by overlap',
    sub: 'Frame t has three tracks with IDs. Frame t + 1 brings four new detection boxes. Work out the IoU of every pair, then match the best pairs first.',
    W: 560, H: 290,
    params: [
      { k: 'mv', label: 'How far people move per frame (pixels)', type: 'range', min: 0, max: 50, v: 14 },
      { k: 'thr', label: 'Lowest IoU that counts as a match', type: 'range', min: 0.05, max: 0.8, step: 0.05, v: 0.3 },
      { k: 'pred', label: 'Move each track box forward first (Kalman predict)', type: 'check', v: false }
    ],
    tips: [
      { t: 'Press Play with slow movement. Every track finds its own person and the fourth box starts a new ID.', set: { mv: 14, thr: 0.3, pred: false }, play: true },
      { t: 'Set movement to 40. The fast walker no longer overlaps his old box enough, so he gets a new ID. That is an ID switch.', set: { mv: 40, pred: false }, play: true },
      { t: 'Keep movement at 40 and tick the predict box. The track boxes move forward first, the overlap returns and the IDs stay right.', set: { mv: 40, pred: true }, play: true },
      { t: 'Raise the threshold to 0.7. Even small shifts now fail, and tracks keep breaking.', set: { mv: 14, thr: 0.7, pred: false }, play: true }
    ],
    startAtZero: true,
    work(p) {
      const s = p.mv;
      const tr = TRK.map(t => ({ ...t, pb: p.pred ? [t.b[0] + t.vx * s * 0.95, t.b[1] + t.vy * s, t.b[2], t.b[3]] : t.b }));
      const det = TRK.map((t, i) => ({ n: 'ABC'[i], b: [t.b[0] + t.vx * s + (i - 1) * 2, t.b[1] + t.vy * s + 2, t.b[2] + 2, t.b[3] - 2] }));
      det.push({ n: 'D', b: [200, 150, 30, 64] });
      const M = tr.map(t => det.map(d => IOU(t.pb, d.b)));
      const pairs = [];
      M.forEach((r, i) => r.forEach((v, j) => pairs.push([v, i, j])));
      pairs.sort((a, b) => b[0] - a[0]);
      const ut = new Set(), ud = new Set(), acc = [];
      pairs.forEach(([v, i, j]) => { if (v >= p.thr && !ut.has(i) && !ud.has(j)) { ut.add(i); ud.add(j); acc.push([i, j, v]); } });
      return { tr, det, M, acc };
    },
    steps(z) { return 3 + this.work(z.p).acc.length; },
    speed: () => 900,
    draw(z) {
      const { g, p, step } = z;
      const { tr, det, M, acc } = this.work(p);
      const X = 8, Y = 22, S = 1;
      D.rect(g, X, Y, 286, 230, { fill: z.col.bg, stroke: z.col.line });
      T(g, 'Scene', X, 14, { b: true, s: 12, c: z.col.ink });
      const nm = Math.max(0, step - 2), shown = acc.slice(0, Math.min(nm, acc.length));
      const finalStep = step >= 3 + acc.length;
      tr.forEach((t, i) => {
        const col = z.col[t.c];
        if (step >= 0) D.rect(g, X + t.b[0] * S, Y + t.b[1] * S, t.b[2], t.b[3], { stroke: col, w: 1.5, dash: [5, 3] });
        if (p.pred && step >= 1) D.rect(g, X + t.pb[0], Y + t.pb[1], t.pb[2], t.pb[3], { stroke: col, w: 1, dash: [2, 3] });
      });
      if (step >= 1) det.forEach((d, j) => {
        const m = shown.find(a => a[1] === j);
        const col = m ? z.col[tr[m[0]].c] : finalStep ? z.col.green : z.col.ink;
        D.rect(g, X + d.b[0], Y + d.b[1], d.b[2], d.b[3], { stroke: col, w: m ? 3 : 2 });
        T(g, d.n + (m ? ' = T' + tr[m[0]].id : finalStep ? ' new T' + (4 + det.filter((e, k) => k < j && !acc.some(a => a[1] === k)).length) : ''), X + d.b[0] + 2, Y + d.b[1] + d.b[3] - 5, { s: 10.5, b: true, c: col });
      });
      tr.forEach(t => T(g, 'T' + t.id, X + t.b[0], Y + t.b[1] - 4, { s: 11, b: true, c: z.col[t.c] }));
      T(g, 'dashed: tracks at t, solid: detections at t + 1', X, Y + 246, { s: 10.5, c: z.col.ink2 });
      const MX = 312, MY = 30;
      T(g, 'IoU table (rows tracks, columns boxes)', MX, 14, { b: true, s: 11.5, c: z.col.ink });
      if (step >= 2) {
        det.forEach((d, j) => mono(g, d.n, MX + 52 + j * 52, MY + 6, z.col.ink, { b: true, a: 'center' }));
        M.forEach((r, i) => {
          mono(g, 'T' + tr[i].id, MX, MY + 30 + i * 26, z.col[tr[i].c], { b: true });
          r.forEach((v, j) => {
            const on = shown.some(a => a[0] === i && a[1] === j);
            if (on) D.rect(g, MX + 30 + j * 52, MY + 15 + i * 26, 44, 21, { fill: z.col.hl || 'rgba(255,200,0,.3)' });
            mono(g, v.toFixed(2), MX + 52 + j * 52, MY + 30 + i * 26, v >= p.thr ? z.col.ink : z.col.ink2, { b: on, a: 'center' });
          });
        });
      }
      const LY = MY + 120;
      shown.forEach(([i, j, v], k) => mono(g, `match ${k + 1}: T${tr[i].id} and ${det[j].n}, IoU ${v.toFixed(2)}`, MX, LY + k * 18, z.col[tr[i].c], { s: 11 }));
      if (finalStep) {
        const lost = tr.filter((t, i) => !acc.some(a => a[0] === i)).map(t => 'T' + t.id);
        mono(g, `lost this frame: ${lost.join(', ') || 'none'}`, MX, LY + acc.length * 18 + 8, z.col.red, { s: 11 });
      }
      let msg;
      if (step === 0) msg = 'These are the three tracks from frame t. Each one has an ID that must stay the same.';
      else if (step === 1) msg = 'The detector runs on frame t + 1. It gives four boxes but knows nothing about IDs.';
      else if (step === 2) msg = 'Every track is compared with every box. Grey numbers are below the threshold and can never match.';
      else if (!finalStep) { const [i, j, v] = shown[shown.length - 1]; msg = `The highest IoU still free is T${tr[i].id} with ${det[j].n} at ${v.toFixed(2)}. They are matched, so both leave the table.`; }
      else { const nNew = det.length - acc.length; msg = `Matching is done. ${acc.length} boxes kept their IDs and ${nNew} box${nNew === 1 ? '' : 'es'} start a new track.`; }
      return `<b>${msg}</b><br>IoU = overlap ÷ union. A match needs IoU of at least ${f(p.thr, 2)}. ${p.pred ? 'Each track box was first moved by its own speed, like a Kalman predict step.' : 'Track boxes stay where they were at frame t.'}`;
    }
  });

  def('kalman1d', {
    title: 'A 1D Kalman filter: predict, then update',
    sub: 'A ball rolls along a line at about 2 units per frame. The camera gives a noisy position each frame. The filter guesses ahead, then mixes in the measurement using the gain K.',
    W: 560, H: 298,
    params: [
      { k: 'R', label: 'Measurement noise R the filter assumes', type: 'range', min: 0.2, max: 20, step: 0.2, v: 4 },
      { k: 'Q', label: 'Process noise Q (how much the motion can surprise)', type: 'range', min: 0, max: 5, step: 0.1, v: 0.5 },
      { k: 'noise', label: 'Real camera noise (standard deviation)', type: 'range', min: 0, max: 5, step: 0.5, v: 2 },
      { k: 'miss', label: 'Ball hidden in frames 6 to 8 (no measurement)', type: 'check', v: false }
    ],
    tips: [
      { t: 'Press Play. Each frame has two steps. The band grows at predict and shrinks at update.', set: { R: 4, Q: 0.5, noise: 2, miss: false }, play: true },
      { t: 'Set R to 0.2. The filter trusts the camera almost fully, so the estimate jumps with every noisy dot.', set: { R: 0.2, Q: 0.5 }, play: true },
      { t: 'Set R to 20 and Q to 0. The filter trusts its own motion model, so the line is smooth but slow to correct.', set: { R: 20, Q: 0 }, play: true },
      { t: 'Hide the ball in frames 6 to 8. The filter keeps predicting and the band widens, just like a tracker during an occlusion.', set: { miss: true, R: 4, Q: 0.5 }, play: true }
    ],
    startAtZero: true,
    steps: () => 24,
    speed: () => 600,
    run(p) {
      const r = CVZ.rng(5), F = 12, v = 2;
      const truth = [], meas = [];
      for (let t = 0; t < F; t++) { truth.push(1 + v * (t + 1)); meas.push(p.miss && t >= 5 && t <= 7 ? null : truth[t] + CVZ.gauss(r) * p.noise); }
      let x = 0, P = 4;
      const rec = [];
      for (let t = 0; t < F; t++) {
        const xp = x + v, Pp = P + p.Q;
        const z = meas[t];
        let K = 0, xn = xp, Pn = Pp;
        if (z !== null) { K = Pp / (Pp + p.R); xn = xp + K * (z - xp); Pn = (1 - K) * Pp; }
        rec.push({ xp, Pp, z, K, xn, Pn, x0: x, P0: P });
        x = xn; P = Pn;
      }
      return { truth, meas, rec };
    },
    draw(z) {
      const { g, p, step } = z;
      const { truth, meas, rec } = this.run(p);
      const m = D.axes(g, z, [50, 14, 290, 220], [0, 12], [-2, 28], { nx: 6, ny: 3, xl: 'frame', yl: 'position', fx: v => Math.round(v), fy: v => Math.round(v) });
      D.curve(g, t => 1 + 2 * t, [0, 12], m, z.col.ink2, 1.2, 50, [4, 4]);
      const t = Math.floor((step - 1) / 2), half = step === 0 ? -1 : (step - 1) % 2;
      const pts = [[0, 0, 4]];
      for (let k = 0; k <= t && k < 12; k++) {
        const R = rec[k];
        if (k < t || half === 1) pts.push([k + 1, R.xn, R.Pn]); else pts.push([k + 1, R.xp, R.Pp]);
      }
      g.save(); g.fillStyle = z.col.cv; g.globalAlpha = 0.15; g.beginPath();
      pts.forEach(([a, x, P], i) => { const y = m.sy(x + Math.sqrt(P)); if (i) g.lineTo(m.sx(a), y); else g.moveTo(m.sx(a), y); });
      pts.slice().reverse().forEach(([a, x, P]) => g.lineTo(m.sx(a), m.sy(x - Math.sqrt(P))));
      g.closePath(); g.fill(); g.restore();
      g.save(); g.strokeStyle = z.col.cv; g.lineWidth = 2.2; g.beginPath(); pts.forEach(([a, x], i) => i ? g.lineTo(m.sx(a), m.sy(x)) : g.moveTo(m.sx(a), m.sy(x))); g.stroke(); g.restore();
      meas.forEach((v, k) => { if (v !== null && (k < t || (k === t && half === 1))) D.circle(g, m.sx(k + 1), m.sy(clamp(v, -2, 28)), 4, { fill: z.col.orange }); });
      if (t >= 0 && t < 12) D.circle(g, m.sx(t + 1), m.sy(pts[pts.length - 1][1]), 5, { stroke: z.col.red, w: 2 });
      T(g, 'dashed: truth, dots: camera, blue: estimate ± √P', 50, 290, { s: 10.5, c: z.col.ink2 });
      const RX = 356;
      T(g, 'This frame', RX, 22, { b: true, s: 12, c: z.col.ink });
      let msg = 'Press Play. The filter starts at position 0 with variance P = 4.';
      if (step > 0) {
        const R = rec[t];
        const rows = [`frame ${t + 1}`, `x⁻ = ${f(R.x0, 2)} + 2 = ${f(R.xp, 2)}`, `P⁻ = ${f(R.P0, 2)} + Q = ${f(R.Pp, 2)}`];
        if (half === 1) {
          if (R.z === null) rows.push('no measurement', 'keep x = x⁻, P = P⁻');
          else rows.push(`z = ${f(R.z, 2)}`, `K = P⁻ ÷ (P⁻ + R) = ${f(R.K, 3)}`, `x = x⁻ + K(z − x⁻) = ${f(R.xn, 2)}`, `P = (1 − K) P⁻ = ${f(R.Pn, 2)}`);
        }
        rows.forEach((s, i) => mono(g, s, RX, 46 + i * 22, i === 0 ? z.col.ink : i < 3 ? z.col.cv : z.col.orange, { s: 10.5, b: i === 0 }));
        if (half === 0) msg = `Predict for frame ${t + 1}. The ball should be 2 further on, and the uncertainty grows by Q.`;
        else if (R.z === null) msg = `Frame ${t + 1} has no measurement. The filter can only trust its prediction, so P stays large.`;
        else msg = `Update for frame ${t + 1}. The gain K = ${f(R.K, 2)} decides how far the estimate moves toward the measurement.`;
      }
      return `<b>${msg}</b><br>K near 1 means trust the camera. K near 0 means trust the motion model. P is the variance, so √P is the width of the band.`;
    }
  });

  def('trkassign', {
    title: 'Greedy matching against the Hungarian answer',
    sub: 'Rows are tracks, columns are new boxes, and each number is a cost (1 − IoU). Each track gets exactly one box. Greedy takes the cheapest pair first. The Hungarian method finds the lowest total.',
    W: 560, H: 250,
    params: [
      { k: 'cost', label: 'Cost table (3 rows of 3 numbers)', type: 'area', v: '0.10 0.20 0.90\n0.15 0.90 0.90\n0.90 0.90 0.30' }
    ],
    tips: [
      { t: 'Press Play. Greedy grabs 0.10 first and is then forced into a 0.90 pair. Its total is 1.30. The best total is 0.65.', play: true },
      { t: 'Try an easy table where the cheap pairs do not clash. Greedy and Hungarian now agree.', set: { cost: '0.1 0.8 0.9\n0.7 0.2 0.9\n0.9 0.8 0.3' }, play: true },
      { t: 'Make two tracks want the same box: 0.1 0.5 0.9, 0.2 0.9 0.9, 0.9 0.9 0.1. Watch which one greedy lets down.', set: { cost: '0.1 0.5 0.9\n0.2 0.9 0.9\n0.9 0.9 0.1' }, play: true }
    ],
    startAtZero: true,
    steps: () => 5,
    speed: () => 1000,
    grid(p) { const g = CVZ.parseGrid(p.cost); return g.length === 3 && g.every(r => r.length === 3 && r.every(isFinite)) ? g : [[0.1, 0.2, 0.9], [0.15, 0.9, 0.9], [0.9, 0.9, 0.3]]; },
    draw(z) {
      const { g, p, step } = z;
      const C = this.grid(p);
      const pairs = [];
      C.forEach((r, i) => r.forEach((v, j) => pairs.push([v, i, j])));
      pairs.sort((a, b) => a[0] - b[0]);
      const ur = new Set(), uc = new Set(), gr = [];
      pairs.forEach(([v, i, j]) => { if (!ur.has(i) && !uc.has(j)) { ur.add(i); uc.add(j); gr.push([i, j, v]); } });
      let best = null;
      perms(3).forEach(pm => { const s = pm.reduce((a, j, i) => a + C[i][j], 0); if (!best || s < best.s - 1e-12) best = { s, pm }; });
      const gs = gr.reduce((a, x) => a + x[2], 0);
      const draw1 = (X, title, chosen, total, col) => {
        T(g, title, X, 18, { b: true, s: 12, c: z.col.ink });
        ['box A', 'box B', 'box C'].forEach((s, j) => mono(g, s, X + 74 + j * 62, 42, z.col.ink2, { a: 'center', s: 11 }));
        C.forEach((r, i) => {
          mono(g, 'T' + (i + 1), X, 70 + i * 34, z.col.ink, { b: true });
          r.forEach((v, j) => {
            const on = chosen.some(c => c[0] === i && c[1] === j);
            D.rect(g, X + 48 + j * 62, 52 + i * 34, 54, 26, { fill: on ? col : z.col.surf, stroke: z.col.line });
            mono(g, f(v, 2), X + 75 + j * 62, 70 + i * 34, on ? '#fff' : z.col.ink, { a: 'center', b: on });
          });
        });
        if (total !== null) mono(g, 'total cost = ' + f(total, 2), X, 176, col, { b: true, s: 12 });
      };
      const gShow = gr.slice(0, Math.min(step, 3));
      draw1(10, 'Greedy (cheapest pair first)', gShow, step >= 4 ? gs : null, z.col.orange);
      const opt = step >= 5 ? best.pm.map((j, i) => [i, j]) : [];
      draw1(290, 'Hungarian (lowest total)', opt, step >= 5 ? best.s : null, z.col.cv);
      if (step >= 5) T(g, gs > best.s + 1e-9 ? `Greedy pays ${f(gs - best.s, 2)} more than needed.` : 'Here greedy happens to find the best total too.', 10, 214, { s: 12, b: true, c: z.col.ink });
      let msg;
      if (step === 0) msg = 'Each track must get one box, and each box one track. Press Play to let greedy choose.';
      else if (step <= 3) { const [i, j, v] = gr[step - 1]; msg = `Greedy pick ${step}: T${i + 1} takes box ${'ABC'[j]} at cost ${f(v, 2)}, the cheapest pair still free.`; }
      else if (step === 4) msg = `Greedy is done with a total cost of ${f(gs, 2)}. It never goes back to change an early choice.`;
      else msg = `The Hungarian method checks the whole table and reaches ${f(best.s, 2)}. It gives T1 box ${'ABC'[best.pm[0]]}, T2 box ${'ABC'[best.pm[1]]} and T3 box ${'ABC'[best.pm[2]]}.`;
      return `<b>${msg}</b><br>With 3 tracks there are 3! = 6 ways to pair them, so we can check them all. With 50 tracks there are far too many, and the Hungarian method solves it in about n<sup>3</sup> steps.`;
    }
  });

  def('bytetrack', {
    title: 'Keeping low score boxes: SORT style against ByteTrack',
    sub: 'Person 1 walks behind a pillar, so the detector gets less sure of them. A shadow also gives a weak false box. Compare a tracker that drops weak boxes with ByteTrack, which gives them a second chance.',
    W: 560, H: 290,
    params: [
      { k: 'mode', label: 'Tracker', type: 'select', v: 'byte', opts: [['sort', 'Only high score boxes (SORT style)'], ['byte', 'ByteTrack (second round for low boxes)']] },
      { k: 'hi', label: 'High score threshold', type: 'range', min: 0.3, max: 0.9, step: 0.05, v: 0.6 },
      { k: 'lo', label: 'Low score threshold (ByteTrack)', type: 'range', min: 0.05, max: 0.5, step: 0.05, v: 0.1, show: p => p.mode === 'byte' },
      { k: 'buf', label: 'Frames a lost track is kept', type: 'range', min: 0, max: 4, v: 1 }
    ],
    tips: [
      { t: 'Play the SORT style tracker. Person 1 fades below 0.6, the track is deleted, and they come back as a new ID. One ID switch.', set: { mode: 'sort', hi: 0.6, buf: 1 }, play: true },
      { t: 'Play ByteTrack with the same values. The weak boxes are matched in the second round and person 1 keeps ID 1.', set: { mode: 'byte', hi: 0.6, lo: 0.1, buf: 1 }, play: true },
      { t: 'In ByteTrack the shadow box at score 0.2 never becomes a track, because low boxes can only join old tracks.', set: { mode: 'byte' }, play: true },
      { t: 'SORT style with a buffer of 4 frames. The track survives the gap by waiting. The cost is slower clean up of tracks that really left.', set: { mode: 'sort', buf: 4 }, play: true }
    ],
    startAtZero: true,
    steps: () => 6,
    speed: () => 1100,
    sim(p) {
      const S1 = [0.92, 0.55, 0.32, 0.25, 0.5, 0.9], S2 = [0.88, 0.86, 0.9, 0.87, 0.89, 0.9];
      const frames = [];
      let tracks = [], nextId = 1, sw = 0;
      for (let t = 0; t < 6; t++) {
        const dets = [
          { who: 1, b: [30 + 22 * t, 34, 34, 80], s: S1[t] },
          { who: 2, b: [200 - 12 * t, 118, 34, 80], s: S2[t] }
        ];
        if (t === 2 || t === 3) dets.push({ who: 0, b: [236, 40, 44, 22], s: 0.2 });
        const log = [];
        const hi = dets.filter(d => d.s >= p.hi), low = dets.filter(d => d.s < p.hi && d.s >= p.lo);
        const matchSet = (ds, ts) => { const pr = []; ts.forEach(tr => ds.forEach(d => { const v = IOU(tr.pb, d.b); if (v >= 0.2) pr.push([v, tr, d]); })); pr.sort((a, b) => b[0] - a[0]); const ut = new Set(), ud = new Set(), out = []; pr.forEach(([v, tr, d]) => { if (!ut.has(tr) && !ud.has(d)) { ut.add(tr); ud.add(d); out.push([tr, d]); } }); return out; };
        tracks.forEach(tr => { tr.pb = [tr.b[0] + tr.vx, tr.b[1], tr.b[2], tr.b[3]]; });
        const m1 = matchSet(hi, tracks);
        m1.forEach(([tr, d]) => { tr.vx = d.b[0] - tr.b[0]; tr.b = d.b; tr.miss = 0; d.id = tr.id; d.round = 1; });
        let m2 = [];
        if (p.mode === 'byte') {
          const left = tracks.filter(tr => !m1.some(m => m[0] === tr));
          m2 = matchSet(low, left);
          m2.forEach(([tr, d]) => { tr.vx = d.b[0] - tr.b[0]; tr.b = d.b; tr.miss = 0; d.id = tr.id; d.round = 2; });
        }
        tracks.forEach(tr => { if (!m1.some(m => m[0] === tr) && !m2.some(m => m[0] === tr)) { tr.miss = (tr.miss || 0) + 1; tr.b = tr.pb; } });
        const gone = tracks.filter(tr => tr.miss > p.buf);
        gone.forEach(tr => log.push(`ID ${tr.id} deleted after ${tr.miss} missed frame${tr.miss > 1 ? 's' : ''}`));
        tracks = tracks.filter(tr => tr.miss <= p.buf);
        hi.filter(d => d.id === undefined).forEach(d => {
          const tr = { id: nextId++, b: d.b, vx: 0, miss: 0, who: d.who };
          if (d.who && frames.some(fr => fr.dets.some(e => e.who === d.who && e.id !== undefined && e.id !== tr.id))) { sw++; log.push(`person ${d.who} back as new ID ${tr.id}: switch`); }
          else log.push(`new track ID ${tr.id}`);
          d.id = tr.id; tracks.push(tr);
        });
        frames.push({ dets, log, lostIds: tracks.filter(tr => tr.miss > 0).map(tr => tr.id), sw });
      }
      return frames;
    },
    draw(z) {
      const { g, p, step } = z;
      const frames = this.sim(p);
      const X = 8, Y = 24;
      D.rect(g, X, Y, 300, 220, { fill: z.col.bg, stroke: z.col.line });
      D.rect(g, X + 92, Y + 30, 26, 190, { fill: z.col.line });
      T(g, 'pillar', X + 105, Y + 214, { s: 10.5, a: 'center', c: z.col.ink2 });
      const k = Math.max(0, step - 1);
      const fr = frames[k];
      const pal = id => [z.col.cv, z.col.orange, z.col.green, z.col.purple, z.col.pink, z.col.teal][(id - 1) % 6];
      if (step > 0) fr.dets.forEach(d => {
        const col = d.id ? pal(d.id) : z.col.ink2;
        D.rect(g, X + d.b[0], Y + d.b[1], d.b[2], d.b[3], { stroke: col, w: d.id ? 2.5 : 1.2, dash: d.id ? null : [3, 3] });
        T(g, d.s.toFixed(2), X + d.b[0] + 2, Y + d.b[1] + d.b[3] + 13, { s: 10.5, mono: true, c: col });
        if (d.id) T(g, 'ID ' + d.id, X + d.b[0] + 2, Y + d.b[1] - 4, { s: 11, b: true, c: col });
      });
      T(g, step > 0 ? `Frame ${k + 1} of 6` : 'Frame 0', X, 16, { b: true, s: 12, c: z.col.ink });
      const RX = 322;
      T(g, 'What the tracker did', RX, 16, { b: true, s: 12, c: z.col.ink });
      let y = 40;
      if (step > 0) {
        fr.dets.forEach(d => {
          const what = d.id ? (d.round === 2 ? `round 2 match, ID ${d.id}` : d.round === 1 ? `round 1 match, ID ${d.id}` : `starts ID ${d.id}`) : (d.s < (p.mode === 'byte' ? p.lo : p.hi) ? 'too low, dropped' : 'no track, dropped');
          mono(g, `${d.who ? 'person ' + d.who : 'shadow  '} ${d.s.toFixed(2)}  ${what}`, RX, y, d.id ? pal(d.id) : z.col.ink2, { s: 10.5 }); y += 18;
        });
        fr.log.forEach(s => { mono(g, s, RX, y, s.includes('switch') ? z.col.red : z.col.ink, { s: 10.5, b: s.includes('switch') }); y += 18; });
        if (fr.lostIds.length) { mono(g, `waiting (lost): ID ${fr.lostIds.join(', ')}`, RX, y, z.col.ink2, { s: 10.5 }); y += 18; }
        mono(g, `ID switches so far: ${fr.sw}`, RX, 236, fr.sw ? z.col.red : z.col.green, { b: true, s: 11.5 });
      }
      let msg = 'Press Play to run six frames. Boxes at or above the high threshold are matched first.';
      if (step > 0) {
        const p1 = fr.dets.find(d => d.who === 1);
        if (k === 0) msg = 'Frame 1: both people have strong boxes, so each one starts a new track, ID 1 and ID 2.';
        else if (p1.round === 2) msg = `Frame ${k + 1}: person 1 scores only ${f(p1.s, 2)}, but ByteTrack matches the weak box to the waiting track in round 2.`;
        else if (!p1.id) msg = `Frame ${k + 1}: person 1 scores ${f(p1.s, 2)}, below the high threshold, so this tracker ignores the box.`;
        else if (fr.log.some(s => s.includes('switch'))) msg = `Frame ${k + 1}: person 1 is clear again but the old track was deleted, so a new ID starts.`;
        else msg = `Frame ${k + 1}: both people have strong boxes and keep their IDs through round 1.`;
      }
      return `<b>${msg}</b><br>${p.mode === 'byte' ? 'ByteTrack: match high boxes first, then try the low boxes on the tracks that are still unmatched. Low boxes never start a new track, so noise stays out.' : 'This tracker throws away every box below the high threshold before matching, so a fading person looks like a person who left.'}`;
    }
  });
})();
