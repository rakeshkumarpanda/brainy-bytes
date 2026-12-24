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
  /* ================================================================ Chapter 5.2: training in practice */
  def('backprop', {
    title: 'Backpropagation on a tiny network',
    sub: 'x goes in, h = ReLU(w1 · x), y = w2 · h, and the loss is L = (y − t)². The forward pass fills in the values. The backward pass sends the blame (the gradients) back, one chain rule step at a time.',
    W: 560, H: 250,
    params: [
      { k: 'x', label: 'Input x', type: 'range', min: -3, max: 3, step: 0.5, v: 2 },
      { k: 'w1', label: 'Weight w1', type: 'range', min: -2, max: 2, step: 0.1, v: 0.5 },
      { k: 'w2', label: 'Weight w2', type: 'range', min: -4, max: 4, step: 0.1, v: 3 },
      { k: 't', label: 'Target t (the right answer)', type: 'range', min: -3, max: 3, step: 0.5, v: 1 },
      { k: 'lr', label: 'Learning rate', type: 'range', min: 0.005, max: 0.1, step: 0.005, v: 0.01 }
    ],
    tips: [
      { t: 'Press Play with the lesson numbers. The gradient of w1 is 24, the largest, because its effect passes through w2 = 3 and x = 2.', set: { x: 2, w1: 0.5, w2: 3, t: 1, lr: 0.01 }, play: true },
      { t: 'Make w1 negative, for example −0.5. ReLU outputs 0, its slope is 0, and w1 gets no gradient at all. This is a dead ReLU.', set: { w1: -0.5 }, play: true },
      { t: 'Set the learning rate to 0.1. The step is so big that the new loss is larger than the old one. The update overshot.', set: { x: 2, w1: 0.5, w2: 3, t: 1, lr: 0.1 }, play: true }
    ],
    startAtZero: true,
    steps: () => 8,
    speed: () => 1000,
    calc(p) {
      const a = p.w1 * p.x, h = Math.max(0, a), y = p.w2 * h, L = (y - p.t) ** 2;
      const dy = 2 * (y - p.t), dw2 = dy * h, dh = dy * p.w2, rs = a > 0 ? 1 : 0, dw1 = dh * rs * p.x;
      const n1 = p.w1 - p.lr * dw1, n2 = p.w2 - p.lr * dw2;
      const h2 = Math.max(0, n1 * p.x), y2 = n2 * h2, L2 = (y2 - p.t) ** 2;
      return { a, h, y, L, dy, dw2, dh, rs, dw1, n1, n2, L2 };
    },
    draw(z) {
      const { g, p, step } = z;
      const c = this.calc(p);
      const nodes = [['x', 40, p.x, 0], ['h', 200, c.h, 1], ['y', 360, c.y, 2], ['L', 500, c.L, 3]];
      const Y = 90;
      D.arrow(g, 62, Y, 176, Y, z.col.ink2, 2); D.arrow(g, 222, Y, 336, Y, z.col.ink2, 2); D.arrow(g, 382, Y, 476, Y, z.col.ink2, 2);
      T(g, '× w1 = ' + f(p.w1, 2) + ', ReLU', 119, Y - 12, { a: 'center', s: 11.5, c: z.col.ink2 });
      T(g, '× w2 = ' + f(p.w2, 2), 279, Y - 12, { a: 'center', s: 11.5, c: z.col.ink2 });
      T(g, '(y − ' + f(p.t, 2) + ')²', 429, Y - 12, { a: 'center', s: 11.5, c: z.col.ink2 });
      nodes.forEach(([n, x, v, k]) => {
        const on = k === 0 || step >= k;
        D.circle(g, x, Y, 22, { fill: on ? z.col.cv : z.col.surf, stroke: z.col.cv, w: 2 });
        T(g, n, x, Y + 5, { a: 'center', b: true, s: 15, c: on ? '#fff' : z.col.cv });
        if (on) mono(g, f(v, 3), x, Y + 42, z.col.ink, { a: 'center', b: true });
      });
      const back = [[4, 500, 'dL/dy = 2(y − t) = ' + f(c.dy, 3)], [5, 360, 'dL/dw2 = dL/dy × h = ' + f(c.dw2, 3)], [6, 280, 'dL/dh = dL/dy × w2 = ' + f(c.dh, 3)], [7, 120, 'dL/dw1 = dL/dh × ReLU\u2032 × x = ' + f(c.dw1, 3)]];
      back.forEach(([k, x, s], i) => { if (step >= k) { mono(g, s, 20, 162 + i * 18, z.col.red, { s: 11.5, b: step === k }); } });
      if (step >= 4) D.arrow(g, 476, Y + 28, 382, Y + 28, z.col.red, 2);
      if (step >= 6) D.arrow(g, 336, Y + 28, 222, Y + 28, z.col.red, 2);
      if (step >= 7) D.arrow(g, 176, Y + 28, 62, Y + 28, z.col.red, 2);
      if (step >= 8) mono(g, `new w1 = ${f(c.n1, 3)}, new w2 = ${f(c.n2, 3)}, new loss = ${f(c.L2, 3)}`, 20, 240, c.L2 < c.L ? z.col.green : z.col.red, { b: true, s: 11.5 });
      const msgs = ['The network has only two weights. Press Play to push x through it.',
        `Forward step 1: h = ReLU(${f(p.w1, 2)} × ${f(p.x, 2)}) = ${f(c.h, 3)}.`,
        `Forward step 2: y = ${f(p.w2, 2)} × ${f(c.h, 3)} = ${f(c.y, 3)}.`,
        `The loss compares y with the target: (${f(c.y, 3)} − ${f(p.t, 2)})² = ${f(c.L, 3)}.`,
        `Backward starts at the end. Moving y up by a little changes L by 2(y − t) = ${f(c.dy, 3)} times as much.`,
        `The gradient of w2 is the blame at y times what w2 multiplied, h. That gives ${f(c.dw2, 3)}.`,
        `The blame passes back through w2 to h: ${f(c.dy, 3)} × ${f(p.w2, 2)} = ${f(c.dh, 3)}.`,
        c.rs ? `ReLU let the signal through (slope 1), so the gradient of w1 is ${f(c.dh, 3)} × 1 × ${f(p.x, 2)} = ${f(c.dw1, 3)}.` : 'ReLU was closed (slope 0), so no blame reaches w1. Its gradient is 0.',
        `Gradient descent moves each weight a small step against its gradient. The loss goes from ${f(c.L, 3)} to ${f(c.L2, 3)}.`];
      return `<b>${msgs[step]}</b><br>Chain rule: dL/dw1 = dL/dy × dy/dh × dh/dw1. Each arrow backward multiplies by one local slope.`;
    }
  });

  const SCHED = (kind, i, n, base) => {
    if (kind === 'const') return base;
    if (kind === 'step') return base * (i < n / 2 ? 1 : i < 3 * n / 4 ? 0.1 : 0.01);
    const w = kind === 'warm' ? 3 : 0;
    if (i < w) return base * (i + 1) / w;
    return base * 0.5 * (1 + Math.cos(Math.PI * (i - w) / Math.max(1, n - w)));
  };
  def('gdstep', {
    title: 'Gradient descent and the learning rate',
    sub: 'The bowl is the loss for one weight w. Each step moves w downhill by learning rate × slope. The small chart on the right shows the learning rate the schedule uses at each step.',
    W: 560, H: 270,
    params: [
      { k: 'lr', label: 'Starting learning rate', type: 'range', min: 0.05, max: 1.1, step: 0.05, v: 0.3 },
      { k: 'w0', label: 'Starting weight w', type: 'range', min: -4, max: 4, step: 0.5, v: -3 },
      { k: 'sch', label: 'Schedule', type: 'select', v: 'const', opts: [['const', 'Constant'], ['step', 'Step decay (× 0.1 at half way)'], ['cos', 'Cosine'], ['warm', 'Warm up for 3 steps, then cosine']] }
    ],
    tips: [
      { t: 'Press Play with 0.3. The ball rolls down and settles near the bottom at w = 1.', set: { lr: 0.3, sch: 'const' }, play: true },
      { t: 'Set the learning rate to 0.05. Every step is tiny and 16 steps are not enough to reach the bottom.', set: { lr: 0.05, sch: 'const' }, play: true },
      { t: 'Set 0.95. The ball jumps from one side to the other. At 1.05 it flies out, which is what a loss that turns into NaN looks like.', set: { lr: 0.95, sch: 'const' }, play: true },
      { t: 'Keep 0.95 but choose cosine. Big steps at first, small ones at the end, so it settles after all.', set: { lr: 0.95, sch: 'cos' }, play: true }
    ],
    startAtZero: true,
    steps: () => 16,
    speed: () => 550,
    run(p) { const L = w => (w - 1) ** 2 + 0.5, dL = w => 2 * (w - 1); const ws = [p.w0], lrs = []; for (let i = 0; i < 16; i++) { const lr = SCHED(p.sch, i, 16, p.lr); lrs.push(lr); ws.push(ws[i] - lr * dL(ws[i])); } return { L, ws, lrs }; },
    draw(z) {
      const { g, p, step } = z;
      const { L, ws, lrs } = this.run(p);
      const m = D.axes(g, z, [46, 14, 300, 210], [-5, 7], [0, 30], { nx: 6, ny: 3, xl: 'weight w', yl: 'loss', fx: v => Math.round(v), fy: v => Math.round(v) });
      D.curve(g, L, [-5, 7], m, z.col.ink2, 2);
      g.save(); g.beginPath(); g.rect(46, 14, 300, 210); g.clip();
      for (let i = 0; i < step; i++) D.arrow(g, m.sx(clamp(ws[i], -5, 7)), m.sy(Math.min(30, L(ws[i]))), m.sx(clamp(ws[i + 1], -5, 7)), m.sy(Math.min(30, L(ws[i + 1]))), z.col.orange, 1.5, 6);
      const w = ws[step];
      D.circle(g, m.sx(clamp(w, -5, 7)), m.sy(Math.min(30, L(w))), 7, { fill: z.col.red });
      g.restore();
      const b = D.axes(g, z, [400, 30, 150, 110], [0, 16], [0, Math.max(...lrs) * 1.1 || 1], { nx: 2, ny: 2, fx: v => Math.round(v), fy: v => f(v, 2) });
      lrs.forEach((v, i) => D.rect(g, b.sx(i) + 1, b.sy(v), 150 / 16 - 2, b.sy(0) - b.sy(v), { fill: i === step - 1 ? z.col.red : z.col.cv }));
      T(g, 'learning rate per step', 400, 18, { s: 11, b: true, c: z.col.ink });
      mono(g, `step ${step}: w = ${isFinite(w) ? f(w, 3) : 'overflow'}`, 400, 190, z.col.ink, { s: 11 });
      mono(g, `loss = ${isFinite(L(w)) ? f(L(w), 3) : 'overflow'}`, 400, 208, z.col.ink, { s: 11 });
      let msg = 'Press Play. The slope of this bowl at w is 2(w − 1), and the bottom is at w = 1.';
      if (step > 0) {
        const lr = lrs[step - 1], prev = ws[step - 1];
        if (!isFinite(w) || Math.abs(w) > 1e6) msg = 'The weight has blown up. The learning rate was too large for this bowl.';
        else msg = `Step ${step} moves w by ${f(lr, 3)} × ${f(2 * (prev - 1), 3)}, from ${f(prev, 3)} to ${f(w, 3)}.`;
      }
      return `<b>${msg}</b><br><span class="big">w ← w − η · dL/dw</span>. On this bowl any η above 1 makes each jump bigger than the last, so training diverges.`;
    }
  });

  /* two small synthetic photos for the augmentation animation: the house scene and a ball on grass */
  const IMG_W = 48, IMG_H = 32;
  const BALL = (() => { const out = []; for (let y = 0; y < IMG_H; y++) { const r = []; for (let x = 0; x < IMG_W; x++) { let c = y < 12 ? [150, 200, 240] : [70 + (x * 7 + y * 3) % 20, 150, 60]; if (Math.hypot(x - 30, y - 19) < 8) c = [240, 130, 40]; if (Math.hypot(x - 30, y - 19) < 8 && Math.abs(x - 30 - (y - 19) * 0.3) < 1) c = [250, 250, 250]; r.push(c); } out.push(r); } return out; })();
  def('augment', {
    title: 'Data augmentation: one photo, many lessons',
    sub: 'Augmentation changes a training photo in ways that keep its meaning, so the network cannot memorise exact pixels. Mixup and CutMix also mix the labels. Step through the recipes.',
    W: 560, H: 250,
    params: [
      { k: 'lam', label: 'Mixup λ (share of the house photo)', type: 'range', min: 0, max: 1, step: 0.05, v: 0.7 },
      { k: 'crop', label: 'Crop size (share of the width)', type: 'range', min: 0.4, max: 1, step: 0.05, v: 0.6 },
      { k: 'jit', label: 'Colour jitter strength', type: 'range', min: 0, max: 0.8, step: 0.05, v: 0.4 },
      { k: 'seed', label: 'Random seed', type: 'range', min: 1, max: 9, v: 3 }
    ],
    tips: [
      { t: 'Press Play to see six recipes on the same photo. The label stays house for the first four.', play: true },
      { t: 'Set Mixup λ to 0.5. The picture is half house and half ball, and the label says so: 0.5 house, 0.5 ball.', set: { lam: 0.5 } },
      { t: 'Change the seed. Every epoch the network sees a new random crop, flip and colour, so it never sees the exact same photo twice.', set: { seed: 7 } }
    ],
    startAtZero: true,
    steps: () => 6,
    speed: () => 1300,
    draw(z) {
      const { g, p, step } = z;
      const house = CVZ.sceneRGB(IMG_W, IMG_H), r = CVZ.rng(p.seed);
      const cell = 4, X1 = 20, X2 = 300, Y = 40;
      const names = ['original', 'horizontal flip', 'random crop and resize', 'colour jitter', 'mixup', 'cutmix', 'mosaic'];
      let out = house, label = 'label: house 1.0';
      const flip = im => im.map(row => row.slice().reverse());
      const crop = (im, s, ox, oy) => { const cw = Math.round(IMG_W * s), ch = Math.round(IMG_H * s); return Array.from({ length: IMG_H }, (_, y) => Array.from({ length: IMG_W }, (_, x) => im[Math.min(IMG_H - 1, oy + Math.floor(y * ch / IMG_H))][Math.min(IMG_W - 1, ox + Math.floor(x * cw / IMG_W))])); };
      const jit = (im, a, b2, c2) => im.map(row => row.map(px => { const m = (px[0] + px[1] + px[2]) / 3; return px.map(v => clamp(Math.round(((v - m) * c2 + m) * a + b2))); }));
      const s = p.crop, ox = Math.floor(r() * IMG_W * (1 - s)), oy = Math.floor(r() * IMG_H * (1 - s));
      const ja = 1 + (r() * 2 - 1) * p.jit, jb = (r() * 2 - 1) * 60 * p.jit, jc = 1 + (r() * 2 - 1) * p.jit;
      if (step === 1) out = flip(house);
      if (step === 2) { out = crop(house, s, ox, oy); }
      if (step === 3) out = jit(house, ja, jb, jc);
      if (step === 4) { out = house.map((row, y) => row.map((px, x) => px.map((v, k) => Math.round(p.lam * v + (1 - p.lam) * BALL[y][x][k])))); label = `label: house ${f(p.lam, 2)}, ball ${f(1 - p.lam, 2)}`; }
      if (step === 5) { const bw = 20, bh = 14, bx = 4 + Math.floor(r() * 20), by = 2 + Math.floor(r() * 14); out = house.map((row, y) => row.map((px, x) => (x >= bx && x < bx + bw && y >= by && y < by + bh) ? BALL[y][x] : px)); const a = bw * bh / (IMG_W * IMG_H); label = `label: house ${f(1 - a, 3)}, ball ${f(a, 3)}`; }
      if (step === 6) { const half = im => Array.from({ length: IMG_H / 2 }, (_, y) => Array.from({ length: IMG_W / 2 }, (_, x) => im[y * 2][x * 2])); const q = [half(house), half(BALL), half(flip(BALL)), half(jit(house, 0.8, 20, 1.3))]; out = Array.from({ length: IMG_H }, (_, y) => Array.from({ length: IMG_W }, (_, x) => q[(y >= IMG_H / 2 ? 2 : 0) + (x >= IMG_W / 2 ? 1 : 0)][y % (IMG_H / 2)][x % (IMG_W / 2)])); label = 'labels: every box from all 4 photos'; }
      T(g, 'Training photo', X1, 26, { b: true, s: 12, c: z.col.ink });
      D.image(g, house, X1, Y, cell);
      if (step === 2) D.rect(g, X1 + ox * cell, Y + oy * cell, Math.round(IMG_W * s) * cell, Math.round(IMG_H * s) * cell, { stroke: z.col.red, w: 2 });
      T(g, 'label: house 1.0', X1, Y + IMG_H * cell + 20, { s: 12, mono: true, c: z.col.ink2 });
      D.arrow(g, X1 + IMG_W * cell + 14, Y + 64, X2 - 14, Y + 64, z.col.orange, 2.5);
      T(g, names[step], X2, 26, { b: true, s: 12, c: z.col.ink });
      D.image(g, out, X2, Y, cell);
      if (step === 6) { D.line(g, X2 + IMG_W * cell / 2, Y, X2 + IMG_W * cell / 2, Y + IMG_H * cell, '#fff', 1.5); D.line(g, X2, Y + IMG_H * cell / 2, X2 + IMG_W * cell, Y + IMG_H * cell / 2, '#fff', 1.5); }
      T(g, label, X2, Y + IMG_H * cell + 20, { s: 12, mono: true, c: step >= 4 ? z.col.orange : z.col.ink2, b: step >= 4 });
      const why = ['This is the photo exactly as it was saved. Press Play to change it.',
        'A horizontal flip is a mirror image. A house is still a house, but text and road signs would not be, so think before you flip.',
        `A random crop takes ${Math.round(s * 100)}% of the width from a random place and stretches it back to full size. The network learns to recognise parts.`,
        'Colour jitter changes brightness, contrast and saturation a little. The network stops relying on the exact shade of the light.',
        `Mixup blends two photos as λ x1 + (1 − λ) x2 and blends their labels the same way, here λ = ${f(p.lam, 2)}.`,
        'CutMix pastes a patch of the second photo, and the label is mixed by the share of the area it covers.',
        'Mosaic, used by YOLO detectors, joins four photos in a 2 × 2 grid. Each photo shows objects at new sizes and places, with all their boxes.'];
      return `<b>${why[step]}</b><br>Augmentation is only used on training photos. The validation and test photos are left as they are, apart from resizing.`;
    }
  });

  def('overfit', {
    title: 'Overfitting: watch the two curves part',
    sub: 'Blue is the loss on the training photos, orange is the loss on held out validation photos. Step through the epochs. When orange turns up while blue keeps falling, the network is memorising.',
    W: 560, H: 260,
    params: [
      { k: 'n', label: 'Training photos', type: 'select', v: '500', opts: [['500', '500 photos'], ['5000', '5,000 photos'], ['50000', '50,000 photos']] },
      { k: 'aug', label: 'Use data augmentation', type: 'check', v: false },
      { k: 'wd', label: 'Weight decay', type: 'range', min: 0, max: 0.1, step: 0.01, v: 0 },
      { k: 'pre', label: 'Start from pretrained weights', type: 'check', v: false }
    ],
    tips: [
      { t: 'Press Play with 500 photos and nothing else. The gap opens early and the best epoch comes soon.', set: { n: '500', aug: false, wd: 0, pre: false }, play: true },
      { t: 'Tick augmentation and add weight decay 0.05. The orange curve stays low for much longer.', set: { n: '500', aug: true, wd: 0.05 }, play: true },
      { t: 'Choose 50,000 photos. More real data is the best cure of all.', set: { n: '50000', aug: false, wd: 0 }, play: true },
      { t: 'Tick pretrained with 500 photos. Both curves start lower and the network learns faster.', set: { n: '500', pre: true, aug: true, wd: 0.02 }, play: true }
    ],
    startAtZero: true,
    steps: () => 30,
    speed: () => 220,
    curves(p) {
      const n = +p.n, r = CVZ.rng(11);
      const memo = (n === 500 ? 1 : n === 5000 ? 0.45 : 0.12) * (p.aug ? 0.4 : 1) * (1 - 6 * p.wd) * (p.pre ? 0.7 : 1);
      const start = p.pre ? 1.4 : 2.3, floor = (n === 500 ? 0.55 : n === 5000 ? 0.4 : 0.28) * (p.pre ? 0.75 : 1);
      const tr = [], va = [];
      for (let e = 0; e <= 30; e++) {
        const base = floor + (start - floor) * Math.exp(-e / (p.pre ? 3 : 5));
        tr.push(Math.max(0.03, base - (base - 0.03) * Math.min(0.95, memo) * (1 - Math.exp(-e / 8))) + (r() - 0.5) * 0.02);
        va.push(base + Math.max(0, memo * 0.0016 * (e - 3) ** 2) + (r() - 0.5) * 0.04);
      }
      return { tr, va };
    },
    draw(z) {
      const { g, p, step } = z;
      const { tr, va } = this.curves(p);
      const m = D.axes(g, z, [50, 14, 330, 200], [0, 30], [0, 2.6], { nx: 6, ny: 2, xl: 'epoch', yl: 'loss', fx: v => Math.round(v), fy: v => f(v, 1) });
      const line = (a, c) => { g.save(); g.strokeStyle = c; g.lineWidth = 2.2; g.beginPath(); for (let e = 0; e <= step; e++) { const y = m.sy(clamp(a[e], 0, 2.6)); if (e) g.lineTo(m.sx(e), y); else g.moveTo(m.sx(e), y); } g.stroke(); g.restore(); };
      line(tr, z.col.cv); line(va, z.col.orange);
      const best = va.slice(0, step + 1).reduce((b, v, i, a) => v < a[b] ? i : b, 0);
      if (step > 0) { D.line(g, m.sx(best), 14, m.sx(best), 214, z.col.green, 1.5, [4, 3]); }
      const RX = 400;
      T(g, 'Epoch ' + step, RX, 26, { b: true, s: 12, c: z.col.ink });
      mono(g, 'train loss ' + f(tr[step], 3), RX, 52, z.col.cv, { s: 11.5 });
      mono(g, 'val loss   ' + f(va[step], 3), RX, 72, z.col.orange, { s: 11.5 });
      mono(g, 'gap        ' + f(va[step] - tr[step], 3), RX, 92, z.col.ink, { s: 11.5 });
      if (step > 0) { mono(g, 'best epoch ' + best, RX, 124, z.col.green, { s: 11.5, b: true }); T(g, 'green line = keep', RX, 144, { s: 10.5, c: z.col.ink2 }); T(g, 'this checkpoint', RX, 158, { s: 10.5, c: z.col.ink2 }); }
      const gap = va[step] - tr[step];
      let msg = 'Press Play to train for 30 epochs. One epoch means every training photo has been seen once.';
      if (step > 0) msg = step - best >= 4 ? `Epoch ${step}: validation loss has not improved for ${step - best} epochs, so early stopping would end training and keep epoch ${best}.` : gap > 0.3 ? `Epoch ${step}: the gap is ${f(gap, 2)}. The network does much better on photos it has seen, a sign of overfitting.` : `Epoch ${step}: both losses are still close, so the network is learning things that also hold on new photos.`;
      return `<b>${msg}</b><br>These curves are a made up but typical picture. On your own runs, plot both losses every epoch and look for the same shapes.`;
    }
  });

  /* ================================================================ Chapter 5.3: vision transformers and efficient CNNs */
  def('patchify', {
    title: 'From an image to a sequence of tokens',
    sub: 'A Vision Transformer cuts the image into square patches, flattens each patch, maps it to D numbers, adds a position and puts a class token in front. Change the sizes and count the tokens.',
    W: 560, H: 270,
    params: [
      { k: 'n', label: 'Image size (pixels per side)', type: 'select', v: 224, num: true, opts: [[224, '224'], [384, '384'], [512, '512']] },
      { k: 'p', label: 'Patch size P', type: 'select', v: 16, num: true, opts: [[8, '8'], [14, '14'], [16, '16'], [32, '32']] },
      { k: 'd', label: 'Embedding size D', type: 'select', v: 768, num: true, opts: [[384, '384 (small)'], [768, '768 (base)'], [1024, '1024 (large)']] }
    ],
    tips: [
      { t: 'Press Play with 224 and patch 16, the ViT-B/16 setting. You get 14 × 14 = 196 patches and 197 tokens with the class token.', set: { n: 224, p: 16, d: 768 }, play: true },
      { t: 'Halve the patch to 8. The token count grows four times to 784, and attention work grows sixteen times.', set: { n: 224, p: 8 }, play: true },
      { t: 'Keep patch 16 and raise the image to 384. Fine tuning at a higher resolution costs (24 ÷ 14)² ≈ 2.9 times more tokens.', set: { n: 384, p: 16 }, play: true }
    ],
    startAtZero: true,
    steps: () => 4,
    speed: () => 1200,
    draw(z) {
      const { g, p, step } = z;
      const N = +p.n, P = +p.p, D2 = +p.d, side = Math.floor(N / P);
      const img = CVZ.sceneRGB(48, 48), X = 14, Y = 30, S = 180, cell = S / 48;
      T(g, `Image ${N} × ${N}`, X, 20, { b: true, s: 12, c: z.col.ink });
      D.image(g, img, X, Y, cell);
      const gs = side > 32 ? 32 : side;
      if (step >= 1) for (let i = 0; i <= gs; i++) { D.line(g, X + i * S / gs, Y, X + i * S / gs, Y + S, 'rgba(255,255,255,.85)', 1); D.line(g, X, Y + i * S / gs, X + S, Y + i * S / gs, 'rgba(255,255,255,.85)', 1); }
      if (step >= 1) D.rect(g, X, Y, S / gs, S / gs, { stroke: z.col.red, w: 2.5 });
      const RX = 214;
      const nTok = side * side, perPatch = P * P * 3;
      if (step >= 2) {
        T(g, 'patch 1 flattened', RX, 40, { b: true, s: 11.5, c: z.col.ink });
        for (let i = 0; i < 24; i++) { const c = img[Math.floor(i / 8)][i % 8]; D.rect(g, RX + i * 13, 48, 12, 14, { fill: `rgb(${c[0]},${c[1]},${c[2]})`, stroke: z.col.line, w: 0.5 }); }
        mono(g, `${P} × ${P} × 3 = ${perPatch} numbers`, RX, 80, z.col.ink2, { s: 11 });
      }
      if (step >= 3) {
        D.arrow(g, RX + 150, 88, RX + 150, 108, z.col.orange, 2);
        T(g, `× weight matrix (${perPatch} × ${D2})`, RX + 160, 102, { s: 11, c: z.col.orange });
        for (let i = 0; i < 18; i++) D.rect(g, RX + i * 17, 114, 15, 14, { fill: z.col.orange, stroke: z.col.surf, w: 0.5 });
        mono(g, `token: ${D2} numbers`, RX, 146, z.col.ink2, { s: 11 });
      }
      if (step >= 4) {
        const row = Y + 170;
        D.rect(g, RX, row - 14, 34, 22, { fill: z.col.green }); T(g, 'CLS', RX + 17, row + 1, { a: 'center', s: 10.5, b: true, c: '#fff' });
        for (let i = 0; i < 7; i++) { D.rect(g, RX + 40 + i * 32, row - 14, 28, 22, { fill: z.col.cv }); T(g, String(i + 1), RX + 54 + i * 32, row + 1, { a: 'center', s: 10.5, b: true, c: '#fff' }); }
        T(g, '...', RX + 270, row + 1, { s: 13, b: true, c: z.col.ink });
        T(g, '+ a learned position for each', RX, row + 26, { s: 11, c: z.col.ink2 });
      }
      mono(g, `tokens = ⌊${N} ÷ ${P}⌋² + 1 = ${side}² + 1 = ${nTok + 1}`, RX, 258, z.col.ink, { s: 11.5, b: true });
      const msgs = ['Press Play to turn the picture into tokens, the way ViT does.',
        `The image is cut into a ${side} × ${side} grid of patches, each ${P} × ${P} pixels.${gs < side ? ' Only some grid lines are drawn.' : ''}`,
        `Each patch is flattened into one long list of ${perPatch} pixel values, red, green and blue.`,
        `One shared weight matrix maps every flattened patch to a token of ${D2} numbers. This is the patch embedding.`,
        'A learned class token goes in front, and each token gets a position embedding so the model knows where it came from.'];
      const pairs = (nTok + 1) ** 2;
      return `<b>${msgs[step]}</b><br>Self attention compares every token with every other one, so ${nTok + 1} tokens give ${pairs.toLocaleString('en')} pairs per head, per layer.`;
    }
  });

  const TOK = [['sky', [0.9, 0.1, 0.0]], ['roof', [0.1, 0.9, 0.3]], ['wall', [0.2, 0.8, 0.5]], ['grass', [0.0, 0.2, 0.9]]];
  def('attnmap', {
    title: 'Self attention: every patch asks every patch',
    sub: 'Four patch tokens of a house photo. The query of one token is compared with the keys of all tokens (dot product), scaled by √d, turned into weights with SoftMax, and used to mix the values.',
    W: 560, H: 270,
    params: [
      { k: 'q', label: 'Query token', type: 'select', v: 1, num: true, opts: TOK.map((t, i) => [i, t[0]]) },
      { k: 'sharp', label: 'Sharpness (scales the keys)', type: 'range', min: 0.5, max: 6, step: 0.5, v: 3 },
      { k: 'ans', label: 'Show the output vector', type: 'check', v: false, reveal: true }
    ],
    tips: [
      { t: 'Press Play with the roof as query. The wall, which is similar, gets almost as much weight as the roof itself. The sky gets little.', set: { q: 1, sharp: 3 }, play: true },
      { t: 'Lower the sharpness to 0.5. The weights become nearly equal and the output becomes a blur of all four.', set: { sharp: 0.5 }, play: true },
      { t: 'Pick grass as the query. Its strongest partner is itself, and the sky gets the least weight.', set: { q: 3, sharp: 3 }, play: true }
    ],
    startAtZero: true,
    steps: () => 4,
    speed: () => 1200,
    draw(z) {
      const { g, p, step } = z;
      const q = TOK[p.q][1], d = 3;
      const sc = TOK.map(t => p.sharp * t[1].reduce((a, v, i) => a + v * q[i], 0));
      const scaled = sc.map(v => v / Math.sqrt(d));
      const w = softmax(scaled);
      const out = [0, 1, 2].map(i => TOK.reduce((a, t, j) => a + w[j] * t[1][i], 0));
      const X = 20, cols = [z.col.cv, z.col.orange, z.col.purple, z.col.green];
      T(g, 'token', X, 22, { b: true, s: 11.5, c: z.col.ink });
      T(g, 'q · k', 190, 22, { b: true, s: 11.5, c: z.col.ink }); T(g, '÷ √3', 260, 22, { b: true, s: 11.5, c: z.col.ink }); T(g, 'weight', 330, 22, { b: true, s: 11.5, c: z.col.ink });
      TOK.forEach((t, i) => {
        const y = 48 + i * 44;
        D.rect(g, X, y - 16, 22, 22, { fill: cols[i] });
        T(g, t[0] + (i === p.q ? ' (query)' : ''), X + 30, y, { s: 12, b: i === p.q, c: z.col.ink });
        mono(g, '[' + t[1].map(v => v.toFixed(1)).join(', ') + ']', X + 30, y + 15, z.col.ink2, { s: 10 });
        if (step >= 1) mono(g, f(sc[i], 2), 190, y, z.col.ink, { s: 11.5 });
        if (step >= 2) mono(g, f(scaled[i], 2), 260, y, z.col.ink, { s: 11.5 });
        if (step >= 3) { D.rect(g, 330, y - 12, 120 * w[i], 14, { fill: cols[i] }); mono(g, f(w[i], 3), 456, y, z.col.ink, { s: 11.5, b: true }); }
      });
      if (step >= 4) mono(g, p.ans ? `output = Σ weight × value = [${out.map(v => f(v, 2)).join(', ')}]` : 'output = Σ weight × value (tick the box to see it)', X, 238, z.col.ink, { s: 11.5, b: true });
      const msgs = ['Each token has a query, a key and a value. Here the three are the same small vectors, to keep the sums easy.',
        'The query of the chosen token is multiplied with every key. A big dot product means the two patches look alike.',
        'The scores are divided by √d, the square root of the vector size. This keeps SoftMax from getting too extreme in big models.',
        'SoftMax turns the scores into weights that are positive and add up to 1. This row is one row of the attention map.',
        'The output is the weighted mix of all values. The roof token now carries information about the wall and the rest of the house.'];
      return `<b>${msgs[step]}</b><br><span class="big">Attention(Q, K, V) = SoftMax(Q K<sup>T</sup> ÷ √d) V</span>`;
    }
  });

  def('swinwin', {
    title: 'Global attention, windows and shifted windows',
    sub: 'An 8 × 8 grid of tokens. ViT lets every token attend to all 64. Swin only lets tokens attend inside small windows, then shifts the windows in the next layer so information crosses the borders.',
    W: 560, H: 270,
    params: [
      { k: 'h', label: 'Feature map side h (tokens)', type: 'select', v: 56, num: true, opts: [[14, '14'], [28, '28'], [56, '56'], [112, '112']] },
      { k: 'M', label: 'Window side M', type: 'select', v: 7, num: true, opts: [[4, '4'], [7, '7'], [14, '14']] },
      { k: 'C', label: 'Channels C', type: 'range', min: 32, max: 256, step: 32, v: 96 }
    ],
    tips: [
      { t: 'Press Play with the Swin-T first stage (56 × 56 tokens, M = 7, C = 96). Windows cut the attention cost by 64 times.', set: { h: 56, M: 7, C: 96 }, play: true },
      { t: 'Double the map to 112. Global attention gets 16 times dearer, windows only 4 times. Window cost grows in line with the image area.', set: { h: 112 } },
      { t: 'Use a 14 × 14 map. Now one 14 × 14 window covers everything, and the two costs are equal.', set: { h: 14, M: 14 } }
    ],
    startAtZero: true,
    steps: () => 3,
    speed: () => 1400,
    draw(z) {
      const { g, p, step } = z;
      const X = 16, Y = 26, c = 24, n = 8, wv = 4;
      const qi = 3, qj = 3;
      T(g, ['Global attention (ViT)', 'Windows (layer l)', 'Shifted windows (layer l + 1)', 'Patch merging (next stage)'][step], X, 16, { b: true, s: 12, c: z.col.ink });
      if (step >= 3) {
        for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) D.rect(g, X + j * 48, Y + i * 48, 46, 46, { fill: z.col.cv, stroke: z.col.line, w: 0.6 });
        T(g, '4 × 4 tokens, 2C channels each', X, Y + 4 * 48 + 16, { s: 11, c: z.col.ink2 });
      } else {
      const shift = step >= 2 ? wv / 2 : 0;
      const win = (i, j) => [Math.floor(((i + shift) % n) / wv) + (i + shift >= n ? 10 : 0), Math.floor(((j + shift) % n) / wv) + (j + shift >= n ? 10 : 0)];
      const qw = win(qi, qj);
      for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
        const same = step === 0 || (step >= 1 && win(i, j)[0] === qw[0] && win(i, j)[1] === qw[1]);
        D.rect(g, X + j * c, Y + i * c, c - 2, c - 2, { fill: i === qi && j === qj ? z.col.red : same ? z.col.cv : z.col.surf, stroke: z.col.line, w: 0.6 });
      }
      if (step >= 1) {
        const off = step >= 2 ? -wv / 2 : 0;
        for (let k = 0; k <= 3; k++) { const v = (off + k * wv) * c; if (v >= 0 && v <= n * c) { D.line(g, X + v - 1, Y, X + v - 1, Y + n * c, z.col.orange, 3); D.line(g, X, Y + v - 1, X + n * c, Y + v - 1, z.col.orange, 3); } }
      }
      }
      const h = +p.h, M = +p.M, C = p.C, hw = h * h;
      const glob = 2 * hw * hw * C, wnd = 2 * M * M * hw * C, proj = 4 * hw * C * C;
      const RX = 232;
      T(g, `Cost of one attention layer (${h} × ${h} tokens)`, RX, 30, { b: true, s: 11.5, c: z.col.ink });
      mono(g, `projections 4hwC²    = ${(proj / 1e9).toFixed(3)} G`, RX, 56, z.col.ink2, { s: 11 });
      mono(g, `global      2(hw)²C  = ${(glob / 1e9).toFixed(3)} G`, RX, 78, z.col.red, { s: 11, b: step === 0 });
      if (step >= 1) mono(g, `windows     2M²hwC   = ${(wnd / 1e9).toFixed(3)} G`, RX, 100, z.col.cv, { s: 11, b: step >= 1 });
      if (step >= 1) mono(g, `saving on the attention part: ${f(glob / wnd, 1)} ×`, RX, 128, z.col.ink, { s: 11, b: true });
      const msgs = ['In ViT the red token attends to all 64 tokens. The cost grows with the square of the token count.',
        'Swin splits the map into windows of 4 × 4 tokens here. The red token now only attends to the 16 tokens of its own window.',
        'In the next layer the windows move by half a window. The red token now shares a window with tokens that were in other windows before, so information spreads.',
        'Swin then merges 2 × 2 neighbouring tokens between stages, halving the map side, like the pooling stages of a CNN.'];
      return `<b>${msgs[step]}</b><br>G means billions of multiply adds. Window attention costs M²/(hw) of global attention, so it grows linearly with the image area.`;
    }
  });

  def('dwsep', {
    title: 'Depthwise separable convolution: the MobileNet trick',
    sub: 'A normal 3 × 3 convolution mixes space and channels at once. MobileNet splits it: first one small filter per channel (depthwise), then a 1 × 1 convolution that mixes channels (pointwise).',
    W: 560, H: 250,
    params: [
      { k: 'k', label: 'Kernel size k', type: 'select', v: 3, num: true, opts: [[3, '3'], [5, '5'], [7, '7']] },
      { k: 'cin', label: 'Input channels', type: 'range', min: 16, max: 512, step: 16, v: 128 },
      { k: 'cout', label: 'Output channels', type: 'range', min: 16, max: 512, step: 16, v: 256 },
      { k: 'hw', label: 'Feature map side', type: 'select', v: 56, num: true, opts: [[14, '14'], [28, '28'], [56, '56'], [112, '112']] }
    ],
    tips: [
      { t: 'Press Play with 128 in, 256 out and k = 3. The separable version needs about 8.7 times fewer multiplications.', set: { k: 3, cin: 128, cout: 256 }, play: true },
      { t: 'Use k = 7, as ConvNeXt does. The depthwise part stays cheap, so big kernels are affordable.', set: { k: 7 }, play: true },
      { t: 'Set very few output channels, 16. Now the saving is smaller, because the ratio is 1/C<sub>out</sub> + 1/k².', set: { k: 3, cout: 16 }, play: true }
    ],
    startAtZero: true,
    steps: () => 4,
    speed: () => 1200,
    draw(z) {
      const { g, p, step } = z;
      const k = +p.k, ci = p.cin, co = p.cout, H = +p.hw, HW = H * H;
      const std = k * k * ci * co * HW, dw = k * k * ci * HW, pw = ci * co * HW, sep = dw + pw;
      const M = v => (v / 1e6).toFixed(1) + ' M';
      const rows = [
        ['normal conv', `k² × Cin × Cout × H × W = ${k}² × ${ci} × ${co} × ${H}²`, std, z.col.red],
        ['depthwise', `k² × Cin × H × W = ${k}² × ${ci} × ${H}²`, dw, z.col.orange],
        ['pointwise 1 × 1', `Cin × Cout × H × W = ${ci} × ${co} × ${H}²`, pw, z.col.purple],
        ['separable total', 'depthwise + pointwise', sep, z.col.cv]];
      const mx = std;
      rows.forEach(([name, form, v, col], i) => {
        if (i > step) return;
        const y = 34 + i * 50;
        T(g, name, 14, y, { b: true, s: 12, c: col });
        mono(g, form, 14, y + 16, z.col.ink2, { s: 10.5 });
        const bw = Math.max(2, 170 * v / mx);
        D.rect(g, 300, y - 12, bw, 18, { fill: col });
        mono(g, M(v), 300 + Math.min(bw, 170) + 6, y + 2, z.col.ink, { s: 11, b: true });
      });
      if (step >= 4) mono(g, `ratio = 1/${co} + 1/${k * k} = ${f(sep / std, 4)}, so ${f(std / sep, 1)} × fewer`, 14, 238, z.col.green, { s: 11.5, b: true });
      const msgs = ['Press Play to count the multiplications of one layer.',
        `A normal convolution has ${co} filters, each ${k} × ${k} × ${ci}, applied at every one of the ${H} × ${H} positions.`,
        `Depthwise: each of the ${ci} channels gets its own ${k} × ${k} filter. Space is mixed, channels are not.`,
        `Pointwise: a 1 × 1 convolution with ${co} filters of depth ${ci} mixes the channels at each position.`,
        `Together they do the same job with ${f(std / sep, 1)} times fewer multiplications. This is the core of MobileNet.`];
      return `<b>${msgs[step]}</b><br>M means millions of multiply adds for one ${H} × ${H} feature map.`;
    }
  });

  /* ================================================================ Chapter 5.4: self supervised learning */
  def('infonce', {
    title: 'Contrastive learning: pull the pair together, push the rest away',
    sub: 'Every arrow is an embedding on the unit circle. The anchor and its positive come from two augmented views of the same photo. The negatives are the other photos in the batch. InfoNCE is the cross entropy of picking the positive out of the line up.',
    W: 560, H: 270,
    params: [
      { k: 'ang', label: 'Angle between anchor and positive (degrees)', type: 'range', min: 0, max: 180, step: 5, v: 30 },
      { k: 'neg', label: 'Number of negatives', type: 'range', min: 1, max: 7, v: 5 },
      { k: 'tau', label: 'Temperature τ', type: 'range', min: 0.05, max: 1, step: 0.05, v: 0.5 }
    ],
    tips: [
      { t: 'Press Play. With the positive 30° away, it already has the highest similarity, but the loss is not zero yet.', set: { ang: 30, neg: 5, tau: 0.5 }, play: true },
      { t: 'Move the positive to 0°, the same direction as the anchor. The positive wins clearly and the loss drops.', set: { ang: 0 }, play: true },
      { t: 'Lower τ to 0.1. Small differences in similarity become huge after dividing, so the SoftMax gets very sharp.', set: { ang: 30, tau: 0.1 }, play: true },
      { t: 'Turn the positive to 150°. Now some negatives are closer than the positive, and the loss is large. Training pushes hard to fix this.', set: { ang: 150, tau: 0.5 }, play: true }
    ],
    startAtZero: true,
    steps: () => 4,
    speed: () => 1200,
    draw(z) {
      const { g, p, step } = z;
      const A = 20 * Math.PI / 180;
      const negA = [95, 140, 200, 250, 300, 330, 60].slice(0, p.neg).map(d => d * Math.PI / 180);
      const vecs = [['anchor', A, z.col.ink], ['positive', A + p.ang * Math.PI / 180, z.col.green], ...negA.map((a, i) => ['neg ' + (i + 1), a, z.col.red])];
      const cx = 146, cy = 140, R = 88;
      D.circle(g, cx, cy, R, { stroke: z.col.line, w: 1.5 });
      vecs.forEach(([n, a, c], i) => {
        D.arrow(g, cx, cy, cx + R * Math.cos(a), cy - R * Math.sin(a), c, i < 2 ? 3 : 1.8);
        const near = i === 1 && Math.abs(p.ang) < 30, rr = R + 16, lx = cx + rr * Math.cos(a), ly = cy - rr * Math.sin(a) + (near ? 16 : 0);
        if (i < 2) T(g, n, lx, ly + 4, { a: Math.cos(a) > 0.2 ? 'left' : Math.cos(a) < -0.2 ? 'right' : 'center', s: 11, b: true, c });
        else T(g, String(i - 1), lx, ly + 4, { a: 'center', s: 10.5, b: true, c });
      });
      const sims = vecs.slice(1).map(v => Math.cos(v[1] - A));
      const logits = sims.map(v => v / p.tau);
      const pr = softmax(logits);
      const loss = -Math.log(pr[0]);
      const RX = 300;
      T(g, 'candidate', RX, 22, { b: true, s: 11.5, c: z.col.ink });
      T(g, 'cos', RX + 70, 22, { b: true, s: 11.5, c: z.col.ink }); T(g, '÷ τ', RX + 115, 22, { b: true, s: 11.5, c: z.col.ink }); T(g, 'SoftMax', RX + 162, 22, { b: true, s: 11.5, c: z.col.ink });
      vecs.slice(1).forEach((v, i) => {
        const y = 44 + i * 22, c = i === 0 ? z.col.green : z.col.red;
        T(g, i === 0 ? 'positive' : 'neg ' + i, RX, y, { s: 11, c, b: i === 0 });
        if (step >= 1) mono(g, f(sims[i], 2), RX + 70, y, z.col.ink, { s: 11 });
        if (step >= 2) mono(g, f(logits[i], 2), RX + 115, y, z.col.ink, { s: 11 });
        if (step >= 3) { D.rect(g, RX + 162, y - 10, 50 * pr[i], 11, { fill: c }); mono(g, f(pr[i], 3), RX + 216, y, z.col.ink, { s: 10.5 }); }
      });
      if (step >= 4) mono(g, `loss = −ln(${f(pr[0], 3)}) = ${f(loss, 3)}`, RX, 44 + vecs.length * 22, loss < 0.5 ? z.col.green : z.col.red, { b: true, s: 12 });
      const msgs = ['Press Play. The task is to find the positive among all the candidates.',
        'Similarity is the cosine of the angle between two unit vectors: 1 for the same direction, 0 at 90°, −1 opposite.',
        `Each similarity is divided by the temperature τ = ${f(p.tau, 2)}. A small τ stretches the gaps between candidates.`,
        `SoftMax turns the scores into chances. The positive gets ${f(pr[0], 3)} of the total.`,
        `InfoNCE is minus the log of the positive\'s chance, here ${f(loss, 3)}. It is 0 only when the positive takes all the weight.`];
      return `<b>${msgs[step]}</b><br><span class="big">L = −log ( e<sup>sim(a, p) ÷ τ</sup> ÷ Σ<sub>k</sub> e<sup>sim(a, k) ÷ τ</sup> )</span>`;
    }
  });

  def('emateach', {
    title: 'A momentum teacher: the slow copy of the student',
    sub: 'The student weight (orange) jumps around as it learns from noisy batches. The teacher weight (blue) is never trained directly. Each step it moves a small part of the way toward the student, which makes it smooth and stable. MoCo, BYOL and DINO all use this.',
    W: 560, H: 260,
    params: [
      { k: 'm', label: 'Momentum m', type: 'select', v: 0.9, num: true, opts: [[0, '0 (teacher = student)'], [0.5, '0.5'], [0.9, '0.9'], [0.99, '0.99'], [0.999, '0.999 (MoCo)']] },
      { k: 'noise', label: 'Noise in each student step', type: 'range', min: 0, max: 1, step: 0.1, v: 0.5 }
    ],
    tips: [
      { t: 'Press Play with m = 0.9. The teacher follows the student but irons out the jumps.', set: { m: 0.9, noise: 0.5 }, play: true },
      { t: 'Choose m = 0. The teacher is just a copy and jumps exactly like the student. Nothing is gained.', set: { m: 0 }, play: true },
      { t: 'Choose 0.999. In 24 steps the teacher barely moves. In real training there are hundreds of thousands of steps, so it still catches up.', set: { m: 0.999 }, play: true }
    ],
    startAtZero: true,
    steps: () => 24,
    speed: () => 400,
    draw(z) {
      const { g, p, step } = z;
      const r = CVZ.rng(21), N = 24, st = [0], te = [0];
      for (let i = 1; i <= N; i++) { const target = 2 * (1 - Math.exp(-i / 8)); st.push(target + CVZ.gauss(r) * p.noise); te.push(p.m * te[i - 1] + (1 - p.m) * st[i]); }
      const m = D.axes(g, z, [50, 14, 330, 200], [0, N], [-1.5, 3.5], { nx: 6, ny: 2, xl: 'training step', yl: 'weight', fx: v => Math.round(v), fy: v => f(v, 1) });
      const line = (a, c, w) => { g.save(); g.strokeStyle = c; g.lineWidth = w; g.beginPath(); for (let i = 0; i <= step; i++) { const y = m.sy(clamp(a[i], -1.5, 3.5)); if (i) g.lineTo(m.sx(i), y); else g.moveTo(m.sx(i), y); } g.stroke(); g.restore(); };
      line(st, z.col.orange, 1.8); line(te, z.col.cv, 3);
      const RX = 398;
      T(g, 'Step ' + step, RX, 26, { b: true, s: 12, c: z.col.ink });
      mono(g, 'student ' + f(st[step], 3), RX, 52, z.col.orange, { s: 11.5 });
      mono(g, 'teacher ' + f(te[step], 3), RX, 72, z.col.cv, { s: 11.5, b: true });
      if (step > 0) { mono(g, `${p.m} × ${f(te[step - 1], 2)}`, RX, 104, z.col.ink2, { s: 10.5 }); mono(g, `+ ${f(1 - p.m, 3)} × ${f(st[step], 2)}`, RX, 120, z.col.ink2, { s: 10.5 }); }
      const msg = step === 0 ? 'Both start at the same weight. Press Play to train.' : `Step ${step}: the teacher keeps ${p.m * 100}% of its old value and takes ${f((1 - p.m) * 100, 1)}% from the student.`;
      return `<b>${msg}</b><br><span class="big">θ<sub>teacher</sub> ← m · θ<sub>teacher</sub> + (1 − m) · θ<sub>student</sub></span>. This is an exponential moving average, the same idea as a smoothed stock price.`;
    }
  });

  def('dinocs', {
    title: 'DINO: centering and sharpening the teacher',
    sub: 'The teacher and student each output a probability over K = 6 made up prototypes. The student learns to match the teacher. Centering stops one prototype from winning every image, and a low teacher temperature stops the output from going flat.',
    W: 560, H: 260,
    params: [
      { k: 'tt', label: 'Teacher temperature', type: 'range', min: 0.02, max: 1, step: 0.02, v: 0.04 },
      { k: 'ts', label: 'Student temperature', type: 'range', min: 0.05, max: 1, step: 0.05, v: 0.1 },
      { k: 'cen', label: 'Subtract the running centre', type: 'check', v: true }
    ],
    tips: [
      { t: 'Press Play with the usual setting: centred, teacher 0.04, student 0.1. The teacher picks prototype 3 with confidence and the student is pulled toward it.', set: { tt: 0.04, ts: 0.1, cen: true }, play: true },
      { t: 'Untick centering. Prototype 1, which scores high on every image, wins again. If that happens for all images, every photo gets the same answer: collapse.', set: { cen: false }, play: true },
      { t: 'Raise the teacher temperature to 1. The teacher output is almost uniform, so it teaches nothing. That is the other kind of collapse.', set: { cen: true, tt: 1 }, play: true }
    ],
    startAtZero: true,
    steps: () => 4,
    speed: () => 1200,
    draw(z) {
      const { g, p, step } = z;
      const tl = [2.1, 0.6, 2.4, 0.9, 0.3, 1.0], sl = [1.4, 0.8, 1.2, 1.0, 0.5, 0.7], C = [1.6, 0.5, 0.9, 0.8, 0.4, 0.9];
      const tc = tl.map((v, i) => v - (p.cen ? C[i] : 0));
      const pt = softmax(tc, p.tt), ps = softmax(sl, p.ts);
      const H = -pt.reduce((a, v, i) => a + v * Math.log(ps[i] + 1e-12), 0);
      const bars = (X, Y, vals, col, title, mx) => {
        T(g, title, X, Y - 8, { b: true, s: 11.5, c: z.col.ink });
        vals.forEach((v, i) => { const h = 80 * v / mx; D.rect(g, X + i * 38, Y + 84 - h, 30, h, { fill: col }); T(g, String(i + 1), X + i * 38 + 15, Y + 98, { a: 'center', s: 10.5, c: z.col.ink2 }); mono(g, f(v, 2), X + i * 38 + 15, Y + 112, z.col.ink2, { s: 9.5, a: 'center' }); });
      };
      if (step <= 1) bars(14, 34, step === 0 ? tl : tc.map(v => Math.max(0, v)), z.col.cv, step === 0 ? 'teacher raw scores' : (p.cen ? 'teacher scores minus centre' : 'teacher scores (no centring)'), 3);
      else bars(14, 34, pt, z.col.cv, `teacher SoftMax, τ = ${f(p.tt, 2)}`, 1);
      if (step >= 3) bars(290, 34, ps, z.col.orange, `student SoftMax, τ = ${f(p.ts, 2)}`, 1);
      if (step >= 4) mono(g, `loss = −Σ P_teacher × log P_student = ${f(H, 3)}`, 14, 214, z.col.ink, { b: true, s: 12 });
      if (step >= 2) mono(g, `teacher top prototype: ${pt.indexOf(Math.max(...pt)) + 1} with ${f(Math.max(...pt), 3)}`, 14, 236, z.col.cv, { s: 11 });
      const msgs = ['The teacher sees a big crop of the photo and gives a score to each of 6 prototypes.',
        p.cen ? 'The running average of teacher scores over many images is subtracted. Prototype 1 scored high on every image, so it is pulled down.' : 'Without centring, prototype 1, which is high for every image, keeps its lead.',
        'Dividing by a small teacher temperature makes the teacher\'s choice sharp and confident.',
        'The student sees a small crop of the same photo and makes its own, softer guess.',
        'The loss is the cross entropy between the two. Only the student gets gradients. The teacher follows by moving average.'];
      return `<b>${msgs[step]}</b><br>Centring pushes toward using every prototype, sharpening pushes toward picking one. Together they avoid both kinds of collapse.`;
    }
  });

  def('maemask', {
    title: 'Masked autoencoder: hide most of the patches, then rebuild them',
    sub: 'MAE hides a random 75% of the patches. The encoder only sees the visible ones, which makes it fast. A small decoder then has to fill in the hidden patches, and the loss is measured only there.',
    W: 560, H: 260,
    params: [
      { k: 'r', label: 'Mask ratio', type: 'range', min: 0.1, max: 0.95, step: 0.05, v: 0.75 },
      { k: 'seed', label: 'Random seed', type: 'range', min: 1, max: 9, v: 4 }
    ],
    tips: [
      { t: 'Press Play with 75%. Only 16 of 64 patches reach the encoder, yet the rebuilt image keeps the house, sky and grass in the right places.', set: { r: 0.75 }, play: true },
      { t: 'Try 25%. The puzzle becomes easy: each hidden patch can be copied from its neighbours, so the network learns little about objects.', set: { r: 0.25 }, play: true },
      { t: 'Try 95%. Only 3 patches are left, and the rebuild turns into a guess.', set: { r: 0.95 }, play: true }
    ],
    startAtZero: true,
    steps: () => 4,
    speed: () => 1200,
    draw(z) {
      const { g, p, step } = z;
      const img = CVZ.sceneRGB(64, 64), n = 8, ps = 8, cell = 2.6;
      const r = CVZ.rng(p.seed), ids = Array.from({ length: n * n }, (_, i) => i);
      for (let i = ids.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [ids[i], ids[j]] = [ids[j], ids[i]]; }
      const nMask = Math.round(n * n * p.r), masked = new Set(ids.slice(0, nMask));
      const mean = (pr, pc) => { const a = [0, 0, 0]; for (let y = 0; y < ps; y++) for (let x = 0; x < ps; x++) { const c = img[pr * ps + y][pc * ps + x]; a[0] += c[0]; a[1] += c[1]; a[2] += c[2]; } return a.map(v => v / (ps * ps)); };
      const recon = (pr, pc) => { let a = [0, 0, 0], k = 0; for (let d = 1; d <= 3 && !k; d++) for (let dy = -d; dy <= d; dy++) for (let dx = -d; dx <= d; dx++) { const y = pr + dy, x = pc + dx; if (y >= 0 && y < n && x >= 0 && x < n && !masked.has(y * n + x)) { const m = mean(y, x); a = a.map((v, i) => v + m[i]); k++; } } return k ? a.map(v => v / k) : [128, 128, 128]; };
      const panel = (X, title, mode) => {
        T(g, title, X, 20, { b: true, s: 11.5, c: z.col.ink });
        for (let pr = 0; pr < n; pr++) for (let pc = 0; pc < n; pc++) {
          const id = pr * n + pc, hid = masked.has(id);
          if (mode === 'orig' || !hid) { const sub = img.slice(pr * ps, pr * ps + ps).map(row => row.slice(pc * ps, pc * ps + ps)); D.image(g, sub, X + pc * ps * cell, 30 + pr * ps * cell, cell); }
          else if (mode === 'mask') D.rect(g, X + pc * ps * cell, 30 + pr * ps * cell, ps * cell, ps * cell, { fill: z.col.ink2 });
          else { const c = recon(pr, pc).map(Math.round); D.rect(g, X + pc * ps * cell, 30 + pr * ps * cell, ps * cell, ps * cell, { fill: `rgb(${c[0]},${c[1]},${c[2]})` }); }
          if (mode !== 'orig' && hid && step >= 4) D.rect(g, X + pc * ps * cell + 1, 30 + pr * ps * cell + 1, ps * cell - 2, ps * cell - 2, { stroke: z.col.red, w: 1 });
        }
      };
      panel(14, 'Original', 'orig');
      if (step >= 1) panel(196, step >= 2 ? 'Encoder input (visible only)' : 'Random mask', 'mask');
      if (step >= 3) panel(378, 'Decoder rebuild', 'recon');
      const vis = n * n - nMask;
      mono(g, `visible ${vis} of ${n * n} patches, encoder attention pairs ${vis * vis} instead of ${n * n * n * n}`, 14, 254, z.col.ink, { s: 11 });
      const msgs = ['A photo cut into 8 × 8 = 64 patches, as a ViT would see it.',
        `${nMask} patches (${Math.round(p.r * 100)}%) are hidden at random. A new random mask is drawn every time the photo is used.`,
        `The encoder, the big part of the network, only processes the ${vis} visible patches. The hidden ones are not even sent in.`,
        'A light decoder receives the encoded patches plus a placeholder for each hidden one and predicts their pixels. Here a neighbour average stands in for the learned decoder.',
        'The loss is the mean squared error on the hidden patches only (red outlines). After pretraining the decoder is thrown away and the encoder is kept.'];
      return `<b>${msgs[step]}</b><br>To rebuild a hidden roof the encoder must understand what a house looks like. That understanding is the representation we want.`;
    }
  });

  /* ================================================================ Chapter 6.5: pose and faces */
  def('kpheat', {
    title: 'A keypoint as a heatmap',
    sub: 'Pose networks do not output the wrist as two numbers. They output a small heatmap that should glow where the wrist is. The peak cell gives the position, a sub pixel nudge refines it, and the stride maps it back to the photo.',
    W: 560, H: 270,
    params: [
      { k: 'x', label: 'True wrist x in the photo (pixels)', type: 'range', min: 8, max: 120, step: 0.5, v: 57.5 },
      { k: 'y', label: 'True wrist y in the photo (pixels)', type: 'range', min: 8, max: 120, step: 0.5, v: 38 },
      { k: 'sig', label: 'Heatmap spread σ (cells)', type: 'range', min: 0.6, max: 3, step: 0.1, v: 1.5 },
      { k: 'noise', label: 'Network noise', type: 'range', min: 0, max: 0.4, step: 0.05, v: 0.1 }
    ],
    tips: [
      { t: 'Press Play. The plain peak is off by up to half a cell (2 pixels at stride 4). The sub pixel nudge cuts the error.', set: { x: 57.5, y: 38, sig: 1.5, noise: 0.1 }, play: true },
      { t: 'Put the wrist exactly on a cell centre, for example x = 58, y = 38. Now the plain peak is already right.', set: { x: 58, y: 38 }, play: true },
      { t: 'Raise the noise to 0.4 and shrink σ to 0.6. A sharp, noisy heatmap can put its peak on the wrong cell.', set: { noise: 0.4, sig: 0.6 }, play: true }
    ],
    startAtZero: true,
    steps: () => 4,
    speed: () => 1200,
    draw(z) {
      const { g, p, step } = z;
      const S = 4, N = 32, r = CVZ.rng(13);
      const cx = p.x / S - 0.5, cy = p.y / S - 0.5;
      const tgt = [], pred = [];
      for (let i = 0; i < N; i++) { tgt.push([]); pred.push([]); for (let j = 0; j < N; j++) { const v = Math.exp(-((j - cx) ** 2 + (i - cy) ** 2) / (2 * p.sig * p.sig)); tgt[i].push(v); pred[i].push(Math.max(0, v * 0.9 + (r() - 0.5) * 2 * p.noise)); } }
      const H = step >= 2 ? pred : tgt;
      let bi = 0, bj = 0; H.forEach((row, i) => row.forEach((v, j) => { if (v > H[bi][bj]) { bi = i; bj = j; } }));
      const cell = 7, X = 14, Y = 26;
      T(g, step >= 2 ? 'Predicted heatmap (32 × 32)' : 'Target heatmap (32 × 32)', X, 16, { b: true, s: 11.5, c: z.col.ink });
      for (let i = 0; i < N; i++) for (let j = 0; j < N; j++) { const v = clamp(H[i][j], 0, 1); D.rect(g, X + j * cell, Y + i * cell, cell, cell, { fill: `rgb(${Math.round(20 + 235 * v)},${Math.round(30 + 150 * v * v)},${Math.round(60 + 20 * v)})` }); }
      if (step >= 1) D.circle(g, X + (cx + 0.5) * cell, Y + (cy + 0.5) * cell, 4, { stroke: '#fff', w: 2 });
      if (step >= 3) D.rect(g, X + bj * cell, Y + bi * cell, cell, cell, { stroke: z.col.green, w: 2.5 });
      const nb = (i, j) => (i >= 0 && i < N && j >= 0 && j < N) ? pred[i][j] : 0;
      const dx = Math.sign(nb(bi, bj + 1) - nb(bi, bj - 1)) * 0.25, dy = Math.sign(nb(bi + 1, bj) - nb(bi - 1, bj)) * 0.25;
      const px0 = (bj + 0.5) * S, py0 = (bi + 0.5) * S, px1 = (bj + dx + 0.5) * S, py1 = (bi + dy + 0.5) * S;
      const e0 = Math.hypot(px0 - p.x, py0 - p.y), e1 = Math.hypot(px1 - p.x, py1 - p.y);
      if (step >= 4) D.circle(g, X + (bj + dx + 0.5) * cell, Y + (bi + dy + 0.5) * cell, 3, { fill: z.col.green });
      const RX = 254;
      T(g, 'From heatmap to pixels (stride 4)', RX, 30, { b: true, s: 11.5, c: z.col.ink });
      mono(g, `true wrist      (${f(p.x, 1)}, ${f(p.y, 1)})`, RX, 56, z.col.ink, { s: 11 });
      if (step >= 3) { mono(g, `peak cell       (${bj}, ${bi})`, RX, 78, z.col.ink, { s: 11 }); mono(g, `× 4 + 2       = (${f(px0, 1)}, ${f(py0, 1)})`, RX, 98, z.col.ink, { s: 11 }); mono(g, `error           ${f(e0, 2)} px`, RX, 118, z.col.red, { s: 11 }); }
      if (step >= 4) { mono(g, `nudge           (${dx > 0 ? '+' : ''}${dx}, ${dy > 0 ? '+' : ''}${dy}) cell`, RX, 146, z.col.ink, { s: 11 }); mono(g, `refined       = (${f(px1, 1)}, ${f(py1, 1)})`, RX, 166, z.col.ink, { s: 11 }); mono(g, `error           ${f(e1, 2)} px`, RX, 186, e1 <= e0 ? z.col.green : z.col.red, { s: 11, b: true }); }
      const msgs = ['The training target is a small Gaussian blob centred on the labelled wrist. The map is 4 times smaller than the photo.',
        'The white ring marks the true wrist. It usually falls between cell centres.',
        'The network predicts its own heatmap. It is close to the target but a little noisy.',
        'Taking the highest cell gives the wrist to the nearest cell, here off by a fraction of a cell.',
        'Moving a quarter cell toward the higher neighbour is a cheap sub pixel fix used by many pose models.'];
      return `<b>${msgs[step]}</b><br>Heatmaps let the network show doubt as a wider blob, which is easier to learn than two raw numbers.`;
    }
  });

  const KP = [['nose', 0.026, [100, 40]], ['left shoulder', 0.079, [76, 82]], ['right shoulder', 0.079, [124, 82]], ['left wrist', 0.062, [60, 150]], ['right wrist', 0.062, [142, 150]], ['left knee', 0.087, [84, 210]]];
  def('oks', {
    title: 'Object Keypoint Similarity (OKS), one keypoint at a time',
    sub: 'Each predicted keypoint (orange) is compared with the label (blue). The allowed error grows with the person\'s size and with how hard the keypoint is to place. A nose must be very precise, a hip much less.',
    W: 560, H: 270,
    params: [
      { k: 'err', label: 'Prediction error for every keypoint (pixels)', type: 'range', min: 0, max: 30, v: 8 },
      { k: 'area', label: 'Person area s² (pixels²)', type: 'select', v: 20000, num: true, opts: [[5000, '5,000 (far away)'], [20000, '20,000'], [80000, '80,000 (close up)']] },
      { k: 'nose', label: 'Nose error only (pixels, extra)', type: 'range', min: 0, max: 30, v: 0 }
    ],
    tips: [
      { t: 'Press Play with 8 pixel errors. Shoulders and knees score high, but the nose loses more because its σ is small.', set: { err: 8, area: 20000, nose: 0 }, play: true },
      { t: 'Keep 8 pixels but choose a far away person (area 5,000). The same pixel error now counts for much more.', set: { err: 8, area: 5000 }, play: true },
      { t: 'Set the error to 0 and add 15 pixels to the nose only. One bad keypoint lowers OKS, but the others still count.', set: { err: 0, nose: 15, area: 20000 }, play: true }
    ],
    startAtZero: true,
    steps: () => KP.length + 1,
    speed: () => 900,
    draw(z) {
      const { g, p, step } = z;
      const s = Math.sqrt(p.area);
      const res = KP.map(([n, sig, pt], i) => {
        const e = p.err + (i === 0 ? p.nose : 0), a = (i * 1.7 + 0.6);
        const pr = [pt[0] + e * Math.cos(a), pt[1] + e * Math.sin(a)];
        const k = 2 * sig, oks = Math.exp(-(e * e) / (2 * p.area * k * k));
        return { n, sig, pt, pr, e, k, oks };
      });
      const X = 20, Y = 10;
      const sk = [[1, 2], [1, 3], [2, 4], [1, 5]];
      [[0, 1], [0, 2], [1, 2], [1, 3], [2, 4], [1, 5]].forEach(([a, b]) => D.line(g, X + res[a].pt[0], Y + res[a].pt[1], X + res[b].pt[0], Y + res[b].pt[1], z.col.line, 2));
      res.forEach((o, i) => {
        const on = i < step;
        const rad = Math.min(60, s * o.k);
        if (on) D.circle(g, X + o.pt[0], Y + o.pt[1], rad, { stroke: z.col.cv, w: 1 });
        D.circle(g, X + o.pt[0], Y + o.pt[1], 4.5, { fill: z.col.cv });
        if (on) { D.circle(g, X + o.pr[0], Y + o.pr[1], 4, { fill: z.col.orange }); D.line(g, X + o.pt[0], Y + o.pt[1], X + o.pr[0], Y + o.pr[1], z.col.orange, 1.5); }
      });
      const RX = 262;
      T(g, 'keypoint', RX, 24, { b: true, s: 11.5, c: z.col.ink }); T(g, 'σ', RX + 112, 24, { b: true, s: 11.5, c: z.col.ink }); T(g, 'd (px)', RX + 150, 24, { b: true, s: 11.5, c: z.col.ink }); T(g, 'score', RX + 214, 24, { b: true, s: 11.5, c: z.col.ink });
      res.forEach((o, i) => {
        const y = 48 + i * 24, on = i < step;
        T(g, o.n, RX, y, { s: 11, c: on ? z.col.ink : z.col.ink2 });
        mono(g, o.sig.toFixed(3), RX + 112, y, z.col.ink2, { s: 10.5 });
        if (on) { mono(g, f(o.e, 1), RX + 150, y, z.col.ink, { s: 10.5 }); mono(g, o.oks.toFixed(3), RX + 214, y, o.oks > 0.75 ? z.col.green : o.oks > 0.5 ? z.col.orange : z.col.red, { s: 10.5, b: true }); }
      });
      const mean = res.reduce((a, o) => a + o.oks, 0) / res.length;
      if (step > KP.length) mono(g, `OKS = average = ${mean.toFixed(3)}`, RX, 48 + KP.length * 24 + 10, z.col.ink, { b: true, s: 12 });
      let msg = 'Blue dots are the labels. Press Play to score each predicted keypoint.';
      if (step > 0 && step <= KP.length) { const o = res[step - 1]; msg = `${o.n[0].toUpperCase() + o.n.slice(1)}: off by ${f(o.e, 1)} pixels. Its score is exp(−d² ÷ (2 s² k²)) = ${o.oks.toFixed(3)}, with k = 2σ = ${o.k.toFixed(3)}.`; }
      if (step > KP.length) msg = `OKS is the average over the visible keypoints: ${mean.toFixed(3)}. At the 0.5 threshold this pose ${mean >= 0.5 ? 'counts as correct' : 'is a miss'}, at 0.75 it ${mean >= 0.75 ? 'is still correct' : 'is a miss'}.`;
      return `<b>${msg}</b><br>The circle around each label shows the distance where its score falls to about 0.61. It is bigger for big people and for hard keypoints. This chart uses 6 of the 17 COCO keypoints.`;
    }
  });

  def('facematch', {
    title: 'Face verification: one threshold, two kinds of mistake',
    sub: 'Pairs of face photos are turned into embeddings and compared with cosine similarity. Pairs of the same person (green) should score high, pairs of different people (red) low. A threshold decides yes or no.',
    W: 560, H: 270,
    params: [
      { k: 'thr', label: 'Threshold (accept if similarity is at least this)', type: 'range', min: 0, max: 0.9, step: 0.02, v: 0.4 },
      { k: 'sep', label: 'How good the model is (gap between the groups)', type: 'range', min: 0.1, max: 0.6, step: 0.05, v: 0.4 },
      { k: 'hard', label: 'Hard test set (twins, poor light, old photos)', type: 'check', v: false }
    ],
    tips: [
      { t: 'Press Play. With a good model and threshold 0.4, both error rates are small.', set: { thr: 0.4, sep: 0.4, hard: false }, play: true },
      { t: 'Raise the threshold to 0.6. Strangers are almost never let in, but more real owners are turned away. A bank might choose this.', set: { thr: 0.6 }, play: true },
      { t: 'Tick the hard test set. The groups overlap more, and no threshold avoids both mistakes. Always test on photos like the ones you will meet.', set: { hard: true, thr: 0.4 }, play: true }
    ],
    startAtZero: true,
    steps: () => 4,
    speed: () => 1200,
    draw(z) {
      const { g, p, step } = z;
      const r = CVZ.rng(31), spread = p.hard ? 0.16 : 0.1;
      const gen = Array.from({ length: 300 }, () => clamp(0.15 + p.sep + CVZ.gauss(r) * spread * 1.1, -1, 1));
      const imp = Array.from({ length: 300 }, () => clamp(0.12 + CVZ.gauss(r) * spread + (p.hard && r() < 0.08 ? 0.3 : 0), -1, 1));
      const bins = 30, lo = -0.3, hi = 1, bw = (hi - lo) / bins;
      const hist = a => { const h = new Array(bins).fill(0); a.forEach(v => { const k = Math.floor((v - lo) / bw); if (k >= 0 && k < bins) h[k]++; }); return h; };
      const hg = hist(gen), hi2 = hist(imp), mx = Math.max(...hg, ...hi2);
      const m = D.axes(g, z, [46, 20, 300, 190], [lo, hi], [0, mx], { nx: 4, ny: 2, xl: 'cosine similarity of the pair', yl: 'pairs', fx: v => f(v, 2), fy: v => Math.round(v) });
      const drawH = (h, col) => h.forEach((c, k) => { if (c) { g.save(); g.globalAlpha = 0.55; D.rect(g, m.sx(lo + k * bw), m.sy(c), 300 / bins - 1, m.sy(0) - m.sy(c), { fill: col }); g.restore(); } });
      if (step >= 1) drawH(hg, z.col.green);
      if (step >= 2) drawH(hi2, z.col.red);
      if (step >= 3) { D.line(g, m.sx(p.thr), 20, m.sx(p.thr), 210, z.col.ink, 2.5, [5, 3]); T(g, 'threshold', m.sx(p.thr) + 4, 32, { s: 11, b: true, c: z.col.ink }); }
      const far = imp.filter(v => v >= p.thr).length / imp.length, frr = gen.filter(v => v < p.thr).length / gen.length;
      const RX = 388;
      T(g, 'Results', RX, 30, { b: true, s: 12, c: z.col.ink });
      if (step >= 4) {
        mono(g, `false accept ${f(far * 100, 1)}%`, RX, 56, z.col.red, { s: 11.5, b: true });
        T(g, 'strangers let in', RX, 74, { s: 10.5, c: z.col.ink2 });
        mono(g, `false reject ${f(frr * 100, 1)}%`, RX, 104, z.col.green, { s: 11.5, b: true });
        T(g, 'owners turned away', RX, 122, { s: 10.5, c: z.col.ink2 });
      }
      const msgs = ['Each pair of photos gives one similarity score. Press Play to see 300 pairs of each kind.',
        'Green: two photos of the same person. A good model puts these near the top of the scale.',
        'Red: photos of two different people. They should sit low, but some look alike.',
        `Every pair at or right of the line is accepted as the same person, every pair left of it is rejected.`,
        `False accepts (red right of the line) are ${f(far * 100, 1)}% and false rejects (green left of it) ${f(frr * 100, 1)}%. Moving the line trades one for the other.`];
      return `<b>${msgs[step]}</b><br>The scores here are simulated. Real systems pick the threshold from a test set, for example for a false accept rate of 1 in 10,000.`;
    }
  });

  def('arcmargin', {
    title: 'ArcFace: add a margin to the angle',
    sub: 'Face features and class centres live on a circle. Normal SoftMax only needs the feature to be a little closer to its own centre. ArcFace adds an angle m during training, so the feature must be much closer, which packs each person tightly.',
    W: 560, H: 270,
    params: [
      { k: 'th', label: 'Angle θ to own centre (degrees)', type: 'range', min: 0, max: 80, v: 35 },
      { k: 'm', label: 'Margin m (degrees)', type: 'range', min: 0, max: 40, v: 29 },
      { k: 's', label: 'Scale s', type: 'range', min: 8, max: 64, step: 8, v: 64 }
    ],
    tips: [
      { t: 'Press Play with θ = 35° and m = 29° (about 0.5 radians, the ArcFace paper setting). The loss stays high, so training keeps pulling the feature in.', set: { th: 35, m: 29, s: 64 }, play: true },
      { t: 'Set the margin to 0. This is plain SoftMax on angles. At 35° the feature already wins clearly and the loss is tiny, so learning stops early.', set: { m: 0 }, play: true },
      { t: 'Move θ to 5°. Even with the margin, a feature this close gets a low loss. That is the tight cluster ArcFace wants.', set: { th: 5, m: 29 }, play: true }
    ],
    startAtZero: true,
    steps: () => 3,
    speed: () => 1300,
    draw(z) {
      const { g, p, step } = z;
      const cx = 130, cy = 140, R = 100, d = Math.PI / 180;
      const own = 30 * d, other = own + 100 * d, feat = own + p.th * d;
      D.circle(g, cx, cy, R, { stroke: z.col.line, w: 1.5 });
      D.arrow(g, cx, cy, cx + R * Math.cos(own), cy - R * Math.sin(own), z.col.cv, 3); T(g, 'W own', cx + (R + 8) * Math.cos(own), cy - (R + 8) * Math.sin(own) + 4, { s: 11, b: true, c: z.col.cv });
      D.arrow(g, cx, cy, cx + R * Math.cos(other), cy - R * Math.sin(other), z.col.red, 3); T(g, 'W other', cx + (R + 10) * Math.cos(other), cy - (R + 10) * Math.sin(other), { s: 11, b: true, c: z.col.red, a: 'right' });
      D.arrow(g, cx, cy, cx + R * 0.9 * Math.cos(feat), cy - R * 0.9 * Math.sin(feat), z.col.ink, 2.5); T(g, 'x', cx + R * 0.95 * Math.cos(feat) + 4, cy - R * 0.95 * Math.sin(feat) - 4, { s: 12, b: true, c: z.col.ink });
      if (step >= 2) { g.save(); g.fillStyle = z.col.orange; g.globalAlpha = 0.3; g.beginPath(); g.moveTo(cx, cy); g.arc(cx, cy, R * 0.6, -feat - p.m * d, -feat, false); g.closePath(); g.fill(); g.restore(); }
      const thO = (100 - p.th) * d;
      const plainOwn = p.s * Math.cos(p.th * d), arcOwn = p.s * Math.cos(Math.min(Math.PI, (p.th + p.m) * d)), oth = p.s * Math.cos(Math.abs(thO));
      const pPlain = 1 / (1 + Math.exp(oth - plainOwn)), pArc = 1 / (1 + Math.exp(oth - arcOwn));
      const RX = 270;
      T(g, 'Logits and loss (two classes)', RX, 26, { b: true, s: 11.5, c: z.col.ink });
      mono(g, `angle to own    θ = ${p.th}°`, RX, 52, z.col.ink, { s: 11 });
      mono(g, `angle to other    = ${100 - p.th}°`, RX, 70, z.col.ink, { s: 11 });
      if (step >= 1) { mono(g, `plain: s cos θ        = ${f(plainOwn, 2)}`, RX, 98, z.col.cv, { s: 11 }); mono(g, `other: s cos θ'       = ${f(oth, 2)}`, RX, 116, z.col.red, { s: 11 }); mono(g, `plain loss            = ${f(-Math.log(pPlain), 4)}`, RX, 134, z.col.cv, { s: 11, b: true }); }
      if (step >= 2) { mono(g, `ArcFace: s cos(θ + m) = ${f(arcOwn, 2)}`, RX, 162, z.col.orange, { s: 11 }); mono(g, `ArcFace loss          = ${f(-Math.log(pArc), 4)}`, RX, 180, z.col.orange, { s: 11, b: true }); }
      if (step >= 3) T(g, pArc < 0.99 ? 'Training still pulls x toward its centre.' : 'x is close enough even with the margin.', RX, 210, { s: 11.5, b: true, c: z.col.ink });
      const msgs = ['The feature x of one face photo sits at angle θ from its own class centre and further from another person\'s centre.',
        'Plain SoftMax uses s cos θ as the logit. Here the feature already wins, so the loss is small.',
        `ArcFace adds the margin to the angle before taking the cosine. The own logit drops to ${f(arcOwn, 2)}, so the loss rises.`,
        'To bring the loss down again, the network must make θ much smaller. Every face of a person is squeezed close to that person\'s centre.'];
      return `<b>${msgs[step]}</b><br><span class="big">logit = s · cos(θ + m)</span> for the true class during training only. At test time faces are compared by plain cosine similarity.`;
    }
  });

  /* ================================================================ Chapter 6.6: OCR, barcodes and documents */
  const ctcCollapse = (s, mode) => {
    const out = [], acts = [];
    let prev = null;
    for (const ch of s) {
      if (mode === 'merge' && ch === '-') { acts.push('skip'); continue; }
      if (ch === prev) acts.push('merge');
      else if (ch === '-') acts.push('blank');
      else { acts.push('keep'); out.push(ch); }
      prev = ch;
    }
    return { out: out.join(''), acts };
  };
  def('ctcgreedy', {
    title: 'CTC decoding: merge repeats, then drop blanks',
    sub: 'A text line is cut into thin vertical slices (frames). For each frame the network picks its best letter or the blank "-". The CTC rule turns that frame string into the final text.',
    W: 560, H: 270,
    params: [
      { k: 'seq', label: 'Best symbol per frame ("-" is the blank)', type: 'text', v: 'hh-e-ll-ll-oo-' },
      { k: 'mode', label: 'Rule', type: 'select', v: 'ctc', opts: [['ctc', 'CTC: merge repeats, then drop blanks'], ['merge', 'No blank symbol: just merge repeats']] }
    ],
    tips: [
      { t: 'Press Play. The two l blocks are split by a blank, so both survive and you get "hello".', set: { seq: 'hh-e-ll-ll-oo-', mode: 'ctc' }, play: true },
      { t: 'Choose "No blank symbol". The l blocks now touch and merge into one, so the word becomes "helo". That is why CTC needs the blank.', set: { mode: 'merge' }, play: true },
      { t: 'Type --cc-aaa--tt- and Play. Many different frame strings give the same word "cat".', set: { seq: '--cc-aaa--tt-', mode: 'ctc' }, play: true }
    ],
    startAtZero: true,
    steps(z) { return Math.min(24, String(z.p.seq).length); },
    speed: () => 650,
    draw(z) {
      const { g, p, step } = z;
      const s = String(p.seq).slice(0, 24).split('');
      const { acts } = ctcCollapse(s, p.mode);
      const n = s.length || 1, cw = Math.min(30, 528 / n), X = (560 - cw * n) / 2, Y = 40;
      T(g, 'Frames from left to right across the text line', X, 26, { b: true, s: 11.5, c: z.col.ink });
      const colOf = a => a === 'keep' ? z.col.green : a === 'merge' ? z.col.orange : z.col.ink2;
      let out = '';
      s.forEach((ch, i) => {
        const on = i < step, a = acts[i];
        D.rect(g, X + i * cw, Y, cw - 2, 34, { fill: on ? z.col.bg : z.col.surf, stroke: i === step - 1 ? z.col.cv : z.col.line, w: i === step - 1 ? 2.5 : 1 });
        mono(g, ch, X + i * cw + cw / 2 - 1, Y + 22, ch === '-' ? z.col.ink2 : z.col.ink, { s: 13, b: true, a: 'center' });
        if (on) {
          D.circle(g, X + i * cw + cw / 2 - 1, Y + 48, 5, { fill: colOf(a) });
          if (a === 'keep') out += ch;
        }
      });
      const k = step ? acts[step - 1] : null, ch = step ? s[step - 1] : '';
      D.circle(g, 30, 128, 5, { fill: z.col.green }); T(g, 'new letter, keep it', 42, 132, { s: 11, c: z.col.ink });
      D.circle(g, 190, 128, 5, { fill: z.col.orange }); T(g, 'same as the frame before, merge', 202, 132, { s: 11, c: z.col.ink });
      D.circle(g, 410, 128, 5, { fill: z.col.ink2 }); T(g, 'blank, drop it', 422, 132, { s: 11, c: z.col.ink });
      T(g, 'Text so far', 30, 172, { b: true, s: 12, c: z.col.ink });
      D.rect(g, 30, 182, 500, 40, { fill: z.col.bg, stroke: z.col.line });
      mono(g, out || ' ', 44, 208, z.col.cv, { s: 18, b: true });
      if (step === z.n) T(g, `Final text: "${out}" from ${n} frames`, 30, 248, { s: 12, b: true, c: z.col.ink });
      let msg;
      if (!step) msg = 'Each box is one frame, the best symbol the network saw in that thin slice. Press Play to read them in order.';
      else if (k === 'skip') msg = 'Without a blank symbol the frame string has no gaps. This dash is ignored here, so neighbours of the same letter touch.';
      else if (k === 'keep') msg = `Frame ${step} shows "${ch}", which differs from the frame before. It starts a new letter and is kept.`;
      else if (k === 'merge') msg = `Frame ${step} repeats "${ch}". One letter usually spans several frames, so repeats are merged into one.`;
      else msg = `Frame ${step} is the blank. It means no letter here, and it also separates two copies of the same letter.`;
      return `<b>${msg}</b><br><span class="big">collapse: merge repeats, then remove "-"</span>. Greedy decoding takes the top symbol per frame and applies this rule once.`;
    }
  });

  def('ctcpaths', {
    title: 'CTC loss: add up every path that spells the word',
    sub: 'The network never says which frame holds which letter. CTC lists every frame string that collapses to the right word, multiplies the per frame probabilities along each one, and adds them up.',
    W: 560, H: 270,
    params: [
      { k: 'lab', label: 'Target word', type: 'select', v: 'ab', opts: [['a', 'a'], ['ab', 'ab'], ['aa', 'aa'], ['hi', 'hi'], ['cat', 'cat']] },
      { k: 'T', label: 'Number of frames T', type: 'range', min: 1, max: 6, v: 4 },
      { k: 'pb', label: 'Probability of blank in every frame', type: 'range', min: 0.1, max: 0.8, step: 0.05, v: 0.4 }
    ],
    tips: [
      { t: 'Press Play with "ab" over 4 frames. Every listed path collapses to "ab", and their probabilities add up.', set: { lab: 'ab', T: 4, pb: 0.4 }, play: true },
      { t: 'Choose "aa" and 2 frames. There are no paths at all, because two a letters need a blank between them, so at least 3 frames.', set: { lab: 'aa', T: 2 }, play: true },
      { t: 'Choose "cat" with 6 frames. The number of paths grows fast. Real CTC uses a clever table (the forward algorithm) instead of listing them.', set: { lab: 'cat', T: 6 }, play: true }
    ],
    startAtZero: true,
    work(p) {
      const lab = String(p.lab), letters = [...new Set(lab.split(''))], A = ['-', ...letters], T0 = p.T;
      const pl = (1 - p.pb) / letters.length, paths = [];
      const total = Math.pow(A.length, T0);
      for (let i = 0; i < total; i++) {
        let x = i, s = '';
        for (let t = 0; t < T0; t++) { s += A[x % A.length]; x = Math.floor(x / A.length); }
        if (ctcCollapse(s.split(''), 'ctc').out === lab) {
          let pr = 1; for (const c of s) pr *= c === '-' ? p.pb : pl;
          paths.push([s, pr]);
        }
      }
      paths.sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1));
      return { paths, pl, sum: paths.reduce((a, b) => a + b[1], 0) };
    },
    steps(z) { return Math.min(30, this.work(z.p).paths.length) + 1; },
    speed: z => z.n > 20 ? 260 : 550,
    draw(z) {
      const { g, p, step } = z;
      const { paths, pl, sum } = this.work(p);
      const shown = Math.min(step, paths.length, 30);
      T(g, `Paths that collapse to "${p.lab}" (most likely first)`, 14, 24, { b: true, s: 11.5, c: z.col.ink });
      let run = 0;
      for (let i = 0; i < shown; i++) {
        const col = Math.floor(i / 10), row = i % 10;
        run += paths[i][1];
        mono(g, `${paths[i][0]}  ${f(paths[i][1], 4)}`, 14 + col * 132, 50 + row * 19, i === shown - 1 ? z.col.cv : z.col.ink, { s: 11, b: i === shown - 1 });
      }
      if (!paths.length) T(g, 'No frame string of this length can spell the word.', 14, 60, { s: 12, b: true, c: z.col.red });
      const RX = 410;
      T(g, 'Per frame', RX, 50, { b: true, s: 11.5, c: z.col.ink });
      mono(g, `p(-) = ${f(p.pb, 2)}`, RX, 70, z.col.ink, { s: 11 });
      mono(g, `p(letter) = ${f(pl, 3)}`, RX, 88, z.col.ink, { s: 11 });
      T(g, 'Running total', RX, 120, { b: true, s: 11.5, c: z.col.ink });
      mono(g, `${shown} of ${paths.length} paths`, RX, 140, z.col.ink, { s: 11 });
      mono(g, `sum = ${f(run, 4)}`, RX, 158, z.col.cv, { s: 11, b: true });
      const done = step === z.n;
      if (done && paths.length) { mono(g, `P(word) = ${f(sum, 4)}`, RX, 190, z.col.green, { s: 11, b: true }); mono(g, `loss = ${f(-Math.log(sum), 3)}`, RX, 210, z.col.green, { s: 11, b: true }); }
      if (paths.length > 30 && done) T(g, `(only the first 30 are listed)`, RX, 232, { s: 10.5, c: z.col.ink2 });
      let msg;
      if (!paths.length) msg = 'There is no valid path, so the probability of the word is 0 and the loss would be infinite. Add frames.';
      else if (!step) msg = `There are ${paths.length} frame strings of length ${p.T} that collapse to "${p.lab}". Press Play to add them one by one.`;
      else if (!done) msg = `Path ${shown} multiplies one probability per frame and is added to the total.`;
      else msg = `All paths together give P("${p.lab}") = ${f(sum, 4)}. Training lowers −log of this sum, so every good alignment gains a little.`;
      return `<b>${msg}</b><br><span class="big">L<sub>CTC</sub> = −log Σ<sub>paths</sub> Π<sub>t</sub> p(symbol<sub>t</sub>)</span>`;
    }
  });

  def('cerdist', {
    title: 'Character error rate with edit distance',
    sub: 'How wrong is an OCR result? Count the fewest single letter changes (swap, insert, delete) that turn it into the true text, then divide by the length of the true text.',
    W: 560, H: 270,
    params: [
      { k: 'ref', label: 'True text', type: 'text', v: 'INVOICE 26' },
      { k: 'hyp', label: 'What the OCR read', type: 'text', v: 'lNV0ICE26' },
      { k: 'ans', label: 'Show the answer', type: 'check', v: false, reveal: true }
    ],
    tips: [
      { t: 'Press Play. The table fills one row at a time. Each cell is the cheapest way to match the first letters of both strings.', set: { ref: 'INVOICE 26', hyp: 'lNV0ICE26', ans: false }, play: true },
      { t: 'Work out the bottom right cell yourself, then tick Show the answer. l for I and 0 for O are swaps, and the lost space is a delete.', set: { ans: true } },
      { t: 'Type the same text in both boxes. Every step is free and the error rate is 0.', set: { ref: 'CHEQUE', hyp: 'CHEQUE', ans: true }, play: true }
    ],
    startAtZero: true,
    steps(z) { return Math.min(12, String(z.p.ref).length) + 1; },
    speed: () => 700,
    draw(z) {
      const { g, p, step } = z;
      const a = String(p.ref).slice(0, 12), b = String(p.hyp).slice(0, 12), m = a.length, n = b.length;
      const Dt = [];
      for (let i = 0; i <= m; i++) { Dt.push([]); for (let j = 0; j <= n; j++) Dt[i].push(i === 0 ? j : j === 0 ? i : 0); }
      for (let i = 1; i <= m; i++) for (let j = 1; j <= n; j++) Dt[i][j] = Math.min(Dt[i - 1][j] + 1, Dt[i][j - 1] + 1, Dt[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      const c = Math.min(26, 220 / (m + 2), 330 / (n + 2)), X = 14 + c, Y = 18 + c;
      for (let j = 0; j < n; j++) mono(g, b[j] === ' ' ? '_' : b[j], X + (j + 1.5) * c, Y - 6, z.col.orange, { s: Math.min(12, c * 0.6), b: true, a: 'center' });
      for (let i = 0; i < m; i++) mono(g, a[i] === ' ' ? '_' : a[i], X - c / 2, Y + (i + 1.5) * c + 4, z.col.cv, { s: Math.min(12, c * 0.6), b: true, a: 'center' });
      for (let i = 0; i <= m; i++) for (let j = 0; j <= n; j++) {
        const show = i <= step, last = i === m && j === n;
        D.rect(g, X + j * c, Y + i * c, c - 1, c - 1, { fill: i === step && step <= m ? z.col.bg : z.col.surf, stroke: last ? z.col.green : z.col.line, w: last ? 2 : 1 });
        if (show && !(last && !p.ans)) mono(g, String(Dt[i][j]), X + (j + 0.5) * c, Y + (i + 0.5) * c + 4, z.col.ink, { s: Math.min(11, c * 0.5), a: 'center' });
        if (show && last && !p.ans) mono(g, '?', X + (j + 0.5) * c, Y + (i + 0.5) * c + 4, z.col.green, { s: Math.min(12, c * 0.55), b: true, a: 'center' });
      }
      const RX = 380, d = Dt[m][n];
      T(g, 'Score', RX, 34, { b: true, s: 12, c: z.col.ink });
      mono(g, `true length N = ${m}`, RX, 58, z.col.cv, { s: 11 });
      mono(g, `OCR length    = ${n}`, RX, 78, z.col.orange, { s: 11 });
      if (step > m) {
        mono(g, `edits = ${p.ans ? d : '?'}`, RX, 110, z.col.ink, { s: 11.5, b: true });
        mono(g, `CER = ${p.ans ? f(d / Math.max(1, m) * 100, 1) + '%' : '?'}`, RX, 132, z.col.green, { s: 11.5, b: true });
      }
      T(g, 'Each cell takes the cheapest of', RX, 168, { s: 10.5, c: z.col.ink2 });
      T(g, 'above + 1 (a letter was lost)', RX, 186, { s: 10.5, c: z.col.ink2 });
      T(g, 'left + 1 (an extra letter)', RX, 204, { s: 10.5, c: z.col.ink2 });
      T(g, 'diagonal + 0 or 1 (match or swap)', RX, 222, { s: 10.5, c: z.col.ink2 });
      let msg;
      if (!step) msg = 'The top row and left column count how many letters you would add or delete to match an empty string.';
      else if (step <= m) msg = `Row ${step} compares the true letter "${a[step - 1]}" with every prefix of the OCR text.`;
      else msg = p.ans ? `The bottom right cell says ${d} edits, so CER = ${d} ÷ ${m} = ${f(d / Math.max(1, m) * 100, 1)}%.` : 'The bottom right cell holds the answer. Work it out, then tick Show the answer.';
      return `<b>${msg}</b><br><span class="big">CER = (substitutions + deletions + insertions) ÷ N</span>. Word error rate uses the same table with words in place of letters.`;
    }
  });

  def('qrlevel', {
    title: 'QR codes survive damage with error correction',
    sub: 'A QR code stores extra Reed Solomon check data. The level chosen when the code is made decides how much of it can be lost and still be read: about 7% (L), 15% (M), 25% (Q) or 30% (H).',
    W: 560, H: 270,
    params: [
      { k: 'lvl', label: 'Error correction level', type: 'select', v: 'M', opts: [['L', 'L (about 7%)'], ['M', 'M (about 15%)'], ['Q', 'Q (about 25%)'], ['H', 'H (about 30%)']] },
      { k: 'dmg', label: 'Damage: share of the data covered (%)', type: 'range', min: 0, max: 45, v: 12 },
      { k: 'where', label: 'Where is the damage', type: 'select', v: 'mid', opts: [['mid', 'Middle of the code (a sticker or logo)'], ['corner', 'Over a corner finder square']] }
    ],
    tips: [
      { t: 'Press Play. 12% damage is within level M, so the phone still reads the code.', set: { lvl: 'M', dmg: 12, where: 'mid' }, play: true },
      { t: 'Raise the damage to 20%. Level M gives up, but switch to H and it reads again. Shops that print a logo on the code choose H.', set: { dmg: 20, lvl: 'H' }, play: true },
      { t: 'Move the damage over a corner finder. Even small damage can stop the phone from finding the code at all, because the finders are not protected by the check data.', set: { where: 'corner', dmg: 8, lvl: 'H' }, play: true }
    ],
    startAtZero: true,
    steps: () => 3,
    speed: () => 1200,
    draw(z) {
      const { g, p, step } = z;
      const N = 25, c = 8.4, X = 16, Y = 24, r = CVZ.rng(7);
      const cap = { L: 7, M: 15, Q: 25, H: 30 }[p.lvl];
      const finder = (i, j) => { const f1 = (a, b) => a >= 0 && a < 7 && b >= 0 && b < 7; return f1(i, j) || f1(i, j - 18) || f1(i - 18, j); };
      const finderOn = (i, j) => { const q = (a, b) => { const m = Math.max(Math.abs(a - 3), Math.abs(b - 3)); return m !== 2; }; if (i < 7 && j < 7) return q(i, j); if (i < 7) return q(i, j - 18); return q(i - 18, j); };
      D.rect(g, X - 6, Y - 6, N * c + 12, N * c + 12, { fill: '#ffffff' });
      for (let i = 0; i < N; i++) for (let j = 0; j < N; j++) {
        const on = finder(i, j) ? finderOn(i, j) : r() < 0.5;
        if (on) D.rect(g, X + j * c, Y + i * c, c, c, { fill: '#111827' });
      }
      const rad = Math.sqrt(p.dmg / 100 * N * N / Math.PI) * c;
      const cx = p.where === 'mid' ? X + N * c / 2 : X + 3.5 * c, cy = p.where === 'mid' ? Y + N * c / 2 : Y + 3.5 * c;
      if (step >= 1 && p.dmg > 0) { g.save(); g.globalAlpha = 0.85; D.circle(g, cx, cy, rad, { fill: z.col.orange }); g.restore(); }
      const findHit = p.where === 'corner' && p.dmg >= 3;
      const ok = !findHit && p.dmg <= cap;
      const RX = 262;
      T(g, 'What the reader checks', RX, 34, { b: true, s: 12, c: z.col.ink });
      mono(g, `level ${p.lvl} can rebuild ≈ ${cap}%`, RX, 60, z.col.ink, { s: 11.5 });
      if (step >= 1) mono(g, `damage covers      ${p.dmg}%`, RX, 82, z.col.orange, { s: 11.5 });
      if (step >= 2) mono(g, p.where === 'corner' ? `finder square hit: ${findHit ? 'yes' : 'no'}` : 'all 3 finders visible', RX, 104, findHit ? z.col.red : z.col.ink, { s: 11.5 });
      if (step >= 3) {
        D.rect(g, RX, 126, 270, 40, { fill: ok ? z.col.green : z.col.red });
        T(g, ok ? 'Read correctly' : 'Cannot be read', RX + 135, 152, { s: 15, b: true, c: '#ffffff', a: 'center' });
      }
      T(g, 'Higher levels store more check data,', RX, 196, { s: 10.5, c: z.col.ink2 });
      T(g, 'so the same message needs a bigger grid.', RX, 214, { s: 10.5, c: z.col.ink2 });
      T(g, 'The black and white ratio 1:1:3:1:1 across', RX, 236, { s: 10.5, c: z.col.ink2 });
      T(g, 'each finder lets a phone spot it at any angle.', RX, 254, { s: 10.5, c: z.col.ink2 });
      const msgs = ['This is a 25 × 25 grid of modules. The three big squares in the corners are the finder patterns.',
        p.dmg ? `A stain now covers about ${p.dmg}% of the code.` : 'There is no damage yet. Move the slider to add some.',
        findHit ? 'The stain sits on a finder square, so the phone may not even find the code.' : 'All three finders are visible, so the phone can locate the grid and read every module.',
        ok ? `The damage fits inside what level ${p.lvl} can rebuild, so Reed Solomon fixes the missing bits.` : findHit ? 'The code was never located. Keep finders and the quiet white border clear.' : `The damage is more than level ${p.lvl} can rebuild, so decoding fails.`];
      return `<b>${msgs[step]}</b><br>This picture is simplified. Real decoders count damaged codewords, not area, but the trade off is the same.`;
    }
  });

  /* ================================================================ Chapter 8.2: generative models */
  const sched = (kind, T) => {
    const ab = [1];
    if (kind === 'cos') {
      const fc = t => Math.cos(((t / T) + 0.008) / 1.008 * Math.PI / 2) ** 2;
      for (let t = 1; t <= T; t++) ab.push(fc(t) / fc(0));
    } else {
      let a = 1;
      for (let t = 1; t <= T; t++) { const b = 1e-4 + (0.02 - 1e-4) * (t - 1) / (T - 1); a *= 1 - b; ab.push(a); }
    }
    return ab;
  };
  const GEN_IMG = (() => { /* a 16 x 16 smiley made of grey values from -1 to 1 */
    const N = 16, img = [];
    for (let i = 0; i < N; i++) { img.push([]); for (let j = 0; j < N; j++) {
      const dx = j - 7.5, dy = i - 7.5, r = Math.hypot(dx, dy);
      let v = r < 7 ? 0.7 : -0.9;
      if (Math.hypot(j - 5, i - 5.5) < 1.3 || Math.hypot(j - 10, i - 5.5) < 1.3) v = -0.9;
      if (i >= 9 && i <= 10.5 && Math.abs(dx) < 4 && r > 3) v = -0.9;
      img[i].push(v);
    } }
    return img;
  })();
  const toGrey = v => clamp(Math.round((v + 1) * 127.5), 0, 255);
  def('fwdnoise', {
    title: 'Forward diffusion: add noise a little at a time',
    sub: 'Training images are slowly turned into pure noise. Thanks to a closed form, any step t can be made in one jump: keep √ᾱ<sub>t</sub> of the picture and add √(1 − ᾱ<sub>t</sub>) of noise.',
    W: 560, H: 270,
    params: [
      { k: 'kind', label: 'Noise schedule', type: 'select', v: 'lin', opts: [['lin', 'Linear β from 0.0001 to 0.02 (DDPM)'], ['cos', 'Cosine (Nichol and Dhariwal)']] },
      { k: 'T', label: 'Total steps T', type: 'select', v: 1000, num: true, opts: [[100, '100'], [1000, '1000']] },
      { k: 'seed', label: 'Noise seed', type: 'range', min: 1, max: 9, v: 3 }
    ],
    tips: [
      { t: 'Press Play with the linear schedule. By the middle steps the face is almost gone, and the curve shows why: ᾱ falls fast.', set: { kind: 'lin', T: 1000 }, play: true },
      { t: 'Switch to the cosine schedule. The picture survives longer, so the network gets more useful middle steps to learn from.', set: { kind: 'cos' }, play: true },
      { t: 'Change the seed. The noise pattern changes but the amount of noise at each step stays the same, because it is set by the schedule.', set: { seed: 7 }, play: true }
    ],
    startAtZero: true,
    steps: () => 5,
    speed: () => 1000,
    draw(z) {
      const { g, p, step } = z;
      const T0 = p.T, ab = sched(p.kind, T0), ts = [0, 0.1, 0.25, 0.5, 0.75, 1].map(x => Math.round(x * T0));
      const r = CVZ.rng(p.seed * 17), noise = GEN_IMG.map(row => row.map(() => CVZ.gauss(r)));
      const c = 4.6;
      ts.forEach((t, k) => {
        const X = 12 + k * 90, Y = 30, a = ab[t];
        if (k > step) { D.rect(g, X, Y, 16 * c, 16 * c, { stroke: z.col.line, dash: [3, 3] }); return; }
        const im = GEN_IMG.map((row, i) => row.map((v, j) => toGrey(Math.sqrt(a) * v + Math.sqrt(1 - a) * noise[i][j])));
        D.image(g, im, X, Y, c);
        D.rect(g, X, Y, 16 * c, 16 * c, { stroke: k === step ? z.col.cv : z.col.line, w: k === step ? 2.5 : 1 });
        T(g, `t = ${t}`, X + 8 * c, Y + 16 * c + 16, { s: 11, b: true, a: 'center', c: z.col.ink });
        mono(g, `ᾱ ${f(a, 3)}`, X + 8 * c, Y + 16 * c + 32, z.col.ink2, { s: 10.5, a: 'center' });
      });
      const m = D.axes(g, z, [60, 160, 300, 80], [0, T0], [0, 1], { nx: 4, ny: 2, fx: v => Math.round(v), fy: v => f(v, 1) });
      D.curve(g, x => ab[Math.round(x)], [0, T0], m, z.col.cv, 2);
      D.curve(g, x => 1 - ab[Math.round(x)], [0, T0], m, z.col.orange, 2, 200, [4, 3]);
      D.circle(g, m.sx(ts[step]), m.sy(ab[ts[step]]), 4, { fill: z.col.cv });
      T(g, 'ᾱ', 18, 182, { s: 12, b: true, c: z.col.cv });
      T(g, 'signal kept ᾱ (solid)', 380, 176, { s: 11, c: z.col.cv, b: true });
      T(g, 'noise share 1 − ᾱ (dashed)', 380, 196, { s: 11, c: z.col.orange, b: true });
      const a = ab[ts[step]];
      mono(g, `√ᾱ = ${f(Math.sqrt(a), 3)}`, 380, 222, z.col.ink, { s: 11 });
      mono(g, `√(1 − ᾱ) = ${f(Math.sqrt(1 - a), 3)}`, 380, 240, z.col.ink, { s: 11 });
      const msgs = ['Step 0 is the clean training picture, a small 16 × 16 face.',
        `At t = ${ts[1]} only a little noise has been mixed in. The face is easy to see.`,
        `At t = ${ts[2]} the picture keeps ${f(Math.sqrt(a) * 100, 0)}% of its strength.`,
        `Half way, at t = ${ts[3]}, the noise is stronger than the face.`,
        `At t = ${ts[4]} almost nothing of the face is left.`,
        `At t = ${T0} the image is almost pure noise. ᾱ is about ${f(a, 5)}.`];
      return `<b>${msgs[step]}</b><br><span class="big">x<sub>t</sub> = √ᾱ<sub>t</sub> x<sub>0</sub> + √(1 − ᾱ<sub>t</sub>) ε</span>, where ε is random noise and ᾱ<sub>t</sub> is the product of (1 − β) up to step t.`;
    }
  });

  def('revdenoise', {
    title: 'Reverse diffusion: start from noise and remove it step by step',
    sub: 'A trained network looks at a noisy image and guesses the noise in it. Subtracting part of that guess, again and again, turns random noise into a picture. A weaker network leaves more mess behind.',
    W: 560, H: 270,
    params: [
      { k: 'n', label: 'Sampling steps', type: 'select', v: 8, num: true, opts: [[4, '4'], [8, '8'], [16, '16']] },
      { k: 'err', label: 'How wrong the noise guess is', type: 'range', min: 0, max: 0.6, step: 0.05, v: 0.15 },
      { k: 'seed', label: 'Starting noise seed', type: 'range', min: 1, max: 9, v: 5 }
    ],
    tips: [
      { t: 'Press Play. The face appears from the noise a little more each step.', set: { n: 8, err: 0.15, seed: 5 }, play: true },
      { t: 'Raise the guess error to 0.6. The network cannot remove the noise well and the result stays grainy. Training makes the guess better.', set: { err: 0.6 }, play: true },
      { t: 'Use 16 steps with a small error. More, smaller steps give a cleaner result but take longer. Fast samplers try to get the same quality in fewer steps.', set: { n: 16, err: 0.1 }, play: true }
    ],
    startAtZero: true,
    steps: z => z.p.n,
    speed: z => 3600 / z.p.n,
    draw(z) {
      const { g, p, step } = z;
      const ab = sched('cos', 1000), ts = Array.from({ length: p.n + 1 }, (_, k) => Math.round(1000 * (1 - k / p.n)));
      const r = CVZ.rng(p.seed * 31);
      let x = GEN_IMG.map(row => row.map(() => CVZ.gauss(r)));
      const frames = [x];
      for (let k = 0; k < p.n; k++) {
        const a = Math.max(ab[ts[k]], 1e-5), an = ab[ts[k + 1]];
        /* the guess of the noise is the true noise plus an error */
        const eps = x.map((row, i) => row.map((v, j) => (v - Math.sqrt(a) * GEN_IMG[i][j]) / Math.sqrt(1 - a) + p.err * CVZ.gauss(r)));
        const x0 = x.map((row, i) => row.map((v, j) => clamp((v - Math.sqrt(1 - a) * eps[i][j]) / Math.sqrt(a), -1.5, 1.5)));
        x = x0.map((row, i) => row.map((v, j) => Math.sqrt(an) * v + Math.sqrt(1 - an) * eps[i][j]));
        frames.push(x);
      }
      const c = 9, X = 20, Y = 30;
      D.image(g, frames[step].map(row => row.map(toGrey)), X, Y, c);
      D.rect(g, X, Y, 16 * c, 16 * c, { stroke: z.col.cv, w: 2 });
      T(g, `step ${step} of ${p.n}, t = ${ts[step]}`, X, 20, { s: 11.5, b: true, c: z.col.ink });
      const sx = 190, sc = 2.4;
      T(g, 'All steps so far', sx, 20, { s: 11.5, b: true, c: z.col.ink });
      frames.slice(0, step + 1).forEach((fr, k) => {
        const col = k % 8, row = Math.floor(k / 8);
        D.image(g, fr.map(rw => rw.map(toGrey)), sx + col * 44, Y + row * 46, sc);
      });
      const err = Math.sqrt(frames[step].flat().reduce((s, v, i) => s + (v - GEN_IMG.flat()[i]) ** 2, 0) / 256);
      mono(g, `distance from a clean face: ${f(err, 3)}`, sx, 230, err < 0.25 ? z.col.green : z.col.ink, { s: 11, b: true });
      const msgs = step === 0 ? 'Sampling starts from pure random noise. There is no picture in it yet.'
        : step < p.n ? `Step ${step}: the network guesses the noise, the sampler removes part of it and keeps a little noise for the next step.`
        : 'The last step removes the remaining noise. A good noise guesser ends with a clean picture.';
      return `<b>${msgs}</b><br>Here the guess is the true noise plus a random error, to show what a better or worse network does. A real network has learned the guess from millions of images.`;
    }
  });

  def('cfgguide', {
    title: 'Classifier free guidance: push harder toward the prompt',
    sub: 'The network predicts the noise twice: once with the prompt and once with an empty prompt. Guidance takes the difference, which points toward the prompt, and stretches it by the scale w.',
    W: 560, H: 270,
    params: [
      { k: 'w', label: 'Guidance scale w', type: 'range', min: 0, max: 15, step: 0.5, v: 7.5 },
      { k: 'ang', label: 'How different the two guesses are (degrees)', type: 'range', min: 5, max: 60, v: 25 },
      { k: 'ans', label: 'Show the final direction', type: 'check', v: false, reveal: true }
    ],
    tips: [
      { t: 'Press Play with w = 7.5, the default in many Stable Diffusion pipelines. The final arrow points well past the prompt guess.', set: { w: 7.5, ang: 25 }, play: true },
      { t: 'Set w = 1. The result is exactly the prompt guess, with no extra push.', set: { w: 1 }, play: true },
      { t: 'Set w = 0. Now the prompt is ignored completely. Then try w = 15: the image follows the prompt strongly but colours and detail can look overdone.', set: { w: 0 }, play: true }
    ],
    startAtZero: true,
    steps: () => 4,
    speed: () => 1200,
    draw(z) {
      const { g, p, step } = z;
      const O = [70, 200], L = 120, d = Math.PI / 180;
      const u = [L * Math.cos(10 * d), -L * Math.sin(10 * d)], c = [L * Math.cos((10 + p.ang) * d), -L * Math.sin((10 + p.ang) * d)];
      const diff = [c[0] - u[0], c[1] - u[1]], gd = [u[0] + p.w * diff[0], u[1] + p.w * diff[1]];
      const big = step >= 4 && p.ans ? gd : c, sc = Math.min(1, 300 / Math.max(1, Math.hypot(big[0], big[1])), 175 / Math.max(1, -big[1] + 1));
      const P = v => [O[0] + v[0] * sc, O[1] + v[1] * sc];
      D.circle(g, O[0], O[1], 4, { fill: z.col.ink });
      T(g, 'noisy image', O[0] - 40, O[1] + 20, { s: 11, c: z.col.ink2 });
      if (step >= 1) { const e = P(u); D.arrow(g, O[0], O[1], e[0], e[1], z.col.ink2, 2.5); T(g, 'no prompt', e[0] + 6, e[1] + 4, { s: 11, b: true, c: z.col.ink2 }); }
      if (step >= 2) { const e = P(c); D.arrow(g, O[0], O[1], e[0], e[1], z.col.cv, 2.5); T(g, 'with prompt', e[0] + 6, e[1] - 4, { s: 11, b: true, c: z.col.cv }); }
      if (step >= 3) { const a = P(u), b = P(c); D.arrow(g, a[0], a[1], b[0], b[1], z.col.orange, 2, 6); }
      if (step >= 4 && p.ans) { const e = P(gd); D.arrow(g, O[0], O[1], e[0], e[1], z.col.green, 3); T(g, `w = ${p.w}`, e[0] + 6, e[1] + 20, { s: 11, b: true, c: z.col.green }); }
      const RX = 392;
      T(g, 'The sum', RX, 34, { b: true, s: 12, c: z.col.ink });
      mono(g, 'ε = ε(∅)', RX, 56, z.col.ink, { s: 10.5 });
      mono(g, '  + w × (ε(text) − ε(∅))', RX, 72, z.col.ink, { s: 10.5 });
      mono(g, `w = ${p.w}`, RX, 94, z.col.ink, { s: 11.5, b: true });
      mono(g, `length of push: ${f(p.w * Math.hypot(diff[0], diff[1]) / L, 2)}`, RX, 114, z.col.orange, { s: 11 });
      T(g, sc < 1 ? `(arrows drawn at ${f(sc * 100, 0)}% size)` : ' ', RX, 134, { s: 10.5, c: z.col.ink2 });
      T(g, 'w = 0: ignore the prompt', RX, 170, { s: 11, c: z.col.ink2 });
      T(g, 'w = 1: plain prompt guess', RX, 188, { s: 11, c: z.col.ink2 });
      T(g, 'w > 1: follow the prompt harder', RX, 206, { s: 11, c: z.col.ink2 });
      T(g, 'too big: harsh, oversaturated', RX, 224, { s: 11, c: z.col.ink2 });
      const msgs = ['Every sampling step starts at the current noisy image.',
        'First the network guesses the noise with an empty prompt. This is what any image would do here.',
        'Then it guesses again with your prompt, for example "a red bus in the rain".',
        'The orange arrow is the difference. It is the direction that the prompt adds.',
        p.ans ? `Guidance stretches that difference by w = ${p.w} and adds it to the empty prompt guess.` : 'Work out where the final arrow points for this w, then tick Show the final direction.'];
      return `<b>${msgs[step]}</b><br>Training drops the prompt for a small share of images, so one network learns both guesses. That is why no separate classifier is needed.`;
    }
  });

  def('ganmode', {
    title: 'A GAN learns to fool a judge, and can get stuck on one trick',
    sub: 'Real data (blue) has three groups, like three kinds of handwritten digit. The generator (orange) makes fakes. The discriminator learns to tell them apart, and the generator moves its fakes to wherever the judge is fooled.',
    W: 560, H: 270,
    params: [
      { k: 'it', label: 'Training rounds to show', type: 'select', v: 6, num: true, opts: [[4, '4'], [6, '6'], [8, '8']] },
      { k: 'collapse', label: 'Mode collapse (the generator finds one trick)', type: 'check', v: false },
      { k: 'seed', label: 'Seed', type: 'range', min: 1, max: 9, v: 2 }
    ],
    tips: [
      { t: 'Press Play. Round by round, the fakes spread out to cover all three real groups. The judge can no longer tell real from fake.', set: { collapse: false, it: 6 }, play: true },
      { t: 'Tick mode collapse and Play. The fakes all pile on one group. Each fake looks real, but the variety is gone.', set: { collapse: true }, play: true },
      { t: 'This is why GAN results are checked for variety too, for example with FID, which compares the spread of real and fake images.', set: { collapse: true, it: 8 }, play: true }
    ],
    startAtZero: true,
    steps: z => z.p.it,
    speed: () => 900,
    draw(z) {
      const { g, p, step } = z;
      const modes = [-2, 0.5, 2.6], r = CVZ.rng(p.seed * 13);
      const real = Array.from({ length: 450 }, (_, i) => modes[i % 3] + CVZ.gauss(r) * 0.35);
      const fr = step / p.it;
      const fake = Array.from({ length: 450 }, (_, i) => {
        const z0 = -4 + CVZ.gauss(r) * 0.5;
        const tgt = p.collapse ? modes[1] + CVZ.gauss(r) * 0.18 : modes[i % 3] + CVZ.gauss(r) * 0.35;
        return z0 + (tgt - z0) * Math.min(1, fr * 1.05);
      });
      const lo = -5.5, hi = 4.5, bins = 40, bw = (hi - lo) / bins;
      const hist = a => { const h = new Array(bins).fill(0); a.forEach(v => { const k = Math.floor((v - lo) / bw); if (k >= 0 && k < bins) h[k]++; }); return h; };
      const hr = hist(real), hf = hist(fake), mx = Math.max(...hr, ...hf);
      const m = D.axes(g, z, [40, 24, 330, 180], [lo, hi], [0, mx], { nx: 5, ny: 2, xl: 'a feature of the image', fx: v => f(v, 0), fy: v => Math.round(v) });
      const dh = (h, col) => h.forEach((cn, k) => { if (cn) { g.save(); g.globalAlpha = 0.55; D.rect(g, m.sx(lo + k * bw), m.sy(cn), 330 / bins - 1, m.sy(0) - m.sy(cn), { fill: col }); g.restore(); } });
      dh(hr, z.col.cv); dh(hf, z.col.orange);
      const covered = modes.map(md => fake.filter(v => Math.abs(v - md) < 0.8).length / 150);
      const RX = 396;
      T(g, `Round ${step} of ${p.it}`, RX, 34, { b: true, s: 12, c: z.col.ink });
      modes.forEach((md, k) => mono(g, `group ${k + 1}: ${f(Math.min(covered[k], 9.99) * 100, 0)}% fakes`, RX, 60 + k * 20, covered[k] > 0.5 ? z.col.green : z.col.red, { s: 11 }));
      T(g, '100% means as many fakes', RX, 136, { s: 10.5, c: z.col.ink2 });
      T(g, 'as real points in that group', RX, 152, { s: 10.5, c: z.col.ink2 });
      D.rect(g, RX, 178, 12, 12, { fill: z.col.cv }); T(g, 'real data', RX + 18, 188, { s: 11, c: z.col.ink });
      D.rect(g, RX, 198, 12, 12, { fill: z.col.orange }); T(g, 'generator output', RX + 18, 208, { s: 11, c: z.col.ink });
      let msg;
      if (!step) msg = 'At the start the generator makes poor fakes, all far from the real data. The judge spots them easily.';
      else if (step < p.it) msg = p.collapse ? 'The generator has found one group that fools the judge and keeps piling fakes there.' : 'Each round the judge learns where fakes sit, and the generator moves its fakes toward the real groups.';
      else msg = p.collapse ? 'Mode collapse: every fake looks real, but two of the three kinds of data are never made.' : 'The fakes now cover all three groups. At best the judge can only guess, right half the time.';
      return `<b>${msg}</b><br><span class="big">min<sub>G</sub> max<sub>D</sub> E[log D(x)] + E[log(1 − D(G(z)))]</span>. This picture is a simplified simulation of the training story.`;
    }
  });

  /* ================================================================ Chapter 9.1: shipping a model */
  def('fpsbudget', {
    title: 'Where do the milliseconds go? A camera frame from start to finish',
    sub: 'A frame is decoded, resized, run through the model, cleaned up with NMS and drawn. Add the stages to get the latency. Run them as a pipeline and the slowest stage alone sets the frames per second.',
    W: 560, H: 270,
    params: [
      { k: 'pre', label: 'Decode and resize (ms)', type: 'range', min: 1, max: 30, v: 6 },
      { k: 'model', label: 'Model (ms)', type: 'range', min: 2, max: 80, v: 22 },
      { k: 'post', label: 'NMS and drawing (ms)', type: 'range', min: 1, max: 30, v: 5 },
      { k: 'cam', label: 'Camera speed', type: 'select', v: 30, num: true, opts: [[15, '15 FPS'], [30, '30 FPS'], [60, '60 FPS']] },
      { k: 'pipe', label: 'Run the stages as a pipeline (each on its own thread or device)', type: 'check', v: false }
    ],
    tips: [
      { t: 'Press Play. 6 + 22 + 5 = 33 ms per frame, just inside the 33.3 ms budget of a 30 FPS camera.', set: { pre: 6, model: 22, post: 5, cam: 30, pipe: false }, play: true },
      { t: 'Choose a 60 FPS camera. The budget shrinks to 16.7 ms and the model alone is too slow. Frames will be dropped.', set: { cam: 60 }, play: true },
      { t: 'Now tick the pipeline. While the model works on frame 2, frame 3 is already being resized. FPS is set by the 22 ms model, but each frame still takes 33 ms from camera to screen.', set: { pipe: true, cam: 30 }, play: true },
      { t: 'Halve the model with FP16 (try 11 ms). Pre and post processing now matter as much as the model. Speeding up only the model has limits.', set: { model: 11, pipe: false }, play: true }
    ],
    startAtZero: true,
    steps: () => 4,
    speed: () => 1100,
    draw(z) {
      const { g, p, step } = z;
      const st = [['decode + resize', p.pre, z.col.purple], ['model', p.model, z.col.cv], ['NMS + draw', p.post, z.col.orange]];
      const lat = p.pre + p.model + p.post, slow = Math.max(p.pre, p.model, p.post), budget = 1000 / p.cam;
      const fps = 1000 / (p.pipe ? slow : lat);
      const X = 20, Wd = 520, scale = Wd / Math.max(budget * 1.25, lat * 1.05);
      T(g, 'One frame, time from left to right (ms)', X, 22, { b: true, s: 11.5, c: z.col.ink });
      let x = X;
      st.forEach(([n, ms, col], k) => {
        if (k >= step) return;
        D.rect(g, x, 34, ms * scale, 34, { fill: col });
        if (ms * scale > 46) T(g, `${ms} ms`, x + ms * scale / 2, 56, { s: 11, b: true, c: '#ffffff', a: 'center' });
        x += ms * scale;
      });
      st.forEach(([n, , col], k) => { D.rect(g, X + k * 150, 80, 10, 10, { fill: col }); T(g, n, X + k * 150 + 16, 89, { s: 11, c: z.col.ink }); });
      const bx = X + budget * scale;
      D.line(g, bx, 28, bx, 76, z.col.red, 2, [4, 3]);
      T(g, `budget ${f(budget, 1)} ms`, Math.min(bx + 4, 456), 30, { s: 10.5, b: true, c: z.col.red });
      if (step >= 4 && p.pipe) {
        T(g, 'As a pipeline, three frames are in flight at once', X, 118, { s: 11.5, b: true, c: z.col.ink });
        for (let fr = 0; fr < 3; fr++) {
          let t0 = fr * slow;
          st.forEach(([, ms, col]) => { D.rect(g, X + t0 * scale * 0.5, 128 + fr * 18, ms * scale * 0.5 - 1, 14, { fill: col }); t0 += ms; });
          T(g, `frame ${fr + 1}`, Math.min(X + (fr * slow + lat) * scale * 0.5 + 6, 500), 140 + fr * 18, { s: 10.5, c: z.col.ink2 });
        }
      }
      const RX = 20, RY = 206;
      if (step >= 4) {
        mono(g, `latency ${lat} ms`, RX, RY, z.col.ink, { s: 12, b: true });
        mono(g, `throughput ${f(fps, 1)} FPS`, RX + 170, RY, fps >= p.cam - 1e-9 ? z.col.green : z.col.red, { s: 12, b: true });
        mono(g, `camera ${p.cam} FPS`, RX + 380, RY, z.col.ink2, { s: 12 });
        T(g, fps >= p.cam - 1e-9 ? 'Keeps up with the camera.' : `Too slow: about ${f(Math.max(0, 1 - fps / p.cam) * 100, 0)}% of frames will be dropped or queued.`, RX, RY + 26, { s: 11.5, b: true, c: fps >= p.cam - 1e-9 ? z.col.green : z.col.red });
      }
      const msgs = ['A frame must be finished before the next one arrives, or frames pile up.',
        `Decoding the camera image and resizing it to the model size takes ${p.pre} ms.`,
        `The model itself takes ${p.model} ms. This is the number people quote, but it is only part of the story.`,
        `NMS and drawing the boxes take ${p.post} ms more.`,
        p.pipe ? `As a pipeline the slowest stage (${slow} ms) sets the rate: ${f(fps, 1)} FPS, while each frame still takes ${lat} ms end to end.` : `One after another the stages add up to ${lat} ms, so the rate is 1000 ÷ ${lat} = ${f(fps, 1)} FPS.`];
      return `<b>${msgs[step]}</b><br><span class="big">FPS = 1000 ÷ latency in ms</span> when stages run one after another, and 1000 ÷ the slowest stage when they run as a pipeline.`;
    }
  });

  def('quantint8', {
    title: 'INT8 quantization: scale, zero point and rounding',
    sub: 'Floating point numbers are mapped to whole numbers from 0 to 255 (or −128 to 127). The scale says how much one step is worth, the zero point says which whole number stands for 0.0.',
    W: 560, H: 270,
    params: [
      { k: 'vals', label: 'Float values (weights or activations)', type: 'text', v: '-1.2, -0.4, 0, 0.35, 0.9, 2.6' },
      { k: 'mode', label: 'Scheme', type: 'select', v: 'asym', opts: [['asym', 'Asymmetric uint8, 0 to 255 with a zero point'], ['sym', 'Symmetric int8, −127 to 127, zero point 0']] },
      { k: 'ans', label: 'Show the dequantized values and errors', type: 'check', v: false, reveal: true }
    ],
    tips: [
      { t: 'Press Play. The range −1.2 to 2.6 is cut into 255 steps, each about 0.0149 wide.', set: { vals: '-1.2, -0.4, 0, 0.35, 0.9, 2.6', mode: 'asym', ans: false }, play: true },
      { t: 'Switch to symmetric. The range must cover −2.6 to 2.6 even though no value is below −1.2, so each step is wider and rounding errors grow.', set: { mode: 'sym' }, play: true },
      { t: 'Add one outlier, 40, to the list. Every step becomes huge and the small values lose almost all detail. That is why calibration often clips rare extremes.', set: { vals: '-1.2, -0.4, 0, 0.35, 0.9, 40', mode: 'asym' }, play: true }
    ],
    startAtZero: true,
    steps: () => 4,
    speed: () => 1200,
    draw(z) {
      const { g, p, step } = z;
      const v = String(p.vals).split(/[\s,]+/).map(Number).filter(x => isFinite(x)).slice(0, 8);
      const xs = v.length ? v : [0];
      const lo = Math.min(0, ...xs), hi = Math.max(0, ...xs);
      let sc, zp, qmin, qmax;
      if (p.mode === 'sym') { qmin = -127; qmax = 127; sc = Math.max(Math.abs(lo), Math.abs(hi)) / 127 || 1; zp = 0; }
      else { qmin = 0; qmax = 255; sc = (hi - lo) / 255 || 1; zp = Math.round(-lo / sc); }
      const q = xs.map(x => clamp(Math.round(x / sc) + zp, qmin, qmax)), dq = q.map(k => sc * (k - zp));
      T(g, 'Step 1: range', 16, 24, { b: true, s: 11.5, c: z.col.ink });
      if (step >= 1) mono(g, p.mode === 'sym' ? `max |x| = ${f(Math.max(Math.abs(lo), Math.abs(hi)), 3)}` : `min = ${f(lo, 3)}, max = ${f(hi, 3)}`, 120, 24, z.col.ink, { s: 11 });
      T(g, 'Step 2: scale, zero point', 16, 48, { b: true, s: 11.5, c: z.col.ink });
      if (step >= 2) mono(g, `scale = ${f(sc, 5)}   zero point = ${zp}`, 196, 48, z.col.cv, { s: 11, b: true });
      const cw = Math.min(64, 520 / xs.length), X = 16, Y = 70;
      mono(g, 'float', X, Y + 22, z.col.ink2, { s: 10.5 });
      mono(g, 'int', X, Y + 52, z.col.ink2, { s: 10.5 });
      mono(g, 'back', X, Y + 82, z.col.ink2, { s: 10.5 });
      mono(g, 'error', X, Y + 112, z.col.ink2, { s: 10.5 });
      xs.forEach((x, i) => {
        const cx = X + 50 + i * cw + cw / 2;
        D.rect(g, cx - cw / 2 + 2, Y + 6, cw - 4, 24, { fill: z.col.bg, stroke: z.col.line });
        mono(g, f(x, 3), cx, Y + 22, z.col.ink, { s: 10.5, a: 'center' });
        if (step >= 3) { D.rect(g, cx - cw / 2 + 2, Y + 36, cw - 4, 24, { fill: z.col.surf, stroke: z.col.cv }); mono(g, String(q[i]), cx, Y + 52, z.col.cv, { s: 11, b: true, a: 'center' }); }
        if (step >= 4 && p.ans) {
          mono(g, f(dq[i], 3), cx, Y + 82, z.col.ink, { s: 10.5, a: 'center' });
          mono(g, f(Math.abs(dq[i] - x), 4), cx, Y + 112, Math.abs(dq[i] - x) > sc * 0.51 ? z.col.red : z.col.green, { s: 10, a: 'center' });
        }
      });
      if (step >= 4) {
        const mx = Math.max(...dq.map((d, i) => Math.abs(d - xs[i])));
        T(g, p.ans ? `Largest error ${f(mx, 4)}, never more than half a step (${f(sc / 2, 4)}) unless a value was clipped.` : 'Work out the values back in float, then tick the box to check.', 16, 222, { s: 11.5, b: true, c: z.col.ink });
        T(g, `Memory: 4 bytes per value become 1 byte, 4 times smaller.`, 16, 244, { s: 11, c: z.col.ink2 });
      }
      const msgs = ['Each float is stored in 4 bytes. INT8 stores it in 1 byte, but first we need a mapping.',
        p.mode === 'sym' ? 'Symmetric: use the largest absolute value, so the range is centred on zero.' : 'Asymmetric: find the smallest and largest value, and include 0.0 so that zero is exact.',
        p.mode === 'sym' ? 'scale = max |x| ÷ 127 and the zero point is 0.' : 'scale = (max − min) ÷ 255, and zero point = round(−min ÷ scale), the integer that means 0.0.',
        'Each value becomes q = round(x ÷ scale) + zero point, clipped to the allowed range.',
        'To use it, the runtime computes scale × (q − zero point). The small difference is the rounding error.'];
      return `<b>${msgs[step]}</b><br><span class="big">q = round(x ÷ s) + z, &nbsp; x ≈ s × (q − z)</span>`;
    }
  });

  def('batchtput', {
    title: 'Batching: more images per second, but each waits longer',
    sub: 'A GPU has a fixed cost to start each run and a small cost per extra image. Sending images in batches spreads the fixed cost, so throughput rises, while the time for each batch, the latency, grows.',
    W: 560, H: 270,
    params: [
      { k: 'fix', label: 'Fixed cost per run (ms)', type: 'range', min: 1, max: 30, v: 8 },
      { k: 'per', label: 'Extra cost per image (ms)', type: 'range', min: 0.2, max: 6, step: 0.1, v: 1.5 },
      { k: 'lim', label: 'Latency limit for users (ms)', type: 'range', min: 10, max: 100, v: 40 }
    ],
    tips: [
      { t: 'Press Play. Going from batch 1 to batch 8 multiplies throughput, while latency rises more slowly.', set: { fix: 8, per: 1.5, lim: 40 }, play: true },
      { t: 'Lower the latency limit to 15 ms. Only small batches are allowed, which is the usual case for a live camera.', set: { lim: 15 }, play: true },
      { t: 'Set the fixed cost to 1 ms. When there is little to spread, batching gains almost nothing.', set: { fix: 1, lim: 40 }, play: true }
    ],
    startAtZero: true,
    steps: () => 6,
    speed: () => 900,
    draw(z) {
      const { g, p, step } = z;
      const B = [1, 2, 4, 8, 16, 32], L = b => p.fix + p.per * b, TP = b => 1000 * b / L(b);
      const maxTP = TP(32), maxL = L(32);
      const m1 = D.axes(g, z, [52, 22, 200, 170], [0, 32], [0, maxTP * 1.05], { nx: 4, ny: 2, xl: 'batch size', yl: 'images per second', fx: v => Math.round(v), fy: v => Math.round(v) });
      const m2 = D.axes(g, z, [310, 22, 200, 170], [0, 32], [0, Math.max(maxL, p.lim) * 1.05], { nx: 4, ny: 2, xl: 'batch size', yl: 'latency (ms)', fx: v => Math.round(v), fy: v => Math.round(v) });
      D.line(g, m2.sx(0), m2.sy(p.lim), m2.sx(32), m2.sy(p.lim), z.col.red, 1.5, [4, 3]);
      T(g, 'limit', m2.sx(32) - 28, m2.sy(p.lim) - 4, { s: 10.5, b: true, c: z.col.red });
      const shown = B.slice(0, step);
      shown.forEach((b, k) => {
        const ok = L(b) <= p.lim;
        D.circle(g, m1.sx(b), m1.sy(TP(b)), 4, { fill: ok ? z.col.cv : z.col.ink2 });
        D.circle(g, m2.sx(b), m2.sy(L(b)), 4, { fill: ok ? z.col.green : z.col.red });
        if (k) { const a = shown[k - 1]; D.line(g, m1.sx(a), m1.sy(TP(a)), m1.sx(b), m1.sy(TP(b)), z.col.cv, 1.5); D.line(g, m2.sx(a), m2.sy(L(a)), m2.sx(b), m2.sy(L(b)), z.col.ink2, 1.5); }
      });
      const okB = B.filter(b => L(b) <= p.lim), best = okB.length ? okB[okB.length - 1] : null;
      if (step) { const b = B[step - 1]; mono(g, `batch ${b}: ${f(L(b), 1)} ms, ${f(TP(b), 0)} images/s`, 52, 250, z.col.ink, { s: 11.5, b: true }); }
      if (step === 6) mono(g, best ? `best within limit: batch ${best}` : 'no batch meets the limit', 330, 250, best ? z.col.green : z.col.red, { s: 11.5, b: true });
      const msg = !step ? 'Each run of the model costs a fixed start up time plus a little per image.'
        : step < 6 ? `With batch ${B[step - 1]} one run takes ${f(L(B[step - 1]), 1)} ms but handles ${B[step - 1]} images, so throughput is ${f(TP(B[step - 1]), 0)} per second.`
        : best ? `The largest batch that keeps latency under ${p.lim} ms is ${best}. Servers use this, live cameras usually keep batch 1.` : `Even batch 1 takes ${f(L(1), 1)} ms, which is over the limit. Make the model faster first.`;
      return `<b>${msg}</b><br><span class="big">latency(b) = fixed + b × per image, &nbsp; throughput = b ÷ latency(b)</span>`;
    }
  });

  def('prunemag', {
    title: 'Pruning: remove the smallest weights',
    sub: 'Many weights in a trained network are close to zero and matter little. Magnitude pruning sets the smallest ones to exactly zero. The 2:4 pattern keeps 2 of every 4 in a row, a shape that NVIDIA GPUs can run faster.',
    W: 560, H: 270,
    params: [
      { k: 'sp', label: 'Share of weights to remove (%)', type: 'range', min: 0, max: 90, step: 5, v: 50 },
      { k: 'kind', label: 'Pattern', type: 'select', v: 'free', opts: [['free', 'Unstructured: smallest anywhere'], ['24', '2:4 structured: 2 of every 4 in a row'], ['row', 'Whole rows (remove channels)']] },
      { k: 'seed', label: 'Seed', type: 'range', min: 1, max: 9, v: 4 }
    ],
    tips: [
      { t: 'Press Play with 50% unstructured. Half the weights go, but the output of the layer hardly changes.', set: { sp: 50, kind: 'free' }, play: true },
      { t: 'Choose 2:4. It is also 50%, but the zeros follow a fixed pattern that sparse tensor cores can skip.', set: { kind: '24' }, play: true },
      { t: 'Choose whole rows. Removing channels makes the layer really smaller on any hardware, but the error is larger. Push it to 80% and watch the error grow.', set: { kind: 'row', sp: 80 }, play: true }
    ],
    startAtZero: true,
    steps: () => 3,
    speed: () => 1200,
    draw(z) {
      const { g, p, step } = z;
      const N = 8, r = CVZ.rng(p.seed * 7);
      const W = Array.from({ length: N }, () => Array.from({ length: N }, () => CVZ.gauss(r) * 0.6 * (r() < 0.6 ? 0.3 : 1)));
      const x = Array.from({ length: N }, () => CVZ.gauss(r));
      const keep = W.map(row => row.map(() => true));
      const sp = p.kind === '24' ? 50 : p.sp;
      if (p.kind === 'free') {
        const all = W.flat().map((v, i) => [Math.abs(v), i]).sort((a, b) => a[0] - b[0]);
        all.slice(0, Math.round(sp / 100 * N * N)).forEach(([, i]) => { keep[Math.floor(i / N)][i % N] = false; });
      } else if (p.kind === '24') {
        W.forEach((row, i) => { for (let j = 0; j < N; j += 4) { const grp = [0, 1, 2, 3].map(k => [Math.abs(row[j + k]), j + k]).sort((a, b) => a[0] - b[0]); keep[i][grp[0][1]] = false; keep[i][grp[1][1]] = false; } });
      } else {
        const rows = W.map((row, i) => [row.reduce((s, v) => s + v * v, 0), i]).sort((a, b) => a[0] - b[0]);
        rows.slice(0, Math.round(sp / 100 * N)).forEach(([, i]) => keep[i].fill(false));
      }
      const y0 = W.map(row => row.reduce((s, v, j) => s + v * x[j], 0));
      const y1 = W.map((row, i) => row.reduce((s, v, j) => s + (keep[i][j] ? v : 0) * x[j], 0));
      const err = Math.sqrt(y0.reduce((s, v, i) => s + (v - y1[i]) ** 2, 0) / y0.reduce((s, v) => s + v * v, 1e-9));
      const c = 26, X = 16, Y = 30, mxv = Math.max(...W.flat().map(Math.abs));
      T(g, step >= 2 ? 'After pruning' : 'Trained weights (8 × 8 layer)', X, 20, { b: true, s: 11.5, c: z.col.ink });
      W.forEach((row, i) => row.forEach((v, j) => {
        const gone = step >= 2 && !keep[i][j], mark = step === 1 && !keep[i][j];
        const a = Math.abs(v) / mxv, col = v >= 0 ? `rgba(14,116,144,${0.15 + 0.85 * a})` : `rgba(234,88,12,${0.15 + 0.85 * a})`;
        D.rect(g, X + j * c, Y + i * c, c - 2, c - 2, { fill: gone ? z.col.surf : col, stroke: mark ? z.col.red : z.col.line, w: mark ? 2 : 1 });
        if (gone) mono(g, '0', X + j * c + c / 2 - 1, Y + i * c + c / 2 + 4, z.col.ink2, { s: 10, a: 'center' });
      }));
      const kept = keep.flat().filter(Boolean).length, RX = 246;
      T(g, 'Result', RX, 34, { b: true, s: 12, c: z.col.ink });
      mono(g, `weights kept   ${kept} of ${N * N}`, RX, 58, z.col.ink, { s: 11 });
      mono(g, `sparsity       ${f(100 - kept / N / N * 100, 0)}%`, RX, 78, z.col.ink, { s: 11 });
      if (step >= 3) mono(g, `output change  ${f(err * 100, 1)}%`, RX, 98, err < 0.15 ? z.col.green : z.col.red, { s: 11, b: true });
      T(g, 'Blue is positive and orange negative.', RX, 136, { s: 10.5, c: z.col.ink2 });
      T(g, 'Paler squares are closer to zero.', RX, 154, { s: 10.5, c: z.col.ink2 });
      T(g, 'Zeros only save time if the runtime and', RX, 184, { s: 10.5, c: z.col.ink2 });
      T(g, 'hardware can skip them, so the 2:4 and', RX, 202, { s: 10.5, c: z.col.ink2 });
      T(g, 'whole channel patterns matter in practice.', RX, 220, { s: 10.5, c: z.col.ink2 });
      const msgs = ['This is one small layer. Each square is a weight, stronger colour means a bigger value.',
        'The red outlines mark the weights that will be removed for this pattern.',
        'They are set to exactly zero. In practice the network is then fine tuned briefly to recover.',
        `For one test input, the layer output changed by ${f(err * 100, 1)}%. Small weights carried little of the result.`];
      return `<b>${msgs[step]}</b><br>Prune, fine tune, measure accuracy again. Do it in a few rounds rather than all at once.`;
    }
  });

})();
