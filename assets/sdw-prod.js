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

/* ================================================================ 7.3 safe deployments */
(() => {
  const { t, cell, nums, pl, last } = PRZ;

  CW.trace('sdzroll', {
    title: 'Three ways to change the servers',
    sub: 'Six servers carry the shop. V1 is the old version and V2 the new one. Four servers are enough for the usual crowd.',
    ask: 'A new version has to get onto six servers. What do the customers notice in the meantime?',
    rule: 'COUNT TWO THINGS: WHO CAN WORK, AND HOW FAST IS THE WAY BACK',
    take: f => ({ all: 'All at once is quick, and for a moment nobody is there. If V2 is bad, everybody has met it.', roll: 'Rolling needs no extra machines. Both versions work side by side for a while, and the way back is as long as the way there.', bg: 'Blue green needs twice the machines. The switch is one step, and so is the way back, as long as blue is still standing.' })[last(f).m],
    W: 660, H: 320,
    params: [{ k: 'm', label: 'The way', type: 'select', v: 'roll', opts: [['all', 'All at once'], ['roll', 'Rolling'], ['bg', 'Blue green']] }, { k: 'b', label: 'Rolling: servers per step', type: 'select', v: '2', opts: [['1', '1'], ['2', '2'], ['3', '3']] }],
    tips: [{ t: 'All six at the same moment.', set: { m: 'all' }, play: true }, { t: 'Rolling, two at a time.', set: { m: 'roll', b: '2' }, play: true }, { t: 'Rolling, three at a time.', set: { m: 'roll', b: '3' }, play: true }, { t: 'A second set of six.', set: { m: 'bg' }, play: true }],
    frames(p) {
      const m = p.m, A = Array(6).fill('V1'), B = m === 'bg' ? Array(6).fill('') : null, fr = []; let to = 'A';
      const go = (say, calc) => { const S = to === 'A' ? A : B, n = S.filter(x => x[0] === 'V').length; fr.push({ m, A: A.slice(), B: B && B.slice(), to, n, say, calc: `${calc}, at work ${n}` }); };
      go('All customers are served by V1.', 'start');
      if (m === 'all') { A.fill('…'); go('We stop all six. Nobody is left to answer.', 'stop 6'); A.fill('V2'); go('V2 has started everywhere. Each customer meets it at the same moment.', 'start 6'); }
      else if (m === 'roll') for (let i = 0, b = +p.b; i < 6; i += b) {
        for (let j = i; j < i + b; j++) A[j] = '…'; go(`${pl(b, 'server')} ${b === 1 ? 'leaves' : 'leave'} the balancer and ${b === 1 ? 'starts' : 'start'} again with V2.${6 - b < 4 ? ' Only three are left, and that is too few for the crowd.' : ''}`, `step ${i / b + 1}: stop ${b}`);
        for (let j = i; j < i + b; j++) A[j] = 'V2'; go(i + b < 6 ? 'They report that they are ready and get customers. V1 and V2 now work side by side.' : 'The last ones are ready. Only V2 is left.', `${i + b} of 6 are V2`);
      } else { B.fill('…'); go('We rent six more servers and start V2 there. No customer sees it.', 'build green'); B.fill('V2'); go('Green is ready. We try it ourselves, while blue still serves everybody.', 'test green'); to = 'B'; go('The balancer now sends everybody to green. This was a single step.', 'switch'); A.fill(''); go('After some quiet days we give blue back. From now on the quick way back is gone.', 'remove blue'); }
      return fr;
    },
    paint(z, f) {
      const row = (S, y, name, on) => { t(z, name, 14, y + 24, { b: true, w: 96, c: on ? 'accent' : 'ink2' }); S.forEach((v, i) => cell(z, 116 + i * 88, y, 78, 48, v === '…' ? 'starting' : v, v === 'V1' ? 'accent' : v === 'V2' ? 'green' : v ? 'orange' : '', { on: on && v[0] === 'V', s: v[0] === 'V' ? 15 : 11, dash: v[0] === 'V' ? undefined : [4, 4] })); };
      t(z, f.m === 'bg' ? `The balancer sends customers to ${f.to === 'A' ? 'blue' : 'green'}` : 'The balancer sends customers to all that are ready', 330, 22, { a: 'center', b: true });
      row(f.A, 48, f.m === 'bg' ? 'Blue' : 'Servers', f.to === 'A'); if (f.B) row(f.B, 116, 'Green', f.to === 'B');
      t(z, 'Servers at work', 14, 222, { b: true }); const X = v => 150 + v * 78;
      cell(z, 150, 206, 468, 32, '', ''); if (f.n) cell(z, 150, 206, f.n * 78, 32, `${f.n}`, f.n < 4 ? 'red' : 'green', { on: true, s: 14 });
      MLZ.D.line(z.g, X(4), 196, X(4), 250, FDZ.col(z, 'red'), 2, [5, 4]); t(z, 'needed: 4', X(4), 264, { a: 'center', s: 11.5, c: 'red' });
      const all = f.B ? f.A.concat(f.B) : f.A; t(z, `machines that we pay for: ${all.filter(Boolean).length}`, 330, 298, { a: 'center', s: 12.5, c: 'ink2' });
    }
  });

  CW.trace('sdzcan', {
    title: 'The canary against its sisters',
    sub: 'The old version fails in 0.5 percent of the requests. The shop gets 100 requests per second. We compare after each minute, with average luck.',
    ask: 'Four of 400 requests failed at the canary. Is this a fault or bad luck?',
    rule: 'STOP WHEN THE SURPLUS IS 3 TIMES THE USUAL SCATTER',
    take: f => { const l = last(f); return l.v ? `The canary was stopped after ${pl(l.i + 1, 'minute')}. By then about ${Math.round(l.e)} people had met an error.` : `After ${l.i + 1} minutes the surplus is still within the scatter. ${l.bad > 0.5 ? 'The fault exists, but it needs more requests or more time to be seen.' : 'There is no difference between the two.'}`; },
    W: 660, H: 320,
    params: [{ k: 's', label: 'Share of the canary', type: 'select', v: '5', opts: [['1', '1 %'], ['5', '5 %'], ['25', '25 %']] }, { k: 'e', label: 'The new version fails in', type: 'select', v: '1', opts: [['0.5', '0.5 %, like the old one'], ['0.7', '0.7 %'], ['1', '1 %'], ['2', '2 %'], ['5', '5 %']] }],
    tips: [{ t: 'Twice as many failures, canary of 5 percent.', set: { s: '5', e: '1' }, play: true }, { t: 'The same fault, canary of 1 percent.', set: { s: '1', e: '1' }, play: true }, { t: 'A small fault.', set: { s: '5', e: '0.7' }, play: true }, { t: 'A healthy version.', set: { s: '5', e: '0.5' }, play: true }],
    frames(p) {
      const per = 6000 * +p.s / 100, fr = [];
      for (let i = 0; i < 10; i++) {
        const n = per * (i + 1), u = n * 0.005, e = n * +p.e / 100, sd = Math.sqrt(n * 0.005 * 0.995), lim = u + 3 * sd, v = e >= lim - 1e-9;
        fr.push({ i, n, u, e, lim, v, bad: +p.e, hist: fr.map(q => [q.u, q.e, q.lim]).concat([[u, e, lim]]), say: v ? `Minute ${i + 1}. The errors are above the line. This is no bad luck any more, so we take the canary back.` : `Minute ${i + 1}. The canary has seen ${n.toLocaleString('en')} requests. ${+p.e > 0.5 ? 'The surplus could still be chance.' : 'Its errors are what we expect.'}`,
          calc: `${i + 1} min: ${SDZ.r(e, 1)} errors, usual ${SDZ.r(u, 1)}, limit ${SDZ.r(lim, 1)}${v ? ' ✗' : ''}` });
        if (v) break;
      }
      return fr;
    },
    paint(z, f) {
      const mx = Math.max(...f.hist.map(h => Math.max(h[1], h[2])), 6) * 1.1, X = i => 70 + i * 56, Y = v => 230 - 190 * v / mx, col = [['ink2', 0], ['red', 2], ['purple', 1]];
      MLZ.D.line(z.g, 56, 230, 640, 230, z.col.line, 1.5); MLZ.D.line(z.g, 56, 34, 56, 230, z.col.line, 1.5);
      col.forEach(([c, k]) => { for (let i = 0; i < f.hist.length; i++) { if (i) MLZ.D.line(z.g, X(i - 1), Y(f.hist[i - 1][k]), X(i), Y(f.hist[i][k]), FDZ.col(z, c), k === 1 ? 3 : 1.8, k === 1 ? undefined : [5, 4]); if (k === 1) MLZ.rr(z.g, X(i) - 4, Y(f.hist[i][1]) - 4, 8, 8, 4, { fill: FDZ.col(z, c) }); } });
      for (let i = 0; i < 10; i++) t(z, i + 1, X(i), 243, { a: 'center', s: 10.5, c: 'ink2' });
      t(z, 'errors at the canary, added up', 56, 18, { b: true });
      cell(z, 14, 262, 204, 36, `canary: ${SDZ.r(f.e, 1)}`, 'purple'); cell(z, 228, 262, 204, 36, `usual: ${SDZ.r(f.u, 1)}`, ''); cell(z, 442, 262, 204, 36, `limit: ${SDZ.r(f.lim, 1)}`, 'red', { on: f.v });
    }
  });

  CW.trace('sdzwave', {
    title: 'A release walks through 16 cells',
    sub: 'Each square is a cell, a complete small copy of the shop. The waves are 1, 1, 2, 4 and 8 cells. The fault is there from the first minute, but it needs some hours to show itself.',
    ask: 'How long should we wait between two waves?',
    rule: 'WAIT LONGER THAN A FAULT NEEDS TO SHOW ITSELF',
    take: f => { const l = last(f); return l.stop ? `The fault showed itself after ${l.show} hours, and ${l.n} of 16 cells had it by then.` : `The release has reached all 16 cells after ${l.h} hours, and nothing was wrong.`; },
    W: 660, H: 310,
    params: [{ k: 'b', label: 'Hours after the first cell', min: 0, max: 24, v: 12 }, { k: 'w', label: 'Hours after each later wave', min: 0, max: 24, v: 4 }, { k: 's', label: 'The fault shows after hours (0 = no fault)', min: 0, max: 48, v: 6 }],
    tips: [{ t: 'An hour between waves, the fault needs six.', set: { b: 1, w: 1, s: 6 }, play: true }, { t: 'Twelve hours after the first cell.', set: { b: 12, w: 4, s: 6 }, play: true }, { t: 'A slow leak that needs 20 hours.', set: { b: 12, w: 4, s: 20 }, play: true }, { t: 'A healthy release.', set: { b: 12, w: 4, s: 0 }, play: true }],
    frames(p) {
      const W = [1, 1, 2, 4, 8], fr = []; let n = 0, h = 0;
      for (let i = 0; i < 5; i++) {
        const from = n, wait = i ? p.w : p.b; n += W[i];
        fr.push({ n, from, h, show: p.s, say: `Hour ${h}. Wave ${i + 1} brings the release to ${pl(W[i], 'more cell').replace('1 more', 'one more')}.`, calc: `hour ${h}: ${n} of 16` });
        if (p.s && h + wait >= p.s) { fr.push({ n, from: 0, h: Math.max(h, p.s), show: p.s, stop: true, say: `Hour ${Math.max(h, p.s)}. The alarm of the first cell rings. The release stops, and ${n === 1 ? 'one cell goes' : n + ' cells go'} back.`, calc: `hour ${Math.max(h, p.s)}: stop, ${n} go back` }); break; }
        h += wait;
        if (i === 4) fr.push({ n, from: 16, h, show: p.s, say: p.s ? `Hour ${h}. We looked away too early. The fault will show itself in all 16 cells.` : `Hour ${h}. The last wave stayed calm. The release is finished.`, calc: `hour ${h}: done` });
      }
      const l = last(fr); if (p.s && !l.stop) fr.push({ ...l, h: p.s, stop: true, say: `Hour ${p.s}. Now it rings everywhere at once.`, calc: `hour ${p.s}: 16 of 16 are ill` });
      return fr;
    },
    paint(z, f) {
      for (let i = 0; i < 16; i++) { const x = 40 + (i % 8) * 74, y = 34 + (i >> 3) * 84, has = i < f.n; cell(z, x, y, 64, 70, `cell ${i + 1}`, has ? f.stop ? 'red' : 'green' : '', { on: has && i >= f.from && !f.stop }); }
      t(z, `Hour ${f.h}`, 40, 226, { b: true, s: 16 }); t(z, f.stop ? 'the alarm rings' : 'all looks well', 620, 226, { a: 'right', b: true, s: 14, c: f.stop ? 'red' : 'green' });
      SDZ.bar(z, 40, 248, 580, 26, f.n / 16, { col: f.stop ? 'red' : 'green' }); t(z, `${f.n} of 16 cells have the release`, 330, 292, { a: 'center', s: 12.5, c: 'ink2' });
    }
  });

  CW.trace('sdzflag', {
    title: 'The dial of a flag',
    sub: 'Twenty users. Each has a fixed number from 0 to 99, computed from the name of the flag and the user. A user is on if the number is below the dial.',
    ask: 'We turn the dial from 5 to 25 percent. Who is on now, and does anybody lose the new page?',
    rule: 'ON IF NUMBER(FLAG, USER) < DIAL',
    take: f => { const l = last(f); return l.d ? 'The dial only ever adds people when it goes up. Nobody is thrown back and forth between two pages.' : 'Zero switches the function off for everybody. No server had to start again.'; },
    W: 660, H: 310,
    params: [{ k: 'd', label: 'Positions of the dial', type: 'text', v: '5 25 50 100' }],
    tips: [{ t: 'Step by step to everybody.', set: { d: '5 25 50 100' }, play: true }, { t: 'Trouble at 50, so back to 0.', set: { d: '5 25 50 0' }, play: true }],
    frames(p) {
      const N = [62, 3, 47, 88, 21, 95, 34, 12, 71, 56, 8, 40, 99, 27, 66, 80, 1, 51, 18, 74]; let o = 0;
      return nums(p.d, 0, 100, 'Dial', 8).map((d, i) => { const on = N.filter(x => x < d).length, was = N.filter(x => x < o).length, f = { N, d, o, on, say: d >= o ? `The dial goes to ${d}. ${on - was} more people get the new page, and nobody loses it.` : `The dial goes back to ${d}. ${was - on} people see the old page again, at once.`, calc: `dial ${d}: ${on} of 20 are on` }; o = d; return f; });
    },
    paint(z, f) {
      f.N.forEach((n, i) => { const x = 24 + (i % 10) * 62, y = 24 + (i >> 1 >= 5 ? 74 : 0), on = n < f.d; cell(z, x, y, 54, 46, n, on ? 'green' : '', { on: on && n >= f.o, s: 15 }); t(z, 'user ' + (i + 1), x + 27, y + 58, { a: 'center', s: 10.5, c: 'ink2' }); });
      MLZ.D.line(z.g, 40, 220, 620, 220, z.col.line, 3); const X = v => 40 + 5.8 * v; if (f.d) MLZ.D.line(z.g, 40, 220, X(f.d), 220, FDZ.col(z, 'green'), 7);
      f.N.forEach(n => MLZ.rr(z.g, X(n) - 3, 217, 6, 6, 3, { fill: FDZ.col(z, n < f.d ? 'green' : 'ink2') }));
      MLZ.D.arrow(z.g, X(f.d), 254, X(f.d), 228, z.col.ink, 2.4); t(z, `dial ${f.d} %`, Math.max(60, Math.min(600, X(f.d))), 268, { a: 'center', b: true, s: 14 });
      t(z, `${f.on} of 20 users see the new page`, 330, 294, { a: 'center', s: 12.5, c: 'ink2' });
    }
  });

  const FILES = { good: ['A good file, 120 rules', 1, 1, 1], syntax: ['A file that cannot be read', 0, 0, 0], big: ['A file with 240 rules, room for 200', 1, 0, 0], wrong: ['Fits, but blocks good customers', 1, 1, 0] };
  CW.trace('sdzgate', {
    title: 'A settings file on its way to 1,000 servers',
    sub: 'Choose a file and the protections on its way. The numbers are invented, the kinds of faults are not.',
    ask: 'Nobody changed the program. Can a file of settings bring down 1,000 servers?',
    rule: 'CHECK IT, SEND IT IN STEPS, KEEP THE LAST GOOD ONE',
    take: f => { const l = last(f); return l.res; },
    W: 660, H: 320,
    params: [{ k: 'f', label: 'The file', type: 'select', v: 'big', opts: Object.entries(FILES).map(([k, v]) => [k, v[0]]) },
      { k: 'p', label: 'Protections', type: 'select', v: 'form', opts: [['none', 'None'], ['form', 'A check of the form only'], ['keep', 'Form, and servers keep the last good file'], ['steps', 'Real code as check, steps, last good file']] }],
    tips: [{ t: 'Too many rules, only the form is checked.', set: { f: 'big', p: 'form' }, play: true }, { t: 'Servers keep the last good file.', set: { f: 'big', p: 'keep' }, play: true }, { t: 'All protections.', set: { f: 'big', p: 'steps' }, play: true }, { t: 'A file that fits and is still wrong.', set: { f: 'wrong', p: 'steps' }, play: true }],
    frames(p) {
      const [name, form, fits, right] = FILES[p.f], fr = [], c = { name, p: p.p, at: 0, got: 0, down: 0, gate: '' }, go = (say, calc, o) => { Object.assign(c, o); fr.push({ ...c, say, calc }); };
      go('A tool has made a new file and wants to send it.', 'new file', {});
      if (p.p !== 'none') {
        const ok = p.p === 'steps' ? form && fits : form;
        go(ok ? p.p === 'steps' ? 'The check runs the same code that the servers use. The file passes.' : 'The check looks at the form. The file is well formed and passes.' : p.p === 'steps' ? 'The check runs the same code that the servers use, and it fails here, on one machine.' : 'The check cannot read the file and throws it away.', ok ? 'check ✓' : 'check ✗', { at: 1, gate: ok ? 'passed' : 'refused' });
        if (!ok) { go('Nothing is sent. All servers go on with the file of yesterday.', '0 of 1,000 reached', { res: 'The file was stopped at the gate, before any customer could notice.' }); return fr; }
      }
      const eat = (n, all) => { const crash = !fits || !form, keep = p.p === 'keep' || p.p === 'steps', bad = crash ? !keep : !right; return { got: n, down: bad ? n : 0, crash, keep }; };
      if (p.p === 'steps') {
        const e = eat(10); go(e.down ? 'Ten servers get it first. The number of refused customers jumps there.' : 'Ten servers get it first. Their numbers stay normal.', `10 of 1,000`, { at: 2, ...e });
        if (e.down) { go('The step stops, and the ten go back to the last good file.', 'back', { got: 10, down: 0, res: 'No check could know that this file is wrong. The first step noticed it with 10 servers in place of 1,000.' }); return fr; }
        go('Then 100 servers, then all.', '1,000 of 1,000', { at: 3, ...eat(1000), res: 'A good file takes some minutes longer. That is the whole price.' }); return fr;
      }
      const e = eat(1000);
      go('The file goes to all servers within seconds.', '1,000 of 1,000', { at: 2, got: 1000, down: 0 });
      go(e.crash ? e.keep ? 'The servers cannot use it. They raise an alarm and keep the last good file.' : 'Each server reads it and stops, because it does not know what to do.' : right ? 'Each server reads it and goes on.' : 'Each server reads it and turns good customers away.', e.down ? '1,000 down ✗' : e.crash ? 'alarm, 0 down ✓' : '0 down ✓',
        { at: 3, ...e, res: e.down ? 'All servers fell in the same second. A second copy of a server is no help against a file that reaches both.' : e.crash ? 'The file was useless everywhere, and no customer noticed. Now somebody has time to look for the cause.' : 'A good file does no harm in any case. This is why missing protections are noticed so late.' });
      return fr;
    },
    paint(z, f) {
      t(z, f.name, 330, 22, { a: 'center', b: true, s: 13.5 });
      const L = [['made', ''], [f.p === 'none' ? 'no check' : f.p === 'steps' ? 'real code' : 'form check', f.gate], [f.p === 'steps' ? '10 servers' : 'sent', ''], ['1,000 servers', '']];
      L.forEach(([n, g], i) => { const x = 14 + i * 162, on = f.at >= i && !(f.gate === 'refused' && i > 1), c = i === 1 && f.p === 'none' ? '' : on ? i === 1 && g === 'refused' ? 'red' : i > 1 && f.down ? 'red' : 'green' : ''; cell(z, x, 48, 146, 54, n, c, { on: f.at === i, dash: c ? undefined : [4, 4], s: 13 }); if (i < 3) MLZ.D.arrow(z.g, x + 147, 75, x + 161, 75, z.col.ink2, 1.6); });
      for (let i = 0; i < 100; i++) { const x = 80 + (i % 25) * 20, y = 130 + Math.floor(i / 25) * 26, got = i < f.got / 10; MLZ.rr(z.g, x, y, 16, 20, 3, { fill: got ? FDZ.tint(z, f.down ? 'red' : 'green', 0.6) : z.col.surf, stroke: got ? FDZ.col(z, f.down ? 'red' : 'green') : z.col.line, w: 1 }); }
      t(z, 'Each small box stands for ten servers.', 330, 246, { a: 'center', s: 11, c: 'ink2' });
      cell(z, 60, 264, 260, 38, `got the file: ${f.got.toLocaleString('en')}`, f.got ? 'accent' : '', { s: 13 }); cell(z, 340, 264, 260, 38, `harm customers: ${f.down.toLocaleString('en')}`, f.down ? 'red' : 'green', { s: 13, on: f.down > 0 });
    }
  });
})();

/* ================================================================ 7.4 data migrations */
(() => {
  const { t, cell, nums, pl, last } = PRZ;

  /* rows: [name in the old column, name in the new column]. '' is an empty cell */
  const PH = ['Start', 'Add the column', 'Write both', 'Copy old rows', 'Read the new one', 'Write only the new one', 'Drop the old column'];
  CW.trace('sdzphase', {
    title: 'How far can we go back?',
    sub: 'A column name becomes full_name in six steps, and one customer arrives after each step. Then a fault is found and we want the oldest program back, the one that knows only name.',
    ask: 'After which step is the way back closed?',
    rule: 'AS LONG AS THE OLD PLACE IS COMPLETE, YOU CAN GO BACK',
    take: f => { const l = last(f); return l.miss === 0 ? 'The old column was complete, so the old program found every name.' : l.gone ? 'The old column does not exist any more. Only a backup or a new copy in the other direction helps.' : `The old program would miss ${pl(l.miss, 'name')}. From the moment at which the old column is no longer written, each new customer makes the way back worse.`; },
    W: 660, H: 330,
    params: [{ k: 's', label: 'The fault is found after step', type: 'select', v: '4', opts: PH.slice(1).map((n, i) => [String(i + 1), `${i + 1}: ${n}`]) }],
    tips: [{ t: 'Found while reading the new column.', set: { s: '4' }, play: true }, { t: 'Found when only the new one is written.', set: { s: '5' }, play: true }, { t: 'Found after the old column is gone.', set: { s: '6' }, play: true }],
    frames(p) {
      const R = [['Asha', null], ['Ben', null]], NEW = ['Chen', 'Dina', 'Emil', 'Fay', 'Gita', 'Hari'], fr = [], S = +p.s; let hasNew = false, hasOld = true;
      const go = (i, say, calc, o = {}) => fr.push({ i, rows: R.map(r => r.slice()), hasNew, hasOld, say, calc, ...o });
      go(0, 'The table has a column name. All programs read and write it.', 'start');
      for (let i = 1; i <= S; i++) {
        if (i === 1) { hasNew = true; R.forEach(r => { r[1] = ''; }); }
        if (i === 3) R.forEach(r => { if (!r[1]) r[1] = r[0]; });
        if (i === 6) hasOld = false;
        const n = NEW[i - 1]; R.push([i < 5 ? n : '', i < 2 ? '' : n]);
        go(i, ['', `The new column is there and empty. ${n} is written only to the old one.`, `New programs write both columns. ${n} is in both.`, `The empty cells are filled. ${n} is in both as usual.`, `Programs read the new column and still write both. ${n} is in both.`, `Programs write only the new column. The old cell of ${n} stays empty.`, `The old column is dropped. ${n} is only in the new one.`][i], `step ${i} ✓`);
      }
      const miss = hasOld ? R.filter(r => !r[0]).length : R.length;
      go(S, !hasOld ? 'A fault! The old program asks for the column name, and there is none.' : miss ? `A fault! The old program comes back and finds ${pl(miss, 'empty cell')}.` : 'A fault! The old program comes back and finds every name.', miss ? 'way back: closed ✗' : 'way back: open ✓', { back: true, miss, gone: !hasOld });
      return fr;
    },
    paint(z, f) {
      PH.slice(1).forEach((n, i) => cell(z, 12, 12 + i * 50, 196, 40, `${i + 1}  ${n}`, i < f.i ? 'accent' : '', { on: i === f.i - 1, s: 12 }));
      const hx = [250, 450]; ['name', 'full_name'].forEach((n, k) => t(z, n, hx[k] + 80, 22, { a: 'center', b: true, c: f.back && k === 0 ? 'red' : 'ink' }));
      f.rows.forEach((r, i) => { const y = 38 + i * 30; [0, 1].forEach(k => { const has = k ? f.hasNew : f.hasOld; if (has) cell(z, hx[k], y, 160, 25, r[k] || 'empty', r[k] ? 'green' : 'orange', { on: f.back && k === 0 && !r[k] }); else if (!i) t(z, k ? 'not there yet' : 'dropped', hx[k] + 80, y + 14, { a: 'center', s: 12, c: 'ink2' }); }); });
      if (f.back) cell(z, 230, 286, 416, 34, f.miss ? 'the old program is lost' : 'the old program works again', f.miss ? 'red' : 'green', { on: true, s: 14 });
    }
  });

  CW.trace('sdzqueue', {
    title: 'The queue in front of a table',
    sub: 'A report reads the table. After 10 seconds our change arrives. Then a customer comes every 5 seconds and only wants to read. The change itself needs almost no time.',
    ask: 'Readers do not disturb each other. Why does the whole shop stand still?',
    rule: 'WHO COMES LATER WAITS BEHIND THE ONE WHO IS WAITING',
    take: f => { const l = last(f); return l.lim ? 'The change gave up its place each time, and nobody had to wait long. It got its turn when the report was finished.' : `${pl(l.wait, 'customer')} had to wait, although the change took no time. They waited for the report, because the change stood in between.`; },
    W: 660, H: 330,
    params: [{ k: 'r', label: 'The report lasts, seconds', min: 15, max: 50, step: 5, v: 40 }, { k: 'l', label: 'Patience of the change', type: 'select', v: '0', opts: [['0', 'waits without a limit'], ['1', 'lock_timeout of 1 second, then again']] }],
    tips: [{ t: 'The change waits without a limit.', set: { r: 40, l: '0' }, play: true }, { t: 'The change gives up after a second and tries again.', set: { r: 40, l: '1' }, play: true }, { t: 'A short report.', set: { r: 15, l: '0' }, play: true }],
    frames(p) {
      const lim = p.l === '1', fr = [], q = [], served = []; let wait = 0, tries = 0, k = 0;
      const go = (s, say, calc, o = {}) => fr.push({ s, q: q.slice(), served: served.slice(), wait, lim, tries, rep: s < p.r, say, calc, ...o });
      go(0, 'The report begins. It holds the weak lock of a reader.', '0 s: report reads');
      go(5, 'A customer reads too. Two readers fit together.', '5 s: customer reads', { side: 'customer' });
      for (let s = 10; s <= p.r; s += 5) {
        if (s === p.r) {
          if (!lim) { go(s, 'The report ends. Now the change gets the table and is done at once.', `${s} s: change ✓`, { chg: true }); served.push(...q.filter(x => x !== 'change')); q.length = 0; go(s, `All ${wait} customers get their answers at the same moment.`, `${s} s: ${wait} served together`); }
          else { tries++; go(s, 'The report ends. The next try of the change finds the table free.', `${s} s: change ✓, try ${tries}`, { chg: true }); }
          break;
        }
        if (s === 10 && !lim) { q.push('change'); go(s, 'The change needs the table for itself. It has to wait for the report, and it stands in the queue.', '10 s: change waits'); continue; }
        if (lim && s % 10 === 0) { tries++; go(s, 'The change waits for one second, gives up and leaves the queue.', `${s} s: try ${tries} given up`, { gave: true }); continue; }
        k++;
        if (lim) { go(s, 'A customer reads beside the report. Nobody stands in between.', `${s} s: customer reads`, { side: 'customer' }); served.push('customer ' + k); }
        else { q.push('customer ' + k); wait++; go(s, 'A customer wants to read. He would fit to the report, but the change is in front of him.', `${s} s: ${pl(wait, 'customer')} waiting`); }
      }
      return fr;
    },
    paint(z, f) {
      t(z, `${f.s} seconds`, 330, 20, { a: 'center', b: true, s: 15 });
      cell(z, 14, 46, 260, 130, '', 'cv'); t(z, 'Inside: allowed to use the table', 144, 64, { a: 'center', b: true, s: 12 });
      if (f.rep) cell(z, 28, 84, 110, 64, 'report', 'accent', { on: true, s: 13 }); if (f.side) cell(z, 150, 84, 110, 64, f.side, 'green', { s: 13 }); if (f.chg) cell(z, 28, 84, 232, 64, 'change, alone', 'orange', { on: true, s: 14 });
      if (!f.rep && !f.chg) t(z, 'free', 144, 116, { a: 'center', c: 'ink2', s: 13 });
      t(z, 'The queue, first one on the left', 300, 64, { b: true, s: 12 });
      f.q.forEach((x, i) => cell(z, 300 + (i % 4) * 88, 84 + (i >> 2) * 44, 82, 36, x, x === 'change' ? 'orange' : 'red', { on: x === 'change' })); if (!f.q.length) t(z, f.gave ? 'the change has left again' : 'empty', 300, 104, { c: f.gave ? 'orange' : 'ink2', s: 13 });
      cell(z, 14, 214, 200, 44, `customers waiting: ${f.q.filter(x => x !== 'change').length}`, f.q.length > 1 ? 'red' : 'green', { s: 13 }); cell(z, 230, 214, 200, 44, `had to wait so far: ${f.wait}`, f.wait ? 'red' : 'green', { s: 13 }); cell(z, 446, 214, 200, 44, f.lim ? `tries of the change: ${f.tries}` : 'one long wait', 'orange', { s: 13 });
      t(z, 'Readers share the table. The change needs it alone, for one moment.', 330, 294, { a: 'center', s: 12, c: 'ink2', w: 640 });
    }
  });

  CW.trace('sdzfill', {
    title: 'Filling 24 rows, in one go or in portions',
    sub: 'Each square is a row, and filling one takes a second. A customer wants to change one of them. He comes in second 3. A red square is a row that the copying job has locked.',
    ask: 'The work is the same. Why does it matter how we cut it?',
    rule: 'A LOCK LASTS UNTIL THE COMMIT, NOT UNTIL THE ROW IS DONE',
    take: f => `The customer waited ${pl(last(f).w, 'second')}. ${last(f).w > 8 ? 'His row had been finished long before, but the lock stays until the whole transaction ends.' : 'Each commit sets a few rows free, so nobody waits longer than one portion.'}`,
    W: 660, H: 320,
    params: [{ k: 'b', label: 'Rows in a portion', type: 'select', v: '24', opts: [['24', '24, all in one go'], ['8', '8'], ['4', '4'], ['2', '2']] }, { k: 'c', label: 'Row that the customer wants', min: 1, max: 24, v: 2 }],
    tips: [{ t: 'Everything in one transaction.', set: { b: '24', c: 2 }, play: true }, { t: 'Portions of four.', set: { b: '4', c: 2 }, play: true }, { t: 'A row that is not yet touched.', set: { b: '4', c: 20 }, play: true }],
    frames(p) {
      const b = +p.b, fr = []; let w = 0, done = false;
      for (let s = 0; s <= 24; s++) {
        const com = Math.floor(s / b) * b, locked = p.c > com && p.c <= s, here = s >= 3; if (here && !done) { if (locked) w++; else done = true; }
        const key = s === 0 || s === 3 || s % b === 0 || s === 24 || (b === 24 && s % 4 === 0) || s === p.c;
        if (key) fr.push({ s, com, c: p.c, here, wait: here && !done, w, done, b, say: s === 0 ? `The job begins with portions of ${b}.` : here && !done ? `Second ${s}. The customer wants row ${p.c}, but the job still holds it.` : s === 24 ? 'All rows are filled, and the last lock is gone.' : s % b === 0 ? `Second ${s}. Commit. ${here ? 'The rows of this portion are free, and the customer is served.' : 'These rows are free again.'}` : here ? `Second ${s}. The customer has changed row ${p.c}. It was free.` : `Second ${s}. The rows are filled one after another, and each stays locked.`, calc: `${s} s: filled ${s}, locked ${s - com}` });
      }
      return fr;
    },
    paint(z, f) {
      for (let i = 1; i <= 24; i++) { const x = 28 + ((i - 1) % 8) * 77, y = 16 + ((i - 1) >> 3) * 60, fl = i <= f.s, lk = i > f.com && i <= f.s; cell(z, x, y, 66, 48, i === f.c && f.here ? `${i} ←` : i, fl ? lk ? 'red' : 'green' : '', { on: lk || (i === f.c && f.here), s: 14 }); }
      cell(z, 28, 212, 190, 42, `filled: ${f.s} of 24`, 'green', { s: 13 }); cell(z, 235, 212, 190, 42, `locked: ${f.s - f.com}`, f.s > f.com ? 'red' : 'green', { s: 13 }); cell(z, 442, 212, 190, 42, !f.here ? 'no customer yet' : f.wait ? `customer waits: ${f.w} s` : `served, waited ${f.w} s`, f.wait ? 'red' : f.here ? 'green' : '', { s: 13, on: f.wait });
      t(z, 'Green: filled and free. Red: filled, but locked until the commit. The arrow marks the row of the customer.', 330, 288, { a: 'center', s: 11.5, c: 'ink2', w: 640 });
    }
  });

  const PLAY = { calm: ['A old', 'A new', 'B old', 'B new'], cross: ['A old', 'B old', 'B new', 'A new'], crash: ['A old', 'stop'] };
  CW.trace('sdztwo', {
    title: 'Two stores and two customers',
    sub: 'A sets the price to 10, and B sets it to 20. The program has to bring both changes to the old store and to the new one.',
    ask: 'Every write succeeded. Why do the two stores say different things?',
    rule: 'TWO WRITERS NEED ONE ORDER, AND ONE PLACE THAT DECIDES IT',
    take: f => { const l = last(f); return l.cdc ? 'The old store decided the order, wrote it down, and the copy followed the diary. It is a little late and never crooked.' : l.o === l.n ? 'This time the order was the same in both stores. It was luck, and nobody guarantees it.' : 'Both stores are content with themselves, and they disagree for ever. Only a comparison will find it.'; },
    W: 660, H: 320,
    params: [{ k: 'w', label: 'The way', type: 'select', v: 'dual', opts: [['dual', 'The program writes both'], ['cdc', 'Copy from the diary of the old store']] }, { k: 'o', label: 'What happens', type: 'select', v: 'cross', opts: [['calm', 'One after the other'], ['cross', 'A is overtaken'], ['crash', 'The program dies in the middle']] }],
    tips: [{ t: 'A is overtaken between its two writes.', set: { w: 'dual', o: 'cross' }, play: true }, { t: 'The program dies in the middle.', set: { w: 'dual', o: 'crash' }, play: true }, { t: 'The same race, copied from the diary.', set: { w: 'cdc', o: 'cross' }, play: true }],
    frames(p) {
      const V = { A: 10, B: 20 }, s = { o: 5, n: 5, log: [], hot: '', dead: false }, fr = [], cdc = p.w === 'cdc', go = (say, calc, o) => { Object.assign(s, { hot: '' }, o); fr.push({ ...s, log: s.log.slice(), cdc, say, calc }); };
      go('Both stores know the price 5.', 'old 5, new 5', {});
      for (const x of PLAY[p.o]) {
        if (x === 'stop') { go(cdc ? 'The program dies. It has nothing left to do for the new store.' : 'The program dies before its second write. Nobody will ever repeat it.', 'program dies', { dead: true }); continue; }
        const [who, where] = x.split(' ');
        if (where === 'old') { s.log.push(who + ' ' + V[who]); go(`${who} writes ${V[who]} into the old store.${cdc ? ' The store notes it in its diary.' : ''}`, `old ← ${V[who]}`, { o: V[who], hot: who + 'o' }); }
        else if (!cdc) go(`${who} writes ${V[who]} into the new store.${p.o === 'cross' && who === 'A' ? ' It comes late and covers the newer value of B.' : ''}`, `new ← ${V[who]}`, { n: V[who], hot: who + 'n' });
      }
      if (cdc) s.log.slice().forEach((e, i) => go(`The copier reads entry ${i + 1} and writes ${e.split(' ')[1]} into the new store.`, `new ← ${e.split(' ')[1]}`, { n: +e.split(' ')[1], hot: 'c', read: i + 1 }));
      go(s.o === s.n ? 'Both stores say the same.' : `The old store says ${s.o} and the new one says ${s.n}. There was no error message.`, `old ${s.o}, new ${s.n} ${s.o === s.n ? '✓' : '✗'}`, { end: true });
      return fr;
    },
    paint(z, f) {
      const N = (x, y, w, h, a, b, on, c) => FDZ.node(z, x, y, w, h, a, b, { on, col: c }), bad = f.end && f.o !== f.n;
      const A = N(14, 30, 130, 60, 'Program for A', 'wants 10', f.hot[0] === 'A', f.dead ? 'red' : 'accent'), B = N(14, 190, 130, 60, 'Program for B', 'wants 20', f.hot[0] === 'B', 'purple');
      const O = N(490, 30, 156, 66, 'Old store', `price ${f.o}`, f.hot.endsWith('o'), bad ? 'red' : 'green'), M = N(490, 190, 156, 66, 'New store', `price ${f.n}`, f.hot.endsWith('n') || f.hot === 'c', bad ? 'red' : 'green');
      FDZ.link(z, A, O, '', { col: 'accent' }); FDZ.link(z, B, O, '', { col: 'purple' });
      if (!f.cdc) { FDZ.link(z, A, M, '', { col: 'accent' }); FDZ.link(z, B, M, '', { col: 'purple' }); }
      else { MLZ.D.arrow(z.g, 568, 98, 568, 188, FDZ.col(z, 'orange'), 2.4); t(z, 'diary: ' + (f.log.join(', ') || 'empty'), 558, 143, { a: 'right', b: true, s: 12.5, c: 'orange' }); }
      t(z, f.dead ? 'the program for A has died' : f.end ? bad ? 'the two stores disagree' : 'the two stores agree' : ' ', 330, 296, { a: 'center', b: true, s: 14, c: bad ? 'red' : 'ink' });
    }
  });

  CW.trace('sdzdrill', {
    title: 'Finding the one crooked row',
    sub: 'Two copies of a table with 16 rows. Type which rows differ. We compare one short sum for a whole range and look closer only where the sums differ.',
    ask: 'Do we have to send all rows over the network to find the wrong one?',
    rule: 'SAME SUM: LEAVE IT. DIFFERENT SUM: CUT IT IN HALF',
    take: f => { const l = last(f); return `${l.k} sums were compared for 16 rows. With a million rows and one difference it would be about 41.`; },
    W: 660, H: 320,
    params: [{ k: 'd', label: 'Rows that differ (1 to 16)', type: 'text', v: '6' }],
    tips: [{ t: 'One crooked row.', set: { d: '6' }, play: true }, { t: 'Two neighbours.', set: { d: '6 7' }, play: true }, { t: 'Four rows, far apart.', set: { d: '2 6 11 15' }, play: true }],
    frames(p) {
      const D = new Set(nums(p.d, 1, 16, 'Rows', 8)), fr = [], seen = []; let q = [[1, 16]];
      while (q.length) { const nx = []; for (const [a, b] of q) { const bad = [...D].some(x => x >= a && x <= b); seen.push([a, b, bad]); const m = (a + b) >> 1; if (bad && a < b) nx.push([a, m], [m + 1, b]); fr.push({ seen: seen.slice(), k: seen.length, say: bad ? a === b ? `Row ${a} is different. We have found one.` : `Rows ${a} to ${b} have different sums. We cut the range in half.` : `${a === b ? `Row ${a} has` : `Rows ${a} to ${b} have`} the same sum. We need not look inside.`, calc: `${a === b ? a : a + ' to ' + b}: ${bad ? 'different' : 'same ✓'}` }); } q = nx; }
      return fr;
    },
    paint(z, f) {
      const X = i => 18 + (i - 1) * 39; f.seen.forEach(([a, b, bad], i) => { const d = Math.round(Math.log2(16 / (b - a + 1))); cell(z, X(a), 14 + d * 50, (b - a + 1) * 39 - 5, 40, b - a > 1 ? `${a} to ${b}` : a === b ? a : `${a}, ${b}`, bad ? 'red' : 'green', { on: i === f.seen.length - 1, s: 12 }); });
      t(z, `sums compared: ${f.k}`, 330, 284, { a: 'center', b: true, s: 14 }); t(z, 'Green ranges are equal in both copies. Red ones hide a difference.', 330, 306, { a: 'center', s: 11.5, c: 'ink2' });
    }
  });
})();
