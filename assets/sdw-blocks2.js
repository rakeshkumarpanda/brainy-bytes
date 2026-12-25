/* ===== System Design, section 2 Building blocks, second file: animations of chapters 2.5 (queues), 2.6 (rate limiting)
   and 2.7 (search). It is loaded after assets/sdw-blocks.js and uses its helpers SBZ, next to SDZ
   (assets/sdwidgets.js) and FDZ (assets/fdwidgets.js). ===== */

/* =====================================================================================================
   2.5  A burst of jobs: the queue grows, the workers keep their pace, and the wait can be calculated
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdqburst', {
    title: 'A burst of orders, and what the queue does with it',
    sub: 'The list says how many jobs arrive in each minute. Every worker finishes one job per minute. The queue keeps what is left over.',
    ask: 'A shop gets four times more orders for three minutes. The team that packs them stays the same. Do the customers feel it, and for how long?',
    rule: 'WAIT OF A NEW JOB = JOBS IN THE QUEUE ÷ JOBS FINISHED PER MINUTE',
    take: f => { const l = f[f.length - 1]; return l.peak ? `At the worst moment ${l.peak} jobs were waiting, and a new job had to wait ${SDZ.r(l.peak / l.p.w)} minutes. ${l.left ? `At the end ${l.left} are still waiting. Work arrives faster than it is done, and no queue can repair that.` : 'The line is empty again, because later less work arrived than the team can do.'}` : 'Nobody had to wait. The team was large enough for the highest minute, and it stood idle in the quiet ones.'; },
    W: 660, H: 400,
    params: [
      { k: 'arr', label: 'Jobs that arrive, minute by minute', type: 'text', v: '2 2 9 9 9 1 1 1 1 1 1 1' },
      { k: 'w', label: 'Workers', min: 1, max: 9, v: 4 }
    ],
    tips: [
      { t: 'A burst of three minutes and four workers. Watch how long the line lives after the burst is over.', set: { arr: '2 2 9 9 9 1 1 1 1 1 1 1', w: 4 }, play: true },
      { t: 'Nine workers. Nobody waits, and most of the team has nothing to do most of the time.', set: { arr: '2 2 9 9 9 1 1 1 1 1 1 1', w: 9 }, play: true },
      { t: 'Five jobs every minute for four workers. This is not a burst, and the line only grows.', set: { arr: '5 5 5 5 5 5 5 5 5 5 5 5', w: 4 }, play: true }
    ],
    code: {
      python: `for new in arrivals:                 # one round is one minute
@add     waiting += new
@done     finished = min(waiting, workers)
@sub     waiting -= finished
@wait     wait = waiting / workers`
    },
    frames(p) {
      const arr = SBZ.ints(p.arr, 'Jobs', 0, 20, 16);
      let q = 0, peak = 0; const hist = [], fr = [{ i: -1, q: 0, new: 0, fin: 0, hist: [], say: `${p.w} workers are ready. The queue is empty.`, calc: `${p.w} workers = ${p.w} jobs per minute`, line: 'add', peak }];
      arr.forEach((n, i) => {
        const had = q + n, fin = Math.min(had, p.w); q = had - fin; peak = Math.max(peak, q); hist.push(q);
        const say = q > (hist[i - 1] || 0) ? `${n} jobs arrive and ${fin} get done. The rest joins the line, and now ${q} ${q === 1 ? 'is' : 'are'} waiting.`
          : q ? `${n} job${n === 1 ? ' arrives' : 's arrive'} and ${fin} get done. The line gets shorter. ${q} still wait${q === 1 ? 's' : ''}.`
            : fin < p.w ? `${n} job${n === 1 ? ' arrives' : 's arrive'} and nobody has to wait. ${p.w - fin} of the workers have nothing to do.` : `${n} job${n === 1 ? ' arrives' : 's arrive'}, and everything gets done. The line is empty.`;
        fr.push({ i, q, new: n, fin, hist: hist.slice(), peak, say, calc: `minute ${i + 1}: waiting ${had} − ${fin} = ${q}, wait ${SDZ.r(q / p.w)} min`, line: ['add', 'done', 'sub', 'wait'] });
      });
      return fr.map(f => Object.assign(f, { arr, left: q, p: { ...p } }));
    },
    paint(z, f) {
      const c = z.col, n = f.arr.length, cw = (z.W - 28) / n;
      D.text(z.g, 'arrivals per minute', 14, 16, { s: 11.5, b: true, c: c.ink2 });
      f.arr.forEach((v, i) => SBZ.chip(z, 14 + i * cw, 24, cw - 4, 24, v, { col: i === f.i ? 'accent' : v > f.p.w ? 'orange' : undefined, on: i === f.i, dim: i < f.i }));
      // shop, queue, workers
      const a = FDZ.node(z, 14, 72, 112, 96, 'Shop', f.i < 0 ? 'waits for orders' : `${f.new} new job${f.new === 1 ? '' : 's'}, written down`, { col: 'accent', on: f.new > 0 });
      const b = { x: 160, y: 72, w: 320, h: 96 };
      MLZ.rr(z.g, b.x, b.y, b.w, b.h, 10, { fill: c.surf, stroke: f.q ? FDZ.col(z, 'orange') : c.line, w: 2 });
      D.text(z.g, `Queue: ${f.q} waiting`, b.x + 10, b.y + 18, { s: 12.5, b: true, c: c.ink });
      for (let k = 0; k < Math.min(f.q, 36); k++) MLZ.rr(z.g, b.x + 10 + (k % 18) * 16.8, b.y + 30 + Math.floor(k / 18) * 24, 13, 18, 3, { fill: FDZ.col(z, 'orange') });
      if (f.q > 36) D.text(z.g, `and ${f.q - 36} more`, b.x + b.w - 90, b.y + 18, { s: 11, c: c.ink2 });
      const w = FDZ.node(z, 514, 72, 132, 96, `${f.p.w} worker${f.p.w > 1 ? 's' : ''}`, f.i < 0 ? 'ready' : `${f.fin} busy, ${f.p.w - f.fin} idle`, { col: 'green', on: f.fin > 0 });
      FDZ.link(z, a, b, '', { col: 'accent' }); FDZ.link(z, b, w, '', { col: 'green' });
      // history of the line
      const Y = 352, H = 130, mx = Math.max(4, ...f.hist, f.peak);
      D.text(z.g, 'jobs in the queue after each minute', 14, 196, { s: 11.5, b: true, c: c.ink2 });
      D.line(z.g, 14, Y, z.W - 14, Y, c.line, 1);
      f.arr.forEach((_, i) => {
        D.text(z.g, String(i + 1), 14 + i * cw + (cw - 4) / 2, Y + 15, { a: 'center', s: 10.5, c: c.ink2 });
        if (i >= f.hist.length) return;
        const v = f.hist[i], h = v / mx * (H - 16);
        if (v) MLZ.rr(z.g, 14 + i * cw, Y - h, cw - 4, h, 4, { fill: FDZ.col(z, i === f.i ? 'accent' : 'orange') });
        D.text(z.g, String(v), 14 + i * cw + (cw - 4) / 2, Y - h - 6, { a: 'center', s: 11, b: true, c: c.ink });
      });
      D.text(z.g, `a new job waits about ${SDZ.r(f.q / f.p.w)} minutes`, 14, 388, { s: 13, b: true, c: c.ink });
    }
  });
})();

/* =====================================================================================================
   2.5  The visibility timeout: one message, slow workers, a crash and a heartbeat
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const END = 20, NAME = ['A', 'B', 'C'];
  CW.trace('sdqvis', {
    title: 'One message and its invisible time',
    sub: 'Worker A takes the message in second 1. The queue hides it for a while. If nobody confirms the work in that time, the message becomes visible again and the next worker takes it.',
    ask: 'A worker takes a job and is silent. Is it dead, or is it only slow? The queue cannot see the difference. How long should it wait before it gives the job to somebody else?',
    rule: 'NO ACK BEFORE THE TIMEOUT: THE MESSAGE COMES BACK',
    take: f => { const l = f[f.length - 1]; return l.dn === 0 ? 'The work was not finished in the time shown. The timeout is so long that a dead worker keeps its message hidden.' : l.dn === 1 ? `The work was done once, ${l.first} seconds after the message was first taken. ${l.p.crash ? 'The queue noticed the crash only through the silence.' : 'The timeout was longer than the job, or the worker kept saying that it is alive.'}` : `The work was done ${l.dn} times. Nobody crashed because of it. The job took longer than the timeout, so the queue gave it away while the first worker was still busy.`; },
    W: 660, H: 372,
    params: [
      { k: 'v', label: 'Visibility timeout (s)', min: 1, max: 15, v: 6 },
      { k: 'job', label: 'The job takes (s)', min: 1, max: 12, v: 4 },
      { k: 'crash', label: 'A crashes after (s), 0 = never', min: 0, max: 10, v: 0 },
      { k: 'hb', label: 'Heartbeat', type: 'select', v: 'no', opts: [['no', 'no'], ['yes', 'yes, extends the timeout each second']] }
    ],
    tips: [
      { t: 'The job takes 4 seconds, the timeout is 6. One worker, one ack.', set: { v: 6, job: 4, crash: 0, hb: 'no' }, play: true },
      { t: 'A crashes after 2 seconds. Nobody tells the queue. Watch when the message comes back.', set: { v: 6, job: 4, crash: 2, hb: 'no' }, play: true },
      { t: 'A slow job of 9 seconds. A is alive, and the message is given away anyway.', set: { v: 6, job: 9, crash: 0, hb: 'no' }, play: true },
      { t: 'The same slow job with a heartbeat.', set: { v: 6, job: 9, crash: 0, hb: 'yes' }, play: true }
    ],
    code: {
      python: `while True:
@take     message = queue.receive(hide_for=TIMEOUT)
@work     while not finished(message):
@beat         queue.extend(message, TIMEOUT)      # only with a heartbeat
@ack     queue.delete(message)                   # the ack

# inside the queue
@back if now >= message.hidden_until:
@back2     message.visible = True`
    },
    frames(p) {
      let hidden = 0, gone = false, dn = 0, first = 0; const w = [null, null, null], rows = [], fr = [];
      for (let t = 1; t <= END; t++) {
        const say = []; let line = []; const cell = { q: '', w: ['', '', ''] };
        // finished work
        w.forEach((j, k) => {
          if (!j || j.dead || t !== j.from + p.job) return;
          dn++; if (!first) first = t - 1; w[k] = null; cell.w[k] = 'done';
          if (!gone) { gone = true; say.push(`Worker ${NAME[k]} is finished and sends the ack. The queue deletes the message.`); line = ['ack']; }
          else { say.push(`Worker ${NAME[k]} is finished too. The same work was done again.`); line = ['ack']; }
        });
        if (p.crash && w[0] && !w[0].dead && w[0].n === 0 && t === w[0].from + p.crash) { w[0].dead = true; say.push('Worker A crashes. It cannot tell anybody, so the queue learns nothing.'); }
        // heartbeats
        if (!gone && p.hb === 'yes' && w.some(j => j && !j.dead && j.from < t && j.n === fr.dl)) { hidden = t + p.v; line = line.concat('beat'); if (!say.length) say.push('The worker is still busy and says so. The queue hides the message for the full time again.'); }
        // visible again, or the first delivery
        if (!gone && t >= hidden) {
          const k = [0, 1, 2].find(i => !w[i] || (w[i].dead && false));
          if (fr.dl === undefined) { fr.dl = 0; w[0] = { from: t, n: 0 }; hidden = t + p.v; say.push(`Worker A takes the message. The queue does not delete it. It hides it until second ${hidden}.`); line = ['take']; }
          else if (k !== undefined) { fr.dl++; w[k] = { from: t, n: fr.dl }; hidden = t + p.v; const alive = w.some((j, i) => j && !j.dead && i !== k); say.push(`The time is over and no ack came. The message is visible again, and worker ${NAME[k]} takes it.${alive ? ' But the earlier worker is still at it.' : ''}`); line = ['back', 'back2', 'take']; }
        }
        w.forEach((j, k) => { if (j && !cell.w[k]) cell.w[k] = j.dead ? 'dead' : 'busy'; });
        cell.q = gone ? 'gone' : 'hidden';
        rows.push(cell);
        if (!say.length) say.push(gone ? (w.some(j => j && !j.dead) ? 'The message is deleted, but another worker does not know it and goes on.' : 'The message is gone. Nothing is left to do.') : w.some(j => j && !j.dead) ? `The work goes on. The queue counts down, ${hidden - t} second${hidden - t === 1 ? '' : 's'} to go.` : `Nobody works on it. The queue waits patiently for ${hidden - t} more second${hidden - t === 1 ? '' : 's'}.`);
        fr.push({ t, say: say.join(' '), calc: `second ${t}: ${gone ? 'deleted' : 'hidden for ' + (hidden - t) + ' s more'}, done ${dn} time${dn === 1 ? '' : 's'}`, line: line.length ? line : 'work', rows: rows.slice(), dn, first, gone, left: gone ? 0 : hidden - t });
        if (gone && !w.some(j => j && !j.dead)) break;
      }
      return fr.map(f => Object.assign(f, { p: { ...p } }));
    },
    paint(z, f) {
      const c = z.col, X0 = 96, cw = (z.W - X0 - 14) / END;
      const st = { busy: 'accent', done: 'green', dead: 'red', hidden: 'orange', gone: 'ink2' };
      [['Queue', r => r.q], ['Worker A', r => r.w[0]], ['Worker B', r => r.w[1]], ['Worker C', r => r.w[2]]].forEach(([t, get], k) => {
        const y = 40 + k * 52;
        D.text(z.g, t, 14, y + 22, { s: 12.5, b: true, c: c.ink });
        for (let i = 0; i < END; i++) {
          const v = f.rows[i] ? get(f.rows[i]) : '', x = X0 + i * cw;
          MLZ.rr(z.g, x, y, cw - 3, 34, 4, { fill: v ? (v === 'gone' ? c.bg : FDZ.tint(z, st[v], v === 'done' ? 0.9 : 0.45)) : c.surf, stroke: v && v !== 'gone' ? FDZ.col(z, st[v]) : c.line, w: v ? 1.6 : 1 });
          if (v === 'done') D.text(z.g, '✓', x + (cw - 3) / 2, y + 18, { a: 'center', bl: 'middle', s: 14, b: true, c: c.ink });
          if (v === 'dead') D.text(z.g, '×', x + (cw - 3) / 2, y + 18, { a: 'center', bl: 'middle', s: 14, b: true, c: c.ink });
        }
      });
      for (let i = 0; i < END; i += 1) if ((i + 1) % 2 === 0 || i === 0) D.text(z.g, String(i + 1), X0 + i * cw + (cw - 3) / 2, 28, { a: 'center', s: 10.5, c: c.ink2 });
      D.text(z.g, 'second', 14, 28, { s: 11, c: c.ink2 });
      const lg = [['hidden', 'message hidden'], ['busy', 'working'], ['dead', 'crashed'], ['done', 'work finished']];
      lg.forEach(([k, t], i) => { const x = 14 + i * 160; MLZ.rr(z.g, x, 256, 14, 14, 3, { fill: FDZ.tint(z, st[k], k === 'done' ? 0.9 : 0.45), stroke: FDZ.col(z, st[k]), w: 1.4 }); D.text(z.g, t, x + 20, 267, { s: 11.5, c: c.ink }); });
      const w = (z.W - 40) / 2;
      FDZ.node(z, 14, 290, w, 60, 'Message', f.gone ? 'deleted after an ack' : `comes back in ${f.left} s if nobody confirms`, { col: f.gone ? 'green' : 'orange', on: true, s: 12.5 });
      FDZ.node(z, 26 + w, 290, w, 60, 'The work was finished', `${f.dn} time${f.dn === 1 ? '' : 's'}`, { col: f.dn > 1 ? 'red' : f.dn ? 'green' : 'accent', on: true, s: 12.5 });
    }
  });
})();

/* =====================================================================================================
   2.5  At most once, at least once, and an effect that happens once
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const MODE = { ack: 'ack first, then work', work: 'work first, then ack', note: 'work and a note of the number in one transaction, then ack' };
  const TR = { none: 'nothing goes wrong', crash: 'the worker crashes between the two steps', lost: 'the ack gets lost on the network' };
  CW.trace('sdqonce', {
    title: 'Where the crash falls decides what happens to the money',
    sub: 'Message 7 says: add 500 rupees to the account. The worker has to do the work and to confirm it. Choose the order of the two steps and the trouble.',
    ask: 'A message says add 500 rupees. The worker does it, and then the power fails. Was the work done? The queue does not know. What should it do now?',
    rule: 'ACK FIRST CAN LOSE WORK.  WORK FIRST CAN REPEAT IT',
    take: f => { const l = f[f.length - 1]; return l.bal === 500 ? (l.n > 1 ? 'The message came twice and the money moved once. The note about message 7 made the second delivery harmless.' : 'Everything went well this time. The order of the two steps matters only on a bad day.') : l.bal === 0 ? 'The money never arrived, and the queue believes that all is done. This is at most once.' : 'The account got 1,000 rupees for one message. This is at least once without protection.'; },
    W: 660, H: 372,
    params: [
      { k: 'mode', label: 'What the worker does', type: 'select', v: 'work', opts: Object.entries(MODE) },
      { k: 'tr', label: 'Trouble', type: 'select', v: 'crash', opts: Object.entries(TR) }
    ],
    tips: [
      { t: 'Ack first, and a crash. The work is lost.', set: { mode: 'ack', tr: 'crash' }, play: true },
      { t: 'Work first, and the same crash. The work is done twice.', set: { mode: 'work', tr: 'crash' }, play: true },
      { t: 'Work and note in one transaction, the same crash.', set: { mode: 'note', tr: 'crash' }, play: true },
      { t: 'Nobody crashes and only the ack is lost. The result is the same as with a crash.', set: { mode: 'work', tr: 'lost' }, play: true }
    ],
    code: {
      python: `message = queue.receive()

@af queue.ack(message)              # ack first
@w1 account.add(500)

@w2 account.add(500)                # work first
@ab queue.ack(message)

@tx with database.transaction():    # work and note together
@nt     if note_is_new(message.id):
@w3         account.add(500)
@ac queue.ack(message)`
    },
    frames(p) {
      let bal = 0, note = false, inq = true, n = 0; const fr = [];
      const push = (say, calc, line, o = {}) => fr.push({ say, calc, line, bal, note, inq, n, ...o });
      push('Message 7 is waiting in the queue. The account is empty.', 'account 0', 'w1', { at: 'queue' });
      const L = { ack: ['af', 'w1'], work: ['w2', 'ab'], note: ['nt', 'ac'] }[p.mode];
      for (let d = 1; d <= 2 && inq; d++) {
        const bad = d === 1 ? p.tr : 'none'; n = d;
        push(d === 1 ? 'The queue delivers message 7 to a worker and hides it.' : 'No ack arrived in time, so the queue delivers message 7 again.', `delivery ${d}`, L[0], { at: 'worker' });
        const work = () => {
          if (p.mode === 'note' && note) push('The worker looks for a note about message 7 and finds one. It leaves the account alone.', 'note exists, skip', ['tx', 'nt'], { at: 'worker', hot: 'note' });
          else { bal += 500; if (p.mode === 'note') { note = true; push('The money and the note about message 7 are saved together, in one transaction.', `account ${bal}, note 7`, ['tx', 'nt', 'w3'], { at: 'worker', hot: 'acc' }); } else push(`The worker adds 500 to the account. It now holds ${bal}.`, `account ${bal}`, L[p.mode === 'ack' ? 1 : 0], { at: 'worker', hot: 'acc' }); }
        };
        const ack = () => { if (bad === 'lost') push('The worker sends the ack, but it never reaches the queue. The worker is happy, and the queue hears nothing.', 'ack lost', p.mode === 'ack' ? 'af' : L[1], { at: 'worker', cut: true }); else { inq = false; push('The ack arrives, and the queue deletes the message.', 'ack, message deleted', p.mode === 'ack' ? 'af' : L[1], { at: 'worker', acked: true }); } };
        const die = () => push(`The worker crashes. ${inq ? 'The queue has got no ack.' : 'The queue has already deleted the message, so nobody will try again.'}`, 'crash', '', { at: 'dead' });
        if (p.mode === 'ack') { ack(); if (bad === 'crash') { die(); continue; } work(); } else { work(); if (bad === 'crash') { die(); continue; } ack(); }
      }
      push(bal === 500 ? 'The end. The account holds 500, as it should.' : bal === 0 ? 'The end. The account holds nothing, and the message is gone.' : 'The end. The account holds 1,000 instead of 500.', `account ${bal}, wanted 500`, '', { at: 'end', fin: true });
      return fr.map(f => Object.assign(f, { p: { ...p } }));
    },
    paint(z, f) {
      const c = z.col;
      const q = FDZ.node(z, 14, 40, 170, 90, 'Queue', f.inq ? (f.at === 'queue' ? 'message 7 is visible' : 'message 7 is hidden, waiting for the ack') : 'empty, message 7 was deleted', { col: f.inq ? 'orange' : 'ink2', on: f.at === 'queue' });
      const w = FDZ.node(z, 262, 40, 150, 90, 'Worker', f.at === 'dead' ? 'crashed' : f.at === 'worker' ? 'has message 7' : 'free', { col: f.at === 'dead' ? 'red' : 'accent', on: f.at === 'worker' || f.at === 'dead' });
      const a = FDZ.node(z, 490, 40, 156, 90, 'Account', '', { col: f.fin ? (f.bal === 500 ? 'green' : 'red') : 'green', on: f.hot === 'acc' || f.fin });
      D.text(z.g, String(f.bal), 568, 98, { a: 'center', s: 26, b: true, c: c.ink });
      if (f.at === 'worker' && !f.acked && !f.cut && !f.hot) FDZ.link(z, q, w, '', { col: 'orange' });
      if (f.hot === 'acc') FDZ.link(z, w, a, '+500', { col: 'green' });
      if (f.acked) FDZ.link(z, w, q, 'ack', { col: 'green' });
      if (f.cut) { FDZ.link(z, w, q, '', { col: 'red', dash: [5, 5] }); D.text(z.g, '×', 223, 87, { a: 'center', bl: 'middle', s: 26, b: true, c: c.red }); }
      FDZ.node(z, 490, 150, 156, 62, 'Notes in the database', f.p.mode === 'note' ? (f.note ? 'message 7 is done' : 'none') : 'not used', { col: f.note ? 'green' : undefined, on: f.hot === 'note', dim: f.p.mode !== 'note' });
      FDZ.node(z, 14, 150, 398, 62, 'Order: ' + { ack: 'ack, then work', work: 'work, then ack', note: 'work with note, then ack' }[f.p.mode], 'Trouble: ' + TR[f.p.tr], { col: 'cv' });
      FDZ.meter(z, 14, 236, z.W - 28, 'deliveries', f.n, 2, { lw: 120, col: 'orange' });
      FDZ.meter(z, 14, 264, z.W - 28, 'money moved', f.bal, 1000, { lw: 120, col: f.bal > 500 ? 'red' : 'green' });
      FDZ.meter(z, 14, 292, z.W - 28, 'money wanted', 500, 1000, { lw: 120, col: 'ink2' });
      if (f.fin) FDZ.banner(z, f.bal === 500 ? 'Correct: 500 rupees' : f.bal ? 'Wrong: paid twice' : 'Wrong: the work is lost', f.bal === 500);
    }
  });
})();

/* =====================================================================================================
   2.5  A message that never works: retries, the back of the line and the dead letter queue
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdqpoison', {
    title: 'One broken message and a line behind it',
    sub: 'One worker, and each step is one try. A name with a capital letter is a broken message that fails every time. Zero tries allowed means without a limit.',
    ask: 'One letter cannot be delivered, because the address is nonsense. The postman tries it again and again. What happens to all the other letters behind it?',
    rule: 'AFTER N FAILED TRIES THE MESSAGE LEAVES THE LINE',
    take: f => { const l = f[f.length - 1]; return l.dead.length ? `${l.done.length} good messages are done after ${l.tries} tries, and ${l.dead.join(' and ')} wait${l.dead.length > 1 ? '' : 's'} in the dead letter queue for a human. ${l.wasted} tries were wasted, which is the price of the limit.` : l.q.length ? `After ${l.tries} tries ${l.q.length} message${l.q.length > 1 ? 's are' : ' is'} still in the line. Without a limit a broken message is tried for ever.` : 'All messages worked. No broken one was in the list.'; },
    W: 660, H: 356,
    params: [
      { k: 'msgs', label: 'Messages, a capital letter is broken', type: 'text', v: 'a b X c d e' },
      { k: 'max', label: 'Tries allowed (0 = no limit)', min: 0, max: 5, v: 3 },
      { k: 'back', label: 'A failed message goes', type: 'select', v: 'front', opts: [['front', 'to the front, order is kept'], ['back', 'to the back of the line']] }
    ],
    tips: [
      { t: 'No limit, and the order must be kept. The line stands still.', set: { msgs: 'a b X c d e', max: 0, back: 'front' }, play: true },
      { t: 'No limit, but failed messages go to the back. The others get through, and X circles for ever.', set: { msgs: 'a b X c d e', max: 0, back: 'back' }, play: true },
      { t: 'Three tries, then the dead letter queue.', set: { msgs: 'a b X c d e', max: 3, back: 'front' }, play: true },
      { t: 'Two broken messages, and failed ones go to the back.', set: { msgs: 'a X b Y c', max: 2, back: 'back' }, play: true }
    ],
    code: {
      python: `message = queue.receive()
@try message.tries += 1
@ok if handle(message):
@ack     queue.ack(message)
@dead elif message.tries >= MAX_TRIES:
@dlq     dead_letters.add(message)
@no else:
@again     queue.put_back(message)`
    },
    frames(p) {
      const ms = SBZ.words(p.msgs, 'Messages', 10);
      if (new Set(ms).size !== ms.length) throw new Error('Give each message its own name, so that you can follow it.');
      let q = ms.map(m => ({ m, t: 0 })); const done = [], dead = []; let tries = 0, wasted = 0;
      const snap = o => ({ q: q.map(x => ({ ...x })), done: done.slice(), dead: dead.slice(), tries, wasted, ...o });
      const fr = [snap({ say: `${ms.length} messages stand in a line. ${ms.filter(m => m !== m.toLowerCase()).join(' and ') || 'None'} ${ms.filter(m => m !== m.toLowerCase()).length > 1 ? 'are' : 'is'} broken, but the queue does not know that.`, calc: `${ms.length} messages`, line: 'try' })];
      while (q.length && tries < 16) {
        const x = q.shift(); x.t++; tries++;
        if (x.m === x.m.toLowerCase()) { done.push(x.m); fr.push(snap({ now: x.m, ok: true, say: `${x.m} works on try ${x.t}. The worker sends the ack.`, calc: `${x.m}: try ${x.t} ok`, line: ['try', 'ok', 'ack'] })); }
        else if (p.max && x.t >= p.max) { wasted++; dead.push(x.m); fr.push(snap({ now: x.m, say: `${x.m} fails for the ${['', 'first', 'second', 'third', 'fourth', 'fifth'][x.t]} time, and that is the limit. It goes to the dead letter queue, and the line can move on.`, calc: `${x.m}: try ${x.t} failed → dead letters`, line: ['try', 'dead', 'dlq'] })); }
        else { wasted++; if (p.back === 'back') q.push(x); else q.unshift(x); fr.push(snap({ now: x.m, say: `${x.m} fails on try ${x.t}. ${p.back === 'back' ? 'It goes to the back of the line and will come again.' : `It goes to the front again, and ${q.length - 1} message${q.length === 2 ? ' waits' : 's wait'} behind it.`}`, calc: `${x.m}: try ${x.t} failed`, line: ['try', 'no', 'again'] })); }
      }
      return fr;
    },
    paint(z, f) {
      const c = z.col, bad = m => m !== m.toLowerCase();
      const row = (t, y, list, col, w) => {
        MLZ.rr(z.g, 14, y, w, 70, 10, { fill: c.surf, stroke: c.line, w: 1.2 });
        D.text(z.g, t, 24, y + 19, { s: 12, b: true, c: c.ink2 });
        list.forEach((x, i) => { const m = x.m || x; SBZ.chip(z, 24 + i * 44, y + 30, 38, 30, m, { col: bad(m) ? 'red' : col, on: m === f.now, s: 14 }); });
      };
      row(`Line: ${f.q.length} waiting, the left one is next`, 14, f.q, 'accent', 470);
      const w = FDZ.node(z, 508, 14, 138, 70, 'Worker', f.now ? `${f.now} ${f.ok ? 'works' : 'fails'}` : 'ready', { col: f.now ? (f.ok ? 'green' : 'red') : 'accent', on: true, s: 13 });
      FDZ.link(z, { x: 14, y: 14, w: 470, h: 70 }, w, '');
      row(`Done: ${f.done.length}`, 104, f.done, 'green', z.W - 28);
      row(`Dead letter queue: ${f.dead.length}`, 194, f.dead, 'red', z.W - 28);
      FDZ.meter(z, 14, 284, z.W - 28, 'tries', f.tries, 16, { lw: 110 });
      FDZ.meter(z, 14, 312, z.W - 28, 'of them failed', f.wasted, 16, { lw: 110, col: 'red' });
    }
  });
})();

/* =====================================================================================================
   2.5  Too much work: a queue without a limit, a queue with one, and the order of service
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdqpress', {
    title: 'When more arrives than can be done',
    sub: 'Every second new requests arrive. A person waits some seconds and then goes away. The server cannot see that and still does the work. The number on a chip is the age of the request in seconds.',
    ask: 'A server is fully busy all day, it finishes ten requests every second, and still nobody gets a useful answer. How is that possible?',
    rule: 'WORK THAT IS FINISHED TOO LATE IS NOT WORK, IT IS HEAT',
    take: f => { const l = f[f.length - 1]; return `${l.good} answers came in time, ${l.late} came too late, and ${l.ref} requests were refused at once. ${l.late > l.good ? 'The server was busy the whole time, mostly for people who had already left.' : l.p.lim ? 'The short line kept the work fresh. The refused ones know it at once and can try elsewhere.' : l.p.ord === 'new' ? 'Serving the newest first keeps answers useful, and the old ones at the bottom are lost.' : l.late ? 'The line is long enough that more and more answers come too late.' : 'The server kept up with the work.'}`; },
    W: 660, H: 400,
    params: [
      { k: 'arr', label: 'Arrive per second', min: 1, max: 9, v: 8 },
      { k: 'cap', label: 'Server finishes per second', min: 1, max: 9, v: 4 },
      { k: 'pat', label: 'People wait at most (s)', min: 1, max: 8, v: 3 },
      { k: 'lim', label: 'Limit of the line (0 = none)', min: 0, max: 40, v: 0 },
      { k: 'ord', label: 'Who is next', type: 'select', v: 'old', opts: [['old', 'the oldest'], ['new', 'the newest']] }
    ],
    tips: [
      { t: 'No limit. Watch the ages of the served ones grow past 3 seconds.', set: { arr: 8, cap: 4, pat: 3, lim: 0, ord: 'old' }, play: true },
      { t: 'At most 12 may wait. Some are refused, and all answers are useful.', set: { arr: 8, cap: 4, pat: 3, lim: 12, ord: 'old' }, play: true },
      { t: 'No limit, but the newest is served first.', set: { arr: 8, cap: 4, pat: 3, lim: 0, ord: 'new' }, play: true }
    ],
    code: {
      python: `@arrive for request in new_requests:
@full     if len(line) >= LIMIT:
@refuse         refuse(request)             # 503, at once
@join     else: line.append(request)

@next request = line.pop(0)                # oldest first
@next2 request = line.pop()                 # newest first
@serve answer(request)`
    },
    frames(p) {
      let q = [], good = 0, late = 0, ref = 0; const fr = [];
      for (let t = 0; t < 16; t++) {
        let r = 0;
        for (let k = 0; k < p.arr; k++) if (p.lim && q.length >= p.lim) { ref++; r++; } else q.push(t);
        const out = p.ord === 'old' ? q.splice(0, p.cap) : q.splice(Math.max(0, q.length - p.cap));
        const ages = out.map(c => t - c), bad = ages.filter(a => a > p.pat).length; late += bad; good += ages.length - bad;
        const say = `${p.arr} arrive${r ? `, and ${r} ${r === 1 ? 'is' : 'are'} refused because the line is full` : ''}. The server finishes ${ages.length}. ${bad ? `${bad === ages.length ? 'All' : bad} of them waited more than ${p.pat} seconds, so the people have already left.` : 'All of them are still in time.'}`;
        fr.push({ t, q: q.map(c => t - c), ages, r, good, late, ref, say, calc: `second ${t + 1}: in time ${good}, too late ${late}, refused ${ref}, waiting ${q.length}`, line: ['arrive', ...(r ? ['full', 'refuse'] : ['join']), p.ord === 'old' ? 'next' : 'next2', 'serve'] });
      }
      return fr.map(f => Object.assign(f, { p: { ...p } }));
    },
    paint(z, f) {
      const c = z.col, col = a => a > f.p.pat ? 'red' : a > f.p.pat / 2 ? 'orange' : 'green';
      D.text(z.g, `served in this second (age in seconds)`, 14, 18, { s: 12, b: true, c: c.ink2 });
      f.ages.forEach((a, i) => SBZ.chip(z, 14 + i * 46, 28, 40, 30, a, { col: col(a), on: true, s: 14 }));
      D.text(z.g, `refused now: ${f.r}`, 500, 48, { s: 13, b: true, c: f.r ? c.red : c.ink2 });
      MLZ.rr(z.g, 14, 74, z.W - 28, 176, 10, { fill: c.surf, stroke: c.line, w: 1.2 });
      D.text(z.g, `waiting: ${f.q.length}${f.p.lim ? ' of at most ' + f.p.lim : ', no limit'}`, 24, 94, { s: 12.5, b: true, c: c.ink });
      const show = f.q.slice(0, 80);
      show.forEach((a, i) => SBZ.chip(z, 24 + (i % 16) * 38.2, 104 + Math.floor(i / 16) * 28, 34, 24, a, { col: col(a), s: 11 }));
      if (f.q.length > 80) D.text(z.g, `and ${f.q.length - 80} more`, z.W - 110, 94, { s: 11.5, c: c.ink2 });
      const mx = 16 * f.p.arr;
      FDZ.meter(z, 14, 272, z.W - 28, 'in time', f.good, mx, { lw: 90, col: 'green' });
      FDZ.meter(z, 14, 300, z.W - 28, 'too late', f.late, mx, { lw: 90, col: 'red' });
      FDZ.meter(z, 14, 328, z.W - 28, 'refused', f.ref, mx, { lw: 90, col: 'orange' });
      D.text(z.g, `green is fresh, orange is getting old, red is older than ${f.p.pat} s`, 14, 378, { s: 11.5, c: c.ink2 });
    }
  });
})();

/* =====================================================================================================
   2.6  Counting requests in a window: fixed, a log of times, and two counters
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const WIN = 60, NAMES = { fixed: 'fixed window', log: 'log of times', two: 'two counters' };
  CW.trace('sdrlwin', {
    title: 'Three ways to count the last minute',
    sub: 'Each number is the second in which a request arrives. The dashed lines are the starts of the minutes. Green requests are let through and red ones are refused.',
    ask: 'The limit is five requests per minute. A customer sends ten within twenty seconds and all ten are let through. Nobody broke the rule. How is that possible?',
    rule: 'A LIMIT PER MINUTE DEPENDS ON WHERE THE MINUTE BEGINS',
    take: f => { const l = f[f.length - 1]; return `With the ${NAMES[l.p.rule]} the busiest 60 seconds had ${l.worst} allowed requests, and the limit is ${l.p.lim}. ${l.p.rule === 'fixed' ? (l.worst > l.p.lim ? 'The counter jumps back to zero at the start of a minute, and a crowd around that moment is counted in two halves.' : 'This time no crowd stood around the start of a minute.') : l.p.rule === 'log' ? 'It is exact, and it must remember one time for each request.' : 'It guesses how the last minute was spread, needs two numbers, and is nearly exact.'}`; },
    W: 660, H: 356,
    params: [
      { k: 'rule', label: 'Rule', type: 'select', v: 'fixed', opts: Object.entries(NAMES) },
      { k: 'arr', label: 'Seconds of the requests (0 to 179)', type: 'text', v: '50 52 54 56 58 61 63 65 67 69 112 118' },
      { k: 'lim', label: 'Limit per 60 seconds', min: 1, max: 9, v: 5 }
    ],
    tips: [
      { t: 'A crowd around second 60 with the fixed window. All ten get through.', set: { rule: 'fixed', arr: '50 52 54 56 58 61 63 65 67 69 112 118', lim: 5 }, play: true },
      { t: 'The same crowd with a log of times.', set: { rule: 'log', arr: '50 52 54 56 58 61 63 65 67 69 112 118', lim: 5 }, play: true },
      { t: 'The same with two counters. Read the estimate on the notepad.', set: { rule: 'two', arr: '50 52 54 56 58 61 63 65 67 69 112 118', lim: 5 }, play: true }
    ],
    code: {
      python: `@f1 count[now // 60] += 1                     # fixed window
@f2 allowed = count[now // 60] <= LIMIT

@l1 times = [t for t in times if t > now - 60]    # log of times
@l2 allowed = len(times) < LIMIT

@t1 share = (60 - now % 60) / 60              # two counters
@t2 estimate = last_minute * share + this_minute
@t3 allowed = estimate < LIMIT`
    },
    frames(p) {
      const arr = SBZ.ints(p.arr, 'Seconds', 0, 179, 18).sort((a, b) => a - b);
      const cnt = {}, ok = []; let times = [];
      const worst = () => { const g = arr.filter((_, i) => ok[i]); return Math.max(0, ...g.map(t => g.filter(x => x >= t && x < t + WIN).length)); };
      const fr = [{ i: -1, ok: [], worst: 0, say: `At most ${p.lim} requests may pass in 60 seconds. The rule is the ${NAMES[p.rule]}.`, calc: `limit ${p.lim} per 60 s`, line: { fixed: 'f1', log: 'l1', two: 't1' }[p.rule] }];
      arr.forEach((t, i) => {
        const w = Math.floor(t / WIN); let y, say, calc, line, from = w * WIN;
        if (p.rule === 'fixed') { cnt[w] = (cnt[w] || 0) + 1; y = cnt[w] <= p.lim; say = `Second ${t} belongs to minute ${w + 1}. It is request number ${cnt[w]} there, so it is ${y ? 'let through' : 'refused'}.${cnt[w] === 1 && w ? ' The counter has just started again at zero.' : ''}`; calc = `${t}: count ${cnt[w]} ${y ? '≤' : '>'} ${p.lim}`; line = ['f1', 'f2']; }
        else if (p.rule === 'log') { times = times.filter(x => x > t - WIN); const n = times.length; y = n < p.lim; if (y) times.push(t); from = t - WIN; say = `We look back from second ${t} to second ${Math.max(0, t - WIN)}. ${n} request${n === 1 ? ' was' : 's were'} let through in that time, so this one is ${y ? 'let through' : 'refused'}.`; calc = `${t}: ${n} ${y ? '<' : '≥'} ${p.lim}`; line = ['l1', 'l2']; }
        else { const s = (WIN - t % WIN) / WIN, a = cnt[w - 1] || 0, b = cnt[w] || 0, e = a * s + b; y = e < p.lim; if (y) cnt[w] = b + 1; from = t - WIN; say = `Second ${t % WIN} of minute ${w + 1}. ${Math.round(s * 100)} percent of the last minute still count, so the estimate is ${SDZ.r(e, 2)} and the request is ${y ? 'let through' : 'refused'}.`; calc = `${t}: ${a} × ${SDZ.r(s, 2)} + ${b} = ${SDZ.r(e, 2)} ${y ? '<' : '≥'} ${p.lim}`; line = ['t1', 't2', 't3']; }
        ok.push(y);
        fr.push({ i, ok: ok.slice(), worst: worst(), say, calc, line, from, to: p.rule === 'fixed' ? from + WIN : t, y });
      });
      fr[fr.length - 1].fin = true;
      return fr.map(f => Object.assign(f, { arr, p: { ...p } }));
    },
    paint(z, f) {
      const c = z.col, X = t => 24 + t / 180 * (z.W - 48), Y = 176;
      D.text(z.g, 'the window that is counted now', 24, 20, { s: 12, b: true, c: c.ink2 });
      if (f.i >= 0) { const a = X(Math.max(0, f.from)), b = X(Math.min(180, f.to)); MLZ.rr(z.g, a, 30, Math.max(4, b - a), Y - 30, 8, { fill: FDZ.tint(z, 'accent', 0.16), stroke: FDZ.col(z, 'accent'), w: 1.4 }); }
      [0, 60, 120, 180].forEach((t, i) => { D.line(z.g, X(t), 30, X(t), Y + 8, c.ink2, 1.2, [5, 5]); D.text(z.g, String(t), X(t), Y + 22, { a: 'center', s: 11, c: c.ink2 }); if (i < 3) D.text(z.g, `minute ${i + 1}`, X(t + 30), Y + 40, { a: 'center', s: 11.5, b: true, c: c.ink2 }); });
      D.line(z.g, 24, Y, z.W - 24, Y, c.ink, 1.6);
      let last = [-99, -99, -99, -99, -99];
      f.arr.forEach((t, i) => {
        let r = last.findIndex(x => X(t) - x > 28); if (r < 0) r = i % 5; last[r] = X(t);
        const y = Y - 26 - r * 24, on = i === f.i, col = i > f.i ? undefined : f.ok[i] ? 'green' : 'red';
        D.line(z.g, X(t), y + 10, X(t), Y, on ? c.ink : c.line, 1);
        SBZ.chip(z, X(t) - 13, y - 10, 26, 20, t, { col, on, dim: i > f.i, s: 11 });
      });
      const n = f.ok.filter(Boolean).length, w = (z.W - 64) / 3;
      FDZ.node(z, 14, 236, w, 52, 'Let through', String(n), { col: 'green', s: 13 });
      FDZ.node(z, 32 + w, 236, w, 52, 'Refused', String(f.ok.length - n), { col: 'red', s: 13 });
      FDZ.node(z, 50 + 2 * w, 236, w, 52, 'Busiest 60 seconds', `${f.worst} allowed`, { col: f.worst > f.p.lim ? 'red' : 'green', on: f.worst > f.p.lim, s: 13 });
      if (f.fin) FDZ.banner(z, f.worst > f.p.lim ? `${f.worst} in 60 seconds, and ${f.p.lim} were allowed` : `Never more than ${f.p.lim} in 60 seconds`, f.worst <= f.p.lim);
    }
  });
})();

/* =====================================================================================================
   2.6  Token bucket and leaky bucket, second by second
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdrlbucket', {
    title: 'A bucket of tokens, or a bucket with a hole',
    sub: 'The numbers are the requests that arrive in each second. A token bucket lets a request pass if a token is there. A leaky bucket lets requests wait inside and drips them out at an even pace.',
    ask: 'A user opens a page, and the page sends eight requests at once. Then nothing for ten seconds. Should a limit of one per second refuse seven of them?',
    rule: 'THE SIZE ALLOWS THE BURST, THE RATE LIMITS THE LONG RUN',
    take: f => { const l = f[f.length - 1]; return l.p.kind === 'tok' ? `${l.yes} requests passed at once and ${l.no} were refused. In the long run nobody gets more than ${l.p.rate} per second, and a quiet customer saves up for a burst of ${l.p.size}.` : `${l.yes} requests went through at an even pace of at most ${l.p.rate} per second, and ${l.no} found the bucket full. The service behind it never sees a burst, and the requests pay with waiting.`; },
    W: 660, H: 380,
    params: [
      { k: 'kind', label: 'Kind', type: 'select', v: 'tok', opts: [['tok', 'token bucket'], ['leak', 'leaky bucket, requests wait']] },
      { k: 'size', label: 'Size of the bucket', min: 1, max: 10, v: 5 },
      { k: 'rate', label: 'Rate per second', min: 1, max: 4, v: 1 },
      { k: 'arr', label: 'Requests in each second', type: 'text', v: '5 3 0 0 0 0 4 1 1 1 1 1' }
    ],
    tips: [
      { t: 'The token bucket. A burst of five passes, and later a quiet time fills the bucket again.', set: { kind: 'tok', size: 5, rate: 1, arr: '5 3 0 0 0 0 4 1 1 1 1 1' }, play: true },
      { t: 'The same requests with a leaky bucket. Look at what leaves in each second.', set: { kind: 'leak', size: 5, rate: 1, arr: '5 3 0 0 0 0 4 1 1 1 1 1' }, play: true },
      { t: 'A bucket of size one. There is no burst at all.', set: { kind: 'tok', size: 1, rate: 1, arr: '5 3 0 0 0 0 4 1 1 1 1 1' }, play: true }
    ],
    code: {
      python: `@fill tokens = min(SIZE, tokens + RATE)       # each second, token bucket
@if1 if tokens >= 1:
@ok1     tokens -= 1; allow()
@no1 else: refuse()

@if2 if waiting < SIZE:                        # leaky bucket
@ok2     waiting += 1
@no2 else: refuse()
@drip serve(min(waiting, RATE))                # each second`
    },
    frames(p) {
      const arr = SBZ.ints(p.arr, 'Requests', 0, 9, 16), tok = p.kind === 'tok';
      let lv = tok ? p.size : 0, yes = 0, no = 0; const out = [];
      const fr = [{ i: -1, lv, yes, no, out: [], say: tok ? `The bucket starts full with ${p.size} token${p.size > 1 ? 's' : ''}. ${p.rate} new one${p.rate > 1 ? 's' : ''} fall${p.rate > 1 ? '' : 's'} in each second.` : `The bucket is empty and has room for ${p.size} waiting request${p.size > 1 ? 's' : ''}. ${p.rate} can leave in each second.`, calc: `size ${p.size}, rate ${p.rate}/s`, line: tok ? 'fill' : 'if2' }];
      arr.forEach((n, i) => {
        let say, calc, line, a, r, went;
        if (tok) { const b = i ? Math.min(p.size, lv + p.rate) : lv; a = Math.min(n, b); r = n - a; lv = b - a; went = a;
          say = `${i ? (b === p.size ? 'The bucket is full. ' : `Now ${b} token${b === 1 ? ' is' : 's are'} in the bucket. `) : ''}${n ? `${n} request${n > 1 ? 's' : ''} arrive${n > 1 ? '' : 's'}, and ${r ? `${a} find${a === 1 ? 's' : ''} a token. ${r} ${r === 1 ? 'is' : 'are'} refused.` : (n > 1 ? 'every one finds a token.' : 'it finds a token.')}` : 'Nobody comes, and the tokens are saved.'}`;
          calc = `second ${i + 1}: ${b} − ${a} = ${lv} left, refused ${r}`; line = ['fill', ...(a ? ['if1', 'ok1'] : []), ...(r ? ['no1'] : [])]; }
        else { a = Math.min(n, p.size - lv); r = n - a; const b = lv + a; went = Math.min(b, p.rate); lv = b - went;
          say = `${n ? `${n} request${n > 1 ? 's' : ''} arrive${n > 1 ? '' : 's'}. ${r ? `${a} fit${a === 1 ? 's' : ''} into the bucket and ${r} ${r === 1 ? 'is' : 'are'} refused.` : `There is room for ${n > 1 ? 'all of them' : 'it'}.`}` : 'Nobody comes.'} ${went ? `${went} leave${went === 1 ? 's' : ''} through the hole, and ${lv} still wait${lv === 1 ? 's' : ''}.` : 'Nothing is waiting.'}`;
          calc = `second ${i + 1}: ${b} − ${went} = ${lv} waiting, refused ${r}`; line = [...(a ? ['if2', 'ok2'] : []), ...(r ? ['no2'] : []), 'drip']; }
        yes += went; no += r; out.push([went, r]);
        fr.push({ i, lv, yes, no, out: out.slice(), say, calc, line, went, r });
      });
      return fr.map(f => Object.assign(f, { arr, p: { ...p } }));
    },
    paint(z, f) {
      const c = z.col, tok = f.p.kind === 'tok', n = f.arr.length;
      // the bucket
      const bx = 44, by = 40, bw = 170, bh = 150;
      z.g.beginPath(); z.g.moveTo(bx, by); z.g.lineTo(bx + 20, by + bh); z.g.lineTo(bx + bw - 20, by + bh); z.g.lineTo(bx + bw, by);
      z.g.strokeStyle = c.ink; z.g.lineWidth = 3; z.g.stroke();
      for (let k = 0; k < f.p.size; k++) { const col = k % 5, row = Math.floor(k / 5), x = bx + 37 + col * 24, y = by + bh - 20 - row * 34; if (k < f.lv) D.circle(z.g, x, y, 10, { fill: FDZ.col(z, tok ? 'orange' : 'accent') }); else D.circle(z.g, x, y, 10, { stroke: c.line, w: 1.6 }); }
      D.text(z.g, tok ? `${f.lv} of ${f.p.size} tokens` : `${f.lv} of ${f.p.size} waiting`, bx + bw / 2, by - 14, { a: 'center', s: 13, b: true, c: c.ink });
      D.text(z.g, tok ? `+ ${f.p.rate} token${f.p.rate > 1 ? 's' : ''} per second` : `${f.p.rate} per second leave${f.p.rate > 1 ? '' : 's'}`, bx + bw / 2, by + bh + 20, { a: 'center', s: 12, c: c.ink2 });
      FDZ.node(z, 290, 30, 170, 74, tok ? 'Passed now' : 'Left the bucket now', f.i < 0 ? '0' : String(f.went), { col: 'green', on: f.went > 0, s: 16 });
      FDZ.node(z, 476, 30, 170, 74, 'Refused now', f.i < 0 ? '0' : String(f.r), { col: 'red', on: f.r > 0, s: 16 });
      FDZ.node(z, 290, 118, 170, 74, tok ? 'Passed so far' : 'Served so far', String(f.yes), { col: 'green', s: 16 });
      FDZ.node(z, 476, 118, 170, 74, 'Refused so far', String(f.no), { col: 'red', s: 16 });
      const X0 = 92, cw = (z.W - X0 - 14) / n;
      [['arrive', 228], [tok ? 'pass' : 'leave', 268], ['refused', 308]].forEach(([t, y]) => D.text(z.g, t, 14, y + 18, { s: 12, b: true, c: c.ink }));
      f.arr.forEach((v, i) => {
        SBZ.chip(z, X0 + i * cw, 228, cw - 4, 28, v, { col: i === f.i ? 'accent' : undefined, on: i === f.i, dim: i > f.i });
        const o = f.out[i]; SBZ.chip(z, X0 + i * cw, 268, cw - 4, 28, o ? o[0] : '', { col: o && o[0] ? 'green' : undefined }); SBZ.chip(z, X0 + i * cw, 308, cw - 4, 28, o ? o[1] : '', { col: o && o[1] ? 'red' : undefined });
        D.text(z.g, String(i + 1), X0 + i * cw + (cw - 4) / 2, 354, { a: 'center', s: 10.5, c: c.ink2 });
      });
      D.text(z.g, 'second', 14, 354, { s: 11, c: c.ink2 });
    }
  });
})();

/* =====================================================================================================
   2.6  Two app servers and one counter: the race and its cure
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const HOW = { get: 'GET, compare, SET', incr: 'INCR, then compare', lua: 'the whole decision as a script in Redis' };
  CW.trace('sdrlrace', {
    title: 'Two servers ask one counter',
    sub: 'The limit is 5 and the counter stands at 4, so exactly one more request may pass. Two requests of the same customer arrive at the same moment on two servers.',
    ask: 'One place is left. Two servers look at the counter at the same moment, and both see that one place is left. Who gets it?',
    rule: 'LOOKING AND WRITING MUST BE ONE STEP',
    take: f => { const l = f[f.length - 1]; return l.pass > 1 ? 'Both requests passed, and the counter says 5 although 6 were let through. Between looking and writing there was room for the other server.' : l.p.how === 'get' ? 'It worked this time, because the servers came one after another. The bug waits for a busier day.' : 'Exactly one request passed. Redis did each decision in one piece, so the order no longer matters.'; },
    W: 660, H: 420,
    params: [
      { k: 'how', label: 'How the servers count', type: 'select', v: 'get', opts: Object.entries(HOW) },
      { k: 'mix', label: 'Order of events', type: 'select', v: 'yes', opts: [['yes', 'mixed, the unlucky one'], ['no', 'one after the other']] }
    ],
    tips: [
      { t: 'GET and SET, in the unlucky order.', set: { how: 'get', mix: 'yes' }, play: true },
      { t: 'The same code on a quiet day. The test is green.', set: { how: 'get', mix: 'no' }, play: true },
      { t: 'INCR in the unlucky order.', set: { how: 'incr', mix: 'yes' }, play: true },
      { t: 'A script. Both servers send one message and get one answer.', set: { how: 'lua', mix: 'yes' }, play: true }
    ],
    code: {
      python: `@g1 count = redis.get(key)               # three steps
@g2 if count < LIMIT:
@g3     redis.set(key, count + 1)

@i1 count = redis.incr(key)              # one step, then compare
@i2 allowed = count <= LIMIT

@l1 allowed = take_token(keys=[key])     # the script decides`
    },
    frames(p) {
      let v = 4, pass = 0; const ev = [], fr = [{ ev: [], v, pass, say: 'The counter stands at 4 and the limit is 5. One place is left.', calc: 'counter 4, limit 5', line: '' }];
      const seen = {}, res = {};
      const step = { get: ['look', 'write'], incr: ['incr', 'cmp'], lua: ['lua'] }[p.how];
      const order = p.mix === 'yes' ? step.flatMap(s => [['A', s], ['B', s]]) : ['A', 'B'].flatMap(w => step.map(s => [w, s]));
      order.forEach(([w, s]) => {
        let say, calc, line;
        if (s === 'look') { seen[w] = v; ev.push([w, 'GET', String(v)]); say = `Server ${w} asks for the counter and gets ${v}.`; calc = `${w} sees ${v}`; line = 'g1'; }
        else if (s === 'write') { if (seen[w] < 5) { v = seen[w] + 1; pass++; res[w] = true; ev.push([w, `SET ${v}`, 'ok']); say = `Server ${w} remembers ${seen[w]}, which is below 5. It writes ${v} and lets the request pass.${pass > 1 ? ' That is one too many.' : ''}`; calc = `${w}: ${seen[w]} < 5, set ${v}, pass`; line = ['g2', 'g3']; } else { res[w] = false; ev.push([w, '', '']); say = `Server ${w} remembers ${seen[w]}, which is not below 5. It refuses the request.`; calc = `${w}: ${seen[w]} ≥ 5, refuse`; line = 'g2'; } }
        else if (s === 'incr') { v++; seen[w] = v; ev.push([w, 'INCR', String(v)]); say = `Redis adds one for server ${w} and answers ${v}. Nobody can come in between.`; calc = `${w} gets ${v}`; line = 'i1'; }
        else if (s === 'cmp') { res[w] = seen[w] <= 5; pass += res[w]; ev.push([w, '', '']); say = `Server ${w} got the number ${seen[w]}. ${res[w] ? 'It is not above 5, so the request passes.' : 'It is above 5, so the request is refused.'}`; calc = `${w}: ${seen[w]} ${res[w] ? '≤' : '>'} 5, ${res[w] ? 'pass' : 'refuse'}`; line = 'i2'; }
        else { res[w] = v < 5; if (res[w]) { v++; pass++; } ev.push([w, 'script', res[w] ? 'yes' : 'no']); say = `Redis runs the whole script for server ${w}. It ${res[w] ? 'finds one place, takes it and answers yes' : 'finds no place and answers no'}.`; calc = `${w}: ${res[w] ? 'yes' : 'no'}, counter ${v}`; line = 'l1'; }
        fr.push({ ev: ev.slice(), v, pass, res: { ...res }, say, calc, line });
      });
      fr.push({ ev: ev.slice(), v, pass, res: { ...res }, fin: true, say: `The end. ${pass} of the two requests passed, and one was allowed.`, calc: `passed ${pass}, allowed 1`, line: '' });
      return fr.map(f => Object.assign(f, { p: { ...p } }));
    },
    paint(z, f) {
      const c = z.col, xs = SDZ.lanes(z, ['Server A', 'Redis', 'Server B'], 90, z.W - 90, 12, 292);
      f.ev.forEach(([w, q, a], i) => {
        const x = w === 'A' ? xs[0] : xs[2], y = 58 + i * 58, me = i === f.ev.length - 1 && !f.fin;
        if (q) { SDZ.msg(z, x, xs[1], y, y, q, { col: me ? 'accent' : 'ink2' }); SDZ.msg(z, xs[1], x, y + 24, y + 24, a, { col: me ? 'green' : 'ink2' }); }
        else D.text(z.g, 'decides', x + (w === 'A' ? 12 : -12), y + 12, { a: w === 'A' ? 'left' : 'right', s: 11.5, b: true, c: c.ink2 });
      });
      const w = (z.W - 64) / 3, r = f.res || {}, st = k => r[k] === undefined ? 'waits' : r[k] ? 'passes' : 'refused';
      FDZ.node(z, 14, 306, w, 54, 'Request at A', st('A'), { col: r.A === undefined ? undefined : r.A ? 'green' : 'red', on: r.A !== undefined, s: 13 });
      FDZ.node(z, 32 + w, 306, w, 54, 'Counter in Redis', `${f.v}, the limit is 5`, { col: 'accent', on: true, s: 13 });
      FDZ.node(z, 50 + 2 * w, 306, w, 54, 'Request at B', st('B'), { col: r.B === undefined ? undefined : r.B ? 'green' : 'red', on: r.B !== undefined, s: 13 });
      if (f.fin) FDZ.banner(z, f.pass > 1 ? 'Six passed, and five were allowed' : 'Exactly five passed', f.pass <= 1);
    }
  });
})();

/* =====================================================================================================
   2.6  Load shedding: who is refused when the whole house is full
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const K = ['pay', 'browse', 'report'], SHARE = [2, 5, 3], COL = ['green', 'accent', 'orange'];
  CW.trace('sdshed', {
    title: 'The house is full. Who has to wait outside?',
    sub: 'The server can do a fixed number of requests per second. Three kinds arrive in the ratio 2 to 5 to 3: payments, visitors who browse, and reports. The list says how strong the load is, 10 is a normal day.',
    ask: 'Every single customer keeps to the limit, and together they are still too many. Somebody must be refused. Whom would you choose?',
    rule: 'REFUSE THE LEAST IMPORTANT FIRST, AND REFUSE EARLY',
    take: f => { const l = f[f.length - 1]; return `${l.lost[0]} payments were lost, ${l.lost[1]} page views and ${l.lost[2]} reports. ${l.p.pol === 'blind' ? 'A blind rule hits the most important requests as hard as the least important ones.' : l.lost[0] ? 'Even payments alone were more than the server can do.' : 'The same amount of work was refused, but the shop went on earning money.'}`; },
    W: 660, H: 376,
    params: [
      { k: 'pol', label: 'Who is refused', type: 'select', v: 'blind', opts: [['blind', 'anyone, by chance'], ['prio', 'the least important first']] },
      { k: 'load', label: 'Load in each second, 10 is normal', type: 'text', v: '10 12 20 30 30 20 12 10' },
      { k: 'cap', label: 'The server can do per second', min: 5, max: 40, v: 14 }
    ],
    tips: [
      { t: 'Refuse by chance. Look at the lost payments.', set: { pol: 'blind', load: '10 12 20 30 30 20 12 10', cap: 14 }, play: true },
      { t: 'The least important first.', set: { pol: 'prio', load: '10 12 20 30 30 20 12 10', cap: 14 }, play: true },
      { t: 'A terrible day. Now even browsing is switched off.', set: { pol: 'prio', load: '10 40 60 60 40 10', cap: 14 }, play: true }
    ],
    code: {
      python: `free = CAPACITY
@blind for request in shuffled(requests):        # blind
@prio for request in by_importance(requests):   # pay, browse, report
@if     if free > 0:
@do         free -= 1; answer(request)
@no     else: refuse(request)                 # 503, in microseconds`
    },
    frames(p) {
      const load = SBZ.ints(p.load, 'Load', 0, 90, 14), lost = [0, 0, 0];
      const fr = [{ i: -1, want: [0, 0, 0], got: [0, 0, 0], lost: [0, 0, 0], say: `The server can do ${p.cap} requests per second. A normal day brings 10.`, calc: `capacity ${p.cap}`, line: p.pol }];
      load.forEach((n, i) => {
        const want = [Math.round(n * 0.2), Math.round(n * 0.5), 0]; want[2] = n - want[0] - want[1];
        let got;
        if (n <= p.cap) got = want.slice();
        else if (p.pol === 'prio') { let left = p.cap; got = want.map(w => { const g = Math.min(w, left); left -= g; return g; }); }
        else { const e = want.map(w => w * p.cap / n); got = e.map(Math.floor); let rest = p.cap - got.reduce((a, b) => a + b, 0); e.map((x, k) => [x - Math.floor(x), k]).sort((a, b) => b[0] - a[0]).forEach(([, k]) => { if (rest > 0) { got[k]++; rest--; } }); }
        const d = want.map((w, k) => w - got[k]); d.forEach((x, k) => { lost[k] += x; });
        const all = d.reduce((a, b) => a + b, 0), parts = K.map((t, k) => d[k] ? `${d[k]} ${t}` : '').filter(Boolean);
        fr.push({ i, want, got, lost: lost.slice(), n, say: all ? `${n} requests arrive and ${p.cap} can be done. Refused: ${parts.join(', ')}.` : `${n} requests arrive. All of them fit, and nobody is refused.`, calc: `second ${i + 1}: ${n} arrive, ${n - all} done, ${all} refused`, line: [p.pol, 'if', 'do', ...(all ? ['no'] : [])] });
      });
      return fr.map(f => Object.assign(f, { load, p: { ...p } }));
    },
    paint(z, f) {
      const c = z.col, n = f.load.length, cw = (z.W - 28) / n;
      D.text(z.g, 'load in each second', 14, 16, { s: 11.5, b: true, c: c.ink2 });
      f.load.forEach((v, i) => SBZ.chip(z, 14 + i * cw, 24, cw - 4, 26, v, { col: i === f.i ? 'accent' : v > f.p.cap ? 'orange' : undefined, on: i === f.i, dim: i < f.i }));
      const mx = Math.max(f.p.cap, ...f.load) * 0.5;
      K.forEach((k, j) => {
        const y = 70 + j * 74, W = z.W - 260;
        D.text(z.g, k, 14, y + 22, { s: 14, b: true, c: c.ink });
        D.text(z.g, ['earns the money', 'the normal visit', 'can wait for the night'][j], 14, y + 42, { s: 11, c: c.ink2 });
        MLZ.rr(z.g, 170, y, W, 46, 8, { fill: c.surf, stroke: c.line, w: 1 });
        const a = f.want[j] / mx * W, b = f.got[j] / mx * W;
        if (a) MLZ.rr(z.g, 170, y, Math.max(6, a), 46, 8, { fill: FDZ.tint(z, 'red', 0.4) });
        if (b) MLZ.rr(z.g, 170, y, Math.max(6, b), 46, 8, { fill: FDZ.col(z, COL[j]) });
        D.text(z.g, `${f.got[j]} of ${f.want[j]}`, 170 + W + 10, y + 28, { s: 13.5, b: true, c: c.ink });
      });
      D.text(z.g, 'full colour is answered, light red is refused', 170, 302, { s: 11, c: c.ink2 });
      const w = (z.W - 64) / 3;
      K.forEach((k, j) => FDZ.node(z, 14 + j * (w + 18), 314, w, 50, `Lost so far: ${k}`, String(f.lost[j]), { col: f.lost[j] ? 'red' : 'green', on: j === 0, s: 13 }));
    }
  });
})();
