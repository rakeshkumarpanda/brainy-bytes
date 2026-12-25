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
})();
