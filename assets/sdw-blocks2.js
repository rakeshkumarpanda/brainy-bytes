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
