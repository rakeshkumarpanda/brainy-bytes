/* ===== RAG and Vector Databases animations.
   Every animation is a step by step trace built on MLZ.trace (assets/mlwidgets.js). It starts empty. Each press of
   Step adds one piece of the picture and explains it in plain words under the picture, and assets/voiceteach.js
   reads that line aloud when the voice is on. Reset puts every setting back. Helpers come from ASZ (assets/aswidgets.js),
   GAZ (assets/gawidgets.js) and CYP (assets/cywidgets4.js). Every search shown here runs on tiny made up data inside
   the page, so nothing is sent anywhere. ===== */
const RGZ = (() => {
  const { D } = MLZ;
  const words = s => String(s).toLowerCase().replace(/[^a-z0-9 ]+/g, ' ').split(/\s+/).filter(Boolean);
  const STOP = new Set('a an the is are was were be to of and or in on at for with by it its this that how what when where who why do does did can i my me you your we our from as about into which there their will would should could has have had not no yes'.split(' '));
  const terms = s => words(s).filter(w => !STOP.has(w));
  const dot = (a, b) => a.reduce((s, x, i) => s + x * b[i], 0);
  const norm = a => Math.sqrt(dot(a, a));
  const cos = (a, b) => { const n = norm(a) * norm(b); return n ? dot(a, b) / n : 0; };
  const l2 = (a, b) => Math.sqrt(a.reduce((s, x, i) => s + (x - b[i]) ** 2, 0));
  const r3 = v => (Math.round(v * 1000) / 1000).toFixed(3);
  /* a document card: title line and a short body, highlighted when on */
  function card(z, x, y, w, h, title, body, o = {}) {
    const c = z.col;
    MLZ.rr(z.g, x, y, w, h, 9, { fill: o.fill || c.surf, stroke: o.on ? c.cv : c.line, w: o.on ? 2.4 : 1.2, dash: o.dash });
    D.text(z.g, title, x + 8, y + 17, { s: MLZ.fit(z.g, title, w - 16, 12.5, { b: true }), b: true, c: o.dim ? c.ink2 : c.ink });
    if (body) MLZ.wrap(z.g, body, x + 8, y + 34, w - 16, { s: 11, c: c.ink2, lh: 14 });
    if (o.score !== undefined) GAZ.pill(z, x + w - 62, y + h - 24, o.score, o.on ? c.cv : c.ink2, { s: 11 });
  }
  return { words, terms, dot, norm, cos, l2, r3, card, STOP };
})();

/* =====================================================================================================
   Foundations 1.1  The RAG loop: question, retrieve, build the prompt, answer with a citation
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { terms, card } = RGZ;
  const DOCS = [
    ['Library hours', 'The school library opens at 8 am and closes at 5 pm on weekdays.'],
    ['Borrowing books', 'Each student can borrow 3 books for 14 days.'],
    ['Late fees', 'A late book costs 2 rupees for every day it is late.'],
    ['Sports day', 'Sports day is on 12 January. Parents are welcome.'],
    ['Lost cards', 'A lost library card costs 50 rupees to replace.']
  ];
  const ANSWER = {
    0: 'The library opens at 8 am and closes at 5 pm on weekdays',
    1: 'You can borrow 3 books for 14 days',
    2: 'A late book costs 2 rupees per day',
    3: 'Sports day is on 12 January',
    4: 'A new library card costs 50 rupees'
  };
  trace('rgloop', {
    title: 'The RAG loop: find the right page, then answer from it',
    sub: 'Type a question about the school handbook. The trace scores every page by shared words, keeps the best two, puts them into the prompt and writes an answer that cites its page. Real systems score by meaning with embeddings, which later chapters build.',
    W: 660, H: 400,
    params: [{ k: 'q', label: 'Your question', type: 'text', v: 'How many books can I borrow?' },
      { k: 'k', label: 'Pages to keep (top k)', min: 1, max: 3, v: 2 }],
    tips: [
      { t: 'Play the default question and watch which page wins.', play: true },
      { t: 'Ask about fees. Two pages talk about money.', set: { q: 'What is the late fee for a book?' }, play: true },
      { t: 'Ask about something the handbook does not cover.', set: { q: 'Who won the cricket match?' }, play: true }
    ],
    frames(p) {
      const q = terms(p.q);
      if (!q.length) throw new Error('Type a question with at least one real word.');
      const sc = DOCS.map((d, i) => ({ i, s: terms(d[0] + ' ' + d[1]).filter(w => q.includes(w)).length }));
      const order = sc.slice().sort((a, b) => b.s - a.s || a.i - b.i);
      const keep = order.slice(0, p.k).filter(o => o.s > 0);
      const fr = [{ ph: 0, say: `The question is "${MLZ.esc(p.q)}". Its important words are: <b>${q.join(', ')}</b>.` }];
      DOCS.forEach((d, i) => fr.push({ ph: 1, upto: i, sc, say: `Page "${d[0]}" shares <b>${sc[i].s}</b> important word${sc[i].s === 1 ? '' : 's'} with the question.` }));
      if (!keep.length) {
        fr.push({ ph: 2, sc, keep, say: 'No page shares a word with the question. A good RAG system now says "I could not find this in the handbook" instead of guessing.' });
        fr.push({ ph: 4, sc, keep, end: true, say: 'Answer: I could not find this in the handbook. Saying so is better than making something up.' });
        return fr;
      }
      fr.push({ ph: 2, sc, keep, say: `Keep the top ${keep.length}: ${keep.map(o => '"' + DOCS[o.i][0] + '"').join(' and ')}. This is the retrieval step.` });
      fr.push({ ph: 3, sc, keep, say: 'Build the prompt: the instructions, the kept pages with numbers, then the question. The model is told to answer only from these pages.' });
      fr.push({ ph: 4, sc, keep, end: true, say: `Answer: ${ANSWER[keep[0].i]} [1]. The [1] points to the page "${DOCS[keep[0].i][0]}", so a reader can check it.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      MLZ.box(z, 16, 10, z.W - 32, 30, 'Question: ' + z.p.q, { fill: CYP.tint(z, 'blue', 0.14), s: 13, b: true });
      const w = (z.W - 32 - 4 * 8) / 5;
      DOCS.forEach((d, i) => {
        const shown = f.ph > 1 || (f.ph === 1 && i <= f.upto);
        const kept = f.keep && f.keep.some(o => o.i === i);
        card(z, 16 + i * (w + 8), 54, w, 112, d[0], d[1], { on: kept, dim: f.ph >= 2 && !kept, score: shown ? f.sc[i].s + ' shared' : undefined });
      });
      if (f.ph >= 3) {
        MLZ.rr(z.g, 16, 182, z.W - 32, 112, 10, { fill: c.surf, stroke: c.line, w: 1.2 });
        D.text(z.g, 'Prompt sent to the model', 26, 200, { s: 12.5, b: true, c: c.ink });
        let y = 220;
        D.text(z.g, 'Answer only from the numbered pages. Cite them like [1]. If they do not say, reply that you do not know.', 26, y, { s: 11.5, c: c.ink2 }); y += 20;
        f.keep.forEach((o, n) => { D.text(z.g, `[${n + 1}] ${DOCS[o.i][1]}`, 26, y, { s: MLZ.fit(z.g, `[${n + 1}] ${DOCS[o.i][1]}`, z.W - 60, 11.5), c: c.ink }); y += 18; });
        D.text(z.g, 'Question: ' + z.p.q, 26, y, { s: MLZ.fit(z.g, 'Question: ' + z.p.q, z.W - 60, 11.5, { b: true }), b: true, c: c.ink });
      } else if (f.ph === 2 && !f.keep.length) {
        ASZ.panel(z, 16, 182, z.W - 32, 70, 'Nothing relevant found', 'Retrieval found no page about this question.', 'orange');
      }
      if (f.end) {
        const txt = f.keep.length ? `${ANSWER[f.keep[0].i]} [1]` : 'I could not find this in the handbook.';
        MLZ.box(z, 16, 308, z.W - 32, 40, 'Answer: ' + txt, { fill: CYP.tint(z, f.keep.length ? 'green' : 'orange', 0.25), s: 13, b: true });
        CYP.banner(z, z.H - 42, f.keep.length ? 'Grounded answer with a source' : 'Honest answer: not in the documents', true);
      }
    }
  });
})();

/* =====================================================================================================
   Foundations 1.2  BM25 step by step: look up each word in the inverted index, then add up the scores
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { terms } = RGZ;
  const DOCS = ['refund policy refund within 7 days of delivery',
    'shipping to every state in india takes 3 to 5 days',
    'return a damaged product and get a full refund',
    'our office address and opening days',
    'gift cards cannot be refunded or returned'];
  const TOK = DOCS.map(d => terms(d));
  const N = DOCS.length, avg = TOK.reduce((s, t) => s + t.length, 0) / N;
  const df = w => TOK.filter(t => t.includes(w)).length;
  const idf = w => Math.log((N - df(w) + 0.5) / (df(w) + 0.5) + 1);
  trace('rgbm25', {
    title: 'BM25: how a search engine ranks pages by words',
    sub: 'Type a search. Each word is looked up in the inverted index, gets an IDF weight (rare words count more), and adds a score to every page that contains it. Longer pages and repeated words are damped by k1 and b.',
    W: 660, H: 430,
    params: [{ k: 'q', label: 'Search words', type: 'text', v: 'refund days' },
      { k: 'k1', label: 'k1 (how fast repeats stop helping)', min: 0, max: 3, step: 0.1, v: 1.2 },
      { k: 'b', label: 'b (how much long pages are damped)', min: 0, max: 1, step: 0.05, v: 0.75 }],
    tips: [
      { t: 'Play the default search. "days" is in four pages, so it counts little.', play: true },
      { t: 'Search a rare word. One page gets all the score.', set: { q: 'damaged' }, play: true },
      { t: 'Set b to 0 and long pages are no longer damped.', set: { q: 'refund days', b: 0 }, play: true }
    ],
    frames(p) {
      const q = [...new Set(terms(p.q))];
      if (!q.length) throw new Error('Type at least one search word.');
      const sc = DOCS.map(() => 0), fr = [];
      fr.push({ ph: 0, q, sc: sc.slice(), say: `The search words are <b>${q.join(', ')}</b>. There are ${N} pages with ${MLZ.f2(avg, 1)} words on average.` });
      q.forEach((w, wi) => {
        const n = df(w), W = idf(w);
        fr.push({ ph: 1, q, wi, sc: sc.slice(), say: `"${w}" appears in ${n} of ${N} pages. Its IDF weight is ln((${N} − ${n} + 0.5) / (${n} + 0.5) + 1) = <b>${MLZ.f2(W)}</b>.${n === 0 ? ' No page has it, so it adds nothing.' : ''}` });
        TOK.forEach((t, i) => {
          const f = t.filter(x => x === w).length;
          if (!f) return;
          const part = W * f * (p.k1 + 1) / (f + p.k1 * (1 - p.b + p.b * t.length / avg));
          sc[i] += part;
          fr.push({ ph: 2, q, wi, hit: i, sc: sc.slice(), say: `Page ${i + 1} has "${w}" ${f} time${f > 1 ? 's' : ''} in ${t.length} words. It gains ${MLZ.f2(W)} × ${f} × ${MLZ.f2(p.k1 + 1)} / (${f} + ${MLZ.f2(p.k1)} × (1 − ${p.b} + ${p.b} × ${t.length} / ${MLZ.f2(avg, 1)})) = <b>${MLZ.f2(part)}</b>.` });
        });
      });
      const best = sc.indexOf(Math.max(...sc));
      fr.push({ ph: 3, q, sc: sc.slice(), best: sc[best] > 0 ? best : -1, end: true, say: sc[best] > 0 ? `Sorted by score, page ${best + 1} wins with ${MLZ.f2(sc[best])}. This is the BM25 ranking used by Elasticsearch, OpenSearch and Lucene.` : 'No page contains any search word, so BM25 finds nothing. Keyword search cannot match meaning, which is why embeddings come next.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, g = z.g;
      D.text(g, 'Inverted index (word → pages)', 16, 22, { s: 12.5, b: true, c: c.ink });
      f.q.slice(0, 5).forEach((w, i) => {
        const on = f.wi === i, y = 34 + i * 26;
        MLZ.box(z, 16, y, 110, 22, w, { fill: on ? c.cv : c.surf, c: on ? '#fff' : c.ink, s: 12, b: true, r: 6 });
        const posts = TOK.map((t, k) => t.includes(w) ? k + 1 : 0).filter(Boolean);
        D.text(g, posts.length ? '→ pages ' + posts.join(', ') : '→ no page', 134, y + 15, { s: 12, c: on ? c.ink : c.ink2, b: on });
        if (f.ph >= 1 && i <= (f.wi ?? 99)) D.text(g, 'IDF ' + MLZ.f2(idf(w)), 290, y + 15, { s: 12, mono: true, c: c.ink2 });
      });
      const max = Math.max(1, ...f.sc);
      D.text(g, 'Pages and their BM25 score', 16, 186, { s: 12.5, b: true, c: c.ink });
      DOCS.forEach((d, i) => {
        const y = 196 + i * 40, on = f.hit === i || f.best === i;
        MLZ.rr(g, 16, y, 400, 34, 7, { fill: on ? CYP.tint(z, 'green', 0.22) : c.surf, stroke: on ? c.cv : c.line, w: on ? 2 : 1 });
        D.text(g, (i + 1) + '. ' + d, 24, y + 21, { s: MLZ.fit(g, (i + 1) + '. ' + d, 384, 11.5), c: c.ink });
        const bw = f.sc[i] / max * 160;
        if (f.sc[i] > 0) MLZ.rr(g, 428, y + 8, Math.max(2, bw), 18, 4, { fill: on ? c.green : c.cv });
        D.text(g, MLZ.f2(f.sc[i]), 428 + Math.max(2, bw) + 6, y + 22, { s: 12, b: true, c: c.ink });
      });
    }
  });
})();

/* =====================================================================================================
   Foundations 1.3  How an embedding model learns: pull matching pairs together, push the others apart
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { cos } = RGZ;
  const Q = ['money back?', 'when will it arrive?', 'is it broken?', 'where is the office?'];
  const P = ['Refund policy', 'Shipping times', 'Damaged items', 'Contact us'];
  const START = { q: [[0.2, 0.9], [-0.7, 0.5], [0.9, -0.3], [-0.4, -0.8]], d: [[-0.8, -0.3], [0.7, 0.6], [-0.2, 0.95], [0.85, -0.6]] };
  const unit = v => { const n = Math.hypot(v[0], v[1]) || 1; return [v[0] / n, v[1] / n]; };
  trace('rgcontrast', {
    title: 'Contrastive training: how an embedding model learns what matches',
    sub: 'Four questions and the four pages that answer them start in random places on a circle. Each training round pulls every question towards its own page and pushes it away from the wrong pages. Watch the grid: the matching scores on the diagonal grow, the others shrink.',
    W: 660, H: 420,
    params: [{ k: 'rounds', label: 'Training rounds', min: 1, max: 8, v: 5 },
      { k: 'lr', label: 'Learning rate (step size)', min: 0.05, max: 0.6, step: 0.05, v: 0.3 }],
    tips: [
      { t: 'Play it and watch the pairs line up.', play: true },
      { t: 'A tiny learning rate learns slowly.', set: { lr: 0.05 }, play: true },
      { t: 'Only one round: still mixed up.', set: { rounds: 1, lr: 0.3 }, play: true }
    ],
    frames(p) {
      let q = START.q.map(unit), d = START.d.map(unit);
      const snap = () => ({ q: q.map(v => v.slice()), d: d.map(v => v.slice()) });
      const acc = () => q.filter((v, i) => d.map(x => cos(v, x)).indexOf(Math.max(...d.map(x => cos(v, x)))) === i).length;
      const fr = [{ ...snap(), r: 0, say: `Before training the vectors are random. Only ${acc()} of 4 questions are closest to their own page.` }];
      for (let r = 1; r <= p.rounds; r++) {
        const nq = q.map((v, i) => {
          let g = [d[i][0] - v[0], d[i][1] - v[1]];
          d.forEach((x, j) => { if (j !== i) { const s = Math.max(0, cos(v, x)); g = [g[0] - s * (x[0] - v[0]) * 0.6, g[1] - s * (x[1] - v[1]) * 0.6]; } });
          return unit([v[0] + p.lr * g[0], v[1] + p.lr * g[1]]);
        });
        const nd = d.map((x, i) => unit([x[0] + p.lr * (q[i][0] - x[0]), x[1] + p.lr * (q[i][1] - x[1])]));
        q = nq; d = nd;
        const diag = q.reduce((s, v, i) => s + cos(v, d[i]), 0) / 4;
        fr.push({ ...snap(), r, say: `Round ${r}: each question moves towards its page and away from the others. Average matching score is now <b>${MLZ.f2(diag)}</b>, and ${acc()} of 4 questions find their own page first.` });
      }
      fr.push({ ...snap(), r: p.rounds, end: true, say: acc() === 4 ? 'Every question now lands next to its answer. Real models do this with millions of pairs and hundreds of dimensions, which is how “money back” ends up near “refund”.' : 'Not every pair is matched yet. More rounds or a better step size would help, just like in real training.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, g = z.g, cx = 170, cy = 200, R = 130;
      D.circle(g, cx, cy, R, { stroke: c.line, w: 1 });
      D.line(g, cx - R - 8, cy, cx + R + 8, cy, c.line, 0.8, [3, 3]); D.line(g, cx, cy - R - 8, cx, cy + R + 8, c.line, 0.8, [3, 3]);
      const col = i => MLZ.klass(z, i);
      f.q.forEach((v, i) => {
        const x = cx + v[0] * R, y = cy - v[1] * R, dx = cx + f.d[i][0] * R, dy = cy - f.d[i][1] * R;
        D.line(g, x, y, dx, dy, col(i), 1.2, [4, 3]);
        D.circle(g, x, y, 7, { fill: col(i), stroke: c.ink, w: 1 });
        MLZ.rr(g, dx - 7, dy - 7, 14, 14, 3, { fill: col(i), stroke: c.ink, w: 1 });
      });
      D.text(g, 'circle = question, square = page', cx, cy + R + 24, { a: 'center', s: 11.5, c: c.ink2 });
      D.text(g, `Round ${f.r}`, cx, 26, { a: 'center', s: 13, b: true, c: c.ink });
      const x0 = 340, y0 = 60, cw = 56, ch = 34;
      D.text(g, 'Cosine similarity: question (row) vs page (column)', x0, 40, { s: 12, b: true, c: c.ink });
      P.forEach((t, j) => D.text(g, t.split(' ')[0], x0 + 84 + j * cw + cw / 2, y0 + 12, { a: 'center', s: 11, b: true, c: col(j) }));
      Q.forEach((t, i) => {
        D.text(g, t.length > 12 ? t.slice(0, 11) + '…' : t, x0 + 80, y0 + 40 + i * ch, { a: 'right', s: 11, c: col(i), b: true });
        f.d.forEach((x, j) => {
          const s = cos(f.q[i], x), hot = s > 0 ? s : 0;
          MLZ.rr(g, x0 + 84 + j * cw, y0 + 22 + i * ch, cw - 4, ch - 4, 5, { fill: i === j ? CYP.tint(z, 'green', 0.12 + 0.6 * hot) : CYP.tint(z, 'red', 0.08 + 0.4 * hot), stroke: i === j ? c.ink : c.line, w: i === j ? 1.4 : 0.8 });
          D.text(g, MLZ.f2(s), x0 + 84 + j * cw + (cw - 4) / 2, y0 + 22 + i * ch + ch / 2 + 2, { a: 'center', s: 12, mono: true, b: i === j, c: c.ink });
        });
      });
      if (f.end) CYP.banner(z, z.H - 42, 'Matching pairs close together, others apart', true);
    }
  });
})();

/* =====================================================================================================
   Foundations 2.2  Four ways to say "close": cosine, dot product, Euclidean and Manhattan distance
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { cos, dot, l2, norm } = RGZ;
  const MET = {
    cos: ['Cosine similarity', 'higher is closer', (a, b) => cos(a, b), -1],
    dot: ['Dot product', 'higher is closer', (a, b) => dot(a, b), -1],
    l2: ['Euclidean (L2) distance', 'lower is closer', (a, b) => l2(a, b), 1],
    l1: ['Manhattan (L1) distance', 'lower is closer', (a, b) => Math.abs(a[0] - b[0]) + Math.abs(a[1] - b[1]), 1]
  };
  trace('rgdist', {
    title: 'Which page is closest? It depends on how you measure',
    sub: 'The query and three pages are arrows on a flat map. Pick a measure and step through the scores. Page C points the same way as the query but is much longer, so cosine and dot product disagree. Type your own points to test.',
    W: 660, H: 400,
    params: [{ k: 'm', label: 'Measure', type: 'select', v: 'cos', opts: Object.entries(MET).map(([k, v]) => [k, v[0]]) },
      { k: 'pts', label: 'Query, then pages A, B, C (x y per line)', type: 'area', v: '3 1\n2 2\n3 -1\n6 2' },
      { k: 'nz', label: 'Normalise every arrow to length 1 first', type: 'check', v: false }],
    tips: [
      { t: 'Cosine: C wins because it points the same way.', play: true },
      { t: 'Dot product: the long page C wins by a lot.', set: { m: 'dot' }, play: true },
      { t: 'Euclidean: the short page A is nearest to the tip.', set: { m: 'l2' }, play: true },
      { t: 'Normalise first and all measures agree.', set: { m: 'l2', nz: true }, play: true }
    ],
    frames(p) {
      let pts = MLZ.points(p.pts).map(o => [o.x, o.y]);
      if (pts.length < 2 || pts.length > 4) throw new Error('Give the query and one to three pages, one "x y" pair per line.');
      if (pts.some(v => norm(v) === 0)) throw new Error('An arrow cannot have length 0.');
      if (p.nz) pts = pts.map(v => [v[0] / norm(v), v[1] / norm(v)]);
      const M = MET[p.m], q = pts[0], docs = pts.slice(1), names = ['A', 'B', 'C'];
      const sc = docs.map(d => M[2](q, d));
      const fr = [{ pts, sc: [], say: `The query arrow is (${MLZ.f2(q[0])}, ${MLZ.f2(q[1])}). We measure every page with <b>${M[0]}</b>, where ${M[1]}.${p.nz ? ' All arrows were first scaled to length 1.' : ''}` }];
      docs.forEach((d, i) => {
        let how = '';
        if (p.m === 'cos') how = `dot ${MLZ.f2(dot(q, d))} / (${MLZ.f2(norm(q))} × ${MLZ.f2(norm(d))})`;
        if (p.m === 'dot') how = `${MLZ.f2(q[0])} × ${MLZ.f2(d[0])} + ${MLZ.f2(q[1])} × ${MLZ.f2(d[1])}`;
        if (p.m === 'l2') how = `√((${MLZ.f2(q[0])} − ${MLZ.f2(d[0])})² + (${MLZ.f2(q[1])} − ${MLZ.f2(d[1])})²)`;
        if (p.m === 'l1') how = `|${MLZ.f2(q[0])} − ${MLZ.f2(d[0])}| + |${MLZ.f2(q[1])} − ${MLZ.f2(d[1])}|`;
        fr.push({ pts, sc: sc.slice(0, i + 1), cur: i, say: `Page ${names[i]}: ${how} = <b>${MLZ.f2(sc[i], 3)}</b>.` });
      });
      const order = sc.map((s, i) => i).sort((a, b) => M[3] * (sc[a] - sc[b]));
      fr.push({ pts, sc, best: order[0], end: true, say: `Ranking by ${M[0].toLowerCase()}: ${order.map(i => names[i]).join(', ')}. Page ${names[order[0]]} is closest. ${p.nz ? 'With length 1 arrows, cosine, dot product and Euclidean always give the same order.' : 'Try another measure: the winner can change when lengths differ.'}` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, g = z.g, all = f.pts.flat(), m = Math.max(1, ...all.map(Math.abs)) * 1.15;
      const P = MLZ.plot(z, [16, 16, 340, 326], [-m, m], [-m, m], { xl: 'x', yl: 'y' });
      const names = ['Query', 'A', 'B', 'C'];
      f.pts.forEach((v, i) => {
        const col = i === 0 ? c.red : (f.best === i - 1 ? c.green : f.cur === i - 1 ? c.cv : c.ink2);
        D.arrow(g, P.X(0), P.Y(0), P.X(v[0]), P.Y(v[1]), col, i === 0 || f.best === i - 1 ? 3 : 2);
        D.text(g, names[i], P.X(v[0]) + (v[0] >= 0 ? 6 : -6), P.Y(v[1]) + (i === 0 ? 18 : -6), { a: v[0] >= 0 ? 'left' : 'right', s: 12.5, b: true, c: col });
      });
      const M = MET[z.p.m];
      D.text(g, M[0], 380, 40, { s: 13, b: true, c: c.ink });
      D.text(g, M[1], 380, 58, { s: 11.5, c: c.ink2 });
      f.pts.slice(1).forEach((v, i) => {
        const y = 80 + i * 56, on = f.best === i, has = i < f.sc.length;
        MLZ.rr(g, 380, y, 260, 46, 9, { fill: on ? CYP.tint(z, 'green', 0.25) : c.surf, stroke: on ? c.green : f.cur === i ? c.cv : c.line, w: on || f.cur === i ? 2 : 1 });
        D.text(g, `Page ${'ABC'[i]}  (${MLZ.f2(v[0])}, ${MLZ.f2(v[1])})`, 392, y + 19, { s: 12, b: true, c: c.ink });
        D.text(g, has ? 'score ' + MLZ.f2(f.sc[i], 3) : 'not measured yet', 392, y + 36, { s: 12, mono: true, c: has ? c.ink : c.ink2 });
      });
      if (f.end) CYP.banner(z, z.H - 42, 'Closest: page ' + 'ABC'[f.best], true);
    }
  });
})();

/* =====================================================================================================
   Foundations 3.1  Build the lab stack layer by layer, with the command for your computer at each layer
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const L = [
    ['Your computer', { win: 'Windows 11 with WSL 2 turned on', mac: 'macOS 14 or newer', lin: 'Ubuntu 24.04 or similar' }, 'Any laptop with 8 GB of memory is enough for this subject.'],
    ['Python with uv', { win: 'powershell -c "irm https://astral.sh/uv/install.ps1 | iex"', mac: 'curl -LsSf https://astral.sh/uv/install.sh | sh', lin: 'curl -LsSf https://astral.sh/uv/install.sh | sh' }, 'uv installs Python and packages quickly and keeps each project separate.'],
    ['Node.js 22 or newer', { win: 'winget install OpenJS.NodeJS.LTS', mac: 'brew install node', lin: 'install from nodejs.org or with nvm' }, 'Needed for the TypeScript examples.'],
    ['Docker', { win: 'Docker Desktop with the WSL 2 backend', mac: 'Docker Desktop or OrbStack', lin: 'sudo apt install docker.io' }, 'Runs PostgreSQL in a container so nothing else on your computer changes.'],
    ['PostgreSQL with pgvector', { win: 'docker run -d --name pgv -e POSTGRES_PASSWORD=lab -p 5432:5432 pgvector/pgvector:pg18', mac: 'docker run -d --name pgv -e POSTGRES_PASSWORD=lab -p 5432:5432 pgvector/pgvector:pg18', lin: 'docker run -d --name pgv -e POSTGRES_PASSWORD=lab -p 5432:5432 pgvector/pgvector:pg18' }, 'Then run CREATE EXTENSION vector; once in your database.'],
    ['Local embedding model', { win: 'install Ollama, then: ollama pull embeddinggemma', mac: 'install Ollama, then: ollama pull embeddinggemma', lin: 'curl -fsSL https://ollama.com/install.sh | sh, then: ollama pull embeddinggemma' }, 'Free, private embeddings at http://localhost:11434/api/embed.'],
    ['Your RAG app', { win: 'uv init rag-lab, then uv add "psycopg[binary]" pgvector ollama', mac: 'uv init rag-lab, then uv add "psycopg[binary]" pgvector ollama', lin: 'uv init rag-lab, then uv add "psycopg[binary]" pgvector ollama' }, 'Python code that embeds, stores and searches. Lesson 5 shows it.']
  ];
  trace('rgstack', {
    title: 'Your RAG lab, one layer at a time',
    sub: 'Choose your computer. Each step adds one layer of the lab stack, bottom to top, with the command to install it. Stop at the layer you need: the browser already runs PostgreSQL with pgvector for every SQL example in this subject.',
    W: 660, H: 430,
    params: [{ k: 'os', label: 'Your computer', type: 'select', v: 'mac', opts: [['win', 'Windows'], ['mac', 'macOS'], ['lin', 'Linux']] }],
    tips: [
      { t: 'Play it for macOS.', play: true },
      { t: 'Windows needs WSL 2 for Docker.', set: { os: 'win' }, play: true },
      { t: 'Linux installs Docker with apt.', set: { os: 'lin' }, play: true }
    ],
    frames(p) {
      const fr = L.map((l, i) => ({ k: i, say: `<b>${l[0]}</b>: <code>${MLZ.esc(l[1][p.os])}</code>. ${l[2]}` }));
      fr.push({ k: L.length - 1, end: true, say: 'The stack is complete: Python and Node talk to PostgreSQL with pgvector in Docker, and to a local embedding model in Ollama. Everything runs offline on your own computer.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, g = z.g, h = 44, gap = 8, y0 = z.H - 56;
      L.forEach((l, i) => {
        if (i > f.k) return;
        const y = y0 - i * (h + gap) - h, on = i === f.k && !f.end;
        MLZ.rr(g, 16, y, z.W - 32, h, 9, { fill: on ? CYP.tint(z, 'blue', 0.22) : CYP.tint(z, 'green', 0.14), stroke: on ? c.cv : c.line, w: on ? 2.2 : 1.1 });
        D.text(g, l[0], 28, y + 18, { s: 12.5, b: true, c: c.ink });
        const cmd = l[1][z.p.os];
        D.text(g, cmd, 28, y + 35, { s: MLZ.fit(g, cmd, z.W - 70, 11, { mono: true }), mono: true, c: c.ink2 });
      });
      if (f.end) CYP.banner(z, z.H - 42, 'Lab ready: database, embeddings and app', true);
    }
  });
})();
