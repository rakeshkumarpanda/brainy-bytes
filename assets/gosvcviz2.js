/* ===== Go services animations, second file: chapters go-svc-jobs, go-svc-ops and go-chi-echo (tools/go-build/svc-topics/).
   Built like assets/gosvcviz.js, which must load first (it gives the helpers GSV.t, GSV.cell, GSV.pl, GSV.last, GSV.D).
   Every widget carries its own question, rule and takeaway, so assets/why/golang.js needs no entry. Names start with gsv. ===== */

/* ================================================================ 3.1 background jobs */
(() => {
  const { t, cell, pl, last, D } = GSV;

  /* two systems must change: where the crash falls decides who is wrong */
  CW.trace('gsvout', {
    title: 'The power fails between two steps',
    sub: 'A transfer must be saved, and a mail must go out. Choose the way and the moment of the crash.',
    ask: 'You must post a letter and write in your diary that you posted it. What if you fall asleep between the two?',
    rule: 'WRITE THE FACT AND THE MESSAGE IN ONE TRANSACTION, SEND LATER',
    take: f => last(f).bad ? 'With two separate steps there is always a moment in which a crash leaves only one of them done.' : last(f).dup ? 'The outbox never forgets a message. It may send one twice, and a key for each message makes that harmless.' : last(f).way === 'box' ? 'Both rows are saved together or not at all, so the database and the mail agree in the end.' : 'Without a crash every way works. This is why the mistake is found so late.',
    W: 400, H: 290,
    params: [
      { k: 'way', label: 'The way', type: 'select', v: 'box', opts: [['mail', 'mail first, then commit'], ['commit', 'commit first, then mail'], ['box', 'outbox in the same transaction']] },
      { k: 'at', label: 'The crash comes', type: 'select', v: 'mid', opts: [['no', 'never'], ['mid', 'after the first step'], ['late', 'after the mail went out']] },
      { k: 'amt', label: 'Rupees', type: 'range', v: 30, min: 1, max: 90 }
    ],
    tips: [{ t: 'Commit first, crash after it: the money moved and nobody was told.', set: { way: 'commit', at: 'mid' }, play: true }, { t: 'Mail first, crash after it: a mail about a transfer that never happened.', set: { way: 'mail', at: 'mid' }, play: true }, { t: 'The outbox survives the same crash.', set: { way: 'box', at: 'mid' }, play: true }, { t: 'The outbox and a crash right after the mail: it goes out twice.', set: { way: 'box', at: 'late' }, play: true }],
    code: { go: '@begin tx, _ := pool.Begin(ctx)\n@save tx.Exec(ctx, insertTransfer)\n@box tx.Exec(ctx, insertOutbox)\n@commit tx.Commit(ctx)\n@mail send(message)\n@mark pool.Exec(ctx, markAsSent)' },
    frames(p) {
      const a = +p.amt, w = p.way, at = p.at, fr = [];
      const st = { tr: '', box: '', mails: 0 }, S = o => fr.push({ way: w, a, ...st, ...o });
      S({ line: 'begin', say: `Asha sends ${a} to Ravi. The service opens a transaction. Nothing is saved yet.`, calc: 'saved 0, mails 0' });
      st.tr = 'open'; S({ line: 'save', say: 'The transfer is written inside the open transaction. Nobody outside can see it.', calc: 'transfer: not committed' });
      if (w === 'mail') {
        st.mails = 1; S({ line: 'mail', say: 'The mail goes out now. No rollback can bring a mail back.', calc: 'mails = 1' });
        if (at !== 'no') { st.tr = ''; S({ crash: true, bad: true, line: 'commit', say: 'The machine loses power before the commit. The database undoes the transfer, but Ravi has already read the mail.', calc: 'transfers 0, mails 1 ✗' }); return fr; }
        st.tr = 'ok'; S({ line: 'commit', say: 'The commit succeeds. Transfer and mail agree, this time.', calc: 'transfers 1, mails 1 ✓' }); return fr;
      }
      if (w === 'commit') {
        st.tr = 'ok'; S({ line: 'commit', say: 'The commit makes the transfer final. The mail is only a plan in the memory of the program.', calc: 'transfers = 1' });
        if (at === 'mid') { S({ crash: true, bad: true, line: 'mail', say: 'The machine loses power, and the plan is gone with it. After the restart nothing says that a mail is missing.', calc: 'transfers 1, mails 0 ✗' }); return fr; }
        st.mails = 1; S({ line: 'mail', say: 'The mail goes out.', calc: 'transfers 1, mails 1 ✓' });
        if (at === 'late') S({ crash: true, line: 'mail', say: 'The machine loses power after the mail. This moment is harmless here, since both are done.', calc: 'transfers 1, mails 1 ✓' });
        return fr;
      }
      st.box = 'open'; S({ line: 'box', say: 'The message is written too, into the table outbox, in the same transaction.', calc: 'message: not committed' });
      st.tr = 'ok'; st.box = 'wait'; S({ line: 'commit', say: 'One commit saves both rows in the same instant. From now on the message cannot be lost.', calc: 'transfers 1, waiting 1' });
      if (at === 'mid') { S({ crash: true, line: 'commit', say: 'The machine loses power. The memory is empty, but both rows are on the disk.', calc: 'transfers 1, waiting 1' }); S({ line: 'mail', say: 'After the restart the worker looks into the outbox and finds one message that waits.', calc: 'waiting = 1' }); }
      st.mails = 1; S({ line: 'mail', say: 'The worker sends the mail.', calc: 'mails = 1' });
      if (at === 'late') {
        S({ crash: true, line: 'mark', say: 'The machine loses power before the worker can mark the row. The row still says waiting.', calc: 'waiting = 1, mails = 1' });
        st.mails = 2; S({ dup: true, line: 'mail', say: 'After the restart the worker sends the same message again. It has the same key, so the mail service can drop it.', calc: 'sent 2 times, key the same' });
      }
      st.box = 'sent'; S({ dup: at === 'late', line: 'mark', say: 'The row is marked as sent. The database and the mail agree.', calc: 'transfers 1, waiting 0 ✓' });
      return fr;
    },
    paint(z, f) {
      t(z, 'the database', 8, 16, { b: true, c: 'ink2' }); t(z, 'the mail service', 276, 16, { b: true, c: 'ink2', w: 116 });
      const N = { '': 'no row', open: 'not committed', ok: 'saved', wait: 'waiting', sent: 'sent' };
      cell(z, 8, 30, 220, 62, 'transfers', f.tr === 'ok' ? 'green' : f.tr ? 'orange' : f.bad ? 'red' : '', { on: f.tr === 'ok', dash: f.tr === 'open' ? [5, 4] : undefined, sub: f.tr ? `${f.a} rupees, ${N[f.tr]}` : 'no row' });
      if (f.way === 'box') cell(z, 8, 106, 220, 62, 'outbox', f.box === 'sent' ? 'green' : f.box === 'wait' ? 'cv' : f.box ? 'orange' : '', { on: f.box === 'wait', dash: f.box === 'open' ? [5, 4] : undefined, sub: f.box ? 'one mail, ' + N[f.box] : 'no row' });
      else t(z, 'no outbox: the plan is only in memory', 8, 136, { c: 'ink2', w: 230 });
      cell(z, 272, 30, 120, 138, pl(f.mails, 'mail'), f.bad ? 'red' : f.mails ? 'green' : '', { on: f.mails > 0, sub: f.mails === 2 ? 'same key twice' : f.mails ? 'gone out' : 'nothing yet' });
      if (f.mails) D.arrow(z.g, 230, 99, 270, 99, z.col[f.bad ? 'red' : 'green'], 2.4);
      cell(z, 8, 196, 384, 60, f.crash ? 'the machine has no power' : 'the service runs', f.crash ? 'red' : 'cv', { on: f.crash, sub: f.crash ? 'its memory is empty now' : 'its memory holds the plan' });
    }
  });

  /* several workers, one table: how the lock decides who gets what */
  CW.trace('gsvskip', {
    title: 'Three workers share one list',
    sub: 'Every worker asks for the oldest open message. Choose the lock and watch who gets which row.',
    ask: 'Three waiters reach for the same list of orders. How do they avoid serving one table three times?',
    rule: 'LOCK THE ROW YOU TAKE, SKIP THE ROWS THAT OTHERS HOLD',
    take: f => last(f).twice ? 'Without a lock all workers read the same oldest row, and the work is done several times.' : last(f).lock === 'upd' ? 'FOR UPDATE is safe, but all workers queue behind the same row. More workers bring nothing.' : 'With SKIP LOCKED each worker gets his own row, and the time is divided by the number of workers.',
    W: 400, H: 290,
    params: [
      { k: 'lock', label: 'End of the SELECT', type: 'select', v: 'skip', opts: [['no', 'no lock'], ['upd', 'FOR UPDATE'], ['skip', 'FOR UPDATE SKIP LOCKED']] },
      { k: 'n', label: 'Messages', type: 'range', v: 6, min: 1, max: 8 },
      { k: 'w', label: 'Workers', type: 'range', v: 3, min: 1, max: 4 }
    ],
    tips: [{ t: 'No lock: everybody sends the same message.', set: { lock: 'no', n: 4, w: 3 }, play: true }, { t: 'FOR UPDATE: right, but one after the other.', set: { lock: 'upd', n: 4, w: 3 }, play: true }, { t: 'SKIP LOCKED: right and side by side.', set: { lock: 'skip', n: 6, w: 3 }, play: true }],
    code: { go: 'SELECT id FROM outbox\n@take WHERE sent_at IS NULL\n@take ORDER BY id LIMIT 1\n@lock FOR UPDATE SKIP LOCKED\n@work // send the message\n@done UPDATE outbox SET sent_at = now()' },
    frames(p) {
      const n = +p.n, w = +p.w, L = p.lock, fr = [], sent = Array(n).fill(0); let round = 0;
      const S = o => fr.push({ n, w, lock: L, sent: sent.slice(), has: Array(w).fill(null), wait: false, twice: sent.some(x => x > 1), ms: round * 50, ...o });
      S({ say: `${pl(n, 'message')} wait${n === 1 ? 's' : ''} in the table, and ${pl(w, 'worker')} start${w === 1 ? 's' : ''} at the same moment. Sending takes 50 ms.`, calc: `${n} open` });
      while (sent.some(x => !x)) {
        const open = sent.map((x, i) => x ? -1 : i).filter(i => i >= 0), has = Array(w).fill(null);
        if (L === 'skip') for (let i = 0; i < w && i < open.length; i++) has[i] = open[i];
        else if (L === 'upd') has[round % w] = open[0];
        else has.fill(open[0]);
        const c = has.filter(x => x !== null).length, o1 = open[0] + 1;
        S({ has, wait: L === 'upd' && w > 1, line: L === 'no' ? 'take' : ['take', 'lock'], say: L === 'no' ? (w > 1 ? `All ${w} workers ask for the oldest open row and all get message ${o1}. Nothing tells them about each other.` : `The only worker takes message ${o1}.`) : L === 'upd' ? `Worker ${round % w + 1} locks message ${o1}. ${w > 1 ? 'The others want the same row and must wait for the lock.' : 'There is nobody to wait.'}` : c > 1 ? `Each worker skips the rows that are locked. ${c} workers hold ${c} different messages.` : `One worker takes message ${has[0] + 1}. ${w > 1 ? 'Nothing is left for the others.' : 'There is no other worker.'}`, calc: `round ${round + 1}: ${c} at work` });
        round++; has.forEach(x => { if (x !== null) sent[x]++; });
        S({ line: ['work', 'done'], say: L === 'no' && w > 1 ? `After ${round * 50} ms message ${o1} has been sent ${w} times. The customer gets ${w} mails.` : `After ${round * 50} ms ${c === 1 ? 'the message is' : 'the messages are'} sent and marked. The locks are gone.`, calc: `${sent.filter(x => x).length} of ${n} sent, ${round * 50} ms` });
      }
      S({ say: L === 'no' && w > 1 ? `Finished after ${round * 50} ms. The workers sent ${n * w} mails for ${pl(n, 'message')}.` : `Finished after ${round * 50} ms, and every message went out once.`, calc: `${pl(n, 'message')}, ${pl(sent.reduce((a, b) => a + b, 0), 'mail')}` });
      return fr;
    },
    paint(z, f) {
      t(z, 'the table outbox', 8, 16, { b: true, c: 'ink2' }); t(z, f.ms + ' ms', 392, 16, { a: 'right', b: true });
      for (let i = 0; i < f.n; i++) {
        const h = f.has.filter(x => x === i).length, s = f.sent[i];
        cell(z, 8 + (i % 4) * 97, 30 + Math.floor(i / 4) * 58, 92, 50, 'message ' + (i + 1), s > 1 ? 'red' : s ? 'green' : h > 1 ? 'red' : h ? 'cv' : '', { on: h > 0, sub: s ? `sent ${s === 1 ? 'once' : s + ' times'}` : h ? (f.lock === 'no' ? 'read by ' + h : 'locked') : 'open' });
      }
      t(z, 'the workers', 8, 168, { b: true, c: 'ink2' });
      const w = (384 - 6 * (f.w - 1)) / f.w;
      f.has.forEach((x, i) => cell(z, 8 + i * (w + 6), 182, w, 62, 'worker ' + (i + 1), x !== null ? 'cv' : f.wait ? 'orange' : '', { on: x !== null, sub: x !== null ? 'has message ' + (x + 1) : f.wait ? 'waits for the lock' : 'free' }));
    }
  });

  /* the life of one job with failures and pauses */
  CW.trace('gsvretry', {
    title: 'A job that fails, waits and tries again',
    sub: 'The mail service is broken for some time. Choose how long, and how many tries the job may have.',
    ask: 'You ring at a door and nobody opens. When do you ring again, and when do you give up?',
    rule: 'WAIT n × n × n × n SECONDS AFTER FAILURE NUMBER n',
    take: f => last(f).state === 'discarded' ? 'The job used up its tries before the service came back. It is kept as discarded, so that a person can look at it.' : last(f).state === 'cancelled' ? 'A trouble that never passes should end at once. Return river.JobCancel for it.' : 'The pauses grow quickly. A short trouble costs seconds, and a long one does not flood the broken service.',
    W: 400, H: 290,
    params: [
      { k: 'down', label: 'The service is broken for (seconds)', type: 'range', v: 60, min: 0, max: 900, step: 10 },
      { k: 'max', label: 'MaxAttempts', type: 'range', v: 5, min: 1, max: 7 },
      { k: 'err', label: 'The error', type: 'select', v: 'busy', opts: [['busy', '503 busy (it will pass)'], ['addr', 'no such address (it never passes)']] }
    ],
    tips: [{ t: 'Broken for one minute: the fourth try works.', set: { down: 60, max: 5, err: 'busy' }, play: true }, { t: 'Broken for 15 minutes with 5 tries: too few.', set: { down: 900, max: 5, err: 'busy' }, play: true }, { t: 'A wrong address: cancel at once.', set: { down: 60, max: 5, err: 'addr' }, play: true }],
    code: { go: '@run err := worker.Work(ctx, job)\n@ok err == nil    // completed\n@cancel JobCancel     // cancelled\n@disc attempt == max // discarded\n@wait otherwise retry after\n@wait attempt^4 seconds' },
    frames(p) {
      const down = +p.down, max = +p.max, fr = [], tries = []; let now = 0;
      const F = s => s < 60 ? `${s} s` : `${Math.floor(s / 60)} min ${s % 60} s`;
      const S = o => fr.push({ down, max, now, tries: tries.slice(), F, ...o });
      S({ state: 'available', say: 'The job waits in the table. A worker will take it in a moment.', calc: 'attempt 0' });
      for (let n = 1; n <= max; n++) {
        S({ state: 'running', line: 'run', say: `${n === 1 ? 'The first try starts.' : `Try ${n} starts, ${F(now)} after the first one.`} The worker calls the mail service.`, calc: `try ${n} at ${F(now)}` });
        if (p.err === 'addr') { tries.push([n, now, false]); S({ state: 'cancelled', line: 'cancel', say: 'The service says that the address does not exist. A second try would hear the same, so the worker cancels the job.', calc: 'cancelled after 1 try' }); return fr; }
        if (now >= down) { tries.push([n, now, true]); S({ state: 'completed', line: 'ok', say: `The service answers. The job is completed after ${pl(n, 'try', 'tries')}.`, calc: `completed at ${F(now)} ✓` }); return fr; }
        tries.push([n, now, false]);
        if (n === max) { S({ state: 'discarded', line: 'disc', say: `The service still answers 503. This was try ${n} of ${max}, so the job is discarded.`, calc: `discarded at ${F(now)} ✗` }); return fr; }
        const w = n ** 4; S({ state: 'retryable', line: 'wait', say: `The service answers 503. After failure ${n} the job waits ${n} × ${n} × ${n} × ${n} = ${pl(w, 'second')}.`, calc: `next try at ${F(now + w)}` }); now += w;
      }
      return fr;
    },
    paint(z, f) {
      t(z, 'the state of the job', 8, 16, { b: true, c: 'ink2' }); t(z, f.F(f.now), 392, 16, { a: 'right', b: true });
      const C = { available: 'cv', running: 'orange', retryable: 'orange', completed: 'green', discarded: 'red', cancelled: 'red' };
      ['available', 'running', 'retryable', 'completed', 'discarded', 'cancelled'].forEach((s, i) => cell(z, 8 + (i % 3) * 130, 28 + Math.floor(i / 3) * 44, 124, 38, s, f.state === s ? C[s] : '', { on: f.state === s }));
      t(z, 'the tries', 8, 136, { b: true, c: 'ink2' });
      for (let i = 0; i < f.max; i++) { const r = f.tries[i], w = (384 - 5 * (f.max - 1)) / f.max; cell(z, 8 + i * (w + 5), 150, w, 54, r ? (r[2] ? 'ok' : 'failed') : i + 1, r ? (r[2] ? 'green' : 'red') : '', { sub: r ? 'at ' + r[1] + ' s' : f.max > 5 ? ' ' : 'not used', dash: r ? undefined : [4, 3] }); }
      cell(z, 8, 226, 384, 44, f.now >= f.down ? 'the mail service works again' : `the mail service is broken until ${f.F(f.down)}`, f.now >= f.down ? 'green' : 'red');
    }
  });

  /* the same request twice, with a key */
  CW.trace('gsvkey', {
    title: 'The same payment arrives twice',
    sub: 'The phone lost the answer and sends the transfer again. Choose the keys and how far the first request has come.',
    ask: 'You tell the bank by post to send 30 rupees, hear nothing and write again. How does the bank know that it is one wish and not two?',
    rule: 'ONE KEY FOR ONE WISH, AND THE DATABASE KEEPS KEYS UNIQUE',
    take: f => last(f).bad || last(f).luck ? 'Without the same key two equal requests are two wishes, and the server cannot tell them apart.' : last(f).fresh ? 'A failed transfer gives its key back, so the second request is a real new try.' : 'The second request found its key in the table and only got the old answer.',
    W: 400, H: 290,
    params: [
      { k: 'key', label: 'The second request has', type: 'select', v: 'same', opts: [['same', 'the same key'], ['none', 'no key at all'], ['new', 'a new key']] },
      { k: 'when', label: 'It arrives', type: 'select', v: 'after', opts: [['after', 'after the first one ended'], ['during', 'while the first one runs']] },
      { k: 'bal', label: 'Asha has', type: 'range', v: 100, min: 0, max: 200, step: 10 },
      { k: 'amt', label: 'Rupees', type: 'range', v: 30, min: 10, max: 100, step: 10 }
    ],
    tips: [{ t: 'The same key: the money moves once.', set: { key: 'same', when: 'after', bal: 100, amt: 30 }, play: true }, { t: 'Both at the same moment: the second one waits.', set: { key: 'same', when: 'during', bal: 100, amt: 30 }, play: true }, { t: 'No key: the money moves twice.', set: { key: 'none', when: 'after', bal: 100, amt: 30 }, play: true }, { t: 'Too little money: the key becomes free again.', set: { key: 'same', when: 'after', bal: 20, amt: 30 }, play: true }],
    code: { go: '@claim INSERT INTO transfers ...\n@claim ON CONFLICT DO NOTHING\n@old // no row: read the old one\n@old SELECT * FROM transfers ...\n@move UPDATE accounts ...\n@commit COMMIT' },
    frames(p) {
      const amt = +p.amt, same = p.key === 'same', dur = p.when === 'during', fr = []; let bal = +p.bal; const rows = [];
      const k2 = same ? 'k1' : p.key === 'new' ? 'k2' : 'none', k1 = p.key === 'none' ? 'none' : 'k1';
      const S = o => fr.push({ bal, rows: rows.map(r => ({ ...r })), k1, k2, a: '', b: '', ...o });
      S({ a: 'sent', say: `Request 1 asks to move ${amt} rupees. ${k1 === 'none' ? 'It carries no key.' : 'The phone made up the key k1 for this wish.'}`, calc: `Asha has ${bal}` });
      rows.push({ k: k1, st: 'open' }); S({ a: 'works', line: 'claim', say: k1 === 'none' ? 'The server writes the transfer. Without a key there is nothing to compare.' : 'The server writes the transfer with its key first. The key is free, so the row goes in.', calc: `row 1: ${k1}` });
      const wait = dur && same;
      if (dur) S({ a: 'works', b: wait ? 'waits' : 'sent', line: 'claim', say: wait ? 'Request 2 arrives with k1. PostgreSQL sees an unfinished row with this key and lets request 2 wait.' : 'Request 2 arrives. It has no key in common with request 1, so nothing holds it back.', calc: wait ? 'request 2 waits' : 'request 2 will run on its own' });
      const ok1 = bal >= amt;
      if (ok1) { bal -= amt; rows[0].st = 'ok'; S({ a: '201', b: wait ? 'waits' : dur ? 'sent' : '', line: ['move', 'commit'], say: `The money moves, and the commit saves everything. ${dur ? 'Request 1 is done.' : 'The answer gets lost on the way to the phone.'}`, calc: `Asha has ${bal}` }); }
      else { rows.pop(); S({ a: '422', b: wait ? 'waits' : dur ? 'sent' : '', line: 'move', say: 'There is too little money. The transaction is undone, and the row with its key disappears too.', calc: 'rows = 0, key free' }); }
      if (!dur) S({ a: ok1 ? '201' : '422', b: 'sent', say: `The phone heard nothing and sends the wish again${same ? ', with the same key k1' : p.key === 'new' ? ', and by mistake it makes up a new key' : ''}.`, calc: 'request 2 arrives' });
      if (same && ok1) { S({ a: '201', b: '201 again', line: ['claim', 'old'], say: 'The key is taken, so the insert does nothing. The server reads the old transfer and sends the old answer.', calc: `moved once, Asha has ${bal} ✓` }); return fr; }
      const ok2 = bal >= amt;
      if (ok2) { bal -= amt; rows.push({ k: k2, st: 'ok' }); S({ a: '201', b: '201', bad: true, line: ['claim', 'move', 'commit'], say: `For the server this is a new wish. It moves ${amt} rupees a second time.`, calc: `moved twice, Asha has ${bal} ✗` }); }
      else S({ a: ok1 ? '201' : '422', b: '422', fresh: !ok1 && same, luck: !same, line: ['claim', 'move'], say: ok1 ? 'For the server this is a new wish. Only the lack of money stops it this time.' : same ? 'The key is free, so the server tries again. There is still too little money.' : 'For the server this is a new wish. There is too little money for it as well.', calc: `Asha has ${bal}` });
      return fr;
    },
    paint(z, f) {
      const C = s => s.startsWith('201') ? 'green' : s === '422' ? 'red' : s === 'waits' ? 'orange' : s ? 'cv' : '';
      cell(z, 8, 12, 188, 60, 'request 1, ' + (f.k1 === 'none' ? 'no key' : 'key ' + f.k1), C(f.a), { on: !!f.a, sub: f.a });
      cell(z, 204, 12, 188, 60, 'request 2, ' + (f.k2 === 'none' ? 'no key' : 'key ' + f.k2), f.b ? (f.bad ? 'red' : C(f.b)) : '', { on: !!f.b, sub: f.b || 'not here yet' });
      t(z, 'the table transfers', 8, 98, { b: true, c: 'ink2' });
      for (let i = 0; i < 2; i++) { const r = f.rows[i]; cell(z, 8, 112 + i * 48, 384, 42, r ? `transfer ${i + 1}, key ${r.k}, ${r.st === 'ok' ? 'saved' : 'not committed'}` : 'no row', r ? (i && f.bad ? 'red' : r.st === 'ok' ? 'green' : 'orange') : '', { dash: r && r.st !== 'ok' ? [5, 4] : undefined }); }
      cell(z, 8, 224, 384, 48, 'Asha has ' + f.bal + ' rupees', f.bad ? 'red' : 'cv', { on: true });
    }
  });

  /* closing time of the workers */
  CW.trace('gsvdrain', {
    title: 'Closing time for the workers',
    sub: 'Two workers are busy when the deploy begins, and one more job waits. Choose how long the jobs need and how patient you are.',
    ask: 'A bakery closes at six, and two cakes are still in the oven. Do you wait for them, or do you pull them out raw?',
    rule: 'FETCH NOTHING NEW, LET THE RUNNING JOBS END, THEN CANCEL',
    take: f => last(f).killed ? 'The platform pulled the plug before the program was done. The job stays marked as running until River rescues it, by default after an hour.' : last(f).cut ? 'The long job was told to stop, and it goes back into the table. No job was lost.' : 'All running jobs could end, and the waiting job stays in the table for the next program.',
    W: 400, H: 290,
    params: [
      { k: 'a', label: 'Job A needs (seconds more)', type: 'range', v: 3, min: 1, max: 60 },
      { k: 'b', label: 'Job B needs (seconds more)', type: 'range', v: 20, min: 1, max: 60 },
      { k: 'soft', label: 'SoftStopTimeout (seconds)', type: 'range', v: 10, min: 1, max: 60 },
      { k: 'kill', label: 'The platform kills after (seconds)', type: 'range', v: 30, min: 5, max: 60, step: 5 }
    ],
    tips: [{ t: 'Job B is too long: it is told to stop.', set: { a: 3, b: 20, soft: 10, kill: 30 }, play: true }, { t: 'Both end in time.', set: { a: 3, b: 8, soft: 10, kill: 30 }, play: true }, { t: 'More patience than the platform has: the plug is pulled.', set: { a: 3, b: 50, soft: 45, kill: 30 }, play: true }],
    code: { go: '@sig serve(r)        // SIGTERM\n@stop jobs.Stop(ctx)  // drain\n@soft SoftStopTimeout // cancel\n@end log.Print("workers stopped")' },
    frames(p) {
      const n = { A: +p.a, B: +p.b }, soft = +p.soft, kill = +p.kill, fr = [], st = { A: 'running', B: 'running', C: 'available' };
      const S = (now, o) => fr.push({ now, soft, kill, st: { ...st }, n, ...o });
      S(0, { line: 'sig', say: 'The platform sends SIGTERM. The web server stops first, so no new jobs are born.', calc: '2 running, 1 waiting' });
      S(0, { line: 'stop', say: 'Stop is called. The workers finish what they hold and fetch nothing new, so job C stays in the table.', calc: 'job C: available' });
      const ev = Object.entries(n).sort((x, y) => x[1] - y[1]), lim = Math.min(soft, kill);
      for (const [j, s] of ev) if (s <= lim) { st[j] = 'completed'; S(s, { line: 'stop', say: `After ${pl(s, 'second')} job ${j} is finished and marked as completed.`, calc: `job ${j} ✓ at ${s} s` }); }
      const left = Object.keys(n).filter(j => st[j] === 'running');
      if (!left.length) { S(Math.max(n.A, n.B), { line: 'end', say: 'No worker holds a job any more. Stop returns, and the program ends.', calc: 'nothing lost ✓' }); return fr; }
      if (kill <= soft) { S(kill, { killed: true, line: 'soft', say: `After ${kill} seconds the platform loses patience and kills the process. Nobody could put job ${left.join(' and ')} back.`, calc: `job ${left.join(', ')}: still marked running ✗` }); return fr; }
      left.forEach(j => { st[j] = 'retry'; });
      S(soft, { cut: true, line: 'soft', say: `After ${pl(soft, 'second')} the patience is over. The context of job ${left.join(' and ')} is cancelled, the worker returns an error and River plans a new try.`, calc: `job ${left.join(', ')}: goes back` });
      S(soft, { cut: true, line: 'end', say: 'Stop returns, and the program ends. The next program takes the jobs that are left.', calc: 'nothing lost ✓' });
      return fr;
    },
    paint(z, f) {
      t(z, `${f.now} s after SIGTERM`, 8, 16, { b: true });
      const X = s => 126 + Math.min(1, s / 60) * 262, C = { running: 'orange', completed: 'green', available: '', retry: 'cv' };
      ['A', 'B', 'C'].forEach((j, i) => {
        const y = 34 + i * 58; t(z, 'job ' + j, 8, y + 13, { b: true });
        if (j === 'C') { t(z, 'waits in the table', 8, y + 32, { c: 'ink2', w: 112 }); cell(z, 126, y, 262, 44, '', '', { dash: [4, 3] }); return; }
        const s = f.st[j]; cell(z, 126, y, 262, 44, '', '', {}); cell(z, 126, y, Math.max(8, X(Math.min(f.now, f.n[j])) - 126), 44, '', f.killed && s === 'running' ? 'red' : C[s], { on: true });
        t(z, s === 'completed' ? 'completed' : s === 'retry' ? 'back in the table' : f.killed ? 'killed' : `needs ${f.n[j]} s`, 8, y + 32, { c: 'ink2', w: 112 });
      });
      [[f.soft, 'cv', 'patience ' + f.soft + ' s', 226], [f.kill, 'red', 'kill ' + f.kill + ' s', 252]].forEach(([s, c, n, y]) => { D.line(z.g, X(s), 28, X(s), y - 9, z.col[c], 2); t(z, n, Math.min(X(s), 350), y, { a: 'center', b: true, c }); });
    }
  });
})();

/* ================================================================ 3.2 operating a service */
(() => {
  const { t, cell, pl, last, D } = GSV;

  /* 100 requests fall into buckets, then a percentile is read from the counts */
  CW.trace('gsvhist', {
    title: 'What a histogram knows about 100 requests',
    sub: 'Most requests are quick and some are slow. Watch how the times become counts, and how the 95 percent line is read from them.',
    ask: 'A post office only notes how many people waited less than 1, 5 or 10 minutes. Can it still say how long the unlucky ones waited?',
    rule: 'THE AVERAGE HIDES THE SLOW ONES, THE P95 SHOWS THEM',
    take: f => last(f).inf ? 'Above the last border the histogram knows nothing. Choose borders around the times that you promise.' : last(f).p95 > last(f).avg * 1.5 ? 'The average looks harmless while one in twenty guests waits much longer. So watch the p95.' : last(f).avg > 99 ? 'Here the average is high too, because so many requests are slow.' : 'With few slow requests the p95 stays low. A p99 would still find them.',
    W: 400, H: 290,
    params: [
      { k: 'slow', label: 'Slow requests of 100', type: 'range', v: 8, min: 0, max: 50 },
      { k: 'ms', label: 'Time of a slow one (ms)', type: 'range', v: 800, min: 100, max: 3000, step: 100 },
      { k: 'fast', label: 'Time of a quick one (ms)', type: 'range', v: 20, min: 5, max: 90, step: 5 }
    ],
    tips: [{ t: '8 slow ones: the average is 82 ms, the p95 lies above half a second.', set: { slow: 8, ms: 800, fast: 20 }, play: true }, { t: 'Only 3 slow ones: the p95 does not see them.', set: { slow: 3, ms: 800, fast: 20 }, play: true }, { t: '3 seconds: above the last border.', set: { slow: 8, ms: 3000, fast: 20 }, play: true }],
    code: { go: 'Buckets: []float64{\n@fill   0.01, 0.05, 0.1, 0.5, 1}\n@fill h.Observe(seconds)\n@sum // cumulative counts\n@avg avg = sum / count\n@p histogram_quantile(0.95, ...)' },
    frames(p) {
      const s = +p.slow, ms = +p.ms, q = +p.fast, B = [10, 50, 100, 500, 1000, Infinity], n = Array(6).fill(0), fr = [];
      const at = x => B.findIndex(b => x <= b), N = i => B[i] === Infinity ? 'above 1000 ms' : `up to ${B[i]} ms`;
      const S = o => fr.push({ n: n.slice(), avg: 0, p95: 0, ...o });
      S({ say: 'The histogram has five borders and six empty counters. It never stores a single time.', calc: '6 counters' });
      n[at(q)] += 100 - s; S({ hi: at(q), line: 'fill', say: `${pl(100 - s, 'quick request')} of ${q} ms fall${100 - s === 1 ? 's' : ''} into the counter ${N(at(q))}.`, calc: `${N(at(q))}: ${100 - s}` });
      if (s) { n[at(ms)] += s; S({ hi: at(ms), line: 'fill', say: `${pl(s, 'slow request')} of ${ms} ms fall${s === 1 ? 's' : ''} into the counter ${N(at(ms))}.`, calc: `${N(at(ms))}: ${n[at(ms)]}` }); }
      const avg = Math.round(((100 - s) * q + s * ms) / 100);
      S({ avg, line: 'avg', say: `The average is (${100 - s} × ${q} + ${s} × ${ms}) / 100 = ${avg} ms. ${s && ms > avg * 2 ? 'Nobody really waited so long, it is a mix of two groups.' : 'It describes the crowd, not the unlucky ones.'}`, calc: `average ${avg} ms` });
      let c = 0, i = 0; while (c + n[i] < 95) c += n[i++];
      const inf = B[i] === Infinity, lo = i ? B[i - 1] : 0, v = inf ? 1000 : Math.round(lo + (B[i] - lo) * (95 - c) / n[i]);
      S({ avg, hi: i, line: ['sum', 'p'], say: `Count from the left until 95 requests are reached. That happens in the counter ${N(i)}.`, calc: `${c} before, ${n[i]} inside` });
      S({ avg, hi: i, p95: v, inf, line: 'p', say: inf ? 'This counter has no upper border. All we can say is more than 1000 ms, and Prometheus answers with the last border.' : `Inside the counter the value is only estimated: ${lo} + ${B[i] - lo} × ${95 - c} / ${n[i]} = ${v} ms.`, calc: `p95 ${inf ? 'above' : 'about'} ${v} ms` });
      return fr;
    },
    paint(z, f) {
      const L = ['10', '50', '100', '500', '1000', 'more'];
      f.n.forEach((n, i) => { const x = 8 + i * 65, h = n * 1.5; MLZ.rr(z.g, x, 180 - h, 58, Math.max(h, 2), 4, { fill: z.col[f.hi === i ? 'orange' : 'cv'], stroke: z.col.line }); t(z, n, x + 29, 170 - h, { a: 'center', b: true }); t(z, L[i], x + 29, 196, { a: 'center', c: 'ink2' }); });
      t(z, 'the upper border of each counter in ms', 200, 216, { a: 'center', c: 'ink2' });
      cell(z, 8, 234, 188, 48, f.avg ? f.avg + ' ms' : 'average', f.avg ? 'cv' : '', { sub: f.avg ? 'average' : 'not yet' });
      cell(z, 204, 234, 188, 48, f.p95 ? (f.inf ? 'more than ' : 'about ') + f.p95 + ' ms' : 'p95', f.p95 ? (f.p95 > 500 || f.inf ? 'red' : 'green') : '', { on: !!f.p95, sub: f.p95 ? '95 of 100 are quicker' : 'not yet' });
    }
  });

  /* labels multiply */
  CW.trace('gsvcard', {
    title: 'How many series one metric makes',
    sub: 'Each new combination of label values is a series of its own that must be stored. Choose the labels.',
    ask: 'A shop counts its sales by day. What happens to the list when it also notes the name of each customer?',
    rule: 'SERIES = THE PRODUCT OF ALL LABEL VALUES',
    take: f => last(f).total > 100000 ? 'A label with a user or an order number has no end. Such details belong into logs and traces.' : 'Labels with a few fixed values are cheap, and they answer most questions.',
    W: 400, H: 290,
    params: [
      { k: 'r', label: 'Routes', type: 'range', v: 20, min: 1, max: 60 },
      { k: 's', label: 'Status codes', type: 'range', v: 5, min: 1, max: 12 },
      { k: 'b', label: 'Kind', type: 'select', v: 'h', opts: [['c', 'counter (1 series)'], ['h', 'histogram, 5 borders (8 series)']] },
      { k: 'u', label: 'One more label', type: 'select', v: '1', opts: [['1', 'none'], ['3', 'copy of the service (3)'], ['10000', 'user id (10,000 users)']] }
    ],
    tips: [{ t: 'A histogram by route and status.', set: { r: 20, s: 5, b: 'h', u: '1' }, play: true }, { t: 'The same with the user id: millions.', set: { r: 20, s: 5, b: 'h', u: '10000' }, play: true }, { t: 'A plain counter stays small.', set: { r: 20, s: 5, b: 'c', u: '3' }, play: true }],
    code: { go: 'prometheus.NewHistogramVec(opts,\n@r   []string{"route",\n@s   "status",\n@u   "user"})\n@b // each has 5 borders + Inf,\n@b // a sum and a count' },
    frames(p) {
      const r = +p.r, s = +p.s, b = p.b === 'h' ? 8 : 1, u = +p.u, F = n => n.toLocaleString('en-US'), fr = []; let tot = 1; const on = [];
      const S = o => fr.push({ total: tot, on: on.slice(), F, ...o });
      on.push(['routes', r]); tot = r; S({ line: 'r', say: `The label route has ${pl(r, 'value')}. So there ${r === 1 ? 'is one combination' : `are ${r} combinations`} so far.`, calc: `${r}` });
      on.push(['status codes', s]); S({ total: tot *= s, line: 's', say: `Every route can answer with ${pl(s, 'status code')}. The numbers are multiplied.`, calc: `${r} × ${s} = ${F(tot)}` });
      if (u > 1) { const old = tot; on.push([u === 3 ? 'copies' : 'users', u]); S({ total: tot *= u, line: 'u', say: u === 3 ? 'Three copies of the service report their own numbers.' : `Each of the ${F(u)} users makes combinations of his own. The product explodes.`, calc: `${F(old)} × ${F(u)} = ${F(tot)}` }); }
      const old = tot; on.push(['series each', b]); S({ total: tot *= b, line: 'b', say: b === 8 ? 'A histogram with 5 borders keeps 8 series for each combination: 6 counters, a sum and a count.' : 'A counter keeps one single number for each combination.', calc: `${F(old)} × ${b} = ${F(tot)}` });
      S({ say: `Prometheus reads all of them every 15 seconds. That is 5760 times a day, so this one metric stores ${F(tot * 5760)} values in a day.`, calc: `${F(tot)} × 5760 a day` });
      return fr;
    },
    paint(z, f) {
      f.on.forEach(([n, v], i) => { const y = 12 + i * 48; cell(z, 8, y, 384, 42, `× ${f.F(v)} ${n}`, v >= 1000 ? 'red' : ['cv', 'green', 'orange', 'cv'][i], { on: i === f.on.length - 1 }); });
      cell(z, 8, 216, 384, 62, f.F(f.total), f.total > 100000 ? 'red' : 'green', { on: true, s: 20, sub: 'series to store' });
    }
  });

  /* a waterfall: parents, children and the time of their own */
  CW.trace('gsvtrace', {
    title: 'One request, drawn as a waterfall',
    sub: 'A request asks the database and a fraud service, and then writes. Change the times and look for the part that decides.',
    ask: 'Dinner took two hours. Was it the cooking, the shopping, or the waiting for the oven?',
    rule: 'OWN TIME = SPAN MINUS THE CHILDREN THAT IT WAITS FOR',
    take: f => last(f).par ? 'Side by side only the longer part counts. A trace shows at once what could run in parallel.' : 'One after the other every part adds to the total. Shorten the widest bar first.',
    W: 400, H: 290,
    params: [
      { k: 'db', label: 'Read accounts (ms)', type: 'range', v: 20, min: 5, max: 200, step: 5 },
      { k: 'fr', label: 'Fraud check (ms)', type: 'range', v: 120, min: 10, max: 300, step: 10 },
      { k: 'wr', label: 'Write transfer (ms)', type: 'range', v: 10, min: 5, max: 100, step: 5 },
      { k: 'par', label: 'Read and check', type: 'select', v: 'seq', opts: [['seq', 'one after the other'], ['par', 'at the same time']] }
    ],
    tips: [{ t: 'The fraud check is the widest bar.', set: { db: 20, fr: 120, wr: 10, par: 'seq' }, play: true }, { t: 'Read and check side by side: the read costs nothing any more.', set: { db: 100, fr: 120, wr: 10, par: 'par' }, play: true }, { t: 'A slow query instead.', set: { db: 200, fr: 30, wr: 10, par: 'seq' }, play: true }],
    code: { go: '@req ctx, sp := tr.Start(ctx, "POST")\n@db acc := readAccounts(ctx)\n@fr ok := fraud.Check(ctx, acc)\n@wr writeTransfer(ctx)\n@end sp.End()' },
    frames(p) {
      const db = +p.db, f0 = +p.fr, wr = +p.wr, par = p.par === 'par', own = 4, fr = [], a = par ? 2 : 2 + db, m = par ? 2 + Math.max(db, f0) : 2 + db + f0, tot = m + wr + 2;
      const R = [['read accounts', 2, db, 'cv'], ['fraud check', a, f0, 'orange'], ['write transfer', m, wr, 'green']], S = (k, o) => fr.push({ tot, par, R: R.slice(0, k), open: k < 4, ...o });
      S(0, { line: 'req', say: 'The middleware starts a span for the whole request and puts it into the context.', calc: 'trace 4bf9, span POST' });
      S(1, { line: 'db', say: `The query gets the context, so its span becomes a child. It takes ${db} ms.`, calc: `2 to ${2 + db} ms` });
      S(2, { line: 'fr', say: par ? `The fraud check starts at the same moment and takes ${f0} ms. The request waits for the longer one.` : `The fraud check starts when the query is done. It takes ${f0} ms.`, calc: `${a} to ${a + f0} ms` });
      S(3, { line: 'wr', say: `The transfer is written. This takes ${wr} ms.`, calc: `${m} to ${m + wr} ms` });
      S(4, { line: 'end', say: `The span ends. ${par ? `The longer of ${db} and ${f0}, plus ${wr}, plus ${own} of its own, is ${tot} ms.` : `${db} + ${f0} + ${wr}, plus ${own} of its own, is ${tot} ms.`}`, calc: `total ${tot} ms` });
      const w = R.slice().sort((x, y) => y[2] - x[2])[0];
      S(4, { hi: w[0], say: `The widest bar is ${w[0]} with ${w[2]} ms. Making it half as long saves ${par && w[0] !== 'write transfer' ? 'up to ' : ''}${w[2] / 2} ms. Start there.`, calc: `${w[0]}: ${Math.round(100 * w[2] / tot)} percent` });
      return fr;
    },
    paint(z, f) {
      const X = s => 8 + s / f.tot * 384;
      t(z, 'POST /transfers', 8, 16, { b: true }); if (!f.open) t(z, f.tot + ' ms', 392, 16, { a: 'right', b: true });
      MLZ.rr(z.g, 8, 28, 384, 34, 6, { fill: z.col.surf, stroke: z.col.cv, w: 2, dash: f.open ? [5, 4] : undefined });
      f.R.forEach(([n, s, d, c], i) => { const y = 76 + i * 62; t(z, `${n}, ${d} ms`, 20, y + 8, { b: true, c: f.hi === n ? 'red' : 'ink' }); cell(z, X(s), y + 20, Math.max(5, X(s + d) - X(s)), 30, '', f.hi === n ? 'red' : c, { on: true }); });
      t(z, '0 ms', 8, 274, { c: 'ink2' }); t(z, f.open ? '' : f.tot + ' ms', 392, 274, { a: 'right', c: 'ink2' });
    }
  });

  /* a CPU profile is a pile of samples */
  CW.trace('gsvprof', {
    title: 'A profile looks 100 times in a second',
    sub: 'The profiler interrupts the program again and again and notes where it stands. Choose what the program does.',
    ask: 'You want to know what your neighbour does all day. Do you follow him, or do you look out of the window now and then?',
    rule: 'SHARE OF THE SAMPLES = SHARE OF THE PROCESSOR TIME',
    take: f => last(f).wait > 80 ? 'A CPU profile sees only work. A program that waits looks idle here, so take a trace or a goroutine profile.' : last(f).n <= 70 ? 'A few samples only give a rough guess. Profile for longer, and under real load.' : 'Enough samples show the truth without slowing the program down much.',
    W: 400, H: 290,
    params: [
      { k: 'a', label: 'Time in regexp.Compile (%)', type: 'range', v: 40, min: 0, max: 50 },
      { k: 'w', label: 'Time spent waiting (%)', type: 'range', v: 30, min: 0, max: 50 },
      { k: 's', label: 'Seconds of the profile', type: 'range', v: 3, min: 1, max: 30 }
    ],
    tips: [{ t: '3 seconds of a busy program.', set: { a: 40, w: 30, s: 3 }, play: true }, { t: 'The program mostly waits: few samples.', set: { a: 10, w: 50, s: 1 }, play: true }, { t: '30 seconds, the usual length.', set: { a: 40, w: 30, s: 30 }, play: true }],
    code: { go: '@go go tool pprof -top \\\n@go  http://localhost:6060/debug/\\\n@go  pprof/profile?seconds=30\n@flat flat: samples in this function\n@cum cum:  here and in what it calls' },
    frames(p) {
      const a = +p.a, w = +p.w, s = +p.s, all = s * 100, A = Math.round(all * a / 100), W = Math.round(all * w / 100), O = all - A - W, n = A + O, fr = [];
      const S = o => fr.push({ A: 0, O: 0, W: 0, n: 0, wait: 0, ...o });
      S({ line: 'go', say: `The profiler sets an alarm that rings 100 times for each second of processor time. We listen for ${pl(s, 'second')}.`, calc: `at most ${all} samples on one core` });
      S({ A: Math.round(A / 3), O: Math.round(O / 3), n: Math.round(n / 3), line: 'go', say: 'At each alarm it writes down which function runs and who called it. Then the program goes on.', calc: `${Math.round(n / 3)} samples so far` });
      S({ A, O, W, n, wait: w, line: 'flat', say: w ? `While the program waits for the network or for the database, the alarm does not ring. So ${W} of ${all} samples are missing.` : 'The program never waits, so no sample is missing.', calc: `${n} samples` });
      const sh = Math.round(100 * A / n); S({ A, O, W, n, sh, wait: w, line: 'cum', say: a ? `${A} of ${n} samples were inside regexp.Compile. That is ${sh} percent of the processor time.` : 'No sample was inside regexp.Compile. It costs nothing here.', calc: `${A} / ${n} = ${sh} %` });
      const gain = a ? (100 / (100 - sh)).toFixed(1) : '1.0'; S({ A, O, W, n, sh, wait: w, say: sh >= 100 ? 'Everything the processor did was this one function.' : `Without it the same processor could answer about ${gain} times as many requests. More than this is not possible here.`, calc: sh >= 100 ? 'all of it' : `100 / (100 - ${sh}) = ${gain}` });
      return fr;
    },
    paint(z, f) {
      const tot = Math.max(1, f.n), B = [['regexp.Compile', f.A, 'red'], ['everything else', f.O, 'cv']];
      t(z, 'samples', 8, 16, { b: true, c: 'ink2' }); t(z, f.n, 392, 16, { a: 'right', b: true });
      B.forEach(([n, v, c], i) => { const y = 34 + i * 74; t(z, n, 8, y + 6, { b: true }); t(z, v, 392, y + 6, { a: 'right', b: true }); cell(z, 8, y + 18, 384, 34, '', ''); if (v) cell(z, 8, y + 18, Math.max(6, 384 * v / tot), 34, '', c, { on: true }); });
      cell(z, 8, 186, 384, 40, f.W ? `${f.W} looks found the program waiting` : 'time spent waiting is not counted', '', { dash: [4, 3] });
      cell(z, 8, 236, 384, 44, f.sh !== undefined ? `regexp.Compile: ${f.sh} percent` : 'the share comes at the end', f.sh > 20 ? 'red' : f.sh !== undefined ? 'green' : '', { on: f.sh !== undefined });
    }
  });

  /* readiness, the balancer and the closing server */
  CW.trace('gsvready', {
    title: 'The door must close before the light goes out',
    sub: 'A balancer asks each server now and then if it is ready. One server gets SIGTERM just after such a question.',
    ask: 'A shop closes, but the sign at the corner still points to it. What happens to the people who follow the sign?',
    rule: 'FIRST SAY NO, THEN WAIT, THEN CLOSE',
    take: f => last(f).lost ? 'The balancer still believed the old answer. Wait longer than the balancer needs to notice.' : 'The server kept working until the balancer had learned the news, so no request was lost.',
    W: 400, H: 290,
    params: [
      { k: 'per', label: 'The balancer asks every (s)', type: 'range', v: 5, min: 1, max: 15 },
      { k: 'fail', label: 'Bad answers before it believes', type: 'range', v: 1, min: 1, max: 3 },
      { k: 'wait', label: 'The server waits before it closes (s)', type: 'range', v: 0, min: 0, max: 45 },
      { k: 'rps', label: 'Requests per second for this server', type: 'range', v: 20, min: 1, max: 100 }
    ],
    tips: [{ t: 'Close at once: requests are lost.', set: { per: 5, fail: 1, wait: 0, rps: 20 }, play: true }, { t: 'Wait 6 seconds: none is lost.', set: { per: 5, fail: 1, wait: 6, rps: 20 }, play: true }, { t: 'Three bad answers are needed: 6 seconds are too short.', set: { per: 5, fail: 3, wait: 6, rps: 20 }, play: true }],
    code: { go: '@sig <-ctx.Done() // SIGTERM\n@no closing.Store(true) // 503\n@wait time.Sleep(drainDelay)\n@close server.Shutdown(ctx)' },
    frames(p) {
      const per = +p.per, k = +p.fail, w = +p.wait, rps = +p.rps, know = per * k, lost = Math.max(0, know - w) * rps, fr = [], S = (now, o) => fr.push({ now, know, w, max: Math.max(know, w, 1) + 2, lost: 0, bal: true, srv: 'open', ...o });
      S(0, { line: 'sig', say: `SIGTERM arrives. The balancer asked a moment ago and heard yes. It sends ${pl(rps, 'request')} in each second.`, calc: `next question in ${per} s` });
      S(0, { srv: 'no', line: 'no', say: 'From now on /readyz answers 503. The balancer does not know it yet, because it has not asked again.', calc: 'readyz = 503' });
      const seen = `After ${pl(know, 'second')} the balancer has heard ${k === 1 ? 'no' : `no ${k} times`} and sends the requests to the other servers.`;
      if (w >= know) {
        S(know, { srv: 'no', bal: false, line: 'wait', say: seen + ' Until now this server has answered everything.', calc: `${know} s: no new requests` });
        S(w, { srv: 'closed', bal: false, line: 'close', say: `After ${pl(w, 'second')} the server closes. Nobody is on the way to it.`, calc: 'lost: 0 ✓' });
      } else {
        S(w, { srv: 'closed', line: 'close', say: w ? `After ${pl(w, 'second')} the server closes its door. The balancer still sends requests.` : 'The server closes its door at once. The balancer still sends requests.', calc: `${know - w} s too early` });
        S(know, { srv: 'closed', bal: false, lost, line: 'close', say: `${seen} In the meantime ${pl(lost, 'request')} hit a closed door.`, calc: `${know - w} × ${rps} = ${lost} lost ✗` });
      }
      return fr;
    },
    paint(z, f) {
      cell(z, 8, 12, 150, 62, 'balancer', f.bal ? 'cv' : 'green', { on: true, sub: f.bal ? 'believes: ready' : 'knows: closing' });
      cell(z, 242, 12, 150, 62, 'server', f.srv === 'open' ? 'green' : f.srv === 'no' ? 'orange' : 'red', { on: true, sub: f.srv === 'open' ? 'ready' : f.srv === 'no' ? 'not ready, works' : 'closed' });
      if (f.bal) D.arrow(z.g, 162, 43, 238, 43, z.col[f.srv === 'closed' ? 'red' : 'cv'], 3); else t(z, 'nothing', 200, 43, { a: 'center', c: 'ink2' });
      const X = s => 20 + s / f.max * 360; t(z, 'seconds after SIGTERM', 8, 104, { b: true, c: 'ink2' });
      cell(z, 20, 120, 360, 30, '', ''); if (f.now) cell(z, 20, 120, Math.max(6, X(f.now) - 20), 30, '', 'cv', { on: true });
      [[f.know, 'cv', `balancer knows, ${f.know} s`, 174], [f.w, 'red', `door closes, ${f.w} s`, 200]].forEach(([s, c, n, y]) => { D.line(z.g, X(s), 116, X(s), y - 9, z.col[c], 2); t(z, n, Math.max(74, Math.min(X(s), 326)), y, { a: 'center', b: true, c }); });
      cell(z, 8, 226, 384, 52, f.lost ? `${f.lost} requests lost` : 'no request lost' + (f.now >= Math.max(f.know, f.w) && f.srv === 'closed' ? '' : ' so far'), f.lost ? 'red' : 'green', { on: true });
    }
  });
})();

/* ================================================================ 3.3 one bank, several routers */
(() => {
  const { t, cell, pl, last, D } = GSV;

  /* which pattern of the standard mux wins */
  const PATS = [['GET', '/accounts/{id}', 1], ['GET', '/accounts/me', 2], ['POST', '/transfers', 1], ['GET', '/files/{path...}', 1], ['', '/', 0]];
  const fits = (pat, path) => {
    const a = pat.split('/').slice(1), b = path.split('/').slice(1);
    if (pat === '/') return true;
    for (let i = 0; i < a.length; i++) { if (a[i].endsWith('...}')) return b.length > i; if (b[i] == null || (a[i][0] !== '{' && a[i] !== b[i])) return false; }
    return a.length === b.length;
  };
  CW.trace('gsvmux', {
    title: 'Which pattern gets the request',
    sub: 'The mux of the standard library holds a few patterns. Choose a request and see who is left at the end.',
    ask: 'A letter is addressed to Asha, third floor. One box says third floor, one says Asha. Into which box does it go?',
    rule: 'THE MOST EXACT PATTERN WINS, THE ORDER DOES NOT MATTER',
    take: f => last(f).code === 200 ? 'All patterns that fit are compared, and the most exact one gets the request. You can register them in any order.' : last(f).code === 405 ? 'The path was known and the method was not. The mux says 405 and lists the methods that would work.' : 'No pattern fits the path, so the answer is 404.',
    W: 400, H: 290,
    params: [
      { k: 'm', label: 'Method', type: 'select', v: 'GET', opts: [['GET', 'GET'], ['HEAD', 'HEAD'], ['POST', 'POST'], ['DELETE', 'DELETE']] },
      { k: 'path', label: 'Path', type: 'select', v: '/accounts/me', opts: ['/accounts/me', '/accounts/7', '/accounts/7/notes', '/transfers', '/files/2026/a.pdf'].map(x => [x, x]) },
      { k: 'all', label: 'The pattern / is registered', type: 'select', v: 'no', opts: [['no', 'no'], ['yes', 'yes']] }
    ],
    tips: [{ t: 'Two patterns fit, and the exact one wins.', set: { m: 'GET', path: '/accounts/me', all: 'no' }, play: true }, { t: 'A known path with a wrong method: 405.', set: { m: 'DELETE', path: '/accounts/7', all: 'no' }, play: true }, { t: 'The same request when / catches everything.', set: { m: 'DELETE', path: '/accounts/7', all: 'yes' }, play: true }, { t: 'One part too many: 404.', set: { m: 'GET', path: '/accounts/7/notes', all: 'no' }, play: true }],
    code: { go: '@path 1. does the path fit?\n@method 2. does the method fit?\n@win 3. the most exact one wins\n@none nobody left: 405 or 404' },
    frames(p) {
      const ps = PATS.filter(x => x[1] !== '/' || p.all === 'yes'), st = ps.map(() => ''), fr = [];
      const S = o => fr.push({ req: `${p.m} ${p.path}`, ps, st: [...st], code: 0, ...o });
      S({ line: 'path', say: `The request ${p.m} ${p.path} arrives. The mux holds ${pl(ps.length, 'pattern')}.`, calc: `${ps.length} in the race` });
      const A = ps.map((x, i) => i).filter(i => fits(ps[i][1], p.path)); st.forEach((_, i) => { st[i] = A.includes(i) ? 'path' : 'out'; });
      S({ line: 'path', say: A.length ? `The path fits ${pl(A.length, 'pattern')}. A name in braces stands for one part of the path, and three dots for all the rest.` : 'The path fits none of the patterns. Each part must have a partner.', calc: `path fits: ${A.length}` });
      if (!A.length) { S({ line: 'none', code: 404, say: 'Nobody knows this path, so the answer is 404 Not Found.', calc: '404' }); return fr; }
      const ok = (m) => !m || m === p.m || (m === 'GET' && p.m === 'HEAD'), B = A.filter(i => ok(ps[i][0])); A.forEach(i => { if (!B.includes(i)) st[i] = 'method'; });
      S({ line: 'method', say: B.length ? `The method fits ${B.length} of these.${p.m === 'HEAD' && B.some(i => ps[i][0] === 'GET') ? ' A pattern with GET also takes HEAD.' : ''}` : `The path is known, but not with ${p.m}.`, calc: `path and method fit: ${B.length}` });
      if (!B.length) { const al = [...new Set(A.map(i => ps[i][0]))].flatMap(m => m === 'GET' ? ['GET', 'HEAD'] : [m]).join(', '); S({ line: 'none', code: 405, say: `The mux answers 405 Method Not Allowed and says what would work: ${al}.`, calc: `405, Allow: ${al}` }); return fr; }
      const w = B.reduce((a, b) => ps[b][2] > ps[a][2] ? b : a); B.forEach(i => { st[i] = i === w ? 'win' : 'less'; });
      S({ line: 'win', code: 200, say: B.length > 1 ? `Of the ${B.length} that are left, ${ps[w][1]} is the most exact. It gets the request.` : `Only ${ps[w][1]} is left. It gets the request.`, calc: `${(ps[w][0] + ' ' + ps[w][1]).trim()} ✓` });
      return fr;
    },
    paint(z, f) {
      const N = { '': 'in the race', out: 'path differs', path: 'path fits', method: 'wrong method', less: 'less exact', win: 'gets the request' }, C = { '': '', out: '', path: 'orange', method: 'red', less: 'orange', win: 'green' };
      cell(z, 8, 10, 384, 40, f.req, f.code >= 400 ? 'red' : 'cv', { on: true });
      f.ps.forEach((x, i) => { const y = 60 + i * 38; cell(z, 8, y, 244, 32, (x[0] + ' ' + x[1]).trim(), C[f.st[i]], { on: f.st[i] === 'win', dash: f.st[i] === 'out' ? [4, 4] : undefined }); t(z, N[f.st[i]], 264, y + 16, { b: f.st[i] === 'win', c: C[f.st[i]] || 'ink2', w: 130 }); });
      if (f.code >= 400) t(z, f.code === 404 ? 'answer: 404 Not Found' : 'answer: 405 Method Not Allowed', 200, 270, { a: 'center', b: true, c: 'red' });
    }
  });

  /* the path of an error in Echo */
  CW.trace('gsvecho', {
    title: 'An error on its way to the client',
    sub: 'In Echo a handler returns its error. One function turns it into a reply. Choose what went wrong and how this function looks for the status.',
    ask: 'In a shop every complaint goes to one desk. What if the desk only reads letters in blue envelopes?',
    rule: 'ASK THE WHOLE CHAIN OF THE ERROR FOR ITS STATUS',
    take: f => last(f).wrong ? 'The status was inside the error all the time. A type assertion only looks at the outside, so the client got a 500.' : last(f).code === 500 ? 'Nobody gave this error a status. It is a fault of ours, so 500 is right, and the text goes into the log only.' : 'The desk opened the envelope and found the status inside.',
    W: 400, H: 290,
    params: [
      { k: 'e', label: 'What goes wrong', type: 'select', v: 'none', opts: [['own', 'the handler: 400, bad id'], ['wrap', 'the same error, wrapped in text'], ['none', 'the router: no such page'], ['funds', 'the bank: too little money'], ['bug', 'the disk is full']] },
      { k: 'h', label: 'The error handler uses', type: 'select', v: 'new', opts: [['old', 'err.(*echo.HTTPError)'], ['new', 'errors.As and StatusCode']] }
    ],
    tips: [{ t: 'No such page, asked in the new way: 404.', set: { e: 'none', h: 'new' }, play: true }, { t: 'No such page, asked in the old way: 500.', set: { e: 'none', h: 'old' }, play: true }, { t: 'One more envelope around the error, old way.', set: { e: 'wrap', h: 'old' }, play: true }, { t: 'A real fault stays a 500.', set: { e: 'bug', h: 'new' }, play: true }],
    code: { go: '@ret return err\n@mw next(c) // middleware\n@old he, ok := err.(*echo.HTTPError)\n@bank status, _ := statusOf(err)\n@new errors.As(err, &he)\n@new echo.StatusCode(err)\n@out c.JSON(status, problem)' },
    frames(p) {
      const E = { own: ['HTTPError 400', 400, 'handler'], wrap: ['text(HTTPError 400)', 400, 'handler'], none: ['ErrNotFound', 404, 'router'], funds: ['ErrFunds', 422, 'handler'], bug: ['disk full', 0, 'handler'] }[p.e], old = p.h === 'old', fr = [];
      const S = o => fr.push({ err: E[0], from: E[2], at: 0, code: 0, h: p.h, ...o }), want = E[1] || 500, got = old ? (p.e === 'own' ? 400 : 500) : want;
      S({ at: 0, line: 'ret', say: E[2] === 'router' ? 'No route fits. The router itself makes an error, and no handler of yours runs.' : 'The handler cannot go on. It writes nothing and returns the error.', calc: E[0] });
      S({ at: 1, line: 'mw', say: 'The error travels back through the middleware, as a normal return value. The one for the log can look at it.', calc: 'nothing sent yet' });
      if (old) S({ at: 2, line: 'old', say: p.e === 'own' ? 'The handler asks: are you exactly an HTTPError. Yes, it is.' : `The handler asks: are you exactly an HTTPError. The answer is no${p.e === 'wrap' ? ', because there is a text around it' : ''}.`, calc: p.e === 'own' ? 'ok = true, code 400' : 'ok = false' });
      else S({ at: 2, line: p.e === 'funds' ? 'bank' : 'new', say: p.e === 'funds' ? 'statusOf knows the errors of the bank. Too little money means 422.' : E[1] ? 'errors.As and StatusCode open one envelope after the other until something inside has a status.' : 'All envelopes are opened. Nothing inside has a status.', calc: E[1] ? `status ${E[1]}` : 'no status: 500' });
      S({ at: 3, code: got, wrong: got !== want, line: 'out', say: got !== want ? `The client gets ${got}, as if our server were broken. Right would have been ${want}.` : `The client gets ${got}.${got === 500 ? ' The reason stands in the log and not in the reply.' : ''}`, calc: `${got} ${got !== want ? '✗' : '✓'}` });
      return fr;
    },
    paint(z, f) {
      [[f.from, 'makes the error'], ['middleware', 'lets it pass'], ['error handler', f.h === 'old' ? 'looks at the outside' : 'opens every envelope'], ['client', f.code ? 'gets ' + f.code : 'waits']].forEach(([n, s], i) => {
        const y = 10 + i * 70, on = f.at === i; cell(z, 8, y, 200, 52, n, on ? (i === 3 ? (f.wrong || f.code === 500 ? 'red' : 'green') : 'cv') : '', { on, sub: s }); if (i < 3) D.arrow(z.g, 108, y + 54, 108, y + 68, z.col[f.at > i ? 'cv' : 'ink2'], f.at > i ? 3 : 1.5);
      });
      if (f.at < 3) { cell(z, 222, 10 + f.at * 70, 170, 52, f.err, 'orange', { on: true }); } else cell(z, 222, 220, 170, 52, 'status ' + f.code, f.wrong ? 'red' : f.code === 500 ? 'orange' : 'green', { on: true, sub: f.wrong ? 'misleading' : 'correct' });
    }
  });

  /* what part of a request is the router */
  CW.trace('gsvcost', {
    title: 'How much does a faster router save',
    sub: 'Set the time of the router and the time of the database. The numbers at the start come from our own runs.',
    ask: 'You drive for an hour to a shop. Is it worth looking for a faster door handle?',
    rule: 'MAKE THE BIGGEST PART SMALLER, NOT THE EASIEST ONE',
    take: f => last(f).pct < 5 ? 'The router is too small a part of the request to matter. A single saved query is worth more than all routers together.' : 'Here the router is a real part of the time. This happens when an answer comes from memory.',
    W: 400, H: 290,
    params: [
      { k: 'r', label: 'Router and JSON (ns)', type: 'range', v: 1000, min: 100, max: 5000, step: 100 },
      { k: 'n', label: 'Queries for each request', type: 'range', v: 1, min: 0, max: 10 },
      { k: 'd', label: 'One query takes (µs)', type: 'range', v: 60, min: 10, max: 5000, step: 10 }
    ],
    tips: [{ t: 'Our run: one quick query on the same machine.', set: { r: 1000, n: 1, d: 60 }, play: true }, { t: 'A database on another machine, 1 ms away.', set: { r: 1000, n: 1, d: 1000 }, play: true }, { t: 'Everything comes from memory.', set: { r: 1000, n: 0, d: 60 }, play: true }],
    code: { go: '@r router // ns\n@d bank.Account(ctx, id) // µs\n@sum total := router + n*query\n@half total - router/2' },
    frames(p) {
      const r = +p.r / 1000, n = +p.n, d = n * +p.d, tot = r + d, pct = r / tot * 100, F = x => (x >= 100 ? Math.round(x) : +x.toFixed(2)).toLocaleString('en-US'), U = x => F(x) + (F(x) === '1' ? ' microsecond' : ' microseconds'), P = x => x >= 10 ? Math.round(x) : x < 0.01 ? 'under 0.01' : +x.toFixed(2), fr = [];
      const S = o => fr.push({ r, d, tot, pct, n, show: 0, F, P, ...o });
      S({ show: 1, line: 'r', say: `The router finds the handler, and the reply is turned into JSON. This takes ${U(r)}.`, calc: `${p.r} ns = ${F(r)} µs` });
      S({ show: 2, line: 'd', say: n ? `The handler asks the database ${n === 1 ? 'once' : n + ' times'} and waits for ${U(d)}.` : 'The answer is already in memory. The handler asks nobody.', calc: `${n} × ${p.d} = ${F(d)} µs` });
      S({ show: 3, line: 'sum', say: `Together that is ${U(tot)}. The router has ${P(pct)} percent of it.`, calc: `${F(r)} / ${F(tot)} = ${P(pct)} %` });
      S({ show: 4, line: 'half', say: `Now take a router that is twice as fast. The request gets ${P(pct / 2)} percent shorter.`, calc: `${F(tot)} → ${F(tot - r / 2)} µs` });
      return fr;
    },
    paint(z, f) {
      const w = 384, wr = Math.max(2, f.r / f.tot * w);
      t(z, 'one request', 8, 18, { b: true }); cell(z, 8, 32, w, 46, '', '', {});
      if (f.show > 0) cell(z, 8, 32, wr, 46, '', 'orange', { on: true }); if (f.show > 1 && f.d) cell(z, 8 + wr, 32, w - wr, 46, '', 'cv', { on: true });
      t(z, `router and JSON: ${f.F(f.r)} µs`, 8, 98, { b: true, c: 'orange' }); if (f.show > 1) t(z, `${pl(f.n, 'query', 'queries')}: ${f.F(f.d)} µs`, 392, 98, { a: 'right', b: true, c: 'cv' });
      cell(z, 8, 124, w, 56, f.show > 2 ? `the router is ${f.P(f.pct)} percent` : 'the share of the router', f.show > 2 ? 'orange' : '', { on: f.show > 2 });
      cell(z, 8, 196, w, 56, f.show > 3 ? `router twice as fast: ${f.P(f.pct / 2)} percent saved` : 'the gain of a faster router', f.show > 3 ? 'green' : '', { on: f.show > 3 });
    }
  });

  /* moving to another router, one route after the other */
  const RT = ['/accounts', '/transfers', '/reports', '/admin'];
  CW.trace('gsvmove', {
    title: 'Move one door at a time',
    sub: 'The new router stands in front. It answers the routes that have moved and hands everything else to the old one.',
    ask: 'A shop moves to a new building. Would you close for a month, or carry over one department after the other?',
    rule: 'ONE ROUTE, ONE DEPLOY, ONE WAY BACK',
    take: f => last(f).bug ? 'Only one route was wrong, and one deleted line brought the old handler back. The others never noticed.' : last(f).left ? 'The service worked in every step, although it had two routers for a while.' : 'All routes have moved. Now the old router and its dependency can be deleted.',
    W: 400, H: 290,
    params: [
      { k: 'k', label: 'Routes that move', type: 'range', v: 2, min: 0, max: 4 },
      { k: 'q', label: 'A request comes for', type: 'select', v: '/reports', opts: RT.map(x => [x, x]) },
      { k: 'bug', label: 'The last move', type: 'select', v: 'ok', opts: [['ok', 'passes the contract test'], ['bad', 'has a mistake']] }
    ],
    tips: [{ t: 'Two routes have moved, and /reports has not.', set: { k: 2, q: '/reports', bug: 'ok' }, play: true }, { t: 'A mistake in the last move, and the way back.', set: { k: 3, q: '/reports', bug: 'bad' }, play: true }, { t: 'All four: the old router can go.', set: { k: 4, q: '/admin', bug: 'ok' }, play: true }],
    code: { go: '@mount front.Mount("/", old)\n@move front.Mount("/accounts", a)\n@test go test -run TestContract\n@back // delete the line again\n@req front.ServeHTTP(w, r)' },
    frames(p) {
      const k = +p.k, bad = p.bug === 'bad' && k > 0, o = RT.map(() => 'old'), fr = [], S = x => fr.push({ o: [...o], q: '', hit: -1, ...x });
      S({ line: 'mount', say: 'The new router is set in front and hands on everything. For the clients nothing has changed.', calc: 'moved 0 of 4' });
      for (let i = 0; i < k; i++) {
        const b = bad && i === k - 1; o[i] = b ? 'bad' : 'new';
        S({ line: ['move', 'test'], say: b ? `${RT[i]} moves, and the contract test fails. The new handler gives another answer than the old one.` : `${RT[i]} moves. The contract test passes with the new router in front.`, calc: `moved ${b ? i : i + 1} of 4${b ? ' ✗' : ''}` });
        if (b) { o[i] = 'old'; S({ bug: true, line: 'back', say: `The line for ${RT[i]} is taken out again. The old handler, which was never deleted, answers as before.`, calc: `moved ${i} of 4` }); }
      }
      const i = RT.indexOf(p.q), n = o[i] === 'new', left = o.filter(x => x === 'old').length;
      S({ q: p.q, hit: i, bug: bad, left, line: 'req', say: `A request for ${p.q} arrives. The front ${n ? 'has a route for it and answers it itself.' : 'has no route for it and hands it to the old router.'}`, calc: `${p.q} → ${n ? 'new' : 'old'} ✓` });
      if (!left) { S({ q: p.q, hit: i, bug: bad, left, gone: true, line: 'mount', say: 'No route is left in the old router. Delete the last line, the old code and the entry in go.mod.', calc: 'moved 4 of 4 ✓' }); }
      return fr;
    },
    paint(z, f) {
      cell(z, 100, 8, 200, 42, f.q ? 'GET ' + f.q : 'the new router in front', f.q ? 'cv' : '', { on: !!f.q });
      t(z, 'new router', 100, 72, { a: 'center', b: true, c: 'green' }); t(z, f.gone ? 'deleted' : 'old router', 300, 72, { a: 'center', b: true, c: f.gone ? 'ink2' : 'orange' });
      RT.forEach((r, i) => { const y = 88 + i * 48, s = f.o[i], hit = f.hit === i; cell(z, s === 'old' ? 204 : 8, y, 188, 40, r, s === 'bad' ? 'red' : s === 'new' ? 'green' : 'orange', { on: hit || s === 'bad', sub: hit ? 'answers' : undefined }); cell(z, s === 'old' ? 8 : 204, y, 188, 40, '', '', { dash: [4, 4] }); });
    }
  });
})();
