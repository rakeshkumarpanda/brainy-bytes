/* ===== Performance Testing with JMeter animations.
   Every animation is a step by step trace built on MLZ.trace (assets/mlwidgets.js). It starts empty. Each press of
   Step adds one piece of the picture and explains it in plain words under the picture, and assets/voiceteach.js
   reads that line aloud when the voice is on. Reset puts every setting back. The helpers CYP (assets/cywidgets4.js)
   draw faces and banners. Servers and users here are small made up simulations that run inside the page. ===== */
const JMZ = (() => {
  const { D } = MLZ;
  /* a line chart. series: [{ pts: [[x, y], ...], col, label, dash }]. Returns the mapping { X, Y } */
  function chart(z, area, xr, yr, series, o = {}) {
    const P = MLZ.plot(z, area, xr, yr, { xl: o.xl, yl: o.yl, dx: o.dx ?? 0, dy: o.dy ?? 0 });
    const g = z.g;
    series.forEach(s => {
      if (!s.pts.length) return;
      g.save(); g.beginPath(); g.rect(P.x0, P.y0, P.w, P.h); g.clip();
      g.strokeStyle = s.col; g.lineWidth = s.w || 2.4; if (s.dash) g.setLineDash(s.dash);
      g.beginPath();
      s.pts.forEach(([x, y], i) => i ? g.lineTo(P.X(x), P.Y(y)) : g.moveTo(P.X(x), P.Y(y)));
      g.stroke(); g.restore();
      if (s.dot) s.pts.forEach(([x, y]) => D.circle(g, P.X(x), P.Y(y), 3, { fill: s.col }));
    });
    if (o.legend) {
      let lx = area[0] + 40;
      series.filter(s => s.label).forEach(s => {
        const ly = area[1] + area[3] + 14;
        D.line(g, lx, ly - 4, lx + 18, ly - 4, s.col, 3, s.dash);
        D.text(g, s.label, lx + 22, ly, { s: 11.5, b: true, c: z.col.ink2 });
        lx += 30 + MLZ.tw(g, s.label, { s: 11.5, b: true }) + 18;
      });
    }
    return P;
  }
  /* a fluid queue model of a server, one row per second.
     rate: requests arriving per second (number or function of t), workers, svc: ms of work per request, qmax: waiting room */
  function serve(o) {
    const cap = o.workers * 1000 / o.svc, rows = [];
    let q = 0;
    for (let t = 1; t <= o.secs; t++) {
      const a = typeof o.rate === 'function' ? o.rate(t) : o.rate;
      let done = Math.min(cap, q + a), left = q + a - done, err = 0;
      if (left > o.qmax) { err = left - o.qmax; left = o.qmax; }
      q = left;
      const rt = o.svc + (q / cap) * 1000;
      rows.push({ t, a, done, q, err, rt, cap });
    }
    return rows;
  }
  /* the percentile the way JMeter's Aggregate Report counts (org.apache.jorphan.math.StatCalculator): the value at
     rank round(p x n) in the sorted list, at least rank 1 */
  const rank = (p, n) => Math.min(n, Math.max(1, Math.round(p / 100 * n)));
  function pct(sorted, p) {
    if (!sorted.length) return NaN;
    return sorted[rank(p, sorted.length) - 1];
  }
  const r0 = v => Math.round(v);
  return { chart, serve, pct, rank, r0 };
})();

/* =====================================================================================================
   Foundations 1.1  A sale day: visitors arrive faster than the shop can serve them
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { chart, serve, r0 } = JMZ;
  const { banner, face } = CYP;
  trace('jmsale', {
    title: 'Sale day: what happens when visitors arrive faster than the shop can serve',
    sub: 'Set how many visitors arrive each second at the sale, how many workers the server has and how long one request takes. Each step is one second of the sale. Watch the waiting line, the response time and the errors.',
    W: 660, H: 380,
    params: [
      { k: 'rate', label: 'Visitors per second at the peak', type: 'range', v: 300, min: 50, max: 800, step: 50 },
      { k: 'workers', label: 'Server workers', type: 'range', v: 8, min: 2, max: 32, step: 2 },
      { k: 'svc', label: 'Work per request (ms)', type: 'range', v: 40, min: 10, max: 100, step: 10 },
      { k: 'qmax', label: 'Waiting room size (requests)', type: 'range', v: 600, min: 100, max: 2000, step: 100 }
    ],
    tips: [
      { t: 'Play it: 300 per second is more than the 200 the server can do.', play: true },
      { t: 'Double the workers. The line never builds.', set: { workers: 16 }, play: true },
      { t: 'A huge spike of 800 per second fills the waiting room and errors start.', set: { rate: 800, workers: 8 }, play: true }
    ],
    frames(p) {
      const rate = t => t <= 2 ? p.rate * 0.3 : t <= 8 ? p.rate : p.rate * 0.3;
      const rows = serve({ rate, workers: p.workers, svc: p.svc, qmax: p.qmax, secs: 12 });
      const cap = rows[0].cap, fr = [{ i: 0, say: `The server has ${p.workers} workers. Each request needs ${p.svc} ms of work, so one worker serves ${r0(1000 / p.svc)} requests a second and the whole server about <b>${r0(cap)} per second</b>. That is its capacity.` }];
      rows.forEach((r, i) => {
        let s = `Second ${r.t}: ${r0(r.a)} visitors arrive, ${r0(r.done)} are served. `;
        if (r.err > 0) s += `The waiting room is full, so <b>${r0(r.err)} visitors get an error</b>. `;
        else if (r.q > 0) s += `${r0(r.q)} wait in line, so a visitor now waits about <b>${r0(r.rt)} ms</b>. `;
        else s += 'Nobody waits, so the response time stays at the plain work time. ';
        fr.push({ i: i + 1, say: s });
      });
      const worst = rows.reduce((m, r) => Math.max(m, r.rt), 0), errs = rows.reduce((m, r) => m + r.err, 0);
      fr.push({ i: rows.length, end: true, ok: errs === 0 && worst < 1000, say: errs ? `In total ${r0(errs)} visitors saw an error and the slowest wait was ${r0(worst)} ms. A load test before the sale would have shown this with fake users, not real customers.` : `The slowest wait was ${r0(worst)} ms and nobody saw an error. ${worst > 1000 ? 'Still, over a second feels slow to shoppers.' : 'The server copes with this sale.'}` });
      fr.rows = rows;
      return fr;
    },
    paint(z, f, fr) {
      const rows = fr.rows || serve({ rate: 1, workers: 1, svc: 1, qmax: 1, secs: 1 }), c = z.col;
      const sh = rows.slice(0, f.i);
      const ymax = Math.max(...rows.map(r => Math.max(r.a, r.q)), rows[0].cap) * 1.1;
      chart(z, [16, 14, 400, 220], [0, 12], [0, ymax], [
        { pts: [[0, rows[0].cap], [12, rows[0].cap]], col: c.green, dash: [6, 4], label: 'Capacity' },
        { pts: sh.map(r => [r.t, r.a]), col: c.accent || '#2563eb', label: 'Arriving', dot: true },
        { pts: sh.map(r => [r.t, r.q]), col: c.orange || '#ea580c', label: 'Waiting', dot: true }
      ], { legend: true, xl: 'second' });
      const last = sh[sh.length - 1];
      const box = (y, label, val, col) => { MLZ.rr(z.g, 430, y, 214, 52, 10, { fill: CYP.tint(z, col, 0.18), stroke: c.line }); D.text(z.g, label, 442, y + 20, { s: 12, b: true, c: c.ink2 }); D.text(z.g, val, 442, y + 42, { s: 17, b: true, c: c.ink }); };
      box(14, 'Server capacity', `${r0(rows[0].cap)} per second`, 'green');
      box(74, 'Response time now', last ? `${r0(last.rt)} ms` : '-', last && last.rt > 1000 ? 'red' : 'blue');
      box(134, 'Errors so far', `${r0(sh.reduce((m, r) => m + r.err, 0))}`, 'red');
      box(194, 'In the waiting line', last ? `${r0(last.q)}` : '0', 'orange');
      if (f.end) { banner(z, z.H - 40, f.ok ? 'The shop survives the sale' : 'Customers wait or fail: test before the sale', f.ok); face(z, z.W - 34, z.H - 64, 13, f.ok ? 'happy' : 'sad'); }
    }
  });
})();

/* =====================================================================================================
   Foundations 1.2  The shapes of performance tests: users over time
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { chart } = JMZ;
  const { banner } = CYP;
  const T = {
    load: { n: 'Load test', pts: [[0, 0], [10, 100], [50, 100], [60, 0]], q: 'Does the system meet its targets at the normal busy hour load?', look: 'Response time percentiles and errors stay inside the targets for the whole steady part.' },
    stress: { n: 'Stress test', pts: [[0, 0], [10, 100], [20, 100], [25, 150], [35, 150], [40, 200], [50, 200], [55, 250], [60, 0]], q: 'What happens above the normal load, and how does it fail?', look: 'Which part breaks first, whether errors are clean, and whether it recovers afterwards.' },
    spike: { n: 'Spike test', pts: [[0, 0], [5, 80], [20, 80], [21, 400], [26, 400], [27, 80], [55, 80], [60, 0]], q: 'Can it survive a sudden jump, like a sale opening at 12 noon?', look: 'Errors during the jump, auto scaling speed, and recovery time after it.' },
    soak: { n: 'Soak (endurance) test', pts: [[0, 0], [5, 90], [57, 90], [60, 0]], q: 'Does it stay healthy for hours at a normal load?', look: 'Memory that keeps growing, slowly rising response times, full disks, connection leaks.' },
    breakpoint: { n: 'Breakpoint (capacity) test', pts: [[0, 0], [60, 300]], q: 'At what load does it stop meeting its targets?', look: 'The load where response time shoots up or errors pass the limit. That is the capacity.' },
    scal: { n: 'Scalability test', pts: [[0, 0], [10, 100], [20, 100], [21, 200], [35, 200], [36, 300], [50, 300], [60, 0]], q: 'If we add servers, does capacity grow in step?', look: 'Throughput per added server. Perfect scaling doubles throughput when servers double.' }
  };
  trace('jmshape', {
    title: 'Pick a kind of performance test and watch its load shape build',
    sub: 'Each kind of test answers one question. Choose one. Step draws the number of virtual users over a one hour test, then shows the question it answers and what to watch.',
    W: 660, H: 360,
    params: [{ k: 'kind', label: 'Kind of test', type: 'select', v: 'load', opts: Object.entries(T).map(([k, v]) => [k, v.n]) }],
    tips: [
      { t: 'Play a load test.', play: true },
      { t: 'A spike test jumps up in one minute.', set: { kind: 'spike' }, play: true },
      { t: 'A soak test is long and flat.', set: { kind: 'soak' }, play: true }
    ],
    frames(p) {
      const K = T[p.kind], fr = [];
      for (let i = 1; i < K.pts.length; i++) {
        const [a, b] = [K.pts[i - 1], K.pts[i]];
        const what = b[1] > a[1] ? `users rise from ${a[1]} to ${b[1]}` : b[1] < a[1] ? `users fall from ${a[1]} to ${b[1]}` : `users stay at ${b[1]}`;
        fr.push({ n: i + 1, say: `Minute ${a[0]} to ${b[0]}: ${what}.` });
      }
      fr.push({ n: K.pts.length, q: true, say: `This is a <b>${K.n}</b>. It answers: ${K.q}` });
      fr.push({ n: K.pts.length, q: true, end: true, say: `Watch for: ${K.look}` });
      return fr;
    },
    paint(z, f) {
      const K = T[z.p.kind], c = z.col;
      const ymax = Math.max(...K.pts.map(p => p[1])) * 1.15;
      chart(z, [16, 14, z.W - 32, 220], [0, 60], [0, ymax], [{ pts: K.pts.slice(0, f.n), col: c.accent || '#2563eb', dot: true, w: 3 }], { xl: 'minutes', yl: 'virtual users' });
      if (f.q) {
        MLZ.rr(z.g, 16, 246, z.W - 32, 66, 10, { fill: CYP.tint(z, 'blue', 0.14), stroke: c.line });
        D.text(z.g, K.n, 28, 268, { s: 13, b: true, c: c.ink });
        MLZ.wrap(z.g, f.end ? 'Watch: ' + K.look : 'Question: ' + K.q, 28, 288, z.W - 56, { s: 12, c: c.ink2 });
      }
      if (f.end) banner(z, z.H - 38, 'Each test shape answers one question', true);
    }
  });
})();

/* =====================================================================================================
   Foundations 2.1  Average, median and percentiles from your own response times
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { pct, r0 } = JMZ;
  const { banner } = CYP;
  trace('jmpct', {
    title: 'Average or percentile? Work it out from your own response times',
    sub: 'Type response times in milliseconds. The trace sorts them, then finds the average, the median and the 90th, 95th and 99th percentiles the way JMeter\'s Aggregate Report does: the value at rank round(p &times; n) of the sorted list.',
    W: 660, H: 360,
    params: [{ k: 'ms', label: 'Response times in ms', type: 'text', v: '120 95 110 130 105 3000 115 100 125 98' }],
    tips: [
      { t: 'Play it. One slow request of 3000 ms pulls the average far up.', play: true },
      { t: 'Remove the 3000 and compare.', set: { ms: '120 95 110 130 105 140 115 100 125 98' }, play: true },
      { t: 'Twenty values with two slow ones.', set: { ms: '80 82 85 90 91 92 95 96 98 99 100 101 103 105 110 112 115 120 900 1500' }, play: true }
    ],
    frames(p) {
      const v = MLZ.nums(p.ms).filter(x => x >= 0);
      if (v.length < 2) throw new Error('Type at least two response times, for example 120 95 3000');
      if (v.length > 30) throw new Error('Use 30 values or fewer so they fit on the picture');
      const s = v.slice().sort((a, b) => a - b), n = s.length, avg = v.reduce((a, b) => a + b, 0) / n;
      const at = q => JMZ.rank(q, n);
      const fr = [
        { st: 0, say: `You typed ${n} response times. First they are shown in the order they arrived.` },
        { st: 1, say: 'Now they are sorted from fastest to slowest. Percentiles are read from this sorted list.' },
        { st: 2, avg, say: `Average: add them all (${r0(avg * n)} ms) and divide by ${n}. Average = <b>${MLZ.f2(avg, 1)} ms</b>. One slow value can pull it far away from what most users saw.` },
        { st: 3, mark: at(50), say: `Median (50th percentile): rank round(0.5 &times; ${n}) = ${at(50)}, value <b>${pct(s, 50)} ms</b>. Half of the users waited this long or less.` },
        { st: 4, mark: at(90), say: `90th percentile: rank round(0.9 &times; ${n}) = ${at(90)}, value <b>${pct(s, 90)} ms</b>. 90 percent of users waited this long or less.` },
        { st: 5, mark: at(95), say: `95th percentile: rank ${at(95)}, value <b>${pct(s, 95)} ms</b>.` },
        { st: 6, mark: at(99), say: `99th percentile: rank ${at(99)}, value <b>${pct(s, 99)} ms</b>. This is the slow tail that 1 in 100 users feels.` },
        { st: 7, end: true, say: `Targets are written with percentiles, for example "95 percent of requests under 500 ms". Here the 95th percentile is ${pct(s, 95)} ms, ${pct(s, 95) <= 500 ? 'which meets' : 'which misses'} that target, while the average says ${MLZ.f2(avg, 1)} ms.` }
      ];
      fr.v = v; fr.s = s;
      return fr;
    },
    paint(z, f, fr) {
      const c = z.col, list = f.st >= 1 ? fr.s : fr.v, n = list.length, max = Math.max(...list);
      const x0 = 30, w = (z.W - 60) / n, base = 210;
      list.forEach((v, i) => {
        const h = Math.max(2, v / max * 160), x = x0 + i * w;
        const marked = f.st >= 3 && [50, 90, 95, 99].some(q => JMZ.rank(q, n) - 1 === i && f.st >= { 50: 3, 90: 4, 95: 5, 99: 6 }[q]);
        MLZ.rr(z.g, x + 2, base - h, w - 4, h, 3, { fill: marked ? c.red : (c.accent || '#2563eb') });
        if (n <= 20) D.text(z.g, String(v), x + w / 2, base + 14, { a: 'center', s: MLZ.fit(z.g, String(v), w - 2, 11), c: c.ink2 });
      });
      D.line(z.g, x0, base, z.W - 30, base, c.line, 1.2);
      if (f.st >= 2) {
        const y = base - fr.avg / max * 160;
        D.line(z.g, x0, y, z.W - 30, y, c.orange || '#ea580c', 2, [6, 4]);
        D.text(z.g, `average ${MLZ.f2(fr.avg, 1)}`, z.W - 32, y - 5, { a: 'right', s: 12, b: true, c: c.orange || '#ea580c' });
      }
      const s = fr.s, lab = [['Median', 50, 3], ['P90', 90, 4], ['P95', 95, 5], ['P99', 99, 6]];
      lab.forEach(([nm, q, st], i) => {
        if (f.st < st) return;
        MLZ.box(z, 30 + i * 150, 248, 140, 40, `${nm}: ${JMZ.pct(s, q)} ms`, { fill: CYP.tint(z, 'red', 0.16), b: true });
      });
      if (f.end) banner(z, z.H - 38, 'Write targets with percentiles, not averages', true);
    }
  });
})();

/* =====================================================================================================
   Foundations 2.1  Little's law: users, throughput, response time and think time
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner } = CYP;
  trace('jmlittle', {
    title: "Little's law: how many virtual users do I need?",
    sub: 'Give the throughput you must reach, the response time you expect and the think time between clicks. Each step builds the formula N = X × (R + Z) and the answer.',
    W: 660, H: 340,
    params: [
      { k: 'x', label: 'Target throughput X (requests per second)', type: 'range', v: 50, min: 5, max: 500, step: 5 },
      { k: 'r', label: 'Response time R (seconds)', type: 'range', v: 0.5, min: 0.1, max: 5, step: 0.1 },
      { k: 'zz', label: 'Think time Z (seconds)', type: 'range', v: 4.5, min: 0, max: 30, step: 0.5 }
    ],
    tips: [
      { t: 'Play it: 50 requests per second with 5 second cycles needs 250 users.', play: true },
      { t: 'No think time: far fewer users give the same load.', set: { zz: 0 }, play: true },
      { t: 'A slower server holds each user longer.', set: { zz: 4.5, r: 2 }, play: true }
    ],
    frames(p) {
      const x = +p.x, r = +p.r, zt = +p.zz, cyc = r + zt, n = x * cyc;
      return [
        { k: 1, say: `Each virtual user does a cycle: wait for the answer (R = ${MLZ.f2(r, 1)} s), then think (Z = ${MLZ.f2(zt, 1)} s). One cycle takes R + Z = <b>${MLZ.f2(cyc, 1)} s</b>.` },
        { k: 2, say: `So one user sends 1 / ${MLZ.f2(cyc, 1)} = <b>${MLZ.f2(1 / cyc, 3)}</b> requests per second.` },
        { k: 3, say: `You need X = ${x} requests per second in total. Little's law says users N = X &times; (R + Z).` },
        { k: 4, end: true, n, say: `N = ${x} &times; ${MLZ.f2(cyc, 1)} = <b>${MLZ.f2(n, 1)}</b>, so about <b>${Math.ceil(n)} virtual users</b>. ${zt === 0 ? 'With no think time each user hammers the server, which is not how real people behave.' : 'Think time makes each user gentle, so you need many of them, just like real shoppers.'}` }
      ];
    },
    paint(z, f) {
      const c = z.col, x = +z.p.x, r = +z.p.r, zt = +z.p.zz, cyc = r + zt;
      const L = 30, W = z.W - 60, s = W / Math.max(cyc, 0.1);
      if (f.k >= 1) {
        MLZ.rr(z.g, L, 30, r * s, 40, 6, { fill: CYP.tint(z, 'blue', 0.4), stroke: c.line });
        if (zt > 0) MLZ.rr(z.g, L + r * s, 30, zt * s, 40, 6, { fill: CYP.tint(z, 'green', 0.3), stroke: c.line });
        D.text(z.g, `R ${MLZ.f2(r, 1)} s`, L + 6, 55, { s: MLZ.fit(z.g, 'R 0.0 s', Math.max(r * s - 8, 20), 12), b: true, c: c.ink });
        if (zt > 0) D.text(z.g, `think Z ${MLZ.f2(zt, 1)} s`, L + r * s + 8, 55, { s: 12, b: true, c: c.ink });
        D.text(z.g, 'one user cycle', L, 22, { s: 12, b: true, c: c.ink2 });
      }
      if (f.k >= 2) MLZ.box(z, L, 90, 280, 40, `one user: ${MLZ.f2(1 / cyc, 3)} req/s`, { fill: CYP.tint(z, 'purple', 0.16), b: true });
      if (f.k >= 3) MLZ.box(z, L + 300, 90, W - 300, 40, `need X = ${x} req/s`, { fill: CYP.tint(z, 'orange', 0.18), b: true });
      if (f.k >= 3) { MLZ.rr(z.g, L, 150, W, 70, 12, { fill: c.surf, stroke: c.line }); D.text(z.g, 'N = X × (R + Z)', z.W / 2, 180, { a: 'center', s: 22, b: true, c: c.ink }); if (f.n !== undefined) D.text(z.g, `N = ${x} × ${MLZ.f2(cyc, 1)} = ${MLZ.f2(f.n, 1)}`, z.W / 2, 208, { a: 'center', s: 15, b: true, c: c.ink2 }); }
      if (f.end) banner(z, z.H - 40, `About ${Math.ceil(f.n)} virtual users`, true);
    }
  });
})();

/* =====================================================================================================
   Foundations 2.2  The performance testing life cycle for a real project
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { stages, panel } = (() => {
    function stages(z, names, y, st) {
      const c = z.col, n = names.length, gap = 8, w = (z.W - 32 - gap * (n - 1)) / n, h = 54;
      names.forEach((nm, i) => {
        const x = 16 + i * (w + gap), s = st[i] || '';
        const fill = s === 'cur' ? CYP.tint(z, 'blue', 0.3) : s === 'ok' ? CYP.tint(z, 'green', 0.25) : c.surf;
        MLZ.rr(z.g, x, y, w, h, 9, { fill, stroke: s === 'cur' ? c.cv : c.line, w: s === 'cur' ? 2.2 : 1.2 });
        String(nm).split('\n').forEach((ln, k, a) => MLZ.D.text(z.g, ln, x + w / 2, y + h / 2 + 5 + (k - (a.length - 1) / 2) * 15, { a: 'center', s: MLZ.fit(z.g, ln, w - 8, 12, { b: true }), b: true, c: c.ink }));
      });
    }
    function panel(z, x, y, w, h, title, text, col) {
      MLZ.rr(z.g, x, y, w, h, 10, { fill: CYP.tint(z, col, 0.14), stroke: z.col.line });
      MLZ.D.text(z.g, title, x + 12, y + 22, { s: 13, b: true, c: z.col.ink });
      MLZ.wrap(z.g, text, x + 12, y + 42, w - 24, { s: 12, c: z.col.ink2 });
    }
    return { stages, panel };
  })();
  const { banner } = CYP;
  const ST = ['Requirements\nand targets', 'Workload\nmodel', 'Test\nenvironment', 'Scripts\nand data', 'Run the\ntests', 'Analyse\nand tune', 'Report'];
  const APP = {
    shop: { n: 'an online shop before a big sale', d: ['95 percent of checkout pages under 2 s at 3 times the normal peak, under 1 percent errors.', 'From last year\'s sale logs: 60 percent browse, 30 percent search, 10 percent buy.', 'A copy of production sized like it, with test payment gateway stubs.', 'Record browse, search and buy. Correlate the cart id. 5,000 test accounts in a CSV file.', 'Smoke, then load at peak, stress to 3 times peak, a 1 hour spike at sale start.', 'Checkout database queries were slow. An index cut p95 from 4.1 s to 1.2 s.', 'Go for the sale, with a watch on the payment service.'] },
    bank: { n: 'a bank app at month end', d: ['Login and balance p95 under 1 s for 20,000 users in the busy hour.', 'Salary day traffic: logins jump at 9 AM, transfers peak at noon.', 'Isolated test bank with masked customer data, same server sizes.', 'Login with one time password stubbed, transfer with token correlation.', 'Load at month end peak, soak for 8 hours to catch memory leaks.', 'Session store memory grew all night. A cache setting fixed it.', 'Pass with one risk: the statement PDF service needs a second server.'] },
    exam: { n: 'an exam results website', d: ['Results page p95 under 3 s for 200,000 students in the first 10 minutes.', 'Almost everyone arrives in the first minutes after the announcement.', 'Cloud copy with the same load balancer and CDN setup.', 'Search by roll number from a CSV file of fake roll numbers.', 'Spike test to 200,000 users in 2 minutes, then hold.', 'The database hit its connection limit. Results were moved behind a cache.', 'Pass after the cache change, retest planned a week before results day.'] }
  };
  trace('jmlife', {
    title: 'The performance testing life cycle for a real project',
    sub: 'Choose a project. Each step moves to the next stage of the life cycle and shows what the team writes down or does at that stage for that project.',
    W: 660, H: 330,
    params: [{ k: 'app', label: 'Project', type: 'select', v: 'shop', opts: Object.entries(APP).map(([k, v]) => [k, v.n]) }],
    tips: [{ t: 'Play the online shop.', play: true }, { t: 'The bank app needs a soak test.', set: { app: 'bank' }, play: true }, { t: 'Exam results are one big spike.', set: { app: 'exam' }, play: true }],
    frames(p) {
      const A = APP[p.app];
      return ST.map((s, i) => ({ k: i, end: i === ST.length - 1, say: `<b>${s.replace('\n', ' ')}</b> for ${A.n}: ${A.d[i]}` }));
    },
    paint(z, f) {
      const A = APP[z.p.app];
      stages(z, ST, 20, ST.map((_, i) => i === f.k ? 'cur' : i < f.k ? 'ok' : ''));
      panel(z, 16, 100, z.W - 32, 110, ST[f.k].replace('\n', ' '), A.d[f.k], 'blue');
      if (f.end) banner(z, z.H - 40, 'Targets first, tests second, decisions last', true);
    }
  });
})();

/* =====================================================================================================
   Setup 1.1  Install Java and JMeter, one layer at a time, for your computer
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner } = CYP;
  const OS = {
    win: { t: 'Windows 10 or 11', java: 'winget install EclipseAdoptium.Temurin.21.JDK', home: 'setx JAVA_HOME "C:\\Program Files\\Eclipse Adoptium\\jdk-21..."', check: 'java -version', unpack: 'Extract apache-jmeter-5.6.3.zip to C:\\tools (no spaces in the path)', path: 'setx PATH "%PATH%;C:\\tools\\apache-jmeter-5.6.3\\bin"', run: 'jmeter.bat', hash: 'certutil -hashfile apache-jmeter-5.6.3.zip SHA512' },
    mac: { t: 'macOS', java: 'brew install --cask temurin@21', home: 'export JAVA_HOME=$(/usr/libexec/java_home -v 21)', check: 'java -version', unpack: 'tar -xzf apache-jmeter-5.6.3.tgz -C ~/tools', path: 'export PATH="$HOME/tools/apache-jmeter-5.6.3/bin:$PATH"', run: 'jmeter', hash: 'shasum -a 512 apache-jmeter-5.6.3.tgz' },
    lin: { t: 'Linux (Ubuntu or Debian)', java: 'sudo apt install openjdk-21-jdk', home: 'export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64', check: 'java -version', unpack: 'tar -xzf apache-jmeter-5.6.3.tgz -C ~/tools', path: 'export PATH="$HOME/tools/apache-jmeter-5.6.3/bin:$PATH"', run: 'jmeter', hash: 'sha512sum apache-jmeter-5.6.3.tgz' }
  };
  trace('jminstall', {
    title: 'Install Java and JMeter on your computer, layer by layer',
    sub: 'Pick your computer and how much memory JMeter may use. Each step adds one layer and shows the exact command for your system.',
    W: 660, H: 380,
    params: [
      { k: 'os', label: 'Your computer', type: 'select', v: 'win', opts: Object.entries(OS).map(([k, v]) => [k, v.t]) },
      { k: 'heap', label: 'JMeter heap in GB (default 1)', type: 'range', v: 1, min: 1, max: 8, step: 1 }
    ],
    tips: [{ t: 'Play it for Windows.', play: true }, { t: 'A Mac with a 4 GB heap.', set: { os: 'mac', heap: 4 }, play: true }, { t: 'Ubuntu.', set: { os: 'lin', heap: 2 }, play: true }],
    frames(p) {
      const O = OS[p.os], heapLine = p.os === 'win' ? `set HEAP=-Xms${p.heap}g -Xmx${p.heap}g -XX:MaxMetaspaceSize=256m` : `export HEAP="-Xms${p.heap}g -Xmx${p.heap}g -XX:MaxMetaspaceSize=256m"`;
      return [
        { k: 0, cmd: O.java, say: `Layer 1: install a Java Development Kit. JMeter 5.6.3 runs on Java 8 or newer. Java 21 is a long term support version and also suits the coming JMeter 6.` },
        { k: 1, cmd: `${O.home}\n${O.check}`, say: 'Layer 2: point JAVA_HOME at the JDK and check that java -version prints 21.' },
        { k: 2, cmd: `${O.hash}\n(compare with the .sha512 file from jmeter.apache.org)`, say: 'Layer 3: download JMeter 5.6.3 from jmeter.apache.org and check its SHA-512 checksum, so you know the file is genuine and complete.' },
        { k: 3, cmd: O.unpack, say: 'Layer 4: unpack it into a folder whose path has no spaces. Spaces cause trouble later in distributed testing.' },
        { k: 4, cmd: O.path, say: 'Layer 5: add the bin folder to PATH so jmeter works from any terminal.' },
        { k: 5, cmd: p.os === 'win' ? `bin\\setenv.bat:\n${heapLine}` : `bin/setenv.sh:\n${heapLine}`, say: `Layer 6: give JMeter ${p.heap} GB of heap in a setenv file. The default is 1 GB.` },
        { k: 6, end: true, cmd: `${O.run}          (opens the GUI)\njmeter -v       (prints the version)`, say: `Done: ${O.t}, Java 21, JMeter 5.6.3 with a ${p.heap} GB heap. Run ${O.run} to open the GUI.` }
      ];
    },
    paint(z, f) {
      const c = z.col, L = ['Your computer', 'Java JDK 21', 'JAVA_HOME set', 'JMeter 5.6.3 checked', 'PATH has bin', `Heap ${z.p.heap} GB`, 'jmeter runs'];
      const cols = ['blue', 'green', 'green', 'red', 'purple', 'orange', 'blue'];
      L.forEach((t, i) => {
        if (i > f.k) return;
        const y = 300 - i * 42;
        MLZ.rr(z.g, 16, y, 250, 36, 8, { fill: CYP.tint(z, cols[i], i === f.k && !f.end ? 0.45 : 0.2), stroke: i === f.k && !f.end ? c.cv : c.line, w: i === f.k ? 2 : 1.2 });
        D.text(z.g, t, 141, y + 23, { a: 'center', s: 13, b: true, c: c.ink });
      });
      const lines = [];
      String(f.cmd).split('\n').forEach(ln => { let cur = ''; ln.split(' ').forEach(w => { if (cur && (cur + ' ' + w).length > 44) { lines.push(cur); cur = '  ' + w; } else cur = cur ? cur + ' ' + w : w; }); lines.push(cur); });
      MLZ.rr(z.g, 284, 14, z.W - 300, 34 + lines.length * 17, 10, { fill: c.surf, stroke: c.line });
      D.text(z.g, 'Command for ' + OS[z.p.os].t, 296, 34, { s: 12.5, b: true, c: c.ink });
      lines.forEach((ln, i) => D.text(z.g, ln, 296, 56 + i * 17, { s: MLZ.fit(z.g, ln, z.W - 320, 12, { mono: true }), mono: true, c: c.ink2 }));
      if (f.end) banner(z, z.H - 36, 'JMeter is ready on your computer', true);
    }
  });
})();

/* =====================================================================================================
   Setup 1.2  The order JMeter runs elements in, and which elements apply to which sampler
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner } = CYP;
  const KIND = { C: ['Config', 'purple'], P: ['Pre processor', 'teal'], T: ['Timer', 'orange'], S: ['Sampler', 'green'], O: ['Post processor', 'blue'], A: ['Assertion', 'red'], L: ['Listener', 'pink'] };
  const PLANS = {
    doc: { n: 'The manual example: everything under one controller', tree: [['Controller', 0, 'X'], ['Post-Processor 1', 1, 'O'], ['Sampler 1', 1, 'S'], ['Sampler 2', 1, 'S'], ['Timer 1', 1, 'T'], ['Assertion 1', 1, 'A'], ['Pre-Processor 1', 1, 'P'], ['Timer 2', 1, 'T'], ['Post-Processor 2', 1, 'O']] },
    nested: { n: 'An assertion on one sampler only', tree: [['Thread Group', 0, 'X'], ['HTTP Defaults', 1, 'C'], ['Think time', 1, 'T'], ['Home', 1, 'S'], ['Check title', 2, 'A'], ['Login', 1, 'S'], ['Extract token', 2, 'O'], ['Summary Report', 1, 'L']] }
  };
  const ORDER = 'CPTSOAL';
  function plan(p) {
    const tree = PLANS[p.plan].tree, out = [];
    tree.forEach((n, i) => {
      if (n[2] !== 'S') return;
      // elements in scope: siblings at the sampler's level (not samplers) and its own children
      const lvl = n[1], scope = [];
      tree.forEach((m, j) => {
        if (m[2] === 'S' || m[2] === 'X') return;
        if (m[1] === lvl) scope.push(j);
        else if (m[1] === lvl + 1 && j > i && tree.slice(i + 1, j).every(q => q[1] > lvl)) scope.push(j);
      });
      const run = [];
      ORDER.split('').forEach(k => { if (k === 'S') run.push(i); else scope.filter(j => tree[j][2] === k).forEach(j => run.push(j)); });
      out.push({ s: i, run });
    });
    return out;
  }
  trace('jmorder', {
    title: 'In which order does JMeter run the elements?',
    sub: 'Pick a tree. For each sampler the trace collects the elements in its scope, then runs them in JMeter\'s fixed order: config, pre processors, timers, the sampler, post processors, assertions, listeners.',
    W: 660, H: 380,
    params: [{ k: 'plan', label: 'Test plan tree', type: 'select', v: 'doc', opts: Object.entries(PLANS).map(([k, v]) => [k, v.n]) }],
    tips: [{ t: 'Play the example from the JMeter manual.', play: true }, { t: 'An assertion under one sampler applies only to it.', set: { plan: 'nested' }, play: true }],
    frames(p) {
      const tree = PLANS[p.plan].tree, fr = [];
      plan(p).forEach(({ s, run }) => {
        run.forEach((j, k) => {
          const kind = tree[j][2];
          fr.push({ s, run: run.slice(0, k + 1), cur: j, say: kind === 'S' ? `<b>${tree[j][0]}</b> sends its request now.` : `Before or after <b>${tree[s][0]}</b>: run <b>${tree[j][0]}</b> (${KIND[kind][0]}).` });
        });
      });
      fr.push({ end: true, run: [], say: 'Samplers and controllers run in tree order. Every other element runs by type and scope: it applies to the samplers at its own level and below.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, tree = PLANS[z.p.plan].tree;
      tree.forEach((n, i) => {
        const y = 18 + i * 34, x = 16 + n[1] * 26, k = KIND[n[2]];
        const on = f.cur === i, done = f.run && f.run.includes(i);
        MLZ.rr(z.g, x, y, 250 - n[1] * 26, 28, 7, { fill: on ? CYP.tint(z, k ? k[1] : 'blue', 0.55) : done ? CYP.tint(z, k ? k[1] : 'blue', 0.22) : c.surf, stroke: on ? c.cv : c.line, w: on ? 2.2 : 1.1 });
        D.text(z.g, n[0], x + 10, y + 19, { s: 12.5, b: true, c: c.ink });
        if (k) D.text(z.g, k[0], x + 240 - n[1] * 26, y + 19, { a: 'right', s: 10.5, c: c.ink2 });
      });
      if (f.run && f.run.length) {
        D.text(z.g, `Run order for ${tree[f.s][0]}`, 300, 30, { s: 13, b: true, c: c.ink });
        f.run.forEach((j, k) => MLZ.box(z, 300, 42 + k * 32, z.W - 316, 26, `${k + 1}. ${tree[j][0]}`, { fill: CYP.tint(z, KIND[tree[j][2]][1], 0.25), s: 12.5, b: true }));
      }
      if (f.end) banner(z, z.H - 36, 'Order by type, scope by place in the tree', true);
    }
  });
})();

/* =====================================================================================================
   Setup 2.2  Where does a property value come from? Properties against variables
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner } = CYP;
  trace('jmprops', {
    title: 'Which value wins? jmeter.properties, user.properties and -J',
    sub: 'Set the value of the property "users" in each place. JMeter reads them in order, and each later place overrides the earlier one. Then the plan reads it with ${__P(users,1)}.',
    W: 660, H: 340,
    params: [
      { k: 'jp', label: 'In bin/jmeter.properties', type: 'text', v: '' },
      { k: 'up', label: 'In bin/user.properties', type: 'text', v: '10' },
      { k: 'cli', label: 'On the command line -Jusers=', type: 'text', v: '50' }
    ],
    tips: [{ t: 'Play it: the command line wins.', play: true }, { t: 'No -J: user.properties wins.', set: { cli: '' }, play: true }, { t: 'Nowhere set: the default in __P is used.', set: { jp: '', up: '', cli: '' }, play: true }],
    frames(p) {
      const src = [['bin/jmeter.properties', p.jp], ['bin/user.properties', p.up], ['-Jusers on the command line', p.cli]];
      let val = null, from = '';
      const fr = [];
      src.forEach(([where, v], i) => {
        const has = String(v).trim() !== '';
        if (has) { val = String(v).trim(); from = where; }
        fr.push({ k: i, val, say: has ? `JMeter reads <b>${where}</b>: users = ${String(v).trim()}. This ${i ? 'overrides anything before it' : 'is the first value'}.` : `JMeter reads <b>${where}</b>: users is not set here, so the value stays ${val === null ? 'unset' : val}.` });
      });
      fr.push({ k: 3, val, end: true, say: val === null ? '${__P(users,1)} finds no property, so it returns its default: <b>1</b>.' : `\${__P(users,1)} returns <b>${val}</b>, from ${from}. Every thread sees the same property value.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, names = ['jmeter.properties', 'user.properties', '-J on command line', '${__P(users,1)} in the plan'];
      const vals = [z.p.jp, z.p.up, z.p.cli];
      names.forEach((nm, i) => {
        if (i > f.k) return;
        const y = 20 + i * 62, set = i < 3 && String(vals[i]).trim() !== '';
        MLZ.rr(z.g, 16, y, 330, 50, 10, { fill: i === 3 ? CYP.tint(z, 'green', 0.3) : set ? CYP.tint(z, 'blue', 0.25) : c.surf, stroke: i === f.k ? c.cv : c.line, w: i === f.k ? 2.2 : 1.2 });
        D.text(z.g, nm, 30, y + 22, { s: 13, b: true, c: c.ink, mono: i === 3 });
        D.text(z.g, i === 3 ? `= ${f.val === null ? '1 (default)' : f.val}` : set ? `users=${String(vals[i]).trim()}` : 'not set', 30, y + 41, { s: 12, c: c.ink2, mono: true });
        if (i < 3 && i < f.k) D.arrow(z.g, 181, y + 50, 181, y + 62, c.line, 1.5);
      });
      MLZ.rr(z.g, 370, 20, z.W - 386, 120, 10, { fill: CYP.tint(z, 'orange', 0.14), stroke: c.line });
      D.text(z.g, 'Property or variable?', 382, 42, { s: 13, b: true, c: c.ink });
      MLZ.wrap(z.g, 'A property is global: one value for the whole JMeter. A variable belongs to one thread: ${token} can differ for every user.', 382, 62, z.W - 410, { s: 12, c: c.ink2 });
      if (f.end) banner(z, z.H - 36, 'Later places override earlier ones', true);
    }
  });

  trace('jmvars', {
    title: 'Variables belong to one thread, properties are shared',
    sub: 'Pick how many users run and what thread 1 changes. Watch which threads see the new value.',
    W: 660, H: 330,
    params: [
      { k: 'n', label: 'Threads (users)', type: 'range', min: 2, max: 5, step: 1, v: 3 },
      { k: 'act', label: 'Thread 1 runs', type: 'select', v: 'var', opts: [['var', 'vars.put("cart", value)'], ['prop', 'props.put("cart", value)'], ['set', '${__setProperty(cart,value)}']] },
      { k: 'val', label: 'New value', type: 'text', v: 'C-9' }
    ],
    tips: [{ t: 'Play it: a variable changes for thread 1 only.', play: true }, { t: 'Now a property: every thread sees it.', set: { act: 'prop' }, play: true }],
    frames(p) {
      const n = +p.n, v = String(p.val).trim() || 'C-9', shared = p.act !== 'var';
      const how = p.act === 'var' ? 'vars.put' : p.act === 'prop' ? 'props.put' : '__setProperty';
      return [
        { k: 0, say: `${n} threads start. Each thread gets its own copy of the variables, so ${'${cart}'} is empty in every thread. The property cart is not set yet.` },
        { k: 1, say: `Thread 1 runs <b>${how}</b> with the value ${v}.` },
        { k: 2, say: shared ? `It was a <b>property</b>. There is only one property store for the whole JMeter, so every thread now reads ${v} with ${'${__P(cart)}'} or props.get.` : `It was a <b>variable</b>. Only thread 1 has ${'${cart}'} = ${v}. The other ${n - 1} threads still have it empty.` },
        { k: 3, end: true, shared, say: shared ? 'Use properties for settings shared by everybody, like the host, the number of users or a token fetched once in setUp.' : 'Use variables for things that differ per user, like a login token, a cart id or a row from a CSV file.' }
      ].map(f => Object.assign(f, { n, v, shared }));
    },
    paint(z, f) {
      const c = z.col, n = f.n, bw = Math.min(110, (z.W - 40 - (n - 1) * 12) / n);
      MLZ.rr(z.g, 20, 16, z.W - 40, 54, 10, { fill: f.k >= 2 && f.shared ? CYP.tint(z, 'green', 0.3) : CYP.tint(z, 'orange', 0.14), stroke: c.line });
      D.text(z.g, 'Properties (one store for the whole JMeter)', 34, 38, { s: 13, b: true, c: c.ink });
      D.text(z.g, f.k >= 2 && f.shared ? `cart = ${f.v}` : 'cart is not set', 34, 58, { s: 12, c: c.ink2, mono: true });
      for (let i = 0; i < n; i++) {
        const x = 20 + i * (bw + 12), y = 110, mine = i === 0 && f.k >= 2 && !f.shared, sees = f.k >= 2 && (f.shared || i === 0);
        MLZ.rr(z.g, x, y, bw, 120, 10, { fill: mine ? CYP.tint(z, 'blue', 0.3) : c.surf, stroke: i === 0 && f.k >= 1 ? c.cv : c.line, w: i === 0 && f.k >= 1 ? 2.2 : 1.2 });
        D.text(z.g, `Thread ${i + 1}`, x + 10, y + 22, { s: 13, b: true, c: c.ink });
        D.text(z.g, 'variables', x + 10, y + 46, { s: 11, c: c.ink2 });
        D.text(z.g, mine ? `cart=${f.v}` : 'cart=', x + 10, y + 64, { s: 12, c: c.ink, mono: true });
        D.text(z.g, 'reads property', x + 10, y + 90, { s: 11, c: c.ink2 });
        D.text(z.g, sees && f.shared ? f.v : 'none', x + 10, y + 108, { s: 12, c: c.ink, mono: true });
        if (f.k >= 2 && f.shared) D.arrow(z.g, x + bw / 2, 72, x + bw / 2, y - 2, c.line, 1.4);
      }
      if (f.end) banner(z, z.H - 36, f.shared ? 'Properties: shared by all threads' : 'Variables: private to each thread', true);
    }
  });
})();

/* =====================================================================================================
   Build 1.1  Thread Group, Concurrency Thread Group (stairs) and Open Model Thread Group: load over time
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { chart } = JMZ;
  const { banner } = CYP;
  const M = {
    tg: { n: 'Thread Group (classic)', y: 'active threads' },
    ctg: { n: 'Concurrency Thread Group (plugin)', y: 'active threads' },
    open: { n: 'Open Model Thread Group', y: 'new arrivals per second' }
  };
  function level(p, t) {
    const n = +p.n, ramp = +p.ramp, steps = +p.steps;
    if (t > ramp + +p.hold) return 0;
    if (p.model === 'tg') return ramp === 0 ? n : Math.min(n, Math.floor(t * n / ramp) + 1);
    if (p.model === 'ctg') {
      if (t >= ramp) return n;
      if (steps > 0) return Math.min(n, Math.round(n * (Math.floor(t / (ramp / steps)) + 1) / steps));
      return Math.max(1, Math.round(n * t / ramp));
    }
    return ramp === 0 ? n : Math.min(n, n * t / ramp);
  }
  trace('jmthreads', {
    title: 'Three ways to shape the load: users over time',
    sub: 'Choose a thread group and its settings. Each step moves the clock forward. The line shows how many threads are busy, or for the open model how many new users arrive each second.',
    W: 660, H: 360,
    params: [
      { k: 'model', label: 'Thread group', type: 'select', v: 'tg', opts: Object.entries(M).map(([k, v]) => [k, v.n]) },
      { k: 'n', label: 'Users (or arrivals per second)', type: 'range', v: 10, min: 2, max: 40, step: 1 },
      { k: 'ramp', label: 'Ramp-up (seconds)', type: 'range', v: 20, min: 0, max: 60, step: 5 },
      { k: 'steps', label: 'Steps (Concurrency Thread Group)', type: 'range', v: 4, min: 0, max: 8, step: 1 },
      { k: 'hold', label: 'Hold time after ramp-up (seconds)', type: 'range', v: 30, min: 10, max: 60, step: 10 }
    ],
    tips: [
      { t: 'Play the classic Thread Group.', play: true },
      { t: 'Stairs: 4 steps of the Concurrency Thread Group.', set: { model: 'ctg', steps: 4 }, play: true },
      { t: 'Open model: users arrive at a rate, however slow the server is.', set: { model: 'open' }, play: true }
    ],
    frames(p) {
      const end = +p.ramp + +p.hold, fr = [], m = M[p.model];
      const intro = p.model === 'tg' ? `A classic Thread Group with ${p.n} threads and ${p.ramp} s ramp-up starts one new thread every ${p.ramp > 0 ? (p.ramp / p.n).toFixed(1) : 0} s. Each thread loops through the samplers until the duration ends.`
        : p.model === 'ctg' ? `The Concurrency Thread Group keeps a target of ${p.n} threads busy. ${+p.steps ? `It climbs in ${p.steps} stairs over ${p.ramp} s` : `It climbs smoothly over ${p.ramp} s`}, then holds for ${p.hold} s. If a thread ends, a new one takes its place.`
        : `The Open Model Thread Group does not count threads. It starts a new user at random moments so that on average ${p.n} arrive each second after ${p.ramp} s. Schedule: rate(0) random_arrivals(${p.ramp} sec) rate(${p.n}/sec) random_arrivals(${p.hold} sec).`;
      fr.push({ t: 0, say: intro });
      const N = 8;
      for (let i = 1; i <= N; i++) {
        const t = Math.round(end * i / N), v = level(p, t);
        fr.push({ t, say: `At ${t} s: <b>${Math.round(v * 10) / 10}</b> ${m.y}. ${t < +p.ramp ? 'Still ramping up.' : 'Holding steady, this is the part of the test you measure.'}` });
      }
      fr[fr.length - 1].end = true;
      fr[fr.length - 1].say += p.model === 'open' ? ' A slow server cannot slow down new arrivals here, just like real shoppers who keep coming.' : ' A closed model: when the server slows down, each thread waits, so fewer requests are sent.';
      return fr;
    },
    paint(z, f) {
      const p = z.p, c = z.col, end = +p.ramp + +p.hold, pts = [];
      for (let t = 0; t <= f.t; t += Math.max(0.25, end / 240)) pts.push([t, level(p, t)]);
      pts.push([f.t, level(p, f.t)]);
      chart(z, [16, 14, z.W - 60, 250], [0, end + 2], [0, +p.n * 1.15], [
        { pts: [[0, +p.n], [end, +p.n]], col: c.green, dash: [6, 4], label: p.model === 'open' ? 'Target rate' : 'Target users' },
        { pts, col: c.accent || '#2563eb', label: M[p.model].y }
      ], { legend: true, xl: 'seconds' });
      if (f.end) banner(z, z.H - 36, M[p.model].n, true);
    }
  });
})();

/* =====================================================================================================
   Build 1.2  How JMeter builds one HTTP request from the sampler, the defaults and the managers
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner } = CYP;
  trace('jmhttp', {
    title: 'Build one request: sampler, defaults and managers',
    sub: 'Fill some fields in the HTTP Request and leave others empty. Step through to see where every part of the final request comes from.',
    W: 660, H: 360,
    params: [
      { k: 'server', label: 'HTTP Request: Server Name (empty uses Defaults)', type: 'text', v: '' },
      { k: 'path', label: 'HTTP Request: Path', type: 'text', v: '/api/products' },
      { k: 'method', label: 'HTTP Request: Method', type: 'select', v: 'GET', opts: [['GET', 'GET'], ['POST', 'POST'], ['PUT', 'PUT'], ['DELETE', 'DELETE']] },
      { k: 'dserver', label: 'HTTP Request Defaults: Server Name', type: 'text', v: 'localhost' },
      { k: 'ua', label: 'Header Manager: User-Agent', type: 'text', v: 'Mozilla/5.0' },
      { k: 'cookie', label: 'Cookie Manager holds a SESSION cookie', type: 'check', v: true }
    ],
    tips: [{ t: 'Play it: the server comes from the Defaults.', play: true }, { t: 'Type a server in the sampler: it wins over the Defaults.', set: { server: 'shop.test' }, play: true }],
    frames(p) {
      const host = String(p.server).trim() || String(p.dserver).trim() || '(missing)';
      const from = String(p.server).trim() ? 'the sampler itself' : 'HTTP Request Defaults';
      const lines = [];
      const fr = [];
      lines.push(`${p.method} ${p.path || '/'} HTTP/1.1`);
      fr.push({ n: 1, lines: lines.slice(), say: `The sampler gives the method <b>${p.method}</b> and the path <b>${p.path || '/'}</b>.` });
      lines.push(`Host: ${host}:8080`);
      fr.push({ n: 2, lines: lines.slice(), say: host === '(missing)' ? 'No server in the sampler and none in the Defaults. JMeter cannot send this request and the sample fails.' : `The server <b>${host}</b> comes from ${from}. Empty fields in a sampler are filled from HTTP Request Defaults in scope. A value typed in the sampler always wins.` });
      if (String(p.ua).trim()) { lines.push(`User-Agent: ${String(p.ua).trim()}`); }
      fr.push({ n: 3, lines: lines.slice(), say: String(p.ua).trim() ? 'The HTTP Header Manager adds its headers to every request in its scope. If a sampler has its own Header Manager, the two lists are merged and the closer one wins for the same name.' : 'No headers in the Header Manager, so only the headers JMeter always sends are added.' });
      if (p.cookie) lines.push('Cookie: SESSION=4f1c...');
      fr.push({ n: 4, lines: lines.slice(), say: p.cookie ? 'The HTTP Cookie Manager adds the cookies this thread received earlier, just like a browser. Each thread has its own cookies.' : 'The Cookie Manager has no cookie yet for this thread, so no Cookie header is sent.' });
      fr.push({ n: 5, lines: lines.slice(), end: true, ok: host !== '(missing)', say: host === '(missing)' ? 'Fill a server in the Defaults or in the sampler.' : 'JMeter sends the request, waits for the answer, and records one sample with its time, code and size.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      const boxes = [['HTTP Request (sampler)', 'blue'], ['HTTP Request Defaults', 'green'], ['HTTP Header Manager', 'orange'], ['HTTP Cookie Manager', 'purple']];
      boxes.forEach(([t, col], i) => {
        const y = 16 + i * 58, on = f.n === i + 1;
        MLZ.rr(z.g, 16, y, 220, 46, 10, { fill: CYP.tint(z, col, on ? 0.35 : 0.12), stroke: on ? c.cv : c.line, w: on ? 2.2 : 1.2 });
        D.text(z.g, t, 28, y + 28, { s: 12.5, b: true, c: c.ink });
        if (on) D.arrow(z.g, 238, y + 23, 268, 60 + Math.min(i, 3) * 24, c.line, 1.6);
      });
      MLZ.rr(z.g, 272, 16, z.W - 288, 220, 10, { fill: c.surf, stroke: c.line });
      D.text(z.g, 'The request JMeter sends', 286, 38, { s: 13, b: true, c: c.ink });
      f.lines.forEach((ln, i) => D.text(z.g, ln, 286, 66 + i * 24, { s: 12.5, c: c.ink, mono: true }));
      if (f.end) banner(z, z.H - 36, f.ok ? 'Request ready to send' : 'No server: the sample fails', f.ok);
    }
  });
})();

/* =====================================================================================================
   Build 1.3  The HTTP(S) Test Script Recorder: a proxy between the browser and the site
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner } = CYP;
  trace('jmproxy', {
    title: 'Recording: JMeter sits between your browser and the site',
    sub: 'Type the addresses your browser loads, one per line, and a pattern to exclude. Each step sends one request through the recorder on port 8888.',
    W: 660, H: 360,
    params: [
      { k: 'urls', label: 'Browser loads (one per line)', type: 'area', v: 'GET /\nGET /static/shop.css\nGET /static/logo.svg\nGET /login\nPOST /login\nGET /account' },
      { k: 'ex', label: 'URL Patterns to Exclude (regular expression)', type: 'text', v: '.*\\.(css|svg|png|js)' },
      { k: 'https', label: 'The site uses https', type: 'check', v: false }
    ],
    tips: [{ t: 'Play it: static files are filtered out.', play: true }, { t: 'Remove the pattern: everything is recorded.', set: { ex: '' }, play: true }],
    frames(p) {
      let re = null;
      try { re = String(p.ex).trim() ? new RegExp('^' + String(p.ex).trim() + '$') : null; } catch (e) { re = null; }
      const reqs = String(p.urls).split('\n').map(s => s.trim()).filter(Boolean).slice(0, 8);
      const fr = [{ i: -1, rec: [], say: `The browser is set to use the proxy localhost port 8888. ${p.https ? 'For https, JMeter makes a certificate for each site on the fly, signed by its own root certificate ApacheJMeterTemporaryRootCA, which you install in the browser first.' : 'For plain http no certificate is needed.'}` }];
      const rec = [];
      reqs.forEach((r, i) => {
        const path = r.split(/\s+/)[1] || '/';
        const skip = re && re.test(path);
        if (!skip) rec.push(r);
        fr.push({ i, rec: rec.slice(), skip, say: `The browser asks for <b>${r}</b>. JMeter passes it on to the site and sends the answer back. ${skip ? 'The path matches the exclude pattern, so <b>no sampler</b> is made.' : `It is saved as sampler <b>${path}-${rec.length}</b> in the Recording Controller.`}` });
      });
      fr.push({ i: reqs.length, rec: rec.slice(), end: true, say: `Recording done: ${rec.length} samplers from ${reqs.length} requests. Next you clean it up: rename samplers, remove extra headers, and replace recorded values like the csrf token with variables.` });
      fr.reqs = reqs;
      return fr;
    },
    paint(z, f, fr) {
      const c = z.col, reqs = fr.reqs || [];
      const node = (x, t, col) => { MLZ.rr(z.g, x, 20, 150, 50, 10, { fill: CYP.tint(z, col, 0.25), stroke: c.line }); D.text(z.g, t, x + 12, 50, { s: 13, b: true, c: c.ink }); };
      node(16, 'Browser', 'blue'); node(255, 'JMeter :8888', 'orange'); node(494, 'Brainy Shop', 'green');
      D.arrow(z.g, 168, 45, 253, 45, c.line, 1.6); D.arrow(z.g, 407, 45, 492, 45, c.line, 1.6);
      if (f.i >= 0 && f.i < reqs.length) D.text(z.g, reqs[f.i], 170, 36, { s: 11, c: c.ink2, mono: true });
      MLZ.rr(z.g, 255, 90, 389, 200, 10, { fill: c.surf, stroke: c.line });
      D.text(z.g, 'Recording Controller', 268, 112, { s: 13, b: true, c: c.ink });
      f.rec.forEach((r, i) => D.text(z.g, `${r.split(/\s+/)[1] || '/'}-${i + 1}   (${r.split(/\s+/)[0]})`, 272, 136 + i * 20, { s: 12, c: c.ink, mono: true }));
      if (f.skip) { MLZ.rr(z.g, 16, 90, 220, 40, 10, { fill: CYP.tint(z, 'red', 0.2), stroke: c.line }); D.text(z.g, 'Filtered out', 28, 115, { s: 12.5, b: true, c: c.ink }); }
      if (f.end) banner(z, z.H - 36, `${f.rec.length} samplers recorded`, true);
    }
  });
})();

/* =====================================================================================================
   Build 2.1  Logic controllers: which samplers run in each iteration of one thread
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner } = CYP;
  trace('jmctrl', {
    title: 'Logic controllers decide what runs in each loop',
    sub: 'One thread runs the plan several times. Change the controllers and step through the iterations to see which samplers run.',
    W: 660, H: 380,
    params: [
      { k: 'iters', label: 'Thread Group loops', type: 'range', v: 4, min: 1, max: 8, step: 1 },
      { k: 'inner', label: 'Loop Controller count (Product detail)', type: 'range', v: 2, min: 0, max: 4, step: 1 },
      { k: 'pct', label: 'Throughput Controller percent (Search)', type: 'range', v: 50, min: 0, max: 100, step: 25 },
      { k: 'logged', label: 'If Controller: login gave a token', type: 'check', v: true }
    ],
    tips: [{ t: 'Play four loops.', play: true }, { t: 'Login fails: the If Controller skips the cart.', set: { logged: false }, play: true }],
    frames(p) {
      const n = +p.iters, fr = [{ it: 0, rows: [], say: 'The plan: Once Only (Login), Transaction Controller Browse (Home, Product list), Loop Controller (Product detail), Throughput Controller (Search), If Controller (Add to cart), Random Controller (Health or Stats).' }];
      let done = 0;
      const all = [];
      for (let i = 1; i <= n; i++) {
        const run = [];
        if (i === 1) run.push('Login');
        run.push('Browse: Home', 'Browse: Product list');
        for (let k = 0; k < +p.inner; k++) run.push('Product detail');
        if ((100 * done + 50) / i < +p.pct) { run.push('Search'); done++; }
        if (p.logged) run.push('Add to cart');
        run.push(i % 2 ? 'Health' : 'Stats');
        all.push(run);
        const notes = [];
        if (i === 1) notes.push('Once Only runs Login in the first iteration only');
        else notes.push('Once Only skips Login now');
        notes.push(run.includes('Search') ? `Throughput Controller lets Search run (${done} of ${i} so far, aiming for ${p.pct}%)` : `Throughput Controller skips Search to keep it at ${p.pct}%`);
        notes.push(p.logged ? 'If Controller condition is true, Add to cart runs' : 'If Controller condition is false, Add to cart is skipped');
        notes.push(`Random Controller picked ${i % 2 ? 'Health' : 'Stats'}`);
        fr.push({ it: i, rows: all.map(r => r.slice()), say: `Iteration ${i}: ${run.length} samplers. ${notes.join('. ')}.` });
      }
      const total = all.reduce((m, r) => m + r.length, 0);
      fr[fr.length - 1].end = true;
      fr[fr.length - 1].say += ` In total ${total} samples from one thread.`;
      return fr;
    },
    paint(z, f) {
      const c = z.col, cols = { Login: 'purple', Browse: 'blue', Product: 'green', Search: 'orange', Add: 'red', Health: 'yellow', Stats: 'yellow' };
      const cw = Math.min(150, (z.W - 40) / Math.max(1, f.rows.length || 1));
      f.rows.forEach((r, i) => {
        const x = 16 + i * cw;
        D.text(z.g, `Loop ${i + 1}`, x + 4, 22, { s: 12, b: true, c: c.ink });
        r.forEach((s, j) => {
          const col = cols[s.split(/[ :]/)[0]] || 'blue';
          MLZ.rr(z.g, x + 2, 32 + j * 30, cw - 8, 24, 6, { fill: CYP.tint(z, col, 0.3), stroke: c.line });
          D.text(z.g, cw > 110 ? s : s.replace('Browse: ', '').slice(0, 10), x + 8, 49 + j * 30, { s: 11, c: c.ink });
        });
      });
      if (!f.rows.length) MLZ.wrap(z.g, 'Press Step to run the first iteration.', 16, 40, z.W - 40, { s: 13, c: c.ink2 });
      if (f.end) banner(z, z.H - 36, 'Controllers shape every iteration', true);
    }
  });
})();

/* =====================================================================================================
   Build 2.2  Timers: think time between requests, and what it does to the request rate
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner } = CYP;
  const T = { constant: 'Constant Timer', uniform: 'Uniform Random Timer', gauss: 'Gaussian Random Timer', poisson: 'Poisson Random Timer' };
  function rng(seed) { let s = seed >>> 0; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; }
  function delay(p, r) {
    const base = +p.base, rand = +p.rand;
    if (p.kind === 'constant') return base;
    if (p.kind === 'uniform') return base + r() * rand;
    if (p.kind === 'gauss') { const g = Math.sqrt(-2 * Math.log(r() || 1e-9)) * Math.cos(2 * Math.PI * r()); return Math.max(0, base + g * rand); }
    let L = Math.exp(-rand / 100), k = 0, q = 1; do { k++; q *= r(); } while (q > L && k < 1000); return base + (k - 1) * 100;
  }
  trace('jmtimer', {
    title: 'Think time: one user on a timeline',
    sub: 'A timer pauses the thread before each sampler in its scope. Choose the timer and its numbers and watch six requests of one user. The rate of the whole test follows from it.',
    W: 660, H: 340,
    params: [
      { k: 'kind', label: 'Timer', type: 'select', v: 'uniform', opts: Object.entries(T) },
      { k: 'base', label: 'Constant delay or offset (ms)', type: 'range', v: 1000, min: 0, max: 3000, step: 250 },
      { k: 'rand', label: 'Random range, deviation or lambda (ms)', type: 'range', v: 1000, min: 0, max: 2000, step: 250 },
      { k: 'resp', label: 'Server response time (ms)', type: 'range', v: 300, min: 50, max: 2000, step: 50 },
      { k: 'users', label: 'Threads (users)', type: 'range', v: 50, min: 10, max: 500, step: 10 }
    ],
    tips: [{ t: 'Play it with a Uniform Random Timer.', play: true }, { t: 'No think time: the same 50 users hit much harder.', set: { base: 0, rand: 0 }, play: true }],
    frames(p) {
      const r = rng(7), fr = [], ev = [];
      let t = 0;
      for (let i = 0; i < 6; i++) {
        const d = Math.round(delay(p, r));
        ev.push({ t0: t, d, r: +p.resp });
        t += d + +p.resp;
        fr.push({ n: i + 1, ev: ev.slice(), say: `Request ${i + 1}: the ${T[p.kind]} waits <b>${d} ms</b>, then the sampler takes ${p.resp} ms.` });
      }
      const cycle = t / 6, rate = +p.users * 1000 / cycle;
      fr.push({ n: 6, ev: ev.slice(), end: true, rate, say: `On average one cycle takes ${Math.round(cycle)} ms (think time plus response). So ${p.users} users send about <b>${rate.toFixed(1)} requests per second</b>. Formula: rate = users &times; 1000 / (think + response).` });
      fr.total = t;
      return fr;
    },
    paint(z, f, fr) {
      const c = z.col, W = z.W - 40, sc = W / Math.max(1, fr.total || 1);
      D.text(z.g, 'time', 16, 22, { s: 11, c: c.ink2 });
      f.ev.forEach((e, i) => {
        const y = 36 + i * 34, x0 = 20 + e.t0 * sc, xd = x0 + e.d * sc;
        MLZ.rr(z.g, x0, y, Math.max(2, e.d * sc), 22, 5, { fill: CYP.tint(z, 'yellow', 0.45), stroke: c.line });
        MLZ.rr(z.g, xd, y, Math.max(2, e.r * sc), 22, 5, { fill: CYP.tint(z, 'blue', 0.45), stroke: c.line });
        D.text(z.g, `${e.d} ms`, Math.min(x0 + 4, z.W - 120), y + 15, { s: 11, c: c.ink });
      });
      D.text(z.g, 'yellow = timer pause, blue = request', 20, 254, { s: 12, c: c.ink2 });
      if (f.end) banner(z, z.H - 36, `${f.rate.toFixed(1)} requests per second from ${z.p.users} users`, true);
    }
  });
})();

/* =====================================================================================================
   Build 2.3  Assertions: each one checks the response, any failure fails the sample
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, face } = CYP;
  trace('jmassert', {
    title: 'Assertions judge every response',
    sub: 'Make up a response from the server, then step through the assertions under the sampler. One failed assertion is enough to mark the sample as failed.',
    W: 660, H: 340,
    params: [
      { k: 'code', label: 'Response code', type: 'select', v: '200', opts: [['200', '200 OK'], ['302', '302 Found'], ['404', '404 Not Found'], ['500', '500 Server Error']] },
      { k: 'body', label: 'Response body', type: 'text', v: '{"name": "Blue Pen", "price": 20}' },
      { k: 'ms', label: 'Response time (ms)', type: 'range', v: 180, min: 20, max: 1500, step: 20 },
      { k: 'text', label: 'Response Assertion: text must contain', type: 'text', v: 'Blue Pen' },
      { k: 'limit', label: 'Duration Assertion: faster than (ms)', type: 'range', v: 500, min: 100, max: 2000, step: 100 },
      { k: 'price', label: 'JSON Assertion: $.price equals', type: 'text', v: '20' }
    ],
    tips: [{ t: 'Play it: everything passes.', play: true }, { t: 'A slow answer fails only the Duration Assertion.', set: { ms: 900 }, play: true }, { t: 'An error page with code 200: the status passes, the content checks fail.', set: { body: '<h1>Service unavailable</h1>' }, play: true }],
    frames(p) {
      const code = +p.code, body = String(p.body), list = [];
      const codeOk = code >= 200 && code < 400;
      list.push({ n: 'HTTP status', ok: codeOk, why: codeOk ? `${code} is a success code` : `${code} is an error code, the sample already fails` });
      const t = String(p.text).trim();
      list.push({ n: 'Response Assertion', ok: !t || body.includes(t), why: !t ? 'no pattern set' : body.includes(t) ? `the body contains "${t}"` : `"${t}" is not in the body` });
      list.push({ n: 'Duration Assertion', ok: +p.ms <= +p.limit, why: `${p.ms} ms ${+p.ms <= +p.limit ? 'is within' : 'is over'} the limit of ${p.limit} ms` });
      let price = null; try { price = JSON.parse(body).price; } catch (e) { price = undefined; }
      const want = String(p.price).trim();
      list.push({ n: 'JSON Assertion', ok: price !== undefined && String(price) === want, why: price === undefined ? 'the body is not JSON, so $.price cannot be read' : `$.price is ${price}, expected ${want}` });
      const fr = [{ k: -1, list, say: `The server answered ${code} after ${p.ms} ms. JMeter now runs every assertion in scope, after the post-processors.` }];
      list.forEach((a, i) => fr.push({ k: i, list, say: `<b>${a.n}</b>: ${a.ok ? 'pass' : 'FAIL'}, because ${a.why}.` }));
      const bad = list.filter(a => !a.ok);
      fr.push({ k: list.length, list, end: true, ok: !bad.length, say: bad.length ? `The sample is marked failed. JMeter keeps the failure message of each failed assertion, so the report tells you why: ${bad.map(a => a.n).join(', ')}.` : 'All checks passed, so the sample counts as a success.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      f.list.forEach((a, i) => {
        const y = 18 + i * 56, shown = i <= f.k;
        MLZ.rr(z.g, 16, y, z.W - 32, 46, 10, { fill: !shown ? c.surf : CYP.tint(z, a.ok ? 'green' : 'red', 0.3), stroke: i === f.k ? c.cv : c.line, w: i === f.k ? 2.2 : 1.2 });
        D.text(z.g, a.n, 30, y + 20, { s: 13, b: true, c: c.ink });
        if (shown) { D.text(z.g, a.ok ? 'PASS' : 'FAIL', z.W - 80, y + 28, { s: 14, b: true, c: c.ink }); D.text(z.g, a.why.slice(0, 70), 30, y + 38, { s: 11.5, c: c.ink2 }); }
      });
      if (f.end) { banner(z, z.H - 40, f.ok ? 'Sample passed' : 'Sample failed', f.ok); face(z, z.W - 34, z.H - 64, 13, f.ok ? 'happy' : 'sad'); }
    }
  });
})();

/* =====================================================================================================
   Build 2.4  How the Aggregate Report turns samples into one row
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { pct, rank, r0 } = JMZ;
  const { banner } = CYP;
  trace('jmagg', {
    title: 'From samples to one Aggregate Report row',
    sub: 'Type the response times of one label in ms, put an x after a time to mark a failed sample, and give the seconds from the first start to the last end. Each step fills one column.',
    W: 660, H: 330,
    params: [
      { k: 'times', label: 'Response times in ms (x marks a failure)', type: 'text', v: '120 95 140 110 900x 130 105 160 98 115' },
      { k: 'secs', label: 'Seconds from first start to last end', type: 'range', v: 5, min: 1, max: 60, step: 1 }
    ],
    tips: [{ t: 'Play it: one slow failure moves the average but not the median.', play: true }, { t: 'Remove the slow one.', set: { times: '120 95 140 110 130 105 160 98 115' }, play: true }],
    frames(p) {
      const raw = String(p.times).split(/[\s,]+/).filter(Boolean);
      const xs = raw.map(s => ({ v: parseFloat(s), bad: /x$/i.test(s) })).filter(o => isFinite(o.v));
      const n = xs.length || 1, vals = xs.map(o => o.v), sorted = vals.slice().sort((a, b) => a - b);
      const avg = vals.reduce((a, b) => a + b, 0) / n, err = xs.filter(o => o.bad).length;
      const cols = [
        ['# Samples', `${xs.length}`, `There are ${xs.length} samples.`],
        ['Average', `${r0(avg)}`, `Average = sum / count = ${r0(vals.reduce((a, b) => a + b, 0))} / ${n} = <b>${r0(avg)} ms</b>.`],
        ['Median', `${pct(sorted, 50)}`, `Sort the times. The median is the value at rank round(0.5 &times; ${n}) = ${rank(50, n)}: <b>${pct(sorted, 50)} ms</b>. Half the users were faster.`],
        ['90% Line', `${pct(sorted, 90)}`, `90% Line: rank round(0.9 &times; ${n}) = ${rank(90, n)}, so <b>${pct(sorted, 90)} ms</b>. 90 percent of samples took this long or less.`],
        ['Min / Max', `${sorted[0]} / ${sorted[sorted.length - 1]}`, `Fastest ${sorted[0]} ms, slowest ${sorted[sorted.length - 1]} ms.`],
        ['Error %', `${(100 * err / n).toFixed(2)}%`, `${err} failed of ${n}, so Error % = <b>${(100 * err / n).toFixed(2)}%</b>.`],
        ['Throughput', `${(n / +p.secs).toFixed(1)}/sec`, `Throughput = samples / time from first start to last end = ${n} / ${p.secs} s = <b>${(n / +p.secs).toFixed(1)} per second</b>.`]
      ];
      const fr = [{ k: -1, cols, sorted, say: 'Every listener row is worked out from the same sample records: time, label, success, bytes and so on.' }];
      cols.forEach((c, i) => fr.push({ k: i, cols, sorted, say: c[2] }));
      fr[fr.length - 1].end = true;
      return fr;
    },
    paint(z, f) {
      const c = z.col, s = f.sorted, mx = Math.max(1, ...s);
      const bw = Math.min(40, (z.W - 40) / Math.max(1, s.length));
      s.forEach((v, i) => {
        const h = 110 * v / mx;
        MLZ.rr(z.g, 20 + i * bw, 130 - h, bw - 4, h, 3, { fill: CYP.tint(z, 'blue', 0.45), stroke: c.line });
      });
      D.text(z.g, 'sorted response times', 20, 148, { s: 11, c: c.ink2 });
      f.cols.forEach((col, i) => {
        const x = 20 + (i % 4) * 158, y = 166 + Math.floor(i / 4) * 56, on = i <= f.k;
        MLZ.rr(z.g, x, y, 148, 46, 8, { fill: on ? CYP.tint(z, 'green', i === f.k ? 0.4 : 0.18) : c.surf, stroke: c.line });
        D.text(z.g, col[0], x + 10, y + 18, { s: 11.5, b: true, c: c.ink2 });
        D.text(z.g, on ? col[1] : '?', x + 10, y + 37, { s: 14, b: true, c: c.ink });
      });
      if (f.end) banner(z, z.H - 34, 'One row of the Aggregate Report', true);
    }
  });
})();

/* =====================================================================================================
   Data 1.1  CSV Data Set Config: which thread gets which line
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner } = CYP;
  trace('jmcsv', {
    title: 'CSV Data Set Config: one line per thread per iteration',
    sub: 'Type a small CSV file, choose threads, loops and the options. Each step is one thread starting one iteration and reading the next line.',
    W: 660, H: 360,
    params: [
      { k: 'rows', label: 'users.csv (one user per line)', type: 'area', v: 'asha,pen\nravi,bag\nmeera,box' },
      { k: 'threads', label: 'Threads', type: 'range', v: 2, min: 1, max: 4, step: 1 },
      { k: 'loops', label: 'Loops', type: 'range', v: 3, min: 1, max: 4, step: 1 },
      { k: 'share', label: 'Sharing mode', type: 'select', v: 'all', opts: [['all', 'All threads'], ['thread', 'Current thread']] },
      { k: 'recycle', label: 'Recycle on EOF', type: 'check', v: true },
      { k: 'stop', label: 'Stop thread on EOF', type: 'check', v: false }
    ],
    tips: [{ t: 'Play it: all threads share one pointer.', play: true }, { t: 'No recycle, stop on EOF: threads stop when data runs out.', set: { recycle: false, stop: true }, play: true }, { t: 'Current thread: each thread reads the file from the top.', set: { share: 'thread' }, play: true }],
    frames(p) {
      const lines = String(p.rows).split('\n').map(s => s.trim()).filter(Boolean);
      const T = +p.threads, L = +p.loops, fr = [], got = [];
      const ptr = {}, stopped = {};
      fr.push({ got: [], say: `The file has ${lines.length} lines. JMeter opens it once ${p.share === 'all' ? 'for all threads, with one shared pointer' : 'for each thread, each with its own pointer'}. Lines are read at the start of each iteration.` });
      for (let it = 0; it < L; it++) {
        for (let t = 0; t < T; t++) {
          if (stopped[t]) continue;
          const key = p.share === 'all' ? 'all' : t;
          let i = ptr[key] || 0, line;
          if (i >= lines.length) {
            if (p.recycle) { i = 0; }
            else if (p.stop) { stopped[t] = true; got.push({ t, it, line: 'thread stops' , end: true }); fr.push({ got: got.slice(), say: `Thread ${t + 1}, iteration ${it + 1}: end of file, Recycle is off and Stop thread is on, so <b>thread ${t + 1} stops</b>.` }); continue; }
            else { got.push({ t, it, line: '<EOF>' }); fr.push({ got: got.slice(), say: `Thread ${t + 1}, iteration ${it + 1}: end of file and no recycle, so every variable is set to <b>&lt;EOF&gt;</b>. Requests now send that text.` }); continue; }
          }
          line = lines[i]; ptr[key] = i + 1;
          got.push({ t, it, line });
          fr.push({ got: got.slice(), say: `Thread ${t + 1}, iteration ${it + 1} reads line ${i + 1}: <b>${line}</b>, so \${username} = ${line.split(',')[0]}.` });
        }
      }
      fr[fr.length - 1].end = true;
      return fr;
    },
    paint(z, f) {
      const c = z.col, T = +z.p.threads;
      for (let t = 0; t < T; t++) {
        const x = 16 + t * ((z.W - 32) / T), w = (z.W - 32) / T - 10;
        MLZ.rr(z.g, x, 14, w, 30, 8, { fill: CYP.tint(z, 'blue', 0.25), stroke: c.line });
        D.text(z.g, `Thread ${t + 1}`, x + 10, 34, { s: 13, b: true, c: c.ink });
        f.got.filter(g => g.t === t).forEach((g, j) => {
          const y = 54 + j * 34, bad = g.line === '<EOF>' || g.end;
          MLZ.rr(z.g, x, y, w, 28, 6, { fill: CYP.tint(z, bad ? 'red' : 'green', 0.25), stroke: c.line });
          D.text(z.g, `loop ${g.it + 1}: ${g.line}`, x + 8, y + 19, { s: 12, c: c.ink, mono: true });
        });
      }
      if (f.end) banner(z, z.H - 36, 'Every iteration reads the next line', true);
    }
  });
})();

/* =====================================================================================================
   Data 1.2  Extractors: find a value in a response and save it in a variable
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner } = CYP;
  const BODY = {
    html: '<form method="post" action="/login"><input type="hidden" name="csrf" value="9f3a61c0e2b4d785"><input name="username"></form>',
    json: '[{"id": 1, "name": "Blue Pen", "price": 20}, {"id": 2, "name": "Notebook", "price": 55}, {"id": 6, "name": "Crayons", "price": 99}]'
  };
  function find(p) {
    const body = BODY[p.resp], e = String(p.expr);
    if (p.kind === 'regex') { try { const re = new RegExp(e, 'g'); return [...body.matchAll(re)].map(m => m[1] !== undefined ? m[1] : m[0]); } catch (x) { return null; } }
    if (p.kind === 'boundary') { const [l, r] = e.split('|'); const out = []; let i = 0; if (!l || r === undefined) return null; while ((i = body.indexOf(l, i)) >= 0) { const j = body.indexOf(r, i + l.length); if (j < 0) break; out.push(body.slice(i + l.length, j)); i = j + r.length; } return out; }
    let data; try { data = JSON.parse(body); } catch (x) { return []; }
    let m = e.match(/^\$\[\*\]\.(\w+)$/); if (m) return Array.isArray(data) ? data.map(o => o[m[1]]).filter(v => v !== undefined).map(String) : [];
    m = e.match(/^\$\[(\d+)\]\.(\w+)$/); if (m) { const o = Array.isArray(data) ? data[+m[1]] : undefined; return o && o[m[2]] !== undefined ? [String(o[m[2]])] : []; }
    return null;
  }
  trace('jmextract', {
    title: 'Extractors: catch a value and keep it for later',
    sub: 'Pick a response, an extractor and an expression. For the Boundary Extractor write left|right. Match No. 1 is the first, 0 a random one, -1 all of them.',
    W: 660, H: 360,
    params: [
      { k: 'resp', label: 'Response', type: 'select', v: 'html', opts: [['html', 'GET /login (HTML)'], ['json', 'GET /api/products (JSON)']] },
      { k: 'kind', label: 'Extractor', type: 'select', v: 'regex', opts: [['regex', 'Regular Expression Extractor'], ['boundary', 'Boundary Extractor'], ['json', 'JSON Extractor']] },
      { k: 'expr', label: 'Expression', type: 'text', v: 'name="csrf" value="([0-9a-f]+)"' },
      { k: 'match', label: 'Match No.', type: 'select', v: '1', opts: [['1', '1 (first)'], ['2', '2 (second)'], ['0', '0 (random)'], ['-1', '-1 (all)']] },
      { k: 'var', label: 'Name of created variable', type: 'text', v: 'csrf' }
    ],
    tips: [
      { t: 'Regex on the login page: play it.', play: true },
      { t: 'Boundary Extractor: no regex needed.', set: { kind: 'boundary', expr: 'value="|"' }, play: true },
      { t: 'JSON: every id with Match No. -1.', set: { resp: 'json', kind: 'json', expr: '$[*].id', match: '-1', var: 'id' }, play: true }
    ],
    frames(p) {
      const hits = find(p), v = String(p.var).trim() || 'v', m = +p.match;
      const fr = [{ s: 0, hits: [], say: `The sampler gets its response. The extractor is a post-processor, so it runs right after the sampler, before assertions.` }];
      if (hits === null) { fr.push({ s: 1, hits: [], end: true, ok: false, say: 'This expression is not valid for this extractor. Check the syntax.' }); return fr; }
      fr.push({ s: 1, hits, say: hits.length ? `The expression finds <b>${hits.length}</b> match${hits.length > 1 ? 'es' : ''}: ${hits.slice(0, 4).join(', ')}.` : 'The expression finds nothing.' });
      let res;
      if (!hits.length) res = [[v, 'NOT_FOUND']];
      else if (m === -1) res = hits.map((h, i) => [`${v}_${i + 1}`, h]).concat([[`${v}_matchNr`, String(hits.length)]]);
      else if (m === 0) res = [[v, hits[Math.floor(hits.length / 2)]]];
      else res = [[v, hits[m - 1] !== undefined ? hits[m - 1] : 'NOT_FOUND']];
      fr.push({ s: 2, hits, res, end: true, ok: hits.length > 0, say: !hits.length ? `No match, so ${v} gets the default value <b>NOT_FOUND</b>. Always set a default you can spot and check it.` : m === -1 ? `Match No. -1 saves all of them: ${v}_1, ${v}_2 and so on, plus ${v}_matchNr = ${hits.length}. A ForEach Controller can loop over them.` : `The variable <b>${v}</b> now holds ${res[0][1]}. Later samplers in this thread can send it as \${${v}}.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, body = BODY[z.p.resp];
      MLZ.rr(z.g, 16, 14, z.W - 32, 92, 10, { fill: c.surf, stroke: c.line });
      MLZ.wrap(z.g, body, 28, 34, z.W - 56, { s: 11.5, c: c.ink, mono: true });
      if (f.s >= 1) { D.text(z.g, 'Matches', 16, 130, { s: 13, b: true, c: c.ink }); f.hits.slice(0, 6).forEach((h, i) => { MLZ.rr(z.g, 16 + i * 104, 140, 96, 28, 6, { fill: CYP.tint(z, 'orange', 0.3), stroke: c.line }); D.text(z.g, String(h).slice(0, 12), 24 + i * 104, 159, { s: 11.5, c: c.ink, mono: true }); }); }
      if (f.res) { D.text(z.g, 'Variables', 16, 196, { s: 13, b: true, c: c.ink }); f.res.slice(0, 5).forEach(([k, v], i) => { MLZ.rr(z.g, 16, 206 + i * 22, 330, 20, 5, { fill: CYP.tint(z, 'green', 0.25), stroke: c.line }); D.text(z.g, `${k} = ${v}`, 24, 221 + i * 22, { s: 12, c: c.ink, mono: true }); }); }
      if (f.end) banner(z, z.H - 36, f.ok ? 'Value saved in a variable' : 'Default value used', f.ok);
    }
  });
})();

/* =====================================================================================================
   Data 1.3  Correlation: a value from one answer must travel into the next request
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, face } = CYP;
  trace('jmcorr', {
    title: 'Correlation: carry fresh values from answer to request',
    sub: 'Choose whether the plan sends the recorded (old) values or the values caught from this run. Step through the checkout of one user.',
    W: 660, H: 360,
    params: [
      { k: 'csrf', label: 'Login form csrf', type: 'select', v: 'corr', opts: [['corr', 'Extracted: ${csrf}'], ['old', 'Recorded: a82f579c2f93b905']] },
      { k: 'token', label: 'Bearer token', type: 'select', v: 'corr', opts: [['corr', 'Extracted: ${token}'], ['old', 'Recorded: 3c7e...old']] },
      { k: 'cart', label: 'cartId for the order', type: 'select', v: 'corr', opts: [['corr', 'Extracted: ${cartId}'], ['old', 'Recorded: C1a2b3c4']] }
    ],
    tips: [{ t: 'Play it fully correlated.', play: true }, { t: 'Old csrf: the login fails with 403.', set: { csrf: 'old' }, play: true }, { t: 'Old cartId: the order fails with 400.', set: { cart: 'old' }, play: true }],
    frames(p) {
      const st = [
        { req: 'GET /login', res: '200, csrf = 5d0e9b7c (new every time)', ex: 'Regex Extractor saves csrf', ok: true },
        { req: `POST /login csrf=${p.csrf === 'corr' ? '5d0e9b7c' : 'a82f579c (old)'}`, res: p.csrf === 'corr' ? '200 Welcome, SESSION cookie' : '403 Invalid csrf token', ex: p.csrf === 'corr' ? 'Cookie Manager keeps SESSION' : '', ok: p.csrf === 'corr' },
        { req: 'POST /api/login', res: '200 token = 9a41... (new every login)', ex: 'JSON Extractor saves token', ok: true },
        { req: `POST /api/cart  Bearer ${p.token === 'corr' ? '9a41...' : '3c7e... (old)'}`, res: p.token === 'corr' ? '201 cartId = C77f0e1a' : '401 wrong bearer token', ex: p.token === 'corr' ? 'JSON Extractor saves cartId' : '', ok: p.token === 'corr' },
        { req: `POST /api/orders cartId=${p.cart === 'corr' ? 'C77f0e1a' : 'C1a2b3c4 (old)'}`, res: p.token !== 'corr' ? '401 wrong bearer token' : p.cart === 'corr' ? '201 orderId ORD-00042' : '400 unknown cartId', ex: '', ok: p.token === 'corr' && p.cart === 'corr' }
      ];
      const fr = [{ k: -1, st, say: 'Each answer can hold a value that the server made only for this user and this moment. The plan must catch it and send it back.' }];
      st.forEach((s, i) => fr.push({ k: i, st, say: `<b>${s.req}</b> gets <b>${s.res}</b>. ${s.ex ? s.ex + '.' : ''} ${s.ok ? '' : 'The server rejects an old value it made for someone else, at another time.'}` }));
      const bad = st.filter(s => !s.ok).length;
      fr.push({ k: st.length - 1, st, end: true, ok: !bad, say: bad ? `${bad} step${bad > 1 ? 's' : ''} failed. Replace every recorded dynamic value with an extracted variable.` : 'Every dynamic value was caught and sent back, so the whole checkout works for every user.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      f.st.forEach((s, i) => {
        if (i > f.k) return;
        const y = 14 + i * 58;
        MLZ.rr(z.g, 16, y, 300, 44, 8, { fill: CYP.tint(z, 'blue', 0.2), stroke: c.line });
        D.text(z.g, s.req.slice(0, 40), 26, y + 26, { s: 11.5, c: c.ink, mono: true });
        D.arrow(z.g, 318, y + 22, 340, y + 22, c.line, 1.5);
        MLZ.rr(z.g, 344, y, z.W - 390, 44, 8, { fill: CYP.tint(z, s.ok ? 'green' : 'red', 0.3), stroke: c.line });
        D.text(z.g, s.res.slice(0, 38), 354, y + 20, { s: 11.5, b: true, c: c.ink });
        if (s.ex) D.text(z.g, s.ex, 354, y + 37, { s: 10.5, c: c.ink2 });
      });
      if (f.end) { banner(z, z.H - 36, f.ok ? 'Order placed: fully correlated' : 'Recorded values break the flow', f.ok); face(z, z.W - 22, 14 + (f.st.length - 1) * 58 + 22, 12, f.ok ? 'happy' : 'sad'); }
    }
  });
})();

/* ===== Data 2.1: vars belong to one thread, props are shared by every thread ===== */
(() => {
  const { trace, D } = MLZ;
  const { banner } = CYP;
  trace('jmgroovy', {
    title: 'vars or props: who can see the value',
    sub: 'Every thread runs the Groovy line count = count + 1 once per loop. Choose where the count is kept and watch each step.',
    W: 660, H: 330,
    params: [
      { k: 'threads', label: 'Threads', type: 'range', v: 3, min: 1, max: 4, step: 1 },
      { k: 'loops', label: 'Loops per thread', type: 'range', v: 2, min: 1, max: 4, step: 1 },
      { k: 'store', label: 'Keep the count in', type: 'select', v: 'vars', opts: [['vars', 'vars (one copy per thread)'], ['props', 'props (one copy for all threads)']] }
    ],
    tips: [{ t: 'vars: each thread counts only its own loops.', set: { store: 'vars' }, play: true }, { t: 'props: one shared count for everybody.', set: { store: 'props' }, play: true }, { t: 'One thread: vars and props give the same number.', set: { threads: 1, store: 'props' }, play: true }],
    frames(p) {
      const n = p.threads, L = p.loops, own = Array(n).fill(0);
      let shared = 0;
      const line = p.store === 'vars'
        ? 'vars.put("count", ((vars.get("count") ?: "0") as int) + 1 + "")'
        : 'props.put("count", ((props.get("count") ?: "0") as int) + 1 + "")';
      const fr = [{ act: -1, own: own.slice(), shared, line, say: `${n} thread${n > 1 ? 's' : ''} will each run ${L} loop${L > 1 ? 's' : ''}. The count starts empty.` }];
      for (let l = 1; l <= L; l++) for (let t = 0; t < n; t++) {
        if (p.store === 'vars') own[t]++; else shared++;
        const v = p.store === 'vars' ? own[t] : shared;
        fr.push({ act: t, own: own.slice(), shared, line, say: `Thread ${t + 1}, loop ${l}: it reads count from ${p.store}, adds 1 and saves <b>${v}</b>. ${p.store === 'vars' ? 'No other thread can see this copy.' : 'Every thread reads and writes this same copy.'}` });
      }
      const tot = n * L;
      fr.push({ act: -1, own: own.slice(), shared, line, end: true, say: p.store === 'vars'
        ? `Each thread ends with count = ${L}, its own loops only. Use vars for things that belong to one user: a token, a cart id, a csrf.`
        : `The shared count ends at ${tot}, the total of all threads. Use props for things every user needs, like a value made once in a setUp Thread Group. Many threads writing the same property at once can clash, so write props rarely.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, n = f.own.length, bw = Math.min(130, (z.W - 40) / n - 14);
      D.text(z.g, f.line, 20, 22, { s: 11, mono: true, c: c.ink2 });
      f.own.forEach((v, t) => {
        const x = 20 + t * (bw + 14), y = 42, on = f.act === t;
        MLZ.rr(z.g, x, y, bw, 96, 10, { fill: CYP.tint(z, on ? 'orange' : 'blue', on ? 0.35 : 0.18), stroke: c.line });
        D.text(z.g, `Thread ${t + 1}`, x + 10, y + 22, { s: 13, b: true, c: c.ink });
        D.text(z.g, 'vars.count', x + 10, y + 50, { s: 11.5, mono: true, c: c.ink2 });
        D.text(z.g, f.line.startsWith('vars') ? String(v || 'empty') : 'not used', x + 10, y + 76, { s: 15, b: true, c: c.ink });
        if (on && f.line.startsWith('props')) D.arrow(z.g, x + bw / 2, y + 98, x + bw / 2, 186, c.line, 2);
      });
      const py = 190;
      MLZ.rr(z.g, 20, py, z.W - 40, 60, 10, { fill: CYP.tint(z, 'purple', f.line.startsWith('props') ? 0.3 : 0.12), stroke: c.line });
      D.text(z.g, 'props.count (one copy shared by the whole JMeter process)', 32, py + 24, { s: 12, b: true, c: c.ink });
      D.text(z.g, f.line.startsWith('props') ? String(f.shared || 'empty') : 'not used', 32, py + 48, { s: 15, b: true, c: c.ink });
      if (f.end) banner(z, z.H - 36, f.line.startsWith('vars') ? 'vars: one private copy per thread' : 'props: one copy that every thread shares', true);
    }
  });
})();

/* ===== Data 2.2: build a REST call, see the answer and check it ===== */
(() => {
  const { trace, D } = MLZ;
  const { banner } = CYP;
  trace('jmapi', {
    title: 'A REST call, piece by piece',
    sub: 'Build one call to the cart API of the practice shop. Pick the method, the login, the body and the status code your assertion expects.',
    W: 660, H: 350,
    params: [
      { k: 'method', label: 'Method', type: 'select', v: 'PUT', opts: [['GET', 'GET (read)'], ['PUT', 'PUT (replace qty)'], ['PATCH', 'PATCH (change qty)'], ['DELETE', 'DELETE (remove)'], ['POST', 'POST (not allowed here)']] },
      { k: 'auth', label: 'Authorization header', type: 'select', v: 'bearer', opts: [['bearer', 'Bearer ${token}'], ['none', 'No header'], ['basic', 'Basic admin:secret']] },
      { k: 'qty', label: 'Body qty (PUT and PATCH)', type: 'text', v: '3' },
      { k: 'expect', label: 'Assertion expects status', type: 'select', v: '200', opts: [['200', '200'], ['204', '204'], ['400', '400'], ['401', '401'], ['405', '405']] }
    ],
    tips: [{ t: 'A good PUT: 200 and qty 3.', set: { method: 'PUT', auth: 'bearer', qty: '3', expect: '200' }, play: true }, { t: 'Negative test: qty two must give 400.', set: { method: 'PATCH', qty: 'two', expect: '400' }, play: true }, { t: 'Forget the token: 401.', set: { auth: 'none', expect: '401' }, play: true }, { t: 'DELETE answers 204 with no body.', set: { method: 'DELETE', expect: '204' }, play: true }],
    frames(p) {
      const m = p.method, hasBody = m === 'PUT' || m === 'PATCH', q = String(p.qty).trim(), n = /^\d+$/.test(q) ? parseInt(q, 10) : NaN;
      const hdr = ['Content-Type: application/json'];
      if (p.auth === 'bearer') hdr.push('Authorization: Bearer 9a41c0...'); else if (p.auth === 'basic') hdr.push('Authorization: Basic YWRtaW46c2VjcmV0');
      const body = hasBody ? `{"qty": ${/^\d+$/.test(q) ? q : JSON.stringify(q)}}` : '(no body)';
      let code, ans;
      if (p.auth !== 'bearer') { code = 401; ans = '{"error": "missing or wrong bearer token"}'; }
      else if (m === 'POST') { code = 405; ans = '{"error": "method not allowed"}'; }
      else if (m === 'DELETE') { code = 204; ans = '(empty body)'; }
      else if (hasBody && !(n >= 1)) { code = 400; ans = '{"error": "qty must be a whole number from 1"}'; }
      else { code = 200; ans = `{"cartId": "C77f0e1a", "productId": 1, "qty": ${hasBody ? n : 2}}`; }
      const pass = String(code) === p.expect;
      const rows = [
        { lab: 'Request line', txt: `${m} /api/cart/C77f0e1a HTTP/1.1` },
        { lab: 'Headers', txt: hdr.join('   ') },
        { lab: 'Body', txt: body },
        { lab: 'Answer', txt: `${code}  ${ans}`, col: code < 300 ? 'green' : 'red' },
        { lab: 'Assertion', txt: `Response Code equals ${p.expect}: ${pass ? 'PASS' : 'FAIL'}`, col: pass ? 'green' : 'red' }
      ];
      const say = [
        `The method says what to do with the cart: ${m === 'GET' ? 'read it' : m === 'PUT' ? 'replace its quantity' : m === 'PATCH' ? 'change part of it' : m === 'DELETE' ? 'remove it' : 'POST, which this address does not allow'}. The path names which cart.`,
        p.auth === 'bearer' ? 'An HTTP Header Manager adds Content-Type and the bearer token caught at login.' : p.auth === 'basic' ? 'This sends Basic login details, but the cart API wants a bearer token.' : 'No Authorization header is sent. The cart API will refuse.',
        hasBody ? `The body is JSON. ${/^\d+$/.test(q) ? 'qty is a number.' : 'qty is text, not a whole number.'}` : 'GET, DELETE and this POST send no body here.',
        `The shop answers ${code}. ${code === 204 ? '204 means done, with nothing to send back.' : code === 200 ? 'The JSON shows the cart now.' : 'The JSON explains the error.'}`,
        pass ? `The assertion expected ${p.expect} and got it, so the sample is green.${code >= 400 ? ' This is a negative test: the API was right to refuse.' : ''}` : `The assertion expected ${p.expect} but got ${code}, so the sample is red.`
      ];
      return rows.map((r, i) => ({ k: i, rows, pass, say: say[i], end: i === rows.length - 1 }));
    },
    paint(z, f) {
      const c = z.col;
      f.rows.forEach((r, i) => {
        if (i > f.k) return;
        const y = 12 + i * 56;
        MLZ.rr(z.g, 16, y, 120, 44, 8, { fill: CYP.tint(z, 'purple', 0.2), stroke: c.line });
        D.text(z.g, r.lab, 26, y + 27, { s: 12.5, b: true, c: c.ink });
        MLZ.rr(z.g, 146, y, z.W - 162, 44, 8, { fill: CYP.tint(z, r.col || 'blue', r.col ? 0.3 : 0.15), stroke: c.line });
        D.text(z.g, r.txt.slice(0, 68), 156, y + 27, { s: 11.5, mono: true, c: c.ink });
      });
      if (f.end) banner(z, z.H - 36, f.pass ? 'Sample passes' : 'Sample fails', f.pass);
    }
  });
})();

/* ===== Data 2.3: JDBC connection pool, threads waiting for a connection ===== */
(() => {
  const { trace, D } = MLZ;
  const { banner } = CYP;
  trace('jmpool', {
    title: 'Connection pool: who waits for the database',
    sub: 'Every thread sends one query at the same moment. Max Number of Connections decides how many can talk to the database at once.',
    W: 660, H: 340,
    params: [
      { k: 'threads', label: 'Threads', type: 'range', v: 6, min: 1, max: 8, step: 1 },
      { k: 'pool', label: 'Max Number of Connections (0 = one per thread)', type: 'range', v: 2, min: 0, max: 8, step: 1 },
      { k: 'ms', label: 'Query time in ms', type: 'range', v: 40, min: 10, max: 100, step: 10 }
    ],
    tips: [{ t: 'Pool 0: every thread has its own connection, nobody waits.', set: { pool: 0 }, play: true }, { t: 'Pool 2 for 6 threads: three waves.', set: { threads: 6, pool: 2 }, play: true }, { t: 'Pool equal to threads: same as 0.', set: { threads: 4, pool: 4 }, play: true }],
    frames(p) {
      const n = p.threads, size = p.pool === 0 ? n : Math.min(p.pool, n), waves = Math.ceil(n / size), q = p.ms;
      const th = Array.from({ length: n }, (_, i) => ({ wave: Math.floor(i / size), wait: Math.floor(i / size) * q }));
      const fr = [{ w: -1, th, size, waves, q, say: `${n} threads ask at once. ${p.pool === 0 ? 'Pool 0 means each thread gets its own single connection.' : `The pool holds ${size} shared connection${size > 1 ? 's' : ''}.`}` }];
      for (let w = 0; w < waves; w++) {
        const who = th.map((t, i) => t.wave === w ? i + 1 : 0).filter(Boolean);
        fr.push({ w, th, size, waves, q, say: `From ${w * q} to ${(w + 1) * q} ms threads ${who.join(', ')} run their query. ${w + 1 < waves ? `${n - (w + 1) * size} thread${n - (w + 1) * size > 1 ? 's' : ''} still wait for a free connection.` : 'Nobody is waiting now.'}` });
      }
      const avg = th.reduce((a, t) => a + t.wait + q, 0) / n;
      fr.push({ w: waves, th, size, waves, q, end: true, avg, say: `Average time seen by a thread: ${avg.toFixed(0)} ms, of which ${(avg - q).toFixed(0)} ms is only waiting for a connection. ${waves > 1 ? 'JMeter counts that wait as latency, so it looks like a slow database when it is a small pool.' : 'With no waiting, the time is the query alone.'}` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, n = f.th.length, total = f.waves * f.q, x0 = 110, w = z.W - x0 - 24, rh = Math.min(30, 230 / n);
      f.th.forEach((t, i) => {
        const y = 14 + i * (rh + 4);
        D.text(z.g, `Thread ${i + 1}`, 16, y + rh / 2 + 4, { s: 12, b: true, c: c.ink });
        if (f.w < 0) return;
        const now = f.end ? total : (f.w + 1) * f.q, wl = Math.min(t.wait, now);
        if (wl) MLZ.rr(z.g, x0, y, w * wl / total, rh, 4, { fill: CYP.tint(z, 'orange', 0.35) });
        if (t.wave <= f.w || f.end) MLZ.rr(z.g, x0 + w * t.wait / total, y, w * f.q / total, rh, 4, { fill: CYP.tint(z, 'blue', 0.45) });
      });
      const ly = 14 + n * (rh + 4) + 14;
      MLZ.rr(z.g, x0, ly, 14, 12, 3, { fill: CYP.tint(z, 'orange', 0.35) }); D.text(z.g, 'waiting for a connection', x0 + 20, ly + 11, { s: 11.5, c: c.ink2 });
      MLZ.rr(z.g, x0 + 200, ly, 14, 12, 3, { fill: CYP.tint(z, 'blue', 0.45) }); D.text(z.g, 'query running', x0 + 220, ly + 11, { s: 11.5, c: c.ink2 });
      D.text(z.g, `${total} ms`, z.W - 70, ly + 11, { s: 11.5, b: true, c: c.ink2 });
      if (f.end) banner(z, z.H - 36, f.waves > 1 ? `Average ${f.avg.toFixed(0)} ms: the pool is too small` : `Average ${f.avg.toFixed(0)} ms: no waiting`, f.waves === 1);
    }
  });
})();

/* ===== Run 1.1: build the CLI command flag by flag ===== */
(() => {
  const { trace, D } = MLZ;
  const { banner } = CYP;
  trace('jmcli', {
    title: 'Build a command line run, flag by flag',
    sub: 'Choose what the run should do. Each step adds one flag to the command and shows the file it makes.',
    W: 660, H: 340,
    params: [
      { k: 'users', label: 'Users (-Jusers)', type: 'range', v: 50, min: 1, max: 500, step: 1 },
      { k: 'report', label: 'Make the HTML report (-e -o)', type: 'check', v: true },
      { k: 'force', label: 'Delete old results first (-f)', type: 'check', v: true },
      { k: 'old', label: 'The report folder already has files', type: 'check', v: true }
    ],
    tips: [{ t: 'The usual CI command.', set: { report: true, force: true, old: true }, play: true }, { t: 'Old report folder and no -f: the run stops.', set: { report: true, force: false, old: true }, play: true }, { t: 'No report, only results.', set: { report: false }, play: true }],
    frames(p) {
      const parts = [
        { f: 'jmeter', file: '', say: 'Start with jmeter (jmeter.bat on Windows). Its folder bin must be on the PATH, or type the full path.' },
        { f: '-n', file: '', say: '-n means non GUI. No windows open, so all memory and CPU go to the test. Use it for every real load test.' },
        { f: '-t shop.jmx', file: '', say: '-t names the test plan you saved from the GUI.' },
        { f: '-l results.jtl', file: 'results.jtl', say: '-l writes one line per sample to results.jtl. Without -f, an existing file is added to, not replaced.' },
        { f: `-Jusers=${p.users}`, file: '', say: `-J sets a property. The plan reads it with \${__P(users,1)}, so the same plan runs ${p.users} users here and 1 user in the GUI.` }
      ];
      if (p.force) parts.push({ f: '-f', file: '', say: '-f deletes results.jtl and the report folder before the start, so each run begins clean.' });
      if (p.report) parts.push({ f: '-e -o report', file: 'report/index.html', say: '-e makes the HTML dashboard at the end and -o names its folder. The folder must be missing or empty.' });
      parts.push({ f: '', file: 'jmeter.log', say: 'jmeter.log is always written in the current folder (change it with -j). Read it when something goes wrong.' });
      const fail = p.report && p.old && !p.force;
      const fr = [];
      parts.forEach((x, i) => fr.push({ k: i, parts, fail: false, say: x.say }));
      fr.push({ k: parts.length - 1, parts, end: true, fail, say: fail ? "JMeter stops before the test: An error occurred: Cannot write to 'report' as folder is not empty. The exit code is 1. Add -f or use a new folder name." : 'The command is ready. While it runs, JMeter prints a summary line every 30 seconds, and exits with code 0 at the end.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      const cmd = f.parts.slice(0, f.k + 1).map(x => x.f).filter(Boolean).join(' ');
      MLZ.rr(z.g, 16, 14, z.W - 32, 56, 10, { fill: CYP.tint(z, 'purple', 0.18), stroke: c.line });
      D.text(z.g, '$ ' + cmd.slice(0, 78), 28, 48, { s: 12.5, mono: true, b: true, c: c.ink });
      D.text(z.g, 'Files after the run', 16, 98, { s: 12.5, b: true, c: c.ink2 });
      const files = f.parts.slice(0, f.k + 1).map(x => x.file).filter(Boolean);
      files.forEach((n, i) => {
        const bad = f.end && f.fail && n !== 'jmeter.log';
        MLZ.rr(z.g, 16 + i * 210, 110, 196, 46, 8, { fill: CYP.tint(z, bad ? 'red' : 'green', 0.28), stroke: c.line });
        D.text(z.g, n, 28 + i * 210, 138, { s: 12.5, mono: true, c: c.ink });
      });
      const last = f.parts[f.k];
      if (last && last.f) {
        MLZ.rr(z.g, 16, 176, z.W - 32, 40, 8, { fill: CYP.tint(z, 'yellow', 0.25), stroke: c.line });
        D.text(z.g, 'New flag: ' + last.f, 28, 201, { s: 12.5, b: true, c: c.ink });
      }
      if (f.end) banner(z, z.H - 36, f.fail ? 'Stopped: report folder is not empty' : 'Ready to run', !f.fail);
    }
  });
})();

/* ===== Run 1.2: APDEX, sample by sample ===== */
(() => {
  const { trace, D } = MLZ;
  const { banner } = CYP;
  trace('jmapdex', {
    title: 'APDEX: one score for how happy users are',
    sub: 'Type response times in ms, separated by commas. Type ERR for a failed sample. Up to 12 samples. Each step sorts one into a bucket.',
    W: 660, H: 330,
    params: [
      { k: 'times', label: 'Response times (ms) or ERR', type: 'text', v: '120, 480, 650, 900, 1700, 300, ERR, 2200' },
      { k: 't', label: 'T, satisfied up to (ms)', type: 'range', v: 500, min: 100, max: 2000, step: 50 },
      { k: 'f', label: 'F, tolerated up to (ms)', type: 'range', v: 1500, min: 200, max: 6000, step: 100 }
    ],
    tips: [{ t: 'JMeter defaults: T 500, F 1500.', set: { t: 500, f: 1500 }, play: true }, { t: 'All fast: score 1.', set: { times: '100, 200, 300, 150' }, play: true }, { t: 'Errors count as frustrated.', set: { times: '100, ERR, ERR, 200' }, play: true }],
    frames(p) {
      const F = Math.max(p.f, p.t);
      const xs = String(p.times).split(',').map(s => s.trim()).filter(Boolean).slice(0, 12);
      const items = xs.map(s => {
        const n = Number(s);
        if (/^err/i.test(s) || !isFinite(n)) return { s: 'ERR', b: 2, why: 'failed, so frustrated' };
        if (n <= p.t) return { s: n + ' ms', b: 0, why: `${n} &le; T ${p.t}, satisfied` };
        if (n <= F) return { s: n + ' ms', b: 1, why: `${n} is above T but &le; F ${F}, tolerating` };
        return { s: n + ' ms', b: 2, why: `${n} is above F ${F}, frustrated` };
      });
      const fr = [{ k: -1, items, F, say: `T is ${p.t} ms and F is ${F} ms. Fast samples are satisfied, middle ones tolerating, slow ones and errors frustrated.` }];
      items.forEach((it, i) => fr.push({ k: i, items, F, say: `Sample ${i + 1}: ${it.why}.` }));
      const S = items.filter(i => i.b === 0).length, Tn = items.filter(i => i.b === 1).length, N = items.length || 1;
      const score = (S + Tn / 2) / N;
      fr.push({ k: items.length - 1, items, F, end: true, score, say: `APDEX = (satisfied + tolerating / 2) / total = (${S} + ${Tn} / 2) / ${items.length} = <b>${score.toFixed(3)}</b>. 1 is perfect. The Apdex rating bands call 0.94 and above excellent, 0.85 good, 0.70 fair, 0.50 poor, and below 0.50 unacceptable.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, names = ['Satisfied', 'Tolerating', 'Frustrated'], cols = ['green', 'yellow', 'red'], bw = (z.W - 48) / 3;
      names.forEach((n, b) => {
        const x = 16 + b * (bw + 8);
        MLZ.rr(z.g, x, 14, bw, 230, 10, { fill: CYP.tint(z, cols[b], 0.15), stroke: c.line });
        D.text(z.g, n, x + 12, 36, { s: 13, b: true, c: c.ink });
        let row = 0;
        f.items.forEach((it, i) => {
          if (i > f.k || it.b !== b) return;
          const cx = x + 12 + (row % 2) * (bw / 2 - 6), cy = 50 + Math.floor(row / 2) * 30;
          MLZ.rr(z.g, cx, cy, bw / 2 - 18, 24, 6, { fill: CYP.tint(z, cols[b], i === f.k && !f.end ? 0.6 : 0.35) });
          D.text(z.g, it.s, cx + 8, cy + 17, { s: 11.5, mono: true, c: c.ink });
          row++;
        });
      });
      if (f.end) banner(z, z.H - 36, `APDEX ${f.score.toFixed(3)}`, f.score >= 0.85);
    }
  });
})();

/* ===== Run 2.1: distributed testing, one controller and many servers ===== */
(() => {
  const { trace, D } = MLZ;
  const { banner } = CYP;
  trace('jmdist', {
    title: 'Distributed test: one controller, many load servers',
    sub: 'The controller sends the same plan to every server. Each server runs ALL the threads of the plan. Step through one run.',
    W: 660, H: 340,
    params: [
      { k: 'servers', label: 'Load servers (-R)', type: 'range', v: 3, min: 1, max: 5, step: 1 },
      { k: 'threads', label: 'Threads in the plan', type: 'range', v: 200, min: 10, max: 1000, step: 10 },
      { k: 'goal', label: 'Total users you want', type: 'range', v: 600, min: 10, max: 5000, step: 10 },
      { k: 'mode', label: 'Results sent back (mode)', type: 'select', v: 'StrippedBatch', opts: [['StrippedBatch', 'StrippedBatch (default)'], ['Standard', 'Standard (one by one)']] }
    ],
    tips: [{ t: '3 servers of 200 threads = 600 users.', set: { servers: 3, threads: 200, goal: 600 }, play: true }, { t: 'Classic mistake: 1000 threads on 5 servers.', set: { servers: 5, threads: 1000, goal: 1000 }, play: true }, { t: 'Standard mode sends every sample at once.', set: { mode: 'Standard' }, play: true }],
    frames(p) {
      const n = p.servers, total = n * p.threads, per = Math.ceil(p.goal / n);
      const s = [
        { k: 0, say: `The controller (your machine, jmeter -n -t plan.jmx -R ...) sends the plan to ${n} server${n > 1 ? 's' : ''}. Data files like CSV are NOT sent: copy them to every server.` },
        { k: 1, say: `Each server starts ${p.threads} threads. JMeter does not split the load. ${n} &times; ${p.threads} = <b>${total}</b> users in total.` },
        { k: 2, say: p.mode === 'StrippedBatch' ? 'Servers drop the response body of good samples and send results back in batches of 100 samples or every 60 seconds, which keeps the controller and the network light.' : 'Standard mode sends every sample with its data at once. Easy to follow, but the controller and the network can become the bottleneck.' },
        { k: 3, say: total === p.goal ? `You wanted ${p.goal} users and got exactly ${total}.` : `You wanted ${p.goal} users but got ${total}. Set threads to ${per} per server, for example with -Gusers=${per} and \${__P(users)} in the plan.` }
      ];
      return s.map(x => ({ ...x, n, total, ok: total === p.goal, mode: p.mode, threads: p.threads, end: x.k === 3 }));
    },
    paint(z, f) {
      const c = z.col, n = f.n;
      MLZ.rr(z.g, 16, 110, 130, 70, 10, { fill: CYP.tint(z, 'purple', 0.3), stroke: c.line });
      D.text(z.g, 'Controller', 30, 140, { s: 13, b: true, c: c.ink });
      D.text(z.g, 'jmeter -n -R', 30, 162, { s: 11, mono: true, c: c.ink2 });
      const gap = Math.min(56, 250 / n);
      for (let i = 0; i < n; i++) {
        const y = 14 + i * gap, x = 250;
        if (f.k >= 0) D.arrow(z.g, 148, 145, x - 4, y + 22, c.line, 1.5);
        MLZ.rr(z.g, x, y, 170, gap - 10, 8, { fill: CYP.tint(z, 'blue', 0.22), stroke: c.line });
        D.text(z.g, `Server ${i + 1}`, x + 10, y + (gap - 10) / 2 + 4, { s: 12, b: true, c: c.ink });
        if (f.k >= 1) D.text(z.g, `${f.threads} threads`, x + 85, y + (gap - 10) / 2 + 4, { s: 11.5, c: c.ink2 });
        if (f.k >= 2) D.text(z.g, f.mode === 'StrippedBatch' ? 'batch of 100' : 'each sample', x + 182, y + (gap - 10) / 2 + 4, { s: 11, c: c.ink2 });
      }
      MLZ.rr(z.g, 522, 110, 124, 70, 10, { fill: CYP.tint(z, 'orange', 0.25), stroke: c.line });
      D.text(z.g, 'Brainy Shop', 532, 140, { s: 13, b: true, c: c.ink });
      if (f.k >= 1) D.text(z.g, `${f.total} users`, 532, 162, { s: 12, c: c.ink2 });
      if (f.end) banner(z, z.H - 36, f.ok ? `${f.total} users, as planned` : `${f.total} users, not what you wanted`, f.ok);
    }
  });
})();

/* ===== Run 2.2: live metrics, one InfluxDB line per interval ===== */
(() => {
  const { trace, D } = MLZ;
  const { banner } = CYP;
  trace('jmlive', {
    title: 'Live monitoring: a point every few seconds',
    sub: 'The Backend Listener groups samples and writes one line per label to InfluxDB every send interval. Grafana draws a point for each line.',
    W: 660, H: 340,
    params: [
      { k: 'rate', label: 'Samples per second', type: 'range', v: 12, min: 1, max: 200, step: 1 },
      { k: 'every', label: 'backend_influxdb.send_interval (s)', type: 'range', v: 5, min: 1, max: 15, step: 1 },
      { k: 'slow', label: 'Server gets slow after second', type: 'range', v: 30, min: 10, max: 60, step: 5 },
      { k: 'err', label: 'Error percent', type: 'range', v: 5, min: 0, max: 50, step: 1 }
    ],
    tips: [{ t: 'Default 5 s interval for a 60 s test.', set: { every: 5 }, play: true }, { t: '1 s interval: more points, more writes.', set: { every: 1 }, play: true }, { t: 'High errors show up live.', set: { err: 30 }, play: true }],
    frames(p) {
      const dur = 60, pts = [];
      for (let t = p.every; t <= dur; t += p.every) {
        const avg = t <= p.slow ? 22 : 22 + (t - p.slow) * 12;
        const n = Math.round(p.rate * p.every), ko = Math.round(n * p.err / 100);
        pts.push({ t, avg, n, ko });
      }
      return pts.map((x, i) => ({ i, pts, say: `At ${x.t} s JMeter writes: <code>jmeter,application=brainyshop,transaction=all,statut=all count=${x.n},countError=${x.ko},avg=${x.avg.toFixed(1)}</code>. ${x.avg > 100 ? 'The line climbs on the live chart, so you can stop the test now instead of waiting for the report.' : 'One new point on the chart.'}`, end: i === pts.length - 1 }));
    },
    paint(z, f) {
      const c = z.col, shown = f.pts.slice(0, f.i + 1), ymax = Math.max(100, ...f.pts.map(p => p.avg)) * 1.3;
      const P = JMZ.chart(z, [60, 20, z.W - 90, 220], [0, 60], [0, ymax], [{ pts: shown.map(p => [p.t, p.avg]), col: CYP.tint(z, 'blue', 1), dot: true, label: 'avg ms (Grafana panel)' }], { xl: 'seconds of the test', yl: 'ms', legend: true });
      shown.forEach(p => { if (p.ko) D.circle(z.g, P.X(p.t), P.Y(ymax) + 10, 3.5, { fill: CYP.tint(z, 'red', 1) }); });
      D.circle(z.g, z.W - 250, 262, 4, { fill: CYP.tint(z, 'red', 1) }); D.text(z.g, 'an interval with errors (ko lines)', z.W - 240, 266, { s: 11.5, b: true, c: c.ink2 });
      if (f.end) banner(z, z.H - 36, `${f.pts.length} points, one write every ${f.pts[0].t} s`, true);
    }
  });
})();

/* ===== Run 2.3: a performance gate in a pipeline ===== */
(() => {
  const { trace, D } = MLZ;
  const { banner } = CYP;
  trace('jmci', {
    title: 'A pipeline with a performance gate',
    sub: 'Every push runs the same stages. JMeter itself exits with 0 even when samples fail, so a gate step reads the report and decides.',
    W: 660, H: 330,
    params: [
      { k: 'err', label: 'Measured error percent', type: 'range', v: 0.4, min: 0, max: 10, step: 0.1 },
      { k: 'p95', label: 'Measured 95th percentile (ms)', type: 'range', v: 620, min: 100, max: 2000, step: 10 },
      { k: 'maxErr', label: 'Goal: error percent at most', type: 'range', v: 1, min: 0, max: 5, step: 0.5 },
      { k: 'goal', label: 'Goal: 95th percentile at most (ms)', type: 'range', v: 800, min: 200, max: 2000, step: 50 }
    ],
    tips: [{ t: 'A healthy build passes.', set: { err: 0.4, p95: 620 }, play: true }, { t: 'A slow release fails the gate.', set: { p95: 950 }, play: true }, { t: 'Too many errors fail it too.', set: { err: 3, p95: 600 }, play: true }],
    frames(p) {
      const errOk = p.err <= p.maxErr, pOk = p.p95 <= p.goal, ok = errOk && pOk;
      const st = [
        { n: 'Checkout', s: 'ok', say: 'The pipeline gets the code and the test plan from git, including the jmx and its CSV files.' },
        { n: 'Start app', s: 'ok', say: 'The app starts in a test environment. Never point a pipeline load test at production.' },
        { n: 'Run JMeter', s: 'ok', say: 'jmeter -n -t plan.jmx -l results.jtl -f -e -o report. It exits with 0 even if samples failed.' },
        { n: 'Report', s: 'ok', say: 'The HTML dashboard and statistics.json are written into report.' },
        { n: 'Gate', s: ok ? 'ok' : 'bad', say: `The gate reads statistics.json: errors ${p.err}% ${errOk ? '&le;' : '&gt;'} ${p.maxErr}%, 95th ${p.p95} ms ${pOk ? '&le;' : '&gt;'} ${p.goal} ms. ${ok ? 'It exits with 0.' : 'It exits with 1, so the build turns red.'}` },
        { n: 'Upload', s: 'ok', say: 'The report folder is kept as a build artifact, pass or fail, so anyone can open it later.' }
      ];
      return st.map((x, i) => ({ k: i, st, ok, end: i === st.length - 1, say: x.say }));
    },
    paint(z, f) {
      const c = z.col, w = (z.W - 32 - 5 * 10) / 6;
      f.st.forEach((x, i) => {
        if (i > f.k) return;
        const X = 16 + i * (w + 10);
        MLZ.rr(z.g, X, 60, w, 80, 10, { fill: CYP.tint(z, x.s === 'ok' ? 'green' : 'red', 0.3), stroke: c.line });
        D.text(z.g, x.n, X + 10, 96, { s: 12.5, b: true, c: c.ink });
        D.text(z.g, x.s === 'ok' ? 'passed' : 'failed', X + 10, 120, { s: 11.5, c: c.ink2 });
        if (i < f.st.length - 1 && i < f.k) D.arrow(z.g, X + w + 1, 100, X + w + 9, 100, c.line, 1.5);
      });
      if (f.end) banner(z, z.H - 36, f.ok ? 'Build green: goals met' : 'Build red: performance goal broken', f.ok);
    }
  });
})();

/* ===== Pro 1: find the knee, where more users stop giving more throughput ===== */
(() => {
  const { trace, D } = MLZ;
  const { banner } = CYP;
  trace('jmknee', {
    title: 'Find the knee: add users until the server is full',
    sub: 'A closed test: every user sends a request, waits for the answer, thinks, and sends again. Each step adds users. Watch throughput stop growing while response time starts to climb.',
    W: 660, H: 330,
    params: [
      { k: 'users', label: 'Most users to try', type: 'range', v: 16, min: 2, max: 40, step: 1 },
      { k: 'workers', label: 'Server workers (--workers)', type: 'range', v: 2, min: 1, max: 8, step: 1 },
      { k: 'work', label: 'Work per request, ms (--work-ms)', type: 'range', v: 50, min: 10, max: 200, step: 5 },
      { k: 'think', label: 'Think time per user, ms', type: 'range', v: 0, min: 0, max: 2000, step: 50 }
    ],
    tips: [{ t: 'The real run of this chapter: 2 workers, 50 ms.', set: { users: 16, workers: 2, work: 50, think: 0 }, play: true }, { t: 'Double the workers: the knee moves right.', set: { users: 16, workers: 4, work: 50, think: 0 }, play: true }, { t: 'Real users think: 1 second of think time.', set: { users: 40, workers: 2, work: 50, think: 1000 }, play: true }],
    frames(p) {
      const extra = 40, S0 = p.work + extra, cap = p.workers * 1000 / p.work;
      const knee = cap * (S0 + p.think) / 1000;
      const list = [...new Set([1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 40].filter(n => n < p.users).concat([p.users]))];
      const pts = list.map(n => {
        const X = Math.min(n * 1000 / (S0 + p.think), cap);
        const R = n * 1000 / X - p.think;
        return { n, X, R };
      });
      const fr = [{ k: -1, pts, cap, knee, say: `The server can finish at most ${p.workers} &times; 1000 / ${p.work} = <b>${cap.toFixed(1)}</b> requests per second. One request alone takes about ${S0} ms (${p.work} ms of work plus about ${extra} ms of network and server overhead).` }];
      pts.forEach((q, i) => {
        const full = q.X >= cap - 1e-9;
        fr.push({ k: i, pts, cap, knee, say: `${q.n} user${q.n > 1 ? 's' : ''}: throughput <b>${q.X.toFixed(1)}</b> per second, response time <b>${Math.round(q.R)} ms</b>. ` + (full ? 'The server is full. New users only wait longer in the queue.' : 'Still room: more users give more throughput and the same response time.') });
      });
      fr.push({ k: pts.length - 1, pts, cap, knee, end: true, say: `The knee is near ${knee.toFixed(1)} users = capacity ${cap.toFixed(1)}/s &times; (response ${S0} ms + think ${p.think} ms). Past it, throughput is flat and response time grows in a straight line. That flat line is the first sign of a bottleneck.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, shown = f.pts.slice(0, f.k + 1), nmax = f.pts[f.pts.length - 1].n;
      const half = (z.W - 60) / 2;
      const ymaxX = Math.ceil(f.cap * 1.25 / 10) * 10 || 10;
      const ymaxR = Math.max(200, Math.ceil(Math.max(...f.pts.map(q => q.R)) * 1.15 / 100) * 100);
      const A = JMZ.chart(z, [50, 30, half - 40, 236], [0, nmax], [0, ymaxX], [{ pts: shown.map(q => [q.n, q.X]), col: CYP.tint(z, 'green', 1), dot: true }], { xl: 'users', yl: 'per second' });
      D.text(z.g, 'Throughput', 56, 20, { s: 12.5, b: true, c: c.ink });
      D.line(z.g, A.X(0), A.Y(f.cap), A.X(nmax), A.Y(f.cap), c.ink3 || c.line, 1, [5, 4]);
      D.text(z.g, `capacity ${f.cap.toFixed(1)}`, A.X(nmax) - 4, A.Y(f.cap) + 16, { s: 10.5, c: c.ink2, a: 'right' });
      const B = JMZ.chart(z, [half + 60, 30, half - 40, 236], [0, nmax], [0, ymaxR], [{ pts: shown.map(q => [q.n, q.R]), col: CYP.tint(z, 'orange', 1), dot: true }], { xl: 'users', yl: 'ms' });
      D.text(z.g, 'Response time', half + 66, 20, { s: 12.5, b: true, c: c.ink });
      if (f.knee <= nmax && f.k >= 0) {
        [A, B].forEach(P => D.line(z.g, P.X(f.knee), P.y0, P.X(f.knee), P.y0 + P.h, CYP.tint(z, 'red', 0.8), 1.2, [3, 3]));
      }
      if (f.end) banner(z, z.H - 36, f.knee <= nmax ? `Knee near ${f.knee.toFixed(1)} users` : 'No knee yet: the server still has room', f.knee > nmax);
    }
  });
})();

/* ===== Pro 2: from business numbers to threads with Little's Law ===== */
(() => {
  const { trace, D } = MLZ;
  const { banner } = CYP;
  trace('jmmix', {
    title: 'From orders per hour to JMeter threads',
    sub: 'Type the numbers your business knows. Each step turns them into something JMeter needs, with Little’s Law.',
    W: 660, H: 320,
    params: [
      { k: 'orders', label: 'Orders in the busiest hour', type: 'range', v: 1800, min: 100, max: 36000, step: 100 },
      { k: 'pages', label: 'Pages per order', type: 'range', v: 6, min: 1, max: 15, step: 1 },
      { k: 'resp', label: 'Response time per page, ms', type: 'range', v: 400, min: 50, max: 3000, step: 50 },
      { k: 'think', label: 'Think time per page, s', type: 'range', v: 5, min: 0, max: 30, step: 0.5 }
    ],
    tips: [{ t: 'A small shop: 1800 orders, 6 pages.', set: { orders: 1800, pages: 6, resp: 400, think: 5 }, play: true }, { t: 'Sale day: 10 times more orders.', set: { orders: 18000 }, play: true }, { t: 'No think time: few threads, high rate.', set: { think: 0 }, play: true }],
    frames(p) {
      const perHour = p.orders * p.pages, x = perHour / 3600, rz = p.resp / 1000 + p.think, n = x * rz, pace = p.pages * rz;
      const v = [`${perHour.toLocaleString('en')} pages per hour`, `${x.toFixed(2)} requests per second`, `${rz.toFixed(2)} s per page`, `${Math.ceil(n - 1e-9)} threads`, `${pace.toFixed(1)} s per journey`];
      const say = [
        `${p.orders.toLocaleString('en')} orders &times; ${p.pages} pages = <b>${v[0]}</b>.`,
        `Divide by 3600 seconds: <b>${v[1]}</b>. This is the throughput X the test must reach.`,
        `Each page keeps a user busy for the response (${p.resp} ms) plus the think time (${p.think} s): <b>${v[2]}</b>.`,
        `Little’s Law: users = X &times; (R + Z) = ${x.toFixed(2)} &times; ${rz.toFixed(2)} = ${n.toFixed(1)}, so set <b>${v[3]}</b>.`,
        `Pacing: one journey of ${p.pages} pages takes ${p.pages} &times; ${rz.toFixed(2)} = <b>${v[4]}</b> per user.`];
      const fr = [{ k: -1, v, say: 'Five boxes, filled one by one. Start with what the business knows: orders in the busiest hour and pages per order.' }];
      say.forEach((s, i) => fr.push({ k: i, v, say: s }));
      fr.push({ k: 4, v, end: true, n: Math.ceil(n - 1e-9), say: `Put ${Math.ceil(n - 1e-9)} threads in the Thread Group, a timer of about ${p.think} s per page, and check after the run that throughput reached ${x.toFixed(2)} per second.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, names = ['Pages per hour', 'Throughput X', 'R + Z per page', 'Threads', 'Pacing'], cols = ['blue', 'green', 'yellow', 'purple', 'orange'];
      const bw = (z.W - 32 - 4 * 12) / 5;
      names.forEach((nm, i) => {
        const x = 16 + i * (bw + 12), y = 60;
        MLZ.rr(z.g, x, y, bw, 120, 10, { fill: CYP.tint(z, cols[i], i <= f.k ? (i === f.k && !f.end ? 0.55 : 0.3) : 0.08), stroke: c.line });
        D.text(z.g, nm, x + bw / 2, y + 26, { s: 12, b: true, c: c.ink, a: 'center' });
        if (i <= f.k) {
          const [num, ...rest] = f.v[i].split(' ');
          D.text(z.g, num, x + bw / 2, y + 66, { s: 17, b: true, mono: true, c: c.ink, a: 'center' });
          D.text(z.g, rest.join(' '), x + bw / 2, y + 90, { s: 10.5, c: c.ink2, a: 'center' });
        }
        if (i < 4) D.arrow(z.g, x + bw + 1, y + 60, x + bw + 11, y + 60, c.line, 1.5);
      });
      if (f.end) banner(z, z.H - 40, `${f.n} threads with think time`, true);
    }
  });
})();

/* ===== Pro 3: will one load generator cope? memory and CPU budget ===== */
(() => {
  const { trace, D } = MLZ;
  const { banner } = CYP;
  trace('jmheap', {
    title: 'Will one JMeter machine cope?',
    sub: 'Budget the memory and the CPU of one load generator. Keep both under about 75 percent, or the generator, not the server, becomes the bottleneck.',
    W: 660, H: 320,
    params: [
      { k: 'threads', label: 'Threads on this machine', type: 'range', v: 1000, min: 50, max: 5000, step: 50 },
      { k: 'mbt', label: 'MB per thread (measure it)', type: 'range', v: 0.25, min: 0.05, max: 5, step: 0.05 },
      { k: 'heap', label: 'Heap, GB (-Xmx)', type: 'range', v: 1, min: 1, max: 16, step: 1 },
      { k: 'rps', label: 'Samples per second', type: 'range', v: 500, min: 10, max: 5000, step: 10 },
      { k: 'cpums', label: 'CPU ms per sample (measure it)', type: 'range', v: 1, min: 0.1, max: 10, step: 0.1 },
      { k: 'cores', label: 'CPU cores', type: 'range', v: 4, min: 1, max: 32, step: 1 }
    ],
    tips: [{ t: 'The measured plan: 1000 threads, 0.25 MB each.', set: { threads: 1000, mbt: 0.25, heap: 1, rps: 500, cpums: 1, cores: 4 }, play: true }, { t: 'Heavy plan with big responses.', set: { threads: 2000, mbt: 2, heap: 1 }, play: true }, { t: 'Too many samples for 2 cores.', set: { rps: 2000, cpums: 1, cores: 2 }, play: true }],
    frames(p) {
      const base = 200, memMB = base + p.threads * p.mbt, heapMB = p.heap * 1024, mem = memMB / heapMB;
      const cpu = p.rps * p.cpums / (1000 * p.cores);
      const ok = mem <= 0.75 && cpu <= 0.75;
      const fr = [
        { k: 0, mem, cpu, say: `JMeter itself needs about ${base} MB before any thread starts (we measured about 196 MB for a small plan). The heap limit is ${p.heap} GB = ${heapMB} MB.` },
        { k: 1, mem, cpu, say: `${p.threads} threads &times; ${p.mbt} MB = ${Math.round(p.threads * p.mbt)} MB more. Total about <b>${Math.round(memMB)} MB</b>, which is <b>${Math.round(mem * 100)}%</b> of the heap.` },
        { k: 2, mem, cpu, say: `CPU: ${p.rps} samples per second &times; ${p.cpums} ms = ${Math.round(p.rps * p.cpums)} ms of CPU every second, spread over ${p.cores} cores = <b>${Math.round(cpu * 100)}%</b> busy.` },
        { k: 3, mem, cpu, end: true, ok, say: ok ? 'Both under 75 percent. This machine can make this load and still measure honestly.' : `${mem > 0.75 ? 'Memory' : 'CPU'} is over 75 percent. ${mem > 0.75 ? 'Raise HEAP, cut listeners and saved data, or split the threads over more machines.' : 'Use fewer assertions and Groovy instead of BeanShell, or add machines.'}` }
      ];
      return fr;
    },
    paint(z, f) {
      const c = z.col, bars = [['Memory of the heap', f.mem, 1], ['CPU of all cores', f.cpu, 2]];
      bars.forEach(([nm, v, step], i) => {
        const y = 40 + i * 100, x = 30, w = z.W - 60;
        D.text(z.g, nm, x, y - 10, { s: 13, b: true, c: c.ink });
        MLZ.rr(z.g, x, y, w, 40, 8, { fill: c.surf, stroke: c.line });
        if (f.k >= step) {
          const vv = Math.min(v, 1.2), col = v > 0.75 ? 'red' : 'green';
          MLZ.rr(z.g, x, y, Math.max(6, w * Math.min(vv, 1)), 40, 8, { fill: CYP.tint(z, col, 0.6) });
          D.text(z.g, `${Math.round(v * 100)}%`, x + 10, y + 26, { s: 14, b: true, mono: true, c: c.ink });
        } else if (i === 0 && f.k >= 0) {
          MLZ.rr(z.g, x, y, w * Math.min(200 / 1024, 1), 40, 8, { fill: CYP.tint(z, 'blue', 0.4) });
        }
        D.line(z.g, x + w * 0.75, y - 4, x + w * 0.75, y + 44, CYP.tint(z, 'red', 0.9), 1.5, [4, 3]);
        D.text(z.g, '75%', x + w * 0.75 + 4, y + 56, { s: 10.5, c: c.ink2 });
      });
      if (f.end) banner(z, z.H - 40, f.ok ? 'One machine is enough' : 'Tune or add machines', f.ok);
    }
  });
})();

/* ===== Pro 4: independent engines in the cloud, each runs the whole plan ===== */
(() => {
  const { trace, D } = MLZ;
  const { banner } = CYP;
  trace('jmcloud', {
    title: 'Plan the engines of a cloud test',
    sub: 'Cloud services start many copies of JMeter, called engines. Every engine runs the whole plan. Step through how many you need and how the results come back together.',
    W: 660, H: 330,
    params: [
      { k: 'users', label: 'Total users you need', type: 'range', v: 1000, min: 50, max: 20000, step: 50 },
      { k: 'per', label: 'Threads per engine', type: 'range', v: 250, min: 50, max: 1000, step: 50 },
      { k: 'rows', label: 'Rows in users.csv', type: 'range', v: 1000, min: 10, max: 20000, step: 10 },
      { k: 'split', label: 'Split the CSV across engines', type: 'check', v: true }
    ],
    tips: [{ t: 'Azure example: 1000 users = 250 threads &times; 4 engines.', set: { users: 1000, per: 250, rows: 1000, split: true }, play: true }, { t: 'Too many threads per engine.', set: { users: 1000, per: 1000 }, play: true }, { t: 'No CSV split: engines share the same logins.', set: { split: false }, play: true }],
    frames(p) {
      const n = Math.ceil(p.users / p.per), threads = Math.ceil(p.users / n), each = p.split ? Math.floor(p.rows / n) : p.rows;
      const s = [
        { k: 0, say: `${p.users} users &divide; ${p.per} threads per engine = <b>${n} engine${n > 1 ? 's' : ''}</b>. Azure Load Testing suggests staying under 250 threads per engine${p.per > 250 ? ', so this is risky' : ''}.` },
        { k: 1, say: `Every engine runs the whole plan, so set the threads with a property: <b>${threads}</b> each, and ${n} &times; ${threads} = ${n * threads} users.` },
        { k: 2, say: p.split ? `With the CSV split, each engine gets its own ${each} rows, so no two engines log in as the same user.` : `Without a split, all ${n} engines read the same ${p.rows} rows from the top, so the same users log in ${n} times at once.` },
        { k: 3, say: 'Each engine writes its own results. The service (or you) merges them into one file and builds one dashboard from it.' }
      ];
      return s.map(x => ({ ...x, n, threads, each, split: p.split, risky: p.per > 250, end: x.k === 3 }));
    },
    paint(z, f) {
      const c = z.col, shown = Math.min(f.n, 6), bw = 84, gap = (z.W - 220 - shown * bw) / Math.max(shown, 1);
      MLZ.rr(z.g, 16, 120, 120, 64, 10, { fill: CYP.tint(z, 'purple', 0.3), stroke: c.line });
      D.text(z.g, 'plan.jmx', 30, 148, { s: 13, b: true, mono: true, c: c.ink });
      D.text(z.g, 'users.csv', 30, 168, { s: 11, mono: true, c: c.ink2 });
      const xs = [...Array(shown).keys()].map(i => 160 + i * (bw + gap) + bw / 2);
      if (f.k >= 0) {
        D.line(z.g, 76, 118, 76, 48, c.line, 1.4);
        D.line(z.g, 76, 48, xs[xs.length - 1], 48, c.line, 1.4);
        xs.forEach(x => D.arrow(z.g, x, 48, x, 68, c.line, 1.4));
      }
      if (f.k >= 3) {
        xs.forEach(x => D.line(z.g, x, 182, x, 206, c.line, 1.4));
        D.line(z.g, xs[0], 206, z.W - 73, 206, c.line, 1.4);
        D.arrow(z.g, z.W - 73, 206, z.W - 73, 230, c.line, 1.4);
      }
      for (let i = 0; i < shown; i++) {
        const x = 160 + i * (bw + gap), y = 70;
        MLZ.rr(z.g, x, y, bw, 110, 8, { fill: CYP.tint(z, f.risky ? 'red' : 'blue', 0.22), stroke: c.line });
        D.text(z.g, i === shown - 1 && f.n > shown ? `+${f.n - shown + 1} more` : `Engine ${i + 1}`, x + bw / 2, y + 20, { s: 11.5, b: true, c: c.ink, a: 'center' });
        if (f.k >= 1) D.text(z.g, `${f.threads} threads`, x + bw / 2, y + 46, { s: 10.5, mono: true, c: c.ink2, a: 'center' });
        if (f.k >= 2) D.text(z.g, f.split ? `${f.each} rows` : 'all rows', x + bw / 2, y + 70, { s: 10.5, mono: true, c: f.split ? c.ink2 : CYP.tint(z, 'red', 1), a: 'center' });
      }
      if (f.k >= 3) {
        MLZ.rr(z.g, z.W - 130, 232, 114, 40, 8, { fill: CYP.tint(z, 'green', 0.3), stroke: c.line });
        D.text(z.g, 'one report', z.W - 73, 257, { s: 12, b: true, c: c.ink, a: 'center' });
      }
      if (f.end) banner(z, z.H - 36, `${f.n} engines &times; ${f.threads} threads`.replace('&times;', '×'), !f.risky && f.split);
    }
  });
})();

/* ===== Pro 5: a complete performance testing project, phase by phase ===== */
(() => {
  const { trace, D } = MLZ;
  const { banner } = CYP;
  const PH = [
    ['Goals', 'Agree targets: p95, errors, throughput, users', 1],
    ['Workload', 'Mix, peak volume, think time from logs', 1],
    ['Scripts', 'Record, correlate, data, assertions', 3],
    ['Environment', 'Test system, data, monitoring, generators', 2],
    ['Smoke and baseline', 'Few users, then the first full run', 1],
    ['Test runs', 'Load, stress, spike, soak as agreed', 3],
    ['Analyse and tune', 'Knee, bottleneck, one change, rerun', 2],
    ['Report', 'Verdict first, advice, keep the baseline', 1]];
  trace('jmproject', {
    title: 'A performance testing project, start to finish',
    sub: 'Every real project walks the same phases. Set the weeks you have and the risk, and step through what each phase delivers.',
    W: 660, H: 330,
    params: [
      { k: 'weeks', label: 'Weeks available', type: 'range', v: 6, min: 2, max: 16, step: 1 },
      { k: 'soak', label: 'Include a soak test', type: 'check', v: true },
      { k: 'pipe', label: 'Add the test to the CI pipeline at the end', type: 'check', v: true }
    ],
    tips: [{ t: 'A typical 6 week project.', set: { weeks: 6, soak: true, pipe: true }, play: true }, { t: 'Only 2 weeks: what gets squeezed?', set: { weeks: 2 }, play: true }, { t: 'A long project with time to tune.', set: { weeks: 12 }, play: true }],
    frames(p) {
      const w = PH.map(x => x[2]);
      const total = w.reduce((a, b) => a + b, 0), days = p.weeks * 5;
      const raw = w.map(x => x / total * days), d = raw.map(x => Math.max(1, Math.floor(x)));
      let left = days - d.reduce((a, b) => a + b, 0);
      const order = raw.map((x, i) => [x - Math.floor(x), i]).sort((p, q) => q[0] - p[0]);
      for (let j = 0; left > 0; j = (j + 1) % order.length, left--) d[order[j][1]]++;
      const fr = [{ k: -1, d, say: `${p.weeks} weeks is ${days} working days. The phases share them by their usual weight. Scripts, test runs and analysis take the most time.` }];
      PH.forEach((ph, i) => {
        let extra = '';
        if (i === 5 && p.soak) extra = ' Plan the soak test overnight or at the weekend, it needs hours.';
        if (i === 7 && p.pipe) extra = ' Then move a short version into the pipeline with a performance gate, so every build is checked.';
        if (i === 2 && days < 15) extra = ' With so little time, script only the 3 to 5 journeys that carry most of the load or money.';
        fr.push({ k: i, d, say: `<b>${ph[0]}</b>, about ${d[i]} day${d[i] > 1 ? 's' : ''}: ${ph[1]}.${extra}` });
      });
      fr.push({ k: PH.length - 1, d, end: true, tight: days < 15, say: days < 15 ? 'Tight. Agree with the team which risks stay untested and write that in the report.' : 'Enough time for a careful project. Keep every plan, result and report, they are the baseline for the next release.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, cols = ['purple', 'blue', 'green', 'yellow', 'orange', 'red', 'purple', 'green'];
      const sum = f.d.reduce((a, b) => a + b, 0), W = z.W - 32;
      let x = 16;
      PH.forEach((ph, i) => {
        const w = W * f.d[i] / sum;
        MLZ.rr(z.g, x + 1, 90, w - 2, 70, 6, { fill: CYP.tint(z, cols[i], i <= f.k ? (i === f.k && !f.end ? 0.6 : 0.32) : 0.08), stroke: c.line });
        if (i <= f.k) D.text(z.g, String(f.d[i]) + 'd', x + w / 2, 130, { s: 12, b: true, mono: true, c: c.ink, a: 'center' });
        const ly = 186 + (i % 2) * 26;
        D.line(z.g, x + w / 2, 162, x + w / 2, ly - 12, c.line, 1);
        D.text(z.g, ph[0], x + w / 2, ly, { s: 10.5, b: i === f.k, c: i <= f.k ? c.ink : c.ink2, a: 'center' });
        x += w;
      });
      D.text(z.g, `${sum} working days`, 16, 60, { s: 12.5, b: true, c: c.ink });
      if (f.end) banner(z, z.H - 40, f.tight ? 'Tight plan: name the risks' : 'Project plan ready', !f.tight);
    }
  });
})();
