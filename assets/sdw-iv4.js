/* ===== System Design, section 8 Interviews: animations of 8.13 (object oriented design and patterns, sdpat...),
   8.14 (low level design, sdlld...), 8.15 (staff level, sdstf...) and 8.16 (mock interviews, sdmck...). The case chapters
   use assets/sdw-iv.js, sdw-iv2.js and sdw-iv3.js, and this file does not need them.
   Helpers: SDZ, FDZ and PZ4 below.
     PZ4.t(z, text, x, y, o)               one line of text, middle aligned on y. o.a, o.s, o.b, o.c, o.w (fits into w)
     PZ4.cell(z, x, y, w, h, text, col, o) a small box with a centred label, coloured when col is given. o.on, o.s, o.dash
     PZ4.words(text, allowed, max, what)   the reader's words, checked against a list
     PZ4.nums(text, max, hi, what)         the reader's whole numbers from 0 to hi
     PZ4.eur(cents)                        '6.50'
     PZ4.last(list) ===== */
const PZ4 = (() => {
  const { D } = MLZ;
  const t = (z, s, x, y, o = {}) => D.text(z.g, String(s), x, y, { a: o.a, bl: 'middle', s: o.w ? MLZ.fit(z.g, String(s), o.w, o.s || 12, { b: o.b }) : (o.s || 12), b: o.b, c: o.c ? FDZ.col(z, o.c) : z.col.ink });
  function cell(z, x, y, w, h, s, col, o = {}) {
    MLZ.rr(z.g, x, y, w, h, 7, { fill: z.col.surf });
    MLZ.rr(z.g, x, y, w, h, 7, { fill: col ? FDZ.tint(z, col, o.on ? 0.42 : 0.18) : z.col.surf, stroke: col ? FDZ.col(z, col) : z.col.line, w: o.on ? 2.4 : 1, dash: o.dash });
    if (s !== '' && s !== undefined) t(z, s, x + w / 2, y + h / 2 + 1, { a: 'center', s: o.s || 12, b: true, w: w - 8 });
  }
  function words(text, allowed, max, what) {
    const v = String(text).toLowerCase().split(/[\s,]+/).filter(Boolean), bad = v.find(w => !allowed.includes(w));
    if (bad) throw new Error(`${what}: I do not know the word ${bad}. Use ${allowed.join(', ')}.`);
    if (!v.length || v.length > max) throw new Error(`${what}: write 1 to ${max} words from this list: ${allowed.join(', ')}.`);
    return v;
  }
  function nums(text, max, hi, what) {
    const v = String(text).split(/[\s,]+/).filter(Boolean).map(Number);
    if (!v.length || v.length > max || v.some(x => !Number.isInteger(x) || x < 0 || x > hi)) throw new Error(`${what}: write 1 to ${max} whole numbers from 0 to ${hi} with spaces between them.`);
    return v;
  }
  const eur = c => (c < 0 ? '−' : '') + (Math.abs(c) / 100).toFixed(2);
  return { t, cell, words, nums, eur, last: a => a[a.length - 1] };
})();

/* ================================================================ 8.13 object oriented design and patterns */
(() => {
  const { t, cell, words, eur, last } = PZ4;

  const ACTS = { top: ['The cashier loads 5.00 onto the card.', 500], lunch: ['The canteen takes 6.50 for a lunch.', -650], snack: ['The kiosk takes 2.50 for a snack.', -250], slip: ['A new piece of code has a sign the wrong way round. It wants to load minus 9.00.', -900] };
  CW.trace('sdpatcard', {
    title: 'Who may touch the money',
    sub: 'A lunch card holds 12.00. Several parts of the program want to change it. Type what happens: top, lunch, snack, slip. Then choose whether the number lies open or sits behind an object that checks each wish.',
    ask: 'Three programmers write three correct pieces of code. Why is the card at minus 5.00 in the evening?',
    rule: 'DATA AND THE RULES THAT PROTECT IT LIVE IN ONE PLACE',
    take: f => { const l = last(f); return l.m === 'open' ? (l.low < 0 ? `The balance fell to ${eur(l.low)}. No single line was forbidden, because the rule was written nowhere.` : 'It went well this time. Nothing would have stopped it from going wrong.') : `${l.no} of ${l.A.length} wishes ${l.no === 1 ? 'was' : 'were'} refused, and the balance was never below zero. The rule is written once and holds for everybody.`; },
    W: 660, H: 300,
    params: [{ k: 'a', label: 'What happens', type: 'text', v: 'lunch lunch top slip' }, { k: 'm', label: 'The number', type: 'select', v: 'open', opts: [['open', 'lies open'], ['guard', 'sits inside an object']] }],
    tips: [{ t: 'Open data and a busy day.', set: { a: 'lunch lunch top slip', m: 'open' }, play: true }, { t: 'The same day with an object in between.', set: { a: 'lunch lunch top slip', m: 'guard' }, play: true }, { t: 'A quiet day.', set: { a: 'snack snack top lunch', m: 'open' }, play: true }],
    frames(p) {
      const A = words(p.a, Object.keys(ACTS), 8, 'What happens'); let b = 1200, low = b, no = 0;
      const fr = [{ m: p.m, A, k: -1, b, low, no, say: p.m === 'open' ? 'The balance is a plain number that every part of the program can reach.' : 'The balance is inside the object. The outside can only ask for pay or top up.', calc: `balance ${eur(b)}` }];
      A.forEach((a, k) => {
        const [s, d] = ACTS[a], ok = p.m === 'open' || (a !== 'slip' && b + d >= 0), was = b;
        if (ok) b += d; else no++; low = Math.min(low, b);
        fr.push({ m: p.m, A, k, b, low, no, ok, say: `${s} ${ok ? (b < 0 ? 'The number is changed, and nobody notices that it is below zero.' : 'The balance changes.') : a === 'slip' ? 'The object loads only amounts above zero, so it says no.' : 'There is not enough on the card, so the object says no.'}`, calc: ok ? `${eur(was)} ${d < 0 ? '−' : '+'} ${eur(Math.abs(d))} = ${eur(b)}` : `${eur(was)} stays ✗` });
      });
      return fr;
    },
    paint(z, f) {
      const a = f.k >= 0 ? f.A[f.k] : '', from = [['top', 'cashier'], ['lunch', 'canteen'], ['snack', 'kiosk'], ['slip', 'new code']];
      const card = { x: 430, y: 84, w: 200, h: 112 }, g = f.m === 'guard';
      from.forEach(([k, n], i) => { const y = 26 + i * 58, me = { x: 20, y, w: 120, h: 40 }; cell(z, 20, y, 120, 40, n, k === a ? 'accent' : '', { on: k === a }); if (k === a) FDZ.link(z, me, g ? { x: 290, y: 120, w: 90, h: 40 } : card, '', { col: f.ok ? 'green' : 'red' }); });
      if (g) { cell(z, 290, 96, 90, 88, 'checks', f.k >= 0 && !f.ok ? 'red' : 'green', { on: true, s: 14 }); if (f.ok) FDZ.link(z, { x: 290, y: 120, w: 90, h: 40 }, card, '', { col: 'green' }); }
      cell(z, card.x, card.y, card.w, card.h, '', f.b < 0 ? 'red' : 'purple', { on: true });
      t(z, 'lunch card', 530, 108, { a: 'center', s: 13, b: true }); t(z, eur(f.b), 530, 150, { a: 'center', s: 30, b: true, c: f.b < 0 ? 'red' : 'ink' });
      if (g) t(z, 'the outside cannot reach the number', 530, 214, { a: 'center', s: 12, c: 'ink2', w: 220 });
      const w = Math.min(100, 620 / f.A.length); f.A.forEach((e, i) => { if (i <= f.k) cell(z, 20 + i * w, 258, w - 6, 28, e, 'accent', { on: i === f.k }); });
    }
  });

  CW.trace('sdpatgrid', {
    title: 'One wish, and how many files you must open',
    sub: 'A shop has several kinds of customers (rows) and several things it does with each kind (columns). Each square is a few lines of code. Choose how the code is cut into files, and then what is added.',
    ask: 'The boss wants one more kind of customer. Is that one new file, or a change in four old ones?',
    rule: 'CUT THE CODE ALONG THE KIND OF CHANGE THAT COMES MOST OFTEN',
    take: f => { const l = last(f); return l.old ? `${l.old} old ${l.old === 1 ? 'file' : 'files'} had to be opened, and everything in ${l.old === 1 ? 'it' : 'them'} must be tested again. ${l.other}` : `No old file was opened. The change is one new file. ${l.other}`; },
    W: 660, H: 330,
    params: [{ k: 'n', label: 'Kinds of customers', min: 2, max: 5, v: 3 }, { k: 'm', label: 'Things it does', min: 2, max: 5, v: 4 }, { k: 'd', label: 'Files', type: 'select', v: 'ifs', opts: [['ifs', 'one function for each thing, with ifs'], ['cls', 'one class for each kind']] }, { k: 'c', label: 'New', type: 'select', v: 'kind', opts: [['kind', 'a new kind of customer'], ['act', 'a new thing to do']] }],
    tips: [{ t: 'Ifs in every function, and a new kind.', set: { n: 3, m: 4, d: 'ifs', c: 'kind' }, play: true }, { t: 'Classes, and a new kind.', set: { n: 3, m: 4, d: 'cls', c: 'kind' }, play: true }, { t: 'Classes, and a new thing to do. Now the classes are the wrong cut.', set: { n: 5, m: 3, d: 'cls', c: 'act' }, play: true }],
    frames(p) {
      const cells = p.c === 'kind' ? Array.from({ length: p.m }, (_, j) => [p.n, j]) : Array.from({ length: p.n }, (_, i) => [i, p.m]);
      const split = (p.d === 'ifs') === (p.c === 'kind'), S = { p, done: 0, old: 0, split };
      S.other = split ? (p.d === 'ifs' ? 'With one class for each kind it would have been one new file.' : 'With one function for each thing it would have been one new file.') : (p.d === 'cls' ? 'But a new thing to do would open every class.' : 'But a new kind would open every function.');
      const fr = [{ ...S, say: `${p.n} kinds and ${p.m} things make ${p.n * p.m} squares. ${p.d === 'ifs' ? 'Each column is one file: a function with an if for every kind.' : 'Each row is one file: a class that knows everything about its kind.'}`, calc: `files: ${p.d === 'ifs' ? p.m : p.n}` }];
      cells.forEach((c, i) => fr.push({ ...S, cells, done: i + 1, old: split ? i + 1 : 0, say: split ? `Square ${i + 1} of the new ${p.c === 'kind' ? 'row' : 'column'} belongs to an old file. We open it and change it.` : i ? 'The next square goes into the same new file.' : 'We make one new file. The old ones stay closed.', calc: split ? `old files opened: ${i + 1}` : `new file, square ${i + 1}` }));
      return fr;
    },
    paint(z, f) {
      const p = f.p, K = ['guest', 'student', 'staff', 'club', 'child', 'company'], T = ['price', 'receipt', 'points', 'report', 'refund', 'e-mail'];
      const R = p.n + (p.c === 'kind'), C = p.m + (p.c === 'act'), x0 = 110, y0 = 52, w = 84, h = 38;
      const on = (i, j) => (f.cells || []).slice(0, f.done).some(c => c[0] === i && c[1] === j), isNew = (i, j) => i >= p.n || j >= p.m;
      for (let i = 0; i < R; i++) t(z, K[i], x0 - 14, y0 + i * (h + 8) + h / 2, { a: 'right', s: 12.5, b: true, c: i >= p.n ? 'accent' : 'ink' });
      for (let j = 0; j < C; j++) t(z, T[j], x0 + j * (w + 8) + w / 2, 34, { a: 'center', s: 12.5, b: true, c: j >= p.m ? 'accent' : 'ink' });
      for (let i = 0; i < R; i++) for (let j = 0; j < C; j++) { const nw = isNew(i, j); if (nw && !on(i, j)) cell(z, x0 + j * (w + 8), y0 + i * (h + 8), w, h, '', '', { dash: [4, 4] }); else cell(z, x0 + j * (w + 8), y0 + i * (h + 8), w, h, nw ? 'new' : '', nw ? 'accent' : 'purple', { on: nw }); }
      const file = (k, col) => p.d === 'ifs' ? MLZ.rr(z.g, x0 + k * (w + 8) - 4, y0 - 4, w + 8, R * (h + 8), 8, { stroke: FDZ.col(z, col), w: 2.6 }) : MLZ.rr(z.g, x0 - 4, y0 + k * (h + 8) - 4, C * (w + 8), h + 8, 8, { stroke: FDZ.col(z, col), w: 2.6 });
      const files = p.d === 'ifs' ? p.m : p.n; for (let k = 0; k < files; k++) file(k, k < f.old ? 'red' : 'line');
      if (!f.split && f.done) file(files, 'green');
      t(z, f.done ? (f.split ? `old files opened: ${f.old} of ${files}` : 'one new file, no old file opened') : 'each frame is one file', 330, 316, { a: 'center', s: 14, b: true, c: f.split && f.done ? 'red' : f.done ? 'green' : 'ink2' });
    }
  });

  CW.trace('sdpatwrap', {
    title: 'A letter through three envelopes',
    sub: 'A service answers slowly and sometimes fails. Around it we put wrappers that all look like the service itself. Type them from the outside to the inside: log, cache, retry. Then ask two times for the same thing.',
    ask: 'Two teams use the same three wrappers. One finds two lines in its log, the other finds three. Why?',
    rule: 'A WRAPPER LOOKS LIKE THE THING INSIDE IT. THE ORDER DECIDES WHAT EACH ONE SEES',
    take: f => { const l = last(f); return `${l.asks} questions reached the service ${l.real} ${l.real === 1 ? 'time' : 'times'}${l.W.includes('log') ? `, and the log has ${l.log} ${l.log === 1 ? 'line' : 'lines'}` : ''}. The service itself was never changed.`; },
    W: 660, H: 320,
    params: [{ k: 'w', label: 'Wrappers, outside first', type: 'text', v: 'log cache retry' }, { k: 'f', label: 'How often the service fails first', min: 0, max: 3, v: 2 }, { k: 'n', label: 'Questions', min: 1, max: 3, v: 2 }],
    tips: [{ t: 'The log is outside. It sees what the caller sees.', set: { w: 'log cache retry', f: 2, n: 2 }, play: true }, { t: 'The log is inside. It sees each real try.', set: { w: 'cache retry log', f: 2, n: 2 }, play: true }, { t: 'No wrapper for retries.', set: { w: 'log cache', f: 1, n: 2 }, play: true }],
    frames(p) {
      const W = words(p.w, ['log', 'cache', 'retry'], 3, 'Wrappers'); if (new Set(W).size !== W.length) throw new Error('Use each wrapper once.');
      let fails = p.f, real = 0, log = 0, stored = false; const fr = [], S = () => ({ W, real, log, stored, asks: p.n });
      const add = (at, say, calc, col) => fr.push({ ...S(), at, say, calc, col });
      const call = i => {
        if (i === W.length) { real++; if (fails > 0) { fails--; add(i, 'The service is reached, and it fails.', `real call ${real} ✗`, 'red'); return false; } add(i, 'The service is reached and gives an answer.', `real call ${real} ✓`, 'green'); return true; }
        if (W[i] === 'log') { log++; add(i, 'The log writes down that a question passed, and hands it on.', `log line ${log}`); return call(i + 1); }
        if (W[i] === 'cache') { if (stored) { add(i, 'The cache has the answer already. The question goes no further.', 'cache: hit ✓', 'green'); return true; } add(i, 'The cache has nothing yet and hands the question on.', 'cache: miss'); const ok = call(i + 1); if (ok) { stored = true; add(i, 'On the way back the cache keeps a copy.', 'cache: stored', 'green'); } return ok; }
        for (let k = 1; k <= 3; k++) { add(i, k === 1 ? 'The wrapper for retries hands the question on.' : `It failed, so the wrapper tries again. Try ${k} of 3.`, `try ${k}`, k === 1 ? undefined : 'orange'); if (call(i + 1)) return true; }
        return false;
      };
      for (let n = 1; n <= p.n; n++) { add(-1, `The caller asks for the ${['first', 'second', 'third'][n - 1]} time. It does not know how many wrappers there are.`, `question ${n}`); const ok = call(0); add(-1, ok ? 'The caller has the answer.' : 'The caller gets an error.', ok ? 'answer ✓' : 'error ✗', ok ? 'green' : 'red'); }
      return fr;
    },
    paint(z, f) {
      const n = f.W.length, name = { log: 'log', cache: 'cache', retry: 'retry' };
      for (let i = 0; i < n; i++) { const d = i * 40; MLZ.rr(z.g, 150 + d, 20 + i * 26, 480 - 2 * d, 226 - i * 52, 12, { fill: f.at === i ? FDZ.tint(z, f.col || 'accent', 0.2) : z.col.surf, stroke: f.at === i ? FDZ.col(z, f.col || 'accent') : z.col.line, w: f.at === i ? 3 : 1.4 }); t(z, name[f.W[i]], 164 + d, 34 + i * 26, { s: 13, b: true }); }
      cell(z, 330, 108, 120, 50, 'service', f.at === n ? f.col : 'purple', { on: f.at === n, s: 14 });
      cell(z, 14, 108, 100, 50, 'caller', f.at === -1 ? f.col || 'accent' : '', { on: f.at === -1, s: 14 });
      FDZ.link(z, { x: 14, y: 108, w: 100, h: 50 }, { x: 150, y: 108, w: 40, h: 50 }, '', { col: 'ink2' });
      t(z, `real calls: ${f.real}`, 150, 290, { s: 15, b: true, c: 'purple' }); if (f.W.includes('log')) t(z, `lines in the log: ${f.log}`, 300, 290, { s: 15, b: true }); if (f.W.includes('cache')) t(z, `cache: ${f.stored ? 'has it' : 'empty'}`, 500, 290, { s: 15, b: true, c: f.stored ? 'green' : 'ink2' });
    }
  });

  CW.trace('sdpatobs', {
    title: 'One announcement, many listeners',
    sub: 'An order is placed, and other parts want to know. Type the listeners in their order: stock, mail, points, report. Choose which one is broken today, and how the announcement is made.',
    ask: 'The part that counts bonus points has a bug. Why can nobody buy anything?',
    rule: 'THE ONE WHO ANNOUNCES DOES NOT KNOW WHO LISTENS, AND MUST NOT DEPEND ON THEM',
    take: f => { const l = last(f); return l.p.m === 'plain' && l.order === 'failed' ? `One broken listener stopped the sale, and ${l.missed} ${l.missed === 1 ? 'listener was' : 'listeners were'} never told.` : l.p.m === 'plain' ? 'All went well. Put a broken listener in the list to see what this way of calling is worth.' : l.p.m === 'safe' ? `The sale took ${l.ms} ms, because the buyer waits for every listener. A broken one hurts only itself, and its news is lost unless somebody keeps it.` : `The buyer waited only ${l.ms} ms. The news is kept and given out later, and a broken listener gets it again.`; },
    W: 660, H: 310,
    params: [{ k: 'l', label: 'Listeners in order', type: 'text', v: 'stock points mail report' }, { k: 'b', label: 'Broken today', type: 'select', v: 'points', opts: [['none', 'nobody'], ['stock', 'stock'], ['mail', 'mail'], ['points', 'points'], ['report', 'report']] }, { k: 'm', label: 'How', type: 'select', v: 'plain', opts: [['plain', 'call one after the other'], ['safe', 'call each, catch its errors'], ['queue', 'write the news down, deliver later']] }],
    tips: [{ t: 'A bug in the points stops the shop.', set: { l: 'stock points mail report', b: 'points', m: 'plain' }, play: true }, { t: 'Errors are caught.', set: { l: 'stock points mail report', b: 'points', m: 'safe' }, play: true }, { t: 'The news is written down first.', set: { l: 'stock points mail report', b: 'points', m: 'queue' }, play: true }],
    frames(p) {
      const L = words(p.l, ['stock', 'mail', 'points', 'report'], 4, 'Listeners'), st = L.map(() => ''), S = { p, L, order: 'open', ms: 5, missed: 0, q: false }, fr = [];
      const add = (k, say, calc, o = {}) => { Object.assign(S, o); fr.push({ ...S, st: st.slice(), k, say, calc }); };
      add(-1, 'The order is saved. That takes 5 milliseconds. Now the others should hear of it.', 'time 5 ms');
      if (p.m === 'queue') { add(-1, 'The news is written into the same database together with the order. The buyer gets the answer now.', 'time 5 + 1 = 6 ms', { q: true, ms: 6, order: 'done' }); }
      for (let k = 0; k < L.length; k++) {
        const bad = L[k] === p.b; st[k] = bad ? 'red' : 'green';
        if (p.m === 'queue') { add(k, bad ? `A worker brings the news to ${L[k]}, which fails. The news stays in the store and will be tried again.` : `A worker brings the news to ${L[k]}. The buyer does not wait for this.`, bad ? `${L[k]} ✗, try later` : `${L[k]} ✓`); continue; }
        S.ms += 40;
        if (bad && p.m === 'plain') { S.missed = L.length - k - 1; add(k, `The listener ${L[k]} throws an error. It climbs up into the code of the sale, and the buyer sees a failure.`, `${L[k]} ✗, sale ✗`, { order: 'failed' }); break; }
        add(k, bad ? `The listener ${L[k]} throws an error. We catch it, write it into the log and go on.` : `The listener ${L[k]} is called and needs 40 milliseconds.`, bad ? `${L[k]} ✗ caught` : `time ${S.ms} ms`);
      }
      if (S.order === 'open') add(-1, 'All have been called, and only now does the buyer get the answer.', `buyer waited ${S.ms} ms`, { order: 'done' });
      return fr;
    },
    paint(z, f) {
      const sale = { x: 20, y: 110, w: 150, h: 70 }, col = f.order === 'failed' ? 'red' : f.order === 'done' ? 'green' : 'purple';
      cell(z, sale.x, sale.y, sale.w, sale.h, 'the sale', col, { on: true, s: 15 });
      t(z, `buyer waits ${f.ms} ms`, 95, 204, { a: 'center', s: 12.5, b: true }); t(z, f.order === 'failed' ? 'buyer sees an error' : f.order === 'done' ? 'buyer is happy' : 'buyer is waiting', 95, 226, { a: 'center', s: 12.5, c: col === 'purple' ? 'ink2' : col });
      const h = 50, gap = 16, y0 = 24 + (4 - f.L.length) * (h + gap) / 2, box = i => ({ x: 480, y: y0 + i * (h + gap), w: 150, h }), store = { x: 270, y: 116, w: 110, h: 58 };
      if (f.p.m === 'queue') { cell(z, store.x, store.y, store.w, store.h, 'kept news', f.q ? 'accent' : '', { on: f.q }); if (f.q) FDZ.link(z, sale, store, '', { col: 'accent' }); }
      f.L.forEach((n, i) => { const b = box(i), c = f.st[i]; if (c) FDZ.link(z, f.p.m === 'queue' ? store : sale, b, '', { col: c, dash: c === 'red' ? [5, 4] : 0 }); cell(z, b.x, b.y, b.w, b.h, n, c, { on: f.k === i, s: 14 }); });
      if (f.missed) t(z, `never told: ${f.missed}`, 555, 296, { a: 'center', s: 13, b: true, c: 'red' });
    }
  });
})();

/* ================================================================ 8.14 low level design */
(() => {
  const { t, cell, words, nums, eur, last } = PZ4;

  CW.trace('sdlldpark', {
    title: 'Which spot for which car',
    sub: 'Four spots stand in a row: large, small, medium, medium. Type who comes: bike, car, van, and out1, out2 and so on when the first, second or later arrival leaves. Then choose the rule for the spot.',
    ask: 'There is a free spot, and the van is sent away. Whose fault is it?',
    rule: 'GIVE EACH ONE THE SMALLEST SPOT THAT FITS, AND KEEP THE LARGE ONES FOR THOSE WHO NEED THEM',
    take: f => { const l = last(f); return l.no ? `${l.no} ${l.no === 1 ? 'arrival was' : 'arrivals were'} sent away with ${l.gap} ${l.gap === 1 ? 'spot' : 'spots'} free at that moment. ${l.r === 'first' ? 'The first free spot is quick to explain, and it wastes the large ones.' : 'With the smallest spot that fits, nothing better was possible at that moment without knowing the future.'}` : 'Everybody found a spot.'; },
    W: 660, H: 310,
    params: [{ k: 'e', label: 'Who comes and goes', type: 'text', v: 'bike car car van' }, { k: 'r', label: 'Rule', type: 'select', v: 'first', opts: [['first', 'the first free spot that fits'], ['best', 'the smallest free spot that fits']] }],
    tips: [{ t: 'The bike takes the large spot, and the van goes home.', set: { e: 'bike car car van', r: 'first' }, play: true }, { t: 'The same arrivals with the smallest spot.', set: { e: 'bike car car van', r: 'best' }, play: true }, { t: 'Three cars, one leaves, a van comes.', set: { e: 'car car car van out3 van', r: 'best' }, play: true }],
    frames(p) {
      const E = words(p.e, ['bike', 'car', 'van', 'out1', 'out2', 'out3', 'out4', 'out5', 'out6'], 9, 'Who comes and goes');
      const S = [['L1', 3], ['S1', 1], ['M1', 2], ['M2', 2]], need = { bike: 1, car: 2, van: 3 }, size = ['', 'small', 'medium', 'large'], at = [null, null, null, null], who = []; let no = 0, gap = 0;
      const fr = [], add = (k, say, calc, hit, col) => fr.push({ S, at: at.slice(), E, k, no, gap, r: p.r, say, calc, hit, col });
      add(-1, 'Four spots are empty. A small one takes a bike, a medium one a car, and the large one takes everything.', 'free: L1 S1 M1 M2');
      E.forEach((e, k) => {
        if (e.startsWith('out')) { const n = +e.slice(3), i = at.findIndex(a => a && a.n === n); if (i < 0) add(k, `Number ${n} is not inside, so nobody can leave.`, `${e} ✗`, -1, 'red'); else { at[i] = null; add(k, `Number ${n} leaves, and spot ${S[i][0]} is free again.`, `${S[i][0]} free`, i, 'accent'); } return; }
        who.push(e); const n = who.length, fit = S.map((s, i) => i).filter(i => !at[i] && S[i][1] >= need[e]); if (p.r === 'best') fit.sort((a, b) => S[a][1] - S[b][1] || a - b);
        if (!fit.length) { no++; gap = at.filter(a => !a).length; add(k, `Number ${n}, a ${e}, needs a ${size[need[e]]} spot or larger. None is free${gap ? `, although ${gap} ${gap === 1 ? 'spot is' : 'spots are'} empty` : ''}.`, `${e} ✗`, -1, 'red'); return; }
        const i = fit[0]; at[i] = { n, e }; add(k, `Number ${n}, a ${e}, gets spot ${S[i][0]}.${S[i][1] > need[e] ? ' It is larger than needed.' : ' It fits exactly.'}`, `${e} → ${S[i][0]}`, i, S[i][1] > need[e] ? 'orange' : 'green');
      });
      return fr;
    },
    paint(z, f) {
      const w = [0, 90, 130, 180], names = ['', 'small', 'medium', 'large']; let x = 24;
      f.S.forEach(([n, s], i) => {
        const a = f.at[i], c = f.hit === i ? f.col : a ? 'purple' : ''; MLZ.rr(z.g, x, 60, w[s], 120, 8, { fill: c ? FDZ.tint(z, c, 0.22) : z.col.surf, stroke: c ? FDZ.col(z, c) : z.col.line, w: f.hit === i ? 3 : 1.4 });
        t(z, n, x + w[s] / 2, 78, { a: 'center', s: 13, b: true }); t(z, names[s], x + w[s] / 2, 164, { a: 'center', s: 11.5, c: 'ink2' });
        if (a) { const W2 = { bike: 46, car: 84, van: 130 }[a.e]; cell(z, x + w[s] / 2 - W2 / 2, 98, W2, 46, `${a.n} ${a.e}`, 'accent', { on: true, s: 12.5 }); } else t(z, 'free', x + w[s] / 2, 120, { a: 'center', s: 12.5, c: 'ink2' });
        x += w[s] + 22;
      });
      const cw = Math.min(90, 612 / f.E.length); f.E.forEach((e, i) => { if (i <= f.k) cell(z, 24 + i * cw, 216, cw - 6, 28, e, 'accent', { on: i === f.k }); });
      t(z, `sent away: ${f.no}`, 24, 280, { s: 15, b: true, c: f.no ? 'red' : 'ink' }); t(z, `free spots: ${f.at.filter(a => !a).length}`, 200, 280, { s: 15, b: true });
    }
  });

  CW.trace('sdlldlift', {
    title: 'A lift that thinks about its way',
    sub: 'The lift stands on a floor, and people have pressed buttons in this order. Choose the floors and the rule by which the lift decides where to go next.',
    ask: 'You pressed first. Why does the lift stop for others before it comes to you?',
    rule: 'GO ON IN ONE DIRECTION WHILE SOMEBODY WAITS THERE, THEN TURN ROUND',
    take: f => { const l = last(f); return `${l.way} floors in all, and the longest wait was ${l.worst} floors.${l.p.r === 'look' ? ' Nobody can be passed for ever, because the lift turns only when nothing is left in front of it.' : l.p.r === 'near' ? ' The nearest call is a good choice at each moment, but on a busy day a far floor can be put off again and again.' : ' First come is fair to look at and long to ride.'}`; },
    W: 660, H: 350,
    params: [{ k: 's', label: 'The lift stands on floor', min: 0, max: 9, v: 3 }, { k: 'c', label: 'Buttons pressed, in order', type: 'text', v: '5 2 8 1' }, { k: 'r', label: 'Rule', type: 'select', v: 'fifo', opts: [['fifo', 'first come, first served'], ['near', 'always the nearest'], ['look', 'keep the direction']] }],
    tips: [{ t: 'In the order of pressing.', set: { s: 3, c: '5 2 8 1', r: 'fifo' }, play: true }, { t: 'The same calls, keeping the direction.', set: { s: 3, c: '5 2 8 1', r: 'look' }, play: true }, { t: 'Always the nearest: the top floor was pressed first and is served last.', set: { s: 4, c: '9 3 5 2 6 1', r: 'near' }, play: true }],
    frames(p) {
      const C = [...new Set(nums(p.c, 7, 9, 'Buttons'))]; let at = p.s, left = C.slice(), way = 0, worst = 0, dir = 0; const path = [at], done = [];
      const fr = [{ p, C, at, path: path.slice(), done: [], way, worst, say: `The lift is on floor ${at}. ${C.length} ${C.length === 1 ? 'floor waits' : 'floors wait'} for it.`, calc: `calls: ${C.join(' ')}` }];
      while (left.length) {
        let n; const near = a => a.slice().sort((x, y) => Math.abs(x - at) - Math.abs(y - at) || x - y)[0];
        if (p.r === 'fifo') n = left[0]; else if (p.r === 'near') n = near(left);
        else { if (!dir) dir = near(left) >= at ? 1 : -1; let front = left.filter(x => (x - at) * dir >= 0); if (!front.length) { dir = -dir; front = left; } n = near(front); }
        const d = Math.abs(n - at), was = at; way += d; worst = Math.max(worst, way); at = n; path.push(n); done.push(n); left = left.filter(x => x !== n);
        fr.push({ p, C, at, path: path.slice(), done: done.slice(), way, worst, say: `The lift goes from ${was} to ${n} and opens its door. These people waited ${way} floors.`, calc: `|${n} − ${was}| = ${d}, sum ${way}` });
      }
      return fr;
    },
    paint(z, f) {
      const Y = v => 318 - v * 31; for (let i = 0; i <= 9; i++) { const c = f.done.includes(i) ? 'green' : f.C.includes(i) ? 'orange' : ''; cell(z, 60, Y(i) - 14, 70, 27, i === f.at ? 'lift' : '', i === f.at ? 'accent' : '', { on: i === f.at }); t(z, i, 44, Y(i), { a: 'right', s: 12.5, b: true }); if (c) cell(z, 142, Y(i) - 11, 74, 22, c === 'green' ? 'served' : 'waits', c, { s: 11 }); }
      const n = f.C.length, X = i => 262 + i * (330 / Math.max(1, n)); for (let i = 0; i <= 9; i += 1) MLZ.D.line(z.g, 250, Y(i), 620, Y(i), z.col.line, 0.7);
      for (let i = 1; i < f.path.length; i++) MLZ.D.line(z.g, X(i - 1), Y(f.path[i - 1]), X(i), Y(f.path[i]), FDZ.col(z, 'accent'), 3);
      f.path.forEach((v, i) => { MLZ.D.circle(z.g, X(i), Y(v), 10, { fill: FDZ.col(z, i ? 'accent' : 'purple') }); t(z, v, X(i), Y(v) + 1, { a: 'center', s: 11, b: true, c: '#fff' }); });
      t(z, `floors: ${f.way}`, 640, 18, { a: 'right', s: 14, b: true });
    }
  });

  CW.trace('sdlldowe', {
    title: 'Few payments instead of many',
    sub: 'Four friends travel together. Type how much each of them has paid for all, in whole euros. Everything is shared equally. The program turns the expenses into balances and then into payments.',
    ask: 'Everybody owes something to everybody. Do you need twelve payments?',
    rule: 'WHO OWES THE MOST PAYS THE ONE WHO GETS THE MOST. THE SUM OF ALL BALANCES IS ALWAYS ZERO',
    take: f => { const l = last(f); return l.pays.length ? `${l.pays.length} ${l.pays.length === 1 ? 'payment settles' : 'payments settle'} everything. For 4 people it is never more than 3, because each payment brings at least one balance to zero.` : 'Everybody has paid the same, so there is nothing to do.'; },
    W: 660, H: 330,
    params: [{ k: 'a', label: 'Paid by Ana, Ben, Cem and Dia', type: 'text', v: '100 60 25 0' }],
    tips: [{ t: 'Three have paid something and one nothing.', set: { a: '100 60 25 0' }, play: true }, { t: 'One has paid for everything.', set: { a: '90 0 0 0' }, play: true }, { t: 'Two pairs. Two payments are enough.', set: { a: '40 40 0 0' }, play: true }],
    frames(p) {
      const A = nums(p.a, 4, 999, 'Paid').map(x => x * 100); if (A.length !== 4) throw new Error('Write four numbers, one for each friend.');
      const N = ['Ana', 'Ben', 'Cem', 'Dia'], sum = A.reduce((a, b) => a + b, 0), sh = N.map((_, i) => Math.floor(sum / 4) + (i < sum % 4 ? 1 : 0)), b = [0, 0, 0, 0], pays = [], fr = [];
      const add = (say, calc, o = {}) => fr.push({ N, A, b: b.slice(), pays: pays.slice(), say, calc, ...o });
      add(`Together they have spent ${eur(sum)}.`, `${A.map(eur).join(' + ')} = ${eur(sum)}`);
      N.forEach((n, i) => { b[i] = A[i] - sh[i]; add(`${n} has paid ${eur(A[i])} and used ${eur(sh[i])}. ${b[i] > 0 ? 'He or she gets the difference back.' : b[i] < 0 ? 'He or she owes the difference.' : 'That is even.'}`, `${n}: ${eur(A[i])} − ${eur(sh[i])} = ${eur(b[i])}`, { hot: [i] }); });
      for (let g = 0; g < 6; g++) { let lo = 0, hi = 0; b.forEach((v, i) => { if (v < b[lo]) lo = i; if (v > b[hi]) hi = i; }); const c = Math.min(-b[lo], b[hi]); if (c <= 0) break; b[lo] += c; b[hi] -= c; pays.push([lo, hi, c]); add(`${N[lo]} owes the most and ${N[hi]} gets the most. ${N[lo]} pays ${eur(c)}.`, `${N[lo]} → ${N[hi]}: ${eur(c)}`, { hot: [lo, hi] }); }
      add('All balances are zero. Nobody needs to know who paid for which dinner.', `sum of balances: ${eur(b.reduce((x, y) => x + y, 0))}`);
      return fr;
    },
    paint(z, f) {
      const mx = Math.max(...f.A, 1), X = i => 80 + i * 150; MLZ.D.line(z.g, 30, 150, 640, 150, z.col.line, 2);
      f.N.forEach((n, i) => {
        const v = f.b[i], h = Math.min(100, Math.abs(v) / mx * 110), on = (f.hot || []).includes(i); t(z, n, X(i) + 30, 20, { a: 'center', s: 14, b: true, c: on ? 'accent' : 'ink' });
        if (v) MLZ.rr(z.g, X(i), v > 0 ? 150 - h : 150, 60, h, 4, { fill: FDZ.tint(z, v > 0 ? 'green' : 'red', 0.4), stroke: FDZ.col(z, v > 0 ? 'green' : 'red'), w: on ? 2.6 : 1 });
        t(z, eur(v), X(i) + 30, v > 0 ? 150 - h - 12 : 150 + h + 13, { a: 'center', s: 13, b: true, c: v > 0 ? 'green' : v < 0 ? 'red' : 'ink2' });
      });
      f.pays.forEach(([a, b, c], i) => cell(z, 24 + i * 205, 286, 196, 32, `${f.N[a]} pays ${f.N[b]} ${eur(c)}`, 'accent', { on: i === f.pays.length - 1, s: 12.5 }));
      t(z, 'gets money', 24, 60, { s: 11.5, c: 'green' }); t(z, 'owes', 24, 240, { s: 11.5, c: 'red' });
    }
  });

  CW.trace('sdlldlock', {
    title: 'Two locks and two polite people',
    sub: 'Asha moves money from the north box to the south box. Ben moves money the other way. Each needs both boxes at once, and only one person can hold a box. Type whose turn it is: a or b. Then choose in which order they reach for the boxes.',
    ask: 'Nothing is broken and nobody makes a mistake. Why does the program stand still?',
    rule: 'IF YOU NEED SEVERAL LOCKS, EVERYBODY TAKES THEM IN THE SAME ORDER',
    take: f => { const l = last(f); return l.dead ? 'Each holds what the other one needs, and both wait for ever. This is a deadlock. It needs an unlucky order of turns, so it shows itself on a busy day and not in the test.' : l.o === 'same' ? 'Both reached for the north box first, so the second one waited before he held anything. A circle cannot arise.' : 'It went well with these turns. Try a b a b.'; },
    W: 660, H: 300,
    params: [{ k: 't', label: 'Turns', type: 'text', v: 'a b a b' }, { k: 'o', label: 'Order of the boxes', type: 'select', v: 'own', opts: [['own', 'each takes his own source first'], ['same', 'both take north first']] }],
    tips: [{ t: 'The unlucky order.', set: { t: 'a b a b', o: 'own' }, play: true }, { t: 'The same turns, with one order for all.', set: { t: 'a b a b', o: 'same' }, play: true }, { t: 'Asha is quick, and all is well. This is how it looks in the test.', set: { t: 'a a a b', o: 'own' }, play: true }],
    frames(p) {
      const T = words(p.t, ['a', 'b'], 10, 'Turns'), O = p.o === 'own' ? { a: ['north', 'south'], b: ['south', 'north'] } : { a: ['north', 'south'], b: ['north', 'south'] }, name = { a: 'Asha', b: 'Ben' };
      const held = { north: '', south: '' }, st = { a: 0, b: 0 }, wait = { a: '', b: '' }; let dead = false; const fr = [];
      const add = (who, say, calc) => fr.push({ held: { ...held }, st: { ...st }, wait: { ...wait }, dead, o: p.o, who, say, calc });
      const go = w => {
        if (st[w] === 3) return; const o = w === 'a' ? 'b' : 'a';
        if (st[w] === 2) { st[w] = 3; held.north = held.north === w ? '' : held.north; held.south = held.south === w ? '' : held.south; add(w, `${name[w]} moves the money and puts both boxes back.`, `${name[w]}: done ✓`); return; }
        const b = O[w][st[w]]; if (held[b] && held[b] !== w) { const was = wait[w]; wait[w] = b; dead = !!(wait[o] && held[wait[o]] === w); if (!was || dead) add(w, dead ? `${name[w]} needs the ${b} box, which ${name[o]} holds. And ${name[o]} waits for ${name[w]}. The circle is closed.` : `${name[w]} needs the ${b} box, but ${name[o]} holds it. ${name[w]} waits.`, `${name[w]} waits for ${b} ✗`); return; }
        held[b] = w; wait[w] = ''; st[w]++; add(w, `${name[w]} takes the ${b} box.`, `${b}: ${name[w]}`);
      };
      add('', 'Both boxes lie on the table. Nobody holds anything.', 'north: free, south: free');
      for (const w of T) { if (dead) break; go(w); }
      for (let g = 0; g < 12 && !dead && (st.a < 3 || st.b < 3); g++) go(st.a < 3 && !(wait.a && held[wait.a] === 'b') ? 'a' : 'b');
      return fr;
    },
    paint(z, f) {
      const B = { north: { x: 270, y: 40, w: 120, h: 60 }, south: { x: 270, y: 190, w: 120, h: 60 } }, P = { a: { x: 24, y: 112, w: 120, h: 66 }, b: { x: 516, y: 112, w: 120, h: 66 } }, col = { a: 'accent', b: 'orange' }, nm = { a: 'Asha', b: 'Ben' };
      ['a', 'b'].forEach(w => { ['north', 'south'].forEach(b => { if (f.held[b] === w) FDZ.link(z, P[w], B[b], 'holds', { col: col[w], w: 3 }); else if (f.wait[w] === b) FDZ.link(z, P[w], B[b], 'waits', { col: 'red', dash: [6, 5] }); }); });
      Object.keys(B).forEach(b => cell(z, B[b].x, B[b].y, 120, 60, `${b} box`, f.held[b] ? col[f.held[b]] : '', { on: !!f.held[b], s: 14 }));
      ['a', 'b'].forEach(w => cell(z, P[w].x, P[w].y, 120, 66, f.st[w] === 3 ? `${nm[w]}: done` : nm[w], f.st[w] === 3 ? 'green' : col[w], { on: f.who === w, s: 14.5 }));
      if (f.dead) t(z, 'nobody can go on', 330, 145, { a: 'center', s: 17, b: true, c: 'red' });
    }
  });
})();

/* ================================================================ 8.15 staff level design */
(() => {
  const { t, cell, words, last } = PZ4;
  const k0 = n => Math.round(n / 1000).toLocaleString('en-US');

  const DOORS = { button: ['colour of a button', 1, 0], library: ['library for dates', 4, 0], server: ['size of the servers', 2, 0], ids: ['form of the customer number', 120, 1], contract: ['contract for three years', 200, 1], api: ['public API for partners', 150, 1] };
  CW.trace('sdstfdoor', {
    title: 'How much care does a decision need',
    sub: 'A team must decide several things, one after the other. Type them: button, library, server, ids, contract, api. Choose which one is a mistake, counted from 1, or 0 for none. Then choose how the team decides.',
    ask: 'The team checks everything twice. Why does it lose a quarter of a year without a single mistake?',
    rule: 'WHAT CAN BE TAKEN BACK IS DECIDED QUICKLY. WHAT CANNOT BE TAKEN BACK IS DECIDED SLOWLY',
    take: f => { const l = last(f); return `${l.sum} days in all: ${l.w} for deciding and ${l.u} for taking a mistake back. ${l.h === 'heavy' ? 'The long review finds the mistake, and small things wait as long as large ones.' : l.h === 'light' ? (l.u >= 100 ? 'Quick for all is fine until the mistake is behind a door that does not open again.' : 'It went well, because the mistake was cheap to take back or there was none.') : 'The care went where a mistake would have been expensive.'}`; },
    W: 660, H: 330,
    params: [{ k: 'd', label: 'Decisions', type: 'text', v: 'button library ids server contract button' }, { k: 'x', label: 'Number of the mistake', min: 0, max: 6, v: 0 }, { k: 'h', label: 'How the team decides', type: 'select', v: 'heavy', opts: [['heavy', 'long review for all'], ['light', 'quickly for all'], ['fit', 'by the kind of door']] }],
    tips: [{ t: 'Everything gets the long review.', set: { d: 'button library ids server contract button', x: 0, h: 'heavy' }, play: true }, { t: 'Everything quickly, and number 3 is wrong.', set: { d: 'button library ids server contract button', x: 3, h: 'light' }, play: true }, { t: 'The same mistake, with care by the kind of door.', set: { d: 'button library ids server contract button', x: 3, h: 'fit' }, play: true }],
    frames(p) {
      const L = words(p.d, Object.keys(DOORS), 6, 'Decisions'), rows = []; let w = 0, u = 0;
      const S = () => ({ L, rows: rows.slice(), w, u, sum: w + u, h: p.h });
      const fr = [{ ...S(), say: 'A long review takes 15 days and finds the mistake. A quick decision takes 1 day and finds nothing.', calc: 'long 15, quick 1' }];
      L.forEach((n, i) => {
        const [name, undo, one] = DOORS[n], long = p.h === 'heavy' || (p.h === 'fit' && one), bad = p.x === i + 1, a = long ? 15 : 1, b = bad && !long ? undo : 0; w += a; u += b; rows.push([a, b, one, bad]);
        fr.push({ ...S(), say: `Number ${i + 1}, the ${name}. ${long ? 'It gets the long review.' : 'It is decided in a day.'} ${bad ? (long ? 'The review finds that the first idea was wrong, before it is built.' : `It was wrong, and taking it back costs ${undo} ${undo === 1 ? 'day' : 'days'}.`) : ''}`, calc: `${a}${b ? ` + ${b}` : ''} → sum ${w + u}` });
      });
      return fr;
    },
    paint(z, f) {
      const X = 290, s = 330 / Math.max(120, ...f.rows.map(r => r[0] + r[1]));
      f.L.forEach((n, i) => {
        const y = 16 + i * 44, r = f.rows[i], one = DOORS[n][2]; t(z, DOORS[n][0], 20, y + 17, { s: 12.5, b: true, w: 176, c: r ? 'ink' : 'ink2' });
        cell(z, 200, y + 4, 76, 26, one ? 'one way' : 'two way', one ? 'orange' : 'green', { s: 10.5 });
        if (r) { MLZ.rr(z.g, X, y + 5, Math.max(4, r[0] * s), 24, 4, { fill: FDZ.tint(z, 'accent', 0.5), stroke: FDZ.col(z, 'accent') }); if (r[1]) MLZ.rr(z.g, X + r[0] * s + 2, y + 5, Math.max(4, r[1] * s), 24, 4, { fill: FDZ.tint(z, 'red', 0.4), stroke: FDZ.col(z, 'red') }); const e = X + (r[0] + r[1]) * s; e > 560 ? t(z, `${r[0] + r[1]} days`, e - 12, y + 18, { a: 'right', s: 12, b: true }) : t(z, `${r[0] + r[1]} ${r[0] + r[1] === 1 ? 'day' : 'days'}`, e + 10, y + 18, { s: 12, b: true }); }
      });
      t(z, `deciding: ${f.w}`, 20, 304, { s: 14.5, b: true, c: 'accent' }); t(z, `taking back: ${f.u}`, 190, 304, { s: 14.5, b: true, c: f.u ? 'red' : 'ink2' }); t(z, `sum: ${f.sum} days`, 640, 304, { a: 'right', s: 14.5, b: true });
    }
  });

  CW.trace('sdstfbuy', {
    title: 'Build it or rent it',
    sub: 'Building costs much at the start and little later. Renting costs little at the start and a fee for ever. One engineer costs 9,000 euros a month in this example. Set the numbers of your case.',
    ask: 'The rented one is cheaper today. Will it still be cheaper in five years?',
    rule: 'COMPARE THE SUM OVER YEARS, WITH THE CARE THAT BEGINS AFTER THE FIRST DAY',
    take: f => { const l = last(f); return `${l.x ? `Building is cheaper in total from month ${l.x} on.` : 'In five years building never becomes cheaper.'} Half a year more to build, or a little more care, moves this point a lot. So treat it as a range and not as a date.`; },
    W: 660, H: 340,
    params: [{ k: 'n', label: 'Engineers who build', min: 1, max: 6, v: 3 }, { k: 'm', label: 'Months to build', min: 2, max: 15, v: 6 }, { k: 'c', label: 'Care afterwards, in persons', min: 0, max: 2, step: 0.25, v: 0.5 }, { k: 'f', label: 'Fee a month, thousand', min: 1, max: 15, v: 4 }, { k: 'g', label: 'The fee grows a year by %', min: 0, max: 100, step: 10, v: 50 }],
    tips: [{ t: 'The plan as it stands in the proposal.', set: { n: 3, m: 6, c: 0.5, f: 4, g: 50 }, play: true }, { t: 'The plan as it often ends.', set: { n: 3, m: 9, c: 1, f: 4, g: 50 }, play: true }, { t: 'Our use of it does not grow.', set: { n: 3, m: 6, c: 0.5, f: 4, g: 0 }, play: true }],
    frames(p) {
      const A = [0], B = [9000]; let x = null; for (let m = 1; m <= 60; m++) { A.push(9000 * (p.n * Math.min(m, p.m) + p.c * Math.max(0, m - p.m))); B.push(B[m - 1] + p.f * 1000 * (1 + p.g / 100) ** Math.floor((m - 1) / 12)); if (!x && A[m] < B[m]) x = m; }
      const top = Math.max(A[60], B[60]), fr = [{ p, A, B, top, k: 0, x: null, say: 'Connecting the rented service costs one engineer for a month. Building has not begun yet.', calc: 'month 0: 0 | 9 thousand' }];
      for (let y = 1; y <= 5; y++) { const k = y * 12, hit = x && x <= k && x > k - 12; fr.push({ p, A, B, top, k, x: x && x <= k ? x : null, say: `After ${y} ${y === 1 ? 'year' : 'years'} building has cost ${k0(A[k])} thousand and renting ${k0(B[k])} thousand.${hit ? ` The lines crossed in month ${x}.` : ''}`, calc: `month ${k}: ${k0(A[k])} | ${k0(B[k])}` }); }
      return fr;
    },
    paint(z, f) {
      const X = m => 70 + m * 9, Y = v => 290 - v / f.top * 240, line = (V, c) => { for (let m = 1; m <= f.k; m++) MLZ.D.line(z.g, X(m - 1), Y(V[m - 1]), X(m), Y(V[m]), FDZ.col(z, c), 3.2); };
      for (let y = 0; y <= 5; y++) { MLZ.D.line(z.g, X(y * 12), 40, X(y * 12), 290, z.col.line, 0.8); t(z, y ? `year ${y}` : 'start', X(y * 12), 308, { a: 'center', s: 11.5, c: 'ink2' }); }
      MLZ.D.line(z.g, 70, 290, 610, 290, z.col.line, 1.6); t(z, `${k0(f.top)}`, 62, 50, { a: 'right', s: 11.5, c: 'ink2' }); t(z, '0', 62, 290, { a: 'right', s: 11.5, c: 'ink2' });
      line(f.A, 'purple'); line(f.B, 'orange'); t(z, `built: ${k0(f.A[f.k])} thousand`, 90, 20, { s: 14, b: true, c: 'purple' }); t(z, `rented: ${k0(f.B[f.k])} thousand`, 330, 20, { s: 14, b: true, c: 'orange' });
      if (f.x) { MLZ.D.circle(z.g, X(f.x), Y(f.A[f.x]), 9, { fill: FDZ.col(z, 'green') }); t(z, `month ${f.x}`, X(f.x), Y(f.A[f.x]) + 24, { a: 'center', s: 12.5, b: true, c: 'green' }); }
    }
  });

  CW.trace('sdstfmigr', {
    title: 'Two systems for how long',
    sub: 'Twelve teams use the old login system, and a new one is ready. Some teams have an old application that is hard to move. Every quarter of a year with both systems costs 2 engineers who look after the old one.',
    ask: 'Ten of twelve teams have moved. Why does the old system cost as much as before?',
    rule: 'CLOSE THE OLD DOOR FIRST, MAKE THE EASY PART EASY, AND THEN HELP THE LAST ONES YOURSELF',
    take: f => { const l = last(f); return l.over ? `Finished after ${l.q} quarters. The old system is switched off, and the cost ends.` : `After ${l.q} quarters ${l.old} ${l.old === 1 ? 'team is' : 'teams are'} still on the old system, so nothing can be switched off. The whole cost of the old system goes on.`; },
    W: 660, H: 320,
    params: [{ k: 'h', label: 'Hard teams', min: 0, max: 5, v: 2 }, { k: 'n', label: 'New teams may start on', type: 'select', v: 'old', opts: [['old', 'old or new, one of them takes the old'], ['new', 'the new system only']] }, { k: 't', label: 'The easy teams move', type: 'select', v: 'hand', opts: [['hand', 'by hand, 2 in a quarter'], ['tool', 'with a tool, ready after 2 quarters, then 5']] }, { k: 'e', label: 'The hard teams', type: 'select', v: 'leave', opts: [['leave', 'are asked by mail'], ['help', 'get help, 1 in a quarter']] }],
    tips: [{ t: 'A plan that never ends.', set: { h: 2, n: 'old', t: 'hand', e: 'leave' }, play: true }, { t: 'The old door is closed and there is a tool. The last two remain.', set: { h: 2, n: 'new', t: 'tool', e: 'leave' }, play: true }, { t: 'All three parts of the rule.', set: { h: 2, n: 'new', t: 'tool', e: 'help' }, play: true }],
    frames(p) {
      const T = Array.from({ length: 12 }, (_, i) => i < p.h ? 'hard' : 'old'); let q = 0, cost = 0; const cnt = () => T.filter(x => x !== 'new').length;
      const add = (say, calc, over) => fr.push({ T: T.slice(), q, cost, old: cnt(), over, say, calc }); const fr = [];
      add(`${12 - p.h} teams are easy to move and ${p.h} are hard.`, 'on the old system: 12');
      while (q < 12) {
        q++; cost += 6; let m = 0, n = p.t === 'hand' ? 2 : q <= 2 ? 0 : 5; const was = T.filter(x => x === 'old').length;
        for (let i = 0; i < T.length && m < n; i++) if (T[i] === 'old') { T[i] = 'new'; m++; }
        let h = 0; if (p.e === 'help' && (p.t === 'hand' ? m < n : q > 2)) { const i = T.indexOf('hard'); if (i >= 0) { T[i] = 'new'; h = 1; } }
        const o = cnt(); if (!o) { add(`The last ${m + h === 1 ? 'team moves' : 'teams move'}. The old system is switched off.`, `quarter ${q}: 0 left ✓`, true); break; }
        const plus = p.n === 'old' && T.length < 24; if (plus) T.push('old');
        add(`${m ? `${m} easy ${m === 1 ? 'team moves' : 'teams move'}.` : was && p.t === 'tool' && q <= 2 ? 'The tool is being built, and nobody moves.' : 'No easy team is left to move.'}${h ? ' One hard team moves with help.' : ''}${plus ? ' A new team starts on the old system.' : ''}`, `quarter ${q}: ${cnt()} left`);
      }
      return fr;
    },
    paint(z, f) {
      const C = { hard: 'red', old: 'orange', new: 'green' }, N = { hard: 'hard', old: 'old', new: 'moved' };
      f.T.forEach((s, i) => cell(z, 24 + (i % 8) * 77, 24 + Math.floor(i / 8) * 58, 70, 46, N[s], C[s], { on: s !== 'new', s: 12.5 }));
      t(z, `quarter ${f.q}`, 24, 226, { s: 16, b: true }); t(z, `still on the old system: ${f.old}`, 160, 226, { s: 16, b: true, c: f.old ? 'red' : 'green' });
      t(z, `person months for the old system: ${f.cost}`, 24, 262, { s: 14, b: true, c: 'ink2' });
      for (let i = 0; i < 12; i++) cell(z, 24 + i * 51, 284, 46, 18, '', i < f.q ? (f.over && i === f.q - 1 ? 'green' : 'purple') : '', { on: i < f.q });
    }
  });

  CW.trace('sdstfplan', {
    title: 'Which delay moves the end',
    sub: 'A programme has seven pieces of work, and some must wait for others. Choose one piece and make it late. The bars show from which week to which week each piece runs.',
    ask: 'Two teams are three weeks late. Why is one of them no problem at all?',
    rule: 'THE LONGEST CHAIN DECIDES THE END. LOOK AFTER THE PIECES ON THIS CHAIN FIRST',
    take: f => { const l = last(f); return `The end is in week ${l.end}. ${l.late ? (l.end > 26 ? `The delay of ${l.late} ${l.late === 1 ? 'week' : 'weeks'} moved the end by ${l.end - 26}.${l.end - 26 < l.late ? ' The rest was swallowed by spare time.' : ''}` : 'The delay was swallowed by spare time.') : 'Everything runs as planned.'}`; },
    W: 660, H: 340,
    params: [{ k: 'w', label: 'Late piece', type: 'select', v: 'tool', opts: [['design', 'agree on the design'], ['login', 'build the new login'], ['tool', 'write the tool'], ['pilot', 'pilot with payments'], ['easy', 'move seven easy teams'], ['app', 'move the old app'], ['off', 'switch off']] }, { k: 'd', label: 'Weeks late', min: 0, max: 9, v: 3 }],
    tips: [{ t: 'The tool is three weeks late.', set: { w: 'tool', d: 3 }, play: true }, { t: 'The pilot is three weeks late.', set: { w: 'pilot', d: 3 }, play: true }, { t: 'The easy teams are nine weeks late. Now they are the longest chain.', set: { w: 'easy', d: 9 }, play: true }],
    frames(p) {
      const W = [['design', 'agree on the design', 3, []], ['login', 'build the new login', 8, ['design']], ['tool', 'write the tool', 5, ['design']], ['pilot', 'pilot with payments', 4, ['login']], ['easy', 'move easy teams', 6, ['tool', 'pilot']], ['app', 'move the old app', 9, ['pilot']], ['off', 'switch off', 2, ['easy', 'app']]];
      const E = {}, by = {}, R = [], fr = [{ W, R: [], end: 0, path: [], say: 'Each piece can start when the pieces before it are finished.', calc: 'start = latest end before' }];
      W.forEach(([k, n, w, need]) => { const s = need.reduce((a, x) => Math.max(a, E[x]), 0), late = k === p.w ? p.d : 0; by[k] = need.find(x => E[x] === s); E[k] = s + w + late; R.push({ k, s, w, late }); fr.push({ W, R: R.slice(), end: E[k], path: [], say: `The piece "${n}" ${need.length ? `waits until week ${s}` : 'starts at once'} and takes ${w}${late ? ` + ${late}` : ''} weeks.`, calc: `${s} + ${w}${late ? ` + ${late}` : ''} = ${E[k]}` }); });
      const path = []; for (let k = 'off'; k; k = by[k]) path.unshift(k);
      fr.push({ W, R, end: E.off, late: p.d, path, say: 'From the end we walk back to the piece that let us wait, each time. This is the longest chain.', calc: `end: week ${E.off}` }); return fr;
    },
    paint(z, f) {
      const X = w => 190 + w * 12.6; for (let w = 0; w <= 35; w += 5) { MLZ.D.line(z.g, X(w), 26, X(w), 308, z.col.line, 0.7); t(z, w, X(w), 14, { a: 'center', s: 11, c: 'ink2' }); }
      f.W.forEach(([k, n], i) => { const y = 34 + i * 39, r = f.R[i], on = f.path.includes(k); t(z, n, 180, y + 14, { a: 'right', s: 12.5, b: true, w: 165, c: on ? 'accent' : 'ink' }); if (!r) return; MLZ.rr(z.g, X(r.s), y, r.w * 12.6, 28, 5, { fill: FDZ.tint(z, on ? 'accent' : 'purple', on ? 0.5 : 0.2), stroke: FDZ.col(z, on ? 'accent' : 'purple'), w: on ? 2.4 : 1 }); if (r.late) MLZ.rr(z.g, X(r.s + r.w), y, r.late * 12.6, 28, 5, { fill: FDZ.tint(z, 'red', 0.35), stroke: FDZ.col(z, 'red'), w: 1.4 }); });
      if (f.path.length) t(z, `coloured: the longest chain, ${f.end} weeks`, 640, 325, { a: 'right', s: 13, b: true, c: 'accent' });
    }
  });
})();

/* ================================================================ 8.16 mock interviews */
(() => {
  const { t, cell, words, last } = PZ4;
  const N0 = n => n.toLocaleString('en-US');

  CW.trace('sdmckburst', {
    title: 'The last minute before the deadline',
    sub: '200,000 students hand in a file. In each of the five minutes before, 4,000 files arrive, and in the last minute the share that you set. Every file must be checked, which takes one worker 2 seconds.',
    ask: 'The files were there in time. Why do thousands of students have no receipt?',
    rule: 'PROMISE ONLY WHAT MUST BE SURE NOW, AND LET THE REST WAIT IN A LINE',
    take: f => { const l = last(f); return l.p.m === 'wait' ? (l.late ? `${N0(l.late)} students stood in line when the clock struck, and their receipt came too late. More workers would have to stand ready for one minute of the year.` : 'Everybody had a receipt in time, with workers who have nothing to do for the rest of the year.') : `Everybody had a receipt at once, because the receipt needs only a stored file and one row. The checks ended ${l.done} ${l.done === 1 ? 'minute' : 'minutes'} after the deadline, and nobody was hurt by that.`; },
    W: 660, H: 320,
    params: [{ k: 's', label: 'Share in the last minute, %', min: 2, max: 20, v: 10 }, { k: 'w', label: 'Workers', min: 100, max: 700, step: 50, v: 100 }, { k: 'm', label: 'The receipt comes', type: 'select', v: 'wait', opts: [['wait', 'after the check'], ['now', 'as soon as the file is stored']] }],
    tips: [{ t: 'First the check, then the receipt.', set: { s: 10, w: 100, m: 'wait' }, play: true }, { t: 'The receipt at once, the check later.', set: { s: 10, w: 100, m: 'now' }, play: true }, { t: 'Seven hundred workers for one minute.', set: { s: 10, w: 700, m: 'wait' }, play: true }],
    frames(p) {
      const cap = p.w * 30, A = [4000, 4000, 4000, 4000, 4000, 2000 * p.s], Q = []; let q = 0, late = 0; const fr = [];
      fr.push({ p, Q: [], top: 1, q: 0, late: 0, done: 0, say: `${p.w} workers check ${N0(cap)} files a minute.`, calc: `${p.w} × 60 / 2 = ${N0(cap)}` });
      for (let i = 0; i < 24; i++) { const a = A[i] || 0, was = q; q = Math.max(0, q + a - cap); Q.push(q); if (i === 5) late = q; const m = i - 5; fr.push({ p, Q: Q.slice(), q, late: i >= 5 && p.m === 'wait' ? late : 0, done: Math.max(0, m), say: `${m < 0 ? `${-m} ${m === -1 ? 'minute' : 'minutes'} before the last one` : m ? `${m} ${m === 1 ? 'minute' : 'minutes'} after the deadline` : 'The last minute'}. ${a ? `${N0(a)} files arrive.` : 'No file arrives any more.'} ${q ? `${N0(q)} wait for their check.` : 'The line is empty.'}`, calc: `${N0(was)} + ${N0(a)} − ${N0(cap)} → ${N0(q)}` }); if (i >= 5 && !q) break; }
      const top = Math.max(1, ...Q); fr.forEach(f => { f.top = top; }); return fr;
    },
    paint(z, f) {
      const X = i => 50 + i * 24.5; MLZ.D.line(z.g, 40, 236, 640, 236, z.col.line, 1.6); MLZ.D.line(z.g, X(6) - 2, 40, X(6) - 2, 250, FDZ.col(z, 'red'), 2); t(z, 'deadline', X(6) + 4, 48, { s: 12, b: true, c: 'red' });
      f.Q.forEach((q, i) => { const h = q / f.top * 170; if (h) MLZ.rr(z.g, X(i), 236 - h, 20, h, 3, { fill: FDZ.tint(z, i > 5 ? 'orange' : 'accent', 0.45), stroke: FDZ.col(z, i > 5 ? 'orange' : 'accent'), w: i === f.Q.length - 1 ? 2.4 : 1 }); });
      t(z, 'files that wait for their check, minute by minute', 40, 18, { s: 12.5, c: 'ink2' }); t(z, `waiting: ${N0(f.q)}`, 40, 276, { s: 15, b: true });
      const n = f.p.m === 'now' ? 0 : f.Q.length > 5 ? f.late : f.q; t(z, f.Q.length > 5 ? `no receipt at the deadline: ${N0(n)}` : `without a receipt now: ${N0(n)}`, 260, 276, { s: 15, b: true, c: n ? 'red' : 'green' });
    }
  });

  CW.trace('sdmcklate', {
    title: 'When is the month over',
    sub: 'Reports about use arrive at the billing system, 1,000 calls each. Type them: ok comes in time, dup is a report that comes twice, late comes 2 days after the end of March, very comes 10 days after it. Then choose the rules.',
    ask: 'The bill was sent on the first of April. Whose calls are missing on it?',
    rule: 'COUNT EACH REPORT ONCE, WAIT A LITTLE, AND PUT THE REST ON THE NEXT BILL',
    take: f => { const l = last(f), d = l.march + l.next - l.real; return d > 0 ? `The customer pays for ${N0(d)} calls that never happened. He will find it, and then he will check every bill.` : d < 0 ? `${N0(-d)} calls are never paid. Nobody complains, so nobody notices.` : l.next ? `Every call is paid once. ${N0(l.next)} of them stand on the next bill, with a line that says why.` : 'Every call is paid once, and all of them on the March bill.'; },
    W: 660, H: 310,
    params: [{ k: 'e', label: 'Reports', type: 'text', v: 'ok dup late ok very' }, { k: 'i', label: 'Reports with the same id', type: 'select', v: 'all', opts: [['all', 'are all counted'], ['once', 'are counted once']] }, { k: 'c', label: 'The bill is closed', type: 'select', v: '0', opts: [['0', 'at once'], ['3', 'after 3 days']] }, { k: 'l', label: 'Later reports', type: 'select', v: 'drop', opts: [['drop', 'are thrown away'], ['next', 'go on the next bill']] }],
    tips: [{ t: 'The first idea.', set: { e: 'ok dup late ok very', i: 'all', c: '0', l: 'drop' }, play: true }, { t: 'Ids and three days of patience.', set: { e: 'ok dup late ok very', i: 'once', c: '3', l: 'drop' }, play: true }, { t: 'And a next bill for the rest.', set: { e: 'ok dup late ok very', i: 'once', c: '3', l: 'next' }, play: true }],
    frames(p) {
      const E = words(p.e, ['ok', 'dup', 'late', 'very'], 7, 'Reports'), out = []; let march = 0, next = 0, real = 0; const fr = [], add = (k, say, calc) => fr.push({ E, out: out.slice(), k, march, next, real, wait: +p.c, say, calc });
      add(-1, p.c === '0' ? 'The March bill is closed at the end of March.' : 'The March bill is closed on the 3rd of April.', 'March 0');
      E.forEach((e, k) => {
        real += 1000; const day = e === 'late' ? 2 : e === 'very' ? 10 : 0;
        if (day <= +p.c) { const n = e === 'dup' && p.i === 'all' ? 2000 : 1000; march += n; out.push(n > 1000 ? 'red' : 'green'); add(k, `Report ${k + 1} ${e === 'dup' ? (n > 1000 ? 'arrives twice and is counted twice.' : 'arrives twice. The second one has an id that we know, so it is left out.') : day ? 'comes 2 days late, and the bill is still open.' : 'arrives in time.'}`, `March + ${N0(n)} = ${N0(march)}`); } else if (p.l === 'next') { next += 1000; out.push('purple'); add(k, `Report ${k + 1} comes ${day} days after the end of the month. The bill is closed, so it goes on the next one.`, `next bill + 1,000 = ${N0(next)}`); } else { out.push('red'); add(k, `Report ${k + 1} comes ${day} days after the end of the month. The bill is closed, and it is thrown away.`, 'lost ✗'); }
      });
      return fr;
    },
    paint(z, f) {
      const X = { ok: 40, dup: 40, late: 350, very: 510 }, seen = { ok: 0, late: 0, very: 0 }; const cx = f.wait ? 470 : 330;
      t(z, 'March', 160, 18, { a: 'center', s: 13, b: true }); t(z, 'April', 490, 18, { a: 'center', s: 13, b: true }); MLZ.D.line(z.g, 330, 30, 330, 190, z.col.line, 1.4); MLZ.D.line(z.g, cx, 30, cx, 200, FDZ.col(z, 'red'), 2.6); t(z, 'bill closed', cx, 212, { a: 'center', s: 12, b: true, c: 'red' });
      f.E.forEach((e, k) => { const g = e === 'dup' ? 'ok' : e, i = seen[g]++, x = X[e] + (g === 'ok' ? (i % 2) * 140 : 0), y = 40 + (g === 'ok' ? Math.floor(i / 2) : i) * (g === 'ok' ? 38 : 21); if (k > f.k) return; cell(z, x, y, g === 'ok' ? 130 : 110, g === 'ok' ? 32 : 19, `${k + 1} ${e === 'dup' ? 'twice' : e === 'very' ? 'very late' : e}`, f.out[k], { on: k === f.k, s: 12 }); });
      t(z, `March bill: ${N0(f.march)}`, 30, 250, { s: 15, b: true }); t(z, `next bill: ${N0(f.next)}`, 250, 250, { s: 15, b: true, c: f.next ? 'purple' : 'ink2' }); t(z, `really used: ${N0(f.real)}`, 440, 250, { s: 15, b: true, c: 'ink2' });
      const d = f.march + f.next - f.real; t(z, d ? `${d > 0 ? 'too much' : 'missing'}: ${N0(Math.abs(d))}` : 'every call once', 30, 284, { s: 15, b: true, c: d ? 'red' : 'green' });
    }
  });

  CW.trace('sdmckpage', {
    title: 'Fetching orders from a partner',
    sub: 'A partner gives his orders in pages of three. Type how each request goes: ok, 429 (slow down), 500 (his fault), dup (one order on this page came before), crash (our own program stops and is started again). Choose who has written the client.',
    ask: 'The import ran through without an error. Why does the sum not fit?',
    rule: 'LOOK AT THE STATUS, KNOW EACH ORDER BY ITS ID, AND REMEMBER THE LAST PAGE YOU STORED',
    take: f => { const l = last(f); return l.miss || l.dbl ? `${l.miss} ${l.miss === 1 ? 'order is' : 'orders are'} missing and ${l.dbl} ${l.dbl === 1 ? 'is' : 'are'} stored twice, without a single error message.` : `All ${l.want} orders are there, each once, after ${l.req} requests.`; },
    W: 660, H: 300,
    params: [{ k: 'a', label: 'How the requests go', type: 'text', v: 'ok 429 ok crash dup' }, { k: 'c', label: 'The client', type: 'select', v: 'hasty', opts: [['hasty', 'written in a hurry'], ['good', 'written with care']] }],
    tips: [{ t: 'In a hurry.', set: { a: 'ok 429 ok crash dup', c: 'hasty' }, play: true }, { t: 'The same day, with care.', set: { a: 'ok 429 ok crash dup', c: 'good' }, play: true }, { t: 'A day without trouble. Both look the same.', set: { a: 'ok ok ok', c: 'hasty' }, play: true }],
    frames(p) {
      const A = words(p.a, ['ok', '429', '500', 'dup', 'crash'], 7, 'Requests'), g = p.c === 'good', P = []; let req = 0, miss = 0, dbl = 0, want = 0; const fr = [], add = (say, calc, col) => fr.push({ A, P: P.map(x => x.slice()), req, miss, dbl, want, say, calc, col });
      add('We ask for page after page, and each answer names the next one.', 'orders 0');
      A.forEach(a => {
        if (a === 'crash') { if (g) add('Our program stops. After the start it reads the last stored page number and goes on there.', 'go on after the last page ✓', 'green'); else { dbl = 2 * dbl + want - miss; P.forEach(x => { if (x[1] !== 'red') { x[0] = '6 rows'; x[1] = 'orange'; } }); add('Our program stops, starts again from page 1 and stores everything a second time.', `twice: ${dbl} ✗`, 'red'); } return; }
        req++; want += 3;
        if (a === 'ok') { P.push(['3 rows', 'green']); add(`Page ${P.length} arrives and is stored.`, `request ${req}: 200`, 'green'); return; }
        if (a === 'dup') { if (g) P.push(['3 rows', 'green']); else { P.push(['4 rows', 'orange']); dbl++; } add(`Page ${P.length} contains an order that we have already. ${g ? 'It has a known id, so only the newer version stays.' : 'It is stored a second time.'}`, g ? 'known id: replace ✓' : `twice: ${dbl} ✗`, g ? 'green' : 'red'); return; }
        const why = a === '429' ? 'The partner says that we are too quick.' : 'The partner has a fault of his own.';
        if (g) { add(`${why} We wait and ask for the same page again.`, `request ${req}: ${a}, wait`, 'orange'); req++; P.push(['3 rows', 'green']); add(`Now page ${P.length} arrives.`, `request ${req}: 200`, 'green'); } else { miss += 3; P.push(['0 rows', 'red']); add(`${why} The client finds no orders in the answer and goes on to the next page.`, `request ${req}: ${a}, missing ${miss} ✗`, 'red'); }
      });
      add('The import says: finished.', `stored ${want - miss + dbl}, right would be ${want}`); return fr;
    },
    paint(z, f) {
      cell(z, 24, 40, 130, 60, 'our import', f.col || 'accent', { on: true, s: 14 }); cell(z, 506, 40, 130, 60, 'partner', 'purple', { on: true, s: 14 }); FDZ.link(z, { x: 24, y: 40, w: 130, h: 60 }, { x: 506, y: 40, w: 130, h: 60 }, `requests: ${f.req}`, { col: f.col || 'ink2' });
      t(z, 'our table, one box for each page', 24, 136, { s: 12.5, c: 'ink2' }); f.P.forEach((x, i) => cell(z, 24 + i * 88, 154, 80, 54, x[0], x[1], { on: i === f.P.length - 1, s: 13 }));
      t(z, `missing: ${f.miss}`, 24, 250, { s: 16, b: true, c: f.miss ? 'red' : 'green' }); t(z, `stored twice: ${f.dbl}`, 200, 250, { s: 16, b: true, c: f.dbl ? 'red' : 'green' }); t(z, `should be: ${f.want}`, 440, 250, { s: 16, b: true, c: 'ink2' });
    }
  });

  CW.trace('sdmckhalve', {
    title: 'Finding the one row that breaks the report',
    sub: 'A report is wrong, and exactly one of 64 rows causes it. We can test any group of rows and see whether the fault is in it. Choose where the row is hidden and how to search.',
    ask: 'There are 64 suspects. How many questions do you need?',
    rule: 'ASK THE QUESTION THAT THROWS AWAY HALF OF THE SUSPECTS',
    take: f => { const l = last(f); return `Found after ${l.n} ${l.n === 1 ? 'question' : 'questions'}. ${l.p.m === 'half' ? 'With a million rows it would be 20 questions.' : 'With a million rows it could be a million questions.'}`; },
    W: 660, H: 320,
    params: [{ k: 'b', label: 'The row is number', min: 1, max: 64, v: 38 }, { k: 'm', label: 'Search', type: 'select', v: 'half', opts: [['half', 'halve the group'], ['line', 'one row after the other']] }],
    tips: [{ t: 'Halving.', set: { b: 38, m: 'half' }, play: true }, { t: 'Row by row.', set: { b: 38, m: 'line' }, play: true }, { t: 'Row by row, with luck.', set: { b: 2, m: 'line' }, play: true }],
    frames(p) {
      const fr = [{ p, lo: 1, hi: 64, n: 0, say: 'All 64 rows are suspects.', calc: '64 suspects' }]; let lo = 1, hi = 64, n = 0;
      if (p.m === 'half') while (lo < hi) { const mid = (lo + hi - 1) / 2, a = lo; n++; const yes = p.b <= mid; if (yes) hi = mid; else lo = mid + 1; fr.push({ p, lo, hi, n, say: `We test ${a === mid ? `row ${a}` : `rows ${a} to ${mid}`}. ${yes ? 'The fault shows, so it is one of these.' : 'All is well, so it is in the other half.'}`, calc: `${hi - lo + 1} ${hi === lo ? 'suspect' : 'suspects'} left` }); }
      else while (n < p.b) { n++; const yes = n === p.b; lo = yes ? n : n + 1; if (yes) hi = n; fr.push({ p, lo, hi, n, say: `We test row ${n} alone. ${yes ? 'This is the one.' : 'It is fine.'}`, calc: yes ? `row ${n} ✓` : `${64 - n} suspects left` }); }
      return fr;
    },
    paint(z, f) {
      for (let i = 1; i <= 64; i++) { const x = 24 + ((i - 1) % 16) * 38.5, y = 24 + Math.floor((i - 1) / 16) * 52, in_ = i >= f.lo && i <= f.hi; cell(z, x, y, 34, 42, i, in_ ? (f.lo === f.hi ? 'red' : 'orange') : '', { on: in_ && f.lo === f.hi, s: 12 }); }
      t(z, `questions: ${f.n}`, 24, 262, { s: 17, b: true }); t(z, `suspects: ${f.hi - f.lo + 1}`, 240, 262, { s: 17, b: true, c: f.lo === f.hi ? 'red' : 'orange' });
    }
  });
})();
