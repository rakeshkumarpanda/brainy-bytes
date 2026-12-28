/* ===== System Design, section 8 Interviews: animations of the case chapters 8.5 (nearby search and ride hailing),
   8.6 (tickets and flash sales), 8.7 (payments, wallet, exchange) and 8.8 (video and file sync). The other chapters of
   the section use assets/sdw-iv.js, and this file does not need that one. All names begin with sdy.
   Helpers: SDZ, FDZ and YVZ below.
     YVZ.t(z, text, x, y, o)               one line of text, middle aligned on y. o.a, o.s, o.b, o.c, o.w (fits into w)
     YVZ.cell(z, x, y, w, h, text, col, o) a small coloured box with a centred label. o.on, o.s, o.dash
     YVZ.dot(z, x, y, r, col, label, o)    a filled circle with a label inside or above (o.up)
     YVZ.nums(text, n, max, what)          reads up to n whole numbers from 0 to max out of the reader's text
     YVZ.pl(n, word)                       '1 seat', '3 seats' ===== */
const YVZ = (() => {
  const { D } = MLZ;
  const t = (z, s, x, y, o = {}) => D.text(z.g, String(s), x, y, { a: o.a, bl: 'middle', s: o.w ? MLZ.fit(z.g, String(s), o.w, o.s || 12, { b: o.b }) : (o.s || 12), b: o.b, c: o.c ? FDZ.col(z, o.c) : z.col.ink });
  function cell(z, x, y, w, h, s, col, o = {}) {
    if (col) MLZ.rr(z.g, x, y, w, h, 6, { fill: z.col.surf });
    MLZ.rr(z.g, x, y, w, h, 6, { fill: col ? FDZ.tint(z, col, o.on ? 0.42 : 0.2) : z.col.surf, stroke: col ? FDZ.col(z, col) : z.col.line, w: o.on ? 2.4 : 1, dash: o.dash });
    if (s !== '' && s !== undefined) t(z, s, x + w / 2, y + h / 2 + 1, { a: 'center', s: o.s || 11.5, b: true, w: w - 6 });
  }
  function dot(z, x, y, r, col, label, o = {}) {
    z.g.beginPath(); z.g.arc(x, y, r, 0, 7); z.g.fillStyle = FDZ.col(z, col); z.g.fill();
    if (o.ring) { z.g.beginPath(); z.g.arc(x, y, r + 4, 0, 7); z.g.lineWidth = 2; z.g.strokeStyle = FDZ.col(z, o.ring); z.g.stroke(); }
    if (label) t(z, label, x, o.up ? y - r - 9 : y + 1, { a: 'center', s: 11, b: true, c: o.up ? col : '#fff' });
  }
  function nums(text, n, max, what) {
    const v = String(text).trim().split(/[\s,]+/).filter(Boolean).map(Number);
    if (!v.length || v.some(x => !Number.isInteger(x) || x < 0 || x > max)) throw new Error(`${what}: write whole numbers from 0 to ${max} with spaces between them.`);
    if (v.length > n) throw new Error(`${what}: at most ${n} numbers, so that the picture stays readable.`);
    return v;
  }
  const pl = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`;
  const last = f => f[f.length - 1];
  return { t, cell, dot, nums, pl, last };
})();

/* ================================================================ 8.5 nearby search and ride hailing */
(() => {
  const { t, cell, dot, nums, pl, last } = YVZ;

  const halve = (x, y, n) => { let a = 0, b = 100, c = 0, d = 100, s = ''; for (let i = 0; i < n; i++) { if (i % 2) { const m = (c + d) / 2; if (y >= m) { s += 1; c = m; } else { s += 0; d = m; } } else { const m = (a + b) / 2; if (x >= m) { s += 1; a = m; } else { s += 0; b = m; } } } return { s, a, b, c, d }; };
  const common = (p, q) => { let i = 0; while (i < p.length && p[i] === q[i]) i++; return i; };
  CW.trace('sdygeo', {
    title: 'One code for two numbers',
    sub: 'A town of 100 by 100 streets. We cut it in half again and again, first between left and right, then between bottom and top. Each cut gives one bit. Move the café and the bank and compare their codes.',
    ask: 'How can one word tell where something is, so that near places get similar words?',
    rule: 'EACH BIT HALVES THE MAP. A LONGER COMMON BEGINNING MEANS A SMALLER COMMON BOX',
    take: f => { const l = last(f), c = common(l.A.s, l.B.s), d = Math.round(Math.hypot(l.p.x - l.p.u, l.p.y - l.p.v)); return c >= 6 ? `They are ${d} streets apart and share the first ${c} of 8 bits. One question for this beginning finds both.` : `They are ${d} streets apart and share ${c ? 'only the first ' + pl(c, 'bit') : 'not even the first bit'}. ${d < 15 ? 'They are neighbours, but a border lies between them. Similar codes mean near, different codes do not mean far.' : 'Here the codes tell the truth: far apart, and different early.'}`; },
    W: 660, H: 360,
    params: [{ k: 'x', label: 'Café, streets from the left', min: 0, max: 99, v: 30 }, { k: 'y', label: 'Café, streets from below', min: 0, max: 99, v: 60 }, { k: 'u', label: 'Bank, from the left', min: 0, max: 99, v: 27 }, { k: 'v', label: 'Bank, from below', min: 0, max: 99, v: 58 }],
    tips: [{ t: 'Two places close together in the same box.', set: { x: 30, y: 60, u: 27, v: 58 }, play: true }, { t: 'Two streets apart, but on two sides of the middle.', set: { x: 49, y: 60, u: 51, v: 60 }, play: true }, { t: 'Two places far apart.', set: { x: 10, y: 10, u: 90, v: 80 }, play: true }],
    frames(p) {
      const fr = [{ p, n: 0, A: halve(p.x, p.y, 0), B: halve(p.u, p.v, 0), say: 'Here is the whole town with the café and the bank. No cut has been made, so both have an empty code.', calc: 'box: 100 × 100' }];
      for (let i = 1; i <= 8; i++) {
        const A = halve(p.x, p.y, i), B = halve(p.u, p.v, i), h = i % 2;
        fr.push({ p, n: i, A, B, say: `Cut ${i} asks: ${h ? 'left or right' : 'lower or upper'} half of the box? The café gets a ${A.s[i - 1]} and the bank a ${B.s[i - 1]}.${common(A.s, B.s) === i ? ' They are still in the same box.' : common(A.s, B.s) === i - 1 ? ' From here on they live in different boxes.' : ''}`, calc: `café ${A.s}  bank ${B.s}` });
      }
      return fr;
    },
    paint(z, f) {
      const X = v => 24 + v * 3, Y = v => 334 - v * 3;
      MLZ.rr(z.g, 24, 34, 300, 300, 2, { fill: z.col.surf, stroke: z.col.line, w: 1.4 });
      for (let i = 1; i <= f.n; i++) { const k = 2 ** Math.ceil(i / 2); if (i === f.n || i === f.n - 1) for (let j = 1; j < k; j++) i % 2 ? MLZ.D.line(z.g, X(100 * j / k), 34, X(100 * j / k), 334, z.col.line, 1) : MLZ.D.line(z.g, 24, Y(100 * j / k), 324, Y(100 * j / k), z.col.line, 1); }
      const box = (q, c) => MLZ.rr(z.g, X(q.a), Y(q.d), (q.b - q.a) * 3, (q.d - q.c) * 3, 3, { fill: FDZ.tint(z, c, 0.2), stroke: FDZ.col(z, c), w: 2 });
      if (f.n) { box(f.B, 'orange'); box(f.A, 'accent'); }
      dot(z, X(f.p.u), Y(f.p.v), 6, 'orange'); dot(z, X(f.p.x), Y(f.p.y), 6, 'accent');
      t(z, 'the town', 24, 20, { s: 12, b: true });
      const c = common(f.A.s, f.B.s);
      [['Café', f.A.s, 'accent', 70], ['Bank', f.B.s, 'orange', 160]].forEach(([n, s, col, y]) => {
        t(z, n, 350, y, { s: 13, b: true, c: col });
        for (let i = 0; i < 8; i++) cell(z, 350 + i * 36, y + 14, 32, 34, s[i] || '', s[i] ? (i < c ? 'green' : col) : '', { s: 15 });
      });
      t(z, `the first ${pl(c, 'bit')} ${c === 1 ? 'is' : 'are'} the same`, 350, 244, { s: 13.5, b: true, c: 'green' });
      t(z, `box: ${SDZ.r(f.A.b - f.A.a, 1)} × ${SDZ.r(f.A.d - f.A.c, 1)} streets`, 350, 270, { s: 12.5 });
      t(z, `the two are ${Math.round(Math.hypot(f.p.x - f.p.u, f.p.y - f.p.v))} streets apart`, 350, 294, { s: 12.5 });
    }
  });

  const SHOPS = [[6, 9], [14, 31], [22, 12], [27, 44], [33, 68], [38, 25], [41, 52], [47, 38], [52, 41], [55, 60], [58, 22], [62, 49], [66, 74], [71, 35], [74, 57], [79, 12], [83, 66], [88, 43], [93, 82], [17, 84], [44, 88], [9, 58]];
  CW.trace('sdynine', {
    title: 'Search one box or nine',
    sub: 'You stand somewhere in the town and want all shops within your radius. The index can only answer: give me the shops of this box. Move yourself and choose how many boxes to ask for.',
    ask: 'The shop is across the street, and the app does not show it. Where did it go?',
    rule: 'ASK FOR YOUR BOX AND ITS EIGHT NEIGHBOURS, THEN MEASURE. A BOX MUST BE AT LEAST AS WIDE AS THE RADIUS',
    take: f => { const l = last(f); return l.miss.length ? `${pl(l.miss.length, 'shop')} within the radius ${l.miss.length === 1 ? 'was' : 'were'} never looked at. Nothing failed and nothing was logged. The list was simply too short.` : `All ${pl(l.ok.length, 'shop')} within the radius were found, and only ${l.cand.length} of ${SHOPS.length} shops had to be measured.`; },
    W: 660, H: 370,
    params: [{ k: 'x', label: 'You, from the left', min: 0, max: 99, v: 49 }, { k: 'y', label: 'You, from below', min: 0, max: 99, v: 45 }, { k: 'r', label: 'Radius', min: 5, max: 40, v: 15 }, { k: 's', label: 'Width of a box', type: 'select', num: true, v: 25, opts: [[10, '10'], [20, '20'], [25, '25'], [50, '50']] }, { k: 'm', label: 'Ask for', type: 'select', v: 'one', opts: [['one', 'My box only'], ['nine', 'My box and its neighbours']] }],
    tips: [{ t: 'You stand near a border and ask for one box.', set: { x: 49, y: 45, r: 15, s: 25, m: 'one' }, play: true }, { t: 'The same place with nine boxes.', set: { x: 49, y: 45, r: 15, s: 25, m: 'nine' }, play: true }, { t: 'Nine boxes that are narrower than the radius.', set: { x: 49, y: 45, r: 25, s: 10, m: 'nine' }, play: true }],
    frames(p) {
      const fr = [], bx = Math.floor(p.x / p.s), by = Math.floor(p.y / p.s), k = p.m === 'one' ? 0 : 1, n = Math.ceil(100 / p.s);
      const boxes = []; for (let i = bx - k; i <= bx + k; i++) for (let j = by - k; j <= by + k; j++) if (i >= 0 && j >= 0 && i < n && j < n) boxes.push([i, j]);
      const inn = s => boxes.some(([i, j]) => Math.floor(s[0] / p.s) === i && Math.floor(s[1] / p.s) === j), d = s => Math.hypot(s[0] - p.x, s[1] - p.y);
      const cand = SHOPS.filter(inn), S = { p, boxes: [], cand: [], ok: [], no: [], miss: [] };
      const add = (say, calc, o = {}) => { Object.assign(S, o); fr.push({ ...S, ok: S.ok.slice(), no: S.no.slice(), say, calc }); };
      add(`You stand at ${p.x}, ${p.y}. The map is cut into boxes ${p.s} streets wide.`, `box ${bx}, ${by}`);
      add(`We ask the index for ${pl(boxes.length, 'box').replace('boxs', 'boxes')}.`, `boxes: ${boxes.length}`, { boxes });
      add(`The index gives back ${pl(cand.length, 'shop')}. They are only candidates, because a box has corners and a circle has none.`, `candidates: ${cand.length} of ${SHOPS.length}`, { cand });
      for (const s of cand) { const g = d(s) <= p.r; if (g) S.ok.push(s); else S.no.push(s); add(`We measure one candidate. It is ${SDZ.r(d(s))} streets away, ${g ? 'so it goes on the list.' : 'which is too far.'}`, `${SDZ.r(d(s))} ${g ? '≤' : '>'} ${p.r} ${g ? '✓' : '✗'}`); }
      const miss = SHOPS.filter(s => d(s) <= p.r && !inn(s));
      add(miss.length ? `Now we look at the whole town, which the app never does. ${pl(miss.length, 'shop')} within the radius ${miss.length === 1 ? 'was' : 'were'} missed.` : 'Now we check against the whole town, which the app never does. Nothing was missed.', `missed: ${miss.length}`, { miss });
      return fr;
    },
    paint(z, f) {
      const p = f.p, X = v => 20 + v * 3.3, Y = v => 350 - v * 3.3;
      f.boxes.forEach(([i, j]) => MLZ.rr(z.g, X(i * p.s), Y(Math.min(100, (j + 1) * p.s)), (Math.min(100, (i + 1) * p.s) - i * p.s) * 3.3, (Math.min(100, (j + 1) * p.s) - j * p.s) * 3.3, 0, { fill: FDZ.tint(z, 'accent', 0.18) }));
      for (let v = 0; v <= 100; v += p.s) { MLZ.D.line(z.g, X(v), Y(0), X(v), Y(100), z.col.line, 1); MLZ.D.line(z.g, X(0), Y(v), X(100), Y(v), z.col.line, 1); }
      z.g.save(); z.g.beginPath(); z.g.rect(X(0), Y(100), 330, 330); z.g.clip(); z.g.beginPath(); z.g.arc(X(p.x), Y(p.y), p.r * 3.3, 0, 7); z.g.lineWidth = 2; z.g.strokeStyle = FDZ.col(z, 'purple'); z.g.stroke(); z.g.restore();
      const has = (a, s) => a.includes(s);
      SHOPS.forEach(s => dot(z, X(s[0]), Y(s[1]), 5, has(f.miss, s) ? 'red' : has(f.ok, s) ? 'green' : has(f.no, s) ? 'orange' : has(f.cand, s) ? 'accent' : 'ink2', '', { ring: has(f.miss, s) ? 'red' : 0 }));
      dot(z, X(p.x), Y(p.y), 6, 'purple');
      const L = (y, c, s) => { dot(z, 380, y, 6, c); t(z, s, 394, y + 1, { s: 13, w: 250 }); };
      t(z, 'What the app knows', 372, 34, { s: 13.5, b: true });
      L(66, 'purple', 'you, with your radius'); L(94, 'ink2', 'not looked at'); L(122, 'orange', `measured and too far: ${f.no.length}`); L(150, 'green', `on the list: ${f.ok.length}`); L(178, 'red', `missed: ${f.miss.length}`);
      cell(z, 372, 216, 270, 48, `shops measured: ${f.ok.length + f.no.length}`, 'accent', { s: 14 });
      cell(z, 372, 276, 270, 48, f.miss.length ? 'the list is wrong' : `radius ${p.r}, box ${p.s}`, f.miss.length ? 'red' : 'green', { s: 14, on: !!f.miss.length });
    }
  });

  const MAPS = { town: [[62, 62], [66, 71], [70, 64], [73, 58], [68, 68], [77, 73], [64, 55], [81, 61], [71, 79], [59, 67], [75, 66], [66, 60], [12, 20], [30, 80], [20, 45]], even: [[10, 12], [34, 15], [60, 9], [88, 14], [12, 38], [37, 41], [62, 36], [86, 40], [14, 63], [39, 66], [63, 61], [90, 65], [11, 88], [36, 90], [64, 87]] };
  CW.trace('sdyquad', {
    title: 'Boxes that split where it is crowded',
    sub: 'A box may hold only a few places. When it has more, it is cut into four, and each quarter is checked again. Choose the map and the limit.',
    ask: 'The old town has 200 cafés on one street and the desert has one. Should their boxes be equally large?',
    rule: 'TOO MANY PLACES IN A BOX → CUT IT INTO FOUR',
    take: f => { const l = last(f); return `${pl(l.leaf.length, 'box').replace('boxs', 'boxes')} and at most ${l.p.c} places in each. The smallest box is ${l.min} streets wide and the largest ${l.max}. ${l.min === l.max ? 'With evenly spread places the tree is the same as a grid.' : 'The tree went deep only where people live.'}`; },
    W: 660, H: 350,
    params: [{ k: 'm', label: 'Map', type: 'select', v: 'town', opts: [['town', 'One crowded quarter'], ['even', 'Evenly spread']] }, { k: 'c', label: 'Places allowed in a box', min: 2, max: 8, v: 3 }],
    tips: [{ t: 'A crowded quarter with 3 places for each box.', set: { m: 'town', c: 3 }, play: true }, { t: 'The same town with 8 for each box.', set: { m: 'town', c: 8 }, play: true }, { t: 'Places spread evenly.', set: { m: 'even', c: 3 }, play: true }],
    frames(p) {
      const P = MAPS[p.m], fr = [], inb = b => P.filter(q => q[0] >= b.x && q[0] < b.x + b.w && q[1] >= b.y && q[1] < b.y + b.w).length;
      let leaf = [{ x: 0, y: 0, w: 100, d: 0 }];
      const add = (say, calc, at) => fr.push({ p, P, leaf: leaf.map(b => ({ ...b, n: inb(b) })), min: Math.min(...leaf.map(b => b.w)), max: Math.max(...leaf.map(b => b.w)), at, say, calc });
      add(`One box holds all ${P.length} places. The limit is ${p.c}.`, `${P.length} > ${p.c} ✗`);
      for (let g = 0; g < 40; g++) {
        const b = leaf.find(q => inb(q) > p.c && q.d < 6); if (!b) break;
        const n = inb(b), h = b.w / 2, kids = [[0, 0], [1, 0], [0, 1], [1, 1]].map(([i, j]) => ({ x: b.x + i * h, y: b.y + j * h, w: h, d: b.d + 1 }));
        leaf = leaf.filter(q => q !== b).concat(kids);
        add(`A box ${SDZ.r(b.w, 2)} streets wide holds ${n} places, more than ${p.c}. We cut it into four, and they hold ${kids.map(inb).join(', ')}.`, `${n} → ${kids.map(inb).join(' + ')}`, kids[0]);
      }
      add('No box is too full any more. A search now walks down from the big box to the small one that contains you.', `${leaf.length} boxes, depth ${Math.max(...leaf.map(b => b.d))}`);
      return fr;
    },
    paint(z, f) {
      const X = v => 20 + v * 3.1, Y = v => 330 - v * 3.1;
      f.leaf.forEach(b => MLZ.rr(z.g, X(b.x), Y(b.y + b.w), b.w * 3.1, b.w * 3.1, 0, { fill: b.n > f.p.c ? FDZ.tint(z, 'red', 0.2) : b.n ? FDZ.tint(z, 'green', 0.12) : z.col.surf, stroke: z.col.line, w: 1.4 }));
      if (f.at) MLZ.rr(z.g, X(f.at.x), Y(f.at.y + 2 * f.at.w), f.at.w * 6.2, f.at.w * 6.2, 0, { stroke: FDZ.col(z, 'accent'), w: 3 });
      f.P.forEach(q => dot(z, X(q[0]), Y(q[1]), 4, 'purple'));
      t(z, 'Boxes in the tree', 360, 40, { s: 13, b: true }); t(z, f.leaf.length, 360, 72, { s: 26, b: true, c: 'accent' });
      t(z, 'Fullest box', 360, 116, { s: 13, b: true }); const m = Math.max(...f.leaf.map(b => b.n)); t(z, `${m} of ${f.p.c} allowed`, 360, 144, { s: 18, b: true, c: m > f.p.c ? 'red' : 'green' });
      t(z, 'Boxes by their width', 360, 188, { s: 13, b: true });
      const by = {}; f.leaf.forEach(b => { by[b.w] = (by[b.w] || 0) + 1; });
      Object.keys(by).map(Number).sort((a, b) => b - a).forEach((w, i) => { t(z, `${SDZ.r(w, 2)} wide`, 360, 214 + i * 20, { s: 12 }); SDZ.bar(z, 440, 206 + i * 20, 160, 15, by[w] / 16, { label: String(by[w]) }); });
    }
  });

  CW.trace('sdymatch', {
    title: 'Serve at once, or wait a moment',
    sub: 'One long street with house numbers from 0 to 30. A car needs one minute for each house. Type where the riders and the drivers are, and choose whether each request is served at once or all together.',
    ask: 'Your car is two minutes away. Should you get it?',
    rule: 'THE BEST FOR EACH ONE IN TURN IS NOT THE BEST FOR ALL',
    take: f => { const l = last(f), s = l.pair.reduce((a, q) => a + q[2], 0); return `Total waiting ${pl(s, 'minute')}, the longest wait ${Math.max(...l.pair.map(q => q[2]))}. ${l.other === s ? 'Both ways give the same total here. Try the other examples.' : l.p.m === 'greedy' ? `Looking at all of them together would have needed only ${l.other}.` : `Serving one after the other needs ${l.other}.`}`; },
    W: 660, H: 300,
    params: [{ k: 'r', label: 'Riders, in order of asking', type: 'text', v: '10 8 6 4' }, { k: 'd', label: 'Drivers', type: 'text', v: '9 7 5 14' }, { k: 'm', label: 'Matching', type: 'select', v: 'greedy', opts: [['greedy', 'Each request at once'], ['batch', 'All together']] }],
    tips: [{ t: 'Each rider takes the nearest free car.', set: { r: '10 8 6 4', d: '9 7 5 14', m: 'greedy' }, play: true }, { t: 'The same street, matched together.', set: { r: '10 8 6 4', d: '9 7 5 14', m: 'batch' }, play: true }, { t: 'A quiet hour with cars everywhere.', set: { r: '5 15 25', d: '4 16 24 29', m: 'greedy' }, play: true }],
    frames(p) {
      const R = nums(p.r, 4, 30, 'Riders'), C = nums(p.d, 4, 30, 'Drivers'), fr = [];
      if (R.length > C.length) throw new Error('Give at least as many drivers as riders.');
      const dist = (i, j) => Math.abs(R[i] - C[j]), sum = a => a.reduce((s, q) => s + q[2], 0);
      const greedy = []; R.forEach((_, i) => { let b = -1; C.forEach((_, j) => { if (!greedy.some(q => q[1] === j) && (b < 0 || dist(i, j) < dist(i, b))) b = j; }); greedy.push([i, b, dist(i, b)]); });
      let best = null, seen = 0; const better = [];
      const go = (i, used, acc) => { if (i === R.length) { seen++; if (!best || sum(acc) < sum(best)) { best = acc; better.push([acc, seen]); } return; } C.forEach((_, j) => { if (!used.includes(j)) go(i + 1, used.concat(j), acc.concat([[i, j, dist(i, j)]])); }); };
      go(0, [], []);
      const other = p.m === 'greedy' ? sum(best) : sum(greedy);
      const add = (pair, say, calc) => fr.push({ p, R, C, pair, other, say, calc });
      add([], `${pl(R.length, 'rider')} and ${pl(C.length, 'driver')} stand along the street.`, `riders ${R.length}, drivers ${C.length}`);
      if (p.m === 'greedy') greedy.forEach((q, i) => add(greedy.slice(0, i + 1), `Rider ${i + 1} asks. The nearest free driver is ${pl(q[2], 'minute')} away and is sent at once.`, `|${R[i]} − ${C[q[1]]}| = ${q[2]}`));
      else {
        add([], 'We wait two seconds, collect the requests and then try every way to pair them.', 'wait 2 s');
        better.forEach(([a, n], i) => add(a, i ? `Plan ${n} is better. It needs ${sum(a)} minutes in total.` : `Plan 1 needs ${sum(a)} minutes in total. We keep it until we see a better one.`, `${a.map(q => q[2]).join(' + ')} = ${sum(a)}`));
      }
      const fin = last(fr).pair; add(fin, `The cars drive off. Total waiting ${pl(sum(fin), 'minute')}.${p.m === 'batch' ? ` We compared ${seen} plans.` : ''}`, `sum = ${sum(fin)}`);
      return fr;
    },
    paint(z, f) {
      const X = v => 36 + v * 19.6;
      MLZ.D.line(z.g, 36, 150, 624, 150, z.col.line, 6); for (let i = 0; i <= 30; i += 5) t(z, i, X(i), 172, { a: 'center', s: 11, c: 'ink2' });
      f.pair.forEach(([i, j, d]) => { const c = d > 8 ? 'red' : 'green'; MLZ.D.line(z.g, X(f.R[i]), 82, X(f.C[j]), 222, FDZ.col(z, c), 2.6); });
      f.R.forEach((v, i) => dot(z, X(v), 72, 14, 'orange', 'R' + (i + 1))); f.C.forEach((v, i) => dot(z, X(v), 232, 14, 'accent', 'D' + (i + 1)));
      t(z, 'riders', 20, 24, { s: 12.5, b: true, c: 'orange' }); t(z, 'drivers', 20, 278, { s: 12.5, b: true, c: 'accent' });
      f.pair.forEach(([i, j, d], k) => cell(z, 300 + k * 88, 12, 82, 26, `R${i + 1} waits ${d}`, d > 8 ? 'red' : 'green'));
      if (f.pair.length) t(z, `total waiting: ${f.pair.reduce((s, q) => s + q[2], 0)} minutes`, 640, 278, { a: 'right', s: 14, b: true });
    }
  });

  const TRIP = { asked: { offer: 'offered', cancel: 'cancelled' }, offered: { accept: 'accepted', decline: 'asked', timeout: 'asked', cancel: 'cancelled' }, accepted: { arrive: 'waiting', cancel: 'cancelled' }, waiting: { start: 'driving', cancel: 'cancelled' }, driving: { finish: 'finished' }, finished: {}, cancelled: {} };
  const TPOS = { asked: [20, 60], offered: [180, 60], accepted: [340, 60], waiting: [500, 60], driving: [500, 170], finished: [340, 170], cancelled: [100, 170] };
  CW.trace('sdytrip', {
    title: 'A trip that accepts only the right message',
    sub: 'Messages from two phones arrive in any order, late or twice. Type them: offer, accept, decline, timeout, arrive, start, finish, cancel. The trip follows an arrow, or it refuses.',
    ask: 'The rider cancels in the same second in which the driver accepts. Who is right?',
    rule: 'A MESSAGE COUNTS ONLY IF THE TRIP IS IN THE STATE BEFORE IT',
    take: f => { const l = last(f); return `The trip ended as ${l.s}, and ${pl(l.bad, 'message')} ${l.bad === 1 ? 'was' : 'were'} refused. The order in the database decided, and both phones were told the same story.`; },
    W: 660, H: 320,
    params: [{ k: 'e', label: 'Messages in order of arrival', type: 'text', v: 'offer accept arrive start finish' }],
    tips: [{ t: 'A trip without trouble.', set: { e: 'offer accept arrive start finish' }, play: true }, { t: 'The driver accepts, and the rider had already cancelled.', set: { e: 'offer cancel accept arrive' }, play: true }, { t: 'A driver who does not answer, a second offer, and a message that comes twice.', set: { e: 'offer timeout accept offer accept accept arrive start finish' }, play: true }],
    frames(p) {
      const E = String(p.e).toLowerCase().split(/[\s,]+/).filter(Boolean), ok = ['offer', 'accept', 'decline', 'timeout', 'arrive', 'start', 'finish', 'cancel'];
      const w = E.find(e => !ok.includes(e)); if (w) throw new Error(`I do not know the message ${w}. Use ${ok.join(', ')}.`);
      if (E.length > 14) throw new Error('At most 14 messages, please.');
      let s = 'asked', v = 1, bad = 0; const fr = [{ E, k: -1, s, v, bad, say: 'The rider has asked for a car. The trip has one row in the database, with a state and a version.', calc: 'state = asked, version 1' }];
      E.forEach((e, k) => { const n = TRIP[s][e], from = s; if (n) { s = n; v++; } else bad++; fr.push({ E, k, s, v, bad, from, hit: !!n, say: n ? `The message ${e} fits. The trip goes from ${from} to ${n}.` : `The message ${e} does not fit a trip that is ${from}. No row is changed, and the sender is told the true state.`, calc: n ? `${from} → ${n}, version ${v}` : `${e} while ${from} ✗` }); });
      return fr;
    },
    paint(z, f) {
      const W = 130, Hh = 46, box = s => ({ x: TPOS[s][0], y: TPOS[s][1], w: W, h: Hh });
      const line = (a, b, c) => FDZ.link(z, box(a), box(b), '', { col: c });
      [['asked', 'offered'], ['offered', 'accepted'], ['accepted', 'waiting'], ['waiting', 'driving'], ['driving', 'finished'], ['asked', 'cancelled'], ['offered', 'cancelled'], ['accepted', 'cancelled']].forEach(([a, b]) => line(a, b, f.hit && f.from === a && f.s === b ? 'green' : 'line'));
      Object.keys(TPOS).forEach(s => cell(z, ...TPOS[s], W, Hh, s, s === f.s ? (s === 'cancelled' ? 'orange' : 'green') : '', { on: s === f.s, s: 13.5 }));
      t(z, 'decline or timeout: back to asked', 20, 36, { s: 11.5, c: 'ink2' }); t(z, 'waiting can be cancelled too', 640, 36, { a: 'right', s: 11.5, c: 'ink2' });
      const w = Math.min(88, 620 / f.E.length); f.E.forEach((e, i) => { if (i <= f.k) cell(z, 20 + i * w, 252, w - 5, 28, e, 'accent', { on: i === f.k, s: 11 }); });
      t(z, f.k < 0 ? 'no message yet' : f.hit ? `accepted, version ${f.v}` : 'refused, nothing changed', 330, 302, { a: 'center', s: 13.5, b: true, c: f.k < 0 || f.hit ? 'ink' : 'red' });
    }
  });
})();

/* ================================================================ 8.6 tickets and flash sales */
(() => {
  const { t, cell, dot, nums, pl, last } = YVZ;

  CW.trace('sdyseat', {
    title: 'Two buyers, one seat, any order',
    sub: 'Asha (A) and Bela (B) each do two things: first look whether the seat is free, then write that it is theirs. Type the order in which the four actions happen and choose how the shop protects the seat.',
    ask: 'Both saw a free seat. How many tickets will be printed?',
    rule: 'BETWEEN LOOKING AND WRITING, THE WORLD MAY CHANGE',
    take: f => { const n = last(f).sold.length; return n > 1 ? 'Two tickets for one seat. Each buyer did everything right, and the shop had no rule for the time in between.' : n === 1 ? `One ticket, for ${last(f).sold[0]}. The other one got a clear no, and that is a correct answer.` : 'Nobody has bought the seat yet. Write each letter twice.'; },
    W: 660, H: 330,
    params: [{ k: 'o', label: 'Order of the actions', type: 'text', v: 'A B A B' }, { k: 'm', label: 'Protection', type: 'select', v: 'hope', opts: [['hope', 'None'], ['lock', 'Lock while looking'], ['version', 'Compare the version'], ['one', 'Write with a condition']] }],
    tips: [{ t: 'Both look before one of them writes.', set: { o: 'A B A B', m: 'hope' }, play: true }, { t: 'The same order with a lock.', set: { o: 'A B A B', m: 'lock' }, play: true }, { t: 'The same order with a version number.', set: { o: 'A B A B', m: 'version' }, play: true }, { t: 'No protection, but one after the other.', set: { o: 'A A B B', m: 'hope' }, play: true }],
    frames(p) {
      const O = String(p.o).toUpperCase().replace(/[^AB]/g, '').split(''); if (O.length < 2 || O.length > 4 || ['A', 'B'].some(q => O.filter(x => x === q).length > 2)) throw new Error('Write A and B at most twice each, for example A B B A.');
      const N = { A: 'Asha', B: 'Bela' }, S = { seat: 'free', v: 1, held: '', A: null, B: null, sold: [], wait: '' }, fr = [];
      const add = (say, calc, who, o = {}) => { Object.assign(S, o); fr.push({ m: p.m, seat: S.seat, v: S.v, held: S.held, A: S.A, B: S.B, sold: S.sold.slice(), wait: S.wait, who, say, calc }); };
      add('One seat is left. Two people have opened the same page.', 'seat 14C: free, version 1', '');
      const look = q => { S[q] = { saw: S.seat, v: S.v }; if (p.m === 'lock') S.held = q; add(`${N[q]} looks. The seat is ${S.seat}${p.m === 'version' ? ', version ' + S.v : ''}.${p.m === 'lock' ? ' The row is now locked for others.' : ''}`, `${q} sees: ${S.seat}`, q); };
      const write = q => {
        if (S[q].saw !== 'free') { if (S.held === q) S.held = ''; add(`${N[q]} saw that the seat is sold and leaves.`, `${q}: no`, q); return; }
        const ok = p.m === 'hope' || p.m === 'lock' || (p.m === 'version' ? S[q].v === S.v : S.seat === 'free');
        if (S.held === q) S.held = '';
        if (ok) { S.sold.push(N[q]); S.seat = 'sold'; S.v++; add(`${N[q]} writes. The shop prints a ticket for ${N[q]}.${S.sold.length > 1 ? ' It is the second ticket for the same seat.' : ''}`, `tickets for 14C: ${S.sold.length}${S.sold.length > 1 ? ' ✗' : ''}`, q); }
        else add(`${N[q]} writes, but the condition fails. ${p.m === 'version' ? `She saw version ${S[q].v}, and the row has version ${S.v}.` : 'The seat is not free any more.'} No row is changed.`, `${q}: 0 rows changed`, q);
      };
      let blocked = '';
      const act = q => { if (!S[q]) { if (p.m === 'lock' && S.held && S.held !== q) { blocked = q; S.wait = q; add(`${N[q]} wants to look, but the row is locked. The database lets her wait.`, `${q} waits`, q); return; } look(q); } else { write(q); if (blocked && !S.held) { const b = blocked; blocked = ''; S.wait = ''; look(b); } } };
      O.forEach(q => { if (q === blocked) { add(`${N[q]} is still waiting and can do nothing.`, `${q} waits`, q); return; } act(q); });
      return fr;
    },
    paint(z, f) {
      const P = (q, n, x, c) => { const d = f[q], w = f.wait === q; FDZ.node(z, x, 110, 180, 96, n, '', { col: f.sold.includes(n) ? 'green' : w ? 'orange' : c, on: f.who === q }); t(z, w ? 'waits at the lock' : d ? `saw: ${d.saw}${f.m === 'version' ? ', version ' + d.v : ''}` : 'has not looked yet', x + 90, 152, { a: 'center', s: 13, b: true, w: 168 }); t(z, f.sold.includes(n) ? 'holds a ticket' : '', x + 90, 180, { a: 'center', s: 12, b: true, c: 'green' }); };
      P('A', 'Asha', 16, 'accent'); P('B', 'Bela', 464, 'accent');
      const s = FDZ.node(z, 246, 100, 168, 116, 'Seat 14C in the database', '', { col: f.seat === 'free' ? 'green' : 'purple', on: true });
      t(z, f.seat, 330, 154, { a: 'center', s: 22, b: true }); t(z, f.m === 'version' ? 'version ' + f.v : f.held ? 'locked by ' + (f.held === 'A' ? 'Asha' : 'Bela') : '', 330, 188, { a: 'center', s: 12.5, b: true });
      if (f.who === 'A') MLZ.D.arrow(z.g, 198, 158, 242, 158, FDZ.col(z, 'accent'), 2.6); if (f.who === 'B') MLZ.D.arrow(z.g, 462, 158, 418, 158, FDZ.col(z, 'accent'), 2.6);
      t(z, 'Printed tickets', 330, 40, { a: 'center', s: 12.5, b: true });
      f.sold.forEach((n, i) => cell(z, 330 - f.sold.length * 62 + i * 124, 54, 116, 30, '14C ' + n, f.sold.length > 1 ? 'red' : 'green', { on: true }));
      t(z, f.sold.length > 1 ? 'two people will stand at one chair' : f.sold.length ? 'one seat, one ticket' : 'no ticket yet', 330, 272, { a: 'center', s: 15, b: true, c: f.sold.length > 1 ? 'red' : 'ink' });
    }
  });

  CW.trace('sdyhold', {
    title: 'The hold runs out while the bank is thinking',
    sub: 'Asha holds a seat and goes to pay. Choose how long a hold lasts, when her money arrives and when Bela asks for the same seat. Then choose what the shop does when the money arrives.',
    ask: 'The money arrives one minute after the hold has ended. Who gets the seat?',
    rule: 'CHECK THE HOLD AGAIN WHEN THE MONEY ARRIVES',
    take: f => { const l = last(f); return l.end === 'two' ? 'Two people paid for one seat. The shop trusted an old promise.' : l.end === 'back' ? 'Asha loses the seat and gets her money back. That hurts, and it is still far better than two people at one chair.' : 'Asha has the seat. The hold was longer than the payment, or nobody else had asked.'; },
    W: 660, H: 320,
    params: [{ k: 'h', label: 'The hold lasts (minutes)', min: 2, max: 20, v: 10 }, { k: 'm', label: 'Money arrives after (minutes)', min: 1, max: 25, v: 12 }, { k: 'b', label: 'Bela asks after (minutes)', min: 1, max: 25, v: 11 }, { k: 'c', label: 'When the money arrives', type: 'select', v: 'trust', opts: [['trust', 'Sell without looking'], ['check', 'Check the hold first']] }],
    tips: [{ t: 'The payment is too slow, and the shop does not look.', set: { h: 10, m: 12, b: 11, c: 'trust' }, play: true }, { t: 'The same minutes, and the shop checks.', set: { h: 10, m: 12, b: 11, c: 'check' }, play: true }, { t: 'A quick payment.', set: { h: 10, m: 4, b: 6, c: 'check' }, play: true }, { t: 'Late money, but nobody else wanted the seat.', set: { h: 10, m: 12, b: 20, c: 'check' }, play: true }],
    frames(p) {
      const S = { owner: 'Asha', until: p.h, paid: [], back: false, end: '' }, fr = [], ev = [[p.m, 1, 'money'], [p.b, 2, 'bela'], [p.h, 0, 'end']].sort((a, b) => a[0] - b[0] || a[1] - b[1]);
      const add = (now, say, calc) => fr.push({ p, now, ...S, paid: S.paid.slice(), say, calc });
      add(0, `Asha chooses seat 14C. It is held for her for ${p.h} minutes, and she goes to the page of her bank.`, `held until minute ${p.h}`);
      let sold = false;
      for (const [now, , e] of ev) {
        if (e === 'end') { if (S.paid.includes('Asha')) continue; S.owner = ''; add(now, 'The hold ends. No program has to run for this. From now on everybody who looks at the time sees a free seat.', `${now} ≥ ${p.h}, so free`); }
        else if (e === 'bela') { if (S.owner === '' && !sold) { S.owner = 'Bela'; sold = true; S.paid.push('Bela'); add(now, 'Bela asks for the seat. It is free, she gets it, and her card is quick.', 'sold to Bela'); } else add(now, `Bela asks for the seat. It is ${S.paid.includes('Asha') ? 'sold' : 'held by Asha'}, so she is offered another one.`, 'Bela: no'); }
        else {
          if (S.owner === 'Asha') { S.paid.push('Asha'); add(now, 'The money arrives in time, and the seat is sold to Asha.', `${now} ≤ ${p.h} ✓`); }
          else if (p.c === 'trust') { S.paid.push('Asha'); if (S.owner === '') { S.owner = 'Asha'; sold = true; } add(now, S.paid.length > 1 ? 'The money of Asha arrives, and the shop sells the seat to her as well. Nobody looked at the time.' : 'The money arrives late. The shop does not look at the time, and this once it goes well.', `tickets: ${S.paid.length}`); }
          else if (S.owner === '') { S.owner = 'Asha'; sold = true; S.paid.push('Asha'); add(now, 'The money arrives late. The shop checks, and the seat is still free. So it is taken again for Asha and sold.', 'free, take it again ✓'); }
          else { S.back = true; add(now, 'The money of Asha arrives late. The shop checks and sees that Bela owns the seat. The money goes back.', 'refund Asha'); }
        }
      }
      const f = last(fr); S.end = S.paid.length > 1 ? 'two' : S.back ? 'back' : 'ok'; f.end = S.end; return fr;
    },
    paint(z, f) {
      const T = Math.max(f.p.h, f.p.m, f.p.b) + 2, X = m => 40 + m * 580 / T;
      MLZ.D.line(z.g, 40, 96, 620, 96, z.col.line, 4);
      cell(z, X(0), 60, X(f.p.h) - X(0), 28, 'hold of Asha', f.now >= f.p.h ? '' : 'accent', { on: f.now < f.p.h });
      [[f.p.h, 'hold ends', 'orange', 40], [f.p.b, 'Bela asks', 'purple', 240], [f.p.m, 'money arrives', 'green', 440]].forEach(([m, n, c, x]) => { MLZ.D.line(z.g, X(m), 90, X(m), 112, FDZ.col(z, c), 3); dot(z, X(m), 118, 5, c); dot(z, x + 6, 152, 6, c); t(z, `${n}: minute ${m}`, x + 20, 153, { s: 12.5, b: true }); });
      MLZ.D.line(z.g, X(f.now), 40, X(f.now), 100, FDZ.col(z, 'red'), 3); t(z, `now: minute ${f.now}`, Math.min(560, Math.max(70, X(f.now))), 28, { a: 'center', s: 12.5, b: true, c: 'red' });
      cell(z, 40, 194, 280, 56, f.paid.length > 1 ? 'seat 14C: sold twice' : f.paid.length ? `seat 14C: sold to ${f.paid[0]}` : f.owner ? `seat 14C: held by ${f.owner}` : 'seat 14C: free', f.paid.length > 1 ? 'red' : f.paid.length ? 'green' : f.owner ? 'accent' : '', { on: true, s: 14.5 });
      cell(z, 340, 194, 280, 56, f.back ? 'Asha gets her money back' : `paid: ${f.paid.join(' and ') || 'nobody'}`, f.back ? 'orange' : f.paid.length > 1 ? 'red' : f.paid.length ? 'green' : '', { s: 14.5 });
      if (f.end) t(z, f.end === 'two' ? 'one chair, two people' : 'one chair, one person', 330, 286, { a: 'center', s: 15, b: true, c: f.end === 'two' ? 'red' : 'green' });
    }
  });

  CW.trace('sdyhot', {
    title: 'One counter or several',
    sub: 'A shop has a pile of equal phones. Each buyer is sent to one part of the counter by the number on his ticket. In each round every part can serve one buyer. Type the numbers of the buyers and choose the parts.',
    ask: 'Everybody must change the same number. How can they do this side by side?',
    rule: 'ONE ROW SERVES ONE AT A TIME. MORE ROWS SERVE MORE, AND THEN THE REST IS SCATTERED',
    take: f => { const l = last(f); return `${pl(l.r, 'round')} for ${pl(l.done, 'buyer')}. ${l.p.k === 1 ? 'With one counter they all stand in one line.' : l.moved ? `The parts worked side by side, and ${pl(l.moved, 'buyer')} had to look in another part, since the own part was empty.` : 'The parts worked side by side.'}`; },
    W: 660, H: 350,
    params: [{ k: 'b', label: 'Numbers of the buyers', type: 'text', v: '1 2 3 4 5 6 7 8' }, { k: 's', label: 'Phones in stock', min: 2, max: 16, v: 8 }, { k: 'k', label: 'Parts of the counter', min: 1, max: 4, v: 1 }],
    tips: [{ t: 'One counter for eight buyers.', set: { b: '1 2 3 4 5 6 7 8', s: 8, k: 1 }, play: true }, { t: 'Four parts for the same buyers.', set: { b: '1 2 3 4 5 6 7 8', s: 8, k: 4 }, play: true }, { t: 'Four parts, and chance sends many to the same one.', set: { b: '4 8 12 16 1 2', s: 6, k: 4 }, play: true }],
    frames(p) {
      const B = nums(p.b, 12, 99, 'Buyers'), k = p.k, fr = [], st = Array.from({ length: k }, (_, i) => Math.floor(p.s / k) + (i < p.s % k ? 1 : 0)), q = Array.from({ length: k }, () => []);
      B.forEach(b => q[b % k].push({ b, home: b % k, tried: 0 })); let r = 0, done = 0, moved = 0, no = 0; const sold = [];
      const add = (say, calc, act = []) => fr.push({ p, st: st.slice(), q: q.map(x => x.map(y => y.b)), r, done, moved, no, act, say, calc });
      add(`${pl(p.s, 'phone')} ${k === 1 ? 'lie in one part' : `are divided into ${k} parts`}. Each buyer goes to part number modulo ${k}.`, `parts: ${st.join(' + ')} = ${p.s}`);
      while (q.some(x => x.length) && r < 20) {
        r++; const act = [], go = [];
        for (let i = 0; i < k; i++) { const c = q[i].shift(); if (!c) continue; if (st[i] > 0) { st[i]--; done++; act.push(`Buyer ${c.b} buys in part ${i + 1}`); } else if (c.tried < k - 1) { c.tried++; if (c.tried === 1) moved++; go.push([(i + 1) % k, c]); act.push(`Part ${i + 1} is empty, so buyer ${c.b} goes on to part ${(i + 1) % k + 1}`); } else { no++; act.push(`Buyer ${c.b} has seen all parts and goes home`); } }
        go.forEach(([i, c]) => q[i].push(c));
        add(`Round ${r}. ${act.join('. ')}.`, `sold ${done}, left ${st.reduce((a, b) => a + b, 0)}`, act);
      }
      return fr;
    },
    paint(z, f) {
      const k = f.p.k, w = 620 / 4;
      for (let i = 0; i < k; i++) { const x = 330 - k * w / 2 + i * w; FDZ.node(z, x + 5, 60, w - 10, 84, `Part ${i + 1}`, '', { col: f.st[i] ? 'green' : 'red', on: true }); t(z, f.st[i], x + w / 2, 104, { a: 'center', s: 26, b: true }); t(z, 'phones left', x + w / 2, 130, { a: 'center', s: 11, c: 'ink2' }); f.q[i].slice(0, 12).forEach((b, j) => cell(z, x + w / 2 - 63 + (j % 3) * 43, 160 + Math.floor(j / 3) * 34, 39, 28, b, 'accent', { on: j === 0, s: 12.5 })); }
      t(z, `round ${f.r}`, 20, 28, { s: 14, b: true }); t(z, `sold ${f.done}`, 330, 28, { a: 'center', s: 14, b: true, c: 'green' }); t(z, `went home ${f.no}`, 640, 28, { a: 'right', s: 14, b: true });
      t(z, 'the numbers below each part are the people in its line', 330, 330, { a: 'center', s: 12, c: 'ink2' });
    }
  });

  CW.trace('sdyroom', {
    title: 'A door with a number machine',
    sub: 'Many people come at once. The shop serves a limited number of people at the same time. Choose the crowd, the room in the shop, the tickets, and whether there is a waiting room.',
    ask: 'A hundred times more people than places. What should the door do?',
    rule: 'LET IN ONLY AS MANY AS LEAVE',
    take: f => { const l = last(f); return l.p.w === 'no' ? `After ${pl(l.min, 'minute')} only ${Math.round(l.sold * 1000)} of ${l.p.t * 1000} tickets were sold. The shop spent its strength on people whom it could not serve.` : l.left ? `After ${pl(l.min, 'minute')} there are still ${Math.round(l.left * 1000)} tickets. The shop is calm and as fast as it can be.` : `All tickets were sold after ${pl(l.min, 'minute')}, and the shop never held more than ${l.p.c * 1000} people.`; },
    W: 660, H: 340,
    params: [{ k: 'n', label: 'People at the opening (thousand)', min: 10, max: 200, step: 10, v: 100 }, { k: 'c', label: 'Room in the shop (thousand)', min: 1, max: 10, v: 4 }, { k: 't', label: 'Tickets (thousand)', min: 2, max: 40, step: 2, v: 10 }, { k: 'w', label: 'Waiting room', type: 'select', v: 'no', opts: [['no', 'No, all doors open'], ['yes', 'Yes']] }],
    tips: [{ t: 'Everybody runs in.', set: { n: 100, c: 4, t: 10, w: 'no' }, play: true }, { t: 'The same crowd with a waiting room.', set: { n: 100, c: 4, t: 10, w: 'yes' }, play: true }, { t: 'A shop with twice the room.', set: { n: 100, c: 8, t: 10, w: 'yes' }, play: true }],
    frames(p) {
      const fr = []; let wait = p.n, inside = 0, sold = 0, min = 0, gone = 0;
      const add = (say, calc) => fr.push({ p, wait, inside, sold: SDZ.r(sold, 1), left: SDZ.r(p.t - sold, 1), min, gone, say, calc });
      add(`${p.n} thousand people wait for the opening. There are ${p.t} thousand tickets. We count one ticket for each person who gets through.`, `${p.n} : ${p.t}`);
      if (p.w === 'no') { inside = wait; wait = 0; add(`The doors open and all ${inside} thousand are inside. The shop has room for ${p.c} thousand, so every page now needs ${Math.round(inside / p.c)} times as long.`, `${inside} ÷ ${p.c} = ${Math.round(inside / p.c)} times too full`); }
      else { inside = p.c; wait -= inside; add(`Each person gets a number. The first ${p.c} thousand may enter, and the others see their place in the line.`, `inside ${inside}, waiting ${wait}`); }
      while (min < 12 && sold < p.t) {
        min++;
        const over = inside / p.c, ok = Math.min(p.t - sold, over > 1 ? p.c / 2 / over : inside / 2); sold += ok;
        if (p.w === 'no') { add(`Minute ${min}. Most pages time out, people press reload, and the work is done for nothing. Only ${Math.round(ok * 1000)} people get a ticket.`, `sold ${SDZ.r(sold, 1)} of ${p.t}`); if (min >= 6) break; }
        else { const out = p.c / 2, n = Math.min(out, wait); inside = p.c - out + n; wait -= n; gone += out; add(sold >= p.t ? `Minute ${min}. The last ticket is gone. The ${SDZ.r(wait, 1)} thousand in the line are told at once.` : `Minute ${min}. ${SDZ.r(ok, 1)} thousand people buy and leave, and just as many enter.`, `sold ${SDZ.r(sold, 1)} of ${p.t}`); }
      }
      return fr;
    },
    paint(z, f) {
      const over = f.inside > f.p.c;
      FDZ.node(z, 16, 50, 250, 150, f.p.w === 'yes' ? 'Waiting room' : 'Before the door', '', { col: 'accent' }); t(z, `${SDZ.r(f.wait, 1)} thousand`, 141, 118, { a: 'center', s: 22, b: true }); t(z, f.wait ? (f.p.w === 'yes' && f.min ? 'each knows the own place' : 'waiting') : 'empty', 141, 154, { a: 'center', s: 12.5 });
      MLZ.D.arrow(z.g, 270, 125, 336, 125, FDZ.col(z, over ? 'red' : 'green'), over ? 7 : 3);
      FDZ.node(z, 340, 50, 304, 150, 'The shop', '', { col: over ? 'red' : 'green', on: true }); t(z, `${SDZ.r(f.inside, 1)} thousand inside`, 492, 104, { a: 'center', s: 20, b: true });
      SDZ.bar(z, 360, 132, 264, 22, f.inside / f.p.c, { col: over ? 'red' : 'green' }); t(z, over ? `${Math.round(f.inside / f.p.c)} times more than it can serve` : `room for ${f.p.c} thousand`, 492, 176, { a: 'center', s: 12.5, b: true, c: over ? 'red' : 'ink' });
      t(z, `minute ${f.min}`, 20, 26, { s: 14, b: true }); t(z, `tickets sold: ${f.sold} of ${f.p.t} thousand`, 20, 236, { s: 13.5, b: true }); SDZ.bar(z, 20, 252, 620, 26, f.sold / f.p.t, { col: 'green' });
      t(z, over ? 'many pages, few tickets' : f.left ? 'calm and fast' : 'sold out', 330, 308, { a: 'center', s: 14.5, b: true, c: over ? 'red' : 'green' });
    }
  });
})();

/* ================================================================ 8.7 payments, wallet and exchange */
(() => {
  const { t, cell, dot, nums, pl, last } = YVZ;

  CW.trace('sdyledger', {
    title: 'Money that moves in pairs',
    sub: 'Type transfers such as asha>bela 30, with commas between them. Then choose after which step the server dies, and how the wallet writes. The sum of all accounts should always stay the same.',
    ask: 'The server dies in the middle of a transfer. Where is the money?',
    rule: 'WHAT ONE ACCOUNT GIVES, ANOTHER ONE GETS. THE SUM NEVER CHANGES',
    take: f => { const l = last(f); return l.sum === l.all ? 'The sum is the same as at the start. Each transfer happened completely or not at all.' : `${Math.abs(l.all - l.sum)} rupees ${l.sum < l.all ? 'vanished' : 'appeared'}. The first half was written, the second was not, and no error message told anybody.`; },
    W: 660, H: 340,
    params: [{ k: 'o', label: 'Transfers', type: 'text', v: 'asha>bela 30, bela>shop 50, shop>asha 10' }, { k: 'd', label: 'The server dies after write number (0 = never)', min: 0, max: 8, v: 3 }, { k: 'm', label: 'How it writes', type: 'select', v: 'two', opts: [['two', 'Two separate writes'], ['tx', 'Both in one transaction']] }],
    tips: [{ t: 'It dies between two halves.', set: { d: 3, m: 'two' }, play: true }, { t: 'The same moment, but both halves belong together.', set: { d: 3, m: 'tx' }, play: true }, { t: 'Nothing breaks.', set: { d: 0, m: 'two' }, play: true }],
    frames(p) {
      const names = ['asha', 'bela', 'shop'], bal = { asha: 100, bela: 100, shop: 100 }, T = String(p.o).split(',').map(s => s.trim()).filter(Boolean).map(s => { const m = /^(asha|bela|shop)\s*>\s*(asha|bela|shop)\s+(\d{1,3})$/i.exec(s); if (!m || m[1].toLowerCase() === m[2].toLowerCase()) throw new Error(`I cannot read "${s}". Write for example asha>bela 30. The accounts are asha, bela and shop.`); return [m[1].toLowerCase(), m[2].toLowerCase(), +m[3]]; });
      if (T.length > 5) throw new Error('At most five transfers, please.');
      const fr = [], led = [], C = n => n[0].toUpperCase() + n.slice(1); let w = 0, dead = false;
      const add = (say, calc, o = {}) => fr.push({ names, bal: { ...bal }, led: led.map(x => x.slice()), sum: names.reduce((a, n) => a + bal[n], 0), all: 300, say, calc, dead, ...o });
      add('Three accounts with 100 rupees each. The sum is 300, and no transfer may ever change it.', '100 + 100 + 100 = 300');
      for (let i = 0; i < T.length && !dead; i++) {
        const [a, b, n] = T[i];
        if (bal[a] < n) { add(`${C(a)} wants to give ${n} and has only ${bal[a]}. The rule of the table says no.`, `${bal[a]} − ${n} < 0 ✗`); continue; }
        const back = { ...bal }, len = led.length;
        for (const [who, amt] of [[a, -n], [b, n]]) {
          w++; bal[who] += amt; led.push([i + 1, who, amt, p.m === 'tx' ? 'open' : 'done']);
          if (p.m === 'tx' && amt > 0) led.forEach(x => { x[3] = 'done'; });
          add(amt < 0 ? `Transfer ${i + 1}, first half. ${C(who)} gives ${n}.${p.m === 'tx' ? ' Others cannot see this yet.' : ''}` : `Transfer ${i + 1}, second half. ${C(who)} gets ${n}.${p.m === 'tx' ? ' Now both halves become valid together.' : ''}`, `write ${w}: ${who} ${amt > 0 ? '+' : '−'}${n}`, { at: who });
          if (w === p.d) {
            dead = true;
            if (p.m === 'tx' && amt < 0) { Object.assign(bal, back); led.length = len; add('The server dies. When the database starts again, it finds an open transaction and undoes its first half. The transfer has never happened.', 'undo, sum = 300 ✓'); }
            else add(amt < 0 ? `The server dies. ${C(a)} has given ${n}, and nobody has got it. The database is happy with this, since nobody told it that the two writes belong together.` : 'The server dies after both halves were written. The transfer is complete.', `sum = ${names.reduce((s, x) => s + bal[x], 0)}`);
            break;
          }
        }
      }
      if (!dead) add('All transfers are done. We add up the accounts, as an accountant does in the evening.', `${names.map(n => bal[n]).join(' + ')} = ${names.reduce((s, x) => s + bal[x], 0)}`);
      return fr;
    },
    paint(z, f) {
      f.names.forEach((n, i) => { const x = 16 + i * 142; FDZ.node(z, x, 40, 132, 90, n, '', { col: f.at === n ? 'accent' : 'green', on: f.at === n }); t(z, f.bal[n], x + 66, 96, { a: 'center', s: 26, b: true }); });
      const ok = f.sum === f.all; cell(z, 456, 40, 188, 90, `sum ${f.sum}`, ok ? 'green' : 'red', { on: true, s: 20 });
      t(z, 'The ledger', 16, 160, { s: 13, b: true });
      f.led.slice(-10).forEach(([k, who, a, s], i) => { const x = 16 + (i % 2) * 318, y = 174 + Math.floor(i / 2) * 28; cell(z, x, y, 308, 24, `transfer ${k}   ${who}   ${a > 0 ? '+' : '−'}${Math.abs(a)}${s === 'open' ? '   (not valid yet)' : ''}`, s === 'open' ? 'orange' : a > 0 ? 'green' : 'accent', { s: 12 }); });
      t(z, f.dead ? 'the server has died' : ok ? 'nothing is missing' : 'one half is still on its way', 330, 326, { a: 'center', s: 13, b: true, c: f.dead ? 'red' : 'ink' });
    }
  });

  CW.trace('sdyidem', {
    title: 'The answer that never came',
    sub: 'A phone asks our server to pay 450 rupees, and our server asks the bank. Choose where the line breaks, how often the customer presses, and whether each message carries the same key.',
    ask: 'You pressed Pay and saw an error. Do you press again?',
    rule: 'SAME WISH, SAME KEY. SAME KEY, SAME ANSWER',
    take: f => { const l = last(f); return l.took === 1 ? `Pressed ${pl(l.p.n, 'time')}, paid once. ${l.p.k === 'yes' ? 'The key turned every repeat into a question about the first attempt.' : 'This time it was luck, since nothing had been paid before the line broke.'}` : l.took ? `The bank took the money ${l.took} times for one wish. Nobody lied, the server only could not know that the messages belong together.` : 'Nothing was paid.'; },
    W: 660, H: 340,
    params: [{ k: 'b', label: 'The line breaks', type: 'select', v: 'bank', opts: [['before', 'before our server gets the message'], ['bank', 'after the bank has paid'], ['answer', 'when our answer goes back'], ['none', 'nowhere']] }, { k: 'n', label: 'The customer presses', type: 'select', num: true, v: 2, opts: [[1, 'once'], [2, 'twice'], [3, 'three times']] }, { k: 'k', label: 'The same key in all attempts', type: 'select', v: 'no', opts: [['no', 'No'], ['yes', 'Yes']] }],
    tips: [{ t: 'The bank has paid, we have not heard it, and there is no key.', set: { b: 'bank', n: 2, k: 'no' }, play: true }, { t: 'The same accident with a key.', set: { b: 'bank', n: 2, k: 'yes' }, play: true }, { t: 'Three presses, and only the last answer is lost.', set: { b: 'answer', n: 3, k: 'yes' }, play: true }],
    frames(p) {
      const fr = [], S = { row: '', took: 0, msgs: [], see: '' }, key = p.k === 'yes';
      const add = (say, calc, m, o = {}) => { Object.assign(S, o); if (m) S.msgs.push(m); fr.push({ p, ...S, msgs: S.msgs.slice(), say, calc }); };
      for (let i = 1; i <= p.n; i++) {
        const br = i === 1 ? p.b : 'none'; S.msgs = [];
        if (br === 'before') { add(`Press ${i}. The message gets lost on the way. Nothing has happened, but the phone cannot know this.`, 'phone → ✗', [0, 1, key ? 'pay, key k7' : 'pay', 'lost'], { see: 'error' }); continue; }
        add(`Press ${i}. The message reaches our server.`, `request ${i}${key ? ', key k7' : ''}`, [0, 1, key ? 'pay, key k7' : 'pay']);
        if (key && S.row === 'done') { add('The server finds the key with a finished payment. It asks nobody and sends the stored answer.', 'k7: done → stored answer', [1, 0, 'paid'], { see: 'paid' }); continue; }
        if (key && !S.row) add('Before doing anything else, the server writes down the key and the intention.', 'k7: started', null, { row: 'started' }); else if (key) add('The server finds the key. The payment was started, and its end is unknown. So it asks the bank again, with the same key.', 'k7: started, ask again');
        const again = key && S.took > 0;
        add(again ? 'The bank knows this key too. It takes no money and repeats its first answer.' : 'The bank takes 450 rupees.', again ? `bank took ${S.took} × 450` : `bank took ${S.took + 1} × 450`, [1, 2, key ? '450, key k7' : '450'], { took: again ? S.took : S.took + 1 });
        if (br === 'bank') { add('The answer of the bank gets lost, because our server dies in this second. The customer sees an error.', 'bank → ✗', [2, 1, 'yes', 'lost'], { see: 'error' }); continue; }
        add(key ? 'The bank says yes. The server stores the result under the key.' : 'The bank says yes.', key ? 'k7: done' : 'yes', [2, 1, 'yes'], { row: key ? 'done' : '' });
        if (br === 'answer') { add('Our answer to the phone gets lost. The payment is done, and the customer sees an error.', 'server → ✗', [1, 0, 'paid', 'lost'], { see: 'error' }); continue; }
        add('The phone shows a green tick.', 'paid ✓', [1, 0, 'paid'], { see: 'paid' });
      }
      return fr;
    },
    paint(z, f) {
      const xs = SDZ.lanes(z, ['Phone', 'Our server', 'Bank'], 90, 440, 14, 268);
      f.msgs.forEach(([a, b, s, o], i) => SDZ.msg(z, xs[a], xs[b], 64 + i * 38, 76 + i * 38, s, { lost: o === 'lost', col: o === 'lost' ? 'red' : i === f.msgs.length - 1 ? 'accent' : 'ink2' }));
      cell(z, 490, 50, 156, 62, f.row ? `k7: ${f.row}` : f.p.k === 'yes' ? 'no key stored' : 'no list of keys', f.row === 'done' ? 'green' : f.row ? 'orange' : '', { s: 13 }); t(z, 'our table of keys', 568, 36, { a: 'center', s: 11.5, b: true });
      cell(z, 490, 156, 156, 62, `${f.took} × 450`, f.took > 1 ? 'red' : f.took ? 'green' : '', { s: 18, on: f.took > 1 }); t(z, 'taken by the bank', 568, 142, { a: 'center', s: 11.5, b: true });
      t(z, `the customer sees: ${f.see || 'a turning wheel'}`, 330, 304, { a: 'center', s: 14, b: true, c: f.see === 'error' ? 'red' : f.see ? 'green' : 'ink' });
    }
  });

  CW.trace('sdybook', {
    title: 'The order book',
    sub: 'Type orders with commas between them: S 101 5 means sell 5 shares for at least 101, B 99 4 means buy 4 for at most 99. Each order gets the next number.',
    ask: 'Three people sell at different prices. With whom does the buyer trade first?',
    rule: 'BEST PRICE FIRST. AT THE SAME PRICE, THE SMALLER NUMBER FIRST',
    take: f => { const l = last(f), n = l.tr.reduce((a, x) => a + x[2], 0); return n ? `${n} shares changed hands in ${pl(l.tr.length, 'trade')}. What did not find a partner waits in the book.` : 'No trade. The buyers want to pay less than the sellers ask, so everybody waits.'; },
    W: 660, H: 350,
    params: [{ k: 'o', label: 'Orders', type: 'text', v: 'S 102 5, S 101 3, S 101 4, B 99 6, B 101 5' }],
    tips: [{ t: 'Two sellers at the same price.', set: { o: 'S 102 5, S 101 3, S 101 4, B 99 6, B 101 5' }, play: true }, { t: 'A large buyer eats through three prices.', set: { o: 'S 103 4, S 101 3, S 102 5, B 103 10' }, play: true }, { t: 'Nobody agrees.', set: { o: 'S 105 5, B 99 6, S 104 2, B 100 1' }, play: true }],
    frames(p) {
      const O = String(p.o).split(',').map(s => s.trim()).filter(Boolean).map(s => { const m = /^([bs])\s+(\d{1,3})\s+(\d{1,2})$/i.exec(s); if (!m || !+m[3]) throw new Error(`I cannot read "${s}". Write for example S 101 5 or B 99 4.`); return { side: m[1].toUpperCase(), price: +m[2], n: +m[3] }; });
      if (O.length > 9) throw new Error('At most nine orders, please.');
      const S = [], B = [], tr = [], fr = [];
      const cp = a => a.map(x => ({ ...x })), add = (say, calc, cur) => fr.push({ S: cp(S), B: cp(B), tr: tr.slice(), cur: cur && { ...cur }, say, calc });
      add('The book is empty. On the left wait the buyers, on the right the sellers, always with the best price on top.', 'buyers 0, sellers 0');
      O.forEach((o, i) => {
        const c = { ...o, id: i + 1 }, mine = o.side === 'B' ? B : S, oth = o.side === 'B' ? S : B;
        add(`Order ${c.id} arrives: ${o.side === 'B' ? 'buy' : 'sell'} ${o.n} at ${o.price} or better.`, `${c.id}: ${o.side} ${o.price} × ${o.n}`, c);
        while (c.n && oth.length && (o.side === 'B' ? c.price >= oth[0].price : c.price <= oth[0].price)) { const q = oth[0], n = Math.min(c.n, q.n); c.n -= n; q.n -= n; tr.push([c.id, q.id, n, q.price]); if (!q.n) oth.shift(); add(`Order ${c.id} meets order ${q.id}, which has the best price. ${n} shares are traded at ${q.price}, the price of the one who was waiting.`, `${n} × ${q.price} = ${n * q.price}`, c); }
        if (c.n) { mine.push(c); mine.sort((a, b) => (o.side === 'B' ? b.price - a.price : a.price - b.price) || a.id - b.id); add(`${c.n} ${c.n === 1 ? 'share has' : 'shares have'} found no partner. Order ${c.id} takes its place in the book.`, `waits: ${o.side} ${c.price} × ${c.n}`); }
      });
      return fr;
    },
    paint(z, f) {
      const col = (a, x, n, c) => { t(z, n, x + 95, 78, { a: 'center', s: 13, b: true, c }); if (!a.length) cell(z, x, 92, 190, 30, 'nobody', '', { dash: [4, 4] }); a.slice(0, 7).forEach((o, i) => cell(z, x, 92 + i * 34, 190, 30, `${o.price}   ×   ${o.n}      order ${o.id}`, c, { on: i === 0, s: 12.5 })); };
      col(f.B, 16, 'Buyers', 'green'); col(f.S, 222, 'Sellers', 'orange');
      if (f.cur) cell(z, 66, 16, 296, 36, `order ${f.cur.id}: ${f.cur.side === 'B' ? 'buy' : 'sell'} at ${f.cur.price}, open ${f.cur.n}`, 'accent', { on: true, s: 13.5 });
      t(z, 'Trades', 540, 34, { a: 'center', s: 13, b: true });
      f.tr.slice(-8).forEach(([a, b, n, pr], i) => cell(z, 440, 48 + i * 34, 204, 30, `${n} at ${pr}   (${a} with ${b})`, 'purple', { s: 12.5 }));
    }
  });

  CW.trace('sdyseq', {
    title: 'Two copies of one exchange',
    sub: 'Ten shares are for sale at a fixed price. Two machines run the same exchange, so that one can take over if the other dies. Type in which order the buyers A, B and C reach each machine. A and B want 6 shares, C wants 2.',
    ask: 'Both machines run the same program. Why do they disagree?',
    rule: 'ONE LINE FOR ALL. NUMBER FIRST, THEN CALCULATE',
    take: f => last(f).same ? 'Both copies hold exactly the same state. If one dies, the other goes on in the middle of the day.' : 'The two copies disagree about who owns what. If the first one dies now, some people lose shares that they had already bought.',
    W: 660, H: 340,
    params: [{ k: 'a', label: 'Arrival at machine 1', type: 'text', v: 'A B C' }, { k: 'b', label: 'Arrival at machine 2', type: 'text', v: 'B A C' }, { k: 's', label: 'Who decides the order', type: 'select', v: 'no', opts: [['no', 'Each machine for itself'], ['yes', 'A sequencer']] }],
    tips: [{ t: 'The network delivers in two different orders.', set: { a: 'A B C', b: 'B A C', s: 'no' }, play: true }, { t: 'The same network, with a sequencer in front.', set: { a: 'A B C', b: 'B A C', s: 'yes' }, play: true }, { t: 'By luck both get the same order.', set: { a: 'C B A', b: 'C B A', s: 'no' }, play: true }],
    frames(p) {
      const rd = s => { const v = String(s).toUpperCase().replace(/[^ABC]/g, '').split(''); if (v.length !== 3 || new Set(v).size !== 3) throw new Error('Write each of A, B and C once, for example B A C.'); return v; };
      const want = { A: 6, B: 6, C: 2 }, o1 = rd(p.a), o2 = p.s === 'yes' ? o1 : rd(p.b); rd(p.b); const m = [{ left: 10, got: {} }, { left: 10, got: {} }], fr = [], log = [];
      const add = (say, calc, at) => fr.push({ p, o1, o2, log: log.slice(), m: m.map(x => ({ left: x.left, got: { ...x.got } })), at, same: JSON.stringify(m[0]) === JSON.stringify(m[1]), say, calc });
      add('Both machines start with 10 shares for sale.', '10 = 10');
      if (p.s === 'yes') o1.forEach((q, i) => { log.push(q); add(`The sequencer gives ${q} the number ${i + 1} and writes it into the log. It calculates nothing else.`, `${i + 1}: ${q}`); });
      for (let i = 0; i < 3; i++) {
        [[0, o1[i]], [1, o2[i]]].forEach(([k, q]) => { const n = Math.min(want[q], m[k].left); m[k].left -= n; m[k].got[q] = n; add(`Machine ${k + 1} takes ${p.s === 'yes' ? `number ${i + 1}, which is ${q}` : q}. ${q} wants ${want[q]} and gets ${n}.`, `machine ${k + 1}: ${q} +${n}, left ${m[k].left}`, k); });
      }
      const s1 = o1.map(q => q).sort().map(q => `${q} ${m[0].got[q]}`).join(', '), s2 = ['A', 'B', 'C'].map(q => `${q} ${m[1].got[q]}`).join(', '); [0, 1].forEach(k => { m[k].got = { A: m[k].got.A, B: m[k].got.B, C: m[k].got.C }; });
      add(s1 === s2 ? 'We compare the two machines. They agree in everything.' : 'We compare the two machines. They have told people different things.', s1 === s2 ? 'machine 1 = machine 2 ✓' : `${s1}  ≠  ${s2} ✗`);
      return fr;
    },
    paint(z, f) {
      const seq = f.p.s === 'yes';
      if (seq) { FDZ.node(z, 200, 12, 260, 76, 'Sequencer and its log', '', { col: 'purple', on: f.log.length < 3 }); f.log.forEach((q, i) => cell(z, 216 + i * 78, 42, 70, 34, `${i + 1}: ${q}`, 'purple', { s: 14 })); }
      [0, 1].forEach(k => { const x = 20 + k * 330, M = f.m[k]; if (seq) MLZ.D.arrow(z.g, 330 + (k ? 60 : -60), 90, x + 145, 116, FDZ.col(z, 'ink2'), 2);
        FDZ.node(z, x, 118, 290, 160, `Machine ${k + 1}`, '', { col: f.at === k ? 'accent' : '', on: f.at === k }); t(z, `left for sale: ${M.left}`, x + 276, 136, { a: 'right', s: 12.5, b: true });
        t(z, `order: ${(k ? f.o2 : f.o1).join(' ')}`, x + 12, 162, { s: 12, c: 'ink2' });
        ['A', 'B', 'C'].forEach((q, i) => { t(z, q, x + 16, 188 + i * 28, { s: 14, b: true }); SDZ.bar(z, x + 36, 178 + i * 28, 236, 20, (M.got[q] || 0) / 6, { col: 'green', label: M.got[q] === undefined ? '' : `${M.got[q]} shares` }); }); });
      t(z, f.at === undefined && f.m[0].left < 10 ? (f.same ? 'both copies are equal' : 'the copies disagree') : 'working', 330, 310, { a: 'center', s: 15, b: true, c: f.at === undefined && f.m[0].left < 10 ? (f.same ? 'green' : 'red') : 'ink' });
    }
  });
})();
/* ================================================================ 8.8 video streaming and file sync */
(() => {
  const { t, cell, nums, pl, last } = YVZ;

  CW.trace('sdydag', {
    title: 'A film on many workers',
    sub: 'A film of 12 minutes must be made in three sizes, and one worker needs one minute for each minute of film and size. Choose how long the pieces are, how many workers there are, and when worker 1 dies.',
    ask: 'With six workers and whole films, how many of them have something to do?',
    rule: 'MANY SMALL TASKS FILL ALL WORKERS, AND ONE LOST TASK COSTS LITTLE',
    take: f => { const l = last(f); return `Ready after ${pl(l.end, 'minute')} with ${pl(l.p.w, 'worker')}. ${l.lost ? `${pl(l.lost, 'minute')} of work had to be done again.` : ''} ${l.idle ? `${l.idle} of the workers never got a task.` : 'Every worker had something to do.'}`; },
    W: 660, H: 350,
    params: [{ k: 's', label: 'Length of a piece', type: 'select', num: true, v: 12, opts: [[12, 'the whole film'], [4, '4 minutes'], [2, '2 minutes']] }, { k: 'w', label: 'Workers', min: 1, max: 8, v: 6 }, { k: 'd', label: 'Worker 1 dies at minute (0 = never)', min: 0, max: 11, v: 0 }],
    tips: [{ t: 'The whole film in one task.', set: { s: 12, w: 6, d: 0 }, play: true }, { t: 'Pieces of two minutes.', set: { s: 2, w: 6, d: 0 }, play: true }, { t: 'A worker dies shortly before the end of a long task.', set: { s: 12, w: 3, d: 11 }, play: true }, { t: 'The same accident with short pieces.', set: { s: 2, w: 3, d: 11 }, play: true }],
    frames(p) {
      const Q = [], fr = [], done = []; for (let i = 0; i < 12 / p.s; i++) for (const q of ['high', 'mid', 'low']) Q.push([q, i + 1]);
      const N = Q.length, W = Array.from({ length: p.w }, () => ({ at: 0, job: null, dead: false, used: false })); let lost = 0, T = 0;
      const add = (say, calc, o = {}) => fr.push({ p, T, done: done.slice(), run: W.map((w, i) => w.job && { w: i, q: w.job, from: w.at }).filter(Boolean), left: Q.length, N, lost, dead: W.map(w => w.dead), end: T, idle: W.filter(w => !w.used).length, say, calc, ...o });
      add(p.s === 12 ? 'The film stays whole. There are three tasks, one for each size, and each lasts 12 minutes.' : `The film is cut into ${12 / p.s} pieces. Each piece in each size is one task of ${p.s} minutes.`, `${12 / p.s} × 3 = ${N} tasks`);
      const give = () => { let n = 0; W.forEach(w => { if (!w.dead && !w.job && Q.length) { w.job = Q.shift(); w.at = T; w.used = true; n++; } }); return n; };
      let g = give(); add(`${g === 1 ? 'One worker takes a task' : `${g} workers take a task each`}.${g < p.w ? ` The other ${p.w - g === 1 ? 'one has' : `${p.w - g} have`} nothing to do.` : ''}`, `${Q.length} tasks wait`);
      for (let k = 0; k < 40 && W.some(w => w.job); k++) {
        let nx = Math.min(...W.filter(w => w.job).map(w => w.at + p.s)); const die = p.d && !W[0].dead && p.d <= nx && p.d > T - 0.5 && p.d >= T;
        if (die) {
          T = p.d; W[0].dead = true; const j = W[0].job;
          if (j) { lost = T - W[0].at; done.push({ w: 0, q: j, from: W[0].at, to: T, bad: true }); Q.unshift(j); W[0].job = null; }
          W.forEach((w, i) => { if (w.job && w.at + p.s <= T) { done.push({ w: i, q: w.job, from: w.at, to: T }); w.job = null; } });
          give(); add(j ? `Minute ${T}. Worker 1 dies. Its task goes back into the line, and ${pl(lost, 'minute')} of work ${lost === 1 ? 'is' : 'are'} lost.` : `Minute ${T}. Worker 1 dies. It had no task, so nothing is lost.`, `lost: ${lost} min`); continue;
        }
        T = nx; let c = 0; W.forEach((w, i) => { if (w.job && w.at + p.s <= T) { done.push({ w: i, q: w.job, from: w.at, to: T }); w.job = null; c++; } }); give();
        const ok = done.filter(x => !x.bad).length; add(ok === N ? `Minute ${T}. The last task is finished. All pieces are joined by a list, and the film can be watched in every size.` : `Minute ${T}. ${c === 1 ? 'One task is' : `${c} tasks are`} finished${Q.length ? ', and the free workers take the next ones' : '. Nothing is left in the line'}.`, `${ok} of ${N} ready`);
      }
      if (done.filter(x => !x.bad).length < N) add('The only worker is dead, and the tasks wait in the line. They are not lost, but nobody does them.', `${Q.length} tasks wait`, { end: T });
      return fr;
    },
    paint(z, f) {
      const n = f.p.w, x0 = 86, w = 556, mx = Math.max(12, ...f.done.map(d => d.to), ...f.run.map(r => r.from + f.p.s)), sc = w / mx, h = Math.min(30, 250 / n), C = { high: 'accent', mid: 'purple', low: 'green' };
      for (let i = 0; i < n; i++) { const y = 44 + i * h; t(z, `worker ${i + 1}`, 14, y + h / 2, { s: 11.5, b: true, c: f.dead[i] ? 'red' : 'ink' }); z.g.save(); z.g.globalAlpha = 0.4; MLZ.D.line(z.g, x0, y + h - 1, x0 + w, y + h - 1, z.col.line, 1); z.g.restore(); }
      const box = (r, a, b, o) => cell(z, x0 + a * sc + 1, 44 + r.w * h + 2, Math.max(4, (b - a) * sc - 2), h - 5, r.bad ? 'lost' : (b - a) * sc > 44 ? `${r.q[0]}${f.p.s === 12 ? '' : ' ' + r.q[1]}` : `${r.q[1]}`, r.bad ? 'red' : C[r.q[0]], { s: 11, ...o });
      f.done.forEach(d => box(d, d.from, d.to)); f.run.forEach(r => box(r, r.from, Math.min(mx, r.from + f.p.s), { dash: [4, 3] }));
      MLZ.D.line(z.g, x0 + f.T * sc, 36, x0 + f.T * sc, 44 + n * h, z.col.red, 2); t(z, `minute ${f.T}`, Math.min(600, x0 + f.T * sc), 26, { a: 'center', s: 12, b: true, c: 'red' });
      t(z, `waiting in the line: ${f.left} of ${f.N} tasks`, 14, 328, { s: 12.5, b: true }); [['high', 'accent'], ['mid', 'purple'], ['low', 'green']].forEach(([q, c], i) => cell(z, 420 + i * 76, 314, 70, 26, q, c, { s: 11.5 }));
    }
  });

  CW.trace('sdyabr', {
    title: 'A film over a bad line',
    sub: 'Type how many megabit per second the line gives while each piece is loading. Each piece holds 4 seconds of film and exists in three sizes: 1, 2.5 and 5 megabit for each second of film.',
    ask: 'The train drives into a tunnel. What should the player ask for next?',
    rule: 'TIME TO LOAD = 4 × SIZE ÷ SPEED. LONGER THAN THE BUFFER MEANS A TURNING WHEEL',
    take: f => { const l = last(f), a = l.R.reduce((s, r) => s + r.q, 0) / l.R.length; return `${l.stop < 0.05 ? 'The film never stood still' : `The film stood still for ${SDZ.r(l.stop)} seconds`}, with an average of ${SDZ.r(a)} megabit per second of film.`; },
    W: 660, H: 350,
    params: [{ k: 'n', label: 'Speed of the line for each piece', type: 'text', v: '7 7 7 5 2 1 1 1 2 7 7 7' }, { k: 'm', label: 'How the player chooses', type: 'select', v: 'high', opts: [['high', 'Always the best size'], ['speed', 'By the last measured speed'], ['buf', 'By the buffer']] }],
    tips: [{ t: 'Always the best picture.', set: { n: '7 7 7 5 2 1 1 1 2 7 7 7', m: 'high' }, play: true }, { t: 'Look at the speed of the last piece.', set: { n: '7 7 7 5 2 1 1 1 2 7 7 7', m: 'speed' }, play: true }, { t: 'Look at the buffer.', set: { n: '7 7 7 5 2 1 1 1 2 7 7 7', m: 'buf' }, play: true }, { t: 'A line that jumps up and down.', set: { n: '7 1 7 1 7 1 7 1 7 1', m: 'speed' }, play: true }],
    frames(p) {
      const L = String(p.n).split(/[\s,]+/).filter(Boolean).map(Number); if (L.length < 3 || L.length > 14 || L.some(v => !(v >= 0.2 && v <= 20))) throw new Error('Write 3 to 14 numbers between 0.2 and 20, for example 7 7 5 1 1 7.');
      const Z = [1, 2.5, 5], R = [], fr = []; let buf = 0, stop = 0, sp = 0; const r = SDZ.r;
      const add = (say, calc) => fr.push({ p, L, R: R.map(x => ({ ...x })), buf, stop, say, calc });
      add('The film has not begun. The buffer, the stock of film that is already loaded, is empty.', 'buffer 0 s');
      L.forEach((v, i) => {
        const q = p.m === 'high' ? 5 : p.m === 'speed' ? Math.max(1, ...Z.filter(s => s <= 0.8 * sp)) : buf < 8 ? 1 : buf < 14 ? 2.5 : 5, d = 4 * q / v, b0 = buf, s0 = i ? Math.max(0, d - buf) : 0;
        stop += s0; if (i) buf = Math.max(0, buf - d); buf = Math.min(20, buf + 4); R.push({ q, s: s0, b: buf });
        const why = p.m === 'high' ? 'The player asks for the best size.' : p.m === 'speed' ? (i ? `The last piece came at ${r(sp)}, so the player asks for ${q}.` : 'Nothing is measured yet, so the player begins small.') : `The buffer holds ${r(b0)} seconds, so the player asks for ${q}.`;
        add(`Piece ${i + 1}. ${why} It takes ${r(d)} seconds. ${!i ? 'Then the film begins.' : s0 > 0.05 ? `The buffer held only ${r(b0)}, so the picture stands still for ${r(s0)} seconds.` : 'The buffer was long enough.'}`, `4 × ${q} ÷ ${v} = ${r(d)} s`); sp = v;
      });
      return fr;
    },
    paint(z, f) {
      const n = f.L.length, x0 = 60, w = 584 / n, y0 = 210, H = 150, mx = Math.max(7, ...f.L), C = { 1: 'green', 2.5: 'purple', 5: 'accent' };
      t(z, 'megabit', 10, 40, { s: 11, c: 'ink2' }); [1, 2.5, 5].forEach(v => { const y = y0 - v / mx * H; MLZ.D.line(z.g, x0, y, 644, y, z.col.line, 1, [3, 4]); t(z, v, 50, y, { a: 'right', s: 11 }); });
      f.R.forEach((r, i) => { const h = r.q / mx * H; cell(z, x0 + i * w + 3, y0 - h, w - 6, h, '', C[r.q]); t(z, r.q, x0 + i * w + w / 2, y0 - 10, { a: 'center', s: 11, b: true }); });
      f.L.forEach((v, i) => { const y = y0 - v / mx * H, x = x0 + i * w; MLZ.D.line(z.g, x, y, x + w, y, z.col.red, 3); if (i) MLZ.D.line(z.g, x, y0 - f.L[i - 1] / mx * H, x, y, z.col.red, 1.5); });
      t(z, 'red line: what the line gives.  Bars: the size that was asked for', 352, 30, { a: 'center', s: 12, b: true });
      t(z, 'waited', 10, 230, { s: 11, c: 'ink2' }); f.R.forEach((r, i) => cell(z, x0 + i * w + 3, 219, w - 6, 22, r.s > 0.05 ? `${SDZ.r(r.s)} s` : 'ok', r.s > 0.05 ? 'red' : 'green', { s: 10 }));
      t(z, 'buffer', 10, 272, { s: 12, b: true }); SDZ.bar(z, x0, 259, 584, 26, f.buf / 20, { col: f.buf < 5 ? 'orange' : 'green', label: `${SDZ.r(f.buf)} of 20 seconds` });
      t(z, f.stop > 0.05 ? `the film stood still for ${SDZ.r(f.stop)} seconds so far` : 'the film has not stopped so far', 330, 318, { a: 'center', s: 14, b: true, c: f.stop > 0.05 ? 'red' : 'green' });
    }
  });

  CW.trace('sdychunk', {
    title: 'Where to cut a file',
    sub: 'Type the old and the new version of a small file. It is cut into pieces, and only pieces that the server does not know are sent. Cut after every six letters, or after every letter e.',
    ask: 'You put one word in at the front. How much of the file must be sent again?',
    rule: 'CUT WHERE THE CONTENT SAYS SO, AND THE CUTS MOVE WITH THE CONTENT',
    take: f => { const l = last(f); return `${l.sent} of ${l.b.length} letters are sent. ${l.p.m === 'fixed' ? (l.a.length === l.b.length ? 'The length is the same, so the cuts behind the change did not move.' : 'Fixed cuts are counted from the front, so everything behind the change moved into other pieces.') : 'The cuts hang on the content, so the pieces behind the change are the same as before.'}`; },
    W: 660, H: 330,
    params: [{ k: 'a', label: 'Old version', type: 'text', v: 'the sea was green and the evening came' }, { k: 'b', label: 'New version', type: 'text', v: 'so the sea was green and the evening came' }, { k: 'm', label: 'Where it cuts', type: 'select', v: 'fixed', opts: [['fixed', 'After every six letters'], ['content', 'After every letter e']] }],
    tips: [{ t: 'A word at the front, fixed cuts.', set: { a: 'the sea was green and the evening came', b: 'so the sea was green and the evening came', m: 'fixed' }, play: true }, { t: 'The same change, cuts by content.', set: { a: 'the sea was green and the evening came', b: 'so the sea was green and the evening came', m: 'content' }, play: true }, { t: 'One letter fewer in the middle, fixed cuts.', set: { a: 'the sea was green and the evening came', b: 'the sea was grey and the evening came', m: 'fixed' }, play: true }, { t: 'A word of the same length, fixed cuts.', set: { a: 'the sea was green and the evening came', b: 'the sea was black and the evening came', m: 'fixed' }, play: true }],
    frames(p) {
      const a = String(p.a), b = String(p.b); if (!a.length || !b.length || a.length > 44 || b.length > 44) throw new Error('Each version needs 1 to 44 letters.');
      const cut = s => p.m === 'fixed' ? s.match(/.{1,6}/g) : s.match(/[^e]*e|[^e]+$/g), A = cut(a), B = cut(b), K = new Set(A), fr = [], st = []; let sent = 0;
      const add = (say, calc, o = {}) => fr.push({ p, a, b, A, B, st: st.slice(), sent, say, calc, ...o });
      add('The server knows the pieces of the old version. For each one it keeps the fingerprint, a short number made from the content.', `${A.length} pieces known`);
      add(p.m === 'fixed' ? 'The new version is cut in the same way, after every six letters, counted from the front.' : 'The new version is cut in the same way, after every letter e.', `${B.length} pieces`, { cut: true });
      B.forEach((x, i) => { const known = K.has(x); st.push(known); if (!known) { sent += x.length; K.add(x); } add(known ? `The piece "${x}" is known. Only its fingerprint goes over the line.` : `The piece "${x}" is new. It must be sent.`, known ? '0 letters' : `+${x.length}, together ${sent}`, { cut: true, at: i }); });
      return fr;
    },
    paint(z, f) {
      const u = Math.min(14.5, 628 / Math.max(f.a.length, f.b.length)), row = (P, y, col) => { let x = 16; P.forEach((s, i) => { const w = s.length * u, c = col(i); cell(z, x + 1, y, w - 2, 44, '', c[0], { on: c[1] }); [...s].forEach((ch, j) => t(z, ch === ' ' ? '·' : ch, x + (j + 0.5) * u, y + 23, { a: 'center', s: 14, b: true, m: true, c: ch === ' ' ? 'ink2' : 'ink' })); x += w; }); };
      t(z, 'Old version, known to the server', 16, 34, { s: 13, b: true }); row(f.A, 48, () => ['', false]);
      t(z, 'New version', 16, 134, { s: 13, b: true }); if (f.cut) row(f.B, 148, i => i < f.st.length ? [f.st[i] ? 'green' : 'red', f.at === i] : ['', false]); else row([f.b], 148, () => ['', false]);
      cell(z, 16, 226, 150, 26, 'known already', 'green', { s: 12 }); cell(z, 176, 226, 150, 26, 'must be sent', 'red', { s: 12 });
      t(z, `sent: ${f.sent} of ${f.b.length} letters`, 330, 296, { a: 'center', s: 17, b: true, c: f.sent > f.b.length / 2 ? 'red' : 'green' });
    }
  });

  CW.trace('sdysync', {
    title: 'Who has changed the file',
    sub: 'A file lies on a laptop and on the server. Type what is in it now on each side, and leave a field empty if it was deleted there. The third field is what both had when they last agreed.',
    ask: 'The laptop has the file, the server does not. Was it made here or deleted there?',
    rule: 'CHANGED = DIFFERENT FROM THE LAST COMMON STATE',
    take: f => last(f).end,
    W: 660, H: 340,
    params: [{ k: 'l', label: 'On the laptop now', type: 'text', v: 'milk' }, { k: 'b', label: 'When both last agreed', type: 'text', v: 'milk' }, { k: 's', label: 'On the server now', type: 'text', v: '' }, { k: 'm', label: 'What the program remembers', type: 'select', v: 'two', opts: [['two', 'Only the two sides'], ['three', 'Also the last common state']] }],
    tips: [{ t: 'Deleted on the server, and we remember nothing.', set: { l: 'milk', b: 'milk', s: '', m: 'two' }, play: true }, { t: 'The same, with the last common state.', set: { l: 'milk', b: 'milk', s: '', m: 'three' }, play: true }, { t: 'A new file on the laptop.', set: { l: 'milk', b: '', s: '', m: 'three' }, play: true }, { t: 'Both have changed it.', set: { l: 'milk, eggs', b: 'milk', s: 'milk, bread', m: 'three' }, play: true }],
    frames(p) {
      const L = String(p.l).trim(), S = String(p.s).trim(), B = String(p.b).trim(), n = s => s ? `"${s}"` : 'nothing', fr = [], three = p.m === 'three'; let nl = L, ns = S, end = '';
      const add = (say, calc, o = {}) => fr.push({ p, L, S, B, nl: '', ns: '', three, end, say, calc, ...o });
      add(`The laptop holds ${n(L)}, the server holds ${n(S)}.`, L === S ? 'equal' : 'different');
      if (L === S) { end = 'Both sides are equal. There is nothing to do.'; add(end, 'nothing to do', { fin: true, nl: L, ns: S, end }); return fr; }
      if (!three) {
        if (L && S) { end = 'With two states one of the versions is thrown away. Nobody can say whether it was the one with the work of today.'; add('Both have the file with different content. Without a memory the program can only take the one with the later time and drop the other.', 'later clock wins?'); nl = ns = L; }
        else { end = B ? 'A deleted file has come back. To the program it looked exactly like a new one.' : 'This time the guess was right, because the file really was new. The program could not know it.'; add(`Only ${L ? 'the laptop' : 'the server'} has the file. It may be new here, or deleted there. Both look the same.`, 'new or deleted?'); nl = ns = L || S; add('The program is careful and copies the file, because losing one would be worse.', 'copy', { fin: true, nl, ns, end }); return fr; }
        add('The version of the laptop wins, because its clock is ahead.', `${n(S)} is gone`, { fin: true, nl, ns, end }); return fr;
      }
      const cl = L !== B, cs = S !== B;
      add(`The program compares each side with the last common state, ${n(B)}. The laptop has ${cl ? 'changed' : 'not changed'}, the server has ${cs ? 'changed' : 'not changed'}.`, `laptop ${cl ? '≠' : '='} base, server ${cs ? '≠' : '='} base`, { mark: true });
      if (cl && cs) { if (L && S) { end = 'Both changes survive, each in its own file. A person joins them.'; add('Both sides have changed it. No program can know what the people meant, so the version of the laptop becomes a second file.', 'conflict → keep both', { mark: true, fin: true, nl: `${S}  +  copy: ${L}`, ns: `${S}  +  copy: ${L}`, end }); } else { nl = ns = L || S; end = 'One side deleted the file, the other one worked on it. The work wins, since a file is easier to delete again than to write again.'; add(end, 'change beats delete', { mark: true, fin: true, nl, ns, end }); } return fr; }
      nl = ns = cl ? L : S; const from = cl ? 'laptop' : 'server', del = !nl; end = `Only the ${from} had changed, so its state is right for both. ${del ? 'The file is deleted on both sides.' : 'It is copied to the other side.'}`;
      add(end, `${from} → ${cl ? 'server' : 'laptop'}`, { mark: true, fin: true, nl, ns, end }); return fr;
    },
    paint(z, f) {
      const B = (x, n, v, col, on) => { FDZ.node(z, x, 44, 196, 92, n, '', { col, on }); t(z, v || '(no file)', x + 98, 98, { a: 'center', s: v ? Math.min(16, 230 / Math.max(8, v.length) * 1.5) : 13, b: !!v, c: v ? 'ink' : 'ink2' }); };
      B(12, 'Laptop now', f.L, f.mark && f.L !== f.B ? 'orange' : 'accent', f.mark && f.L !== f.B); B(452, 'Server now', f.S, f.mark && f.S !== f.B ? 'orange' : 'accent', f.mark && f.S !== f.B);
      if (f.three) { B(232, 'Last common state', f.B, 'purple'); MLZ.D.line(z.g, 208, 90, 232, 90, FDZ.col(z, 'ink2'), 2); MLZ.D.line(z.g, 428, 90, 452, 90, FDZ.col(z, 'ink2'), 2); } else { cell(z, 232, 44, 196, 92, 'nobody remembers', '', { dash: [5, 5], s: 13 }); }
      if (f.mark) { t(z, f.L !== f.B ? 'changed' : 'as before', 110, 156, { a: 'center', s: 13, b: true, c: f.L !== f.B ? 'orange' : 'ink2' }); t(z, f.S !== f.B ? 'changed' : 'as before', 550, 156, { a: 'center', s: 13, b: true, c: f.S !== f.B ? 'orange' : 'ink2' }); }
      t(z, 'After the comparison', 330, 196, { a: 'center', s: 13, b: true });
      [[12, f.nl], [342, f.ns]].forEach(([x, v], i) => cell(z, x, 212, 306, 56, f.fin ? `${i ? 'server' : 'laptop'}: ${v || '(no file)'}` : '...', f.fin ? 'green' : '', { s: 13 }));
    }
  });
})();

/* ================================================================ the growing drawing, one for each case
   CW.trace(name, grow({title, sub, ask, take, nodes: {id: [title, body, x, y, w]}, stages: [[ids, links, say, calc]], out: {id: [say, calc]}})) */
(() => {
  const { t } = YVZ, H = 58;
  function grow(c) {
    return {
      title: c.title, sub: c.sub, ask: c.ask, rule: 'NAME THE PAIN, THEN ADD ONE BOX', W: 660, H: 330, take: c.take,
      params: [{ k: 'x', label: 'At the end, switch off', type: 'select', v: 'none', opts: [['none', 'Nothing']].concat(Object.keys(c.out).map(k => [k, c.nodes[k][0]])) }],
      tips: Object.keys(c.out).map(k => ({ t: `Switch off: ${c.nodes[k][0]}.`, set: { x: k }, play: true })),
      frames(p) {
        const on = [], li = [], fr = [];
        c.stages.forEach(([ids, links, say, calc, cut]) => { if (cut) cut.forEach(q => { const i = li.findIndex(l => l[0] + l[1] === q); if (i >= 0) li.splice(i, 1); }); on.push(...ids); li.push(...links); fr.push({ on: on.slice(), li: li.slice(), fresh: ids, say, calc }); });
        if (p.x !== 'none') fr.push({ on: on.slice(), li: li.slice(), fresh: [], off: p.x, say: c.out[p.x][0], calc: c.out[p.x][1] });
        return fr;
      },
      paint(z, f) {
        const B = id => { const [, , x, y, w] = c.nodes[id]; return { x, y, w: w || 140, h: H }; };
        f.li.forEach(([a, b, s]) => FDZ.link(z, B(a), B(b), s || '', { col: f.off === a || f.off === b ? 'red' : f.fresh.includes(a) || f.fresh.includes(b) ? 'accent' : 'ink2', dash: f.off === a || f.off === b ? [4, 4] : undefined }));
        f.on.forEach(id => { const [n, body] = c.nodes[id], b = B(id); MLZ.rr(z.g, b.x, b.y, b.w, H, 10, { fill: z.col.surf }); FDZ.node(z, b.x, b.y, b.w, H, n, f.off === id ? 'does not answer' : body, { col: f.off === id ? 'red' : f.fresh.includes(id) ? 'accent' : 'green', on: f.fresh.includes(id) || f.off === id, s: 11 }); });
        if (f.off) t(z, 'one box is dark', 330, 316, { a: 'center', s: 13, b: true, c: 'red' });
      }
    };
  }

  CW.trace('sdygrowgeo', grow({
    title: 'The ride service grows box by box', sub: 'We begin with one server and one database and add a box only when something hurts. At the end you may switch one box off.',
    ask: 'Which box is there for which pain?',
    take: f => YVZ.last(f).off ? 'A box that holds only short lived positions may die without much harm. A box that holds the trips may not.' : 'Positions, searches and trips have different needs, so they ended up in different places.',
    nodes: { phones: ['Phones', 'riders and drivers', 14, 130, 110], app: ['App servers', 'check, answer', 176, 130, 124], pg: ['Postgres', 'places, trips', 372, 20, 130], pos: ['Position store', 'newest position only', 372, 240, 150], match: ['Matcher', 'pairs, offers', 372, 130, 130], log: ['Log', 'history of positions', 538, 130, 114] },
    stages: [
      [['phones', 'app', 'pg'], [['phones', 'app'], ['app', 'pg']], 'One database holds the places, the trips and the position of every driver. For one small town this works.', '1 city, 200 drivers'],
      [['pos'], [['app', 'pos', '250,000/s']], 'A million drivers report every 4 seconds. The database would write to disk 250,000 times per second for values that are old after 4 seconds, so positions move into memory.', '1,000,000 ÷ 4 = 250,000'],
      [['match'], [['app', 'match'], ['match', 'pos'], ['match', 'pg', 'trip']], 'Two app servers promised the same car to two riders. Now one place for each city collects requests and gives out cars.', 'one matcher for each city'],
      [['log'], [['match', 'log']], 'The payment team wants to know which way a trip took. The store forgets, so a copy of each position goes into a log that is read later.', 'history: a second path']],
    out: { pos: ['The position store is gone. For some seconds the map is empty. Every phone reports again within 4 seconds, so the new store fills itself.', 'refill time ≈ 4 s'], pg: ['Postgres is gone. No new trip can begin, because a trip must be written down. Running trips go on, and the phones keep their messages until it is back.', 'new trips: 0'], match: ['The matcher is gone. Requests wait in the database until a second matcher takes over the city.', 'delay, no loss'], log: ['The log is gone. Rides go on as before. The history gets a gap, and prices for these minutes come from the plan and not from the real way.', 'riders notice nothing'] }
  }));

  CW.trace('sdygrowbook', grow({
    title: 'The ticket shop grows box by box', sub: 'We begin with one server and one database and add a box only when something hurts. At the end you may switch one box off.',
    ask: 'Which box is there for which pain?',
    take: f => YVZ.last(f).off ? 'The seats and the money live in the database. All other boxes only keep the crowd away from it.' : 'Most of the boxes protect one small table with 60,000 rows from two million people.',
    nodes: { fans: ['Fans', '2 million', 10, 130, 90], cdn: ['CDN', 'pages, pictures', 132, 24, 116], room: ['Waiting room', 'lets in 50 a second', 132, 130, 132], app: ['App servers', 'seat map, holds', 304, 130, 122], pg: ['Postgres', 'seats, orders', 480, 130, 130], map: ['Seat map copy', 'one second old', 304, 24, 130], bank: ['Payment service', 'asks the bank', 480, 240, 150], work: ['Workers', 'mails, refunds', 304, 240, 130] },
    stages: [
      [['fans', 'app', 'pg'], [['fans', 'app'], ['app', 'pg']], 'One server and one database sell the seats. For a theatre with 300 chairs this is right.', '300 seats, 1 evening'],
      [['bank'], [['pg', 'bank', 'later']], 'Paying takes seconds and sometimes minutes. The seat is held in the database, and the payment happens outside of the transaction.', 'hold 10 minutes'],
      [['work'], [['bank', 'work']], 'Tickets must be sent and late money must go back. Workers do this from a list of open tasks, so no buyer waits for it.', 'mail: later'],
      [['cdn'], [['fans', 'cdn', 'pages']], 'Two million people load pictures and texts. These are the same for all, so a CDN hands them out near the user.', '9 of 10 requests'],
      [['map'], [['app', 'map']], 'Everybody looks at the seat map again and again. A copy that is one second old answers them, and the truth is asked only for a hold.', 'reads: 1 for each second'],
      [['room'], [['fans', 'room'], ['room', 'app', '50/s']], 'There are still a hundred times more people than places. The waiting room gives out numbers and lets in only as many as the shop can serve.', 'inside ≤ 9,000', ['fansapp']]],
    out: { room: ['The waiting room is gone. If the door opens fully, the crowd falls on the app servers. So the plan is to close the door and to show a page that says when the sale goes on.', 'closed is better than open'], cdn: ['The CDN is gone, and all pictures are asked from our servers. The waiting room must let in fewer people at once.', '10 times more requests'], map: ['The copy of the map is gone. The app servers show areas and no single seats, and the database still decides about each hold.', 'less pretty, still right'], pg: ['Postgres is gone and nobody can hold a seat. A replica takes over. All holds and all sold seats must be in it, so it confirms each change before we say yes.', 'no lost seat'], bank: ['The payment service is gone. Holds are made longer, and the door is closed for new people until money flows again.', 'make holds longer'], work: ['The workers are gone. Nobody loses a seat. The mails go out later, because each open task is a row in the database.', 'later, not lost'] }
  }));

  CW.trace('sdygrowmoney', grow({
    title: 'The payment system grows box by box', sub: 'We begin with one server and one table and add a box only when something hurts. At the end you may switch one box off.',
    ask: 'Which box is there for which pain?',
    take: f => YVZ.last(f).off ? 'As long as the ledger stands and every open payment is written down, the rest can be made up for later.' : 'Little of this is about load. Most of the boxes exist because two companies must agree about the same rupee.',
    nodes: { app: ['Shop or app', 'the customer', 10, 130, 100], api: ['Payment service', 'keys, states', 148, 130, 136], led: ['Ledger', 'entries, balances', 330, 130, 130], gate: ['Bank gateway', 'one for each bank', 330, 24, 130], bank: ['Bank', 'another company', 520, 24, 124], work: ['Workers', 'open tasks', 520, 130, 124], rec: ['Reconciliation', 'compares each night', 520, 240, 130], risk: ['Risk check', 'yes, no, ask more', 148, 24, 130] },
    stages: [
      [['app', 'api', 'led'], [['app', 'api'], ['api', 'led']], 'One service and one database move money between wallets. Everything happens in one transaction, so this version is correct from the first day.', 'inside one database'],
      [['gate', 'bank'], [['api', 'gate'], ['gate', 'bank', 'key']], 'Now money comes from a bank. It cannot take part in our transaction. The gateway speaks its language and sends the same key with every attempt.', 'two companies, no common transaction'],
      [['work'], [['led', 'work']], 'A payment may hang because an answer was lost. Each open payment is a row, and workers ask the bank until its end is known.', 'started > 2 min → ask'],
      [['risk'], [['api', 'risk']], 'Stolen cards are used for payments. A check looks at each payment before any money moves, and it must answer quickly.', 'limit 100 ms'],
      [['rec'], [['bank', 'rec', 'file'], ['led', 'rec']], 'In spite of all care both books differ sometimes. Every night a program compares them line by line, and people look at what is left.', 'ours = theirs, or a question']],
    out: { gate: ['The gateway is gone. Payments between wallets go on. Payments by card wait in the state started, and nobody is told that they have failed.', 'unknown is not failed'], work: ['The workers are gone. New payments go through, and those that hang stay open longer. Nothing is lost, because each one is a row.', 'open payments grow'], led: ['The ledger is gone. We stop taking payments at once. A payment that we cannot write down must not happen.', 'closed, on purpose'], risk: ['The risk check does not answer. For small amounts we go on without it, large ones must wait. The business has decided this limit in advance.', 'below 2,000: yes'], rec: ['The comparison does not run tonight. No customer notices. Errors stay hidden for one more day, so somebody must be told.', 'alarm, not outage'] }
  }));

  CW.trace('sdygrowmedia', grow({
    title: 'The video service grows box by box', sub: 'We begin with one server that keeps the films on its own disk. Each new box takes away one pain. At the end you may switch one box off.',
    ask: 'Which box is there for which pain?',
    take: f => YVZ.last(f).off ? 'Watching and uploading share almost nothing, so an accident on one side leaves the other one alone.' : 'The large bytes go past our own servers on both ways. Our servers only handle small lists.',
    nodes: { up: ['Uploader', 'phone or camera', 10, 24, 108], app: ['App servers', 'small answers', 160, 130, 124], disk: ['Object store', 'originals, pieces', 330, 24, 130], db: ['Database', 'names, states', 330, 130, 130], q: ['Queue', 'pieces to encode', 516, 24, 128], work: ['Encoders', 'many sizes', 516, 130, 128], cdn: ['CDN', 'copies near you', 160, 240, 124], view: ['Viewer', 'the player', 10, 240, 108] },
    stages: [
      [['up', 'app', 'view'], [['up', 'app'], ['app', 'view']], 'One server takes the film, keeps it on its disk and sends it to everybody. For a school this is enough.', '10 Gbit/s ÷ 4 = 2,500 viewers'],
      [['disk', 'db'], [['up', 'disk', 'bytes'], ['app', 'db']], 'The films fill the disk, and a dead server takes them along. The uploader now sends the bytes straight to an object store. The database knows only the name and the state.', '400 TB each day'],
      [['q', 'work'], [['disk', 'q'], ['q', 'work'], ['work', 'disk']], 'A phone cannot play every original, and a slow line cannot carry it. Encoders cut each film into pieces and make each piece in several sizes.', 'pieces × sizes = tasks'],
      [['cdn'], [['disk', 'cdn'], ['cdn', 'view', 'pieces']], 'Millions want to watch in the evening. Copies of the pieces lie in many cities, and the player gets them there.', '33 Tbit/s from the edge']],
    out: { cdn: ['The CDN does not answer. The object store and our lines cannot carry the evening. Players change to a second CDN, whose address is in the list too.', 'two CDNs, one list'], work: ['The encoders stand still. All ready films play as before. New ones wait in the queue and appear later.', 'late, not lost'], db: ['The database is gone. People who watch go on watching, because the player has its list. Nobody can search or start a new film.', 'running films play on'], disk: ['The object store does not answer. Popular films play on from the CDN, rare ones do not start, and uploads must wait.', 'the edge holds the popular ones'], q: ['The queue is gone. The database knows which films are not ready, so a job can write the tasks again.', 'the state is in the database'] }
  }));
})();
