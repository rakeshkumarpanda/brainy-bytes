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
      D.text(z.g, 'go line 7', gx + gw / 2, ty - 5, { a: 'center', s: 10.5, b: true, c: c.ink });
      D.text(z.g, acc + ' / 10', gx + gw / 2, 330, { a: 'center', s: 14, b: true, c: c.ink });
      if (f.ph >= 2) FDZ.banner(z, f.go ? `Go: ${f.tot} of 10, no blockers` : `Wait: ${f.zero.length ? 'fix ' + f.zero.join(', ') : 'score under 7'}`, f.go);
    }
  });
})();

/* =====================================================================================================
   2.3  Use case matrix: plot candidates on value and feasibility, apply the data gate, rank and pick the first
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const PRESET = {
    insurer: 'Read claim forms : 8 : 7 : 7\nSales email writer : 4 : 9 : 8\nFraud spotting : 9 : 4 : 3\nPolicy question bot : 6 : 6 : 5\nBroker portal summary : 5 : 5 : 2',
    hospital: 'Discharge letter drafts : 8 : 6 : 6\nBed planning forecast : 9 : 4 : 4\nRota chatbot : 3 : 8 : 7\nCoding of procedures : 7 : 5 : 3',
    retail: 'Product copy writer : 5 : 9 : 9\nReturns triage : 7 : 7 : 6\nDemand forecast : 9 : 5 : 6\nStore audit photos : 6 : 4 : 1'
  };
  function parse(txt) {
    const rows = FDD.list(txt);
    if (rows.length < 2) throw new Error('Add at least two use cases, one per line: name : value : feasibility : data');
    if (rows.length > 6) throw new Error('Keep it to 6 use cases or fewer, so the matrix stays readable.');
    return rows.map((r, i) => {
      const m = /^(.+?)\s*:\s*(\d+)\s*:\s*(\d+)\s*:\s*(\d+)\s*$/.exec(r);
      if (!m) throw new Error(`Line ${i + 1} should look like: Read claim forms : 8 : 7 : 7`);
      const [v, fz, d] = [+m[2], +m[3], +m[4]];
      if ([v, fz, d].some(x => x > 10)) throw new Error(`Line ${i + 1}: scores go from 0 to 10.`);
      return { n: i + 1, name: m[1], v, f: fz, d, s: v * fz };
    });
  }
  CW.trace('fdusematrix', {
    title: 'Which use case first? Value, feasibility and the data gate',
    sub: 'List candidate use cases as name : value : feasibility : data readiness, each scored 0 to 10. The trace plots each one, greys out those whose data is not ready, ranks the rest by value times feasibility and picks the first.',
    ask: 'A bank offers you five AI ideas. Fraud spotting is worth the most, but its data sits in three systems nobody can open yet. Do you start there?',
    rule: 'DATA BELOW THE GATE = NOT YET. THEN RANK BY VALUE \u00d7 FEASIBILITY',
    take: f => { const l = f[f.length - 1]; return l.pick ? `Start with ${l.pick.name}: high enough value, doable now, and its data is ready. Park the others with a date to look again.` : 'No candidate clears the data gate. The first project is to make one data source ready.'; },
    W: 660, H: 400,
    params: [
      { k: 'pick', label: 'Example', type: 'select', v: 'insurer', opts: [['insurer', 'An insurer'], ['hospital', 'A hospital'], ['retail', 'A retailer'], ['mine', 'My own list']] },
      { k: 'list', label: 'Use cases, one per line: name : value : feasibility : data (0 to 10)', type: 'area', v: PRESET.insurer },
      { k: 'gate', label: 'Data gate: lowest data readiness you accept', type: 'range', min: 0, max: 10, step: 1, v: 5 }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) z.set({ list: PRESET[z.p.pick] });
      else if (k === 'list' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the insurer. Fraud spotting has the top value but fails the data gate.', set: { pick: 'insurer', list: PRESET.insurer, gate: 5 }, play: true },
      { t: 'Lower the data gate to 3 and play again. Watch what you would be betting on.', set: { pick: 'insurer', list: PRESET.insurer, gate: 3 }, play: true },
      { t: 'Play the hospital with the gate at 7. Nothing passes, so data work comes first.', set: { pick: 'hospital', list: PRESET.hospital, gate: 7 }, play: true }
    ],
    code: {
      python: `def first_use_case(cases, gate):
@p      plotted = [(c["name"], c["value"], c["feasible"]) for c in cases]
@g      ready = [c for c in cases if c["data"] >= gate]
@n      if not ready:
@n2         return None
@r      ready.sort(key=lambda c: c["value"] * c["feasible"], reverse=True)
@k      return ready[0]["name"]`,
      typescript: `function firstUseCase(cases: Case[], gate: number): string | null {
@p   const plotted = cases.map((c) => [c.name, c.value, c.feasible]);
@g   const ready = cases.filter((c) => c.data >= gate);
@n   if (ready.length === 0) {
@n2    return null;
  }
@r   ready.sort((a, b) => b.value * b.feasible - a.value * a.feasible);
@k   return ready[0].name;
}`
    },
    frames(p) {
      const cs = parse(p.list), gate = +p.gate;
      cs.forEach(c => { c.ok = c.d >= gate; });
      const ready = cs.filter(c => c.ok).sort((a, b) => b.s - a.s || b.d - a.d);
      const pick = ready[0] || null;
      const fr = [{ ph: 0, k: 0, say: `${cs.length} candidate use cases. Across is how feasible it is now, up is how much value it brings.`, calc: `candidates = ${cs.length}` }];
      cs.forEach((c, i) => fr.push({ ph: 1, k: i + 1, say: `<b>${FDZ.esc(c.name)}</b>: value ${c.v}, feasibility ${c.f}, data readiness ${c.d}.`, calc: `${c.n}: (${c.f}, ${c.v})`, line: 'p' }));
      const out = cs.filter(c => !c.ok);
      fr.push({ ph: 2, k: cs.length, say: out.length ? `Apply the data gate of ${gate}. <b>${out.map(c => FDZ.esc(c.name)).join(', ')}</b> ${out.length > 1 ? 'have' : 'has'} data that is not ready, so ${out.length > 1 ? 'they wait' : 'it waits'}, however valuable.` : `Apply the data gate of ${gate}. Every candidate has data ready enough.`, calc: `pass gate = ${ready.length} of ${cs.length}`, line: 'g' });
      if (!pick) {
        fr.push({ ph: 4, k: cs.length, say: '<b>Nothing passes the gate.</b> Pick the most valuable candidate and make its data ready first: access, owner, quality.', calc: 'first = none yet', line: ['n', 'n2'] });
      } else {
        fr.push({ ph: 3, k: cs.length, say: `Rank the rest by value \u00d7 feasibility: ${ready.map(c => `${FDZ.esc(c.name)} ${c.s}`).join(', ')}.`, calc: ready.slice(0, 3).map(c => `${c.n}: ${c.v} \u00d7 ${c.f} = ${c.s}`), line: 'r' });
        fr.push({ ph: 4, k: cs.length, say: `<b>Start with ${FDZ.esc(pick.name)}.</b> It has the best score among the use cases whose data you can reach now.`, calc: `first = ${pick.n}`, line: 'k' });
      }
      fr.forEach(f => { f.cs = cs; f.ready = ready; f.pick = pick; f.gate = gate; });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      const X0 = 52, Y0 = 18, W = 290, H = 290;
      const X = v => X0 + v / 10 * W, Y = v => Y0 + H - v / 10 * H;
      [['Quick wins', 5, 10, 5, 10, 'green'], ['Big bets', 0, 5, 5, 10, 'purple'], ['Fill ins', 5, 10, 0, 5, 'yellow'], ['Skip', 0, 5, 0, 5, 'red']].forEach(([lab, x1, x2, y1, y2, cl]) => {
        MLZ.rr(z.g, X(x1) + 1, Y(y2) + 1, X(x2) - X(x1) - 2, Y(y1) - Y(y2) - 2, 6, { fill: FDZ.tint(z, cl, 0.1), stroke: c.line, w: 1 });
        D.text(z.g, lab, X(x1) + 8, Y(y2) + 16, { s: 11, b: true, c: c.ink2 });
      });
      D.arrow(z.g, X0, Y0 + H, X0 + W + 12, Y0 + H, c.ink2, 1.5);
      D.arrow(z.g, X0, Y0 + H, X0, Y0 - 8, c.ink2, 1.5);
      D.text(z.g, 'feasibility now', X0 + W / 2, Y0 + H + 18, { a: 'center', s: 11.5, b: true, c: c.ink2 });
      z.g.save(); z.g.translate(X0 - 24, Y0 + H / 2); z.g.rotate(-Math.PI / 2); D.text(z.g, 'value', 0, 0, { a: 'center', s: 11.5, b: true, c: c.ink2 }); z.g.restore();
      f.cs.forEach((cs, i) => {
        if (i >= f.k) return;
        const grey = f.ph >= 2 && !cs.ok, top = f.ph >= 4 && f.pick === cs;
        const col = grey ? c.line : top ? c.green : FDZ.col(z, 'accent');
        const jx = (i % 2 ? 1 : -1) * (i % 3) * 3;
        z.g.save(); z.g.fillStyle = col; z.g.beginPath(); z.g.arc(X(cs.f) + jx, Y(cs.v), top ? 13 : 11, 0, Math.PI * 2); z.g.fill(); z.g.restore();
        D.text(z.g, String(cs.n), X(cs.f) + jx, Y(cs.v) + 4, { a: 'center', s: 11.5, b: true, c: grey ? c.ink2 : '#fff' });
      });
      const px = 372, pw = z.W - px - 14;
      D.text(z.g, f.ph >= 3 ? 'Ranked (value \u00d7 feasibility)' : 'Use cases', px, 22, { s: 12, b: true, c: c.ink2 });
      const list = f.ph >= 3 ? f.ready.concat(f.cs.filter(x => !x.ok)) : f.cs;
      list.forEach((cs, i) => {
        if (f.ph < 2 && cs.n > f.k) return;
        const y = 32 + i * 46, grey = f.ph >= 2 && !cs.ok, top = f.ph >= 4 && f.pick === cs;
        const tag = grey ? `data ${cs.d} < ${f.gate}` : f.ph >= 3 ? 'score ' + cs.s : `data ${cs.d}`;
        FDZ.node(z, px, y, pw, 40, cs.n + '. ' + FDD.clip(z, cs.name, pw - 110, { s: 12.5, b: true }), '', { dim: grey, dash: grey ? [5, 4] : undefined, on: top, col: top ? 'green' : grey ? undefined : 'accent', tag, tagCol: grey ? 'red' : top ? 'green' : 'accent' });
      });
      if (f.ph >= 4) FDZ.banner(z, f.pick ? 'First use case: ' + f.pick.name : 'No use case passes the data gate yet', !!f.pick);
    }
  });
})();

/* =====================================================================================================
   2.3  Business case: build the monthly saving line by line, take off the run cost and find the payback month
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const PRESET = {
    claims: { vol: 4000, mins: 10, rate: 40, errs: 2, ecost: 50, build: 120000, run: 3000 },
    support: { vol: 20000, mins: 3, rate: 30, errs: 1, ecost: 20, build: 150000, run: 9000 },
    tiny: { vol: 300, mins: 5, rate: 35, errs: 0, ecost: 0, build: 90000, run: 1500 }
  };
  const money = v => (v < 0 ? '-' : '') + Math.round(Math.abs(v)).toLocaleString('en-US');
  CW.trace('fduseroi', {
    title: 'The business case: when does it pay back?',
    sub: 'Set the task volume, the minutes saved per task, the cost of an hour, the errors avoided and the costs. Each Step adds one line of the business case, and the last Step finds the payback month.',
    ask: 'A sponsor will fund a claims reader if it pays back inside a year. It saves 10 minutes on each of 4,000 claims a month and costs 120,000 to build. Is that enough?',
    rule: 'PAYBACK MONTHS = BUILD COST \u00f7 (MONTHLY SAVING \u2212 MONTHLY RUN COST)',
    take: f => { const l = f[f.length - 1]; return l.net > 0 ? `It pays back in about ${l.pay.toFixed(1)} months. Show the sponsor the line that moves it most, and measure that line after go live.` : 'The run cost eats the whole saving, so it never pays back. Pick a bigger task, cut the run cost or stop here.'; },
    W: 660, H: 400,
    params: [
      { k: 'pick', label: 'Example', type: 'select', v: 'claims', opts: [['claims', 'Claims reader'], ['support', 'Support reply drafts'], ['tiny', 'A tiny team\u2019s report'], ['mine', 'My own numbers']] },
      { k: 'vol', label: 'Tasks a month', type: 'range', min: 100, max: 30000, step: 100, v: 4000 },
      { k: 'mins', label: 'Minutes saved per task', type: 'range', min: 1, max: 30, step: 1, v: 10 },
      { k: 'rate', label: 'Cost of one staff hour', type: 'range', min: 10, max: 120, step: 5, v: 40 },
      { k: 'errs', label: 'Errors avoided, percent of tasks', type: 'range', min: 0, max: 10, step: 0.5, v: 2 },
      { k: 'ecost', label: 'Cost to fix one error', type: 'range', min: 0, max: 500, step: 10, v: 50 },
      { k: 'build', label: 'Build cost (one off)', type: 'range', min: 10000, max: 400000, step: 10000, v: 120000 },
      { k: 'run', label: 'Run cost a month (model, hosting, support)', type: 'range', min: 0, max: 30000, step: 500, v: 3000 }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) z.set(PRESET[z.p.pick]);
      else if (k !== 'pick' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the claims reader. Time saved does most of the work.', set: Object.assign({ pick: 'claims' }, PRESET.claims), play: true },
      { t: 'Play the tiny team\u2019s report. Too little volume to carry the run cost.', set: Object.assign({ pick: 'tiny' }, PRESET.tiny), play: true },
      { t: 'Take the claims reader and cut minutes saved to 3. See how the payback moves.', set: Object.assign({ pick: 'mine' }, PRESET.claims, { mins: 3 }), play: true }
    ],
    code: {
      python: `def payback(vol, mins, rate, errs, ecost, build, run):
@t      time_saving = vol * mins / 60 * rate
@e      error_saving = vol * errs / 100 * ecost
@g      gross = time_saving + error_saving
@n      net = gross - run
@x      if net <= 0:
@x2         return None
@p      return build / net`,
      typescript: `function payback(vol: number, mins: number, rate: number, errs: number,
                 ecost: number, build: number, run: number): number | null {
@t   const timeSaving = (vol * mins) / 60 * rate;
@e   const errorSaving = (vol * errs) / 100 * ecost;
@g   const gross = timeSaving + errorSaving;
@n   const net = gross - run;
@x   if (net <= 0) {
@x2    return null;
  }
@p   return build / net;
}`
    },
    frames(p) {
      const hours = p.vol * p.mins / 60, ts = hours * p.rate, es = p.vol * p.errs / 100 * p.ecost;
      const gross = ts + es, net = gross - p.run, pay = net > 0 ? p.build / net : Infinity;
      const fr = [{ ph: 0, say: `${p.vol.toLocaleString('en-US')} tasks a month. Build the case one line at a time.` }];
      fr.push({ ph: 1, say: `Time: ${p.vol.toLocaleString('en-US')} tasks \u00d7 ${p.mins} minutes = <b>${Math.round(hours).toLocaleString('en-US')} hours</b> a month, at ${p.rate} an hour.`, calc: `time = ${money(hours)} h \u00d7 ${p.rate} = ${money(ts)}`, line: 't' });
      fr.push({ ph: 2, say: `Errors: ${p.errs} percent of tasks avoid an error that costs ${p.ecost} to fix.`, calc: `errors = ${p.vol} \u00d7 ${p.errs}% \u00d7 ${p.ecost} = ${money(es)}`, line: 'e' });
      fr.push({ ph: 3, say: `Gross saving: <b>${money(gross)}</b> a month.`, calc: `gross = ${money(gross)}`, line: 'g' });
      fr.push({ ph: 4, say: `Take off the run cost of ${money(p.run)} a month: model calls, hosting and support. Net: <b>${money(net)}</b>.`, calc: `net = ${money(gross)} \u2212 ${money(p.run)} = ${money(net)}`, line: 'n' });
      fr.push({ ph: 5, say: net > 0 ? `Payback: ${money(p.build)} \u00f7 ${money(net)} = <b>${pay.toFixed(1)} months</b>. ${pay <= 12 ? 'Inside a year.' : 'Longer than a year, so the sponsor will push back.'}` : '<b>The net saving is zero or less, so it never pays back.</b>', calc: net > 0 ? `payback = ${pay.toFixed(1)} months` : 'payback = never', line: net > 0 ? 'p' : ['x', 'x2'] });
      fr.forEach(f => { Object.assign(f, { ts, es, gross, net, pay, hours }); });
      return fr;
    },
    paint(z, f) {
      const c = z.col, p = z.p;
      const rows = [['Time saved', f.ts, 'green', 1], ['Errors avoided', f.es, 'green', 2], ['Gross saving', f.gross, 'accent', 3], ['Run cost', -p.run, 'red', 4], ['Net a month', f.net, f.net > 0 ? 'green' : 'red', 4]];
      const max = Math.max(f.gross, p.run, 1);
      const lx = 16, bx = 132, bw = 200;
      D.text(z.g, 'Monthly business case', lx, 20, { s: 12.5, b: true, c: c.ink2 });
      rows.forEach(([lab, v, cl, ph], i) => {
        const y = 34 + i * 40;
        if (f.ph < ph) { MLZ.rr(z.g, lx, y, bx + bw - lx + 80, 30, 6, { fill: c.surf, stroke: c.line, w: 1, dash: [5, 4] }); D.text(z.g, lab, lx + 8, y + 20, { s: 12, c: c.ink2 }); return; }
        MLZ.rr(z.g, lx, y, bx + bw - lx + 80, 30, 6, { fill: FDZ.tint(z, cl, 0.12), stroke: c.line, w: 1 });
        D.text(z.g, lab, lx + 8, y + 20, { s: 12, b: true, c: c.ink });
        const w = Math.max(3, Math.abs(v) / max * bw);
        MLZ.rr(z.g, bx, y + 8, w, 14, 4, { fill: FDZ.col(z, cl) });
        D.text(z.g, money(v), bx + bw + 74, y + 20, { a: 'right', s: 12, b: true, c: c.ink });
      });
      const cx = 16, cy = 248, cw = 400, ch = 84;
      if (f.ph >= 5) {
        const months = 24, lo = -p.build, hi = Math.max(f.net * months - p.build, p.build * 0.2);
        const Y = v => cy + ch - (v - lo) / (hi - lo) * ch, X = m => cx + 30 + m / months * (cw - 40);
        MLZ.rr(z.g, cx, cy - 8, cw, ch + 22, 8, { fill: c.bg, stroke: c.line, w: 1 });
        D.line(z.g, X(0), Y(0), X(months), Y(0), c.ink2, 1, [4, 3]);
        D.text(z.g, '0', cx + 22, Y(0) + 4, { a: 'right', s: 10.5, c: c.ink2 });
        z.g.save(); z.g.strokeStyle = FDZ.col(z, f.net > 0 ? 'green' : 'red'); z.g.lineWidth = 2.4; z.g.beginPath();
        for (let m = 0; m <= months; m++) { const v = Math.max(lo, Math.min(hi, f.net * m - p.build)); m ? z.g.lineTo(X(m), Y(v)) : z.g.moveTo(X(m), Y(v)); }
        z.g.stroke(); z.g.restore();
        D.text(z.g, 'cash over 24 months', cx + 34, cy + 8, { a: 'left', s: 10.5, b: true, c: c.ink2 });
        if (f.net > 0 && f.pay <= months) { z.g.save(); z.g.fillStyle = c.ink; z.g.beginPath(); z.g.arc(X(f.pay), Y(0), 5, 0, Math.PI * 2); z.g.fill(); z.g.restore(); }
      }
      const px = 440, pw = z.W - px - 14;
      FDZ.node(z, px, 34, pw, 88, 'Inputs', '', { col: 'accent' });
      [`${p.vol.toLocaleString('en-US')} tasks a month`, `${p.mins} min saved, ${p.rate} an hour`, `build ${money(p.build)}`].forEach((t, i) => D.text(z.g, FDD.clip(z, t, pw - 16, { s: 11.5 }), px + 8, 70 + i * 17, { s: 11.5, c: c.ink2 }));
      if (f.ph >= 5) FDZ.node(z, px, 136, pw, 96, f.net > 0 ? 'Payback' : 'No payback', f.net > 0 ? `${f.pay.toFixed(1)} months, then ${money(f.net)} a month` : 'Run cost is larger than the saving', { on: true, col: f.net > 0 && f.pay <= 12 ? 'green' : 'red' });
      if (f.ph >= 5) FDZ.banner(z, f.net > 0 ? `Pays back in ${f.pay.toFixed(1)} months` : 'Never pays back', f.net > 0 && f.pay <= 12);
    }
  });
})();

/* =====================================================================================================
   2.4  Logic tree: split a vague goal into branches and leaves, then check for overlap and gaps (MECE)
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const STOP = new Set('the and for with from that this into more less each their your what when have does make made over under than about time times data'.split(' '));
  const PRESET = {
    traffic: ['Cut average commute time in the city', 'Demand: trips at peak, trip lengths, mode share\nRoad supply: lane capacity, roadworks, parking on street\nFlow control: signal timing, incident clearing, bus priority\nPublic transport: frequency, reliability, coverage', 'Who pays and who decides: city budget, state rules and the people the change hurts'],
    claims: ['Pay insurance claims faster', 'Intake: email inbox, scanned forms, portal uploads\nChecks: policy lookup, fraud check, missing documents\nApproval: team lead sign off, payment batch, payment errors\nForm handling: scanned forms, retyping fields', 'Communication with the customer while they wait, such as status updates'],
    churn: ['Reduce customer churn', 'Product: missing features, bugs, page load time\nPrice: price rises, cheaper rivals\nService: slow support, billing errors\nOnboarding: setup help', 'Customers who leave for reasons you cannot change, such as closing their business']
  };
  const sig = s => FDZ.words(s).filter(w => w.length >= 4 && !STOP.has(w)).map(w => w.replace(/s$/, ''));
  function parse(t) {
    const rows = FDD.list(t);
    if (rows.length < 2) throw new Error('Write at least two branches, one per line: Branch: leaf, leaf');
    if (rows.length > 4) throw new Error('Keep the first level to 4 branches or fewer.');
    return rows.map((r, i) => {
      const m = /^(.+?)\s*:\s*(.+)$/.exec(r);
      if (!m) throw new Error(`Line ${i + 1} should look like: Demand: trips at peak, trip lengths`);
      const leaves = m[2].split(',').map(x => x.trim()).filter(Boolean);
      if (leaves.length > 3) throw new Error(`Line ${i + 1}: keep it to 3 leaves per branch.`);
      return { name: m[1].trim(), leaves };
    });
  }
  CW.trace('fddecomptree', {
    title: 'Logic tree: split the goal, then check MECE',
    sub: 'Type a vague goal and its branches, one per line as Branch: leaf, leaf, leaf. Each Step adds one branch with its leaves. Then the trace looks for overlap between branches (not mutually exclusive) and asks what is missing (not collectively exhaustive).',
    ask: 'An interviewer says: design a system to improve traffic in a big city. Where do you even start?',
    rule: 'MECE: NO LEAF IN TWO PLACES, AND TOGETHER THE LEAVES COVER THE WHOLE GOAL',
    take: f => { const l = f[f.length - 1]; return l.over.length ? 'Overlap means two people will solve the same thing twice. Merge or rename the leaves, then ask what is missing.' : 'No overlap found. Still ask: if every leaf were solved, would the goal be met? If not, a branch is missing.'; },
    W: 660, H: 420,
    params: [
      { k: 'pick', label: 'Example', type: 'select', v: 'claims', opts: [['claims', 'Pay claims faster (has an overlap)'], ['traffic', 'Cut commute time in a city'], ['churn', 'Reduce customer churn'], ['mine', 'My own goal']] },
      { k: 'goal', label: 'The vague goal', type: 'text', v: PRESET.claims[0] },
      { k: 'tree', label: 'Branches, one per line: Branch: leaf, leaf, leaf', type: 'area', v: PRESET.claims[1] }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) z.set({ goal: PRESET[z.p.pick][0], tree: PRESET[z.p.pick][1] });
      else if (k !== 'pick' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the claims tree. Scanned forms sit in two branches.', set: { pick: 'claims', goal: PRESET.claims[0], tree: PRESET.claims[1] }, play: true },
      { t: 'Play the city traffic tree from the interview prompt.', set: { pick: 'traffic', goal: PRESET.traffic[0], tree: PRESET.traffic[1] }, play: true },
      { t: 'Fix the claims tree: forms move into Intake, the Form handling branch goes. Play again.', set: { pick: 'mine', goal: PRESET.claims[0], tree: 'Intake: email inbox, scanned forms, retyped fields\nChecks: policy lookup, fraud check, missing documents\nApproval: team lead sign off, payment batch, payment errors\nCustomer updates: status messages, complaints' }, play: true }
    ],
    code: {
      python: `def check_tree(goal, branches):
@g      tree = {"goal": goal, "branches": {}}
@b      for name, leaves in branches:
@l          tree["branches"][name] = leaves
@o      seen, overlaps = {}, []
@o2     for name, leaves in branches:
@o3         for leaf in leaves:
@o4             for word in key_words(leaf):
@o5                 if word in seen and seen[word] != name:
@o6                     overlaps.append((seen[word], name, word))
@o7                 seen.setdefault(word, name)
@m      return overlaps, "if every leaf were solved, is the goal met?"`,
      typescript: `function checkTree(goal: string, branches: [string, string[]][]) {
@g   const tree = { goal, branches: new Map<string, string[]>() };
@b   for (const [name, leaves] of branches) {
@l     tree.branches.set(name, leaves);
  }
@o   const seen = new Map<string, string>();
@o   const overlaps: string[][] = [];
@o2  for (const [name, leaves] of branches) {
@o3    for (const leaf of leaves) {
@o4      for (const word of keyWords(leaf)) {
@o5        const before = seen.get(word);
@o6        if (before && before !== name) overlaps.push([before, name, word]);
@o7        if (!before) seen.set(word, name);
      }
    }
  }
@m   return [overlaps, "if every leaf were solved, is the goal met?"];
}`
    },
    frames(p) {
      const goal = String(p.goal).trim();
      if (FDZ.words(goal).length < 2) throw new Error('Type the goal in a few words.');
      const br = parse(p.tree);
      const seen = {}, over = [];
      br.forEach((b, bi) => b.leaves.forEach((l, li) => sig(l).forEach(w => {
        if (seen[w] && seen[w][0] !== bi && !over.some(o => o.w === w || (o.a.join() === seen[w].join() && o.b.join() === [bi, li].join()))) over.push({ w, a: seen[w], b: [bi, li] });
        if (!seen[w]) seen[w] = [bi, li];
      })));
      const thin = br.filter(b => b.leaves.length < 2).map(b => b.name);
      const preset = Object.values(PRESET).find(x => x[0] === goal);
      const gap = preset && preset[1] === String(p.tree).trim() ? preset[2] : '';
      const fr = [{ ph: 0, n: 0, say: `The goal: <b>${FDZ.esc(goal)}</b>. Too big to build. Split it into parts that do not overlap and together cover all of it.`, calc: 'tree = goal', line: 'g' }];
      br.forEach((b, i) => fr.push({ ph: 1, n: i + 1, say: `Branch ${i + 1}: <b>${FDZ.esc(b.name)}</b>, split into ${b.leaves.map(FDZ.esc).join(', ')}.`, calc: `${b.name}: ${b.leaves.length} leaves`, line: ['b', 'l'] }));
      fr.push({ ph: 2, n: br.length, say: over.length ? `<b>Overlap found.</b> ${over.map(o => `"${o.w}" appears under ${FDZ.esc(br[o.a[0]].name)} and ${FDZ.esc(br[o.b[0]].name)}`).join('. ')}. Not mutually exclusive.` : 'No key word appears in two branches. Mutually exclusive as far as words can tell.', calc: `overlaps = ${over.length}`, line: ['o', 'o2', 'o3', 'o4', 'o5', 'o6'] });
      fr.push({ ph: 3, n: br.length, say: `What is missing? ${thin.length ? `A branch with one leaf (${thin.map(FDZ.esc).join(', ')}) is not yet a split. ` : ''}${gap ? 'Missing branch to consider: <b>' + FDZ.esc(gap) + '</b>.' : 'Ask the customer: if every leaf were solved, would the goal be met?'}`, calc: thin.length ? `one leaf branches = ${thin.length}` : 'exhaustive? ask', line: 'm' });
      fr.forEach(f => { f.goal = goal; f.br = br; f.over = over; f.gap = gap; f.thin = thin; });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      const nl = f.br.reduce((a, b) => a + b.leaves.length, 0);
      const top = 14, avail = z.H - 40 - top - 8, rh = Math.min(30, avail / Math.max(nl, 1));
      FDD.box(z, 12, top + avail / 2 - 40, 140, 80, 'Goal', f.goal, { on: f.ph === 0, col: 'accent' });
      const goalBox = { x: 12, y: top + avail / 2 - 40, w: 140, h: 80 };
      let row = 0;
      const badLeaf = new Set();
      if (f.ph >= 2) f.over.forEach(o => { badLeaf.add(o.a.join(',')); badLeaf.add(o.b.join(',')); });
      f.br.forEach((b, bi) => {
        const y0 = top + row * rh, h = b.leaves.length * rh;
        row += b.leaves.length;
        if (bi >= f.n) { MLZ.rr(z.g, 182, y0 + h / 2 - 15, 150, 30, 8, { fill: c.surf, stroke: c.line, w: 1, dash: [5, 4] }); return; }
        const bb = { x: 182, y: y0 + h / 2 - 15, w: 150, h: 30 };
        const thin = f.ph >= 3 && b.leaves.length < 2;
        FDZ.link(z, goalBox, bb, '', { col: 'ink2', w: 1.4 });
        MLZ.rr(z.g, bb.x, bb.y, bb.w, bb.h, 8, { fill: FDZ.tint(z, thin ? 'yellow' : 'accent', bi === f.n - 1 && f.ph === 1 ? 0.35 : 0.18), stroke: thin ? c.orange : c.line, w: thin ? 2 : 1.2 });
        D.text(z.g, FDD.clip(z, b.name, bb.w - 14, { s: 12, b: true }), bb.x + 7, bb.y + 20, { s: 12, b: true, c: c.ink });
        b.leaves.forEach((l, li) => {
          const lb = { x: 362, y: y0 + li * rh + 2, w: 280, h: rh - 5 };
          const bad = badLeaf.has(bi + ',' + li);
          D.line(z.g, bb.x + bb.w, bb.y + bb.h / 2, lb.x, lb.y + lb.h / 2, c.ink2, 1);
          MLZ.rr(z.g, lb.x, lb.y, lb.w, lb.h, 6, { fill: bad ? FDZ.tint(z, 'red', 0.25) : c.surf, stroke: bad ? c.red : c.line, w: bad ? 2 : 1 });
          D.text(z.g, FDD.clip(z, l, lb.w - 14, { s: 11.5 }), lb.x + 7, lb.y + lb.h / 2 + 4, { s: 11.5, c: c.ink });
        });
      });
      if (f.ph >= 3) {
        const msg = f.over.length ? `Overlap: ${f.over.length}. Then ask what is missing` : 'No overlap. Now ask what is missing';
        FDZ.banner(z, msg, !f.over.length);
      }
    }
  });
})();

/* =====================================================================================================
   2.4  Walking skeleton: order the parts by dependency and keep only what the output needs for iteration 1
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const PRESET = {
    claims: 'Claims replica access :\nForm reader : Claims replica access\nPolicy lookup : Claims replica access\nAdmin dashboard : Form reader\nFraud score : Policy lookup\nReview screen : Form reader, Policy lookup',
    sensors: 'Sensor file drop :\nParser : Sensor file drop\nUnits check : Parser\nForecast model : Units check\nMobile app : Forecast model\nAlert email : Units check',
    support: 'Ticket export :\nDocument index : Ticket export\nAnswer drafter : Document index\nTone checker : Answer drafter\nAnalytics page : Ticket export\nAgent sidebar : Answer drafter'
  };
  function parse(t) {
    const rows = FDD.list(t);
    if (rows.length < 3) throw new Error('List at least 3 parts, one per line: Part : needs, needs');
    if (rows.length > 8) throw new Error('Keep it to 8 parts or fewer.');
    const parts = rows.map((r, i) => {
      const m = /^([^:]+?)\s*:\s*(.*)$/.exec(r.includes(':') ? r : r + ' :');
      return { name: m[1].trim(), deps: m[2].split(',').map(x => x.trim()).filter(Boolean), i };
    });
    const names = new Set(parts.map(p => p.name));
    parts.forEach(p => p.deps.forEach(d => { if (!names.has(d)) throw new Error(`"${p.name}" needs "${d}", which is not in the list.`); }));
    return parts;
  }
  CW.trace('fddecompskel', {
    title: 'Walking skeleton: build the thinnest path end to end first',
    sub: 'List the parts of the solution, one per line as Part : what it needs. The last line is the output users see. The trace orders the parts by dependency, walks back from the output to find what iteration 1 needs, and greys out the rest.',
    ask: 'You have six weeks and eight parts to build. Do you finish the database layer perfectly before anyone sees a screen?',
    rule: 'ORDER BY DEPENDENCY. ITERATION 1 = ONLY WHAT THE OUTPUT NEEDS, THIN BUT WORKING',
    take: f => { const l = f[f.length - 1]; return `${l.skel.length} of ${l.parts.length} parts make a working path from data to ${l.out}. Ship that thin version first, then grow the rest in iteration 2.`; },
    W: 660, H: 400,
    params: [
      { k: 'pick', label: 'Example', type: 'select', v: 'claims', opts: [['claims', 'Claims review screen'], ['sensors', 'Pump failure app'], ['support', 'Support answer sidebar'], ['mine', 'My own parts']] },
      { k: 'parts', label: 'Parts, one per line: Part : needs, needs (last line = the output)', type: 'area', v: PRESET.claims }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) z.set({ parts: PRESET[z.p.pick] });
      else if (k !== 'pick' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the claims screen. The dashboard and fraud score wait for iteration 2.', set: { pick: 'claims', parts: PRESET.claims }, play: true },
      { t: 'Play the pump app. The alert email is not on the path to the mobile app.', set: { pick: 'sensors', parts: PRESET.sensors }, play: true },
      { t: 'Make the parser need the forecast model, which creates a loop, and press Step.', set: { pick: 'mine', parts: PRESET.sensors.replace('Parser : Sensor file drop', 'Parser : Sensor file drop, Forecast model') } }
    ],
    code: {
      python: `def skeleton(parts):
@i      need = {name: set(deps) for name, deps in parts}
@q      order, level = [], {}
@w      while need:
@w2         ready = [n for n, d in need.items() if not d - set(order)]
@c          if not ready:
@c2             raise ValueError("a loop in the dependencies")
@a          for n in ready:
@a2             level[n] = 1 + max([level[d] for d in dict(parts)[n]], default=-1)
@a3             order.append(n); need.pop(n)
@o      out = parts[-1][0]
@k      keep, todo = {out}, [out]
@k2     while todo:
@k3         for d in dict(parts)[todo.pop()]:
@k4             if d not in keep: keep.add(d); todo.append(d)
@r      return order, keep`,
      typescript: `function skeleton(parts: [string, string[]][]) {
@i   const deps = new Map(parts);
@q   const order: string[] = [];
@w   while (order.length < parts.length) {
@w2    const ready = parts.filter(([n, d]) => !order.includes(n) && d.every((x) => order.includes(x)));
@c     if (ready.length === 0) {
@c2      throw new Error("a loop in the dependencies");
    }
@a3    for (const [n] of ready) order.push(n);
  }
@o   const out = parts[parts.length - 1][0];
@k   const keep = new Set([out]);
@k2  const todo = [out];
@k3  while (todo.length) for (const d of deps.get(todo.pop()!)!) {
@k4    if (!keep.has(d)) { keep.add(d); todo.push(d); }
  }
@r   return [order, keep];
}`
    },
    frames(p) {
      const parts = parse(p.parts);
      const lvl = {}, done = new Set(), levels = [];
      while (done.size < parts.length) {
        const ready = parts.filter(q => !done.has(q.name) && q.deps.every(d => done.has(d)));
        if (!ready.length) throw new Error('There is a loop: ' + parts.filter(q => !done.has(q.name)).map(q => q.name).join(', ') + ' wait on each other. Break the loop first.');
        ready.forEach(q => { lvl[q.name] = 1 + Math.max(-1, ...q.deps.map(d => lvl[d])); });
        ready.forEach(q => done.add(q.name));
        levels.push(ready.map(q => q.name));
      }
      if (levels.length > 5) throw new Error('The chain is more than 5 levels deep. Merge some small parts.');
      const out = parts[parts.length - 1].name;
      const byName = Object.fromEntries(parts.map(q => [q.name, q]));
      const keep = new Set([out]), todo = [out];
      while (todo.length) byName[todo.pop()].deps.forEach(d => { if (!keep.has(d)) { keep.add(d); todo.push(d); } });
      const skel = parts.filter(q => keep.has(q.name)).map(q => q.name);
      const later = parts.filter(q => !keep.has(q.name)).map(q => q.name);
      const fr = [{ ph: 0, L: -1, say: `${parts.length} parts to build. The output users see is <b>${FDZ.esc(out)}</b>.`, calc: `parts = ${parts.length}`, line: ['i', 'q'] }];
      levels.forEach((l, i) => fr.push({ ph: 1, L: i, say: i === 0 ? `Level 1: <b>${l.map(FDZ.esc).join(', ')}</b> need nothing else, so they can start first.` : `Level ${i + 1}: <b>${l.map(FDZ.esc).join(', ')}</b> only need parts from earlier levels.`, calc: `level ${i + 1}: ${l.join(', ')}`, line: ['w', 'w2', 'a', 'a2', 'a3'] }));
      fr.push({ ph: 2, L: levels.length - 1, say: `Walk back from <b>${FDZ.esc(out)}</b> and keep every part it needs: ${skel.map(FDZ.esc).join(', ')}.`, calc: `iteration 1 = ${skel.length} parts`, line: ['o', 'k', 'k2', 'k3', 'k4'] });
      fr.push({ ph: 3, L: levels.length - 1, say: later.length ? `Grey out <b>${later.map(FDZ.esc).join(', ')}</b> as iteration 2. Build a thin version of every kept part, connected end to end, and show it to users.` : 'Every part is on the path to the output. Make each one as thin as you can for iteration 1.', calc: `iteration 2 = ${later.length} parts`, line: 'r' });
      fr.forEach(f => { Object.assign(f, { parts, lvl, levels, keep, skel, later, out }); });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      const nL = f.levels.length, cw = Math.min(190, (z.W - 32 - (nL - 1) * 16) / nL), bh = 40;
      const pos = {};
      f.levels.forEach((l, i) => l.forEach((n, j) => {
        const avail = z.H - 40 - 30;
        const gap = Math.min(18, (avail - l.length * bh) / Math.max(l.length, 1));
        const tot = l.length * bh + (l.length - 1) * gap;
        pos[n] = { x: 16 + i * (cw + 16), y: 30 + (avail - tot) / 2 + j * (bh + gap), w: cw, h: bh };
      }));
      f.levels.forEach((l, i) => { if (i <= f.L) D.text(z.g, 'Level ' + (i + 1), 16 + i * (cw + 16) + cw / 2, 18, { a: 'center', s: 11.5, b: true, c: c.ink2 }); });
      f.parts.forEach(q => {
        if (f.lvl[q.name] > f.L) return;
        q.deps.forEach(d => { const grey = f.ph >= 3 && !f.keep.has(q.name); FDZ.link(z, pos[d], pos[q.name], '', { col: f.ph >= 2 && !grey && f.keep.has(d) ? 'green' : 'ink2', w: grey ? 1 : 1.6, dash: grey ? [4, 4] : undefined }); });
      });
      f.parts.forEach(q => {
        if (f.lvl[q.name] > f.L) return;
        const b = pos[q.name], k = f.keep.has(q.name), grey = f.ph >= 3 && !k;
        const fill = f.ph >= 2 && k ? FDZ.tint(z, 'green', q.name === f.out ? 0.42 : 0.26) : grey ? c.bg : f.ph === 1 && f.lvl[q.name] === f.L ? FDZ.tint(z, 'accent', 0.3) : c.surf;
        MLZ.rr(z.g, b.x, b.y, b.w, b.h, 8, { fill, stroke: f.ph >= 2 && k ? c.green : c.line, w: f.ph >= 2 && k ? 2 : 1.1, dash: grey ? [5, 4] : undefined });
        const t = FDD.lines(z, q.name, b.w - 12, 2, { s: 11, b: true });
        t.forEach((s, i) => D.text(z.g, s, b.x + b.w / 2, b.y + (t.length === 1 ? 24 : 17 + i * 13), { a: 'center', s: 11, b: true, c: grey ? c.ink2 : c.ink }));
        if (grey) D.text(z.g, 'iteration 2', b.x + b.w - 4, b.y + b.h + 11, { a: 'right', s: 9.5, c: c.ink2 });
      });
      if (f.ph >= 3) FDZ.banner(z, `Iteration 1: ${f.skel.length} of ${f.parts.length} parts, end to end`, true);
    }
  });
})();

/* =====================================================================================================
   2.5  Scope fence: check each new request against the signed scope and the outcome, sort it inside, into a change
        request or outside, and add the days of the approved change requests to the plan
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const STOP = new Set('the and for with from that this into more less each their your what when have does make made over under than about every some also just want wants need needs please could would new add'.split(' '));
  const stem = w => w.replace(/(ing|ed|es|s)$/, '').slice(0, 6);
  const key = s => FDZ.words(s).filter(w => w.length >= 4 && !STOP.has(w)).map(stem);
  const PRESET = {
    claims: ['Pay claims in 6 days instead of 9', 'Read scanned claim forms\nPolicy status lookup\nReview screen for handlers', 'Read two page claim forms : 3\nPay claims faster for motor policies too : 8\nFix the printer on floor 3 : 1\nPolicy lookup for lapsed policies : 0\nBuild the HR holiday tracker : 15', 30],
    support: ['Answer 40 percent of support tickets with a drafted reply', 'Ticket export\nDraft reply in the agent sidebar\nTone check', 'Draft replies in Spanish : 6\nKeyboard shortcut in the sidebar for the draft reply : 0\nRedesign the company website : 25\nDrafted reply for refund tickets : 4', 35]
  };
  CW.trace('fdscopefence', {
    title: 'The scope fence: inside, change request or outside',
    sub: 'Write the signed outcome, the items in the scope and the new requests that arrive, each with the days it would take. Each Step checks one request. Two or more key words shared with a scope item: inside, no extra cost. A key word shared only with the outcome: a change request. Neither: outside the fence.',
    ask: 'Week three at an insurer. The claims team, the HR team and IT each ask you for one small thing. The sponsor says yes to everyone. What happens to your go live date?',
    rule: 'IN SCOPE = DO IT. SERVES THE OUTCOME = CHANGE REQUEST WITH DAYS AND COST. NEITHER = OUTSIDE, SAY NO KINDLY',
    take: f => { const l = f[f.length - 1]; return `${l.cr.length} change request${l.cr.length === 1 ? '' : 's'} worth ${l.crDays} days and ${l.out.length} request${l.out.length === 1 ? '' : 's'} outside the fence. Written change requests keep the date honest and let the sponsor choose.`; },
    W: 660, H: 420,
    params: [
      { k: 'pick', label: 'Example', type: 'select', v: 'claims', opts: [['claims', 'Insurer claims engagement'], ['support', 'Support reply engagement'], ['mine', 'My own scope']] },
      { k: 'goal', label: 'The signed outcome', type: 'text', v: PRESET.claims[0] },
      { k: 'scope', label: 'In scope, one item per line', type: 'area', v: PRESET.claims[1] },
      { k: 'asks', label: 'New requests, one per line: request : days', type: 'area', v: PRESET.claims[2] },
      { k: 'base', label: 'Days in the signed plan', type: 'range', min: 10, max: 60, step: 1, v: 30 },
      { k: 'ok', label: 'Sponsor approves the change requests', type: 'check', v: true }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) { const t = PRESET[z.p.pick]; z.set({ goal: t[0], scope: t[1], asks: t[2], base: t[3] }); }
      else if (['goal', 'scope', 'asks'].includes(k) && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the insurer. Motor policies serve the outcome but were never in scope.', set: { pick: 'claims', goal: PRESET.claims[0], scope: PRESET.claims[1], asks: PRESET.claims[2], base: 30, ok: true }, play: true },
      { t: 'Untick the sponsor approval and play. The date holds and the requests wait.', set: { pick: 'claims', goal: PRESET.claims[0], scope: PRESET.claims[1], asks: PRESET.claims[2], base: 30, ok: false }, play: true },
      { t: 'Play the support engagement. Spanish replies are a change request.', set: { pick: 'support', goal: PRESET.support[0], scope: PRESET.support[1], asks: PRESET.support[2], base: 35, ok: true }, play: true }
    ],
    code: {
      python: `def sort_request(text, days, scope, outcome):
@w      words = key_words(text)
@i      if any(len(words & key_words(item)) >= 2 for item in scope):
@i2         return "inside", 0
@c      if words & key_words(outcome):
@c2         return "change request", days
@o      return "outside", 0

def plan_days(base, requests, approved):
@p      extra = sum(d for kind, d in requests if kind == "change request")
@p2     return base + extra if approved else base`,
      typescript: `function sortRequest(text: string, days: number, scope: string[], outcome: string): [string, number] {
@w   const words = keyWords(text);
@i   if (scope.some((item) => shared(words, keyWords(item)) >= 2)) {
@i2    return ["inside", 0];
  }
@c   if (shared(words, keyWords(outcome)) >= 1) {
@c2    return ["change request", days];
  }
@o   return ["outside", 0];
}

function planDays(base: number, requests: [string, number][], approved: boolean): number {
@p   const extra = requests.filter(([k]) => k === "change request").reduce((a, [, d]) => a + d, 0);
@p2  return approved ? base + extra : base;
}`
    },
    frames(p) {
      const goal = String(p.goal).trim();
      if (key(goal).length < 1) throw new Error('Write the signed outcome in a few words.');
      const scope = FDD.list(p.scope);
      if (!scope.length) throw new Error('List at least one item in scope.');
      if (scope.length > 5) throw new Error('Keep the scope list to 5 items for this picture.');
      const rows = FDD.list(p.asks);
      if (!rows.length) throw new Error('Add at least one request: request : days');
      if (rows.length > 6) throw new Error('Keep it to 6 requests or fewer.');
      const asks = rows.map((r, i) => {
        const m = /^(.+?)\s*:\s*(\d+)\s*$/.exec(r);
        if (!m) throw new Error(`Request ${i + 1} should look like: Read two page forms : 3`);
        const w = new Set(key(m[1]));
        const sc = scope.find(s => new Set(key(s).filter(x => w.has(x))).size >= 2);
        const kind = sc ? 'in' : key(goal).some(x => w.has(x)) ? 'cr' : 'out';
        return { t: m[1], d: +m[2], kind, sc };
      });
      const cr = asks.filter(a => a.kind === 'cr'), out = asks.filter(a => a.kind === 'out');
      const crDays = cr.reduce((a, b) => a + b.d, 0);
      const plan = p.base + (p.ok ? crDays : 0);
      const fr = [{ ph: 0, k: 0, say: `The fence is the signed scope: ${scope.map(FDZ.esc).join(', ')}. The outcome: <b>${FDZ.esc(goal)}</b>.`, calc: `plan = ${p.base} days` }];
      asks.forEach((a, i) => fr.push({ ph: 1, k: i + 1, say: a.kind === 'in' ? `<b>${FDZ.esc(a.t)}</b> is part of "${FDZ.esc(a.sc)}", already in scope. Do it within the plan.` : a.kind === 'cr' ? `<b>${FDZ.esc(a.t)}</b> serves the outcome but is not in the scope. Write a change request: ${a.d} days, its cost and what it would push back.` : `<b>${FDZ.esc(a.t)}</b> does not serve the signed outcome. Outside the fence: say no kindly and point to the right owner.`, calc: `${i + 1}: ${a.kind === 'in' ? 'inside' : a.kind === 'cr' ? 'change request +' + a.d + ' days' : 'outside'}`, line: a.kind === 'in' ? ['w', 'i', 'i2'] : a.kind === 'cr' ? ['w', 'c', 'c2'] : ['w', 'o'] }));
      fr.push({ ph: 2, k: asks.length, say: p.ok ? `The sponsor approves ${cr.length} change request${cr.length === 1 ? '' : 's'}, so the plan grows by ${crDays} days to <b>${plan} days</b>, in writing.` : `The sponsor does not approve the change requests yet. The plan stays at <b>${plan} days</b> and they wait in the log.`, calc: `plan = ${p.base} + ${p.ok ? crDays : 0} = ${plan} days`, line: ['p', 'p2'] });
      fr.forEach(f => { Object.assign(f, { goal, scope, asks, cr, out, crDays, plan }); });
      return fr;
    },
    paint(z, f) {
      const c = z.col, p = z.p;
      const fx = 220, fw = 220, fy = 14, fh = 250;
      MLZ.rr(z.g, fx, fy, fw, fh, 12, { fill: FDZ.tint(z, 'green', 0.08), stroke: c.green, w: 2.4, dash: [8, 5] });
      D.text(z.g, 'Inside the scope', fx + fw / 2, fy + 18, { a: 'center', s: 12, b: true, c: c.green });
      f.scope.forEach((s, i) => D.text(z.g, FDD.clip(z, '\u2022 ' + s, fw - 20, { s: 10.5 }), fx + 10, fy + 36 + i * 15, { s: 10.5, c: c.ink2 }));
      D.text(z.g, 'Change requests', 16 + 92, fy + 18, { a: 'center', s: 12, b: true, c: c.orange });
      D.text(z.g, 'Outside the fence', fx + fw + 16 + 94, fy + 18, { a: 'center', s: 12, b: true, c: c.red });
      const slot = { in: 0, cr: 0, out: 0 };
      f.asks.forEach((a, i) => {
        if (i >= f.k) return;
        const n = slot[a.kind]++;
        const x = a.kind === 'in' ? fx + 10 : a.kind === 'cr' ? 16 : fx + fw + 16;
        const w = a.kind === 'in' ? fw - 20 : 188;
        const y = (a.kind === 'in' ? fy + 44 + f.scope.length * 15 : fy + 30) + n * 50;
        FDD.box(z, x, y, w, 44, a.kind === 'cr' ? `+${a.d} days` : a.kind === 'in' ? 'In scope' : 'Say no kindly', a.t, { s: 10.5, on: i === f.k - 1 && f.ph === 1, col: a.kind === 'in' ? 'green' : a.kind === 'cr' ? 'orange' : 'red' });
      });
      if (f.ph >= 2) {
        const bx = 16, by = 286, bw = z.W - 32, max = Math.max(f.plan, p.base) * 1.15;
        D.text(z.g, 'Plan in days', bx, by - 4, { s: 11.5, b: true, c: c.ink2 });
        MLZ.rr(z.g, bx, by + 4, bw, 22, 6, { fill: c.bg, stroke: c.line, w: 1 });
        MLZ.rr(z.g, bx, by + 4, bw * p.base / max, 22, 6, { fill: FDZ.col(z, 'accent') });
        if (f.plan > p.base) MLZ.rr(z.g, bx + bw * p.base / max, by + 4, bw * (f.plan - p.base) / max, 22, 6, { fill: FDZ.col(z, 'orange') });
        D.text(z.g, `${p.base} signed`, bx + 8, by + 20, { s: 11, b: true, c: '#fff' });
        D.text(z.g, `${f.plan} days`, bx + bw - 8, by + 20, { a: 'right', s: 11.5, b: true, c: c.ink });
        FDZ.banner(z, p.ok ? `Plan moves to ${f.plan} days, agreed in writing` : `Plan holds at ${f.plan} days, ${f.cr.length} change request${f.cr.length === 1 ? '' : 's'} waiting`, true);
      }
    }
  });
})();

/* =====================================================================================================
   2.5  PERT and Monte Carlo: expected days per task, the critical path, then 1,000 simulated plans and P50 and P90
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const PRESET = {
    claims: 'Access and setup : 3 : 5 : 15 :\nForm reader : 4 : 6 : 12 : Access and setup\nPolicy lookup : 2 : 3 : 8 : Access and setup\nReview screen : 3 : 4 : 7 : Form reader, Policy lookup\nAcceptance tests : 2 : 3 : 6 : Review screen',
    rag: 'Document export : 2 : 4 : 10 :\nIndex and search : 3 : 5 : 9 : Document export\nAnswer prompt : 2 : 3 : 5 : Index and search\nPermissions check : 2 : 4 : 12 : Document export\nEval set and sign off : 3 : 4 : 8 : Answer prompt, Permissions check'
  };
  function rng(seed) { let s = seed >>> 0; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; }
  function tri(u, a, m, b) { if (b === a) return a; const c = (m - a) / (b - a); return u < c ? a + Math.sqrt(u * (b - a) * (m - a)) : b - Math.sqrt((1 - u) * (b - a) * (b - m)); }
  function parse(t) {
    const rows = FDD.list(t);
    if (rows.length < 2) throw new Error('List at least 2 tasks: Task : best : likely : worst : after');
    if (rows.length > 6) throw new Error('Keep it to 6 tasks or fewer.');
    const ts = rows.map((r, i) => {
      const m = /^(.+?)\s*:\s*(\d+(?:\.\d+)?)\s*:\s*(\d+(?:\.\d+)?)\s*:\s*(\d+(?:\.\d+)?)\s*(?::\s*(.*))?$/.exec(r);
      if (!m) throw new Error(`Task ${i + 1} should look like: Form reader : 4 : 6 : 12 : Access and setup`);
      const [a, mo, b] = [+m[2], +m[3], +m[4]];
      if (!(a <= mo && mo <= b)) throw new Error(`Task ${i + 1}: best must be at most likely, and likely at most worst.`);
      return { name: m[1].trim(), a, m: mo, b, after: (m[5] || '').split(',').map(x => x.trim()).filter(Boolean), i };
    });
    const by = Object.fromEntries(ts.map(t => [t.name, t]));
    ts.forEach(t => t.after.forEach(d => { if (!by[d]) throw new Error(`"${t.name}" comes after "${d}", which is not in the list.`); if (by[d].i >= t.i) throw new Error(`List "${d}" before "${t.name}".`); }));
    return ts;
  }
  function finish(ts, dur) { const end = {}; ts.forEach(t => { end[t.name] = Math.max(0, ...t.after.map(d => end[d])) + dur(t); }); return end; }
  CW.trace('fdscopepert', {
    title: 'PERT and Monte Carlo: a date with a confidence level',
    sub: 'Give each task a best, likely and worst number of days, and what it must come after. The trace works out the expected days and spread of each task, finds the critical path, then runs 1,000 simulated plans and reads off the P50 and P90 finish.',
    ask: 'A sponsor asks: when will it be live? You add up the likely days on the longest chain and quote that one number. Will it really be ready on that day?',
    rule: 'E = (BEST + 4 \u00d7 LIKELY + WORST) \u00f7 6. QUOTE P50 AND P90, NEVER ONE SINGLE DATE',
    take: f => { const l = f[f.length - 1]; return `Half of the simulated plans finish by day ${l.p50}, nine in ten by day ${l.p90}. Commit to the P90 date and plan work toward the P50.`; },
    W: 660, H: 420,
    params: [
      { k: 'pick', label: 'Example', type: 'select', v: 'claims', opts: [['claims', 'Claims reader plan'], ['rag', 'Document answer plan'], ['mine', 'My own tasks']] },
      { k: 'tasks', label: 'Tasks, one per line: Task : best : likely : worst : after', type: 'area', v: PRESET.claims },
      { k: 'seed', label: 'Random seed for the simulation', type: 'range', min: 1, max: 9, step: 1, v: 7 }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) z.set({ tasks: PRESET[z.p.pick] });
      else if (k === 'tasks' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the claims plan. Access has a long worst case and it sits on the critical path.', set: { pick: 'claims', tasks: PRESET.claims }, play: true },
      { t: 'Cut the worst case for access from 15 to 6 days and play. Watch P90 move.', set: { pick: 'mine', tasks: PRESET.claims.replace('3 : 5 : 15', '3 : 5 : 6') }, play: true },
      { t: 'Play the document answer plan. Two branches run side by side.', set: { pick: 'rag', tasks: PRESET.rag }, play: true }
    ],
    code: {
      python: `def pert(best, likely, worst):
@e      expected = (best + 4 * likely + worst) / 6
@s      spread = (worst - best) / 6
@e2     return expected, spread

def simulate(tasks, trials=1000, seed=7):
@r      rng = random.Random(seed)
@c      crit = finish(tasks, lambda t: pert(*t.days)[0])
@m      ends = sorted(max(finish(tasks, lambda t: rng.triangular(t.best, t.worst, t.likely)).values())
@m2                   for _ in range(trials))
@q      return ends[trials // 2], ends[int(trials * 0.9)]`,
      typescript: `function pert(best: number, likely: number, worst: number): [number, number] {
@e   const expected = (best + 4 * likely + worst) / 6;
@s   const spread = (worst - best) / 6;
@e2  return [expected, spread];
}

function simulate(tasks: Task[], trials = 1000, seed = 7): [number, number] {
@r   const rand = lcg(seed);
@c   const crit = finish(tasks, (t) => pert(t.best, t.likely, t.worst)[0]);
@m   const ends: number[] = [];
@m2  for (let i = 0; i < trials; i++) ends.push(Math.max(...Object.values(finish(tasks, (t) => tri(rand(), t)))));
@q   ends.sort((a, b) => a - b);
@q   return [ends[Math.floor(trials / 2)], ends[Math.floor(trials * 0.9)]];
}`
    },
    frames(p) {
      const ts = parse(p.tasks);
      ts.forEach(t => { t.e = (t.a + 4 * t.m + t.b) / 6; t.sd = (t.b - t.a) / 6; });
      const endE = finish(ts, t => t.e);
      const last = ts.reduce((a, t) => endE[t.name] > endE[a.name] ? t : a, ts[0]);
      const crit = new Set();
      let cur = last;
      while (cur) { crit.add(cur.name); const prev = cur.after.map(d => ts.find(x => x.name === d)).sort((x, y) => endE[y.name] - endE[x.name])[0]; cur = prev; }
      const likelySum = ts.filter(t => crit.has(t.name)).reduce((a, t) => a + t.m, 0);
      const r = rng(+p.seed * 7919), ends = [];
      for (let i = 0; i < 1000; i++) { const e = finish(ts, t => tri(r(), t.a, t.m, t.b)); ends.push(Math.max(...Object.values(e))); }
      ends.sort((a, b) => a - b);
      const p50 = Math.ceil(ends[500]), p90 = Math.ceil(ends[900]), eT = endE[last.name];
      const fr = [{ ph: 0, k: -1, say: `${ts.length} tasks. Adding the likely days on the longest chain gives ${likelySum} days, the number most people quote.`, calc: `sum of likely = ${likelySum}` }];
      ts.forEach((t, i) => fr.push({ ph: 1, k: i, say: `<b>${FDZ.esc(t.name)}</b>: (${t.a} + 4 \u00d7 ${t.m} + ${t.b}) \u00f7 6 = <b>${t.e.toFixed(1)} days</b>, spread ${t.sd.toFixed(1)}. ${t.b - t.m > 2 * (t.m - t.a) ? 'The worst case is far out, so the expected value sits above likely.' : ''}`, calc: `${t.name}: E = ${t.e.toFixed(1)}, sd = ${t.sd.toFixed(1)}`, line: ['e', 's', 'e2'] }));
      fr.push({ ph: 2, k: ts.length, say: `The critical path is the longest chain: <b>${[...crit].reverse().map(FDZ.esc).join(' \u2192 ')}</b>, ${eT.toFixed(1)} expected days. A delay there moves the end date.`, calc: `critical path = ${eT.toFixed(1)} days`, line: 'c' });
      fr.push({ ph: 3, k: ts.length, say: 'Now run 1,000 simulated plans. In each one, every task draws a duration between its best and worst, most often near likely.', calc: 'trials = 1000', line: ['r', 'm', 'm2'] });
      fr.push({ ph: 4, k: ts.length, say: `Sort the 1,000 finish days. Half finish by <b>day ${p50}</b> (P50), nine in ten by <b>day ${p90}</b> (P90). The naive ${likelySum} days is met in only ${Math.round(ends.filter(e => e <= likelySum).length / 10)} percent of plans.`, calc: [`P50 = day ${p50}`, `P90 = day ${p90}`], line: 'q' });
      fr.forEach(f => { Object.assign(f, { ts, crit, ends, p50, p90, likelySum, endE }); });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      const tx = 14, tw = 300, rh = 40;
      D.text(z.g, 'Task (best / likely / worst)', tx, 16, { s: 11.5, b: true, c: c.ink2 });
      f.ts.forEach((t, i) => {
        const y = 24 + i * (rh + 6), on = f.k >= i, cr = f.ph >= 2 && f.crit.has(t.name);
        MLZ.rr(z.g, tx, y, tw, rh, 8, { fill: cr ? FDZ.tint(z, 'orange', 0.25) : f.k === i ? FDZ.tint(z, 'accent', 0.25) : c.surf, stroke: cr ? c.orange : c.line, w: cr ? 2 : 1 });
        D.text(z.g, FDD.clip(z, t.name, 170, { s: 11.5, b: true }), tx + 8, y + 17, { s: 11.5, b: true, c: c.ink });
        D.text(z.g, `${t.a} / ${t.m} / ${t.b}`, tx + 8, y + 33, { s: 10.5, c: c.ink2 });
        if (on) D.text(z.g, `E ${t.e.toFixed(1)}  sd ${t.sd.toFixed(1)}`, tx + tw - 8, y + 25, { a: 'right', s: 11.5, b: true, c: c.ink });
      });
      const hx = 340, hw = z.W - hx - 14, hy = 24, hh = 300;
      if (f.ph >= 2) FDZ.node(z, hx, hy, hw, 52, 'Critical path', `${f.endE[[...f.crit][0]].toFixed(1)} expected days`, { col: 'orange', on: f.ph === 2 });
      if (f.ph >= 3) {
        const lo = Math.floor(f.ends[0]), hi = Math.ceil(f.ends[999]), nb = Math.max(1, Math.min(20, hi - lo));
        const bins = new Array(nb).fill(0);
        f.ends.forEach(e => { bins[Math.min(nb - 1, Math.floor((e - lo) / (hi - lo || 1) * nb))]++; });
        const mx = Math.max(...bins), gy = hy + 96, gh = hh - 120, bw = hw / nb;
        const X = v => hx + (v - lo) / (hi - lo || 1) * hw;
        bins.forEach((b, i) => { const h = b / mx * (gh - 20); MLZ.rr(z.g, hx + i * bw + 1, gy + gh - h, bw - 2, h, 2, { fill: FDZ.tint(z, 'accent', 0.6) }); });
        D.line(z.g, hx, gy + gh, hx + hw, gy + gh, c.ink2, 1);
        D.text(z.g, 'day ' + lo, hx, gy + gh + 14, { s: 10.5, c: c.ink2 });
        D.text(z.g, 'day ' + hi, hx + hw, gy + gh + 14, { a: 'right', s: 10.5, c: c.ink2 });
        D.text(z.g, '1,000 simulated finish days', hx + hw / 2, gy - 6, { a: 'center', s: 11, b: true, c: c.ink2 });
        if (f.ph >= 4) {
          [[f.p50, 'P50', c.green, 0], [f.p90, 'P90', c.red, 14]].forEach(([v, lab, col, dy]) => {
            const x = Math.min(hx + hw - 2, Math.max(hx + 2, X(v)));
            D.line(z.g, x, gy + 6, x, gy + gh, col, 2, [4, 3]);
            const right = lab === 'P90' && x + 64 < hx + hw;
            D.text(z.g, `${lab} ${v}`, right ? x + 4 : x - 4, gy + 12 + dy, { a: right ? 'left' : 'right', s: 11, b: true, c: col });
          });
          const ly = X(f.likelySum);
          if (ly >= hx && ly <= hx + hw) { D.line(z.g, ly, gy + 30, ly, gy + gh, c.ink, 1.5, [2, 3]); D.text(z.g, 'naive', ly, gy + gh + 28, { a: 'center', s: 10, c: c.ink }); }
          FDZ.banner(z, `Quote P50 day ${f.p50} and P90 day ${f.p90}, not day ${f.likelySum}`, true);
        }
      }
    }
  });
})();
