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
