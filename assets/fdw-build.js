/* ===== Forward Deployed Engineer, section 3: Build and prove (chapters 3.1 to 3.5). Animations built with CW.trace
   (assets/clearwhy.js) and the FDZ helpers (assets/fdwidgets.js). Chapters 3.6 to 3.10 keep theirs in fdw-build2.js.
   Everything runs on tiny made up data inside the page, so nothing is sent anywhere. ===== */

/* =====================================================================================================
   3.1  A prototype in days: fill each day with the golden path first, and mark what is real, faked or cut
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  // name, half days to build for real, half days to fake it, part of the golden path
  const FEATS = [
    ['load', 'Load a sample of their data', 2, 1, true],
    ['ask', 'Answer one real question end to end', 3, 1, true],
    ['ui', 'A simple screen for users', 2, 1, false],
    ['chart', 'Trend chart', 2, 1, false],
    ['export', 'Export to Excel', 1, 1, false],
    ['login', 'Single sign on login', 4, 1, false],
    ['alerts', 'Email alerts', 3, 1, false]
  ];
  function plan(p) {
    let left = p.days * 2, at = 0;
    const out = [];
    FEATS.forEach(([k, name, real, fake, core]) => {
      if (!core && !p[k]) return;
      let how = 'cut', cost = 0;
      if (real <= left) { how = 'real'; cost = real; }
      else if (p.fake && fake <= left) { how = 'faked'; cost = fake; }
      out.push({ k, name, how, start: at, cost, core });
      left -= cost; at += cost;
    });
    return { out, left };
  }
  CW.trace('fdprotodays', {
    title: 'A prototype in days: what is real, what is faked',
    sub: 'Set how many days you have and tick the features the customer asked for. Each Step fills one day, golden path first, and marks every feature as built for real, faked for the demo, or cut. The last Step lists the demo risks.',
    ask: 'A claims team wants to see your idea on their own data by Friday. It is Monday. What do you build for real, what do you fake, and what do you leave out?',
    rule: 'GOLDEN PATH FIRST \u2192 REAL IF IT FITS \u2192 FAKE IF IT IS CHEAP \u2192 ELSE CUT',
    take: f => { const l = f[f.length - 1]; const n = l.plan.out.filter(x => x.how !== 'real').length; return n ? `Every faked or cut feature is a demo risk. Say it out loud in the demo, so nobody leaves thinking the ${n === 1 ? 'fake is' : 'fakes are'} real.` : 'Everything fits for real this time. Spend any spare half day on a rehearsal and a backup recording, not on polish.'; },
    W: 660, H: 400,
    params: [
      { k: 'days', label: 'Days until the demo', min: 1, max: 5, v: 4 },
      { k: 'ui', label: 'A simple screen for users', type: 'check', v: false },
      { k: 'chart', label: 'Trend chart', type: 'check', v: true },
      { k: 'export', label: 'Export to Excel', type: 'check', v: false },
      { k: 'login', label: 'Single sign on login', type: 'check', v: true },
      { k: 'alerts', label: 'Email alerts', type: 'check', v: false },
      { k: 'fake', label: 'Allow faking (a stub or a person behind the screen)', type: 'check', v: true }
    ],
    tips: [
      { t: 'Play the default: four days, with a chart and login asked for. Login does not fit for real, so it gets faked.', play: true },
      { t: 'Turn faking off. Features that do not fit are now cut instead.', set: { fake: false }, play: true },
      { t: 'Give yourself five days and tick every box. The screen, chart and export become real, but login and alerts still do not fit.', set: { days: 5, ui: true, chart: true, export: true, login: true, alerts: true, fake: true }, play: true }
    ],
    code: {
      python: `def plan(days, features, allow_fake):
@cap    left = days * 2   # half days
    for name, real, fake in features:
@real       if real <= left:
@r2             left -= real; mark(name, "real")
@fake       elif allow_fake and fake <= left:
@f2             left -= fake; mark(name, "faked")
        else:
@cut            mark(name, "cut")
@risk   return [n for n in marks if marks[n] != "real"]`,
      typescript: `function plan(days: number, features: [string, number, number][], allowFake: boolean) {
@cap   let left = days * 2; // half days
  for (const [name, real, fake] of features) {
@real     if (real <= left) {
@r2       left -= real; mark(name, "real");
@fake     } else if (allowFake && fake <= left) {
@f2       left -= fake; mark(name, "faked");
    } else {
@cut       mark(name, "cut");
    }
  }
@risk   return Object.keys(marks).filter((n) => marks[n] !== "real");
}`
    },
    frames(p) {
      const P = plan(p), cap = p.days * 2;
      const fr = [{ ph: 0, day: 0, say: `You have <b>${p.days} day${p.days > 1 ? 's' : ''}</b>, which is ${cap} half days. The two golden path features come first: load their data, and answer one real question end to end.`, calc: `capacity = ${p.days} \u00d7 2 = ${cap} half days`, line: 'cap' }];
      for (let d = 1; d <= p.days; d++) {
        const lo = (d - 1) * 2, hi = d * 2;
        const here = P.out.filter(x => x.cost && x.start < hi && x.start + x.cost > lo);
        const names = here.map(x => `${x.name} (${x.how})`).join(', ');
        const anyFake = here.some(x => x.how === 'faked');
        fr.push({ ph: 1, day: d, say: here.length ? `Day ${d}: ${FDZ.esc(names)}.${anyFake ? ' A faked feature looks real on screen, but a stub or a person does the work behind it.' : ''}` : `Day ${d}: nothing left to build. Rehearse the demo and record a backup video.`, calc: `day ${d}: ${here.length ? here.map(x => x.k + ' ' + x.how).join(', ') : 'rehearse'}`, line: anyFake ? ['fake', 'f2'] : ['real', 'r2'] });
      }
      const cut = P.out.filter(x => x.how === 'cut'), fake = P.out.filter(x => x.how === 'faked');
      if (cut.length) fr.push({ ph: 2, day: p.days, say: `Cut, because neither the real version nor a fake fits: <b>${FDZ.esc(cut.map(x => x.name).join(', '))}</b>. Tell the customer it is on the list for later.`, calc: `cut: ${cut.map(x => x.k).join(', ')}`, line: 'cut' });
      fr.push({ ph: 3, day: p.days, say: fake.length || cut.length ? `Demo risks: ${FDZ.esc(fake.map(x => x.name + ' is faked').concat(cut.map(x => x.name + ' is missing')).join(', '))}. Write them on the first slide of your notes.` : 'No demo risks from faking. Every feature on screen is real.', calc: `risks = ${fake.length + cut.length}`, line: 'risk' });
      fr.forEach(f => { f.plan = P; });
      return fr;
    },
    paint(z, f) {
      const c = z.col, p = z.p, P = f.plan, cap = p.days * 2;
      const LX = 16, LW = 200, X0 = 226, TW = z.W - X0 - 16, Y0 = 34, RH = 30;
      const hw = TW / cap;
      for (let d = 0; d < p.days; d++) {
        const on = f.day === d + 1;
        MLZ.rr(z.g, X0 + d * 2 * hw + 1, Y0 - 24, 2 * hw - 2, 20, 6, { fill: on ? FDZ.tint(z, 'accent', 0.35) : c.bg, stroke: on ? FDZ.col(z, 'accent') : c.line, w: on ? 2 : 1 });
        D.text(z.g, 'Day ' + (d + 1), X0 + (d * 2 + 1) * hw, Y0 - 10, { a: 'center', s: 11.5, b: true, c: c.ink });
        if (d) D.line(z.g, X0 + d * 2 * hw, Y0 - 2, X0 + d * 2 * hw, Y0 + P.out.length * RH, c.line, 1, [3, 3]);
      }
      const reach = f.day * 2;
      P.out.forEach((x, i) => {
        const y = Y0 + i * RH;
        const shown = x.how === 'cut' ? f.ph >= 2 : x.start < reach;
        D.text(z.g, x.name, LX, y + 19, { s: MLZ.fit(z.g, x.name, LW - 10, 12, { b: x.core }), b: x.core, c: shown ? c.ink : c.ink2 });
        if (!shown) return;
        if (x.how === 'cut') { FDZ.pill(z, X0 + 4, y + 4, 'cut, does not fit', 'ink2', { s: 10.5 }); return; }
        const w = Math.min(x.start + x.cost, reach) - x.start;
        const col = x.how === 'real' ? 'green' : 'orange';
        MLZ.rr(z.g, X0 + x.start * hw + 2, y + 4, w * hw - 4, RH - 8, 6, { fill: FDZ.tint(z, col, x.how === 'real' ? 0.55 : 0.3), stroke: FDZ.col(z, col), w: 1.6, dash: x.how === 'faked' ? [5, 3] : undefined });
        const lab = x.how === 'real' ? 'real' : 'faked';
        if (w * hw > 40) D.text(z.g, lab, X0 + (x.start + w / 2) * hw, y + 19, { a: 'center', s: 11, b: true, c: c.ink });
      });
      const yb = Y0 + Math.max(P.out.length, 5) * RH + 10;
      FDZ.pill(z, 16, yb, 'real: built and working', 'green', { s: 10.5 });
      FDZ.pill(z, 190, yb, 'faked: stub or a person behind it', 'orange', { s: 10.5 });
      if (f.ph >= 3) {
        const risks = P.out.filter(x => x.how !== 'real').map(x => x.name + (x.how === 'cut' ? ' (missing)' : ' (faked)'));
        FDZ.node(z, 16, Math.max(yb + 30, z.H - 48 - 72), z.W - 32, Math.min(72, z.H - 48 - (yb + 30)), 'Demo risks to say out loud', risks.length ? risks.join(', ') : 'None. Use spare time to rehearse.', { on: true, col: risks.length ? 'orange' : 'green' });
        FDZ.banner(z, risks.length ? risks.length + ' demo risk' + (risks.length > 1 ? 's' : '') + ' to name in the demo' : 'Everything on screen is real', !risks.length);
      }
    }
  });
})();

/* =====================================================================================================
   3.1  Throw it away or let it grow? Five questions move the needle from throwaway to evolutionary
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const Q = {
    users: ['Who will use it?', { demo: ['Only the people at the demo', 0], pilot: ['A pilot group of 10 to 50', 1], dept: ['The whole department', 2] }],
    data: ['What data does it touch?', { synth: ['Synthetic, made up rows', 0], sample: ['A sample of real data', 1], live: ['Live production data', 2] }],
    owner: ['Who looks after it next?', { none: ['Nobody, it ends at the demo', 0], us: ['Our FDE team', 1], cust: ['The customer\u2019s IT team', 2] }],
    sec: ['How sensitive is it?', { none: ['Nothing sensitive', 0], internal: ['Internal company data', 1], reg: ['Regulated (health, money, personal)', 2] }]
  };
  const PRESET = {
    demo: ['A one off demo for the steering group', 'demo', 'synth', 2, 'none', 'none'],
    pilot: ['A pilot for one claims team', 'pilot', 'sample', 10, 'us', 'internal'],
    prod: ['The tool the whole department will run on', 'dept', 'live', 52, 'cust', 'reg']
  };
  const weeksPts = w => w > 12 ? 2 : w > 4 ? 1 : 0;
  CW.trace('fdprotokeep', {
    title: 'Throwaway or evolutionary prototype?',
    sub: 'Answer five questions about the prototype, or pick an example. Each Step reads one answer, adds its points on the notepad and moves the needle. At 5 points or more, build it to grow.',
    ask: 'Your demo went well and the customer asks to use it next week with real users. Do you keep the code you hacked in three days, or start again properly?',
    rule: 'USERS + DATA + LIFETIME + OWNER + SENSITIVITY \u2192 5 OR MORE MEANS BUILD IT TO GROW',
    take: f => f[f.length - 1].keep ? 'Evolutionary: from day one use a real repository, tests on the golden path, config not hard coding, and feature flags. Decide this before you write the first line.' : 'Throwaway: write it fast, label it a demo in big letters, and delete it after. Never let a throwaway quietly become production.',
    W: 660, H: 380,
    params: [
      { k: 'pick', label: 'Example', type: 'select', v: 'pilot', opts: Object.entries(PRESET).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own answers']]) },
      { k: 'users', label: Q.users[0], type: 'select', v: 'pilot', opts: Object.entries(Q.users[1]).map(([k, t]) => [k, t[0]]) },
      { k: 'data', label: Q.data[0], type: 'select', v: 'sample', opts: Object.entries(Q.data[1]).map(([k, t]) => [k, t[0]]) },
      { k: 'weeks', label: 'How many weeks will it live?', min: 1, max: 52, v: 10 },
      { k: 'owner', label: Q.owner[0], type: 'select', v: 'us', opts: Object.entries(Q.owner[1]).map(([k, t]) => [k, t[0]]) },
      { k: 'sec', label: Q.sec[0], type: 'select', v: 'internal', opts: Object.entries(Q.sec[1]).map(([k, t]) => [k, t[0]]) }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) { const t = PRESET[z.p.pick]; z.set({ users: t[1], data: t[2], weeks: t[3], owner: t[4], sec: t[5] }); }
      else if (k !== 'pick' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the pilot for one claims team. It lands close to the line.', play: true },
      { t: 'Pick the one off demo. Synthetic data, two weeks, nobody owns it next.', set: { pick: 'demo', users: 'demo', data: 'synth', weeks: 2, owner: 'none', sec: 'none' }, play: true },
      { t: 'Pick the department tool. Regulated live data means build it properly from the start.', set: { pick: 'prod', users: 'dept', data: 'live', weeks: 52, owner: 'cust', sec: 'reg' }, play: true }
    ],
    code: {
      python: `USERS = {"demo": 0, "pilot": 1, "dept": 2}
DATA = {"synth": 0, "sample": 1, "live": 2}
OWNER = {"none": 0, "us": 1, "cust": 2}
SENS = {"none": 0, "internal": 1, "reg": 2}

def keep_or_toss(users, data, weeks, owner, sens):
@u      score = USERS[users]
@d      score += DATA[data]
@w      score += 2 if weeks > 12 else 1 if weeks > 4 else 0
@o      score += OWNER[owner]
@s      score += SENS[sens]
@r      return "evolve" if score >= 5 else "throwaway"`,
      typescript: `const USERS: Record<string, number> = { demo: 0, pilot: 1, dept: 2 };
const DATA: Record<string, number> = { synth: 0, sample: 1, live: 2 };
const OWNER: Record<string, number> = { none: 0, us: 1, cust: 2 };
const SENS: Record<string, number> = { none: 0, internal: 1, reg: 2 };

function keepOrToss(users: string, data: string, weeks: number, owner: string, sens: string): string {
@u   let score = USERS[users];
@d   score += DATA[data];
@w   score += weeks > 12 ? 2 : weeks > 4 ? 1 : 0;
@o   score += OWNER[owner];
@s   score += SENS[sens];
@r   return score >= 5 ? "evolve" : "throwaway";
}`
    },
    frames(p) {
      const parts = [
        ['users', Q.users[0], Q.users[1][p.users][0], Q.users[1][p.users][1], 'u'],
        ['data', Q.data[0], Q.data[1][p.data][0], Q.data[1][p.data][1], 'd'],
        ['weeks', 'How long will it live?', p.weeks + ' week' + (p.weeks > 1 ? 's' : ''), weeksPts(p.weeks), 'w'],
        ['owner', Q.owner[0], Q.owner[1][p.owner][0], Q.owner[1][p.owner][1], 'o'],
        ['sec', Q.sec[0], Q.sec[1][p.sec][0], Q.sec[1][p.sec][1], 's']
      ];
      const why = {
        users: ['Only the demo audience sees it.', 'Real people will rely on it for weeks.', 'A whole department depends on it.'],
        data: ['Made up data cannot leak.', 'Real rows mean real care with copies.', 'Live data needs access control and audit.'],
        weeks: ['A short life, so shortcuts are fine.', 'Long enough for bugs to hurt.', 'Long enough to need upgrades and fixes.'],
        owner: ['Nobody inherits it.', 'You will have to fix it yourself.', 'Someone else must read and run your code.'],
        sec: ['No review needed.', 'The customer\u2019s internal rules apply.', 'Expect a security review and legal rules.']
      };
      const fr = [{ ph: 0, n: 0, say: 'Five questions decide whether this code should be thrown away after the demo or grown into the real thing.', calc: 'score = 0' }];
      let s = 0;
      parts.forEach((q, i) => {
        s += q[3];
        fr.push({ ph: 1, n: i + 1, say: `${q[1]} <b>${FDZ.esc(q[2])}</b>: +${q[3]}. ${why[q[0]][q[3]]}`, calc: `+ ${q[3]} (${q[0]}) = ${s}`, line: q[4] });
      });
      const keep = s >= 5;
      fr.push({ ph: 2, n: 5, say: keep ? `<b>${s} points is 5 or more: build an evolutionary prototype.</b> Treat this code as the first version of the product.` : `<b>${s} points is under 5: build a throwaway prototype.</b> Speed matters more than structure here.`, calc: `${s} ${keep ? '\u2265' : '<'} 5 \u2192 ${keep ? 'evolve' : 'throwaway'}`, line: 'r' });
      fr.forEach(f => { f.parts = parts; f.s = s; f.keep = keep; });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      const bw = 300, bh = 50, gap = 6;
      f.parts.forEach((q, i) => {
        const y = 12 + i * (bh + gap);
        if (f.n < i + 1) { FDZ.node(z, 16, y, bw, bh, q[1], 'waiting', { dim: true, dash: [5, 4] }); return; }
        FDZ.node(z, 16, y, bw, bh, q[1], q[2], { on: f.n === i + 1 && f.ph === 1, col: 'accent', tag: '+' + q[3] });
      });
      // the needle: from throwaway (0) to evolve (10)
      const gx = 346, gw = z.W - gx - 20, gy = 70;
      const run = f.parts.slice(0, f.n).reduce((a, q) => a + q[3], 0);
      D.text(z.g, 'Throwaway', gx, gy - 12, { s: 12, b: true, c: c.ink2 });
      D.text(z.g, 'Evolve', gx + gw, gy - 12, { a: 'right', s: 12, b: true, c: c.ink2 });
      MLZ.rr(z.g, gx, gy, gw / 2, 22, 8, { fill: FDZ.tint(z, 'orange', 0.22), stroke: c.line, w: 1 });
      MLZ.rr(z.g, gx + gw / 2, gy, gw / 2, 22, 8, { fill: FDZ.tint(z, 'green', 0.22), stroke: c.line, w: 1 });
      [0, 5, 10].forEach(v => D.text(z.g, String(v), gx + v / 10 * gw, gy + 38, { a: 'center', s: 11, c: c.ink2 }));
      const nx = gx + run / 10 * gw;
      D.line(z.g, gx + gw / 2, gy - 4, gx + gw / 2, gy + 26, c.red, 2, [4, 3]);
      z.g.save(); z.g.fillStyle = c.ink; z.g.beginPath(); z.g.moveTo(nx, gy + 24); z.g.lineTo(nx - 7, gy + 36); z.g.lineTo(nx + 7, gy + 36); z.g.closePath(); z.g.fill(); z.g.restore();
      D.text(z.g, 'score ' + run, Math.max(gx + 30, Math.min(gx + gw - 30, nx)), gy + 54, { a: 'center', s: 12.5, b: true, c: c.ink });
      if (f.ph >= 2) {
        const body = f.keep ? 'Repository, tests on the golden path, config files, feature flags, a README.' : 'One folder, hard coded is fine, a big DEMO label, a date to delete it.';
        FDZ.node(z, gx, 150, gw, 92, f.keep ? 'Build it to grow' : 'Build it to throw away', body, { on: true, col: f.keep ? 'green' : 'orange' });
        FDZ.banner(z, f.keep ? 'Evolutionary prototype (' + f.s + ' points)' : 'Throwaway prototype (' + f.s + ' points)', f.keep);
      }
    }
  });
})();

/* =====================================================================================================
   3.2  Run the demo: play four beats, a failure strikes, and the fallback you chose decides the score
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const BEATS = [['b1', 'Pain'], ['b2', 'Before'], ['b3', 'After'], ['b4', 'Value and ask']];
  const FAIL = {
    none: ['Nothing goes wrong', ''],
    wifi: ['The Wi-Fi drops', 'The room\u2019s Wi-Fi drops and the page cannot reach the server.'],
    timeout: ['The model times out', 'The model call hangs for 30 seconds while everyone watches.'],
    wrong: ['The model gives a wrong answer', 'The answer names the wrong claim, and the claims lead notices.']
  };
  const FALL = {
    offline: 'Switch to offline mode with cached answers',
    video: 'Play the backup recording of this beat',
    honest: 'Say what happened, show a known good example, note it as a finding',
    retry: 'Keep retrying live until it works',
    ignore: 'Carry on as if nothing happened'
  };
  // points for each failure and fallback, with the reason
  const SCORE = {
    wifi: { offline: [2, 'Offline mode was built for exactly this. The room barely notices.'], video: [1, 'The recording works, but the customer\u2019s own data is no longer live.'], honest: [1, 'Honest, but there is nothing to show until the network is back.'], retry: [0, 'Minutes of a spinning wheel. Attention leaves the room.'], ignore: [0, 'You cannot ignore a blank screen.'] },
    timeout: { offline: [2, 'The cached answer appears at once, and you say it is cached.'], video: [1, 'It works, but it feels canned.'], honest: [2, 'You name the timeout, show a cached result and log it for the latency work.'], retry: [0, 'A second 30 second wait makes it worse.'], ignore: [0, 'Talking over a frozen screen costs trust.'] },
    wrong: { offline: [1, 'A cached right answer hides the problem instead of explaining it.'], video: [0, 'Switching to a perfect video right after a mistake looks like hiding it.'], honest: [2, 'You say it is wrong, explain why, and turn it into an eval case. Trust goes up.'], retry: [0, 'Asking again until it is right teaches the room that it is random.'], ignore: [-2, 'The lead saw the mistake. Ignoring it is the fastest way to lose trust.'] }
  };
  CW.trace('fddemorun', {
    title: 'Run the demo: four beats and one failure',
    sub: 'Write your four beats, pick a failure and the beat where it strikes, and choose your fallback. Each Step plays one beat. When the failure hits, your fallback runs and the score shows what it did to trust.',
    ask: 'Halfway through your demo to the claims director, the model hangs. Everyone is looking at the spinning wheel. What do you do in the next ten seconds?',
    rule: 'PAIN \u2192 BEFORE \u2192 AFTER \u2192 VALUE AND ASK. EVERY FAILURE HAS A FALLBACK READY',
    take: f => { const l = f[f.length - 1]; return l.fail === 'none' ? 'A clean run is the reward for a rehearsed story. Still bring the fallbacks, because the room never warns you.' : `Your fallback scored ${l.fb[0]} of 2: ${l.fb[1]} Decide the fallback for every failure before the meeting, not during it.`; },
    W: 660, H: 400,
    params: [
      { k: 'b1', label: 'Beat 1, the pain', type: 'text', v: 'Old claims sit 9 days before anyone reads them' },
      { k: 'b2', label: 'Beat 2, before', type: 'text', v: 'Handlers sort a spreadsheet by hand every morning' },
      { k: 'b3', label: 'Beat 3, after', type: 'text', v: 'The tool lists the oldest claims with a one line summary' },
      { k: 'b4', label: 'Beat 4, value and ask', type: 'text', v: 'Saves an hour a day. Can we pilot with your motor team?' },
      { k: 'fail', label: 'Failure', type: 'select', v: 'timeout', opts: Object.entries(FAIL).map(([k, t]) => [k, t[0]]) },
      { k: 'when', label: 'Beat where it strikes', min: 2, max: 4, v: 3 },
      { k: 'fb', label: 'Your fallback', type: 'select', v: 'honest', opts: Object.entries(FALL) }
    ],
    tips: [
      { t: 'Play the default: the model times out in beat 3 and you answer honestly with a cached result.', play: true },
      { t: 'Make the model give a wrong answer and ignore it. Watch the score drop below zero for that beat.', set: { fail: 'wrong', fb: 'ignore' }, play: true },
      { t: 'Drop the Wi-Fi and switch to offline mode. This is what offline mode is for.', set: { fail: 'wifi', fb: 'offline', when: 2 }, play: true }
    ],
    code: {
      python: `FALLBACKS = {"wifi": "offline", "timeout": "cached", "wrong": "honest"}

def run_demo(beats, failure, at_beat):
    score = 0
@beat   for i, beat in enumerate(beats, start=1):
@say        say(beat)
@hit        if i == at_beat and failure:
@fb             score += fallback(FALLBACKS[failure])
        else:
@ok             score += 2
@end    return score`,
      typescript: `const FALLBACKS: Record<string, string> = { wifi: "offline", timeout: "cached", wrong: "honest" };

function runDemo(beats: string[], failure: string, atBeat: number): number {
  let score = 0;
@beat   beats.forEach((beat, idx) => {
@say     say(beat);
@hit     if (idx + 1 === atBeat && failure) {
@fb       score += fallback(FALLBACKS[failure]);
    } else {
@ok       score += 2;
    }
  });
@end   return score;
}`
    },
    frames(p) {
      BEATS.forEach(([k, n]) => { if (!FDZ.words(p[k]).length) throw new Error(`Write a few words for the ${n.toLowerCase()} beat.`); });
      const fb = p.fail === 'none' ? [2, ''] : SCORE[p.fail][p.fb];
      const fr = [{ ph: 0, n: 0, s: 0, say: 'A demo is a short story in four beats. Each clean beat scores 2 points of trust, out of 8.', calc: 'trust = 0' }];
      let s = 0;
      BEATS.forEach(([k, n], i) => {
        const hit = p.fail !== 'none' && i + 1 === p.when;
        if (!hit) {
          s += 2;
          fr.push({ ph: 1, n: i + 1, s, say: `Beat ${i + 1}, ${n.toLowerCase()}: \u201c${FDZ.esc(p[k])}\u201d. It lands.`, calc: `beat ${i + 1} lands: +2 = ${s}`, line: ['beat', 'say', 'ok'] });
        } else {
          fr.push({ ph: 1, n: i + 1, s, hit: true, say: `Beat ${i + 1}, ${n.toLowerCase()}: \u201c${FDZ.esc(p[k])}\u201d. <b>${FAIL[p.fail][1]}</b>`, calc: `beat ${i + 1}: ${p.fail}!`, line: ['beat', 'say', 'hit'] });
          s += fb[0];
          fr.push({ ph: 2, n: i + 1, s, hit: true, done: true, say: `Your fallback: <b>${FALL[p.fb]}</b>. ${fb[1]}`, calc: `fallback ${p.fb}: ${fb[0] >= 0 ? '+' : ''}${fb[0]} = ${s}`, line: 'fb' });
        }
      });
      fr.push({ ph: 3, n: 4, s, say: `Final trust score <b>${s} of 8</b>. ${s >= 7 ? 'The room trusts what it saw, and the ask lands.' : s >= 5 ? 'The ask still lands, but expect harder questions.' : 'Expect the ask to be put off. Fix the fallback before the next demo.'}`, calc: `trust = ${s} / 8`, line: 'end' });
      fr.forEach(f => { f.fail = p.fail; f.fb = fb; f.at = p.when; f.final = s; });
      return fr;
    },
    paint(z, f) {
      const c = z.col, p = z.p;
      const w = (z.W - 32 - 3 * 10) / 4;
      BEATS.forEach(([k, n], i) => {
        const x = 16 + i * (w + 10);
        if (f.n < i + 1) { FDZ.node(z, x, 14, w, 96, (i + 1) + '. ' + n, 'waiting', { dim: true, dash: [5, 4] }); return; }
        const hitHere = f.fail !== 'none' && f.at === i + 1;
        FDZ.node(z, x, 14, w, 96, (i + 1) + '. ' + n, p[k], { on: f.n === i + 1 && f.ph < 3, col: hitHere ? 'red' : 'green', tag: hitHere ? (f.fb[0] >= 0 ? '+' : '') + (f.ph >= 2 || f.n > i + 1 ? f.fb[0] : '?') : '+2' });
      });
      // the projector screen in the middle
      const sx = 16, sy = 126, sw = 400, sh = 150;
      const cur = f.n ? f.n : 0;
      const failing = f.hit && f.ph === 1, recovered = f.hit && f.ph === 2;
      MLZ.rr(z.g, sx, sy, sw, sh, 10, { fill: failing ? FDZ.tint(z, 'red', 0.2) : c.surf, stroke: failing ? FDZ.col(z, 'red') : c.line, w: failing ? 2.4 : 1.2 });
      D.text(z.g, 'The projector', sx + 10, sy + 18, { s: 12, b: true, c: c.ink2 });
      let msg = f.ph === 0 ? 'Title slide: the claims backlog' : f.ph === 3 ? 'Thank you. Next step: a pilot?' : 'Beat ' + cur + ' on the customer\u2019s data';
      if (failing) msg = { wifi: 'No connection to the server', timeout: 'Waiting for the model ...', wrong: 'Oldest claim: claim 3 (wrong, it is closed)' }[f.fail];
      if (recovered) msg = { offline: 'Offline mode: cached answers', video: 'Backup recording playing', honest: 'Known good example, finding logged', retry: 'Retrying ...', ignore: 'Next slide, quickly' }[p.fb];
      D.text(z.g, msg, sx + sw / 2, sy + sh / 2 + 10, { a: 'center', s: MLZ.fit(z.g, msg, sw - 30, 16, { b: true }), b: true, c: failing ? FDZ.col(z, 'red') : c.ink });
      // trust meter
      const mx = 432, mw = z.W - mx - 16;
      FDZ.node(z, mx, sy, mw, sh, 'Trust in the room', '', { col: f.s >= 6 ? 'green' : f.s >= 3 ? 'orange' : 'red', on: f.ph === 3 });
      D.text(z.g, Math.max(f.s, -9) + ' / 8', mx + mw / 2, sy + 76, { a: 'center', s: 30, b: true, c: c.ink });
      MLZ.rr(z.g, mx + 14, sy + 100, mw - 28, 14, 5, { fill: c.bg, stroke: c.line, w: 1 });
      if (f.s > 0) MLZ.rr(z.g, mx + 14, sy + 100, Math.max(6, (mw - 28) * f.s / 8), 14, 5, { fill: FDZ.col(z, f.s >= 6 ? 'green' : f.s >= 3 ? 'orange' : 'red') });
      if (f.fail !== 'none' && f.ph >= 2 || (f.ph === 3 && f.fail !== 'none')) {
        FDZ.node(z, 16, 290, z.W - 32, 60, 'Fallback: ' + FALL[p.fb], f.fb[1], { on: true, col: f.fb[0] >= 2 ? 'green' : f.fb[0] >= 1 ? 'orange' : 'red' });
      }
      if (f.ph === 3) FDZ.banner(z, 'Trust ' + f.s + ' of 8' + (f.s >= 7 ? ': the ask lands' : f.s >= 5 ? ': harder questions ahead' : ': the ask gets put off'), f.s >= 7 ? true : f.s < 5 ? false : undefined);
    }
  });
})();

/* =====================================================================================================
   3.2  Preflight: run your own checklist against a simulated demo laptop, one check per Step
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const CHECKS = [
    ['seed', 'Demo data seeded and reset', l => l.seed, 'Run reset_demo.py so the data starts in the known good state.'],
    ['cache', 'Offline answers cached', l => l.cache, 'Run the warm up script once on a good network to fill the cache.'],
    ['screen', 'Page fits the projector', l => l.screen >= 1280, 'Set the browser zoom to 80 percent and test at 1024 by 768.'],
    ['video', 'Backup recording on the laptop', l => l.video, 'Copy the recording to the desktop, not a cloud folder.'],
    ['notif', 'Chat and mail notifications off', l => !l.notif, 'Turn on do not disturb, close chat and mail.'],
    ['model', 'Model or stub answers in time', l => l.model, 'Rotate the expired key, or switch to the stub with the offline switch.'],
    ['perm', 'Customer agreed which data is shown', l => l.perm, 'Email the sponsor the list of screens and data, and get a yes.']
  ];
  const LAPTOPS = {
    fresh: ['Your laptop, the night before', { seed: true, cache: true, screen: 1920, video: true, notif: false, model: true, perm: true }],
    hotel: ['Your laptop, at the hotel on the morning', { seed: true, cache: false, screen: 1920, video: false, notif: true, model: true, perm: true }],
    borrowed: ['The customer\u2019s meeting room PC', { seed: false, cache: false, screen: 1024, video: false, notif: false, model: false, perm: true }]
  };
  CW.trace('fddemopreflight', {
    title: 'Demo preflight: check the laptop before the room fills',
    sub: 'Pick a laptop and tick the checks on your list. Each Step runs one check on the simulated laptop and shows pass or the fix. The last Step shows what you skipped that would have failed.',
    ask: 'The demo starts in 20 minutes on a meeting room PC you have never seen. Which five things do you check first?',
    rule: 'RUN EVERY CHECK ON THE MACHINE YOU WILL PRESENT FROM, ON THE DAY',
    take: f => { const l = f[f.length - 1]; return l.missed.length ? `You skipped ${l.missed.length} check${l.missed.length > 1 ? 's' : ''} this laptop would have failed. A preflight list is only as good as the checks on it.` : 'Every risk on this laptop was on your list. Run the same list on the day, on the machine you present from.'; },
    W: 660, H: 400,
    params: [
      { k: 'lap', label: 'Laptop', type: 'select', v: 'hotel', opts: Object.entries(LAPTOPS).map(([k, t]) => [k, t[0]]) }
    ].concat(CHECKS.map(([k, n], i) => ({ k: 'c_' + k, label: 'Check: ' + n, type: 'check', v: i !== 4 }))),
    tips: [
      { t: 'Play the hotel morning. Notifications are on, and that check is not on your list.', play: true },
      { t: 'Pick the meeting room PC with every check ticked. Count the fixes.', set: { lap: 'borrowed', c_seed: true, c_cache: true, c_screen: true, c_video: true, c_notif: true, c_model: true, c_perm: true }, play: true },
      { t: 'Untick everything except the seed check on the meeting room PC. See what you would walk into.', set: { lap: 'borrowed', c_seed: true, c_cache: false, c_screen: false, c_video: false, c_notif: false, c_model: false, c_perm: false }, play: true }
    ],
    code: {
      python: `def preflight(laptop, checklist):
    fixes = []
@loop   for name, test, fix in checklist:
@run        ok = test(laptop)
@pass       if ok:
@p2             print("PASS", name)
        else:
@fix            print("FIX ", name, "->", fix)
@f2             fixes.append(name)
@end    return fixes`,
      typescript: `function preflight(laptop: Laptop, checklist: Check[]): string[] {
  const fixes: string[] = [];
@loop   for (const { name, test, fix } of checklist) {
@run     const ok = test(laptop);
@pass     if (ok) {
@p2       console.log("PASS", name);
    } else {
@fix       console.log("FIX ", name, "->", fix);
@f2       fixes.push(name);
    }
  }
@end   return fixes;
}`
    },
    frames(p) {
      const lap = LAPTOPS[p.lap][1];
      const list = CHECKS.filter(([k]) => p['c_' + k]);
      if (!list.length) throw new Error('Tick at least one check for your list.');
      const fr = [{ ph: 0, k: -1, say: `Laptop: <b>${LAPTOPS[p.lap][0]}</b>. Your list has ${list.length} check${list.length > 1 ? 's' : ''}.`, calc: `checks = ${list.length}` }];
      let fixes = 0;
      list.forEach(([k, n, t, fix]) => {
        const ok = t(lap);
        if (!ok) fixes++;
        fr.push({ ph: 1, k, say: ok ? `${n}: <b>pass</b>.` : `${n}: <b>fix</b>. ${fix}`, calc: `${k}: ${ok ? 'pass' : 'fix'}`, line: ok ? ['run', 'pass', 'p2'] : ['run', 'fix', 'f2'] });
      });
      const missed = CHECKS.filter(([k, , t]) => !p['c_' + k] && !t(lap));
      fr.push({ ph: 2, k: null, say: missed.length ? `Fixed before the room filled: ${fixes}. Not on your list but broken on this laptop: <b>${FDZ.esc(missed.map(m => m[1]).join(', '))}</b>.` : `Fixed before the room filled: ${fixes}. Nothing broken was missing from your list.`, calc: `fixes = ${fixes}, missed = ${missed.length}`, line: 'end' });
      fr.forEach(f => { f.list = list; f.lap = lap; f.missed = missed; f.fixes = fixes; });
      return fr;
    },
    paint(z, f, fr, at) {
      const c = z.col, p = z.p;
      const RH = 38, x0 = 16, w0 = 390;
      const done = new Set();
      fr.slice(0, at + 1).forEach(x => { if (x.k && x.k !== -1) done.add(x.k); });
      CHECKS.forEach(([k, n, t, fix], i) => {
        const y = 12 + i * RH, on = p['c_' + k];
        const ran = done.has(k), ok = t(f.lap);
        const miss = f.ph === 2 && !on && !ok;
        MLZ.rr(z.g, x0, y, w0, RH - 6, 7, { fill: ran ? FDZ.tint(z, ok ? 'green' : 'orange', 0.28) : miss ? FDZ.tint(z, 'red', 0.22) : c.surf, stroke: f.k === k ? FDZ.col(z, ok ? 'green' : 'orange') : miss ? FDZ.col(z, 'red') : c.line, w: f.k === k || miss ? 2.2 : 1, dash: on ? undefined : [4, 3] });
        D.text(z.g, n, x0 + 10, y + 21, { s: MLZ.fit(z.g, n, w0 - 110, 12.5, { b: on }), b: on, c: on ? c.ink : c.ink2 });
        const tag = ran ? (ok ? 'pass' : 'fix') : miss ? 'missed' : on ? 'to run' : 'not on list';
        const tc = ran ? (ok ? 'green' : 'orange') : miss ? 'red' : 'ink2';
        const tw = MLZ.tw(z.g, tag, { s: 10.5, b: true }) + 16;
        FDZ.pill(z, x0 + w0 - tw - 8, y + 6, tag, tc, { s: 10.5 });
      });
      const L = f.lap, lx = 424, lw = z.W - lx - 16;
      FDZ.node(z, lx, 12, lw, 150, LAPTOPS[p.lap][0], '', { col: 'accent', on: f.ph === 0 });
      const facts = [['seed', 'demo data: ' + (L.seed ? 'seeded' : 'empty')], ['cache', 'offline cache: ' + (L.cache ? 'warm' : 'cold')], ['screen', 'screen: ' + L.screen + ' wide'], ['video', 'backup video: ' + (L.video ? 'on desktop' : 'none')], ['notif', 'notifications: ' + (L.notif ? 'on' : 'off')], ['model', 'model: ' + (L.model ? 'answers' : 'key expired')]];
      facts.forEach(([k, t], i) => D.text(z.g, t, lx + 10, 50 + i * 18, { s: 11.5, b: f.k === k, c: f.k === k ? c.ink : c.ink2 }));
      if (f.ph === 2) {
        FDZ.node(z, lx, 176, lw, 100, 'Result', `${f.fixes} fixed, ${f.missed.length} missed. ${f.missed.length ? 'Add the missed checks to your list.' : 'Your list covered this laptop.'}`, { on: true, col: f.missed.length ? 'red' : 'green' });
        FDZ.banner(z, f.missed.length ? f.missed.length + ' broken item' + (f.missed.length > 1 ? 's' : '') + ' not on your list' : 'Ready to present', !f.missed.length);
      }
    }
  });
})();

/* =====================================================================================================
   3.3  The latency budget: stack each hop of one request, then compare the slow day (p95) with the target
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const PRE = {
    chat: ['Staff assistant with retrieval', 'gateway 30, sign in check 40, retrieval 250, model first token 700, model rest of answer 2200, output guard 120', 4000, true],
    assist: ['Call centre agent assist', 'speech to text 300, retrieval 200, CRM lookup 400, model first token 500, model rest of answer 900', 2000, true],
    batch: ['Overnight claim summaries', 'load record 50, model full answer 3000, write back 100', 10000, false]
  };
  function parse(txt) {
    const parts = String(txt).split(',').map(x => x.trim()).filter(Boolean);
    if (parts.length < 2) throw new Error('Type at least two hops, for example: retrieval 200, model 900');
    if (parts.length > 7) throw new Error('Keep it to seven hops or fewer, so each one fits on the picture.');
    return parts.map(x => {
      const m = /^(.*\S)\s+(\d+(?:\.\d+)?)\s*(ms)?$/i.exec(x);
      if (!m) throw new Error(`Each hop needs a name and a number of milliseconds, like "retrieval 200". This one has no number: ${x}`);
      const ms = +m[2];
      if (ms <= 0 || ms > 60000) throw new Error('Each hop must take between 1 and 60000 milliseconds.');
      return { name: m[1], ms };
    });
  }
  function advice(name) {
    const n = name.toLowerCase();
    if (/model|llm|answer|token/.test(n)) return 'Use a smaller model on the hot path, shorten the prompt, or cap the answer length.';
    if (/retriev|search|index/.test(n)) return 'Cache frequent searches, fetch fewer chunks, or run it in parallel with other lookups.';
    if (/crm|lookup|api|record|system/.test(n)) return 'Call it in parallel with retrieval, or cache the record for the length of the call.';
    if (/speech|audio|voice/.test(n)) return 'Stream the audio in small pieces so text arrives while the person is still speaking.';
    if (/guard|check|filter/.test(n)) return 'Run the check on chunks as they stream, or use a smaller, faster classifier.';
    return 'Ask whether this hop must run before the user sees anything, or can move off the hot path.';
  }
  CW.trace('fdsyslatency', {
    title: 'The latency budget: where do the milliseconds go?',
    sub: 'Type the hops one request passes through, with a typical time for each. Each Step stacks one hop. Then the trace adds a slow day, compares it with your target, shows what streaming changes and names the hop to cut first.',
    ask: 'Call centre staff say the assistant feels slow. Each part looks fine on its own. Where do you start cutting?',
    rule: 'ADD EVERY HOP \u2192 CHECK THE SLOW DAY (p95) \u2192 CUT THE BIGGEST HOP FIRST',
    take: f => { const l = f[f.length - 1]; return l.ok ? `The slow day fits the target with ${Math.round(l.slo - l.p95)} ms to spare. Keep the budget written down, so the next feature has to fit inside it.` : `The slow day is ${Math.round(l.p95 - l.slo)} ms over the target. Cut the biggest hop first: ${l.big.name}.`; },
    W: 660, H: 400,
    params: [
      { k: 'pick', label: 'Example', type: 'select', v: 'chat', opts: Object.entries(PRE).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own hops']]) },
      { k: 'hops', label: 'Hops, as name and milliseconds, separated by commas', type: 'text', v: PRE.chat[1] },
      { k: 'slo', label: 'Target for the full answer on a slow day (ms)', min: 500, max: 12000, step: 100, v: 4000 },
      { k: 'tail', label: 'Slow day factor (p95 is about this times the typical time)', min: 1, max: 3, step: 0.1, v: 1.8 },
      { k: 'stream', label: 'Stream the answer as it is written', type: 'check', v: true }
    ],
    change(z, k) {
      if (k === 'pick' && PRE[z.p.pick]) { const t = PRE[z.p.pick]; z.set({ hops: t[1], slo: t[2], stream: t[3] }); }
      else if (k !== 'pick' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the staff assistant. The model writing the rest of the answer is the biggest hop by far.', set: { pick: 'chat', hops: PRE.chat[1], slo: 4000, tail: 1.8, stream: true }, play: true },
      { t: 'Try the call centre assist with a 2 second target. A person is waiting on the phone line.', set: { pick: 'assist', hops: PRE.assist[1], slo: 2000, tail: 1.8, stream: true }, play: true },
      { t: 'Try the overnight batch. Nobody watches it, so a 10 second target is fine and streaming does not matter.', set: { pick: 'batch', hops: PRE.batch[1], slo: 10000, tail: 1.5, stream: false }, play: true }
    ],
    code: {
      python: `def budget(hops, tail, target, stream):
@t0     total = 0
@add    for name, ms in hops:
@add2       total += ms
@p95    slow_day = total * tail
@slo    fits = slow_day <= target
@ttft   first_words = time_until("first token", hops) if stream else total
@cut    biggest = max(hops, key=lambda h: h[1])
    return fits, first_words, biggest`,
      typescript: `function budget(hops: [string, number][], tail: number, target: number, stream: boolean) {
@t0   let total = 0;
@add   for (const [name, ms] of hops) {
@add2     total += ms;
  }
@p95   const slowDay = total * tail;
@slo   const fits = slowDay <= target;
@ttft   const firstWords = stream ? timeUntil("first token", hops) : total;
@cut   const biggest = hops.reduce((a, b) => (b[1] > a[1] ? b : a));
  return { fits, firstWords, biggest };
}`
    },
    frames(p) {
      const hops = parse(p.hops);
      let t = 0;
      hops.forEach(h => { h.start = t; t += h.ms; h.end = t; });
      const total = t, p95 = Math.round(total * p.tail), ok = p95 <= p.slo;
      const fi = hops.findIndex(h => /first/i.test(h.name));
      const first = p.stream && fi >= 0 ? hops[fi].end : total;
      const big = hops.reduce((a, b) => (b.ms > a.ms ? b : a));
      const base = { hops, total, p95, ok, first, big, slo: p.slo, fi };
      const fr = [{ ph: 0, n: 0, say: `One request passes through <b>${hops.length} hops</b> in a row. Each Step adds one and keeps a running total.`, calc: 'total = 0 ms', line: 't0' }];
      hops.forEach((h, i) => fr.push({ ph: 1, n: i + 1, say: `Hop ${i + 1}: <b>${FDZ.esc(h.name)}</b> takes about ${h.ms} ms. The request has now used ${h.end} ms.`, calc: `${h.start} + ${h.ms} = ${h.end} ms`, line: ['add', 'add2'] }));
      fr.push({ ph: 2, n: hops.length, say: `That is a typical day. On a slow day (the p95, the time 95 in 100 requests beat) each hop takes about ${p.tail} times longer. Adding the slow times gives a safe upper bound of <b>${p95} ms</b>.`, calc: `p95 \u2248 ${total} \u00d7 ${p.tail} = ${p95} ms`, line: 'p95' });
      fr.push({ ph: 3, n: hops.length, say: ok ? `The target is ${p.slo} ms. Even the slow day fits.` : `The target is ${p.slo} ms. The slow day is <b>${p95 - p.slo} ms over</b>. Users will feel it.`, calc: `${p95} ${ok ? '\u2264' : '>'} ${p.slo} \u2192 ${ok ? 'fits' : 'over'}`, line: 'slo' });
      if (p.stream) fr.push({ ph: 4, n: hops.length, say: fi >= 0 ? `Streaming sends words as the model writes them. The user sees the first words after <b>${first} ms</b> instead of waiting ${total} ms for the whole answer. That first wait is called time to first token.` : 'Streaming is on, but no hop is named first token, so the trace cannot tell when the first words appear. Name the model hop that produces the first words, for example model first token 600.', calc: fi >= 0 ? `first words at ${first} ms` : 'first words: no hop named first token', line: 'ttft' });
      fr.push({ ph: 5, n: hops.length, say: `The biggest hop is <b>${FDZ.esc(big.name)}</b> at ${big.ms} ms, ${Math.round(big.ms / total * 100)} percent of the total. ${advice(big.name)}`, calc: `biggest = ${big.name} (${big.ms} ms)`, line: 'cut' });
      return fr.map(f => Object.assign(f, base));
    },
    paint(z, f) {
      const c = z.col, hops = f.hops, n = hops.length;
      const LX = 14, LW = 150, BX = 176, BW = z.W - BX - 20, RH = 30, TOP = 30;
      const max = Math.max(f.p95, f.slo) * 1.08, X = v => BX + v / max * BW;
      D.text(z.g, 'Milliseconds, from the moment the user presses send', BX, 18, { s: 11.5, b: true, c: c.ink2 });
      hops.forEach((h, i) => {
        const y = TOP + i * RH, on = f.ph === 1 && f.n === i + 1, shown = i < f.n;
        D.text(z.g, h.name, LX + LW - 4, y + 18, { a: 'right', s: MLZ.fit(z.g, h.name, LW - 8, 12, { b: on }), b: on, c: shown ? c.ink : c.ink2 });
        if (!shown) { MLZ.rr(z.g, BX, y + 6, BW, 16, 5, { fill: 'transparent', stroke: c.line, w: 1, dash: [4, 4] }); return; }
        if (f.ph >= 2) MLZ.rr(z.g, X(h.start * f.p95 / f.total), y + 6, Math.max(4, X(h.ms * f.p95 / f.total) - BX), 16, 5, { fill: FDZ.tint(z, 'orange', 0.22), stroke: FDZ.col(z, 'orange'), w: 1, dash: [3, 3] });
        const isBig = f.ph >= 5 && h === f.big, isFirst = f.ph >= 4 && i === f.fi;
        MLZ.rr(z.g, X(h.start), y + 6, Math.max(4, X(h.ms) - BX), 16, 5, { fill: isBig ? FDZ.col(z, 'red') : isFirst ? FDZ.col(z, 'green') : FDZ.col(z, on ? 'accent' : 'cv') });
        const lab = h.ms + ' ms', lw = MLZ.tw(z.g, lab, { s: 10.5, b: true });
        const lx = X(h.end) + 6 + lw < BX + BW ? X(h.end) + 6 : X(h.start) - lw - 6;
        D.text(z.g, lab, Math.max(BX + 2, lx), y + 18, { s: 10.5, b: true, c: c.ink });
      });
      const ay = TOP + n * RH + 8;
      D.line(z.g, BX, ay, BX + BW, ay, c.ink2, 1.2);
      const stepv = max > 8000 ? 2000 : max > 3000 ? 1000 : 500;
      for (let v = 0; v <= max; v += stepv) { D.line(z.g, X(v), ay, X(v), ay + 4, c.ink2, 1); D.text(z.g, String(v), X(v), ay + 16, { a: 'center', s: 10, c: c.ink2 }); }
      if (f.ph >= 3) {
        D.line(z.g, X(f.slo), TOP - 2, X(f.slo), ay, c.red, 2, [5, 4]);
        const tl = 'target ' + f.slo;
        const tw = MLZ.tw(z.g, tl, { s: 10.5, b: true });
        D.text(z.g, tl, Math.min(X(f.slo) + 4, BX + BW - tw), TOP - 4, { s: 10.5, b: true, c: c.red });
      }
      if (f.ph >= 4 && f.fi >= 0) {
        D.line(z.g, X(f.first), TOP, X(f.first), ay, FDZ.col(z, 'green'), 2, [2, 3]);
      }
      const sy = ay + 26, sh = Math.min(84, z.H - 48 - sy);
      if (f.ph >= 2) {
        const bw = (z.W - 28 - 24) / 3;
        FDZ.node(z, 14, sy, bw, sh, 'Typical day', f.total + ' ms in total', { col: 'accent', on: f.ph === 2 });
        FDZ.node(z, 14 + bw + 12, sy, bw, sh, 'Slow day (p95)', f.p95 + ' ms, target ' + f.slo, { col: f.ph >= 3 ? (f.ok ? 'green' : 'red') : 'orange', on: f.ph === 3 });
        if (f.ph >= 4) FDZ.node(z, 14 + 2 * (bw + 12), sy, bw, sh, 'First words', f.fi >= 0 ? f.first + ' ms with streaming' : 'name a first token hop', { col: 'green', on: f.ph === 4 });
        else if (f.ph >= 5) FDZ.node(z, 14 + 2 * (bw + 12), sy, bw, sh, 'Cut first', f.big.name, { col: 'red', on: true });
      }
      if (f.ph >= 5) FDZ.banner(z, (f.ok ? 'Fits on a slow day. ' : 'Over on a slow day. ') + 'Cut first: ' + f.big.name, f.ok);
    }
  });
})();

/* =====================================================================================================
   3.3  The queue: requests arrive, workers serve them, the rest wait. One second per Step, Little's law live
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const PRE = {
    calm: ['A calm morning', 6, 0.5, 4, false],
    lunch: ['Lunch rush, arrivals double for 3 seconds', 6, 0.5, 4, true],
    slow: ['A slower model, same staff', 6, 1, 4, false],
    llm: ['LLM answers take 4 s, 20 workers', 4, 4, 20, false]
  };
  const SECS = 8;
  function sim(p) {
    const cap = p.workers / p.svc;
    let q = 0;
    const rows = [];
    for (let t = 1; t <= SECS; t++) {
      const a = p.rate * (p.burst && t >= 3 && t <= 5 ? 2 : 1);
      const served = Math.min(q + a, cap);
      const q0 = q;
      q = q + a - served;
      rows.push({ t, a, served, q0, q });
    }
    return { cap, rows };
  }
  const r1 = v => Math.round(v * 10) / 10;
  CW.trace('fdsysqueue', {
    title: 'The queue: drain or grow?',
    sub: 'Set how many requests arrive each second, how long one request takes and how many workers serve them. Each Step runs one second. The chart shows the waiting line drain or grow, and the notepad checks Little\u2019s law.',
    ask: 'Your assistant is fine all morning, then at lunch everyone asks at once and answers take a minute. Do you need more workers, a queue, or both?',
    rule: 'CAPACITY = WORKERS \u00f7 SECONDS PER REQUEST.  IN FLIGHT L = \u03bb \u00d7 W',
    take: f => { const l = f[f.length - 1]; return l.rho >= 1 ? `Arrivals (${l.p.rate}/s) are at or above capacity (${r1(l.cap)}/s), so the line never drains. Add workers, make each request faster, or shed load. A queue alone only hides the problem.` : l.qEnd > 0 ? `Capacity covers the average but not the burst. A queue absorbs the rush and drains after it, and each person waits about ${r1(l.qEnd / l.cap)} s extra at the end.` : `Capacity (${r1(l.cap)}/s) is above arrivals, so the line stays empty. You need about ${r1(l.p.rate * l.p.svc)} requests in flight, which is Little\u2019s law.`; },
    W: 660, H: 400,
    params: [
      { k: 'pick', label: 'Example', type: 'select', v: 'lunch', opts: Object.entries(PRE).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own numbers']]) },
      { k: 'rate', label: 'Requests arriving per second (\u03bb)', min: 1, max: 20, v: 6 },
      { k: 'svc', label: 'Seconds one request takes (S)', min: 0.1, max: 6, step: 0.1, v: 0.5 },
      { k: 'workers', label: 'Workers serving in parallel', min: 1, max: 24, v: 4 },
      { k: 'burst', label: 'Arrivals double in seconds 3 to 5', type: 'check', v: true }
    ],
    change(z, k) {
      if (k === 'pick' && PRE[z.p.pick]) { const t = PRE[z.p.pick]; z.set({ rate: t[1], svc: t[2], workers: t[3], burst: t[4] }); }
      else if (k !== 'pick' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the lunch rush. The line grows during the burst and drains after it.', set: { pick: 'lunch', rate: 6, svc: 0.5, workers: 4, burst: true }, play: true },
      { t: 'Try the slower model. Same arrivals, each request takes twice as long, and the line never drains.', set: { pick: 'slow', rate: 6, svc: 1, workers: 4, burst: false }, play: true },
      { t: 'Try LLM answers of 4 seconds. Little\u2019s law says 4 per second times 4 seconds needs 16 in flight, so 20 workers keep up.', set: { pick: 'llm', rate: 4, svc: 4, workers: 20, burst: false }, play: true }
    ],
    code: {
      python: `def simulate(rate, service_s, workers, seconds, burst):
@cap    capacity = workers / service_s
@q0     waiting = 0
@loop   for t in range(1, seconds + 1):
@arr        arrive = rate * (2 if t in burst else 1)
@srv        served = min(waiting + arrive, capacity)
@upd        waiting = waiting + arrive - served
@little in_flight = rate * service_s     # Little's law, L = lambda x W`,
      typescript: `function simulate(rate: number, serviceS: number, workers: number, seconds: number, burst: number[]) {
@cap   const capacity = workers / serviceS;
@q0   let waiting = 0;
@loop   for (let t = 1; t <= seconds; t++) {
@arr     const arrive = rate * (burst.includes(t) ? 2 : 1);
@srv     const served = Math.min(waiting + arrive, capacity);
@upd     waiting = waiting + arrive - served;
  }
@little   const inFlight = rate * serviceS; // Little's law, L = lambda x W
}`
    },
    frames(p) {
      if (p.svc <= 0) throw new Error('A request must take some time. Set the seconds per request above 0.');
      const { cap, rows } = sim(p), rho = p.rate / cap, qEnd = rows[rows.length - 1].q, qMax = Math.max(...rows.map(r => r.q));
      const base = { p: { ...p }, cap, rows, rho, qEnd, qMax };
      const fr = [{ ph: 0, n: 0, say: `${p.workers} workers each take ${p.svc} s per request, so together they finish <b>${r1(cap)} requests a second</b>. That is the capacity.`, calc: `capacity = ${p.workers} \u00f7 ${p.svc} = ${r1(cap)}/s`, line: ['cap', 'q0'] }];
      rows.forEach((r, i) => fr.push({ ph: 1, n: i + 1, say: `Second ${r.t}: ${r1(r.a)} arrive${p.burst && r.t >= 3 && r.t <= 5 ? ' (the burst)' : ''}, ${r1(r.served)} are served, <b>${r1(r.q)} wait</b>. ${r.q > r.q0 + 0.05 ? 'The line grows.' : r.q < r.q0 - 0.05 ? 'The line drains.' : r.q < 0.05 ? 'Nobody waits.' : 'The line holds.'}`, calc: `t=${r.t}: ${r1(r.q0)} + ${r1(r.a)} \u2212 ${r1(r.served)} = ${r1(r.q)}`, line: ['loop', 'arr', 'srv', 'upd'] }));
      const L = r1(p.rate * p.svc);
      fr.push({ ph: 2, n: SECS, say: `Little\u2019s law: the number of requests in flight equals the arrival rate times the time each one spends inside. ${p.rate}/s \u00d7 ${p.svc} s = <b>${L}</b> in flight on a normal second, against ${p.workers} workers. ${L <= p.workers ? 'The workers can hold that.' : 'That is more than the workers can hold, so the rest must wait.'}`, calc: `L = ${p.rate} \u00d7 ${p.svc} = ${L} ${L <= p.workers ? '\u2264' : '>'} ${p.workers} workers`, line: 'little' });
      return fr.map(f => Object.assign(f, base));
    },
    paint(z, f) {
      const c = z.col, p = f.p;
      const qb = FDZ.node(z, 14, 14, 150, 60, 'Arriving', f.n ? r1(f.rows[f.n - 1].a) + ' this second' : p.rate + ' per second', { col: 'accent', on: f.ph === 1 });
      const wq = { x: 190, y: 14, w: 210, h: 60 };
      const curQ = f.n ? f.rows[f.n - 1].q : 0;
      MLZ.rr(z.g, wq.x, wq.y, wq.w, wq.h, 10, { fill: c.surf, stroke: curQ > 0.05 ? FDZ.col(z, 'orange') : c.line, w: curQ > 0.05 ? 2.2 : 1.2 });
      D.text(z.g, 'Waiting line: ' + r1(curQ), wq.x + 8, wq.y + 18, { s: 12.5, b: true, c: c.ink });
      const dots = Math.min(28, Math.round(curQ));
      for (let i = 0; i < dots; i++) { z.g.save(); z.g.fillStyle = FDZ.col(z, 'orange'); z.g.beginPath(); z.g.arc(wq.x + 14 + (i % 14) * 14, wq.y + 32 + Math.floor(i / 14) * 14, 5, 0, Math.PI * 2); z.g.fill(); z.g.restore(); }
      if (curQ > 28) D.text(z.g, '+' + Math.round(curQ - 28), wq.x + wq.w - 8, wq.y + 18, { a: 'right', s: 11, b: true, c: c.red });
      FDZ.link(z, qb, wq, '', { col: 'ink2' });
      const wk = { x: 426, y: 14, w: z.W - 440, h: 60 };
      MLZ.rr(z.g, wk.x, wk.y, wk.w, wk.h, 10, { fill: c.surf, stroke: c.line, w: 1.2 });
      D.text(z.g, p.workers + ' workers, ' + r1(f.cap) + '/s', wk.x + 8, wk.y + 18, { s: MLZ.fit(z.g, p.workers + ' workers, ' + r1(f.cap) + '/s', wk.w - 16, 12.5, { b: true }), b: true, c: c.ink });
      const busy = f.n ? f.rows[f.n - 1].served / f.cap : 0;
      const nw = Math.min(p.workers, 24), cw = Math.min(16, (wk.w - 16) / 12 - 3);
      for (let i = 0; i < nw; i++) MLZ.rr(z.g, wk.x + 8 + (i % 12) * (cw + 3), wk.y + 28 + Math.floor(i / 12) * 14, cw, 11, 3, { fill: i < Math.round(busy * nw) ? FDZ.col(z, 'green') : c.bg, stroke: c.line, w: 1 });
      FDZ.link(z, wq, wk, '', { col: 'ink2' });
      // chart of the waiting line
      const CX = 60, CY = 100, CW_ = z.W - 80, CH = 170;
      const ymax = Math.max(4, Math.ceil(f.qMax * 1.15));
      const X = t => CX + (t / SECS) * CW_, Y = v => CY + CH - v / ymax * CH;
      D.line(z.g, CX, CY + CH, CX + CW_, CY + CH, c.ink2, 1.2); D.line(z.g, CX, CY, CX, CY + CH, c.ink2, 1.2);
      D.text(z.g, 'waiting', CX - 6, CY + 4, { a: 'right', s: 10.5, b: true, c: c.ink2 });
      D.text(z.g, String(ymax), CX - 6, CY + 16, { a: 'right', s: 10, c: c.ink2 });
      D.text(z.g, '0', CX - 6, CY + CH + 4, { a: 'right', s: 10, c: c.ink2 });
      for (let t = 0; t <= SECS; t++) D.text(z.g, t + 's', X(t), CY + CH + 16, { a: 'center', s: 10, c: c.ink2 });
      if (p.burst) { MLZ.rr(z.g, X(2), CY, X(5) - X(2), CH, 4, { fill: FDZ.tint(z, 'orange', 0.1) }); D.text(z.g, 'burst', (X(2) + X(5)) / 2, CY + 14, { a: 'center', s: 10.5, b: true, c: FDZ.col(z, 'orange') }); }
      let px = X(0), py = Y(0);
      for (let i = 0; i < f.n; i++) {
        const r = f.rows[i], nx = X(r.t), ny = Y(r.q);
        D.line(z.g, px, py, nx, ny, FDZ.col(z, r.q > r.q0 + 0.05 ? 'red' : 'accent'), 2.6);
        z.g.save(); z.g.fillStyle = FDZ.col(z, 'accent'); z.g.beginPath(); z.g.arc(nx, ny, 3.5, 0, Math.PI * 2); z.g.fill(); z.g.restore();
        px = nx; py = ny;
      }
      if (f.ph >= 2) {
        const L = r1(p.rate * p.svc);
        FDZ.node(z, 14, CY + CH + 26, z.W - 28, 46, `Little\u2019s law: ${p.rate}/s \u00d7 ${p.svc} s = ${L} in flight, ${p.workers} workers`, f.rho >= 1 ? 'Arrivals meet or beat capacity, so waiting grows without end.' : f.qEnd > 0.05 ? 'Enough on average. The burst leaves a line that drains over time.' : 'Enough workers. The line stays empty.', { on: true, col: f.rho >= 1 ? 'red' : f.qEnd > 0.05 ? 'orange' : 'green', s: 11 });
        FDZ.banner(z, f.rho >= 1 ? 'Line grows without end: add capacity or shed load' : f.qEnd > 0.05 ? 'Line drains after the burst' : 'Line stays empty', f.rho < 1);
      }
    }
  });
})();

/* =====================================================================================================
   3.4  The request path: redact, fill the prompt, call the stub model, check the schema, apply the rule, trace
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const POLICY = 'Bereavement fares must be requested before travel. No refunds after travel.';
  const MOOD = {
    good: 'Grounded: answers from the policy',
    invents: 'Invents a rule and promises a refund',
    broken: 'Returns chatty text, not JSON'
  };
  const EMAIL = /[\w.+-]+@[\w-]+\.[\w.]+/g, PHONE = /\+?\d[\d ]{8,}\d/g;
  const STAGES = [
    ['Redact', 'Personal data out before the model'],
    ['Prompt', 'Template refund-v3 from config'],
    ['Model', 'The stub stands in for the provider'],
    ['Schema check', 'Is it the JSON we asked for'],
    ['Policy rule', 'Plain code decides promises'],
    ['Trace', 'One line per call, for audit and evals']
  ];
  CW.trace('fdllmpath', {
    title: 'One request through the customer AI app',
    sub: 'Type a customer message and choose how the stub model behaves. Each Step moves the request one stage along the path and shows exactly what changed: what the model saw, what it said, what the checks did and what was written to the trace.',
    ask: 'An airline chatbot told a grieving customer he could claim a bereavement refund after travel. The policy said the opposite, and a tribunal made the airline pay. Which part of the app should have stopped that answer?',
    rule: 'THE MODEL SUGGESTS. PLAIN CODE CHECKS THE SHAPE AND DECIDES WHAT MAY BE PROMISED',
    take: f => { const l = f[f.length - 1]; return l.out === 'pass' ? 'The answer passed the schema and the policy rule, and the trace line proves which prompt and model produced it.' : l.out === 'blocked' ? 'The model promised what the policy forbids. The rule in plain code caught it and handed the customer to a person. The deployer owns every answer, so the last word is never the model\u2019s.' : 'The model broke the format. The schema check refused it, so the user got a safe fallback and the failure was logged for the eval set.'; },
    W: 660, H: 400,
    params: [
      { k: 'msg', label: 'Customer message', type: 'text', v: 'I am jo.bloggs@example.com, my dad died last week. Can I get a bereavement refund for the flight I already took?' },
      { k: 'mood', label: 'How the stub model behaves', type: 'select', v: 'invents', opts: Object.entries(MOOD) },
      { k: 'travelled', label: 'The flight has already happened', type: 'check', v: true },
      { k: 'redact', label: 'Redact personal data before the model', type: 'check', v: true }
    ],
    tips: [
      { t: 'Play the default. The model invents a rule, like the Air Canada bot, and the policy rule catches it.', set: { mood: 'invents', travelled: true, redact: true }, play: true },
      { t: 'Make the model grounded. The answer passes every check unchanged.', set: { mood: 'good' }, play: true },
      { t: 'Make the model return chatty text and switch redaction off. Watch the schema check and the email reaching the model.', set: { mood: 'broken', redact: false }, play: true }
    ],
    code: {
      python: `def handle(message, travelled):
@red    clean, found = redact(message)
@pr     prompt = PROMPTS["refund-v3"].format(policy=POLICY, message=clean)
@llm    raw = model.complete(prompt)
@sch    data = schema_ok(raw)           # None if not the JSON we asked for
@sch2   if data is None: return fallback("schema_fail")
@pol    if data["promise"] != "none" and travelled:
@pol2       return handoff("blocked_promise")
@tr     trace.write({"prompt": "refund-v3", "model": model.name, "rule": rule})`,
      typescript: `function handle(message: string, travelled: boolean) {
@red   const [clean, found] = redact(message);
@pr   const prompt = PROMPTS["refund-v3"](POLICY, clean);
@llm   const raw = model.complete(prompt);
@sch   const data = schemaOk(raw); // null if not the JSON we asked for
@sch2   if (data === null) return fallback("schema_fail");
@pol   if (data.promise !== "none" && travelled)
@pol2     return handoff("blocked_promise");
@tr   trace.write({ prompt: "refund-v3", model: model.name, rule });
}`
    },
    frames(p) {
      const msg = String(p.msg).trim();
      if (msg.length < 8) throw new Error('Type a customer message of a few words.');
      if (msg.length > 220) throw new Error('Keep the message under 220 characters so it fits on the picture.');
      let clean = msg, n = 0;
      if (p.redact) {
        let e = 0, ph = 0;
        clean = clean.replace(EMAIL, () => { n++; return `[EMAIL_${++e}]`; }).replace(PHONE, () => { n++; return `[PHONE_${++ph}]`; });
      }
      const leaked = !p.redact && (EMAIL.test(msg) || PHONE.test(msg));
      EMAIL.lastIndex = 0; PHONE.lastIndex = 0;
      const raw = p.mood === 'broken' ? 'Sure! You can definitely get a refund, just email us.' :
        JSON.stringify({ intent: 'refund', answer: p.mood === 'invents' ? 'Yes, apply within 90 days after travel for a refund.' : 'Bereavement fares must be requested before travel, so this trip cannot be refunded.', promise: p.mood === 'invents' ? 'refund' : 'none' });
      const okSchema = p.mood !== 'broken';
      const blocked = okSchema && p.mood === 'invents' && p.travelled;
      const out = !okSchema ? 'schema' : blocked ? 'blocked' : 'pass';
      const final = out === 'schema' ? 'Sorry, I could not answer that. A colleague will help you.' : out === 'blocked' ? 'I cannot promise a refund. ' + POLICY + ' A colleague will contact you.' : JSON.parse(raw).answer;
      const traceLine = `{"prompt":"refund-v3","model":"stub","redacted":${n},"rule":"${out === 'schema' ? 'schema_fail' : out === 'blocked' ? 'blocked_promise' : 'pass'}"}`;
      const base = { msg, clean, n, raw, out, final, traceLine, leaked };
      const fr = [];
      fr.push({ ph: 1, say: p.redact ? `Redact: ${n ? `<b>${n}</b> piece${n > 1 ? 's' : ''} of personal data replaced by tokens` : 'no email or phone number found'}. The model never sees them.` : '<b>Redaction is off</b>, so the email goes to the model provider as typed. Many customers forbid that in their contract.', calc: `redacted = ${n}`, line: 'red', pay: ['What the model will see', clean] });
      fr.push({ ph: 2, say: 'Fill the prompt from config file refund-v3, with the policy text and the cleaned message. The prompt is versioned like code, so the trace can name it.', calc: 'prompt = refund-v3', line: 'pr', pay: ['Prompt refund-v3', 'Answer using ONLY this policy: ' + POLICY + ' Reply as JSON with intent, answer, promise. Customer: ' + clean] });
      fr.push({ ph: 3, say: `The stub model answers. ${p.mood === 'invents' ? 'It sounds confident and <b>promises a refund the policy does not allow</b>.' : p.mood === 'broken' ? 'It ignores the format and writes chatty text.' : 'It answers from the policy.'}`, calc: 'raw = model.complete(prompt)', line: 'llm', pay: ['Raw model output', raw] });
      fr.push({ ph: 4, say: okSchema ? 'Schema check: it parses as JSON and has intent, answer and promise. It passes the shape check, which says nothing yet about whether it is right.' : '<b>Schema check fails</b>: it is not JSON. The app does not show it. It sends a safe fallback and hands the customer to a person.', calc: `schema = ${okSchema ? 'ok' : 'fail'}`, line: okSchema ? 'sch' : ['sch', 'sch2'], pay: ['Schema check', okSchema ? 'intent: string, answer: string, promise: one of none, refund, discount. All present.' : 'Not valid JSON. Rejected.'] });
      if (okSchema) fr.push({ ph: 5, say: blocked ? '<b>Policy rule blocks it</b>: the model promised money after travel. Plain code replaces the answer with the real policy and hands off to a person.' : p.mood === 'invents' ? 'The model promised a refund, but the flight has not happened yet, so the rule allows it.' : 'Policy rule: nothing is promised, so the answer goes through.', calc: `rule = ${blocked ? 'blocked_promise' : 'pass'}`, line: blocked ? ['pol', 'pol2'] : 'pol', pay: ['What the customer sees', final] });
      fr.push({ ph: 6, say: 'Trace: one JSON line per call with the prompt version, the model, how much was redacted and what the rule did. This is the evidence for audits, and the source of new eval cases.', calc: 'trace += 1 line', line: 'tr', pay: ['Trace line (JSON lines file)', traceLine] });
      return fr.map(f => Object.assign(f, base));
    },
    paint(z, f) {
      const c = z.col, x = 14, w = 196, h = 46, gap = 8;
      STAGES.forEach((st, i) => {
        const y = 12 + i * (h + gap), k = i + 1, done = f.ph >= k, now = f.ph === k;
        const skipped = k === 5 && f.out === 'schema';
        let col = 'accent';
        if (k === 1 && f.leaked && done) col = 'red';
        if (k === 4 && done) col = f.out === 'schema' ? 'red' : 'green';
        if (k === 5 && done && !skipped) col = f.out === 'blocked' ? 'orange' : 'green';
        const box = FDZ.node(z, x, y, w, h, st[0], skipped && done ? 'Skipped: already refused' : st[1], { on: now, col: done ? col : undefined, dim: !done || skipped, dash: done ? undefined : [4, 4], s: 10.5 });
        if (i < STAGES.length - 1) D.arrow(z.g, x + w / 2, y + h, x + w / 2, y + h + gap, done ? FDZ.col(z, 'ink2') : c.line, 1.5);
        if (now) D.arrow(z.g, box.x + box.w + 2, box.y + h / 2, 232, box.y + h / 2, FDZ.col(z, 'accent'), 2);
      });
      const px = 236, pw = z.W - px - 14;
      FDZ.node(z, px, 12, pw, 72, 'Customer message', f.msg, { s: 10.5 });
      if (f.pay) FDZ.node(z, px, 96, pw, 126, f.pay[0], f.pay[1], { on: true, col: f.ph === 4 && f.out === 'schema' ? 'red' : f.ph === 5 && f.out === 'blocked' ? 'orange' : 'accent', s: 11 });
      if (f.ph >= 6) {
        FDZ.node(z, px, 232, pw, 84, 'What the customer sees', f.final, { col: f.out === 'pass' ? 'green' : 'orange', s: 11 });
        FDZ.banner(z, f.out === 'pass' ? 'Answer passed every check' : f.out === 'blocked' ? 'Promise blocked by the policy rule, handed to a person' : 'Bad format refused, safe fallback sent', f.out === 'pass');
      } else if (f.ph >= 1) {
        const pills = [];
        if (f.ph >= 1) pills.push([`redacted ${f.n}`, f.leaked ? 'red' : 'green']);
        if (f.ph >= 2) pills.push(['prompt refund-v3', 'accent']);
        if (f.ph >= 4) pills.push([f.out === 'schema' ? 'schema fail' : 'schema ok', f.out === 'schema' ? 'red' : 'green']);
        if (f.ph >= 5) pills.push([f.out === 'blocked' ? 'rule blocked' : 'rule pass', f.out === 'blocked' ? 'orange' : 'green']);
        let cx = px;
        pills.forEach(([t, col]) => { cx += FDZ.pill(z, cx, 236, t, col, { s: 11 }) + 8; });
      }
    }
  });
})();

/* =====================================================================================================
   3.4  Which models may we use here? Apply the customer's constraints one by one to a list of options
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  // name, where it runs, cloud, EU region, works with no internet, price level 1 to 3, first token speed 1 fast to 3 slow
  const OPTS = [
    ['Model A via the vendor API', 'vendor', 'none', true, false, 3, 2],
    ['Model A via the AWS model service', 'cloud', 'aws', true, false, 3, 2],
    ['Model B via the Azure model service', 'cloud', 'azure', true, false, 3, 2],
    ['Model C via the Google Cloud model service', 'cloud', 'gcp', true, false, 2, 2],
    ['Small model D via the vendor API', 'vendor', 'none', false, false, 1, 1],
    ['Open weights 70B on the customer\u2019s GPUs', 'onprem', 'none', true, true, 2, 3],
    ['Open weights 8B on the customer\u2019s servers', 'onprem', 'none', true, true, 1, 1]
  ];
  const RES = { any: 'Anywhere', eu: 'Data must stay in the EU' };
  const NET = { ok: 'Internet calls allowed', none: 'No internet from the data zone' };
  const CLOUD = { any: 'Any approved route', aws: 'Only through their AWS contract', azure: 'Only through their Azure contract', gcp: 'Only through their Google Cloud contract' };
  const PRICE = { 3: 'Any price', 2: 'Medium or lower', 1: 'Lowest price only' };
  const SPEED = { 3: 'Any speed', 2: 'Normal or fast', 1: 'Fast first token only' };
  CW.trace('fdllmfilter', {
    title: 'Which models may we use here?',
    sub: 'Set the customer\u2019s constraints. Each Step applies one filter to the list of model options and says why each one drops out. What is left is the shortlist you test on the customer\u2019s own eval set. The options are made up examples, not real products.',
    ask: 'A hospital group wants an assistant. Its data must stay in the EU, it already buys one cloud, and its security team will not let the data zone call the internet. Which models are even on the table?',
    rule: 'FILTER BY THE CUSTOMER\u2019S RULES FIRST, THEN TEST THE SURVIVORS ON THEIR EVALS',
    take: f => { const l = f[f.length - 1]; return l.left.length ? `${l.left.length} option${l.left.length > 1 ? 's' : ''} left. Hard rules only make the shortlist. The choice comes from running each survivor on the customer\u2019s eval set, with its cost and latency, in the model choice chapter.` : 'Nothing is left. Go back to the customer with the trade off in writing: which rule would have to bend, and what each choice costs.'; },
    W: 660, H: 400,
    params: [
      { k: 'res', label: 'Data residency', type: 'select', v: 'eu', opts: Object.entries(RES) },
      { k: 'net', label: 'Network', type: 'select', v: 'ok', opts: Object.entries(NET) },
      { k: 'cloud', label: 'Cloud contract', type: 'select', v: 'azure', opts: Object.entries(CLOUD) },
      { k: 'price', label: 'Budget', type: 'select', v: '3', opts: Object.entries(PRICE) },
      { k: 'speed', label: 'Latency', type: 'select', v: '3', opts: Object.entries(SPEED) }
    ],
    tips: [
      { t: 'Play the default: EU data, internet allowed, already on Azure.', set: { res: 'eu', net: 'ok', cloud: 'azure', price: '3', speed: '3' }, play: true },
      { t: 'Make it an air gapped site with no internet. Only models on the customer\u2019s own hardware survive.', set: { res: 'eu', net: 'none', cloud: 'any', price: '3', speed: '3' }, play: true },
      { t: 'Ask for the lowest price and a fast first token, data in the EU. Watch the list empty, then decide which rule to discuss.', set: { res: 'eu', net: 'ok', cloud: 'aws', price: '1', speed: '1' }, play: true }
    ],
    code: {
      python: `def shortlist(options, need):
@res    keep = [o for o in options if need.anywhere or o.eu_region]
@net    keep = [o for o in keep if need.internet or o.runs_offline]
@cld    keep = [o for o in keep if need.cloud in ("any", o.cloud) or o.where == "onprem"]
@pri    keep = [o for o in keep if o.price <= need.max_price]
@spd    keep = [o for o in keep if o.speed <= need.max_speed]
@ret    return keep   # then run the eval set on each survivor`,
      typescript: `function shortlist(options: Opt[], need: Need): Opt[] {
@res   let keep = options.filter((o) => need.anywhere || o.euRegion);
@net   keep = keep.filter((o) => need.internet || o.runsOffline);
@cld   keep = keep.filter((o) => need.cloud === "any" || o.cloud === need.cloud || o.where === "onprem");
@pri   keep = keep.filter((o) => o.price <= need.maxPrice);
@spd   keep = keep.filter((o) => o.speed <= need.maxSpeed);
@ret   return keep; // then run the eval set on each survivor
}`
    },
    frames(p) {
      const tests = [
        ['res', RES[p.res], o => p.res === 'any' || o[3], 'no EU region'],
        ['net', NET[p.net], o => p.net === 'ok' || o[4], 'needs the internet'],
        ['cld', CLOUD[p.cloud], o => p.cloud === 'any' || o[2] === p.cloud || o[1] === 'onprem', 'not on that cloud'],
        ['pri', PRICE[p.price], o => o[5] <= +p.price, 'over budget'],
        ['spd', SPEED[p.speed], o => o[6] <= +p.speed, 'first token too slow']
      ];
      const why = {};
      let left = OPTS.map((_, i) => i);
      const fr = [{ ph: 0, k: 0, why: {}, left: left.slice(), say: `<b>${OPTS.length} options</b> to start with: vendor APIs, the big clouds\u2019 model services and open weights models on the customer\u2019s own hardware.`, calc: `options = ${OPTS.length}` }];
      tests.forEach(([key, label, ok, reason], j) => {
        const out = left.filter(i => !ok(OPTS[i]));
        out.forEach(i => { why[i] = reason; });
        left = left.filter(i => ok(OPTS[i]));
        fr.push({ ph: 1, k: j + 1, why: { ...why }, left: left.slice(), say: `Filter ${j + 1}, <b>${label}</b>: ${out.length ? `${out.map(i => OPTS[i][0]).join(', ')} ${out.length > 1 ? 'drop' : 'drops'} out (${reason}).` : 'nothing drops out.'} ${left.length} left.`, calc: `${label}: ${out.length ? '\u2212' + out.length : 'none out'} \u2192 ${left.length}`, line: key });
      });
      fr.push({ ph: 2, k: 6, why: { ...why }, left: left.slice(), say: left.length ? `Shortlist: <b>${left.map(i => OPTS[i][0]).join(', ')}</b>. Next, run the customer\u2019s eval set on each, and compare quality, cost and latency.` : '<b>Nothing survives.</b> Write down which rule blocks the most options and take that trade off to the sponsor.', calc: `shortlist = ${left.length}`, line: 'ret' });
      fr.forEach(f => { f.labels = tests.map(t => t[1]); });
      return fr;
    },
    paint(z, f) {
      const c = z.col, x = 14, w = 400, rh = 40;
      OPTS.forEach((o, i) => {
        const y = 12 + i * rh, gone = f.why[i] !== undefined;
        const tag = gone ? f.why[i] : o[1] === 'onprem' ? 'their hardware' : o[1] === 'cloud' ? 'cloud service' : 'vendor API';
        FDZ.node(z, x, y, w, rh - 6, o[0], '', { col: gone ? 'red' : f.ph === 2 ? 'green' : undefined, on: f.ph === 2 && !gone, dim: gone, tag, tagCol: gone ? 'red' : 'ink2' });
        if (gone) D.line(z.g, x + 8, y + 13, x + Math.min(w - 120, 8 + MLZ.tw(z.g, o[0], { s: 12.5, b: true })), y + 13, FDZ.col(z, 'red'), 1.6);
      });
      const fx = 432, fw = z.W - fx - 14;
      D.text(z.g, 'Customer rules', fx, 26, { s: 12.5, b: true, c: c.ink });
      f.labels.forEach((t, j) => {
        const y = 38 + j * 44, done = f.k > j, now = f.k === j + 1 && f.ph === 1;
        FDZ.node(z, fx, y, fw, 38, (done ? '\u2713 ' : '') + t, '', { on: now, col: done ? 'accent' : undefined, dim: !done, dash: done ? undefined : [4, 4] });
      });
      if (f.ph >= 1 || f.ph === 0) FDZ.meter(z, fx, 266, fw, 'Left', f.left.length, OPTS.length, { lw: 40, col: f.left.length ? 'green' : 'red' });
      if (f.ph === 2) FDZ.banner(z, f.left.length ? `Shortlist of ${f.left.length}: test each on the customer\u2019s evals` : 'No option fits every rule: take the trade off to the sponsor', !!f.left.length);
    }
  });
})();

/* =====================================================================================================
   3.5  The monthly bill: build the cost of one task line by line, then the month, then what caching saves
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  // made up example prices per million tokens: input, cached input, output
  const TIER = { large: ['Large model', 3, 0.3, 15], mid: ['Mid model', 1, 0.1, 5], small: ['Small model', 0.25, 0.025, 1.25] };
  const PRE = {
    claims: ['Claims summaries', 4000, 6000, 400, 65, 'mid'],
    chat: ['Staff chat assistant', 12000, 3000, 300, 40, 'large'],
    triage: ['Email triage labels', 30000, 1200, 20, 80, 'small']
  };
  const money = v => v >= 100 ? v.toFixed(0) : v >= 1 ? v.toFixed(2) : v.toFixed(5);
  CW.trace('fdmodelcost', {
    title: 'The monthly bill, one line at a time',
    sub: 'Set the volume, the tokens per task, the share of the prompt that is a cached prefix and the model tier. Each Step adds one cost line on the notepad and one bar on the picture. The last Steps show the month, a range for a busy month and what caching saves. Prices are made up examples.',
    ask: 'The sponsor asks: what will this cost us each month, and what could make it double? You have one hour and a spreadsheet.',
    rule: 'COST PER TASK = FRESH IN \u00d7 PRICE + CACHED IN \u00d7 CACHED PRICE + OUT \u00d7 OUT PRICE',
    take: f => { const l = f[f.length - 1]; return `About ${money(l.month)} a month expected, up to ${money(l.high)} in a busy month. Caching the fixed prefix saves ${money(l.saving)} a month, so keep the prefix stable and measure the hit rate.`; },
    W: 660, H: 400,
    params: [
      { k: 'pick', label: 'Example', type: 'select', v: 'claims', opts: Object.entries(PRE).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own numbers']]) },
      { k: 'calls', label: 'Tasks per working day', min: 100, max: 50000, step: 100, v: 4000 },
      { k: 'tin', label: 'Input tokens per task', min: 100, max: 20000, step: 100, v: 6000 },
      { k: 'tout', label: 'Output tokens per task', min: 10, max: 4000, step: 10, v: 400 },
      { k: 'cache', label: 'Share of input that is a cached prefix (percent)', min: 0, max: 90, step: 5, v: 65 },
      { k: 'tier', label: 'Model tier (example prices)', type: 'select', v: 'mid', opts: Object.entries(TIER).map(([k, t]) => [k, `${t[0]}: ${t[1]} in, ${t[2]} cached, ${t[3]} out per million`]) }
    ],
    change(z, k) {
      if (k === 'pick' && PRE[z.p.pick]) { const t = PRE[z.p.pick]; z.set({ calls: t[1], tin: t[2], tout: t[3], cache: t[4], tier: t[5] }); }
      else if (k !== 'pick' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the claims summaries. Output tokens are few but cost five times more each than input.', set: { pick: 'claims', calls: 4000, tin: 6000, tout: 400, cache: 65, tier: 'mid' }, play: true },
      { t: 'Set the cache share to 0. This is what happens when someone adds the date to the start of the prompt.', set: { pick: 'mine', cache: 0 }, play: true },
      { t: 'Try email triage on the small model. Huge volume, tiny answers, a small bill.', set: { pick: 'triage', calls: 30000, tin: 1200, tout: 20, cache: 80, tier: 'small' }, play: true }
    ],
    code: {
      python: `def monthly(calls, tin, tout, cache_share, price, days=22):
@c1     cached = tin * cache_share
@c2     fresh = tin - cached
@l1     cost = fresh * price["input"]
@l2     cost += cached * price["cached_input"]
@l3     cost += tout * price["output"]
@pt     per_task = cost / 1_000_000
@mo     month = per_task * calls * days
@hi     high = month * 2          # a busy month, plan for it
    return month`,
      typescript: `function monthly(calls: number, tin: number, tout: number, cacheShare: number, price: Price, days = 22) {
@c1   const cached = tin * cacheShare;
@c2   const fresh = tin - cached;
@l1   let cost = fresh * price.input;
@l2   cost += cached * price.cachedInput;
@l3   cost += tout * price.output;
@pt   const perTask = cost / 1_000_000;
@mo   const month = perTask * calls * days;
@hi   const high = month * 2; // a busy month, plan for it
  return month;
}`
    },
    frames(p) {
      const t = TIER[p.tier], share = p.cache / 100;
      const cached = Math.round(p.tin * share), fresh = p.tin - cached;
      const lines = [['Fresh input', fresh * t[1] / 1e6, 'accent'], ['Cached input', cached * t[2] / 1e6, 'teal'], ['Output', p.tout * t[3] / 1e6, 'orange']];
      const per = lines.reduce((a, l) => a + l[1], 0), month = per * p.calls * 22, high = month * 2;
      const noCache = (p.tin * t[1] + p.tout * t[3]) / 1e6 * p.calls * 22, saving = noCache - month;
      const base = { lines, per, month, high, noCache, saving, t };
      const fr = [{ ph: 0, n: 0, say: `One task sends <b>${p.tin} input tokens</b> and gets <b>${p.tout} output tokens</b> back. ${p.cache} percent of the input is the same fixed prefix every time (instructions and policy), so the provider can cache it.`, calc: `cached = ${p.tin} \u00d7 ${share.toFixed(2)} = ${cached}, fresh = ${fresh}`, line: ['c1', 'c2'] }];
      lines.forEach((l, i) => {
        const tok = [fresh, cached, p.tout][i], pr = t[i + 1];
        fr.push({ ph: 1, n: i + 1, say: `${l[0]}: ${tok} tokens at ${pr} per million = <b>${money(l[1])}</b> per task.${i === 2 ? ' Output tokens cost more each, so long answers are expensive.' : ''}`, calc: `${l[0].toLowerCase()} = ${tok} \u00d7 ${pr} / 1M = ${money(l[1])}`, line: ['l1', 'l2', 'l3'][i] });
      });
      fr.push({ ph: 2, n: 3, say: `One task costs <b>${money(per)}</b>. Tiny on its own. The month is what matters.`, calc: `per task = ${money(per)}`, line: 'pt' });
      fr.push({ ph: 3, n: 3, say: `${p.calls} tasks a day for 22 working days: <b>${money(month)} a month</b> expected.`, calc: `month = ${money(per)} \u00d7 ${p.calls} \u00d7 22 = ${money(month)}`, line: 'mo' });
      fr.push({ ph: 4, n: 3, say: `Volume is the least certain number. If use doubles in a busy month, the bill is <b>${money(high)}</b>. Give the sponsor the range, not one number.`, calc: `busy month = ${money(month)} \u00d7 2 = ${money(high)}`, line: 'hi' });
      fr.push({ ph: 5, n: 3, say: `Without the cached prefix the month would cost ${money(noCache)}. Caching saves <b>${money(saving)} a month</b>, as long as nobody changes the start of the prompt.`, calc: `saving = ${money(noCache)} \u2212 ${money(month)} = ${money(saving)}` });
      return fr.map(f => Object.assign(f, base));
    },
    paint(z, f) {
      const c = z.col, p = z.p;
      FDZ.node(z, 14, 12, 300, 62, 'One task', `${p.tin} tokens in (${p.cache}% cached prefix), ${p.tout} out. ${f.t[0]}`, { col: 'accent', on: f.ph === 0, s: 11 });
      const X0 = 14, BW = 300, Y0 = 92;
      const maxv = Math.max(...f.lines.map(l => l[1]), 1e-9);
      f.lines.forEach((l, i) => {
        const y = Y0 + i * 40;
        if (f.n < i + 1) { FDZ.node(z, X0, y, BW, 32, l[0], '', { dim: true, dash: [4, 4] }); return; }
        FDZ.meter(z, X0, y + 6, BW, l[0], l[1], maxv, { lw: 100, col: l[2], fmt: money });
      });
      const rx = 340, rw = z.W - rx - 14;
      if (f.ph >= 2) FDZ.node(z, rx, 12, rw, 62, 'Per task', money(f.per), { col: 'accent', on: f.ph === 2 });
      if (f.ph >= 3) {
        const top = 96, H = 200, mx = Math.max(f.high, f.noCache);
        const bars = [['Expected', f.month, 'green', 3], ['Busy month', f.high, 'orange', 4], ['No cache', f.noCache, 'red', 5]];
        D.text(z.g, 'Per month', rx, top - 4, { s: 12, b: true, c: c.ink2 });
        bars.forEach(([lab, v, col, ph], i) => {
          if (f.ph < ph) return;
          const bw = (rw - 30) / 3, x = rx + i * (bw + 15), h = Math.max(3, v / mx * (H - 40));
          MLZ.rr(z.g, x, top + H - h - 20, bw, h, 5, { fill: FDZ.col(z, col) });
          D.text(z.g, money(v), x + bw / 2, top + H - h - 26, { a: 'center', s: 11.5, b: true, c: c.ink });
          D.text(z.g, lab, x + bw / 2, top + H - 4, { a: 'center', s: MLZ.fit(z.g, lab, bw, 11, { b: true }), b: true, c: c.ink2 });
        });
      }
      if (f.ph >= 5) {
        FDZ.node(z, X0, 222, BW, 76, 'Caching saves', money(f.saving) + ' a month, if the prefix stays the same on every call', { col: 'green', on: true, s: 11 });
        FDZ.banner(z, `Forecast ${money(f.month)} a month, range up to ${money(f.high)}`, true);
      }
    }
  });
})();

/* =====================================================================================================
   3.5  The pinned model retires: plan the migration backwards from the date and run the candidate through the gates
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const PRE = {
    calm: ['Notice on day one, a good candidate', 90, 92, 3.2, 0, 0.4],
    late: ['Notice found late, 30 days left', 30, 92, 3.2, 0, 0.4],
    worse: ['Candidate fails the quality gate', 90, 84, 2.9, -10, 0.3],
    drift: ['Candidate breaks the format', 75, 91, 3.0, 5, 3.5]
  };
  // phases of the made up runbook, in days
  const PHASES = [['Run suite, fix prompts', 10, 'accent'], ['Shadow on real traffic', 14, 'purple'], ['Canary 10 percent', 7, 'orange'], ['Buffer', 14, 'ink2']];
  const NEED = PHASES.reduce((a, x) => a + x[1], 0);
  CW.trace('fdmodelswap', {
    title: 'The pinned model retires: migrate in time',
    sub: 'Set how many days are left before the provider retires your pinned model, and what the candidate model scored on the customer\u2019s acceptance suite. Each Step adds one part of the plan or one gate. The last Step says whether you can switch, and what you tell the customer.',
    ask: 'An email says the model your customer\u2019s app is pinned to will be retired. Nothing is broken today. What do you do this week?',
    rule: 'PLAN BACKWARDS FROM THE RETIREMENT DATE.  THE SAME ACCEPTANCE SUITE GATES EVERY CANDIDATE',
    take: f => { const l = f[f.length - 1]; return l.ok ? 'The candidate passes every gate and the plan fits before the retirement date. Send the customer the plan and the numbers now, then switch through shadow and canary.' : `Not ready: ${l.why}. Start now, tell the customer today, and ask the provider about an extension or test a second candidate in parallel.`; },
    W: 660, H: 400,
    params: [
      { k: 'pick', label: 'Example', type: 'select', v: 'calm', opts: Object.entries(PRE).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own numbers']]) },
      { k: 'days', label: 'Days until the pinned model retires', min: 0, max: 180, v: 90 },
      { k: 'pass', label: 'Candidate pass rate on the acceptance suite (percent)', min: 50, max: 100, v: 92 },
      { k: 'p95', label: 'Candidate p95 latency (seconds), the limit is 4', min: 0.5, max: 8, step: 0.1, v: 3.2 },
      { k: 'cost', label: 'Cost per task change (percent, minus is cheaper)', min: -50, max: 100, step: 5, v: 0 },
      { k: 'fmt', label: 'Schema failures (percent of calls), the limit is 1', min: 0, max: 10, step: 0.1, v: 0.4 }
    ],
    change(z, k) {
      if (k === 'pick' && PRE[z.p.pick]) { const t = PRE[z.p.pick]; z.set({ days: t[1], pass: t[2], p95: t[3], cost: t[4], fmt: t[5] }); }
      else if (k !== 'pick' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the calm case: 90 days, a good candidate. The plan fits with room to spare.', set: { pick: 'calm', days: 90, pass: 92, p95: 3.2, cost: 0, fmt: 0.4 }, play: true },
      { t: 'Try 30 days left. The same good candidate, but the plan no longer fits.', set: { pick: 'late', days: 30, pass: 92, p95: 3.2, cost: 0, fmt: 0.4 }, play: true },
      { t: 'Try a candidate that breaks the JSON format on 3.5 percent of calls. Cheaper is not better if it fails the gate.', set: { pick: 'drift', days: 75, pass: 91, p95: 3.0, cost: 5, fmt: 3.5 }, play: true }
    ],
    code: {
      python: `def ready(days_left, cand, floor=0.88):
@plan   need = sum(days for _, days in PHASES)       # 45 in this runbook
@time   fits = days_left >= need
@q      ok = cand.pass_rate >= floor
@lat    ok = ok and cand.p95 <= 4.0
@cost   ok = ok and cand.cost_change <= 0.20
@fmt    ok = ok and cand.schema_fail <= 0.01
@dec    return fits and ok`,
      typescript: `function ready(daysLeft: number, cand: Candidate, floor = 0.88): boolean {
@plan   const need = PHASES.reduce((a, p) => a + p.days, 0); // 45 in this runbook
@time   const fits = daysLeft >= need;
@q   let ok = cand.passRate >= floor;
@lat   ok = ok && cand.p95 <= 4.0;
@cost   ok = ok && cand.costChange <= 0.2;
@fmt   ok = ok && cand.schemaFail <= 0.01;
@dec   return fits && ok;
}`
    },
    frames(p) {
      const fits = p.days >= NEED;
      const gates = [
        ['Quality', `${p.pass}% vs floor 88%`, p.pass >= 88, 'q', 'pass rate below the 88 percent floor the customer signed'],
        ['Latency', `p95 ${p.p95}s vs limit 4s`, p.p95 <= 4, 'lat', 'p95 latency over 4 seconds'],
        ['Cost', `${p.cost > 0 ? '+' : ''}${p.cost}% vs limit +20%`, p.cost <= 20, 'cost', 'cost per task up more than 20 percent'],
        ['Format', `${p.fmt}% schema failures vs limit 1%`, p.fmt <= 1, 'fmt', 'schema failures above 1 percent']
      ];
      const failed = gates.filter(g => !g[2]);
      const ok = fits && !failed.length;
      const why = [!fits ? `the plan needs ${NEED} days and only ${p.days} are left` : '', ...failed.map(g => g[4])].filter(Boolean).join(', and ');
      const base = { gates, fits, ok, why, days: p.days };
      const fr = [{ ph: 0, g: 0, say: `The provider has deprecated the pinned model. It still works, but it retires in <b>${p.days} days</b>, and then calls to it fail.`, calc: `days left = ${p.days}` }];
      fr.push({ ph: 1, g: 0, say: `Plan backwards. This runbook needs ${PHASES.map(x => `${x[1]} days to ${x[0].toLowerCase()}`).join(', ')}: <b>${NEED} days</b>. ${fits ? `That fits, so work must start by day ${p.days - NEED}.` : `<b>That does not fit.</b> You are ${NEED - p.days} days short.`}`, calc: `need = ${PHASES.map(x => x[1]).join(' + ')} = ${NEED} ${fits ? '\u2264' : '>'} ${p.days}`, line: ['plan', 'time'] });
      gates.forEach((g, i) => fr.push({ ph: 2, g: i + 1, say: `Gate ${i + 1}, <b>${g[0]}</b>: ${g[1]}. ${g[2] ? 'Pass.' : '<b>Fail.</b>'}`, calc: `${g[0].toLowerCase()}: ${g[2] ? 'pass' : 'fail'}`, line: g[3] }));
      fr.push({ ph: 3, g: 4, say: ok ? 'Every gate passes and the plan fits. <b>Switch through shadow and canary</b>, and send the customer the plan, the eval numbers and the switch date now.' : `<b>Not ready</b>: ${why}. Tell the customer today, with the options and dates.`, calc: ok ? 'ready = yes' : 'ready = no', line: 'dec' });
      return fr.map(f => Object.assign(f, base));
    },
    paint(z, f) {
      const c = z.col, X0 = 20, TW = z.W - 40, Y = 40;
      const span = Math.max(f.days, NEED) || 1, X = d => X0 + d / span * TW;
      D.text(z.g, 'today', X0, Y - 14, { s: 11, b: true, c: c.ink });
      MLZ.rr(z.g, X0, Y, X(f.days) - X0 || 2, 14, 4, { fill: FDZ.tint(z, 'accent', 0.25), stroke: c.line, w: 1 });
      D.line(z.g, X(f.days), Y - 10, X(f.days), Y + 70, c.red, 2.2, [5, 4]);
      const rl = 'retires, day ' + f.days, rw = MLZ.tw(z.g, rl, { s: 11, b: true });
      D.text(z.g, rl, Math.min(Math.max(X(f.days) - rw / 2, X0 + 40), X0 + TW - rw), Y - 14, { s: 11, b: true, c: c.red });
      if (f.ph >= 1) {
        let d = f.fits ? f.days - NEED : 0;
        PHASES.forEach(([lab, n, col]) => {
          const x = X(d), w = X(d + n) - x;
          MLZ.rr(z.g, x, Y + 26, w - 2, 24, 5, { fill: FDZ.tint(z, col, 0.35), stroke: FDZ.col(z, col), w: 1.2 });
          if (w > 30) D.text(z.g, n + 'd', x + w / 2, Y + 42, { a: 'center', s: 10.5, b: true, c: c.ink });
          d += n;
        });
        let lx = X0;
        PHASES.forEach(([lab, n, col]) => {
          const t = `${lab} (${n} days)`;
          MLZ.rr(z.g, lx, Y + 62, 10, 10, 2, { fill: FDZ.tint(z, col, 0.5), stroke: FDZ.col(z, col), w: 1 });
          D.text(z.g, t, lx + 14, Y + 71, { s: 10.5, c: c.ink2 });
          lx += MLZ.tw(z.g, t, { s: 10.5 }) + 30;
        });
        if (!f.fits) D.text(z.g, `${NEED - f.days} days short`, X(f.days) + 6, Y + 92, { s: 11.5, b: true, c: c.red });
      }
      const gw = (z.W - 28 - 36) / 4;
      f.gates.forEach((g, i) => {
        const x = 14 + i * (gw + 12), y = 150, shown = f.g > i;
        FDZ.node(z, x, y, gw, 92, g[0], shown ? g[1] : 'waiting', { col: shown ? (g[2] ? 'green' : 'red') : undefined, on: f.ph === 2 && f.g === i + 1, dim: !shown, dash: shown ? undefined : [4, 4], tag: shown ? (g[2] ? 'pass' : 'fail') : '', tagCol: g[2] ? 'green' : 'red', s: 11 });
      });
      if (f.ph >= 3) {
        FDZ.node(z, 14, 256, z.W - 28, 90, f.ok ? 'Ready: switch through shadow and canary' : 'Not ready yet', f.ok ? 'Send the customer the plan, the eval results and the switch date this week.' : 'Because ' + f.why + '.', { col: f.ok ? 'green' : 'red', on: true, s: 11.5 });
        FDZ.banner(z, f.ok ? 'Migrate on plan, customer told' : 'Escalate today: tell the customer, ask for time, test another candidate', f.ok);
      }
    }
  });
})();
