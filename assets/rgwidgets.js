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
