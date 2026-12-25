/* ===== System Design, section 7 Production: animations of chapters 7.5 (regions and recovery), 7.6 (containers),
   7.7 (compute and cost) and 7.8 (security and privacy). Chapters 7.1 to 7.4 use assets/sdw-prod.js, and this file
   does not need that one. All names begin with sdr. Helpers: SDZ, FDZ and PRZ below.
     PRZ.t(z, text, x, y, o)               one line of text, middle aligned on y. o.a, o.s, o.b, o.c, o.w (fits into w)
     PRZ.cell(z, x, y, w, h, text, col, o) a small coloured box with a centred label. o.on, o.s, o.dash
     PRZ.pl(n, word)                       '1 server', '3 servers'
     PRZ.dur(min)                          minutes as '45 min', '3 h 30 min' ===== */
const PRZ = (() => {
  const { D } = MLZ;
  const t = (z, s, x, y, o = {}) => D.text(z.g, s, x, y, { a: o.a, bl: 'middle', s: o.w ? MLZ.fit(z.g, s, o.w, o.s || 12, { b: o.b }) : (o.s || 12), b: o.b, c: o.c ? FDZ.col(z, o.c) : z.col.ink });
  function cell(z, x, y, w, h, s, col, o = {}) {
    if (col) MLZ.rr(z.g, x, y, w, h, 6, { fill: z.col.surf });       // so that a line behind the cell does not cross its text
    MLZ.rr(z.g, x, y, w, h, 6, { fill: col ? FDZ.tint(z, col, o.on ? 0.42 : 0.2) : z.col.surf, stroke: col ? FDZ.col(z, col) : z.col.line, w: o.on ? 2.4 : 1, dash: o.dash });
    if (s !== '' && s !== undefined) t(z, String(s), x + w / 2, y + h / 2 + 1, { a: 'center', s: o.s || 11.5, b: true, w: w - 6 });
  }
  const pl = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`;
  const dur = m => { m = Math.round(m); const h = Math.floor(m / 60), r = m % 60; return h ? (r ? `${h} h ${r} min` : `${h} h`) : `${r} min`; };
  const last = f => f[f.length - 1];
  return { t, cell, pl, dur, last };
})();

/* ================================================================ 7.5 regions and recovery */
(() => {
  const { t, cell, pl, dur, last } = PRZ;

  CW.trace('sdrgap', {
    title: 'Two clocks around one disaster',
    sub: 'The backup runs at a fixed rhythm, starting at hour 0. Choose the hour of the disaster and how long each part of the recovery takes. One clock measures the lost work, the other the time without a shop.',
    ask: 'The database is gone. How much work is lost, and when does the shop open again?',
    rule: 'LOST WORK LOOKS BACK, LOST TIME LOOKS FORWARD',
    take: f => { const l = last(f); return `The work of ${dur(l.lost)} is gone, and the shop was closed for ${dur(l.down)}. A quicker restore shortens only the second number. Only a more recent copy shortens the first.`; },
    W: 660, H: 320,
    params: [
      { k: 'e', label: 'Backup every (hours)', min: 1, max: 24, v: 24 }, { k: 'd', label: 'Disaster at hour', min: 1, max: 47, v: 17 },
      { k: 'n', label: 'Until someone notices (min)', min: 0, max: 120, step: 10, v: 20 }, { k: 'c', label: 'Until it is decided (min)', min: 0, max: 120, step: 10, v: 40 },
      { k: 'g', label: 'Size of the data (GB)', min: 60, max: 3000, step: 60, v: 720 }, { k: 's', label: 'Speed of the copy (MB/s)', min: 20, max: 500, step: 20, v: 100 }],
    tips: [
      { t: 'One backup each night, and trouble in the afternoon.', set: { e: 24, d: 17, n: 20, c: 40, g: 720, s: 100 }, play: true },
      { t: 'A backup every hour. The shop is closed for just as long.', set: { e: 1, d: 17, n: 20, c: 40, g: 720, s: 100 }, play: true },
      { t: 'Four times the data on a slow disk.', set: { e: 24, d: 17, n: 20, c: 40, g: 2880, s: 20 }, play: true }],
    frames(p) {
      const b = Math.floor(p.d / p.e) * p.e, lost = (p.d - b) * 60, fr = [], seg = []; let down = 0;
      const add = (say, calc, o = {}) => fr.push({ b, d: p.d, e: p.e, lost: o.lost ? lost : last(fr) ? last(fr).lost : 0, down, seg: seg.slice(), hit: o.hit || (last(fr) || {}).hit, say, calc });
      add(`The last good copy was made at hour ${b}. Everything after it exists only in the live database.`, `last backup: hour ${b}`);
      add(`At hour ${p.d} the database is destroyed.`, `disaster: hour ${p.d}`, { hit: true });
      add(`We look back. The work between hour ${b} and hour ${p.d} is in no copy.`, `${p.d} − ${b} = ${p.d - b} h of work lost`, { lost: true });
      const copy = Math.round(p.g * 1000 / p.s / 60);
      for (const [n, m, say] of [['notice', p.n, `For ${p.n} minutes nobody knows. This time counts for the customers.`], ['decide', p.c, `People look for the cause, find the plan and dare to begin. That takes ${p.c} minutes.`],
        ['copy', copy, `Now ${p.g} GB travel at ${p.s} MB per second.`], ['check', 30, 'The team checks the data and opens the shop. We count 30 minutes for it.']]) {
        down += m; seg.push([n, m]); add(say, `${n}: + ${m} min = ${down} min`);
      }
      return fr;
    },
    paint(z, f) {
      const T = Math.max(24, f.d + 1), X = h => 20 + h * 620 / T;
      t(z, 'Looking back: the work of the hours before', 20, 20, { s: 12.5, b: true });
      MLZ.D.line(z.g, 20, 66, 640, 66, z.col.line, 2);
      for (let h = 0; h <= f.d; h += f.e) cell(z, X(h) - (f.e < 3 ? 3 : 9), 52, f.e < 3 ? 6 : 18, 28, '', 'green', { on: h === f.b });
      t(z, 'last copy', Math.max(48, X(f.b)), 94, { a: 'center', s: 11, b: true, c: 'green' });
      if (f.hit) { MLZ.D.line(z.g, X(f.d), 40, X(f.d), 92, FDZ.col(z, 'red'), 3); t(z, 'disaster, hour ' + f.d, Math.min(590, X(f.d)), 34, { a: 'center', s: 11, b: true, c: 'red' }); }
      if (f.lost) cell(z, X(f.b) + 10, 106, Math.max(4, X(f.d) - X(f.b) - 10), 26, X(f.d) - X(f.b) > 90 ? 'lost: ' + dur(f.lost) : '', 'red', { on: true });
      if (!f.seg.length) return;
      t(z, 'Looking forward: the time without a shop', 20, 168, { s: 12.5, b: true });
      const C = { notice: 'orange', decide: 'purple', copy: 'accent', check: 'green' }, tot = Math.max(210, f.down); let x = 20;
      f.seg.forEach(([n, m], i) => { const w = m * 620 / tot; if (w > 1) cell(z, x, 186, w - 1, 34, w > 44 ? n : '', C[n], { on: i === f.seg.length - 1 }); x += w; });
      f.seg.forEach(([n, m], i) => t(z, `${n} ${dur(m)}`, 20 + i * 160, 240, { s: 11.5, b: true, c: C[n] }));
      t(z, `work lost ${dur(f.lost)}, closed for ${dur(f.down)}`, 330, 290, { a: 'center', s: 14, b: true });
    }
  });

  CW.trace('sdrwal', {
    title: 'Three ways back after a wrong delete',
    sub: 'Write a day of a shop. A number such as +20 adds orders, B takes a backup, and X is the moment when somebody deletes everything by mistake. Then choose what you recover from.',
    ask: 'Somebody deleted all orders. Which of your copies still has them?',
    rule: 'BACKUP + LOG, REPLAYED UNTIL JUST BEFORE THE MISTAKE',
    take: f => { const l = last(f); return l.how === 'rep' ? 'The replica obeyed the mistake as quickly as every other change. It protects from a dead machine and not from a wrong command.' : l.how === 'bak' ? `The backup alone gave ${l.res} orders back. All that came after it is missing.` : `Backup and log together gave ${l.res} orders back, everything up to the moment before the mistake.`; },
    W: 660, H: 330,
    params: [{ k: 'day', label: 'The day', type: 'text', v: '+10 +5 B +20 +8 X +3' }, { k: 'how', label: 'Recover from', type: 'select', v: 'rep', opts: [['rep', 'The replica'], ['bak', 'The backup alone'], ['log', 'Backup and log']] }],
    tips: [
      { t: 'We ask the replica.', set: { day: '+10 +5 B +20 +8 X +3', how: 'rep' }, play: true },
      { t: 'We restore last night.', set: { day: '+10 +5 B +20 +8 X +3', how: 'bak' }, play: true },
      { t: 'We restore last night and replay the log.', set: { day: '+10 +5 B +20 +8 X +3', how: 'log' }, play: true }],
    frames(p) {
      const ev = String(p.day).trim().split(/[\s,]+/).filter(Boolean).map(s => { const m = /^\+?(\d{1,3})$/.exec(s); if (m) return +m[1]; if (/^[bx]$/i.test(s)) return s.toUpperCase(); throw new Error('Use numbers such as +20, one B for the backup and one X for the mistake.'); });
      if (ev.length > 10) throw new Error('At most ten events, so that the picture stays readable.');
      const ib = ev.indexOf('B'), ix = ev.indexOf('X');
      if (ib < 0 || ix < 0 || ib > ix || ev.filter(e => e === 'B').length > 1 || ev.filter(e => e === 'X').length > 1) throw new Error('The day needs exactly one B, and after it exactly one X.');
      const fr = []; let live = 0, bak = null, k = -1, res = null, re = [];
      const add = (say, calc) => fr.push({ ev, k, live, bak, res, re: re.slice(), how: p.how, say, calc });
      ev.forEach((e, i) => {
        k = i;
        if (e === 'B') { bak = live; add(`The backup copies the ${live} orders into another place.`, `backup = ${live}`); }
        else if (e === 'X') { live = 0; add('Somebody deletes all orders. The replica receives the delete a moment later and carries it out as well.', 'live = 0, replica = 0'); }
        else { live += e; add(`${e} orders arrive. The change goes into the log and to the replica.`, `${live - e} + ${e} = ${live}`); }
      });
      k = ev.length;
      if (p.how === 'rep') { res = live; add('We look into the replica. It holds exactly what the live database holds.', `replica = ${live}`); return fr; }
      res = bak; add(`We restore the backup on a fresh server. It has ${bak} orders.`, `start with ${bak}`);
      if (p.how === 'log') {
        for (let i = ib + 1; i < ix; i++) { res += ev[i]; re.push(i); add(`We replay the next entry of the log, ${ev[i]} orders.`, `${res - ev[i]} + ${ev[i]} = ${res}`); }
        add('The next entry is the delete. Here we stop, and the new server opens for writing.', 'stop before X');
      }
      const after = ev.slice(ix + 1).reduce((a, b) => a + b, 0);
      if (after) add(`The ${after} orders after the mistake are only in the damaged database. They must be carried over by hand.`, `by hand: ${after}`);
      return fr;
    },
    paint(z, f) {
      const w = 620 / f.ev.length, X = i => 20 + i * w;
      t(z, 'The log of the day', 20, 18, { s: 12.5, b: true });
      f.ev.forEach((e, i) => { if (i <= f.k) cell(z, X(i), 32, w - 6, 36, e === 'B' ? 'backup' : e === 'X' ? 'delete' : '+' + e, e === 'B' ? 'green' : e === 'X' ? 'red' : 'accent', { on: i === f.k || f.re.includes(i) }); });
      const box = (x, name, v, col, on) => { const b = FDZ.node(z, x, 104, 194, 76, name, '', { col, on }); if (v !== null) t(z, pl(v, 'order'), x + 97, 152, { a: 'center', s: 17, b: true, w: 180 }); return b; };
      box(20, 'Live database', f.live, f.live ? 'accent' : 'red', f.k < f.ev.length); box(233, 'Replica', f.live, f.live ? 'accent' : 'red', f.how === 'rep' && f.k === f.ev.length); box(446, 'Backup', f.bak, f.bak === null ? '' : 'green', f.ev[f.k] === 'B');
      if (f.res !== null) { FDZ.node(z, 140, 214, 380, 64, f.how === 'rep' ? 'What the replica gives us' : 'The new server', '', { col: f.res ? 'green' : 'red', on: true }); t(z, pl(f.res, 'order'), 330, 256, { a: 'center', s: 18, b: true }); }
    }
  });

  const ST = {
    back: { n: 'Backup and restore', cost: 5, lost: '12 hours', have: [['Data', 'a copy in storage', 1], ['Database', 'nothing', 0], ['App servers', 'nothing', 0], ['Traffic', 'none', 0]],
      go: [['Build network and servers from the written plan', 60, 2, 'started, empty'], ['Load the backup into the new database', 240, 1, 'loaded'], ['Send the customers here', 5, 3, 'all']] },
    pilot: { n: 'Pilot light', cost: 20, lost: '1 minute', have: [['Data', 'copied all the time', 2], ['Database', 'on, small, reads the log', 1], ['App servers', 'ready but switched off', 0], ['Traffic', 'none', 0]],
      go: [['Make the replica the new primary', 5, 1, 'takes writes'], ['Switch on the app servers and enlarge the database', 20, 2, 'full size'], ['Send the customers here', 5, 3, 'all']] },
    warm: { n: 'Warm standby', cost: 45, lost: '5 seconds', have: [['Data', 'copied all the time', 2], ['Database', 'on, reads the log', 1], ['App servers', 'on, a few', 1], ['Traffic', 'only test visitors', 0]],
      go: [['Make the replica the new primary', 5, 1, 'takes writes'], ['Send the customers here, first a part of them', 5, 3, 'all'], ['Add app servers until all are served', 0, 2, 'full size']] },
    act: { n: 'Active in both', cost: 100, lost: 'almost nothing', have: [['Data', 'copied both ways', 2], ['Database', 'on, takes writes', 2], ['App servers', 'full size', 2], ['Traffic', 'half of the customers', 2]],
      go: [['Stop sending customers to the dead region', 1, 3, 'all']] }
  };
  CW.trace('sdrstrat', {
    title: 'What is ready in the second region',
    sub: 'The first region fails. Choose the strategy, and watch what is already there and what must still be done. The minutes and the cost are example numbers for one shop, so compare them and do not copy them.',
    ask: 'The first region is gone. What do you have in the second one at this moment?',
    rule: 'WHAT IS NOT READY BEFORE THE DISASTER IS WORK DURING THE DISASTER',
    take: f => { const l = last(f); return `${l.s.n}: open again after ${dur(l.m)}, with a loss of ${l.s.lost}. In quiet times it costs about ${l.s.cost} percent of the first region extra.`; },
    W: 660, H: 330,
    params: [{ k: 's', label: 'Strategy', type: 'select', v: 'back', opts: [['back', 'Backup and restore'], ['pilot', 'Pilot light'], ['warm', 'Warm standby'], ['act', 'Active in both']] }],
    tips: Object.entries(ST).map(([k, s]) => ({ t: s.n + '.', set: { s: k }, play: true })),
    frames(p) {
      const s = ST[p.s], h = s.have.map(x => x.slice()), fr = []; let m = 0;
      const add = (say, calc, at) => fr.push({ s, h: h.map(x => x.slice()), m, say, calc, at, dead: fr.length > 0 });
      add(`A quiet day with the strategy ${s.n}. The second region costs about ${s.cost} percent of the first.`, `extra cost ≈ ${s.cost}%`, -1);
      add(`The first region fails. The changes of the last moments have not been copied, so ${s.lost === 'almost nothing' ? 'almost nothing' : s.lost + ' of work'} is lost.`, `lost: ${s.lost}`, -1);
      s.go.forEach(([what, min, i, now]) => { m += min; h[i][1] = now; h[i][2] = 2; if (i === 1) h[0][2] = 2; if (p.s === 'back' && i === 1) h[1][1] = 'loaded, takes writes'; add(what + (min ? `. This takes ${dur(min)}.` : '. The shop is already open while this happens.'), min ? `+ ${min} min = ${m} min` : 'open already', i); });
      return fr;
    },
    paint(z, f) {
      const a = FDZ.node(z, 14, 50, 170, 200, 'First region', '', { col: f.dead ? 'red' : 'green', on: !f.dead });
      t(z, f.dead ? 'gone' : 'serves everybody', a.x + 85, 150, { a: 'center', s: 15, b: true, w: 150 });
      MLZ.rr(z.g, 214, 50, 432, 200, 10, { fill: z.col.surf, stroke: z.col.line, w: 1.2 }); t(z, 'Second region: ' + f.s.n, 226, 68, { s: 12.5, b: true });
      f.h.forEach(([n, v, l], i) => { const y = 84 + i * 40; t(z, n, 226, y + 17, { s: 12.5, b: true }); cell(z, 330, y, 304, 34, v, ['', 'orange', 'green'][l], { on: f.at === i, dash: l ? undefined : [4, 4], s: 12.5 }); });
      if (f.dead) t(z, f.m ? `time without the shop: ${dur(f.m)}` : 'the clock is running', 330, 290, { a: 'center', s: 14, b: true });
    }
  });

  CW.trace('sdrcells', {
    title: 'One poisonous customer and 24 customers',
    sub: 'The router sends each customer to a cell by its number: number modulo cells. One customer sends a request that kills every server it reaches, and it tries again and again. Choose the number of cells and the poisonous customer.',
    ask: 'One customer can crash any server that he touches. How many others does he take with him?',
    rule: 'DAMAGE ≤ 1 ÷ NUMBER OF CELLS',
    take: f => { const l = last(f); return `${l.hurt} of 24 customers had no service, that is ${Math.round(l.hurt / 24 * 100)} percent. Nobody repaired anything faster. The damage simply had a wall around it.`; },
    W: 660, H: 330,
    params: [{ k: 'c', label: 'Cells', min: 1, max: 6, v: 1 }, { k: 'b', label: 'Poisonous customer', min: 0, max: 23, v: 14 }],
    tips: [{ t: 'One big system for everybody.', set: { c: 1, b: 14 }, play: true }, { t: 'Four cells.', set: { c: 4, b: 14 }, play: true }, { t: 'Six cells.', set: { c: 6, b: 14 }, play: true }],
    frames(p) {
      const fr = [], q = p.b % p.c, per = Array.from({ length: p.c }, (_, i) => [...Array(24).keys()].filter(n => n % p.c === i)), srv = 3;
      const add = (say, calc, o = {}) => fr.push({ p, per, q, down: 0, show: 0, hurt: 0, srv, ...last(fr), say, calc, ...o });
      add('Here are the customers 0 to 23. The router has one short rule and nothing else to do.', 'cell = number mod cells');
      add(`Each cell gets ${24 / p.c === Math.floor(24 / p.c) ? 24 / p.c : 'four or five'} customers, and it has its own ${srv} servers and its own database.`, `24 ÷ ${p.c} = ${SDZ.r(24 / p.c)}`, { show: 1 });
      add(`Customer ${p.b} sends the poisonous request. It goes to cell ${q + 1}, as always.`, `${p.b} mod ${p.c} = ${q}`, { show: 1 });
      for (let i = 1; i <= srv; i++) add(i === 1 ? 'The first server crashes. The customer sees an error and tries again.' : i < srv ? 'The next server gets the same request and crashes too.' : `The last server of cell ${q + 1} is down. No server is left there.`, `servers left in cell ${q + 1}: ${srv - i}`, { down: i, hurt: i === srv ? per[q].length : 0 });
      if (p.c > 1) add('The router does not send him to another cell. This looks unkind, and it saves all the others.', `${24 - per[q].length} customers notice nothing`);
      return fr;
    },
    paint(z, f) {
      const n = f.p.c, w = 640 / n; FDZ.node(z, 230, 8, 200, 42, 'Router', '', { on: !f.show, col: 'purple' }); t(z, 'number mod ' + n, 420, 28, { a: 'right', s: 11.5 });
      for (let i = 0; i < n; i++) {
        const x = 10 + i * w, bad = i === f.q && f.down >= f.srv; if (!f.show) { t(z, 'cell ' + (i + 1), x + w / 2, 100, { a: 'center', c: 'ink2' }); continue; }
        MLZ.D.arrow(z.g, 330, 50, x + w / 2, 76, FDZ.col(z, i === f.q && f.down ? 'red' : 'ink2'), 1.6);
        MLZ.rr(z.g, x + 4, 78, w - 8, 196, 10, { fill: bad ? FDZ.tint(z, 'red', 0.16) : z.col.surf, stroke: FDZ.col(z, bad ? 'red' : 'line'), w: 1.6 });
        t(z, 'Cell ' + (i + 1), x + w / 2, 94, { a: 'center', s: 12, b: true });
        for (let s = 0; s < f.srv; s++) { const sw = Math.min(60, (w - 20) / 3); cell(z, x + w / 2 - 1.5 * sw + s * sw + 1, 108, sw - 3, 26, i === f.q && s < f.down ? '✗' : 'ok', i === f.q && s < f.down ? 'red' : 'green'); }
        const col = n === 1 ? 8 : n === 2 ? 4 : n < 5 ? 3 : 2, cw = Math.min(54, (w - 16) / col);
        f.per[i].forEach((c, k) => cell(z, x + w / 2 - col * cw / 2 + (k % col) * cw + 1, 146 + Math.floor(k / col) * 30, cw - 3, 26, c, c === f.p.b ? 'orange' : bad ? 'red' : 'accent', { on: c === f.p.b }));
      }
      t(z, `customers without service: ${f.hurt} of 24`, 330, 304, { a: 'center', s: 14, b: true, c: f.hurt ? 'red' : 'ink' });
    }
  });

  CW.trace('sdrplane', {
    title: 'A rescue that needs the thing that is broken',
    sub: 'Two regions share the customers. Each can carry a load of 100. Region A fails, and with it the control plane, the part of the cloud that starts new servers. Choose the load of each region on a normal day and the plan for the rescue.',
    ask: 'Your plan says: start more servers. Who starts them, if that part of the cloud is ill too?',
    rule: 'RESCUE WITH WHAT ALREADY RUNS',
    take: f => last(f).ok ? 'The spare room had been paid for every day. On the bad day nobody had to be asked for anything.' : 'The plan was fine on paper. It depended on a part that failed in the same hour, or the rest had too little room.',
    W: 660, H: 320,
    params: [{ k: 'l', label: 'Load of each region', min: 10, max: 90, step: 5, v: 70 }, { k: 'm', label: 'The plan', type: 'select', v: 'start', opts: [['start', 'Start servers when it happens'], ['spare', 'Only move the customers']] }],
    tips: [{ t: 'Both regions are 70 percent full, and the plan is to start servers.', set: { l: 70, m: 'start' }, play: true }, { t: 'The same load, and we only move the customers.', set: { l: 70, m: 'spare' }, play: true }, { t: 'Each region is only 45 percent full.', set: { l: 45, m: 'spare' }, play: true }],
    frames(p) {
      const fr = [], S = { a: p.l, b: p.l, dead: false, cp: true, ok: false, ask: false, lost: 0 };
      const add = (say, calc, o = {}) => { Object.assign(S, o); fr.push({ ...S, say, calc }); };
      add(`A normal day. Each region carries ${p.l} of 100.`, `${p.l} + ${p.l} = ${2 * p.l}`);
      add('Region A fails. The control plane lived there too, so nobody can start servers now. What already runs in region B keeps running.', 'A = 0, start = no', { a: 0, dead: true, cp: false, lost: p.l });
      if (p.m === 'start') {
        add('The plan says: first start more servers in region B. The request goes to the control plane.', 'start 100 more', { ask: true });
        add('There is no answer. The script tries again and again, and the customers of region A wait.', 'timeout, try again');
        add(`After an hour the customers of region A are still without service.`, `lost: ${p.l} of ${2 * p.l}`); return fr;
      }
      const all = 2 * p.l;
      add('The plan says: only move the customers. Changing the direction is done by parts that run already.', `B gets ${all}`, { b: Math.min(100, all), lost: Math.max(0, all - 100) });
      if (all <= 100) add(`Region B carries ${all} of 100. Everybody is served.`, `${all} ≤ 100 ✓`, { ok: true }); else add(`Region B can carry only 100. It must turn away ${all - 100}, and without a limit it would fall over as well.`, `${all} − 100 = ${all - 100} ✗`);
      return fr;
    },
    paint(z, f) {
      const cp = FDZ.node(z, 230, 14, 200, 56, 'Control plane', f.cp ? 'can start servers' : 'does not answer', { col: f.cp ? 'green' : 'red', on: f.ask });
      const reg = (x, n, v, dead) => { const b = FDZ.node(z, x, 120, 270, 116, n, '', { col: dead ? 'red' : v > 95 ? 'orange' : 'accent', on: !dead }); t(z, dead ? 'gone' : `load ${v} of 100`, x + 135, 170, { a: 'center', s: 16, b: true }); SDZ.bar(z, x + 14, 196, 242, 20, dead ? 0 : v / 100, { col: v > 95 ? 'orange' : 'accent' }); return b; };
      reg(14, 'Region A', f.a, f.dead); const b = reg(376, 'Region B', f.b, false);
      if (f.ask) FDZ.link(z, b, cp, 'start servers', { col: 'red', dash: [5, 4] });
      if (f.dead && !f.ask && (f.ok || f.b > f.lost)) MLZ.D.arrow(z.g, 288, 178, 372, 178, FDZ.col(z, 'accent'), 2.4);
      t(z, f.dead ? (f.lost ? `load without service: ${f.lost}` : 'everybody is served') : 'both regions serve', 330, 280, { a: 'center', s: 14, b: true, c: f.lost ? 'red' : 'green' });
    }
  });
})();

/* ================================================================ 7.6 containers */
(() => {
  const { t, cell, pl, last } = PRZ;

  CW.trace('sdrlayers', {
    title: 'Which layers must be built again',
    sub: 'An image is built from instructions, and each instruction leaves one layer. Choose the order of the instructions and what you have changed since yesterday. The seconds are example numbers.',
    ask: 'You changed one line of code. Why does the build take three minutes again?',
    rule: 'AFTER THE FIRST CHANGED LAYER, EVERYTHING ABOVE IT IS BUILT AGAIN',
    take: f => { const l = last(f); return `The build took ${l.sec} seconds and made ${pl(l.made, 'new layer')}. What changes often belongs at the end of the file.`; },
    W: 660, H: 320,
    params: [{ k: 'o', label: 'Order of the file', type: 'select', v: 'all', opts: [['all', 'Copy everything, then install'], ['split', 'Install first, copy the code last']] },
      { k: 'c', label: 'Changed since yesterday', type: 'select', v: 'code', opts: [['code', 'One line of the code'], ['req', 'The list of libraries'], ['none', 'Nothing']] }],
    tips: [{ t: 'Copy everything first, and change one line.', set: { o: 'all', c: 'code' }, play: true }, { t: 'The better order, with the same change.', set: { o: 'split', c: 'code' }, play: true }, { t: 'The better order, with a new library.', set: { o: 'split', c: 'req' }, play: true }],
    code: { dockerfile: `# all: COPY . . comes before the install
@from FROM python:3.13-slim
@req COPY requirements.txt .
@inst RUN pip install -r requirements.txt
@code COPY . .` },
    frames(p) {
      const B = ['FROM python:3.13-slim', 30, 'none', 'from'], I = ['RUN pip install', 150, 'cmd', 'inst'];
      const st = p.o === 'all' ? [B, ['COPY . . (code and list)', 2, 'both', 'code'], I] : [B, ['COPY requirements.txt', 1, 'req', 'req'], I, ['COPY . . (the code)', 2, 'code', 'code']];
      const fr = []; let hit = true, sec = 0, made = 0; const res = [];
      const add = (say, calc, line) => fr.push({ st, res: res.slice(), sec, made, say, calc, line });
      add(p.c === 'none' ? 'Nothing was changed. The builder reads the file from the top.' : `You changed ${p.c === 'code' ? 'one line of the code' : 'the list of libraries'}. The builder reads the file from the top.`, 'time = 0 s', '');
      for (const [n, s, dep, line] of st) {
        const ch = (dep === 'both' && p.c !== 'none') || (dep === 'req' && p.c === 'req') || (dep === 'code' && p.c !== 'none');
        const was = hit; if (ch) hit = false;
        if (!hit) { sec += s; made++; }
        res.push(hit ? 'cache' : 'new');
        add(hit ? 'Nothing that this step uses has changed. The old layer is taken from the cache.' : ch && was ? `The copied files are different now. This layer is new, and it takes ${s} s.` : `The layer below is new, so this step must run again, for ${s} s.`, hit ? `${n.split(' ')[0]}: + 0 = ${sec} s` : `${n.split(' ')[0]}: + ${s} = ${sec} s`, line);
      }
      return fr;
    },
    paint(z, f) {
      t(z, 'The pile grows upwards', 20, 20, { s: 12.5, b: true });
      f.st.forEach(([n, s], i) => { const y = 226 - i * 56, r = f.res[i], on = i === f.res.length - 1; cell(z, 60, y, 400, 46, n, r === 'cache' ? 'green' : r === 'new' ? 'orange' : '', { on, dash: r ? undefined : [4, 4], s: 13 }); if (r) t(z, r === 'cache' ? 'from the cache' : `built, ${s} s`, 476, y + 24, { s: 12.5, b: true, c: r === 'cache' ? 'green' : 'orange' }); });
      t(z, `build time ${f.sec} s, new layers: ${f.made}`, 330, 298, { a: 'center', s: 14, b: true });
    }
  });

  CW.trace('sdrwalls', {
    title: 'What a process sees, wall by wall',
    sub: 'One process asks Linux four questions. Switch the walls on and off, and compare the answers. The machine is the same in every case.',
    ask: 'Is a container a small computer, or only a program that has been told a story?',
    rule: 'A CONTAINER = A NORMAL PROCESS + OWN VIEWS + LIMITS',
    take: f => last(f).n === 4 ? 'All four answers changed, and still there is only one kernel and one machine. The process has been given its own view.' : last(f).n ? `Only ${last(f).n} of the four answers changed. Each wall is separate, and a container is all of them together.` : 'Without walls the process sees everything. This is how every normal program runs.',
    W: 660, H: 330,
    params: [{ k: 'p', label: 'Own process numbers', type: 'check', v: true }, { k: 'm', label: 'Own files', type: 'check', v: true }, { k: 'e', label: 'Own network', type: 'check', v: true }, { k: 'l', label: 'Memory limit', type: 'check', v: true }],
    tips: [{ t: 'No walls at all.', set: { p: false, m: false, e: false, l: false }, play: true }, { t: 'All four together.', set: { p: true, m: true, e: true, l: true }, play: true }, { t: 'Own process numbers and files, but the network is shared.', set: { p: true, m: true, e: false, l: false }, play: true }],
    frames(p) {
      const Q = [
        [p.p, 'Who else is running?', 'only me, I am number 1', '212 programs, I am number 4711', 'PID namespace', 'The kernel shows it only the processes of its own group.'],
        [p.m, 'Which files are there?', 'the files of my image', 'the whole disk of the machine', 'mount namespace', 'It has its own tree of files, and that tree is the image.'],
        [p.e, 'Is port 80 free?', 'yes, on my own network card', 'no, another program has it', 'network namespace', 'It has a network card and ports of its own, so no other program is in its way.'],
        [p.l, 'How much memory may I use?', '256 MB, then I am stopped', 'all 16 GB, if nobody else needs it', 'cgroup', 'The kernel counts its memory and ends it when it takes too much.']];
      const fr = [], ans = []; let n = 0;
      fr.push({ Q, ans: [], n, say: 'A process starts. For Linux it is only one more program in a long list.', calc: 'one process' });
      for (const [on, q, a, b, w, why] of Q) { if (on) n++; ans.push(on); fr.push({ Q, ans: ans.slice(), n, say: on ? why : `Without the wall it gets the answer of the whole machine: ${b}.`, calc: on ? `${w} ✓` : `${w}: none` }); }
      fr.push({ Q, ans: ans.slice(), n, end: true, say: 'Under all of this there is one kernel. It answers every process of the machine, with or without walls.', calc: `${n} of 4 walls` });
      return fr;
    },
    paint(z, f) {
      f.Q.forEach(([on, q, a, b, w], i) => {
        const y = 14 + i * 62, k = f.ans.length > i; cell(z, 14, y, 210, 50, q, 'accent', { on: i === f.ans.length - 1 && !f.end, s: 13 });
        if (k) { cell(z, 246, y, 270, 50, on ? a : b, on ? 'green' : 'orange', { on: i === f.ans.length - 1, s: 12.5 }); t(z, on ? w : 'no wall', 526, y + 25, { s: 12, b: true, w: 124, c: on ? 'green' : 'ink2' }); }
      });
      cell(z, 14, 272, 632, 40, 'One Linux kernel for the whole machine', 'purple', { on: f.end, s: 14 });
    }
  });

  CW.trace('sdrsched', {
    title: 'Finding a machine for each pod',
    sub: 'Each pod asks for a number of processor cores. The scheduler puts it on the machine with the most free room, if it fits anywhere. Write the requests in the order in which the pods arrive.',
    ask: 'Three machines, seven programs. Who decides what runs where?',
    rule: 'A POD FITS WHEN REQUEST ≤ FREE CORES OF ONE MACHINE',
    take: f => { const l = last(f); return l.pend.length ? `${pl(l.pend.length, 'pod')} had to wait, although ${SDZ.r(l.free.reduce((a, b) => a + b, 0))} cores are free in all. Free room that is spread over many machines cannot hold a large pod.` : 'Every pod found a place. The scheduler counted what they asked for, and not what they really use.'; },
    W: 660, H: 330,
    params: [{ k: 'r', label: 'Cores each pod asks for', type: 'text', v: '1 1.5 1 1 1.5 1 3' }, { k: 'n', label: 'Machines', min: 1, max: 4, v: 3 }, { k: 'c', label: 'Cores of each machine', min: 2, max: 8, v: 4 }],
    tips: [{ t: 'The large pod comes last.', set: { r: '1 1.5 1 1 1.5 1 3', n: 3, c: 4 }, play: true }, { t: 'The large pod comes first.', set: { r: '3 1 1.5 1 1 1.5 1', n: 3, c: 4 }, play: true }, { t: 'One machine more.', set: { r: '1 1.5 1 1 1.5 1 3', n: 4, c: 4 }, play: true }],
    frames(p) {
      const r = String(p.r).split(/[\s,]+/).filter(Boolean).map(Number);
      if (!r.length || r.length > 12 || r.some(v => !(v >= 0.25 && v <= 8))) throw new Error('Write 1 to 12 numbers between 0.25 and 8, such as 1 2 1.5.');
      const on = Array.from({ length: p.n }, () => []), free = Array(p.n).fill(p.c), pend = [], fr = [];
      const add = (say, calc, now = -1) => fr.push({ on: on.map(x => x.slice()), free: free.slice(), pend: pend.slice(), c: p.c, say, calc, now });
      add(`${pl(p.n, 'machine')} with ${p.c} cores each are waiting. In Kubernetes a machine is called a node.`, `${p.n} × ${p.c} = ${p.n * p.c} cores`);
      r.forEach((v, i) => {
        const m = Math.max(...free), k = free.indexOf(m);
        if (v <= m + 1e-9) { free[k] = SDZ.r(free[k] - v, 2); on[k].push([i + 1, v]); add(`Pod ${i + 1} asks for ${v}. Machine ${k + 1} has the most room, so it goes there.`, `${m} − ${v} = ${free[k]}`, k); }
        else { pend.push([i + 1, v]); add(`Pod ${i + 1} asks for ${v}, and no machine has that much free. It waits in the state Pending.`, `${v} > ${m}, pending`); }
      });
      return fr;
    },
    paint(z, f) {
      const n = f.on.length, w = 640 / n, H = 180;
      f.on.forEach((ps, i) => {
        const x = 10 + i * w; t(z, 'Machine ' + (i + 1), x + w / 2, 20, { a: 'center', s: 12.5, b: true }); MLZ.rr(z.g, x + 10, 34, w - 20, H, 8, { fill: z.col.surf, stroke: FDZ.col(z, f.now === i ? 'accent' : 'line'), w: f.now === i ? 2.4 : 1.2 });
        let y = 34 + H; ps.forEach(([id, v], k) => { const h = v / f.c * H; y -= h; cell(z, x + 14, y + 1, w - 28, h - 2, `pod ${id}: ${v}`, 'accent', { on: f.now === i && k === ps.length - 1, s: h < 14 ? 9 : 12 }); });
        t(z, `free: ${f.free[i]}`, x + w / 2, 230, { a: 'center', s: 12, b: true, c: f.free[i] ? 'green' : 'ink2' });
      });
      t(z, 'waiting:', 20, 280, { s: 12.5, b: true }); f.pend.forEach(([id, v], i) => cell(z, 90 + i * 92, 264, 84, 32, `pod ${id}: ${v}`, 'red', { on: i === f.pend.length - 1 && f.now < 0 }));
      if (!f.pend.length) t(z, 'nobody', 90, 281, { s: 12.5 });
    }
  });

  CW.trace('sdrloop', {
    title: 'The thermostat that counts copies',
    sub: 'You write down how many copies you want. Then things happen: x means that a copy dies, + and − change your wish by one, and a dot means that nothing happens. After each event the controller compares and acts.',
    ask: 'A copy dies at three in the morning. Who starts a new one?',
    rule: 'COMPARE WHAT IS WITH WHAT SHOULD BE, THEN CLOSE THE GAP',
    take: f => `At the end ${last(f).run.length} of ${last(f).want} wanted copies were running. Nobody gave the order to start one. Somebody only wrote down a number.`,
    W: 660, H: 300,
    params: [{ k: 'w', label: 'Copies you want', min: 1, max: 6, v: 3 }, { k: 'ev', label: 'What happens', type: 'text', v: 'x . + x x −' }],
    tips: [{ t: 'Copies die, and the wish changes.', set: { w: 3, ev: 'x . + x x −' }, play: true }, { t: 'Three copies die one after another.', set: { w: 3, ev: 'x x x' }, play: true }, { t: 'Only the wish changes.', set: { w: 2, ev: '+ + + − −' }, play: true }],
    code: { python: `while True:
@see     is_now = count_running()
@cmp     gap = wanted - is_now
@up     if gap > 0: start(gap)
@down     if gap < 0: stop(-gap)` },
    frames(p) {
      const ev = String(p.ev).replace(/-/g, '−').split(/[\s,]*/).filter(Boolean);
      if (!ev.length || ev.length > 12 || ev.some(e => !'x.+−'.includes(e))) throw new Error('Use only x, +, − and a dot, at most twelve of them.');
      let want = p.w, id = 0; let run = []; const fr = [];
      const add = (say, calc, line, o = {}) => fr.push({ want, run: run.map(r => ({ ...r })), say, calc, line, ...o });
      const act = () => {
        const gap = want - run.length;
        if (!gap) { add('The controller compares. Both numbers are equal, so it does nothing.', `${want} − ${run.length} = 0`, ['see', 'cmp']); return; }
        const was = run.length;
        if (gap > 0) { for (let i = 0; i < gap; i++) run.push({ id: ++id, nw: true }); add(`The controller sees ${was} and wants ${want}. It starts ${pl(gap, 'copy').replace('copys', 'copies')}.`, `${want} − ${was} = ${gap}`, ['cmp', 'up']); }
        else { run = run.slice(0, want); add(`The controller sees ${was} and wants ${want}. It stops ${-gap === 1 ? '1 copy' : -gap + ' copies'}.`, `${want} − ${was} = −${-gap}`, ['cmp', 'down']); }
        run.forEach(r => { r.nw = false; });
      };
      add(`You write down the wish: ${want}. No copy is running yet.`, `wanted = ${want}`, ''); act();
      for (const e of ev) {
        if (e === 'x') { if (!run.length) continue; const d = run.shift(); add(`Copy ${d.id} dies. Nobody is told about it.`, `running = ${run.length}`, 'see', { dead: d.id }); }
        else if (e === '+' || e === '−') { want = Math.max(0, Math.min(8, want + (e === '+' ? 1 : -1))); add(`You change the wish to ${want}. That is all you do.`, `wanted = ${want}`, ''); }
        else add('Some seconds pass, and nothing happens.', 'nothing new', '');
        act();
      }
      return fr;
    },
    paint(z, f) {
      FDZ.node(z, 14, 20, 190, 86, 'What should be', '', { col: 'purple', on: true }); t(z, String(f.want), 109, 70, { a: 'center', s: 30, b: true });
      FDZ.node(z, 456, 20, 190, 86, 'What is', '', { col: f.run.length === f.want ? 'green' : 'orange', on: true }); t(z, String(f.run.length), 551, 70, { a: 'center', s: 30, b: true });
      cell(z, 254, 44, 152, 40, f.run.length === f.want ? 'nothing to do' : f.run.length < f.want ? 'too few' : 'too many', f.run.length === f.want ? 'green' : 'orange', { on: true, s: 13 });
      MLZ.D.arrow(z.g, 208, 64, 250, 64, FDZ.col(z, 'ink2'), 2); MLZ.D.arrow(z.g, 452, 64, 410, 64, FDZ.col(z, 'ink2'), 2);
      f.run.forEach((r, i) => cell(z, 14 + i * 80, 160, 74, 60, 'copy ' + r.id, r.nw ? 'accent' : 'green', { on: r.nw, s: 12.5 }));
      if (f.dead) t(z, `copy ${f.dead} has died`, 330, 262, { a: 'center', s: 13.5, b: true, c: 'red' });
    }
  });

  CW.trace('sdrroll', {
    title: 'Changing four copies while customers come in',
    sub: 'Four copies of version 1 run, and version 2 shall replace them. Choose how many extra copies are allowed for a while, how many may be missing, and whether version 2 is broken so that it never becomes ready.',
    ask: 'How do you change the wheels of a car that must not stop?',
    rule: 'READY COPIES ≥ WANTED − MAY BE MISSING, ALL COPIES ≤ WANTED + EXTRA',
    take: f => { const l = last(f); return l.stuck ? `The change stopped by itself. ${pl(l.v1, 'old copy').replace('copys', 'copies')} went on serving, because no new one ever said that it was ready.` : `All four copies were replaced, and at every moment at least ${Math.min(...f.map(x => x.serve))} of them could serve.`; },
    W: 660, H: 310,
    params: [{ k: 's', label: 'Extra copies allowed', min: 0, max: 4, v: 1 }, { k: 'u', label: 'May be missing', min: 0, max: 3, v: 0 }, { k: 'b', label: 'Version 2 is broken', type: 'check', v: false }],
    tips: [{ t: 'One extra copy, none may be missing.', set: { s: 1, u: 0, b: false }, play: true }, { t: 'The new version is broken.', set: { s: 1, u: 0, b: true }, play: true }, { t: 'No extra copy, and one may be missing.', set: { s: 0, u: 1, b: false }, play: true }],
    frames(p) {
      const W = 4, fr = []; let v1 = W, warm = 0, v2 = 0;
      if (!p.s && !p.u) throw new Error('With no extra copy and none missing, nothing can move. Kubernetes refuses this setting as well.');
      const add = (say, calc, o = {}) => fr.push({ v1, warm, v2, serve: v1 + v2, lim: W + p.s, min: W - p.u, say, calc, ...o });
      add('Four copies of version 1 are serving.', 'ready = 4');
      for (let g = 0; g < 20 && v2 < W; g++) {
        const stop = Math.min(v1, Math.max(0, v1 + v2 - (W - p.u)));
        if (stop) { v1 -= stop; add(`${stop === 1 ? 'One old copy' : stop + ' old copies'} may go. ${v1 + v2} ready copies are still enough.`, `ready ${v1 + v2} ≥ ${W - p.u}`); }
        const start = Math.min(W - v2 - warm, W + p.s - v1 - v2 - warm);
        if (start > 0) { warm += start; add(`${start === 1 ? 'One new copy starts' : start + ' new copies start'}. ${start === 1 ? 'It gets' : 'They get'} no customers yet, because the readiness probe says no.`, `all ${v1 + v2 + warm} ≤ ${W + p.s}`); }
        if (warm) {
          if (p.b) { add('Time passes, and the new version never becomes ready. So no more old copies may go.', 'ready? no, wait', { stuck: true }); return fr; }
          v2 += warm; add(`${warm === 1 ? 'The new copy is ready and gets' : 'The new copies are ready and get'} customers from now on.`, `ready = ${v1} + ${v2} = ${v1 + v2}`); warm = 0;
        }
      }
      if (v1) { v1 = 0; add('The last old copy goes.', 'ready = 4'); }
      return fr;
    },
    paint(z, f) {
      const n = Math.max(f.lim, 4), w = Math.min(96, 632 / n), all = [...Array(f.v1).fill('v1'), ...Array(f.v2).fill('v2'), ...Array(f.warm).fill('warm')];
      t(z, `place for at most ${f.lim} copies`, 14, 20, { s: 12.5, b: true });
      for (let i = 0; i < n; i++) { const k = all[i]; cell(z, 14 + i * w, 36, w - 8, 88, k === 'warm' ? 'starting' : k === 'v1' ? 'version 1' : k ? 'version 2' : '', { v1: 'accent', v2: 'green', warm: 'orange' }[k] || '', { dash: k ? undefined : [4, 4], on: k === 'warm', s: 12.5 }); }
      SDZ.bar(z, 160, 168, 440, 24, f.serve / f.lim, { col: f.serve >= 4 ? 'green' : 'orange' }); t(z, 'can serve', 14, 180, { s: 12.5, b: true }); t(z, String(f.serve), 612, 180, { s: 15, b: true });
      SDZ.bar(z, 160, 204, 440, 24, f.min / f.lim, { col: 'purple' }); t(z, 'must be able to serve', 14, 216, { s: 12, b: true, w: 142 }); t(z, String(f.min), 612, 216, { s: 15, b: true });
      if (f.stuck) t(z, 'the rollout waits, and the old version serves', 330, 272, { a: 'center', s: 14, b: true, c: 'red' });
    }
  });
})();
