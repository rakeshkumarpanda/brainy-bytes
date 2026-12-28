/* ===== System Design, section 3 Data and storage: animations of chapters 3.1 (database basics) and 3.2 (data models).
   Chapters 3.3 and 3.4 are in assets/sdw-data2.js. Helpers: assets/sdwidgets.js (SDZ), assets/fdwidgets.js (FDZ) and
   SDT below.
     SDT.table(z, x, y, title, cols, rows, o)   a small database table. cols is [[name, width], ...]. o.on is a list of
                                                row numbers to light up, o.dim a list to grey out, o.rh the row height,
                                                o.max the number of rows the place has room for. Returns { x, y, w, h, rowY(i) } ===== */
const SDT = (() => {
  const { D } = MLZ;
  function table(z, x, y, title, cols, rows, o = {}) {
    const c = z.col, rh = o.rh || 22, w = cols.reduce((a, k) => a + k[1], 0), on = o.on || [], dim = o.dim || [];
    D.text(z.g, title, x, y - 6, { s: 12, b: true, c: c.ink });
    const h = rh * (rows.length + 1);
    MLZ.rr(z.g, x, y, w, h, 6, { fill: c.surf, stroke: c.line, w: 1.2 });
    MLZ.rr(z.g, x + 1, y + 1, w - 2, rh - 2, 5, { fill: FDZ.tint(z, 'accent', 0.16) });
    rows.forEach((r, i) => {
      if (on.includes(i)) MLZ.rr(z.g, x + 2, y + rh * (i + 1) + 1, w - 4, rh - 2, 4, { fill: FDZ.tint(z, o.onCol || 'green', 0.32), stroke: FDZ.col(z, o.onCol || 'green'), w: 1.4 });
      D.line(z.g, x, y + rh * (i + 1), x + w, y + rh * (i + 1), c.line, 0.6);
    });
    let cx = x;
    cols.forEach((k, j) => {
      D.text(z.g, k[0], cx + 7, y + rh / 2 + 1, { bl: 'middle', s: MLZ.fit(z.g, k[0], k[1] - 10, 11, { b: true }), b: true, c: c.ink });
      rows.forEach((r, i) => {
        const t = String(r[j] ?? '');
        D.text(z.g, t, cx + 7, y + rh * (i + 1) + rh / 2 + 1, { bl: 'middle', s: MLZ.fit(z.g, t, k[1] - 10, 11.5, {}), c: dim.includes(i) || t === 'null' ? c.ink2 : c.ink, b: on.includes(i) });
      });
      cx += k[1];
    });
    return { x, y, w, h, rowY: i => y + rh * (i + 1) + rh / 2 };
  }
  const ints = (s, lo, hi, name, max) => {
    const v = String(s).split(/[\s,]+/).filter(Boolean).map(t => { const n = +t; if (!Number.isInteger(n) || n < lo || n > hi) throw new Error(`${name} must be whole numbers from ${lo} to ${hi}.`); return n; });
    if (!v.length) throw new Error(`Type at least one number for ${name.toLowerCase()}.`);
    if (max && v.length > max) throw new Error(`Type at most ${max} numbers so that the picture stays readable.`);
    return v;
  };
  return { table, ints };
})();

/* =====================================================================================================
   3.1  A join: for each customer, find the orders whose customer_id matches
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const NAMES = { 1: 'Asha', 2: 'Bilal', 3: 'Chen' };
  CW.trace('sdbjoin', {
    title: 'A join puts matching rows side by side',
    sub: 'Three customers and a list of orders. Each order carries the number of the customer who placed it. Each Step compares one pair, and a match becomes a row of the result.',
    ask: 'The orders table only stores the number 1 where you expect a name. How does the database print Asha next to her orders?',
    rule: 'A ROW OF THE RESULT = ONE PAIR OF ROWS THAT AGREE ON THE KEY',
    take: f => { const l = f[f.length - 1]; return `The result has ${l.out.length} row${l.out.length === 1 ? '' : 's'}. ${l.p.kind === 'left' ? 'The LEFT JOIN kept every customer, and the ones without an order got an empty place.' : 'The inner join dropped every customer without an order.'} The name is stored once and joined to the orders when somebody asks.`; },
    W: 660, H: 400,
    params: [
      { k: 'kind', label: 'Kind of join', type: 'select', v: 'inner', opts: [['inner', 'JOIN (only matches)'], ['left', 'LEFT JOIN (keep every customer)']] },
      { k: 'ids', label: 'customer_id of each order (1 to 3)', type: 'text', v: '1 1 2' }
    ],
    tips: [
      { t: 'Play the inner join. Chen has no order and disappears from the result.', set: { kind: 'inner', ids: '1 1 2' }, play: true },
      { t: 'Play the LEFT JOIN. Chen stays, with nothing in the order column.', set: { kind: 'left', ids: '1 1 2' }, play: true },
      { t: 'Give every order to Bilal. His name appears once for each order.', set: { kind: 'inner', ids: '2 2 2 2' }, play: true }
    ],
    code: {
      sql: `@sel SELECT c.name, o.id
@from FROM customer c
@join JOIN orders o             -- or LEFT JOIN orders o
@on   ON o.customer_id = c.id;`,
      python: `result = []
@from for c in customers:
@found     found = False
@join     for o in orders:
@on         if o.customer_id == c.id:
@sel             result.append((c.name, o.id)); found = True
@none     if left_join and not found:
@null         result.append((c.name, None))`
    },
    frames(p) {
      const ids = SDT.ints(p.ids, 1, 3, 'Customer numbers', 5);
      const orders = ids.map((c, i) => [101 + i, c]);
      const fr = [{ c: -1, o: -1, out: [], say: `There are 3 customers and ${orders.length} orders. The column customer_id in an order points to one customer.`, calc: `3 customers, ${orders.length} orders`, line: 'from' }];
      const out = [];
      [1, 2, 3].forEach((c, ci) => {
        let found = 0;
        orders.forEach((o, oi) => {
          const hit = o[1] === c;
          if (hit) { out.push([NAMES[c], o[0]]); found++; }
          fr.push({ c: ci, o: oi, hit, out: out.slice(), say: hit ? `Order ${o[0]} belongs to ${NAMES[c]}. Its customer_id is ${o[1]}, the same as the id of ${NAMES[c]}, so the pair goes into the result.` : `Order ${o[0]} does not belong to ${NAMES[c]}. Its customer_id is ${o[1]} and ${NAMES[c]} has id ${c}, so nothing is written.`, calc: `${o[1]} = ${c} ? ${hit ? '✓' : '✗'}`, line: hit ? ['join', 'on', 'sel'] : ['join', 'on'] });
        });
        if (!found) {
          if (p.kind === 'left') out.push([NAMES[c], 'null']);
          fr.push({ c: ci, o: -1, none: true, out: out.slice(), say: p.kind === 'left' ? `${NAMES[c]} has no order and still gets a row. A LEFT JOIN keeps every row of the left table and writes null, which means no value.` : `${NAMES[c]} has no order and gets no row. An inner join only writes pairs that match.`, calc: `${NAMES[c]}: ${p.kind === 'left' ? 'row with null' : 'no row'}`, line: p.kind === 'left' ? ['none', 'null'] : 'none' });
        }
      });
      fr.push({ c: -1, o: -1, out: out.slice(), fin: true, say: `The join is finished with ${out.length} rows. We compared ${3 * orders.length} pairs, and a real database avoids most of that work with an index or a hash table.`, calc: `${3 * orders.length} pairs compared, ${out.length} rows`, line: 'sel' });
      return fr.map(f => Object.assign(f, { orders, p: { ...p } }));
    },
    paint(z, f) {
      const L = SDT.table(z, 20, 40, 'customer', [['id', 40], ['name', 90]], [1, 2, 3].map(i => [i, NAMES[i]]), { on: f.c >= 0 ? [f.c] : [], onCol: 'accent' });
      const R = SDT.table(z, 400, 40, 'orders', [['id', 70], ['customer_id', 110]], f.orders, { on: f.o >= 0 ? [f.o] : [], onCol: f.hit ? 'green' : 'orange' });
      if (f.o >= 0) {
        const c = FDZ.col(z, f.hit ? 'green' : 'orange');
        D.line(z.g, L.x + L.w, L.rowY(f.c), R.x, R.rowY(f.o), c, f.hit ? 3 : 1.6, f.hit ? undefined : [5, 4]);
        MLZ.rr(z.g, 232, 34, 92, 22, 8, { fill: z.col.surf, stroke: c, w: 1.4 });
        D.text(z.g, f.hit ? 'match' : 'no match', 278, 46, { a: 'center', bl: 'middle', s: 12, b: true, c: z.col.ink });
      }
      SDT.table(z, 20, 218, 'result', [['name', 90], ['order id', 90]], f.out, { rh: 19, on: f.hit || (f.none && f.p.kind === 'left') ? [f.out.length - 1] : [] });
      MLZ.wrap(z.g, f.fin ? 'One row for each matching pair. The name Asha is stored in one place only, so a change of the name is one change.' : 'Each match copies the name next to the order. The two tables themselves do not change.', 240, 236, 390, { s: 12, c: z.col.ink2, lh: 17 });
    }
  });
})();

/* =====================================================================================================
   3.1  Reading the whole table against walking down an index
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const N = 64, PER = 4, FAN = 4;
  const place = (() => { const a = Array.from({ length: N }, (_, i) => i + 1); let s = 11; for (let i = N - 1; i > 0; i--) { s = s * 48271 % 2147483647; const j = s % (i + 1); [a[i], a[j]] = [a[j], a[i]]; } return a; })();
  CW.trace('sdbindex', {
    title: 'Find one row: read everything or walk down an index',
    sub: '64 rows lie in 16 pages in the order in which they arrived. The index is a second structure with the same numbers in sorted order. Each Step reads one page.',
    ask: 'A phone book of a million names, and you find one in half a minute. How would you find a name if the book were printed in random order?',
    rule: 'WITHOUT AN INDEX: READ EVERY PAGE.  WITH ONE: ONE PAGE PER LEVEL, THEN THE ROW',
    take: f => { const l = f[f.length - 1]; return l.p.how === 'scan' ? `The full scan read all 16 pages for one row. With twice as many rows it would read twice as many.` : `The index needed 3 pages and the row itself 1 more, so 4 in place of 16. With four times as many rows it would need only 1 more.`; },
    W: 660, H: 420,
    params: [
      { k: 'how', label: 'How to search', type: 'select', v: 'scan', opts: [['scan', 'Read the whole table'], ['index', 'Use the index']] },
      { k: 'key', label: 'Order number to find (1 to 64)', min: 1, max: 64, v: 42 }
    ],
    tips: [
      { t: 'Read the whole table for number 42. All 16 pages are read, because the database cannot know that there is no second 42.', set: { how: 'scan', key: 42 }, play: true },
      { t: 'The same search with the index takes 4 pages.', set: { how: 'index', key: 42 }, play: true },
      { t: 'Try another number with the index. The path changes and its length does not.', set: { how: 'index', key: 7 }, play: true }
    ],
    code: {
      python: `def scan(pages, key):
@page     for page in pages:              # every page of the table
@cmp         for row in page:
@hit             if row.id == key: found.append(row)

def index_lookup(node, key):
@down     while not node.leaf:
@child         node = node.child_for(key)   # the range that holds the key
@leaf     place = node.find(key)           # page number of the row
@row     return table.read(place)`
    },
    frames(p) {
      const at = place.indexOf(p.key), pg = Math.floor(at / PER);
      const fr = [];
      if (p.how === 'scan') {
        fr.push({ read: -1, n: 0, say: `We look for number ${p.key} without any help. The rows are in no useful order, so every page may hold it.`, calc: `find ${p.key} in 16 pages`, line: 'page' });
        for (let i = 0; i < N / PER; i++) {
          const hit = i === pg;
          fr.push({ read: i, n: i + 1, hit: i >= pg, say: hit ? `Page ${i + 1} holds number ${p.key}. The scan goes on, because nothing says that there is only one.` : `Page ${i + 1} does not hold it. Its four rows are ${place.slice(i * PER, i * PER + PER).join(', ')}.`, calc: `page ${i + 1}: ${hit ? 'found ✓' : 'no'}`, line: hit ? ['page', 'cmp', 'hit'] : ['page', 'cmp'] });
        }
        fr.push({ read: -1, n: 16, hit: true, fin: true, say: `The scan read 16 pages to find one row. The work grows in step with the size of the table.`, calc: 'pages read = 16', line: 'page' });
      } else {
        const leaf = Math.floor((p.key - 1) / FAN), mid = Math.floor(leaf / FAN);
        fr.push({ lv: 0, n: 0, say: `We look for number ${p.key} with the index. It is a tree of small pages with sorted numbers.`, calc: `find ${p.key}`, line: 'down' });
        fr.push({ lv: 1, n: 1, mid, say: `The root page sends us to one of four children. ${p.key} lies between ${mid * 16 + 1} and ${mid * 16 + 16}, so three quarters of the table are out of the race.`, calc: `root: 64 → 16 rows left`, line: ['down', 'child'] });
        fr.push({ lv: 2, n: 2, mid, leaf, say: `The middle page narrows it down again. ${p.key} lies between ${leaf * 4 + 1} and ${leaf * 4 + 4}.`, calc: '16 → 4 rows left', line: ['down', 'child'] });
        fr.push({ lv: 3, n: 3, mid, leaf, say: `The leaf page knows where the row is. It says: number ${p.key} is in page ${pg + 1} of the table.`, calc: `leaf: ${p.key} → page ${pg + 1}`, line: 'leaf' });
        fr.push({ lv: 4, n: 4, mid, leaf, read: pg, hit: true, fin: true, say: `One more read brings the row itself. That makes 4 pages where the scan needed 16.`, calc: 'pages read = 3 + 1 = 4', line: 'row' });
      }
      return fr.map(f => Object.assign(f, { at, pg, p: { ...p } }));
    },
    paint(z, f) {
      const c = z.col, ix = f.p.how === 'index';
      if (ix) {
        const box = (x, y, w, t, on, dim) => { MLZ.rr(z.g, x, y, w, 26, 6, { fill: on ? FDZ.tint(z, 'accent', 0.32) : c.surf, stroke: on ? FDZ.col(z, 'accent') : c.line, w: on ? 2.4 : 1 }); D.text(z.g, t, x + w / 2, y + 14, { a: 'center', bl: 'middle', s: MLZ.fit(z.g, t, w - 6, 11, { b: on }), b: on, c: dim ? c.ink2 : c.ink }); };
        D.text(z.g, 'the index', 14, 22, { s: 12, b: true, c: c.ink });
        box(255, 10, 150, '1 · 17 · 33 · 49', f.lv >= 1);
        for (let m = 0; m < 4; m++) {
          const x = 14 + m * 160, on = f.lv >= 2 && m === f.mid;
          D.line(z.g, 330, 36, x + 74, 62, f.lv >= 1 && m === f.mid ? FDZ.col(z, 'accent') : c.line, f.lv >= 1 && m === f.mid ? 2.6 : 1);
          box(x, 62, 148, [0, 4, 8, 12].map(d => m * 16 + d + 1).join(' · '), on, f.lv >= 1 && m !== f.mid);
          for (let q = 0; q < 4; q++) {
            const L = m * 4 + q, lx = x + q * 38, go = f.lv >= 2 && L === f.leaf;
            D.line(z.g, x + 74, 88, lx + 17, 114, go ? FDZ.col(z, 'accent') : c.line, go ? 2.6 : 0.8);
            box(lx, 114, 34, `${L * 4 + 1}-${L * 4 + 4}`, f.lv >= 3 && L === f.leaf, f.lv >= 1 && m !== f.mid);
          }
        }
      } else MLZ.wrap(z.g, 'No index. The numbers in the pages below are in the order in which the rows were added, so nothing tells us where to look.', 14, 60, 620, { s: 13, c: c.ink2, lh: 19 });
      const y0 = 190;
      D.text(z.g, 'the table, 16 pages of 4 rows', 14, y0 - 10, { s: 12, b: true, c: c.ink });
      for (let i = 0; i < 16; i++) {
        const x = 14 + (i % 8) * 80, y = y0 + Math.floor(i / 8) * 74;
        const read = ix ? f.read === i : i < f.n, now = f.read === i;
        const has = i === f.pg && f.hit;
        MLZ.rr(z.g, x, y, 74, 64, 7, { fill: has ? FDZ.tint(z, 'green', 0.32) : read ? FDZ.tint(z, 'orange', 0.24) : c.surf, stroke: now ? FDZ.col(z, has ? 'green' : 'orange') : c.line, w: now ? 2.6 : 1 });
        D.text(z.g, 'page ' + (i + 1), x + 6, y + 13, { s: 10, c: c.ink2 });
        for (let r = 0; r < 4; r++) {
          const v = place[i * PER + r], me = has && v === f.p.key;
          D.text(z.g, String(v), x + 20 + (r % 2) * 34, y + 33 + Math.floor(r / 2) * 19, { a: 'center', s: me ? 14 : 12, b: me, c: me ? c.ink : read ? c.ink : c.ink2 });
        }
      }
      D.text(z.g, `pages read: ${f.n}`, 14, 362, { s: 14, b: true, c: c.ink });
      if (f.fin) FDZ.banner(z, ix ? 'Found with 4 pages' : 'Found with 16 pages', ix);
    }
  });
})();

/* =====================================================================================================
   3.1  How the planner chooses, and what a wrong guess costs
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const TABLE = 1200;            // pages of the table that a full read needs
  CW.trace('sdbplan', {
    title: 'The planner decides by a guess',
    sub: 'The database has two ways to find the matching rows. It guesses how many rows match, counts the pages each way would read, and takes the cheaper one. Then the real number of rows shows whether the guess was good.',
    ask: 'A query took 5 ms for months and takes 40 seconds since this morning. Nobody changed the code. What did change?',
    rule: 'PLAN = CHEAPEST WAY FOR THE GUESSED NUMBER OF ROWS.  BILL = PAGES FOR THE REAL NUMBER',
    take: f => { const l = f[f.length - 1]; return l.bad ? `The guess of ${l.p.guess} rows chose the plan and the ${l.p.real} real rows paid for it: ${SDZ.r(l.bill / l.best, 0)} times more pages than needed. Compare guessed and real rows first when a query is slow.` : 'The guess was close enough, so the chosen plan was also the cheapest one for the real rows.'; },
    W: 660, H: 380,
    params: [
      { k: 'pick', label: 'Example', type: 'select', v: 'good', opts: [['good', 'Good guess, few rows'], ['many', 'Good guess, many rows'], ['old', 'Old statistics'], ['mine', 'My own numbers']] },
      { k: 'guess', label: 'Rows the planner expects', min: 1, max: 50000, v: 20 },
      { k: 'real', label: 'Rows that really match', min: 1, max: 50000, v: 25 }
    ],
    change(z, k) {
      const PRE = { good: [20, 25], many: [30000, 31000], old: [1, 30000] };
      if (k === 'pick' && PRE[z.p.pick]) z.set({ guess: PRE[z.p.pick][0], real: PRE[z.p.pick][1] });
      else if (k !== 'pick' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the good guess. Few rows match, and fetching them one by one through the index is right.', set: { pick: 'good', guess: 20, real: 25 }, play: true },
      { t: 'Play many rows with a good guess. Now reading the whole table is cheaper, and the planner sees it.', set: { pick: 'many', guess: 30000, real: 31000 }, play: true },
      { t: 'Play old statistics. The planner expects 1 row, 30,000 come, and it fetches them one by one.', set: { pick: 'old', guess: 1, real: 30000 }, play: true }
    ],
    code: {
      python: `def plan(guess):
@one     by_index = 3 + 1 * guess      # tree levels, then one page per row
@all     by_scan = 1200                # every page of the table, once
@min     return min(by_index, by_scan)

@run # the query runs with the plan, but on the real rows
@bill pages = 3 + 1 * real_rows if plan_is_index else 1200`
    },
    frames(p) {
      const gi = 3 + p.guess, ri = 3 + p.real, ix = gi < TABLE, bill = ix ? ri : TABLE, best = Math.min(ri, TABLE), bad = bill > best * 1.5;
      const n = v => v.toLocaleString('en-US');
      const fr = [
        { s: 0, say: `The planner has not read the table yet. It only has statistics, a small summary from the last time somebody looked, and they say that ${n(p.guess)} rows match.`, calc: `guess = ${n(p.guess)} rows`, line: 'one' },
        { s: 1, say: `Way one is the index. It reads 3 pages of the tree and then about one page for each expected row, together ${n(gi)}.`, calc: `index: 3 + ${n(p.guess)} = ${n(gi)} pages`, line: 'one' },
        { s: 2, say: `Way two is the full scan. It reads all ${n(TABLE)} pages of the table, however many rows match.`, calc: `scan: ${n(TABLE)} pages`, line: 'all' },
        { s: 3, say: `The planner takes the ${ix ? 'index' : 'full scan'}. For the guessed number of rows it is the cheaper way.`, calc: `min(${n(gi)}, ${n(TABLE)}) → ${ix ? 'index' : 'scan'}`, line: 'min' },
        { s: 4, say: `Now the query runs and ${n(p.real)} rows match. The plan is not changed while it runs, so it reads ${n(bill)} pages.`, calc: `real rows ${n(p.real)}, pages read ${n(bill)}`, line: ['run', 'bill'] },
        { s: 5, fin: true, say: bad ? `The wrong guess was expensive. The other way would have needed ${n(best)} pages, and we read ${n(bill)}.` : `The guess was good enough. No other way would have been much cheaper for these rows.`, calc: `best possible ${n(best)}, paid ${n(bill)}`, line: 'bill' }
      ];
      return fr.map(f => Object.assign(f, { gi, ri, ix, bill, best, bad, p: { ...p } }));
    },
    paint(z, f) {
      const c = z.col, n = v => v.toLocaleString('en-US');
      const mx = Math.log10(60000), W = v => Math.log10(Math.max(1.2, v)) / mx;
      FDZ.node(z, 14, 12, 200, 56, 'Statistics', `expect ${n(f.p.guess)} matching rows`, { on: f.s === 0, col: 'accent' });
      FDZ.node(z, 230, 12, 200, 56, 'Planner', f.s >= 3 ? `takes the ${f.ix ? 'index' : 'full scan'}` : 'compares the ways', { on: f.s >= 1 && f.s <= 3, col: 'purple' });
      FDZ.node(z, 446, 12, 200, 56, 'Query runs', f.s >= 4 ? `${n(f.p.real)} rows really match` : 'not yet', { on: f.s >= 4, col: f.s >= 4 ? (f.bad ? 'red' : 'green') : undefined, dim: f.s < 4 });
      D.text(z.g, 'pages to read, by the guess', 14, 100, { s: 12, b: true, c: c.ink });
      const row = (y, name, v, show, col, mark) => {
        D.text(z.g, name, 14, y + 16, { s: 12, c: show ? c.ink : c.ink2, b: mark });
        MLZ.rr(z.g, 130, y + 2, 420, 20, 5, { fill: c.bg, stroke: c.line, w: 1 });
        if (show) { MLZ.rr(z.g, 130, y + 2, Math.max(5, 420 * W(v)), 20, 5, { fill: FDZ.col(z, col) }); D.text(z.g, n(v), 558, y + 17, { s: 12, b: true, c: c.ink }); }
        if (mark) MLZ.rr(z.g, 126, y - 2, 428, 28, 7, { stroke: FDZ.col(z, 'purple'), w: 2.2 });
      };
      row(110, 'index', f.gi, f.s >= 1, 'accent', f.s >= 3 && f.ix);
      row(146, 'full scan', TABLE, f.s >= 2, 'orange', f.s >= 3 && !f.ix);
      if (f.s >= 4) {
        D.text(z.g, 'pages really read', 14, 206, { s: 12, b: true, c: c.ink });
        row(216, f.ix ? 'index' : 'full scan', f.bill, true, f.bad ? 'red' : 'green');
        if (f.s >= 5) row(252, 'best way', f.best, true, 'green');
      }
      D.text(z.g, 'The bars grow by powers of ten: a bar that is a little longer means many times more pages.', 14, 312, { s: 11, c: c.ink2 });
      if (f.fin) FDZ.banner(z, f.bad ? `${SDZ.r(f.bill / f.best, 0)} times more pages than needed` : 'A good plan', !f.bad);
    }
  });
})();

/* =====================================================================================================
   3.1  A transfer with and without a transaction, with a crash after any step
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdbtxn', {
    title: 'A transfer that stops in the middle',
    sub: 'Asha sends money to Bilal in two writes. Choose where the program crashes and whether the two writes are wrapped in a transaction. Each Step runs one line.',
    ask: 'Your bank takes the money from one account, and then the power goes out before it reaches the other. Where is the money?',
    rule: 'ALL THE WRITES OF A TRANSACTION HAPPEN, OR NONE OF THEM',
    take: f => { const l = f[f.length - 1]; const t = l.a + l.b; return t === 2300 ? (l.p.crash === '0' ? 'Both writes arrived and the total is still 2,300.' : `The crash did no harm. ${l.p.tx ? 'The database threw the half finished work away, or had already kept all of it.' : 'It came before anything was written or after both writes.'}`) : `${2300 - t} rupees are gone. One write was saved and the other never happened, because nothing told the database that they belong together.`; },
    W: 660, H: 390,
    params: [
      { k: 'tx', label: 'Use a transaction', type: 'check', v: false },
      { k: 'crash', label: 'The program crashes', type: 'select', v: '1', opts: [['0', 'Never'], ['1', 'After the first write'], ['2', 'After the second write, before COMMIT'], ['3', 'After COMMIT']] },
      { k: 'amount', label: 'Amount (rupees)', min: 100, max: 2000, step: 100, v: 500 }
    ],
    tips: [
      { t: 'No transaction, crash after the first write. The money is gone.', set: { tx: false, crash: '1', amount: 500 }, play: true },
      { t: 'The same crash with a transaction. The first write is taken back.', set: { tx: true, crash: '1', amount: 500 }, play: true },
      { t: 'Crash after COMMIT. The transfer stays, because the promise was already given.', set: { tx: true, crash: '3', amount: 500 }, play: true }
    ],
    code: {
      sql: `@begin BEGIN;
@w1 UPDATE account SET balance = balance - 500 WHERE owner = 'Asha';
@w2 UPDATE account SET balance = balance + 500 WHERE owner = 'Bilal';
@commit COMMIT;`
    },
    frames(p) {
      const A = 2000, B = 300, m = p.amount, tx = p.tx, k = +p.crash, fr = [];
      const n = v => v.toLocaleString('en-US');
      // a, b: what everybody else sees. da, db: what the running program sees
      const add = o => fr.push(Object.assign({ a: A, b: B, da: A, db: B, st: 'run' }, o));
      add({ say: `Asha has ${n(A)} rupees and Bilal has ${n(B)}. The total is ${n(A + B)}, and a transfer must not change it.`, calc: `total = ${n(A + B)}`, line: [] });
      if (tx) add({ open: true, say: 'BEGIN opens a transaction. From now on the database keeps the changes apart until it hears COMMIT.', calc: 'BEGIN', line: 'begin' });
      const s1 = tx ? { a: A, b: B, open: true } : { a: A - m, b: B };
      add({ ...s1, da: A - m, db: B, say: `${n(m)} rupees leave the account of Asha. ${tx ? 'Only this transaction can see it, everybody else still sees the old balance.' : 'The database saves it at once and everybody can see it.'}`, calc: `Asha: ${n(A)} − ${n(m)} = ${n(A - m)}`, line: 'w1' });
      if (k === 1) {
        add({ ...s1, da: A - m, st: 'crash', open: tx, say: 'The program crashes. The second write will never be sent.', calc: 'crash after write 1', line: 'w1' });
        add({ a: tx ? A : A - m, b: B, da: tx ? A : A - m, db: B, st: 'end', fin: true, say: tx ? 'The database notices that the connection is gone and rolls back. The first write is thrown away, as if it had never been made.' : `Nobody cleans up. Asha has paid, Bilal has received nothing, and the total is now ${n(A + B - m)}.`, calc: tx ? `ROLLBACK, total = ${n(A + B)}` : `total = ${n(A + B - m)} ✗`, line: [] });
        return fr.map(f => Object.assign(f, { p: { ...p } }));
      }
      const s2 = tx ? { a: A, b: B, open: true } : { a: A - m, b: B + m };
      add({ ...s2, da: A - m, db: B + m, say: `${n(m)} rupees arrive at the account of Bilal. ${tx ? 'Both writes are done and still private.' : 'Now the total is right again.'}`, calc: `Bilal: ${n(B)} + ${n(m)} = ${n(B + m)}`, line: 'w2' });
      if (k === 2) {
        add({ ...s2, da: A - m, db: B + m, st: 'crash', open: tx, say: 'The program crashes after the second write.', calc: 'crash after write 2', line: 'w2' });
        add({ a: s2.a, b: s2.b, da: s2.a, db: s2.b, st: 'end', fin: true, say: tx ? 'The database rolls back both writes, because it never heard COMMIT. The program must send the transfer again.' : 'Both writes were already saved, so this crash was harmless by luck.', calc: `total = ${n(A + B)}`, line: [] });
        return fr.map(f => Object.assign(f, { p: { ...p } }));
      }
      if (tx) add({ a: A - m, b: B + m, da: A - m, db: B + m, say: 'COMMIT makes both writes visible at the same moment. The database answers only after it has noted them safely on disk.', calc: 'COMMIT ✓', line: 'commit' });
      if (k === 3) add({ a: A - m, b: B + m, da: A - m, db: B + m, st: 'crash', say: 'The program crashes after the end. Nothing is lost, because the work was complete.', calc: 'crash after COMMIT', line: tx ? 'commit' : 'w2' });
      add({ a: A - m, b: B + m, da: A - m, db: B + m, st: 'end', fin: true, say: `The transfer is complete. The total is still ${n(A + B)}.`, calc: `${n(A - m)} + ${n(B + m)} = ${n(A + B)}`, line: [] });
      return fr.map(f => Object.assign(f, { p: { ...p } }));
    },
    paint(z, f) {
      const c = z.col, n = v => v.toLocaleString('en-US');
      const acct = (x, y, who, v, was, col) => {
        MLZ.rr(z.g, x, y, 130, 58, 9, { fill: v !== was ? FDZ.tint(z, col, 0.28) : c.surf, stroke: v !== was ? FDZ.col(z, col) : c.line, w: v !== was ? 2 : 1.2 });
        D.text(z.g, who, x + 10, y + 19, { s: 12, c: c.ink2 }); D.text(z.g, n(v), x + 10, y + 44, { s: 18, b: true, c: c.ink });
      };
      D.text(z.g, 'What the program is doing', 14, 24, { s: 12.5, b: true, c: c.ink });
      MLZ.rr(z.g, 14, 34, 300, 112, 11, { stroke: f.open ? FDZ.col(z, 'purple') : c.line, w: f.open ? 2.4 : 1, dash: f.open ? [6, 4] : undefined });
      acct(24, 44, 'Asha', f.da, 2000, 'orange'); acct(174, 44, 'Bilal', f.db, 300, 'orange');
      D.text(z.g, f.open ? 'private until COMMIT' : f.p.tx ? 'no open transaction' : 'every write is saved at once', 24, 130, { s: 11.5, c: c.ink2 });
      D.text(z.g, 'What everybody else sees', 346, 24, { s: 12.5, b: true, c: c.ink });
      MLZ.rr(z.g, 346, 34, 300, 112, 11, { stroke: c.line, w: 1 });
      acct(356, 44, 'Asha', f.a, 2000, 'green'); acct(506, 44, 'Bilal', f.b, 300, 'green');
      const t = f.a + f.b;
      D.text(z.g, `total ${n(t)}${t === 2300 ? '' : '   ' + n(2300 - t) + ' missing'}`, 356, 130, { s: 12, b: true, c: t === 2300 ? c.ink : c.red });
      const L = (f.p.tx ? ['BEGIN'] : []).concat([`take ${n(f.p.amount)} from Asha`, `give ${n(f.p.amount)} to Bilal`], f.p.tx ? ['COMMIT'] : []);
      const w = (632 - (L.length - 1) * 12) / L.length;
      const doneN = f.da === 2000 && !f.open && f.st !== 'end' ? 0 : null;
      L.forEach((s, i) => {
        const isW1 = s.startsWith('take'), isW2 = s.startsWith('give');
        const on = doneN === 0 ? false : s === 'BEGIN' ? true : isW1 ? f.da < 2000 : isW2 ? f.db > 300 : f.a < 2000 && f.b > 300;
        FDZ.node(z, 14 + i * (w + 12), 176, w, 40, s, '', { on, col: on ? 'accent' : undefined, dim: !on });
      });
      if (f.st === 'crash') { MLZ.rr(z.g, 230, 244, 200, 42, 10, { fill: FDZ.tint(z, 'red', 0.3), stroke: FDZ.col(z, 'red'), w: 2.4 }); D.text(z.g, 'program crashed', 330, 266, { a: 'center', bl: 'middle', s: 14, b: true, c: c.ink }); }
      if (f.fin) FDZ.banner(z, t === 2300 ? 'The money is all there' : `${n(2300 - t)} rupees have vanished`, t === 2300);
    }
  });
})();

/* =====================================================================================================
   3.1  Two buyers at the same time: the lost update and three cures
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const plan = {
    naive: [
      ['A', 'q', 'SELECT seats', s => `Buyer A reads the number of seats and gets ${s}.`],
      ['B', 'q', 'SELECT seats', s => `Buyer B reads it too, a moment later, and also gets ${s}. Nobody has written yet.`],
      ['A', 'w', s => `SET seats = ${s - 1}`, s => `Buyer A writes ${s} − 1 = ${s - 1}. That is right so far.`],
      ['B', 'w', s => `SET seats = ${s - 1}`, s => `Buyer B also writes ${s} − 1 = ${s - 1}. It worked with an old number and covers the write of A.`]
    ],
    lock: [
      ['A', 'l', 'SELECT … FOR UPDATE', s => `Buyer A reads ${s} and locks the row. The lock says: I am going to change this.`],
      ['B', 'x', 'SELECT … FOR UPDATE', () => 'Buyer B asks for the same row and has to wait. The database does not answer yet.'],
      ['A', 'w', s => `SET seats = ${s - 1}, COMMIT`, s => `Buyer A writes ${s - 1} and commits. The commit gives the lock back.`],
      ['B', 'l', s => `gets ${s - 1} and the lock`, s => `Buyer B gets its answer now, and it is the new number ${s - 1}.`],
      ['B', 'w', s => `SET seats = ${s - 2}`, s => `Buyer B writes ${s - 1} − 1 = ${s - 2}. Nothing was lost.`]
    ],
    atomic: [
      ['A', 'w', 'SET seats = seats − 1', s => `Buyer A sends one statement. The database reads ${s} and writes ${s - 1} in one go, with the row locked.`],
      ['B', 'w', 'SET seats = seats − 1', s => `Buyer B sends the same statement. The database reads the fresh ${s - 1} and writes ${s - 2}.`]
    ]
  };
  CW.trace('sdbiso', {
    title: 'Two buyers, one number',
    sub: 'Two people buy a seat at the same moment. Choose how the purchase is written. Each Step sends one message to the database in the middle.',
    ask: 'Ten seats are free and two people buy one each. How can the system say that nine are left?',
    rule: 'READ, THINK, WRITE IS SAFE ONLY IF NOBODY CAN WRITE IN BETWEEN',
    take: f => { const l = f[f.length - 1]; return l.v === l.p.seats - 2 ? `${l.p.seats} − 2 = ${l.v}. The second buyer saw the work of the first one before it wrote.` : `Two seats were sold and the number went down by one. Both buyers calculated from the same old value. This is called a lost update.`; },
    W: 660, H: 400,
    params: [
      { k: 'how', label: 'How the purchase is written', type: 'select', v: 'naive', opts: [['naive', 'Read, then write'], ['lock', 'Read with FOR UPDATE'], ['atomic', 'One UPDATE statement']] },
      { k: 'seats', label: 'Free seats at the start', min: 2, max: 99, v: 10 }
    ],
    tips: [
      { t: 'Play read, then write. Both read the same number and one sale is lost.', set: { how: 'naive', seats: 10 }, play: true },
      { t: 'Play FOR UPDATE. The second buyer waits for the first one.', set: { how: 'lock', seats: 10 }, play: true },
      { t: 'Play the single statement. It is the shortest cure, when the change is simple enough.', set: { how: 'atomic', seats: 10 }, play: true }
    ],
    code: {
      sql: `-- read, then write
@q SELECT seats FROM show WHERE id = 1;            -- 10
@w UPDATE show SET seats = 9 WHERE id = 1;         -- calculated by the program

-- read with a lock
@l SELECT seats FROM show WHERE id = 1 FOR UPDATE; -- others must wait

-- one statement
@a UPDATE show SET seats = seats - 1 WHERE id = 1;`
    },
    frames(p) {
      const s = p.seats, L = plan[p.how], fr = [{ n: 0, v: s, say: `There are ${s} free seats. Buyer A and buyer B press Buy at the same moment.`, calc: `seats = ${s}`, line: [] }];
      let v = s, a = 0;
      L.forEach((m, i) => {
        if (m[1] === 'w') { a++; v = p.how === 'naive' ? s - 1 : s - a; }
        const t = typeof m[2] === 'function' ? m[2](s) : m[2];
        fr.push({ n: i + 1, v, say: m[3](s), calc: `${m[0]}: ${t.replace('SELECT … FOR UPDATE', 'locked read')}${m[1] === 'x' ? ', waits' : ''} → seats = ${v}`, line: m[1] === 'q' ? 'q' : m[1] === 'l' || m[1] === 'x' ? 'l' : p.how === 'atomic' ? 'a' : 'w' });
      });
      fr.push({ n: L.length, v, fin: true, say: v === s - 2 ? `Two seats were sold and ${v} are left. That is correct.` : `Two seats were sold and the database says ${v} are left. It should say ${s - 2}.`, calc: `${s} − 2 = ${s - 2}, stored: ${v} ${v === s - 2 ? '✓' : '✗'}`, line: [] });
      return fr.map(f => Object.assign(f, { L, p: { ...p } }));
    },
    paint(z, f) {
      const c = z.col, s = f.p.seats;
      const xs = SDZ.lanes(z, ['Buyer A', 'Database', 'Buyer B'], 80, z.W - 80, 10, 290);
      const lockOn = f.p.how === 'lock' && f.n >= 1 && f.n < f.L.length + 1 && !f.fin;
      f.L.forEach((m, i) => {
        if (i >= f.n) return;
        const y = 58 + i * 48, x = m[0] === 'A' ? xs[0] : xs[2], t = typeof m[2] === 'function' ? m[2](s) : m[2];
        const col = m[1] === 'q' ? 'accent' : m[1] === 'x' ? 'red' : m[1] === 'l' ? 'purple' : 'orange';
        const back = m[0] === 'B' && m[1] === 'l';
        if (back) SDZ.msg(z, xs[1], x, y, y + 10, t, { col }); else SDZ.msg(z, x, xs[1], y, y + 10, t, { col, dash: m[1] === 'x' ? [5, 4] : undefined });
        if (m[1] === 'x') D.text(z.g, 'waiting', x, y + 32, { a: 'center', s: 11, b: true, c: c.red });
        if (m[1] === 'q') D.text(z.g, 'has ' + s, x, y + 28, { a: 'center', s: 11, b: true, c: c.ink });
      });
      MLZ.rr(z.g, xs[1] - 92, 304, 184, 34, 8, { fill: FDZ.tint(z, f.v === s ? 'accent' : 'green', 0.24), stroke: lockOn ? FDZ.col(z, 'purple') : c.line, w: lockOn ? 2.6 : 1.2 });
      D.text(z.g, `row: seats = ${f.v}${lockOn ? '  locked' : ''}`, xs[1], 322, { a: 'center', bl: 'middle', s: 13, b: true, c: c.ink });
      if (f.fin) FDZ.banner(z, f.v === s - 2 ? 'Correct' : 'One sale was lost', f.v === s - 2);
    }
  });
})();

/* =====================================================================================================
   3.2  The same people as rows in three tables or as documents: how many places one question touches
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const P = [['Asha', ['Lotus', 'Orbit']], ['Bilal', ['Orbit']], ['Chen', ['Lotus']], ['Dina', ['Lotus', 'Tern']]];
  const CO = ['Lotus', 'Orbit', 'Tern'];
  const JOBS = P.flatMap((p, i) => p[1].map(c => [i, CO.indexOf(c)]));
  CW.trace('sddocrel', {
    title: 'Rows in tables or one document',
    sub: 'Four people and the companies they worked for, stored in two ways. Choose a question. Each Step touches one row or one document.',
    ask: 'A profile page needs everything about one person. A company changes its name. Which way of storing makes which of the two easy?',
    rule: 'KEEP TOGETHER WHAT IS READ TOGETHER.  KEEP ONCE WHAT CHANGES ALONE',
    take: f => { const l = f[f.length - 1]; return `${l.p.shape === 'doc' ? 'As documents' : 'As tables'}, this question touched ${l.n} place${l.n === 1 ? '' : 's'}. ${l.p.q === 'profile' ? 'One document holds the whole page. The tables need one stop for each piece.' : l.p.q === 'rename' ? 'A name that is stored once changes once. A name copied into documents must be changed in each of them.' : 'The tables can answer from the side of the company. The documents have to be opened one by one, unless an index helps.'}`; },
    W: 660, H: 400,
    params: [
      { k: 'shape', label: 'Stored as', type: 'select', v: 'rel', opts: [['rel', 'Rows in tables'], ['doc', 'One document for each person']] },
      { k: 'q', label: 'Question', type: 'select', v: 'profile', opts: [['profile', 'Show the profile of Asha'], ['rename', 'Rename the company Lotus'], ['who', 'Who worked at Orbit']] }
    ],
    tips: [
      { t: 'Show one profile from tables. The person, her jobs and each company are separate stops.', set: { shape: 'rel', q: 'profile' }, play: true },
      { t: 'Show the same profile as a document. One stop is enough.', set: { shape: 'doc', q: 'profile' }, play: true },
      { t: 'Now rename Lotus with documents. Every copy must be found and changed.', set: { shape: 'doc', q: 'rename' }, play: true },
      { t: 'Ask for all people of Orbit with documents. All four must be opened.', set: { shape: 'doc', q: 'who' }, play: true }
    ],
    code: {
      python: `# rows in tables
@rp person  = {"id": 0, "name": "Asha"}
@rj job     = {"person_id": 0, "company_id": 0}
@rc company = {"id": 0, "name": "Lotus"}

# one document
@doc doc = {"name": "Asha",
@dj        "jobs": [{"company": "Lotus"}, {"company": "Orbit"}]}`
    },
    frames(p) {
      const T = [], go = (kind, i, say, calc, line, o = {}) => T.push({ kind, i, say, calc, line, ...o });
      if (p.shape === 'rel') {
        if (p.q === 'profile') {
          go('person', 0, 'The first stop is the row of Asha in the table person.', 'person 0', 'rp');
          JOBS.forEach((j, k) => { if (j[0] === 0) { go('job', k, `A row in job says that Asha worked at company ${j[1]}.`, `job ${k}`, 'rj'); go('company', j[1], `The row of company ${j[1]} gives the name, ${CO[j[1]]}.`, `company ${j[1]} = ${CO[j[1]]}`, 'rc'); } });
        } else if (p.q === 'rename') go('company', 0, 'The name Lotus is stored in one row, so one change is enough.', 'company 0 changed', 'rc', { w: true });
        else {
          go('company', 1, 'The row of Orbit has the number 1.', 'company 1', 'rc');
          JOBS.forEach((j, k) => { if (j[1] === 1) { go('job', k, `A row in job points to company 1 and to person ${j[0]}.`, `job ${k} → person ${j[0]}`, 'rj'); go('person', j[0], `Person ${j[0]} is ${P[j[0]][0]}.`, P[j[0]][0] + ' ✓', 'rp', { hit: true }); } });
        }
      } else if (p.q === 'profile') go('doc', 0, 'The document of Asha holds her name, her jobs and the names of the companies.', 'document 0', ['doc', 'dj']);
      else P.forEach((x, i) => {
        const has = x[1].includes(p.q === 'rename' ? 'Lotus' : 'Orbit');
        go('doc', i, p.q === 'rename' ? (has ? `The document of ${x[0]} contains the name Lotus, so it is rewritten.` : `The document of ${x[0]} does not contain it, but it had to be opened to know that.`) : (has ? `The document of ${x[0]} mentions Orbit, so ${x[0]} belongs to the answer.` : `The document of ${x[0]} was opened for nothing.`), `document ${i}: ${has ? '✓' : 'no'}`, 'dj', { w: p.q === 'rename' && has, hit: has });
      });
      const fr = [{ n: 0, say: p.shape === 'rel' ? 'Three tables hold the facts. Each name is stored once, and numbers connect the rows.' : 'Four documents hold the same facts. Each one contains everything about one person.', calc: p.shape === 'rel' ? '3 tables' : '4 documents', line: p.shape === 'rel' ? ['rp', 'rj', 'rc'] : ['doc', 'dj'] }];
      T.forEach((t, i) => fr.push({ n: i + 1, ...t }));
      const ws = T.filter(t => t.w).length;
      fr.push({ n: T.length, fin: true, say: `The question touched ${T.length} place${T.length === 1 ? '' : 's'}${ws ? ` and changed ${ws}` : ''}.`, calc: `touched ${T.length}`, line: [] });
      return fr.map(f => Object.assign(f, { T, p: { ...p } }));
    },
    paint(z, f) {
      const c = z.col, done = f.T.slice(0, f.n);
      const on = k => done.filter(t => t.kind === k).map(t => t.i);
      const wr = done.some(t => t.w);
      if (f.p.shape === 'rel') {
        SDT.table(z, 20, 46, 'person', [['id', 40], ['name', 90]], P.map((p, i) => [i, p[0]]), { on: on('person') });
        SDT.table(z, 210, 46, 'job', [['person_id', 85], ['company_id', 95]], JOBS, { on: on('job'), onCol: 'accent' });
        SDT.table(z, 450, 46, 'company', [['id', 40], ['name', 110]], CO.map((n, i) => [i, wr && i === 0 ? 'Lotus Labs' : n]), { on: on('company'), onCol: wr ? 'orange' : 'green' });
        MLZ.wrap(z.g, 'Lines between the tables are only numbers. To show a page the database follows them from row to row.', 20, 254, 600, { s: 12, c: c.ink2, lh: 17 });
      } else P.forEach((p, i) => {
        const t = done.find(x => x.i === i), nm = n => n === 'Lotus' && t && t.w ? 'Lotus Labs' : n;
        const x = 20 + (i % 2) * 318, y = 26 + Math.floor(i / 2) * 124;
        MLZ.rr(z.g, x, y, 302, 110, 9, { fill: t ? FDZ.tint(z, t.w ? 'orange' : t.hit || f.p.q === 'profile' ? 'green' : 'red', 0.22) : c.surf, stroke: t ? FDZ.col(z, t.w ? 'orange' : t.hit || f.p.q === 'profile' ? 'green' : 'red') : c.line, w: t ? 2 : 1.2 });
        ['{ "name": "' + p[0] + '",', '  "jobs": ['].concat(p[1].map(n => `    { "company": "${nm(n)}" }`), ['  ] }']).forEach((s, k) => D.text(z.g, s, x + 12, y + 22 + k * 18, { s: 12, mono: true, c: c.ink }));
      });
      D.text(z.g, `places touched: ${f.n}`, 20, 318, { s: 14, b: true, c: c.ink });
      if (f.fin) FDZ.banner(z, `${f.n} place${f.n === 1 ? '' : 's'} touched for this question`, f.n <= 2);
    }
  });
})();

/* =====================================================================================================
   3.2  A wide column table: the partition key picks the machine, the clustering key sorts inside
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const node = k => { let h = 7; for (const ch of k) h = (h * 31 + ch.charCodeAt(0)) % 9973; return h % 3; };
  CW.trace('sdwide', {
    title: 'Partition key and clustering key',
    sub: 'Chat messages arrive as channel and day-time, for example a1-09 is channel a, day 1, 09 o\u2019clock. The partition key decides on which machine a message lives, the clustering key keeps the messages of a partition in order. The last Step reads the newest messages of channel a.',
    ask: 'A chat holds a billion messages. How can it show the last three of one channel without searching?',
    rule: 'PARTITION KEY → WHICH MACHINE.  CLUSTERING KEY → WHICH ORDER INSIDE',
    take: f => { const l = f[f.length - 1]; return `The newest messages of channel a came from ${l.parts} partition${l.parts === 1 ? '' : 's'}. ${l.p.key === 'ch' ? `But the partition of the busiest channel holds ${l.big} of ${l.total} messages and grows for ever.` : 'With the day in the key no partition grows for ever, and a read of old messages has to visit several.'}`; },
    W: 660, H: 346,
    params: [
      { k: 'key', label: 'Partition key', type: 'select', v: 'ch', opts: [['ch', 'channel'], ['day', 'channel and day']] },
      { k: 'msgs', label: 'Messages in order of arrival', type: 'text', v: 'a1-09 b1-10 a1-12 a1-11 c1-08 a2-07 b2-09 a2-10' },
      { k: 'last', label: 'Newest messages to read', min: 1, max: 5, v: 3 }
    ],
    tips: [
      { t: 'Play with the channel as the key. Look at message a1-11, which arrives late and is still put into the right place.', set: { key: 'ch', msgs: 'a1-09 b1-10 a1-12 a1-11 c1-08 a2-07 b2-09 a2-10', last: 3 }, play: true },
      { t: 'Add the day to the key. The partitions stay small, and reading three messages needs two of them.', set: { key: 'day', msgs: 'a1-09 b1-10 a1-12 a1-11 c1-08 a2-07 b2-09 a2-10', last: 3 }, play: true },
      { t: 'One loud channel. All of its messages land on the same machine.', set: { key: 'ch', msgs: 'a1-01 a1-02 a1-03 a1-04 a1-05 a1-06 a1-07 b1-01', last: 3 }, play: true }
    ],
    code: {
      sql: `@t CREATE TABLE message (
@t     channel text, day int, hour int, body text,
@ch     PRIMARY KEY ((channel), day, hour)       -- or
@day     PRIMARY KEY ((channel, day), hour)
@t );
@w INSERT INTO message (channel, day, hour, body) VALUES (...);
@r SELECT * FROM message WHERE channel = 'a'
@r  ORDER BY day DESC, hour DESC LIMIT 3;`
    },
    frames(p) {
      const M = String(p.msgs).toLowerCase().split(/[\s,]+/).filter(Boolean).map(t => { const m = /^([a-f])(\d)-(\d\d)$/.exec(t); if (!m) throw new Error('Write each message like a1-09: a channel from a to f, a day from 0 to 9, a dash and two digits for the hour.'); return { t, ch: m[1], day: +m[2], h: +m[3] }; });
      if (!M.length || M.length > 14) throw new Error('Type 1 to 14 messages.');
      const parts = {}, snap = () => Object.fromEntries(Object.entries(parts).map(([k, v]) => [k, v.slice()]));
      const kl = p.key === 'ch' ? 'ch' : 'day';
      const fr = [{ parts: {}, say: `Three machines share the table. The partition key is ${p.key === 'ch' ? 'the channel' : 'the channel together with the day'}.`, calc: `key = ${p.key === 'ch' ? '(channel)' : '(channel, day)'}`, line: ['t', kl] }];
      M.forEach(m => {
        const k = p.key === 'ch' ? m.ch : m.ch + m.day;
        const isNew = !parts[k]; const L = parts[k] = parts[k] || [];
        L.push(m); L.sort((a, b) => a.day - b.day || a.h - b.h); const at = L.indexOf(m), late = at < L.length - 1;
        fr.push({ parts: snap(), now: m.t, k, say: `Message ${m.t} goes to partition ${k} on machine ${node(k) + 1}. ${isNew ? 'The hash of the key chose the machine, and the partition is new.' : late ? 'It arrived late, and it is still put between the others, because the partition is kept in order of time.' : 'It is the newest one there, so it stands at the end.'}`, calc: `hash(${k}) → machine ${node(k) + 1}, place ${at + 1}`, line: ['w', kl] });
      });
      const mine = M.filter(m => m.ch === 'a').sort((a, b) => b.day - a.day || b.h - a.h).slice(0, p.last);
      const pk = [...new Set(mine.map(m => p.key === 'ch' ? m.ch : m.ch + m.day))];
      fr.push({ parts: snap(), read: mine.map(m => m.t), fin: true, say: mine.length ? `The newest ${mine.length} messages of channel a stand next to each other. The read goes to ${pk.length} partition${pk.length === 1 ? '' : 's'} (${pk.join(', ')}) and takes them from the end.` : 'Channel a has no messages, so the read finds an empty partition.', calc: `read ${mine.map(m => m.t).join(', ') || 'nothing'}`, line: 'r' });
      const big = Math.max(...Object.values(parts).map(v => v.length));
      return fr.map(f => Object.assign(f, { p: { ...p }, npk: pk.length, partsN: pk.length, big, total: M.length })).map(f => Object.assign(f, f.fin ? { all: f.parts, parts: pk.length, shown: f.parts } : { shown: f.parts }));
    },
    paint(z, f) {
      const c = z.col, w = 206, S = f.shown;
      for (let i = 0; i < 3; i++) {
        const x = 14 + i * (w + 8);
        MLZ.rr(z.g, x, 10, w, 280, 11, { fill: c.surf, stroke: c.line, w: 1.2 });
        D.text(z.g, 'machine ' + (i + 1), x + 10, 30, { s: 12.5, b: true, c: c.ink });
        let y = 42, hidden = 0;
        Object.keys(S).filter(k => node(k) === i).sort().forEach(k => {
          const L = S[k], rows = Math.ceil(L.length / 3), h = 24 + rows * 24;
          if (y + h > 274) { hidden++; return; }
          const on = f.k === k;
          MLZ.rr(z.g, x + 8, y, w - 16, h, 7, { fill: on ? FDZ.tint(z, 'accent', 0.2) : c.bg, stroke: on ? FDZ.col(z, 'accent') : c.line, w: on ? 2 : 1 });
          D.text(z.g, 'partition ' + k, x + 15, y + 15, { s: 11, b: true, c: c.ink });
          L.forEach((m, j) => {
            const bx = x + 13 + (j % 3) * 60, by = y + 21 + Math.floor(j / 3) * 24, rd = f.read && f.read.includes(m.t), nw = f.now === m.t && on;
            MLZ.rr(z.g, bx, by, 57, 20, 5, { fill: rd ? FDZ.tint(z, 'green', 0.4) : nw ? FDZ.tint(z, 'orange', 0.35) : c.surf, stroke: rd ? FDZ.col(z, 'green') : nw ? FDZ.col(z, 'orange') : c.line, w: rd || nw ? 2 : 1 });
            D.text(z.g, m.t, bx + 28.5, by + 11, { a: 'center', bl: 'middle', s: 11, b: rd || nw, c: c.ink });
          });
          y += h + 8;
        });
        if (hidden) D.text(z.g, `and ${hidden} more`, x + w - 10, 30, { a: 'right', s: 11, c: c.ink2 });
      }
      if (f.fin) FDZ.banner(z, f.read.length ? `Newest ${f.read.length} of channel a from ${f.npk} partition${f.npk === 1 ? '' : 's'}` : 'Nothing to read', f.read.length > 0);
    }
  });
})();

/* =====================================================================================================
   3.2  Friends of friends: how the number of people grows with each hop
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const N = [['Asha', 60, 190], ['Bilal', 190, 90], ['Chen', 190, 190], ['Dina', 190, 290], ['Emil', 330, 50], ['Farah', 330, 130], ['Gita', 330, 210], ['Hugo', 330, 300], ['Ines', 470, 80], ['Jaya', 470, 170], ['Kofi', 470, 260], ['Lena', 600, 120], ['Musa', 600, 230]];
  const E = [[0, 1], [0, 2], [0, 3], [1, 4], [1, 5], [2, 5], [2, 6], [3, 6], [3, 7], [4, 8], [5, 8], [5, 9], [6, 9], [6, 10], [7, 10], [8, 11], [9, 11], [9, 12], [10, 12], [1, 2]];
  CW.trace('sdgraph', {
    title: 'Hop by hop through a network',
    sub: 'People are nodes and friendships are edges. Choose where to start and how far to go. Each Step follows all edges of one more hop.',
    ask: 'A network shows you the friends of your friends. Why is that easy for two steps and hard for five?',
    rule: 'EACH HOP LOOKS AT ALL EDGES OF THE PEOPLE FOUND IN THE HOP BEFORE',
    take: f => { const l = f[f.length - 1]; return `${l.p.hops} hop${l.p.hops > 1 ? 's' : ''} from ${N[l.p.start][0]} reached ${l.seen.length - 1} of ${N.length - 1} people and looked at ${l.edges} edge ends. In a real network each person has hundreds of friends, so every further hop costs hundreds of times more.`; },
    W: 660, H: 400,
    params: [
      { k: 'start', label: 'Start with', type: 'select', v: '0', opts: N.map((n, i) => [String(i), n[0]]) },
      { k: 'hops', label: 'Number of hops', min: 1, max: 5, v: 3 }
    ],
    tips: [
      { t: 'Start with Asha and go three hops. People that were found before are not visited again.', set: { start: '0', hops: 3 }, play: true },
      { t: 'Start in the middle with Farah. Two hops reach nearly everybody.', set: { start: '5', hops: 2 }, play: true }
    ],
    code: {
      python: `def reach(start, hops):
@init     seen, border = {start}, [start]
@hop     for _ in range(hops):
@next         found = []
@edge         for person in border:
@look             for friend in friends_of(person):
@new                 if friend not in seen:
@add                     seen.add(friend); found.append(friend)
@move         border = found
    return seen`,
      sql: `WITH RECURSIVE reach (person, hops) AS (
@init     SELECT 1, 0
@hop   UNION
@edge     SELECT k.b, r.hops + 1
@look     FROM reach r JOIN knows k ON k.a = r.person
@next     WHERE r.hops < 3
)
SELECT DISTINCT person FROM reach;`
    },
    frames(p) {
      const s = +p.start; let seen = [s], border = [s], edges = 0; const level = { [s]: 0 };
      const fr = [{ h: 0, say: `We begin with ${N[s][0]}. Only this one person is known so far.`, calc: 'found: 1', line: 'init' }];
      const used = [];
      for (let h = 1; h <= p.hops; h++) {
        const found = [], from = border.slice(); let looked = 0;
        border.forEach(a => E.forEach((e, i) => { const b = e[0] === a ? e[1] : e[1] === a ? e[0] : -1; if (b < 0) return; looked++; if (!used.includes(i)) used.push(i); if (!(b in level)) { level[b] = h; found.push(b); seen = seen.concat(b); } }));
        edges += looked;
        fr.push({ h, from, used: used.slice(), say: found.length ? `Hop ${h} finds ${found.length} new ${found.length === 1 ? 'person' : 'people'}: ${found.map(b => N[b][0]).join(', ')}. For this it looked at ${looked} edges from ${from.length} ${from.length === 1 ? 'person' : 'people'}.` : `Hop ${h} finds nobody new. ${from.length ? 'All friends were known already.' : 'There is no border left to start from.'}`, calc: `hop ${h}: ${looked} edges, ${found.length} new`, line: found.length ? ['hop', 'edge', 'look', 'new', 'add'] : ['hop', 'edge', 'look'] });
        border = found;
        fr[fr.length - 1].lv = { ...level }; fr[fr.length - 1].seen = seen.slice();
      }
      fr[0].lv = { [s]: 0 }; fr[0].seen = [s]; fr[0].used = [];
      fr.push({ h: p.hops, fin: true, lv: { ...level }, seen, used, say: `After ${p.hops} hop${p.hops > 1 ? 's' : ''} we know ${seen.length - 1} people besides ${N[s][0]}.`, calc: `reached ${seen.length - 1}, looked at ${edges} edges`, line: 'move' });
      return fr.map(f => Object.assign(f, { edges, p: { ...p, start: s } }));
    },
    paint(z, f) {
      const c = z.col, COL = ['purple', 'green', 'accent', 'orange', 'red', 'cv'];
      E.forEach((e, i) => { const a = N[e[0]], b = N[e[1]], u = f.used.includes(i); D.line(z.g, a[1], a[2], b[1], b[2], u ? c.ink2 : c.line, u ? 2.2 : 1); });
      N.forEach((n, i) => {
        const l = f.lv[i], on = l !== undefined;
        D.circle(z.g, n[1], n[2], 25, { fill: on ? FDZ.col(z, COL[l]) : c.surf });
        MLZ.rr(z.g, n[1] - 25, n[2] - 25, 50, 50, 25, { stroke: on ? FDZ.col(z, COL[l]) : c.line, w: 1.6 });
        D.text(z.g, n[0], n[1], n[2] + 1, { a: 'center', bl: 'middle', s: 11.5, b: true, c: on ? '#fff' : c.ink2 });
      });
      for (let h = 0; h <= f.p.hops; h++) { MLZ.rr(z.g, 14 + h * 92, 342, 12, 12, 3, { fill: FDZ.col(z, COL[h]) }); D.text(z.g, h ? `hop ${h}` : 'start', 30 + h * 92, 352, { s: 11, c: c.ink2 }); }
      if (f.fin) FDZ.banner(z, `${f.seen.length - 1} people reached`, true);
    }
  });
})();

/* =====================================================================================================
   3.2  Time stamps shrink to one bit: the delta of deltas of Facebook's Gorilla paper
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const size = d => d === 0 ? [1, "'0'"] : d >= -63 && d <= 64 ? [9, "'10' + 7 bits"] : d >= -255 && d <= 256 ? [12, "'110' + 9 bits"] : d >= -2047 && d <= 2048 ? [16, "'1110' + 12 bits"] : [36, "'1111' + 32 bits"];
  CW.trace('sdtsdelta', {
    title: 'A time stamp in one bit',
    sub: 'A sensor reports at nearly regular times. In place of the full time, 64 bits, the database stores how much the step differs from the step before. Type the seconds at which points arrive.',
    ask: 'A thermometer reports every 60 seconds. Why write down the whole date each time, if you can write as usual?',
    rule: 'STEP = TIME − TIME BEFORE.  STORE ONLY STEP − STEP BEFORE',
    take: f => { const l = f[f.length - 1]; return `${l.rows.length} time stamps took ${l.bits} bits in place of ${l.rows.length * 64}. Regular data is nearly free, and every irregular point costs a few bits more.`; },
    W: 660, H: 400,
    params: [{ k: 'ts', label: 'Arrival in seconds', type: 'text', v: '0 60 120 180 241 300 360 420' }],
    tips: [
      { t: 'Play the default. One point comes a second late, and three steps notice it.', set: { ts: '0 60 120 180 241 300 360 420' }, play: true },
      { t: 'A perfectly regular sensor. From the third point on, each time costs one bit.', set: { ts: '0 10 20 30 40 50 60 70' }, play: true },
      { t: 'Events that come at random times. The trick saves much less.', set: { ts: '0 7 400 405 1900 5000 5003 9000' }, play: true }
    ],
    code: {
      python: `def encode(times):
@first     put(times[0], bits=64)
@step     previous = times[1] - times[0]
@fd     put(previous, bits=14)
@loop     for a, b in zip(times[1:], times[2:]):
@delta         step = b - a
@dod         change = step - previous
@put         put_short(change)          # 0 takes a single bit
@prev         previous = step`
    },
    frames(p) {
      const T = SDT.ints(p.ts, 0, 100000, 'Arrival times', 10);
      T.forEach((t, i) => { if (i && t <= T[i - 1]) throw new Error('Every time must be later than the one before.'); });
      if (T.length < 3) throw new Error('Type at least three times.');
      if (T[1] - T[0] > 16383) throw new Error('The first step must be smaller than 16,384 seconds, because it gets 14 bits.');
      let bits = 0; const rows = [], fr = [];
      T.forEach((t, i) => {
        if (i === 0) { bits += 64; rows.push([t, '', '', 64]); fr.push({ say: `The first time is stored in full with 64 bits. Everything later refers to it.`, calc: `${t}: 64 bits`, line: 'first' }); }
        else if (i === 1) { bits += 14; rows.push([t, t - T[0], '', 14]); fr.push({ say: `The second time is stored as a step of ${t - T[0]} seconds. The paper gives this first step 14 bits.`, calc: `step ${t - T[0]}: 14 bits`, line: ['step', 'fd'] }); }
        else {
          const st = t - T[i - 1], dd = st - (T[i - 1] - T[i - 2]), [b, how] = size(dd); bits += b; rows.push([t, st, dd > 0 ? '+' + dd : String(dd).replace('-', '−'), b]);
          fr.push({ say: dd === 0 ? `The step is ${st} again, so nothing has changed. That costs one bit.` : `The step is ${st} and the one before was ${T[i - 1] - T[i - 2]}. The change of ${dd > 0 ? '+' : '−'}${Math.abs(dd)} costs ${b} bits, written as ${how}.`, calc: `${st} − ${T[i - 1] - T[i - 2]} = ${dd > 0 ? '+' + dd : String(dd).replace('-', '−')}: ${b} bit${b > 1 ? 's' : ''}`, line: ['loop', 'delta', 'dod', 'put'] });
        }
        fr[fr.length - 1].n = i + 1; fr[fr.length - 1].b = bits;
      });
      fr.push({ n: T.length, b: bits, fin: true, say: `All ${T.length} times together take ${bits} bits. Written in full they would take ${T.length * 64}.`, calc: `${T.length * 64} ÷ ${bits} = ${SDZ.r(T.length * 64 / bits, 1)} times smaller`, line: [] });
      return fr.map(f => Object.assign(f, { rows, bits }));
    },
    paint(z, f) {
      const c = z.col;
      SDT.table(z, 20, 34, 'one row for each point', [['time', 80], ['step', 80], ['change', 80], ['bits', 60]], f.rows.slice(0, f.n), { on: f.fin ? [] : [f.n - 1], rh: 24 });
      const full = f.n * 64, top = f.rows.length * 64;
      D.text(z.g, 'bits used so far', 360, 60, { s: 12.5, b: true, c: c.ink });
      SDZ.bar(z, 360, 70, 280, 26, f.b / top, { col: 'green', label: `${f.b} with changes of the step` });
      SDZ.bar(z, 360, 104, 280, 26, full / top, { col: 'orange', label: `${full} written in full` });
      MLZ.wrap(z.g, 'The sizes are those of the Gorilla paper: no change 1 bit, up to about 60 seconds 9 bits, up to about 250 seconds 12, up to about 2,000 seconds 16, anything else 36.', 360, 164, 280, { s: 12, c: c.ink2, lh: 17 });
      if (f.fin) FDZ.banner(z, `${SDZ.r(top / f.bits, 1)} times smaller`, top / f.bits > 2);
    }
  });
})();
