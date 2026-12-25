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
