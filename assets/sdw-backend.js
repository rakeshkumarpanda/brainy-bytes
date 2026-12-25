/* ===== System Design, section 6 Backend engineering: animations of chapters 6.1 to 6.5 (API styles, realtime, login and
   identity, auth between services, multi tenancy). Chapters 6.6 to 6.9 use assets/sdw-backend2.js.
   Helpers: assets/sdwidgets.js (SDZ), assets/fdwidgets.js (FDZ) and SBZ below. =====

   SBZ.story()          builds the frames of a sequence diagram: m(from, to, text, o) adds an arrow (a note when from is to),
                        f(say, calc, line, side) closes a step, end(p) returns the frames. side is a list of boxes
                        {t: title, b: text, col, on, dim} for the right side
   SBZ.seq(z, f, lanes, o)   paints such a frame: lanes is [[key, name], ...], o.x1 the last lane, o.sx the left edge of the side
   SBZ.chip, label, words, ints, plural   small helpers ===== */
const SBZ = (() => {
  const { D } = MLZ;
  function chip(z, x, y, w, h, t, o = {}) {
    MLZ.rr(z.g, x, y, w, h, 5, { fill: o.col ? FDZ.tint(z, o.col, o.on ? 0.5 : 0.24) : z.col.surf, stroke: o.on ? FDZ.col(z, o.col || 'accent') : z.col.line, w: o.on ? 2.4 : 1, dash: o.dash });
    if (t !== '' && t !== undefined) D.text(z.g, String(t), x + w / 2, y + h / 2 + 1, { a: 'center', bl: 'middle', s: MLZ.fit(z.g, String(t), w - 6, o.s || 11.5, { b: true }), b: true, c: o.dim ? z.col.ink2 : z.col.ink });
    if (o.cut) { const c = z.col.red; D.line(z.g, x + 4, y + 4, x + w - 4, y + h - 4, c, 2); D.line(z.g, x + 4, y + h - 4, x + w - 4, y + 4, c, 2); }
  }
  const label = (z, t, x, y, o = {}) => D.text(z.g, t, x, y, { s: o.w ? MLZ.fit(z.g, t, o.w, o.s || 12, { b: o.b !== false }) : o.s || 12, b: o.b !== false, c: o.c || z.col.ink, a: o.a, bl: o.bl });
  const words = (s, name, max, len = 8) => {
    const a = String(s).split(/[\s,]+/).filter(Boolean).map(x => x.slice(0, len));
    if (!a.length) throw new Error(`${name}: type at least one.`);
    if (a.length > max) throw new Error(`${name}: at most ${max}, so that the picture stays readable.`);
    return a;
  };
  const ints = (s, name, lo, hi, max) => {
    const a = words(s, name, max).map(Number);
    if (a.some(x => !Number.isInteger(x) || x < lo || x > hi)) throw new Error(`${name}: type whole numbers from ${lo} to ${hi}, with spaces between them.`);
    return a;
  };
  const plural = (n, one, many) => `${n} ${n === 1 ? one : many || one + 's'}`;
  function story() {
    const fr = [], ms = []; let side = [];
    return {
      m(a, b, t, o = {}) { ms.push({ a, b, t, ...o, step: fr.length }); return this; },
      f(say, calc, line, s) { if (s) side = s; fr.push({ msgs: ms.slice(), side, say, calc, line, now: fr.length }); return this; },
      end(p) { return fr.map(f => Object.assign(f, { p: { ...p }, total: ms.length })); }
    };
  }
  function seq(z, f, lanes, o = {}) {
    const top = 8, bottom = z.H - 8, xs = SDZ.lanes(z, lanes.map(l => l[1]), o.x0 || 56, o.x1 || 420, top, bottom, { max: o.max || 104 });
    const at = {}; lanes.forEach((l, i) => { at[l[0]] = xs[i]; });
    const n = Math.max(o.min || 6, f.total), h = (bottom - top - 44) / n, gap = xs.length > 1 ? xs[1] - xs[0] : 100;
    f.msgs.forEach((m, i) => {
      const y = top + 44 + i * h, col = m.col || (m.step === f.now ? 'accent' : 'ink2');
      if (m.a === m.b) {
        const w = Math.min(o.note || Math.max(gap - 8, 96), 170), x = Math.max(4, Math.min(at[m.a] - w / 2, (o.sx || z.W) - w - 6));
        chip(z, x, y - 6, w, Math.min(22, h - 3), m.t, { col: m.col || (m.step === f.now ? 'accent' : 'teal'), on: m.step === f.now, s: 11 });
      } else SDZ.msg(z, at[m.a], at[m.b], y, y + Math.min(9, h / 3), m.t, { col, lost: m.lost, dash: m.dash });
    });
    if (o.sx) {
      const w = z.W - o.sx - 12, k = f.side.length, g = 8, bh = Math.min(o.sh || 92, (z.H - 20 - (k - 1) * g) / Math.max(1, k));
      f.side.forEach((s, i) => FDZ.node(z, o.sx, 12 + i * (bh + g), w, bh, s.t, s.b, { col: s.col, on: s.on, dim: s.dim, s: 11 }));
    }
    return at;
  }
  return { chip, label, words, ints, plural, story, seq };
})();

/* =====================================================================================================
   6.1  Turning pages while new things arrive: offset against cursor
   ===================================================================================================== */
(() => {
  CW.trace('sdapage', {
    title: 'Turning pages in a list that grows',
    sub: 'The newest order stands first. The reader takes page after page, and between two pages new orders come in at the front.',
    ask: 'You read a list page by page, and people keep adding to its front. How do you see every entry exactly once?',
    rule: 'OFFSET COUNTS FROM THE FRONT.  A CURSOR REMEMBERS THE LAST ENTRY YOU SAW',
    take: f => { const l = f[f.length - 1]; return l.twice ? `${SBZ.plural(l.twice, 'order was', 'orders were')} shown twice, because the front of the list had moved and the counting starts at the front.` : l.p.way === 'offset' ? 'With a list that stands still, counting from the front works. It only gets slower with each page.' : 'The cursor points at an order and not at a position. However many new ones arrive, the next page starts right behind the last one seen.'; },
    W: 660, H: 300,
    params: [
      { k: 'way', label: 'Way to turn the page', type: 'select', v: 'offset', opts: [['offset', 'offset: skip the first N'], ['cursor', 'cursor: after this one']] },
      { k: 'size', label: 'Orders on a page', min: 2, max: 4, v: 3 },
      { k: 'add', label: 'New orders between two pages', min: 0, max: 3, v: 1 }
    ],
    tips: [
      { t: 'Offset, and one new order arrives between the pages.', set: { way: 'offset', size: 3, add: 1 }, play: true },
      { t: 'The same with a cursor.', set: { way: 'cursor', size: 3, add: 1 }, play: true },
      { t: 'Offset, and the list stands still.', set: { way: 'offset', size: 3, add: 0 }, play: true },
      { t: 'Offset with three arrivals. A whole page comes twice.', set: { way: 'offset', size: 3, add: 3 }, play: true }
    ],
    code: { sql: `-- way 1
@off SELECT id FROM orders ORDER BY id DESC
@off2 LIMIT 3 OFFSET 3;        -- walk over 3, then take 3

-- way 2
@cur SELECT id FROM orders WHERE id < 7
@cur2 ORDER BY id DESC LIMIT 3;  -- jump to 7, then take 3` },
    frames(p) {
      let list = [9, 8, 7, 6, 5, 4, 3, 2, 1], next = 10, last = null, walked = 0; const seen = {}, fr = [];
      const push = o => fr.push({ list: list.slice(), seen: { ...seen }, walked, twice: Object.values(seen).filter(v => v > 1).length, p: { ...p }, last, ...o });
      push({ say: 'Nine orders are in the list. The newest, order 9, stands first.', calc: 'list: 9 to 1', line: '' });
      for (let g = 0; g < 3; g++) {
        const from = p.way === 'offset' ? g * p.size : last === null ? 0 : list.findIndex(x => x < last);
        if (from < 0 || from >= list.length) break;
        const got = list.slice(from, from + p.size), again = got.filter(x => seen[x]);
        got.forEach(x => { seen[x] = (seen[x] || 0) + 1; }); last = got[got.length - 1];
        const w = p.way === 'offset' ? from : 0; walked += w;
        push({ got, skip: w, from, say: p.way === 'offset' ? `Page ${g + 1} walks over ${from} orders and takes ${got.join(', ')}. ${again.length ? `The reader has seen ${again.join(' and ')} before.` : ''}` : `Page ${g + 1} ${g ? 'jumps behind the last order seen and' : 'starts at the front and'} takes ${got.join(', ')}. It remembers ${last}.`, calc: `page ${g + 1}: ${got.join(', ')}${again.length ? ', again: ' + again.join(', ') : ''}`, line: p.way === 'offset' ? ['off', 'off2'] : ['cur', 'cur2'] });
        if (g < 2 && p.add) { const neu = []; for (let i = 0; i < p.add; i++) { neu.push(next); list = [next++].concat(list); } push({ neu, say: `${SBZ.plural(p.add, 'new order arrives', 'new orders arrive')}. Every older order moves back by ${p.add}.`, calc: `new: ${neu.join(', ')}`, line: '' }); }
      }
      return fr;
    },
    paint(z, f) {
      const n = Math.max(9, f.list.length), w = z.W - 28, cw = w / Math.max(9, 9 + 2 * f.p.add);
      SBZ.label(z, 'The list, newest first', 14, 24);
      f.list.forEach((x, i) => {
        const X = 14 + i * cw, got = f.got && f.got.includes(x), v = f.seen[x] || 0;
        SBZ.chip(z, X, 36, cw - 5, 42, x, { col: v > 1 ? 'red' : got ? 'accent' : v ? 'green' : f.neu && f.neu.includes(x) ? 'orange' : undefined, on: got, s: 14 });
        if (f.skip && i < f.skip) SBZ.label(z, 'walk', X + (cw - 5) / 2, 94, { a: 'center', s: 10.5, b: false, c: z.col.ink2, w: cw - 4 });
      });
      if (f.p.way === 'cursor' && f.last && !f.got) { const i = f.list.indexOf(f.last); SBZ.label(z, 'cursor', 14 + i * cw + (cw - 5) / 2, 94, { a: 'center', s: 11, w: cw }); }
      SBZ.label(z, 'How often the reader has seen each order', 14, 130);
      const all = Object.keys(f.seen).map(Number).sort((a, b) => b - a);
      all.forEach((x, i) => { SBZ.chip(z, 14 + i * cw, 142, cw - 5, 40, `${f.seen[x]} ×`, { col: f.seen[x] > 1 ? 'red' : 'green' }); SBZ.label(z, 'order ' + x, 14 + i * cw + (cw - 5) / 2, 196, { a: 'center', s: 10.5, b: false, w: cw - 3 }); });
      if (!all.length) SBZ.label(z, 'nothing yet', 14, 164, { b: false, c: z.col.ink2 });
      FDZ.meter(z, 14, 226, w, 'walked over for nothing', f.walked, 9, { lw: 170, col: 'orange' });
      FDZ.meter(z, 14, 254, w, 'seen twice', f.twice, 6, { lw: 170, col: 'red' });
    }
  });
})();

/* =====================================================================================================
   6.1  Two editors and a version tag
   ===================================================================================================== */
(() => {
  CW.trace('sdaetag', {
    title: 'Two people change the same page',
    sub: 'Asha changes the text and Ben changes the title. Both opened the same version. Each save sends the whole page.',
    ask: 'Two people open the same page, and both press Save. Whose work is still there afterwards?',
    rule: 'IF-MATCH: SAVE ONLY IF THE PAGE IS STILL THE VERSION I HAVE SEEN',
    take: f => f[f.length - 1].lost ? 'Asha got a success and her text is gone. Nobody saw an error. This is a lost update.' : 'The second save was refused because the page had changed. Ben looked again, and both changes are there.',
    W: 660, H: 372,
    params: [
      { k: 'tag', label: 'The server', type: 'select', v: 'no', opts: [['no', 'takes every save'], ['yes', 'checks If-Match']] },
      { k: 'first', label: 'Saves first', type: 'select', v: 'a', opts: [['a', 'Asha'], ['b', 'Ben']] }
    ],
    tips: [
      { t: 'No check. The later save wins with an old copy of everything.', set: { tag: 'no', first: 'a' }, play: true },
      { t: 'With If-Match the second save is refused, and nothing is lost.', set: { tag: 'yes', first: 'a' }, play: true },
      { t: 'Turned round, Ben is first. Now Asha must look again.', set: { tag: 'yes', first: 'b' }, play: true }
    ],
    code: { text: `@get GET /pages/hours
@tag     200, ETag: "v1"

@put PUT /pages/hours
@if If-Match: "v1"

@ok     200, ETag: "v2"        the page was still v1
@no     412                    somebody was faster`, python: `@get page, tag = get("/pages/hours")
@tag # tag is "v1"

@put answer = put("/pages/hours", page,
@if              if_match=tag)
@ok if answer.status == 200: done()
@no if answer.status == 412: look_again()` },
    frames(p) {
      const s = SBZ.story(), A = { k: 'a', n: 'Asha', f: 'text' }, B = { k: 'b', n: 'Ben', f: 'title' }, one = p.first === 'a' ? A : B, two = p.first === 'a' ? B : A, chk = p.tag === 'yes';
      let v = 1; const page = { title: 'old', text: 'old' };
      const side = (o = {}) => [{ t: `Page on the server, v${v}`, b: `title: ${page.title}, text: ${page.text}`, col: o.bad ? 'red' : 'teal', on: true }, { t: 'Asha has', b: o.a || 'nothing yet', dim: !o.a }, { t: 'Ben has', b: o.b || 'nothing yet', dim: !o.b }];
      const old = 'v1, title: old, text: old', have = { a: old, b: old };
      s.m('a', 's', 'GET').m('s', 'a', 'page, ETag v1').f('Asha opens the page. The answer carries the name of this version, v1.', 'Asha: v1', ['get', 'tag'], side({ a: old }));
      s.m('b', 's', 'GET').m('s', 'b', 'page, ETag v1').f('Ben opens the same page and gets the same version.', 'Ben: v1', ['get', 'tag'], side(have));
      page[one.f] = 'new'; v = 2; have[one.k] = `v2, ${one.k === 'a' ? 'title: old, text: new' : 'title: new, text: old'}`;
      s.m(one.k, 's', chk ? 'PUT, If-Match v1' : 'PUT').m('s', one.k, '200, now v2', { col: 'green' }).f(`${one.n} saves a new ${one.f}. ${chk ? 'The page is still v1, so the save is accepted.' : 'The server takes it.'} The page is now v2.`, `${one.n}: ${chk ? 'v1 = v1, ' : ''}saved as v2`, chk ? ['put', 'if', 'ok'] : ['put', 'ok'], side(have));
      let lost = false;
      if (!chk) {
        page[one.f] = 'old'; page[two.f] = 'new'; v = 3; lost = true; have[two.k] = `v3, title: ${page.title}, text: ${page.text}`;
        s.m(two.k, 's', 'PUT').m('s', two.k, '200, now v3', { col: 'red' }).f(`${two.n} saves a new ${two.f}. The copy came from v1, so it still holds the old ${one.f}, and that overwrites the work of ${one.n}.`, `v3 has the old ${one.f}`, ['put', 'ok'], side({ ...have, bad: true }));
        s.m(one.k, 's', 'GET').m('s', one.k, 'page, v3', { col: 'red' }).f(`${one.n} opens the page later and finds the old ${one.f}. The server had answered 200 both times.`, 'one change lost', 'get', side({ ...have, bad: true }));
      } else {
        s.m(two.k, 's', 'PUT, If-Match v1').m('s', two.k, '412, it is v2', { col: 'red' }).f(`${two.n} saves with If-Match v1. The page is v2 by now, so the server refuses and changes nothing.`, `${two.n}: v1 is not v2, refused`, ['put', 'if', 'no'], side(have));
        have[two.k] = have[one.k];
        s.m(two.k, 's', 'GET').m('s', two.k, 'page, ETag v2').f(`${two.n} gets the page again and sees what ${one.n} has done.`, `${two.n}: v2`, ['get', 'tag'], side(have));
        page[two.f] = 'new'; v = 3; have[two.k] = 'v3, title: new, text: new';
        s.m(two.k, 's', 'PUT, If-Match v2').m('s', two.k, '200, now v3', { col: 'green' }).f(`${two.n} makes the change once more, on top of v2. Now both changes are in the page.`, 'v2 = v2, saved as v3', ['put', 'if', 'ok'], side(have));
      }
      return s.end(p).map(f => Object.assign(f, { lost }));
    },
    paint(z, f) { SBZ.seq(z, f, [['a', 'Asha'], ['s', 'Server'], ['b', 'Ben']], { x1: 400, sx: 462, sh: 104 }); }
  });
})();

/* =====================================================================================================
   6.1  Field by field, and the DataLoader that waits a moment
   ===================================================================================================== */
(() => {
  CW.trace('sdaloader', {
    title: 'Who wrote these books?',
    sub: 'One query has fetched the list of books. For each book the query also wants the author. Type the author number of each book.',
    ask: 'A page shows five books with their authors. How often must somebody walk to the database?',
    rule: 'COLLECT THE KEYS OF ONE MOMENT, THEN ASK ONCE FOR ALL OF THEM',
    take: f => { const l = f[f.length - 1]; return l.p.way === 'one' ? `${l.q} queries for one page, 1 for the list and 1 for each book. With 100 books it would be 101.` : `${l.q} queries, and it stays at ${l.q} with 100 books or 1,000.`; },
    W: 660, H: 330,
    params: [
      { k: 'keys', label: 'Author of each book', type: 'text', v: '3 1 3 2 1' },
      { k: 'way', label: 'Loading', type: 'select', v: 'one', opts: [['one', 'one by one'], ['loader', 'with a DataLoader']] }
    ],
    tips: [
      { t: 'One by one. Five books, six queries, and author 3 is fetched twice.', set: { keys: '3 1 3 2 1', way: 'one' }, play: true },
      { t: 'With a DataLoader the keys are collected first.', set: { keys: '3 1 3 2 1', way: 'loader' }, play: true },
      { t: 'Eight books with a DataLoader. Still two queries.', set: { keys: '1 2 3 4 5 6 7 8', way: 'loader' }, play: true }
    ],
    code: { python: `@list books = query("SELECT * FROM book LIMIT 5")

# one by one
@one book.author = query("... WHERE id = %s", key)

# DataLoader
@load def load(key):
@seen     if key in known: return known[key]
@wait     waiting.append(key)       # ask later
@flush authors = query("... WHERE id = ANY(%s)", waiting)
@back give_each_waiting_field_its_author()` },
    frames(p) {
      const ks = SBZ.ints(p.keys, 'Author of each book', 1, 9, 8), fr = [], got = ks.map(() => false), wait = []; let q = 1, log = ['list of books'];
      const push = o => fr.push({ ks, got: got.slice(), wait: wait.slice(), q, log: log.slice(), p: { ...p }, ...o });
      push({ say: `The first query fetches ${SBZ.plural(ks.length, 'book')}. Each book knows only the number of its author.`, calc: '1 query', line: 'list' });
      if (p.way === 'one') ks.forEach((k, i) => { q++; const again = ks.indexOf(k) < i; got[i] = true; log.push('author ' + k); push({ i, say: `Book ${i + 1} asks for author ${k}. A query goes to the database and comes back. ${again ? 'This author had been fetched before.' : ''}`, calc: `${q} queries`, line: 'one' }); });
      else {
        ks.forEach((k, i) => { const n = wait.includes(k); if (!n) wait.push(k); push({ i, say: n ? `Book ${i + 1} asks for author ${k}. That key is in the basket already, so it waits for the same answer.` : `Book ${i + 1} asks for author ${k}. The loader puts the key into its basket and sends nothing yet.`, calc: `basket: ${wait.join(', ')}`, line: n ? ['load', 'seen'] : ['load', 'wait'] }); });
        q++; log.push('authors ' + wait.join(', ')); push({ say: `All fields have asked. The loader now sends one query for authors ${wait.join(', ')}.`, calc: `${q} queries`, line: 'flush', hot: true });
        got.fill(true); push({ say: 'The answer is given out. Every book gets its author, in the order in which it asked.', calc: 'done', line: 'back' });
      }
      return fr;
    },
    paint(z, f) {
      const n = f.ks.length, w = z.W - 28, cw = w / Math.max(5, n);
      SBZ.label(z, 'Books and the author each one needs', 14, 22);
      f.ks.forEach((k, i) => FDZ.node(z, 14 + i * cw, 32, cw - 6, 64, `Book ${i + 1}`, f.got[i] ? `author ${k}, here` : `author ${k} ?`, { col: f.got[i] ? 'green' : undefined, on: f.i === i, s: 11 }));
      SBZ.label(z, f.p.way === 'one' ? 'No basket: each field asks for itself' : 'The basket of the loader', 14, 128);
      if (f.p.way === 'loader') { for (let i = 0; i < Math.max(5, f.wait.length); i++) SBZ.chip(z, 14 + i * cw, 138, cw - 6, 34, f.wait[i] !== undefined ? 'author ' + f.wait[i] : '', { col: f.wait[i] !== undefined ? (f.hot ? 'accent' : 'orange') : undefined, on: f.hot && f.wait[i] !== undefined, dash: f.wait[i] === undefined ? [3, 4] : undefined }); }
      SBZ.label(z, 'Queries that reached the database', 14, 204);
      const m = Math.max(5, f.log.length), qw = w / m;
      f.log.forEach((t, i) => SBZ.chip(z, 14 + i * qw, 214, qw - 6, 38, t, { col: i ? 'purple' : 'teal', on: i === f.log.length - 1, s: 11.5 }));
      FDZ.meter(z, 14, 278, w, 'queries', f.q, 9, { lw: 70, col: f.q > 2 ? 'red' : 'green' });
    }
  });
})();

/* =====================================================================================================
   6.1  A deadline that travels with the call
   ===================================================================================================== */
(() => {
  CW.trace('sdadeadline', {
    title: 'How much time is left?',
    sub: 'An app calls service A, A calls B, and B calls C. Each does its own work first. The app stops waiting when its deadline is over.',
    ask: 'Your patience ends after half a second. Who tells the third service in the row that nobody is waiting any more?',
    rule: 'PASS ON WHAT IS LEFT, NOT A NEW FULL AMOUNT',
    take: f => { const l = f[f.length - 1]; return l.waste ? `${l.waste} ms of work were done for a caller who had left. Under load this is work stolen from people who still wait.` : l.dead ? 'The time was not enough, and everybody stopped as soon as that was certain. No work was wasted.' : 'Everybody finished inside the deadline.'; },
    W: 660, H: 320,
    params: [
      { k: 'dl', label: 'Deadline of the app (ms)', min: 100, max: 1000, step: 50, v: 500 },
      { k: 'work', label: 'Work of A, B and C (ms)', type: 'text', v: '150 250 300' },
      { k: 'pass', label: 'Deadline passed on', type: 'select', v: 'no', opts: [['no', 'no, nobody knows it'], ['yes', 'yes, with every call']] }
    ],
    tips: [
      { t: 'The deadline is not passed on. C works for nobody.', set: { dl: 500, work: '150 250 300', pass: 'no' }, play: true },
      { t: 'It is passed on. C hears that 100 ms are left and stops there.', set: { dl: 500, work: '150 250 300', pass: 'yes' }, play: true },
      { t: 'Enough time for everybody.', set: { dl: 800, work: '150 250 300', pass: 'yes' }, play: true },
      { t: 'B alone takes too long. C is never called.', set: { dl: 300, work: '100 400 300', pass: 'yes' }, play: true }
    ],
    code: { python: `@start answer = a.call(request, timeout=0.5)

# inside a service
def handle(request, context):
@left     left = context.time_remaining()
@work     do_my_part()               # stop when left is used up
@next     next.call(request, timeout=left_now)

@dead # in the app, when the time is over
@dead2 raise DEADLINE_EXCEEDED` },
    frames(p) {
      const ws = SBZ.ints(p.work, 'Work of A, B and C', 10, 900, 3); if (ws.length !== 3) throw new Error('Work of A, B and C: type three numbers.');
      const N = ['A', 'B', 'C'], fr = [], bars = []; let t = 0, waste = 0, dead = false; const pass = p.pass === 'yes';
      const push = o => fr.push({ bars: bars.map(b => ({ ...b })), t, waste, dead, end: Math.max(p.dl, ws[0] + ws[1] + ws[2]), p: { ...p }, ...o });
      push({ say: `The app calls A and is willing to wait ${p.dl} ms.`, calc: `deadline ${p.dl} ms`, line: 'start' });
      for (let i = 0; i < 3; i++) {
        const left = p.dl - t;
        if (pass && left <= 0) { push({ say: `Service ${N[i]} is never called. ${N[i - 1]} knows that no time is left.`, calc: `${N[i]}: not called`, line: 'left' }); break; }
        const w = ws[i], use = pass ? Math.min(w, left) : w, from = t; t += use;
        const over = Math.max(0, t - Math.max(from, p.dl)); waste += pass ? 0 : over;
        bars.push({ i, from, to: t, cut: pass && use < w });
        if (t > p.dl || (pass && use < w)) dead = true;
        push({ i, say: `${N[i]} ${pass ? `hears that ${left} ms are left` : 'gets no deadline'} and works from ${from} to ${t} ms. ${pass && use < w ? `It needed ${w} ms, so it stops at the deadline.` : !pass && over ? `The app has given up at ${p.dl} ms, but ${N[i]} does not know that.` : ''}`, calc: `${N[i]}: ${from} + ${use} = ${t} ms`, line: pass ? ['left', 'work', 'next'] : ['work', 'next'] });
        if (pass && use < w) break;
      }
      push({ say: dead ? `The app got DEADLINE_EXCEEDED at ${p.dl} ms. ${waste ? `${waste} ms of work came after that.` : 'Nothing was done after that.'}` : `The answer reaches the app after ${t} ms.`, calc: dead ? `wasted: ${waste} ms` : `${t} ms of ${p.dl}`, line: dead ? ['dead', 'dead2'] : 'start', fin: true });
      return fr;
    },
    paint(z, f) {
      const x = 70, w = z.W - x - 24, X = ms => x + w * ms / f.end, dl = X(f.p.dl), N = ['Service A', 'Service B', 'Service C'];
      SBZ.label(z, 'App', 12, 46); SBZ.chip(z, x, 30, dl - x, 26, `waits ${f.p.dl} ms`, { col: f.fin && f.dead ? 'red' : 'cv', on: f.fin });
      N.forEach((n, i) => { const y = 76 + i * 52; SBZ.label(z, n, 12, y + 18, { s: 12, w: 54 }); MLZ.D.line(z.g, x, y + 32, x + w, y + 32, z.col.line, 1); });
      f.bars.forEach(b => { const y = 76 + b.i * 52, a = X(b.from), e = X(b.to), m = Math.min(e, Math.max(a, dl)), on = f.i === b.i; if (m - a > 1) SBZ.chip(z, a, y, m - a, 28, `${Math.min(b.to, Math.max(b.from, f.p.dl)) - b.from}`, { col: 'green', on }); if (e - m > 1) SBZ.chip(z, m, y, e - m, 28, `${b.to - Math.max(b.from, f.p.dl)}`, { col: 'red', on }); if (b.cut) SBZ.label(z, 'stops', e + 6, y + 18, { s: 11 }); });
      MLZ.D.line(z.g, dl, 22, dl, 236, z.col.red, 2, [5, 4]); SBZ.label(z, 'deadline', Math.min(dl, z.W - 34), 16, { a: 'center', s: 11, c: z.col.red });
      FDZ.meter(z, 14, 254, z.W - 28, 'time used (ms)', f.t, f.end, { lw: 130, col: 'teal' });
      FDZ.meter(z, 14, 282, z.W - 28, 'work for nobody (ms)', f.waste, f.end, { lw: 130, col: 'red' });
    }
  });
})();
