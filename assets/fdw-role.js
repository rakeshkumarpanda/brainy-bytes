/* ===== Forward Deployed Engineer, section 1: Role and the field. Animations built with CW.trace (assets/clearwhy.js)
   and the FDZ helpers (assets/fdwidgets.js). ===== */

/* =====================================================================================================
   1.1  Who owns this task? Place a task on the code depth and customer time map and see which role owns it
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const TASKS = {
    sso: ['Fix the customer\u2019s single sign on bug in our app, on their servers', 8, 8, false],
    feature: ['Build a reusable export feature for every customer', 9, 2, false],
    deck: ['Write the pitch deck and run a first demo before the deal', 2, 7, true],
    pipeline: ['Connect our app to the customer\u2019s old order database', 9, 7, false],
    design: ['Review the customer\u2019s cloud design and advise', 4, 6, false],
    workshop: ['Run a paid process workshop with no code', 1, 8, false]
  };
  function role(code, cust, presale) {
    if (code >= 6) return cust >= 4 ? 'fde' : 'swe';
    if (code >= 3) return 'sa';
    if (cust >= 4) return presale ? 'se' : 'con';
    return 'none';
  }
  const NAME = { fde: 'Forward deployed engineer', swe: 'Product software engineer', sa: 'Solutions architect', se: 'Sales engineer', con: 'Consultant', none: 'Not an engineering task' };
  const WHY = {
    fde: 'deep code, written inside one customer\u2019s world, for an outcome there',
    swe: 'deep code for the product, with little customer time',
    sa: 'design and advice, some code, mostly guidance',
    se: 'little code, customer facing, before the deal is signed',
    con: 'little code, customer facing, paid for time and advice',
    none: 'little code and little customer time'
  };
  CW.trace('fdcompass', {
    title: 'Who owns this task? The role compass',
    sub: 'Pick a task or set your own scores. The trace scores how deep the code goes and how much of the work happens with the customer, places the task on the map and lights the role that usually owns it.',
    ask: 'Your company just signed a bank. A bug in single sign on blocks 4,000 staff. Who should fix it: the product team, a sales engineer, or someone sitting with the bank?',
    rule: 'DEEP CODE + ONE CUSTOMER\u2019S WORLD = FDE',
    take: f => `A task belongs to an FDE when it needs real code and it lives inside one customer\u2019s world. Here the owner is: ${NAME[f[f.length - 1].r]}.`,
    W: 660, H: 380,
    params: [
      { k: 'task', label: 'Task', type: 'select', v: 'sso', opts: Object.entries(TASKS).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own task (use the sliders)']]) },
      { k: 'code', label: 'Code depth (0 none, 10 production code)', min: 0, max: 10, v: 8 },
      { k: 'cust', label: 'Customer time (0 never, 10 every day)', min: 0, max: 10, v: 8 },
      { k: 'presale', label: 'Happens before the deal is signed', type: 'check', v: false }
    ],
    change(z, k) {
      if (k === 'task' && TASKS[z.p.task]) {
        const t = TASKS[z.p.task];
        z.set({ code: t[1], cust: t[2], presale: t[3] });
      } else if (k !== 'task' && z.p.task !== 'mine') z.set({ task: 'mine' });
    },
    tips: [
      { t: 'Play the single sign on bug. It needs deep code inside the bank\u2019s own servers.', set: { task: 'sso', code: 8, cust: 8, presale: false }, play: true },
      { t: 'Try the reusable export feature. Same code depth, almost no customer time.', set: { task: 'feature', code: 9, cust: 2, presale: false }, play: true },
      { t: 'Try the pitch deck. Lots of customer time, little code, before the deal.', set: { task: 'deck', code: 2, cust: 7, presale: true }, play: true }
    ],
    code: {
      python: `def owner(code, customer, presale):
@c1     if code >= 6:
@c2         return "FDE" if customer >= 4 else "SWE"
@a1     if code >= 3:
@a2         return "Solutions architect"
@s1     if customer >= 4:
@s2         return "Sales engineer" if presale else "Consultant"
@n1     return "Not an engineering task"`,
      typescript: `function owner(code: number, customer: number, presale: boolean): string {
@c1   if (code >= 6) {
@c2     return customer >= 4 ? "FDE" : "SWE";
  }
@a1   if (code >= 3) {
@a2     return "Solutions architect";
  }
@s1   if (customer >= 4) {
@s2     return presale ? "Sales engineer" : "Consultant";
  }
@n1   return "Not an engineering task";
}`
    },
    frames(p) {
      const t = TASKS[p.task] ? TASKS[p.task][0] : 'Your own task';
      const r = role(p.code, p.cust, p.presale);
      const fr = [{ ph: 0, say: `The task: <b>${FDZ.esc(t)}</b>.` }];
      fr.push({ ph: 1, say: `First question: how deep is the code? It scores <b>${p.code} of 10</b>. ${p.code >= 6 ? 'That is real production code.' : p.code >= 3 ? 'Some code, mostly design.' : 'Very little code.'}`, calc: `code depth = ${p.code}`, line: ['c1', 'a1'] });
      fr.push({ ph: 2, say: `Second question: how much of the work happens with the customer? It scores <b>${p.cust} of 10</b>.`, calc: `customer time = ${p.cust}`, line: p.code >= 6 ? 'c2' : p.code >= 3 ? 'a2' : 's1' });
      if (p.code < 3 && p.cust >= 4) fr.push({ ph: 2.5, say: `Third question: does it happen before the deal is signed? <b>${p.presale ? 'Yes' : 'No'}</b>. ${p.presale ? 'Selling is the job of a sales engineer.' : 'Paid advice after the deal is a consultant\u2019s job.'}`, calc: `before the deal = ${p.presale ? 'yes' : 'no'}`, line: 's2' });
      fr.push({ ph: 3, say: `Place the task on the map: across for customer time, up for code depth.`, calc: `point = (${p.cust}, ${p.code})` });
      fr.push({ ph: 4, r, say: `It lands in the <b>${NAME[r]}</b> zone: ${WHY[r]}.`, calc: `owner = ${NAME[r]}`, line: { fde: 'c2', swe: 'c2', sa: 'a2', se: 's2', con: 's2', none: 'n1' }[r] });
      fr.forEach(f => { f.r = r; });
      return fr;
    },
    paint(z, f) {
      const c = z.col, p = z.p;
      const X0 = 70, Y0 = 26, W = 330, H = 270;
      const X = v => X0 + v / 10 * W, Y = v => Y0 + H - v / 10 * H;
      const zones = [
        ['swe', 0, 4, 6, 10, 'accent', 'Product SWE'], ['fde', 4, 10, 6, 10, 'green', 'FDE'],
        ['sa', 0, 10, 3, 6, 'purple', 'Solutions architect'], ['none', 0, 4, 0, 3, 'yellow', 'Not engineering'],
        ['se', 4, 10, 0, 3, 'orange', p.presale ? 'Sales engineer' : 'Consultant']
      ];
      zones.forEach(([k, x1, x2, y1, y2, cl, lab]) => {
        const on = f.ph >= 4 && (f.r === k || (k === 'se' && f.r === 'con'));
        MLZ.rr(z.g, X(x1) + 1, Y(y2) + 1, X(x2) - X(x1) - 2, Y(y1) - Y(y2) - 2, 6, { fill: FDZ.tint(z, cl, on ? 0.42 : 0.12), stroke: on ? FDZ.col(z, cl) : c.line, w: on ? 2.4 : 1 });
        D.text(z.g, lab, (X(x1) + X(x2)) / 2, (Y(y1) + Y(y2)) / 2 + 4, { a: 'center', s: MLZ.fit(z.g, lab, X(x2) - X(x1) - 10, 12, { b: true }), b: true, c: on ? c.ink : c.ink2 });
      });
      D.arrow(z.g, X0, Y0 + H, X0 + W + 14, Y0 + H, c.ink2, 1.5);
      D.arrow(z.g, X0, Y0 + H, X0, Y0 - 12, c.ink2, 1.5);
      D.text(z.g, 'customer time', X0 + W / 2 + 60, Y0 + H + 18, { a: 'center', s: 11.5, b: true, c: c.ink2 });
      z.g.save(); z.g.translate(X0 - 30, Y0 + H / 2); z.g.rotate(-Math.PI / 2); D.text(z.g, 'code depth', 0, 0, { a: 'center', s: 11.5, b: true, c: c.ink2 }); z.g.restore();
      [0, 5, 10].forEach(v => { D.text(z.g, String(v), X(v), Y0 + H + 16, { a: 'center', s: 10.5, c: c.ink2 }); D.text(z.g, String(v), X0 - 8, Y(v) + 4, { a: 'right', s: 10.5, c: c.ink2 }); });
      if (f.ph >= 1) { D.line(z.g, X0, Y(p.code), X0 + W, Y(p.code), FDZ.col(z, 'accent'), 1.4, [4, 4]); }
      if (f.ph >= 2) { D.line(z.g, X(p.cust), Y0, X(p.cust), Y0 + H, FDZ.col(z, 'orange'), 1.4, [4, 4]); }
      if (f.ph >= 3) {
        z.g.save(); z.g.fillStyle = c.ink; z.g.beginPath(); z.g.arc(X(p.cust), Y(p.code), 8, 0, Math.PI * 2); z.g.fill(); z.g.restore();
        z.g.save(); z.g.fillStyle = c.surf; z.g.beginPath(); z.g.arc(X(p.cust), Y(p.code), 3.5, 0, Math.PI * 2); z.g.fill(); z.g.restore();
      }
      const bx = 430, bw = z.W - bx - 14;
      FDZ.node(z, bx, 26, bw, 96, 'The task', TASKS[p.task] ? TASKS[p.task][0] : 'Your own task, scored with the sliders', { on: true, col: 'accent' });
      if (f.ph >= 1) FDZ.meter(z, bx, 136, bw, 'Code depth', p.code, 10, { lw: 86, col: 'accent' });
      if (f.ph >= 2) FDZ.meter(z, bx, 160, bw, 'Customer time', p.cust, 10, { lw: 86, col: 'orange' });
      if (f.ph >= 2.5) D.text(z.g, 'Before the deal: ' + (p.presale ? 'yes' : 'no'), bx + 4, 196, { s: 12, b: true, c: c.ink });
      if (f.ph >= 4) FDZ.node(z, bx, 214, bw, 82, NAME[f.r], WHY[f.r], { on: true, col: f.r === 'fde' ? 'green' : 'purple' });
      if (f.ph >= 4) FDZ.banner(z, 'Owner: ' + NAME[f.r], f.r === 'fde' ? true : undefined);
    }
  });
})();

/* =====================================================================================================
   1.1  One way or two way door? Score a decision by how hard it is to undo and how far it reaches
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const UNDO = { easy: ['Easy, one click or one commit', 0], hard: ['Hard, needs a migration or a meeting', 2], never: ['Not possible, data is gone or a promise is made', 4] };
  const BLAST = { me: ['Only my own work', 0], team: ['The customer team I sit with', 1], org: ['The whole customer company', 2], all: ['Every customer of our product', 3] };
  const PRESET = {
    lib: ['Use a small charting library in the prototype', 'easy', 2, 'me'],
    schema: ['Change the column names in the customer\u2019s shared database', 'hard', 30, 'org'],
    delete: ['Delete last year\u2019s raw logs to free disk space', 'never', 80, 'org'],
    promise: ['Promise the customer a feature for every user by Friday', 'hard', 40, 'all'],
    name: ['Rename a function in my own branch', 'easy', 1, 'me']
  };
  CW.trace('fddoor', {
    title: 'One way door or two way door?',
    sub: 'Type a decision you face at a customer, or pick one. The trace asks three questions, adds up the points on the notepad and says how carefully to decide.',
    ask: 'At a hospital you can pick a charting library, or you can delete last year\u2019s logs to free space. Should both decisions get the same care?',
    rule: 'POINTS = UNDO + HOURS TO REVERSE / 10 + REACH \u2192 4 OR MORE IS A ONE WAY DOOR',
    take: f => f[f.length - 1].one ? 'A one way door gets a short written note, the right people and a slow, careful yes. Many decisions are two way doors, so decide those fast and move on.' : 'A two way door can be walked back. Decide it quickly, tell people, and keep moving. Speed on these is part of the job.',
    W: 660, H: 360,
    params: [
      { k: 'pick', label: 'Example', type: 'select', v: 'schema', opts: Object.entries(PRESET).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own decision']]) },
      { k: 'what', label: 'The decision', type: 'text', v: PRESET.schema[0] },
      { k: 'undo', label: 'How hard is it to undo?', type: 'select', v: 'hard', opts: Object.entries(UNDO).map(([k, t]) => [k, t[0]]) },
      { k: 'hours', label: 'Hours of work to reverse it', min: 0, max: 100, v: 30 },
      { k: 'blast', label: 'Who does it reach?', type: 'select', v: 'org', opts: Object.entries(BLAST).map(([k, t]) => [k, t[0]]) }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) { const t = PRESET[z.p.pick]; z.set({ what: t[0], undo: t[1], hours: t[2], blast: t[3] }); }
      else if (k !== 'pick' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the default. Renaming shared database columns reaches the whole company.', play: true },
      { t: 'Pick the charting library. It costs almost nothing to swap later.', set: { pick: 'lib', what: PRESET.lib[0], undo: 'easy', hours: 2, blast: 'me' }, play: true },
      { t: 'Pick the log delete. Once the data is gone there is no way back.', set: { pick: 'delete', what: PRESET.delete[0], undo: 'never', hours: 80, blast: 'org' }, play: true }
    ],
    code: {
      python: `UNDO = {"easy": 0, "hard": 2, "never": 4}
REACH = {"me": 0, "team": 1, "org": 2, "all": 3}

def door(undo, hours, reach):
@u      points = UNDO[undo]
@h      points += hours / 10
@r      points += REACH[reach]
@d      return "one way" if points >= 4 else "two way"`,
      typescript: `const UNDO: Record<string, number> = { easy: 0, hard: 2, never: 4 };
const REACH: Record<string, number> = { me: 0, team: 1, org: 2, all: 3 };

function door(undo: string, hours: number, reach: string): string {
@u   let points = UNDO[undo];
@h   points += hours / 10;
@r   points += REACH[reach];
@d   return points >= 4 ? "one way" : "two way";
}`
    },
    frames(p) {
      if (!FDZ.words(p.what).length) throw new Error('Type the decision in a few words.');
      const u = UNDO[p.undo][1], h = Math.round(p.hours) / 10, b = BLAST[p.blast][1];
      const tot = Math.round((u + h + b) * 10) / 10, one = tot >= 4;
      const fr = [{ ph: 0, say: `The decision: <b>${FDZ.esc(p.what)}</b>. Three questions decide how careful to be.` }];
      fr.push({ ph: 1, say: `Can it be undone? <b>${UNDO[p.undo][0]}</b>. That gives ${u} points.`, calc: `undo = ${u}`, line: 'u' });
      fr.push({ ph: 2, say: `How much work to reverse it? About ${p.hours} hours, which counts as ${h} points (one point per 10 hours).`, calc: `${u} + ${p.hours} / 10 = ${Math.round((u + h) * 10) / 10}`, line: 'h' });
      fr.push({ ph: 3, say: `Who does it reach? <b>${BLAST[p.blast][0]}</b>. That adds ${b} points.`, calc: `${Math.round((u + h) * 10) / 10} + ${b} = ${tot}`, line: 'r' });
      fr.push({ ph: 4, one, tot, say: one ? `<b>${tot} points is 4 or more, so this is a one way door.</b> Write a short note, ask the right owner at the customer, and decide slowly.` : `<b>${tot} points is under 4, so this is a two way door.</b> Decide today and tell people what you chose.`, calc: `${tot} ${one ? '\u2265' : '<'} 4 \u2192 ${one ? 'one way' : 'two way'}`, line: 'd' });
      fr.forEach(f => { f.one = one; f.tot = tot; });
      return fr;
    },
    paint(z, f) {
      const c = z.col, p = z.p;
      FDZ.node(z, 16, 14, z.W - 32, 52, 'Decision', p.what, { on: true, col: 'accent' });
      const qs = [['Undo', UNDO[p.undo][0], UNDO[p.undo][1]], ['Hours to reverse', p.hours + ' hours', Math.round(p.hours) / 10], ['Reach', BLAST[p.blast][0], BLAST[p.blast][1]]];
      const w = (z.W - 32 - 2 * 12) / 3;
      qs.forEach((q, i) => {
        if (f.ph < i + 1) { FDZ.node(z, 16 + i * (w + 12), 82, w, 78, q[0], 'waiting', { dim: true, dash: [5, 4] }); return; }
        FDZ.node(z, 16 + i * (w + 12), 82, w, 78, q[0], q[1], { on: f.ph === i + 1, col: 'orange', tag: '+' + q[2] });
      });
      const X0 = 40, Wd = z.W - 80, Y = 214, MAX = 10;
      D.text(z.g, 'Points', X0, Y - 14, { s: 12, b: true, c: c.ink2 });
      MLZ.rr(z.g, X0, Y, Wd, 22, 8, { fill: c.bg, stroke: c.line, w: 1 });
      let acc = 0;
      const parts = [UNDO[p.undo][1], Math.round(p.hours) / 10, BLAST[p.blast][1]];
      const cols = ['purple', 'orange', 'accent'];
      parts.forEach((v, i) => {
        if (f.ph < i + 1 || v <= 0) { acc += f.ph >= i + 1 ? v : 0; return; }
        const x = X0 + Math.min(acc, MAX) / MAX * Wd, wv = Math.min(v, MAX - Math.min(acc, MAX)) / MAX * Wd;
        if (wv > 0) MLZ.rr(z.g, x, Y + 2, wv, 18, 6, { fill: FDZ.col(z, cols[i]) });
        acc += v;
      });
      const tx = X0 + 4 / MAX * Wd;
      D.line(z.g, tx, Y - 6, tx, Y + 30, c.red, 2, [4, 3]);
      D.text(z.g, '4 = one way', tx, Y + 44, { a: 'center', s: 11, b: true, c: c.red });
      D.text(z.g, String(Math.round(Math.min(acc, 99) * 10) / 10), X0 + Wd, Y - 14, { a: 'right', s: 13, b: true, c: c.ink });
      if (f.ph >= 4) {
        FDZ.node(z, 16, 268, z.W - 32, 46, f.one ? 'One way door: write it down, ask the owner, decide slowly' : 'Two way door: decide now, tell people, keep moving', '', { on: true, col: f.one ? 'red' : 'green' });
        FDZ.banner(z, f.one ? 'One way door' : 'Two way door', !f.one);
      }
    }
  });
})();
