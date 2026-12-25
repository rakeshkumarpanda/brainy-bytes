/* ===== System Design, section 7 Production: animations of chapters 7.1 (observability), 7.2 (SRE), 7.3 (safe
   deployments) and 7.4 (data migrations). All names begin with sdz. Chapters 7.5 to 7.8 use assets/sdw-prod2.js, and this
   file does not need that one. Helpers: assets/sdwidgets.js (SDZ), assets/fdwidgets.js (FDZ) and PRZ below.
     PRZ.t(z, text, x, y, o)               one line of text, middle aligned on y. o.a, o.s, o.b, o.c, o.w (fits into w)
     PRZ.cell(z, x, y, w, h, text, col, o) a small coloured box with a centred label. o.on, o.s, o.dash
     PRZ.nums(s, lo, hi, name, max)        numbers from a text field, or an error in plain words
     PRZ.pl(n, word)                       '1 server', '3 servers' ===== */
const PRZ = (() => {
  const { D } = MLZ;
  const t = (z, s, x, y, o = {}) => D.text(z.g, s, x, y, { a: o.a, bl: 'middle', s: o.w ? MLZ.fit(z.g, s, o.w, o.s || 12, { b: o.b }) : (o.s || 12), b: o.b, c: o.c ? FDZ.col(z, o.c) : z.col.ink });
  function cell(z, x, y, w, h, s, col, o = {}) {
    if (col) MLZ.rr(z.g, x, y, w, h, 6, { fill: z.col.surf });
    MLZ.rr(z.g, x, y, w, h, 6, { fill: col ? FDZ.tint(z, col, o.on ? 0.42 : 0.2) : z.col.surf, stroke: col ? FDZ.col(z, col) : z.col.line, w: o.on ? 2.4 : 1, dash: o.dash });
    if (s !== '' && s !== undefined) t(z, String(s), x + w / 2, y + h / 2 + 1, { a: 'center', s: o.s || 11.5, b: true, w: w - 6 });
  }
  function nums(s, lo, hi, name, max) {
    const v = String(s).split(/[\s,]+/).filter(Boolean).map(q => { const n = +q; if (!Number.isFinite(n) || n < lo || n > hi) throw new Error(`${name}: use numbers from ${lo} to ${hi}.`); return n; });
    if (!v.length) throw new Error(`${name}: type at least one number.`);
    if (max && v.length > max) throw new Error(`${name}: at most ${max} numbers, so that the picture stays readable.`);
    return v;
  }
  const pl = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`;
  const last = f => f[f.length - 1];
  return { t, cell, nums, pl, last };
})();

/* ================================================================ 7.1 observability */
(() => {
  const { t, cell, pl, last } = PRZ;

  const DAYS = {
    ok: ['A quiet morning', [[100, 100, 100, 100, 100, 100], [80, 80, 80, 80, 80, 80], [0, 0, 0, 0, 0, 0], [40, 40, 40, 40, 40, 40]], 'Nothing moved. This is what the four lines look like when all is well.'],
    bug: ['A release with a fault', [[100, 100, 100, 100, 95, 90], [80, 80, 30, 28, 26, 25], [0, 0, 20, 22, 25, 25], [40, 40, 34, 33, 31, 30]], 'Errors rose and the answers became faster, because a failure is quick. A chart of latency alone would have looked like good news.'],
    db: ['The database becomes slow', [[100, 100, 100, 98, 95, 90], [80, 90, 180, 420, 900, 1500], [0, 0, 0, 0, 3, 12], [40, 42, 55, 75, 95, 100]], 'Saturation and latency climbed first, the errors came minutes later. Whoever watches only errors is woken too late.'],
    flood: ['A crowd arrives', [[100, 150, 220, 300, 380, 400], [80, 82, 90, 120, 300, 800], [0, 0, 0, 0, 1, 8], [40, 55, 70, 85, 98, 100]], 'Traffic rose before everything else. The program is not broken, it is too small for this crowd.']
  };
  CW.trace('sdzgold', {
    title: 'Four signals and one bad morning',
    sub: 'A shop is watched for six minutes. Choose what happens. The values are invented, and their order is the lesson.',
    ask: 'Something is wrong with the shop. Which of four lines moves first, and which one deceives you?',
    rule: 'LATENCY, TRAFFIC, ERRORS, SATURATION: LOOK AT ALL FOUR TOGETHER',
    take: f => last(f).end,
    W: 660, H: 330,
    params: [{ k: 'ev', label: 'What happens', type: 'select', v: 'bug', opts: Object.entries(DAYS).map(([k, v]) => [k, v[0]]) }],
    tips: [{ t: 'A new release fails quickly.', set: { ev: 'bug' }, play: true }, { t: 'The database gets slower and slower.', set: { ev: 'db' }, play: true }, { t: 'Four times as many visitors.', set: { ev: 'flood' }, play: true }],
    frames(p) {
      const d = DAYS[p.ev], [tr, la, er, sa] = d[1], fr = [];
      for (let i = 0; i < 6; i++) {
        const moved = !i ? [] : [[tr, 'traffic', 12], [la, 'latency', 9], [er, 'errors', 1], [sa, 'saturation', 5]].filter(([a, , m]) => Math.abs(a[i] - a[i - 1]) >= m).map(([a, n]) => n + (a[i] > a[i - 1] ? ' up' : ' down'));
        fr.push({ i, d: d[1], end: d[2], moved, say: !i ? 'Minute 1. These are the usual values of the shop.' : moved.length ? `Minute ${i + 1}. We see ${moved.join(', ')}.` : `Minute ${i + 1}. Nothing moves much.`,
          calc: `${i + 1}: ${la[i]} ms, ${tr[i]}/s, ${er[i]}%, ${sa[i]}%`, calcSay: `latency ${la[i]} milliseconds, traffic ${tr[i]} per second, errors ${er[i]} percent, saturation ${sa[i]} percent` });
      }
      return fr;
    },
    paint(z, f) {
      const N = [['Latency (p99)', 1, 1600, 'ms', 'accent'], ['Traffic', 0, 420, 'per s', 'purple'], ['Errors', 2, 30, '%', 'red'], ['Saturation', 3, 100, '%', 'orange']];
      N.forEach(([n, k, max, u, c], q) => {
        const x = 12 + (q % 2) * 326, y = 10 + (q >> 1) * 160, w = 310, h = 148, a = f.d[k];
        cell(z, x, y, w, h, '', '');
        t(z, n, x + 10, y + 16, { b: true, s: 12.5 }); t(z, `${a[f.i]} ${u}`, x + w - 10, y + 16, { a: 'right', b: true, s: 13, c });
        const X = i => x + 20 + i * 54, Y = v => y + h - 24 - (h - 62) * v / max;
        MLZ.D.line(z.g, x + 10, Y(0), x + w - 10, Y(0), z.col.line, 1);
        for (let i = 0; i <= f.i; i++) { if (i) MLZ.D.line(z.g, X(i - 1), Y(a[i - 1]), X(i), Y(a[i]), FDZ.col(z, c), 2.6); MLZ.rr(z.g, X(i) - 4, Y(a[i]) - 4, 8, 8, 4, { fill: FDZ.col(z, c) }); }
        for (let i = 0; i < 6; i++) t(z, i + 1, X(i), y + h - 11, { a: 'center', s: 10, c: 'ink2' });
      });
    }
  });

  CW.trace('sdzcard', {
    title: 'What one more label costs',
    sub: 'A metric counts requests. Each label multiplies the number of lines that have to be stored. We assume about 1 KB of memory for a line, as in the program below.',
    ask: 'You add one small word to a counter. How can this fill the memory of a whole server?',
    rule: 'SERIES = VALUES OF LABEL 1 × VALUES OF LABEL 2 × ...',
    take: f => last(f).n >= 1e6 ? 'A label with a value for each user turns one metric into millions. Such questions belong to logs and traces.' : 'Labels with few and known values stay cheap. The sum to check is a product.',
    W: 660, H: 330,
    params: [{ k: 'r', label: 'Routes', min: 1, max: 200, v: 20 }, { k: 's', label: 'Status codes', min: 1, max: 20, v: 5 }, { k: 'p', label: 'Copies of the service', min: 1, max: 200, v: 10 },
      { k: 'u', label: 'The label user', type: 'select', v: '1000', opts: [['0', 'not used'], ['1000', '1,000 users'], ['1000000', '1,000,000 users']] }],
    tips: [{ t: 'Without a label for the user.', set: { r: 20, s: 5, p: 10, u: '0' }, play: true }, { t: 'With only a thousand users.', set: { r: 20, s: 5, p: 10, u: '1000' }, play: true }, { t: 'A million users.', set: { r: 20, s: 5, p: 10, u: '1000000' }, play: true }],
    frames(p) {
      const L = [['route', p.r], ['status', p.s], ['pod', p.p]]; if (+p.u) L.push(['user', +p.u]);
      let n = 1; const fr = [{ rows: [['no label', 1]], n, say: 'One counter without labels is one line in the store.', calc: '1 series' }];
      L.forEach(([k, v]) => { const o = n; n *= v; fr.push({ rows: fr[fr.length - 1].rows.concat([[k, n]]), n, say: `The label ${k} has ${v.toLocaleString('en')} ${v === 1 ? 'value' : 'values'}. Each old line splits into that many.`, calc: `${o.toLocaleString('en')} × ${v.toLocaleString('en')} = ${n.toLocaleString('en')}` }); });
      return fr;
    },
    paint(z, f) {
      f.rows.forEach(([k, n], i) => {
        const y = 16 + i * 50, on = i === f.rows.length - 1;
        t(z, i ? '+ ' + k : k, 12, y + 15, { b: true, w: 84 });
        const w = 6 + 330 * Math.log10(n) / 12, c = n > 1e6 ? 'red' : n > 1e4 ? 'orange' : 'green';
        cell(z, 100, y, w, 30, '', c, { on });
        t(z, `${SDZ.num(n)} series, ${SDZ.bytes(n * 1000)}`, 108 + w, y + 16, { b: on, s: 12.5 });
      });
      t(z, 'The bars grow with the number of zeros: each step of the same length means ten times as much.', 330, 304, { a: 'center', s: 11.5, c: 'ink2', w: 640 });
    }
  });

  CW.trace('sdztrace', {
    title: 'One request on the way through five services',
    sub: 'The gateway calls orders. Orders calls stock, payment and mail, one after another or all at once. Type how long each of them works.',
    ask: 'The page is slow, and five services say that it is not their fault. Who is right?',
    rule: 'ONE TRACE ID FOR ALL, A SPAN ID FOR EACH',
    take: f => { const l = last(f); return `The whole journey took ${l.total} ms. A gain in ${l.crit} shortens it, and a gain elsewhere${l.par ? ' in the parallel part' : ''} ${l.par ? 'does nothing' : 'counts only as much as its bar is long'}.`; },
    W: 660, H: 340,
    params: [{ k: 'm', label: 'How orders calls the others', type: 'select', v: 'seq', opts: [['seq', 'One after another'], ['par', 'All at once']] },
      { k: 'a', label: 'stock ms', min: 10, max: 300, step: 10, v: 40 }, { k: 'b', label: 'payment ms', min: 10, max: 300, step: 10, v: 160 }, { k: 'c', label: 'mail ms', min: 10, max: 300, step: 10, v: 80 }],
    tips: [{ t: 'One after another.', set: { m: 'seq', a: 40, b: 160, c: 80 }, play: true }, { t: 'All at once.', set: { m: 'par', a: 40, b: 160, c: 80 }, play: true }, { t: 'All at once, and mail is twice as fast.', set: { m: 'par', a: 40, b: 160, c: 40 }, play: true }],
    frames(p) {
      const par = p.m === 'par', S = [], fr = [], ids = { gateway: 'a1', orders: 'b2', stock: 'c3', payment: 'd4', mail: 'e5' };
      const len = par ? Math.max(p.a, p.b, p.c) : p.a + p.b + p.c, total = 50 + len;
      const crit = par ? ['stock', 'payment', 'mail'][[p.a, p.b, p.c].indexOf(len)] : ['stock', 'payment', 'mail'][[p.a, p.b, p.c].indexOf(Math.max(p.a, p.b, p.c))];
      const push = (say, calc, o = {}) => fr.push({ S: S.slice(), say, calc, total, crit, par, ...o });
      S.push({ n: 'gateway', s: 0, e: total, d: 0, open: true }); push('The request has no trace yet. The gateway invents the trace id 4bf9 and calls its own span a1.', 'trace 4bf9, span a1');
      S.push({ n: 'orders', s: 20, e: total, d: 1, open: true }); push('The gateway works 20 ms and calls orders. The header carries the trace id and its own span id.', 'traceparent: 4bf9-a1', { hdr: '00-4bf9…-a1…-01' });
      let at = 50;
      [['stock', p.a], ['payment', p.b], ['mail', p.c]].forEach(([n, ms]) => {
        const s = par ? 50 : at; S.push({ n, s, e: s + ms, d: 2 }); at = s + ms;
        push(`Orders calls ${n} at ${s} ms. The span ${ids[n]} gets b2 as its parent and lasts ${ms} ms.`, `${n}: ${s} to ${s + ms}`, { hdr: '00-4bf9…-b2…-01' });
      });
      push(`All spans have been reported. The store joins them by the trace id and draws ${total} ms.`, `20 + 30 + ${par ? `max(${p.a}, ${p.b}, ${p.c})` : `${p.a} + ${p.b} + ${p.c}`} = ${total}`, { end: true });
      return fr;
    },
    paint(z, f) {
      const X = v => 130 + v * 500 / f.total;
      for (let k = 0; k <= 4; k++) { const v = Math.round(f.total * k / 4); MLZ.D.line(z.g, X(v), 30, X(v), 270, z.col.line, 0.8, [2, 5]); t(z, v + ' ms', X(v), 16, { a: 'center', s: 10.5, c: 'ink2' }); }
      const C = { gateway: 'accent', orders: 'purple', stock: 'green', payment: 'orange', mail: 'teal' };
      f.S.forEach((s, i) => { const y = 38 + i * 46; t(z, s.n, 10 + s.d * 12, y + 15, { b: true, w: 112 - s.d * 12 }); cell(z, X(s.s), y, X(s.e) - X(s.s), 30, `${s.e - s.s} ms`, C[s.n], { on: f.end && f.crit === s.n, dash: s.open && !f.end ? [5, 4] : undefined }); });
      if (f.hdr) t(z, `header sent: traceparent: ${f.hdr}`, 330, 290, { a: 'center', s: 12.5, b: true, c: 'accent', w: 640 });
      t(z, f.end ? `Look first at ${f.crit}` : 'A dashed bar is a span that has not ended yet', 330, 320, { a: 'center', s: 12.5, b: f.end, c: f.end ? 'orange' : 'ink2' });
    }
  });

  CW.trace('sdzsample', {
    title: 'Which stories do we keep?',
    sub: 'Each letter is one request: n for normal, s for slow, e for an error. Every third one is lucky in the draw. Choose who decides, and when.',
    ask: 'You can keep only a part of all traces. How do you make sure that the strange ones are among them?',
    rule: 'HEAD: DECIDE AT THE START. TAIL: WAIT FOR THE END',
    take: f => { const l = last(f); return `Kept ${l.keep} of ${l.n}, and ${l.odd} of the ${l.odds} strange ones. ${l.tail ? 'The price is that every open trace waits in memory.' : 'The decision was cheap, and it was blind.'}`; },
    W: 660, H: 310,
    params: [{ k: 'm', label: 'Who decides', type: 'select', v: 'head', opts: [['head', 'Head: a draw at the start'], ['tail', 'Tail: look at the finished trace']] }, { k: 'q', label: 'The requests', type: 'text', v: 'n n n e n n n s n n e n' }],
    tips: [{ t: 'The draw at the start.', set: { m: 'head', q: 'n n n e n n n s n n e n' }, play: true }, { t: 'Look at the end.', set: { m: 'tail', q: 'n n n e n n n s n n e n' }, play: true }, { t: 'Every request fails.', set: { m: 'tail', q: 'e e e e e e e e' }, play: true }],
    frames(p) {
      const q = String(p.q).toLowerCase().split(/[\s,]+/).filter(Boolean); if (!q.length || q.length > 14 || q.some(x => !'nse'.includes(x) || x.length > 1)) throw new Error('Type one to fourteen letters, each n, s or e.');
      const fr = [], R = []; let keep = 0, odd = 0; const odds = q.filter(x => x !== 'n').length, tail = p.m === 'tail', W = { n: 'normal', s: 'slow', e: 'an error' };
      q.forEach((x, i) => {
        const luck = (i + 1) % 3 === 0, k = luck || (tail && x !== 'n'); keep += k; odd += k && x !== 'n'; R.push({ x, k });
        fr.push({ R: R.slice(), keep, odd, odds, n: q.length, tail, buf: tail ? Math.min(4, i + 1) : 0,
          say: tail ? `Request ${i + 1} has ended and was ${W[x]}. ${k ? x === 'n' ? 'It is normal, and it won the draw, so we keep it.' : 'It is strange, so we keep it in any case.' : 'It is normal and lost the draw, so it is thrown away.'}` : `Request ${i + 1} begins. ${luck ? 'It wins the draw and will be recorded.' : 'It loses the draw and leaves no trace.'} ${x === 'n' ? 'It turned out to be normal.' : `Later it turned out to be ${W[x]}.`}`,
          calc: `${i + 1}: ${x} ${k ? '✓' : '✗'}` });
      });
      return fr;
    },
    paint(z, f) {
      f.R.forEach((r, i) => { const x = 16 + (i % 7) * 91, y = 34 + (i > 6 ? 92 : 0); cell(z, x, y, 78, 46, { n: 'normal', s: 'slow', e: 'error' }[r.x], r.k ? { n: 'green', s: 'orange', e: 'red' }[r.x] : '', { on: i === f.R.length - 1, dash: r.k ? undefined : [4, 4] }); t(z, r.k ? 'kept' : 'gone', x + 39, y + 60, { a: 'center', s: 11, b: r.k, c: r.k ? 'ink' : 'ink2' }); });
      t(z, f.tail ? `Traces waiting in memory for their end: ${f.buf}` : 'Nothing waits in memory: the decision is already made', 330, 232, { a: 'center', s: 12.5, c: 'ink2', w: 640 });
      t(z, `kept ${f.keep}, strange ones kept ${f.odd} of ${f.odds}`, 330, 268, { a: 'center', s: 14, b: true });
    }
  });

  CW.trace('sdzflame', {
    title: 'A flame graph grows out of samples',
    sub: 'Each word is one look at the program: which function calls which, written with a dot. The first name is the outermost function.',
    ask: 'A program is busy, and nobody knows with what. Can you find out by looking only now and then?',
    rule: 'WIDTH = HOW OFTEN WE SAW IT. HEIGHT = WHO CALLED WHOM',
    take: f => `The widest top is ${last(f).top}. It was running in ${last(f).pct} percent of the looks, so begin there.`,
    W: 660, H: 320,
    params: [{ k: 's', label: 'The samples', type: 'text', v: 'main.load main.price.tax main.price.format main.price.format main.price.format main.save main.price.format main.price.tax' }],
    tips: [{ t: 'A program with a slow habit.', set: { s: 'main.load main.price.tax main.price.format main.price.format main.price.format main.save main.price.format main.price.tax' }, play: true }, { t: 'Two callers of the same helper.', set: { s: 'main.a.copy main.b.copy main.a.copy main.b.copy main.b.copy main.a.sum' }, play: true }],
    frames(p) {
      const q = String(p.s).split(/[\s,]+/).filter(Boolean); if (q.length < 2 || q.length > 16 || q.some(x => !/^[a-z]{1,9}(\.[a-z]{1,9}){0,3}$/i.test(x))) throw new Error('Type 2 to 16 samples such as main.price.tax, with at most four names each.');
      const fr = [];
      q.forEach((x, i) => {
        const seen = q.slice(0, i + 1), tops = {}; seen.forEach(s => { const e = s.split('.').pop(); tops[e] = (tops[e] || 0) + 1; });
        const [top, n] = Object.entries(tops).sort((a, b) => b[1] - a[1])[0];
        fr.push({ seen, N: q.length, now: x, top, pct: Math.round(100 * n / seen.length), say: `Look ${i + 1}: the program is in ${x.split('.').pop()}${x.includes('.') ? `, called by ${x.split('.').slice(-2)[0]}` : ''}. Its block gets one unit wider.`, calc: `${x.split('.').pop()}: ${tops[x.split('.').pop()]} of ${i + 1}` });
      });
      return fr;
    },
    paint(z, f) {
      const s = f.seen.slice().sort(), u = 632 / f.N, C = ['accent', 'purple', 'orange', 'green'], y0 = 236;
      for (let d = 0; d < 4; d++) {
        let i = 0;
        while (i < s.length) {
          const p = s[i].split('.'); if (p.length <= d) { i++; continue; }
          const pre = p.slice(0, d + 1).join('.'); let j = i; while (j < s.length && s[j].split('.').slice(0, d + 1).join('.') === pre) j++;
          cell(z, 14 + i * u, y0 - d * 50, (j - i) * u - 2, 44, p[d], C[d], { on: (f.now + '.').startsWith(pre + '.') }); i = j;
        }
      }
      t(z, `${PRZ.pl(f.seen.length, 'look')} so far. The order from left to right is only the alphabet, not time.`, 330, 302, { a: 'center', s: 12, c: 'ink2', w: 640 });
    }
  });
})();
