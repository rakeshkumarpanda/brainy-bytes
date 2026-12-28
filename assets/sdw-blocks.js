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

/* =====================================================================================================
   2.3  One copy at the edge, second by second: fresh, stale while revalidate, stale if error, gone
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdcdnfresh', {
    title: 'The life of one copy at the edge',
    sub: 'One reader asks every 10 seconds. The page changes at the origin at second 50. You set the three times that the origin writes into its answer, and when the origin is down.',
    ask: 'The origin says that a page may be kept for 60 seconds. What does the reader at second 70 get, and what if the origin is down at that moment?',
    rule: 'FRESH: ANSWER AT ONCE.   A LITTLE OLD: ANSWER AT ONCE AND RENEW BEHIND THE SCENES.   TOO OLD: ASK FIRST',
    take: f => { const l = f[f.length - 1]; return `The origin was asked ${l.org} times for ${l.log.length} readers. ${l.wait} of them had to wait for it, ${l.old} got a page that was no longer the newest, and ${l.err} saw an error.`; },
    W: 660, H: 370,
    params: [
      { k: 'max', label: 'max-age (s)', min: 0, max: 120, step: 10, v: 60 },
      { k: 'swr', label: 'stale-while-revalidate (s)', min: 0, max: 120, step: 10, v: 0 },
      { k: 'sie', label: 'stale-if-error (s)', min: 0, max: 200, step: 10, v: 0 },
      { k: 'down', label: 'Origin is down from second', min: 0, max: 200, step: 10, v: 130 }
    ],
    tips: [
      { t: 'Only max-age. The reader at the end of each life waits, and errors come when the origin is down.', set: { max: 60, swr: 0, sie: 0, down: 130 }, play: true },
      { t: 'Add 30 seconds of stale-while-revalidate. Nobody waits after the first reader.', set: { max: 60, swr: 30, sie: 0, down: 130 }, play: true },
      { t: 'The outage begins earlier, at second 100. The old copy runs out and errors come back.', set: { max: 60, swr: 30, sie: 0, down: 100 }, play: true },
      { t: 'The same outage with stale-if-error. No reader sees an error.', set: { max: 60, swr: 30, sie: 200, down: 100 }, play: true },
      { t: 'max-age 0. Every reader pays the long way.', set: { max: 0, swr: 0, sie: 0, down: 130 }, play: true }
    ],
    code: {
      python: `def answer(copy, now):
@age     age = now - copy.time if copy else None
@fresh     if copy and age < MAX_AGE:
@fresh2         return copy
@swr     if copy and age < MAX_AGE + SWR:
@swr2         renew_in_background()
@swr3         return copy
@ask     new = ask_origin()
@ok     if new.ok: store(new); return new
@sie     if copy and age < MAX_AGE + STALE_IF_ERROR:
@sie2         return copy
@err     return error`
    },
    frames(p) {
      let copy = null, org = 0, wait = 0, old = 0, err = 0; const log = [], fr = [];
      const ver = t => t >= 50 ? 2 : 1;
      for (let t = 0; t <= 190; t += 10) {
        const up = t < p.down, age = copy ? t - copy.t : null; let kind, say, line, shown = copy && copy.v;
        if (copy && age < p.max) { kind = 'fresh'; say = `The copy is ${age} seconds old, and up to ${p.max} are allowed. The edge answers at once.`; line = ['age', 'fresh', 'fresh2']; }
        else if (copy && age < p.max + p.swr) {
          kind = 'swr'; org++; line = ['age', 'swr', 'swr2', 'swr3'];
          if (up) { say = `The copy is ${age} seconds old, a little too old. The reader gets it at once, and the edge fetches a new one behind the scenes.`; copy = { t, v: ver(t) }; }
          else say = `The copy is ${age} seconds old. The reader gets it at once. The renewal behind the scenes fails, because the origin is down.`;
        } else {
          org++;
          if (up) { wait++; kind = 'wait'; copy = { t, v: ver(t) }; shown = copy.v; say = age === null ? 'There is no copy yet. The first reader waits for the origin, and the edge keeps the answer.' : `The copy is ${age} seconds old, too old to use. This reader waits while the edge asks the origin.`; line = ['age', 'ask', 'ok']; }
          else if (copy && age < p.max + p.sie) { kind = 'sie'; say = `The copy is ${age} seconds old, and the origin does not answer. The rule stale-if-error allows the old copy, so the reader sees a page.`; line = ['age', 'ask', 'sie', 'sie2']; }
          else { kind = 'err'; err++; shown = 0; say = 'The origin does not answer, and no copy may be used. The reader sees an error.'; line = ['age', 'ask', 'err']; }
        }
        if (shown && shown !== ver(t)) { old++; say += ' The page has already changed at the origin, so this is the old version.'; }
        log.push({ t, kind, shown, isOld: shown && shown !== ver(t), up, asked: kind !== 'fresh' });
        fr.push({ t, kind, say, line, calc: `second ${t}: ${{ fresh: 'fresh copy', swr: 'old copy, renewed behind', wait: 'waits for the origin', sie: 'old copy, origin down', err: 'error' }[kind]}`, log: log.slice(), org, wait, old, err });
      }
      fr[fr.length - 1].fin = true;
      return fr.map(f => Object.assign(f, { p: { ...p } }));
    },
    paint(z, f) {
      const c = z.col, n = 20, X0 = 96, w = (z.W - X0 - 12) / n, W = w - 4;
      const C = { fresh: 'green', swr: 'accent', wait: 'orange', sie: 'purple', err: 'red' };
      [['reader', 34], ['version', 82], ['origin', 130]].forEach(([t, y]) => D.text(z.g, t, 14, y + 18, { s: 12, b: true, c: c.ink }));
      for (let i = 0; i < n; i++) { const r = f.log[i], x = X0 + i * w; if (i % 2 === 0) D.text(z.g, String(i * 10), x + W / 2, 24, { a: 'center', s: 10, c: c.ink2 }); if (!r) continue;
        MLZ.rr(z.g, x, 34, W, 30, 5, { fill: FDZ.col(z, C[r.kind]), stroke: i === f.log.length - 1 ? c.ink : undefined, w: 2 });
        SBZ.chip(z, x, 82, W, 30, r.shown ? 'v' + r.shown : 'x', { col: r.isOld ? 'orange' : r.shown ? 'green' : 'red', s: 11 });
        MLZ.rr(z.g, x, 130, W, 30, 5, { fill: r.up ? (r.asked ? FDZ.col(z, 'teal') : c.surf) : FDZ.tint(z, 'red', 0.45), stroke: c.line, w: 1 });
        if (r.asked) D.text(z.g, 'ask', x + W / 2, 146, { a: 'center', bl: 'middle', s: MLZ.fit(z.g, 'ask', W - 2, 10, { b: true }), b: true, c: r.up ? '#fff' : c.ink });
      }
      const L = [['green', 'fresh copy'], ['accent', 'old copy, renewed'], ['orange', 'waits'], ['purple', 'old copy, origin down'], ['red', 'error']];
      let lx = 14; L.forEach(([k, t]) => { MLZ.rr(z.g, lx, 180, 11, 11, 3, { fill: FDZ.col(z, k) }); D.text(z.g, t, lx + 16, 190, { s: 11, c: c.ink2 }); lx += MLZ.tw(z.g, t, { s: 11 }) + 34; });
      D.text(z.g, 'orange version = the page has changed at the origin,  red origin = down', 14, 214, { s: 11, c: c.ink2 });
      const bw = (z.W - 28 - 36) / 4;
      [['Origin asked', f.org, 'teal'], ['Readers waited', f.wait, 'orange'], ['Saw an old page', f.old, 'accent'], ['Saw an error', f.err, 'red']].forEach(([t, v, k], i) => FDZ.node(z, 14 + i * (bw + 12), 232, bw, 54, t, String(v), { col: v ? k : undefined, on: !!v, s: 14 }));
      if (f.fin) FDZ.banner(z, f.err ? `${f.err} readers saw an error` : 'Nobody saw an error', !f.err);
    }
  });
})();

/* =====================================================================================================
   2.3  The cache key: too long and nothing hits, too short and one user sees the page of another
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const RQ = [
    { who: 'Asha', url: '/shoes?c=red&s=42', lang: 'en', body: 'red shoes, en' },
    { who: 'Ben', url: '/shoes?s=42&c=red', lang: 'en', body: 'red shoes, en' },
    { who: 'Chen', url: '/shoes?c=red&s=42&utm=mail', lang: 'en', body: 'red shoes, en' },
    { who: 'Dina', url: '/shoes?c=red&s=42', lang: 'de', body: 'red shoes, de' },
    { who: 'Emil', url: '/shoes?c=red&s=42&utm=ad', lang: 'de', body: 'red shoes, de' },
    { who: 'Asha', url: '/orders', lang: 'en', body: 'orders of Asha', priv: true },
    { who: 'Ben', url: '/orders', lang: 'en', body: 'orders of Ben', priv: true },
    { who: 'Fay', url: '/shoes?s=42&c=red&utm=x', lang: 'en', body: 'red shoes, en' }
  ];
  const NAMES = { long: 'whole address and every cookie', short: 'path only', good: 'clean address and language, private pages never stored' };
  CW.trace('sdcdnkey', {
    title: 'What belongs into the name of a copy',
    sub: 'Eight requests reach the edge. The rule decides under which name a copy is stored and looked up. Watch how many copies are made, and who gets what.',
    ask: 'Ben opens his orders and sees the orders of Asha. The server did nothing wrong. How did her page get to him?',
    rule: 'EVERYTHING THAT CHANGES THE ANSWER BELONGS INTO THE KEY, AND NOTHING ELSE',
    take: f => { const l = f[f.length - 1]; return l.wrong ? `${l.wrong} visitors got a page that was not made for them, because the key left out something that changes the answer. A wrong hit is far worse than a miss.` : l.hits ? `${l.hits} of ${RQ.length} requests were hits and nobody got a wrong page. The key holds what changes the answer and nothing more.` : 'Not one hit. The key holds things that do not change the answer, so every visitor gets a private copy.'; },
    W: 660, H: 400,
    params: [{ k: 'rule', label: 'The key is made of', type: 'select', v: 'long', opts: Object.entries(NAMES) }],
    tips: [
      { t: 'The whole address with all cookies. Safe, and useless.', set: { rule: 'long' }, play: true },
      { t: 'The path only. Many hits, and look at who gets what.', set: { rule: 'short' }, play: true },
      { t: 'The careful key.', set: { rule: 'good' }, play: true }
    ],
    code: {
      python: `def handle(request):
@priv     if is_private(request):
@priv2         return ask_origin(request)      # never stored
@key     key = make_key(request)
@hit     if key in store:
@hit2         return store[key]
@miss     answer = ask_origin(request)
@put     store[key] = answer
@ret     return answer`
    },
    frames(p) {
      const store = new Map(), log = [], fr = []; let hits = 0, wrong = 0;
      const key = r => {
        const [path, q] = r.url.split('?');
        if (p.rule === 'long') return `${r.url} + ${r.who}`;
        if (p.rule === 'short') return path;
        return (q ? path + '?' + q.split('&').filter(x => !x.startsWith('utm')).sort().join('&') : path) + ' ' + r.lang;
      };
      fr.push({ i: -1, say: `The edge is empty. The key is made of: ${NAMES[p.rule]}.`, calc: 'no copies', line: 'key', log: [], keys: [], hits, wrong });
      RQ.forEach((r, i) => {
        let res, got, say, line; const k = key(r);
        if (p.rule === 'good' && r.priv) { res = 'pass'; got = r.body; say = `${r.who} asks for a private page. The edge passes the request on and stores nothing.`; line = ['priv', 'priv2']; }
        else if (store.has(k)) { hits++; got = store.get(k); res = got === r.body ? 'hit' : 'wrong'; line = ['key', 'hit', 'hit2']; if (res === 'wrong') { wrong++; say = `${r.who} gets a copy that was made for somebody else: ${got}. The key does not contain what makes the two pages different.`; } else say = `${r.who} gets the stored copy. The name is the same, and the page is the right one.`; }
        else { store.set(k, r.body); res = 'miss'; got = r.body; say = `${r.who} asks for ${r.url}. There is no copy with this name, so the edge asks the origin and stores the answer.`; line = ['key', 'miss', 'put', 'ret']; }
        log.push({ ...r, res, got });
        fr.push({ i, say, line, calc: `${r.who}: ${res === 'wrong' ? 'WRONG hit' : res}, key ${res === 'pass' ? 'none' : k}`, log: log.slice(), keys: [...store.keys()], cur: res === 'pass' ? null : k, hits, wrong });
      });
      fr[fr.length - 1].fin = true;
      return fr.map(f => Object.assign(f, { p: { ...p } }));
    },
    paint(z, f) {
      const c = z.col, h = 34, w = 376;
      D.text(z.g, 'visitor, address, language', 14, 18, { s: 11.5, b: true, c: c.ink2 });
      RQ.forEach((r, i) => {
        const y = 26 + i * (h + 4), l = f.log[i], on = i === f.i;
        const col = !l ? undefined : { hit: 'green', miss: 'orange', wrong: 'red', pass: 'accent' }[l.res];
        MLZ.rr(z.g, 14, y, w, h, 7, { fill: col ? FDZ.tint(z, col, 0.22) : c.surf, stroke: on ? FDZ.col(z, col) : c.line, w: on ? 2.4 : 1 });
        D.text(z.g, r.who, 22, y + 21, { s: 12, b: true, c: l ? c.ink : c.ink2 });
        const t = `${r.url}  ${r.lang}`; D.text(z.g, t, 66, y + 21, { s: MLZ.fit(z.g, t, 218, 11.5), c: l ? c.ink : c.ink2 });
        if (l) D.text(z.g, { hit: 'hit', miss: 'miss', wrong: 'WRONG PAGE', pass: 'passed on' }[l.res], w + 6, y + 21, { a: 'right', s: 11, b: true, c: FDZ.col(z, col) });
      });
      const X = 404, W = z.W - X - 14;
      D.text(z.g, `copies at the edge: ${f.keys.length}`, X, 18, { s: 11.5, b: true, c: c.ink2 });
      f.keys.forEach((k, i) => SBZ.chip(z, X, 26 + i * 32, W, 27, k, { on: k === f.cur, col: k === f.cur ? 'accent' : undefined, s: 11 }));
      D.text(z.g, `hits ${f.hits}, wrong pages ${f.wrong}`, 14, 346, { s: 13, b: true, c: f.wrong ? c.red : c.ink });
      if (f.fin) FDZ.banner(z, f.wrong ? `${f.wrong} visitors saw a wrong page` : `${f.hits} hits, no wrong page`, !f.wrong && f.hits > 0);
    }
  });
})();

/* =====================================================================================================
   2.3  Tiers: many cities miss on their own, a shield in the middle asks the origin once
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdcdntier', {
    title: 'Twelve cities, one origin',
    sub: 'Each Step is one reader in some city who wants the same page. A city that has no copy must fetch one. With a shield the cities ask a middle cache and not the origin.',
    ask: 'Ten thousand people read the page, and the hit rate is excellent. A new version is released, and the small origin server falls over. Who asked it all those questions?',
    rule: 'WITHOUT A SHIELD THE ORIGIN IS ASKED ONCE PER CITY.   WITH ONE, ONCE',
    take: f => { const l = f[f.length - 1]; return `${l.log.length} readers in ${new Set(l.log).size} cities caused ${l.org} question${l.org > 1 ? 's' : ''} at the origin. ${l.p.shield ? 'The shield answered all other cities.' : 'Each city misses on its own, because the caches do not know each other.'}`; },
    W: 660, H: 400,
    params: [
      { k: 'shield', label: 'Shield between the cities and the origin', type: 'check', v: false },
      { k: 'n', label: 'Readers', min: 6, max: 40, v: 20 },
      { k: 'purge', label: 'New version after this many readers (0 = never)', min: 0, max: 40, v: 0 }
    ],
    tips: [
      { t: 'No shield. Each new city goes all the way to the origin.', set: { shield: false, n: 20, purge: 0 }, play: true },
      { t: 'With a shield. One long way, and then only short ones.', set: { shield: true, n: 20, purge: 0 }, play: true },
      { t: 'No shield, and a new version empties all cities after 15 readers.', set: { shield: false, n: 36, purge: 15 }, play: true }
    ],
    code: {
      python: `def read(city):
@hit     if city.has_copy():
@hit2         return city.copy
@sh     if SHIELD:
@sh2         if not shield.has_copy():
@sh3             shield.copy = origin.fetch()
@sh4         city.copy = shield.copy
@no     else:
@no2         city.copy = origin.fetch()
@ret     return city.copy`
    },
    frames(p) {
      const rnd = SBZ.rng(11); let has = Array(12).fill(false), mid = false, org = 0, hits = 0; const log = [], fr = [];
      fr.push({ city: -1, has: has.slice(), mid, org, hits, log: [], say: 'All twelve cities are empty, and the page exists only at the origin.', calc: 'origin asked: 0', line: 'hit' });
      for (let i = 0; i < p.n; i++) {
        let pre = '';
        if (p.purge && i === p.purge) { has = Array(12).fill(false); mid = false; pre = 'A new version is out, and every copy was removed. '; }
        const c = Math.floor(rnd() * 12); let way, say, line;
        if (has[c]) { hits++; way = 'edge'; say = `The reader in city ${c + 1} is served there. The answer comes from nearby.`; line = ['hit', 'hit2']; }
        else if (p.shield && mid) { way = 'shield'; has[c] = true; say = `City ${c + 1} has no copy and asks the shield. The shield has one, so the origin hears nothing.`; line = ['sh', 'sh4', 'ret']; }
        else if (p.shield) { way = 'origin'; org++; mid = true; has[c] = true; say = `City ${c + 1} asks the shield, and the shield is empty too. It asks the origin, and now both have a copy.`; line = ['sh', 'sh2', 'sh3', 'sh4', 'ret']; }
        else { way = 'origin'; org++; has[c] = true; say = `City ${c + 1} has no copy, so it asks the origin.`; line = ['no', 'no2', 'ret']; }
        log.push(c);
        fr.push({ city: c, way, has: has.slice(), mid, org, hits, log: log.slice(), say: pre + say, calc: `reader ${i + 1}, city ${c + 1}: ${way}, origin asked ${org}`, line });
      }
      fr[fr.length - 1].fin = true;
      return fr.map(f => Object.assign(f, { p: { ...p } }));
    },
    paint(z, f) {
      const c = z.col, cw = 96, ch = 40, x0 = 14, y0 = 20, step = (z.W - 28 - cw) / 5;
      const pos = i => i < 6 ? [x0 + i * step, y0] : [x0 + (i - 6) * step, y0 + 50];
      const orgB = FDZ.node(z, z.W / 2 - 100, 270, 200, 54, 'Origin', `asked ${f.org} time${f.org === 1 ? '' : 's'}`, { col: 'purple', on: f.way === 'origin', s: 14 });
      const mid = f.p.shield ? FDZ.node(z, z.W / 2 - 90, 178, 180, 48, 'Shield', f.mid ? 'has a copy' : 'empty', { col: f.mid ? 'green' : undefined, on: f.way === 'shield' || f.way === 'origin' }) : null;
      if (f.city >= 0 && f.way !== 'edge') {
        const [x, y] = pos(f.city), a = { x, y: y + (f.city < 6 ? 0 : 0), w: cw, h: ch };
        const from = f.city < 6 ? { x: x + cw / 2 - 1 + (f.city < 3 ? 50 : -50), y: 110, w: 2, h: 0 } : { x: a.x, y: a.y, w: cw, h: ch };
        if (f.city < 6) D.line(z.g, x + cw / 2, y + ch, from.x + 1, 110, FDZ.col(z, 'orange'), 2);
        const to = mid || orgB;
        D.arrow(z.g, from.x + from.w / 2, from.y + from.h, to.x + to.w / 2, to.y, FDZ.col(z, 'orange'), 2.2);
        if (mid && f.way === 'origin') D.arrow(z.g, mid.x + mid.w / 2, mid.y + mid.h, orgB.x + orgB.w / 2, orgB.y, FDZ.col(z, 'orange'), 2.2);
      }
      for (let i = 0; i < 12; i++) { const [x, y] = pos(i); SBZ.chip(z, x, y, cw, ch, 'city ' + (i + 1) + (f.has[i] ? ', copy' : ''), { col: i === f.city ? (f.way === 'edge' ? 'green' : 'orange') : f.has[i] ? 'green' : undefined, on: i === f.city, s: 11.5, dim: !f.has[i] }); }
      D.text(z.g, `readers ${f.log.length}`, 14, 292, { s: 13, b: true, c: c.ink });
      D.text(z.g, `served nearby ${f.hits}`, 14, 314, { s: 13, b: true, c: c.ink });
      if (f.fin) FDZ.banner(z, `Origin asked ${f.org} times for ${f.log.length} readers`, f.org <= 2);
    }
  });
})();

/* =====================================================================================================
   2.4  Uploading a large file over a connection that breaks: in one piece, or in parts
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdblobup', {
    title: 'A large file and a bad connection',
    sub: 'A phone uploads a video. The connection breaks each time it has carried a certain number of megabytes. You choose whether the file travels in one piece or in parts.',
    ask: 'The file has 60 MB and the connection breaks after every 35 MB. How often must a file in one piece be started before it arrives?',
    rule: 'ONE PIECE: A BREAK LOSES EVERYTHING.   PARTS: A BREAK LOSES THE PART THAT WAS UNDER WAY',
    take: f => { const l = f[f.length - 1]; return l.ok ? `The file has ${l.p.size} MB, and ${l.sent} MB were sent. ${l.sent - l.p.size} MB were wasted in ${l.breaks} break${l.breaks === 1 ? '' : 's'}.` : `After ${l.breaks} breaks and ${l.sent} MB nothing useful has arrived. A piece must be smaller than what the connection can carry.`; },
    W: 660, H: 350,
    params: [
      { k: 'multi', label: 'Send in parts', type: 'check', v: false },
      { k: 'size', label: 'File (MB)', min: 20, max: 100, step: 10, v: 60 },
      { k: 'part', label: 'Size of a part (MB)', min: 5, max: 50, step: 5, v: 10 },
      { k: 'cut', label: 'Breaks after every (MB, 0 = never)', min: 0, max: 100, step: 5, v: 35 }
    ],
    tips: [
      { t: 'One piece of 60 MB, and the connection carries 35. It never arrives.', set: { multi: false, size: 60, part: 10, cut: 35 }, play: true },
      { t: 'Parts of 10 MB over the same connection. Each break costs a few megabytes.', set: { multi: true, size: 60, part: 10, cut: 35 }, play: true },
      { t: 'Parts of 50 MB are larger than the connection can carry. Parts alone do not help.', set: { multi: true, size: 100, part: 50, cut: 35 }, play: true },
      { t: 'A perfect connection. The parts bring nothing here except more requests.', set: { multi: true, size: 60, part: 10, cut: 0 }, play: true }
    ],
    code: {
      python: `def upload(file):
@open     upload_id = store.open_upload()
@loop     for number, piece in parts(file):
@try         while not store.put(upload_id, number, piece):
@again             wait_and_try_again()
@done     store.complete(upload_id)`
    },
    frames(p) {
      const ps = p.multi ? p.part : p.size, n = Math.ceil(p.size / ps), size = i => Math.min(ps, p.size - i * ps);
      const st = Array(n).fill(''), fr = []; let sent = 0, breaks = 0, run = 0, dead = false;
      const push = (i, say, line, calc) => fr.push({ i, st: st.slice(), sent, breaks, say, line, calc, n, ps });
      push(-1, p.multi ? `The file of ${p.size} MB is cut into ${n} part${n > 1 ? 's' : ''}. The store opens an upload and gives it a number.` : `The file of ${p.size} MB will travel in one piece.`, 'open', `${n} piece${n > 1 ? 's' : ''} of up to ${ps} MB`);
      for (let i = 0; i < n && !dead; i++) {
        for (let a = 1; ; a++) {
          const room = p.cut ? p.cut - run : Infinity, s = size(i), what = p.multi ? `Part ${i + 1}` : 'The file';
          if (s <= room) { sent += s; run += s; st[i] = 'ok'; push(i, `${what} arrives with ${s} MB. The store confirms it, and it will never be sent again.`, 'try', `piece ${i + 1}: +${s} MB, sent ${sent} MB`); if (p.cut && run >= p.cut) run = 0; break; }
          sent += room; breaks++; run = 0; st[i] = 'cut';
          push(i, room ? `The connection breaks after ${room} MB of ${what.toLowerCase()}. These ${room} MB are lost. ${p.multi && i ? `The ${i} part${i > 1 ? 's' : ''} before are safe.` : 'It starts again from the beginning.'}` : `The connection breaks before ${what.toLowerCase()} can start.`, ['try', 'again'], `piece ${i + 1}, attempt ${a}: ${room} MB lost`);
          if (a >= 4) { dead = true; break; }
        }
      }
      if (dead) push(-1, 'The same thing happens again and again. The piece is larger than what one connection can carry, so it will never arrive.', 'again', 'gives up');
      else push(-1, p.multi ? 'All parts are there. The last request puts them together, and only now the object is visible.' : 'The object is complete and visible.', 'done', 'complete');
      const l = fr[fr.length - 1]; l.fin = true; l.ok = !dead;
      return fr.map(f => Object.assign(f, { p: { ...p } }));
    },
    paint(z, f) {
      const c = z.col, W = z.W - 28, sc = W / f.p.size;
      D.text(z.g, 'the file on the phone', 14, 22, { s: 12, b: true, c: c.ink2 });
      D.text(z.g, 'what the store has', 14, 132, { s: 12, b: true, c: c.ink2 });
      for (let i = 0; i < f.n; i++) {
        const w = Math.min(f.ps, f.p.size - i * f.ps) * sc, x = 14 + i * f.ps * sc, s = f.st[i], on = i === f.i;
        SBZ.chip(z, x + 1, 34, w - 2, 44, f.n === 1 ? f.p.size + ' MB' : String(i + 1), { col: s === 'cut' ? 'red' : s === 'ok' ? 'green' : 'accent', on, s: 13 });
        SBZ.chip(z, x + 1, 144, w - 2, 44, s === 'ok' ? 'safe' : s === 'cut' ? 'lost' : 'empty', { col: s === 'ok' ? 'green' : s === 'cut' ? 'red' : undefined, dash: s === 'ok' ? undefined : [4, 4], on: on && s === 'ok', s: 12, dim: !s });
        if (on) D.arrow(z.g, x + w / 2, 82, x + w / 2, 140, FDZ.col(z, s === 'cut' ? 'red' : 'green'), 2.4);
      }
      const bw = (W - 24) / 3;
      [['Sent', f.sent + ' MB', 'accent'], ['Safe in the store', f.st.reduce((a, s, i) => a + (s === 'ok' ? Math.min(f.ps, f.p.size - i * f.ps) : 0), 0) + ' MB', 'green'], ['Breaks', String(f.breaks), f.breaks ? 'red' : undefined]].forEach(([t, v, k], i) => FDZ.node(z, 14 + i * (bw + 12), 212, bw, 54, t, v, { col: k, on: i < 2, s: 14 }));
      if (f.fin) FDZ.banner(z, f.ok ? 'The object is complete' : 'The file never arrives', f.ok);
    }
  });
})();

/* =====================================================================================================
   2.4  Inside the store: bytes first, then the entry in the index
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const STEPS = {
    data: ['disk 1', 'disk 2', 'disk 3', 'index'],
    index: ['index', 'disk 1', 'disk 2', 'disk 3']
  };
  CW.trace('sdblobwrite', {
    title: 'A new version, and a crash in the middle',
    sub: 'Version 2 of cat.jpg is written to three disks and entered in the index. The store may crash after any step. Then a reader comes.',
    ask: 'The bytes of version 2 are on two disks, and the power fails. What should the next reader get: version 1, version 2 or an error?',
    rule: 'FIRST THE BYTES, THEN ONE SMALL ENTRY THAT MAKES THEM VISIBLE',
    take: f => { const l = f[f.length - 1]; return { v2: 'The reader got version 2 complete, because the index changed only after all bytes were safe.', v1: 'The reader got version 1 complete. The writer never received an OK, so it will try again. The unused bytes are cleaned up later.', bad: 'The index promised something that the disks did not have. The order was wrong.' }[l.got]; },
    W: 660, H: 380,
    params: [
      { k: 'order', label: 'Order', type: 'select', opts: [['data', 'bytes first, index last'], ['index', 'index first, bytes after']], v: 'data' },
      { k: 'crash', label: 'Crash after step (4 = no crash)', min: 0, max: 4, v: 4 }
    ],
    tips: [
      { t: 'The normal case. Three disks, then the index, then OK.', set: { order: 'data', crash: 4 }, play: true },
      { t: 'Crash after two disks. The old version is untouched.', set: { order: 'data', crash: 2 }, play: true },
      { t: 'The index first, and a crash right after it. The reader is sent to bytes that do not exist.', set: { order: 'index', crash: 1 }, play: true }
    ],
    code: {
      python: `def put(key, data):
@place     disks = placement.choose(3)
@bytes     for disk in disks:
@bytes2         disk.write_and_flush(data)
@index     index[key] = disks, checksum(data)
@ok     return "200 OK"`
    },
    frames(p) {
      const S = STEPS[p.order], fr = [], d = [1, 1, 1]; let ix = 1; const have = [false, false, false];
      const push = o => fr.push({ have: have.slice(), ix, ...o });
      push({ at: -1, say: 'Version 1 is stored on three disks, and the index points to it. Version 2 arrives, and three places for it have been chosen.', calc: 'index: cat.jpg is version 1', line: 'place' });
      for (let i = 0; i < p.crash; i++) {
        if (S[i] === 'index') { ix = 2; push({ at: 'index', say: `The index entry now points to version 2. From this moment every reader is sent to the new bytes${have.every(Boolean) ? ', and they are all there.' : ', although they are not all there yet.'}`, calc: `step ${i + 1}: index points to version 2`, line: 'index' }); }
        else { const k = +S[i].slice(5) - 1; have[k] = true; push({ at: k, say: `Disk ${k + 1} writes the bytes of version 2 beside the old ones. ${ix === 1 ? 'No reader can see them yet.' : ''}`, calc: `step ${i + 1}: version 2 on ${have.filter(Boolean).length} of 3 disks`, line: ['bytes', 'bytes2'] }); }
      }
      if (p.crash < 4) push({ at: 'crash', crashed: true, say: `The store crashes after step ${p.crash}. The writer gets no answer. After the restart the disks and the index are just as they were.`, calc: 'crash', line: p.crash < 3 ? 'bytes' : 'index' });
      else push({ at: 'ok', say: 'All steps are done, and the writer gets 200 OK.', calc: '200 OK', line: 'ok' });
      const n = have.filter(Boolean).length, got = ix === 1 ? 'v1' : n === 3 ? 'v2' : 'bad';
      push({ at: 'read', got, fin: true, crashed: p.crash < 4, say: got === 'v1' ? 'A reader asks the index and is sent to version 1, which is complete. Nothing half finished is visible.' : got === 'v2' ? 'A reader asks the index and is sent to version 2, which is complete.' : `A reader asks the index and is sent to version 2, which exists on only ${n} of 3 disks. ${n ? 'It is one more failure away from being lost, and the store believes it is safe.' : 'There is nothing to read.'}`, calc: { v1: 'reader gets version 1', v2: 'reader gets version 2', bad: 'the index points to missing bytes' }[got], line: 'index' });
      return fr.map(f => Object.assign(f, { p: { ...p } }));
    },
    paint(z, f) {
      const w = (z.W - 28 - 40) / 3;
      const ix = FDZ.node(z, z.W / 2 - 130, 16, 260, 58, 'Index', `cat.jpg = version ${f.ix}`, { col: f.ix === 2 ? 'green' : 'purple', on: f.at === 'index' || f.at === 'read', s: 15 });
      for (let i = 0; i < 3; i++) {
        const x = 14 + i * (w + 20);
        D.arrow(z.g, ix.x + ix.w * (0.2 + 0.3 * i), 76, x + w / 2, 130, FDZ.col(z, f.at === 'read' ? (f.got === 'bad' ? 'red' : 'green') : 'purple'), f.at === 'read' ? 2.6 : 1.3);
        MLZ.rr(z.g, x, 134, w, 122, 8, { fill: z.col.surf, stroke: f.at === i ? FDZ.col(z, 'accent') : z.col.line, w: f.at === i ? 2.4 : 1.2 });
        D.text(z.g, 'disk ' + (i + 1), x + 12, 154, { s: 12, b: true, c: z.col.ink2 });
        SBZ.chip(z, x + 12, 164, w - 24, 36, 'version 1', { col: 'purple', on: f.ix === 1 && f.at === 'read', s: 12.5 });
        SBZ.chip(z, x + 12, 208, w - 24, 36, f.have[i] ? 'version 2' : 'no version 2', { col: f.have[i] ? 'green' : undefined, dash: f.have[i] ? undefined : [4, 4], on: f.at === i || (f.ix === 2 && f.at === 'read' && f.have[i]), s: 12.5, dim: !f.have[i] });
      }
      D.text(z.g, f.at === 'ok' || (f.fin && !f.crashed) ? 'writer: 200 OK' : f.crashed ? 'writer: no answer, will try again' : 'writer: waiting', 14, 288, { s: 13, b: true, c: FDZ.col(z, f.crashed ? 'red' : f.at === 'ok' || f.fin ? 'green' : 'accent') });
      if (f.fin) FDZ.banner(z, { v1: 'The reader gets version 1, complete', v2: 'The reader gets version 2, complete', bad: 'The index points to bytes that are missing' }[f.got], f.got !== 'bad');
    }
  });
})();

/* =====================================================================================================
   2.4  Copies or pieces: what survives, and what it costs
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdblobec', {
    title: 'Copies or coded pieces',
    sub: 'An object of 12 MB is kept as full copies, or as data pieces with extra pieces calculated from them. The machines you name fail one after another.',
    ask: 'Three copies survive the loss of any two machines. Can something that needs half the space survive the same?',
    rule: 'k DATA PIECES + m EXTRA PIECES: ANY k OF THEM ARE ENOUGH',
    take: f => { const l = f[f.length - 1]; return `${l.name} uses ${l.space} MB for an object of 12 MB, ${(l.space / 12).toFixed(2)} times. ${l.left >= l.need ? `It survived ${l.lost.length} failure${l.lost.length === 1 ? '' : 's'}, and repairing one piece means reading ${l.read} MB.` : `After ${l.lost.length} failures the object is lost.`}`; },
    W: 660, H: 330,
    params: [
      { k: 'way', label: 'Way to store', type: 'select', opts: [['copy', 'full copies'], ['code', 'coded pieces']], v: 'copy' },
      { k: 'k', label: 'Data pieces (coded)', min: 2, max: 6, v: 4 },
      { k: 'm', label: 'Extra copies or extra pieces', min: 1, max: 4, v: 2 },
      { k: 'fail', label: 'Machines that fail', type: 'text', v: '2 3' }
    ],
    tips: [
      { t: 'Three copies, two machines fail. One copy is left, at three times the space.', set: { way: 'copy', k: 4, m: 2, fail: '2 3' }, play: true },
      { t: 'Four pieces and two extra ones. The same two failures, at half the space.', set: { way: 'code', k: 4, m: 2, fail: '2 3' }, play: true },
      { t: 'One failure more than there are extra pieces. The object is gone.', set: { way: 'code', k: 4, m: 2, fail: '1 2 6' }, play: true }
    ],
    code: {
      python: `def read(object):
@alive     alive = [m for m in machines if m.answers()]
@need     if len(alive) < NEEDED: raise Lost
@data     if all data pieces are alive:
@data2         return join(data pieces)
@calc     return calculate_from(any NEEDED of alive)`
    },
    frames(p) {
      const copy = p.way === 'copy', n = copy ? 1 + p.m : p.k + p.m, need = copy ? 1 : p.k, each = 12 / need;
      const fail = [...new Set(SBZ.ints(p.fail, 'Machines that fail', 1, n, 6))], fr = [], lost = [];
      const base = { n, need, each, space: Math.round(each * n * 10) / 10, copy, name: copy ? `${n} copies` : `${p.k} + ${p.m} pieces`, read: 12 };
      const push = o => fr.push({ ...base, lost: lost.slice(), left: n - lost.length, ...o });
      push({ now: -1, say: copy ? `${n} machines hold the whole object, 12 MB each.` : `The object is cut into ${p.k} pieces of ${+each.toFixed(1)} MB. ${p.m} extra pieces of the same size are calculated from them. Each lies on another machine.`, calc: `${n} × ${+each.toFixed(1)} MB = ${base.space} MB`, line: 'alive' });
      for (const x of fail) {
        lost.push(x); const left = n - lost.length; if (left < need) { push({ now: x, say: `Machine ${x} fails. ${left} ${copy ? 'copies' : 'pieces'} are left and ${need} are needed. The object cannot be read any more.`, calc: `${left} left, ${need} needed: lost`, line: 'need' }); break; }
        const data = !copy && lost.some(v => v <= p.k);
        push({ now: x, say: copy ? `Machine ${x} fails. ${left} full cop${left === 1 ? 'y is' : 'ies are'} left, and one is enough.` : `Machine ${x} fails. ${left} pieces are left and ${need} are needed. ${data ? 'The missing data is calculated from the others.' : 'Only an extra piece is missing, so reading works as before.'}`, calc: `${left} left, ${need} needed: readable`, line: data ? ['alive', 'calc'] : ['alive', 'data', 'data2'] });
      }
      fr[fr.length - 1].fin = true;
      return fr.map(f => Object.assign(f, { p: { ...p } }));
    },
    paint(z, f) {
      const c = z.col, g = 10, w = Math.min(110, (z.W - 28 - g * (f.n - 1)) / f.n), H = 110;
      for (let i = 0; i < f.n; i++) {
        const x = 14 + i * (w + g), dead = f.lost.includes(i + 1), extra = !f.copy && i >= f.need;
        MLZ.rr(z.g, x, 38, w, H, 8, { fill: dead ? FDZ.tint(z, 'red', 0.3) : FDZ.tint(z, extra ? 'purple' : 'green', 0.25), stroke: f.now === i + 1 ? FDZ.col(z, 'red') : c.line, w: f.now === i + 1 ? 2.6 : 1.2, dash: dead ? [4, 4] : undefined });
        const T = (t, y, s, col) => D.text(z.g, t, x + w / 2, y, { a: 'center', s: MLZ.fit(z.g, t, w - 6, s, { b: true }), b: true, c: col || c.ink });
        T('machine ' + (i + 1), 58, 11, c.ink2); T(dead ? 'gone' : f.copy ? 'whole object' : extra ? 'extra ' + (i + 1 - f.need) : 'data ' + (i + 1), 92, 13); T(+f.each.toFixed(1) + ' MB', 122, 12, c.ink2);
      }
      const bw = (z.W - 28 - 24) / 3;
      [['Space used', `${f.space} MB for 12 MB`, 'accent'], ['Left, needed', `${f.left} left, ${f.need} needed`, f.left < f.need ? 'red' : 'green'], ['Read to repair one', `${f.read} MB`, 'orange']].forEach(([t, v, k], i) => FDZ.node(z, 14 + i * (bw + 12), 176, bw, 56, t, v, { col: k, on: true, s: 14 }));
      if (f.fin) FDZ.banner(z, f.left >= f.need ? 'The object can still be read' : 'The object is lost', f.left >= f.need);
    }
  });
})();
