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

/* ================================================================ 7.2 SRE */
(() => {
  const { t, cell, nums, pl, last } = PRZ;
  const r2 = v => SDZ.r(v, v < 10 ? 2 : v < 100 ? 1 : 0);

  CW.trace('sdzburn', {
    title: 'How fast does the budget burn?',
    sub: 'The budget is for 30 days. An error rate begins now and does not stop. Watch what is left after each stretch of time.',
    ask: 'Three requests in a thousand fail. Is this a reason to wake somebody up tonight?',
    rule: 'BURN RATE = ERROR RATE ÷ (1 − GOAL)',
    take: f => { const l = last(f); return `At a burn rate of ${r2(l.burn)} the budget of 30 days lasts ${SDZ.dur(l.empty * 3600)}. ${l.burn >= 14.4 ? 'That is a reason to wake somebody.' : l.burn >= 6 ? 'Somebody should look at it within some hours.' : l.burn >= 1 ? 'That is a ticket for the next working day.' : 'The goal will be met, so let everybody sleep.'}`; },
    W: 660, H: 320,
    params: [{ k: 'g', label: 'The goal', type: 'select', v: '99.9', opts: [['99', '99 %'], ['99.9', '99.9 %'], ['99.99', '99.99 %']] },
      { k: 'e', label: 'Requests that fail', type: 'select', v: '0.3', opts: [['0.05', '0.05 %'], ['0.1', '0.1 %'], ['0.3', '0.3 %'], ['1', '1 %'], ['2', '2 %'], ['10', '10 %'], ['100', '100 %']] }],
    tips: [{ t: 'Three in a thousand fail.', set: { g: '99.9', e: '0.3' }, play: true }, { t: 'Everything fails.', set: { g: '99.9', e: '100' }, play: true }, { t: 'The same three in a thousand, with a goal of 99 percent.', set: { g: '99', e: '0.3' }, play: true }],
    frames(p) {
      const b = SDZ.r(100 - +p.g, 4), burn = +p.e / b, empty = 720 / burn, fr = [], M = [['5 minutes', 1 / 12], ['1 hour', 1], ['6 hours', 6], ['1 day', 24], ['3 days', 72], ['10 days', 240], ['30 days', 720]];
      fr.push({ burn, empty, used: 0, h: 0, i: -1, M, say: `The goal allows ${b} percent of failures. Now ${p.e} percent fail.`, calc: `burn = ${p.e} ÷ ${b} = ${r2(burn)}` });
      for (let i = 0; i < M.length; i++) {
        const u = SDZ.r(burn * M[i][1] / 720 * 100, 6);
        fr.push({ burn, empty, used: Math.min(100, u), h: M[i][1], i, M, say: u >= 100 ? `After ${M[i][0]} the budget is gone. It was empty after ${SDZ.dur(empty * 3600)}.` : `After ${M[i][0]} ${r2(u)} percent of the budget are used.`, calc: `${M[i][0]}: ${r2(Math.min(100, u))} %` });
        if (u >= 100) break;
      }
      return fr;
    },
    paint(z, f) {
      t(z, 'Budget left for 30 days', 40, 26, { b: true });
      cell(z, 40, 44, 580, 64, '', '');
      const left = 100 - f.used, w = 576 * left / 100;
      if (w > 1) cell(z, 42, 46, w, 60, w > 90 ? r2(left) + ' %' : '', left > 50 ? 'green' : left > 20 ? 'orange' : 'red', { s: 17, on: true });
      if (w <= 90) t(z, r2(left) + ' % left', 50 + w, 77, { s: 16, b: true, c: 'red' });
      f.M.forEach(([n], i) => cell(z, 14 + i * 91, 140, 84, 34, n, i <= f.i ? 'accent' : '', { on: i === f.i, s: 11 }));
      const V = [['1', 'ticket', 1, 'green'], ['6', 'page: 6 hours', 6, 'orange'], ['14.4', 'page: 1 hour', 14.4, 'red']], X = v => 40 + 580 * Math.max(0, Math.min(1, (Math.log10(v) + 2) / 5));
      MLZ.D.line(z.g, 40, 240, 620, 240, z.col.line, 2);
      V.forEach(([a, n, v, c], i) => { MLZ.D.line(z.g, X(v), 228, X(v), 252, FDZ.col(z, c), 3); t(z, a, X(v), 264, { a: 'center', b: true, c }); t(z, n, X(v) + (i === 1 ? 0 : i ? 18 : -10), i === 1 ? 284 : 264, { a: i === 1 ? 'center' : i ? 'left' : 'right', s: 11, c: 'ink2' }); });
      const x = X(f.burn); MLZ.D.arrow(z.g, x, 200, x, 232, z.col.ink, 2.4); t(z, `burn rate ${r2(f.burn)}`, Math.max(70, Math.min(590, x)), 190, { a: 'center', b: true, s: 13 });
      t(z, '0.01', 40, 264, { a: 'center', s: 10.5, c: 'ink2' }); t(z, '1,000', 616, 264, { a: 'center', s: 10.5, c: 'ink2' });
    }
  });

  CW.trace('sdzwin', {
    title: 'A long window and a short one',
    sub: 'Each number is the share of failed requests in 5 minutes, in percent. The goal is 99.9 percent. The long window covers 12 numbers, which is one hour. The short one covers the last number.',
    ask: 'How do you ring early enough, and also stop ringing when it is over?',
    rule: 'RING WHILE BOTH WINDOWS BURN AT 14.4 OR MORE',
    take: f => { const l = last(f); return l.first < 0 ? 'Nobody was woken. The trouble was too small or too short for this rule.' : `The bell rang after ${(l.first + 1) * 5} minutes on the chart${l.off >= 0 ? ` and stopped at ${(l.off + 1) * 5}. The long window alone would have gone on until ${l.longOff >= 0 ? (l.longOff + 1) * 5 : 'after the end of the chart'}.` : ' and was still ringing at the end.'}`; },
    W: 660, H: 330,
    params: [{ k: 'e', label: 'Failures in percent, 5 minutes each', type: 'text', v: '0 0 0 15 15 15 0 0 0 0 0 0 0 0 0 0 0 0' }],
    tips: [{ t: '15 percent fail for a quarter of an hour.', set: { e: '0 0 0 15 15 15 0 0 0 0 0 0 0 0 0 0 0 0' }, play: true }, { t: 'One short hiccup of 8 percent.', set: { e: '0 0 0 8 0 0 0 0 0 0 0 0' }, play: true }, { t: '2 percent fail and it does not stop.', set: { e: '0 0 2 2 2 2 2 2 2 2 2 2 2 2 2 2' }, play: true }],
    code: { python: `def ring(errors, now):
@long     long = sum(errors[now-11 : now+1]) / 12
@short     short = errors[now]
@both     return long >= 1.44 and short >= 1.44` },
    frames(p) {
      const e = nums(p.e, 0, 100, 'Failures', 24), fr = []; let first = -1, off = -1, longOff = -1, was = false, lw = false;
      e.forEach((v, i) => {
        const w = e.slice(Math.max(0, i - 11), i + 1), long = w.reduce((a, b) => a + b, 0) / 12, L = long >= 1.44 - 1e-9, S = v >= 1.44, on = L && S;
        if (on && first < 0) first = i; if (!on && was && off < 0) off = i; if (lw && !L) longOff = i; was = on; lw = L;
        fr.push({ e, i, long, L, S, on, first, off, longOff, line: L ? ['long', 'short', 'both'] : ['long'],
          say: on ? 'Both windows burn too fast. The bell rings.' : L ? 'The hour still looks bad, but the last 5 minutes are fine. The bell is silent.' : S ? 'The last 5 minutes are bad, but the hour can bear it so far. We wait.' : 'All is calm.',
          calc: `${(i + 1) * 5} min: burn ${r2(long * 10)} and ${r2(v * 10)}${on ? ' ✓' : ''}` });
      });
      return fr;
    },
    paint(z, f) {
      const n = f.e.length, w = 610 / n, mx = Math.max(4, ...f.e), Y = v => 210 - 160 * Math.sqrt(v / mx), a = Math.max(0, f.i - 11);
      MLZ.rr(z.g, 24 + a * w, 34, (f.i - a + 1) * w, 180, 6, { fill: FDZ.tint(z, 'accent', 0.14), stroke: FDZ.col(z, 'accent'), w: 1 });
      t(z, `the last hour: ${r2(f.long)} %`, 24 + a * w + 4, 20, { s: 12, b: true, c: 'accent' });
      for (let i = 0; i <= f.i; i++) if (f.e[i] > 0) MLZ.rr(z.g, 26 + i * w, Y(f.e[i]), w - 4, 210 - Y(f.e[i]), 3, { fill: FDZ.col(z, i === f.i ? 'red' : 'orange') });
      MLZ.D.line(z.g, 24, 211, 634, 211, z.col.line, 1.5); MLZ.D.line(z.g, 24, Y(1.44), 634, Y(1.44), FDZ.col(z, 'red'), 1.5, [5, 4]); t(z, '1.44 %', 636, Y(1.44) - 9, { a: 'right', s: 10.5, c: 'red' });
      for (let i = 0; i < n; i += n > 12 ? 3 : 2) t(z, `${(i + 1) * 5}`, 24 + i * w + w / 2, 224, { a: 'center', s: 10, c: 'ink2' });
      cell(z, 30, 246, 190, 36, `hour: burn ${r2(f.long * 10)}`, f.L ? 'red' : 'green'); cell(z, 235, 246, 190, 36, `5 minutes: burn ${r2(f.e[f.i] * 10)}`, f.S ? 'red' : 'green'); cell(z, 440, 246, 190, 36, f.on ? 'the bell rings' : 'silent', f.on ? 'red' : 'green', { on: f.on, s: 13 });
      t(z, 'Minutes on the chart. Low bars are drawn a little higher than they are.', 330, 308, { a: 'center', s: 11, c: 'ink2' });
    }
  });

  const INC = {
    alone: { name: 'Everybody helps a bit', ev: [[0, 'Alarm', 'Orders fail. Asha is woken and starts to search alone.', 'tech'], [15, 'Two searches', 'Ben has seen it too and searches in the same place. Neither knows of the other.', 'tech'], [30, 'Two changes', 'Asha restarts the database pool while Ben switches a flag. Nobody can tell which one changed the picture.', 'tech'], [45, 'The boss calls', 'The boss calls Asha and asks for news. She stops searching for ten minutes.', 'talk'], [60, 'Support calls', 'Support has told customers nothing, because nobody told support anything.', 'talk'], [80, 'The release', 'Chandra joins by chance and says that there was a release just before the alarm.', 'tech'], [95, 'Undone', 'The release is taken back, and orders work again.', 'end']] },
    roles: { name: 'With roles', ev: [[0, 'Alarm', 'Orders fail. Asha is woken and looks at the four signals.', 'tech'], [5, 'Declared', 'She declares an incident. For now she leads it herself.', 'lead'], [10, 'Roles', 'Ben takes over the work on the system. Chandra writes to support and to the status page.', 'lead'], [15, 'What changed', 'Asha asks what has changed. The line of a release stands in the chart.', 'lead'], [20, 'Undo first', 'She decides to take the release back before anybody knows the reason.', 'tech'], [28, 'Undone', 'Orders work again. Chandra tells everybody.', 'end']] }
  };
  CW.trace('sdzinc', {
    title: 'The same fault, with and without roles',
    sub: 'A release has broken the orders. Play the same night twice. The minutes are invented, the pattern is common.',
    ask: 'Three good engineers work on one fault. Why can it take longer than with one?',
    rule: 'ONE LEADS, ONE REPAIRS, ONE TALKS. UNDO BEFORE YOU UNDERSTAND',
    take: f => `Orders were broken for ${last(f).m} minutes. ${last(f).roles ? 'Nobody was cleverer than before. Everybody knew what to do.' : 'One of them knew about the release, and nobody had asked.'}`,
    W: 660, H: 330,
    params: [{ k: 'm', label: 'How they work', type: 'select', v: 'alone', opts: Object.entries(INC).map(([k, v]) => [k, v.name]) }],
    tips: [{ t: 'Everybody helps a bit.', set: { m: 'alone' }, play: true }, { t: 'One leads, one repairs, one talks.', set: { m: 'roles' }, play: true }],
    frames(p) { return INC[p.m].ev.map(([m, n, s], i) => ({ i, m, ev: INC[p.m].ev, roles: p.m === 'roles', say: s, calc: `minute ${m}: ${n.toLowerCase()}` })); },
    paint(z, f) {
      const C = { tech: 'orange', talk: 'purple', lead: 'accent', end: 'green' }, X = m => 40 + 560 * m / 100;
      t(z, 'orders are broken', 40, 20, { s: 12, b: true, c: 'red' });
      MLZ.rr(z.g, X(0), 32, Math.max(4, X(f.m) - X(0)), 20, 5, { fill: FDZ.tint(z, 'red', 0.4), stroke: FDZ.col(z, 'red'), w: 1 });
      t(z, f.m + ' min', X(f.m) + 8, 43, { b: true, s: 13 });
      for (let i = 0; i <= f.i; i++) { const [m, n, , k] = f.ev[i], y = 66 + i * 34; MLZ.D.line(z.g, X(m), 54, X(m), y, z.col.line, 1, [3, 4]); const w = 116, x = Math.min(X(m), 536); cell(z, x, y, w, 26, n, C[k], { on: i === f.i, s: 12 }); }
      [['works on the system', 'orange'], ['talks', 'purple'], ['leads', 'accent'], ['over', 'green']].forEach(([n, c], i) => { MLZ.rr(z.g, 60 + i * 150, 312, 12, 12, 3, { fill: FDZ.tint(z, c, 0.42), stroke: FDZ.col(z, c), w: 1 }); t(z, n, 78 + i * 150, 319, { s: 11.5, c: 'ink2' }); });
    }
  });

  CW.trace('sdzdns', {
    title: 'An old plan wins a race',
    sub: 'A planner writes address plans. Two workers bring them to DNS. One of them is held up. This is the pattern that AWS described for 19 October 2025, with small numbers.',
    ask: 'Both workers check that they never bring an old plan. How can the old one win?',
    rule: 'A CHECK IS ONLY TRUE AT THE MOMENT WHEN IT IS MADE',
    take: f => last(f).safe ? 'The second look was made together with the writing, so there was no gap for the old plan.' : 'The permission had become old while the worker waited. Then the cleaner removed the plan that was in use.',
    W: 660, H: 330,
    params: [{ k: 'm', label: 'When is the check made', type: 'select', v: 'start', opts: [['start', 'Only at the start'], ['write', 'Again in the moment of writing']] }],
    tips: [{ t: 'The check is made only at the start.', set: { m: 'start' }, play: true }, { t: 'The check is made with the writing.', set: { m: 'write' }, play: true }],
    frames(p) {
      const safe = p.m === 'write', fr = [], s = { plans: [1], act: 1, a: '', b: '', dns: 'plan 1' }, go = (say, calc, o) => { Object.assign(s, { hot: '' }, o); fr.push({ ...s, plans: s.plans.slice(), safe, say, calc }); };
      go('Plan 1 is in use. The name of the service leads to its addresses.', 'DNS: plan 1', { hot: 'd' });
      go('The planner writes plan 2, because a load balancer was added.', 'new: plan 2', { plans: [1, 2], hot: 'p' });
      go('Worker A takes plan 2 and checks it. Plan 2 is newer than plan 1, so it may be used.', 'A: 2 > 1 ✓', { a: 'plan 2, allowed', hot: 'a' });
      go('Worker A is held up. Something else blocks it again and again.', 'A waits', { a: 'plan 2, waiting', hot: 'a' });
      go('The planner goes on and writes plans 3 and 4.', 'new: plans 3, 4', { plans: [1, 2, 3, 4], hot: 'p' });
      go('Worker B is quick. It takes plan 4, checks it and brings it to DNS.', 'B: 4 > 1 ✓, DNS: plan 4', { b: 'plan 4, done', act: 4, dns: 'plan 4', hot: 'b' });
      if (safe) go('Worker A is free again and looks once more. Plan 2 is not newer than plan 4, so it is thrown away.', 'A: 2 > 4 ✗', { a: 'plan 2, refused', hot: 'a' });
      else go('Worker A is free again. It trusts its old permission and writes plan 2 over plan 4.', 'DNS: plan 2', { a: 'plan 2, done', act: 2, dns: 'plan 2', hot: 'a' });
      go(safe ? 'Worker B tidies up and removes the old plans 1 and 2. Nobody uses them.' : 'Worker B tidies up and removes the old plans 1 and 2. Plan 2 is in use.', 'delete 1, 2', { plans: [3, 4], b: 'tidies up', dns: safe ? 'plan 4' : 'EMPTY', hot: 'b' });
      go(safe ? 'The name still leads to the addresses of plan 4.' : 'The name has no address any more. No program in the region can find the service.', safe ? 'DNS: plan 4 ✓' : 'DNS: nothing ✗', { hot: 'd' });
      return fr;
    },
    paint(z, f) {
      const N = (x, y, w, h, a, b, k, c) => FDZ.node(z, x, y, w, h, a, b, { on: f.hot === k, col: c });
      const P = N(14, 30, 150, 84, 'Planner', 'writes new plans', 'p', 'purple'), A = N(262, 14, 160, 62, 'Worker A', f.a || 'idle', 'a', 'orange'), B = N(262, 120, 160, 62, 'Worker B', f.b || 'idle', 'b', 'accent'), Dn = N(510, 62, 138, 74, 'DNS record', f.dns, 'd', f.dns === 'EMPTY' ? 'red' : 'green');
      FDZ.link(z, P, A, '', {}); FDZ.link(z, P, B, '', {}); FDZ.link(z, A, Dn, '', { col: 'orange' }); FDZ.link(z, B, Dn, '', { col: 'accent' });
      t(z, 'Plans in the store', 14, 222, { b: true });
      [1, 2, 3, 4].forEach((n, i) => { const has = f.plans.includes(n); cell(z, 14 + i * 130, 238, 118, 40, has ? 'plan ' + n : n <= 2 && f.plans.includes(4) ? 'deleted' : '', has ? (n === f.act ? 'green' : 'cv') : '', { on: has && n === f.act, dash: has ? undefined : [4, 4] }); });
      t(z, f.dns === 'EMPTY' ? 'The record points to a plan that does not exist' : `Green: plan ${f.act} is in use`, 330, 306, { a: 'center', s: 13, b: true, c: f.dns === 'EMPTY' ? 'red' : 'ink' });
    }
  });
})();
