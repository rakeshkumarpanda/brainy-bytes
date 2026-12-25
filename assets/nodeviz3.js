/* ===== Animations for the last Node backend chapters (nest-test, nest-queues, nest-realtime-graphql, nest-ship, js-node-alt) =====
   Load after nodeviz.js: the helper nd() and the picture parts list, pipe, head, out and cols come from VIZ.nd.
   nest-test:             ndboundary (which test sees > instead of >=), ndswap (a guard behind APP_GUARD that is or is not replaced),
                          ndclean (four ways to clean a database between tests), ndflaky (many tests that fail now and then)
   The words around each animation (question, rule, takeaway) are in assets/why/javascript.js. */
(() => {
  const { nd, list, pipe, head, out, cols } = VIZ.nd, esc = VIZ.kit.esc;
  const builder = first => { const fr = [first || {}]; let s = { ...first }; return { fr, add: (m, o) => { s = { ...s, ...o }; fr.push({ ...s, m }); }, get s() { return s; } }; };

  /* ---------- ndboundary ---------- */
  const BC = { gt: ['sum > 1000', n => n > 1000], ge: ['sum >= 1000', n => n >= 1000], hi: ['sum >= 1100', n => n >= 1100] };
  nd('ndboundary', {
    t: 'Which test sees the mistake', s: 'The rule says: from 1,000 rupees on, 10 percent off. Choose the line in the code and the sum in your test.',
    ctl: [['seg', 'c', Object.entries(BC).map(([k, x]) => [k, x[0]]), 'gt'], ['num', 'n', 'Sum in the test', 900, 1200, 1200]],
    view: s => cols(head('The rule wants') + out(s.w || 'not asked yet'), head('The code gives') + out(s.g || 'not run yet', s.gc)) + head('The test') + out(s.t || 'waiting', s.tc) + (s.z ? head('Sums from 900 to 1200 where rule and code differ') + out(s.z, s.zc) : ''),
    steps(v) {
      const n = +v.n, [text, f] = BC[v.c], pay = off => off ? Math.floor(n * 0.9) : n, want = pay(n >= 1000), got = pay(f(n)), b = builder();
      b.add(`The rule is read by a person. ${n} is ${n >= 1000 ? 'at least' : 'below'} 1000, so the bill is ${want}.`, { w: String(want) });
      b.add(`The code asks <mark>${esc(text)}</mark>. For ${n} the answer is ${f(n) ? 'yes' : 'no'}, and it gives ${got}.`, { g: String(got), gc: got === want ? 'yes' : 'no' });
      b.add(got === want ? 'Both agree. The test is green.' : 'They differ. The test is red and has found the mistake.', { t: got === want ? 'green' : 'red', tc: got === want ? 'yes' : 'no' });
      const bad = []; for (let i = 900; i <= 1200; i++) if ((i >= 1000) !== f(i)) bad.push(i);
      b.add(bad.length === 0 ? 'This line is right for all 301 sums.' : bad.length === 1 ? 'Out of 301 sums, only 1000 itself shows this mistake. A test with a comfortable number like 1200 will never find it.' : `Here ${bad.length} sums are wrong, from ${bad[0]} to ${bad.at(-1)}. The one on the line is among them again.`, { z: bad.length ? bad.length === 1 ? '1, the sum 1000' : `${bad.length}, from ${bad[0]} to ${bad.at(-1)}` : 'none', zc: bad.length ? 'no' : 'yes' });
      return b.fr;
    } });

  /* ---------- ndswap ---------- */
  nd('ndswap', {
    t: 'Exchange the guard for a test', s: 'The test wants a guard that lets everybody in. Choose how the real guard was registered, and what the test asks for.',
    ctl: [['seg', 'r', [['class', 'APP_GUARD, useClass'], ['exist', 'APP_GUARD, useExisting']], 'class'], ['seg', 'o', [['no', 'no override'], ['yes', 'overrideProvider(AuthGuard)']], 'yes']],
    view: (s, v) => cols(head('Names in the container') + list(s.n || []), head('Nest asks at every request') + out(s.q || 'APP_GUARD', s.qc)) + head('GET /me without a token') + out(s.r || 'not sent yet', s.rc),
    steps(v) {
      const b = builder(), ex = v.r === 'exist', ov = v.o === 'yes';
      const n = ex ? [['AuthGuard', 'the real guard', ''], ['APP_GUARD', 'look under AuthGuard', '']] : [['APP_GUARD', 'the real guard, made only for this name', '']];
      b.add(ex ? 'The module lists the guard under its own name. APP_GUARD only points to that name.' : 'The module lists the guard under the name APP_GUARD. The name AuthGuard does not exist in the container.', { n });
      if (ov) {
        if (ex) b.add('The test replaces what stands under AuthGuard. It finds the name and puts the friendly guard there.', { n: [['AuthGuard', 'lets everybody in', 'on'], ['APP_GUARD', 'look under AuthGuard', '']] });
        else b.add('The test wants to replace AuthGuard. There is nothing under this name. Nothing is replaced, and Nest gives no warning.', { n: [...n, ['AuthGuard', 'not found, ignored', 'bad']] });
      } else b.add('The test replaces nothing.');
      const open = ov && ex;
      b.add(`A request comes in. Nest asks APP_GUARD and reaches ${open ? 'the friendly guard' : 'the real guard'}.`, { q: open ? 'the friendly guard' : 'the real guard', qc: open ? 'yes' : '' });
      b.add(open ? 'The request passes. The test can now look at the route and forget about tokens.' : ov ? 'The answer is 401. The person who wrote the test now looks for a mistake in the route, and there is none.' : 'There is no token, so the answer is 401. This is the right behaviour, and one test should check exactly this.', { r: open ? '200' : '401 Unauthorized', rc: open ? 'yes' : ov ? 'no' : '' });
      return b.fr;
    } });

  /* ---------- ndclean ---------- */
  nd('ndclean', {
    t: 'Two test files, one table', s: 'File A adds Idli and expects one row. File B expects an empty table. Choose how the tests clean up, and whether both files run at the same time.',
    ctl: [['seg', 'c', [['none', 'not at all'], ['trunc', 'empty the tables before each test'], ['roll', 'transaction and rollback'], ['own', 'a database for each worker, and empty']], 'trunc'], ['seg', 'p', [['seq', 'one after the other'], ['par', 'at the same time']], 'par']],
    view: s => cols(head('File A') + out(s.a || 'waiting', s.ac), head('File B') + out(s.b || 'waiting', s.bc)) + list([['rows that A sees', s.x ?? 'none', ''], ['rows that B sees', s.y ?? 'none', '']]) + (s.r ? out(s.r, s.cls) : ''),
    steps(v) {
      const b = builder(), par = v.p === 'par', k = v.c;
      if (k === 'own') b.add('Each worker makes its own database from a template. It is empty and has all tables.', { a: 'database 1', b: 'database 2' });
      if (k === 'trunc') b.add('File A empties the tables before its test.', { a: 'emptied' });
      if (k === 'roll') b.add('File A opens a transaction before its test.', { a: 'begin' });
      if (k === 'none') b.add('File A begins at once. The table happens to be empty after a fresh start.', { a: 'begins' });
      if (par && k === 'trunc') {
        b.add('A adds Idli. Before it can count, file B starts.', { a: 'added Idli', x: 'Idli', y: 'Idli' });
        b.add('B empties the tables for its own test. Nobody told it that somebody else is still working.', { b: 'emptied', x: 'none', y: 'none' });
        b.add('A counts and finds nothing. B is happy. Next time B may be a moment later, and then A is green.', { a: 'expected 1, got 0', ac: 'no', b: 'green', bc: 'yes', r: 'red now and then, and nobody knows why', cls: 'no' }); return b.fr;
      }
      b.add('A adds Idli and counts one row.', { a: 'green', ac: 'yes', x: 'Idli', y: k === 'none' || k === 'trunc' ? 'Idli' : 'none' });
      if (k === 'roll') {
        b.add(par ? 'B looks at the same moment. The row of A was never committed, so B does not see it.' : 'A rolls back, and its row is gone. Then B begins.', { x: par ? 'Idli' : 'none', y: 'none', b: 'green', bc: 'yes' });
        b.add('Both are green and fast. But nothing was ever committed. Rules that Postgres checks at the commit were not tested, and code that opens its own transaction does not fit in here.', { x: 'none', r: 'clean, with a blind spot at the commit', cls: '' }); return b.fr;
      }
      if (k === 'none') { b.add('B begins and finds Idli, which A has left behind.', { b: 'expected 0, got 1', bc: 'no', y: 'Idli' }); b.add('Run B alone and it is green. Together they are red. The second run of A fails as well, because Idli is there already.', { r: 'depends on what ran before', cls: 'no' }); return b.fr; }
      if (k === 'trunc') { b.add('B empties the tables first and finds nothing.', { b: 'green', bc: 'yes', x: 'none', y: 'none' }); b.add('This is simple and good, as long as the files wait for each other.', { r: 'clean, but only one file at a time', cls: 'yes' }); return b.fr; }
      b.add(`B looks into its own database${par ? ' at the same moment' : ''}. The row of A is in another one.`, { b: 'green', bc: 'yes', y: 'none' });
      b.add('Nobody can disturb anybody, and every commit is real. The price is the time to copy the template at the start of each file.', { r: 'clean, and all files can run at once', cls: 'yes' });
      return b.fr;
    } });

  /* ---------- ndflaky ---------- */
  nd('ndflaky', {
    t: 'A little bad luck, many times', s: 'Every test is right, but now and then one fails for no good reason. Choose how many tests you have and how often one fails by chance.',
    ctl: [['num', 'n', 'Number of tests', 10, 1000, 300], ['num', 'p', 'False alarms in 1,000 runs of one test', 0, 20, 2], ['seg', 'r', [['0', 'no second try'], ['1', 'a failed test may try again once']], '0']],
    view: s => list([['one test is green', s.a || '', ''], ['all tests are green', s.b || '', s.bc]]) + head('Of 100 runs without any mistake in the code') + out(s.r || 'not counted yet', s.cls),
    steps(v) {
      const p0 = v.p / 1000, p = v.r === '1' ? p0 * p0 : p0, n = +v.n, all = (1 - p) ** n, red = Math.round((1 - all) * 100), b = builder(), pc = x => (x * 100).toFixed(x > 0.9999 && x < 1 ? 4 : 1) + ' %';
      b.add(`One test alone looks fine. It is green in ${pc(1 - p0)} of all runs.`, { a: pc(1 - p0) });
      if (v.r === '1') b.add(`With a second try, it must fail twice in a row. That makes ${v.p} × ${v.p} in a million.`, { a: pc(1 - p) });
      b.add(`Now ${n} tests must all be green in the same run. That is ${pc(1 - p)} multiplied by itself ${n} times.`, { b: pc(all), bc: all > 0.95 ? 'ok' : 'bad' });
      b.add(red === 0 ? 'Nearly no run is red by chance. When it is red, people will believe it.' : `About ${red} of 100 runs are red, and nothing is broken.`, { r: `${red} are red`, cls: red > 4 ? 'no' : 'yes' });
      b.add(v.r === '1' ? 'The second try hides the noise. It can also hide a real race that happens once in 500 requests, so write down every test that needed it.' : red > 4 ? 'After a few weeks, people press the button again without reading. On the day of a real mistake they do the same.' : 'Keep it like this. Repair the first test that fails by chance on the day you see it.');
      return b.fr;
    } });
})();
