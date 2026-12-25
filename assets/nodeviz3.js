/* ===== Animations for the last Node backend chapters (nest-test, nest-queues, nest-realtime-graphql, nest-ship, js-node-alt) =====
   Load after nodeviz.js: the helper nd() and the picture parts list, pipe, head, out and cols come from VIZ.nd.
   nest-test:             ndboundary (which test sees > instead of >=), ndswap (a guard behind APP_GUARD that is or is not replaced),
                          ndclean (four ways to clean a database between tests), ndflaky (many tests that fail now and then)
   nest-queues:           ndqueue (jobs that arrive and workers that take them, minute by minute), ndretry (does a job outlive an outage),
                          ndkill (a worker dies at a chosen moment), ndoutbox (order and message, three ways, a crash between),
                          ndcron (planned work on several servers)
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
})();
