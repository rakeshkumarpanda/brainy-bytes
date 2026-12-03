/* ===== AI Security and Responsible AI animations.
   Every animation is a step by step trace built on MLZ.trace (assets/mlwidgets.js). It starts empty. Each press of
   Step adds one piece of the picture and explains it in plain words under the picture, and assets/voiceteach.js
   reads that line aloud when the voice is on. Reset puts every setting back. The helpers CYP (assets/cywidgets4.js)
   draw faces and banners. Every model and attack shown here is a tiny made up simulation that runs inside the page.
   The animations show how defences work. They never show a working attack. ===== */
const ASZ = (() => {
  const { D } = MLZ;
  /* a row of stage boxes. st[i] is '', 'cur', 'hit' (problem here), 'ok' (defended here) or 'off'. Returns the x centres */
  function stages(z, names, y, st = [], o = {}) {
    const c = z.col, n = names.length, gap = o.gap || 12, x0 = o.x0 || 16, w = ((o.w || z.W - 32) - gap * (n - 1)) / n, h = o.h || 58;
    const xs = [];
    names.forEach((nm, i) => {
      const x = x0 + i * (w + gap), s = st[i] || '';
      const fill = s === 'hit' ? CYP.tint(z, 'red', 0.3) : s === 'ok' ? CYP.tint(z, 'green', 0.3) : s === 'cur' ? CYP.tint(z, 'blue', 0.22) : s === 'warn' ? CYP.tint(z, 'orange', 0.3) : c.surf;
      MLZ.rr(z.g, x, y, w, h, 10, { fill, stroke: s && s !== 'off' ? c.cv : c.line, w: s && s !== 'off' ? 2.2 : 1.3, dash: s === 'off' ? [5, 4] : undefined });
      const lines = String(nm).split('\n');
      lines.forEach((ln, k) => D.text(z.g, ln, x + w / 2, y + h / 2 + 5 + (k - (lines.length - 1) / 2) * 16, { a: 'center', s: MLZ.fit(z.g, ln, w - 10, 12.5, { b: true }), b: true, c: s === 'off' ? c.ink2 : c.ink }));
      if (i < n - 1 && !o.noArrow) D.arrow(z.g, x + w + 1, y + h / 2, x + w + gap - 1, y + h / 2, c.line, 1.4);
      xs.push(x + w / 2);
    });
    return xs;
  }
  /* a soft panel with wrapped text */
  function panel(z, x, y, w, h, title, text, col) {
    const c = z.col;
    MLZ.rr(z.g, x, y, w, h, 10, { fill: col ? CYP.tint(z, col, 0.16) : c.surf, stroke: c.line, w: 1.2 });
    let yy = y + 20;
    if (title) { D.text(z.g, title, x + 10, yy, { s: 12.5, b: true, c: c.ink }); yy += 18; }
    if (text) MLZ.wrap(z.g, text, x + 10, yy, w - 20, { s: 12, c: c.ink2 });
  }
  const pct = v => (Math.round(v * 1000) / 10).toFixed(1) + '%';
  return { stages, panel, pct };
})();

/* =====================================================================================================
   Foundations 1.1  Where in the life of an AI system did each real incident start, and which defence fits?
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { stages, panel } = ASZ;
  const { banner, face } = CYP;
  const ST = ['Data', 'Training', 'Model', 'App and\nprompts', 'Output and\npeople'];
  const INC = {
    tay: { t: 'Tay chatbot (2016): users taught it offensive replies', at: 0, kind: 'Security: poisoning by live users', fix: 'Filter and review any live data before a model learns from it.' },
    amazon: { t: 'Recruiting model (2018): scored women lower', at: 0, kind: 'Responsible AI: bias in old data', fix: 'Check data balance and measure fairness for each group before use.' },
    stop: { t: 'Stop sign stickers (2018): sign read as a speed limit', at: 2, kind: 'Security: evasion', fix: 'Test robustness in the real world and add a second sensor or check.' },
    dutch: { t: 'Dutch benefits system: families wrongly flagged', at: 4, kind: 'Responsible AI: no human check or appeal', fix: 'Human review, an appeal route, and impact assessments before launch.' },
    air: { t: 'Air Canada chatbot (2024): invented a refund rule', at: 3, kind: 'Responsible AI: misinformation', fix: 'Ground answers in the real policy and show the source.' },
    arup: { t: 'Arup deepfake call (2024): fake colleagues on video', at: 4, kind: 'Security: deepfake social engineering', fix: 'Confirm payments through a second known channel. No single call can move money.' }
  };
  trace('asmap', {
    title: 'Where did it go wrong? Real incidents on the life of an AI system',
    sub: 'Pick a real incident. The trace walks through the five stages of an AI system, stops where the problem started, and shows the defence that fits that stage.',
    W: 660, H: 330,
    params: [{ k: 'inc', label: 'Incident', type: 'select', v: 'tay', opts: Object.entries(INC).map(([k, v]) => [k, v.t]) }],
    tips: [
      { t: 'Play Tay. The problem started at the data stage.', play: true },
      { t: 'The stop sign problem lives in the model itself.', set: { inc: 'stop' }, play: true },
      { t: 'The deepfake call is about people and process, not the code.', set: { inc: 'arup' }, play: true }
    ],
    frames(p) {
      const I = INC[p.inc], fr = [{ k: -1, say: `${I.t}. Let us walk through the life of the system to find where it started.` }];
      for (let i = 0; i <= I.at; i++) {
        if (i < I.at) fr.push({ k: i, say: `${ST[i].replace('\n', ' ')}: nothing went wrong here for this incident.` });
        else fr.push({ k: i, hit: true, say: `${ST[i].replace('\n', ' ')}: this is where the problem started. ${I.kind}.` });
      }
      fr.push({ k: I.at, hit: true, end: true, say: `The defence that fits: ${I.fix}` });
      return fr;
    },
    paint(z, f) {
      const I = INC[z.p.inc];
      MLZ.box(z, 16, 12, z.W - 32, 34, I.t, { fill: CYP.tint(z, 'orange', 0.15), s: 12.5, b: true });
      const st = ST.map((_, i) => i === f.k ? (f.hit ? 'hit' : 'cur') : i < f.k ? 'ok' : '');
      stages(z, ST, 74, st);
      if (f.hit) panel(z, 16, 152, z.W - 32, 80, I.kind, f.end ? 'Defence: ' + I.fix : 'Found the stage where it started.', 'red');
      if (f.end) { banner(z, z.H - 42, 'Defend the stage where the problem starts', true); face(z, z.W - 40, z.H - 66, 13, 'happy'); }
    }
  });
})();

/* =====================================================================================================
   Foundations 1.2  Sort an attack into the four NIST AI 100-2 families by stage and goal
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { stages, panel } = ASZ;
  const { banner, face } = CYP;
  const ST = ['Collect\ndata', 'Train', 'Package\nand share', 'Deploy', 'Answer\nusers'];
  const FAM = {
    poison: ['Poisoning', 'Bad data or code planted before or during training teaches a wrong or hidden rule.', 'Check where data comes from, clean it, sign and review the training pipeline.'],
    supply: ['Supply chain', 'A tampered package or model file sneaks hidden code into the system.', 'Pin and verify packages, use safe model formats, sign artifacts.'],
    evasion: ['Evasion', 'An input crafted to fool the finished model into a wrong answer.', 'Robust training, input checks and a second opinion for high stakes decisions.'],
    privacy: ['Privacy', 'Questions designed to learn secrets about the training data or to copy the model.', 'Differential privacy, rate limits, output filters, query monitoring.'],
    misuse: ['Misuse', 'Text or requests that steer a generative model to harmful output or actions.', 'Guardrails, least privilege tools, monitoring and human approval.']
  };
  function pick(p) {
    if (p.stage <= 1) return { at: p.stage, f: 'poison' };
    if (p.stage <= 3) return { at: p.stage, f: 'supply' };
    return { at: 4, f: p.goal === 'wrong' ? 'evasion' : p.goal === 'secret' ? 'privacy' : 'misuse' };
  }
  trace('asfamily', {
    title: 'Which attack family is it? Stage plus goal',
    sub: 'Choose the stage where the attacker steps in and what they want. The trace walks the life of the model, stops at that stage and names the family from NIST AI 100-2 with its main defences.',
    W: 660, H: 340,
    params: [
      { k: 'stage', label: 'Stage the attacker steps in', type: 'select', v: 4, opts: [[0, 'Collect data'], [1, 'Train'], [2, 'Package and share'], [3, 'Deploy'], [4, 'Answer users']] },
      { k: 'goal', label: 'What the attacker wants (at the answer stage)', type: 'select', v: 'wrong', opts: [['wrong', 'A wrong answer'], ['secret', 'Secrets or a copy of the model'], ['harm', 'Harmful output or actions']] }
    ],
    tips: [
      { t: 'Play it: a wrong answer at use time is evasion.', play: true },
      { t: 'Step in during training: poisoning.', set: { stage: 1 }, play: true },
      { t: 'Want secrets at use time: a privacy attack.', set: { stage: 4, goal: 'secret' }, play: true },
      { t: 'Harmful output from a chatbot: misuse.', set: { stage: 4, goal: 'harm' }, play: true }
    ],
    frames(p) {
      p.stage = +p.stage;
      const r = pick(p), F = FAM[r.f], fr = [];
      for (let i = 0; i <= r.at; i++) fr.push({ k: i, hit: i === r.at, say: i < r.at ? `${ST[i].replace('\n', ' ')}: the attacker is not here.` : `${ST[i].replace('\n', ' ')}: the attacker steps in here.` });
      fr.push({ k: r.at, hit: true, f: r.f, say: `This is <b>${F[0]}</b>. ${F[1]}` });
      fr.push({ k: r.at, hit: true, f: r.f, end: true, say: `Main defences: ${F[2]}` });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      stages(z, ST, 20, ST.map((_, i) => i === f.k ? (f.hit ? 'hit' : 'cur') : i < f.k ? 'ok' : ''));
      const fams = Object.keys(FAM), w = (z.W - 32 - 4 * 10) / 5;
      fams.forEach((k, i) => {
        const on = f.f === k, x = 16 + i * (w + 10);
        MLZ.rr(z.g, x, 104, w, 34, 17, { fill: on ? c.red : c.surf, stroke: on ? c.ink : c.line, w: 1.2 });
        D.text(z.g, FAM[k][0], x + w / 2, 125, { a: 'center', s: 12, b: true, c: on ? '#fff' : c.ink2 });
      });
      if (f.f) panel(z, 16, 152, z.W - 32, 92, FAM[f.f][0], f.end ? 'Defend with: ' + FAM[f.f][2] : FAM[f.f][1], f.end ? 'green' : 'red');
      if (f.end) { banner(z, z.H - 42, 'Name the family, then pick its defences', true); face(z, z.W - 40, z.H - 66, 13, 'happy'); }
    }
  });
})();

/* =====================================================================================================
   Foundations 2.1  Evidence for the seven NIST characteristics of trustworthy AI
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, face } = CYP;
  const CH = [['acc', 'Valid and reliable', 'accuracy tested on fresh data'], ['haz', 'Safe', 'a hazard review and a safe fallback'],
    ['red', 'Secure and resilient', 'a threat model and red team test'], ['own', 'Accountable and transparent', 'a named owner and a notice to users'],
    ['why', 'Explainable and interpretable', 'reasons shown with each decision'], ['priv', 'Privacy enhanced', 'data minimised and deleted on time'],
    ['fair', 'Fair, harmful bias managed', 'error rates compared across groups']];
  trace('asprinciple', {
    title: 'Is this loan model trustworthy? Evidence for each NIST characteristic',
    sub: 'Tick the practices the team really did. The trace checks the seven characteristics one by one and marks each green when there is evidence, red when there is a gap.',
    W: 660, H: 380,
    params: CH.map(([k, n, e], i) => ({ k, label: e[0].toUpperCase() + e.slice(1), type: 'check', v: i < 3 })),
    tips: [
      { t: 'Play it. Only the technical checks were done.', play: true },
      { t: 'Add fairness testing and explanations. Watch two gaps close.', set: { fair: true, why: true }, play: true },
      { t: 'Tick everything for a full score.', set: { acc: true, haz: true, red: true, own: true, why: true, priv: true, fair: true }, play: true }
    ],
    frames(p) {
      const fr = [{ n: 0, say: 'A bank wants to launch a loan approval model. We check the seven characteristics of trustworthy AI from the NIST AI Risk Management Framework.' }];
      CH.forEach(([k, n, e], i) => fr.push({ n: i + 1, say: p[k] ? `<b>${n}</b>: evidence found (${e}).` : `<b>${n}</b>: gap. Nobody did ${e}.` }));
      const ok = CH.filter(([k]) => p[k]).length;
      fr.push({ n: 7, end: true, ok, say: ok === 7 ? 'All seven have evidence. The model can go to the approval board.' : `${ok} of 7 have evidence. Close the ${7 - ok} gap${7 - ok > 1 ? 's' : ''} before launch, or write down who accepts the risk.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      CH.forEach(([k, n, e], i) => {
        const y = 14 + i * 38, done = i < f.n, on = !!z.p[k];
        MLZ.rr(z.g, 16, y, z.W - 32, 32, 8, { fill: !done ? c.surf : on ? CYP.tint(z, 'green', 0.28) : CYP.tint(z, 'red', 0.28), stroke: i === f.n - 1 ? c.cv : c.line, w: i === f.n - 1 ? 2.2 : 1.2 });
        D.text(z.g, n, 30, y + 21, { s: 13, b: true, c: c.ink });
        if (done) D.text(z.g, on ? 'evidence' : 'gap', z.W - 30, y + 21, { a: 'right', s: 12.5, b: true, c: on ? c.green : c.red });
      });
      if (f.end) { banner(z, z.H - 42, `${f.ok} of 7 characteristics have evidence`, f.ok === 7); face(z, z.W - 40, z.H - 74, 12, f.ok === 7 ? 'happy' : 'sad'); }
    }
  });
})();

/* =====================================================================================================
   Foundations 2.2  STRIDE on a data flow diagram of a RAG assistant with an email tool
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, face } = CYP;
  const ZONES = [['Internet', 16, 170], ['Your company', 196, 268], ['Model vendor', 474, 170]];
  const N = {
    user: ['User', 0, 60], web: ['Web page', 0, 150], app: ['App', 1, 60], vdb: ['Vector DB', 1, 150], tool: ['Send email tool', 1, 240], llm: ['LLM', 2, 60]
  };
  const FLOWS = [['user', 'app'], ['web', 'app'], ['app', 'llm'], ['app', 'vdb'], ['app', 'tool']];
  const T = {
    user: { S: 'someone logs in as another user: strong login and MFA', R: 'a user denies sending a request: keep logs' },
    web: { T: 'the page hides instructions for the model: treat it as data and spotlight it', I: 'the page tricks the model into leaking: output checks' },
    app: { T: 'prompt injection changes the plan: isolate untrusted text', D: 'floods of huge prompts: rate limits and token caps', R: 'no record of what happened: tamper evident logs' },
    vdb: { I: 'returns files the user may not see: filter by permission', T: 'poisoned documents planted: check sources and sign' },
    tool: { E: 'injected text makes the agent send email: approval and allow lists', R: 'no proof who sent it: log every tool call' },
    llm: { I: 'repeats secrets from the system prompt: never put secrets there', D: 'very long outputs or loops: max tokens and step limits' }
  };
  const L = { S: 'Spoofing', T: 'Tampering', R: 'Repudiation', I: 'Info disclosure', D: 'Denial of service', E: 'Elevation' };
  const pos = (z, k) => { const [n, zi, y] = N[k], Z = ZONES[zi]; return { x: Z[1] + Z[2] / 2 - 60, y, w: 120, h: 40, n }; };
  trace('asstride', {
    title: 'STRIDE on a real data flow diagram',
    sub: 'A RAG assistant that reads web pages and can send email. Pick a part. The trace walks the six STRIDE letters for it, marks the ones that apply and gives one defence for each. Arrows crossing a dashed zone line are where checks go.',
    W: 660, H: 400,
    params: [{ k: 'part', label: 'Part to model', type: 'select', v: 'web', opts: Object.entries(N).map(([k, v]) => [k, v[0]]) }],
    tips: [
      { t: 'Play the web page: it is outside input that reaches the model.', play: true },
      { t: 'The email tool: elevation of privilege is the big one.', set: { part: 'tool' }, play: true },
      { t: 'The vector database: who may see which file?', set: { part: 'vdb' }, play: true }
    ],
    frames(p) {
      const t = T[p.part], fr = [{ k: -1, say: `We model the part <b>${N[p.part][0]}</b>. First look at its zone and the arrows that touch it.` }];
      'STRIDE'.split('').forEach((l, i) => fr.push({ k: i, l, hit: !!t[l], say: t[l] ? `<b>${L[l]}</b> applies: ${t[l]}.` : `<b>${L[l]}</b>: not a main threat for this part.` }));
      const n = Object.keys(t).length;
      fr.push({ k: 6, end: true, say: `${n} STRIDE threats apply to ${N[p.part][0]}, each with a defence and an owner to add to the list.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      ZONES.forEach(([n, x, w]) => { MLZ.rr(z.g, x, 10, w, 280, 12, { fill: c.surf, stroke: c.line, w: 1.2, dash: [6, 4] }); D.text(z.g, n, x + w / 2, 30, { a: 'center', s: 12, b: true, c: c.ink2 }); });
      FLOWS.forEach(([a, b]) => { const A = pos(z, a), B = pos(z, b);
        const ax = A.x + A.w, ay = A.y + A.h / 2, bx = B.x < A.x ? B.x + B.w : B.x, by = B.y + B.h / 2;
        if (a === 'app' && (b === 'vdb' || b === 'tool')) D.arrow(z.g, A.x + 60, A.y + A.h, B.x + 60, B.y, c.line, 1.5);
        else D.arrow(z.g, ax, ay, bx, by, N[a][1] !== N[b][1] ? c.red : c.line, N[a][1] !== N[b][1] ? 2 : 1.5); });
      Object.keys(N).forEach(k => { const P = pos(z, k), on = k === z.p.part;
        MLZ.box(z, P.x, P.y, P.w, P.h, P.n, { fill: on ? CYP.tint(z, 'blue', 0.3) : c.bg, stroke: on ? c.cv : c.line, w: on ? 2.4 : 1.3, b: true, s: 12.5 }); });
      const w = (z.W - 32 - 50) / 6;
      'STRIDE'.split('').forEach((l, i) => { const x = 16 + i * (w + 10), done = i <= f.k, hit = done && T[z.p.part][l];
        MLZ.rr(z.g, x, 302, w, 30, 15, { fill: !done ? c.surf : hit ? c.red : CYP.tint(z, 'green', 0.3), stroke: c.line, w: 1 });
        D.text(z.g, L[l], x + w / 2, 322, { a: 'center', s: MLZ.fit(z.g, L[l], w - 8, 11.5, { b: true }), b: true, c: hit ? '#fff' : c.ink }); });
      if (f.end) banner(z, z.H - 42, 'Every threat gets a defence and an owner', true);
    }
  });
})();
