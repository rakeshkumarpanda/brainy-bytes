/* ===== Forward Deployed Engineer, section 6: Hand over and grow (chapters 6.1 to 6.4). Animations built with CW.trace
   (assets/clearwhy.js) and the FDZ helpers (assets/fdwidgets.js). Chapters 6.5 to 6.7 keep theirs in fdw-grow2.js. ===== */

/* =====================================================================================================
   6.1  Bus factor: list who knows each skill, take one person away and see what breaks
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const PRESET = {
    claims: ['A made up insurer\u2019s claims assistant', 'Deploy a release: FDE, Priya\nRoll back a release: FDE\nRestore the database: FDE\nEdit the prompts: FDE, Sam\nRun the eval suite: FDE\nRotate the API keys: Priya, Omar', 'FDE'],
    clinic: ['A made up clinic\u2019s booking bot', 'Deploy a release: Lena, Tom\nRestore the database: Lena\nEdit the prompts: FDE, Lena, Tom\nRun the eval suite: FDE, Tom\nAnswer user tickets: Ravi, Tom', 'Lena'],
    good: ['After a month of reverse shadowing', 'Deploy a release: Priya, Omar, FDE\nRoll back a release: Priya, Omar\nRestore the database: Omar, Priya\nEdit the prompts: Sam, Priya\nRun the eval suite: Sam, Omar, FDE', 'FDE']
  };
  function parse(text) {
    const rows = String(text).split('\n').map(s => s.trim()).filter(Boolean);
    if (!rows.length) throw new Error('Write at least one line like: Deploy a release: Priya, FDE');
    if (rows.length > 6) throw new Error('Keep it to 6 skills or fewer so the picture stays readable.');
    return rows.map(r => {
      const i = r.indexOf(':');
      if (i < 1) throw new Error(`This line needs a colon between the skill and the people: "${r}"`);
      const skill = r.slice(0, i).trim(), people = r.slice(i + 1).split(',').map(s => s.trim()).filter(Boolean);
      if (people.length > 5) throw new Error(`Name at most 5 people for "${skill}".`);
      return { skill, people };
    });
  }
  CW.trace('fdhandbus', {
    title: 'Bus factor: who can keep it running?',
    sub: 'List each skill the system needs and the people who can do it today. The trace counts people per skill, takes away the person who is leaving, marks what breaks and suggests who to train.',
    ask: 'You fly home on Friday. On Saturday night the claims assistant needs a rollback. Who at the insurer can do it without phoning you?',
    rule: 'BUS FACTOR = THE FEWEST PEOPLE WHO KNOW ANY ONE SKILL \u2192 AIM FOR 2 OR MORE AFTER YOU LEAVE',
    take: f => { const e = f[f.length - 1]; return e.broken.length ? `${e.broken.length} skill${e.broken.length > 1 ? 's' : ''} would have nobody once ${e.leaver} leaves. Train a named person on each one, and prove it in a drill, before the exit date.` : e.risky.length ? `Nothing breaks, but ${e.risky.length} skill${e.risky.length > 1 ? 's rest' : ' rests'} on one person. Train a second person so one holiday does not stop the system.` : 'Every skill has at least the safe number of people after the leaver goes. That is a team that can run the system without you.'; },
    W: 660, H: 400,
    params: [
      { k: 'pick', label: 'Example', type: 'select', v: 'claims', opts: Object.entries(PRESET).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own team']]) },
      { k: 'map', label: 'Skills, one per line: skill: person, person', type: 'area', v: PRESET.claims[1] },
      { k: 'leaver', label: 'Who leaves?', type: 'text', v: 'FDE' },
      { k: 'safe', label: 'Safe number of people per skill', min: 1, max: 3, v: 2 }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) z.set({ map: PRESET[z.p.pick][1], leaver: PRESET[z.p.pick][2] });
      else if (k !== 'pick' && k !== 'safe' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the insurer. The FDE is the only one who can restore, roll back or run the evals.', set: { pick: 'claims', map: PRESET.claims[1], leaver: 'FDE', safe: 2 }, play: true },
      { t: 'Try the clinic and let Lena leave instead. A customer engineer can be the single point of failure too.', set: { pick: 'clinic', map: PRESET.clinic[1], leaver: 'Lena', safe: 2 }, play: true },
      { t: 'Try the team after a month of reverse shadowing. The FDE can leave and nothing breaks.', set: { pick: 'good', map: PRESET.good[1], leaver: 'FDE', safe: 2 }, play: true }
    ],
    code: {
      python: `def bus_factor(skills, leaver, safe=2):
@c     counts = {s: len(p) for s, p in skills.items()}
@f     factor = min(counts.values())
@l     after = {s: [x for x in p if x != leaver] for s, p in skills.items()}
@b     broken = [s for s, p in after.items() if not p]
@r     risky = [s for s, p in after.items() if 0 < len(p) < safe]
@t     for skill in broken + risky:
@t2        print("train", least_busy(after, leaver), "on", skill)
@e     return factor, broken, risky`,
      typescript: `function busFactor(skills: Record<string, string[]>, leaver: string, safe = 2) {
@c   const counts = Object.values(skills).map((p) => p.length);
@f   const factor = Math.min(...counts);
@l   const after = Object.entries(skills).map(([s, p]) => [s, p.filter((x) => x !== leaver)] as const);
@b   const broken = after.filter(([, p]) => p.length === 0).map(([s]) => s);
@r   const risky = after.filter(([, p]) => p.length > 0 && p.length < safe).map(([s]) => s);
@t   for (const skill of [...broken, ...risky]) {
@t2    console.log("train", leastBusy(after, leaver), "on", skill);
   }
@e   return { factor, broken, risky };
}`
    },
    frames(p) {
      const rows = parse(p.map);
      const leaver = String(p.leaver || '').trim();
      if (!leaver) throw new Error('Type the name of the person who leaves, for example FDE.');
      const safe = Math.round(p.safe);
      const fr = [{ ph: 0, k: -1, say: `The system needs <b>${rows.length} skills</b>. Each Step reads one line and counts who can do it today.` }];
      rows.forEach((r, i) => fr.push({ ph: 1, k: i, say: `<b>${FDZ.esc(r.skill)}</b>: ${r.people.length} ${r.people.length === 1 ? 'person' : 'people'} (${FDZ.esc(r.people.join(', '))}).${r.people.length === 1 ? ' One person is a single point of failure.' : ''}`, calc: `${r.skill}: ${r.people.length}`, line: 'c' }));
      const factor = Math.min(...rows.map(r => r.people.length));
      fr.push({ ph: 2, k: rows.length, say: `The bus factor is the smallest count: <b>${factor}</b>. Lose that many people from the weakest skill and the system stops.`, calc: `bus factor = min = ${factor}`, line: 'f' });
      const after = rows.map(r => r.people.filter(x => x.toLowerCase() !== leaver.toLowerCase()));
      const broken = rows.filter((r, i) => !after[i].length).map(r => r.skill);
      const risky = rows.filter((r, i) => after[i].length > 0 && after[i].length < safe).map(r => r.skill);
      const known = rows.some(r => r.people.some(x => x.toLowerCase() === leaver.toLowerCase()));
      fr.push({ ph: 3, k: rows.length, say: known ? `<b>${FDZ.esc(leaver)} leaves.</b> Their name comes off every line. ${broken.length ? `${broken.length} skill${broken.length > 1 ? 's now have' : ' now has'} nobody.` : 'Every skill still has someone.'}` : `${FDZ.esc(leaver)} is not on any line, so nothing changes when they leave.`, calc: `after ${leaver} leaves: ${broken.length} broken, ${risky.length} on one person`, line: ['l', 'b', 'r'] });
      const load = {};
      rows.forEach((r, i) => after[i].forEach(x => { load[x] = (load[x] || 0) + 1; }));
      const team = Object.keys(load).filter(x => x.toLowerCase() !== 'fde').sort((a, b) => load[a] - load[b]);
      const plan = broken.concat(risky).map((s, i) => { const ok = team.filter(x => !after[rows.findIndex(r => r.skill === s)].includes(x)); return [s, ok.length ? ok[i % ok.length] : 'a new hire']; });
      fr.push({ ph: 4, k: rows.length, plan, say: plan.length ? `Train before the exit date, spreading the work over the people with the fewest skills today: ${plan.map(q => `<b>${FDZ.esc(q[1])}</b> on ${FDZ.esc(q[0])}`).join(', ')}. Prove each one with a drill, not a slide.` : `Nothing to train. The team can run every skill with at least ${safe} ${safe === 1 ? 'person' : 'people'}.`, calc: plan.length ? plan.map(q => `train ${q[1]} on ${q[0]}`) : 'no training gaps', line: plan.length ? ['t', 't2'] : 'e' });
      fr.forEach(f => { f.rows = rows; f.after = after; f.broken = broken; f.risky = risky; f.leaver = leaver; f.factor = factor; f.safe = safe; });
      return fr;
    },
    paint(z, f) {
      const c = z.col, rows = f.rows, n = rows.length;
      const top = 14, rh = Math.min(42, (262 - top) / Math.max(n, 1)), bh = rh - 6;
      rows.forEach((r, i) => {
        const y = top + i * rh, seen = f.k >= i || f.ph >= 2;
        if (!seen) { MLZ.rr(z.g, 16, y, z.W - 32, bh, 8, { stroke: c.line, w: 1, dash: [5, 4] }); return; }
        const gone = f.ph >= 3, br = gone && !f.after[i].length, rk = gone && f.after[i].length > 0 && f.after[i].length < f.safe;
        const cl = br ? 'red' : rk ? 'orange' : gone ? 'green' : 'accent';
        MLZ.rr(z.g, 16, y, 190, bh, 8, { fill: FDZ.tint(z, cl, f.k === i ? 0.34 : 0.18), stroke: f.k === i || br ? FDZ.col(z, cl) : c.line, w: f.k === i || br ? 2.2 : 1 });
        D.text(z.g, r.skill, 26, y + bh / 2 + 4, { s: MLZ.fit(z.g, r.skill, 172, 12.5, { b: true }), b: true, c: c.ink });
        let x = 218;
        r.people.forEach(name => {
          const left = gone && name.toLowerCase() === f.leaver.toLowerCase();
          const s = 11, w = MLZ.tw(z.g, name, { s, b: true }) + 16;
          if (x + w > 568) return;
          MLZ.rr(z.g, x, y + bh / 2 - 10, w, 20, 10, { fill: left ? c.bg : FDZ.col(z, name === 'FDE' ? 'purple' : 'teal'), stroke: left ? c.line : undefined, w: 1, dash: left ? [3, 3] : undefined });
          D.text(z.g, name, x + w / 2, y + bh / 2 + 4, { a: 'center', s, b: true, c: left ? c.ink2 : '#fff' });
          if (left) D.line(z.g, x + 4, y + bh / 2, x + w - 4, y + bh / 2, c.red, 2);
          x += w + 6;
        });
        const cnt = gone ? f.after[i].length : r.people.length;
        FDZ.pill(z, 576, y + bh / 2 - 11, cnt === 0 ? 'nobody' : `${cnt} ${cnt === 1 ? 'person' : 'people'}`, br ? 'red' : rk ? 'orange' : cnt >= f.safe ? 'green' : 'orange', { s: 10.5 });
      });
      const y2 = 276;
      if (f.ph >= 2) FDZ.node(z, 16, y2, 200, 72, `Bus factor today: ${f.factor}`, f.factor < f.safe ? 'Below the safe number' : 'At or above the safe number', { on: f.ph === 2, col: f.factor < f.safe ? 'orange' : 'green' });
      if (f.ph >= 3) FDZ.node(z, 228, y2, 200, 72, `${f.leaver} leaves`, `${f.broken.length} broken, ${f.risky.length} on one person`, { on: f.ph === 3, col: f.broken.length ? 'red' : f.risky.length ? 'orange' : 'green' });
      if (f.ph >= 4) FDZ.node(z, 440, y2, z.W - 456, 72, 'Train next', f.plan.length ? f.plan.slice(0, 2).map(q => `${q[1]}: ${q[0]}`).join(', ') + (f.plan.length > 2 ? ` and ${f.plan.length - 2} more` : '') : 'No gaps', { on: true, col: f.plan.length ? 'orange' : 'green', s: 10.5 });
      if (f.ph >= 4) FDZ.banner(z, f.broken.length ? `${f.broken.length} skill${f.broken.length > 1 ? 's break' : ' breaks'} when ${f.leaver} leaves` : f.risky.length ? 'Nothing breaks, but some skills rest on one person' : 'Safe to hand over', f.broken.length ? false : f.risky.length ? undefined : true);
    }
  });
})();

/* =====================================================================================================
   6.1  Shadow then reverse shadow: a week by week plan that moves each task from the FDE to the customer
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const PRESET = {
    claims: ['A made up insurer, 4 week plan', 'Deploy a release: 2: yes\nRoll back a release: 2: yes\nRestore the database: 3: yes\nEdit and test a prompt: 3: yes\nRun the eval suite: 4: no\nTriage a user ticket: 1: yes', 4],
    late: ['A plan that runs out of time', 'Deploy a release: 3: yes\nRestore the database: 5: yes\nEdit and test a prompt: 4: yes\nRotate the API keys: 6: no', 4],
    small: ['A small team, 3 week plan', 'Deploy a release: 1: yes\nRoll back a release: 2: yes\nRun the eval suite: 2: yes\nTriage a user ticket: 1: yes', 3]
  };
  function parse(text, weeks) {
    const rows = String(text).split('\n').map(s => s.trim()).filter(Boolean);
    if (!rows.length) throw new Error('Write at least one line like: Deploy a release: 2: yes');
    if (rows.length > 7) throw new Error('Keep it to 7 tasks or fewer.');
    return rows.map(r => {
      const p = r.split(':').map(s => s.trim());
      if (p.length !== 3) throw new Error(`Each line needs three parts, task: week: yes or no. This one does not: "${r}"`);
      const lead = Number(p[1]);
      if (!Number.isInteger(lead) || lead < 1 || lead > 9) throw new Error(`The week for "${p[0]}" must be a whole number from 1 to 9.`);
      const tr = p[2].toLowerCase();
      if (tr !== 'yes' && tr !== 'no') throw new Error(`Write yes or no for whether a customer engineer is trained on "${p[0]}".`);
      return { task: p[0], lead, trained: tr === 'yes', late: lead > weeks };
    });
  }
  const MODE = w => (t) => w < t.lead ? 'shadow' : w === t.lead ? 'reverse' : 'alone';
  const LABEL = { shadow: 'FDE does it', reverse: 'Customer does it', alone: 'Customer alone' };
  CW.trace('fdhandshadow', {
    title: 'Shadow, then reverse shadow',
    sub: 'Write each task the customer team must own, the week they first do it with you watching, and whether a named person is trained. Each Step moves one week forward and shifts the work across.',
    ask: 'Your last day is in four weeks. Who will deploy, restore and change the prompts on the Monday after, and when did they last do it with you beside them?',
    rule: 'YOU DO, THEY WATCH \u2192 THEY DO, YOU WATCH \u2192 THEY DO IT ALONE',
    take: f => { const e = f[f.length - 1]; return e.bad.length ? `${e.bad.length} task${e.bad.length > 1 ? 's are' : ' is'} not handed over by the last week. Move the week earlier, train a named person, or keep it out of the handover and agree who supports it.` : 'Every task ends with the customer doing it alone at least once before you leave. That is what handed over means.'; },
    W: 660, H: 400,
    params: [
      { k: 'pick', label: 'Example', type: 'select', v: 'claims', opts: Object.entries(PRESET).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own plan']]) },
      { k: 'plan', label: 'Tasks, one per line: task: week the customer first does it: trained yes or no', type: 'area', v: PRESET.claims[1] },
      { k: 'weeks', label: 'Weeks until you leave', min: 2, max: 6, v: 4 }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) z.set({ plan: PRESET[z.p.pick][1], weeks: PRESET[z.p.pick][2] });
      else if (k === 'plan' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the insurer plan. The eval suite has no trained owner and starts in the last week.', set: { pick: 'claims', plan: PRESET.claims[1], weeks: 4 }, play: true },
      { t: 'Try the plan that runs out of time. Two tasks start after the FDE has gone.', set: { pick: 'late', plan: PRESET.late[1], weeks: 4 }, play: true },
      { t: 'Try the small team. Everything is done alone at least once before week 3 ends.', set: { pick: 'small', plan: PRESET.small[1], weeks: 3 }, play: true }
    ],
    code: {
      python: `def plan_weeks(tasks, weeks):
@w     for week in range(1, weeks + 1):
@m         for t in tasks:
@s             if week < t.lead:   mode = "FDE does it, customer watches"
@r             elif week == t.lead: mode = "customer does it, FDE watches"
@a             else:               mode = "customer alone"
@x     gaps = [t for t in tasks if t.lead >= weeks or not t.trained]
@e     return gaps`,
      typescript: `function planWeeks(tasks: Task[], weeks: number): Task[] {
@w   for (let week = 1; week <= weeks; week++) {
@m     for (const t of tasks) {
@s       if (week < t.lead) mode(t, "FDE does it, customer watches");
@r       else if (week === t.lead) mode(t, "customer does it, FDE watches");
@a       else mode(t, "customer alone");
     }
   }
@x   const gaps = tasks.filter((t) => t.lead >= weeks || !t.trained);
@e   return gaps;
}`
    },
    frames(p) {
      const weeks = Math.round(p.weeks);
      const rows = parse(p.plan, weeks);
      const fr = [{ ph: 0, w: 0, say: `<b>${rows.length} tasks</b> to hand over in <b>${weeks} weeks</b>. Each Step is one week.` }];
      for (let w = 1; w <= weeks; w++) {
        const m = rows.map(MODE(w));
        const n = k => m.filter(x => x === k).length;
        const swap = rows.filter((t, i) => m[i] === 'reverse').map(t => t.task);
        fr.push({ ph: 1, w, say: `Week ${w}. ${swap.length ? `The customer team does <b>${FDZ.esc(swap.join(', '))}</b> for the first time while you watch.` : 'No task changes hands this week.'} ${n('alone') ? `${n('alone')} task${n('alone') > 1 ? 's are' : ' is'} now done without you.` : ''}`, calc: `week ${w}: ${n('shadow')} FDE, ${n('reverse')} swap, ${n('alone')} alone`, line: n('reverse') ? 'r' : n('alone') ? 'a' : 's' });
      }
      const bad = rows.filter(t => t.lead >= weeks || !t.trained);
      fr.push({ ph: 2, w: weeks, say: bad.length ? `Check the last week. <b>${bad.length} task${bad.length > 1 ? 's' : ''}</b> never ran alone or has no trained person: ${FDZ.esc(bad.map(t => t.task).join(', '))}.` : 'Check the last week. Every task has a trained person and ran alone at least once.', calc: `gaps = ${bad.length}`, line: ['x', 'e'] });
      fr.forEach(f => { f.rows = rows; f.weeks = weeks; f.bad = bad; });
      return fr;
    },
    paint(z, f) {
      const c = z.col, rows = f.rows, W = f.weeks;
      const lx = 16, lw = 196, gx = lx + lw + 8, gw = z.W - gx - 16, cw = gw / W, top = 34;
      const rh = Math.min(38, (270 - top) / rows.length), bh = rh - 6;
      for (let w = 1; w <= W; w++) {
        const x = gx + (w - 1) * cw;
        D.text(z.g, 'Week ' + w, x + cw / 2, 22, { a: 'center', s: 11.5, b: true, c: w === f.w && f.ph === 1 ? c.ink : c.ink2 });
      }
      rows.forEach((t, i) => {
        const y = top + i * rh, flag = f.ph >= 2 && f.bad.includes(t);
        MLZ.rr(z.g, lx, y, lw, bh, 8, { fill: flag ? FDZ.tint(z, 'red', 0.2) : c.surf, stroke: flag ? FDZ.col(z, 'red') : c.line, w: flag ? 2 : 1 });
        const lab = t.task + (t.trained ? '' : ' (nobody trained)');
        D.text(z.g, lab, lx + 8, y + bh / 2 + 4, { s: MLZ.fit(z.g, lab, lw - 14, 12, { b: true }), b: true, c: c.ink });
        for (let w = 1; w <= W; w++) {
          const x = gx + (w - 1) * cw + 2;
          if (w > f.w) { MLZ.rr(z.g, x, y, cw - 4, bh, 6, { stroke: c.line, w: 1, dash: [4, 4] }); continue; }
          const m = MODE(w)(t), cl = m === 'shadow' ? 'purple' : m === 'reverse' ? 'orange' : (t.trained ? 'green' : 'red');
          MLZ.rr(z.g, x, y, cw - 4, bh, 6, { fill: FDZ.tint(z, cl, w === f.w && f.ph === 1 ? 0.5 : 0.3), stroke: FDZ.col(z, cl), w: 1 });
          const s = LABEL[m];
          D.text(z.g, s, x + (cw - 4) / 2, y + bh / 2 + 4, { a: 'center', s: MLZ.fit(z.g, s, cw - 12, 11, { b: true }), b: true, c: c.ink });
        }
      });
      const ly = top + rows.length * rh + 10;
      [['purple', 'FDE does it, customer watches'], ['orange', 'Customer does it, FDE watches'], ['green', 'Customer alone']].forEach(([cl, s], i) => {
        const x = 16 + i * 214;
        MLZ.rr(z.g, x, ly, 14, 14, 4, { fill: FDZ.tint(z, cl, 0.4), stroke: FDZ.col(z, cl), w: 1 });
        D.text(z.g, s, x + 20, ly + 11, { s: MLZ.fit(z.g, s, 186, 11.5), c: c.ink2 });
      });
      if (f.ph >= 2) FDZ.banner(z, f.bad.length ? `${f.bad.length} task${f.bad.length > 1 ? 's' : ''} not handed over by week ${W}` : `Handed over: every task ran alone by week ${W}`, !f.bad.length);
    }
  });
})();

/* =====================================================================================================
   6.2  Adoption funnel: from people who could use the tool to people who finish a task with it every week
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const PRESET = {
    claims: ['A made up insurer, claims handlers', 400, 300, 120, 90],
    clinic: ['A made up clinic, front desk staff', 120, 60, 50, 45],
    good: ['After six weeks of friction fixes', 400, 380, 290, 260]
  };
  const STAGES = [
    ['eligible', 'Could use it', 'people whose job includes the task'],
    ['activated', 'Signed in once', 'opened the tool at least once'],
    ['weekly', 'Used it this week', 'weekly active users'],
    ['completed', 'Finished a task', 'completed at least one real task this week']
  ];
  const FIX = {
    activated: 'Access and awareness. Check SSO groups and invites, show the tool inside the screen they already use, and have the team lead announce it.',
    weekly: 'Workflow fit. People tried it and went back to the old way. Sit with them, remove a step, and start a power user group.',
    completed: 'Quality and trust. People open it but do not finish. Read the traces of failed tasks, fix the top friction, and add those cases to the evals.'
  };
  CW.trace('fdadoptfunnel', {
    title: 'The adoption funnel',
    sub: 'Enter how many people could use the tool and how many reached each stage. Each Step adds one stage, works out how many made it from the stage before, and the last Step names the biggest drop and the fix to try first.',
    ask: 'The launch email went to 400 claims handlers. The sponsor asks how adoption is going. Is the number to report the 300 who signed in, or something else?',
    rule: 'ADOPTION = PEOPLE WHO FINISH A REAL TASK EACH WEEK \u00f7 PEOPLE WHO COULD',
    take: f => { const e = f[f.length - 1]; return `Weekly task completion is ${e.rate}% of the people who could use it, against a target of ${e.target}%. Fix the biggest drop first: ${e.worst[1].toLowerCase()}.`; },
    W: 660, H: 400,
    params: [
      { k: 'pick', label: 'Example', type: 'select', v: 'claims', opts: Object.entries(PRESET).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own numbers']]) },
      { k: 'eligible', label: 'People who could use it', min: 10, max: 1000, step: 10, v: 400 },
      { k: 'activated', label: 'Signed in at least once', min: 0, max: 1000, step: 5, v: 300 },
      { k: 'weekly', label: 'Used it this week', min: 0, max: 1000, step: 5, v: 120 },
      { k: 'completed', label: 'Finished a real task this week', min: 0, max: 1000, step: 5, v: 90 },
      { k: 'target', label: 'Target, percent of people who could', min: 10, max: 100, step: 5, v: 60 }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) { const t = PRESET[z.p.pick]; z.set({ eligible: t[1], activated: t[2], weekly: t[3], completed: t[4] }); }
      else if (k !== 'pick' && k !== 'target' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the insurer. Most people signed in, but far fewer came back in a normal week.', set: { pick: 'claims', eligible: 400, activated: 300, weekly: 120, completed: 90, target: 60 }, play: true },
      { t: 'Try the clinic. The drop is at the very start: half the staff never signed in.', set: { pick: 'clinic', eligible: 120, activated: 60, weekly: 50, completed: 45, target: 60 }, play: true },
      { t: 'Try the insurer after six weeks of friction fixes.', set: { pick: 'good', eligible: 400, activated: 380, weekly: 290, completed: 260, target: 60 }, play: true }
    ],
    code: {
      python: `def funnel(stages):
@s     names = list(stages)
@k     for prev, now in zip(names, names[1:]):
@r         keep = stages[now] / stages[prev]
@p         print(f"{prev} -> {now}: {keep:.0%}")
@w     worst = min(zip(names, names[1:]), key=lambda p: stages[p[1]] / stages[p[0]])
@a     rate = stages["completed"] / stages["eligible"]
@e     return rate, worst`,
      typescript: `function funnel(stages: Record<string, number>) {
@s   const names = Object.keys(stages);
   let worst = 1, lowest = 2;
@k   for (let i = 1; i < names.length; i++) {
@r     const keep = stages[names[i]] / stages[names[i - 1]];
@p     console.log(names[i - 1], "->", names[i], Math.round(keep * 100) + "%");
@w     if (keep < lowest) { lowest = keep; worst = i; }
   }
@a   const rate = stages.completed / stages.eligible;
@e   return { rate, worst: names[worst] };
}`
    },
    frames(p) {
      const v = STAGES.map(s => Math.round(p[s[0]]));
      for (let i = 1; i < v.length; i++) if (v[i] > v[i - 1]) throw new Error(`"${STAGES[i][1]}" cannot be more than "${STAGES[i - 1][1]}". Each stage is part of the one before.`);
      if (v[0] <= 0) throw new Error('At least one person must be able to use the tool.');
      const keep = v.map((x, i) => i ? (v[i - 1] ? Math.round(x / v[i - 1] * 100) : 0) : 100);
      const fr = [{ ph: 0, n: 1, say: `<b>${v[0]} people</b> have this task in their job. That is the base for every percentage.`, calc: `eligible = ${v[0]}`, line: 's' }];
      for (let i = 1; i < 4; i++) fr.push({ ph: 1, n: i + 1, say: `<b>${v[i]}</b> ${STAGES[i][2]}. That is ${keep[i]}% of the stage before.`, calc: `${v[i]} / ${v[i - 1]} = ${keep[i]}%`, line: ['k', 'r', 'p'] });
      let wi = 1;
      for (let i = 2; i < 4; i++) if (keep[i] < keep[wi]) wi = i;
      const rate = Math.round(v[3] / v[0] * 100), target = Math.round(p.target);
      fr.push({ ph: 2, n: 4, wi, say: `The biggest drop is into <b>${STAGES[wi][1].toLowerCase()}</b>, where only ${keep[wi]}% carry on. ${FIX[STAGES[wi][0]]}`, calc: `biggest drop: ${STAGES[wi - 1][1].toLowerCase()} to ${STAGES[wi][1].toLowerCase()}`, line: 'w' });
      fr.push({ ph: 3, n: 4, wi, say: `Report this number to the sponsor: <b>${rate}%</b> of the people who could use it finished a real task this week. Sign ins alone would have said ${Math.round(v[1] / v[0] * 100)}%.`, calc: `${v[3]} / ${v[0]} = ${rate}% (target ${target}%)`, line: ['a', 'e'] });
      fr.forEach(f => { f.v = v; f.keep = keep; f.rate = rate; f.target = target; f.worst = STAGES[wi]; f.wiAll = wi; });
      return fr;
    },
    paint(z, f) {
      const c = z.col, v = f.v, max = v[0];
      const bx = 196, bw = 300, top = 16, rh = 62;
      STAGES.forEach((s, i) => {
        const y = top + i * rh;
        if (i >= f.n) { MLZ.rr(z.g, 16, y, z.W - 32, 44, 8, { stroke: c.line, w: 1, dash: [5, 4] }); return; }
        const worst = f.ph >= 2 && i === f.wiAll;
        FDZ.node(z, 16, y, 170, 44, s[1], '', { on: i === f.n - 1 && f.ph < 2, col: worst ? 'red' : 'accent' });
        D.text(z.g, s[2], 24, y + 36, { s: MLZ.fit(z.g, s[2], 156, 10.5), c: c.ink2 });
        const w = Math.max(4, bw * v[i] / max);
        MLZ.rr(z.g, bx + (bw - w) / 2, y + 6, w, 32, 6, { fill: FDZ.tint(z, worst ? 'red' : i === 3 ? 'green' : 'accent', 0.45), stroke: FDZ.col(z, worst ? 'red' : i === 3 ? 'green' : 'accent'), w: 1.4 });
        D.text(z.g, String(v[i]), bx + bw / 2, y + 27, { a: 'center', s: 13, b: true, c: c.ink });
        if (i) FDZ.pill(z, 516, y + 10, `${f.keep[i]}% kept`, worst ? 'red' : f.keep[i] >= 75 ? 'green' : 'orange', { s: 11 });
      });
      if (f.ph >= 2) FDZ.node(z, 16, 268, z.W - 32, 82, `Fix first: ${f.worst[1].toLowerCase()}`, FIX[f.worst[0]], { on: f.ph === 2, col: 'orange' });
      if (f.ph >= 3) FDZ.banner(z, `Weekly task completion ${f.rate}% of eligible, target ${f.target}%`, f.rate >= f.target);
    }
  });
})();

/* =====================================================================================================
   6.2  Weekly friction fixes: rank what slows users down by hours lost, then fill this week's fix budget
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const PRESET = {
    claims: ['A made up insurer, week 3 of rollout', 'Retype the claim number: 80: 1: 10: 1\nSlow first answer: 120: 1: 15: 4\nAnswer cites the wrong policy page: 30: 6: 3: 3\nSign in again every hour: 200: 1: 4: 1\nNo export to the claims form: 60: 4: 5: 2', 3],
    clinic: ['A made up clinic front desk', 'Bot asks for the date twice: 40: 1: 20: 1\nCannot see the waiting list: 25: 3: 10: 2\nSpanish replies are poor: 10: 5: 6: 5', 2]
  };
  function parse(text) {
    const rows = String(text).split('\n').map(s => s.trim()).filter(Boolean);
    if (!rows.length) throw new Error('Write at least one line like: Retype the claim number: 80: 1: 10: 1');
    if (rows.length > 6) throw new Error('Keep it to 6 friction items or fewer.');
    return rows.map(r => {
      const p = r.split(':').map(s => s.trim());
      if (p.length !== 5) throw new Error(`Each line needs five parts, issue: users: minutes lost: times a week: days to fix. Check "${r}"`);
      const [users, mins, times, days] = p.slice(1).map(Number);
      if ([users, mins, times, days].some(x => !Number.isFinite(x) || x < 0)) throw new Error(`Use plain numbers of zero or more in "${r}".`);
      if (days <= 0) throw new Error(`Days to fix must be more than 0 in "${p[0]}".`);
      const hours = Math.round(users * mins * times / 60 * 10) / 10;
      return { name: p[0], users, mins, times, days, hours, per: Math.round(hours / days * 10) / 10 };
    });
  }
  CW.trace('fdadoptfriction', {
    title: 'This week\u2019s friction fixes',
    sub: 'List what slows users down, how many hit it, how many minutes each hit costs, how often, and how many days the fix takes. Each Step prices one item in hours lost a week, then the trace ranks them by hours saved per day of work and fills this week\u2019s budget.',
    ask: 'Users sent 30 complaints this week and you have three days. Do you fix the loudest one, the hardest one, or the one that costs the most hours?',
    rule: 'HOURS LOST A WEEK = USERS \u00d7 MINUTES \u00d7 TIMES \u00f7 60 \u2192 FIX THE MOST HOURS PER DAY OF WORK FIRST',
    take: f => { const e = f[f.length - 1]; return `This week: ${e.pick.map(r => r.name.toLowerCase()).join(', ') || 'nothing fits'}. That gives back about ${e.saved} hours a week. Tell users what you fixed, because the next complaint only comes if they see the last one acted on.`; },
    W: 660, H: 400,
    params: [
      { k: 'pick', label: 'Example', type: 'select', v: 'claims', opts: Object.entries(PRESET).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own list']]) },
      { k: 'list', label: 'Friction, one per line: issue: users: minutes lost: times a week: days to fix', type: 'area', v: PRESET.claims[1] },
      { k: 'cap', label: 'Days you can spend on fixes this week', min: 1, max: 10, v: 3 }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) z.set({ list: PRESET[z.p.pick][1], cap: PRESET[z.p.pick][2] });
      else if (k === 'list' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the insurer. The slow first answer costs the most hours but takes 4 days.', set: { pick: 'claims', list: PRESET.claims[1], cap: 3 }, play: true },
      { t: 'Give yourself 6 days and see the slow answer join the list.', set: { pick: 'claims', list: PRESET.claims[1], cap: 6 }, play: true },
      { t: 'Try the clinic. A small fix that hits every booking wins.', set: { pick: 'clinic', list: PRESET.clinic[1], cap: 2 }, play: true }
    ],
    code: {
      python: `def plan_fixes(items, days):
@h     for it in items:
@h2        it.hours = it.users * it.minutes * it.times / 60
@v         it.value = it.hours / it.days_to_fix
@o     items.sort(key=lambda it: it.value, reverse=True)
@g     chosen, used = [], 0
@g2    for it in items:
@f         if used + it.days_to_fix <= days:
@f2            chosen.append(it); used += it.days_to_fix
@e     return chosen`,
      typescript: `function planFixes(items: Item[], days: number): Item[] {
@h   for (const it of items) {
@h2    it.hours = (it.users * it.minutes * it.times) / 60;
@v     it.value = it.hours / it.daysToFix;
   }
@o   items.sort((a, b) => b.value - a.value);
@g   const chosen: Item[] = [];
@g2  let used = 0;
   for (const it of items) {
@f     if (used + it.daysToFix <= days) {
@f2      chosen.push(it); used += it.daysToFix;
     }
   }
@e   return chosen;
}`
    },
    frames(p) {
      const rows = parse(p.list), cap = Math.round(p.cap);
      const fr = [{ ph: 0, k: -1, say: `<b>${rows.length} friction items</b> and <b>${cap} days</b> to spend this week. First, price each one in hours lost.` }];
      rows.forEach((r, i) => fr.push({ ph: 1, k: i, say: `<b>${FDZ.esc(r.name)}</b>: ${r.users} users lose ${r.mins} min, ${r.times} times a week. That is <b>${r.hours} hours</b> a week, or ${r.per} hours saved for each of the ${r.days} days the fix takes.`, calc: `${r.users} \u00d7 ${r.mins} \u00d7 ${r.times} / 60 = ${r.hours} h, / ${r.days} d = ${r.per}`, line: ['h', 'h2', 'v'] }));
      const order = rows.slice().sort((a, b) => b.per - a.per);
      fr.push({ ph: 2, k: -1, order, say: `Sort by hours saved per day of work. <b>${FDZ.esc(order[0].name)}</b> comes first.`, calc: `order: ${order.map(r => r.per).join(', ')}`, line: 'o' });
      const pick = []; let used = 0;
      order.forEach(r => { if (used + r.days <= cap) { pick.push(r); used += r.days; } });
      const saved = Math.round(pick.reduce((a, r) => a + r.hours, 0) * 10) / 10;
      fr.push({ ph: 3, k: -1, order, pick, used, say: pick.length ? `Fill the ${cap} days from the top, skipping what does not fit: <b>${FDZ.esc(pick.map(r => r.name).join(', '))}</b>, ${used} days in all.` : `No single fix fits in ${cap} days. Split the smallest fix into parts or ask for more time.`, calc: `chosen ${used} of ${cap} days, saves ${saved} h a week`, line: ['g', 'g2', 'f', 'f2', 'e'] });
      fr.forEach(f => { f.rows = rows; f.cap = cap; f.pick = f.pick || []; f.saved = saved; f.pickAll = pick; });
      fr[fr.length - 1].pick = pick;
      return fr;
    },
    paint(z, f) {
      const c = z.col, list = f.order || f.rows, n = list.length;
      const top = 14, rh = Math.min(42, 262 / n), bh = rh - 6;
      const maxH = Math.max(...f.rows.map(r => r.hours), 1);
      list.forEach((r, i) => {
        const y = top + i * rh, idx = f.rows.indexOf(r);
        if (!f.order && f.k < idx) { MLZ.rr(z.g, 16, y, z.W - 32, bh, 8, { stroke: c.line, w: 1, dash: [5, 4] }); return; }
        const chosen = f.ph >= 3 && f.pick.includes(r);
        MLZ.rr(z.g, 16, y, 250, bh, 8, { fill: chosen ? FDZ.tint(z, 'green', 0.3) : c.surf, stroke: chosen ? FDZ.col(z, 'green') : f.k === idx ? FDZ.col(z, 'accent') : c.line, w: chosen || f.k === idx ? 2.2 : 1 });
        D.text(z.g, r.name, 26, y + bh / 2 + 4, { s: MLZ.fit(z.g, r.name, 232, 12, { b: true }), b: true, c: c.ink });
        const bw = 180 * r.hours / maxH;
        MLZ.rr(z.g, 278, y + bh / 2 - 8, Math.max(4, bw), 16, 5, { fill: FDZ.col(z, chosen ? 'green' : 'orange') });
        D.text(z.g, `${r.hours} h/wk`, 282 + Math.max(4, bw), y + bh / 2 + 4, { s: 11, b: true, c: c.ink });
        FDZ.pill(z, 548, y + bh / 2 - 10, `${r.per} h per day`, f.ph >= 2 && i === 0 ? 'purple' : 'accent', { s: 10 });
      });
      if (f.ph >= 3) {
        FDZ.meter(z, 16, 288, 420, 'Days used', f.used, f.cap, { lw: 80, col: 'green', fmt: v => `${v} of ${f.cap}` });
        D.text(z.g, `Saves about ${f.saved} hours a week`, 450, 301, { s: 12.5, b: true, c: c.ink });
        FDZ.banner(z, f.pick.length ? `Fix this week: ${f.pick.length} item${f.pick.length > 1 ? 's' : ''}, ${f.saved} hours a week back` : 'Nothing fits this week', f.pick.length ? true : false);
      }
    }
  });
})();

/* =====================================================================================================
   6.3  Pattern finder: cluster field issues from several customers and rank them by reach and pain
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const STOP = new Set('a an the to of in on for and or is are be it at by with from our we they their this that when not no can cannot does do every each all as into'.split(' '));
  const PRESET = {
    mixed: ['Issues from five made up customers', 'Bank: 4: export to csv fails on large reports\nHospital: 3: sso login loops after password change\nRetailer: 5: export to csv times out for big reports\nInsurer: 2: wants a purple theme\nBank: 3: sso login loop after reset\nLogistics: 4: csv export fails on reports over 10k rows\nHospital: 5: answers cite deleted documents'],
    one: ['One loud customer', 'Bank: 5: custom pdf layout for board pack\nBank: 5: board pack pdf needs bank logo\nBank: 4: pdf board pack page numbers\nRetailer: 2: export to csv slow']
  };
  const words = s => new Set(FDZ.words(s).filter(w => !STOP.has(w) && w.length > 1));
  const jac = (a, b) => { let i = 0; a.forEach(w => { if (b.has(w)) i++; }); const u = a.size + b.size - i; return u ? i / u : 0; };
  function parse(t) {
    const rows = String(t).split('\n').map(s => s.trim()).filter(Boolean);
    if (rows.length < 2) throw new Error('Write at least two issues, one per line: customer: pain 1 to 5: what happened');
    if (rows.length > 8) throw new Error('Keep it to 8 issues or fewer.');
    return rows.map(r => {
      const p = r.split(':').map(s => s.trim());
      if (p.length < 3) throw new Error(`Each line needs customer: pain: text. Check "${r}"`);
      const pain = Number(p[1]);
      if (!Number.isInteger(pain) || pain < 1 || pain > 5) throw new Error(`Pain must be a whole number from 1 to 5 in "${r}".`);
      const text = p.slice(2).join(' ');
      if (!words(text).size) throw new Error(`Describe the issue in a few words in "${r}".`);
      return { cust: p[0], pain, text, w: words(text) };
    });
  }
  CW.trace('fdfeedcluster', {
    title: 'Pattern finder: one-off or pattern?',
    sub: 'Paste field issues from several customers with a pain score. Each Step compares one issue with the groups found so far by shared words (Jaccard similarity), joins the closest group or starts a new one, then ranks the groups by customers reached times average pain.',
    ask: 'Three customers complain about exports in three different ways, and one big customer wants a purple theme. Which one should reach the product team first?',
    rule: 'SAME WORDS \u2192 SAME GROUP. SCORE = DISTINCT CUSTOMERS \u00d7 AVERAGE PAIN',
    take: f => { const e = f[f.length - 1], t = e.ranked[0]; return `Top group: "${t.label}", ${t.custs.size} customer${t.custs.size > 1 ? 's' : ''}, score ${t.score}. ${t.custs.size >= 3 ? 'That is a pattern worth a feature request with evidence.' : 'One or two customers is still a one-off. Solve it in the field or with a template and keep watching.'}`; },
    W: 660, H: 400,
    params: [
      { k: 'pick', label: 'Example', type: 'select', v: 'mixed', opts: Object.entries(PRESET).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own issues']]) },
      { k: 'list', label: 'Issues, one per line: customer: pain 1 to 5: what happened', type: 'area', v: PRESET.mixed[1] },
      { k: 'th', label: 'Join a group when similarity is at least', min: 0.1, max: 0.8, step: 0.05, v: 0.25 }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) z.set({ list: PRESET[z.p.pick][1] });
      else if (k === 'list' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play five customers. The csv export issue appears three times in different words.', set: { pick: 'mixed', list: PRESET.mixed[1], th: 0.25 }, play: true },
      { t: 'Raise the threshold to 0.6. Groups split, and the pattern disappears. Too strict hides patterns.', set: { pick: 'mixed', list: PRESET.mixed[1], th: 0.6 }, play: true },
      { t: 'Try one loud customer. Many tickets, high pain, but one customer is still one customer.', set: { pick: 'one', list: PRESET.one[1], th: 0.25 }, play: true }
    ],
    code: {
      python: `def cluster(issues, threshold=0.25):
@g     groups = []
@l     for issue in issues:
@s         scores = [jaccard(issue.words, g.words) for g in groups]
@j         if scores and max(scores) >= threshold:
@j2            groups[scores.index(max(scores))].add(issue)
@n         else:
@n2            groups.append(Group(issue))
@r     for g in groups:
@r2        g.score = len(g.customers) * g.average_pain
@e     return sorted(groups, key=lambda g: g.score, reverse=True)`,
      typescript: `function cluster(issues: Issue[], threshold = 0.25): Group[] {
@g   const groups: Group[] = [];
@l   for (const issue of issues) {
@s     const scores = groups.map((g) => jaccard(issue.words, g.words));
     const best = Math.max(-1, ...scores);
@j     if (best >= threshold) {
@j2      groups[scores.indexOf(best)].add(issue);
@n     } else {
@n2      groups.push(new Group(issue));
     }
   }
@r   for (const g of groups) {
@r2    g.score = g.customers.size * g.averagePain;
   }
@e   return groups.sort((a, b) => b.score - a.score);
}`
    },
    frames(p) {
      const rows = parse(p.list), th = Math.round(p.th * 100) / 100;
      const groups = [], fr = [{ ph: 0, k: -1, gs: [], say: `<b>${rows.length} issues</b> from <b>${new Set(rows.map(r => r.cust.toLowerCase())).size} customers</b>. Each Step places one issue.` }];
      const snap = () => groups.map(g => ({ id: g.id, label: g.label, items: g.items.slice(), custs: new Set(g.custs), w: new Set(g.w), pain: g.pain }));
      rows.forEach((r, i) => {
        const sc = groups.map(g => jac(r.w, g.w));
        const best = sc.length ? Math.max(...sc) : -1, bi = sc.indexOf(best);
        let say, calc, line;
        if (best >= th) {
          const g = groups[bi]; g.items.push(i); g.custs.add(r.cust.toLowerCase()); r.w.forEach(w => g.w.add(w)); g.pain += r.pain;
          say = `<b>${FDZ.esc(r.cust)}</b>: "${FDZ.esc(r.text)}" shares words with group ${bi + 1} (similarity ${best.toFixed(2)}), so it joins.`;
          calc = `issue ${i + 1}: best ${best.toFixed(2)} \u2265 ${th} \u2192 group ${bi + 1}`; line = ['s', 'j', 'j2'];
        } else {
          groups.push({ id: groups.length + 1, label: r.text, items: [i], custs: new Set([r.cust.toLowerCase()]), w: new Set(r.w), pain: r.pain });
          say = `<b>${FDZ.esc(r.cust)}</b>: "${FDZ.esc(r.text)}" ${sc.length ? `is not close enough to any group (best ${best.toFixed(2)})` : 'is the first issue'}, so it starts group ${groups.length}.`;
          calc = `issue ${i + 1}: ${sc.length ? `best ${best.toFixed(2)} < ${th}` : 'first'} \u2192 new group ${groups.length}`; line = sc.length ? ['s', 'n', 'n2'] : ['l', 'n2'];
        }
        fr.push({ ph: 1, k: i, gs: snap(), say, calc, line });
      });
      const ranked = snap().map(g => Object.assign(g, { score: Math.round(g.custs.size * g.pain / g.items.length * 10) / 10 })).sort((a, b) => b.score - a.score);
      fr.push({ ph: 2, k: rows.length, gs: ranked, ranked, say: `Score each group: distinct customers times average pain. <b>"${FDZ.esc(ranked[0].label)}"</b> leads with ${ranked[0].custs.size} customer${ranked[0].custs.size > 1 ? 's' : ''} and a score of ${ranked[0].score}.`, calc: ranked.slice(0, 3).map((g, i) => `#${i + 1} ${g.custs.size} cust \u00d7 ${(g.pain / g.items.length).toFixed(1)} = ${g.score}`), line: ['r', 'r2', 'e'] });
      fr.forEach(f => { f.rows = rows; f.ranked = ranked; });
      return fr;
    },
    paint(z, f) {
      const c = z.col, rows = f.rows, cols = ['accent', 'orange', 'purple', 'green', 'teal', 'red', 'ink2', 'cv'];
      const gOf = i => f.gs.findIndex(g => g.items.includes(i));
      const rh = Math.min(38, 300 / rows.length);
      rows.forEach((r, i) => {
        const y = 14 + i * rh;
        if (i > f.k && f.ph < 2) { MLZ.rr(z.g, 16, y, 300, rh - 6, 7, { stroke: c.line, w: 1, dash: [5, 4] }); return; }
        const g = gOf(i), cl = cols[(f.gs[g].id - 1) % cols.length];
        MLZ.rr(z.g, 16, y, 300, rh - 6, 7, { fill: FDZ.tint(z, cl, i === f.k ? 0.4 : 0.2), stroke: i === f.k ? FDZ.col(z, cl) : c.line, w: i === f.k ? 2.2 : 1 });
        const s = `${r.cust}: ${r.text}`;
        D.text(z.g, s, 24, y + (rh - 6) / 2 + 4, { s: MLZ.fit(z.g, s, 250, 11.5), c: c.ink });
        FDZ.pill(z, 282, y + (rh - 6) / 2 - 9, 'G' + f.gs[g].id, cl, { s: 9.5 });
      });
      const gs = f.gs.slice(0, 5), gh = 58;
      gs.forEach((g, j) => {
        const y = 14 + j * (gh + 6), idx = j;
        const orig = f.ph >= 2 ? f.ranked.indexOf(g) : idx;
        const title = (f.ph >= 2 ? `#${orig + 1} G${g.id}: ` : `G${g.id}: `) + g.label;
        const body = `${g.items.length} issue${g.items.length > 1 ? 's' : ''}, ${g.custs.size} customer${g.custs.size > 1 ? 's' : ''}` + (f.ph >= 2 ? `, score ${g.score}` : '');
        FDZ.node(z, 332, y, z.W - 348, gh, title, body, { col: cols[(g.id - 1) % cols.length], on: f.ph >= 2 && orig === 0, tag: g.custs.size >= 3 ? 'pattern' : 'one-off', tagCol: g.custs.size >= 3 ? 'green' : 'ink2' });
      });
      if (f.gs.length > 5) D.text(z.g, `+ ${f.gs.length - 5} more groups`, 340, 14 + 5 * (gh + 6) + 12, { s: 11, c: c.ink2 });
      if (f.ph >= 2) { const t = f.ranked[0]; FDZ.banner(z, t.custs.size >= 3 ? `Pattern: ${t.custs.size} customers. Write the feature request` : `Top group is a one-off (${t.custs.size} customer${t.custs.size > 1 ? 's' : ''})`, t.custs.size >= 3 ? true : undefined); }
    }
  });
})();

/* =====================================================================================================
   6.3  Field report review: check a feature request against the bar a product manager will use
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const EVID = { none: ['No evidence yet', 0], quotes: ['User quotes', 1], traces: ['Traces and time lost', 2], evals: ['A failing eval slice with traces', 3] };
  const PRESET = {
    weak: ['A weak request', 'Add a CSV export button', 'feature', 1, 0, 'quotes', false, true],
    strong: ['A strong request', 'Analysts cannot get reports over 10k rows into their own tools', 'need', 4, 900, 'evals', true, false],
    mid: ['Almost there', 'Handlers retype the claim number from the claims screen', 'need', 2, 300, 'traces', true, false]
  };
  const PM = [
    ['Problem, not solution', 'Tell me the problem first. If you hand me a button, I cannot tell whether a button is the best fix.', 'Good, a problem I can test other fixes against.'],
    ['Evidence', 'I need more than a quote. Show me traces, minutes lost or a failing eval slice.', 'This evidence is something I can check myself.'],
    ['Reach', 'One customer is a custom job. Who else has this?', 'Several customers, so it is a product problem.'],
    ['Money at stake', 'What revenue does this block or risk? Rough is fine.', 'Clear revenue at stake, I can weigh it against the roadmap.'],
    ['Workaround cost', 'What does it cost them to live with it today?', 'Known workaround cost, so I know how urgent it is.'],
    ['No promise made', 'Did someone promise a date to the customer? That ties my hands. Please walk it back with the account team.', 'No promises made. Thank you, that keeps our options open.']
  ];
  CW.trace('fdfeedreport', {
    title: 'Would product accept this request?',
    sub: 'Fill in a feature request as you would after a customer visit. Each Step checks one bar a product manager uses and shows the kind of reply you would get.',
    ask: 'You write "add a CSV export button, the bank wants it by June" in the product channel. Why does it get one thumbs up and no reply?',
    rule: 'NEED + EVIDENCE + REACH + MONEY + WORKAROUND COST, AND NO PROMISED DATE',
    take: f => { const e = f[f.length - 1]; return e.score >= 5 ? `Score ${e.score} of 6. Product can weigh this against the roadmap. Send it as a short RFC and link the evidence.` : `Score ${e.score} of 6. Fix the red rows before you send it. A weak request is easy to say no to, even when the problem is real.`; },
    W: 660, H: 400,
    params: [
      { k: 'pick', label: 'Example', type: 'select', v: 'weak', opts: Object.entries(PRESET).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own request']]) },
      { k: 'title', label: 'The request in one line', type: 'text', v: PRESET.weak[1] },
      { k: 'frame', label: 'Written as', type: 'select', v: 'feature', opts: [['need', 'A user need or problem'], ['feature', 'A feature or solution']] },
      { k: 'custs', label: 'Customers with the same problem', min: 1, max: 10, v: 1 },
      { k: 'arr', label: 'Revenue at stake, thousands a year (0 if unknown)', min: 0, max: 2000, step: 50, v: 0 },
      { k: 'evid', label: 'Evidence', type: 'select', v: 'quotes', opts: Object.entries(EVID).map(([k, t]) => [k, t[0]]) },
      { k: 'work', label: 'Workaround cost is known', type: 'check', v: false },
      { k: 'promise', label: 'A date was promised to the customer', type: 'check', v: true }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) { const t = PRESET[z.p.pick]; z.set({ title: t[1], frame: t[2], custs: t[3], arr: t[4], evid: t[5], work: t[6], promise: t[7] }); }
      else if (k !== 'pick' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the weak request. It names a button, has one customer and a promised date.', set: { pick: 'weak', title: PRESET.weak[1], frame: 'feature', custs: 1, arr: 0, evid: 'quotes', work: false, promise: true }, play: true },
      { t: 'Play the strong request. The same problem, written as a need with an eval slice and four customers.', set: { pick: 'strong', title: PRESET.strong[1], frame: 'need', custs: 4, arr: 900, evid: 'evals', work: true, promise: false }, play: true },
      { t: 'Try the one that is almost there, then raise the customers to 3.', set: { pick: 'mid', title: PRESET.mid[1], frame: 'need', custs: 2, arr: 300, evid: 'traces', work: true, promise: false }, play: true }
    ],
    code: {
      python: `def review(req):
@n     need = req.framing == "need"
@v     evidence = req.evidence in ("traces", "evals")
@r     reach = req.customers >= 3
@m     money = req.revenue_at_stake > 0
@w     workaround = req.workaround_cost_known
@p     no_promise = not req.date_promised
@s     score = sum([need, evidence, reach, money, workaround, no_promise])
@e     return score >= 5 and no_promise`,
      typescript: `function review(req: Request): boolean {
@n   const need = req.framing === "need";
@v   const evidence = ["traces", "evals"].includes(req.evidence);
@r   const reach = req.customers >= 3;
@m   const money = req.revenueAtStake > 0;
@w   const workaround = req.workaroundCostKnown;
@p   const noPromise = !req.datePromised;
@s   const score = [need, evidence, reach, money, workaround, noPromise].filter(Boolean).length;
@e   return score >= 5 && noPromise;
}`
    },
    frames(p) {
      if (!FDZ.words(p.title).length) throw new Error('Write the request in one line.');
      const pass = [p.frame === 'need', EVID[p.evid][1] >= 2, p.custs >= 3, p.arr > 0, !!p.work, !p.promise];
      const val = [p.frame === 'need' ? 'a need' : 'a solution', EVID[p.evid][0], `${p.custs} customer${p.custs > 1 ? 's' : ''}`, p.arr > 0 ? `${p.arr}k a year` : 'unknown', p.work ? 'known' : 'unknown', p.promise ? 'date promised' : 'none'];
      const keys = ['n', 'v', 'r', 'm', 'w', 'p'];
      const fr = [{ ph: 0, k: -1, say: `The request: <b>${FDZ.esc(p.title)}</b>. Six checks follow, the ones a product manager runs in their head.` }];
      let sc = 0;
      PM.forEach((q, i) => { if (pass[i]) sc++; fr.push({ ph: 1, k: i, say: `<b>${q[0]}</b>: ${val[i]}. ${pass[i] ? 'Pass.' : 'Not yet.'} The PM: \u201c${pass[i] ? q[2] : q[1]}\u201d`, calc: `${q[0].toLowerCase()}: ${pass[i] ? '\u2713' : '\u2717'} (score ${sc})`, line: keys[i] }); });
      const ok = sc >= 5 && pass[5];
      fr.push({ ph: 2, k: 6, say: ok ? `<b>${sc} of 6.</b> Ready for product review.` : `<b>${sc} of 6.</b> ${pass[5] ? 'Strengthen the red rows first.' : 'A promised date blocks it whatever the score. Walk it back with the account team first.'}`, calc: `score ${sc} of 6 \u2192 ${ok ? 'send' : 'fix first'}`, line: ['s', 'e'] });
      fr.forEach(f => { f.pass = pass; f.val = val; f.score = sc; f.ok = ok; });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      FDZ.node(z, 16, 12, z.W - 32, 44, 'Request', z.p.title, { on: f.ph === 0, col: 'accent' });
      PM.forEach((q, i) => {
        const y = 66 + i * 40;
        if (i > f.k) { MLZ.rr(z.g, 16, y, 300, 34, 7, { stroke: c.line, w: 1, dash: [5, 4] }); D.text(z.g, q[0], 26, y + 21, { s: 11.5, c: c.ink2 }); return; }
        const ok = f.pass[i];
        MLZ.rr(z.g, 16, y, 300, 34, 7, { fill: FDZ.tint(z, ok ? 'green' : 'red', i === f.k ? 0.38 : 0.2), stroke: FDZ.col(z, ok ? 'green' : 'red'), w: i === f.k ? 2.2 : 1 });
        D.text(z.g, q[0], 26, y + 21, { s: 12, b: true, c: c.ink });
        const v = f.val[i];
        D.text(z.g, v, 304, y + 21, { a: 'right', s: MLZ.fit(z.g, v, 140, 11), c: c.ink2 });
      });
      if (f.k >= 0 && f.k < 6) { const q = PM[f.k], ok = f.pass[f.k]; FDZ.node(z, 332, 66, z.W - 348, 120, 'Product manager', ok ? q[2] : q[1], { on: true, col: ok ? 'green' : 'orange' }); }
      else if (f.k >= 6) { const miss = PM.filter((q, i) => !f.pass[i]).map(q => q[0].toLowerCase()); FDZ.node(z, 332, 66, z.W - 348, 120, 'Product manager, summing up', miss.length ? `Still missing: ${miss.join(', ')}.` : 'Everything I need is here. Let us review it this week.', { on: true, col: miss.length ? 'orange' : 'green' }); }
      if (f.k >= 0) FDZ.meter(z, 332, 204, z.W - 348, 'Score', Math.min(f.score, f.pass.slice(0, Math.min(f.k + 1, 6)).filter(Boolean).length), 6, { lw: 52, col: 'green', fmt: v => `${v} of 6` });
      if (f.ph >= 2) { FDZ.node(z, 332, 236, z.W - 348, 72, f.ok ? 'Send it as an RFC' : 'Fix it first', f.ok ? 'Link the traces and the eval slice, name the customers in the internal copy only.' : 'Red rows are the questions product will ask you anyway.', { on: true, col: f.ok ? 'green' : 'red' }); FDZ.banner(z, f.ok ? `Ready for product review: ${f.score} of 6` : `Not ready: ${f.score} of 6`, f.ok); }
    }
  });
})();

/* =====================================================================================================
   6.4  Keep or toss: score a field fix on reach, lifetime and upkeep, then productise, template or throw away
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const LIFE = { weeks: ['A few weeks (a one off migration)', 0, 30], months: ['Some months (until a product feature lands)', 1, 90], years: ['Years (runs every day for good)', 2, 90] };
  const PRESET = {
    groovy: ['A one afternoon retention script', 'Nightly retention cleanup script for one bank', 1, 'years', 6, false, true],
    conn: ['A connector three customers need', 'Connector to a common document management system', 4, 'years', 10, true, false],
    mig: ['A data migration helper', 'One time import of last year\u2019s tickets', 1, 'weeks', 0, true, false]
  };
  CW.trace('fdreusekeep', {
    title: 'Keep or toss: what happens to this field fix?',
    sub: 'Describe a fix you wrote at a customer. Each Step scores one question: how many customers need it, how long it must live, and how many hours a month it costs to keep custom. The last Step says productise, make it a template, or throw it away on a set date.',
    ask: 'You wrote a cleanup script in one afternoon for one bank. Five years later someone still has to keep it running. When should that decision have been made?',
    rule: 'SCORE = REACH + LIFETIME + UPKEEP \u2192 5 OR MORE PRODUCTISE, 3 TO 4 TEMPLATE, 2 OR LESS THROW AWAY WITH A DATE',
    take: f => { const e = f[f.length - 1]; return e.verdict === 'product' ? 'Several customers, a long life and real upkeep: move it into the product, through the product team\u2019s review, and delete the field copies.' : e.verdict === 'template' ? 'Worth keeping, not yet worth the product. Make it a versioned template or connector with a named owner and a support policy.' : `Write the expiry date into the file header now (${e.exp} days) and delete it on that day. A script with no end date becomes a product nobody chose to build.`; },
    W: 660, H: 400,
    params: [
      { k: 'pick', label: 'Example', type: 'select', v: 'groovy', opts: Object.entries(PRESET).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own fix']]) },
      { k: 'what', label: 'The fix', type: 'text', v: PRESET.groovy[1] },
      { k: 'custs', label: 'Customers who need it', min: 1, max: 20, v: 1 },
      { k: 'life', label: 'How long must it live?', type: 'select', v: 'years', opts: Object.entries(LIFE).map(([k, t]) => [k, t[0]]) },
      { k: 'hours', label: 'Hours a month to keep it working', min: 0, max: 40, v: 6 },
      { k: 'owner', label: 'Someone at the customer will own it after you leave', type: 'check', v: false },
      { k: 'fork', label: 'It patches the product\u2019s own code', type: 'check', v: true }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) { const t = PRESET[z.p.pick]; z.set({ what: t[1], custs: t[2], life: t[3], hours: t[4], owner: t[5], fork: t[6] }); }
      else if (k !== 'pick' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the retention script. One customer, but it lives for years with no owner.', set: { pick: 'groovy', what: PRESET.groovy[1], custs: 1, life: 'years', hours: 6, owner: false, fork: true }, play: true },
      { t: 'Try the connector three customers need. Reach and upkeep make it a product candidate.', set: { pick: 'conn', what: PRESET.conn[1], custs: 4, life: 'years', hours: 10, owner: true, fork: false }, play: true },
      { t: 'Try the one time import. It should be thrown away on a date.', set: { pick: 'mig', what: PRESET.mig[1], custs: 1, life: 'weeks', hours: 0, owner: true, fork: false }, play: true }
    ],
    code: {
      python: `def keep_or_toss(customers, lifetime, hours_a_month):
@r     reach = 2 if customers >= 3 else 1 if customers == 2 else 0
@l     life = {"weeks": 0, "months": 1, "years": 2}[lifetime]
@u     upkeep = 2 if hours_a_month > 8 else 1 if hours_a_month >= 3 else 0
@s     score = reach + life + upkeep
@p     if score >= 5: return "productise"
@t     if score >= 3: return "template with an owner"
@x     return "throwaway with an expiry date"`,
      typescript: `function keepOrToss(customers: number, lifetime: string, hoursAMonth: number): string {
@r   const reach = customers >= 3 ? 2 : customers === 2 ? 1 : 0;
@l   const life = ({ weeks: 0, months: 1, years: 2 } as Record<string, number>)[lifetime];
@u   const upkeep = hoursAMonth > 8 ? 2 : hoursAMonth >= 3 ? 1 : 0;
@s   const score = reach + life + upkeep;
@p   if (score >= 5) return "productise";
@t   if (score >= 3) return "template with an owner";
@x   return "throwaway with an expiry date";
}`
    },
    frames(p) {
      if (!FDZ.words(p.what).length) throw new Error('Describe the fix in a few words.');
      const c = Math.round(p.custs), h = Math.round(p.hours);
      const r = c >= 3 ? 2 : c === 2 ? 1 : 0, l = LIFE[p.life][1], u = h > 8 ? 2 : h >= 3 ? 1 : 0, s = r + l + u;
      const verdict = s >= 5 ? 'product' : s >= 3 ? 'template' : 'toss', exp = LIFE[p.life][2];
      const fr = [{ ph: 0, say: `The fix: <b>${FDZ.esc(p.what)}</b>. Three questions decide its future.` }];
      fr.push({ ph: 1, say: `Reach: <b>${c} customer${c > 1 ? 's' : ''}</b> need it. ${r === 2 ? 'Three or more is a pattern.' : r === 1 ? 'Two is a hint of a pattern.' : 'One customer is a one-off.'}`, calc: `reach = ${r}`, line: 'r' });
      fr.push({ ph: 2, say: `Lifetime: <b>${LIFE[p.life][0].toLowerCase()}</b>. ${l === 2 ? 'Code that runs for years is a product, whether you meant it or not.' : l === 1 ? 'It must survive until something replaces it.' : 'Short lived code can be thrown away.'}`, calc: `${r} + life ${l} = ${r + l}`, line: 'l' });
      fr.push({ ph: 3, say: `Upkeep: about <b>${h} hours a month</b> to keep it working as custom code. ${u === 2 ? 'That is real, repeated cost.' : u === 1 ? 'Some cost every month.' : 'Almost free to keep.'}`, calc: `${r + l} + upkeep ${u} = ${s}`, line: 'u' });
      const warn = [];
      if (!p.owner && l > 0) warn.push('nobody at the customer will own it after you leave');
      if (p.fork) warn.push('it patches product code, so it will break on the next upgrade');
      fr.push({ ph: 4, verdict, exp, warn, say: `${verdict === 'product' ? `<b>${s} points: productise.</b> Write the field note and RFC, and move it into the product.` : verdict === 'template' ? `<b>${s} points: make it a template or connector</b> with a version, an owner and a support policy.` : `<b>${s} points: throw it away on a date.</b> Put an expiry ${exp} days out in the file header.`}${warn.length ? ` Watch out: ${warn.join(', and ')}.` : ''}`, calc: `${s} \u2192 ${verdict === 'product' ? 'productise' : verdict === 'template' ? 'template' : `throwaway, expires in ${exp} days`}`, line: verdict === 'product' ? ['s', 'p'] : verdict === 'template' ? ['s', 't'] : ['s', 'x'] });
      fr.forEach(f => { f.r = r; f.l = l; f.u = u; f.s = s; f.verdict = verdict; f.exp = exp; f.warn = warn; });
      return fr;
    },
    paint(z, f) {
      const c = z.col, p = z.p;
      FDZ.node(z, 16, 12, z.W - 32, 48, 'Field fix', p.what, { on: f.ph === 0, col: 'accent' });
      const qs = [['Reach', `${Math.round(p.custs)} customer${p.custs > 1 ? 's' : ''}`, f.r], ['Lifetime', p.life, f.l], ['Upkeep', `${Math.round(p.hours)} h a month`, f.u]];
      const w = (z.W - 32 - 24) / 3;
      qs.forEach((q, i) => {
        const x = 16 + i * (w + 12);
        if (f.ph < i + 1) { FDZ.node(z, x, 74, w, 70, q[0], 'waiting', { dim: true, dash: [5, 4] }); return; }
        FDZ.node(z, x, 74, w, 70, q[0], q[1], { on: f.ph === i + 1, col: 'orange', tag: `+${q[2]}` });
      });
      const X0 = 40, Wd = z.W - 80, Y = 176;
      D.text(z.g, 'Score out of 6', X0, Y - 8, { s: 12, b: true, c: c.ink2 });
      MLZ.rr(z.g, X0, Y, Wd, 22, 8, { fill: c.bg, stroke: c.line, w: 1 });
      const got = (f.ph >= 1 ? f.r : 0) + (f.ph >= 2 ? f.l : 0) + (f.ph >= 3 ? f.u : 0);
      if (got > 0) MLZ.rr(z.g, X0 + 2, Y + 2, (Wd - 4) * got / 6, 18, 6, { fill: FDZ.col(z, 'purple') });
      [[3, 'template'], [5, 'productise']].forEach(([v, lab]) => { const x = X0 + Wd * v / 6; D.line(z.g, x, Y - 4, x, Y + 28, c.red, 1.6, [4, 3]); D.text(z.g, `${v}: ${lab}`, x, Y + 40, { a: 'center', s: 10.5, b: true, c: c.ink2 }); });
      D.text(z.g, String(got), X0 + Wd, Y - 8, { a: 'right', s: 13, b: true, c: c.ink });
      if (f.ph >= 4) {
        const t = f.verdict === 'product' ? 'Productise' : f.verdict === 'template' ? 'Template or connector with an owner' : `Throwaway: delete in ${f.exp} days`;
        FDZ.node(z, 16, 232, f.warn.length ? 300 : z.W - 32, 76, t, f.verdict === 'product' ? 'Field note, RFC, product review, then delete the field copies.' : f.verdict === 'template' ? 'Version it, name an owner, write a support policy.' : 'Expiry date in the file header, listed in the script register.', { on: true, col: f.verdict === 'toss' ? 'orange' : 'green' });
        if (f.warn.length) FDZ.node(z, 328, 232, z.W - 344, 76, 'Watch out', f.warn.map(w => w[0].toUpperCase() + w.slice(1)).join('. ') + '.', { on: true, col: 'red', s: 10.5 });
        FDZ.banner(z, t, f.warn.length ? undefined : true);
      }
    }
  });
})();

/* =====================================================================================================
   6.4  Reuse ratio: add engagements one by one and watch shared and custom modules, and the upkeep they bring
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const PRESET = {
    grow: ['A team that builds accelerators', 'Bank: 2: 8\nHospital: 5: 5\nRetailer: 7: 3\nInsurer: 8: 2\nLogistics: 9: 2', 4],
    snow: ['Every install a snowflake', 'Bank: 2: 8\nHospital: 2: 9\nRetailer: 3: 8\nInsurer: 2: 10\nLogistics: 2: 9', 4]
  };
  function parse(t) {
    const rows = String(t).split('\n').map(s => s.trim()).filter(Boolean);
    if (!rows.length) throw new Error('Write at least one engagement like: Bank: 2: 8');
    if (rows.length > 6) throw new Error('Keep it to 6 engagements or fewer.');
    return rows.map(r => {
      const p = r.split(':').map(s => s.trim());
      if (p.length !== 3) throw new Error(`Each line needs name: shared modules: custom modules. Check "${r}"`);
      const sh = Number(p[1]), cu = Number(p[2]);
      if (![sh, cu].every(x => Number.isInteger(x) && x >= 0 && x <= 30)) throw new Error(`Use whole numbers from 0 to 30 in "${r}".`);
      if (sh + cu === 0) throw new Error(`"${p[0]}" needs at least one module.`);
      return { name: p[0], sh, cu };
    });
  }
  CW.trace('fdreuseratio', {
    title: 'Reuse ratio and the upkeep it saves',
    sub: 'List your engagements in order with how many modules came from shared accelerators and how many were written custom. Each Step adds one engagement, works out its reuse ratio and adds its custom modules to the monthly upkeep you carry.',
    ask: 'Your fifth customer goes live. Is your team faster than at the first one, or carrying five different systems that each need care every month?',
    rule: 'REUSE RATIO = SHARED \u00f7 (SHARED + CUSTOM). UPKEEP = ALL CUSTOM MODULES \u00d7 HOURS EACH A MONTH',
    take: f => { const e = f[f.length - 1]; return e.up ? `Reuse rose from ${e.first}% to ${e.last}%, and each new customer added less upkeep. That is field work turning into product.` : `Reuse stayed near ${e.last}% and upkeep reached ${e.load} hours a month. Each install is a snowflake, the services margin trap in numbers.`; },
    W: 660, H: 400,
    params: [
      { k: 'pick', label: 'Example', type: 'select', v: 'grow', opts: Object.entries(PRESET).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own engagements']]) },
      { k: 'list', label: 'Engagements in order, one per line: name: shared modules: custom modules', type: 'area', v: PRESET.grow[1] },
      { k: 'hrs', label: 'Hours a month to keep one custom module working', min: 1, max: 10, v: 4 }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) z.set({ list: PRESET[z.p.pick][1], hrs: PRESET[z.p.pick][2] });
      else if (k === 'list' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the team that builds accelerators. Shared modules grow with every engagement.', set: { pick: 'grow', list: PRESET.grow[1], hrs: 4 }, play: true },
      { t: 'Play every install a snowflake. The upkeep keeps climbing.', set: { pick: 'snow', list: PRESET.snow[1], hrs: 4 }, play: true },
      { t: 'Set 8 hours per custom module on the snowflake team and watch the load.', set: { pick: 'snow', list: PRESET.snow[1], hrs: 8 }, play: true }
    ],
    code: {
      python: `def reuse(engagements, hours_each):
@i     load = 0
@l     for name, shared, custom in engagements:
@r         ratio = shared / (shared + custom)
@u         load += custom * hours_each
@p         print(name, f"{ratio:.0%}", load, "hours a month")
@e     return load`,
      typescript: `function reuse(engagements: [string, number, number][], hoursEach: number): number {
@i   let load = 0;
@l   for (const [name, shared, custom] of engagements) {
@r     const ratio = shared / (shared + custom);
@u     load += custom * hoursEach;
@p     console.log(name, Math.round(ratio * 100) + "%", load, "hours a month");
   }
@e   return load;
}`
    },
    frames(p) {
      const rows = parse(p.list), hrs = Math.round(p.hrs);
      let load = 0;
      const fr = [{ ph: 0, n: 0, load: 0, say: `<b>${rows.length} engagements</b>, each custom module costing about <b>${hrs} hours a month</b> to keep working.`, line: 'i' }];
      rows.forEach((r, i) => {
        const ratio = Math.round(r.sh / (r.sh + r.cu) * 100);
        load += r.cu * hrs; r.ratio = ratio; r.load = load;
        fr.push({ ph: 1, n: i + 1, load, say: `<b>${FDZ.esc(r.name)}</b>: ${r.sh} shared and ${r.cu} custom modules, so <b>${ratio}%</b> reuse. Its custom modules add ${r.cu * hrs} hours, total upkeep now ${load} hours a month.`, calc: `${r.sh} / ${r.sh + r.cu} = ${ratio}%, load ${load} h`, line: ['l', 'r', 'u', 'p'] });
      });
      const first = rows[0].ratio, last = rows[rows.length - 1].ratio, up = rows.length > 1 && last - first >= 20;
      fr.push({ ph: 2, n: rows.length, load, say: up ? `Reuse grew from ${first}% to ${last}%. New customers cost less to start and less to keep.` : `Reuse went from ${first}% to ${last}%. The team writes the same kinds of things again and again.`, calc: `trend ${first}% \u2192 ${last}%`, line: 'e' });
      fr.forEach(f => { f.rows = rows; f.first = first; f.last = last; f.up = up; f.hrs = hrs; f.total = load; });
      fr[fr.length - 1].load = load;
      return fr;
    },
    paint(z, f) {
      const c = z.col, rows = f.rows, n = rows.length;
      const X0 = 56, Y0 = 24, W = 380, H = 210, maxM = Math.max(...rows.map(r => r.sh + r.cu), 1);
      const bw = Math.min(54, W / n - 14);
      D.arrow(z.g, X0, Y0 + H, X0 + W + 8, Y0 + H, c.ink2, 1.4);
      D.arrow(z.g, X0, Y0 + H, X0, Y0 - 8, c.ink2, 1.4);
      z.g.save(); z.g.translate(X0 - 34, Y0 + H / 2); z.g.rotate(-Math.PI / 2); D.text(z.g, 'modules', 0, 0, { a: 'center', s: 11, b: true, c: c.ink2 }); z.g.restore();
      const pts = [];
      rows.forEach((r, i) => {
        const x = X0 + 10 + i * (W / n);
        D.text(z.g, r.name, x + bw / 2, Y0 + H + 16, { a: 'center', s: MLZ.fit(z.g, r.name, W / n - 4, 11), c: c.ink2 });
        if (i >= f.n) { MLZ.rr(z.g, x, Y0 + 20, bw, H - 20, 6, { stroke: c.line, w: 1, dash: [4, 4] }); return; }
        const hs = H * r.sh / maxM, hc = H * r.cu / maxM;
        MLZ.rr(z.g, x, Y0 + H - hs, bw, hs, 4, { fill: FDZ.col(z, 'green') });
        MLZ.rr(z.g, x, Y0 + H - hs - hc, bw, hc, 4, { fill: FDZ.col(z, 'orange') });
        D.text(z.g, `${r.ratio}%`, x + bw / 2, Y0 + H - hs - hc - 6, { a: 'center', s: 11, b: true, c: c.ink });
        pts.push([x + bw / 2, Y0 + H - H * r.ratio / 100]);
      });
      if (pts.length > 1) { z.g.save(); z.g.strokeStyle = FDZ.col(z, 'purple'); z.g.lineWidth = 2.2; z.g.setLineDash([5, 3]); z.g.beginPath(); pts.forEach(([x, y], i) => i ? z.g.lineTo(x, y) : z.g.moveTo(x, y)); z.g.stroke(); z.g.restore(); }
      const lx = 456;
      [['green', 'Shared modules'], ['orange', 'Custom modules'], ['purple', 'Reuse ratio (dashed)']].forEach(([cl, s], i) => { MLZ.rr(z.g, lx, 26 + i * 22, 14, 14, 4, { fill: FDZ.col(z, cl) }); D.text(z.g, s, lx + 20, 37 + i * 22, { s: 11.5, c: c.ink }); });
      FDZ.node(z, lx, 104, z.W - lx - 16, 70, 'Upkeep you carry', `${f.load} hours a month (${f.hrs} per custom module)`, { on: f.ph >= 1, col: f.load > 120 ? 'red' : 'accent' });
      if (f.ph >= 2) FDZ.node(z, lx, 186, z.W - lx - 16, 60, f.up ? 'Reuse is growing' : 'Snowflakes', `${f.first}% to ${f.last}%`, { on: true, col: f.up ? 'green' : 'red' });
      if (f.ph >= 2) FDZ.banner(z, f.up ? `Reuse ${f.first}% to ${f.last}%, upkeep ${f.total} h a month` : `Reuse flat at about ${f.last}%, upkeep ${f.total} h a month`, f.up);
    }
  });
})();
