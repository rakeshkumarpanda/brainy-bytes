/* ===== System Design, section 5 Data in motion: animations of chapters 5.3 (workflows) and 5.4 (batch and stream).
   Helpers: SDZ (assets/sdwidgets.js), FDZ (assets/fdwidgets.js) and SMZ (assets/sdw-motion.js, loaded before this file). ===== */

/* =====================================================================================================
   5.3  A saga: forward, and back again
   ===================================================================================================== */
(() => {
  CW.trace('sdmsaga', {
    title: 'A trip with several companies',
    sub: 'Each step is a booking in another company and is final at once. If a step fails, the finished ones are taken back, the last one first.',
    ask: 'The flight and the hotel are booked, and there is no car. No database can roll back three companies. What now?',
    rule: 'EACH STEP HAS AN UNDO.  AFTER A FAILURE THE UNDOS RUN IN REVERSE ORDER',
    take: f => { const l = f[f.length - 1]; return l.stuck ? 'The step that can never be undone was already done when another step failed. Now a person has to help. Put such a step at the end.' : l.failed ? `The trip did not take place, and every finished step was taken back. For ${SMZ.s(l.seen, 'step')} of time, others could see bookings of a trip that never was.` : 'All steps worked, and no undo was needed.'; },
    W: 660, H: 330,
    params: [
      { k: 'steps', label: 'Steps (add ! if it can never be undone)', type: 'text', v: 'flight hotel car pay! mail!' },
      { k: 'fail', label: 'This step fails (0 = none)', min: 0, max: 6, v: 3 },
      { k: 'bad', label: 'Undo needs extra tries', min: 0, max: 3, v: 0 }
    ],
    tips: [
      { t: 'The car fails. Watch the order in which things are taken back.', set: { steps: 'flight hotel car pay! mail!', fail: 3, bad: 0 }, play: true },
      { t: 'The same, and the hotel does not answer when it should cancel.', set: { steps: 'flight hotel car pay! mail!', fail: 3, bad: 2 }, play: true },
      { t: 'The mail is sent first. A mail cannot be called back.', set: { steps: 'mail! flight hotel car pay!', fail: 4, bad: 0 }, play: true },
      { t: 'Everything works.', set: { steps: 'flight hotel car pay! mail!', fail: 0, bad: 0 }, play: true }
    ],
    code: { python: `for step in steps:
@do     step.do()
@add     done.append(step)
@bad     # on a failure:
@rev     for old in reversed(done):
@try         while not old.undo():
@wait             wait_and_try_again()
@fin         old.state = "taken back"` },
    frames(p) {
      const st = SMZ.words(p.steps, 'Steps', 6, 9).map(w => ({ n: w.replace(/!/g, ''), hard: w.endsWith('!'), s: 'open' })), fr = []; let seen = 0, failed = false, stuck = false;
      const push = (say, calc, line, cur, o = {}) => fr.push({ st: st.map(x => ({ ...x })), say, calc, line, cur, seen, failed, stuck, ...o });
      push('A customer wants the whole trip. Nothing is booked.', 'start', '', -1);
      let i = 0;
      for (; i < st.length; i++) {
        if (i + 1 === p.fail) { st[i].s = 'failed'; failed = true; push(`Step ${i + 1}, ${st[i].n}, fails. ${i ? 'The steps before it are real and must be taken back.' : 'Nothing was done before it, so there is nothing to take back.'}`, `${st[i].n} failed`, 'bad', i); break; }
        st[i].s = 'done'; push(`Step ${i + 1}, ${st[i].n}, is done. The other company has saved it, and everybody can see it.${st[i].hard ? ' There is no way to undo it.' : ''}`, `${st[i].n} done`, ['do', 'add'], i);
      }
      if (failed) for (let j = i - 1; j >= 0; j--) {
        seen++;
        if (st[j].hard) { st[j].s = 'stuck'; stuck = true; push(`The step ${st[j].n} cannot be undone. All that is left is a second message that explains the mistake, or a person who calls.`, `${st[j].n} stays`, 'rev', j); continue; }
        if (j === i - 1) for (let k = 1; k <= p.bad; k++) { st[j].s = 'trying'; push(`Try ${k} to undo ${st[j].n}. No answer. An undo may not be given up, so it is tried again later.`, `undo ${st[j].n}, try ${k}`, ['try', 'wait'], j); }
        st[j].s = 'back'; push(`The step ${st[j].n} is taken back. The booking is not erased, it is marked as cancelled.`, `${st[j].n} cancelled`, ['rev', 'fin'], j);
      }
      return SMZ.done(fr, p);
    },
    paint(z, f) {
      const n = f.st.length, w = (z.W - 28) / n, C = { open: undefined, done: 'green', failed: 'red', trying: 'orange', back: 'purple', stuck: 'red' }, T = { open: 'not yet', done: 'done', failed: 'failed', trying: 'no answer', back: 'taken back', stuck: 'cannot go back' };
      SMZ.label(z, 'Forward', 14, 24, { c: z.col.ink2 }); MLZ.D.line(z.g, 80, 20, z.W - 20, 20, FDZ.col(z, f.failed ? 'ink2' : 'green'), 2); SMZ.label(z, '>', z.W - 22, 25);
      f.st.forEach((s, i) => FDZ.node(z, 14 + i * w, 44, w - 8, 84, `${i + 1}. ${s.n}`, T[s.s], { col: C[s.s], on: i === f.cur, dim: s.s === 'open', s: 12.5 }));
      f.st.forEach((s, i) => SMZ.chip(z, 14 + i * w, 140, w - 8, 30, s.hard ? 'no undo' : 'cancel ' + s.n, { col: s.s === 'back' ? 'purple' : s.s === 'trying' ? 'orange' : s.hard ? 'red' : undefined, on: i === f.cur && f.failed && s.s !== 'failed', dim: s.s !== 'back' && s.s !== 'trying' }));
      SMZ.label(z, 'Back', 14, 200, { c: z.col.ink2 }); MLZ.D.line(z.g, 80, 196, z.W - 20, 196, FDZ.col(z, f.failed ? 'purple' : 'ink2'), 2); SMZ.label(z, '<', 72, 201);
      const real = f.st.filter(s => s.s === 'done' || s.s === 'trying' || s.s === 'stuck').map(s => s.n), end = f.failed && !real.length;
      FDZ.node(z, 14, 226, z.W - 28, 84, 'What the world can see now', real.length ? 'Booked: ' + real.join(', ') : end ? 'Nothing is booked. The cancelled bookings stay in the records.' : 'Nothing is booked.', { col: f.failed ? (end ? 'green' : 'orange') : 'accent', on: true, s: 13 });
    }
  });
})();

/* =====================================================================================================
   5.3  Choreography and orchestration
   ===================================================================================================== */
(() => {
  const M = { dance: 'events, nobody in the middle', cond: 'one conductor' }, B = { ok: 'nothing', closed: 'the kitchen is closed', mute: 'the courier program is dead' };
  CW.trace('sdmorch', {
    title: 'Who leads the dinner',
    sub: 'An order needs payment, kitchen and courier. In one version each listens to the others. In the other a conductor calls them one by one.',
    ask: 'Three teams must work one after another. Should each team react to the one before, or should somebody lead?',
    rule: 'EVENTS: EACH KNOWS ITS NEIGHBOUR.  CONDUCTOR: ONE KNOWS ALL',
    take: f => { const l = f[f.length - 1], p = l.p; return p.bad === 'mute' ? (p.mode === 'dance' ? 'The meal gets cold and nobody misses it. Each team has done its part correctly, and no program knows that something should come next.' : 'The conductor was waiting for an answer, so it noticed the silence and could act.') : p.bad === 'closed' ? 'Both ways return the money. With events, the payment team had to know what a closed kitchen means. With a conductor, this knowledge is in one place.' : 'On a good day both do the same. Choose for the bad days.'; },
    W: 660, H: 350,
    params: [{ k: 'mode', label: 'Who leads', type: 'select', v: 'dance', opts: Object.entries(M) }, { k: 'bad', label: 'What goes wrong', type: 'select', v: 'ok', opts: Object.entries(B) }],
    tips: [
      { t: 'Events on a good day.', set: { mode: 'dance', bad: 'ok' }, play: true },
      { t: 'A conductor on the same day. Count the messages.', set: { mode: 'cond', bad: 'ok' }, play: true },
      { t: 'The kitchen is closed, with events.', set: { mode: 'dance', bad: 'closed' }, play: true },
      { t: 'The courier program is dead, with events. Who notices.', set: { mode: 'dance', bad: 'mute' }, play: true },
      { t: 'The same with a conductor.', set: { mode: 'cond', bad: 'mute' }, play: true }
    ],
    code: { python: `# events: three separate programs
@e1 on("order placed", take_money)
@e2 on("paid", cook)
@e3 on("cooked", deliver)
@e4 on("kitchen closed", return_money)

# conductor: one program
@c1 payment.take(order)
@c2 if kitchen.cook(order) == "closed":
@c4     payment.give_back(order)
@c3 else: courier.deliver(order, wait=30)` },
    frames(p) {
      const fr = [], d = p.mode === 'dance', st = { pay: '', kit: '', cou: '' }; let msgs = 0; const said = [];
      const push = (say, calc, line, o = {}) => fr.push({ st: { ...st }, msgs, said: said.slice(), say, calc, line, ...o });
      const ev = (a, t) => { said.push(t); msgs++; return { from: a, t }; };
      if (d) {
        push('The shop only says: order placed. It does not know who listens.', 'event: order placed', '', { hot: ev('shop', 'order placed') });
        st.pay = 'paid'; push('The payment team listens for this event. It takes the money and says: paid.', 'event: paid', 'e1', { hot: ev('pay', 'paid'), hear: 'pay' });
        if (p.bad === 'closed') { st.kit = 'closed'; push('The kitchen hears paid, but there is no gas. It says: kitchen closed.', 'event: kitchen closed', 'e2', { hot: ev('kit', 'kitchen closed'), hear: 'kit' }); st.pay = 'money returned'; push('The payment team must also listen for this event. It gives the money back.', 'event: money returned', 'e4', { hot: ev('pay', 'money returned'), hear: 'pay' }); }
        else {
          st.kit = 'cooked'; push('The kitchen listens for paid. It cooks and says: cooked.', 'event: cooked', 'e2', { hot: ev('kit', 'cooked'), hear: 'kit' });
          if (p.bad === 'mute') { st.cou = 'dead'; push('Cooked waits for the courier program, and that program is dead. The kitchen is content, it has done its part.', 'nobody answers', 'e3', { hear: 'cou' }); push('An hour later the food is cold. No team has an error in its records. The customer calls.', 'silence', '', { bad: true }); }
          else { st.cou = 'delivered'; push('The courier listens for cooked. It delivers and says: delivered.', 'event: delivered', 'e3', { hot: ev('cou', 'delivered'), hear: 'cou' }); }
        }
      } else {
        const call = (k, t, s, say, calc, line) => { msgs++; push(say[0], t, line, { call: k, ct: t }); msgs++; st[k] = s; push(say[1], calc, line, { call: k, ct: s, ans: true }); };
        push('The shop gives the order to the conductor. It writes down where the order stands.', 'state: new', '');
        call('pay', 'take money', 'paid', ['The conductor tells payment to take the money.', 'Payment answers: paid. The conductor writes it down.'], 'state: paid', 'c1');
        if (p.bad === 'closed') { call('kit', 'cook', 'closed', ['The conductor tells the kitchen to cook.', 'The kitchen answers: closed.'], 'state: closed', 'c2'); call('pay', 'give back', 'money returned', ['The conductor knows what to do now. It tells payment to give the money back.', 'Payment answers. The order is ended in good order.'], 'state: money returned', 'c4'); }
        else {
          call('kit', 'cook', 'cooked', ['The conductor tells the kitchen to cook.', 'The kitchen answers: cooked.'], 'state: cooked', 'c2');
          if (p.bad === 'mute') { msgs++; st.cou = 'dead'; push('The conductor tells the courier to deliver, and starts a clock.', 'deliver, wait 30 min', 'c3', { call: 'cou', ct: 'deliver' }); push('No answer after 30 minutes. The conductor knows that something is missing. It can try again, take another courier or call a person.', 'state: courier is silent', 'c3', { call: 'cou', ct: 'no answer', alarm: true }); }
          else call('cou', 'deliver', 'delivered', ['The conductor tells the courier to deliver.', 'The courier answers: delivered.'], 'state: delivered', 'c3');
        }
      }
      return SMZ.done(fr, p);
    },
    paint(z, f) {
      const d = f.p.mode === 'dance', w = 180, gap = (z.W - 28 - 3 * w) / 2, N = {}; const names = { pay: 'Payment', kit: 'Kitchen', cou: 'Courier' };
      const y = 200; Object.keys(names).forEach((k, i) => { const s = f.st[k]; N[k] = FDZ.node(z, 14 + i * (w + gap), y, w, 64, names[k], s || 'waits', { col: s === 'dead' ? 'red' : s === 'closed' ? 'orange' : s ? 'green' : undefined, on: f.hear === k || f.call === k, s: 13 }); });
      if (d) {
        const bus = FDZ.node(z, 14, 30, z.W - 28, 92, 'Events that were said, everybody may listen', '', { col: 'teal' });
        const cw = (z.W - 52) / 5; f.said.forEach((t, i) => SMZ.chip(z, 24 + i * cw, 66, cw - 6, 34, t, { col: 'teal', on: i === f.said.length - 1 && !!f.hot }));
        if (f.hear) { const n = N[f.hear]; FDZ.link(z, bus, n, '', { col: 'accent' }); }
      } else {
        const last = Object.values(f.st).filter(Boolean); const c = FDZ.node(z, 210, 30, 240, 84, 'Conductor', f.alarm ? 'knows: the courier is silent' : last.length ? 'has it all written down' : 'has a new order', { col: f.alarm ? 'orange' : 'accent', on: true, s: 13 });
        if (f.call) FDZ.link(z, f.ans ? N[f.call] : c, f.ans ? c : N[f.call], f.ct, { col: f.alarm ? 'red' : f.ans ? 'green' : 'accent' });
      }
      FDZ.meter(z, 14, 288, z.W - 28, 'messages', f.msgs, 8, { lw: 90, col: 'orange' });
      SMZ.label(z, f.bad ? 'No program knows that this order is stuck.' : d ? 'To learn where the order is, somebody must collect the events.' : 'To learn where the order is, ask the conductor.', 14, 332, { c: f.bad ? z.col.red : z.col.ink });
    }
  });
})();

/* =====================================================================================================
   5.3  Durable execution: a journal and a replay
   ===================================================================================================== */
(() => {
  const M = { none: 'nothing, start again', jour: 'a journal of results' }, W2 = { before: 'before the work', after: 'after the work, before the note' };
  CW.trace('sdmreplay', {
    title: 'A program that survives its own death',
    sub: 'The program has five lines. The worker dies once. The next one runs the same program from the first line and looks into the journal at every step.',
    ask: 'A program dies in line 3. How can another machine go on in line 3 with all the values of lines 1 and 2?',
    rule: 'RUN AGAIN FROM THE TOP, AND TAKE FINISHED RESULTS FROM THE JOURNAL',
    take: f => { const l = f[f.length - 1], more = l.calls.filter(c => c > 1).length; return l.p.mode === 'none' ? (more ? `Without a journal ${SMZ.s(more, 'step')} ran twice. The customer has two of them.` : 'Nothing ran twice this time.') : more ? 'Only the step in which the worker died was called twice. It carries the same key, so the other company books it once.' : 'No step was called twice. The second worker only read what was there and went on.'; },
    W: 660, H: 340,
    params: [
      { k: 'mode', label: 'What survives a crash', type: 'select', v: 'jour', opts: Object.entries(M) },
      { k: 'cr', label: 'The worker dies in step (0 = never)', min: 0, max: 5, v: 3 },
      { k: 'when', label: 'It dies', type: 'select', v: 'before', opts: Object.entries(W2) }
    ],
    tips: [
      { t: 'No journal. The new worker does everything again.', set: { mode: 'none', cr: 3, when: 'before' }, play: true },
      { t: 'With a journal. Lines 1 and 2 are read and not done.', set: { mode: 'jour', cr: 3, when: 'before' }, play: true },
      { t: 'The bad moment: the hotel has booked, and the note is not written yet.', set: { mode: 'jour', cr: 3, when: 'after' }, play: true }
    ],
    code: { python: `@pr def step(name, work):
@look     if name in journal:
@old         return journal[name]
@run     result = work(key=flow + name)
@note     journal[name] = result
@ret     return result` },
    frames(p) {
      const S = ['price', 'flight', 'hotel', 'car', 'mail'], n = S.length, j = Array(n).fill(false), calls = Array(n).fill(0), fr = []; let run = 1, dead = false;
      const push = (cur, say, calc, line, o = {}) => fr.push({ S, j: j.slice(), calls: calls.slice(), run, cur, say, calc, line, ...o });
      push(-1, 'Worker 1 starts the program for trip 7.', 'worker 1', '');
      for (let i = 0; i < n; i++) {
        if (p.mode === 'jour' && j[i]) { push(i, `Step ${i + 1}, ${S[i]}. The result is in the journal. The worker takes it and calls nobody.`, `${S[i]}: from the journal`, ['look', 'old'], { read: true }); continue; }
        const die = !dead && p.cr === i + 1;
        if (die && p.when === 'before') { dead = true; push(i, `Step ${i + 1}, ${S[i]}. The worker dies before it could call anybody.`, 'worker 1 is dead', 'run', { dead: true }); run = 2; push(-1, `Worker 2 takes over. It runs the same program from line 1${p.mode === 'none' ? ' and knows nothing' : ''}.`, 'worker 2', 'pr'); i = -1; continue; }
        calls[i]++;
        if (die) { dead = true; push(i, `Step ${i + 1}, ${S[i]}. The other company has done it, and the worker dies before writing it down.`, `${S[i]} done, not noted`, 'run', { dead: true }); run = 2; push(-1, `Worker 2 takes over. It runs the same program from line 1${p.mode === 'none' ? ' and knows nothing' : ''}.`, 'worker 2', 'pr'); i = -1; continue; }
        if (p.mode === 'jour') j[i] = true;
        push(i, `Step ${i + 1}, ${S[i]}. ${calls[i] > 1 ? 'It is called a second time' + (p.mode === 'jour' ? ', with the same key as before.' : '.') : 'It is done' + (p.mode === 'jour' ? ' and written into the journal.' : '.')}`, `${S[i]}: call ${calls[i]}`, p.mode === 'jour' ? ['run', 'note'] : 'run');
      }
      return SMZ.done(fr, p);
    },
    paint(z, f) {
      const rows = f.S.length, h = 44, y0 = 48; const cols = [14, 236, 446];
      SMZ.label(z, `The program, worker ${f.run}${f.dead ? ' is dead' : ''}`, cols[0], 32, { c: f.dead ? z.col.red : z.col.ink }); SMZ.label(z, f.p.mode === 'none' ? 'No journal' : 'Journal in the database', cols[1], 32); SMZ.label(z, 'Calls at the other company', cols[2], 32);
      f.S.forEach((s, i) => {
        const y = y0 + i * h, on = i === f.cur;
        SMZ.chip(z, cols[0], y, 200, 36, `${i + 1}  ${s}`, { col: on ? (f.dead ? 'red' : 'accent') : undefined, on });
        SMZ.chip(z, cols[1], y, 188, 36, f.p.mode === 'none' ? '' : f.j[i] ? `${s}: result` : '', { col: f.j[i] ? 'green' : undefined, on: on && f.read, dash: f.j[i] ? undefined : [3, 4] });
        SMZ.chip(z, cols[2], y, 200, 36, f.calls[i] ? `called ${f.calls[i] === 1 ? 'once' : 'twice'}` : 'not yet', { col: f.calls[i] > 1 ? (f.p.mode === 'none' ? 'red' : 'orange') : f.calls[i] ? 'green' : undefined, on: on && !f.read && f.calls[i] > 0, dim: !f.calls[i] });
      });
      const tw = f.calls.filter(c => c > 1).length;
      SMZ.label(z, tw ? (f.p.mode === 'none' ? `${SMZ.s(tw, 'step')} called twice, and no key to recognise it` : 'The second call has the same key, so there is still one booking') : 'Nothing was called twice so far', 14, 300, { c: tw && f.p.mode === 'none' ? z.col.red : z.col.ink });
    }
  });
})();

/* =====================================================================================================
   5.3  Event sourcing: the state is a sum over events
   ===================================================================================================== */
(() => {
  CW.trace('sdmevents', {
    title: 'An account that is a list',
    sub: 'Only the events are stored. The balance is worked out from them. Choose up to which event you want to look, and how often a snapshot was saved.',
    ask: 'The account shows 700 rupees. Why 700, and what did it show last Tuesday?',
    rule: 'STATE = ALL EVENTS, APPLIED ONE AFTER ANOTHER',
    take: f => { const l = f[f.length - 1]; return `${l.read === 0 ? 'The snapshot was enough' : `The balance ${l.sum} came from ${SMZ.s(l.read, 'event')}${l.base ? ' and one snapshot' : ''}`}. ${l.p.look < l.ev.length ? 'The later events were left out, so this is the balance of an earlier day.' : 'Nothing but the list was needed.'}`; },
    W: 660, H: 330,
    params: [
      { k: 'ev', label: 'Events, rupees in and out', type: 'text', v: '1000 500 -300 200 -700 50 -50' },
      { k: 'look', label: 'Look at the state after event', min: 1, max: 9, v: 9 },
      { k: 'snap', label: 'Snapshot every ... events (0 = never)', min: 0, max: 5, v: 0 }
    ],
    tips: [
      { t: 'All events, from the first one.', set: { ev: '1000 500 -300 200 -700 50 -50', look: 9, snap: 0 }, play: true },
      { t: 'The state after event 3. A table with one balance could not tell you.', set: { ev: '1000 500 -300 200 -700 50 -50', look: 3, snap: 0 }, play: true },
      { t: 'A snapshot after every 3 events. Only the last piece must be read.', set: { ev: '1000 500 -300 200 -700 50 -50', look: 9, snap: 3 }, play: true }
    ],
    code: { python: `@sn state, place = newest_snapshot(before=look)
for event in events[place:look]:
@ap     state = apply(state, event)
@ret return state` },
    frames(p) {
      const ev = SMZ.ints(p.ev, 'Events', -9999, 9999, 9), look = Math.min(p.look, ev.length), fr = [];
      const base = p.snap ? Math.floor(look / p.snap) * p.snap : 0; let sum = ev.slice(0, base).reduce((a, b) => a + b, 0), read = 0;
      const push = (cur, say, calc, line) => fr.push({ ev, look, base, sum, read, cur, say, calc, line });
      push(-1, base ? `The newest snapshot before this point is the one after event ${base}. It says ${sum}.` : 'There is no snapshot, so we begin with an empty account.', base ? `snapshot ${base}: ${sum}` : 'state: 0', 'sn');
      for (let i = base; i < look; i++) { const old = sum; sum += ev[i]; read++; push(i, `Event ${i + 1} says ${ev[i] >= 0 ? 'paid in' : 'paid out'} ${Math.abs(ev[i])}. The state becomes ${sum}.`, `${old} ${ev[i] >= 0 ? '+' : '−'} ${Math.abs(ev[i])} = ${sum}`, 'ap'); }
      push(-2, look < ev.length ? `We stop after event ${look}. The later events are still there, and we did not look at them.` : 'The list is at its end. This is the state of today.', `state after event ${look}: ${sum}`, 'ret');
      return SMZ.done(fr, p);
    },
    paint(z, f) {
      const n = Math.max(7, f.ev.length), w = z.W - 28; SMZ.label(z, 'The events of this account, never changed', 14, 24);
      const cw = SMZ.log(z, 14, 36, w, 48, f.ev.map((v, i) => ({ t: (v >= 0 ? '+' : '−') + Math.abs(v), col: i >= f.look ? undefined : v >= 0 ? 'green' : 'orange', on: i === f.cur, dim: i >= f.look || i < f.base })), { slots: n, offs: true, from: 1 });
      if (f.p.snap) for (let k = f.p.snap; k <= f.ev.length; k += f.p.snap) { const s = f.ev.slice(0, k).reduce((a, b) => a + b, 0); SMZ.chip(z, 14 + (k - 1) * cw, 110, cw - 4, 40, String(s), { col: 'purple', on: k === f.base }); }
      SMZ.label(z, f.p.snap ? 'Snapshots, they may be deleted at any time' : 'No snapshots', 14, 172, { c: z.col.ink2, b: false });
      FDZ.node(z, 14, 196, (w - 12) / 2, 84, 'State', `${f.sum} rupees`, { col: 'accent', on: true, s: 14 });
      FDZ.node(z, 14 + (w + 12) / 2, 196, (w - 12) / 2, 84, 'Looking at', f.look < f.ev.length ? `the moment after event ${f.look}` : 'today', { s: 14 });
      FDZ.meter(z, 14, 304, w, 'events read', f.read, n, { lw: 100, col: 'orange' });
    }
  });
})();

/* =====================================================================================================
   5.3  CQRS: one side writes, another is read, and a gap between them
   ===================================================================================================== */
(() => {
  const M = { any: 'just read', wait: 'wait for my own event' };
  CW.trace('sdmcqrs', {
    title: 'Two pictures of the same kitchen',
    sub: 'Each letter is an order for a dish. The write side stores it at once. The picture for reading follows later. You order the last one and look at the picture right after.',
    ask: 'You press Order and open the list of your orders. Your order is not there. Is it lost?',
    rule: 'WRITE IN ONE FORM, READ IN ANOTHER, AND KNOW THE GAP BETWEEN THEM',
    take: f => { const l = f[f.length - 1]; return l.p.mode === 'any' ? (l.miss ? 'Your order was safe the whole time, and the picture did not show it yet. To you it looked lost.' : 'The picture was quick enough this time. Do not build on it.') : `You carried the number of your own event and waited ${SMZ.s(l.waited, 'step')} until the picture had reached it.`; },
    W: 660, H: 340,
    params: [
      { k: 'ev', label: 'Orders, one letter for each dish', type: 'text', v: 'D I D V D I' },
      { k: 'lag', label: 'The picture is behind by ... events', min: 0, max: 4, v: 2 },
      { k: 'mode', label: 'Your reading', type: 'select', v: 'any', opts: Object.entries(M) }
    ],
    tips: [
      { t: 'The picture is two events behind. You look at once.', set: { ev: 'D I D V D I', lag: 2, mode: 'any' }, play: true },
      { t: 'The same delay, and you say which event you want to see.', set: { ev: 'D I D V D I', lag: 2, mode: 'wait' }, play: true },
      { t: 'No delay today. Nothing can go wrong, today.', set: { ev: 'D I D V D I', lag: 0, mode: 'any' }, play: true }
    ],
    code: { python: `@wr nr = events.append(order)          # the write side
@pr for event in events[place:]:      # the picture, later
@up     sold[event.dish] += 1
@pl     place = event.nr
@wa while mode == "wait" and place < nr:
@wb     wait_a_moment()
@rd return sold                       # the read side` },
    frames(p) {
      const ev = SMZ.words(p.ev.toUpperCase(), 'Orders', 9, 1), n = ev.length, fr = [], sold = {}; let place = 0, waited = 0;
      ev.forEach(e => { sold[e] = 0; });
      const push = (w, say, calc, line, o = {}) => fr.push({ ev, w, place, sold: { ...sold }, waited, say, calc, line, ...o });
      const step = () => { sold[ev[place]]++; place++; };
      for (let i = 1; i <= n; i++) { push(i, `${i === n ? 'You order' : 'Somebody orders'} ${ev[i - 1]}. It is event ${i} and safe.`, `event ${i} written`, 'wr', { cur: i - 1 }); if (i - p.lag > place) { step(); push(i, `The picture takes event ${place} and counts ${ev[place - 1]}.`, `picture at ${place}`, ['pr', 'up', 'pl']); } }
      if (p.mode === 'any') { const miss = place < n; push(n, miss ? `You look at the picture. It stands at event ${place}, and yours is ${n}. Your order is missing.` : 'You look at the picture, and your order is there.', `picture ${place}, mine ${n}`, 'rd', { look: true, miss }); }
      else {
        while (place < n) { waited++; push(n, `You ask for a picture that has seen event ${n}. It stands at ${place}, so you wait.`, `${place} < ${n}, wait`, ['wa', 'wb'], { look: true }); step(); push(n, `The picture takes event ${place}.`, `picture at ${place}`, ['pr', 'up', 'pl'], { look: true }); }
        push(n, 'The picture has seen your event. You get it, and your order is there.', `${place} = ${n}, read`, 'rd', { look: true, okk: true });
      }
      return SMZ.done(fr, p);
    },
    paint(z, f) {
      const n = Math.max(7, f.ev.length), w = z.W - 28; SMZ.label(z, 'Write side: the events in order', 14, 22);
      const cw = SMZ.log(z, 14, 32, w, 40, f.ev.slice(0, f.w).map((t, i) => ({ t, col: i < f.place ? 'green' : 'orange', on: i === f.cur })), { slots: n, offs: true, from: 1 });
      if (f.place) SMZ.mark(z, 14 + (f.place - 1) * cw + cw / 2 - 2, 90, 'the picture is here', 'green');
      SMZ.label(z, 'Read side: a table that answers one question, how many of each dish', 14, 146);
      const ks = Object.keys(f.sold), kw = Math.min(150, w / ks.length); ks.forEach((k, i) => FDZ.node(z, 14 + i * kw, 156, kw - 8, 62, k, `${f.sold[k]} sold`, { col: 'green' }));
      FDZ.node(z, 14, 236, w, 62, 'You', !f.look ? 'have not looked yet' : f.miss ? 'do not see your own order' : f.okk || f.p.mode === 'any' ? 'see your own order' : 'wait', { col: f.miss ? 'red' : f.look ? (f.okk || f.p.mode === 'any' ? 'green' : 'orange') : undefined, on: !!f.look, s: 13 });
      FDZ.meter(z, 14, 316, w, 'events the picture is behind', f.w - f.place, 6, { lw: 190, col: 'orange' });
    }
  });
})();

/* =====================================================================================================
   5.4  MapReduce: pieces, buckets and a worker that dies
   ===================================================================================================== */
(() => {
  CW.trace('sdmmr', {
    title: 'Counting words with many hands',
    sub: 'Each line of text is one map task. A word goes into the bucket of its reducer. Reducer = position of the first letter in the alphabet mod number of reducers, with A = 1.',
    ask: 'A text is too large for one machine. How can many machines count its words, so that the total of each word is right?',
    rule: 'MAP SPLITS THE WORK.  THE SHUFFLE BRINGS EQUAL KEYS TOGETHER.  REDUCE ADDS UP',
    take: f => { const l = f[f.length - 1]; return `${SMZ.s(l.total, 'word')} counted by ${l.p.r} reducers, and no word was counted in two places.${l.again ? ` The task of the dead worker was done again, and the result is the same, because a map task always gives the same answer.` : ''}`; },
    W: 660, H: 360,
    params: [
      { k: 'txt', label: 'Text, pieces divided by /', type: 'text', v: 'tea rice tea / milk tea / rice egg egg' },
      { k: 'r', label: 'Reducers', min: 1, max: 3, v: 2 },
      { k: 'cr', label: 'Worker dies in map task (0 = none)', min: 0, max: 4, v: 0 }
    ],
    tips: [
      { t: 'Three pieces, two reducers.', set: { txt: 'tea rice tea / milk tea / rice egg egg', r: 2, cr: 0 }, play: true },
      { t: 'The second worker dies. Its result lay on its own disk and is gone.', set: { txt: 'tea rice tea / milk tea / rice egg egg', r: 2, cr: 2 }, play: true },
      { t: 'One word only. A second reducer has nothing to do.', set: { txt: 'tea tea tea / tea tea / tea tea tea', r: 2, cr: 0 }, play: true }
    ],
    code: { python: `@mp for word in piece:                    # map task
@bu     bucket[hash(word) % R].add(word)
@de # no sign of life: give the task to another worker

@sh for each map result:                  # reducer r
@fe     fetch bucket r
@rd total[word] += count                  # reduce` },
    frames(p) {
      const pieces = String(p.txt).toLowerCase().split('/').map(s => SMZ.words(s, 'A piece', 4, 6)); if (pieces.length > 4) throw new Error('Text: at most 4 pieces, so that the picture stays readable.');
      const R = p.r, red = w => (((w.charCodeAt(0) - 96) % R) + R) % R, st = pieces.map(() => 'open'), out = pieces.map(() => null), res = Array.from({ length: R }, () => ({})), fr = []; let again = false, total = 0;
      const push = (say, calc, line, o = {}) => fr.push({ pieces, st: st.slice(), out: out.map(x => x && x.map(y => y.slice())), res: res.map(x => ({ ...x })), again, total, say, calc, line, ...o });
      push(`The text lies in ${SMZ.s(pieces.length, 'piece')}. Each piece is one task, and any worker can take any task.`, `${pieces.length} map tasks`, '');
      const map = i => { out[i] = Array.from({ length: R }, () => []); pieces[i].forEach(w => out[i][red(w)].push(w)); st[i] = 'done'; };
      pieces.forEach((pc, i) => {
        map(i); push(`Map task ${i + 1} reads ${pc.join(', ')} and puts each word into the bucket of its reducer.`, `task ${i + 1}: ${out[i].map((b, r) => `R${r}: ${b.length}`).join(', ')}`, ['mp', 'bu'], { cur: i });
        if (p.cr === i + 1) { st[i] = 'dead'; out[i] = null; again = true; push(`The worker of task ${i + 1} dies. Its buckets lay on its own disk, so they are gone, too.`, `task ${i + 1} lost`, 'de', { cur: i }); }
      });
      if (again) { const i = p.cr - 1; map(i); push(`The coordinator hears nothing and gives task ${i + 1} to another worker. The input is still there, so the result is the same as before.`, `task ${i + 1} again`, ['mp', 'bu'], { cur: i }); }
      for (let r = 0; r < R; r++) {
        push(`All maps are done. Reducer ${r} fetches bucket ${r} from every map task. This is the shuffle.`, `R${r} fetches ${out.reduce((a, o) => a + o[r].length, 0)} words`, ['sh', 'fe'], { red: r });
        out.forEach(o => o[r].forEach(w => { res[r][w] = (res[r][w] || 0) + 1; total++; }));
        push(`Reducer ${r} has every copy of its words, so it can add them up alone.`, Object.entries(res[r]).map(([w, n]) => `${w} ${n}`).join(', ') || 'nothing', 'rd', { red: r });
      }
      return SMZ.done(fr, p);
    },
    paint(z, f) {
      const n = f.pieces.length, w = (z.W - 28) / n, R = f.p.r;
      SMZ.label(z, 'Pieces of the text', 14, 22); f.pieces.forEach((pc, i) => FDZ.node(z, 14 + i * w, 30, w - 8, 54, f.st[i] === 'dead' ? 'worker dead' : `map task ${i + 1}`, pc.join(' '), { col: f.st[i] === 'dead' ? 'red' : f.st[i] === 'done' ? 'teal' : undefined, on: i === f.cur, s: 12 }));
      SMZ.label(z, 'Buckets on the disks of the map workers', 14, 110); const C = ['accent', 'orange', 'purple'], h = 76 / R;
      f.pieces.forEach((_, i) => { for (let r = 0; r < R; r++) { const b = f.out[i] && f.out[i][r]; SMZ.chip(z, 14 + i * w, 118 + r * h, w - 8, h - 4, b ? `R${r}: ${b.join(' ') || 'empty'}` : '', { col: b && b.length ? C[r] : undefined, dash: b ? undefined : [3, 4], on: f.red === r && !!b, dim: b && !b.length }); } });
      SMZ.label(z, 'Reducers', 14, 222); const rw = (z.W - 28) / R;
      for (let r = 0; r < R; r++) { FDZ.node(z, 14 + r * rw, 232, rw - 8, 112, `Reducer ${r}`, '', { col: C[r], on: f.red === r }); const e = Object.entries(f.res[r]); if (!e.length) SMZ.label(z, f.red === r ? 'fetches' : 'waits', 26 + r * rw, 276, { b: false, c: z.col.ink2 }); e.slice(0, 8).forEach(([k, v], j) => SMZ.label(z, `${k} ${v}`, 26 + r * rw + Math.floor(j / 4) * 84, 272 + (j % 4) * 19, { s: 13 })); }
    }
  });
})();

/* =====================================================================================================
   5.4  Joins over a network: shuffle or broadcast, and one key that is too heavy
   ===================================================================================================== */
(() => {
  const M = { shuf: 'shuffle both tables', broad: 'copy the small table everywhere', salt: 'shuffle, heavy key cut into pieces' };
  CW.trace('sdmjoin', {
    title: 'Sales and shops on three machines',
    sub: 'Each letter is a sale in that shop. The sales lie spread over three machines. The table of shops is small. A sale can be joined only where its shop is.',
    ask: 'Two tables lie on three machines. Rows that belong together must meet. What should travel?',
    rule: 'EQUAL KEYS MUST MEET.  THE SLOWEST MACHINE DECIDES THE TIME',
    take: f => { const l = f[f.length - 1], mx = Math.max(...l.load), n = l.keys.length; return `${SMZ.s(l.moved, 'row')} travelled, and the fullest machine had ${mx} of ${n} sales.${l.p.mode === 'shuf' && mx > n / 2 ? ' Two machines wait for one. More machines would not help, since one key cannot be divided.' : ''}`; },
    W: 660, H: 350,
    params: [
      { k: 'keys', label: 'Sales, one letter for each shop', type: 'text', v: 'B C A C A B B A C B C A' },
      { k: 'mode', label: 'Method', type: 'select', v: 'shuf', opts: Object.entries(M) }
    ],
    tips: [
      { t: 'Even sales, shuffled by shop.', set: { keys: 'B C A C A B B A C B C A', mode: 'shuf' }, play: true },
      { t: 'The same sales. This time the small table travels.', set: { keys: 'B C A C A B B A C B C A', mode: 'broad' }, play: true },
      { t: 'Shop A sells far more than all others.', set: { keys: 'A A B A A C A A A', mode: 'shuf' }, play: true },
      { t: 'The same sales, and the heavy key is cut into pieces.', set: { keys: 'A A B A A C A A A', mode: 'salt' }, play: true }
    ],
    code: { python: `@sh for sale in sales:                      # shuffle
@to     send(sale, to=hash(sale.shop) % 3)

@br for machine in machines:                # broadcast
@cp     send(all_shops, to=machine)

@sa key = shop + random_piece if shop == HOT else shop
@jo joined = sale + shops[sale.shop]` },
    frames(p) {
      const keys = SMZ.words(p.keys.toUpperCase(), 'Sales', 12, 1), M3 = 3, home = k => (k.charCodeAt(0) - 65) % M3, shops = [...new Set(keys)].sort(), src = keys.map((_, i) => i % M3), at = src.slice(), fr = []; let moved = 0, shopsAt = [[], [], []];
      const cnt = {}; keys.forEach(k => { cnt[k] = (cnt[k] || 0) + 1; }); const hot = Object.entries(cnt).sort((a, b) => b[1] - a[1])[0][0]; let h = 0;
      const load = () => [0, 1, 2].map(m => at.filter(x => x === m).length);
      const push = (say, calc, line, o = {}) => fr.push({ keys, at: at.slice(), shops, shopsAt: shopsAt.map(x => x.slice()), moved, load: load(), hot, say, calc, line, ...o });
      push(`${keys.length} sales lie on three machines, in the order in which they came. The ${shops.length} shops are in a small table.`, `${keys.length} sales`, '');
      if (p.mode === 'broad') { for (let m = 0; m < 3; m++) { shopsAt[m] = shops.slice(); moved += shops.length; push(`Machine ${m} gets a copy of the whole table of shops. The sales stay where they are.`, `moved: ${moved}`, ['br', 'cp'], { m }); } }
      else {
        for (let i = 0; i < keys.length; i++) {
          const salt = p.mode === 'salt' && keys[i] === hot, t = salt ? h++ % M3 : home(keys[i]); const go = t !== at[i]; at[i] = t; if (go) moved++;
          push(`Sale ${keys[i]} belongs to machine ${t}${salt ? ', because its shop was cut into three pieces that take turns' : ''}. ${go ? 'It travels.' : 'It is there already.'}`, `${keys[i]} to machine ${t}`, salt ? ['sa', 'to'] : ['sh', 'to'], { cur: i, go });
        }
        shops.forEach(s => { if (p.mode === 'salt' && s === hot) { [0, 1, 2].forEach(m => shopsAt[m].push(s)); moved += 3; } else { shopsAt[home(s)].push(s); moved++; } });
        push(`The shops travel in the same way.${p.mode === 'salt' ? ` Shop ${hot} must go to all three machines, since its sales are everywhere.` : ' Each shop goes to one machine.'}`, `moved: ${moved}`, 'to');
      }
      const l = load(), mx = Math.max(...l); push(`Now every sale lies beside its shop, and each machine joins alone. The fullest has ${mx}, so the work takes ${mx} units of time.`, `load ${l.join(', ')}`, 'jo', { fin: true });
      return SMZ.done(fr, p);
    },
    paint(z, f) {
      const w = (z.W - 28) / 3, mx = Math.max(...f.load);
      [0, 1, 2].forEach(m => {
        const x = 14 + m * w; FDZ.node(z, x, 14, w - 10, 246, `Machine ${m}`, '', { col: f.fin ? (f.load[m] === mx && mx > f.keys.length / 2 ? 'red' : 'green') : 'cv', on: f.m === m });
        SMZ.label(z, 'sales', x + 12, 54, { b: false, c: z.col.ink2, s: 11.5 }); let j = 0;
        f.keys.forEach((k, i) => { if (f.at[i] !== m) return; SMZ.chip(z, x + 12 + (j % 5) * 36, 62 + Math.floor(j / 5) * 34, 32, 30, k, { col: k === f.hot && f.keys.filter(q => q === k).length > f.keys.length / 2 ? 'orange' : 'teal', on: i === f.cur }); j++; });
        SMZ.label(z, 'shops', x + 12, 184, { b: false, c: z.col.ink2, s: 11.5 }); f.shopsAt[m].forEach((s, i) => SMZ.chip(z, x + 12 + (i % 6) * 31, 192 + Math.floor(i / 6) * 28, 28, 25, s, { col: 'purple' }));
      });
      FDZ.meter(z, 14, 284, z.W - 28, 'rows that travelled', f.moved, 24, { lw: 150, col: 'orange' });
      FDZ.meter(z, 14, 312, z.W - 28, 'sales on the fullest machine', mx, f.keys.length, { lw: 190, col: mx > f.keys.length / 2 ? 'red' : 'green' });
    }
  });
})();

/* =====================================================================================================
   5.4  Windows: when it happened and when it arrived
   ===================================================================================================== */
(() => {
  const M = { event: 'the minute in which it happened', arrive: 'the minute in which it arrived' };
  CW.trace('sdmwindow', {
    title: 'Into which box does it go',
    sub: 'Write each event as happened/arrived. 3/9 happened in minute 3 and arrived in minute 9. Each event counts one. A window is a box of a few minutes.',
    ask: 'A phone was in a tunnel. It sends at 12:09 what happened at 12:03. Does it belong to the first five minutes or to the second?',
    rule: 'EVENT TIME BELONGS TO THE WORLD.  ARRIVAL TIME BELONGS TO THE NETWORK',
    take: f => { const l = f[f.length - 1]; return l.p.by === 'event' ? 'Each event is in the box of the time at which it happened. Run it again tomorrow and you get the same boxes.' : l.wrong ? `${SMZ.s(l.wrong, 'event')} went into a box in which ${l.wrong === 1 ? 'it' : 'they'} did not happen. A slow network has changed your statistics.` : 'Nothing was late, so both ways agree. Do not trust this day.'; },
    W: 660, H: 330,
    params: [
      { k: 'ev', label: 'Events, happened/arrived', type: 'text', v: '1/1 3/4 4/9 6/7 8/8 11/12 12/12' },
      { k: 'by', label: 'Sort by', type: 'select', v: 'arrive', opts: Object.entries(M) },
      { k: 'size', label: 'Minutes in a window', min: 3, max: 8, v: 5 }
    ],
    tips: [
      { t: 'By arrival. One event is late.', set: { ev: '1/1 3/4 4/9 6/7 8/8 11/12 12/12', by: 'arrive', size: 5 }, play: true },
      { t: 'The same events, by the time at which they happened.', set: { ev: '1/1 3/4 4/9 6/7 8/8 11/12 12/12', by: 'event', size: 5 }, play: true },
      { t: 'A train in a tunnel. Four events arrive together.', set: { ev: '1/1 2/10 3/10 4/10 6/10 11/11', by: 'arrive', size: 5 }, play: true }
    ],
    code: { python: `for event in stream:
@ti     t = event.happened      # or: the clock on the wall
@st     start = t - t % SIZE
@ad     count[start] += 1` },
    frames(p) {
      const ev = SMZ.words(p.ev, 'Events', 9, 7).map(t => { const m = /^(\d{1,2})\/(\d{1,2})$/.exec(t); if (!m || +m[2] < +m[1] || +m[2] > 23) throw new Error('Events: write happened/arrived, like 3/9. The arrival cannot be earlier, and 23 is the last minute.'); return { h: +m[1], a: +m[2] }; }).sort((x, y) => x.a - y.a);
      const cnt = {}, fr = []; let wrong = 0; const end = Math.max(...ev.map(e => e.a)) + 1;
      const push = (say, calc, line, o = {}) => fr.push({ ev, cnt: JSON.parse(JSON.stringify(cnt)), wrong, end, say, calc, line, ...o });
      push('The events are drawn twice, above where they happened and below where they arrived.', `${ev.length} events`, '', { i: -1 });
      ev.forEach((e, i) => {
        const t = p.by === 'event' ? e.h : e.a, s = t - t % p.size, right = e.h - e.h % p.size; (cnt[s] = cnt[s] || []).push(s !== right ? 1 : 0); if (s !== right) wrong++;
        push(`Minute ${e.a}. An event arrives that happened in minute ${e.h}${e.a - e.h > 2 ? ', so it is late' : ''}. It goes into the window from ${s} to ${s + p.size - 1}.${s !== right ? ` It really belongs to the one from ${right}.` : ''}`, `${t} − ${t % p.size} = ${s}`, ['ti', 'st', 'ad'], { i });
      });
      return SMZ.done(fr, p);
    },
    paint(z, f) {
      const N = Math.ceil(f.end / f.p.size), T = N * f.p.size, x0 = 96, w = z.W - x0 - 16, X = t => x0 + (t + 0.5) * w / T;
      for (let k = 0; k < N; k++) MLZ.rr(z.g, x0 + k * w / N + 2, 18, w / N - 4, 138, 6, { fill: FDZ.tint(z, k % 2 ? 'teal' : 'accent', 0.1), stroke: z.col.line, w: 1 });
      SMZ.label(z, 'happened', 14, 56); SMZ.label(z, 'arrived', 14, 126); for (let t = 0; t < T; t++) if (T <= 16 || t % 2 === 0) SMZ.label(z, String(t), X(t), 94, { a: 'center', s: 10.5, b: false, c: z.col.ink2 });
      const used = {}, usedA = {};
      f.ev.forEach((e, i) => { const uh = used[e.h] = (used[e.h] || 0) + 1, ua = usedA[e.a] = (usedA[e.a] || 0) + 1, on = i === f.i, seen = i <= f.i, late = e.a - e.h > 2, c = FDZ.col(z, late ? 'orange' : 'green'); const yh = 52 - (uh - 1) * 15, ya = 118 + (ua - 1) * 11;
        if (seen) MLZ.D.line(z.g, X(e.h), yh + 6, X(e.a), ya - 5, on ? c : z.col.line, on ? 2.4 : 1.2);
        [[X(e.h), yh], [X(e.a), ya]].forEach(([x, y]) => { z.g.beginPath(); z.g.arc(x, y, on ? 7 : 5, 0, 7); z.g.fillStyle = seen ? c : z.col.surf; z.g.fill(); z.g.strokeStyle = c; z.g.lineWidth = 1.5; z.g.stroke(); }); });
      SMZ.label(z, `Windows, filled by ${f.p.by === 'event' ? 'event time' : 'arrival'}`, 14, 186);
      const bw = (z.W - 28) / N; for (let k = 0; k < N; k++) { const s = k * f.p.size, c = f.cnt[s] || []; FDZ.node(z, 14 + k * bw, 198, bw - 8, 112, `${s} to ${s + f.p.size - 1}`, `${SMZ.s(c.length, 'event')}`, { col: c.some(Boolean) ? 'orange' : c.length ? 'green' : undefined, s: 13 }); c.forEach((bad, j) => SMZ.chip(z, 24 + k * bw + (j % 6) * 22, 254 + Math.floor(j / 6) * 24, 19, 20, '', { col: bad ? 'red' : 'green' })); }
    }
  });
})();

/* =====================================================================================================
   5.4  The watermark: when may a window be closed
   ===================================================================================================== */
(() => {
  CW.trace('sdmwater', {
    title: 'When is a window complete',
    sub: 'Two sources, A and B, send events with the minute in which they happened. The watermark says: I do not expect anything older than this. A window closes when the watermark passes its end.',
    ask: 'The box for minutes 0 to 4 has three events. Is that all, or is one still on its way? When may you publish the number?',
    rule: 'WATERMARK = SLOWEST SOURCE − SLACK.  A WINDOW CLOSES WHEN IT IS PASSED',
    take: f => { const l = f[f.length - 1]; return `${SMZ.s(l.lost, 'event')} came after ${l.lost === 1 ? 'its' : 'their'} window was closed. ${l.lost ? 'More slack would have caught it, and every result would come later.' : l.open ? `The price of being right: ${SMZ.s(l.open, 'window')} still open at the end, waiting.` : 'All windows are closed and complete.'}`; },
    W: 660, H: 340,
    params: [
      { k: 'ev', label: 'Events in order of arrival', type: 'text', v: 'A1 B2 A4 A7 B6 B3 A12 B11 A9 B16 A17' },
      { k: 'slack', label: 'Slack in minutes', min: 0, max: 8, v: 0 },
      { k: 'size', label: 'Minutes in a window', min: 3, max: 8, v: 5 }
    ],
    tips: [
      { t: 'No slack. Results come early, and some events come too late.', set: { ev: 'A1 B2 A4 A7 B6 B3 A12 B11 A9 B16 A17', slack: 0, size: 5 }, play: true },
      { t: 'Four minutes of slack. Nothing is lost, and the results wait.', set: { ev: 'A1 B2 A4 A7 B6 B3 A12 B11 A9 B16 A17', slack: 4, size: 5 }, play: true },
      { t: 'Source B falls silent after minute 2. Watch the watermark.', set: { ev: 'A1 B2 A4 A7 A9 A12 A16 A21', slack: 0, size: 5 }, play: true }
    ],
    code: { python: `for event in stream:
@la     if window_of(event) in closed: too_late(event)
@ad     else: count[window_of(event)] += 1
@se     newest[event.source] = max(newest, event.minute)
@wm     watermark = min(newest.values()) - SLACK
@cl     close every window whose end <= watermark` },
    frames(p) {
      const ev = SMZ.words(p.ev.toUpperCase(), 'Events', 12, 3).map(t => { const m = /^([AB])(\d{1,2})$/.exec(t); if (!m || +m[2] > 24) throw new Error('Events: write A or B and a minute up to 24, like A7.'); return { t, s: m[1], m: +m[2] }; });
      const nw = { A: null, B: null }, cnt = {}, closed = new Set(), fr = []; let mark = null, lost = 0; const T = Math.max(...ev.map(e => e.m)) + 1;
      const neg = t => t.replace(/-(?=\d)/g, '−'), push = (i, say, calc, line, o = {}) => fr.push({ ev, i, nw: { ...nw }, cnt: { ...cnt }, closed: [...closed], mark, lost, T, open: Object.keys(cnt).filter(k => !closed.has(+k)).length, say: neg(say), calc: neg(calc), line, ...o });
      push(-1, 'Nothing has arrived, so there is no watermark yet.', 'watermark: none', '');
      ev.forEach((e, i) => {
        const s = e.m - e.m % p.size; let say, line = ['ad'];
        if (closed.has(s)) { lost++; say = `${e.t} belongs to the window from ${s}, and that one is closed. The event is too late.`; line = ['la']; } else { cnt[s] = (cnt[s] || 0) + 1; say = `${e.t} goes into the window from ${s}.`; }
        nw[e.s] = Math.max(nw[e.s] === null ? -1 : nw[e.s], e.m); const old = mark;
        if (nw.A !== null && nw.B !== null) mark = Math.max(mark === null ? -99 : mark, Math.min(nw.A, nw.B) - p.slack);
        push(i, say + (mark === null ? ' The other source has said nothing, so there is no watermark.' : mark !== old ? ` The watermark moves to ${mark}.` : ` The watermark stays at ${mark}.`), mark === null ? 'no watermark' : `min(${nw.A}, ${nw.B}) − ${p.slack} = ${Math.min(nw.A, nw.B) - p.slack}`, [...line, 'se', 'wm'], { late: closed.has(s) });
        if (mark !== null) Object.keys(cnt).map(Number).sort((a, b) => a - b).filter(k => !closed.has(k) && k + p.size <= mark).forEach(k => { closed.add(k); push(i, `The watermark ${mark} has passed ${k + p.size}, the end of the window from ${k}. It is closed with ${SMZ.s(cnt[k], 'event')}.`, `window ${k}: ${cnt[k]}`, 'cl', { shut: k }); });
      });
      return SMZ.done(fr, p);
    },
    paint(z, f) {
      const S = f.p.size, N = Math.ceil(f.T / S), T = N * S, w = z.W - 28, X = t => 14 + t * w / T;
      SMZ.label(z, 'Arrival', 14, 20); SMZ.log(z, 14, 28, w, 32, f.ev.map((e, i) => ({ t: e.t, col: i > f.i ? undefined : e.s === 'A' ? 'accent' : 'purple', on: i === f.i, dim: i > f.i })), { slots: Math.max(11, f.ev.length) });
      const y = 122; MLZ.D.line(z.g, 14, y, 14 + w, y, z.col.ink2, 1.5); for (let t = 0; t <= T; t++) { MLZ.D.line(z.g, X(t), y - (t % S ? 3 : 7), X(t), y + (t % S ? 3 : 7), z.col.ink2, 1); if (t % S === 0) SMZ.label(z, String(t), X(t), y + 20, { a: t === 0 ? 'left' : t === T ? 'right' : 'center', s: 11, b: false, c: z.col.ink2 }); }
      [['A', 'accent', 92], ['B', 'purple', 106]].forEach(([s, c, yy]) => { if (f.nw[s] !== null) { MLZ.D.line(z.g, 14, yy, X(f.nw[s]), yy, FDZ.col(z, c), 4); SMZ.label(z, `${s} ${f.nw[s]}`, Math.min(X(f.nw[s]) + 6, z.W - 40), yy + 4, { s: 11 }); } });
      const wm = f.mark === null ? null : Math.max(0, f.mark); if (wm !== null) { MLZ.D.line(z.g, X(wm), 84, X(wm), 150, FDZ.col(z, 'red'), 3); SMZ.label(z, `watermark ${String(f.mark).replace('-', '−')}`, Math.min(Math.max(X(wm), 56), z.W - 56), 166, { a: 'center', c: z.col.red }); } else SMZ.label(z, 'no watermark yet', 14, 166, { c: z.col.ink2 });
      const bw = w / N; for (let k = 0; k < N; k++) { const s = k * S, c = f.closed.includes(s), n = f.cnt[s] || 0; FDZ.node(z, 14 + k * bw, 184, bw - 8, 92, `${s} to ${s + S - 1}`, c ? `${n}, published` : n ? `${n}, open` : 'empty', { col: c ? 'green' : n ? 'orange' : undefined, on: f.shut === s, s: 13 }); }
      FDZ.meter(z, 14, 304, w, 'events that came too late', f.lost, 6, { lw: 180, col: 'red' });
    }
  });
})();

/* =====================================================================================================
   5.4  Checkpoints with barriers
   ===================================================================================================== */
(() => {
  const M = { none: 'nothing', state: 'state and places, sink writes at once', both: 'state and places, sink waits for the checkpoint' };
  CW.trace('sdmcheck', {
    title: 'A sum that survives a crash',
    sub: 'A job reads numbers and writes the new sum after each. After every few numbers a barrier passes through and everything it meets saves its state. Then the job crashes once.',
    ask: 'A job has been adding numbers for three weeks. The machine dies. Must it begin three weeks ago?',
    rule: 'GO BACK TOGETHER: STATE AND PLACE OF THE SAME MOMENT',
    take: f => { const l = f[f.length - 1], ok = l.sum === l.right, dup = l.out.length - new Set(l.out.map(o => o.i)).size; return !ok ? `The sum is ${l.sum} and should be ${l.right}. The place was remembered and the state was not.` : dup ? `The sum is right, and readers saw ${SMZ.s(dup, 'result')} twice. The state went back, the outside world did not.` : 'The sum is right, and every result came out once.'; },
    W: 660, H: 340,
    params: [
      { k: 'xs', label: 'Numbers', type: 'text', v: '4 1 3 2 5 1 2 3' },
      { k: 'ev', label: 'Checkpoint every ... numbers', min: 2, max: 5, v: 3 },
      { k: 'cr', label: 'Crash after number (0 = never)', min: 0, max: 8, v: 5 },
      { k: 'mode', label: 'What is saved', type: 'select', v: 'state', opts: Object.entries(M) }
    ],
    tips: [
      { t: 'Nothing is saved but the place in the log. The sum is lost.', set: { xs: '4 1 3 2 5 1 2 3', ev: 3, cr: 5, mode: 'none' }, play: true },
      { t: 'State and place are saved together. The sum is right, two results come twice.', set: { xs: '4 1 3 2 5 1 2 3', ev: 3, cr: 5, mode: 'state' }, play: true },
      { t: 'The results also wait for the checkpoint.', set: { xs: '4 1 3 2 5 1 2 3', ev: 3, cr: 5, mode: 'both' }, play: true }
    ],
    code: { python: `for item in stream:
@br     if item is BARRIER:
@sv         save(state, place)
@co         sink.commit_everything_before()
@pa         pass_on(BARRIER)
@ad     else: state += item
@ou         sink.write(state)
@re # after a crash: load(state, place), read on` },
    frames(p) {
      const xs = SMZ.ints(p.xs, 'Numbers', 0, 99, 10), right = xs.reduce((a, b) => a + b, 0), fr = [], out = []; let sum = 0, i = 0, cp = { sum: 0, place: 0 }, dead = false, last = 0;
      const push = (say, calc, line, o = {}) => fr.push({ xs, right, sum, place: i, cp: { ...cp }, out: out.map(x => ({ ...x })), say, calc, line, ...o });
      push('The job starts with the sum 0.', 'sum 0', '');
      while (i < xs.length) {
        const old = sum; sum += xs[i]; i++; out.push({ i, v: sum, s: p.mode === 'both' ? 'wait' : 'ok' }); last = i;
        push(`Number ${i} is ${xs[i - 1]}. The sum becomes ${sum}, and it goes to the sink${p.mode === 'both' ? ', where it waits' : ''}.`, `${old} + ${xs[i - 1]} = ${sum}`, ['ad', 'ou'], { cur: i - 1 });
        if (i === p.cr && !dead) {
          dead = true; push('The machine dies. What was in memory is gone.', 'crash', '', { dead: true, cur: i - 1 });
          if (p.mode === 'none') { sum = 0; push(`A new machine continues at place ${i}, but nobody knows the sum. It starts with 0.`, `place ${i}, sum 0`, 're'); }
          else { sum = cp.sum; i = cp.place; if (p.mode === 'both') for (let k = out.length - 1; k >= 0; k--) if (out[k].s === 'wait') out.splice(k, 1); push(`A new machine loads the checkpoint: the sum ${sum} and the place ${i}. It reads on from there${p.mode === 'both' ? ', and the waiting results are thrown away' : ''}.`, `place ${i}, sum ${sum}`, 're'); }
          continue;
        }
        if (i % p.ev === 0 && p.mode !== 'none') { cp = { sum, place: i }; if (p.mode === 'both') out.forEach(o => { o.s = 'ok'; }); push(`A barrier comes through behind number ${i}. The sum ${sum} and the place ${i} are saved together.${p.mode === 'both' ? ' Now the waiting results become visible.' : ''}`, `checkpoint: ${sum} at ${i}`, p.mode === 'both' ? ['br', 'sv', 'co', 'pa'] : ['br', 'sv', 'pa'], { bar: true }); }
      }
      if (p.mode === 'both' && out.some(o => o.s === 'wait')) { cp = { sum, place: i }; out.forEach(o => { o.s = 'ok'; }); push('The input ends. A last checkpoint makes the rest visible.', `checkpoint: ${sum} at ${i}`, ['sv', 'co'], { bar: true }); }
      return SMZ.done(fr, p);
    },
    paint(z, f) {
      const w = z.W - 28, n = Math.max(8, f.xs.length); SMZ.label(z, 'Input log', 14, 20);
      const cw = SMZ.log(z, 14, 28, w, 38, f.xs.map((v, i) => ({ t: v, col: i < f.place ? 'green' : 'teal', on: i === f.cur })), { slots: n, offs: true, from: 1 });
      if (f.p.mode !== 'none') for (let k = f.p.ev; k <= f.xs.length; k += f.p.ev) MLZ.D.line(z.g, 14 + k * cw - 2, 22, 14 + k * cw - 2, 72, FDZ.col(z, 'purple'), k === f.cp.place ? 4 : 2);
      const h = (w - 24) / 2; FDZ.node(z, 14, 104, h, 74, f.dead ? 'Job, dead' : 'Job, in memory', `sum ${f.sum}, place ${f.place}`, { col: f.dead ? 'red' : 'accent', on: f.cur !== undefined, s: 13 });
      FDZ.node(z, 38 + h, 104, h, 74, 'Checkpoint, on a safe disk', f.p.mode === 'none' ? 'none' : `sum ${f.cp.sum}, place ${f.cp.place}`, { col: f.p.mode === 'none' ? undefined : 'purple', on: !!f.bar, s: 13 });
      SMZ.label(z, 'What came out of the sink', 14, 208); const m = Math.max(10, f.out.length), ow = w / m, seen = {};
      f.out.forEach((o, i) => { const d = seen[o.i]; seen[o.i] = 1; SMZ.chip(z, 14 + i * ow, 218, ow - 4, 36, o.v, { col: o.s === 'wait' ? 'orange' : d ? 'red' : 'green', dash: o.s === 'wait' ? [4, 3] : undefined, on: i === f.out.length - 1 && f.cur !== undefined }); SMZ.label(z, 'nr ' + o.i, 14 + i * ow + (ow - 4) / 2, 270, { a: 'center', s: 10.5, b: false, c: z.col.ink2 }); });
      SMZ.label(z, f.p.mode === 'both' ? 'Dashed results are written and not yet visible' : 'Red results are repetitions', 14, 300, { c: z.col.ink2, b: false });
      SMZ.label(z, `Right sum of all numbers: ${f.right}`, 14, 322);
    }
  });
})();
