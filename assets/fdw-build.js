/* ===== Forward Deployed Engineer, section 3: Build and prove (chapters 3.1 to 3.4). Animations built with CW.trace
   (assets/clearwhy.js) and the FDZ helpers (assets/fdwidgets.js). Chapters 3.5 to 3.7 keep theirs in fdw-build2.js.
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
      D.text(z.g, 'score ' + run, nx, gy + 54, { a: 'center', s: 12.5, b: true, c: c.ink });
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
