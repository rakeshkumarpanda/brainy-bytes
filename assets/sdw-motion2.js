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
