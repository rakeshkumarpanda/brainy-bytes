/* ===== Forward Deployed Engineer, section 6: Hand over and grow, chapters 6.5 to 6.7 (the FDE career, FDE
   interviews and the capstone engagement). Animations built with CW.trace (assets/clearwhy.js) and the FDZ helpers
   (assets/fdwidgets.js). Chapters 6.1 to 6.4 keep their animations in assets/fdw-grow.js. ===== */

/* =====================================================================================================
   6.5  The skill radar: rate eight FDE skills, lay a target profile over them and map the gaps to chapters
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const SK = [['code', 'Code'], ['data', 'Data'], ['cloud', 'Cloud'], ['ai', 'AI apps'], ['evals', 'Evals'], ['disc', 'Discovery'], ['writing', 'Writing'], ['stake', 'Stakeholders']];
  // made up course example ratings, not measured from real people
  const BG = {
    swe: ['Product software engineer', [5, 3, 4, 2, 1, 1, 2, 1]],
    se: ['Sales or solutions engineer', [2, 2, 2, 3, 1, 4, 4, 5]],
    con: ['Consultant', [1, 2, 1, 2, 1, 5, 5, 5]],
    ds: ['Data scientist', [3, 5, 3, 4, 4, 2, 3, 2]],
    grad: ['New graduate', [3, 2, 2, 3, 2, 1, 2, 1]]
  };
  // made up course example targets, loosely shaped by the skills job posts name most
  const TG = {
    lab: ['FDE at an AI lab', [4, 3, 3, 5, 5, 4, 4, 4]],
    plat: ['FDE at a data platform', [4, 5, 4, 4, 3, 3, 3, 3]],
    start: ['FDE at an agent startup', [5, 3, 3, 5, 4, 4, 3, 4]]
  };
  const CH = {
    code: ['fd-proto', 'Prototype on customer data'], data: ['fd-sysmap', 'Map systems and data'], cloud: ['fd-containers', 'Containers and Kubernetes'],
    ai: ['fd-llmapp', 'LLM apps in a company'], evals: ['fd-evals', 'Evals the customer signs'], disc: ['fd-discover', 'Discovery and shadowing'],
    writing: ['fd-writing', 'Writing that keeps people together'], stake: ['fd-stakehold', 'The people around a deployment']
  };
  const params = [
    { k: 'bg', label: 'Your background', type: 'select', v: 'swe', opts: Object.entries(BG).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own ratings (use the sliders)']]) },
    { k: 'tg', label: 'Target role', type: 'select', v: 'lab', opts: Object.entries(TG).map(([k, t]) => [k, t[0]]) }
  ].concat(SK.map(([k, n], i) => ({ k, label: n + ' (0 to 5)', min: 0, max: 5, step: 1, v: BG.swe[1][i] })));
  function gaps(me, tg) {
    return SK.map(([k, n], i) => ({ k, n, i, gap: tg[i] - me[i] })).filter(g => g.gap > 0).sort((a, b) => b.gap - a.gap || a.i - b.i);
  }
  CW.trace('fdcareerradar', {
    title: 'Your FDE skill radar',
    sub: 'Pick a background or rate yourself on eight skills, then pick a target role. The trace draws your shape, lays the target over it, measures each gap and names the three chapters to read next.',
    ask: 'You are a strong backend engineer and want an FDE job at an AI lab. Which three things should you learn first?',
    rule: 'GAP = TARGET \u2212 YOU \u2192 READ THE BIGGEST GAPS FIRST',
    take: f => f[f.length - 1].g.length ? `Close the biggest gaps first: ${f[f.length - 1].g.slice(0, 3).map(g => g.n.toLowerCase()).join(', ')}. Your strong skills are already your selling point.` : 'No gaps against this target. Prove it with a capstone and a portfolio of outcomes.',
    W: 660, H: 400,
    params,
    change(z, k) {
      if (k === 'bg' && BG[z.p.bg]) { const o = {}; SK.forEach(([s], i) => { o[s] = BG[z.p.bg][1][i]; }); z.set(o); }
      else if (SK.some(s => s[0] === k) && z.p.bg !== 'mine') z.set({ bg: 'mine' });
    },
    tips: [
      { t: 'Play the product engineer against an AI lab target. Code is strong, evals and discovery are not.', set: { bg: 'swe', tg: 'lab', code: 5, data: 3, cloud: 4, ai: 2, evals: 1, disc: 1, writing: 2, stake: 1 }, play: true },
      { t: 'Try a consultant aiming at an agent startup. The gaps flip to the technical side.', set: { bg: 'con', tg: 'start', code: 1, data: 2, cloud: 1, ai: 2, evals: 1, disc: 5, writing: 5, stake: 5 }, play: true },
      { t: 'Try a data scientist aiming at a data platform. Only a few small gaps remain.', set: { bg: 'ds', tg: 'plat', code: 3, data: 5, cloud: 3, ai: 4, evals: 4, disc: 2, writing: 3, stake: 2 }, play: true }
    ],
    code: {
      python: `def gaps(me, target):
@l      out = []
@f      for skill in SKILLS:
@g          gap = target[skill] - me[skill]
@k          if gap > 0:
@a              out.append((gap, skill))
@s      return sorted(out, reverse=True)

@p  plan = [CHAPTERS[s][0] for _, s in gaps(me, TARGET)[:3]]`,
      typescript: `function gaps(me: Record<string, number>, target: Record<string, number>): [number, string][] {
@l   const out: [number, string][] = [];
@f   for (const skill of SKILLS) {
@g     const gap = target[skill] - me[skill];
@k     if (gap > 0) {
@a       out.push([gap, skill]);
    }
  }
@s   return out.sort((a, b) => b[0] - a[0]);
}
@p const plan = gaps(me, TARGET).slice(0, 3).map(([, s]) => CHAPTERS[s][0]);`
    },
    frames(p) {
      const me = SK.map(([k]) => Math.max(0, Math.min(5, Math.round(+p[k]))));
      if (me.some(v => !isFinite(v))) throw new Error('Each rating must be a number from 0 to 5.');
      const tg = TG[p.tg][1], g = gaps(me, tg);
      const who = BG[p.bg] ? BG[p.bg][0] : 'Your own ratings';
      const fr = [{ ph: 0, say: `<b>${FDZ.esc(who)}</b> aiming at <b>${TG[p.tg][0]}</b>. Eight spokes, one per skill, from 0 in the middle to 5 at the edge.` }];
      fr.push({ ph: 1, say: `Plot the first four skills: code ${me[0]}, data ${me[1]}, cloud ${me[2]}, AI apps ${me[3]}.`, calc: `you, code to AI apps: ${me.slice(0, 4).join(', ')}`, line: 'f' });
      fr.push({ ph: 2, say: `Plot the other four: evals ${me[4]}, discovery ${me[5]}, writing ${me[6]}, stakeholders ${me[7]}. The shape closes.`, calc: `you, evals to stakeholders: ${me.slice(4).join(', ')}`, line: 'f' });
      fr.push({ ph: 3, say: `Lay the target profile over it, the dashed shape. Where the dashed line sits outside yours there is a gap.`, calc: `target: ${tg.join(', ')}`, line: 'g' });
      fr.push({ ph: 4, say: g.length ? `Measure each gap as target minus you and keep only the positive ones: <b>${g.map(x => x.n + ' ' + x.gap).join(', ')}</b>.` : 'Every skill meets or beats the target, so there are no positive gaps.', calc: g.length ? g.map(x => `${x.n.toLowerCase()}: ${tg[x.i]} \u2212 ${me[x.i]} = ${x.gap}`) : 'no gaps', line: ['k', 'a', 's'] });
      fr.push({ ph: 5, say: g.length ? `Read the chapters for the three biggest gaps first: <b>${g.slice(0, 3).map(x => CH[x.k][1]).join(', ')}</b>.` : 'Go straight to the interview chapter and the capstone.', calc: `next: ${g.slice(0, 3).map(x => CH[x.k][0]).join(', ') || 'fd-interview, fd-capstone'}`, line: 'p' });
      fr.forEach(f => { f.me = me; f.tg = tg; f.g = g; });
      return fr;
    },
    paint(z, f) {
      const c = z.col, cx = 200, cy = 188, R = 108, n = SK.length;
      const pt = (i, v) => { const a = -Math.PI / 2 + i * 2 * Math.PI / n; return [cx + Math.cos(a) * R * v / 5, cy + Math.sin(a) * R * v / 5]; };
      for (let r = 1; r <= 5; r++) {
        z.g.save(); z.g.strokeStyle = c.line; z.g.lineWidth = 1; z.g.beginPath();
        for (let i = 0; i <= n; i++) { const [x, y] = pt(i % n, r); if (i) z.g.lineTo(x, y); else z.g.moveTo(x, y); }
        z.g.stroke(); z.g.restore();
      }
      SK.forEach(([k, name], i) => {
        const [x, y] = pt(i, 5); D.line(z.g, cx, cy, x, y, c.line, 1);
        const [lx, ly] = pt(i, 5.65);
        const gapNow = f.ph >= 4 && f.g.some(q => q.i === i);
        D.text(z.g, name, lx, ly + 4, { a: Math.abs(lx - cx) < 8 ? 'center' : lx < cx ? 'right' : 'left', s: 11.5, b: true, c: gapNow ? c.red : c.ink2 });
      });
      const shape = (vals, upto, colr, dash, fill) => {
        z.g.save(); z.g.strokeStyle = colr; z.g.lineWidth = 2.4; if (dash) z.g.setLineDash(dash);
        z.g.beginPath();
        for (let i = 0; i < upto; i++) { const [x, y] = pt(i, vals[i]); if (i) z.g.lineTo(x, y); else z.g.moveTo(x, y); }
        if (upto === n) { z.g.closePath(); if (fill) { z.g.fillStyle = fill; z.g.fill(); } }
        z.g.stroke(); z.g.restore();
        for (let i = 0; i < upto; i++) { const [x, y] = pt(i, vals[i]); z.g.save(); z.g.fillStyle = colr; z.g.beginPath(); z.g.arc(x, y, 4, 0, Math.PI * 2); z.g.fill(); z.g.restore(); }
      };
      if (f.ph >= 1) shape(f.me, f.ph >= 2 ? n : 4, FDZ.col(z, 'accent'), null, f.ph >= 2 ? FDZ.tint(z, 'accent', 0.2) : null);
      if (f.ph >= 3) shape(f.tg, n, FDZ.col(z, 'orange'), [6, 4]);
      const bx = 372, bw = z.W - bx - 14;
      FDZ.node(z, bx, 14, bw, 54, 'Target: ' + TG[z.p.tg][0], BG[z.p.bg] ? 'From: ' + BG[z.p.bg][0] : 'From: your own ratings', { on: true, col: 'accent' });
      if (f.ph >= 1) {
        D.line(z.g, bx + 4, 86, bx + 30, 86, FDZ.col(z, 'accent'), 2.4);
        D.text(z.g, 'you', bx + 36, 90, { s: 11.5, b: true, c: c.ink });
      }
      if (f.ph >= 3) {
        D.line(z.g, bx + 90, 86, bx + 116, 86, FDZ.col(z, 'orange'), 2.4, [6, 4]);
        D.text(z.g, 'target', bx + 122, 90, { s: 11.5, b: true, c: c.ink });
      }
      if (f.ph >= 4) {
        D.text(z.g, 'Gaps (target minus you)', bx, 116, { s: 12, b: true, c: c.ink2 });
        if (!f.g.length) D.text(z.g, 'none', bx, 138, { s: 12, b: true, c: FDZ.col(z, 'green') });
        f.g.slice(0, 5).forEach((q, j) => FDZ.meter(z, bx, 124 + j * 22, bw, q.n, q.gap, 5, { lw: 96, col: j < 3 ? 'red' : 'orange' }));
      }
      if (f.ph >= 5) {
        const top = f.g.slice(0, 3);
        FDZ.node(z, bx, 240, bw, 104, 'Read next', '', { on: true, col: 'green' });
        const lines = top.length ? top.map((q, j) => `${j + 1}. ${CH[q.k][1]}`) : ['FDE interviews, then the capstone'];
        lines.forEach((t, j) => D.text(z.g, t, bx + 10, 280 + j * 22, { s: MLZ.fit(z.g, t, bw - 20, 12.5, { b: true }), b: true, c: c.ink }));
        FDZ.banner(z, top.length ? `${f.g.length} gap${f.g.length > 1 ? 's' : ''}, biggest: ${top[0].n}` : 'No gaps against this target', !top.length);
      }
    }
  });
})();

/* =====================================================================================================
   6.5  Real FDE or relabelled? Read a job post for the signals of real FDE work and of a sales role
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const POSTS = {
    real: 'Forward deployed engineer. Write production code on the customer\u2019s infrastructure and deploy agents end to end. Own the outcome with the customer and feed what you learn to the product team. 25 to 50 percent travel.',
    sales: 'Forward deployed engineer. Partner with account executives to win the deal. Carry a quarterly quota, build pipeline and run demos. Commission paid on closed revenue. Travel as needed.',
    vague: 'Forward deployed engineer. Work with our customers on exciting AI projects. Strong communication skills. Deploy our tools.'
  };
  const SIG = [
    ['code', 'Production code', ['production code', 'write code', 'ship code', 'deploy'], true],
    ['own', 'Owns the outcome', ['own the outcome', 'outcome', 'end to end', 'end-to-end'], true],
    ['feed', 'Feeds the product', ['product team', 'roadmap', 'feedback', 'feed what'], true],
    ['quota', 'Quota or commission', ['quota', 'commission', 'win the deal', 'pipeline', 'upsell'], false]
  ];
  CW.trace('fdcareercheck', {
    title: 'Real FDE role or a relabelled one?',
    sub: 'Paste a job post or pick one. Each Step checks one signal: production code, outcome ownership, a path to product, a quota, and the travel figure. The last Step gives a verdict and the questions to ask.',
    ask: 'Two posts both say forward deployed engineer and both pay well. Which one will have you writing production code, and which one will have you chasing a sales quota?',
    rule: 'A QUOTA OUTWEIGHS EVERY NICE WORD \u2192 THEN COUNT REAL SIGNALS',
    take: f => ({ real: 'Real FDE signals and no quota. Still ask the team questions, the post is only the start.', sales: 'A quota or commission means a sales job under an FDE title. Ask before you accept, or walk away.', unclear: 'Too few signals to tell. Ask how much production code FDEs shipped last quarter and whether there is a quota.' })[f[f.length - 1].v],
    W: 660, H: 420,
    params: [
      { k: 'pick', label: 'Example post', type: 'select', v: 'real', opts: [['real', 'A real FDE post'], ['sales', 'A sales post with an FDE title'], ['vague', 'A vague post'], ['mine', 'My own post (paste it)']] },
      { k: 'post', label: 'The job post', type: 'area', v: POSTS.real }
    ],
    change(z, k) {
      if (k === 'pick' && POSTS[z.p.pick]) z.set({ post: POSTS[z.p.pick] });
      else if (k === 'post' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the real post. Code, ownership and product feedback are all there.', set: { pick: 'real', post: POSTS.real }, play: true },
      { t: 'Try the sales post. The quota decides the verdict on its own.', set: { pick: 'sales', post: POSTS.sales }, play: true },
      { t: 'Try the vague post. One weak signal is not enough to judge.', set: { pick: 'vague', post: POSTS.vague }, play: true }
    ],
    code: {
      python: `def label_post(post):
@t      text = post.lower()
@r      real = [w for w in REAL if w in text]
@s      sales = [w for w in SALES if w in text]
@v      travel = re.search(r"(\\d+)[^.]*percent travel", text)
@q      if sales:
@q2         return "relabelled sales role"
@c      if len(real) >= 2:
@c2         return "real FDE role"
@u      return "unclear, ask in the interview"`,
      typescript: `function labelPost(post: string): string {
@t   const text = post.toLowerCase();
@r   const real = REAL.filter((w) => text.includes(w));
@s   const sales = SALES.filter((w) => text.includes(w));
@v   const travel = /(\\d+)[^.]*percent travel/.exec(text);
@q   if (sales.length > 0) {
@q2     return "relabelled sales role";
  }
@c   if (real.length >= 2) {
@c2     return "real FDE role";
  }
@u   return "unclear, ask in the interview";
}`
    },
    frames(p) {
      const text = String(p.post || '').toLowerCase().replace(/\u2019/g, '\'');
      if (FDZ.words(text).length < 6) throw new Error('Paste a job post of at least a few sentences.');
      const hits = SIG.map(([k, n, ws, good]) => ({ k, n, good, found: ws.filter(w => text.includes(w)) }));
      const m = /(\d+)(\s*(?:to|-)\s*(\d+))?\s*(?:%|percent)\s*(?:travel|of the time)/.exec(text) || /travel[^.]*?(\d+)(\s*(?:to|-)\s*(\d+))?\s*(?:%|percent)/.exec(text);
      const travel = m ? (m[3] ? `${m[1]} to ${m[3]} percent` : `${m[1]} percent`) : '';
      const hi = m ? +(m[3] || m[1]) : 0;
      const realN = hits.filter(h => h.good && h.found.length).length, sales = hits[3].found.length > 0;
      const v = sales ? 'sales' : realN >= 2 ? 'real' : 'unclear';
      const fr = [{ ph: 0, say: 'Read the post once, all in lower case, and look for five signals.', line: 't' }];
      hits.forEach((h, i) => {
        const yes = h.found.length > 0;
        const say = h.good ? (yes ? `<b>${h.n}</b>: found <b>${FDZ.esc(h.found.join(', '))}</b>. A sign of real FDE work.` : `<b>${h.n}</b>: not found. Ask about it in the interview.`)
          : (yes ? `<b>${h.n}</b>: found <b>${FDZ.esc(h.found.join(', '))}</b>. This is how sales roles are paid.` : `<b>${h.n}</b>: none found. Good.`);
        fr.push({ ph: i + 1, say, calc: `${h.k}: ${yes ? '\u2713 ' + h.found[0] : '\u2717'}`, line: h.good ? 'r' : 's' });
      });
      fr.push({ ph: 5, say: travel ? `<b>Travel</b>: ${travel}. ${hi > 50 ? 'Above 50 percent is a heavy load, so ask for the cadence.' : 'Within the 20 to 50 percent range that many FDE posts state.'}` : '<b>Travel</b>: no figure stated. Ask for the expected cadence in writing.', calc: `travel: ${travel || 'not stated'}`, line: 'v' });
      fr.push({ ph: 6, v, say: v === 'sales' ? '<b>Verdict: a relabelled sales role.</b> A quota or commission decides it, whatever else the post says.' : v === 'real' ? `<b>Verdict: a real FDE role.</b> ${realN} of 3 real signals and no quota.` : `<b>Verdict: unclear.</b> Only ${realN} of 3 real signals. The post alone cannot tell you.`, calc: `real ${realN} of 3, quota ${sales ? 'yes' : 'no'} \u2192 ${v === 'sales' ? 'relabelled' : v === 'real' ? 'real FDE' : 'unclear'}`, line: v === 'sales' ? ['q', 'q2'] : v === 'real' ? ['c', 'c2'] : 'u' });
      fr.forEach(f => { f.hits = hits; f.travel = travel; f.hi = hi; f.v = v; });
      return fr;
    },
    paint(z, f) {
      const c = z.col, p = z.p;
      const post = String(p.post || '');
      FDZ.node(z, 16, 10, z.W - 32, 86, 'The job post', post.length > 230 ? post.slice(0, 227) + '...' : post, { on: true, col: 'accent', s: 11 });
      const rows = f.hits.map(h => [h.n, h.good, h.found]).concat([['Travel figure', null, f.travel ? [f.travel] : []]]);
      rows.forEach(([n, good, found], i) => {
        const y = 104 + i * 44, x = 16, w = z.W - 32;
        if (f.ph < i + 1) { FDZ.node(z, x, y, w, 38, (i + 1) + '. ' + n, '', { dim: true, dash: [5, 4] }); return; }
        const yes = found.length > 0;
        const colr = good === null ? (yes ? (f.hi > 50 ? 'orange' : 'green') : 'orange') : good ? (yes ? 'green' : 'orange') : (yes ? 'red' : 'green');
        MLZ.rr(z.g, x, y, w, 38, 8, { fill: FDZ.tint(z, colr, 0.18), stroke: f.ph === i + 1 ? FDZ.col(z, colr) : c.line, w: f.ph === i + 1 ? 2.4 : 1 });
        D.text(z.g, (i + 1) + '. ' + n, x + 10, y + 24, { s: 12.5, b: true, c: c.ink });
        const msg = yes ? found.join(', ') : good === null ? 'not stated, ask' : good ? 'not found, ask' : 'none found';
        const mx = x + 200, mw = w - 210;
        D.text(z.g, msg, mx, y + 24, { s: MLZ.fit(z.g, msg, mw, 12), c: c.ink2 });
      });
      if (f.ph >= 6) {
        const name = { real: 'Real FDE role', sales: 'Relabelled sales role', unclear: 'Unclear, ask the team' }[f.v];
        FDZ.banner(z, 'Verdict: ' + name, f.v === 'real' ? true : f.v === 'sales' ? false : undefined);
      }
    }
  });
})();

/* =====================================================================================================
   6.6  A mock decomposition round: six stages, an interviewer push at each one, your answer scored 0 to 2
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const PROMPTS = {
    traffic: 'Design a system to improve traffic in New York City',
    beds: 'Help a made up hospital free up beds faster',
    claims: 'Cut the claims backlog at a made up insurer'
  };
  const ST = [
    ['clarify', 'Clarify', 5, 'Where would you like to start?', {
      strong: ['Restate the goal, ask who it serves and what better means', 2, 'You found the user and the meaning of better before splitting anything.'],
      weak: ['Ask which programming language to use', 1, 'A real question, but about the build, not the problem.'],
      skip: ['Start listing features straight away', 0, 'Features before the goal means you may solve the wrong problem.'] }],
    ['metrics', 'Metrics', 5, 'How will you know it worked?', {
      strong: ['One main metric with a baseline, plus two guard metrics', 2, 'A number you can measure, and guards so you do not win one metric by breaking another.'],
      weak: ['User satisfaction will go up', 1, 'Too vague to measure next month.'],
      skip: ['We will see once it is built', 0, 'Without a metric nobody can say if it worked.'] }],
    ['inputs', 'Inputs', 8, 'What do you need to start?', {
      strong: ['The data sources, their owners and how fresh they are', 2, 'Data and owners are where real projects stall, so naming them early is the FDE habit.'],
      weak: ['A big cloud budget', 1, 'Money helps, but it is not the input that blocks you.'],
      skip: ['Nothing, we will figure it out', 0, 'An interviewer hears: this person has not been blocked by data access yet.'] }],
    ['subs', 'Subproblems', 15, 'That is a lot. Where do you focus?', {
      strong: ['Split into parts that do not overlap and pick the one with most impact', 2, 'A clean split and a clear first choice, with a reason.'],
      weak: ['Build every part at once', 1, 'No focus, so nothing ships soon.'],
      skip: ['Jump to the machine learning model', 0, 'The model is one leaf, and often not the first one.'] }],
    ['skel', 'Walking skeleton', 15, 'What would you ship first?', {
      strong: ['The smallest end to end path for one user, and how to test it', 2, 'A thin working path proves the design and finds the hard parts early.'],
      weak: ['A full platform after six months', 1, 'Too big and too late to learn from.'],
      skip: ['A slide deck of the vision', 0, 'Slides are not a working system.'] }],
    ['trade', 'Trade offs', 7, 'What could go wrong?', {
      strong: ['Name the risks, what you left out and what comes next', 2, 'Honest limits are what the interviewer wants to hear.'],
      weak: ['Nothing, the design is solid', 1, 'Every design has risks, and saying none sounds untested.'],
      skip: ['Run out of time without saying', 0, 'The round ends with no view of risk.'] }]
  ];
  const optsFor = st => Object.entries(st[4]).map(([k, v]) => [k, v[0]]);
  const PCOL = { 2: 'green', 1: 'orange', 0: 'red' };
  CW.trace('fdintdecomp', {
    title: 'A mock decomposition round',
    sub: 'Pick a prompt or type your own, then choose how you answer each push from the interviewer. Each Step plays one stage of a 60 minute round, scores your answer from 0 to 2 and fills the time bar.',
    ask: 'The interviewer says: design a system to improve traffic in New York City. You have 60 minutes and no code. What do you say in the first minute?',
    rule: 'CLARIFY \u2192 METRICS \u2192 INPUTS \u2192 SUBPROBLEMS \u2192 SKELETON \u2192 TRADE OFFS',
    take: f => { const t = f[f.length - 1].tot; return t >= 10 ? `A strong round: ${t} of 12. The order of the stages did most of the work for you.` : `${t} of 12. Look at the red and orange stages: each one has a stronger move you can practise.`; },
    W: 660, H: 420,
    params: [
      { k: 'pick', label: 'Prompt', type: 'select', v: 'traffic', opts: Object.entries(PROMPTS).concat([['mine', 'My own prompt']]) },
      { k: 'prompt', label: 'The prompt', type: 'text', v: PROMPTS.traffic }
    ].concat(ST.map(st => ({ k: st[0], label: st[1] + ': ' + st[3], type: 'select', v: 'strong', opts: optsFor(st) }))),
    change(z, k) {
      if (k === 'pick' && PROMPTS[z.p.pick]) z.set({ prompt: PROMPTS[z.p.pick] });
      else if (k === 'prompt' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play a strong round on the traffic prompt.', set: { pick: 'traffic', prompt: PROMPTS.traffic, clarify: 'strong', metrics: 'strong', inputs: 'strong', subs: 'strong', skel: 'strong', trade: 'strong' }, play: true },
      { t: 'Try a round that jumps to the model and ships a slide deck.', set: { pick: 'beds', prompt: PROMPTS.beds, clarify: 'skip', metrics: 'weak', inputs: 'strong', subs: 'skip', skel: 'skip', trade: 'weak' }, play: true },
      { t: 'Type your own prompt and mix the answers.', set: { pick: 'mine', prompt: 'Help a made up school cut the time teachers spend on report cards', clarify: 'strong', metrics: 'weak', inputs: 'strong', subs: 'strong', skel: 'weak', trade: 'strong' }, play: true }
    ],
    code: {
      python: `STAGES = ["clarify", "metrics", "inputs", "subproblems", "skeleton", "trade offs"]

def score_round(answers):
@i      total = 0
@l      for stage in STAGES:
@s          points = answers[stage]        # 2 strong, 1 weak, 0 skipped
@a          total += points
@v      if total >= 10:
@v1         return total, "strong round"
@w      return total, "practise the weak stages"`,
      typescript: `const STAGES = ["clarify", "metrics", "inputs", "subproblems", "skeleton", "trade offs"];

function scoreRound(answers: Record<string, number>): [number, string] {
@i   let total = 0;
@l   for (const stage of STAGES) {
@s     const points = answers[stage]; // 2 strong, 1 weak, 0 skipped
@a     total += points;
  }
@v   if (total >= 10) {
@v1     return [total, "strong round"];
  }
@w   return [total, "practise the weak stages"];
}`
    },
    frames(p) {
      if (FDZ.words(p.prompt).length < 3) throw new Error('Type the prompt in a few words.');
      const fr = [{ ph: 0, tot: 0, say: `The prompt: <b>${FDZ.esc(p.prompt)}</b>. Six stages, about 55 minutes, then 5 minutes for your questions.`, line: 'i' }];
      let tot = 0, min = 0;
      ST.forEach((st, i) => {
        const [k, n, m, push, opts] = st, a = opts[p[k]] || opts.strong;
        tot += a[1]; min += m;
        fr.push({ ph: i + 1, tot, say: `<b>${n}</b>, about ${m} minutes. The interviewer asks: <i>${push}</i> You: ${a[0].toLowerCase()}. <b>${a[1]} of 2.</b> ${a[2]}`, calc: `${n.toLowerCase()}: +${a[1]}, total ${tot}, minute ${min}`, line: ['l', 's', 'a'] });
      });
      fr.push({ ph: 7, tot, say: tot >= 10 ? `<b>${tot} of 12: a strong round.</b> Every stage moved the problem forward.` : `<b>${tot} of 12.</b> The weak stages are the ones to practise next.`, calc: `total ${tot} of 12 \u2192 ${tot >= 10 ? 'strong' : 'practise'}`, line: tot >= 10 ? ['v', 'v1'] : 'w' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, p = z.p;
      FDZ.node(z, 16, 10, z.W - 32, 50, 'Prompt', p.prompt, { on: true, col: 'accent' });
      const X0 = 16, BW = z.W - 32, Y = 72;
      MLZ.rr(z.g, X0, Y, BW, 18, 6, { fill: c.bg, stroke: c.line, w: 1 });
      let m0 = 0;
      ST.forEach((st, i) => {
        const x = X0 + m0 / 60 * BW, w = st[2] / 60 * BW;
        if (f.ph >= i + 1) {
          const pts = (st[4][p[st[0]]] || st[4].strong)[1];
          MLZ.rr(z.g, x + 1, Y + 1, w - 2, 16, 5, { fill: FDZ.col(z, PCOL[pts]) });
          if (w > 40) D.text(z.g, st[2] + ' min', x + w / 2, Y + 13, { a: 'center', s: 10, b: true, c: '#fff' });
        }
        m0 += st[2];
      });
      if (f.ph >= 7) MLZ.rr(z.g, X0 + 55 / 60 * BW + 1, Y + 1, 5 / 60 * BW - 2, 16, 5, { fill: FDZ.col(z, 'accent') });
      D.text(z.g, '0 min', X0, Y + 32, { s: 10, c: c.ink2 });
      D.text(z.g, f.ph >= 7 ? 'last 5 min: your questions, 60 min' : '60 min', X0 + BW, Y + 32, { a: 'right', s: 10, b: f.ph >= 7, c: c.ink2 });
      const gap = 12, w = (z.W - 32 - gap * 2) / 3;
      ST.forEach((st, i) => {
        const x = 16 + (i % 3) * (w + gap), y = 116 + Math.floor(i / 3) * 106;
        if (f.ph < i + 1) { FDZ.node(z, x, y, w, 96, (i + 1) + '. ' + st[1], 'waiting', { dim: true, dash: [5, 4] }); return; }
        const a = st[4][p[st[0]]] || st[4].strong;
        FDZ.node(z, x, y, w, 96, (i + 1) + '. ' + st[1], a[0], { on: f.ph === i + 1, col: PCOL[a[1]], tag: a[1] + ' of 2', s: 11 });
      });
      if (f.ph >= 1) FDZ.meter(z, 16, 336, z.W - 32, 'Score', f.tot, 12, { lw: 70, col: f.tot >= 10 ? 'green' : 'orange', fmt: v => v + ' of 12' });
      if (f.ph >= 7) FDZ.banner(z, f.tot >= 10 ? `Strong round, ${f.tot} of 12` : `${f.tot} of 12, practise the weak stages`, f.tot >= 10);
    }
  });
})();

/* =====================================================================================================
   6.6  The STAR checker: test each part of a behavioural story and demand a number in the result
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const PRE = {
    good: ['At a made up insurer we had 9 working days to go-live when the sponsor added a customer portal to the plan.',
      'My job was to keep the date without cutting quality.',
      'I estimated the forecast at about 7 days and the portal at about 6. I wrote three options with dates and risks on one page. I walked the sponsor through them in a 15 minute call and I asked her to pick one.',
      'The forecast went live on day 9 and the portal shipped 12 days later, with no overtime.'],
    weak: ['There was a project.', 'We had to deliver it.', 'We worked really hard as a team and we talked to the customer a lot and we got it done in the end.', 'The customer was happy with it.']
  };
  const words = s => String(s || '').split(/\s+/).filter(Boolean);
  const count = (s, w) => words(String(s).toLowerCase().replace(/[^a-z0-9' ]+/g, ' ')).filter(x => x === w).length;
  function check(p) {
    const s = words(p.s).length, t = words(p.t).length, a = words(p.a).length;
    const iA = count(p.a, 'i'), weA = count(p.a, 'we');
    const firstT = count(p.t, 'i') + count(p.t, 'my') + count(p.t, 'me');
    const num = /\d/.test(p.r);
    return [
      ['S', 'Situation', s >= 8 && s <= 60, s < 8 ? `only ${s} words: say where, who and when` : s > 60 ? `${s} words: cut it to two sentences` : `${s} words: the scene is set`],
      ['T', 'Task', firstT > 0 && t >= 4, firstT > 0 && t >= 4 ? 'states your own goal' : 'say what you had to do, with I or my'],
      ['A', 'Action', iA >= 2 && iA >= weA && a >= 15, iA >= 2 && iA >= weA && a >= 15 ? `${iA} times I, ${weA} times we: your actions are clear` : `${iA} times I, ${weA} times we: say what you did`],
      ['R', 'Result', num, num ? 'has a number' : 'no number: add days, hours, percent or money']
    ];
  }
  CW.trace('fdintstar', {
    title: 'The STAR checker',
    sub: 'Type a behavioural story in four parts or pick an example. Each Step checks one part: the scene, your goal, your own actions and a result with a number. The last Step times the story at a normal speaking pace.',
    ask: 'The interviewer asks: tell me about a time you pushed back on a customer. Your story is true, but will it land in under two minutes?',
    rule: 'SITUATION \u2192 TASK \u2192 ACTION (SAY I) \u2192 RESULT (WITH A NUMBER)',
    take: f => f[f.length - 1].ok ? 'A clear story: short scene, your goal, your actions, a number. Practise it out loud until it fits in two minutes.' : 'Fix the parts marked red. Most weak stories say we for everything and end without a number.',
    W: 660, H: 420,
    params: [
      { k: 'pick', label: 'Example story', type: 'select', v: 'good', opts: [['good', 'Pushing back on scope, a strong answer'], ['weak', 'The same story, told weakly'], ['mine', 'My own story']] },
      { k: 's', label: 'Situation', type: 'text', v: PRE.good[0] },
      { k: 't', label: 'Task', type: 'text', v: PRE.good[1] },
      { k: 'a', label: 'Action', type: 'area', v: PRE.good[2] },
      { k: 'r', label: 'Result', type: 'text', v: PRE.good[3] }
    ],
    change(z, k) {
      if (k === 'pick' && PRE[z.p.pick]) { const v = PRE[z.p.pick]; z.set({ s: v[0], t: v[1], a: v[2], r: v[3] }); }
      else if (k !== 'pick' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the strong answer. Every part passes.', set: { pick: 'good', s: PRE.good[0], t: PRE.good[1], a: PRE.good[2], r: PRE.good[3] }, play: true },
      { t: 'Play the weak telling of the same story. Count the we and look for a number.', set: { pick: 'weak', s: PRE.weak[0], t: PRE.weak[1], a: PRE.weak[2], r: PRE.weak[3] }, play: true },
      { t: 'Keep the strong story but delete the numbers from the result.', set: { pick: 'mine', s: PRE.good[0], t: PRE.good[1], a: PRE.good[2], r: 'The forecast went live on time and the portal shipped later.' }, play: true }
    ],
    code: {
      python: `import re

def check_star(s, t, a, r):
@s      ok_s = 8 <= len(s.split()) <= 60
@t      ok_t = any(w in t.lower().split() for w in ("i", "my", "me"))
@a      words = a.lower().split()
@a2     ok_a = words.count("i") >= max(2, words.count("we"))
@r      ok_r = bool(re.search(r"\\d", r))
@m      seconds = len((s + t + a + r).split()) / 150 * 60
@v      return ok_s and ok_t and ok_a and ok_r and seconds <= 120`,
      typescript: `function checkStar(s: string, t: string, a: string, r: string): boolean {
@s   const okS = s.split(/\\s+/).length >= 8 && s.split(/\\s+/).length <= 60;
@t   const okT = t.toLowerCase().split(/\\s+/).some((w) => ["i", "my", "me"].includes(w));
@a   const words = a.toLowerCase().split(/\\s+/);
@a2   const okA = words.filter((w) => w === "i").length >= Math.max(2, words.filter((w) => w === "we").length);
@r   const okR = /\\d/.test(r);
@m   const seconds = (s + " " + t + " " + a + " " + r).split(/\\s+/).length / 150 * 60;
@v   return okS && okT && okA && okR && seconds <= 120;
}`
    },
    frames(p) {
      if (words(p.s).length + words(p.t).length + words(p.a).length + words(p.r).length < 8) throw new Error('Type a story with something in each of the four parts.');
      const ch = check(p);
      const total = words(p.s).length + words(p.t).length + words(p.a).length + words(p.r).length;
      const secs = Math.round(total / 150 * 60);
      const ok = ch.every(x => x[2]) && secs <= 120;
      const fr = [{ ph: 0, say: 'A behavioural answer in four parts. Each Step checks one of them.' }];
      const lines = ['s', 't', ['a', 'a2'], 'r'];
      ch.forEach((x, i) => fr.push({ ph: i + 1, say: `<b>${x[1]}</b>: ${x[3]}. ${x[2] ? 'Pass.' : '<b>Fix this part.</b>'}`, calc: `${x[0]}: ${x[2] ? '\u2713' : '\u2717'} ${x[3]}`, line: lines[i] }));
      fr.push({ ph: 5, ok, secs, say: `The whole story is ${total} words. At about 150 words a minute that is about <b>${secs} seconds</b>. ${secs <= 120 ? 'Under two minutes.' : 'Over two minutes, so trim the situation first.'}`, calc: `${total} / 150 \u00d7 60 = ${secs} s`, line: ['m', 'v'] });
      fr.forEach(f => { f.ch = ch; f.secs = secs; f.ok = ok; f.total = total; });
      return fr;
    },
    paint(z, f) {
      const c = z.col, p = z.p, txt = [p.s, p.t, p.a, p.r];
      f.ch.forEach((x, i) => {
        const y = 10 + i * 74, h = 66, w = z.W - 32;
        const body = String(txt[i] || '');
        const short = body.length > 190 ? body.slice(0, 187) + '...' : body;
        if (f.ph < i + 1) { FDZ.node(z, 16, y, w, h, x[0] + '. ' + x[1], short, { dim: true, dash: [5, 4], s: 11 }); return; }
        FDZ.node(z, 16, y, w, h, x[0] + '. ' + x[1], short, { on: f.ph === i + 1, col: x[2] ? 'green' : 'red', tag: x[2] ? 'pass' : 'fix', s: 11 });
      });
      if (f.ph >= 5) FDZ.meter(z, 16, 314, z.W - 32, 'Spoken time', Math.min(f.secs, 180), 180, { lw: 100, col: f.secs <= 120 ? 'green' : 'orange', fmt: () => f.secs + ' s' });
      if (f.ph >= 5) {
        const x = 16 + 100 + (z.W - 32 - 100 - 54) * 120 / 180;
        D.line(z.g, x, 310, x, 336, c.red, 2, [4, 3]);
        D.text(z.g, '2 minutes', x, 350, { a: 'center', s: 10.5, b: true, c: c.red });
      }
      if (f.ph >= 5) { const n = f.ch.filter(x => !x[2]).length + (f.secs > 120 ? 1 : 0); FDZ.banner(z, f.ok ? 'Ready to tell' : `${n} ${n === 1 ? 'part' : 'parts'} to fix`, f.ok); }
    }
  });
})();

/* =====================================================================================================
   6.7  The engagement simulator: ten gates at a made up insurer, each choice moves trust, days and risk
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  // [key, gate, { option: [label, trust, days, risk, consequence] }]   every number is a made up course example
  const G = [
    ['disc', 'Discovery', {
      a: ['Shadow two handlers before any code', 10, 3, -5, 'You saw urgent claims hiding in subject lines nobody reads.'],
      b: ['Build from the sales notes straight away', -10, 8, 10, 'The first demo solved a problem nobody had, so you rebuilt it.'] }],
    ['proxy', 'Proxy', {
      a: ['File the firewall change on day one, build on samples', 5, 2, 0, 'Approved in 6 days while you built against sample data.'],
      b: ['Tunnel out through your own phone hotspot', -20, 11, 25, 'Security found the tunnel within a week and paused the project.'] }],
    ['sso', 'SSO', {
      a: ['Company identity provider, groups mapped to roles', 5, 4, -5, 'Roles come from groups, and leavers lose access the same day.'],
      b: ['Local user names and one shared password', -10, 6, 20, 'The security review failed it and you rebuilt sign in.'] }],
    ['sql', 'SQL data', {
      a: ['Read only replica account, only the columns needed', 5, 3, -5, 'Least privilege from the start, the review passed on the first try.'],
      b: ['Borrow the database admin\u2019s login', -10, 5, 20, 'An audit flagged the admin login and access was pulled for days.'] }],
    ['docs', 'Document export', {
      a: ['Profile the export on day one', 5, 2, -10, 'You found scanned files with no text and added text recognition in time.'],
      b: ['Assume the export is clean', 0, 4, 15, 'Scanned policies gave blank answers in front of the sponsor.'] }],
    ['sftp', 'SFTP drop', {
      a: ['Checksum each nightly file and alert on a missing one', 5, 2, -5, 'A half written file was skipped and loaded the next night.'],
      b: ['Read whatever is in the folder', 0, 3, 10, 'A half written file loaded twice and claims were duplicated.'] }],
    ['cr', 'Change request', {
      a: ['Price it and offer phase 2', 5, 1, 0, 'The sponsor chose phase 2 and the date held.'],
      b: ['Say yes inside the same budget', 5, 8, 10, 'The extra work pushed go-live back by more than a week.'],
      c: ['Refuse flatly', -10, 0, 0, 'The date held, but the sponsor felt unheard.'] }],
    ['evals', 'Evals', {
      a: ['Eval set labelled by the claims lead, bar signed first', 10, 4, -10, 'Sign off was a number both sides had agreed, not a debate.'],
      b: ['Show the sponsor a few good examples', -5, 1, 15, 'Nobody could say if it was good enough, and the doubts grew.'] }],
    ['release', 'Release', {
      a: ['Canary to 5 handlers with a kill switch', 5, 3, -10, 'One wrong urgency spike was caught and switched off in minutes.'],
      b: ['Switch all 40 handlers over on Monday', -5, 5, 20, 'A bad morning hit every handler at once and took days to calm.'] }],
    ['hand', 'Handover', {
      a: ['Two weeks of reverse shadowing, runbook, named owners', 10, 6, -10, 'Mei\u2019s team ran it without you and owned the prompts and evals.'],
      b: ['Leave a README and fly home', -15, 1, 15, 'The first issue after you left had no owner.'] }]
  ];
  const CORE = 28, BUDGET = 60;
  const PRE = {
    book: Object.fromEntries(G.map(g => [g[0], 'a'])),
    fast: Object.fromEntries(G.map(g => [g[0], 'b'])),
    mixed: { disc: 'a', proxy: 'a', sso: 'a', sql: 'b', docs: 'b', sftp: 'a', cr: 'b', evals: 'a', release: 'a', hand: 'b' }
  };
  const clamp = v => Math.max(0, Math.min(100, v));
  CW.trace('fdcapsim', {
    title: 'The engagement simulator: ten gates at Brightfield Mutual',
    sub: 'Pick a strategy or choose at each gate yourself. Each Step plays one gate of the 12 week engagement and shows what your choice did to customer trust, days used and risk. The last Step gives the scorecard.',
    ask: 'The proxy blocks the model and the sponsor wants a demo on Friday. A quick tunnel would save a week. What does it cost later?',
    rule: 'A SHORTCUT SAVES DAYS NOW AND COSTS TRUST, DAYS AND RISK LATER',
    take: f => { const l = f[f.length - 1]; return l.v === 'ok' ? 'Delivered on budget with trust high and risk low. Every gate was handled through its proper owner.' : 'Shortcuts at the gates came back as rework, lost trust and risk. Replay the red gates with the proper route.'; },
    W: 660, H: 420,
    params: [
      { k: 'pick', label: 'Strategy', type: 'select', v: 'book', opts: [['book', 'By the book at every gate'], ['fast', 'The shortcut at every gate'], ['mixed', 'A realistic mix'], ['mine', 'My own choices']] }
    ].concat(G.map(([k, n, o]) => ({ k, label: n, type: 'select', v: 'a', opts: Object.entries(o).map(([ok, ov]) => [ok, ov[0]]) }))),
    change(z, k) {
      if (k === 'pick' && PRE[z.p.pick]) z.set(PRE[z.p.pick]);
      else if (k !== 'pick' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the engagement by the book. It lands on budget.', set: Object.assign({ pick: 'book' }, PRE.book), play: true },
      { t: 'Play every shortcut. Watch the days climb even though each shortcut looked faster.', set: Object.assign({ pick: 'fast' }, PRE.fast), play: true },
      { t: 'Play a realistic mix. Two or three shortcuts are enough to miss the date.', set: Object.assign({ pick: 'mixed' }, PRE.mixed), play: true }
    ],
    code: {
      python: `trust, days, risk = 50, 28, 20          # start: core build work is 28 days

for gate, choice in choices.items():
@g      label, d_trust, d_days, d_risk, what = GATES[gate][choice]
@t      trust = min(100, max(0, trust + d_trust))
@d      days += d_days
@r      risk = min(100, max(0, risk + d_risk))

@v  ok = days <= 60 and trust >= 70 and risk <= 30`,
      typescript: `let trust = 50, days = 28, risk = 20; // start: core build work is 28 days

for (const [gate, choice] of Object.entries(choices)) {
@g   const [label, dTrust, dDays, dRisk, what] = GATES[gate][choice];
@t   trust = Math.min(100, Math.max(0, trust + dTrust));
@d   days += dDays;
@r   risk = Math.min(100, Math.max(0, risk + dRisk));
}
@v const ok = days <= 60 && trust >= 70 && risk <= 30;`
    },
    frames(p) {
      let trust = 50, days = CORE, risk = 20;
      const fr = [{ ph: 0, at: -1, trust, days, risk, say: `Brightfield Mutual, 12 weeks, a budget of ${BUDGET} working days. The core build takes ${CORE} days. Trust starts at 50 and risk at 20.`, calc: `start: trust ${trust}, days ${days}, risk ${risk}` }];
      G.forEach(([k, n, o], i) => {
        const ch = o[p[k]] ? p[k] : 'a', c = o[ch];
        trust = clamp(trust + c[1]); days += c[2]; risk = clamp(risk + c[3]);
        fr.push({ ph: i + 1, at: i, trust, days, risk, say: `<b>Gate ${i + 1}, ${n}</b>: ${c[0].toLowerCase()}. ${c[4]}`, calc: `${n.toLowerCase()}: trust ${c[1] >= 0 ? '+' : ''}${c[1]}, days +${c[2]}, risk ${c[3] >= 0 ? '+' : ''}${c[3]}`, line: ['g', 't', 'd', 'r'] });
      });
      const v = days <= BUDGET && trust >= 70 && risk <= 30 ? 'ok' : days <= BUDGET + 6 && risk <= 50 ? 'part' : 'bad';
      fr.push({ ph: 11, at: 10, trust, days, risk, v, say: v === 'ok' ? `<b>Delivered.</b> ${days} of ${BUDGET} days, trust ${trust}, risk ${risk}.` : v === 'part' ? `<b>Delivered late or shaky.</b> ${days} of ${BUDGET} days, trust ${trust}, risk ${risk}.` : `<b>The engagement is in trouble.</b> ${days} of ${BUDGET} days, trust ${trust}, risk ${risk}.`, calc: `days ${days} \u2264 ${BUDGET}? trust ${trust} \u2265 70? risk ${risk} \u2264 30?`, line: 'v' });
      const picks = G.map(([k, n, o]) => (o[p[k]] ? p[k] : 'a'));
      fr.forEach(f => { f.picks = picks; f.v = v; });
      return fr;
    },
    paint(z, f) {
      const c = z.col, gap = 8, w = (z.W - 32 - gap * 4) / 5;
      G.forEach(([k, n], i) => {
        const x = 16 + (i % 5) * (w + gap), y = 10 + Math.floor(i / 5) * 46;
        if (f.at < i) { FDZ.node(z, x, y, w, 38, (i + 1) + '. ' + n, '', { dim: true, dash: [5, 4] }); return; }
        const ch = f.picks[i], colr = ch === 'a' ? 'green' : ch === 'c' ? 'orange' : 'red';
        FDZ.node(z, x, y, w, 38, (i + 1) + '. ' + n, '', { on: f.at === i, col: colr });
      });
      if (f.at >= 0 && f.at < 10) {
        const [k, n, o] = G[f.at], cc = o[f.picks[f.at]];
        FDZ.node(z, 16, 106, z.W - 32, 78, 'Gate ' + (f.at + 1) + ': ' + cc[0], cc[4], { on: true, col: f.picks[f.at] === 'a' ? 'green' : f.picks[f.at] === 'c' ? 'orange' : 'red' });
      } else if (f.at >= 10) {
        const cut = G.map((g, i) => [g, f.picks[i]]).filter(([, ch]) => ch !== 'a').map(([g, ch]) => `${g[1].toLowerCase()} (${g[2][ch][2] - g[2].a[2] >= 0 ? '+' : ''}${g[2][ch][2] - g[2].a[2]} days)`);
        FDZ.node(z, 16, 106, z.W - 32, 78, cut.length ? 'Shortcuts taken, days against the proper route' : 'No shortcuts taken', cut.length ? cut.join(', ') : 'Every gate went through its proper owner, so nothing came back as rework.', { on: true, col: cut.length ? 'orange' : 'green' });
      } else if (f.at < 0) {
        FDZ.node(z, 16, 106, z.W - 32, 78, 'Brightfield Mutual (made up)', 'A home insurer with 40 claims handlers. Urgent claims wait about 9 days in a shared inbox. You have 12 weeks and a budget of 60 working days.', { on: true, col: 'accent' });
      }
      FDZ.meter(z, 16, 198, z.W - 32, 'Customer trust', f.trust, 100, { lw: 120, col: f.trust >= 70 ? 'green' : f.trust >= 40 ? 'orange' : 'red' });
      FDZ.meter(z, 16, 226, z.W - 32, 'Days used of 60', Math.min(f.days, 90), 90, { lw: 120, col: f.days <= BUDGET ? 'accent' : 'red', fmt: () => String(f.days) });
      const bx = 16 + 120 + (z.W - 32 - 120 - 54) * BUDGET / 90;
      D.line(z.g, bx, 222, bx, 248, c.red, 2, [4, 3]);
      D.text(z.g, 'budget', bx, 260, { a: 'center', s: 10, b: true, c: c.red });
      FDZ.meter(z, 16, 268, z.W - 32, 'Risk', f.risk, 100, { lw: 120, col: f.risk <= 30 ? 'green' : f.risk <= 50 ? 'orange' : 'red' });
      if (f.ph >= 11) {
        const good = f.picks.filter(x => x === 'a').length;
        FDZ.node(z, 16, 298, z.W - 32, 70, 'Scorecard', `${good} of 10 gates by the proper route. Days ${f.days} of ${BUDGET}, trust ${f.trust} (aim 70 or more), risk ${f.risk} (aim 30 or less).`, { on: true, col: f.v === 'ok' ? 'green' : f.v === 'part' ? 'orange' : 'red' });
        FDZ.banner(z, f.v === 'ok' ? 'Delivered on budget' : f.v === 'part' ? 'Delivered, but late or risky' : 'Engagement in trouble', f.v === 'ok' ? true : f.v === 'bad' ? false : undefined);
      }
    }
  });
})();

/* =====================================================================================================
   6.7  The artefact grader: tick what you handed in, each Step grades one artefact and names the chapter to fix it
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  // [key, artefact, rubric line, critical, chapter slug, chapter name]
  const A = [
    ['notes', 'Discovery notes', 'pains in the users\u2019 words, with numbers', false, 'fd-discover', 'Discovery and shadowing'],
    ['map', 'System and data map', 'every system with an owner and an access path', false, 'fd-sysmap', 'Mapping systems and data'],
    ['case', 'Use case and business case', 'baseline, value and the data gate', false, 'fd-usecase', 'Choosing a use case'],
    ['sow', 'SOW with acceptance tests', 'tests with numbers and a named data set', true, 'fd-scope', 'Scope and acceptance'],
    ['adr', 'Model ADR and cost forecast', 'options, decision, a low and high cost', false, 'fd-models', 'Model choice and cost'],
    ['demo', 'Demo on real data', 'golden path, one honest failure, a clear ask', false, 'fd-demo', 'Demos that land'],
    ['evals', 'Signed eval report', 'bar signed before the build, critical cases pass', true, 'fd-evals', 'Evals the customer signs'],
    ['sec', 'Security answers and data flow', 'every hop, retention, permissions', true, 'fd-secreview', 'The security review'],
    ['run', 'Runbook and named owners', 'kill switch, restore, owners for prompts and evals', true, 'fd-handover', 'Handover and ownership'],
    ['field', 'Field report', 'evidence, the cross customer pattern, an ask', false, 'fd-feedback', 'The feedback loop']
  ];
  const PRE = {
    all: Object.fromEntries(A.map(a => [a[0], true])),
    rush: { notes: true, map: false, case: true, sow: true, adr: false, demo: true, evals: false, sec: true, run: false, field: false },
    build: { notes: false, map: true, case: false, sow: false, adr: true, demo: true, evals: true, sec: true, run: true, field: false }
  };
  CW.trace('fdcapgrade', {
    title: 'Grade your capstone artefacts',
    sub: 'Tick the artefacts you handed in, or pick an example. Each Step grades one against its rubric line and names the chapter that teaches it. Four artefacts are critical: without them the capstone cannot pass.',
    ask: 'Your system works and the demo was great, but there is no signed eval report and no runbook. Does the engagement pass?',
    rule: 'EVERY CRITICAL ARTEFACT + 7 OF 10 = PASS',
    take: f => { const l = f[f.length - 1]; return l.grade === 'distinction' ? 'All ten artefacts in. The customer can check, run and extend what you built.' : l.grade === 'pass' ? 'A pass. Add the missing artefacts from their chapters to reach a distinction.' : 'Resubmit. A working system without its critical artefacts is a demo, not a delivery.'; },
    W: 660, H: 420,
    params: [
      { k: 'pick', label: 'Example hand in', type: 'select', v: 'rush', opts: [['all', 'Everything handed in'], ['rush', 'Rushed: no evals and no runbook'], ['build', 'Builder: strong tech, thin discovery'], ['mine', 'My own ticks']] }
    ].concat(A.map(([k, n]) => ({ k, label: n, type: 'check', v: PRE.rush[k] }))),
    change(z, k) {
      if (k === 'pick' && PRE[z.p.pick]) z.set(PRE[z.p.pick]);
      else if (k !== 'pick' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the rushed hand in. Two critical artefacts are missing.', set: Object.assign({ pick: 'rush' }, PRE.rush), play: true },
      { t: 'Play the builder. Strong on tech, but the SOW is missing.', set: Object.assign({ pick: 'build' }, PRE.build), play: true },
      { t: 'Hand in everything and see the distinction.', set: Object.assign({ pick: 'all' }, PRE.all), play: true }
    ],
    code: {
      python: `def grade(handed_in):
@i      score, missing_critical = 0, []
@l      for name, critical in ARTEFACTS:
@h          if name in handed_in:
@s              score += 1
@c          elif critical:
@m              missing_critical.append(name)
@r      if missing_critical or score < 7:
@r1         return "resubmit", missing_critical
@d      return ("distinction" if score == 10 else "pass"), []`,
      typescript: `function grade(handedIn: Set<string>): [string, string[]] {
@i   let score = 0; const missingCritical: string[] = [];
@l   for (const [name, critical] of ARTEFACTS) {
@h     if (handedIn.has(name)) {
@s       score += 1;
@c     } else if (critical) {
@m       missingCritical.push(name);
    }
  }
@r   if (missingCritical.length > 0 || score < 7) {
@r1     return ["resubmit", missingCritical];
  }
@d   return [score === 10 ? "distinction" : "pass", []];
}`
    },
    frames(p) {
      let score = 0;
      const miss = [];
      const fr = [{ ph: 0, at: -1, score, say: 'Ten artefacts, one per stage of the engagement. Each Step grades one.', line: 'i' }];
      A.forEach(([k, n, rub, crit, slug, ch], i) => {
        const has = !!p[k];
        if (has) score += 1; else if (crit) miss.push(n);
        fr.push({ ph: i + 1, at: i, score, say: has ? `<b>${n}</b>: handed in. Rubric: ${rub}.` : `<b>${n}</b>: missing${crit ? ', and it is <b>critical</b>' : ''}. Fix it with the chapter <b>${ch}</b>.`, calc: `${n.toLowerCase()}: ${has ? '\u2713' : '\u2717'}${!has && crit ? ' critical' : ''} \u2192 ${score} of ${i + 1}`, line: has ? ['h', 's'] : crit ? ['c', 'm'] : 'l' });
      });
      const grade = miss.length || score < 7 ? 'resubmit' : score === 10 ? 'distinction' : 'pass';
      fr.push({ ph: 11, at: 10, score, grade, say: grade === 'resubmit' ? `<b>Resubmit.</b> ${score} of 10${miss.length ? ', missing critical: ' + miss.join(', ') : ', below 7'}.` : `<b>${grade === 'distinction' ? 'Distinction' : 'Pass'}.</b> ${score} of 10 with every critical artefact.`, calc: `score ${score} of 10, critical missing ${miss.length} \u2192 ${grade}`, line: grade === 'resubmit' ? ['r', 'r1'] : 'd' });
      fr.forEach(f => { f.grade = grade; });
      return fr;
    },
    paint(z, f) {
      const c = z.col, p = z.p, gap = 12, w = (z.W - 32 - gap) / 2;
      A.forEach(([k, n, rub, crit, slug, ch], i) => {
        const x = 16 + (i % 2) * (w + gap), y = 10 + Math.floor(i / 2) * 58;
        const title = (i + 1) + '. ' + n;
        if (f.at < i) { FDZ.node(z, x, y, w, 50, title, crit ? 'critical' : '', { dim: true, dash: [5, 4], s: 10.5 }); return; }
        const has = !!p[k];
        FDZ.node(z, x, y, w, 50, title, has ? rub : 'fix: ' + ch, { on: f.at === i, col: has ? 'green' : crit ? 'red' : 'orange', tag: has ? '\u2713' : crit ? 'critical' : 'missing', s: 10.5 });
      });
      if (f.ph >= 1) FDZ.meter(z, 16, 306, z.W - 32, 'Score', f.score, 10, { lw: 70, col: 'accent', fmt: v => v + ' of 10' });
      if (f.ph >= 1) {
        const x = 16 + 70 + (z.W - 32 - 70 - 54) * 0.7;
        D.line(z.g, x, 302, x, 328, c.red, 2, [4, 3]);
        D.text(z.g, '7 to pass', x, 342, { a: 'center', s: 10.5, b: true, c: c.red });
      }
      if (f.ph >= 11) FDZ.banner(z, f.grade === 'distinction' ? 'Distinction, 10 of 10' : f.grade === 'pass' ? `Pass, ${f.score} of 10` : `Resubmit, ${f.score} of 10`, f.grade !== 'resubmit');
    }
  });
})();
