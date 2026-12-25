/* ===== Interactive animations for the Spring Boot chapters on tests, settings, clients and caching =====
   Loaded after assets/springviz.js, which also brings the styles (sv-...).
   <div class="viz" data-viz="jtsuite"></div>    how long a set of tests runs: small, slice and whole tests, and the starts of Spring
   <div class="viz" data-viz="jtslice"></div>    which objects a kind of test puts into the container, and whether it can start
   <div class="viz" data-viz="jtactor"></div>    a mock knows the lines it was given: green tests over a broken controller
   <div class="viz" data-viz="jtflush"></div>    a change in memory, the flush, and the rollback at the end of a test
   <div class="viz" data-viz="jtcache"></div>    the wardrobe of started contexts: which test class shares one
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
})();
