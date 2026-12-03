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
