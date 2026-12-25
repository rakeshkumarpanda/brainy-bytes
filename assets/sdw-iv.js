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

/* =====================================================================================================
   8.2  Write it into every inbox, or collect it when somebody looks
   ===================================================================================================== */
(() => {
  const R = ['ben', 'carl', 'dev', 'eva', 'fay', 'gus'], F = { asha: ['ben', 'carl'], star: R };
  CW.trace('sdiafan', {
    title: 'Deliver the news, or let people collect it',
    sub: 'Asha has 2 followers and Star has 6. Type what happens, in order: asha and star write a post, read means that Ben opens his feed. Choose who does the work.',
    ask: 'Is it better to carry a letter to every house, or to hang one letter on the board and let people come?',
    rule: 'WORK WHEN WRITING, OR WORK WHEN READING',
    take: f => { const l = f[f.length - 1]; return `Writes: ${l.w}, looks: ${l.r}, for ${l.posts} posts and ${l.reads} time${l.reads === 1 ? '' : 's'} reading. ${l.m === 'push' ? 'Delivering makes reading cheap and a famous author expensive.' : l.m === 'pull' ? 'Collecting makes writing cheap and every reading expensive.' : 'The mix delivers for normal people and collects only from the few famous ones.'}`; },
    W: 660, H: 356,
    params: [
      { k: 'm', label: 'Who does the work', type: 'select', v: 'push', opts: [['push', 'Deliver when somebody writes'], ['pull', 'Collect when somebody reads'], ['mix', 'Deliver, but collect from Star']] },
      { k: 'e', label: 'What happens', type: 'text', v: 'asha star read asha read read' }
    ],
    tips: [
      { t: 'Deliver. The post of Star costs six writes, and each reading is one look.', set: { m: 'push', e: 'asha star read asha read read' }, play: true },
      { t: 'Collect. A post costs one write, and Ben pays at every reading.', set: { m: 'pull', e: 'asha star read asha read read' }, play: true },
      { t: 'The mix of both.', set: { m: 'mix', e: 'asha star read asha read read' }, play: true },
      { t: 'Star writes a lot and nobody looks. Delivering was for nothing.', set: { m: 'push', e: 'star star star star asha read' }, play: true }
    ],
    code: {
      python: `def write(author, post):
@own     posts_of[author].append(post)
@push     if deliver_for(author):
@push         for f in followers[author]:
@push             feed_of[f].append(post)

def read(user):
@look     news = list(feed_of[user])
@pull     for a in following[user]:
@pull         if not deliver_for(a):
@pull             news += posts_of[a][-20:]
@sort     return newest_first(news)[:20]`
    },
    frames(p) {
      const ev = SDIA.words(p.e, 9, 'what happens').map(x => x.toLowerCase());
      if (ev.some(x => !['asha', 'star', 'read'].includes(x))) throw new Error('Use only the words asha, star and read.');
      const own = { asha: [], star: [] }, box = Object.fromEntries(R.map(r => [r, []])), fr = []; let w = 0, r = 0, n = 0, reads = 0;
      const push = a => p.m === 'push' || (p.m === 'mix' && a === 'asha');
      const add = o => fr.push({ m: p.m, w, r, posts: n, reads, own: { asha: own.asha.slice(), star: own.star.slice() }, box: Object.fromEntries(R.map(q => [q, box[q].slice()])), ...o });
      add({ say: 'Ben and Carl follow Asha. All six readers follow Star. Nobody has written anything yet.', calc: 'writes 0, looks 0', line: [] });
      ev.forEach(x => {
        if (x !== 'read') {
          n++; const id = (x === 'asha' ? 'A' : 'S') + n; own[x].push(id); w++;
          const d = push(x);
          if (d) { F[x].forEach(q => box[q].push(id)); w += F[x].length; }
          add({ lit: d ? F[x] : [], who: x, id, say: d ? `${x === 'asha' ? 'Asha' : 'Star'} writes post ${id}. We save it once and put it into the ${F[x].length} feeds of the followers.` : `${x === 'asha' ? 'Asha' : 'Star'} writes post ${id}. We save it in one place only. The followers will have to come and look.`, calc: d ? `1 + ${F[x].length} writes, sum ${w}` : `1 write, sum ${w}`, line: d ? ['own', 'push'] : ['own'] });
        } else {
          reads++; const pulled = ['asha', 'star'].filter(a => !push(a)); let l = 0; if (p.m !== 'pull') l++; l += pulled.length; r += l;
          const got = box.ben.concat(...pulled.map(a => own[a])).sort((a, b) => +b.slice(1) - +a.slice(1));
          add({ rd: true, pulled, got, say: `Ben opens his feed. ${p.m === 'push' ? 'Everything lies in his own feed already, so one look is enough.' : p.m === 'pull' ? 'We look at the posts of both people he follows and sort them.' : 'We look into his feed, and also at the posts of Star.'} He sees ${got.length ? got.join(', ') : 'nothing'}.`, calc: `${l} look${l > 1 ? 's' : ''}, sum ${r}`, line: p.m === 'push' ? ['look', 'sort'] : ['look', 'pull', 'sort'] });
        }
      });
      add({ fin: true, say: `${n} post${n === 1 ? '' : 's'} and ${reads} reading${reads === 1 ? '' : 's'} are done.`, calc: [`writes ${w}`, `looks ${r}`], line: [] });
      return fr;
    },
    paint(z, f) {
      const pos = { asha: 20, star: 108 };
      ['asha', 'star'].forEach(a => SDIA.list(z, 14, pos[a], 150, `Posts of ${a === 'asha' ? 'Asha' : 'Star'}`, [[f.own[a].slice(-5).join('  ') || 'none', f.who === a || (f.pulled || []).includes(a) ? 'accent' : null, true]], { rows: 1, h: 30, on: f.who === a || (f.pulled || []).includes(a) }));
      R.forEach((q, i) => {
        const x = 236 + (i % 3) * 140, y = 20 + Math.floor(i / 3) * 88, lit = (f.lit || []).includes(q) || (f.rd && q === 'ben' && f.m !== 'pull');
        SDIA.list(z, x, y, 130, `Feed of ${q[0].toUpperCase() + q.slice(1)}`, [[f.box[q].slice(-5).join('  ') || (f.m === 'pull' ? 'not stored' : 'empty'), lit ? 'green' : null, true]], { rows: 1, h: 30, on: lit, col: 'green' });
      });
      if (f.lit && f.lit.length) FDZ.link(z, { x: 14, y: pos[f.who], w: 150, h: 58 }, { x: 236, y: pos[f.who], w: 130, h: 58 }, `${f.lit.length} writes`, { col: 'green', w: 2.4 });
      SDIA.list(z, 236, 206, 410, 'What Ben sees, newest first', [[f.rd ? f.got.join('  ') || 'nothing' : 'he is not looking now', f.rd ? 'accent' : null, true]], { rows: 1, h: 30, on: f.rd });
      SDIA.list(z, 14, 206, 206, 'Work so far', [`writes: ${f.w}`, `looks: ${f.r}`], { rows: 2, h: 20 });
      if (f.fin) FDZ.banner(z, `${f.w} writes, ${f.r} looks`, true);
    }
  });
})();

/* =====================================================================================================
   8.2  Three famous posts and a queue of deliveries
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdiaburst', {
    title: 'How late is the post, and who waits behind it',
    sub: 'Several people write at the same moment. Type how many followers each has. The delivery workers put a fixed number of entries per second into the feeds, one post after the other. Authors above the limit are not delivered but collected.',
    ask: 'One person sends a million letters. When does your birthday card get out of the post office?',
    rule: 'WAITING TIME = ENTRIES IN FRONT OF YOU ÷ ENTRIES PER SECOND',
    take: f => { const l = f[f.length - 1]; return l.max > 5 ? `The slowest post reached its last follower after ${SDZ.dur(l.max)}. Set the limit below the largest author and look again.` : 'Every post arrives within five seconds. The famous authors cost a little more at each reading instead.'; },
    W: 660, H: 340,
    params: [
      { k: 'a', label: 'Followers of the authors, in order', type: 'text', v: '300 30000000 150 2000 90000' },
      { k: 'w', label: 'Entries per second, in thousands', min: 50, max: 2000, step: 50, v: 300 },
      { k: 'l', label: 'Collect above (thousand followers, 0 = always deliver)', min: 0, max: 1000, step: 10, v: 0 }
    ],
    tips: [
      { t: 'Everything is delivered. A person with 150 followers waits behind a star.', set: { a: '300 30000000 150 2000 90000', w: 300, l: 0 }, play: true },
      { t: 'More workers. It gets better, and it stays bad.', set: { a: '300 30000000 150 2000 90000', w: 2000, l: 0 }, play: true },
      { t: 'Above 100,000 followers we collect. Everybody else is served at once.', set: { a: '300 30000000 150 2000 90000', w: 300, l: 100 }, play: true }
    ],
    code: {
      python: `def after_post(author, post):
@check     if followers(author) > LIMIT:
@pull         return              # readers will collect it
@push     for part in chunks(followers(author), 1000):
@push         queue.put(part, post)

def worker():
@work     part, post = queue.get()
@work     add_to_feeds(part, post)`
    },
    frames(p) {
      const v = String(p.a).split(/[\s,]+/).filter(Boolean).map(Number);
      if (!v.length || v.length > 6 || v.some(n => !Number.isInteger(n) || n < 1 || n > 2e8)) throw new Error('Type 1 to 6 whole numbers from 1 to 200000000.');
      const rate = p.w * 1000, lim = p.l * 1000, fr = [], done = []; let t = 0, max = 0;
      const add = o => fr.push({ v, done: done.slice(), t, max, rate, ...o });
      add({ say: `${v.length} people write at the same moment. The workers can put ${SDIA.n(rate)} entries per second into the feeds.`, calc: `${SDIA.n(rate)} entries/s`, line: [] });
      v.forEach((n, i) => {
        if (lim && n > lim) { done.push({ n, pull: true }); add({ i, say: `Author ${i + 1} has ${SDIA.n(n)} followers, more than our limit. We deliver nothing. Readers find the post when they open their feed.`, calc: `${SDZ.num(n)} > ${SDZ.num(lim)}, collect`, line: ['check', 'pull'] }); return; }
        const a = t, d = n / rate; t += d; max = Math.max(max, t); done.push({ n, a, b: t });
        add({ i, say: `Author ${i + 1} has ${SDIA.n(n)} followers. ${a >= 0.05 ? `The post waits ${SDZ.dur(a)} for those in front of it.` : 'Nobody is in front.'} Its last follower gets it after ${t < 0.05 ? 'less than 0.1 s' : SDZ.dur(t)}.`, calc: `${SDZ.num(n)} ÷ ${SDZ.num(rate)} = ${d < 0.05 ? 'under 0.1 s' : SDZ.dur(d)}`, line: ['check', 'push', 'work'] });
      });
      add({ fin: true, say: max > 5 ? `The last delivery ends after ${SDZ.dur(max)}. We wanted 5 seconds.` : 'All deliveries end within 5 seconds.', calc: `slowest: ${max < 0.05 ? 'under 0.1 s' : SDZ.dur(max)}${max > 5 ? ' ✗' : ' ✓'}`, line: [] });
      return fr;
    },
    paint(z, f) {
      const c = z.col, T = Math.max(5, f.max) * 1.02, x0 = 170, x1 = 560, X = t => x0 + (x1 - x0) * t / T;
      D.text(z.g, 'followers', 14, 26, { s: 11.5, b: true, c: c.ink2 }); D.text(z.g, 'seconds after the post, waiting and delivering', x0, 26, { s: 11.5, b: true, c: c.ink2 });
      const x5 = X(5); D.line(z.g, x5, 34, x5, 40 + f.v.length * 36, FDZ.col(z, 'accent'), 1.6, [5, 4]);
      D.text(z.g, 'our wish: 5 s', Math.min(x5 + 4, 570), 40 + f.v.length * 36 + 12, { s: 11, b: true, c: FDZ.col(z, 'accent') });
      f.v.forEach((n, i) => {
        const y = 40 + i * 36, d = f.done[i], on = f.i === i;
        MLZ.rr(z.g, 10, y, 146, 28, 7, { fill: on ? FDZ.tint(z, 'accent', 0.25) : c.surf, stroke: on ? FDZ.col(z, 'accent') : c.line, w: on ? 2.2 : 1 });
        D.text(z.g, `${i + 1}:  ${SDIA.n(n)}`, 20, y + 15, { bl: 'middle', s: 12.5, b: on, c: c.ink });
        if (!d) return;
        if (d.pull) { FDZ.pill(z, x0, y + 4, 'collected when somebody reads', 'purple'); return; }
        MLZ.rr(z.g, x0, y + 4, Math.max(0.5, X(d.a) - x0), 20, 3, { fill: FDZ.tint(z, 'orange', 0.25), stroke: 'transparent', w: 0 });
        MLZ.rr(z.g, X(d.a), y + 4, Math.max(4, X(d.b) - X(d.a)), 20, 3, { fill: FDZ.col(z, d.b > 5 ? 'red' : 'green') });
        if (d.b < 0.5) MLZ.rr(z.g, X(d.b) + 6, y + 5, 46, 18, 4, { fill: c.surf });
        D.text(z.g, d.b < 0.05 ? '< 0.1 s' : SDZ.dur(d.b), Math.min(X(d.b) + 8, 580), y + 15, { bl: 'middle', s: 12, b: true, c: c.ink });
      });
      if (f.fin) FDZ.banner(z, f.max > 5 ? `Too late: ${SDZ.dur(f.max)}` : 'Everybody is served in time', f.max <= 5);
    }
  });
})();

/* =====================================================================================================
   8.2  Merge three sorted lists into one page
   ===================================================================================================== */
(() => {
  CW.trace('sdiamerge', {
    title: 'One page out of three sorted lists',
    sub: 'Each list holds the times of posts, the newest first: the stored feed of Ben and the posts of two stars. Choose how many posts fit on a page. The page ends with a bookmark for the next one.',
    ask: 'Three piles of letters, each sorted by date. How do you find the five newest without opening everything?',
    rule: 'COMPARE ONLY THE TOP OF EACH PILE',
    take: f => { const l = f[f.length - 1]; return `We touched ${l.seen} of ${l.all} posts for this page. The bookmark ${l.cur} lets the next page go on exactly there, even if new posts have come in at the top.`; },
    W: 660, H: 330,
    params: [
      { k: 'a', label: 'Feed of Ben', type: 'text', v: '98 91 80 62 40' },
      { k: 'b', label: 'Posts of star 1', type: 'text', v: '95 90 30' },
      { k: 'c', label: 'Posts of star 2', type: 'text', v: '99 70 65 20' },
      { k: 'n', label: 'Posts on a page', min: 1, max: 6, v: 5 }
    ],
    tips: [
      { t: 'Five posts out of three lists.', set: { a: '98 91 80 62 40', b: '95 90 30', c: '99 70 65 20', n: 5 }, play: true },
      { t: 'One star has written everything that is new. The others are hardly touched.', set: { a: '50 40 30', b: '99 98 97 96 95', c: '20 10', n: 5 }, play: true }
    ],
    code: {
      python: `def page(lists, size, before):
@skip     heads = [first_older_than(l, before) for l in lists]
@heap     heap = make_heap(heads)            # the newest on top
    out = []
    while heap and len(out) < size:
@pop         post, which = heap.pop()
@pop         out.append(post)
@next         heap.push(next_of(lists[which]))
@cur     return out, bookmark(out[-1])`
    },
    frames(p) {
      const parse = (s, nm) => { const v = String(s).split(/[\s,]+/).filter(Boolean).map(Number); if (v.some(n => !Number.isInteger(n) || n < 1 || n > 999)) throw new Error('Use whole numbers from 1 to 999.'); if (v.length > 7) throw new Error('At most 7 posts in a list.'); if (v.some((n, i) => i && n >= v[i - 1])) throw new Error(`${nm} must be sorted, the newest (largest) first.`); return v; };
      const L = [parse(p.a, 'The feed of Ben'), parse(p.b, 'The list of star 1'), parse(p.c, 'The list of star 2')], at = [0, 0, 0], out = [], fr = [];
      if (L.every(l => !l.length)) throw new Error('Type at least one post.');
      const all = L.reduce((s, l) => s + l.length, 0), seen = () => L.reduce((s, l, i) => s + Math.min(l.length, at[i] + 1), 0);
      const add = o => fr.push({ L, at: at.slice(), out: out.slice(), n: p.n, all, seen: seen(), cur: out[out.length - 1], ...o });
      add({ say: 'Each list is sorted already. So the newest of all posts must be one of the three on top.', calc: `tops: ${L.map(l => l[0] ?? 'none').join(', ')}`, line: ['skip', 'heap'] });
      while (out.length < p.n) {
        let w = -1; L.forEach((l, i) => { if (at[i] < l.length && (w < 0 || l[at[i]] > L[w][at[w]])) w = i; });
        if (w < 0) break;
        const tops = L.map((l, i) => l[at[i]]).filter(x => x !== undefined), v = L[w][at[w]]; out.push(v); at[w]++;
        add({ w, v, say: `The largest of ${tops.join(', ')} is ${v}. It goes on the page, and the list ${['of Ben', 'of star 1', 'of star 2'][w]} moves up by one.`, calc: `max(${tops.join(', ')}) = ${v}`, line: ['pop', 'next'] });
      }
      add({ fin: true, say: `The page is ready. We give the reader the bookmark ${out[out.length - 1]}. The next request asks for everything older than that.`, calc: `bookmark = ${out[out.length - 1]}`, line: 'cur' });
      return fr;
    },
    paint(z, f) {
      ['Feed of Ben', 'Star 1', 'Star 2'].forEach((t, i) => {
        SDIA.list(z, 14 + i * 132, 16, 122, t, f.L[i].map((v, j) => [String(v), j < f.at[i] ? 'green' : j === f.at[i] ? 'accent' : null, j === f.at[i]]), { rows: 7, h: 27, on: f.w === i });
      });
      SDIA.list(z, 440, 16, 206, `The page (${f.out.length} of ${f.n})`, f.out.map((v, j) => [`${j + 1}.   post ${v}`, 'green', j === f.out.length - 1 && !f.fin]), { rows: 7, h: 27, on: true, col: 'green' });
      const { D } = MLZ;
      D.text(z.g, `posts touched: ${f.seen} of ${f.all}`, 16, 262, { s: 13, b: true, c: z.col.ink });
      if (f.fin) FDZ.banner(z, `Bookmark: older than ${f.cur}`, true);
    }
  });
})();

/* =====================================================================================================
   8.2  From an event to a ringing telephone
   ===================================================================================================== */
(() => {
  const nodes = { ev: [10, 20, 112, 58, 'Event'], dup: [146, 20, 112, 58, '1 Known?'], pref: [282, 20, 112, 58, '2 Wanted?'], quiet: [418, 20, 112, 58, '3 Awake?'], cap: [548, 20, 104, 58, '4 Too many?'] };
  CW.trace('sdianotif', {
    title: 'Four questions before a telephone rings',
    sub: 'Type events for Ben: like, comment, reply, ad or order, with a number for the thing they belong to. The same word and number twice is the same event sent twice. Ben has switched off ads.',
    ask: 'Your telephone buzzes forty times during dinner. How many of these did you really want?',
    rule: 'EVERY EVENT MUST EARN ITS SOUND',
    take: f => { const l = f[f.length - 1]; return `${l.total} events became ${l.ring} sound${l.ring === 1 ? '' : 's'}, ${l.sum.length} line${l.sum.length === 1 ? '' : 's'} in the morning summary and ${l.gone.length} that nobody will miss.`; },
    W: 660, H: 372,
    params: [
      { k: 'e', label: 'Events for Ben', type: 'text', v: 'like7 like7 comment7 ad1 order5 reply9 comment8' },
      { k: 'q', label: 'It is night for Ben', type: 'check', v: false },
      { k: 'c', label: 'Sounds allowed per hour', min: 1, max: 6, v: 2 }
    ],
    tips: [
      { t: 'By day, with two sounds allowed per hour.', set: { e: 'like7 like7 comment7 ad1 order5 reply9 comment8', q: false, c: 2 }, play: true },
      { t: 'The same events at night. Only the order rings.', set: { e: 'like7 like7 comment7 ad1 order5 reply9 comment8', q: true, c: 2 }, play: true }
    ],
    code: {
      python: `def notify(user, event):
@dup     if not first_time(user, event.id): return
@pref     if event.kind in user.switched_off: return
@urgent     if event.kind in MUST_ARRIVE:
@urgent         return push_now(user, event)
@like     if event.kind == "like" or user.is_asleep():
@like         return add_to_summary(user, event)
@cap     if sounds_this_hour(user) >= LIMIT:
@cap         return add_to_summary(user, event)
@push     push_now(user, event)`
    },
    frames(p) {
      const ev = SDIA.words(p.e, 9, 'the events').map(x => x.toLowerCase());
      if (ev.some(x => !/^(like|comment|reply|ad|order)\d{1,2}$/.test(x))) throw new Error('Write events like comment7: one of like, comment, reply, ad, order, and a number.');
      const fr = [], seen = new Set(), push = [], sum = [], gone = []; let ring = 0, used = 0;
      const add = o => fr.push({ total: ev.length, ring, push: push.slice(), sum: sum.slice(), gone: gone.slice(), used, cap: p.c, ...o });
      add({ say: `${ev.length} events are on their way to Ben. ${p.q ? 'It is two in the morning where he lives.' : 'It is afternoon where he lives.'} Each one must answer the same questions.`, calc: `${ev.length} events, limit ${p.c}`, line: [] });
      ev.forEach(e => {
        const k = e.replace(/\d+/, '');
        if (seen.has(e)) { gone.push(e + ': sent twice'); add({ e, stop: 'dup', say: `${e} has been here before. A queue may deliver a message twice, so we remember the ids and stop here.`, calc: `${e}: known, drop`, line: 'dup' }); return; }
        seen.add(e);
        if (k === 'ad') { gone.push(e + ': switched off'); add({ e, stop: 'pref', say: `${e} is an advertisement, and Ben has switched these off. We ask his settings before anything is sent.`, calc: `${e}: not wanted, drop`, line: ['dup', 'pref'] }); return; }
        if (k === 'order') { ring++; push.push([e, 'green']); add({ e, stop: 'go', say: `${e} is about something that Ben has bought. This kind always goes through, by day and by night.`, calc: `${e}: must arrive, ring`, line: ['dup', 'pref', 'urgent'] }); return; }
        if (k === 'like' || p.q) { sum.push([e, 'purple']); add({ e, stop: 'quiet', say: k === 'like' ? `${e} is nice to know and not worth a sound. It goes into the summary.` : `${e} would be worth a sound, but Ben is asleep. It waits for the morning summary.`, calc: `${e}: ${k === 'like' ? 'quiet kind' : 'asleep'}, later`, line: ['dup', 'pref', 'like'] }); return; }
        if (used >= p.c) { sum.push([e, 'purple']); add({ e, stop: 'cap', say: `${e} is wanted, but Ben has heard ${p.c} sound${p.c > 1 ? 's' : ''} in this hour already. It goes into the summary.`, calc: `${used} ≥ ${p.c}, later`, line: ['dup', 'pref', 'like', 'cap'] }); return; }
        used++; ring++; push.push([e, 'green']);
        add({ e, stop: 'go', say: `${e} passes every question. The telephone of Ben makes a sound.`, calc: `sound ${used} of ${p.c}`, line: ['dup', 'pref', 'like', 'cap', 'push'] });
      });
      add({ fin: true, say: `Ben heard ${ring} sound${ring === 1 ? '' : 's'}. ${sum.length} other thing${sum.length === 1 ? '' : 's'} will reach him together, in one quiet message.`, calc: `${ring} + ${sum.length} + ${gone.length} = ${ev.length}`, line: [] });
      return fr;
    },
    paint(z, f, fr, k) {
      const order = ['dup', 'pref', 'quiet', 'cap'], i = f.stop === 'go' ? 4 : order.indexOf(f.stop), on = f.e ? ['ev', ...order.slice(0, i)] : [], col = {};
      on.forEach(o => { col[o] = 'green'; }); if (f.stop && f.stop !== 'go') col[f.stop] = f.stop === 'dup' || f.stop === 'pref' ? 'red' : 'purple';
      SDIA.flow(z, nodes, { on, col, body: { ev: f.e || '', dup: 'seen this id', pref: 'his settings', quiet: 'and loud enough', cap: `${f.used} of ${f.cap} used` }, go: f.e ? ['ev', ...order].slice(0, i + 1).map((a, j, l) => [a, order[j], '', 'accent']).filter(x => x[1]) : [] }, k, [['ev', 'dup'], ['dup', 'pref'], ['pref', 'quiet'], ['quiet', 'cap']]);
      SDIA.list(z, 10, 104, 204, 'Sound, right now', f.push, { rows: 7, h: 24, on: f.stop === 'go', col: 'green' });
      SDIA.list(z, 228, 104, 204, 'Later, in one summary', f.sum, { rows: 7, h: 24, on: f.stop === 'quiet' || f.stop === 'cap', col: 'purple' });
      SDIA.list(z, 446, 104, 204, 'Not sent', f.gone, { rows: 7, h: 24, on: f.stop === 'dup' || f.stop === 'pref', col: 'red' });
      if (f.fin) FDZ.banner(z, `${f.total} events, ${f.ring} sounds`, true);
    }
  });
})();

/* =====================================================================================================
   8.3  Three ways to put a conversation in order
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdiachatorder', {
    title: 'Who said what first',
    sub: 'Asha and Ben write one message per minute. Type them as asha:Word or ben:Word. Choose how long a message travels, how wrong the clock of Ben is, and by what each phone sorts.',
    ask: 'An answer stands above its question. Which of the two phones is to blame?',
    rule: 'ONE CHAT, ONE PLACE THAT GIVES THE NUMBERS',
    take: f => { const l = f[f.length - 1]; return `${l.same ? 'Both phones show the same conversation' : 'The two phones show different conversations'}, ${l.right ? 'and it is in the order in which it was written.' : l.same ? 'but it is not in the order in which it was written.' : 'and at least one of them is not in the order in which it was written.'}`; },
    W: 660, H: 340,
    params: [
      { k: 'm', label: 'Messages', type: 'text', v: 'asha:Pizza? ben:Yes asha:Beer? ben:No' },
      { k: 's', label: 'Sort by', type: 'select', v: 'arrive', opts: [['arrive', 'As it comes to each phone'], ['clock', 'Clock of the sender'], ['num', 'Number from the server']] },
      { k: 'd', label: 'Minutes on the way', min: 0, max: 3, v: 1.5, step: 0.5 },
      { k: 'c', label: 'Clock of Ben is wrong by (minutes)', min: -5, max: 5, v: -4 }
    ],
    tips: [
      { t: 'Each phone shows what it gets. The two screens differ.', set: { m: 'asha:Pizza? ben:Yes asha:Beer? ben:No', s: 'arrive', d: 1.5, c: 0 }, play: true },
      { t: 'Sorted by the clock of the sender, and the clock of Ben is 4 minutes slow.', set: { m: 'asha:Pizza? ben:Yes asha:Beer? ben:No', s: 'clock', d: 1.5, c: -4 }, play: true },
      { t: 'The server gives each message a number.', set: { m: 'asha:Pizza? ben:Yes asha:Beer? ben:No', s: 'num', d: 1.5, c: -4 }, play: true }
    ],
    code: {
      python: `def show(phone, message):
@put     phone.messages.append(message)
@arrive     # 1: leave it where it is
@clock     phone.messages.sort(key=sender_clock)      # 2
@num     phone.messages.sort(key=server_number)     # 3
    phone.draw()`
    },
    frames(p) {
      const v = String(p.m).trim().split(/\s+/).filter(Boolean);
      if (!v.length || v.length > 7) throw new Error('Type 1 to 7 messages.');
      const M = v.map((x, i) => { const q = /^(asha|ben):(.{1,9})$/i.exec(x); if (!q) throw new Error('Write each message as asha:Word or ben:Word, with at most 9 letters after the colon.'); const who = q[1].toLowerCase(); return { i: i + 1, who, w: q[2], t: i + 1, ck: i + 1 + (who === 'ben' ? p.c : 0) }; });
      const key = (m, me) => p.s === 'arrive' ? (m.who === me ? m.t : m.t + p.d) : p.s === 'clock' ? m.ck + (m.who === 'ben' ? 0.01 : 0) : m.i;
      const at = (me, T) => M.filter(m => (m.who === me ? m.t : m.t + p.d) <= T).sort((a, b) => key(a, me) - key(b, me));
      const fr = [], add = (T, o) => fr.push({ T, s: p.s, a: at('asha', T), b: at('ben', T), srv: M.filter(m => m.t + p.d / 2 <= T), d: p.d, ...o });
      add(0, { say: 'Two people talk. Watch both screens, because each of them believes that its own is the right one.', calc: `on the way: ${p.d} min`, line: [] });
      M.forEach(m => {
        const pos = l => l.map(x => x.i).join(' '), A = at('asha', m.t), B = at('ben', m.t);
        add(m.t, { now: m.i, say: `Minute ${m.t}: ${m.who === 'asha' ? 'Asha' : 'Ben'} writes "${m.w}".${p.s === 'clock' && m.who === 'ben' && p.c ? ` The clock of the phone says minute ${m.ck}.` : ''}${p.d ? ' The own screen shows it at once, the other one later.' : ''}`, calc: `asha: ${pos(A) || 'empty'} · ben: ${pos(B) || 'empty'}`, line: ['put', p.s] });
      });
      const T = M.length + p.d + 1, a = at('asha', T), b = at('ben', T), same = a.every((m, i) => m === b[i]), right = same ? a.every((m, i) => m.i === i + 1) : false;
      add(T, { fin: true, same, right, say: !same ? 'Everything has arrived, and the two screens tell different stories. Each phone kept its own order.' : right ? 'Everything has arrived. Both screens show the same, in the right order.' : 'Everything has arrived. Both screens agree, and both are wrong, because one clock was wrong.', calc: `asha: ${a.map(m => m.i).join(' ')} · ben: ${b.map(m => m.i).join(' ')}`, line: [p.s] });
      return fr;
    },
    paint(z, f) {
      const it = (l, me) => l.map(m => [`${m.who === 'asha' ? 'Asha' : 'Ben'}: ${m.w}${f.s === 'clock' ? '   (' + m.ck + ' min)' : f.s === 'num' ? (f.srv.includes(m) ? '   (no. ' + m.i + ')' : '   (sending)') : ''}`, m.who === 'asha' ? 'accent' : 'green', m.i === f.now]);
      SDIA.list(z, 12, 22, 210, 'Screen of Asha', it(f.a), { rows: 7, h: 29 });
      SDIA.list(z, 438, 22, 210, 'Screen of Ben', it(f.b), { rows: 7, h: 29 });
      SDIA.list(z, 252, 22, 156, f.s === 'num' ? 'Server gives numbers' : 'Server passes on', f.srv.map(m => [`${f.s === 'num' ? 'no. ' + m.i + '  ' : ''}${m.w}`, f.s === 'num' ? 'gold' : null, false]), { rows: 7, h: 29, on: f.s === 'num', col: 'gold' });
      D.text(z.g, f.fin ? 'some minutes later' : `minute ${f.T}`, 330, 276, { a: 'center', s: 13, b: true, c: z.col.ink });
      if (f.fin) FDZ.banner(z, f.same && f.right ? 'Same on both, and right' : f.same ? 'Same on both, and wrong' : 'Two different conversations', f.same && f.right);
    }
  });
})();

/* =====================================================================================================
   8.3  Break the way of one message
   ===================================================================================================== */
(() => {
  const nodes = { a: [10, 24, 118, 92, 'Phone of Asha'], ga: [172, 24, 100, 62, 'Gateway 1'], s: [316, 24, 130, 62, 'Chat server'], gb: [490, 24, 100, 62, 'Gateway 2'], b: [490, 156, 160, 116, 'Phone of Ben'], log: [286, 156, 174, 116, 'Log of the chat'] };
  CW.trace('sdiachatbreak', {
    title: 'Break the way of one message',
    sub: 'Asha writes one message to Ben. Choose what breaks on the way, and switch the two protections on or off. At the end count how often Ben sees the message.',
    ask: 'You hear no answer. Was your message lost, or only the answer to it?',
    rule: 'REPEAT UNTIL CONFIRMED, AND RECOGNISE WHAT IS REPEATED',
    take: f => { const l = f[f.length - 1]; return l.seen === 1 ? 'Ben sees the message exactly once.' : l.seen ? 'Ben sees the message twice. Without its own id, a repeated message looks like a new one.' : 'Ben never sees the message, and nobody knows it. Sending is not the same as arriving.'; },
    W: 660, H: 350,
    params: [
      { k: 'x', label: 'What breaks', type: 'select', v: 'ack', opts: [['none', 'Nothing'], ['ack', 'The answer to Asha is lost'], ['ga', 'Gateway 1 dies too early'], ['gb', 'Gateway 2 dies with the message']] },
      { k: 'id', label: 'Messages carry an id of the phone', type: 'check', v: true },
      { k: 'pt', label: 'Ben confirms what he has', type: 'check', v: true }
    ],
    tips: [
      { t: 'The answer is lost and messages have no id.', set: { x: 'ack', id: false, pt: true }, play: true },
      { t: 'The same accident, with an id.', set: { x: 'ack', id: true, pt: true }, play: true },
      { t: 'Gateway 2 dies, and the server believes that sent means arrived.', set: { x: 'gb', id: true, pt: false }, play: true },
      { t: 'The same accident, and Ben confirms by number.', set: { x: 'gb', id: true, pt: true }, play: true }
    ],
    code: {
      python: `# phone of Asha
@send while not confirmed(message):
@send     send(message); wait(5)
# chat server
@dup if message.id in log: return number_of(message.id)
@store n = append_to_log(message)
@ack answer_sender(n)
@out send_to(ben, message, n)
# phone of Ben
@save save(message, n); confirm(n)
@again after_a_break: ask_for_everything_after(last_saved)`
    },
    frames(p) {
      const fr = [], log = [], ben = []; let tick = '', dead = [], conf = 50, out = 'k1: Dinner?';
      const add = o => fr.push({ log: log.slice(), ben: ben.slice(), tick, dead: dead.slice(), conf, out, id: p.id, pt: p.pt, ...o });
      const store = () => { const n = 51 + log.length; log.push(n); return n; };
      add({ on: ['a'], say: `Asha presses send. Her phone first writes the message into its own list of things to send${p.id ? ', with an id that it makes up itself: k1.' : '. It has no id.'}`, calc: 'waiting: 1 message', line: 'send' });
      if (p.x === 'ga') {
        dead = ['ga'];
        add({ go: [['a', 'ga', 'send', 'red']], say: 'Gateway 1 takes the message and dies before it can pass it on. Nobody else has seen it.', calc: 'log: nothing new', line: 'send' });
        dead = [];
        add({ on: ['a'], say: 'No answer for 5 seconds. The phone connects to another gateway and sends again from its list.', calc: 'try 2', line: 'send' });
      }
      add({ go: [['a', 'ga', 'send'], ['ga', 's', '']], on: ['s'], say: 'The message reaches the chat server.', calc: p.id ? 'known id? no' : 'new message', line: p.id ? 'dup' : 'send' });
      store();
      add({ go: [['s', 'log', 'no. 51', 'green']], on: ['log'], say: 'The server writes it into the log of this chat and gives it number 51. From now on it cannot be lost.', calc: 'log: 51', line: 'store' });
      if (p.x === 'ack') {
        add({ go: [['s', 'ga', ''], ['ga', 'a', 'lost', 'red', true]], say: 'The server answers "saved as 51", and Asha walks into a lift. The answer never arrives. For her phone nothing has happened.', calc: 'waiting: still 1', line: 'ack' });
        add({ go: [['a', 'ga', 'again'], ['ga', 's', '']], on: ['s'], say: 'After 5 seconds her phone sends the message again. That is right, because it cannot know better.', calc: 'try 2', line: 'send' });
        if (p.id) add({ on: ['s', 'log'], go: [['s', 'log', 'k1?', 'gold']], say: 'The server looks for k1 and finds it at number 51. It writes nothing and repeats its old answer.', calc: 'k1 known: 51', line: 'dup' });
        else { store(); add({ on: ['log'], go: [['s', 'log', 'no. 52', 'red']], say: 'Without an id the server sees a new message with the same text. People do write the same word twice, so it stores it as 52.', calc: 'log: 51, 52', line: 'store' }); }
      }
      tick = 'sent'; out = '';
      add({ go: [['s', 'ga', ''], ['ga', 'a', 'saved', 'green']], on: ['a'], say: 'Asha gets the answer. Her phone shows one tick and removes the message from the list.', calc: 'waiting: 0', line: 'ack' });
      if (p.x === 'gb') {
        dead = ['gb']; if (!p.pt) conf = log[log.length - 1];
        add({ go: [['s', 'gb', 'no. 51', 'red']], say: `Gateway 2 takes the message for Ben and dies with it.${p.pt ? ' The server has no confirmation from Ben, so his mark stays at 50.' : ' The server has sent it and sets the mark of Ben to 51.'}`, calc: `mark of Ben: ${conf}`, line: 'out' });
        dead = [];
        if (p.pt) { ben.push(...log); add({ go: [['s', 'gb', 'from 51'], ['gb', 'b', '', 'green']], on: ['b'], say: 'The phone of Ben connects again and says: I have everything up to 50. The server reads the log from 51 and sends it.', calc: 'after 50: 51', line: 'again' }); }
        else add({ go: [['s', 'gb', 'nothing', 'red', true]], on: ['b'], say: 'The phone of Ben connects again. The server looks at its mark, 51, and finds nothing newer. The message lies in the log and nobody will ever send it.', calc: 'after 51: nothing', line: 'out' });
      } else {
        ben.push(...log);
        add({ go: [['s', 'gb', log.length > 1 ? '51, 52' : 'no. 51'], ['gb', 'b', '', 'green']], on: ['b'], say: `The server passes ${log.length > 1 ? 'both entries' : 'it'} to the gateway that holds the line to Ben.`, calc: `to Ben: ${log.join(', ')}`, line: 'out' });
      }
      if (ben.length) { if (p.pt) conf = log[log.length - 1]; tick = 'delivered'; add({ go: p.pt ? [['b', 'gb', 'have ' + conf, 'green'], ['gb', 's', '']] : [], on: ['a', 'b'], say: p.pt ? `The phone of Ben saves first and then confirms ${conf}. Asha sees two ticks.` : 'The phone of Ben shows it. The server had counted it as delivered at the moment of sending.', calc: `mark of Ben: ${conf}`, line: 'save' }); }
      add({ fin: true, seen: ben.length, say: ben.length === 1 ? 'Count the lines on the phone of Ben. There is one.' : ben.length ? 'Ben reads the same question twice.' : 'Asha sees one tick for ever and thinks that Ben does not answer.', calc: `Ben sees it ${ben.length} time${ben.length === 1 ? '' : 's'}`, line: [] });
      return fr;
    },
    paint(z, f, fr, k) {
      SDIA.flow(z, nodes, { on: f.on || [], dead: f.dead, go: f.go, col: f.fin && f.seen !== 1 ? { b: 'red' } : {}, body: {
        a: `${f.out ? (f.id ? f.out : 'Dinner?') : 'nothing to send'}|${f.tick || 'waiting'}`, ga: 'holds the line', gb: 'holds the line', s: `Ben has up to ${f.conf}`,
        log: ['50  (older)', ...f.log.map(n => `${n}  Dinner?${f.id ? '  k1' : ''}`)].join('|'), b: ['50  (older)', ...f.ben.map(n => `${n}  Dinner?`)].join('|') } }, k, [['a', 'ga'], ['ga', 's'], ['s', 'gb'], ['s', 'log'], ['gb', 'b']]);
      if (f.fin) FDZ.banner(z, f.seen === 1 ? 'Seen exactly once' : f.seen ? 'Seen twice' : 'Lost without a sound', f.seen === 1);
    }
  });
})();

/* =====================================================================================================
   8.3  Ticks out of two numbers
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdiachatrcpt', {
    title: 'All ticks from two numbers',
    sub: 'Asha writes to Ben. Type what happens: send, off (the phone of Ben has no network), on, and read (Ben opens the chat). The server keeps only two numbers for Ben.',
    ask: 'A chat has ten thousand messages. How many ticks must be stored?',
    rule: 'HAS UP TO n, HAS READ UP TO n',
    take: f => { const l = f[f.length - 1]; return `${l.n} message${l.n === 1 ? '' : 's'}, and still only two stored numbers: delivered up to ${l.got}, read up to ${l.red}. All ticks follow from them.`; },
    W: 660, H: 330,
    params: [{ k: 'e', label: 'What happens', type: 'text', v: 'send send read off send send on send read' }],
    tips: [
      { t: 'A normal evening with a tunnel in the middle.', set: { e: 'send send read off send send on send read' }, play: true },
      { t: 'Ben is offline all the time and comes back once.', set: { e: 'off send send send send on read' }, play: true }
    ],
    code: {
      python: `def confirm(ben, chat, n):          # the phone has saved up to n
@got     delivered[ben, chat] = max(delivered[ben, chat], n)
def open_chat(ben, chat, n):        # he has seen up to n
@red     read[ben, chat] = max(read[ben, chat], n)
def ticks(n):
@tick     if n <= read[ben, chat]: return "read"
@tick     if n <= delivered[ben, chat]: return "delivered"
@tick     return "sent"`
    },
    frames(p) {
      const ev = SDIA.words(p.e, 14, 'the events').map(x => x.toLowerCase());
      if (ev.some(x => !['send', 'off', 'on', 'read'].includes(x))) throw new Error('Use only the words send, off, on and read.');
      if (ev.filter(x => x === 'send').length > 8) throw new Error('At most 8 messages, so that the picture stays readable.');
      const fr = []; let n = 0, got = 0, red = 0, on = true;
      const add = o => fr.push({ n, got, red, on, ...o });
      add({ say: 'The chat is empty. Ben is online.', calc: 'delivered 0, read 0', line: [] });
      ev.forEach(e => {
        if (e === 'send') { n++; if (on) got = n; add({ e, say: on ? `Message ${n} is saved and reaches the phone of Ben, which confirms ${n}.` : `Message ${n} is saved. Ben has no network, so the number for delivered stays at ${got}.`, calc: on ? `delivered = ${n}` : `delivered = ${got}, waiting: ${n - got}`, line: on ? ['got', 'tick'] : 'tick' }); } else if (e === 'off') { on = false; add({ e, say: 'The phone of Ben loses its network. Nothing is written anywhere.', calc: `delivered = ${got}`, line: [] }); } else if (e === 'on') { const was = got; on = true; got = n; add({ e, say: was < n ? `Ben is back. His phone asks for everything after ${was}, gets ${n - was} message${n - was === 1 ? '' : 's'} and confirms once: ${n}.` : 'Ben is back and nothing has been missed.', calc: `after ${was}: ${n - was} · delivered = ${n}`, line: ['got', 'tick'] }); } else { red = got; add({ e, say: on ? `Ben opens the chat. One number changes, and all messages up to ${red} count as read.` : `Ben reads without network. He can only read what his phone already has, up to ${red}. The news travels when he is back.`, calc: `read = ${red}`, line: ['red', 'tick'] }); }
      });
      add({ fin: true, say: `The server has stored ${n} message${n === 1 ? '' : 's'} and two numbers.`, calc: `delivered ${got}, read ${red}`, line: 'tick' });
      return fr;
    },
    paint(z, f) {
      const c = z.col; D.text(z.g, 'What Asha sees', 14, 24, { s: 13, b: true, c: c.ink }); D.text(z.g, 'Two numbers for Ben', 420, 24, { s: 13, b: true, c: c.ink });
      for (let i = 1; i <= 8; i++) {
        const y = 34 + (i - 1) * 27, there = i <= f.n; if (!there) continue;
        const st = i <= f.red ? 'read' : i <= f.got ? 'delivered' : 'sent', col = st === 'read' ? 'accent' : st === 'delivered' ? 'green' : null;
        MLZ.rr(z.g, 14, y, 340, 23, 6, { fill: col ? FDZ.tint(z, col, 0.2) : c.surf, stroke: c.line, w: 1 });
        D.text(z.g, `Message ${i}`, 26, y + 16, { s: 12.5, c: c.ink }); D.text(z.g, st === 'sent' ? '1 tick, saved' : st === 'delivered' ? '2 ticks, on his phone' : '2 blue ticks, read', 340, y + 16, { s: 12, a: 'right', c: c.ink, b: st === 'read' });
      }
      SDIA.list(z, 420, 34, 226, 'Kept by the server', [[`delivered up to   ${f.got}`, 'green', f.e === 'on' || (f.e === 'send' && f.on)], [`read up to   ${f.red}`, 'accent', f.e === 'read']], { rows: 2, h: 32 });
      FDZ.node(z, 420, 150, 226, 54, 'Phone of Ben', f.on ? 'online' : 'no network', { on: true, col: f.on ? 'green' : 'red' });
      if (f.fin) FDZ.banner(z, `${f.n} messages, 2 numbers`, true);
    }
  });
})();

/* =====================================================================================================
   8.3  A message to a group
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdiachatfan', {
    title: 'One message, many phones',
    sub: 'Type the members of a group. The number behind a name is the gateway that holds the line, and a 0 means that the phone is not connected. Choose how the chat server sends.',
    ask: 'Forty people live in the same house. Would you send forty postmen?',
    rule: 'WRITE ONCE, SEND ONCE TO EACH GATEWAY',
    take: f => { const l = f[f.length - 1]; return `1 write into the log, ${l.calls} call${l.calls === 1 ? '' : 's'} between our machines and ${l.push} push message${l.push === 1 ? '' : 's'} for ${l.all} members.`; },
    W: 660, H: 350,
    params: [
      { k: 'm', label: 'Members and their gateways', type: 'text', v: 'ann1 bob1 cat2 dan0 eve2 fay1 gus3 hal0' },
      { k: 'g', label: 'One call for each gateway', type: 'check', v: false }
    ],
    tips: [
      { t: 'One call for each member.', set: { m: 'ann1 bob1 cat2 dan0 eve2 fay1 gus3 hal0', g: false }, play: true },
      { t: 'One call for each gateway.', set: { m: 'ann1 bob1 cat2 dan0 eve2 fay1 gus3 hal0', g: true }, play: true },
      { t: 'Nobody is connected. Only the log and the push services have work.', set: { m: 'ann0 bob0 cat0 dan0', g: true }, play: true }
    ],
    code: {
      python: `def send(group, message):
@log     n = log.append(group, message)             # once
@where     where = sessions.of(members(group))
@each     for m in where: call(m.gateway, m, n)      # one by one
@gate     for g, names in by_gateway(where): call(g, names, n)
@push     for m in without_line(where): push(m)`
    },
    frames(p) {
      const v = SDIA.words(p.m, 12, 'the members').map(x => x.toLowerCase()), M = v.map(x => { const q = /^([a-z]{2,5})([0-3])$/.exec(x); if (!q) throw new Error('Write a name of 2 to 5 letters and a gateway from 0 to 3, like ann1.'); return { w: q[1], g: +q[2] }; });
      const fr = [], done = []; let calls = 0, push = 0;
      const add = o => fr.push({ M, done: done.slice(), calls, push, all: M.length, ...o });
      add({ say: 'A message for the group arrives. It is written into the log of the chat once, however many members there are.', calc: '1 write', log: true, line: 'log' });
      const on = M.filter(m => m.g), off = M.filter(m => !m.g);
      add({ say: `We ask the table of sessions where everybody is. ${on.length} of ${M.length} have an open line.`, calc: `${on.length} online, ${off.length} not`, ask: true, line: 'where' });
      if (p.g) [1, 2, 3].forEach(g => { const l = on.filter(m => m.g === g); if (!l.length) return; calls++; l.forEach(m => done.push(m.w)); add({ g, now: l.map(m => m.w), say: `One call to gateway ${g} with ${l.length === 1 ? 'one name' : l.length + ' names'}. The gateway writes to ${l.length === 1 ? 'that line' : 'these lines'} itself.`, calc: `call ${calls}: ${l.map(m => m.w).join(', ')}`, line: 'gate' }); });
      else on.forEach(m => { calls++; done.push(m.w); add({ g: m.g, now: [m.w], say: `A call to gateway ${m.g}, for ${m.w} alone.`, calc: `call ${calls}: ${m.w}`, line: 'each' }); });
      if (off.length) { push = off.length; add({ now: off.map(m => m.w), g: 0, say: `${off.map(m => m.w).join(' and ')} ${off.length === 1 ? 'has' : 'have'} no line. A push message rings the doorbell, and the log keeps the text until the phone asks for it.`, calc: `${push} push`, line: 'push' }); }
      add({ fin: true, say: `Every member is served. The text was stored once.`, calc: `1 write, ${calls} call${calls === 1 ? '' : 's'}, ${push} push`, line: [] });
      return fr;
    },
    paint(z, f) {
      const c = z.col; FDZ.node(z, 10, 60, 118, 64, 'Chat server', f.ask ? 'asks for sessions' : 'one message', { on: true, col: 'accent' }); FDZ.node(z, 10, 176, 118, 60, 'Log', '1 entry', { on: !!f.log, col: 'green' });
      if (f.log) FDZ.link(z, { x: 10, y: 60, w: 118, h: 64 }, { x: 10, y: 176, w: 118, h: 60 }, '', { col: 'green', w: 2.4 });
      [1, 2, 3, 0].forEach((g, i) => {
        const y = 12 + i * 70, l = f.M.filter(m => m.g === g), lit = f.g === g; FDZ.node(z, 220, y, 116, 56, g ? `Gateway ${g}` : 'Push services', g ? `${l.length} line${l.length === 1 ? '' : 's'}` : 'not connected', { on: lit, col: g ? 'accent' : 'gold' });
        if (lit) FDZ.link(z, { x: 10, y: 60, w: 118, h: 64 }, { x: 220, y, w: 116, h: 56 }, '', { col: g ? 'accent' : 'gold', w: 2.4 });
        l.forEach((m, j) => { const x = 356 + (j % 6) * 50, yy = y + 4 + Math.floor(j / 6) * 26, has = f.done.includes(m.w), now = f.now && f.now.includes(m.w); MLZ.rr(z.g, x, yy, 46, 22, 5, { fill: now ? FDZ.tint(z, g ? 'accent' : 'gold', 0.4) : has ? FDZ.tint(z, 'green', 0.25) : c.surf, stroke: c.line, w: 1.2 }); D.text(z.g, m.w, x + 23, yy + 15, { a: 'center', s: 11.5, c: c.ink }); });
      });
      D.text(z.g, `calls: ${f.calls}`, 14, 262, { s: 13, b: true, c: c.ink }); D.text(z.g, `push: ${f.push}`, 14, 282, { s: 13, b: true, c: c.ink });
      if (f.fin) FDZ.banner(z, `1 write, ${f.calls} calls, ${f.push} push messages`, true);
    }
  });
})();

/* =====================================================================================================
   8.4  Two changes to one text
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const op = (s, who, len) => {
    const v = String(s).trim().split(/\s+/); let o;
    if (/^ins$/i.test(v[0]) && v.length === 3 && /^\d+$/.test(v[1]) && v[2].length <= 3) o = { k: 'ins', p: +v[1], x: v[2] };
    else if (/^del$/i.test(v[0]) && v.length === 2 && /^\d+$/.test(v[1])) o = { k: 'del', p: +v[1] };
    else throw new Error(`Write the change of ${who} as "ins 0 S" (put S at place 0) or "del 2" (take away the letter at place 2).`);
    if (o.p > (o.k === 'ins' ? len : len - 1)) throw new Error(`The change of ${who} points behind the end of the text. The first letter is at place 0.`);
    return o;
  };
  const run = (t, o) => { t = t.slice(); if (o.k === 'ins') t.splice(Math.min(o.p, t.length), 0, ...o.x); else if (o.k === 'del' && o.p < t.length) t.splice(o.p, 1); return t; };
  // rewrite a so that it does the same after b. first: a goes first when both insert at the same place
  const xf = (a, b, first) => {
    if (a.k === 'none' || b.k === 'none') return a;
    if (b.k === 'ins') return b.p < a.p || (b.p === a.p && !(a.k === 'ins' && first)) ? { ...a, p: a.p + b.x.length } : a;
    if (b.p < a.p) return { ...a, p: a.p - 1 };
    return a.k === 'del' && b.p === a.p ? { k: 'none' } : a;
  };
  const txt = o => o.k === 'ins' ? `ins ${o.p} ${o.x}` : o.k === 'del' ? `del ${o.p}` : 'nothing to do';
  CW.trace('sdiaot', {
    title: 'Two people change one word',
    sub: 'Both start with the same text and change it at the same moment. "ins 0 S" puts S at place 0, "del 2" takes away the letter at place 2. Places are counted from 0. Then the two changes cross on the way.',
    ask: 'You say: cross out the third letter. What if somebody has just put a letter in front?',
    rule: 'A PLACE IS ONLY RIGHT FOR THE TEXT IN WHICH IT WAS COUNTED',
    take: f => { const l = f[f.length - 1]; return l.same ? `Both screens show ${l.a.join('') || 'an empty text'}. ${l.tr ? 'The late change was rewritten before it was used.' : 'It went well this time, by luck.'}` : `Asha sees ${l.a.join('')}, and Ben sees ${l.b.join('')}. From now on every further change makes it worse.`; },
    W: 660, H: 330,
    params: [
      { k: 't', label: 'Text', type: 'text', v: 'CAT' },
      { k: 'a', label: 'Asha', type: 'text', v: 'ins 0 S' },
      { k: 'b', label: 'Ben', type: 'text', v: 'del 2' },
      { k: 'x', label: 'Rewrite a change that comes late', type: 'check', v: false }
    ],
    tips: [
      { t: 'Changes are used as they come. The screens part.', set: { t: 'CAT', a: 'ins 0 S', b: 'del 2', x: false }, play: true },
      { t: 'The late change is rewritten.', set: { t: 'CAT', a: 'ins 0 S', b: 'del 2', x: true }, play: true },
      { t: 'Both write at the same place. Somebody must go first.', set: { t: 'CAT', a: 'ins 3 S', b: 'ins 3 !', x: true }, play: true },
      { t: 'Both delete the same letter.', set: { t: 'CAAT', a: 'del 1', b: 'del 1', x: true }, play: true }
    ],
    code: {
      python: `def rewrite(mine, other):      # mine comes after other
    p, q = mine.place, other.place
@ins     if other.kind == "ins" and (q < p or q == p and other_first):
@ins         return mine.at(p + len(other.text))
@del     if other.kind == "del" and q < p:
@del         return mine.at(p - 1)
@same     if both_delete_the_same_letter(mine, other):
@same         return NOTHING
@keep     return mine`
    },
    frames(p) {
      const T = [...String(p.t).trim()]; if (!T.length || T.length > 8) throw new Error('Use a text of 1 to 8 letters.');
      const A = op(p.a, 'Asha', T.length), B = op(p.b, 'Ben', T.length), fr = []; let a = T, b = T;
      const add = o => fr.push({ a, b, A, B, tr: p.x, ...o });
      const why = (o, by, n) => n.k === 'none' ? ['same', 'The letter is gone already, so nothing is left to do.'] : n.p === o.p ? ['keep', `The other change was behind it, so place ${o.p} is still right.`] : n.p > o.p ? ['ins', `${by.x.length === 1 ? 'A letter was' : by.x.length + ' letters were'} put in front, so place ${o.p} is now place ${n.p}.`] : ['del', `A letter in front has gone, so place ${o.p} is now place ${n.p}.`];
      add({ say: `Both screens show ${T.join('')}.`, calc: `text: ${T.join('')}`, line: [] });
      a = run(T, A); add({ la: true, say: `Asha does "${txt(A)}". Her own screen changes at once, without asking anybody.`, calc: `asha: ${a.join('') || 'empty'}`, line: [] });
      b = run(T, B); add({ lb: true, say: `In the same moment Ben does "${txt(B)}". He has not seen the change of Asha.`, calc: `ben: ${b.join('') || 'empty'}`, line: [] });
      add({ cross: true, say: 'Now the two changes travel to the other side.', calc: `${txt(A)}  ⇄  ${txt(B)}`, line: [] });
      const B2 = p.x ? xf(B, A, false) : B, A2 = p.x ? xf(A, B, true) : A;
      a = run(a, B2); let w = why(B, A, B2); add({ la: true, inA: B2, say: p.x ? `At Asha: "${txt(B)}" was counted in the old text. ${w[1]}` : `At Asha: "${txt(B)}" is used as it came.`, calc: `asha: ${txt(B2)} → ${a.join('') || 'empty'}`, line: p.x ? w[0] : [] });
      b = run(b, A2); w = why(A, B, A2); add({ lb: true, inA: B2, inB: A2, say: p.x ? `At Ben: "${txt(A)}" was counted in the old text. ${w[1]}` : `At Ben: "${txt(A)}" is used as it came.`, calc: `ben: ${txt(A2)} → ${b.join('') || 'empty'}`, line: p.x ? w[0] : [] });
      const same = a.join('') === b.join('');
      add({ fin: true, same, inA: B2, inB: A2, say: same ? 'Both screens show the same text.' : 'The two screens show different texts, and nobody gets an error.', calc: `${a.join('') || 'empty'} ${same ? '=' : '≠'} ${b.join('') || 'empty'}`, line: [] });
      return fr;
    },
    paint(z, f) {
      const c = z.col, row = (x, y, t, lit, col) => t.forEach((ch, i) => { MLZ.rr(z.g, x + i * 25, y, 23, 30, 5, { fill: lit ? FDZ.tint(z, col, 0.28) : c.surf, stroke: lit ? FDZ.col(z, col) : c.line, w: 1.4 }); D.text(z.g, ch, x + i * 25 + 11.5, y + 20, { a: 'center', s: 15, b: true, c: c.ink }); D.text(z.g, String(i), x + i * 25 + 11.5, y + 43, { a: 'center', s: 9.5, c: c.ink }); });
      [['Screen of Asha', 14, f.a, f.la, 'accent', f.A, f.inA, 'from Ben'], ['Screen of Ben', 346, f.b, f.lb, 'green', f.B, f.inB, 'from Asha']].forEach(([t, x, s, lit, col, own, inc, from]) => {
        MLZ.rr(z.g, x, 14, 300, 204, 10, { fill: 'transparent', stroke: c.line, w: 1.4 }); D.text(z.g, t, x + 12, 36, { s: 13.5, b: true, c: c.ink }); row(x + 12, 52, s, lit, col);
        D.text(z.g, `own change: ${txt(own)}`, x + 12, 134, { s: 12.5, c: c.ink });
        if (inc) { MLZ.rr(z.g, x + 8, 148, 284, 52, 6, { fill: FDZ.tint(z, 'gold', 0.18), stroke: 'transparent' }); D.text(z.g, `${from}: ${txt(f[own === f.A ? 'B' : 'A'])}`, x + 14, 168, { s: 12.5, c: c.ink }); D.text(z.g, `used here as: ${txt(inc)}`, x + 14, 188, { s: 12.5, b: true, c: c.ink }); }
      });
      if (f.cross) { D.line(z.g, 300, 226, 372, 254, FDZ.col(z, 'accent'), 2.4); D.line(z.g, 372, 226, 300, 254, FDZ.col(z, 'green'), 2.4); D.text(z.g, 'both changes are on the way', 330, 276, { a: 'center', s: 12.5, c: c.ink }); }
      if (f.fin) FDZ.banner(z, f.same ? `The same text: ${f.a.join('')}` : `Two texts: ${f.a.join('')} and ${f.b.join('')}`, f.same);
    }
  });
})();

/* =====================================================================================================
   8.4  Two words in one gap
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdiaseq', {
    title: 'Every letter has a name',
    sub: 'Asha and Ben are both offline and type a word into the same gap. No server helps them. Choose how a letter remembers its place, and look at the text when both are back.',
    ask: 'Two people squeeze a word into the same gap. Will you be able to read them?',
    rule: 'SAME LETTERS, SAME RULE, SAME TEXT EVERYWHERE',
    take: f => { const l = f[f.length - 1]; return `Both screens show ${l.out.map(x => x.ch).join('')}. ${l.whole ? 'Each word stayed in one piece.' : 'They agree, and the two words are mixed up. To agree is not yet to be useful.'}`; },
    W: 660, H: 320,
    params: [
      { k: 't', label: 'Text before', type: 'text', v: 'AB' },
      { k: 'g', label: 'Gap after letter', min: 1, max: 3, v: 1 },
      { k: 'a', label: 'Asha types', type: 'text', v: 'cat' },
      { k: 'b', label: 'Ben types', type: 'text', v: 'dog' },
      { k: 'm', label: 'A letter remembers', type: 'select', v: 'num', opts: [['num', 'A number between its neighbours'], ['aft', 'The letter that it stands after']] }
    ],
    tips: [
      { t: 'Numbers between the neighbours. The words mix.', set: { t: 'AB', g: 1, a: 'cat', b: 'dog', m: 'num' }, play: true },
      { t: 'Each letter knows its left neighbour. The words stay whole.', set: { t: 'AB', g: 1, a: 'cat', b: 'dog', m: 'aft' }, play: true }
    ],
    code: {
      python: `# way 1: a number between the neighbours
@num place = (left.place + right.place) / 2
@nsort text = sorted(letters, key=(place, name))
# way 2: the letter to the left
@aft letter = Letter(name, after=left.name, char)
def walk(letter):
@walk     yield letter
@walk     for child in sorted(letters_after(letter)):
@walk         yield from walk(child)`
    },
    frames(p) {
      const T = [...String(p.t).trim()], W = (s, n) => { const v = [...String(s).trim()]; if (!v.length || v.length > 4 || v.includes(' ')) throw new Error(`Use 1 to 4 letters for ${n}.`); return v; };
      if (T.length < 1 || T.length > 4) throw new Error('Use 1 to 4 letters for the text before.');
      const g = Math.min(p.g, T.length), A = W(p.a, 'Asha'), B = W(p.b, 'Ben'), num = p.m === 'num', base = T.map((ch, i) => ({ ch, id: String(i + 1), pos: i + 1, note: num ? String(i + 1) : i ? 'after ' + i : 'first' }));
      const word = (w, n) => { let l = g; const r = g + 1; return w.map((ch, i) => { l = (l + r) / 2; return { ch, id: n + (i + 1), who: n, pos: l, note: num ? String(+l.toFixed(4)) : 'after ' + (i ? n + i : g) }; }); };
      const LA = word(A, 'a'), LB = word(B, 'b'), fr = [], put = (...w) => [...base.slice(0, g), ...w.flat(), ...base.slice(g)];
      const add = o => fr.push({ num, a: put(), b: put(), ...o });
      add({ say: `Both have the text ${T.join('')}. ${num ? 'Each letter carries a number.' : 'Each letter has a name and knows after which letter it stands.'}`, calc: base.map(x => `${x.ch}: ${x.note}`).join(', '), line: [] });
      A.forEach((ch, i) => add({ a: put(LA.slice(0, i + 1)), lit: LA[i].id, say: num ? `Asha types ${ch}. The middle between its neighbours is ${LA[i].note}.` : `Asha types ${ch}. It is called ${LA[i].id} and stands ${LA[i].note}.`, calc: num ? `(${i ? LA[i - 1].note : g} + ${g + 1}) ÷ 2 = ${LA[i].note}` : `${LA[i].id} = ${ch}, ${LA[i].note}`, line: num ? 'num' : 'aft' }));
      add({ a: put(LA), b: put(LB), lit: LB.map(x => x.id), say: num ? `Ben types ${B.join('')} into the same gap. He calculates in the same way and gets the same kind of numbers.` : `Ben types ${B.join('')} into the same gap. His first letter stands after ${g} too, and each other one after his own letter before.`, calc: LB.map(x => `${x.ch}: ${x.note}`).join(', '), line: num ? 'num' : 'aft' });
      const out = num ? [...base, ...LA, ...LB].sort((x, y) => x.pos - y.pos || (x.id < y.id ? -1 : 1)) : put(LA, LB), s = out.map(x => x.ch).join(''), whole = s.includes(A.join('') + B.join(''));
      const all = { a: put(LA), b: put(LB), out };
      add({ ...all, say: num ? 'Both are back, and every phone has all letters. It sorts them by their number. Equal numbers are sorted by name.' : 'Both are back, and every phone has all letters. It starts at the first letter and follows the arrows. If two letters stand after the same one, the names decide.', calc: s, line: num ? 'nsort' : 'walk' });
      add({ ...all, fin: true, whole, say: whole ? 'Both phones show the same, and both words can be read.' : 'Both phones show the same. Nobody wanted this text.', calc: `asha = ben = ${s}`, line: num ? 'nsort' : 'walk' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, row = (title, y, l) => { D.text(z.g, title, 14, y + 24, { s: 12.5, b: true, c: c.ink }); (l || []).forEach((x, i) => { const X = 116 + i * 45, lit = f.lit && [].concat(f.lit).includes(x.id), col = x.who === 'a' ? 'accent' : x.who === 'b' ? 'green' : null; MLZ.rr(z.g, X, y, 42, 52, 6, { fill: col ? FDZ.tint(z, col, lit ? 0.42 : 0.2) : c.surf, stroke: lit ? FDZ.col(z, col) : c.line, w: lit ? 2 : 1.2 }); D.text(z.g, x.ch, X + 21, y + 21, { a: 'center', s: 16, b: true, c: c.ink }); if (!f.num) D.text(z.g, x.id, X + 21, y + 34, { a: 'center', s: 9.5, b: true, c: c.ink }); D.text(z.g, x.note, X + 21, y + (f.num ? 41 : 46), { a: 'center', s: MLZ.fit(z.g, x.note, 38, 10, {}), c: c.ink }); }); };
      row('Asha, offline', 14, f.a); row('Ben, offline', 84, f.b);
      if (f.out) { D.line(z.g, 14, 152, 646, 152, c.line, 1.4); row('Both, later', 168, f.out); }
      if (f.fin) FDZ.banner(z, f.whole ? 'Same on both, words whole' : 'Same on both, words mixed', f.whole);
    }
  });
})();

/* =====================================================================================================
   8.4  Work in the tunnel
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdiaoffline', {
    title: 'Work in the tunnel',
    sub: 'A card has a title, a color and a day. Type what happens: asha.title=Milk, ben.color=red, off and on for the network of Asha. Ben is always online. The server gives each change a number.',
    ask: 'You come out of a tunnel with four changes. Which of them still count?',
    rule: 'SEND WHAT YOU DID, FETCH WHAT YOU MISSED',
    take: f => { const l = f[f.length - 1]; return `${l.log.length} change${l.log.length === 1 ? '' : 's'} on the server. ${l.wait.length ? `${l.wait.length} still wait${l.wait.length === 1 ? 's' : ''} in the phone of Asha.` : 'Phone and server show the same card.'}${l.over ? ` ${l.over} change${l.over === 1 ? ' was' : 's were'} replaced by a later one on the same field.` : ''}`; },
    W: 660, H: 350,
    params: [{ k: 'e', label: 'What happens', type: 'text', v: 'asha.title=Milk off asha.color=blue ben.color=red ben.day=Fri asha.title=Oats on' }],
    tips: [
      { t: 'Both change the color while Asha is in the tunnel.', set: { e: 'asha.title=Milk off asha.color=blue ben.color=red ben.day=Fri asha.title=Oats on' }, play: true },
      { t: 'Different fields. Nothing collides.', set: { e: 'off asha.title=Tea ben.color=red asha.day=Mon ben.color=green on' }, play: true },
      { t: 'Asha changes one field three times. Only the last one is sent.', set: { e: 'off asha.title=A asha.title=B asha.title=C on' }, play: true }
    ],
    code: {
      python: `def change(field, value):
@own     card[field] = value                  # on the screen at once
@own     waiting[field] = value               # the last one counts
def back_online():
@pull     for c in server.changes_after(have):
@skip         if c.field not in waiting:
@pull             card[c.field] = c.value
@pull         have = c.number
@push     for field, value in waiting.items():
@push         have = server.append(field, value)`
    },
    frames(p) {
      const v = String(p.e).trim().split(/\s+/).filter(Boolean); if (!v.length || v.length > 11) throw new Error('Type 1 to 11 events.');
      const ev = v.map(x => { if (/^(on|off)$/i.test(x)) return { k: x.toLowerCase() }; const q = /^(asha|ben)\.(title|color|day)=(\S{1,7})$/i.exec(x); if (!q) throw new Error('Write asha.title=Milk, ben.color=red, off or on. The fields are title, color and day, and a value has at most 7 letters.'); return { k: 'set', who: q[1].toLowerCase(), f: q[2].toLowerCase(), v: q[3] }; });
      if (ev.filter(x => x.k === 'set').length > 8) throw new Error('At most 8 changes, so that the picture stays readable.');
      const card = { title: 'Tea', color: 'white', day: 'Mon' }, srv = { ...card }, wait = {}, log = [], fr = []; let have = 0, on = true, over = 0;
      const add = o => fr.push({ card: { ...card }, srv: { ...srv }, wait: Object.entries(wait), log: log.slice(), have, on, over, ...o });
      const put = (who, f, val) => { log.push([log.length + 1, who, f, val]); srv[f] = val; return log.length; };
      add({ say: 'Phone and server show the same card.', calc: 'phone has up to 0', line: [] });
      ev.forEach(e => {
        if (e.k === 'off') { on = false; add({ say: 'Asha enters the tunnel. The app does not lock anything, she can go on working.', calc: `phone has up to ${have}`, line: [] }); return; }
        if (e.k === 'on') {
          if (on) { add({ say: 'Asha was online already.', calc: '', line: [] }); return; }
          on = true; const miss = log.slice(have), skip = miss.filter(c => wait[c[2]] !== undefined);
          miss.forEach(c => { if (wait[c[2]] === undefined) card[c[2]] = c[3]; }); have = log.length;
          add({ pull: true, say: miss.length ? `Out of the tunnel. First the phone fetches what it has missed: ${miss.map(c => 'no. ' + c[0]).join(', ')}.${skip.length ? ` The ${skip.map(c => c[2]).join(' and ')} of Asha stays on her screen, because her own change is still to be sent.` : ''}` : 'Out of the tunnel. Nothing was missed.', calc: `fetched: ${miss.length}, has up to ${have}`, line: skip.length ? ['pull', 'skip'] : 'pull' });
          const w = Object.entries(wait); over += new Set(skip.map(c => c[2])).size;
          w.forEach(([f, val]) => { have = put('asha', f, val); delete wait[f]; });
          add({ push: true, say: w.length ? `Then it sends its own ${w.length === 1 ? 'change' : w.length + ' changes'}. ${w.length === 1 ? 'It gets the next number, so it counts as the later one.' : 'They get the next numbers, so they count as the later ones.'}` : 'It has nothing to send.', calc: `sent: ${w.length}, has up to ${have}`, line: 'push' }); return;
        }
        if (e.who === 'ben') { put('ben', e.f, e.v); if (on) { card[e.f] = e.v; have = log.length; } add({ say: `Ben sets ${e.f} to ${e.v}. The server writes it down as no. ${log.length}.${on ? ' The phone of Asha gets it at once.' : ' Asha does not know it yet.'}`, calc: `no. ${log.length}: ${e.f} = ${e.v}`, line: on ? 'pull' : [] }); return; }
        card[e.f] = e.v;
        if (on) { have = put('asha', e.f, e.v); add({ say: `Asha sets ${e.f} to ${e.v}. It is on her screen at once, and the server writes it down as no. ${log.length}.`, calc: `no. ${log.length}: ${e.f} = ${e.v}`, line: ['own', 'push'] }); } else { const had = wait[e.f] !== undefined; wait[e.f] = e.v; add({ say: `In the tunnel Asha sets ${e.f} to ${e.v}. Her screen shows it, and it goes to the waiting list${had ? ' in place of her older one' : ''}.`, calc: `waiting: ${Object.keys(wait).join(', ')}`, line: 'own' }); }
      });
      const same = JSON.stringify(card) === JSON.stringify(srv);
      add({ fin: true, same, say: same ? 'The card is the same on both sides.' : 'Asha is still in the tunnel. The two cards differ, and this is allowed for a while.', calc: `title ${srv.title}, color ${srv.color}, day ${srv.day}`, line: [] });
      return fr;
    },
    paint(z, f) {
      const card = (o, w) => ['title', 'color', 'day'].map(k => [`${k}: ${o[k]}`, w && w.some(x => x[0] === k) ? 'gold' : null, false]);
      SDIA.list(z, 14, 20, 200, 'Phone of Asha', card(f.card, f.wait), { rows: 3, h: 25, on: true, col: f.on ? 'green' : 'red' });
      SDIA.list(z, 14, 142, 200, 'Waiting to be sent', f.wait.map(w => [`${w[0]} = ${w[1]}`, 'gold']), { rows: 3, h: 25, on: f.push, col: 'gold' });
      FDZ.node(z, 14, 258, 200, 34, f.on ? `online, has up to ${f.have}` : `no network, has up to ${f.have}`, '', { on: true, col: f.on ? 'green' : 'red' });
      SDIA.list(z, 236, 20, 212, 'Changes on the server', f.log.map(l => [`no. ${l[0]}   ${l[1]}: ${l[2]} = ${l[3]}`, l[0] > f.have ? null : l[1] === 'asha' ? 'accent' : 'green', false]), { rows: 8, h: 29, on: f.pull || f.push });
      SDIA.list(z, 470, 20, 176, 'Card on the server', card(f.srv), { rows: 3, h: 25 });
      if (f.fin) FDZ.banner(z, f.same ? 'The same card on both sides' : 'Different for now', f.same);
    }
  });
})();

/* =====================================================================================================
   8.4  Three lists of files
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdiatrees', {
    title: 'What happened while the laptop was closed',
    sub: 'Type files with their version, like plan:2. A file that is missing in a list has been deleted or was never there. The middle list is what both sides had when they last agreed.',
    ask: 'A file is here and not there. Was it made here, or deleted there?',
    rule: 'COMPARE BOTH SIDES WITH WHAT THEY LAST AGREED ON',
    take: f => { const l = f[f.length - 1]; return l.mid ? `${l.rows.length} file${l.rows.length === 1 ? '' : 's'}, and for each it was clear what to do.${l.conf ? ` ${l.conf} file${l.conf === 1 ? '' : 's'} had to be kept twice, because both sides had changed ${l.conf === 1 ? 'it' : 'them'}.` : ''}` : `Without the memory of the last agreement ${l.bad} file${l.bad === 1 ? ' was' : 's were'} treated wrongly.`; },
    W: 660, H: 350,
    params: [
      { k: 'b', label: 'Last agreed', type: 'text', v: 'plan:1 list:1 photo:1 old:1' },
      { k: 'l', label: 'Laptop now', type: 'text', v: 'plan:2 list:1 photo:1 song:1' },
      { k: 'r', label: 'Server now', type: 'text', v: 'plan:3 list:2 old:1' },
      { k: 'm', label: 'Use the middle list', type: 'check', v: true }
    ],
    tips: [
      { t: 'With the middle list every case is clear.', set: { b: 'plan:1 list:1 photo:1 old:1', l: 'plan:2 list:1 photo:1 song:1', r: 'plan:3 list:2 old:1', m: true }, play: true },
      { t: 'Without it, deleted files come back.', set: { b: 'plan:1 list:1 photo:1 old:1', l: 'plan:2 list:1 photo:1 song:1', r: 'plan:3 list:2 old:1', m: false }, play: true },
      { t: 'One side deleted what the other side improved.', set: { b: 'plan:1', l: 'plan:2', r: '', m: true }, play: true }
    ],
    code: {
      python: `def decide(agreed, laptop, server):
@same     if laptop == server: return "nothing"
@down     if laptop == agreed: return "take the server's"
@up     if server == agreed: return "send the laptop's"
@edit     if laptop is None or server is None:
@edit         return "keep the changed one"
@conf     return "keep both"`
    },
    frames(p) {
      const P = (s, n) => { const o = {}; const v = String(s).trim().split(/[\s,]+/).filter(Boolean); if (v.length > 6) throw new Error('At most 6 files in a list.'); v.forEach(x => { const q = /^([a-z]{1,7}):(\d{1,2})$/i.exec(x); if (!q) throw new Error(`Write files as plan:2 in the list "${n}".`); o[q[1].toLowerCase()] = +q[2]; }); return o; };
      const B = P(p.b, 'last agreed'), L = P(p.l, 'laptop'), R = P(p.r, 'server'), names = [...new Set([...Object.keys(B), ...Object.keys(L), ...Object.keys(R)])];
      if (!names.length) throw new Error('Type at least one file.'); if (names.length > 7) throw new Error('At most 7 different files.');
      const rows = names.map(n => ({ n, b: B[n], l: L[n], r: R[n] })), fr = []; let conf = 0, bad = 0; const v = x => x === undefined ? 'none' : 'v' + x;
      const right = q => q.l === q.r ? 'nothing' : q.l === q.b ? (q.r === undefined ? 'delete here' : 'download') : q.r === q.b ? (q.l === undefined ? 'delete there' : 'upload') : q.l === undefined || q.r === undefined ? 'keep the changed one' : 'keep both';
      const add = o => fr.push({ rows, mid: p.m, conf, bad, res: rows.map(q => q.res), ...o });
      add({ say: p.m ? 'The laptop opens and has three lists: its own files, those on the server, and what both had when they last agreed.' : 'The laptop opens and compares only two lists, its own and that of the server.', calc: `files: ${names.length}`, line: [] });
      rows.forEach((q, i) => {
        const ok = right(q); let say, line;
        if (p.m) {
          q.res = ok; if (ok === 'keep both') conf++;
          line = { nothing: 'same', download: 'down', 'delete here': 'down', upload: 'up', 'delete there': 'up', 'keep the changed one': 'edit', 'keep both': 'conf' }[ok];
          say = { nothing: 'Both sides are the same.', download: q.b === undefined ? 'It was not in the last agreement, so it is new on the server.' : 'The laptop did not touch it, so the change of the server counts.', 'delete here': 'The laptop still has the agreed version, so somebody deleted it on the server. It is deleted here too.', upload: q.b === undefined ? 'It was not in the last agreement, so it is new on the laptop.' : 'The server did not touch it, so the change of the laptop counts.', 'delete there': 'The server still has the agreed version, so it was deleted on the laptop. It is deleted there too.', 'keep the changed one': 'One side deleted it and the other side changed it. Work must not be lost, so the changed one stays.', 'keep both': 'Both sides changed it. No program can know which one is right, so the second one is kept as a copy with another name.' }[ok];
        } else {
          q.res = q.l === q.r ? 'nothing' : q.r === undefined ? 'upload' : q.l === undefined ? 'download' : 'keep both'; q.bad = q.res !== ok; if (q.bad) bad++;
          line = q.res === 'nothing' ? 'same' : []; say = q.res === 'nothing' ? 'Both sides are the same.' : q.res === 'keep both' ? (q.bad ? 'The versions differ. Without the middle list we cannot see that only one side changed it, so we make a copy that nobody needs.' : 'The versions differ, so we keep both.') : q.bad ? 'It is only on one side. It looks new, so it is copied. In truth it had been deleted, and now it is back.' : 'It is only on one side. It looks new, so it is copied, and that is right this time.';
        }
        add({ i, say: `${q.n}: ${say}`, calc: `${p.m ? v(q.b) + ' | ' : ''}${v(q.l)} | ${v(q.r)} → ${q.res}`, line });
      });
      add({ fin: true, say: p.m ? 'After this the middle list is written again, because both sides agree now.' : 'Some decisions were guesses.', calc: p.m ? `kept twice: ${conf}` : `wrong: ${bad}`, line: [] });
      return fr;
    },
    paint(z, f) {
      const c = z.col, X = [14, 150, 262, 374, 486], H = ['File', 'Last agreed', 'Laptop', 'Server', 'What to do'];
      H.forEach((h, i) => { if (i === 1 && !f.mid) return; D.text(z.g, h, X[i] + 8, 28, { s: 12.5, b: true, c: c.ink }); });
      f.rows.forEach((q, i) => {
        const y = 40 + i * 34, lit = f.i === i, col = r => r === 'keep both' || r === 'keep the changed one' ? 'gold' : r === 'nothing' ? null : /delete/.test(r) ? 'red' : 'green';
        MLZ.rr(z.g, 10, y, 640, 30, 6, { fill: lit ? FDZ.tint(z, 'accent', 0.14) : c.surf, stroke: lit ? FDZ.col(z, 'accent') : c.line, w: lit ? 1.8 : 1 });
        const cell = (t, k, tint) => { if (tint) MLZ.rr(z.g, X[k] + 2, y + 4, k === 4 ? 156 : 92, 22, 5, { fill: FDZ.tint(z, tint, 0.24), stroke: 'transparent' }); D.text(z.g, t, X[k] + 8, y + 20, { s: MLZ.fit(z.g, t, k === 4 ? 148 : 84, 12.5, {}), c: c.ink }); };
        const s = x => x === undefined ? 'not there' : 'version ' + x; cell(q.n, 0); if (f.mid) cell(s(q.b), 1); cell(s(q.l), 2, f.mid && q.l !== q.b ? 'accent' : null); cell(s(q.r), 3, f.mid && q.r !== q.b ? 'accent' : null);
        if (f.res[i]) cell(f.res[i] + (q.bad && f.fin ? '  (wrong)' : ''), 4, q.bad && f.fin ? 'red' : col(f.res[i]));
      });
      if (f.fin) FDZ.banner(z, f.mid ? 'Every case was clear' : `${f.bad} wrong guesses`, f.mid);
    }
  });
})();
