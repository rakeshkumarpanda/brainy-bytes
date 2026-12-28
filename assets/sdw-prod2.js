/* ===== System Design, section 7 Production: animations of chapters 7.5 (regions and recovery), 7.6 (containers),
   7.7 (compute and cost) and 7.8 (security and privacy). Chapters 7.1 to 7.4 use assets/sdw-prod.js, and this file
   does not need that one. All names begin with sdr. Helpers: SDZ, FDZ and PRZ2 below.
     PRZ2.t(z, text, x, y, o)               one line of text, middle aligned on y. o.a, o.s, o.b, o.c, o.w (fits into w)
     PRZ2.cell(z, x, y, w, h, text, col, o) a small coloured box with a centred label. o.on, o.s, o.dash
     PRZ2.pl(n, word)                       '1 server', '3 servers'
     PRZ2.dur(min)                          minutes as '45 min', '3 h 30 min' ===== */
const PRZ2 = (() => {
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
  const { t, cell, pl, dur, last } = PRZ2;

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
    take: f => { const l = last(f); return `${l.hurt} of 24 customers had no service, that is ${Math.round(l.hurt / 24 * 100)} percent. ${l.hurt === 24 ? 'There is one cell, so nothing stops the damage.' : 'Nobody repaired anything faster. The damage simply had a wall around it.'}`; },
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
  const { t, cell, pl, last } = PRZ2;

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
    code: { dockerfile: `# all: COPY . . comes first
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

/* ================================================================ 7.7 compute and cost */
(() => {
  const { t, cell, pl, last } = PRZ2;
  const usd = v => '$' + (v >= 100 ? String(Math.round(v)).replace(/\B(?=(\d{3})+$)/g, ',') : v.toFixed(2));

  CW.trace('sdrcold', {
    title: 'Who has to wait for a cold start',
    sub: 'A function handles one request in each environment at a time. Write the seconds at which requests arrive. A free warm environment is used again. If there is none, a new one must be started first.',
    ask: 'Most requests are quick. Why do a few of them take three seconds longer?',
    rule: 'NO FREE WARM ENVIRONMENT = COLD START',
    take: f => { const l = last(f); return `${l.cold} of ${l.n} requests met a cold start. It hits the first one after a pause, and everybody who comes in a crowd.`; },
    W: 660, H: 340,
    params: [{ k: 'a', label: 'Requests arrive at second', type: 'text', v: '0 0 1 3 20 40 41' }, { k: 'd', label: 'Work (s)', min: 1, max: 6, v: 2 }, { k: 'c', label: 'Cold start (s)', min: 1, max: 6, v: 3 }, { k: 'k', label: 'Kept warm (s)', min: 5, max: 60, step: 5, v: 15 }],
    tips: [{ t: 'A small crowd, and then long pauses.', set: { a: '0 0 1 3 20 40 41', d: 2, c: 3, k: 15 }, play: true }, { t: 'One request every six seconds.', set: { a: '0 6 12 18 24 30', d: 2, c: 3, k: 15 }, play: true }, { t: 'Six at the same moment.', set: { a: '0 0 0 0 0 0', d: 2, c: 3, k: 15 }, play: true }],
    frames(p) {
      const at = String(p.a).split(/[\s,]+/).filter(Boolean).map(Number);
      if (!at.length || at.length > 9 || at.some(v => !(Number.isInteger(v) && v >= 0 && v <= 60))) throw new Error('Write 1 to 9 whole numbers from 0 to 60.');
      at.sort((a, b) => a - b);
      const env = [], bars = [], fr = []; let cold = 0; const T = Math.max(20, last(at) + p.d + p.c + 4);
      const add = (say, calc) => fr.push({ env: env.map(e => ({ ...e })), bars: bars.slice(), T, cold, n: at.length, p, say, calc });
      add('The platform has nothing running for you. This costs nothing.', 'environments = 0');
      at.forEach((s, i) => {
        const free = env.map((e, k) => [k, e.end]).filter(([, e]) => e <= s && s - e <= p.k).sort((a, b) => b[1] - a[1])[0];
        if (free) { const k = free[0]; bars.push({ i, k, s, w: s, e: s + p.d }); env[k].end = s + p.d; add(`Request ${i + 1} at second ${s} finds environment ${k + 1} warm and free. It starts at once.`, `${i + 1}: ${p.d} s`); }
        else { env.push({ end: s + p.c + p.d }); cold++; bars.push({ i, k: env.length - 1, s, w: s + p.c, e: s + p.c + p.d }); add(`Request ${i + 1} at second ${s} finds ${env.length > 1 ? 'no free warm environment' : 'nothing'}. Number ${env.length} is started for it, and it waits.`, `${i + 1}: ${p.c} + ${p.d} = ${p.c + p.d} s`); }
      });
      return fr;
    },
    paint(z, f) {
      const n = Math.max(f.env.length, 1), h = Math.min(40, 230 / n), X = v => 120 + v * 520 / f.T, step = f.T > 40 ? 10 : 5;
      for (let v = 0; v <= f.T; v += step) { MLZ.D.line(z.g, X(v), 30, X(v), 40 + n * h, z.col.line, 0.8, [2, 5]); t(z, v + ' s', X(v), 18, { a: 'center', s: 10.5, c: 'ink2' }); }
      if (!f.env.length) t(z, 'no environment is running', 330, 120, { a: 'center', s: 14 });
      f.env.forEach((e, k) => { t(z, 'environment ' + (k + 1), 8, 38 + k * h + h / 2 - 2, { s: 11.5, b: true }); const w = f.bars.filter(b => b.k === k), l = last(w); MLZ.rr(z.g, X(l.e), 40 + k * h + 4, Math.max(2, X(Math.min(f.T, l.e + f.p.k)) - X(l.e)), h - 14, 4, { fill: FDZ.tint(z, 'purple', 0.14) }); });
      f.bars.forEach((b, i) => { const y = 38 + b.k * h, on = i === f.bars.length - 1; if (b.w > b.s) cell(z, X(b.s), y, X(b.w) - X(b.s), h - 7, 'cold', 'red', { on, s: 10.5 }); cell(z, X(b.w), y, Math.max(12, X(b.e) - X(b.w)), h - 7, b.i + 1, 'green', { on, s: 11 }); });
      cell(z, 14, 288, 16, 14, '', 'red'); t(z, 'starting', 36, 296, { s: 11.5 }); cell(z, 110, 288, 16, 14, '', 'green'); t(z, 'working', 132, 296, { s: 11.5 }); cell(z, 206, 288, 16, 14, '', 'purple'); t(z, 'kept warm', 228, 296, { s: 11.5 });
      t(z, `cold starts: ${f.cold} of ${f.bars.length}`, 640, 296, { a: 'right', s: 14, b: true, c: f.cold ? 'red' : 'ink' });
    }
  });

  const GBS = 0.0000166667, REQ = 0.2 / 1e6, MONTH = 730 * 3600, BOX = (0.000011244 + 2 * 0.000001235) * MONTH;
  CW.trace('sdreven', {
    title: 'Paid by the request or paid by the hour',
    sub: 'The same service, once as a function and once as containers with 1 core and 2 GB. Two containers always run, for safety. Prices of AWS for N. Virginia, read on 25 December 2026, without the free amount.',
    ask: 'A taxi or a car of your own. At which number of trips does it change?',
    rule: 'FUNCTION: COST GROWS WITH REQUESTS. CONTAINER: COST GROWS IN STEPS',
    take: f => { const x = f.filter(q => q.r).find(q => q.fn > q.box); return x ? `At ${x.r} ${x.r === 1 ? 'request' : 'requests'} per second the containers were cheaper for the first time. Below that you pay for machines that mostly wait.` : 'In this range the function stayed cheaper all the time.'; },
    W: 660, H: 330,
    params: [{ k: 'ms', label: 'Time of a request (ms)', min: 50, max: 1000, step: 50, v: 100 }, { k: 'gb', label: 'Memory of the function (GB)', min: 0.5, max: 4, step: 0.5, v: 1 }, { k: 'q', label: 'Requests a container handles at once', min: 1, max: 100, step: 1, v: 20 }],
    tips: [{ t: 'Short requests that mostly wait for a database.', set: { ms: 100, gb: 1, q: 20 }, play: true }, { t: 'Requests of one second.', set: { ms: 1000, gb: 1, q: 20 }, play: true }, { t: 'Heavy calculating, so a container can do only one at a time.', set: { ms: 500, gb: 1, q: 1 }, play: true }],
    frames(p) {
      const fr = [], rows = [], one = p.ms / 1000 * p.gb * GBS + REQ;
      fr.push({ rows: [], say: `One million requests cost ${usd(one * 1e6)} as a function. One container costs ${usd(BOX)} per month.`, calc: [`${p.ms / 1000} s × ${p.gb} GB = ${SDZ.r(p.ms / 1000 * p.gb, 3)} GB-s`, `1 million: ${usd(one * 1e6)}`] });
      for (const r of [0.1, 1, 5, 20, 50, 200]) {
        const fn = r * MONTH * one, k = Math.max(2, Math.ceil(r * p.ms / 1000 / p.q)), box = k * BOX; rows.push({ r, fn, box, k });
        fr.push({ rows: rows.slice(), r, fn, box, say: `At ${r} ${r === 1 ? 'request' : 'requests'} per second, the function costs ${usd(fn)} per month. ${pl(k, 'container')} would cost ${usd(box)}.`, calc: `${r}/s: ${usd(fn)} or ${usd(box)}` });
      }
      return fr;
    },
    paint(z, f) {
      t(z, 'requests per second', 14, 18, { s: 11.5, c: 'ink2' }); t(z, 'dollars per month', 640, 18, { a: 'right', s: 11.5, c: 'ink2' });
      const mx = Math.log10(20000), W = v => Math.max(4, Math.log10(Math.max(1.1, v)) / mx * 400);
      f.rows.forEach((q, i) => { const y = 34 + i * 44, on = i === f.rows.length - 1; t(z, String(q.r), 90, y + 18, { a: 'right', s: 14, b: true });
        cell(z, 104, y, W(q.fn), 17, '', q.fn <= q.box ? 'green' : 'orange', { on }); t(z, 'function ' + usd(q.fn), 112 + W(q.fn), y + 9, { s: 11.5, b: on });
        cell(z, 104, y + 19, W(q.box), 17, '', q.box < q.fn ? 'green' : 'accent', { on }); t(z, `${pl(q.k, 'container')} ${usd(q.box)}`, 112 + W(q.box), y + 28, { s: 11.5, b: on }); });
      if (f.rows.length) t(z, 'The bars grow tenfold with each equal step, so read the numbers.', 330, 314, { a: 'center', s: 11.5, c: 'ink2' });
      else t(z, 'One line for each amount of traffic will appear here.', 330, 160, { a: 'center', s: 13, c: 'ink2' });
    }
  });

  CW.trace('sdrsignal', {
    title: 'Which number should start more workers',
    sub: 'Each worker does 10 jobs per minute. Write how many new jobs arrive in each minute. The rule looks once per minute, and a new worker needs some minutes until it helps. Choose what the rule looks at.',
    ask: 'All workers are 100 percent busy. How many more do you need: one, or ten?',
    rule: 'A FULL METER CANNOT SHOW HOW FAR YOU ARE BEHIND',
    take: f => { const l = last(f); return `At the worst moment ${l.worst} jobs were left over, and at most ${l.max} workers were ordered. ${l.how === 'cpu' ? 'Processor use stops at 100 percent, so the rule felt its way up in steps and then went much too far.' : 'The length of the queue says how much work is left, so the rule could calculate the number.'}`; },
    W: 660, H: 340,
    params: [{ k: 'a', label: 'New jobs in each minute', type: 'text', v: '20 20 100 100 100 100 100 20 20 20' }, { k: 'how', label: 'The rule looks at', type: 'select', v: 'cpu', opts: [['cpu', 'Processor use, goal 70 percent'], ['q', 'Queue, goal: empty within 2 minutes']] }, { k: 'd', label: 'Minutes until a new worker helps', min: 0, max: 4, v: 1 }],
    tips: [{ t: 'The rule looks at the processor.', set: { a: '20 20 100 100 100 100 100 20 20 20', how: 'cpu', d: 1 }, play: true }, { t: 'The rule looks at the queue.', set: { a: '20 20 100 100 100 100 100 20 20 20', how: 'q', d: 1 }, play: true }, { t: 'The queue again, but workers come after three minutes.', set: { a: '20 20 100 100 100 100 100 20 20 20', how: 'q', d: 3 }, play: true }],
    frames(p) {
      const a = String(p.a).split(/[\s,]+/).filter(Boolean).map(Number);
      if (!a.length || a.length > 14 || a.some(v => !(Number.isInteger(v) && v >= 0 && v <= 300))) throw new Error('Write 1 to 14 whole numbers from 0 to 300.');
      let act = 3, pend = [], q = 0, worst = 0, max = 3; const fr = [], h = [];
      fr.push({ h: [], how: p.how, worst, max, say: 'Three workers are running, and the queue is empty.', calc: '3 × 10 = 30 jobs per minute' });
      a.forEach((n, m) => {
        act += pend.filter(x => x.at <= m).reduce((s, x) => s + x.n, 0); pend = pend.filter(x => x.at > m);
        const cap = act * 10, cpu = Math.min(100, Math.round((q + n) / cap * 100)), before = q; q = Math.max(0, q + n - cap); worst = Math.max(worst, q);
        const total = act + pend.reduce((s, x) => s + x.n, 0), want = Math.max(3, p.how === 'cpu' ? Math.ceil(total * cpu / 70) : Math.ceil((n + q / 2) / 10));
        h.push({ n, act, q, cpu });
        let say = `Minute ${m + 1}: ${n} new jobs, and ${act} workers can do ${cap}. ${q ? `${q} jobs are left over.` : 'Nothing is left over.'}`, c = p.how === 'cpu' ? `${total} × ${cpu} ÷ 70 → ${want}` : `(${n} + ${q} ÷ 2) ÷ 10 → ${want}`;
        if (want > total) { pend.push({ at: m + 1 + p.d, n: want - total }); say += ` The rule wants ${want} workers and starts ${want - total}.`; } else if (want < total && !pend.length) { act = want; say += ` The rule wants only ${want}.`; }
        max = Math.max(max, act + pend.reduce((s, x) => s + x.n, 0));
        fr.push({ h: h.slice(), how: p.how, worst, max, say, calc: c, before });
      });
      return fr;
    },
    paint(z, f) {
      const n = Math.max(f.h.length, 10), w = 560 / n, mq = Math.max(100, ...f.h.map(x => x.q)), ma = Math.max(8, ...f.h.map(x => x.act));
      t(z, 'jobs left', 6, 90, { s: 11.5, b: true }); t(z, 'workers', 6, 224, { s: 11.5, b: true });
      MLZ.D.line(z.g, 80, 150, 650, 150, z.col.line, 1); MLZ.D.line(z.g, 80, 280, 650, 280, z.col.line, 1);
      f.h.forEach((x, i) => { const X = 84 + i * w, on = i === f.h.length - 1, a = x.q / mq * 104, b = x.act / ma * 80;
        if (x.q) cell(z, X, 150 - a, w - 5, Math.max(3, a), '', 'red', { on }); t(z, String(x.q), X + w / 2 - 2, 140 - a, { a: 'center', s: 11, b: true, c: x.q ? 'red' : 'ink2' });
        cell(z, X, 280 - b, w - 5, b, '', 'accent', { on }); t(z, String(x.act), X + w / 2 - 2, 270 - b, { a: 'center', s: 11, b: true }); t(z, x.cpu + '%', X + w / 2 - 2, 168, { a: 'center', s: 10.5, c: x.cpu >= 100 ? 'red' : 'ink2' }); t(z, '+' + x.n, X + w / 2 - 2, 294, { a: 'center', s: 10.5, c: 'ink2' }); });
      t(z, 'busy', 6, 168, { s: 10.5, c: 'ink2' }); t(z, 'new jobs', 6, 294, { s: 10.5, c: 'ink2' });
      t(z, `most jobs left over so far: ${f.worst}`, 330, 322, { a: 'center', s: 14, b: true });
    }
  });

  CW.trace('sdrcommit', {
    title: 'How many machines should you promise to take',
    sub: 'The bars show how many machines a shop needs during one day. A machine costs 10 cents per hour. If you promise for a year to pay for some of them all the time, those become cheaper.',
    ask: 'A season ticket is cheaper for each trip. But do you travel every day?',
    rule: 'A PROMISE PAYS WHEN THE MACHINE IS USED MORE THAN 1 − DISCOUNT OF THE TIME',
    take: f => { const l = last(f); return `With ${l.c} promised machines the day costs ${usd(l.sum)}, and without a promise it would be ${usd(l.none)}. ${l.idle} promised hours were paid and not used.`; },
    W: 660, H: 330,
    params: [{ k: 'c', label: 'Machines you promise to take', min: 0, max: 12, v: 6 }, { k: 'd', label: 'Discount in percent', min: 10, max: 70, step: 5, v: 40 }],
    tips: [{ t: 'Nothing is promised.', set: { c: 0, d: 40 }, play: true }, { t: 'Six are promised, half of the peak.', set: { c: 6, d: 40 }, play: true }, { t: 'Everything is promised, up to the peak.', set: { c: 12, d: 40 }, play: true }],
    frames(p) {
      const L = [4, 3, 3, 5, 8, 10, 12, 12, 11, 9, 7, 5], fr = [], pr = 0.1 * (1 - p.d / 100), none = L.reduce((s, v) => s + v, 0) * 0.2; let sum = 0, idle = 0;
      fr.push({ L, k: 0, c: p.c, sum, none, idle, say: `A promised machine costs ${SDZ.r(pr * 100)} cents per hour, used or not. An extra one costs 10 cents.`, calc: `10 × (1 − ${p.d / 100}) = ${SDZ.r(pr * 100)} cents` });
      L.forEach((v, i) => { const a = p.c * pr * 2, b = Math.max(0, v - p.c) * 0.2, u = Math.max(0, p.c - v) * 2; sum += a + b; idle += u;
        fr.push({ L, k: i + 1, c: p.c, sum, none, idle, say: `From ${i * 2} to ${i * 2 + 2} o'clock ${pl(v, 'machine')} are needed. ${v > p.c ? `${v - p.c} of them ${v - p.c === 1 ? 'is' : 'are'} rented at the full price.` : u ? `${pl(p.c - v, 'promised machine')} ${p.c - v === 1 ? 'has' : 'have'} nothing to do and ${p.c - v === 1 ? 'is' : 'are'} paid all the same.` : 'The promise fits exactly.'}`, calc: `${usd(a)} + ${usd(b)}, sum ${usd(sum)}` }); });
      return fr;
    },
    paint(z, f) {
      const Y = v => 250 - v * 17; f.L.forEach((v, i) => {
        const x = 60 + i * 49, d = i < f.k, on = i === f.k - 1;
        if (!d) { MLZ.rr(z.g, x, Y(v), 43, 250 - Y(v), 4, { stroke: z.col.line, w: 1, dash: [3, 3] }); return; }
        const u = Math.min(v, f.c); if (u) cell(z, x, Y(u), 43, 250 - Y(u), u, 'green', { on }); if (v > f.c) cell(z, x, Y(v), 43, Y(f.c) - Y(v), v - f.c, 'orange', { on }); if (f.c > v) cell(z, x, Y(f.c), 43, Y(v) - Y(f.c), '', 'red', { dash: [3, 3] });
      });
      for (let i = 0; i <= 12; i += 3) t(z, i * 2 + ':00', 58 + i * 49, 264, { a: 'center', s: 10.5, c: 'ink2' });
      if (f.c) { MLZ.D.line(z.g, 50, Y(f.c), 652, Y(f.c), FDZ.col(z, 'purple'), 2.4); t(z, 'promise', 4, Y(f.c), { s: 11, b: true, c: 'purple' }); }
      t(z, 'green: promised and used, orange: rented as needed, red: paid for nothing', 330, 286, { a: 'center', s: 11.5, c: 'ink2', w: 630 });
      t(z, `cost so far ${usd(f.sum)}`, 330, 312, { a: 'center', s: 14.5, b: true });
    }
  });

  CW.trace('sdrpath', {
    title: 'What the way of the data costs',
    sub: 'Pictures travel from the store to the app, then through a cache in another building, and then to the customers. Every stretch has a price for each GB. Prices of AWS for N. Virginia, as named in the text.',
    ask: 'You pay for machines and for storage. What else is on the bill?',
    rule: 'COST = GB × THE SUM OF ALL STRETCHES THAT HAVE A PRICE',
    take: f => { const l = last(f); return `Moving the data costs ${usd(l.sum)} per month. The way to the customers is the largest part, and the way through your own rooms is the easiest one to save.`; },
    W: 660, H: 320,
    params: [{ k: 'g', label: 'GB per month', min: 500, max: 20000, step: 500, v: 10000 }, { k: 'nat', label: 'The way to the store leads through a NAT gateway', type: 'check', v: true }, { k: 'az', label: 'The cache is in another zone', type: 'check', v: true }, { k: 'z', label: 'Smaller pictures, half the size', type: 'check', v: false }],
    tips: [{ t: 'Nobody has thought about the way.', set: { g: 10000, nat: true, az: true, z: false }, play: true }, { t: 'A direct way to the store, and the cache next door.', set: { g: 10000, nat: false, az: false, z: false }, play: true }, { t: 'And now half the size as well.', set: { g: 10000, nat: false, az: false, z: true }, play: true }],
    frames(p) {
      const g = p.z ? p.g / 2 : p.g, fr = []; let sum = 0; const legs = [];
      const add = (say, calc) => fr.push({ legs: legs.slice(), g, sum, p, say, calc });
      add(`${g.toLocaleString('en-US')} GB leave the store each month.${p.z ? ' Smaller pictures have already halved the amount.' : ''}`, p.z ? `${p.g} ÷ 2 = ${g} GB` : `${g} GB`);
      for (const [n, c, say] of [[p.nat ? 'through NAT' : 'direct way', p.nat ? 0.045 : 0, p.nat ? 'The first stretch goes through a NAT gateway, which takes 4.5 cents for each GB.' : 'The app reaches the store by a direct way inside the region, and this stretch is free.'],
        [p.az ? 'other zone' : 'same zone', p.az ? 0.02 : 0, p.az ? 'The cache is in another zone. Each direction costs 1 cent, so 2 cents for the way there and back.' : 'The cache is in the same zone. This stretch is free.'], ['internet', 0.09, 'The way out to the customers costs 9 cents for each GB in the first price step.']]) { sum += g * c; legs.push([n, c]); add(say, `${g} × ${c} = ${usd(g * c)}`); }
      return fr;
    },
    paint(z, f) {
      const N = [['Store', 10], ['App', 180], ['Cache', 350], ['Customers', 520]], b = N.map(([n, x]) => { cell(z, x, 90, 130, 60, n, 'accent', { s: 14 }); return { x }; });
      f.legs.forEach(([n, c], i) => { const on = i === f.legs.length - 1; MLZ.D.arrow(z.g, b[i].x + 130, 120, b[i + 1].x, 120, FDZ.col(z, c ? 'orange' : 'green'), on ? 4 : 2.4); t(z, n, b[i].x + 150, 56, { a: 'center', s: 12, b: true }); cell(z, b[i].x + 95, 172, 110, 34, c ? usd(f.g * c) : 'free', c ? 'orange' : 'green', { on, s: 13 }); });
      t(z, `${f.g.toLocaleString('en-US')} GB each month`, 330, 24, { a: 'center', s: 12.5, c: 'ink2' });
      SDZ.bar(z, 60, 232, 540, 22, f.sum / 3200, { col: 'orange' }); t(z, `moving the data: ${usd(f.sum)} per month`, 330, 284, { a: 'center', s: 15, b: true });
    }
  });
})();

/* ================================================================ 7.8 security and privacy */
(() => {
  const { t, cell, pl, last } = PRZ2;
  const line = (z, a, b, c, w = 2) => MLZ.D.arrow(z.g, a[0], a[1], b[0], b[1], FDZ.col(z, c), w);

  const ST = {
    s: ['Spoofing', 'somebody pretends to be another', 'proof of identity'], t: ['Tampering', 'data is changed on the way or at rest', 'signatures, narrow rights'],
    r: ['Repudiation', 'somebody denies what he did', 'a log nobody can rewrite'], i: ['Information disclosure', 'data reaches the wrong eyes', 'encryption, less data'],
    d: ['Denial of service', 'the service is made useless', 'limits and quotas'], e: ['Elevation of privilege', 'somebody gains rights he should not have', 'check at the last door']
  };
  const WHO = { person: 'sr', process: 'stride', store: 'trid', flow: 'tid' };
  CW.trace('sdrstride', {
    title: 'Six questions for one part of the picture',
    sub: 'A small shop: a customer, an app, a database, and the line between customer and app. Choose one part. The six kinds of threats are asked in order, and only those that fit this kind of part stay.',
    ask: 'You look at a drawing of your system. How do you find what can go wrong, without waiting for an idea?',
    rule: 'ASK SIX FIXED QUESTIONS AT EACH PART',
    take: f => { const l = last(f); return `${l.hits.length} of the six questions fit this part. Each answer is one line for your list: threat, measure, and who takes care of it.`; },
    W: 660, H: 340,
    params: [{ k: 'x', label: 'Part of the system', type: 'select', v: 'flow', opts: [['person', 'Customer'], ['flow', 'Line from customer to app'], ['process', 'App'], ['store', 'Database']] }],
    tips: [{ t: 'Data that is on its way.', set: { x: 'flow' }, play: true }, { t: 'A running program meets all six.', set: { x: 'process' }, play: true }, { t: 'A store of data.', set: { x: 'store' }, play: true }],
    frames(p) {
      const hits = [], out = [], fr = [{ x: p.x, hits: [], out: [], say: 'This is the drawing. The dashed frame is the trust boundary: inside it is what you run yourself.', calc: 'parts: 4, questions: 6' }];
      for (const k of 'stride') { const ok = WHO[p.x].includes(k), [n, a, m] = ST[k]; (ok ? hits : out).push(k); fr.push({ x: p.x, k, ok, hits: hits.slice(), out: out.slice(), say: ok ? `${n} fits: ${a}. Against it helps: ${m}.` : `${n} is not a question for this kind of part. We go on.`, calc: `${n}: ${ok ? 'yes' : 'no'}` }); }
      return fr;
    },
    paint(z, f) {
      MLZ.rr(z.g, 262, 26, 384, 104, 10, { stroke: FDZ.col(z, 'purple'), w: 1.6, dash: [6, 4] }); t(z, 'your system', 640, 16, { a: 'right', s: 11, b: true, c: 'purple' });
      const part = (x, n, k) => cell(z, x, 48, 130, 60, n, f.x === k ? 'orange' : 'accent', { on: f.x === k, s: 14 });
      part(14, 'Customer', 'person'); part(290, 'App', 'process'); part(500, 'Database', 'store');
      line(z, [144, 78], [290, 78], f.x === 'flow' ? 'orange' : 'accent', f.x === 'flow' ? 5 : 2); line(z, [420, 78], [500, 78], 'accent'); t(z, 'order', 203, 62, { a: 'center', s: 11.5, b: true });
      [...'stride'].forEach((k, i) => { const X = 14 + (i % 3) * 214, Y = 152 + Math.floor(i / 3) * 84, d = f.hits.includes(k), o = f.out.includes(k), now = f.k === k;
        cell(z, X, Y, 204, 28, ST[k][0], d ? 'red' : o ? '' : 'accent', { on: now, s: 12, dash: o ? [3, 3] : undefined });
        t(z, d ? ST[k][2] : o ? 'not here' : 'not asked yet', X + 102, Y + 45, { a: 'center', s: 11.5, w: 200, c: d ? 'green' : 'ink2', b: d }); });
    }
  });

  CW.trace('sdrenv', {
    title: 'A box for the letter, and a safe for the key',
    sub: 'Every record gets a data key of its own. A master key, which never leaves the safe, locks the data keys. Watch what lies in the database at the end, and what has to be done when the master key is replaced.',
    ask: 'The key must not lie beside the data. But a million records need a million keys. Where do they go?',
    rule: 'DATA KEY LOCKS THE DATA. MASTER KEY LOCKS THE DATA KEY',
    take: f => { const l = last(f); return l.rot ? `A new master key meant wrapping ${pl(l.n, 'small key')} again. The ${l.gb} GB of data were not touched.` : 'A thief with the whole database holds locked letters and locked keys. What he needs is in the safe.'; },
    W: 660, H: 340,
    params: [{ k: 'n', label: 'Records', min: 1, max: 5, v: 3 }, { k: 'gb', label: 'Data in each record (GB)', min: 1, max: 100, v: 20 }, { k: 'rot', label: 'Then replace the master key', type: 'check', v: true }],
    tips: [{ t: 'Three records, and then a new master key.', set: { n: 3, gb: 20, rot: true }, play: true }, { t: 'Only store them.', set: { n: 3, gb: 20, rot: false }, play: true }, { t: 'Five large records.', set: { n: 5, gb: 100, rot: true }, play: true }],
    frames(p) {
      const R = [], fr = [], gb = p.n * p.gb; let m = 1; const add = (say, calc, o = {}) => fr.push({ R: R.map(r => ({ ...r })), m, n: p.n, gb, rot: p.rot, say, calc, ...o });
      add('The safe holds the master key M1. It never gives the key away. It only locks and unlocks small things that are handed in.', 'safe: M1');
      for (let i = 1; i <= p.n; i++) {
        R.push({ i, s: 0, v: 1 }); add(`The app gets a fresh data key K${i} from the safe, once open and once locked with M1.`, `K${i} and M1(K${i})`, { now: i, open: true });
        R[i - 1].s = 1; add(`It locks record ${i} with K${i}, forgets the open key, and stores the locked key beside the record.`, `K${i}(record ${i}) + M1(K${i})`, { now: i });
      }
      if (p.rot) { m = 2; add('A year later the safe makes a new master key, M2. New records will use it.', 'safe: M1, M2');
        for (let i = 1; i <= p.n; i++) { R[i - 1].v = 2; add(`The locked key of record ${i} goes into the safe and comes back locked with M2. The record stays as it is.`, `M1(K${i}) → M2(K${i})`, { now: i }); }
        add('Every small key is wrapped anew. M1 is no longer needed for these records.', `${p.n} keys × 32 bytes, ${gb} GB untouched`); }
      return fr;
    },
    paint(z, f) {
      MLZ.rr(z.g, 14, 30, 190, 268, 12, { stroke: FDZ.col(z, 'purple'), w: 3 }); t(z, 'the safe', 109, 50, { a: 'center', s: 13, b: true, c: 'purple' });
      cell(z, 44, 84, 130, 42, 'M1', 'purple', { on: f.m === 1, s: 15 }); if (f.m === 2) cell(z, 44, 144, 130, 42, 'M2', 'orange', { on: true, s: 15 });
      t(z, 'locks and unlocks', 109, 236, { a: 'center', s: 11.5, c: 'ink2' }); t(z, 'notes every use', 109, 256, { a: 'center', s: 11.5, c: 'ink2' });
      t(z, 'the database', 436, 16, { a: 'center', s: 13, b: true }); if (!f.R.length) t(z, 'empty', 436, 150, { a: 'center', s: 13, c: 'ink2' });
      f.R.forEach((r, i) => { const y = 34 + i * 54, on = f.now === r.i; cell(z, 236, y, 190, 42, r.s ? `record ${r.i}, locked with K${r.i}` : `record ${r.i}, still open`, r.s ? 'green' : 'red', { on, s: 12 });
        cell(z, 446, y, 190, 42, `K${r.i}, locked with M${r.v}`, r.v === 2 ? 'orange' : 'purple', { on, s: 12 }); });
      t(z, f.open ? 'For a moment the open data key is in the memory of the app.' : 'No open key is stored anywhere outside the safe.', 330, 322, { a: 'center', s: 12, b: true, c: f.open ? 'red' : 'ink2' });
    }
  });

  CW.trace('sdrrotate', {
    title: 'Changing a password while the shop is open',
    sub: 'Several copies of a service use one password for the database. They read the new one at different times. Choose for how many minutes both the old and the new one are valid, and look at who is locked out.',
    ask: 'The password must be changed today. Who is still using the old one?',
    rule: 'ADD THE NEW ONE, WAIT UNTIL ALL USE IT, THEN REMOVE THE OLD ONE',
    take: f => { const l = last(f); return l.bad ? `There were ${l.bad} failed minutes. The old password was gone before everybody had the new one.` : 'Nobody was locked out, because for a while both passwords were valid.'; },
    W: 660, H: 320,
    params: [{ k: 'n', label: 'Copies of the service', min: 2, max: 6, v: 4 }, { k: 'w', label: 'Minutes in which both are valid', min: 0, max: 6, v: 0 }],
    tips: [{ t: 'The old one stops at once.', set: { n: 4, w: 0 }, play: true }, { t: 'Both are valid for two minutes.', set: { n: 4, w: 2 }, play: true }, { t: 'Both are valid until everybody has changed.', set: { n: 4, w: 4 }, play: true }],
    frames(p) {
      const fr = []; let bad = 0; const mk = m => Array.from({ length: p.n }, (_, i) => ({ v: m >= 0 && i < m ? 2 : 1 }));
      fr.push({ C: mk(-1), bad, a: true, b: false, m: null, say: 'All copies use the old password, and only this one is valid.', calc: 'valid: old' });
      for (let m = 0; m <= p.n; m++) { const C = mk(m), a = m < p.w, no = C.filter(c => c.v === 1 && !a).length; C.forEach(c => { c.no = c.v === 1 && !a; }); bad += no;
        fr.push({ C, bad, a, b: true, m, say: `${m === 0 ? 'The new password is made.' : `Copy ${m} has read the new password.`} ${a ? 'The old one is valid as well.' : no ? `The old one is no longer valid, and ${no} ${no === 1 ? 'copy is' : 'copies are'} locked out.` : 'The old one is switched off, and nobody misses it.'}`, calc: `minute ${m}: ${no} locked out, sum ${bad}` }); }
      return fr;
    },
    paint(z, f) {
      t(z, f.m === null ? 'before the change' : 'minute ' + f.m, 330, 18, { a: 'center', s: 13, b: true });
      const n = f.C.length, w = Math.min(120, 620 / n - 8), x0 = 330 - (n * (w + 8) - 8) / 2;
      f.C.forEach((c, i) => { const x = x0 + i * (w + 8); cell(z, x, 42, w, 48, 'copy ' + (i + 1), c.no ? 'red' : 'green', { on: c.no, s: 12.5 }); cell(z, x + 8, 98, w - 16, 26, c.v === 1 ? 'old' : 'new', c.v === 1 ? 'purple' : 'orange', { s: 12 }); t(z, c.no ? 'refused' : 'works', x + w / 2, 142, { a: 'center', s: 11.5, b: true, c: c.no ? 'red' : 'green' }); });
      MLZ.rr(z.g, 150, 176, 360, 84, 10, { stroke: z.col.line, w: 1.4 }); t(z, 'the database accepts', 330, 194, { a: 'center', s: 12, b: true });
      cell(z, 176, 212, 140, 34, f.a ? 'old password' : 'old: switched off', f.a ? 'purple' : '', { s: 12, dash: f.a ? undefined : [3, 3] }); cell(z, 344, 212, 140, 34, f.b ? 'new password' : 'new: not made yet', f.b ? 'orange' : '', { s: 12, dash: f.b ? undefined : [3, 3] });
      t(z, `failed minutes so far: ${f.bad}`, 330, 294, { a: 'center', s: 14, b: true, c: f.bad ? 'red' : 'ink' });
    }
  });

  const LINKS = [['source', 'Source'], ['build', 'Build'], ['store', 'Registry'], ['run', 'Live']];
  const CASES = { none: ['Nothing bad happens', -1], dep: ['A library in the build is replaced by a bad one', 1], build: ['Somebody builds on his own laptop', 1], store: ['The finished image is replaced in the registry', 2] };
  CW.trace('sdrchain', {
    title: 'From the source to the live system',
    sub: 'Code goes through four stations. Choose what goes wrong on the way and which checks you have. The checks are a list of fingerprints for libraries, and a signed note from the build that the live system reads.',
    ask: 'Your code is clean. Is the program that runs in the evening really made from it?',
    rule: 'EACH STATION CHECKS WHAT IT RECEIVES',
    take: f => { const l = last(f); return l.stop !== null ? `The check at "${LINKS[l.stop][1]}" stopped it. Without a check, each station trusts the one before.` : l.dirty ? 'Something foreign is live, and nothing gave a warning.' : 'A clean program went through. The checks cost it a second.'; },
    W: 660, H: 330,
    params: [{ k: 'c', label: 'What goes wrong', type: 'select', v: 'store', opts: Object.entries(CASES).map(([k, v]) => [k, v[0]]) }, { k: 'lock', label: 'Fingerprints of the libraries are checked', type: 'check', v: false }, { k: 'sig', label: 'Live system demands a signed note from the build', type: 'check', v: false }],
    tips: [{ t: 'An image is replaced, and nobody checks.', set: { c: 'store', lock: false, sig: false }, play: true }, { t: 'The same, with a signed note.', set: { c: 'store', lock: false, sig: true }, play: true }, { t: 'A bad library, and only the signed note.', set: { c: 'dep', lock: false, sig: true }, play: true }, { t: 'A bad library, and the fingerprints are checked.', set: { c: 'dep', lock: true, sig: true }, play: true }],
    frames(p) {
      const fr = []; let dirty = false, stop = null, note = false; const add = (at, say, calc) => fr.push({ at, dirty, stop, note, p, say, calc });
      add(0, 'The code was read by a second person and is clean.', 'source: ok');
      if (p.c === 'dep') { if (p.lock) { stop = 1; add(1, 'The build fetches a library. Its fingerprint is not the one on the list, so the build ends here.', 'fingerprint: differs'); return fr; } dirty = true; add(1, 'The build fetches a library that was replaced last night. Nobody compares, and it goes into the image.', 'fingerprint: not checked'); }
      else if (p.c === 'build') { dirty = true; add(1, 'Somebody builds on his laptop, with a change that nobody has read. No build server is involved.', 'build: laptop'); }
      else add(1, 'The build server makes the image from exactly this code.', 'build: ok');
      note = p.c !== 'build'; if (p.sig) add(1, note ? 'The build server writes a note: this image, from this code, built here. It signs the note.' : 'A laptop does not have the signing key of the build server. There is no note.', note ? 'note: signed' : 'note: missing');
      if (p.c === 'store') { dirty = true; add(2, 'In the registry the image is replaced by another one with the same name.', 'fingerprint of the image: new'); } else add(2, 'The image lies in the registry.', 'registry: ok');
      if (p.sig && p.c !== 'none' && p.c !== 'dep') { stop = 3; add(3, p.c === 'store' ? 'The signed note names another fingerprint than the one of this image. The live system refuses it.' : 'There is no signed note for this image. The live system refuses it.', 'note and image: no match'); return fr; }
      add(3, dirty ? (p.sig ? 'The note is genuine: the build server really built this. It says nothing about the bad library inside. The image starts.' : 'The live system knows only the name of the image, and the name is right. The image starts.') : 'The image starts, and it is the one that was built from the clean code.', dirty ? 'live: foreign code' : 'live: ok');
      return fr;
    },
    paint(z, f) {
      LINKS.forEach(([k, n], i) => { const x = 14 + i * 166, here = i <= f.at, bad = here && f.dirty && i >= (f.p.c === 'store' ? 2 : 1);
        cell(z, x, 92, 134, 62, n, f.stop === i ? 'orange' : bad ? 'red' : here ? 'green' : '', { on: i === f.at, s: 14.5, dash: here ? undefined : [4, 4] });
        t(z, f.stop === i ? 'stopped here' : bad ? 'foreign part inside' : here ? 'clean' : '', x + 67, 172, { a: 'center', s: 12, b: true, c: f.stop === i ? 'orange' : bad ? 'red' : 'green' });
        if (i < 3) line(z, [x + 134, 123], [x + 166, 123], i < f.at ? 'accent' : 'purple'); });
      cell(z, 180, 34, 134, 34, f.p.lock ? 'fingerprints checked' : 'no check', f.p.lock ? 'purple' : '', { s: 11.5, dash: f.p.lock ? undefined : [3, 3] }); cell(z, 512, 34, 134, 34, f.p.sig ? 'signed note needed' : 'no check', f.p.sig ? 'purple' : '', { s: 11.5, dash: f.p.sig ? undefined : [3, 3] });
      cell(z, 180, 206, 134, 40, f.note && f.p.sig ? 'signed note' : 'no note', f.note && f.p.sig ? 'purple' : '', { s: 12, dash: f.note && f.p.sig ? undefined : [3, 3] });
      t(z, f.stop !== null ? 'The bad part did not get in.' : f.at === 3 ? (f.dirty ? 'The bad part is live.' : 'All is well.') : 'on the way', 330, 290, { a: 'center', s: 15, b: true, c: f.stop !== null || (f.at === 3 && !f.dirty) ? 'green' : f.at === 3 ? 'red' : 'ink2' });
    }
  });

  CW.trace('sdrshred', {
    title: 'Throwing away the key in place of the paper',
    sub: 'The data of three customers is copied to four places, and two of them cannot be changed. One customer wants to be forgotten. Delete row by row, or destroy the key that belongs to that customer.',
    ask: 'The backup of last month cannot be edited. How do you delete one person from it?',
    rule: 'NO KEY LEFT ANYWHERE = NOT READABLE ANYWHERE',
    take: f => { const l = last(f); return l.left ? `In ${pl(l.left, 'place')} the data can still be read.${l.how === 'key' ? ' A copy of the key was lying in the backup.' : ' Rows can only be deleted where writing is allowed.'}` : 'The bytes are still there, and nobody can read them. One small deletion was enough for all four places.'; },
    W: 660, H: 340,
    params: [{ k: 'who', label: 'Who wants to be forgotten', type: 'select', v: '1', opts: [['0', 'Asha'], ['1', 'Ben'], ['2', 'Chen']] }, { k: 'how', label: 'Method', type: 'select', v: 'row', opts: [['row', 'Delete the rows'], ['key', 'Destroy the key']] }, { k: 'bk', label: 'The key is also in the backup', type: 'check', v: false }],
    tips: [{ t: 'Delete the rows, place by place.', set: { who: '1', how: 'row', bk: false }, play: true }, { t: 'Destroy the key.', set: { who: '1', how: 'key', bk: false }, play: true }, { t: 'Destroy the key, but a copy of it was in the backup.', set: { who: '1', how: 'key', bk: true }, play: true }],
    frames(p) {
      const N = ['Asha', 'Ben', 'Chen'], w = +p.who, P = [['Database', true], ['Event log', false], ['Search copy', true], ['Backup', false]], st = [1, 1, 1, 1], fr = []; let key = 1;
      const add = (say, calc, at) => fr.push({ N, w, P, st: st.slice(), key, bk: p.bk, how: p.how, at, left: st.filter(Boolean).length, say, calc });
      add(p.how === 'key' ? 'Every customer has a key of his own, and all copies are locked with it. The keys lie in a small table apart.' : `The data of ${N[w]} is in four places and can be read in each of them.`, 'readable in 4 places');
      if (p.how === 'row') P.forEach(([n, ok], i) => { if (ok) st[i] = 0; add(ok ? `${n}: the row of ${N[w]} is deleted.` : `${n}: nothing in it may be changed, so ${N[w]} stays.`, `readable in ${st.filter(Boolean).length} places`, i); });
      else { key = 0; add(`The key of ${N[w]} is destroyed. The four copies are not touched.`, '1 deletion of 32 bytes');
        P.forEach(([n], i) => { const saved = p.bk && i === 3; st[i] = saved ? 1 : 0; add(saved ? `${n}: here lies an old copy of the key table. Whoever restores it can read ${N[w]} again.` : `${n}: the bytes are there, but no key fits them any more.`, `${n}: ${saved ? 'readable' : 'not readable'}`, i); }); }
      return fr;
    },
    paint(z, f) {
      f.P.forEach(([n, ok], j) => { const x = 14 + j * 162; t(z, n, x + 73, 18, { a: 'center', s: 13, b: true }); t(z, ok ? 'can be changed' : 'cannot be changed', x + 73, 36, { a: 'center', s: 11, c: 'ink2' });
        f.N.forEach((m, i) => { const me = i === f.w, gone = me && !f.st[j], y = 52 + i * 48; if (gone && f.how === 'row') { MLZ.rr(z.g, x, y, 146, 38, 6, { stroke: z.col.line, w: 1, dash: [4, 4] }); t(z, 'deleted', x + 73, y + 20, { a: 'center', s: 12, c: 'ink2' }); }
          else cell(z, x, y, 146, 38, gone ? 'x7#q9!k2' : m, gone ? 'purple' : me ? 'red' : 'accent', { on: me && f.at === j, s: 13 }); }); });
      if (f.how === 'key') { t(z, 'keys', 14, 226, { s: 12.5, b: true }); f.N.forEach((m, i) => { const g = i === f.w && !f.key; cell(z, 70 + i * 150, 208, 136, 36, g ? 'destroyed' : 'key of ' + m, g ? '' : 'orange', { s: 12, dash: g ? [4, 4] : undefined }); }); if (f.bk) cell(z, 520, 208, 126, 36, 'old key copy', 'red', { s: 12 }); }
      t(z, `${f.N[f.w]} can be read in ${pl(f.left, 'place')}`, 330, 296, { a: 'center', s: 15, b: true, c: f.left ? 'red' : 'green' });
    }
  });

  CW.trace('sdrclock', {
    title: 'The clock after a leak',
    sub: 'An alarm fires, somebody looks at it, and the team understands that personal data was read. From this moment on the time limits of the laws run. Choose how long the parts take.',
    ask: 'A leak was found on Friday evening. When must the first report be ready?',
    rule: 'THE CLOCK STARTS WHEN YOU KNOW, AND IT DOES NOT STOP AT THE WEEKEND',
    take: f => { const l = last(f); return l.over > 0 ? `The report came ${l.over} hours too late. The European law then demands the reasons for the delay.` : `The report was ready ${-l.over} hours before the limit. Prepared texts and a tested list of contacts make this possible.`; },
    W: 660, H: 310,
    params: [{ k: 'a', label: 'From the leak to knowing it (h)', min: 0, max: 200, step: 4, v: 48 }, { k: 'b', label: 'Finding out whose data it was (h)', min: 2, max: 72, step: 2, v: 40 }, { k: 'c', label: 'Writing and agreeing (h)', min: 2, max: 48, step: 2, v: 24 }],
    tips: [{ t: 'A slow search in the logs.', set: { a: 48, b: 40, c: 24 }, play: true }, { t: 'Nobody has a map of the data.', set: { a: 48, b: 66, c: 24 }, play: true }, { t: 'Map and texts are ready.', set: { a: 48, b: 8, c: 4 }, play: true }],
    frames(p) {
      const fr = [], S = [], add = (say, calc) => fr.push({ S: S.slice(), over: p.b + p.c - 72, T: Math.max(p.a + 80, p.a + p.b + p.c + 6), a: p.a, say, calc });
      add('At hour 0 somebody reads data that he should not see. Nobody has noticed it yet.', 'hour 0');
      S.push(['unnoticed', p.a, 'purple']); add(`At hour ${p.a} the team knows that personal data was read. Now the clock runs.`, `limit: ${p.a} + 72 = hour ${p.a + 72}`);
      S.push(['whose data', p.b, 'accent']); add(`For ${p.b} hours they find out which persons and which data were involved.`, `used: ${p.b} of 72 h`);
      S.push(['writing', p.c, 'orange']); add(`For ${p.c} hours the report is written and agreed.`, `used: ${p.b + p.c} of 72 h`);
      add(p.b + p.c > 72 ? 'The limit has passed. The law allows a first report with gaps, and this one should have been sent.' : 'The report goes out in time. What is still unknown can follow later.', `72 − ${p.b + p.c} = ${72 - p.b - p.c} h left`);
      return fr;
    },
    paint(z, f) {
      const X = h => 20 + h * 620 / f.T; let h = 0;
      f.S.forEach(([n, v, c], i) => { if (v) cell(z, X(h), 96, Math.max(3, X(h + v) - X(h) - 1), 50, X(h + v) - X(h) > 44 ? n : '', c, { on: i === f.S.length - 1, s: 12 }); h += v; });
      MLZ.D.line(z.g, 20, 156, 640, 156, z.col.line, 1.5); for (let v = 0; v <= f.T; v += f.T > 130 ? 48 : 24) t(z, v + ' h', X(v), 170, { a: 'center', s: 10.5, c: 'ink2' });
      if (f.S.length) { MLZ.D.line(z.g, X(f.a), 62, X(f.a), 156, FDZ.col(z, 'green'), 3); t(z, 'known', X(f.a), 50, { a: 'center', s: 12, b: true, c: 'green' }); MLZ.D.line(z.g, X(f.a + 72), 62, X(f.a + 72), 156, FDZ.col(z, 'red'), 3); t(z, '72 h limit', X(f.a + 72), 50, { a: 'center', s: 12, b: true, c: 'red' }); }
      t(z, '72 hours from knowing: the authority (GDPR), the full report to the Board (DPDP Rules).', 330, 214, { a: 'center', s: 12, c: 'ink2', w: 640 });
      if (f.S.length === 3) t(z, f.over > 0 ? `${f.over} hours too late` : `${-f.over} hours to spare`, 330, 262, { a: 'center', s: 16, b: true, c: f.over > 0 ? 'red' : 'green' });
    }
  });
})();
