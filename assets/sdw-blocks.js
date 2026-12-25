/* ===== System Design, section 2 Building blocks: animations of chapters 2.1 (load balancers), 2.2 (caching),
   2.3 (CDN and the edge) and 2.4 (object storage). The later chapters of the section use assets/sdw-blocks2.js.
   Helpers: assets/sdwidgets.js (SDZ) and assets/fdwidgets.js (FDZ). ===== */

/* small helpers of this file */
const SBZ = (() => {
  const { D } = MLZ;
  /* a repeatable random generator, so that Back and Step show the same story */
  const rng = seed => { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; };
  /* a small square chip with a word in it */
  function chip(z, x, y, w, h, t, o = {}) {
    MLZ.rr(z.g, x, y, w, h, 5, { fill: o.col ? FDZ.tint(z, o.col, o.on ? 0.45 : 0.22) : z.col.surf, stroke: o.on ? FDZ.col(z, o.col || 'accent') : z.col.line, w: o.on ? 2.2 : 1, dash: o.dash });
    D.text(z.g, t, x + w / 2, y + h / 2 + 1, { a: 'center', bl: 'middle', s: MLZ.fit(z.g, String(t), w - 6, o.s || 11, { b: true }), b: true, c: o.dim ? z.col.ink2 : z.col.ink });
  }
  const ints = (s, name, lo, hi, max) => {
    const a = String(s).split(/[\s,]+/).filter(Boolean).map(Number);
    if (!a.length || a.some(x => !Number.isInteger(x) || x < lo || x > hi)) throw new Error(`${name}: type whole numbers from ${lo} to ${hi}, with spaces between them.`);
    if (a.length > max) throw new Error(`${name}: at most ${max} numbers, so that the picture stays readable.`);
    return a;
  };
  const words = (s, name, max) => {
    const a = String(s).split(/[\s,]+/).filter(Boolean).map(x => x.slice(0, 6));
    if (!a.length) throw new Error(`${name}: type at least one word.`);
    if (a.length > max) throw new Error(`${name}: at most ${max}, so that the picture stays readable.`);
    return a;
  };
  return { rng, chip, ints, words };
})();

/* =====================================================================================================
   2.1  Which server gets the next request: round robin, random, least connections, two choices
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const NAMES = { rr: 'round robin', random: 'random', least: 'least connections', two: 'two random choices' };
  CW.trace('sdlbpick', {
    title: 'Which server gets the next request',
    sub: 'Each number is one request and says how many steps of work it needs. On every Step one request arrives, and the servers finish one step of work. Change the rule and the list.',
    ask: 'Three equal servers stand behind a load balancer. Everyone gets the same number of requests, and still one of them has a long line while another is idle. How can that be?',
    rule: 'EQUAL COUNTS ARE NOT EQUAL WORK.  LOOK AT WHAT IS STILL OPEN',
    take: f => { const l = f[f.length - 1]; return `With ${NAMES[l.p.rule]} the longest line had ${l.peak} open request${l.peak > 1 ? 's' : ''}. A rule that only counts turns cannot see slow requests. A rule that looks at the open ones can.`; },
    W: 660, H: 400,
    params: [
      { k: 'rule', label: 'Rule', type: 'select', v: 'rr', opts: Object.entries(NAMES) },
      { k: 'work', label: 'Work of each request, in steps', type: 'text', v: '9 1 1 9 1 1 9 1 1 1 1 1' },
      { k: 'n', label: 'Servers', min: 2, max: 5, v: 3 }
    ],
    tips: [
      { t: 'Play round robin with this list. Every third request is slow, and all the slow ones land on server 1.', set: { rule: 'rr', work: '9 1 1 9 1 1 9 1 1 1 1 1', n: 3 }, play: true },
      { t: 'The same list with least connections. The slow requests spread out.', set: { rule: 'least', work: '9 1 1 9 1 1 9 1 1 1 1 1', n: 3 }, play: true },
      { t: 'Now two random choices. With only three servers it is not better than taking turns. Its strength appears with many servers.', set: { rule: 'two', work: '9 1 1 9 1 1 9 1 1 1 1 1', n: 3 }, play: true }
    ],
    code: {
      python: `def pick(rule, servers, turn):
@rr     if rule == "round robin":
@rr2         return servers[turn % len(servers)]
@rnd     if rule == "random":
@rnd2         return random.choice(servers)
@least     if rule == "least connections":
@least2         return min(servers, key=lambda s: s.open)
@two     a, b = random.sample(servers, 2)
@two2     return a if a.open <= b.open else b`
    },
    frames(p) {
      const work = SBZ.ints(p.work, 'Work', 1, 9, 16), rnd = SBZ.rng(5);
      let q = Array.from({ length: p.n }, () => []), peak = 0;
      const line = { rr: ['rr', 'rr2'], random: ['rnd', 'rnd2'], least: ['least', 'least2'], two: ['two', 'two2'] }[p.rule];
      const copy = () => q.map(a => a.map(x => ({ ...x })));
      const fr = [{ i: -1, q: copy(), peak, look: [], say: `${p.n} servers are idle and ${work.length} requests are on their way. The rule is ${NAMES[p.rule]}.`, calc: `rule: ${NAMES[p.rule]}`, line: [line[0]] }];
      work.forEach((w, i) => {
        if (i) q = q.map(a => { if (a.length) a[0].left--; return a.filter(x => x.left > 0); });
        const open = q.map(a => a.length);
        let s, look = [], why;
        if (p.rule === 'rr') { s = i % p.n; look = [s]; why = `It is simply the turn of server ${s + 1}.`; }
        else if (p.rule === 'random') { s = Math.floor(rnd() * p.n); look = [s]; why = `The dice fell on server ${s + 1}.`; }
        else if (p.rule === 'least') { s = open.indexOf(Math.min(...open)); look = open.map((_, k) => k); why = `Open requests are ${open.join(', ')}, so server ${s + 1} has the fewest.`; }
        else {
          const a = Math.floor(rnd() * p.n); let b = Math.floor(rnd() * (p.n - 1)); if (b >= a) b++;
          s = open[a] <= open[b] ? a : b; look = [a, b]; why = `The dice chose servers ${a + 1} and ${b + 1} with ${open[a]} and ${open[b]} open, so server ${s + 1} wins.`;
        }
        q[s].push({ id: i + 1, left: w, w });
        peak = Math.max(peak, q[s].length);
        fr.push({ i, s, look, q: copy(), peak, say: `Request ${i + 1} goes to server ${s + 1}. ${why}${w > 4 ? ' This one is slow.' : ''}`, calc: `request ${i + 1} (${w}) → server ${s + 1}, now ${q[s].length} open`, line });
      });
      fr[fr.length - 1].fin = true;
      return fr.map(f => Object.assign(f, { work, p: { ...p } }));
    },
    paint(z, f) {
      const c = z.col, n = f.work.length, cw = Math.min(38, (z.W - 28) / n - 4);
      D.text(z.g, 'requests, the number is the work', 14, 16, { s: 11, b: true, c: c.ink2 });
      f.work.forEach((w, i) => SBZ.chip(z, 14 + i * (cw + 4), 24, cw, 24, w, { col: i === f.i ? 'accent' : w > 4 ? 'orange' : undefined, on: i === f.i, dim: i < f.i }));
      const lb = FDZ.node(z, z.W / 2 - 90, 62, 180, 34, 'Load balancer', '', { col: 'accent', on: true });
      const sw = Math.min(150, (z.W - 28 - (f.p.n - 1) * 12) / f.p.n), x0 = (z.W - (f.p.n * sw + (f.p.n - 1) * 12)) / 2, y = 134, h = 206;
      f.q.forEach((a, s) => {
        const x = x0 + s * (sw + 12), on = f.s === s, seen = f.look.includes(s);
        if (seen) FDZ.link(z, lb, { x, y, w: sw, h: 0 }, '', { col: on ? 'green' : 'ink2', dash: on ? undefined : [4, 4] });
        MLZ.rr(z.g, x, y, sw, h, 10, { fill: c.surf, stroke: on ? FDZ.col(z, 'green') : seen ? FDZ.col(z, 'accent') : c.line, w: on ? 2.6 : 1.3 });
        const t = `server ${s + 1}: ${a.length} open`;
        D.text(z.g, t, x + 8, y + 18, { s: MLZ.fit(z.g, t, sw - 14, 12, { b: true }), b: true, c: c.ink });
        a.slice(0, 6).forEach((r, j) => {
          const yy = y + 28 + j * 28;
          SDZ.bar(z, x + 8, yy, sw - 16, 23, r.left / 9, { col: j === 0 ? 'green' : 'orange', label: (j === 0 ? 'works on ' : 'waits: ') + r.id });
        });
        if (a.length > 6) D.text(z.g, `and ${a.length - 6} more`, x + 8, y + h - 6, { s: 10.5, c: c.ink2 });
      });
      if (f.fin) FDZ.banner(z, `Longest line: ${f.peak} open`, f.peak <= 2);
    }
  });
})();

/* =====================================================================================================
   2.1  Pinning keys to servers: hash modulo N against a ring, when a server joins or leaves
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const KEYS = ['asha', 'ben', 'chen', 'dina', 'emil', 'fay', 'gus', 'hana', 'ivo', 'jun', 'kim', 'lea', 'max', 'nia', 'omar', 'pia'];
  const COLS = ['accent', 'green', 'orange', 'purple', 'red', 'teal'];
  const hash = s => { let h = 2166136261; for (const ch of s) h = Math.imul(h ^ ch.charCodeAt(0), 16777619) >>> 0; h ^= h >>> 15; h = Math.imul(h, 2246822519) >>> 0; h ^= h >>> 13; return (h >>> 0) % 360; };
  CW.trace('sdlbring', {
    title: 'Pinned to a server, until the number of servers changes',
    sub: 'Every user name is turned into a number from 0 to 359. The rule turns the number into a server. First all users are placed, then the number of servers changes and each user is checked again.',
    ask: 'Each user must always reach the same server, because it remembers something about them. You add one server on a busy day. How many users lose their place?',
    rule: 'MODULO: SERVER = HASH mod N.   RING: WALK CLOCKWISE TO THE NEXT SERVER POINT',
    take: f => { const l = f[f.length - 1]; return `${l.moved} of ${KEYS.length} users had to move with ${l.p.rule === 'mod' ? 'hash modulo N. The rule contains N, so a new N changes almost every answer' : 'the ring. Only users between a changed point and the one before it are touched, all the others stay'}.`; },
    W: 660, H: 430,
    params: [
      { k: 'rule', label: 'Rule', type: 'select', v: 'mod', opts: [['mod', 'Hash modulo N'], ['ring', 'Consistent hashing ring']] },
      { k: 'n', label: 'Servers before', min: 2, max: 5, v: 4 },
      { k: 'n2', label: 'Servers after', min: 2, max: 6, v: 5 },
      { k: 'pts', label: 'Points per server on the ring', min: 1, max: 12, v: 6 }
    ],
    tips: [
      { t: 'Play modulo from 4 to 5 servers. Most users turn red.', set: { rule: 'mod', n: 4, n2: 5, pts: 6 }, play: true },
      { t: 'The ring, with the same change. Only a few users move, and all of them move to the new server.', set: { rule: 'ring', n: 4, n2: 5, pts: 6 }, play: true },
      { t: 'The ring with one point per server. Nobody moves, because the new server got a tiny arc and stays nearly idle.', set: { rule: 'ring', n: 4, n2: 5, pts: 1 }, play: true }
    ],
    code: {
      python: `def server_for(user, n, rule):
@hash     number = hash(user) % 360
@mod     if rule == "modulo":
@mod2         return number % n
@ring     for point, server in sorted(ring_points(n)):
@ring2         if point >= number:
@ring3             return server
@wrap     return first_server_on_the_ring`
    },
    frames(p) {
      if (p.n === p.n2) throw new Error('Choose a different number of servers for after the change.');
      const ring = n => { const a = []; for (let s = 0; s < n; s++) for (let j = 0; j < p.pts; j++) a.push([hash(`srv${s}#${j * 7 + 3}`), s]); return a.sort((u, v) => u[0] - v[0]); };
      const place = (h, n) => { if (p.rule === 'mod') return h % n; const r = ring(n); return (r.find(q => q[0] >= h) || r[0])[1]; };
      const us = KEYS.map(k => ({ k, h: hash(k), a: place(hash(k), p.n), b: place(hash(k), p.n2) }));
      const ln = p.rule === 'mod' ? ['hash', 'mod', 'mod2'] : ['hash', 'ring', 'ring2', 'ring3'];
      const fr = [{ ph: 0, i: -1, say: `${p.n} servers are running. Every user name becomes a number, and the number decides the server.`, calc: `${KEYS.length} users, ${p.n} servers`, line: 'hash' }];
      us.forEach((u, i) => fr.push({ ph: 0, i, say: `${u.k} has the number ${u.h}. ${p.rule === 'mod' ? `${u.h} modulo ${p.n} is ${u.a}, so server ${u.a + 1} is the home.` : `The next server point clockwise belongs to server ${u.a + 1}.`}`, calc: p.rule === 'mod' ? `${u.k}: ${u.h} mod ${p.n} = ${u.a} → server ${u.a + 1}` : `${u.k}: ${u.h} → server ${u.a + 1}`, line: ln }));
      fr.push({ ph: 1, i: -1, say: `Now there are ${p.n2} servers. We ask the same rule again for every user.`, calc: `servers: ${p.n} → ${p.n2}`, line: 'hash' });
      let moved = 0;
      us.forEach((u, i) => { const m = u.a !== u.b; moved += m; fr.push({ ph: 1, i, moved, say: m ? `${u.k} must move from server ${u.a + 1} to server ${u.b + 1}. What server ${u.a + 1} remembered is lost for this user.` : `${u.k} stays on server ${u.a + 1}. Nothing is lost.`, calc: `${u.k}: ${u.a + 1} → ${u.b + 1}${m ? ' moved' : ' stays'}`, line: ln }); });
      fr[fr.length - 1].fin = true;
      return fr.map(f => Object.assign(f, { us, ring: ring(f.ph ? p.n2 : p.n), moved: f.moved || 0, p: { ...p } }));
    },
    paint(z, f) {
      const c = z.col, n = f.ph ? f.p.n2 : f.p.n;
      // left: the ring, or the row of servers
      const cx = 160, cy = 196, R = 118;
      const at = (d, r) => [cx + r * Math.sin(d * Math.PI / 180), cy - r * Math.cos(d * Math.PI / 180)];
      D.text(z.g, f.p.rule === 'ring' ? 'the ring, 0 to 359' : 'numbers 0 to 359, colour = server', 14, 18, { s: 12, b: true, c: c.ink2 });
      for (let d = 0; d < 360; d += 3) {
        const s = f.p.rule === 'mod' ? null : (f.ring.find(q => q[0] >= d) || f.ring[0])[1];
        const [x1, y1] = at(d, R - 7), [x2, y2] = at(d, R + 7);
        D.line(z.g, x1, y1, x2, y2, FDZ.col(z, s === null ? COLS[d % n] : COLS[s]), 5);
      }
      if (f.p.rule === 'ring') f.ring.forEach(([d, s]) => { const [x, y] = at(d, R + 18); D.circle(z.g, x, y, 7, { fill: FDZ.col(z, COLS[s]) }); D.text(z.g, String(s + 1), x, y + 1, { a: 'center', bl: 'middle', s: 9.5, b: true, c: '#fff' }); });
      f.us.forEach((u, i) => {
        const shown = f.ph ? true : i <= f.i; if (!shown) return;
        const on = i === f.i, [x, y] = at(u.h, R - 22);
        D.circle(z.g, x, y, on ? 6 : 4, { fill: on ? c.ink : c.ink2 });
      });
      if (f.i >= 0) { const u = f.us[f.i]; D.text(z.g, u.k, cx, cy - 8, { a: 'center', s: 17, b: true, c: c.ink }); D.text(z.g, 'number ' + u.h, cx, cy + 14, { a: 'center', s: 12.5, c: c.ink2 }); }
      else D.text(z.g, n + ' servers', cx, cy + 4, { a: 'center', s: 16, b: true, c: c.ink });
      // right: users in the columns of their servers
      const X0 = 330, w = (z.W - X0 - 14) / 4;
      f.us.forEach((u, i) => {
        const x = X0 + (i % 4) * w, y = 34 + Math.floor(i / 4) * 66;
        const done = f.ph ? i <= f.i : false, known = f.ph ? true : i <= f.i, s = done ? u.b : u.a, m = done && u.a !== u.b;
        MLZ.rr(z.g, x, y, w - 6, 56, 8, { fill: known ? FDZ.tint(z, COLS[s], 0.2) : c.surf, stroke: m ? FDZ.col(z, 'red') : i === f.i ? FDZ.col(z, 'accent') : c.line, w: m || i === f.i ? 2.4 : 1 });
        D.text(z.g, u.k, x + (w - 6) / 2, y + 18, { a: 'center', s: 12, b: true, c: c.ink });
        D.text(z.g, !known ? '' : m ? `${u.a + 1} → ${u.b + 1}` : 'server ' + (s + 1), x + (w - 6) / 2, y + 35, { a: 'center', s: 11, c: c.ink2 });
        if (done) D.text(z.g, m ? 'moved' : 'stays', x + (w - 6) / 2, y + 50, { a: 'center', s: 10.5, b: true, c: m ? c.red : FDZ.col(z, 'green') });
      });
      if (f.ph) D.text(z.g, `moved so far: ${f.moved}`, X0, 318, { s: 14, b: true, c: c.ink });
      if (f.fin) FDZ.banner(z, `${f.moved} of ${f.us.length} users moved`, f.moved <= f.us.length / 2);
    }
  });
})();

/* =====================================================================================================
   2.1  Health checks: interval, threshold and what users feel between the crash and the removal
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdlbhealth', {
    title: 'From the crash to the removal',
    sub: 'Four servers, one request per server and second. Server 3 crashes at second 4. Every few seconds the balancer knocks on each door. Each Step is one second.',
    ask: 'One of four servers has crashed, and the load balancer has health checks. Why did users see errors for a while, and what decides how long?',
    rule: 'TIME TO NOTICE IS ABOUT INTERVAL × FAILED CHECKS IN A ROW',
    take: f => { const l = f[f.length - 1]; return l.gone ? `The server left the pool ${l.gone - 4} seconds after the crash, and ${l.err} user request${l.err > 1 ? 's' : ''} failed. A shorter interval or a lower threshold finds the crash sooner, and it also throws out healthy servers after one unlucky moment.` : 'The server was never taken out in this time. The interval and the threshold are too patient.'; },
    W: 660, H: 380,
    params: [
      { k: 'every', label: 'Seconds between checks', min: 1, max: 10, v: 3 },
      { k: 'need', label: 'Failed checks in a row to remove', min: 1, max: 5, v: 2 },
      { k: 'back', label: 'Server is repaired at second', min: 8, max: 24, v: 16 }
    ],
    tips: [
      { t: 'Play a check every 3 seconds and 2 failures. Count the red squares.', set: { every: 3, need: 2, back: 16 }, play: true },
      { t: 'Check every second and remove after one failure. Fast, and nervous.', set: { every: 1, need: 1, back: 16 }, play: true },
      { t: 'Every 5 seconds and 3 failures. Patient, and users pay for it.', set: { every: 5, need: 3, back: 20 }, play: true }
    ],
    code: {
      python: `def after_each_check(server, answered):
@ok     if answered:
@zero         server.fails = 0
@in         server.in_pool = True
@bad     else:
@plus         server.fails += 1
@out         if server.fails >= NEED:
@out2             server.in_pool = False`
    },
    frames(p) {
      const END = 24, CRASH = 4;
      let fails = 0, inPool = true, err = 0, gone = 0, ret = 0; const cells = [];
      const fr = [];
      for (let t = 1; t <= END; t++) {
        const dead = t >= CRASH && t < p.back, probe = t % p.every === 0;
        let say, calc, line = 'ok';
        const sent = inPool, bad = sent && dead; if (bad) err++;
        let ev = '';
        if (probe) {
          if (dead) { fails++; ev = 'x'; line = ['bad', 'plus']; if (inPool && fails >= p.need) { inPool = false; gone = t; line = ['bad', 'plus', 'out', 'out2']; } }
          else { fails = 0; ev = 'v'; line = ['ok', 'zero']; if (!inPool) { inPool = true; ret = t; line = ['ok', 'zero', 'in']; } }
        }
        cells.push({ sent, bad, probe, ev, dead });
        if (t === CRASH) say = 'Server 3 crashes. The balancer does not know it yet and still sends a request there.';
        else if (gone === t) say = `Check number ${fails} fails, and that is enough. Server 3 leaves the pool and gets no more requests.`;
        else if (ret === t) say = 'The check succeeds again. Server 3 is back in the pool.';
        else if (probe && dead) say = inPool ? `A check fails. That is ${fails} of ${p.need} needed, so the server stays in the pool for now.` : 'The check still fails. Server 3 stays outside.';
        else if (bad) say = 'A user is sent to the dead server and gets an error. No check is due in this second.';
        else if (t === p.back) say = 'Server 3 is repaired. It gets no requests until a check finds that it answers again.';
        else if (!inPool && !dead) say = 'Server 3 works again, but nobody has checked yet, so it stands idle.';
        else if (dead) say = 'Server 3 is still dead, and nobody notices, because the other three do the work.';
        else say = probe ? 'All four doors are checked, and all four answer.' : 'A normal second. All servers get one request.';
        calc = `second ${t}: ${probe ? 'check ' + (dead ? 'fails (' + fails + ')' : 'ok') : 'no check'}, errors ${err}`;
        fr.push({ t, say, calc, line, err, gone, inPool, dead, cells: cells.slice() });
      }
      fr[fr.length - 1].fin = true;
      return fr.map(f => Object.assign(f, { p: { ...p }, END }));
    },
    paint(z, f) {
      const c = z.col, w = 140, gap = (z.W - 28 - 4 * w) / 3;
      for (let s = 0; s < 4; s++) {
        const x = 14 + s * (w + gap), me = s === 2, dead = me && f.dead, out = me && !f.inPool;
        FDZ.node(z, x, 12, w, 60, 'server ' + (s + 1), dead ? (out ? 'dead, outside' : 'dead, in the pool') : out ? 'repaired, outside' : 'answers', { col: dead ? 'red' : out ? 'orange' : 'green', on: me });
      }
      const X0 = 110, cw = (z.W - X0 - 14) / f.END;
      const rows = [['is alive', 96], ['health check', 146], ['user request', 196]];
      D.text(z.g, 'server 3, second by second', 14, 92, { s: 12, b: true, c: c.ink2 });
      rows.forEach(([t, y]) => D.text(z.g, t, 14, y + 24, { s: 11.5, b: true, c: c.ink }));
      f.cells.forEach((k, i) => {
        const x = X0 + i * cw, W = cw - 3;
        MLZ.rr(z.g, x, 106, W, 28, 4, { fill: FDZ.col(z, k.dead ? 'red' : 'green') });
        if (k.probe) MLZ.rr(z.g, x, 156, W, 28, 4, { fill: FDZ.tint(z, k.ev === 'x' ? 'red' : 'green', 0.35), stroke: FDZ.col(z, k.ev === 'x' ? 'red' : 'green'), w: 1.6 });
        if (k.probe) D.text(z.g, k.ev === 'x' ? 'no' : 'ok', x + W / 2, 171, { a: 'center', bl: 'middle', s: 10, b: true, c: c.ink });
        if (k.sent) MLZ.rr(z.g, x, 206, W, 28, 4, { fill: FDZ.col(z, k.bad ? 'red' : 'green') });
        else MLZ.rr(z.g, x, 206, W, 28, 4, { fill: c.bg, stroke: c.line, w: 1 });
      });
      for (let s = 4; s <= f.END; s += 4) D.text(z.g, String(s), X0 + (s - 0.5) * cw, 252, { a: 'center', s: 10.5, c: c.ink2 });
      FDZ.node(z, 14, 268, (z.W - 40) / 2, 54, 'Failed user requests', String(f.err), { col: f.err ? 'red' : 'green', on: true, s: 14 });
      FDZ.node(z, 26 + (z.W - 40) / 2, 268, (z.W - 40) / 2, 54, 'Server 3 is', f.inPool ? 'in the pool' : 'taken out', { col: f.inPool ? (f.dead ? 'red' : 'green') : 'orange', on: true, s: 14 });
      if (f.fin) FDZ.banner(z, f.gone ? `Removed ${f.gone - 4} seconds after the crash` : 'Never noticed', f.gone && f.gone - 4 <= 3);
    }
  });
})();

/* =====================================================================================================
   2.2  Caching patterns: who talks to the database, and what is left when the cache dies
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const NAMES = { aside: 'cache-aside', readthrough: 'read-through', through: 'write-through', behind: 'write-behind' };
  const OPS = { r: 'read', w: 'write', x: 'the cache restarts empty', f: 'the cache writes its list to the database' };
  CW.trace('sdcachepat', {
    title: 'Four ways to put a cache in front of a database',
    sub: 'One value, a price. The letters are the events: r is a read, w is a write that raises the price by 10, f lets a write-behind cache save its changes, x is a crash of the cache. Compare the patterns with the same events.',
    ask: 'A cache holds a copy of the price. When the price changes, somebody must change the copy too. Who does it, and what is lost if the cache falls over at that moment?',
    rule: 'A COPY IS CHEAP TO READ AND EXPENSIVE TO KEEP TRUE',
    take: f => { const l = f[f.length - 1]; return l.lost ? `With ${NAMES[l.p.pat]} ${l.lost} write${l.lost > 1 ? 's were' : ' was'} lost, because the change lived only in the cache when it crashed. That is the price of fast writes.` : `With ${NAMES[l.p.pat]} the database was asked ${l.dbr} time${l.dbr === 1 ? '' : 's'} to read and ${l.dbw} time${l.dbw === 1 ? '' : 's'} to write. ${l.p.pat === 'behind' ? 'Writes were fast, and a crash before the save would have lost them.' : 'The database always had the newest value, so a crash of the cache lost nothing.'}`; },
    W: 660, H: 390,
    params: [
      { k: 'pat', label: 'Pattern', type: 'select', v: 'aside', opts: Object.entries(NAMES) },
      { k: 'ops', label: 'Events (r, w, f, x)', type: 'text', v: 'r r w r w w x r' }
    ],
    tips: [
      { t: 'Cache-aside. The app does all the work, and a write throws the copy away.', set: { pat: 'aside', ops: 'r r w r w w x r' }, play: true },
      { t: 'Write-through. Reads after a write are hits, and every write goes to two places.', set: { pat: 'through', ops: 'r r w r w w x r' }, play: true },
      { t: 'Write-behind with the same crash. Look at the last read.', set: { pat: 'behind', ops: 'r r w r w w x r' }, play: true },
      { t: 'Write-behind that saved in time. Three writes became one.', set: { pat: 'behind', ops: 'r w w w f x r' }, play: true }
    ],
    code: {
      python: `def read(key):
@look     value = cache.get(key)
@miss     if value is None:
@db         value = database.read(key)
@fill         cache.set(key, value)
@ret     return value

def write(key, value):
@wdb     database.write(key, value)          # aside, read-through, write-through
@del     cache.delete(key)                   # aside, read-through
@wset     cache.set(key, value)               # write-through, write-behind
@later     later.append((key, value))          # write-behind only`
    },
    frames(p) {
      const ops = String(p.ops).toLowerCase().split(/[\s,]+/).filter(Boolean);
      if (!ops.length || ops.some(o => !OPS[o])) throw new Error('Use the letters r, w, f and x with spaces between them.');
      if (ops.length > 14) throw new Error('At most 14 events, so that the picture stays readable.');
      let db = 100, c = null, newest = 100, dirty = 0, dbr = 0, dbw = 0, lost = 0;
      const fr = [{ i: -1, msgs: [], say: 'The database holds the price 100, and the cache is empty.', calc: 'database 100, cache empty', line: 'look' }];
      const snap = o => fr.push({ ...o });
      const st = () => ({ db, c, newest, dirty, dbr, dbw, lost });
      Object.assign(fr[0], st());
      ops.forEach((o, i) => {
        let say, calc, line, msgs;
        if (o === 'r') {
          if (c !== null) { say = `A read finds ${c} in the cache. ${c === newest ? 'The database is not touched.' : 'It is old.'}`; calc = `read: hit, ${c}`; line = ['look', 'ret']; msgs = [['app', 'cache', 'get'], ['cache', 'app', String(c)]]; }
          else {
            c = db; dbr++;
            const who = p.pat === 'aside' ? 'The app asks the database and puts a copy into the cache.' : 'The cache itself asks the database and keeps a copy. The app sees only the cache.';
            say = `A read misses. ${who} The answer is ${db}${db !== newest ? ', and the newer price is gone' : ''}.`; calc = `read: miss, database says ${db}`; line = ['look', 'miss', 'db', 'fill', 'ret'];
            msgs = p.pat === 'aside' ? [['app', 'cache', 'get: miss'], ['app', 'db', 'select'], ['app', 'cache', 'set']] : [['app', 'cache', 'get'], ['cache', 'db', 'select']];
          }
        } else if (o === 'w') {
          newest = (c !== null && dirty ? c : db) + 10;
          if (p.pat === 'aside' || p.pat === 'readthrough') { db = newest; dbw++; c = null; say = `A write puts ${newest} into the database, and then the app deletes the copy. The next read will miss.`; calc = `write ${newest}: database, delete copy`; line = ['wdb', 'del']; msgs = [['app', 'db', 'update'], ['app', 'cache', 'delete']]; }
          else if (p.pat === 'through') { db = newest; dbw++; c = newest; say = `A write puts ${newest} into the cache and into the database before the app may go on. Both agree.`; calc = `write ${newest}: cache and database`; line = ['wdb', 'wset']; msgs = [['app', 'cache', 'set'], ['cache', 'db', 'update']]; }
          else { c = newest; dirty++; say = `A write puts ${newest} into the cache only and returns at once. The database still says ${db}, and the change waits on a list.`; calc = `write ${newest}: cache only, ${dirty} waiting`; line = ['wset', 'later']; msgs = [['app', 'cache', 'set']]; }
        } else if (o === 'f') {
          if (p.pat === 'behind' && dirty) { db = c; dbw++; say = `The cache saves its list. ${dirty} change${dirty > 1 ? 's become' : ' becomes'} one write, and the database now says ${db}.`; calc = `save: ${dirty} changes, 1 write`; dirty = 0; msgs = [['cache', 'db', 'update']]; }
          else { say = 'There is nothing to save. The database already has everything.'; calc = 'save: nothing'; msgs = []; }
          line = 'later';
        } else {
          lost += dirty; say = `The cache restarts and is empty. ${dirty ? `${dirty} change${dirty > 1 ? 's' : ''} had not reached the database, and ${dirty > 1 ? 'they are' : 'it is'} lost.` : 'Nothing is lost, because the database has the newest value.'}`;
          calc = `crash: ${dirty} lost`; c = null; dirty = 0; line = 'look'; msgs = [];
        }
        snap({ i, o, say, calc, line, msgs, ...st() });
      });
      fr[fr.length - 1].fin = true;
      return fr.map(f => Object.assign(f, { ops, p: { ...p } }));
    },
    paint(z, f) {
      const c = z.col, n = f.ops.length, cw = Math.min(44, (z.W - 28) / n - 4);
      f.ops.forEach((o, i) => SBZ.chip(z, 14 + i * (cw + 4), 12, cw, 26, o, { on: i === f.i, col: i === f.i ? 'accent' : o === 'x' ? 'red' : o === 'w' ? 'orange' : undefined, dim: i < f.i, s: 13 }));
      const B = {
        app: FDZ.node(z, 14, 96, 130, 74, 'App', '', { col: 'accent', on: f.o === 'r' || f.o === 'w' }),
        cache: FDZ.node(z, 265, 70, 150, 74, 'Cache', f.c === null ? 'empty' : 'price ' + f.c, { col: f.c === null ? undefined : f.c === f.newest ? 'green' : 'red', on: true, s: 14, tag: f.dirty ? f.dirty + ' waiting' : '', tagCol: 'orange' }),
        db: FDZ.node(z, 500, 150, 146, 74, 'Database', 'price ' + f.db, { col: f.db === f.newest ? 'green' : 'orange', on: true, s: 14 })
      };
      f.msgs.forEach(([a, b, t], i) => {
        const A = B[a], T = B[b];
        const right = T.x > A.x, dy = f.msgs.filter(m => (m[0] === a && m[1] === b) || (m[0] === b && m[1] === a)).length > 1 ? (i ? 16 : -16) : 0;
        const x1 = right ? A.x + A.w : A.x, x2 = right ? T.x : T.x + T.w;
        const low = a === 'app' && b === 'db';
        const y1 = low ? A.y + A.h - 8 : A.y + A.h / 2 + dy - 6, y2 = low ? T.y + T.h - 12 : T.y + T.h / 2 + dy;
        SDZ.msg(z, x1 + (right ? 2 : -2), x2 + (right ? -2 : 2), y1, y2, t, { col: low || b === 'db' ? 'purple' : 'accent' });
      });
      D.text(z.g, `newest price that somebody wrote: ${f.newest}`, 14, 250, { s: 12.5, b: true, c: c.ink });
      const w = (z.W - 28 - 24) / 3;
      FDZ.node(z, 14, 264, w, 54, 'Reads at the database', String(f.dbr), { s: 14 });
      FDZ.node(z, 26 + w, 264, w, 54, 'Writes at the database', String(f.dbw), { s: 14 });
      FDZ.node(z, 38 + 2 * w, 264, w, 54, 'Lost writes', String(f.lost), { s: 14, col: f.lost ? 'red' : 'green', on: !!f.lost });
      if (f.fin) FDZ.banner(z, f.lost ? `${f.lost} writes lost` : 'No write lost', !f.lost);
    }
  });
})();

/* =====================================================================================================
   2.2  Eviction: FIFO, LRU, LFU and the perfect rule on the same list of requests
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const NAMES = { fifo: 'first in, first out', lru: 'LRU', lfu: 'LFU', opt: 'the perfect rule' };
  CW.trace('sdevict', {
    title: 'What to throw out when the cache is full',
    sub: 'Type the pages in the order in which they are read, and the number of places. Each Step reads one page. The small number under a page is what the rule looks at.',
    ask: 'The cache has room for three pages and a fourth one arrives. Which of the three should go, if you do not know what will be read next?',
    rule: 'LRU: THROW OUT WHAT WAS NOT USED FOR THE LONGEST TIME.   LFU: THROW OUT WHAT WAS USED THE LEAST',
    take: f => { const l = f[f.length - 1]; return `${l.hits} hits in ${l.seq.length} reads with ${NAMES[l.p.rule]}. ${l.p.rule === 'opt' ? 'No rule can do better, because this one looks into the future. Use it only as a yardstick.' : 'The perfect rule, which knows the future, gets ' + l.best + ' on the same list.'}`; },
    W: 660, H: 380,
    params: [
      { k: 'rule', label: 'Rule', type: 'select', v: 'lru', opts: Object.entries(NAMES) },
      { k: 'seq', label: 'Pages that are read', type: 'text', v: 'A A B A B C D A B E F A B' },
      { k: 'size', label: 'Places in the cache', min: 1, max: 5, v: 3 }
    ],
    tips: [
      { t: 'LRU with the default list. The pages C, D, E and F are read once, and they push A and B out.', set: { rule: 'lru', seq: 'A A B A B C D A B E F A B', size: 3 }, play: true },
      { t: 'LFU on the same list. It remembers that A and B were read often.', set: { rule: 'lfu', seq: 'A A B A B C D A B E F A B', size: 3 }, play: true },
      { t: 'Now the taste changes from A to X, Y and Z. LFU cannot let go of the old stars.', set: { rule: 'lfu', seq: 'A A A A B B B X Y X Y X Y Z', size: 3 }, play: true },
      { t: 'The same change with LRU. It forgets quickly, and here this is good.', set: { rule: 'lru', seq: 'A A A A B B B X Y X Y X Y Z', size: 3 }, play: true }
    ],
    code: {
      python: `def read(page):
@hit     if page in cache:
@upd         last_used[page] = now; uses[page] += 1
@hret         return cache[page]
@full     if len(cache) == SIZE:
@fifo         victim = min(cache, key=lambda p: loaded[p])       # FIFO
@lru         victim = min(cache, key=lambda p: last_used[p])    # LRU
@lfu         victim = min(cache, key=lambda p: uses[p])         # LFU
@del         del cache[victim]
@add     cache[page] = load(page)
@ret     return cache[page]`
    },
    frames(p) {
      const seq = SBZ.words(p.seq, 'Pages', 18);
      const play = rule => {
        let c = [], hits = 0; const out = [];
        seq.forEach((k, t) => {
          const e = c.find(x => x.k === k); let victim = null, why = '';
          if (e) { e.last = t; e.uses++; hits++; }
          else {
            if (c.length === p.size) {
              const next = x => { const j = seq.indexOf(x.k, t + 1); return j < 0 ? 999 : j; };
              const score = { fifo: x => x.born, lru: x => x.last, lfu: x => x.uses * 1000 + x.last, opt: x => -next(x) }[rule];
              victim = c.reduce((a, b) => score(b) < score(a) ? b : a);
              why = { fifo: `it came in first, at read ${victim.born + 1}`, lru: `its last use was at read ${victim.last + 1}, the oldest of all`, lfu: `it was used ${victim.uses} time${victim.uses > 1 ? 's' : ''}, the fewest`, opt: next(victim) === 999 ? 'it will never be read again' : `it is needed again only at read ${next(victim) + 1}` }[rule];
              c = c.filter(x => x !== victim);
            }
            c.push({ k, born: t, last: t, uses: 1 });
          }
          out.push({ t, k, hit: !!e, victim: victim && victim.k, why, hits, cache: c.map(x => ({ ...x })) });
        });
        return out;
      };
      const run = play(p.rule), best = play('opt').pop().hits, vl = p.rule === 'opt' ? 'lru' : p.rule;
      const fr = [{ t: -1, cache: [], hits: 0, say: `The cache is empty and has ${p.size} place${p.size > 1 ? 's' : ''}. The rule is ${NAMES[p.rule]}.`, calc: `rule: ${NAMES[p.rule]}, places: ${p.size}`, line: 'hit' }];
      run.forEach(s => fr.push({ ...s, say: s.hit ? `${s.k} is in the cache. That is a hit.` : s.victim ? `${s.k} is not there, and the cache is full. ${s.victim} has to go, because ${s.why}.` : `${s.k} is not there. There is still a free place.`, calc: `${s.k}: ${s.hit ? 'hit' : s.victim ? 'miss, out goes ' + s.victim : 'miss'}`, line: s.hit ? ['hit', 'upd', 'hret'] : s.victim ? ['hit', 'full', vl, 'del', 'add', 'ret'] : ['hit', 'add', 'ret'] }));
      fr[fr.length - 1].fin = true;
      return fr.map(f => Object.assign(f, { seq, run, best, p: { ...p } }));
    },
    paint(z, f) {
      const c = z.col, n = f.seq.length, X0 = 78, cw = (z.W - X0 - 12) / n, W = Math.min(40, cw - 4);
      D.text(z.g, 'read', 14, 30, { s: 12, b: true, c: c.ink2 });
      for (let r = 0; r < f.p.size; r++) D.text(z.g, 'place ' + (r + 1), 14, 74 + r * 40, { s: 12, b: true, c: c.ink2 });
      // keep every page in its own row while it stays
      const rows = Array(f.p.size).fill(null);
      f.seq.forEach((k, t) => {
        const x = X0 + t * cw, on = t === f.t, s = f.run[t];
        SBZ.chip(z, x, 12, W, 28, k, { on, col: on ? 'accent' : t < f.t ? (s.hit ? 'green' : 'orange') : undefined, s: 13, dim: t > f.t });
        if (t > f.t) return;
        for (let r = 0; r < rows.length; r++) if (rows[r] && !s.cache.some(e => e.k === rows[r])) rows[r] = null;
        s.cache.forEach(e => { if (!rows.includes(e.k)) rows[rows.indexOf(null)] = e.k; });
        rows.forEach((q, r) => {
          const e = q && s.cache.find(v => v.k === q), y = 56 + r * 40;
          SBZ.chip(z, x, y, W, 28, q || '', { col: q === k ? (s.hit ? 'green' : 'orange') : undefined, on: q === k && on, s: 13 });
          if (e && on) { const t2 = { fifo: 'in ' + (e.born + 1), lru: 'at ' + (e.last + 1), lfu: e.uses + '×', opt: '' }[f.p.rule]; D.text(z.g, t2, x + W / 2, y + 37, { a: 'center', s: 9.5, c: c.ink2 }); }
        });
      });
      const y = 270, w = (z.W - 40) / 2;
      FDZ.node(z, 14, y, w, 54, 'Hits so far', `${f.hits} of ${Math.max(0, f.t + 1)}`, { col: 'green', on: true, s: 14 });
      FDZ.node(z, 26 + w, y, w, 54, 'Thrown out now', f.victim || 'nothing', { col: f.victim ? 'red' : undefined, on: !!f.victim, s: 14 });
      if (f.fin) FDZ.banner(z, `${f.hits} of ${n} hits, the perfect rule gets ${f.best}`, f.hits >= f.best - 1);
    }
  });
})();

/* =====================================================================================================
   2.2  The stampede: one popular key expires, and every reader goes to the database
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const NAMES = { none: 'no protection', lock: 'one builder, others wait', stale: 'old copy while one renews', early: 'renew early by chance' };
  CW.trace('sdstampede', {
    title: 'A popular page expires',
    sub: 'Each Step is a tenth of a second. A fixed number of readers arrives in every step and wants the same page. The copy expires at step 5. Building it again takes several steps.',
    ask: 'The front page is read by thousands of people, and its copy lives for 60 seconds. For 60 seconds the database is bored. Why does it fall over in the second after that?',
    rule: 'QUERIES AT ONCE ≈ READERS PER SECOND × SECONDS NEEDED TO BUILD THE PAGE',
    take: f => { const l = f[f.length - 1]; return `Protection: ${NAMES[l.p.mode]}. The page was built ${l.built} time${l.built > 1 ? 's' : ''}, and at most ${l.peak} ${l.peak > 1 ? 'queries' : 'query'} ran at once. ${l.p.mode === 'none' ? 'Everybody who came before the first builder was ready started the same work.' : l.p.mode === 'lock' ? `The database is safe, and ${l.waited} readers had to wait.` : 'The database is safe, and nobody waited.'}`; },
    W: 660, H: 390,
    params: [
      { k: 'mode', label: 'Protection', type: 'select', v: 'none', opts: Object.entries(NAMES) },
      { k: 'per', label: 'Readers per step', min: 1, max: 10, v: 6 },
      { k: 'build', label: 'Steps to build the page', min: 1, max: 6, v: 4 }
    ],
    tips: [
      { t: 'No protection. Watch the purple bar grow until the first query is done.', set: { mode: 'none', per: 6, build: 4 }, play: true },
      { t: 'A lock. One query, and the others stand and wait.', set: { mode: 'lock', per: 6, build: 4 }, play: true },
      { t: 'Serve the old copy while one reader renews it. Nobody waits.', set: { mode: 'stale', per: 6, build: 4 }, play: true },
      { t: 'Renew early. The new copy is ready before the old one ends.', set: { mode: 'early', per: 6, build: 4 }, play: true }
    ],
    code: {
      python: `def read():
@get     page, expired = cache.get("page")
@ok     if page and not expired and not die_says_early():
@okr         return page
@lock     if lock.try_take():                  # only one gets it
@build         page = build()                   # slow
@set         cache.set("page", page)
@setr         return page
@stale     return old_page                      # or wait and look again
@none # without a lock every reader runs build()`
    },
    frames(p) {
      const END = 16, EXP = 5, start = p.mode === 'early' ? Math.max(1, EXP - p.build) : EXP;
      let running = [], built = 0, peak = 0, waited = 0, fresh = EXP; const bars = [], fr = [];
      let ready = Infinity;
      for (let t = 1; t <= END; t++) {
        const done = running.filter(e => e <= t).length; running = running.filter(e => e > t);
        if (done && ready === Infinity) { ready = t; fresh = 99; }
        const expired = t >= EXP && ready > t;
        let hit = 0, old = 0, wait = 0, q = 0, say, line;
        if (p.mode === 'none') { if (expired) { q = p.per; for (let i = 0; i < q; i++) running.push(t + p.build); } else hit = p.per; }
        else if (p.mode === 'early') { hit = p.per; if (t === start) { q = 1; hit = p.per - 1; running.push(t + p.build); } }
        else if (expired) { if (t === start) { q = 1; running.push(t + p.build); } if (p.mode === 'lock') { wait = p.per - q; waited += wait; } else old = p.per - q; }
        else hit = p.per;
        built += q; peak = Math.max(peak, running.length);
        if (p.mode === 'none' && q) { say = `${t === EXP ? 'The copy has expired. ' : ''}${q} readers miss, and each one starts its own query. ${running.length} queries now build the same page.`; line = ['get', 'none', 'build']; }
        else if (q && p.mode === 'early') { say = `The copy is still good, and the die tells one reader to renew it now. The others get the copy.`; line = ['get', 'lock', 'build']; }
        else if (q) { say = `The copy has expired. One reader takes the lock and builds the page. The other ${p.per - 1} ${p.mode === 'lock' ? 'wait' : 'get the old copy'}.`; line = ['get', 'lock', 'build', 'stale']; }
        else if (wait) { say = `${wait} more readers find no copy and no free lock, so they wait. The database works on one query only.`; line = ['get', 'lock', 'stale']; }
        else if (old) { say = `${old} readers get the old copy at once. It is a little out of date.`; line = ['get', 'lock', 'stale']; }
        else if (ready === t) { say = `The first query is done, and the new copy is in the cache. ${running.length ? running.length + ' useless queries are still running.' : 'All readers get it.'}`; line = ['set', 'setr']; }
        else { say = `${hit} readers get the copy from the cache. ${running.length ? running.length + (running.length > 1 ? ' queries are' : ' query is') + ' still running.' : 'The database has nothing to do.'}`; line = ['get', 'ok', 'okr']; }
        bars.push({ q: running.length, hit, old, wait, start: q });
        fr.push({ t, say, line, calc: `step ${t}: ${running.length} ${running.length === 1 ? 'query' : 'queries'} running${wait ? ', ' + wait + ' wait' : ''}`, bars: bars.slice(), built, peak, waited });
      }
      fr[fr.length - 1].fin = true;
      return fr.map(f => Object.assign(f, { p: { ...p }, END, EXP, top: Math.max(p.per, p.mode === 'none' ? p.per * p.build : p.per) }));
    },
    paint(z, f) {
      const c = z.col, X0 = 14, w = (z.W - 28) / f.END, W = w - 5;
      D.text(z.g, 'queries running in the database', X0, 20, { s: 12, b: true, c: c.ink });
      const y0 = 160, H = 126;
      D.line(z.g, X0, y0, z.W - 14, y0, c.line, 1.4);
      const ex = X0 + (f.EXP - 1) * w - 2;
      [[28, 160], [194, 262]].forEach(([a, b]) => D.line(z.g, ex, a, ex, b, FDZ.col(z, 'red'), 1.4, [4, 4]));
      D.text(z.g, 'the copy expires here', ex + 6, 38, { s: 11, b: true, c: c.red });
      f.bars.forEach((b, i) => {
        const x = X0 + i * w, h = b.q / Math.max(4, f.top) * (H - 26);
        if (b.q) { MLZ.rr(z.g, x, y0 - h, W, h, 4, { fill: FDZ.col(z, 'purple') }); D.text(z.g, String(b.q), x + W / 2, y0 - h - 6, { a: 'center', s: 12, b: true, c: c.ink }); }
      });
      D.text(z.g, 'what the readers of each step get', X0, 186, { s: 12, b: true, c: c.ink });
      f.bars.forEach((b, i) => {
        const x = X0 + i * w, kinds = [['hit', 'green'], ['old', 'orange'], ['wait', 'red'], ['start', 'purple']];
        let y = 194; const tot = f.p.per, hh = 62;
        kinds.forEach(([k, col]) => { if (!b[k]) return; const h = b[k] / tot * hh; MLZ.rr(z.g, x, y, W, Math.max(3, h - 1), 3, { fill: FDZ.tint(z, col, 0.75) }); y += h; });
        D.text(z.g, String(i + 1), x + W / 2, 272, { a: 'center', s: 10, c: c.ink2 });
      });
      [['green', 'the copy'], ['orange', 'the old copy'], ['red', 'must wait'], ['purple', 'runs a query']].forEach(([k, t], i) => { MLZ.rr(z.g, X0 + i * 120, 284, 11, 11, 3, { fill: FDZ.col(z, k) }); D.text(z.g, t, X0 + 16 + i * 120, 294, { s: 11, c: c.ink2 }); });
      D.text(z.g, `page built ${f.built} time${f.built === 1 ? '' : 's'}, at most ${f.peak} at once`, X0, 326, { s: 13, b: true, c: c.ink });
      if (f.fin) FDZ.banner(z, `Built ${f.built} time${f.built > 1 ? 's' : ''}`, f.built === 1);
    }
  });
})();
