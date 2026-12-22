/* ===== Forward Deployed Engineer, section 1: Role and the field, chapters 1.2 to 1.6 (the engagement life cycle,
   onsite work, stakeholders, saying no and negotiation, and writing). Animations built with CW.trace
   (assets/clearwhy.js) and the FDZ helpers (assets/fdwidgets.js). Chapter 1.1 keeps its animations in
   assets/fdw-role.js. ===== */

/* =====================================================================================================
   1.2  The phase board: move a customer problem through five gates, and loop back when a gate item is missing
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const PH = [
    ['scope', 'Scope', ['Owner and success measure agreed', 'Users shadowed onsite', 'Prototype runs on synthetic data']],
    ['validate', 'Validate', ['Eval set labelled by users', 'Pass rate meets the target', 'Real data access approved']],
    ['deliver', 'Deliver', ['Smallest end to end unit live', 'Demo to users and sponsor', 'Rollback plan tested']],
    ['handover', 'Hand over', ['Runbook written', 'Customer team trained', 'Support owner named']],
    ['general', 'Generalise', ['Field note sent to product', 'Reusable part named', 'Throwaway code marked']]
  ];
  const PRESET = {
    claims: 'Insurance claims sit in a queue for 9 days before anyone reads them',
    support: 'Support agents spend half their shift searching old tickets',
    stock: 'A made up retailer runs out of stock because orders are typed in by hand'
  };
  const skipOpts = [['none', 'Nothing, tick every gate item']];
  PH.forEach(([k, n, items]) => items.forEach((t, i) => skipOpts.push([k + ':' + i, n + ': ' + t])));
  CW.trace('fdengphase', {
    title: 'The phase board: five gates from problem to product',
    sub: 'Name a customer problem and choose a gate item to leave unticked. Each Step moves the problem one phase and checks that phase\u2019s gate. A missing item sends the work back with the reason.',
    ask: 'Your prototype dazzled the sponsor on Tuesday, but nobody has written down who owns support after you fly home. Is it ready to hand over?',
    rule: 'A PHASE ENDS ONLY WHEN EVERY GATE ITEM IS TRUE',
    take: f => f.some(x => x.loop) ? 'A gate that fails is good news found early. Go back, fix the one missing item, and pass the gate for real.' : 'Every gate passed, so the problem moved from a first meeting to a product lesson. Each gate is a short list you can check in a minute.',
    W: 660, H: 400,
    params: [
      { k: 'pick', label: 'Example problem', type: 'select', v: 'claims', opts: Object.entries(PRESET).concat([['mine', 'My own problem']]) },
      { k: 'what', label: 'The customer problem', type: 'text', v: PRESET.claims },
      { k: 'skip', label: 'Leave this gate item unticked', type: 'select', v: 'handover:2', opts: skipOpts }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) z.set({ what: PRESET[z.p.pick] });
      else if (k === 'what' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the default. The handover gate has no support owner, so it loops back.', play: true },
      { t: 'Tick everything and watch a clean run through all five gates.', set: { skip: 'none' }, play: true },
      { t: 'Leave the eval set unlabelled. Validation cannot pass without it.', set: { skip: 'validate:0' }, play: true }
    ],
    code: {
      python: `def check_gates(gates, done):
@l      for phase, items in gates.items():
@m          missing = [i for i in items if i not in done]
@f          if missing:
@r              return phase, missing   # go back and fix
@p          print(phase, "gate passed")
@e      return None, []`,
      typescript: `function checkGates(gates: Record<string, string[]>, done: Set<string>): string[] {
@l   for (const [phase, items] of Object.entries(gates)) {
@m     const missing = items.filter((i) => !done.has(i));
@f     if (missing.length > 0) {
@r       return [phase, ...missing]; // go back and fix
    }
@p     console.log(phase, "gate passed");
  }
@e   return [];
}`
    },
    frames(p) {
      if (FDZ.words(p.what).length < 3) throw new Error('Describe the customer problem in a few words.');
      const [sk, si] = p.skip === 'none' ? ['', -1] : [p.skip.split(':')[0], +p.skip.split(':')[1]];
      const fr = [{ ph: 0, at: -1, say: `The problem: <b>${FDZ.esc(p.what)}</b>. It starts at the first gate.` }];
      PH.forEach(([k, n, items], i) => {
        if (k === sk) {
          fr.push({ ph: i + 1, at: i, fail: true, loop: true, say: `<b>${n}</b>: the gate checks ${items.length} items and one is missing: <b>${items[si]}</b>. The gate fails, so the work stays in ${n}.`, calc: `${n.toLowerCase()} gate: ${items.length - 1} of ${items.length} \u2717`, line: ['m', 'f', 'r'] });
          fr.push({ ph: i + 1.5, at: i, loop: true, say: `Loop back inside ${n}: do the missing item, then check the gate again. All ${items.length} items are true now.`, calc: `${n.toLowerCase()} gate: ${items.length} of ${items.length} \u2713 (after the fix)`, line: ['l', 'p'] });
        } else {
          fr.push({ ph: i + 1, at: i, say: `<b>${n}</b>: ${items.map(t => t.toLowerCase()).join(', ')}. All ${items.length} items are true, so the gate passes.`, calc: `${n.toLowerCase()} gate: ${items.length} of ${items.length} \u2713`, line: ['m', 'p'] });
        }
      });
      fr.push({ ph: 7, at: 5, say: 'Every gate passed. The customer runs the system and the product team has the lesson.', calc: 'blocking items = none', line: 'e' });
      const looped = fr.some(x => x.loop);
      fr.forEach(f => { f.sk = sk; f.si = si; f.looped = looped; });
      return fr;
    },
    paint(z, f) {
      const c = z.col, p = z.p;
      FDZ.node(z, 16, 12, z.W - 32, 50, 'Customer problem', p.what, { on: true, col: 'accent' });
      const gap = 8, w = (z.W - 32 - gap * 4) / 5;
      PH.forEach(([k, n, items], i) => {
        const x = 16 + i * (w + gap);
        const reached = f.at >= i, now = f.at === i, failNow = now && f.fail;
        const done = f.at > i || (now && !f.fail);
        const colr = failNow ? 'red' : done ? 'green' : 'accent';
        FDZ.node(z, x, 76, w, 36, (i + 1) + '. ' + n, '', reached ? { on: now, col: colr } : { dim: true, dash: [5, 4] });
        items.forEach((t, j) => {
          const y = 120 + j * 74;
          if (!reached) { MLZ.rr(z.g, x, y, w, 66, 8, { fill: c.bg, stroke: c.line, w: 1, dash: [4, 4] }); return; }
          const miss = k === f.sk && j === f.si && failNow;
          const fixed = k === f.sk && j === f.si && !failNow;
          MLZ.rr(z.g, x, y, w, 66, 8, { fill: FDZ.tint(z, miss ? 'red' : 'green', miss ? 0.22 : 0.12), stroke: miss ? c.red : fixed ? FDZ.col(z, 'orange') : c.line, w: miss || fixed ? 2 : 1 });
          D.text(z.g, miss ? '\u2717' : '\u2713', x + 8, y + 17, { s: 13, b: true, c: miss ? c.red : FDZ.col(z, 'green') });
          MLZ.wrap(z.g, t, x + 22, y + 17, w - 28, { s: 11.5, c: c.ink, lh: 14.5 });
        });
        if (i < 4 && f.at > i) D.arrow(z.g, x + w + 1, 94, x + w + gap - 1, 94, c.ink2, 1.5);
      });
      if (f.fail) {
        const i = PH.findIndex(q => q[0] === f.sk), x = 16 + i * (w + gap);
        GAZ.pill(z, x + 4, 346, 'loop back', c.red, { s: 10.5 });
      }
      if (f.ph >= 7) FDZ.banner(z, f.looped ? 'Delivered, after one loop back' : 'Delivered, every gate passed first time', true);
    }
  });
})();

/* =====================================================================================================
   1.2  The autonomy ladder: how much may the AI system do on its own, given its eval pass rate and the harm
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  // an example policy for this course, not an industry standard: each rung needs a pass rate, and harm caps the rung
  const RUNGS = [
    ['advise', 'Advise', 'Shows a suggestion, a person does the work', 70],
    ['propose', 'Propose', 'Drafts the change, a person approves each one', 85],
    ['sandbox', 'Act in a sandbox', 'Acts on a copy, a person reviews the batch', 95],
    ['live', 'Act live', 'Acts on real systems, people watch the logs', 99]
  ];
  const HARM = { low: ['Low, a wrong answer is annoying', 3], medium: ['Medium, costs money or time to fix', 2], high: ['High, hurts a customer or breaks a rule', 1], critical: ['Critical, safety or health at stake', 0] };
  const PRESET = {
    tags: ['Tag incoming support tickets by topic', 97, 'low'],
    refund: ['Approve small refunds under 50 dollars', 96, 'medium'],
    code: ['Open pull requests that fix failing tests', 91, 'medium'],
    dose: ['Suggest medicine doses to nurses', 99.5, 'critical']
  };
  function top(pass, harm) {
    let byPass = -1;
    RUNGS.forEach((r, i) => { if (pass >= r[3]) byPass = i; });
    const cap = HARM[harm][1];
    return { byPass, cap, safe: Math.min(byPass, cap) };
  }
  CW.trace('fdengladder', {
    title: 'The autonomy ladder: advise, propose, act',
    sub: 'Set the eval pass rate your system reached and how much harm a wrong action does. The trace checks each rung against the pass rate, applies the harm cap and shows the highest rung that is safe today.',
    ask: 'Your agent passes 96 of every 100 eval cases. Should it send refunds on its own, or draft them for a person to approve?',
    rule: 'SAFE RUNG = THE LOWER OF WHAT THE EVALS EARN AND WHAT THE HARM ALLOWS',
    take: f => { const l = f[f.length - 1]; return l.safe < 0 ? 'Below the first rung the system is not ready for users. Improve the evals first.' : `Autonomy is earned one rung at a time. Today the safe rung is ${RUNGS[l.safe][1].toLowerCase()}, and a better pass rate or lower harm is the only way up.`; },
    W: 660, H: 380,
    params: [
      { k: 'pick', label: 'Example task', type: 'select', v: 'refund', opts: Object.entries(PRESET).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own task']]) },
      { k: 'pass', label: 'Eval pass rate (percent)', min: 50, max: 100, step: 0.5, v: 96 },
      { k: 'harm', label: 'Harm when it is wrong', type: 'select', v: 'medium', opts: Object.entries(HARM).map(([k, t]) => [k, t[0]]) }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) { const t = PRESET[z.p.pick]; z.set({ pass: t[1], harm: t[2] }); }
      else if (k !== 'pick' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the refund task. The evals earn a sandbox, and medium harm allows it.', play: true },
      { t: 'Try ticket tagging. A high pass rate and low harm, but not quite 99 percent.', set: { pick: 'tags', pass: 97, harm: 'low' }, play: true },
      { t: 'Try medicine doses. The evals are excellent, yet critical harm caps it at advise.', set: { pick: 'dose', pass: 99.5, harm: 'critical' }, play: true }
    ],
    code: {
      python: `RUNGS = [("advise", 70), ("propose", 85), ("sandbox", 95), ("live", 99)]
HARM_CAP = {"low": 3, "medium": 2, "high": 1, "critical": 0}

def safe_rung(pass_rate, harm):
@e      earned = -1
@l      for i, (name, need) in enumerate(RUNGS):
@c          if pass_rate >= need:
@s              earned = i
@h      top = min(earned, HARM_CAP[harm])
@r      return RUNGS[top][0] if top >= 0 else "not ready"`,
      typescript: `const RUNGS: [string, number][] = [["advise", 70], ["propose", 85], ["sandbox", 95], ["live", 99]];
const HARM_CAP: Record<string, number> = { low: 3, medium: 2, high: 1, critical: 0 };

function safeRung(passRate: number, harm: string): string {
@e   let earned = -1;
@l   RUNGS.forEach(([name, need], i) => {
@c     if (passRate >= need) {
@s       earned = i;
    }
  });
@h   const top = Math.min(earned, HARM_CAP[harm]);
@r   return top >= 0 ? RUNGS[top][0] : "not ready";
}`
    },
    frames(p) {
      if (!(p.pass >= 0 && p.pass <= 100)) throw new Error('The pass rate must be between 0 and 100.');
      const t = top(p.pass, p.harm);
      const name = PRESET[p.pick] ? PRESET[p.pick][0] : 'Your own task';
      const fr = [{ ph: 0, n: -1, say: `The task: <b>${FDZ.esc(name)}</b>. Its evals pass <b>${p.pass} percent</b> of cases.` }];
      RUNGS.forEach((r, i) => {
        const ok = p.pass >= r[3];
        fr.push({ ph: 1, n: i, say: `Rung ${i + 1}, <b>${r[1].toLowerCase()}</b>, needs ${r[3]} percent. ${ok ? 'The evals earn it.' : 'The evals fall short, so the climb stops here.'}`, calc: `${p.pass} ${ok ? '\u2265' : '<'} ${r[3]} \u2192 ${ok ? 'earned' : 'not earned'}`, line: ok ? ['c', 's'] : 'c' });
        if (!ok) return;
      });
      // stop listing rungs after the first one that fails
      const firstFail = RUNGS.findIndex(r => p.pass < r[3]);
      const out = firstFail < 0 ? fr : fr.slice(0, firstFail + 2);
      out.push({ ph: 2, n: 4, say: `Harm check: <b>${HARM[p.harm][0]}</b>. That caps the system at ${t.cap < 0 ? 'nothing' : 'rung ' + (t.cap + 1) + ', ' + RUNGS[t.cap][1].toLowerCase()}.`, calc: `cap = rung ${t.cap + 1}`, line: 'h' });
      out.push({ ph: 3, n: 5, say: t.safe < 0 ? '<b>Not ready</b>. The evals do not reach even the advise rung, so keep it with the build team.' : `The safe rung is the lower of the two: <b>${RUNGS[t.safe][1]}</b>. ${RUNGS[t.safe][2]}.`, calc: `min(${t.byPass + 1}, ${t.cap + 1}) = ${t.safe + 1}`, line: 'r' });
      out.forEach(f => Object.assign(f, t));
      return out;
    },
    paint(z, f) {
      const c = z.col, p = z.p;
      const X = 24, W = 330, RH = 62, Y0 = 36;
      D.text(z.g, 'The ladder (an example policy)', X, 22, { s: 12, b: true, c: c.ink2 });
      RUNGS.forEach((_, k) => {
        const i = 3 - k, r = RUNGS[i], y = Y0 + k * (RH + 8);
        const seen = f.n >= i || f.ph >= 2;
        const earned = seen && p.pass >= r[3] && (f.ph >= 1);
        const capped = f.ph >= 2 && i > f.cap;
        const safe = f.ph >= 3 && i === f.safe;
        const col = safe ? 'green' : capped && earned ? 'orange' : earned ? 'accent' : 'red';
        if (!seen) { FDZ.node(z, X, y, W, RH, (i + 1) + '. ' + r[1], 'needs ' + r[3] + ' percent', { dim: true, dash: [5, 4] }); return; }
        FDZ.node(z, X, y, W, RH, (i + 1) + '. ' + r[1], r[2], { on: safe || f.n === i, col, tag: earned ? (capped ? 'capped' : 'earned') : 'needs ' + r[3] });
      });
      const bx = 380, bw = z.W - bx - 16;
      FDZ.meter(z, bx, 40, bw, 'Pass rate', p.pass, 100, { lw: 74, col: 'accent', fmt: v => v + '%' });
      if (f.ph >= 2) {
        FDZ.node(z, bx, 74, bw, 74, 'Harm cap', HARM[p.harm][0], { on: f.ph === 2, col: 'orange' });
        if (f.cap >= 0 && f.cap < 3) {
          const y = Y0 + (3 - f.cap) * (RH + 8) - 5;
          D.line(z.g, X - 8, y, X + W + 8, y, FDZ.col(z, 'orange'), 2, [6, 4]);
        }
      }
      if (f.ph >= 3) {
        FDZ.node(z, bx, 162, bw, 104, f.safe < 0 ? 'Not ready' : 'Safe today: ' + RUNGS[f.safe][1], f.safe < 0 ? 'Raise the pass rate before any user sees it.' : 'Earned by evals: rung ' + (f.byPass + 1) + '. Allowed by harm: rung ' + (f.cap + 1) + '. Take the lower one.', { on: true, col: f.safe < 0 ? 'red' : 'green' });
        FDZ.banner(z, f.safe < 0 ? 'Not ready for users' : 'Highest safe rung: ' + RUNGS[f.safe][1], f.safe >= 0);
      }
    }
  });
})();

/* =====================================================================================================
   1.3  The first week onsite: fill five days, and grey out the work your access level does not allow yet
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const RANK = { none: 0, read: 1, full: 2 };
  const ACCESS = { none: 'None yet, guest badge only', read: 'Read only on a sample of real data', full: 'Full, a dev space and their repo' };
  const DAYS = [
    ['Mon', [['Kickoff with the sponsor', 'none'], ['Badge, laptop and accounts', 'none'], ['File every access request', 'none']]],
    ['Tue', [['Shadow three users at work', 'none'], ['Map the systems on a whiteboard', 'none'], ['Read real sample records', 'read']]],
    ['Wed', [['Prototype on synthetic data', 'none'], ['Query the real tables', 'read'], ['Deploy to a dev space', 'full']]],
    ['Thu', [['Show the prototype to users', 'none'], ['Run it on a real sample', 'read'], ['First commit in their repo', 'full']]],
    ['Fri', [['Write the week note', 'none'], ['Agree the success measure', 'none'], ['Demo on real data', 'read']]]
  ];
  const NEED = { read: 'needs read access', full: 'needs full access' };
  CW.trace('fdonsweek', {
    title: 'Your first week onsite',
    sub: 'Choose how many days you are onsite and what access you have. Each Step fills one day. Work your access does not allow yet is greyed out, and the week ends with a count of what was blocked.',
    ask: 'You land at a made up hospital on Monday with a guest badge and no data access. What can you still get done by Friday?',
    rule: 'DO EVERYTHING THAT NEEDS NO ACCESS, AND FILE THE ACCESS REQUESTS ON DAY ONE',
    take: f => { const l = f[f.length - 1]; return l.blocked ? `${l.blocked} pieces of work waited on access. Filing every request on day one and building on synthetic data keeps the week useful anyway.` : 'With access in place every planned piece of work ran. Access is usually the slowest thing in an engagement, so ask for it before you arrive.'; },
    W: 660, H: 390,
    params: [
      { k: 'days', label: 'Days onsite this week', min: 1, max: 5, v: 5 },
      { k: 'access', label: 'Access you have', type: 'select', v: 'none', opts: Object.entries(ACCESS) }
    ],
    tips: [
      { t: 'Play the default: five days, no access. Much still gets done.', play: true },
      { t: 'Give yourself read access and see what unlocks.', set: { access: 'read' }, play: true },
      { t: 'Only two days onsite with full access. Plan the rest remotely.', set: { days: 2, access: 'full' }, play: true }
    ],
    code: {
      python: `RANK = {"none": 0, "read": 1, "full": 2}

def plan_day(items, access):
@l      for name, needs in items:
@c          if RANK[needs] <= RANK[access]:
@d              print("do", name)
@b          else:
@g              print("blocked:", name, "needs", needs)`,
      typescript: `const RANK: Record<string, number> = { none: 0, read: 1, full: 2 };

function planDay(items: [string, string][], access: string): void {
@l   for (const [name, needs] of items) {
@c     if (RANK[needs] <= RANK[access]) {
@d       console.log("do", name);
@b     } else {
@g       console.log("blocked:", name, "needs", needs);
    }
  }
}`
    },
    frames(p) {
      const n = Math.round(p.days);
      if (!(n >= 1 && n <= 5)) throw new Error('Pick between 1 and 5 days onsite.');
      const fr = [{ ph: 0, d: -1, say: `You are onsite for <b>${n} day${n > 1 ? 's' : ''}</b> with this access: <b>${ACCESS[p.access]}</b>.` }];
      let done = 0, blocked = 0;
      DAYS.slice(0, n).forEach(([day, items], i) => {
        const ok = items.filter(([, nd]) => RANK[nd] <= RANK[p.access]);
        const no = items.filter(([, nd]) => RANK[nd] > RANK[p.access]);
        done += ok.length; blocked += no.length;
        fr.push({ ph: 1, d: i, say: `<b>${day}</b>: ${ok.map(x => x[0].toLowerCase()).join(', ')}.${no.length ? ` Blocked: ${no.map(x => x[0].toLowerCase() + ' (' + NEED[x[1]] + ')').join(', ')}.` : ''}`, calc: `${day}: ${ok.length} done, ${no.length} blocked`, line: no.length ? ['c', 'b', 'g'] : ['c', 'd'] });
      });
      fr.push({ ph: 2, d: n, say: `End of the week: <b>${done} done</b> and <b>${blocked} blocked</b>.${n < 5 ? ` The other ${5 - n} day${5 - n > 1 ? 's' : ''} run remotely, so plan calls for them.` : ''}`, calc: `done = ${done}, blocked = ${blocked}` });
      fr.forEach(f => { f.done = done; f.blocked = blocked; f.n = n; });
      return fr;
    },
    paint(z, f) {
      const c = z.col, p = z.p;
      D.text(z.g, 'Access: ' + ACCESS[p.access], 16, 22, { s: MLZ.fit(z.g, 'Access: ' + ACCESS[p.access], z.W - 32, 13, { b: true }), b: true, c: c.ink });
      const gap = 8, w = (z.W - 32 - gap * 4) / 5;
      DAYS.forEach(([day, items], i) => {
        const x = 16 + i * (w + gap), onsite = i < f.n, reached = f.d >= i;
        FDZ.node(z, x, 34, w, 34, day + (onsite ? ' onsite' : ' remote'), '', reached && onsite ? { on: f.d === i, col: 'accent' } : { dim: true, dash: [5, 4] });
        items.forEach(([t, nd], j) => {
          const y = 76 + j * 82;
          if (!reached || !onsite) { MLZ.rr(z.g, x, y, w, 74, 8, { fill: c.bg, stroke: c.line, w: 1, dash: [4, 4] }); return; }
          const ok = RANK[nd] <= RANK[p.access];
          MLZ.rr(z.g, x, y, w, 74, 8, { fill: ok ? FDZ.tint(z, 'green', 0.14) : c.bg, stroke: ok ? c.line : c.line, w: 1, dash: ok ? undefined : [3, 3] });
          MLZ.wrap(z.g, t, x + 8, y + 17, w - 16, { s: 11.5, b: ok, c: ok ? c.ink : c.ink2, lh: 14.5 });
          if (!ok) D.text(z.g, NEED[nd], x + 8, y + 66, { s: MLZ.fit(z.g, NEED[nd], w - 16, 10.5), c: c.red });
        });
      });
      if (f.ph >= 2) FDZ.banner(z, `${f.done} done, ${f.blocked} blocked by access`, f.blocked === 0);
    }
  });
})();

/* =====================================================================================================
   1.3  Ask, assume and label, or escalate: three moments in a scenario, with a trust meter and a speed meter
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const SCEN = {
    hospital: ['A made up hospital, discharge planning', [
      ['The export has a date column with no time zone.', 'low'],
      ['Two ward managers define a late discharge differently.', 'mid'],
      ['An admin offers to email you the full patient table to save time.', 'high']]],
    bank: ['A made up bank, payment alerts', [
      ['The API docs do not say how many records one page returns.', 'low'],
      ['Operations wants alerts in chat, compliance wants email.', 'mid'],
      ['A script you need would write to the live ledger table.', 'high']]]
  };
  const STAKES = { low: 'two way door', mid: 'meaning is unclear', high: 'one way door or a data rule' };
  // [trust change, speed change, why]
  const FX = {
    low: { ask: [1, -1, 'fine, but it costs a day for a choice you could undo'], assume: [1, 2, 'right call: pick, write the assumption down, move on'], escalate: [-1, -2, 'wastes a busy sponsor\u2019s time on a small choice'] },
    mid: { ask: [2, -1, 'right call: only the owner can say what the word means'], assume: [-1, 1, 'fast, but a wrong meaning breaks the numbers later'], escalate: [0, -2, 'slow, the owner could have answered directly'] },
    high: { ask: [1, -1, 'safe, as long as the answer comes from someone who owns the rule'], assume: [-4, 1, 'a one way door taken alone, trust drops sharply'], escalate: [2, -1, 'right call: the owner of the rule decides, in writing'] }
  };
  const CH = { ask: 'Ask', assume: 'Assume and label', escalate: 'Escalate' };
  const opts = Object.entries(CH);
  CW.trace('fdonsask', {
    title: 'Ask, assume and label, or escalate',
    sub: 'Pick a scenario and choose how you handle each of its three moments. Each Step plays one moment, moves the trust and speed meters, and the last Step explains the trade.',
    ask: 'Onsite you hit a question nobody answered in the kickoff. Do you stop and ask, make a sensible guess and write it down, or take it to the sponsor?',
    rule: 'TWO WAY DOOR: ASSUME AND LABEL. UNCLEAR MEANING: ASK THE OWNER. ONE WAY DOOR: ESCALATE',
    take: 'Match the move to the stakes. Guess and label the small things, ask about meaning, and escalate anything you cannot undo or any rule about data.',
    W: 660, H: 380,
    params: [
      { k: 'scen', label: 'Scenario', type: 'select', v: 'hospital', opts: Object.entries(SCEN).map(([k, s]) => [k, s[0]]) },
      { k: 'c0', label: 'Moment 1', type: 'select', v: 'assume', opts },
      { k: 'c1', label: 'Moment 2', type: 'select', v: 'ask', opts },
      { k: 'c2', label: 'Moment 3', type: 'select', v: 'escalate', opts }
    ],
    tips: [
      { t: 'Play the default choices, matched to the stakes.', play: true },
      { t: 'Assume everything, the fastest path. Watch trust at moment 3.', set: { c0: 'assume', c1: 'assume', c2: 'assume' }, play: true },
      { t: 'Escalate everything in the bank scenario. Safe, but slow.', set: { scen: 'bank', c0: 'escalate', c1: 'escalate', c2: 'escalate' }, play: true }
    ],
    code: {
      python: `FX = {"low": {"assume": (1, 2)}, "mid": {"ask": (2, -1)}, "high": {"escalate": (2, -1)}}  # and the rest

def play(moments, choices, trust=5, speed=5):
@l      for (text, stakes), choice in zip(moments, choices):
@f          dt, ds = FX[stakes][choice]
@t          trust = max(0, min(10, trust + dt))
@s          speed = max(0, min(10, speed + ds))
@r      return trust, speed`,
      typescript: `function play(moments: [string, string][], choices: string[], trust = 5, speed = 5): [number, number] {
@l   moments.forEach(([text, stakes], i) => {
@f     const [dt, ds] = FX[stakes][choices[i]];
@t     trust = Math.max(0, Math.min(10, trust + dt));
@s     speed = Math.max(0, Math.min(10, speed + ds));
  });
@r   return [trust, speed];
}`
    },
    frames(p) {
      const sc = SCEN[p.scen];
      if (!sc) throw new Error('Pick a scenario.');
      let trust = 5, speed = 5;
      const hist = [];
      const fr = [{ ph: 0, k: -1, trust, speed, hist: [], say: `<b>${sc[0]}</b>. Trust and speed both start at 5 of 10.` }];
      sc[1].forEach(([text, st], i) => {
        const ch = p['c' + i], [dt, ds, why] = FX[st][ch];
        trust = Math.max(0, Math.min(10, trust + dt)); speed = Math.max(0, Math.min(10, speed + ds));
        hist.push([ch, dt, ds]);
        fr.push({ ph: 1, k: i, trust, speed, hist: hist.slice(), say: `Moment ${i + 1}: ${text} It is a <b>${STAKES[st]}</b>. You chose <b>${CH[ch].toLowerCase()}</b>: ${why}.`, calc: `trust ${dt >= 0 ? '+' : '\u2212'}${Math.abs(dt)} = ${trust}, speed ${ds >= 0 ? '+' : '\u2212'}${Math.abs(ds)} = ${speed}`, line: ['f', 't', 's'] });
      });
      const best = sc[1].every(([, st], i) => p['c' + i] === { low: 'assume', mid: 'ask', high: 'escalate' }[st]);
      fr.push({ ph: 2, k: 3, trust, speed, hist, best, say: best ? `Every move matched its stakes. You end with trust <b>${trust}</b> and speed <b>${speed}</b>.` : `You end with trust <b>${trust}</b> and speed <b>${speed}</b>. The matched moves would be assume and label, ask, escalate.`, calc: `end: trust ${trust}, speed ${speed}`, line: 'r' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, p = z.p, sc = SCEN[p.scen];
      const gap = 10, w = (z.W - 32 - gap * 2) / 3;
      sc[1].forEach(([text, st], i) => {
        const x = 16 + i * (w + gap);
        if (f.k < i) { FDZ.node(z, x, 14, w, 150, 'Moment ' + (i + 1), 'waiting', { dim: true, dash: [5, 4] }); return; }
        const h = f.hist[i], good = p['c' + i] === { low: 'assume', mid: 'ask', high: 'escalate' }[st];
        FDZ.node(z, x, 14, w, 150, 'Moment ' + (i + 1), text, { on: f.k === i, col: st === 'high' ? 'red' : st === 'mid' ? 'orange' : 'green', tag: STAKES[st].split(' ')[0] === 'two' ? 'small' : st === 'mid' ? 'meaning' : 'big' });
        MLZ.rr(z.g, x + 8, 128, w - 16, 26, 7, { fill: good ? FDZ.tint(z, 'green', 0.3) : FDZ.tint(z, 'red', 0.25), stroke: good ? FDZ.col(z, 'green') : c.red, w: 1.4 });
        const lab = CH[h[0]] + (good ? ' \u2713' : ' \u2717');
        D.text(z.g, lab, x + w / 2, 145, { a: 'center', s: MLZ.fit(z.g, lab, w - 24, 12, { b: true }), b: true, c: c.ink });
      });
      FDZ.meter(z, 16, 184, z.W - 32, 'Trust', f.trust, 10, { lw: 70, col: 'green' });
      FDZ.meter(z, 16, 210, z.W - 32, 'Speed', f.speed, 10, { lw: 70, col: 'accent' });
      if (f.ph >= 2) {
        FDZ.node(z, 16, 244, z.W - 32, 84, f.best ? 'Matched to the stakes' : 'Some moves did not match the stakes', 'Small, undoable choices: assume and label. Unclear meaning: ask the owner. One way doors and data rules: escalate in writing.', { on: true, col: f.best ? 'green' : 'orange' });
        FDZ.banner(z, `Trust ${f.trust} of 10, speed ${f.speed} of 10`, f.best);
      }
    }
  });
})();

/* =====================================================================================================
   1.4  The power and interest grid: place each person, give each corner a strategy, flag high power with no owner
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const CAST = {
    hospital: ['A made up hospital, discharge planning', [
      ['Chief nursing officer', 'Sponsor', 9, 9, true], ['IT security lead', 'Gatekeeper', 8, 3, false],
      ['Ward nurses', 'Users', 3, 9, true], ['Finance director', 'Economic buyer', 8, 2, true]]],
    bank: ['A made up bank, payment alerts', [
      ['Head of operations', 'Sponsor', 9, 8, true], ['Compliance officer', 'Gatekeeper', 8, 4, true],
      ['Alert analysts', 'Users', 2, 9, true], ['Integrator lead', 'Systems integrator', 6, 7, false]]]
  };
  const STRAT = { mc: ['Manage closely', 'green'], ks: ['Keep satisfied', 'orange'], ki: ['Keep informed', 'accent'], mo: ['Monitor', 'purple'] };
  const strat = (p, i) => p >= 6 ? (i >= 6 ? 'mc' : 'ks') : (i >= 6 ? 'ki' : 'mo');
  CW.trace('fdstakegrid', {
    title: 'The power and interest grid',
    sub: 'Pick a customer and add one person of your own. Each Step places one person by power and interest, then the trace gives every corner its strategy and flags anyone with high power and no owner on your side.',
    ask: 'At a made up hospital the IT security lead rarely comes to meetings but can switch your system off. How much of your week do they get, and who on your team talks to them?',
    rule: 'POWER 6 OR MORE AND NO OWNER = A RISK YOU CANNOT SEE',
    take: f => { const l = f[f.length - 1]; return l.flag.length ? `${l.flag.join(' and ')} can block the work and nobody on your side owns the relationship. Name an owner this week.` : 'Every high power person has an owner. Keep the grid current, because power and interest change during an engagement.'; },
    W: 660, H: 400,
    params: [
      { k: 'cast', label: 'Customer', type: 'select', v: 'hospital', opts: Object.entries(CAST).map(([k, c]) => [k, c[0]]) },
      { k: 'who', label: 'Add a person (name or role)', type: 'text', v: 'Procurement lead' },
      { k: 'pw', label: 'Their power (0 to 10)', min: 0, max: 10, v: 6 },
      { k: 'it', label: 'Their interest (0 to 10)', min: 0, max: 10, v: 2 },
      { k: 'own', label: 'Someone on our side owns this relationship', type: 'check', v: false }
    ],
    tips: [
      { t: 'Play the hospital. Two people with power have no owner.', play: true },
      { t: 'Switch to the bank, where the systems integrator has power and no owner.', set: { cast: 'bank', who: 'Head of IT', pw: 7, it: 5, own: true }, play: true },
      { t: 'Add a keen user with little power and see the keep informed corner.', set: { who: 'Discharge coordinator', pw: 3, it: 8, own: true }, play: true }
    ],
    code: {
      python: `def strategy(power, interest):
@p      if power >= 6:
@a          return "manage closely" if interest >= 6 else "keep satisfied"
@b      return "keep informed" if interest >= 6 else "monitor"

def unowned(people):
@u      return [name for name, power, interest, owner in people if power >= 6 and not owner]`,
      typescript: `function strategy(power: number, interest: number): string {
@p   if (power >= 6) {
@a     return interest >= 6 ? "manage closely" : "keep satisfied";
  }
@b   return interest >= 6 ? "keep informed" : "monitor";
}

function unowned(people: [string, number, number, boolean][]): string[] {
@u   return people.filter(([, p, , owner]) => p >= 6 && !owner).map(([n]) => n);
}`
    },
    frames(p) {
      const c = CAST[p.cast];
      if (!c) throw new Error('Pick a customer.');
      const name = String(p.who || '').trim();
      if (FDZ.words(name).length < 1) throw new Error('Type the name or role of the person you want to add.');
      const ppl = c[1].map(x => x.slice()).concat([[name.slice(0, 40), 'Your person', Math.round(p.pw), Math.round(p.it), !!p.own]]);
      const fr = [{ ph: 0, k: -1, say: `<b>${c[0]}</b>. Five people to place: four from the account team\u2019s notes and one of your own.` }];
      ppl.forEach((x, i) => {
        fr.push({ ph: 1, k: i, say: `${i + 1}. <b>${FDZ.esc(x[0])}</b> (${x[1].toLowerCase()}): power ${x[2]}, interest ${x[3]}. ${x[2] >= 6 ? 'They can change the outcome.' : 'They cannot change the outcome alone.'}`, calc: `${i + 1}. power ${x[2]}, interest ${x[3]}`, line: 'p' });
      });
      const cnt = {};
      ppl.forEach(x => { const s = strat(x[2], x[3]); cnt[s] = (cnt[s] || 0) + 1; });
      fr.push({ ph: 2, k: 5, say: 'Each corner gets a strategy. ' + Object.entries(cnt).map(([s, n]) => `${STRAT[s][0]}: ${n}`).join(', ') + '.', calc: Object.entries(cnt).map(([s, n]) => `${STRAT[s][0].toLowerCase()} = ${n}`).join(', '), line: ['p', 'a', 'b'] });
      const flag = ppl.filter(x => x[2] >= 6 && !x[4]).map(x => x[0]);
      fr.push({ ph: 3, k: 5, say: flag.length ? `High power and no owner: <b>${flag.map(FDZ.esc).join(', ')}</b>. Name someone on your side to own each one.` : 'Every person with power 6 or more has an owner on your side.', calc: `unowned = ${flag.length}`, line: 'u' });
      fr.forEach(f => { f.ppl = ppl; f.flag = flag; });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      const X0 = 56, Y0 = 32, GW = 296, GH = 280;
      const X = v => X0 + v / 10 * GW, Y = v => Y0 + GH - v / 10 * GH;
      const qs = [['mc', 6, 10, 6, 10], ['ks', 0, 6, 6, 10], ['ki', 6, 10, 0, 6], ['mo', 0, 6, 0, 6]];
      qs.forEach(([k, i1, i2, p1, p2]) => {
        const on = f.ph >= 2;
        MLZ.rr(z.g, X(i1) + 1, Y(p2) + 1, X(i2) - X(i1) - 2, Y(p1) - Y(p2) - 2, 6, { fill: on ? FDZ.tint(z, STRAT[k][1], 0.16) : c.surf, stroke: c.line, w: 1 });
        // labels sit above the grid for the top corners and on the bottom edge for the lower ones, away from the dots
        if (on) { const t = STRAT[k][0]; D.text(z.g, t, (X(i1) + X(i2)) / 2, p2 === 10 ? Y0 - 8 : Y(0) - 8, { a: 'center', s: MLZ.fit(z.g, t, X(i2) - X(i1) - 10, 11.5, { b: true }), b: true, c: FDZ.col(z, STRAT[k][1]) }); }
      });
      D.arrow(z.g, X0, Y0 + GH, X0 + GW + 12, Y0 + GH, c.ink2, 1.5);
      D.arrow(z.g, X0, Y0 + GH, X0, Y0 - 8, c.ink2, 1.5);
      D.text(z.g, 'interest', X0 + GW / 2, Y0 + GH + 30, { a: 'center', s: 11.5, b: true, c: c.ink2 });
      z.g.save(); z.g.translate(X0 - 32, Y0 + GH / 2); z.g.rotate(-Math.PI / 2); D.text(z.g, 'power', 0, 0, { a: 'center', s: 11.5, b: true, c: c.ink2 }); z.g.restore();
      [0, 6, 10].forEach(v => { D.text(z.g, String(v), X(v), Y0 + GH + 15, { a: 'center', s: 10.5, c: c.ink2 }); D.text(z.g, String(v), X0 - 8, Y(v) + 4, { a: 'right', s: 10.5, c: c.ink2 }); });
      const seen = {};
      const bx = 376, bw = z.W - bx - 14;
      f.ppl.forEach((x, i) => {
        if (f.k < i) { FDZ.node(z, bx, 14 + i * 52, bw, 46, (i + 1) + '. waiting', '', { dim: true, dash: [5, 4] }); return; }
        const key = x[2] + ',' + x[3], off = (seen[key] = (seen[key] || 0) + 1) - 1;
        const px = X(x[3]) + off * 14, py = Y(x[2]) - off * 6;
        const bad = f.ph >= 3 && x[2] >= 6 && !x[4];
        z.g.save(); z.g.fillStyle = bad ? c.red : f.k === i ? FDZ.col(z, 'accent') : c.ink; z.g.beginPath(); z.g.arc(px, py, 10, 0, Math.PI * 2); z.g.fill(); z.g.restore();
        D.text(z.g, String(i + 1), px, py + 4, { a: 'center', s: 11, b: true, c: c.surf });
        const s = strat(x[2], x[3]);
        const body = x[1] + (f.ph >= 2 ? ': ' + STRAT[s][0].toLowerCase() : '');
        const tag = f.ph >= 3 && x[2] >= 6 ? (x[4] ? 'owner' : 'no owner') : undefined;
        FDZ.node(z, bx, 14 + i * 52, bw, 46, (i + 1) + '. ' + x[0], body, { on: f.k === i || bad, col: bad ? 'red' : f.ph >= 2 ? STRAT[s][1] : 'accent', tag, tagCol: bad ? 'red' : 'green', s: 11 });
      });
      if (f.ph >= 3) FDZ.banner(z, f.flag.length ? f.flag.length + ' with high power and no owner' : 'Every high power person has an owner', !f.flag.length);
    }
  });
})();

/* =====================================================================================================
   1.4  The escalation ladder: days blocked times impact decides how far up the news goes, and what each rung hears
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const WEIGHT = { low: ['Low, a small delay to a side task', 1], medium: ['Medium, a milestone date is at risk', 2], high: ['High, go live or data safety is at risk', 4] };
  const RUNGS = [
    ['The peer who owns the task', 0, (w, d) => `Hi, ${w} is still open. Is anything missing that I can send today?`],
    ['Their manager', 6, (w, d) => `${w} has been blocked for ${d} days and puts our next milestone at risk. Could you help find an owner this week? I told your colleague I would ask.`],
    ['The sponsor', 14, (w, d) => `Risk to the outcome: ${w}, blocked ${d} days. Options: A, wait and move the date. B, narrow the scope and keep it. I recommend B. Ask: a word to the owner by Friday.`],
    ['Your own leadership', 28, (w, d) => `For awareness: ${w}, blocked ${d} days, the sponsor is informed and has the options. I may need help at executive level next week.`]
  ];
  const PRESET = {
    fw: ['the firewall change for the model API', 2, 'medium'],
    data: ['data access for the eval set', 9, 'medium'],
    creds: ['production database credentials', 8, 'high'],
    font: ['a new font on the internal report', 10, 'low']
  };
  CW.trace('fdstakeesc', {
    title: 'The escalation ladder',
    sub: 'Describe what is blocked, for how long and how much it hurts. The trace scores it, then climbs one rung per Step and shows who is told and the message they get. It stops at the first rung the score does not reach.',
    ask: 'Your data access request has sat for nine days and the demo is in two weeks. Do you email the data owner again, their manager, or the sponsor?',
    rule: 'SCORE = DAYS BLOCKED \u00d7 IMPACT WEIGHT. CLIMB ONE RUNG AT A TIME, NEVER SKIP THE PEER',
    take: f => { const l = f[f.length - 1]; return `This blocker reaches ${l.top + 1} of 4 rungs. Every rung hears the same facts with options, and each person below is told before you go above them.`; },
    W: 660, H: 400,
    params: [
      { k: 'pick', label: 'Example blocker', type: 'select', v: 'data', opts: Object.entries(PRESET).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own blocker']]) },
      { k: 'what', label: 'What is blocked', type: 'text', v: PRESET.data[0] },
      { k: 'days', label: 'Days blocked', min: 0, max: 30, v: 9 },
      { k: 'imp', label: 'Impact', type: 'select', v: 'medium', opts: Object.entries(WEIGHT).map(([k, t]) => [k, t[0]]) }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) { const t = PRESET[z.p.pick]; z.set({ what: t[0], days: t[1], imp: t[2] }); }
      else if (k !== 'pick' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the data access blocker. Nine days at medium impact reaches the sponsor.', play: true },
      { t: 'Try the firewall change after 2 days. The peer is enough for now.', set: { pick: 'fw', what: PRESET.fw[0], days: 2, imp: 'medium' }, play: true },
      { t: 'Try production credentials at high impact. It climbs fast.', set: { pick: 'creds', what: PRESET.creds[0], days: 8, imp: 'high' }, play: true }
    ],
    code: {
      python: `RUNGS = [("peer", 0), ("their manager", 6), ("sponsor", 14), ("your leadership", 28)]
WEIGHT = {"low": 1, "medium": 2, "high": 4}

def climb(days, impact):
@s      score = days * WEIGHT[impact]
@l      for name, need in RUNGS:
@c          if score < need:
@x              break
@t          print("tell", name)
@r      return score`,
      typescript: `const RUNGS: [string, number][] = [["peer", 0], ["their manager", 6], ["sponsor", 14], ["your leadership", 28]];
const WEIGHT: Record<string, number> = { low: 1, medium: 2, high: 4 };

function climb(days: number, impact: string): number {
@s   const score = days * WEIGHT[impact];
@l   for (const [name, need] of RUNGS) {
@c     if (score < need) {
@x       break;
    }
@t     console.log("tell", name);
  }
@r   return score;
}`
    },
    frames(p) {
      const w = String(p.what || '').trim();
      if (FDZ.words(w).length < 2) throw new Error('Say what is blocked in a few words.');
      const d = Math.round(p.days), wt = WEIGHT[p.imp][1], score = d * wt;
      const fr = [{ ph: 0, n: -1, say: `Blocked: <b>${FDZ.esc(w)}</b>, for ${d} day${d === 1 ? '' : 's'}. Impact: ${WEIGHT[p.imp][0].toLowerCase()}.` }];
      fr.push({ ph: 1, n: -1, say: `Score the blocker: ${d} days times a weight of ${wt} gives <b>${score}</b>.`, calc: `score = ${d} \u00d7 ${wt} = ${score}`, line: 's' });
      let top = -1;
      for (let i = 0; i < RUNGS.length; i++) {
        const r = RUNGS[i];
        if (score < r[1]) {
          fr.push({ ph: 2, n: i, stop: true, say: `${r[0]} needs a score of ${r[1]}. ${score} is below it, so the climb stops. Keep working at the rung below and check again tomorrow.`, calc: `${score} < ${r[1]} \u2192 stop`, line: ['c', 'x'] });
          break;
        }
        top = i;
        fr.push({ ph: 2, n: i, say: `${r[0]} needs ${r[1]}. ${score} \u2265 ${r[1]}, so <b>tell ${r[0].toLowerCase()}</b>.`, calc: `${score} \u2265 ${r[1]} \u2192 tell ${r[0].toLowerCase()}`, line: ['c', 't'] });
      }
      fr.push({ ph: 3, n: 9, say: `Done. ${top + 1} rung${top ? 's' : ''} told, each with the same facts and the options.`, calc: `rungs told = ${top + 1}`, line: 'r' });
      fr.forEach(f => { f.top = top; f.score = score; f.d = d; f.w = w; });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      const X = 20, W = 300, RH = 62, Y0 = 30;
      D.text(z.g, 'The ladder', X, 20, { s: 12, b: true, c: c.ink2 });
      RUNGS.forEach((r, i) => {
        const y = Y0 + (3 - i) * (RH + 8);
        const reached = f.ph >= 2 && f.n >= i, told = reached && i <= f.top, stop = f.n === i && f.stop;
        if (!reached) { FDZ.node(z, X, y, W, RH, (i + 1) + '. ' + r[0], 'needs a score of ' + r[1], { dim: true, dash: [5, 4] }); return; }
        FDZ.node(z, X, y, W, RH, (i + 1) + '. ' + r[0], told ? 'Told: needs ' + r[1] + ', score ' + f.score : 'Not yet: needs ' + r[1], { on: f.n === i, col: told ? 'green' : 'red', tag: told ? 'told' : stop ? 'stop' : undefined, tagCol: told ? 'green' : 'red' });
      });
      const bx = 340, bw = z.W - bx - 14;
      if (f.ph >= 1) FDZ.meter(z, bx, 24, bw, 'Score', f.score, 40, { lw: 54, col: f.score >= 14 ? 'red' : f.score >= 6 ? 'orange' : 'accent' });
      const show = f.ph >= 3 ? f.top : f.ph === 2 && !f.stop ? f.n : f.ph === 2 ? f.top : -1;
      if (show >= 0) {
        FDZ.node(z, bx, 56, bw, 160, 'Message to ' + RUNGS[show][0].toLowerCase(), RUNGS[show][2](f.w, f.d), { on: true, col: show >= 2 ? 'orange' : 'accent', s: 12 });
      } else if (f.ph >= 1) {
        FDZ.node(z, bx, 56, bw, 160, 'Message', 'The first message always goes to the person who owns the task.', { dim: true, dash: [5, 4] });
      }
      if (f.ph >= 3) FDZ.banner(z, 'Escalated to: ' + RUNGS[Math.max(0, f.top)][0].toLowerCase(), f.top < 2);
    }
  });
})();

/* =====================================================================================================
   1.5  Thirteen days into nine: show the overload, then score four answers on delivery risk and trust
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const PRESET = {
    board: ['Board forecast, plus a supplier portal', 9, 7, 6],
    demo: ['Demo next week, plus a second language', 5, 4, 3],
    golive: ['Go live date, plus single sign on for a new team', 15, 10, 4]
  };
  const OPTS = [
    ['yes', 'Yes to everything by the date', 9],
    ['phase', 'Committed work now, new ask in phase 2', 8],
    ['date', 'Everything, but move the date', 6],
    ['cut', 'Everything by the date, skip tests and review', 3]
  ];
  function score(k, days, a, b, base) {
    const work = k === 'phase' ? a : k === 'cut' ? Math.round((a + b) * 0.7) : a + b;
    const win = k === 'date' ? a + b : days;
    const risk = Math.max(0, work - win) / win;
    return { work, win, risk, trust: Math.max(0, base - Math.round(10 * risk)) };
  }
  CW.trace('fdpushtrade', {
    title: 'Too much work for the days left: trade, do not concede',
    sub: 'Set the days left, the committed work and the new ask. Step 1 shows the overload. Each next Step scores one way to answer on delivery risk and trust, and the last Step picks the one to offer first.',
    ask: 'Nine working days before the board meeting, the forecast needs seven more and the customer now wants a supplier portal that takes six. Do you say yes?',
    rule: 'RISK = DAYS OVER / DAYS IN THE WINDOW. TRUST FALLS WITH EVERY BROKEN PROMISE',
    take: f => { const l = f[f.length - 1]; return `Offer first: ${l.best[1].toLowerCase()}. A named trade keeps the promise you already made and gives the customer a real choice.`; },
    W: 660, H: 400,
    params: [
      { k: 'pick', label: 'Example', type: 'select', v: 'board', opts: Object.entries(PRESET).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own case']]) },
      { k: 'days', label: 'Working days left', min: 2, max: 20, v: 9 },
      { k: 'a', label: 'Committed work (days)', min: 1, max: 20, v: 7 },
      { k: 'b', label: 'New ask (days)', min: 1, max: 15, v: 6 }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) { const t = PRESET[z.p.pick]; z.set({ days: t[1], a: t[2], b: t[3] }); }
      else if (k !== 'pick' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the board case: 13 days of work into 9.', play: true },
      { t: 'Try a go live with room to spare. Saying yes can be right.', set: { pick: 'golive', days: 15, a: 10, b: 4 }, play: true },
      { t: 'Make the committed work alone overflow the window.', set: { pick: 'mine', days: 6, a: 8, b: 3 }, play: true }
    ],
    code: {
      python: `def option(work, window, base):
@r      risk = max(0, work - window) / window
@t      trust = max(0, base - round(10 * risk))
@o      return risk, trust

@d  demand = committed + new_ask
@v  overload = max(0, demand - days_left)
@b  best = max(options, key=lambda o: (o.trust, -o.risk))`,
      typescript: `function option(work: number, windowDays: number, base: number): [number, number] {
@r   const risk = Math.max(0, work - windowDays) / windowDays;
@t   const trust = Math.max(0, base - Math.round(10 * risk));
@o   return [risk, trust];
}

@d const demand = committed + newAsk;
@v const overload = Math.max(0, demand - daysLeft);
@b const best = options.reduce((x, y) => (y.trust > x.trust || (y.trust === x.trust && y.risk < x.risk) ? y : x));`
    },
    frames(p) {
      const days = Math.round(p.days), a = Math.round(p.a), b = Math.round(p.b);
      if (!(days >= 1 && a >= 1 && b >= 1)) throw new Error('Days left and both pieces of work must be at least 1 day.');
      const over = Math.max(0, a + b - days);
      const fr = [{ ph: 0, n: -1, say: `${days} working days left. Committed work: ${a} days. New ask: ${b} days.` }];
      fr.push({ ph: 1, n: -1, say: over ? `Demand is ${a + b} days against ${days} days of capacity. <b>${over} days over</b>. A plain yes breaks a promise.` : `Demand is ${a + b} days against ${days}. <b>It fits</b>, so a yes can be honest here. Still check the options.`, calc: `overload = ${a} + ${b} \u2212 ${days} = ${a + b - days}${over ? '' : ' \u2192 0'}`, line: ['d', 'v'] });
      const res = OPTS.map(o => Object.assign({ k: o[0], name: o[1], base: o[2] }, score(o[0], days, a, b, o[2])));
      res.forEach((r, i) => {
        fr.push({ ph: 2, n: i, say: `<b>${r.name}</b>: ${r.work} days of work in a ${r.win} day window. Risk ${Math.round(r.risk * 100)} percent, trust ${r.trust} of 10.${r.k === 'cut' ? ' The hidden cost lands on users later.' : ''}`, calc: `${r.k}: risk ${Math.max(0, r.work - r.win)}/${r.win} = ${Math.round(r.risk * 100)}%, trust ${r.base} \u2212 ${Math.round(10 * r.risk)} = ${r.trust}`, line: ['r', 't'] });
      });
      const best = res.reduce((x, y) => (y.trust > x.trust || (y.trust === x.trust && y.risk < x.risk) ? y : x));
      fr.push({ ph: 3, n: 9, say: `Offer first: <b>${best.name}</b>, with trust ${best.trust} and risk ${Math.round(best.risk * 100)} percent. Offer the next best as the second option.`, calc: `best = ${best.k}`, line: 'b' });
      fr.forEach(f => { f.res = res; f.best = [best.k, best.name]; f.days = days; f.a = a; f.b = b; f.over = over; });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      const X0 = 130, BW = z.W - X0 - 70, MAX = Math.max(f.days, f.a + f.b);
      const sx = v => v / MAX * BW;
      D.text(z.g, 'Capacity', X0 - 10, 30, { a: 'right', s: 12, b: true, c: c.ink });
      MLZ.rr(z.g, X0, 18, sx(f.days), 18, 5, { fill: FDZ.tint(z, 'green', 0.4), stroke: FDZ.col(z, 'green'), w: 1 });
      D.text(z.g, f.days + ' days', X0 + sx(f.days) + 6, 31, { s: 11.5, b: true, c: c.ink });
      if (f.ph >= 1) {
        D.text(z.g, 'Demand', X0 - 10, 58, { a: 'right', s: 12, b: true, c: c.ink });
        MLZ.rr(z.g, X0, 46, sx(f.a), 18, 5, { fill: FDZ.col(z, 'accent') });
        MLZ.rr(z.g, X0 + sx(f.a), 46, sx(f.b), 18, 5, { fill: FDZ.col(z, 'orange') });
        D.text(z.g, (f.a + f.b) + ' days', X0 + sx(f.a + f.b) + 6, 59, { s: 11.5, b: true, c: c.ink });
        D.line(z.g, X0 + sx(f.days), 12, X0 + sx(f.days), 72, c.red, 2, [4, 3]);
        D.text(z.g, f.over ? f.over + ' days over' : 'fits', X0 + sx(f.days), 86, { a: 'center', s: 11, b: true, c: f.over ? c.red : FDZ.col(z, 'green') });
      }
      const gw = (z.W - 32 - 12) / 2, gh = 104;
      f.res.forEach((r, i) => {
        const x = 16 + (i % 2) * (gw + 12), y = 98 + Math.floor(i / 2) * (gh + 10);
        if (f.n < i && f.ph < 3) { FDZ.node(z, x, y, gw, gh, r.name, 'waiting', { dim: true, dash: [5, 4] }); return; }
        const best = f.ph >= 3 && f.best[0] === r.k;
        FDZ.node(z, x, y, gw, gh, r.name, '', { on: best || f.n === i, col: best ? 'green' : r.k === 'cut' ? 'red' : 'accent', tag: best ? 'offer first' : undefined, tagCol: 'green' });
        D.text(z.g, `${r.work} days of work in a ${r.win} day window`, x + 10, y + 40, { s: MLZ.fit(z.g, `${r.work} days of work in a ${r.win} day window`, gw - 20, 11.5), c: c.ink2 });
        FDZ.meter(z, x + 4, y + 52, gw - 8, 'Risk', Math.round(r.risk * 100), 100, { lw: 52, col: r.risk > 0 ? 'red' : 'green', fmt: v => v + '%' });
        FDZ.meter(z, x + 4, y + 76, gw - 8, 'Trust', r.trust, 10, { lw: 52, col: 'green' });
      });
      if (f.ph >= 3) FDZ.banner(z, 'Offer first: ' + f.best[1], true);
    }
  });
})();

/* =====================================================================================================
   1.5  A new request arrives: yes, change request, no and here is what I can do, or escalate
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const PRESET = {
    bug: ['Fix the date bug in the triage screen', true, 1, true, false, false],
    motor: ['Add motor claims to triage before go live', false, 6, true, false, false],
    helpdesk: ['Reset passwords for the helpdesk every week', false, 2, false, true, false],
    excel: ['A custom Excel export for one manager', false, 3, false, false, false],
    other: ['Show us what you built for another client', false, 1, false, false, true]
  };
  const OUT = {
    escalate: ['Escalate', 'It touches policy, law, price or the contract. Say you do not own it, and hand it to the person who does today.', 'red'],
    yes: ['Yes', 'It is part of the signed outcome and small. Do it and mention it in the weekly note.', 'green'],
    guide: ['No, and here is a guide', 'Their own team should own this. Pair once, write the steps, and hand it back.', 'orange'],
    change: ['Change request', 'It helps the outcome but is new work. Size it, offer a trade or a new date, and log it for the account owner.', 'accent'],
    log: ['No, and log it', 'It helps one person and is not in scope. Offer a template, and log it for the account owner to quote if they want.', 'purple']
  };
  CW.trace('fdpushask', {
    title: 'A new request: yes, trade, guide or escalate',
    sub: 'Pick a request or write your own and answer five questions about it. Each Step asks one question in order, and the trace stops at the first one that decides the answer.',
    ask: 'A manager asks you, the engineer onsite, to reset helpdesk passwords every Monday because you are good with the system. Is that your job?',
    rule: 'POLICY FIRST, THEN SCOPE, THEN WHOSE JOB IT IS, THEN WHO ELSE IT HELPS',
    take: f => { const l = f[f.length - 1]; return `Answer: ${OUT[l.out][0].toLowerCase()}. The order of the questions is the policy, so every FDE on the account answers the same ask the same way.`; },
    W: 660, H: 380,
    params: [
      { k: 'pick', label: 'Example request', type: 'select', v: 'helpdesk', opts: Object.entries(PRESET).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own request']]) },
      { k: 'what', label: 'The request', type: 'text', v: PRESET.helpdesk[0] },
      { k: 'scope', label: 'Part of the signed outcome', type: 'check', v: false },
      { k: 'days', label: 'Days of work', min: 0, max: 15, v: 2 },
      { k: 'gen', label: 'Helps the outcome or other customers', type: 'check', v: false },
      { k: 'theirs', label: 'Their own team should own it', type: 'check', v: true },
      { k: 'pol', label: 'Touches policy, law, price or the contract', type: 'check', v: false }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) { const t = PRESET[z.p.pick]; z.set({ what: t[0], scope: t[1], days: t[2], gen: t[3], theirs: t[4], pol: t[5] }); }
      else if (k !== 'pick' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the helpdesk request. It is their team\u2019s job.', play: true },
      { t: 'Try adding motor claims. Real value, but new work.', set: { pick: 'motor', what: PRESET.motor[0], scope: false, days: 6, gen: true, theirs: false, pol: false }, play: true },
      { t: 'Try a request to see another client\u2019s work. It stops at the first question.', set: { pick: 'other', what: PRESET.other[0], scope: false, days: 1, gen: false, theirs: false, pol: true }, play: true }
    ],
    code: {
      python: `def reply(in_scope, days, general, theirs, policy):
@p      if policy:
@p2         return "escalate"
@s      if in_scope and days <= 2:
@s2         return "yes"
@t      if theirs:
@t2         return "no and guide"
@g      if general:
@g2         return "change request"
@l      return "no and log"`,
      typescript: `function reply(inScope: boolean, days: number, general: boolean, theirs: boolean, policy: boolean): string {
@p   if (policy) {
@p2     return "escalate";
  }
@s   if (inScope && days <= 2) {
@s2     return "yes";
  }
@t   if (theirs) {
@t2     return "no and guide";
  }
@g   if (general) {
@g2     return "change request";
  }
@l   return "no and log";
}`
    },
    frames(p) {
      const w = String(p.what || '').trim();
      if (FDZ.words(w).length < 2) throw new Error('Describe the request in a few words.');
      const d = Math.round(p.days);
      const Q = [
        ['Policy, law, price or contract?', p.pol, 'escalate', 'p', p.pol ? 'Yes' : 'No'],
        ['In the signed outcome and 2 days or less?', p.scope && d <= 2, 'yes', 's', p.scope ? (d <= 2 ? `Yes, ${d} days` : `In scope but ${d} days`) : 'No'],
        ['Should their own team own it?', p.theirs, 'guide', 't', p.theirs ? 'Yes' : 'No'],
        ['Does it help the outcome or other customers?', p.gen, 'change', 'g', p.gen ? 'Yes' : 'No']
      ];
      const fr = [{ ph: 0, n: -1, say: `New request: <b>${FDZ.esc(w)}</b>. Four questions, in order.` }];
      let out = 'log';
      for (let i = 0; i < Q.length; i++) {
        const q = Q[i];
        fr.push({ ph: 1, n: i, hit: !!q[1], say: `${q[0]} <b>${q[4]}</b>.${q[1] ? ' That decides it.' : ' Next question.'}`, calc: `Q${i + 1}: ${q[4].toLowerCase()}${q[1] ? ' \u2192 ' + OUT[q[2]][0].toLowerCase() : ''}`, line: q[1] ? [q[3], q[3] + '2'] : q[3] });
        if (q[1]) { out = q[2]; break; }
      }
      if (out === 'log') fr.push({ ph: 1, n: 4, say: 'None of the questions said yes, so the default applies.', calc: 'default \u2192 no and log it', line: 'l' });
      fr.push({ ph: 2, n: 9, say: `<b>${OUT[out][0]}</b>. ${OUT[out][1]}`, calc: `answer = ${OUT[out][0].toLowerCase()}` });
      const asked = fr.filter(x => x.ph === 1 && x.n < 4).length;
      fr.forEach(f => { f.out = out; f.Q = Q; f.w = w; f.last = Math.min(f.n, asked - 1); });
      return fr;
    },
    paint(z, f) {
      FDZ.node(z, 16, 12, z.W - 32, 50, 'Request', f.w, { on: true, col: 'accent' });
      const qw = 300;
      f.Q.forEach((q, i) => {
        const y = 74 + i * 56;
        // only the questions the trace has asked so far are filled in, the rest stay dashed
        if (f.last < i) { FDZ.node(z, 16, y, qw, 48, (i + 1) + '. ' + q[0], f.ph >= 2 ? 'not needed' : '', { dim: true, dash: [5, 4] }); return; }
        const decided = q[1];
        FDZ.node(z, 16, y, qw, 48, (i + 1) + '. ' + q[0], q[4], { on: f.n === i, col: decided ? OUT[q[2]][2] : 'accent', tag: decided ? 'decides' : 'no', tagCol: decided ? OUT[q[2]][2] : 'ink2' });
        if (i < 3 && f.last > i) D.arrow(z.g, 16 + qw / 2, y + 48, 16 + qw / 2, y + 56, z.col.ink2, 1.4);
      });
      if (f.ph >= 2) {
        const o = OUT[f.out];
        FDZ.node(z, 336, 74, z.W - 352, 116, 'Answer: ' + o[0], o[1], { on: true, col: o[2], s: 12.5 });
        FDZ.banner(z, 'Answer: ' + o[0], f.out === 'yes' || f.out === 'change' ? true : f.out === 'escalate' ? false : undefined);
      }
    }
  });
})();

/* =====================================================================================================
   1.6  Bottom line up front: find the ask, the decision and the risk in a rambling update and rebuild it top down
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const PRESET = {
    claims: 'Hi all, quick update from this week. We spent Monday and Tuesday with the claims team and learned a lot about how they work. The test run on Thursday went well on home claims. The motor claims feed is still blocked by the firewall change, so go live on 12 May is at risk. We need to choose between launching home claims first or waiting for motor. Could you approve the firewall change by Friday? Thanks, and have a good weekend.',
    hospital: 'Hello everyone. This week was busy with ward visits and a lot of good conversations. The nurses liked the new discharge list. The bed data arrives two hours late each morning, which is a risk for the pilot start. Please ask the data team to move the export to 6am. We should decide whether the pilot starts on ward 3 or ward 5. Speak soon.'
  };
  const KIND = {
    ask: ['Ask', ['could you', 'can you', 'please', 'would you', 'by friday', 'approve'], 'red'],
    dec: ['Decision', ['choose', 'decide', 'decision', 'whether', 'option'], 'orange'],
    risk: ['Risk', ['risk', 'blocked', 'late', 'delay', 'slip'], 'purple']
  };
  const ORDER = ['ask', 'dec', 'risk'];
  const kindOf = s => { const t = s.toLowerCase(); return ORDER.find(k => KIND[k][1].some(w => t.includes(w))) || ''; };
  const filler = s => /^(hi|hello|thanks|thank you|speak soon|cheers|quick update|this week was)/i.test(s.trim());
  const short = (s, n) => s.length > n ? s.slice(0, n - 1).replace(/\s+\S*$/, '') + '\u2026' : s;
  CW.trace('fdwritebluf', {
    title: 'Bottom line up front',
    sub: 'Paste an update you wrote, or use an example. The trace splits it into sentences, finds the ask, the decision and the risk one per Step, then rebuilds the message top down and counts the words saved.',
    ask: 'Your sponsor reads the first two lines of every email on her phone between meetings. Where in your update is the thing you need her to do?',
    rule: 'ASK, THEN DECISION, THEN RISK, THEN ONE LINE OF CONTEXT',
    take: f => { const l = f[f.length - 1]; return `The same news in ${l.after} words instead of ${l.before}. The reader sees what to do in the first line, and the story is still there as context.`; },
    W: 660, H: 420,
    params: [
      { k: 'pick', label: 'Example', type: 'select', v: 'claims', opts: [['claims', 'Claims triage update'], ['hospital', 'Hospital pilot update'], ['mine', 'My own update']] },
      { k: 'text', label: 'The update', type: 'text', v: PRESET.claims }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) z.set({ text: PRESET[z.p.pick] });
      else if (k === 'text' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the claims update. The ask is the sixth sentence.', play: true },
      { t: 'Try the hospital update, where the risk comes before the ask.', set: { pick: 'hospital', text: PRESET.hospital }, play: true },
      { t: 'Paste an email you sent this week and see what moves to the top.', set: { pick: 'mine' } }
    ],
    code: {
      python: `KEYS = {"ask": ["could you", "please"], "decision": ["choose", "decide"], "risk": ["risk", "blocked"]}

def bluf(text):
@s      sentences = split_sentences(text)
@f      found = {k: next((s for s in sentences if any(w in s.lower() for w in words)), None)
               for k, words in KEYS.items()}
@c      context = next(s for s in sentences if s not in found.values() and not filler(s))
@b      return [found["ask"], found["decision"], found["risk"], context]`,
      typescript: `const KEYS: Record<string, string[]> = { ask: ["could you", "please"], decision: ["choose", "decide"], risk: ["risk", "blocked"] };

function bluf(text: string): (string | undefined)[] {
@s   const sentences = splitSentences(text);
@f   const found = Object.values(KEYS).map((words) => sentences.find((s) => words.some((w) => s.toLowerCase().includes(w))));
@c   const context = sentences.find((s) => !found.includes(s) && !filler(s));
@b   return [...found, context];
}`
    },
    frames(p) {
      const sents = String(p.text || '').replace(/\s+/g, ' ').trim().split(/(?<=[.!?])\s+/).filter(s => s.length > 1).slice(0, 7);
      if (sents.length < 2) throw new Error('Paste an update of at least two sentences.');
      const before = FDZ.words(sents.join(' ')).length;
      const tag = sents.map(kindOf);
      const fr = [{ ph: 0, k: -1, say: `The update has <b>${sents.length} sentences</b> and ${before} words. Read it as the sponsor would: from the top, in a hurry.`, calc: `words before = ${before}`, line: 's' }];
      const pickIdx = {};
      ORDER.forEach((k, i) => {
        const j = tag.indexOf(k);
        pickIdx[k] = j;
        fr.push({ ph: 1, k: i, say: j >= 0 ? `The <b>${KIND[k][0].toLowerCase()}</b> is sentence ${j + 1}: \u201c${FDZ.esc(short(sents[j], 90))}\u201d` : `No sentence reads as a <b>${KIND[k][0].toLowerCase()}</b>. If there is one, say it plainly.`, calc: `${KIND[k][0].toLowerCase()} = ${j >= 0 ? 'sentence ' + (j + 1) : 'none'}`, line: 'f' });
      });
      const used = new Set(Object.values(pickIdx).filter(j => j >= 0));
      const ctx = sents.findIndex((s, j) => !used.has(j) && !filler(s));
      const keep = ORDER.map(k => pickIdx[k]).filter(j => j >= 0).concat(ctx >= 0 ? [ctx] : []);
      const after = keep.reduce((n, j) => n + FDZ.words(sents[j]).length, 0);
      fr.push({ ph: 2, k: 3, say: `Rebuild top down: ${ORDER.filter(k => pickIdx[k] >= 0).map(k => KIND[k][0].toLowerCase()).join(', ') || 'nothing found'}${ctx >= 0 ? ', then one line of context' : ''}. <b>${before} words become ${after}</b>.`, calc: [`context = sentence ${ctx + 1}`, `words after = ${after}, saved ${before - after}`], line: ['c', 'b'] });
      fr.forEach(f => { f.sents = sents; f.tag = tag; f.pickIdx = pickIdx; f.ctx = ctx; f.before = before; f.after = after; });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      const lx = 16, lw = 300, rx = 336, rw = z.W - rx - 16;
      D.text(z.g, 'Original, story order', lx, 18, { s: 12, b: true, c: c.ink2 });
      const n = f.sents.length, gap = 6, bh = Math.min(46, (360 - 28 - gap * (n - 1)) / n);
      f.sents.forEach((s, j) => {
        const y = 28 + j * (bh + gap);
        const k = ORDER.find(q => f.pickIdx[q] === j && ORDER.indexOf(q) <= f.k);
        const isCtx = f.ph >= 2 && j === f.ctx;
        MLZ.rr(z.g, lx, y, lw, bh, 7, { fill: k ? FDZ.tint(z, KIND[k][2], 0.28) : isCtx ? FDZ.tint(z, 'green', 0.18) : c.surf, stroke: k ? FDZ.col(z, KIND[k][2]) : c.line, w: k ? 2 : 1 });
        D.text(z.g, String(j + 1), lx + 8, y + 15, { s: 11, b: true, c: c.ink2 });
        MLZ.wrap(z.g, short(s, bh > 40 ? 96 : 46), lx + 24, y + 15, lw - 32, { s: 10.5, c: c.ink, lh: 13 });
      });
      D.text(z.g, 'BLUF order', rx, 18, { s: 12, b: true, c: c.ink2 });
      const rows = ORDER.map(k => [KIND[k][0], f.pickIdx[k], KIND[k][2], ORDER.indexOf(k) <= f.k]).concat([['Context', f.ctx, 'green', f.ph >= 2]]);
      rows.forEach(([lab, j, col, on], i) => {
        const y = 28 + i * 80;
        if (!on) { FDZ.node(z, rx, y, rw, 72, lab, '', { dim: true, dash: [5, 4] }); return; }
        FDZ.node(z, rx, y, rw, 72, (f.ph >= 2 ? (i + 1) + '. ' : '') + lab, j >= 0 ? short(f.sents[j], 110) : 'none found', { on: f.k === i || (i === 3 && f.ph >= 2), col, s: 11 });
      });
      if (f.ph >= 2) FDZ.banner(z, `${f.before} words \u2192 ${f.after} words, ask first`, true);
    }
  });
})();

/* =====================================================================================================
   1.6  The weekly status note: tick each task's state and build the note one section per Step, colour by rule
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const TASKS = ['Claims feed connected', 'Triage evals at 90 percent', 'Security review fixes', 'Motor claims access', 'User training booked'];
  const ST = { done: ['Done', 'green'], track: ['On track', 'accent'], late: ['Late', 'orange'], blocked: ['Blocked', 'red'] };
  const stOpts = Object.entries(ST).map(([k, v]) => [k, v[0]]);
  CW.trace('fdwritestatus', {
    title: 'Build the weekly status note',
    sub: 'Set the state of each task and type your ask. Each Step builds one section of the note: headline, colour by the rule, done, next and asks.',
    ask: 'It is Friday afternoon. One task is blocked on the customer\u2019s firewall team. Is the week green because most things went well?',
    rule: 'RED IF ANYTHING IS BLOCKED OR TWO ARE LATE. AMBER IF ONE IS LATE. OTHERWISE GREEN',
    take: f => { const l = f[f.length - 1]; return `This week is ${l.rag.toLowerCase()} by the rule, not by mood. The asks section is where a red week turns back to green.`; },
    W: 660, H: 400,
    params: [
      { k: 't0', label: TASKS[0], type: 'select', v: 'done', opts: stOpts },
      { k: 't1', label: TASKS[1], type: 'select', v: 'track', opts: stOpts },
      { k: 't2', label: TASKS[2], type: 'select', v: 'late', opts: stOpts },
      { k: 't3', label: TASKS[3], type: 'select', v: 'blocked', opts: stOpts },
      { k: 't4', label: TASKS[4], type: 'select', v: 'track', opts: stOpts },
      { k: 'ask', label: 'Your ask (who, what, by when)', type: 'text', v: 'Dr Lee to approve firewall change FW-112 by Friday' }
    ],
    tips: [
      { t: 'Play the default week: one blocked task makes it red.', play: true },
      { t: 'Unblock the motor claims task and see the colour change.', set: { t3: 'track' }, play: true },
      { t: 'Make two tasks late and nothing blocked.', set: { t2: 'late', t3: 'track', t4: 'late' }, play: true }
    ],
    code: {
      python: `def rag(states):
@b      if "blocked" in states or states.count("late") >= 2:
@r          return "RED"
@a      return "AMBER" if "late" in states else "GREEN"

@h  note = [headline]
@c  note.append("Colour: " + rag(states))
@d  note.append("Done: " + ", ".join(done))
@n  note.append("Next: " + ", ".join(next_up))
@k  note.append("Asks: " + ask)`,
      typescript: `function rag(states: string[]): string {
@b   if (states.includes("blocked") || states.filter((s) => s === "late").length >= 2) {
@r     return "RED";
  }
@a   return states.includes("late") ? "AMBER" : "GREEN";
}

@h const note = [headline];
@c note.push("Colour: " + rag(states));
@d note.push("Done: " + done.join(", "));
@n note.push("Next: " + nextUp.join(", "));
@k note.push("Asks: " + ask);`
    },
    frames(p) {
      const st = TASKS.map((_, i) => p['t' + i]);
      if (st.some(s => !ST[s])) throw new Error('Pick a state for every task.');
      const blocked = st.filter(s => s === 'blocked').length, late = st.filter(s => s === 'late').length;
      const rag = blocked || late >= 2 ? 'RED' : late ? 'AMBER' : 'GREEN';
      const done = TASKS.filter((_, i) => st[i] === 'done'), next = TASKS.filter((_, i) => st[i] === 'track' || st[i] === 'late');
      const ask = String(p.ask || '').trim();
      if (blocked && FDZ.words(ask).length < 3) throw new Error('A blocked task needs an ask: who, what and by when.');
      const head = blocked ? `${TASKS[st.indexOf('blocked')]} is blocked, the rest is moving` : late ? `${late} task${late > 1 ? 's' : ''} late, ${done.length} done` : `On track, ${done.length} of ${TASKS.length} done`;
      const fr = [{ ph: 0, say: `Five tasks: ${done.length} done, ${st.filter(s => s === 'track').length} on track, ${late} late, ${blocked} blocked.` }];
      fr.push({ ph: 1, say: `Headline, one sentence on the outcome: <b>${FDZ.esc(head)}</b>.`, calc: 'headline written', line: 'h' });
      fr.push({ ph: 2, say: `Colour by the rule: ${blocked} blocked and ${late} late, so <b>${rag}</b>.`, calc: `blocked ${blocked}, late ${late} \u2192 ${rag}`, line: [blocked || late >= 2 ? 'b' : 'a', blocked || late >= 2 ? 'r' : 'a', 'c'] });
      fr.push({ ph: 3, say: `Done: ${done.length ? done.map(t => t.toLowerCase()).join(', ') : 'nothing finished this week, say so plainly'}.`, calc: `done = ${done.length}`, line: 'd' });
      fr.push({ ph: 4, say: `Next: ${next.length ? next.map(t => t.toLowerCase()).join(', ') : 'nothing in flight'}.`, calc: `next = ${next.length}`, line: 'n' });
      fr.push({ ph: 5, say: ask ? `Asks: <b>${FDZ.esc(ask)}</b>. A name, an action and a date.` : 'Asks: none this week.', calc: `asks = ${ask ? 1 : 0}`, line: 'k' });
      fr.forEach(f => { f.st = st; f.rag = rag; f.head = head; f.done = done; f.next = next; f.askT = ask; });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      const lw = 236;
      D.text(z.g, 'Tasks this week', 16, 18, { s: 12, b: true, c: c.ink2 });
      TASKS.forEach((t, i) => {
        const s = ST[f.st[i]];
        FDZ.node(z, 16, 28 + i * 62, lw, 54, t, '', { col: s[1], on: false, tag: s[0], tagCol: s[1] });
      });
      const rx = 268, rw = z.W - rx - 16;
      MLZ.rr(z.g, rx, 10, rw, 344, 10, { fill: c.surf, stroke: c.line, w: 1.2 });
      D.text(z.g, 'Status note, week 6', rx + 12, 30, { s: 12.5, b: true, c: c.ink });
      const ragCol = { RED: 'red', AMBER: 'orange', GREEN: 'green' }[f.rag];
      const sec = [
        [1, 'Headline', f.head, 'accent'],
        [2, 'Colour', f.rag + (f.rag === 'GREEN' ? ': nothing late or blocked' : f.rag === 'AMBER' ? ': one task late' : ': blocked, or two late'), ragCol],
        [3, 'Done', f.done.join(', ') || 'Nothing finished this week', 'green'],
        [4, 'Next', f.next.join(', ') || 'Nothing in flight', 'accent'],
        [5, 'Asks', f.askT || 'None this week', 'red']
      ];
      sec.forEach(([ph, lab, body, col], i) => {
        const y = 40 + i * 62;
        if (f.ph < ph) { MLZ.rr(z.g, rx + 10, y, rw - 20, 54, 7, { fill: c.bg, stroke: c.line, w: 1, dash: [4, 4] }); return; }
        FDZ.node(z, rx + 10, y, rw - 20, 54, lab, body, { on: f.ph === ph, col, s: 11 });
      });
      if (f.ph >= 5) FDZ.banner(z, 'This week is ' + f.rag, f.rag === 'GREEN' ? true : f.rag === 'RED' ? false : undefined);
    }
  });
})();
