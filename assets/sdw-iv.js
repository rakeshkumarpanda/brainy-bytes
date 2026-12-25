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
