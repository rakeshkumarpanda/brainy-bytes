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
})();
