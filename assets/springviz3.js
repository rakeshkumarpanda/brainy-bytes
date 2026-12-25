/* ===== Interactive animations for the Spring Boot chapters on tests, settings, clients and caching =====
   Loaded after assets/springviz.js, which also brings the styles (sv-...).
   <div class="viz" data-viz="jtsuite"></div>    how long a set of tests runs: small, slice and whole tests, and the starts of Spring
   <div class="viz" data-viz="jtslice"></div>    which objects a kind of test puts into the container, and whether it can start
   <div class="viz" data-viz="jtactor"></div>    a mock knows the lines it was given: green tests over a broken controller
   <div class="viz" data-viz="jtflush"></div>    a change in memory, the flush, and the rollback at the end of a test
   <div class="viz" data-viz="jtcache"></div>    the wardrobe of started contexts: which test class shares one
   <div class="viz" data-viz="jobind"></div>     text from a setting becomes a number, a time or a size, or stops the start
   <div class="viz" data-viz="joprof"></div>     layers of settings: base, a document for a profile, a file for a profile
   <div class="viz" data-viz="johealth"></div>   liveness and readiness: what the platform does with a sick copy
   <div class="viz" data-viz="jocard"></div>     tags multiply: how many series one counter makes
   <div class="viz" data-viz="jolat"></div>      average, median and p99 of the same requests
   <div class="viz" data-viz="jotrace"></div>    the spans of one request as bars, one after the other or side by side
   <div class="viz" data-viz="jkstat"></div>     status or silence of a partner, the exception, and what the guest gets
   <div class="viz" data-viz="jktime"></div>     threads that wait for a slow partner, with and without a timeout
   <div class="viz" data-viz="jkretry"></div>    attempts, growing pauses and the time they take together
   <div class="viz" data-viz="jkstorm"></div>    retries in several layers multiply
   <div class="viz" data-viz="jkidem"></div>     a payment, a lost answer, and the key that prevents a second booking
   <div class="viz" data-viz="jklimit"></div>    a limit for calls at the same time: wait or be refused
   <div class="viz" data-viz="jkbreak"></div>    circuit breaker: closed, open, half open
   <div class="viz" data-viz="jlhit"></div>      a cache with few places and a lifetime: hits and misses one by one
   <div class="viz" data-viz="jlkey"></div>      what belongs in the key, and who gets the answer of somebody else
   <div class="viz" data-viz="jlrace"></div>     a change, the commit, the eviction and a guest in between
   <div class="viz" data-viz="jlttl"></div>      lifetime against load: the hit rate and the age of the answers
   <div class="viz" data-viz="jlcrowd"></div>    many guests miss the same key at once, with and without sync
   <div class="viz" data-viz="jldown"></div>     the cache is away: timeout, error handler and the load on the table
   The words around each animation (question, rule, takeaway) are in assets/why/java.js.
   Most widgets use stage(): inputs at the top, a build function that returns the steps, a list as the picture. */
(() => {
  const K = VIZ.kit, W = VIZ.widgets, esc = K.esc, $ = K.$;
  const row = (label, inner) => `<div class="vz-row"><span class="jv-lbl">${label}</span>${inner}</div>`;
  const chips = (name, items) => `<div class="sv-chips" data-chips="${name}">${items.map(([k, t, on]) => `<button type="button" class="sv-chip${on ? ' on' : ''}" data-c="${k}" aria-pressed="${on ? 'true' : 'false'}">${t}</button>`).join('')}</div>`;
  const isOn = (b, name, k) => !!$(`[data-chips="${name}"] [data-c="${k}"].on`, b);
  const inp = (k, v, label, w = 90) => `<input class="jv-in" data-in="${k}" value="${esc(String(v))}" aria-label="${label}" style="width:${w}px;max-width:100%">`;
  const sel = (k, label, items, v) => `<select class="sv-sel" data-in="${k}" aria-label="${label}" style="max-width:100%;min-width:0">${items.map(([a, t]) => `<option value="${esc(a)}"${a === v ? ' selected' : ''}>${esc(t)}</option>`).join('')}</select>`;
  const val = (b, k) => $(`[data-in="${k}"]`, b).value.trim();
  const int = (b, k, lo, hi, d) => { const n = Math.round(+val(b, k)); return Number.isFinite(n) && val(b, k) !== '' ? Math.max(lo, Math.min(hi, n)) : d; };
  const li = (cls, head, small) => `<li class="${cls}"><b>${head}</b>${small ? `<small>${small}</small>` : ''}</li>`;
  const many = (n, one, more) => `${num(n)} ${n === 1 ? one : more || one + 's'}`;
  const num = x => x.toLocaleString('en-US');
  const OK = 'var(--ok-line)', HOT = 'var(--hl-line)', NO = 'var(--bad-line)', GAP = 'transparent';
  /* a line with a coloured bar: parts are [width in percent, colour] */
  const bar = (head, parts, small, cls = '') => `<li class="${cls}"><b>${head}</b><span style="display:flex;height:12px;border-radius:6px;overflow:hidden;background:var(--surface);margin:4px 0">${parts.map(([w, c]) => `<span style="width:${Math.max(0, w)}%;background:${c}"></span>`).join('')}</span><small>${small}</small></li>`;
  const secs = ms => ms < 1000 ? Math.round(ms) + ' ms' : ms < 120000 ? +(ms / 1000).toFixed(1) + ' s' : +(ms / 60000).toFixed(1) + ' minutes';
  /* o: title, sub, top (inputs), empty (text before the first step), res (first text of the result), build(b) -> [{rows, m, res, bad}] */
  const stage = (el, o) => {
    const b = K.shell(el, o.title, o.sub);
    b.innerHTML = `${o.top}<ul class="sv-list" data-list></ul>${o.res ? '<p style="margin:6px 0"><span class="jv-res" data-res></span></p>' : ''}<div class="vz-msg" aria-live="polite"></div><div class="vz-p"></div>`;
    let steps = [];
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { rows: '', m: 'Press ▶ Play.' };
      $('[data-list]', b).innerHTML = st.rows || li('dim', o.empty);
      if (o.res) { const r = $('[data-res]', b); r.textContent = st.res || o.res; r.className = 'jv-res' + (st.res ? (st.bad ? ' no' : ' yes') : ''); }
      $('.vz-msg', b).innerHTML = f ? `<b>Step ${f} of ${steps.length}.</b> ${st.m}` : st.m;
    }, o.speed || 1500);
    const go = () => { steps = o.build(b); P.load(steps.length + 1); };
    b.querySelectorAll('[data-chips]').forEach(c => c.addEventListener('click', e => {
      const x = e.target.closest('button'); if (!x) return;
      const on = !x.classList.contains('on'); x.classList.toggle('on', on); x.setAttribute('aria-pressed', on ? 'true' : 'false'); go();
    }));
    b.querySelectorAll('[data-in]').forEach(i => i.addEventListener(i.tagName === 'SELECT' ? 'change' : 'input', go));
    go();
  };

  /* ---------- jtsuite: the time of a whole set of tests ---------- */
  W.jtsuite = el => stage(el, {
    title: 'How long do all tests take', sub: 'Choose how many tests of each kind you have, then press Play. The bars show where the time goes.',
    top: `${row('Tests without Spring', inp('u', 400, 'Tests without Spring', 70))} ${row('Slice tests', inp('s', 80, 'Slice tests', 70))} ${row('Whole tests', inp('w', 20, 'Whole tests', 70))} ${row('Different starts of Spring', inp('c', 4, 'Different starts of Spring', 60))}`,
    empty: 'nothing started yet', res: 'no total yet',
    build: b => {
      const u = int(b, 'u', 0, 100000, 400), s = int(b, 's', 0, 100000, 80), w = int(b, 'w', 0, 100000, 20), c = int(b, 'c', 1, 500, 4), START = 4000, MORE = 1500, U = 3, S = 25, A = 120;
      const boot = START + (c - 1) * MORE, t = [u * U, boot, s * S, w * A], all = t.reduce((x, y) => x + y, 0), old = START + (u + s + w) * A, max = Math.max(all, old);
      const line = (n, ms, x) => bar(n, [[ms / max * 100, OK]], x);
      const L = [line('tests without Spring', t[0], `${num(u)} × ${U} ms = ${secs(t[0])}`), line('starting Spring', t[1], `${secs(START)} for the first start and ${secs(MORE)} for each of the ${c - 1} others = ${secs(t[1])}`), line('slice tests', t[2], `${num(s)} × ${S} ms = ${secs(t[2])}`), line('whole tests', t[3], `${num(w)} × ${A} ms = ${secs(t[3])}`)];
      const all4 = L.join('');
      return [{ rows: L[0], m: `The small tests come first. They need no Spring, so ${num(u)} of them are done in <mark>${secs(t[0])}</mark>.` },
        { rows: L[0] + L[1], m: `Now Spring has to start, ${many(c, 'time')} in all. No test has run in these ${secs(t[1])}. Everybody pays this before the first request.` },
        { rows: L.slice(0, 3).join(''), m: `The slices send requests to one controller or statements to the database. That is a little more work for each test.` },
        { rows: all4, m: `The whole tests go through every layer. Each one costs as much as ${Math.round(A / U)} small ones.`, res: `all together ${secs(all)}` },
        { rows: all4 + bar('the same tests, all of them whole', [[old / max * 100, NO]], `${secs(START)} + ${num(u + s + w)} × ${A} ms = ${secs(old)}`), m: `If each of these tests went through the whole house, it would take ${secs(old)}. ${old > all ? `Your mix needs <mark>${secs(all)}</mark>.` : 'With so few tests the mix makes no difference.'} The times for each kind are assumptions, so measure your own.`, res: `mix ${secs(all)}, all whole ${secs(old)}`, bad: old < all }];
    } });

  /* ---------- jtslice: what a kind of test puts into the container ---------- */
  W.jtslice = el => stage(el, {
    title: 'What does this test put into the container', sub: 'Choose a kind of test and decide whether an actor plays the service. Then press Play.',
    top: `${row('Kind of test', sel('k', 'Kind of test', [['web', '@WebMvcTest(PriceController.class)'], ['data', '@DataJpaTest'], ['all', '@SpringBootTest']], 'web'))} ${row('In the test class', chips('m', [['svc', '@MockitoBean PriceService', 0]]))}`,
    empty: 'the container is empty', res: 'not started yet',
    build: b => {
      const k = val(b, 'k'), mock = isOn(b, 'm', 'svc');
      const T = [['PriceController', 'web', '@RestController'], ['@ExceptionHandler, validation, JSON', 'web', 'the surroundings of the controllers'], ['PriceService', 'none', '@Service'], ['DishRepository', 'data', 'a Spring Data repository'], ['DataSource, Flyway, Hibernate', 'data', 'everything about the table']];
      const why = { web: 'a web slice takes only what belongs to the web', data: 'a data slice takes only what belongs to the table', all: 'the whole application' }[k], rows = [], out = [];
      const need = { PriceController: 'PriceService', PriceService: 'DishRepository' }, there = {};
      const push = (m, res, bad) => out.push({ rows: rows.join(''), m, res, bad });
      push(`The test asks for <mark>${{ web: '@WebMvcTest', data: '@DataJpaTest', all: '@SpringBootTest' }[k]}</mark>. Spring goes through your classes and asks for each one whether it belongs in here. The rule: ${why}.`);
      T.forEach(([n, g, s]) => {
        const act = n === 'PriceService' && mock, on = act || k === 'all' || g === k; there[n] = on;
        rows.push(li(act ? 'on' : on ? 'ok' : 'dim', n, act ? 'played by a mock' : on ? `${s}, is created` : `${s}, stays outside`));
        push(act ? 'The class PriceService itself is not created. An actor from Mockito takes its place in the container.' : on ? `${n} belongs in here and is created.` : `${n} does not belong in here. Nobody creates it.`);
      });
      const miss = Object.entries(need).find(([a, x]) => there[a] && !there[x] && !(a === 'PriceService' && mock));
      push(miss ? `${miss[0]} wants a ${miss[1]} in its constructor, and there is none. <mark>The start fails</mark>. ${miss[1] === 'PriceService' ? 'Switch the actor on.' : ''}` : k === 'data' ? `Everything that was asked for has what it needs. ${mock ? 'The actor stands around without a job, because no controller is here.' : 'The table can be tested without the web.'}` : `Everybody has what he needs, and the test can begin. ${k === 'all' && mock ? 'The repository is started too, although only the actor could have called it.' : ''}`, miss ? 'the start fails' : 'started', !!miss);
      return out;
    } });

  /* ---------- jtactor: a mock knows the lines it was given ---------- */
  W.jtactor = el => stage(el, {
    title: 'An actor who knows his lines', sub: 'Write the line of the actor, the request of the test and the total it expects. Then put a mistake into the controller and see whether the test notices.',
    top: `${row('when(prices.priceOf(', sel('w', 'What the actor listens for', [['exact', '"Idli", 3'], ['any', 'anyString(), anyInt()'], ['idli', '"idli", 3']], 'any') + ' <span class="jv-lbl">)).thenReturn(</span>' + inp('r', 180, 'What the actor returns', 60) + '<span class="jv-lbl">)</span>')} ${row('The test orders Idli, quantity', inp('q', 3, 'Quantity in the test', 50))} ${row('and expects', inp('e', 180, 'Expected total', 60))} ${row('Mistake in the controller', chips('b', [['one', 'always passes 1 as quantity', 1]]))}`,
    empty: 'the stage is dark', res: 'no verdict yet',
    build: b => {
      const w = val(b, 'w'), r = int(b, 'r', 0, 1e6, 180), q = int(b, 'q', 1, 1000, 3), e = int(b, 'e', 0, 1e6, 180), bug = isOn(b, 'b', 'one'), got = bug ? 1 : q;
      const hit = w === 'any' || (w === 'exact' && got === 3), says = hit ? r : 0, green = says === e, line = { exact: '"Idli" and 3', any: 'any dish and any number', idli: '"idli" and 3' }[w];
      const L = [li('on', 'the line of the actor', `for ${line} he says ${r}`), li('ok', 'the request', `{"dish": "Idli", "quantity": ${q}}`), li(bug ? 'bad' : 'ok', 'the controller calls', `prices.priceOf("Idli", ${got})`), li(hit ? 'on' : 'dim', 'the actor answers', hit ? `${says}, as he was told` : '0, because nobody gave him a line for this'), li(green ? 'ok' : 'bad', 'the test compares', `${says} with ${e}, ${green ? 'green' : 'red'}`)];
      const wrong = bug && q !== 1, good = green !== wrong;
      return [{ rows: L[0], m: `Before the play somebody tells the actor his line. For <mark>${line}</mark> he will say ${r}. He does not know why, and he calculates nothing.` },
        { rows: L.slice(0, 2).join(''), m: `The test sends a request with ${q} portions of Idli.` },
        { rows: L.slice(0, 3).join(''), m: bug ? `The controller has a mistake. It passes 1 and not ${q}. ${wrong ? 'A guest would pay for one portion.' : 'With a quantity of 1 nobody can see it.'}` : 'The controller passes on what the guest wrote.' },
        { rows: L.slice(0, 4).join(''), m: hit ? `The call fits the line, so the actor says ${says}.` : 'The call does not fit the line. Mockito does not complain. For an int it returns <mark>0</mark>.' },
        { rows: L.join(''), m: good ? (green ? 'The test is green and the controller is right. The test tells the truth.' : 'The test is red, and there really is a mistake. This is what you want from it.') : green ? '<mark>The test is green over a broken controller.</mark> The actor accepted a number that nobody had ordered. Let him listen for the exact number.' : 'The test is red although the controller is right. The line or the expected total is wrong.', res: `${green ? 'green' : 'red'}, controller ${wrong ? 'broken' : 'right'}`, bad: !good }];
    } });

  /* ---------- jtflush: memory, statements, table ---------- */
  W.jtflush = el => stage(el, {
    title: 'Where is the change right now', sub: 'Choose what the test does, whether it flushes and who does the work. Then press Play and watch the three places: memory, open transaction, table for everybody.',
    top: `${row('The test', sel('a', 'What the test does', [['zero', 'sets the price of Idli to 0'], ['ok', 'sets the price of Idli to 70']], 'zero'))} ${row('In the test', chips('f', [['flush', 'em.flush()', 0], ['http', 'over HTTP, on a real port', 0]]))}`,
    empty: 'Idli costs 60', res: 'no verdict yet',
    build: b => {
      const zero = val(b, 'a') === 'zero', http = isOn(b, 'f', 'http'), flush = isOn(b, 'f', 'flush') || http, p = zero ? 0 : 70;
      const R = (m, t, d, c = ['', '', '']) => li(c[0], 'object in memory', `price ${m}`) + li(c[1], 'open transaction', t) + li(c[2], 'table, as others see it', `price ${d}`), out = [];
      const push = (rows, m, res, bad) => out.push({ rows, m, res, bad });
      push(R(60, 'just begun, no change', 60), http ? 'The test only sends a request. The server works in <mark>its own thread</mark> and begins its own transaction. The one of the test has nothing to do with it.' : 'Before the test method Spring begins a transaction. Everything that follows happens inside it.');
      push(R(p, 'no statement yet', 60, ['on', '', '']), `The setter changes the object. Hibernate has noted nothing down for the database. The price ${p} exists only in memory.`);
      if (!flush) {
        push(R(p, 'ended with a rollback', 60, ['dim', 'dim', 'ok']), `The method ends, and Spring rolls back. For Hibernate there is no reason to send a change that is thrown away. <mark>The database never heard of the price ${p}.</mark>`, zero ? 'green, and nothing was checked' : 'green, table untouched', zero);
        return out;
      }
      if (zero) {
        push(R(0, 'update dish set price = 0, refused', 60, ['', 'bad', '']), `${http ? 'At the end of the request the server commits, and for that it sends the update.' : 'flush() sends the update now.'} The table has a rule, price &gt; 0, and refuses.`, http ? 'the client gets an error' : 'the check of the table was tested', false);
        push(R(0, 'ended with a rollback', 60, ['dim', 'dim', 'ok']), 'The transaction is over, and Idli still costs 60. This is the result that a guest would see too.', http ? 'the client gets an error' : 'the check of the table was tested', false);
        return out;
      }
      push(R(70, 'update dish set price = 70, done', http ? 70 : 60, ['', 'on', http ? 'bad' : '']), http ? 'At the end of the request the server commits. From now on everybody sees 70.' : 'flush() sends the update. Inside this transaction the price is 70, and all others still see 60.');
      push(R(70, http ? 'committed' : 'ended with a rollback', http ? 70 : 60, ['dim', 'dim', http ? 'bad' : 'ok']), http ? 'The test ends. <mark>Nothing is rolled back</mark>, because the commit happened somewhere else. The next test finds a price of 70.' : 'The test ends with a rollback. The next test finds the price of 60 again.', http ? 'the next test finds 70' : 'the table is clean', http);
      return out;
    } });

  /* ---------- jtcache: the wardrobe of started contexts ---------- */
  const GEAR = [['plain', '@SpringBootTest'], ['tables', 'properties = "shop.tables=12"'], ['mock', '@MockitoBean PriceService'], ['mock2', '@MockitoBean DishRepository'], ['prof', '@ActiveProfiles("night")'], ['dirty', '@SpringBootTest @DirtiesContext']];
  W.jtcache = el => stage(el, {
    title: 'Who can share a started Spring', sub: 'Choose the setup of each test class, then press Play. Classes with the same setup share one start.',
    top: ['ATest', 'BTest', 'CTest', 'DTest', 'ETest'].map((n, i) => row(n, sel('t' + i, 'Setup of ' + n, GEAR, ['plain', 'plain', 'tables', 'mock', 'plain'][i]))).join(' ') + row('Places in the wardrobe', inp('m', 32, 'spring.test.context.cache.maxSize', 50)),
    empty: 'the wardrobe is empty', res: 'nothing started yet',
    build: b => {
      const max = int(b, 'm', 1, 100, 32); let box = [], starts = 0; const out = [];
      const show = hot => box.map(x => li(x.k === hot ? 'on' : 'ok', esc(GEAR.find(g => g[0] === x.k)[1]), `one started Spring with up to 10 connections, used by ${x.by.join(', ')}`)).join('');
      ['ATest', 'BTest', 'CTest', 'DTest', 'ETest'].forEach((n, i) => {
        const g = val(b, 't' + i), dirty = g === 'dirty', k = dirty ? 'plain' : g; let x = box.find(y => y.k === k), m;
        if (x) { box = box.filter(y => y !== x); box.push(x); x.by.push(n); m = `${n} asks for the same setup as ${x.by[0]}. It is in the wardrobe already, so <mark>nothing is started</mark>.`; }
        else {
          starts++; x = { k, by: [n] }; let gone = '';
          if (box.length >= max) gone = ` The wardrobe is full, so the start of ${box.shift().by[0]}, which was not used for the longest time, is closed first.`;
          box.push(x); m = `${n} has a setup that is not in the wardrobe. Spring starts for the ${starts}${['th', 'st', 'nd', 'rd'][starts] || 'th'} time.${gone}`;
        }
        const rows = show(k);
        if (dirty) { box = box.filter(y => y !== x); m += ' After the class @DirtiesContext throws this start away.'; }
        out.push({ rows: dirty ? show(k) + li('bad', 'thrown away after ' + n, 'the next class with this setup has to start again') : rows, m, res: `${many(starts, 'start')}, ${box.length} kept open` });
      });
      out.push({ rows: show(''), m: `Five classes needed <mark>${many(starts, 'start')}</mark>. The ${box.length} that are kept can hold up to ${box.length * 10} connections to the database.`, res: `${many(starts, 'start')}, ${box.length} kept open`, bad: starts > 3 });
      return out;
    } });

  /* ---------- jobind: from text to a typed value ---------- */
  W.jobind = el => stage(el, {
    title: 'From a line of text to a value', sub: 'Everything in a settings file is text. Change the names and the values, then press Play and see what the record gets.',
    top: `${row(inp('k1', 'desk.tables', 'First name', 150), inp('v1', '24', 'First value', 70) + ' <span class="jv-lbl">int, 1 to 200, default 10</span>')} ${row(inp('k2', 'desk.stay', 'Second name', 150), inp('v2', '90', 'Second value', 70) + ' <span class="jv-lbl">Duration, default 90m</span>')} ${row(inp('k3', 'DESK_PHOTOLIMIT', 'Third name', 190), inp('v3', '500KB', 'Third value', 70) + ' <span class="jv-lbl">DataSize, default 2MB</span>')}`,
    empty: 'no setting read yet', res: 'not started yet',
    build: b => {
      const same = x => x.toLowerCase().replace(/[-_.]/g, ''), rows = [], out = []; let stop = '';
      const DU = { ns: 1e-6, us: 1e-3, ms: 1, s: 1e3, m: 6e4, h: 36e5, d: 864e5, '': 1 }, SZ = { B: 1, KB: 1024, MB: 1048576, GB: 1073741824, TB: 1099511627776, '': 1 };
      const long = ms => ms < 1000 ? ms + ' ms' : ms < 6e4 ? ms / 1000 + ' s' : +(ms / 6e4).toFixed(1) + ' minutes';
      const F = [['desk.tables', 'tables', '10', v => /^[+-]?\d+$/.test(v) ? (+v < 1 ? ['', 'must be greater than or equal to 1'] : +v > 200 ? ['', 'must be less than or equal to 200'] : [String(+v)]) : ['', 'cannot be turned into an int']],
        ['desk.stay', 'stay', '90m', v => { const m = /^([+-]?\d+)(ns|us|ms|s|m|h|d)?$/i.exec(v), p = /^PT(?=\d)(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$/i.exec(v); return m ? [long(+m[1] * DU[(m[2] || '').toLowerCase()]), '', m[2] ? '' : 'no unit, so Boot takes milliseconds'] : p ? [long((+p[1] || 0) * 36e5 + (+p[2] || 0) * 6e4 + (+p[3] || 0) * 1e3)] : ['', 'is no valid duration']; }],
        ['desk.photo-limit', 'photoLimit', '2MB', v => { const m = /^([+-]?\d+)(B|KB|MB|GB|TB)?$/.exec(v); return m ? [num(+m[1] * SZ[m[2] || '']) + ' bytes'] : ['', 'is no valid data size']; }]];
      const given = [1, 2, 3].map(i => [val(b, 'k' + i), val(b, 'v' + i)]).filter(x => x[0]);
      const push = (m, res, bad) => out.push({ rows: rows.join(''), m, res, bad });
      push('Boot has collected all settings. For the record it asks for three names, one after the other, and ignores dashes, underscores and capital letters when it compares.');
      F.forEach(([full, f, d, conv]) => {
        const hit = given.find(x => same(x[0]) === same(full)), raw = hit ? hit[1] : d, [v, err, warn] = conv(raw);
        rows.push(li(err ? 'bad' : hit ? (warn ? 'on' : 'ok') : 'dim', `${f} = ${err ? '?' : v}`, hit ? `from ${esc(hit[0])}: "${esc(raw)}"${err ? ', ' + err : warn ? ', ' + warn : ''}` : `nobody set it, default ${d}`));
        if (err) stop = stop || `${full}: ${err}`;
        push(!hit ? `Nobody has set <code>${full}</code>, so the default ${d} is used.` : err ? `The text "${esc(raw)}" ${err}. Boot remembers this for the report.` : warn ? `"${esc(raw)}" has no unit. <mark>Boot takes milliseconds</mark> and says nothing.` : `The text "${esc(raw)}" becomes ${v}.`);
      });
      const lost = given.filter(x => !F.some(y => same(y[0]) === same(x[0])));
      if (lost.length) { lost.forEach(x => rows.push(li('dim', esc(x[0]), 'fits no field and is ignored'))); push(`${lost.map(x => `<code>${esc(x[0])}</code>`).join(' and ')} fits no field. <mark>There is no message about it.</mark>`); }
      push(stop ? 'At least one value could not be used, so the application does not start. The report names the setting, the value and where it came from.' : 'The record is complete, and the application starts.', stop ? 'does not start' : 'started', !!stop);
      return out;
    } });

  /* ---------- joprof: which layer wins ---------- */
  W.joprof = el => stage(el, {
    title: 'Which layer decides', sub: 'Fill in the number of tables in each layer or leave it empty. Then choose the active profiles and press Play.',
    top: `${row('spring.profiles.active', sel('p', 'Active profiles', [['', 'none'], ['prod', 'prod'], ['night', 'night'], ['prod,night', 'prod,night'], ['night,prod', 'night,prod'], ['prodd', 'prodd, a typing mistake']], 'night,prod'))} ${row('application.yaml, no condition', inp('b', '24', 'Base', 60))} ${row('application.yaml, on-profile: prod', inp('d', '40', 'Document prod', 60))} ${row('application-prod.yaml', inp('fp', '', 'File prod', 60))} ${row('application-night.yaml', inp('fn', '5', 'File night', 60))} ${row('--desk.tables', inp('c', '', 'Command line', 60))}`,
    empty: 'no layer yet', res: 'desk.tables is open',
    build: b => {
      const act = val(b, 'p').split(',').filter(Boolean), rows = [], out = []; let cur = '', from = 'the default in the record';
      const layer = (name, on, v, why) => {
        const use = on && v !== ''; if (use) { cur = v; from = name; }
        for (let i = 0; i < rows.length; i++) if (use) rows[i][0] = rows[i][0] === 'on' ? '' : rows[i][0];
        rows.push([on ? (use ? 'on' : '') : 'dim', name, on ? (use ? `says ${v}` : 'says nothing about tables') : 'not read']);
        out.push({ rows: rows.map(r => li(...r)).join(''), m: use ? `${why} It says ${v} and <mark>covers what was below</mark>.` : on ? `${why} It says nothing about the tables, so the value from below stays visible.` : why, res: cur ? `desk.tables = ${cur}` : 'desk.tables is open' });
      };
      layer('application.yaml, no condition', true, val(b, 'b'), 'The lowest layer is always there.');
      layer('application.yaml, on-profile: prod', act.includes('prod'), val(b, 'd'), act.includes('prod') ? 'The profile prod is active, so this document counts.' : 'This document asks for prod, and prod is not active. It is skipped.');
      const F = { prod: 'fp', night: 'fn' };
      act.filter(x => F[x]).forEach(x => layer(`application-${x}.yaml`, true, val(b, F[x]), `Files for a profile lie above everything in application.yaml, in the order of the active profiles.`));
      ['prod', 'night'].filter(x => !act.includes(x)).forEach(x => layer(`application-${x}.yaml`, false, '', `The profile ${x} is not active, so its file is not read.`));
      if (act.includes('prodd')) out[out.length - 1].m += ' Nobody knows a profile prodd, and nobody complains.';
      layer('command line', true, val(b, 'c'), 'The command line lies on top of everything.');
      out.push({ rows: rows.map(r => li(...r)).join(''), m: `The desk gets <mark>${cur || '10'} tables</mark>, from ${from}.`, res: `desk.tables = ${cur || '10'}` });
      return out;
    } });

  /* ---------- johealth: what the platform does ---------- */
  W.johealth = el => stage(el, {
    title: 'Two questions to each copy', sub: 'Choose what is wrong and what the two probes look at. Then press Play. Three copies of the service share one database.',
    top: `${row('What happens', sel('w', 'What happens', [['db', 'the database is away for 2 minutes'], ['hang', 'copy 2 hangs and never recovers'], ['start', 'copy 3 is still warming up'], ['ok', 'nothing']], 'db'))} ${row('The database is part of', chips('g', [['live', 'liveness', 1], ['ready', 'readiness', 0]]))}`,
    empty: 'nobody has asked yet', res: 'guests are served',
    build: b => {
      const w = val(b, 'w'), L = isOn(b, 'g', 'live'), R = isOn(b, 'g', 'ready'), db = w === 'db', out = [];
      const live = i => !(db && L) && !(w === 'hang' && i === 2), ready = i => !(db && R) && live(i) && !(w === 'start' && i === 3);
      const show = (f) => [1, 2, 3].map(i => li(...f(i))).join('') + li(db ? 'bad' : 'ok', 'database', db ? 'does not answer' : 'answers');
      const push = (f, m, res, bad) => out.push({ rows: show(f), m, res, bad });
      push(i => ['', `copy ${i}`, 'not asked yet'], { db: 'The database stops answering. The three copies themselves are healthy.', hang: 'Copy 2 has all its threads stuck. It will never answer again by itself.', start: 'Copy 3 was started a moment ago and is still loading.', ok: 'Everything works.' }[w]);
      push(i => [live(i) ? 'ok' : 'bad', `copy ${i}`, `liveness: ${live(i) ? 'UP' : 'DOWN'}`], 'The platform asks each copy the first question: <mark>are you alive, or should I restart you</mark>.');
      const dead = [1, 2, 3].filter(i => !live(i)), un = [1, 2, 3].filter(i => !ready(i) && live(i)), up = [1, 2, 3].filter(ready);
      push(i => [live(i) ? 'ok' : 'bad', `copy ${i}`, live(i) ? 'keeps running' : 'is stopped and started again'], dead.length === 3 ? 'All three say no, so <mark>all three are restarted at the same time</mark>. The database is still away. After the restart they say no again.' : dead.length ? `Copy ${dead[0]} is restarted, and that is the only thing that helps it.` : 'Everybody is alive. Nobody is restarted.', dead.length === 3 ? 'no guest is served' : '', dead.length === 3);
      push(i => [ready(i) ? 'ok' : 'on', `copy ${i}`, `readiness: ${ready(i) ? 'UP' : 'DOWN'}, ${ready(i) ? 'gets requests' : 'gets no requests'}`], `The second question: <mark>may I send you guests</mark>. ${up.length === 3 ? 'All three may.' : up.length ? `Only ${up.length} of 3 get requests. ${w === 'start' ? 'Copy 3 gets its share when it is ready.' : ''}` : 'Nobody gets requests, so each guest gets an error from the platform itself.'}`, up.length ? `${up.length} of 3 copies serve` : 'no guest is served', !up.length);
      push(i => [ready(i) ? 'ok' : live(i) ? 'on' : 'bad', `copy ${i}`, ready(i) ? 'serves' : live(i) ? 'waits' : 'starts again'], db ? (L ? 'When the database comes back, all copies are cold, and all guests arrive at once. <mark>A small trouble became a big one.</mark> Take the database out of liveness.' : R ? 'When the database comes back, the copies are taken in again within seconds, and nobody had to start. But pages that need no database were gone too.' : 'The copies answer as well as they can. The menu from the cache works, an order gets a clear 503.') : w === 'hang' ? 'The other two carried the load in the meantime. This is what the probes are for.' : w === 'start' ? 'No guest met a copy that was not ready.' : 'Both questions cost next to nothing, and most of the time the answer is yes.', up.length ? `${up.length} of 3 copies serve` : 'no guest is served', !up.length);
      return out;
    } });

  /* ---------- jocard: tags multiply ---------- */
  const TAGS = { m: ['method', 3], s: ['status', 6], u: ['uri as a pattern', 25], c: ['copy of the service', 8], g: ['name of the guest', 50000] };
  W.jocard = el => stage(el, {
    title: 'How many rows does one counter make', sub: 'Choose the tags and the number of guests, then press Play. Each combination of values that occurs gets a row of its own, for ever.',
    top: `${row('Tags', chips('t', Object.entries(TAGS).map(([k, v]) => [k, v[0], k === 'm' || k === 's' || k === 'u' ? 1 : 0])))} ${row('Number of guests', inp('n', 50000, 'Number of guests', 80))}`,
    empty: 'one counter, one row', res: '1 row', speed: 1300,
    build: b => {
      const n = int(b, 'n', 1, 1e8, 50000), rows = [], out = [{ rows: li('ok', 'desk.requests', '1 row'), m: 'A counter without tags is one single number. It says how many, and nothing else.', res: '1 row' }]; let t = 1;
      Object.entries(TAGS).filter(([k]) => isOn(b, 't', k)).forEach(([k, [name, v]]) => {
        const x = k === 'g' ? n : v, old = t; t *= x;
        rows.push(li(t > 1e5 ? 'bad' : t > 1e4 ? 'on' : 'ok', name, `${num(x)} different values, ${num(old)} × ${num(x)} = ${num(t)}`));
        out.push({ rows: rows.join(''), m: `The tag <b>${name}</b> has ${num(x)} values. Each row from before is divided into ${num(x)}. ${k === 'g' ? '<mark>This tag grows with your success.</mark>' : ''}`, res: `up to ${num(t)} rows`, bad: t > 1e5 });
      });
      out.push({ rows: rows.join('') || li('ok', 'desk.requests', '1 row'), m: t > 1e5 ? `Up to ${num(t)} rows, each one kept in the memory of your service and sent again every few seconds. <mark>Put the guest into the log and not into a tag.</mark>` : `At most ${num(t)} rows. Not every combination really occurs, so it will be fewer. That is fine.`, res: `up to ${num(t)} rows`, bad: t > 1e5 });
      return out;
    } });

  /* ---------- jolat: average, median, p99 ---------- */
  W.jolat = el => stage(el, {
    title: 'What did the guests feel', sub: 'Write the times of some requests in milliseconds, with commas. Press Play and compare the average with the other numbers.',
    top: row('Times in ms', inp('t', '5, 5, 6, 5, 7, 5, 6, 5, 6, 400', 'Times in milliseconds', 260)),
    empty: 'nothing measured yet', res: 'no number yet',
    build: b => {
      let T = val(b, 't').split(/[,\s]+/).map(Number).filter(x => Number.isFinite(x) && x >= 0).slice(0, 20); if (!T.length) T = [5];
      const S = [...T].sort((x, y) => x - y), n = S.length, avg = T.reduce((x, y) => x + y, 0) / n, at = p => Math.min(n, Math.max(1, Math.ceil(p * n))), p50 = S[at(.5) - 1], p99 = S[at(.99) - 1], max = S[n - 1] || 1, f = x => +x.toFixed(1);
      const L = (A, hot) => A.map((x, i) => bar(`${i + 1}`, [[x / max * 100, hot === i ? HOT : OK]], `${x} ms`)).join(''), near = T.filter(x => Math.abs(x - avg) <= avg * .3).length;
      return [{ rows: L(T, -1), m: `${n} requests in the order in which they came.` },
        { rows: L(T, -1), m: `The average is the sum divided by ${n}: <mark>${f(avg)} ms</mark>. ${near ? `${many(near, 'request')} really took about that long.` : 'Not a single request took about that long.'}`, res: `average ${f(avg)} ms` },
        { rows: L(S, -1), m: 'Now sort them, the fastest first.', res: `average ${f(avg)} ms` },
        { rows: L(S, at(.5) - 1), m: `The median, p50, is the value in the middle, place ${at(.5)}. Half of the guests waited ${p50} ms or less.`, res: `p50 ${p50} ms, average ${f(avg)} ms` },
        { rows: L(S, at(.99) - 1), m: `For p99 go to place 0.99 × ${n}, rounded up, which is place ${at(.99)}. 99 of 100 guests waited ${p99} ms or less. <mark>The slow ones become visible here.</mark>`, res: `p50 ${p50} ms, p99 ${p99} ms, average ${f(avg)} ms`, bad: p99 > 5 * p50 }];
    } });

  /* ---------- jotrace: one request as bars ---------- */
  W.jotrace = el => stage(el, {
    title: 'Where did the time go', sub: 'An order asks three services. Set the times, and decide whether they are asked one after the other. Each bar is a span.',
    top: `${row('kitchen, ms', inp('a', 120, 'Kitchen', 60))} ${row('payment, ms', inp('c', 300, 'Payment', 60))} ${row('guest card, ms', inp('d', 80, 'Guest card', 60))} ${row('own work of the desk, ms', inp('o', 20, 'Own work', 60))} ${row('Way of asking', chips('p', [['par', 'all three at the same time', 0]]))}`,
    empty: 'no span yet', res: 'no trace yet',
    build: b => {
      const A = [['kitchen', int(b, 'a', 0, 1e5, 120)], ['payment', int(b, 'c', 0, 1e5, 300)], ['guest card', int(b, 'd', 0, 1e5, 80)]], own = int(b, 'o', 0, 1e5, 20), par = isOn(b, 'p', 'par');
      const inner = par ? Math.max(...A.map(x => x[1])) : A.reduce((s, x) => s + x[1], 0), all = Math.max(1, own + inner), pc = x => x / all * 100, half = own / 2, slow = A.reduce((x, y) => y[1] > x[1] ? y : x);
      const top = bar('POST /orders, at the desk', [[100, OK]], `0 to ${all} ms, no parent`); let at = half; const rows = [top], out = [{ rows: top, m: `The first span covers the whole request, ${all} ms. It has no parent. If you only measured this, you would know that it is slow and not why.` }];
      A.forEach(([n, d]) => { rows.push(bar(`call to ${n}`, [[pc(at), GAP], [pc(d), n === slow[0] ? HOT : OK]], `${at} to ${at + d} ms, parent: POST /orders`)); out.push({ rows: rows.join(''), m: `The desk calls the ${n} and sends the number of the trace along. The new span begins at ${at} ms and takes ${d} ms.` }); if (!par) at += d; });
      out.push({ rows: rows.join(''), m: `The longest part is <mark>${slow[0]} with ${slow[1]} ms</mark>, ${Math.round(slow[1] / all * 100)} percent of the whole. ${par ? 'The bars lie over each other, so only the longest one counts.' : `The bars form stairs, so each one waits for the one before. Side by side it would take ${own + Math.max(...A.map(x => x[1]))} ms.`}`, res: `${all} ms, of which ${slow[0]} ${slow[1]} ms` });
      return out;
    } });

  /* ---------- jkstat: from the supplier's answer to what the guest gets ---------- */
  W.jkstat = el => stage(el, {
    title: 'What does the guest get', sub: 'Choose what the supplier does, and which exceptions your client translates. Then press Play.',
    top: `${row('The supplier', sel('s', 'The supplier', [['200', 'answers 200 with a stock'], ['404', 'answers 404, unknown dish'], ['400', 'answers 400, your request is wrong'], ['503', 'answers 503, busy'], ['none', 'gives no answer in time']], '404'))} ${row('The client catches', chips('c', [['nf', '404', 0], ['away', '5xx and no answer', 0]]))}`,
    empty: 'no request yet', res: 'nobody has answered yet',
    build: b => {
      const s = val(b, 's'), nf = isOn(b, 'c', 'nf'), aw = isOn(b, 'c', 'away'), rows = [], out = [];
      const ex = { 404: 'HttpClientErrorException.NotFound', 400: 'HttpClientErrorException.BadRequest', 503: 'HttpServerErrorException.ServiceUnavailable', none: 'ResourceAccessException' }[s];
      const push = (l, m, res, bad) => { rows.push(l); out.push({ rows: rows.join(''), m, res, bad }); };
      push(li('ok', 'your client asks', 'GET /supplier/stock/...'), 'The request leaves your service. From here on the result is not in your hands.');
      push(li(s === '200' ? 'ok' : 'bad', 'the supplier', s === 'none' ? 'silence' : `status ${s}`), s === 'none' ? 'No status comes back at all. The connection was refused, or the time ran out.' : `A status comes back: <mark>${s}</mark>.`);
      if (s === '200') { push(li('ok', 'retrieve and body', 'JSON becomes a record'), 'Everything up to 399 counts as success. The JSON is read into the record.'); push(li('ok', 'the guest', '200'), 'The guest sees the stock.', 'the guest gets 200'); return out; }
      push(li('on', 'retrieve and body', `throws ${ex}`), `RestClient turns this into the exception <mark>${ex}</mark>. If you do nothing, it flies through your whole program.`);
      const hit = s === '404' ? nf : s === '400' ? false : aw;
      push(li(hit ? 'ok' : 'bad', 'your client class', hit ? (s === '404' ? 'returns an empty Optional' : 'throws SupplierAway') : 'does not catch it'), hit ? 'Your class translates it into a word of your own program.' : s === '400' ? 'Nobody translates a 400, and that is right. It means that your own code asks wrongly, and a person has to repair it.' : 'Nobody translates it. For Spring MVC it is an unknown exception.');
      const g = hit ? (s === '404' ? 404 : 502) : 500;
      push(li(g === 500 ? 'bad' : 'ok', 'the guest', String(g)), g === 404 ? 'The guest learns that this dish does not exist. That is true and useful.' : g === 502 ? 'The guest learns that somebody behind us is away. A client may try again later.' : `The guest gets 500, which says that <mark>your program is broken</mark>. ${s === '400' ? 'This time that is the truth.' : 'It is not, so switch on the translation and compare.'}`, `the guest gets ${g}`, g === 500);
      return out;
    } });

  /* ---------- jktime: threads fill up behind a slow partner ---------- */
  W.jktime = el => stage(el, {
    title: 'When are all threads waiting', sub: 'Guests arrive evenly. Some need the supplier, who has become slow. Change the timeout and press Play.',
    top: `${row('Threads', inp('n', 200, 'Threads', 70))} ${row('Requests a second that need the supplier', inp('r', 40, 'Requests a second', 60))} ${row('The supplier needs, seconds', inp('d', 60, 'Seconds of the supplier', 60))} ${row('Timeout in seconds, 0 for none', inp('t', 0, 'Timeout in seconds', 60))}`,
    empty: 'all threads are free', res: 'nobody waits yet', speed: 1300,
    build: b => {
      const n = int(b, 'n', 1, 100000, 200), r = int(b, 'r', 1, 100000, 40), d = int(b, 'd', 1, 3600, 60), t0 = Math.max(0, Math.min(3600, +val(b, 't') || 0)), hold = t0 ? Math.min(t0, d) : d, need = r * hold, full = need >= n, at = n / r, out = [], rows = [];
      const end = full ? at : hold, show = x => +x.toFixed(1);
      const pic = (s) => { const w = Math.min(n, Math.round(r * Math.min(s, hold))); return [bar(`after ${show(s)} s`, [[w / n * 100, w >= n ? NO : HOT]], `${num(w)} of ${num(n)} threads wait for the supplier`), w]; };
      [0.25, 0.5, 0.75, 1].forEach((f, i) => { const [x, w] = pic(end * f); rows.push(x); out.push({ rows: rows.join(''), m: i === 0 ? `Each second ${num(r)} more threads begin to wait, and each one waits <mark>${show(hold)} s</mark>${t0 && t0 < d ? ', then the timeout sets it free' : ''}.` : i < 3 ? `${num(w)} threads do nothing but wait. They cost no processor time, so the machine looks idle.` : full ? `After <mark>${show(at)} seconds</mark> the last thread is taken. From now on the menu, the health check and everything else wait as well, although they do not need the supplier.` : `The first ones are free again. From now on as many leave as arrive, and the number stays near <mark>${num(Math.round(need))}</mark>.`, res: full && i === 3 ? 'nobody is served any more' : `${num(w)} threads wait`, bad: full && i === 3 }); });
      out.push({ rows: rows.join(''), m: `The rule behind it: threads in use = requests a second × seconds each one waits = ${num(r)} × ${show(hold)} = ${num(Math.round(need))}. ${full ? `You have ${num(n)}. With a timeout below ${show(n / r)} seconds the house would stay open.` : `You have ${num(n)}, so ${num(n - Math.round(need))} remain for the others.`}`, res: full ? 'nobody is served any more' : 'the other pages work', bad: full });
      return out;
    } });

  /* ---------- jkretry: attempts and pauses ---------- */
  W.jkretry = el => stage(el, {
    title: 'How long do the attempts take', sub: 'Set the values of @Retryable and how many calls fail before one works. Then press Play.',
    top: `${row('maxRetries', inp('m', 3, 'maxRetries', 50))} ${row('delay, ms', inp('d', 100, 'delay', 70))} ${row('multiplier', inp('x', 2, 'multiplier', 50))} ${row('maxDelay, ms', inp('c', 1000, 'maxDelay', 70))} ${row('Calls that fail first', inp('f', 2, 'Calls that fail first', 50))} ${row('One call takes, ms', inp('t', 50, 'One call takes', 60))}`,
    empty: 'no call yet', res: 'not started yet', speed: 1300,
    build: b => {
      const m = int(b, 'm', 0, 12, 3), d = int(b, 'd', 0, 60000, 100), x = Math.max(1, Math.min(10, +val(b, 'x') || 1)), c = int(b, 'c', 1, 600000, 1000), f = int(b, 'f', 0, 50, 2), t = int(b, 't', 1, 60000, 50), ev = []; let at = 0, p = d;
      for (let i = 0; i <= m; i++) { const ok = i >= f; ev.push({ i, at, ok, wait: 0 }); at += t; if (ok || i === m) break; ev[i].wait = Math.min(p, c); at += ev[i].wait; p = p * x; }
      const rows = [], out = [];
      ev.forEach(e => { rows.push(bar(e.i ? `retry ${e.i}` : 'first call', [[e.at / at * 100, GAP], [Math.max(1, t / at * 100), e.ok ? OK : NO], [e.wait / at * 100, 'var(--hl)']], `begins at ${num(Math.round(e.at))} ms, ${e.ok ? 'works' : 'fails'}${e.wait ? `, then a pause of ${num(Math.round(e.wait))} ms` : ''}`));
        out.push({ rows: rows.join(''), m: e.ok ? `This call works. Nobody outside notices that ${many(e.i, 'call')} failed before.` : e.wait ? `It fails. Spring waits ${num(Math.round(e.wait))} ms. ${e.wait === c && e.i ? 'The pause has reached maxDelay and stays there.' : 'The next pause will be longer by the multiplier.'}` : `It fails, and no retry is left. <mark>The exception of this last call goes to the caller.</mark>` }); });
      const last = ev[ev.length - 1];
      out.push({ rows: rows.join(''), m: `${many(ev.length, 'call')} in ${num(Math.round(at))} ms. ${last.ok ? 'The guest waited a little and got an answer.' : `In the worst case this is what a guest waits before the error comes. If each call ran into a timeout of 2 seconds, it would be ${secs(ev.length * 2000 + at - ev.length * t)}.`} Jitter would move each pause a little at random, so that many clients do not come back at the same moment.`, res: `${last.ok ? 'answered' : 'failed'} after ${num(Math.round(at))} ms`, bad: !last.ok });
      return out;
    } });

  /* ---------- jkstorm: retries multiply through the layers ---------- */
  W.jkstorm = el => stage(el, {
    title: 'One click, how many calls at the bottom', sub: 'Several services stand in a row, and the last one asks a database that is down. Choose who repeats.',
    top: `${row('Calls that each layer makes at most', inp('a', 3, 'Calls each', 50))} ${row('Layers above the database', inp('l', 4, 'Layers', 50))} ${row('Who repeats', chips('o', [['one', 'only the first layer', 0]]))}`,
    empty: 'the guest has not clicked yet', res: '1 click', speed: 1200,
    build: b => {
      const a = int(b, 'a', 1, 20, 3), l = int(b, 'l', 1, 8, 4), one = isOn(b, 'o', 'one'), rows = [], out = []; let n = 1; const total = one ? a : a ** l;
      for (let i = 1; i <= l; i++) { const k = one && i > 1 ? 1 : a, old = n; n *= k; rows.push(bar(`service ${i}`, [[Math.max(1, n / total * 100), n > 20 ? NO : OK]], `gets ${num(old)}, makes ${num(old)} × ${k} = ${num(n)} calls`)); out.push({ rows: rows.join(''), m: k === 1 ? `Service ${i} passes the error on and does not try again.` : `Service ${i} tries each of its ${many(old, 'request')} up to ${k} times. It knows nothing about the others.`, res: `${num(n)} calls`, bad: n > 20 }); }
      out.push({ rows: rows.join('') + li(total > 20 ? 'bad' : 'ok', 'the database', `${num(total)} calls for a single click`), m: total > 20 ? `<mark>${num(total)} calls</mark> reach a database that was already in trouble. It has no chance to recover. Let only one layer repeat and compare.` : `${many(total, 'call')} for one click. A sick database can live with that.`, res: `${num(total)} calls for one click`, bad: total > 20 });
      return out;
    } });

  /* ---------- jkidem: what was lost, the request or the answer ---------- */
  W.jkidem = el => stage(el, {
    title: 'Was the money booked', sub: 'The shop sends a payment and hears nothing. Choose what was lost, and whether the shop repeats with a key.',
    top: `${row('Lost was', sel('w', 'What was lost', [['ans', 'the answer of the bank'], ['req', 'the request to the bank']], 'ans'))} ${row('The shop', chips('o', [['rep', 'tries again', 1], ['key', 'sends an Idempotency-Key', 0]]))}`,
    empty: 'no payment yet', res: '0 bookings',
    build: b => {
      const w = val(b, 'w'), rep = isOn(b, 'o', 'rep'), key = isOn(b, 'o', 'key'), rows = [], out = []; let n = 0;
      const push = (l, m, bad) => { rows.push(l); out.push({ rows: rows.join(''), m, res: many(n, 'booking'), bad: bad || n > 1 }); };
      push(li('', 'the shop', `POST /payments, 300 rupees${key ? ', key 7f3a' : ''}`), `The shop sends the payment. ${key ? 'It made a key for this order and wrote it down.' : 'The request says how much, and not which order.'}`);
      if (w === 'ans') { n++; push(li('ok', 'the bank', `books 300 rupees${key ? ' and notes key 7f3a with the receipt' : ''}`), 'The bank does its work. Then the line breaks, and the receipt never arrives.'); } else push(li('dim', 'the bank', 'never sees the request'), 'The line broke on the way there. The bank knows nothing.');
      push(li('bad', 'the shop', 'timeout after 500 ms'), 'The shop sees a timeout. <mark>It looks exactly the same in both cases.</mark>');
      if (!rep) { push(li(n ? 'bad' : 'on', 'the shop', 'gives up and reports an error'), n ? 'The guest reads that the payment failed, and his money is gone. Not trying again is not safe either.' : 'Nothing was booked and nothing was sold. The guest has to begin again.', true); return out; }
      push(li('', 'the shop', `the same request again${key ? ', with the same key 7f3a' : ''}`), 'The shop tries again.');
      if (key && n) push(li('ok', 'the bank', 'knows key 7f3a, returns the old receipt'), 'The bank finds the key in its notes. It books nothing and sends the first receipt once more.');
      else { n++; push(li(n > 1 ? 'bad' : 'ok', 'the bank', 'books 300 rupees'), n > 1 ? '<mark>The bank books a second time.</mark> For the bank these are two orders over the same amount, and nothing says otherwise.' : 'The bank sees the payment for the first time and books it. Here the repetition was right.'); }
      push(li(n === 1 ? 'ok' : 'bad', 'the guest', `paid ${n * 300} rupees`), n === 1 ? (key ? 'Paid once. With a key this is so in both cases, and the shop does not need to know which one it was.' : 'Paid once, by luck. Now let the answer be lost instead.') : 'He paid twice for one order. Switch on the key and play it again.');
      return out;
    } });

  /* ---------- jklimit: a door for a few ---------- */
  W.jklimit = el => stage(el, {
    title: 'How many may go in at once', sub: 'Many calls arrive in the same moment. Set the limit and choose what happens to the rest.',
    top: `${row('Calls at once', inp('n', 12, 'Calls', 60))} ${row('@ConcurrencyLimit', inp('l', 3, 'Limit', 60))} ${row('One call takes, ms', inp('t', 200, 'Time of a call', 60))} ${row('If it is full', sel('p', 'If it is full', [['block', 'BLOCK, wait at the door'], ['reject', 'REJECT, send away']], 'block'))}`,
    empty: 'the door is still closed', res: 'nobody inside', speed: 1200,
    build: b => {
      const n = int(b, 'n', 1, 100000, 12), l = int(b, 'l', 1, 100000, 3), t = int(b, 't', 1, 60000, 200), rej = val(b, 'p') === 'reject', g = Math.ceil(n / l), rows = [], out = [];
      if (rej) {
        const a = Math.min(n, l); rows.push(bar('inside', [[100, OK]], `${num(a)} calls, done after ${secs(t)}`)); out.push({ rows: rows.join(''), m: `${num(a)} find room and begin.` });
        if (n > a) { rows.push(li('bad', 'sent away', `${num(n - a)} calls get an InvocationRejectedException at once`)); out.push({ rows: rows.join(''), m: `The other ${num(n - a)} get their answer immediately, and it is no. You can turn it into 503 or a simpler page.` }); }
        out.push({ rows: rows.join(''), m: `After ${secs(t)} everybody knows where he stands. ${n > a ? `The price is that <mark>${num(n - a)} of ${num(n)}</mark> got nothing.` : 'Nobody was refused.'}`, res: `${num(a)} served, ${num(n - a)} refused`, bad: n > a }); return out;
      }
      const m = Math.min(g, 6);
      for (let i = 0; i < m; i++) { const last = i === m - 1 && g > 6, k = last ? g - 1 : i, c = Math.min(l, n - k * l); rows.push(bar(last ? `group ${num(g)}, the last one` : `group ${i + 1}`, [[k / g * 100, 'var(--hl)'], [100 / g, OK]], `${many(c, 'call')}, ${k ? `waited ${secs(k * t)}, ` : ''}done after ${secs((k + 1) * t)}`)); out.push({ rows: rows.join(''), m: k === 0 ? `${num(c)} go in. ${n > l ? `The other ${num(n - l)} wait at the door, each one on its thread.` : 'Nobody has to wait.'}` : last ? 'And so on, until the last group is in.' : `As soon as places are free, the next ${num(c)} go in.` }); }
      out.push({ rows: rows.join(''), m: `Everybody was served, never more than ${num(l)} at once. The last one waited ${secs((g - 1) * t)}. ${g > 10 ? '<mark>At some length a queue is worse than a no.</mark> Most of these guests have left by then.' : ''}`, res: `all done after ${secs(g * t)}`, bad: g > 10 });
      return out;
    } });

  /* ---------- jkbreak: the three states of a circuit breaker ---------- */
  W.jkbreak = el => stage(el, {
    title: 'Is the fuse open', sub: 'One call a second. Write what the supplier would do each time: o for an answer, x for an error. Then press Play.',
    top: `${row('The supplier', inp('s', 'ooxxxxxoooo', 'Results, o or x', 170))} ${row('Look at the last', inp('w', 4, 'Window', 45))} ${row('Open from, percent', inp('p', 50, 'Threshold', 50))} ${row('Stay open, seconds', inp('t', 3, 'Seconds open', 45))}`,
    empty: 'closed, all calls go through', res: 'closed', speed: 1100,
    build: b => {
      const s = (val(b, 's').toLowerCase().match(/[ox]/g) || ['o']).slice(0, 20), w = int(b, 'w', 1, 20, 4), p = int(b, 'p', 1, 100, 50), t = int(b, 't', 1, 60, 3), rows = [], out = []; let st = 'closed', win = [], since = 0, asked = 0;
      s.forEach((r, i) => {
        let m = '', cls = r === 'o' ? 'ok' : 'bad', txt = '';
        if (st === 'open' && i - since >= t) { st = 'half open'; }
        if (st === 'open') { cls = 'dim'; txt = 'not asked, the substitute answers'; m = `The fuse is open. The call does not leave the house. The guest gets the substitute at once${r === 'o' ? ', although the supplier is well again. Nobody knows it yet' : ', and the supplier is left in peace'}.`; }
        else if (st === 'half open') { asked++; txt = `half open, one call to see: ${r === 'o' ? 'answer' : 'error'}`; if (r === 'o') { st = 'closed'; win = []; m = 'The pause is over. One call may go through, and it works. <mark>The fuse closes.</mark>'; } else { st = 'open'; since = i; m = 'The pause is over. One call may go through, and it fails. The fuse opens again for the same time.'; } }
        else { asked++; win.push(r); if (win.length > w) win.shift(); const bad = win.filter(x => x === 'x').length, pc = Math.round(bad / win.length * 100); txt = `${r === 'o' ? 'answer' : 'error'}, ${bad} of the last ${win.length} failed`; m = win.length < w ? `${r === 'o' ? 'An answer.' : 'An error.'} Only ${win.length} of ${w} calls are known, so nothing is decided yet.` : `${bad} of the last ${w} failed, ${pc} percent.${pc < p ? ' The fuse stays closed.' : ''}`; if (win.length >= w && pc >= p) { st = 'open'; since = i; m += ' <mark>The fuse opens.</mark>'; } }
        rows.push(li(cls, `call ${i + 1}`, txt)); out.push({ rows: rows.slice(-8).join(''), m, res: st, bad: st === 'open' });
      });
      out.push({ rows: rows.slice(-8).join(''), m: `Of ${s.length} calls ${asked} reached the supplier and ${s.length - asked} were answered by the substitute.${rows.length > 8 ? ' The list shows the last eight.' : ''}`, res: `${st}, ${s.length - asked} calls saved`, bad: st === 'open' });
      return out;
    } });

  /* ---------- jlhit: which question is answered from memory ---------- */
  W.jlhit = el => stage(el, {
    title: 'Which guests get a quick answer', sub: 'Write what the guests ask for, one a second, and set the size and the lifetime of the cache. Then press Play.',
    top: `${row('Questions', inp('q', 'Idli Idli Vada Idli Dosa Vada Idli', 'Questions, with blanks', 310))} ${row('Places', inp('n', 2, 'Places', 50))} ${row('Lifetime, seconds', inp('t', 5, 'Lifetime in seconds', 50))} ${row('Working it out takes, ms', inp('w', 500, 'Work in milliseconds', 60))}`,
    empty: 'the cache is empty', res: 'no question yet', speed: 1300,
    build: b => {
      const q = (val(b, 'q').match(/[A-Za-z]+/g) || ['Idli']).slice(0, 20), n = int(b, 'n', 1, 20, 2), t = int(b, 't', 1, 3600, 5), w = int(b, 'w', 1, 60000, 500), out = []; let c = [], hits = 0;
      q.forEach((d, i) => {
        const gone = c.filter(e => i - e.at >= t).map(e => e.d); c = c.filter(e => i - e.at < t);
        const e = c.find(x => x.d === d); let m = gone.length ? `The entry for ${gone.join(' and ')} has reached its lifetime and is gone. ` : '';
        if (e) { hits++; e.used = i; m += `<mark>${esc(d)}</mark> is in the cache. The method does not run, and the guest gets the answer at once.`; }
        else { m += `${esc(d)} is not in the cache. The method runs for ${secs(w)}, and the result is stored.`; if (c.length >= n) { const o = c.reduce((x, y) => y.used < x.used ? y : x); c = c.filter(x => x !== o); m += ` There is no place left, so ${esc(o.d)}, which nobody has asked for the longest time, has to go.`; } c.push({ d, at: i, used: i }); }
        out.push({ rows: c.map(x => li(x.d === d ? 'on' : 'ok', esc(x.d), `stored at second ${x.at + 1}, gone at second ${x.at + t + 1}`)).join(''), m: `Second ${i + 1}. ${m}`, res: `${hits} of ${i + 1} from the cache` });
      });
      const miss = q.length - hits; out.push({ rows: out[out.length - 1].rows, m: `${hits} hits and ${miss} misses. The method worked for ${secs(miss * w)} instead of ${secs(q.length * w)}. ${hits === 0 ? '<mark>This cache only costs memory.</mark> Give it more places or a longer lifetime.' : ''} Caffeine chooses more cleverly whom to throw out, but the idea is this one.`, res: `hit rate ${Math.round(hits / q.length * 100)} percent`, bad: !hits });
      return out;
    } });

  /* ---------- jlkey: what is in the key and what is not ---------- */
  W.jlkey = el => stage(el, {
    title: 'Whose answer do you get', sub: 'The answer depends on the dish, on the guest and on the language. Choose what goes into the key. Then press Play.',
    top: row('In the key', chips('k', [['d', 'dish', 1], ['g', 'guest', 0], ['l', 'language', 0]])),
    empty: 'nothing stored', res: 'nobody has asked yet', speed: 1500,
    build: b => {
      const on = k => isOn(b, 'k', k), Q = [['Asha', 'Idli', 'en'], ['Ravi', 'Idli', 'en'], ['Asha', 'Vada', 'en'], ['Asha', 'Idli', 'de'], ['Asha', 'Idli', 'en']], c = new Map(), rows = [], out = []; let bad = 0, hits = 0;
      Q.forEach(([g, d, l]) => {
        const key = [on('d') && d, on('g') && g, on('l') && l].filter(Boolean).join(', ') || 'the same for all', truth = `${d} for ${g}, ${l}`, had = c.get(key), ans = had || truth, ok = ans === truth; if (had) hits++; else c.set(key, truth); if (!ok) bad++;
        rows.push(li(ok ? 'ok' : 'bad', `${g} asks for ${d}, ${l}`, `key (${key}), gets: ${ans}`));
        out.push({ rows: rows.join(''), m: !had ? `The key (${key}) is new. The method runs, and the answer <i>${truth}</i> is stored under it.` : ok ? `The key (${key}) is known, and the stored answer is right.` : `The key (${key}) is known. The guest gets <mark>${ans}</mark>, and that belongs to somebody else.`, res: `${bad} wrong answers`, bad: bad > 0 });
      });
      out.push({ rows: rows.join(''), m: bad ? `${bad} of 5 answers were wrong. No exception was thrown, and no log line was written. Whatever changes the answer has to be in the key.` : `All answers are right. ${hits} of 5 came from the cache. ${on('g') && on('l') ? 'The more there is in the key, the fewer guests can share an answer. If each guest asks only once, such a cache is of no use.' : ''}`, res: bad ? `${bad} wrong answers` : 'all answers right', bad: bad > 0 });
      return out;
    } });

  /* ---------- jlrace: a change and a reader at the same time ---------- */
  W.jlrace = el => stage(el, {
    title: 'A change and a guest at the same moment', sub: 'The price goes from 80 to 90. Choose when the entry is thrown away, and when a guest looks. Then press Play.',
    top: `${row('The entry is thrown away', sel('e', 'When the entry is thrown away', [['pre', 'before the commit'], ['post', 'after the commit'], ['no', 'never']], 'pre'))} ${row('A guest', sel('g', 'When a guest looks', [['mid', 'looks between the two'], ['late', 'read the table before, stores it afterwards'], ['aft', 'looks when all is over']], 'mid'))} ${row('Lifetime, minutes', inp('t', 10, 'Lifetime in minutes', 50))}`,
    empty: 'cache 80, table 80', res: 'the guest has not looked yet',
    build: b => {
      const e = val(b, 'e'), g = val(b, 'g'), t = int(b, 't', 1, 100000, 10), out = []; let cache = 80, table = 80, note = 80;
      const push = m => out.push({ rows: li(cache === null ? 'dim' : cache === table ? 'ok' : 'bad', 'cache', cache === null ? 'no entry' : `Idli ${cache}`) + li('', 'table', `Idli ${table}, as others see it`), m });
      const look = () => { if (cache === null) { cache = table; push(`A guest looks. There is no entry, so he reads the table, gets ${table}, and <mark>${table} is stored</mark>.`); } else push(`A guest looks and gets ${cache} from the cache.`); };
      push('Cache and table agree. The owner opens a transaction and writes 90. Nobody else can see it yet.');
      if (g === 'late') { cache = null; push('The entry had just reached its lifetime. A guest finds nothing and reads the table. He gets 80 and is held up for a moment before he can store it.'); }
      const evict = () => { cache = null; push('The entry for idli is thrown away.'); }, commit = () => { table = 90; push('The transaction is committed. From now on everybody sees 90 in the table.'); };
      if (e === 'pre') { evict(); if (g === 'mid') look(); commit(); } else { commit(); if (g === 'mid') look(); if (e === 'post') evict(); }
      if (g === 'late') { cache = note; push('Now the slow guest stores what he had read: <mark>80</mark>.'); }
      if (g === 'aft' || e === 'post' && g === 'mid') look();
      const ok = cache === null || cache === table;
      out.push({ rows: out[out.length - 1].rows, m: ok ? 'Cache and table agree again. In this order nothing can go wrong. Try the other ones.' : `The table says ${table}, and the cache says ${cache}. Nobody will notice, and nothing will repair it, until the lifetime of ${t} minutes is over. <mark>That is why every entry needs a lifetime</mark>, also if you throw it away at each change.`, res: ok ? 'both say the same' : `wrong for up to ${t} minutes`, bad: !ok });
      return out;
    } });

  /* ---------- jlttl: load against age ---------- */
  W.jlttl = el => stage(el, {
    title: 'How long may an answer live', sub: 'Set how often one price is asked for and how long it is kept. Press Play, and then try other lifetimes.',
    top: `${row('Questions a minute for one key', inp('r', 120, 'Questions a minute', 70))} ${row('Lifetime, seconds', inp('t', 60, 'Lifetime in seconds', 70))} ${row('Different keys', inp('k', 500, 'Different keys', 70))}`,
    empty: 'no cache yet', res: 'every question goes to the table',
    build: b => {
      const r = int(b, 'r', 1, 1e7, 120), t = int(b, 't', 0, 1e7, 60), k = int(b, 'k', 1, 1e8, 500), per = r * t / 60, inside = 1 + per, rate = per / inside, all = r * k, left = all / inside, f = x => x < 10 ? +x.toFixed(1) : num(Math.round(x)), out = [];
      const A = bar('without a cache', [[100, NO]], `${num(all)} questions a minute to the table`), B = bar('with the cache', [[Math.max(0.5, left / all * 100), OK]], `about ${f(left)} questions a minute to the table`), C = li(t > 3600 ? 'bad' : 'on', 'oldest answer', `up to ${secs(t * 1000)} old`);
      out.push({ rows: A, m: `${num(k)} keys, each asked for ${num(r)} times a minute, make ${num(all)} questions a minute.` });
      out.push({ rows: A + bar('one key', [[rate * 100, OK], [100 - rate * 100, NO]], `1 miss, then about ${f(per)} hits`), m: `An entry lives for ${secs(t * 1000)}. In this time about ${f(per)} more guests ask for the same key. So one miss is followed by about ${f(per)} hits.` });
      out.push({ rows: A + B, m: `The share of hits is ${f(per)} / ${f(inside)} = <mark>${(rate * 100).toFixed(1)} percent</mark>. ${rate < 0.5 ? 'More than half of the questions still go to the table. This key is asked for too rarely.' : 'Only the rest reaches the table.'}`, res: `${(rate * 100).toFixed(1)} percent hits`, bad: rate < 0.5 });
      const h = per * 2 / (1 + per * 2); out.push({ rows: A + B + C, m: `The price: a guest may see an answer that is up to ${secs(t * 1000)} old. Twice the lifetime would bring ${(h * 100).toFixed(1)} percent. ${h - rate < 0.02 ? '<mark>You would hardly gain anything</mark>, but the answers could be twice as old.' : 'That would still be a real gain, if the guests can live with older answers.'}`, res: `${(rate * 100).toFixed(1)} percent hits, up to ${secs(t * 1000)} old`, bad: rate < 0.5 });
      return out;
    } });

  /* ---------- jlcrowd: everybody misses at once ---------- */
  W.jlcrowd = el => stage(el, {
    title: 'The entry has just expired', sub: 'Many guests ask for the same key while it is being worked out. Set the numbers, and decide whether they wait for the first one.',
    top: `${row('Guests a second', inp('r', 200, 'Guests a second', 70))} ${row('Working it out takes, ms', inp('w', 500, 'Work in milliseconds', 70))} ${row('Copies of the service', inp('c', 3, 'Copies', 50))} ${row('In the annotation', chips('s', [['sync', 'sync = true', 0]]))}`,
    empty: 'the entry is still there', res: 'the table rests',
    build: b => {
      const r = int(b, 'r', 1, 1e6, 200), w = int(b, 'w', 1, 60000, 500), c = int(b, 'c', 1, 1000, 3), s = isOn(b, 's', 'sync'), g = Math.max(1, Math.round(r * w / 1000)), work = s ? Math.min(c, g) : g, rows = [], out = [];
      rows.push(li('dim', 'cache', 'the entry has expired')); out.push({ rows: rows.join(''), m: 'One moment ago all guests were served from the cache. Now the entry is gone.' });
      rows.push(li('on', 'the first guest', `finds nothing and starts to work, ${secs(w)}`)); out.push({ rows: rows.join(''), m: `The first guest finds nothing. For the next ${secs(w)} there will be no entry, because he is still working.` });
      rows.push(li('on', 'the others', `${num(g - 1)} more arrive in this time`)); out.push({ rows: rows.join(''), m: `${num(r)} guests a second × ${w / 1000} s = <mark>${num(g)} guests</mark> meet the empty place.` });
      rows.push(bar('questions to the table', [[Math.max(1, work / g * 100), work > 10 ? NO : OK]], `${num(work)} for one and the same answer`)); out.push({ rows: rows.join(''), m: s ? `In each copy the first one works and the others wait for him. ${c > 1 ? `The copies do not know about each other, so the work is done ${num(work)} times.` : 'The work is done once.'} Everybody has his answer after at most ${secs(w)}.` : `None of them knows about the others. <mark>All ${num(g)} do the same work.</mark> The table becomes slower, so the work takes longer, so even more guests arrive.`, res: `worked out ${many(work, 'time')}`, bad: work > 10 });
      return out;
    } });

  /* ---------- jldown: the cache itself is away ---------- */
  W.jldown = el => stage(el, {
    title: 'Redis does not answer', sub: 'Choose how long you wait for it, and whether an error of the cache may be ignored. Then press Play.',
    top: `${row('Questions a second', inp('r', 1000, 'Questions a second', 70))} ${row('Hit rate, percent', inp('h', 95, 'Hit rate', 50))} ${row('Timeout for Redis, ms', inp('t', 60000, 'Timeout for Redis', 70))} ${row('The table can do, a second', inp('d', 300, 'Capacity of the table', 60))} ${row('Errors of the cache', chips('e', [['ig', 'log and go on', 0]]))}`,
    empty: 'everything works', res: 'guests are served',
    build: b => {
      const r = int(b, 'r', 1, 1e7, 1000), h = int(b, 'h', 0, 100, 95), t = int(b, 't', 1, 600000, 60000), d = int(b, 'd', 1, 1e7, 300), ig = isOn(b, 'e', 'ig'), norm = r * (100 - h) / 100, out = [], rows = [], top = Math.max(r, d);
      rows.push(bar('to the table on a normal day', [[norm / top * 100, OK]], `${num(Math.round(norm))} questions a second, it can do ${num(d)}`)); out.push({ rows: rows.join(''), m: `${h} percent of the questions are answered by Redis. The table gets the rest, ${num(Math.round(norm))} a second.` });
      rows.push(li('bad', 'Redis', 'does not answer any more')); out.push({ rows: rows.join(''), m: 'Redis is away. The prices are all still in the table, so nothing is lost.' });
      const wait = r * t / 1000; rows.push(li(t > 1000 ? 'bad' : 'on', 'each request', `waits ${secs(t)} for Redis first`)); out.push({ rows: rows.join(''), m: `Each request waits for ${secs(t)}. At ${num(r)} a second, up to <mark>${num(Math.round(wait))} requests</mark> stand and wait at the same time. ${wait > 200 ? 'Tomcat has 200 threads, so the whole shop stands still.' : 'The threads are sufficient.'}`, res: wait > 200 ? 'the shop stands still' : '', bad: wait > 200 });
      if (!ig) { rows.push(li('bad', 'the guest', '500')); out.push({ rows: rows.join(''), m: 'After the wait the error of the cache goes to the guest. <mark>He gets a 500 for a price that lies in the table.</mark>', res: 'all prices fail', bad: true }); return out; }
      const over = r > d; rows.push(bar('to the table now', [[r / top * 100, over ? NO : OK]], `${num(r)} questions a second, it can do ${num(d)}`)); out.push({ rows: rows.join(''), m: `The error is written into the log, and the method runs. Now the table gets everything, ${num(r)} a second instead of ${num(Math.round(norm))}. ${over ? `<mark>It can do ${num(d)}.</mark> The cache was no luxury, the shop cannot live without it. A small cache in the process or a limit in front of the table would help.` : 'It can bear that. The shop is slower and open.'}`, res: over || wait > 200 ? 'the table is overrun' : 'slower, but open', bad: over || wait > 200 });
      return out;
    } });
})();
