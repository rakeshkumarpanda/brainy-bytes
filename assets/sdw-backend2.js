/* ===== System Design, section 6 Backend engineering: animations of chapters 6.6 (anatomy of a service), 6.7
   (resilience), 6.8 (monolith and microservices) and 6.9 (testing). Chapters 6.1 to 6.5 use assets/sdw-backend.js.
   This file does not need that one. All names begin with sdsv. Helpers: assets/sdwidgets.js (SDZ), assets/fdwidgets.js
   (FDZ) and SVZ below.
     SVZ.t(z, text, x, y, o)               one line of text, middle aligned on y. o.a, o.s, o.b, o.c, o.w (fits into w)
     SVZ.cell(z, x, y, w, h, text, col, o) a small coloured box with a centred label. o.on, o.s, o.dash
     SVZ.nums(s, lo, hi, name, max)        whole numbers from a text field, or an error in plain words
     SVZ.pl(n, word)                       '1 server', '3 servers' ===== */
const SVZ = (() => {
  const { D } = MLZ;
  const t = (z, s, x, y, o = {}) => D.text(z.g, s, x, y, { a: o.a, bl: 'middle', s: o.w ? MLZ.fit(z.g, s, o.w, o.s || 12, { b: o.b }) : (o.s || 12), b: o.b, c: o.c ? FDZ.col(z, o.c) : z.col.ink });
  function cell(z, x, y, w, h, s, col, o = {}) {
    if (col) MLZ.rr(z.g, x, y, w, h, 6, { fill: z.col.surf });       // so that a line behind the cell does not cross its text
    MLZ.rr(z.g, x, y, w, h, 6, { fill: col ? FDZ.tint(z, col, o.on ? 0.42 : 0.2) : z.col.surf, stroke: col ? FDZ.col(z, col) : z.col.line, w: o.on ? 2.4 : 1, dash: o.dash });
    if (s !== '' && s !== undefined) t(z, String(s), x + w / 2, y + h / 2 + 1, { a: 'center', s: o.s || 11.5, b: true, w: w - 6 });
  }
  function nums(s, lo, hi, name, max) {
    const v = String(s).split(/[\s,]+/).filter(Boolean).map(q => { const n = +q; if (!Number.isInteger(n) || n < lo || n > hi) throw new Error(`${name}: use whole numbers from ${lo} to ${hi}.`); return n; });
    if (!v.length) throw new Error(`${name}: type at least one number.`);
    if (max && v.length > max) throw new Error(`${name}: at most ${max} numbers, so that the picture stays readable.`);
    return v;
  }
  const pl = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`;
  return { t, cell, nums, pl };
})();

/* ================================================================ 6.6 anatomy */
(() => {
  const { t, cell, nums, pl } = SVZ;
  const last = f => f[f.length - 1];

  CW.trace('sdsvlayers', {
    title: 'One order through the layers',
    sub: 'A customer orders 2 tickets. Choose what happens on this day, and watch which part of the program notices it and which part turns it into an answer.',
    ask: 'Something is wrong with an order. Who in the program should notice it, and who should tell the customer?',
    rule: 'EACH LAYER KNOWS ONE THING, AND TALKS ONLY TO THE NEXT',
    take: f => `The customer got ${last(f).out}. Only the handler knows this number. The service ${last(f).why}.`,
    W: 660, H: 300,
    params: [{ k: 'ev', label: 'What happens today', type: 'select', v: 'sold', opts: [['ok', 'All is well'], ['bad', 'The quantity is missing'], ['sold', 'Only 1 ticket is left'], ['db', 'The database is down']] }],
    tips: [
      { t: 'Only one ticket is left. A rule of the business says no.', set: { ev: 'sold' }, play: true },
      { t: 'The quantity is missing. The order never gets past the door.', set: { ev: 'bad' }, play: true },
      { t: 'The database is down. This is not the fault of the customer.', set: { ev: 'db' }, play: true }],
    frames(p) {
      const fr = [], n = ['', '', '', '']; let out = '', why = '';
      const s = (at, note, say, calc, o = {}) => { if (at >= 0) n[at] = note; out = o.out || out; why = o.why || why; fr.push({ at, n: n.slice(), say, calc, out, why, back: o.back }); };
      s(0, 'POST /orders', 'A request arrives at the handler. It is only text at this moment.', 'POST /orders');
      if (p.ev === 'bad') { s(0, 'no quantity: 400', 'The handler cannot find a quantity. It answers at once, and no other layer is disturbed.', '400 Bad Request', { out: '400 Bad Request', why: 'never heard of this order' }); return fr; }
      s(0, 'quantity = 2', 'The handler turns the text into plain values. It checks the form of the order, and not its meaning.', 'quantity = 2');
      s(1, 'order(show, 2)', 'The service takes over. It asks the repository how many tickets are left.', 'service.order(show, 2)');
      s(2, 'SELECT left ...', 'The repository translates the question into SQL. It is the only layer that knows the tables.', 'SELECT left');
      if (p.ev === 'db') {
        s(3, 'no answer', 'The database does not answer. The repository learns this from its driver.', 'connection error');
        s(2, 'StorageDown', 'The repository turns the error of the driver into an error of our own. Nobody above needs to know the driver.', 'raise StorageDown', { back: true });
        s(1, 'cannot decide', 'The service cannot decide without the number. It passes the error on.', 'StorageDown', { back: true });
        s(0, '503, try later', 'The handler translates it for the customer. 503 means: our fault, and you may try again later.', '503 Service Unavailable', { back: true, out: '503 Service Unavailable', why: 'only knows that the store is down' }); return fr;
      }
      const left = p.ev === 'sold' ? 1 : 5;
      s(3, `left = ${left}`, `The database answers ${left}.`, `left = ${left}`);
      s(1, left < 2 ? '2 > 1: SoldOut' : '2 ≤ 5: fine', left < 2 ? 'The service applies the rule of the business. Two tickets are wanted and one is left.' : 'The service applies the rule of the business. Two tickets are wanted and five are left.', left < 2 ? '2 > 1, SoldOut' : '2 ≤ 5, allowed', { back: true });
      if (left < 2) { s(0, 'SoldOut: 409', 'The handler translates the word SoldOut into a status code. 409 means: it conflicts with how things stand now.', '409 Conflict', { back: true, out: '409 Conflict', why: 'only knows the word SoldOut' }); return fr; }
      s(2, 'save order', 'The repository saves the order and the new number together.', '5 − 2 = 3');
      s(3, 'left = 3', 'The database has both changes in one transaction.', 'left = 3');
      s(0, '201 Created', 'The handler tells the customer that the order exists.', '201 Created', { back: true, out: '201 Created', why: 'only knows that the order was accepted' });
      return fr;
    },
    paint(z, f) {
      const N = ['Handler', 'Service', 'Repository', 'Database'], S = ['speaks HTTP', 'knows the rules', 'speaks SQL', 'keeps the data'], b = [];
      N.forEach((n, i) => b.push(FDZ.node(z, 8 + i * 164, 74, 148, 110, n, S[i], { on: f.at === i, col: ['accent', 'green', 'purple', 'orange'][i] })));
      N.forEach((n, i) => { if (f.n[i]) cell(z, 16 + i * 164, 138, 132, 32, f.n[i], ['accent', 'green', 'purple', 'orange'][i], { on: f.at === i }); });
      for (let i = 0; i < 3; i++) FDZ.link(z, b[i], b[i + 1], '', { col: Math.max(f.at, 0) > i ? 'accent' : 'ink2' });
      t(z, f.back ? 'The answer travels back' : 'The request travels in', 330, 34, { a: 'center', s: 13, b: true, c: 'ink2' });
      if (f.out) FDZ.banner(z, 'The customer sees: ' + f.out, f.out.startsWith('2'));
    }
  });

  CW.trace('sdsvwire', {
    title: 'Who has to be built first',
    sub: 'Write what each part needs, as part:need. A part can only be built when everything it needs is there.',
    ask: 'A service has many parts that need one another. In which order do you put them together?',
    rule: 'BUILD WHAT NEEDS NOTHING FIRST, THEN HAND IT ON',
    take: f => last(f).cyc ? 'Two parts that wait for each other can never be built. Take the thing they share out into a third part.' : `The order was ${last(f).done.join(', ')}. No part ever went looking for its tools.`,
    W: 660, H: 330,
    params: [{ k: 'n', label: 'Part and what it needs', type: 'text', v: 'handler:service service:repo service:clock repo:pool pool:config' }],
    tips: [
      { t: 'A usual small service.', set: { n: 'handler:service service:repo service:clock repo:pool pool:config' }, play: true },
      { t: 'Two handlers share one service and one pool.', set: { n: 'web:orders admin:orders orders:repo repo:pool admin:pool' }, play: true },
      { t: 'Orders needs invoices, and invoices needs orders.', set: { n: 'handler:orders orders:invoices invoices:orders' }, play: true }],
    code: { python: `def get(part):
@have     if part in ready: return ready[part]
@need     tools = [get(n) for n in needs[part]]
@make     ready[part] = part(*tools)
@have     return ready[part]` },
    frames(p) {
      const e = String(p.n).trim().split(/[\s,]+/).filter(Boolean).map(x => { const m = /^([a-z]{1,9}):([a-z]{1,9})$/i.exec(x); if (!m) throw new Error('Write pairs like service:repo, with names of at most nine letters.'); return [m[1], m[2]]; });
      if (!e.length) throw new Error('Type at least one pair like service:repo.');
      const names = [...new Set(e.flat())]; if (names.length > 8) throw new Error('At most eight parts, so that the picture stays readable.');
      const need = Object.fromEntries(names.map(n => [n, e.filter(x => x[0] === n).map(x => x[1])])), lv = {};
      names.forEach(n => { lv[n] = 0; }); for (let i = 0; i < names.length; i++) e.forEach(([a, b]) => { lv[a] = Math.min(names.length - 1, Math.max(lv[a], lv[b] + 1)); });
      if (names.every(n => lv[n] < names.length - 1 || names.length < 3)) for (let i = 0; i < names.length; i++) names.forEach(n => { const up = e.filter(x => x[1] === n).map(x => lv[x[0]]); if (up.length) lv[n] = Math.min(...up) - 1; });
      const done = [], fr = [], base = { names, e, lv };
      const add = (say, calc, line, now, o = {}) => fr.push({ ...base, done: done.slice(), say, calc, line, now, ...o });
      add('Nothing is built yet. An arrow means: this part needs that one.', `${names.length} parts`, '', '');
      while (done.length < names.length) {
        const n = names.find(x => !done.includes(x) && need[x].every(y => done.includes(y)));
        if (!n) { add(`Nobody can be built. ${names.filter(x => !done.includes(x)).join(', ')} are waiting for one another.`, 'a circle ✗', 'need', '', { cyc: true }); return fr; }
        done.push(n);
        add(need[n].length ? `Now ${n} gets built. It is handed ${need[n].join(' and ')}.` : `The part ${n} needs nothing. So it can be built now.`, `${n}(${need[n].join(', ')})`, ['need', 'make'], n);
      }
      return fr;
    },
    paint(z, f) {
      const L = Math.max(...Object.values(f.lv)), col = Array.from({ length: L + 1 }, () => []), pos = {};
      f.names.forEach(n => col[f.lv[n]].push(n));
      const cw = Math.min(150, 644 / (L + 1)), w = cw - 26;
      col.forEach((c, i) => c.forEach((n, j) => { const x = 650 - (i + 1) * cw - (644 - cw * (L + 1)) / 2 + 10, y = 140 - (c.length - 1) * 38 + j * 76 - 20; pos[n] = { x, y, w, h: 40 }; }));
      f.e.forEach(([a, b]) => FDZ.link(z, pos[a], pos[b], '', { col: f.now === a ? 'green' : 'ink2', w: f.now === a ? 3 : 1.5 }));
      f.names.forEach(n => { const d = f.done.indexOf(n), q = pos[n]; cell(z, q.x, q.y, q.w, q.h, n, d >= 0 ? 'green' : f.cyc ? 'red' : '', { on: f.now === n, dash: d < 0 ? [4, 4] : undefined }); if (d >= 0) t(z, String(d + 1), q.x + 8, q.y - 9, { s: 11, b: true, c: 'green' }); });
      if (f.done.length) t(z, 'built: ' + f.done.join(', '), 330, 308, { a: 'center', s: 12.5, b: true, w: 640 });
    }
  });

  CW.trace('sdsvpool', {
    title: 'Requests and a small pool of connections',
    sub: 'Each request needs one connection to the database for a while. Type when the requests arrive, and choose how many connections the pool has and how long a request may wait for one.',
    ask: 'Ten people need a telephone, and there are only two. Should you buy eight more?',
    rule: 'CONNECTIONS NEEDED ≈ REQUESTS PER SECOND × SECONDS HELD',
    take: f => { const l = last(f); return `${pl(l.no, 'request')} gave up, and the longest wait was ${l.maxw} ms. ${l.no || l.maxw > 40 ? 'Try to shorten the time that a connection is held before you add more.' : 'A small pool was enough, because each connection came back quickly.'}`; },
    W: 660, H: 330,
    params: [
      { k: 'at', label: 'Arrival times in ms', type: 'text', v: '0 5 10 15 20 25 60 65' },
      { k: 'c', label: 'Connections', min: 1, max: 5, v: 2 },
      { k: 'h', label: 'Held for ms', min: 10, max: 80, step: 10, v: 40 },
      { k: 'w', label: 'Longest wait in ms', min: 10, max: 100, step: 10, v: 50 }],
    tips: [
      { t: 'Two connections, each held for 40 ms.', set: { at: '0 5 10 15 20 25 60 65', c: 2, h: 40, w: 50 }, play: true },
      { t: 'Twice as many connections.', set: { at: '0 5 10 15 20 25 60 65', c: 4, h: 40, w: 50 }, play: true },
      { t: 'Still two, but each is held for only 10 ms.', set: { at: '0 5 10 15 20 25 60 65', c: 2, h: 10, w: 50 }, play: true }],
    code: { python: `def handle(request):
@take     conn = pool.take(wait=LIMIT)
@late     # nobody gave one back in time: PoolTimeout
@use     rows = conn.query(...)
@back     pool.give_back(conn)` },
    frames(p) {
      const at = nums(p.at, 0, 150, 'Arrival times', 9).sort((a, b) => a - b), free = Array(p.c).fill(0), bars = [], fr = [], T = Math.max(160, at[at.length - 1] + p.w + p.h + 10); let maxw = 0, no = 0;
      fr.push({ bars: [], T, c: p.c, maxw, no, say: `The pool has opened ${pl(p.c, 'connection')} before the first request.`, calc: `pool = ${p.c}`, line: '' });
      at.forEach((a, i) => {
        const k = free.indexOf(Math.min(...free)), s = Math.max(a, free[k]), w = s - a;
        if (w > p.w) { no++; bars.push({ i, k: -1, a, s: a + p.w }); fr.push({ bars: bars.slice(), T, c: p.c, maxw: maxw = Math.max(maxw, p.w), no, say: `Request ${i + 1} waits ${p.w} ms and gives up. No connection came back in time.`, calc: `${i + 1}: would wait ${w} > ${p.w}`, line: ['take', 'late'] }); return; }
        free[k] = s + p.h; maxw = Math.max(maxw, w); bars.push({ i, k, a, s, e: s + p.h });
        fr.push({ bars: bars.slice(), T, c: p.c, maxw, no, say: w ? `Request ${i + 1} has to wait ${w} ms for connection ${k + 1}.` : `Request ${i + 1} gets connection ${k + 1} at once.`, calc: `${i + 1}: ${a} + ${w} = ${s}`, line: ['take', 'use', 'back'] });
      });
      return fr;
    },
    paint(z, f) {
      const X = v => 110 + v * 530 / f.T, n = f.bars.length - 1;
      for (let v = 0; v <= f.T; v += 40) { MLZ.D.line(z.g, X(v), 30, X(v), 60 + f.c * 34, z.col.line, 0.8, [2, 5]); t(z, v + ' ms', X(v), 18, { a: 'center', s: 10.5, c: 'ink2' }); }
      for (let k = 0; k < f.c; k++) { t(z, 'connection ' + (k + 1), 8, 52 + k * 34, { s: 11.5, b: true }); MLZ.D.line(z.g, 110, 52 + k * 34, 640, 52 + k * 34, z.col.line, 1); }
      f.bars.forEach((b, i) => { if (b.k >= 0) cell(z, X(b.s), 39 + b.k * 34, X(b.e) - X(b.s) - 1, 26, b.i + 1, 'accent', { on: i === n }); });
      const y0 = 70 + f.c * 34; t(z, 'waiting', 8, y0 + 8, { s: 11.5, b: true });
      f.bars.forEach((b, i) => { if (b.s > b.a) { const y = y0 + (i % 5) * 13 + 2; MLZ.rr(z.g, X(b.a), y, Math.max(3, X(b.s) - X(b.a)), 10, 3, { fill: FDZ.col(z, b.k < 0 ? 'red' : 'orange') }); t(z, String(b.i + 1), X(b.a) - 5, y + 5, { a: 'right', s: 9.5 }); } });
      t(z, `longest wait ${f.maxw} ms, gave up: ${f.no}`, 330, 314, { a: 'center', s: 13, b: true, c: f.no ? 'red' : 'ink' });
    }
  });

  CW.trace('sdsvprobe', {
    title: 'A sick database and a zealous doctor',
    sub: 'Three copies of a service run in Kubernetes. The database is away from second 20 until second 50. Choose what the liveness probe asks. It runs every 10 seconds, and three failures in a row mean a restart. A restart takes 30 seconds.',
    ask: 'The database is ill. Does it help to restart everyone who depends on it?',
    rule: 'LIVENESS ASKS ONLY: WOULD A RESTART HELP?',
    take: f => `The database was away for 30 seconds. The service could not take orders for ${last(f).bad} seconds${last(f).p.deep ? ', and the restarts are the reason for the difference.' : '.'}`,
    W: 660, H: 320,
    params: [{ k: 'deep', label: 'The liveness probe also asks the database', type: 'check', v: true }],
    tips: [{ t: 'The probe asks the database too.', set: { deep: true }, play: true }, { t: 'The probe asks only the process itself.', set: { deep: false }, play: true }],
    frames(p) {
      const fr = []; let fails = 0, up = -1, bad = 0;
      for (let s = 0; s <= 90; s += 10) {
        const db = s < 20 || s >= 50; let st, say, calc;
        if (up > s) { st = 'starting'; say = db && s >= 50 ? 'The database is back, and nobody is there to use it. All three copies are still starting.' : 'All three copies are starting again. They cannot even say that something is wrong.'; calc = `${up - s} s until ready`; }
        else {
          if (up === s) { fails = 0; up = -1; }
          if (p.deep && !db) fails++; else fails = 0;
          if (fails === 3) { up = s + 30; st = 'restarted'; say = 'This is the third failure in a row. Kubernetes restarts all three copies, although none of them was broken.'; calc = '3 failures, restart'; }
          else if (!db) { st = 'waiting'; say = p.deep ? `The database is away. The liveness probe of every copy fails, ${pl(fails, 'time')} so far.` : 'The database is away. The copies are alive, and they tell their customers to try again later.'; calc = p.deep ? `failures = ${fails}` : 'alive ✓'; }
          else { st = 'serving'; say = s === 50 ? 'The database is back. The copies use it again at once.' : 'All is well. The copies take orders.'; calc = 'orders ✓'; }
        }
        if (st !== 'serving' && s < 90) bad += 10;
        fr.push({ s, db, st, say, calc, bad, p, h: (fr.length ? last(fr).h : []).concat([st]) });
      }
      return fr;
    },
    paint(z, f) {
      const C = { serving: 'green', waiting: 'orange', restarted: 'red', starting: 'purple' };
      t(z, `second ${f.s}`, 330, 20, { a: 'center', s: 14, b: true });
      const db = FDZ.node(z, 500, 80, 146, 74, 'Database', f.db ? 'answers' : 'away', { col: f.db ? 'green' : 'red', on: !f.db });
      for (let i = 0; i < 3; i++) { const b = FDZ.node(z, 14, 44 + i * 56, 200, 46, 'Copy ' + (i + 1), '', { col: C[f.st], on: true }); t(z, f.st, 204, 68 + i * 56, { a: 'right', s: 12, b: true }); FDZ.link(z, b, db, '', { col: f.db && f.st === 'serving' ? 'green' : 'ink2', dash: f.st === 'serving' ? undefined : [4, 4] }); }
      f.h.forEach((s, i) => { cell(z, 14 + i * 63, 232, 59, 28, i * 10 + ' s', C[s], { on: i === f.h.length - 1, s: 11 }); });
      t(z, `seconds without orders so far: ${f.bad}`, 330, 290, { a: 'center', s: 13, b: true });
    }
  });

  CW.trace('sdsvdrain', {
    title: 'Closing the shop without losing anyone',
    sub: 'A copy of the service must stop at second 0. The load balancer hears of it only at second 3. One request arrives each second and takes 2 seconds. Choose how the copy behaves.',
    ask: 'The shop closes. What about the people who are inside, and those who have not heard of it?',
    rule: 'KEEP SERVING UNTIL NOBODY IS SENT, THEN FINISH, THEN GO',
    take: f => { const l = last(f); return l.ref + l.cut ? `${pl(l.ref, 'request')} refused and ${l.cut} cut off. A planned stop became an accident for these customers.` : 'Nobody was lost. The copy waited until the news had spread, and then it finished what it had begun.'; },
    W: 660, H: 310,
    params: [{ k: 'd', label: 'Keep serving for so many seconds', min: 0, max: 6, v: 0 }, { k: 'fin', label: 'Finish the running requests', type: 'check', v: false }],
    tips: [
      { t: 'The process stops at once.', set: { d: 0, fin: false }, play: true },
      { t: 'It finishes what is running, but closes its door at once.', set: { d: 0, fin: true }, play: true },
      { t: 'It goes on for 4 seconds, and then finishes.', set: { d: 4, fin: true }, play: true }],
    code: { python: `def on_sigterm():
@wait     sleep(DELAY)            # the news spreads
@close     server.stop_accepting()
@fin     wait_for_running_requests()
@exit     exit(0)` },
    frames(p) {
      const fr = [], rq = []; let ref = 0, cut = 0;
      const add = (now, say, calc, line) => fr.push({ now, rq: rq.map(r => ({ ...r })), ref, cut, d: p.d, say, calc, line });
      rq.push({ a: -1, to: 'old', st: 'run' });
      add(0, 'Second 0. The copy gets the signal to stop, and one request is still running.', 'SIGTERM', p.d ? 'wait' : 'close');
      for (let s = 0; s <= 6; s++) {
        if (s === p.d) {
          const run = rq.filter(r => r.to === 'old' && r.st === 'run' && r.a + 2 > s);
          if (!p.fin && run.length) { run.forEach(r => { r.st = 'cut'; cut++; }); add(s, `Second ${s}. The process ends and tears ${pl(run.length, 'running request')} in two.`, `cut off: ${cut}`, 'exit'); }
          else add(s, `Second ${s}. The door closes. ${run.length ? `${pl(run.length, 'request')} may still finish.` : 'Nobody is inside.'}`, `running: ${run.length}`, ['close', 'fin']);
        }
        if (s === 3) add(s, 'Second 3. The load balancer has heard of it. New requests go to other copies from now on.', 'news arrived', '');
        rq.forEach(r => { if (r.st === 'run' && r.a + 2 <= s) r.st = 'ok'; });
        if (s >= 3) { rq.push({ a: s, to: 'other', st: 'ok' }); add(s, `Second ${s}. The next request goes to another copy.`, 'other copy ✓', ''); }
        else if (s < p.d) { rq.push({ a: s, to: 'old', st: 'run' }); add(s, `Second ${s}. A new request still comes here, and the copy still serves it.`, 'served here ✓', 'wait'); }
        else { rq.push({ a: s, to: 'old', st: 'ref' }); ref++; add(s, `Second ${s}. A new request still comes here, and the door is closed.`, `refused: ${ref}`, ''); }
      }
      return fr;
    },
    paint(z, f) {
      const X = s => 120 + s * 62, C = { run: 'accent', ok: 'green', cut: 'red', ref: 'red' };
      for (let s = -1; s <= 7; s++) { t(z, s + ' s', X(s), 16, { a: 'center', s: 10.5, c: 'ink2' }); MLZ.D.line(z.g, X(s), 26, X(s), 236, z.col.line, 0.7, [2, 5]); }
      t(z, 'this copy', 6, 60, { s: 11.5, b: true, w: 50 }); t(z, 'others', 6, 206, { s: 11.5, b: true });
      MLZ.D.line(z.g, X(3), 26, X(3), 236, FDZ.col(z, 'purple'), 2); t(z, 'balancer knows', X(3) + 5, 244, { s: 10.5, b: true, c: 'purple' });
      MLZ.D.line(z.g, X(f.d), 26, X(f.d), 172, FDZ.col(z, 'orange'), 2); t(z, 'door closes', X(f.d) + (f.d ? 5 : -5), 180, { s: 10.5, b: true, c: 'orange', a: f.d ? undefined : 'right' });
      f.rq.forEach((r, i) => { const y = r.to === 'other' ? 194 + ((r.a - 3) % 2) * 20 : 34 + (i % 6) * 23, w = r.st === 'ref' ? 60 : 122; cell(z, X(r.a) + 1, y, w, 19, { run: 'running', ok: 'done', cut: 'cut off', ref: 'refused' }[r.st], C[r.st], { on: i === f.rq.length - 1, s: 10.5 }); });
      t(z, `refused ${f.ref}, cut off ${f.cut}`, 330, 284, { a: 'center', s: 14, b: true, c: f.ref + f.cut ? 'red' : 'green' });
    }
  });
})();

/* ================================================================ 6.7 resilience */
(() => {
  const { t, cell, pl } = SVZ;
  const last = f => f[f.length - 1];

  CW.trace('sdsvbudget', {
    title: 'Who still works when the customer has gone',
    sub: 'A customer waits a fixed time. Service A works, then calls B, B works, then calls C. Choose the times in milliseconds, and whether each service tells the next one how much time is left.',
    ask: 'The customer has closed the page. Who in the back still sweats for him?',
    rule: 'TIME LEFT = LIMIT − TIME ALREADY SPENT',
    take: f => { const l = last(f); return l.waste ? `${l.waste} ms of work were done for a customer who had left. Each service had its own patience and knew nothing of his.` : l.no ? 'The last service refused at once, because the time could not be enough. The customer got a clear message in time.' : 'Everything fitted into the time, so the limit did no harm.'; },
    W: 660, H: 290,
    params: [{ k: 'tot', label: 'The customer waits', min: 400, max: 2000, step: 100, v: 1000 }, { k: 'a', label: 'Work of A', min: 100, max: 800, step: 100, v: 300 }, { k: 'b', label: 'Work of B', min: 100, max: 800, step: 100, v: 400 }, { k: 'c', label: 'Work of C', min: 100, max: 1500, step: 100, v: 900 }, { k: 'pass', label: 'Pass on the time that is left', type: 'check', v: false }],
    tips: [
      { t: 'Nobody tells the next one about the limit.', set: { tot: 1000, a: 300, b: 400, c: 900, pass: false }, play: true },
      { t: 'The time that is left travels with the call.', set: { tot: 1000, a: 300, b: 400, c: 900, pass: true }, play: true },
      { t: 'C is quick today, and all fits.', set: { tot: 1000, a: 300, b: 400, c: 200, pass: true }, play: true }],
    code: { python: `def handle(request):
@left     left = request.deadline - now()
@no     if left < USUAL_TIME: return "too late"
@work     do_my_part()
@call     call_next(deadline=request.deadline)` },
    frames(p) {
      const fr = [], sp = []; let now = 0, waste = 0; const T = Math.max(p.tot, p.a + p.b + p.c) + 100;
      const add = (say, calc, line, o = {}) => fr.push({ sp: sp.slice(), tot: p.tot, T, waste, now, say, calc, line, ...o });
      add(`The customer sends a request. He will wait ${p.tot} ms.`, `limit = ${p.tot}`, '');
      for (const [n, w, i] of [['A', p.a, 1], ['B', p.b, 2], ['C', p.c, 3]]) {
        const left = p.tot - now;
        if (p.pass && left < w) { sp.push({ i, a: now, b: now + 30, no: true }); add(`Service ${n} sees that ${Math.max(0, left)} ms are left and that it needs ${w}. It refuses at once.`, `${p.tot} − ${now} = ${left} < ${w}`, ['left', 'no'], { no: true }); add('The refusal travels back. The customer reads a clear message, and nobody works any more.', `answer at ${now + 30} ms`, 'no', { no: true }); return fr; }
        const e = now + w; sp.push({ i, a: now, b: e }); if (e > p.tot) waste += e - Math.max(now, p.tot); now = e;
        add(`Service ${n} works for ${w} ms${e > p.tot ? ', and in the middle of it the customer gives up' : ''}.`, p.pass ? `${p.tot} − ${e} = ${p.tot - e} left` : `${e - w} + ${w} = ${e}`, ['work', 'call']);
      }
      add(now > p.tot ? `The answer is ready after ${now} ms. Nobody is there to read it.` : `The answer is ready after ${now} ms, in time for the customer.`, now > p.tot ? `wasted: ${waste} ms` : `${now} ≤ ${p.tot} ✓`, '', { fin: true });
      return fr;
    },
    paint(z, f) {
      const X = v => 100 + v * 545 / f.T, R = ['Customer', 'Service A', 'Service B', 'Service C'];
      R.forEach((n, i) => { t(z, n, 8, 50 + i * 46, { s: 12.5, b: true }); MLZ.D.line(z.g, 100, 50 + i * 46, 645, 50 + i * 46, z.col.line, 1); });
      cell(z, X(0), 36, X(f.tot) - X(0), 28, 'waits ' + f.tot + ' ms', 'purple');
      f.sp.forEach((s, k) => { const y = 36 + s.i * 46, on = k === f.sp.length - 1; if (s.no) { cell(z, X(s.a), y, 60, 28, 'refuses', 'orange', { on }); return; } if (s.b <= f.tot || s.a >= f.tot) cell(z, X(s.a), y, X(s.b) - X(s.a), 28, (s.b - s.a) + ' ms', s.b <= f.tot ? 'green' : 'red', { on }); else { cell(z, X(s.a), y, X(f.tot) - X(s.a), 28, (f.tot - s.a) + '', 'green', { on }); cell(z, X(f.tot), y, X(s.b) - X(f.tot), 28, (s.b - f.tot) + ' for nobody', 'red', { on }); } });
      MLZ.D.line(z.g, X(f.tot), 22, X(f.tot), 216, FDZ.col(z, 'red'), 2, [6, 4]); t(z, 'the customer leaves', X(f.tot) - 6, 14, { a: 'right', s: 11, b: true, c: 'red' });
      t(z, `work for nobody: ${f.waste} ms`, 330, 262, { a: 'center', s: 14, b: true, c: f.waste ? 'red' : 'green' });
    }
  });

  CW.trace('sdsvstorm', {
    title: 'How one click becomes many queries',
    sub: 'A request passes several services, and the database at the end fails every time. Choose how often each service tries.',
    ask: 'Each service only tries three times. How can that bury the database?',
    rule: 'TRIES AT THE BOTTOM = TRIES<sup>LAYERS</sup>',
    take: f => { const l = last(f); return l.one ? `One click became ${l.n[l.n.length - 1]} queries, because only one layer repeats.` : `One click became ${l.n[l.n.length - 1]} queries. Each layer multiplied what came from above.`; },
    W: 660, H: 300,
    params: [{ k: 'l', label: 'Layers that call onwards', min: 1, max: 5, v: 3 }, { k: 'r', label: 'Tries of each layer', min: 1, max: 4, v: 4 }, { k: 'one', label: 'Only the last layer repeats', type: 'check', v: false }],
    tips: [
      { t: 'Three layers with four tries each.', set: { l: 3, r: 4, one: false }, play: true },
      { t: 'Five layers with three tries each.', set: { l: 5, r: 3, one: false }, play: true },
      { t: 'The same five layers, and only the last one repeats.', set: { l: 5, r: 3, one: true }, play: true }],
    frames(p) {
      const n = [1], fr = [{ n: [1], l: p.l, one: p.one, say: 'A customer clicks once.', calc: '1 click' }];
      for (let i = 1; i <= p.l; i++) { const r = p.one && i < p.l ? 1 : p.r, v = n[n.length - 1] * r; n.push(v); fr.push({ n: n.slice(), l: p.l, one: p.one, say: r === 1 ? `Layer ${i} calls once and passes a failure straight back.` : `Layer ${i} tries ${r} times for each call that reaches it.`, calc: `${n[i - 1]} × ${r} = ${v}` }); }
      fr.push({ ...last(fr), fin: true, say: `The database gets ${pl(n[p.l], 'query').replace('querys', 'queries')} for one click, in the minute in which it is already failing.`, calc: `${n[p.l]} for 1` }); return fr;
    },
    paint(z, f) {
      const m = f.l + 1, w = 644 / m - 10, max = Math.max(...f.n);
      for (let i = 0; i <= f.l; i++) { const x = 8 + i * (644 / m), v = f.n[i], h = v ? Math.max(4, 120 * v / max) : 0; if (v) MLZ.rr(z.g, x + w / 2 - 18, 180 - h, 36, h, 4, { fill: FDZ.col(z, i === f.l && v > 4 ? 'red' : 'accent') }); if (v) t(z, String(v), x + w / 2, 168 - h, { a: 'center', s: 15, b: true }); cell(z, x, 192, w, 40, i === 0 ? 'customer' : i === f.l ? 'layer ' + i + ' to DB' : 'layer ' + i, i === f.n.length - 1 ? 'accent' : '', { on: i === f.n.length - 1 }); }
      if (f.fin) FDZ.banner(z, `1 click, ${last(f.n)} ${last(f.n) === 1 ? 'query' : 'queries'}`, last(f.n) < 5); else t(z, 'calls that this layer sends', 330, 20, { a: 'center', s: 12, c: 'ink2' });
    }
  });

  CW.trace('sdsvtokens', {
    title: 'Pocket money for retries',
    sub: 'Each failure costs 1 token, and each success earns a part of a token. A retry is allowed only while more than half of the tokens are left. Type the results of the calls: s for success, f for failure.',
    ask: 'How can a client know that now is a bad moment to try again, without asking anybody?',
    rule: 'A FAILURE COSTS 1.  A SUCCESS EARNS A LITTLE.  BELOW HALF: NO RETRIES',
    take: f => { const l = last(f); return `${l.yes} of ${l.fails} failures were repeated. Single failures are repeated as before, and a long row of them switches the retries off.`; },
    W: 660, H: 290,
    params: [{ k: 'r', label: 'Results', type: 'text', v: 'ssfssffffffffsss' }, { k: 'm', label: 'Most tokens', min: 4, max: 12, step: 2, v: 10 }, { k: 'g', label: 'Earned by a success', type: 'select', v: '0.1', opts: [['0.1', '0.1'], ['0.5', '0.5'], ['1', '1']] }],
    tips: [
      { t: 'One accident, and then the service goes down.', set: { r: 'ssfssffffffffsss', m: 10, g: '0.1' }, play: true },
      { t: 'One failure now and then. Each one is repeated.', set: { r: 'ssssfssssssfssss', m: 10, g: '0.5' }, play: true }],
    code: { python: `if ok:
@ok     tokens = min(MOST, tokens + RATIO)
else:
@bad     tokens = max(0, tokens - 1)
@retry     if tokens > MOST / 2:
@retry         try_again()` },
    frames(p) {
      const s = String(p.r).toLowerCase().replace(/[^a-z]/g, ''); if (!s || /[^sf]/.test(s)) throw new Error('Use only the letters s and f.'); if (s.length > 20) throw new Error('At most 20 calls, so that the picture stays readable.');
      let k = p.m, yes = 0, fails = 0; const g = +p.g, h = [], fr = [{ h: [], k, m: p.m, yes, fails, s, say: `The client begins with ${p.m} tokens. Retries stop at ${p.m / 2}.`, calc: `tokens = ${p.m}`, line: '' }];
      [...s].forEach((c, i) => {
        const b = k; if (c === 's') { k = Math.min(p.m, SDZ.r(k + g, 1)); h.push('s'); fr.push({ h: h.slice(), k, m: p.m, yes, fails, s, say: `Call ${i + 1} succeeds.${k > b ? ' The client earns a little.' : ' The purse is already full.'}`, calc: `min(${p.m}, ${b} + ${g}) = ${k}`, line: 'ok' }); return; }
        fails++; k = Math.max(0, SDZ.r(k - 1, 1)); const ok = k > p.m / 2; if (ok) yes++; h.push(ok ? 'r' : 'x');
        fr.push({ h: h.slice(), k, m: p.m, yes, fails, s, say: ok ? `Call ${i + 1} fails. There are enough tokens, so it is tried again.` : `Call ${i + 1} fails. The purse is half empty, so the failure is reported and not repeated.`, calc: `${b} − 1 = ${k} ${ok ? '>' : '≤'} ${p.m / 2}`, line: ['bad', 'retry'] });
      });
      return fr;
    },
    paint(z, f) {
      t(z, 'tokens', 8, 44, { s: 13, b: true }); SDZ.bar(z, 70, 28, 500, 32, f.k / f.m, { col: f.k > f.m / 2 ? 'green' : 'red' }); t(z, String(f.k), 584, 45, { s: 18, b: true });
      MLZ.D.line(z.g, 320, 18, 320, 72, FDZ.col(z, 'red'), 2.4); t(z, `retries stop at ${f.m / 2}`, 320, 84, { a: 'center', s: 11, b: true, c: 'red' });
      const w = 644 / f.s.length; [...f.s].forEach((c, i) => { const q = f.h[i]; cell(z, 8 + i * w, 120, w - 4, 44, q ? (q === 's' ? 'ok' : 'fail') : '', q ? (q === 's' ? 'green' : 'red') : '', { on: i === f.h.length - 1, s: 11 }); if (q === 'r' || q === 'x') cell(z, 8 + i * w, 170, w - 4, 34, q === 'r' ? 'again' : 'stop', q === 'r' ? 'accent' : 'orange', { on: i === f.h.length - 1, s: 11 }); });
      t(z, `failures ${f.fails}, repeated ${f.yes}`, 330, 250, { a: 'center', s: 14, b: true });
    }
  });

  CW.trace('sdsvbreaker', {
    title: 'The circuit breaker',
    sub: 'One call is wanted each second. Type how the other service is at each second: u for up, d for down. Choose after how many failures in a row the breaker opens, and how many seconds it stays open.',
    ask: 'The shop next door has not opened for three days. Do you still walk there every morning?',
    rule: 'CLOSED: CALL.  OPEN: DO NOT EVEN TRY.  HALF OPEN: ONE TRIAL',
    take: f => { const l = last(f); return `${l.slow} calls waited for a dead service, and ${l.fast} were answered at once with no. ${l.miss ? `Refused although the service was up: ${l.miss}. That is the price.` : ''}`; },
    W: 660, H: 330,
    params: [{ k: 's', label: 'State of the other service, second by second', type: 'text', v: 'uuddddddduuuuu' }, { k: 'n', label: 'Failures that open it', min: 1, max: 5, v: 3 }, { k: 'o', label: 'Seconds it stays open', min: 1, max: 6, v: 4 }],
    tips: [
      { t: 'The service is down for seven seconds.', set: { s: 'uuddddddduuuuu', n: 3, o: 4 }, play: true },
      { t: 'It fails only now and then. The breaker stays closed.', set: { s: 'uuduuduuduuduu', n: 3, o: 4 }, play: true },
      { t: 'A nervous breaker that opens after one failure.', set: { s: 'uuduuduuduuduu', n: 1, o: 4 }, play: true }],
    code: { python: `if state == "open" and now >= opened + REST:
@half     state = "half open"
@fast if state == "open": raise Refused
@call ok = call_the_service()
@good if ok: state, failures = "closed", 0
@bad else: failures += 1
@open if not ok and (state == "half open" or failures == LIMIT):
@open     state, opened = "open", now` },
    frames(p) {
      const s = String(p.s).toLowerCase().replace(/[^a-z]/g, ''); if (!s || /[^ud]/.test(s)) throw new Error('Use only the letters u and d.'); if (s.length > 18) throw new Error('At most 18 seconds, so that the picture stays readable.');
      let st = 'closed', c = 0, at = 0, slow = 0, fast = 0, miss = 0; const h = [], fr = [];
      const add = (say, calc, line) => fr.push({ s, h: h.slice(), st, c, n: p.n, slow, fast, miss, say, calc, line });
      add('The breaker is closed, so calls go through. This is the normal state.', 'failures = 0', '');
      [...s].forEach((u, i) => {
        if (st === 'open' && i >= at + p.o) { st = 'half open'; add(`Second ${i + 1}. The rest is over. The breaker lets one single call through as a trial.`, 'state = half open', 'half'); }
        if (st === 'open') { fast++; if (u === 'u') miss++; h.push('no'); add(`Second ${i + 1}. The breaker is open. The call is refused at once${u === 'u' ? ', although the service is back' : ' and costs no time'}.`, 'refused', 'fast'); return; }
        const tr = st === 'half open';
        if (u === 'u') { h.push('ok'); st = 'closed'; c = 0; add(tr ? `Second ${i + 1}. The trial works. The breaker closes again.` : `Second ${i + 1}. The call works.`, 'failures = 0', ['call', 'good']); }
        else { slow++; c++; h.push('bad'); if (tr || c >= p.n) { st = 'open'; at = i + 1; add(tr ? `Second ${i + 1}. The trial fails. The breaker stays open for another ${p.o} seconds.` : `Second ${i + 1}. This is failure number ${c} in a row. The breaker opens.`, tr ? 'trial ✗' : `${c} = ${p.n}, open`, ['call', 'bad', 'open']); } else add(`Second ${i + 1}. The call waits and fails.`, `failures = ${c}`, ['call', 'bad']); }
      });
      return fr;
    },
    paint(z, f) {
      const S = ['closed', 'open', 'half open'], C = ['green', 'red', 'orange'], D = ['calls go through', 'nobody calls', 'one trial'], b = S.map((s, i) => FDZ.node(z, 30 + i * 222, 34, 156, 66, s, D[i], { col: C[i], on: f.st === s }));
      FDZ.link(z, b[0], b[1], '', {}); FDZ.link(z, b[1], b[2], '', {}); t(z, `failures in a row: ${f.st === 'closed' ? f.c : f.n} of ${f.n}`, 330, 16, { a: 'center', s: 12.5, b: true });
      const w = 580 / f.s.length; t(z, 'service', 6, 146, { s: 11, b: true }); t(z, 'call', 6, 190, { s: 11, b: true });
      [...f.s].forEach((u, i) => { const x = 70 + i * w; cell(z, x, 132, w - 3, 28, u === 'u' ? 'up' : 'down', u === 'u' ? 'green' : 'red', { s: 10 }); const q = f.h[i]; cell(z, x, 170, w - 3, 40, q === 'ok' ? 'ok' : q === 'bad' ? 'fail' : q === 'no' ? 'no' : '', q ? { ok: 'green', bad: 'red', no: 'orange' }[q] : '', { on: i === f.h.length - 1, s: 11 }); t(z, String(i + 1), x + w / 2, 222, { a: 'center', s: 10, c: 'ink2' }); });
      t(z, `waited for a dead service: ${f.slow}`, 40, 258, { s: 13, b: true, c: 'red' }); t(z, `refused at once: ${f.fast}`, 300, 258, { s: 13, b: true, c: 'orange' }); t(z, `refused by mistake: ${f.miss}`, 470, 258, { s: 13, b: true, c: 'purple' });
      FDZ.banner(z, 'state: ' + f.st, f.st === 'closed');
    }
  });

  CW.trace('sdsvbulk', {
    title: 'One leak and the whole ship',
    sub: 'A service has 12 workers. Each second some requests need the reviews and some need the stock. The stock answers at once. The reviews hang and hold their worker for many seconds.',
    ask: 'The reviews are broken. Why can nobody buy anything any more?',
    rule: 'GIVE EACH NEIGHBOUR ITS OWN SMALL SHARE',
    take: f => { const l = last(f); return `${l.lost} of ${l.all} buyers were turned away. ${l.lost ? 'The hanging reviews had taken every worker, also those that the buyers needed.' : l.split ? 'The hanging reviews could only take their own share.' : 'Each worker came back before it was needed again. A short timeout does part of the same work.'}`; },
    W: 660, H: 300,
    params: [{ k: 'split', label: 'Separate shares for reviews and stock', type: 'check', v: false }, { k: 'r', label: 'Requests for reviews per second', min: 1, max: 6, v: 3 }, { k: 'h', label: 'Seconds that the reviews hang', min: 2, max: 9, v: 8 }],
    tips: [
      { t: 'All workers in one pool.', set: { split: false, r: 3, h: 8 }, play: true },
      { t: 'Four workers for the reviews and eight for the rest.', set: { split: true, r: 3, h: 8 }, play: true },
      { t: 'One pool, and a timeout of 2 seconds.', set: { split: false, r: 3, h: 2 }, play: true }],
    frames(p) {
      const w = Array(12).fill(0), fr = []; let lost = 0, all = 0, rl = 0;
      fr.push({ w: w.slice(), s: 0, lost, all, rl, split: p.split, say: 'Twelve workers are free.', calc: '12 free' });
      for (let s = 1; s <= 8; s++) {
        for (let i = 0; i < 12; i++) if (w[i] && w[i] <= s) w[i] = 0;
        let got = 0; for (let k = 0; k < p.r; k++) { const i = w.findIndex((v, j) => !v && (!p.split || j < 4)); if (i >= 0) { w[i] = s + p.h; got++; } else rl++; }
        const free = w.filter((v, j) => !v && (!p.split || j >= 4)).length; all += 3; const no = Math.max(0, 3 - free); lost += no;
        const hang = w.filter(Boolean).length;
        fr.push({ w: w.slice(), s, lost, all, rl, split: p.split, buy: 3 - no, say: no ? `Second ${s}. ${hang} workers hang in the reviews. ${pl(no, 'buyer')} finds no free worker.`.replace('buyers finds', 'buyers find') : `Second ${s}. ${hang} workers hang in the reviews. The three buyers are still served.`, calc: `free for buyers: ${free}` });
      }
      return fr;
    },
    paint(z, f) {
      t(z, f.s ? `second ${f.s}` : 'before the first second', 330, 18, { a: 'center', s: 14, b: true });
      for (let i = 0; i < 12; i++) { const x = 28 + (i % 6) * 102 + (f.split && i % 6 >= 4 ? 0 : 0), y = 50 + (i / 6 | 0) * 62; const buy = !f.w[i] && f.s && f.buy > f.w.slice(0, i).filter((v, j) => !v && (!f.split || j >= 4)).length && (!f.split || i >= 4); cell(z, x, y, 94, 50, f.w[i] ? 'hangs' : buy ? 'buyer' : 'free', f.w[i] ? 'red' : buy ? 'green' : '', { dash: f.split && i < 4 ? [5, 4] : undefined, s: 13 }); }
      if (f.split) t(z, 'dashed border: the four workers of the reviews', 330, 184, { a: 'center', s: 11.5, c: 'ink2' });
      t(z, `buyers served ${f.all - f.lost}, turned away ${f.lost}`, 330, 214, { a: 'center', s: 14, b: true, c: f.lost ? 'red' : 'green' });
      if (f.s === 8) FDZ.banner(z, f.lost ? 'One sick neighbour stopped the whole service' : 'The damage stayed in one place', !f.lost);
    }
  });

  CW.trace('sdsvmeta', {
    title: 'The failure that feeds itself',
    sub: 'A database can answer 300 requests per second. Above that all answers come too late. The network is gone from second 3 to second 5. A request that got no answer is sent once more in the next second.',
    ask: 'The cause has been repaired. Why is the system still down?',
    rule: 'NEW REQUESTS + REPEATED REQUESTS MUST STAY UNDER THE LIMIT',
    take: f => { const l = last(f); return l.ok && l.rep + l.load > 300 ? 'Somebody had to push. With half of the people outside, the repeated requests fitted in as well, the pile was gone, and then everybody could come back.' : l.ok ? `The system came back by itself, because ${l.load} + ${l.rep} = ${l.load + l.rep} stays under 300.` : `The network has been fine since second 6, and still nothing works. ${l.load} new and ${l.load} repeated requests are ${2 * l.load}, and the limit is 300.`; },
    W: 660, H: 330,
    params: [{ k: 'l', label: 'New requests per second', min: 100, max: 290, step: 10, v: 280 }, { k: 'pol', label: 'Repeating', type: 'select', v: 'all', opts: [['all', 'Every failed request, once'], ['few', 'At most 15 per second'], ['none', 'Never']] }, { k: 'cut', label: 'From second 9 to 10 let only half of the people in', type: 'check', v: false }],
    tips: [
      { t: 'A busy system, and every failure is repeated.', set: { l: 280, pol: 'all', cut: false }, play: true },
      { t: 'The same accident with less load.', set: { l: 140, pol: 'all', cut: false }, play: true },
      { t: 'Busy again, with a budget for repeating.', set: { l: 280, pol: 'few', cut: false }, play: true },
      { t: 'Down, and somebody turns half of the people away for two seconds.', set: { l: 280, pol: 'all', cut: true }, play: true }],
    frames(p) {
      const h = [], fr = []; let failed = 0;
      for (let s = 1; s <= 13; s++) {
        const net = s >= 3 && s <= 5, nw = p.cut && (s === 9 || s === 10) ? p.l / 2 : p.l, rep = p.pol === 'none' ? 0 : p.pol === 'few' ? Math.min(15, failed) : failed, sum = nw + rep, ok = !net && sum <= 300;
        failed = ok ? 0 : nw; h.push({ nw, rep, ok, net });
        fr.push({ h: h.slice(), ok, load: p.l, rep: p.pol === 'none' ? 0 : p.pol === 'few' ? 15 : p.l, say: net ? `Second ${s}. The network is gone. Nothing arrives, and the failed requests will be repeated.`.replace(', and the failed requests will be repeated', p.pol === 'none' ? '' : ', and failed requests will be repeated') : ok ? `Second ${s}. ${rep ? 'The repeated requests fit in as well.' : 'All requests are answered in time.'}` : `Second ${s}. The network is ${s === 6 ? 'back' : 'fine'}, and the database gets ${sum} requests. All answers come too late.`, calc: `${nw} + ${rep} = ${sum}${net ? '' : ok ? ' ≤ 300 ✓' : ' > 300 ✗'}` });
      }
      return fr;
    },
    paint(z, f) {
      const Y = v => 250 - v * 200 / 600; MLZ.D.line(z.g, 46, 250, 650, 250, z.col.line, 1.2);
      [0, 300, 600].forEach(v => t(z, String(v), 38, Y(v), { a: 'right', s: 10.5, c: 'ink2' }));
      f.h.forEach((q, i) => { const x = 54 + i * 46, on = i === f.h.length - 1; MLZ.rr(z.g, x, Y(q.nw), 36, 250 - Y(q.nw), 3, { fill: FDZ.col(z, q.net ? 'ink2' : q.ok ? 'green' : 'red'), stroke: on ? z.col.ink : undefined, w: on ? 2 : 0 }); if (q.rep) MLZ.rr(z.g, x, Y(q.nw + q.rep), 36, Y(q.nw) - Y(q.nw + q.rep), 3, { fill: FDZ.col(z, 'orange'), stroke: on ? z.col.ink : undefined, w: on ? 2 : 0 }); t(z, String(i + 1), x + 18, 262, { a: 'center', s: 10.5, c: 'ink2' }); });
      MLZ.D.line(z.g, 46, Y(300), 650, Y(300), FDZ.col(z, 'purple'), 2, [6, 4]); t(z, 'limit 300', 52, Y(300) - 9, { a: 'left', s: 11, b: true, c: 'purple' });
      [['no network', 'ink2'], ['answered', 'green'], ['too late', 'red'], ['repeated', 'orange']].forEach(([s, c], i) => { MLZ.rr(z.g, 60 + i * 150, 14, 14, 14, 3, { fill: FDZ.col(z, c) }); t(z, s, 80 + i * 150, 22, { s: 12 }); });
      if (f.h.length === 13) FDZ.banner(z, f.ok ? 'The system recovered' : 'Still down, long after the cause is gone', f.ok);
    }
  });

  CW.trace('sdsvstatic', {
    title: 'Spare wheels in the boot',
    sub: 'The work needs 12 servers, spread over several data centres called zones. Then one zone fails. Choose whether the spare servers are already running, and whether new ones can be started during the failure.',
    ask: 'Your tyre is flat at night. Do you want a spare wheel in the car, or the address of a shop?',
    rule: 'PER ZONE = SERVERS NEEDED / (ZONES − 1)',
    take: f => { const l = last(f); return l.have >= 12 ? (l.ready ? `Nothing had to happen at all. The price is ${l.tot - 12} extra servers, ${Math.round((l.tot - 12) / 12 * 100)} percent, on every normal day.` : 'It worked, because starting servers worked on this day. Many zones fail on days when that does not work.') : `${12 - l.have} servers are missing, and the thing that should bring new ones is broken by the same failure.`; },
    W: 660, H: 310,
    params: [{ k: 'n', label: 'Zones', min: 2, max: 5, v: 3 }, { k: 'ready', label: 'The spare servers already run', type: 'check', v: true }, { k: 'cp', label: 'New servers can be started during the failure', type: 'check', v: false }],
    tips: [
      { t: 'Three zones, and the spares already run.', set: { n: 3, ready: true, cp: false }, play: true },
      { t: 'No spares, and nothing can be started.', set: { n: 3, ready: false, cp: false }, play: true },
      { t: 'Only two zones. Look at the price.', set: { n: 2, ready: true, cp: false }, play: true }],
    frames(p) {
      const per = p.ready ? Math.ceil(12 / (p.n - 1)) : null, z = p.ready ? Array(p.n).fill(per) : Array.from({ length: p.n }, (_, i) => Math.floor(12 / p.n) + (i < 12 % p.n ? 1 : 0)), tot = z.reduce((a, b) => a + b), b = { ready: p.ready, tot };
      const fr = [{ ...b, z: z.slice(), dead: -1, have: tot, say: `On a normal day ${tot} servers run in ${p.n} zones.`, calc: p.ready ? `12 / ${p.n - 1} = ${per} per zone` : '12 servers in all' }];
      const have = tot - z[0]; fr.push({ ...b, z: z.slice(), dead: 0, have, say: `Zone 1 fails, and ${z[0]} servers are gone with it.`, calc: `${tot} − ${z[0]} = ${have}` });
      if (have >= 12) { fr.push({ ...b, z: z.slice(), dead: 0, have, say: 'The other zones carry everything. Nobody had to notice, decide or start anything.', calc: `${have} ≥ 12 ✓` }); return fr; }
      fr.push({ ...b, z: z.slice(), dead: 0, have, say: `The rest is too small. The system asks for ${12 - have} new servers.`, calc: `${have} < 12 ✗` });
      if (p.cp) { const y = z.slice(); for (let k = 0; k < 12 - have; k++) y[1 + k % (p.n - 1)]++; fr.push({ ...b, z: y, dead: 0, have: 12, late: true, say: 'The new servers start after some minutes. Until then some customers were turned away.', calc: '12 ≥ 12, later' }); }
      else fr.push({ ...b, z: z.slice(), dead: 0, have, say: 'Nothing comes. Starting servers is a service too, and it suffers from the same failure.', calc: 'still ' + have });
      return fr;
    },
    paint(z, f) {
      const n = f.z.length, w = 644 / n;
      f.z.forEach((c, i) => { const d = f.dead === i; MLZ.rr(z.g, 8 + i * w, 34, w - 10, 170, 10, { fill: d ? FDZ.tint(z, 'red', 0.14) : z.col.surf, stroke: FDZ.col(z, d ? 'red' : 'line'), w: d ? 2.4 : 1.2, dash: d ? [6, 4] : undefined }); t(z, `Zone ${i + 1}${d ? ' is down' : ''}`, 8 + i * w + (w - 10) / 2, 50, { a: 'center', s: 12.5, b: true, w: w - 20 }); const per = Math.max(2, Math.min(4, (w - 20) / 38 | 0)); for (let k = 0; k < c; k++) cell(z, 16 + i * w + (k % per) * 36, 66 + (k / per | 0) * 32, 32, 26, '', d ? 'red' : 'green'); });
      t(z, `needed 12, working ${f.have}`, 330, 226, { a: 'center', s: 14, b: true, c: f.have >= 12 ? 'green' : 'red' });
      if (f.dead === 0) FDZ.banner(z, f.have >= 12 ? (f.late ? 'Enough again, after a gap' : 'Enough, without doing anything') : 'Not enough', f.have >= 12);
    }
  });

  CW.trace('sdsvshuffle', {
    title: 'Dealing servers like cards',
    sub: 'Eight servers and eight customers. Customer 1 sends a request that kills every server it reaches. Each healthy customer tries all servers of his hand. Choose how the servers are given out.',
    ask: 'One guest makes everybody ill who sits at his table. How do you seat the others?',
    rule: 'DOWN = SHARES EVERY SERVER WITH THE BAD ONE',
    take: f => { const l = last(f); return `${l.down.length - 1} of 7 healthy customers were completely down${l.part ? `, and ${l.part} lost a server and went on with the other one` : ''}. The servers were the same in every case. Only the seating changed.`; },
    W: 660, H: 330,
    params: [{ k: 'm', label: 'Giving out servers', type: 'select', v: 'all', opts: [['all', 'Everybody uses all eight'], ['shard', 'Four fixed pairs'], ['shuffle', 'Each customer gets a hand of two']] }],
    tips: [{ t: 'All customers on all servers.', set: { m: 'all' }, play: true }, { t: 'Four fixed pairs.', set: { m: 'shard' }, play: true }, { t: 'A hand of two for each.', set: { m: 'shuffle' }, play: true }],
    frames(p) {
      const H = p.m === 'all' ? Array(8).fill([0, 1, 2, 3, 4, 5, 6, 7]) : p.m === 'shard' ? Array.from({ length: 8 }, (_, i) => [(i % 4) * 2, (i % 4) * 2 + 1]) : [[1, 4], [0, 4], [2, 6], [1, 7], [3, 5], [0, 6], [5, 7], [2, 3]];
      const b = { H }, fr = [{ ...b, dead: [], down: [], part: 0, say: p.m === 'all' ? 'Every customer may use every server.' : p.m === 'shard' ? 'The servers form four pairs, and two customers share each pair.' : 'Each customer gets two servers, dealt like cards. Nearly every hand is different.', calc: p.m === 'all' ? '8 servers each' : p.m === 'shard' ? '8 / 2 = 4 pairs' : '8 × 7 / 2 = 28 hands' }];
      const dead = []; H[0].forEach((s, i) => { dead.push(s); if (p.m !== 'all' || i === 0 || i === 7) fr.push({ ...b, dead: dead.slice(), down: [], part: 0, say: p.m === 'all' && i === 0 ? 'The bad request of customer 1 kills server 1, and he tries the next one.' : p.m === 'all' ? 'He has now tried them all. Every server is dead.' : `The bad request of customer 1 kills server ${s + 1}.`, calc: `dead: ${dead.length}` }); });
      const down = [], pt = []; H.forEach((h, i) => { const l = h.filter(s => !dead.includes(s)).length; if (!l) down.push(i); else if (l < h.length) pt.push(i); });
      fr.push({ ...b, dead, down, part: pt.length, pt, say: `${down.length === 1 ? 'Nobody else is' : `${down.length - 1} other ${down.length === 2 ? 'customer is' : 'customers are'}`} down. ${pt.length ? `${pt.length} lost one server, and a second try reaches the other.` : ''}`, calc: `${down.length} of 8 down` });
      return fr;
    },
    paint(z, f) {
      for (let s = 0; s < 8; s++) cell(z, 150 + s * 62, 14, 54, 30, 'server ' + (s + 1), f.dead.includes(s) ? 'red' : 'green', { s: 11 });
      f.H.forEach((h, i) => { const y = 54 + i * 29, d = f.down.includes(i), p = (f.pt || []).includes(i); t(z, `customer ${i + 1}`, 8, y + 12, { s: 11.5, b: true, c: i === 0 ? 'red' : 'ink' }); t(z, d ? 'down' : p ? 'slower' : '', 142, y + 12, { a: 'right', s: 10.5, b: true, c: d ? 'red' : 'orange' }); for (let s = 0; s < 8; s++) { if (h.includes(s)) cell(z, 150 + s * 62, y, 54, 24, f.dead.includes(s) ? 'dead' : 'uses', f.dead.includes(s) ? 'red' : 'accent', { s: 10.5 }); else MLZ.rr(z.g, 150 + s * 62, y, 54, 24, 6, { stroke: z.col.line, w: 0.7 }); } });
      if (f.down.length) t(z, `down: ${f.down.length} of 8 customers`, 330, 306, { a: 'center', s: 14, b: true, c: f.down.length > 1 ? 'red' : 'green' });
    }
  });
})();

/* ================================================================ 6.8 monolith and microservices */
(() => {
  const { t, cell, pl } = SVZ;
  const last = f => f[f.length - 1];

  CW.trace('sdsvcut', {
    title: 'Where to cut the cake',
    sub: 'A shop is split into four services. Five wishes come in, one after the other. For each wish, count the services that must be changed and released together.',
    ask: 'A customer wants a gift wrapping. How many teams must meet for that?',
    rule: 'CUT SO THAT ONE WISH TOUCHES ONE SERVICE',
    take: f => { const l = last(f); return `${l.sum} changes for 5 wishes, ${SDZ.r(l.sum / 5)} for each. ${l.tech ? 'A cut by technique puts a piece of every wish into every service.' : 'A cut by business puts most wishes into one house.'}`; },
    W: 660, H: 320,
    params: [{ k: 'm', label: 'The cut', type: 'select', v: 'tech', opts: [['tech', 'By technique: screens, rules, data, messages'], ['biz', 'By business: catalogue, orders, payment, delivery']] }],
    tips: [{ t: 'Four services by technique.', set: { m: 'tech' }, play: true }, { t: 'Four services by business.', set: { m: 'biz' }, play: true }],
    frames(p) {
      const W = [['Gift wrapping', [0, 1, 2], [1]], ['Pay by invoice', [0, 1, 2, 3], [2]], ['Search by colour', [0, 1, 2], [0]], ['Choose the day of delivery', [0, 1, 2, 3], [1, 3]], ['Return within 30 days', [0, 1, 2, 3], [1, 2]]], tech = p.m === 'tech';
      const N = tech ? ['Screens', 'Rules', 'Data', 'Messages'] : ['Catalogue', 'Orders', 'Payment', 'Delivery'], fr = [{ N, h: [], sum: 0, tech, say: tech ? 'Each team owns one technique for the whole shop.' : 'Each team owns one part of the business, with its screens, rules and data.', calc: '4 services' }], h = []; let sum = 0;
      W.forEach(([n, a, b]) => { const c = tech ? a : b; sum += c.length; h.push({ n, c }); fr.push({ N, h: h.slice(), sum, tech, say: `The wish is: ${n.toLowerCase()}. ${c.length === 1 ? `Only ${N[c[0]]} changes, and that team can release today.` : `${c.length} services change, and their teams must agree on a day.`}`, calc: `${sum - c.length} + ${c.length} = ${sum}` }); });
      return fr;
    },
    paint(z, f) {
      f.N.forEach((n, i) => cell(z, 206 + i * 112, 14, 104, 40, n, 'accent', { on: f.h.length && last(f.h).c.includes(i), s: 12.5 }));
      f.h.forEach((w, k) => { const y = 66 + k * 38, on = k === f.h.length - 1; t(z, w.n, 8, y + 15, { s: 12, b: on, w: 190 }); for (let i = 0; i < 4; i++) cell(z, 206 + i * 112, y, 104, 30, w.c.includes(i) ? 'change' : '', w.c.includes(i) ? (w.c.length > 2 ? 'red' : w.c.length > 1 ? 'orange' : 'green') : '', { on, s: 11 }); });
      t(z, `changes so far: ${f.sum}`, 330, 288, { a: 'center', s: 14, b: true });
    }
  });

  CW.trace('sdsvchain', {
    title: 'Everybody must be well at the same time',
    sub: 'A request needs an answer from several services, one behind the other. Choose how many there are, how reliable each one is, and how many of them get their part later through a queue.',
    ask: 'Each service works 99.9 percent of the time. Is the shop as good as that?',
    rule: 'ALL TOGETHER = ONE<sup>NUMBER OF SERVICES</sup>',
    take: f => { const l = last(f); return `The request works ${l.pc} percent of the time, which means ${l.min} minutes of failure in 30 days. ${l.q ? 'What waits in a queue no longer counts for the customer.' : 'Every service that you ask on the way costs a little of it.'}`; },
    W: 660, H: 290,
    params: [{ k: 'n', label: 'Services asked by a request', min: 1, max: 8, v: 6 }, { k: 'a', label: 'Each one works', type: 'select', v: '99.9', opts: [['99', '99 percent'], ['99.5', '99.5 percent'], ['99.9', '99.9 percent'], ['99.99', '99.99 percent']] }, { k: 'q', label: 'Of these, later through a queue', min: 0, max: 7, v: 0 }],
    tips: [{ t: 'Six services in a row, each at 99.9 percent.', set: { n: 6, a: '99.9', q: 0 }, play: true }, { t: 'Four of the six get their part later.', set: { n: 6, a: '99.9', q: 4 }, play: true }, { t: 'One program.', set: { n: 1, a: '99.9', q: 0 }, play: true }],
    frames(p) {
      const q = Math.min(p.q, p.n - 1), a = +p.a / 100, fr = []; let v = 1; const P = x => SDZ.r(x * 100, 3), M = x => Math.round((1 - x) * 43200), names = ['orders', 'customers', 'stock', 'prices', 'coupons', 'points', 'mail', 'reports'];
      for (let i = 0; i < p.n; i++) { const later = i >= p.n - q; const b = v; if (!later) v *= a; fr.push({ k: i, n: p.n, q, names, pc: P(v), min: M(v), say: later ? `The service ${names[i]} reads a message later. If it is ill now, the customer does not notice.` : `The request needs an answer from ${names[i]}.${i ? ' Both this one and all before it must work.' : ''}`, calc: later ? `${P(b)} stays` : i ? `${P(b)} × ${SDZ.r(a, 4)} = ${P(v)}` : `${P(v)} percent` }); }
      fr.push({ ...last(fr), k: 99, say: `Seen by the customer, the shop works ${P(v)} percent of the time.`, calc: `${M(v)} min in 30 days` });
      return fr;
    },
    paint(z, f) {
      const w = 644 / Math.min(4, f.n), H = 58;
      for (let i = 0; i < f.n; i++) { const x = 8 + (i % 4) * w, y = 34 + (i / 4 | 0) * 84, l = i >= f.n - f.q; cell(z, x, y, w - 26, H, f.names[i], i <= f.k ? (l ? 'purple' : 'accent') : '', { on: i === f.k, dash: l ? [5, 4] : undefined, s: 13 }); if (i % 4 < 3 && i < f.n - 1) MLZ.D.arrow(z.g, x + w - 24, y + H / 2, x + w - 3, y + H / 2, z.col.ink2, 2); if (l) t(z, 'later', x + (w - 26) / 2, y + H + 9, { a: 'center', s: 10.5, c: 'purple', b: true }); }
      t(z, `works ${f.pc} percent of the time`, 330, 224, { a: 'center', s: 15, b: true }); t(z, `${f.min} minutes of failure in 30 days`, 330, 254, { a: 'center', s: 13, c: f.min > 100 ? 'red' : 'ink' });
    }
  });

  CW.trace('sdsvfig', {
    title: 'The fig and the old tree',
    sub: 'An old program serves four kinds of pages. A door in front of it sends each kind to the old or to the new program. Choose whether the new one is compared with the old one before it takes over.',
    ask: 'The old bridge must be replaced, and ten thousand cars use it every day. How do you do it?',
    rule: 'ONE PIECE AT A TIME, AND ALWAYS A WAY BACK',
    take: f => { const l = last(f); return l.hurt ? `${l.hurt} customers saw wrong prices, and one line in the door brought them back to the old program. A big switch would have hit everyone.` : 'The error was found by comparing, before any customer saw it. The old program is gone, and there was never a big day.'; },
    W: 660, H: 330,
    params: [{ k: 'sh', label: 'Compare in the shadow first', type: 'check', v: true }],
    tips: [{ t: 'Compare first, then move.', set: { sh: true }, play: true }, { t: 'Move without comparing. A tenth goes first.', set: { sh: false }, play: true }],
    frames(p) {
      const R = ['search', 'prices', 'basket', 'account'], s = { search: 0, prices: 0, basket: 0, account: 0 }, sd = {}, fr = []; let hurt = 0;
      const add = (say, calc, now) => fr.push({ R, s: { ...s }, sd: { ...sd }, now, hurt, say, calc });
      add('A door now stands in front of the old program. It still sends everything there, so nothing has changed for anybody.', 'new: 0 of 4', '');
      R.forEach((r, i) => {
        const bug = r === 'prices';
        if (p.sh) { sd[r] = 1; add(`The new ${r} gets copies of real requests. Its answers are compared and thrown away.`, bug ? '3 of 1,000 differ ✗' : '0 of 1,000 differ ✓', r); if (bug) add('Three answers differ. The new program had forgotten the discount for students, which was written nowhere. It is repaired.', 'repair, then 0 differ', r); delete sd[r]; }
        s[r] = 10; if (bug && !p.sh) { hurt = 100; add('A tenth of the customers gets the new prices. A hundred of them are wrong, and the phone rings.', '100 wrong ✗', r); s[r] = 0; add('One line in the door is changed. Everybody has the old prices again within a minute.', 'back to 0 percent', r); add('The forgotten discount for students is added to the new program.', 'repair', r); s[r] = 10; }
        add(`A tenth of the real customers gets the new ${r}. The errors and times are watched.`, '10 percent', r); s[r] = 100; add(`Everybody gets the new ${r}. The old code for it is deleted.`, `new: ${i + 1} of 4`, r);
      });
      add('Nothing is left in the old program. It is switched off, and the door may go as well.', 'done ✓', ''); return fr;
    },
    paint(z, f) {
      const done = f.R.every(r => f.s[r] === 100) && f.now === '';
      cell(z, 10, 110, 100, 70, 'customers', 'accent', { s: 13 }); cell(z, 160, 20, 170, 250, '', 'orange'); t(z, 'the door', 245, 36, { a: 'center', s: 13, b: true }); MLZ.D.arrow(z.g, 112, 145, 156, 145, z.col.ink2, 2.4);
      MLZ.rr(z.g, 420, 20, 110, 250, 10, { fill: FDZ.tint(z, 'purple', 0.1), stroke: FDZ.col(z, 'purple'), w: 1.4, dash: done ? [6, 5] : undefined }); t(z, done ? 'old: off' : 'old program', 475, 36, { a: 'center', s: 12.5, b: true });
      MLZ.rr(z.g, 540, 20, 110, 250, 10, { fill: FDZ.tint(z, 'green', 0.1), stroke: FDZ.col(z, 'green'), w: 1.4 }); t(z, 'new program', 595, 36, { a: 'center', s: 12.5, b: true });
      f.R.forEach((r, i) => { const y = 54 + i * 52, on = f.now === r, v = f.s[r]; cell(z, 168, y, 154, 42, `${r}: ${f.sd[r] ? 'shadow' : v + ' % new'}`, on ? 'orange' : '', { on, s: 12 }); if (v < 100) cell(z, 428, y, 94, 42, r, 'purple', { on }); if (v || f.sd[r]) cell(z, 548, y, 94, 42, f.sd[r] ? 'compare' : r, 'green', { on, dash: f.sd[r] ? [4, 4] : undefined }); if (on) MLZ.D.arrow(z.g, 326, y + 21, 414, y + 21, FDZ.col(z, v || f.sd[r] ? 'green' : 'purple'), 2.4); });
      t(z, f.hurt ? `customers with a wrong price: ${f.hurt}` : 'customers with a wrong price: 0', 330, 302, { a: 'center', s: 13, b: true, c: f.hurt ? 'red' : 'green' });
    }
  });

  CW.trace('sdsvprime', {
    title: 'The parcel that never needed to travel',
    sub: 'A tool looks at every second of a video stream with several detectors. Our numbers: 4 steps of the conductor for each second, one save of the pictures, and one load for each detector. In one process nothing of this is needed.',
    ask: 'Two colleagues sit at the same table. Should they send each other letters?',
    rule: 'WORK THAT BELONGS TOGETHER SHOULD NOT TRAVEL',
    take: f => { const l = last(f); return l.one ? `The same work, and not a single paid transfer. The limit is now the size of one machine.` : `${SDZ.num(l.st + l.io)} paid actions for ${l.sec} seconds of ${pl(l.str, 'stream')}, and none of them looks at a picture.`; },
    W: 660, H: 310,
    params: [{ k: 'one', label: 'Everything in one process', type: 'check', v: false }, { k: 'str', label: 'Streams', min: 1, max: 1000, step: 1, v: 100 }, { k: 'd', label: 'Detectors', min: 1, max: 6, v: 3 }],
    tips: [{ t: 'Spread over many small functions.', set: { one: false, str: 100, d: 3 }, play: true }, { t: 'The same parts in one process.', set: { one: true, str: 100, d: 3 }, play: true }],
    frames(p) {
      const fr = []; let st = 0, io = 0; const b = { one: p.one, str: p.str, d: p.d }, add = (at, sec, say, calc) => fr.push({ ...b, at, sec, st, io, say, calc });
      for (let s = 1; s <= 3; s++) {
        if (p.one) { add(0, s, `Second ${s}. The converter makes pictures and leaves them in memory.`, 'transfers: 0'); add(2, s, `Second ${s}. The ${pl(p.d, 'detector')} read the same memory.`, 'transfers: 0'); }
        else { st += 4 * p.str; add(3, s, `Second ${s}. The conductor starts each part of the work, 4 steps for every stream.`, `4 × ${p.str} = ${4 * p.str} steps`); io += p.str; add(1, s, `Second ${s}. The converter saves its pictures in the store.`, `${p.str} saves`); io += p.d * p.str; add(2, s, `Second ${s}. Each detector loads the same pictures from there.`, `${p.d} × ${p.str} = ${p.d * p.str} loads`); }
      }
      return fr;
    },
    paint(z, f) {
      const o = f.one; if (o) { MLZ.rr(z.g, 40, 56, 580, 150, 14, { fill: FDZ.tint(z, 'green', 0.08), stroke: FDZ.col(z, 'green'), w: 2 }); t(z, 'one process, one memory', 330, 192, { a: 'center', s: 12, b: true, c: 'green' }); }
      else cell(z, 210, 10, 240, 36, 'conductor: starts every step', 'orange', { on: f.at === 3, s: 12.5 });
      const a = FDZ.node(z, 60, 86, 140, 70, 'Converter', 'video to pictures', { on: f.at === 0 || f.at === 1, col: 'accent' }), m = FDZ.node(z, 262, 86, 136, 70, o ? 'Memory' : 'Store', o ? 'costs nothing' : 'paid per save and load', { on: f.at > 0 && f.at < 3, col: o ? 'green' : 'red' }), c = FDZ.node(z, 460, 86, 140, 70, pl(f.d, 'detector'), 'look for defects', { on: f.at === 2, col: 'accent' });
      FDZ.link(z, a, m, '', { col: f.at < 2 ? 'accent' : 'ink2' }); FDZ.link(z, m, c, '', { col: f.at === 2 ? 'accent' : 'ink2' });
      t(z, `second ${f.sec}, ${pl(f.str, 'stream')}`, 330, o ? 30 : 176, { a: 'center', s: 12, c: 'ink2' });
      FDZ.meter(z, 40, 222, 580, 'steps', f.st, 12 * f.str, { col: 'orange', fmt: SDZ.num }); FDZ.meter(z, 40, 248, 580, 'saves and loads', f.io, 12 * f.str, { col: 'red', fmt: SDZ.num });
    }
  });
})();

/* ================================================================ 6.9 testing */
(() => {
  const { t, cell, nums, pl } = SVZ;
  const last = f => f[f.length - 1];

  CW.trace('sdsvlevels', {
    title: 'Which net catches this fish',
    sub: 'An error falls through four nets, from the finest to the coarsest. Choose the error.',
    ask: 'You can test a car screw by screw, or by driving it. Which one finds the fault?',
    rule: 'CATCH IT WITH THE SMALLEST TEST THAT CAN SEE IT',
    take: f => last(f).hit < 4 ? `The ${last(f).nm} caught it. A smaller test could not see it, and a larger one would have found it later and explained it worse.` : 'No test caught it before the release. Some errors need real traffic, so watch the release and be ready to go back.',
    W: 660, H: 320,
    params: [{ k: 'b', label: 'The error', type: 'select', v: 'field', opts: [['calc', 'A discount is calculated wrongly'], ['sql', 'A query names a column that does not exist'], ['field', 'The other team renamed a field'], ['route', 'The gateway sends the order page to the wrong service'], ['load', 'It becomes slow with a million real customers']] }],
    tips: [{ t: 'A field was renamed by the other team.', set: { b: 'field' }, play: true }, { t: 'A wrong calculation.', set: { b: 'calc' }, play: true }, { t: 'Slow only with real traffic.', set: { b: 'load' }, play: true }],
    frames(p) {
      const N = ['unit test', 'test with a real database', 'contract test', 'end to end test'], T = ['milliseconds', 'about a second', 'seconds', 'minutes'], S = ['one function', 'one service and its database', 'what two services promised', 'everything together'], hit = { calc: 0, sql: 1, field: 2, route: 3, load: 4 }[p.b];
      const why = { sql: ['The function was given a false database, and that one accepts everything.'], field: ['Our calculation is right.', 'Our database is right as well. The other service was replaced by a copy that we wrote ourselves.'], route: ['The function is right.', 'The service is right.', 'The promise between the two is kept.'], load: ['The function is right.', 'With ten rows every query is fast.', 'The answer has the right form.', 'With one visitor everything is quick.'], calc: [] }[p.b], fr = [{ N, T, S, k: -1, hit, say: 'The error is in the code and nobody knows it.', calc: 'where is it?' }];
      for (let i = 0; i < 4; i++) { if (i === hit) { fr.push({ N, T, S, k: i, hit, nm: N[i], ok: true, say: `The ${N[i]} turns red. It says exactly where to look.`, calc: `${N[i]} ✓` }); return fr; } fr.push({ N, T, S, k: i, hit, say: `The ${N[i]} stays green. ${why[i]}`, calc: `${N[i]} ✗` }); }
      fr.push({ N, T, S, k: 4, hit, say: 'The error reaches the customers. Only the graphs of the real system show it.', calc: 'found in production' }); return fr;
    },
    paint(z, f) {
      f.N.forEach((n, i) => { const y = 14 + i * 62, on = f.k === i, pass = f.k > i, w = 300 + i * 40; cell(z, 330 - w / 2 - 60, y, w, 46, '', on && f.ok ? 'green' : on ? 'orange' : pass ? 'orange' : '', { on }); t(z, n, 270, y + 16, { a: 'center', s: 13, b: true }); t(z, f.S[i], 270, y + 34, { a: 'center', s: 11, c: 'ink2' }); t(z, f.T[i], 648, y + 23, { a: 'right', s: 11.5, b: true }); if (on || pass) t(z, on && f.ok ? 'caught' : 'passed', 500, y + 23, { a: 'center', s: 11.5, b: true, c: on && f.ok ? 'green' : 'red' }); });
      if (f.ok || f.k === 4) FDZ.banner(z, f.ok ? 'Caught before the release' : 'Found by the customers', f.ok);
    }
  });

  CW.trace('sdsvcontract', {
    title: 'What did we really promise',
    sub: 'The shop reads two fields from the answer of the price service, id and price. This is written down as a contract. Now the price service is changed.',
    ask: 'May I change my own program without asking anybody?',
    rule: 'KEEP WHAT SOMEBODY READS.  THE REST IS FREE',
    take: f => last(f).bad ? 'The test turned red on the side that made the change, before the release. Nobody had to start both services together.' : 'The change is safe, because nobody relies on it. Without a contract you would not know this, and you would be afraid.',
    W: 660, H: 310,
    params: [{ k: 'c', label: 'The change', type: 'select', v: 'rename', opts: [['rename', 'price is renamed to amount'], ['add', 'A new field colour is added'], ['drop', 'The field weight is removed'], ['type', 'price becomes a text']] }],
    tips: [{ t: 'A field that the shop reads is renamed.', set: { c: 'rename' }, play: true }, { t: 'A field is added.', set: { c: 'add' }, play: true }, { t: 'A field is removed that nobody reads.', set: { c: 'drop' }, play: true }],
    frames(p) {
      const A = { rename: [['id', '7'], ['amount', '450'], ['weight', '300']], add: [['id', '7'], ['price', '450'], ['weight', '300'], ['colour', '"red"']], drop: [['id', '7'], ['price', '450']], type: [['id', '7'], ['price', '"450"'], ['weight', '300']] }[p.c], want = [['id', 'a number'], ['price', 'a number']], r = [], fr = [];
      const add = (say, calc, o = {}) => fr.push({ A, want, r: r.slice(), say, calc, ...o });
      add('The shop has written down what it reads. The names and the kinds count, and the values are only examples.', 'contract: 2 fields', { st: 0 });
      add('The price service has been changed. Its own test sends the request from the contract to the new version.', 'GET /price/7', { st: 1 });
      let bad = false;
      want.forEach(([n, k]) => { const f = A.find(x => x[0] === n), ok = f && !f[1].startsWith('"'); r.push(ok); if (!ok) bad = true; add(ok ? `The field ${n} is there and is ${k}.` : f ? `The field ${n} is there, but it is a text now.` : `The field ${n} is missing.`, `${n} ${ok ? '✓' : '✗'}`, { st: 2, now: n, bad }); });
      const ex = A.filter(x => !want.some(w => w[0] === x[0])).map(x => x[0]); if (ex.length) add(`The answer also has ${ex.join(' and ')}. The contract does not mention it, so it does not matter.`, 'extra fields: ignored', { st: 2, bad });
      add(bad ? 'The test is red, so this version cannot be released. The team learns it in its own build.' : 'The test is green. The new version may go out without a meeting.', bad ? 'release ✗' : 'release ✓', { st: 3, bad }); return fr;
    },
    paint(z, f) {
      MLZ.rr(z.g, 14, 20, 270, 210, 12, { fill: FDZ.tint(z, 'accent', 0.08), stroke: FDZ.col(z, 'accent'), w: 1.4 }); t(z, 'contract, written by the shop', 149, 40, { a: 'center', s: 13, b: true, w: 250 });
      f.want.forEach(([n, k], i) => cell(z, 34, 62 + i * 50, 230, 40, `${n}: ${k}`, f.r.length > i ? (f.r[i] ? 'green' : 'red') : 'accent', { on: f.now === n, s: 13 }));
      MLZ.rr(z.g, 376, 20, 270, 210, 12, { fill: FDZ.tint(z, 'purple', 0.08), stroke: FDZ.col(z, 'purple'), w: 1.4 }); t(z, 'answer of the new version', 511, 40, { a: 'center', s: 13, b: true, w: 250 });
      if (f.st > 0) f.A.forEach(([n, v], i) => cell(z, 396, 58 + i * 42, 230, 34, `${n}: ${v}`, f.want.some(w => w[0] === n) ? 'purple' : '', { on: f.now === n, s: 13 }));
      MLZ.D.arrow(z.g, 290, 125, 370, 125, z.col.ink2, 2.4); if (f.st === 3) FDZ.banner(z, f.bad ? 'Red: do not release' : 'Green: release when you like', !f.bad);
    }
  });

  CW.trace('sdsvshrink', {
    title: 'From a big mess to a small example',
    sub: 'A random test has found a list for which the program is wrong. Now it tries to throw numbers away and to make them smaller, as long as the program stays wrong.',
    ask: 'The machine breaks with these eight parts inside. Which of them is to blame?',
    rule: 'STILL WRONG? KEEP THE SMALLER ONE.  RIGHT? PUT IT BACK',
    take: f => `The smallest list that still fails is [${last(f).v.join(', ')}]. It tells you the error almost in words.`,
    W: 660, H: 300,
    params: [{ k: 'v', label: 'The list that was found', type: 'text', v: '17 4 23 9 4 12' }, { k: 'b', label: 'The hidden error', type: 'select', v: 'twice', opts: [['twice', 'Wrong when a number appears twice'], ['big', 'Wrong when a number is above 20'], ['three', 'Wrong with three numbers or more']] }],
    tips: [{ t: 'Something is wrong with equal numbers.', set: { v: '17 4 23 9 4 12', b: 'twice' }, play: true }, { t: 'Something is wrong with large numbers.', set: { v: '17 4 23 9 4 12', b: 'big' }, play: true }],
    code: { python: `for smaller in simpler_versions(example):
@try     if fails(smaller):
@keep         example = smaller      # simpler, still wrong
@back     # else: the program was right, keep the old one` },
    frames(p) {
      let v = nums(p.v, 0, 60, 'The list', 8); const bad = { twice: a => new Set(a).size < a.length, big: a => a.some(x => x > 20), three: a => a.length >= 3 }[p.b];
      if (!bad(v)) throw new Error('This list does not trigger the error. Choose another list or another error.');
      const fr = [{ v: v.slice(), c: null, n: 0, say: 'The random test has found this list. The program gives a wrong result for it, and nobody can see why.', calc: `[${v}] ✗`, line: '' }]; let n = 0;
      const go = (c, w) => { n++; const f = bad(c); fr.push({ v: f ? c.slice() : v.slice(), c, was: v.slice(), f, n, say: f ? `${w} The program is still wrong, so the simpler list is kept.` : `${w} Now the program is right, so this was needed.`, calc: `[${c}] ${f ? '✗ keep' : '✓ back'}`, line: ['try', f ? 'keep' : 'back'] }); if (f) v = c.slice(); return f; };
      let i = 0; while (i < v.length && fr.length < 40) { const c = v.slice(); const [q] = c.splice(i, 1); if (!c.length) break; if (!go(c, `Try it without ${q}.`)) i++; }
      const vals = [...new Set(v)]; for (const x of vals) { let lo = 0; while (lo < x && fr.length < 48) { const m = p.b === 'big' && lo === 0 ? Math.max(0, x >> 1) : lo; const c = v.map(y => y === x ? m : y); if (p.b === 'three' && v.every(y => y === 0)) break; if (go(c, `Try ${m} in place of ${x}.`)) break; lo = p.b === 'big' ? (m < 20 ? 21 : m + 1) : m + 1; if (lo >= x) break; } }
      fr.push({ v: v.slice(), c: null, n, say: `Nothing can be made simpler any more. ${n} tries were needed, and a computer does them in a moment.`, calc: `smallest: [${v}]`, line: '' }); return fr;
    },
    paint(z, f) {
      const row = (a, y, col, on) => { const w = Math.min(72, 600 / Math.max(1, a.length)); a.forEach((x, i) => cell(z, 330 - a.length * w / 2 + i * w, y, w - 6, 48, x, col, { on, s: 17 })); };
      t(z, f.c ? 'tried now' : 'the example', 330, 24, { a: 'center', s: 12.5, b: true, c: 'ink2' }); row(f.c || f.v, 40, f.c ? (f.f ? 'red' : 'green') : 'red', true);
      if (f.c) { t(z, f.f ? 'still wrong' : 'right', 330, 104, { a: 'center', s: 13, b: true, c: f.f ? 'red' : 'green' }); t(z, 'kept', 330, 144, { a: 'center', s: 12.5, b: true, c: 'ink2' }); row(f.v, 160, 'purple', false); }
      t(z, `tries: ${f.n}`, 330, 262, { a: 'center', s: 14, b: true });
    }
  });

  CW.trace('sdsvsim', {
    title: 'The same accident again, on demand',
    sub: 'Two machines each take 60 from an account with 100. Each reads the balance, checks it, and writes the new one. The seed alone decides who goes when. Try several seeds, and then the same one twice.',
    ask: 'The error happens once in a thousand nights. How do you make it happen now?',
    rule: 'SAME SEED, SAME ORDER, SAME RESULT',
    take: f => { const l = last(f); return l.bad ? `Seed ${l.seed} makes the error happen, today and tomorrow and on every computer. Now it can be repaired.` : `With seed ${l.seed} all went well. That proves little, so try the next seed. A computer tries thousands.`; },
    W: 660, H: 320,
    params: [{ k: 'seed', label: 'Seed', min: 1, max: 30, v: 3 }, { k: 'fix', label: 'Repaired: check again while writing', type: 'check', v: false }],
    tips: [{ t: 'Seed 3.', set: { seed: 3, fix: false }, play: true }, { t: 'Seed 1.', set: { seed: 1, fix: false }, play: true }, { t: 'Seed 1 with the repaired program.', set: { seed: 1, fix: true }, play: true }],
    code: { python: `rng = Random(seed)
while events:
@pick     event = rng.choice(ready_events)
@run     event.run()
@check assert paid_out <= 100` },
    frames(p) {
      let x = (p.seed * 2654435761) >>> 0; const rnd = n => { x ^= x << 13; x >>>= 0; x ^= x >>> 17; x ^= x << 5; x >>>= 0; return x % n; };
      for (let i = 0; i < 4; i++) rnd(2);
      const pc = [0, 0], seen = [0, 0], fr = [], h = []; let bal = 100, paid = 0; const N = ['A', 'B'];
      const add = (say, calc, line, m) => fr.push({ h: h.slice(), bal, paid, m, seed: p.seed, bad: paid > 100, seen: seen.slice(), say, calc, line });
      add(`The random numbers begin at seed ${p.seed}. The account holds 100.`, `seed = ${p.seed}`, '');
      while (pc[0] < 3 || pc[1] < 3) {
        const c = [0, 1].filter(i => pc[i] < 3), i = c[rnd(c.length)], n = N[i];
        if (pc[i] === 0) { seen[i] = bal; h.push([i, 'reads ' + bal]); add(`The seed chooses ${n}. It reads the balance, ${bal}.`, `${n}: read ${bal}`, ['pick', 'run'], i); pc[i] = 1; }
        else if (pc[i] === 1) { if (seen[i] < 60) { h.push([i, 'refuses']); pc[i] = 3; add(`The seed chooses ${n}. It has seen ${seen[i]}, which is not enough, and refuses.`, `${seen[i]} < 60, no`, ['pick', 'run'], i); } else { h.push([i, 'says yes']); pc[i] = 2; add(`The seed chooses ${n}. It has seen ${seen[i]}, which is enough, and decides to pay.`, `${seen[i]} ≥ 60, yes`, ['pick', 'run'], i); } }
        else if (p.fix && bal !== seen[i]) { h.push([i, 'reads again']); pc[i] = 0; add(`The seed chooses ${n}. The balance has changed since it looked, so it begins again.`, `${bal} ≠ ${seen[i]}, again`, ['pick', 'run'], i); }
        else { bal = seen[i] - 60; paid += 60; h.push([i, 'pays, ' + bal]); pc[i] = 3; add(`The seed chooses ${n}. It pays 60 and writes ${bal}.`, `paid out: ${paid}`, ['pick', 'run'], i); }
      }
      add(paid > 100 ? `120 were paid from an account with 100. The rule is broken.` : `${paid} were paid out. The rule holds.`, paid > 100 ? '120 > 100 ✗' : `${paid} ≤ 100 ✓`, 'check'); return fr;
    },
    paint(z, f) {
      t(z, `seed ${f.seed}`, 20, 26, { s: 15, b: true, c: 'purple' }); t(z, `balance ${f.bal}`, 330, 26, { a: 'center', s: 15, b: true }); t(z, `paid out ${f.paid}`, 640, 26, { a: 'right', s: 15, b: true, c: f.bad ? 'red' : 'ink' });
      ['Machine A', 'Machine B'].forEach((n, i) => { t(z, n, 10, 92 + i * 88, { s: 12.5, b: true }); MLZ.D.line(z.g, 90, 92 + i * 88, 650, 92 + i * 88, z.col.line, 2); });
      const w = Math.min(92, 560 / Math.max(6, f.h.length)); f.h.forEach(([i, s], k) => cell(z, 92 + k * w, 72 + i * 88, w - 5, 40, s, i ? 'purple' : 'accent', { on: k === f.h.length - 1, s: 11.5 }));
      t(z, 'the order in which the seed lets them go', 330, 236, { a: 'center', s: 11.5, c: 'ink2' }); if (f.line === 'check') FDZ.banner(z, f.bad ? 'Rule broken: 120 paid from 100' : 'Rule kept with this seed', !f.bad);
    }
  });

  CW.trace('sdsvjepsen', {
    title: 'The examiner, the saboteur and the diary',
    sub: 'Clients add numbers to a store. In the middle, the store is killed. Afterwards everything is read once, and the diary is compared with the result.',
    ask: 'The shop says that nothing is ever lost. How do you check that without looking inside?',
    rule: 'WHAT WAS CONFIRMED MUST BE THERE.  WHAT WAS NOT MAY BE',
    take: f => last(f).lost.length ? `${last(f).lost.join(' and ')} was confirmed and is gone. The store said saved before it had saved.`.replace(/ and (\d+) was/, ' and $1 were').replace(' is gone', last(f).lost.length > 1 ? ' are gone' : ' is gone') : 'Everything that was confirmed is there. The one without an answer may be there or not, and both are honest.',
    W: 660, H: 330,
    params: [{ k: 'm', label: 'The store confirms', type: 'select', v: 'early', opts: [['early', 'before the number is on the disk'], ['late', 'after the number is on the disk']] }, { k: 'k', label: 'Killed after number', min: 2, max: 6, v: 4 }],
    tips: [{ t: 'The store confirms too early.', set: { m: 'early', k: 4 }, play: true }, { t: 'It confirms only after saving.', set: { m: 'late', k: 4 }, play: true }],
    frames(p) {
      const h = [], fr = []; let mem = [], disk = []; const e = p.m === 'early', lost0 = [];
      const add = (say, calc, o = {}) => fr.push({ h: h.map(x => x.slice()), mem: mem.slice(), disk: disk.slice(), lost: lost0, say, calc, ...o });
      add('The diary is empty. It will note each wish and each answer, and nothing else.', 'diary: empty');
      for (let n = 1; n <= 7; n++) {
        if (n === p.k + 1) { h.push([n, 'no answer']); const g = mem.slice(); mem = []; add(`The saboteur kills the store while ${n} is on its way. ${g.length ? `${g.join(' and ')} was only in memory.`.replace(/ and (\d+) was/, ' and $1 were') : 'Nothing was waiting in memory.'}`, `add ${n}: unknown`, { kill: true }); add('The store starts again and reads what is on its disk.', `disk: ${disk.join(' ') || 'nothing'}`); continue; }
        if (e) { mem.push(n); h.push([n, 'ok']); add(`Client: add ${n}. The store keeps it in memory and says ok.`, `add ${n}: ok`); if (mem.length === 3) { disk.push(...mem); mem = []; add('The store writes its memory to the disk, three numbers at once.', `disk: ${disk.join(' ')}`); } }
        else { disk.push(n); h.push([n, 'ok']); add(`Client: add ${n}. The store writes it to the disk and then says ok.`, `add ${n}: ok`); }
      }
      const all = disk.concat(mem), lost = h.filter(x => x[1] === 'ok' && !all.includes(x[0])).map(x => x[0]);
      add('At the end, all numbers are read once.', `read: ${all.join(' ')}`, { all }); fr.push({ ...last(fr), lost, fin: true, say: lost.length ? 'The examiner compares. A number was confirmed and is not there.' : 'The examiner compares. Every confirmed number is there.', calc: lost.length ? `lost: ${lost.join(' ')} ✗` : 'lost: none ✓' }); return fr;
    },
    paint(z, f) {
      t(z, 'diary', 10, 30, { s: 13, b: true }); f.h.forEach(([n, a], i) => cell(z, 80 + i * 81, 14, 76, 48, `${n}: ${a}`, f.fin && f.lost.includes(n) ? 'red' : a === 'ok' ? 'green' : 'orange', { on: i === f.h.length - 1 || f.lost.includes(n), s: 11.5 }));
      [['memory', f.mem, 'purple', 92], ['disk', f.disk, 'accent', 150]].forEach(([n, a, c, y]) => { t(z, n, 10, y + 20, { s: 13, b: true }); MLZ.rr(z.g, 80, y, 566, 42, 8, { stroke: f.kill ? z.col.red : z.col.line, w: f.kill ? 2.4 : 1, dash: f.kill ? [6, 4] : undefined }); a.forEach((v, i) => cell(z, 88 + i * 62, y + 6, 54, 30, v, c, { s: 14 })); });
      t(z, 'read', 10, 232, { s: 13, b: true }); if (f.all) f.all.forEach((v, i) => cell(z, 88 + i * 62, 216, 54, 32, v, 'green', { s: 14 }));
      if (f.kill) t(z, 'killed', 640, 82, { a: 'right', s: 13, b: true, c: 'red' }); if (f.fin) FDZ.banner(z, f.lost.length ? `Confirmed and lost: ${f.lost.join(', ')}` : 'Nothing confirmed was lost', !f.lost.length);
    }
  });
})();
