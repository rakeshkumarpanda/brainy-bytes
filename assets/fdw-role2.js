/* ===== Forward Deployed Engineer, section 1: Role and the field, chapters 1.2 to 1.5 (the engagement life cycle,
   onsite work, stakeholders and writing). Animations built with CW.trace (assets/clearwhy.js) and the FDZ helpers
   (assets/fdwidgets.js). Chapter 1.1 keeps its animations in assets/fdw-role.js. ===== */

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
