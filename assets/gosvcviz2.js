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
    code: { go: '@begin tx, _ := pool.Begin(ctx)\n@save tx.Exec(ctx, insertTransfer)\n@box  tx.Exec(ctx, insertOutbox)\n@commit tx.Commit(ctx)\n@mail send(message)\n@mark pool.Exec(ctx, markAsSent)' },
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
