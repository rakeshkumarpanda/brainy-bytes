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
