/* ===== System Design, section 5 Data in motion: animations of chapters 5.1 (logs and Kafka) and 5.2 (delivery).
   The later chapters of the section use assets/sdw-motion2.js. Helpers: assets/sdwidgets.js (SDZ),
   assets/fdwidgets.js (FDZ) and SMZ below, which sdw-motion2.js uses as well. ===== */

const SMZ = (() => {
  const { D } = MLZ;
  /* a small box with a word in it */
  function chip(z, x, y, w, h, t, o = {}) {
    MLZ.rr(z.g, x, y, w, h, 5, { fill: o.col ? FDZ.tint(z, o.col, o.on ? 0.5 : 0.24) : z.col.surf, stroke: o.on ? FDZ.col(z, o.col || 'accent') : z.col.line, w: o.on ? 2.4 : 1, dash: o.dash });
    if (t !== '' && t !== undefined) D.text(z.g, String(t), x + w / 2, y + h / 2 + 1, { a: 'center', bl: 'middle', s: MLZ.fit(z.g, String(t), w - 6, o.s || 11.5, { b: true }), b: true, c: o.dim ? z.col.ink2 : z.col.ink });
    if (o.cut) { const c = z.col.red; D.line(z.g, x + 4, y + 4, x + w - 4, y + h - 4, c, 2); D.line(z.g, x + 4, y + h - 4, x + w - 4, y + 4, c, 2); }
  }
  const words = (s, name, max, len = 8) => {
    const a = String(s).split(/[\s,]+/).filter(Boolean).map(x => x.slice(0, len));
    if (!a.length) throw new Error(`${name}: type at least one.`);
    if (a.length > max) throw new Error(`${name}: at most ${max}, so that the picture stays readable.`);
    return a;
  };
  const ints = (s, name, lo, hi, max) => {
    const a = String(s).split(/[\s,]+/).filter(Boolean).map(Number);
    if (!a.length || a.some(x => !Number.isInteger(x) || x < lo || x > hi)) throw new Error(`${name}: type whole numbers from ${lo} to ${hi}, with spaces between them.`);
    if (a.length > max) throw new Error(`${name}: at most ${max} numbers, so that the picture stays readable.`);
    return a;
  };
  const label = (z, t, x, y, o = {}) => D.text(z.g, t, x, y, { s: o.s || 12, b: o.b !== false, c: o.c || z.col.ink, a: o.a, bl: o.bl });
  /* a line of boxes for a log: items {t, col, on, dim, cut}, with the offset under each box */
  function log(z, x, y, w, h, items, o = {}) {
    const n = o.slots || items.length, cw = w / n;
    for (let i = 0; i < n; i++) {
      const it = items[i];
      if (it) chip(z, x + i * cw, y, cw - 4, h, it.t, it);
      else MLZ.rr(z.g, x + i * cw, y, cw - 4, h, 5, { fill: z.col.bg, stroke: z.col.line, w: 1, dash: [3, 4] });
      if (o.offs) D.text(z.g, String((o.from || 0) + i), x + i * cw + (cw - 4) / 2, y + h + 13, { a: 'center', s: 10.5, c: z.col.ink2 });
    }
    return cw;
  }
  /* a triangle that points up at a slot of a log: the place where a reader stands */
  function mark(z, x, y, t, col) {
    const c = FDZ.col(z, col); D.line(z.g, x, y, x - 6, y + 9, c, 2.4); D.line(z.g, x, y, x + 6, y + 9, c, 2.4); D.line(z.g, x - 6, y + 9, x + 6, y + 9, c, 2.4);
    if (t) D.text(z.g, t, Math.min(x, z.W - 38), y + 23, { a: 'center', s: 11, b: true, c: z.col.ink });
  }
  const done = (fr, p) => fr.map(f => Object.assign(f, { p: { ...p } }));
  const s = (n, one, many) => `${n} ${n === 1 ? one : many || one + 's'}`;
  return { chip, words, ints, label, log, mark, done, s };
})();

/* =====================================================================================================
   5.1  One log, two readers, and a retention limit
   ===================================================================================================== */
(() => {
  CW.trace('sdmlog', {
    title: 'One notebook, two readers, and pages that are torn out',
    sub: 'One event is written in every step. Each reader remembers only one number, the next offset it wants. The oldest events are deleted when more than the limit are kept.',
    ask: 'Two teams want to read the same list of orders. One is quick, the other starts late. How can both read everything without disturbing each other?',
    rule: 'READING CHANGES ONLY THE PLACE OF THE READER, NEVER THE LOG',
    take: f => { const l = f[f.length - 1]; return l.lost ? `Statistics came too late for ${SMZ.s(l.lost, 'event')}. The log does not wait for anybody. Only the retention decides how long an event lives.` : 'Both readers got every event, each at its own speed. The log did not have to know them.'; },
    W: 660, H: 330,
    params: [
      { k: 'keep', label: 'Events kept (0 = all)', min: 0, max: 14, v: 0 },
      { k: 'start', label: 'Statistics starts in step', min: 1, max: 12, v: 7 },
      { k: 'speed', label: 'Statistics reads per step', min: 1, max: 5, v: 3 }
    ],
    tips: [
      { t: 'Everything is kept. Statistics starts in step 7, reads from the very beginning and catches up.', set: { keep: 0, start: 7, speed: 3 }, play: true },
      { t: 'Only 5 events are kept. Statistics starts in step 9 and finds that the first pages are gone.', set: { keep: 5, start: 9, speed: 3 }, play: true },
      { t: 'Statistics reads one event per step, as fast as they are written. It never catches up.', set: { keep: 0, start: 5, speed: 1 }, play: true }
    ],
    code: { python: `@app log.append(event)                    # the writer, always at the end

@pol events = log.read(from_offset=place)   # a reader
@adv place += len(events)

@ret if len(log) > KEEP:                  # the broker, from time to time
@del     delete_the_oldest()` },
    frames(p) {
      const T = 14, fr = []; let a = 0, b = 0, lost = 0, first = 0;
      for (let t = 1; t <= T; t++) {
        const end = t, line = ['app', 'pol', 'adv'], say = [`Event ${t - 1} is written at offset ${t - 1}.`];
        a = end;
        const nf = p.keep ? Math.max(0, end - p.keep) : 0;
        if (nf > first) { first = nf; line.push('ret', 'del'); say.push(`The oldest event is deleted. The log now starts at offset ${first}.`); }
        if (t >= p.start) {
          if (t === p.start) say.push('Statistics arrives and asks for offset 0.');
          if (b < first) { const m = first - b; lost += m; b = first; say.push(`${SMZ.s(m, 'event')} it wanted ${m === 1 ? 'is' : 'are'} already gone. It must go on at offset ${first}.`); }
          const n = Math.min(p.speed, end - b); b += n; say.push(`Statistics reads ${n} and stands at offset ${b}, ${end - b ? SMZ.s(end - b, 'event') + ' behind' : 'level with the end'}.`);
        } else say.push('Invoices reads it at once. The event stays where it is.');
        fr.push({ t, end, a, b, first, lost, on: t >= p.start, say: say.join(' '), calc: `end ${end}, invoices at ${a}, statistics ${t >= p.start ? 'at ' + b + ', lag ' + (end - b) : 'not there yet'}`, line });
      }
      return SMZ.done(fr, p);
    },
    paint(z, f) {
      const x = 14, w = z.W - 28, cw = w / 14;
      SMZ.label(z, 'The log, one box for each event, with its offset below', x, 22);
      SMZ.log(z, x, 84, w, 40, Array.from({ length: f.end }, (_, i) => ({ t: i < f.first ? '' : 'e' + i, col: i < f.first ? undefined : i === f.end - 1 ? 'accent' : 'teal', on: i === f.end - 1, cut: i < f.first })), { slots: 14, offs: true });
      const px = o => x + Math.min(o, 13.6) * cw + (cw - 4) / 2;
      SMZ.label(z, 'Writer: the next event goes here', Math.min(px(f.end) - 90, z.W - 200), 52, { s: 11.5 });
      SMZ.mark(z, px(f.a), 146, 'Invoices', 'green');
      if (f.on) SMZ.mark(z, px(f.b), 186, 'Statistics', 'orange');
      FDZ.meter(z, 14, 232, z.W - 28, 'events in the log', f.end - f.first, 14, { lw: 140, col: 'teal' });
      FDZ.meter(z, 14, 256, z.W - 28, 'lag of invoices', f.end - f.a, 14, { lw: 140, col: 'green' });
      FDZ.meter(z, 14, 280, z.W - 28, 'lag of statistics', f.on ? f.end - f.b : 0, 14, { lw: 140, col: 'orange' });
      FDZ.meter(z, 14, 304, z.W - 28, 'missed by statistics', f.lost, 14, { lw: 140, col: 'red' });
    }
  });
})();

/* =====================================================================================================
   5.1  Keys choose the partition, and what happens when the number of partitions changes
   ===================================================================================================== */
(() => {
  CW.trace('sdmpart', {
    title: 'The key decides the partition',
    sub: 'Each event has a key, a letter. The partition is the number of the letter (A = 1, B = 2 and so on) modulo the number of partitions. The number behind a letter counts the events of that key.',
    ask: 'One log is too slow for a big shop, so it is cut into several. How can the events of one order still stay in their order?',
    rule: 'PARTITION = HASH(KEY) MOD NUMBER OF PARTITIONS',
    take: f => { const l = f[f.length - 1]; return l.split.length ? `After the change ${l.split.join(', ').replace(/, (?=[^,]*$)/, ' and ')} ${l.split.length > 1 ? 'are' : 'is'} spread over two partitions, and nothing says any more which of its events came first. Choose enough partitions at the start.` : `Every key stayed in one partition, so each order can be read in its order. The fullest partition has ${l.max} of ${l.n} events.`; },
    W: 660, H: 336,
    params: [
      { k: 'keys', label: 'Keys of the events', type: 'text', v: 'A B C A B A D C A B' },
      { k: 'n', label: 'Partitions', min: 1, max: 5, v: 3 },
      { k: 'at', label: 'Add 1 partition after event (0 = never)', min: 0, max: 12, v: 0 }
    ],
    tips: [
      { t: 'Four orders on three partitions. A and D share one, and that is fine.', set: { keys: 'A B C A B A D C A B', n: 3, at: 0 }, play: true },
      { t: 'One key is most of the traffic. More partitions do not help it.', set: { keys: 'A A B A A C A A A D A', n: 4, at: 0 }, play: true },
      { t: 'A fourth partition is added after event 5. Watch where C lands.', set: { keys: 'C D E C D E C D E C', n: 3, at: 5 }, play: true }
    ],
    code: { python: `def partition(key, count):
@hash     return hash(key) % count

for event in events:
@pick     p = partition(event.key, len(logs))
@app     logs[p].append(event)

@grow logs.append([])        # one partition more` },
    frames(p) {
      const ks = SMZ.words(p.keys.toUpperCase(), 'Keys', 14, 1);
      if (ks.some(k => !/[A-Z]/.test(k))) throw new Error('Keys: type single letters with spaces between them.');
      let n = p.n; const logs = Array.from({ length: n }, () => []), cnt = {}, home = {}, split = [], fr = [];
      const push = o => fr.push({ logs: logs.map(l => l.slice()), split: split.slice(), max: Math.max(...logs.map(l => l.length)), ks, ...o });
      ks.forEach((k, i) => {
        if (p.at && i === p.at && n < 6) { n++; logs.push([]); push({ i: i - 1, n: i, say: `A new, empty partition is added. There are now ${n}. The old events stay where they are.`, calc: `${n} partitions`, line: 'grow' }); }
        const v = k.charCodeAt(0) - 64, t = v % n; cnt[k] = (cnt[k] || 0) + 1; logs[t].push(k + cnt[k]);
        const moved = home[k] !== undefined && home[k] !== t; if (moved && !split.includes(k)) split.push(k); home[k] = t;
        push({ i, t, n: i + 1, moved, say: `Event ${k}${cnt[k]} has the key ${k}, the letter number ${v}. ${v} modulo ${n} is ${t}, so it goes to partition ${t}. ${moved ? `Its older events are in another partition. The order of ${k} is broken.` : cnt[k] > 1 ? 'It stands behind the earlier events of the same key.' : ''}`, calc: `${k}: ${v} mod ${n} = ${t}`, line: ['hash', 'pick', 'app'] });
      });
      return SMZ.done(fr, p);
    },
    paint(z, f) {
      const x = 14, w = z.W - 28, cw = w / Math.max(10, f.ks.length);
      SMZ.label(z, 'Events in the order in which they were written', x, 20);
      f.ks.forEach((k, i) => SMZ.chip(z, x + i * cw, 28, cw - 4, 28, k, { col: i === f.i ? 'accent' : undefined, on: i === f.i, dim: i < f.i }));
      const rows = f.logs.length, h = Math.min(44, 250 / rows);
      f.logs.forEach((l, r) => {
        const y = 78 + r * h;
        SMZ.label(z, `Partition ${r}`, x, y + 20, { s: 12, b: r === f.t });
        const bw = (w - 92) / 12;
        for (let i = 0; i < 12; i++) { const t = l[i]; if (t || i < 12) SMZ.chip(z, x + 92 + i * bw, y, bw - 4, h - 12, t || '', { col: t ? (r === f.t && i === l.length - 1 ? (f.moved ? 'red' : 'accent') : f.split.includes(t[0]) ? 'orange' : 'teal') : undefined, on: r === f.t && i === l.length - 1, dash: t ? undefined : [3, 4] }); }
      });
    }
  });
})();

/* =====================================================================================================
   5.1  A consumer group: assignment, saved places, a crash and what is read twice
   ===================================================================================================== */
(() => {
  CW.trace('sdmgroup', {
    title: 'A team that shares the partitions',
    sub: 'Workers join a group one after another, and the partitions are dealt out again each time. Then worker 1 reads its partition, saves its place now and then, and crashes.',
    ask: 'Several copies of the same program read one topic. Who takes which event? And who knows where a dead worker had stopped?',
    rule: 'EACH PARTITION HAS EXACTLY ONE READER IN A GROUP',
    take: f => { const l = f[f.length - 1]; return `${l.idle ? `${SMZ.s(l.idle, 'worker')} had nothing to do, because there are more workers than partitions. ` : ''}${l.twice ? `After the crash ${SMZ.s(l.twice, 'event')} ${l.twice === 1 ? 'was' : 'were'} read twice. The next worker starts at the last saved place, not at the place where the old one died.` : 'The place was saved after every event, right before the crash, so nothing was read twice. This costs one request for each event.'}`; },
    W: 660, H: 376,
    params: [
      { k: 'P', label: 'Partitions', min: 1, max: 6, v: 4 },
      { k: 'M', label: 'Workers', min: 1, max: 7, v: 3 },
      { k: 'ev', label: 'Save the place every ... events', min: 1, max: 6, v: 3 },
      { k: 'cr', label: 'Worker 1 crashes after event', min: 1, max: 7, v: 5 }
    ],
    tips: [
      { t: 'Three workers share four partitions. Worker 1 saves after every third event and crashes after the fifth.', set: { P: 4, M: 3, ev: 3, cr: 5 }, play: true },
      { t: 'Six workers for four partitions. Two of them wait on the bench.', set: { P: 4, M: 6, ev: 3, cr: 5 }, play: true },
      { t: 'The place is saved after every event.', set: { P: 4, M: 3, ev: 1, cr: 5 }, play: true }
    ],
    code: { python: `@join consumer.subscribe("orders")         # join the group
while True:
@poll     event = consumer.poll()
@work     handle(event)
@com     if handled % EVERY == 0:
@com2         consumer.commit()          # save the place

# after a crash, in another worker
@take place = last_commit("group", partition)` },
    frames(p) {
      const fr = []; const deal = ids => { const m = {}; ids.forEach(i => { m[i] = []; }); for (let q = 0; q < p.P; q++) m[ids[q % ids.length]].push(q); return m; };
      let own = {}, pos = 0, com = 0, seen = Array(8).fill(0); const push = o => fr.push({ own, pos, com, seen: seen.slice(), idle: Math.max(0, p.M - p.P), twice: seen.filter(x => x > 1).length, ...o });
      for (let m = 1; m <= p.M; m++) {
        own = deal(Array.from({ length: m }, (_, i) => i + 1)); const n = own[m].length;
        push({ now: m, up: m, say: n ? `Worker ${m} joins the group. The partitions are dealt out again, and it gets ${n === 1 ? 'partition ' + own[m][0] : 'partitions ' + own[m].join(' and ')}.` : `Worker ${m} joins and gets nothing. All partitions have a reader already.`, calc: `${m} worker${m > 1 ? 's' : ''}: ${Object.values(own).map(a => a.length).join(', ')} partitions`, line: 'join' });
      }
      for (let i = 1; i <= p.cr; i++) {
        seen[i - 1]++; pos = i; const c = i % p.ev === 0; if (c) com = i;
        push({ up: p.M, read: 1, say: `Worker 1 handles event ${i - 1} of partition 0. ${c ? `It saves its place: the next one is ${i}.` : `It has not saved this. The saved place is still ${com}.`}`, calc: `next ${pos}, saved ${com}`, line: c ? ['poll', 'work', 'com', 'com2'] : ['poll', 'work', 'com'] });
      }
      push({ up: p.M, dead: 1, say: `Worker 1 crashes. It had handled ${p.cr} events, and the saved place says ${com}.`, calc: `handled ${p.cr}, saved ${com}`, line: '' });
      const heir = p.M > 1 ? 2 : p.M + 1, ids = Array.from({ length: Math.max(p.M, 2) }, (_, i) => i + 1).filter(i => i !== 1); own = {};
      const list = p.M > 1 ? ids : [heir]; for (let q = 0; q < p.P; q++) (own[list[q % list.length]] = own[list[q % list.length]] || []).push(q); list.forEach(i => { own[i] = own[i] || []; }); pos = com;
      push({ up: Math.max(p.M, heir), dead: 1, heir, say: `No sign of life for some seconds, so the group deals again. Worker ${heir} gets partition 0 and starts at the saved place ${com}.`, calc: `start at ${com}`, line: 'take' });
      for (let i = com; i < Math.min(8, p.cr + 1); i++) {
        seen[i]++; pos = i + 1;
        push({ up: Math.max(p.M, heir), dead: 1, heir, read: heir, say: seen[i] > 1 ? `Worker ${heir} handles event ${i}. Worker 1 had done it already, but nobody knows that.` : `Worker ${heir} handles event ${i}, which is new.`, calc: `event ${i}: handled ${seen[i]} time${seen[i] > 1 ? 's' : ''}`, line: ['poll', 'work'] });
      }
      return SMZ.done(fr, p);
    },
    paint(z, f) {
      const x = 14, w = z.W - 28; SMZ.label(z, 'The group and its partitions', x, 20);
      const n = f.up, cw = w / Math.max(3, n);
      for (let m = 1; m <= n; m++) { const o = f.own[m] || [], dead = f.dead === m, X = x + (m - 1) * cw; FDZ.node(z, X, 30, cw - 6, 76, `Worker ${m}`, '', { col: dead ? 'red' : o.length ? 'green' : undefined, on: f.now === m || f.read === m || f.heir === m, dim: dead }); if (dead) SMZ.label(z, 'crashed', X + 10, 76, { s: 12 }); else if (!o.length) SMZ.label(z, 'idle', X + 10, 76, { s: 12, b: false }); else o.forEach((q, i) => SMZ.chip(z, X + 8 + i * Math.min(30, (cw - 20) / o.length), 58, Math.min(26, (cw - 20) / o.length - 3), 30, 'P' + q, { col: 'teal', s: 11 })); }
      SMZ.label(z, 'Partition 0, events and how often each was handled', x, 142);
      const c = SMZ.log(z, x, 154, w, 42, f.seen.map((v, i) => ({ t: v ? `${v} ×` : 'e' + i, col: v > 1 ? 'red' : v ? 'green' : 'teal', on: f.read && i === f.pos - 1 })), { slots: 8, offs: true });
      SMZ.mark(z, x + Math.min(f.pos, 7.5) * c + c / 2 - 2, 216, 'next to read', 'accent'); SMZ.mark(z, x + Math.min(f.com, 7.5) * c + c / 2 - 2, 260, 'saved place', 'orange');
      FDZ.meter(z, 14, 316, z.W - 28, 'handled twice', f.twice, 8, { lw: 130, col: 'red' });
      FDZ.meter(z, 14, 342, z.W - 28, 'idle workers', f.up >= f.p.M ? f.idle : 0, 7, { lw: 130, col: 'ink2' });
    }
  });
})();

/* =====================================================================================================
   5.1  In sync replicas, acks and what survives the death of the leader
   ===================================================================================================== */
(() => {
  const SC = { ok: 'nothing breaks', one: 'one follower dies', two: 'both followers die', leader: 'the leader dies before the copy' };
  CW.trace('sdmisr', {
    title: 'When is an event safe?',
    sub: 'Broker 1 leads, brokers 2 and 3 copy. Four events are written, and trouble comes at the third. A green event is committed: it is on every copy that is in sync, and there are enough of them.',
    ask: 'The producer hears that its payment event was saved. Then the machine that said so burns down. Is the event still there?',
    rule: 'COMMITTED = ON EVERY IN SYNC COPY, AND AT LEAST min.insync.replicas OF THEM',
    take: f => { const l = f[f.length - 1]; return l.lie ? 'The producer was told that event m3 is saved, and it is gone. With acks=1 the leader answers before anybody has a copy.' : l.ref ? `The partition refused ${SMZ.s(l.ref, 'write')} because too few copies were left. Nothing that was confirmed got lost.` : l.thin ? 'All writes were accepted, but the last ones lie on a single machine. If it dies, they are gone.' : 'Every confirmed event is on enough machines to survive the loss of one.'; },
    W: 660, H: 344,
    params: [
      { k: 'acks', label: 'The producer waits for', type: 'select', v: 'all', opts: [['all', 'acks=all, every in sync copy'], ['1', 'acks=1, only the leader']] },
      { k: 'min', label: 'min.insync.replicas', min: 1, max: 3, v: 2 },
      { k: 'sc', label: 'Trouble at the third event', type: 'select', v: 'one', opts: Object.entries(SC) }
    ],
    tips: [
      { t: 'One follower dies. Two copies are left, and that is enough.', set: { acks: 'all', min: 2, sc: 'one' }, play: true },
      { t: 'Both followers die. The leader says no, although it is healthy.', set: { acks: 'all', min: 2, sc: 'two' }, play: true },
      { t: 'The same with a minimum of 1. Everything is accepted, and it lies on one machine.', set: { acks: 'all', min: 1, sc: 'two' }, play: true },
      { t: 'acks=1, and the leader dies before the copy. The producer was told a lie.', set: { acks: '1', min: 2, sc: 'leader' }, play: true },
      { t: 'The same death with acks=all. The producer hears nothing, so it sends again.', set: { acks: 'all', min: 2, sc: 'leader' }, play: true }
    ],
    code: { python: `# on the leader
@ref if acks == "all" and len(in_sync) < MIN_INSYNC:
@ref2     refuse("not enough replicas")
@app log.append(event)
@one if acks == 1:
@one2     answer("saved")
@copy # the followers fetch the event
@hw if in_sync_all_have(event) and len(in_sync) >= MIN_INSYNC:
@hw2     committed = event.offset
@all     answer("saved")

# on the controller, when the leader is silent
@el leader = one_of(in_sync)` },
    frames(p) {
      const logs = [[], [], []], up = [true, true, true]; let lead = 0, hw = 0, ref = 0, lie = false, thin = false; const fr = [], told = {};
      const isr = () => up.filter(Boolean).length;
      const push = (say, calc, line, o = {}) => fr.push({ logs: logs.map(l => l.slice()), up: up.slice(), lead, hw, ref, lie, thin, told: { ...told }, isr: isr(), say, calc, line, ...o });
      const names = i => i.map(k => 'broker ' + (k + 1)).join(' and ');
      const commit = m => { if (isr() >= p.min) { hw = logs[lead].length; if (isr() === 1) thin = true; return true; } return false; };
      const write = (m, dies) => {
        if (p.acks === 'all' && isr() < p.min) { ref++; told[m] = 'refused'; push(`${m} arrives. Only ${SMZ.s(isr(), 'copy', 'copies')} ${isr() === 1 ? 'is' : 'are'} in sync, and the topic asks for ${p.min}. The leader refuses, and the producer knows it.`, `${m}: in sync ${isr()} < ${p.min}, refused`, ['ref', 'ref2']); return; }
        logs[lead].push(m); const first = p.acks === '1';
        if (first) told[m] = 'saved';
        push(`${m} arrives, and the leader writes it into its log. ${first ? 'It answers at once: saved.' : 'It does not answer yet.'}`, `${m} on 1 copy${first ? ', told: saved' : ''}`, first ? ['app', 'one', 'one2'] : ['app'], { hot: m });
        if (dies) {
          up[lead] = false; push(`The leader dies in this moment. Nobody has copied ${m}.`, 'broker 1 is dead', ''); lead = 1; hw = logs[1].length;
          if (first) lie = true;
          push(`The controller makes broker 2 the leader. Its log ends before ${m}. ${first ? `The producer believes that ${m} is safe, and it is gone.` : 'The producer got no answer, so it knows nothing.'}`, `leader 2, ${m} missing`, 'el');
          if (!first) { push(`The producer waits, gives up waiting and sends ${m} again, now to broker 2.`, `${m} again`, ''); write(m, false); } return;
        }
        const f = [0, 1, 2].filter(i => up[i] && i !== lead); f.forEach(i => logs[i].push(m)); const ok = commit(m); if (!first && ok) told[m] = 'saved';
        push(f.length ? `${f.length > 1 ? 'Brokers ' + f.map(i => i + 1).join(' and ') + ' copy' : 'Broker ' + (f[0] + 1) + ' copies'} ${m}. ${ok ? `All ${isr()} in sync copies have it, so it is committed.${first ? '' : ' Now the leader answers: saved.'}` : `But ${isr()} is fewer than ${p.min}, so it is not committed, and consumers do not see it.`}` : `There is no follower to copy ${m}. ${ok ? `One copy is enough for this topic, so it counts as committed.${first ? '' : ' The leader answers: saved.'}` : 'One copy is too few, so it is not committed, and consumers do not see it.'}`, `${m} on ${SMZ.s(f.length + 1, 'copy', 'copies')}${ok ? ', committed' : ''}`, ok ? (first ? ['copy', 'hw', 'hw2'] : ['copy', 'hw', 'hw2', 'all']) : ['copy', 'hw'], { hot: m });
      };
      push('Three brokers hold one partition. All three are in sync.', 'in sync: 1, 2, 3', '');
      write('m1'); write('m2');
      if (p.sc === 'one' || p.sc === 'two') { const d = p.sc === 'one' ? [2] : [1, 2]; d.forEach(i => { up[i] = false; }); push(`${d.length > 1 ? 'Brokers 2 and 3 die' : 'Broker 3 dies'}. After some seconds without a sign of life ${d.length > 1 ? 'they are' : 'it is'} taken out of the in sync set.`, `in sync: ${[0, 1, 2].filter(i => up[i]).map(i => i + 1).join(', ')}`, 'el'); }
      write('m3', p.sc === 'leader'); write('m4');
      return SMZ.done(fr, p);
    },
    paint(z, f) {
      const x = 14;
      f.logs.forEach((l, i) => {
        const y = 14 + i * 70, on = i === f.lead && f.up[i];
        FDZ.node(z, x, y, 176, 58, `Broker ${i + 1}`, f.up[i] ? (on ? 'leader' : 'follower, in sync') : 'dead', { col: f.up[i] ? (on ? 'accent' : 'teal') : 'red', on, dim: !f.up[i] });
        SMZ.log(z, x + 190, y + 8, z.W - 28 - 190, 40, l.map((m, k) => ({ t: m, col: !f.up[i] ? undefined : k < f.hw ? 'green' : 'orange', on: f.hot === m && f.up[i], dim: !f.up[i] })), { slots: 5 });
      });
      SMZ.label(z, 'What the producer was told', x, 240);
      ['m1', 'm2', 'm3', 'm4'].forEach((m, i) => { const t = f.told[m], gone = f.lie && m === 'm3'; SMZ.chip(z, x + i * 158, 250, 150, 30, `${m}: ${t || 'nothing yet'}`, { col: gone ? 'red' : t === 'saved' ? 'green' : t ? 'orange' : undefined, on: gone }); });
      FDZ.meter(z, 14, 294, z.W - 28, 'copies in sync', f.isr, 3, { lw: 130, col: f.isr >= f.p.min ? 'green' : 'red' });
      FDZ.meter(z, 14, 318, z.W - 28, 'minimum wanted', f.p.min, 3, { lw: 130, col: 'ink2' });
    }
  });
})();

/* =====================================================================================================
   5.1  Log compaction: keep the last value of each key
   ===================================================================================================== */
(() => {
  CW.trace('sdmcompact', {
    title: 'Keep only the last word about each product',
    sub: 'Each record has a key and a value. A key with nothing behind the = sign is a tombstone: the product was removed. The cleaner walks over the log twice.',
    ask: 'A log holds every price change since the shop was opened. A new program needs only the current prices. Must it read ten years of changes?',
    rule: 'A RECORD MAY GO WHEN A LATER ONE HAS THE SAME KEY',
    take: f => { const l = f[f.length - 1]; return `${l.all} records became ${l.kept.length}. The offsets of the survivors did not change, so every reader still finds its place. The last value of each key is still there.`; },
    W: 660, H: 306,
    params: [
      { k: 'recs', label: 'Records, key=value', type: 'text', v: 'tea=40 rice=90 tea=42 salt=20 tea=45 rice=88 salt= milk=30' },
      { k: 'tomb', label: 'Tombstones', type: 'select', v: 'keep', opts: [['keep', 'are young and are kept'], ['drop', 'are old and are removed too']] }
    ],
    tips: [
      { t: 'Three prices of tea, two of rice, and salt that was removed.', set: { recs: 'tea=40 rice=90 tea=42 salt=20 tea=45 rice=88 salt= milk=30', tomb: 'keep' }, play: true },
      { t: 'A day later the tombstone goes as well. No trace of salt is left.', set: { recs: 'tea=40 rice=90 tea=42 salt=20 tea=45 rice=88 salt= milk=30', tomb: 'drop' }, play: true },
      { t: 'Every key appears once. The cleaner finds nothing to do.', set: { recs: 'a=1 b=2 c=3 d=4', tomb: 'keep' }, play: true }
    ],
    code: { python: `last = {}
for offset, key, value in log:         # first walk
@map     last[key] = offset

for offset, key, value in log:         # second walk
@old     if offset < last[key]:
@skip         continue                    # a later one exists
@tomb     if value is None and old_enough(offset):
@skip2         continue                    # the grave is old
@keep     new_log.append(offset, key, value)` },
    frames(p) {
      const rs = SMZ.words(p.recs, 'Records', 10, 9).map(t => { const m = /^([a-z]+)=(\w*)$/i.exec(t); if (!m) throw new Error('Records: write them as key=value, for example tea=40, or key= for a removed one.'); return { k: m[1], v: m[2], t }; });
      const last = {}, kept = [], gone = [], fr = []; const push = o => fr.push({ rs, last: { ...last }, kept: kept.slice(), gone: gone.slice(), all: rs.length, ...o });
      rs.forEach((r, i) => { const had = last[r.k]; last[r.k] = i; push({ i, ph: 1, say: had === undefined ? `First walk. ${r.k} appears for the first time, at offset ${i}.` : `First walk. ${r.k} appears again. The last place of ${r.k} is now ${i}, no longer ${had}.`, calc: `last[${r.k}] = ${i}`, line: 'map' }); });
      rs.forEach((r, i) => {
        if (last[r.k] > i) { gone.push(i); push({ i, ph: 2, say: `Second walk. Offset ${i} holds ${r.t}, and there is a later ${r.k} at offset ${last[r.k]}. It is left out.`, calc: `${i} < ${last[r.k]}, drop`, line: ['old', 'skip'] }); }
        else if (!r.v && p.tomb === 'drop') { gone.push(i); push({ i, ph: 2, say: `Second walk. Offset ${i} is an old tombstone for ${r.k}. Everybody had time to read it, so it goes.`, calc: `${i}: old tombstone, drop`, line: ['tomb', 'skip2'] }); }
        else { kept.push(i); push({ i, ph: 2, say: `Second walk. Offset ${i} is the last word about ${r.k}. ${r.v ? 'It is copied' : 'It says that it was removed, and it is copied'}, with its old offset.`, calc: `${i} = last, keep`, line: 'keep' }); }
      });
      return SMZ.done(fr, p);
    },
    paint(z, f) {
      const x = 14, w = z.W - 28, n = f.rs.length;
      SMZ.label(z, f.ph === 1 ? 'First walk: remember the last offset of each key' : 'Second walk: copy what is still valid', x, 22);
      SMZ.log(z, x, 34, w, 42, f.rs.map((r, i) => ({ t: r.v ? r.t : r.k + ' gone', col: f.gone.includes(i) ? undefined : f.kept.includes(i) ? 'green' : 'teal', on: i === f.i, cut: f.gone.includes(i), dim: f.gone.includes(i) })), { slots: Math.max(n, 6), offs: true });
      SMZ.label(z, 'Notes of the cleaner: the last offset of each key', x, 122);
      const ks = Object.keys(f.last), kw = Math.min(110, w / Math.max(1, ks.length)); ks.forEach((k, i) => SMZ.chip(z, x + i * kw, 132, kw - 6, 30, `${k}: ${f.last[k]}`, { col: 'orange', on: f.ph === 1 && f.rs[f.i].k === k }));
      SMZ.label(z, 'The new, clean log', x, 200);
      const m = Math.max(n, 6), cw = w / m;
      f.kept.forEach((i, j) => { SMZ.chip(z, x + j * cw, 212, cw - 4, 42, f.rs[i].v ? f.rs[i].t : f.rs[i].k + ' gone', { col: 'green', on: i === f.i }); SMZ.label(z, String(i), x + j * cw + cw / 2 - 2, 268, { a: 'center', s: 10.5, b: false, c: z.col.ink2 }); });
      if (!f.kept.length) SMZ.label(z, 'still empty', x, 236, { b: false, c: z.col.ink2 });
      SMZ.label(z, 'The numbers below are the old offsets. They stay the same.', x, 294, { s: 11, b: false, c: z.col.ink2 });
    }
  });
})();

/* =====================================================================================================
   5.2  The lost answer and the idempotency key, as a sequence of messages
   ===================================================================================================== */
(() => {
  const SC = { lost: 'the answer gets lost', dbl: 'two clicks in the same moment', reuse: 'the key is used for another amount' };
  const PR = { none: 'no key', check: 'look for the key first, write it down at the end', tx: 'claim the key first, all in one transaction' };
  CW.trace('sdmidem', {
    title: 'A payment that is asked for twice',
    sub: 'The phone wants to pay 500 rupees. Choose what goes wrong and how the server protects itself. The boxes on the right show what is in the database.',
    ask: 'You press Pay, the wheel turns, and then there is no answer. Were you charged? If you press again, will you be charged twice?',
    rule: 'ONE KEY PER INTENTION.  THE SAME KEY GETS THE SAME ANSWER',
    take: f => { const l = f[f.length - 1]; const want = 1; return l.pays.length > want ? `The customer paid ${l.pays.length} times. ${l.p.pr === 'check' ? 'Both requests looked for the key before either had written it. Looking first is not enough.' : 'The server had no way to see that the second request meant the same payment.'}` : l.p.sc === 'reuse' ? 'The key belongs to the first amount. The server refuses, because a key that is used for two different things is a mistake in the client.' : 'The customer paid once and got an answer. The second request found the key and received the old answer.'; },
    W: 660, H: 380,
    params: [
      { k: 'sc', label: 'What goes wrong', type: 'select', v: 'lost', opts: Object.entries(SC) },
      { k: 'pr', label: 'Protection', type: 'select', v: 'none', opts: Object.entries(PR) }
    ],
    tips: [
      { t: 'The answer is lost and there is no key. The second try pays again.', set: { sc: 'lost', pr: 'none' }, play: true },
      { t: 'The same bad line, now with a key.', set: { sc: 'lost', pr: 'tx' }, play: true },
      { t: 'Two clicks at once, and a server that only looks first. The gap is small, and it is enough.', set: { sc: 'dbl', pr: 'check' }, play: true },
      { t: 'Two clicks at once, and the key is claimed first. The second one has to wait.', set: { sc: 'dbl', pr: 'tx' }, play: true },
      { t: 'The same key with 900 in place of 500.', set: { sc: 'reuse', pr: 'tx' }, play: true }
    ],
    code: { python: `@look if keys.contains(key):                 # only look
@old     return keys.answer(key)

with database.transaction():
@claim     new = insert_key(key, fingerprint)  # waits for a twin
    if not new:
@cmp         if other_fingerprint: refuse(422)
@same         return saved_answer(key)
@pay     answer = pay(amount)
@note     save_answer(key, answer)
@ans return answer` },
    frames(p) {
      const msgs = [], pays = [], fr = []; let key = '', ans = ''; const P = 'phone', S = 'server', B = 'db';
      const push = (say, calc, line, m) => { if (m) msgs.push(m); fr.push({ msgs: msgs.slice(), pays: pays.slice(), key, ans, say, calc, line }); };
      const k = p.pr !== 'none', rq = k ? 'pay 500, key K' : 'pay 500';
      if (p.sc !== 'dbl') {
        push(`The phone asks the server to take 500 rupees.${k ? ' It has made the key K before the first try, and sends it along.' : ''}`, 'request 1', '', { a: P, b: S, t: rq });
        if (k) { if (p.pr === 'tx') key = 'K, for 500, in work'; push(p.pr === 'tx' ? 'The server writes the key K down first. It is new.' : 'The server looks for the key K and does not find it.', 'K is new', p.pr === 'tx' ? 'claim' : 'look', { a: S, b: B, t: p.pr === 'tx' ? 'claim K' : 'is K there?' }); }
        pays.push(500); if (k) { key = 'K, for 500, done'; ans = 'paid, number 1'; }
        push(`The payment is saved.${k ? ' The answer is saved next to the key.' : ''}`, 'payments: 1', k ? ['pay', 'note'] : 'pay', { a: S, b: B, t: 'save payment 1' });
        if (p.sc === 'lost') push('The server answers, and the line breaks. The phone sees nothing. For the phone it looks the same as if nothing had happened.', 'answer 1 lost', 'ans', { a: S, b: P, t: 'paid, number 1', lost: true });
        else push('The answer arrives. All is well so far.', 'answer 1', 'ans', { a: S, b: P, t: 'paid, number 1' });
        const amount = p.sc === 'reuse' ? 900 : 500;
        push(p.sc === 'reuse' ? `Later a mistake in the app sends another payment of 900${k ? ' with the old key K' : ''}.` : `The phone waits, gives up and asks again.${k ? ' It is the same wish, so it uses the same key.' : ''}`, 'request 2', '', { a: P, b: S, t: k ? `pay ${amount}, key K` : `pay ${amount}` });
        if (k) {
          if (p.sc === 'reuse') { push('The key is there, but it belongs to a request for 500. The server refuses.', '500 ≠ 900, status 422', p.pr === 'tx' ? ['claim', 'cmp'] : 'look', { a: S, b: B, t: 'K was for 500' }); push('The phone gets an error at once, and the programmer finds the mistake.', 'answer 422', 'cmp', { a: S, b: P, t: '422, wrong use', col: 'red' }); }
          else { push('The key is there, and the amount is the same. The payment is not made again.', 'K is known', p.pr === 'tx' ? ['claim', 'same'] : ['look', 'old'], { a: S, b: B, t: 'K is known' }); push('The phone gets the old answer. It cannot even see that it was the second try.', 'the same answer', p.pr === 'tx' ? 'same' : 'old', { a: S, b: P, t: 'paid, number 1' }); }
        } else { pays.push(amount); push(p.sc === 'reuse' ? 'Without a key the server sees two different payments, and that is what they are.' : 'The server cannot know that it is the same wish. It takes the money a second time.', 'payments: 2', 'pay', { a: S, b: B, t: 'save payment 2', col: p.sc === 'reuse' ? 'accent' : 'red' }); push('The answer arrives.', 'answer 2', 'ans', { a: S, b: P, t: 'paid, number 2' }); }
      } else {
        push('The finger is quick. Two equal requests leave the phone in the same moment.', 'requests 1 and 2', '', { a: P, b: S, t: rq + ' (1)' }); msgs.push({ a: P, b: S, t: rq + ' (2)' });
        push('Two threads of the server take them at the same time.', 'two threads', '');
        if (p.pr === 'tx') {
          key = 'K, for 500, in work'; push('Thread 1 claims the key K inside its transaction.', 'thread 1 has K', 'claim', { a: S, b: B, t: 'claim K (1)' });
          push('Thread 2 wants to claim K as well. The database makes it wait, because the first transaction is still open.', 'thread 2 waits', 'claim', { a: S, b: B, t: 'claim K (2), waits', col: 'orange', dash: [5, 4] });
          pays.push(500); key = 'K, for 500, done'; ans = 'paid, number 1'; push('Thread 1 saves the payment and the answer and commits.', 'payments: 1', ['pay', 'note'], { a: S, b: B, t: 'save payment 1' });
          push('Now thread 2 may go on. It sees that K is taken and reads the saved answer.', 'K is known', 'same', { a: S, b: B, t: 'read the answer (2)' });
          push('Both requests get the same answer.', 'one payment, two equal answers', ['ans', 'same'], { a: S, b: P, t: 'paid, number 1, twice' });
        } else {
          if (k) { push('Thread 1 looks for K. It is not there.', 'thread 1: no K', 'look', { a: S, b: B, t: 'is K there? (1)' }); push('Thread 2 looks for K a thousandth of a second later. It is still not there.', 'thread 2: no K', 'look', { a: S, b: B, t: 'is K there? (2)' }); }
          pays.push(500); push('Thread 1 saves its payment.', 'payments: 1', 'pay', { a: S, b: B, t: 'save payment 1' }); if (k) { key = 'K, for 500, done'; ans = 'paid, number 1'; }
          pays.push(500); push(k ? 'Thread 2 has already looked, so it saves a payment, too.' : 'Thread 2 does the same.', 'payments: 2', 'pay', { a: S, b: B, t: 'save payment 2', col: 'red' });
          push('Both answers arrive. The customer has paid twice.', 'two payments', 'ans', { a: S, b: P, t: 'paid, number 1 and 2' });
        }
      }
      return SMZ.done(fr, p);
    },
    paint(z, f) {
      const n = Math.max(8, f.msgs.length), step = 330 / (n + 0.5), xs = SDZ.lanes(z, ['Phone', 'Server', 'Database'], 50, 400, 8, z.H - 8, { max: 90 });
      const L = { phone: xs[0], server: xs[1], db: xs[2] };
      f.msgs.forEach((m, i) => { const y = 52 + i * step; SDZ.msg(z, L[m.a], L[m.b], y, y + 10, m.t, { col: m.col || (i === f.msgs.length - 1 ? 'accent' : 'ink2'), lost: m.lost, dash: m.dash }); });
      const x = 468, w = z.W - x - 14;
      FDZ.node(z, x, 30, w, 104, 'Payments', '', { col: f.pays.length > 1 && f.p.sc !== 'reuse' ? 'red' : 'green', on: f.pays.length > 0 });
      f.pays.forEach((v, i) => SMZ.label(z, `number ${i + 1}: ${v} rupees`, x + 10, 76 + i * 22, { s: 12.5 })); if (!f.pays.length) SMZ.label(z, 'none', x + 10, 76, { b: false, c: z.col.ink2 });
      FDZ.node(z, x, 150, w, 74, 'Keys', f.p.pr === 'none' ? 'not used' : f.key || 'none', { col: f.key ? 'orange' : undefined, dim: f.p.pr === 'none' });
      FDZ.node(z, x, 240, w, 74, 'Saved answer', f.p.pr === 'none' ? 'not used' : f.ans || 'none', { col: f.ans ? 'orange' : undefined, dim: f.p.pr === 'none' });
    }
  });
})();

/* =====================================================================================================
   5.2  Two systems, one crash, and the outbox
   ===================================================================================================== */
(() => {
  const WAY = { db: 'save the order, then send the event', log: 'send the event, then save the order', out: 'save order and note together, a relay sends' };
  CW.trace('sdmoutbox', {
    title: 'An order in the database and an event in the log',
    sub: 'Both must happen or none of them. Choose the way and the moment of the crash. The relay is a small program that starts again after a crash.',
    ask: 'The shop saves the order and tells everybody about it. Between the two the power fails. Who notices that something is missing?',
    rule: 'TWO SYSTEMS CANNOT CHANGE IN ONE STEP.  ONE TABLE CAN HOLD BOTH',
    take: f => { const l = f[f.length - 1]; return l.ord && !l.ev.length ? 'The order exists and nobody was told. No program will ever repair this by itself, because nothing says that something is missing.' : !l.ord && l.ev.length ? 'Everybody was told about an order that does not exist. The mail is sent, the parcel is packed, and nobody has bought anything.' : l.ev.length > 1 ? 'The event came twice, and it carries the same id. That is the price of the outbox, and the reader can repair it. A missing event could not be repaired.' : l.ord ? 'The order and the event agree.' : 'Nothing happened at all. The customer sees an error and tries again, and the two systems agree.'; },
    W: 660, H: 340,
    params: [
      { k: 'way', label: 'The way', type: 'select', v: 'db', opts: Object.entries(WAY) },
      { k: 'cr', label: 'The crash comes after step (0 = never)', min: 0, max: 5, v: 1 }
    ],
    tips: [
      { t: 'Database first, crash after step 1. The order is saved and nobody hears of it.', set: { way: 'db', cr: 1 }, play: true },
      { t: 'Event first, the same crash. An event about nothing.', set: { way: 'log', cr: 1 }, play: true },
      { t: 'With the outbox, crash before the commit. Both are gone, and that is fine.', set: { way: 'out', cr: 2 }, play: true },
      { t: 'With the outbox, the relay crashes after sending and before it has crossed out the note.', set: { way: 'out', cr: 4 }, play: true }
    ],
    code: { python: `@o1 database.save(order)                 # two systems
@o2 log.send(event)

with database.transaction():         # outbox
@t1     database.save(order)
@t2     database.save_note(event)
@t3     # commit: both or none

while True:                          # the relay
@r1     for note in oldest_notes():
@r2         log.send(note.event)
@r3         delete(note)` },
    frames(p) {
      let ord = false, note = false, open = false, st = 0; const ev = [], fr = [];
      const push = (say, calc, line, o = {}) => fr.push({ ord, note, open, ev: ev.slice(), say, calc, line, ...o });
      const crash = who => p.cr && st === p.cr ? who : '';
      push('A customer orders. Nothing is saved yet.', 'order 12', '');
      if (p.way !== 'out') {
        const a = () => { ord = true; push(`Step ${st}. The shop saves the order in the database.`, 'database: order 12', 'o1', { hot: 'db' }); }, b = () => { ev.push('e12'); push(`Step ${st}. The shop sends the event to the log.`, 'log: e12', 'o2', { hot: 'log' }); };
        const l = p.way === 'db' ? [a, b] : [b, a];
        for (const g of l) { st++; g(); if (crash('shop')) { push(`The shop crashes. ${st === 1 ? 'The second step never happens. After the restart nobody remembers it.' : 'Both steps were done, so nothing is missing.'}`, 'crash', '', { dead: 'shop' }); break; } }
      } else {
        open = true; st = 1; ord = true; push('Step 1. The shop opens a transaction and writes the order. Nobody else can see it yet.', 'order 12, not committed', 't1', { hot: 'db' });
        const die = () => { open = false; ord = false; note = false; push('The shop crashes before the commit. The database takes everything back.', 'rolled back', '', { dead: 'shop' }); };
        if (crash(1)) { die(); return SMZ.done(fr, p); }
        st = 2; note = true; push('Step 2. In the same transaction it writes a note about the event into the table outbox.', 'note e12, not committed', 't2', { hot: 'note' });
        if (crash(1)) { die(); return SMZ.done(fr, p); }
        st = 3; open = false; push('Step 3. Commit. The order and the note become visible in one moment. The customer gets the answer now.', 'committed together', 't3', { hot: 'db' });
        if (crash(1)) push('The shop crashes. That does not matter any more. The note is safe in the database.', 'crash, nothing lost', '', { dead: 'shop' });
        st = 4; ev.push('e12'); push('Step 4. The relay finds the note and sends the event to the log.', 'log: e12', ['r1', 'r2'], { hot: 'log' });
        if (crash(1)) { push('The relay crashes before it could delete the note.', 'crash, the note is still there', '', { dead: 'relay' }); ev.push('e12'); push('The relay starts again, finds the note and sends the event a second time. It has the same id.', 'log: e12, e12', ['r1', 'r2'], { hot: 'log' }); }
        st = 5; note = false; push(`Step ${st}. The relay deletes the note. The work is done.`, 'outbox empty', 'r3', { hot: 'note' });
        if (p.cr === 5) push('The relay crashes. Nothing is open, so nothing happens.', 'crash, nothing lost', '', { dead: 'relay' });
      }
      return SMZ.done(fr, p);
    },
    paint(z, f) {
      const out = f.p.way === 'out', dead = f.dead;
      const s = FDZ.node(z, 14, 40, 130, 110, 'Shop', dead === 'shop' ? 'crashed' : 'takes order 12', { col: dead === 'shop' ? 'red' : 'accent', on: dead === 'shop' });
      const d = FDZ.node(z, 206, 20, 230, 190, 'Database', '', { col: 'cv', on: f.hot === 'db' || f.hot === 'note', dash: f.open ? [6, 4] : undefined });
      SMZ.label(z, 'table orders', 218, 62, { s: 11, b: false, c: z.col.ink2 }); SMZ.chip(z, 218, 70, 206, 34, f.ord ? 'order 12' : 'empty', { col: f.ord ? (f.open ? 'orange' : 'green') : undefined, on: f.hot === 'db', dim: !f.ord, dash: f.open ? [5, 4] : undefined });
      SMZ.label(z, 'table outbox', 218, 130, { s: 11, b: false, c: z.col.ink2 }); SMZ.chip(z, 218, 138, 206, 34, !out ? 'not used' : f.note ? 'note e12' : 'empty', { col: f.note ? (f.open ? 'orange' : 'green') : undefined, on: f.hot === 'note', dim: !f.note, dash: f.open ? [5, 4] : undefined });
      if (f.open) SMZ.label(z, 'transaction is open', 218, 196, { s: 11.5, c: z.col.ink2 });
      const r = FDZ.node(z, 500, 20, 146, 72, 'Relay', !out ? 'not used' : dead === 'relay' ? 'crashed' : 'looks for notes', { col: dead === 'relay' ? 'red' : out ? 'accent' : undefined, on: dead === 'relay', dim: !out });
      const g = FDZ.node(z, 500, 138, 146, 72, 'Log', '', { col: 'teal', on: f.hot === 'log' }); f.ev.forEach((e, i) => SMZ.chip(z, 510 + i * 46, 168, 42, 30, e, { col: f.ev.length > 1 ? 'orange' : 'green', on: i === f.ev.length - 1 && f.hot === 'log' }));
      if (f.hot === 'db' || (f.hot === 'note' && f.open)) FDZ.link(z, s, d, '', { col: 'accent' });
      if (f.hot === 'log') { if (out) FDZ.link(z, r, g, 'send', { col: 'green' }); else FDZ.link(z, d, g, '', { col: 'green' }); }
      if (f.hot === 'note' && !f.open && out) FDZ.link(z, r, d, '', { col: 'accent' });
      const ok = f.ord === (f.ev.length > 0) || (out && f.note);
      FDZ.node(z, 14, 232, z.W - 28, 88, f.open ? 'In the middle of a transaction' : ok ? 'The two agree' : 'The two do not agree', f.open ? 'Nobody outside can see anything yet.' : !f.ord && !f.ev.length ? 'No order and no event.' : f.ord && f.ev.length ? `The order exists, and the log has ${f.ev.length === 1 ? 'one event' : 'the event twice'}.` : f.ord ? (f.note ? 'The order exists, and a note promises the event.' : 'The order exists, and there is no event.') : 'There is an event and no order.', { col: f.open ? 'orange' : ok ? 'green' : 'red', on: true, s: 13 });
    }
  });
})();

/* =====================================================================================================
   5.2  Change data capture: reading the log of the database with a slot
   ===================================================================================================== */
(() => {
  CW.trace('sdmcdc', {
    title: 'Reading the diary of the database',
    sub: 'Each word is one entry in the write ahead log. A1 is the first change of transaction A, A+ its commit and A- its rollback. The slot remembers how far the reader has confirmed.',
    ask: 'The database writes every change into its own log anyway. Can another program read along, without the shop knowing?',
    rule: 'CHANGES COME OUT AT THE COMMIT, IN THE ORDER OF THE COMMITS',
    take: f => { const l = f[f.length - 1]; return `${l.out.length} changes came out, in the order of the commits.${l.gone ? ' What was rolled back never appeared.' : ''}${l.twice ? ` ${SMZ.s(l.twice, 'change')} came twice, because the reader crashed before it had confirmed.` : ''}${l.sleep ? ' While the reader was away, the database had to keep its log.' : ''}`; },
    W: 660, H: 340,
    params: [
      { k: 'wal', label: 'The log, one word for each entry', type: 'text', v: 'A1 B1 A2 B+ C1 A+ C- D1 D+' },
      { k: 'away', label: 'The reader is away for ... entries', min: 0, max: 8, v: 0 },
      { k: 'cr', label: 'It crashes before confirming commit number', min: 0, max: 4, v: 0 }
    ],
    tips: [
      { t: 'Four transactions, mixed. A begins first and commits after B. C is rolled back.', set: { wal: 'A1 B1 A2 B+ C1 A+ C- D1 D+', away: 0, cr: 0 }, play: true },
      { t: 'The reader sleeps for seven entries. Watch the log that must be kept.', set: { wal: 'A1 B1 A2 B+ C1 A+ C- D1 D+', away: 7, cr: 0 }, play: true },
      { t: 'It crashes after handling the second commit, before it could say so.', set: { wal: 'A1 B1 A2 B+ C1 A+ C- D1 D+', away: 0, cr: 2 }, play: true }
    ],
    code: { python: `for entry in write_ahead_log.from_(slot.place):
@buf     if entry.is_change:
@buf2         waiting[entry.tx].append(entry)
@rb     elif entry.is_rollback:
@rb2         del waiting[entry.tx]
@com     elif entry.is_commit:
@out         reader.handle(waiting.pop(entry.tx))
@conf         slot.confirm(entry.place)      # older log may go` },
    frames(p) {
      const w = SMZ.words(p.wal.toUpperCase(), 'The log', 12, 3).map(t => { const m = /^([A-Z])(\d|\+|-)$/.exec(t); if (!m) throw new Error('The log: write a letter and a number for a change, A+ for a commit and A- for a rollback.'); return { x: m[1], k: m[2], t }; });
      const wait = {}, out = [], fr = []; let conf = 0, commits = 0, gone = false, twice = 0, crashed = false;
      const push = (i, len, say, calc, line, o = {}) => fr.push({ w, i, len, wait: JSON.parse(JSON.stringify(wait)), out: out.slice(), conf, gone, twice, sleep: p.away > 1, kept: len - conf, say, calc, line, ...o });
      const away = Math.min(p.away, w.length);
      for (let j = 1; j <= away; j++) push(-1, j, `The shop goes on and writes ${w[j - 1].t}. The reader is away. The database keeps the log from place ${conf} on.`, `kept: ${j} ${j === 1 ? 'entry' : 'entries'}`, '', { zz: true });
      for (let i = 0; i < w.length; i++) {
        const e = w[i], len = Math.max(away, i + 1);
        if (/\d/.test(e.k)) { (wait[e.x] = wait[e.x] || []).push(e.t); push(i, len, `${e.t} is a change of transaction ${e.x}. It is not known yet whether ${e.x} will be committed, so the change is put aside.`, `${e.x} waits: ${wait[e.x].join(', ')}`, ['buf', 'buf2']); }
        else if (e.k === '-') { const n = (wait[e.x] || []).length; delete wait[e.x]; gone = true; push(i, len, `${e.x} was rolled back. ${n ? 'Its changes are thrown away, and the reader never hears of them.' : 'There was nothing to throw away.'}`, `${e.x} rolled back`, ['rb', 'rb2']); if (!Object.keys(wait).length) conf = i + 1; }
        else {
          const ch = wait[e.x] || []; delete wait[e.x]; commits++; ch.forEach(t => out.push({ t, now: true }));
          const bad = commits === p.cr && !crashed;
          push(i, len, `${e.x} commits. Now its ${ch.length === 1 ? 'change goes' : 'changes go'} to the reader${ch.length > 1 ? ', together' : ''}.`, `out: ${ch.join(', ') || 'nothing'}`, ['com', 'out']);
          if (bad) {
            crashed = true; push(i, len, 'The reader handled this and crashes before it has confirmed. The slot does not know about it.', 'crash, not confirmed', '', { dead: true });
            ch.forEach(t => { out.push({ t, now: true, again: true }); twice++; });
            push(i, len, `The reader starts again. The slot offers everything after the last confirmed place, so ${e.x} comes a second time.`, `again: ${ch.join(', ')}`, ['com', 'out']);
          }
          const open = w.findIndex((q, j) => j <= i && wait[q.x]); conf = open >= 0 ? open : i + 1;
          push(i, len, `The reader confirms. ${open >= 0 ? `Transaction ${w[open].x} is still open, so the log is kept from ${w[open].t} on.` : 'Everything up to here may be deleted.'}`, `confirmed ${commits}, kept from ${conf}`, 'conf');
        }
        out.forEach(o => { o.now = false; });
      }
      return SMZ.done(fr.map(f => ({ ...f, out: f.out.map(o => ({ ...o })) })), p);
    },
    paint(z, f) {
      const x = 14, w = z.W - 28, n = Math.max(9, f.w.length);
      SMZ.label(z, 'Write ahead log of the database', x, 20);
      const cw = SMZ.log(z, x, 30, w, 42, f.w.slice(0, f.len).map((e, i) => ({ t: e.t, col: i < f.conf ? undefined : e.k === '+' ? 'green' : e.k === '-' ? 'red' : 'teal', on: i === f.i, dim: i < f.conf })), { slots: n, offs: true });
      if (f.i >= 0) SMZ.mark(z, x + f.i * cw + cw / 2 - 2, 92, f.dead ? 'reader crashed' : 'reader', f.dead ? 'red' : 'accent'); else SMZ.label(z, 'The reader is away', x, 112, { c: z.col.ink2 });
      SMZ.label(z, 'Put aside until the commit', x, 146);
      const ks = Object.keys(f.wait); if (!ks.length) SMZ.label(z, 'nothing', x, 172, { b: false, c: z.col.ink2 });
      ks.forEach((k, i) => SMZ.chip(z, x + i * 150, 154, 142, 32, `${k}: ${f.wait[k].join(', ')}`, { col: 'orange' }));
      SMZ.label(z, 'What the reader has received', x, 216);
      const m = Math.max(8, f.out.length), ow = w / m; for (let i = 0; i < m; i++) { const o = f.out[i]; SMZ.chip(z, x + i * ow, 226, ow - 4, 34, o ? o.t : '', { col: o ? (o.again ? 'red' : 'green') : undefined, dash: o ? undefined : [3, 4], on: o && o.now }); }
      FDZ.meter(z, 14, 284, w, 'entries the database keeps', f.kept, n, { lw: 180, col: f.kept > 5 ? 'red' : 'orange' });
      FDZ.meter(z, 14, 308, w, 'changes received twice', f.twice, 6, { lw: 180, col: 'red' });
    }
  });
})();

/* =====================================================================================================
   5.2  A Kafka transaction around output and place
   ===================================================================================================== */
(() => {
  const M = { plain: 'write the invoice, then save the place', tx: 'both in one transaction' };
  CW.trace('sdmtxn', {
    title: 'Invoice and place, saved together',
    sub: 'The program reads orders, writes an invoice for each and saves its place in the orders. It crashes once, after an invoice was written and before the place was saved.',
    ask: 'A program makes an invoice for each order. It crashes at the worst moment and starts again. How many invoices does the customer get?',
    rule: 'OUTPUT AND PLACE IN ONE TRANSACTION.  READERS SKIP WHAT WAS NOT COMMITTED',
    take: f => { const l = f[f.length - 1]; const c = l.out.filter(o => o.s === 'ok').length; return l.p.mode === 'plain' ? (c > l.n ? `${l.n} orders and ${c} invoices. The place was saved separately, so the crash repeated one.` : 'No crash, no repetition. This tells you nothing about the bad day.') : `The log holds ${l.out.length} invoices, and a careful reader sees ${c}, one for each order. The aborted one lies there and is skipped.`; },
    W: 660, H: 330,
    params: [
      { k: 'mode', label: 'How the program saves', type: 'select', v: 'plain', opts: Object.entries(M) },
      { k: 'cr', label: 'Crash at order (0 = never)', min: 0, max: 4, v: 2 }
    ],
    tips: [
      { t: 'Two separate steps. The crash at order 2 makes a second invoice.', set: { mode: 'plain', cr: 2 }, play: true },
      { t: 'One transaction. The first invoice 2 is marked as aborted.', set: { mode: 'tx', cr: 2 }, play: true },
      { t: 'No crash at all. Both ways look the same, and that is why the mistake is found so late.', set: { mode: 'plain', cr: 0 }, play: true }
    ],
    code: { python: `@init producer.init_transactions()        # stop my old self
for order in consumer:
@beg     producer.begin_transaction()
@pro     producer.produce("invoices", invoice(order))
@off     producer.send_offsets_to_transaction(place)
@com     producer.commit_transaction()` },
    frames(p) {
      const n = 4, tx = p.mode === 'tx', out = [], fr = []; let place = 0, crashed = false;
      const push = (say, calc, line, o = {}) => fr.push({ n, out: out.map(x => ({ ...x })), place, say, calc, line, ...o });
      push(`Four orders wait. The saved place is 0.${tx ? ' The program registers under its name, invoice-maker.' : ''}`, 'place 0', tx ? 'init' : '');
      for (let i = 0; i < n; i++) {
        const o = { t: 'i' + (i + 1), s: tx ? 'open' : 'ok' }; out.push(o);
        push(`It reads order ${i + 1} and writes invoice ${i + 1}.${tx ? ' The transaction is still open, so a careful reader does not see it.' : ' Everybody can see it at once.'}`, `invoice ${i + 1} written`, tx ? ['beg', 'pro'] : 'pro', { cur: i });
        if (i + 1 === p.cr && !crashed) {
          crashed = true; push(`The program crashes. The saved place is still ${place}.`, `crash, place ${place}`, '', { cur: i, dead: true });
          if (tx) { o.s = 'abort'; push('A new copy starts under the same name. Kafka ends the open transaction of the old one and marks it as aborted.', 'old transaction aborted', 'init', { cur: i }); } else push('A new copy starts at the saved place. It cannot see that the invoice was already written.', `start at ${place}`, '', { cur: i });
          i--; continue;
        }
        o.s = 'ok'; place = i + 1; push(tx ? `The place goes into the same transaction, and the commit makes the invoice and the place ${place} valid in one moment.` : `Then it saves the place ${place}.`, `place ${place}`, tx ? ['off', 'com'] : 'off', { cur: i });
      }
      return SMZ.done(fr, p);
    },
    paint(z, f) {
      const x = 14, w = z.W - 28;
      SMZ.label(z, 'Topic orders', x, 20); const cw = SMZ.log(z, x, 30, w, 40, [1, 2, 3, 4].map((v, i) => ({ t: 'order ' + v, col: i < f.place ? 'green' : 'teal', on: i === f.cur })), { slots: 6, offs: true });
      SMZ.mark(z, x + f.place * cw + cw / 2 - 2, 88, 'saved place', 'orange'); if (f.dead) SMZ.label(z, 'crashed', z.W - 70, 104, { c: z.col.red });
      SMZ.label(z, 'Topic invoices, everything that lies in the log', x, 142);
      const C = { ok: 'green', open: 'orange', abort: undefined }; SMZ.log(z, x, 152, w, 40, f.out.map((o, i) => ({ t: o.t, col: C[o.s], cut: o.s === 'abort', on: i === f.out.length - 1 && f.cur !== undefined })), { slots: 6, offs: true });
      const seen = f.out.filter(o => o.s === 'ok');
      FDZ.node(z, x, 226, (w - 12) / 2, 84, 'read_uncommitted sees', f.out.map(o => o.t).join('  ') || 'nothing', { s: 14 });
      const dup = new Set(seen.map(o => o.t)).size < seen.length;
      FDZ.node(z, x + (w + 12) / 2, 226, (w - 12) / 2, 84, 'read_committed sees', seen.map(o => o.t).join('  ') || 'nothing', { s: 14, col: dup ? 'red' : 'green', on: true });
    }
  });
})();
