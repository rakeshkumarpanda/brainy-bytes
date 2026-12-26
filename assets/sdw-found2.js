/* ===== System Design, section 1 Foundations: animations of chapters 1.3 (numbers), 1.4 (requirements) and
   1.5 (the interview method). Helpers: assets/sdwidgets.js (SDZ) and assets/fdwidgets.js (FDZ). */

/* =====================================================================================================
   1.3  Latency numbers on a human scale (Peter Norvig's table): each Step adds one row on a log scale
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const ROWS = [
    ['L1 cache read', 0.5], ['Branch mispredict', 5], ['L2 cache read', 7], ['Mutex lock and unlock', 25], ['Main memory read', 100],
    ['Send 2 KB over 1 Gbps', 20000], ['Read 1 MB from memory', 250000], ['Disk seek', 8e6], ['Read 1 MB from disk', 2e7], ['US to Europe and back', 1.5e8]
  ];
  const human = ns => { const s = ns; return s < 60 ? SDZ.r(s, 1) + ' s' : s < 3600 ? SDZ.r(s / 60, 1) + ' min' : s < 86400 ? SDZ.r(s / 3600, 1) + ' h' : s < 86400 * 365 ? SDZ.r(s / 86400, 1) + ' days' : SDZ.r(s / 86400 / 365, 1) + ' years'; };
  const real = ns => ns < 1000 ? ns + ' ns' : ns < 1e6 ? SDZ.r(ns / 1000, 1) + ' µs' : ns < 1e9 ? SDZ.r(ns / 1e6, 1) + ' ms' : SDZ.r(ns / 1e9, 1) + ' s';
  CW.trace('sdlatnum', {
    title: 'Latency numbers, stretched to human time',
    sub: 'Each Step adds one operation from Peter Norvig\u2019s table of approximate timings. Tick the box to stretch time so that 1 nanosecond becomes 1 second, and the gaps become easy to feel.',
    ask: 'Reading from memory and reading from disk both feel instant to a person. Why does it matter so much to a design which one a request does?',
    rule: 'MEMORY ≈ 100 ns.  DISK SEEK ≈ 8 MILLION ns.  A CROSS OCEAN ROUND TRIP ≈ 150 ms',
    take: f => { const l = f[f.length - 1]; return `From an L1 cache read to a round trip across the ocean is a factor of ${SDZ.num(1.5e8 / 0.5)}. Each step down the table is a different world, so a design that keeps hot data in memory and avoids extra round trips wins by orders of magnitude${l.p.human ? ', like seconds against years' : ''}.`; },
    W: 660, H: 420,
    params: [
      { k: 'human', label: 'Stretch time: 1 ns becomes 1 second', type: 'check', v: true },
      { k: 'mark', label: 'Compare every row with', type: 'select', v: '100', opts: [['0.5', 'an L1 cache read'], ['100', 'a main memory read'], ['8000000', 'a disk seek']] }
    ],
    tips: [
      { t: 'Play with stretched time. A memory read becomes under 2 minutes and the ocean round trip almost 5 years.', set: { human: true, mark: '100' }, play: true },
      { t: 'Compare every row with a disk seek. Memory is about 80,000 times faster.', set: { human: false, mark: '8000000' }, play: true }
    ],
    code: {
      python: `NORVIG_NS = {"L1 cache": 0.5, "main memory": 100,
@tab             "disk seek": 8_000_000, "US to Europe": 150_000_000}
@loop for name, ns in NORVIG_NS.items():
@hum     human_seconds = ns                 # 1 ns becomes 1 s
@cmp     times = ns / NORVIG_NS["main memory"]
@out     print(name, ns, "ns", human_seconds, "s", times, "x memory")`
    },
    frames(p) {
      const ref = +p.mark;
      const refName = ROWS.find(r => r[1] === ref)[0];
      const fr = [{ n: 0, say: `The table has ${ROWS.length} rows, from half a nanosecond to 150 milliseconds. The bars use a log scale: each grid line is 10 times the one before.`, calc: `compare with: ${refName} (${real(ref)})`, line: 'tab' }];
      ROWS.forEach((r, i) => {
        const x = r[1] / ref;
        fr.push({ n: i + 1, say: `${r[0]} takes about ${real(r[1])}. ${p.human ? 'Stretched, that is ' + human(r[1]) + '.' : ''} ${x >= 1 ? 'That is ' + SDZ.num(x) + ' times as long as a ' + refName.toLowerCase() : 'That is ' + SDZ.r(1 / x, 0) + ' times faster than a ' + refName.toLowerCase()}.`, calc: `${r[0]}: ${real(r[1])}${p.human ? ' → ' + human(r[1]) : ''}, ${x >= 1 ? '×' + SDZ.num(x) : '÷' + SDZ.r(1 / x, 0)}`, line: ['loop', 'hum', 'cmp', 'out'] });
      });
      fr[fr.length - 1].fin = true;
      return fr.map(f => Object.assign(f, { p: { ...p }, ref }));
    },
    paint(z, f) {
      const c = z.col;
      const X0 = 200, X1 = z.W - 110, lo = -1, hi = 9;
      const X = ns => X0 + (Math.log10(ns) - lo) / (hi - lo) * (X1 - X0);
      const top = 30, rowH = (z.H - top - 60) / ROWS.length;
      for (let e = lo; e <= hi; e++) {
        D.line(z.g, X(10 ** e), top - 6, X(10 ** e), top + rowH * ROWS.length, c.line, 0.8, [2, 3]);
        if (e % 3 === 0) D.text(z.g, e < 3 ? (10 ** e) + ' ns' : e < 6 ? 10 ** (e - 3) + ' µs' : e < 9 ? 10 ** (e - 6) + ' ms' : '1 s', X(10 ** e), top - 10, { a: 'center', s: 10, c: c.ink2 });
      }
      D.line(z.g, X(f.ref), top - 6, X(f.ref), top + rowH * ROWS.length, FDZ.col(z, 'accent'), 2);
      ROWS.forEach((r, i) => {
        const y = top + i * rowH, shown = i < f.n, on = i === f.n - 1;
        D.text(z.g, r[0], 14, y + rowH / 2 + 4, { s: MLZ.fit(z.g, r[0], 180, 12, { b: on }), b: on, c: shown ? c.ink : c.ink2 });
        if (!shown) return;
        const col = r[1] < 200 ? 'green' : r[1] < 1e6 ? 'accent' : r[1] < 1e8 ? 'orange' : 'red';
        MLZ.rr(z.g, X0, y + 5, Math.max(4, X(r[1]) - X0), rowH - 10, 4, { fill: FDZ.col(z, col) });
        const lab = f.p.human ? human(r[1]) : real(r[1]);
        D.text(z.g, lab, X(r[1]) + 6, y + rowH / 2 + 4, { s: 11, b: true, c: c.ink });
      });
      if (f.fin) FDZ.banner(z, 'L1 read to ocean round trip: 300 million times longer', true);
    }
  });
})();

/* =====================================================================================================
   1.3  Tail at scale: one request fans out to n servers, and it is slow if any one of them is slow
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const STOPS = [1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000];
  const slow = (q, n) => 1 - (1 - q) ** n;
  CW.trace('sdtail', {
    title: 'The tail at scale',
    sub: 'Each server is slow on a small share of requests. A user request fans out to many servers and must wait for the slowest one. Each Step adds more servers to the fan out and plots the share of user requests that end up slow.',
    ask: 'Each of your search servers is slow only 1 time in 100. A search asks 100 of them at once. How often is the whole search slow?',
    rule: 'P(USER REQUEST SLOW) = 1 − (1 − q)<sup>n</sup>  for q = share slow per server, n = servers asked',
    take: f => { const l = f[f.length - 1]; const x = slow(l.q, l.p.n); return `With ${l.p.n} servers that are each slow ${SDZ.r(l.q * 100, 2)} percent of the time, ${SDZ.r(x * 100, 1)} percent of user requests are slow. A rare slow server becomes the common case at scale, so big systems fight the tail with hedged requests, timeouts and fewer fan out hops.`; },
    W: 660, H: 400,
    params: [
      { k: 'pct', label: 'Share of requests one server answers slowly (%)', min: 0.01, max: 10, step: 0.01, v: 1 },
      { k: 'n', label: 'Servers one user request fans out to', min: 1, max: 2000, v: 100 }
    ],
    tips: [
      { t: 'Play the Dean and Barroso example: 1 percent slow, 100 servers. About 63 percent of searches are slow.', set: { pct: 1, n: 100 }, play: true },
      { t: 'Make each server 10 times better, 0.1 percent slow. With 100 servers about 10 percent are still slow.', set: { pct: 0.1, n: 100 }, play: true },
      { t: 'Fan out to 2,000 servers at 0.1 percent. Most requests are slow again.', set: { pct: 0.1, n: 2000 }, play: true }
    ],
    code: {
      python: `def share_slow(q, n):
@fast     all_fast = (1 - q) ** n       # every one of the n servers is fast
@slow     return 1 - all_fast          # at least one server is slow
@loop for n in [1, 10, 100, 1000]:
@out     print(n, "servers:", round(share_slow(0.01, n) * 100, 1), "% slow")`
    },
    frames(p) {
      const q = p.pct / 100, stops = STOPS.filter(s => s < p.n).concat([p.n]);
      const fr = [{ k: 0, say: `One server is slow on ${p.pct} percent of requests. A user request is fast only when every server it asks is fast.`, calc: `q = ${p.pct}% = ${SDZ.r(q, 4)}`, line: 'fast' }];
      stops.forEach((n, i) => {
        const x = slow(q, n);
        fr.push({ k: i + 1, n, say: `With ${n} server${n > 1 ? 's' : ''}, ${SDZ.r(x * 100, 1)} percent of user requests are slow. All ${n} must be fast, which happens with chance ${SDZ.r((1 - q) ** n, 3)}.`, calc: `n=${n}: 1 − ${SDZ.r(1 - q, 4)}^${n} = ${SDZ.r(x * 100, 1)}%`, line: ['loop', 'fast', 'slow', 'out'] });
      });
      fr[fr.length - 1].fin = true;
      return fr.map(f => Object.assign(f, { q, stops, p: { ...p } }));
    },
    paint(z, f) {
      const c = z.col;
      const X0 = 70, X1 = z.W - 30, Y0 = 40, Y1 = z.H - 90;
      const nmax = Math.max(10, f.p.n);
      const X = n => X0 + Math.log10(n) / Math.log10(nmax) * (X1 - X0), Y = v => Y1 - v * (Y1 - Y0);
      D.line(z.g, X0, Y1, X1, Y1, c.ink2, 1.2); D.line(z.g, X0, Y0, X0, Y1, c.ink2, 1.2);
      [0, 0.25, 0.5, 0.75, 1].forEach(v => { D.text(z.g, (v * 100) + '%', X0 - 6, Y(v) + 4, { a: 'right', s: 10, c: c.ink2 }); D.line(z.g, X0, Y(v), X1, Y(v), c.line, 0.6, [2, 3]); });
      [1, 10, 100, 1000].filter(n => n <= nmax).forEach(n => D.text(z.g, String(n), X(n), Y1 + 16, { a: 'center', s: 10, c: c.ink2 }));
      D.text(z.g, 'servers asked (log scale)', (X0 + X1) / 2, Y1 + 32, { a: 'center', s: 11, b: true, c: c.ink2 });
      D.text(z.g, 'user requests that are slow', X0 + 6, Y0 - 12, { s: 11, b: true, c: c.ink2 });
      // the full curve, faint
      z.g.save(); z.g.strokeStyle = c.line; z.g.lineWidth = 2; z.g.beginPath();
      for (let i = 0; i <= 80; i++) { const n = 10 ** (Math.log10(nmax) * i / 80), x = X(n), y = Y(slow(f.q, n)); if (i) z.g.lineTo(x, y); else z.g.moveTo(x, y); }
      z.g.stroke(); z.g.restore();
      let px = null, py = null;
      f.stops.slice(0, f.k).forEach(n => {
        const x = X(n), y = Y(slow(f.q, n));
        if (px !== null) D.line(z.g, px, py, x, y, FDZ.col(z, 'red'), 2.6);
        D.circle(z.g, x, y, 4.5, { fill: FDZ.col(z, 'red') });
        px = x; py = y;
      });
      if (f.k) {
        const n = f.stops[f.k - 1], v = slow(f.q, n), lab = `${n} servers: ${SDZ.r(v * 100, 1)}% slow`;
        const tx = Math.min(X(n) + 8, X1 - MLZ.tw(z.g, lab, { s: 11.5, b: true }) - 4), ty = Math.max(Y0 + 12, Y(v) - 10);
        D.text(z.g, lab, tx, ty, { s: 11.5, b: true, c: c.ink });
      }
      if (f.fin) FDZ.banner(z, `${SDZ.r(slow(f.q, f.p.n) * 100, 1)}% of user requests wait for a slow server`, slow(f.q, f.p.n) < 0.1);
    }
  });
})();

/* =====================================================================================================
   1.3  Back of the envelope: users to requests per second, storage and bandwidth
   ===================================================================================================== */
(() => {
  const PRE = {
    photo: ['A photo sharing app', 50, 2, 20, 200, 3, 5],
    chat: ['A chat app', 200, 40, 1, 0.2, 3, 2],
    short: ['A URL shortener', 10, 0.1, 100, 0.5, 2, 10]
  };
  CW.trace('sdestimate', {
    title: 'Back of the envelope estimation',
    sub: 'Pick an app or type your own numbers. Each Step turns them into one design number: writes and reads per second, the peak, storage per day and per year, and bandwidth.',
    ask: 'Your boss asks whether one database server is enough for a new photo app with 50 million daily users. What do you work out first?',
    rule: 'PER SECOND = PER DAY ÷ 86,400 (ROUND TO 100,000).  PEAK = AVERAGE × PEAK FACTOR',
    take: f => { const l = f[f.length - 1]; return `About ${SDZ.num(l.v.peakR)} reads and ${SDZ.num(l.v.peakW)} writes per second at the peak, and ${SDZ.bytes(l.v.total)} of new data over ${l.p.years} years. Rounded numbers like these decide the design: one database or many, a cache or not, a CDN or not.`; },
    W: 660, H: 400,
    params: [
      { k: 'pick', label: 'Example', type: 'select', v: 'photo', opts: Object.entries(PRE).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own numbers']]) },
      { k: 'dau', label: 'Daily active users (millions)', min: 0.1, max: 2000, step: 0.1, v: 50 },
      { k: 'writes', label: 'Writes per user per day', min: 0.01, max: 100, step: 0.01, v: 2 },
      { k: 'ratio', label: 'Reads per write', min: 1, max: 1000, v: 20 },
      { k: 'kb', label: 'Size of one write (KB)', min: 0.1, max: 10000, step: 0.1, v: 200 },
      { k: 'peak', label: 'Peak factor', min: 1, max: 10, step: 0.5, v: 3 },
      { k: 'years', label: 'Years to keep the data', min: 1, max: 10, v: 5 }
    ],
    change(z, k) {
      if (k === 'pick' && PRE[z.p.pick]) { const t = PRE[z.p.pick]; z.set({ dau: t[1], writes: t[2], ratio: t[3], kb: t[4], peak: t[5], years: t[6] }); }
      else if (k !== 'pick' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the photo app. Storage is the big number, about 7.3 PB of photos a year before copies.', set: { pick: 'photo', dau: 50, writes: 2, ratio: 20, kb: 200, peak: 3, years: 5 }, play: true },
      { t: 'Try the chat app. Many small writes: the write rate, not storage, is the hard part.', set: { pick: 'chat', dau: 200, writes: 40, ratio: 1, kb: 0.2, peak: 3, years: 2 }, play: true },
      { t: 'Try the URL shortener. Few writes, 100 reads per write: a read heavy system that loves a cache.', set: { pick: 'short', dau: 10, writes: 0.1, ratio: 100, kb: 0.5, peak: 2, years: 10 }, play: true }
    ],
    code: {
      python: `def estimate(dau, writes_each, reads_per_write, kb, peak, years):
@wd     writes_day = dau * writes_each
@ws     write_qps = writes_day / 86_400
@rs     read_qps = write_qps * reads_per_write
@pk     peak_w, peak_r = write_qps * peak, read_qps * peak
@sd     storage_day = writes_day * kb * 1000          # bytes
@st     storage_total = storage_day * 365 * years
@bw     egress = read_qps * kb * 1000                 # bytes per second`
    },
    frames(p) {
      const dau = p.dau * 1e6, wd = dau * p.writes, ws = wd / 86400, rs = ws * p.ratio;
      const v = { wd, ws, rs, peakW: ws * p.peak, peakR: rs * p.peak, day: wd * p.kb * 1000, total: wd * p.kb * 1000 * 365 * p.years, bw: rs * p.kb * 1000 };
      const S = [
        ['wd', 'Writes a day', SDZ.num(wd), `${SDZ.num(dau)} users × ${p.writes} = ${SDZ.num(wd)} writes a day`, 'Users times writes each gives the writes a day.'],
        ['ws', 'Writes per second', SDZ.num(ws), `${SDZ.num(wd)} ÷ 86,400 = ${SDZ.num(ws)}/s`, 'A day has 86,400 seconds, call it 100,000 in your head.'],
        ['rs', 'Reads per second', SDZ.num(rs), `${SDZ.num(ws)} × ${p.ratio} = ${SDZ.num(rs)}/s`, 'Each write is read many times.'],
        ['pk', 'Peak reads and writes', SDZ.num(v.peakR) + ' / ' + SDZ.num(v.peakW), `× ${p.peak}: ${SDZ.num(v.peakR)} reads/s, ${SDZ.num(v.peakW)} writes/s`, 'Traffic is not flat. Size for the busy hour, not the average.'],
        ['sd', 'Storage a day', SDZ.bytes(v.day), `${SDZ.num(wd)} × ${p.kb} KB = ${SDZ.bytes(v.day)}`, 'Every write adds its size to storage.'],
        ['st', 'Storage in total', SDZ.bytes(v.total), `${SDZ.bytes(v.day)} × 365 × ${p.years} = ${SDZ.bytes(v.total)}`, 'Keep it for years and it adds up, before copies for safety.'],
        ['bw', 'Read bandwidth', SDZ.bytes(v.bw) + '/s', `${SDZ.num(rs)} × ${p.kb} KB = ${SDZ.bytes(v.bw)}/s`, 'Reads times size is the data you serve each second.']
      ];
      const fr = [{ k: 0, say: `Start from the inputs: ${p.dau} million daily users, ${p.writes} writes each, ${p.ratio} reads per write, ${p.kb} KB a write.`, calc: `DAU = ${p.dau} M`, line: 'wd' }];
      S.forEach((s, i) => fr.push({ k: i + 1, say: `${s[1]} is ${s[2]}. ${s[4]}`, calc: s[3], line: s[0] === 'pk' ? 'pk' : s[0] }));
      fr[fr.length - 1].fin = true;
      return fr.map(f => Object.assign(f, { S, v, p: { ...p } }));
    },
    paint(z, f) {
      const cols = 2, bw = (z.W - 28 - 12) / cols, bh = 62;
      f.S.forEach((s, i) => {
        const x = 14 + (i % cols) * (bw + 12), y = 12 + Math.floor(i / cols) * (bh + 10), shown = i < f.k, on = i === f.k - 1;
        FDZ.node(z, x, y, bw, bh, s[1], shown ? s[2] : '?', { on, dim: !shown, col: on ? 'accent' : shown ? 'green' : undefined, s: 15 });
      });
      if (f.fin) {
        const db = f.v.peakW > 5000 ? 'Writes need sharding or a write friendly store' : f.v.peakR > 50000 ? 'Reads need a cache and replicas' : 'One good database server can carry this';
        FDZ.banner(z, db, f.v.peakW <= 5000);
      }
    }
  });
})();

/* =====================================================================================================
   1.4  Availability of a chain: parts in a row multiply, copies in parallel fail only together
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const YEAR = 365.25 * 24 * 3600;
  const parse = s => String(s).split(/[\s,]+/).filter(Boolean).map(x => { const v = +x; if (!(v > 0 && v < 100)) throw new Error('Each availability is a percentage above 0 and below 100, for example 99.9.'); return v / 100; });
  CW.trace('sdavail', {
    title: 'Availability in series and in parallel',
    sub: 'Type the availability of each part a request passes through, and how many copies of each part run side by side. Each Step adds one part. In a row the numbers multiply down, and copies in parallel lift each part up.',
    ask: 'Your load balancer, app and database are each up 99.9 percent of the time. Is the whole system up 99.9 percent?',
    rule: 'SERIES: A = A<sub>1</sub> × A<sub>2</sub> × ...   PARALLEL COPIES: A = 1 − (1 − A<sub>i</sub>)<sup>k</sup>',
    take: f => { const l = f[f.length - 1]; return `The whole chain is up ${SDZ.r(l.total * 100, 4)} percent, about ${SDZ.dur((1 - l.total) * YEAR)} of downtime a year. Every part in a row takes something away, and independent copies of the weakest part give back the most. Copies only help if they do not fail together.`; },
    W: 660, H: 400,
    params: [
      { k: 'parts', label: 'Availability of each part in a row (%)', type: 'text', v: '99.9 99.9 99.9' },
      { k: 'copies', label: 'Copies of each part in parallel', min: 1, max: 3, v: 1 },
      { k: 'names', label: 'Names of the parts', type: 'text', v: 'load balancer, app, database' }
    ],
    tips: [
      { t: 'Play three parts at 99.9 percent. The chain is only 99.7 percent, almost 26 hours down a year.', set: { parts: '99.9 99.9 99.9', copies: 1 }, play: true },
      { t: 'Run 2 copies of every part. The chain climbs past 99.999 percent if failures are independent.', set: { parts: '99.9 99.9 99.9', copies: 2 }, play: true },
      { t: 'Add a fourth dependency at 99 percent, for example a third party API. The weakest link sets the ceiling.', set: { parts: '99.9 99.9 99.9 99', names: 'load balancer, app, database, payment API', copies: 1 }, play: true }
    ],
    code: {
      python: `def chain(parts, copies):
@t0     total = 1.0
@loop     for a in parts:
@par         one = 1 - (1 - a) ** copies    # fails only if every copy fails
@ser         total = total * one              # every part must be up
@dn     downtime_year = (1 - total) * 365.25 * 24 * 3600
@ret     return total, downtime_year`
    },
    frames(p) {
      const A = parse(p.parts);
      if (!A.length || A.length > 6) throw new Error('Type from 1 to 6 availabilities.');
      const N = String(p.names).split(',').map(s => s.trim()).filter(Boolean);
      const names = A.map((_, i) => N[i] || 'part ' + (i + 1));
      let total = 1;
      const fr = [{ k: 0, total, say: 'The request must pass every part in the row. Start with 100 percent and multiply.', calc: 'A = 1', line: 't0' }];
      A.forEach((a, i) => {
        const one = 1 - (1 - a) ** p.copies, t0 = total; total *= one;
        fr.push({ k: i + 1, total, one, say: `${names[i]} is up ${SDZ.r(a * 100, 3)} percent${p.copies > 1 ? ' per copy, and with ' + p.copies + ' copies it is down only when all fail, so ' + SDZ.r(one * 100, 5) + ' percent' : ''}. The chain is now ${SDZ.r(total * 100, 4)} percent.`, calc: `${p.copies > 1 ? names[i] + ': 1 − (1 − ' + SDZ.r(a, 4) + ')^' + p.copies + ' = ' + SDZ.r(one, 6) + ', ' : ''}A = ${SDZ.r(t0, 6)} × ${SDZ.r(one, 6)} = ${SDZ.r(total, 6)}`, line: p.copies > 1 ? ['loop', 'par', 'ser'] : ['loop', 'ser'] });
      });
      fr.push({ k: A.length, total, fin: true, say: `The whole chain is up ${SDZ.r(total * 100, 4)} percent. That leaves ${SDZ.dur((1 - total) * YEAR)} of downtime a year.`, calc: `down a year = (1 − ${SDZ.r(total, 6)}) × 1 year = ${SDZ.dur((1 - total) * YEAR)}`, line: ['dn', 'ret'] });
      return fr.map(f => Object.assign(f, { A, names, p: { ...p } }));
    },
    paint(z, f) {
      const c = z.col, n = f.A.length, k = f.p.copies;
      const gap = 26, bw = Math.min(150, (z.W - 28 - gap * (n - 1)) / n), bh = 40;
      const x0 = (z.W - (n * bw + (n - 1) * gap)) / 2, top = 20;
      let prev = null;
      f.A.forEach((a, i) => {
        const x = x0 + i * (bw + gap), shown = i < f.k, on = i === f.k - 1 && !f.fin;
        for (let j = 0; j < k; j++) {
          const y = top + j * (bh + 8);
          FDZ.node(z, x, y, bw, bh, f.names[i], SDZ.r(a * 100, 3) + '%', { on, dim: !shown, col: shown ? (on ? 'accent' : 'green') : undefined, s: 11 });
        }
        const mid = { x, y: top + (k * (bh + 8) - 8) / 2 - bh / 2, w: bw, h: bh };
        if (prev && shown) FDZ.link(z, prev, mid, '', { col: 'ink2' });
        prev = mid;
      });
      // a meter of the running total
      const my = top + k * (bh + 8) + 30;
      D.text(z.g, 'Whole chain', 14, my + 4, { s: 12.5, b: true, c: c.ink });
      const lo = 0.99;
      SDZ.bar(z, 120, my - 10, z.W - 240, 20, (f.total - lo) / (1 - lo), { col: f.total >= 0.999 ? 'green' : f.total >= 0.995 ? 'orange' : 'red' });
      D.text(z.g, SDZ.r(f.total * 100, 4) + '%', z.W - 110, my + 5, { s: 13, b: true, c: c.ink });
      D.text(z.g, '99%', 120, my + 26, { s: 10, c: c.ink2 }); D.text(z.g, '100%', z.W - 120, my + 26, { a: 'right', s: 10, c: c.ink2 });
      // downtime ladder
      const ly = my + 50, rows = [[0.99, '99%'], [0.999, '99.9%'], [0.9999, '99.99%'], [0.99999, '99.999%']];
      rows.forEach(([a, t], i) => {
        const x = 14 + i * ((z.W - 28) / 4), w = (z.W - 28) / 4 - 10;
        const hit = f.total >= a;
        FDZ.node(z, x, ly, w, 48, t, SDZ.dur((1 - a) * YEAR) + ' a year', { col: hit ? 'green' : undefined, on: hit && (i === 3 || f.total < rows[i + 1][0]), s: 11 });
      });
      if (f.fin) FDZ.banner(z, `Chain ${SDZ.r(f.total * 100, 4)}%, ${SDZ.dur((1 - f.total) * YEAR)} down a year`, f.total >= 0.999);
    }
  });
})();

/* =====================================================================================================
   1.4  Nines, SLOs and the error budget: what a target allows per window, in minutes and in failed requests
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdnines', {
    title: 'An SLO becomes an error budget',
    sub: 'Set an availability target, the window it is measured over and your traffic. Each Step turns the target into something a team can spend: allowed bad minutes, allowed failed requests, and what one incident uses up.',
    ask: 'Your SLO says 99.9 percent of requests succeed over 30 days. A bad deploy fails every request for 20 minutes. Can you still ship new features this month?',
    rule: 'ERROR BUDGET = (1 − SLO) × WINDOW.  BUDGET LEFT = BUDGET − WHAT INCIDENTS USED',
    take: f => { const l = f[f.length - 1]; return l.left >= 0 ? `The ${l.p.inc} minute incident used ${SDZ.r(l.used * 100, 0)} percent of the budget, and ${SDZ.r(l.left, 1)} minutes are left. The team can keep shipping, carefully.` : `The ${l.p.inc} minute incident used more than the whole budget of ${SDZ.r(l.budgetMin, 1)} minutes. A common error budget policy is to pause risky launches and spend the time on reliability.`; },
    W: 660, H: 380,
    params: [
      { k: 'slo', label: 'SLO, share of good requests (%)', min: 90, max: 99.999, step: 0.001, v: 99.9 },
      { k: 'days', label: 'Window (days)', min: 1, max: 365, v: 30 },
      { k: 'rps', label: 'Average requests per second', min: 1, max: 100000, v: 500 },
      { k: 'inc', label: 'Incident: minutes of total failure', min: 0, max: 600, v: 20 }
    ],
    tips: [
      { t: 'Play 99.9 percent over 30 days. The budget is 43.2 minutes, and a 20 minute incident spends almost half.', set: { slo: 99.9, days: 30, rps: 500, inc: 20 }, play: true },
      { t: 'Raise the target to 99.99 percent. The budget shrinks to 4.3 minutes and the same incident blows it.', set: { slo: 99.99, days: 30, rps: 500, inc: 20 }, play: true },
      { t: 'Try 99 percent. Over 7 hours of budget: right for an internal tool, too loose for checkout.', set: { slo: 99, days: 30, rps: 500, inc: 20 }, play: true }
    ],
    code: {
      python: `def error_budget(slo, days, rps, incident_min):
@win     window_min = days * 24 * 60
@bud     budget_min = (1 - slo) * window_min
@req     budget_requests = (1 - slo) * rps * days * 86_400
@used     used = incident_min / budget_min
@left     return budget_min - incident_min, used`
    },
    frames(p) {
      const s = p.slo / 100, win = p.days * 1440, budgetMin = (1 - s) * win, budgetReq = (1 - s) * p.rps * p.days * 86400;
      const used = budgetMin ? p.inc / budgetMin : Infinity, left = budgetMin - p.inc;
      const fr = [
        { k: 0, say: `The target is ${p.slo} percent of requests good over ${p.days} days. The rest is the error budget.`, calc: `SLO = ${p.slo}%, window = ${p.days} days`, line: 'win' },
        { k: 1, say: `The window is ${SDZ.num(win)} minutes long. ${p.days} days times 1,440 minutes a day.`, calc: `window = ${p.days} × 1,440 = ${SDZ.num(win)} min`, line: 'win' },
        { k: 2, say: `The budget is ${SDZ.r(budgetMin, 1)} minutes of total failure. That is ${SDZ.r(100 - p.slo, 3)} percent of the window.`, calc: `budget = ${SDZ.r(1 - s, 5)} × ${SDZ.num(win)} = ${SDZ.r(budgetMin, 1)} min`, line: 'bud' },
        { k: 3, say: `In requests, the budget is ${SDZ.num(budgetReq)} failed requests. Partial failures spend it slowly instead of all at once.`, calc: `budget = ${SDZ.r(1 - s, 5)} × ${p.rps} × ${p.days} × 86,400 = ${SDZ.num(budgetReq)} requests`, line: 'req' },
        { k: 4, say: `The incident failed everything for ${p.inc} minutes. That used ${SDZ.r(used * 100, 0)} percent of the budget.`, calc: `used = ${p.inc} ÷ ${SDZ.r(budgetMin, 1)} = ${SDZ.r(used * 100, 0)}%`, line: 'used' },
        { k: 5, fin: true, say: left >= 0 ? `The budget left is ${SDZ.r(left, 1)} minutes. Releases can continue.` : `The budget is overspent by ${SDZ.r(-left, 1)} minutes. Reliability work comes first.`, calc: `left = ${SDZ.r(budgetMin, 1)} − ${p.inc} = ${SDZ.r(left, 1)} min`, line: 'left' }
      ];
      return fr.map(f => Object.assign(f, { budgetMin, budgetReq, used, left, win, p: { ...p } }));
    },
    paint(z, f) {
      const c = z.col;
      // the window as a long bar with the budget at its end, zoomed
      const X0 = 14, X1 = z.W - 14;
      D.text(z.g, `${f.p.days} day window`, X0, 22, { s: 12, b: true, c: c.ink });
      SDZ.bar(z, X0, 30, X1 - X0, 22, f.k >= 1 ? 1 : 0, { col: 'green', label: f.k >= 1 ? SDZ.num(f.win) + ' minutes' : '' });
      if (f.k >= 2) {
        D.text(z.g, 'Error budget, zoomed in', X0, 86, { s: 12, b: true, c: c.ink });
        MLZ.rr(z.g, X0, 94, X1 - X0, 34, 6, { fill: FDZ.tint(z, 'orange', 0.15), stroke: FDZ.col(z, 'orange'), w: 1.4 });
        D.text(z.g, SDZ.r(f.budgetMin, 1) + ' min of total failure allowed', X0 + 10, 116, { s: 12.5, b: true, c: c.ink });
        if (f.k >= 4) {
          const frac = Math.min(1, f.used);
          MLZ.rr(z.g, X0, 94, Math.max(4, (X1 - X0) * frac), 34, 6, { fill: FDZ.tint(z, 'red', 0.45) });
          D.text(z.g, 'incident ' + f.p.inc + ' min', X0 + 10, 144, { s: 11.5, b: true, c: c.red });
        }
      }
      if (f.k >= 3) FDZ.node(z, X0, 160, (X1 - X0) / 2 - 6, 56, 'Budget in requests', SDZ.num(f.budgetReq) + ' may fail', { col: 'accent', on: f.k === 3, s: 13 });
      if (f.k >= 5) FDZ.node(z, X0 + (X1 - X0) / 2 + 6, 160, (X1 - X0) / 2 - 6, 56, 'Budget left', SDZ.r(f.left, 1) + ' min', { col: f.left >= 0 ? 'green' : 'red', on: true, s: 13 });
      // the nines ladder
      const rows = [[99, 'two nines'], [99.9, 'three nines'], [99.99, 'four nines'], [99.999, 'five nines']];
      const w = (X1 - X0) / 4 - 8;
      rows.forEach(([a, t], i) => {
        const b = (1 - a / 100) * f.win, here = Math.abs(a - f.p.slo) < 1e-9;
        FDZ.node(z, X0 + i * (w + 10.6), 232, w, 52, a + '%', SDZ.r(b, 1) + ' min per ' + f.p.days + ' d', { col: here ? 'accent' : undefined, on: here, tag: '', s: 11 });
        D.text(z.g, t, X0 + i * (w + 10.6) + w / 2, 300, { a: 'center', s: 10.5, c: c.ink2 });
      });
      if (f.fin) FDZ.banner(z, f.left >= 0 ? 'Budget left: keep shipping' : 'Budget spent: reliability first', f.left >= 0);
    }
  });
})();

/* =====================================================================================================
   1.4  Stateless scale out: sessions in server memory versus in a shared store, when one server dies
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdscaleout', {
    title: 'Stateless servers survive a crash',
    sub: 'Users are spread across app servers by a load balancer. Choose where the login sessions live. Each Step adds a user, then one server crashes and its users are moved to the others.',
    ask: 'You run four app servers behind a load balancer. One crashes at lunchtime. Why are a quarter of users logged out in one design and nobody in the other?',
    rule: 'KEEP NO USER STATE ON THE APP SERVER.  PUT IT IN A SHARED STORE, THEN ANY SERVER CAN ANSWER ANY USER',
    take: f => { const l = f[f.length - 1]; return l.p.where === 'memory' ? `${l.lost} of ${l.p.users} users lost their session when server ${l.p.dead} died, because it lived only in that server\u2019s memory. Sticky sessions hide this until a crash or a deploy.` : `Nobody was logged out. The sessions live in a shared store, so the survivors could serve every moved user. Stateless servers can be added, removed and replaced at any time.`; },
    W: 660, H: 380,
    params: [
      { k: 'where', label: 'Where sessions live', type: 'select', v: 'memory', opts: [['memory', 'In each app server\u2019s memory (sticky)'], ['shared', 'In a shared store such as Redis']] },
      { k: 'servers', label: 'App servers', min: 2, max: 5, v: 4 },
      { k: 'users', label: 'Users', min: 4, max: 20, v: 12 },
      { k: 'dead', label: 'Server that crashes', min: 1, max: 5, v: 2 }
    ],
    tips: [
      { t: 'Play sessions in memory. When server 2 dies, its users must log in again.', set: { where: 'memory', servers: 4, users: 12, dead: 2 }, play: true },
      { t: 'Move sessions to a shared store and play again. The crash is invisible to users.', set: { where: 'shared', servers: 4, users: 12, dead: 2 }, play: true }
    ],
    code: {
      python: `def handle(request, server, sessions):
@pick     # the load balancer may send this user to any server
@get     session = sessions.get(request.cookie)  # memory or shared store
@miss     if session is None:
@login         return redirect("/login")           # the user is logged out
@ok     return server.render(session.user)`
    },
    frames(p) {
      if (p.dead > p.servers) throw new Error(`There are only ${p.servers} servers. Pick a crashed server from 1 to ${p.servers}.`);
      const home = Array.from({ length: p.users }, (_, i) => i % p.servers + 1);
      const fr = [{ k: 0, phase: 0, say: `${p.servers} app servers sit behind one load balancer. Sessions live ${p.where === 'memory' ? 'in the memory of the server that logged the user in' : 'in one shared store that every server reads'}.`, calc: `${p.servers} servers, sessions: ${p.where === 'memory' ? 'in memory' : 'shared store'}`, line: 'pick' }];
      for (let u = 1; u <= p.users; u++) fr.push({ k: u, phase: 1, say: `User ${u} logs in on server ${home[u - 1]}. The load balancer spreads users round robin.`, calc: `user ${u} → server ${home[u - 1]}`, line: ['pick', 'get', 'ok'] });
      const moved = home.filter(h => h === p.dead).length, lost = p.where === 'memory' ? moved : 0;
      fr.push({ k: p.users, phase: 2, say: `Server ${p.dead} crashes. Its ${moved} users are sent to the other servers by the load balancer.`, calc: `server ${p.dead} down, ${moved} users moved`, line: 'pick' });
      fr.push({ k: p.users, phase: 3, fin: true, say: lost ? `${lost} users are logged out. Their sessions were only in the memory of server ${p.dead}, so the new server cannot find them.` : `No user is logged out. The new servers read every session from the shared store.`, calc: `logged out: ${lost}`, line: lost ? ['get', 'miss', 'login'] : ['get', 'ok'] });
      return fr.map(f => Object.assign(f, { home, lost, moved, p: { ...p } }));
    },
    paint(z, f) {
      const c = z.col, p = f.p;
      const lb = FDZ.node(z, z.W / 2 - 90, 12, 180, 40, 'Load balancer', '', { col: 'accent', on: f.phase === 2 });
      const sw = Math.min(118, (z.W - 28 - (p.servers - 1) * 10) / p.servers), sx0 = (z.W - (p.servers * sw + (p.servers - 1) * 10)) / 2, sy = 86, sh = 150;
      const alive = s => !(f.phase >= 2 && s === p.dead);
      for (let s = 1; s <= p.servers; s++) {
        const x = sx0 + (s - 1) * (sw + 10);
        const box = { x, y: sy, w: sw, h: sh };
        MLZ.rr(z.g, x, sy, sw, sh, 10, { fill: alive(s) ? c.surf : FDZ.tint(z, 'red', 0.2), stroke: alive(s) ? c.line : FDZ.col(z, 'red'), w: alive(s) ? 1.2 : 2.4, dash: alive(s) ? undefined : [5, 4] });
        D.text(z.g, 'server ' + s + (alive(s) ? '' : ' down'), x + 8, sy + 18, { s: MLZ.fit(z.g, 'server ' + s + ' down', sw - 14, 12, { b: true }), b: true, c: alive(s) ? c.ink : c.red });
        FDZ.link(z, lb, { x: x, y: sy, w: sw, h: 0 }, '', { col: alive(s) ? 'ink2' : 'red' });
        // users on this server
        const mine = [];
        for (let u = 1; u <= f.k; u++) {
          let at = f.home[u - 1];
          if (f.phase >= 2 && at === p.dead) { const others = Array.from({ length: p.servers }, (_, i) => i + 1).filter(x => x !== p.dead); at = others[(u - 1) % others.length]; }
          if (at === s) mine.push(u);
        }
        mine.forEach((u, j) => {
          const cx = x + 18 + (j % 4) * ((sw - 24) / 4), cy = sy + 40 + Math.floor(j / 4) * 26;
          const movedU = f.phase >= 2 && f.home[u - 1] === p.dead;
          const bad = movedU && f.phase >= 3 && p.where === 'memory';
          D.circle(z.g, cx, cy, 10, { fill: bad ? FDZ.col(z, 'red') : movedU ? FDZ.col(z, 'orange') : FDZ.col(z, 'green') });
          D.text(z.g, String(u), cx, cy + 1, { a: 'center', bl: 'middle', s: 10, b: true, c: '#fff' });
        });
        if (p.where === 'memory' && f.k) D.text(z.g, 'sessions here', x + 8, sy + sh - 10, { s: 10, c: c.ink2 });
        void box;
      }
      if (p.where === 'shared') {
        FDZ.node(z, z.W / 2 - 120, sy + sh + 14, 240, 38, 'Shared session store', '', { col: 'purple', on: f.phase === 3 });
      }
      if (f.fin) FDZ.banner(z, f.lost ? `${f.lost} users logged out` : 'Nobody logged out', !f.lost);
    }
  });
})();

/* =====================================================================================================
   1.5  The interview clock: the steps of the method and how a 45 or 60 minute round is spent at each level
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const STEPS = [
    ['clarify', 'Clarify', 'Ask who uses it, the core features and what is out of scope. Write the functional and non functional requirements down.'],
    ['estimate', 'Estimate', 'Turn users into requests per second, storage and bandwidth, only as far as it changes the design.'],
    ['api', 'API', 'Write the few calls the clients make, with their inputs and outputs.'],
    ['data', 'Data model', 'Name the main entities, their keys and the access patterns that decide the store.'],
    ['sketch', 'High level sketch', 'Draw the boxes from client to storage and walk one request through them.'],
    ['deep', 'Deep dive', 'Pick the hardest part, the bottleneck or the failure that matters, and go deep with trade offs.'],
    ['wrap', 'Wrap up', 'Sum up, name the risks, what you would monitor and what you would build next.']
  ];
  // a suggested share of the clock per step at each level (a teaching guide, not any company's rubric)
  const SHARE = {
    junior: [0.15, 0.05, 0.12, 0.13, 0.3, 0.17, 0.08],
    mid: [0.13, 0.07, 0.1, 0.12, 0.25, 0.25, 0.08],
    senior: [0.1, 0.07, 0.08, 0.1, 0.2, 0.37, 0.08],
    staff: [0.12, 0.05, 0.06, 0.08, 0.17, 0.4, 0.12]
  };
  const ADDS = {
    junior: 'a working design you can explain box by box',
    mid: 'sound choices with a reason for each, and one solid deep dive',
    senior: 'you drive the session, find the real bottleneck and weigh trade offs with numbers',
    staff: 'you shape the problem, compare whole approaches, plan the rollout and the risks across teams'
  };
  CW.trace('sdivclock', {
    title: 'The interview clock',
    sub: 'Pick your level and the length of the round. Each Step books time for one step of the method. The notepad keeps the running clock so you know when to move on.',
    ask: 'Twenty minutes into a 45 minute round you are still listing features. What has gone wrong, and how do you plan the time so it does not happen?',
    rule: 'CLARIFY → ESTIMATE → API → DATA → SKETCH → DEEP DIVE → WRAP.  THE DEEP DIVE GETS THE MOST TIME',
    take: f => { const l = f[f.length - 1]; return `At ${l.p.level} level the deep dive gets about ${SDZ.r(l.mins[5], 0)} of ${l.p.len} minutes. What this level adds: ${ADDS[l.p.level]}.`; },
    W: 660, H: 380,
    params: [
      { k: 'level', label: 'Level', type: 'select', v: 'senior', opts: [['junior', 'Junior'], ['mid', 'Mid level'], ['senior', 'Senior'], ['staff', 'Staff']] },
      { k: 'len', label: 'Length of the round (minutes)', min: 30, max: 75, step: 5, v: 45 }
    ],
    tips: [
      { t: 'Play a senior 45 minute round. Clarify and estimate together stay under 8 minutes.', set: { level: 'senior', len: 45 }, play: true },
      { t: 'Switch to junior. More time goes to a clear sketch, less to the deep dive.', set: { level: 'junior', len: 45 }, play: true },
      { t: 'Try staff with 60 minutes. The wrap up grows, because rollout and risk are part of the answer.', set: { level: 'staff', len: 60 }, play: true }
    ],
    code: {
      python: `def plan(length_min, shares):
@clk     clock = 0
@loop     for step, share in shares.items():
@mins         minutes = round(length_min * share)
@add         clock += minutes
@say         print(f"{step:10s} {minutes:2d} min, done by minute {clock}")`
    },
    frames(p) {
      const sh = SHARE[p.level], mins = sh.map(s => s * p.len);
      let clock = 0;
      const fr = [{ k: 0, clock, say: `The round is ${p.len} minutes at ${p.level} level. The plan books time for seven steps in order.`, calc: `${p.len} min, level ${p.level}`, line: 'clk' }];
      STEPS.forEach((s, i) => {
        const t0 = clock; clock += mins[i];
        fr.push({ k: i + 1, clock, say: `${s[1]} gets about ${SDZ.r(mins[i], 0)} minutes. ${s[2]}`, calc: `${s[1]}: minute ${SDZ.r(t0, 0)} to ${SDZ.r(clock, 0)}`, line: ['loop', 'mins', 'add', 'say'] });
      });
      fr[fr.length - 1].fin = true;
      return fr.map(f => Object.assign(f, { mins, p: { ...p } }));
    },
    paint(z, f) {
      const c = z.col, X0 = 14, X1 = z.W - 14, Y = 30, H = 46;
      const COL = ['accent', 'teal', 'purple', 'purple', 'green', 'orange', 'accent'];
      D.text(z.g, '0', X0, Y - 6, { s: 10.5, c: c.ink2 });
      D.text(z.g, f.p.len + ' min', X1, Y - 6, { a: 'right', s: 10.5, c: c.ink2 });
      MLZ.rr(z.g, X0, Y, X1 - X0, H, 8, { fill: c.surf, stroke: c.line, w: 1 });
      let t = 0;
      STEPS.forEach((s, i) => {
        const x = X0 + (X1 - X0) * t / f.p.len, w = (X1 - X0) * f.mins[i] / f.p.len;
        if (i < f.k) {
          MLZ.rr(z.g, x + 1, Y + 1, w - 2, H - 2, 6, { fill: FDZ.tint(z, COL[i], i === f.k - 1 ? 0.55 : 0.3), stroke: FDZ.col(z, COL[i]), w: i === f.k - 1 ? 2 : 1 });
          const lab = String(i + 1);
          D.text(z.g, lab, x + w / 2, Y + H / 2 + 4, { a: 'center', s: 12, b: true, c: c.ink });
        }
        t += f.mins[i];
      });
      // the list of steps
      const ly = Y + H + 20, rh = 30;
      STEPS.forEach((s, i) => {
        const y = ly + i * rh, shown = i < f.k, on = i === f.k - 1;
        MLZ.rr(z.g, X0, y, 24, 22, 6, { fill: shown ? FDZ.tint(z, COL[i], 0.4) : c.surf, stroke: shown ? FDZ.col(z, COL[i]) : c.line, w: 1 });
        D.text(z.g, String(i + 1), X0 + 12, y + 15, { a: 'center', s: 11.5, b: true, c: c.ink });
        D.text(z.g, s[1], X0 + 34, y + 15, { s: 12.5, b: on, c: shown ? c.ink : c.ink2 });
        if (shown) D.text(z.g, SDZ.r(f.mins[i], 0) + ' min', X0 + 190, y + 15, { s: 12, b: true, c: c.ink });
      });
      if (f.fin) FDZ.banner(z, `Deep dive: ${SDZ.r(f.mins[5], 0)} of ${f.p.len} min`, true);
    }
  });
})();

/* =====================================================================================================
   1.5  Where to dive deep: compare the load on each box with what one node can take, the hottest box wins
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const PRE = {
    feed: ['A news feed, read heavy', 60000, 2000, 100, 3000, 20000, 100000],
    chat: ['A chat service, write heavy', 30000, 30000, 40, 4000, 20000, 100000],
    small: ['A small internal tool', 200, 20, 1, 3000, 20000, 100000]
  };
  CW.trace('sdivdeep', {
    title: 'Find the box that breaks first',
    sub: 'Type the peak load and what one node of each kind can take. Each Step checks one box of the design: how many nodes it needs and how hot one node would run. The hottest box is where the deep dive belongs.',
    ask: 'The interviewer says: you have ten minutes left, go deep on one thing. Which part of your design do you pick, and how do you justify it with numbers?',
    rule: 'NODES NEEDED = ⌈PEAK LOAD ÷ CAPACITY OF ONE NODE⌉.  THE BOX THAT NEEDS SHARDING OR A NEW IDEA IS THE DEEP DIVE',
    take: f => { const l = f[f.length - 1]; return `The ${l.worst.name.toLowerCase()} carries ${SDZ.r(l.worst.x, 1)} times what one node can take, more than any other box. That is the deep dive: explain how you split or cache that load, and say what breaks next.`; },
    W: 660, H: 380,
    params: [
      { k: 'pick', label: 'Example', type: 'select', v: 'feed', opts: Object.entries(PRE).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own numbers']]) },
      { k: 'reads', label: 'Peak reads per second', min: 10, max: 1000000, v: 60000 },
      { k: 'writes', label: 'Peak writes per second', min: 1, max: 500000, v: 2000 },
      { k: 'hit', label: 'Cache hit share (%)', min: 0, max: 99, v: 90 },
      { k: 'app', label: 'One app server handles (req/s)', min: 100, max: 50000, v: 3000 },
      { k: 'db', label: 'One database node handles (queries/s)', min: 100, max: 100000, v: 20000 },
      { k: 'cache', label: 'One cache node handles (ops/s)', min: 1000, max: 1000000, v: 100000 }
    ],
    change(z, k) {
      if (k === 'pick' && PRE[z.p.pick]) { const t = PRE[z.p.pick]; z.set({ reads: t[1], writes: t[2], hit: z.p.pick === 'small' ? 0 : 90, app: t[4], db: t[5], cache: t[6] }); }
      else if (k !== 'pick' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the news feed. The app tier needs many servers, but those are easy to add. Look at the database line.', set: { pick: 'feed', reads: 60000, writes: 2000, hit: 90, app: 3000, db: 20000, cache: 100000 }, play: true },
      { t: 'Play the chat service. Writes go straight to the database and it is the clear hot spot.', set: { pick: 'chat', reads: 30000, writes: 30000, hit: 90, app: 4000, db: 20000, cache: 100000 }, play: true },
      { t: 'Drop the cache hit share to 0 for the feed. The database load jumps tenfold.', set: { pick: 'mine', reads: 60000, writes: 2000, hit: 0, app: 3000, db: 20000, cache: 100000 }, play: true }
    ],
    code: {
      python: `from math import ceil
@app app_load = reads + writes
@cch cache_load = reads
@db db_load = reads * (1 - hit) + writes
@loop for box, load, one_node in boxes:
@n     nodes = ceil(load / one_node)
@x     times = load / one_node        # how far past one node
@pick deep_dive = max(boxes, key=times)`
    },
    frames(p) {
      const h = p.hit / 100;
      const B = [
        { k: 'app', name: 'App servers', load: p.reads + p.writes, one: p.app, note: 'Stateless servers scale out by adding more behind the load balancer.' },
        { k: 'cch', name: 'Cache', load: p.reads, one: p.cache, note: 'Every read asks the cache first.' },
        { k: 'db', name: 'Database', load: p.reads * (1 - h) + p.writes, one: p.db, note: 'Cache misses and every write reach the database, and a database does not scale out as easily.' }
      ];
      B.forEach(b => { b.x = b.load / b.one; b.nodes = Math.ceil(b.x); });
      // a stateless tier is easy to grow, so the deep dive goes to the hottest stateful box when one needs more than one node
      const stateful = B.filter(b => b.k !== 'app' && b.x > 1);
      const worst = stateful.length ? stateful.reduce((a, b) => b.x > a.x ? b : a) : B.reduce((a, b) => b.x > a.x ? b : a);
      const fr = [{ k: 0, say: `The peak is ${SDZ.num(p.reads)} reads and ${SDZ.num(p.writes)} writes per second, with ${p.hit} percent of reads served by the cache.`, calc: `reads ${SDZ.num(p.reads)}/s, writes ${SDZ.num(p.writes)}/s, hit ${p.hit}%`, line: 'app' }];
      B.forEach((b, i) => fr.push({ k: i + 1, say: `${b.name} carry ${SDZ.num(b.load)} per second against ${SDZ.num(b.one)} per node, so they need ${b.nodes} node${b.nodes > 1 ? 's' : ''}. ${b.note}`, calc: `${b.name}: ${SDZ.num(b.load)} ÷ ${SDZ.num(b.one)} = ${SDZ.r(b.x, 2)} → ${b.nodes} node${b.nodes > 1 ? 's' : ''}`, line: [b.k, 'loop', 'n', 'x'] }));
      fr.push({ k: 3, fin: true, say: `The deep dive goes to the ${worst.name.toLowerCase()}. ${worst.k === 'app' ? 'Nothing else needs more than one node, so explain how the app tier scales and what fails first.' : 'It is the stateful box that must be split, replicated or protected by a better cache.'}`, calc: `deep dive: ${worst.name} (${SDZ.r(worst.x, 1)}× one node)`, line: 'pick' });
      return fr.map(f => Object.assign(f, { B, worst, p: { ...p } }));
    },
    paint(z, f) {
      const c = z.col;
      const top = 20, rh = 84;
      f.B.forEach((b, i) => {
        const y = top + i * rh, shown = i < f.k, on = i === f.k - 1, hot = f.fin && b === f.worst;
        FDZ.node(z, 14, y, 180, rh - 14, b.name, shown ? b.nodes + ' node' + (b.nodes > 1 ? 's' : '') : '', { on: on || hot, col: hot ? 'red' : shown ? 'green' : undefined, dim: !shown, s: 13 });
        if (!shown) return;
        const X0 = 210, X1 = z.W - 90, xmax = Math.max(2, ...f.B.map(q => q.x));
        D.text(z.g, SDZ.num(b.load) + '/s load', X0, y + 14, { s: 11.5, b: true, c: c.ink2 });
        SDZ.bar(z, X0, y + 24, X1 - X0, 22, b.x / xmax, { col: hot ? 'red' : b.x > 1 ? 'orange' : 'green' });
        const one = X0 + (X1 - X0) / xmax;
        D.line(z.g, one, y + 20, one, y + 52, c.ink, 1.6, [3, 3]);
        D.text(z.g, '1 node', one, y + 64, { a: 'center', s: 10, c: c.ink2 });
        D.text(z.g, SDZ.r(b.x, 1) + '×', X1 + 8, y + 40, { s: 13, b: true, c: c.ink });
      });
      if (f.fin) FDZ.banner(z, 'Deep dive: ' + f.worst.name, f.worst.k === 'app');
    }
  });
})();
