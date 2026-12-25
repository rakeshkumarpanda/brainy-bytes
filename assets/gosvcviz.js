/* ===== Go services animations (tools/go-build/svc-topics/), on the shared frame CW.trace (assets/clearwhy.js).
   Every widget carries its own question (ask), rule, takeaway (take), notepad lines (calc) and Go code, so
   assets/why/golang.js needs no entry for them. All names start with gsv.
     GSV.t(z, text, x, y, o)               one line of text, middle aligned on y. o.a align, o.s size, o.b bold, o.c colour, o.w fits into w
     GSV.cell(z, x, y, w, h, text, col, o) a coloured box with a centred label. col is a key of z.col (red, green, cv, orange) or ''.
                                           o.on strong border, o.dash, o.mono, o.s, o.sub second line
     GSV.pl(n, word)                       '1 query', '3 queries' (give the plural as third argument when it is not +s)
   Keep W at 400 (assets/golang.css lets these canvases shrink): then the whole picture fits a phone of 390 px without scrolling. Text of 13 stays readable.
   The other animations of this part (gintree, ginbind, ginonion, ginbucket, pgxtx, goosemig, gosvctable, gofake) are in
   assets/gowidgets.js. ===== */
const GSV = (() => {
  const { D } = MLZ, tint = GOZ.tint;
  const t = (z, s, x, y, o = {}) => D.text(z.g, String(s), x, y, { a: o.a, bl: 'middle', s: o.w ? MLZ.fit(z.g, String(s), o.w, o.s || 13, { b: o.b, mono: o.mono }) : (o.s || 13), b: o.b, mono: o.mono, c: o.c ? z.col[o.c] || o.c : z.col.ink });
  function cell(z, x, y, w, h, s, col, o = {}) {
    const c = z.col, k = col ? c[col] : null;
    MLZ.rr(z.g, x, y, w, h, 8, { fill: k ? tint(z, k, o.on ? 0.34 : 0.18) : c.surf, stroke: k ? k : c.line, w: o.on ? 2.6 : 1.2, dash: o.dash });
    if (o.sub) { t(z, s, x + w / 2, y + h / 2 - 8, { a: 'center', b: true, w: w - 8, mono: o.mono, s: o.s }); t(z, o.sub, x + w / 2, y + h / 2 + 10, { a: 'center', w: w - 8, s: 11.5, c: 'ink2' }); }
    else if (s !== '' && s !== undefined) t(z, s, x + w / 2, y + h / 2 + 1, { a: 'center', b: true, w: w - 8, mono: o.mono, s: o.s });
  }
  const pl = (n, w, m) => `${n} ${n === 1 ? w : m || w + 's'}`;
  const last = f => f[f.length - 1];
  const esc = CVZ.esc;
  return { t, cell, pl, last, esc, D };
})();

/* ================================================================ 1.1 Gin */
(() => {
  const { t, cell, last, esc, D } = GSV;

  /* one Context from the pool, used by two requests, while a goroutine still holds it */
  CW.trace('gsvctx', {
    title: 'One Context, borrowed again and again',
    sub: 'Request 1 starts a goroutine that reads the order number later. Request 2 arrives in between. Choose the two orders and what the goroutine keeps.',
    ask: 'You borrow a tray in a canteen and give it back. Whose food is on it when you look again ten minutes later?',
    rule: 'THE CONTEXT GOES BACK TO THE POOL WHEN THE HANDLER RETURNS',
    take: f => last(f).bad ? 'A goroutine that keeps c reads the data of a stranger. Take the values you need, or c.Copy(), before the handler returns.' : 'A copy or a plain value belongs to you, so later requests cannot change it.',
    W: 400, H: 290,
    params: [
      { k: 'a', label: 'Order in request 1', type: 'range', v: 1, min: 1, max: 99 },
      { k: 'b', label: 'Order in request 2', type: 'range', v: 2, min: 1, max: 99 },
      { k: 'keep', label: 'The goroutine keeps', type: 'select', v: 'c', opts: [['c', 'c itself'], ['copy', 'c.Copy()'], ['val', 'id := c.Param("id")']] }
    ],
    tips: [{ t: 'Keep c: the goroutine reads the order of the other customer.', set: { keep: 'c' }, play: true }, { t: 'Keep c.Copy(): the answer stays right.', set: { keep: 'copy' }, play: true }, { t: 'Keep only the value: right as well, and cheaper.', set: { keep: 'val' }, play: true }],
    code: { go: '@get c := pool.Get()\n@reset c.reset()\n@run handler(c)\n@go   go func() { use(kept) }()\n@put pool.Put(c)' },
    frames(p) {
      const a = +p.a, b = +p.b, K = { c: 'c', copy: 'c.Copy()', val: 'id' }[p.keep], own = p.keep !== 'c';
      const fr = [], S = o => fr.push({ K, own, ctx: null, where: 'pool', gor: null, ...o });
      S({ say: 'One used Context waits in the pool. Gin keeps such objects, so that not every request needs new memory.', calc: 'pool: 1 context' });
      S({ ctx: a, where: 'r1', line: ['get', 'reset'], say: `Request 1 takes the Context. Gin wipes it and fills in order ${a}.`, calc: `request 1: c.Param("id") = ${a}` });
      S({ ctx: a, where: 'r1', gor: own ? a : 'c', line: ['run', 'go'], say: own ? `The handler starts a goroutine and gives it ${p.keep === 'copy' ? 'a copy of the Context' : 'the plain value'}. The goroutine now owns the number ${a}.` : 'The handler starts a goroutine that keeps c. It holds only a pointer to the shared Context, no data of its own.', calc: `goroutine keeps ${K}` });
      S({ ctx: a, where: 'pool', gor: own ? a : 'c', line: 'put', say: `The handler returns, and Gin puts the Context back. Nobody asks whether a goroutine still points to it.`, calc: 'request 1 answered' });
      S({ ctx: b, where: 'r2', gor: own ? a : 'c', line: ['get', 'reset', 'run'], say: `Request 2 takes the same Context. The old order ${a} is wiped and order ${b} is written in its place.`, calc: `request 2: c.Param("id") = ${b}` });
      const got = own ? a : b;
      S({ ctx: b, where: 'pool', gor: own ? a : 'c', got, bad: got !== a, line: 'go', say: got === a ? `The goroutine wakes up and reads ${got}. ${own ? 'Its own value did not change.' : 'Both orders have the same number here, so the mistake stays hidden.'}` : `The goroutine wakes up and reads c.Param("id"). It gets ${got}, the order of request 2, and there is no error.`, calc: `goroutine reads ${got}, wanted ${a} ${got === a ? '✓' : '✗'}` });
      return fr;
    },
    paint(z, f) {
      const X = { r1: 8, pool: 140, r2: 272 }, w = 120, x = X[f.where];
      [['r1', 'request 1'], ['pool', 'pool'], ['r2', 'request 2']].forEach(([k, n]) => cell(z, X[k], 12, w, 42, n, f.where === k ? 'cv' : '', { on: f.where === k }));
      D.line(z.g, x + w / 2, 54, x + w / 2, 80, z.col.cv, 2);
      cell(z, x, 80, w, 60, 'the Context', 'orange', { on: true, sub: f.ctx === null ? 'empty' : 'id = ' + f.ctx });
      if (f.gor !== null) {
        cell(z, 70, 206, 260, 66, f.own ? 'goroutine, with its own ' + f.gor : 'goroutine, with a pointer', f.bad ? 'red' : f.got !== undefined ? 'green' : 'cv', { on: f.got !== undefined, sub: f.got !== undefined ? 'reads ' + f.got : 'waiting' });
        if (!f.own) D.arrow(z.g, 200, 204, x + w / 2, 144, z.col[f.bad ? 'red' : 'ink2'], 2);
      }
    }
  });

  /* what a route remembers when it is registered */
  CW.trace('gsvgroup', {
    title: 'What a route copies when it is written down',
    sub: 'A group keeps a prefix and a list of handlers. Set the names, and choose in which order the lines stand.',
    ask: 'You hire a guard for a corridor after two doors are already finished. Which doors does he watch?',
    rule: 'A ROUTE COPIES THE LIST OF ITS GROUP AT THE MOMENT IT IS REGISTERED',
    take: f => last(f).open ? 'Use changes only what comes after it. A route above the Use line stays open, and nothing warns you.' : 'With Use before the first route, every door of the corridor has its guard.',
    W: 400, H: 290,
    params: [
      { k: 'pre', label: 'Group prefix', type: 'text', v: '/admin' },
      { k: 'ord', label: 'Order of the lines', type: 'select', v: 'mid', opts: [['mid', 'report, Use(auth), staff'], ['top', 'Use(auth), report, staff'], ['end', 'report, staff, Use(auth)']] }
    ],
    tips: [{ t: 'Use in the middle: one route is protected, one is not.', set: { ord: 'mid' }, play: true }, { t: 'Use first: both are protected.', set: { ord: 'top' }, play: true }, { t: 'Use last: the code looks careful and protects nothing.', set: { ord: 'end' }, play: true }],
    code: { go: '@group g := r.Group(prefix)\n@use g.Use(auth)\n@get g.GET(path, handler)\n@copy // copy(g.Handlers) + handler' },
    frames(p) {
      let pre = String(p.pre).trim();
      if (!/^\/[\w\/-]{0,18}$/.test(pre)) throw new Error('A prefix starts with a slash and has at most 19 letters, digits, dashes or slashes, for example /admin.');
      pre = pre.replace(/\/+$/, '');
      const L = { mid: ['report', 'use', 'staff'], top: ['use', 'report', 'staff'], end: ['report', 'staff', 'use'] }[p.ord];
      const g = ['Recovery'], rows = [], fr = [];
      const S = o => fr.push({ pre, g: g.slice(), rows: rows.map(r => ({ ...r })), ...o });
      S({ line: 'group', say: `The group starts with the prefix ${esc(pre) || '/'} and the handlers of the engine, here only Recovery.`, calc: 'group list = [Recovery]' });
      L.forEach(x => {
        if (x === 'use') { g.push('auth'); S({ use: true, line: 'use', say: `Use adds auth to the list of the group. ${rows.length ? 'The routes written above keep their old copy.' : 'No route exists yet, so none can miss it.'}`, calc: 'group list = [Recovery, auth]' }); }
        else { rows.push({ p: pre + '/' + x, ch: g.concat(x) }); S({ line: ['get', 'copy'], say: `The route ${esc(pre + '/' + x)} is registered. It copies the list as it is now and puts its own handler at the end.`, calc: `/${x}: ${g.length + 1} handlers` }); }
      });
      const open = rows.filter(r => !r.ch.includes('auth')).map(r => r.p);
      S({ done: true, open: open.length, say: open.length ? `Requests without a key arrive. ${open.map(esc).join(' and ')} answer${open.length > 1 ? '' : 's'} with 200, because auth is not in the copy.` : 'Requests without a key arrive. Both routes answer 401, because auth stands in both copies.', calc: open.length ? `open to all: ${open.length} of 2` : 'open to all: 0 of 2' });
      return fr;
    },
    paint(z, f) {
      t(z, 'the group ' + (f.pre || '/'), 8, 16, { b: true, c: 'ink2', w: 380 });
      f.g.forEach((h, i) => cell(z, 8 + i * 96, 28, 90, 36, h, h === 'auth' ? 'green' : 'cv', { on: f.use && h === 'auth' }));
      t(z, 'the routes and their own copies', 8, 96, { b: true, c: 'ink2' });
      f.rows.forEach((r, i) => {
        const y = 112 + i * 86, ok = r.ch.includes('auth');
        t(z, 'GET ' + r.p, 8, y + 10, { b: true, mono: true, w: 380 });
        r.ch.forEach((h, k) => cell(z, 8 + k * 96, y + 24, 90, 38, h, h === 'auth' ? 'green' : k === r.ch.length - 1 ? 'orange' : 'cv'));
        if (f.done) cell(z, 318, y + 24, 74, 38, ok ? '401' : '200', ok ? 'green' : 'red', { on: true, mono: true });
      });
    }
  });

  /* an error on its way from the handler to the client */
  const E = {
    none: ['no error', null, 200, 'OK', ''],
    nf: ['item 9: not found', 'ErrNotFound', 404, 'Not Found', 'item 9: not found'],
    cf: ['item 2 is sold out: conflict', 'ErrConflict', 409, 'Conflict', 'item 2 is sold out: conflict'],
    db: ['dial tcp 10.0.0.5:5432: connection refused', '', 500, 'Internal Server Error', '']
  };
  CW.trace('gsverr', {
    title: 'An error walks from the handler to the client',
    sub: 'The handler only reports. One middleware decides what the client may read. Choose the error and how the handler wrapped it.',
    ask: 'A waiter hears bad news from the kitchen. What does he tell the guest, and what does he tell only the manager?',
    rule: 'HANDLERS REPORT, ONE MIDDLEWARE ANSWERS',
    take: f => last(f).code === 500 ? 'An error that nobody planned becomes a plain 500. The full text goes into the log and never to the client.' : last(f).code === 200 ? 'Without an error the middleware does nothing.' : 'A known error becomes a clear status, and all replies have one shape.',
    W: 400, H: 290,
    params: [
      { k: 'e', label: 'What happens in the handler', type: 'select', v: 'nf', opts: [['none', 'all goes well'], ['nf', 'the item does not exist'], ['cf', 'the item is sold out'], ['db', 'the database is down']] },
      { k: 'w', label: 'Wrapped with', type: 'select', v: 'w', opts: [['w', '%w (keeps the cause)'], ['v', '%v (text only)']] }
    ],
    tips: [{ t: 'A missing item becomes 404.', set: { e: 'nf', w: 'w' }, play: true }, { t: 'The same error wrapped with %v: the cause is lost and the client gets 500.', set: { e: 'nf', w: 'v' }, play: true }, { t: 'The database is down: the address stays inside.', set: { e: 'db', w: 'w' }, play: true }],
    code: { go: '@next c.Next()\n@none if len(c.Errors) == 0 {\n@none   return\n@none }\n@last err := c.Errors.Last().Err\n@is switch {\n@is case errors.Is(err, X):\n@def default: // 500\n}\n@json c.JSON(status, problem)' },
    frames(p) {
      const [text, cause, code0, title0, det0] = E[p.e], fr = [], S = o => fr.push({ text, stage: 0, ...o });
      S({ line: 'next', say: 'The error middleware runs first. It does nothing yet and calls c.Next(), so that the handler can work.', calc: 'c.Errors = []' });
      if (p.e === 'none') {
        S({ stage: 1, line: 'next', ok: true, say: 'The handler finds the item and writes 200 with the new stock.', calc: 'status 200 written' });
        S({ stage: 2, line: 'none', ok: true, code: 200, say: 'Back in the middleware the list of errors is empty. It returns at once.', calc: 'len(c.Errors) = 0' });
        return fr;
      }
      const lost = cause && p.w === 'v', code = lost || !cause ? 500 : code0, title = code === 500 ? E.db[3] : title0;
      S({ stage: 1, line: 'next', say: `The handler cannot go on. It calls c.Error with "${esc(text)}" and returns without a reply.`, calc: 'c.Errors = [1 error]' });
      S({ stage: 2, line: ['last', 'none'], say: 'c.Next() comes back. The middleware sees one error and no reply yet, so the answer is its job.', calc: 'len(c.Errors) = 1' });
      S({ stage: 2, line: 'is', say: code === 500 ? (lost ? `errors.Is looks for ${cause} inside the error. With %v only the text was copied, so the cause is gone and nothing matches.` : 'errors.Is compares with every error the program planned for. None of them matches.') : `errors.Is opens the wrapping and finds ${cause} inside. That name decides the status.`, calc: code === 500 ? 'errors.Is: no match' : `errors.Is(err, ${cause}) ✓` });
      S({ stage: 3, line: code === 500 ? ['def', 'json'] : ['is', 'json'], code, title, det: code === 500 ? '' : det0, log: code === 500, say: code === 500 ? 'The client gets a plain 500 without details. The full text is written into the log of the server.' : `The client gets ${code} with a title and the detail. This text was written for people outside.`, calc: `status ${code}` });
      return fr;
    },
    paint(z, f) {
      cell(z, 8, 12, 112, 52, 'handler', f.stage === 1 ? 'cv' : '', { on: f.stage === 1, sub: 'c.Error(err)' });
      cell(z, 144, 12, 112, 52, 'middleware', f.stage === 0 || f.stage === 2 ? 'cv' : '', { on: f.stage === 0 || f.stage === 2, sub: 'Errors()' });
      cell(z, 280, 12, 112, 52, 'client', f.code ? (f.code < 400 ? 'green' : 'orange') : '', { on: !!f.code, sub: f.code ? 'status ' + f.code : 'waiting' });
      D.arrow(z.g, 122, 38, 142, 38, z.col[f.stage >= 1 ? 'cv' : 'line'], 2); D.arrow(z.g, 258, 38, 278, 38, z.col[f.code ? 'cv' : 'line'], 2);
      if (f.stage >= 1 && !f.ok) { t(z, 'inside the server', 8, 92, { b: true, c: 'ink2' }); cell(z, 8, 104, 384, 38, f.text, 'red', { mono: true, s: 13 }); }
      if (f.code && f.code !== 200) {
        t(z, 'what the client reads', 8, 170, { b: true, c: 'ink2' });
        cell(z, 8, 182, 384, 56, `${f.code} ${f.title}`, 'orange', { sub: f.det ? 'detail: ' + f.det : 'no detail' });
        t(z, f.log ? 'The log keeps the whole error text.' : 'The log needs no line for this.', 8, 262, { c: 'ink2', w: 384 });
      }
    }
  });
})();
