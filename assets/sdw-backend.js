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

/* =====================================================================================================
   6.2  How the news reaches the phone: short polling, long polling, a pushed stream
   ===================================================================================================== */
(() => {
  const W = { short: 'ask every few seconds', long: 'ask, and the server waits', push: 'one open stream' };
  CW.trace('sdrpoll', {
    title: 'Is there anything new?',
    sub: 'The time runs from left to right in seconds. Type the seconds in which something happens. Compare how late the phone learns it and how many requests it needs.',
    ask: 'Something happens on the server at a moment nobody can foresee. How does the phone find out?',
    rule: 'ASKING OFTEN IS EXPENSIVE, ASKING RARELY IS LATE.  LET THE QUESTION STAY OPEN',
    take: f => { const l = f[f.length - 1]; return l.p.way === 'short' ? `${SBZ.plural(l.reqs, 'request')} for ${SBZ.plural(l.ev.length, 'piece', 'pieces')} of news, ${l.empty} of them for nothing, and the news was up to ${l.max} s late.` : l.p.way === 'long' ? `${SBZ.plural(l.reqs, 'request')}, nearly one for each piece of news, and nothing came late.` : 'One request, and then the server writes whenever something happens.'; },
    W: 660, H: 300,
    params: [
      { k: 'way', label: 'The way', type: 'select', v: 'short', opts: Object.entries(W) },
      { k: 'ev', label: 'Something happens in second', type: 'text', v: '3 11 12' },
      { k: 'every', label: 'Pause between two questions (s)', min: 1, max: 8, v: 4 }
    ],
    tips: [
      { t: 'The phone asks every 4 seconds.', set: { way: 'short', ev: '3 11 12', every: 4 }, play: true },
      { t: 'It asks every second. The news is quick, and most answers are empty.', set: { way: 'short', ev: '3 11 12', every: 1 }, play: true },
      { t: 'Long polling. The question stays open until there is an answer.', set: { way: 'long', ev: '3 11 12', every: 4 }, play: true },
      { t: 'One stream for everything.', set: { way: 'push', ev: '3 11 12', every: 4 }, play: true }
    ],
    code: { python: `# short polling
@ask answer = get("/news?after=" + last)
@none sleep(4)                    # nothing new, ask later

# long polling
@hold wait_until(news > last, at_most=30)
@reply return news[last:]         # and the client asks again

# stream
@open stream = open("/events")
@write for event in stream: show(event)` },
    frames(p) {
      const T = 16, ev = [...new Set(SBZ.ints(p.ev, 'Seconds', 1, 15, 5))].sort((a, b) => a - b), fr = [], q = [], d = []; let seen = 0, empty = 0, reqs = 0;
      const snap = o => fr.push({ q: q.map(x => ({ ...x })), d: d.slice(), ev, reqs, empty, max: Math.max(0, ...d.map(x => x.at - x.ev)), p: { ...p }, ...o });
      if (p.way === 'short') {
        for (let t = 0; t <= T; t += p.every) {
          reqs++; const got = ev.filter(e => e <= t).slice(seen); seen += got.length; got.forEach(e => d.push({ ev: e, at: t })); if (!got.length) empty++;
          q.push({ a: t, b: t, ok: got.length > 0 }); snap({ t, say: got.length ? `Second ${t}. The phone asks and learns what happened in second ${got.join(' and ')}, ${got.map(e => t - e).join(' and ')} s late.` : `Second ${t}. The phone asks. The answer is: nothing new.`, calc: `${reqs} asked, ${empty} for nothing`, line: got.length ? 'ask' : ['ask', 'none'] });
        }
      } else {
        const long = p.way === 'long'; let a = 0; reqs = 1; q.push({ a: 0, b: 0, ok: true, open: true });
        snap({ t: 0, say: long ? 'The phone asks. There is nothing new, so the server keeps the question and does not answer yet.' : 'The phone opens one stream. The server keeps it open and says nothing yet.', calc: '1 request', line: long ? 'hold' : 'open' });
        ev.forEach(e => { q[q.length - 1].b = e; d.push({ ev: e, at: e }); if (long) { q[q.length - 1].open = false; } snap({ t: e, say: long ? `Second ${e}. Something happens, and the waiting question gets its answer at once.` : `Second ${e}. Something happens, and the server writes it into the open stream.`, calc: `second ${e}: 0 s late`, line: long ? 'reply' : 'write' }); if (long) { a = e; reqs++; q.push({ a, b: a, ok: true, open: true }); snap({ t: e, say: 'The phone asks again right away, and the new question waits.', calc: `${reqs} requests`, line: 'hold' }); } });
        q[q.length - 1].b = T; snap({ t: T, say: `Until second ${T} nothing more happens. One line stays open and costs almost nothing.`, calc: `${reqs} requests in all`, line: long ? 'hold' : 'open' });
      }
      return fr;
    },
    paint(z, f) {
      const x = 74, w = z.W - x - 24, X = t => x + w * t / 16;
      SBZ.label(z, 'Server', 12, 52); SBZ.label(z, 'Phone', 12, 172);
      MLZ.D.line(z.g, x, 48, x + w, 48, z.col.line, 2); MLZ.D.line(z.g, x, 168, x + w, 168, z.col.line, 2);
      for (let t = 0; t <= 16; t += 2) SBZ.label(z, String(t), X(t), 200, { a: 'center', s: 10.5, b: false, c: z.col.ink2 });
      f.ev.forEach(e => { if (e <= f.t) SBZ.chip(z, X(e) - 10, 18, 20, 20, '!', { col: 'orange', on: true }); });
      f.q.forEach(q => {
        if (q.b > q.a || q.open) { MLZ.rr(z.g, X(q.a), 100, Math.max(6, X(Math.min(q.b, Math.max(q.a, f.t))) - X(q.a)), 16, 6, { fill: FDZ.tint(z, 'accent', 0.4), stroke: FDZ.col(z, 'accent'), w: 1 }); MLZ.D.line(z.g, X(q.a), 168, X(q.a), 116, FDZ.col(z, 'accent'), 1.6); }
        else { const c = FDZ.col(z, q.ok ? 'green' : 'red'); MLZ.D.line(z.g, X(q.a), 168, X(q.a), 52, c, 2, q.ok ? undefined : [4, 3]); }
      });
      f.d.filter((d, i) => !f.d.slice(0, i).some(o => o.at === d.at)).forEach(d => { if (f.p.way !== 'short') MLZ.D.arrow(z.g, X(d.ev), 52, X(d.at), 160, FDZ.col(z, 'green'), 2); SBZ.chip(z, X(d.at) - 10, 172, 20, 14, d.at - d.ev ? '+' + (d.at - d.ev) : 'ok', { col: d.at - d.ev > 1 ? 'red' : 'green', s: 10 }); });
      FDZ.meter(z, 14, 222, z.W - 28, 'requests', f.reqs, 17, { lw: 130, col: 'accent' });
      FDZ.meter(z, 14, 246, z.W - 28, 'answers without news', f.empty, 17, { lw: 130, col: 'red' });
      FDZ.meter(z, 14, 270, z.W - 28, 'longest delay (s)', f.max, 8, { lw: 130, col: 'orange' });
    }
  });
})();

/* =====================================================================================================
   6.2  Gateways, rooms and the bus between them
   ===================================================================================================== */
(() => {
  CW.trace('sdrgate', {
    title: 'Three gateways and one message',
    sub: 'Each letter is a person with an open line to a gateway. The person A writes into the room. Type who sits at which gateway, capital letters are in the room and small ones are not.',
    ask: 'Asha and Ben talk in one room, but their phones are connected to different machines. How does the message cross over?',
    rule: 'A GATEWAY KNOWS ONLY ITS OWN LINES.  THE BUS CONNECTS THE GATEWAYS',
    take: f => { const l = f[f.length - 1]; return l.p.way === 'all' ? `Every message went to every gateway, and ${l.vain === 1 ? '1 of them had' : l.vain + ' of them had'} nobody in the room. With 200 gateways this is most of the work.` : 'Only gateways with a listener got a copy. Each copy is then handed out over many lines.'; },
    W: 660, H: 340,
    params: [
      { k: 'g1', label: 'Gateway 1', type: 'text', v: 'A c D' },
      { k: 'g2', label: 'Gateway 2', type: 'text', v: 'B E f' },
      { k: 'g3', label: 'Gateway 3', type: 'text', v: 'g h i' },
      { k: 'way', label: 'The bus', type: 'select', v: 'sub', opts: [['sub', 'only to gateways that subscribed'], ['all', 'to every gateway']] }
    ],
    tips: [
      { t: 'Gateway 3 has nobody in the room and hears nothing.', set: { g1: 'A c D', g2: 'B E f', g3: 'g h i', way: 'sub' }, play: true },
      { t: 'The same without subscriptions.', set: { g1: 'A c D', g2: 'B E f', g3: 'g h i', way: 'all' }, play: true },
      { t: 'A large room on all gateways. Now both ways are the same.', set: { g1: 'A B C D', g2: 'E F G H', g3: 'I J K L', way: 'sub' }, play: true }
    ],
    code: { python: `@sub if first_member_of(room):
@sub2     bus.subscribe(room)

@recv message = line.receive()
@pub bus.publish(room, message)

@hear for message in bus.listen():
@look     for line in my_lines[message.room]:
@send         line.queue(message)` },
    frames(p) {
      const G = [p.g1, p.g2, p.g3].map((s, i) => String(s).trim() ? SBZ.words(s, 'Gateway ' + (i + 1), 5, 1) : []); if (G.flat().some(c => !/[a-zA-Z]/.test(c))) throw new Error('Type single letters with spaces between them.');
      const src = G.findIndex(g => g.includes('A')); if (src < 0) throw new Error('Put the person A on one of the gateways.');
      const inR = g => g.filter(c => c === c.toUpperCase()), subs = G.map(g => inR(g).length > 0), to = G.map((g, i) => p.way === 'all' || subs[i]), fr = [], got = new Set(); let copies = 0, sent = 0;
      const vain = to.filter((t, i) => t && !subs[i]).length;
      const push = (say, calc, line, o = {}) => fr.push({ G, subs, to, src, got: new Set(got), copies, sent, vain, say, calc, line, p: { ...p }, ...o });
      push(`${SBZ.plural(subs.filter(Boolean).length, 'gateway has', 'gateways have')} people of the room. ${p.way === 'sub' ? 'Only they subscribe to it on the bus.' : 'Here the bus does not care about that.'}`, `room on: ${subs.map((s, i) => s ? 'g' + (i + 1) : '').filter(Boolean).join(', ')}`, ['sub', 'sub2'], { st: 0 });
      push(`A writes. The message travels over the open line to gateway ${src + 1}.`, 'A sends 1 message', 'recv', { st: 1 });
      push(`Gateway ${src + 1} does not know where the others are. It hands the message to the bus.`, 'published once', 'pub', { st: 2 });
      copies = to.filter(Boolean).length; push(`The bus gives a copy to ${SBZ.plural(copies, 'gateway')}.${vain ? ` ${vain === 1 ? 'One of them has' : vain + ' of them have'} no use for it.` : ''}`, `${copies} copies`, 'hear', { st: 3 });
      G.forEach((g, i) => { if (!to[i]) return; const r = inR(g).filter(c => c !== 'A'); r.forEach(c => got.add(c)); sent += r.length; push(r.length ? `Gateway ${i + 1} looks up its own lines and sends to ${r.join(', ')}.` : `Gateway ${i + 1} looks up its own lines and finds nobody ${i === src ? 'else ' : ''}in the room.`, `g${i + 1}: ${r.length} lines`, ['look', 'send'], { st: 4, at: i }); });
      return fr;
    },
    paint(z, f) {
      const w = (z.W - 28) / 3, by = 26;
      FDZ.node(z, 14, by, z.W - 28, 46, 'Bus, for example Redis', '', { col: 'purple', on: f.st === 2 || f.st === 3 });
      f.G.forEach((g, i) => {
        const x = 14 + i * w, cx = x + w / 2 - 6, on = (f.st === 1 && i === f.src) || f.at === i;
        FDZ.node(z, x + 4, 128, w - 14, 44, `Gateway ${i + 1}`, '', { col: f.subs[i] ? 'teal' : undefined, on });
        if (f.st === 2 && i === f.src) MLZ.D.arrow(z.g, cx - 30, 126, cx - 30, 76, FDZ.col(z, 'accent'), 2.4);
        if (f.st >= 3 && f.to[i]) MLZ.D.arrow(z.g, cx, 74, cx, 125, FDZ.col(z, f.subs[i] ? 'green' : 'red'), 2.4);
        else if (f.st <= 1 && f.p.way === 'sub' && f.subs[i]) { MLZ.D.line(z.g, cx, 74, cx, 126, z.col.ink2, 1.4, [4, 4]); SBZ.label(z, 'subscribed', cx + 6, 104, { s: 10.5, b: false, c: z.col.ink2 }); }
        const n = Math.max(3, g.length), cw = (w - 14) / n;
        g.forEach((c, k) => { const X = x + 4 + k * cw, inR = c === c.toUpperCase(), h = f.got.has(c), me = c === 'A'; MLZ.D.line(z.g, X + cw / 2 - 2, 174, X + cw / 2 - 2, 206, h ? FDZ.col(z, 'green') : me && f.st >= 1 ? FDZ.col(z, 'accent') : z.col.line, h || me ? 2.4 : 1.4); SBZ.chip(z, X, 208, cw - 5, 34, c, { col: h ? 'green' : me ? 'accent' : inR ? 'orange' : undefined, on: h || (me && f.st >= 1), s: 14, dim: !inR }); });
      });
      SBZ.label(z, 'capital: in the room, small: connected and somewhere else', 14, 262, { s: 11, b: false, c: z.col.ink2 });
      FDZ.meter(z, 14, 278, z.W - 28, 'copies on the bus', f.copies, 3, { lw: 130, col: 'purple' });
      FDZ.meter(z, 14, 304, z.W - 28, 'messages on lines', f.sent, 14, { lw: 130, col: 'green' });
    }
  });
})();

/* =====================================================================================================
   6.2  Presence: signs of life and patience
   ===================================================================================================== */
(() => {
  CW.trace('sdrpres', {
    title: 'Is Ben still there?',
    sub: 'His phone sends a sign of life in a fixed rhythm. In the tunnel nothing gets through. The server only knows how long the last sign is ago.',
    ask: 'A phone that loses its signal does not say goodbye. When may the server say that its owner is offline?',
    rule: 'OFFLINE = NO SIGN OF LIFE FOR LONGER THAN THE PATIENCE',
    take: f => { const l = f[f.length - 1]; return l.flips > 2 ? 'The patience was too short for such a tunnel. All friends saw Ben go and come back, and each change was a message to all of them.' : l.late ? `Nobody saw a flicker. The price is that a real goodbye would be noticed only ${l.p.pat} s after the last sign.` : 'The tunnel was longer than the patience, so Ben went offline once and came back once. That was the truth.'; },
    W: 660, H: 290,
    params: [
      { k: 'beat', label: 'A sign every (s)', min: 5, max: 20, step: 5, v: 10 },
      { k: 'pat', label: 'Patience (s)', min: 10, max: 60, step: 5, v: 15 },
      { k: 'gap', label: 'Tunnels, start and end (s)', type: 'text', v: '15 35 55 75' }
    ],
    tips: [
      { t: 'Little patience and two short tunnels. Ben flickers.', set: { beat: 10, pat: 15, gap: '15 35 55 75' }, play: true },
      { t: 'More patience than a tunnel is long.', set: { beat: 10, pat: 35, gap: '15 35 55 75' }, play: true },
      { t: 'One long tunnel. Ben really is offline for a while.', set: { beat: 10, pat: 30, gap: '25 85' }, play: true }
    ],
    code: { python: `@beat # every 10 seconds, from the phone
@beat2 last_sign[ben] = now()

# every few seconds, on the server
@chk if now() - last_sign[ben] > PATIENCE:
@off     tell_friends("Ben is offline")

@on # a sign from somebody who was offline
@on2 tell_friends("Ben is online")` },
    frames(p) {
      const a = SBZ.ints(p.gap, 'Tunnels', 0, 100, 6); if (a.length % 2) throw new Error('Tunnels: type pairs, a start and an end.');
      const G = []; for (let i = 0; i < a.length; i += 2) { if (a[i + 1] <= a[i]) throw new Error('Tunnels: the end must come after the start.'); G.push([a[i], a[i + 1]]); }
      const inG = t => G.some(g => t >= g[0] && t < g[1]), fr = [], beats = [], seg = [{ a: 0, on: true }]; let last = 0, on = true, flips = 0;
      const push = (t, say, calc, line) => fr.push({ t, beats: beats.slice(), seg: seg.map(s => ({ ...s })), last, on, flips, G, say, calc, line, p: { ...p }, late: flips === 0 });
      for (let t = 0; t <= 100; t += 5) {
        const due = t % p.beat === 0;
        if (on && t - last > p.pat) { on = false; flips++; seg[seg.length - 1].b = t; seg.push({ a: t, on: false }); push(t, `Second ${t}. The last sign is ${t - last} s ago, and the patience is ${p.pat} s. Ben is shown as offline.`, `${t} − ${last} = ${t - last} > ${p.pat}`, ['chk', 'off']); }
        if (due) {
          const ok = !inG(t); beats.push({ t, ok });
          if (ok) { const was = on; last = t; if (!on) { on = true; flips++; seg[seg.length - 1].b = t; seg.push({ a: t, on: true }); } push(t, was ? `Second ${t}. A sign of life arrives. The clock starts again.` : `Second ${t}. A sign of life arrives, and Ben is shown as online again.`, `last sign: ${t}`, was ? ['beat', 'beat2'] : ['beat2', 'on', 'on2']); }
          else push(t, `Second ${t}. The phone is in a tunnel, and its sign does not get through. ${on ? 'The server does not know that yet.' : ''}`, `silent for ${t - last} s`, 'chk');
        }
      }
      return fr;
    },
    paint(z, f) {
      const x = 78, w = z.W - x - 24, X = t => x + w * t / 100;
      SBZ.label(z, 'Signal', 12, 40); SBZ.label(z, 'Signs', 12, 92); SBZ.label(z, 'Friends see', 8, 146, { w: 66 });
      MLZ.rr(z.g, x, 26, w, 22, 5, { fill: FDZ.tint(z, 'green', 0.2), stroke: z.col.line, w: 1 });
      f.G.forEach(g => SBZ.chip(z, X(g[0]), 26, X(g[1]) - X(g[0]), 22, 'tunnel', { col: 'ink2', s: 11 }));
      MLZ.D.line(z.g, x, 88, x + w, 88, z.col.line, 1.4);
      f.beats.forEach(b => SBZ.chip(z, X(b.t) - 8, 79, 16, 18, '', { col: b.ok ? 'green' : 'red', cut: !b.ok }));
      f.seg.forEach(s => { const e = s.b ?? f.t; if (e > s.a || s.a === f.t) SBZ.chip(z, X(s.a), 130, Math.max(4, X(e) - X(s.a)), 26, e - s.a > 12 ? (s.on ? 'online' : 'offline') : '', { col: s.on ? 'green' : 'red' }); });
      MLZ.D.line(z.g, X(f.t), 18, X(f.t), 166, FDZ.col(z, 'accent'), 2);
      for (let t = 0; t <= 100; t += 20) SBZ.label(z, t + ' s', X(t), 182, { a: 'center', s: 10.5, b: false, c: z.col.ink2 });
      FDZ.meter(z, 14, 204, z.W - 28, 'silent for (s)', f.t - f.last, 60, { lw: 130, col: f.t - f.last > f.p.pat ? 'red' : 'teal' });
      FDZ.meter(z, 14, 230, z.W - 28, 'patience (s)', f.p.pat, 60, { lw: 130, col: 'orange' });
      FDZ.meter(z, 14, 256, z.W - 28, 'changes told to friends', f.flips, 6, { lw: 130, col: 'red' });
    }
  });
})();

/* =====================================================================================================
   6.2  Resume: numbers and a short memory
   ===================================================================================================== */
(() => {
  CW.trace('sdrresume', {
    title: 'Where was I?',
    sub: 'Each message of a user gets the next number. The server keeps only the newest few. The phone is offline for some messages and then comes back.',
    ask: 'Your phone was away for a moment. How does it get what it missed, without loading everything again?',
    rule: 'THE CLIENT SAYS THE LAST NUMBER IT HAS.  THE SERVER SENDS WHAT COMES AFTER',
    take: f => { const l = f[f.length - 1]; return l.p.way === 'none' ? `${SBZ.plural(l.lost, 'message')} disappeared, and neither side knows it.` : l.full ? 'The memory did not reach back far enough. The client loads the present state once and goes on from there.' : 'Only the missing messages were sent, in their order, and nothing came twice.'; },
    W: 660, H: 292,
    params: [
      { k: 'off', label: 'Offline after message', min: 1, max: 8, v: 3 },
      { k: 'miss', label: 'Messages while offline', min: 1, max: 8, v: 2 },
      { k: 'keep', label: 'Messages the server keeps', min: 1, max: 8, v: 4 },
      { k: 'way', label: 'When the phone returns', type: 'select', v: 'seq', opts: [['seq', 'it names its last number'], ['none', 'it just connects again']] }
    ],
    tips: [
      { t: 'Two messages are missed, and the server still has them.', set: { off: 3, miss: 2, keep: 4, way: 'seq' }, play: true },
      { t: 'The phone was away too long for this memory.', set: { off: 2, miss: 6, keep: 4, way: 'seq' }, play: true },
      { t: 'No numbers. The hole stays, and nobody notices it.', set: { off: 3, miss: 2, keep: 4, way: 'none' }, play: true }
    ],
    code: { python: `@add number = next_number(user)
@keep memory[user].append((number, message))   # keep the last 4
@send line.send(number, message)

# the phone comes back
@ask last = phone.last_number
@old if last + 1 < memory[user].oldest:
@full     send_present_state()
@re else:
@re2     send_all_after(last)` },
    frames(p) {
      const fr = [], phone = []; let n = 0, last = 0, on = true; const total = p.off + p.miss;
      const push = (say, calc, line, o = {}) => fr.push({ n, last, on, phone: phone.slice(), from: Math.max(1, n - p.keep + 1), total, say, calc, line, p: { ...p }, lost: 0, ...o });
      for (let i = 1; i <= p.off; i++) { n = i; last = i; phone.push(i); push(`Message ${i} gets the number ${i} and goes to the phone. The server keeps a copy.`, `phone has ${i}`, ['add', 'keep', 'send']); }
      on = false; push(`The line breaks. The last number on the phone is ${last}.`, `last = ${last}`, '');
      for (let i = p.off + 1; i <= total; i++) { n = i; push(`Message ${i} arrives. The phone is not there.${n - p.keep >= 1 ? ` The memory is full, so number ${n - p.keep} is forgotten.` : ' The server keeps a copy.'}`, `memory: ${Math.max(1, n - p.keep + 1)} to ${n}`, ['add', 'keep']); }
      on = true; const old = Math.max(1, n - p.keep + 1);
      if (p.way === 'none') { push('The phone connects again and tells nothing. The server believes that all is well and will send only what is new from now on.', `missing: ${p.off + 1} to ${total}`, 'ask', { lost: p.miss }); return fr; }
      push(`The phone is back and says that its last number is ${last}. The oldest number in the memory is ${old}.`, `${last} + 1 = ${last + 1}, oldest ${old}`, ['ask', 'old']);
      if (last + 1 < old) { push(`Number ${last + 1} is gone already, so the hole cannot be filled from the memory. The server sends the present state as a whole.`, 'load everything', ['old', 'full'], { full: true }); }
      else { for (let i = last + 1; i <= total; i++) phone.push(i); push(`The memory reaches back far enough. The server sends ${SBZ.plural(total - last, 'message')} from number ${last + 1} on.`, `sent: ${last + 1} to ${total}`, ['re', 're2'], { re: last }); }
      return fr;
    },
    paint(z, f) {
      const x = 14, w = z.W - 28, cw = w / Math.max(8, f.total);
      SBZ.label(z, 'Memory of the server', x, 24); SBZ.label(z, f.on ? 'Phone' : 'Phone, offline', x, 142, { c: f.on ? z.col.ink : z.col.red });
      for (let i = 1; i <= f.total; i++) {
        const X = x + (i - 1) * cw, made = i <= f.n, kept = made && i >= f.from, has = f.phone.includes(i);
        SBZ.chip(z, X, 36, cw - 5, 44, made ? i : '', { col: kept ? 'teal' : undefined, on: i === f.n && !f.on, dash: made ? undefined : [3, 4], cut: made && !kept, s: 14 });
        SBZ.chip(z, X, 154, cw - 5, 44, has ? i : made && f.lost ? '?' : '', { col: has ? (f.re && i > f.re ? 'accent' : 'green') : f.full && made ? 'orange' : f.lost && made ? 'red' : undefined, on: has && f.re && i > f.re, dash: has ? undefined : [3, 4], s: 14 });
        if (f.re && i > f.re) MLZ.D.arrow(z.g, X + cw / 2 - 2, 84, X + cw / 2 - 2, 148, FDZ.col(z, 'accent'), 2);
      }
      if (f.full) SBZ.chip(z, x + 60, 98, w - 120, 28, 'the present state as a whole', { col: 'orange', on: true });
      FDZ.meter(z, 14, 222, w, 'last number on the phone', f.phone.length ? f.phone[f.phone.length - 1] : 0, f.total, { lw: 160, col: 'green' });
      FDZ.meter(z, 14, 250, w, 'newest number', f.n, f.total, { lw: 160, col: 'teal' });
    }
  });
})();

/* =====================================================================================================
   6.3  Stored passwords: the same text, the salt, and the price of a guess
   ===================================================================================================== */
(() => {
  const WAY = { plain: 'as they are', fast: 'fast hash', salt: 'fast hash with a salt', slow: 'slow hash with a salt' };
  const fp = s => { let h = 2166136261; for (const c of s) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619) >>> 0; } return h.toString(16).padStart(8, '0').slice(0, 6); };
  CW.trace('sdisalt', {
    title: 'What a stolen table tells',
    sub: 'Four users and their stored passwords. We look at the table as somebody who found a lost backup, with a list of common passwords. The fingerprints here are toys of six signs.',
    ask: 'One day a copy of your user table will be in the wrong hands. How much work remains for the finder?',
    rule: 'A SALT MAKES EACH USER A SEPARATE JOB.  A SLOW HASH MAKES EACH TRY EXPENSIVE',
    take: f => { const l = f[f.length - 1]; return l.p.way === 'plain' ? 'Nothing had to be computed. Every account is open, here and wherever the same password is used.' : l.p.way === 'fast' ? `The list was computed once for all users, ${l.calcs} hashes, and it works for every company that stores passwords like this.` : l.p.way === 'salt' ? `Each user needs the whole list again, ${l.calcs} hashes here. That is better, but a fast hash can be computed billions of times in a second.` : `As many hashes as before, ${l.calcs}, but each now needs a noticeable time and a lot of memory. Weak passwords still fall, only much later.`; },
    W: 660, H: 312,
    params: [
      { k: 'way', label: 'Stored', type: 'select', v: 'fast', opts: Object.entries(WAY) },
      { k: 'pw', label: 'Passwords of the four', type: 'text', v: 'sunshine river42 sunshine tea-rain' },
      { k: 'list', label: 'List of common passwords', type: 'text', v: '123456 password sunshine' }
    ],
    tips: [
      { t: 'A fast hash. Two users have the same fingerprint.', set: { way: 'fast', pw: 'sunshine river42 sunshine tea-rain', list: '123456 password sunshine' }, play: true },
      { t: 'The same with a salt. The equal passwords look different now.', set: { way: 'salt', pw: 'sunshine river42 sunshine tea-rain', list: '123456 password sunshine' }, play: true },
      { t: 'Nobody uses a common password. The list finds nothing.', set: { way: 'slow', pw: 'mountain7 river42 lake-boat tea-rain', list: '123456 password sunshine' }, play: true }
    ],
    code: { python: `# without a salt
@fast stored = fast_hash(password)

# with a salt, one for each user
@salt salt = random_bytes(16)
@salt2 stored = salt + fast_hash(salt + password)

# with a salt and slow, this is the right way
@slow stored = argon2id(password)      # brings its own salt
@ver ok = argon2id_verify(stored, typed)` },
    frames(p) {
      const pw = SBZ.words(p.pw, 'Passwords', 4, 10), list = SBZ.words(p.list, 'List', 4, 10), names = ['asha', 'ben', 'carl', 'dev'].slice(0, pw.length), salts = ['9f3', 'c07', '51d', 'e82'];
      const st = pw.map((x, i) => p.way === 'plain' ? x : p.way === 'fast' ? fp(x) : salts[i] + ' ' + fp(salts[i] + x)), fr = [], found = []; let calcs = 0;
      const push = (say, calc, line, o = {}) => fr.push({ names, st, list, found: found.slice(), calcs, say, calc, line, p: { ...p }, ...o });
      const key = p.way === 'fast' ? 'fast' : p.way === 'salt' ? ['salt', 'salt2'] : p.way === 'slow' ? 'slow' : '';
      const same = st.findIndex((x, i) => st.indexOf(x) !== i);
      push(same >= 0 ? `Look at ${names[st.indexOf(st[same])]} and ${names[same]}. The stored texts are equal, so their passwords are equal, too.` : 'All stored texts are different. You cannot see whether two users have the same password.', `${names.length} users`, key, { same: same >= 0 ? st[same] : null });
      if (p.way === 'plain') { names.forEach((n, i) => found.push(i)); push('Nothing has to be guessed. The passwords stand there.', '0 hashes', ''); return fr; }
      if (p.way === 'fast') {
        list.forEach(w => { calcs++; const h = fp(w), hit = st.map((x, i) => x === h ? i : -1).filter(i => i >= 0); hit.forEach(i => found.push(i)); push(`The word ${w} becomes ${h}. ${hit.length ? `It fits ${hit.map(i => names[i]).join(' and ')} at once.` : 'Nobody has this one.'}`, `${calcs} hashes for all users`, 'fast', { word: w, h, hit }); });
      } else names.forEach((n, i) => {
        let hit = false; for (const w of list) { calcs++; if (fp(salts[i] + w) === st[i].split(' ')[1]) { hit = true; found.push(i); break; } }
        push(`For ${n} the list must be computed again with the salt ${salts[i]}. ${hit ? 'One word fits.' : 'No word fits.'}`, `${calcs} hashes so far`, key, { row: i, hit: hit ? [i] : [] });
      });
      return fr;
    },
    paint(z, f) {
      SBZ.label(z, 'The stolen table', 14, 24); SBZ.label(z, 'The list of the finder', 430, 24);
      f.names.forEach((n, i) => {
        const y = 36 + i * 42, open = f.found.includes(i), on = f.row === i || (f.hit && f.hit.includes(i));
        SBZ.chip(z, 14, y, 74, 34, n, { col: 'teal', s: 13 });
        SBZ.chip(z, 94, y, 210, 34, f.st[i], { col: f.same === f.st[i] ? 'orange' : on ? 'accent' : undefined, on: on || f.same === f.st[i], s: 14 });
        SBZ.chip(z, 310, y, 88, 34, open ? 'found' : 'safe so far', { col: open ? 'red' : 'green' });
      });
      f.list.forEach((w, i) => { const on = f.word === w; SBZ.chip(z, 430, 36 + i * 42, 104, 34, w, { col: on ? 'accent' : undefined, on, s: 13 }); if (f.p.way === 'fast') SBZ.chip(z, 540, 36 + i * 42, 104, 34, fp(w), { col: on ? 'accent' : undefined, on, s: 13 }); });
      const n = f.names.length * f.list.length, sec = { plain: 0, fast: 1, salt: 1, slow: 50 }[f.p.way];
      FDZ.meter(z, 14, 216, z.W - 28, 'hashes computed', f.calcs, n, { lw: 170, col: 'accent' });
      FDZ.meter(z, 14, 246, z.W - 28, 'cost of one hash (picture only)', sec, 50, { lw: 170, col: 'orange' });
      FDZ.meter(z, 14, 276, z.W - 28, 'accounts found', f.found.length, f.names.length, { lw: 170, col: 'red' });
    }
  });
})();

/* =====================================================================================================
   6.3  A session on the server against a signed token: the logout
   ===================================================================================================== */
(() => {
  CW.trace('sdisess', {
    title: 'Number or token: who knows about the logout?',
    sub: 'Asha uses three services and logs out in the middle. Somebody has a copy of what her browser sends, and goes on trying.',
    ask: 'After the logout, how long does a stolen copy still open doors?',
    rule: 'A SESSION IS LOOKED UP, SO IT CAN BE DELETED.  A TOKEN IS CHECKED, SO IT LIVES UNTIL ITS END',
    take: f => { const l = f[f.length - 1]; return l.p.way === 'sess' ? `The copy was useless from the first try after the logout. The price was ${SBZ.plural(l.looks, 'question')} to the store, one for each request.` : l.bad ? `The copy worked ${l.bad} more ${l.bad === 1 ? 'time' : 'times'} after the logout. A shorter life makes this window smaller.` : 'The token was so short lived that the copy was dead when it was tried.'; },
    W: 660, H: 300,
    params: [
      { k: 'way', label: 'The browser holds', type: 'select', v: 'jwt', opts: [['sess', 'a session number'], ['jwt', 'a signed token']] },
      { k: 'ttl', label: 'Life of the token (min)', min: 5, max: 60, step: 5, v: 40 },
      { k: 'out', label: 'Logout after (min)', min: 5, max: 50, step: 5, v: 15 }
    ],
    tips: [
      { t: 'A token that lives 40 minutes, and a logout after 15.', set: { way: 'jwt', ttl: 40, out: 15 }, play: true },
      { t: 'The same with a session number.', set: { way: 'sess', ttl: 40, out: 15 }, play: true },
      { t: 'A token that lives only 5 minutes and is renewed.', set: { way: 'jwt', ttl: 5, out: 15 }, play: true }
    ],
    code: { python: `# session number
@look user = store.get(number)          # one question each time
@none if user is None: return 401

# signed token
@seal if not seal_is_right(token): return 401
@exp if now >= token.expires: return 401

# logout
@del store.delete(number)
@cook browser.delete_cookie()` },
    frames(p) {
      const fr = [], ev = []; let looks = 0, bad = 0, gone = false;
      const push = (t, say, calc, line) => fr.push({ t, ev: ev.map(e => ({ ...e })), looks, bad, gone, say, calc, line, p: { ...p } });
      for (let t = 0; t <= 60; t += 5) {
        if (t === p.out) { gone = true; ev.push({ t, who: 0, k: 'out' }); push(t, p.way === 'sess' ? `Minute ${t}. Asha logs out. The server deletes the number from its store.` : `Minute ${t}. Asha logs out. Her browser forgets the token, but no service hears about it.`, `logout at ${t}`, p.way === 'sess' ? ['del', 'cook'] : 'cook'); continue; }
        if (t % 10 && t !== p.out + 5) continue;
        if (t < p.out) {
          looks += p.way === 'sess' ? 1 : 0; ev.push({ t, who: 0, k: 'ok' });
          push(t, p.way === 'sess' ? `Minute ${t}. Asha sends her number. The service asks the store who this is.` : `Minute ${t}. Asha sends her token. The service checks the seal and the end, and asks nobody.${t && p.ttl <= 10 ? ' Her app has fetched a new one in the meantime.' : ''}`, p.way === 'sess' ? `${looks} looked up` : '0 looked up', p.way === 'sess' ? 'look' : ['seal', 'exp']);
        } else {
          const end = p.ttl > p.out ? p.ttl : Math.ceil(p.out / p.ttl) * p.ttl, ok = p.way === 'jwt' && t < end;
          looks += p.way === 'sess' ? 1 : 0; bad += ok ? 1 : 0; ev.push({ t, who: 1, k: ok ? 'bad' : 'no' });
          push(t, ok ? `Minute ${t}. The copy is tried. The seal is right and the token ends only at minute ${end}, so the door opens.` : p.way === 'sess' ? `Minute ${t}. The copy is tried. The store does not know this number any more.` : `Minute ${t}. The copy is tried. The token ended at minute ${end}.`, ok ? `${t} < ${end}: accepted` : 'refused', p.way === 'sess' ? ['look', 'none'] : 'exp');
        }
      }
      return fr;
    },
    paint(z, f) {
      const x = 90, w = z.W - x - 26, X = t => x + w * t / 60;
      SBZ.label(z, 'Asha', 14, 62); SBZ.label(z, 'The copy', 14, 122); SBZ.label(z, f.p.way === 'sess' ? 'Store' : 'Token', 14, 176);
      [58, 118].forEach(y => MLZ.D.line(z.g, x, y, x + w, y, z.col.line, 1.6));
      if (f.gone) { MLZ.D.line(z.g, X(f.p.out), 24, X(f.p.out), 192, FDZ.col(z, 'orange'), 2, [5, 4]); SBZ.label(z, 'logout', X(f.p.out) + 5, 26, { s: 11 }); }
      f.ev.forEach(e => { const t = { ok: 'ok', out: 'bye', bad: 'open', no: '401' }[e.k]; SBZ.chip(z, X(e.t) - 19, e.who ? 105 : 45, 38, 26, t, { col: { ok: 'green', out: 'orange', bad: 'red', no: 'teal' }[e.k], on: e.t === f.t, s: 12 }); });
      if (f.p.way === 'sess') { const e = f.gone ? f.p.out : f.t; SBZ.chip(z, x, 160, Math.max(8, X(e) - x), 24, e > 8 ? 'number is known' : '', { col: 'green' }); if (f.gone) SBZ.chip(z, X(e) + 3, 160, Math.max(4, x + w - X(e) - 3), 24, 'deleted', {}); }
      else for (let a = 0; a < 60; a += f.p.ttl) { if (a >= f.p.out && a > 0) break; if (f.p.ttl > f.p.out && a) break; SBZ.chip(z, X(a), 160, X(Math.min(60, a + f.p.ttl)) - X(a) - 2, 24, f.p.ttl > 10 ? 'seal is right until ' + (a + f.p.ttl) : '', { col: 'purple' }); }
      for (let t = 0; t <= 60; t += 10) SBZ.label(z, String(t), X(t), 208, { a: 'center', s: 10.5, b: false, c: z.col.ink2 });
      FDZ.meter(z, 14, 228, z.W - 28, 'questions to the store', f.looks, 12, { lw: 160, col: 'accent' });
      FDZ.meter(z, 14, 258, z.W - 28, 'doors opened by the copy', f.bad, 6, { lw: 160, col: 'red' });
    }
  });
})();

/* =====================================================================================================
   6.3  What a receiver checks in a signed token
   ===================================================================================================== */
(() => {
  CW.trace('sdijwt', {
    title: 'Five questions to a token',
    sub: 'The orders service receives a token and asks its questions in a fixed order. Change the token and see which question stops it. One left out question is enough to let it in.',
    ask: 'A stranger shows you a letter with a seal. What do you check before you believe a word of it?',
    rule: 'METHOD, SEAL, SENDER, RECEIVER, TIME.  THEN READ THE NAME',
    take: f => { const l = f[f.length - 1]; return l.stop >= 0 ? `It stopped at question ${l.stop + 1}. Every later question was not asked any more.` : l.hole ? 'It was let in although something was wrong with it, because nobody asked. Such a hole makes no error message.' : 'All answers were right, so the service may now believe the name.'; },
    W: 660, H: 312,
    params: [
      { k: 'tok', label: 'The token', type: 'select', v: 'aud', opts: [['ok', 'an honest one'], ['alg', 'says: I need no seal'], ['chg', 'the name was changed'], ['iss', 'from another login server'], ['aud', 'made for the photo app'], ['exp', 'from yesterday']] },
      { k: 'skip', label: 'The service forgets to ask', type: 'select', v: 'none', opts: [['none', 'nothing'], ['0', 'the method'], ['1', 'the seal'], ['2', 'the sender'], ['3', 'the receiver'], ['4', 'the time']] }
    ],
    tips: [
      { t: 'A real token, but made for another service.', set: { tok: 'aud', skip: 'none' }, play: true },
      { t: 'The same, and the service forgets to ask for the receiver.', set: { tok: 'aud', skip: '3' }, play: true },
      { t: 'A changed name. The seal does not fit any more.', set: { tok: 'chg', skip: 'none' }, play: true }
    ],
    code: { python: `@q0 if token.alg != "RS256": refuse()
@q1 if not seal_fits(token, key): refuse()
@q2 if token.iss != "login.example": refuse()
@q3 if token.aud != "orders": refuse()
@q4 if now >= token.exp: refuse()
@yes user = token.sub` },
    frames(p) {
      const bad = { ok: [], alg: [0, 1], chg: [1], iss: [2], aud: [3], exp: [4] }[p.tok];
      const T = { alg: p.tok === 'alg' ? 'none' : 'RS256', iss: p.tok === 'iss' ? 'other.example' : 'login.example', aud: p.tok === 'aud' ? 'photos' : 'orders', sub: p.tok === 'chg' ? 'root' : 'asha', exp: p.tok === 'exp' ? 'yesterday' : 'in 10 min', sig: p.tok === 'alg' ? 'empty' : p.tok === 'chg' ? 'of the old text' : 'fits' };
      const Q = ['Is it the method we use?', 'Does the seal fit?', 'Is it from our login server?', 'Is it made for us?', 'Is it still valid?'], A = [T.alg, T.sig, T.iss, T.aud, T.exp], fr = [], st = ['', '', '', '', '']; const skip = p.skip === 'none' ? -1 : +p.skip;
      const push = (say, calc, line, o = {}) => fr.push({ T, Q, A, st: st.slice(), stop: -1, hole: false, say, calc, line, p: { ...p }, ...o });
      push('The token arrives. Until all questions are answered, its content is only a claim.', `it says: ${T.sub}`, '');
      for (let i = 0; i < 5; i++) {
        if (i === skip) { st[i] = 'skip'; push(`Question ${i + 1} is not asked. The programmer has forgotten it.`, 'not asked', '', { at: i }); continue; }
        if (bad.includes(i)) { st[i] = 'no'; push(`${Q[i]} It says ${A[i]}. The service refuses and stops here.`, `401 at question ${i + 1}`, 'q' + i, { at: i, stop: i }); return fr; }
        st[i] = 'ok'; push(`${Q[i]} Yes, it says ${A[i]}.`, `${i + 1} of 5`, 'q' + i, { at: i });
      }
      push(bad.length ? `Nobody has noticed the fault. The service now believes that this is ${T.sub}.` : `All five are right. The service believes that this is ${T.sub}.`, `user = ${T.sub}`, 'yes', { hole: bad.length > 0, done: true });
      return fr;
    },
    paint(z, f) {
      SBZ.label(z, 'The token', 14, 24);
      FDZ.node(z, 14, 34, 220, 52, 'Head', `method: ${f.T.alg}`, { col: 'accent', on: f.at === 0 });
      FDZ.node(z, 14, 94, 220, 126, 'Content', '', { col: 'teal', on: f.at > 1 });
      [['iss', f.T.iss, 2], ['aud', f.T.aud, 3], ['exp', f.T.exp, 4], ['sub', f.T.sub, 9]].forEach((r, i) => SBZ.label(z, `${r[0]}: ${r[1]}`, 26, 136 + i * 22, { s: 12.5, b: r[2] === f.at || (f.done && r[2] === 9), c: r[2] === f.at ? FDZ.col(z, 'accent') : z.col.ink }));
      FDZ.node(z, 14, 228, 220, 52, 'Seal', f.T.sig, { col: 'purple', on: f.at === 1 });
      SBZ.label(z, 'The questions of the service', 262, 24);
      f.Q.forEach((q, i) => { const s = f.st[i], y = 34 + i * 42; SBZ.chip(z, 262, y, 290, 34, `${i + 1}  ${q}`, { col: s === 'ok' ? 'green' : s === 'no' ? 'red' : s === 'skip' ? 'orange' : undefined, on: f.at === i, s: 13 }); SBZ.chip(z, 558, y, 86, 34, { ok: 'yes', no: 'no', skip: 'not asked' }[s] || '', { col: s === 'ok' ? 'green' : s === 'no' ? 'red' : s === 'skip' ? 'orange' : undefined }); });
      if (f.stop >= 0) SBZ.chip(z, 262, 248, 382, 34, '401, please log in', { col: 'red', on: true, s: 14 });
      else if (f.done) SBZ.chip(z, 262, 248, 382, 34, `hello ${f.T.sub}`, { col: f.hole ? 'red' : 'green', on: true, s: 14 });
    }
  });
})();

/* =====================================================================================================
   6.3  OAuth 2.0: the code flow with PKCE
   ===================================================================================================== */
(() => {
  CW.trace('sdioauth', {
    title: 'A print shop gets your photos, not your password',
    sub: 'The browser of Asha, the print shop, the login server and the photo server. Watch who sees the code, who sees the token and who sees the password.',
    ask: 'Asha wants the print shop to fetch three photos. How does it get in without her password, and without everything else?',
    rule: 'THE BROWSER CARRIES ONLY A CODE.  THE CODE IS WORTH NOTHING WITHOUT THE SECRET OF THE ONE WHO ASKED',
    take: f => { const l = f[f.length - 1]; return l.p.who === 'ok' ? 'The password was typed only at the login server. The browser saw a code that works once, and the token went from server to server.' : l.p.pkce === 'on' ? 'The copy of the code was useless, because the login server wants to see the secret behind the fingerprint, and only the print shop has it.' : 'Without PKCE the code alone was enough, and the wrong one got the token.'; },
    W: 660, H: 380,
    params: [
      { k: 'who', label: 'The code reaches', type: 'select', v: 'ok', opts: [['ok', 'only the print shop'], ['steal', 'also somebody who copied it']] },
      { k: 'pkce', label: 'PKCE', type: 'select', v: 'on', opts: [['on', 'on'], ['off', 'off']] }
    ],
    tips: [
      { t: 'The whole way, with nobody disturbing it.', set: { who: 'ok', pkce: 'on' }, play: true },
      { t: 'Somebody copies the code from the address line. PKCE stops him.', set: { who: 'steal', pkce: 'on' }, play: true },
      { t: 'The same without PKCE.', set: { who: 'steal', pkce: 'off' }, play: true }
    ],
    code: { python: `# print shop, before it sends the browser away
@ver verifier = random_text()
@chal challenge = sha256(verifier)

# login server, after Asha has said yes
@code codes[code] = challenge

# login server, when somebody brings the code
@swap if sha256(verifier) != codes.pop(code):
@no     return "invalid_grant"
@tok return access_token` },
    frames(p) {
      const s = SBZ.story(), on = p.pkce === 'on', V = on ? 'k7Q' : '', C = '#3f';
      const side = (o) => [{ t: 'Print shop knows', b: o.shop, col: 'teal', on: o.a === 's' }, { t: 'Login server knows', b: o.auth, col: 'purple', on: o.a === 'l' }, { t: p.who === 'steal' ? 'The thief has' : 'Browser has seen', b: o.br, col: p.who === 'steal' ? 'red' : 'accent', on: o.a === 'b' }];
      const none = p.who === 'steal' ? 'nothing' : 'no secret';
      s.m('b', 's', 'print my photos').m('s', 's', on ? `secret ${V}` : 'no secret').f(on ? `Asha clicks on print. The shop thinks of a secret, ${V}, and computes its fingerprint, ${C}.` : 'Asha clicks on print. The shop takes no precautions.', on ? `sha256(${V}) = ${C}` : 'no PKCE', on ? ['ver', 'chal'] : '', side({ shop: on ? `secret ${V}` : 'nothing', auth: 'password of Asha', br: none, a: 's' }));
      s.m('s', 'b', 'go to the login').m('b', 'l', on ? `print shop, ${C}` : 'print shop').f(`The shop sends the browser to the login server.${on ? ' Only the fingerprint travels along.' : ''}`, 'scope: photos.read', '', side({ shop: on ? `secret ${V}` : 'nothing', auth: on ? `fingerprint ${C}` : 'print shop asks', br: p.who === 'steal' ? 'nothing' : on ? `fingerprint ${C}` : 'no secret', a: 'l' }));
      s.m('b', 'l', 'password, yes').f('Asha types her password at the login server and reads what the shop wants. She agrees to the photos only.', 'typed only here', '');
      s.m('l', 'b', 'code 48').m('b', p.who === 'steal' ? 'b' : 's', p.who === 'steal' ? 'copied!' : 'code 48', p.who === 'steal' ? { col: 'red' } : {}).f(p.who === 'steal' ? 'The login server sends the browser back with a code. A bad extension reads the address line and is quicker than the shop.' : 'The login server sends the browser back to the shop. A short lived code stands in the address.', 'code = 48', 'code', side({ shop: on ? `secret ${V}` : 'nothing', auth: on ? `48 belongs to ${C}` : '48 is waiting', br: p.who === 'steal' ? 'code 48' : 'code 48', a: 'b' }));
      if (p.who === 'ok') {
        s.m('s', 'l', on ? `48 and ${V}` : 'code 48').m('l', 's', 'token', { col: 'green' }).f(on ? `The shop shows the code and the secret on a direct line. The login server computes the fingerprint of ${V}, finds ${C}, and gives the token.` : 'The shop swaps the code for a token on a direct line.', on ? `sha256(${V}) = ${C}, equal` : 'code is known', ['swap', 'tok'], side({ shop: 'the token', auth: '48 is used up', br: 'code 48, used up', a: 's' }));
        s.m('s', 'p', 'token').m('p', 's', '3 photos', { col: 'green' }).f('The photo server checks the token. It opens the photos and nothing else, and only for some minutes.', 'scope: photos.read', '');
      } else {
        s.m('b', 'l', on ? '48 and ???' : 'code 48', { col: 'red' }).f('Now he brings the code to the login server himself.', on ? 'he must show the secret' : 'the code is enough', 'swap', side({ shop: on ? `secret ${V}` : 'nothing', auth: on ? `48 belongs to ${C}` : '48 is waiting', br: 'code 48', a: 'l' }));
        if (on) s.m('l', 'b', 'invalid_grant', { col: 'green' }).f(`He does not know ${V}. From the fingerprint ${C} nobody can compute it. The code is thrown away.`, `sha256(???) ≠ ${C}`, 'no', side({ shop: `secret ${V}`, auth: '48 is dead', br: 'a dead code', a: 'l' }));
        else s.m('l', 'b', 'token', { col: 'red' }).m('b', 'p', 'token', { col: 'red' }).f('The login server has nothing to compare. It gives him the token, and he reads the photos.', 'nobody asked', 'tok', side({ shop: 'nothing', auth: '48 is used up', br: 'the token', a: 'b' }));
      }
      return s.end(p);
    },
    paint(z, f) { SBZ.seq(z, f, [['b', 'Browser'], ['s', 'Print shop'], ['l', 'Login'], ['p', 'Photos']], { x0: 48, x1: 420, sx: 480, max: 88 }); }
  });
})();

/* =====================================================================================================
   6.4  Where a check stands and which mistake it catches
   ===================================================================================================== */
(() => {
  const REQ = { own: ['Asha reads her order 1', 1, 0], foreign: ['Asha reads order 2 of Ben', 1, 2], anon: ['somebody without a login', 0, 1], inside: ['a machine inside calls directly', 0, 3] };
  CW.trace('sdhwhere', {
    title: 'Three doors in a row',
    sub: 'A request goes through the gateway to the service and to the data. Each place can ask its own question. Switch questions off and see who gets through.',
    ask: 'The gateway checks every login. Why is this not enough?',
    rule: 'THE GATEWAY KNOWS WHO YOU ARE.  ONLY THE SERVICE KNOWS WHAT IS YOURS',
    take: f => { const l = f[f.length - 1]; return l.leak ? 'Data went to somebody who should not see it, and every log says 200.' : l.p.req === 'own' ? 'The honest request passed every question.' : `It was stopped at ${l.stopAt}.`; },
    W: 660, H: 300,
    params: [
      { k: 'req', label: 'The request', type: 'select', v: 'foreign', opts: Object.entries(REQ).map(e => [e[0], e[1][0]]) },
      { k: 'g', label: 'Gateway asks: who are you', type: 'select', v: 'on', opts: [['on', 'yes'], ['off', 'no']] },
      { k: 'c', label: 'Service asks: who calls me', type: 'select', v: 'off', opts: [['on', 'yes'], ['off', 'no']] },
      { k: 'o', label: 'Service asks: is it yours', type: 'select', v: 'off', opts: [['on', 'yes'], ['off', 'no']] }
    ],
    tips: [
      { t: 'Only the gateway checks. Asha reads the order of Ben.', set: { req: 'foreign', g: 'on', c: 'off', o: 'off' }, play: true },
      { t: 'The service also asks whose order it is.', set: { req: 'foreign', g: 'on', c: 'off', o: 'on' }, play: true },
      { t: 'A machine inside goes around the gateway.', set: { req: 'inside', g: 'on', c: 'off', o: 'off' }, play: true },
      { t: 'The service wants to know who is calling.', set: { req: 'inside', g: 'on', c: 'on', o: 'on' }, play: true }
    ],
    code: { python: `# gateway
@g user = sessions.get(cookie)
@g2 if user is None: return 401

# service
@c if caller_certificate != "gateway": return 403
@o order = db.one("... WHERE id = %s AND owner = %s",
@o2                number, user)
@o3 if order is None: return 404
@ok return order` },
    frames(p) {
      const kind = p.req, fr = [], st = { g: '', c: '', o: '' };
      const push = (say, calc, line, at, o = {}) => fr.push({ st: { ...st }, at, say, calc, line, leak: false, p: { ...p }, ...o });
      const inside = kind === 'inside'; push(inside ? 'A program on some machine in your own network sends a request. It does not take the way through the gateway.' : `${REQ[kind][0][0].toUpperCase() + REQ[kind][0].slice(1)}. The request arrives at the gateway.`, inside ? 'no login, no gateway' : kind === 'anon' ? 'no cookie' : 'cookie of Asha', '', inside ? 'c' : 'g');
      if (!inside) {
        if (p.g === 'on') { if (kind === 'anon') { st.g = 'no'; push('The gateway finds no session and answers 401. No other machine has any work with it.', '401', ['g', 'g2'], 'g', { stopAt: 'the gateway' }); return fr; } st.g = 'ok'; push('The gateway finds the session. This is Asha. It does not know anything about orders.', 'user = asha', 'g', 'g'); }
        else { st.g = 'skip'; push('The gateway does not ask. It passes everything on.', 'not asked', '', 'g'); }
      }
      if (p.c === 'on') { if (inside) { st.c = 'no'; push('The service looks at the certificate of the caller. This machine is not on its list.', '403', 'c', 'c', { stopAt: 'the first question of the service' }); return fr; } st.c = 'ok'; push('The service looks at the certificate of the caller. It is the gateway, as expected.', 'caller = gateway', 'c', 'c'); }
      else { st.c = 'skip'; push(`The service does not ask who is calling.${inside ? ' It believes that everybody inside is a friend.' : ''}`, 'not asked', '', 'c'); }
      if (p.o === 'on') { if (kind === 'own') { st.o = 'ok'; push('The query asks for order 1 and for Asha as its owner. There is such a row.', '1 row', ['o', 'o2'], 'o'); } else { st.o = 'no'; push(kind === 'foreign' ? 'The query asks for order 2 with Asha as its owner. No row has both, so the answer is 404.' : 'The query needs an owner, and there is no user in the request. No row fits.', '0 rows, 404', ['o', 'o3'], 'o', { stopAt: 'the last question of the service' }); return fr; } }
      else { st.o = 'skip'; push('The service fetches the order by its number and does not compare the owner.', 'WHERE id = ...', '', 'o'); }
      push(kind === 'own' ? 'Asha gets her own order. That is what the system is for.' : 'The data leaves the building. The status is 200, and no alarm rings.', '200', 'ok', 'end', { leak: kind !== 'own', done: true });
      return fr;
    },
    paint(z, f) {
      const inside = f.p.req === 'inside', X = [116, 306, 484], c = s => ({ ok: 'green', no: 'red', skip: 'orange' })[s];
      SBZ.chip(z, 8, 96, 84, 48, inside ? 'outside' : 'browser', { col: 'accent', on: !inside && f.at === 'g', dim: inside, s: 12 });
      FDZ.node(z, X[0], 70, 164, 100, 'Gateway', '', { col: 'teal', on: f.at === 'g' }); FDZ.node(z, X[1], 34, 346, 172, 'Orders service', '', { col: 'purple', on: f.at === 'c' || f.at === 'o' });
      SBZ.chip(z, X[0] + 10, 112, 144, 38, '');
      SBZ.chip(z, X[0] + 10, 112, 144, 38, 'Who are you?', { col: c(f.st.g), on: f.at === 'g', s: 13 });
      SBZ.chip(z, X[1] + 10, 92, 150, 38, '');
      SBZ.chip(z, X[1] + 10, 92, 150, 38, 'Who is calling?', { col: c(f.st.c), on: f.at === 'c', s: 13 });
      SBZ.chip(z, X[2] - 2, 92, 158, 38, '');
      SBZ.chip(z, X[2] - 2, 92, 158, 38, 'Is it yours?', { col: c(f.st.o), on: f.at === 'o', s: 13 });
      MLZ.D.arrow(z.g, 93, 120, 115, 120, FDZ.col(z, inside ? 'ink2' : 'accent'), 2.2);
      if (!inside && f.at !== 'g') MLZ.D.arrow(z.g, 281, 120, 305, 112, FDZ.col(z, 'accent'), 2.2);
      if (inside) { SBZ.chip(z, X[0], 210, 164, 40, 'machine inside', { col: 'red', on: f.at === 'c', s: 13 }); MLZ.D.arrow(z.g, 281, 226, 330, 134, FDZ.col(z, 'red'), 2.4); }
      if (f.at === 'o' || f.at === 'end') MLZ.D.arrow(z.g, 467, 111, 481, 111, FDZ.col(z, 'accent'), 2.2);
      SBZ.label(z, 'green: answered, orange: not asked, red: stopped', X[1], 228, { s: 11, b: false, c: z.col.ink2 });
      const t = f.done ? (f.leak ? '200, and the data is in the wrong hands' : '200, her own order') : f.stopAt ? 'stopped' : '';
      SBZ.chip(z, X[1], 244, 346, 40, t, { col: f.done ? (f.leak ? 'red' : 'green') : f.stopAt ? 'teal' : undefined, on: !!t, s: 14 });
    }
  });
})();

/* =====================================================================================================
   6.4  Mutual TLS as a conversation
   ===================================================================================================== */
(() => {
  CW.trace('sdhmtls', {
    title: 'Two machines show their papers',
    sub: 'The orders service calls the payments service. In ordinary TLS only the server shows a certificate. In mutual TLS both do.',
    ask: 'A call arrives at the payments service. How does it know which program is speaking?',
    rule: 'THE CERTIFICATE SAYS WHO.  THE LIST SAYS WHETHER',
    take: f => { const l = f[f.length - 1]; return l.p.mode === 'one' ? 'The caller could be sure about the server, but the server learned nothing about the caller.' : l.p.who === 'orders' ? 'Both sides know each other, and no password was stored anywhere.' : l.p.who === 'news' ? 'The papers were real, so the line was opened. The list of allowed callers said no.' : 'Without valid papers there was not even a line, and the program behind it never saw the request.'; },
    W: 660, H: 320,
    params: [
      { k: 'mode', label: 'Way', type: 'select', v: 'both', opts: [['one', 'only the server shows papers'], ['both', 'both show papers']] },
      { k: 'who', label: 'The caller is', type: 'select', v: 'orders', opts: [['orders', 'the orders service'], ['news', 'the newsletter service'], ['old', 'orders with an old certificate'], ['none', 'a program without papers']] }
    ],
    tips: [
      { t: 'Both sides show their papers, and the caller is on the list.', set: { mode: 'both', who: 'orders' }, play: true },
      { t: 'Real papers, but not on the list.', set: { mode: 'both', who: 'news' }, play: true },
      { t: 'Only the server shows papers, and a stranger calls.', set: { mode: 'one', who: 'none' }, play: true }
    ],
    code: { python: `# payments service
@need tls.require_client_certificate(ca="shop-ca")
@name who = connection.peer_name
@list if who not in {"orders"}:
@no     return 403
@ok return pay()` },
    frames(p) {
      const s = SBZ.story(), both = p.mode === 'both', nm = { orders: 'orders', news: 'newsletter', old: 'orders', none: '' }[p.who];
      const side = (a, b, c) => [{ t: 'Caller believes', b: a, col: 'accent', on: c === 'a' }, { t: 'Payments believes', b, col: 'purple', on: c === 'b' }, { t: 'The list', b: both ? 'orders may call' : 'nobody to look up', col: 'teal', on: c === 'l' }];
      s.m('a', 's', 'hello, a random number').f('The caller opens a line and sends a random number.', 'TLS begins', '', side('nothing yet', 'nothing yet', ''));
      s.m('s', 'a', 'papers of payments').m('a', 'a', 'issuer known, name fits').f('The server shows its certificate and signs the whole conversation so far with its private key. The caller checks the name and the authority that issued it.', 'server = payments', '', side('this is payments', 'nothing yet', 'a'));
      if (!both) { s.m('a', 's', 'pay order 12').f('The line is encrypted, and the server does not know who is speaking.', 'caller = ?', '', side('this is payments', 'somebody', 'b')); s.m('s', 'a', '200 paid', { col: p.who === 'orders' ? 'green' : 'red' }).f(p.who === 'orders' ? 'It pays. This time it was the right one, by luck.' : 'It pays, although this caller should never have been served.', '200', 'ok'); return s.end(p); }
      s.m('s', 'a', 'your papers, please').f('The payments service also wants to see a certificate.', 'required', 'need', side('this is payments', 'who are you?', 'b'));
      if (p.who === 'none') { s.m('a', 's', 'I have none', { col: 'red' }).m('s', 'a', 'line closed', { col: 'red' }).f('The caller has nothing to show. The line is closed before any request was sent.', 'no line', 'need', side('refused', 'nobody', 'b')); return s.end(p); }
      s.m('a', 's', p.who === 'old' ? 'papers, ended yesterday' : `papers of ${nm}`, p.who === 'old' ? { col: 'red' } : {}).f(p.who === 'old' ? 'The caller shows a certificate whose time is over.' : `The caller shows its certificate and proves with a signature that it owns the key.`, p.who === 'old' ? 'valid until yesterday' : `caller = ${nm}`, 'name', side('this is payments', p.who === 'old' ? 'too old' : `this is ${nm}`, 'b'));
      if (p.who === 'old') { s.m('s', 'a', 'line closed', { col: 'red' }).f('The line is closed. Short lived papers limit how long a stolen key is of use.', 'expired', 'need', side('refused', 'nobody', 'b')); return s.end(p); }
      s.m('a', 's', 'pay order 12').m('s', 's', p.who === 'orders' ? 'on the list' : 'not on the list', { col: p.who === 'orders' ? 'green' : 'red' }).f(`Now the request comes. The service looks for ${nm} on its list.`, `${nm} in {orders}: ${p.who === 'orders' ? 'yes' : 'no'}`, 'list', side('this is payments', `this is ${nm}`, 'l'));
      s.m('s', 'a', p.who === 'orders' ? '200 paid' : '403', { col: p.who === 'orders' ? 'green' : 'red' }).f(p.who === 'orders' ? 'It pays.' : 'The papers are real, and still this service has no business here.', p.who === 'orders' ? '200' : '403', p.who === 'orders' ? 'ok' : 'no');
      return s.end(p);
    },
    paint(z, f) { SBZ.seq(z, f, [['a', 'Caller'], ['s', 'Payments']], { x0: 80, x1: 360, sx: 480, max: 120, note: 170 }); }
  });
})();

/* =====================================================================================================
   6.4  Relations as a graph: is there a path?
   ===================================================================================================== */
(() => {
  const N = { asha: [70, 60], ben: [70, 140], carl: [70, 220], team: [250, 60], leads: [250, 220], folder: [430, 60], plan: [590, 140], diary: [590, 240] };
  const T = { asha: 'Asha', ben: 'Ben', carl: 'Carl', team: 'group team', leads: 'group leads', folder: 'folder tea', plan: 'plan', diary: 'diary' };
  const E = [['asha', 'team', 'member', ''], ['leads', 'team', 'members', 'l'], ['carl', 'leads', 'member', 'c'], ['team', 'folder', 'may read', 'f'], ['folder', 'plan', 'contains', ''], ['ben', 'plan', 'owner', ''], ['asha', 'diary', 'owner', '']];
  CW.trace('sdhgraph', {
    title: 'May Carl read the plan?',
    sub: 'Every arrow is one stored fact. A right is a path from the person to the document. Remove a fact and ask again.',
    ask: 'Rights come from groups inside groups and from folders. How do you answer one question without storing a list for every document?',
    rule: 'YES MEANS: THERE IS A PATH.  REMOVE ONE FACT, AND EVERY PATH OVER IT IS GONE',
    take: f => { const l = f[f.length - 1]; return l.found ? `A path of ${SBZ.plural(l.path.length, 'fact')} gives the right, and the path is also the explanation.` : 'No path leads there. Nobody had to write down a no.'; },
    W: 660, H: 330,
    params: [
      { k: 'who', label: 'Person', type: 'select', v: 'carl', opts: [['asha', 'Asha'], ['ben', 'Ben'], ['carl', 'Carl']] },
      { k: 'doc', label: 'Document', type: 'select', v: 'plan', opts: [['plan', 'plan'], ['diary', 'diary']] },
      { k: 'cut', label: 'Remove a fact', type: 'select', v: 'none', opts: [['none', 'none'], ['c', 'Carl is in leads'], ['l', 'leads are in team'], ['f', 'team may read the folder']] }
    ],
    tips: [
      { t: 'Carl reaches the plan over two groups and a folder.', set: { who: 'carl', doc: 'plan', cut: 'none' }, play: true },
      { t: 'The leads are no longer in the team.', set: { who: 'carl', doc: 'plan', cut: 'l' }, play: true },
      { t: 'Ben owns the plan and needs no group.', set: { who: 'ben', doc: 'plan', cut: 'f' }, play: true }
    ],
    code: { python: `@ask def check(thing, person):
@fact     for fact in facts_about(thing):
@hit         if fact.who == person: return True
@group         if fact.who is a group or folder:
@rec             if check(fact.who, person): return True
@no     return False` },
    frames(p) {
      const es = E.filter(e => e[3] !== p.cut || p.cut === 'none'), fr = [], seen = [], from = {}; let asked = 0;
      const push = (say, calc, line, o = {}) => fr.push({ es, seen: seen.slice(), path: [], asked, found: false, say, calc, line, p: { ...p }, ...o });
      push(`We begin at the document ${p.doc} and walk backwards along the facts.`, `check(${p.doc}, ${p.who})`, 'ask', { at: p.doc });
      const q = [p.doc]; seen.push(p.doc);
      while (q.length) {
        const n = q.shift(), inc = es.filter(e => e[1] === n); if (!inc.length) continue; asked++;
        inc.forEach(e => { if (!seen.includes(e[0])) { from[e[0]] = e; } });
        const hit = inc.some(e => e[0] === p.who); const nx = inc.map(e => e[0]).filter(x => !seen.includes(x)); nx.forEach(x => seen.push(x));
        if (hit) { const path = []; let c = p.who; while (c !== p.doc) { const e = from[c]; path.push(e); c = e[1]; } push(`${T[p.who]} stands directly in a fact about ${T[n]}. The path is complete, so the answer is yes.`, `path of ${path.length}`, 'hit', { path, found: true, at: n }); return fr; }
        const gr = nx.filter(x => !['asha', 'ben', 'carl'].includes(x)); q.push(...gr);
        push(`Facts about ${T[n]} name ${nx.map(x => T[x]).join(' and ') || 'nobody new'}. ${gr.length ? `${T[p.who]} is not among them, but ${gr.map(x => T[x]).join(' and ')} may lead further.` : `${T[p.who]} is not among them.`}`, `${SBZ.plural(asked, 'lookup')}`, gr.length ? ['fact', 'group', 'rec'] : 'fact', { at: n });
      }
      push(`Nothing is left to look at. There is no path from ${T[p.who]} to ${T[p.doc]}, so the answer is no.`, 'no path', 'no'); return fr;
    },
    paint(z, f) {
      const w = 96, h = 36;
      E.forEach(e => { const on = f.path.includes(e), gone = !f.es.includes(e), a = N[e[0]], b = N[e[1]]; const dx = b[0] - a[0], dy = b[1] - a[1], k = Math.min(dx ? (w / 2 + 4) / Math.abs(dx) : 9, dy ? (h / 2 + 4) / Math.abs(dy) : 9), c = gone ? z.col.line : on ? FDZ.col(z, 'green') : z.col.ink2; const x1 = a[0] + dx * k, y1 = a[1] + dy * k, x2 = b[0] - dx * k, y2 = b[1] - dy * k; if (gone) MLZ.D.line(z.g, x1, y1, x2, y2, c, 1.4, [4, 5]); else MLZ.D.arrow(z.g, x1, y1, x2, y2, c, on ? 3 : 1.6); const t = e[0] === 'asha' && e[1] === 'diary' ? 0.62 : 0.5; SBZ.label(z, gone ? 'removed' : e[2], x1 + (x2 - x1) * t + (dx ? 0 : 6), y1 + (y2 - y1) * t - 5, { a: dx ? 'center' : 'left', s: 11, b: on, c: gone ? z.col.red : z.col.ink2 }); });
      Object.entries(N).forEach(([k, a]) => { const per = ['asha', 'ben', 'carl'].includes(k), doc = ['plan', 'diary'].includes(k), s = f.seen.includes(k), on = f.at === k || f.path.some(e => e[0] === k || e[1] === k); SBZ.chip(z, a[0] - w / 2, a[1] - h / 2, w, h, T[k], { col: on && f.found ? 'green' : s ? 'accent' : k === f.p.who || k === f.p.doc ? 'orange' : per ? 'teal' : doc ? 'purple' : undefined, on, s: 12.5 }); });
      SBZ.chip(z, 200, 256, 330, 26, f.found ? 'yes, and the green path says why' : f.line === 'no' ? 'no' : 'searching', { col: f.found ? 'green' : f.line === 'no' ? 'red' : undefined, on: f.found || f.line === 'no', s: 13 });
      FDZ.meter(z, 14, 296, z.W - 28, 'lookups', f.asked, 8, { lw: 90, col: 'accent' });
    }
  });
})();

/* =====================================================================================================
   6.4  Taking a right back: four ways and their window
   ===================================================================================================== */
(() => {
  const W = { ttl: 'wait for the end', ask: 'ask on every request', cache: 'ask, and remember the answer', push: 'tell every service' };
  CW.trace('sdhrevoke', {
    title: 'How long does a dismissed person stay inside?',
    sub: 'Asha is dismissed at one moment. Her tokens have a fixed end. The services handle 100 requests a second. Compare the window with the number of questions to the login server.',
    ask: 'A right is taken back now. When does the last service know it?',
    rule: 'NO QUESTIONS AND NO WINDOW DO NOT EXIST TOGETHER.  CHOOSE THE WINDOW FOR EACH ACTION',
    take: f => { const l = f[f.length - 1]; return `The window was ${l.win < 60 ? l.win + ' s' : +(l.win / 60).toFixed(1) + ' min'}, at a price of ${l.qps} questions in a second.${l.p.way === 'push' && l.p.fail === 'yes' ? ' When a message gets lost, the end of the token is the safety net.' : ''}`; },
    W: 660, H: 300,
    params: [
      { k: 'way', label: 'The way', type: 'select', v: 'ttl', opts: Object.entries(W) },
      { k: 'ttl', label: 'Life of the token (min)', min: 5, max: 60, step: 5, v: 30 },
      { k: 'rem', label: 'Remember for (s)', min: 10, max: 300, step: 10, v: 60 },
      { k: 'fail', label: 'The message gets lost', type: 'select', v: 'no', opts: [['no', 'no'], ['yes', 'yes']] }
    ],
    tips: [
      { t: 'Nobody is asked. The token runs to its end.', set: { way: 'ttl', ttl: 30, rem: 60, fail: 'no' }, play: true },
      { t: 'Every request asks the login server.', set: { way: 'ask', ttl: 30, rem: 60, fail: 'no' }, play: true },
      { t: 'Ask, and remember the answer for a minute.', set: { way: 'cache', ttl: 30, rem: 60, fail: 'no' }, play: true },
      { t: 'Every service is told, and one message gets lost.', set: { way: 'push', ttl: 10, rem: 60, fail: 'yes' }, play: true }
    ],
    code: { python: `@ttl ok = seal_fits(token) and now < token.exp

@ask ok = login_server.is_active(token)

@cache ok = remembered.get(token) or ask_and_remember(token)

# the login server tells everybody
@push bus.publish("revoked", user, version)
@mem ok = token.version >= least_version[user]` },
    frames(p) {
      const fr = [], ttl = p.ttl * 60, raw = { ttl: ttl, ask: 0, cache: Math.min(p.rem, ttl), push: p.fail === 'yes' ? ttl : 1 }[p.way], users = 1000;
      const qps = p.way === 'ask' ? 100 : p.way === 'cache' ? Math.min(100, Math.round(users / p.rem)) : 0;
      const push = (t, say, calc, line) => fr.push({ t, win: raw, qps, ttl, say, calc, line, p: { ...p } });
      const L = { ttl: 'ttl', ask: 'ask', cache: 'cache', push: 'push' }[p.way];
      push(0, 'Asha has just received a token. All services let her in.', `ends in ${p.ttl} min`, L);
      push(1, 'Now she is dismissed. The login server crosses her out.', 'at this moment', p.way === 'push' ? 'push' : '');
      push(2, p.way === 'ttl' ? 'No service hears about it. The seal is right and the time is not over.' : p.way === 'ask' ? 'The next request asks the login server, and the answer is no.' : p.way === 'cache' ? `A service that asked a moment ago still remembers a yes for ${p.rem} s.` : p.fail === 'yes' ? 'The message to one service gets lost. This service still believes the token.' : 'The message reaches every service within about a second. Each one notes the new version in its own memory.', `window: ${raw < 60 ? raw + ' s' : raw / 60 + ' min'}`, p.way === 'push' ? 'mem' : L);
      push(3, raw ? `${p.way === 'ttl' || (p.way === 'push' && p.fail === 'yes') ? 'The token ends, and only now every door is closed.' : 'Every door is closed.'}` : 'No door opened after the dismissal.', `${qps} questions in a second`, L); return fr;
    },
    paint(z, f) {
      const x = 118, w = z.W - x - 30, X = s => x + w * Math.min(1, s / 3600), a = 0;
      SBZ.label(z, 'Token', 14, 54); SBZ.label(z, 'Doors open', 14, 104);
      SBZ.chip(z, x, 38, Math.max(6, X(f.ttl) - x), 26, 'seal is right', { col: 'purple' });
      if (f.t >= 1) { MLZ.D.line(z.g, X(a), 18, X(a), 132, FDZ.col(z, 'orange'), 2.4, [5, 4]); SBZ.label(z, 'dismissed', X(a) + 5, 26, { s: 11 }); }
      if (f.t >= 2 && f.win) SBZ.chip(z, x, 88, Math.max(5, X(f.win) - x), 26, X(f.win) - x > 90 ? 'she still gets in' : '', { col: 'red', on: true });
      if (f.t >= 2) SBZ.label(z, f.win < 60 ? f.win + ' s' : +(f.win / 60).toFixed(1) + ' min', Math.min(X(f.win) + 8, z.W - 46), 106, { s: 12 });
      for (let m = 0; m <= 60; m += 10) SBZ.label(z, m + ' min', X(m * 60), 150, { a: 'center', s: 10.5, b: false, c: z.col.ink2 });
      Object.entries(W).forEach(([k, t], i) => SBZ.chip(z, 14 + i * 159, 168, 153, 30, t, { col: k === f.p.way ? 'accent' : undefined, on: k === f.p.way, s: 11.5 }));
      FDZ.meter(z, 14, 214, z.W - 28, 'window (min)', +(f.win / 60).toFixed(1), 60, { lw: 180, col: 'red' });
      FDZ.meter(z, 14, 242, z.W - 28, 'questions in a second', f.qps, 100, { lw: 180, col: 'accent' });
      SBZ.label(z, 'For the third way we assume 1,000 active users.', 14, 284, { s: 11, b: false, c: z.col.ink2 });
    }
  });
})();

/* =====================================================================================================
   6.5  Silo, pool and bridge: where the customers live
   ===================================================================================================== */
(() => {
  CW.trace('sdtmodels', {
    title: 'House, flat or shared flat',
    sub: 'Each number is a customer and its size in GB. Customers from the limit on get a database of their own in the bridge model. Then one database fails.',
    ask: 'Six companies use your product. How many databases do you run, and who suffers when one of them stops?',
    rule: 'SHARING MAKES IT CHEAP.  SEPARATION MAKES ACCIDENTS SMALL',
    take: f => { const l = f[f.length - 1]; return `${SBZ.plural(l.dbs.length, 'database')} to pay, to watch and to migrate. When the ${l.p.fail === 'big' ? 'fullest' : 'smallest'} one failed, ${l.hit} of ${l.n} customers were affected.`; },
    W: 660, H: 330,
    params: [
      { k: 'model', label: 'Model', type: 'select', v: 'bridge', opts: [['silo', 'silo: one database for each'], ['pool', 'pool: all in one'], ['bridge', 'bridge: only the large ones apart']] },
      { k: 'sizes', label: 'Customers (GB)', type: 'text', v: '400 90 20 6 3 1' },
      { k: 'lim', label: 'Own database from (GB)', min: 10, max: 500, step: 10, v: 50 },
      { k: 'fail', label: 'What fails', type: 'select', v: 'big', opts: [['big', 'the database with the most customers'], ['small', 'the one with the fewest']] }
    ],
    tips: [
      { t: 'One database for each. Safe, and mostly empty machines.', set: { model: 'silo', sizes: '400 90 20 6 3 1', lim: 50, fail: 'big' }, play: true },
      { t: 'All together. Cheap, and an accident hits everybody.', set: { model: 'pool', sizes: '400 90 20 6 3 1', lim: 50, fail: 'big' }, play: true },
      { t: 'The large ones apart, the small ones together.', set: { model: 'bridge', sizes: '400 90 20 6 3 1', lim: 50, fail: 'big' }, play: true }
    ],
    code: { python: `def home(customer):
@silo     # silo
@silo2     return database_of(customer)
@pool     # pool
@pool2     return shared, "tenant_id = " + customer
@bridge     # bridge
@big     if customer.size >= LIMIT:
@big2         return database_of(customer)
@small     return shared` },
    frames(p) {
      const s = SBZ.ints(p.sizes, 'Customers', 1, 900, 8), dbs = [], fr = [], n = s.length; let shared = null, hit = 0;
      const push = (say, calc, line, o = {}) => fr.push({ dbs: dbs.map(d => ({ own: d.own, c: d.c.slice() })), n, hit, say, calc, line, p: { ...p }, ...o });
      s.forEach((g, i) => {
        const own = p.model === 'silo' || (p.model === 'bridge' && g >= p.lim); let d;
        if (own) { d = { own: true, c: [] }; dbs.push(d); } else { if (!shared) { shared = { own: false, c: [] }; dbs.push(shared); } d = shared; }
        d.c.push({ i: i + 1, g });
        push(own ? `Customer ${i + 1} with ${g} GB gets a database of its own.` : `Customer ${i + 1} with ${g} GB moves in with the others. Its rows carry its number.`, `${SBZ.plural(dbs.length, 'database')}`, p.model === 'silo' ? ['silo', 'silo2'] : p.model === 'pool' ? ['pool', 'pool2'] : own ? ['bridge', 'big', 'big2'] : ['bridge', 'small'], { at: i + 1 });
      });
      const k = dbs.map((d, i) => [d.c.length, i]).sort((a, b) => p.fail === 'big' ? b[0] - a[0] || a[1] - b[1] : a[0] - b[0] || a[1] - b[1])[0][1]; hit = dbs[k].c.length;
      push(`One database fails. ${hit === n ? 'All customers stand still.' : `${SBZ.plural(hit, 'customer stands', 'customers stand')} still, and the others notice nothing.`}`, `${hit} of ${n} affected`, '', { fail: k }); return fr;
    },
    paint(z, f) {
      const cols = Math.min(4, Math.max(2, f.dbs.length)), w = (z.W - 28) / cols;
      f.dbs.forEach((d, i) => {
        const x = 14 + (i % cols) * w, y = 12 + Math.floor(i / cols) * 112, bad = f.fail === i;
        FDZ.node(z, x, y, w - 10, 102, d.own ? 'own database' : 'shared database', '', { col: bad ? 'red' : d.own ? 'teal' : 'purple', on: bad });
        const cw = (w - 26) / Math.max(d.c.length > 4 ? Math.ceil(d.c.length / 2) : d.c.length, 1), per = d.c.length > 4 ? Math.ceil(d.c.length / 2) : 9;
        d.c.forEach((c, k) => SBZ.chip(z, x + 8 + (k % per) * cw, y + 30 + Math.floor(k / per) * 34, Math.min(cw - 4, 120), 29, `${c.i}: ${c.g} GB`, { col: bad ? 'red' : 'accent', on: c.i === f.at, s: 11.5 }));
      });
      FDZ.meter(z, 14, 248, z.W - 28, 'databases to run', f.dbs.length, 8, { lw: 150, col: 'orange' });
      FDZ.meter(z, 14, 274, z.W - 28, 'most customers in one', Math.max(...f.dbs.map(d => d.c.length)), 8, { lw: 150, col: 'purple' });
      FDZ.meter(z, 14, 300, z.W - 28, 'hit by the failure', f.hit, 8, { lw: 150, col: 'red' });
    }
  });
})();

/* =====================================================================================================
   6.5  Row level security: the condition nobody can forget
   ===================================================================================================== */
(() => {
  const ROWS = [[1, 1, 40], [1, 2, 70], [2, 1, 900], [2, 2, 15], [3, 1, 60], [1, 3, 25]];
  CW.trace('sdtrls', {
    title: 'The table looks different for each customer',
    sub: 'The program always sends the same short query, without any condition. Postgres tests each row against the policy before it shows it.',
    ask: 'A programmer forgets WHERE tenant_id = 1. What stops the rows of the others?',
    rule: 'THE POLICY IS PART OF THE TABLE.  NO TENANT SET MEANS NO ROWS',
    take: f => { const l = f[f.length - 1]; return l.foreign ? `${SBZ.plural(l.foreign, 'foreign row')} got out. ${l.p.role === 'owner' ? 'Owners and superusers pass the policy by, unless the table is set to FORCE.' : 'Without a policy the query does exactly what it says.'}` : l.out ? 'Only its own rows came out, although the query did not ask for that.' : 'Nothing came out. An empty page is a mistake that you notice, and foreign rows are one that you read about in the paper.'; },
    W: 660, H: 320,
    params: [
      { k: 't', label: 'app.tenant', type: 'select', v: '1', opts: [['1', '1'], ['2', '2'], ['3', '3'], ['0', 'was not set']] },
      { k: 'pol', label: 'Policy', type: 'select', v: 'on', opts: [['on', 'on'], ['off', 'off']] },
      { k: 'role', label: 'Connected as', type: 'select', v: 'app', opts: [['app', 'the role of the application'], ['owner', 'the owner of the table']] }
    ],
    tips: [
      { t: 'Policy off, and the condition was forgotten.', set: { t: '1', pol: 'off', role: 'app' }, play: true },
      { t: 'The same query with the policy.', set: { t: '1', pol: 'on', role: 'app' }, play: true },
      { t: 'Nobody has set the tenant.', set: { t: '0', pol: 'on', role: 'app' }, play: true },
      { t: 'The program connects as the owner of the table.', set: { t: '1', pol: 'on', role: 'owner' }, play: true }
    ],
    code: { sql: `-- once, when the table is made
ALTER TABLE invoice ENABLE ROW LEVEL SECURITY;
CREATE POLICY own ON invoice
@pol   USING (tenant_id = current_tenant());

-- at the start of each transaction
@set SELECT set_config('app.tenant', '1', true);

-- the query of the program
@q SELECT * FROM invoice;` },
    frames(p) {
      const t = +p.t, by = p.pol === 'off' || p.role === 'owner', st = ROWS.map(() => ''), fr = []; let out = 0, foreign = 0;
      const push = (say, calc, line, o = {}) => fr.push({ st: st.slice(), out, foreign, by, t, say, calc, line, p: { ...p }, ...o });
      push(t ? `The request belongs to customer ${t}. The program tells this to the database for this one transaction.` : 'The program has forgotten to say for whom the request is.', t ? `app.tenant = ${t}` : 'app.tenant is empty', 'set');
      push(by ? (p.pol === 'off' ? 'The query arrives. There is no policy on this table.' : 'The query arrives. The owner of the table is asking, and for him the policy does not count.') : 'The query arrives. Postgres adds the condition of the policy to it.', by ? 'no condition' : `WHERE tenant_id = ${t || 'NULL'}`, by ? 'q' : ['q', 'pol']);
      ROWS.forEach((r, i) => { const ok = by || r[0] === t; st[i] = ok ? 'out' : 'no'; if (ok) out++; if (ok && r[0] !== t) foreign++; push(ok ? (r[0] !== t ? `Row ${i + 1} belongs to customer ${r[0]} and goes out all the same.` : `Row ${i + 1} belongs to customer ${r[0]}. It goes out.`) : t ? `Row ${i + 1} belongs to customer ${r[0]}. For this query it does not exist.` : `Row ${i + 1} is compared with nothing, and nothing is never equal.`, by ? 'no test' : `${r[0]} = ${t || 'NULL'}: ${ok ? 'yes' : 'no'}`, by ? 'q' : 'pol', { at: i }); });
      return fr;
    },
    paint(z, f) {
      SBZ.label(z, 'Table invoice', 14, 22); SBZ.label(z, 'What the program gets', 420, 22);
      const X = [14, 100, 170], w = [80, 64, 80]; ['tenant_id', 'id', 'sum'].forEach((h, i) => SBZ.label(z, h, X[i] + w[i] / 2, 42, { a: 'center', s: 11, b: false, c: z.col.ink2 }));
      ROWS.forEach((r, i) => {
        const y = 50 + i * 32, on = f.at === i, s = f.st[i], bad = s === 'out' && r[0] !== f.t;
        r.forEach((v, k) => SBZ.chip(z, X[k], y, w[k], 27, v, { col: k === 0 ? ['', 'teal', 'orange', 'purple'][r[0]] : undefined, on, s: 13, dim: s === 'no' }));
        if (!f.by) SBZ.chip(z, 262, y, 72, 27, s ? (s === 'out' ? 'fits' : 'hidden') : '', { col: s === 'out' ? 'green' : s ? 'red' : undefined, on });
        if (s === 'out') { MLZ.D.arrow(z.g, f.by ? 254 : 338, y + 13, 414, y + 13, FDZ.col(z, bad ? 'red' : 'green'), on ? 2.6 : 1.4); SBZ.chip(z, 420, y, 226, 27, `customer ${r[0]}, invoice ${r[1]}, sum ${r[2]}`, { col: bad ? 'red' : 'green', on, s: 12 }); }
      });
      SBZ.label(z, f.by ? 'no test' : 'policy', 298, 42, { a: 'center', s: 11, b: false, c: z.col.ink2 });
      FDZ.meter(z, 14, 256, z.W - 28, 'rows that came out', f.out, 6, { lw: 150, col: 'green' });
      FDZ.meter(z, 14, 284, z.W - 28, 'foreign rows', f.foreign, 6, { lw: 150, col: 'red' });
    }
  });
})();

/* =====================================================================================================
   6.5  Noisy neighbours: one line for all, or one for each
   ===================================================================================================== */
(() => {
  CW.trace('sdtfair', {
    title: 'The big order at the copy shop',
    sub: 'One machine does one job in a second. The customer W brings many jobs at once, and the small ones a and b come a moment later with one or two.',
    ask: 'A large customer sends a hundred jobs, and a small one sends a single job. Who should wait?',
    rule: 'ONE WAITING LINE FOR EACH CUSTOMER, AND TAKE FROM EACH IN TURN',
    take: f => { const l = f[f.length - 1]; return `The small customers waited ${l.small} s on average, the large one ${l.big} s. All jobs were finished at the same second in both ways.`; },
    W: 660, H: 292,
    params: [
      { k: 'way', label: 'Waiting', type: 'select', v: 'one', opts: [['one', 'one line for all'], ['each', 'one line for each']] },
      { k: 'big', label: 'Jobs of W', min: 2, max: 12, v: 8 },
      { k: 'cap', label: 'At most in a row for one', min: 1, max: 4, v: 1 }
    ],
    tips: [
      { t: 'One line. The small ones stand behind the whole order.', set: { way: 'one', big: 8, cap: 1 }, play: true },
      { t: 'One line for each, one job in turn.', set: { way: 'each', big: 8, cap: 1 }, play: true },
      { t: 'The large one may have three jobs in its turn.', set: { way: 'each', big: 8, cap: 3 }, play: true }
    ],
    code: { python: `# one line for all
@one job = line.pop_first()

# one line for each customer
@turn customer = round.next()
@each job = line_of[customer].pop_first()
@cap # a customer with a larger plan
@cap2 # may take more jobs in one turn` },
    frames(p) {
      const jobs = []; for (let i = 0; i < p.big; i++) jobs.push(['W', 0]); jobs.push(['a', 1], ['b', 1], ['a', 2]);
      const fr = [], done = [], wait = { W: [], a: [], b: [] }, T = jobs.length; let left = jobs.map((j, i) => ({ c: j[0], t: j[1], i })), turn = null, used = 0; const ring = ['W', 'a', 'b'];
      const avg = x => x.length ? +(x.reduce((q, v) => q + v, 0) / x.length).toFixed(1) : 0;
      for (let t = 0; t < T; t++) {
        const here = left.filter(j => j.t <= t); let j;
        if (p.way === 'one') j = here[0];
        else {
          const has = c => here.some(x => x.c === c); if (turn === null || !has(turn) || used >= (turn === 'W' ? p.cap : 1)) { let k = turn === null ? -1 : ring.indexOf(turn); for (let s = 0; s < 3; s++) { k = (k + 1) % 3; if (has(ring[k])) break; } turn = ring[k]; used = 0; }
          used++; j = here.find(x => x.c === turn);
        }
        left = left.filter(x => x !== j); wait[j.c].push(t - j.t); done.push(j.c);
        fr.push({ t, now: j.c, line: p.way === 'one' ? 'one' : p.cap > 1 && j.c === 'W' ? ['turn', 'each', 'cap', 'cap2'] : ['turn', 'each'], left: left.filter(x => x.t <= t).map(x => x.c), done: done.slice(), T, small: avg([...wait.a, ...wait.b]), big: avg(wait.W), say: `Second ${t}. ${j.c === 'W' ? 'The large customer W' : 'The small customer ' + j.c} is served${t - j.t ? ` after waiting ${t - j.t} s` : ' at once'}.`, calc: `${j.c}: ${t} − ${j.t} = ${t - j.t} s`, p: { ...p } });
      }
      return fr;
    },
    paint(z, f) {
      const col = { W: 'orange', a: 'teal', b: 'purple' }, cw = 38;
      SBZ.label(z, 'Waiting', 14, 24); const row = (l, x, y) => l.forEach((c, i) => SBZ.chip(z, x + i * cw, y, cw - 5, 28, c, { col: col[c], s: 14 }));
      if (f.p.way === 'one') { MLZ.rr(z.g, 14, 34, 520, 44, 8, { stroke: z.col.line, w: 1.4 }); row(f.left, 22, 42); }
      else ['W', 'a', 'b'].forEach((c, k) => { const y = 34 + k * 36; MLZ.rr(z.g, 14, y, 520, 33, 8, { stroke: f.now === c ? FDZ.col(z, col[c]) : z.col.line, w: f.now === c ? 2.2 : 1.2 }); row(f.left.filter(x => x === c), 22, y + 2.5); });
      FDZ.node(z, 552, 48, 94, 66, 'Machine', '', { col: 'accent', on: true }); SBZ.chip(z, 580, 74, 38, 30, f.now, { col: col[f.now], on: true, s: 15 });
      SBZ.label(z, 'Served, in this order', 14, 164); const dw = Math.min(42, (z.W - 28) / f.T); f.done.forEach((c, i) => SBZ.chip(z, 14 + i * dw, 174, dw - 4, 28, c, { col: col[c], on: i === f.done.length - 1, s: 13 }));
      FDZ.meter(z, 14, 222, z.W - 28, 'small ones wait (s)', f.small, 14, { lw: 140, col: 'teal' });
      FDZ.meter(z, 14, 250, z.W - 28, 'W waits (s)', f.big, 14, { lw: 140, col: 'orange' });
    }
  });
})();

/* =====================================================================================================
   6.5  Moving a customer while the shop is open
   ===================================================================================================== */
(() => {
  CW.trace('sdtmove', {
    title: 'Moving house while people are at work',
    sub: 'The large customer moves from the shared database to its own. Rows are copied step by step, and meanwhile some of them change. Type which rows change during the copying and which during the catching up.',
    ask: 'Copying takes two days, and the customer writes every second. How do you end up with nothing missing and only a short pause?',
    rule: 'COPY, CATCH UP, PAUSE FOR A MOMENT, COMPARE, SWITCH THE ADDRESS',
    take: f => { const l = f[f.length - 1]; return l.bad ? `${SBZ.plural(l.bad, 'row was', 'rows were')} old in the new house, and nobody got an error. This is why both sides are compared before the switch.` : 'Both sides were equal when the address changed. The pause was only as long as the last few rows.'; },
    W: 660, H: 330,
    params: [
      { k: 'c1', label: 'Rows that change while copying', type: 'text', v: '2 5' },
      { k: 'c2', label: 'Rows that change later', type: 'text', v: '7' },
      { k: 'way', label: 'The way', type: 'select', v: 'log', opts: [['log', 'note changes and catch up'], ['copy', 'only copy, then switch']] }
    ],
    tips: [
      { t: 'The whole way, with three changes in between.', set: { c1: '2 5', c2: '7', way: 'log' }, play: true },
      { t: 'Only copy and switch. Look at the rows that changed.', set: { c1: '2 5', c2: '7', way: 'copy' }, play: true }
    ],
    code: { python: `@note start_noting_changes(customer)
@copy for part in parts(old, customer):
@copy2     new.insert(part)
@catch while changes_waiting() > a_few:
@catch2     new.apply(next_changes())
@lock with old.lock(customer):          # a short pause
@last     new.apply(next_changes())
@cmp     if checksum(old) == checksum(new):
@flip         address[customer] = new` },
    frames(p) {
      const N = 8, A = Array(N).fill(1), B = Array(N).fill(0), log = [], fr = [], c1 = String(p.c1).trim() ? SBZ.ints(p.c1, 'Rows while copying', 1, N, 4) : [], c2 = String(p.c2).trim() ? SBZ.ints(p.c2, 'Rows later', 1, N, 4) : [], L = p.way === 'log'; let home = 'old', lock = false, bad = 0;
      const push = (say, calc, line, o = {}) => fr.push({ A: A.slice(), B: B.slice(), log: log.slice(), home, lock, bad, say, calc, line, p: { ...p }, ...o });
      const change = r => { A[r - 1]++; if (L) log.push(r); };
      push(L ? 'From now on the old database notes the number of each row that changes. The customer goes on working.' : 'We begin to copy. Nobody notes what changes in the meantime.', `${N} rows`, L ? 'note' : '');
      for (let i = 0; i < N; i += 2) {
        B[i] = A[i]; B[i + 1] = A[i + 1]; const ch = c1.filter((x, k) => Math.floor(k * 4 / Math.max(1, c1.length)) === i / 2); ch.forEach(change);
        push(`Rows ${i + 1} and ${i + 2} are copied.${ch.length ? ` Meanwhile the customer changes ${ch.length === 1 ? 'row' : 'rows'} ${ch.join(' and ')}.` : ''}`, `${i + 2} of ${N} copied`, ['copy', 'copy2'], { at: [i, i + 1], ch });
      }
      if (L) { const n = log.splice(0); n.forEach(r => { B[r - 1] = A[r - 1]; }); c2.forEach(change); push(`${n.length ? `The noted ${n.length === 1 ? 'row' : 'rows'} ${n.join(' and ')} ${n.length === 1 ? 'is' : 'are'} copied again.` : 'Nothing was noted.'}${c2.length ? ` In this time ${c2.length === 1 ? 'row' : 'rows'} ${c2.join(' and ')} changed, so there is a little more to do.` : ''}`, `${log.length} left`, ['catch', 'catch2'], { at: n.map(r => r - 1), ch: c2 });
        lock = true; const m = log.splice(0); m.forEach(r => { B[r - 1] = A[r - 1]; }); push(`Now writing stops for a moment. ${m.length ? `The last ${m.length === 1 ? 'row' : 'rows'} ${m.join(' and ')} ${m.length === 1 ? 'follows' : 'follow'}.` : 'Nothing is left to copy.'}`, 'pause', ['lock', 'last'], { at: m.map(r => r - 1) });
      } else c2.forEach(change);
      const diff = A.map((v, i) => v !== B[i] ? i : -1).filter(i => i >= 0);
      if (L) push('Both sides are compared, row by row. They are equal.', 'checksum equal', 'cmp', { cmp: true });
      bad = diff.length; home = 'new'; lock = false; push(L ? 'The address of this customer now points to the new house, and writing goes on there.' : `The address is switched${bad ? `, and in the new house ${bad === 1 ? 'row' : 'rows'} ${diff.map(i => i + 1).join(', ')} ${bad === 1 ? 'is' : 'are'} old.` : '. By luck nothing had changed.'}`, 'address = new', L ? 'flip' : '', { cmp: true }); return fr;
    },
    paint(z, f) {
      const cw = (z.W - 28) / 8; SBZ.label(z, `Shared database${f.home === 'old' ? ', the customer works here' : ''}`, 14, 24, { c: f.home === 'old' ? z.col.ink : z.col.ink2 }); SBZ.label(z, `Own database${f.home === 'new' ? ', the customer works here' : ''}`, 14, 130, { c: f.home === 'new' ? z.col.ink : z.col.ink2 });
      for (let i = 0; i < 8; i++) { const x = 14 + i * cw, on = f.at && f.at.includes(i), ch = f.ch && f.ch.includes(i + 1), d = f.B[i] && f.A[i] !== f.B[i];
        SBZ.chip(z, x, 36, cw - 6, 40, `row ${i + 1}, v${f.A[i]}`, { col: ch ? 'orange' : 'teal', on: ch, dim: f.home === 'new' }); if (on) MLZ.D.arrow(z.g, x + cw / 2, 80, x + cw / 2, 138, FDZ.col(z, 'accent'), 2.4);
        SBZ.chip(z, x, 142, cw - 6, 40, f.B[i] ? `row ${i + 1}, v${f.B[i]}` : '', { col: f.B[i] ? (d ? 'red' : 'green') : undefined, on: on || (f.cmp && d), dash: f.B[i] ? undefined : [3, 4] }); }
      SBZ.label(z, 'Noted changes', 14, 214); if (f.p.way === 'copy') SBZ.label(z, 'nobody takes notes', 130, 214, { b: false, c: z.col.ink2 }); f.log.forEach((r, i) => SBZ.chip(z, 130 + i * 56, 198, 50, 26, 'row ' + r, { col: 'orange' }));
      SBZ.chip(z, 430, 198, 216, 28, f.lock ? 'writing is paused' : 'writing is allowed', { col: f.lock ? 'red' : 'green', on: f.lock });
      FDZ.meter(z, 14, 246, z.W - 28, 'rows copied', f.B.filter(Boolean).length, 8, { lw: 180, col: 'accent' });
      FDZ.meter(z, 14, 274, z.W - 28, 'rows that are old there', f.A.filter((v, i) => f.B[i] && v !== f.B[i]).length, 8, { lw: 180, col: 'red' });
    }
  });
})();
