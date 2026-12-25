/* ===== System Design, section 8 Interviews: animations of the case chapters 8.1 (URL shortener), 8.2 (news feed and
   notifications), 8.3 (chat) and 8.4 (collaborative editing). The other case chapters use assets/sdw-iv2.js.
   Helpers: assets/sdwidgets.js (SDZ), assets/fdwidgets.js (FDZ) and SDIA below.

     SDIA.flow(z, nodes, f, k, links)     a drawing of boxes. nodes is { id: [x, y, w, h, title] }. The frame says what
                                          happens: f.on (ids that are lit), f.body { id: text }, f.dead (ids that are
                                          down), f.hide (ids not built yet), f.go (a list of [from, to, label, colour,
                                          dashed, lift]). links are quiet lines that are always there: [from, to]
     SDIA.list(z, x, y, w, title, items, o)
                                          a titled column of short lines. An item is a text or [text, colour, lit].
                                          o.rows is the number of lines the box has room for, o.h the line height
     SDIA.words(s, max, name)             the words of a text field, or an error in plain words
     SDIA.n(v)                            a whole number with commas, '19,300'
     SDIA.rand(seed)                      a small repeatable random number generator, () => 0..1 ===== */
const SDIA = (() => {
  const { D } = MLZ;
  function flow(z, nodes, f, k, links = []) {
    const hide = f.hide || [], dead = f.dead || [], on = f.on || [], body = f.body || {};
    const N = id => { const n = nodes[id]; return { x: n[0], y: n[1], w: n[2], h: n[3] }; };
    links.forEach(([a, b]) => {
      if (hide.includes(a) || hide.includes(b)) return;
      const p = N(a), q = N(b);
      const s = q.x >= p.x + p.w - 2 ? [p.x + p.w, p.y + p.h / 2, q.x, q.y + q.h / 2] : q.x + q.w <= p.x + 2 ? [p.x, p.y + p.h / 2, q.x + q.w, q.y + q.h / 2] : q.y > p.y ? [p.x + p.w / 2, p.y + p.h, q.x + q.w / 2, q.y] : [p.x + p.w / 2, p.y, q.x + q.w / 2, q.y + q.h];
      D.line(z.g, ...s, z.col.line, 1.6, [3, 4]);
    });
    Object.entries(nodes).forEach(([id, n]) => {
      if (hide.includes(id)) return;
      const lit = on.includes(id), down = dead.includes(id), col = down ? 'red' : (f.col && f.col[id]) || (lit ? 'accent' : null);
      FDZ.node(z, n[0], n[1], n[2], n[3], n[4], '', { on: lit || down, col, dash: down ? [5, 4] : undefined });
      String(body[id] || '').split('|').filter(Boolean).forEach((t, i) => D.text(z.g, t, n[0] + 8, n[1] + 36 + i * 16, { s: MLZ.fit(z.g, t, n[2] - 14, 11.5, {}), c: z.col.ink }));
      if (down) { D.line(z.g, n[0] + n[2] - 20, n[1] + 6, n[0] + n[2] - 8, n[1] + 18, z.col.red, 2.6); D.line(z.g, n[0] + n[2] - 20, n[1] + 18, n[0] + n[2] - 8, n[1] + 6, z.col.red, 2.6); }
    });
    (f.go || []).forEach(([a, b, label, col, dash, lift]) => {
      const p = N(a), q = N(b);
      FDZ.link(z, { ...p, y: p.y + (lift || 0) }, { ...q, y: q.y + (lift || 0) }, label, { col: col || 'accent', dash: dash ? [6, 5] : undefined, w: 2.4 });
    });
  }
  function list(z, x, y, w, title, items, o = {}) {
    const c = z.col, h = o.h || 19, rows = o.rows || Math.max(1, items.length), H = 28 + rows * h;
    MLZ.rr(z.g, x, y, w, H, 9, { fill: c.surf, stroke: o.on ? FDZ.col(z, o.col || 'cv') : c.line, w: o.on ? 2.2 : 1.2 });
    D.text(z.g, title, x + 9, y + 18, { s: MLZ.fit(z.g, title, w - 16, 12, { b: true }), b: true, c: c.ink });
    const shown = items.length > rows ? items.slice(items.length - rows) : items;
    shown.forEach((it, i) => {
      const [t, col, lit] = Array.isArray(it) ? it : [it];
      const yy = y + 26 + i * h;
      if (col) MLZ.rr(z.g, x + 5, yy, w - 10, h - 3, 4, { fill: FDZ.tint(z, col, lit ? 0.42 : 0.18), stroke: lit ? FDZ.col(z, col) : 'transparent', w: 1.4 });
      D.text(z.g, t, x + 10, yy + (h - 3) / 2 + 1, { bl: 'middle', s: MLZ.fit(z.g, t, w - 20, 11.5, { b: !!lit }), b: !!lit, c: c.ink });
    });
    return H;
  }
  const words = (s, max, name) => {
    const v = String(s).trim().split(/[\s,]+/).filter(Boolean);
    if (!v.length) throw new Error(`Type at least one word for ${name}.`);
    if (v.length > max) throw new Error(`Type at most ${max} words for ${name}, so that the picture stays readable.`);
    if (v.some(t => t.length > 12)) throw new Error('Keep each word at 12 letters or fewer.');
    return v;
  };
  const rand = seed => { let s = seed; return () => { s = (s * 1103515245 + 12345) % 2147483648; return s / 2147483648; }; };
  const n = v => Math.round(v).toLocaleString('en-US');
  return { flow, list, words, rand, n };
})();

/* =====================================================================================================
   8.1  Four ways to make a short name
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const STEP = { 1: 7, 2: 37, 3: 387 }, pad = (n, l) => String(n).padStart(l, '0');
  CW.trace('sdianame', {
    title: 'Four ways to make a short name',
    sub: 'Type a few long addresses as single words. Each one gets a short code made only of digits, so that you can check everything by hand. Choose how the code is made and how long it is.',
    ask: 'How does a new thing get a short name that nobody else has, without a long search?',
    rule: 'TWO THINGS MAY NEVER SHARE ONE NAME',
    take: f => { const l = f[f.length - 1]; return `${l.lines.length} codes were given out with ${l.looks} looks into the table. ${l.m === 'count' ? 'The counter never collided, and a stranger could guess the next code.' : l.m === 'mix' ? 'The mixed counter never collided either, and the codes no longer show their order.' : l.hits ? `The codes collided ${l.hits} time${l.hits > 1 ? 's' : ''}, and every collision costs another look.` : 'There was no collision this time. With a fuller table there will be.'}`; },
    W: 660, H: 350,
    params: [
      { k: 'm', label: 'How the code is made', type: 'select', v: 'random', opts: [['count', 'Counter'], ['random', 'Dice'], ['hash', 'Hash of the address'], ['mix', 'Mixed counter']] },
      { k: 'l', label: 'Digits in a code', min: 1, max: 3, v: 1 },
      { k: 'u', label: 'Long addresses', type: 'text', v: 'cats dogs maps news jobs cats' }
    ],
    tips: [
      { t: 'Dice with one digit. Only ten names exist, and they soon collide.', set: { m: 'random', l: 1, u: 'cats dogs maps news jobs cats' }, play: true },
      { t: 'The hash gives the same address the same code, and two different ones sometimes too.', set: { m: 'hash', l: 1, u: 'cats dogs maps news jobs cats' }, play: true },
      { t: 'The mixed counter: no collision and no visible order.', set: { m: 'mix', l: 2, u: 'cats dogs maps news jobs cats' }, play: true },
      { t: 'The plain counter, and what a stranger learns from it.', set: { m: 'count', l: 2, u: 'cats dogs maps news jobs cats' }, play: true }
    ],
    code: {
      python: `def shorten(address):
    while True:
@make         code = make_code(address)
@look         owner = table.get(code)
@free         if owner is None:
@save             table[code] = address
@save             return code
@same         if owner == address and by_hash:
@same             return code          # known already
@again         # taken by somebody else: try again`
    },
    frames(p) {
      const u = SDIA.words(p.u, 8, 'the addresses'), N = 10 ** p.l, a = STEP[p.l], rnd = SDIA.rand(9);
      if (u.length > N) throw new Error('There are fewer codes than addresses.');
      const fr = [], t = new Map(), lines = []; let looks = 0, hits = 0, n = 0;
      const add = o => fr.push({ m: p.m, N, looks, hits, lines: lines.slice(), used: new Set(t.keys()), ...o });
      const what = { count: 'We count: 1, 2, 3 and so on.', random: 'We throw dice for each code.', hash: 'We calculate the code from the letters of the address.', mix: `We count, and then we mix: number × ${a}, and keep the last ${p.l} digit${p.l > 1 ? 's' : ''}.` }[p.m];
      add({ say: `With ${p.l} digit${p.l > 1 ? 's' : ''} there are ${N} possible codes. ${what}`, calc: p.l > 1 ? Array(p.l).fill(10).join(' × ') + ` = ${N} codes` : '10 codes', line: [] });
      u.forEach(w => {
        let h = 7; for (const c of w) h = (h * 31 + c.charCodeAt(0)) % 100003;
        let code, extra = 0;
        for (let go = 0; go < 60; go++) {
          let how;
          if (p.m === 'count') { n++; code = pad(n % N, p.l); how = `next number: ${code}`; }
          else if (p.m === 'mix') { n++; code = pad(n * a % N, p.l); how = `${n} × ${a} = ${n * a}, so ${code}`; }
          else if (p.m === 'random') { code = pad(Math.floor(rnd() * N), p.l); how = `dice say ${code}`; }
          else { code = pad((h + extra) % N, p.l); how = `hash(${w}${extra ? ' + ' + extra : ''}) gives ${code}`; }
          looks++;
          const owner = t.get(code);
          if (owner === undefined) {
            t.set(code, w); lines.push([`${code}  →  ${w}`, 'green']);
            add({ now: code, w, good: true, say: `The address ${w} gets the code ${code}. Nobody has it yet, so it is saved.`, calc: how + ' ✓', line: ['make', 'look', 'free', 'save'] });
            break;
          }
          if (p.m === 'hash' && owner === w) {
            add({ now: code, w, good: true, say: `The address ${w} is known already, and its code is ${code}. Nothing new is saved. Two people who shorten the same address share one link.`, calc: how + ', known', line: ['make', 'look', 'same'] });
            break;
          }
          hits++; extra++;
          add({ now: code, w, bad: true, say: `The code ${code} belongs to ${owner} already. If we saved it anyway, the old link would lead to the wrong place. So we try again.`, calc: how + ', taken ✗', line: ['make', 'look', 'again'] });
        }
      });
      const last = [...t.keys()].pop();
      if (p.m === 'count') add({ now: last, say: `A stranger sees the code ${last} and tries the numbers below and above it. He finds every link of everybody, and he knows how many there are.`, calc: 'the order is visible', line: [] });
      else if (p.m === 'mix') add({ now: last, say: 'The numbers behind the codes are still 1, 2, 3, and so no two codes can be equal. A visitor sees no order in them.', calc: 'unique, order hidden', line: [] });
      else add({ now: last, say: `${t.size} of ${N} codes are used now, so the next code is taken with a chance of ${Math.round(t.size / N * 100)} percent.`, calc: `${t.size} ÷ ${N} = ${Math.round(t.size / N * 100)} %`, line: [] });
      return fr;
    },
    paint(z, f) {
      const c = z.col, big = f.N > 100, cols = f.N === 10 ? 5 : 10, rows = Math.min(10, f.N / cols), s = f.N === 10 ? 58 : 32, x0 = 20, y0 = 46;
      D.text(z.g, big ? '1,000 codes, each cell stands for ten of them' : `All ${f.N} codes that exist`, x0, 30, { s: 12.5, b: true, c: c.ink });
      for (let i = 0; i < rows * cols; i++) {
        const x = x0 + (i % cols) * s, y = y0 + Math.floor(i / cols) * (f.N === 10 ? 58 : 28), h = f.N === 10 ? 52 : 25;
        const l = big ? 3 : String(f.N).length - 1, keys = big ? Array.from({ length: 10 }, (_, j) => pad(i * 10 + j, l)) : [pad(i, l)];
        const used = keys.some(q => f.used.has(q)), now = keys.includes(f.now);
        MLZ.rr(z.g, x, y, s - 4, h, 5, { fill: now ? FDZ.tint(z, f.bad ? 'red' : 'green', 0.5) : used ? FDZ.tint(z, 'accent', 0.35) : c.surf, stroke: now ? FDZ.col(z, f.bad ? 'red' : 'green') : c.line, w: now ? 2.4 : 1 });
        D.text(z.g, big ? pad(i, 2) + 'x' : keys[0], x + (s - 4) / 2, y + h / 2 + 1, { a: 'center', bl: 'middle', s: f.N === 10 ? 17 : 10.5, b: used || now, c: c.ink });
      }
      SDIA.list(z, 372, 20, 270, 'The table: code and address', f.lines, { rows: 8, h: 22 });
      MLZ.rr(z.g, 372, 236, 270, 74, 9, { fill: c.surf, stroke: c.line, w: 1.2 });
      D.text(z.g, `looks into the table: ${f.looks}`, 384, 260, { s: 12.5, c: c.ink });
      D.text(z.g, `collisions: ${f.hits}`, 384, 278, { s: 12.5, b: f.hits > 0, c: f.hits ? c.red : c.ink });
      D.text(z.g, `used: ${f.used.size} of ${f.N}`, 384, 296, { s: 12.5, c: c.ink });
    }
  });
})();

/* =====================================================================================================
   8.1  301 or 302: who remembers the way
   ===================================================================================================== */
(() => {
  const nodes = { app: [262, 60, 150, 74, 'Our server'], old: [500, 24, 146, 62, 'Old page'], neu: [500, 128, 146, 62, 'New page'] };
  CW.trace('sdiaredir', {
    title: 'Permanent or temporary: who remembers the way',
    sub: 'People click the same short link, one after the other. Type their names. After some clicks the owner points the link to a new page. Choose which answer our server gives.',
    ask: 'You moved house. Is it better if the post remembers your new address, or if it asks you each time?',
    rule: '301: THE BROWSER REMEMBERS.  302: IT ASKS EACH TIME',
    take: f => { const l = f[f.length - 1]; return `Our server saw ${l.seen} of ${l.all} clicks, and ${l.wrong === 0 ? 'nobody was sent to the old page after the change' : `${l.wrong} click${l.wrong > 1 ? 's' : ''} ended on the old page after the change`}.`; },
    W: 660, H: 356,
    params: [
      { k: 's', label: 'Answer of our server', type: 'select', v: '301', opts: [['301', '301, permanent'], ['302', '302, temporary'], ['302c', '302 with max-age for 2 clicks']] },
      { k: 'v', label: 'Who clicks, in order', type: 'text', v: 'asha ben asha asha carl ben asha' },
      { k: 'c', label: 'The page moves after click', min: 0, max: 8, v: 3 }
    ],
    tips: [
      { t: 'A permanent answer. The server is quiet, and two people are lost after the change.', set: { s: '301', v: 'asha ben asha asha carl ben asha', c: 3 }, play: true },
      { t: 'A temporary answer. Every click is seen and right.', set: { s: '302', v: 'asha ben asha asha carl ben asha', c: 3 }, play: true },
      { t: 'The way between: the browser may remember for a short time only.', set: { s: '302c', v: 'asha ben asha asha carl ben asha', c: 3 }, play: true }
    ],
    code: {
      python: `def click(browser, link):              # in the browser
@mem     if link in browser.memory and not expired:
@mem         return go(browser.memory[link])
@ask     status, target = ask_server(link)
@keep     if may_be_kept(status, headers):
@keep         browser.memory[link] = target
@go     return go(target)`
    },
    frames(p) {
      const v = SDIA.words(p.v, 9, 'the visitors').map(w => w.toLowerCase()), fr = [], mem = {}; let seen = 0, wrong = 0;
      const show = () => Object.entries(mem).map(([w, m]) => [`${w}: ${m.t} page`, m.t === 'old' ? 'orange' : 'green']);
      const add = o => fr.push({ all: v.length, seen, wrong, mem: show(), ...o });
      add({ i: 0, who: v[0], say: 'The short link leads to the old page at first. No browser knows the link yet.', calc: 'clicks seen: 0', line: [] });
      const moved = i => i > p.c;
      v.forEach((w, j) => {
        const i = j + 1, t = moved(i) ? 'new' : 'old';
        if (i === p.c + 1 && p.c > 0) add({ i, who: w, moved: true, say: 'The owner of the link changes the target in our table. From now on our server sends everybody to the new page.', calc: 'target = new page', line: [] });
        const m = mem[w], ok = m && (p.s === '301' || (p.s === '302c' && i - m.at <= 2));
        if (ok) {
          const bad = m.t !== t; if (bad) wrong++;
          add({ i, who: w, moved: moved(i), local: m.t, bad, say: `${w} clicks. The browser remembers the ${m.t} page and goes there directly. Our server hears nothing of it${bad ? ', and this is the wrong page by now' : ''}.`, calc: `click ${i}: not seen${bad ? ', wrong ✗' : ''}`, line: 'mem' });
        } else {
          seen++;
          if (p.s !== '302') mem[w] = { t, at: i };
          add({ i, who: w, moved: moved(i), asked: true, t, say: `${w} clicks. The browser ${m ? 'has an entry that is too old, so it ' : ''}asks our server and is sent to the ${t} page.${p.s === '301' ? ' It keeps this answer for good.' : p.s === '302c' ? ' It keeps this answer for the next two clicks.' : ' It does not keep the answer.'}`, calc: `click ${i}: seen (${seen})`, line: p.s === '302' ? ['ask', 'go'] : ['ask', 'keep', 'go'] });
        }
      });
      add({ i: v.length, who: v[v.length - 1], moved: moved(v.length), fin: true, say: `The statistics of the owner show ${seen} clicks, and there were ${v.length}. After the change ${wrong} went to the old page.`, calc: [`seen ${seen} of ${v.length}`, `wrong page: ${wrong}`], line: [] });
      return fr;
    },
    paint(z, f, fr, k) {
      const go = [];
      const N = { me: [14, 60, 150, 74, `Browser of ${f.who}`], ...nodes };
      if (f.asked) { go.push(['me', 'app', 'where', 'accent', false, -16]); go.push(['app', 'me', String(z.p.s).slice(0, 3), 'green', false, 16]); }
      const tgt = f.local || f.t;
      SDIA.flow(z, N, { go, on: f.asked ? ['me', 'app'] : f.local ? ['me'] : [], body: { me: f.i ? `click number ${f.i}` : '', app: `clicks seen: ${f.seen}|link points to: ${f.moved ? 'new' : 'old'}`, old: f.moved ? 'nobody should|come here now' : 'the target now', neu: f.moved ? 'the target now' : 'not in use yet' }, col: tgt ? { [tgt === 'old' ? 'old' : 'neu']: f.bad ? 'red' : 'green' } : {} }, k);
      if (tgt) FDZ.pill(z, 510, tgt === 'old' ? 92 : 196, `${f.who} is here`, f.bad ? 'red' : 'green');
      SDIA.list(z, 14, 186, 300, 'What the browsers remember', f.mem.length ? f.mem : ['nothing'], { rows: 5, h: 21 });
      SDIA.list(z, 332, 226, 314, 'After the last click so far', [`clicks: ${f.i}, seen by us: ${f.seen}`, [`on the wrong page: ${f.wrong}`, f.wrong ? 'red' : 'green']], { rows: 2, h: 22 });
      if (f.fin) FDZ.banner(z, f.wrong ? `${f.wrong} on the wrong page` : `${f.seen} of ${f.all} clicks seen, nobody lost`, !f.wrong);
    }
  });
})();

/* =====================================================================================================
   8.1  Grow the shortener, then break it
   ===================================================================================================== */
(() => {
  const APP = 3000, DB = 20000, CACHE = 100000;
  const nodes = { user: [14, 116, 112, 70, 'Visitors'], app: [186, 116, 136, 70, 'App servers'], cache: [398, 30, 130, 70, 'Cache'], db: [398, 200, 130, 70, 'Database'] };
  CW.trace('sdiagrow', {
    title: 'Grow the shortener, then break it',
    sub: 'Set the reads per second and what you want to build. In this course one app server carries 3,000 requests per second, one database 20,000 and one cache 100,000. Then choose what goes wrong.',
    ask: 'Your little shop runs well. What breaks first when a hundred times as many people come?',
    rule: 'LOOK FOR THE BOX THAT IS ABOVE 100 PERCENT',
    take: f => { const l = f[f.length - 1]; return l.ok ? 'Every box stays below its limit, also after the accident you chose. Now raise the reads until one of them does not.' : `The weakest box is the ${l.worst}. More of the other boxes would not help it.`; },
    W: 660, H: 372,
    params: [
      { k: 'r', label: 'Reads per second', min: 100, max: 200000, v: 19300 },
      { k: 'n', label: 'App servers', min: 1, max: 80, v: 8 },
      { k: 'c', label: 'Build a cache', type: 'check', v: true },
      { k: 'h', label: 'Reads the cache answers (percent)', min: 0, max: 100, v: 90 },
      { k: 'x', label: 'Then this happens', type: 'select', v: 'empty', opts: [['none', 'Nothing'], ['empty', 'The cache restarts empty'], ['app', 'Two app servers die'], ['bad', 'A robot asks for codes that do not exist'], ['star', 'One link gets all the reads']] }
    ],
    tips: [
      { t: 'Our estimate for the busy hour. The cache restarts empty, and the database holds, but only just.', set: { r: 19300, n: 8, c: true, h: 90, x: 'empty' }, play: true },
      { t: 'Three times as many reads. Now the empty cache takes the database down.', set: { r: 60000, n: 24, c: true, h: 90, x: 'empty' }, play: true },
      { t: 'No cache, and a normal day with 40,000 reads.', set: { r: 40000, n: 20, c: false, h: 0, x: 'none' }, play: true },
      { t: 'A robot guesses codes. The cache knows none of them.', set: { r: 30000, n: 24, c: true, h: 95, x: 'bad' }, play: true }
    ],
    code: {
      python: `def redirect(code):                    # runs on every app server
@cache     target = cache.get(code)
@hit     if target: return 302, target
@db     target = database.find(code)       # a miss
@none     if target is None: return 404
@fill     cache.set(code, target)
@fill     return 302, target`
    },
    frames(p) {
      const fr = [], N = SDIA.n, pc = v => Math.round(v * 100) + ' %';
      const miss = p.c ? 1 - p.h / 100 : 1; let n = p.n;
      const calc = (toDb, r = p.r) => ({ app: r / (n * APP), db: toDb / DB, cache: p.c ? r / CACHE : 0, toDb, r });
      const worst = l => { const e = [['app servers', l.app], ['cache', l.cache], ['database', l.db]].sort((a, b) => b[1] - a[1])[0]; return e; };
      const add = (l, o) => { const w = worst(l); fr.push({ l, n, ok: w[1] <= 1, worst: w[0], c: p.c, ...o }); };
      const l1 = { app: p.r / APP, db: p.r / DB, cache: 0, toDb: p.r, r: p.r }; const w1 = worst(l1);
      fr.push({ l: l1, n: 1, hide: ['cache'], ok: w1[1] <= 1, worst: w1[0], say: `We begin with one app server and one database. ${N(p.r)} reads per second are ${pc(l1.app)} of what one app server can do.`, calc: `${N(p.r)} ÷ 3,000 = ${pc(l1.app)}`, line: 'db' });
      const l2 = { ...l1, app: p.r / (n * APP) }; const w2 = worst(l2);
      fr.push({ l: l2, n, hide: ['cache'], ok: w2[1] <= 1, worst: w2[0], say: `We take ${n} app server${n > 1 ? 's' : ''}. They keep nothing in memory, so we can add as many as we like. Every read still goes to the database, which is at ${pc(l2.db)}.`, calc: `${N(p.r)} ÷ 20,000 = ${pc(l2.db)}`, line: 'db' });
      const l3 = calc(p.r * miss);
      if (p.c) add(l3, { say: `We put a cache in between, and it answers ${p.h} percent of the reads. The database gets only the other ${N(l3.toDb)} per second.`, calc: `${N(p.r)} × ${SDZ.r(miss, 2)} = ${N(l3.toDb)}`, line: ['cache', 'hit', 'db', 'fill'] });
      else add(l3, { hide: ['cache'], say: 'We decided against a cache, so nothing changes. This is right as long as the database has room.', calc: 'no cache', line: 'db' });
      const hide = p.c ? [] : ['cache'];
      if (p.x === 'empty') {
        if (!p.c) add(l3, { hide, say: 'There is no cache that could restart. Fewer parts mean fewer accidents.', calc: 'nothing happens', line: [] });
        else { const l = calc(p.r); add(l, { cold: true, say: `The cache restarts and is empty. For some seconds every read goes on to the database: ${N(p.r)} per second, ${pc(l.db)} of its limit.`, calc: `${N(p.r)} ÷ 20,000 = ${pc(l.db)}${l.db > 1 ? ' ✗' : ' ✓'}`, line: ['cache', 'db', 'fill'] }); }
      } else if (p.x === 'app') {
        n = Math.max(0, p.n - 2);
        if (!n) { const l = { ...l3, app: 9.99, db: 0, cache: 0, toDb: 0 }; fr.push({ l, n: 0, hide, dead: ['app'], ok: false, worst: 'app servers', c: p.c, say: 'All app servers are gone, and nobody gets an answer. We needed more than two.', calc: '0 servers ✗', line: [] }); }
        else { const l = calc(p.r * miss); add(l, { hide, say: `Two app servers die. The ${n} others share the work and are at ${pc(l.app)}.`, calc: `${N(p.r)} ÷ (${n} × 3,000) = ${pc(l.app)}${l.app > 1 ? ' ✗' : ' ✓'}`, line: [] }); }
      } else if (p.x === 'bad') {
        const extra = p.r, l = calc(p.r * miss + extra, p.r + extra); add(l, { hide, robot: true, say: `A robot sends as many reads again, all for codes that do not exist. The cache never knows them, so all ${N(extra)} go to the database.`, calc: `${N(l3.toDb)} + ${N(extra)} = ${N(l.toDb)}${l.db > 1 ? ' ✗' : ''}`, line: ['cache', 'db', 'none'] });
        if (p.c) { const l5 = calc(p.r * miss, p.r + extra); add(l5, { hide, robot: true, say: 'We store the answer "does not exist" in the cache too, for a short time, and slow the robot down at the door. The database is calm again.', calc: `back to ${N(l5.toDb)}`, line: ['cache', 'none'] }); }
      } else if (p.x === 'star') {
        const l = calc(p.c ? 1 : p.r); add(l, { hide, say: p.c ? `All reads ask for the same link. The database sees almost nothing, because one copy in the cache answers them all. The one machine that holds this copy is at ${pc(l.cache)}.` : 'All reads ask for the same link. Without a cache the database finds the same row again and again.', calc: p.c ? `${N(p.r)} ÷ 100,000 = ${pc(l.cache)}` : `database at ${pc(l.db)}`, line: ['cache', 'hit'] });
      }
      const e = fr[fr.length - 1];
      fr.push({ ...e, fin: true, say: e.ok ? 'All boxes are below 100 percent. The design holds.' : `The ${e.worst} cannot carry the load. Requests wait, then time out, and people see an error.`, calc: e.ok ? 'design holds ✓' : `${e.worst} too weak ✗`, line: [] });
      return fr;
    },
    paint(z, f, fr, k) {
      const N = SDIA.n, l = f.l, pc = v => Math.round(Math.min(9.99, v) * 100) + ' %', over = v => v > 1 ? 'red' : v > 0.8 ? 'orange' : 'green';
      SDIA.flow(z, nodes, { hide: f.hide, dead: f.dead, col: { app: over(l.app), db: over(l.db), cache: over(l.cache) }, body: { user: `${N(l.r)} reads/s${f.robot ? '|half: a robot' : ''}`, app: `${f.n} of them|limit ${N(f.n * APP)}/s`, cache: f.cold ? 'empty|answers nothing' : `answers ${N(Math.max(0, l.r - l.toDb))}/s`, db: `gets ${N(l.toDb)}/s|limit 20,000/s` },
        go: [['user', 'app', '', 'accent'], ...((f.hide || []).includes('cache') ? [] : [['app', 'cache', '', 'accent']]), ['app', 'db', '', over(l.db)]] }, k);
      [['app servers', l.app, 128], ['cache', l.cache, 30], ['database', l.db, 226]].forEach(([t, v], i) => {
        if (t === 'cache' && (f.hide || []).includes('cache')) return;
        const x = 546, y = { 'app servers': 122, cache: 40, database: 210 }[t];
        D.text(z.g, t, x, y, { s: 11, b: true, c: z.col.ink });
        SDZ.bar(z, x, y + 7, 100, 20, v, { col: over(v), label: pc(v) });
      });
      if (f.fin) FDZ.banner(z, f.ok ? 'The design holds' : `Too weak: ${f.worst}`, f.ok);
    }
  });
  const { D } = MLZ;
})();
