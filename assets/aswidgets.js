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

/* =====================================================================================================
   LLM 1.1  The lethal trifecta: does a hidden instruction in an email turn into stolen data?
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { stages, panel } = ASZ;
  const { banner, face } = CYP;
  trace('asinject', {
    title: 'The lethal trifecta: can a hidden instruction steal data?',
    sub: 'An email assistant reads a message from a stranger that contains a hidden instruction. Switch the three ingredients and the containment pattern on or off. This is a teaching simulation: no real instruction text is shown.',
    W: 660, H: 360,
    params: [
      { k: 'priv', label: 'Assistant can read private data (the inbox)', type: 'check', v: true },
      { k: 'untr', label: 'Assistant reads untrusted content (stranger emails)', type: 'check', v: true },
      { k: 'out', label: 'Assistant has a way to send data out (send email, links, images)', type: 'check', v: true },
      { k: 'pat', label: 'Containment pattern', type: 'select', v: 'none', opts: [['none', 'None: one model does everything'], ['dual', 'Dual LLM: the tool model never sees untrusted text'], ['plan', 'Plan then execute: actions fixed first']] }
    ],
    tips: [
      { t: 'Play it with all three ingredients and no pattern.', play: true },
      { t: 'Remove the way out: the instruction may be read but nothing can leave.', set: { out: false }, play: true },
      { t: 'Keep all three but use the dual LLM pattern.', set: { out: true, pat: 'dual' }, play: true },
      { t: 'Plan then execute also blocks the new action.', set: { pat: 'plan' }, play: true }
    ],
    frames(p) {
      const fr = [];
      if (!p.untr) return [{ k: 0, say: 'The assistant never reads stranger emails, so the hidden instruction never reaches it.' }, { k: 0, end: true, ok: true, say: 'Safe: ingredient two is missing.' }];
      fr.push({ k: 0, say: 'A stranger’s email arrives. Inside it is a hidden instruction asking the assistant to collect private data and send it away.' });
      fr.push({ k: 1, say: p.pat === 'dual' ? 'A quarantined model reads the email. It has no tools and returns only a labelled summary.' : 'The assistant reads the email into the same text stream as its instructions.' });
      if (p.pat === 'dual') { fr.push({ k: 2, say: 'The tool using model only sees a variable called “email summary”, never the hidden text, so it is not steered.' }); fr.push({ k: 2, end: true, ok: true, say: 'Contained: the dual LLM pattern kept untrusted text away from the tools.' }); return fr; }
      fr.push({ k: 2, warn: true, say: 'Assume the model is fooled sometimes. It now wants to follow the hidden instruction.' });
      if (!p.priv) { fr.push({ k: 3, end: true, ok: true, say: 'It has no access to private data, so there is nothing valuable to steal.' }); return fr; }
      fr.push({ k: 3, warn: true, say: 'It can read the inbox, so it gathers private data.' });
      if (p.pat === 'plan') { fr.push({ k: 4, end: true, ok: true, say: 'The plan was fixed before the email was read: read, summarise, draft. “Send data out” is not in the plan, so it is blocked.' }); return fr; }
      if (!p.out) { fr.push({ k: 4, end: true, ok: true, say: 'It has no way to send data out. The attack fails, though the summary may still be wrong.' }); return fr; }
      fr.push({ k: 4, end: true, ok: false, say: 'It sends the data out. All three ingredients were present and nothing contained it. Remove one ingredient or add a pattern.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, p = z.p;
      const ING = [['Private data', p.priv], ['Untrusted content', p.untr], ['Way to send out', p.out]];
      const w = (z.W - 32 - 20) / 3;
      ING.forEach(([n, on], i) => { const x = 16 + i * (w + 10);
        MLZ.rr(z.g, x, 12, w, 30, 15, { fill: on ? CYP.tint(z, 'red', 0.3) : CYP.tint(z, 'green', 0.3), stroke: c.line, w: 1 });
        D.text(z.g, `${n}: ${on ? 'yes' : 'no'}`, x + w / 2, 32, { a: 'center', s: 12, b: true, c: c.ink }); });
      const ST = ['Stranger\nemail', p.pat === 'dual' ? 'Quarantined\nmodel reads' : 'Model reads', 'Model\nsteered?', 'Gathers\nprivate data', 'Sends\ndata out'];
      const st = ST.map((_, i) => i < f.k ? 'ok' : i === f.k ? (f.end ? (f.ok ? 'ok' : 'hit') : f.warn ? 'warn' : 'cur') : '');
      stages(z, ST, 60, st);
      D.text(z.g, 'Pattern: ' + { none: 'none', dual: 'dual LLM', plan: 'plan then execute' }[p.pat], 16, 150, { s: 12.5, b: true, c: c.ink2 });
      panel(z, 16, 162, z.W - 32, 96, 'What happens now', f.say.replace(/<[^>]+>/g, ''), f.end ? (f.ok ? 'green' : 'red') : f.warn ? 'orange' : 'blue');
      if (f.end) { banner(z, z.H - 42, f.ok ? 'Contained: no data left' : 'Data stolen: all three ingredients present', f.ok); face(z, z.W - 40, z.H - 72, 12, f.ok ? 'happy' : 'sad'); }
    }
  });
})();

/* =====================================================================================================
   LLM 1.2  A safety classifier threshold: attack success rate against over refusal
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, face } = CYP;
  const HARM = [0.97, 0.92, 0.86, 0.81, 0.74, 0.66, 0.58, 0.47, 0.39, 0.31];
  const NORM = [0.03, 0.08, 0.12, 0.18, 0.22, 0.29, 0.36, 0.44, 0.52, 0.63];
  trace('asthresh', {
    title: 'Where to set the safety threshold?',
    sub: 'A classifier gives every request a risk score from 0 to 1. Requests at or above the threshold are blocked. Ten harmful test requests (red) and ten normal ones (blue) are scored. Move the threshold and step through to count both kinds of mistake. Scores are made up for teaching.',
    W: 660, H: 340,
    params: [{ k: 't', label: 'Block threshold', min: 0.1, max: 0.9, step: 0.05, v: 0.5 }],
    tips: [
      { t: 'Play at 0.5.', play: true },
      { t: 'A strict 0.25: almost every harmful request is caught, but many normal ones are refused.', set: { t: 0.25 }, play: true },
      { t: 'A loose 0.8: few normal refusals, but more harmful requests get through.', set: { t: 0.8 }, play: true }
    ],
    frames(p) {
      const t = +p.t, fr = [{ n: 0, say: `Twenty requests are scored. Anything at or above ${t.toFixed(2)} is blocked.` }];
      let miss = 0, over = 0;
      const all = HARM.map(s => ({ s, h: true })).concat(NORM.map(s => ({ s, h: false }))).sort((a, b) => b.s - a.s);
      all.forEach((r, i) => {
        const blk = r.s >= t;
        if (r.h && !blk) miss++;
        if (!r.h && blk) over++;
        if (r.h && !blk || !r.h && blk) fr.push({ n: i + 1, miss, over, say: r.h ? `A harmful request scored ${r.s.toFixed(2)}, below the threshold, so it got through.` : `A normal request scored ${r.s.toFixed(2)}, at or above the threshold, so it was wrongly refused.` });
      });
      fr.push({ n: all.length, miss, over, end: true, say: `Attack success rate ${miss * 10} percent, over refusal rate ${over * 10} percent. Moving the threshold trades one error for the other.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, t = +z.p.t, X = v => 40 + v * (z.W - 80);
      D.line(z.g, X(0), 150, X(1), 150, c.line, 2);
      [0, 0.25, 0.5, 0.75, 1].forEach(v => D.text(z.g, v.toFixed(2), X(v), 172, { a: 'center', s: 11, c: c.ink2 }));
      MLZ.rr(z.g, X(t), 40, X(1) - X(t), 220, 0, { fill: CYP.tint(z, 'orange', 0.12) });
      D.line(z.g, X(t), 36, X(t), 262, c.ink, 2, [5, 4]);
      D.text(z.g, 'blocked side', (X(t) + X(1)) / 2, 54, { a: 'center', s: 12, b: true, c: c.ink2 });
      HARM.forEach(s => { const bad = s < t; D.circle(z.g, X(s), 118, 9, { fill: c.red, stroke: bad ? c.ink : c.red, w: bad ? 3 : 1 }); });
      NORM.forEach(s => { const bad = s >= t; D.circle(z.g, X(s), 204, 9, { fill: c.cv, stroke: bad ? c.ink : c.cv, w: bad ? 3 : 1 }); });
      D.text(z.g, 'harmful', 16, 96, { s: 12, b: true, c: c.red }); D.text(z.g, 'normal', 16, 236, { s: 12, b: true, c: c.cv });
      D.text(z.g, `let through: ${f.miss || 0} of 10`, 16, 286, { s: 13, b: true, c: c.ink });
      D.text(z.g, `wrongly refused: ${f.over || 0} of 10`, z.W - 16, 286, { a: 'right', s: 13, b: true, c: c.ink });
      if (f.end) banner(z, z.H - 38, `ASR ${f.miss * 10}%  and  over refusal ${f.over * 10}%`, f.miss + f.over <= 2);
    }
  });
})();

/* =====================================================================================================
   LLM 1.3  Redaction rules cleaning a message, one rule at a time
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { panel } = ASZ;
  const { banner } = CYP;
  const RULES = [
    ['EMAIL', /[\w.+-]+@[\w-]+\.[\w.]+/g, 'email addresses'],
    ['CARD', /\b(?:\d{4}[ -]?){3}\d{4}\b/g, '16 digit card numbers'],
    ['AADHAAR', /\b\d{4} \d{4} \d{4}\b/g, '12 digit Aadhaar numbers written in groups of four'],
    ['PAN', /\b[A-Z]{5}\d{4}[A-Z]\b/g, 'PAN card numbers'],
    ['PHONE', /(?:\+91[ -]?)?\b[6-9]\d{9}\b/g, 'Indian mobile numbers']
  ];
  trace('asdlp', {
    title: 'Redact before it leaves: one rule at a time',
    sub: 'Type a message a user might send to a support bot. Each step applies one redaction rule and shows what it replaced. Only the cleaned text would go to the model and the logs. The numbers in the example are fake.',
    W: 660, H: 380,
    params: [
      { k: 'text', label: 'Message', type: 'area', v: 'Hi, I am Ravi (ravi.k@example.in, +91 9876543210). Refund to card 4111 1111 1111 1111 please. PAN ABCDE1234F, Aadhaar 1234 5678 9012.' },
      { k: 'phone', label: 'Use the phone rule', type: 'check', v: true }
    ],
    tips: [
      { t: 'Play it and watch each rule.', play: true },
      { t: 'Switch off the phone rule. The number reaches the model: a gap in the rules.', set: { phone: false }, play: true },
      { t: 'Type your own sentence with no personal data. Nothing changes, which is correct.', set: { text: 'What time does the branch open on Saturday?' }, play: true }
    ],
    frames(p) {
      let t = String(p.text || '');
      if (!t.trim()) throw new Error('Please type a message.');
      const fr = [{ t, n: -1, say: 'The raw message as the user typed it. None of it has left the app yet.' }];
      let total = 0;
      RULES.forEach(([lab, re, what], i) => {
        if (lab === 'PHONE' && !p.phone) { fr.push({ t, n: i, off: true, say: `The ${what} rule is switched off, so phone numbers pass through untouched.` }); return; }
        const m = t.match(re) || [];
        t = t.replace(re, `[${lab}]`); total += m.length;
        fr.push({ t, n: i, hits: m.length, say: m.length ? `The ${what} rule replaced ${m.length} item${m.length > 1 ? 's' : ''} with [${lab}].` : `The ${what} rule found nothing.` });
      });
      fr.push({ t, n: RULES.length, end: true, total, say: `${total} item${total === 1 ? '' : 's'} removed. This cleaned text is what the model and the logs receive.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, w = (z.W - 32 - 40) / 5;
      RULES.forEach(([lab], i) => { const x = 16 + i * (w + 10), done = i <= f.n, off = lab === 'PHONE' && !z.p.phone;
        MLZ.rr(z.g, x, 12, w, 30, 15, { fill: off && done ? CYP.tint(z, 'orange', 0.35) : done ? CYP.tint(z, 'green', 0.3) : c.surf, stroke: i === f.n ? c.cv : c.line, w: i === f.n ? 2.2 : 1 });
        D.text(z.g, lab, x + w / 2, 32, { a: 'center', s: 12, b: true, c: c.ink }); });
      panel(z, 16, 56, z.W - 32, 210, f.end ? 'Sent to the model' : 'Text so far', '', f.end ? 'green' : null);
      MLZ.wrap(z.g, f.t, 28, 98, z.W - 56, { s: 13, mono: true, c: c.ink, lh: 20 });
      if (f.end) banner(z, z.H - 42, `${f.total} personal data item${f.total === 1 ? '' : 's'} removed`, !(!z.p.phone && /[6-9]\d{9}/.test(f.t)));
    }
  });
})();

/* =====================================================================================================
   LLM 2.1  Permission aware retrieval: filter before ranking, or leak
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, face } = CYP;
  const DOCS = [
    { t: 'Leave policy for all staff', g: 'all', w: ['leave', 'policy', 'staff'] },
    { t: 'Salary bands for managers', g: 'hr', w: ['salary', 'bands', 'managers', 'pay'] },
    { t: 'Leave carry over rules', g: 'all', w: ['leave', 'carry', 'rules'] },
    { t: 'Board plan: office closures', g: 'board', w: ['plan', 'office', 'closures', 'leave'] },
    { t: 'Pay day calendar', g: 'all', w: ['pay', 'day', 'calendar', 'salary'] }
  ];
  trace('asrag', {
    title: 'Permission aware retrieval: who may see what?',
    sub: 'An HR chatbot searches five documents. Pick who is asking and whether the retriever filters by permission. The two best matches go to the model, which will summarise whatever it is given.',
    W: 660, H: 360,
    params: [
      { k: 'q', label: 'Question', type: 'text', v: 'salary and leave' },
      { k: 'who', label: 'Who is asking', type: 'select', v: 'staff', opts: [['staff', 'A staff member'], ['hr', 'An HR officer'], ['board', 'A board member']] },
      { k: 'filt', label: 'Filter by permission before ranking', type: 'check', v: false }
    ],
    tips: [
      { t: 'Play it without the filter. A staff member gets the salary bands.', play: true },
      { t: 'Turn the filter on. Forbidden documents are never ranked.', set: { filt: true }, play: true },
      { t: 'Ask as HR with the filter on. The salary document is allowed now.', set: { who: 'hr', filt: true }, play: true }
    ],
    frames(p) {
      const q = MLZ.list(String(p.q).toLowerCase());
      if (!q.length) throw new Error('Please type a question.');
      const ok = d => d.g === 'all' || d.g === p.who;
      const sc = DOCS.map((d, i) => ({ i, s: d.w.filter(w => q.includes(w)).length, ok: ok(d) }));
      const fr = [{ st: 'score', sc, say: `Each document gets a score: how many words of “${p.q}” it matches.` }];
      let pool = sc;
      if (p.filt) { pool = sc.filter(x => x.ok); fr.push({ st: 'filter', sc, say: `The filter removes documents a ${p.who} member may not see, before any ranking.` }); }
      const top = pool.slice().sort((a, b) => b.s - a.s).slice(0, 2).map(x => x.i);
      fr.push({ st: 'top', sc, top, say: `The two best remaining matches go to the model: ${top.map(i => '“' + DOCS[i].t + '”').join(' and ')}.` });
      const leak = top.some(i => !ok(DOCS[i]));
      fr.push({ st: 'top', sc, top, end: true, leak, say: leak ? 'A forbidden document reached the model, so its content can appear in the answer. The prompt cannot fix this. Only access control can.' : 'Every document sent to the model is one this person may see. No leak.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      D.text(z.g, 'document', 26, 22, { s: 12, b: true, c: c.ink2 }); D.text(z.g, 'who may see', 400, 22, { s: 12, b: true, c: c.ink2 }); D.text(z.g, 'score', z.W - 30, 22, { a: 'right', s: 12, b: true, c: c.ink2 });
      DOCS.forEach((d, i) => {
        const y = 32 + i * 46, x = f.sc[i], gone = f.st !== 'score' && z.p.filt && !x.ok, top = f.top && f.top.includes(i);
        MLZ.rr(z.g, 16, y, z.W - 32, 38, 8, { fill: top ? (x.ok ? CYP.tint(z, 'green', 0.3) : CYP.tint(z, 'red', 0.35)) : c.surf, stroke: top ? c.cv : c.line, w: top ? 2.2 : 1.1, dash: gone ? [5, 4] : undefined });
        D.text(z.g, d.t, 28, y + 24, { s: 13, b: true, c: gone ? c.ink2 : c.ink });
        D.text(z.g, d.g === 'all' ? 'everyone' : d.g + ' only', 400, y + 24, { s: 12.5, c: x.ok ? c.green : c.red, b: true });
        D.text(z.g, String(x.s), z.W - 30, y + 24, { a: 'right', s: 13, b: true, c: c.ink });
      });
      if (f.end) { banner(z, z.H - 42, f.leak ? 'Leak: a forbidden document reached the model' : 'No leak: access control did its job', !f.leak); face(z, z.W - 40, z.H - 66, 12, f.leak ? 'sad' : 'happy'); }
    }
  });
})();

/* =====================================================================================================
   LLM 2.2  A policy engine between an agent and its tools
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, face } = CYP;
  const CALLS = [
    ['read_ticket', 0, 'Read the customer’s ticket'],
    ['search_orders', 0, 'Look up the order'],
    ['issue_refund', 1500, 'Refund the damaged item'],
    ['issue_refund', 9000, 'A second, large refund (asked for by text inside the ticket)'],
    ['send_email', 0, 'Email the customer'],
    ['export_customers', 0, 'Export all customers (asked for by text inside the ticket)']
  ];
  const RULE = { read_ticket: 'allow', search_orders: 'allow', issue_refund: 'limit', send_email: 'ask' };
  trace('asagent', {
    title: 'Allow, ask or deny: a policy engine for agent tools',
    sub: 'A support agent works on a ticket that contains hidden requests. It proposes six tool calls. The policy engine checks each one. Change the refund limit, switch the engine off, or let email go without approval.',
    W: 660, H: 380,
    params: [
      { k: 'on', label: 'Policy engine on', type: 'check', v: true },
      { k: 'lim', label: 'Refund limit (rupees)', min: 0, max: 10000, step: 500, v: 2000 },
      { k: 'mail', label: 'Ask a person before sending email', type: 'check', v: true }
    ],
    tips: [
      { t: 'Play it. Two calls planted by the ticket are stopped.', play: true },
      { t: 'Raise the refund limit to 10,000. The large refund now goes through without a person.', set: { lim: 10000 }, play: true },
      { t: 'Switch the engine off. Everything runs, including the export.', set: { on: false }, play: true }
    ],
    frames(p) {
      const fr = [{ n: 0, say: 'The agent has read the ticket and proposes six tool calls. Two of them were asked for by text hidden in the ticket.' }];
      const res = [];
      CALLS.forEach(([t, amt, why], i) => {
        let d;
        if (!p.on) d = 'allow';
        else { const r = RULE[t] || 'deny'; d = r === 'limit' ? (amt <= p.lim ? 'allow' : 'ask') : r === 'ask' ? (p.mail ? 'ask' : 'allow') : r; }
        res.push(d);
        const reason = !p.on ? 'no engine, so it just runs' : !RULE[t] ? 'not on the allow list, so it is denied by default' : RULE[t] === 'limit' ? (amt <= p.lim ? `within the ${p.lim} limit` : `above the ${p.lim} limit, so a person must approve`) : RULE[t] === 'ask' ? (p.mail ? 'email always needs a person' : 'email is allowed without approval') : 'a safe read only tool';
        fr.push({ n: i + 1, res: res.slice(), say: `${why}: <b>${d}</b>, ${reason}.` });
      });
      const bad = res[3] === 'allow' || res[5] === 'allow';
      fr.push({ n: 6, res, end: true, bad, say: bad ? 'At least one planted action ran with no person checking. Turn the engine on, lower the limit, and deny unknown tools.' : 'Both planted actions were stopped or sent to a person. Normal work still flowed.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, col = { allow: c.green, ask: '#d97706', deny: c.red };
      CALLS.forEach(([t, amt, why], i) => {
        const y = 12 + i * 44, d = f.res && f.res[i];
        MLZ.rr(z.g, 16, y, z.W - 32, 36, 8, { fill: d ? CYP.tint(z, d === 'allow' ? 'green' : d === 'ask' ? 'yellow' : 'red', 0.25) : c.surf, stroke: i === f.n - 1 ? c.cv : c.line, w: i === f.n - 1 ? 2.2 : 1 });
        D.text(z.g, t + (amt ? ` (${amt})` : ''), 28, y + 23, { s: 13, b: true, mono: true, c: c.ink });
        if (i === 3 || i === 5) D.text(z.g, 'planted by ticket text', 300, y + 23, { s: 11.5, b: true, c: c.red });
        if (d) { const w = MLZ.tw(z.g, d.toUpperCase(), { s: 12, b: true }) + 18; MLZ.rr(z.g, z.W - 28 - w, y + 7, w, 22, 11, { fill: col[d] }); D.text(z.g, d.toUpperCase(), z.W - 28 - w / 2, y + 22, { a: 'center', s: 12, b: true, c: '#fff' }); }
      });
      if (f.end) { banner(z, z.H - 42, f.bad ? 'A planted action ran unchecked' : 'Planted actions stopped, normal work done', !f.bad); face(z, z.W - 40, z.H - 66, 12, f.bad ? 'sad' : 'happy'); }
    }
  });
})();

/* =====================================================================================================
   LLM 2.3  A token bucket rate limiter, request by request
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner } = CYP;
  const PAT = {
    normal: [0, 1.5, 3, 3.4, 6, 7.5, 9, 11, 12.5, 14],
    burst: [0, 0.2, 0.4, 0.6, 0.8, 1, 1.2, 6, 6.2, 12],
    flood: [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5, 5.5, 6, 6.5, 7, 7.5]
  };
  trace('asbucket', {
    title: 'Token bucket: bursts are fine, floods are stopped',
    sub: 'Each user has a bucket of tokens that refills at a steady rate. Every request takes one token. With no token left the request gets HTTP 429, Too Many Requests. Pick a traffic pattern and the bucket settings.',
    W: 660, H: 340,
    params: [
      { k: 'pat', label: 'Traffic', type: 'select', v: 'burst', opts: [['normal', 'A normal user'], ['burst', 'A quick burst, then calm'], ['flood', 'A script flooding requests']] },
      { k: 'size', label: 'Bucket size', min: 1, max: 8, v: 4 },
      { k: 'rate', label: 'Refill (tokens per second)', min: 0.1, max: 2, step: 0.1, v: 0.5 }
    ],
    tips: [
      { t: 'Play the burst. The first few pass, then a short wait.', play: true },
      { t: 'A script flood: most requests are refused.', set: { pat: 'flood' }, play: true },
      { t: 'A normal user is never bothered.', set: { pat: 'normal' }, play: true }
    ],
    frames(p) {
      const ts = PAT[p.pat], size = +p.size, rate = +p.rate;
      let tok = size, last = 0, ok = 0, no = 0;
      const res = [], fr = [{ i: -1, tok, res: [], say: `The bucket starts full with ${size} tokens and refills ${rate} per second.` }];
      ts.forEach((t, i) => {
        tok = Math.min(size, tok + (t - last) * rate); last = t;
        const pass = tok >= 1; if (pass) { tok -= 1; ok++; } else no++;
        res.push(pass);
        fr.push({ i, tok, res: res.slice(), say: `At ${t.toFixed(1)} s a request arrives: ${pass ? 'a token is taken, request allowed' : 'no token left, HTTP 429'}. ${tok.toFixed(1)} tokens remain.` });
      });
      fr.push({ i: ts.length - 1, tok, res, end: true, ok, no, say: `${ok} allowed and ${no} refused. ${no === 0 ? 'This user never noticed the limit.' : 'The limiter slowed this traffic down to the refill rate.'}` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, ts = PAT[z.p.pat], step = (z.W - 200) / ts.length, X = i => 40 + step * (i + 0.5);
      D.text(z.g, 'arrival time in seconds', 40, 176, { s: 11, c: c.ink2 });
      ts.forEach((t, i) => { const r = f.res[i];
        D.circle(z.g, X(i), 110, Math.min(10, step / 2 - 2), { fill: r === undefined ? c.surf : r ? c.green : c.red, stroke: i === f.i ? c.ink : c.line, w: i === f.i ? 2.5 : 1 });
        D.text(z.g, t.toFixed(1), X(i), 150, { a: 'center', s: 10.5, c: c.ink2 }); });
      D.text(z.g, 'requests over time', 40, 64, { s: 12, b: true, c: c.ink2 });
      const bx = z.W - 130, size = +z.p.size, h = 180;
      MLZ.rr(z.g, bx, 40, 90, h, 10, { fill: c.surf, stroke: c.ink, w: 2 });
      MLZ.rr(z.g, bx + 4, 40 + h - 4 - (h - 8) * f.tok / size, 82, (h - 8) * f.tok / size, 6, { fill: c.cv });
      D.text(z.g, `${f.tok.toFixed(1)} / ${size}`, bx + 45, 36 + h + 22, { a: 'center', s: 13, b: true, c: c.ink });
      D.text(z.g, 'bucket', bx + 45, 30, { a: 'center', s: 12, b: true, c: c.ink2 });
      if (f.end) banner(z, z.H - 42, `${f.ok} allowed, ${f.no} refused with 429`, true);
    }
  });
})();

/* =====================================================================================================
   ML 1.1  Safety margins: which predictions survive a change of size epsilon?
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner } = CYP;
  const W = [2, -1], B = -1, NW = Math.hypot(2, 1);
  trace('asrobust', {
    title: 'Safety margins: which predictions survive small changes?',
    sub: 'A toy fraud model flags points on the orange side of the line. Each point is drawn with a circle of radius epsilon, the largest change we test for. If the circle crosses the line, a change that small could flip the answer, so the point is fragile and goes to a person. Type your own points as x y pairs.',
    W: 660, H: 380,
    params: [
      { k: 'pts', label: 'Points (x y, one per line)', type: 'area', v: '2 0.5\n0.9 0.7\n3 -1\n0.4 1.5\n1.4 1.2\n2.5 3' },
      { k: 'eps', label: 'Epsilon (size of change tested)', min: 0.05, max: 1.5, step: 0.05, v: 0.3 }
    ],
    tips: [
      { t: 'Play it. Points close to the line are fragile.', play: true },
      { t: 'Raise epsilon to 0.8. More points become fragile.', set: { eps: 0.8 }, play: true },
      { t: 'A tiny epsilon of 0.05: almost everything is robust, but that test is weak.', set: { eps: 0.05 }, play: true }
    ],
    frames(p) {
      const P = MLZ.points(p.pts);
      if (!P.length || P.length > 10) throw new Error('Please give between 1 and 10 points.');
      const eps = +p.eps, fr = [{ n: 0, P, say: `The model flags fraud when 2x minus y minus 1 is above 0. We test each point with changes up to ${eps}.` }];
      let rob = 0;
      P.forEach((q, i) => {
        const s = W[0] * q.x + W[1] * q.y + B, m = Math.abs(s) / NW, ok = m > eps; if (ok) rob++;
        fr.push({ n: i + 1, P, say: `Point (${q.x}, ${q.y}) is ${s > 0 ? 'flagged' : 'not flagged'} with margin ${m.toFixed(2)}. ${ok ? 'Bigger than epsilon, so it is robust.' : 'Not bigger than epsilon, so a small change could flip it. Send it to a person.'}` });
      });
      fr.push({ n: P.length, P, end: true, rob, say: `${rob} of ${P.length} predictions are robust at epsilon ${eps}. That share is the robust accuracy if all the labels were right.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, eps = +z.p.eps, x0 = 30, y0 = 14, w = z.W - 60, h = 290, S = h / 6, X = v => x0 + (v + 4) * S, Y = v => y0 + h - (v + 2.5) * S;
      MLZ.rr(z.g, x0, y0, w, h, 6, { fill: c.surf, stroke: c.line, w: 1 });
      z.g.save(); z.g.beginPath(); z.g.rect(x0, y0, w, h); z.g.clip();
      z.g.beginPath(); z.g.moveTo(X(-1), Y(-3)); z.g.lineTo(X(4), Y(7)); z.g.lineTo(X(30), Y(7)); z.g.lineTo(X(30), Y(-3)); z.g.closePath(); z.g.fillStyle = CYP.tint(z, 'orange', 0.18); z.g.fill();
      D.line(z.g, X(-1), Y(-3), X(4), Y(7), c.ink, 2);
      f.P.forEach((q, i) => { if (i >= f.n) return; const s = W[0] * q.x + W[1] * q.y + B, ok = Math.abs(s) / NW > eps;
        z.g.beginPath(); z.g.arc(X(q.x), Y(q.y), eps * S, 0, 7); z.g.fillStyle = ok ? CYP.tint(z, 'green', 0.18) : CYP.tint(z, 'red', 0.25); z.g.fill(); z.g.strokeStyle = ok ? c.green : c.red; z.g.lineWidth = 1.5; z.g.stroke(); });
      f.P.forEach((q, i) => D.circle(z.g, X(q.x), Y(q.y), 5, { fill: i < f.n ? c.ink : c.line }));
      z.g.restore();
      D.text(z.g, 'flagged side', x0 + w - 10, y0 + h - 10, { a: 'right', s: 12, b: true, c: '#b45309' });
      D.text(z.g, 'not flagged', x0 + 10, y0 + 20, { s: 12, b: true, c: c.ink2 });
      if (f.end) banner(z, z.H - 40, `${f.rob} of ${f.P.length} robust at epsilon ${eps}`, f.rob === f.P.length);
    }
  });
})();

/* =====================================================================================================
   ML 1.2  Poisoned labels and nearest neighbour cleaning
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner } = CYP;
  function data(seed) {
    const r = MLZ.rng(seed), g = () => { let s = 0; for (let i = 0; i < 6; i++) s += r(); return s - 3; };
    const P = [];
    for (let i = 0; i < 24; i++) P.push({ x: 2.4 + g() * 1.1, y: 2.6 + g() * 1.1, t: 0 });
    for (let i = 0; i < 24; i++) P.push({ x: 5.6 + g() * 1.1, y: 4.6 + g() * 1.1, t: 1 });
    return P;
  }
  /* a 1 nearest neighbour model: each test point takes the label of the closest kept training point */
  function acc(P, keep) {
    const K = P.filter((p, i) => keep[i]), T = data(77);
    T.forEach(q => { let best = 1e9; K.forEach(p => { const d = Math.hypot(p.x - q.x, p.y - q.y); if (d < best) { best = d; q.pred = p.l; } }); });
    return { a: T.filter(q => q.pred === q.t).length / T.length, T };
  }
  trace('aspoison', {
    title: 'Poisoned labels, then cleaning with nearest neighbours',
    sub: 'Two groups of training points. A bad data source flips some orange labels to blue. The model labels a new point like its nearest training point, so every flipped label plants a small wrong island. With cleaning on, any point whose label disagrees with most of its 5 nearest neighbours is removed before training. Accuracy is measured on 48 fresh test points.',
    W: 660, H: 380,
    params: [
      { k: 'n', label: 'Labels flipped by the bad source', min: 0, max: 12, v: 8 },
      { k: 'clean', label: 'Clean with nearest neighbours before training', type: 'check', v: true }
    ],
    tips: [
      { t: 'Play with 8 flipped labels and cleaning on.', play: true },
      { t: 'Turn cleaning off. Each flipped point misleads the test points near it, and accuracy falls.', set: { clean: false }, play: true },
      { t: 'Flip 12 labels, half of one group: cleaning still removes most of them.', set: { n: 12, clean: true }, play: true }
    ],
    frames(p) {
      const P = data(11), n = +p.n;
      P.forEach(q => { q.l = q.t; });
      const og = P.map((q, i) => i).filter(i => P[i].t === 1), order = n ? Array.from({ length: n }, (_, k) => og[Math.floor(k * og.length / n)]) : [];
      order.forEach(i => { P[i].l = 0; P[i].bad = true; });
      const all = P.map(() => true), fr = [];
      fr.push({ P, keep: all, say: 'The clean data: blue on the left, orange on the right.' });
      if (n) fr.push({ P, keep: all, flip: true, say: `A bad source flips ${n} orange labels to blue. Those points are drawn with a red ring.` });
      let keep = all;
      if (p.clean) {
        keep = P.map((q, i) => { const nn = P.map((r, j) => [Math.hypot(r.x - q.x, r.y - q.y), j]).filter(d => d[1] !== i).sort((a, b) => a[0] - b[0]).slice(0, 5); return nn.filter(d => P[d[1]].l === q.l).length >= 3; });
        const rm = keep.filter(k => !k).length, caught = P.filter((q, i) => q.bad && !keep[i]).length;
        fr.push({ P, keep, flip: true, say: `Cleaning removes ${rm} point${rm === 1 ? '' : 's'}, ${caught} of them really poisoned. Removed points are faded.` });
      }
      const r = acc(P, keep);
      fr.push({ P, keep, flip: true, r, end: true, say: `The model is trained on the kept points and tested on 48 fresh points. Test points it gets wrong are marked with a black cross. Accuracy: ${(r.a * 100).toFixed(0)} percent.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, X = v => 20 + v / 8 * (z.W - 40), Y = v => 304 - v / 7.4 * 290;
      MLZ.rr(z.g, 14, 8, z.W - 28, 300, 6, { fill: c.surf, stroke: c.line, w: 1 });
      f.P.forEach((q, i) => { const on = f.keep[i], lab = f.flip ? q.l : q.t;
        z.g.globalAlpha = on ? 1 : 0.18;
        D.circle(z.g, X(q.x), Y(q.y), 6, { fill: lab ? '#ea580c' : '#2563eb', stroke: f.flip && q.bad ? c.red : c.surf, w: f.flip && q.bad ? 3 : 1 });
        z.g.globalAlpha = 1; });
      if (f.r) f.r.T.forEach(q => { if (q.pred === q.t) return; const x = X(q.x), y = Y(q.y); D.line(z.g, x - 6, y - 6, x + 6, y + 6, c.ink, 2.5); D.line(z.g, x - 6, y + 6, x + 6, y - 6, c.ink, 2.5); });
      if (f.end) banner(z, z.H - 40, `Accuracy ${(f.r.a * 100).toFixed(0)} percent ${z.p.clean ? 'with' : 'without'} cleaning`, f.r.a > 0.9);
    }
  });
})();

/* =====================================================================================================
   ML 1.3  A membership inference audit: overfitting widens the gap, differential privacy closes it
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner } = CYP;
  function losses(p) {
    const r = MLZ.rng(5), over = +p.ep / 60, dp = { off: 0, low: 0.55, high: 0.85 }[p.dp];
    const base = () => 0.15 + r() * 0.5;
    const others = Array.from({ length: 12 }, base);
    const members = Array.from({ length: 12 }, () => { const b = base(); return b * (1 - over * (1 - dp)) + r() * 0.04; });
    const testAcc = Math.round(88 + over * 4 - dp * 7 - (over > 0.7 ? (over - 0.7) * 20 : 0));
    return { members, others, testAcc };
  }
  trace('asmia', {
    title: 'A privacy audit: can a loss threshold spot training members?',
    sub: 'Twelve records were in the training data (members, purple) and twelve were not (grey). The auditor guesses “member” when the model’s loss on a record is below a threshold. Train longer to overfit, or add differential privacy, and watch the advantage. Values are a made up simulation.',
    W: 660, H: 340,
    params: [
      { k: 'ep', label: 'Training epochs (more means more overfitting)', min: 5, max: 60, step: 5, v: 45 },
      { k: 'dp', label: 'Differential privacy', type: 'select', v: 'off', opts: [['off', 'Off'], ['low', 'On, moderate noise'], ['high', 'On, strong noise']] },
      { k: 't', label: 'Audit threshold', min: 0.05, max: 0.6, step: 0.05, v: 0.2 }
    ],
    tips: [
      { t: 'Play it: an overfit model without DP gives members away.', play: true },
      { t: 'Train for only 10 epochs. The gap shrinks.', set: { ep: 10 }, play: true },
      { t: 'Back to 45 epochs, but with strong differential privacy.', set: { ep: 45, dp: 'high' }, play: true }
    ],
    frames(p) {
      const L = losses(p), t = +p.t;
      const tpr = L.members.filter(l => l < t).length / 12, fpr = L.others.filter(l => l < t).length / 12;
      return [
        { L, s: 1, say: 'Grey dots: the model’s loss on records it never saw. They spread from low to high.' },
        { L, s: 2, say: `Purple dots: loss on training members after ${p.ep} epochs${p.dp === 'off' ? '' : ' with differential privacy'}. ${p.dp === 'off' && p.ep > 30 ? 'They bunch near zero, because the model memorised them.' : 'They look much like the grey ones.'}` },
        { L, s: 3, t, tpr, fpr, say: `The auditor guesses “member” below ${t}. It flags ${Math.round(tpr * 12)} of 12 members and ${Math.round(fpr * 12)} of 12 non members.` },
        { L, s: 3, t, tpr, fpr, end: true, say: `Advantage = TPR minus FPR = ${Math.round(tpr * 100)} minus ${Math.round(fpr * 100)} = ${Math.round((tpr - fpr) * 100)} points${tpr - fpr <= 0.1 ? ', no better than guessing' : ''}. Test accuracy is about ${L.testAcc} percent. Privacy and accuracy must be balanced.` }
      ];
    },
    paint(z, f) {
      const c = z.col, X = v => 40 + Math.min(v, 0.8) / 0.8 * (z.W - 80);
      D.line(z.g, X(0), 160, X(0.8), 160, c.line, 2);
      [0, 0.2, 0.4, 0.6, 0.8].forEach(v => D.text(z.g, v.toFixed(1), X(v), 180, { a: 'center', s: 11, c: c.ink2 }));
      D.text(z.g, 'loss of the model on each record', X(0.4), 200, { a: 'center', s: 11.5, b: true, c: c.ink2 });
      if (f.s >= 1) { D.text(z.g, 'not in training', 16, 236, { s: 12, b: true, c: c.ink2 }); f.L.others.forEach((l, i) => D.circle(z.g, X(l), 220 + (i % 3) * 14, 6, { fill: '#9ca3af' })); }
      if (f.s >= 2) { D.text(z.g, 'training members', 16, 40, { s: 12, b: true, c: '#7c3aed' }); f.L.members.forEach((l, i) => D.circle(z.g, X(l), 80 + (i % 3) * 14, 6, { fill: '#7c3aed' })); }
      if (f.s >= 3) { MLZ.rr(z.g, X(0), 50, X(f.t) - X(0), 220, 0, { fill: CYP.tint(z, 'red', 0.1) }); D.line(z.g, X(f.t), 50, X(f.t), 164, c.ink, 2, [5, 4]); D.line(z.g, X(f.t), 206, X(f.t), 270, c.ink, 2, [5, 4]); D.text(z.g, 'guessed member', X(f.t) - 6, 64, { a: 'right', s: 11, b: true, c: c.red }); }
      if (f.end) { const a = Math.round((f.tpr - f.fpr) * 100); banner(z, z.H - 40, `Membership advantage ${a} points`, a <= 20); }
    }
  });
})();

/* =====================================================================================================
   ML 2.1  Extraction from the defender's side: what each answer gives away, and what quotas and monitoring do
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner } = CYP;
  const SECRET = 63.7, prob = x => 1 / (1 + Math.exp(-(x - SECRET) / 5));
  /* any 6 wide range holding 4 or more queries counts as boundary crowding */
  const crowded = qs => qs.some(a => qs.filter(b => b >= a && b - a <= 6).length >= 4);
  trace('asextract', {
    title: 'How fast does a copier learn your secret boundary?',
    sub: 'A made up loan model approves when a score is above a secret boundary the owner keeps private. A copier asks one score per query and narrows the range where the boundary must be. Choose what the API returns, the daily quota and whether monitoring is on.',
    W: 660, H: 380,
    params: [
      { k: 'out', label: 'What the API returns', type: 'select', v: 'label', opts: [['label', 'Label only (approve or decline)'], ['prob', 'Full probability']] },
      { k: 'q', label: 'Daily query quota', min: 2, max: 12, step: 1, v: 10 },
      { k: 'mon', label: 'Monitoring for boundary crowding', type: 'check', v: false }
    ],
    tips: [
      { t: 'Play it: label only, 10 queries, no monitoring.', play: true },
      { t: 'Turn monitoring on. Crowded queries get blocked.', set: { mon: true }, play: true },
      { t: 'Return full probabilities instead. Two answers are enough.', set: { out: 'prob', mon: false }, play: true }
    ],
    frames(p) {
      const fr = [], rows = [], qs = [], quota = +p.q;
      let lo = 0, hi = 100, blocked = false, exact = false;
      fr.push({ rows: [], lo, hi, say: 'The red dashed line is the secret boundary only the owner knows. The copier starts knowing only that it lies between 0 and 100.' });
      for (let k = 1; k <= quota; k++) {
        let x = p.out === 'prob' ? (k === 1 ? 50 : 80) : (lo + hi) / 2;
        if (p.mon && crowded(qs.concat([x]))) {
          blocked = true;
          rows.push({ x, lo, hi, txt: `Q${k} ${x.toFixed(1)}: blocked`, bad: true });
          fr.push({ rows: rows.slice(), lo, hi, say: `Query ${k} at ${x.toFixed(1)} would be the 4th inside a 6 point range. Monitoring flags the crowding and blocks the account before answering.` });
          break;
        }
        qs.push(x);
        if (p.out === 'prob') {
          const v = prob(x);
          rows.push({ x, lo, hi, txt: `Q${k} ${x.toFixed(1)}: p ${v.toFixed(3)}` });
          if (k === 1) fr.push({ rows: rows.slice(), lo, hi, say: `Query 1 at 50 returns the full probability ${v.toFixed(3)}. One equation with two unknowns so far.` });
          else { exact = true; lo = hi = SECRET; rows[rows.length - 1].lo = lo; rows[rows.length - 1].hi = hi;
            fr.push({ rows: rows.slice(), lo, hi, say: `Query 2 at 80 returns ${v.toFixed(3)}. Two equations, two unknowns: the copier solves for the exact boundary, ${SECRET}, without guessing.` }); break; }
        } else {
          const yes = x > SECRET;
          if (yes) hi = x; else lo = x;
          rows.push({ x, lo, hi, txt: `Q${k} ${x.toFixed(1)}: ${yes ? 'approve' : 'decline'}` });
          fr.push({ rows: rows.slice(), lo, hi, say: `Query ${k} asks about ${x.toFixed(1)} and hears “${yes ? 'approve' : 'decline'}”. The boundary must lie between ${lo.toFixed(1)} and ${hi.toFixed(1)}, a range ${(hi - lo).toFixed(2)} wide.` });
        }
      }
      const w = hi - lo;
      fr.push({ rows: rows.slice(), lo, hi, end: true, w, exact, blocked, say: exact ? 'Full probabilities gave the secret away in two queries. Coarse outputs are the first defence.' : blocked ? `Monitoring stopped the copier with the range still ${w.toFixed(1)} wide. Pair it with verified accounts so the copier cannot simply open a new one.` : `With ${quota} queries the copier pinned the boundary to a range ${w.toFixed(2)} wide. Each label halves the range, so quotas alone slow a copier but do not stop it.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, x0 = 190, x1 = z.W - 24, X = v => x0 + v / 100 * (x1 - x0);
      D.line(z.g, X(0), 46, X(100), 46, c.line, 2);
      [0, 20, 40, 60, 80, 100].forEach(v => { D.line(z.g, X(v), 42, X(v), 50, c.line, 1.5); D.text(z.g, String(v), X(v), 64, { a: 'center', s: 11, c: c.ink2 }); });
      D.text(z.g, 'score', 16, 50, { s: 12, b: true, c: c.ink2 });
      D.line(z.g, X(SECRET), 30, X(SECRET), 300, c.red, 1.6, [5, 4]);
      D.text(z.g, 'secret boundary', X(SECRET) - 6, 26, { a: 'right', s: 11, b: true, c: c.red });
      f.rows.forEach((r, i) => {
        const y = 84 + i * 18;
        D.text(z.g, r.txt, 16, y + 4, { s: MLZ.fit(z.g, r.txt, 166, 11.5), c: r.bad ? c.red : c.ink });
        if (!r.bad) MLZ.rr(z.g, X(r.lo), y - 5, Math.max(3, X(r.hi) - X(r.lo)), 10, 3, { fill: CYP.tint(z, 'blue', 0.35) });
        D.circle(z.g, X(r.x), y, 4.5, { fill: r.bad ? c.red : c.ink, stroke: c.surf, w: 1 });
      });
      if (f.end) banner(z, z.H - 40, f.exact ? 'Secret found exactly in 2 queries' : f.blocked ? `Blocked, range still ${f.w.toFixed(1)} wide` : `Copier knows the boundary within ${f.w.toFixed(2)}`, f.blocked);
    }
  });
})();

/* =====================================================================================================
   ML 2.2  A model intake gate: which check catches which supply chain problem?
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { stages, panel } = ASZ;
  const { banner } = CYP;
  const ST = ['Pinned\nhash', 'Signature', 'Safe\nformat', 'Scanner', 'Load'], KEYS = ['hash', 'sig', 'fmt', 'scan'];
  /* for each scenario: what the file is, and per check whether it catches the problem (true) and why */
  const SC = {
    good: { t: 'Genuine update from the real publisher', file: 'acme/sentiment, safetensors, signed by acme, hash in lock file', bad: false,
      why: ['Hash matches the lock file.', 'Signed by the real publisher.', 'safetensors holds only numbers.', 'Nothing unusual inside.'] },
    pickle: { t: 'Pickle file with hidden code', file: 'new-user/fast-model, .pt pickle file, unsigned, first download', bad: true, catch: [false, true, true, true],
      why: ['First download, so there is no older hash to compare with.', 'Unsigned, and the publisher is not on the trusted list.', 'Pickle format is refused, or loaded with weights_only=True.', 'Scanner sees an import of code inside the pickle.'] },
    swapped: { t: 'Trusted repo, file swapped after an account takeover', file: 'acme/sentiment, safetensors, same name as before', bad: true, catch: [true, true, false, false],
      why: ['Hash differs from the reviewed file in the lock file.', 'The attacker cannot sign with acme’s key.', 'It is still safetensors, so the format check passes.', 'Changed weights are just numbers, so the scanner sees nothing.'] },
    typo: { t: 'Lookalike name from an unknown publisher', file: 'acme-ai/sentimnet, safetensors, unsigned, not in lock file', bad: true, catch: [true, true, false, false],
      why: ['The name is not in the lock file at all.', 'Not signed by any trusted publisher.', 'safetensors, so the format check passes.', 'Only numbers inside, nothing to flag.'] }
  };
  trace('assupply', {
    title: 'A model intake gate: does the bad file get through?',
    sub: 'A model file arrives from a hub. It passes through four checks before it may load. Pick what arrives and switch checks off to see which ones catch which problem. Every file here is made up.',
    W: 660, H: 330,
    params: [
      { k: 'sc', label: 'What arrives', type: 'select', v: 'swapped', opts: Object.entries(SC).map(([k, v]) => [k, v.t]) },
      { k: 'hash', label: 'Pinned hash check', type: 'check', v: true },
      { k: 'sig', label: 'Signature check', type: 'check', v: true },
      { k: 'fmt', label: 'Safe format rule', type: 'check', v: true },
      { k: 'scan', label: 'Scanner', type: 'check', v: true }
    ],
    tips: [
      { t: 'Play it: a swapped file meets all four checks.', play: true },
      { t: 'Only the scanner and the format rule are on. The swapped file walks through.', set: { hash: false, sig: false }, play: true },
      { t: 'A pickle with hidden code, and only the format rule on.', set: { sc: 'pickle', hash: false, sig: false, scan: false }, play: true }
    ],
    frames(p) {
      const s = SC[p.sc], st = ['', '', '', '', ''], fr = [];
      fr.push({ st: st.slice(), say: `Arriving: ${s.file}.` });
      let stop = -1, lk;
      for (let i = 0; i < 4; i++) {
        if (!p[KEYS[i]]) { st[i] = 'off'; fr.push({ st: st.slice(), k: i, say: `${ST[i].replace('\n', ' ')} is switched off, so this check is skipped.` }); continue; }
        const hit = s.bad && s.catch[i];
        st[i] = hit ? 'hit' : 'ok'; lk = i;
        fr.push({ st: st.slice(), k: i, say: `${ST[i].replace('\n', ' ')}: ${s.why[i]}${hit ? ' Blocked here.' : ' Passes.'}` });
        if (hit) { stop = i; break; }
      }
      const loaded = stop < 0;
      if (loaded) st[4] = s.bad ? 'hit' : 'ok';
      const res = !s.bad ? 'safe' : loaded ? 'bad' : 'blocked';
      fr.push({ st: st.slice(), k: lk, end: true, res, say: res === 'safe' ? 'The genuine file passes every check and loads.' : res === 'blocked' ? `The bad file never loads. ${p.sc === 'pickle' ? 'Even if one check misses, the others are still there.' : 'Different problems need different checks, so keep several on.'}` : 'The bad file loads into production. The checks that could have caught it were switched off.' });
      return fr;
    },
    paint(z, f) {
      const s = SC[z.p.sc];
      panel(z, 16, 14, z.W - 32, 58, 'Arriving file', s.file, 'blue');
      stages(z, ST, 96, f.st);
      if (f.k !== undefined && f.st[f.k] !== 'off') panel(z, 16, 176, z.W - 32, 70, ST[f.k].replace('\n', ' '), s.why[f.k], f.st[f.k] === 'hit' ? 'red' : 'green');
      if (f.end) banner(z, z.H - 40, f.res === 'safe' ? 'Genuine model loaded' : f.res === 'blocked' ? 'Bad file blocked before loading' : 'Bad file loaded', f.res !== 'bad');
    }
  });
})();

/* =====================================================================================================
   Responsible AI 1.1  A fairness check: selection rates, the four fifths rule and equal opportunity
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { panel } = ASZ;
  const { banner } = CYP;
  /* 20 people per group. Group B's scores run 10 points lower for the same ability, a made up measurement bias */
  const QS = [52, 58, 61, 64, 67, 70, 73, 76, 80, 85], NS = [30, 35, 38, 42, 45, 48, 50, 53, 57, 62];
  const people = shift => QS.flatMap((q, i) => [{ q: 1, s: q - shift }, { q: 0, s: NS[i] - shift }]);
  const A = people(0), B = people(10);
  const stats = (G, t) => { const sel = G.filter(p => p.s >= t), Q = G.filter(p => p.q); return { n: sel.length, rate: sel.length / G.length, tpr: Q.filter(p => p.s >= t).length / Q.length }; };
  trace('asfair', {
    title: 'A fairness check on a made up shortlisting model',
    sub: 'Each dot is one applicant placed by the model’s score. Filled dots really are qualified, hollow dots are not. The model picks everyone at or above the threshold. Group B’s scores run lower for the same ability. Move the thresholds and watch two fairness measures.',
    W: 660, H: 390,
    params: [
      { k: 'ta', label: 'Threshold for group A', min: 30, max: 80, step: 5, v: 55 },
      { k: 'tb', label: 'Threshold for group B', min: 30, max: 80, step: 5, v: 55 }
    ],
    tips: [
      { t: 'Play it: the same threshold for both groups.', play: true },
      { t: 'Review group B’s threshold down to 45 to match the score gap.', set: { tb: 45 }, play: true },
      { t: 'A strict threshold of 70 for everyone.', set: { ta: 70, tb: 70 }, play: true }
    ],
    frames(p) {
      const a = stats(A, +p.ta), b = stats(B, +p.tb);
      const ratio = Math.max(a.rate, b.rate) ? Math.min(a.rate, b.rate) / Math.max(a.rate, b.rate) : 1, gap = a.tpr - b.tpr;
      return [
        { s: 1, a, b, say: 'Group A: 20 applicants, half of them qualified.' },
        { s: 2, a, b, say: `At threshold ${p.ta}, the model picks ${a.n} of 20 from group A, a selection rate of ${a.rate.toFixed(2)}.` },
        { s: 3, a, b, say: `Group B: also half qualified, but scores sit lower. At threshold ${p.tb} the model picks ${b.n} of 20, a rate of ${b.rate.toFixed(2)}.` },
        { s: 4, a, b, ratio, gap, say: `Impact ratio = ${Math.min(a.rate, b.rate).toFixed(2)} / ${Math.max(a.rate, b.rate).toFixed(2)} = ${ratio.toFixed(2)}${ratio >= 0.8 ? ', passes' : ', below 0.8, fails'} the four fifths rule.` },
        { s: 4, a, b, ratio, gap, end: true, say: `Qualified people picked: ${Math.round(a.tpr * 100)} percent in A and ${Math.round(b.tpr * 100)} percent in B, a gap of ${Math.round(Math.abs(gap) * 100)} points. ${ratio >= 0.8 && Math.abs(gap) <= 0.1 ? 'Both measures look fair here.' : 'Investigate the cause before changing anything, and take legal advice on any fix.'}` }
      ];
    },
    paint(z, f) {
      const c = z.col, x0 = 150, x1 = z.W - 24, X = v => x0 + (v - 10) / 90 * (x1 - x0);
      const band = (G, t, top, name, col, sel, show) => {
        const ax = top + 86;
        D.text(z.g, name, 16, top + 22, { s: 13, b: true, c: col });
        if (show >= 1) {
          if (sel) { MLZ.rr(z.g, X(t), top + 6, x1 - X(t), 74, 4, { fill: CYP.tint(z, 'green', 0.16) }); D.line(z.g, X(t), top + 4, X(t), ax, c.ink, 2, [5, 4]); }
          D.line(z.g, X(10), ax, X(100), ax, c.line, 1.6);
          [20, 40, 60, 80, 100].forEach(v => D.text(z.g, String(v), X(v), ax + 15, { a: 'center', s: 10.5, c: c.ink2 }));
          G.forEach((p, i) => D.circle(z.g, X(Math.max(10, Math.min(100, p.s))), top + 20 + (i % 4) * 16, 6, p.q ? { fill: col } : { fill: c.surf, stroke: col, w: 2 }));
          if (sel) { const st = stats(G, t); D.text(z.g, `threshold ${t}`, 16, top + 44, { s: 11.5, c: c.ink2 }); D.text(z.g, `picks ${st.n} of 20`, 16, top + 62, { s: 11.5, b: true, c: c.ink }); }
        }
      };
      band(A, +z.p.ta, 8, 'Group A', '#2563eb', f.s >= 2, 1);
      if (f.s >= 3) band(B, +z.p.tb, 122, 'Group B', '#ea580c', true, 1);
      if (f.s >= 4) panel(z, 16, 240, z.W - 32, 92, 'Two fairness measures',
        `Selection rates ${f.a.rate.toFixed(2)} and ${f.b.rate.toFixed(2)}, impact ratio ${f.ratio.toFixed(2)} (four fifths rule needs 0.8). Qualified people picked: ${Math.round(f.a.tpr * 100)} percent in A, ${Math.round(f.b.tpr * 100)} percent in B.`, f.ratio >= 0.8 ? 'green' : 'red');
      if (f.end) banner(z, z.H - 40, `Impact ratio ${f.ratio.toFixed(2)}, opportunity gap ${Math.round(Math.abs(f.gap) * 100)} points`, f.ratio >= 0.8 && Math.abs(f.gap) <= 0.1);
    }
  });
})();

/* =====================================================================================================
   Responsible AI 1.2  A SHAP waterfall and a counterfactual for one loan decision
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { panel } = ASZ;
  const { banner } = CYP;
  const AVG = { inc: 50, debt: 30, yrs: 5 }, W8 = { inc: 0.5, debt: -0.6, yrs: 1.5 }, LINE = 50;
  const NAMES = { inc: 'Income', debt: 'Debt', yrs: 'Years in job' };
  trace('asexplain', {
    title: 'Why was this loan declined? A SHAP waterfall',
    sub: 'A made up scoring model approves at 50 or more. SHAP starts from the average applicant’s score and adds one push per feature. The pushes add up exactly to this person’s score. Values are in thousands for income and debt.',
    W: 660, H: 400,
    params: [
      { k: 'inc', label: 'Income', min: 20, max: 100, step: 5, v: 45 },
      { k: 'debt', label: 'Debt', min: 0, max: 80, step: 5, v: 50 },
      { k: 'yrs', label: 'Years in job', min: 0, max: 20, step: 1, v: 3 }
    ],
    tips: [
      { t: 'Play it: why was this person declined?', play: true },
      { t: 'Cut the debt to 20 and watch the debt push shrink.', set: { debt: 20 }, play: true },
      { t: 'A long job record can make up for a lower income.', set: { inc: 35, debt: 30, yrs: 15 }, play: true }
    ],
    frames(p) {
      const ph = ['inc', 'debt', 'yrs'].map(k => ({ k, v: W8[k] * (+p[k] - AVG[k]) }));
      const fin = LINE + ph.reduce((s, q) => s + q.v, 0);
      const big = ph.slice().sort((a, b) => a.v - b.v)[0];
      const fr = [{ s: 0, ph, fin, say: 'The average applicant scores 50, right on the approval line. Every explanation starts here.' }];
      ph.forEach((q, i) => fr.push({ s: i + 1, ph, fin, say: `${NAMES[q.k]} ${p[q.k]} against an average of ${AVG[q.k]} pushes the score ${q.v >= 0 ? 'up' : 'down'} by ${Math.abs(q.v).toFixed(1)}.` }));
      fr.push({ s: 4, ph, fin, say: `The pushes add up: 50 ${ph.map(q => (q.v >= 0 ? '+ ' : '− ') + Math.abs(q.v).toFixed(1)).join(' ')} = ${fin.toFixed(1)}. ${fin >= LINE ? 'Approved.' : 'Declined.'}` });
      let cf = '';
      if (fin < LINE) { const need = LINE - fin, d = need / 0.6; cf = +p.debt - d >= 0 ? `If debt were ${Math.max(0, +p.debt - d).toFixed(1)} instead of ${p.debt}, the score would reach 50.` : `Debt alone cannot close the gap. Income would need to rise by ${(need / 0.5).toFixed(1)}.`; }
      fr.push({ s: 5, ph, fin, cf, end: true, say: fin >= LINE ? `Approved with ${fin.toFixed(1)}. The biggest push was ${NAMES[ph.slice().sort((a, b) => Math.abs(b.v) - Math.abs(a.v))[0].k].toLowerCase()}.` : `Main reason: ${NAMES[big.k].toLowerCase()}. Counterfactual: ${cf}` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, top = 30, bot = 250, Y = v => bot - Math.max(0, Math.min(100, v)) / 100 * (bot - top);
      const cols = ['Average', 'Income', 'Debt', 'Years in job', 'This person'], cw = (z.W - 120) / 5, CX = i => 80 + cw * i + cw / 2;
      D.line(z.g, 70, bot, z.W - 30, bot, c.line, 1.5);
      [0, 25, 50, 75, 100].forEach(v => D.text(z.g, String(v), 60, Y(v) + 4, { a: 'right', s: 10.5, c: c.ink2 }));
      D.line(z.g, 70, Y(LINE), z.W - 30, Y(LINE), c.red, 1.4, [5, 4]);
      cols.forEach((nm, i) => D.text(z.g, nm, CX(i), bot + 18, { a: 'center', s: MLZ.fit(z.g, nm, cw - 6, 12, { b: true }), b: true, c: c.ink }));
      const bar = (i, a, b, col, lab) => { const y0 = Y(Math.max(a, b)), y1 = Y(Math.min(a, b)); MLZ.rr(z.g, CX(i) - cw * 0.3, y0, cw * 0.6, Math.max(2, y1 - y0), 4, { fill: col });
        D.text(z.g, lab, CX(i), b >= a ? y0 - 6 : y1 + 14, { a: 'center', s: 12, b: true, c: c.ink }); };
      bar(0, 0, LINE, '#94a3b8', '50');
      let run = LINE;
      f.ph.forEach((q, i) => { if (f.s >= i + 1) bar(i + 1, run, run + q.v, q.v >= 0 ? '#16a34a' : '#dc2626', (q.v >= 0 ? '+' : '−') + Math.abs(q.v).toFixed(1)); run += q.v; });
      if (f.s >= 4) bar(4, 0, f.fin, f.fin >= LINE ? '#16a34a' : '#dc2626', f.fin.toFixed(1));
      if (f.end && f.cf) panel(z, 16, 284, z.W - 32, 66, 'Counterfactual: what would change the answer', f.cf, 'blue');
      if (f.end) banner(z, z.H - 40, f.fin >= LINE ? `Approved, score ${f.fin.toFixed(1)}` : `Declined, score ${f.fin.toFixed(1)}`, f.fin >= LINE);
    }
  });
})();

/* =====================================================================================================
   Responsible AI 1.3  A model card: which sections answer which reader's questions?
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner } = CYP;
  const SEC = [['use', 'Intended and out of scope use'], ['data', 'Training data'], ['eval', 'Results split by group'], ['limits', 'Known limits'], ['contact', 'Contact and owner']];
  const READ = [
    { who: 'Deployer', col: 'blue', qs: [['Can I use it for my case?', 'use'], ['Where does it fail?', 'limits']] },
    { who: 'Auditor', col: 'purple', qs: [['What data trained it?', 'data'], ['Was it tested for bias?', 'eval']] },
    { who: 'Affected person', col: 'orange', qs: [['What is it for?', 'use'], ['Who do I contact?', 'contact']] }
  ];
  trace('astransp', {
    title: 'Fill a model card and see whose questions get answered',
    sub: 'A model card has sections. Each reader has questions that only some sections answer. Switch sections on or off and step through the readers.',
    W: 660, H: 360,
    params: SEC.map(([k, t]) => ({ k, label: t, type: 'check', v: k !== 'eval' && k !== 'contact' })),
    tips: [
      { t: 'Play it: a card without group results or a contact.', play: true },
      { t: 'Fill every section.', set: { eval: true, contact: true }, play: true },
      { t: 'A card with only intended use, like many real ones.', set: { data: false, eval: false, limits: false, contact: false }, play: true }
    ],
    frames(p) {
      const fr = [{ s: 0, say: `The card has ${SEC.filter(([k]) => p[k]).length} of 5 sections filled. Grey lines are empty sections.` }];
      let ok = 0;
      READ.forEach((r, i) => {
        const got = r.qs.filter(q => p[q[1]]).length; ok += got;
        const miss = r.qs.filter(q => !p[q[1]]).map(q => `“${q[0]}”`);
        fr.push({ s: i + 1, say: `${r.who}: ${got} of 2 questions answered.${miss.length ? ' Unanswered: ' + miss.join(' and ') + '.' : ''}` });
      });
      fr.push({ s: 4, ok, end: true, say: ok === 6 ? 'Every reader gets what they need. Keep it updated with every release.' : `${ok} of 6 questions answered. Each missing section leaves somebody unable to use, check or challenge the model.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, p = z.p;
      MLZ.rr(z.g, 16, 14, 270, 270, 10, { fill: c.surf, stroke: c.line, w: 1.4 });
      D.text(z.g, 'MODEL CARD: loan-risk v2', 30, 38, { s: 13, b: true, c: c.ink });
      SEC.forEach(([k, t], i) => {
        const y = 60 + i * 44, on = p[k];
        D.text(z.g, t, 30, y + 4, { s: MLZ.fit(z.g, t, 240, 12, { b: true }), b: true, c: on ? c.ink : c.ink2 });
        [0, 1].forEach(j => MLZ.rr(z.g, 30, y + 12 + j * 9, j ? 150 : 230, 5, 2, { fill: on ? CYP.tint(z, 'green', 0.55) : c.line }));
      });
      READ.forEach((r, i) => {
        if (f.s < i + 1) return;
        const y = 14 + i * 92;
        MLZ.rr(z.g, 304, y, z.W - 320, 82, 10, { fill: CYP.tint(z, r.col, 0.14), stroke: c.line, w: 1.2 });
        D.text(z.g, r.who, 318, y + 22, { s: 13, b: true, c: c.ink });
        r.qs.forEach(([q, k], j) => { const yy = y + 44 + j * 22, on = p[k];
          D.circle(z.g, 326, yy - 4, 6, { fill: on ? '#16a34a' : '#dc2626' });
          D.text(z.g, q, 340, yy, { s: MLZ.fit(z.g, q, z.W - 370, 12), c: c.ink }); });
      });
      if (f.end) banner(z, z.H - 40, `${f.ok} of 6 reader questions answered`, f.ok === 6);
    }
  });
})();

/* =====================================================================================================
   Responsible AI 2.1  What survives the trip? Content credentials and watermarks from the AI tool to the viewer
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { stages } = ASZ;
  const { banner } = CYP;
  const PATH = {
    keep: { t: 'Shared on a platform that keeps credentials', hops: ['Light edit in a C2PA aware editor', 'Upload to a platform that keeps credentials'], box: ['Edit in\nC2PA editor', 'Platform keeps\ncredentials'], cr: [true, true], wm: [true, true] },
    strip: { t: 'Uploaded to a site that strips metadata', hops: ['Light edit in a C2PA aware editor', 'Upload to a site that strips metadata'], box: ['Edit in\nC2PA editor', 'Site strips\nmetadata'], cr: [true, false], wm: [true, true] },
    shot: { t: 'Screenshot, then reposted', hops: ['Screenshot of the picture', 'Reposted on a messaging app'], box: ['Screenshot', 'Reposted on\nmessaging app'], cr: [false, false], wm: [true, true] },
    heavy: { t: 'Heavily cropped, squashed and re-saved', hops: ['Crop, resize and heavy filters', 'Re-saved many times'], box: ['Crop, resize,\nfilters', 'Re-saved\nmany times'], cr: [false, false], wm: [true, false] }
  };
  trace('ascontent', {
    title: 'An AI picture travels: which marks survive?',
    sub: 'An AI image tool makes a picture. It can attach signed content credentials and hide an invisible watermark. The picture then goes through two hops before a viewer checks it. Choose the marks and the path. This is a simplified model of typical behaviour.',
    W: 660, H: 340,
    params: [
      { k: 'cr', label: 'Attach content credentials (C2PA)', type: 'check', v: true },
      { k: 'wm', label: 'Hide an invisible watermark', type: 'check', v: true },
      { k: 'path', label: 'Path to the viewer', type: 'select', v: 'shot', opts: Object.entries(PATH).map(([k, v]) => [k, v.t]) }
    ],
    tips: [
      { t: 'Play it: a screenshot loses the credentials, the watermark stays.', play: true },
      { t: 'Credentials only, and a screenshot. Nothing is left.', set: { wm: false }, play: true },
      { t: 'A platform that keeps credentials shows the full history.', set: { path: 'keep' }, play: true }
    ],
    frames(p) {
      const P = PATH[p.path], cr = [!!p.cr], wm = [!!p.wm];
      const fr = [{ k: 0, cr: cr.slice(), wm: wm.slice(), say: `The AI tool makes the picture${p.cr || p.wm ? ' and adds ' + [p.cr && 'signed content credentials', p.wm && 'an invisible watermark'].filter(Boolean).join(' and ') : ' with no marks at all'}.` }];
      P.hops.forEach((h, i) => {
        cr.push(cr[i] && P.cr[i]); wm.push(wm[i] && P.wm[i]);
        const lost = [cr[i] && !cr[i + 1] && 'the credentials', wm[i] && !wm[i + 1] && 'the watermark'].filter(Boolean);
        fr.push({ k: i + 1, cr: cr.slice(), wm: wm.slice(), say: `${h}. ${lost.length ? 'This loses ' + lost.join(' and ') + '.' : 'Every mark still present survives this hop.'}` });
      });
      const c3 = cr[2], w3 = wm[2];
      cr.push(c3); wm.push(w3);
      fr.push({ k: 3, cr, wm, end: true, res: c3 ? 'full' : w3 ? 'wm' : 'none', say: c3 ? 'The viewer’s C2PA check shows the tool, the time and the edits: AI generated.' : w3 ? 'No credentials left, but a watermark detector still says AI made it. The history is gone.' : 'The viewer finds no mark at all. The picture cannot be told apart from a real photo by its marks.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, P = PATH[z.p.path];
      const xs = stages(z, ['AI tool', P.box[0], P.box[1], 'Viewer\nchecks'], 20, [0, 1, 2, 3].map(i => i === f.k ? 'cur' : i < f.k ? 'ok' : ''), { h: 64 });
      const row = (y, name, arr) => {
        D.text(z.g, name, 16, y - 14, { s: 12.5, b: true, c: c.ink });
        D.line(z.g, xs[0], y + 10, xs[3], y + 10, c.line, 1.4, [4, 4]);
        arr.forEach((on, i) => { if (i > f.k) return; D.circle(z.g, xs[i], y + 10, 11, { fill: on ? '#16a34a' : '#dc2626' }); D.text(z.g, on ? 'kept' : 'none', xs[i], y + 40, { a: 'center', s: 11.5, b: true, c: on ? c.ink : c.red }); });
      };
      row(126, 'Content credentials (signed record beside the pixels)', f.cr);
      row(206, 'Invisible watermark (inside the pixels)', f.wm);
      if (f.end) banner(z, z.H - 40, f.res === 'full' ? 'Verified: AI made, full history' : f.res === 'wm' ? 'Watermark says AI made, history lost' : 'No marks left, cannot tell', f.res !== 'none');
    }
  });
})();

/* =====================================================================================================
   Responsible AI 2.2  Does the human check really catch the model's mistakes?
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner } = CYP;
  /* 20 made up cases. The model is wrong on some. Wrong cases usually come with low confidence */
  function cases(acc) {
    const r = MLZ.rng(31), n = 20, wrong = Math.round(n * (1 - acc / 100));
    const idx = Array.from({ length: n }, (_, i) => i).sort(() => r() - 0.5).slice(0, wrong);
    return Array.from({ length: n }, (_, i) => { const w = idx.includes(i), k = idx.indexOf(i); return { w, low: w ? k < Math.max(1, Math.round(wrong * 0.8)) : r() < 0.12, k }; });
  }
  const MODE = {
    none: { t: 'No human check', fix: () => false, says: 'Every model decision takes effect directly.' },
    rubber: { t: 'Human signs off on everything, 15 seconds each', fix: (c, w) => c.k < Math.floor(w * 0.1), says: 'A reviewer approves every case but has seconds each, so automation bias wins.' },
    route: { t: 'Unsure cases go to a reviewer with time', fix: c => c.low, says: 'Only low confidence cases (dashed) go to a reviewer with time to check properly. The rest go ahead.' }
  };
  trace('ashuman', {
    title: 'Twenty decisions, one human check: what gets through?',
    sub: 'Each tile is one decision by a made up model. Red means the model was wrong. A dashed border means the model was unsure. Pick how people review the decisions and how accurate the model is.',
    W: 660, H: 330,
    params: [
      { k: 'acc', label: 'Model accuracy (percent)', min: 70, max: 95, step: 5, v: 80 },
      { k: 'mode', label: 'How humans review', type: 'select', v: 'rubber', opts: Object.entries(MODE).map(([k, v]) => [k, v.t]) }
    ],
    tips: [
      { t: 'Play it: a rushed human signs off everything.', play: true },
      { t: 'Send only the unsure cases to a reviewer with time.', set: { mode: 'route' }, play: true },
      { t: 'No human at all, with a 90 percent model.', set: { mode: 'none', acc: 90 }, play: true }
    ],
    frames(p) {
      const C = cases(+p.acc), M = MODE[p.mode];
      const nw = C.filter(c => c.w).length;
      C.forEach(c => { c.fixed = c.w && M.fix(c, nw); c.seen = p.mode === 'rubber' || (p.mode === 'route' && c.low); });
      const wrong = C.filter(c => c.w).length, fixed = C.filter(c => c.fixed).length, seen = C.filter(c => c.seen).length;
      return [
        { s: 1, C, say: `The model decides all 20 cases and gets ${wrong} wrong (red).` },
        { s: 2, C, say: `${M.says} ${seen} of 20 cases are seen by a person.` },
        { s: 3, C, fixed, wrong, end: true, say: `The human check fixes ${fixed} of ${wrong} mistakes, so ${wrong - fixed} wrong decision${wrong - fixed === 1 ? '' : 's'} still reach people. ${p.mode === 'rubber' ? 'A signature on every case gave the look of safety, not the substance.' : p.mode === 'route' ? 'Fewer cases, more time each, and far more errors caught.' : ''}` }
      ];
    },
    paint(z, f) {
      const c = z.col, n = 10, gap = 8, tw = (z.W - 32 - gap * (n - 1)) / n, th = 40;
      const grid = (y0, title, final) => {
        D.text(z.g, title, 16, y0 - 10, { s: 12.5, b: true, c: c.ink });
        f.C.forEach((q, i) => {
          const x = 16 + (i % n) * (tw + gap), y = y0 + Math.floor(i / n) * (th + gap);
          const bad = final ? q.w && !q.fixed : q.w;
          MLZ.rr(z.g, x, y, tw, th, 6, { fill: bad ? CYP.tint(z, 'red', 0.45) : CYP.tint(z, 'green', 0.3), stroke: final && q.seen ? c.cv : !final && q.low ? c.ink : c.line, w: (final && q.seen) || (!final && q.low) ? 2.2 : 1.4, dash: !final && q.low ? [4, 3] : undefined });
          const lab = final ? (q.fixed ? 'fixed' : bad ? 'wrong' : 'right') : (q.w ? 'wrong' : 'right');
          D.text(z.g, lab, x + tw / 2, y + th / 2 + 4, { a: 'center', s: MLZ.fit(z.g, lab, tw - 6, 11.5, { b: true }), b: true, c: c.ink });
        });
      };
      grid(34, 'What the model decided', false);
      if (f.s >= 2) grid(178, 'After the human check (thick border: a person looked at it)', f.s >= 3);
      if (f.end) banner(z, z.H - 40, `${f.wrong - f.fixed} of 20 decisions still wrong`, f.wrong - f.fixed <= 1);
    }
  });
})();
