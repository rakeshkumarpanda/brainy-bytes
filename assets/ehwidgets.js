/* ===== Ethical Hacking (Defence) animations.
   Every animation is a step by step trace built on MLZ.trace (assets/mlwidgets.js). It starts empty. Each press of
   Step adds one piece of the picture and explains it in plain words under the picture, and assets/voiceteach.js
   reads that line aloud when the voice is on. The helpers CYZ (assets/cywidgets.js) and CYP (assets/cywidgets4.js)
   draw boxes, faces, confetti and banners. Everything shown is made up data inside the page. ===== */
const EHZ = (() => {
  const { D } = MLZ;
  /* a gate: a rounded box with a title, a short note and a tick, cross or question mark on top */
  function gate(z, x, y, w, h, title, note, st) {
    if (st === 'warn') st = 'ask';
    const c = z.col;
    const fill = st === 'ok' ? CYP.tint(z, 'green') : st === 'bad' ? CYP.tint(z, 'red') : st === 'ask' ? CYP.tint(z, 'orange') : c.surf;
    MLZ.box(z, x, y, w, h, '', { fill, stroke: st === 'bad' ? c.red : st === 'ok' ? c.green : st === 'ask' ? c.orange : c.line, w: st ? 2.2 : 1.5, r: 12 });
    D.text(z.g, title, x + w / 2, y + 20, { a: 'center', s: MLZ.fit(z.g, title, w - 10, 13, { b: true }), b: true, c: c.ink });
    MLZ.wrap(z.g, note, x + 8, y + 42, w - 16, { s: 11.5, c: c.ink2, lh: 15 });
    if (st) {
      const cx = x + w / 2, cy = y + h + 18;
      D.circle(z.g, cx, cy, 13, { fill: st === 'ok' ? c.green : st === 'bad' ? c.red : c.orange });
      D.text(z.g, st === 'ok' ? '✓' : st === 'bad' ? '✗' : '?', cx, cy + 1, { a: 'center', bl: 'middle', s: 15, b: true, c: '#fff' });
    }
  }
  /* a pill shaped label */
  function pill(z, x, y, text, col) {
    const g = z.g, s = 11, w = MLZ.tw(g, text, { s, b: true }) + 16;
    MLZ.rr(g, x, y, w, 20, 10, { fill: col || z.col.cv });
    D.text(g, text, x + w / 2, y + 11, { a: 'center', bl: 'middle', s, b: true, c: '#fff' });
    return w;
  }
  return { gate, pill };
})();

/* =====================================================================================================
   Foundations 1.1  Is this test allowed? Five checks before anyone touches a system
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, party, banner } = CYP;
  const { gate } = EHZ;
  const CASES = {
    lab: { who: 'A virtual machine you built on your own laptop', checks: [
      ['ok', 'You own it. You built the machine yourself, so you are the owner.'],
      ['ok', 'No one else needs to sign anything. Writing your own notes about what you test is still a good habit.'],
      ['ok', 'It is in scope because it is yours and it is cut off from other networks (host only networking).'],
      ['ok', 'Any time suits you, because nobody else depends on this machine.']], end: 'ok',
      say: 'Every check passes. Your own lab is the safest place to learn, and it is where every chapter of this subject asks you to practise.' },
    client: { who: 'A web server listed in a signed contract, tested on the agreed dates', checks: [
      ['ok', 'The client company owns the server, and the contract says so.'],
      ['ok', 'A manager who is allowed to approve it signed the statement of work and an authorisation letter.'],
      ['ok', 'The server’s address is on the written scope list.'],
      ['ok', 'Today is inside the agreed testing window, and only the agreed kinds of tests are used.']], end: 'ok',
      say: 'Every check passes. This is a legal, professional test. Keep the signed letter with you, and stop at once if anything looks out of scope.' },
    outscope: { who: 'A server the client uses, but it is run by their cloud provider', checks: [
      ['ask', 'The client uses it, but a different company (the provider) owns and runs the machines.'],
      ['ask', 'The client signed, but the client cannot give permission for the provider’s systems.'],
      ['bad', 'The address is not on the scope list. That alone means stop.'],
      ['ok', 'The dates are fine, but dates never fix a scope problem.']], end: 'bad',
      say: 'Stop. Not in scope. Ask the client to check the provider’s own testing policy and to add the target in writing. Many cloud providers publish what customers may test on their own resources.' },
    verbal: { who: 'Your friend says “go ahead, test our office WiFi” in a chat message', checks: [
      ['bad', 'Your friend works there, but the office network belongs to the employer, not to your friend.'],
      ['bad', 'A chat message from someone who cannot approve it is not permission.'],
      ['ask', 'There is no written scope at all, so nobody knows which devices are fair to touch.'],
      ['ask', 'No time window was agreed, so the people running the network would not know it was you.']], end: 'bad',
      say: 'Stop. This would be unauthorised access, even with good intentions. Ask your friend to put you in touch with the person who is responsible for the network, and get it in writing.' },
    bounty: { who: 'A bug bounty programme that lists *.shop.example as in scope', checks: [
      ['ok', 'The company that owns shop.example runs the programme.'],
      ['ok', 'The published programme rules are the permission, and they often include a safe harbour promise.'],
      ['ok', 'The address you are looking at matches *.shop.example on the scope list.'],
      ['ok', 'You follow the rules page: no denial of service, no reading other people’s data, and you report quickly.']], end: 'ok',
      say: 'Allowed, inside the rules. Read the whole policy before you start, because the rules page is your only permission.' },
    bountyout: { who: 'The same programme, but a payment partner’s site linked from the shop', checks: [
      ['bad', 'The payment partner is a different company that owns its own site.'],
      ['bad', 'The shop’s programme cannot give permission for the partner’s systems.'],
      ['bad', 'The partner’s domain is not on the scope list.'],
      ['ask', 'Timing does not matter when the target is out of scope.']], end: 'bad',
      say: 'Stop. Out of scope. If you noticed a problem by normal use, report it to the partner through their own disclosure channel (look for /.well-known/security.txt).' },
    iowa: { who: 'A courthouse: the state court office signed, but the county owns the building', checks: [
      ['ask', 'Two different bodies were involved: the state court administration and the county.'],
      ['ask', 'The state signed the contract, but it was not clear it could approve entry to a county owned building.'],
      ['ask', 'The written scope and the people on site understood it differently.'],
      ['bad', 'The test ran after midnight, and the county sheriff did not know about it.']], end: 'bad',
      say: 'Stop and clarify. In September 2019 two professional testers were arrested at a courthouse in Dallas County, Iowa, in a case like this. Charges were later dropped, but it shows why ownership and scope must be crystal clear before work starts.' }
  };
  trace('ehauth', {
    title: 'Is this test allowed? Four checks, then a decision',
    sub: 'Choose a situation. The checks light up one by one: who owns the system, who gave written permission, whether it is in scope, and whether the timing and methods were agreed.',
    W: 640, H: 322,
    params: [{ k: 'cs', label: 'Situation', type: 'select', v: 'client', opts: [['lab', 'My own lab machine'], ['client', 'Client server in a signed scope'], ['outscope', 'Client uses it, provider owns it'], ['verbal', 'Friend says “go ahead” in chat'], ['bounty', 'Bug bounty, domain in scope'], ['bountyout', 'Bug bounty, partner site'], ['iowa', 'Courthouse case (2019)']] }],
    tips: [
      { t: 'Play it as it is. A signed client test passes every check.', play: true },
      { t: 'Pick “Friend says go ahead in chat” and play. Good intentions are not permission.', set: { cs: 'verbal' }, play: true },
      { t: 'Pick the courthouse case. Each check is only half clear, and that is enough to stop.', set: { cs: 'iowa' }, play: true }
    ],
    frames(p) {
      const C = CASES[p.cs] || CASES.client;
      const names = ['Who owns it?', 'Written permission?', 'In scope?', 'Agreed time and methods?'];
      const fr = [{ C, n: 0, say: `The situation: <b>${C.who}</b>. Before any testing, a professional answers four questions, in this order.` }];
      C.checks.forEach((ck, i) => fr.push({ C, n: i + 1, say: `<b>${names[i]}</b> ${ck[1]}` }));
      fr.push({ C, n: 4, end: C.end, say: C.say });
      return fr;
    },
    paint(z, f) {
      const c = z.col, names = ['Who owns it?', 'Written permission?', 'In scope?', 'Time and methods?'];
      MLZ.wrap(z.g, f.C.who, 16, 22, z.W - 32, { s: 13, b: true, c: c.ink, lh: 16 });
      const w = 134, gap = 14, x0 = (z.W - (4 * w + 3 * gap)) / 2;
      names.forEach((nm, i) => {
        const ck = f.C.checks[i];
        const st = i < f.n ? ck[0] : '';
        const first = ck[1].split('. ')[0];
        const short = i < f.n ? (first.endsWith('.') ? first : first + '.') : 'Not checked yet.';
        gate(z, x0 + i * (w + gap), 50, w, 158, nm, short, st);
        if (i < 3) D.arrow(z.g, x0 + i * (w + gap) + w + 1, 129, x0 + (i + 1) * (w + gap) - 1, 129, c.ink2, 1.5, 6);
      });
      if (f.end) {
        const ok = f.end === 'ok';
        banner(z, 280, ok ? 'Allowed: go ahead, inside the agreed rules' : 'Stop: do not test until this is fixed in writing', ok);
        face(z, z.W - 40, 252, 14, ok ? 'happy' : 'sad');
        if (ok) party(z, 20, 248, 120, 26, 3);
      }
    }
  });
})();

/* =====================================================================================================
   Foundations 1.2  Red, Blue and Purple on one timeline: an agreed exercise with a test account
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, banner, tint } = CYP;
  const LANES = [['White / Purple', 'purple'], ['Red team', 'red'], ['Blue team', 'blue']];
  const PLANS = {
    good: { det: 4, cont: 22, lab: 'Alert rule in place' },
    slow: { det: 1080, cont: 1500, lab: 'Alert goes to a shared inbox' },
    none: { det: null, cont: null, lab: 'No rule for this yet' }
  };
  const fmt = m => m == null ? 'never' : m < 60 ? `${m} min` : `${Math.floor(m / 60)} h ${m % 60 ? (m % 60) + ' min' : ''}`.trim();
  trace('ehteams', {
    title: 'One exercise, three teams: who does what, minute by minute',
    sub: 'The exercise was agreed in writing: the Red team signs in to a test account from a lab machine in another country, as if a password had been stolen. Choose how ready the Blue team is and watch the timeline fill in.',
    W: 660, H: 340,
    params: [
      { k: 'blue', label: 'Blue team readiness', type: 'select', v: 'good', opts: [['good', 'Alert rule in place'], ['slow', 'Alerts go to a shared inbox'], ['none', 'No rule for this yet']] },
      { k: 'target', label: 'Goal agreed in the plan (minutes to detect)', type: 'select', v: '15', opts: [['15', '15 minutes'], ['60', '1 hour'], ['240', '4 hours']] }
    ],
    tips: [
      { t: 'Play it. With a rule in place the Blue team spots the login in minutes and locks the test account.', play: true },
      { t: 'Choose “No rule for this yet”. Nothing fires, and the Purple review turns that gap into a new rule.', set: { blue: 'none' }, play: true },
      { t: 'Choose “Alerts go to a shared inbox”. The alert exists but nobody reads it until the next day.', set: { blue: 'slow' }, play: true }
    ],
    frames(p) {
      const P = PLANS[p.blue] || PLANS.good, goal = +p.target;
      const ev = [];
      const fr = [];
      const add = (lane, t, text, say, st) => { ev.push({ lane, t, text, st }); fr.push({ ev: ev.slice(), say }); };
      add(0, 0, 'Plan signed', 'Before anything happens, the White team (the referees) and the Purple lead agree the exercise in writing: one test account, one lab machine, today only, and the goal is to detect it within ' + fmt(goal) + '.');
      add(1, 1, 'Test sign in', 'Minute 1. The Red team signs in to the test account from a lab machine in another country. This is the agreed simulation of a stolen password being used.');
      add(2, 2, 'Log arrives', 'Minute 2. The sign in is written to the identity provider’s log and sent to the SIEM, the system that collects and searches the logs.');
      if (P.det == null) {
        add(2, 30, 'No alert', 'Nothing fires. There is no rule that compares a sign in country with the user’s usual places, so the event sits quietly in the log.', 'bad');
        add(0, 60, 'Purple review', 'The Purple lead shows the Blue team the exact log line. Together they write a rule: “sign in from a country this user has never used, then alert”. They run the test again to prove it fires.', 'ok');
        fr.push({ ev: ev.slice(), end: 'gap', P, goal, say: 'Result: not detected this time, but the gap is now closed. Finding gaps safely, before a real attacker does, is the whole point of the exercise.' });
      } else {
        add(2, P.det, 'Alert', `${fmt(P.det)} after the sign in, an analyst sees the alert. ${p.blue === 'slow' ? 'It sat in a shared inbox overnight.' : 'The rule fired and paged the on duty analyst.'}`, P.det <= goal ? 'ok' : 'warn');
        add(2, P.cont, 'Account locked', `At ${fmt(P.cont)} the Blue team has checked with the account owner, locked the account and signed out every session. That is containment.`, P.cont <= goal * 3 ? 'ok' : 'warn');
        add(0, P.cont + 20, 'Purple review', P.det <= goal ? 'The Purple review confirms the rule works and records the timings. Next time they will test a harder version.' : 'The Purple review finds the slow step: alerts went to an inbox nobody watched at night. They route the alert to the on call phone.', 'ok');
        fr.push({ ev: ev.slice(), end: P.det <= goal ? 'met' : 'missed', P, goal, say: `Time to detect: <b>${fmt(P.det)}</b> against a goal of ${fmt(goal)}. Time to contain: <b>${fmt(P.cont)}</b>. ${P.det <= goal ? 'Goal met.' : 'Goal missed, and now everyone knows exactly why.'}` });
      }
      return fr;
    },
    paint(z, f) {
      const c = z.col, x0 = 120, x1 = z.W - 24, top = 34, lh = 72;
      const maxT = Math.max(60, ...f.ev.map(e => e.t)) * 1.08;
      const X = t => x0 + 10 + Math.log1p(t) / Math.log1p(maxT) * (x1 - x0 - 70);
      LANES.forEach(([nm, col], i) => {
        const y = top + i * lh;
        MLZ.box(z, 14, y, z.W - 28, lh - 10, '', { fill: tint(z, col, 0.1), stroke: c.line, r: 10 });
        D.text(z.g, nm, 24, y + lh / 2 - 1, { s: 13, b: true, c: c.ink });
      });
      D.text(z.g, 'time since the start (stretched so early minutes are wide)', x0 + 10, top + 3 * lh + 6, { s: 11, c: c.ink2 });
      let prev = null;
      const laneEnd = [0, 0, 0];
      f.ev.forEach((e, i) => {
        const y = top + e.lane * lh + (lh - 10) / 2, x = Math.max(X(e.t), laneEnd[e.lane] + 12);
        const fill = e.st === 'bad' ? c.red : e.st === 'warn' ? c.orange : e.st === 'ok' ? c.green : e.lane === 1 ? c.red : e.lane === 0 ? c.purple : c.accent;
        if (prev) D.arrow(z.g, prev[0] + 4, prev[1], x - 6, y, c.ink2, 1.2, 6);
        const w = EHZ.pill(z, x - 4, y - 10, e.text, fill);
        D.text(z.g, fmt(e.t).replace('never', ''), x + w / 2 - 4, y + 24, { a: 'center', s: 10, c: c.ink2 });
        prev = [x + w - 4, y];
        laneEnd[e.lane] = x - 4 + w;
        if (i === f.ev.length - 1 && !f.end) D.circle(z.g, x - 8, y, 4, { fill: c.ink });
      });
      if (f.end) {
        const good = f.end === 'met';
        banner(z, z.H - 40, f.end === 'gap' ? 'Gap found and fixed in the review' : good ? `Detected in ${fmt(f.P.det)}: goal met` : `Detected in ${fmt(f.P.det)}: goal missed`, f.end === 'gap' ? undefined : good);
        face(z, z.W - 44, z.H - 62, 13, good ? 'happy' : f.end === 'gap' ? 'think' : 'sad');
      }
    }
  });
})();

/* =====================================================================================================
   Foundations 1.3  Defence coverage across the 15 MITRE ATT&CK Enterprise tactics
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, banner, tint } = CYP;
  const TAC = ['Reconnaissance', 'Resource Development', 'Initial Access', 'Execution', 'Persistence', 'Privilege Escalation',
    'Stealth', 'Defense Impairment', 'Credential Access', 'Discovery', 'Lateral Movement', 'Collection', 'Command and Control',
    'Exfiltration', 'Impact'];
  /* for each defence: the tactics it helps with (0 nothing, 1 logs only, 2 detects or blocks) and a plain note */
  const DEF = [
    ['Multi factor sign in', { 2: 2, 8: 2, 10: 1 }, 'Stops most stolen password sign ins at the door.'],
    ['Patching on time', { 2: 2, 5: 2, 10: 1 }, 'Closes the known holes that exploits use, the top way in.'],
    ['Endpoint detection (EDR)', { 3: 2, 4: 2, 5: 2, 6: 1, 7: 2, 8: 2, 9: 1, 14: 2 }, 'Watches programs on each computer and can stop them.'],
    ['Central logs and SIEM rules', { 2: 1, 3: 1, 4: 1, 7: 2, 9: 2, 10: 2, 11: 1, 12: 1, 13: 1 }, 'Collects logs in one place so rules can join the dots.'],
    ['Network monitoring', { 0: 1, 10: 2, 12: 2, 13: 2 }, 'Sees unusual connections, beacons and large uploads.'],
    ['Offline backups', { 14: 2 }, 'Lets you recover when files are encrypted or wiped.'],
    ['Brand and domain watching', { 0: 1, 1: 2 }, 'Spots lookalike domains registered to fool your users.']
  ];
  const LEVELS = { basic: 2, mid: 4, full: 7 };
  trace('ehattck', {
    title: 'How much of the attack chain do your defences cover?',
    sub: 'The 15 columns are the tactics of the MITRE ATT&CK Enterprise matrix: the stages of an intrusion, from planning to impact. Choose which defences an organisation has, then step through and watch each tactic turn green (detect or block), yellow (logged only) or stay grey (blind).',
    W: 680, H: 360,
    params: [{ k: 'lvl', label: 'Defences in place', type: 'select', v: 'mid', opts: [['basic', 'Just MFA and patching'], ['mid', 'Plus EDR and a SIEM'], ['full', 'All seven defences']] }],
    tips: [
      { t: 'Play it with MFA, patching, EDR and a SIEM. Most of the middle of the chain is covered.', play: true },
      { t: 'Pick “Just MFA and patching”. The door is strong, but once inside an intruder is almost invisible.', set: { lvl: 'basic' }, play: true },
      { t: 'Pick “All seven defences”. Even then, a few tactics are only logged, which is where hunting helps.', set: { lvl: 'full' }, play: true }
    ],
    frames(p) {
      const n = LEVELS[p.lvl] || 4, use = DEF.slice(0, n);
      const cov = TAC.map(() => 0);
      const fr = [];
      use.forEach((d, i) => {
        Object.entries(d[1]).forEach(([t, v]) => { cov[t] = Math.max(cov[t], v); });
        fr.push({ use: use.slice(0, i + 1), cov: cov.slice(), say: `Add <b>${d[0]}</b>. ${d[2]} It covers: ${Object.keys(d[1]).map(t => TAC[t]).join(', ')}.` });
      });
      const g = cov.filter(v => v === 2).length, y = cov.filter(v => v === 1).length;
      const blind = TAC.filter((t, i) => !cov[i]);
      fr.push({ use, cov: cov.slice(), end: true, g, y, say: `Result: <b>${g}</b> of 15 tactics detected or blocked, <b>${y}</b> logged only, <b>${15 - g - y}</b> blind${blind.length ? ' (' + blind.join(', ') + ')' : ''}. Coverage maps like this are how Purple teams decide what to build next.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, cw = (z.W - 28) / 15, y0 = 30, h = 150;
      TAC.forEach((t, i) => {
        const x = 14 + i * cw, v = f.cov[i];
        MLZ.box(z, x + 1, y0, cw - 3, h, '', { fill: v === 2 ? tint(z, 'green', 0.55) : v === 1 ? tint(z, 'yellow', 0.55) : c.surf, stroke: c.line, r: 6 });
        z.g.save(); z.g.translate(x + cw / 2 + 4, y0 + h - 8); z.g.rotate(-Math.PI / 2);
        D.text(z.g, t, 0, 0, { s: MLZ.fit(z.g, t, h - 16, 11, { b: true }), b: true, c: c.ink });
        z.g.restore();
      });
      D.text(z.g, 'ATT&CK tactics, in the order an intrusion usually unfolds', 14, 20, { s: 11, b: true, c: c.ink2 });
      let y = y0 + h + 22;
      D.text(z.g, 'Defences added', 14, y, { s: 12, b: true, c: c.ink2 });
      let x = 14; y += 8;
      f.use.forEach(d => {
        const w = MLZ.tw(z.g, d[0], { s: 11, b: true }) + 16;
        if (x + w > z.W - 14) { x = 14; y += 26; }
        EHZ.pill(z, x, y, d[0], c.accent); x += w + 6;
      });
      const ly = z.H - 74;
      [['green', 'detect or block'], ['yellow', 'logged only'], ['', 'blind']].forEach(([k, l], i) => {
        MLZ.box(z, 14 + i * 150, ly, 16, 16, '', { fill: k ? tint(z, k, 0.55) : c.surf, r: 3 });
        D.text(z.g, l, 36 + i * 150, ly + 12, { s: 11, c: c.ink2 });
      });
      if (f.end) {
        banner(z, z.H - 44, `${f.g} of 15 tactics covered, ${f.y} logged only`, f.g >= 10 ? true : f.g >= 6 ? undefined : false);
        face(z, z.W - 40, ly + 6, 12, f.g >= 10 ? 'happy' : f.g >= 6 ? 'think' : 'sad');
      }
    }
  });
})();

/* =====================================================================================================
   Foundations 2.2  Which network setting keeps a deliberately weak practice machine safe?
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, banner, tint } = CYP;
  /* who can reach the practice VM, and can it reach out? true, false or 'pf' (only with port forwarding) */
  const MODES = {
    nat: { name: 'NAT', inet: 'pf', lan: false, host: 'pf', peer: false, out: true,
      note: 'VirtualBox hides the machine behind your laptop, the way your home router hides your laptop. It can browse out, but nothing can connect in unless you add a port forwarding rule.' },
    bridged: { name: 'Bridged', inet: false, lan: true, host: true, peer: true, out: true,
      note: 'The machine joins your home network as if it were another real device plugged into the router. Everyone on your WiFi can reach it.' },
    hostonly: { name: 'Host only', inet: false, lan: false, host: true, peer: true, out: false,
      note: 'A private network between your laptop and its virtual machines. No internet and no home network.' },
    internal: { name: 'Internal network', inet: false, lan: false, host: false, peer: true, out: false,
      note: 'A private network between virtual machines only. Even your laptop cannot reach it, only other lab machines on the same internal network.' }
  };
  const ROWS = [['inet', 'Someone on the internet'], ['lan', 'A phone on your home WiFi'], ['host', 'Your own laptop (the host)'], ['peer', 'Another lab machine'], ['out', 'Can the practice machine reach the internet?']];
  trace('ehlabnet', {
    title: 'Keep your practice machine fenced in',
    sub: 'A deliberately vulnerable practice machine must never be reachable from your home network or the internet. Pick a VirtualBox network setting and watch who can reach it.',
    W: 660, H: 340,
    params: [{ k: 'mode', label: 'VirtualBox network setting', type: 'select', v: 'hostonly', opts: [['nat', 'NAT'], ['bridged', 'Bridged adapter'], ['hostonly', 'Host only adapter'], ['internal', 'Internal network']] }],
    tips: [
      { t: 'Play “Host only”. Only your laptop and other lab machines can reach it. This is the usual safe choice.', play: true },
      { t: 'Pick “Bridged adapter”. Every device on your home WiFi can now reach the weak machine. Never use this for a vulnerable machine.', set: { mode: 'bridged' }, play: true },
      { t: 'Pick “Internal network” for a lab with several machines that must not touch anything else.', set: { mode: 'internal' }, play: true }
    ],
    frames(p) {
      const M = MODES[p.mode] || MODES.hostonly;
      const fr = [{ M, n: 0, say: `<b>${M.name}</b>. ${M.note}` }];
      ROWS.forEach(([k, label], i) => {
        const v = M[k];
        const word = v === true ? 'yes' : v === 'pf' ? 'only if you add port forwarding' : 'no';
        fr.push({ M, n: i + 1, say: `${label}${k === 'out' ? '' : ' can reach the practice machine'}: <b>${word}</b>.` });
      });
      const safe = !M.lan && M.inet !== true && !M.out;
      fr.push({ M, n: ROWS.length, end: safe ? 'ok' : p.mode === 'nat' ? 'warn' : 'bad', say: safe
        ? 'Safe for a deliberately weak machine. Give it internet only for a few minutes while installing updates, then switch back.'
        : p.mode === 'nat' ? 'Mostly fenced in, but the weak machine can reach the internet, and a careless port forwarding rule would open it up. Fine for a normal machine, not ideal for a vulnerable one.'
          : 'Not safe. A deliberately weak machine on your home network can be reached by every device there, including anything already infected. Switch to host only or internal.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, M = f.M;
      const pos = { inet: [110, 70], lan: [110, 200], host: [340, 290], peer: [560, 290], vm: [480, 190] };
      const node = (k, label, col) => { const [x, y] = pos[k]; MLZ.box(z, x - 62, y - 22, 124, 44, label, { fill: tint(z, col, 0.22), stroke: c.line, r: 12, s: 12, b: true }); };
      MLZ.box(z, 250, 140, 395, 190, '', { fill: 'transparent', stroke: c.ink2, dash: [5, 4], r: 14 });
      D.text(z.g, 'inside your laptop (VirtualBox)', 262, 322, { s: 11, b: true, c: c.ink2 });
      node('inet', 'Internet', 'blue'); node('lan', 'Home WiFi phone', 'blue'); node('host', 'Your laptop', 'green');
      node('peer', 'Other lab VM', 'purple'); node('vm', 'Weak practice VM', 'red');
      /* edge end points on the box borders, so arrows never run under a label */
      const edge = (from, to) => {
        const [x1, y1] = from, [x2, y2] = to, dx = x2 - x1, dy = y2 - y1;
        const t = Math.min(64 / Math.abs(dx || 1e-9), 24 / Math.abs(dy || 1e-9));
        return [x1 + dx * t, y1 + dy * t];
      };
      ROWS.slice(0, f.n).forEach(([k]) => {
        const v = M[k], col = v === true ? (k === 'out' || k === 'inet' || k === 'lan' ? c.red : c.green) : v === 'pf' ? c.orange : c.line;
        const A = k === 'out' ? pos.vm : pos[k], B = k === 'out' ? pos.inet : pos.vm;
        const off = k === 'out' ? 12 : k === 'inet' ? -12 : 0;   /* the two internet arrows run side by side */
        const [ax, ay] = edge(A, B), [bx, by] = edge(B, A);
        if (v) D.arrow(z.g, ax, ay + off, bx, by + off, col, v === 'pf' ? 1.5 : 2.5, 9);
        else D.text(z.g, k === 'out' ? '✗ no way out' : '✗ blocked', (ax + bx) / 2 + (k === 'out' ? 40 : 0), (ay + by) / 2 + off + (k === 'out' ? 10 : -4), { a: 'center', s: 11, b: true, c: c.ink2 });
      });
      D.text(z.g, `Setting: ${M.name}`, z.W - 20, 26, { a: 'right', s: 13, b: true, c: c.ink });
      if (f.end) {
        banner(z, 6, f.end === 'ok' ? 'Fenced in: safe for practice' : f.end === 'warn' ? 'Partly fenced: be careful' : 'Exposed: not safe for a weak machine', f.end === 'ok' ? true : f.end === 'bad' ? false : undefined);
        face(z, z.W - 40, 62, 13, f.end === 'ok' ? 'happy' : f.end === 'warn' ? 'think' : 'sad');
      }
    }
  });
})();

/* =====================================================================================================
   Web 1.1  One request through an access control layer: signed in, role, owner, tenant, then log
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, banner } = CYP;
  const { gate } = EHZ;
  const USERS = {
    asha: { name: 'Asha (customer, owns order 1002)', role: 'customer', org: 'shop' },
    ravi: { name: 'Ravi (another customer)', role: 'customer', org: 'shop' },
    meena: { name: 'Meena (support agent)', role: 'support', org: 'shop' },
    priya: { name: 'Priya (admin of a different shop)', role: 'admin', org: 'other' },
    anon: { name: 'Nobody signed in', role: null, org: null }
  };
  const ORDER = { id: 1002, owner: 'asha', org: 'shop' };
  const ALLOW = { view: ['customer', 'support', 'admin'], edit: ['customer', 'admin'], delete: ['admin'] };
  trace('ehaccess', {
    title: 'Who may touch order 1002? Follow one request through the checks',
    sub: 'Every request for an object passes the same four checks in one shared place, and every refusal is logged. Choose who asks and what they want to do.',
    W: 660, H: 330,
    params: [
      { k: 'who', label: 'Who sends the request', type: 'select', v: 'ravi', opts: Object.entries(USERS).map(([k, u]) => [k, u.name]) },
      { k: 'act', label: 'What they ask for', type: 'select', v: 'view', opts: [['view', 'View the order'], ['edit', 'Change the address'], ['delete', 'Delete the order']] }
    ],
    tips: [
      { t: 'Play it: Ravi asks for Asha’s order. He is signed in and his role may view orders, but he is not the owner, so the owner check refuses.', play: true },
      { t: 'Choose Asha and “Change the address”. Every check passes.', set: { who: 'asha', act: 'edit' }, play: true },
      { t: 'Choose Priya. She is an admin, but of a different shop, so the tenant check stops her.', set: { who: 'priya', act: 'delete' }, play: true }
    ],
    frames(p) {
      const U = USERS[p.who] || USERS.ravi, act = p.act;
      const res = [];
      const fr = [{ U, act, res: [], say: `<b>${U.name}</b> asks to <b>${act}</b> order ${ORDER.id}. The request reaches the access control layer before any database work.` }];
      const add = (st, note, say) => { res.push([st, note]); fr.push({ U, act, res: res.slice(), say }); return st === 'ok'; };
      let ok = add(U.role ? 'ok' : 'bad', U.role ? 'Valid session.' : 'No session.', U.role ? 'Check 1, authentication: the session token is valid, so we know who this is.' : 'Check 1, authentication: there is no valid session. Answer 401 and stop.');
      if (ok) ok = add(ALLOW[act].includes(U.role) ? 'ok' : 'bad', ALLOW[act].includes(U.role) ? `A ${U.role} may ${act}.` : `A ${U.role} may not ${act}.`, `Check 2, function level: the policy says “${act}” is allowed for ${ALLOW[act].join(', ')}. ${ALLOW[act].includes(U.role) ? 'This role is on the list.' : 'This role is not on the list, so stop.'}`);
      if (ok) ok = add(U.org === ORDER.org ? 'ok' : 'bad', U.org === ORDER.org ? 'Same shop.' : 'Different shop.', `Check 3, tenant: the order belongs to shop “${ORDER.org}” and the caller belongs to “${U.org}”. ${U.org === ORDER.org ? 'Same tenant.' : 'Different tenant. Even an admin of another shop must be refused.'}`);
      if (ok) {
        const owner = p.who === ORDER.owner || U.role !== 'customer';
        ok = add(owner ? 'ok' : 'bad', owner ? (p.who === ORDER.owner ? 'Owner.' : `Staff role.`) : 'Not the owner.', `Check 4, object level: ${p.who === ORDER.owner ? 'the caller owns this order.' : U.role !== 'customer' ? 'staff may handle any order in their own shop, and the access is written to an audit log.' : 'the order belongs to Asha, not to the caller. This is the check that stops IDOR, insecure direct object references.'}`);
      }
      fr.push({ U, act, res: res.slice(), end: ok, say: ok ? `Allowed. The action runs and an audit line records who did what, when.` : `Refused with ${U.role ? '404 Not Found, which reveals less than 403' : '401'}. A log line is written: user, object id, rule that refused. Many refusals from one user in a short time raise an alert.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, names = ['Signed in?', 'Role allows it?', 'Same tenant?', 'Owner or staff?'];
      MLZ.wrap(z.g, `${f.U.name} wants to ${f.act} order 1002`, 16, 24, z.W - 32, { s: 13, b: true, c: c.ink, lh: 16 });
      const w = 138, gap = 14, x0 = (z.W - (4 * w + 3 * gap)) / 2;
      names.forEach((nm, i) => {
        const r = f.res[i];
        gate(z, x0 + i * (w + gap), 48, w, 120, nm, r ? r[1] : (f.res.length > i || f.end !== undefined ? 'Not reached.' : 'Waiting.'), r ? r[0] : '');
        if (i < 3) D.arrow(z.g, x0 + i * (w + gap) + w + 1, 108, x0 + (i + 1) * (w + gap) - 1, 108, c.ink2, 1.5, 6);
      });
      if (f.end !== undefined) {
        MLZ.box(z, 16, 214, z.W - 32, 34, f.end ? `audit: user=${f.U.name.split(' ')[0].toLowerCase()} order=1002 action=${f.act} allowed` : `security log: user=${f.U.role ? f.U.name.split(' ')[0].toLowerCase() : 'none'} order=1002 action=${f.act} refused`, { mono: true, s: 12, fill: c.surf, r: 8 });
        banner(z, 268, f.end ? 'Allowed and recorded' : 'Refused and logged', f.end);
        face(z, z.W - 40, 196, 13, f.end ? 'happy' : 'sad');
      }
    }
  });
})();

/* =====================================================================================================
   Web 1.2  Grade a web response's security headers, one header at a time
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, banner, party, tint } = CYP;
  const SAMPLES = {
    weak: 'Server: Apache/2.4.49 (Unix)\nX-Powered-By: PHP/7.4.3\nSet-Cookie: session=ab12; Path=/\nContent-Type: text/html',
    some: 'Strict-Transport-Security: max-age=86400\nX-Content-Type-Options: nosniff\nX-Frame-Options: SAMEORIGIN\nSet-Cookie: session=ab12; Path=/; Secure; HttpOnly\nContent-Type: text/html; charset=utf-8',
    strong: 'Strict-Transport-Security: max-age=63072000; includeSubDomains; preload\nContent-Security-Policy: default-src \'self\'; frame-ancestors \'none\'; object-src \'none\'\nX-Content-Type-Options: nosniff\nReferrer-Policy: strict-origin-when-cross-origin\nPermissions-Policy: camera=(), microphone=(), geolocation=()\nSet-Cookie: __Host-session=ab12; Path=/; Secure; HttpOnly; SameSite=Lax\nContent-Type: text/html; charset=utf-8'
  };
  function parse(text) {
    const H = {}, cookies = [];
    String(text).split(/\n+/).forEach(l => {
      const i = l.indexOf(':');
      if (i < 1) return;
      const k = l.slice(0, i).trim().toLowerCase(), v = l.slice(i + 1).trim();
      if (k === 'set-cookie') cookies.push(v); else H[k] = v;
    });
    return { H, cookies };
  }
  function checks({ H, cookies }) {
    const out = [];
    const hsts = H['strict-transport-security'] || '';
    const age = +((hsts.match(/max-age=(\d+)/i) || [])[1] || 0);
    out.push(['HSTS', !hsts ? 'bad' : age >= 31536000 ? 'ok' : 'warn', !hsts ? 'Missing. Browsers may still try plain http first.' : age >= 31536000 ? `max-age ${age} s (at least a year). Browsers will use https only.` : `max-age ${age} s is short. Use at least 31536000 (one year).`]);
    const csp = H['content-security-policy'] || '';
    out.push(['CSP', !csp ? 'bad' : /unsafe-inline/.test(csp) ? 'warn' : 'ok', !csp ? 'Missing. Nothing limits where scripts may load from.' : /unsafe-inline/.test(csp) ? 'Present but allows unsafe-inline, which weakens it a lot.' : 'Present and limits scripts to trusted sources.']);
    const frame = /frame-ancestors/.test(csp) || /^(deny|sameorigin)$/i.test(H['x-frame-options'] || '');
    out.push(['Framing', frame ? 'ok' : 'bad', frame ? 'Other sites cannot show this page inside a frame (stops clickjacking).' : 'Missing frame-ancestors or X-Frame-Options. The page can be framed by any site.']);
    out.push(['nosniff', /nosniff/i.test(H['x-content-type-options'] || '') ? 'ok' : 'bad', /nosniff/i.test(H['x-content-type-options'] || '') ? 'Browsers will not guess file types.' : 'Missing X-Content-Type-Options: nosniff.']);
    out.push(['Referrer', H['referrer-policy'] ? 'ok' : 'warn', H['referrer-policy'] ? `Referrer-Policy: ${H['referrer-policy']}.` : 'No Referrer-Policy. Full addresses may leak to other sites.']);
    const ck = cookies.length ? cookies.every(c => /;\s*secure/i.test(c) && /;\s*httponly/i.test(c) && /;\s*samesite=/i.test(c)) : true;
    out.push(['Cookies', ck ? 'ok' : 'bad', !cookies.length ? 'No cookies set here.' : ck ? 'Every cookie has Secure, HttpOnly and SameSite.' : 'A cookie is missing Secure, HttpOnly or SameSite.']);
    const leak = [H.server, H['x-powered-by']].filter(v => v && /\d/.test(v));
    out.push(['Versions', leak.length ? 'warn' : 'ok', leak.length ? `Reveals versions (${leak.join(', ')}). Hide them, and above all keep them patched.` : 'No software versions revealed.']);
    return out;
  }
  trace('ehheaders', {
    title: 'Grade the security headers of a web response',
    sub: 'Paste the response headers of a site you run (in the browser: developer tools, Network, click the page, Headers), or pick a sample. Each step checks one header.',
    W: 660, H: 330,
    params: [
      { k: 'sample', label: 'Sample', type: 'select', v: 'weak', opts: [['weak', 'An old, unhardened server'], ['some', 'Partly hardened'], ['strong', 'Well hardened'], ['own', 'Use the box below']] },
      { k: 'own', label: 'Your headers, one per line', type: 'area', v: 'Strict-Transport-Security: max-age=31536000\nX-Content-Type-Options: nosniff' }
    ],
    tips: [
      { t: 'Play the old server. Almost everything is missing and it advertises its versions.', play: true },
      { t: 'Pick “Well hardened” and play. Every check passes.', set: { sample: 'strong' }, play: true },
      { t: 'Pick “Use the box below” and paste headers from your own site.', set: { sample: 'own' } }
    ],
    frames(p) {
      const text = p.sample === 'own' ? p.own : SAMPLES[p.sample] || SAMPLES.weak;
      const parsed = parse(text);
      if (!Object.keys(parsed.H).length && !parsed.cookies.length) throw new Error('Write headers as Name: value, one per line.');
      const C = checks(parsed), fr = [];
      fr.push({ C, n: 0, say: `The response has ${Object.keys(parsed.H).length + parsed.cookies.length} header lines. Seven checks follow.` });
      C.forEach((c, i) => fr.push({ C, n: i + 1, say: `<b>${c[0]}</b>: ${c[2]}` }));
      const score = C.reduce((s, c) => s + (c[1] === 'ok' ? 2 : c[1] === 'warn' ? 1 : 0), 0);
      const grade = score >= 13 ? 'A' : score >= 10 ? 'B' : score >= 7 ? 'C' : score >= 4 ? 'D' : 'F';
      fr.push({ C, n: C.length, score, grade, say: `Score ${score} out of 14, grade <b>${grade}</b>. ${grade === 'A' ? 'Well done.' : 'Add the missing headers in the web server or app configuration, then check again.'}` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, cw = (z.W - 28) / 7;
      f.C.forEach((ck, i) => {
        const st = i < f.n ? ck[1] : '';
        EHZ.gate(z, 14 + i * cw + 2, 24, cw - 6, 150, ck[0], st ? (st === 'ok' ? 'Good' : st === 'warn' ? 'Could be better' : 'Missing or weak') : '', st);
      });
      if (f.n && f.n <= f.C.length) {
        const ck = f.C[f.n - 1];
        MLZ.box(z, 14, 214, z.W - 28, 44, '', { fill: tint(z, ck[1] === 'ok' ? 'green' : ck[1] === 'warn' ? 'yellow' : 'red', 0.18), r: 10 });
        MLZ.wrap(z.g, `${ck[0]}: ${ck[2]}`, 24, 232, z.W - 48, { s: 12, c: c.ink, lh: 15 });
      }
      if (f.grade) {
        banner(z, 278, `Grade ${f.grade}  (${f.score} of 14)`, f.grade === 'A' ? true : f.grade === 'F' || f.grade === 'D' ? false : undefined);
        if (f.grade === 'A') party(z, 20, 272, 160, 20, 5);
      }
    }
  });
})();

/* =====================================================================================================
   Web 1.3  A poisoned package update meets your build: which defences stop it?
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, banner, party, zap, tint } = CYP;
  const TREE = [
    { id: 'app', name: 'your-shop-app', x: 330, y: 50 },
    { id: 'web', name: 'web-framework 4.2.0', x: 150, y: 130, p: 'app' },
    { id: 'pay', name: 'payments-sdk 2.1.0', x: 510, y: 130, p: 'app' },
    { id: 'log', name: 'tiny-logger 1.0.3', x: 90, y: 210, p: 'web' },
    { id: 'date', name: 'date-helper 3.3.1', x: 280, y: 210, p: 'web' },
    { id: 'http', name: 'http-client 5.0.2', x: 510, y: 210, p: 'pay' }
  ];
  trace('ehsupply', {
    title: 'A poisoned update arrives: does your build let it in?',
    sub: 'An attacker takes over the maintainer account of one small package deep in your dependency tree and publishes a harmful new version. Choose the package and the defences your build uses.',
    W: 660, H: 340,
    params: [
      { k: 'bad', label: 'Package that gets a poisoned version', type: 'select', v: 'log', opts: [['log', 'tiny-logger (two levels down)'], ['date', 'date-helper'], ['http', 'http-client']] },
      { k: 'lock', label: 'Lockfile with exact versions and hashes', type: 'select', v: '0', opts: [['0', 'No: install the newest matching version'], ['1', 'Yes: install only what the lockfile lists']] },
      { k: 'cool', label: 'Cooldown for brand new versions', type: 'select', v: '0', opts: [['0', 'None'], ['1', 'Wait 7 days before using a new version']] }
    ],
    tips: [
      { t: 'Play with no defences. The build quietly pulls the poisoned version into your app.', play: true },
      { t: 'Turn the lockfile on. The build installs exactly the version and hash you reviewed, so the poisoned one never arrives.', set: { lock: '1' }, play: true },
      { t: 'Turn only the cooldown on. Most poisoned versions are found and removed within days, before the wait ends.', set: { lock: '0', cool: '1' }, play: true }
    ],
    frames(p) {
      const bad = p.bad, lock = p.lock === '1', cool = p.cool === '1';
      const B = TREE.find(t => t.id === bad);
      const nm = B.name.split(' ')[0], ver = B.name.split(' ')[1];
      const nv = ver.replace(/\d+$/, d => +d + 1);
      const fr = [];
      fr.push({ show: TREE.length, say: 'Your app needs two packages directly. Those packages need others. Most code in a modern app comes from this tree, written by people you have never met.' });
      fr.push({ show: TREE.length, bad, nv, say: `The attacker publishes <b>${nm} ${nv}</b> with hidden harmful code. It looks like an ordinary small update.` });
      let state;
      if (lock) state = { ok: true, why: `The build reads the lockfile: ${nm} must be exactly ${ver} with a known hash. Version ${nv} is not even considered. Updating is a separate, reviewed step.` };
      else if (cool) state = { ok: true, why: `The newest matching version is ${nv}, but it is only hours old. The cooldown rule says wait 7 days, so the build keeps ${ver}. Meanwhile the community spots the poison and the registry removes it.` };
      else state = { ok: false, why: `With a version range like “^${ver}”, the build fetches the newest match, ${nv}. The poisoned code now runs inside your app and in your build server, which holds your secrets.` };
      fr.push({ show: TREE.length, bad, nv, state, say: state.why });
      fr.push({ show: TREE.length, bad, nv, state, end: true, say: state.ok ? 'Blocked. Next, the SBOM tells you instantly whether any of your apps ever used the poisoned version, so you can check older builds too.' : 'Got in. Recovery now means finding every build that used it (an SBOM makes this fast), rotating every secret the build server held, and rebuilding from clean versions.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      TREE.forEach(t => { if (t.p) { const P = TREE.find(q => q.id === t.p); D.line(z.g, P.x, P.y + 18, t.x, t.y - 18, c.line, 1.5); } });
      TREE.forEach(t => {
        const isBad = f.bad === t.id;
        const poisoned = isBad && f.state && !f.state.ok;
        const label = isBad && f.state && !f.state.ok ? t.name.replace(/[\d.]+$/, f.nv) : t.name;
        MLZ.box(z, t.x - 78, t.y - 18, 156, 36, label, { fill: poisoned ? tint(z, 'red', 0.4) : t.id === 'app' ? tint(z, 'blue', 0.25) : c.surf, stroke: poisoned ? c.red : c.line, w: poisoned ? 2.5 : 1.5, r: 10, s: 12, b: t.id === 'app', mono: t.id !== 'app' });
        if (poisoned) zap(z, t.x + 82, t.y - 16, 20);
      });
      if (f.bad) {
        const B = TREE.find(t => t.id === f.bad);
        const bx = Math.min(z.W - 170, B.x + 30), by = 262;
        MLZ.box(z, bx - 70, by - 14, 150, 28, `${B.name.split(' ')[0]} ${f.nv} (poisoned)`, { fill: tint(z, 'red', 0.2), stroke: c.red, dash: [4, 3], s: 11, mono: true, r: 8 });
        if (f.state) {
          if (f.state.ok) D.text(z.g, '✗ not installed', bx + 5, by + 30, { a: 'center', s: 12, b: true, c: c.green });
          else D.arrow(z.g, bx + 5, by - 16, B.x, B.y + 20, c.red, 2.5, 9);
        }
      }
      if (f.end) {
        banner(z, z.H - 36, f.state.ok ? 'Blocked by your build rules' : 'The poisoned version is now in your app', f.state.ok);
        face(z, z.W - 40, 40, 14, f.state.ok ? 'happy' : 'sad');
        if (f.state.ok) party(z, 20, z.H - 64, 140, 24, 7);
      }
    }
  });
})();

/* =====================================================================================================
   Web 2.1  Gluing text into a query versus sending it as a parameter
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, banner, tint } = CYP;
  /* split a SQL string into tokens with a tiny scanner, so the picture can colour code and text differently */
  function scan(sql) {
    const out = []; let i = 0;
    while (i < sql.length) {
      const ch = sql[i];
      if (ch === "'") {
        let j = i + 1;
        while (j < sql.length && sql[j] !== "'") j++;
        if (j >= sql.length) { out.push({ t: sql.slice(i), k: 'err' }); break; }
        out.push({ t: sql.slice(i, j + 1), k: 'str' }); i = j + 1;
      } else if (/\s/.test(ch)) { out.push({ t: ch, k: 'sp' }); i++; }
      else { let j = i; while (j < sql.length && !/[\s']/.test(sql[j])) j++; out.push({ t: sql.slice(i, j), k: 'code' }); i = j; }
    }
    return out;
  }
  trace('ehparam', {
    title: 'Where does your input end up: inside the code, or beside it?',
    sub: 'A customer search builds a database query from what you type. Type an ordinary name, including names with an apostrophe such as O’Brien, and compare gluing the text into the query with sending it as a parameter.',
    W: 660, H: 320,
    params: [
      { k: 'name', label: 'Name typed into the search box', type: 'text', v: "O'Brien" },
      { k: 'how', label: 'How the app builds the query', type: 'select', v: 'glue', opts: [['glue', 'Glue the text into the query (unsafe)'], ['param', 'Parameterised query (safe)']] }
    ],
    tips: [
      { t: 'Play with O’Brien and gluing. The apostrophe ends the text early, so the database sees broken code. Ordinary input changed the query’s shape.', play: true },
      { t: 'Switch to the parameterised query. The shape of the query is fixed first, and the name travels separately as plain data.', set: { how: 'param' }, play: true },
      { t: 'Try Asha with gluing. It works, which is why this bug hides in testing until a real customer has an apostrophe in their name.', set: { name: 'Asha', how: 'glue' }, play: true }
    ],
    frames(p) {
      const name = String(p.name).slice(0, 40);
      const fr = [];
      if (p.how === 'glue') {
        const tpl = "SELECT * FROM customers WHERE name = '" + '{name}' + "'";
        const sql = "SELECT * FROM customers WHERE name = '" + name + "'";
        const toks = scan(sql);
        const broken = toks.some(t => t.k === 'err') || toks.filter(t => t.k === 'str').length !== 1 || toks[toks.length - 1].k !== 'str';
        fr.push({ mode: 'glue', tpl, say: 'The app has a query with a gap, and it pastes whatever you typed into the gap as text.' });
        fr.push({ mode: 'glue', tpl, sql, toks, say: `After pasting: <code>${MLZ.esc(sql)}</code>. The database now reads this whole line as one piece of code.` });
        fr.push({ mode: 'glue', tpl, sql, toks, broken, say: broken ? 'The database splits it into code and text, and the parts in red show the problem: your apostrophe was read as the end of the text, so part of your input became code. Here it only causes an error, but it proves that input can change the meaning of the query. That is injection.' : 'This time the text sits neatly inside the quotes, so it works. But the app is still trusting input to behave, and the next name with an apostrophe will break it.' });
        fr.push({ mode: 'glue', tpl, sql, toks, broken, end: broken ? 'bad' : 'warn', say: 'Fix: never build queries by gluing text. Use parameters, which the database treats as data no matter what they contain.' });
      } else {
        fr.push({ mode: 'param', say: 'The app sends the database a fixed query with a placeholder, a question mark, where the value goes.' });
        fr.push({ mode: 'param', name, say: `Separately it sends the value <code>${MLZ.esc(name)}</code>. The database compiles the query first, so the value can never become code.` });
        fr.push({ mode: 'param', name, end: 'ok', say: `It searches for customers whose name is exactly <code>${MLZ.esc(name)}</code>, apostrophes and all. Correct for O’Brien, correct for everyone.` });
      }
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      const mono = (s, x, y, col, b) => D.text(z.g, s, x, y, { s: 13, mono: true, c: col || c.ink, b });
      D.text(z.g, f.mode === 'glue' ? 'Unsafe: query built by gluing text' : 'Safe: parameterised query', 16, 24, { s: 13, b: true, c: c.ink });
      if (f.mode === 'glue') {
        MLZ.box(z, 14, 40, z.W - 28, 44, '', { fill: c.surf, r: 8 });
        mono(f.tpl, 26, 67, c.ink2);
        if (f.toks) {
          MLZ.box(z, 14, 104, z.W - 28, 70, '', { fill: c.surf, r: 8 });
          let x = 26; const y = 134;
          f.toks.forEach(t => {
            const w = MLZ.tw(z.g, t.t, { s: 13, mono: true });
            if (x + w > z.W - 26) return;
            const col = t.k === 'str' ? c.green : t.k === 'err' ? c.red : c.accent;
            if (f.broken !== undefined && t.k !== 'sp') MLZ.rr(z.g, x - 1, y - 14, w + 2, 20, 4, { fill: tint(z, t.k === 'str' ? 'green' : t.k === 'err' ? 'red' : 'blue', 0.18) });
            mono(t.t, x, y, col, t.k === 'err');
            x += w;
          });
          if (f.broken !== undefined) D.text(z.g, 'blue = read as code    green = read as text    red = broken', 26, 162, { s: 11, c: c.ink2 });
        }
      } else {
        MLZ.box(z, 14, 40, z.W - 28, 44, '', { fill: c.surf, r: 8 });
        mono('SELECT * FROM customers WHERE name = ?', 26, 67, c.accent);
        if (f.name !== undefined) {
          MLZ.box(z, 14, 104, z.W - 28, 70, '', { fill: tint(z, 'green', 0.15), r: 8 });
          D.text(z.g, 'value 1 (data only, never code):', 26, 128, { s: 12, b: true, c: c.ink2 });
          mono(f.name, 26, 154, c.green, true);
        }
      }
      if (f.end) {
        banner(z, 200, f.end === 'ok' ? 'Input stays data: safe' : f.end === 'bad' ? 'Input changed the query: injection' : 'Works by luck: still unsafe', f.end === 'ok' ? true : f.end === 'bad' ? false : undefined);
        face(z, z.W - 40, 260, 15, f.end === 'ok' ? 'happy' : f.end === 'bad' ? 'sad' : 'think');
      }
    }
  });
})();

/* =====================================================================================================
   Web 2.2  Putting a comment on a page: as markup, or as encoded text
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, banner, tint } = CYP;
  /* split text into plain text and anything shaped like an HTML tag */
  function tags(s) {
    const out = []; const re = /<\/?[a-zA-Z][^<>]*>/g; let last = 0, m;
    while ((m = re.exec(s))) {
      if (m.index > last) out.push({ t: s.slice(last, m.index), k: 'txt' });
      out.push({ t: m[0], k: 'tag' }); last = re.lastIndex;
    }
    if (last < s.length) out.push({ t: s.slice(last), k: 'txt' });
    return out;
  }
  const enc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#x27;');
  trace('ehencode', {
    title: 'Does your comment show as text, or does it turn into page code?',
    sub: 'A blog shows each reader comment on the page. Type a comment with a harmless tag such as &lt;b&gt;, then compare pasting it in as markup with encoding it as text first.',
    W: 660, H: 330,
    params: [
      { k: 'msg', label: 'Comment typed by a reader', type: 'text', v: 'Fish <b>and</b> chips' },
      { k: 'how', label: 'How the page shows it', type: 'select', v: 'raw', opts: [['raw', 'Paste as markup (innerHTML, unsafe)'], ['enc', 'Encode as text (textContent, safe)']] }
    ],
    tips: [
      { t: 'Play with the bold tag pasted as markup. The browser obeys the tag, so a reader’s text has become part of the page’s code.', play: true },
      { t: 'Switch to encoding. The angle brackets are turned into <code>&amp;lt;</code> and <code>&amp;gt;</code>, so the browser shows them as plain characters.', set: { how: 'enc' }, play: true },
      { t: 'Try Tom & Jerry with encoding. The &amp; becomes <code>&amp;amp;</code> in the source and still shows correctly on screen.', set: { msg: 'Tom & Jerry', how: 'enc' }, play: true }
    ],
    frames(p) {
      const msg = String(p.msg).slice(0, 44);
      const parts = tags(msg), hasTag = parts.some(t => t.k === 'tag');
      const fr = [];
      if (p.how === 'raw') {
        fr.push({ mode: 'raw', msg, say: 'The page has a comment box, and the code does <code>box.innerHTML = comment</code>, which tells the browser to read the comment as HTML.' });
        fr.push({ mode: 'raw', msg, parts, src: true, say: hasTag ? 'The browser reads the page source. The parts in red look like tags, so the browser treats them as instructions, not words.' : 'The browser reads the page source. Nothing looks like a tag this time, so it is all shown as words.' });
        fr.push({ mode: 'raw', msg, parts, src: true, shown: true, say: hasTag ? 'On screen the tag has vanished and changed how the text looks. A harmless bold tag proves the reader controls the page’s code. A script tag would run with the site’s full trust. That is cross site scripting, XSS.' : 'It looks fine, but only by luck. The next comment with a tag will be obeyed.' });
        fr.push({ mode: 'raw', msg, parts, src: true, shown: true, end: hasTag ? 'bad' : 'warn', say: 'Fix: put text on pages as text. Use textContent in the browser, or let a template engine encode it on the server.' });
      } else {
        const e = enc(msg);
        fr.push({ mode: 'enc', msg, say: 'This time the code does <code>box.textContent = comment</code>, or the server template encodes the comment before sending it.' });
        fr.push({ mode: 'enc', msg, e, src: true, say: `Encoding swaps the five special characters for safe codes. The source now holds <code>${MLZ.esc(e)}</code>.` });
        fr.push({ mode: 'enc', msg, e, src: true, shown: true, say: 'The browser turns the codes back into characters for display, but never reads them as tags. The reader sees exactly what was typed.' });
        fr.push({ mode: 'enc', msg, e, src: true, shown: true, end: 'ok', say: 'Input stayed text. This one habit, encoding output for where it lands, stops most XSS.' });
      }
      return fr;
    },
    paint(z, f) {
      const c = z.col, W = z.W;
      const mono = (s, x, y, col, b) => D.text(z.g, s, x, y, { s: 13, mono: true, c: col || c.ink, b });
      D.text(z.g, f.mode === 'raw' ? 'Unsafe: comment pasted in as markup' : 'Safe: comment encoded as text', 16, 24, { s: 13, b: true, c: c.ink });
      D.text(z.g, 'What the reader typed', 16, 50, { s: 11.5, b: true, c: c.ink2 });
      MLZ.box(z, 14, 58, W - 28, 34, '', { fill: c.surf, r: 8 });
      mono(f.msg, 26, 80, c.ink);
      if (f.src) {
        D.text(z.g, 'Page source the browser reads', 16, 116, { s: 11.5, b: true, c: c.ink2 });
        MLZ.box(z, 14, 124, W - 28, 34, '', { fill: c.surf, r: 8 });
        let x = 26; const y = 146;
        const pre = '<p>', post = '</p>';
        mono(pre, x, y, c.ink2); x += MLZ.tw(z.g, pre, { s: 13, mono: true });
        if (f.mode === 'raw') {
          f.parts.forEach(t => {
            const w = MLZ.tw(z.g, t.t, { s: 13, mono: true });
            if (x + w > W - 70) return;
            if (t.k === 'tag') MLZ.rr(z.g, x - 1, y - 14, w + 2, 20, 4, { fill: tint(z, 'red', 0.2) });
            mono(t.t, x, y, t.k === 'tag' ? c.red : c.green, t.k === 'tag');
            x += w;
          });
        } else {
          const s = f.e.length > 46 ? f.e.slice(0, 45) + '…' : f.e;
          const w = MLZ.tw(z.g, s, { s: 13, mono: true });
          MLZ.rr(z.g, x - 1, y - 14, w + 2, 20, 4, { fill: tint(z, 'green', 0.2) });
          mono(s, x, y, c.green); x += w;
        }
        mono(post, x, y, c.ink2);
      }
      if (f.shown) {
        D.text(z.g, 'What the screen shows', 16, 182, { s: 11.5, b: true, c: c.ink2 });
        MLZ.box(z, 14, 190, W - 28, 34, '', { fill: '#ffffff', stroke: c.line, r: 8 });
        let x = 26; const y = 212;
        if (f.mode === 'raw') {
          let bold = false;
          f.parts.forEach(t => {
            if (t.k === 'tag') { if (/^<b>$/i.test(t.t) || /^<strong>$/i.test(t.t)) bold = true; if (/^<\/(b|strong)>$/i.test(t.t)) bold = false; return; }
            const w = MLZ.tw(z.g, t.t, { s: 14, b: bold });
            D.text(z.g, t.t, x, y, { s: 14, b: bold, c: '#111' }); x += w;
          });
        } else {
          D.text(z.g, f.msg, x, y, { s: 14, c: '#111' });
        }
      }
      if (f.end) {
        banner(z, 244, f.end === 'ok' ? 'Comment stayed text: safe' : f.end === 'bad' ? 'Comment became page code: XSS' : 'Works by luck: still unsafe', f.end === 'ok' ? true : f.end === 'bad' ? false : undefined);
        face(z, W - 40, 300, 15, f.end === 'ok' ? 'happy' : f.end === 'bad' ? 'sad' : 'think');
      }
    }
  });
})();

/* =====================================================================================================
   Web 2.3  A settings change request: who sent it, and do the CSRF defences notice?
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, banner } = CYP;
  const { gate } = EHZ;
  const DEF = { none: 'No defences', samesite: 'SameSite=Lax cookie', token: 'CSRF token', all: 'All three layers' };
  trace('ehcsrf', {
    title: 'Did the user really mean to click “Save settings”?',
    sub: 'Asha is signed in to her shop account. A request arrives asking to change her email settings. Choose where it started and which defences the shop uses. Green means the check did its job, red means it let a forged request through.',
    W: 660, H: 330,
    params: [
      { k: 'from', label: 'Where the request started', type: 'select', v: 'other', opts: [['own', 'Shop’s own page (Asha clicked Save)'], ['other', 'Another website’s page']] },
      { k: 'def', label: 'Defences the shop uses', type: 'select', v: 'none', opts: Object.entries(DEF) }
    ],
    tips: [
      { t: 'Play with no defences and a request from another site. The browser attaches Asha’s cookie anyway, so the shop thinks Asha asked. That is CSRF.', play: true },
      { t: 'Switch on SameSite=Lax. The browser keeps the cookie at home for this cross site form post, so the shop sees nobody signed in.', set: { def: 'samesite' }, play: true },
      { t: 'Choose all three layers and Asha’s own page. Real clicks still pass every check, which is the whole goal.', set: { def: 'all', from: 'own' }, play: true }
    ],
    frames(p) {
      const own = p.from === 'own', d = p.def;
      const useSS = d === 'samesite' || d === 'all', useFM = d === 'all', useTok = d === 'token' || d === 'all';
      const res = [];
      const fr = [{ own, d, res: [], say: own ? 'Asha is on the shop’s own settings page and presses Save. Her browser sends a POST request to the shop.' : 'Asha is reading another website in a second tab. That page quietly makes her browser send a POST request to the shop. She clicked nothing on the shop.' }];
      const add = (st, note, say) => { res.push([st, note]); fr.push({ own, d, res: res.slice(), say }); };
      const cookie = own || !useSS;
      add(cookie ? (own ? 'ok' : 'bad') : 'ok', cookie ? 'Cookie sent.' : 'Cookie kept back.', cookie ? (own ? 'Check 1, cookie: a same site request, so the browser attaches Asha’s session cookie as normal.' : `Check 1, cookie: ${useSS ? '' : 'the cookie has SameSite=None, so '}the browser attaches Asha’s session cookie even though the request came from another site. The shop cannot tell from the cookie alone.`) : 'Check 1, cookie: the session cookie is marked SameSite=Lax, so the browser does not send it on a POST that started on another site. The shop sees nobody signed in.');
      let blocked = !cookie;
      if (useFM) add('ok', own ? 'same-origin: accepted.' : 'cross-site: refused.', own ? 'Check 2, Fetch Metadata: the browser adds <code>Sec-Fetch-Site: same-origin</code>. The shop accepts it.' : 'Check 2, Fetch Metadata: the browser adds <code>Sec-Fetch-Site: cross-site</code>. The shop refuses state changing requests from other sites.');
      else add('', 'Not checked.', 'Check 2, Fetch Metadata: the shop does not look at the Sec-Fetch-Site or Origin header, so this layer is missing.');
      if (useFM && !own) blocked = true;
      if (useTok) add('ok', own ? 'Token matches.' : 'No token: refused.', own ? 'Check 3, CSRF token: the shop’s own form carried a secret random token tied to Asha’s session, and it matches.' : 'Check 3, CSRF token: the other site cannot read the shop’s pages, so it cannot know the secret token. The request has none, so it is refused.');
      else add('', 'Not checked.', 'Check 3, CSRF token: the shop does not use tokens, so this layer is missing.');
      if (useTok && !own) blocked = true;
      const end = own ? 'ok' : blocked ? 'stop' : 'bad';
      fr.push({ own, d, res: res.slice(), end, say: own ? 'Saved. Asha meant it, and every layer agreed. Good defences never get in the way of real users.' : blocked ? 'Refused, and a security log line records the cross site attempt. One layer is enough to stop it, and several layers cover each other’s gaps.' : 'The change went through, and Asha never meant it. Fix: SameSite cookies, a Fetch Metadata or Origin check, and CSRF tokens on every state changing form.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, names = ['Session cookie', 'Fetch Metadata', 'CSRF token'];
      MLZ.wrap(z.g, `${f.own ? 'From the shop’s own page' : 'From another website'}  ·  defences: ${DEF[f.d]}`, 16, 24, z.W - 32, { s: 13, b: true, c: c.ink, lh: 16 });
      const w = 176, gap = 26, x0 = (z.W - (3 * w + 2 * gap)) / 2;
      names.forEach((nm, i) => {
        const r = f.res[i];
        gate(z, x0 + i * (w + gap), 48, w, 116, nm, r ? r[1] : 'Waiting.', r ? r[0] : '');
        if (i < 2) D.arrow(z.g, x0 + i * (w + gap) + w + 1, 106, x0 + (i + 1) * (w + gap) - 1, 106, c.ink2, 1.5, 6);
      });
      if (f.end) {
        const ok = f.end !== 'bad';
        MLZ.box(z, 16, 214, z.W - 32, 34, f.end === 'ok' ? 'audit: user=asha action=update_email_settings result=saved' : f.end === 'stop' ? 'security log: action=update_email_settings origin=cross-site result=refused' : 'audit: user=asha action=update_email_settings result=saved (not intended)', { mono: true, s: 12, fill: c.surf, r: 8 });
        banner(z, 268, f.end === 'ok' ? 'Real click: saved' : f.end === 'stop' ? 'Forged request: refused' : 'Forged request went through: CSRF', ok);
        face(z, z.W - 40, 200, 13, ok ? 'happy' : 'sad');
      }
    }
  });
})();

/* =====================================================================================================
   Web 2.4  One uploaded file through five checks
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, banner } = CYP;
  const { gate } = EHZ;
  const ALLOW = { jpg: 'image', jpeg: 'image', png: 'image', pdf: 'pdf' };
  const KINDS = {
    jpeg: { label: 'A real JPEG photo', magic: 'FF D8 FF', fam: 'image' },
    png: { label: 'A real PNG picture', magic: '89 50 4E 47', fam: 'image' },
    pdf: { label: 'A real PDF document', magic: '25 50 44 46 (%PDF)', fam: 'pdf' },
    text: { label: 'A plain text file', magic: '48 65 6C 6C (Hell…)', fam: null }
  };
  trace('ehupload', {
    title: 'Can this file be stored safely? Five checks for every upload',
    sub: 'A job site lets people upload a photo or a CV. Type a file name, choose what the file really contains and its size, then watch the upload pass through the checks.',
    W: 660, H: 340,
    params: [
      { k: 'name', label: 'File name sent by the browser', type: 'text', v: 'My Photo.JPG' },
      { k: 'kind', label: 'What the file really contains', type: 'select', v: 'jpeg', opts: Object.entries(KINDS).map(([k, v]) => [k, v.label]) },
      { k: 'size', label: 'File size', type: 'select', v: '2', opts: [['2', '2 MB'], ['9', '9 MB'], ['40', '40 MB']] }
    ],
    tips: [
      { t: 'Play the ordinary photo. Every check passes, and the file is stored under a new random name.', play: true },
      { t: 'Keep the name but choose a plain text file. The name says JPG, but the first bytes do not match, so the content check refuses it.', set: { kind: 'text' }, play: true },
      { t: 'Try the name ../../notes.pdf with a real PDF. The path parts are thrown away, so only notes.pdf is kept, and the file is still renamed.', set: { name: '../../notes.pdf', kind: 'pdf', size: '2' }, play: true }
    ],
    frames(p) {
      const raw = String(p.name).slice(0, 40), K = KINDS[p.kind] || KINDS.jpeg, size = +p.size;
      const base = raw.split(/[\\/]/).pop();
      const dot = base.lastIndexOf('.'), ext = dot > 0 ? base.slice(dot + 1).toLowerCase() : '';
      const stripped = base !== raw;
      const res = [];
      const fr = [{ raw, res: [], say: `The browser sends a file called <code>${MLZ.esc(raw)}</code>. Everything about it, the name, the claimed type and the content, is chosen by the user, so the server trusts none of it.` }];
      const add = (st, note, say) => { res.push([st, note]); fr.push({ raw, res: res.slice(), say }); return st !== 'bad'; };
      let ok = add(ALLOW[ext] ? (stripped ? 'warn' : 'ok') : 'bad', ALLOW[ext] ? (stripped ? `Path removed. .${ext} allowed.` : `.${ext} is allowed.`) : `.${ext || 'none'} not allowed.`,
        `Check 1, name: ${stripped ? `the name had folder parts, which could point outside the upload folder. They are thrown away, leaving <code>${MLZ.esc(base)}</code>. ` : ''}${ALLOW[ext] ? `The extension, lower cased, is <code>.${ext}</code>, which is on the allow list of jpg, jpeg, png and pdf.` : `The extension <code>.${MLZ.esc(ext || 'none')}</code> is not on the allow list, so the upload stops here.`}`);
      if (ok) ok = add(K.fam === ALLOW[ext] ? 'ok' : 'bad', K.fam === ALLOW[ext] ? 'Bytes match.' : 'Bytes do not match.',
        `Check 2, content: the first bytes are <code>${K.magic}</code>. ${K.fam === ALLOW[ext] ? `That is the signature of a real ${K.fam === 'image' ? 'picture' : 'PDF'}, which matches the extension.` : 'They do not match the extension, so the file is not what its name claims. Refused.'}`);
      if (ok) ok = add(size <= 10 ? 'ok' : 'bad', size <= 10 ? `${size} MB, under 10.` : `${size} MB, over 10.`, `Check 3, size: the limit is 10 MB. ${size <= 10 ? 'This file fits.' : 'This file is too big, and it is refused before it fills the disk.'}`);
      if (ok) ok = add('ok', 'Renamed, private store.', 'Check 4, storage: the file gets a new random name, such as <code>7f3a9c2e.' + ext + '</code>, and is kept outside the website folder, so it can never run as code. The original name is saved separately as data.');
      if (ok) ok = add('ok', 'Scan clean.', 'Check 5, scan: an antivirus engine such as ClamAV scans the file. It is clean, so it is released for use. When shown again it is served with <code>Content-Disposition: attachment</code> and <code>X-Content-Type-Options: nosniff</code>.');
      fr.push({ raw, res: res.slice(), end: ok, say: ok ? 'Stored safely. Each check is simple, and together they turn an untrusted file into data that can only ever be downloaded or displayed.' : 'Refused, and the reason is logged. A user who keeps sending refused files from one account or address is worth a look.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, names = ['Name', 'Content', 'Size', 'Storage', 'Scan'];
      MLZ.wrap(z.g, `Upload: ${f.raw}`, 16, 24, z.W - 32, { s: 13, b: true, c: c.ink, lh: 16 });
      const w = 116, gap = 10, x0 = (z.W - (5 * w + 4 * gap)) / 2;
      names.forEach((nm, i) => {
        const r = f.res[i];
        gate(z, x0 + i * (w + gap), 48, w, 116, nm, r ? r[1] : (f.end !== undefined ? 'Not reached.' : 'Waiting.'), r ? r[0] : '');
        if (i < 4) D.arrow(z.g, x0 + i * (w + gap) + w + 1, 106, x0 + (i + 1) * (w + gap) - 1, 106, c.ink2, 1.5, 5);
      });
      if (f.end !== undefined) {
        MLZ.box(z, 16, 222, z.W - 32, 34, f.end ? 'upload: stored as 7f3a9c2e in private storage, scan=clean' : `upload refused: reason=${f.res.length === 1 ? 'extension' : f.res.length === 2 ? 'content mismatch' : 'too large'}`, { mono: true, s: 12, fill: c.surf, r: 8 });
        banner(z, 276, f.end ? 'Stored safely' : 'Refused and logged', f.end);
        face(z, z.W - 26, 198, 13, f.end ? 'happy' : 'sad');
      }
    }
  });
})();

/* =====================================================================================================
   Web 3.1  One sign in attempt through throttling, password, second factor and session
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, banner } = CYP;
  const { gate } = EHZ;
  const WHO = {
    owner: 'Ravi himself, on his own phone',
    busy: 'Leaked password, one busy address',
    spread: 'Leaked password, many addresses',
    lookalike: 'Look alike site caught password and code'
  };
  const MFA = { none: 'Password only', otp: 'Password plus a one time code', passkey: 'Passkey (WebAuthn)' };
  trace('ehlogin', {
    title: 'Is this really Ravi signing in? Follow one attempt through four checks',
    sub: 'Ravi reused his password on another site that was breached. Choose who is trying to sign in to his account and how the site checks sign ins. Green means a check did its job, orange means it could not tell, red means it let the wrong person through.',
    W: 660, H: 330,
    params: [
      { k: 'who', label: 'Who is signing in', type: 'select', v: 'spread', opts: Object.entries(WHO) },
      { k: 'mfa', label: 'How the site checks sign ins', type: 'select', v: 'none', opts: Object.entries(MFA) }
    ],
    tips: [
      { t: 'Play with password only and attempts spread over many addresses. Each address tries just once, so throttling does not notice, and the leaked password works.', play: true },
      { t: 'Add a one time code. The password alone is no longer enough, so the attempt stops at the second factor check.', set: { mfa: 'otp' }, play: true },
      { t: 'Choose the look alike site. A typed code can be passed on, but a passkey only answers the real site’s address, so it cannot be tricked.', set: { who: 'lookalike', mfa: 'passkey' }, play: true }
    ],
    frames(p) {
      const who = WHO[p.who] ? p.who : 'spread', m = MFA[p.mfa] ? p.mfa : 'none', real = who === 'owner';
      const res = [];
      const fr = [{ who, m, res: [], say: `${who === 'owner' ? 'Ravi himself' : who === 'lookalike' ? 'Someone who tricked Ravi into typing his password and code on a look alike site' : 'Someone holding Ravi’s leaked password, ' + (who === 'busy' ? 'from one very busy address,' : 'spread over many addresses,')} tries to sign in to Ravi’s account. The site uses: <b>${MFA[m]}</b>.` }];
      const add = (st, note, say) => { res.push([st, note]); fr.push({ who, m, res: res.slice(), say }); return st === 'ok' || st === 'warn'; };
      let ok;
      if (who === 'busy') ok = add('ok', '400 tries from one address: blocked.', 'Check 1, throttling: this address sent 400 sign in attempts for many different accounts in ten minutes. The rate limit blocks it and an alert fires. Defenders call this pattern credential stuffing.');
      else ok = add(real ? 'ok' : 'warn', real ? 'Normal rate.' : 'One try per address: passes.', real ? 'Check 1, throttling: one attempt from Ravi’s usual phone. Normal.' : 'Check 1, throttling: each address tries only once, so a simple per address limit does not notice. Wider signals, such as many failures across the whole site, are needed here.');
      if (who === 'busy') {
        fr.push({ who, m, res: res.slice(), end: 'stop', say: 'Stopped at the door. Rate limits per address and per account, plus alerts on failure spikes, catch noisy credential stuffing early.' });
        return fr;
      }
      add(real ? 'ok' : 'bad', real ? 'Correct.' : 'Leaked password works.', real ? 'Check 2, password: correct.' : 'Check 2, password: the password is correct, because Ravi reused it and it leaked from another site. A password alone cannot tell Ravi from someone holding a copy. A check against known breached passwords would have warned Ravi to change it.');
      if (m === 'none') {
        add(real ? 'ok' : 'bad', 'Not asked.', 'Check 3, second factor: the site does not ask for one.');
      } else if (m === 'otp') {
        if (who === 'lookalike') add('bad', 'Code passed on.', 'Check 3, one time code: Ravi typed his code into the look alike site, which passed it on within seconds. Typed codes are much better than nothing, but they can be relayed.');
        else add(real ? 'ok' : 'ok', real ? 'Code correct.' : 'No code: refused.', real ? 'Check 3, one time code: Ravi types the code from his app. Correct.' : 'Check 3, one time code: the person does not have Ravi’s phone, so there is no code. Refused.');
      } else {
        add('ok', real ? 'Passkey signs for this site.' : who === 'lookalike' ? 'Wrong site: passkey refuses.' : 'No passkey: refused.', real ? 'Check 3, passkey: Ravi’s phone signs a challenge for this exact site after he unlocks it. Correct, and there was nothing to type.' : who === 'lookalike' ? 'Check 3, passkey: a passkey is tied to the real site’s address. On the look alike site there is no passkey to use, and nothing typed can be passed on. Phishing resistant.' : 'Check 3, passkey: the person does not have Ravi’s device, so nothing can sign the challenge. Refused.');
      }
      const through = real || m === 'none' || (m === 'otp' && who === 'lookalike');
      if (through) add(real ? 'ok' : 'bad', real ? 'New session, safe flags.' : 'Session given away.', real ? 'Check 4, session: a brand new random session id is issued, the cookie is HttpOnly, Secure and SameSite, and it expires after a set idle time.' : 'Check 4, session: a valid session is issued to the wrong person. Now only later detection, such as a new device alert to Ravi, can help.');
      else add('', 'Not reached.', 'Check 4, session: never reached, because the attempt was refused.');
      fr.push({ who, m, res: res.slice(), end: real ? 'ok' : through ? 'bad' : 'stop', say: real ? 'Ravi is in, with little effort. Good sign in security is strong for attackers and easy for the real person.' : through ? `The account was taken over. Fix: ${m === 'none' ? 'add a second factor, ideally passkeys, and check passwords against breach lists.' : 'move to phishing resistant passkeys, and alert users about new devices.'}` : 'Refused, logged, and Ravi gets a message that someone tried his password, so he can change it.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, names = ['Throttling', 'Password', 'Second factor', 'Session'];
      MLZ.wrap(z.g, `${WHO[f.who]}  ·  ${MFA[f.m]}`, 16, 22, z.W - 32, { s: 12.5, b: true, c: c.ink, lh: 15 });
      const w = 140, gap = 16, x0 = (z.W - (4 * w + 3 * gap)) / 2;
      names.forEach((nm, i) => {
        const r = f.res[i];
        gate(z, x0 + i * (w + gap), 48, w, 116, nm, r ? r[1] : (f.end ? 'Not reached.' : 'Waiting.'), r ? r[0] : '');
        if (i < 3) D.arrow(z.g, x0 + i * (w + gap) + w + 1, 106, x0 + (i + 1) * (w + gap) - 1, 106, c.ink2, 1.5, 6);
      });
      if (f.end) {
        const ok = f.end !== 'bad';
        MLZ.box(z, 16, 222, z.W - 32, 34, f.end === 'ok' ? 'auth: user=ravi result=success factor=' + f.m + ' device=known' : f.end === 'stop' ? 'auth: user=ravi result=refused, user notified' : 'auth: user=ravi result=success device=NEW (not Ravi)', { mono: true, s: 12, fill: c.surf, r: 8 });
        banner(z, 276, f.end === 'ok' ? 'Ravi signed in' : f.end === 'stop' ? 'Takeover stopped' : 'Account taken over', ok);
        face(z, z.W - 26, 198, 13, ok ? 'happy' : 'sad');
      }
    }
  });
})();

/* =====================================================================================================
   Web 3.2  When the permission check itself breaks: fail open or fail closed?
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, banner } = CYP;
  const { gate } = EHZ;
  const ERR = { none: 'Works normally', timeout: 'Times out after 5 seconds', garbage: 'Sends back an answer that cannot be read' };
  const HOW = { open: 'On any error, allow (fail open)', closed: 'On any error, refuse (fail closed)', retry: 'Retry once, then refuse and alert' };
  trace('ehfail', {
    title: 'The permission service breaks. What does the app do?',
    sub: 'Before showing a payslip, an HR app asks a separate permission service: may Ravi see payslip 88? Ravi is not allowed. Choose how the permission service behaves and how the app handles errors.',
    W: 660, H: 330,
    params: [
      { k: 'err', label: 'The permission service', type: 'select', v: 'timeout', opts: Object.entries(ERR) },
      { k: 'how', label: 'How the app handles errors', type: 'select', v: 'open', opts: Object.entries(HOW) }
    ],
    tips: [
      { t: 'Play a timeout with fail open. The check never answered, the app assumed yes, and Ravi sees a payslip he should not.', play: true },
      { t: 'Switch to fail closed. Same timeout, but the app refuses and shows a friendly error. Safe, though Ravi must try again later.', set: { how: 'closed' }, play: true },
      { t: 'Choose retry then refuse and alert. A short blip is handled quietly, and a real outage reaches the on call engineer.', set: { how: 'retry' }, play: true }
    ],
    frames(p) {
      const e = ERR[p.err] ? p.err : 'timeout', h = HOW[p.how] ? p.how : 'open';
      const res = [];
      const fr = [{ e, h, res: [], say: 'Ravi opens payslip 88, which belongs to someone else. The app asks the permission service whether Ravi may see it.' }];
      const add = (st, note, say) => { res.push([st, note]); fr.push({ e, h, res: res.slice(), say }); };
      if (e === 'none') {
        add('ok', 'Answer: no.', 'Step 1, ask: the permission service answers quickly: no, Ravi may not see payslip 88.');
        add('ok', 'No error.', 'Step 2, errors: nothing went wrong, so the error handling is not used at all.');
        add('ok', 'Refused.', 'Step 3, decision: the app follows the answer and refuses.');
        add('ok', 'Logged.', 'Step 4, record: a log line notes the refused access. Normal day.');
        fr.push({ e, h, res: res.slice(), end: 'ok', say: 'On a normal day every handling choice looks the same. The difference only shows when something breaks, which is why it must be designed and tested on purpose.' });
        return fr;
      }
      const retryOk = h === 'retry' && e === 'timeout';
      add('warn', e === 'timeout' ? 'No answer in 5 s.' : 'Unreadable answer.', `Step 1, ask: ${e === 'timeout' ? 'the permission service does not answer within 5 seconds.' : 'the answer comes back damaged and cannot be read.'}`);
      add(h === 'open' ? 'bad' : 'ok', h === 'open' ? 'Error treated as yes.' : h === 'closed' ? 'Error treated as no.' : retryOk ? 'Retry: answer no.' : 'Retry fails: no.', h === 'open' ? 'Step 2, errors: the code catches the error and carries on as if the check passed. This is failing open, CWE-636, and it is exactly what OWASP A10:2025 warns about.' : h === 'closed' ? 'Step 2, errors: the code treats any error as a refusal. This is failing closed, also called failing securely.' : retryOk ? 'Step 2, errors: the app waits a moment and asks once more. This time the service answers: no.' : 'Step 2, errors: the app retries once, the answer is still unreadable, so it refuses.');
      add(h === 'open' ? 'bad' : 'ok', h === 'open' ? 'Payslip shown.' : 'Refused, friendly page.', h === 'open' ? 'Step 3, decision: Ravi sees payslip 88. Private salary data leaked because of an error, not because of any rule.' : 'Step 3, decision: Ravi sees a friendly “please try again shortly” page. No stack trace or internal detail is shown.');
      add(h === 'open' ? 'bad' : h === 'retry' ? 'ok' : 'warn', h === 'open' ? 'Nothing logged.' : h === 'retry' ? (retryOk ? 'Blip logged.' : 'Alert sent.') : 'Logged, no alert.', h === 'open' ? 'Step 4, record: the error was swallowed, so the logs show nothing unusual. Nobody knows.' : h === 'retry' ? (retryOk ? 'Step 4, record: the blip is logged with the retry, and counted on a dashboard.' : 'Step 4, record: a structured error is logged and an alert goes to the on call engineer, because the permission service is broken.') : 'Step 4, record: the error is logged, but nobody is told. Better, but an outage could go unnoticed.');
      fr.push({ e, h, res: res.slice(), end: h === 'open' ? 'bad' : 'ok', say: h === 'open' ? 'Fix: security checks must fail closed, errors must be logged with context, and repeated errors must raise an alert.' : 'Safe. When security checks break, the safe default is no, the user sees a calm message, and the team hears about it.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, names = ['Ask the service', 'Error handling', 'Decision', 'Log and alert'];
      MLZ.wrap(z.g, `Service: ${ERR[f.e]}  ·  App: ${HOW[f.h]}`, 16, 22, z.W - 32, { s: 12.5, b: true, c: c.ink, lh: 15 });
      const w = 140, gap = 16, x0 = (z.W - (4 * w + 3 * gap)) / 2;
      names.forEach((nm, i) => {
        const r = f.res[i];
        gate(z, x0 + i * (w + gap), 48, w, 116, nm, r ? r[1] : 'Waiting.', r ? r[0] : '');
        if (i < 3) D.arrow(z.g, x0 + i * (w + gap) + w + 1, 106, x0 + (i + 1) * (w + gap) - 1, 106, c.ink2, 1.5, 6);
      });
      if (f.end) {
        MLZ.box(z, 16, 222, z.W - 32, 34, f.end === 'bad' ? 'GET /payslips/88 user=ravi 200 OK (no error recorded)' : f.e === 'none' ? 'access denied user=ravi payslip=88 rule=owner_only' : 'authz_error service=permissions user=ravi payslip=88 action=deny', { mono: true, s: 12, fill: c.surf, r: 8 });
        banner(z, 276, f.end === 'bad' ? 'Failed open: data leaked' : 'Failed closed: safe', f.end !== 'bad');
        face(z, z.W - 26, 198, 13, f.end === 'bad' ? 'sad' : 'happy');
      }
    }
  });
})();

/* =====================================================================================================
   Web 3.3  A WAF adds up an anomaly score for one request (a simplified model of CRS anomaly scoring)
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, banner, tint } = CYP;
  const REQ = {
    chairs: { label: 'Search: garden chairs', line: 'GET /search?q=garden+chairs' },
    obrien: { label: 'Sign up: name O’Brien-Smith', line: "POST /signup  name=O'Brien-Smith" },
    tag: { label: 'Comment: Fish <b>and</b> chips', line: 'POST /comment  text=Fish <b>and</b> chips' }
  };
  /* rule family, the paranoia level where it starts, score, which requests it matches */
  const RULES = [
    ['HTML tag inside a form field', 1, 5, ['tag']],
    ['Quote character in a field', 2, 3, ['obrien']],
    ['Many special characters in one field', 3, 2, ['obrien', 'tag']],
    ['Very long parameter value', 1, 3, []]
  ];
  const LIMIT = 5;
  trace('ehwaf', {
    title: 'Will the WAF let this request through? Watch the anomaly score add up',
    sub: 'A web application firewall checks each request against groups of rules. Each match adds points, and at 5 points the request counts as an attack. This is a simplified model of how the OWASP Core Rule Set scores requests. Choose an ordinary request, a paranoia level and a mode.',
    W: 660, H: 292,
    params: [
      { k: 'req', label: 'Request from a real customer', type: 'select', v: 'obrien', opts: Object.entries(REQ).map(([k, v]) => [k, v.label]) },
      { k: 'pl', label: 'Paranoia level (how strict)', type: 'select', v: '3', opts: [['1', 'Level 1 (default, few false alarms)'], ['2', 'Level 2'], ['3', 'Level 3 (strict)']] },
      { k: 'mode', label: 'WAF mode', type: 'select', v: 'block', opts: [['detect', 'Detection only (log, never block)'], ['block', 'Blocking']] }
    ],
    tips: [
      { t: 'Play O’Brien-Smith at level 3 in blocking mode. Two strict rules match an ordinary name, the score reaches 5, and a real customer is blocked. That is a false positive.', play: true },
      { t: 'Drop to level 1. The strict rules are off, the score stays 0, and the customer signs up.', set: { pl: '1' }, play: true },
      { t: 'Choose the comment with a bold tag in detection only mode. It scores 5 and is logged, but not blocked, which is how teams tune a WAF before switching blocking on.', set: { req: 'tag', pl: '1', mode: 'detect' }, play: true }
    ],
    frames(p) {
      const r = REQ[p.req] ? p.req : 'obrien', pl = +p.pl || 1, mode = p.mode === 'detect' ? 'detect' : 'block';
      const rows = []; let score = 0;
      const fr = [{ r, pl, mode, rows: [], score, say: `A request arrives: <code>${MLZ.esc(REQ[r].line)}</code>. It is from a real customer. The WAF runs the rule groups that are switched on at paranoia level ${pl}.` }];
      RULES.forEach(([name, lvl, pts, hits]) => {
        const on = pl >= lvl, hit = on && hits.includes(r);
        if (hit) score += pts;
        rows.push({ name, on, hit, pts, lvl });
        fr.push({ r, pl, mode, rows: rows.slice(), score, say: !on ? `“${name}” only runs from level ${lvl}, so it is skipped.` : hit ? `“${name}” matches and adds ${pts} points. Score now ${score}.` : `“${name}” runs and does not match.` });
      });
      const over = score >= LIMIT;
      const end = !over ? 'pass' : mode === 'detect' ? 'logged' : 'blocked';
      fr.push({ r, pl, mode, rows: rows.slice(), score, end, say: !over ? `Total ${score}, below ${LIMIT}. The request goes through.` : mode === 'detect' ? `Total ${score}, at or above ${LIMIT}. In detection only mode the WAF logs it and lets it through, so the team can review before blocking anything.` : `Total ${score}, at or above ${LIMIT}. The WAF blocks it with 403. This request was from a real customer, so it is a false positive. Fix: tune with a narrow exclusion for this field, or lower the paranoia level, and test again.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, W = z.W;
      MLZ.box(z, 14, 12, W - 28, 30, REQ[f.r].line, { mono: true, s: 12, fill: c.surf, r: 8 });
      const top = 58, rh = 34;
      f.rows.forEach((row, i) => {
        const y = top + i * rh;
        MLZ.rr(z.g, 14, y, 420, rh - 6, 7, { fill: !row.on ? c.surf : row.hit ? tint(z, 'red', 0.18) : tint(z, 'green', 0.14), stroke: c.line });
        D.text(z.g, row.name, 24, y + 18, { s: 12, b: row.hit, c: row.on ? c.ink : c.ink2 });
        D.text(z.g, !row.on ? `off below L${row.lvl}` : row.hit ? `+${row.pts}` : '0', 424, y + 18, { a: 'right', s: 12, b: true, c: !row.on ? c.ink2 : row.hit ? c.red : c.green });
      });
      /* score bar */
      const bx = 460, by = 62, bw = W - 14 - bx, bh = 22, max = 10;
      D.text(z.g, `Anomaly score: ${f.score}`, bx, by - 8, { s: 12.5, b: true, c: c.ink });
      MLZ.rr(z.g, bx, by, bw, bh, 6, { fill: c.surf, stroke: c.line });
      if (f.score > 0) MLZ.rr(z.g, bx, by, Math.max(10, bw * Math.min(f.score, max) / max), bh, 6, { fill: f.score >= LIMIT ? c.red : c.orange });
      const tx = bx + bw * LIMIT / max;
      D.line(z.g, tx, by - 4, tx, by + bh + 4, c.ink, 2);
      D.text(z.g, `limit ${LIMIT}`, tx, by + bh + 16, { a: 'center', s: 11, c: c.ink2 });
      D.text(z.g, `Level ${f.pl}  ·  ${f.mode === 'detect' ? 'detection only' : 'blocking'}`, bx, by + bh + 40, { s: 12, c: c.ink2 });
      if (f.end) {
        const good = f.end !== 'blocked';
        MLZ.box(z, 14, 202, W - 28, 32, f.end === 'pass' ? 'waf: score=' + f.score + ' action=pass' : f.end === 'logged' ? 'waf: score=' + f.score + ' action=log_only (review)' : 'waf: score=' + f.score + ' action=block status=403 (customer complaint)', { mono: true, s: 12, fill: c.surf, r: 8 });
        banner(z, 252, f.end === 'pass' ? 'Customer served' : f.end === 'logged' ? 'Logged for tuning, not blocked' : 'Real customer blocked: false positive', good);
        face(z, W - 40, 150, 14, good ? 'happy' : 'sad');
      }
    }
  });
})();

/* =====================================================================================================
   Network 1.1  One connection meets the firewall rules: flat network, segmented, or zero trust
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, banner, tint } = CYP;
  const Z = {
    inet: { n: 'Internet', x: 14, y: 40 }, office: { n: 'Office PCs', x: 14, y: 116 }, vendor: { n: 'Vendor laptop', x: 14, y: 192 },
    web: { n: 'Web (DMZ)', x: 196, y: 40 }, app: { n: 'App servers', x: 196, y: 116 }, db: { n: 'Payment DB', x: 196, y: 192 }
  };
  const BW = 128, BH = 46;
  const FLOWS = {
    web_app: { s: 'web', d: 'app', port: 8080, label: 'Web server to app servers (port 8080)', ok: true },
    office_web: { s: 'office', d: 'web', port: 443, label: 'Office PC with missing updates to the website', ok: true, sick: true },
    vendor_db: { s: 'vendor', d: 'db', port: 5432, label: 'Vendor laptop to the payment database', ok: false },
    inet_db: { s: 'inet', d: 'db', port: 5432, label: 'Internet to the payment database', ok: false }
  };
  const RULES = {
    flat: [['any', 'any', 'any', 'allow']],
    seg: [['inet', 'web', 443, 'allow'], ['office', 'web', 443, 'allow'], ['web', 'app', 8080, 'allow'], ['app', 'db', 5432, 'allow'], ['any', 'any', 'any', 'deny']]
  };
  const name = k => k === 'any' ? 'any' : Z[k].n;
  trace('ehseg', {
    title: 'Should this connection be allowed? Follow it through the network rules',
    sub: 'A small shop network has zones. The firewall reads its rules from the top and the first matching rule decides. Pick a connection and a network design.',
    W: 660, H: 330,
    params: [
      { k: 'flow', label: 'Connection', type: 'select', v: 'vendor_db', opts: Object.entries(FLOWS).map(([k, v]) => [k, v.label]) },
      { k: 'net', label: 'Network design', type: 'select', v: 'flat', opts: [['flat', 'Flat network'], ['seg', 'Segmented, default deny'], ['zt', 'Segmented plus zero trust']] }
    ],
    tips: [
      { t: 'Play the vendor laptop on a flat network. Nothing stops it reaching the payment database. Reports on the Target breach of 2013 describe this kind of gap.', play: true },
      { t: 'Switch to segmented with default deny. No rule allows vendor to database, so the last rule refuses it and logs it.', set: { net: 'seg' }, play: true },
      { t: 'Choose the office PC missing updates with zero trust. The zone rule allows it, but the device health check does not.', set: { flow: 'office_web', net: 'zt' }, play: true }
    ],
    frames(p) {
      const F = FLOWS[p.flow] || FLOWS.vendor_db, net = ['flat', 'seg', 'zt'].includes(p.net) ? p.net : 'flat';
      const rules = RULES[net === 'flat' ? 'flat' : 'seg'];
      const fr = [{ F, net, rules, say: `${F.label}. The packet reaches the firewall between zones.` }];
      let hit = -1;
      for (let i = 0; i < rules.length; i++) {
        const [s, d, port, act] = rules[i];
        const m = (s === 'any' || s === F.s) && (d === 'any' || d === F.d) && (port === 'any' || port === F.port);
        fr.push({ F, net, rules, cur: i, m, say: `Rule ${i + 1}: ${name(s)} to ${name(d)} on port ${port}, ${act}. ${m ? 'This matches, so it decides.' : 'No match, read the next rule.'}` });
        if (m) { hit = i; break; }
      }
      let allow = rules[hit][3] === 'allow';
      let end;
      if (!allow) end = 'deny';
      else if (net === 'zt') {
        fr.push({ F, net, rules, cur: hit, m: true, zt: 'id', say: 'Zero trust check 1, identity: the user or service signs in with strong authentication for this one connection. Passed.' });
        if (F.sick) { fr.push({ F, net, rules, cur: hit, m: true, zt: 'sick', say: 'Zero trust check 2, device health: this PC is missing security updates, so the policy engine refuses until it is patched.' }); end = 'zt_deny'; allow = false; }
        else { fr.push({ F, net, rules, cur: hit, m: true, zt: 'ok', say: 'Zero trust check 2, device health: up to date and managed. Allowed, for this session only.' }); end = 'allow'; }
      } else end = 'allow';
      const bad = end === 'allow' && !F.ok;
      fr.push({ F, net, rules, cur: hit, m: true, zt: fr[fr.length - 1].zt, end: bad ? 'bad' : end === 'allow' ? 'ok' : 'stop', allow,
        say: bad ? 'Allowed, but it should never be. On a flat network one stolen vendor password reaches the payment data. Fix: segments with default deny, and zero trust checks.' : end === 'allow' ? 'Allowed, because this connection is part of how the shop works. Logged for the SIEM.' : end === 'zt_deny' ? 'Refused until the device is healthy. The user sees how to fix it. Zero trust checks every connection, not just the network location.' : 'Refused by default deny and logged. A denied connection from vendor to payment systems is also worth an alert.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      Object.entries(Z).forEach(([k, b]) => {
        const role = k === f.F.s ? 'src' : k === f.F.d ? 'dst' : '';
        MLZ.box(z, b.x, b.y, BW, BH, b.n, { fill: role ? tint(z, 'blue', 0.16) : c.surf, stroke: role ? c.accent : c.line, s: 12.5, b: !!role, r: 10 });
      });
      const S = Z[f.F.s], T = Z[f.F.d];
      const sx = S.x + BW, sy = S.y + BH / 2;
      const tx = T.x + (T.x > S.x ? 0 : BW), ty = T.y + BH / 2;
      const col = f.end ? (f.allow ? (f.end === 'bad' ? c.red : c.green) : c.red) : c.ink2;
      if (S.x === T.x) D.arrow(z.g, S.x + BW / 2 + 20, S.y + (T.y > S.y ? BH : 0), T.x + BW / 2 + 20, T.y + (T.y > S.y ? 0 : BH), col, 2.2, 7);
      else D.arrow(z.g, sx + 2, sy, tx - 2, ty, col, 2.2, 7);
      if (f.end && !f.allow) { const mx = (S.x === T.x ? S.x + BW / 2 + 20 : (sx + tx) / 2), my = (S.x === T.x ? (S.y + BH + T.y) / 2 : (sy + ty) / 2); D.circle(z.g, mx, my, 11, { fill: c.red }); D.text(z.g, '✗', mx, my + 1, { a: 'center', bl: 'middle', s: 13, b: true, c: '#fff' }); }
      /* rule table */
      const rx = 350, rw = z.W - rx - 12;
      D.text(z.g, f.net === 'flat' ? 'Firewall rules: flat' : f.net === 'seg' ? 'Firewall rules: segmented' : 'Rules plus zero trust', rx, 30, { s: 12.5, b: true, c: c.ink });
      f.rules.forEach((r, i) => {
        const y = 40 + i * 30, cur = f.cur === i;
        MLZ.rr(z.g, rx, y, rw, 25, 6, { fill: cur ? (f.m ? tint(z, r[3] === 'allow' ? 'green' : 'red', 0.22) : tint(z, 'orange', 0.18)) : c.surf, stroke: cur ? c.ink2 : c.line });
        D.text(z.g, `${i + 1}. ${name(r[0])} → ${name(r[1])} :${r[2]}  ${r[3]}`, rx + 8, y + 16, { s: 11.5, b: cur, mono: true, c: c.ink });
      });
      if (f.zt) {
        const y = 40 + f.rules.length * 30 + 6;
        MLZ.rr(z.g, rx, y, rw, 25, 6, { fill: tint(z, 'green', 0.18), stroke: c.line });
        D.text(z.g, 'Identity: strong sign in ✓', rx + 8, y + 16, { s: 11.5, c: c.ink });
        if (f.zt !== 'id') {
          MLZ.rr(z.g, rx, y + 30, rw, 25, 6, { fill: tint(z, f.zt === 'sick' ? 'red' : 'green', 0.2), stroke: c.line });
          D.text(z.g, f.zt === 'sick' ? 'Device health: missing updates ✗' : 'Device health: up to date ✓', rx + 8, y + 46, { s: 11.5, c: c.ink });
        }
      }
      if (f.end) {
        banner(z, 268, f.end === 'bad' ? 'Allowed, but should not be' : f.end === 'ok' ? 'Allowed: needed for business' : 'Refused and logged', f.end !== 'bad');
      }
    }
  });
})();

/* =====================================================================================================
   Network 1.2  Spotting a regular "check in" pattern in connection times (beaconing)
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, banner, tint } = CYP;
  /* a small seeded random source so the same choices always draw the same picture */
  function rng(seed) { let s = seed >>> 0; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; }
  const KIND = { human: 'A person browsing', beacon: 'A program checking in every 60 s', jitter: 'Checking in every 60 s with random wobble' };
  trace('ehbeacon', {
    title: 'Is this a person or a program calling home? Look at the gaps between connections',
    sub: 'Zeek’s conn.log lists every connection one laptop made to one outside address in 15 minutes. People click at uneven times. Some unwanted programs check in on a timer. Choose the source and the wobble.',
    W: 660, H: 330,
    params: [
      { k: 'kind', label: 'Who made the connections', type: 'select', v: 'jitter', opts: Object.entries(KIND) },
      { k: 'wob', label: 'Random wobble (percent of 60 s)', type: 'range', v: 20, min: 0, max: 60, step: 5 }
    ],
    tips: [
      { t: 'Play the program with 20% wobble. The gaps still cluster tightly around 60 seconds, so the spread score stays low and the host is flagged.', play: true },
      { t: 'Choose a person browsing. Gaps go from a few seconds to several minutes, the spread is large, and nothing is flagged.', set: { kind: 'human' }, play: true },
      { t: 'Push the wobble to 60%. The pattern blurs, which is why real tools combine timing with other clues such as data sizes and rare destinations.', set: { kind: 'jitter', wob: 60 }, play: true }
    ],
    frames(p) {
      const kind = KIND[p.kind] ? p.kind : 'jitter', wob = kind === 'beacon' ? 0 : Math.max(0, Math.min(60, +p.wob || 0));
      const r = rng(kind === 'human' ? 7 : 11 + wob);
      const times = []; let t = 5;
      while (t < 900 && times.length < 40) {
        times.push(t);
        if (kind === 'human') { const burst = r() < 0.55; t += burst ? 2 + r() * 12 : 40 + r() * 220; }
        else t += 60 * (1 + (kind === 'jitter' ? (r() * 2 - 1) * wob / 100 : 0));
      }
      const gaps = times.slice(1).map((x, i) => x - times[i]);
      const mean = gaps.reduce((a, b) => a + b, 0) / gaps.length;
      const sd = Math.sqrt(gaps.reduce((a, b) => a + (b - mean) ** 2, 0) / gaps.length);
      const cv = sd / mean;
      const flag = cv < 0.25 && gaps.length >= 8;
      const base = { kind, wob, times };
      return [
        { ...base, n: 0, say: `${KIND[kind]}. Each dot will be one connection from the laptop to the same outside address, taken from Zeek’s conn.log.` },
        { ...base, n: times.length, say: `${times.length} connections in 15 minutes. Look at the rhythm before doing any maths.` },
        { ...base, n: times.length, gaps, say: `The gaps between connections are drawn below the timeline. Average gap ${mean.toFixed(1)} seconds.` },
        { ...base, n: times.length, gaps, mean, sd, cv, say: `Spread: standard deviation ${sd.toFixed(1)} s, which is ${(cv * 100).toFixed(0)}% of the average. This ratio is called the coefficient of variation. A timer gives a small value, a person gives a large one.` },
        { ...base, n: times.length, gaps, mean, sd, cv, end: flag ? 'flag' : 'ok', say: flag ? 'Flagged as possible beaconing: regular check ins under 25% spread. An analyst now checks the destination, the process on the laptop and the data sizes. Plenty of honest software also checks in on a timer, such as update tools, so this is a lead, not proof.' : 'Not flagged. The timing looks irregular, like a person. Other signals can still raise concern, but timing alone does not.' }
      ];
    },
    paint(z, f) {
      const c = z.col, x0 = 30, x1 = z.W - 24, y = 70, X = t => x0 + (x1 - x0) * t / 900;
      D.text(z.g, 'Connections over 15 minutes', 16, 26, { s: 12.5, b: true, c: c.ink });
      D.line(z.g, x0, y, x1, y, c.line, 1.5);
      [0, 300, 600, 900].forEach(t => { D.line(z.g, X(t), y - 4, X(t), y + 4, c.ink2, 1); D.text(z.g, `${t / 60} min`, X(t), y + 18, { a: 'center', s: 10.5, c: c.ink2 }); });
      f.times.slice(0, f.n).forEach(t => D.circle(z.g, X(t), y - 14, 4.5, { fill: f.end === 'flag' ? c.red : c.accent }));
      if (f.gaps) {
        D.text(z.g, 'Gap between connections (seconds)', 16, 116, { s: 12, b: true, c: c.ink });
        const gx0 = 30, gw = z.W - 54, gy = 230, gh = 90, maxG = Math.max(120, ...f.gaps);
        const bw = Math.min(14, gw / f.gaps.length - 2);
        f.gaps.forEach((g, i) => {
          const h = gh * g / maxG, x = gx0 + i * (gw / f.gaps.length);
          MLZ.rr(z.g, x, gy - h, bw, h, 2, { fill: tint(z, f.end === 'flag' ? 'red' : 'blue', 0.6) });
        });
        D.line(z.g, gx0, gy, gx0 + gw, gy, c.line, 1);
        if (f.mean) {
          const my = gy - gh * f.mean / maxG;
          D.line(z.g, gx0, my, gx0 + gw, my, c.ink, 1.2, [5, 4]);
          D.text(z.g, `average ${f.mean.toFixed(0)} s · spread ${(f.cv * 100).toFixed(0)}%`, gx0 + gw, my - 6, { a: 'right', s: 11, b: true, c: c.ink });
        }
      }
      if (f.end) banner(z, 254, f.end === 'flag' ? 'Regular rhythm: flagged for a look' : 'Irregular rhythm: not flagged', f.end !== 'flag');
    }
  });
})();

/* =====================================================================================================
   Network 2.1  Compare WiFi security settings against five everyday risks
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, banner, tint, party } = CYP;
  const MODES = {
    open: 'Open network, no password',
    owe: 'Enhanced Open (OWE), no password',
    wpa2weak: 'WPA2-Personal, short password',
    wpa2long: 'WPA2-Personal, long random password',
    wpa3: 'WPA3-Personal (SAE)',
    ent: 'WPA3-Enterprise with certificates (EAP-TLS)'
  };
  const RISKS = ['Someone nearby reads your traffic', 'Password guessed later from a recorded join', 'A fake access point with the same name', 'Being knocked off the network on purpose', 'Shared password leaks when someone leaves'];
  /* status and a short reason for each mode and risk */
  const T = {
    open: [['bad', 'Nothing is encrypted over the air.'], ['ask', 'No password, but anyone can join.'], ['bad', 'Anyone can copy the name.'], ['bad', 'Management frames are not protected.'], ['ask', 'No password to leak.']],
    owe: [['ok', 'Each device gets its own encryption.'], ['ask', 'No password, anyone can join.'], ['bad', 'No way to prove the network is real.'], ['ok', 'Protected Management Frames are required.'], ['ask', 'No password to leak.']],
    wpa2weak: [['ask', 'Anyone who knows the password can decrypt others.'], ['bad', 'A short password can be guessed offline.'], ['bad', 'Anyone with the password can copy the network.'], ['bad', 'Frame protection is often off.'], ['bad', 'Everyone shares one password.']],
    wpa2long: [['ask', 'Anyone who knows the password can decrypt others.'], ['ok', 'A long random password resists guessing.'], ['bad', 'Anyone with the password can copy the network.'], ['ask', 'Only safe if frame protection is switched on.'], ['bad', 'Everyone shares one password.']],
    wpa3: [['ok', 'SAE gives each session its own keys.'], ['ok', 'SAE stops offline guessing.'], ['ask', 'Someone with the password could still pretend.'], ['ok', 'Frame protection is required.'], ['ask', 'Still one shared password.']],
    ent: [['ok', 'Each user gets their own keys.'], ['ok', 'Certificates, no shared password.'], ['ok', 'Devices check the server certificate.'], ['ok', 'Frame protection is required.'], ['ok', 'Revoke one person’s certificate.']]
  };
  trace('ehwifi', {
    title: 'How safe is this WiFi? Check one setting against five everyday risks',
    sub: 'Choose how a WiFi network is protected and see which everyday risks it handles. Green is handled, orange is partly handled or not applicable, red is not handled.',
    W: 660, H: 330,
    params: [{ k: 'mode', label: 'WiFi security setting', type: 'select', v: 'wpa2weak', opts: Object.entries(MODES) }],
    tips: [
      { t: 'Play WPA2-Personal with a short password. It is still common, and four of the five risks are not handled.', play: true },
      { t: 'Choose WPA3-Personal. SAE stops offline guessing and frame protection is required, a big step up for homes and small offices.', set: { mode: 'wpa3' }, play: true },
      { t: 'Choose WPA3-Enterprise with certificates. Every risk is handled, which is why organisations use it for staff WiFi.', set: { mode: 'ent' }, play: true }
    ],
    frames(p) {
      const m = MODES[p.mode] ? p.mode : 'wpa2weak', rows = T[m];
      const fr = [{ m, n: 0, say: `The network uses <b>${MODES[m]}</b>. Now check it against each risk in turn.` }];
      rows.forEach((r, i) => fr.push({ m, n: i + 1, say: `${RISKS[i]}: ${r[1]}` }));
      const good = rows.filter(r => r[0] === 'ok').length;
      fr.push({ m, n: 5, end: good, say: good === 5 ? 'All five handled. Pair it with a separate guest network and updated access points.' : good >= 3 ? `${good} of 5 handled. Good for many homes and small offices, especially with a long password and updated firmware.` : `${good ? 'Only ' + good + ' of 5' : 'None of the 5 risks are fully'} handled. Move to WPA3, or at least a long random password with frame protection, and turn off WPS.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, rows = T[f.m];
      D.text(z.g, MODES[f.m], 16, 24, { s: 13, b: true, c: c.ink });
      rows.forEach((r, i) => {
        const y = 38 + i * 40, shown = i < f.n;
        MLZ.rr(z.g, 14, y, z.W - 28, 34, 8, { fill: shown ? tint(z, r[0] === 'ok' ? 'green' : r[0] === 'bad' ? 'red' : 'orange', 0.16) : c.surf, stroke: c.line });
        D.text(z.g, RISKS[i], 26, y + 21, { s: 12.5, b: true, c: c.ink });
        if (shown) {
          D.text(z.g, r[1], 322, y + 21, { s: MLZ.fit(z.g, r[1], z.W - 56 - 322, 11.5), c: c.ink2 });
          const cx = z.W - 34, cy = y + 17, col = r[0] === 'ok' ? c.green : r[0] === 'bad' ? c.red : c.orange;
          D.circle(z.g, cx, cy, 11, { fill: col });
          D.text(z.g, r[0] === 'ok' ? '✓' : r[0] === 'bad' ? '✗' : '?', cx, cy + 1, { a: 'center', bl: 'middle', s: 13, b: true, c: '#fff' });
        }
      });
      if (f.end !== undefined) {
        banner(z, 252, `${f.end} of 5 risks handled`, f.end >= 4 ? true : f.end <= 2 ? false : undefined);
        if (f.end === 5) party(z, 20, 288, z.W - 40, 22, 4);
      }
    }
  });
})();

/* =====================================================================================================
   Network 2.2  Is this email really from shop.example? SPF, DKIM and DMARC step by step
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, banner } = CYP;
  const { gate } = EHZ;
  const MAILS = {
    real: { label: 'Sent by the shop’s own mail service', from: 'billing@shop.example', spf: 'pass', dkim: 'pass', why: 'the shop’s own server' },
    forward: { label: 'The shop’s mail, forwarded by a mailing list', from: 'billing@shop.example', spf: 'fail', dkim: 'pass', why: 'a mailing list server that forwarded it' },
    spoof: { label: 'A stranger’s server using the shop’s name', from: 'billing@shop.example', spf: 'fail', dkim: 'none', why: 'an unknown server' },
    look: { label: 'A look alike domain: shop-example.co', from: 'billing@shop-example.co', spf: 'pass', dkim: 'pass', why: 'a server of the look alike domain', other: true }
  };
  const POL = { none: 'p=none (only report)', quarantine: 'p=quarantine (spam folder)', reject: 'p=reject (refuse)' };
  trace('ehmail', {
    title: 'Is this email really from shop.example? Three checks the receiving server makes',
    sub: 'A customer’s mail server receives a message saying it is from billing@shop.example. Choose where it really came from and the shop’s DMARC policy, then follow the checks. Green means a check passed, red means it failed.',
    W: 660, H: 330,
    params: [
      { k: 'mail', label: 'Where the email really came from', type: 'select', v: 'spoof', opts: Object.entries(MAILS).map(([k, v]) => [k, v.label]) },
      { k: 'pol', label: 'The shop’s DMARC policy', type: 'select', v: 'none', opts: Object.entries(POL) }
    ],
    tips: [
      { t: 'Play the stranger’s server with p=none. SPF and DKIM both fail, but the policy only asks for reports, so the message is still delivered.', play: true },
      { t: 'Switch to p=reject. The same message is now refused before it reaches the customer.', set: { pol: 'reject' }, play: true },
      { t: 'Choose the look alike domain. Every check passes, because it is a different, real domain. DMARC protects your exact name only, so look alike domains need monitoring and user awareness.', set: { mail: 'look', pol: 'reject' }, play: true }
    ],
    frames(p) {
      const M = MAILS[p.mail] || MAILS.spoof, pol = POL[p.pol] ? p.pol : 'none';
      const dom = M.other ? 'shop-example.co' : 'shop.example';
      const res = [];
      const fr = [{ M, pol, res: [], say: `A message arrives with From: <code>${M.from}</code>. It really came from ${M.why}.` }];
      const add = (st, note, say) => { res.push([st, note]); fr.push({ M, pol, res: res.slice(), say }); };
      add(M.spf === 'pass' ? 'ok' : 'bad', M.spf === 'pass' ? 'Server is listed.' : 'Server not listed.', `Check 1, SPF: the receiver looks up the SPF record of the sending domain in DNS, which lists the servers allowed to send for it. ${M.spf === 'pass' ? 'The sending server is on the list.' : M.dkim === 'pass' ? 'The forwarding server is not on the shop’s list, so SPF fails. Forwarding often breaks SPF.' : 'This server is not on the list.'}`);
      add(M.dkim === 'pass' ? 'ok' : 'bad', M.dkim === 'pass' ? `Signed by ${dom}.` : 'No valid signature.', `Check 2, DKIM: ${M.dkim === 'pass' ? `the message carries a digital signature for ${dom}. The receiver fetches the public key from DNS and the signature checks out, so the content was not changed on the way.` : 'there is no valid signature for the shop’s domain, because only the shop holds the private signing key.'}`);
      const aligned = M.dkim === 'pass' || M.spf === 'pass';
      add(aligned ? 'ok' : 'bad', aligned ? 'Pass, aligned with From.' : 'Fail.', `Check 3, DMARC: at least one of SPF or DKIM must pass for the same domain as the visible From address. ${aligned ? `Here ${M.dkim === 'pass' ? 'DKIM' : 'SPF'} passes for ${dom}, so DMARC passes.` : `Neither passes for ${dom}, so DMARC fails, and the receiver applies the domain owner’s policy: ${POL[pol]}.`}`);
      let end;
      if (aligned) end = M.other ? 'look' : 'deliver';
      else end = pol === 'reject' ? 'reject' : pol === 'quarantine' ? 'spam' : 'deliver_bad';
      fr.push({ M, pol, res: res.slice(), end, say: end === 'deliver' ? `Delivered. ${M.spf === 'fail' ? 'DKIM survived the forwarding, which is why signing all mail matters.' : 'Genuine mail passes cleanly.'} A daily DMARC report tells the shop what was seen.` : end === 'look' ? 'Delivered, because this really is mail from shop-example.co, a different domain that someone registered. Defences here are look alike domain monitoring, external sender banners and teaching people to check the address.' : end === 'reject' ? 'Refused. The customer never sees it, and the shop’s DMARC report shows the attempt.' : end === 'spam' ? 'Sent to the spam folder. Better, but some people still open spam. Move to p=reject when reports look clean.' : 'Delivered to the inbox, even though it failed. With p=none the shop only receives reports. That is fine for the first weeks of a rollout, but not as the final setting.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, names = ['SPF', 'DKIM', 'DMARC'];
      MLZ.wrap(z.g, `From: ${f.M.from}  ·  policy ${POL[f.pol]}`, 16, 22, z.W - 32, { s: 12.5, b: true, c: c.ink, lh: 15 });
      const w = 178, gap = 24, x0 = (z.W - (3 * w + 2 * gap)) / 2;
      names.forEach((nm, i) => {
        const r = f.res[i];
        gate(z, x0 + i * (w + gap), 48, w, 116, nm, r ? r[1] : 'Waiting.', r ? r[0] : '');
        if (i < 2) D.arrow(z.g, x0 + i * (w + gap) + w + 1, 106, x0 + (i + 1) * (w + gap) - 1, 106, c.ink2, 1.5, 6);
      });
      if (f.end) {
        const good = f.end === 'deliver' || f.end === 'reject' || f.end === 'spam';
        MLZ.box(z, 16, 222, z.W - 32, 34, `Authentication-Results: spf=${f.M.spf} dkim=${f.M.dkim} dmarc=${f.res[2][0] === 'ok' ? 'pass' : 'fail'} header.from=${f.M.other ? 'shop-example.co' : 'shop.example'}`, { mono: true, s: 11.5, fill: c.surf, r: 8 });
        banner(z, 276, f.end === 'deliver' ? 'Genuine: delivered' : f.end === 'reject' ? 'Forged: refused' : f.end === 'spam' ? 'Forged: spam folder' : f.end === 'look' ? 'Look alike domain: delivered, needs other defences' : 'Forged but delivered: policy is only p=none', f.end === 'look' ? undefined : good);
        face(z, z.W - 26, 198, 13, f.end === 'look' ? 'think' : good ? 'happy' : 'sad');
      }
    }
  });
})();

/* =====================================================================================================
   Identity 1.1  How a password is stored, and what that means if the database ever leaks
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, banner, tint } = CYP;
  /* a pretend hash for the picture only (FNV-1a, 32 bit, repeated). It is NOT a real password hash. */
  function fnv(s) { let h = 0x811c9dc5; for (const ch of s) { h ^= ch.codePointAt(0); h = Math.imul(h, 0x01000193) >>> 0; } return h >>> 0; }
  const hex = (s, n) => { let out = '', x = s; while (out.length < n) { const h = fnv(x).toString(16).padStart(8, '0'); out += h; x = h + s; } return out.slice(0, n); };
  const METHOD = {
    plain: { label: 'Plain text (never do this)', cost: 'none', leak: 'Every password can be read at once.', st: 'bad' },
    fast: { label: 'Fast hash, no salt (SHA-256)', cost: 'tiny', leak: 'Same passwords give the same value, and fast guessing works.', st: 'bad' },
    salted: { label: 'Fast hash with a salt', cost: 'tiny', leak: 'Each password must be guessed separately, but guesses are cheap.', st: 'ask' },
    argon: { label: 'Argon2id with a salt (recommended)', cost: 'slow and memory heavy on purpose', leak: 'Each guess is slow and needs lots of memory, so long passwords stay safe.', st: 'ok' }
  };
  const SALTS = ['q3Vx9a', 'Lm2Pz7'];
  const DOLLAR = String.fromCharCode(36);
  function stored(m, pw, i) {
    if (m === 'plain') return pw;
    if (m === 'fast') return ['sha256', hex('sha' + pw, 24)].join(DOLLAR);
    if (m === 'salted') return ['sha256', SALTS[i], hex('sha' + SALTS[i] + pw, 18)].join(DOLLAR);
    return ['', 'argon2id', 'm=19456,t=2', SALTS[i], hex('a2' + SALTS[i] + pw, 12)].join(DOLLAR);
  }
  trace('ehhash', {
    title: 'Two people, one password: what does the database actually keep?',
    sub: 'Asha and Ravi both chose the same password. Type it, choose how the site stores passwords, and see what would be exposed if the database leaked. The values shown are pretend, made for the picture.',
    W: 660, H: 310,
    params: [
      { k: 'pw', label: 'Password both people chose', type: 'text', v: 'sunshine2024' },
      { k: 'm', label: 'How the site stores passwords', type: 'select', v: 'fast', opts: Object.entries(METHOD).map(([k, v]) => [k, v.label]) }
    ],
    tips: [
      { t: 'Play the fast hash with no salt. Asha and Ravi get identical stored values, so anyone reading the leak sees they share a password.', play: true },
      { t: 'Switch to Argon2id. Each person gets a random salt, so the stored values look unrelated, and each guess costs real time and memory.', set: { m: 'argon' }, play: true },
      { t: 'Try plain text. Nothing protects the passwords at all. Sadly this still happens.', set: { m: 'plain' }, play: true }
    ],
    frames(p) {
      const pw = String(p.pw).slice(0, 24) || 'sunshine2024', m = METHOD[p.m] ? p.m : 'fast', M = METHOD[m];
      const a = stored(m, pw, 0), r = stored(m, pw, 1), same = a === r;
      return [
        { m, pw, say: `Asha signs up with <code>${MLZ.esc(pw)}</code>. The site stores it using: <b>${M.label}</b>.` },
        { m, pw, a, say: m === 'plain' ? 'The database keeps the password exactly as typed.' : m === 'fast' ? 'A fast hash turns it into a fixed length value. Fast is good for checking files, bad for passwords.' : m === 'salted' ? `A random salt, <code>${SALTS[0]}</code>, is added before hashing and stored next to the result.` : 'Argon2id mixes in a random salt and deliberately uses 19 MiB of memory and two passes, the OWASP minimum settings.' },
        { m, pw, a, r, same, say: same ? 'Ravi chose the same password, and gets exactly the same stored value. Matching values reveal shared passwords, and lists of pre computed hashes match them instantly.' : 'Ravi chose the same password, but Ravi’s salt is different, so Ravi’s stored value looks completely different. Nobody can see they share a password.' },
        { m, pw, a, r, same, end: M.st, say: `If the database ever leaks: ${M.leak} Work needed per guess: ${M.cost}.` }
      ];
    },
    paint(z, f) {
      const c = z.col, M = METHOD[f.m];
      D.text(z.g, M.label, 16, 24, { s: 13, b: true, c: c.ink });
      const row = (y, who, val, show) => {
        MLZ.rr(z.g, 14, y, z.W - 28, 46, 8, { fill: c.surf, stroke: c.line });
        D.text(z.g, who, 26, y + 18, { s: 12.5, b: true, c: c.ink });
        D.text(z.g, `password: ${f.pw}`, 26, y + 36, { s: 11.5, c: c.ink2 });
        if (show) {
          const s = MLZ.fit(z.g, val, z.W - 220 - 26, 12, { mono: true });
          D.text(z.g, 'stored:', 200, y + 18, { s: 11, c: c.ink2 });
          D.text(z.g, val, 200, y + 36, { s, mono: true, b: true, c: f.m === 'plain' ? c.red : c.ink });
        }
      };
      row(40, 'Asha', f.a, !!f.a);
      if (f.a) row(98, 'Ravi', f.r, !!f.r);
      if (f.r) {
        const y = 160;
        MLZ.rr(z.g, 14, y, z.W - 28, 36, 8, { fill: tint(z, f.same ? 'red' : 'green', 0.16), stroke: c.line });
        D.text(z.g, f.same ? 'Identical stored values: the leak shows they share a password' : 'Different stored values: shared passwords stay hidden', z.W / 2, y + 22, { a: 'center', s: 12.5, b: true, c: c.ink });
      }
      if (f.end) {
        MLZ.wrap(z.g, `If leaked: ${M.leak}`, 16, 220, z.W - 80, { s: 12, c: c.ink, lh: 16 });
        banner(z, 262, f.end === 'ok' ? 'Stored the recommended way' : f.end === 'ask' ? 'Better, but still too fast' : 'Unsafe storage', f.end === 'ok' ? true : f.end === 'bad' ? false : undefined);
        face(z, z.W - 32, 226, 14, f.end === 'ok' ? 'happy' : f.end === 'bad' ? 'sad' : 'think');
      }
    }
  });
})();

/* =====================================================================================================
   Identity 1.2  Six checks a defender makes on a new Linux server
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, tint, party } = CYP;
  const CHECKS = ['SSH: signing in as root', 'SSH: password sign in', 'Firewall default rule', 'Security updates', 'AppArmor or SELinux', 'Audit logging (auditd)'];
  const PROF = {
    rush: { label: 'Set up in a hurry', rows: [
      ['bad', 'PermitRootLogin yes: anyone can try root directly'],
      ['bad', 'PasswordAuthentication yes: guessable from the internet'],
      ['bad', 'No firewall: every listening service is reachable'],
      ['bad', 'Never updated: known holes stay open'],
      ['bad', 'Turned off to "make things work"'],
      ['bad', 'Not installed: nothing records changes']] },
    ssh: { label: 'Only SSH tightened', rows: [
      ['ok', 'PermitRootLogin no: sign in as a user, then sudo'],
      ['ok', 'PasswordAuthentication no: SSH keys only'],
      ['bad', 'No firewall: every listening service is reachable'],
      ['bad', 'Never updated: known holes stay open'],
      ['warn', 'Running, but some services left unconfined'],
      ['bad', 'Not installed: nothing records changes']] },
    patch: { label: 'SSH, firewall and updates', rows: [
      ['ok', 'PermitRootLogin no: sign in as a user, then sudo'],
      ['ok', 'PasswordAuthentication no: SSH keys only'],
      ['ok', 'Default deny inbound, allow only 22 and 443'],
      ['ok', 'Automatic security updates turned on'],
      ['warn', 'Running, but some services left unconfined'],
      ['bad', 'Not installed: nothing records changes']] },
    cis: { label: 'Full CIS Level 1 baseline', rows: [
      ['ok', 'PermitRootLogin no: sign in as a user, then sudo'],
      ['ok', 'PasswordAuthentication no: SSH keys only'],
      ['ok', 'Default deny inbound, allow only 22 and 443'],
      ['ok', 'Automatic security updates turned on'],
      ['ok', 'Enforcing for every network facing service'],
      ['ok', 'Rules watch logins, sudo and key files']] }
  };
  trace('ehlinux', {
    title: 'Six checks a defender makes on a new Linux server',
    sub: 'Choose how a web server was set up and follow the checks one by one, the same way a hardening review or a tool such as Lynis does. Green is done well, orange is partly done, red is missing.',
    W: 660, H: 330,
    params: [{ k: 'prof', label: 'How the server was set up', type: 'select', v: 'rush', opts: Object.entries(PROF).map(([k, v]) => [k, v.label]) }],
    tips: [
      { t: 'Play the server set up in a hurry. Every check fails. Servers like this are found and attacked by automated scanners within hours of going online.', play: true },
      { t: 'Choose "Only SSH tightened". Two checks pass, but unpatched services and the open firewall still leave doors open.', set: { prof: 'ssh' }, play: true },
      { t: 'Choose the full CIS Level 1 baseline. Every check passes, and the audit rules mean the team can see what changes later.', set: { prof: 'cis' }, play: true }
    ],
    frames(p) {
      const k = PROF[p.prof] ? p.prof : 'rush', P = PROF[k];
      const fr = [{ k, n: 0, say: `The server was <b>${P.label.toLowerCase()}</b>. Check each setting in turn.` }];
      P.rows.forEach((r, i) => fr.push({ k, n: i + 1, say: `${CHECKS[i]}: ${r[1]}.` }));
      const good = P.rows.filter(r => r[0] === 'ok').length;
      fr.push({ k, n: 6, end: good, say: good === 6 ? 'All six done. Keep it that way with a configuration tool, regular Lynis or OpenSCAP scans, and alerts on changes.' : good >= 4 ? `${good} of 6 done. A good start. Add mandatory access control and audit logging so a break in is contained and seen.` : `${good ? 'Only ' + good + ' of 6' : 'None of the 6'} done. Fix SSH, turn on the firewall and updates first, because those are what internet scanners look for.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, rows = PROF[f.k].rows;
      D.text(z.g, PROF[f.k].label, 16, 24, { s: 13, b: true, c: c.ink });
      rows.forEach((r, i) => {
        const y = 36 + i * 36, shown = i < f.n;
        const col = r[0] === 'ok' ? 'green' : r[0] === 'bad' ? 'red' : 'orange';
        MLZ.rr(z.g, 14, y, z.W - 28, 31, 8, { fill: shown ? tint(z, col, 0.16) : c.surf, stroke: c.line });
        D.text(z.g, CHECKS[i], 26, y + 20, { s: 12.5, b: true, c: c.ink });
        if (shown) {
          D.text(z.g, r[1], 220, y + 20, { s: MLZ.fit(z.g, r[1], z.W - 56 - 220, 11.5), c: c.ink2 });
          const cx = z.W - 32, cy = y + 15.5;
          D.circle(z.g, cx, cy, 10, { fill: c[col] });
          D.text(z.g, r[0] === 'ok' ? '✓' : r[0] === 'bad' ? '✗' : '?', cx, cy + 1, { a: 'center', bl: 'middle', s: 12, b: true, c: '#fff' });
        }
      });
      if (f.end !== undefined) {
        banner(z, 262, `${f.end} of 6 checks done`, f.end === 6 ? true : f.end <= 2 ? false : undefined);
        if (f.end === 6) party(z, 20, 298, z.W - 40, 22, 5);
      }
    }
  });
})();

/* =====================================================================================================
   Identity 1.3  A harmful attachment reaches a Windows laptop: which layer stops it?
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, banner, party } = CYP;
  const { gate } = EHZ;
  const LAYERS = [
    ['Mark of the Web', 'Office blocks macros in files from the internet.', 'Macro block was turned off by policy.'],
    ['ASR rules', 'Office is not allowed to start other programs.', 'Rules not turned on.'],
    ['App control', 'Only approved programs may run.', 'Any program may run.'],
    ['Standard user', 'No admin rights, so the system cannot be changed.', 'User is a local admin.'],
    ['Defender and EDR', 'Known bad files and odd behaviour are caught.', 'Out of date or switched off.']
  ];
  const PROF = {
    none: { label: 'Old laptop, nothing configured', on: [0, 0, 0, 0, 0] },
    dflt: { label: 'Windows 11 and Office defaults', on: [1, 0, 0, 0, 1] },
    base: { label: 'Microsoft security baseline and ASR', on: [1, 1, 0, 1, 1] },
    full: { label: 'Baseline, ASR and app control', on: [1, 1, 1, 1, 1] }
  };
  trace('ehwin', {
    title: 'A harmful attachment reaches a Windows laptop: which layer stops it?',
    sub: 'Choose how the laptop is set up and follow the attachment through five layers of defence. Green means the layer is on and would stop it, red means it is missing. More green layers means one mistake is not enough to cause harm.',
    W: 660, H: 330,
    params: [{ k: 'prof', label: 'How the laptop is set up', type: 'select', v: 'none', opts: Object.entries(PROF).map(([k, v]) => [k, v.label]) }],
    tips: [
      { t: 'Play the old laptop. No layer is on, so one click on the attachment is enough. Many ransomware attacks begin exactly this way.', play: true },
      { t: 'Choose the Windows 11 and Office defaults. Two layers are on by default today, which is a big improvement over a few years ago.', set: { prof: 'dflt' }, play: true },
      { t: 'Choose the baseline with app control. All five layers are on, so even if one fails, four more stand behind it.', set: { prof: 'full' }, play: true }
    ],
    frames(p) {
      const k = PROF[p.prof] ? p.prof : 'none', on = PROF[k].on;
      const fr = [{ k, n: 0, say: `An email arrives on a laptop set up as <b>${PROF[k].label.toLowerCase()}</b>. Its attachment is a document with a harmful macro. Follow it through each layer.` }];
      LAYERS.forEach((L, i) => fr.push({ k, n: i + 1, say: `<b>${L[0]}</b>: ${on[i] ? L[1] + ' This layer would stop it.' : L[2] + ' The attachment passes this layer.'}` }));
      const cnt = on.reduce((a, b) => a + b, 0), first = on.indexOf(1);
      fr.push({ k, n: 5, end: cnt, say: cnt === 0 ? 'No layer stopped it. The macro runs with admin rights, and the laptop is lost. Every layer here is free and built into Windows.' : `Stopped first by <b>${LAYERS[first][0]}</b>, with ${cnt - 1} more layer${cnt - 1 === 1 ? '' : 's'} behind it as backup. ${cnt === 5 ? 'This is defence in depth.' : 'Add the missing layers so one failure is never enough.'}` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, on = PROF[f.k].on;
      D.text(z.g, PROF[f.k].label, 16, 24, { s: 13, b: true, c: c.ink });
      const w = 112, gap = 12, x0 = (z.W - (5 * w + 4 * gap)) / 2;
      LAYERS.forEach((L, i) => {
        const shown = i < f.n, st = shown ? (on[i] ? 'ok' : 'bad') : '';
        gate(z, x0 + i * (w + gap), 44, w, 140, L[0], shown ? (on[i] ? L[1] : L[2]) : 'Not checked yet.', st);
        if (i < 4) D.arrow(z.g, x0 + i * (w + gap) + w + 1, 114, x0 + (i + 1) * (w + gap) - 1, 114, c.ink2, 1.5, 5);
      });
      if (f.end !== undefined) {
        const good = f.end >= 4, bad = f.end === 0;
        banner(z, 262, bad ? 'Nothing stopped it' : `Stopped, with ${f.end} of 5 layers on`, good ? true : bad ? false : undefined);
        face(z, z.W - 32, 236, 14, good ? 'happy' : bad ? 'sad' : 'think');
        if (f.end === 5) party(z, 20, 298, z.W - 40, 22, 6);
      }
    }
  });
})();

/* =====================================================================================================
   Identity 2.1  The tier model: which admin account may sign in where?
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, banner, tint } = CYP;
  const TIERS = [
    ['Tier 0: identity', 'Domain controllers, Entra Connect, PKI', 'purple'],
    ['Tier 1: servers', 'Application, database and file servers', 'blue'],
    ['Tier 2: user devices', 'Laptops, desktops, printers', 'green']
  ];
  const WHO = { t0: ['Domain admin (Tier 0 account)', 0], t1: ['Server admin (Tier 1 account)', 1], t2: ['Helpdesk (Tier 2 account)', 2] };
  const WHERE = { dc: ['A domain controller', 0], app: ['An application server', 1], pc: ['A user’s laptop', 2] };
  trace('ehtier', {
    title: 'The tier model: which admin account may sign in where?',
    sub: 'Choose an admin account and the computer it signs in to. The rule is simple: an account only signs in to computers of its own tier. Signing in lower leaves powerful credentials on a less protected machine.',
    W: 660, H: 320,
    params: [
      { k: 'who', label: 'Admin account', type: 'select', v: 't0', opts: Object.entries(WHO).map(([k, v]) => [k, v[0]]) },
      { k: 'where', label: 'Signs in to', type: 'select', v: 'pc', opts: Object.entries(WHERE).map(([k, v]) => [k, v[0]]) }
    ],
    tips: [
      { t: 'Play a domain admin signing in to a user’s laptop. This is the classic mistake: if that laptop is ever compromised, the whole domain is at risk.', play: true },
      { t: 'Change the computer to a domain controller. Same tier, so this is allowed, ideally from a privileged access workstation.', set: { where: 'dc' }, play: true },
      { t: 'Choose the helpdesk account on an application server. A lower tier account has no rights on a higher tier, so the sign in is refused.', set: { who: 't2', where: 'app' }, play: true }
    ],
    frames(p) {
      const w = WHO[p.who] ? p.who : 't0', h = WHERE[p.where] ? p.where : 'pc';
      const a = WHO[w][1], b = WHERE[h][1];
      const st = a === b ? 'ok' : a < b ? 'bad' : 'deny';
      const fr = [
        { w, h, n: 1, say: 'Every computer and account in Active Directory belongs to a tier. Tier 0 controls identity itself, so it is the most protected.' },
        { w, h, n: 2, say: `The account is a <b>${WHO[w][0].toLowerCase()}</b>.` },
        { w, h, n: 3, say: `It signs in to <b>${WHERE[h][0].toLowerCase()}</b>, which is in ${TIERS[b][0].split(':')[0]}.` }
      ];
      fr.push({ w, h, n: 3, st, say: st === 'ok' ? 'Same tier: allowed. Credentials stay on machines that are protected as well as the account itself.' : st === 'bad' ? `A Tier ${a} account on a Tier ${b} machine: blocked by policy. Its credentials would be left on a less protected computer, so anyone who controls that computer could reach Tier ${a}.` : `A Tier ${a} account has no admin rights on Tier ${b}, so the sign in is refused. Ask a Tier ${b} admin instead.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, a = WHO[f.w][1], b = WHERE[f.h][1];
      TIERS.forEach((T, i) => {
        const y = 14 + i * 66;
        MLZ.rr(z.g, 14, y, z.W - 28, 58, 10, { fill: tint(z, T[2], 0.12), stroke: c.line });
        D.text(z.g, T[0], 26, y + 24, { s: 13, b: true, c: c.ink });
        D.text(z.g, T[1], 26, y + 44, { s: 11.5, c: c.ink2 });
      });
      const ax = 410, hx = 560;
      if (f.n >= 2) {
        const y = 14 + a * 66 + 29;
        D.circle(z.g, ax, y, 16, { fill: { purple: '#7c3aed', blue: '#2563eb', green: '#16a34a' }[TIERS[a][2]] });
        D.text(z.g, 'admin', ax, y + 30, { a: 'center', s: 11, b: true, c: c.ink });
      }
      if (f.n >= 3) {
        const y = 14 + b * 66 + 12;
        MLZ.rr(z.g, hx - 30, y, 60, 34, 6, { fill: c.surf, stroke: c.ink2 });
        D.text(z.g, ['DC', 'server', 'laptop'][b], hx, y + 22, { a: 'center', s: 11.5, b: true, c: c.ink });
        const y1 = 14 + a * 66 + 29, y2 = y + 17;
        D.arrow(z.g, ax + 18, y1, hx - 32, y2, f.st === 'bad' ? c.red : f.st === 'deny' ? c.orange : c.ink2, 2, 7);
      }
      if (f.st) {
        const ok = f.st === 'ok';
        banner(z, 228, ok ? 'Allowed: same tier' : f.st === 'bad' ? 'Blocked: never sign in to a lower tier' : 'Refused: no rights on a higher tier', ok ? true : f.st === 'bad' ? false : undefined);
        face(z, z.W - 32, 282, 14, ok ? 'happy' : f.st === 'bad' ? 'sad' : 'think');
      }
    }
  });
})();

/* =====================================================================================================
   Identity 2.2  What the endpoint sensor sees: a process tree, event by event
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, banner, tint } = CYP;
  const SC = {
    normal: { label: 'Someone opens a report in Word', nodes: [
      ['explorer.exe', 'the desktop', 'ok', 'Explorer is the Windows desktop. Every program a person starts by double clicking has it as its parent.'],
      ['WINWORD.EXE', 'Sysmon 1: process start', 'ok', 'Word starts to open report.docx. Sysmon event 1 records the program, its command line, its hash and its parent.'],
      ['report.docx saved', 'Sysmon 11: file created', 'ok', 'Word saves the document. Sysmon event 11 records the file. Nothing unusual: Word writing documents is normal.']],
      end: 'ok', verdict: 'Normal activity. Nothing to do.' },
    bad: { label: 'An emailed document starts a script', nodes: [
      ['OUTLOOK.EXE', 'email client', 'ok', 'Outlook is running. The person opens an attachment called invoice.docm from an unknown sender.'],
      ['WINWORD.EXE', 'Sysmon 1: parent Outlook', 'ask', 'Word starts with Outlook as its parent, so the file came from email. On its own this is common.'],
      ['powershell.exe', 'Sysmon 1: parent Word', 'bad', 'Word starts PowerShell with a hidden window. Office starting a script engine is rare in normal work and a classic warning sign.'],
      ['connection to new domain', 'Sysmon 3 and 22', 'bad', 'PowerShell looks up a domain first seen today (event 22) and connects to it (event 3). Together with the parent chain, this is enough to act.']],
      end: 'bad', verdict: 'Word should never start PowerShell here. Isolate the laptop and investigate.' },
    admin: { label: 'IT runs a signed script from Intune', nodes: [
      ['services.exe', 'Windows service manager', 'ok', 'The Windows service manager starts background services.'],
      ['IntuneManagementExtension', 'Sysmon 1: signed by Microsoft', 'ok', 'The Intune agent, signed by Microsoft, receives a job from the IT team.'],
      ['powershell.exe', 'Sysmon 1: signed script', 'ask', 'It starts PowerShell to run a script signed by the company’s own certificate. PowerShell alone is not bad: context decides.'],
      ['settings file updated', 'Sysmon 11: expected path', 'ok', 'The script updates a config file in the expected folder, matching a change ticket.']],
      end: 'ok', verdict: 'Expected admin activity. Add it to the known good list so it does not alert again.' }
  };
  const RESP = { alert: 'Alert the SOC only', isolate: 'Alert and isolate the device automatically' };
  trace('ehedr', {
    title: 'What the endpoint sensor sees: a process tree, event by event',
    sub: 'Endpoint tools such as Sysmon and EDR record which program started which, with files and network connections. Choose a situation and follow the tree. Green looks normal, orange needs context, red is suspicious.',
    W: 660, H: 330,
    params: [
      { k: 'sc', label: 'What happens on the laptop', type: 'select', v: 'bad', opts: Object.entries(SC).map(([k, v]) => [k, v.label]) },
      { k: 'resp', label: 'Response setting', type: 'select', v: 'alert', opts: Object.entries(RESP) }
    ],
    tips: [
      { t: 'Play the emailed document. Each event alone could be innocent, but the chain Outlook, Word, PowerShell, new domain is what EDR tools look for.', play: true },
      { t: 'Switch the response to automatic isolation. The laptop is cut off from the network within seconds, while the SOC can still reach it through the EDR agent.', set: { resp: 'isolate' }, play: true },
      { t: 'Choose the IT script. PowerShell appears again, but the parent, the signature and the change ticket make it normal. Context is everything.', set: { sc: 'admin' }, play: true }
    ],
    frames(p) {
      const k = SC[p.sc] ? p.sc : 'bad', resp = RESP[p.resp] ? p.resp : 'alert', S = SC[k];
      const fr = [{ k, resp, n: 0, say: `Situation: <b>${S.label.toLowerCase()}</b>. The sensor on the laptop records each step.` }];
      S.nodes.forEach((nd, i) => fr.push({ k, resp, n: i + 1, say: nd[3] }));
      const act = S.end === 'bad' ? (resp === 'isolate' ? ' The device is isolated automatically, so nothing can spread while an analyst looks.' : ' An alert goes to the SOC. Until someone acts, the laptop stays on the network.') : '';
      fr.push({ k, resp, n: S.nodes.length, end: S.end, say: S.verdict + act });
      return fr;
    },
    paint(z, f) {
      const c = z.col, S = SC[f.k];
      D.text(z.g, S.label, 16, 24, { s: 13, b: true, c: c.ink });
      const bw = 212, bh = 38;
      S.nodes.forEach((nd, i) => {
        if (i >= f.n) return;
        const x = 16 + i * 104, y = 38 + i * 50;
        if (i > 0) {
          const px = 16 + (i - 1) * 104, py = 38 + (i - 1) * 50;
          D.line(z.g, px + 20, py + bh, px + 20, y + bh / 2, c.ink2, 1.5);
          D.arrow(z.g, px + 20, y + bh / 2, x - 2, y + bh / 2, c.ink2, 1.5, 5);
        }
        const col = nd[2] === 'ok' ? 'green' : nd[2] === 'bad' ? 'red' : 'orange';
        MLZ.rr(z.g, x, y, bw, bh, 8, { fill: tint(z, col, 0.18), stroke: c[col] });
        D.text(z.g, nd[0], x + 10, y + 16, { s: MLZ.fit(z.g, nd[0], bw - 20, 12, { b: true, mono: true }), b: true, mono: true, c: c.ink });
        D.text(z.g, nd[1], x + 10, y + 31, { s: 10.5, c: c.ink2 });
      });
      if (f.end) {
        const ok = f.end === 'ok', iso = !ok && f.resp === 'isolate';
        banner(z, 290, ok ? 'Looks normal' : iso ? 'Suspicious: device isolated' : 'Suspicious: alert sent to the SOC', ok ? true : iso ? undefined : false);
        face(z, z.W - 40, 52, 16, ok ? 'happy' : iso ? 'think' : 'sad');
      }
    }
  });
})();

/* =====================================================================================================
   Identity 2.3  A file arrives: which check recognises it?
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, banner, tint } = CYP;
  const { gate } = EHZ;
  const CHECKS = ['Hash lookup', 'File type', 'YARA rules', 'Sandbox'];
  const S = {
    known: { label: 'A known harmful file, seen before', name: 'invoice.pdf.exe', res: [
      ['ok', 'Hash is on the known bad list.', 'Its SHA-256 hash matches a file already reported by many security vendors. Caught at once, no further checks needed.']] , end: 'caught' },
    variant: { label: 'A new copy with small changes', name: 'invoice_0412.doc', res: [
      ['ask', 'Hash never seen before.', 'Changing even one byte gives a new hash, so the lookup finds nothing.'],
      ['ask', 'Really a Word file, as named.', 'The first bytes match the name, so the type check is happy.'],
      ['ok', 'Matches a family rule.', 'A YARA rule written for this malware family matches text and code patterns that all copies share. Caught.']], end: 'caught' },
    novel: { label: 'Brand new, unlike anything seen', name: 'setup_helper.exe', res: [
      ['ask', 'Hash never seen before.', 'A brand new file has no history.'],
      ['ask', 'An ordinary program file.', 'It is a normal Windows program, which is allowed by this check.'],
      ['ask', 'No rule matches.', 'No existing rule describes it.'],
      ['ok', 'Odd behaviour seen.', 'In the sandbox it encrypts test files and deletes backups. Its behaviour gives it away. Caught.']], end: 'caught' },
    evasive: { label: 'A file that hides in the sandbox', name: 'report_viewer.exe', res: [
      ['ask', 'Hash never seen before.', 'No history.'],
      ['ask', 'An ordinary program file.', 'Allowed by this check.'],
      ['ask', 'No rule matches.', 'No rule describes it.'],
      ['bad', 'Stayed quiet, marked clean.', 'It noticed the sandbox and did nothing harmful, so it was marked clean. Checks before delivery missed it.']], end: 'missed' },
    clean: { label: 'A normal, safe document', name: 'team_photo.png', res: [
      ['ok', 'Not on any bad list.', 'No list marks this hash as bad, and the sender is known.'],
      ['ok', 'Really a PNG image.', 'The first bytes match the PNG signature.'],
      ['ok', 'No rule matches.', 'No malware rule matches, as expected.'],
      ['ok', 'Behaves normally.', 'It opens as a picture and does nothing else.']], end: 'clean' }
  };
  trace('ehmal', {
    title: 'A file arrives: which check recognises it?',
    sub: 'Files from email or downloads pass several checks before delivery. Choose a file and follow it. Green means the check did its job, orange means it could not tell, red means it let a harmful file through.',
    W: 660, H: 330,
    params: [{ k: 's', label: 'The file that arrives', type: 'select', v: 'variant', opts: Object.entries(S).map(([k, v]) => [k, v.label]) }],
    tips: [
      { t: 'Play the new copy with small changes. The hash lookup misses it, but a YARA rule for the whole family catches it.', play: true },
      { t: 'Choose the brand new file. Only the sandbox, which watches behaviour, can catch something nobody has seen before.', set: { s: 'novel' }, play: true },
      { t: 'Choose the file that hides in the sandbox. Every check before delivery misses it, which is why EDR, app control and backups must stand behind them.', set: { s: 'evasive' }, play: true }
    ],
    frames(p) {
      const k = S[p.s] ? p.s : 'variant', F = S[k];
      const fr = [{ k, n: 0, say: `The file <code>${F.name}</code> arrives: <b>${F.label.toLowerCase()}</b>.` }];
      F.res.forEach((r, i) => fr.push({ k, n: i + 1, say: `<b>${CHECKS[i]}</b>: ${r[2]}` }));
      fr.push({ k, n: F.res.length, end: F.end, say: F.end === 'caught' ? `Blocked before it reached anyone. ${F.res.length < 4 ? 'Later checks were not needed.' : ''}` : F.end === 'clean' ? 'All checks agree it is safe, so it is delivered.' : 'Delivered, and harmful. Endpoint protection, app control, standard user rights and good backups are the next layers.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, F = S[f.k];
      D.text(z.g, F.label, 16, 24, { s: 13, b: true, c: c.ink });
      const w = 132, gap = 24, x0 = (z.W - (4 * w + 3 * gap)) / 2, y0 = 74;
      D.line(z.g, 16, y0 - 7, z.W - 16, y0 - 7, c.line, 2, [6, 5]);
      CHECKS.forEach((nm, i) => {
        const r = F.res[i], shown = i < f.n;
        const note = shown && r ? r[1] : (f.end && !r ? 'Not needed.' : 'Waiting.');
        gate(z, x0 + i * (w + gap), y0, w, 120, nm, note, shown && r ? r[0] : '');
      });
      /* the file: a small page with a folded corner, sitting where it stopped */
      const at = Math.min(f.n, F.res.length), stopped = f.end === 'caught';
      const fx = at === 0 ? x0 - 2 : x0 + (at - 1) * (w + gap) + (stopped ? w / 2 - 12 : w + gap / 2 - 12);
      const fy = 36, col = f.end === 'missed' ? c.red : f.end === 'caught' ? c.orange : c.ink2;
      if (!(f.end === 'clean' || f.end === 'missed')) {
        D.line(z.g, fx, fy, fx + 16, fy, col, 1.5); D.line(z.g, fx + 16, fy, fx + 24, fy + 8, col, 1.5);
        D.line(z.g, fx + 24, fy + 8, fx + 24, fy + 30, col, 1.5); D.line(z.g, fx + 24, fy + 30, fx, fy + 30, col, 1.5);
        D.line(z.g, fx, fy + 30, fx, fy, col, 1.5);
      }
      if (f.end) {
        const good = f.end !== 'missed';
        banner(z, 256, f.end === 'caught' ? `Blocked by: ${CHECKS[F.res.length - 1]}` : f.end === 'clean' ? 'Delivered: safe file' : 'Delivered: harmful file missed', good);
        face(z, z.W - 32, 302, 13, good ? 'happy' : 'sad');
      }
    }
  });
})();

/* =====================================================================================================
   SOC 1.1  Tuning a SIEM rule: failed sign ins followed by a success
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, banner, tint } = CYP;
  /* [address, failures, then success, real attack, what really happened] , all made up, documentation addresses */
  const ROWS = [
    ['203.0.113.7', 9, true, true, 'a password guessing run that finally worked'],
    ['198.51.100.20', 3, true, false, 'Asha forgot a new password, then got it right'],
    ['192.0.2.44', 5, true, true, 'a slow guessing run that found a weak password'],
    ['198.51.100.31', 2, true, false, 'Ravi had caps lock on'],
    ['203.0.113.9', 14, false, true, 'a guessing run that never succeeded'],
    ['198.51.100.50', 6, true, false, 'a shared front desk computer with many users'],
    ['192.0.2.80', 1, true, false, 'one typo'],
    ['203.0.113.99', 4, true, true, 'a stolen password list, tried a few times']
  ];
  const judge = (r, n) => {
    const alert = r[2] && r[1] >= n;
    return alert ? (r[3] ? 'tp' : 'fp') : (r[3] && r[2] ? 'fn' : 'tn');
  };
  trace('ehsiem', {
    title: 'Tuning a SIEM rule: failed sign ins followed by a success',
    sub: 'The rule raises an alert when one address fails to sign in at least N times and then succeeds. Move N and see the trade off. Green means the rule did the right thing, orange is a false alarm, red is a missed attack.',
    W: 660, H: 330,
    params: [{ k: 'n', label: 'Alert after this many failures (N)', type: 'range', v: 5, min: 1, max: 10, step: 1 }],
    tips: [
      { t: 'Play with N = 5. Two attacks are caught, one false alarm appears, and one attack with only 4 tries is missed.', play: true },
      { t: 'Lower N to 3. Every attack that succeeded is caught, at the cost of two false alarms for analysts to check.', set: { n: 3 }, play: true },
      { t: 'Raise N to 8. Analysts see almost nothing, but two successful attacks slip past. Quiet is not the same as safe.', set: { n: 8 }, play: true }
    ],
    frames(p) {
      const n = Math.max(1, Math.min(10, Math.round(+p.n || 5)));
      const fr = [{ n, i: 0, say: `The rule: alert when one address fails at least <b>${n}</b> times and then signs in successfully. Eight addresses were seen in the last hour.` }];
      ROWS.forEach((r, i) => {
        const j = judge(r, n);
        const what = j === 'tp' ? 'Alert, and it was a real attack. Good catch.' : j === 'fp' ? 'Alert, but it was harmless. A false alarm that costs analyst time.' : j === 'fn' ? 'No alert, but it was a real attack that succeeded. Missed.' : r[3] ? 'No alert. It was an attack, but it never succeeded, and other rules watch for that.' : 'No alert, and none was needed.';
        fr.push({ n, i: i + 1, say: `<code>${r[0]}</code>: ${r[1]} failure${r[1] === 1 ? '' : 's'}${r[2] ? ', then a success' : ', no success'}. Really ${r[4]}. ${what}` });
      });
      const c = { tp: 0, fp: 0, fn: 0, tn: 0 };
      ROWS.forEach(r => c[judge(r, n)]++);
      fr.push({ n, i: 8, c, say: `With N = ${n}: ${c.tp} attack${c.tp === 1 ? '' : 's'} caught, ${c.fp} false alarm${c.fp === 1 ? '' : 's'}, ${c.fn} missed. ${c.fn ? 'Lower N, or add other signals such as new country or MFA failure, to catch the missed ones.' : c.fp > 2 ? 'Nothing missed, but many false alarms. Add context, such as known office addresses, to cut them.' : 'A good balance for this data.'}` });
      return fr;
    },
    paint(z, f) {
      const g = z.g, c = z.col, x0 = 130, unit = (z.W - x0 - 250) / 14, lx = z.W - 236;
      ROWS.forEach((r, i) => {
        const y = 22 + i * 27;
        D.text(g, r[0], 16, y + 14, { s: 11.5, mono: true, c: c.ink });
        const j = i < f.i ? judge(r, f.n) : '';
        const col = j === 'tp' || j === 'tn' ? 'green' : j === 'fp' ? 'orange' : j === 'fn' ? 'red' : '';
        MLZ.rr(g, x0, y + 3, Math.max(4, r[1] * unit), 16, 4, { fill: col ? tint(z, col, 0.45) : c.surf, stroke: c.line });
        D.text(g, `${r[1]} fail${r[1] === 1 ? '' : 's'}${r[2] ? ', then success' : ''}`, lx, y + 15, { s: 11, c: c.ink2 });
        if (j) D.text(g, { tp: 'caught', fp: 'false alarm', fn: 'MISSED', tn: 'no alert' }[j], z.W - 16, y + 15, { a: 'right', s: 11.5, b: true, c: col === 'green' ? c.green : col === 'orange' ? c.orange : c.red });
      });
      const tx = x0 + f.n * unit;
      D.line(g, tx, 16, tx, 240, c.cv || c.ink, 2, [5, 4]);
      D.text(g, `N = ${f.n}`, tx + 4, 252, { s: 11.5, b: true, c: c.ink });
      if (f.c) {
        banner(z, 262, `${f.c.tp} caught, ${f.c.fp} false alarm${f.c.fp === 1 ? '' : 's'}, ${f.c.fn} missed`, f.c.fn === 0 && f.c.fp <= 2 ? true : f.c.fn > 0 ? false : undefined);
        face(z, z.W - 32, 304, 13, f.c.fn === 0 && f.c.fp <= 2 ? 'happy' : f.c.fn > 0 ? 'sad' : 'think');
      }
    }
  });
})();

/* =====================================================================================================
   SOC 1.2  The Pyramid of Pain: what your rule matches decides how long it keeps working
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, banner, tint, party } = CYP;
  /* bottom to top: indicator, how easy for an attacker to change it, the change */
  const LV = [
    ['Hash values', 'trivial', 'Rebuilds the file, so every hash changes'],
    ['IP addresses', 'easy', 'Moves to a new server address'],
    ['Domain names', 'simple', 'Registers a new domain name'],
    ['Host and network artefacts', 'annoying', 'Renames files, keys and web paths'],
    ['Tools', 'challenging', 'Switches to a different tool'],
    ['Behaviour (TTPs)', 'tough', 'Would have to change how the attack works']
  ];
  const COL = ['green', 'green', 'blue', 'blue', 'orange', 'red'];
  trace('ehpyr', {
    title: 'The Pyramid of Pain: what your rule matches decides how long it keeps working',
    sub: 'David Bianco’s Pyramid of Pain ranks indicators by how much it hurts an attacker when defenders detect them. Choose what your rule matches, then watch the attacker make five changes. Higher layers survive more of them.',
    W: 660, H: 320,
    params: [{ k: 'lv', label: 'Your rule matches on', type: 'select', v: '0', opts: LV.map((l, i) => [String(i), l[0]]) }],
    tips: [
      { t: 'Play a hash based rule. The attacker rebuilds the file once and the rule never fires again.', play: true },
      { t: 'Choose domain names. The rule survives two changes but fails when a new domain is registered, which costs only a few dollars.', set: { lv: '2' }, play: true },
      { t: 'Choose behaviour. The rule describes how the attack works, such as Office starting a script engine, so it survives every change here.', set: { lv: '5' }, play: true }
    ],
    frames(p) {
      const lv = Math.max(0, Math.min(5, +p.lv || 0));
      const fr = [{ lv, n: 0, say: `Your detection rule matches on <b>${LV[lv][0].toLowerCase()}</b>. Changing these is <b>${LV[lv][1]}</b> for an attacker.` }];
      for (let i = 0; i < 5; i++) {
        const ok = lv > i;
        fr.push({ lv, n: i + 1, say: `Change ${i + 1}: the attacker ${LV[i][2].charAt(0).toLowerCase() + LV[i][2].slice(1)}. ${ok ? 'Your rule still fires, because it does not depend on that.' : lv === i ? 'This is exactly what your rule matched, so it stops firing.' : 'Your rule already stopped working at an earlier change.'}` });
      }
      fr.push({ lv, n: 5, end: Math.min(lv, 5), say: lv === 5 ? 'The rule survived all five changes. Behaviour rules take more work to write and tune, but they last.' : `The rule survived ${lv} of 5 changes. Keep cheap indicator rules for quick wins, but build behaviour rules for lasting detection.` });
      return fr;
    },
    paint(z, f) {
      const g = z.g, c = z.col, cx = 180, base = 252, h = 34;
      LV.forEach((l, i) => {
        const w = 340 - i * 48, y = base - (i + 1) * h, sel = i === f.lv;
        const broken = f.n > i && f.lv <= i;
        MLZ.rr(g, cx - w / 2, y, w, h - 4, 6, { fill: tint(z, COL[i], sel ? 0.55 : 0.2), stroke: sel ? c.ink : c.line });
        D.text(g, l[0], cx, y + 14, { a: 'center', s: MLZ.fit(g, l[0], w - 12, 12, { b: true }), b: true, c: c.ink });
        D.text(g, l[1], cx, y + 26, { a: 'center', s: 10.5, c: c.ink2 });
        if (sel && broken) D.text(g, '✗', cx + w / 2 + 12, y + 20, { s: 16, b: true, c: c.red });
        if (sel && !broken && f.n > 0) D.text(g, '✓', cx + w / 2 + 12, y + 20, { s: 16, b: true, c: c.green });
      });
      D.text(g, 'Attacker changes', 390, 30, { s: 12.5, b: true, c: c.ink });
      for (let i = 0; i < 5; i++) {
        if (i >= f.n) break;
        const y = 46 + i * 34, ok = f.lv > i;
        D.circle(g, 400, y + 8, 9, { fill: ok ? c.green : c.red });
        D.text(g, ok ? '✓' : '✗', 400, y + 9, { a: 'center', bl: 'middle', s: 11, b: true, c: '#fff' });
        MLZ.wrap(g, LV[i][2], 416, y + 4, z.W - 432, { s: 11.5, c: c.ink2, lh: 14 });
      }
      if (f.end !== undefined) {
        const all = f.end === 5;
        banner(z, 268, `Survived ${f.end} of 5 attacker changes`, all ? true : f.end <= 1 ? false : undefined);
        if (all) party(z, 380, 228, 260, 26, 7); else face(z, z.W - 34, 236, 14, f.end <= 1 ? 'sad' : 'think');
      }
    }
  });
})();

/* =====================================================================================================
   SOC 1.3  The hunting loop: from a hypothesis to better defences
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, tint } = CYP;
  const STAGES = ['Hypothesis', 'Investigate', 'Find patterns', 'Improve'];
  const H = {
    lotl: { label: 'Built in admin tools used at odd hours', st: [
      'Intruders who live off the land use tools already on the system, so malware scanners stay quiet. Hypothesis: someone is running remote admin commands outside working hours.',
      'Search 30 days of process events for remote management and directory tools, grouped by account, host and hour of day.',
      'Almost all runs are from the IT team in office hours. Two runs come from a service account at 03:00 on a domain controller, which never happened before.',
      'Open an incident for the 03:00 runs, and turn the pattern into a new detection rule: admin tools from service accounts outside change windows.'], out: 'Incident opened and a new rule', good: true },
    beacon: { label: 'A computer calling out on a timer', st: [
      'Malware often checks in with its controller on a regular timer. Hypothesis: some computer talks to an outside address at very regular intervals.',
      'Take a week of proxy and DNS logs, and for each host and destination measure how regular the gaps between connections are.',
      'One laptop contacts a new domain every 300 seconds, almost exactly. It is a remote support tool that IT never approved.',
      'Remove the tool, block its domain, add the tool to the app control deny list, and save the timing query as a weekly scheduled hunt.'], out: 'Hygiene fix and a scheduled hunt', good: true },
    persist: { label: 'Unknown programs set to start automatically', st: [
      'Intruders like to stay after a reboot. Hypothesis: some computers have unusual autostart entries.',
      'Use osquery to collect startup items from every computer, then stack them: count how many computers have each entry.',
      'Nothing harmful is found. The rare entries are 14 old copies of software that should have been removed.',
      'Remove the old software, record today’s list as a baseline, and alert on new entries that are not on it. A hunt that finds no intruder still makes things better.'], out: 'Baseline recorded and old software removed', good: true }
  };
  trace('ehhunt', {
    title: 'The hunting loop: from a hypothesis to better defences',
    sub: 'Threat hunting starts with an idea about what an intruder might be doing, then searches the data to prove or disprove it. Choose a hypothesis and follow it around the loop. Every hunt ends by improving something.',
    W: 660, H: 320,
    params: [{ k: 'h', label: 'Hypothesis', type: 'select', v: 'lotl', opts: Object.entries(H).map(([k, v]) => [k, v.label]) }],
    tips: [
      { t: 'Play the built in tools hunt. It is modelled on the advice US agencies gave in 2024 about intruders who use only tools already present on networks.', play: true },
      { t: 'Choose the timer hunt. Regular gaps between connections are a classic sign of automated check ins.', set: { h: 'beacon' }, play: true },
      { t: 'Choose the autostart hunt. It finds no intruder, but still leaves the company safer and creates a baseline for next time.', set: { h: 'persist' }, play: true }
    ],
    frames(p) {
      const k = H[p.h] ? p.h : 'lotl', X = H[k];
      const fr = [];
      X.st.forEach((s, i) => fr.push({ k, n: i + 1, say: `<b>${STAGES[i]}</b>: ${s}` }));
      fr.push({ k, n: 4, end: true, say: `Result: ${X.out.toLowerCase()}. Then the loop starts again with a new hypothesis.` });
      return fr;
    },
    paint(z, f) {
      const g = z.g, c = z.col, X = H[f.k], cx = 180, cy = 140, r = 92;
      const pos = [[cx, cy - r], [cx + r + 30, cy], [cx, cy + r], [cx - r - 30, cy]];
      for (let i = 0; i < 4; i++) {
        const [x1, y1] = pos[i], [x2, y2] = pos[(i + 1) % 4];
        const dx = x2 - x1, dy = y2 - y1, L = Math.hypot(dx, dy), ux = dx / L, uy = dy / L;
        D.arrow(g, x1 + ux * 50, y1 + uy * 24, x2 - ux * 50, y2 - uy * 24, i < f.n - 1 || (f.end && i === 3) ? c.green : c.line, 2, 7);
      }
      STAGES.forEach((s, i) => {
        const [x, y] = pos[i], done = i < f.n, cur = i === f.n - 1 && !f.end;
        MLZ.rr(g, x - 52, y - 18, 104, 36, 18, { fill: done ? tint(z, cur ? 'blue' : 'green', 0.3) : c.surf, stroke: cur ? c.ink : c.line });
        D.text(g, s, x, y + 5, { a: 'center', s: MLZ.fit(g, s, 94, 12, { b: true }), b: true, c: c.ink });
      });
      D.text(g, 'Hunting loop', cx, cy + 4, { a: 'center', s: 12, b: true, c: c.ink2 });
      const i = Math.min(f.n, 4) - 1;
      if (i >= 0) {
        MLZ.rr(g, 380, 20, z.W - 396, 210, 10, { fill: c.surf, stroke: c.line });
        D.text(g, X.label, 394, 40, { s: MLZ.fit(g, X.label, z.W - 424, 11, { b: true }), b: true, c: c.ink2 });
        D.text(g, STAGES[i], 394, 62, { s: 13, b: true, c: c.ink });
        MLZ.wrap(g, X.st[i], 394, 82, z.W - 424, { s: 11.5, c: c.ink2, lh: 15 });
      }
      if (f.end) banner(z, 266, X.out, X.good);
    }
  });
})();

/* =====================================================================================================
   SOC 1.4  Decoys on the network: how many hosts until the intruder touches one?
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, banner, tint, party } = CYP;
  const HOSTS = ['PC-01', 'PC-02', 'PRINT-1', 'PC-03', 'HR-PC', 'FS-OLD', 'PC-04', 'SQL-TEST', 'WIKI', 'PC-05', 'BACKUP-2', 'FILES-01'];
  const ORDER = [3, 7, 1, 10, 5, 0, 11];          /* the order a (made up) intruder explores hosts; 11 holds the real data */
  const DECOYS = [5, 10, 7, 2];                     /* where decoys are placed, first k are used */
  trace('ehdecoy', {
    title: 'Decoys on the network: how many hosts until the intruder touches one?',
    sub: 'An intruder has a foothold on one laptop and explores other computers one by one. Decoys look like ordinary servers but no real person ever uses them, so any touch is an alert. Choose how many decoys to place and follow the intruder.',
    W: 660, H: 320,
    params: [{ k: 'k', label: 'Number of decoys on the network', type: 'range', v: 1, min: 0, max: 4, step: 1 }],
    tips: [
      { t: 'Play with no decoys. The intruder reaches the file server with the real data, and nothing has raised an alarm.', set: { k: 0 }, play: true },
      { t: 'Try one decoy. It sits in the intruder’s path, so an alert fires before the real data is reached.', set: { k: 1 }, play: true },
      { t: 'Try three decoys. The alert fires on the second host visited. A few cheap decoys can shorten detection from never to minutes.', set: { k: 3 }, play: true }
    ],
    frames(p) {
      const k = Math.max(0, Math.min(4, Math.round(+p.k || 0))), dec = DECOYS.slice(0, k);
      const fr = [{ k, n: 0, say: `${k ? `${k} decoy${k > 1 ? 's are' : ' is'} placed among ordinary computers, shown dashed here. The intruder cannot tell them apart.` : 'There are no decoys.'} The intruder starts exploring.` }];
      for (let i = 0; i < ORDER.length; i++) {
        const h = ORDER[i], isDec = dec.includes(h), isGoal = h === 11;
        if (isDec) { fr.push({ k, n: i + 1, hit: i + 1, say: `Visit ${i + 1}: <code>${HOSTS[h]}</code> is a decoy. Nobody ever uses it, so this single touch raises a high confidence alert. The SOC isolates the foothold laptop.` }); return fr; }
        if (isGoal) { fr.push({ k, n: i + 1, lost: true, say: `Visit ${i + 1}: <code>${HOSTS[h]}</code> holds the real customer data. The intruder reached it without any alert.` }); return fr; }
        fr.push({ k, n: i + 1, say: `Visit ${i + 1}: <code>${HOSTS[h]}</code> is an ordinary computer. The visit looks like normal admin traffic, so no rule fires.` });
      }
      return fr;
    },
    paint(z, f) {
      const g = z.g, c = z.col, dec = DECOYS.slice(0, f.k);
      const pos = i => [30 + (i % 4) * 150, 30 + Math.floor(i / 4) * 64];
      for (let i = 1; i < f.n; i++) {
        const [x1, y1] = pos(ORDER[i - 1]), [x2, y2] = pos(ORDER[i]);
        D.arrow(g, x1 + 50, y1 + 18, x2 + 50, y2 + 18, c.red, 1.6, 6);
      }
      HOSTS.forEach((h, i) => {
        const [x, y] = pos(i), isDec = dec.includes(i), idx = ORDER.slice(0, f.n).indexOf(i);
        const hitHere = f.hit && ORDER[f.hit - 1] === i, lostHere = f.lost && i === 11;
        const fill = hitHere ? tint(z, 'green', 0.45) : lostHere ? tint(z, 'red', 0.45) : isDec ? tint(z, 'purple', 0.16) : idx >= 0 ? tint(z, 'orange', 0.2) : c.surf;
        MLZ.rr(g, x, y, 100, 36, 8, { fill: c.surf });
        MLZ.rr(g, x, y, 100, 36, 8, { fill, stroke: isDec ? c.purple || c.ink2 : c.line, dash: isDec ? [5, 4] : undefined });
        D.text(g, h, x + 50, y + 16, { a: 'center', s: 11.5, b: true, mono: true, c: c.ink });
        D.text(g, isDec ? 'decoy' : i === 11 ? 'real data' : '', x + 50, y + 30, { a: 'center', s: 10, c: c.ink2 });
        if (idx >= 0) D.text(g, String(idx + 1), x + 94, y + 12, { a: 'right', s: 10.5, b: true, c: c.red });
      });
      if (f.hit) {
        banner(z, 262, `Caught on visit ${f.hit}, before the real data was reached`, true);
        party(z, 20, 294, z.W - 40, 20, 8);
      } else if (f.lost) {
        banner(z, 262, 'Real data reached with no alert', false);
        face(z, z.W - 32, 300, 13, 'sad');
      }
    }
  });
})();

/* =====================================================================================================
   SOC 2.1  The incident response lifecycle: how preparation changes the clock
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, banner, tint } = CYP;
  const PH = ['Detect and analyse', 'Contain', 'Eradicate', 'Recover', 'Lessons learned'];
  const SC = {
    laptop: { label: 'A laptop is lost on a train', ready: [0.5, 0.25, 1, 2, 1], none: [4, 3, 6, 8, 0], say: [
      'The owner reports it. With a playbook, the service desk knows it is a security incident and checks whether the disk was encrypted.',
      'Remote wipe and sign out of every session. Without preparation, nobody knows who can do this.',
      'Reset the user’s passwords and revoke tokens that were stored on the laptop.',
      'Give the user a new, prepared laptop and restore files from the cloud.',
      'Record the event and check that every laptop really has BitLocker on.'] },
    phish: { label: 'Someone entered a password on a fake page', ready: [0.5, 0.5, 2, 4, 1], none: [6, 8, 24, 24, 0], say: [
      'The user reports it with the report button, and the mail filter finds 12 other people who got the same email.',
      'Reset the password, revoke sessions, and pull the email from every inbox.',
      'Check sign in logs for use of the stolen password, and remove any mail forwarding rule it created.',
      'Restore normal access and watch the account closely for a week.',
      'Thank the reporter, add the fake site to the block list, and use the email in the next awareness session.'] },
    ransom: { label: 'Ransomware on a file server', ready: [1, 2, 24, 48, 4], none: [8, 12, 96, 240, 0], say: [
      'EDR raises an alert for mass file renames. The playbook names who decides, who calls the insurer and who talks to staff.',
      'Isolate the server and the first infected laptop, and disable the accounts involved. Use phones or a separate chat, in case email is watched.',
      'Find how they got in, remove every foothold, and reset privileged passwords, including krbtgt twice if the domain was touched.',
      'Restore from offline backups that were tested last quarter, then bring services back in priority order.',
      'Hold a blameless review, report to regulators within the legal deadlines, and fund the fixes.'] }
  };
  trace('ehir', {
    title: 'The incident response lifecycle: how preparation changes the clock',
    sub: 'Choose an incident and whether the team prepared playbooks, contacts and backups beforehand. Each bar shows how long a phase takes. Preparation is the phase that happens before anything goes wrong.',
    W: 660, H: 320,
    params: [
      { k: 'sc', label: 'Incident', type: 'select', v: 'phish', opts: Object.entries(SC).map(([k, v]) => [k, v.label]) },
      { k: 'prep', label: 'Preparation', type: 'select', v: 'ready', opts: [['ready', 'Playbooks, contacts and tested backups ready'], ['none', 'Nothing prepared']] }
    ],
    tips: [
      { t: 'Play the phishing incident with preparation. About 8 hours from report to lessons learned.', play: true },
      { t: 'Switch to nothing prepared. The same incident drags on for days, and lessons learned is skipped, so it will happen again.', set: { prep: 'none' }, play: true },
      { t: 'Choose ransomware with nothing prepared. Recovery alone takes ten days, which is why tested offline backups matter so much.', set: { sc: 'ransom', prep: 'none' }, play: true }
    ],
    frames(p) {
      const k = SC[p.sc] ? p.sc : 'phish', prep = p.prep === 'none' ? 'none' : 'ready', S = SC[k], d = S[prep];
      const fr = [{ k, prep, n: 0, say: `Incident: <b>${S.label.toLowerCase()}</b>. ${prep === 'ready' ? 'The team prepared playbooks, contact lists and tested backups.' : 'Nothing was prepared in advance.'}` }];
      PH.forEach((ph, i) => fr.push({ k, prep, n: i + 1, say: `<b>${ph}</b> (${d[i] ? fmt(d[i]) : 'skipped'}): ${prep === 'ready' || i < 4 ? S.say[i] : 'Everyone is exhausted, so the review never happens.'}${prep === 'none' && i < 4 ? ' Without preparation, people first have to work out who decides, who to call and where things are.' : ''}` }));
      const tot = d.reduce((a, b) => a + b, 0);
      fr.push({ k, prep, n: 5, tot, say: `Total: about ${fmt(tot)}. ${prep === 'ready' ? 'Preparation turned a crisis into a routine.' : 'Most of that time was spent working out what to do, not doing it.'}` });
      return fr;
    },
    paint(z, f) {
      const g = z.g, c = z.col, S = SC[f.k], d = S[f.prep];
      const max = S.none.reduce((a, b) => a + b, 0), x0 = 150, W = z.W - x0 - 90;
      let t = 0;
      PH.forEach((ph, i) => {
        const y = 26 + i * 40;
        D.text(g, ph, 16, y + 16, { s: 12, b: true, c: c.ink });
        if (i < f.n) {
          const x = x0 + (t / max) * W, w = Math.max(d[i] ? 3 : 0, (d[i] / max) * W);
          if (d[i]) MLZ.rr(g, x, y + 2, w, 22, 5, { fill: tint(z, f.prep === 'ready' ? 'green' : 'orange', 0.5), stroke: c.line });
          D.text(g, d[i] ? fmt(d[i]) : 'skipped', x + w + 8, y + 17, { s: 11, b: !d[i], c: d[i] ? c.ink2 : c.red });
        }
        t += d[i];
      });
      D.line(g, x0, 18, x0, 226, c.line, 1);
      if (f.tot !== undefined) {
        const good = f.prep === 'ready';
        banner(z, 242, `Total about ${fmt(f.tot)}`, good);
        face(z, z.W - 32, 302, 13, good ? 'happy' : 'sad');
      }
    }
  });
  function fmt(h) { return h < 1 ? `${Math.round(h * 60)} min` : h < 48 ? `${+h.toFixed(1)} h` : `${+(h / 24).toFixed(1)} days`; }
})();

/* =====================================================================================================
   SOC 2.2  One email through five checks: which layer catches which kind of phishing?
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, banner } = CYP;
  const { gate } = EHZ;
  const MSG = {
    real: { label: 'A real newsletter from your bank', from: 'news@bank.example' },
    spoof: { label: 'Fake email using your own company’s address', from: 'payroll@ourco.example' },
    look: { label: 'Fake email from a lookalike domain', from: 'payroll@0urco.example' },
    bec: { label: 'Invoice from a real supplier whose mailbox was taken over', from: 'accounts@supplier.example' }
  };
  const NAMES = ['SPF', 'DKIM', 'DMARC', 'Lookalike check', 'People'];
  trace('ehphish', {
    title: 'One email, five checks: which layer catches which kind of phishing?',
    sub: 'Choose an email and how well the company is defended. Weak means DMARC is only watching (p=none), there is no lookalike check, and staff have no rule to verify payment changes. Strong means DMARC p=reject, lookalike alerts and a call back rule. Green means the check did its job, orange means it could not tell, red means it let the wrong thing through.',
    W: 660, H: 330,
    params: [
      { k: 'm', label: 'Email', type: 'select', v: 'spoof', opts: Object.entries(MSG).map(([k, v]) => [k, v.label]) },
      { k: 'd', label: 'Defences', type: 'select', v: 'weak', opts: [['weak', 'Weak: DMARC p=none, no extra checks'], ['strong', 'Strong: p=reject, lookalike alerts, call back rule']] }
    ],
    tips: [
      { t: 'Play the fake email using your own address with weak defences. SPF and DKIM both notice, but DMARC p=none only watches, so it lands in the inbox.', play: true },
      { t: 'Switch to strong. DMARC p=reject tells the receiving server to refuse it, and nobody ever sees it.', set: { d: 'strong' }, play: true },
      { t: 'Choose the supplier invoice with strong defences. Every technical check passes because the mailbox is real. Only the call back rule saves the money.', set: { m: 'bec', d: 'strong' }, play: true }
    ],
    frames(p) {
      const m = MSG[p.m] ? p.m : 'spoof', strong = p.d === 'strong', d = strong ? 'strong' : 'weak', res = [];
      const fr = [{ m, d, res: [], say: `An email arrives claiming to be from <code>${MSG[m].from}</code>. The mail filter runs its checks one by one.` }];
      const add = (st, note, say) => { res.push([st, note]); fr.push({ m, d, res: res.slice(), say }); };
      let end;
      if (m === 'real') {
        add('ok', 'pass', 'SPF: the sending server is on the bank’s published list of allowed senders.');
        add('ok', 'pass', 'DKIM: the bank’s digital signature matches, so the message was not changed on the way.');
        add('ok', 'pass, aligned', 'DMARC: the domains checked by SPF and DKIM match the From address the reader sees.');
        add('ok', 'Known domain.', 'Lookalike and link check: the domain is the real one and the links go to the bank’s own site.');
        add('ok', 'Nothing to report.', 'People: the reader sees a normal newsletter. Good checks never get in the way of real mail.');
        end = 'ok';
      } else if (m === 'spoof') {
        add('ok', 'fail', 'SPF: the sending server is not on ourco.example’s list of allowed senders. SPF notices.');
        add('ok', 'no signature', 'DKIM: there is no valid ourco.example signature. DKIM notices too.');
        if (strong) { add('ok', 'p=reject: refused', 'DMARC: neither check passed with an aligned domain, and the policy is reject. The receiving server refuses the email.'); end = 'stop'; }
        else {
          add('bad', 'p=none: delivered', 'DMARC: the checks failed, but the policy is p=none, which only collects reports. The email is delivered.');
          add('', 'Not checked.', 'Lookalike and link check: this company has none.');
          add('bad', 'Password entered.', 'People: the email looks internal. Someone opens the link and types their password on the fake page.');
          end = 'bad';
        }
      } else if (m === 'look') {
        add('ask', 'pass for 0urco', 'SPF: passes, because the sender owns 0urco.example and listed their own server. SPF proves the domain, not honesty.');
        add('ask', 'pass for 0urco', 'DKIM: passes for 0urco.example. A real signature, for the wrong domain.');
        add('ask', 'pass for 0urco', 'DMARC: passes too. All three only check that the sender really owns the domain in the From address.');
        if (strong) { add('ok', 'Lookalike: held', 'Lookalike check: 0urco.example differs from ourco.example by one character (zero for o) and was registered last week. The email is held and the SOC is alerted.'); end = 'stop'; }
        else {
          add('', 'Not checked.', 'Lookalike and link check: this company has none.');
          add('bad', 'Password entered.', 'People: the zero looks like an o in most fonts. Someone signs in on the fake page.');
          end = 'bad';
        }
      } else {
        add('ask', 'pass', 'SPF: passes. The email really came from the supplier’s mail service.');
        add('ask', 'pass', 'DKIM: passes. The supplier’s own signature is genuine.');
        add('ask', 'pass, aligned', 'DMARC: passes. Someone took over the supplier’s real mailbox, so every technical check is satisfied.');
        add('ask', 'Real domain.', 'Lookalike and link check: the domain is the real supplier and there are no links, only new bank details in the text.');
        if (strong) { add('ok', 'Call back: fake', 'People: the rule says any change of bank details needs a call to a number already on file. The real supplier says they changed nothing. Payment stopped.'); end = 'stop'; }
        else { add('bad', 'Paid to criminals.', 'People: there is no call back rule. Finance updates the bank details and pays the invoice to the criminals’ account.'); end = 'bad'; }
      }
      fr.push({ m, d, res: res.slice(), end, say: end === 'ok' ? 'Delivered, as it should be.' : end === 'stop' ? 'Stopped. Each kind of phishing is caught by a different layer, which is why you need all of them.' : 'The wrong thing got through. Each kind of phishing needs a different layer: DMARC for exact spoofing, lookalike checks for similar domains, and a call back rule for business email compromise.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      MLZ.wrap(z.g, `From: ${MSG[f.m].from}  ·  defences: ${f.d}`, 16, 24, z.W - 32, { s: 13, b: true, c: c.ink, lh: 16, mono: false });
      const w = 116, gap = 14, x0 = (z.W - (5 * w + 4 * gap)) / 2;
      NAMES.forEach((nm, i) => {
        const r = f.res[i];
        gate(z, x0 + i * (w + gap), 48, w, 120, nm, r ? r[1] : (f.end !== undefined ? 'Not reached.' : 'Waiting.'), r ? r[0] : '');
        if (i < 4) D.arrow(z.g, x0 + i * (w + gap) + w + 1, 108, x0 + (i + 1) * (w + gap) - 1, 108, c.ink2, 1.5, 5);
      });
      if (f.end) {
        const ok = f.end !== 'bad';
        banner(z, 236, f.end === 'ok' ? 'Real email delivered' : f.end === 'stop' ? 'Phishing stopped before harm' : 'Phishing got through', ok);
        face(z, z.W - 32, 296, 13, ok ? 'happy' : 'sad');
      }
    }
  });
})();

/* =====================================================================================================
   SOC 2.3  Ransomware readiness: early detection limits the spread, offline backups decide recovery
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, banner, tint } = CYP;
  const SRV = ['DC-01', 'FILES-01', 'SQL-01', 'APP-01', 'MAIL-01', 'HR-01', 'WEB-01', 'PRINT-01'];
  trace('ehransom', {
    title: 'Ransomware readiness: what limits the damage and what decides recovery?',
    sub: 'Ransomware is spreading from server to server. Choose whether the team detects it early, and where the backups live. Online backups share the same network and admin password. Offline backups are immutable or disconnected, and were test restored last quarter.',
    W: 660, H: 330,
    params: [
      { k: 'det', label: 'Detection', type: 'select', v: 'late', opts: [['late', 'Late: nobody notices until the ransom note'], ['early', 'Early: decoy files and EDR raise an alert']] },
      { k: 'bk', label: 'Backups', type: 'select', v: 'online', opts: [['online', 'Online, same admin password'], ['offline', 'Offline or immutable, tested']] }
    ],
    tips: [
      { t: 'Play late detection with online backups. Every server is encrypted, and so are the backups. This is the worst case.', play: true },
      { t: 'Switch to offline backups. The servers are still lost, but the company restores them without dealing with criminals.', set: { bk: 'offline' }, play: true },
      { t: 'Choose early detection and offline backups. Isolation stops the spread after two servers, and recovery takes about a day.', set: { det: 'early', bk: 'offline' }, play: true }
    ],
    frames(p) {
      const early = p.det === 'early', off = p.bk === 'offline', det = early ? 'early' : 'late', bk = off ? 'offline' : 'online';
      const stopAt = early ? 2 : SRV.length, fr = [];
      fr.push({ det, bk, n: 0, say: 'An intruder used a stolen VPN password with no MFA, gained admin rights, and starts the ransomware on the servers.' });
      for (let i = 1; i <= stopAt; i++) fr.push({ det, bk, n: i, say: `<code>${SRV[i - 1]}</code> is encrypted. ${i === 1 ? 'Files are renamed very quickly, which is unusual.' : ''}${early && i === 2 ? ' A decoy file is touched and EDR sees mass renames. The SOC isolates every server from the EDR console.' : ''}` });
      if (early) fr.push({ det, bk, n: stopAt, iso: true, say: `Isolated. ${SRV.length - stopAt} servers are untouched. Accounts used by the intruder are disabled.` });
      fr.push({ det, bk, n: stopAt, iso: early, bkHit: !off, say: off ? 'The intruder tries the backup server, but offline and immutable copies cannot be changed with the stolen admin password.' : 'The backup server uses the same admin password, so the intruder deletes or encrypts the backups too.' });
      const hours = !off ? null : early ? 24 : 120;
      fr.push({ det, bk, n: stopAt, iso: early, bkHit: !off, end: true, hours, say: off ? `Recovery: restore ${stopAt} server${stopAt > 1 ? 's' : ''} from tested backups in priority order, about ${hours < 48 ? hours + ' hours' : hours / 24 + ' days'}. No need to deal with criminals.` : 'No clean backups. The company must rebuild from scratch or consider paying, with no guarantee the data comes back, possible sanctions problems, and a stolen copy that may still be leaked.' });
      return fr;
    },
    paint(z, f) {
      const g = z.g, c = z.col;
      D.text(g, 'Servers', 20, 26, { s: 12, b: true, c: c.ink });
      SRV.forEach((s, i) => {
        const x = 20 + (i % 4) * 104, y = 36 + Math.floor(i / 4) * 62, hit = i < f.n;
        const fill = hit ? tint(z, 'red', 0.4) : f.iso ? tint(z, 'green', 0.3) : c.surf;
        MLZ.rr(g, x, y, 92, 44, 8, { fill, stroke: hit ? c.red : c.line });
        D.text(g, s, x + 46, y + 19, { a: 'center', s: 11.5, b: true, mono: true, c: c.ink });
        D.text(g, hit ? 'encrypted' : f.iso ? 'isolated, safe' : 'running', x + 46, y + 35, { a: 'center', s: 10, c: hit ? c.red : c.ink2 });
      });
      const bx = 450, by = 36, bw = 190, bh = 106;
      const bfill = f.bkHit ? tint(z, 'red', 0.4) : f.bkHit === false ? tint(z, 'green', 0.3) : c.surf;
      MLZ.rr(g, bx, by, bw, bh, 10, { fill: bfill, stroke: f.bk === 'offline' ? c.green : c.line, dash: f.bk === 'offline' ? [5, 4] : undefined });
      D.text(g, 'Backups', bx + bw / 2, by + 22, { a: 'center', s: 13, b: true, c: c.ink });
      D.text(g, f.bk === 'offline' ? 'offline or immutable' : 'online, same password', bx + bw / 2, by + 44, { a: 'center', s: 11, c: c.ink2 });
      if (f.bkHit !== undefined) D.text(g, f.bkHit ? 'destroyed' : 'untouched', bx + bw / 2, by + 74, { a: 'center', s: 13, b: true, c: f.bkHit ? c.red : c.green });
      D.text(g, `Detection: ${f.det}`, 20, 176, { s: 12, b: true, c: f.det === 'early' ? c.green : c.ink2 });
      D.text(g, `Servers encrypted: ${f.n} of ${SRV.length}`, 20, 198, { s: 12, b: true, c: f.n ? c.red : c.ink2 });
      if (f.end) {
        const good = f.hours !== null;
        banner(z, 236, good ? `Recovered from backups in about ${f.hours < 48 ? f.hours + ' hours' : f.hours / 24 + ' days'}` : 'No clean backups: rebuild from scratch', good);
        face(z, z.W - 32, 296, 13, good ? 'happy' : 'sad');
      }
    }
  });
})();

/* =====================================================================================================
   Cloud 1.1  Shared responsibility: who secures each layer?
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, tint } = CYP;
  const LAYERS = ['Information and data', 'Devices (phones and PCs)', 'Accounts and identities', 'Identity and directory setup', 'Applications', 'Network controls', 'Operating system', 'Physical hosts, network and datacenter'];
  const OWN = { onprem: 'CCCCCCCC', iaas: 'CCCSCCCP', paas: 'CCCSSSPP', saas: 'CCCSPPPP' };
  const LBL = { onprem: 'Your own datacenter', iaas: 'IaaS (virtual machines)', paas: 'PaaS (managed app platform)', saas: 'SaaS (ready made app, such as email)' };
  const WHO = { C: 'You (the customer)', S: 'Shared', P: 'Cloud provider' };
  trace('ehcloud', {
    title: 'Shared responsibility: who secures each layer?',
    sub: 'Moving to the cloud hands some security work to the provider, but never all of it. Choose a service model and watch who owns each layer, based on the shared responsibility model published by Microsoft, with similar models from AWS and Google.',
    W: 660, H: 330,
    params: [{ k: 'm', label: 'Service model', type: 'select', v: 'iaas', opts: Object.entries(LBL) }],
    tips: [
      { t: 'Play IaaS. You still patch the operating system and set the network rules, the provider only runs the hardware.', play: true },
      { t: 'Switch to SaaS. The provider now runs almost everything, but the top three layers are still yours.', set: { m: 'saas' }, play: true },
      { t: 'Compare all four. Data, devices and accounts are the customer’s job in every model. Most cloud breaches happen in exactly those layers.', set: { m: 'onprem' }, play: true }
    ],
    frames(p) {
      const m = OWN[p.m] ? p.m : 'iaas', fr = [{ m, n: 0, say: `Model: <b>${LBL[m]}</b>. Each row is one layer of the stack, from your data at the top to the buildings at the bottom.` }];
      LAYERS.forEach((l, i) => fr.push({ m, n: i + 1, say: `<b>${l}</b>: ${WHO[OWN[m][i]]}.${i < 3 ? ' This stays with the customer in every model.' : OWN[m][i] === 'S' ? ' The provider gives the tools, you must set them up well.' : ''}` }));
      const c = [...OWN[m]].filter(x => x === 'C').length;
      fr.push({ m, n: 8, end: true, c, say: `You own ${c} of 8 layers fully${OWN[m].includes('S') ? ', and share ' + [...OWN[m]].filter(x => x === 'S').length + ' more' : ''}. Whatever the model, misconfigured accounts and exposed data are the customer’s responsibility.` });
      return fr;
    },
    paint(z, f) {
      const g = z.g, c = z.col, x0 = 16, lw = 250, bx = x0 + lw + 10, bw = z.W - bx - 16;
      D.text(g, LBL[f.m], x0, 22, { s: 13, b: true, c: c.ink });
      LAYERS.forEach((l, i) => {
        const y = 34 + i * 26, o = OWN[f.m][i], shown = i < f.n;
        D.text(g, l, x0, y + 16, { s: 11.5, b: i < 3, c: c.ink });
        const fill = !shown ? c.surf : o === 'C' ? tint(z, 'blue', 0.45) : o === 'S' ? tint(z, 'purple', 0.35) : tint(z, 'green', 0.4);
        MLZ.rr(g, bx, y + 2, bw, 21, 5, { fill, stroke: c.line });
        if (shown) D.text(g, WHO[o], bx + bw / 2, y + 17, { a: 'center', s: 11, b: true, c: c.ink });
      });
      if (f.end) banner(z, 262, `Customer owns ${f.c} of 8 layers fully: data, devices and accounts always`, undefined);
    }
  });
})();

/* =====================================================================================================
   Cloud 1.2  Pod Security Admission: which pods may run in this namespace?
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, banner, tint } = CYP;
  /* rule, the lowest level that forbids breaking it */
  const RULES = [['Privileged container', 'baseline', 'priv'], ['Host folders (hostPath)', 'baseline', 'hostPath'], ['Host network', 'baseline', 'hostNet'],
                 ['Runs as non-root', 'restricted', 'root'], ['No privilege escalation', 'restricted', 'esc'], ['Drops all capabilities', 'restricted', 'caps']];
  const PODS = {
    app: { label: 'web app pod, hardened', v: { priv: 0, hostPath: 0, hostNet: 0, root: 0, esc: 0, caps: 0 } },
    legacy: { label: 'old app pod, runs as root', v: { priv: 0, hostPath: 0, hostNet: 0, root: 1, esc: 1, caps: 1 } },
    debug: { label: 'debug pod with full host access', v: { priv: 1, hostPath: 1, hostNet: 1, root: 1, esc: 1, caps: 1 } }
  };
  const RANK = { privileged: 0, baseline: 1, restricted: 2 };
  const SHOW = { priv: ['false', 'true'], hostPath: ['none', 'mounts /'], hostNet: ['false', 'true'], root: ['yes', 'runs as root'], esc: ['false', 'allowed'], caps: ['drop ALL', 'kept'] };
  trace('ehk8s', {
    title: 'Pod Security Admission: which pods may run in this namespace?',
    sub: 'Kubernetes checks each new pod against the namespace’s Pod Security level. Privileged allows anything, Baseline blocks known ways to take over the node, Restricted also demands hardened settings. Choose a pod and a level.',
    W: 660, H: 330,
    params: [
      { k: 'pod', label: 'Pod', type: 'select', v: 'legacy', opts: Object.entries(PODS).map(([k, p]) => [k, p.label]) },
      { k: 'lvl', label: 'Namespace level', type: 'select', v: 'baseline', opts: [['privileged', 'privileged'], ['baseline', 'baseline'], ['restricted', 'restricted']] }
    ],
    tips: [
      { t: 'Play the old app pod at baseline. It is admitted, because baseline does not mind root, but it is not hardened.', play: true },
      { t: 'Switch to restricted. Three rules fail, so the pod is refused until the team fixes its settings.', set: { lvl: 'restricted' }, play: true },
      { t: 'Choose the debug pod at privileged. Nothing stops it, and it could take over the whole node. Keep privileged for system namespaces only.', set: { pod: 'debug', lvl: 'privileged' }, play: true }
    ],
    frames(p) {
      const pod = PODS[p.pod] ? p.pod : 'legacy', lvl = RANK[p.lvl] !== undefined ? p.lvl : 'baseline', P = PODS[pod], res = [];
      const fr = [{ pod, lvl, res: [], say: `A new pod, <b>${P.label}</b>, is sent to a namespace labelled <code>pod-security.kubernetes.io/enforce: ${lvl}</code>.` }];
      let refused = 0, risky = 0;
      RULES.forEach(([name, min, k]) => {
        const breaks = P.v[k], enforced = RANK[lvl] >= RANK[min];
        const st = !breaks ? 'fine' : enforced ? 'refused' : 'allowed';
        if (st === 'refused') refused++; if (st === 'allowed') risky++;
        res.push(st);
        fr.push({ pod, lvl, res: res.slice(), say: `${name}: the pod says <code>${SHOW[k][breaks]}</code>. ${!breaks ? 'That meets the rule.' : enforced ? `The ${lvl} level forbids this, so it counts against the pod.` : `Breaks the rule, but only ${min} and stricter levels enforce it, so ${lvl} lets it pass.`}` });
      });
      fr.push({ pod, lvl, res: res.slice(), end: true, refused, risky, say: refused ? `Refused: ${refused} rule${refused > 1 ? 's' : ''} broken at the ${lvl} level. The team sees a clear error and fixes the pod spec.` : risky ? `Admitted, but ${risky} rule${risky > 1 ? 's are' : ' is'} broken. The pod runs with more power than it needs.` : 'Admitted, and the pod meets every rule. This is what restricted asks of normal apps.' });
      return fr;
    },
    paint(z, f) {
      const g = z.g, c = z.col, P = PODS[f.pod];
      D.text(g, `Pod: ${P.label}   ·   level: ${f.lvl}`, 16, 22, { s: 13, b: true, c: c.ink });
      D.text(g, 'Rule', 16, 46, { s: 11, b: true, c: c.ink2 }); D.text(g, 'Enforced from', 210, 46, { s: 11, b: true, c: c.ink2 });
      D.text(g, 'Pod setting', 330, 46, { s: 11, b: true, c: c.ink2 }); D.text(g, 'Result', 500, 46, { s: 11, b: true, c: c.ink2 });
      RULES.forEach(([name, min, k], i) => {
        const y = 54 + i * 28, st = f.res[i];
        const fill = !st ? c.surf : st === 'fine' ? tint(z, 'green', 0.3) : st === 'refused' ? tint(z, 'red', 0.3) : tint(z, 'orange', 0.35);
        MLZ.rr(g, 12, y, z.W - 24, 24, 6, { fill, stroke: c.line });
        D.text(g, name, 20, y + 16, { s: 11.5, b: true, c: c.ink });
        D.text(g, min, 210, y + 16, { s: 11, mono: true, c: c.ink2 });
        if (st) {
          D.text(g, SHOW[k][P.v[k]], 330, y + 16, { s: 11, mono: true, c: c.ink });
          D.text(g, st === 'fine' ? 'fine' : st === 'refused' ? 'breaks rule, enforced' : 'breaks rule, allowed', 500, y + 16, { s: 11, b: true, c: st === 'fine' ? c.green : st === 'refused' ? c.red : c.orange });
        }
      });
      if (f.end) {
        const good = f.refused > 0 || f.risky === 0;
        banner(z, 236, f.refused ? 'Pod refused until it is fixed' : f.risky ? `Pod admitted with ${f.risky} weak setting${f.risky > 1 ? 's' : ''}` : 'Pod admitted, fully hardened', f.refused ? true : f.risky ? (f.risky > 3 ? false : undefined) : true);
        face(z, z.W - 32, 296, 13, good ? 'happy' : 'sad');
      }
    }
  });
})();

/* =====================================================================================================
   Cloud 2.1  Where should a mobile app keep its sign in token?
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, banner } = CYP;
  const { gate } = EHZ;
  const OPT = {
    shared: { label: 'A file in shared storage', code: 'Downloads/session.txt' },
    prefs: { label: 'Plain text in the app’s private settings', code: 'SharedPreferences / UserDefaults' },
    keyin: { label: 'Encrypted, with the key written in the code', code: 'AES key = "s3cr3t..." in the app' },
    store: { label: 'Encrypted with a key in Android Keystore or iOS Keychain', code: 'Keystore / Keychain (hardware backed)' }
  };
  const THREATS = ['Other apps on the phone', 'Phone backups', 'Someone unpacks the app', 'Malware on a rooted phone'];
  const RES = {
    shared: [['bad', 'Readable.', 'Shared folders can be read by other apps and by anyone with a USB cable.'], ['bad', 'Copied in clear.', 'The file goes into backups as plain text.'], ['ok', 'Nothing to find.', 'The app package itself holds no secret.'], ['bad', 'Readable.', 'Easy to read.']],
    prefs: [['ok', 'Sandboxed.', 'Each app’s private folder is hidden from other apps by the operating system sandbox.'], ['bad', 'Copied in clear.', 'If backups are allowed, the token is copied out as plain text.'], ['ok', 'Nothing to find.', 'The package holds no secret.'], ['bad', 'Readable.', 'Root access ignores the sandbox, and the token is plain text.']],
    keyin: [['ok', 'Sandboxed.', 'Other apps cannot reach the private folder.'], ['ask', 'Encrypted copy.', 'Backups hold only scrambled data, but the key is not far away.'], ['bad', 'Key found.', 'Anyone can download the app and pull the key out of the code, so every user’s encryption is broken at once.'], ['bad', 'Readable.', 'With the key from the package, the stored token is easy to decrypt.']],
    store: [['ok', 'Sandboxed.', 'Other apps cannot reach the data or the key.'], ['ok', 'Key stays on the phone.', 'Hardware backed keys are not exported into backups, so a copied backup cannot be decrypted.'], ['ok', 'Nothing to find.', 'There is no key in the code to steal.'], ['ask', 'Harder.', 'The key cannot be copied out of the secure hardware. Malware may still use it while running, so pair it with short token lifetimes.']]
  };
  trace('ehmobile', {
    title: 'Where should a mobile app keep its sign in token?',
    sub: 'A banking app needs to remember that you signed in. Choose where it stores the token and see which threats each choice resists. Green means the threat is blocked, orange means it is only slowed down, red means the token is exposed.',
    W: 660, H: 330,
    params: [{ k: 'o', label: 'Storage choice', type: 'select', v: 'keyin', opts: Object.entries(OPT).map(([k, v]) => [k, v.label]) }],
    tips: [
      { t: 'Play the key written in the code. It looks safe, but the key ships inside every copy of the app.', play: true },
      { t: 'Switch to plain text in private settings. The sandbox helps, but backups and rooted phones still see it.', set: { o: 'prefs' }, play: true },
      { t: 'Choose Keystore or Keychain. This is what OWASP MASVS-STORAGE and both platforms recommend.', set: { o: 'store' }, play: true }
    ],
    frames(p) {
      const o = OPT[p.o] ? p.o : 'keyin', res = [];
      const fr = [{ o, res: [], say: `The app stores its token as: <code>${OPT[o].code}</code>. Now test it against four threats.` }];
      RES[o].forEach(([st, note, say], i) => { res.push([st, note]); fr.push({ o, res: res.slice(), say: `${THREATS[i]}: ${say}` }); });
      const bad = res.filter(r => r[0] === 'bad').length;
      fr.push({ o, res: res.slice(), end: true, bad, say: bad ? `${bad} of 4 threats can read the token. Move the secret into the Keystore or Keychain, turn off backup of sensitive files, and keep tokens short lived.` : 'No threat can simply read the token. Short token lifetimes and server side checks cover what remains.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      MLZ.wrap(z.g, `Token stored in: ${OPT[f.o].code}`, 16, 24, z.W - 32, { s: 13, b: true, c: c.ink, lh: 16 });
      const w = 142, gap = 18, x0 = (z.W - (4 * w + 3 * gap)) / 2;
      THREATS.forEach((t, i) => {
        const r = f.res[i];
        gate(z, x0 + i * (w + gap), 48, w, 116, t, r ? r[1] : 'Waiting.', r ? r[0] : '');
      });
      if (f.end) {
        banner(z, 236, f.bad ? `Token exposed to ${f.bad} of 4 threats` : 'Token protected by the platform’s key store', !f.bad);
        face(z, z.W - 32, 296, 13, f.bad ? 'sad' : 'happy');
      }
    }
  });
})();

/* =====================================================================================================
   Cloud 2.2  The Purdue model: which connections should reach the plant floor?
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, banner, tint } = CYP;
  const LV = [['5', 'Internet and cloud'], ['4', 'Business network (office)'], ['3.5', 'IT/OT DMZ (jump host, data copies)'], ['3', 'Site operations (historian)'], ['2', 'Control (HMI screens)'], ['1', 'Controllers (PLCs)'], ['0', 'Process (pumps, valves)']];
  const CONN = {
    office: { label: 'Office PC talks straight to a PLC', from: 1, to: 5, legit: false },
    internet: { label: 'Someone on the internet reaches an HMI', from: 0, to: 4, legit: false },
    vendor: { label: 'Vendor support connects to an HMI', from: 0, to: 4, legit: true },
    historian: { label: 'Office reports read plant data', from: 3, to: 1, legit: true }
  };
  trace('ehot', {
    title: 'The Purdue model: which connections should reach the plant floor?',
    sub: 'Factories, water works and power plants arrange their networks in levels, from the internet at the top to the physical process at the bottom. Choose a connection and whether the site is one flat network or split into zones with a DMZ between IT and OT.',
    W: 660, H: 340,
    params: [
      { k: 'c', label: 'Connection', type: 'select', v: 'office', opts: Object.entries(CONN).map(([k, v]) => [k, v.label]) },
      { k: 'n', label: 'Network design', type: 'select', v: 'flat', opts: [['flat', 'Flat: everything can reach everything'], ['zoned', 'Zoned: firewalls and a DMZ between IT and OT']] }
    ],
    tips: [
      { t: 'Play the office PC on a flat network. Malware on one office laptop could reach the controllers that run the pumps.', play: true },
      { t: 'Switch to zoned. The firewall above the DMZ refuses any direct path from the office to level 1.', set: { n: 'zoned' }, play: true },
      { t: 'Choose vendor support with zoning. It still works, through a jump host in the DMZ with MFA and a recorded session.', set: { c: 'vendor', n: 'zoned' }, play: true }
    ],
    frames(p) {
      const c = CONN[p.c] ? p.c : 'office', zoned = p.n === 'zoned', n = zoned ? 'zoned' : 'flat', C = CONN[c];
      const fr = [{ c, n, say: `${C.label}. ${C.legit ? 'This is a real business need.' : 'No normal job needs this path.'}` }];
      let res, say;
      if (!zoned) {
        res = C.legit ? 'warn' : 'bad';
        say = C.legit ? 'On a flat network it works, but with no MFA, no recording and no single place to check it. The same open path serves intruders too.' : 'On a flat network nothing stands in the way. This is how office malware or an internet scan can reach equipment that moves real things.';
      } else if (c === 'vendor') { res = 'ok'; say = 'The vendor signs in to a jump host in the DMZ with MFA, for an approved time window. The session is recorded, and only that host may talk to the HMI.'; }
      else if (c === 'historian') { res = 'ok'; say = 'The historian copies data up to a server in the DMZ. The office reads the copy there and never touches level 3 or below.'; }
      else { res = 'ok'; say = 'The firewall at the DMZ refuses the connection, because no rule allows this path. The attempt is logged and the SOC is alerted.'; }
      fr.push({ c, n, path: true, res, say });
      fr.push({ c, n, path: true, res, end: true, say: res === 'ok' ? 'Only the paths the plant really needs exist, and each goes through the DMZ.' : res === 'bad' ? 'A flat network lets one mistake in IT become a safety problem in OT. Zones and conduits, as in IEC 62443, fix this.' : 'It works, but every path through a flat network is also a path for intruders. Route it through a DMZ jump host instead.' });
      return fr;
    },
    paint(z, f) {
      const g = z.g, c = z.col, C = CONN[f.c], top = 18, rh = 30, x0 = 16, w = 380;
      LV.forEach(([num, name], i) => {
        const y = top + i * rh, ot = i >= 3;
        MLZ.rr(g, x0, y, w, rh - 6, 6, { fill: i === 2 ? tint(z, 'yellow', 0.3) : ot ? tint(z, 'orange', 0.18) : tint(z, 'blue', 0.16), stroke: c.line });
        D.text(g, `L${num}`, x0 + 10, y + 16, { s: 11, b: true, mono: true, c: c.ink });
        D.text(g, name, x0 + 50, y + 16, { s: 11.5, c: c.ink });
      });
      if (f.n === 'zoned') [2, 3].forEach(i => { const y = top + i * rh - 4; D.line(g, x0 - 4, y, x0 + w + 4, y, c.red, 2.5); D.text(g, 'firewall', x0 + w + 8, y + 4, { s: 10, b: true, c: c.red }); });
      D.text(g, 'IT', x0 + w + 70, top + 40, { s: 12, b: true, c: c.ink2 }); D.text(g, 'OT', x0 + w + 70, top + 150, { s: 12, b: true, c: c.ink2 });
      if (f.path) {
        const ya = top + C.from * rh + 12, yb = top + C.to * rh + 12, xa = x0 + w - 60;
        const col = f.res === 'ok' ? c.green : f.res === 'bad' ? c.red : c.orange;
        const via = f.n === 'zoned' && C.legit, blocked = f.n === 'zoned' && !C.legit;
        if (blocked) { const yb2 = top + 3 * rh - 8; D.arrow(g, xa, ya, xa, yb2, c.red, 2.2, 7); D.text(g, '✗', xa + 10, yb2 + 2, { s: 16, b: true, c: c.red }); }
        else if (via) { const ym = top + 2 * rh + 12; D.arrow(g, xa, ya, xa, ym, col, 2.2, 7); D.circle(g, xa, ym, 6, { fill: col }); D.arrow(g, xa, ym, xa, yb, col, 2.2, 7); }
        else D.arrow(g, xa, ya, xa, yb, col, 2.2, 7);
      }
      if (f.end) {
        banner(z, 250, f.res === 'ok' ? (C.legit ? 'Allowed, only through the DMZ' : 'Blocked at the IT/OT boundary') : f.res === 'bad' ? 'Reached the plant floor unchecked' : 'Works, but with no control point', f.res === 'ok' ? true : f.res === 'bad' ? false : undefined);
        face(z, z.W - 32, 308, 13, f.res === 'bad' ? 'sad' : 'happy');
      }
    }
  });
})();

/* =====================================================================================================
   Cloud 2.3  A password table is copied: how much does the storage method protect?
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, banner } = CYP;
  const { gate } = EHZ;
  const M = {
    plain: { label: 'Plain text', ex: 'Sunshine1' },
    enc: { label: 'Encrypted with one key (ECB), like Adobe in 2013', ex: '3DES-ECB(key, Sunshine1)' },
    sha1: { label: 'Fast hash, no salt (SHA-1), like LinkedIn in 2012', ex: 'SHA1(Sunshine1)' },
    salted: { label: 'Fast hash with a unique salt (SHA-256)', ex: 'SHA256(salt + Sunshine1)' },
    argon: { label: 'Argon2id with a unique salt', ex: 'Argon2id(salt, Sunshine1, 19 MiB, t=2)' }
  };
  const CHECKS = ['Read at once', 'Same passwords stand out', 'Precomputed tables', 'Fast guessing'];
  const R = {
    plain: [['bad', 'Yes.', 'Every password is right there to read.'], ['bad', 'Yes.', 'Identical passwords are identical text.'], ['bad', 'Not even needed.', 'Nothing to look up.'], ['bad', 'Not even needed.', 'Nothing to guess.']],
    enc: [['ask', 'Only with the key.', 'Encryption can be reversed. If the key sits on the same servers, it is often taken too.'], ['bad', 'Yes.', 'ECB mode turns the same password into the same ciphertext, so popular passwords stand out, and hints give them away.'], ['ok', 'No.', 'Tables of hashes do not match encrypted values.'], ['ask', 'Not needed if the key leaks.', 'With the key, every password comes back at once.']],
    sha1: [['ok', 'No.', 'A hash cannot be turned back directly.'], ['bad', 'Yes.', 'No salt, so everyone with the same password has the same hash.'], ['bad', 'Yes.', 'Huge precomputed lists of hashes of common passwords match instantly.'], ['bad', 'Very fast.', 'A graphics card can try billions of SHA-1 guesses per second.']],
    salted: [['ok', 'No.', 'Still a one way hash.'], ['ok', 'No.', 'Each user has a unique random salt, so equal passwords give different hashes.'], ['ok', 'No.', 'Salts make precomputed tables useless.'], ['bad', 'Still fast.', 'Each guess is cheap, so weak passwords still fall quickly.']],
    argon: [['ok', 'No.', 'One way.'], ['ok', 'No.', 'Unique salts.'], ['ok', 'No.', 'Salts defeat tables.'], ['ok', 'Slow on purpose.', 'Each guess needs real time and memory, so guessing at scale becomes very expensive. OWASP recommends Argon2id.']]
  };
  trace('ehcrypto', {
    title: 'A password table is copied: how much does the storage method protect?',
    sub: 'Assume the worst: someone copies the user table. Choose how the site stored passwords and see which problems remain. Green means the method defends, orange means it depends on a key staying secret, red means it fails.',
    W: 660, H: 330,
    params: [{ k: 'm', label: 'How passwords were stored', type: 'select', v: 'sha1', opts: Object.entries(M).map(([k, v]) => [k, v.label]) }],
    tips: [
      { t: 'Play the unsalted SHA-1 hashes. Hashing alone is not enough: no salt and high speed leave most passwords exposed.', play: true },
      { t: 'Switch to encrypted with one key. Encryption is reversible, and ECB reveals which users share a password.', set: { m: 'enc' }, play: true },
      { t: 'Choose Argon2id. Every check turns green. This is what password storage should look like today.', set: { m: 'argon' }, play: true }
    ],
    frames(p) {
      const m = M[p.m] ? p.m : 'sha1', res = [];
      const fr = [{ m, res: [], say: `Stored as <code>${M[m].ex}</code>. The table has just been copied.` }];
      R[m].forEach(([st, note, say], i) => { res.push([st, note]); fr.push({ m, res: res.slice(), say: `${CHECKS[i]}: ${say}` }); });
      const bad = res.filter(r => r[0] !== 'ok').length;
      fr.push({ m, res: res.slice(), end: true, bad, say: bad ? `${bad} of 4 problems are not solved. Move to Argon2id, scrypt or bcrypt with unique salts, and upgrade each user’s hash the next time they sign in.` : 'All four problems are handled. Pair it with MFA and checks against known breached passwords.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      MLZ.wrap(z.g, `Stored as: ${M[f.m].ex}`, 16, 24, z.W - 32, { s: 13, b: true, c: c.ink, lh: 16 });
      const w = 142, gap = 18, x0 = (z.W - (4 * w + 3 * gap)) / 2;
      CHECKS.forEach((t, i) => { const r = f.res[i]; gate(z, x0 + i * (w + gap), 48, w, 116, t, r ? r[1] : 'Waiting.', r ? r[0] : ''); });
      if (f.end) {
        banner(z, 236, f.bad ? `${f.bad} of 4 problems not solved` : 'Stored the way OWASP recommends', !f.bad);
        face(z, z.W - 32, 296, 13, f.bad ? 'sad' : 'happy');
      }
    }
  });
})();

/* =====================================================================================================
   Purple 1.1  One purple test, two rounds: what did the defences see?
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, banner, party } = CYP;
  const { gate } = EHZ;
  const STAGES = ['Blocked', 'Logged', 'Alerted', 'Handled'];
  const TESTS = {
    admin: { label: 'A new local admin account is created (T1136.001)',
      r1: [['ask', 'Allowed.', 'Admins may create accounts, so blocking is not expected here.'], ['ok', 'Event 4720.', 'Windows recorded the new account and the SIEM received it.'], ['bad', 'No alert.', 'No rule looked at new local admins on servers.'], ['', 'Not reached.', 'Nobody was told, so nobody acted.']],
      r2: [['ask', 'Allowed.', 'Still allowed, by design.'], ['ok', 'Event 4720.', 'Logged as before.'], ['ok', 'Alert in 1 min.', 'A new Sigma rule alerts when a local admin is added outside a change window.'], ['ok', 'Ticket checked.', 'The analyst matched it to the test ticket within 10 minutes.']] },
    task: { label: 'A scheduled task is created for persistence (T1053.005)',
      r1: [['ask', 'Allowed.', 'Many tools create tasks, so it is not blocked.'], ['bad', 'Not collected.', 'Task creation events were not forwarded to the SIEM.'], ['bad', 'No alert.', 'Without the log, no rule can fire.'], ['', 'Not reached.', 'Nothing to handle.']],
      r2: [['ask', 'Allowed.', 'Still allowed.'], ['ok', 'Event 4698.', 'Task creation events are now forwarded.'], ['ok', 'Alert in 2 min.', 'A rule flags tasks that run from user folders.'], ['ok', 'Triaged.', 'The analyst confirmed the harmless test task and closed it.']] },
    rename: { label: 'Many test files are renamed quickly (T1486 signal)',
      r1: [['bad', 'Not blocked.', 'No automatic action was set for mass renames.'], ['ok', 'Logged.', 'EDR recorded every rename.'], ['ok', 'Alert in 1 min.', 'The EDR mass rename rule fired.'], ['bad', '40 min to act.', 'The alert sat in a shared queue, and isolation took 40 minutes.']],
      r2: [['ok', 'Auto isolated.', 'EDR now isolates the test host automatically after 200 renames in a minute.'], ['ok', 'Logged.', 'As before.'], ['ok', 'Alert in 1 min.', 'As before.'], ['ok', 'Paged at once.', 'High severity alerts now page the on call analyst.']] }
  };
  trace('ehpurple', {
    title: 'One purple test, two rounds: what did the defences see?',
    sub: 'In a purple exercise, both teams sit together. A harmless, agreed test copies one behaviour of a real attack, and everyone watches four questions: was it blocked, logged, alerted on and handled? Then the blue team improves, and the test runs again.',
    W: 660, H: 330,
    params: [
      { k: 't', label: 'Test', type: 'select', v: 'task', opts: Object.entries(TESTS).map(([k, v]) => [k, v.label]) },
      { k: 'r', label: 'Round', type: 'select', v: 'r1', opts: [['r1', 'Round 1: before tuning'], ['r2', 'Round 2: after the fixes']] }
    ],
    tips: [
      { t: 'Play the scheduled task test in round 1. The log never reached the SIEM, so nothing further could happen.', play: true },
      { t: 'Switch to round 2. One forwarding fix and one rule turn logged, alerted and handled green. Blocking stays orange, because admins create tasks every day.', set: { r: 'r2' }, play: true },
      { t: 'Try the file rename test in round 1. Detection worked, but people were slow. Purple work fixes process as well as rules.', set: { t: 'rename', r: 'r1' }, play: true }
    ],
    frames(p) {
      const t = TESTS[p.t] ? p.t : 'task', r = p.r === 'r2' ? 'r2' : 'r1', T = TESTS[t], res = [];
      const fr = [{ t, r, res: [], say: `${r === 'r1' ? 'Round 1' : 'Round 2'}: the red team runs the agreed, harmless test <b>${T.label}</b> on a test machine, and tells the blue team the time.` }];
      T[r].forEach(([st, note, say], i) => { res.push([st, note]); fr.push({ t, r, res: res.slice(), say: `${STAGES[i]}? ${say}` }); });
      const gaps = res.filter(x => x[0] === 'bad' || x[0] === '').length;
      fr.push({ t, r, res: res.slice(), end: true, gaps, say: gaps ? `${gaps} gap${gaps > 1 ? 's' : ''} found. Each becomes a fix with an owner, and the test is run again after the fix.` : 'No gaps. The result is recorded as evidence, and the test joins the regular regression set.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      MLZ.wrap(z.g, `${TESTS[f.t].label}  ·  ${f.r === 'r1' ? 'round 1' : 'round 2'}`, 16, 24, z.W - 32, { s: 13, b: true, c: c.ink, lh: 16 });
      const w = 142, gap = 18, x0 = (z.W - (4 * w + 3 * gap)) / 2;
      STAGES.forEach((s, i) => {
        const r = f.res[i];
        gate(z, x0 + i * (w + gap), 48, w, 116, s, r ? r[1] : 'Waiting.', r ? r[0] : '');
        if (i < 3) D.arrow(z.g, x0 + i * (w + gap) + w + 1, 106, x0 + (i + 1) * (w + gap) - 1, 106, c.ink2, 1.5, 5);
      });
      if (f.end) {
        banner(z, 236, f.gaps ? `${f.gaps} gap${f.gaps > 1 ? 's' : ''} to fix, then test again` : 'Every stage worked', !f.gaps);
        if (f.gaps) face(z, z.W - 32, 296, 13, 'sad'); else party(z, 20, 278, z.W - 40, 20, 5);
      }
    }
  });
})();

/* =====================================================================================================
   Purple 1.2  Which vulnerabilities first? Severity alone versus risk based priority
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, banner, tint } = CYP;
  /* id, CVSS, EPSS, in KEV (known exploited), internet facing */
  const V = [['A', 9.8, 0.02, false, false], ['B', 9.1, 0.004, false, true], ['C', 8.8, 0.94, true, true], ['D', 7.5, 0.001, false, false],
             ['E', 7.2, 0.03, false, false], ['F', 6.5, 0.71, true, true], ['G', 5.3, 0.002, false, false], ['H', 4.3, 0.15, false, true]];
  const METH = { cvss: 'Fix every CVSS 7.0 or higher first', risk: 'Fix known exploited (KEV) or likely (EPSS 10% or more) on exposed systems first' };
  const pick = (m, v) => m === 'cvss' ? v[1] >= 7 : (v[3] || v[2] >= 0.1) && v[4];
  trace('ehvuln', {
    title: 'Which vulnerabilities first? Severity alone versus risk based priority',
    sub: 'A scan found eight vulnerabilities. Each dot shows its CVSS severity (left to right) and its EPSS chance of being used by attackers in the next 30 days (bottom to top). Red rings mark ones already on CISA’s Known Exploited Vulnerabilities list. Choose a rule for what to fix first.',
    W: 660, H: 330,
    params: [{ k: 'm', label: 'Rule for the first fixes', type: 'select', v: 'cvss', opts: Object.entries(METH) }],
    tips: [
      { t: 'Play the CVSS rule. Five items go to the top, yet F, already used by attackers, waits because its score is 6.5.', play: true },
      { t: 'Switch to the risk rule. Fewer items, and both known exploited ones are covered. Fix the rest on the normal schedule.', set: { m: 'risk' }, play: true }
    ],
    frames(p) {
      const m = METH[p.m] ? p.m : 'cvss';
      const chosen = V.filter(v => pick(m, v)).map(v => v[0]);
      const missed = V.filter(v => v[3] && !pick(m, v)).map(v => v[0]);
      return [
        { m, n: 0, say: 'Eight findings from this week’s scan. Bigger CVSS means more severe on paper. Higher EPSS means attackers are more likely to use it soon.' },
        { m, n: 1, say: 'Two of them, C and F, are on the KEV list: they are being used in real attacks right now.' },
        { m, n: 2, chosen, say: `Rule: ${METH[m].toLowerCase()}. First fixes: <b>${chosen.join(', ')}</b> (${chosen.length} item${chosen.length > 1 ? 's' : ''}).` },
        { m, n: 3, chosen, missed, end: true, say: missed.length ? `Known exploited but not in the first batch: <b>${missed.join(', ')}</b>. Severity alone can hide the bugs attackers actually use.` : `Every known exploited item is in the first batch, with ${chosen.length} fixes instead of ${V.filter(v => v[1] >= 7).length}. The others still get fixed, on the normal schedule.` }
      ];
    },
    paint(z, f) {
      const g = z.g, c = z.col, x0 = 56, x1 = 400, y0 = 214, y1 = 26;
      const X = s => x0 + (s / 10) * (x1 - x0), Y = e => y0 - Math.sqrt(e) * (y0 - y1);
      D.line(g, x0, y0, x1, y0, c.ink2, 1.2); D.line(g, x0, y0, x0, y1, c.ink2, 1.2);
      [0, 4, 7, 9, 10].forEach(s => D.text(g, String(s), X(s), y0 + 14, { a: 'center', s: 10, c: c.ink2 }));
      [[0, '0'], [0.1, '10%'], [0.5, '50%'], [1, '100%']].forEach(([e, t]) => D.text(g, t, x0 - 6, Y(e) + 4, { a: 'right', s: 10, c: c.ink2 }));
      D.text(g, 'CVSS severity', (x0 + x1) / 2, y0 + 28, { a: 'center', s: 11, b: true, c: c.ink2 });
      D.text(g, 'EPSS', 14, y1 - 6, { s: 11, b: true, c: c.ink2 });
      if (f.m === 'cvss' && f.n >= 2) MLZ.rr(g, X(7), y1, x1 - X(7), y0 - y1, 6, { fill: tint(z, 'blue', 0.12), stroke: c.line, dash: [4, 4] });
      if (f.m === 'risk' && f.n >= 2) MLZ.rr(g, x0, y1, x1 - x0, Y(0.1) - y1, 6, { fill: tint(z, 'blue', 0.12), stroke: c.line, dash: [4, 4] });
      V.forEach(v => {
        const x = X(v[1]), y = Y(v[2]), on = f.chosen && f.chosen.includes(v[0]);
        D.circle(g, x, y, 9, { fill: on ? c.green : c.surf, stroke: c.ink2 });
        if (f.n >= 1 && v[3]) D.circle(g, x, y, 13, { stroke: c.red, w: 2.2 });
        D.text(g, v[0], x, y + 4, { a: 'center', s: 10.5, b: true, c: on ? '#fff' : c.ink });
      });
      const lx = 430;
      D.text(g, 'ID  CVSS  EPSS   KEV  exposed', lx, 30, { s: 10.5, b: true, mono: true, c: c.ink2 });
      V.forEach((v, i) => {
        const on = f.chosen && f.chosen.includes(v[0]), miss = f.missed && f.missed.includes(v[0]);
        D.text(g, `${v[0]}   ${v[1].toFixed(1)}  ${(v[2] * 100).toFixed(1).padStart(4)}%  ${v[3] ? 'yes' : ' - '}  ${v[4] ? 'yes' : ' - '}`, lx, 50 + i * 20, { s: 10.5, mono: true, b: on || miss, c: miss ? c.red : on ? c.green : c.ink });
      });
      if (f.end) {
        banner(z, 250, f.missed.length ? `${f.chosen.length} first fixes, ${f.missed.length} exploited bug missed` : `${f.chosen.length} first fixes, every exploited bug covered`, !f.missed.length);
        face(z, z.W - 32, 308, 12, f.missed.length ? 'sad' : 'happy');
      }
    }
  });
})();

/* =====================================================================================================
   Purple 2.1  A stranger finds a bug in your site: what happens next?
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, banner } = CYP;
  const { gate } = EHZ;
  const STAGES = ['Find a contact', 'Safe to report', 'Triage', 'Fix and credit'];
  const P = {
    none: { label: 'No policy, no security.txt', r: [
      ['bad', 'No contact.', 'The researcher tries the help desk and a social media account. Nobody knows what to do with the message.'],
      ['bad', 'No promise.', 'With no written promise of good faith treatment, the researcher worries about legal trouble and stops trying.'],
      ['', 'Not reached.', 'The report never reaches anyone who can judge it.'],
      ['bad', 'Learned too late.', 'Weeks later the company hears about the bug from a news article or, worse, from an attacker.']] },
    vdp: { label: 'Vulnerability disclosure policy and security.txt', r: [
      ['ok', 'security.txt', 'The file at /.well-known/security.txt gives an email address and a link to the policy.'],
      ['ok', 'Safe harbour.', 'The policy says good faith research within its rules will not be pursued legally, and lists what is in scope.'],
      ['ok', 'Reply in 2 days.', 'The security team confirms receipt, reproduces the bug safely and rates it with CVSS.'],
      ['ok', 'Fixed in 30 days.', 'The fix ships, the researcher is thanked by name if they wish, and a short advisory is published together.']] },
    bounty: { label: 'Bug bounty programme on a platform', r: [
      ['ok', 'Platform page.', 'The programme page on a bug bounty platform lists scope, rules and rewards.'],
      ['ok', 'Safe harbour.', 'The rules include safe harbour, and the platform handles identity and payment.'],
      ['ask', 'Busy queue.', 'Rewards attract many reports, including duplicates and low quality ones, so triage needs real staff time.'],
      ['ok', 'Fixed and paid.', 'The valid report is fixed, rewarded by severity and disclosed with the researcher’s agreement.']] }
  };
  trace('ehdisclose', {
    title: 'A stranger finds a bug in your site: what happens next?',
    sub: 'Security researchers often find bugs without being asked. Whether that becomes a quiet fix or a public problem depends on what the organisation set up beforehand. Choose a setup.',
    W: 660, H: 330,
    params: [{ k: 'p', label: 'What the organisation has', type: 'select', v: 'none', opts: Object.entries(P).map(([k, v]) => [k, v.label]) }],
    tips: [
      { t: 'Play with no policy. A helpful person cannot find anyone to tell, and the organisation learns last.', play: true },
      { t: 'Switch to a disclosure policy. One small text file and one web page change everything.', set: { p: 'vdp' }, play: true },
      { t: 'Try a bug bounty. It brings more eyes and more reports, so it only helps if triage and fixing keep up.', set: { p: 'bounty' }, play: true }
    ],
    frames(p) {
      const k = P[p.p] ? p.p : 'none', res = [];
      const fr = [{ k, res: [], say: `Setup: <b>${P[k].label}</b>. A researcher notices that one page of the site shows other customers’ order numbers.` }];
      P[k].r.forEach(([st, note, say], i) => { res.push([st, note]); fr.push({ k, res: res.slice(), say: `${STAGES[i]}: ${say}` }); });
      const bad = res.filter(r => r[0] === 'bad').length;
      fr.push({ k, res: res.slice(), end: true, bad, say: bad ? 'A friendly report turned into a public surprise. Publish a security.txt file and a short policy, even before any bounty.' : 'The bug was fixed quietly, the researcher was treated well, and customers were protected.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      MLZ.wrap(z.g, `Setup: ${P[f.k].label}`, 16, 24, z.W - 32, { s: 13, b: true, c: c.ink, lh: 16 });
      const w = 142, gap = 18, x0 = (z.W - (4 * w + 3 * gap)) / 2;
      STAGES.forEach((s, i) => {
        const r = f.res[i];
        gate(z, x0 + i * (w + gap), 48, w, 116, s, r ? r[1] : 'Waiting.', r ? r[0] : '');
        if (i < 3) D.arrow(z.g, x0 + i * (w + gap) + w + 1, 106, x0 + (i + 1) * (w + gap) - 1, 106, c.ink2, 1.5, 5);
      });
      if (f.end) {
        banner(z, 236, f.bad ? 'The organisation learned last' : 'Fixed before anyone was harmed', !f.bad);
        face(z, z.W - 32, 296, 13, f.bad ? 'sad' : 'happy');
      }
    }
  });
})();

/* =====================================================================================================
   Purple 2.2  Is this a good security metric? Four tests
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { face, banner } = CYP;
  const { gate } = EHZ;
  const TESTS = ['Tied to a goal', 'Measurable', 'Leads to action', 'Hard to game'];
  const M = {
    blocked: { label: 'Attacks blocked by the firewall this month', v: '1,284,551 blocked', r: [
      ['ask', 'Vague.', 'It sounds impressive, but which goal does it serve? Most of these are automated internet noise.'],
      ['ok', 'Easy to count.', 'The firewall counts it for you.'],
      ['bad', 'No action.', 'Up or down, nobody knows what to do differently. Did the risk change, or just the internet’s weather?'],
      ['bad', 'Easy to inflate.', 'Log more noise and the number goes up. It rewards the wrong behaviour.']] },
    tickets: { label: 'Number of security tickets closed', v: '412 closed', r: [
      ['ask', 'Partly.', 'It shows activity, not whether the important things were fixed.'],
      ['ok', 'Counted.', 'The ticket system counts it.'],
      ['ask', 'Unclear.', 'A drop might mean less work or a slower team. You cannot tell.'],
      ['bad', 'Gameable.', 'Splitting tickets or closing easy ones raises the number.']] },
    mfa: { label: 'Share of admin accounts protected by phishing resistant MFA', v: '86% of 140 admins', r: [
      ['ok', 'Clear goal.', 'Admin takeover is a top risk, and this control directly reduces it.'],
      ['ok', 'Exact.', 'The identity system lists every admin and its sign in methods.'],
      ['ok', 'Clear action.', 'The 14% without it are named, so owners can be chased.'],
      ['ok', 'Hard to game.', 'The only way to raise it is to protect more admins.']] },
    kev: { label: 'Share of known exploited (KEV) findings fixed within deadline', v: '91% on time', r: [
      ['ok', 'Clear goal.', 'Known exploited bugs are how many breaches begin.'],
      ['ok', 'Exact.', 'Scanner, KEV list and tickets give the numbers.'],
      ['ok', 'Clear action.', 'Late items have owners and dates.'],
      ['ok', 'Hard to game.', 'Pair it with scan coverage, so hiding assets from the scanner does not help.']] }
  };
  trace('ehmetrics', {
    title: 'Is this a good security metric? Four tests',
    sub: 'Leaders decide with the numbers you give them. A good metric serves a goal, can be measured, tells someone what to do, and cannot be improved by cheating. Choose a metric and test it.',
    W: 660, H: 330,
    params: [{ k: 'm', label: 'Metric', type: 'select', v: 'blocked', opts: Object.entries(M).map(([k, v]) => [k, v.label]) }],
    tips: [
      { t: 'Play attacks blocked. A big number that changes nothing. This is called a vanity metric.', play: true },
      { t: 'Switch to MFA coverage for admins. It passes every test and points at the exact accounts to fix.', set: { m: 'mfa' }, play: true },
      { t: 'Try KEV fixes on time. Pair it with scan coverage so nobody can improve it by scanning less.', set: { m: 'kev' }, play: true }
    ],
    frames(p) {
      const k = M[p.m] ? p.m : 'blocked', res = [];
      const fr = [{ k, res: [], say: `Metric: <b>${M[k].label}</b>. This month: <code>${M[k].v}</code>.` }];
      M[k].r.forEach(([st, note, say], i) => { res.push([st, note]); fr.push({ k, res: res.slice(), say: `${TESTS[i]}? ${say}` }); });
      const pass = res.filter(r => r[0] === 'ok').length;
      fr.push({ k, res: res.slice(), end: true, pass, say: pass === 4 ? 'A good metric. Show it with a target and a trend, and name the owner of the gap.' : `Passes ${pass} of 4. Keep it on an operations screen if useful, but do not report it to leaders as a measure of security.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      MLZ.wrap(z.g, `${M[f.k].label}: ${M[f.k].v}`, 16, 24, z.W - 32, { s: 13, b: true, c: c.ink, lh: 16 });
      const w = 142, gap = 18, x0 = (z.W - (4 * w + 3 * gap)) / 2;
      TESTS.forEach((t, i) => { const r = f.res[i]; gate(z, x0 + i * (w + gap), 48, w, 116, t, r ? r[1] : 'Waiting.', r ? r[0] : ''); });
      if (f.end) {
        banner(z, 236, f.pass === 4 ? 'A metric worth reporting' : `Passes ${f.pass} of 4: a vanity or activity metric`, f.pass === 4);
        face(z, z.W - 32, 296, 13, f.pass === 4 ? 'happy' : 'sad');
      }
    }
  });
})();

/* =====================================================================================================
   Purple 2.3  Typical paths into defensive security roles
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, tint, party } = CYP;
  const PATHS = {
    student: { label: 'Student to SOC analyst', steps: [
      ['Foundations', 'Networking, Linux, Windows, how the web works', '3 to 6 months'],
      ['First certificate', 'CompTIA Security+ or ISC2 CC', '1 to 3 months'],
      ['Hands on', 'Home lab, SIEM practice, blue team labs, BTL1', '3 to 6 months'],
      ['SOC analyst', 'Triage alerts, write tickets, learn from seniors', 'first job']] },
    it: { label: 'IT support to SOC analyst', steps: [
      ['Use what you know', 'Accounts, devices, tickets, users: all useful', 'already done'],
      ['Security basics', 'Security+, then logging and SIEM courses', '2 to 4 months'],
      ['Show it', 'Lab write ups, SC-200 or CySA+, help with security tickets', '3 to 6 months'],
      ['SOC analyst', 'Often an internal move', 'next role']] },
    dev: { label: 'Developer to application security', steps: [
      ['Secure coding', 'OWASP Top 10, input handling, auth, secrets', '2 to 3 months'],
      ['Threat modelling', 'Design reviews, abuse cases, code review', '2 to 4 months'],
      ['Tooling', 'SAST, dependency and secret scans in CI, fixes with teams', '3 to 6 months'],
      ['AppSec engineer', 'Partner with developers on safe design', 'next role']] },
    ir: { label: 'SOC analyst to incident responder', steps: [
      ['Deeper triage', 'Lead investigations, write detections, mentor', '1 to 2 years'],
      ['IR skills', 'Forensics, memory and disk evidence, GCIH', '6 to 12 months'],
      ['Practise', 'Tabletops, purple exercises, real incident roles', 'ongoing'],
      ['Incident responder', 'Lead response, talk to legal and leaders', 'next role']] }
  };
  trace('ehcareer', {
    title: 'Typical paths into defensive security roles',
    sub: 'There is no single route into security, and these are typical paths rather than rules. Choose a starting point to see common steps, example certificates and rough times. Hands on practice and clear notes about what you learned count as much as certificates.',
    W: 660, H: 320,
    params: [{ k: 'p', label: 'Path', type: 'select', v: 'student', opts: Object.entries(PATHS).map(([k, v]) => [k, v.label]) }],
    tips: [
      { t: 'Play the student path. Foundations first: most SOC work is understanding normal systems so the odd ones stand out.', play: true },
      { t: 'Switch to IT support. Your current job already teaches half of what a SOC needs.', set: { p: 'it' }, play: true },
      { t: 'Try developer to AppSec. Developers who understand security are some of the most wanted people in the field.', set: { p: 'dev' }, play: true }
    ],
    frames(p) {
      const k = PATHS[p.p] ? p.p : 'student', S = PATHS[k].steps;
      const fr = [{ k, n: 0, say: `Path: <b>${PATHS[k].label}</b>.` }];
      S.forEach((s, i) => fr.push({ k, n: i + 1, say: `Step ${i + 1}, ${s[0]}: ${s[1]}. Typical time: ${s[2]}.` }));
      fr.push({ k, n: 4, end: true, say: 'Keep notes of everything you build and learn. A short public write up of a lab often opens more doors than a certificate alone.' });
      return fr;
    },
    paint(z, f) {
      const g = z.g, c = z.col, S = PATHS[f.k].steps, w = 146, gap = 12, x0 = (z.W - (4 * w + 3 * gap)) / 2;
      D.text(g, PATHS[f.k].label, 16, 24, { s: 13, b: true, c: c.ink });
      S.forEach((s, i) => {
        const x = x0 + i * (w + gap), y = 150 - i * 30, on = i < f.n;
        MLZ.rr(g, x, y, w, 96, 10, { fill: on ? tint(z, i === 3 ? 'green' : 'blue', i === 3 ? 0.4 : 0.22) : c.surf, stroke: c.line });
        D.text(g, `${i + 1}. ${s[0]}`, x + 8, y + 18, { s: MLZ.fit(g, `${i + 1}. ${s[0]}`, w - 16, 12.5, { b: true }), b: true, c: c.ink });
        if (on) { MLZ.wrap(g, s[1], x + 8, y + 36, w - 16, { s: 10.5, c: c.ink2, lh: 13 }); D.text(g, s[2], x + 8, y + 88, { s: 10.5, b: true, c: c.ink }); }
        if (i < 3) D.arrow(g, x + w + 1, y + 52, x + w + gap - 1, y + 24, c.ink2, 1.4, 4);
      });
      if (f.end) { banner(z, 262, `${PATHS[f.k].label}: one step at a time`, true); party(z, 20, 292, z.W - 40, 18, 9); }
    }
  });
})();
