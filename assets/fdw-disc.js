/* ===== Forward Deployed Engineer, section 2: Discovery and scoping. Animations built with CW.trace
   (assets/clearwhy.js) and the FDZ helpers (assets/fdwidgets.js).

   FDD helpers for this file (z is the widget, every size in canvas pixels):
     FDD.clip(z, s, w, o)            cut a string with an ellipsis so it fits w pixels at font o
     FDD.lines(z, s, w, n, o)        wrap a string into at most n lines that fit w, the last one cut with an ellipsis
     FDD.box(z, x, y, w, h, title, body, o)
                                     FDZ.node, but the body never runs past the bottom of the box
     FDD.list(s)                     the non empty lines of a textarea value, trimmed ===== */
const FDD = (() => {
  const { D } = MLZ;
  function clip(z, s, w, o = {}) {
    s = String(s);
    if (MLZ.tw(z.g, s, o) <= w) return s;
    while (s.length > 1 && MLZ.tw(z.g, s + '\u2026', o) > w) s = s.slice(0, -1);
    return s.trimEnd() + '\u2026';
  }
  function lines(z, s, w, n, o = {}) {
    const out = [];
    let line = '';
    const words = String(s).split(/\s+/).filter(Boolean);
    for (let i = 0; i < words.length; i++) {
      const t = line ? line + ' ' + words[i] : words[i];
      if (line && MLZ.tw(z.g, t, o) > w) {
        out.push(line);
        line = words[i];
        if (out.length === n) { out[n - 1] = clip(z, out[n - 1] + ' ' + words.slice(i).join(' '), w, o); return out; }
      } else line = t;
    }
    if (line) out.push(clip(z, line, w, o));
    return out;
  }
  function box(z, x, y, w, h, title, body, o = {}) {
    FDZ.node(z, x, y, w, h, title, '', o);
    if (body) {
      const s = o.s || 11.5, lh = s + 3.5, n = Math.max(1, Math.floor((h - 26) / lh));
      lines(z, body, w - 16, n, { s }).forEach((t, i) => D.text(z.g, t, x + 8, y + 34 + i * lh, { s, c: o.dim ? z.col.ink2 : z.col.ink2 }));
    }
    return { x, y, w, h };
  }
  const list = s => String(s).split('\n').map(t => t.trim()).filter(Boolean);
  return { clip, lines, box, list };
})();

/* =====================================================================================================
   2.1  Five whys: grow a cause chain from a symptom and check that the root is something you can act on
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const PRESET = {
    claims: ['Insurance claims take 9 days to pay', 'Each claim waits in a shared inbox\nThe inbox has no owner on Mondays\nTriage is done by hand from scanned PDFs\nThe claims system cannot read the PDF forms\nNobody wrote a parser for the new form layout'],
    report: ['The monthly sales report is always late', 'Three regions send their numbers by email\nEach region uses its own spreadsheet layout\nAn analyst copies the numbers by hand\nThe regions never agreed one template\nNo one owns the report template'],
    blame: ['Orders get lost between the shop and the warehouse', 'The warehouse never sees some orders\nStaff forget to forward them\nStaff are careless'],
    drive: ['Drive through voice orders come out wrong', 'The order taker mishears some customers\nThe audio has engine and wind noise\nThe test data was recorded in a quiet room\nNobody recorded real lanes before the build']
  };
  const BLAME = ['careless', 'lazy', 'stupid', 'human error', 'bad attitude', 'do not care', 'incompetent', 'forget', 'forgot'];
  function verdict(t) {
    const w = FDZ.words(t);
    const blame = BLAME.find(b => (' ' + w.join(' ') + ' ').includes(' ' + b + ' '));
    if (blame) return ['blame', `It blames people ("${blame}"). People forget when a process lets them. Ask why once more.`];
    if (w.length < 4) return ['vague', 'It is too short to act on. Say what system, rule or step causes it.'];
    return ['ok', 'It names a step, rule or system the team can change.'];
  }
  CW.trace('fddiscwhys', {
    title: 'Five whys: from a symptom to a root cause you can fix',
    sub: 'Type the symptom a customer complains about and your answers to each why, one per line. Each Step asks why once and adds one link to the chain. The last Step checks that the root is something you can act on.',
    ask: 'A claims manager says: we need a faster claims screen. Is a faster screen what will make claims pay out sooner?',
    rule: 'ASK WHY UNTIL THE ANSWER IS A STEP YOU CAN CHANGE, NOT A PERSON TO BLAME',
    take: f => f[f.length - 1].v === 'ok' ? 'The root cause is a step the team can change. Fix it, then check that the symptom the customer feels goes away.' : 'A root cause that blames people or stays vague cannot be fixed with software or process. Keep asking why.',
    W: 660, H: 420,
    params: [
      { k: 'pick', label: 'Example', type: 'select', v: 'claims', opts: [['claims', 'Claims pay out slowly'], ['report', 'The monthly report is late'], ['drive', 'Voice orders come out wrong'], ['blame', 'Lost orders (a chain that ends in blame)'], ['mine', 'My own symptom']] },
      { k: 'sym', label: 'The symptom, as the customer says it', type: 'text', v: PRESET.claims[0] },
      { k: 'ans', label: 'Your answer to each why, one per line (2 to 5 lines)', type: 'area', v: PRESET.claims[1] }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) z.set({ sym: PRESET[z.p.pick][0], ans: PRESET[z.p.pick][1] });
      else if (k !== 'pick' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the claims example. The ask was a faster screen, the root is a missing parser.', set: { pick: 'claims', sym: PRESET.claims[0], ans: PRESET.claims[1] }, play: true },
      { t: 'Play the lost orders chain. It stops at blaming staff, and the check fails.', set: { pick: 'blame', sym: PRESET.blame[0], ans: PRESET.blame[1] }, play: true },
      { t: 'Play the drive through chain. It ends at the missing real world recordings.', set: { pick: 'drive', sym: PRESET.drive[0], ans: PRESET.drive[1] }, play: true }
    ],
    code: {
      python: `BLAME = ["careless", "lazy", "human error", "forget"]

def five_whys(symptom, answers):
@s      chain = [symptom]
@w      for answer in answers[:5]:
@a          chain.append(answer)
@r      root = chain[-1]
@b      if any(word in root.lower() for word in BLAME):
@b2         return chain, "blames people, ask why again"
@v      if len(root.split()) < 4:
@v2         return chain, "too vague to act on"
@k      return chain, "a step you can change"`,
      typescript: `const BLAME = ["careless", "lazy", "human error", "forget"];

function fiveWhys(symptom: string, answers: string[]): [string[], string] {
@s   const chain = [symptom];
@w   for (const answer of answers.slice(0, 5)) {
@a     chain.push(answer);
  }
@r   const root = chain[chain.length - 1];
@b   if (BLAME.some((w) => root.toLowerCase().includes(w))) {
@b2     return [chain, "blames people, ask why again"];
  }
@v   if (root.split(" ").length < 4) return [chain, "too vague to act on"];
@k   return [chain, "a step you can change"];
}`
    },
    frames(p) {
      const sym = String(p.sym).trim();
      if (FDZ.words(sym).length < 2) throw new Error('Type the symptom in a few words.');
      const ans = FDD.list(p.ans).slice(0, 5);
      if (ans.length < 2) throw new Error('Write at least two answers, one per line.');
      const [v, why] = verdict(ans[ans.length - 1]);
      const fr = [{ ph: 0, n: 0, say: `The symptom: <b>${FDZ.esc(sym)}</b>. This is what the customer feels, not yet the cause.`, calc: 'chain = [symptom]', line: 's' }];
      ans.forEach((a, i) => fr.push({ ph: 1, n: i + 1, say: `Why ${i + 1}: why does that happen? Because <b>${FDZ.esc(a)}</b>.`, calc: `chain length = ${i + 2}`, line: ['w', 'a'] }));
      fr.push({ ph: 2, n: ans.length, say: `The last answer is the candidate root cause: <b>${FDZ.esc(ans[ans.length - 1])}</b>.`, calc: `root = why ${ans.length}`, line: 'r' });
      fr.push({ ph: 3, n: ans.length, v, say: v === 'ok' ? `<b>Check passed.</b> ${why}` : `<b>Check failed.</b> ${why}`, calc: `root check \u2192 ${v === 'ok' ? 'act on it' : v === 'blame' ? 'blame, ask again' : 'too vague'}`, line: v === 'ok' ? 'k' : v === 'blame' ? ['b', 'b2'] : ['v', 'v2'] });
      fr.forEach(f => { f.ans = ans; f.sym = sym; f.v = v; f.why = why; });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      FDD.box(z, 16, 12, z.W - 32, 46, 'Symptom the customer feels', f.sym, { on: f.ph === 0, col: 'orange' });
      const X = 16, W = 410, H = 42, G = 9;
      let prev = { x: X, y: 12, w: z.W - 32, h: 46 };
      for (let i = 0; i < f.ans.length; i++) {
        const y = 70 + i * (H + G);
        if (i >= f.n) { FDZ.node(z, X + i * 10, y, W - i * 10, H, 'Why ' + (i + 1), '', { dim: true, dash: [5, 4] }); continue; }
        const root = f.ph >= 2 && i === f.ans.length - 1;
        const col = root ? (f.ph >= 3 ? (f.v === 'ok' ? 'green' : 'red') : 'purple') : 'accent';
        const b = { x: X + i * 10, y, w: W - i * 10, h: H };
        D.line(z.g, prev.x + 10 + (i ? 0 : 0), prev.y + prev.h, b.x + 10, b.y, c.ink2, 1.4);
        FDD.box(z, b.x, b.y, b.w, b.h, root ? 'Why ' + (i + 1) + ': root cause' : 'Why ' + (i + 1), f.ans[i], { on: i === f.n - 1 && f.ph === 1 || root, col });
        prev = b;
      }
      const rx = 444, rw = z.W - rx - 16;
      if (f.ph >= 3) {
        const checks = [['Not about blaming people', f.v !== 'blame'], ['Specific enough to act on', f.v !== 'vague'], ['A step, rule or system', f.v === 'ok']];
        FDZ.node(z, rx, 70, rw, 118, 'Root cause check', '', { on: true, col: f.v === 'ok' ? 'green' : 'red' });
        checks.forEach(([t, ok], i) => {
          D.text(z.g, ok ? '\u2713' : '\u2717', rx + 12, 112 + i * 24, { s: 14, b: true, c: ok ? c.green : c.red });
          D.text(z.g, FDD.clip(z, t, rw - 40, { s: 11.5 }), rx + 30, 112 + i * 24, { s: 11.5, c: c.ink });
        });
        FDD.box(z, rx, 198, rw, 128, f.v === 'ok' ? 'Next move' : 'Ask why again', f.v === 'ok' ? 'Fix this step, then check the symptom moves. Write the chain in your discovery notes.' : f.why, { col: 'yellow' });
        FDZ.banner(z, f.v === 'ok' ? 'Root cause you can act on' : 'Not a root cause yet', f.v === 'ok');
      } else if (f.ph >= 1) {
        FDD.box(z, rx, 70, rw, 96, 'Depth so far', `${f.n} why${f.n > 1 ? 's' : ''} asked. Most real chains need 3 to 5.`, { col: 'accent' });
      }
    }
  });
})();

/* =====================================================================================================
   2.1  The Mom Test: grade each interview question as past behaviour, future guess or opinion, and rewrite it
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const FUTURE = ['would you', 'will you', 'could you', 'if we', 'if you had', 'imagine', 'how much would', 'would it', 'are you going'];
  const OPINION = ['do you like', 'do you think', 'is it a good', 'what do you think', 'do you want', 'would you like', 'is this useful', 'how do you feel', 'love'];
  const PAST = ['last time', 'tell me about', 'walk me through', 'when did', 'how did', 'what happened', 'how do you', 'how often', 'how long did', 'show me', 'what did'];
  function grade(q) {
    const t = ' ' + FDZ.words(q).join(' ') + ' ';
    const has = l => l.find(k => t.includes(' ' + k + ' ') || t.includes(' ' + k));
    if (has(OPINION)) return ['opinion', 'Opinion', 'People are polite about your idea. Praise costs them nothing.', 'Tell me about the last time this went wrong. What did you do?'];
    if (has(FUTURE)) return ['future', 'Future guess', 'People are bad at predicting what they will do or pay.', 'When did you last try to solve this? What did it cost you?'];
    if (has(PAST)) return ['past', 'Past behaviour', 'It asks for facts that already happened. Keep it.', ''];
    return ['unclear', 'Unclear', 'It is not clearly about something that happened. Anchor it in a real event.', 'Walk me through the last time you did this, step by step.'];
  }
  const PRESET = {
    bad: ['Would you use a tool that reads claim forms for you?', 'Do you like the idea of an AI assistant?', 'Walk me through the last claim you processed.', 'How much would you pay for this?'],
    good: ['Tell me about the last time a claim was late.', 'How do you check a claim form today?', 'What did you do when the scanner broke last month?', 'How long did last Monday\u2019s inbox take you?']
  };
  CW.trace('fddiscmom', {
    title: 'The Mom Test: is this question about the past?',
    sub: 'Write four questions you plan to ask a user. Each Step grades one: past behaviour is good evidence, future guesses and opinions are not. Weak questions get a rewrite you can use.',
    ask: 'You ask a nurse: would you use an app that fills in these forms for you? She says yes, of course. Does that yes tell you she will use it?',
    rule: 'ASK WHAT THEY DID, NOT WHAT THEY WOULD DO OR WHAT THEY THINK OF YOUR IDEA',
    take: f => `${f[f.length - 1].good} of 4 questions ask about the past. Facts about last week beat compliments about next year.`,
    W: 660, H: 420,
    params: [
      { k: 'pick', label: 'Example', type: 'select', v: 'bad', opts: [['bad', 'A first draft with weak questions'], ['good', 'A rewritten set'], ['mine', 'My own questions']] },
      { k: 'q1', label: 'Question 1', type: 'text', v: PRESET.bad[0] },
      { k: 'q2', label: 'Question 2', type: 'text', v: PRESET.bad[1] },
      { k: 'q3', label: 'Question 3', type: 'text', v: PRESET.bad[2] },
      { k: 'q4', label: 'Question 4', type: 'text', v: PRESET.bad[3] }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) { const s = PRESET[z.p.pick]; z.set({ q1: s[0], q2: s[1], q3: s[2], q4: s[3] }); }
      else if (k !== 'pick' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the first draft. Only one of the four questions asks about the past.', set: { pick: 'bad', q1: PRESET.bad[0], q2: PRESET.bad[1], q3: PRESET.bad[2], q4: PRESET.bad[3] }, play: true },
      { t: 'Play the rewritten set. Every question asks about a real event.', set: { pick: 'good', q1: PRESET.good[0], q2: PRESET.good[1], q3: PRESET.good[2], q4: PRESET.good[3] }, play: true },
      { t: 'Change question 4 to: Would you recommend this to a friend? Then play.', set: { pick: 'mine', q4: 'Would you recommend this to a friend?' }, play: true }
    ],
    code: {
      python: `def grade(question):
@t      q = question.lower()
@o      if any(k in q for k in OPINION):
@o2         return "opinion"
@f      if any(k in q for k in FUTURE):
@f2         return "future guess"
@p      if any(k in q for k in PAST):
@p2         return "past behaviour"
@u      return "unclear"`,
      typescript: `function grade(question: string): string {
@t   const q = question.toLowerCase();
@o   if (OPINION.some((k) => q.includes(k))) return "opinion";
@f   if (FUTURE.some((k) => q.includes(k))) return "future guess";
@p   if (PAST.some((k) => q.includes(k))) return "past behaviour";
@u   return "unclear";
}`
    },
    frames(p) {
      const qs = [p.q1, p.q2, p.q3, p.q4].map(q => String(q).trim());
      if (qs.some(q => FDZ.words(q).length < 3)) throw new Error('Write each of the four questions in at least three words.');
      const gs = qs.map(grade);
      const fr = [{ ph: 0, k: -1, say: 'Four questions for one interview. Each Step grades one of them.' }];
      let good = 0;
      gs.forEach((g, i) => {
        if (g[0] === 'past') good++;
        fr.push({ ph: 1, k: i, say: `Question ${i + 1}: <b>${g[1]}</b>. ${g[2]}${g[3] ? ` Try instead: <i>${FDZ.esc(g[3])}</i>` : ''}`, calc: `q${i + 1} \u2192 ${g[1].toLowerCase()}`, line: { opinion: ['o', 'o2'], future: ['f', 'f2'], past: ['p', 'p2'], unclear: 'u' }[g[0]] });
      });
      fr.push({ ph: 2, k: 4, say: `${good} of 4 questions ask about past behaviour. ${good >= 3 ? 'This interview will give you facts.' : 'Use the rewrites before the interview.'}`, calc: `past = ${good} of 4` });
      fr.forEach(f => { f.qs = qs; f.gs = gs; f.good = good; });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      const COL = { past: 'green', future: 'orange', opinion: 'red', unclear: 'yellow' };
      const rh = 74, gap = 10, qw = 300, rx = 16 + qw + 120;
      D.text(z.g, 'Your question', 16, 16, { s: 11.5, b: true, c: c.ink2 });
      D.text(z.g, 'Grade', 16 + qw + 60, 16, { a: 'center', s: 11.5, b: true, c: c.ink2 });
      D.text(z.g, 'Better question', rx, 16, { s: 11.5, b: true, c: c.ink2 });
      f.qs.forEach((q, i) => {
        const y = 24 + i * (rh + gap);
        const done = f.k >= i;
        FDD.box(z, 16, y, qw, rh, 'Question ' + (i + 1), q, { on: f.k === i, col: done ? COL[f.gs[i][0]] : undefined, dim: !done && f.ph > 0 && f.k < i });
        if (!done) return;
        const g = f.gs[i];
        const pw = MLZ.tw(z.g, g[1], { s: 10.5, b: true }) + 18;
        FDZ.pill(z, 16 + qw + 60 - pw / 2, y + rh / 2 - 10, g[1], COL[g[0]], { s: 10.5 });
        if (g[3]) FDD.box(z, rx, y, z.W - rx - 16, rh, 'Rewrite', g[3], { col: 'green' });
        else FDD.box(z, rx, y, z.W - rx - 16, rh, 'Keep it', 'Already about a real event.', { col: 'green', on: false });
      });
      if (f.ph >= 2) FDZ.banner(z, `${f.good} of 4 questions ask about the past`, f.good >= 3);
    }
  });
})();

/* =====================================================================================================
   2.2  System map: draw the customer's systems and data flows, classify each arrow and flag the risky ones
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const KIND = {
    api: ['API', 'green', 'A documented interface. Ask for rate limits and a test account.'],
    db: ['Database', 'accent', 'Direct reads. Ask for a read replica, never the live primary.'],
    file: ['File drop', 'purple', 'Batch files. Ask for the schedule, format and who fixes a bad file.'],
    manual: ['Manual', 'red', 'A person copies data by hand. Ask how often and how many mistakes.'],
    ui: ['UI only', 'orange', 'Only reachable through a screen. Ask for an export or an API.']
  };
  const PRESET = {
    claims: 'Email inbox -> Claims system : manual : claims team\nClaims system -> Policy system : api : IT apps\nPolicy system -> Data warehouse : file : data team\nClaims system -> Payments : db : finance IT\nBroker portal -> Claims system : ui : ?',
    shop: 'Web shop -> Orders DB : db : web team\nOrders DB -> Warehouse system : file : logistics\nWarehouse system -> Carrier : api : logistics\nSupport inbox -> Orders DB : manual : ?',
    clinic: 'Booking app -> Patient record : api : clinical IT\nPatient record -> Lab system : api : lab IT\nLab system -> Billing : file : ?\nFax machine -> Patient record : manual : front desk'
  };
  function parse(txt) {
    const rows = FDD.list(txt);
    if (!rows.length) throw new Error('Add at least one line such as: Shop -> Orders DB : db : web team');
    if (rows.length > 7) throw new Error('Keep the map to 7 arrows or fewer, so it stays readable.');
    const sys = [], links = [];
    rows.forEach((r, i) => {
      const m = /^(.+?)\s*->\s*(.+?)\s*:\s*(\w+)\s*(?::\s*(.*))?$/.exec(r);
      if (!m) throw new Error(`Line ${i + 1} should look like: From -> To : api : owner`);
      const kind = m[3].toLowerCase();
      if (!KIND[kind]) throw new Error(`Line ${i + 1}: the kind must be api, db, file, manual or ui.`);
      [m[1], m[2]].forEach(n => { if (!sys.includes(n)) sys.push(n); });
      const owner = (m[4] || '').trim();
      links.push({ a: m[1], b: m[2], kind, owner: owner && owner !== '?' ? owner : '' });
    });
    if (sys.length > 7) throw new Error('Keep the map to 7 systems or fewer.');
    return { sys, links };
  }
  CW.trace('fdsysmap', {
    title: 'Map the systems before you write code',
    sub: 'Write one data flow per line as From -> To : kind : owner, where kind is api, db, file, manual or ui. The trace draws the systems, classifies each arrow, colours the risky ones and lists what to ask each owner.',
    ask: 'Your AI app must read claims. The claims system takes data from an inbox, a broker portal and a policy system. Which of those flows will break first?',
    rule: 'MANUAL, UI ONLY OR NO OWNER = A RISK TO ASK ABOUT IN WEEK ONE',
    take: f => `${f[f.length - 1].risky} of ${f[f.length - 1].links.length} flows are risky. Each one becomes a question for a named owner in the first week, before it becomes a surprise in the last.`,
    W: 660, H: 420,
    params: [
      { k: 'pick', label: 'Example', type: 'select', v: 'claims', opts: [['claims', 'An insurer\u2019s claims flow'], ['shop', 'A web shop and warehouse'], ['clinic', 'A small clinic'], ['mine', 'My own map']] },
      { k: 'map', label: 'Flows, one per line: From -> To : kind : owner (? if unknown)', type: 'area', v: PRESET.claims }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) z.set({ map: PRESET[z.p.pick] });
      else if (k !== 'pick' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the claims flow. The broker portal is UI only and has no owner.', set: { pick: 'claims', map: PRESET.claims }, play: true },
      { t: 'Play the clinic. A fax machine still feeds the patient record.', set: { pick: 'clinic', map: PRESET.clinic }, play: true },
      { t: 'Change the shop support inbox owner from ? to support team, then play.', set: { pick: 'mine', map: PRESET.shop.replace('manual : ?', 'manual : support team') }, play: true }
    ],
    code: {
      python: `RISKY = {"manual", "ui"}

def review(flows):
@p      questions = []
@l      for src, dst, kind, owner in flows:
@r          if kind in RISKY or not owner:
@q              who = owner or "who owns this?"
@q2             questions.append(f"{who}: {src} -> {dst} ({kind})")
@d      return questions`,
      typescript: `const RISKY = new Set(["manual", "ui"]);

function review(flows: [string, string, string, string][]): string[] {
@p   const questions: string[] = [];
@l   for (const [src, dst, kind, owner] of flows) {
@r     if (RISKY.has(kind) || !owner) {
@q       const who = owner || "who owns this?";
@q2      questions.push(\`\${who}: \${src} -> \${dst} (\${kind})\`);
    }
  }
@d   return questions;
}`
    },
    frames(p) {
      const { sys, links } = parse(p.map);
      links.forEach(l => { l.risk = l.kind === 'manual' || l.kind === 'ui' || !l.owner; });
      const risky = links.filter(l => l.risk).length;
      const fr = [{ ph: 0, n: 0, say: `${sys.length} systems on the map. Nothing is connected yet.`, calc: `systems = ${sys.length}`, line: 'p' }];
      links.forEach((l, i) => fr.push({ ph: 1, n: i + 1, say: `${FDZ.esc(l.a)} sends data to ${FDZ.esc(l.b)} by <b>${KIND[l.kind][0]}</b>. ${KIND[l.kind][2]}`, calc: `flow ${i + 1}: ${KIND[l.kind][0]}`, line: 'l' }));
      fr.push({ ph: 2, n: links.length, say: risky ? `Colour the risks: <b>${risky}</b> flow${risky > 1 ? 's are' : ' is'} manual, UI only or without an owner.` : 'No flow is manual, UI only or ownerless. Rare, so double check with the owners.', calc: `risky = ${risky} of ${links.length}`, line: 'r' });
      fr.push({ ph: 3, n: links.length, say: risky ? 'Turn every risk into a question for a named person, and book the meetings this week.' : 'Still ask each owner for a test account and the change calendar.', calc: `questions = ${risky}`, line: ['q', 'q2', 'd'] });
      fr.forEach(f => { f.sys = sys; f.links = links; f.risky = risky; });
      return fr;
    },
    paint(z, f) {
      const c = z.col, n = f.sys.length;
      const cx = 212, cy = 186, rx = n > 4 ? 140 : 120, ry = n > 4 ? 138 : 118, bw = 124, bh = 38;
      const pos = {};
      f.sys.forEach((s, i) => {
        const a = -Math.PI / 2 + i * 2 * Math.PI / n;
        pos[s] = { x: cx + rx * Math.cos(a) - bw / 2, y: cy + ry * Math.sin(a) - bh / 2, w: bw, h: bh };
      });
      f.links.forEach((l, i) => {
        if (i >= f.n) return;
        const col = f.ph >= 2 ? (l.risk ? 'red' : 'green') : KIND[l.kind][1];
        FDZ.link(z, pos[l.a], pos[l.b], KIND[l.kind][0], { col, w: f.ph >= 2 && l.risk ? 2.6 : 1.8, dash: f.ph >= 2 && l.risk ? [6, 4] : undefined });
      });
      f.sys.forEach(s => {
        const b = pos[s];
        const hot = f.ph === 1 && f.links[f.n - 1] && (f.links[f.n - 1].a === s || f.links[f.n - 1].b === s);
        MLZ.rr(z.g, b.x, b.y, b.w, b.h, 9, { fill: hot ? FDZ.tint(z, 'accent', 0.3) : c.surf, stroke: hot ? c.accent : c.line, w: hot ? 2.4 : 1.3 });
        D.text(z.g, FDD.clip(z, s, b.w - 12, { s: 11.5, b: true }), b.x + b.w / 2, b.y + 24, { a: 'center', s: 11.5, b: true, c: c.ink });
      });
      const px = 440, pw = z.W - px - 14;
      if (f.ph < 2) {
        D.text(z.g, 'Kinds of flow', px, 26, { s: 12, b: true, c: c.ink2 });
        Object.values(KIND).forEach((k, i) => { FDZ.pill(z, px, 38 + i * 28, k[0], k[1], { s: 10.5 }); });
      } else {
        const qs = f.links.filter(l => l.risk);
        FDZ.node(z, px, 16, pw, 40, f.ph >= 3 ? 'Questions for owners' : 'Risky flows', '', { on: true, col: qs.length ? 'red' : 'green' });
        qs.slice(0, 4).forEach((l, i) => {
          const why = l.kind === 'manual' ? 'how often, how many mistakes' : l.kind === 'ui' ? 'is there an export or API' : 'who can approve access';
          FDD.box(z, px, 64 + i * 74, pw, 66, l.owner || 'Owner unknown', f.ph >= 3 ? `${l.a} to ${l.b}: ${why}?` : `${l.a} to ${l.b} (${KIND[l.kind][0]})`, { col: 'red', s: 11 });
        });
        if (qs.length > 4) D.text(z.g, `and ${qs.length - 4} more`, px, 366, { s: 11, c: c.ink2 });
        if (!qs.length) FDD.box(z, px, 64, pw, 66, 'No risky flow', 'Confirm with each owner anyway.', { col: 'green' });
      }
      if (f.ph >= 3) FDZ.banner(z, f.risky ? `${f.risky} risky flow${f.risky > 1 ? 's' : ''} to raise in week one` : 'No risky flows found', !f.risky);
    }
  });
})();

/* =====================================================================================================
   2.2  Data readiness: score one data source on five axes and decide go or wait
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const ACCESS = { api: ['API or read replica', 2], file: ['Scheduled file drop', 1], ui: ['Screen only, no export', 0], none: ['No access agreed yet', 0] };
  const SENS = { public: ['Public or made up', 2], internal: ['Internal business data', 2], personal: ['Personal data, approved', 1], blocked: ['Personal data, not approved yet', 0] };
  const PRESET = {
    claims: ['Claims table', 'api', 24, 3, 'personal', true],
    sensors: ['Pump sensor feed', 'file', 1, 12, 'internal', false],
    hr: ['Staff records', 'ui', 168, 20, 'blocked', false]
  };
  const fresh = h => h <= 24 ? 2 : h <= 168 ? 1 : 0;
  const qual = n => n <= 5 ? 2 : n <= 20 ? 1 : 0;
  CW.trace('fdsysdata', {
    title: 'Is this data ready? A five axis readiness score',
    sub: 'Describe one data source you need. Each Step scores one axis from 0 to 2: access, freshness, quality, sensitivity and units. Ten points is perfect. Any zero is a blocker, whatever the total.',
    ask: 'A bank gives you a table of trades for a fraud demo. It has blank dates, no units on the amount column and no named owner. Do you start building on Monday?',
    rule: '7 OR MORE POINTS AND NO ZERO = GO. ANY ZERO = WAIT AND FIX IT FIRST',
    take: f => f[f.length - 1].go ? 'Go: build on this source, and keep checking it with a profiler on every new load.' : 'Wait: fix the zero scores first. Building on data you cannot reach, trust or read wastes the weeks you have.',
    W: 660, H: 400,
    params: [
      { k: 'pick', label: 'Example', type: 'select', v: 'claims', opts: [['claims', 'Claims table'], ['sensors', 'Pump sensor feed'], ['hr', 'Staff records'], ['mine', 'My own source']] },
      { k: 'name', label: 'Data source', type: 'text', v: 'Claims table' },
      { k: 'access', label: 'How can you reach it?', type: 'select', v: 'api', opts: Object.entries(ACCESS).map(([k, t]) => [k, t[0]]) },
      { k: 'age', label: 'How old is the newest data, in hours', min: 1, max: 336, v: 24 },
      { k: 'nulls', label: 'Percent of rows with blank or bad key fields', min: 0, max: 50, v: 3 },
      { k: 'sens', label: 'Sensitivity', type: 'select', v: 'personal', opts: Object.entries(SENS).map(([k, t]) => [k, t[0]]) },
      { k: 'units', label: 'Units and meanings written down', type: 'check', v: true }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) { const t = PRESET[z.p.pick]; z.set({ name: t[0], access: t[1], age: t[2], nulls: t[3], sens: t[4], units: t[5] }); }
      else if (k !== 'pick' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the claims table. Every axis scores at least 1.', set: { pick: 'claims', name: 'Claims table', access: 'api', age: 24, nulls: 3, sens: 'personal', units: true }, play: true },
      { t: 'Play the sensor feed. Fresh data, but nobody wrote down the units.', set: { pick: 'sensors', name: 'Pump sensor feed', access: 'file', age: 1, nulls: 12, sens: 'internal', units: false }, play: true },
      { t: 'Play the staff records. Screen only and not approved, so two blockers.', set: { pick: 'hr', name: 'Staff records', access: 'ui', age: 168, nulls: 20, sens: 'blocked', units: false }, play: true }
    ],
    code: {
      python: `def readiness(access, age_hours, null_pct, sens, units_known):
@a      s = {"access": {"api": 2, "file": 1}.get(access, 0)}
@f      s["fresh"] = 2 if age_hours <= 24 else 1 if age_hours <= 168 else 0
@q      s["quality"] = 2 if null_pct <= 5 else 1 if null_pct <= 20 else 0
@s      s["sensitivity"] = {"public": 2, "internal": 2, "personal": 1}.get(sens, 0)
@u      s["units"] = 2 if units_known else 0
@t      total = sum(s.values())
@g      return "go" if total >= 7 and 0 not in s.values() else "wait"`,
      typescript: `function readiness(access: string, ageHours: number, nullPct: number, sens: string, unitsKnown: boolean): string {
@a   const s: Record<string, number> = { access: ({ api: 2, file: 1 } as Record<string, number>)[access] ?? 0 };
@f   s.fresh = ageHours <= 24 ? 2 : ageHours <= 168 ? 1 : 0;
@q   s.quality = nullPct <= 5 ? 2 : nullPct <= 20 ? 1 : 0;
@s   s.sensitivity = ({ public: 2, internal: 2, personal: 1 } as Record<string, number>)[sens] ?? 0;
@u   s.units = unitsKnown ? 2 : 0;
@t   const total = Object.values(s).reduce((a, b) => a + b, 0);
@g   return total >= 7 && !Object.values(s).includes(0) ? "go" : "wait";
}`
    },
    frames(p) {
      if (!FDZ.words(p.name).length) throw new Error('Name the data source.');
      const ax = [
        ['Access', ACCESS[p.access][1], ACCESS[p.access][0], 'a'],
        ['Freshness', fresh(p.age), `newest row is ${p.age} hours old`, 'f'],
        ['Quality', qual(p.nulls), `${p.nulls} percent blank or bad keys`, 'q'],
        ['Sensitivity', SENS[p.sens][1], SENS[p.sens][0], 's'],
        ['Units', p.units ? 2 : 0, p.units ? 'units and meanings written down' : 'units and meanings unknown', 'u']
      ];
      const fr = [{ ph: 0, k: -1, say: `The source: <b>${FDZ.esc(p.name)}</b>. Five questions decide if you can build on it.` }];
      let tot = 0;
      ax.forEach((a, i) => { tot += a[1]; fr.push({ ph: 1, k: i, say: `${a[0]}: ${FDZ.esc(a[2])}. Score <b>${a[1]} of 2</b>.${a[1] === 0 ? ' That is a blocker.' : ''}`, calc: `${a[0].toLowerCase()} = ${a[1]}`, line: a[3] }); });
      const zero = ax.filter(a => a[1] === 0).map(a => a[0]);
      const go = tot >= 7 && !zero.length;
      fr.push({ ph: 2, k: 5, say: `Total <b>${tot} of 10</b>. ${zero.length ? `Blockers: ${zero.join(', ')}.` : 'No blockers.'} ${go ? 'Go.' : 'Wait.'}`, calc: [`total = ${tot}`, `${go ? 'go' : 'wait'}${zero.length ? ' (a zero)' : tot < 7 ? ' (under 7)' : ''}`], line: ['t', 'g'] });
      fr.forEach(f => { f.ax = ax; f.tot = tot; f.go = go; f.zero = zero; });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      FDD.box(z, 16, 12, z.W - 32, 44, 'Data source', z.p.name, { on: true, col: 'accent' });
      f.ax.forEach((a, i) => {
        const y = 70 + i * 50;
        const on = f.k >= i;
        FDD.box(z, 16, y, 380, 42, a[0], on ? a[2] : 'waiting', { dim: !on, dash: on ? undefined : [5, 4], on: f.k === i, col: on ? (a[1] === 0 ? 'red' : a[1] === 1 ? 'yellow' : 'green') : undefined });
        if (on) {
          for (let j = 0; j < 2; j++) MLZ.rr(z.g, 406 + j * 30, y + 10, 24, 22, 5, { fill: j < a[1] ? FDZ.col(z, a[1] === 2 ? 'green' : 'orange') : c.bg, stroke: c.line, w: 1 });
          D.text(z.g, a[1] + ' of 2', 472, y + 26, { s: 12, b: true, c: a[1] ? c.ink : c.red });
        }
      });
      const gx = 530, gw = z.W - gx - 16;
      let acc = 0;
      f.ax.forEach((a, i) => { if (f.k >= i) acc += a[1]; });
      MLZ.rr(z.g, gx, 70, gw, 240, 10, { fill: c.bg, stroke: c.line, w: 1 });
      const hh = 230 * acc / 10;
      if (hh > 0) MLZ.rr(z.g, gx + 10, 305 - hh, gw - 20, hh, 6, { fill: FDZ.col(z, f.ph >= 2 ? (f.go ? 'green' : 'red') : 'accent') });
      const ty = 305 - 230 * 0.7;
      D.line(z.g, gx - 6, ty, gx + gw + 6, ty, c.ink, 1.6, [4, 3]);
      D.text(z.g, '7', gx - 10, ty + 4, { a: 'right', s: 11, b: true, c: c.ink });
      D.text(z.g, acc + ' / 10', gx + gw / 2, 330, { a: 'center', s: 14, b: true, c: c.ink });
      if (f.ph >= 2) FDZ.banner(z, f.go ? `Go: ${f.tot} of 10, no blockers` : `Wait: ${f.zero.length ? 'fix ' + f.zero.join(', ') : 'score under 7'}`, f.go);
    }
  });
})();
