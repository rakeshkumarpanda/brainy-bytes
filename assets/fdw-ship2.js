/* ===== Forward Deployed Engineer, section 5: Ship and operate (chapters 5.4 to 5.6). Animations built with CW.trace
   (assets/clearwhy.js) and the FDZ helpers (assets/fdwidgets.js). Chapters 5.1 to 5.3 keep theirs in fdw-ship.js.
   All data is made up and stays inside the page. ===== */

/* =====================================================================================================
   5.4  Read the plan: change one block of Terraform and see which plan line each resource gets
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const STATE = { name: 'acme-docs', region: 'eu-west-1', ver: true, owner: 'it-platform' };
  const REGIONS = [['eu-west-1', 'eu-west-1 (where it is now)'], ['eu-central-1', 'eu-central-1'], ['us-east-1', 'us-east-1']];
  const PRESET = {
    tag: ['Change the owner tag to data-team', { name: 'acme-docs', region: 'eu-west-1', owner: 'data-team', ver: true, keep: true, add: false, guard: false }],
    add: ['Add an alerts topic', { name: 'acme-docs', region: 'eu-west-1', owner: 'it-platform', ver: true, keep: true, add: true, guard: false }],
    rename: ['Rename the documents bucket', { name: 'acme-documents', region: 'eu-west-1', owner: 'it-platform', ver: true, keep: true, add: false, guard: false }],
    region: ['Move the documents bucket to eu-central-1', { name: 'acme-docs', region: 'eu-central-1', owner: 'it-platform', ver: true, keep: true, add: false, guard: false }],
    drop: ['Delete the logs bucket block from the code', { name: 'acme-docs', region: 'eu-west-1', owner: 'it-platform', ver: true, keep: false, add: false, guard: false }],
    guard: ['Rename it, with prevent_destroy set', { name: 'acme-documents', region: 'eu-west-1', owner: 'it-platform', ver: true, keep: true, add: false, guard: true }]
  };
  const SYM = { create: ['+', 'green', 'create'], update: ['~', 'orange', 'update in place'], replace: ['-/+', 'red', 'destroy, then create a new one'], destroy: ['-', 'red', 'destroy'], none: ['=', 'ink2', 'no change'], blocked: ['!', 'red', 'blocked by prevent_destroy'] };
  CW.trace('fddelplan', {
    title: 'Read the plan before you apply it',
    sub: 'Edit the documents bucket in a small Terraform file, or pick a change. The trace compares your code with the state file, one resource per Step, writes the plan line for each and adds up the summary a reviewer reads.',
    ask: 'You only wanted to tidy a bucket name in the customer\u2019s account. Could that one word delete every document in the bucket?',
    rule: 'NAME OR REGION CHANGED = REPLACE (-/+). TAGS = UPDATE (~). BLOCK REMOVED = DESTROY (-)',
    take: f => { const e = f[f.length - 1]; return e.blocked ? 'prevent_destroy stopped the plan before anything was touched. That one line is cheap insurance on any resource that holds data.' : e.d ? 'Any plan with a destroy or a -/+ line needs a human review, a backup and usually a change window. Read the summary line before you type apply.' : 'Create and update lines are low risk. Save the plan with -out and apply exactly that file, so what was reviewed is what runs.'; },
    W: 660, H: 420,
    params: [
      { k: 'pick', label: 'Change', type: 'select', v: 'rename', opts: Object.entries(PRESET).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own edit']]) },
      { k: 'name', label: 'Bucket name', type: 'text', v: 'acme-documents' },
      { k: 'region', label: 'Region', type: 'select', v: 'eu-west-1', opts: REGIONS },
      { k: 'owner', label: 'Owner tag', type: 'text', v: 'it-platform' },
      { k: 'ver', label: 'Versioning on', type: 'check', v: true },
      { k: 'keep', label: 'Keep the logs bucket block', type: 'check', v: true },
      { k: 'add', label: 'Add an alerts topic', type: 'check', v: false },
      { k: 'guard', label: 'lifecycle prevent_destroy on the documents bucket', type: 'check', v: false }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) z.set(Object.assign({}, PRESET[z.p.pick][1]));
      else if (k !== 'pick' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the rename. A new name means a new bucket, so the old one and its files are destroyed.', set: Object.assign({ pick: 'rename' }, PRESET.rename[1]), play: true },
      { t: 'Change only the owner tag. Tags are updated in place and nothing is lost.', set: Object.assign({ pick: 'tag' }, PRESET.tag[1]), play: true },
      { t: 'Rename it again with prevent_destroy on. The plan refuses to run.', set: Object.assign({ pick: 'guard' }, PRESET.guard[1]), play: true }
    ],
    code: {
      python: `@read config, state = read("main.tf"), read("terraform.tfstate")
@loop for res in config | state:
@cmp     diff = compare(config.get(res), state.get(res))
@new     if res not in state: plan(res, "+ create")
@gone    elif res not in config: plan(res, "- destroy")
@rep     elif diff.forces_new: plan(res, "-/+ replace")
@upd     elif diff: plan(res, "~ update in place")
@sum print(f"Plan: {add} to add, {change} to change, {destroy} to destroy.")`,
      typescript: `@read const [config, state] = [read("main.tf"), read("terraform.tfstate")];
@loop for (const res of union(config, state)) {
@cmp   const diff = compare(config[res], state[res]);
@new   if (!(res in state)) plan(res, "+ create");
@gone  else if (!(res in config)) plan(res, "- destroy");
@rep   else if (diff.forcesNew) plan(res, "-/+ replace");
@upd   else if (diff.changed) plan(res, "~ update in place");
}
@sum console.log(\`Plan: \${add} to add, \${change} to change, \${destroy} to destroy.\`);`
    },
    frames(p) {
      const name = String(p.name || '').trim(), owner = String(p.owner || '').trim();
      if (!/^[a-z0-9-]{3,40}$/.test(name)) throw new Error('A bucket name has 3 to 40 lower case letters, digits or dashes.');
      if (!owner) throw new Error('Type an owner for the tag, for example it-platform.');
      const diffs = [];
      if (name !== STATE.name) diffs.push(['name', true]);
      if (p.region !== STATE.region) diffs.push(['region', true]);
      if (!!p.ver !== STATE.ver) diffs.push(['versioning', false]);
      if (owner !== STATE.owner) diffs.push(['owner tag', false]);
      const force = diffs.some(d => d[1]);
      let docs = !diffs.length ? 'none' : force ? 'replace' : 'update';
      if (docs === 'replace' && p.guard) docs = 'blocked';
      const fr = [{ ph: 0, rows: [], say: 'Terraform reads your code and the state file. The state says two resources exist: the documents bucket and the logs bucket.', calc: 'state: docs, logs', line: 'read' }];
      const rows = [];
      const why = diffs.length ? diffs.map(d => d[0] + (d[1] ? ' (forces a new resource)' : ' (changes in place)')).join(', ') : 'nothing differs';
      rows.push(['docs', docs, why]);
      fr.push({ ph: 1, rows: rows.slice(), say: docs === 'none' ? 'The documents bucket in your code matches the state. No plan line for it.' : docs === 'update' ? `The documents bucket differs in: <b>${why}</b>. These can change on the live bucket, so the plan says <b>~ update in place</b>.` : docs === 'replace' ? `The documents bucket differs in: <b>${why}</b>. A bucket cannot be renamed or moved, so Terraform must <b>destroy it and create a new one</b>. The files inside go with the old bucket.` : `This change needs a replace, but the bucket has <b>prevent_destroy = true</b>. Terraform stops with an error before it touches anything.`, calc: `docs: ${SYM[docs][0]} ${SYM[docs][2]}`, line: docs === 'update' ? ['cmp', 'upd'] : docs === 'none' ? 'cmp' : ['cmp', 'rep'] });
      if (docs === 'blocked') {
        fr.push({ ph: 4, rows: rows.slice(), blocked: true, say: 'Error: Instance cannot be destroyed. The plan fails, so there is nothing to apply. To go on you would remove the guard on purpose, in a reviewed change, after a backup.', calc: 'plan failed, 0 changes made' });
        fr.forEach(f => { f.blocked = true; f.d = 0; });
        return fr;
      }
      const logs = p.keep ? 'none' : 'destroy';
      rows.push(['logs', logs, p.keep ? 'nothing differs' : 'the block is gone from the code']);
      fr.push({ ph: 2, rows: rows.slice(), say: p.keep ? 'The logs bucket matches the state. No change.' : 'The logs bucket is in the state but no longer in your code. Terraform reads that as <b>destroy it</b>. Deleting a block is a delete, not a tidy up.', calc: `logs: ${SYM[logs][0]} ${SYM[logs][2]}`, line: p.keep ? 'cmp' : ['cmp', 'gone'] });
      if (p.add) {
        rows.push(['alerts', 'create', 'new in the code, not in the state']);
        fr.push({ ph: 3, rows: rows.slice(), say: 'The alerts topic is in your code but not in the state, so the plan says <b>+ create</b>.', calc: 'alerts: + create', line: ['cmp', 'new'] });
      }
      let a = 0, c = 0, d = 0;
      rows.forEach(r => { if (r[1] === 'create') a++; if (r[1] === 'update') c++; if (r[1] === 'destroy') d++; if (r[1] === 'replace') { a++; d++; } });
      fr.push({ ph: 4, rows: rows.slice(), a, c, d, say: `Summary: <b>Plan: ${a} to add, ${c} to change, ${d} to destroy.</b> ${d ? 'There is a destroy in it, so this plan goes to review with a backup and a rollback plan.' : a + c ? 'No destroy, so the risk is low. Apply the saved plan file.' : 'No changes. Your infrastructure matches the code.'}`, calc: `${a} add, ${c} change, ${d} destroy`, line: 'sum' });
      fr.forEach(f => { f.d = d; f.a = a; f.c = c; });
      return fr;
    },
    paint(z, f) {
      const c = z.col, p = z.p, bw = (z.W - 44) / 2;
      const mono = (t, x, y, w, col) => D.text(z.g, t, x, y, { s: MLZ.fit(z.g, t, w, 11.5, { mono: true }), mono: true, c: col || c.ink });
      MLZ.rr(z.g, 16, 14, bw, 170, 10, { fill: c.surf, stroke: c.line, w: 1.2 });
      D.text(z.g, 'Your code: main.tf', 24, 32, { s: 12.5, b: true, c: c.ink });
      const hl = (k) => f.ph >= 1 && ((k === 'name' && p.name.trim() !== STATE.name) || (k === 'region' && p.region !== STATE.region) || (k === 'ver' && !!p.ver !== STATE.ver) || (k === 'owner' && p.owner.trim() !== STATE.owner));
      const L = [['resource "store_bucket" "docs" {', ''], [`  name = "${p.name.trim()}"`, 'name'], [`  region = "${p.region}"`, 'region'], [`  versioning = ${p.ver ? 'true' : 'false'}`, 'ver'], [`  tags = { owner = "${p.owner.trim()}" }`, 'owner']];
      if (p.guard) L.push(['  lifecycle { prevent_destroy = true }', 'g']);
      L.push(['}', '']);
      if (p.keep) L.push(['resource "store_bucket" "logs" { ... }', '']);
      if (p.add) L.push(['resource "alert_topic" "alerts" { ... }', 'add']);
      L.forEach((l, i) => mono(l[0], 24, 52 + i * 14, bw - 16, hl(l[1]) ? FDZ.col(z, 'orange') : (l[1] === 'add' && f.ph >= 3) ? FDZ.col(z, 'green') : c.ink));
      const sx = 28 + bw;
      MLZ.rr(z.g, sx, 14, bw, 170, 10, { fill: c.surf, stroke: c.line, w: 1.2 });
      D.text(z.g, 'State file: what exists now', sx + 8, 32, { s: 12.5, b: true, c: c.ink });
      const S = ['store_bucket.docs', `  name = "${STATE.name}"`, `  region = "${STATE.region}"`, '  versioning = true', `  tags = { owner = "${STATE.owner}" }`, '  1,200 files inside', 'store_bucket.logs', '  name = "acme-logs"'];
      S.forEach((l, i) => mono(l, sx + 8, 52 + i * 14, bw - 16, l.startsWith('  1,200') ? FDZ.col(z, 'purple') : c.ink));
      D.text(z.g, 'Plan', 16, 206, { s: 12.5, b: true, c: c.ink2 });
      f.rows.forEach((r, i) => {
        const s = SYM[r[1]], y = 214 + i * 38;
        MLZ.rr(z.g, 16, y, z.W - 32, 32, 8, { fill: FDZ.tint(z, s[1] === 'ink2' ? 'accent' : s[1], s[1] === 'ink2' ? 0.06 : 0.2), stroke: FDZ.col(z, s[1]), w: 1.4 });
        D.text(z.g, s[0], 44, y + 21, { a: 'center', s: 15, b: true, mono: true, c: FDZ.col(z, s[1]) });
        const t = `${r[0] === 'alerts' ? 'alert_topic.alerts' : 'store_bucket.' + r[0]}: ${s[2]}. ${r[2]}`;
        D.text(z.g, t, 74, y + 20, { s: MLZ.fit(z.g, t, z.W - 106, 12), c: c.ink });
      });
      if (f.ph >= 4) {
        const y = 214 + f.rows.length * 38 + 4;
        if (f.blocked) FDZ.node(z, 16, y, z.W - 32, 40, 'Error: Instance cannot be destroyed (prevent_destroy)', '', { on: true, col: 'red' });
        else FDZ.node(z, 16, y, z.W - 32, 40, `Plan: ${f.a} to add, ${f.c} to change, ${f.d} to destroy.`, '', { on: true, col: f.d ? 'red' : 'green' });
        FDZ.banner(z, f.blocked ? 'Plan refused: the data is safe' : f.d ? 'Destructive plan: review, back up, book a window' : f.a + f.c ? 'Low risk plan: apply the saved file' : 'No changes', f.blocked ? true : !f.d);
      }
    }
  });
})();

/* =====================================================================================================
   5.4  Canary release: raise traffic step by step and roll back on its own when errors pass the line
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const PLANS = { careful: ['Careful: 1, 5, 25, 50, 100', '1, 5, 25, 50, 100'], quick: ['Quick: 10, 50, 100', '10, 50, 100'], bang: ['Big bang: 100', '100'] };
  const RPM = 1000, MIN = 10, BASE = 1;
  CW.trace('fddelcanary', {
    title: 'Canary release with an automatic rollback',
    sub: 'Pick the traffic steps, how often the new version fails and the error line. Each Step sends a bigger share of a made up 1,000 requests a minute to the new version for 10 minutes, measures its error rate and either moves on or rolls back.',
    ask: 'A bad update reaches every machine at once and millions stop working. Could the same bad update have been stopped after a few hundred?',
    rule: 'RAISE TRAFFIC ONLY WHILE THE NEW ERROR RATE STAYS AT OR BELOW THE LINE',
    take: f => { const e = f[f.length - 1]; return e.back && e.st.length === 1 ? `A big bang has no small first step, so all ${e.hit.toLocaleString('en-US')} failures in the first 10 minutes landed on users. Try the careful plan with the same error rate.` : e.back ? `The canary rolled back at ${e.at} percent. ${e.hit.toLocaleString('en-US')} requests failed, against ${e.bang.toLocaleString('en-US')} in the same 10 minutes with a big bang release. Small first steps buy cheap evidence.` : 'The new version stayed under the line at every step, so it reached 100 percent. The same plan would have stopped a bad one early.'; },
    W: 660, H: 390,
    params: [
      { k: 'plan', label: 'Traffic steps', type: 'select', v: 'careful', opts: Object.entries(PLANS).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own steps']]) },
      { k: 'steps', label: 'Steps in percent, comma separated', type: 'text', v: '1, 5, 25, 50, 100' },
      { k: 'err', label: 'Error rate of the new version (percent)', min: 0, max: 30, v: 8 },
      { k: 'line', label: 'Roll back above (percent)', min: 1, max: 10, v: 3 }
    ],
    change(z, k) {
      if (k === 'plan' && PLANS[z.p.plan]) z.set({ steps: PLANS[z.p.plan][1] });
      else if (k === 'steps' && z.p.plan !== 'mine') z.set({ plan: 'mine' });
    },
    tips: [
      { t: 'Play a bad release on the careful plan. It is caught at 1 percent.', set: { plan: 'careful', steps: PLANS.careful[1], err: 8, line: 3 }, play: true },
      { t: 'Same bad release as a big bang. Every user is in the blast.', set: { plan: 'bang', steps: PLANS.bang[1], err: 8, line: 3 }, play: true },
      { t: 'A healthy release at 1 percent errors. It goes all the way.', set: { plan: 'careful', steps: PLANS.careful[1], err: 1, line: 3 }, play: true }
    ],
    code: {
      python: `@s for share in steps:
@r     route(new_version, share)
@w     rate = error_rate(new_version, minutes=10)
@c     if rate > line:
@b         route(new_version, 0)
@b2        return "rolled back at", share
@p     log("healthy at", share)
@d return "released to 100 percent"`,
      typescript: `@s for (const share of steps) {
@r   route(newVersion, share);
@w   const rate = errorRate(newVersion, 10);
@c   if (rate > line) {
@b     route(newVersion, 0);
@b2    return \`rolled back at \${share}\`;
   }
@p   log(\`healthy at \${share}\`);
}
@d return "released to 100 percent";`
    },
    frames(p) {
      const st = String(p.steps).split(',').map(s => s.trim()).filter(Boolean).map(Number);
      if (!st.length || st.some(v => !Number.isFinite(v) || v <= 0 || v > 100)) throw new Error('Type traffic steps between 1 and 100, for example 1, 5, 25, 100.');
      for (let i = 1; i < st.length; i++) if (st[i] <= st[i - 1]) throw new Error('Each step must be bigger than the one before.');
      if (st[st.length - 1] !== 100) throw new Error('The last step must be 100, so a healthy release finishes.');
      if (st.length > 8) throw new Error('Use at most 8 steps.');
      const bang = Math.round(RPM * MIN * p.err / 100);
      const fr = [{ ph: 0, done: [], say: `The old version serves all ${RPM.toLocaleString('en-US')} requests a minute with about ${BASE} percent errors. The new version is deployed next to it with no traffic yet. Roll back if its error rate goes above <b>${p.line} percent</b>.`, calc: `line = ${p.line}%` }];
      const done = [];
      let hit = 0, back = false, at = 0;
      for (const s of st) {
        const req = Math.round(RPM * MIN * s / 100), bad = Math.round(req * p.err / 100);
        hit += bad;
        const ok = p.err <= p.line;
        done.push({ s, req, bad, ok });
        fr.push({ ph: 1, done: done.slice(), say: `Send <b>${s} percent</b> to the new version for ${MIN} minutes: ${req.toLocaleString('en-US')} requests, ${bad.toLocaleString('en-US')} failed. Error rate ${p.err} percent ${ok ? 'is at or under' : 'is above'} the line of ${p.line}.`, calc: `${s}%: ${bad} / ${req} = ${p.err}% ${ok ? '\u2264' : '>'} ${p.line}%`, line: ok ? ['r', 'w', 'c', 'p'] : ['r', 'w', 'c'] });
        if (!ok) { back = true; at = s; break; }
      }
      if (back) fr.push({ ph: 2, done: done.slice(), back, say: `<b>Roll back.</b> Traffic to the new version goes to 0 and the old version takes everything again. ${hit.toLocaleString('en-US')} requests failed in total. ${st.length === 1 ? 'With no small first step, every user was exposed before anyone could react.' : `A big bang release would have failed ${bang.toLocaleString('en-US')} in its first 10 minutes alone.`}`, calc: [`failed with canary = ${hit}`, `big bang, 10 min = ${RPM * MIN} \u00d7 ${p.err}% = ${bang}`], line: ['b', 'b2'] });
      else fr.push({ ph: 2, done: done.slice(), back, say: `Every step stayed under the line. The new version now serves 100 percent. Keep the old version ready for a fast switch back until the change window ends.`, calc: 'released to 100%', line: 'd' });
      fr.forEach(f => { f.back = back; f.at = at; f.hit = hit; f.bang = bang; f.st = st; });
      return fr;
    },
    paint(z, f) {
      const c = z.col, p = z.p, n = f.st.length;
      const X0 = 50, W1 = 270, Y0 = 34, H1 = 190;
      D.text(z.g, 'Traffic to the new version', 16, 22, { s: 12.5, b: true, c: c.ink2 });
      D.arrow(z.g, X0, Y0 + H1, X0 + W1, Y0 + H1, c.ink2, 1.4);
      D.arrow(z.g, X0, Y0 + H1, X0, Y0 - 8, c.ink2, 1.4);
      [0, 50, 100].forEach(v => D.text(z.g, v + '%', X0 - 6, Y0 + H1 - v / 100 * H1 + 4, { a: 'right', s: 10.5, c: c.ink2 }));
      const bw = Math.min(48, (W1 - 20) / n - 8);
      f.st.forEach((s, i) => {
        const x = X0 + 12 + i * (bw + 8);
        const d = f.done[i];
        if (d) {
          const h = s / 100 * H1;
          MLZ.rr(z.g, x, Y0 + H1 - h, bw, Math.max(h, 3), 4, { fill: FDZ.col(z, d.ok ? 'green' : 'red') });
        } else MLZ.rr(z.g, x, Y0 + H1 - s / 100 * H1, bw, Math.max(s / 100 * H1, 3), 4, { fill: c.bg, stroke: c.line, w: 1, dash: [4, 3] });
        D.text(z.g, s + '%', x + bw / 2, Y0 + H1 + 16, { a: 'center', s: MLZ.fit(z.g, s + '%', bw + 6, 11), c: c.ink2 });
      });
      const X2 = 370, W2 = 270;
      D.text(z.g, 'Error rate at each step', X2 - 20, 22, { s: 12.5, b: true, c: c.ink2 });
      const top = Math.max(10, p.err + 2, p.line + 2);
      const Yv = v => Y0 + H1 - v / top * H1;
      D.arrow(z.g, X2, Y0 + H1, X2 + W2, Y0 + H1, c.ink2, 1.4);
      D.arrow(z.g, X2, Y0 + H1, X2, Y0 - 8, c.ink2, 1.4);
      D.text(z.g, top + '%', X2 - 6, Y0 + 4, { a: 'right', s: 10.5, c: c.ink2 });
      D.text(z.g, '0', X2 - 6, Y0 + H1 + 4, { a: 'right', s: 10.5, c: c.ink2 });
      D.line(z.g, X2, Yv(p.line), X2 + W2, Yv(p.line), c.red, 2, [5, 4]);
      D.text(z.g, 'roll back line ' + p.line + '%', X2 + W2, Yv(p.line) - 6, { a: 'right', s: 11, b: true, c: c.red });
      D.line(z.g, X2, Yv(BASE), X2 + W2, Yv(BASE), FDZ.col(z, 'accent'), 1.2, [2, 3]);
      D.text(z.g, 'old version ' + BASE + '%', X2 + 4, Yv(BASE) + 14, { s: 10.5, c: FDZ.col(z, 'accent') });
      const step = W2 / (n + 1);
      f.done.forEach((d, i) => {
        const x = X2 + step * (i + 1), y = Yv(p.err);
        z.g.save(); z.g.fillStyle = FDZ.col(z, d.ok ? 'green' : 'red'); z.g.beginPath(); z.g.arc(x, y, 6, 0, Math.PI * 2); z.g.fill(); z.g.restore();
        D.text(z.g, d.s + '%', x, Y0 + H1 + 16, { a: 'center', s: 10.5, c: c.ink2 });
      });
      const last = f.done[f.done.length - 1];
      const hitSoFar = f.done.reduce((a, d) => a + d.bad, 0);
      const bangOnly = n === 1;
      if (f.ph >= 1) FDZ.node(z, 16, 260, (z.W - 44) / 2, 52, 'Failed requests so far', `${hitSoFar.toLocaleString('en-US')}${last ? ', traffic now at ' + last.s + '%' : ''}`, { on: true, col: last && !last.ok ? 'red' : 'accent' });
      if (f.ph >= 2 && f.back) FDZ.node(z, 28 + (z.W - 44) / 2, 260, (z.W - 44) / 2, 52, bangOnly ? 'This was a big bang' : 'Big bang, first 10 minutes', bangOnly ? 'Every user was in the blast before the rollback' : `${f.bang.toLocaleString('en-US')} failed requests`, { on: true, col: 'orange' });
      if (f.ph >= 2 && !f.back) FDZ.node(z, 28 + (z.W - 44) / 2, 260, (z.W - 44) / 2, 52, 'Healthy at every step', `${p.err}% errors, at or under the line of ${p.line}%`, { on: true, col: 'green' });
      if (f.ph >= 2) FDZ.banner(z, f.back ? (bangOnly ? `Big bang: ${f.hit.toLocaleString('en-US')} failed before the rollback` : `Rolled back at ${f.at}%: ${f.hit.toLocaleString('en-US')} failed, not ${f.bang.toLocaleString('en-US')}`) : 'Released to 100% under the line', !f.back);
    }
  });
})();

/* =====================================================================================================
   5.5  Error budget: set an SLO, add incidents, and watch each one burn the month's budget
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const MONTH = 30 * 24 * 60;
  const PRESET = {
    calm: ['A calm month: two short blips', '10:100, 30:5'],
    rough: ['A rough month: an outage and a slow leak', '25:100, 240:10, 15:50'],
    bad: ['A bad deploy left on for a day', '1440:5, 20:100']
  };
  CW.trace('fdobsbudget', {
    title: 'Error budget: ship or freeze',
    sub: 'Pick an SLO and type the month\u2019s incidents as minutes:percent of requests failing. Each Step burns the budget for one incident, works out its burn rate and whether a fast burn alert would page, and the last Step says ship or freeze.',
    ask: 'Your contract promises 99.5 percent and you are aiming for 99.9. After one bad Tuesday, can you still ship the new feature this month?',
    rule: 'BUDGET = (1 \u2212 SLO) \u00d7 30 DAYS. BURN RATE = SHARE FAILING / (1 \u2212 SLO). 14.4 OR MORE FOR AN HOUR PAGES',
    take: f => { const e = f[f.length - 1]; return e.left <= 0 ? 'The budget is spent, so new features wait and the team works on reliability until the window rolls forward. Agree this rule with the customer before the first incident, not during it.' : e.left < 0.25 ? 'Little budget is left. Ship only small, flagged changes and fix the top cause of burn first.' : 'Budget remains, so you can ship. The budget turns arguments about risk into a number both teams already agreed.'; },
    W: 660, H: 400,
    params: [
      { k: 'slo', label: 'SLO (successful requests)', type: 'select', v: '99.9', opts: [['99', '99 percent'], ['99.5', '99.5 percent'], ['99.9', '99.9 percent'], ['99.95', '99.95 percent']] },
      { k: 'pick', label: 'Month', type: 'select', v: 'rough', opts: Object.entries(PRESET).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own incidents']]) },
      { k: 'inc', label: 'Incidents, minutes:percent failing', type: 'text', v: PRESET.rough[1] }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) z.set({ inc: PRESET[z.p.pick][1] });
      else if (k === 'inc' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the rough month at 99.9. The outage alone takes more than half the budget.', set: { slo: '99.9', pick: 'rough', inc: PRESET.rough[1] }, play: true },
      { t: 'Same month at 99.5. A looser target leaves room to ship.', set: { slo: '99.5', pick: 'rough', inc: PRESET.rough[1] }, play: true },
      { t: 'A bad deploy left on for a day at 5 percent errors. Slow burns add up.', set: { slo: '99.9', pick: 'bad', inc: PRESET.bad[1] }, play: true }
    ],
    code: {
      python: `@b budget = (1 - slo) * 30 * 24 * 60      # minutes of full outage
@l for minutes, share in incidents:
@u     used = minutes * share
@r     rate = share / (1 - slo)
@p     page = rate * min(minutes, 60) / 60 >= 14.4   # 1 hour window average
@s     budget -= used
@d print("ship" if budget > 0 else "freeze")`,
      typescript: `@b let budget = (1 - slo) * 30 * 24 * 60;   // minutes of full outage
@l for (const [minutes, share] of incidents) {
@u   const used = minutes * share;
@r   const rate = share / (1 - slo);
@p   const page = (rate * Math.min(minutes, 60)) / 60 >= 14.4; // 1 hour window average
@s   budget -= used;
}
@d console.log(budget > 0 ? "ship" : "freeze");`
    },
    frames(p) {
      const slo = Number(p.slo) / 100, err = 1 - slo;
      const parts = String(p.inc).split(',').map(s => s.trim()).filter(Boolean);
      if (!parts.length) throw new Error('Type at least one incident, for example 30:100.');
      if (parts.length > 6) throw new Error('Use at most 6 incidents.');
      const inc = parts.map(s => {
        const m = /^(\d+(?:\.\d+)?)\s*:\s*(\d+(?:\.\d+)?)$/.exec(s);
        if (!m) throw new Error(`Write each incident as minutes:percent, for example 30:100. This one is not: ${s}`);
        const mins = Number(m[1]), pct = Number(m[2]);
        if (mins <= 0 || mins > MONTH) throw new Error('Minutes must be above 0 and within 30 days.');
        if (pct <= 0 || pct > 100) throw new Error('Percent failing must be above 0 and at most 100.');
        return { mins, pct };
      });
      const budget = err * MONTH;
      const r1 = x => Math.round(x * 10) / 10;
      const fr = [{ ph: 0, rows: [], left: 1, say: `An SLO of <b>${p.slo} percent</b> allows ${r1(err * 100)} percent of requests to fail. Over 30 days that is the same as <b>${r1(budget)} minutes</b> of full outage. That is the error budget.`, calc: `budget = ${r1(err * 100)}% \u00d7 43,200 min = ${r1(budget)} min`, line: 'b' }];
      let left = budget;
      const rows = [];
      inc.forEach((q, i) => {
        const used = q.mins * q.pct / 100, rate = (q.pct / 100) / err;
        left -= used;
        const h1 = rate * Math.min(q.mins, 60) / 60, h6 = rate * Math.min(q.mins, 360) / 360;
        const page = h1 >= 14.4, slow = !page && h6 >= 6;
        rows.push({ q, used, rate, page, slow });
        fr.push({ ph: 1, rows: rows.slice(), left: left / budget, say: `Incident ${i + 1}: ${q.mins} minutes with ${q.pct} percent failing burns <b>${r1(used)} minutes</b> of budget. Burn rate ${r1(rate)}: ${page ? `averaged over the last hour it is ${r1(h1)}, at least 14.4, so the fast burn alert pages someone.` : slow ? `averaged over 6 hours it is ${r1(h6)}, at least 6, so the slower page fires.` : 'below the paging lines, so it shows up as a ticket or on the dashboard.'} ${r1(Math.max(left, 0))} minutes left.`, calc: [`${q.mins} \u00d7 ${q.pct}% = ${r1(used)} min`, `rate = ${q.pct}% / ${r1(err * 100)}% = ${r1(rate)}`], line: ['l', 'u', 'r', 'p', 's'] });
      });
      const share = left / budget;
      fr.push({ ph: 2, rows: rows.slice(), left: share, say: share <= 0 ? `<b>The budget is spent</b> (${r1(-left)} minutes over). Freeze new features and spend the time on the causes until the 30 day window rolls forward.` : `<b>${Math.round(share * 100)} percent of the budget is left.</b> ${share < 0.25 ? 'Ship only small, flagged changes.' : 'You can ship.'}`, calc: `left = ${r1(left)} min (${Math.round(share * 100)}%)`, line: 'd' });
      fr.forEach(f => { f.budget = budget; f.end = share; });
      fr[fr.length - 1].left = share;
      return fr;
    },
    paint(z, f) {
      const c = z.col, p = z.p;
      const r1 = x => Math.round(x * 10) / 10;
      D.text(z.g, `Error budget for 30 days at ${p.slo}%: ${r1(f.budget)} minutes`, 16, 24, { s: 12.5, b: true, c: c.ink });
      const bx = 16, by = 34, bw = z.W - 32;
      MLZ.rr(z.g, bx, by, bw, 26, 8, { fill: c.bg, stroke: c.line, w: 1 });
      const lf = Math.max(0, Math.min(1, f.left));
      if (lf > 0) MLZ.rr(z.g, bx, by, bw * lf, 26, 8, { fill: FDZ.col(z, lf < 0.25 ? 'orange' : 'green') });
      D.text(z.g, f.left <= 0 ? 'spent' : Math.round(lf * 100) + '% left', bx + bw - 8, by + 18, { a: 'right', s: 12, b: true, c: c.ink });
      const cols = ['Incident', 'Minutes', 'Failing', 'Budget used', 'Burn rate', 'Alert'];
      const xs = [24, 120, 200, 290, 400, 500];
      cols.forEach((t, i) => D.text(z.g, t, xs[i], 86, { s: 11.5, b: true, c: c.ink2 }));
      f.rows.forEach((r, i) => {
        const y = 94 + i * 32;
        MLZ.rr(z.g, 16, y, z.W - 32, 28, 6, { fill: FDZ.tint(z, r.page ? 'red' : r.slow ? 'orange' : 'accent', 0.14), stroke: c.line, w: 1 });
        const v = [String(i + 1), r.q.mins + ' min', r.q.pct + '%', r1(r.used) + ' min', r1(r.rate) + '\u00d7'];
        v.forEach((t, j) => D.text(z.g, t, xs[j], y + 19, { s: 12, b: j === 3, c: c.ink }));
        FDZ.pill(z, xs[5], y + 6, r.page ? 'page now' : r.slow ? 'page' : 'ticket', r.page ? 'red' : r.slow ? 'orange' : 'accent', { s: 10.5 });
      });
      if (f.ph >= 2) {
        const y = 94 + f.rows.length * 32 + 8;
        FDZ.node(z, 16, y, z.W - 32, 44, f.end <= 0 ? 'Freeze: the budget is spent, work on reliability' : f.end < 0.25 ? 'Careful: small flagged changes only' : 'Ship: budget remains', '', { on: true, col: f.end <= 0 ? 'red' : f.end < 0.25 ? 'orange' : 'green' });
        FDZ.banner(z, f.end <= 0 ? 'Freeze new features' : 'Ship, and keep watching the burn', f.end > 0);
      }
    }
  });
})();

/* =====================================================================================================
   5.5  Cost per task: add up a month's token bill, pull one lever, and enforce a daily budget in code
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const LEVERS = {
    none: ['No lever', 1, 'nothing changes'],
    cache: ['Cache repeated prompt parts (made up: 30 percent fewer billed tokens)', 0.7, '30 percent fewer billed tokens'],
    small: ['Route easy tasks to a small model (made up: 60 percent of tasks at one fifth the price)', 0.52, '60 percent of tasks at one fifth the price'],
    both: ['Cache and route together', 0.364, 'cache and routing together']
  };
  const DAYS = 22;
  CW.trace('fdobscost', {
    title: 'Cost per task and a budget enforced in code',
    sub: 'Set the users, tasks, tokens and a made up price, pick a lever and a daily budget. Each Step adds one line of the bill, then applies the lever, then checks the daily budget the way code would: stop or downgrade before the money is spent, not after.',
    ask: 'An agent gets stuck in a loop on Friday night and calls the model all weekend. Who stops it: an email alert on Monday, or a line of code at the hundredth call?',
    rule: 'COST = TASKS \u00d7 TOKENS \u00d7 PRICE. ALERTS TELL PEOPLE. BUDGETS IN CODE STOP THE SPEND',
    take: f => { const e = f[f.length - 1]; return e.over ? `At this load the daily budget trips at about task ${e.cut.toLocaleString('en-US')}. Code then queues or downgrades the rest, so the bill can never pass the cap. Agree with the customer what happens after the cap before launch.` : 'The day fits inside the budget with room to spare. Keep the cap in code anyway, because one runaway loop can use a month of tokens in a night.'; },
    W: 660, H: 400,
    params: [
      { k: 'users', label: 'Users', min: 10, max: 2000, v: 400 },
      { k: 'tasks', label: 'Tasks per user per day', min: 1, max: 50, v: 20 },
      { k: 'tok', label: 'Tokens per task (thousands)', min: 1, max: 50, v: 5 },
      { k: 'price', label: 'Made up price per million tokens (dollars)', min: 1, max: 30, v: 5 },
      { k: 'lever', label: 'Lever', type: 'select', v: 'cache', opts: Object.entries(LEVERS).map(([k, t]) => [k, t[0]]) },
      { k: 'cap', label: 'Daily budget in code (dollars)', min: 10, max: 1000, v: 150 }
    ],
    tips: [
      { t: 'Play the default: 400 users, caching on, a 150 dollar daily cap.', set: { users: 400, tasks: 20, tok: 5, price: 5, lever: 'cache', cap: 150 }, play: true },
      { t: 'Double the users with no lever. The cap now trips in the afternoon.', set: { users: 800, tasks: 20, tok: 5, price: 5, lever: 'none', cap: 150 }, play: true },
      { t: 'Use both levers. The same load fits easily under the cap.', set: { users: 800, tasks: 20, tok: 5, price: 5, lever: 'both', cap: 150 }, play: true }
    ],
    code: {
      python: `@t tasks = users * tasks_per_user
@k tokens = tasks * tokens_per_task
@c day = tokens / 1_000_000 * price
@m month = day * 22
@v day *= lever_factor
@g def call_model(task):
@g2     if spent_today + cost(task) > DAILY_CAP:
@g3         raise BudgetExceeded("queue it or use the small model")`,
      typescript: `@t const tasks = users * tasksPerUser;
@k const tokens = tasks * tokensPerTask;
@c let day = (tokens / 1_000_000) * price;
@m const month = day * 22;
@v day *= leverFactor;
@g function callModel(task: Task) {
@g2   if (spentToday + cost(task) > DAILY_CAP)
@g3     throw new Error("budget exceeded: queue it or use the small model");
}`
    },
    frames(p) {
      const tasks = p.users * p.tasks, tokens = tasks * p.tok * 1000;
      const day = tokens / 1e6 * p.price, month = day * DAYS;
      const lv = LEVERS[p.lever], day2 = day * lv[1], month2 = day2 * DAYS;
      const per = day2 / tasks;
      const over = day2 > p.cap, cut = over ? Math.floor(p.cap / per) : tasks;
      const $ = v => v >= 100 ? Math.round(v).toLocaleString('en-US') : v.toFixed(2);
      const fr = [];
      const lines = [];
      lines.push(['Tasks per day', `${p.users} \u00d7 ${p.tasks}`, tasks.toLocaleString('en-US'), 0]);
      fr.push({ ph: 1, L: lines.slice(), say: `${p.users} users each run ${p.tasks} tasks a day: <b>${tasks.toLocaleString('en-US')} tasks</b>.`, calc: `${p.users} \u00d7 ${p.tasks} = ${tasks.toLocaleString('en-US')}`, line: 't' });
      lines.push(['Tokens per day', `\u00d7 ${p.tok},000`, (tokens / 1e6).toLocaleString('en-US') + ' million', 0]);
      fr.push({ ph: 2, L: lines.slice(), say: `Each task reads and writes about ${p.tok},000 tokens, so the day uses <b>${(tokens / 1e6).toLocaleString('en-US')} million tokens</b>.`, calc: `${tasks.toLocaleString('en-US')} \u00d7 ${p.tok},000 = ${(tokens / 1e6).toLocaleString('en-US')} M`, line: 'k' });
      lines.push(['Cost per day', `\u00d7 $${p.price} per million`, '$' + $(day), day]);
      fr.push({ ph: 3, L: lines.slice(), say: `At a made up ${p.price} dollars per million tokens the day costs <b>${$(day)} dollars</b>, which is ${(day / tasks * 100).toFixed(2)} cents per task.`, calc: `${(tokens / 1e6).toLocaleString('en-US')} \u00d7 ${p.price} = $${$(day)}`, line: 'c' });
      lines.push(['Cost per month', `\u00d7 ${DAYS} working days`, '$' + $(month), month]);
      fr.push({ ph: 4, L: lines.slice(), say: `Over ${DAYS} working days that is <b>${$(month)} dollars a month</b>. This is the number the sponsor will ask about.`, calc: `$${$(day)} \u00d7 ${DAYS} = $${$(month)}`, line: 'm' });
      lines.push(['With the lever', lv[2], '$' + $(month2) + ' a month', month2]);
      fr.push({ ph: 5, L: lines.slice(), say: p.lever === 'none' ? 'No lever applied, so the bill stays the same.' : `Apply the lever: ${lv[2]}. The month drops to <b>${$(month2)} dollars</b>, and a day to ${$(day2)} dollars.`, calc: `$${$(month)} \u00d7 ${lv[1]} = $${$(month2)}`, line: 'v' });
      fr.push({ ph: 6, L: lines.slice(), over, cut, say: over ? `The daily budget in code is ${p.cap} dollars, but the day would cost ${$(day2)}. The guard trips at about <b>task ${cut.toLocaleString('en-US')} of ${tasks.toLocaleString('en-US')}</b>. From then on the code queues tasks or sends them to the small model, so the cap holds.` : `The day costs ${$(day2)} dollars, under the ${p.cap} dollar cap. The guard never trips, but it is there for the night a loop goes wrong.`, calc: over ? `cap / cost per task = ${p.cap} / ${per.toFixed(4)} = ${cut.toLocaleString('en-US')} tasks` : `$${$(day2)} \u2264 $${p.cap}`, line: ['g', 'g2', 'g3'] });
      fr.forEach(f => { f.over = over; f.cut = cut; f.tasks = tasks; f.day2 = day2; f.month = month; });
      return fr;
    },
    paint(z, f) {
      const c = z.col, p = z.p;
      D.text(z.g, 'The bill, one line per Step', 16, 22, { s: 12.5, b: true, c: c.ink2 });
      const maxv = Math.max(f.month, 1);
      f.L.forEach((l, i) => {
        const y = 32 + i * 40;
        MLZ.rr(z.g, 16, y, z.W - 32, 34, 8, { fill: c.surf, stroke: i === f.L.length - 1 && f.ph < 6 ? FDZ.col(z, 'accent') : c.line, w: i === f.L.length - 1 && f.ph < 6 ? 2 : 1 });
        D.text(z.g, l[0], 26, y + 21, { s: 12.5, b: true, c: c.ink });
        D.text(z.g, l[1], 160, y + 21, { s: MLZ.fit(z.g, l[1], 200, 11.5), c: c.ink2 });
        if (l[3]) { const w = Math.max(4, l[3] / maxv * 140); MLZ.rr(z.g, 370, y + 10, w, 14, 4, { fill: FDZ.col(z, i === 4 ? 'green' : 'orange') }); }
        D.text(z.g, l[2], z.W - 26, y + 21, { a: 'right', s: MLZ.fit(z.g, l[2], 130, 12.5, { b: true }), b: true, c: c.ink });
      });
      if (f.ph >= 6) {
        const y = 254, w = z.W - 32;
        D.text(z.g, `One day of tasks against the ${p.cap} dollar cap`, 16, y, { s: 12, b: true, c: c.ink2 });
        MLZ.rr(z.g, 16, y + 8, w, 22, 6, { fill: c.bg, stroke: c.line, w: 1 });
        const okw = f.cut / f.tasks * w;
        MLZ.rr(z.g, 16, y + 8, Math.max(okw, 4), 22, 6, { fill: FDZ.col(z, 'green') });
        if (f.over) {
          MLZ.rr(z.g, 16 + okw, y + 8, w - okw, 22, 6, { fill: FDZ.tint(z, 'red', 0.35), stroke: FDZ.col(z, 'red'), w: 1, dash: [4, 3] });
          D.line(z.g, 16 + okw, y + 2, 16 + okw, y + 36, c.red, 2);
          D.text(z.g, 'cap trips: queue or small model', Math.min(Math.max(16 + okw, 120), z.W - 120), y + 50, { a: 'center', s: 11, b: true, c: c.red });
        }
        FDZ.banner(z, f.over ? `Cap enforced at task ${f.cut.toLocaleString('en-US')}: the bill cannot pass $${p.cap} a day` : `Under the cap: $${f.day2.toFixed(2)} of $${p.cap} a day`, !f.over);
      }
    }
  });
})();

/* =====================================================================================================
   5.6  Incident drill: play incident commander, pick the first move and the update cadence, read the timeline
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const SC = {
    provider: { sh: ['Alert: model API 503 errors at 40%', 'Customer: assistant says something went wrong', 'Bundle: provider 503, no fallback set', 'Fallback model on, degraded mode'], t: 'Model provider outage', alert: 'Model API errors (503) rising to 40 percent of calls', msg: 'Claims team: the assistant just says something went wrong', log: 'upstream 503 from provider, 3 retries used, no fallback configured', fix: 'Switch to the fallback model and turn on degraded mode', cause: 'A regional outage at the model provider', act: 'Add an automatic fallback model and a provider status check to the runbook', ai: true },
    regress: { sh: ['Alert: quality sample 78%, threshold 92', 'Customer: replies rejected by ticket system', 'Bundle: response model is not the pinned one', 'Old model pinned, auto replies paused'], t: 'Quality drop after a model change', alert: 'Weekly quality sample at 78 percent, threshold 92', msg: 'Team lead: replies now end in odd formats and the ticket system rejects them', log: 'response.model = made-up-large-2026-06, the pinned version was not used', fix: 'Pin the old model again and pause auto replies with their flag', cause: 'The config used a model alias that moved to a new version', act: 'Pin exact versions, and alert when the response model differs from the release manifest', ai: true },
    inject: { sh: ['Report: bot promised a 4,000 dollar refund', 'Support lead sends the chat transcript', 'Bundle: issue_refund proposed from chat text', 'Refund tool killed, a person approves'], t: 'Prompt injection report', alert: 'No alert fired', msg: 'Support lead: a customer pasted text that made the bot promise a 4,000 dollar refund', log: 'tool call issue_refund(amount=4000) proposed from a chat message', fix: 'Kill switch on the refund tool, drafts only, a person approves every refund', cause: 'A tool with money attached ran without human approval', act: 'Human approval on money tools, an injection test set in the evals, and an abuse report path', ai: true },
    deploy: { sh: ['Alert: HTTP 5xx at 12% since 1.5.0', 'Customer: nobody can save a ticket', 'Bundle: column "priority" does not exist', 'Release rolled back with helm'], t: 'Bad release', alert: 'HTTP 5xx at 12 percent since release 1.5.0', msg: 'Claims team: we cannot save any ticket', log: 'ERROR column "priority" does not exist', fix: 'Roll back the release with helm rollback', cause: 'A database column was dropped in the same release as the code change', act: 'Expand and contract migrations only, and a rollback test in staging', ai: false }
  };
  const FIRST = { mitigate: ['Mitigate first: flag off, fallback or rollback', 10], diagnose: ['Find the root cause first, then fix', 55], wait: ['Wait for more data before acting', 90] };
  CW.trace('fdincdrill', {
    title: 'Incident drill: you are the incident commander',
    sub: 'Pick a scenario, how many users it hits and your first move, and how often you will update the customer. Each Step reveals one signal or one decision and adds it to the timeline. The end shows how long users were hurt and whether your updates kept pace.',
    ask: 'The customer\u2019s claims team is stuck and their manager is on the phone. Do you start reading code, or do you stop the bleeding first?',
    rule: 'MITIGATE FIRST, ROOT CAUSE LATER. SEVERITY SETS THE UPDATE CADENCE',
    take: f => { const e = f[f.length - 1]; return e.first === 'mitigate' ? `Mitigating first ended user impact at minute ${e.end}. The root cause waits for the postmortem, when nobody is under pressure.` : `Users were hurt for ${e.end} minutes. With a flag, a fallback or a rollback ready, the same incident ends near minute ${e.ifm}. Stop the bleeding first.`; },
    W: 660, H: 420,
    params: [
      { k: 'sc', label: 'Scenario', type: 'select', v: 'regress', opts: Object.entries(SC).map(([k, s]) => [k, s.t]) },
      { k: 'users', label: 'Share of users affected (percent)', min: 1, max: 100, v: 60 },
      { k: 'data', label: 'Data or money at risk', type: 'check', v: false },
      { k: 'first', label: 'Your first move', type: 'select', v: 'mitigate', opts: Object.entries(FIRST).map(([k, t]) => [k, t[0]]) },
      { k: 'cad', label: 'Minutes between customer updates', min: 15, max: 120, v: 30 }
    ],
    tips: [
      { t: 'Play the model change drop with mitigate first and updates every 30 minutes.', set: { sc: 'regress', users: 60, data: false, first: 'mitigate', cad: 30 }, play: true },
      { t: 'Same incident, but dig for the root cause first and update every 90 minutes.', set: { sc: 'regress', users: 60, data: false, first: 'diagnose', cad: 90 }, play: true },
      { t: 'A prompt injection with money at risk. Severity jumps even with few users.', set: { sc: 'inject', users: 5, data: true, first: 'mitigate', cad: 30 }, play: true }
    ],
    code: {
      python: `@s sev = 1 if users >= 50 or at_risk else 2 if users >= 10 else 3
@c every = {1: 30, 2: 60, 3: 240}[sev]       # minutes between updates
@r roles = assign("commander", "comms", "scribe", "ops")
@m mitigate()                             # flag off, fallback, rollback
@u while impact(): post_update(every)
@p postmortem(blameless=True, actions=owners)`,
      typescript: `@s const sev = users >= 50 || atRisk ? 1 : users >= 10 ? 2 : 3;
@c const every = { 1: 30, 2: 60, 3: 240 }[sev]; // minutes between updates
@r const roles = assign("commander", "comms", "scribe", "ops");
@m mitigate(); // flag off, fallback, rollback
@u while (impact()) postUpdate(every);
@p postmortem({ blameless: true, actions: owners });`
    },
    frames(p) {
      const s = SC[p.sc];
      const sev = p.users >= 50 || p.data ? 1 : p.users >= 10 ? 2 : 3;
      const need = { 1: 30, 2: 60, 3: 240 }[sev];
      const fm = FIRST[p.first][1], end = fm + 5;
      const ev = [];
      const fr = [];
      const add = (t, kind, text) => { ev.push({ t, kind, text }); ev.sort((a, b) => a.t - b.t); };
      add(0, 'signal', s.sh[0]);
      fr.push({ ph: 1, ev: ev.slice(), say: `Minute 0. Signal: <b>${FDZ.esc(s.alert)}</b>. Open the incident, start a timeline and a bridge call with the customer\u2019s on call.`, calc: 't = 0, incident open' });
      add(3, 'signal', s.sh[1]);
      fr.push({ ph: 2, ev: ev.slice(), sev, say: `Minute 3. The customer writes: <i>${FDZ.esc(s.msg)}</i>. ${p.users} percent of users are affected${p.data ? ' and data or money is at risk' : ''}, so this is <b>SEV${sev}</b>. The policy asks for an update every ${need} minutes.`, calc: [`users ${p.users}%${p.data ? ', at risk' : ''} \u2192 SEV${sev}`, `update every ${need} min`], line: ['s', 'c'] });
      add(5, 'role', 'Roles: commander (you), comms, scribe, ops');
      add(Math.min(10, fm - 1), 'update', 'First update to the customer');
      fr.push({ ph: 3, ev: ev.slice(), sev, say: 'Minute 5. Name the roles out loud. You, the commander, decide and do not type commands. Comms writes to the customer. The scribe keeps the timeline. Ops makes the changes. Comms sends the first update to the customer by minute ' + Math.min(10, fm - 1) + '.', calc: 'roles: IC, comms, scribe, ops', line: 'r' });
      add(8, 'signal', s.sh[2]);
      fr.push({ ph: 4, ev: ev.slice(), sev, say: `Minute 8. The customer\u2019s engineer runs your diagnostic script and shares one line: <b>${FDZ.esc(s.log)}</b>.`, calc: 'evidence: diagnostic bundle line' });
      add(fm, 'fix', (p.first === 'mitigate' ? 'Mitigated: ' : 'Late fix: ') + s.sh[3].charAt(0).toLowerCase() + s.sh[3].slice(1));
      fr.push({ ph: 5, ev: ev.slice(), sev, say: `Minute ${fm}. ${p.first === 'mitigate' ? `You mitigate first: <b>${FDZ.esc(s.fix)}</b>. Impact stops while the cause is still unknown.` : p.first === 'diagnose' ? `You spent the time finding the cause: ${FDZ.esc(s.cause.toLowerCase())}. Only now do you apply the fix. Users were stuck the whole time.` : `You waited for more data. Only now do you act. Users were stuck the whole time.`}`, calc: `mitigated at ${fm} min`, line: 'm' });
      const ups = [];
      for (let t = p.cad; t < end; t += p.cad) ups.push(t);
      ups.forEach(t => add(t, 'update', 'Update to the customer'));
      add(end, 'update', 'Resolved notice, postmortem date set');
      ev.sort((a, b) => a.t - b.t);
      const slow = p.cad > need;
      fr.push({ ph: 6, ev: ev.slice(), sev, say: `Updates went out every ${p.cad} minutes, ${ups.length} before the all clear at minute ${end}. ${slow ? `<b>Too slow for SEV${sev}</b>, which asks for every ${need} minutes. Silence is what customers remember.` : `That meets the SEV${sev} policy of every ${need} minutes.`}`, calc: `${ups.length} updates, every ${p.cad} min ${slow ? '>' : '\u2264'} ${need}`, line: 'u' });
      fr.push({ ph: 7, ev: ev.slice(), sev, say: `Later, a blameless postmortem. Cause: <b>${FDZ.esc(s.cause)}</b>. Action: ${FDZ.esc(s.act)}, with an owner and a date.`, calc: `user impact = ${end} min`, line: 'p' });
      fr.forEach(f => { f.end = end; f.first = p.first; f.ifm = FIRST.mitigate[1] + 5; f.slow = slow; f.need = need; });
      return fr;
    },
    paint(z, f) {
      const c = z.col, p = z.p, s = SC[p.sc];
      const lw = 236;
      FDZ.node(z, 16, 14, lw, 70, 'Scenario', s.t + (s.ai ? ' (an AI incident)' : ''), { on: true, col: 'accent' });
      if (f.sev) FDZ.node(z, 16, 94, lw, 70, 'Severity: SEV' + f.sev, `${p.users}% of users${p.data ? ', data or money at risk' : ''}. Update every ${f.need} min.`, { on: true, col: f.sev === 1 ? 'red' : f.sev === 2 ? 'orange' : 'yellow' });
      if (f.ph >= 3) FDZ.node(z, 16, 174, lw, 70, 'Roles', 'Commander, comms, scribe, ops. The commander does not type commands.', { on: f.ph === 3, col: 'purple' });
      if (f.ph >= 5) FDZ.node(z, 16, 254, lw, 64, f.first === 'mitigate' ? 'Mitigated first' : 'Root cause first', f.first === 'mitigate' ? 'Impact stopped early' : 'Users stuck while digging', { on: true, col: f.first === 'mitigate' ? 'green' : 'red' });
      const tx = 270, tw = z.W - tx - 16;
      D.text(z.g, 'Timeline', tx, 26, { s: 12.5, b: true, c: c.ink2 });
      D.line(z.g, tx + 40, 34, tx + 40, 340, c.line, 2);
      const rows = f.ev.slice(0, 11);
      rows.forEach((e, i) => {
        const y = 40 + i * 27;
        const col = e.kind === 'signal' ? 'orange' : e.kind === 'fix' ? 'green' : e.kind === 'role' ? 'purple' : 'accent';
        z.g.save(); z.g.fillStyle = FDZ.col(z, col); z.g.beginPath(); z.g.arc(tx + 40, y + 10, 5, 0, Math.PI * 2); z.g.fill(); z.g.restore();
        D.text(z.g, e.t + ' min', tx + 30, y + 14, { a: 'right', s: 11, b: true, c: c.ink2 });
        D.text(z.g, e.text, tx + 52, y + 14, { s: MLZ.fit(z.g, e.text, tw - 40, 11.5), c: c.ink });
      });
      if (f.ev.length > 11) D.text(z.g, `and ${f.ev.length - 11} more updates`, tx + 52, 40 + 11 * 27 + 10, { s: 11, c: c.ink2 });
      if (f.ph >= 7) FDZ.banner(z, `Users hurt for ${f.end} minutes${f.slow ? ', updates too slow' : ''}`, f.first === 'mitigate' && !f.slow);
    }
  });
})();

/* =====================================================================================================
   5.6  Diagnostic bundle: build the script the customer runs, item by item, with redaction before export
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const SYM = {
    slow: ['Answers are slow', [['Versions', 'app, chart and model versions', 2], ['Latency by hop', 'p50 and p95 per span from the local trace file', 40], ['Resource use', 'CPU, memory, GPU and queue depth on each pod', 6], ['Recent logs', 'the last N log lines of each service', 0]]],
    login: ['Users cannot sign in', [['Versions', 'app and identity library versions', 2], ['Config hash', 'sha256 of the SSO settings, never the secrets', 1], ['Clock check', 'time offset from the customer\u2019s time server', 1], ['Recent logs', 'the last N log lines of the auth service', 0]]],
    model: ['Cannot reach the model', [['Versions', 'app and gateway versions', 2], ['Connectivity', 'DNS, proxy and TLS check to the model endpoint', 3], ['Provider errors', 'counts of 4xx and 5xx from the provider by code', 2], ['Recent logs', 'the last N log lines of the gateway', 0]]],
    wrong: ['Answers look wrong', [['Versions', 'app, model and prompt versions from the release manifest', 2], ['Retrieval check', 'top document ids for 5 sample questions, no text', 4], ['Eval run', 'the acceptance suite score on the current config', 3], ['Recent logs', 'the last N log lines, prompts as hashes only', 0]]]
  };
  CW.trace('fdincbundle', {
    title: 'A diagnostic bundle the customer runs for you',
    sub: 'You cannot log in to the customer\u2019s servers. Pick the symptom, how many log lines to collect, and the redaction rules. Each Step adds one item to the script the customer runs, then redacts, then packs and checksums the bundle for their review.',
    ask: 'The hospital will not give you access to its servers, and its logs hold patient names. How do you still find out why the assistant is slow?',
    rule: 'COLLECT ONLY WHAT THE SYMPTOM NEEDS. REDACT ON SITE. THE CUSTOMER REVIEWS BEFORE IT LEAVES',
    take: f => { const e = f[f.length - 1]; return e.stop ? 'The bundle was stopped on site because it would have carried raw prompts out. Turn redaction on, or keep prompts as hashes, and run it again.' : `The customer ran one script, reviewed a ${e.kb} KB bundle with ${e.masked} values masked, and sent it. You debug from evidence, and their data stays theirs.`; },
    W: 660, H: 400,
    params: [
      { k: 'sym', label: 'Symptom', type: 'select', v: 'slow', opts: Object.entries(SYM).map(([k, s]) => [k, s[0]]) },
      { k: 'lines', label: 'Log lines per service', min: 100, max: 5000, v: 1000 },
      { k: 'redact', label: 'Redact emails, names and tokens', type: 'check', v: true },
      { k: 'prompts', label: 'Include raw prompts', type: 'check', v: false }
    ],
    tips: [
      { t: 'Play the slow answers bundle with redaction on.', set: { sym: 'slow', lines: 1000, redact: true, prompts: false }, play: true },
      { t: 'Wrong answers, with 3,000 log lines. Prompts stay as hashes.', set: { sym: 'wrong', lines: 3000, redact: true, prompts: false }, play: true },
      { t: 'Turn redaction off and include raw prompts. The script refuses to pack it.', set: { sym: 'wrong', lines: 1000, redact: false, prompts: true }, play: true }
    ],
    code: {
      python: `@i for item in items_for(symptom):
@a     bundle.add(item.collect())
@r if redact: bundle = mask(bundle, EMAIL, NAME, TOKEN)
@x if raw_prompts and not redact:
@x2     raise SystemExit("policy: raw prompts never leave the site")
@t tar = pack(bundle); sha = sha256(tar)
@v print("review", tar, sha, "then send it")`,
      typescript: `@i for (const item of itemsFor(symptom)) {
@a   bundle.add(item.collect());
}
@r if (redact) bundle = mask(bundle, EMAIL, NAME, TOKEN);
@x if (rawPrompts && !redact)
@x2   throw new Error("policy: raw prompts never leave the site");
@t const tar = pack(bundle); const sha = sha256(tar);
@v console.log("review", tar, sha, "then send it");`
    },
    frames(p) {
      const s = SYM[p.sym];
      const logKb = Math.round(p.lines * 0.15 * 3);
      const items = [];
      const fr = [{ ph: 0, items: [], say: `Symptom: <b>${s[0]}</b>. You write one script for the customer\u2019s engineer to run. It reads and collects, and it changes nothing on their systems.`, calc: 'mode: read only' }];
      s[1].forEach(([name, what, kb]) => {
        const size = kb || logKb;
        items.push({ name, what: name === 'Recent logs' ? what.replace('N', p.lines.toLocaleString('en-US')) : what, kb: size });
        fr.push({ ph: 1, items: items.slice(), say: `Add <b>${name}</b>: ${name === 'Recent logs' ? `the last ${p.lines.toLocaleString('en-US')} lines of each of 3 services` : what}. About ${size} KB.`, calc: `${name}: ${size} KB`, line: ['i', 'a'] });
      });
      const total = items.reduce((a, b) => a + b.kb, 0);
      const masked = p.redact ? Math.round(p.lines * 3 / 40) + Math.round(p.lines * 3 / 120) : 0;
      if (p.prompts && !p.redact) {
        fr.push({ ph: 3, items: items.slice(), stop: true, say: '<b>Stop.</b> The bundle would carry raw prompts with personal data off the site, and redaction is off. The script refuses to pack it, as the customer\u2019s policy and your DPA require.', calc: 'raw prompts + no redaction \u2192 refused', line: ['x', 'x2'] });
        fr.forEach(f => { f.stop = true; });
        return fr;
      }
      fr.push({ ph: 2, items: items.slice(), masked, say: p.redact ? `Redact on site: emails, names and API tokens are replaced with placeholders. About <b>${masked.toLocaleString('en-US')} values</b> masked. ${p.prompts ? 'Prompts are included, after redaction.' : 'Prompts appear only as hashes.'}` : 'Redaction is off. Only safe if the customer confirmed the logs hold no personal data. Ask in writing.', calc: p.redact ? `masked = ${masked}` : 'no redaction', line: 'r' });
      const kb = Math.round(total * 0.25);
      fr.push({ ph: 4, items: items.slice(), masked, kb, say: `Pack it: ${total} KB compresses to about <b>${kb} KB</b>. The script prints a sha256 checksum so both sides know the file was not changed. The customer opens it, reviews it, and only then sends it.`, calc: `${total} KB \u2192 ${kb} KB, sha256 printed`, line: ['t', 'v'] });
      fr.forEach(f => { f.masked = masked; f.kb = kb; f.stop = false; });
      return fr;
    },
    paint(z, f) {
      const c = z.col, p = z.p;
      D.text(z.g, 'diag-bundle.sh, run by the customer', 16, 22, { s: 12.5, b: true, c: c.ink2 });
      const s = SYM[p.sym][1];
      const w = z.W - 32;
      s.forEach((it, i) => {
        const y = 32 + i * 46, got = f.items[i];
        if (!got) { FDZ.node(z, 16, y, w, 40, it[0], 'not collected yet', { dim: true, dash: [5, 4] }); return; }
        FDZ.node(z, 16, y, w, 40, got.name, got.what, { on: f.ph === 1 && i === f.items.length - 1, col: 'accent', tag: got.kb + ' KB' });
      });
      const y = 32 + 4 * 46 + 6;
      if (f.ph >= 2 && !f.stop) FDZ.node(z, 16, y, (w - 12) / 2, 52, p.redact ? 'Redacted on site' : 'No redaction', p.redact ? `${f.masked.toLocaleString('en-US')} values masked. Prompts ${p.prompts ? 'redacted' : 'as hashes'}.` : 'Only with written confirmation', { on: true, col: p.redact ? 'green' : 'orange' });
      if (f.ph >= 4) FDZ.node(z, 28 + (w - 12) / 2, y, (w - 12) / 2, 52, `Bundle: about ${f.kb} KB`, 'tar.gz and sha256, the customer reviews it', { on: true, col: 'green' });
      if (f.stop) FDZ.node(z, 16, y, w, 52, 'Refused: raw prompts would leave the site', 'Turn redaction on, or keep prompts as hashes', { on: true, col: 'red' });
      if (f.stop) FDZ.banner(z, 'Policy stop: nothing was packed', false);
      else if (f.ph >= 4) FDZ.banner(z, 'Bundle ready for the customer to review and send', true);
    }
  });
})();
