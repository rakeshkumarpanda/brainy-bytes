/* ===== Animations for the last Node backend chapters (nest-test, nest-queues, nest-realtime-graphql, nest-ship, js-node-alt) =====
   Load after nodeviz.js: the helper nd() and the picture parts list, pipe, head, out and cols come from VIZ.nd.
   nest-test:             ndboundary (which test sees > instead of >=), ndswap (a guard behind APP_GUARD that is or is not replaced),
                          ndclean (four ways to clean a database between tests), ndflaky (many tests that fail now and then)
   nest-queues:           ndqueue (jobs that arrive and workers that take them, minute by minute), ndretry (does a job outlive an outage),
                          ndkill (a worker dies at a chosen moment), ndoutbox (order and message, three ways, a crash between),
                          ndcron (planned work on several servers)
   nest-realtime-graphql: ndpoll (asking again and again against one open line), ndresume (a line breaks, what gets lost),
                          ndrooms (screens on several servers), ndloader (one query for each row against one for all),
                          ndbudget (the size of a nested question)
   nest-ship:             ndprobe (a database is away, what live and ready do), ndstop (the clock of a clean stop),
                          ndlag (one long calculation and the guests behind it), ndtrace (what a trace can show),
                          ndroll (a new version is rolled out, good or broken)
   js-node-alt:           ndstencil (a schema for the answer holds columns back), ndwalls (which plugin sees a decorator),
                          ndplace (one fetch function in a test, on servers and at the edge), ndshare (the weight of a framework),
                          ndpick (three answers lead to a framework)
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

  /* ---------- ndqueue ---------- */
  nd('ndqueue', {
    t: 'A rush at the counter', s: 'Orders come for three minutes, then it is quiet. Each one makes a mail that takes 2 seconds. Choose how many orders come and how many mails are sent side by side.',
    ctl: [['num', 'n', 'Orders in a minute', 10, 200, 90], ['num', 'w', 'Mails side by side', 1, 5, 2]],
    view: s => cols(head('Minute') + out(s.t || 'before the rush'), head('Jobs waiting') + out(String(s.q ?? 0), s.qc), head('The last one waits') + out(s.d || 'not at all', s.qc)) + list([['the guest gets the answer', 'at once, whatever happens behind the counter', 'ok'], ['mails sent in this minute', String(s.z ?? 0), '']]) + (s.r ? out(s.r, s.cls) : ''),
    steps(v) {
      const n = +v.n, w = +v.w, can = w * 30, b = builder(); let q = 0;
      b.add(`One worker sends 60 / 2 = 30 mails in a minute. With ${w} side by side that is ${can}. ${n} orders come in a minute.`);
      const dur = x => { const sec = Math.round(x / can * 60); return sec === 0 ? 'not at all' : sec < 60 ? sec + ' s' : (sec / 60).toFixed(1) + ' min'; };
      for (let m = 1; m <= 3; m++) { const z = Math.min(q + n, can); q = q + n - z; b.add(q ? `${n} jobs come in and ${z} are done. ${q} are left waiting.` : `${n} jobs come in and all are done within the minute.`, { t: String(m), q, z, d: dur(q), qc: q > can ? 'no' : q ? '' : 'yes' }); }
      let m = 3; const top = q;
      if (!top) { b.add('The rail is empty all the time. The workers have time to spare.', { r: 'enough hands', cls: 'yes' }); return b.fr; }
      b.add(`Nobody orders any more. ${can} jobs are done in each minute.`, { t: '4', z: Math.min(q, can), q: Math.max(0, q - can), d: dur(Math.max(0, q - can)), qc: '' });
      const need = Math.ceil(top / can);
      b.add(`After ${need} quiet ${need === 1 ? 'minute' : 'minutes'} the rail is empty again. The queue has turned a rush into a delay.`, { t: String(3 + need), q: 0, d: 'not at all', qc: 'yes', z: top - can * (need - 1), r: `at most ${top} waiting, all sent in the end`, cls: 'yes' });
      if (n > can) b.add(`If the rush never ended, the rail would grow by ${n - can} jobs every minute, for ever. A queue helps with a peak. It does not help when there is too much work every day.`);
      return b.fr;
    } });

  /* ---------- ndretry ---------- */
  nd('ndretry', {
    t: 'Will the job outlive the outage', s: 'The mail server is down when the first attempt is made. Choose how long it stays down, and how the job tries again.',
    ctl: [['num', 'o', 'Seconds the mail server is down', 0, 120, 40], ['num', 'a', 'Attempts', 1, 8, 4], ['num', 'd', 'First pause in seconds', 1, 10, 2], ['seg', 'k', [['fixed', 'always the same pause'], ['exp', 'twice as long each time']], 'fixed']],
    view: s => head('Attempts, second by second') + pipe((s.p || []).length ? s.p : [['nothing yet', 'dim']]) + out(s.r || 'waiting', s.cls),
    steps(v) {
      const b = builder(), p = []; let t = 0, wait = +v.d;
      for (let i = 1; i <= v.a; i++) {
        const ok = t >= v.o; p.push([`${t} s`, ok ? 'ok' : 'bad']);
        b.add(ok ? `Attempt ${i} comes at second ${t}. The mail server is back, and the mail is sent.` : i < v.a ? `Attempt ${i} at second ${t} fails. The next one comes in ${wait} ${wait === 1 ? 'second' : 'seconds'}.` : `Attempt ${i} at second ${t} fails too. There is no attempt left.`, { p: p.map(x => [...x]) });
        if (ok) { b.add(i === 1 ? 'It worked at once, so the settings did not matter.' : `The job lived ${t} seconds, longer than the outage of ${v.o}.`, { r: `sent with attempt ${i}`, cls: 'yes' }); return b.fr; }
        if (i < v.a) { t += wait; if (v.k === 'exp') wait *= 2; }
      }
      b.add(`The job gave up after ${t} seconds, and the outage took ${v.o}. It lies among the failed jobs, where a person has to find it.${v.k === 'fixed' ? ' Try the pause that doubles.' : ' One or two more attempts reach much further.'}`, { r: 'failed for good', cls: 'no' });
      return b.fr;
    } });

  /* ---------- ndkill ---------- */
  nd('ndkill', {
    t: 'The power goes off', s: 'Job 1 gives Ravi 10 points. Choose when worker 1 dies, and whether the job leaves a note in the same transaction.',
    ctl: [['seg', 'k', [['never', 'it does not die'], ['before', 'before the commit'], ['after', 'after the commit, before the report']], 'after'], ['seg', 'n', [['no', 'no note'], ['yes', 'note in done_jobs']], 'no']],
    view: s => cols(head('Redis says about job 1') + out(s.j || 'waiting', s.jc), head('Points of Ravi') + out(String(s.p ?? 0), s.pc)) + list([['worker 1', s.a || 'free', s.ac], ['worker 2', s.b || 'free', s.bc], ['done_jobs', s.d || 'empty', '']]) + (s.r ? out(s.r, s.cls) : ''),
    steps(v) {
      const b = builder(), note = v.n === 'yes';
      b.add('Worker 1 takes the job. Redis writes down that it is active and gives it a lock with an end.', { j: 'active, lock of worker 1', a: 'works', ac: 'on' });
      if (v.k === 'before') b.add('The power goes off before the commit. PostgreSQL loses the connection and rolls back.', { a: 'dead', ac: 'bad', p: 0 });
      else {
        b.add(note ? 'It writes the note and the points in one transaction, and commits.' : 'It adds the points and commits.', { p: 10, pc: 'yes', d: note ? 'job 1' : 'empty' });
        if (v.k === 'never') { b.add('It reports to Redis that the job is done.', { j: 'completed', jc: 'yes', a: 'free', ac: '', r: '10 points, right', cls: 'yes' }); return b.fr; }
        b.add('The power goes off before it can report. The points are stored, and Redis knows nothing about it.', { a: 'dead', ac: 'bad' });
      }
      b.add('Nobody renews the lock. When its time is over, the job counts as stalled and goes back to the others.', { j: 'waiting again', jc: 'no' });
      b.add('Worker 2 takes the job and begins from the start.', { j: 'active, lock of worker 2', jc: '', b: 'works', bc: 'on' });
      if (v.k === 'after' && note) { b.add('Its note for job 1 is refused, because it is there already. So it leaves the points alone and reports that the job is done.', { j: 'completed', jc: 'yes', b: 'nothing to do', bc: 'ok', r: 'done twice, counted once', cls: 'yes' }); return b.fr; }
      const p = v.k === 'after' ? 20 : 10;
      b.add(p === 20 ? 'It adds the points again. Every step was correct, and the result is wrong.' : 'It adds the points and reports. Nothing was lost.', { j: 'completed', jc: 'yes', b: 'done', bc: 'ok', p, pc: p === 20 ? 'no' : 'yes', d: note ? 'job 1' : 'empty', r: p === 20 ? '20 points for one order' : '10 points, right', cls: p === 20 ? 'no' : 'yes' });
      return b.fr;
    } });

  /* ---------- ndoutbox ---------- */
  nd('ndoutbox', {
    t: 'The order and its message', s: 'An order has to go into PostgreSQL and its message into the queue. Choose the way, and what goes wrong.',
    ctl: [['seg', 'w', [['db', 'commit, then the queue'], ['q', 'the queue, then commit'], ['out', 'outbox table']], 'db'], ['seg', 'e', [['ok', 'nothing goes wrong'], ['crash', 'power cut in the middle'], ['full', 'not enough portions']], 'crash']],
    view: s => cols(head('PostgreSQL') + list(s.db || []), head('The queue') + list(s.q || [])) + (s.r ? out(s.r, s.cls) : ''),
    steps(v) {
      const b = builder(), O = [['order 1', 'final', 'ok']];
      if (v.w === 'db') {
        if (v.e === 'full') { b.add('The order is written, and then the stock refuses.', { db: [['order 1', 'not final', 'on']] }); b.add('Rollback. The queue was not touched, so nobody hears of the order. That is right.', { db: [], r: 'no order, no message', cls: 'yes' }); return b.fr; }
        b.add('The order is written and committed.', { db: O });
        if (v.e === 'crash') { b.add('The power goes off before the message is sent.', { q: [['', 'nobody will ever write it', 'bad']] }); b.add('After the restart, nothing in the database says that a message is missing. The guest waits for his mail, and the kitchen for the slip.', { r: 'an order that nobody knows about', cls: 'no' }); return b.fr; }
        b.add('The message goes into the queue.', { q: [['message 1', '', 'ok']], r: 'both are there', cls: 'yes' }); return b.fr;
      }
      if (v.w === 'q') {
        b.add('The message goes into the queue first. A worker may read it at once.', { q: [['message 1', '', 'on']], db: [['order 1', 'not final', 'on']] });
        if (v.e !== 'ok') { b.add(v.e === 'full' ? 'Then the stock refuses, and the order is rolled back.' : 'Then the power goes off, and PostgreSQL rolls back.', { db: [] }); b.add('A message cannot be rolled back. Ravi reads a thank you for food that he will never get.', { q: [['message 1', 'about an order that does not exist', 'bad']], r: 'a message without an order', cls: 'no' }); return b.fr; }
        b.add('The commit follows. It went well, but for a moment the message was ahead of the order.', { db: O, q: [['message 1', '', 'ok']], r: 'both are there, this time', cls: '' }); return b.fr;
      }
      b.add('Order and note are written in one transaction, into two tables of the same database.', { db: [['order 1', 'not final', 'on'], ['note 1', 'not final', 'on']] });
      if (v.e === 'full') { b.add('The stock refuses. The rollback takes both away.', { db: [], r: 'no order, no message', cls: 'yes' }); return b.fr; }
      b.add('The commit makes both final at the same moment.', { db: [...O, ['note 1', 'open', 'ok']] });
      if (v.e === 'crash') b.add('The power goes off. The note is safe in the table and still open. After the restart, the relay looks for open notes.', { db: [...O, ['note 1', 'open', 'on']] });
      b.add('The relay carries the note into the queue, with the number of the note as the number of the job.', { q: [['message 1', '', 'ok']] });
      b.add('Then it marks the note as sent. If it dies before this mark, it carries the note once more, and the queue knows the number already.', { db: [...O, ['note 1', 'sent', 'dim']], r: 'never lost, at worst brought twice', cls: 'yes' });
      return b.fr;
    } });

  /* ---------- ndcron ---------- */
  nd('ndcron', {
    t: 'Six in the morning on every server', s: 'The report has to go out once a day at 6:00. Choose how many servers run, and who does the planning.',
    ctl: [['num', 'n', 'Servers', 1, 5, 3], ['seg', 'w', [['cron', '@Cron in each server'], ['up', 'plan in Redis, written at every start'], ['sched', 'plan in Redis, written only when it changes']], 'cron'], ['seg', 'd', [['no', 'all are awake at 6:00'], ['yes', 'a deploy from 5:59 to 6:01']], 'no']],
    view: (s, v) => list(Array.from({ length: +v.n }, (_, i) => [`server ${i + 1}`, (s.a || [])[i] || 'running', (s.c || [])[i] || ''])) + cols(head('Plan in Redis') + out(v.w === 'cron' ? 'none' : s.p || 'report, next 6:00'), head('Reports sent today') + out(String(s.r ?? 0), s.cls)),
    steps(v) {
      const n = +v.n, b = builder(), all = x => Array.from({ length: n }, () => x);
      b.add(v.w === 'cron' ? `${n === 1 ? 'The server' : `Each of the ${n} servers`} has its own alarm clock in memory.` : 'Each server says at its start that there should be a plan called report. Redis keeps one plan with this name.');
      if (v.d === 'yes') {
        b.add('At 5:59 the servers stop for the new version. All that was only in memory is gone.', { a: all('stopped'), c: all('dim') });
        if (v.w === 'cron') { b.add('It is 6:00, and nobody is there to hear a clock.', {}); b.add('At 6:01 the new servers begin and set their clocks for the next 6:00. That is tomorrow. Nobody notices that today is missing.', { a: all('next report: tomorrow'), c: all('on'), r: 0, cls: 'no' }); return b.fr; }
        b.add('It is 6:00. The job waits in Redis, and its time has come.', { p: 'report, due' });
        if (v.w === 'up') { b.add('At 6:01 the servers are back and write the plan again. The next 6:00 is tomorrow, and the job of today is thrown away.', { p: 'report, next 6:00, tomorrow', a: all('running'), c: all(''), r: 0, cls: 'no' }); b.add('The plan was in a safe place. We have overwritten it ourselves.', {}); return b.fr; }
        b.add('At 6:01 the servers are back. They find the plan and leave it alone. One of them takes the waiting job. The report is a minute late.', { a: all('running').map((x, i) => i ? x : 'sends the report'), c: all('').map((x, i) => i ? x : 'ok'), r: 1, cls: 'yes', p: 'report, next 6:00' }); return b.fr;
      }
      if (v.w === 'cron') { b.add('It is 6:00. Every clock rings.', { a: all('sends the report'), c: all(n > 1 ? 'bad' : 'ok') }); b.add(n > 1 ? `The boss gets ${n} reports. With one server on your laptop this never happened.` : 'With a single server this is right, and it needs no Redis.', { r: n, cls: n > 1 ? 'no' : 'yes' }); return b.fr; }
      b.add('It is 6:00. One job is ready, and the first server that asks gets it.', { a: all('running').map((x, i) => i ? 'finds nothing' : 'sends the report'), c: all('').map((x, i) => i ? 'dim' : 'ok'), p: 'report, next 6:00' });
      b.add(`One report, no matter if there are ${n === 1 ? 'two or ten' : n + ' or ten'} servers.`, { r: 1, cls: 'yes' });
      return b.fr;
    } });

  /* ---------- ndpoll ---------- */
  nd('ndpoll', {
    t: 'Is my food ready', s: 'Guests wait for their order. Choose how many there are, when the food is ready, and how the page finds out.',
    ctl: [['num', 'g', 'Guests who wait', 1, 500, 100], ['num', 'r', 'Ready after how many seconds', 10, 600, 304], ['seg', 'w', [['2', 'ask every 2 seconds'], ['30', 'ask every 30 seconds'], ['open', 'one open line']], '2']],
    view: s => cols(head('Requests of one guest') + out(String(s.a ?? 0), s.ac), head('Requests of all guests') + out(String(s.b ?? 0), s.bc)) + cols(head('Lines held open') + out(String(s.o ?? 0), ''), head('The guest knows it') + out(s.l || 'not yet', s.lc)) + (s.r ? out(s.r, s.cls) : ''),
    steps(v) {
      const g = +v.g, r = +v.r, b = builder(), all = g === 1 ? 'one guest' : `${g} guests`;
      if (v.w === 'open') {
        b.add('The page asks once and leaves the line open.', { a: 1, b: g, o: g });
        b.add(`For ${r} seconds nothing is sent. An open line costs a little memory on the server, and no work.`);
        b.add('The kitchen says that the food is ready. The server writes one line of text to each guest.', { l: 'at once', lc: 'yes' });
        b.add(`${g} ${g === 1 ? 'request' : 'requests'} in all. The server has to remember ${g} open ${g === 1 ? 'line' : 'lines'} for this.`, { r: 'quick and quiet, but the server must hold the lines', cls: 'yes' }); return b.fr;
      }
      const p = +v.w, useless = Math.ceil(r / p), one = useless + 1, late = useless * p - r;
      b.add(`The page asks now and then every ${p} seconds. The first answer is no.`, { a: 1, b: g });
      b.add(`Until second ${r}, the answer is no ${useless} ${useless === 1 ? 'time' : 'times'}.`, { a: useless, b: useless * g, bc: useless * g > 5000 ? 'no' : '' });
      b.add(`The next question comes at second ${useless * p} and gets a yes.`, { a: one, b: one * g, l: late === 0 ? 'at once, by luck' : `${late} s too late`, lc: late > 10 ? 'no' : 'yes' });
      b.add(`For ${all}, that is about ${Math.round(g / p * 10) / 10} requests per second, and all but the last one of each guest were for nothing.${p === 2 ? ' Ask less often, and the guest waits longer for the news.' : ''}`, { r: `${useless * g} questions for nothing`, cls: useless * g > 5000 ? 'no' : '' });
      return b.fr;
    } });

  /* ---------- ndresume ---------- */
  nd('ndresume', {
    t: 'The line breaks for a moment', s: 'The kitchen screen has seen 4 events when the line breaks. Choose how many events come while it is away, and how the server treats a screen that comes back.',
    ctl: [['num', 'm', 'Events while the screen is away', 0, 8, 3], ['seg', 'w', [['live', 'send only what is new'], ['id', 'read Last-Event-ID, keep everything'], ['short', 'read Last-Event-ID, keep the last 5']], 'live']],
    view: (s, v) => head('Events that the server still has') + pipe(s.log?.length ? s.log : [['none', 'dim']]) + head('Events on the screen') + pipe((s.seen || [1, 2, 3, 4]).map(x => [String(x), 'ok'])) + out(s.r || (s.line ?? 'the line is open'), s.cls),
    steps(v) {
      const m = +v.m, b = builder(), last = 4 + m, keep = v.w === 'live' ? 0 : v.w === 'id' ? 99 : 5;
      const log = n => Array.from({ length: n }, (_, i) => i + 1).filter(x => x > n - keep).map(x => [String(x), x > 4 ? 'on' : 'dim']);
      const seen = [1, 2, 3, 4];
      b.add('The screen has seen the events 1 to 4. The browser remembers the last number, 4.', { log: log(4), seen, line: 'the line is open' });
      b.add('The line breaks. The browser waits a moment and will come back by itself.', { line: 'the line is broken' });
      b.add(m ? `In the meantime ${m} ${m === 1 ? 'event happens' : 'events happen'}. Nobody is listening.` : 'Nothing happens in the meantime.', { log: log(last) });
      b.add('The browser opens a new line and sends the header Last-Event-ID with the number 4.', { line: 'open again, last seen is 4' });
      const got = v.w === 'live' ? [] : log(last).map(x => +x[0]).filter(x => x > 4), lost = m - got.length;
      if (v.w === 'live') b.add('This server does not read the header. It goes on with the next new event.');
      else b.add(got.length ? `The server looks for numbers above 4 and sends ${got.length === 1 ? 'number ' + got[0] : `${got[0]} to ${got.at(-1)}`} first.` : 'The server looks for numbers above 4 and finds none.', { seen: [...seen, ...got] });
      b.add(lost === 0 ? (m ? 'Now the screen follows the new events. Nothing is missing.' : 'Nothing was missed, this time.') : `${lost} ${lost === 1 ? 'event is' : 'events are'} missing, and the screen cannot see it.${v.w === 'short' ? ' If the number is older than the oldest event, tell the page to load everything afresh.' : ''}`, { seen: [...seen, ...got, last + 1], log: log(last + 1), r: lost ? `${lost} lost without any error` : 'complete', cls: lost ? 'no' : 'yes' });
      return b.fr;
    } });

  /* ---------- ndrooms ---------- */
  nd('ndrooms', {
    t: 'Who hears the kitchen', s: 'Six screens are open. The first four are in the room kitchen, the last two in the room table 4. Choose the number of servers and how news travel.',
    ctl: [['num', 'n', 'Servers', 1, 3, 2], ['seg', 'w', [['mem', 'in the memory of one server'], ['redis', 'through Redis']], 'mem'], ['seg', 'r', [['kitchen', 'news for the kitchen'], ['table', 'news for table 4']], 'kitchen']],
    view: (s, v) => list(Array.from({ length: 6 }, (_, i) => [`screen ${i + 1}, ${i < 4 ? 'kitchen' : 'table 4'}`, `on server ${i % v.n + 1}${(s.h || [])[i] ? ', ' + s.h[i] : ''}`, (s.c || [])[i] || ''])) + head('News') + out(s.p || 'none yet', '') + (s.r ? out(s.r, s.cls) : ''),
    steps(v) {
      const n = +v.n, b = builder(), inRoom = i => v.r === 'kitchen' ? i < 4 : i >= 4, ids = [0, 1, 2, 3, 4, 5], total = ids.filter(inRoom).length;
      b.add(n === 1 ? 'All lines end at the same server.' : `The load balancer deals the lines out in turn. Each server knows only its own.`);
      b.add('An order comes in at server 1. It has news for this room.', { p: 'at server 1' });
      const reach = v.w === 'redis' ? ids : ids.filter(i => i % n === 0);
      if (v.w === 'redis') b.add(`Server 1 tells Redis, and Redis tells ${n === 1 ? 'the server that listens' : 'all ' + n + ' servers'}. Server 1 hears it as well.`, { p: 'at every server' });
      else b.add('Server 1 looks into its own list of lines.');
      const ok = reach.filter(inRoom).length;
      b.add('Each server that has the news writes to the lines in this room, and to no others.', { h: ids.map(i => inRoom(i) ? reach.includes(i) ? 'hears it' : 'hears nothing' : 'not its room'), c: ids.map(i => inRoom(i) ? reach.includes(i) ? 'ok' : 'bad' : 'dim') });
      b.add(ok === total ? `${ok} of ${total} screens heard it.${n === 1 && v.w === 'mem' ? ' Now start a second server.' : ''}` : `${ok} of ${total} screens heard it. No error is written anywhere, and with one server on your laptop all was well.`, { r: `${ok} of ${total}`, cls: ok === total ? 'yes' : 'no' });
      return b.fr;
    } });

  /* ---------- ndloader ---------- */
  nd('ndloader', {
    t: 'Fifty orders and their dishes', s: 'A question asks for orders, and for the dish of each one. Choose the numbers, and how the dish is fetched.',
    ctl: [['num', 'n', 'Orders', 1, 200, 50], ['num', 'd', 'Different dishes', 1, 20, 3], ['num', 't', 'Milliseconds for one query', 1, 20, 2], ['seg', 'w', [['one', 'each order asks for itself'], ['cache', 'remember dishes, still one by one'], ['load', 'DataLoader']], 'one']],
    view: s => cols(head('Queries') + out(String(s.q ?? 0), s.qc), head('Time in the database') + out(`${s.ms ?? 0} ms`, s.qc)) + list(s.l || []) + (s.r ? out(s.r, s.cls) : ''),
    steps(v) {
      const n = +v.n, d = Math.min(+v.d, n), t = +v.t, b = builder(), ids = Array.from({ length: d }, (_, i) => i + 1), show = ids.length > 6 ? ids.slice(0, 5).join(', ') + ', and more' : ids.join(', ');
      b.add(`One query brings ${n === 1 ? 'the order' : `the ${n} orders`}.`, { q: 1, ms: t, l: [['orders', String(n), 'ok']] });
      if (v.w === 'load') {
        b.add(`GraphQL calls the resolver for every order. Each one writes its wish on a list and waits.`, { l: [['orders', String(n), 'ok'], ['wishes', String(n), 'on']] });
        b.add(`The loader strikes out the doubles. ${d} ${d === 1 ? 'number is' : 'numbers are'} left, ${show}.`, { l: [['orders', String(n), 'ok'], ['wishes', String(n), 'on'], ['different numbers', String(d), 'on']] });
        b.add('At the end of this moment, one query brings all of them.', { q: 2, ms: 2 * t, qc: 'yes' });
        b.add('Every wish gets its own dish. With ten times as many orders it would still be 2 queries.', { r: '2 queries, whatever the number of orders', cls: 'yes' }); return b.fr;
      }
      const same = v.w === 'cache', q = 1 + (same ? d : n);
      b.add(`GraphQL calls the resolver for every order. The first one asks for dish 1.`, { q: 2, ms: 2 * t });
      b.add(same ? `A dish that was fetched is not fetched again. So there is one query for each different dish.` : `The next one asks again, also if somebody had the same dish before. It goes on like this for all ${n}.`, { q, ms: q * t, qc: q > 10 ? 'no' : '' });
      b.add(q <= 4 ? 'With so few it does not hurt. That is why nobody notices it on a laptop.' : `${q} queries for one question. It grows with every ${same ? 'new dish' : 'order'}.`, { r: `1 + ${same ? d : n} queries`, cls: q > 10 ? 'no' : '' });
      return b.fr;
    } });

  /* ---------- ndbudget ---------- */
  nd('ndbudget', {
    t: 'A short question', s: 'A question can go from the menu to the orders of a dish, to the dishes of an order, and on and on. Choose how deep it goes, and how many it wants at each step.',
    ctl: [['num', 'd', 'Steps inward', 1, 6, 3], ['num', 'f', 'first at each step', 1, 50, 40], ['seg', 'l', [['0', 'no limit'], ['1000', 'at most 1,000 points'], ['10000', 'at most 10,000 points']], '0']],
    view: s => head('Objects at each step') + list(s.l || []) + cols(head('Points') + out(s.p || '0', s.pc), head('Answer') + out(s.a || 'not yet', s.ac)),
    steps(v) {
      const d = +v.d, f = +v.f, lim = +v.l, b = builder(), nm = x => x.toLocaleString('en-US'), l = []; let k = 1, sum = 0;
      b.add(`The question has ${d} ${d === 1 ? 'line' : 'lines'} that ask for a list. It is shorter than a postcard.`);
      for (let i = 1; i <= d; i++) { k *= f; sum += k; l.push([`${i}. ${i % 2 ? 'dishes' : 'orders'}`, nm(k), k > 10000 ? 'bad' : 'on']); b.add(i === 1 ? `The first step wants ${f}.` : `Each of them wants ${f} again. That makes ${nm(k)}.`, { l: l.map(x => [...x]), p: nm(sum), pc: sum > 10000 ? 'no' : '' }); }
      if (!lim) b.add(sum > 100000 ? 'Without a limit the server really tries it, and everybody else waits.' : 'Without a limit the server fetches all of them. One more step, and it is ' + nm(sum + k * f) + '.', { a: `${nm(sum)} objects fetched`, ac: sum > 10000 ? 'no' : '' });
      else b.add(sum > lim ? `The points were counted from the text alone. Nothing has been fetched, and the answer says why.` : 'The question is within the budget, so it runs.', { a: sum > lim ? 'refused before any query' : `${nm(sum)} objects fetched`, ac: 'yes' });
      return b.fr;
    } });

  /* ---------- ndprobe ---------- */
  nd('ndprobe', {
    t: 'The database is away', s: 'Three copies of the service run. The platform asks every 10 seconds and restarts a copy after 3 bad answers from live. Choose how long the database is away, and what live looks at.',
    ctl: [['num', 'd', 'Seconds without the database', 10, 120, 60], ['num', 'b', 'Seconds a copy needs to start', 5, 60, 45], ['seg', 'l', [['self', 'live looks only at the process'], ['db', 'live asks the database too']], 'db']],
    view: s => list((s.n || [1, 2, 3].map(i => [`copy ${i}`, 'works', 'ok']))) + cols(head('Database') + out(s.db || 'there', s.dbc || 'yes'), head('Restarts') + out(String(s.r ?? 0), s.rc)) + head('A guest gets') + out(s.g || 'his menu', s.gc || 'yes'),
    steps(v) {
      const d = +v.d, st = +v.b, b = builder(), all = (t, c) => [1, 2, 3].map(i => [`copy ${i}`, t, c]);
      b.add('All three copies answer. Both questions get a yes.');
      b.add('The database goes away. The copies themselves are healthy, but they cannot do much.', { db: 'away', dbc: 'no', n: all('works, no database', 'on') });
      b.add('Ready says no. The platform sends no more guests to these copies.', { n: all('not ready', 'on'), g: 'a clear 503', gc: 'no' });
      if (v.l === 'self') {
        b.add('Live says yes, because the process is fine. Nothing is restarted.', { n: all('alive, not ready', 'on') });
        b.add(`After ${d} seconds the database is back. The next question to ready gets a yes.`, { db: 'there', dbc: 'yes', n: all('works', 'ok'), g: 'his menu', gc: 'yes' });
        b.add(`The guests were without a menu for about ${d} seconds, exactly as long as the database was away.`); return b.fr;
      }
      if (d < 30) {
        b.add('Live says no as well. The platform counts the bad answers and stops at three.', { n: all('counted as sick', 'bad') });
        b.add(`After ${d} seconds the database is back, just before the third bad answer. This time it went well.`, { db: 'there', dbc: 'yes', n: all('works', 'ok'), g: 'his menu', gc: 'yes' }); return b.fr;
      }
      const k = Math.floor((d - 30) / (30 + st)) + 1, last = 30 + (k - 1) * (30 + st), back = Math.max(d, last + st);
      b.add('Live says no as well. After 30 seconds the platform restarts all three copies.', { n: all('restarted', 'bad'), r: 3, rc: 'no' });
      if (k > 1) b.add(`They start and still find no database. It goes on like this until the database is back, ${k} rounds in all.`, { r: 3 * k });
      b.add(`After ${d} seconds the database is there again.`, { db: 'there', dbc: 'yes', n: back > d ? all('starting', 'bad') : all('works', 'ok') });
      b.add(`${back > d ? `But the copies are still starting. The guests wait ${back} seconds and not ${d}.` : 'The copies were just up again.'} The restarts repaired nothing, and all open requests were lost.`, { n: all('works', 'ok'), g: `his menu, after ${back} s`, gc: 'yes' });
      return b.fr;
    } });

  /* ---------- ndstop ---------- */
  nd('ndstop', {
    t: 'The clock of a clean stop', s: 'SIGTERM comes at second 0. Choose how long the old copy keeps taking guests, how long its longest request is, and when the platform loses its patience.',
    ctl: [['num', 'w', 'Seconds it says not ready and still serves', 0, 20, 0], ['num', 'q', 'Longest request in seconds', 1, 60, 8], ['num', 'k', 'Seconds until the platform kills', 5, 60, 30]],
    view: s => list([['new guests', s.a || 'come in', s.ac || 'ok'], ['guests inside', s.b || 'are served', s.bc || 'ok'], ['process', s.p || 'runs', s.pc || 'ok']]) + cols(head('Second') + out(String(s.t ?? 0), ''), head('Result') + out(s.r || 'not yet', s.cls)),
    steps(v) {
      const w = +v.w, q = +v.q, k = +v.k, b = builder(), lb = 5;
      b.add('SIGTERM arrives. The platform tells the load balancer at the same moment, but the news need up to 5 seconds.', { t: 0 });
      if (w < lb) b.add(w ? `The copy goes on for ${w} seconds and then closes the door. Some guests are still sent to it until second 5.` : 'The copy closes the door at once. The load balancer does not know it yet and still sends guests.', { a: 'run into a closed door', ac: 'bad', t: w });
      else b.add(`Ready says no, and the copy still serves everybody for ${w} seconds. By then no new guests are sent.`, { a: 'go to the other copies', t: w });
      const end = w + q;
      if (end > k) {
        b.add(`Somebody who came in last needs until second ${end}. At second ${k} the platform kills the process.`, { t: k, b: 'thrown out in the middle', bc: 'bad', p: 'killed', pc: 'bad' });
        b.add(`The patience must be longer than ${w} plus ${q} seconds. Set it to at least ${end + 5}.`, { r: 'requests were cut off', cls: 'no' }); return b.fr;
      }
      b.add(`The door is closed. Those who are inside are served to the end, at the latest until second ${end}.`, { t: end, b: 'all served' });
      b.add('Then the database is closed, and the process ends by itself.', { p: 'ended', pc: 'dim', r: w < lb ? 'nobody inside was hurt, but some stood at a closed door' : 'nobody noticed it', cls: w < lb ? 'no' : 'yes' });
      return b.fr;
    } });

  /* ---------- ndlag ---------- */
  nd('ndlag', {
    t: 'One thinks, all wait', s: 'At second 0 somebody asks for the big report. In the same second other guests want the menu, which takes 1 millisecond. Choose the numbers and the place of the work.',
    ctl: [['num', 'r', 'The report needs this many ms', 50, 3000, 800], ['num', 'n', 'Guests in the second after it', 1, 100, 20], ['seg', 'w', [['here', 'in the main thread'], ['slice', 'in slices of 20 ms'], ['worker', 'in a worker thread']], 'here']],
    view: s => list([['main thread', s.a || 'free', s.ac || ''], ['worker thread', s.b || 'none', s.bc || 'dim']]) + cols(head('Slowest guest waits') + out(s.g || 'not yet', s.gc), head('The report is ready') + out(s.q || 'not yet', '')) + (s.r ? out(s.r, s.cls) : ''),
    steps(v) {
      const r = +v.r, n = +v.n, b = builder(), late = Math.min(n, Math.max(1, Math.floor(n * Math.min(r, 1000) / 1000)));
      if (v.w === 'here') {
        b.add('The report begins in the main thread.', { a: 'adds up numbers', ac: 'bad' });
        b.add(`Guests arrive one after the other. Their requests lie in a list, and nobody looks at it for ${r} ms.`, { a: `adds up, ${late} ${late === 1 ? 'guest' : 'guests'} waiting` });
        b.add('The report is done, and now all of them are served in a row.', { a: 'free', ac: 'ok', q: `after ${r} ms`, g: `about ${r} ms`, gc: r > 200 ? 'no' : '' });
        b.add(`The menu takes 1 ms, and somebody waited ${r} ms for it. The processor was busy all the time, so it even looks well used.`, { r: `${late} of ${n} guests had to wait`, cls: r > 200 ? 'no' : '' }); return b.fr;
      }
      if (v.w === 'slice') {
        const parts = Math.ceil(r / 20);
        b.add(`The report is cut into ${parts} slices. After each one it lets the others go first.`, { a: `slice 1 of ${parts}`, ac: 'on' });
        b.add('A guest who comes in the middle of a slice waits until it ends, and then it is his turn.', { g: 'about 20 ms', gc: 'yes' });
        b.add(`The report is a little later than before, because it lets ${n} ${n === 1 ? 'guest' : 'guests'} pass.`, { a: 'free', ac: 'ok', q: `after about ${r + n} ms`, r: 'good, and you have to write the slices yourself', cls: 'yes' }); return b.fr;
      }
      b.add('A second thread starts, with a memory of its own. It gets a copy of the data.', { b: 'adds up numbers', bc: 'on', a: 'free', ac: 'ok' });
      b.add('The main thread goes on serving guests as if nothing had happened.', { g: 'about 1 ms', gc: 'yes' });
      b.add('The worker sends one message with the result.', { b: 'done', bc: 'ok', q: `after ${r} ms and the start of the thread`, r: 'nobody notices it, if there is a second core', cls: 'yes' });
      return b.fr;
    } });

  /* ---------- ndtrace ---------- */
  nd('ndtrace', {
    t: 'What the trace can tell', s: 'A request takes 1,000 ms. Choose what the trace records, and where the time really goes.',
    ctl: [['seg', 'd', [['http', 'only the request'], ['db', 'and the database'], ['own', 'and spans of your own']], 'http'], ['seg', 'w', [['sql', 'a slow query'], ['many', '200 quick queries'], ['code', 'a calculation in PriceService']], 'code']],
    view: s => head('The trace, bars show time') + (s.s || []).map(([n, a, w, c]) => `<div style="margin:.25rem 0"><small>${esc(n)}</small><div style="background:var(--md-surface-container-high,#e6e8f0);border-radius:.4rem;height:.8rem"><div style="margin-left:${a}%;width:${Math.max(w, 1)}%;height:100%;border-radius:.4rem;background:${c ? 'var(--md-error,#d33)' : 'var(--md-primary,#3b5bdb)'}"></div></div></div>`).join('') + out(s.r || 'waiting for the request', s.cls),
    steps(v) {
      const b = builder(), root = ['GET /dishes/:id, 1,000 ms', 0, 100, 0]; let sp = [root];
      b.add('The request is over. It took a whole second, and the guest complains.', { s: sp });
      if (v.d === 'http') { b.add('There is one bar, and it says what you knew already.', { s: sp }); b.add('Turn on the instrumentation of the database. It needs no change in your code.', { r: 'one second, no reason', cls: 'no' }); return b.fr; }
      sp = v.w === 'sql' ? [root, ['pg.query, 940 ms', 3, 94, 1]] : v.w === 'many' ? [root, ...[0, 1, 2, 3].map(i => [`pg.query ${i + 1} of 200, 4 ms`, 3 + i * 0.5, 0.4, 1]), ['196 more of the same, 784 ms', 5, 90, 1]] : [root, ['pg.query, 5 ms', 3, 0.5, 0]];
      b.add(v.w === 'sql' ? 'One query fills nearly the whole bar. Its text stands in the span.' : v.w === 'many' ? 'There are 200 thin bars in a row. Each is quick, and together they are the second.' : 'The query takes 5 ms. After it there is a large empty space, and nothing says what happened there.', { s: sp });
      if (v.w !== 'code') { b.add(v.w === 'sql' ? 'Now look at its plan. An index is probably missing.' : 'This is the picture of N plus 1. One query for all of them will do.', { r: v.w === 'sql' ? 'found, a slow query' : 'found, too many queries', cls: 'yes' }); if (v.d === 'own') b.add('Your own spans tell you in addition which method has sent them.', { s: [root, ['MenuRepository.find', 2, 96, 0], ...sp.slice(1)] }); return b.fr; }
      if (v.d === 'db') { b.add('The space is time in your own code. No library can know your methods, so give the important ones a span.', { r: 'a gap, somewhere in our code', cls: '' }); return b.fr; }
      b.add('Your own span fills the space. It is PriceService.quote, and it calculates.', { s: [...sp, ['PriceService.quote, 960 ms', 4, 96, 1]], r: 'found, a calculation', cls: 'yes' });
      return b.fr;
    } });

  /* ---------- ndroll ---------- */
  nd('ndroll', {
    t: 'A new version moves in', s: 'Old copies are replaced one after the other. Choose how many there are, whether the new version works, and whether the platform asks ready first.',
    ctl: [['num', 'n', 'Copies', 2, 6, 3], ['seg', 'v', [['ok', 'the new version works'], ['bad', 'the new version cannot reach the database']], 'bad'], ['seg', 'r', [['yes', 'wait for ready'], ['no', 'do not ask']], 'no']],
    view: s => pipe(s.c || []) + cols(head('Guests who get an error') + out(s.e || 'none', s.ec || 'yes'), head('The roll out') + out(s.r || 'not started', s.cls)),
    steps(v) {
      const n = +v.n, b = builder(), old = i => [`old ${i}`, 'ok'], neu = (i, k) => [`new ${i}`, k], C = (k, bad) => [...Array.from({ length: k }, (_, i) => neu(i + 1, bad ? 'bad' : 'on')), ...Array.from({ length: n - k }, (_, i) => old(k + i + 1))];
      b.add(`${n} old copies serve the guests.`, { c: C(0) });
      if (v.v === 'ok') {
        b.add('A new copy starts beside them. For a moment there is one more.', { c: [neu(1, 'dim'), ...C(0)], r: 'runs' });
        b.add(v.r === 'yes' ? 'It says that it is ready. Only now one old copy is stopped.' : 'Nobody asks it. An old copy is stopped at once, and guests are sent to a copy that is still starting.', { c: C(1), e: v.r === 'yes' ? 'none' : `about 1 of ${n}, for a few seconds`, ec: v.r === 'yes' ? 'yes' : 'no' });
        for (let k = 2; k <= n; k++) b.add(k < n ? `The same for number ${k}.` : 'The last old copy goes home.', { c: C(k) });
        b.add('While both versions ran side by side, they used the same database. Both must be able to live with its tables.', { r: 'done', cls: 'yes', e: v.r === 'yes' ? 'none' : 'a few at each step' }); return b.fr;
      }
      if (v.r === 'yes') {
        b.add('A new copy starts beside them. It cannot reach the database and says that it is not ready.', { c: [neu(1, 'bad'), ...C(0)], r: 'waits' });
        b.add('No old copy is stopped. The guests notice nothing.');
        b.add('After some minutes the platform reports that the roll out does not move. Somebody reads the log at his desk and not at night.', { r: 'stopped by itself', cls: 'yes' }); return b.fr;
      }
      for (let k = 1; k <= n; k++) b.add(k === 1 ? 'A new copy starts, and an old one is stopped at once. Nobody has asked if the new one works.' : k < n ? `Number ${k} follows.` : 'The last old copy is stopped.', { c: C(k, 1), e: k < n ? `${k} of ${n}` : 'all of them', ec: 'no', r: 'runs' });
      b.add('The platform reports success. Every copy is new, every process runs, and no guest gets anything.', { r: 'finished, and broken', cls: 'no' });
      return b.fr;
    } });

  /* ---------- ndstencil ---------- */
  nd('ndstencil', {
    t: 'What gets through the stencil', s: 'The handler returns a row from the database. The guest should see id, name and points. Choose what the row looks like, and which answers have a stencil.',
    ctl: [['num', 'x', 'More columns in the row', 0, 12, 3], ['seg', 'r', [['ok', 'the row is complete'], ['miss', 'the name is missing']], 'ok'], ['seg', 's', [['none', 'no stencil'], ['200', 'a stencil for 200 only'], ['all', 'a stencil for every status']], '200'], ['seg', 'c', [['200', 'status 200'], ['202', 'status 202']], '200']],
    view: s => head('What the handler returns') + pipe(s.a || []) + head('What the guest receives') + (s.b ? pipe(s.b) : out('nothing yet')) + (s.r ? out(s.r, s.cls) : ''),
    steps(v) {
      const x = +v.x, b = builder(), miss = v.r === 'miss', cut = v.s === 'all' || (v.s === '200' && v.c === '200');
      const more = ['passwordHash', 'phone', 'notes', 'cost', 'supplier', 'taxNumber', 'deletedAt', 'updatedBy', 'version', 'oldPrice', 'importId', 'margin'].slice(0, x), good = miss ? ['id', 'points'] : ['id', 'name', 'points'];
      const row = [...good.map(n => [n, 'on']), ...more.map(n => [n, 'dim'])];
      b.add(`The handler returns a row with ${row.length} columns. ${x ? `Only ${good.length} of them are for the guest.` : 'All of them are for the guest.'}`, { a: row });
      b.add(cut ? `Fastify looks for a stencil for the status ${v.c} and finds one.` : v.s === 'none' ? 'This route has no stencil. The whole object is turned into text.' : 'Fastify looks for a stencil for the status 202. There is one for 200 only, so nothing is held back.');
      if (cut && miss) {
        b.add('The stencil says that a name is required, and there is none. Fastify refuses to send half a picture.', { b: [['500 Internal Server Error', 'bad']] });
        b.add('The guest gets an error, and the mistake is found on the first day and not by an angry phone call.', { r: 'loud, and that is good', cls: '' }); return b.fr;
      }
      if (cut) b.add(`Id, name and points have a hole in the stencil. ${x ? `The other ${x === 1 ? 'one stays' : x + ' stay'} behind.` : 'Today nothing is held back, but tomorrow somebody adds a column.'}`, { b: good.map(n => [n, 'ok']), r: `${good.length} fields sent, ${x} held back`, cls: 'yes' });
      else b.add(`Everything goes out${x ? `, and ${more[0]} is among it` : ''}.${miss ? ' The missing name is not noticed either.' : ''}`, { b: [...good.map(n => [n, 'ok']), ...more.map(n => [n, 'bad'])], r: x ? `${x} ${x === 1 ? 'column' : 'columns'} too many, and no error anywhere` : miss ? 'an answer without a name, and no error' : 'right today, by luck', cls: x || miss ? 'no' : '' });
      if (x > 0 && !cut) b.add('No test fails, because all fields that the page needs are there. Only somebody who looks at the raw text will see it.');
      return b.fr;
    } });

  /* ---------- ndwalls ---------- */
  nd('ndwalls', {
    t: 'Who can see the decorator', s: 'A plugin adds something with decorate. Somebody in one of the rooms asks for it. Choose where it was added, and who asks.',
    ctl: [['seg', 'p', [['db', 'db, from a plugin of its own'], ['fp', 'db, the plugin is wrapped in fp()'], ['till', 'till, added in the office']], 'db'], ['seg', 'w', [['kitchen', 'the kitchen asks'], ['office', 'the office asks'], ['hall', 'the main hall asks']], 'kitchen']],
    view: s => list(s.n || [['main hall', '', ''], ['kitchen', 'inside the hall', ''], ['office', 'inside the hall', '']]) + head('The search') + pipe(s.q || [['not started', 'dim']]) + (s.r ? out(s.r, s.cls) : ''),
    steps(v) {
      const b = builder(), what = v.p === 'till' ? 'till' : 'db', home = v.p === 'fp' ? 'hall' : v.p === 'till' ? 'office' : 'db room', NM = { hall: 'main hall', kitchen: 'kitchen', office: 'office', 'db room': 'db room' };
      const rooms = (at, mark) => [['hall', 'the outer room'], ...(v.p === 'db' ? [['db room', 'inside the hall']] : []), ['kitchen', 'inside the hall'], ['office', 'inside the hall']].map(([k, t]) => [NM[k], k === home ? `has ${what}` : t, k === at ? mark : k === home ? 'ok' : '']);
      b.add(v.p === 'db' ? 'The plugin gets a room of its own, like every plugin. It puts db on the wall of this room.' : v.p === 'fp' ? 'The plugin is wrapped in fp(), so it gets no room. It puts db on the wall of the main hall.' : 'The office puts till on its own wall.', { n: rooms() });
      const path = v.w === 'hall' ? ['hall'] : [v.w, 'hall'], q = [];
      for (const [i, room] of path.entries()) {
        const hit = room === home; q.push([NM[room], hit ? 'ok' : 'bad']);
        b.add(`${i === 0 ? `${NM[room][0].toUpperCase()}${NM[room].slice(1)} looks at its own wall` : 'It goes out into the main hall and looks there'}. ${hit ? `There it is.` : `There is no ${what}.`}`, { n: rooms(room, hit ? 'ok' : 'bad'), q: [...q] });
        if (hit) { b.add(i ? 'What hangs in the hall can be seen from every room inside it.' : 'A room always sees its own things.', { r: `${what} is found`, cls: 'yes' }); return b.fr; }
      }
      const good = v.p === 'till';
      b.add(good ? 'The search goes only outwards and never into another room. Nobody outside the office can read the till, not even by mistake.' : 'The search goes only outwards and never into another room. The db hangs next door, and nobody can reach it.', { r: good ? 'undefined, as it should be' : `undefined, and the first request fails with 500`, cls: good ? 'yes' : 'no' });
      return b.fr;
    } });

  /* ---------- ndplace ---------- */
  nd('ndplace', {
    t: 'The same function in three places', s: 'The function takes a Request and gives a Response. Choose where it runs and what it needs besides.',
    ctl: [['seg', 'p', [['test', 'in a test'], ['node', 'three copies with Node.js'], ['edge', 'at the edge']], 'edge'], ['seg', 'w', [['pure', 'only the request'], ['count', 'counts visits in a variable'], ['after', 'writes a line after the answer']], 'count']],
    view: s => pipe(s.f || [['Request', ''], ['app.fetch', ''], ['Response', '']]) + list(s.n || []) + (s.r ? out(s.r, s.cls) : ''),
    steps(v) {
      const b = builder(), P = { test: 'The test makes a Request object and calls the function. There is no port and no network.', node: 'A small adapter takes the request from the socket of Node.js and makes a Request object of it.', edge: 'The provider has machines in many towns. The one nearest to the guest calls the function.' };
      b.add(P[v.p], { f: [['Request', 'on'], ['app.fetch', ''], ['Response', '']] });
      b.add('The function runs. For it, all three places look the same.', { f: [['Request', 'ok'], ['app.fetch', 'on'], ['Response', '']] });
      const done = { f: [['Request', 'ok'], ['app.fetch', 'ok'], ['Response', 'ok']] };
      if (v.w === 'pure') { b.add('A Response comes back. It depends only on the request and on the database.', { ...done, r: 'works in all three places', cls: 'yes' }); return b.fr; }
      if (v.w === 'count') {
        if (v.p === 'test') { b.add('The variable goes from 0 to 1, 2 and 3. In a test there is one process, and it lives as long as the test.', { ...done, n: [['this process', 'visits: 3', 'ok']], r: 'right, and it proves little', cls: '' }); return b.fr; }
        b.add(v.p === 'node' ? 'Three visits come in, and each lands at another copy. Each copy has a variable of its own.' : 'Three visits come from three towns. In each town another copy answers.', { ...done, n: [1, 2, 3].map(i => [v.p === 'node' ? `copy ${i}` : `town ${i}`, 'visits: 1', 'bad']) });
        if (v.p === 'edge') b.add('Some time later the provider needs the space and throws the copies away. The numbers go with them.', { n: [1, 2, 3].map(i => [`town ${i}`, 'gone', 'dim']) });
        b.add('Keep such a number in a store that all copies share, such as Redis or a database.', { r: v.p === 'edge' ? 'wrong, and then lost' : 'wrong, 1 in place of 3', cls: 'no' }); return b.fr;
      }
      b.add('The answer is sent. The line for the log is not written yet.', { ...done, n: [['the line', 'waiting', 'on']] });
      if (v.p === 'edge') { b.add('Once the answer is out, the provider may stop the function. The line can be lost, without an error.', { n: [['the line', 'cut off', 'bad']], r: 'give the promise to waitUntil, then the place waits for it', cls: 'no' }); return b.fr; }
      b.add(v.p === 'node' ? 'The process lives on, so the line is written. Only a deploy at this moment could stop it.' : 'The test may end before the line is written. Wait for it, or the test is flaky.', { n: [['the line', v.p === 'node' ? 'written' : 'perhaps', v.p === 'node' ? 'ok' : 'on']], r: v.p === 'node' ? 'works, with a clean stop' : 'works, if the test waits', cls: v.p === 'node' ? 'yes' : '' });
      return b.fr;
    } });

  /* ---------- ndshare ---------- */
  nd('ndshare', {
    t: 'How much does the framework weigh', s: 'A slow framework works 30 µs for each request and a quick one 10 µs. Choose how much your own code calculates, how long the database takes, and how many requests come.',
    ctl: [['num', 'o', 'Your own code, in µs', 0, 1000, 200], ['num', 'd', 'Waiting for the database, in ms', 0, 50, 5], ['num', 'r', 'Requests per second', 100, 40000, 1000]],
    view: s => cols(head('Slow framework') + list(s.a || []), head('Quick framework') + list(s.b || [])) + (s.r ? out(s.r, s.cls) : ''),
    steps(v) {
      const o = +v.o, d = +v.d, r = +v.r, b = builder(), ms = f => ((f + o) / 1000 + d).toFixed(2), load = f => (f + o) * r / 10000;
      const pct = x => `${x < 10 ? x.toFixed(1) : Math.round(x)} %`;
      b.add(`One request needs the framework, your code and the database. That is 30 + ${o} µs and ${d} ms on the left, 10 + ${o} µs and ${d} ms on the right.`, { a: [['work', `${30 + o} µs`, '']], b: [['work', `${10 + o} µs`, '']] });
      const g = (1 - ms(10) / ms(30)) * 100;
      b.add(`A guest waits ${ms(30)} ms or ${ms(10)} ms. The difference is ${pct(g)}, and always 0.02 ms.`, { a: [['work', `${30 + o} µs`, ''], ['the guest waits', `${ms(30)} ms`, 'on']], b: [['work', `${10 + o} µs`, ''], ['the guest waits', `${ms(10)} ms`, 'on']] });
      const A = load(30), B = load(10), c = x => x > 100 ? 'bad' : x > 70 ? 'on' : 'ok';
      b.add(`Now ${r} of them come in each second. The one main thread is busy for ${pct(A)} or ${pct(B)} of the time.`, { a: [['the guest waits', `${ms(30)} ms`, ''], ['the main thread is busy', pct(A), c(A)]], b: [['the guest waits', `${ms(10)} ms`, ''], ['the main thread is busy', pct(B), c(B)]] });
      const both = A > 100 && B > 100, one = A > 100 && B <= 100;
      b.add(both ? 'Both are overloaded. Another framework does not save you, less work or a second copy does.' : one ? 'This is the rare case in which the framework decides. The left one is overloaded and the right one just manages.' : A > 70 ? 'Both manage, and the left one has little room for a busy evening.' : 'Both have a lot of room. Choose by something else than speed.', { r: both ? 'look at your own code first' : one ? 'here the framework matters' : A > 70 ? 'measure it with your real routes' : 'no guest will notice', cls: both ? 'no' : one ? 'yes' : '' });
      return b.fr;
    } });

  /* ---------- ndpick ---------- */
  nd('ndpick', {
    t: 'Which one for your service', s: 'Answer three questions. Each answer takes something away, and the reason is shown.',
    ctl: [['seg', 'n', [['new', 'a new service'], ['old', 'an Express service that works']], 'new'], ['seg', 'w', [['own', 'own servers or containers'], ['edge', 'at the edge or in functions']], 'own'], ['seg', 't', [['few', 'one small team'], ['many', 'several teams, many parts']], 'few']],
    view: s => list(s.n || ['Express', 'Fastify', 'Hono', 'NestJS'].map(n => [n, '', ''])) + (s.r ? out(s.r, s.cls) : ''),
    steps(v) {
      const b = builder(), st = { Express: ['', ''], Fastify: ['', ''], Hono: ['', ''], NestJS: ['', ''] }, set = (n, t, c) => { st[n] = [t, c]; }, L = () => ({ n: Object.entries(st).map(([n, [t, c]]) => [n, t, c]) });
      b.add('At the start all four are possible. All of them can do the job.', L());
      if (v.n === 'old' && v.w === 'own') {
        set('Express', 'works today', 'ok'); b.add('The service works. A change must earn more than it costs, and speed alone seldom does.', L());
        if (v.t === 'few') b.add('A small team knows the code. Bring it to Express 5, add tests, and spend the weeks on something the guests can see.', { ...L(), r: 'stay with Express, version 5', cls: 'yes' });
        else { set('NestJS', 'for the parts that grow', 'on'); b.add('Several teams get in each other\'s way in one large Express app. Then the order that Nest brings is worth a move, one part after the other.', { ...L(), r: 'keep it, and move part by part behind a door', cls: 'yes' }); }
        return b.fr;
      }
      if (v.w === 'edge') {
        set('Express', 'made for the server of Node.js', 'dim'); set('Fastify', 'made for the server of Node.js', 'dim'); set('NestJS', 'large at the start, made for Node.js', 'dim'); set('Hono', 'needs only Request and Response', 'ok');
        b.add('At the edge a program starts often and should be small. Hono was made for this place.', L());
        b.add(v.n === 'old' ? 'Do not carry the whole old service there. Take one route that profits from being near, and let the rest stand.' : v.t === 'many' ? 'Agree on folders, names and one error shape yourselves, since Hono does not do it for you.' : 'A small team gets one file that runs in a test, at home and at the edge.', { ...L(), r: v.n === 'old' ? 'Hono for one route, the rest stays' : 'Hono', cls: 'yes' }); return b.fr;
      }
      set('Express', 'no schema, no types of its own', 'dim'); b.add('For a new service, checking and types should be there from the first day. Express leaves both to you.', L());
      if (v.t === 'many') { set('NestJS', 'one order for all teams', 'ok'); set('Fastify', 'possible, with your own rules', 'dim'); set('Hono', 'possible, with your own rules', 'dim'); b.add('Several teams need the same order everywhere. Somebody has to decide where things go, and Nest has already done it.', { ...L(), r: 'NestJS', cls: 'yes' }); }
      else { set('Fastify', 'schemas, plugins, log', 'ok'); set('Hono', 'small, and can move later', 'ok'); set('NestJS', 'much order for few people', 'dim'); b.add('A small team can go with either of the two. Fastify brings more for a server that runs for years. Hono is smaller and can move to another place.', { ...L(), r: 'Fastify, or Hono if you may move', cls: 'yes' }); }
      return b.fr;
    } });
})();
