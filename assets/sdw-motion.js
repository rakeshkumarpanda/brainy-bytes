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
