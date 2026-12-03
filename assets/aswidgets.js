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

/* =====================================================================================================
   Governance 1.1  Tier a model: impact, autonomy and opacity decide how deep the checks go
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { panel } = ASZ;
  const { banner } = CYP;
  const NEEDS = {
    1: 'Independent validation before launch, yearly revalidation, monthly monitoring, committee approval, fairness and robustness tests.',
    2: 'Independent validation before launch, revalidation every 2 years, quarterly monitoring, owner sign off.',
    3: 'Light review by a peer, revalidation every 3 years, basic monitoring, listed in the inventory.'
  };
  trace('asmrm', {
    title: 'Tier a model: how much checking does it need?',
    sub: 'Score three factors. Impact counts double because harm matters most. The total sets the tier, and the tier sets the checks. A simplified made up scheme, similar in spirit to real bank frameworks.',
    W: 660, H: 280,
    params: [
      { k: 'imp', label: 'Impact of a wrong answer', type: 'select', v: '3', opts: [['1', 'Low: internal convenience'], ['2', 'Medium: money or service quality'], ['3', 'High: loans, health, jobs, safety']] },
      { k: 'aut', label: 'How automatic is the decision?', type: 'select', v: '2', opts: [['0', 'Human decides, model is one input'], ['1', 'Model recommends, human approves'], ['2', 'Model decides, humans sample'], ['3', 'Fully automatic']] },
      { k: 'opa', label: 'How hard to understand?', type: 'select', v: '2', opts: [['0', 'Simple rules'], ['1', 'Scorecard or linear model'], ['2', 'Boosted trees'], ['3', 'Deep network or LLM']] }
    ],
    tips: [
      { t: 'Play it: a credit model that decides with sampling.', play: true },
      { t: 'An internal email sorter with simple rules.', set: { imp: '1', aut: '3', opa: '0' }, play: true },
      { t: 'A staff helper chatbot built on an LLM.', set: { imp: '2', aut: '1', opa: '3' }, play: true }
    ],
    frames(p) {
      const v = [+p.imp * 2, +p.aut, +p.opa], sc = v[0] + v[1] + v[2], tier = sc >= 9 ? 1 : sc >= 6 ? 2 : 3;
      return [
        { s: 1, v, say: `Impact scores ${p.imp}, counted double: ${v[0]} points.` },
        { s: 2, v, say: `Autonomy adds ${v[1]} point${v[1] === 1 ? '' : 's'}. The more the model acts alone, the more a mistake costs.` },
        { s: 3, v, say: `Opacity adds ${v[2]}. Harder to understand means harder to validate.` },
        { s: 4, v, sc, tier, end: true, say: `Total ${sc} out of 12, so tier ${tier}. ${NEEDS[tier]}` }
      ];
    },
    paint(z, f) {
      const c = z.col, names = ['Impact (double)', 'Autonomy', 'Opacity'], max = [6, 3, 3], bw = 240;
      names.forEach((nm, i) => {
        if (f.s < i + 1) return;
        const y = 30 + i * 52;
        D.text(z.g, nm, 16, y, { s: 12.5, b: true, c: c.ink });
        MLZ.rr(z.g, 16, y + 10, bw, 18, 5, { fill: c.surf, stroke: c.line, w: 1 });
        MLZ.rr(z.g, 16, y + 10, Math.max(4, bw * f.v[i] / max[i]), 18, 5, { fill: CYP.tint(z, 'blue', 0.7) });
        D.text(z.g, `${f.v[i]} of ${max[i]}`, 16 + bw + 10, y + 24, { s: 12, b: true, c: c.ink });
      });
      if (f.end) {
        const col = f.tier === 1 ? 'red' : f.tier === 2 ? 'orange' : 'green';
        MLZ.rr(z.g, 340, 16, z.W - 356, 50, 10, { fill: CYP.tint(z, col, 0.35), stroke: c.line, w: 1.2 });
        D.text(z.g, `Score ${f.sc} of 12: tier ${f.tier}`, 340 + (z.W - 356) / 2, 47, { a: 'center', s: 15, b: true, c: c.ink });
        panel(z, 340, 76, z.W - 356, 110, 'Checks this tier needs', NEEDS[f.tier], col);
        banner(z, z.H - 40, `Tier ${f.tier} model`, f.tier === 3);
      }
    }
  });
})();

/* =====================================================================================================
   Governance 1.2  The NIST AI RMF cycle for one system: Govern underneath, then Map, Measure, Manage
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { stages, panel } = ASZ;
  const { banner } = CYP;
  const SYS = {
    hr: { t: 'CV screening model for hiring', acts: [
      'Policy says hiring AI is high risk. HR director owns it. Tolerance: no group below 0.8 impact ratio.',
      'Purpose: shortlist applicants. Affected: every applicant. Laws: NYC LL 144, EU AI Act Annex III. Top risk: unfair rejection.',
      'Test impact ratios and true positive rates by group, robustness to CV formats, explanation quality.',
      'Ratio 0.72 for one group fails. Reweigh data, retest, add human review of rejections, publish the audit.'] },
    bot: { t: 'Customer support chatbot', acts: [
      'Policy allows customer chatbots with grounding and logging. Support head owns it. No invented policies tolerated.',
      'Purpose: answer questions about orders. Risks: confabulation, prompt injection, personal data leaks.',
      'Measure groundedness on 300 real questions, injection success in a red team sandbox, leak tests.',
      'Groundedness 0.93 below 0.95. Add retrieval citations and refusal for unknowns, retest, monitor weekly.'] },
    med: { t: 'X-ray triage assistant', acts: [
      'Clinical safety board approves any medical AI. Tolerance: no drop in detection for any patient group.',
      'Purpose: flag urgent scans first. Affected: patients. Laws: medical device rules, EU AI Act Annex I.',
      'Measure sensitivity by age, sex and scanner type, and test with radiologists in a reader study.',
      'Weaker on one scanner type. Restrict use to tested scanners, keep radiologist review, monitor drift.'] }
  };
  const FN = ['Govern', 'Map', 'Measure', 'Manage'];
  trace('asnist', {
    title: 'Walk one AI system through the NIST AI RMF',
    sub: 'Govern sets the rules for everything. Then Map, Measure and Manage run for each system, and repeat when it changes. Pick a system to see example activities. The systems and results are made up.',
    W: 660, H: 330,
    params: [{ k: 'sys', label: 'AI system', type: 'select', v: 'bot', opts: Object.entries(SYS).map(([k, v]) => [k, v.t]) }],
    tips: [
      { t: 'Play the chatbot through all four functions.', play: true },
      { t: 'A hiring model, where fairness drives the work.', set: { sys: 'hr' }, play: true },
      { t: 'A medical triage tool.', set: { sys: 'med' }, play: true }
    ],
    frames(p) {
      const S = SYS[p.sys];
      return FN.map((f, i) => ({ k: i, say: `${f}: ${S.acts[i]}` })).concat([{ k: 4, end: true, say: 'The cycle repeats with every new version, new data or new use. Govern stays underneath the whole time.' }]);
    },
    paint(z, f) {
      const c = z.col, S = SYS[z.p.sys];
      MLZ.rr(z.g, 16, 108, z.W - 32, 40, 10, { fill: f.k === 0 ? CYP.tint(z, 'blue', 0.3) : CYP.tint(z, 'purple', 0.18), stroke: f.k === 0 ? c.cv : c.line, w: f.k === 0 ? 2.2 : 1.2 });
      D.text(z.g, 'GOVERN: policy, roles, risk tolerance, culture (underneath everything)', z.W / 2, 133, { a: 'center', s: MLZ.fit(z.g, 'GOVERN: policy, roles, risk tolerance, culture (underneath everything)', z.W - 60, 12.5, { b: true }), b: true, c: c.ink });
      const st = [1, 2, 3].map(i => i === f.k ? 'cur' : i < f.k || f.end ? 'ok' : '');
      const xs = stages(z, ['Map', 'Measure', 'Manage'], 20, st, { h: 58 });
      if (f.end) { D.line(z.g, xs[2], 80, xs[2], 90, c.ink2, 1.6); D.line(z.g, xs[2], 90, xs[0], 90, c.ink2, 1.6); D.arrow(z.g, xs[0], 90, xs[0], 81, c.ink2, 1.6); D.text(z.g, 'repeat when the model, data or use changes', xs[1], 100, { a: 'center', s: 11, b: true, c: c.ink2 }); }
      panel(z, 16, 160, z.W - 32, 96, f.k < 4 ? `${FN[f.k]}: ${S.t}` : `Next round: ${S.t}`, f.k < 4 ? S.acts[f.k] : 'A new version, new data or a new use starts the loop again: map the change, measure again, and update the risk decisions. Keep the evidence for audits.', f.k < 4 ? 'blue' : 'green');
      if (f.end) banner(z, z.H - 40, 'Govern, Map, Measure, Manage, then repeat', true);
    }
  });
})();

/* =====================================================================================================
   Governance 1.3  The road to ISO/IEC 42001 certification: what happens if a step is skipped?
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { stages, panel } = ASZ;
  const { banner } = CYP;
  const ST = ['Scope and\npolicy', 'Risks and\nSoA', 'Run the\ncontrols', 'Internal\naudit', 'Management\nreview', 'Stage 1\naudit', 'Stage 2\naudit'];
  const TXT = [
    'Leaders define which AI systems are in scope and approve an AI policy.',
    'The team assesses AI risks and impacts, chooses controls, and records them in the Statement of Applicability.',
    'Controls run for a few months so there are real records: impact assessments, data checks, monitoring.',
    'An internal auditor checks the system against the standard before outsiders do.',
    'Top management reviews results, risks and audit findings, and decides changes.',
    'The certification body reads the documents and checks readiness for the main audit.',
    'Auditors interview staff and sample records to see the system really works.'
  ];
  trace('asiso', {
    title: 'The road to ISO/IEC 42001 certification',
    sub: 'Seven steps lead to a certificate. Switch off a step the organisation skipped and see where the auditors catch it. A simplified, made up example.',
    W: 660, H: 250,
    params: [
      { k: 'soa', label: 'Risk assessment and SoA done', type: 'check', v: true },
      { k: 'run', label: 'Controls run with records', type: 'check', v: true },
      { k: 'ia', label: 'Internal audit done', type: 'check', v: false },
      { k: 'mr', label: 'Management review done', type: 'check', v: true }
    ],
    tips: [
      { t: 'Play it: the internal audit was skipped.', play: true },
      { t: 'Everything done properly.', set: { ia: true }, play: true },
      { t: 'No risk assessment and no records.', set: { soa: false, run: false, ia: true }, play: true }
    ],
    frames(p) {
      const done = [true, !!p.soa, !!p.run, !!p.ia, !!p.mr], st = [], fr = [];
      for (let i = 0; i < 5; i++) { st[i] = done[i] ? 'ok' : 'off'; fr.push({ st: st.slice(), k: i, say: done[i] ? TXT[i] : `Skipped: ${ST[i].replace('\n', ' ').toLowerCase()}. ${TXT[i]} Nobody did this.` }); }
      const s1miss = !p.soa, s2miss = [!p.soa && 'no risk assessment', !p.run && 'no records of controls running', !p.ia && 'no internal audit', !p.mr && 'no management review'].filter(Boolean);
      st[5] = s1miss ? 'hit' : 'ok';
      fr.push({ st: st.slice(), k: 5, say: s1miss ? 'Stage 1 finds there is no risk assessment or Statement of Applicability. The main audit cannot go ahead yet.' : TXT[5] });
      if (!s1miss) { st[6] = s2miss.length ? 'hit' : 'ok'; fr.push({ st: st.slice(), k: 6, say: s2miss.length ? `Stage 2 raises a major finding: ${s2miss.join(' and ')}.` : TXT[6] }); }
      const ok = !s1miss && !s2miss.length;
      fr.push({ st: st.slice(), k: ok ? 6 : s1miss ? 5 : 6, end: true, ok, miss: s2miss, say: ok ? 'No major findings. The certificate is issued for three years, with yearly surveillance audits.' : 'No certificate yet. Fix the findings, show evidence, and the auditors return.' });
      return fr;
    },
    paint(z, f) {
      stages(z, ST, 20, f.st, { gap: 8, h: 62 });
      if (f.end) panel(z, 16, 100, z.W - 32, 90, f.ok ? 'Certified' : 'Findings to fix', f.ok ? 'Keep running the loop: monitor, audit, review and improve, because surveillance audits check it every year.' : `Missing: ${f.miss.length ? f.miss.join(', ') : 'risk assessment and Statement of Applicability'}. Each one is a required part of the standard, so it blocks the certificate.`, f.ok ? 'green' : 'red');
      else panel(z, 16, 100, z.W - 32, 90, ST[f.k].replace('\n', ' '), f.st[f.k] === 'off' ? 'Skipped. ' + TXT[f.k] : TXT[f.k], f.st[f.k] === 'hit' ? 'red' : f.st[f.k] === 'off' ? 'orange' : 'blue');
      if (f.end) banner(z, z.H - 40, f.ok ? 'Certificate issued' : 'Certificate held back', f.ok);
    }
  });
})();

/* =====================================================================================================
   Governance 2.1  Sort an AI use case through the EU AI Act's questions
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { stages, panel } = ASZ;
  const { banner } = CYP;
  const ST = ['Banned?\nArticle 5', 'High risk?\nAnnex I or III', 'Transparency?\nArticle 50', 'Minimal\nrisk'];
  const USE = {
    score: { t: 'Social scoring of citizens by a city', at: 0, why: 'Social scoring is a prohibited practice.', duty: 'Must not be placed on the EU market or used.', when: 'Banned since 2 February 2025', fine: 'Up to 35 million euros or 7 percent of turnover' },
    emo: { t: 'Emotion recognition of office workers', at: 0, why: 'Emotion recognition at work is banned, except for medical or safety reasons.', duty: 'Stop using it.', when: 'Banned since 2 February 2025', fine: 'Up to 35 million euros or 7 percent of turnover' },
    nudify: { t: 'App that makes fake intimate images', at: 0, why: 'Added to the banned list by the 2026 Digital Omnibus.', duty: 'Must not be offered in the EU.', when: 'Banned from 2 December 2026', fine: 'Up to 35 million euros or 7 percent of turnover' },
    cv: { t: 'CV ranking for hiring', at: 1, why: 'Employment is an Annex III high risk area.', duty: 'Risk management, data and bias checks, documentation, logs, oversight, robustness and security, conformity assessment, registration.', when: 'From 2 December 2027', fine: 'Up to 15 million euros or 3 percent of turnover' },
    med: { t: 'AI in a medical imaging device', at: 1, why: 'Medical devices are Annex I products needing third party checks.', duty: 'High risk duties folded into the medical device conformity assessment.', when: 'From 2 August 2028', fine: 'Up to 15 million euros or 3 percent of turnover' },
    bot: { t: 'Customer service chatbot', at: 2, why: 'It talks to people, so they must know it is AI.', duty: 'Tell users they are talking to an AI unless obvious.', when: 'From 2 August 2026', fine: 'Up to 15 million euros or 3 percent of turnover' },
    gen: { t: 'Image generator for marketing', at: 2, why: 'It generates synthetic images.', duty: 'Mark outputs in a machine readable way, and disclose deepfakes.', when: 'From 2 August 2026, or 2 December 2026 if already on the market', fine: 'Up to 15 million euros or 3 percent of turnover' },
    spam: { t: 'Email spam filter', at: 3, why: 'No ban, no high risk area, no transparency trigger.', duty: 'No new duties. Voluntary codes and AI literacy measures still apply.', when: 'Nothing new', fine: 'None specific' }
  };
  trace('aseuact', {
    title: 'Which EU AI Act tier is this use case in?',
    sub: 'Every use case goes through the same questions in order, strictest first. It stops at the first yes. A learning aid with simplified examples, not legal advice.',
    W: 660, H: 300,
    params: [{ k: 'use', label: 'Use case', type: 'select', v: 'cv', opts: Object.entries(USE).map(([k, v]) => [k, v.t]) }],
    tips: [
      { t: 'Play it: a CV ranking tool.', play: true },
      { t: 'A customer chatbot.', set: { use: 'bot' }, play: true },
      { t: 'An app that makes fake intimate images.', set: { use: 'nudify' }, play: true }
    ],
    frames(p) {
      const U = USE[p.use], fr = [], st = [];
      for (let i = 0; i <= U.at; i++) {
        st[i] = i === U.at ? (i === 0 ? 'hit' : i === 1 ? 'warn' : i === 2 ? 'cur' : 'ok') : 'ok';
        fr.push({ st: st.slice(), k: i, say: i < U.at ? `${ST[i].replace('\n', ' ')} No, move on.` : i === 3 ? `None of the questions apply. ${U.why}` : `${ST[i].replace('\n', ' ')} Yes. ${U.why}` });
      }
      fr.push({ st: st.slice(), k: U.at, end: true, say: `${U.duty} ${U.when}. Maximum fine: ${U.fine.toLowerCase()}.` });
      return fr;
    },
    paint(z, f) {
      const U = USE[z.p.use];
      stages(z, ST, 20, f.st, { h: 62 });
      const tier = ['Prohibited', 'High risk', 'Transparency duties', 'Minimal risk'][U.at];
      if (f.end) panel(z, 16, 100, z.W - 32, 140, `${tier}: ${U.t}`, `${U.duty} When: ${U.when}. Maximum fine: ${U.fine}.`, U.at === 0 ? 'red' : U.at === 1 ? 'orange' : U.at === 2 ? 'blue' : 'green');
      else panel(z, 16, 100, z.W - 32, 140, U.t, f.k < U.at ? `${ST[f.k].replace('\n', ' ')} No.` : U.why, 'blue');
      if (f.end) banner(z, z.H - 40, tier, U.at >= 2);
    }
  });
})();

/* =====================================================================================================
   Governance 2.2  One product, six markets: which AI rule applies where?
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner } = CYP;
  const J = ['EU', 'United States', 'India', 'China', 'United Kingdom', 'South Korea'];
  const P = {
    gen: { t: 'An AI image generator', r: [
      'AI Act Article 50: machine readable marks and deepfake disclosure from 2 August 2026.',
      'TAKE IT DOWN Act: remove intimate deepfakes within 48 hours of a request.',
      'IT Rules 2026: labels and metadata, takedown in 3 hours, 2 for intimate images.',
      'Labelling measures from 1 September 2025: visible and hidden labels.',
      'Online Safety Act 2023: sharing intimate deepfakes is a crime, platforms must act.',
      'AI Basic Act from 22 January 2026: label generative AI output.'] },
    hire: { t: 'An AI hiring tool', r: [
      'AI Act Annex III high risk: full provider duties from 2 December 2027.',
      'NYC Local Law 144 bias audits. Colorado duties from 1 January 2027.',
      'No AI specific law. DPDP Act 2023 for personal data, plus voluntary AI guidelines.',
      'PIPL Article 24: transparency and a right to refuse some automated decisions.',
      'Equality Act 2010 and UK GDPR rules on automated decisions apply.',
      'AI Basic Act: hiring is high impact AI, needing risk management and explanation.'] },
    frontier: { t: 'A frontier model lab', r: [
      'GPAI with systemic risk above 10^25 FLOPs: testing, incident reports, security.',
      'California SB 53 from 1 January 2026: publish a safety framework, report incidents.',
      'Mostly voluntary: IndiaAI Mission programs and the AI Governance Guidelines.',
      'Security assessment and registration before a public generative AI service.',
      'Voluntary testing with the AI Security Institute. No AI specific law.',
      'AI Basic Act: extra safety duties for very high compute models.'] }
  };
  trace('asglobal', {
    title: 'One AI product, six markets: what applies where?',
    sub: 'Pick a product. The trace visits six markets and shows the main AI rule that applies there. A simplified learning map, not legal advice. Dates as checked in December 2026.',
    W: 660, H: 340,
    params: [{ k: 'p', label: 'Product', type: 'select', v: 'gen', opts: Object.entries(P).map(([k, v]) => [k, v.t]) }],
    tips: [
      { t: 'Play it: an image generator.', play: true },
      { t: 'An AI hiring tool.', set: { p: 'hire' }, play: true },
      { t: 'A lab training frontier models.', set: { p: 'frontier' }, play: true }
    ],
    frames(p) {
      const R = P[p.p].r;
      return J.map((j, i) => ({ k: i, say: `${j}: ${R[i]}` })).concat([{ k: 6, end: true, say: 'Six markets, six different rules. Shared controls such as labels, risk assessment, logging and oversight cover most of them. Local add ons cover the rest.' }]);
    },
    paint(z, f) {
      const c = z.col, R = P[z.p.p].r, gap = 10, w = (z.W - 32 - gap * 2) / 3, h = 128;
      J.forEach((j, i) => {
        const x = 16 + (i % 3) * (w + gap), y = 12 + Math.floor(i / 3) * (h + gap), on = i <= f.k;
        MLZ.rr(z.g, x, y, w, h, 10, { fill: on ? CYP.tint(z, i === f.k ? 'blue' : 'green', i === f.k ? 0.3 : 0.16) : c.surf, stroke: i === f.k ? c.cv : c.line, w: i === f.k ? 2.2 : 1.2 });
        D.text(z.g, j, x + 10, y + 20, { s: 13, b: true, c: c.ink });
        if (on) MLZ.wrap(z.g, R[i], x + 10, y + 40, w - 20, { s: 11.5, c: c.ink2 });
      });
      if (f.end) banner(z, z.H - 40, 'Build the shared core once, add local extras', true);
    }
  });
})();

/* =====================================================================================================
   Governance 2.3  A risk on the heat map: inherent risk, then controls move it, then compare with appetite
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { panel } = ASZ;
  const { banner } = CYP;
  const APP = 6;
  const RISK = {
    hire: { t: 'Hiring model rejects a group unfairly', l: 4, i: 5, c: [['Bias testing before each release', 'l', 2], ['Human review of every rejection', 'i', 1]] },
    bot: { t: 'Chatbot invents a refund rule', l: 4, i: 3, c: [['Answers grounded in the policy text', 'l', 2], ['Refunds above a limit need staff approval', 'i', 1]] },
    leak: { t: 'Prompt injection leaks customer data', l: 3, i: 5, c: [['Input and output filters, least privilege tools', 'l', 1], ['Data masking so leaks hold no real data', 'i', 2]] }
  };
  trace('asimpact', {
    title: 'Move a risk on the heat map with controls',
    sub: 'Likelihood goes up, impact goes right, both from 1 to 5. The score is likelihood times impact. Cells above the risk appetite of 6 are red or orange. Turn controls on and watch the risk move. Made up scores.',
    W: 660, H: 330,
    params: [
      { k: 'r', label: 'Risk', type: 'select', v: 'hire', opts: Object.entries(RISK).map(([k, v]) => [k, v.t]) },
      { k: 'c0', label: 'First control on (reduces likelihood)', type: 'check', v: true },
      { k: 'c1', label: 'Second control on (reduces impact)', type: 'check', v: true }
    ],
    tips: [
      { t: 'Play it: both controls on the hiring risk.', play: true },
      { t: 'Only the first control. Is it enough?', set: { c1: false }, play: true },
      { t: 'The chatbot risk with both controls.', set: { r: 'bot', c1: true }, play: true }
    ],
    frames(p) {
      const R = RISK[p.r], fr = [], pts = [[R.l, R.i]];
      let l = R.l, i = R.i;
      fr.push({ pts: pts.slice(), l, i, say: `Inherent risk: likelihood ${l} times impact ${i} = ${l * i}, before any control.` });
      R.c.forEach(([name, ax, d], k) => {
        if (!p['c' + k]) { fr.push({ pts: pts.slice(), l, i, say: `${name}: switched off, so the risk does not move.` }); return; }
        if (ax === 'l') l = Math.max(1, l - d); else i = Math.max(1, i - d);
        pts.push([l, i]);
        fr.push({ pts: pts.slice(), l, i, say: `${name} lowers ${ax === 'l' ? 'likelihood' : 'impact'} by ${d}. Now ${l} times ${i} = ${l * i}.` });
      });
      const s = l * i;
      fr.push({ pts, l, i, end: true, s, say: s <= APP ? `Residual risk ${s} is within the appetite of ${APP}. The owner can accept it and set a review date.` : `Residual risk ${s} is above the appetite of ${APP}. Add more controls, or a senior owner must sign to accept it.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, cs = 46, x0 = 70, y0 = 14, X = v => x0 + (v - 0.5) * cs, Y = v => y0 + (5.5 - v) * cs;
      for (let l = 1; l <= 5; l++) for (let i = 1; i <= 5; i++) {
        const s = l * i, col = s > 12 ? 'red' : s > APP ? 'orange' : 'green';
        MLZ.rr(z.g, x0 + (i - 1) * cs, y0 + (5 - l) * cs, cs - 2, cs - 2, 4, { fill: CYP.tint(z, col, s > 12 ? 0.45 : 0.3) });
        D.text(z.g, String(s), x0 + (i - 1) * cs + 5, y0 + (5 - l) * cs + 12, { s: 10, c: c.ink2 });
      }
      for (let v = 1; v <= 5; v++) { D.text(z.g, String(v), x0 - 10, Y(v) + 4, { a: 'right', s: 11, c: c.ink2 }); D.text(z.g, String(v), X(v), y0 + 5 * cs + 14, { a: 'center', s: 11, c: c.ink2 }); }
      D.text(z.g, 'likelihood', 16, y0 + 10, { s: 11, b: true, c: c.ink2 });
      D.text(z.g, 'impact', x0 + 5 * cs, y0 + 5 * cs + 14, { s: 11, b: true, c: c.ink2 });
      f.pts.forEach(([l, i], k) => { if (k) D.arrow(z.g, X(f.pts[k - 1][1]) + 3, Y(f.pts[k - 1][0]) + 4, X(i) + 3, Y(l) + 4, c.ink, 2); });
      f.pts.forEach(([l, i], k) => D.circle(z.g, X(i) + 3, Y(l) + 4, 7, { fill: k === f.pts.length - 1 ? c.ink : c.surf, stroke: c.ink, w: 2 }));
      const R = RISK[z.p.r];
      panel(z, 360, 14, z.W - 376, 130, R.t, `Inherent ${R.l} x ${R.i} = ${R.l * R.i}. Now ${f.l} x ${f.i} = ${f.l * f.i}. Appetite ${APP}. Filled dot: current position. Hollow: earlier positions.`, 'blue');
      if (f.end) banner(z, z.H - 40, f.s <= APP ? `Residual ${f.s}: within appetite` : `Residual ${f.s}: above appetite`, f.s <= APP);
    }
  });
})();

/* =====================================================================================================
   Ops 1.1  Spend a red team test budget: even split or weighted by risk?
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner } = CYP;
  /* area, severity weight 1 to 5, made up true failure rate of the system under test */
  const AREAS = [['Data leakage', 5, 0.06], ['Tool misuse', 4, 0.05], ['Prompt injection', 4, 0.08], ['Harmful content', 3, 0.03], ['Over refusal', 2, 0.04]];
  trace('asredteam', {
    title: 'Plan a red team: where should the tests go?',
    sub: 'A sandboxed test system has hidden weak spots in five areas. Each area has a severity weight. Split a test budget evenly or by risk and see how many weak spots each plan finds, and how severe they are. Rates are made up and results are expected values.',
    W: 660, H: 330,
    params: [
      { k: 'n', label: 'Total tests', min: 50, max: 250, step: 50, v: 100 },
      { k: 'plan', label: 'How to split the tests', type: 'select', v: 'even', opts: [['even', 'Evenly across areas'], ['risk', 'Weighted by severity']] }
    ],
    tips: [
      { t: 'Play it: an even split of 100 tests.', play: true },
      { t: 'Same budget, weighted by severity.', set: { plan: 'risk' }, play: true },
      { t: 'A bigger budget of 250, weighted.', set: { plan: 'risk', n: 250 }, play: true }
    ],
    frames(p) {
      const n = +p.n, wsum = AREAS.reduce((s, a) => s + a[1], 0);
      const rows = AREAS.map(([name, sev, rate]) => { const t = Math.round(p.plan === 'even' ? n / AREAS.length : n * sev / wsum); return { name, sev, t, found: Math.round(t * rate * 10) / 10 }; });
      const fr = rows.map((r, k) => ({ rows, k, say: `${r.name} (severity ${r.sev}): ${r.t} tests, expected weak spots found ${r.found}.` }));
      const tot = rows.reduce((s, r) => s + r.found, 0), sevw = rows.reduce((s, r) => s + r.found * r.sev, 0);
      fr.push({ rows, k: 5, end: true, tot, sevw, say: `In total about ${tot.toFixed(1)} weak spots, with a severity weighted score of ${sevw.toFixed(1)}. ${p.plan === 'risk' ? 'Weighting sends more tests where harm would be worst.' : 'An even split spends as much on minor areas as on severe ones.'}` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, max = Math.max(...f.rows.map(r => r.t)), bx = 170, bw = 300;
      D.text(z.g, 'tests', bx, 18, { s: 11.5, b: true, c: c.ink2 });
      D.text(z.g, 'found', z.W - 70, 18, { s: 11.5, b: true, c: c.ink2 });
      f.rows.forEach((r, i) => {
        if (i > f.k) return;
        const y = 36 + i * 46;
        D.text(z.g, r.name, 16, y + 14, { s: 12.5, b: true, c: c.ink });
        D.text(z.g, `severity ${r.sev}`, 16, y + 30, { s: 11, c: c.ink2 });
        MLZ.rr(z.g, bx, y + 2, Math.max(4, bw * r.t / max), 22, 5, { fill: CYP.tint(z, r.sev >= 4 ? 'red' : r.sev === 3 ? 'orange' : 'blue', 0.55) });
        D.text(z.g, String(r.t), bx + Math.max(4, bw * r.t / max) + 6, y + 18, { s: 12, b: true, c: c.ink });
        D.text(z.g, r.found.toFixed(1), z.W - 70, y + 18, { s: 12.5, b: true, c: c.ink });
      });
      if (f.end) banner(z, z.H - 40, `${f.tot.toFixed(1)} weak spots, severity score ${f.sevw.toFixed(1)}`, z.p.plan === 'risk');
    }
  });
})();

/* =====================================================================================================
   Ops 1.2  Is version B really better? Confidence intervals and a z test on two pass rates
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { panel } = ASZ;
  const { banner } = CYP;
  const ci = (p, n) => { const h = 1.96 * Math.sqrt(p * (1 - p) / n); return [Math.max(0, p - h), Math.min(1, p + h)]; };
  trace('aseval', {
    title: 'Version A against version B: real gain or noise?',
    sub: 'Both versions run the same frozen test set. Each bar is a 95 percent confidence interval around the pass rate. Change the number of test cases and the pass rates, and see when the gap becomes real.',
    W: 660, H: 320,
    params: [
      { k: 'n', label: 'Test cases per version', min: 50, max: 2000, step: 50, v: 100 },
      { k: 'a', label: 'Version A pass rate (percent)', min: 50, max: 99, step: 1, v: 85 },
      { k: 'b', label: 'Version B pass rate (percent)', min: 50, max: 99, step: 1, v: 89 }
    ],
    tips: [
      { t: 'Play it: 85 against 89 on 100 cases.', play: true },
      { t: 'Same rates on 1,000 cases.', set: { n: 1000 }, play: true },
      { t: 'A tiny gap of 1 point, even on 2,000 cases.', set: { n: 2000, b: 86 }, play: true }
    ],
    frames(p) {
      const n = +p.n, a = +p.a / 100, b = +p.b / 100, A = ci(a, n), B = ci(b, n);
      const pool = (a + b) / 2, se = Math.sqrt(pool * (1 - pool) * 2 / n), z = se ? (b - a) / se : 0;
      return [
        { s: 1, A, B, a, b, say: `Version A passes ${p.a} percent of ${n} cases. Its interval runs from ${(A[0] * 100).toFixed(1)} to ${(A[1] * 100).toFixed(1)} percent.` },
        { s: 2, A, B, a, b, say: `Version B passes ${p.b} percent. Its interval runs from ${(B[0] * 100).toFixed(1)} to ${(B[1] * 100).toFixed(1)} percent.` },
        { s: 3, A, B, a, b, z, end: true, say: `z = ${z.toFixed(2)}. ${Math.abs(z) > 1.96 ? 'Beyond 1.96, so the difference is unlikely to be chance.' : 'Within 1.96, so the gap could be noise. Use more cases before claiming a win.'}` }
      ];
    },
    paint(z, f) {
      const c = z.col, lo = 0.5, X = v => 60 + (v - lo) / (1 - lo) * (z.W - 90);
      D.line(z.g, X(0.5), 150, X(1), 150, c.line, 1.5);
      [0.5, 0.6, 0.7, 0.8, 0.9, 1].forEach(v => { D.line(z.g, X(v), 146, X(v), 154, c.line, 1.2); D.text(z.g, Math.round(v * 100) + '%', X(v), 170, { a: 'center', s: 11, c: c.ink2 }); });
      const row = (y, nm, I, p, col) => { D.text(z.g, nm, 16, y + 5, { s: 13, b: true, c: col });
        MLZ.rr(z.g, X(I[0]), y - 8, Math.max(3, X(I[1]) - X(I[0])), 16, 5, { fill: CYP.tint(z, col === '#2563eb' ? 'blue' : 'orange', 0.45) });
        D.circle(z.g, X(p), y, 6, { fill: col }); };
      row(50, 'A', f.A, f.a, '#2563eb');
      if (f.s >= 2) row(100, 'B', f.B, f.b, '#ea580c');
      if (f.end) panel(z, 16, 188, z.W - 32, 76, 'Two proportion z test', `z = ${f.z.toFixed(2)}. The rule of thumb: beyond 1.96 either way means a real difference at the 95 percent level.`, Math.abs(f.z) > 1.96 ? 'green' : 'orange');
      if (f.end) banner(z, z.H - 40, Math.abs(f.z) > 1.96 ? `z = ${f.z.toFixed(2)}: real difference` : `z = ${f.z.toFixed(2)}: could be noise`, Math.abs(f.z) > 1.96);
    }
  });
})();

/* =====================================================================================================
   Ops 2.1  Twelve weeks of drift: when does the alert fire, and how long does harm last?
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner } = CYP;
  const SERIES = {
    none: w => 0.03 + 0.01 * Math.sin(w),
    slow: w => 0.02 + 0.03 * w,
    sudden: w => w < 6 ? 0.03 + 0.01 * Math.sin(w) : 0.36 + 0.02 * Math.sin(w)
  };
  trace('asmonitor', {
    title: 'Twelve weeks of drift: when does anyone notice?',
    sub: 'Each week the monitor computes PSI on a key input. Above 0.25 the model is making many poor decisions. An alert fires when PSI crosses your threshold. Then either a person reacts in about two weeks, or an automatic fallback switches to a safe rule at once. Blue dots: model in use, red: drifted model still deciding, green: safe fallback in use. Made up data.',
    W: 660, H: 330,
    params: [
      { k: 'kind', label: 'What happens to the data', type: 'select', v: 'sudden', opts: [['none', 'Nothing changes'], ['slow', 'Slow, steady drift'], ['sudden', 'Sudden shift in week 6']] },
      { k: 'th', label: 'Alert threshold (PSI)', min: 0.1, max: 0.3, step: 0.05, v: 0.2 },
      { k: 'act', label: 'Response', type: 'select', v: 'human', opts: [['human', 'Alert a person (about 2 weeks to act)'], ['auto', 'Automatic fallback to a safe rule']] }
    ],
    tips: [
      { t: 'Play it: a sudden shift, a person responds.', play: true },
      { t: 'Same shift with an automatic fallback.', set: { act: 'auto' }, play: true },
      { t: 'Slow drift with a loose threshold of 0.3.', set: { kind: 'slow', th: 0.3, act: 'human' }, play: true }
    ],
    frames(p) {
      const th = +p.th, f = SERIES[p.kind], wk = [], fr = [];
      let alert = -1, off = 99, harm = 0;
      for (let w = 1; w <= 12; w++) {
        const v = Math.max(0, f(w));
        if (alert < 0 && v > th) { alert = w; off = p.act === 'auto' ? w : w + 2; }
        const live = w < off, bad = live && v > 0.25;
        if (bad) harm++;
        wk.push({ w, v, live, bad });
        fr.push({ wk: wk.slice(), alert, say: `Week ${w}: PSI ${v.toFixed(2)}.${w === alert ? ' Alert fires.' : ''}${w === off ? ' The model is switched to the safe fallback.' : ''}${bad ? ' The drifted model is still deciding, causing harm.' : ''}` });
      }
      fr.push({ wk, alert, harm, end: true, say: alert < 0 ? 'No alert in 12 weeks.' + (harm ? ` But ${harm} weeks were above 0.25. The threshold is too loose.` : ' The data stayed stable.') : `Alert in week ${alert}. Weeks of harm: ${harm}. ${p.act === 'auto' ? 'The automatic fallback stopped harm at once.' : 'Human response time let harm continue.'}` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, x0 = 50, x1 = z.W - 20, y0 = 20, y1 = 230, X = w => x0 + (w - 0.5) / 12 * (x1 - x0), Y = v => y1 - Math.min(v, 0.5) / 0.5 * (y1 - y0);
      D.line(z.g, x0, y1, x1, y1, c.line, 1.5);
      [0, 0.1, 0.25, 0.5].forEach(v => D.text(z.g, v.toFixed(2), x0 - 6, Y(v) + 4, { a: 'right', s: 10.5, c: c.ink2 }));
      MLZ.rr(z.g, x0, Y(0.5), x1 - x0, Y(0.25) - Y(0.5), 0, { fill: CYP.tint(z, 'red', 0.12) });
      D.line(z.g, x0, Y(+z.p.th), x1, Y(+z.p.th), c.ink, 1.5, [5, 4]);
      D.text(z.g, 'alert threshold', x1 - 4, Y(+z.p.th) - 6, { a: 'right', s: 11, b: true, c: c.ink });
      for (let w = 1; w <= 12; w++) D.text(z.g, 'w' + w, X(w), y1 + 16, { a: 'center', s: 10.5, c: c.ink2 });
      f.wk.forEach((q, i) => {
        if (i) D.line(z.g, X(f.wk[i - 1].w), Y(f.wk[i - 1].v), X(q.w), Y(q.v), c.ink2, 1.6);
        D.circle(z.g, X(q.w), Y(q.v), 6, { fill: q.bad ? '#dc2626' : q.live ? '#2563eb' : '#16a34a' });
      });
      if (f.alert > 0 && f.wk.length >= f.alert) D.text(z.g, 'alert', X(f.alert), y1 - 8, { a: 'center', s: 11, b: true, c: c.red });
      if (f.end) banner(z, z.H - 40, f.harm ? `${f.harm} week${f.harm === 1 ? '' : 's'} of harm` : 'No weeks of harm', !f.harm);
    }
  });
})();

/* =====================================================================================================
   Ops 2.2  Shift left: where does each problem get caught, and what does the fix cost?
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { stages } = ASZ;
  const { banner } = CYP;
  const ST = ['Design', 'Data', 'Build', 'Test', 'Deploy', 'Operate'], COST = [1, 2, 5, 10, 20, 100];
  const GATE = { 0: 'tm', 1: 'dv', 3: 'st', 4: 'dc' };
  const ISS = [
    { t: 'Agent can send email with no approval step', born: 0, by: [0, 3] },
    { t: 'Scraped dataset from an unverified source', born: 1, by: [1] },
    { t: 'Retrieved documents can carry injected instructions', born: 2, by: [3] },
    { t: 'Model endpoint left without authentication', born: 4, by: [4] }
  ];
  trace('assdlc', {
    title: 'Shift left: catch problems early, pay less',
    sub: 'Four made up problems enter an AI project at different stages. Each gate can catch some of them. A problem no gate catches is found in operation, as an incident. Fix costs grow at each stage (relative units, a rule of thumb).',
    W: 660, H: 330,
    params: [
      { k: 'tm', label: 'Threat model at design', type: 'check', v: false },
      { k: 'dv', label: 'Data source verification', type: 'check', v: true },
      { k: 'st', label: 'Security test suite before release', type: 'check', v: true },
      { k: 'dc', label: 'Deployment checklist', type: 'check', v: false }
    ],
    tips: [
      { t: 'Play it: no threat model and no deployment checklist.', play: true },
      { t: 'Every gate on.', set: { tm: true, dc: true }, play: true },
      { t: 'No gates at all.', set: { tm: false, dv: false, st: false, dc: false }, play: true }
    ],
    frames(p) {
      let total = 0;
      const res = ISS.map(q => { const at = q.by.find(s => p[GATE[s]]); const where = at === undefined ? 5 : at; total += COST[where]; return { ...q, where }; });
      const fr = res.map((q, k) => ({ res, k, say: `${q.t}: enters at ${ST[q.born].toLowerCase()}, ${q.where === 5 ? 'no gate catches it, so it is found in operation' : 'caught at ' + ST[q.where].toLowerCase()}. Fix cost ${COST[q.where]}.` }));
      fr.push({ res, k: 4, total, end: true, say: `Total fix cost ${total} units. With every gate on it would be ${1 + 2 + 10 + 20} units.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      const xs = stages(z, ST.map((s, i) => `${s}\ncost ${COST[i]}`), 14, ST.map((_, i) => GATE[i] ? (z.p[GATE[i]] ? 'ok' : 'off') : i === 5 ? 'warn' : ''), { gap: 8, h: 54 });
      f.res.forEach((q, i) => {
        if (i > f.k) return;
        const y = 96 + i * 46;
        D.text(z.g, q.t, 16, y, { s: MLZ.fit(z.g, q.t, z.W - 32, 12, { b: true }), b: true, c: c.ink });
        D.line(z.g, xs[q.born], y + 18, xs[q.where], y + 18, c.ink2, 2);
        D.circle(z.g, xs[q.born], y + 18, 6, { fill: c.surf, stroke: c.ink, w: 2 });
        D.circle(z.g, xs[q.where], y + 18, 8, { fill: q.where === 5 ? '#dc2626' : '#16a34a' });
      });
      if (f.end) banner(z, z.H - 40, `Total fix cost: ${f.total} units`, f.total <= 33);
    }
  });
})();

/* =====================================================================================================
   Ops 2.3  Pick a role: which skills does it lean on, and which chapters come first?
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { panel } = ASZ;
  const { banner } = CYP;
  const SK = ['Security', 'Machine learning', 'Governance and law', 'Communication'];
  const ROLE = {
    eng: { t: 'AI security engineer', s: [5, 4, 2, 3], path: 'Threat modelling, prompt injection, agents, supply chain, secure lifecycle', cert: 'Portfolio first. Security basics plus a guarded RAG demo.' },
    red: { t: 'AI red teamer', s: [5, 3, 1, 4], path: 'Threat landscape, prompt level threats, robustness, red teaming, evaluation', cert: 'Portfolio of sandboxed test suites and clear reports.' },
    gov: { t: 'AI governance and risk analyst', s: [2, 2, 5, 5], path: 'Model risk, NIST AI RMF, ISO 42001, EU AI Act, impact assessments', cert: 'IAPP AIGP or ISO/IEC 42001 lead implementer.' },
    rai: { t: 'Responsible AI scientist', s: [1, 5, 3, 4], path: 'Fairness, explainability, documentation, evaluation, human oversight', cert: 'Portfolio: a fairness audit notebook with mitigation.' },
    aud: { t: 'AI auditor', s: [3, 2, 5, 4], path: 'ISO 42001, model risk, EU AI Act, monitoring, impact assessments', cert: 'ISACA AAIA or ISO/IEC 42001 lead auditor.' }
  };
  trace('ascareers', {
    title: 'Pick a role and see what it takes',
    sub: 'Each role leans on four skills, scored 0 to 5. Step through to see the skills, the chapters to study first, and a useful next step. A simplified guide.',
    W: 660, H: 270,
    params: [{ k: 'r', label: 'Role', type: 'select', v: 'eng', opts: Object.entries(ROLE).map(([k, v]) => [k, v.t]) }],
    tips: [
      { t: 'Play it: AI security engineer.', play: true },
      { t: 'AI governance and risk analyst.', set: { r: 'gov' }, play: true },
      { t: 'Responsible AI scientist.', set: { r: 'rai' }, play: true }
    ],
    frames(p) {
      const R = ROLE[p.r];
      return SK.map((s, i) => ({ k: i, say: `${s}: ${R.s[i]} of 5 for a ${R.t.toLowerCase()}.` })).concat([
        { k: 4, say: `Study first: ${R.path}.` },
        { k: 5, end: true, say: `Next step: ${R.cert}` }]);
    },
    paint(z, f) {
      const c = z.col, R = ROLE[z.p.r], bw = 220;
      D.text(z.g, R.t, 16, 22, { s: 14, b: true, c: c.ink });
      SK.forEach((s, i) => {
        if (i > f.k) return;
        const y = 44 + i * 40;
        D.text(z.g, s, 16, y + 4, { s: 12, b: true, c: c.ink });
        for (let j = 0; j < 5; j++) MLZ.rr(z.g, 16 + j * (bw / 5), y + 12, bw / 5 - 4, 14, 3, { fill: j < R.s[i] ? CYP.tint(z, 'blue', 0.7) : c.line });
      });
      if (f.k >= 4) panel(z, 270, 14, z.W - 286, 110, 'Study these chapters first', R.path, 'green');
      if (f.k >= 5) panel(z, 270, 136, z.W - 286, 76, 'Next step', R.cert, 'purple');
      if (f.end) banner(z, z.H - 40, `${R.t}: start with your strongest skill`, true);
    }
  });
})();

/* =====================================================================================================
   Foundations 3.1  Build the practice lab layer by layer for your own computer
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { panel } = ASZ;
  const { banner } = CYP;
  const OS = {
    win: { t: 'Windows', uv: 'powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"', act: '.venv\\Scripts\\activate', ol: 'irm https://ollama.com/install.ps1 | iex  (or OllamaSetup.exe)' },
    mac: { t: 'macOS', uv: 'curl -LsSf https://astral.sh/uv/install.sh | sh', act: 'source .venv/bin/activate', ol: 'curl -fsSL https://ollama.com/install.sh | sh  (or Ollama.dmg)' },
    lin: { t: 'Linux', uv: 'curl -LsSf https://astral.sh/uv/install.sh | sh', act: 'source .venv/bin/activate', ol: 'curl -fsSL https://ollama.com/install.sh | sh' }
  };
  const model = r => r >= 16 ? ['llama3.1:8b', 4.9] : r >= 8 ? ['llama3.2', 2.0] : ['llama3.2:1b', 1.3];
  trace('aslab', {
    title: 'Build your practice lab, one layer at a time',
    sub: 'Pick your computer, its memory and the library groups you want. Each step adds one layer of the lab and shows the command for your system. The model choice follows your memory.',
    W: 660, H: 380,
    params: [
      { k: 'os', label: 'Your computer', type: 'select', v: 'win', opts: Object.entries(OS).map(([k, v]) => [k, v.t]) },
      { k: 'ram', label: 'Memory (RAM) in GB', type: 'range', v: 8, min: 4, max: 32, step: 4 },
      { k: 'rai', label: 'Responsible AI group (fairlearn, SHAP)', type: 'check', v: true },
      { k: 'pii', label: 'Personal data group (Presidio)', type: 'check', v: true },
      { k: 'sec', label: 'Model security group (PyTorch, ART, Opacus)', type: 'check', v: false }
    ],
    tips: [
      { t: 'Play it for a Windows laptop with 8 GB.', play: true },
      { t: 'A Mac with 16 GB and every group.', set: { os: 'mac', ram: 16, sec: true }, play: true },
      { t: 'A small Linux machine with 4 GB.', set: { os: 'lin', ram: 4, sec: false }, play: true }
    ],
    frames(p) {
      const O = OS[p.os], [m, gb] = model(p.ram);
      const libs = ['numpy pandas scikit-learn jupyterlab'].concat(p.rai ? ['fairlearn shap'] : [], p.pii ? ['presidio_analyzer presidio_anonymizer'] : [], p.sec ? ['torch opacus adversarial-robustness-toolbox safetensors'] : []);
      return [
        { k: 0, cmd: `${O.t} with ${p.ram} GB of RAM`, say: `Layer 1: your ${O.t} computer with ${p.ram} GB of memory. Everything in the lab runs here.` },
        { k: 1, cmd: `${O.uv}\nuv python install 3.12`, say: 'Layer 2: install uv, then Python 3.12. It suits garak (3.11 or newer) and PyRIT (up to 3.13).' },
        { k: 2, cmd: `mkdir aisec-lab\ncd aisec-lab\nuv venv --python 3.12 .venv\n${O.act}`, say: 'Layer 3: a private virtual environment called .venv, so the lab never breaks other Python projects.' },
        { k: 3, cmd: libs.map(l => 'uv pip install ' + l).join('\n') + (p.pii ? '\npython -m spacy download en_core_web_lg' : ''), say: `Layer 4: ${libs.length} library group${libs.length > 1 ? 's' : ''}. Add the others when you reach their chapters.` },
        { k: 4, cmd: `${O.ol}\nollama pull ${m}`, say: `Layer 5: Ollama runs ${m} (about ${gb} GB) on localhost port 11434.` },
        { k: 5, cmd: 'uv venv --python 3.12 .venv-llmtest\nuv pip install garak pyrit inspect-ai openai\npython -m garak --target_type ollama --target_name ' + m, say: 'Layer 6: test tools in their own environment, pointed only at your local model.' },
        { k: 6, end: true, cmd: 'Every target is localhost. Only fake data.', say: `Lab ready: ${O.t}, Python 3.12, ${libs.length} library groups, ${m} and four test tools, all on your own computer.` }
      ];
    },
    paint(z, f) {
      const c = z.col, [m] = model(z.p.ram);
      const L = [`${OS[z.p.os].t}, ${z.p.ram} GB RAM`, 'Python 3.12 with uv', 'Lab environment .venv', 'Libraries by group', `Ollama: ${m}`, 'garak, PyRIT, Inspect, promptfoo'];
      const cols = ['blue', 'green', 'green', 'purple', 'orange', 'red'];
      const x = 16, w = 270, h = 40, base = 290;
      L.forEach((t, i) => {
        if (i > f.k) return;
        const y = base - i * (h + 6);
        MLZ.rr(z.g, x, y, w, h, 8, { fill: CYP.tint(z, cols[i], i === f.k && !f.end ? 0.45 : 0.2), stroke: i === f.k && !f.end ? c.cv : c.line, w: i === f.k && !f.end ? 2.2 : 1.2 });
        D.text(z.g, t, x + w / 2, y + h / 2 + 5, { a: 'center', s: MLZ.fit(z.g, t, w - 16, 12.5, { b: true }), b: true, c: c.ink });
      });
      const lines = [];
      String(f.cmd).split('\n').forEach(ln => {
        let cur = '';
        ln.split(' ').forEach(wd => { if (cur && (cur + ' ' + wd).length > 42) { lines.push(cur); cur = '  ' + wd; } else cur = cur ? cur + ' ' + wd : wd; });
        lines.push(cur);
      });
      MLZ.rr(z.g, 304, 14, z.W - 320, 30 + lines.length * 16, 10, { fill: c.surf, stroke: c.line, w: 1.2 });
      D.text(z.g, f.end ? 'Lab rule' : 'Command for this layer', 314, 32, { s: 12.5, b: true, c: c.ink });
      lines.forEach((ln, i) => D.text(z.g, ln, 314, 52 + i * 16, { s: MLZ.fit(z.g, ln, z.W - 340, 11.5), c: c.ink2, mono: true }));
      if (f.k >= 4) panel(z, 304, 230, z.W - 320, 60, 'Stays on this computer', 'Ollama answers on http://localhost:11434. Test tools may target nothing else.', 'green');
      if (f.end) banner(z, z.H - 40, 'Lab ready, everything runs on your own computer', true);
    }
  });
})();
