/* ===== System Design, section 4 Distributed systems theory: animations of chapters 4.1 (partial failure), 4.2 (time,
   order and ids) and 4.3 (consistency). Chapters 4.4 and 4.5 are in assets/sdw-dist2.js, which uses SDD too.
   Helpers: assets/sdwidgets.js (SDZ), assets/fdwidgets.js (FDZ) and SDD below, the space and time diagram of this
   section: one row for each machine, time runs to the right, messages are slanted arrows.

     const S = SDD.story();                       collects frames
     S.add({ say, calc, line, ...anything, ev, msg, span })
                                                  one frame. ev, msg and span (one item or a list) are drawn from now on,
                                                  and lit in the frame that added them
       ev    { r, t, s, up, col }                 a dot on row r at time t with the label s below, or above with up
       msg   { a, ta, b, tb, s, col, lost, dash, at } an arrow from row a to row b. lost stops half way with a cross
                                                  at moves the label along the arrow (0 to 1, 0.5 when not given)
       span  { r, a, b, s, col, dash, at }        a bar on row r from time a to time b, at moves its label (0 to 1)
     return S.fr;
     SDD.paint(z, f, k, { rows, T, y0, gap, x0, ticks, unit })     draws frame f, number k. rows is a list of names, T the
                                                  length of the time axis, ticks the times that get a number
     SDD.X(o, t)                                  the x of a time, for extra drawing
     SDD.ints(s, lo, hi, name, max)               the whole numbers in a text field, or an error in plain words
     SDD.box(z, x, y, w, h, title, lines, o)      a small box with a title and lines of text. o.col, o.on ===== */
const SDD = (() => {
  const { D } = MLZ;
  const arr = v => v === undefined ? [] : Array.isArray(v) ? v : [v];
  function story() {
    const fr = [], all = { ev: [], msg: [], span: [] };
    const add = o => {
      const k = fr.length;
      ['ev', 'msg', 'span'].forEach(q => { all[q] = all[q].concat(arr(o[q]).map(i => ({ ...i, k }))); });
      fr.push({ ...o, ...all });
      return o;
    };
    return { fr, add };
  }
  const X = (o, t) => (o.x0 ?? 100) + ((o.x1 ?? 646) - (o.x0 ?? 100)) * t / o.T;
  function chip(z, t, x, y, o = {}) {
    const s = o.s || 10.5, w = MLZ.tw(z.g, t, { s, b: true }) + 10, L = o.lo ?? 4, H = (o.hi ?? z.W - 4) - w;
    const l = Math.max(L, Math.min(H, x - w / 2));
    MLZ.rr(z.g, l, y - 9, w, 18, 6, { fill: o.fill || z.col.surf, stroke: o.stroke || z.col.line, w: o.w || 1 });
    D.text(z.g, t, l + w / 2, y + 1, { a: 'center', bl: 'middle', s, b: true, c: z.col.ink });
  }
  function paint(z, f, k, o) {
    const c = z.col, Y = r => (o.y0 ?? 60) + r * (o.gap ?? 90), x0 = o.x0 ?? 100, x1 = o.x1 ?? 646;
    (o.ticks || []).forEach(t => {
      const x = X(o, t);
      D.line(z.g, x, Y(0) - 26, x, Y(o.rows.length - 1) + 22, c.line, 0.7, [2, 5]);
      D.text(z.g, t + (o.unit || ''), x, Y(0) - (o.ty || 32), { a: 'center', s: 10, c: c.ink2 });
    });
    o.rows.forEach((n, r) => {
      D.line(z.g, x0, Y(r), x1, Y(r), c.line, 2);
      MLZ.rr(z.g, 8, Y(r) - 14, x0 - 18, 28, 8, { fill: c.surf, stroke: FDZ.col(z, 'cv'), w: 1.4 });
      D.text(z.g, n, 8 + (x0 - 18) / 2, Y(r) + 1, { a: 'center', bl: 'middle', s: MLZ.fit(z.g, n, x0 - 26, 12, { b: true }), b: true, c: c.ink });
    });
    f.span.forEach(s => {
      const a = X(o, s.a), w = Math.max(6, X(o, s.b) - a), on = s.k === k;
      MLZ.rr(z.g, a, Y(s.r) - 12, w, 24, 6, { fill: FDZ.tint(z, s.col || 'accent', on ? 0.42 : 0.22), stroke: FDZ.col(z, s.col || 'accent'), w: on ? 2.2 : 1, dash: s.dash });
      if (s.s) { const q = MLZ.fit(z.g, s.s, w - 8, 11, { b: true }); if (q >= 7.5) D.text(z.g, s.s, a + w * (s.at ?? 0.5), Y(s.r) + 1, { a: 'center', bl: 'middle', s: q, b: true, c: c.ink }); }
    });
    f.msg.forEach(m => {
      const on = m.k === k, col = FDZ.col(z, m.col || 'accent'), d = Y(m.b) > Y(m.a) ? 1 : -1;
      const xa = X(o, m.ta), ya = Y(m.a) + 3 * d, xb = X(o, m.tb), yb = Y(m.b) - 3 * d;
      if (m.lost) {
        const mx = (xa + xb) / 2, my = (ya + yb) / 2;
        D.line(z.g, xa, ya, mx, my, col, on ? 2.8 : 1.8, m.dash);
        D.line(z.g, mx - 6, my - 6, mx + 6, my + 6, c.red, 2.8); D.line(z.g, mx - 6, my + 6, mx + 6, my - 6, c.red, 2.8);
      } else if (m.dash) { D.line(z.g, xa, ya, xb, yb, col, on ? 2.8 : 1.8, m.dash); D.arrow(z.g, xa + (xb - xa) * 0.92, ya + (yb - ya) * 0.92, xb, yb, col, on ? 2.8 : 1.8); }
      else D.arrow(z.g, xa, ya, xb, yb, col, on ? 2.8 : 1.8);
    });
    f.ev.forEach(e => D.circle(z.g, X(o, e.t), Y(e.r), e.k === k ? 7 : 5, { fill: FDZ.col(z, e.col || 'cv'), stroke: c.surf, w: 1.5 }));
    f.msg.forEach(m => {
      if (!m.s) return;
      const q = m.at ?? (m.lost ? 0.24 : 0.5), xa = X(o, m.ta), xb = X(o, m.tb), ya = Y(m.a), yb = Y(m.b);
      chip(z, m.s, xa + (xb - xa) * q, ya + (yb - ya) * q, { stroke: FDZ.col(z, m.col || 'accent'), w: m.k === k ? 2 : 1 });
    });
    f.ev.forEach(e => { if (e.s) chip(z, e.s, X(o, e.t) + (e.dx || 0), Y(e.r) + (e.up ? -24 : 24), { stroke: FDZ.col(z, e.col || 'cv'), w: e.k === k ? 2 : 1, fill: e.k === k ? c.surf : c.bg }); });
  }
  function box(z, x, y, w, h, title, lines, o = {}) {
    const c = z.col;
    MLZ.rr(z.g, x, y, w, h, 9, { fill: o.col ? FDZ.tint(z, o.col, o.on ? 0.3 : 0.14) : c.surf, stroke: o.on ? FDZ.col(z, o.col || 'cv') : c.line, w: o.on ? 2.4 : 1.2 });
    D.text(z.g, title, x + 9, y + 17, { s: MLZ.fit(z.g, title, w - 16, 12, { b: true }), b: true, c: c.ink });
    (lines || []).forEach((t, i) => D.text(z.g, t, x + 9, y + 35 + i * 17, { s: MLZ.fit(z.g, t, w - 16, 11.5, {}), c: c.ink }));
  }
  const ints = (s, lo, hi, name, max) => {
    const v = String(s).split(/[\s,]+/).filter(Boolean).map(t => { const n = +t; if (!Number.isInteger(n) || n < lo || n > hi) throw new Error(`${name} must be whole numbers from ${lo} to ${hi}.`); return n; });
    if (!v.length) throw new Error(`Type at least one number for ${name.toLowerCase()}.`);
    if (max && v.length > max) throw new Error(`Type at most ${max} numbers so that the picture stays readable.`);
    return v;
  };
  return { story, paint, X, chip, box, ints };
})();

/* =====================================================================================================
   4.1  One request, four places where it can be lost, and what the client knows
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const R = ['Client', 'Server'], T = 12;
  CW.trace('sdmaybe', {
    title: 'The answer that never came',
    sub: 'The client asks the server to take 100 from an account that holds 1,000. Choose where things go wrong, whether the client tries again, and whether the request carries a key.',
    ask: 'You pay, the screen turns white, and nothing more happens. Has the money left your account?',
    rule: 'NO ANSWER = MAYBE. IT IS NOT THE SAME AS NO',
    take: f => { const l = f[f.length - 1]; return l.took === 100 ? 'The money was taken exactly once. ' + (l.retry ? (l.key ? 'The key let the server recognise the second try.' : 'This time the second try was the only one that did any work. The client could not have known that.') : 'Look at the notepad: the client does not always know it.') : l.took === 0 ? 'Nothing was taken, and the client only knows that no answer came.' : 'The money was taken twice. The first try had worked, and only its answer was missing.'; },
    W: 660, H: 380,
    params: [
      { k: 'where', label: 'What goes wrong', type: 'select', v: 'reply', opts: [['none', 'Nothing'], ['request', 'The request is lost'], ['before', 'The server crashes before the work'], ['after', 'The server crashes after the work'], ['reply', 'The answer is lost']] },
      { k: 'retry', label: 'The client tries again', type: 'check', v: true },
      { k: 'key', label: 'The request carries a key', type: 'check', v: false }
    ],
    tips: [
      { t: 'The answer is lost and the client tries again without a key.', set: { where: 'reply', retry: true, key: false }, play: true },
      { t: 'The same loss, and the request carries a key.', set: { where: 'reply', retry: true, key: true }, play: true },
      { t: 'The request itself is lost. The client sees exactly the same silence.', set: { where: 'request', retry: false, key: false }, play: true }
    ],
    code: {
      python: `def pay(order):                      # the client
@send     send(order)
@wait     answer = wait(seconds=3)
@got     if answer: return answer
@maybe     # no answer: done, or not done? nobody can say
@again     return pay(order)

def handle(order):                   # the server
@seen     if order.key in done: return done[order.key]
@work     balance -= order.amount
@note     done[order.key] = balance
@reply     return balance`
    },
    frames(p) {
      const S = SDD.story(); let bal = 1000, took = 0, noted = false;
      const st = o => S.add({ bal, took, noted, retry: p.retry, key: p.key, ...o });
      st({ say: 'The account on the server holds 1,000. The client has not asked for anything yet.', calc: 'balance = 1000', line: [], know: 'nothing asked yet' });
      const w = p.where;
      st({ msg: { a: 0, ta: 0.5, b: 1, tb: 2, s: 'pay 100', lost: w === 'request' }, know: 'waiting', line: 'send', say: w === 'request' ? 'The client sends the request, and it is lost on the way. The server never hears of it.' : 'The client sends the request, and it reaches the server.', calc: w === 'request' ? 'request lost' : 'request arrives' });
      if (w === 'before') st({ ev: { r: 1, t: 2.4, s: 'crash', col: 'red' }, know: 'waiting', line: [], say: 'The server crashes before it has done anything. The account still holds 1,000.', calc: 'balance = 1000' });
      if (['none', 'after', 'reply'].includes(w)) {
        bal -= 100; took += 100; noted = p.key;
        st({ ev: { r: 1, t: 2.6, s: 'balance 900', col: 'green' }, know: 'waiting', line: p.key ? ['work', 'note'] : 'work', say: `The server does the work. The account holds 900.${p.key ? ' It also writes down the key of the request, together with the answer.' : ''}`, calc: '1000 − 100 = 900' });
        if (w === 'after') st({ ev: { r: 1, t: 3.6, s: 'crash', col: 'red' }, know: 'waiting', line: [], say: 'Now the server crashes, before it can answer. The change of the account is already on its disk.', calc: 'balance = 900' });
        else st({ msg: { a: 1, ta: 3, b: 0, tb: 4.5, s: '900 left', lost: w === 'reply', col: 'green' }, know: w === 'none' ? 'it worked' : 'waiting', line: 'reply', say: w === 'none' ? 'The answer comes back. The client knows that it worked.' : 'The server answers, and the answer is lost on the way back.', calc: w === 'none' ? 'client: done ✓' : 'answer lost' });
      }
      if (w !== 'none') {
        st({ ev: { r: 0, t: 5.6, s: 'gives up waiting', up: true, col: 'orange' }, know: 'maybe', line: ['wait', 'maybe'], say: 'The client has waited long enough. What it sees is silence, and the silence looks the same in all four cases.', calc: 'client: maybe?' });
        if (p.retry) {
          st({ msg: { a: 0, ta: 6.4, b: 1, tb: 7.9, s: 'pay 100 again' }, know: 'waiting', line: 'again', say: 'The client sends the same request once more. The server is running again.', calc: 'second try' });
          if (noted) st({ ev: { r: 1, t: 8.4, s: 'key known', col: 'purple' }, know: 'waiting', line: 'seen', say: 'The server finds the key in its list. The work was done before, so it only repeats the old answer.', calc: 'key known, no work' });
          else { bal -= 100; took += 100; st({ ev: { r: 1, t: 8.4, s: 'balance ' + bal, col: took > 100 ? 'red' : 'green' }, know: 'waiting', line: p.key ? ['work', 'note'] : 'work', say: took > 100 ? 'The server cannot tell that this is the same payment. It takes 100 a second time.' : 'For the server this is the first request that it carries out.', calc: `${bal + 100} − 100 = ${bal}` }); }
          st({ msg: { a: 1, ta: 9, b: 0, tb: 10.5, s: bal + ' left', col: 'green' }, know: 'it worked', fin: true, line: 'reply', say: `The answer arrives. The client is content, and ${took > 100 ? 'the account has lost 200.' : 'the account has lost 100.'}`, calc: `taken in total: ${took}` });
        } else st({ know: 'maybe', fin: true, line: 'maybe', say: `The client stops here. On the server ${took ? 'the money is gone' : 'nothing has happened'}, and the client has no way to see this.`, calc: `really taken: ${took}` });
      } else st({ know: 'it worked', fin: true, line: 'got', say: 'Both sides agree. This is the only case without a doubt.', calc: 'taken in total: 100' });
      return S.fr;
    },
    paint(z, f, fr, k) {
      SDD.paint(z, f, k, { rows: R, T, y0: 70, gap: 120 });
      SDD.box(z, 8, 246, 316, 60, 'What the client knows', [f.know], { col: f.know === 'maybe' ? 'orange' : f.know === 'it worked' ? 'green' : 'accent', on: true });
      SDD.box(z, 336, 246, 316, 60, 'What is true on the server', [`balance ${f.bal}, taken so far ${f.took}`], { col: f.took > 100 ? 'red' : 'accent' });
      if (f.fin) FDZ.banner(z, f.took > 100 ? 'Paid twice' : f.took === 100 ? 'Paid once' : 'Not paid', f.took === 100);
    }
  });
})();

/* =====================================================================================================
   4.1  Heartbeats: a dead machine and a slow line
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdbeats', {
    title: 'How long should the watcher wait',
    sub: 'A machine sends a heartbeat every second. Type how long each one travels, in tenths of a second. The machine dies after its last heartbeat. Choose after how much silence the watcher calls it dead.',
    ask: 'The signal from a machine is late. Is the machine gone, or is it only slow today?',
    rule: 'SHORT PATIENCE: FALSE ALARMS.  LONG PATIENCE: SLOW TO NOTICE',
    take: f => { const l = f[f.length - 1]; return `With a patience of ${l.pat} s there ${l.wrong === 1 ? 'was 1 false alarm' : `were ${l.wrong} false alarms`}, and the real death was noticed ${SDZ.r(l.late)} s after it happened. You can improve one number only by spoiling the other.`; },
    W: 660, H: 330,
    params: [
      { k: 'd', label: 'Travel time of each heartbeat (tenths of a second)', type: 'text', v: '1 2 1 9 2 1 9 5' },
      { k: 'pat', label: 'Silence until the alarm, in tenths of a second', min: 11, max: 40, v: 15 }
    ],
    tips: [
      { t: 'A patience of 1.5 seconds. The slow heartbeats cause false alarms.', set: { d: '1 2 1 9 2 1 9 5', pat: 15 }, play: true },
      { t: 'A patience of 3 seconds. No false alarm, and the real death is noticed late.', set: { d: '1 2 1 9 2 1 9 5', pat: 30 }, play: true },
      { t: 'A steady line. Now a short patience is safe.', set: { d: '1 1 1 1 1 1 1 1', pat: 12 }, play: true }
    ],
    code: {
      python: `last = now()
while True:
@beat     if heartbeat_arrived():
@reset         last = now()
@alive         state = "alive"
@silent     elif now() - last > PATIENCE:
@dead         state = "dead, or so I believe"`
    },
    frames(p) {
      const d = SDD.ints(p.d, 0, 30, 'Travel times', 9), pat = p.pat / 10, n = d.length;
      if (d.some((v, i) => i && i * 10 + v < (i - 1) * 10 + d[i - 1])) throw new Error('A heartbeat may not overtake the one before it. Make the jump smaller.');
      const S = SDD.story(); let last = 0, wrong = 0;
      const T = n + 4.4;
      S.add({ T, pat, last: 0, st: 'alive', say: `The machine sends a heartbeat each second. The watcher will call it dead after ${pat} seconds of silence.`, calc: `patience = ${pat} s`, line: [] });
      d.forEach((v, i) => {
        const sent = i + 0, at = i + v / 10, gap = at - last;
        if (gap > pat + 1e-9) {
          wrong++;
          S.add({ T, pat, st: 'dead?', ev: { r: 1, t: last + pat, s: 'false alarm', up: true, col: 'red' }, say: `Heartbeat ${i + 1} is on its way, but ${pat} seconds of silence are over. The watcher raises an alarm, and the machine is alive.`, calc: `silence ${SDZ.r(gap)} > ${pat} ✗`, line: ['silent', 'dead'] });
        }
        last = at;
        S.add({ T, pat, st: 'alive', msg: { a: 0, ta: sent, b: 1, tb: at, col: v > 5 ? 'orange' : 'green' }, say: `Heartbeat ${i + 1} arrives after ${SDZ.r(v / 10)} s. The time since the last one was ${SDZ.r(gap)} s.${gap > pat ? ' The alarm is taken back.' : ''}`, calc: `silence was ${SDZ.r(gap)} s`, line: ['beat', 'reset', 'alive'] });
      });
      const die = n - 1 + 0.1;
      S.add({ T, pat, st: 'alive', ev: { r: 0, t: die, s: 'dies', col: 'red' }, say: 'Now the machine really dies, right after its last heartbeat. The watcher cannot see this.', calc: 'no more heartbeats', line: [] });
      S.add({ T, pat, st: 'dead', fin: true, wrong, late: last + pat - die, ev: { r: 1, t: last + pat, s: 'true alarm', up: true, col: 'green' }, span: { r: 1, a: last, b: last + pat, s: 'silence', col: 'orange' }, say: `After ${pat} seconds of silence the watcher raises the alarm. This one is right, and it comes ${SDZ.r(last + pat - die)} s after the death.`, calc: `noticed after ${SDZ.r(last + pat - die)} s`, line: ['silent', 'dead'] });
      return S.fr;
    },
    paint(z, f, fr, k) {
      SDD.paint(z, f, k, { rows: ['Machine', 'Watcher'], T: f.T, y0: 74, gap: 120, ticks: Array.from({ length: Math.floor(f.T) + 1 }, (_, i) => i), unit: '' });
      D.text(z.g, 'seconds', 100, 22, { s: 10.5, c: z.col.ink2 });
      SDD.box(z, 8, 234, 300, 44, `The watcher believes: ${f.st}`, [], { col: f.st === 'alive' ? 'green' : 'red', on: true });
      if (f.fin) FDZ.banner(z, `${f.wrong} false alarm${f.wrong === 1 ? '' : 's'}, death noticed after ${SDZ.r(f.late)} s`, f.wrong === 0);
    }
  });
})();

/* =====================================================================================================
   4.1  Frozen between the check and the write
   ===================================================================================================== */
(() => {
  CW.trace('sdfrozen', {
    title: 'Frozen between looking and acting',
    sub: 'Worker 1 may write until second 10. It looks at the clock, prepares its write and then writes. Choose when it freezes and for how long. After second 10, worker 2 has the right to write.',
    ask: 'You look left and right, the street is empty, and then you fall asleep on your feet for a minute. Is it still safe to walk?',
    rule: 'A CHECK TELLS YOU ABOUT THE PAST. THE WORLD MAY MOVE BEFORE YOU ACT',
    take: f => f[f.length - 1].bad ? 'Worker 1 was honest and still wrote without the right to do so. No line of its program noticed the lost time. The storage itself must refuse late writers.' : 'This time the write came before the end of the right. That was luck, because nothing in the program prevented the other case.',
    W: 660, H: 380,
    params: [
      { k: 'at', label: 'Freezes at second', min: 2, max: 8, v: 5 },
      { k: 'len', label: 'Frozen for seconds', min: 0, max: 9, v: 8 },
      { k: 'again', label: 'Looks at the clock again before writing', type: 'check', v: false }
    ],
    tips: [
      { t: 'A freeze of eight seconds. Two writers in the end.', set: { at: 5, len: 8, again: false }, play: true },
      { t: 'The worker looks again before it writes. That helps here.', set: { at: 5, len: 8, again: true }, play: true },
      { t: 'It looks again and freezes after that look. The second look did not help.', set: { at: 8, len: 6, again: true }, play: true }
    ],
    code: {
      python: `def work(right_until):
@check     if clock() >= right_until: return
@prep     data = prepare()              # takes 5 seconds
@again     if clock() >= right_until: return    # optional
@write     storage.write(data)`
    },
    frames(p) {
      const S = SDD.story(), add = S.add, T = 20;
      /* the program: look at 1, prepare 5 s of its own time, look again (optional), 1 s later write */
      const real = own => own >= p.at ? own + p.len : own;
      const look = 1, again = real(6.5), write = real(p.again ? 8.3 : 7.2);
      add({ span: { r: 0, a: 0, b: 10, s: 'may write', at: 0.3, col: 'green' }, say: 'Worker 1 has the right to write until second 10. Its own program knows this time.', calc: 'right ends at 10', line: [] });
      add({ ev: { r: 0, t: look, s: 'looks: second 1, fine', up: true, col: 'green', dx: 30 }, say: 'Worker 1 looks at the clock. It is second 1, so there is plenty of time.', calc: '1 < 10 ✓', line: 'check' });
      const freeze = () => p.len && add({ span: { r: 0, a: p.at, b: p.at + p.len, s: 'frozen', at: 0.8, col: 'red' }, say: `At second ${p.at} the whole program is frozen for ${p.len} second${p.len > 1 ? 's' : ''}. Not a single line of it runs, so it cannot notice anything.`, calc: `frozen ${p.at} to ${p.at + p.len}`, line: 'prep' });
      const two = () => add({ span: { r: 1, a: 10, b: 19.5, s: 'may write', col: 'purple' }, say: 'Second 10 has passed. The right of worker 1 is over, and worker 2 has received it.', calc: 'worker 2 may write from 10', line: [] });
      let tw = false, fz = false, stop = false;
      const until = t => { if (!fz && p.at < t) { fz = true; freeze(); } if (!tw && t > 10) { tw = true; two(); } };
      if (p.again) {
        until(again);
        const ok = again < 10;
        add({ ev: { r: 0, t: again, s: `looks again: ${SDZ.r(again)}`, col: ok ? 'green' : 'orange' }, say: ok ? 'It looks a second time and is still in time.' : 'It looks a second time, sees that it is too late, and stops.', calc: `${SDZ.r(again)} ${ok ? '< 10 ✓' : '≥ 10, stop'}`, line: 'again' });
        stop = !ok;
      }
      const bad = !stop && write > 10;
      if (!stop) {
        until(write);
        add({ msg: { a: 0, ta: write, b: 2, tb: write + 0.7, s: 'write from 1', col: bad ? 'red' : 'green', at: 0.25 }, say: bad ? `At second ${SDZ.r(write)} worker 1 writes. It still believes what it saw on the clock before.` : `At second ${SDZ.r(write)} worker 1 writes, in time.`, calc: `write at ${SDZ.r(write)}${bad ? ' ✗' : ' ✓'}`, line: 'write' });
      }
      if (!tw) { tw = true; two(); }
      add({ fin: true, bad, stop, msg: { a: 1, ta: 17.6, b: 2, tb: 18.3, s: 'write from 2', col: 'purple', at: 0.45 }, say: bad ? 'Worker 2 writes as well, with every right. The storage now has data from two writers who did not know of each other.' : 'Worker 2 writes, with every right. Nobody has disturbed it.', calc: bad ? 'two writers ✗' : 'one writer at a time ✓', line: [] });
      return S.fr;
    },
    paint(z, f, fr, k) {
      SDD.paint(z, f, k, { rows: ['Worker 1', 'Worker 2', 'Storage'], T: 20, y0: 84, gap: 97, ty: 46, ticks: [0, 5, 10, 15, 20], unit: ' s' });
      if (f.fin) FDZ.banner(z, f.bad ? 'A write without the right to write' : f.stop ? 'Worker 1 gave up in time' : 'No harm done, this time', !f.bad);
    }
  });
})();

/* =====================================================================================================
   4.1  Two generals: there is always a last letter
   ===================================================================================================== */
(() => {
  CW.trace('sdgenerals', {
    title: 'Two generals and the last letter',
    sub: 'Two armies win only if they attack at the same hour. They agree through messengers, who may be caught in the valley. Choose how many letters they send, and which one is caught.',
    ask: 'How many letters do two people need until both know for certain that both know?',
    rule: 'THE SENDER OF THE LAST LETTER NEVER KNOWS IF IT ARRIVED',
    take: 'However many letters you plan, the last one can be lost, and its sender must decide without knowing. More letters move the doubt to another place. They never remove it.',
    W: 660, H: 350,
    params: [
      { k: 'n', label: 'Letters in the plan', min: 1, max: 7, v: 3 },
      { k: 'c', label: 'Letter that is caught (0 = none)', min: 0, max: 7, v: 3 }
    ],
    tips: [
      { t: 'Three letters, and the last one is caught.', set: { n: 3, c: 3 }, play: true },
      { t: 'Six letters. The same doubt, only later.', set: { n: 6, c: 6 }, play: true },
      { t: 'An early letter is caught. Now both stay at home, which is safe.', set: { n: 5, c: 2 }, play: true }
    ],
    code: {
      python: `@send send(letter)                     # may be caught
@wait if every letter I wait for has arrived:
@att     attack()
else:
@stay     stay_at_home()`
    },
    frames(p) {
      const S = SDD.story(), n = p.n, got = [0, 0], L = ['attack at six', 'I agree', 'I know that you agree'];
      const T = n * 2 + 2.4;
      S.add({ T, say: 'General A wants to attack at six. General B must know it, and A must know that B knows it.', calc: `plan: ${n} letter${n > 1 ? 's' : ''}`, line: [] });
      let broken = false;
      for (let i = 1; i <= n && !broken; i++) {
        const from = i % 2 ? 0 : 1, lost = i === p.c, t = (i - 1) * 2 + 0.3; broken = lost;
        if (!lost) got[1 - from]++;
        S.add({ T, msg: { a: from, ta: t, b: 1 - from, tb: t + 1.7, s: n < 5 ? L[i - 1] || 'I know that too' : 'letter ' + i, lost, at: lost ? 0.3 : 0.5, col: lost ? 'red' : from ? 'purple' : 'accent' }, say: lost ? `Letter ${i} is caught in the valley. Its sender does not learn of this.` : `Letter ${i} arrives at general ${'BA'[from]}. General ${'AB'[from]} does not know that yet.`, calc: `letter ${i}: ${lost ? 'caught ✗' : 'arrived'}`, line: 'send' });
      }
      const dueB = Math.ceil(n / 2), dueA = Math.floor(n / 2), a = got[0] === dueA, b = got[1] === dueB;
      S.add({ T, ev: { r: 0, t: T - 0.8, s: a ? 'attacks' : 'stays', up: true, col: a ? 'orange' : 'cv' }, say: `General A waited for ${dueA} letter${dueA === 1 ? '' : 's'} and has ${got[0]}. So A ${a ? 'attacks' : 'stays at home'}.`, calc: `A: ${got[0]} of ${dueA}`, line: a ? ['wait', 'att'] : ['wait', 'stay'] });
      S.add({ T, fin: true, a, b, ev: { r: 1, t: T - 0.8, s: b ? 'attacks' : 'stays', col: b ? 'orange' : 'cv' }, say: `General B waited for ${dueB} letter${dueB === 1 ? '' : 's'} and has ${got[1]}. So B ${b ? 'attacks' : 'stays at home'}. ${a === b ? 'Both do the same.' : 'One army marches alone.'}`, calc: `B: ${got[1]} of ${dueB}`, line: b ? ['wait', 'att'] : ['wait', 'stay'] });
      return S.fr;
    },
    paint(z, f, fr, k) {
      SDD.paint(z, f, k, { rows: ['General A', 'General B'], T: f.T, y0: 80, gap: 150 });
      if (f.fin) FDZ.banner(z, f.a === f.b ? (f.a ? 'Both attack, this time' : 'Both stay at home') : `General ${f.a ? 'A' : 'B'} attacks alone and loses`, f.a === f.b);
    }
  });
})();

/* =====================================================================================================
   4.2  Asking for the time: four readings, travel time and correction
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdntp', {
    title: 'Asking for the time over a slow line',
    sub: 'Your clock is wrong and the clock of the server is right. Choose the error of your clock and how long the question and the answer travel. The computer sees only the four readings.',
    ask: 'A friend shouts the time across a valley. The words need a while to reach you. How do you still set your watch correctly?',
    rule: 'CORRECTION = ((T2 − T1) + (T3 − T4)) ÷ 2.  RIGHT ONLY IF BOTH WAYS TAKE EQUALLY LONG',
    take: f => { const l = f[f.length - 1]; return l.rest === 0 ? 'Both ways took equally long, so the correction was perfect, however long the way was.' : `The two ways differed by ${Math.abs(l.diff)} ms, and half of that, ${Math.abs(l.rest)} ms, stays in your clock. The four readings cannot show it.`; },
    W: 660, H: 390,
    params: [
      { k: 'err', label: 'Your clock is wrong by (ms)', min: -500, max: 500, step: 50, v: -300 },
      { k: 'go', label: 'The question travels (ms)', min: 10, max: 200, step: 10, v: 100 },
      { k: 'back', label: 'The answer travels (ms)', min: 10, max: 200, step: 10, v: 100 }
    ],
    tips: [
      { t: 'Both ways take 100 ms. The correction is exact.', set: { err: -300, go: 100, back: 100 }, play: true },
      { t: 'The way back is slower. An error stays, and nobody notices.', set: { err: -300, go: 20, back: 180 }, play: true },
      { t: 'Your clock runs ahead. The correction is negative.', set: { err: 250, go: 50, back: 50 }, play: true }
    ],
    code: {
      python: `@t1 t1 = my_clock()              # question leaves
@t2 t2 = server_clock()          # question arrives
@t3 t3 = server_clock()          # answer leaves
@t4 t4 = my_clock()              # answer arrives
@tr travel = (t4 - t1) - (t3 - t2)
@off offset = ((t2 - t1) + (t3 - t4)) / 2
@set my_clock += offset`
    },
    frames(p) {
      const S = SDD.story(), base = 1000, t2 = base + p.go, t3 = t2 + 10, T = p.go + p.back + 60, X0 = 25;
      const t1 = base + p.err, t4 = t3 + p.back + p.err, travel = (t4 - t1) - (t3 - t2), off = ((t2 - t1) + (t3 - t4)) / 2, rest = -p.err - off;
      const R = [];
      const add = (o, r) => { if (r) R.push(r); S.add({ T, R: R.slice(), ...o }); };
      add({ ev: { r: 0, t: X0, s: 'T1 = ' + t1, up: true }, say: `Your computer asks the server for the time. Its own clock shows ${t1}. The true time is 1,000, but it does not know that.`, calc: `T1 = ${t1}`, line: 't1' }, `T1 = ${t1}   question leaves, your clock`);
      add({ msg: { a: 0, ta: X0, b: 1, tb: X0 + p.go, s: p.go + ' ms' }, ev: { r: 1, t: X0 + p.go, s: 'T2 = ' + t2, col: 'purple', dx: -32 }, say: `The question arrives after ${p.go} ms. The server looks at its clock, which is right, and notes ${t2}.`, calc: `T2 = ${t2}`, line: 't2' }, `T2 = ${t2}   question arrives, clock of the server`);
      add({ ev: { r: 1, t: X0 + p.go + 10, s: 'T3 = ' + t3, col: 'purple', dx: 38 }, say: `The server needs 10 ms for its answer. It writes both readings into it, ${t2} and ${t3}.`, calc: `T3 = ${t3}`, line: 't3' }, `T3 = ${t3}   answer leaves, clock of the server`);
      add({ msg: { a: 1, ta: X0 + p.go + 10, b: 0, tb: X0 + p.go + 10 + p.back, s: p.back + ' ms', col: 'green' }, ev: { r: 0, t: X0 + p.go + 10 + p.back, s: 'T4 = ' + t4, up: true }, say: `The answer arrives after ${p.back} ms, and your clock shows ${t4}.`, calc: `T4 = ${t4}`, line: 't4' }, `T4 = ${t4}   answer arrives, your clock`);
      add({ say: `The whole journey took ${t4 - t1} ms on your clock, and ${t3 - t2} of them were spent in the server. So the messages travelled for ${travel} ms.`, calc: `travel = (${t4} − ${t1}) − (${t3} − ${t2}) = ${travel}`, line: 'tr' });
      add({ say: `Your computer assumes that each way took half of that. Then it is wrong by ${off} ms and corrects itself.`, calc: `correction = ${off}`, line: ['off', 'set'] });
      add({ fin: true, rest, diff: p.back - p.go, say: rest === 0 ? 'The correction fits exactly. Your clock now shows the true time.' : `The true correction would have been ${-p.err}. Your clock is still wrong by ${Math.abs(rest)} ms, and no message told you.`, calc: `still wrong by ${Math.abs(rest)} ms`, line: [] });
      return S.fr;
    },
    paint(z, f, fr, k) {
      SDD.paint(z, f, k, { rows: ['You', 'Server'], T: f.T, y0: 62, gap: 108 });
      f.R.forEach((t, i) => D.text(z.g, t, 14, 238 + i * 22, { s: 12.5, b: i === f.R.length - 1, c: z.col.ink }));
      if (f.fin) FDZ.banner(z, f.rest === 0 ? 'Your clock is right' : `Still wrong by ${Math.abs(f.rest)} ms`, f.rest === 0);
    }
  });
})();

/* =====================================================================================================
   4.2  Last write wins with two clocks
   ===================================================================================================== */
(() => {
  CW.trace('sdlww', {
    title: 'The last write wins, or does it',
    sub: 'Asha changes her address three times. The changes go through two servers, and each server puts the time of its own clock on them. The store keeps the change with the highest time. Choose how wrong the clock of server B is.',
    ask: 'Two notes lie on the table, each with a time on it. Do you throw away the older note, or the note of the person whose watch is slow?',
    rule: 'KEEP THE HIGHEST TIME.  THROW THE OTHER ONE AWAY WITHOUT A WORD',
    take: f => f[f.length - 1].lost ? 'A confirmed change disappeared, and there was no error anywhere. The store followed its rule. Only the clocks did not agree about what later means.' : 'This time the order of the clocks was the order of the events. The distance between two changes was larger than the error of the clock.',
    W: 660, H: 400,
    params: [
      { k: 'err', label: 'Error of the clock of server B (ms)', min: -200, max: 200, step: 10, v: -100 },
      { k: 'gap', label: 'Time between two changes (ms)', min: 10, max: 200, step: 10, v: 50 }
    ],
    tips: [
      { t: 'B is 100 ms behind, and the changes come 50 ms apart.', set: { err: -100, gap: 50 }, play: true },
      { t: 'The same clock, and Asha takes more time.', set: { err: -100, gap: 150 }, play: true },
      { t: 'B is ahead. Now the change after it is lost.', set: { err: 120, gap: 50 }, play: true }
    ],
    code: {
      python: `def write(value):
@stamp     stamp = my_clock()
@send     store.put(stamp, value)

def put(stamp, value):               # in the store
@cmp     if stamp > self.stamp:
@take         self.stamp, self.value = stamp, value
@drop     # otherwise: ignored, and the writer still hears yes
@ok     return "ok"`
    },
    frames(p) {
      const S = SDD.story(), W = [['Main Street', 0], ['Station Road', 1], ['Hill Lane', 0]]; let cur = { s: -1, v: 'nothing' }, lost = 0; const log = [];
      const T = 100, st = o => S.add({ cur: { ...cur }, log: log.slice(), p, lost, ...o });
      st({ say: `Server A has the right time. The clock of server B is ${p.err === 0 ? 'right as well' : Math.abs(p.err) + ' ms ' + (p.err < 0 ? 'behind' : 'ahead')}.`, calc: `error of B = ${p.err}`, line: [] });
      W.forEach(([v, r], i) => {
        const real = 1000 + i * p.gap, s = real + (r ? p.err : 0), t = 8 + i * 32;
        st({ ev: { r, t, s: v, up: true, col: r ? 'purple' : 'accent' }, say: `True time ${real}: Asha changes her address to ${v}, through server ${'AB'[r]}. This server puts the time ${s} on it.`, calc: `${v}: stamp ${s}`, line: 'stamp' });
        const win = s > cur.s, old = cur;
        if (win) cur = { s, v }; else lost++;
        log.push([v, s, win]);
        st({ msg: { a: r, ta: t, b: 2, tb: t + 13, s: String(s), col: win ? 'green' : 'red', at: r ? 0.5 : 0.75 }, say: win ? `The store compares ${s} with ${old.s < 0 ? 'nothing' : old.s}. The new stamp is higher, so ${v} is kept.` : `The store compares ${s} with ${old.s}. The new stamp is not higher, so ${v} is thrown away. Asha still sees a friendly ok.`, calc: `${s} > ${old.s < 0 ? 'nothing' : old.s} ${win ? '✓ keep' : '✗ drop'}`, line: win ? ['send', 'cmp', 'take', 'ok'] : ['send', 'cmp', 'drop', 'ok'] });
      });
      const right = W[2][0];
      st({ fin: true, right: cur.v === right, say: `The store says ${cur.v}. ${cur.v === right ? 'That is what Asha chose last.' : 'Asha chose ' + right + ' last.'} ${lost ? `${lost} confirmed change${lost > 1 ? 's were' : ' was'} dropped on the way.` : 'No change was dropped.'}`, calc: `dropped: ${lost}`, line: [] });
      return S.fr.map(f => Object.assign(f, { T }));
    },
    paint(z, f, fr, k) {
      SDD.paint(z, f, k, { rows: ['Server A', 'Server B', 'Store'], T: f.T, y0: 60, gap: 88 });
      SDD.box(z, 8, 280, 316, 50, 'The store holds', [f.cur.s < 0 ? 'nothing yet' : `${f.cur.v}, stamp ${f.cur.s}`], { col: 'accent', on: true });
      SDD.box(z, 336, 280, 316, 50, 'Dropped without a word', [f.log.filter(l => !l[2]).map(l => l[0]).join(', ') || 'nothing'], { col: f.lost ? 'red' : 'green' });
      if (f.fin) FDZ.banner(z, f.lost ? `${f.lost} confirmed change${f.lost > 1 ? 's' : ''} lost` : 'Nothing lost', !f.lost);
    }
  });
})();

/* =====================================================================================================
   4.2  Lamport clocks and vector clocks on the reader's own story
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const N = ['A', 'B', 'C'];
  function parse(s) {
    const t = String(s).toUpperCase().split(/[\s,]+/).filter(Boolean);
    if (!t.length || t.length > 9) throw new Error('Type 1 to 9 events, for example A, A>B, C.');
    return t.map(x => { const m = /^([ABC])(?:>([ABC]))?$/.exec(x); if (!m || m[1] === m[2]) throw new Error(`I cannot read ${x}. Write A for something that A does alone, and A>B for a message from A to B.`); return [N.indexOf(m[1]), m[2] ? N.indexOf(m[2]) : -1]; });
  }
  const slots = E => E.reduce((a, e) => a + (e[1] < 0 ? 1 : 2), 0);

  CW.trace('sdlamport', {
    title: 'Counting instead of looking at a clock',
    sub: 'Three people. A means that A does something alone, and A>B is a message from A to B. Type your own story. Everybody has one counter.',
    ask: 'Nobody has a watch. Can you still say which of two things happened first?',
    rule: 'EVERY EVENT: COUNT UP BY 1.  ON RECEIVING: FIRST JUMP TO THE NUMBER ON THE MESSAGE',
    take: 'If one event could have caused another, its number is smaller. The other direction is not true. A smaller number does not prove that the event came first.',
    W: 660, H: 340,
    params: [{ k: 's', label: 'The story', type: 'text', v: 'A, C, A>B, B, C, B>C' }],
    tips: [
      { t: 'The story of the shopping list.', set: { s: 'A, C, A>B, B, C, B>C' }, play: true },
      { t: 'C does a lot, and A sends one late message. Watch the jump.', set: { s: 'A, A, A, A, A>B, B>C' }, play: true },
      { t: 'No messages at all. The numbers mean nothing between two people.', set: { s: 'A, A, B, C, C, C' }, play: true }
    ],
    code: {
      python: `def event():
@one     self.clock += 1
@ret     return self.clock

def send(message):
@send     message.stamp = event()

def receive(message):
@jump     self.clock = max(self.clock, message.stamp)
@rone     self.clock += 1`
    },
    frames(p) {
      const E = parse(p.s), S = SDD.story(), c = [0, 0, 0], T = slots(E) + 1; let t = 1, jumps = 0;
      const add = o => S.add({ T, c: c.slice(), ...o });
      add({ say: 'All three counters stand at 0. Nobody has a clock.', calc: 'A = 0, B = 0, C = 0', line: [] });
      E.forEach(([a, b]) => {
        const q = ++c[a];
        add({ who: a, ev: { r: a, t, s: String(q), up: true, col: b < 0 ? 'cv' : 'accent' }, say: b < 0 ? `${N[a]} does something. Its counter goes from ${q - 1} to ${q}.` : `${N[a]} sends a message to ${N[b]}. Sending is an event too, so the counter goes to ${q}, and the message carries this number.`, calc: `${N[a]}: ${q - 1} + 1 = ${q}`, line: b < 0 ? ['one', 'ret'] : ['send', 'one'] });
        t++;
        if (b >= 0) {
          const old = c[b], m = Math.max(old, q); c[b] = m + 1; if (m > old) jumps++;
          add({ who: b, msg: { a, ta: t - 1, b, tb: t, s: String(q) }, ev: { r: b, t, s: String(c[b]), up: true, col: 'green' }, say: `${N[b]} receives it. The counter of ${N[b]} is ${old}, the message says ${q}. The larger one is ${m}, and one more makes ${c[b]}.`, calc: `${N[b]}: max(${old}, ${q}) + 1 = ${c[b]}`, line: ['jump', 'rone'] });
          t++;
        }
      });
      const all = S.fr[S.fr.length - 1].ev.map(e => [+e.s, N[e.r]]).sort((x, y) => x[0] - y[0] || (x[1] < y[1] ? -1 : 1));
      add({ fin: true, order: all.map(x => x[0] + x[1]).join('  '), say: 'Everybody can now sort all events by number, and by name where two numbers are equal. All get the same list.', calc: all.map(x => x[0] + x[1]).join(' '), line: [] });
      return S.fr;
    },
    paint(z, f, fr, k) {
      SDD.paint(z, f, k, { rows: N, T: f.T, y0: 60, gap: 90 });
      if (f.fin) FDZ.banner(z, 'One order for all: ' + f.order, true);
    }
  });

  const cmp = (a, b) => { const l = a.every((v, i) => v <= b[i]), g = a.every((v, i) => v >= b[i]); return l && g ? 'the same event' : l ? 'before' : g ? 'after' : 'concurrent'; };
  CW.trace('sdvector', {
    title: 'A counter for everybody',
    sub: 'The same kind of story, and now each person keeps three counters: what I know of A, of B and of C. At the end two events are compared. Choose them by their number in the story.',
    ask: 'Two people changed the same document. Did the second one know of the first change, or did they work past each other?',
    rule: 'ALL NUMBERS SMALLER OR EQUAL: BEFORE.  SOME SMALLER, SOME LARGER: CONCURRENT',
    take: f => { const l = f[f.length - 1]; return l.rel === 'concurrent' ? 'Neither of the two could have known of the other. The three numbers show this, and a single number could not.' : `One of them knew of the other, so there is a clear order. The price for this knowledge is one number for each participant on every message.`; },
    W: 660, H: 390,
    params: [
      { k: 's', label: 'The story', type: 'text', v: 'A, A>B, C, B, C>B' },
      { k: 'x', label: 'First event to compare', min: 1, max: 12, v: 2 },
      { k: 'y', label: 'Second event to compare', min: 1, max: 12, v: 4 }
    ],
    tips: [
      { t: 'Event 2 and event 4. They did not know of each other.', set: { s: 'A, A>B, C, B, C>B', x: 2, y: 4 }, play: true },
      { t: 'Event 1 and event 5. A chain of messages leads from one to the other.', set: { s: 'A, A>B, C, B, C>B', x: 1, y: 5 }, play: true },
      { t: 'Only C talks to nobody. It is concurrent with everything.', set: { s: 'C, A, A>B, B>A, C', x: 1, y: 6 }, play: true }
    ],
    code: {
      python: `def event():
@one     clock[me] += 1

def receive(message):
@jump     for who in clock:
@max         clock[who] = max(clock[who], message.clock[who])
@rone     clock[me] += 1

def before(a, b):
@cmp     return all(a[w] <= b[w] for w in a) and a != b`
    },
    frames(p) {
      const E = parse(p.s), S = SDD.story(), v = [[0, 0, 0], [0, 0, 0], [0, 0, 0]], T = slots(E) + 1, L = []; let t = 1;
      const add = o => S.add({ T, v: v.map(q => q.slice()), ...o }), str = a => a.join(', ');
      add({ say: 'Each person has three counters, for A, B and C. All of them are 0.', calc: 'everybody: 0, 0, 0', line: [] });
      E.forEach(([a, b]) => {
        v[a][a]++; L.push({ r: a, v: v[a].slice() });
        const n = L.length;
        add({ who: a, ev: { r: a, t, s: `${n}: ${str(v[a])}`, up: n % 2 === 1, col: b < 0 ? 'cv' : 'accent' }, say: `Event ${n}. ${N[a]} ${b < 0 ? 'does something' : 'sends a message to ' + N[b]} and counts its own number up. It now knows ${str(v[a])}.`, calc: `event ${n}: ${str(v[a])}`, line: 'one' });
        t++;
        if (b >= 0) {
          const m = v[a].slice(), old = v[b].slice(); v[b] = v[b].map((q, i) => Math.max(q, m[i])); v[b][b]++; L.push({ r: b, v: v[b].slice() });
          const j = L.length;
          add({ who: b, msg: { a, ta: t - 1, b, tb: t }, ev: { r: b, t, s: `${j}: ${str(v[b])}`, up: j % 2 === 1, col: 'green' }, say: `Event ${j}. ${N[b]} receives the message with ${str(m)}. It takes the larger number in each place and counts its own up: ${str(v[b])}.`, calc: `event ${j}: max(${str(old)}, ${str(m)}) and +1 = ${str(v[b])}`, line: ['jump', 'max', 'rone'] });
          t++;
        }
      });
      const x = Math.min(p.x, L.length), y = Math.min(p.y, L.length), A = L[x - 1].v, B = L[y - 1].v, rel = cmp(A, B);
      add({ x, y, A, B, line: 'cmp', say: `Compare event ${x} with event ${y}, place by place: ${A.map((q, i) => `${q} ${q < B[i] ? '<' : q > B[i] ? '>' : '='} ${B[i]}`).join(', ')}.`, calc: A.map((q, i) => `${N[i]}: ${q} ${q < B[i] ? '<' : q > B[i] ? '>' : '='} ${B[i]}`) });
      add({ x, y, A, B, rel, fin: true, line: 'cmp', say: rel === 'concurrent' ? `Some places are smaller and some are larger. So event ${x} and event ${y} are concurrent: neither knew of the other.` : rel === 'the same event' ? 'This is the same event twice. Choose two different ones.' : `All places point in one direction. Event ${x} happened ${rel} event ${y}.`, calc: rel });
      return S.fr;
    },
    paint(z, f, fr, k) {
      SDD.paint(z, f, k, { rows: N, T: f.T, y0: 62, gap: 88 });
      if (f.A) { const s = (a, i) => `event ${i}:  ${a.join('  ')}`; D.text(z.g, s(f.A, f.x), 200, 318, { a: 'center', s: 15, b: true, c: z.col.ink }); D.text(z.g, s(f.B, f.y), 460, 318, { a: 'center', s: 15, b: true, c: z.col.ink }); }
      if (f.fin) FDZ.banner(z, f.rel === 'concurrent' ? 'Concurrent: neither knew of the other' : `Event ${f.x} is ${f.rel}${f.rel === 'the same event' ? '' : ' event ' + f.y}`, f.rel !== 'concurrent');
    }
  });
})();

/* =====================================================================================================
   4.2  An honest clock: an interval, and the wait before a commit becomes visible
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdtruetime', {
    title: 'A clock that admits its error',
    sub: 'Two servers commit one after the other. Each clock may be wrong by up to e ms, and says so. A commit takes the latest possible time as its stamp. Choose e, the real errors, and whether the server waits.',
    ask: 'If you know that your watch may be wrong by five minutes, how can you still be sure that something is over?',
    rule: 'STAMP = LATEST POSSIBLE NOW.  THEN WAIT UNTIL IT IS SURELY PAST',
    take: f => { const l = f[f.length - 1]; return l.ok ? (l.wait ? `Waiting ${l.w} ms made sure that the first stamp was in the past everywhere before anyone could see the change. So the second stamp had to be larger.` : 'The stamps are in the right order, but only because the clocks were kind this time.') : 'The second change began after the first one was finished and still got a smaller stamp. A reader who sorts by stamp sees the effect before the cause.'; },
    W: 660, H: 380,
    params: [
      { k: 'e', label: 'Largest error e (ms)', min: 1, max: 10, v: 4 },
      { k: 'a', label: 'Real error of clock 1', min: -10, max: 10, v: 4 },
      { k: 'b', label: 'Real error of clock 2', min: -10, max: 10, v: -4 },
      { k: 'wait', label: 'Wait before showing the commit', type: 'check', v: true }
    ],
    tips: [
      { t: 'Clock 1 is ahead and clock 2 is behind, and the server waits.', set: { e: 4, a: 4, b: -4, wait: true }, play: true },
      { t: 'The same clocks without waiting.', set: { e: 4, a: 4, b: -4, wait: false }, play: true },
      { t: 'Better clocks. The wait becomes short.', set: { e: 1, a: 1, b: -1, wait: true }, play: true }
    ],
    code: {
      python: `def commit():
@now     earliest, latest = clock.now()      # now - e, now + e
@stamp     stamp = latest
@wait     while clock.now().earliest <= stamp:
@sleep         sleep()                         # commit wait
@show     make_visible(stamp)`
    },
    frames(p) {
      const e = p.e, a = Math.max(-e, Math.min(e, p.a)), b = Math.max(-e, Math.min(e, p.b)), S = SDD.story(), t0 = 8;
      const s1 = t0 + a + e, vis = p.wait ? s1 + e - a + 0.0 : t0 + 1, W = Math.round((vis - t0) * 10) / 10;
      /* earliest(t) = t + a − e > s1  <=>  t > s1 + e − a */
      const t2 = vis + 2, s2 = t2 + b + e, T = Math.max(44, t2 + 14), ok = s2 > s1, add = o => S.add({ T, e, W, ...o });
      add({ say: `Both servers know that their clocks may be wrong by up to ${e} ms. In truth clock 1 is wrong by ${a} and clock 2 by ${b}. Nobody knows these two numbers.`, calc: `e = ${e}`, line: [] });
      add({ ev: { r: 0, t: t0, s: 'commit 1 asked', up: true }, say: `True time ${t0}. Server 1 wants to commit. Its clock shows ${t0 + a}, so now is somewhere between ${t0 + a - e} and ${t0 + a + e}.`, calc: `now 1 = [${t0 + a - e}, ${t0 + a + e}]`, line: 'now' });
      add({ s1, say: `It takes the latest possible time as the stamp, ${s1}.`, calc: `stamp 1 = ${s1}`, line: 'stamp' });
      if (p.wait) add({ s1, span: { r: 0, a: t0, b: vis, s: 'waits', col: 'orange' }, say: `It waits until even the earliest possible time is past ${s1}. That takes ${W} ms, twice the error.`, calc: `wait ${W} ms`, line: ['wait', 'sleep'] });
      add({ s1, ev: { r: 0, t: vis, s: 'visible', col: 'green', dx: p.wait ? 0 : 22 }, say: p.wait ? `True time ${vis}. The stamp ${s1} is surely in the past, and now the change may be seen.` : `Without waiting the change is visible at once. The stamp ${s1} still lies in the future.`, calc: `visible at ${vis}`, line: 'show' });
      add({ s1, msg: { a: 0, ta: vis, b: 1, tb: t2, s: '' }, ev: { r: 1, t: t2, s: 'commit 2 asked', col: 'purple' }, say: `A customer sees the change and at once does something through server 2. It is true time ${t2}. Clock 2 shows ${t2 + b}.`, calc: `now 2 = [${t2 + b - e}, ${t2 + b + e}]`, line: 'now' });
      add({ s1, s2, ok, wait: p.wait, w: W, fin: true, say: `The second stamp is ${s2}. ${ok ? `It is larger than ${s1}, as it should be.` : `It is not larger than ${s1}, although the second change came later.`}`, calc: `${s2} > ${s1} ${ok ? '✓' : '✗'}`, line: 'stamp' });
      return S.fr;
    },
    paint(z, f, fr, k) {
      const n = Math.floor(f.T / 5);
      SDD.paint(z, f, k, { rows: ['Server 1', 'Server 2'], T: f.T, y0: 86, gap: 96, ty: 44, ticks: Array.from({ length: n + 1 }, (_, i) => i * 5) });
      D.text(z.g, 'true time in ms', 100, 20, { s: 10.5, c: z.col.ink2 });
      SDD.box(z, 8, 236, 316, 50, 'Stamp of commit 1', [f.s1 === undefined ? 'not chosen yet' : String(f.s1)], { col: 'accent', on: f.s1 !== undefined });
      SDD.box(z, 336, 236, 316, 50, 'Stamp of commit 2', [f.s2 === undefined ? 'not chosen yet' : String(f.s2)], { col: 'purple', on: f.s2 !== undefined });
      if (f.fin) FDZ.banner(z, f.ok ? 'Later event, larger stamp' : 'Later event, smaller stamp', f.ok);
    }
  });
})();

/* =====================================================================================================
   4.2  Making an id without asking anybody
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdsnow', {
    title: 'An id in three parts',
    sub: 'To keep the numbers readable, this small version uses 8 bits for the time, 3 bits for the machine and 4 bits for the counter. Type the milliseconds in which ids are asked for.',
    ask: 'A hundred machines hand out numbers at the same time and never talk to each other. How can no two numbers be equal?',
    rule: 'ID = TIME, THEN MACHINE, THEN COUNTER.  SAME TIME AND MACHINE: COUNT UP',
    take: f => { const l = f[f.length - 1]; return l.ref ? 'When the clock went back, the maker refused to work. An id from the past could be one that was already given out.' : 'No two ids are equal, because no two have the same time, machine and counter. They grow with the time, so sorting by id is nearly sorting by age.'; },
    W: 660, H: 380,
    params: [
      { k: 'm', label: 'Number of this machine', min: 0, max: 7, v: 5 },
      { k: 't', label: 'Milliseconds in which an id is asked for (0 to 255)', type: 'text', v: '20 20 21 25 24' }
    ],
    tips: [
      { t: 'Two ids in the same millisecond, and a clock that goes back at the end.', set: { m: 5, t: '20 20 21 25 24' }, play: true },
      { t: 'Another machine at the same times. Compare the numbers.', set: { m: 6, t: '20 20 21 25 26' }, play: true },
      { t: 'Five ids in one millisecond.', set: { m: 1, t: '100 100 100 100 100' }, play: true }
    ],
    code: {
      python: `def make():
@now     now = clock_ms()
@back     if now < last: raise ClockWentBack
@same     if now == last: counter += 1
@new     else: counter = 0
@last     last = now
@id     return now << 7 | machine << 4 | counter`
    },
    frames(p) {
      const t = SDD.ints(p.t, 0, 255, 'Milliseconds', 7); let last = -1, n = 0; const out = [], fr = []; let ref = 0;
      fr.push({ out: [], say: `This is machine ${p.m}. Nobody else has this number, and that was arranged once, when the machine was set up.`, calc: `machine = ${p.m} = ${p.m.toString(2).padStart(3, '0')}`, line: [] });
      t.forEach(now => {
        if (now < last) { ref++; fr.push({ out: out.slice(), bad: true, now, say: `The clock shows ${now}, and the last id was made at ${last}. The clock went back, so the maker refuses.`, calc: `${now} < ${last} ✗`, line: ['now', 'back'] }); return; }
        const same = now === last; n = same ? n + 1 : 0; last = now;
        if (n > 15) throw new Error('This small version has room for 16 ids in one millisecond.');
        const id = now * 128 + p.m * 16 + n; out.push([id, now, n]);
        fr.push({ out: out.slice(), cur: [now, p.m, n, id], say: `Time ${now}${same ? ' again, so the counter goes to ' + n : ', a new millisecond, so the counter starts at 0'}. The three parts are written side by side and give ${id}.`, calc: `${now} × 128 + ${p.m} × 16 + ${n} = ${id}`, line: ['now', same ? 'same' : 'new', 'last', 'id'] });
      });
      fr.push({ out: out.slice(), cur: fr.map(f => f.cur).filter(Boolean).pop(), fin: true, ref, say: `${out.length} ids, all different and each larger than the one before.${ref ? ` ${ref} request${ref > 1 ? 's were' : ' was'} refused.` : ''}`, calc: `${out.map(o => o[0]).join(' < ')}`, line: [] });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      const part = (x, w, name, v, bits, col) => {
        D.text(z.g, name, x + w / 2, 26, { a: 'center', s: 12, b: true, c: c.ink });
        MLZ.rr(z.g, x, 36, w - 4, 54, 8, { fill: FDZ.tint(z, col, 0.24), stroke: FDZ.col(z, col), w: 1.6 });
        D.text(z.g, v === undefined ? '' : v.toString(2).padStart(bits, '0'), x + w / 2, 58, { a: 'center', bl: 'middle', s: 17, b: true, mono: true, c: c.ink });
        D.text(z.g, v === undefined ? '' : String(v), x + w / 2, 80, { a: 'center', s: 11, c: c.ink2 });
      };
      const q = f.cur || [];
      part(14, 320, 'time, 8 bits', q[0], 8, 'accent'); part(334, 140, 'machine, 3 bits', q[1], 3, 'purple'); part(474, 176, 'counter, 4 bits', q[2], 4, 'orange');
      if (f.bad) SDD.chip(z, `clock shows ${f.now}: refused`, 330, 116, { stroke: c.red, w: 2 });
      else if (q.length) D.text(z.g, `id = ${q[3]}`, 330, 120, { a: 'center', s: 17, b: true, c: c.ink });
      D.text(z.g, 'ids so far', 14, 152, { s: 12, b: true, c: c.ink2 });
      f.out.forEach((o, i) => { const x = 14 + (i % 4) * 160, y = 162 + Math.floor(i / 4) * 62, on = i === f.out.length - 1 && !f.bad && !f.fin; MLZ.rr(z.g, x, y, 150, 52, 8, { fill: on ? FDZ.tint(z, 'green', 0.3) : c.surf, stroke: on ? FDZ.col(z, 'green') : c.line, w: on ? 2.2 : 1 }); D.text(z.g, String(o[0]), x + 75, y + 22, { a: 'center', s: 16, b: true, c: c.ink }); D.text(z.g, `time ${o[1]}, counter ${o[2]}`, x + 75, y + 41, { a: 'center', s: 10.5, c: c.ink2 }); });
      if (f.fin) FDZ.banner(z, f.ref ? 'No id from a clock that went back' : 'All different, all in order', !f.ref);
    }
  });
})();
