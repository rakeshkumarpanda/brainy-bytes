/* ===== System Design, section 4 Distributed systems theory: animations of chapters 4.4 (consensus, leases and
   coordination) and 4.5 (transactions). Uses SDD from assets/sdw-dist.js, FDZ, MLZ and CW. ===== */

/* =====================================================================================================
   4.4  The same orders in the same order give the same state
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const parse = s => {
    const L = String(s).split(/[\s,]+/).filter(Boolean).map(t => { const m = /^([+\-*])(\d{1,3})$/.exec(t); if (!m) throw new Error(`"${t}" is not an order. Use +10, -5 or *2.`); return [m[1], +m[2]]; });
    if (!L.length || L.length > 6) throw new Error('Type one to six orders.');
    return L;
  };
  const run = (v, [o, n]) => o === '+' ? v + n : o === '-' ? v - n : v * n;
  CW.trace('sdstate', {
    title: 'Three copies and one list of orders',
    sub: 'Each server starts at 100 and carries out orders such as +10 or *2. Server 3 receives two neighbours in the wrong order. Choose where, or 0 for nowhere.',
    ask: 'All three servers get the same orders. Why is that not enough?',
    rule: 'SAME START + SAME ORDERS + SAME SEQUENCE = SAME STATE',
    take: f => f[f.length - 1].ok ? 'Nobody had to compare the balances. The same list was enough. So the whole task is to agree on one list.' : 'No order was lost, and still server 3 has another balance. The servers must agree on the sequence and not only on the orders.',
    W: 660, H: 360,
    params: [
      { k: 's', label: 'Orders', type: 'text', v: '+10 *2 -30 +5' },
      { k: 'w', label: 'Server 3 swaps this one with the next', min: 0, max: 5, v: 1 }
    ],
    tips: [
      { t: 'The first two orders are swapped.', set: { s: '+10 *2 -30 +5', w: 1 }, play: true },
      { t: 'The same sequence everywhere.', set: { s: '+10 *2 -30 +5', w: 0 }, play: true },
      { t: 'Swapped, but only additions. It works by luck.', set: { s: '+10 +20 -30 +5', w: 1 }, play: true }
    ],
    code: { python: `balance = 100
for order in log:
@run     balance = carry_out(order, balance)` },
    frames(p) {
      const L = parse(p.s), three = L.slice(); if (p.w > 0 && p.w < L.length) [three[p.w - 1], three[p.w]] = [three[p.w], three[p.w - 1]];
      const logs = [L, L, three], v = [100, 100, 100], fr = [];
      fr.push({ logs, v: v.slice(), i: -1, say: 'All three servers begin with 100. Each has its own list of orders.', calc: '100, 100, 100', line: [] });
      L.forEach((_, i) => { const old = v.slice(); logs.forEach((g, r) => { v[r] = run(v[r], g[i]); }); fr.push({ logs, v: v.slice(), i, say: `Order ${i + 1}. Servers 1 and 2 carry out ${L[i].join('')} and have ${v[0]}. Server 3 carries out ${three[i].join('')} and has ${v[2]}.`, calc: [`${old[0]} ${L[i].join(' ')} = ${v[0]}`, `${old[2]} ${three[i].join(' ')} = ${v[2]}`], line: 'run' }); });
      const ok = v[0] === v[2];
      fr.push({ logs, v: v.slice(), i: L.length, fin: true, ok, say: ok ? `All have ${v[0]}.` : `Servers 1 and 2 have ${v[0]}, and server 3 has ${v[2]}.`, calc: v.join(', '), line: [] });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      f.logs.forEach((g, r) => {
        const y = 40 + r * 88; D.text(z.g, `Server ${r + 1}`, 14, y + 26, { s: 13, b: true, c: c.ink });
        g.forEach((o, i) => { const x = 96 + i * 70, on = i === f.i, d = o !== f.logs[0][i]; MLZ.rr(z.g, x, y, 62, 44, 8, { fill: i <= f.i ? FDZ.tint(z, d ? 'red' : 'accent', on ? 0.45 : 0.22) : c.surf, stroke: on ? FDZ.col(z, d ? 'red' : 'accent') : c.line, w: on ? 2.4 : 1.2 }); D.text(z.g, o.join(''), x + 31, y + 23, { a: 'center', bl: 'middle', s: 14, b: true, c: c.ink }); });
        const bad = f.v[r] !== f.v[0]; MLZ.rr(z.g, 540, y, 106, 44, 8, { fill: FDZ.tint(z, bad ? 'red' : 'green', 0.3), stroke: FDZ.col(z, bad ? 'red' : 'green'), w: 1.8 }); D.text(z.g, String(f.v[r]), 593, y + 23, { a: 'center', bl: 'middle', s: 17, b: true, c: c.ink });
      });
      if (f.fin) FDZ.banner(z, f.ok ? 'Three equal copies' : 'The copies are different for ever', f.ok);
    }
  });
})();

/* =====================================================================================================
   4.4  Who asks first: random timers and votes
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdelection', {
    title: 'The first one to lose patience',
    sub: 'The leader is dead. Each of the five servers waits for its own random time. Whoever is first asks the others for their votes. A message needs some time to arrive. Type the five times and the travel time.',
    ask: 'Five people want to speak on the telephone at the same moment. How do they find out who begins?',
    rule: 'ONE VOTE FOR EACH SERVER IN EACH TERM.  THREE OF FIVE VOTES MAKE A LEADER',
    take: f => { const l = f[f.length - 1]; return l.win ? 'One server was clearly first, and its request arrived before the others lost patience. Random times make this the normal case.' : 'Too many were awake at the same time, and the votes were split. Nothing bad has happened. New random times are drawn, and a new term begins.'; },
    W: 660, H: 420,
    params: [
      { k: 't', label: 'Timers of S1 to S5 (ms)', type: 'text', v: '230 165 280 190 250' },
      { k: 'd', label: 'Travel time (ms)', min: 1, max: 60, v: 15 }
    ],
    tips: [
      { t: 'S2 is first, with 25 ms to spare.', set: { t: '230 165 280 190 250', d: 15 }, play: true },
      { t: 'The same timers on a slow line.', set: { t: '230 165 280 190 250', d: 40 }, play: true },
      { t: 'Timers too close together. A split vote.', set: { t: '170 165 172 168 175', d: 15 }, play: true }
    ],
    code: {
      python: `def timer_runs_out():
@cand     term += 1
@self     voted_for = me; votes = 1
@ask     ask_all_for_votes(term)

def asked(candidate, their_term):
@once     if voted_for in (None, candidate):
@yes         voted_for = candidate; return yes
@no     return no`
    },
    frames(p) {
      const t = SDD.ints(p.t, 50, 400, 'The timers'); if (t.length !== 5) throw new Error('Type exactly five times.');
      const S = SDD.story(), mx = Math.max(...t), first = Math.min(...t), T = Math.min(mx + 30, first + p.d * 3 + 90), base = { T, d: p.d };
      const add = o => S.add({ ...base, ...o });
      add({ say: 'The heartbeats of the old leader have stopped. Every server waits for its own time.', calc: `timers: ${t.join(', ')} ms`, span: t.map((q, r) => ({ r, a: 0, b: Math.min(q, T), s: `waits ${q} ms`, col: 'cv', dash: [4, 3] })), line: [] });
      const order = [0, 1, 2, 3, 4].sort((a, b) => t[a] - t[b]), cand = order.filter(i => t[i] <= first + p.d), votes = {}; cand.forEach(i => { votes[i] = [i]; });
      cand.forEach((i, j) => add({ cand: cand.slice(0, j + 1), ev: { r: i, t: t[i], s: `S${i + 1} asks`, up: true, col: 'purple' }, msg: [0, 1, 2, 3, 4].filter(q => q !== i).map(q => ({ a: i, ta: t[i], b: q, tb: t[i] + p.d, col: 'purple' })), say: `${j ? 'Before it hears of that' : 'After ' + t[i] + ' ms'}, S${i + 1} loses patience${j ? ' too' : ''}. It raises its term, votes for itself and asks the four others.`, calc: `S${i + 1}: 1 vote`, line: ['cand', 'self', 'ask'] }));
      const say = [];
      [0, 1, 2, 3, 4].filter(i => !cand.includes(i)).forEach(v => { const c = cand.slice().sort((a, b) => t[a] - t[b] || Math.abs(a - v) - Math.abs(b - v))[0]; votes[c].push(v); say.push([v, c]); });
      if (say.length) add({ cand, votes, say: `The others vote for the request that reaches them first: ${say.map(([v, c]) => `S${v + 1} for S${c + 1}`).join(', ')}.`, calc: cand.map(i => `S${i + 1}: ${votes[i].length}`), ev: say.map(([v, c]) => ({ r: v, t: t[c] + p.d, s: `votes S${c + 1}`, col: 'green', dx: 18 })), line: ['once', 'yes'] });
      if (cand.length > 1) add({ cand, votes, say: 'The candidates have given their votes to themselves and refuse each other.', calc: cand.map(i => `S${i + 1}: ${votes[i].length}`), line: 'no' });
      const w = cand.find(i => votes[i].length >= 3);
      add({ cand, votes, fin: true, win: w !== undefined, w, say: w !== undefined ? `S${w + 1} has ${votes[w].length} of 5 votes. It is the leader and sends heartbeats at once, so that no other timer runs out.` : 'Nobody has three votes. This term stays without a leader. All draw new times and try again.', calc: cand.map(i => `S${i + 1}: ${votes[i].length} of 5`), line: [] });
      return S.fr;
    },
    paint(z, f, fr, k) {
      SDD.paint(z, f, k, { rows: ['S1', 'S2', 'S3', 'S4', 'S5'], T: f.T, y0: 44, gap: 62, x0: 62 });
      if (f.votes) D.text(z.g, 'Votes:  ' + f.cand.map(i => `S${i + 1} has ${f.votes[i].length}`).join('     '), 14, 352, { s: 14, b: true, c: z.col.ink });
      if (f.fin) FDZ.banner(z, f.win ? `S${f.w + 1} is the new leader` : 'Split vote: try again with new timers', f.win);
    }
  });
})();

/* =====================================================================================================
   4.4  Finding the last common entry
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdraftlog', {
    title: 'Walk back until the lists agree',
    sub: 'Each number is the term in which an entry was written. A follower was away or followed another leader. Type both lists. The leader never changes its own list.',
    ask: 'Two people have copied the same book by hand, and somewhere the copies begin to differ. How do you find the place quickly?',
    rule: 'A FOLLOWER ACCEPTS NEW ENTRIES ONLY IF THE ENTRY JUST BEFORE THEM IS THE SAME',
    take: 'If two lists have an entry with the same position and the same term, then everything before it is equal as well. So one small comparison is enough to be sure of the whole past.',
    W: 660, H: 330,
    params: [
      { k: 'l', label: 'Leader', type: 'text', v: '1 1 2 4 4' },
      { k: 'f', label: 'Follower', type: 'text', v: '1 1 2 3 3 3' }
    ],
    tips: [
      { t: 'The follower has three entries that the leader never saw.', set: { l: '1 1 2 4 4', f: '1 1 2 3 3 3' }, play: true },
      { t: 'The follower was only away.', set: { l: '1 1 2 4 4', f: '1 1' }, play: true },
      { t: 'Everything after the first entry is different.', set: { l: '1 3 3 3', f: '1 2 2' }, play: true }
    ],
    code: {
      python: `def append(prev, prev_term, new):
@check     if term_at(prev) != prev_term:
@no         return "no"            # the leader steps back by one
@cut     drop_conflicts_after(prev)
@add     log.extend(new)
@yes     return "ok"`
    },
    frames(p) {
      const L = SDD.ints(p.l, 1, 9, 'Terms', 9), F = SDD.ints(p.f, 1, 9, 'Terms', 9);
      [L, F].forEach(a => a.forEach((v, i) => { if (i && v < a[i - 1]) throw new Error('Terms never go down in a list.'); }));
      const fr = []; let next = L.length, f = F.slice(), tries = 0;
      fr.push({ L, f: f.slice(), next: null, say: `The leader has ${L.length} entries. It begins with the guess that the follower has them all.`, calc: `ask about entry ${L.length}`, line: [] });
      while (next > 0 && f[next - 1] !== L[next - 1]) { tries++; fr.push({ L, f: f.slice(), next, bad: true, say: `Is your entry ${next} from term ${L[next - 1]}? The follower ${f[next - 1] === undefined ? 'has no entry ' + next : 'has term ' + f[next - 1] + ' there'}. No. The leader steps back by one.`, calc: `entry ${next}: ${f[next - 1] ?? 'none'} ≠ ${L[next - 1]}`, line: ['check', 'no'] }); next--; }
      tries++;
      fr.push({ L, f: f.slice(), next, good: true, say: next ? `Is your entry ${next} from term ${L[next - 1]}? Yes. So everything up to entry ${next} is the same in both lists.` : 'The leader has reached the beginning. Before the first entry both lists are empty, so they agree there.', calc: next ? `entry ${next}: ${f[next - 1]} = ${L[next - 1]} ✓` : 'start', line: 'check' });
      const gone = next < L.length ? f.length - next : 0;
      if (gone > 0) { fr.push({ L, f: f.slice(), next, cut: next, say: `The follower drops its ${gone} entr${gone > 1 ? 'ies' : 'y'} after position ${next}. ${gone > 1 ? 'They were' : 'It was'} never confirmed, or this leader would not have been elected.`, calc: `drop ${f.slice(next).join(', ')}`, line: 'cut' }); f = f.slice(0, next); }
      if (next < L.length) { f = f.concat(L.slice(next)); fr.push({ L, f: f.slice(), next, neu: next, say: `It takes over entries ${next + 1} to ${L.length} from the leader.`, calc: `add ${L.slice(next).join(', ')}`, line: 'add' }); }
      fr.push({ L, f: f.slice(), next: null, fin: true, say: `Both lists are the same, after ${tries} question${tries > 1 ? 's' : ''}.`, calc: f.join(' '), line: 'yes' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, TC = ['', 'accent', 'green', 'purple', 'orange', 'red', 'accent', 'green', 'purple', 'orange'];
      for (let i = 0; i < 9; i++) D.text(z.g, i + 1, 128 + i * 57, 40, { a: 'center', s: 11, c: c.ink2 });
      [['Leader', f.L], ['Follower', f.f]].forEach(([n, a], r) => {
        const y = 54 + r * 100; D.text(z.g, n, 14, y + 28, { s: 13, b: true, c: c.ink });
        a.forEach((v, i) => { const x = 102 + i * 57, cut = r && f.cut !== undefined && i >= f.cut, ne = r && f.neu !== undefined && i >= f.neu, on = f.next === i + 1; MLZ.rr(z.g, x, y, 52, 46, 8, { fill: FDZ.tint(z, TC[v], cut ? 0.08 : 0.3), stroke: cut ? c.red : on ? FDZ.col(z, f.bad ? 'red' : 'green') : ne ? FDZ.col(z, 'green') : c.line, w: on || ne || cut ? 2.8 : 1.2, dash: cut ? [4, 3] : undefined }); D.text(z.g, `term ${v}`, x + 26, y + 24, { a: 'center', bl: 'middle', s: 12, b: true, c: c.ink }); if (cut) D.line(z.g, x + 6, y + 40, x + 46, y + 6, c.red, 2.4); });
      });
      if (f.next) { const x = 128 + (f.next - 1) * 57; D.line(z.g, x, 104, x, 150, FDZ.col(z, f.bad ? 'red' : 'green'), 2.6, f.bad ? [5, 4] : undefined); SDD.chip(z, f.bad ? 'different' : 'same', x, 127, { s: 12, stroke: FDZ.col(z, f.bad ? 'red' : 'green') }); }
      if (f.fin) FDZ.banner(z, 'The follower has the list of the leader', true);
    }
  });
})();

/* =====================================================================================================
   4.4  Raft with your own hands: elect, write, cut, crash, and watch what is safe
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const HELP = 'Use: timeout 3, set 7, set 7 at 1, cut 1 2 | 3 4 5, heal, crash 1, restart 1, beat.';
  function parse(s) {
    const L = String(s).split(/[,;\n]+/).map(t => t.trim().toLowerCase()).filter(Boolean).map(t => {
      let m;
      if ((m = /^(timeout|crash|restart)\s+s?([1-5])$/.exec(t))) return { c: m[1], n: +m[2] - 1 };
      if ((m = /^set\s+(?:x\s*=\s*)?(\d{1,2})(?:\s+at\s+s?([1-5]))?$/.exec(t))) return { c: 'set', v: +m[1], n: m[2] ? +m[2] - 1 : null };
      if (t === 'heal' || t === 'beat') return { c: t };
      if ((m = /^cut\s+([1-5s |]+)$/.exec(t))) { const g = m[1].replace(/s/g, '').split('|').map(q => q.trim().split(/\s+/).filter(Boolean).map(Number)), a = g.flat(); if (g.length > 1 && a.length === 5 && new Set(a).size === 5) return { c: 'cut', g }; }
      throw new Error(`"${t}" is not clear. ${HELP}`);
    });
    if (!L.length || L.length > 24) throw new Error('Type one to 24 events.');
    return L;
  }
  CW.trace('sdraft', {
    title: 'Break Raft if you can',
    sub: 'Five servers. You decide whose patience ends (timeout), what clients write (set), where the line is cut and who crashes. A filled box is known to be safe. Then switch off one of the rules and watch a confirmed value disappear.',
    ask: 'Two servers both believe that they are the leader. Why does this not lead to two truths?',
    rule: 'CONFIRMED = A MAJORITY HAS IT.  ELECTED = A MAJORITY HAS NOTHING NEWER',
    take: f => { const l = f[f.length - 1]; return l.lost.length ? `The client was told that ${l.lost.join(' and ')} is safe, and it is gone. Without this one rule the majority is only a number.` : l.told.length ? `Every confirmed value is still there: ${l.told.join(', ')}.${l.drop.length ? ` ${l.drop.join(' and ')} disappeared, but nobody was ever told that ${l.drop.length > 1 ? 'they were' : 'it was'} safe.` : ''}` : 'Nothing was confirmed, so nothing could be lost. A leader needs a majority to confirm.'; },
    W: 660, H: 440,
    params: [
      { k: 's', label: 'Your story', type: 'text', v: 'timeout 1, set 5, cut 1 2 | 3 4 5, set 7 at 1, timeout 3, set 8 at 3, heal' },
      { k: 'm', label: 'Rules', type: 'select', v: 'raft', opts: [['raft', 'Raft, complete'], ['blind', 'Voters do not compare lists'], ['old', 'Old entries count as confirmed'], ['two', 'Two copies are enough']] }
    ],
    tips: [
      { t: 'A cut with a leader on each side.', set: { s: 'timeout 1, set 5, cut 1 2 | 3 4 5, set 7 at 1, timeout 3, set 8 at 3, heal', m: 'raft' }, play: true },
      { t: 'The leader dies right after confirming. S5 was cut off and asks for votes.', set: { s: 'timeout 1, cut 1 2 3 4 | 5, set 5, crash 1, heal, timeout 5, timeout 2', m: 'raft' }, play: true },
      { t: 'The same story, and nobody compares lists.', set: { s: 'timeout 1, cut 1 2 3 4 | 5, set 5, crash 1, heal, timeout 5, set 9 at 5', m: 'blind' }, play: true },
      { t: 'Only two copies before the ok.', set: { s: 'timeout 1, set 5, cut 1 2 | 3 4 5, set 7 at 1, timeout 3, set 8 at 3, heal', m: 'two' }, play: true },
      { t: 'The trap of the old entry. Long, and worth it.', set: { s: 'timeout 1, set 1, cut 1 2 | 3 4 5, set 2 at 1, crash 1, timeout 5, cut 1 2 3 4 | 5, set 3 at 5, crash 5, restart 1, cut 1 2 3 | 4 | 5, timeout 1, timeout 1, crash 1, restart 5, heal, timeout 5, timeout 5', m: 'old' }, play: true }
    ],
    code: {
      python: `def timeout():                        # candidate
@term     term += 1; ask_for_votes(term, my_last_entry)

def vote(term, their_last):
@old     if term < my_term: return no
@newer     if my_last_entry > their_last: return no
@yes     return yes                       # once per term

def replicate():                      # leader
@send     send_entries_to_all()
@maj     if copies > 2 and entry.term == term:
@conf         confirm(entry)`
    },
    frames(p) {
      const E = parse(p.s), fr = [], s = [0, 1, 2, 3, 4].map(() => ({ up: true, term: 0, vote: null, lead: false, log: [], com: 0 }));
      let side = [0, 0, 0, 0, 0]; const told = [], allv = new Map(); const need = p.m === 'two' ? 2 : 3;
      const nm = i => `S${i + 1}`, note = {};
      const lostNow = () => { const L = s.filter(q => q.lead && q.up).sort((a, b) => b.term - a.term)[0]; return L ? told.filter(v => !L.log.some(e => e[1] === v)) : []; };
      const push = (say, calc, line, no = {}, ex = {}) => fr.push({ s: s.map(q => ({ ...q, log: q.log.slice() })), side: side.slice(), note: no, told: told.slice(), lost: lostNow(), drop: [], say, calc, line, ...ex });
      const reach = i => s.map((_, j) => j).filter(j => s[i].up && s[j].up && side[i] === side[j]);
      const last = q => q.log.length ? q.log[q.log.length - 1] : [0, 0];
      function copy(l, why) {
        const L = s[l], R = reach(l), no = {}; let have = 0;
        const hi = R.find(j => s[j].term > L.term);
        if (hi !== undefined) { L.term = s[hi].term; L.vote = null; L.lead = false; no[l] = 'steps down'; push(`${nm(l)} hears from ${nm(hi)} that term ${L.term} has begun. It is no longer the leader and becomes a follower.`, `term ${L.term} is newer`, 'send', no); return; }
        R.forEach(j => {
          have++; if (j === l) return; const F = s[j]; F.term = L.term; if (F.lead) F.lead = false;
          let k = 0; while (k < F.log.length && k < L.log.length && F.log[k][0] === L.log[k][0] && F.log[k][1] === L.log[k][1]) k++;
          const del = k < L.log.length ? F.log.length - k : 0, ad = L.log.length - k;
          if (k < L.log.length) F.log = F.log.slice(0, k).concat(L.log.slice(k));
          no[j] = del > 0 ? `drops ${del}, takes ${ad}` : ad ? `takes ${ad}` : 'has all'; F.com = Math.max(F.com, Math.min(L.com, F.log.length));
        });
        push(`${why} ${nm(l)} sends its list to everybody it can reach: ${R.filter(j => j !== l).map(nm).join(', ') || 'nobody'}.`, `copies: ${have} of 5`, 'send', no);
        let c = L.com;
        for (let n = L.log.length; n > L.com; n--) { const cnt = s.filter((q, j) => R.includes(j) && q.log.length >= n).length; if (cnt >= need && (p.m === 'old' || L.log[n - 1][0] === L.term)) { c = n; break; } }
        if (c > L.com) {
          const neu = L.log.slice(L.com, c).map(e => e[1]); neu.forEach(v => told.includes(v) || told.push(v)); L.com = c; R.forEach(j => { s[j].com = Math.max(s[j].com, Math.min(c, s[j].log.length)); });
          push(`${have} servers have it${need === 3 ? ', a majority' : ', and that is enough here'}. ${nm(l)} tells the client ok for ${neu.join(' and ')}, and tells the others that it is safe.`, `${have} ≥ ${need} → confirmed: ${neu.join(', ')}`, ['maj', 'conf']);
        } else if (L.log.length > L.com) push(have < need ? `Only ${have} server${have > 1 ? 's have' : ' has'} it. That is no majority, so the client gets no ok.` : `${have} servers have it, but the entry comes from an older term. ${nm(l)} may not confirm it by counting. It waits for an entry of its own term.`, have < need ? `${have} < ${need}` : `term ${L.log[L.log.length - 1][0]} ≠ ${L.term}`, 'maj');
      }
      push('Five servers with empty lists, all in term 0. Nobody is the leader.', 'term 0', []);
      E.forEach(e => {
        if (e.c === 'timeout') {
          const C = s[e.n]; if (!C.up) { push(`${nm(e.n)} is down and cannot ask for votes.`, 'nothing', []); return; } if (C.lead) { push(`${nm(e.n)} is the leader itself. Nothing happens.`, 'nothing', []); return; }
          C.term++; C.vote = e.n; const no = { [e.n]: 'votes for itself' }; let v = 1, hi = 0; const c = last(C);
          reach(e.n).forEach(j => {
            if (j === e.n) return; const F = s[j];
            if (F.term > C.term) { no[j] = `no, term ${F.term}`; hi = Math.max(hi, F.term); return; }
            if (F.term < C.term) { F.term = C.term; F.vote = null; F.lead = false; }
            const f = last(F), ok = c[0] > f[0] || (c[0] === f[0] && C.log.length >= F.log.length);
            if (F.vote !== null && F.vote !== e.n) no[j] = `no, voted ${nm(F.vote)}`; else if (!ok && p.m !== 'blind') no[j] = 'no, my list is newer'; else { F.vote = e.n; v++; no[j] = 'yes'; }
          });
          push(`${nm(e.n)} loses patience, goes to term ${C.term} and asks everybody it can reach for a vote.`, `votes: ${v} of 5`, ['term', 'old', 'newer', 'yes'], no);
          if (v >= 3) { C.lead = true; push(`${v} votes are a majority. ${nm(e.n)} is the leader of term ${C.term}.`, `${v} ≥ 3`, 'yes', {}); copy(e.n, 'It speaks at once.'); }
          else { if (hi) { C.term = hi; C.vote = null; } push(hi ? `${nm(e.n)} hears that term ${hi} has already begun. It takes over this number and has no majority.` : `Only ${v} vote${v > 1 ? 's' : ''}. ${nm(e.n)} does not become the leader.`, `${v} < 3`, 'old'); }
        } else if (e.c === 'set') {
          const l = e.n !== null ? e.n : s.map((q, i) => i).filter(i => s[i].lead && s[i].up).sort((a, b) => s[b].term - s[a].term)[0];
          if (l === undefined || !s[l].lead || !s[l].up) { push(`A client wants to write ${e.v}, but ${e.n !== null ? nm(e.n) + ' is not a leader' : 'there is no leader'}. It has to try again later.`, 'no leader', []); return; }
          s[l].log.push([s[l].term, e.v]); allv.set(e.v, 1); push(`A client sends ${e.v} to ${nm(l)}. The leader writes it into its own list, with its term ${s[l].term}.`, `${nm(l)}: entry ${s[l].log.length} = ${e.v}`, 'send', { [l]: `writes ${e.v}` }); copy(l, 'Then');
        } else if (e.c === 'cut') { e.g.forEach((g, i) => g.forEach(n => { side[n - 1] = i; })); push(`The line is cut. ${e.g.map(g => g.map(n => 'S' + n).join(' and ')).join('  |  ')}. The parts cannot hear each other.`, 'cut', []); }
        else if (e.c === 'heal' || e.c === 'beat') { if (e.c === 'heal') { side = [0, 0, 0, 0, 0]; push('The line is back. All can hear each other again.', 'healed', []); } s.map((_, i) => i).filter(i => s[i].lead && s[i].up).sort((a, b) => s[a].term - s[b].term).forEach(i => { if (s[i].lead) copy(i, 'With its next heartbeat'); }); }
        else if (e.c === 'crash') { s[e.n].up = false; s[e.n].lead = false; push(`${nm(e.n)} crashes. Its list stays on its disk.`, `${s.filter(q => q.up).length} servers left`, [], { [e.n]: 'down' }); }
        else { s[e.n].up = true; push(`${nm(e.n)} starts again. It reads its term and its list from the disk and is a follower.`, `${s.filter(q => q.up).length} servers up`, [], { [e.n]: 'is back' }); }
      });
      const L = s.filter(q => q.lead && q.up).sort((a, b) => b.term - a.term)[0], drop = L ? [...allv.keys()].filter(v => !told.includes(v) && !L.log.some(e => e[1] === v)) : [];
      const lost = lostNow();
      push(lost.length ? `The client was told that ${lost.join(' and ')} is safe. The leader does not have it any more.` : told.length ? `Confirmed: ${told.join(', ')}. ${L ? 'The leader has them all.' : 'They lie on a majority of the disks.'}` : 'Nothing was confirmed.', `told: ${told.join(', ') || 'nothing'}${drop.length ? '. Never confirmed: ' + drop.join(', ') : ''}`, [], {}, { fin: true, drop });
      return fr;
    },
    paint(z, f) {
      const c = z.col, TC = ['', 'accent', 'purple', 'green', 'orange', 'red', 'accent'];
      D.text(z.g, 'server', 14, 20, { s: 11, c: c.ink2 }); D.text(z.g, 'term', 116, 20, { a: 'center', s: 11, c: c.ink2 }); D.text(z.g, 'list of orders, colour = term', 146, 20, { s: 11, c: c.ink2 });
      f.s.forEach((q, i) => {
        const y = 32 + i * 58 + f.side[i] * 10, hot = f.note[i];
        if (i && f.side[i] !== f.side[i - 1]) D.line(z.g, 8, y - 9, 652, y - 9, c.red, 2.2, [7, 5]);
        MLZ.rr(z.g, 10, y, 82, 42, 9, { fill: !q.up ? c.bg : FDZ.tint(z, q.lead ? 'orange' : 'accent', q.lead ? 0.5 : 0.14), stroke: q.lead ? FDZ.col(z, 'orange') : hot ? FDZ.col(z, 'accent') : c.line, w: q.lead ? 2.8 : hot ? 2 : 1.2, dash: q.up ? undefined : [4, 3] });
        D.text(z.g, `S${i + 1}`, 51, y + 16, { a: 'center', bl: 'middle', s: 14, b: true, c: c.ink }); D.text(z.g, !q.up ? 'down' : q.lead ? 'leader' : 'follower', 51, y + 31, { a: 'center', bl: 'middle', s: 10.5, c: c.ink });
        D.text(z.g, q.term, 116, y + 22, { a: 'center', bl: 'middle', s: 15, b: true, c: c.ink });
        q.log.slice(-8).forEach((e, j) => { const x = 146 + j * 43, sf = q.log.length > 8 ? j + q.log.length - 8 < q.com : j < q.com, bad = f.lost.includes(e[1]); MLZ.rr(z.g, x, y + 2, 38, 38, 7, { fill: sf ? FDZ.tint(z, TC[Math.min(e[0], 6)], 0.55) : c.surf, stroke: bad ? c.red : FDZ.col(z, TC[Math.min(e[0], 6)]), w: sf ? 2.6 : 1.4, dash: sf ? undefined : [4, 3] }); D.text(z.g, e[1], x + 19, y + 18, { a: 'center', bl: 'middle', s: 14, b: true, c: c.ink }); D.text(z.g, `t${e[0]}`, x + 19, y + 32, { a: 'center', bl: 'middle', s: 9, c: c.ink }); });
        if (hot) D.text(z.g, hot, 648, y + 22, { a: 'right', bl: 'middle', s: MLZ.fit(z.g, hot, 145, 12, { b: true }), b: true, c: FDZ.col(z, /^no|down/.test(hot) ? 'red' : 'accent') });
      });
      D.text(z.g, `Clients were told ok for: ${f.told.join(', ') || 'nothing yet'}`, 14, 380, { s: 13, b: true, c: c.ink });
      if (f.fin) FDZ.banner(z, f.lost.length ? `Broken: ${f.lost.join(' and ')} was confirmed and is lost` : f.told.length ? 'Every confirmed value is still there' : 'Nothing confirmed, nothing lost', !f.lost.length);
    }
  });
})();

/* =====================================================================================================
   4.4  A lock with a number, and a storage that looks at it
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdfence', {
    title: 'A number on every key',
    sub: 'Write your own story. get: ask for the lock. sleep and wake: the program is frozen and goes on. expire: the time of the lock is over. write: write to the storage. A and B are two workers.',
    ask: 'Worker A wakes up and does not know that its lock is long gone. Who can stop it?',
    rule: 'EACH NEW LOCK HAS A HIGHER NUMBER.  THE STORAGE REFUSES LOWER NUMBERS THAN IT HAS SEEN',
    take: f => { const l = f[f.length - 1]; return l.bad ? 'Two workers, both sure that they had the lock, and the older one won. The lock did what it could. It cannot reach into the storage.' : l.ref ? 'The late write reached the storage and was turned away. It did not matter how long A slept or what the clocks said.' : 'No late write in this story. Let a worker sleep before it writes.'; },
    W: 660, H: 400,
    params: [
      { k: 's', label: 'The story', type: 'text', v: 'get A, sleep A, expire, get B, write B, wake A, write A' },
      { k: 'c', label: 'The storage checks the number', type: 'check', v: false }
    ],
    tips: [
      { t: 'The storage takes everything.', set: { s: 'get A, sleep A, expire, get B, write B, wake A, write A', c: false }, play: true },
      { t: 'The same story, and the storage looks at the number.', set: { s: 'get A, sleep A, expire, get B, write B, wake A, write A', c: true }, play: true },
      { t: 'A is late, but B has not written yet. Is it refused?', set: { s: 'get A, sleep A, expire, get B, wake A, write A, write B', c: true }, play: true }
    ],
    code: {
      python: `def write(token, data):
@check     if token < self.highest:
@no         raise TooOld
@keep     self.highest = token
@ok     self.data = data`
    },
    frames(p) {
      const E = String(p.s).split(/[,;]+/).map(t => t.trim().toLowerCase()).filter(Boolean).map(t => { if (t === 'expire') return { c: 'expire' }; const m = /^(get|sleep|wake|write)\s+([ab])$/.exec(t); if (!m) throw new Error(`"${t}" is not clear. Use get A, sleep A, wake A, write A or expire.`); return { c: m[1], w: m[2] === 'a' ? 0 : 1 }; });
      if (!E.length || E.length > 12) throw new Error('Type one to twelve steps.');
      const N = 'AB', w = [{ t: 0, z: false }, { t: 0, z: false }], fr = []; let hold = null, num = 32, high = 0, data = 'empty', by = 0, bad = false, ref = 0;
      const push = (say, calc, line = [], ex = {}) => fr.push({ w: w.map(q => ({ ...q })), hold, num, high, data, c: p.c, bad, ref, say, calc, line, ...ex });
      push('The lock is free. The last lock had the number 32.', 'number = 32');
      E.forEach(e => {
        if (e.c === 'expire') { push(hold === null ? 'No lock is held.' : `The time of the lock is over. The lock service takes it away from ${N[hold]}. ${w[hold].z ? N[hold] + ' is asleep and does not notice.' : ''}`, 'lock free', [], { exp: true }); hold = null; fr[fr.length - 1].hold = null; return; }
        const q = w[e.w], n = N[e.w];
        if (e.c !== 'wake' && q.z) { push(`${n} is asleep and can do nothing.`, `${n} asleep`); return; }
        if (e.c === 'sleep') { q.z = true; push(`${n} is frozen in the middle of its work. Perhaps its memory is being cleaned, or its machine is paused.`, `${n} asleep`, [], { who: e.w }); }
        else if (e.c === 'wake') { q.z = false; push(`${n} wakes up and goes on with the next line. For its program, no time has passed. It still believes that it has the lock.`, `${n} has number ${q.t || 'none'}`, [], { who: e.w }); }
        else if (e.c === 'get') { if (hold !== null) { push(`${n} asks for the lock, but ${N[hold]} has it.`, 'refused', [], { who: e.w }); return; } num++; hold = e.w; q.t = num; push(`${n} gets the lock, and with it the number ${num}.`, `number = ${num}`, [], { who: e.w }); }
        else {
          if (p.c && q.t < high) { ref++; push(`${n} writes with the number ${q.t}. The storage has already seen ${high} and refuses.`, `${q.t} < ${high} ✗`, ['check', 'no'], { who: e.w, wr: 'no' }); return; }
          const late = q.t < by; high = Math.max(high, q.t); if (late) bad = true; by = Math.max(by, q.t); data = `text of ${n} (${q.t || 'no number'})`;
          push(late ? `${n} writes with the old number ${q.t}. The storage does not look at it and takes the write. The newer work is overwritten.` : `${n} writes with the number ${q.t || 'none'}. The storage takes it${p.c ? ` and remembers ${high}` : ''}.`, p.c ? `${q.t} ≥ ${high} ✓` : 'no check', p.c ? ['check', 'keep', 'ok'] : 'ok', { who: e.w, wr: late ? 'bad' : 'ok' });
        }
      });
      push(bad ? `The storage holds the ${data}, although a newer worker had written.` : `The storage holds the ${data}.`, data, [], { fin: true });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      f.w.forEach((q, i) => { const y = 40 + i * 150; SDD.box(z, 14, y, 168, 92, `Worker ${'AB'[i]}`, [q.z ? 'asleep' : 'awake', q.t ? `its number: ${q.t}` : 'no number'], { col: q.z ? 'red' : 'accent', on: f.who === i }); if (f.who === i && f.wr) D.arrow(z.g, 184, y + 46, 462, 172, FDZ.col(z, f.wr === 'ok' ? 'green' : 'red'), 3); if (f.wr === 'no' && f.who === i) { const x = 400, yy = y + 46 + (172 - y - 46) * (216 / 278); D.line(z.g, x - 9, yy - 9, x + 9, yy + 9, c.red, 3.4); D.line(z.g, x - 9, yy + 9, x + 9, yy - 9, c.red, 3.4); } });
      SDD.box(z, 250, 24, 160, 74, 'Lock service', [f.hold === null ? 'free' : `held by ${'AB'[f.hold]}`, `last number: ${f.num}`], { col: 'orange', on: f.hold !== null });
      SDD.box(z, 466, 118, 180, 108, 'Storage', [f.data, f.c ? `highest number: ${f.high || 'none'}` : 'does not look at numbers'], { col: 'cv', on: !!f.wr });
      if (f.fin) FDZ.banner(z, f.bad ? 'The older worker overwrote the newer one' : f.ref ? 'The late write was refused' : 'No late write', !f.bad);
    }
  });
})();

/* =====================================================================================================
   4.4  Redlock on five servers
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdredlock', {
    title: 'Three of five, and a server that forgets',
    sub: 'Five independent servers. lock A: worker A asks all it can reach. lose A 4 5: A cannot reach servers 4 and 5. restart 3: server 3 comes back without its memory. jump 3: the clock of server 3 jumps ahead and the lock runs out early. expire: the time is over everywhere.',
    ask: 'Two workers each have three of five servers. How is that possible, when any two majorities share one?',
    rule: 'HOLDS THE LOCK = AT LEAST 3 OF 5 SERVERS SAID YES IN TIME',
    take: f => f[f.length - 1].bad ? 'The two majorities did share a server. But this server had forgotten its first answer. A majority protects only as long as its members keep their word.' : 'Every server kept its word, so there was at most one holder.',
    W: 660, H: 380,
    params: [
      { k: 's', label: 'The story', type: 'text', v: 'lose A 4 5, lock A, restart 3, lock B' },
      { k: 'w', label: 'A restarted server stays away until old locks are over', type: 'check', v: false }
    ],
    tips: [
      { t: 'Server 3 forgets.', set: { s: 'lose A 4 5, lock A, restart 3, lock B', w: false }, play: true },
      { t: 'The same story, and server 3 waits before it answers again.', set: { s: 'lose A 4 5, lock A, restart 3, lock B', w: true }, play: true },
      { t: 'No restart. The clock of server 3 jumps, so its lock runs out.', set: { s: 'lose A 4 5, lock A, jump 3, lock B', w: true }, play: true },
      { t: 'A good day.', set: { s: 'lock A, lock B, expire, lock B', w: false }, play: true }
    ],
    code: {
      python: `def lock(name, ttl):
@time     begin = now()
@ask     yes = [s for s in servers if s.set_if_free(name, ttl)]
@left     left = ttl - (now() - begin) - drift
@maj     if len(yes) >= 3 and left > 0: return left
@undo     for s in servers: s.delete_if_mine(name)`
    },
    frames(p) {
      const E = String(p.s).split(/[,;]+/).map(t => t.trim().toLowerCase()).filter(Boolean).map(t => { let m; if (t === 'expire') return { c: 'expire' }; if ((m = /^lock ([ab])$/.exec(t))) return { c: 'lock', w: m[1].toUpperCase() }; if ((m = /^(restart|jump) ([1-5])$/.exec(t))) return { c: m[1], n: +m[2] - 1 }; if ((m = /^lose ([ab])((?: [1-5])+)$/.exec(t))) return { c: 'lose', w: m[1].toUpperCase(), g: m[2].trim().split(' ').map(q => +q - 1) }; throw new Error(`"${t}" is not clear. Use lock A, lose A 4 5, restart 3, jump 3 or expire.`); });
      if (!E.length || E.length > 10) throw new Error('Type one to ten steps.');
      const s = [0, 1, 2, 3, 4].map(() => ({ h: null, away: false })), lose = { A: [], B: [] }, has = { A: false, B: false }, fr = []; let bad = false;
      const push = (say, calc, line = [], ex = {}) => fr.push({ s: s.map(q => ({ ...q })), has: { ...has }, lose: { A: lose.A.slice(), B: lose.B.slice() }, bad, say, calc, line, ...ex });
      push('Five servers that know nothing of each other. All are free.', 'free: 5');
      E.forEach(e => {
        if (e.c === 'lose') { lose[e.w] = e.g; push(`Worker ${e.w} cannot reach server ${e.g.map(q => q + 1).join(' and ')}. Its messages are lost on the way.`, `${e.w} reaches ${5 - e.g.length}`); }
        else if (e.c === 'lock') {
          const yes = []; s.forEach((q, i) => { if (!lose[e.w].includes(i) && !q.away && q.h === null) { q.h = e.w; yes.push(i); } });
          push(`Worker ${e.w} asks all servers. Yes from ${yes.map(q => q + 1).join(', ') || 'nobody'}.`, `yes: ${yes.length} of 5`, ['time', 'ask'], { who: e.w, yes });
          if (yes.length >= 3) { has[e.w] = true; if (has.A && has.B) bad = true; push(`${yes.length} of 5 is a majority. ${e.w} holds the lock.${bad ? ' But the other worker still believes that it holds it too.' : ''}`, `${yes.length} ≥ 3 ✓`, ['left', 'maj'], { who: e.w }); }
          else { yes.forEach(i => { s[i].h = null; }); push(`${yes.length} of 5 is not enough. ${e.w} gives back what it has.`, `${yes.length} < 3 ✗`, 'undo', { who: e.w }); }
        } else if (e.c === 'restart') { const o = s[e.n].h; s[e.n].h = null; if (p.w) s[e.n].away = true; push(`Server ${e.n + 1} crashes and starts again. It kept its locks only in memory${o ? `, so it has forgotten its yes to ${o}` : ''}.${p.w ? ' It stays silent until all old locks must be over.' : ' It answers at once, as if nothing had happened.'}`, `server ${e.n + 1}: ${p.w ? 'silent' : 'free'}`, [], { hot: e.n }); }
        else if (e.c === 'jump') { s[e.n].h = null; push(`An administrator corrects the clock of server ${e.n + 1}. For this server the time of the lock is suddenly over, and it is free.`, `server ${e.n + 1}: free`, [], { hot: e.n }); }
        else { s.forEach(q => { q.h = null; q.away = false; }); has.A = has.B = false; push('The time of all locks is over, and both workers know it.', 'free: 5'); }
      });
      push(bad ? 'At one moment both workers held the lock. That is what a lock must prevent.' : 'At no moment did two workers hold the lock.', bad ? 'two holders' : 'at most one holder', [], { fin: true });
      return fr;
    },
    paint(z, f) {
      const c = z.col, X = i => 22 + i * 126;
      ['A', 'B'].forEach((w, r) => { const x = 170 + r * 200; SDD.box(z, x, 14, 130, 66, `Worker ${w}`, [f.has[w] ? 'holds the lock' : 'no lock'], { col: r ? 'purple' : 'accent', on: f.who === w || f.has[w] }); if (f.who === w && f.yes) f.s.forEach((q, i) => { const lost = f.lose[w].includes(i), y = f.yes.includes(i); D.line(z.g, x + 65, 82, X(i) + 55, 158, lost || !y ? c.red : FDZ.col(z, 'green'), y ? 2.8 : 1.4, y ? undefined : [5, 4]); }); });
      f.s.forEach((q, i) => { SDD.box(z, X(i), 160, 112, 86, `Server ${i + 1}`, [q.away ? 'stays silent' : q.h ? `yes to ${q.h}` : 'free'], { col: q.away ? 'red' : q.h === 'A' ? 'accent' : q.h === 'B' ? 'purple' : undefined, on: f.hot === i || !!q.h }); });
      if (f.fin) FDZ.banner(z, f.bad ? 'Two workers held the lock at once' : 'Never more than one holder', !f.bad);
    }
  });
})();

/* =====================================================================================================
   4.4  Gossip: a piece of news in a circle of machines
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdgossip', {
    title: 'How news travels without a list',
    sub: 'One machine has learned that another one is dead. In each round, everybody who knows it tells a few others, chosen at random. Some messages are lost.',
    ask: 'A rumour starts with one person who tells three others each day. How long does it take until a whole village knows it?',
    rule: 'EACH ROUND: EVERYBODY WHO KNOWS IT TELLS k OTHERS',
    take: f => `${f[0].n} machines after ${f[f.length - 1].r} rounds, and no machine ever sent more than ${f[0].k} messages in a round. With ten times as many machines it takes only a few rounds more.`,
    W: 660, H: 420,
    params: [
      { k: 'n', label: 'Machines', min: 8, max: 60, v: 30 },
      { k: 'k', label: 'Tell how many', min: 1, max: 5, v: 3 },
      { k: 'lost', label: 'Lost messages (%)', min: 0, max: 80, v: 0 },
      { k: 'seed', label: 'Chance number', min: 1, max: 50, v: 4 }
    ],
    tips: [
      { t: 'Thirty machines, three messages each.', set: { n: 30, k: 3, lost: 0, seed: 4 }, play: true },
      { t: 'Twice as many machines.', set: { n: 60, k: 3, lost: 0, seed: 4 }, play: true },
      { t: 'Half of all messages are lost.', set: { n: 30, k: 3, lost: 50, seed: 4 }, play: true }
    ],
    code: {
      python: `every_second():
@pick     others = random.sample(members, k)
@send     for o in others: send(o, news)`
    },
    frames(p) {
      let x = p.seed * 7919 + 17; const rnd = () => { x = (x * 1103515245 + 12345) % 2147483648; return x / 2147483648; }; for (let i = 0; i < 5; i++) rnd();
      const know = new Map([[0, 0]]), fr = [{ n: p.n, k: p.k, know: new Map(know), r: 0, L: [], say: 'Machine 1 knows the news. Nobody else does.', calc: '1 knows it', line: [] }]; let r = 0;
      while (know.size < p.n && r < 40) {
        r++; const L = [], neu = new Set();
        [...know.keys()].forEach(a => { const c = new Set(); while (c.size < p.k) { const b = Math.floor(rnd() * p.n); if (b !== a) c.add(b); } c.forEach(b => { const ok = rnd() * 100 >= p.lost; L.push([a, b, ok]); if (ok && !know.has(b)) neu.add(b); }); });
        const old = know.size; neu.forEach(b => know.set(b, r));
        fr.push({ n: p.n, k: p.k, know: new Map(know), r, L, say: `Round ${r}. ${old} machine${old > 1 ? 's' : ''} send${old > 1 ? '' : 's'} ${L.length} messages${p.lost ? `, ${L.filter(q => !q[2]).length} are lost` : ''}. ${neu.size} machine${neu.size === 1 ? ' hears' : 's hear'} the news for the first time.`, calc: `${old} + ${neu.size} = ${know.size} know it`, line: ['pick', 'send'] });
      }
      const l = fr[fr.length - 1]; fr.push({ ...l, L: [], fin: true, all: know.size === p.n, say: know.size === p.n ? `After ${r} rounds everybody knows it.` : 'Even after 40 rounds somebody does not know it.', calc: `${r} rounds`, line: [] });
      return fr;
    },
    paint(z, f) {
      const c = z.col, P = i => { const a = -Math.PI / 2 + 2 * Math.PI * i / f.n; return [250 + 150 * Math.cos(a), 190 + 150 * Math.sin(a)]; }, C = ['red', 'orange', 'accent', 'purple', 'cv', 'green'];
      f.L.forEach(([a, b, ok]) => { const [x, y] = P(a), [u, v] = P(b); D.line(z.g, x, y, u, v, ok ? FDZ.col(z, 'accent') : c.red, ok ? 0.9 : 0.7, ok ? undefined : [3, 4]); });
      for (let i = 0; i < f.n; i++) { const [x, y] = P(i), k = f.know.get(i); D.circle(z.g, x, y, f.n > 40 ? 6.5 : 9, { fill: k === undefined ? c.surf : FDZ.col(z, C[Math.min(k, 5)]), stroke: k === undefined ? c.line : c.surf, w: 1.6 }); }
      D.text(z.g, `Round ${f.r}`, 460, 70, { s: 18, b: true, c: c.ink }); D.text(z.g, `${f.know.size} of ${f.n} know it`, 460, 96, { s: 14, c: c.ink });
      for (let k = 0; k <= Math.min(5, f.r); k++) { const n = [...f.know.values()].filter(v => k === 5 ? v >= 5 : v === k).length; D.circle(z.g, 468, 128 + k * 26, 7, { fill: FDZ.col(z, C[k]) }); D.text(z.g, `${k === 0 ? 'the start' : k === 5 ? 'round 5 and later' : 'round ' + k}: ${n}`, 484, 132 + k * 26, { s: 12.5, c: c.ink }); }
      if (f.fin) FDZ.banner(z, f.all ? `Everybody knows it after ${f.r} rounds` : 'Not everybody knows it', f.all);
    }
  });
})();

/* =====================================================================================================
   4.5  Two doctors, one rule, and nobody on call
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdskew', {
    title: 'Both looked, both were right, both went home',
    sub: 'The rule of the hospital: at least one doctor must be on call. Asha and Bilal both want to go home. Each transaction counts first and then changes its own row. Choose how the database protects them.',
    ask: 'Two people check the same rule and each of them keeps it. How can it be broken afterwards?',
    rule: 'WRITE SKEW: READ THE SAME THINGS, WRITE DIFFERENT THINGS',
    take: f => { const l = f[f.length - 1]; return l.left ? { snap: 'With more doctors, or one after the other, the rule survives. That is luck and not protection.', ser: 'The database noticed that Bilal had decided on something that was no longer true, and refused. His second try saw the new state.', lock: 'The lock on the rows that were counted forced Bilal to wait. When he counted, he saw the truth.' }[l.m] : 'No row was changed by both, so the database saw no conflict. The rule lives between the rows, and nobody looked there.'; },
    W: 660, H: 380,
    params: [
      { k: 'n', label: 'Doctors on call', min: 2, max: 4, v: 2 },
      { k: 'm', label: 'Protection', type: 'select', v: 'snap', opts: [['snap', 'Snapshot (REPEATABLE READ)'], ['ser', 'SERIALIZABLE'], ['lock', 'SELECT with FOR UPDATE']] },
      { k: 'o', label: 'Both at the same time', type: 'check', v: true }
    ],
    tips: [
      { t: 'Both at once, each with a snapshot.', set: { n: 2, m: 'snap', o: true }, play: true },
      { t: 'The same with SERIALIZABLE.', set: { n: 2, m: 'ser', o: true }, play: true },
      { t: 'Lock what you count.', set: { n: 2, m: 'lock', o: true }, play: true },
      { t: 'One after the other. No protection needed.', set: { n: 2, m: 'snap', o: false }, play: true }
    ],
    code: {
      python: `def go_home(me):
@begin     begin()
@count     n = count(on_call)            # for update?
@rule     if n >= 2:
@write         set_on_call(me, False)
@commit     commit()`
    },
    frames(p) {
      const N = ['Asha', 'Bilal', 'Chen', 'Dana'].slice(0, p.n), on = N.map(() => true), fr = [], T = [{ s: 'waiting', n: null }, { s: 'waiting', n: null }];
      const push = (say, calc, line = [], ex = {}) => fr.push({ N, on: on.slice(), T: T.map(t => ({ ...t })), m: p.m, say, calc, line, ...ex }), left = () => on.filter(Boolean).length;
      push(`${p.n} doctors are on call. The rule: at least one.`, `on call: ${p.n}`);
      const count = (i, n) => { T[i] = { s: 'has counted', n }; push(`${N[i]}'s transaction counts ${n} doctor${n > 1 ? 's' : ''} on call${p.m === 'lock' ? ' and locks these rows' : ''}. ${n >= 2 ? 'If it goes, ' + (n - 1) + ' will be left. Fine.' : 'It is the last one.'}`, `${N[i]}: ${n} ${n >= 2 ? '≥ 2 ✓' : '< 2 ✗'}`, ['begin', 'count', 'rule'], { who: i }); return n >= 2; };
      const write = i => { on[i] = false; T[i].s = 'committed'; push(`${N[i]} is set to off call, and the transaction commits.`, `on call: ${left()}`, ['write', 'commit'], { who: i }); };
      const stay = i => { T[i].s = 'stays'; push(`${N[i]} stays, because the rule would be broken.`, 'no change', 'rule', { who: i }); };
      if (!p.o) { count(0, left()); write(0); count(1, left()) ? write(1) : stay(1); }
      else if (p.m === 'lock') { count(0, left()); T[1] = { s: 'waits for the lock', n: null }; push('Bilal wants to count and lock the same rows. They are locked, so he waits.', 'Bilal waits', 'count', { who: 1 }); write(0); push('The lock is free. Now Bilal reads the rows as they are at this moment.', 'lock free', 'count', { who: 1 }); count(1, left()) ? write(1) : stay(1); }
      else {
        const s = left(), a = count(0, s), b = count(1, s); if (a) write(0);
        if (b) {
          if (p.m === 'ser') { T[1].s = 'refused'; push('Bilal wants to commit. The database sees: Bilal has read a row that Asha changed, and Asha has read a row that Bilal is changing. No order one after the other can explain both. It refuses.', 'ERROR 40001', 'commit', { who: 1 }); push('Bilal’s program starts again from the beginning, with a new picture of the table.', 'try again', 'begin', { who: 1 }); count(1, left()) ? write(1) : stay(1); }
          else { push('Bilal still works with his own picture from the beginning. In it, Asha is on call. His row was changed by nobody else, so there is no conflict to report.', `Bilal's picture: ${s} on call`, 'write', { who: 1 }); write(1); }
        }
      }
      push(left() ? `On call tonight: ${N.filter((_, i) => on[i]).join(', ')}.` : 'Nobody is on call tonight.', `on call: ${left()}`, [], { fin: true, left: left() });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      f.T.forEach((t, i) => SDD.box(z, 14 + i * 420, 20, 212, 108, `Transaction of ${f.N[i]}`, [t.n === null ? 'has not counted' : `counted ${t.n} on call`, t.s], { col: t.s === 'refused' ? 'red' : t.s === 'committed' ? 'green' : i ? 'purple' : 'accent', on: f.who === i }));
      D.text(z.g, 'The table', 330, 160, { a: 'center', s: 13, b: true, c: c.ink });
      f.N.forEach((n, i) => { const w = 140, x = 330 - f.N.length * (w + 10) / 2 + i * (w + 10); MLZ.rr(z.g, x, 172, w, 74, 9, { fill: FDZ.tint(z, f.on[i] ? 'green' : 'red', 0.28), stroke: FDZ.col(z, f.on[i] ? 'green' : 'red'), w: 1.8 }); D.text(z.g, n, x + w / 2, 200, { a: 'center', s: 15, b: true, c: c.ink }); D.text(z.g, f.on[i] ? 'on call' : 'at home', x + w / 2, 226, { a: 'center', s: 12.5, c: c.ink }); });
      D.text(z.g, `On call now: ${f.on.filter(Boolean).length}`, 330, 290, { a: 'center', s: 15, b: true, c: c.ink });
      if (f.fin) FDZ.banner(z, f.left ? 'The rule holds' : 'Nobody is on call: the rule is broken', !!f.left);
    }
  });
})();

/* =====================================================================================================
   4.5  Arrows between transactions: who must have come first
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdssi', {
    title: 'Draw an arrow for: must have come before',
    sub: 'Each transaction works on its own picture from its first step. r1x: transaction 1 reads x. w1x: it writes x. c1: it commits. Write your own sequence for up to three transactions.',
    ask: 'Asha must have come before Bilal, and Bilal must have come before Asha. What does this tell you?',
    rule: 'A CIRCLE = NO ORDER ONE AFTER THE OTHER.  TWO DASHED ARROWS IN A ROW = DANGER',
    take: f => { const l = f[f.length - 1]; return l.ref ? l.circle ? 'There would have been a circle. The database refused one transaction before it could close, without making anybody wait.' : 'There was no circle, and still the database refused. It looks for a dangerous pattern that is cheap to find, and accepts a false alarm now and then.' : 'The arrows give an order, so these transactions could have run one after the other.'; },
    W: 660, H: 380,
    params: [{ k: 's', label: 'Steps', type: 'text', v: 'r1x r1y r2x r2y w1x c1 w2y c2' }],
    tips: [
      { t: 'The two doctors. x and y are their rows.', set: { s: 'r1x r1y r2x r2y w1x c1 w2y c2' }, play: true },
      { t: 'One after the other. Only one arrow.', set: { s: 'r1x r1y w1x c1 r2x r2y w2y c2' }, play: true },
      { t: 'Two dashed arrows without a circle. A false alarm.', set: { s: 'r1y r2z w3z c3 w2y c2 w1a c1' }, play: true }
    ],
    code: {
      python: `def commit(me):
@rw     # a --> b: a read what b changed, and did not see it
@pat     for a, p, b in chains_of_two_dashed_arrows():
@first         if b committed first:
@ref             raise SerializationFailure(me)
@ok     make_visible(me)`
    },
    frames(p) {
      const L = String(p.s).toLowerCase().split(/[\s,]+/).filter(Boolean).map(t => { const m = /^(?:([rw])([123])([a-z])|c([123]))$/.exec(t); if (!m) throw new Error(`"${t}" is not clear. Use r1x, w1x or c1.`); return m[4] ? { c: 'c', t: +m[4] } : { c: m[1], t: +m[2], k: m[3] }; });
      if (!L.length || L.length > 16) throw new Error('Type one to 16 steps.');
      const X = {}, fr = [], E = [], seq = [];
      const tx = t => X[t] || (X[t] = { t, start: null, end: null, r: [], w: [], st: 'not begun' });
      [...new Set(L.map(o => o.t))].sort().forEach(tx);
      const snap = () => Object.values(X).map(q => ({ ...q, r: q.r.slice(), w: q.w.slice() }));
      const push = (say, calc, line = [], ex = {}) => fr.push({ L, seq: seq.length, X: snap(), E: E.map(e => ({ ...e })), say, calc, line, ...ex });
      const edge = (a, b, ty, k) => { if (a === b || E.some(e => e.a === a && e.b === b && e.ty === ty)) return false; E.push({ a, b, ty, k }); return true; };
      const live = q => q.st !== 'refused';
      function circle(set) { const g = {}; E.forEach(e => { if (set.has(e.a) && set.has(e.b)) (g[e.a] = g[e.a] || []).push(e.b); }); const dfs = (n, path) => (g[n] || []).some(m => m === path[0] || (!path.includes(m) && dfs(m, path.concat(m)))); return [...set].some(n => dfs(n, [n])); }
      push('Each transaction will see the state from the moment of its first step.', L.map(o => o.c + o.t + (o.k || '')).join(' '));
      let order = 0;
      L.forEach((o, i) => {
        const q = tx(o.t); seq.push(o); const now = [];
        if (q.st === 'refused' || q.st === 'committed') { push(`Transaction ${o.t} is already over.`, 'nothing'); return; }
        if (q.start === null) { q.start = i; q.st = 'running'; }
        if (o.c !== 'c') {
          const A = o.c === 'r' ? q.r : q.w; if (!A.includes(o.k)) A.push(o.k);
          Object.values(X).forEach(z2 => { if (z2 === q || !live(z2)) return;
            if (o.c === 'r' && z2.w.includes(o.k)) { if (z2.end !== null && z2.end < q.start) { if (edge(z2.t, q.t, 'wr', o.k)) now.push(`T${q.t} saw what T${z2.t} wrote`); } else if (edge(q.t, z2.t, 'rw', o.k)) now.push(`T${q.t} did not see the new ${o.k} of T${z2.t}, so it must have come before T${z2.t}`); }
            if (o.c === 'w') { if (z2.r.includes(o.k) && (z2.end === null || z2.end > q.start)) { if (edge(z2.t, q.t, 'rw', o.k)) now.push(`T${z2.t} has read ${o.k} without this change, so T${z2.t} must have come before T${q.t}`); } if (z2.end !== null && z2.end < q.start && (z2.w.includes(o.k) || z2.r.includes(o.k)) && edge(z2.t, q.t, 'ww', o.k)) now.push(`T${z2.t} was finished before`); } });
          push(`T${o.t} ${o.c === 'r' ? 'reads' : 'writes'} ${o.k}.${now.length ? ' ' + now.join('. ') + '.' : ''}`, `T${o.t}: ${o.c === 'r' ? 'read' : 'write'} ${o.k}`, 'rw', { who: o.t }); return;
        }
        const rw = E.filter(e => e.ty === 'rw' && live(X[e.a]) && live(X[e.b])), done = t => X[t].st === 'committed', set = new Set(Object.values(X).filter(x => done(x.t) || x === q).map(x => x.t));
        const clash = Object.values(X).find(x => x !== q && done(x.t) && x.end > q.start && x.w.some(k => q.w.includes(k)));
        if (clash) { q.st = 'refused'; push(`T${o.t} wants to commit, but T${clash.t} has changed the same row in the meantime. It is refused, as at the level below.`, 'same row', 'ref', { who: o.t, ref: true }); return; }
        let bad = null; rw.forEach(e => rw.forEach(g => { if (e.b === g.a && [e.a, e.b, g.b].includes(o.t) && done(g.b) && g.b !== o.t && (e.a === g.b || !done(e.a) || X[g.b].ord <= X[e.a].ord) && (!done(e.b) || X[g.b].ord < X[e.b].ord || g.b === e.a)) bad = bad || [e.a, e.b, g.b]; }));
        const cir = circle(new Set(Object.keys(X).map(Number).filter(t => live(X[t]))));
        if (bad) { q.st = 'refused'; push(`T${o.t} wants to commit. There are two dashed arrows in a row, T${bad[0]} to T${bad[1]} to T${bad[2]}, and T${bad[2]} was the first to commit. The database refuses T${o.t}. The program must try again.`, `T${bad[0]} ⇢ T${bad[1]} ⇢ T${bad[2]}`, ['pat', 'first', 'ref'], { who: o.t, ref: true, circle: cir }); return; }
        q.st = 'committed'; q.end = i; q.ord = ++order; push(`T${o.t} commits. No dangerous pattern was found.`, `T${o.t} ✓`, ['pat', 'ok'], { who: o.t });
      });
      const ref = Object.values(X).filter(q => q.st === 'refused').map(q => q.t), hit = fr.filter(q => q.ref), cir = hit.some(q => q.circle);
      push(ref.length ? `T${ref.join(' and T')} ${ref.length > 1 ? 'were' : 'was'} refused. ${cir ? 'All the arrows together would have formed a circle.' : 'All the arrows together form no circle, so it was a false alarm. That costs a second try and no wrong data.'}` : 'All are committed, and there is an order that explains the result.', ref.length ? 'refused: T' + ref.join(', T') : 'fine', [], { fin: true, ref: ref.length > 0, circle: cir });
      return fr;
    },
    paint(z, f) {
      const c = z.col, P = f.X.length === 3 ? [[130, 250], [330, 120], [530, 250]] : [[170, 180], [490, 180], [330, 180]], at = {}; f.X.forEach((q, i) => { at[q.t] = P[i]; });
      f.L.forEach((o, i) => { const w = Math.min(46, 632 / f.L.length), x = 14 + i * w, on = i === f.seq - 1; MLZ.rr(z.g, x, 12, w - 4, 26, 6, { fill: i < f.seq ? FDZ.tint(z, ['', 'blue', 'purple', 'green'][o.t], on ? 0.5 : 0.25) : c.surf, stroke: on ? c.ink : c.line, w: on ? 2 : 1 }); D.text(z.g, o.c + o.t + (o.k || ''), x + (w - 4) / 2, 26, { a: 'center', bl: 'middle', s: 11.5, b: true, c: c.ink }); });
      f.E.forEach(e => { const [x, y] = at[e.a], [u, v] = at[e.b], L = Math.hypot(u - x, v - y), dx = (u - x) / L, dy = (v - y) / L, off = 17, ox = -dy * off, oy = dx * off, r = 66; const xa = x + dx * r + ox, ya = y + dy * (Math.abs(dx) > 0.9 ? r : 48) + oy, xb = u - dx * r + ox, yb = v - dy * (Math.abs(dx) > 0.9 ? r : 48) + oy; const col = e.ty === 'rw' ? c.red : FDZ.col(z, 'cv'); D.line(z.g, xa, ya, xb, yb, col, 2.4, e.ty === 'rw' ? [7, 5] : undefined); D.arrow(z.g, xa + (xb - xa) * 0.93, ya + (yb - ya) * 0.93, xb, yb, col, 2.4); SDD.chip(z, `${e.ty === 'rw' ? 'did not see' : 'saw'} ${e.k}`, (xa + xb) / 2, (ya + yb) / 2, { s: 11, stroke: col }); });
      f.X.forEach(q => { const [x, y] = at[q.t]; SDD.box(z, x - 62, y - 40, 124, 80, `T${q.t}`, [`r ${q.r.join(' ') || '-'}  w ${q.w.join(' ') || '-'}`, q.st], { col: q.st === 'refused' ? 'red' : q.st === 'committed' ? 'green' : ['', 'accent', 'purple', 'accent'][q.t], on: f.who === q.t }); });
      if (f.fin) FDZ.banner(z, f.ref ? f.circle ? 'Refused: it would have been a circle' : 'Refused, although there was no circle' : 'There is an order one after the other', f.ref ? f.circle : true);
    }
  });
})();

/* =====================================================================================================
   4.5  Two phase commit, and the moment at which nobody may decide
   ===================================================================================================== */
(() => {
  CW.trace('sd2pc', {
    title: 'Ask all, then tell all',
    sub: 'A transfer takes 30 in Delhi and adds 30 in London. A coordinator leads. Choose what goes wrong, and whether the coordinator comes back.',
    ask: 'Two people have promised to do something as soon as a third one says so. The third one falls silent. What may they do?',
    rule: 'PHASE 1: CAN YOU?  PHASE 2: ALL SAID YES, SO DO IT',
    take: f => { const l = f[f.length - 1]; return l.none ? 'No decision in the log means no commit. So the new start could settle it, but until then both sides had to wait with locked rows.' : l.stuck ? 'The rows stay locked, and no clever rule in London helps. It has promised, and only the log of the coordinator knows the end.' : l.no ? 'One no is enough. Before the decision, everybody can still go back.' : l.late ? 'The decision was in the log of the coordinator, so it survived the crash. The price was the time in which London could only wait.' : 'Both or none. The line in the log of the coordinator was the moment at which it became certain.'; },
    W: 660, H: 380,
    params: [
      { k: 'm', label: 'What goes wrong', type: 'select', v: 'ok', opts: [['ok', 'Nothing'], ['no', 'Delhi says no'], ['before', 'Coordinator dies before the decision'], ['after', 'Coordinator dies after telling Delhi']] },
      { k: 'back', label: 'The coordinator comes back', type: 'check', v: true }
    ],
    tips: [
      { t: 'A normal day.', set: { m: 'ok', back: true }, play: true },
      { t: 'Delhi has not enough money.', set: { m: 'no', back: true }, play: true },
      { t: 'The coordinator dies for ever, after one of two messages.', set: { m: 'after', back: false }, play: true },
      { t: 'The same, and it comes back.', set: { m: 'after', back: true }, play: true }
    ],
    code: {
      python: `def transfer():
@ask     votes = [p.prepare() for p in (delhi, london)]
@log     log.write_to_disk("commit" if all(votes) else "abort")
@tell     for p in (delhi, london): p.finish(decision)

# after a crash
@rec     for t in open_transactions(): repeat(log.get(t, "abort"))`
    },
    frames(p) {
      const S = SDD.story(), T = 20, st = { D: 'free', L: 'free', C: 'log empty' }; const add = o => S.add({ T, st: { ...st }, ...o });
      add({ say: 'The coordinator wants to take 30 in Delhi and to add 30 in London.', calc: 'both or none', line: [] });
      add({ say: 'Phase 1. It asks both: can you do your part?', calc: 'can you?', msg: [{ a: 0, ta: 1, b: 1, tb: 2.4, s: 'can you?', at: 0.6 }, { a: 0, ta: 1, b: 2, tb: 3, col: 'accent' }], line: 'ask' });
      const no = p.m === 'no'; st.D = no ? 'said no' : 'promised, locked'; st.L = 'promised, locked';
      add({ say: no ? 'Delhi has not enough money and says no. London does the work, keeps the row locked, writes its promise to the disk and says yes.' : 'Both do the work, but do not show it. They keep the rows locked, write the promise to their disks and say yes. From now on they may not change their minds, even after a crash.', calc: no ? 'no, yes' : 'yes, yes', span: [no ? { r: 1, a: 2.4, b: 3, col: 'red' } : { r: 1, a: 2.4, b: 3.4, s: '', col: 'orange' }, { r: 2, a: 3, b: 4, s: '', col: 'orange' }], msg: [{ a: 1, ta: 3.2, b: 0, tb: 4.6, s: no ? 'no' : 'yes', col: no ? 'red' : 'green' }, { a: 2, ta: 4, b: 0, tb: 6, s: 'yes', col: 'green', at: 0.35 }], line: 'ask' });
      const fin = (o) => { add(o); return S.fr; };
      if (p.m === 'before') {
        add({ say: 'Before the coordinator writes a decision, it dies. Delhi and London hear nothing.', calc: 'no decision', ev: { r: 0, t: 6.6, s: 'dies', up: true, col: 'red' }, line: 'log' });
        add({ say: 'Both have promised, so neither may go back alone. Perhaps the other one has already been told to commit. They wait, and their rows stay locked.', calc: 'waiting', span: [{ r: 1, a: 3.4, b: p.back ? 13.5 : 19.5, s: 'row locked', col: 'orange' }, { r: 2, a: 4, b: p.back ? 14 : 19.5, s: 'row locked', col: 'orange' }], line: [] });
        if (!p.back) return fin({ fin: true, stuck: true, say: 'The coordinator does not come back. Somebody has to open both databases and decide by hand.', calc: 'in doubt', line: [] });
        st.C = 'log: nothing'; add({ say: 'The coordinator starts again and looks into its log. It finds no decision for this transfer. That means abort.', calc: 'nothing in the log → abort', ev: { r: 0, t: 12, s: 'back', up: true, col: 'green' }, line: 'rec' });
        st.D = st.L = 'free'; add({ say: 'It tells both to take everything back. The locks are free.', calc: 'abort', msg: [{ a: 0, ta: 12, b: 1, tb: 13.5, s: 'abort', col: 'red' }, { a: 0, ta: 12, b: 2, tb: 14, col: 'red' }], line: 'tell' });
        return fin({ fin: true, no: true, none: true, say: 'No money has moved, on either side.', calc: '100 and 100', line: [] });
      }
      st.C = no ? 'log: abort' : 'log: commit';
      add({ say: no ? 'One no is enough. The coordinator writes abort into its log.' : 'All have said yes. The coordinator writes commit into its log and brings the line to the disk. This is the moment of the decision. Everything after it is only telling.', calc: no ? 'abort' : 'commit ← the decision', ev: { r: 0, t: 6.8, s: no ? 'abort' : 'commit', up: true, col: no ? 'red' : 'green' }, line: 'log' });
      if (p.m !== 'after') { st.D = no ? 'unchanged' : 'free, −30'; st.L = no ? 'taken back' : 'free, +30'; add({ say: no ? 'Phase 2. London is told to take its work back.' : 'Phase 2. Both are told to do it. They show the change and free the rows.', calc: no ? 'take back' : 'do it', span: [...(no ? [] : [{ r: 1, a: 3.4, b: 8.2, s: 'row locked', col: 'orange' }]), { r: 2, a: 4, b: 9, s: 'row locked', col: 'orange' }], msg: [...(no ? [] : [{ a: 0, ta: 6.8, b: 1, tb: 8.2, s: 'do it', col: 'green' }]), { a: 0, ta: 6.8, b: 2, tb: 9, col: no ? 'red' : 'green', s: no ? 'take back' : undefined }], line: 'tell' }); return fin({ fin: true, no, say: no ? 'Nothing has changed anywhere.' : 'Delhi has 70 and London has 130.', calc: no ? '100 and 100' : '70 and 130', line: [] }); }
      st.D = 'free, −30'; add({ say: 'It tells Delhi, and then it dies. The message to London was never sent.', calc: 'Delhi: do it', span: { r: 1, a: 3.4, b: 8.2, s: 'row locked', col: 'orange' }, msg: { a: 0, ta: 6.8, b: 1, tb: 8.2, s: 'do it', col: 'green' }, ev: { r: 0, t: 8, s: 'dies', up: true, dx: 10, col: 'red' }, line: 'tell' });
      add({ say: 'London has promised and hears nothing. The 30 have left Delhi and are not visible in London. Every other customer who needs this row in London waits too.', calc: '70 and 100, sum 170', span: { r: 2, a: 4, b: p.back ? 15 : 19.5, s: 'row locked, London may not decide', col: 'orange' }, line: [] });
      if (!p.back) return fin({ fin: true, stuck: true, say: 'The coordinator does not come back. If London guesses wrong, money is lost or created.', calc: 'in doubt', line: [] });
      st.L = 'free, +30'; add({ say: 'The coordinator starts again, finds commit in its log and tells London.', calc: 'log: commit → repeat', ev: { r: 0, t: 13, s: 'back', up: true, col: 'green' }, msg: { a: 0, ta: 13, b: 2, tb: 15, s: 'do it', col: 'green' }, line: ['rec', 'tell'] });
      return fin({ fin: true, late: true, say: 'Delhi has 70 and London has 130, a little late.', calc: '70 and 130', line: [] });
    },
    paint(z, f, fr, k) {
      SDD.paint(z, f, k, { rows: ['Coordinator', 'Delhi', 'London'], T: f.T, y0: 48, gap: 92 });
      ['C', 'D', 'L'].forEach((q, i) => MLZ.D.text(z.g, `${['Coordinator', 'Delhi', 'London'][i]}: ${f.st[q]}`, 14 + i * 215, 312, { s: 12.5, b: true, c: z.col.ink }));
      if (f.fin) FDZ.banner(z, f.stuck ? 'In doubt: nobody may decide alone' : f.no ? 'Nothing happened, on both sides' : f.late ? 'Both have done it, after a long wait' : 'Both have done it', !f.stuck);
    }
  });
})();

/* =====================================================================================================
   4.5  Percolator: the first lock decides
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdpercolator', {
    title: 'A transaction that lives in the cells',
    sub: 'Two accounts with 100 each in a plain store. Each key has three columns: data with a start number, a lock, and write, which says which data counts. Choose the amount and where the client dies.',
    ask: 'The program that led the transaction is dead and left no log. How can a stranger know if it was finished?',
    rule: 'THE LOCK ON THE FIRST KEY BECOMES A WRITE ENTRY = COMMITTED',
    take: f => { const l = f[f.length - 1]; return l.d === 'none' ? 'Nobody led this from a central place. One single change of one row, the first key, was the commit.' : l.d === 'pre' ? 'The first key had no write entry, so the transaction never happened. The next reader cleaned up, and nobody had to wake the client.' : 'The first key had its write entry, so it was committed. The next reader finished the second key for the dead client.'; },
    W: 660, H: 380,
    params: [
      { k: 'x', label: 'Amount', min: 1, max: 100, v: 30 },
      { k: 'd', label: 'The client', type: 'select', v: 'none', opts: [['none', 'lives'], ['pre', 'dies after writing the locks'], ['mid', 'dies after committing the first key']] }
    ],
    tips: [
      { t: 'Everything goes well.', set: { x: 30, d: 'none' }, play: true },
      { t: 'Dead before the commit point.', set: { x: 30, d: 'pre' }, play: true },
      { t: 'Dead right after it.', set: { x: 30, d: 'mid' }, play: true }
    ],
    code: {
      python: `start = oracle.next()
@pre for key in keys:              # phase 1
@pre     check_no_newer_write_and_no_lock(key)
@pre     data[key, start] = value; lock[key] = first_key
@num commit = oracle.next()
@com write[first_key, commit] = start; unlock(first_key)
@rest for key in others: write[key, commit] = start; unlock(key)`
    },
    frames(p) {
      const s = { asha: { data: [[1, 100]], lock: '', write: [[2, 1]] }, bilal: { data: [[1, 100]], lock: '', write: [[2, 1]] } }, fr = [], cp = () => JSON.parse(JSON.stringify(s));
      const push = (say, calc, line = [], ex = {}) => fr.push({ s: cp(), d: p.d, hot: [], say, calc, line, ...ex }), a = 100 - p.x, b = 100 + p.x;
      push('Both accounts have 100. The write entry at 2 points to the data at 1. So a reader at 3 or later sees 100.', 'write 2 → data 1');
      push('A client wants to move ' + p.x + ' from Asha to Bilal. It asks the oracle for a start number and gets 3. It reads both accounts as of 3.', 'start = 3', 'pre');
      s.asha.data.push([3, a]); s.asha.lock = 'first'; push(`Phase 1. Asha is the first key. The client writes the new data ${a} at 3 and a lock. Readers still see 100, because no write entry points to the 3.`, `asha: data 3 = ${a}, lock`, 'pre', { hot: ['asha'] });
      s.bilal.data.push([3, b]); s.bilal.lock = 'see asha'; push(`Bilal gets ${b} at 3 and a lock that says: look at Asha to know how this ended.`, `bilal: data 3 = ${b}, lock`, 'pre', { hot: ['bilal'] });
      if (p.d === 'pre') {
        push('The client dies here. Two locks are left, and there is no log anywhere.', 'client dead', [], { dead: true });
        push('Later a reader wants Bilal. It finds the lock, follows it to Asha, and sees that Asha has a lock but no write entry for 3. After some time without a sign of life it decides: this never happened.', 'asha: no write for 3 → take back', [], { dead: true, hot: ['asha'] });
        s.asha.lock = ''; s.asha.data.pop(); push('The reader removes the first lock. After this, the dead client could not commit any more, even if it woke up.', 'first lock gone', [], { dead: true, hot: ['asha'] });
        s.bilal.lock = ''; s.bilal.data.pop(); push('Then it cleans up Bilal and reads 100.', 'bilal = 100', [], { dead: true, hot: ['bilal'] });
        push('Asha 100, Bilal 100. Nothing has happened, and nothing is locked.', '100 + 100 = 200', [], { fin: true, end: 'Never happened: 100 and 100' }); return fr;
      }
      push('The client asks for a commit number and gets 4.', 'commit = 4', 'num');
      s.asha.write.push([4, 3]); s.asha.lock = ''; push('In one step on one row, the client replaces the lock on Asha by a write entry: at 4, the data of 3 counts. This is the commit point. From now on it is certain.', 'asha: write 4 → 3 ← commit', 'com', { hot: ['asha'] });
      if (p.d === 'mid') {
        push('The client dies. Bilal still has a lock and no write entry.', 'client dead', [], { dead: true });
        push('A reader wants Bilal, finds the lock and follows it to Asha. There it finds the write entry at 4 for the start 3. So the transaction was committed.', 'asha: write 4 → 3 ✓', [], { dead: true, hot: ['asha'] });
        s.bilal.write.push([4, 3]); s.bilal.lock = ''; push(`The reader finishes the work: it writes the entry for Bilal, removes the lock and reads ${b}.`, 'bilal: write 4 → 3', 'rest', { dead: true, hot: ['bilal'] });
      } else { s.bilal.write.push([4, 3]); s.bilal.lock = ''; push('The client does the same for Bilal. If it had died just before, somebody else could have done this step.', 'bilal: write 4 → 3', 'rest', { hot: ['bilal'] }); }
      push(`A reader at 5 sees Asha ${a} and Bilal ${b}. A reader who began at 3 still sees 100 and 100.`, `${a} + ${b} = 200`, [], { fin: true, end: `Committed: ${a} and ${b}` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, X = [14, 110, 320, 450], W = [90, 204, 124, 196];
      ['key', 'data', 'lock', 'write'].forEach((h, i) => D.text(z.g, h, X[i] + 8, 26, { s: 12, b: true, c: c.ink2 }));
      Object.entries(f.s).forEach(([k, q], r) => {
        const y = 36 + r * 134, H = 122, hot = f.hot.includes(k);
        [k, '', '', ''].forEach((t, i) => MLZ.rr(z.g, X[i], y, W[i], H, 8, { fill: i === 2 && q.lock ? FDZ.tint(z, 'orange', 0.35) : hot ? FDZ.tint(z, 'accent', 0.16) : c.surf, stroke: hot ? FDZ.col(z, 'accent') : c.line, w: hot ? 2 : 1.2 }));
        D.text(z.g, k, X[0] + 45, y + H / 2, { a: 'center', bl: 'middle', s: 15, b: true, c: c.ink });
        const vis = q.write[q.write.length - 1][1];
        q.data.slice().reverse().forEach(([t, v], i) => D.text(z.g, `at ${t}:  ${v}${t === vis ? '   ← counts' : ''}`, X[1] + 12, y + 32 + i * 30, { s: 14, b: t === vis, c: c.ink }));
        if (q.lock) D.text(z.g, q.lock, X[2] + 62, y + H / 2, { a: 'center', bl: 'middle', s: 14, b: true, c: c.ink });
        q.write.slice().reverse().forEach(([t, v], i) => D.text(z.g, `at ${t}:  data of ${v}`, X[3] + 12, y + 32 + i * 30, { s: 14, b: i === 0, c: c.ink }));
      });
      if (f.dead && !f.fin) SDD.chip(z, 'The client is dead', 330, 322, { s: 13, stroke: c.red });
      if (f.fin) FDZ.banner(z, f.end, true);
    }
  });
})();

/* =====================================================================================================
   4.5  One moment on all machines
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdmvread', {
    title: 'A photograph of two banks',
    sub: 'Money moves from Delhi to London. Each transfer has one stamp, the same on both sides. An auditor adds up both accounts, which always hold 200 together. Type transfers as stamp:amount, and choose how the auditor reads.',
    ask: 'You count the people in two rooms, one room after the other, while they walk through the door. Is your sum right?',
    rule: 'READ THE NEWEST VERSION THAT IS NOT LATER THAN MY STAMP, ON EVERY MACHINE',
    take: f => f[f.length - 1].ok ? 'Old versions make it possible to look at one moment on all machines, without a lock and without stopping anybody.' : 'Each answer was right for its own machine and its own moment. Together they show a state that never existed.',
    W: 660, H: 370,
    params: [
      { k: 't', label: 'Transfers, stamp:amount', type: 'text', v: '4:30 9:20 15:10' },
      { k: 'at', label: 'The auditor reads Delhi at', min: 0, max: 18, v: 7 },
      { k: 'gap', label: 'and London later by', min: 0, max: 12, v: 4 },
      { k: 's', label: 'One stamp for both', type: 'check', v: false }
    ],
    tips: [
      { t: 'The newest value of each machine, one after the other.', set: { t: '4:30 9:20 15:10', at: 7, gap: 4, s: false }, play: true },
      { t: 'The same two questions with one stamp.', set: { t: '4:30 9:20 15:10', at: 7, gap: 4, s: true }, play: true },
      { t: 'No transfer in between. Right by luck.', set: { t: '4:30 9:20 15:10', at: 10, gap: 3, s: false }, play: true }
    ],
    code: {
      python: `def read(key, stamp):
@pick     for t, value in reversed(versions[key]):
@cmp         if t <= stamp:
@ret             return value`
    },
    frames(p) {
      const L = String(p.t).split(/[\s,]+/).filter(Boolean).map(q => { const m = /^(\d{1,2}):(\d{1,3})$/.exec(q); if (!m || +m[1] < 1 || +m[1] > 28) throw new Error(`"${q}" is not clear. Type a stamp from 1 to 28 and an amount, like 4:30.`); return [+m[1], +m[2]]; }).sort((a, b) => a[0] - b[0]);
      if (!L.length || L.length > 5 || new Set(L.map(q => q[0])).size < L.length) throw new Error('Type one to five transfers with different stamps.');
      const V = [[[0, 100]], [[0, 100]]]; L.forEach(([t, a]) => { V[0].push([t, V[0][V[0].length - 1][1] - a]); V[1].push([t, V[1][V[1].length - 1][1] + a]); });
      if (V[0].some(q => q[1] < 0)) throw new Error('Delhi has only 100 to give.');
      const fr = [], pick = (i, t) => V[i].filter(q => q[0] <= t).pop(), T = Math.max(30, p.at + p.gap + 1), base = { V, T };
      fr.push({ ...base, r: [], say: `Both machines keep old versions. Every transfer has written one version on each side, with the same stamp.`, calc: `${L.length} transfers`, line: [] });
      const t2 = p.at + p.gap, a = pick(0, p.at), b = pick(1, p.s ? p.at : t2);
      fr.push({ ...base, r: [[0, p.at, p.at, a]], say: `At time ${p.at} the auditor asks Delhi${p.s ? ` for the state at the stamp ${p.at}` : ' for the newest value'}. The version from ${a[0]} says ${a[1]}.`, calc: `Delhi: ${a[1]}`, line: ['pick', 'cmp', 'ret'] });
      fr.push({ ...base, r: [[0, p.at, p.at, a], [1, t2, p.s ? p.at : t2, b]], say: `At time ${t2} it asks London${p.s ? ` for the state at the same stamp ${p.at}, although time has gone on` : ' for the newest value'}. The version from ${b[0]} says ${b[1]}.`, calc: `London: ${b[1]}`, line: ['pick', 'cmp', 'ret'] });
      const sum = a[1] + b[1], ok = sum === 200;
      fr.push({ ...base, r: [[0, p.at, p.at, a], [1, t2, p.s ? p.at : t2, b]], fin: true, ok, sum, say: ok ? `${a[1]} and ${b[1]} make 200.` : `${a[1]} and ${b[1]} make ${sum}. The transfer in between was counted ${sum > 200 ? 'twice' : 'not at all'}.`, calc: `${a[1]} + ${b[1]} = ${sum}`, line: [] });
      return fr;
    },
    paint(z, f, fr, k) {
      const c = z.col, o = { T: f.T, x0: 86, x1: 646 }, X = t => SDD.X(o, t);
      [0, 5, 10, 15, 20, 25, 30].filter(t => t <= f.T).forEach(t => D.text(z.g, t, X(t), 24, { a: 'center', s: 10.5, c: c.ink2 }));
      f.V.forEach((v, i) => { const y = 44 + i * 120; D.text(z.g, ['Delhi', 'London'][i], 14, y + 30, { s: 14, b: true, c: c.ink });
        v.forEach(([t, m], j) => { const x = X(t), w = X(j + 1 < v.length ? v[j + 1][0] : f.T) - x - 3, on = f.r.some(q => q[0] === i && q[3][0] === t); MLZ.rr(z.g, x, y, Math.max(w, 4), 50, 6, { fill: FDZ.tint(z, on ? 'green' : 'accent', on ? 0.5 : 0.16 + 0.05 * j), stroke: on ? FDZ.col(z, 'green') : c.line, w: on ? 2.6 : 1.2 }); if (w > 22) D.text(z.g, m, x + w / 2, y + 26, { a: 'center', bl: 'middle', s: 14, b: true, c: c.ink }); }); });
      f.r.forEach(([i, t, s]) => { const y = 44 + i * 120; D.line(z.g, X(s), y - 6, X(s), y + 58, c.red, 2.6); SDD.chip(z, s === t ? `asks at ${t}` : `asks at ${t} for ${s}`, X(s), y + 68, { s: 11.5, stroke: c.red }); });
      if (f.r.length === 2) D.text(z.g, `Sum: ${f.r[0][3][1]} + ${f.r[1][3][1]} = ${f.r[0][3][1] + f.r[1][3][1]}`, 14, 304, { s: 16, b: true, c: c.ink });
      if (f.fin) FDZ.banner(z, f.ok ? 'The sum is right' : `The auditor finds ${f.sum}, and nothing was stolen or given`, f.ok);
    }
  });
})();
