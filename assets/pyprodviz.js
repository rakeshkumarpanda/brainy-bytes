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
