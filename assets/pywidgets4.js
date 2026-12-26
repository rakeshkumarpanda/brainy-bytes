/* ===== Complete Python animations, part 4: Production web backends. See assets/pywidgets.js for the framework.
   Every animation starts empty and adds one step each time Step is pressed. The reader's own inputs (the request,
   the number of rows, the number of tests, the job outcomes) change what happens, and the trace is worked out again
   whenever an input changes. Words around each animation live in assets/why/python.js. ===== */

/* shared colours for the three box states */
const PYP = (() => {
  const tint = (z, kind) => {
    const d = z.col.dark;
    return { on: d ? '#1e3a5f' : '#dbeafe', bad: d ? '#4c1d1d' : '#fee2e2', good: d ? '#14532d' : '#dcfce7', wait: d ? '#422006' : '#fef3c7' }[kind];
  };
  return { tint };
})();

/* =====================================================================================================
   Production 1.1  one request through the project: middleware, the body limit, routers, dependencies,
   the endpoint and the exception handlers, and back out again
   ===================================================================================================== */
(() => {
  const { trace, D, box, head } = PYZ;
  const { rr } = AIZ;
  const LAYERS = [
    ['Client', 'httpx or a browser'],
    ['ServerErrorMiddleware', 'Starlette, the last net for 500s'],
    ['request_id middleware', 'added last, so it runs first'],
    ['timing middleware', 'adds Server-Timing'],
    ['Router /api/v1 then /books', 'include_router prefixes'],
    ['Body read (max_body_size)', '413 when it is too big'],
    ['Dependencies', 'settings, session, current_user'],
    ['Pydantic body check', 'BookIn, 422 when wrong'],
    ['Endpoint function', 'your code'],
  ];
  const CASES = {
    ok: { label: 'GET /api/v1/me/books with a token', stop: 8, status: 200, body: '["Dune", "Emma"]' },
    bad: { label: 'POST /api/v1/books with year 3000', stop: 7, status: 422, body: 'problem+json: Your request has invalid fields' },
    noauth: { label: 'GET /api/v1/me/books, no token', stop: 6, status: 401, body: 'problem+json: Not authenticated' },
    big: { label: 'POST a 5 MB body', stop: 5, status: 413, body: 'Content Too Large' },
    crash: { label: 'An endpoint with a KeyError bug', stop: 8, status: 500, body: 'problem+json: Something went wrong' },
    missing: { label: 'GET /api/v2/books (no such route)', stop: 4, status: 404, body: 'problem+json: Not Found' }
  };
  const SAY_IN = [
    'The client sends the request. It goes through every layer from the outside in, like a parcel through the doors of a building.',
    'The outermost layer is Starlette&#39;s <b>ServerErrorMiddleware</b>. It does nothing now, but it will catch any crash on the way back.',
    'The request id middleware was added last with @app.middleware, so it wraps all the others and runs first. It stores an id in request.state.',
    'The timing middleware starts a clock. It sits inside request_id because it was added before it.',
    'The router matches the path. The app included /api/v1, which included the books router, so the prefixes join up.',
    'FastAPI reads the body and counts its bytes against <b>max_body_size</b>. No dependency and no endpoint has run yet.',
    'FastAPI calls the <b>dependencies</b> of the route and of every router above it: settings, a database session and the current user.',
    'Pydantic checks the JSON body against the model of the endpoint.',
    'Only now does the endpoint function run, with every value already checked and typed.'
  ];
  trace('pyreqflow', {
    title: 'One request through a FastAPI project',
    sub: 'Pick a request and whether the timing middleware is installed. Each step moves the request one layer in, then the answer travels back out through the same layers.',
    W: 600, H: 420,
    params: [
      { k: 'case', label: 'Request', type: 'select', v: 'ok', opts: Object.entries(CASES).map(([k, v]) => [k, v.label]) },
      { k: 'timing', label: 'Timing middleware installed', type: 'check', v: true }
    ],
    tips: [
      { t: 'A good request reaches the endpoint and comes back 200.', set: { case: 'ok' }, play: true },
      { t: 'Bad JSON stops at Pydantic: 422, the endpoint never runs.', set: { case: 'bad' }, play: true },
      { t: 'A crash: the handler writes a 500 problem answer.', set: { case: 'crash' }, play: true },
      { t: 'Too big: 413 before any dependency or endpoint runs.', set: { case: 'big' }, play: true }
    ],
    frames(p) {
      const C = CASES[p.case];
      const idx = LAYERS.map((_, i) => i).filter(i => p.timing || i !== 3);
      const stopAt = idx.indexOf(C.stop);
      const fr = [];
      const err = C.status >= 400;
      for (let k = 0; k <= stopAt; k++) {
        const i = idx[k];
        let say = SAY_IN[i];
        if (i === C.stop && err) {
          say = {
            422: 'Pydantic finds a year above 2100. It raises <b>RequestValidationError</b>, and the endpoint never runs.',
            401: 'The current_user dependency finds no Bearer token and raises <b>HTTPException(401)</b>. The endpoint never runs.',
            413: 'The body is 5 MB and the limit is 1 MB, so FastAPI stops reading and answers <b>413 Content Too Large</b>.',
            404: 'No route matches /api/v2. Starlette raises a 404 <b>HTTPException</b>.',
            500: 'The endpoint runs and hits a bug: a <b>KeyError</b>. Nothing in your code catches it.'
          }[C.status];
        }
        fr.push({ idx, at: k, dir: 'in', say, bad: i === C.stop && err, hit: i === C.stop });
      }
      const handled = C.status === 500 ? 'The KeyError flies out through the timing and request_id middleware, which never see an answer. ServerErrorMiddleware catches it and calls your <b>Exception handler</b>, which writes a 500 problem answer and logs the details with the request id.'
        : C.status === 413 ? 'The limiter around the whole app answers by itself. It sends the plain text <b>Content Too Large</b>, so your problem+json handler does not shape this answer.'
        : err ? `Your exception handler for this error type turns it into one answer shape: <b>${C.status}</b> with media type application/problem+json.` : 'The endpoint returns a value. FastAPI checks it against response_model and turns it into JSON.';
      fr.push({ idx, at: stopAt, dir: 'turn', say: handled, bad: err, hit: true });
      for (let k = stopAt - 1; k >= 0; k--) {
        const i = idx[k];
        if (C.status === 500 && i >= 2) continue;
        let say = {
          0: `The client gets <b>${C.status}</b>: ${C.body}.`,
          1: C.status === 500 ? 'The 500 answer starts here, outside your middleware, so it has <b>no X-Request-ID header</b>. Let the exception handler set the header itself.' : 'The answer passes the outermost layer untouched.',
          2: 'On the way out the request_id middleware adds the <b>X-Request-ID</b> header, so the client and the logs share one id.',
          3: 'The timing middleware stops its clock and adds a <b>Server-Timing</b> header.',
          4: 'The answer leaves the routers.',
          5: 'The body has been read already, so nothing happens here on the way out.',
          6: 'A dependency with scope="function" has just run its clean up, for example the commit. One with the default scope waits until the answer is sent.',
          7: 'Pydantic is not used on the way out, response_model already shaped the data.'
        }[i];
        if (C.status === 413 && i === 2) say = 'The middleware sees a 413 pass by and adds its header. The outer limiter then sends its own short answer instead, so this header <b>does not reach the client</b>.';
        if (C.status === 413 && i === 3) say = 'The timing middleware stops its clock. Its header is lost too, because the outer limiter writes the final answer.';
        fr.push({ idx, at: k, dir: 'out', say, bad: err && i === 0, hit: false });
      }
      return fr.map(f => ({ ...f, C, status: C.status }));
    },
    paint(z, f) {
      const c = z.col, g = z.g, n = f.idx.length;
      const top = 30, gap = Math.min(42, 370 / n);
      head(z, 'Request goes in', 62, 18, { a: 'center' });
      head(z, 'Answer comes out', 538, 18, { a: 'center' });
      f.idx.forEach((li, k) => {
        const y = top + k * gap, [name, note] = LAYERS[li];
        const on = k === f.at;
        const fill = on ? PYP.tint(z, f.bad ? 'bad' : (f.dir === 'out' ? 'good' : 'on')) : c.surf;
        box(z, 130, y, 340, gap - 8, '', { fill, stroke: on ? (f.bad ? c.red : c.cv) : c.line, w: on ? 2.4 : 1.2 });
        D.text(g, name, 142, y + (gap - 8) / 2 - 2, { s: PYZ.fit(g, name, 200, 12.5, { b: true }), b: true, c: c.ink });
        D.text(g, note, 142, y + (gap - 8) / 2 + 12, { s: PYZ.fit(g, note, 316, 10.5), c: c.ink2 });
        if (k < n - 1) D.arrow(g, 90, y + gap - 14, 90, y + gap + 4, k < f.at || f.dir !== 'in' ? c.cv : c.line, 1.4, 6);
      });
      const yAt = k => top + k * gap + (gap - 8) / 2;
      if (f.dir === 'in') {
        D.circle(g, 90, yAt(f.at), 9, { fill: f.bad ? c.red : c.cv });
        D.text(g, 'req', 90, yAt(f.at) + 4, { a: 'center', s: 9, b: true, c: '#fff' });
      } else {
        D.line(g, 470, yAt(f.at), 500, yAt(f.at), f.bad ? c.red : c.green, 2);
        D.circle(g, 510, yAt(f.at), 11, { fill: f.bad ? c.red : c.green });
        D.text(g, String(f.status), 510, yAt(f.at) + 4, { a: 'center', s: 9.5, b: true, c: '#fff' });
      }
      rr(g, 130, 398, 340, 18, 5, { fill: c.bg, stroke: c.line });
      const tag = f.dir === 'in' ? `${f.C.label}` : `answer ${f.status}: ${f.C.body}`;
      D.text(g, tag, 300, 411, { a: 'center', s: PYZ.fit(g, tag, 330, 11, { mono: true }), mono: true, c: f.bad ? c.red : c.ink });
    }
  });
})();

/* =====================================================================================================
   Production 1.2  the session's identity map, lazy loads and the N + 1 problem, with the loader options
   ===================================================================================================== */
(() => {
  const { trace, D, box, head } = PYZ;
  const { rr } = AIZ;
  const STRAT = {
    lazy: 'a.books, plain lazy load (async)',
    awaitable: 'await a.awaitable_attrs.books',
    selectin: 'selectinload(Author.books)',
    joined: 'joinedload(Author.books)',
    raise: "raiseload('*'), then a.books"
  };
  trace('pysaload', {
    title: 'The identity map and the N + 1 problem',
    sub: 'Choose how many authors the page lists and how their books are loaded. Each step shows the SQL sent, what the session keeps in its identity map, and the running count of queries.',
    W: 600, H: 420,
    params: [
      { k: 'n', label: 'Authors on the page', min: 1, max: 8, v: 4 },
      { k: 'strat', label: 'How books are loaded', type: 'select', v: 'awaitable', opts: Object.entries(STRAT) },
      { k: 'twice', label: 'Also ask for author 1 again with session.get', type: 'check', v: true }
    ],
    tips: [
      { t: 'Lazy loads: one query per author, N + 1 in total.', set: { strat: 'awaitable', n: 6 }, play: true },
      { t: 'selectinload: always 2 queries, any N.', set: { strat: 'selectin', n: 6 }, play: true },
      { t: 'joinedload: 1 query with a JOIN.', set: { strat: 'joined' }, play: true },
      { t: 'In async code a plain lazy load is an error.', set: { strat: 'lazy' }, play: true }
    ],
    frames(p) {
      const n = +p.n, fr = [], sql = [], map = [];
      const snap = (say, ex = {}) => fr.push({ sql: sql.slice(), map: map.map(m => ({ ...m })), say, n, ...ex });
      const authors = Array.from({ length: n }, (_, i) => ({ id: i + 1, books: 2 + (i % 2) }));
      if (p.strat === 'joined') {
        sql.push('SELECT author.*, book.* FROM author LEFT JOIN book ...');
        authors.forEach(a => map.push({ k: `Author ${a.id}`, loaded: true, books: a.books }));
        snap(`<b>One query with a JOIN</b> brings every author and every book. The session builds ${n} Author objects and fills their books lists at once.`, { hot: 0 });
      } else {
        sql.push('SELECT author.* FROM author ORDER BY id');
        authors.forEach(a => map.push({ k: `Author ${a.id}`, loaded: false, books: a.books }));
        snap(`<b>The first query</b> loads ${n} author rows. The session turns each row into one Python object and puts it in its <b>identity map</b>, keyed by (Author, id).`, { hot: 0 });
        if (p.strat === 'selectin') {
          sql.push(`SELECT book.* FROM book WHERE author_id IN (${authors.map(a => a.id).join(', ')})`);
          map.forEach(m => { m.loaded = true; });
          snap('<b>selectinload</b> sends a second query right away with every author id in one IN list. Every books list is now filled.', { hot: 1 });
        }
      }
      if (p.twice) {
        snap('The code asks for author 1 again with session.get(Author, 1). It is already in the identity map, so <b>no SQL is sent</b> and the very same object comes back.', { hit: 0 });
      }
      for (const [i, a] of authors.entries()) {
        const m = map[i];
        if (m.loaded) { snap(`Author ${a.id}: .books is already loaded, ${a.books} books, no SQL.`, { hit: i }); continue; }
        if (p.strat === 'lazy') { snap(`Author ${a.id}: plain a.books needs a lazy load, which is hidden IO. In async code SQLAlchemy cannot await it here and raises <b>MissingGreenlet</b>.`, { hit: i, bad: true }); break; }
        if (p.strat === 'raise') { snap(`Author ${a.id}: raiseload('*') forbids lazy loads, so a.books raises <b>InvalidRequestError</b> at once. This turns a hidden N + 1 into a loud bug in tests.`, { hit: i, bad: true }); break; }
        sql.push(`SELECT book.* FROM book WHERE author_id = ${a.id}`);
        m.loaded = true;
        snap(`Author ${a.id}: awaiting awaitable_attrs.books sends <b>one more query</b> for this author only. That is query ${sql.length}.`, { hit: i, hot: sql.length - 1, bad: sql.length > 3 });
      }
      const total = sql.length;
      const bad = fr[fr.length - 1].bad && (p.strat === 'lazy' || p.strat === 'raise');
      if (!bad) snap(p.strat === 'awaitable' ? `Done: <b>${total} queries</b> for ${n} authors, which is N + 1 = ${n} + 1. With 50 authors it would be 51 round trips to the database.` : `Done: <b>${total} ${total === 1 ? 'query' : 'queries'}</b> for ${n} authors, and it stays the same for 50 authors.`, { end: true });
      return fr;
    },
    paint(z, f) {
      const c = z.col, g = z.g;
      head(z, 'Session identity map', 16, 18);
      const cols = f.n > 4 ? 2 : 1, cw = cols === 2 ? 128 : 260;
      f.map.forEach((m, i) => {
        const col = i % cols, row = Math.floor(i / cols), x = 16 + col * (cw + 6), y = 28 + row * 44;
        const hit = f.hit === i;
        box(z, x, y, cw, 38, '', { fill: hit ? PYP.tint(z, f.bad ? 'bad' : 'on') : c.surf, stroke: hit ? (f.bad ? c.red : c.cv) : c.line, w: hit ? 2.2 : 1.2 });
        D.text(g, `(Author, ${i + 1})`, x + 8, y + 15, { s: 11, mono: true, b: true, c: c.ink });
        const st = m.loaded ? `books: ${m.books} loaded` : 'books: not loaded';
        D.text(g, st, x + 8, y + 30, { s: PYZ.fit(g, st, cw - 14, 11), c: m.loaded ? c.green : c.ink2 });
      });
      head(z, `SQL sent: ${f.sql.length}`, 300, 18);
      rr(g, 296, 28, 290, 280, 8, { fill: c.bg, stroke: c.line });
      const show = f.sql.slice(-12);
      show.forEach((s, i) => {
        const real = f.sql.length - show.length + i;
        const hot = f.hot === real;
        D.text(g, `${real + 1}. ${s}`, 304, 46 + i * 21, { s: PYZ.fit(g, `${real + 1}. ${s}`, 276, 10.5, { mono: true }), mono: true, c: hot ? (f.bad ? c.red : c.cv) : c.ink, b: hot });
      });
      const w = Math.min(560, f.sql.length * 40);
      rr(g, 16, 330, 568, 26, 6, { fill: c.surf, stroke: c.line });
      rr(g, 18, 332, Math.max(4, w), 22, 5, { fill: f.sql.length > 3 ? c.red : c.green });
      D.text(g, `${f.sql.length} round trips to PostgreSQL`, 300, 348, { a: 'center', s: 12, b: true, c: c.ink });
      if (f.end || f.bad) {
        const t = f.bad ? 'Stopped with an error' : (f.sql.length > 3 ? 'N + 1: fine for 4 rows, slow for 400' : 'Constant number of queries');
        D.text(g, t, 300, 390, { a: 'center', s: 14, b: true, c: f.bad || f.sql.length > 3 ? c.red : c.green });
      }
    }
  });
})();

/* =====================================================================================================
   Production 1.3  a test transaction: BEGIN, the app's commit becomes a SAVEPOINT, ROLLBACK at the end
   ===================================================================================================== */
(() => {
  const { trace, D, box, head } = PYZ;
  const { rr } = AIZ;
  trace('pytesttx', {
    title: 'A test transaction that always rolls back',
    sub: 'Choose how many tests run, whether the fixture rolls back after each one, and whether the app calls commit(). Each test adds one book and then checks that the table holds exactly one.',
    W: 600, H: 420,
    params: [
      { k: 'tests', label: 'Tests in the run', min: 1, max: 5, v: 3 },
      { k: 'rollback', label: 'Fixture rolls back after each test', type: 'check', v: true },
      { k: 'commit', label: 'The app calls session.commit()', type: 'check', v: true }
    ],
    tips: [
      { t: 'With rollback: every test starts empty and passes.', set: { rollback: true }, play: true },
      { t: 'Without rollback: test 2 sees test 1’s book and fails.', set: { rollback: false }, play: true }
    ],
    frames(p) {
      const n = +p.tests, fr = [];
      let committed = 0, results = [];
      for (let t = 1; t <= n; t++) {
        let inTx = 0;
        const base = () => ({ t, n, committed, inTx, results: results.slice() });
        fr.push({ ...base(), sql: ['BEGIN'], say: `Test ${t} starts. The fixture opens a connection and sends <b>BEGIN</b>: the outer test transaction. The table already holds ${committed} committed ${committed === 1 ? 'row' : 'rows'}.`, phase: 'begin' });
        inTx = 1;
        fr.push({ ...base(), inTx, sql: ['BEGIN', 'SAVEPOINT sa_1', 'INSERT INTO book ...'], say: `The factory adds one book inside the transaction. The session joined with <b>create_savepoint</b>, so it works inside a SAVEPOINT.`, phase: 'insert' });
        if (p.commit) fr.push({ ...base(), inTx, sql: ['BEGIN', 'SAVEPOINT sa_1', 'INSERT INTO book ...', 'RELEASE SAVEPOINT sa_1'], say: 'The app calls <b>commit()</b>. Because the session joined the outer transaction, this only releases the SAVEPOINT. Nothing is really committed yet.', phase: 'commit' });
        const seen = committed + inTx, ok = seen === 1;
        results.push(ok);
        fr.push({ ...base(), inTx, results: results.slice(), sql: ['BEGIN', '...', `SELECT count(*) FROM book  = ${seen}`], say: ok ? `The test checks the count: <b>${seen}</b>, as expected. Test ${t} passes.` : `The test expects 1 book but sees <b>${seen}</b>, because earlier tests left their rows behind. Test ${t} fails for a reason that has nothing to do with its own code.`, phase: 'assert', bad: !ok });
        if (p.rollback) {
          fr.push({ ...base(), inTx: 0, results: results.slice(), sql: ['ROLLBACK'], say: `The fixture sends <b>ROLLBACK</b>. Everything test ${t} did is gone. Another connection never saw it.`, phase: 'rollback' });
        } else {
          committed += inTx;
          fr.push({ t, n, committed, inTx: 0, results: results.slice(), sql: ['COMMIT'], say: `A naive fixture sends <b>COMMIT</b>. Test ${t}’s book stays in the real table for every later test.`, phase: 'commit-real', bad: true });
        }
      }
      const pass = results.filter(Boolean).length;
      fr.push({ t: n, n, committed, inTx: 0, results, sql: [], say: `The run ends: <b>${pass} of ${n}</b> tests pass, and the table holds ${committed} ${committed === 1 ? 'row' : 'rows'}. ${p.rollback ? 'Tests pass in any order, alone or together.' : 'The result depends on the order of the tests, which is the worst kind of flaky test.'}`, phase: 'end', bad: pass < n });
      return fr;
    },
    paint(z, f) {
      const c = z.col, g = z.g;
      head(z, 'Tests', 16, 18);
      for (let i = 1; i <= f.n; i++) {
        const x = 16 + (i - 1) * 112, r = f.results[i - 1], cur = i === f.t && f.phase !== 'end';
        const fill = r === undefined ? (cur ? PYP.tint(z, 'on') : c.surf) : PYP.tint(z, r ? 'good' : 'bad');
        box(z, x, 28, 104, 34, r === undefined ? `test ${i}` : `test ${i} ${r ? 'passed' : 'FAILED'}`, { s: 12, b: cur, fill, stroke: cur ? c.cv : c.line, w: cur ? 2.2 : 1.2 });
      }
      head(z, 'PostgreSQL table book', 16, 92);
      rr(g, 16, 102, 260, 200, 8, { fill: c.bg, stroke: c.line });
      D.text(g, 'committed rows (every connection sees them)', 26, 122, { s: PYZ.fit(g, 'committed rows (every connection sees them)', 240, 11), c: c.ink2 });
      for (let i = 0; i < f.committed; i++) box(z, 26 + (i % 4) * 60, 132 + Math.floor(i / 4) * 30, 54, 24, `row ${i + 1}`, { s: 11, fill: PYP.tint(z, 'bad'), stroke: c.red });
      if (f.inTx) {
        rr(g, 22, 212, 248, 82, 8, { fill: 'transparent', stroke: c.cv, w: 2, dash: [5, 4] });
        D.text(g, 'inside the test transaction only', 32, 230, { s: 11, c: c.cv, b: true });
        box(z, 32, 240, 90, 26, 'new book', { s: 11, fill: PYP.tint(z, 'on'), stroke: c.cv });
      }
      head(z, 'SQL on the test connection', 300, 92);
      rr(g, 296, 102, 288, 200, 8, { fill: c.bg, stroke: c.line });
      f.sql.forEach((s, i) => D.text(g, s, 308, 126 + i * 24, { s: PYZ.fit(g, s, 266, 12, { mono: true }), mono: true, b: i === f.sql.length - 1, c: i === f.sql.length - 1 ? (f.bad ? c.red : c.cv) : c.ink }));
      const pass = f.results.filter(Boolean).length;
      const t = f.phase === 'end' ? `${pass} of ${f.n} passed` : `test ${f.t}: ${f.phase}`;
      D.text(g, t, 300, 350, { a: 'center', s: 16, b: true, c: f.bad ? c.red : (f.phase === 'end' ? c.green : c.ink) });
    }
  });
})();

/* =====================================================================================================
   Production 1.4  a job queue: workers claim jobs, a failure is retried with backoff, a crash comes back
   after the lease, and an idempotency key stops a double charge
   ===================================================================================================== */
(() => {
  const { trace, D, box, head } = PYZ;
  const { rr } = AIZ;
  trace('pyjobq', {
    title: 'A job queue with workers, retries and an idempotency key',
    sub: 'Type what happens to each job on its first try (ok, fail or crash), choose the workers, and decide whether the jobs carry an idempotency key. The user pressed Pay twice, so job 1 is sent twice.',
    W: 600, H: 420,
    params: [
      { k: 'plan', label: 'First try of each job', type: 'text', v: 'ok, fail, crash, ok' },
      { k: 'workers', label: 'Workers', min: 1, max: 3, v: 2 },
      { k: 'key', label: 'Jobs carry an idempotency key', type: 'check', v: true },
      { k: 'max', label: 'Most tries per job', min: 1, max: 4, v: 3 }
    ],
    tips: [
      { t: 'With a key: the double click charges once.', set: { key: true }, play: true },
      { t: 'Without a key: the same order is charged twice.', set: { key: false }, play: true },
      { t: 'Only one try allowed: a failure goes to the dead letter list.', set: { max: 1 }, play: true }
    ],
    frames(p) {
      const words = PYZ.list(p.plan).map(w => w.toLowerCase());
      if (!words.length || words.length > 6) throw new Error('Type 1 to 6 words, each ok, fail or crash.');
      words.forEach(w => { if (!['ok', 'fail', 'crash'].includes(w)) throw new Error(`"${w}" is not ok, fail or crash.`); });
      const W = +p.workers, maxTry = +p.max, fr = [];
      const jobs = words.map((w, i) => ({ id: i + 1, key: `order-${i + 1}`, first: w, tries: 0, state: 'ready', at: 0 }));
      jobs.push({ id: words.length + 1, key: 'order-1', first: 'ok', tries: 0, state: 'ready', at: 0, dup: true });
      const ledger = [], dead = [], used = new Set();
      const workers = Array.from({ length: W }, (_, i) => ({ name: `w${i + 1}`, job: null }));
      let time = 0;
      const snap = (say, ex = {}) => fr.push({ jobs: jobs.map(j => ({ ...j })), ledger: ledger.slice(), dead: dead.slice(), workers: workers.map(w => ({ ...w })), time, say, W, ...ex });
      snap(`${jobs.length} jobs wait in the queue. Job ${jobs.length} is a copy of job 1: the user pressed Pay twice, so it has the same order${p.key ? ' and the same idempotency key, order-1' : ' but nothing marks it as the same'}.`);
      let guard = 0;
      while (jobs.some(j => j.state === 'ready' || j.state === 'running') && guard++ < 60) {
        /* hand ready jobs to free workers */
        for (const w of workers) {
          if (w.job) continue;
          const j = jobs.find(x => x.state === 'ready' && x.at <= time);
          if (!j) continue;
          j.state = 'running'; j.tries++; w.job = j.id;
          snap(`At ${time} s worker <b>${w.name}</b> claims job ${j.id} (try ${j.tries}). Claiming locks the row, so no other worker can take the same job.`, { hot: j.id });
        }
        /* each busy worker finishes its job */
        for (const w of workers) {
          if (!w.job) continue;
          const j = jobs.find(x => x.id === w.job);
          w.job = null;
          const outcome = j.tries === 1 ? j.first : 'ok';
          if (outcome === 'crash') {
            j.state = 'ready'; j.at = time + 2;
            snap(`Worker ${w.name} <b>crashes</b> in the middle of job ${j.id}. The job was never marked done, so when its lease runs out after 2 s it is ready again.`, { hot: j.id, bad: true });
            continue;
          }
          if (outcome === 'fail') {
            if (j.tries >= maxTry) {
              j.state = 'dead'; dead.push(j.id);
              snap(`Job ${j.id} fails and has used all ${maxTry} ${maxTry === 1 ? 'try' : 'tries'}. It goes to the <b>dead letter</b> list for a person to look at.`, { hot: j.id, bad: true });
            } else {
              const wait = 2 ** j.tries;
              j.state = 'ready'; j.at = time + wait;
              snap(`Job ${j.id} fails (the bank timed out). It will be <b>retried after ${wait} s</b>: the wait doubles after each failure, 2<sup>tries</sup>.`, { hot: j.id, bad: true });
            }
            continue;
          }
          if (p.key && used.has(j.key)) {
            j.state = 'skipped';
            snap(`Job ${j.id} runs, sees that key <b>${j.key}</b> is already done and stops without charging. The double click costs nothing.`, { hot: j.id });
            continue;
          }
          used.add(j.key);
          ledger.push(`order ${j.key.split('-')[1]} charged`);
          j.state = 'done';
          const twice = ledger.filter(x => x === ledger[ledger.length - 1]).length > 1;
          snap(twice ? `Job ${j.id} charges order ${j.key.split('-')[1]} <b>a second time</b>. Without an idempotency key the queue cannot know that it is a copy.` : `Job ${j.id} charges order ${j.key.split('-')[1]} and is marked done in the same transaction.`, { hot: j.id, bad: twice });
        }
        time++;
      }
      const charged = ledger.length, orders = new Set(ledger).size;
      snap(`Finished at ${time} s: ${charged} ${charged === 1 ? 'charge' : 'charges'} for ${orders} ${orders === 1 ? 'order' : 'orders'}${dead.length ? `, ${dead.length} in the dead letter list` : ''}. ${charged > orders ? 'Someone paid twice.' : 'Every order was charged exactly once, even with a failure, a crash and a double click.'}`, { end: true, bad: charged > orders });
      return fr;
    },
    paint(z, f) {
      const c = z.col, g = z.g;
      head(z, `Queue (time ${f.time} s)`, 16, 18);
      f.jobs.forEach((j, i) => {
        const y = 28 + i * 42, hot = f.hot === j.id;
        const fill = { done: PYP.tint(z, 'good'), skipped: PYP.tint(z, 'good'), dead: PYP.tint(z, 'bad'), running: PYP.tint(z, 'on') }[j.state] || (j.at > f.time ? PYP.tint(z, 'wait') : c.surf);
        box(z, 16, y, 250, 36, '', { fill, stroke: hot ? (f.bad ? c.red : c.cv) : c.line, w: hot ? 2.4 : 1.2 });
        const t1 = `job ${j.id}  key ${j.key}${j.dup ? ' (copy)' : ''}`;
        D.text(g, t1, 26, y + 15, { s: PYZ.fit(g, t1, 232, 11.5, { mono: true }), mono: true, b: true, c: c.ink });
        const t2 = `${j.state}${j.at > f.time && j.state === 'ready' ? ` until ${j.at} s` : ''}, tries ${j.tries}`;
        D.text(g, t2, 26, y + 30, { s: PYZ.fit(g, t2, 232, 11), c: c.ink2 });
      });
      head(z, 'Workers', 300, 18);
      f.workers.forEach((w, i) => {
        const x = 300 + i * 96;
        box(z, x, 28, 88, 40, w.job ? `${w.name}: job ${w.job}` : `${w.name}: free`, { s: 12, b: !!w.job, fill: w.job ? PYP.tint(z, 'on') : c.surf, stroke: w.job ? c.cv : c.line });
      });
      head(z, 'Bank ledger (real charges)', 300, 98);
      rr(g, 300, 106, 284, 150, 8, { fill: c.bg, stroke: c.line });
      f.ledger.forEach((l, i) => {
        const twice = f.ledger.indexOf(l) !== i;
        D.text(g, `${i + 1}. ${l}${twice ? '  (again!)' : ''}`, 312, 128 + i * 20, { s: 12, mono: true, b: twice, c: twice ? c.red : c.ink });
      });
      head(z, 'Dead letter list', 300, 282);
      rr(g, 300, 290, 284, 40, 8, { fill: c.bg, stroke: c.line });
      D.text(g, f.dead.length ? f.dead.map(d => `job ${d}`).join(', ') : 'empty', 312, 315, { s: 12, mono: true, c: f.dead.length ? c.red : c.ink2 });
      if (f.end) D.text(g, f.bad ? 'Charged twice' : 'Exactly once', 442, 380, { a: 'center', s: 16, b: true, c: f.bad ? c.red : c.green });
    }
  });
})();
