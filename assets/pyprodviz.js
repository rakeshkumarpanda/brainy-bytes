/* ===== Production web backends, more animations (chapters 1.1 to 1.4 so far). Loaded after assets/pywidgets4.js.
   Framework: PYZ.trace in assets/pywidgets.js. Words around each animation: assets/why/python.js.

   Two painters do the drawing, so a new animation is mostly its frames() function:
     PPV.cards(name, spec)   columns of cards. A frame is { say, cols: [{ h: 'Heading', w: 1, items: [{ t, s, k }] }], foot, fk }
                             t is the big line, s the small line under it, k the state: on, good, bad, wait, dim or nothing
     PPV.lanes(name, spec)   bars on a time line. A frame is { say, max, now, lanes: [{ n, bars: [{ a, b, t, k }], marks: [{ x, t, k }] }], foot, fk }
                             a and b are the start and end time of a bar, now draws the vertical clock line
   spec: title, sub, params, tips and frames(p), the same as PYZ.trace. H is the height, 380 when not given.
   Canvas text is not HTML: write < and > as they are. The text in say is HTML. ===== */
const PPV = (() => {
  const { trace, D, head, fit } = PYZ;
  const { rr } = AIZ;
  const fill = (z, k) => k && k !== 'dim' ? PYP.tint(z, k) : z.col.surf;
  const edge = (z, k) => ({ on: z.col.cv, good: z.col.green, bad: z.col.red, wait: z.col.dark ? '#fbbf24' : '#b45309' }[k] || z.col.line);
  function foot(z, f, H) {
    if (!f.foot) return;
    const c = z.col;
    D.text(z.g, f.foot, 300, H - 14, { a: 'center', s: fit(z.g, f.foot, 570, 15, { b: true }), b: true, c: f.fk === 'bad' ? c.red : f.fk === 'good' ? c.green : c.ink });
  }
  function card(z, x, y, w, h, it) {
    const c = z.col, g = z.g;
    rr(g, x, y, w, h, 8, { fill: fill(z, it.k), stroke: edge(z, it.k), w: it.k && it.k !== 'dim' ? 2 : 1.2, dash: it.k === 'dim' ? [4, 4] : undefined });
    const ink = it.k === 'dim' ? c.ink2 : c.ink;
    const t = String(it.t);
    D.text(g, t, x + 9, y + (it.s ? h / 2 - 2 : h / 2 + 5), { s: fit(g, t, w - 18, 13, { mono: it.mono, b: true }), mono: it.mono, b: true, c: ink });
    if (it.s) D.text(g, String(it.s), x + 9, y + h / 2 + 14, { s: fit(g, String(it.s), w - 18, 11.5), c: c.ink2 });
  }
  function cards(name, spec) {
    const H = spec.H || 380;
    trace(name, {
      ...spec, W: 600, H,
      paint(z, f) {
        const cols = f.cols, sum = cols.reduce((a, c) => a + (c.w || 1), 0), gap = 12, room = 576 - gap * (cols.length - 1);
        const most = Math.max(...cols.map(c => c.items.length), 1);
        const step = Math.min(56, (H - 62) / most);
        let x = 12;
        for (const c of cols) {
          const w = room * (c.w || 1) / sum;
          head(z, c.h, x + 2, 18, { s: fit(z.g, c.h, w - 4, 12.5, { b: true }) });
          c.items.forEach((it, i) => card(z, x, 28 + i * step, w, step - 7, it));
          x += w + gap;
        }
        foot(z, f, H);
      }
    });
  }
  function lanes(name, spec) {
    const H = spec.H || 380;
    trace(name, {
      ...spec, W: 600, H,
      paint(z, f) {
        const c = z.col, g = z.g, L = 112, R = 588, X = t => L + (R - L) * t / f.max;
        const n = f.lanes.length, step = Math.min(58, (H - 78) / n), bottom = 24 + n * step;
        const tick = [0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50].find(t => f.max / t <= 10) || 100;
        for (let t = 0; t <= f.max + 1e-9; t += tick) {
          D.line(g, X(t), 22, X(t), bottom, c.line, 1);
          D.text(g, `${Math.round(t * 10) / 10}`, X(t), bottom + 15, { a: 'center', s: 11, c: c.ink2 });
        }
        D.text(g, f.unit || 'seconds', 12, bottom + 15, { s: 11, c: c.ink2 });
        f.lanes.forEach((ln, i) => {
          const y = 24 + i * step, h = step - 10;
          D.text(g, ln.n, 12, y + h / 2 + 5, { s: fit(g, ln.n, L - 20, 12.5, { b: true }), b: true, c: c.ink });
          for (const b of ln.bars || []) {
            const x = X(b.a), w = Math.max(3, X(b.b) - x);
            rr(g, x, y, w, h, 6, { fill: fill(z, b.k), stroke: edge(z, b.k), w: 1.6, dash: b.k === 'wait' ? [4, 3] : undefined });
            if (b.t && w > 16) D.text(g, b.t, x + w / 2, y + h / 2 + 5, { a: 'center', s: fit(g, b.t, w - 6, 12), c: c.ink });
          }
          for (const m of ln.marks || []) {
            D.circle(g, X(m.x), y + h / 2, 7, { fill: edge(z, m.k) });
            if (m.t) D.text(g, m.t, Math.min(X(m.x) + 11, R - 4), y + h / 2 + 5, { s: 11.5, b: true, c: edge(z, m.k) });
          }
        });
        if (f.now !== undefined) D.line(g, X(f.now), 18, X(f.now), bottom + 2, c.cv, 2.5);
        foot(z, f, H);
      }
    });
  }
  return { cards, lanes };
})();

/* =====================================================================================================
   Production 1.1  how include_router joins prefixes, tags and checks
   ===================================================================================================== */
PPV.cards('pyprefix', {
  title: 'How a path is put together from routers',
  sub: 'Type the prefix of each layer and pick which layers carry a check. Each step walks one layer inwards and adds its part.',
  params: [
    { k: 'v', label: 'Prefix of the version router', type: 'text', v: '/api/v1' },
    { k: 'r', label: 'Prefix of the inner router', type: 'text', v: '/admin' },
    { k: 'path', label: 'Path on the endpoint', type: 'text', v: '/books/{book_id}' },
    { k: 'where', label: 'Admin check sits on', type: 'select', v: 'router', opts: [['router', 'the inner router'], ['route', 'only this endpoint'], ['none', 'nowhere (a mistake)']] }
  ],
  tips: [
    { t: 'The check on the router covers every endpoint in it.', set: { where: 'router' }, play: true },
    { t: 'A forgotten check leaves the endpoint open.', set: { where: 'none' }, play: true },
    { t: 'A prefix must start with a slash and not end with one.', set: { r: '/admin/' }, play: true }
  ],
  H: 330,
  frames(p) {
    const bad = s => s && (!s.startsWith('/') || s.endsWith('/'));
    for (const s of [p.v, p.r]) if (bad(s.trim())) throw new Error(`"${s}" is refused: a prefix starts with "/" and does not end with "/".`);
    const layers = [['app', 'FastAPI()', '', ''], ['version router', 'APIRouter', p.v.trim(), ''], ['inner router', 'APIRouter', p.r.trim(), p.where === 'router' ? 'require_admin' : ''],
      ['endpoint', '@router.delete', p.path.trim(), p.where === 'route' ? 'require_admin' : '']];
    const fr = [];
    let path = '';
    const checks = [];
    const cols = (at, k) => [
      { h: 'Layer, from outside to inside', w: 1.5, items: layers.map((l, i) => ({ t: l[0], s: l[2] ? `${l[1]}, adds ${l[2]}` : l[1], k: i === at ? 'on' : i > at ? 'dim' : '' })) },
      { h: 'Built so far', w: 1.6, items: [{ t: path || '(nothing yet)', s: 'full path', mono: true, k }, { t: checks.join(', ') || 'no check yet', s: 'checks that run first', k: checks.length ? 'good' : '' }] }];
    layers.forEach((l, i) => {
      path += l[2];
      if (l[3]) checks.push(l[3]);
      const say = ['<b>The app is the outermost layer.</b> It has no prefix, so the path is still empty.',
        `<b>The version router adds ${PYZ.esc(l[2] || 'nothing')}.</b> Everything inside it starts with this text, so a later /api/v2 can live beside it.`,
        `<b>The inner router adds ${PYZ.esc(l[2] || 'nothing')}.</b> ${l[3] ? 'It also carries the admin check, which now covers every endpoint inside.' : 'It carries no check of its own.'}`,
        `<b>The endpoint adds its own part.</b> ${l[3] ? 'The check stands on this one endpoint only, so the next endpoint in the file needs its own copy.' : 'The full path is complete.'}`][i];
      fr.push({ say, cols: cols(i, 'on') });
    });
    const open = !checks.length;
    fr.push({ say: open ? `<b>Anyone may call this endpoint.</b> No layer carries the admin check, and FastAPI cannot know that you forgot it.` : `<b>A request to this path runs the check first.</b> Without the right header it gets 403 and the endpoint never starts.`,
      cols: cols(9, open ? 'bad' : 'good'), foot: open ? 'Open to everybody' : `DELETE ${path} is protected`, fk: open ? 'bad' : 'good' });
    return fr;
  }
});

/* =====================================================================================================
   Production 1.1  where a setting comes from: arguments, environment, .env file, default
   ===================================================================================================== */
PPV.cards('pysettings', {
  title: 'Which value of a setting wins',
  sub: 'The setting is pool_size, a whole number from 1 to 100. Type a value for each place, or leave the place empty. The search goes from the top down and stops at the first place that has a value.',
  params: [
    { k: 'arg', label: 'Settings(pool_size=...)', type: 'text', v: '' },
    { k: 'env', label: 'BOOKSHOP_POOL_SIZE in the environment', type: 'text', v: '20' },
    { k: 'dot', label: 'BOOKSHOP_POOL_SIZE in .env', type: 'text', v: '2' },
    { k: 'def', label: 'Default in the class', type: 'text', v: '5' }
  ],
  tips: [
    { t: 'On your laptop only the .env file has a value.', set: { arg: '', env: '', dot: '2' }, play: true },
    { t: 'On the server the environment wins.', set: { arg: '', env: '20', dot: '2' }, play: true },
    { t: 'A typing mistake stops the start.', set: { arg: '', env: 'lots' }, play: true },
    { t: 'No default and no value: the start fails.', set: { arg: '', env: '', dot: '', def: '' }, play: true }
  ],
  H: 330,
  frames(p) {
    const src = [['Argument in the code', p.arg], ['Environment variable', p.env], ['.env file', p.dot], ['Default in the class', p.def]].map(([n, v]) => [n, String(v).trim()]);
    const fr = [], col = (at, win, k) => src.map(([n, v], i) => ({ t: n, s: v ? `has "${v}"` : 'empty', k: i === win ? k : i === at ? 'on' : win >= 0 && i > win ? 'dim' : '' }));
    const out = (t, s, k) => [{ t, s, k, mono: true }];
    let win = -1;
    for (let i = 0; i < 4 && win < 0; i++) {
      const [n, v] = src[i];
      if (v) { win = i; fr.push({ say: `<b>${n} has a value.</b> The search stops here with the text "${PYZ.esc(v)}", and the places below are not used.`, cols: [{ h: 'Search order', w: 1.4, items: col(i, i, 'on') }, { h: 'Settings object', items: out(`"${v}"`, 'still text', 'on') }] }); }
      else fr.push({ say: `<b>${n} is empty.</b> The search goes on to the next place.`, cols: [{ h: 'Search order', w: 1.4, items: col(i, -1) }, { h: 'Settings object', items: out('?', 'not known yet') }] });
    }
    const fail = (say, s) => fr.push({ say, cols: [{ h: 'Search order', w: 1.4, items: col(-1, win, 'bad') }, { h: 'Settings object', items: out('ValidationError', s, 'bad') }], foot: 'The app does not start', fk: 'bad' });
    if (win < 0) fail('<b>No place has a value.</b> The field is required, so Settings() raises a ValidationError and the program ends before it takes a request.', 'Field required');
    else {
      const v = src[win][1], num = /^[+-]?\d+$/.test(v) ? parseInt(v, 10) : NaN;
      if (isNaN(num)) fail(`<b>"${PYZ.esc(v)}" is not a whole number.</b> The value was found but it cannot be converted, so the start fails with the name of the field in the message.`, 'not a valid integer');
      else if (num < 1 || num > 100) fail(`<b>${num} is outside 1 to 100.</b> The rule on the field refuses it. A lower place with a good value does not help, because the search has already stopped.`, 'outside 1 to 100');
      else fr.push({ say: `<b>The text becomes the number ${num}.</b> It passes the rule 1 to 100, and the app starts with it.`, cols: [{ h: 'Search order', w: 1.4, items: col(-1, win, 'good') }, { h: 'Settings object', items: out(`pool_size = ${num}`, 'a real int', 'good') }], foot: `pool_size is ${num}, taken from: ${src[win][0]}`, fk: 'good' });
    }
    return fr;
  }
});

/* =====================================================================================================
   Production 1.1  start up, serving and shut down of one process, with the two health checks
   ===================================================================================================== */
PPV.lanes('pylife', {
  title: 'One process from start to stop',
  sub: 'Choose how long the start takes, how long the last request runs and whether the database fails for a while. The load balancer asks the readiness check once a second.',
  params: [
    { k: 'open', label: 'Opening the pool takes (s)', min: 1, max: 4, v: 2 },
    { k: 'last', label: 'Last request needs (s)', min: 1, max: 4, v: 2 },
    { k: 'db', label: 'Database', type: 'select', v: 'ok', opts: [['ok', 'healthy all the time'], ['down', 'away from second 5 to 7'], ['never', 'wrong address, never answers']] },
    { k: 'live', label: 'Liveness check also asks the database', type: 'check', v: false }
  ],
  tips: [
    { t: 'A normal start and a clean stop.', set: { db: 'ok', live: false }, play: true },
    { t: 'Database away: traffic stops, the process stays.', set: { db: 'down', live: false }, play: true },
    { t: 'The same with a bad liveness check: a restart for nothing.', set: { db: 'down', live: true }, play: true },
    { t: 'Wrong address: the process never opens its port.', set: { db: 'never' }, play: true }
  ],
  H: 370,
  frames(p) {
    const o = +p.open, stop = 10, end = stop + +p.last, max = 16, fr = [];
    const L = { life: [], db: [], ready: [], req: [] };
    const snap = (say, now, ex = {}) => fr.push({ say, now, max, lanes: [
      { n: 'lifespan', bars: L.life.map(b => ({ ...b })) }, { n: 'database', bars: L.db.map(b => ({ ...b })) },
      { n: 'readiness', bars: L.ready.map(b => ({ ...b })) }, { n: 'requests', bars: L.req.map(b => ({ ...b })) }], ...ex });
    L.life.push({ a: 0, b: o, t: 'open', k: 'on' });
    snap(`<b>The process starts and runs the code before yield.</b> The port is still closed, so nobody can send a request yet.`, 0);
    if (p.db === 'never') {
      L.db.push({ a: 0, b: o, t: 'no answer', k: 'bad' }); L.life[0].k = 'bad';
      return snap('<b>The database does not answer, so the start fails.</b> The process ends with an error, the old version keeps serving, and the deploy stops here.', o, { foot: 'The mistake is found before any user meets it', fk: 'good' }), fr;
    }
    L.db.push({ a: 0, b: p.db === 'down' ? 5 : end + 1, t: 'answers', k: 'good' });
    L.ready.push({ a: o, b: p.db === 'down' ? 5 : stop, t: 'ready', k: 'good' });
    L.life.push({ a: o, b: stop, t: 'yield: serving', k: 'good' });
    L.req.push({ a: o + 0.3, b: p.db === 'down' ? 5 : stop, t: 'traffic', k: 'on' });
    snap(`<b>At ${o} s the code reaches yield and the port opens.</b> Readiness says yes, so the load balancer sends traffic.`, o);
    if (p.db === 'down') {
      L.db.push({ a: 5, b: 7, t: 'away', k: 'bad' });
      if (p.live) {
        L.life[1].b = 6; L.life[1].t = 'serving'; L.life.push({ a: 6, b: 6 + o, t: 'restart', k: 'bad' }); L.ready.push({ a: 5, b: 6 + o, t: 'not ready', k: 'bad' });
        snap('<b>The database goes away and the liveness check fails with it.</b> The platform believes that the process is broken and kills it, although nothing was wrong with it.', 6);
        const back = Math.max(7, 6 + o);
        L.db.push({ a: 7, b: end + 1, t: 'answers', k: 'good' }); L.life.push({ a: back, b: stop, t: 'yield', k: 'good' }); L.ready.push({ a: back, b: stop, t: 'ready', k: 'good' }); L.req.push({ a: back, b: stop, t: 'traffic', k: 'on' });
        snap(`<b>The new process has to open everything again.</b> Every copy of the app does this at the same moment, so the database wakes up to a crowd.`, back);
      } else {
        L.ready.push({ a: 5, b: 7, t: 'not ready', k: 'wait' });
        snap('<b>The database goes away, so readiness says no.</b> The load balancer sends no new traffic here. Liveness still says yes, and the process keeps running.', 5);
        L.db.push({ a: 7, b: end + 1, t: 'answers', k: 'good' }); L.ready.push({ a: 7, b: stop, t: 'ready', k: 'good' }); L.req.push({ a: 7, b: stop, t: 'traffic', k: 'on' });
        snap('<b>The database is back and readiness says yes again.</b> Traffic returns within a second, without a restart.', 7);
      }
    }
    L.req.push({ a: stop, b: end, t: 'last one', k: 'on' });
    snap(`<b>At ${stop} s a deploy sends SIGTERM.</b> The server takes no new requests, and it lets the last one finish, which needs ${p.last} s.`, stop);
    L.life.push({ a: end, b: end + 1, t: 'close', k: 'on' });
    snap(`<b>Only then the code after yield runs.</b> The pool closes at ${end} s, and no request was cut off.`, end, { foot: p.db === 'down' && p.live ? 'One restart that helped nobody' : 'Clean start, clean stop', fk: p.db === 'down' && p.live ? 'bad' : 'good' });
    return fr;
  }
});

/* =====================================================================================================
   Production 1.2  a lost update and three ways to prevent it
   ===================================================================================================== */
PPV.cards('pyrace', {
  title: 'Two buyers, one row',
  sub: 'Choose how many books are left, how many people buy at the same moment, and how the code changes the row. Each step is one message to the database.',
  params: [
    { k: 'stock', label: 'Books left', min: 1, max: 5, v: 1 },
    { k: 'n', label: 'Buyers at the same moment', min: 2, max: 4, v: 2 },
    { k: 'way', label: 'How the code sells', type: 'select', v: 'naive', opts: [['naive', 'read, think, write'], ['lock', 'SELECT ... FOR UPDATE'], ['one', 'one UPDATE with a condition'], ['ver', 'version number and retry']] }
  ],
  tips: [
    { t: 'Everyone reads the same number: books sold that do not exist.', set: { way: 'naive', stock: 1, n: 3 }, play: true },
    { t: 'The lock makes a queue.', set: { way: 'lock', stock: 1, n: 3 }, play: true },
    { t: 'The version number notices the change and tries again.', set: { way: 'ver', stock: 2, n: 2 }, play: true }
  ],
  H: 330,
  frames(p) {
    const N = +p.n, fr = [], B = Array.from({ length: N }, (_, i) => ({ t: `Buyer ${i + 1}`, s: 'starts', k: '' }));
    let stock = +p.stock, ver = 1, sold = 0, lock = 0;
    const first = stock;
    const snap = (say, i, k = 'on', ex = {}) => { fr.push({ say, cols: [
      { h: 'Buyers', w: 1.3, items: B.map((b, j) => ({ ...b, k: j === i ? k : b.k })) },
      { h: 'Row in the table', items: [{ t: `stock = ${stock}`, s: p.way === 'ver' ? `version = ${ver}` : 'id = 1', k: k === 'write' ? 'on' : '', mono: true }, { t: lock ? `locked by buyer ${lock}` : 'no lock', s: 'who may change it', k: lock ? 'wait' : '' }] },
      { h: 'So far', w: 0.8, items: [{ t: `${sold} sold`, s: `of ${first} real books`, k: sold > first ? 'bad' : '' }] }], ...ex }); };
    if (p.way === 'naive') {
      B.forEach((b, i) => { b.v = stock; b.s = `read stock = ${stock}`; snap(`<b>Buyer ${i + 1} reads the stock and gets ${stock}.</b> The number is now a copy in the memory of this request.`, i); });
      B.forEach((b, i) => {
        stock = b.v - 1; sold++; b.s = `wrote ${stock}, sold`; b.k = sold > first ? 'bad' : 'good';
        snap(`<b>Buyer ${i + 1} writes ${b.v} minus 1, which is ${stock}.</b> ${i ? 'It works from its old copy and does not see that somebody else has written in between.' : 'So far this is right.'}`, i, sold > first || i ? 'bad' : 'good');
      });
    } else if (p.way === 'lock') {
      snap(`<b>All ${N} ask for the row with FOR UPDATE.</b> PostgreSQL gives the lock to one of them, and the others wait inside their SELECT.`, -1);
      B.forEach((b, i) => {
        lock = i + 1; b.s = `has the lock, reads ${stock}`; B.slice(i + 1).forEach(x => { x.s = 'waits'; x.k = 'wait'; });
        b.k = ''; snap(`<b>Buyer ${i + 1} gets the lock and reads ${stock}.</b> Nobody else can change the row until this transaction ends.`, i);
        if (stock > 0) { stock--; sold++; b.s = 'committed, sold'; b.k = 'good'; } else { b.s = 'sold out'; b.k = 'dim'; }
        lock = 0; snap(b.k === 'good' ? `<b>Buyer ${i + 1} writes ${stock} and commits.</b> The commit releases the lock, and the next one in the queue may read.` : `<b>Buyer ${i + 1} sees 0 and stops.</b> It read the newest value, so the answer sold out is true.`, i, b.k === 'good' ? 'good' : 'on');
      });
    } else if (p.way === 'one') {
      B.forEach((b, i) => {
        const ok = stock > 0;
        if (ok) { stock--; sold++; }
        b.s = ok ? '1 row changed, sold' : '0 rows changed'; b.k = ok ? 'good' : 'dim';
        snap(ok ? `<b>Buyer ${i + 1} sends UPDATE ... SET stock = stock - 1 WHERE stock >= 1.</b> The database reads and writes in one move, so no copy of the number ever travels.` : `<b>For buyer ${i + 1} the condition is false.</b> No row changes, RETURNING gives nothing back, and the code answers sold out.`, i, ok ? 'good' : 'on');
      });
    } else {
      let open = B.map((_, i) => i), guard = 0;
      while (open.length && guard++ < 8) {
        open.forEach(i => { B[i].v = stock; B[i].ver = ver; B[i].s = `read ${stock}, version ${ver}`; B[i].k = ''; });
        snap(`<b>${open.length > 1 ? `Buyers ${open.map(i => i + 1).join(', ')} read` : `Buyer ${open[0] + 1} reads`} the stock and the version number.</b> Nobody is locked out, and nobody waits.`, -1);
        if (stock < 1) { open.forEach(i => { B[i].s = 'sold out'; B[i].k = 'dim'; }); snap('<b>The stock is 0, so they stop.</b> The value is fresh, and the answer is true.', -1); break; }
        const w = open[0]; stock--; ver++; sold++; B[w].s = 'version matched, sold'; B[w].k = 'good';
        snap(`<b>Buyer ${w + 1} writes WHERE version = ${ver - 1}.</b> The version still fits, so one row changes and the version becomes ${ver}.`, w, 'good');
        open = open.slice(1);
        if (open.length) { open.forEach(i => { B[i].s = `version ${ver - 1} is gone`; B[i].k = 'wait'; }); snap(`<b>The others also ask for version ${ver - 1} and find no row.</b> SQLAlchemy raises StaleDataError, and the code reads again.`, -1); }
      }
    }
    const bad = sold > first || stock !== first - sold;
    snap(bad ? `<b>${sold} people have an order for ${first === 1 ? 'one book' : first + ' books'}, and the table says ${stock}.</b> No error was raised anywhere.` : `<b>${sold} sold, ${stock} left, together ${first}.</b> The numbers agree, whoever was first.`, -1, 'on', { foot: bad ? `Lost update: ${sold} sold, stock ${stock}, started with ${first}` : 'Every book sold once', fk: bad ? 'bad' : 'good' });
    return fr;
  }
});

/* =====================================================================================================
   Production 1.2  requests borrow connections from the pool
   ===================================================================================================== */
PPV.lanes('pypool', {
  title: 'Requests borrow connections',
  sub: 'All requests arrive at second 0 and each needs one connection. Change the pool, the time a request keeps its connection and the patience of the others. Dashed bars wait, blue bars work.',
  params: [
    { k: 'n', label: 'Requests', min: 1, max: 8, v: 6 },
    { k: 'size', label: 'pool_size', min: 1, max: 5, v: 2 },
    { k: 'over', label: 'max_overflow', min: 0, max: 4, v: 1 },
    { k: 'hold', label: 'Seconds with the connection', min: 1, max: 5, v: 2 },
    { k: 'to', label: 'pool_timeout (s)', min: 1, max: 10, v: 5 }
  ],
  tips: [
    { t: 'A slow call while holding the connection.', set: { n: 6, size: 2, over: 0, hold: 5, to: 6 }, play: true },
    { t: 'The same pool, but the connection is given back quickly.', set: { n: 6, size: 2, over: 0, hold: 1, to: 6 }, play: true }
  ],
  H: 420,
  frames(p) {
    const n = +p.n, size = +p.size, cap = size + +p.over, hold = +p.hold, to = +p.to, fr = [];
    const free = Array(cap).fill(0), plan = [];
    for (let i = 0; i < n; i++) { const c = free.indexOf(Math.min(...free)), at = free[c]; if (at >= to && at > 0) plan.push({ fail: to }); else { plan.push({ at, c }); free[c] = at + hold; } }
    const times = [...new Set(plan.map(x => x.fail ?? x.at))].sort((a, b) => a - b);
    const max = Math.max(...plan.map(x => x.fail ?? x.at + hold), 4) + 0.5;
    const view = now => plan.map((x, i) => {
      const bars = [], marks = [], begin = x.fail ?? x.at;
      if (begin > 0) bars.push({ a: 0, b: Math.min(begin, Math.max(now, 0.15)), k: 'wait', t: begin <= now ? 'waits' : '' });
      if (x.fail === undefined && x.at <= now) bars.push({ a: x.at, b: x.at + hold, k: x.c >= size ? 'good' : 'on', t: `connection ${x.c + 1}${x.c >= size ? ', extra' : ''}` });
      if (x.fail !== undefined && x.fail <= now) marks.push({ x: x.fail, t: 'TimeoutError', k: 'bad' });
      return { n: `request ${i + 1}`, bars, marks };
    });
    for (const t of times) {
      const s = plan.filter(x => x.at === t).length, f = plan.filter(x => x.fail === t).length, w = plan.filter(x => (x.fail ?? x.at) > t).length;
      let say = t === 0 ? `<b>${s} ${s === 1 ? 'request gets' : 'requests get'} a connection at once.</b> The pool may open ${size} plus ${p.over} extra, so ${cap} at most.` : s ? `<b>At ${t} s ${s} ${s === 1 ? 'connection comes' : 'connections come'} back and the next ${s === 1 ? 'request takes it' : 'requests take them'}.</b> Nothing new was opened.` : '';
      if (f) say += `${say ? ' ' : ''}<b>At ${t} s ${f} ${f === 1 ? 'request gives' : 'requests give'} up.</b> The wait reached pool_timeout, and SQLAlchemy raises TimeoutError, which the client sees as an error.`;
      if (w) say += ` ${w} still ${w === 1 ? 'waits' : 'wait'}.`;
      fr.push({ say, now: t, max, lanes: view(t) });
    }
    const bad = plan.filter(x => x.fail !== undefined).length, last = Math.max(...plan.filter(x => x.at !== undefined).map(x => x.at + hold));
    fr.push({ say: bad ? `<b>${bad} of ${n} requests failed although the database was never busy.</b> They waited for a connection that somebody else was holding.` : `<b>All ${n} are done after ${last} s.</b> That is ${Math.ceil(n / cap)} ${Math.ceil(n / cap) === 1 ? 'round' : 'rounds'} of at most ${cap} requests, ${hold} s each.`, now: last, max, lanes: view(99), foot: bad ? `${bad} of ${n} failed while waiting` : `${n} requests, ${cap} connections, ${last} s`, fk: bad ? 'bad' : 'good' });
    return fr;
  }
});

/* =====================================================================================================
   Production 1.2  renaming a column while the service keeps running
   ===================================================================================================== */
PPV.cards('pyexpand', {
  title: 'Rename a column while people use it',
  sub: 'The column mail shall be called email. During a deploy the old and the new version of the code run side by side. Pick the short way or the careful way, and a step after which the new code turns out to be broken and is rolled back.',
  params: [
    { k: 'way', label: 'Way', type: 'select', v: 'safe', opts: [['safe', 'careful: add, copy, switch, drop'], ['fast', 'short: rename and deploy']] },
    { k: 'back', label: 'Roll the code back after step (0 = never)', min: 0, max: 5, v: 0 }
  ],
  tips: [
    { t: 'The short way: one version of the code always fails.', set: { way: 'fast', back: 0 }, play: true },
    { t: 'The careful way: both versions work at every step.', set: { way: 'safe', back: 0 }, play: true },
    { t: 'A rollback in the middle of the careful way.', set: { way: 'safe', back: 3 }, play: true }
  ],
  H: 330,
  frames(p) {
    const S = p.way === 'safe' ? [
      ['Migration: ADD COLUMN email', ['mail', 'email (empty)'], 'v1: uses mail', 1, 'not deployed', null, '<b>The new column is added beside the old one.</b> The running code does not know it and does not care.'],
      ['Deploy v2: write both, read mail', ['mail', 'email (new rows)'], 'v1: uses mail', 1, 'v2: writes both', 1, '<b>Version 2 writes to both columns and still reads the old one.</b> Old and new servers can run side by side.'],
      ['Copy the old rows in batches', ['mail', 'email (complete)'], 'v1: gone', null, 'v2: writes both', 1, '<b>A script copies mail into email for the old rows.</b> New rows are already filled by version 2, so nothing is missed.'],
      ['Deploy v3: read and write email', ['mail (stale)', 'email'], 'v2: writes both', 1, 'v3: uses email', 1, '<b>Version 3 uses only the new column.</b> While both run, version 2 keeps email filled, so version 3 sees everything.'],
      ['Migration: DROP COLUMN mail', ['email'], 'v2: gone', null, 'v3: uses email', 1, '<b>When version 2 is gone from every server, the old column is dropped.</b> Nobody reads it any more.']
    ] : [
      ['Migration: RENAME mail TO email', ['email'], 'v1: uses mail', 0, 'not deployed', null, '<b>The rename takes a moment, and the running code breaks at once.</b> Every request that reads mail gets the error that the column does not exist.'],
      ['Deploy v2 to half of the servers', ['email'], 'v1: uses mail', 0, 'v2: uses email', 1, '<b>Half of the servers have the new code and work.</b> The other half still fail, so every second customer sees an error.'],
      ['Deploy v2 to the rest', ['email'], 'v1: gone', null, 'v2: uses email', 1, '<b>All servers run the new code.</b> The errors stop, after as many minutes as the deploy took.']
    ];
    const fr = [], card = (s, ok) => ({ t: s, s: ok === null ? 'not running' : ok ? 'works' : 'fails on every request', k: ok === null ? 'dim' : ok ? 'good' : 'bad' });
    let fails = 0;
    const cols = (i, a, b) => [{ h: 'Step', w: 1.5, items: S.map((x, j) => ({ t: `${j + 1}. ${x[0]}`, k: j === i ? 'on' : j > i ? 'dim' : '' })) },
      { h: 'Table customer', w: 0.9, items: S[i][1].map(t => ({ t, mono: true })) }, { h: 'Code that is running', w: 1.1, items: [a, b] }];
    for (let i = 0; i < S.length; i++) {
      const x = S[i];
      if (x[3] === 0) fails++;
      fr.push({ say: x[6], cols: cols(i, card(x[2], x[3]), card(x[4], x[5])) });
      if (+p.back === i + 1) {
        const prev = p.way === 'safe' ? ['v1', 'v1', 'v1', 'v2', 'v2'][i] : 'v1';
        const ok = p.way === 'safe' && i !== 4, never = i === 0;
        fr.push({ say: never ? '<b>No new code is out yet, so there is nothing to roll back.</b> Only the state of the table matters here.' : ok ? `<b>Version ${prev[1]} comes back and works.</b> The table still has everything that it needs, so the rollback is an ordinary deploy.` : `<b>Version ${prev[1]} comes back and fails.</b> The column it needs is gone. This is why the last step waits until nobody wants to go back.`,
          cols: cols(i, card(`${prev}: rolled back to`, never ? (p.way === 'safe') : ok), card('the newer version', null)), foot: never || ok ? (p.way === 'fast' && never ? 'The old code is broken by the migration' : 'Rolling back is safe here') : 'Rolling back is not possible any more', fk: (never && p.way === 'fast') || (!never && !ok) ? 'bad' : 'good' });
        return fr;
      }
    }
    const f = fr[fr.length - 1];
    f.foot = fails ? 'Errors from the rename until the end of the deploy' : 'No request failed at any step'; f.fk = fails ? 'bad' : 'good';
    return fr;
  }
});

/* =====================================================================================================
   Production 1.3  the order in which pytest builds and removes fixtures
   ===================================================================================================== */
PPV.cards('pyfixture', {
  title: 'When fixtures are built and removed',
  sub: 'The test asks for client, client needs session, and session needs tables. Choose how many tests run, how long the tables live, and which test fails.',
  params: [
    { k: 'n', label: 'Tests', min: 1, max: 4, v: 2 },
    { k: 'scope', label: 'Scope of the fixture tables', type: 'select', v: 'session', opts: [['session', 'session: once for the run'], ['function', 'function: for every test']] },
    { k: 'bad', label: 'Test that fails (0 = none)', min: 0, max: 4, v: 0 }
  ],
  tips: [
    { t: 'The tables are built once and shared.', set: { n: 3, scope: 'session', bad: 0 }, play: true },
    { t: 'Everything is built again for every test.', set: { n: 3, scope: 'function', bad: 0 }, play: true },
    { t: 'A failing test is cleaned up like the others.', set: { n: 2, scope: 'session', bad: 1 }, play: true }
  ],
  H: 330,
  frames(p) {
    const n = +p.n, fr = [], S = { tables: 'dim', session: 'dim', client: 'dim' }, note = { tables: 'not built', session: 'not built', client: 'not built' };
    const T = Array.from({ length: n }, (_, i) => ({ t: `test ${i + 1}`, s: 'waits', k: 'dim' }));
    let builds = 0, undone = 0;
    const snap = (say, hot, ex = {}) => fr.push({ say, cols: [
      { h: 'Fixtures', w: 1.4, items: ['tables', 'session', 'client'].map(f => ({ t: f, s: note[f], k: hot === f ? 'on' : S[f] })) },
      { h: 'Tests', w: 1, items: T.map(x => ({ ...x })) },
      { h: 'Counted', w: 0.9, items: [{ t: `${builds} built`, s: 'code before yield' }, { t: `${undone} removed`, s: 'code after yield' }] }], ...ex });
    const up = (f, why) => { builds++; S[f] = 'good'; note[f] = 'ready'; snap(`<b>${f} is built.</b> ${why}`, f); };
    const down = (f, why) => { undone++; S[f] = 'dim'; note[f] = 'removed'; snap(`<b>${f} is removed.</b> ${why}`, f); };
    for (let i = 0; i < n; i++) {
      if (S.tables === 'dim') up('tables', p.scope === 'session' ? 'Its scope is session, so this happens once, before the first test that needs it.' : 'Its scope is function, so every test pays for new tables.');
      else snap('<b>tables is still there.</b> The next test uses the same one, and nothing is built.', 'tables');
      up('session', 'It opens a connection and begins the transaction of this test.');
      up('client', 'It puts the override in place, so that the app uses this session.');
      const bad = +p.bad === i + 1;
      T[i] = { t: `test ${i + 1}`, s: bad ? 'failed' : 'passed', k: bad ? 'bad' : 'good' };
      snap(bad ? `<b>Test ${i + 1} fails.</b> pytest writes down the error and goes on with the clean up as if nothing had happened.` : `<b>Test ${i + 1} runs and passes.</b> It got everything that it named in its arguments.`, null);
      down('client', 'What was built last is removed first. The override is taken away.');
      down('session', 'The transaction is rolled back, and the connection returns to the pool.');
      if (p.scope === 'function') down('tables', 'The tables are dropped after every single test.');
    }
    if (p.scope === 'session') down('tables', 'The last test is over, so the tables go too.');
    const f = fr[fr.length - 1];
    f.foot = `${n} ${n === 1 ? 'test' : 'tests'}: ${builds} times built, ${undone} times removed`; f.fk = 'good';
    return fr;
  }
});

/* =====================================================================================================
   Production 1.3  dependency_overrides: what is real in a test, and what stays behind
   ===================================================================================================== */
PPV.cards('pyoverride', {
  title: 'Which function does the app really call?',
  sub: 'Test A pays an order. Test B runs next, without a login, and expects 401. Choose the stand-ins that test A puts in place, and whether they are taken away afterwards.',
  params: [
    { k: 'user', label: 'current_user in test A', type: 'select', v: 'fake', opts: [['real', 'the real check, no token sent'], ['fake', 'stand-in: a logged in customer']] },
    { k: 'pay', label: 'Payment service in test A', type: 'select', v: 'ok', opts: [['real', 'the real address'], ['ok', 'stand-in: answers 201'], ['no', 'stand-in: answers 402'], ['slow', 'stand-in: never answers']] },
    { k: 'clear', label: 'Clear the overrides after the test', type: 'check', v: true }
  ],
  tips: [
    { t: 'Both replaced: fast, and no money moves.', set: { user: 'fake', pay: 'ok', clear: true }, play: true },
    { t: 'The card is declined, on command.', set: { user: 'fake', pay: 'no', clear: true }, play: true },
    { t: 'Nothing is cleared: test B is logged in by accident.', set: { user: 'fake', pay: 'ok', clear: false }, play: true }
  ],
  H: 330,
  frames(p) {
    const fr = [], O = {};
    const res = [{ t: 'test A', s: 'pays order 7', k: 'dim' }, { t: 'test B', s: 'no login, wants 401', k: 'dim' }];
    const snap = (say, hot, k = 'on', ex = {}) => fr.push({ say, cols: [
      { h: 'The endpoint asks for', w: 1, items: [{ t: 'current_user', s: 'who is calling', k: hot === 'u' ? k : '' }, { t: 'pay_http', s: 'client of the service', k: hot === 'p' ? k : '' }] },
      { h: 'dependency_overrides', w: 1.2, items: Object.keys(O).length ? Object.entries(O).map(([a, b]) => ({ t: a, s: `replaced: ${b}`, k: 'wait' })) : [{ t: '(empty)', s: 'the real functions run', k: 'dim' }] },
      { h: 'Tests', w: 1, items: res.map(x => ({ ...x })) }], ...ex });
    snap('<b>Before the test the dictionary is empty.</b> FastAPI would call the real functions.', null);
    if (p.user === 'fake') O.current_user = 'a customer';
    if (p.pay !== 'real') O.pay_http = { ok: 'answers 201', no: 'answers 402', slow: 'times out' }[p.pay];
    res[0].k = 'on';
    snap(Object.keys(O).length ? `<b>The fixture of test A writes ${Object.keys(O).length === 1 ? 'one stand-in' : 'two stand-ins'} into the dictionary.</b> The code of the app is not changed.` : '<b>Test A replaces nothing.</b> It runs against the real functions.', null);
    let a;
    if (p.user === 'real') { snap('<b>current_user is not in the dictionary, so the real check runs.</b> There is no token in the request.', 'u', 'bad'); a = [401, 'bad', 'The test never reached the payment code.']; }
    else {
      snap('<b>current_user is found in the dictionary.</b> The stand-in returns a customer, and no token is needed.', 'u', 'good');
      if (p.pay === 'real') { snap('<b>pay_http is not in the dictionary.</b> The test would send a real request over the internet to the payment service.', 'p', 'bad'); a = ['network!', 'bad', 'It is slow, it fails when the service is down, and with a live key it moves money.']; }
      else { snap(`<b>pay_http is found in the dictionary.</b> The stand-in ${{ ok: 'answers 201 at once', no: 'answers 402, as for a declined card', slow: 'raises a timeout at once, without any waiting' }[p.pay]}.`, 'p', 'good'); a = { ok: [200, 'good', 'The normal way works.'], no: [402, 'good', 'The app passed the refusal on.'], slow: [504, 'good', 'The app survived a silent partner.'] }[p.pay]; }
    }
    res[0] = { t: `test A: ${a[0]}`, s: a[1] === 'good' ? 'what the test wants' : 'not what was planned', k: a[1] };
    snap(`<b>Test A ends with ${a[0] === 'network!' ? 'a real network call' : a[0]}.</b> ${a[2]}`, null);
    if (p.clear) { for (const k of Object.keys(O)) delete O[k]; snap('<b>The fixture clears the dictionary.</b> The next test starts with the real functions again.', null); }
    else snap('<b>Nobody clears the dictionary.</b> It belongs to the app object, and that lives as long as the test run.', null);
    const leak = !!O.current_user;
    res[1] = { t: `test B: ${leak ? 200 : 401}`, s: leak ? 'logged in by accident' : 'refused, as it should be', k: leak ? 'bad' : 'good' };
    snap(leak ? '<b>Test B is let in, although it sent no token.</b> The stand-in of test A is still there. Run alone, test B passes, and that makes the mistake hard to find.' : '<b>Test B gets 401 from the real check.</b> This is the test that proves that the door is locked.', 'u', leak ? 'bad' : 'good',
      { foot: leak ? 'A stand-in leaked into the next test' : a[1] === 'good' ? 'Both tests check what they claim to check' : 'Test B is fine, test A needs a stand-in', fk: leak || a[1] !== 'good' ? 'bad' : 'good' });
    return fr;
  }
});

/* =====================================================================================================
   Production 1.3  how long the whole suite takes, with several workers
   ===================================================================================================== */
PPV.lanes('pysuite', {
  title: 'How long does the whole suite take?',
  sub: 'Each worker first makes its own database, which takes 2 s here. Then the tests are shared out. One slow test comes last, on worker 1. The clean up times are close to the measurement above.',
  params: [
    { k: 'n', label: 'Number of tests', min: 100, max: 2000, step: 100, v: 800 },
    { k: 'way', label: 'Clean up for each test', type: 'select', v: '28', opts: [['1', 'rollback, 1 ms'], ['28', 'TRUNCATE, 28 ms'], ['42', 'new tables, 42 ms']] },
    { k: 'body', label: 'The test itself (ms)', min: 5, max: 50, step: 5, v: 10 },
    { k: 'w', label: 'Workers', min: 1, max: 6, v: 1 },
    { k: 'slow', label: 'One slow test (s)', min: 0, max: 10, v: 0 }
  ],
  tips: [
    { t: 'One worker and TRUNCATE.', set: { n: 800, way: '28', body: 10, w: 1, slow: 0 }, play: true },
    { t: 'Rollback instead: nearly as good as four workers.', set: { n: 800, way: '1', body: 10, w: 1, slow: 0 }, play: true },
    { t: 'One slow test decides when everybody can go home.', set: { n: 800, way: '1', body: 10, w: 4, slow: 10 }, play: true }
  ],
  H: 400,
  frames(p) {
    const n = +p.n, w = +p.w, each = (+p.way + +p.body) / 1000, slow = +p.slow, r = x => Math.round(x * 10) / 10, setup = 2;
    const share = Array.from({ length: w }, (_, i) => Math.floor(n / w) + (i < n % w ? 1 : 0)), end = share.map((s, i) => setup + s * each + (i === 0 ? slow : 0));
    const total = Math.max(...end), max = Math.max(4, total * 1.05), fr = [];
    const lanes = now => share.map((s, i) => { const bars = [{ a: 0, b: setup, t: 'db', k: 'wait' }], e = setup + s * each;
      if (now > setup) bars.push({ a: setup, b: Math.min(now, e), t: now >= e ? `${s} tests` : 'tests', k: 'on' });
      if (i === 0 && slow && now > e) bars.push({ a: e, b: Math.min(now, e + slow), t: 'slow test', k: 'bad' });
      return { n: `worker ${i + 1}`, bars }; });
    fr.push({ say: `<b>${w === 1 ? 'The worker makes its' : `Each of the ${w} workers makes its own`} database.</b> ${w === 1 ? 'This is paid once.' : 'They must not share one, or they would empty each other’s tables.'}`, now: setup, max, lanes: lanes(setup) });
    const mid = setup + share[0] * each / 2;
    fr.push({ say: `<b>One test costs ${Math.round(each * 1000)} ms.</b> Of this, ${p.way} ms are clean up and ${p.body} ms are the test itself.`, now: mid, max, lanes: lanes(mid) });
    const plain = setup + share[0] * each;
    fr.push({ say: `<b>After ${r(plain)} s the ordinary tests are done.</b> That is ${setup} s for the database and ${share[0]} times ${Math.round(each * 1000)} ms on the fullest worker.`, now: plain, max, lanes: lanes(plain) });
    if (slow) fr.push({ say: `<b>One worker is busy ${slow} s longer with a single test.</b> ${w > 1 ? 'The others are finished and wait. More workers would not help.' : 'Everything waits for it.'}`, now: total, max, lanes: lanes(total) });
    const f = fr[fr.length - 1]; f.foot = `${n} tests in ${r(total)} s`; f.fk = total <= 15 ? 'good' : 'bad';
    return fr;
  }
});
