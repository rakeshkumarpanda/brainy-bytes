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

/* ================================================================ 1.2 middleware and auth */
(() => {
  const { t, cell, last, D } = GSV;

  /* the checks of the jwt parser, in the order of golang-jwt v5.4.0 parser.go and validator.go */
  CW.trace('gsvjwt', {
    title: 'A token passes the checks, one by one',
    sub: 'Build a token with its faults, and watch at which check it is stopped. The parser has the options from the lesson.',
    ask: 'A guard gets a stamped ticket. What does he look at first, the stamp or the words on the ticket?',
    rule: 'METHOD, THEN SIGNATURE, THEN THE CLAIMS',
    take: f => last(f).ok ? 'Only a token that passes every check gives you a user. Everything written in it was protected by the signature.' : 'Nothing in the token is believed before the signature fits, and one failed check is enough for 401.',
    W: 400, H: 290,
    params: [
      { k: 'alg', label: 'Method in the header', type: 'select', v: 'HS256', opts: [['HS256', 'HS256'], ['none', 'none'], ['HS512', 'HS512']] },
      { k: 'sig', label: 'Signed with', type: 'select', v: 'ok', opts: [['ok', 'the right key'], ['bad', 'a guessed key'], ['mod', 'right key, claims changed later']] },
      { k: 'age', label: 'Seconds since it expired (minus: still valid)', type: 'range', v: -300, min: -900, max: 120, step: 10 },
      { k: 'aud', label: 'Made for', type: 'select', v: 'orders-api', opts: [['orders-api', 'orders-api'], ['photos-api', 'photos-api']] }
    ],
    tips: [{ t: 'A good token.', set: { alg: 'HS256', sig: 'ok', age: -300, aud: 'orders-api' }, play: true }, { t: 'Expired 20 seconds ago: the leeway of 30 seconds saves it.', set: { alg: 'HS256', sig: 'ok', age: 20, aud: 'orders-api' }, play: true }, { t: 'Somebody changed the role afterwards.', set: { alg: 'HS256', sig: 'mod', age: -300, aud: 'orders-api' }, play: true }, { t: 'A real token, made for another service.', set: { alg: 'HS256', sig: 'ok', age: -300, aud: 'photos-api' }, play: true }],
    code: { go: 'jwt.NewParser(\n@alg   WithValidMethods("HS256"),\n@exp   WithExpirationRequired(),\n@exp   WithLeeway(30*time.Second),\n@aud   WithAudience("orders-api"),\n)\n@sig // then the key checks the signature\n@ok c.Set("user", claims.Subject)' },
    frames(p) {
      const age = +p.age, fr = [], st = ['', '', '', ''], S = o => fr.push({ p: { ...p }, st: st.slice(), ...o });
      S({ say: 'The middleware cuts the token out of the Authorization header. So far it is only text from a stranger.', calc: 'user = unknown' });
      const C = [
        [p.alg === 'HS256', 'alg', p.alg === 'HS256' ? 'The header names HS256. This is the one method that we allow.' : `The header names ${p.alg}. Our list holds only HS256, so the token is refused before any key is used.`, `alg ${p.alg}`],
        [p.sig === 'ok', 'sig', p.sig === 'ok' ? 'The signature is computed again with our key, and both are equal. The words are the ones that we signed.' : p.sig === 'bad' ? 'The signature is computed again with our key. It differs, because the token was signed with another key.' : 'The signature is computed over the changed words. It no longer fits, so the change is discovered.', 'signature'],
        [age < 30, 'exp', age <= 0 ? `The token is valid for ${-age} more seconds.` : age < 30 ? `The token expired ${age} seconds ago. The leeway allows 30 seconds, so it passes.` : `The token expired ${age} seconds ago. The leeway of 30 seconds is over.`, `${age} < 30`],
        [p.aud === 'orders-api', 'aud', p.aud === 'orders-api' ? 'The token was made for orders-api, and that is us.' : 'The token is real, but it was made for photos-api. A ticket for another cinema does not open this door.', `aud ${p.aud}`]];
      for (let i = 0; i < 4; i++) {
        const [ok, line, say, calc] = C[i]; st[i] = ok ? 'ok' : 'bad';
        S({ line, say, calc: `${calc} ${ok ? '✓' : '✗'}` });
        if (!ok) { S({ done: true, say: 'The middleware writes 401 and returns. The handler never runs, and the user stays unknown.', calc: 'status 401' }); return fr; }
      }
      S({ done: true, ok: true, line: 'ok', say: 'All checks passed. The name and the role go into the Context, and the chain moves on.', calc: 'user = ravi, role = user' });
      return fr;
    },
    paint(z, f) {
      t(z, 'the token', 8, 16, { b: true, c: 'ink2' });
      [['header', f.p.alg], ['claims', 'sub, role, exp'], ['signature', f.p.sig === 'bad' ? 'other key' : 'our key']].forEach(([n, s], i) => cell(z, 8 + i * 130, 28, 124, 48, n, ['cv', 'orange', 'green'][i], { sub: s }));
      const N = ['is the method allowed', 'does the signature fit', 'is it still valid', 'was it made for us'];
      N.forEach((n, i) => { const s = f.st[i]; cell(z, 8, 92 + i * 38, 290, 32, n, s === 'ok' ? 'green' : s === 'bad' ? 'red' : '', { on: !!s }); if (s) t(z, s === 'ok' ? 'yes' : 'no', 350, 108 + i * 38, { a: 'center', b: true, c: s === 'ok' ? 'green' : 'red' }); });
      if (f.done) cell(z, 8, 250, 384, 34, f.ok ? 'the handler runs for ravi' : '401 Unauthorized', f.ok ? 'green' : 'red', { on: true });
    }
  });

  /* who decides in CORS: the server names what it allows, the browser obeys */
  CW.trace('gsvcors', {
    title: 'The browser asks before it sends',
    sub: 'The API allows the site shop.example.com with GET, POST and DELETE. Choose who calls and how.',
    ask: 'A child wants to play at a neighbour\'s house and asks at the door first. Who enforces the answer, the neighbour or the parent?',
    rule: 'THE SERVER STATES THE RULES, THE BROWSER ENFORCES THEM',
    take: f => last(f).curl ? 'A program outside a browser never asks. CORS does not protect your API, only the people who use browsers.' : last(f).ok ? 'The page may read the reply because the server named its origin.' : 'The browser stopped the page. The rule protects the person in front of the screen.',
    W: 400, H: 290,
    params: [
      { k: 'who', label: 'Who calls', type: 'select', v: 'shop', opts: [['shop', 'a page of shop.example.com'], ['evil', 'a page of evil.example.net'], ['curl', 'curl, without a browser']] },
      { k: 'm', label: 'Method', type: 'select', v: 'DELETE', opts: [['GET', 'GET'], ['POST', 'POST with JSON'], ['DELETE', 'DELETE'], ['PATCH', 'PATCH']] }
    ],
    tips: [{ t: 'DELETE from the shop: question first, then the request.', set: { who: 'shop', m: 'DELETE' }, play: true }, { t: 'A plain GET is sent without a question.', set: { who: 'shop', m: 'GET' }, play: true }, { t: 'PATCH is not on the list: it is never sent.', set: { who: 'shop', m: 'PATCH' }, play: true }, { t: 'curl does not care.', set: { who: 'curl', m: 'DELETE' }, play: true }],
    code: { go: 'cors.New(cors.Config{\n@org   AllowOrigins: {"https://shop.example.com"},\n@met   AllowMethods: {"GET", "POST", "DELETE"},\n@hdr   AllowHeaders: {"Authorization",\n@hdr                  "Content-Type"},\n})' },
    frames(p) {
      const w = p.who, m = p.m, fr = [], ar = [], S = o => fr.push({ w, m, ar: ar.slice(), ...o });
      const O = w === 'shop' ? 'shop.example.com' : 'evil.example.net';
      if (w === 'curl') {
        S({ say: 'curl is an ordinary program. It has no page, no origin and no person to protect.', calc: 'no Origin header' });
        ar.push([1, m + ' /api/cart', 'cv']); S({ line: 'org', say: `It sends ${m} at once. The middleware sees no Origin header and lets the request pass.`, calc: m + ' sent' });
        ar.push([0, 'answer', 'green']); S({ ok: true, curl: true, say: 'The answer arrives. If this request should have been refused, only a login check could have done it.', calc: 'CORS checks: 0' });
        return fr;
      }
      S({ say: `A script on ${O} wants to call the API on another address. The browser takes over from here.`, calc: 'Origin: ' + O });
      if (m === 'GET') S({ say: 'A plain GET is something that any link could do as well. The browser sends it without asking first.', calc: 'no preflight' });
      else {
        ar.push([1, 'OPTIONS: may I use ' + m, 'orange']); S({ line: 'met', say: `${m === 'POST' ? 'A POST with JSON' : m} is more than a simple link can do. So the browser asks first, with an OPTIONS request called preflight.`, calc: 'preflight sent' });
        if (w === 'evil') { ar.push([0, '403', 'red']); S({ line: 'org', bad: true, say: 'The origin is not on the list, so the middleware answers 403. The browser never sends the real request.', calc: m + ' not sent' }); return fr; }
        ar.push([0, '204: GET, POST, DELETE', 'green']); S({ line: ['met', 'hdr'], say: 'The middleware answers with its lists. It does not decide anything, it only states what is allowed.', calc: 'allowed: GET, POST, DELETE' });
        if (m === 'PATCH') { S({ bad: true, say: 'The browser compares. PATCH is not in the list, so it stops here and the script gets an error.', calc: 'PATCH not sent' }); return fr; }
      }
      ar.push([1, m + ' /api/cart', 'cv']); S({ line: 'org', say: `The browser sends the real ${m}. It adds the Origin header, and no script can change that header.`, calc: m + ' sent' });
      if (w === 'evil') { ar.push([0, '403', 'red']); S({ line: 'org', bad: true, say: 'This middleware refuses the unknown origin with 403. Even with a 200 the browser would hide the reply from the script.', calc: 'reply not readable' }); return fr; }
      ar.push([0, 'answer for ' + O, 'green']); S({ ok: true, line: 'org', say: 'The reply names the origin in Access-Control-Allow-Origin. The browser hands the content to the script.', calc: 'reply readable ✓' });
      return fr;
    },
    paint(z, f) {
      cell(z, 8, 10, 120, 44, f.w === 'curl' ? 'curl' : 'browser', f.bad ? 'red' : f.ok ? 'green' : 'cv', { on: true, sub: f.w === 'curl' ? 'no page' : f.w === 'shop' ? 'page of the shop' : 'page of evil' });
      cell(z, 272, 10, 120, 44, 'API', 'cv', { sub: 'api.example.com' });
      D.line(z.g, 68, 54, 68, 280, z.col.line, 1.5); D.line(z.g, 332, 54, 332, 280, z.col.line, 1.5);
      f.ar.forEach(([d, s, c], i) => { const y = 88 + i * 52; t(z, s, 200, y - 12, { a: 'center', b: true, w: 250 }); D.arrow(z.g, d ? 72 : 328, y, d ? 328 : 72, y, z.col[c], 2.4); });
    }
  });
})();

/* ================================================================ 2.1 the data layer */
(() => {
  const { t, cell, pl, last, D } = GSV;

  /* queries share the connections of a pool */
  CW.trace('gsvpool', {
    title: 'Many queries, few connections',
    sub: 'All queries arrive at the same moment. Each one keeps a connection until it is done. Choose the size of the pool.',
    ask: 'A bank has three open counters and nine people walk in together. When does the last one get his turn?',
    rule: 'WAVES = QUERIES / CONNECTIONS, ROUNDED UP',
    take: f => last(f).late ? `${pl(last(f).late, 'request')} gave up before a connection was free. A limit for waiting turns an endless queue into a clear error.` : 'With fewer connections the queries wait in the pool, and the database stays calm.',
    W: 400, H: 290,
    params: [
      { k: 'n', label: 'Queries at once', type: 'range', v: 9, min: 1, max: 16 },
      { k: 'c', label: 'MaxConns', type: 'range', v: 3, min: 1, max: 6 },
      { k: 'ms', label: 'Time of one query in ms', type: 'range', v: 200, min: 50, max: 500, step: 50 },
      { k: 'lim', label: 'Longest wait in ms', type: 'range', v: 1000, min: 100, max: 2000, step: 100 }
    ],
    tips: [{ t: 'The run of the lesson: 9 queries, 3 connections, 200 ms.', set: { n: 9, c: 3, ms: 200, lim: 1000 }, play: true }, { t: 'A slow query of 500 ms and a limit of 1000 ms: the late ones give up.', set: { n: 16, c: 3, ms: 500, lim: 1000 }, play: true }, { t: 'One connection: everything in a row.', set: { n: 5, c: 1, ms: 200, lim: 2000 }, play: true }],
    code: { go: 'cfg.MaxConns = n\n@wait ctx, cancel := context.WithTimeout(\n@wait     parent, limit)\n@take rows, err := pool.Query(ctx, sql)\n@back rows.Close() // gives it back' },
    frames(p) {
      const n = +p.n, c = +p.c, ms = +p.ms, lim = +p.lim, fr = [], w = Math.ceil(n / c), done = [];
      const S = o => fr.push({ n, c, done: done.slice(), run: [], gone: [], ...o });
      S({ now: 0, line: 'wait', say: `${pl(n, 'query', 'queries')} arrive${n === 1 ? 's' : ''} at once. The pool may open ${pl(c, 'connection')}.`, calc: `${n} / ${c} → ${pl(w, 'wave')}` });
      for (let i = 0; i < w; i++) {
        const at = i * ms, ids = []; for (let k = i * c; k < Math.min(n, (i + 1) * c); k++) ids.push(k);
        if (i && at >= lim) {
          const gone = []; for (let k = i * c; k < n; k++) gone.push(k);
          S({ now: lim, gone, late: gone.length, line: 'wait', say: `At ${lim} ms the limit is reached. ${pl(gone.length, 'query', 'queries')} still wait${gone.length === 1 ? 's' : ''} and end${gone.length === 1 ? 's' : ''} with context deadline exceeded.`, calc: `${gone.length} given up at ${lim} ms` }); return fr;
        }
        S({ now: at, run: ids, line: 'take', say: `At ${at} ms ${ids.length === 1 ? 'one query takes' : ids.length + ' queries take'} a connection. ${n - (i + 1) * c > 0 ? (n - (i + 1) * c === 1 ? '1 query waits' : n - (i + 1) * c + ' queries wait') + ' in the pool.' : 'Nobody waits any more.'}`, calc: `wave ${i + 1}: ${at} to ${at + ms} ms` });
        done.push(...ids);
      }
      S({ now: w * ms, line: 'back', say: `At ${w * ms} ms the last query gives its connection back. The connections stay open for the next guests.`, calc: `total: ${w} × ${ms} = ${w * ms} ms` });
      return fr;
    },
    paint(z, f) {
      t(z, 'the pool', 8, 16, { b: true, c: 'ink2' });
      const w = Math.min(120, (384 - 6 * (f.c - 1)) / f.c);
      for (let i = 0; i < f.c; i++) cell(z, 8 + i * (w + 6), 28, w, 50, f.run[i] === undefined ? 'free' : 'query ' + (f.run[i] + 1), f.run[i] === undefined ? '' : 'cv', { on: f.run[i] !== undefined });
      t(z, 'the queries', 8, 108, { b: true, c: 'ink2' });
      for (let i = 0; i < f.n; i++) {
        const s = f.gone.includes(i) ? 'red' : f.done.includes(i) ? 'green' : f.run.includes(i) ? 'cv' : '';
        cell(z, 8 + (i % 8) * 48, 122 + Math.floor(i / 8) * 46, 44, 38, i + 1, s, { on: s === 'cv' || s === 'red', dash: s ? undefined : [4, 3] });
      }
      cell(z, 8, 232, 384, 42, `${f.now} ms on the clock`, 'orange');
    }
  });

  /* two deposits read the same balance */
  CW.trace('gsvlost', {
    title: 'Two deposits, and one disappears',
    sub: 'Two requests add money to one account at the same moment. Choose how they do it.',
    ask: 'Two people read 100 on the same whiteboard, each adds something in the head and writes the sum. What is on the board at the end?',
    rule: 'DO NOT WRITE BACK A NUMBER THAT SOMEBODY ELSE MAY HAVE CHANGED',
    take: f => last(f).lost ? 'Both transactions were correct on their own. The deposit was lost between the reading and the writing.' : 'The second one had to wait for the first, so it started from the new number.',
    W: 400, H: 290,
    params: [
      { k: 'b', label: 'Balance at the start', type: 'range', v: 100, min: 0, max: 500, step: 10 },
      { k: 'x', label: 'Deposit of request 1', type: 'range', v: 10, min: 10, max: 100, step: 10 },
      { k: 'y', label: 'Deposit of request 2', type: 'range', v: 20, min: 10, max: 100, step: 10 },
      { k: 'how', label: 'How', type: 'select', v: 'rw', opts: [['rw', 'read, add in Go, write'], ['fu', 'read with FOR UPDATE'], ['up', 'balance = balance + x']] }
    ],
    tips: [{ t: 'Read and write: one deposit is lost.', set: { how: 'rw' }, play: true }, { t: 'FOR UPDATE: the second reader has to wait.', set: { how: 'fu' }, play: true }, { t: 'Let the database add: one statement, no gap.', set: { how: 'up' }, play: true }],
    code: { sql: '@read SELECT balance ... WHERE id = 1\n@lock   FOR UPDATE\n-- Go adds the deposit\n@write UPDATE ... SET balance = $1\n-- or in one step\n@up UPDATE ... SET balance = balance + $1' },
    frames(p) {
      const b = +p.b, x = +p.x, y = +p.y, how = p.how, fr = []; let row = b;
      const S = o => fr.push({ row, a: '', c: '', lk: 0, want: b + x + y, ...o });
      S({ say: `The row holds ${b}. Request 1 brings ${x} and request 2 brings ${y}. The right result is ${b + x + y}.`, calc: `${b} + ${x} + ${y} = ${b + x + y}` });
      if (how === 'rw') {
        S({ a: 'read ' + b, line: 'read', say: `Request 1 reads ${b} into a variable in Go.`, calc: `1 reads ${b}` });
        S({ a: 'read ' + b, c: 'read ' + b, line: 'read', say: `Request 2 reads ${b} as well. Nothing has been written yet, so this is correct at this moment.`, calc: `2 reads ${b}` });
        row = b + x; S({ a: 'wrote ' + row, c: 'read ' + b, line: 'write', say: `Request 1 writes ${b} + ${x} = ${row} and commits. The number in the hands of request 2 is now old.`, calc: `1 writes ${row}` });
        row = b + y; S({ a: 'done', c: 'wrote ' + row, line: 'write', say: `Request 2 writes ${b} + ${y} = ${row}. It covers the work of request 1 without knowing it.`, calc: `2 writes ${row}` });
        S({ a: 'done', c: 'done', lost: true, say: `The row holds ${row}, and ${x} are missing. No error was reported to anybody.`, calc: `missing: ${b + x + y} − ${row} = ${x}` }); return fr;
      }
      const L = how === 'fu' ? ['read', 'lock'] : 'up';
      S({ a: how === 'fu' ? 'read ' + b : 'adds ' + x, lk: 1, line: L, say: how === 'fu' ? `Request 1 reads ${b} and locks the row. The words FOR UPDATE mean: I am going to change this.` : `Request 1 sends one statement. The database locks the row, reads ${b} and adds ${x} itself.`, calc: '1 holds the lock' });
      S({ a: how === 'fu' ? 'read ' + b : 'adds ' + x, c: 'waits', lk: 1, line: L, say: 'Request 2 wants the same row and has to wait. It has not read anything yet.', calc: '2 waits' });
      row = b + x; S({ a: 'committed', c: 'waits', line: how === 'fu' ? 'write' : 'up', say: `Request 1 commits with ${row}. The lock is free.`, calc: `1 writes ${row}` });
      S({ a: 'done', c: how === 'fu' ? 'read ' + row : 'adds ' + y, lk: 2, line: L, say: `Now request 2 gets the row, and it starts from the new value ${row}.`, calc: `2 starts from ${row}` });
      row += y; S({ a: 'done', c: 'done', ok: true, line: how === 'fu' ? 'write' : 'up', say: `It ends with ${row}. Both deposits are there, and the price was a short wait.`, calc: `${b} + ${x} + ${y} = ${row} ✓` });
      return fr;
    },
    paint(z, f) {
      cell(z, 110, 12, 180, 74, 'balance ' + f.row, f.lost ? 'red' : f.ok ? 'green' : 'orange', { on: true, s: 18, sub: f.lk ? 'locked by request ' + f.lk : 'not locked' });
      [['request 1', f.a, 8, 1], ['request 2', f.c, 212, 2]].forEach(([n, s, x, k]) => {
        cell(z, x, 140, 180, 60, n, s === 'waits' ? 'red' : s ? 'cv' : '', { on: f.lk === k, sub: s || 'has not started', dash: s === 'waits' ? [5, 4] : undefined });
        if (f.lk === k) D.arrow(z.g, x + 90, 138, k === 1 ? 160 : 240, 90, z.col.cv, 2.2);
      });
      cell(z, 8, 230, 384, 42, f.lost ? `should be ${f.want}` : f.ok ? 'nothing was lost' : `the right end is ${f.want}`, f.lost ? 'red' : f.ok ? 'green' : '');
    }
  });

  /* two transfers lock two rows in opposite order */
  CW.trace('gsvlock', {
    title: 'Two transfers in opposite directions',
    sub: 'Each transfer changes two rows, and each change locks its row until the end. Choose the accounts and the order.',
    ask: 'Two people meet in a narrow lane. Each holds the thing that the other needs. Who moves first?',
    rule: 'EVERYBODY LOCKS THE ROWS IN THE SAME ORDER',
    take: f => last(f).dead ? 'Neither could go on, so Postgres ended one of them with 40P01. The money is safe, but one request failed.' : 'With one fixed order there is a queue and never a circle.',
    W: 400, H: 290,
    params: [
      { k: 'a', label: 'First account', type: 'range', v: 1, min: 1, max: 9 },
      { k: 'b', label: 'Second account', type: 'range', v: 2, min: 1, max: 9 },
      { k: 'ord', label: 'Lock order', type: 'select', v: 'from', opts: [['from', 'payer first'], ['low', 'lower number first']] }
    ],
    tips: [{ t: 'Payer first: the two block each other.', set: { ord: 'from' }, play: true }, { t: 'Lower number first: one waits, both succeed.', set: { ord: 'low' }, play: true }],
    code: { go: '@sort if to < from { swap(first, second) }\n@one tx.Exec("UPDATE ... first")\n@two tx.Exec("UPDATE ... second")\n@end tx.Commit(ctx)' },
    frames(p) {
      const a = +p.a, b = +p.b, low = p.ord === 'low', fr = [];
      if (a === b) throw new Error('A transfer needs two different accounts. Move one of the sliders.');
      const o1 = low ? [Math.min(a, b), Math.max(a, b)] : [a, b], o2 = low ? o1 : [b, a], h = {};
      const S = o => fr.push({ a, b, h: { ...h }, w: {}, st: ['', ''], ...o });
      S({ line: low ? 'sort' : undefined, say: `Transfer A moves money from ${a} to ${b}, and transfer B from ${b} to ${a}. ${low ? 'Both lock the lower number first.' : 'Each locks the payer first.'}`, calc: `A: ${o1.join(', ')}   B: ${o2.join(', ')}` });
      h[o1[0]] = 0; S({ line: 'one', say: `A changes account ${o1[0]} and holds its lock.`, calc: `A locks ${o1[0]}` });
      if (!low) {
        h[o2[0]] = 1; S({ line: 'one', say: `B changes account ${o2[0]} and holds that lock.`, calc: `B locks ${o2[0]}` });
        S({ line: 'two', w: { 0: o1[1] }, say: `A now needs account ${o1[1]}. B holds it, so A waits.`, calc: `A waits for ${o1[1]}` });
        S({ line: 'two', w: { 0: o1[1], 1: o2[1] }, say: `B needs account ${o2[1]}, and A holds it. Each waits for the other, and this would never end.`, calc: `B waits for ${o2[1]}` });
        delete h[o2[0]]; h[o1[1]] = 0; S({ line: 'two', dead: true, st: ['goes on', '40P01'], say: 'After a second Postgres looks for circles, finds this one and ends one transaction. Its changes are undone and the other goes on.', calc: 'B: deadlock detected' });
        delete h[o1[0]]; delete h[o1[1]]; S({ line: 'end', dead: true, st: ['committed', '40P01'], say: 'A commits. The program that asked for B gets an error and may try again.', calc: 'A saved, B failed' });
        return fr;
      }
      S({ line: 'one', w: { 1: o2[0] }, say: `B also starts with account ${o2[0]}. A holds it, so B waits and holds nothing.`, calc: `B waits for ${o2[0]}` });
      h[o1[1]] = 0; S({ line: 'two', w: { 1: o2[0] }, say: `A takes account ${o1[1]} without trouble, because B has not touched it.`, calc: `A locks ${o1[1]}` });
      delete h[o1[0]]; delete h[o1[1]]; h[o2[0]] = 1; h[o2[1]] = 1; S({ line: ['end', 'one', 'two'], st: ['committed', 'goes on'], say: 'A commits and frees both. Now B gets both rows, one after the other.', calc: `B locks ${o2.join(' and ')}` });
      delete h[o2[0]]; delete h[o2[1]]; S({ line: 'end', st: ['committed', 'committed'], say: 'B commits as well. Both transfers are saved.', calc: 'A saved, B saved ✓' });
      return fr;
    },
    paint(z, f) {
      const X = [30, 230], R = [Math.min(f.a, f.b), Math.max(f.a, f.b)], O = ['cv', 'orange'];
      ['A', 'B'].forEach((n, i) => { const s = f.st[i]; cell(z, X[i], 12, 140, 58, 'transfer ' + n, s === '40P01' ? 'red' : s === 'committed' ? 'green' : O[i], { on: true, sub: s || (f.w[i] ? 'waits for ' + f.w[i] : 'works') }); });
      R.forEach((r, k) => { const who = f.h[r]; cell(z, X[k], 190, 140, 64, 'account ' + r, who === undefined ? '' : O[who], { on: who !== undefined, sub: who === undefined ? 'free' : 'locked by ' + 'AB'[who] }); });
      [0, 1].forEach(i => R.forEach((r, k) => {
        const x1 = X[i] + 70 + (i ? 14 : -14), x2 = X[k] + 70 + (i ? 14 : -14);
        if (f.h[r] === i) D.line(z.g, x1, 70, x2, 190, z.col[O[i]], 3);
        else if (f.w[i] === r) D.arrow(z.g, x1, 72, x2, 188, z.col.red, 2, 8);
      }));
      t(z, 'line: holds the lock.  red arrow: waits', 200, 276, { a: 'center', c: 'ink2', w: 384 });
    }
  });
})();

/* ================================================================ 2.2 testing services */
(() => {
  const { t, cell, pl, last } = GSV;

  /* what a recorder keeps, and what a client would get */
  CW.trace('gsvrec', {
    title: 'What the recorder keeps',
    sub: 'A handler writes a header and a body. Choose the order and see what a client receives.',
    ask: 'You put a letter into the mailbox and then remember one more line. Where does the new line go?',
    rule: 'THE FIRST BYTE OF THE BODY SENDS THE HEADERS',
    take: f => last(f).late ? 'rec.Header() is the note pad of the handler. rec.Result() shows what really left.' : 'With headers first, the note pad and the reply are equal.',
    W: 400, H: 290,
    params: [
      { k: 'ord', label: 'Order in the handler', type: 'select', v: 'late', opts: [['late', 'body first, header after'], ['good', 'header first, then body']] },
      { k: 'code', label: 'Status', type: 'select', v: '200', opts: [['200', '200 OK'], ['201', '201 Created'], ['404', '404 Not Found']] },
      { k: 'n', label: 'X-Total', type: 'range', v: 2, min: 0, max: 50 }
    ],
    tips: [{ t: 'The mistake of the lesson: the header comes too late.', set: { ord: 'late', code: '200', n: 2 }, play: true }, { t: 'The right order.', set: { ord: 'good', code: '201', n: 1 }, play: true }],
    code: { go: '@head c.Header("X-Total", n)\n@body c.JSON(status, books)\n@test rec.Header()        // note pad\n@test rec.Result().Header // sent' },
    frames(p) {
      const late = p.ord === 'late', fr = [], s = { pad: '', sent: '', st: '', body: '' };
      const S = o => fr.push({ ...s, late, ...o });
      S({ say: 'The recorder is empty. The handler has a note pad for headers, and nothing has been sent yet.', calc: 'nothing sent' });
      const H = () => { s.pad = 'X-Total: ' + p.n; S({ line: 'head', on: 'pad', say: late ? `Now the handler notes X-Total ${p.n}. The note pad takes it without complaint, but the headers have left already.` : `The handler notes X-Total ${p.n} on the pad. Nothing is sent yet.`, calc: `pad: X-Total ${p.n}` }); };
      const B = () => { s.st = p.code; s.sent = s.pad || 'no X-Total'; s.body = '["Learning Go", ...]'; S({ line: 'body', on: 'sent', say: `c.JSON writes the status ${p.code} and the body. At the first byte the pad is copied and sent.`, calc: `sent: ${p.code}, ${s.sent}` }); };
      if (late) { B(); H(); } else { H(); B(); }
      S({ line: 'test', bad: late, on: 'cmp', say: late ? `A test with rec.Header() finds ${p.n} and is green. A real client finds nothing. rec.Result() tells the truth.` : 'Both ways of asking give the same answer.', calc: late ? 'pad ≠ sent' : 'pad = sent ✓' });
      return fr;
    },
    paint(z, f) {
      t(z, 'note pad: rec.Header()', 8, 18, { b: true, c: 'ink2' });
      cell(z, 8, 30, 384, 50, f.pad || 'empty', f.pad ? (f.bad ? 'red' : 'orange') : '', { on: f.on === 'pad' || f.on === 'cmp' });
      t(z, 'sent: rec.Result()', 8, 116, { b: true, c: 'ink2' });
      cell(z, 8, 128, 384, 44, f.st ? 'status ' + f.st : 'no status yet', f.st ? 'cv' : '', { on: f.on === 'sent' });
      cell(z, 8, 178, 384, 44, f.sent || 'no headers yet', f.sent ? (f.bad ? 'red' : 'green') : '', { on: f.on === 'cmp' });
      cell(z, 8, 228, 384, 44, f.body || 'no body yet', f.body ? 'cv' : '');
    }
  });

  /* tests that run together on one database */
  CW.trace('gsviso', {
    title: 'Tests that share a table',
    sub: 'Each test adds its rows and then counts them. All run at the same time on one database.',
    ask: 'Three cooks season the same pot, each tastes it at the end. What does each of them taste?',
    rule: 'EVERY TEST STARTS FROM A STATE THAT IT KNOWS',
    take: f => last(f).bad ? 'Every test was right on its own. Together they counted the rows of the others.' : 'Each test saw only its own rows, so the order and the number of tests do not matter.',
    W: 400, H: 290,
    params: [
      { k: 'n', label: 'Tests', type: 'range', v: 3, min: 1, max: 4 },
      { k: 'r', label: 'Rows added by each', type: 'range', v: 2, min: 1, max: 9 },
      { k: 'how', label: 'Isolation', type: 'select', v: 'one', opts: [['one', 'one table for all'], ['schema', 'a schema for each test'], ['tx', 'a transaction, rolled back']] }
    ],
    tips: [{ t: 'One table: the tests disturb each other.', set: { n: 3, how: 'one' }, play: true }, { t: 'A schema for each test, as in our project.', set: { n: 3, how: 'schema' }, play: true }, { t: 'A single test hides the problem.', set: { n: 1, how: 'one' }, play: true }],
    code: { go: '@prep pool := newTestPool(t)\n@add store.Create(ctx, book) // r times\n@count n := count(ctx)\n@count if n != r { t.Fatal(n) }\n@clean t.Cleanup(...)' },
    frames(p) {
      const n = +p.n, r = +p.r, one = p.how === 'one', tx = p.how === 'tx', fr = [], st = Array(n).fill(''), rows = Array(n).fill(0);
      const S = o => fr.push({ n, how: p.how, st: st.slice(), rows: rows.slice(), ...o });
      S({ line: 'prep', say: one ? 'All tests use the table books in the same place.' : tx ? 'Each test opens a transaction and will never commit it.' : 'Each test makes a schema of its own, a folder for tables, with an empty table books.', calc: `want ${r} in each test` });
      for (let i = 0; i < n; i++) { rows[i] = r; st[i] = 'added ' + r; S({ line: 'add', at: i, say: `Test ${i + 1} adds ${pl(r, 'row')}.${tx ? ' Only its own transaction can see them.' : ''}`, calc: `test ${i + 1}: + ${r}` }); }
      let bad = 0;
      for (let i = 0; i < n; i++) { const got = one ? n * r : r, ok = got === r; if (!ok) bad++; st[i] = ok ? 'PASS' : 'FAIL'; S({ line: 'count', at: i, say: `Test ${i + 1} counts ${got} and wanted ${r}. ${ok ? 'It passes.' : 'It fails, and its own code has no mistake.'}`, calc: `test ${i + 1}: got ${got}, want ${r}` }); }
      if (!one) { rows.fill(0); S({ line: 'clean', say: tx ? 'Each test rolls back. The table was never changed for anybody else.' : 'Cleanup drops the schemas. The database is as empty as before.', calc: 'rows left: 0' }); }
      else S({ line: 'clean', bad, say: `Nobody cleans up. ${n * r} rows stay in the table, and the next run starts with them.${n === 1 ? ' So even this single test will fail tomorrow.' : ''}`, calc: `rows left: ${n * r}` });
      if (one && n === 1) fr[fr.length - 1].bad = 1;
      return fr;
    },
    paint(z, f) {
      const w = (384 - 8 * (f.n - 1)) / f.n, one = f.how === 'one';
      for (let i = 0; i < f.n; i++) {
        const x = 8 + i * (w + 8), s = f.st[i];
        cell(z, x, 14, w, 64, 'test ' + (i + 1), s === 'PASS' ? 'green' : s === 'FAIL' ? 'red' : s ? 'cv' : '', { on: f.at === i, sub: s || 'ready' });
        if (!one) cell(z, x, 150, w, 74, f.rows[i] + (f.rows[i] === 1 ? ' row' : ' rows'), f.rows[i] ? 'orange' : '', { on: f.at === i, dash: f.how === 'tx' ? [5, 4] : undefined });
      }
      const sum = f.rows.reduce((a, b) => a + b, 0);
      t(z, one ? 'one table books' : f.how === 'tx' ? 'visible only inside each transaction' : 'one schema for each test', 200, 130, { a: 'center', b: true, c: 'ink2', w: 384 });
      if (one) cell(z, 8, 150, 384, 74, sum + (sum === 1 ? ' row' : ' rows'), sum ? 'orange' : '', { on: true, s: 18 });
      t(z, one ? 'every test counts all of them' : 'nobody counts the rows of the others', 200, 256, { a: 'center', c: 'ink2', w: 384 });
    }
  });

  /* a few flaky tests spoil the whole build */
  CW.trace('gsvflaky', {
    title: 'A few unreliable tests',
    sub: 'Each unreliable test fails now and then without a reason. The build is green only when all of them pass.',
    ask: 'A chain has five links, and each breaks on one day in twenty. How often does the whole chain hold?',
    rule: 'GREEN = (1 − FAILURE RATE) MULTIPLIED ONCE FOR EACH TEST',
    take: f => `Out of 20 builds about ${Math.round(20 * (1 - last(f).g))} are red although nothing is broken. After a week nobody believes a red build any more.`,
    W: 400, H: 290,
    params: [
      { k: 'n', label: 'Unreliable tests', type: 'range', v: 5, min: 1, max: 10 },
      { k: 'p', label: 'Each fails in % of its runs', type: 'range', v: 5, min: 1, max: 30 }
    ],
    tips: [{ t: 'Five tests, each fails in 5 % of its runs.', set: { n: 5, p: 5 }, play: true }, { t: 'Ten tests with 10 %: most builds are red.', set: { n: 10, p: 10 }, play: true }, { t: 'Repair all but one.', set: { n: 1, p: 5 }, play: true }],
    code: { bash: '@run go test ./...\n@many go test -race -count=50 -run TestName .\n@many go test -shuffle=on ./...' },
    frames(p) {
      const n = +p.n, q = 1 - p.p / 100, fr = []; let g = 1; const f1 = x => (x * 100).toFixed(1).replace(/\.0$/, '') + ' %';
      const S = o => fr.push({ n, g, i: 0, ...o });
      S({ line: 'run', say: `Without unreliable tests every build is green. Each of the ${n} passes in ${f1(q)} of its runs.`, calc: `one test: 100 − ${p.p} = ${f1(q)}` });
      for (let i = 1; i <= n; i++) { const b = g; g *= q; S({ i, line: 'run', say: `Test ${i} has to pass as well. The chance of a green build falls to ${f1(g)}.`, calc: `${f1(b)} × ${f1(q)} = ${f1(g)}` }); }
      const red = Math.round(20 * (1 - g));
      S({ i: n, line: 'many', end: true, say: `With 20 builds a day, about ${red} ${red === 1 ? 'is' : 'are'} red for no reason. Repeat a suspicious test many times to catch it.`, calc: `20 × ${f1(1 - g)} ≈ ${red}` });
      return fr;
    },
    paint(z, f) {
      const w = (384 - 4 * (f.n - 1)) / f.n;
      t(z, 'the unreliable tests', 8, 16, { b: true, c: 'ink2' });
      for (let i = 0; i < f.n; i++) cell(z, 8 + i * (w + 4), 28, w, 48, i + 1, i < f.i ? 'orange' : '', { on: i + 1 === f.i && !f.end });
      t(z, `chance of a green build: ${(f.g * 100).toFixed(1).replace(/\.0$/, '')} %`, 8, 108, { b: true });
      cell(z, 8, 120, 384, 34, '', ''); if (f.g * 384 > 6) cell(z, 8, 120, 384 * f.g, 34, '', 'green', { on: true });
      t(z, '20 builds', 8, 184, { b: true, c: 'ink2' });
      const red = Math.round(20 * (1 - f.g));
      for (let i = 0; i < 20; i++) cell(z, 8 + (i % 10) * 38.6, 196 + Math.floor(i / 10) * 42, 36, 36, i >= 20 - red ? '✗' : '✓', i >= 20 - red ? 'red' : 'green');
    }
  });
})();
