/* ===== Generative AI and LLM Engineering animations.
   Every animation is a step by step trace built on MLZ.trace (assets/mlwidgets.js). It starts empty. Each press of
   Step adds one piece of the picture and explains it in plain words under the picture, and assets/voiceteach.js
   reads that line aloud when the voice is on. Reset puts every setting back. The helpers CYP (assets/cywidgets4.js)
   draw faces, confetti and banners. Every model shown here is a tiny made up model that runs inside the page, so
   nothing is sent anywhere. ===== */
const GAZ = (() => {
  const { D } = MLZ;
  /* a pill shaped label. Returns its width */
  function pill(z, x, y, text, col, o = {}) {
    const g = z.g, s = o.s || 12, w = MLZ.tw(g, text, { s, b: true, mono: o.mono }) + 16;
    MLZ.rr(g, x, y, w, s + 10, (s + 10) / 2, { fill: col || z.col.cv, stroke: o.stroke, w: 1.2 });
    D.text(g, text, x + w / 2, y + (s + 10) / 2 + 1, { a: 'center', bl: 'middle', s, b: true, mono: o.mono, c: o.c || '#fff' });
    return w;
  }
  /* a row of pills that wraps onto the next line. items: [{t, col, c, stroke}] Returns the y under the last row */
  function pills(z, items, x, y, maxW, o = {}) {
    const s = o.s || 12, gap = o.gap || 6, lh = s + 16;
    let cx = x;
    items.forEach(it => {
      const w = MLZ.tw(z.g, it.t, { s, b: true, mono: o.mono }) + 16;
      if (cx > x && cx + w > x + maxW) { cx = x; y += lh; }
      pill(z, cx, y, it.t, it.col, { s, mono: o.mono, c: it.c, stroke: it.stroke });
      cx += w + gap;
    });
    return y + lh;
  }
  /* probability bars: items [{label, p, col, on}] */
  function probs(z, items, x, y, w, rowH = 24, o = {}) {
    const c = z.col, lw = o.lw || 110, max = o.max || Math.max(1e-9, ...items.map(t => t.p));
    items.forEach((t, i) => {
      const yy = y + i * rowH;
      D.text(z.g, t.label, x + lw - 8, yy + rowH / 2 + 4, { a: 'right', s: MLZ.fit(z.g, t.label, lw - 10, 12.5, { b: t.on, mono: o.mono }), b: t.on, mono: o.mono, c: t.dim ? c.ink2 : c.ink });
      const bw = Math.max(1, t.p / max * (w - lw - 64));
      MLZ.rr(z.g, x + lw, yy + 4, bw, rowH - 8, 4, { fill: t.dim ? c.line : (t.col || (t.on ? c.green : c.cv)) });
      D.text(z.g, o.fmt ? o.fmt(t.p) : (t.p * 100).toFixed(1) + '%', x + lw + bw + 6, yy + rowH / 2 + 4, { s: 12, b: true, c: t.dim ? c.ink2 : c.ink });
    });
    return y + items.length * rowH;
  }
  const words = s => String(s).toLowerCase().replace(/[^a-z0-9' \n]/g, ' ').split(/\s+/).filter(Boolean);
  const softmax = (xs, T = 1) => { const m = Math.max(...xs.map(v => v / T)); const e = xs.map(v => Math.exp(v / T - m)); const s = e.reduce((a, b) => a + b, 0); return e.map(v => v / s); };
  return { pill, pills, probs, words, softmax };
})();

/* =====================================================================================================
   Foundations 1.1  A tiny next word guesser: the same job as a phone keyboard and, at huge scale, an LLM
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { pills, probs, words } = GAZ;
  const { banner, face } = CYP;
  trace('ganext', {
    title: 'A tiny next word guesser, one word at a time',
    sub: 'Type a few sentences for the model to learn from, and a first word. The model counts which word followed which, then writes by always picking a likely next word. A large language model does the same job with billions of learned numbers instead of a small count table.',
    W: 660, H: 360,
    params: [
      { k: 'text', label: 'Sentences the model learns from', type: 'area', v: 'the cat sat on the mat. the cat ate the fish. the dog sat on the rug. the dog ate the bone.' },
      { k: 'start', label: 'First word', type: 'text', v: 'the' },
      { k: 'n', label: 'Words to write', min: 2, max: 8, v: 5 },
      { k: 'how', label: 'How to pick', type: 'select', v: 'greedy', opts: [['greedy', 'Always the most likely word'], ['second', 'Sometimes the second most likely (more variety)']] }
    ],
    tips: [
      { t: 'Play it as it is. Watch how “the” is followed by cat or dog, because those were most common in the sentences.', play: true },
      { t: 'Change the first word to “dog” and play. The model only knows what it saw.', set: { start: 'dog' }, play: true },
      { t: 'Pick “Sometimes the second most likely”. The text changes, which is why chatbots do not answer the same way twice.', set: { how: 'second' }, play: true },
      { t: 'Type a first word that never appears, such as “bird”. The model has nothing to say, a small taste of why models need lots of training text.', set: { start: 'bird' }, play: true }
    ],
    frames(p) {
      const ws = words(String(p.text).replace(/[.!?]/g, ' . '));
      const all = String(p.text).toLowerCase().replace(/[.!?]/g, ' . ').split(/\s+/).filter(Boolean);
      if (ws.length < 4) throw new Error('Please type at least one full sentence.');
      const next = {};
      for (let i = 0; i + 1 < all.length; i++) { const a = all[i], b = all[i + 1]; if (a === '.' || b === '.') continue; (next[a] = next[a] || {})[b] = (next[a][b] || 0) + 1; }
      let cur = words(p.start)[0] || 'the';
      const out = [cur], fr = [];
      fr.push({ out: out.slice(), say: `The model read ${all.filter(w => w !== '.').length} words and made a count table: for each word, which words came right after it and how often. We start the text with <b>${cur}</b>.` });
      for (let k = 0; k < p.n; k++) {
        const opts = next[cur];
        if (!opts) { fr.push({ out: out.slice(), stuck: cur, say: `The word <b>${cur}</b> was never followed by anything in the sentences, so this tiny model has no idea what comes next and stops. A real model has seen so much text that this almost never happens.` }); break; }
        const tot = Object.values(opts).reduce((a, b) => a + b, 0);
        const list = Object.entries(opts).map(([w, n]) => ({ w, p: n / tot })).sort((a, b) => b.p - a.p || (a.w < b.w ? -1 : 1));
        const pick = p.how === 'second' && list.length > 1 && k % 2 === 1 ? list[1] : list[0];
        fr.push({ out: out.slice(), cur, list, say: `After <b>${cur}</b> the model saw ${list.map(t => `<b>${t.w}</b> ${Math.round(t.p * 100)}%`).join(', ')}. These are its guesses for the next word, as chances.` });
        out.push(pick.w);
        fr.push({ out: out.slice(), cur, list, pick: pick.w, say: `It picks <b>${pick.w}</b>${pick === list[0] ? ', the most likely one' : ', the second most likely, to add variety'}, adds it to the text and repeats the whole process from this new word.` });
        cur = pick.w;
      }
      fr.push({ out: out.slice(), end: true, say: `Finished text: <b>${out.join(' ')}</b>. Every word was chosen only from what came before it. This is exactly how a large language model writes, one piece at a time, except that it looks at the whole text so far, not just the last word.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      D.text(z.g, 'Text written so far', 16, 24, { s: 12, b: true, c: c.ink2 });
      const y = pills(z, f.out.map((w, i) => ({ t: w, col: i === f.out.length - 1 && f.pick ? c.green : c.cv })), 16, 34, z.W - 32, { s: 14 });
      if (f.list) {
        D.text(z.g, `What usually came after “${f.cur}”`, 16, y + 22, { s: 12, b: true, c: c.ink2 });
        probs(z, f.list.slice(0, 6).map(t => ({ label: t.w, p: t.p, on: t.w === f.pick })), 16, y + 32, z.W - 32, 26, { max: 1 });
      }
      if (f.stuck) { banner(z, z.H - 44, `No data after “${f.stuck}”: the tiny model is stuck`, false); face(z, z.W - 40, z.H - 66, 13, 'sad'); }
      if (f.end) { banner(z, z.H - 44, 'Done: every word came from counting what usually follows', true); face(z, z.W - 40, z.H - 66, 13, 'happy'); }
    }
  });
})();

/* =====================================================================================================
   Foundations 1.2  Byte pair encoding: learn merges from your text, one merge per step
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { pills, probs } = GAZ;
  const { banner, face } = CYP;
  function pairs(seqs) {
    const n = new Map();
    seqs.forEach(({ s, f }) => { for (let i = 0; i + 1 < s.length; i++) { const k = s[i] + '\u0001' + s[i + 1]; n.set(k, (n.get(k) || 0) + f); } });
    return [...n.entries()].map(([k, v]) => ({ a: k.split('\u0001')[0], b: k.split('\u0001')[1], n: v })).sort((x, y) => y.n - x.n || (x.a + x.b < y.a + y.b ? -1 : 1));
  }
  trace('gabpe', {
    title: 'Byte pair encoding: how a tokenizer learns its pieces',
    sub: 'Type some text. Every word starts as single letters (the _ mark shows where a word starts). Each step finds the pair of neighbours that appears most often and glues it into one new token. After a few merges, common words become one token and rare words stay in pieces.',
    W: 660, H: 380,
    params: [
      { k: 'text', label: 'Training text', type: 'area', v: 'low lower lowest newer newest new new low' },
      { k: 'm', label: 'Merges to learn', min: 1, max: 10, v: 6 }
    ],
    tips: [
      { t: 'Play it as it is. Watch “_l o” become “_lo”, then “_low”, because low appears in many words.', play: true },
      { t: 'Type “banana bandana” and play. The pair “a n” wins first because it appears four times.', set: { text: 'banana bandana' }, play: true },
      { t: 'Set merges to 1 and compare with 10. More merges means fewer, longer tokens and a bigger vocabulary.', set: { m: 1 }, play: true }
    ],
    frames(p) {
      const ws = String(p.text).toLowerCase().replace(/[^a-z ]/g, ' ').split(/\s+/).filter(Boolean);
      if (!ws.length) throw new Error('Please type a few words using the letters a to z.');
      if (ws.length > 40) throw new Error('Please use at most 40 words so every step fits.');
      const freq = new Map(); ws.forEach(w => freq.set(w, (freq.get(w) || 0) + 1));
      let seqs = [...freq.entries()].map(([w, f]) => ({ s: ['_' + w[0], ...w.slice(1).split('')], f }));
      const vocab = new Set(); seqs.forEach(q => q.s.forEach(t => vocab.add(t)));
      const count = () => seqs.reduce((a, q) => a + q.s.length * q.f, 0);
      const fr = [{ seqs: JSON.parse(JSON.stringify(seqs)), vocab: vocab.size, toks: count(), say: `Start: ${ws.length} words split into single letters gives <b>${count()} tokens</b> and a vocabulary of ${vocab.size} symbols. Real tokenizers start from the 256 possible bytes, so any text, in any language or with emojis, can always be written.` }];
      for (let k = 0; k < p.m; k++) {
        const ps = pairs(seqs);
        if (!ps.length || ps[0].n < 2) { fr.push({ seqs: JSON.parse(JSON.stringify(seqs)), vocab: vocab.size, toks: count(), say: 'No pair appears twice any more, so there is nothing worth merging. Training stops early.' }); break; }
        const best = ps[0], nt = best.a + best.b;
        fr.push({ seqs: JSON.parse(JSON.stringify(seqs)), vocab: vocab.size, toks: count(), top: ps.slice(0, 5), best, say: `Count every pair of neighbours. The winner is <b>${best.a} + ${best.b}</b>, seen ${best.n} times.` });
        seqs = seqs.map(q => { const s = []; for (let i = 0; i < q.s.length; i++) { if (i + 1 < q.s.length && q.s[i] === best.a && q.s[i + 1] === best.b) { s.push(nt); i++; } else s.push(q.s[i]); } return { s, f: q.f }; });
        vocab.add(nt);
        fr.push({ seqs: JSON.parse(JSON.stringify(seqs)), vocab: vocab.size, toks: count(), merged: nt, say: `Merge ${k + 1}: glue them into the new token <b>${nt}</b> everywhere. The text now needs <b>${count()} tokens</b>, and the vocabulary has ${vocab.size} entries. The tokenizer remembers this merge rule in order.` });
      }
      const last = fr[fr.length - 1];
      fr.push({ ...last, top: null, end: true, say: `Done. ${last.toks} tokens instead of ${fr[0].toks}. Frequent words became single tokens, rare words stay in pieces. GPT-2’s tokenizer learned about 50,000 merges this way, and newer models use vocabularies of 100,000 or more.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      D.text(z.g, `Tokens: ${f.toks}     Vocabulary: ${f.vocab}`, 16, 22, { s: 13, b: true, c: c.ink });
      let y = 34;
      f.seqs.slice(0, 8).forEach(q => {
        const items = q.s.map(t => ({ t, col: t === f.merged ? c.green : (t.length > 2 || (t.length === 2 && t[0] !== '_') ? c.purple : c.cv) }));
        if (q.f > 1) items.push({ t: '× ' + q.f, col: c.surf, c: c.ink2, stroke: c.line });
        y = pills(z, items, 16, y, f.top ? 380 : z.W - 32, { s: 12, mono: true, gap: 3 }) - 2;
      });
      if (f.seqs.length > 8) D.text(z.g, `and ${f.seqs.length - 8} more words`, 16, y + 10, { s: 11, c: c.ink2 });
      if (f.top) {
        D.text(z.g, 'Most common pairs', 420, 50, { s: 12, b: true, c: c.ink2 });
        probs(z, f.top.map(t => ({ label: t.a + ' + ' + t.b, p: t.n, on: t === f.best })), 410, 60, 236, 26, { fmt: v => v + '×', mono: true, lw: 100 });
      }
      if (f.end) { banner(z, z.H - 42, `From ${f.seqs.reduce((a, q) => a + q.f, 0)} words: ${f.toks} tokens`, true); face(z, z.W - 40, z.H - 64, 13, 'happy'); }
    }
  });
})();

/* =====================================================================================================
   Foundations 1.3  Embeddings: words as arrows, closeness as the angle between arrows (cosine similarity)
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { probs } = GAZ;
  const { banner, face } = CYP;
  trace('gaembed', {
    title: 'Embeddings: meaning as direction, closeness as cosine similarity',
    sub: 'Each word is an arrow (a vector) on a small two number map. Real models use hundreds or thousands of numbers, but the idea is the same. Pick a query word or type your own words as “name x y”. Each step compares the query with one word using the angle between their arrows.',
    W: 660, H: 400,
    params: [
      { k: 'words', label: 'Words and their two numbers', type: 'area', v: 'cat 0.9 0.3\ndog 0.85 0.4\npuppy 0.8 0.5\ncar 0.1 0.95\nbus 0.4 0.8\nbanana -0.6 0.5\napple -0.7 0.4' },
      { k: 'q', label: 'Query word', type: 'text', v: 'puppy' }
    ],
    tips: [
      { t: 'Play it as it is. dog and cat point almost the same way as puppy, so their cosine is close to 1.', play: true },
      { t: 'Set the query to car. Now bus wins and the animals drop.', set: { q: 'car' }, play: true },
      { t: 'Add a line “kitten 1.8 0.6”. It is twice as long as cat but points the same way, so its cosine with cat is still 1. Cosine ignores length.', set: { words: 'cat 0.9 0.3\nkitten 1.8 0.6\ndog 0.85 0.4\ncar 0.1 0.95\nbanana -0.6 0.5', q: 'cat' }, play: true }
    ],
    frames(p) {
      const W = String(p.words).split('\n').map(l => l.trim()).filter(Boolean).map(l => {
        const t = l.split(/[\s,]+/); const x = +t[1], y = +t[2];
        if (t.length < 3 || isNaN(x) || isNaN(y)) throw new Error('Each line needs a word and two numbers, for example cat 0.9 0.3');
        if (!x && !y) throw new Error('A word cannot be at 0 0, it has no direction.');
        return { w: t[0].toLowerCase(), x, y };
      });
      if (W.length > 10) throw new Error('Please use at most 10 words.');
      const q = W.find(v => v.w === String(p.q).trim().toLowerCase());
      if (!q) throw new Error('The query word must be one of the words in the list.');
      const len = v => Math.hypot(v.x, v.y);
      const fr = [{ W, q, done: [], say: `Every word is an arrow from the centre. Words used in similar ways point in similar directions. Our query is <b>${q.w}</b>, at (${q.x}, ${q.y}).` }];
      const done = [];
      W.filter(v => v !== q).forEach(v => {
        const dot = q.x * v.x + q.y * v.y, cos = dot / (len(q) * len(v));
        done.push({ ...v, cos });
        fr.push({ W, q, cur: v, done: done.slice(), say: `<b>${v.w}</b>: dot product = ${q.x}&times;${v.x} + ${q.y}&times;${v.y} = ${dot.toFixed(3)}. Divide by both lengths (${len(q).toFixed(2)} and ${len(v).toFixed(2)}): cosine = <b>${cos.toFixed(3)}</b>. ${cos > 0.9 ? 'Almost the same direction, very similar.' : cos > 0.5 ? 'Somewhat similar.' : cos > 0 ? 'Not very similar.' : 'Pointing away, unrelated or opposite.'}` });
      });
      const best = done.slice().sort((a, b) => b.cos - a.cos);
      fr.push({ W, q, done, best: best[0], end: true, say: `Ranked by cosine, the nearest word to <b>${q.w}</b> is <b>${best[0].w}</b> (${best[0].cos.toFixed(3)}). Semantic search does exactly this with thousands of documents: embed the question, then return the documents whose arrows point the same way.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, cx = 170, cy = 200, R = 140;
      const m = Math.max(1, ...f.W.map(v => Math.max(Math.abs(v.x), Math.abs(v.y))));
      D.line(z.g, cx - R - 10, cy, cx + R + 10, cy, c.line, 1); D.line(z.g, cx, cy - R - 10, cx, cy + R + 10, c.line, 1);
      f.W.forEach(v => {
        const x = cx + v.x / m * R, y = cy - v.y / m * R;
        const isq = v === f.q, iscur = f.cur && v.w === f.cur.w, isbest = f.best && v.w === f.best.w;
        D.arrow(z.g, cx, cy, x, y, isq ? c.orange : isbest ? c.green : iscur ? c.accent : c.ink2, isq || iscur || isbest ? 2.6 : 1.3, 8);
        D.text(z.g, v.w, x + (v.x >= 0 ? 6 : -6), y - 6, { a: v.x >= 0 ? 'left' : 'right', s: 12, b: isq || iscur || isbest, c: isq ? c.orange : c.ink });
      });
      if (f.done.length) {
        D.text(z.g, `Cosine similarity with “${f.q.w}”`, 360, 40, { s: 12, b: true, c: c.ink2 });
        const items = f.done.slice().sort((a, b) => b.cos - a.cos).map(v => ({ label: v.w, p: Math.max(0.001, (v.cos + 1) / 2), on: f.best && v.w === f.best.w, cos: v.cos, col: v.cos < 0 ? c.red : undefined }));
        probs(z, items, 340, 52, 300, 28, { max: 1, fmt: (_, i) => '', lw: 80 });
        items.forEach((it, i) => D.text(z.g, it.cos.toFixed(2), 640, 52 + i * 28 + 18, { a: 'right', s: 12, b: true, c: c.ink }));
      }
      if (f.end) { banner(z, z.H - 40, `Nearest to “${f.q.w}”: ${f.best.w}`, true); face(z, z.W - 40, z.H - 62, 13, 'happy'); }
    }
  });
})();

/* =====================================================================================================
   Foundations 2.1  Causal self attention: each token looks back at the earlier tokens and mixes them
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { softmax } = GAZ;
  const { banner, face } = CYP;
  /* small made up key and query vectors so that the weights look sensible for simple sentences */
  const LEX = { the: [0, 0, 0.2], a: [0, 0, 0.2], cat: [1, 0.2, 0], dog: [1, 0.3, 0], animal: [1, 0.25, 0], it: [0.9, 0.2, 0.1], she: [0.2, 1, 0], he: [0.2, 1, 0], girl: [0.2, 1, 0], boy: [0.2, 1, 0], was: [0.1, 0.1, 0.6], sat: [0.3, 0.1, 0.7], tired: [0.5, 0.2, 0.6], because: [0, 0, 0.4], street: [0.1, 0, 0.3], didnt: [0.2, 0.1, 0.5], cross: [0.3, 0.1, 0.6], her: [0.2, 0.9, 0], ball: [0.6, 0, 0.2], threw: [0.3, 0.3, 0.6] };
  const vec = w => LEX[w] || [((w.charCodeAt(0) * 7) % 10) / 20, ((w.length * 3) % 10) / 20, 0.3];
  trace('gaattn', {
    title: 'Causal self attention: who looks at whom',
    sub: 'Type a short sentence. Each step fills one row of the attention table: the token on that row compares itself with every earlier token (and itself), turns the scores into weights that add up to 1 with softmax, and mixes their vectors. Tokens never look ahead, which is what makes the model able to write left to right.',
    W: 660, H: 460,
    params: [
      { k: 's', label: 'Sentence (up to 10 words)', type: 'text', v: 'the animal didnt cross the street because it was tired' },
      { k: 'sharp', label: 'Sharpness (bigger means more focused weights)', min: 1, max: 8, v: 4 }
    ],
    tips: [
      { t: 'Play it. On the row for “it”, most weight goes to “animal”, which is how the model links a pronoun to its noun.', play: true },
      { t: 'Set sharpness to 1. Weights spread out evenly. At 8 they focus on one token. Real models divide scores by the square root of the vector size to keep them in a good range.', set: { sharp: 1 }, play: true },
      { t: 'Type “the girl threw her ball” and look at the row for “her”.', set: { s: 'the girl threw her ball' }, play: true }
    ],
    frames(p) {
      let ws = String(p.s).toLowerCase().replace(/[^a-z ]/g, '').split(/\s+/).filter(Boolean);
      if (ws.length < 2) throw new Error('Please type at least two words.');
      if (ws.length > 10) throw new Error('Please type at most 10 words.');
      const V = ws.map(vec), n = ws.length, Wt = [];
      const fr = [{ ws, Wt: [], say: `The sentence becomes ${n} tokens, each with its own vector. Attention builds an ${n} by ${n} table. Row i says how much token i looks at each token j. Grey cells above the diagonal are masked: a token may not look at the future.` }];
      for (let i = 0; i < n; i++) {
        const sc = []; for (let j = 0; j <= i; j++) sc.push(V[i].reduce((a, v, k) => a + v * V[j][k], 0) * p.sharp);
        const w = softmax(sc);
        Wt.push(w);
        const top = w.indexOf(Math.max(...w));
        fr.push({ ws, Wt: Wt.map(r => r.slice()), row: i, say: `Row ${i + 1}, <b>${ws[i]}</b>: compare its query with the keys of ${i + 1} token${i ? 's' : ''}, softmax the scores, and the biggest weight goes to <b>${ws[top]}</b> (${Math.round(w[top] * 100)}%). Its new vector is the weighted mix of those tokens’ values.` });
      }
      fr.push({ ws, Wt, end: true, say: 'Every row adds up to 1, and everything above the diagonal stays empty. A real model does this in dozens of heads at once, each learning a different kind of link, and repeats it in every layer.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, n = f.ws.length, cell = Math.min(40, (z.W - 150) / n, (z.H - 160) / n), x0 = 120, y0 = 30;
      f.ws.forEach((w, j) => {
        z.g.save(); z.g.translate(x0 + j * cell + cell / 2 + 4, y0 + n * cell + 8); z.g.rotate(Math.PI / 4);
        D.text(z.g, w, 0, 0, { s: 11, c: c.ink2 }); z.g.restore();
        D.text(z.g, w, x0 - 8, y0 + j * cell + cell / 2 + 4, { a: 'right', s: 12, b: f.row === j, c: f.row === j ? c.accent : c.ink });
      });
      for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
        const x = x0 + j * cell, y = y0 + i * cell;
        if (j > i) { MLZ.rr(z.g, x + 1, y + 1, cell - 2, cell - 2, 3, { fill: c.line }); continue; }
        const w = f.Wt[i] ? f.Wt[i][j] : null;
        MLZ.rr(z.g, x + 1, y + 1, cell - 2, cell - 2, 3, { fill: w == null ? c.surf : `rgba(124,58,237,${0.08 + 0.92 * w})`, stroke: i === f.row ? c.accent : c.line, w: i === f.row ? 2 : 1 });
        if (w != null && cell >= 30) D.text(z.g, Math.round(w * 100) + '', x + cell / 2, y + cell / 2 + 4, { a: 'center', s: 10.5, b: true, c: w > 0.5 ? '#fff' : c.ink });
      }
      if (f.end) { banner(z, z.H - 38, 'Each row sums to 1, nobody looks ahead', true); face(z, z.W - 40, z.H - 60, 13, 'happy'); }
    }
  });
})();

/* =====================================================================================================
   Foundations 2.2  A compute budget: split it between model size and training tokens (Chinchilla fit)
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, face } = CYP;
  /* the Chinchilla loss fit as re-estimated by Besiroglu et al. (Epoch AI, 2024): L(N, D) = E + A / N^alpha + B / D^beta */
  const E = 1.8172, A = 482.01, B = 2085.43, al = 0.3478, be = 0.3658;
  const L = (N, Dt) => E + A / N ** al + B / Dt ** be;
  const big = v => v >= 1e12 ? (v / 1e12).toFixed(2) + ' T' : v >= 1e9 ? (v / 1e9).toFixed(1) + ' B' : (v / 1e6).toFixed(0) + ' M';
  trace('gascale', {
    title: 'One compute budget, many ways to spend it',
    sub: 'Training compute is roughly C = 6 × N × D floating point operations, for N parameters and D training tokens. Pick a budget. Each step tries a different model size N, gives the rest of the budget to data, and predicts the final loss with the Chinchilla scaling law (as re-fitted by Epoch AI in 2024). Lower loss is better.',
    W: 660, H: 400,
    params: [
      { k: 'c', label: 'Compute budget, 10 to the power of', min: 20, max: 25, step: 0.5, v: 23.5 },
      { k: 'pts', label: 'Model sizes to try', min: 5, max: 9, v: 7 }
    ],
    tips: [
      { t: 'Play it. The lowest loss is not the biggest model. The best size balances parameters and tokens.', play: true },
      { t: 'Raise the budget to 10^25. The best model grows, and so does the best amount of data, at about 20 tokens per parameter.', set: { c: 25 }, play: true },
      { t: 'Lower the budget to 10^21. Small budgets favour small models trained on enough data.', set: { c: 21 }, play: true }
    ],
    frames(p) {
      const C = 10 ** p.c, n = p.pts;
      const Nopt = Math.sqrt(C / 120);
      const Ns = []; for (let i = 0; i < n; i++) Ns.push(Nopt * 10 ** ((i - (n - 1) / 2) * 0.3));
      const tries = [];
      const fr = [{ C, tries: [], say: `Budget: <b>10^${p.c}</b> operations. With C = 6ND, every choice of model size N fixes how many tokens D we can afford: D = C / (6N).` }];
      Ns.forEach(N => {
        const Dt = C / (6 * N), loss = L(N, Dt);
        tries.push({ N, Dt, loss });
        fr.push({ C, tries: tries.slice(), cur: tries.length - 1, say: `Try N = <b>${big(N)}</b> parameters. That leaves D = ${big(Dt)} tokens, ${(Dt / N).toFixed(0)} tokens per parameter. Predicted loss: <b>${loss.toFixed(3)}</b>.` });
      });
      const best = tries.reduce((a, b) => b.loss < a.loss ? b : a);
      fr.push({ C, tries, best, end: true, say: `Best of these: N = <b>${big(best.N)}</b> with D = ${big(best.Dt)} tokens, about ${(best.Dt / best.N).toFixed(0)} tokens per parameter. The Chinchilla paper (2022) found compute optimal training uses roughly 20 tokens per parameter. Many recent models train on far more tokens than that, because a smaller model is cheaper to run afterwards.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      if (!f.tries.length) { D.text(z.g, `Budget C = ${f.C.toExponential(1)} FLOPs`, 20, 40, { s: 15, b: true, c: c.ink }); return; }
      const P = MLZ.plot(z, [16, 16, z.W - 32, z.H - 90], [Math.log10(f.tries[0].N) - 0.3, Math.log10(f.tries[f.tries.length - 1].N) + 0.3 + (f.tries.length < 2 ? 1 : 0)], [Math.min(...f.tries.map(t => t.loss)) - 0.05, Math.max(...f.tries.map(t => t.loss)) + 0.08], { grid: false, yl: 'predicted loss (lower is better)' });
      f.tries.forEach((t, i) => {
        const x = P.X(Math.log10(t.N)), y = P.Y(t.loss);
        if (i) D.line(z.g, P.X(Math.log10(f.tries[i - 1].N)), P.Y(f.tries[i - 1].loss), x, y, c.ink2, 1.5);
        const on = f.best === t, cur = f.cur === i;
        D.circle(z.g, x, y, on ? 8 : 6, { fill: on ? c.green : cur ? c.orange : c.cv });
        D.text(z.g, big(t.N), x, P.y0 + P.h - 6, { a: 'center', s: 11, c: c.ink2 });
        if (on || cur) D.text(z.g, t.loss.toFixed(3), x, y - 12, { a: 'center', s: 12, b: true, c: c.ink });
      });
      D.text(z.g, 'model size (parameters, log scale)', z.W / 2, z.H - 62, { a: 'center', s: 11, c: c.ink2 });
      if (f.end) { banner(z, z.H - 42, `Best: ${big(f.best.N)} parameters on ${big(f.best.Dt)} tokens`, true); face(z, z.W - 40, z.H - 64, 13, 'happy'); }
    }
  });
})();

/* =====================================================================================================
   Foundations 2.3  Sampling: logits, temperature, top k and top p, then one random draw
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { probs, softmax } = GAZ;
  const { banner, face } = CYP;
  trace('gasample', {
    title: 'From scores to one next token: temperature, top k and top p',
    sub: 'The model gives every candidate next token a raw score (a logit). Type candidates and scores, then choose the settings. Each step applies one stage: temperature, softmax, top k, top p, renormalise, and finally a random draw with a fixed seed so you can repeat it.',
    W: 660, H: 400,
    params: [
      { k: 'cands', label: 'Candidates and logits', type: 'area', v: 'mat 4.0\nrug 3.2\nsofa 2.5\nfloor 2.2\nmoon 0.5\nbanana -1.0' },
      { k: 't', label: 'Temperature', min: 0, max: 2, step: 0.1, v: 1 },
      { k: 'k', label: 'Top k (0 means off)', min: 0, max: 6, v: 0 },
      { k: 'p', label: 'Top p', min: 0.1, max: 1, step: 0.05, v: 0.9 },
      { k: 'seed', label: 'Random seed', min: 1, max: 20, v: 7 }
    ],
    tips: [
      { t: 'Play it. Top p of 0.9 drops the unlikely tail (moon, banana) before the draw.', play: true },
      { t: 'Set temperature to 0. Only the top token survives: this is greedy decoding, the same answer every time.', set: { t: 0 }, play: true },
      { t: 'Set temperature to 2 and top p to 1. The chances flatten and even banana could be picked.', set: { t: 2, p: 1 }, play: true },
      { t: 'Set top k to 2. Only mat and rug may be drawn, whatever their chances.', set: { k: 2, p: 1 }, play: true }
    ],
    frames(p) {
      const C = String(p.cands).split('\n').map(l => l.trim()).filter(Boolean).map(l => { const t = l.split(/[\s,]+/); const v = +t[t.length - 1]; if (t.length < 2 || isNaN(v)) throw new Error('Each line needs a token and a number, for example mat 4.0'); return { w: t.slice(0, -1).join(' '), l: v }; });
      if (C.length < 2 || C.length > 8) throw new Error('Please give between 2 and 8 candidates.');
      C.sort((a, b) => b.l - a.l);
      const fr = [{ C, stage: 'logits', items: C.map(c => ({ label: c.w, p: Math.max(0.01, c.l - Math.min(...C.map(x => x.l)) + 0.5), raw: c.l })), say: 'The raw scores (logits) for each candidate. They can be any numbers, even negative. Higher means the model likes it more.' }];
      let pr;
      if (p.t === 0) {
        pr = C.map((c, i) => i === 0 ? 1 : 0);
        fr.push({ C, stage: 'temp', items: C.map((c, i) => ({ label: c.w, p: pr[i] })), say: 'Temperature 0 means greedy: all the chance goes to the highest score. No randomness at all.' });
      } else {
        pr = softmax(C.map(c => c.l), p.t);
        fr.push({ C, stage: 'temp', items: C.map((c, i) => ({ label: c.w, p: pr[i] })), say: `Divide every logit by the temperature ${p.t} and apply softmax, so the chances are positive and add up to 1. ${p.t < 1 ? 'Below 1 sharpens: the leader gets even more.' : p.t > 1 ? 'Above 1 flattens: unlikely tokens get more chance.' : 'At 1 the model’s own chances are kept.'}` });
      }
      let keep = C.map(() => true);
      if (p.k > 0) {
        keep = C.map((c, i) => i < p.k);
        fr.push({ C, stage: 'k', items: C.map((c, i) => ({ label: c.w, p: pr[i], dim: !keep[i] })), say: `Top k = ${p.k}: keep only the ${p.k} most likely tokens and drop the rest.` });
      }
      let cum = 0;
      const keep2 = C.map((c, i) => { if (!keep[i]) return false; const inside = cum < p.p - 1e-9; cum += pr[i]; return inside; });
      fr.push({ C, stage: 'p', items: C.map((c, i) => ({ label: c.w, p: pr[i], dim: !keep2[i] })), say: `Top p = ${p.p}: walk down the list adding up chances, and keep tokens until the total reaches ${p.p}. ${keep2.filter(Boolean).length} token${keep2.filter(Boolean).length > 1 ? 's' : ''} survive.` });
      const tot = pr.reduce((a, v, i) => a + (keep2[i] ? v : 0), 0);
      const fin = pr.map((v, i) => keep2[i] ? v / tot : 0);
      fr.push({ C, stage: 'norm', items: C.map((c, i) => ({ label: c.w, p: fin[i], dim: !keep2[i] })), say: 'Renormalise: share the chance of the survivors so it adds up to 1 again.' });
      const R = MLZ.rng(p.seed * 9973 + 17); R(); R(); const r = R(); let acc = 0, pick = 0;
      for (let i = 0; i < fin.length; i++) { acc += fin[i]; if (r < acc) { pick = i; break; } }
      fr.push({ C, stage: 'draw', items: C.map((c, i) => ({ label: c.w, p: fin[i], dim: !keep2[i], on: i === pick })), pick: C[pick].w, r, end: true, say: `Draw a random number with seed ${p.seed}: ${r.toFixed(3)}. Walking the running total, it lands on <b>${C[pick].w}</b>. That token is added to the text and the whole process runs again for the next one.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, names = { logits: 'Raw logits', temp: 'After temperature and softmax', k: 'After top k', p: 'After top p', norm: 'Renormalised', draw: 'Random draw' };
      D.text(z.g, names[f.stage], 16, 24, { s: 14, b: true, c: c.ink });
      if (f.stage === 'logits') probs(z, f.items, 16, 40, z.W - 32, 34, { fmt: (v) => '', lw: 120 }), f.items.forEach((it, i) => D.text(z.g, it.raw.toFixed(1), z.W - 30, 40 + i * 34 + 21, { a: 'right', s: 12, b: true, c: c.ink }));
      else probs(z, f.items, 16, 40, z.W - 32, 34, { max: 1, lw: 120 });
      if (f.end) { banner(z, z.H - 42, `Next token: ${f.pick}`, true); face(z, z.W - 40, z.H - 64, 13, 'happy'); }
    }
  });
})();
