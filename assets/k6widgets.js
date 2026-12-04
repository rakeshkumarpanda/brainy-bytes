/* ===== Performance Testing with k6 animations.
   Every animation is a step by step trace built on MLZ.trace (assets/mlwidgets.js). It starts empty. Each press of
   Step adds one piece of the picture and explains it in plain words under the picture, and assets/voiceteach.js
   reads that line aloud when the voice is on. Reset puts every setting back. CYP (assets/cywidgets4.js) draws faces
   and banners. Every number here is worked out in the page from the reader's own input, with the same rules k6 and
   the Bytes Cafe practice app follow. ===== */
const K6Z = (() => {
  const { D, rr, fit } = MLZ;
  /* a row of boxes. st[i] is '', 'cur', 'ok', 'bad' or 'off' */
  function stages(z, names, y, st = [], o = {}) {
    const c = z.col, n = names.length, gap = o.gap || 12, x0 = o.x0 || 16, w = ((o.w || z.W - 32) - gap * (n - 1)) / n, h = o.h || 56;
    const xs = [];
    names.forEach((nm, i) => {
      const x = x0 + i * (w + gap), s = st[i] || '';
      const fill = s === 'bad' ? CYP.tint(z, 'red', 0.3) : s === 'ok' ? CYP.tint(z, 'green', 0.3) : s === 'cur' ? CYP.tint(z, 'purple', 0.25) : s === 'warn' ? CYP.tint(z, 'orange', 0.3) : c.surf;
      rr(z.g, x, y, w, h, 10, { fill, stroke: s && s !== 'off' ? c.cv : c.line, w: s && s !== 'off' ? 2.2 : 1.3, dash: s === 'off' ? [5, 4] : undefined });
      const lines = String(nm).split('\n');
      lines.forEach((ln, k) => D.text(z.g, ln, x + w / 2, y + h / 2 + 5 + (k - (lines.length - 1) / 2) * 16, { a: 'center', s: fit(z.g, ln, w - 10, 12.5, { b: true }), b: true, c: s === 'off' ? c.ink2 : c.ink }));
      if (i < n - 1 && !o.noArrow) D.arrow(z.g, x + w + 1, y + h / 2, x + w + gap - 1, y + h / 2, c.line, 1.4);
      xs.push(x + w / 2);
    });
    return xs;
  }
  function panel(z, x, y, w, h, title, text, col) {
    const c = z.col;
    rr(z.g, x, y, w, h, 10, { fill: col ? CYP.tint(z, col, 0.16) : c.surf, stroke: c.line, w: 1.2 });
    let yy = y + 20;
    if (title) { D.text(z.g, title, x + 10, yy, { s: 12.5, b: true, c: c.ink }); yy += 18; }
    if (text) MLZ.wrap(z.g, text, x + 10, yy, w - 20, { s: 12, c: c.ink2 });
  }
  /* '30s', '2m', '1m30s' to seconds */
  function secs(v) {
    let t = 0, m, any = false;
    const re = /(\d+(?:\.\d+)?)(ms|s|m|h)/g;
    while ((m = re.exec(String(v)))) { any = true; t += +m[1] * { ms: 0.001, s: 1, m: 60, h: 3600 }[m[2]]; }
    if (!any) throw new Error(`"${v}" is not a duration. Write it like 30s, 2m or 1m30s.`);
    return t;
  }
  /* stages typed as "30s:10, 1m:10, 30s:0" */
  function stageList(s) {
    const out = String(s).split(/[,\n]+/).map(x => x.trim()).filter(Boolean).map(x => {
      const p = x.split(':');
      if (p.length !== 2 || isNaN(+p[1])) throw new Error('Write each stage as duration:target, for example 30s:10');
      return { d: secs(p[0]), target: +p[1], raw: x };
    });
    if (!out.length) throw new Error('Type at least one stage.');
    return out;
  }
  const ms = v => v >= 1000 ? (v / 1000).toFixed(2) + ' s' : (Math.round(v * 10) / 10) + ' ms';
  function pctOf(sorted, p) {
    const n = sorted.length, r = p / 100 * (n - 1), lo = Math.floor(r), hi = Math.ceil(r);
    return sorted[lo] + (sorted[hi] - sorted[lo]) * (r - lo);
  }
  /* draw a load shape: pts [[t, v], ...] inside a plot area */
  function shape(z, P, pts, col, w = 2.6, upto) {
    const g = z.g;
    g.save(); g.strokeStyle = col; g.lineWidth = w; g.beginPath();
    pts.forEach(([t, v], i) => { const x = P.X(t), y = P.Y(v); i ? g.lineTo(x, y) : g.moveTo(x, y); });
    g.stroke(); g.restore();
    if (upto !== undefined) D.line(g, P.X(upto), P.y0 + 4, P.X(upto), P.y0 + P.h - 20, z.col.red, 1.5, [4, 3]);
  }
  return { stages, panel, secs, stageList, ms, pctOf, shape };
})();

/* =====================================================================================================
   Foundations 1.2  The six test types as load shapes
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { panel, shape } = K6Z;
  const T = {
    smoke: ['Smoke test', 'A handful of VUs for a minute or two. Does the script work and is the system alive?', [[0, 0.03], [1, 0.03], [9, 0.03], [10, 0.03]], 'Run after every change to the script or the app.'],
    average: ['Average load test', 'Ramp up to the normal busy hour number of users, hold it, ramp down.', [[0, 0], [1.5, 0.5], [8.5, 0.5], [10, 0]], 'Answers: are we fast enough on a normal busy day?'],
    stress: ['Stress test', 'Ramp up above the normal peak, often 1.5 to 2 times, and hold it.', [[0, 0], [2, 0.9], [8, 0.9], [10, 0]], 'Answers: what breaks first when traffic is heavier than usual?'],
    spike: ['Spike test', 'Jump to a huge number of users in seconds, hold briefly, drop back.', [[0, 0], [3.8, 0.05], [4.2, 1], [5.8, 1], [6.2, 0.05], [10, 0]], 'Answers: do we survive a flash sale or a viral moment?'],
    soak: ['Soak test', 'Average load held for hours. Looks for slow leaks.', [[0, 0], [0.4, 0.5], [9.6, 0.5], [10, 0]], 'Answers: does memory, disk or a connection pool slowly run out?'],
    breakpoint: ['Breakpoint test', 'Keep raising the load until the system breaks.', [[0, 0], [10, 1.1]], 'Answers: where is the ceiling? Stop it when errors start.']
  };
  trace('k6types', {
    title: 'Six test types, six load shapes',
    sub: 'Pick a test type and the number of users on a normal busy day. The trace draws the load over time, one phase at a time, and says what question the test answers.',
    W: 660, H: 330,
    params: [
      { k: 'ty', label: 'Test type', type: 'select', v: 'average', opts: Object.entries(T).map(([k, v]) => [k, v[0]]) },
      { k: 'peak', label: 'Users on a normal busy day', type: 'range', v: 200, min: 20, max: 2000, step: 20 }
    ],
    tips: [
      { t: 'Play the average load test: up, hold, down.', play: true },
      { t: 'A spike jumps up in seconds.', set: { ty: 'spike' }, play: true },
      { t: 'A breakpoint test never holds. It keeps climbing.', set: { ty: 'breakpoint' }, play: true }
    ],
    frames(p) {
      const t = T[p.ty], pts = t[2], f = [];
      const users = v => Math.round(v * p.peak * 2);
      f.push({ n: 1, say: `${t[0]}. ${t[1]}` });
      for (let i = 2; i <= pts.length; i++) {
        const a = pts[i - 2], b = pts[i - 1], dv = users(b[1]) - users(a[1]);
        const what = dv > 0 ? `climbs from ${users(a[1])} to ${users(b[1])} users` : dv < 0 ? `drops from ${users(a[1])} to ${users(b[1])} users` : `holds at ${users(b[1])} users`;
        f.push({ n: i, say: `Phase ${i - 1}: the load ${what}.` });
      }
      f.push({ n: pts.length, end: true, say: t[3] });
      return f;
    },
    paint(z, f) {
      const t = T[z.p.ty], c = z.col;
      const P = MLZ.plot(z, [16, 14, z.W - 32, 220], [0, 10], [0, z.p.peak * 2.3], { dx: 0, dy: 0, xl: 'time', yl: 'virtual users' });
      D.line(z.g, P.X(0), P.Y(z.p.peak), P.X(10), P.Y(z.p.peak), c.green, 1.2, [6, 4]);
      D.text(z.g, `normal busy day: ${z.p.peak} users`, P.X(10) - 4, P.Y(z.p.peak) - 5, { a: 'right', s: 11, c: c.green, b: true });
      shape(z, P, t[2].slice(0, f.n).map(([a, b]) => [a, b * z.p.peak * 2]), c.cv);
      if (f.end) panel(z, 16, 246, z.W - 32, 64, t[0], t[3], 'purple');
    }
  });
})();

/* =====================================================================================================
   Foundations 2.1  Average versus percentiles: sort the response times and read p50, p90, p95, p99
   ===================================================================================================== */
(() => {
  const { trace, D, nums } = MLZ;
  const { pctOf } = K6Z;
  trace('k6pct', {
    title: 'Average or percentile? Read p(95) from real response times',
    sub: 'Type some response times in milliseconds. The trace sorts them, works out the average and the median, then marks p(90), p(95) and p(99) exactly the way k6 does (linear interpolation between the two nearest values).',
    W: 660, H: 330,
    params: [
      { k: 'v', label: 'Response times (ms)', type: 'text', v: '120, 95, 101, 88, 2400, 110, 99, 130, 105, 97, 92, 118, 140, 102, 96, 108, 99, 3100, 115, 104' },
      { k: 'p', label: 'Your own percentile', type: 'range', v: 75, min: 1, max: 99 }
    ],
    tips: [
      { t: 'Play it. Two slow requests pull the average far above what most users saw.', play: true },
      { t: 'Remove the 2400 and 3100. The average and the median come close together.', set: { v: '120, 95, 101, 88, 110, 99, 130, 105, 97, 92, 118, 140, 102, 96, 108, 99, 115, 104' }, play: true }
    ],
    frames(p) {
      const v = nums(p.v);
      if (v.length < 3) throw new Error('Type at least three numbers.');
      if (v.length > 60) throw new Error('Use at most 60 numbers.');
      const s = v.slice().sort((a, b) => a - b), n = s.length, avg = v.reduce((a, b) => a + b, 0) / n;
      const q = k => pctOf(s, k);
      const idx = k => (k / 100 * (n - 1)).toFixed(2);
      return [
        { s: v, say: `Here are ${n} response times in the order they happened.` },
        { s, sorted: true, say: `Sort them from fastest to slowest. Fastest ${s[0]} ms, slowest ${s[n - 1]} ms.` },
        { s, sorted: true, avg, say: `Average = sum ÷ count = ${Math.round(avg * 10) / 10} ms. Every slow request pulls it up.` },
        { s, sorted: true, avg, mk: [[50, q(50)]], say: `Median p(50): position 0.5 × (${n} − 1) = ${idx(50)} in the sorted list, value ${Math.round(q(50) * 10) / 10} ms. Half the users waited less.` },
        { s, sorted: true, avg, mk: [[50, q(50)], [90, q(90)], [95, q(95)]], say: `p(90) = ${Math.round(q(90) * 10) / 10} ms and p(95) = ${Math.round(q(95) * 10) / 10} ms. 95 out of 100 requests were at least this fast.` },
        { s, sorted: true, avg, mk: [[50, q(50)], [90, q(90)], [95, q(95)], [99, q(99)], [p.p, q(p.p)]], end: true, say: `p(99) = ${Math.round(q(99) * 10) / 10} ms, and your p(${p.p}) = ${Math.round(q(p.p) * 10) / 10} ms. Thresholds usually use p(95) or p(99), because the average hides the slow tail.` }
      ];
    },
    paint(z, f) {
      const c = z.col, g = z.g, n = f.s.length, mx = Math.max(...f.s);
      const x0 = 30, w = z.W - 60, bw = w / n, y1 = 220, hmax = 170;
      f.s.forEach((v, i) => {
        const h = Math.max(2, v / mx * hmax);
        MLZ.rr(g, x0 + i * bw + 1, y1 - h, bw - 2, h, 3, { fill: v > (f.avg || Infinity) ? c.orange : c.cv });
      });
      D.line(g, x0, y1, x0 + w, y1, c.line, 1.2);
      if (f.avg) { const y = y1 - f.avg / mx * hmax; D.line(g, x0, y, x0 + w, y, c.red, 2, [6, 4]); D.text(g, `average ${Math.round(f.avg)} ms`, x0 + 4, y - 6, { a: 'left', s: 12, b: true, c: c.red }); }
      (f.mk || []).forEach(([k, v], j) => {
        const x = x0 + (k / 100) * (n - 1) * bw + bw / 2;
        D.line(g, x, y1 + 4, x, 30, c.green, 1.6);
        D.text(g, `p(${k}) ${Math.round(v)}`, x, 252 + (j % 3) * 15, { a: 'center', s: 11.5, b: true, c: c.green });
      });
      D.text(g, f.sorted ? 'sorted, fastest on the left' : 'in arrival order', x0, 22, { s: 12, b: true, c: c.ink2 });
      if (f.end) CYP.banner(z, z.H - 34, 'Judge speed by percentiles, not by the average', true);
    }
  });
})();

/* =====================================================================================================
   Foundations 2.2  Little's law: users = throughput x (response time + think time)
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { stages, panel } = K6Z;
  trace('k6little', {
    title: 'Little’s law: how many virtual users do I need?',
    sub: 'Type the target throughput, the time one journey takes and the pause a real user makes between journeys. The trace builds the formula one piece at a time and gives the number of VUs for a closed model test.',
    W: 660, H: 320,
    params: [
      { k: 'x', label: 'Target journeys per second', type: 'range', v: 50, min: 1, max: 500 },
      { k: 'r', label: 'Time for one journey in seconds (all requests)', type: 'range', v: 1.2, min: 0.1, max: 10, step: 0.1 },
      { k: 's', label: 'Think time in seconds (sleep)', type: 'range', v: 3, min: 0, max: 30, step: 0.5 }
    ],
    tips: [
      { t: 'Play it: 50 journeys a second that take 4.2 seconds each need 210 VUs.', play: true },
      { t: 'Remove the think time. Far fewer VUs, but each hits the server far harder than a human would.', set: { s: 0 }, play: true }
    ],
    frames(p) {
      const n = p.x * (p.r + p.s), cyc = p.r + p.s;
      return [
        { k: 0, say: `Goal: ${p.x} journeys finished every second.` },
        { k: 1, say: `One VU spends ${p.r} s doing the journey and ${p.s} s thinking, so one loop takes ${cyc.toFixed(1)} s.` },
        { k: 2, say: `One VU therefore finishes 1 ÷ ${cyc.toFixed(1)} = ${(1 / cyc).toFixed(3)} journeys per second.` },
        { k: 3, n, say: `Little’s law: VUs = throughput × time per loop = ${p.x} × ${cyc.toFixed(1)} = ${n.toFixed(1)}, so about ${Math.ceil(n)} VUs.` },
        { k: 3, n, end: true, say: `Run ${Math.ceil(n)} VUs with sleep(${p.s}) to model this load. If the server slows down, the loop gets longer and throughput drops, which is the closed model effect you meet later.` }
      ];
    },
    paint(z, f) {
      const p = z.p;
      stages(z, [`throughput\n${p.x}/s`, `journey\n${p.r} s`, `think\n${p.s} s`, `VUs\n${f.n ? Math.ceil(f.n) : '?'}`], 22, [0, 1, 2, 3].map(i => i < f.k ? 'ok' : i === f.k ? 'cur' : ''), { noArrow: true });
      D.text(z.g, 'N  =  X  ×  (R + Z)', z.W / 2, 128, { a: 'center', s: 26, b: true, mono: true, c: z.col.cv });
      D.text(z.g, 'users = throughput × (response time + think time)', z.W / 2, 154, { a: 'center', s: 12.5, c: z.col.ink2 });
      if (f.k >= 1) {
        const cyc = p.r + p.s, w = z.W - 64;
        MLZ.rr(z.g, 32, 176, w * p.r / cyc, 26, 6, { fill: z.col.cv });
        MLZ.rr(z.g, 32 + w * p.r / cyc, 176, w * p.s / cyc, 26, 6, { fill: CYP.tint(z, 'orange', 0.5) });
        D.text(z.g, 'one VU loop', 32, 220, { s: 11.5, c: z.col.ink2 });
      }
      if (f.end) panel(z, 16, 232, z.W - 32, 70, `${Math.ceil(f.n)} VUs`, `Check it backwards: ${Math.ceil(f.n)} VUs ÷ ${(p.r + p.s).toFixed(1)} s per loop = ${(Math.ceil(f.n) / (p.r + p.s)).toFixed(1)} journeys per second.`, 'green');
    }
  });
})();

/* =====================================================================================================
   Foundations 1.1 and 2.1  The kitchen: utilisation and queues, why response time explodes near 100 percent
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  trace('k6queue', {
    title: 'Why response time explodes: the Bytes Cafe kitchen',
    sub: 'The practice app has a few cooks. Each order holds a cook for a fixed time. Choose how many orders arrive each second. The trace fills the kitchen second by second and shows the queue and the waiting time.',
    W: 660, H: 330,
    params: [
      { k: 'cooks', label: 'Cooks (servers)', type: 'range', v: 6, min: 1, max: 12 },
      { k: 'svc', label: 'Cooking time per order (ms)', type: 'range', v: 60, min: 10, max: 300, step: 10 },
      { k: 'rate', label: 'Orders arriving per second', type: 'range', v: 90, min: 5, max: 200, step: 5 }
    ],
    tips: [
      { t: 'Play at 90 orders a second: the kitchen can do 100, so it copes.', play: true },
      { t: 'Push to 110 a second. Above 100 percent the queue grows every second and never recovers.', set: { rate: 110 }, play: true }
    ],
    frames(p) {
      const cap = p.cooks * 1000 / p.svc, u = p.rate / cap, f = [];
      f.push({ t: 0, q: 0, u, cap, say: `Capacity = cooks × (1000 ÷ cooking time) = ${p.cooks} × ${(1000 / p.svc).toFixed(1)} = ${cap.toFixed(1)} orders a second. Utilisation = ${p.rate} ÷ ${cap.toFixed(1)} = ${(u * 100).toFixed(0)} percent.` });
      let q = 0;
      for (let t = 1; t <= 8; t++) {
        q = Math.max(0, q + p.rate - cap);
        const wait = u < 1 ? (p.svc * (u / (1 - u)) / p.cooks) : q / cap * 1000;
        f.push({ t, q, u, cap, wait, say: u < 1 ? `Second ${t}: ${p.rate} orders arrive and all are cooked. Short queues come and go. Average wait in line about ${Math.round(wait)} ms (a simple queueing estimate).` : `Second ${t}: ${p.rate} arrive but only ${cap.toFixed(0)} can be cooked. ${Math.round(q)} orders are now waiting, so a new order waits about ${Math.round(wait)} ms before a cook is free.` });
      }
      f.push({ t: 8, q, u, cap, end: true, wait: f[f.length - 1].wait, say: u < 0.7 ? 'Below about 70 percent utilisation the waits stay small. This is a healthy system.' : u < 1 ? 'Between 70 and 100 percent waits grow fast, even though nothing fails. This is the knee of the curve.' : 'Above 100 percent the queue grows without limit. Response times climb and timeouts and errors follow.' });
      return f;
    },
    paint(z, f) {
      const c = z.col, g = z.g, p = z.p;
      for (let i = 0; i < p.cooks; i++) {
        const x = 24 + i * 52;
        MLZ.rr(g, x, 24, 44, 44, 10, { fill: f.t ? CYP.tint(z, f.u >= 1 ? 'red' : f.u > 0.7 ? 'orange' : 'green', 0.4) : c.surf, stroke: c.line });
        D.text(g, 'cook', x + 22, 52, { a: 'center', s: 11, b: true, c: c.ink });
      }
      D.text(g, `queue: ${Math.round(f.q)} waiting`, 24, 96, { s: 13, b: true, c: f.q > 0 ? c.red : c.ink2 });
      const dots = Math.min(60, Math.round(f.q));
      for (let i = 0; i < dots; i++) D.circle(g, 30 + (i % 30) * 20, 112 + Math.floor(i / 30) * 18, 6, { fill: c.orange });
      const P = MLZ.plot(z, [16, 160, z.W - 32, 150], [0, 1.2], [0, 10], { dx: 1, dy: 0, xl: 'utilisation', yl: 'wait (× cooking time)' });
      const pts = [];
      for (let u = 0; u < 0.96; u += 0.02) pts.push([u, Math.min(10, u / (1 - u))]);
      K6Z.shape(z, P, pts, c.cv, 2);
      D.circle(g, P.X(Math.min(1.18, f.u)), P.Y(Math.min(10, f.u < 1 ? f.u / (1 - f.u) : 10)), 7, { fill: f.u >= 1 ? c.red : c.green, stroke: c.ink });
    }
  });
})();

/* =====================================================================================================
   Foundations 2.3  How k6 runs a test: one Go program, many VUs, each a JavaScript runtime in a loop
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  trace('k6arch', {
    title: 'Inside k6: one program, many VU loops',
    sub: 'Choose the number of VUs and how long one iteration takes. The trace starts the k6 engine, gives every VU its own JavaScript runtime, and runs the loops side by side until the duration ends.',
    W: 660, H: 330,
    params: [
      { k: 'vus', label: 'VUs', type: 'range', v: 4, min: 1, max: 8 },
      { k: 'it', label: 'Iteration time (s)', type: 'range', v: 2, min: 0.5, max: 5, step: 0.5 },
      { k: 'd', label: 'Duration (s)', type: 'range', v: 10, min: 4, max: 20 }
    ],
    tips: [{ t: 'Play it and count the iteration blocks.', play: true }],
    frames(p) {
      const per = Math.floor(p.d / p.it), f = [];
      f.push({ k: 1, say: 'k6 is one program written in Go. It reads your script and the options.' });
      f.push({ k: 2, say: `It makes ${p.vus} VUs. Each VU is its own small JavaScript runtime (Sobek) running on a goroutine, so VUs never share variables.` });
      for (let t = 1; t <= Math.ceil(p.d); t++) f.push({ k: 3, t, say: `Second ${t}: every VU runs the default function again as soon as it finishes it. That is one iteration.` });
      f.push({ k: 3, t: p.d, end: true, say: `Each VU fits about ${per} full iterations of ${p.it} s into ${p.d} s, so about ${per * p.vus} iterations in total. Metrics from all VUs flow into one place for the summary and outputs.` });
      return f;
    },
    paint(z, f) {
      const c = z.col, g = z.g, p = z.p;
      MLZ.box(z, 16, 14, 150, 40, 'k6 engine (Go)', { fill: f.k >= 1 ? CYP.tint(z, 'purple', 0.3) : c.surf, b: true });
      MLZ.box(z, z.W - 166, 14, 150, 40, 'metrics → summary', { fill: f.end ? CYP.tint(z, 'green', 0.3) : c.surf, b: true });
      if (f.k < 2) return;
      const x0 = 90, w = z.W - 110, lane = Math.min(30, 230 / p.vus);
      for (let v = 0; v < p.vus; v++) {
        const y = 70 + v * lane;
        D.text(g, `VU ${v + 1}`, 16, y + lane / 2 + 4, { s: 12, b: true, c: c.ink });
        MLZ.rr(g, x0, y + 3, w, lane - 6, 5, { fill: c.surf, stroke: c.line, w: 1 });
        if (f.k >= 3) {
          for (let s = 0, i = 0; s < Math.min(f.t, p.d) - 1e-9; s += p.it, i++) {
            const e = Math.min(s + p.it, f.t, p.d);
            MLZ.rr(g, x0 + s / p.d * w + 1, y + 5, (e - s) / p.d * w - 2, lane - 10, 4, { fill: e - s < p.it - 1e-9 ? CYP.tint(z, 'orange', 0.5) : (i % 2 ? c.cv : CYP.tint(z, 'purple', 0.55)) });
          }
        }
      }
      if (f.t) D.line(g, x0 + Math.min(f.t, p.d) / p.d * w, 64, x0 + Math.min(f.t, p.d) / p.d * w, 70 + p.vus * lane, c.red, 1.5, [4, 3]);
    }
  });
})();

/* =====================================================================================================
   Getting started 3.3  The four stages of a test and how often each runs
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { stages, panel } = K6Z;
  trace('k6life', {
    title: 'The test lifecycle: init, setup, VU code, teardown',
    sub: 'Choose the number of VUs and iterations. The trace walks the four stages in order and counts how many times each one runs.',
    W: 660, H: 300,
    params: [
      { k: 'vus', label: 'VUs', type: 'range', v: 3, min: 1, max: 20 },
      { k: 'it', label: 'Iterations in total (shared)', type: 'range', v: 12, min: 1, max: 100 }
    ],
    tips: [{ t: 'Play it. Notice init runs more often than you might think.', play: true }],
    frames(p) {
      return [
        { k: 0, say: `Init: the top level code runs once to read the options, once for every one of the ${p.vus} VUs, and again for the helper k6 uses to run setup, teardown and the summary. So at least ${p.vus + 1} times. Import modules, open files and make metrics here. No requests are allowed.` },
        { k: 1, say: 'Setup: runs once, before the load starts. Good for logging in or creating test data. What it returns is passed to every VU.' },
        { k: 2, say: `VU code: the default function. ${p.it} iterations are shared by ${p.vus} VUs, so it runs ${p.it} times, about ${(p.it / p.vus).toFixed(1)} per VU.` },
        { k: 3, end: true, say: 'Teardown: runs once at the end with the same data from setup. Good for deleting test data. Then k6 prints the summary.' }
      ];
    },
    paint(z, f) {
      const p = z.p;
      stages(z, [`init\n${p.vus + 1}+ times`, 'setup()\nonce', `default()\n${p.it} times`, 'teardown()\nonce'], 30, [0, 1, 2, 3].map(i => i < f.k ? 'ok' : i === f.k ? 'cur' : ''), { h: 70 });
      const txt = ['Imports, options, open() files, SharedArray, new Trend(...)', 'export function setup() { log in, return data }', 'export default function (data) { requests, checks, sleep }', 'export function teardown(data) { clean up }'][f.k];
      panel(z, 16, 130, z.W - 32, 70, 'What goes here', txt, 'purple');
      if (f.end) CYP.banner(z, 230, 'init and VU code repeat, setup and teardown run once', true);
    }
  });
})();

/* =====================================================================================================
   Requests and options 4.1  The timeline of one HTTP request: blocked, connecting, TLS, sending, waiting, receiving
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const PH = [['blocked', 'waiting for a free connection'], ['connecting', 'TCP handshake'], ['tls_handshaking', 'TLS handshake'], ['sending', 'sending the request'], ['waiting', 'server working (time to first byte)'], ['receiving', 'downloading the response']];
  trace('k6timing', {
    title: 'Where the time goes in one request',
    sub: 'Set each phase in milliseconds. The trace lays them out one after another and shows which ones make up http_req_duration (sending + waiting + receiving) and which come before it.',
    W: 660, H: 300,
    params: [
      { k: 'b', label: 'blocked', type: 'range', v: 2, min: 0, max: 200 }, { k: 'c', label: 'connecting', type: 'range', v: 20, min: 0, max: 200 },
      { k: 't', label: 'tls_handshaking', type: 'range', v: 40, min: 0, max: 300 }, { k: 's', label: 'sending', type: 'range', v: 1, min: 0, max: 50 },
      { k: 'w', label: 'waiting', type: 'range', v: 180, min: 1, max: 2000 }, { k: 'r', label: 'receiving', type: 'range', v: 15, min: 0, max: 500 }
    ],
    tips: [{ t: 'Play it. On a reused connection blocked, connecting and TLS drop to zero.', play: true }, { t: 'A slow server shows up as a long waiting bar.', set: { w: 1500 }, play: true }],
    frames(p) {
      const v = [p.b, p.c, p.t, p.s, p.w, p.r], f = [];
      v.forEach((x, i) => f.push({ k: i, say: `http_req_${PH[i][0]}: ${x} ms, ${PH[i][1]}.` }));
      const d = p.s + p.w + p.r;
      f.push({ k: 5, end: true, d, say: `http_req_duration = sending + waiting + receiving = ${p.s} + ${p.w} + ${p.r} = ${d} ms. The connection phases are reported separately, and a real VU reuses its connection, so they are usually near zero after the first request.` });
      return f;
    },
    paint(z, f) {
      const c = z.col, g = z.g, p = z.p, v = [p.b, p.c, p.t, p.s, p.w, p.r], tot = v.reduce((a, b) => a + b, 0) || 1;
      const x0 = 24, w = z.W - 48, cols = [c.ink2, c.orange, c.yellow, c.green, c.cv, c.teal];
      let x = x0;
      v.forEach((ms, i) => {
        const bw = ms / tot * w;
        if (i <= f.k) MLZ.rr(g, x, 40 + i * 30, Math.max(2, bw), 22, 4, { fill: cols[i] });
        D.text(g, `${PH[i][0]} ${ms} ms`, Math.min(x + 4, z.W - 160), 34 + i * 30, { s: 11.5, b: true, c: i <= f.k ? c.ink : c.line });
        x += bw;
      });
      if (f.end) {
        const xs = x0 + (p.b + p.c + p.t) / tot * w;
        D.line(g, xs, 230, x0 + w, 230, c.red, 3);
        D.text(g, `http_req_duration = ${f.d} ms`, (xs + x0 + w) / 2, 252, { a: 'center', s: 13, b: true, c: c.red });
      }
    }
  });
})();

/* =====================================================================================================
   Requests and options 4.2  Which value wins? CLI flag, environment variable, script options, config file, default
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { stages } = K6Z;
  const L = [['def', 'k6 default'], ['file', 'config file (--config)'], ['script', 'script options'], ['env', 'K6_VUS variable'], ['cli', '--vus flag']];
  trace('k6opts', {
    title: 'Five places to set an option. Which one wins?',
    sub: 'Type a value for VUs in any of the places (leave a box empty to skip it). The trace goes from the weakest to the strongest place and keeps the last value it finds.',
    W: 660, H: 260,
    params: [
      { k: 'file', label: 'config.json "vus"', type: 'text', v: '' }, { k: 'script', label: 'export const options = { vus: ? }', type: 'text', v: '10' },
      { k: 'env', label: 'K6_VUS environment variable', type: 'text', v: '' }, { k: 'cli', label: '--vus on the command line', type: 'text', v: '25' }
    ],
    tips: [{ t: 'Play it: the command line beats the script.', play: true }, { t: 'Clear the flag. Now the script value wins.', set: { cli: '' }, play: true }],
    frames(p) {
      const v = { def: '1', file: p.file, script: p.script, env: p.env, cli: p.cli };
      let win = 'def', f = [];
      L.forEach(([k, n], i) => {
        const has = String(v[k]).trim() !== '';
        if (has) win = k;
        f.push({ k: i, win, say: has ? `${n}: ${v[k]}. It overrides anything weaker, so the value is now ${v[k]}.` : `${n}: not set, nothing changes.` });
      });
      f.push({ k: 4, win, end: true, say: `Result: k6 runs with ${v[win]} VUs, taken from the ${L.find(x => x[0] === win)[1]}. Order from weakest to strongest: defaults, config file, script options, environment variables, command line flags.` });
      return f;
    },
    paint(z, f) {
      const v = { def: '1', file: z.p.file, script: z.p.script, env: z.p.env, cli: z.p.cli };
      stages(z, L.map(([k, n]) => `${n}\n${String(v[k]).trim() || '·'}`), 40, L.map(([k], i) => i > f.k ? '' : k === f.win ? 'ok' : String(v[k]).trim() ? 'off' : ''), { h: 72 });
      MLZ.box(z, 16, 140, z.W - 32, 40, 'weakest  →  strongest', { s: 13, b: true });
      if (f.end) CYP.banner(z, 200, `VUs = ${v[f.win]}`, true);
    }
  });
})();

/* =====================================================================================================
   Getting started 3.1  Where does localhost go? k6 in Docker and the practice app on your computer
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { panel } = K6Z;
  trace('k6docker', {
    title: 'k6 in Docker: can it reach the cafe?',
    sub: 'Pick how you start the container, which address the script uses and where the cafe listens. The trace follows the request step by step and says whether it arrives.',
    W: 660, H: 300,
    params: [
      { k: 'os', label: 'Your computer', type: 'select', v: 'linux', opts: [['linux', 'Linux with Docker Engine'], ['desktop', 'Windows or macOS with Docker Desktop']] },
      { k: 'net', label: 'docker run network', type: 'select', v: 'bridge', opts: [['bridge', 'default (no flag)'], ['host', '--network host']] },
      { k: 'url', label: 'Address in the script', type: 'select', v: 'localhost', opts: [['localhost', 'http://localhost:3333'], ['hdi', 'http://host.docker.internal:3333']] },
      { k: 'bind', label: 'Cafe started with', type: 'select', v: 'lo', opts: [['lo', 'node cafe.mjs (127.0.0.1 only)'], ['all', 'HOST=0.0.0.0 node cafe.mjs']] }
    ],
    tips: [{ t: 'Play the default. localhost inside the container is the container itself.', play: true },
      { t: 'Linux fix: share the host network.', set: { os: 'linux', net: 'host', url: 'localhost', bind: 'lo' }, play: true },
      { t: 'Docker Desktop fix: host.docker.internal and HOST=0.0.0.0.', set: { os: 'desktop', net: 'bridge', url: 'hdi', bind: 'all' }, play: true }],
    frames(p) {
      const f = [];
      const hostNet = p.net === 'host' && p.os === 'linux';
      f.push({ k: 0, say: `The script inside the container asks for ${p.url === 'localhost' ? 'localhost:3333' : 'host.docker.internal:3333'}.` });
      let ok, why;
      if (p.url === 'localhost') {
        if (hostNet) { ok = true; why = 'With --network host on Linux the container shares your computer’s network, so localhost is your computer and the cafe answers.'; }
        else { ok = false; why = p.net === 'host' ? 'Docker Desktop runs containers inside a small virtual machine, so even with --network host localhost is not your computer. Use host.docker.internal.' : 'With the default network the container has its own localhost. Nothing listens on port 3333 there, so the answer is connection refused.'; }
      } else if (p.os === 'linux' && !hostNet) {
        ok = false; why = 'On Linux, host.docker.internal only exists if you add --add-host=host.docker.internal:host-gateway, and the cafe must listen on 0.0.0.0. The simple fix is --network host with localhost.';
      } else if (hostNet) {
        ok = false; why = 'With --network host, just use localhost. host.docker.internal is not set up on Linux by default.';
      } else {
        ok = p.bind === 'all';
        why = ok ? 'Docker Desktop sends host.docker.internal to your computer, and the cafe listens on every network card because of HOST=0.0.0.0, so it answers.' : 'host.docker.internal reaches your computer, but the cafe only listens on 127.0.0.1. Start it with HOST=0.0.0.0 node cafe.mjs.';
      }
      f.push({ k: 1, say: why, ok });
      f.push({ k: 2, end: true, ok, say: ok ? 'Request arrives. k6 measures a normal response.' : 'Request fails. k6 counts it in http_req_failed and prints a warning with the error.' });
      return f;
    },
    paint(z, f) {
      const c = z.col, g = z.g, p = z.p;
      const hostNet = p.net === 'host' && p.os === 'linux';
      MLZ.rr(g, 16, 30, z.W - 32, 170, 14, { fill: c.bg, stroke: c.line, w: 1.4 });
      D.text(g, p.os === 'linux' ? 'your Linux computer' : 'your Windows or Mac computer', 30, 50, { s: 12.5, b: true, c: c.ink2 });
      MLZ.rr(g, 36, 70, 250, 110, 12, { fill: CYP.tint(z, 'purple', 0.14), stroke: c.cv, w: 1.6, dash: hostNet ? [5, 4] : undefined });
      D.text(g, hostNet ? 'container (shares the network)' : 'container (own network)', 48, 90, { s: 12, b: true, c: c.ink });
      MLZ.box(z, 56, 110, 210, 50, 'k6 run script.js', { s: 13, b: true, mono: true });
      MLZ.box(z, 400, 110, 220, 50, p.bind === 'all' ? 'cafe on 0.0.0.0:3333' : 'cafe on 127.0.0.1:3333', { s: 13, b: true, mono: true });
      if (f.k >= 1) {
        const col = f.ok ? c.green : c.red;
        if (f.ok) D.arrow(g, 268, 135, 398, 135, col, 2.6);
        else { D.arrow(g, 268, 135, 340, 135, col, 2.6); D.text(g, '✗', 352, 142, { s: 22, b: true, c: col }); }
      }
      if (f.k >= 1) panel(z, 16, 210, z.W - 32, 78, f.ok ? 'It works' : 'It fails', null, f.ok ? 'green' : 'red');
      if (f.k >= 1) MLZ.wrap(g, f.ok ? 'The request reaches the cafe.' : 'connection refused, or no such host', 28, 250, z.W - 60, { s: 12.5, c: c.ink2 });
    }
  });
})();

/* =====================================================================================================
   Getting started 3.2  Read the end of test summary line by line, worked out from your own test
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  trace('k6summary', {
    title: 'Read the summary, one line at a time',
    sub: 'Describe a small test: how many VUs, how long, how fast the server answers and how long each VU sleeps. The trace builds the summary k6 would print and explains each line.',
    W: 660, H: 330,
    params: [
      { k: 'vus', label: 'VUs', type: 'range', v: 5, min: 1, max: 50 },
      { k: 'dur', label: 'Duration (seconds)', type: 'range', v: 10, min: 5, max: 120 },
      { k: 'rt', label: 'Server answer time (ms)', type: 'range', v: 10, min: 1, max: 2000 },
      { k: 'sl', label: 'sleep() in seconds', type: 'range', v: 1, min: 0, max: 5, step: 0.5 },
      { k: 'fail', label: 'Failed responses (%)', type: 'range', v: 0, min: 0, max: 50 }
    ],
    tips: [{ t: 'Play the cafe test from this chapter: 5 VUs, 10 s, about 10 ms, sleep 1.', play: true },
      { t: 'Slow the server to 1000 ms. Fewer iterations fit in the same time.', set: { rt: 1000 }, play: true },
      { t: 'Remove the sleep. Each VU now hammers the server.', set: { sl: 0, rt: 10 }, play: true }],
    frames(p) {
      const it = p.rt / 1000 + p.sl;
      const iters = Math.floor(p.vus * p.dur / it);
      const rate = iters / p.dur;
      const failed = Math.round(iters * p.fail / 100);
      const L = [
        ['checks_succeeded', `${(100 - p.fail).toFixed(2)}% ${iters - failed} out of ${iters}`, 'How many check() calls passed. One check per iteration here, so it matches the iterations.'],
        ['http_req_duration', `avg=${p.rt}ms ... p(95)=${Math.round(p.rt * 1.15)}ms`, 'Time for one request: sending plus waiting plus receiving. This is the number users feel. Look at p(95), not only avg.'],
        ['http_req_failed', `${p.fail.toFixed(2)}% ${failed} out of ${iters}`, 'Share of requests with an error status (400 and above) or no answer. 0.00% is what you want.'],
        ['http_reqs', `${iters} ${rate.toFixed(2)}/s`, 'Total requests and requests per second, the throughput. One request per iteration in this script.'],
        ['iteration_duration', `avg=${it >= 1 ? it.toFixed(2) + 's' : Math.round(it * 1000) + 'ms'}`, `One full run of the default function: ${p.rt} ms answer plus ${p.sl} s sleep.`],
        ['iterations', `${iters} ${rate.toFixed(2)}/s`, `VUs × seconds ÷ iteration time = ${p.vus} × ${p.dur} ÷ ${it.toFixed(3)} ≈ ${iters}. That is Little’s law again.`],
        ['vus', `${p.vus} min=${p.vus} max=${p.vus}`, 'How many VUs were active. With vus and duration the number stays flat.']
      ];
      const fr = L.map((l, i) => ({ k: i, L, say: `${l[0]}: ${l[2]}` }));
      fr[fr.length - 1].end = true;
      return fr;
    },
    paint(z, f) {
      const c = z.col, g = z.g;
      MLZ.rr(g, 16, 16, z.W - 32, z.H - 32, 12, { fill: '#1e1f2b', stroke: c.line, w: 1.2 });
      D.text(g, '█ TOTAL RESULTS', 32, 44, { s: 13, b: true, mono: true, c: '#e8e8f0' });
      f.L.forEach((l, i) => {
        if (i > f.k) return;
        const y = 76 + i * 34;
        if (i === f.k) MLZ.rr(g, 24, y - 20, z.W - 48, 30, 6, { fill: 'rgba(125,100,255,0.35)' });
        D.text(g, (l[0] + '.'.repeat(22)).slice(0, 22) + ':', 32, y, { s: 12.5, mono: true, c: '#c9c7ff' });
        D.text(g, l[1], 222, y, { s: 12.5, mono: true, c: '#e8e8f0' });
      });
    }
  });
})();

/* =====================================================================================================
   Scripting 5.1  Checks: every response gets a tick or a cross, and the checks rate is what a threshold can judge
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { panel } = K6Z;
  trace('k6check', {
    title: 'Checks: ticks and crosses, then a rate',
    sub: 'Choose how many responses arrive and how many of them are bad. Each one is checked. A failed check never stops the test, it only lowers the checks rate. Add a threshold to turn the rate into pass or fail.',
    W: 660, H: 300,
    params: [
      { k: 'n', label: 'Responses', type: 'range', v: 40, min: 10, max: 80 },
      { k: 'bad', label: 'Bad responses', type: 'range', v: 2, min: 0, max: 40 },
      { k: 'thr', label: "Threshold checks: ['rate>X'], X in %", type: 'range', v: 99, min: 50, max: 100 }
    ],
    tips: [{ t: 'Play it: 2 bad out of 40 is 95 percent, below 99.', play: true }, { t: 'No threshold strict enough? Set 90 percent.', set: { thr: 90 }, play: true }],
    frames(p) {
      const bad = Math.min(p.bad, p.n), rate = (p.n - bad) / p.n * 100;
      const marks = [];
      for (let i = 0; i < p.n; i++) marks.push(true);
      for (let i = 0; i < bad; i++) marks[Math.floor((i + 0.5) * p.n / bad)] = false;
      return [
        { k: 0, marks, show: Math.ceil(p.n / 2), say: 'Each response runs through check(res, { status is 200 }). A tick is 1, a cross is 0.' },
        { k: 1, marks, show: p.n, say: `All ${p.n} checked: ${p.n - bad} ticks and ${bad} crosses. The test kept running through every cross.` },
        { k: 2, marks, show: p.n, rate, say: `checks rate = ${p.n - bad} ÷ ${p.n} = ${rate.toFixed(2)}%. Without a threshold, k6 still exits with code 0.` },
        { k: 3, marks, show: p.n, rate, end: true, ok: rate > p.thr, say: rate > p.thr ? `${rate.toFixed(2)}% is above ${p.thr}%, so the threshold passes and the exit code is 0.` : `${rate.toFixed(2)}% is not above ${p.thr}%, so the threshold fails and k6 exits with code 99.` }
      ];
    },
    paint(z, f) {
      const c = z.col, g = z.g, cols = 20, s = (z.W - 60) / cols;
      for (let i = 0; i < f.show; i++) {
        const x = 30 + (i % cols) * s, y = 30 + Math.floor(i / cols) * 34;
        MLZ.rr(g, x, y, s - 6, 26, 6, { fill: CYP.tint(z, f.marks[i] ? 'green' : 'red', 0.35), stroke: f.marks[i] ? c.green : c.red, w: 1.2 });
        D.text(g, f.marks[i] ? '✓' : '✗', x + (s - 6) / 2, y + 18, { a: 'center', s: 14, b: true, c: f.marks[i] ? c.green : c.red });
      }
      if (f.k >= 2) panel(z, 30, 150, 300, 60, 'checks rate', `${f.rate.toFixed(2)}% of checks passed`, 'purple');
      if (f.k >= 3) CYP.banner(z, 236, f.ok ? 'threshold passed, exit 0' : 'threshold failed, exit 99', f.ok);
    }
  });
})();

/* =====================================================================================================
   Scripting 5.2  Thresholds: type a rule, give the numbers, see pass or fail like k6 would
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { pctOf } = K6Z;
  trace('k6thresh', {
    title: 'Evaluate a threshold the way k6 does',
    sub: 'Type response times in ms and a threshold rule for http_req_duration, such as p(95)<200, avg<100, max<500 or med<=150. The trace works out the number and compares it.',
    W: 660, H: 280,
    params: [
      { k: 'v', label: 'Response times (ms)', type: 'text', v: '90, 110, 95, 120, 105, 98, 130, 101, 99, 640, 112, 97, 104, 118, 93, 260, 100, 96, 108, 115' },
      { k: 'rule', label: 'Rule', type: 'text', v: 'p(95)<200' }
    ],
    tips: [{ t: 'Play it. Two slow requests push p(95) over 200.', play: true }, { t: 'Try the median instead.', set: { rule: 'med<200' }, play: true }, { t: 'Try p(90)<200.', set: { rule: 'p(90)<200' }, play: true }],
    frames(p) {
      const xs = String(p.v).split(/[ ,]+/).map(Number).filter(x => !isNaN(x) && x >= 0);
      if (!xs.length) throw new Error('Type at least one number.');
      const m = String(p.rule).replace(/\s/g, '').match(/^(avg|min|max|med|p\((\d+(?:\.\d+)?)\))(<=|>=|==|===|!=|<|>)(\d+(?:\.\d+)?)$/);
      if (!m) throw new Error('Write a rule like p(95)<200, avg<100, max<=500 or med<150.');
      const s = [...xs].sort((a, b) => a - b);
      const val = { avg: xs.reduce((a, b) => a + b, 0) / xs.length, min: s[0], max: s[s.length - 1], med: pctOf(s, 50) }[m[1]] ?? pctOf(s, +m[2]);
      const lim = +m[4], op = m[3];
      const ok = { '<': val < lim, '<=': val <= lim, '>': val > lim, '>=': val >= lim, '==': val === lim, '===': val === lim, '!=': val !== lim }[op];
      return [
        { k: 0, s, say: `Sort the ${xs.length} times from fastest to slowest.` },
        { k: 1, s, val, agg: m[1], say: `${m[1]} = ${val.toFixed(2)} ms.` },
        { k: 2, s, val, agg: m[1], lim, ok, end: true, say: `${m[1]} ${op} ${lim}: ${val.toFixed(2)} ${op} ${lim} is ${ok}. ${ok ? 'The threshold passes.' : 'The threshold fails, k6 marks it ✗ and exits with code 99.'}` }
      ];
    },
    paint(z, f) {
      const c = z.col, g = z.g, n = f.s.length, mx = Math.max(...f.s, f.lim || 0) || 1;
      const x0 = 30, w = z.W - 60, y1 = 190, bw = w / n;
      f.s.forEach((v, i) => MLZ.rr(g, x0 + i * bw + 1, y1 - v / mx * 150, Math.max(2, bw - 3), v / mx * 150, 3, { fill: f.k >= 2 && v > f.lim ? c.red : c.cv }));
      if (f.k >= 2) { const y = y1 - f.lim / mx * 150; D.line(g, x0, y, x0 + w, y, c.orange, 2, [6, 4]); D.text(g, `limit ${f.lim}`, x0 + 4, y + 14, { s: 12, b: true, c: c.orange }); }
      if (f.k >= 1) { const y = y1 - f.val / mx * 150; D.line(g, x0, y, x0 + w, y, c.green, 2); D.text(g, `${f.agg} = ${f.val.toFixed(1)}`, x0 + 4, y - 6, { s: 12, b: true, c: c.green }); }
      if (f.k >= 2) CYP.banner(z, 232, f.ok ? '✓ threshold passed' : '✗ threshold failed, exit 99', f.ok);
    }
  });
})();

/* =====================================================================================================
   Scripting 6.1  The four metric types: the same samples summed, kept last, counted as a share, or spread out
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { panel } = K6Z;
  trace('k6mtypes', {
    title: 'Counter, Gauge, Rate and Trend from the same numbers',
    sub: 'Type a few values that a script adds to a metric. The trace shows what each of the four metric types keeps and what the summary prints.',
    W: 660, H: 300,
    params: [{ k: 'v', label: 'Values added (for Rate, 0 means false, anything else true)', type: 'text', v: '3, 0, 5, 2, 0, 4' }],
    tips: [{ t: 'Play it.', play: true }, { t: 'All zeros: the Rate drops to 0 percent.', set: { v: '0, 0, 0' }, play: true }],
    frames(p) {
      const xs = String(p.v).split(/[ ,]+/).map(Number).filter(x => !isNaN(x));
      if (!xs.length) throw new Error('Type at least one number.');
      const sum = xs.reduce((a, b) => a + b, 0), nz = xs.filter(x => x !== 0).length, s = [...xs].sort((a, b) => a - b);
      const R = [
        ['Counter', `sum = ${sum}`, 'adds every value. Use it for totals, such as orders placed or bytes sent.'],
        ['Gauge', `value = ${xs[xs.length - 1]} (min ${s[0]}, max ${s[s.length - 1]})`, 'keeps only the latest value. Use it for things like queue length right now.'],
        ['Rate', `${(nz / xs.length * 100).toFixed(2)}% (${nz} out of ${xs.length})`, 'counts how often the value was non zero. Use it for success or error shares.'],
        ['Trend', `avg=${(sum / xs.length).toFixed(2)} min=${s[0]} med=${K6Z.pctOf(s, 50)} max=${s[s.length - 1]} p(95)=${K6Z.pctOf(s, 95).toFixed(2)}`, 'keeps every value and prints statistics. Use it for times and sizes.']
      ];
      return R.map((r, i) => ({ k: i, R, xs, end: i === 3, say: `${r[0]} ${r[2]} Here it prints ${r[1]}.` }));
    },
    paint(z, f) {
      const c = z.col, g = z.g;
      D.text(g, 'samples: ' + f.xs.join('  '), 24, 30, { s: 13, b: true, mono: true, c: c.ink });
      f.R.forEach((r, i) => {
        if (i > f.k) return;
        const y = 48 + i * 60;
        panel(z, 16, y, z.W - 32, 52, null, null, i === f.k ? 'purple' : null);
        D.text(g, r[0], 30, y + 22, { s: 14, b: true, c: c.cv });
        D.text(g, r[1], 120, y + 22, { s: 12.5, mono: true, c: c.ink });
        D.text(g, r[2], 30, y + 42, { s: 11.5, c: c.ink2 });
      });
    }
  });
})();

/* =====================================================================================================
   Scripting 6.2  Which row does each VU get? Picking test data per VU, per iteration or at random
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  trace('k6pick', {
    title: 'Hand out test users to VUs',
    sub: 'Choose how many rows the data file has, how many VUs run and how many iterations each runs, and how a row is picked. The trace shows which row every iteration used and spots repeats.',
    W: 660, H: 320,
    params: [
      { k: 'rows', label: 'Rows in users.csv', type: 'range', v: 6, min: 2, max: 12 },
      { k: 'vus', label: 'VUs', type: 'range', v: 3, min: 1, max: 6 },
      { k: 'it', label: 'Iterations per VU', type: 'range', v: 4, min: 1, max: 6 },
      { k: 'how', label: 'Pick', type: 'select', v: 'vu', opts: [['vu', 'one row per VU: (exec.vu.idInTest - 1) % rows'], ['iter', 'new row every iteration: exec.scenario.iterationInTest % rows'], ['rand', 'random: Math.floor(Math.random() * rows)']] }
    ],
    tips: [{ t: 'Per VU: each VU keeps its own user, like a real person.', play: true }, { t: 'Per iteration: more iterations than rows means rows repeat.', set: { how: 'iter' }, play: true }, { t: 'Random: repeats happen even with spare rows.', set: { how: 'rand' }, play: true }],
    frames(p) {
      let seed = 7; const rnd = () => (seed = (seed * 9301 + 49297) % 233280) / 233280;
      const grid = []; let n = 0;
      for (let v = 0; v < p.vus; v++) { grid.push([]); }
      for (let i = 0; i < p.it; i++) for (let v = 0; v < p.vus; v++) {
        const r = p.how === 'vu' ? v % p.rows : p.how === 'iter' ? n % p.rows : Math.floor(rnd() * p.rows);
        grid[v].push(r); n++;
      }
      const used = new Set(grid.flat()).size, total = p.vus * p.it;
      const clash = p.how === 'vu' ? (p.vus > p.rows ? 'More VUs than rows, so some VUs share a user.' : 'Every VU has its own user, no two VUs share one.') : `${total} iterations used ${used} different rows, so ${total - used} were repeats.`;
      return [
        { k: 0, grid, upto: 1, say: 'Iteration 1 of every VU picks a row.' },
        { k: 1, grid, upto: p.it, say: `All ${p.it} iterations of the ${p.vus} VUs have picked.` },
        { k: 2, grid, upto: p.it, end: true, say: clash + ' Pick the rule that matches what the system needs, for example unique users for log ins.' }
      ];
    },
    paint(z, f) {
      const c = z.col, g = z.g, rows = f.grid.length, its = f.grid[0].length;
      const cw = Math.min(80, (z.W - 140) / its), ch = Math.min(40, 250 / rows);
      for (let i = 0; i < its; i++) D.text(g, `iter ${i}`, 110 + i * cw + cw / 2, 30, { a: 'center', s: 11.5, b: true, c: c.ink2 });
      f.grid.forEach((row, v) => {
        D.text(g, `VU ${v + 1}`, 30, 50 + v * ch + ch / 2 + 4, { s: 12.5, b: true, c: c.ink });
        row.forEach((r, i) => { if (i < f.upto) MLZ.box(z, 110 + i * cw + 3, 42 + v * ch + 3, cw - 6, ch - 6, `user ${r + 1}`, { s: 11.5, b: true }); });
      });
    }
  });
})();

/* =====================================================================================================
   Scripting 6.3  Correlation: a value the server gives you must be sent back on the next request
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { stages } = K6Z;
  trace('k6corr', {
    title: 'Correlation: catch the token, send it back',
    sub: 'A login form hides a csrf token that changes on every visit. Choose whether the script copies the token from the page or reuses one recorded yesterday, and which password it sends. The trace follows each request.',
    W: 660, H: 280,
    params: [
      { k: 'tok', label: 'csrf token', type: 'select', v: 'extract', opts: [['extract', 'extract it from the page (correlated)'], ['hard', 'paste the recorded value (hard coded)']] },
      { k: 'pw', label: 'Password', type: 'select', v: 'ok', opts: [['ok', 'pass123'], ['bad', 'wrong']] }
    ],
    tips: [{ t: 'Play the correlated script.', play: true }, { t: 'Hard coded token: the server refuses.', set: { tok: 'hard' }, play: true }],
    frames(p) {
      const f = [{ k: 0, st: ['cur'], say: 'GET /login. The page holds <input name="csrf" value="9f3a..."> and a new value every time.' }];
      f.push({ k: 1, st: ['ok', 'cur'], say: p.tok === 'extract' ? 'res.html().find(\'input[name=csrf]\').attr(\'value\') copies today’s token.' : 'The script sends the old token from the recording, 4b1c..., which the server no longer knows.' });
      const bad = p.tok !== 'extract' ? 403 : p.pw === 'bad' ? 401 : 0;
      f.push({ k: 2, st: ['ok', 'ok', bad ? 'bad' : 'ok'], say: bad === 403 ? 'POST /login answers 403 Forbidden: bad csrf token. This is the classic failure of a recorded script.' : bad === 401 ? 'POST /login answers 401: the token was right, the password was not.' : 'POST /login answers 303 and sets the sid cookie. k6 follows the redirect and keeps the cookie in the VU’s jar.' });
      f.push({ k: 3, end: true, st: ['ok', 'ok', bad ? 'bad' : 'ok', bad ? 'off' : 'ok'], say: bad ? 'The journey stops here. A check on the status would catch it.' : 'GET /account sends the cookie automatically and shows asha’s page.' });
      return f;
    },
    paint(z, f) {
      stages(z, ['GET /login\nform + token', 'read token\nfrom HTML', 'POST /login\ntoken + password', 'GET /account\ncookie sid'], 50, f.st, { h: 80 });
      if (f.k >= 1) MLZ.box(z, 16, 160, z.W - 32, 40, z.p.tok === 'extract' ? 'csrf = 9f3a... (fresh from this page)' : 'csrf = 4b1c... (from yesterday’s recording)', { s: 13, mono: true, b: true });
      if (f.end) CYP.banner(z, 220, f.st[2] === 'bad' ? 'login refused' : 'logged in, journey complete', f.st[2] !== 'bad');
    }
  });
})();

/* =====================================================================================================
   Scripting 6.4  Where does an import come from? Built in module, local file, remote URL or extension
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { stages, panel } = K6Z;
  const KIND = s => /^k6\/x\//.test(s) ? 'ext' : /^k6(\/|$)/.test(s) ? 'builtin' : /^https?:\/\//.test(s) ? 'remote' : /^\.{1,2}\//.test(s) || /^\//.test(s) ? 'local' : 'bare';
  trace('k6mods', {
    title: 'Where does this import come from?',
    sub: 'Type the text after from in an import line. The trace decides what kind of module it is and what k6 does to load it.',
    W: 660, H: 260,
    params: [{ k: 'm', label: "import ... from '?'", type: 'text', v: 'k6/http' }],
    tips: [{ t: 'A built in module.', set: { m: 'k6/http' }, play: true }, { t: 'Your own file.', set: { m: './lib/cafe.js' }, play: true },
      { t: 'A jslib module from the internet.', set: { m: 'https://jslib.k6.io/k6-utils/1.4.0/index.js' }, play: true }, { t: 'An extension.', set: { m: 'k6/x/faker' }, play: true }, { t: 'An npm package name.', set: { m: 'lodash' }, play: true }],
    frames(p) {
      const k = KIND(String(p.m).trim());
      const T = {
        builtin: ['Built into k6', 'Nothing to install. k6/http, k6/metrics, k6/data, k6/execution, k6/browser, k6/net/grpc and others ship inside the k6 program.'],
        local: ['A file next to your script', 'k6 reads the file from disk in the init stage. The path is relative to the script that imports it. Use it to share helpers between tests.'],
        remote: ['A remote module', 'k6 downloads the file over HTTPS when the test starts, in the init stage. Pin the version in the URL, and keep a local copy for machines without internet.'],
        ext: ['A k6 extension written in Go', 'Since k6 v1.2 official and community extensions are fetched automatically (automatic extension resolution). Others need a custom binary built with xk6.'],
        bare: ['A bare npm package name', 'k6 is not Node.js and does not read node_modules. Bundle the package into one file with esbuild or webpack first, and only if it uses no Node APIs.']
      }[k];
      return [{ k: 0, kind: k, say: `"${p.m}" is ${T[0].toLowerCase()}.` }, { k: 1, kind: k, T, end: true, say: T[1] }];
    },
    paint(z, f) {
      const order = ['builtin', 'local', 'remote', 'ext', 'bare'];
      stages(z, ['built in\nk6/...', 'local file\n./ or ../', 'remote URL\nhttps://', 'extension\nk6/x/...', 'npm name\nneeds a bundle'], 30, order.map(o => o === f.kind ? (o === 'bare' ? 'warn' : 'ok') : 'off'), { h: 70, noArrow: true });
      if (f.k >= 1) panel(z, 16, 130, z.W - 32, 100, f.T[0], f.T[1], f.kind === 'bare' ? 'orange' : 'purple');
    }
  });
})();

/* =====================================================================================================
   Load modelling 7.2 and 7.3  The six executors: who starts iterations, and when
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { panel } = K6Z;
  const NAMES = { 'shared-iterations': 'shared-iterations', 'per-vu-iterations': 'per-vu-iterations', 'constant-vus': 'constant-vus', 'ramping-vus': 'ramping-vus', 'constant-arrival-rate': 'constant-arrival-rate', 'ramping-arrival-rate': 'ramping-arrival-rate' };
  /* a small simulation on a 0.1 s grid: returns active VUs per tick, iteration starts per second, dropped and done */
  function sim(p) {
    const dt = 0.1, it = p.it, ex = p.ex, open = /arrival/.test(ex);
    const out = { vus: [], starts: [], dropped: 0, done: 0, end: 0 };
    if (!open) {
      const ends = [];
      let left = ex === 'shared-iterations' ? p.iters : Infinity;
      const per = ex === 'per-vu-iterations' ? Array(p.vus).fill(p.iters) : null;
      const target = t => ex === 'ramping-vus' ? Math.round(t < p.dur / 3 ? p.vus * t / (p.dur / 3) : t < 2 * p.dur / 3 ? p.vus : Math.max(0, p.vus * (1 - (t - 2 * p.dur / 3) / (p.dur / 3)))) : p.vus;
      const busyUntil = Array(p.vus).fill(0);
      const limit = ex === 'shared-iterations' || ex === 'per-vu-iterations' ? 600 : p.dur;
      for (let t = 0; t < limit - 1e-9; t += dt) {
        const n = target(t); let act = 0;
        for (let v = 0; v < p.vus; v++) {
          if (busyUntil[v] > t + 1e-9) { act++; continue; }
          if (v >= n) continue;
          if (ex === 'shared-iterations' && left <= 0) continue;
          if (per && per[v] <= 0) continue;
          if (ex === 'shared-iterations') left--; if (per) per[v]--;
          busyUntil[v] = t + it; act++; out.done++;
          const s = Math.floor(t); out.starts[s] = (out.starts[s] || 0) + 1; ends.push(t + it);
        }
        out.vus.push([t, act]);
        if ((ex === 'shared-iterations' && left <= 0 || per && per.every(x => x <= 0)) && busyUntil.every(b => b <= t + 1e-9)) { out.end = t; break; }
        out.end = t + dt;
      }
    } else {
      const busy = [];
      let acc = 0;
      for (let t = 0; t < p.dur - 1e-9; t += dt) {
        const r = ex === 'constant-arrival-rate' ? p.rate : (t < p.dur / 2 ? p.rate * t / (p.dur / 2) : p.rate);
        acc += r * dt;
        for (let k = busy.length - 1; k >= 0; k--) if (busy[k] <= t + 1e-9) busy.splice(k, 1);
        while (acc >= 1) {
          acc -= 1;
          if (busy.length < p.vus) { busy.push(t + it); out.done++; const s = Math.floor(t); out.starts[s] = (out.starts[s] || 0) + 1; }
          else out.dropped++;
        }
        out.vus.push([t, busy.length]); out.end = t + dt;
      }
    }
    return out;
  }
  trace('k6exec', {
    title: 'Watch an executor run',
    sub: 'Pick an executor and its settings. Each iteration takes the time you set (requests plus sleep). The trace runs the plan and draws the busy VUs (line) and the iterations started each second (bars).',
    W: 660, H: 340,
    params: [
      { k: 'ex', label: 'Executor', type: 'select', v: 'constant-vus', opts: Object.keys(NAMES).map(k => [k, k]) },
      { k: 'vus', label: 'VUs (maxVUs for arrival rate)', type: 'range', v: 10, min: 1, max: 50 },
      { k: 'iters', label: 'Iterations (shared total or per VU)', type: 'range', v: 30, min: 1, max: 200 },
      { k: 'dur', label: 'Duration (s)', type: 'range', v: 30, min: 6, max: 60 },
      { k: 'rate', label: 'Rate: iterations per second (arrival rate)', type: 'range', v: 8, min: 1, max: 40 },
      { k: 'it', label: 'One iteration takes (s)', type: 'range', v: 1, min: 0.2, max: 5, step: 0.2 }
    ],
    tips: [
      { t: 'constant-vus: the same VUs loop for the whole time.', set: { ex: 'constant-vus' }, play: true },
      { t: 'constant-arrival-rate: iterations start on a timetable.', set: { ex: 'constant-arrival-rate', rate: 8, it: 1, vus: 10 }, play: true },
      { t: 'Slow the server: arrival rate needs more VUs and drops iterations.', set: { ex: 'constant-arrival-rate', rate: 8, it: 2, vus: 10 }, play: true },
      { t: 'shared-iterations: stops when the total is done.', set: { ex: 'shared-iterations', iters: 60, vus: 10 }, play: true }
    ],
    frames(p) {
      const s = sim(p), ex = p.ex, open = /arrival/.test(ex);
      const plan = {
        'shared-iterations': `${p.vus} VUs share ${p.iters} iterations. A free VU grabs the next one.`,
        'per-vu-iterations': `Each of the ${p.vus} VUs runs exactly ${p.iters} iterations, ${p.vus * p.iters} in total.`,
        'constant-vus': `${p.vus} VUs loop for ${p.dur} s. Throughput depends on how fast each iteration is.`,
        'ramping-vus': `VUs ramp 0 to ${p.vus} in ${(p.dur / 3).toFixed(0)} s, hold, then ramp down. Like options.stages.`,
        'constant-arrival-rate': `${p.rate} iterations start every second for ${p.dur} s, whatever happens. Up to ${p.vus} VUs are used.`,
        'ramping-arrival-rate': `The start rate climbs from 0 to ${p.rate} per second in ${(p.dur / 2).toFixed(0)} s, then holds. Up to ${p.vus} VUs.`
      }[ex];
      const need = open ? Math.ceil(p.rate * p.it) : 0;
      const res = open
        ? `${s.done} iterations ran. Busy VUs needed: rate × iteration time = ${p.rate} × ${p.it} = ${(p.rate * p.it).toFixed(1)}. ${s.dropped ? `With only ${p.vus} VUs, ${s.dropped} iterations could not start: they count as dropped_iterations.` : 'There were enough VUs, so nothing was dropped.'}`
        : `${s.done} iterations in ${s.end.toFixed(1)} s, about ${(s.done / Math.max(0.1, s.end)).toFixed(1)} per second. In a closed model a slower server means fewer iterations, not more VUs.`;
      return [{ k: 0, s, upto: 0, say: plan }, { k: 1, s, upto: 0.5, say: 'Half way through the run.' }, { k: 2, s, upto: 1, end: true, need, say: res }];
    },
    paint(z, f) {
      const c = z.col, g = z.g, s = f.s, T = Math.max(1, s.end), mxV = Math.max(z.p.vus, 1), mxS = Math.max(1, ...s.starts.filter(Boolean));
      const P = MLZ.plot(z, [16, 14, z.W - 32, 220], [0, T], [0, mxV * 1.15], { dx: 0, dy: 0, xl: 'seconds', yl: 'busy VUs' });
      const cut = T * f.upto;
      s.starts.forEach((n, sec) => { if (n && sec < cut) { const h = n / mxS * (P.h - 40) * 0.6; MLZ.rr(g, P.X(sec) + 1, P.Y(0) - h, Math.max(2, P.X(sec + 1) - P.X(sec) - 2), h, 2, { fill: CYP.tint(z, 'orange', 0.55) }); } });
      g.save(); g.strokeStyle = c.cv; g.lineWidth = 2.4; g.beginPath();
      s.vus.filter(q => q[0] <= cut).forEach(([t, v], i) => { const x = P.X(t), y = P.Y(v); i ? g.lineTo(x, y) : g.moveTo(x, y); }); g.stroke(); g.restore();
      D.line(g, P.X(0), P.Y(z.p.vus), P.X(T), P.Y(z.p.vus), c.ink2, 1, [4, 4]);
      D.text(g, /arrival/.test(z.p.ex) ? `maxVUs ${z.p.vus}` : `${z.p.vus} VUs`, P.X(T) - 4, P.Y(z.p.vus) - 5, { a: 'right', s: 11, b: true, c: c.ink2 });
      if (f.end) panel(z, 16, 258, z.W - 32, 66, `${s.done} iterations${s.dropped ? `, ${s.dropped} dropped` : ''}`, `bars: iterations started per second (most ${mxS}). line: busy VUs.`, s.dropped ? 'red' : 'purple');
    }
  });
})();

/* =====================================================================================================
   Load modelling 7.3  Open or closed model: what happens when the server slows down
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { panel } = K6Z;
  trace('k6openclosed', {
    title: 'Closed model or open model when the server slows down',
    sub: 'A closed model test has a fixed number of VUs. An open model test starts iterations at a fixed rate. Slow the server down and compare what each test reports.',
    W: 660, H: 300,
    params: [
      { k: 'vus', label: 'Closed model: VUs', type: 'range', v: 20, min: 2, max: 100 },
      { k: 'rate', label: 'Open model: iterations per second', type: 'range', v: 20, min: 2, max: 100 },
      { k: 'max', label: 'Open model: maxVUs', type: 'range', v: 60, min: 5, max: 300 },
      { k: 'rt', label: 'Normal response time (s)', type: 'range', v: 0.5, min: 0.1, max: 2, step: 0.1 },
      { k: 'slow', label: 'Server slows down by (×)', type: 'range', v: 4, min: 1, max: 10 }
    ],
    tips: [{ t: 'Play it: the closed test quietly sends less traffic.', play: true }, { t: 'Give the open model fewer VUs: it starts dropping.', set: { max: 30 }, play: true }],
    frames(p) {
      const think = 0.5, r1 = p.rt, r2 = p.rt * p.slow;
      const c1 = p.vus / (r1 + think), c2 = p.vus / (r2 + think);
      const need1 = p.rate * (r1 + think), need2 = p.rate * (r2 + think);
      const o2 = Math.min(p.rate, p.max / (r2 + think)), drop = Math.max(0, p.rate - o2);
      return [
        { k: 0, c1, c2, o1: p.rate, o2, need1, need2, drop, say: `Normal day, iteration = ${r1} s response + ${think} s think. Closed: ${p.vus} VUs ÷ ${(r1 + think).toFixed(1)} s = ${c1.toFixed(1)} iterations per second. Open: ${p.rate} per second, needing about ${need1.toFixed(0)} VUs.` },
        { k: 1, c1, c2, o1: p.rate, o2, need1, need2, drop, say: `The server becomes ${p.slow} times slower (${r2.toFixed(1)} s). Closed: the same ${p.vus} VUs now manage only ${c2.toFixed(1)} per second. The test sends less load exactly when the server struggles, which hides how bad it is for new arrivals.` },
        { k: 2, c1, c2, o1: p.rate, o2, need1, need2, drop, end: true, say: drop > 0 ? `Open: k6 keeps starting ${p.rate} per second, needs about ${need2.toFixed(0)} VUs but has ${p.max}, so about ${drop.toFixed(1)} per second become dropped_iterations. That is a loud, honest signal.` : `Open: k6 keeps starting ${p.rate} per second and uses about ${need2.toFixed(0)} VUs to do it. Real users keep arriving too, so this matches reality for a public website.` }
      ];
    },
    paint(z, f) {
      const c = z.col, g = z.g, mx = Math.max(f.c1, f.o1, 1) * 1.15, H = 150, y0 = 190;
      const bar = (x, v, col, lab) => { const h = v / mx * H; MLZ.rr(g, x, y0 - h, 70, h, 6, { fill: col }); D.text(g, `${v.toFixed(1)}/s`, x + 35, y0 - h - 6, { a: 'center', s: 12, b: true, c: c.ink }); D.text(g, lab, x + 35, y0 + 16, { a: 'center', s: 11.5, c: c.ink2 }); };
      D.text(g, 'closed model (VUs)', 150, 24, { a: 'center', s: 13, b: true, c: c.ink });
      D.text(g, 'open model (arrival rate)', 490, 24, { a: 'center', s: 13, b: true, c: c.ink });
      bar(70, f.c1, c.cv, 'normal');
      if (f.k >= 1) bar(160, f.c2, c.orange, 'slow server');
      bar(410, f.o1, c.cv, 'normal');
      if (f.k >= 2) bar(500, f.o2, f.drop > 0 ? c.red : c.green, 'slow server');
      if (f.k >= 2) panel(z, 16, 222, z.W - 32, 62, f.drop > 0 ? `open model drops ${f.drop.toFixed(1)}/s` : 'open model holds the rate', `closed fell from ${f.c1.toFixed(1)} to ${f.c2.toFixed(1)} iterations per second without any error`, f.drop > 0 ? 'red' : 'green');
    }
  });
})();

/* =====================================================================================================
   Load modelling 8.1  Build a load profile from stages and read its length and peak
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { stageList, panel, shape } = K6Z;
  trace('k6stages', {
    title: 'Draw a load profile from stages',
    sub: 'Type stages as duration:target, separated by commas, the same as k6 options.stages or the -s flag. The trace draws each stage and adds up the test length, the peak and the VU seconds.',
    W: 660, H: 320,
    params: [{ k: 's', label: 'Stages', type: 'text', v: '2m:50, 10m:50, 2m:0' }],
    tips: [
      { t: 'Average load: up, hold, down.', set: { s: '2m:50, 10m:50, 2m:0' }, play: true },
      { t: 'Stress: higher than normal.', set: { s: '2m:50, 5m:50, 2m:100, 10m:100, 3m:0' }, play: true },
      { t: 'Spike: a sudden jump.', set: { s: '1m:10, 10s:200, 1m:200, 10s:10, 2m:10, 30s:0' }, play: true },
      { t: 'Breakpoint: keep climbing (better with ramping-arrival-rate).', set: { s: '20m:400' }, play: true }
    ],
    frames(p) {
      const st = stageList(p.s);
      let t = 0, v = 0, area = 0; const pts = [[0, 0]];
      const f = [];
      st.forEach((x, i) => {
        area += (v + x.target) / 2 * x.d; t += x.d; v = x.target; pts.push([t, v]);
        f.push({ n: i + 2, pts, say: `Stage ${i + 1} (${x.raw}): ${x.target > pts[i][1] ? 'ramp up' : x.target < pts[i][1] ? 'ramp down' : 'hold'} to ${x.target} VUs over ${x.d >= 60 ? (x.d / 60).toFixed(x.d % 60 ? 1 : 0) + ' min' : x.d + ' s'}.` });
      });
      const peak = Math.max(...pts.map(q => q[1]));
      f.push({ n: pts.length, pts, end: true, T: t, peak, area, say: `Total ${(t / 60).toFixed(1)} min (plus gracefulRampDown and gracefulStop, 30 s each by default). Peak ${peak} VUs. About ${Math.round(area).toLocaleString('en')} VU seconds of work.` });
      return f;
    },
    paint(z, f) {
      const c = z.col, pts = f.pts, T = pts[pts.length - 1][0] || 1, peak = Math.max(1, ...pts.map(q => q[1]));
      const P = MLZ.plot(z, [16, 14, z.W - 32, 220], [0, T], [0, peak * 1.15], { dx: 0, dy: 0, xl: 'time', yl: 'VUs' });
      shape(z, P, pts.slice(0, f.n), c.cv);
      if (f.end) panel(z, 16, 248, z.W - 32, 58, `${(f.T / 60).toFixed(1)} min, peak ${f.peak} VUs`, `${Math.round(f.area).toLocaleString('en')} VU seconds. A VU second is one VU busy for one second.`, 'purple');
    }
  });
})();

/* =====================================================================================================
   Load modelling 7.1  Two scenarios on one timeline: startTime, duration, gracefulStop and peak VUs
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { panel } = K6Z;
  trace('k6scn', {
    title: 'Two scenarios on one timeline',
    sub: 'browsers is constant-vus from the start. rush begins at its startTime. Move the sliders and play: the trace shows when each scenario runs, the VUs in use, and the longest time k6 plans for, including gracefulStop.',
    W: 660, H: 330,
    params: [
      { k: 'bv', label: 'browsers: VUs', type: 'range', v: 10, min: 1, max: 50 },
      { k: 'bd', label: 'browsers: duration (s)', type: 'range', v: 40, min: 5, max: 60 },
      { k: 'rv', label: 'rush: VUs', type: 'range', v: 25, min: 1, max: 50 },
      { k: 'rs', label: 'rush: startTime (s)', type: 'range', v: 15, min: 0, max: 50 },
      { k: 'rd', label: 'rush: duration (s)', type: 'range', v: 10, min: 5, max: 40 },
      { k: 'gs', label: 'gracefulStop (s)', type: 'range', v: 30, min: 0, max: 30 }
    ],
    tips: [{ t: 'Play it: the rush lands on top of the steady crowd.', play: true }, { t: 'Move the rush after browsers ends: the peak drops.', set: { rs: 40 }, play: true }],
    frames(p) {
      const bEnd = p.bd, rEnd = p.rs + p.rd, end = Math.max(bEnd, rEnd), plan = end + p.gs;
      const overlap = p.rs < bEnd && rEnd > 0, peak = overlap ? p.bv + p.rv : Math.max(p.bv, p.rv);
      return [
        { k: 0, end, plan, peak, say: `At 0 s browsers starts ${p.bv} VUs and keeps them looping for ${p.bd} s.` },
        { k: 1, end, plan, peak, say: `At ${p.rs} s rush starts ${p.rv} more VUs for ${p.rd} s, until ${rEnd} s.${overlap ? ` Both run together for a while, so k6 needs ${p.bv + p.rv} VUs at the peak.` : ' The two never overlap.'}` },
        { k: 2, end, plan, peak, fin: true, say: `The work ends at ${end} s. k6 plans up to ${plan} s (the last end plus gracefulStop ${p.gs} s) so running iterations can finish. The start header prints this as max duration (incl. graceful stop).` }
      ];
    },
    paint(z, f) {
      const c = z.col, g = z.g, p = z.p, X0 = 110, W = z.W - X0 - 24, T = Math.max(1, f.plan), X = t => X0 + t / T * W;
      const row = (y, name, s, d, v, col, on) => {
        D.text(g, name, X0 - 10, y + 22, { a: 'right', s: 12.5, b: true, c: c.ink });
        if (!on) return;
        MLZ.rr(g, X(s), y + 6, Math.max(3, X(s + d) - X(s)), 30, 6, { fill: col });
        MLZ.rr(g, X(s + d), y + 6, Math.max(0, X(s + d + p.gs) - X(s + d)), 30, 6, { fill: CYP.tint(z, 'orange', 0.25) });
        D.text(g, `${v} VUs`, X(s) + 6, y + 25, { s: 11.5, b: true, c: '#fff' });
      };
      for (let t = 0; t <= T; t += T > 60 ? 20 : 10) { D.line(g, X(t), 20, X(t), 128, c.ink2, 0.5, [2, 4]); D.text(g, `${t}s`, X(t), 142, { a: 'center', s: 10.5, c: c.ink2 }); }
      row(20, 'browsers', 0, p.bd, p.bv, c.cv, true);
      row(72, 'rush', p.rs, p.rd, p.rv, c.orange, f.k >= 1);
      D.text(g, 'light part: gracefulStop window', X0, 162, { s: 11, c: c.ink2 });
      if (f.k >= 1) {
        const H = 70, y0 = 250, mx = Math.max(1, p.bv + p.rv);
        D.text(g, 'VUs', X0 - 10, y0 - H / 2, { a: 'right', s: 11.5, c: c.ink2 });
        g.save(); g.strokeStyle = c.purple; g.lineWidth = 2.4; g.beginPath();
        const ts = [0, p.rs, p.bd, p.rs + p.rd].filter(t => t <= f.end).sort((a, b) => a - b);
        let first = true;
        const at = t => (t < p.bd ? p.bv : 0) + (t >= p.rs && t < p.rs + p.rd ? p.rv : 0);
        ts.forEach(t => { const y1 = y0 - at(t - 0.001) / mx * H, y2 = y0 - at(t) / mx * H; if (first) { g.moveTo(X(t), y2); first = false; } else { g.lineTo(X(t), y1); g.lineTo(X(t), y2); } });
        g.lineTo(X(f.end), y0); g.stroke(); g.restore();
        D.line(g, X0, y0, X(T), y0, c.ink2, 1);
      }
      if (f.fin) panel(z, 16, 268, z.W - 32, 52, `peak ${f.peak} VUs, planned up to ${f.plan} s`, `work ends at ${f.end} s, plus gracefulStop ${p.gs} s`, 'purple');
    }
  });
})();

/* =====================================================================================================
   Load modelling 8.2  Fixed or random think time: waves of requests or a smooth stream
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { panel } = K6Z;
  trace('k6think', {
    title: 'Fixed or random think time',
    sub: 'Each row is one VU and each dot is a request. With a fixed pause all VUs start together and stay in step, so the server gets waves. With a random pause they drift apart. The bars below count requests in each half second.',
    W: 660, H: 340,
    params: [
      { k: 'vus', label: 'VUs', type: 'range', v: 8, min: 2, max: 12 },
      { k: 'th', label: 'Average think time (s)', type: 'range', v: 1, min: 0.4, max: 2, step: 0.2 },
      { k: 'sp', label: 'Randomness (± percent)', type: 'range', v: 50, min: 0, max: 90, step: 10 }
    ],
    tips: [{ t: 'Play it: fixed pauses first, then random ones.', play: true }, { t: 'Set randomness to 0: the waves never break up.', set: { sp: 0 }, play: true }],
    frames(p) {
      const T = 10, rt = 0.1;
      let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
      const run = spread => {
        const dots = [];
        for (let v = 0; v < p.vus; v++) {
          let t = 0;
          while (t < T) { dots.push([v, t]); t += rt + p.th * (1 + (spread ? (rnd() * 2 - 1) * p.sp / 100 : 0)); }
        }
        const bins = Array(T * 2).fill(0); dots.forEach(([, t]) => { bins[Math.floor(t * 2)]++; });
        return { dots, bins, peak: Math.max(...bins.slice(8)) };
      };
      const a = run(false), b = run(true);
      return [
        { k: 0, r: a, lab: 'fixed', say: `Fixed pause of ${p.th} s. All ${p.vus} VUs fire at the same moments, so even after 4 seconds the busiest half second gets ${a.peak} requests while others get almost none.` },
        { k: 1, r: b, lab: 'random', fin: true, a, say: `Random pause of ${p.th} s ± ${p.sp} percent. After a few rounds the VUs drift apart. After 4 seconds the busiest half second has ${b.peak} requests instead of ${a.peak}, and the stream is smoother, closer to real people.` }
      ];
    },
    paint(z, f) {
      const c = z.col, g = z.g, p = z.p, X0 = 60, W = z.W - X0 - 24, X = t => X0 + t / 10 * W, rowH = Math.min(14, 150 / p.vus);
      D.text(g, f.lab === 'fixed' ? 'fixed think time' : 'random think time', X0, 16, { s: 12.5, b: true, c: c.ink });
      for (let v = 0; v < p.vus; v++) D.text(g, `VU ${v + 1}`, X0 - 8, 32 + v * rowH + rowH / 2 + 4, { a: 'right', s: 10, c: c.ink2 });
      f.r.dots.forEach(([v, t]) => { g.beginPath(); g.fillStyle = f.lab === 'fixed' ? c.orange : c.cv; g.arc(X(t), 32 + v * rowH + rowH / 2, 3.2, 0, 7); g.fill(); });
      const y0 = 262, H = 60, mx = Math.max(1, f.r.peak, f.a ? f.a.peak : 0);
      f.r.bins.forEach((n, i) => { const h = n / mx * H; MLZ.rr(g, X(i / 2) + 1, y0 - h, X(0.5) - X(0) - 2, h, 2, { fill: CYP.tint(z, f.lab === 'fixed' ? 'orange' : 'purple', 0.6) }); });
      D.line(g, X0, y0, X(10), y0, c.ink2, 1);
      D.text(g, '0 s', X0, y0 + 14, { a: 'center', s: 10.5, c: c.ink2 }); D.text(g, '10 s', X(10), y0 + 14, { a: 'center', s: 10.5, c: c.ink2 });
      if (f.fin) panel(z, 16, 284, z.W - 32, 50, `busiest half second after 4 s: ${f.r.peak} instead of ${f.a.peak}`, 'random pauses spread the same number of requests more evenly', 'purple');
    }
  });
})();

/* =====================================================================================================
   Protocols 9.1  A WebSocket session step by step: connect, open, messages both ways, close, metrics
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { panel } = K6Z;
  const box = (z, x, y, w, h, t, col) => { MLZ.rr(z.g, x, y, w, h, 8, { fill: CYP.tint(z, col, 0.2), stroke: z.col.line, w: 1 }); D.text(z.g, t, x + w / 2, y + h / 2 + 4, { a: 'center', s: 12, b: true, c: z.col.ink }); };
  trace('k6ws', {
    title: 'One WebSocket session, message by message',
    sub: 'A VU opens one connection and keeps it. Messages can travel both ways at any time, unlike HTTP where every answer needs a question. Type a message and pick how many to send, then play.',
    W: 660, H: 340,
    params: [
      { k: 'msg', label: 'Message the VU sends', type: 'text', v: 'one masala dosa please' },
      { k: 'n', label: 'Messages to send', type: 'range', v: 2, min: 1, max: 4 },
      { k: 'others', label: 'Other people in the chat', type: 'range', v: 1, min: 0, max: 3 }
    ],
    tips: [{ t: 'Play it and count the arrows.', play: true }, { t: 'Add more people: the VU also receives their messages.', set: { others: 3 }, play: true }],
    frames(p) {
      const ev = [{ d: 'up', t: 'HTTP GET /ws/chat, Upgrade: websocket', say: 'The VU starts with a normal HTTP request asking to upgrade the connection. The time until the server agrees is ws_connecting.' },
        { d: 'down', t: '101 Switching Protocols', say: 'The server answers 101. From now on the same TCP connection carries WebSocket frames. onopen runs in the script.' },
        { d: 'down', t: 'Welcome to the Bytes Cafe chat', say: 'The server can talk first. The welcome message arrives and onmessage runs. ws_msgs_received goes up by 1.' }];
      for (let i = 0; i < p.n; i++) {
        ev.push({ d: 'up', t: `${p.msg}${p.n > 1 ? ' #' + (i + 1) : ''}`, say: `The VU calls ws.send() and the message goes up the open connection.` });
        ev.push({ d: 'down', t: `guest: ${p.msg}${p.n > 1 ? ' #' + (i + 1) : ''}`, say: 'The chat sends every message to everyone, including the sender, so the VU receives its own message back.' });
      }
      if (p.others) ev.push({ d: 'down', t: `${p.others} message${p.others > 1 ? 's' : ''} from other people`, say: `Other people in the room also write. The VU did not ask for these, but receives ${p.others} more. This is why WebSocket tests count messages, not requests.` });
      ev.push({ d: 'up', t: 'close', say: 'The script calls ws.close(). onclose runs. The time from connect to close is ws_session_duration.' });
      const sent = p.n, recv = 1 + p.n + p.others;
      return ev.map((e, i) => ({ k: i, ev, sent, recv, fin: i === ev.length - 1, say: e.say }));
    },
    paint(z, f) {
      const c = z.col, g = z.g, ev = f.ev, top = 52, gap = Math.min(24, 200 / ev.length), L = 120, R = z.W - 120;
      box(z, 20, 10, 140, 32, 'k6 VU', 'purple'); box(z, z.W - 160, 10, 140, 32, 'Bytes Cafe chat', 'orange');
      D.line(g, 90, 42, 90, top + ev.length * gap, c.ink2, 1, [3, 3]); D.line(g, z.W - 90, 42, z.W - 90, top + ev.length * gap, c.ink2, 1, [3, 3]);
      ev.slice(0, f.k + 1).forEach((e, i) => {
        const y = top + i * gap + 8, up = e.d === 'up', x1 = up ? 90 : z.W - 90, x2 = up ? z.W - 90 : 90;
        D.line(g, x1, y, x2, y, up ? c.cv : c.orange, i === f.k ? 2.4 : 1.4);
        g.beginPath(); g.fillStyle = up ? c.cv : c.orange; const s = up ? -1 : 1; g.moveTo(x2, y); g.lineTo(x2 + s * 8, y - 4); g.lineTo(x2 + s * 8, y + 4); g.fill();
        D.text(g, e.t.length > 44 ? e.t.slice(0, 43) + '…' : e.t, z.W / 2, y - 3, { a: 'center', s: 11, c: c.ink });
      });
      if (f.fin) panel(z, 16, 276, z.W - 32, 56, `1 session, ${f.sent} sent by the script, ${f.recv} received`, 'k6 records ws_sessions, ws_msgs_sent and ws_msgs_received as Counters, and ws_connecting and ws_session_duration as Trends', 'purple');
    }
  });
})();

/* =====================================================================================================
   Protocols 9.2  A gRPC call: load the .proto, connect, invoke, read the status
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { panel } = K6Z;
  const MENU = { 1: ['Masala Dosa', 120, true], 2: ['Paneer Wrap', 150, true], 3: ['Chicken Biryani', 220, false], 4: ['Veg Thali', 180, true], 5: ['Filter Coffee', 40, true], 6: ['Mango Lassi', 70, true] };
  trace('k6grpc', {
    title: 'Follow one gRPC call',
    sub: 'gRPC sends small binary messages described by a .proto file. Pick the item id to ask for and play the four steps a k6 gRPC script goes through.',
    W: 660, H: 320,
    params: [{ k: 'id', label: 'Item id to ask for (1 to 6 exist)', type: 'range', v: 3, min: 1, max: 9 }],
    tips: [{ t: 'Ask for item 3.', set: { id: 3 }, play: true }, { t: 'Ask for item 9, which does not exist.', set: { id: 9 }, play: true }],
    frames(p) {
      const it = MENU[p.id];
      const steps = [
        ['client.load()', 'init code', 'In init code, client.load([\'.\'], \'cafe.proto\') reads the contract: the Kitchen service and its GetItem method. It runs once per VU, before the test.'],
        ['client.connect()', 'localhost:3334', 'In the iteration, connect opens an HTTP/2 connection. plaintext: true means no TLS, fine for a local practice server.'],
        ['client.invoke()', `GetItem {id: ${p.id}}`, `invoke('cafe.Kitchen/GetItem', { id: ${p.id} }) turns the object into protobuf bytes and sends them. The time to the answer is grpc_req_duration.`],
        [it ? 'StatusOK' : 'StatusNotFound', it ? `${it[0]}, Rs ${it[1]}` : 'no such item', it ? `The answer comes back as res.message with name, price and veg. res.status is grpc.StatusOK (0), so the check passes.` : 'gRPC does not use HTTP status codes like 404. res.status is grpc.StatusNotFound (5) and res.error.message says no such item. A check on StatusOK fails.']];
      return steps.map((s, i) => ({ k: i, steps, ok: !!it, fin: i === 3, say: s[2] }));
    },
    paint(z, f) {
      const c = z.col, g = z.g, w = 140, gap = (z.W - 32 - 4 * w) / 3;
      f.steps.forEach((s, i) => {
        const x = 16 + i * (w + gap), on = i <= f.k, col = i === 3 ? (f.ok ? 'green' : 'red') : 'purple';
        MLZ.rr(g, x, 60, w, 90, 10, { fill: on ? CYP.tint(z, col, 0.22) : c.surf, stroke: c.line, w: 1.2 });
        D.text(g, `${i + 1}`, x + 12, 80, { s: 12, b: true, c: c.ink2 });
        D.text(g, s[0], x + w / 2, 104, { a: 'center', s: 12.5, b: true, c: on ? c.ink : c.ink2, mono: true });
        D.text(g, s[1].length > 20 ? s[1].slice(0, 19) + '…' : s[1], x + w / 2, 128, { a: 'center', s: 11, c: c.ink2 });
        if (i < 3) D.line(g, x + w + 4, 105, x + w + gap - 4, 105, on && i < f.k ? c.cv : c.line, 2);
      });
      D.text(g, 'init code', 16 + w / 2, 44, { a: 'center', s: 11, c: c.ink2 });
      D.text(g, 'every iteration', 16 + w + gap + (2 * w + 2 * gap + w) / 2 - w / 2, 44, { a: 'center', s: 11, c: c.ink2 });
      if (f.fin) panel(z, 16, 190, z.W - 32, 70, f.ok ? 'check status OK: passed' : 'check status OK: failed', f.ok ? 'grpc_req_duration gets one sample. gRPC errors are in res.status, not in http_req_failed.' : 'The call still finished and was timed. Always check res.status, because a gRPC error is not an exception.', f.ok ? 'green' : 'red');
    }
  });
})();

/* =====================================================================================================
   Protocols 10.1  Web vitals on one page load, rated with the web.dev good and poor limits
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { panel } = K6Z;
  const LIM = { ttfb: [800, 1800], fcp: [1800, 3000], lcp: [2500, 4000], inp: [200, 500] };
  const rate = (k, v) => v <= LIM[k][0] ? 'good' : v <= LIM[k][1] ? 'needs improvement' : 'poor';
  const COL = { good: 'green', 'needs improvement': 'orange', poor: 'red' };
  trace('k6vitals', {
    title: 'What a browser VU measures on one page',
    sub: 'Set how slow the server is, how much the page must download and draw, and how long a click handler takes. The trace walks through one page load and rates each web vital with the limits published on web.dev.',
    W: 660, H: 330,
    params: [
      { k: 'srv', label: 'Server time to first byte (ms)', type: 'range', v: 300, min: 50, max: 2500, step: 50 },
      { k: 'res', label: 'Download and draw the first text (ms)', type: 'range', v: 400, min: 50, max: 2500, step: 50 },
      { k: 'big', label: 'Extra time for the largest image (ms)', type: 'range', v: 600, min: 0, max: 3000, step: 50 },
      { k: 'js', label: 'Click handler work (ms)', type: 'range', v: 80, min: 10, max: 800, step: 10 }
    ],
    tips: [{ t: 'A healthy page.', set: { srv: 300, res: 400, big: 600, js: 80 }, play: true }, { t: 'A slow server makes every number worse.', set: { srv: 2000 }, play: true }, { t: 'Heavy JavaScript hurts only INP.', set: { srv: 300, js: 600 }, play: true }],
    frames(p) {
      const ttfb = p.srv, fcp = ttfb + p.res, lcp = fcp + p.big, inp = p.js + 16;
      const V = { ttfb, fcp, lcp, inp };
      return [
        { k: 0, V, say: `page.goto() starts. The first byte arrives after ${ttfb} ms: browser_web_vital_ttfb, rated ${rate('ttfb', ttfb)}.` },
        { k: 1, V, say: `The first text appears at ${fcp} ms: browser_web_vital_fcp, rated ${rate('fcp', fcp)}.` },
        { k: 2, V, say: `The largest element, here the menu photo, appears at ${lcp} ms: browser_web_vital_lcp, rated ${rate('lcp', lcp)}. Google suggests judging the 75th percentile, so a threshold looks like p(75)<2500.` },
        { k: 3, V, fin: true, say: `The VU clicks a button. The next frame is painted after about ${inp} ms: browser_web_vital_inp, rated ${rate('inp', inp)}. INP needs a real interaction, so a script that never clicks reports none.` }
      ];
    },
    paint(z, f) {
      const c = z.col, g = z.g, V = f.V, T = Math.max(V.lcp, 4000) * 1.05, X0 = 30, W = z.W - 60, X = t => X0 + t / T * W;
      D.line(g, X0, 110, X0 + W, 110, c.ink2, 1.5);
      for (let t = 0; t <= T; t += 1000) { D.line(g, X(t), 106, X(t), 114, c.ink2, 1); D.text(g, `${t / 1000}s`, X(t), 128, { a: 'center', s: 10.5, c: c.ink2 }); }
      const marks = [['ttfb', 'TTFB', V.ttfb, 70], ['fcp', 'FCP', V.fcp, 48], ['lcp', 'LCP', V.lcp, 26]];
      marks.slice(0, Math.min(3, f.k + 1)).forEach(([k, n, v, y]) => {
        const col = c[COL[rate(k, v)]] || c.cv;
        D.line(g, X(v), y + 6, X(v), 110, col, 2); g.beginPath(); g.fillStyle = col; g.arc(X(v), 110, 5, 0, 7); g.fill();
        D.text(g, `${n} ${v} ms`, X(v), y, { a: X(v) > z.W - 90 ? 'right' : 'center', s: 11.5, b: true, c: col });
      });
      const rows = [['TTFB', 'ttfb', '≤ 800 ms'], ['FCP', 'fcp', '≤ 1.8 s'], ['LCP', 'lcp', '≤ 2.5 s'], ['INP', 'inp', '≤ 200 ms']];
      rows.forEach(([n, k, good], i) => {
        const on = i <= f.k, x = 16 + i * ((z.W - 32) / 4), w = (z.W - 32) / 4 - 8, r = rate(k, V[k]);
        MLZ.rr(g, x, 150, w, 70, 10, { fill: on ? CYP.tint(z, COL[r], 0.2) : c.surf, stroke: c.line, w: 1 });
        D.text(g, n, x + 10, 170, { s: 12.5, b: true, c: c.ink });
        D.text(g, on ? `${V[k]} ms` : '...', x + 10, 190, { s: 12, c: c.ink, mono: true });
        D.text(g, on ? r : `good ${good}`, x + 10, 210, { s: 10.5, c: c.ink2 });
      });
      if (f.fin) panel(z, 16, 236, z.W - 32, 76, 'CLS is the fifth vital', 'CLS counts unexpected layout jumps and has no unit. web.dev rates 0.1 or less as good. The cafe page reserves no space for late content, but nothing moves, so k6 reports 0.', 'purple');
    }
  });
})();

/* =====================================================================================================
   Results 11.2  Where the numbers go: one sample, many outputs
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { panel } = K6Z;
  const OUT = {
    summary: ['end of test summary', 'aggregated once at the end: avg, p(95), rates', 'always on, --summary-mode compact or full'],
    json: ['--out json=results.json', '{"metric":"http_req_duration","type":"Point","data":{"value":8.7,"tags":{...}}}', 'one JSON line per sample, every tag kept'],
    csv: ['--out csv=results.csv', 'http_req_duration,1796329625,8.736,...,GET,...,200,...', 'one CSV row per sample, easy for spreadsheets'],
    dashboard: ['K6_WEB_DASHBOARD=true', 'live charts on port 5665, HTML report with K6_WEB_DASHBOARD_EXPORT', 'built in, nothing to install'],
    prometheus: ['-o experimental-prometheus-rw', 'k6_http_req_duration_p99, pushed every 5 s', 'Trends are aggregated before sending'],
    cloud: ['k6 cloud run --local-execution', 'streamed to Grafana Cloud k6', 'test history, comparisons, sharing']
  };
  trace('k6pipe', {
    title: 'One request, many places to keep the result',
    sub: 'Every request makes samples: a metric name, a value, a time and tags. Pick an output and play to see what happens to one sample on its way out of k6.',
    W: 660, H: 320,
    params: [{ k: 'o', label: 'Output', type: 'select', v: 'json', opts: Object.keys(OUT).map(k => [k, k]) }, { k: 'ms', label: 'Response time of the sample (ms)', type: 'range', v: 9, min: 1, max: 900 }],
    tips: [{ t: 'JSON keeps every sample with its tags.', set: { o: 'json' }, play: true }, { t: 'Prometheus gets aggregated numbers.', set: { o: 'prometheus' }, play: true }],
    frames(p) {
      const o = OUT[p.o];
      return [
        { k: 0, o, say: `A VU calls http.get(). k6 creates samples, for example http_req_duration = ${p.ms} ms with tags method GET, status 200, url, scenario default.` },
        { k: 1, o, say: `Every sample goes to the metrics engine, which keeps running totals for the summary and checks thresholds.` },
        { k: 2, o, fin: true, say: `The ${p.o} output: ${o[2]}.` }
      ];
    },
    paint(z, f) {
      const c = z.col, g = z.g, b = (x, y, w, h, t, s, col, on) => { MLZ.rr(g, x, y, w, h, 10, { fill: on ? CYP.tint(z, col, 0.22) : c.surf, stroke: c.line, w: 1.2 }); D.text(g, t, x + w / 2, y + 24, { a: 'center', s: 12.5, b: true, c: c.ink }); if (s) MLZ.wrap(g, s, x + 10, y + 44, w - 20, { s: 11, c: c.ink2 }); };
      b(16, 30, 160, 90, 'VU request', `http_req_duration ${z.p.ms} ms + tags`, 'purple', true);
      b(250, 30, 160, 90, 'metrics engine', 'totals, thresholds', 'purple', f.k >= 1);
      b(484, 30, 160, 90, z.p.o, f.o[0], 'orange', f.k >= 2);
      D.line(g, 178, 75, 248, 75, f.k >= 1 ? c.cv : c.line, 2); D.line(g, 412, 75, 482, 75, f.k >= 2 ? c.cv : c.line, 2);
      if (f.fin) panel(z, 16, 150, z.W - 32, 110, 'what it looks like', f.o[1], 'orange');
    }
  });
})();

/* =====================================================================================================
   Results 12.2  Splitting one test over several machines with execution segments
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { panel } = K6Z;
  trace('k6dist', {
    title: 'Split one test across several machines',
    sub: 'One machine can only run so many VUs. The k6 Operator, or execution segments by hand, give each runner a slice of the same test. Pick the total VUs and the number of runners.',
    W: 660, H: 300,
    params: [{ k: 'vus', label: 'Total VUs', type: 'range', v: 1000, min: 100, max: 5000, step: 100 }, { k: 'n', label: 'Runners (parallelism)', type: 'range', v: 4, min: 1, max: 8 }],
    tips: [{ t: 'Four runners share 1,000 VUs.', set: { vus: 1000, n: 4 }, play: true }, { t: 'Three runners: the slices are thirds.', set: { vus: 1000, n: 3 }, play: true }],
    frames(p) {
      const seg = [...Array(p.n)].map((_, i) => ({ from: i, to: i + 1, vus: Math.floor(p.vus * (i + 1) / p.n) - Math.floor(p.vus * i / p.n) }));
      return [
        { k: 0, seg, say: `One test asks for ${p.vus} VUs. With parallelism ${p.n}, the work is cut into ${p.n} equal segments.` },
        { k: 1, seg, say: `Each runner gets its own --execution-segment, for example ${p.n > 1 ? `0:1/${p.n}` : '0:1'} for the first, and runs only that slice. The k6 Operator sets these for you.` },
        { k: 2, seg, fin: true, say: `Runners get ${seg.map(s => s.vus).join(', ')} VUs. Together they make ${p.vus}. Each runner prints its own summary, so collect the results in one place such as Prometheus or Grafana Cloud k6.` }
      ];
    },
    paint(z, f) {
      const c = z.col, g = z.g, n = f.seg.length, W = z.W - 32, w = W / n;
      MLZ.rr(g, 16, 20, W, 40, 8, { fill: CYP.tint(z, 'purple', 0.2), stroke: c.line, w: 1 });
      D.text(g, `one test: ${z.p.vus} VUs`, z.W / 2, 45, { a: 'center', s: 13, b: true, c: c.ink });
      if (f.k >= 1) f.seg.forEach((s, i) => {
        const x = 16 + i * w;
        D.line(g, x + w / 2, 62, x + w / 2, 92, c.cv, 1.6);
        MLZ.rr(g, x + 4, 94, w - 8, 80, 8, { fill: CYP.tint(z, 'orange', 0.22), stroke: c.line, w: 1 });
        D.text(g, `runner ${i + 1}`, x + w / 2, 116, { a: 'center', s: 12, b: true, c: c.ink });
        const fm = v => v === 0 ? '0' : v === n ? '1' : `${v}/${n}`;
        D.text(g, `${fm(s.from)}:${fm(s.to)}`, x + w / 2, 138, { a: 'center', s: 11, c: c.ink2, mono: true });
        if (f.k >= 2) D.text(g, `${s.vus} VUs`, x + w / 2, 160, { a: 'center', s: 12, b: true, c: c.ink });
      });
      if (f.fin) panel(z, 16, 196, z.W - 32, 80, 'send every runner’s metrics to one store', 'each runner prints its own summary, so a shared output such as Prometheus, or Grafana Cloud k6, gives the whole picture', 'purple');
    }
  });
})();

/* =====================================================================================================
   Automation 13.1  A CI pipeline with a k6 quality gate
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { stages, panel } = K6Z;
  const names = ['commit', 'build', 'deploy\nto staging', 'k6 smoke\ntest', 'gate', 'release'];
  trace('k6ci', {
    title: 'A pipeline with a k6 quality gate',
    sub: 'Every change goes through the same steps. The k6 step measures the new version, the thresholds decide, and the exit code tells the pipeline to go on or stop. Change what the test measures and the limits.',
    W: 660, H: 330,
    params: [
      { k: 'p95', label: 'Measured p(95) in ms', type: 'range', v: 180, min: 50, max: 900, step: 10 },
      { k: 'lim', label: 'Threshold p(95) < ms', type: 'range', v: 300, min: 100, max: 800, step: 50 },
      { k: 'err', label: 'Measured errors in %', type: 'range', v: 0, min: 0, max: 10, step: 0.5 }
    ],
    tips: [
      { t: 'A healthy change passes the gate.', set: { p95: 180, lim: 300, err: 0 }, play: true },
      { t: 'A slow change is stopped with exit code 99.', set: { p95: 640, lim: 300, err: 0 }, play: true },
      { t: 'Fast but failing requests are stopped too.', set: { p95: 150, lim: 300, err: 4 }, play: true }
    ],
    frames(p) {
      const tOk = p.p95 < p.lim, eOk = p.err < 1, ok = tOk && eOk, code = ok ? 0 : 99;
      const f = (k, st, say, extra = {}) => ({ k, st, ok, tOk, eOk, code, say, ...extra });
      return [
        f(0, ['cur'], 'A developer pushes a change. The CI tool starts the pipeline by itself.'),
        f(1, ['ok', 'cur'], 'The code is built and the unit tests run, as usual.'),
        f(2, ['ok', 'ok', 'cur'], 'The new version is deployed to a staging environment that looks like production.'),
        f(3, ['ok', 'ok', 'ok', 'cur'], `k6 runs a short smoke test against staging. It measures p(95) = ${p.p95} ms and ${p.err} percent errors.`),
        f(4, ['ok', 'ok', 'ok', 'ok', ok ? 'ok' : 'bad'], `The thresholds decide. p(95)<${p.lim} ${tOk ? 'passes' : 'fails'} and rate<0.01 for errors ${eOk ? 'passes' : 'fails'}. k6 exits with code ${code}.`),
        f(5, ['ok', 'ok', 'ok', 'ok', ok ? 'ok' : 'bad', ok ? 'ok' : 'off'], ok ? 'Exit code 0 means the step is green, so the change moves on to release.' : 'Exit code 99 means the step is red. The pipeline stops, nothing is released, and the HTML report is kept as an artifact to find out why.', { fin: true })
      ];
    },
    paint(z, f) {
      const c = z.col;
      stages(z, names, 24, f.st, { h: 60 });
      if (f.k >= 3) {
        panel(z, 16, 104, 300, 92, 'what k6 measured', '', 'purple');
        D.text(z.g, `p(95) = ${z.p.p95} ms`, 26, 150, { s: 13, c: c.ink, mono: true });
        D.text(z.g, `errors = ${z.p.err} %`, 26, 176, { s: 13, c: c.ink, mono: true });
      }
      if (f.k >= 4) {
        const row = (y, txt, good) => {
          D.text(z.g, good ? '✓' : '✗', 344, y, { s: 15, b: true, c: good ? c.green : c.red });
          D.text(z.g, txt, 364, y, { s: 12.5, c: c.ink, mono: true });
        };
        MLZ.rr(z.g, 330, 104, z.W - 346, 92, 10, { fill: c.surf, stroke: c.line, w: 1.2 });
        D.text(z.g, 'thresholds', 344, 124, { s: 12.5, b: true, c: c.ink });
        row(150, `p(95)<${z.p.lim}`, f.tOk);
        row(176, 'http_req_failed rate<0.01', f.eOk);
      }
      if (f.fin) {
        panel(z, 16, 214, z.W - 32, 92, f.ok ? 'exit code 0: green, release goes on' : 'exit code 99: red, the pipeline stops',
          f.ok ? 'The same small test runs on every change, so a slowdown is caught the day it is written.' : 'Nobody had to read the summary. The non zero exit code alone failed the CI step. Open the report artifact to see which request got slow.', f.ok ? 'green' : 'red');
      }
    }
  });
})();

/* =====================================================================================================
   Automation 13.2  From a symptom to the broken layer
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { stages, panel } = K6Z;
  const S = {
    refused: ['connect: connection refused', 0, 'Status 0 and error_code 1212. The request never reached the app.', 'Check BASE_URL, the port, and that the service is up. Not an app bug.'],
    timeout: ['context deadline exceeded', 2, 'error_code 1050. The server did not answer in time.', 'Look at server CPU, database and queues. Set the timeout param on purpose.'],
    auth: ['every check fails with 401', 1, '--http-debug shows the Authorization header is missing or wrong.', 'Correlate the token from the login answer and send it as Bearer.'],
    nulljson: ['the body is null, can\'t transform to JSON', 1, 'res.json() was called on a failed request.', 'Check res.status before you read the body.'],
    files: ['socket: too many open files', 3, 'The load generator ran out of file descriptors.', 'Raise ulimit and check generator CPU stays under 80 percent.'],
    vus: ['Insufficient VUs, reached N active VUs', 3, 'An arrival rate executor had no free VU.', 'Raise preAllocatedVUs or maxVUs, or the server is too slow.'],
    syntax: ['SyntaxError, exit code 107', 1, 'The script itself is broken, no VU started.', 'Open the file and line number from the message.']
  };
  const L = ['network\nand DNS', 'your\nscript', 'the app\nand database', 'the load\ngenerator'];
  trace('k6debug', {
    title: 'From a symptom to the broken layer',
    sub: 'A failing test can break in four places. Pick a message you saw, then step through how to find the layer and what to try first.',
    W: 660, H: 320,
    params: [{ k: 's', label: 'What you see', type: 'select', v: 'refused', opts: Object.entries(S).map(([k, v]) => [k, v[0]]) }],
    tips: [{ t: 'A refused connection is not an app bug.', set: { s: 'refused' }, play: true }, { t: 'Too many open files is the generator, not the server.', set: { s: 'files' }, play: true }],
    frames(p) {
      const [msg, layer, clue, fix] = S[p.s];
      const st = i => L.map((_, j) => j === i ? 'bad' : 'ok');
      return [
        { k: 0, st: ['', '', '', ''], msg, say: `The log says: ${msg}. First, shrink the run to 1 VU and 1 iteration, so this is the only thing on the screen.` },
        { k: 1, st: ['cur', 'cur', 'cur', 'cur'], msg, say: 'It can come from four places: the network, your script, the app with its database, or the machine running k6.' },
        { k: 2, st: st(layer), msg, clue, say: `The clue: ${clue}` },
        { k: 3, st: st(layer), msg, clue, fix, fin: true, say: `So the broken layer is ${L[layer].replace('\n', ' ')}. First fix to try: ${fix}` }
      ];
    },
    paint(z, f) {
      const c = z.col;
      MLZ.rr(z.g, 16, 16, z.W - 32, 36, 8, { fill: CYP.tint(z, 'red', 0.14), stroke: c.line, w: 1 });
      D.text(z.g, f.msg, 28, 39, { s: 12.5, mono: true, c: c.ink });
      if (f.k >= 1) stages(z, L, 72, f.st, { h: 60, noArrow: true });
      if (f.clue) panel(z, 16, 150, z.W - 32, 64, 'the clue', f.clue, 'orange');
      if (f.fix) panel(z, 16, 228, z.W - 32, 70, 'first fix to try', f.fix, 'green');
    }
  });
})();

/* =====================================================================================================
   Pro 14.1  The knee: throughput stops growing and waiting time shoots up
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { panel } = K6Z;
  /* Erlang C queue (random arrivals, c workers, service time s seconds). Returns the average time in the system,
     or null when arrivals pass capacity and the queue grows without end. */
  function wait(lam, c, s) {
    const a = lam * s, rho = a / c;
    if (rho >= 1) return null;
    let sum = 0, term = 1;
    for (let k = 0; k < c; k++) { if (k) term *= a / k; sum += term; }
    const top = term * a / c / (1 - rho);
    const pw = top / (sum + top);
    return s + pw * s / (c * (1 - rho));
  }
  trace('k6knee', {
    title: 'Where the knee comes from',
    sub: 'A system with a few workers, each taking the same time per request. Raise the load and watch throughput hit a ceiling while waiting time shoots up. This uses a standard queue model with random arrivals.',
    W: 660, H: 340,
    params: [
      { k: 'c', label: 'Workers (cooks, threads)', type: 'range', v: 6, min: 1, max: 16 },
      { k: 's', label: 'Time per request in ms', type: 'range', v: 60, min: 20, max: 200, step: 10 },
      { k: 'lam', label: 'Your load, requests per second', type: 'range', v: 80, min: 5, max: 400, step: 5 }
    ],
    tips: [{ t: 'The Bytes Cafe kitchen: 6 cooks, 60 ms per dish.', set: { c: 6, s: 60, lam: 80 }, play: true }, { t: 'Add two cooks and the knee moves right.', set: { c: 8, s: 60, lam: 80 }, play: true }, { t: 'Or make each dish faster.', set: { c: 6, s: 40, lam: 80 }, play: true }],
    frames(p) {
      const s = p.s / 1000, C = p.c / s, w = wait(p.lam, p.c, s);
      let knee = C; for (let i = 1; i < 1000; i++) { const l = C * i / 1000, v = wait(l, p.c, s); if (v === null || v >= 2 * s) { knee = l; break; } }
      const here = w === null ? `above the ceiling, so the queue grows every second and waiting time keeps rising` : `average time ${Math.round(w * 1000)} ms, ${(w / s).toFixed(1)} times the work itself`;
      return [
        { k: 0, C, knee, w, say: `${p.c} workers at ${p.s} ms each can finish at most ${p.c} ÷ ${s} = ${Math.round(C)} requests per second. That is the ceiling.` },
        { k: 1, C, knee, w, say: 'The blue line is throughput. It follows the load exactly, until it reaches the ceiling, then it stays flat however much more you send.' },
        { k: 2, C, knee, w, say: 'The orange line is average time per request. It stays close to the work time at low load, then bends sharply up as workers get busy and requests wait.' },
        { k: 3, C, knee, w, say: `Call the knee the point where waiting time equals the work time itself. Here that is about ${Math.round(knee)} per second, with workers ${Math.round(knee / C * 100)} percent busy. Plan normal traffic below it.` },
        { k: 4, C, knee, w, fin: true, say: `At your load of ${p.lam} per second: ${here}.` }
      ];
    },
    paint(z, f) {
      const c = z.col, g = z.g, p = z.p, s = p.s / 1000;
      const x0 = 56, y0 = 24, W = z.W - 80, H = 200, maxL = Math.ceil(f.C * 1.6 / 10) * 10, maxW = 10 * s;
      const X = l => x0 + l / maxL * W, Yt = t => y0 + H - t / maxL * H, Yw = v => y0 + H - Math.min(v, maxW) / maxW * H;
      D.line(g, x0, y0 + H, x0 + W, y0 + H, c.line, 1.2); D.line(g, x0, y0, x0, y0 + H, c.line, 1.2);
      D.text(g, 'load sent, requests per second', x0 + W / 2, y0 + H + 30, { a: 'center', s: 11.5, c: c.ink2 });
      [0, 0.25, 0.5, 0.75, 1].forEach(q => D.text(g, String(Math.round(q * maxL)), X(q * maxL), y0 + H + 14, { a: 'center', s: 10.5, c: c.ink2 }));
      if (f.k >= 0) { D.line(g, x0, Yt(f.C), x0 + W, Yt(f.C), c.red, 1.3, [5, 4]); D.text(g, `ceiling ${Math.round(f.C)}/s`, x0 + 6, Yt(f.C) - 6, { s: 11.5, b: true, c: c.red }); }
      if (f.k >= 1) {
        g.save(); g.strokeStyle = c.cv; g.lineWidth = 2.6; g.beginPath();
        g.moveTo(X(0), Yt(0)); g.lineTo(X(Math.min(f.C, maxL)), Yt(Math.min(f.C, maxL))); g.lineTo(X(maxL), Yt(Math.min(f.C, maxL))); g.stroke(); g.restore();
        D.text(g, 'throughput', X(maxL) - 4, Yt(f.C) + 16, { a: 'right', s: 11.5, b: true, c: c.cv });
      }
      if (f.k >= 2) {
        g.save(); g.strokeStyle = c.orange; g.lineWidth = 2.6; g.beginPath();
        let started = false;
        for (let i = 1; i <= 300; i++) {
          const l = maxL * i / 300, w = wait(l, p.c, s);
          const y = w === null ? y0 : Yw(w);
          started ? g.lineTo(X(l), y) : g.moveTo(X(l), y); started = true;
          if (w === null || w > maxW) break;
        }
        g.stroke(); g.restore();
        D.text(g, `average time (top of chart = ${Math.round(maxW * 1000)} ms)`, x0 + 8, y0 + 14, { s: 11.5, b: true, c: c.orange });
      }
      if (f.k >= 3) { D.line(g, X(f.knee), y0, X(f.knee), y0 + H, c.ink2, 1.2, [3, 3]); D.text(g, 'knee', X(f.knee) + 4, y0 + H - 8, { s: 11.5, b: true, c: c.ink }); }
      if (f.fin) {
        const lx = X(Math.min(p.lam, maxL)), off = p.lam > maxL;
        D.line(g, lx, y0, lx, y0 + H, c.ink, 1.8);
        D.text(g, 'you', lx + 4, y0 + H - 24, { s: 12, b: true, c: c.ink });
        const ok = f.w !== null && p.lam <= f.knee;
        panel(z, 16, 276, z.W - 32, 50, ok ? 'comfortable: below the knee' : f.w === null ? 'over the ceiling: requests pile up' : 'past the knee: small changes in load make big changes in time', '', ok ? 'green' : 'red');
      }
    }
  });
})();

/* =====================================================================================================
   Pro 14.2  One journey, many workloads: how a tidy project puts a test together
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { panel } = K6Z;
  const P = {
    smoke: ['shared-iterations, 1 VU, 3 iterations', 'in CI on every change'],
    average: ['ramping-vus to 5 VUs, hold, ramp down', 'at night on staging'],
    stress: ['ramping-vus to 20 VUs, hold, ramp down', 'before a release']
  };
  trace('k6proj', {
    title: 'One journey, many workloads',
    sub: 'A tidy project keeps four ideas in four places. A test file only puts them together. Pick a profile, as you would with -e PROFILE, and step through what k6 builds.',
    W: 660, H: 320,
    params: [{ k: 'pr', label: 'PROFILE', type: 'select', v: 'smoke', opts: Object.keys(P).map(k => [k, k]) }],
    tips: [{ t: 'The smoke profile for CI.', set: { pr: 'smoke' }, play: true }, { t: 'Same journey, stress profile.', set: { pr: 'stress' }, play: true }],
    frames(p) {
      const [wl, when] = P[p.pr];
      return [
        { k: 0, say: 'The project has four parts: journeys in lib/cafe.js, workloads and goals in lib/workloads.js, data in data/users.json, and small test files.' },
        { k: 1, say: 'tests/order.js imports the journey: log in, browse the menu, check who I am. It does not know how much load will run.' },
        { k: 2, wl, say: `PROFILE=${p.pr} picks the workload: ${wl}.` },
        { k: 3, wl, say: 'The same SLO thresholds apply to every profile, so results are always judged by the same goals.' },
        { k: 4, wl, when, fin: true, say: `The result is one test, run ${when}. To add a spike test you add one entry to workloads.js, and every journey can use it.` }
      ];
    },
    paint(z, f) {
      const c = z.col, g = z.g;
      const box = (x, y, w, h, t, sub, on, col) => {
        MLZ.rr(g, x, y, w, h, 10, { fill: on ? CYP.tint(z, col, 0.25) : c.surf, stroke: on ? c.cv : c.line, w: on ? 2 : 1.2 });
        D.text(g, t, x + 10, y + 20, { s: 12.5, b: true, mono: true, c: c.ink });
        if (sub) MLZ.wrap(g, sub, x + 10, y + 38, w - 20, { s: 11.5, c: c.ink2 });
      };
      const W = (z.W - 48) / 3;
      box(16, 16, W, 84, 'lib/cafe.js', 'login, browseMenu, whoAmI', f.k >= 1, 'purple');
      box(24 + W, 16, W, 84, 'lib/workloads.js', f.wl ? f.wl : 'smoke, average, stress', f.k >= 2, 'orange');
      box(32 + 2 * W, 16, W, 84, 'data/users.json', 'asha, ravi, meera', f.k >= 1, 'green');
      const tx = 16, ty = 150, tw = z.W - 32;
      if (f.k >= 1) {
        [16 + W / 2, 24 + W * 1.5, 32 + W * 2.5].forEach((x, i) => { if (i !== 1 || f.k >= 2) D.arrow(g, x, 102, x, ty - 4, c.line, 1.4); });
        box(tx, ty, tw, 60, 'tests/order.js', `journey + workloads[${z.p.pr}]${f.k >= 3 ? ' + slo thresholds' : ''}`, true, 'purple');
      }
      if (f.k >= 3) D.text(g, 'p(95)<300   rate<0.01   checks>0.99', z.W / 2, 236, { a: 'center', s: 12, mono: true, c: c.ink });
      if (f.fin) panel(z, 16, 252, z.W - 32, 56, `k6 run -e PROFILE=${z.p.pr} tests/order.js`, `runs ${f.when}`, 'green');
    }
  });
})();
