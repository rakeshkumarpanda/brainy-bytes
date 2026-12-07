/* ===== Zero Trust and Cloud Identity animations.
   Every animation is a step by step trace built on MLZ.trace (assets/mlwidgets.js). It starts empty. Each press of
   Step adds one piece of the picture and explains it in plain words under the picture, and assets/voiceteach.js
   reads that line aloud when the voice is on. The helpers CYP (assets/cywidgets4.js) draw faces, confetti and banners,
   and ZTZ below draws actors, messages and gates. Everything shown is made up data inside the page.
   This file also switches the language tabs of the Python, JavaScript and TypeScript example boxes (ztkit.poly). ===== */

/* language tabs of the example boxes. The choice is remembered, so every box on every page opens the same language */
(() => {
  const KEY = 'zt-lang';
  const pick = (box, lang) => {
    const has = [...box.querySelectorAll('.zt-pt')].some(b => b.dataset.zl === lang);
    if (!has) return;
    box.querySelectorAll('.zt-pt').forEach(b => { const on = b.dataset.zl === lang; b.classList.toggle('on', on); b.setAttribute('aria-selected', on); });
    box.querySelectorAll('.zt-pp').forEach(p => { p.hidden = p.dataset.zl !== lang; });
  };
  const all = lang => document.querySelectorAll('.zt-poly').forEach(b => pick(b, lang));
  document.addEventListener('click', e => {
    const t = e.target.closest('.zt-pt');
    if (!t) return;
    try { localStorage.setItem(KEY, t.dataset.zl); } catch (err) { /* storage unavailable */ }
    all(t.dataset.zl);
  });
  const start = () => { let l = null; try { l = localStorage.getItem(KEY); } catch (err) { /* storage unavailable */ } if (l) all(l); };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();

const ZTZ = (() => {
  const { D } = MLZ;
  /* a person or machine: a circle with a short label under it */
  function actor(z, x, y, label, kind, on) {
    const c = z.col, r = 20;
    const col = kind === 'bad' ? c.red : kind === 'server' ? c.purple : kind === 'idp' ? c.teal : kind === 'app' ? c.accent : c.cv;
    D.circle(z.g, x, y, r, { fill: on === false ? c.bg : col, stroke: c.ink, w: on ? 2.4 : 1 });
    const ic = kind === 'bad' ? '!' : kind === 'server' ? 'API' : kind === 'idp' ? 'ID' : kind === 'app' ? 'App' : kind === 'device' ? 'PC' : 'You';
    D.text(z.g, ic, x, y + 1, { a: 'center', bl: 'middle', s: MLZ.fit(z.g, ic, 34, 13, { b: true }), b: true, c: '#fff' });
    MLZ.wrap(z.g, label, x, y + r + 15, 112, { s: 11.5, c: c.ink, lh: 14, a: 'center', b: true });
  }
  /* a message from one x to another at height y, with its text above the arrow */
  function msg(z, x1, x2, y, text, col, dash) {
    const c = z.col;
    if (dash) D.line(z.g, x1, y, x2 - Math.sign(x2 - x1) * 6, y, col || c.ink2, 1.6, [5, 4]);
    D.arrow(z.g, x1, y, x2, y, col || c.ink2, dash ? 1.6 : 2, 8);
    const w = Math.abs(x2 - x1) - 12;
    D.text(z.g, text, (x1 + x2) / 2, y - 6, { a: 'center', s: MLZ.fit(z.g, text, w, 12, { b: true }), b: true, c: col || c.ink });
  }
  /* a rounded gate with a title, a note and a tick, cross or question mark */
  function gate(z, x, y, w, h, title, note, st) {
    const c = z.col;
    const fill = st === 'ok' ? CYP.tint(z, 'green') : st === 'bad' ? CYP.tint(z, 'red') : st === 'ask' ? CYP.tint(z, 'orange') : c.surf;
    MLZ.box(z, x, y, w, h, '', { fill, stroke: st === 'bad' ? c.red : st === 'ok' ? c.green : st === 'ask' ? c.orange : c.line, w: st ? 2.2 : 1.5, r: 12 });
    const tw = st ? w - 34 : w - 12;
    D.text(z.g, title, x + 8 + tw / 2, y + 19, { a: 'center', s: MLZ.fit(z.g, title, tw, 13, { b: true }), b: true, c: c.ink });
    if (note) MLZ.wrap(z.g, note, x + 8, y + 38, w - 16, { s: 11.5, c: c.ink2, lh: 14 });
    if (st) {
      const cx = x + w - 14, cy = y + 14;
      D.circle(z.g, cx, cy, 10, { fill: st === 'ok' ? c.green : st === 'bad' ? c.red : c.orange });
      D.text(z.g, st === 'ok' ? '✓' : st === 'bad' ? '✗' : '?', cx, cy + 1, { a: 'center', bl: 'middle', s: 12, b: true, c: '#fff' });
    }
  }
  /* a pill shaped label, returns its width */
  function pill(z, x, y, text, col) {
    const g = z.g, s = 11, w = MLZ.tw(g, text, { s, b: true }) + 16;
    MLZ.rr(g, x, y, w, 20, 10, { fill: col || z.col.cv });
    D.text(g, text, x + w / 2, y + 11, { a: 'center', bl: 'middle', s, b: true, c: '#fff' });
    return w;
  }
  const b64u = s => btoa(unescape(encodeURIComponent(s))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  return { actor, msg, gate, pill, b64u };
})();

/* =====================================================================================================
   Foundations 1.1  The four steps: identify, authenticate, authorise, account
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { gate, actor } = ZTZ;
  const { face, party, banner } = CYP;
  const PEOPLE = { ana: { pw: 'sunflower-42', rooms: ['lobby', 'lab'] }, ben: { pw: 'blue-river-7', rooms: ['lobby'] } };
  trace('ztaaa', {
    title: 'Four checks at the door: identify, authenticate, authorise, account',
    sub: 'Pick who arrives, what they type and which room they want. Each Step runs one check, the way a real login does in under a second.',
    W: 640, H: 330,
    params: [
      { k: 'who', label: 'Name typed', type: 'select', v: 'ana', opts: [['ana', 'ana (a real user)'], ['ben', 'ben (a real user)'], ['eve', 'eve (no account)']] },
      { k: 'pw', label: 'Password typed', type: 'text', v: 'sunflower-42', help: 'ana uses sunflower-42 and ben uses blue-river-7' },
      { k: 'room', label: 'Room wanted', type: 'select', v: 'lab', opts: [['lobby', 'Lobby'], ['lab', 'Lab'], ['vault', 'Vault']] }
    ],
    tips: [
      { t: 'Play it as it is. Ana proves who she is and may enter the lab.', play: true },
      { t: 'Now ben with his right password asks for the lab. Authentication passes but authorisation says no.', set: { who: 'ben', pw: 'blue-river-7', room: 'lab' }, play: true },
      { t: 'Type a wrong password for ana. The check stops at step 2, and the log still records it.', set: { who: 'ana', pw: 'sunflower-41', room: 'lobby' }, play: true }
    ],
    frames(p) {
      const P = PEOPLE[p.who];
      const st = ['', '', '', ''];
      const fr = [{ st: st.slice(), say: `Someone types the name <b>${p.who}</b> and asks for the <b>${p.room}</b>. Four checks follow.` }];
      let end = '';
      if (!P) { st[0] = 'bad'; end = 'unknown person'; fr.push({ st: st.slice(), say: `<b>Identify.</b> There is no account called ${p.who}. The system stops here. It gives a plain “sign in failed” message, so a stranger cannot learn which names exist.` }); }
      else {
        st[0] = 'ok'; fr.push({ st: st.slice(), say: `<b>Identify.</b> An account called ${p.who} exists. Saying a name is not proof, so the next check asks for proof.` });
        if (p.pw !== P.pw) { st[1] = 'bad'; end = 'wrong password'; fr.push({ st: st.slice(), say: '<b>Authenticate.</b> The password does not match. Access is refused, and many failures in a row will slow down further tries.' }); }
        else {
          st[1] = 'ok'; fr.push({ st: st.slice(), say: '<b>Authenticate.</b> The password matches, so the system believes this really is ' + p.who + '. Later chapters add a second factor and passkeys.' });
          if (!P.rooms.includes(p.room)) { st[2] = 'bad'; end = 'not allowed'; fr.push({ st: st.slice(), say: `<b>Authorise.</b> ${p.who} may enter ${P.rooms.join(' and ')}, but not the ${p.room}. Being who you say you are does not mean you may go everywhere.` }); }
          else { st[2] = 'ok'; end = 'welcome'; fr.push({ st: st.slice(), say: `<b>Authorise.</b> ${p.who} is allowed in the ${p.room}. The door opens.` }); }
        }
      }
      st[3] = 'ok';
      fr.push({ st: st.slice(), end, say: `<b>Account.</b> A log line is written: time, name ${p.who}, room ${p.room}, result “${end}”. Every result is logged, the failures too, because failures are often the first sign of an attack.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, names = ['1. Identify', '2. Authenticate', '3. Authorise', '4. Account'];
      const notes = ['Who do you say you are?', 'Can you prove it?', 'What may you do?', 'Write it down.'];
      actor(z, 50, 110, 'Visitor', 'user', true);
      const w = 120, gap = 14, x0 = 100;
      names.forEach((nm, i) => {
        gate(z, x0 + i * (w + gap), 60, w, 104, nm, notes[i], f.st[i]);
        if (i < 3) D.arrow(z.g, x0 + i * (w + gap) + w + 1, 112, x0 + (i + 1) * (w + gap) - 1, 112, c.ink2, 1.5, 6);
      });
      if (f.end) {
        MLZ.box(z, 100, 200, 520, 30, `log: 09:41  user=${f.end === 'unknown person' ? 'unknown' : 'known'}  result=${f.end}`, { mono: true, s: 12, fill: c.bg });
        const ok = f.end === 'welcome';
        banner(z, 262, ok ? 'Welcome: all four checks passed' : 'Refused: ' + f.end, ok);
        face(z, 50, 240, 14, ok ? 'happy' : 'sad');
        if (ok) party(z, 480, 196, 140, 40, 4);
      }
    }
  });
})();

/* =====================================================================================================
   Foundations 1.2  Castle and moat against zero trust: how far does one stolen laptop get?
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { actor } = ZTZ;
  const { banner, zap, face } = CYP;
  const SERVERS = [['mail', 'Mail'], ['files', 'Sales files'], ['payroll', 'Payroll'], ['backups', 'Backups'], ['build', 'Code build']];
  const NEED = { sales: ['mail', 'files'], dev: ['mail', 'build'], hr: ['mail', 'payroll'] };
  trace('ztcastle', {
    title: 'One stolen laptop: castle and moat against zero trust',
    sub: 'An attacker steals one employee’s laptop and login. Pick the model and whose laptop it was, then watch which servers the attacker can reach.',
    W: 640, H: 330,
    params: [
      { k: 'model', label: 'Security model', type: 'select', v: 'castle', opts: [['castle', 'Castle and moat (trusted inside)'], ['zt', 'Zero trust (check every request)']] },
      { k: 'who', label: 'Whose laptop was stolen', type: 'select', v: 'sales', opts: [['sales', 'Sales person'], ['dev', 'Developer'], ['hr', 'HR officer']] },
      { k: 'mfa', label: 'Zero trust also asks for a passkey on the person’s phone', type: 'check', v: false }
    ],
    tips: [
      { t: 'Play the castle model. Once inside the moat, every server is open.', play: true },
      { t: 'Switch to zero trust. Only the servers the job needs answer.', set: { model: 'zt' }, play: true },
      { t: 'Zero trust with the passkey check: the laptop alone is no longer enough.', set: { model: 'zt', mfa: true }, play: true }
    ],
    frames(p) {
      const need = NEED[p.who] || NEED.sales;
      const st = {};
      const fr = [{ st: { ...st }, say: `An attacker has the ${p.who === 'dev' ? 'developer' : p.who === 'hr' ? 'HR officer' : 'sales person'}’s laptop and saved login. Now they try each server one by one.` }];
      SERVERS.forEach(([k, name]) => {
        let r, say;
        if (p.model === 'castle') { r = 'open'; say = `<b>${name}</b>: the request comes from inside the network, so the castle model trusts it. Open.`; }
        else if (p.mfa) { r = 'shut'; say = `<b>${name}</b>: the gate asks for a passkey on the real person’s phone. The attacker does not have it. Blocked.`; }
        else if (need.includes(k)) { r = 'open'; say = `<b>${name}</b>: this job really needs it, and the login and device pass the checks. Open. This is the small blast radius that remains.`; }
        else { r = 'shut'; say = `<b>${name}</b>: the gate checks the policy. This job never needs ${name.toLowerCase()}, so the request is refused and logged.`; }
        st[k] = r;
        fr.push({ st: { ...st }, say });
      });
      const n = Object.values(st).filter(v => v === 'open').length;
      fr.push({ st: { ...st }, n, done: true, say: `The attacker reached <b>${n} of ${SERVERS.length}</b> servers. ${n === 5 ? 'A flat trusted network gives one stolen login everything, including payroll and the backups ransomware wants to destroy.' : n === 0 ? 'Without the second factor, the stolen laptop is worth nothing.' : 'Least privilege kept the damage small, and every refused request left a log line the defenders can see.'}` });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      actor(z, 60, 140, 'Stolen laptop', 'bad', true);
      if (f.st && Object.keys(f.st).length < 1) MLZ.box(z, 130, 60, 470, 200, '', { dash: [6, 5], fill: 'transparent' });
      D.text(z.g, 'Company network', 140, 40, { s: 12, b: true, c: c.ink2 });
      MLZ.box(z, 130, 50, 490, 200, '', { dash: [6, 5], fill: 'transparent', r: 16 });
      SERVERS.forEach(([k, name], i) => {
        const x = 300, y = 64 + i * 37;
        const s = f.st[k];
        MLZ.box(z, x + 120, y, 170, 28, name, { fill: s === 'open' ? CYP.tint(z, 'red') : s === 'shut' ? CYP.tint(z, 'green') : c.surf, stroke: s === 'open' ? c.red : s === 'shut' ? c.green : c.line, b: true, s: 12 });
        if (s) {
          D.arrow(z.g, 84, 140, x + 116, y + 14, s === 'open' ? c.red : c.ink2, s === 'open' ? 2 : 1.2, 7);
          if (s === 'shut') { MLZ.box(z, x + 24, y + 3, 56, 22, 'gate', { fill: c.green, c: '#fff', s: 11, b: true, r: 6 }); }
          else zap(z, x + 312, y + 14, 16);
        }
      });
      if (f.done) { banner(z, 284, `Reached ${f.n} of 5 servers`, f.n <= 2); face(z, 60, 230, 13, f.n <= 2 ? 'happy' : 'sad'); }
    }
  });
})();

/* =====================================================================================================
   Foundations 2.1  The CISA Zero Trust Maturity Model: score five pillars, find the weakest
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner } = CYP;
  const ST = ['Traditional', 'Initial', 'Advanced', 'Optimal'];
  const PIL = [['id', 'Identity'], ['dev', 'Devices'], ['net', 'Networks'], ['app', 'Applications and Workloads'], ['data', 'Data']];
  const opts = ST.map((s, i) => [String(i), s]);
  trace('ztmm', {
    title: 'Score your zero trust maturity, pillar by pillar',
    sub: 'Set the stage of each CISA pillar for your own school, club or company. Each Step adds one pillar to the chart, then the last step shows where to start next.',
    W: 640, H: 330,
    params: PIL.map(([k, name], i) => ({ k, label: name, type: 'select', v: String([2, 1, 0, 1, 0][i]), opts })),
    tips: [
      { t: 'Play it as it is. Identity is ahead, but Networks and Data are still Traditional.', play: true },
      { t: 'Set every pillar to Advanced except Data. One weak pillar still holds the picture back.', set: { id: '2', dev: '2', net: '2', app: '2', data: '0' }, play: true },
      { t: 'Set everything to Optimal. The chart is full.', set: { id: '3', dev: '3', net: '3', app: '3', data: '3' }, play: true }
    ],
    frames(p) {
      const v = PIL.map(([k]) => +p[k]);
      const fr = [{ n: 0, v, say: 'Five pillars, four stages each. Traditional is manual and trusts the network. Optimal is automated with checks all the time.' }];
      const tell = ['manual and static, with trust based on where you are', 'the first automation and some checks', 'central controls shared across pillars', 'automated, just in time, checked all the time'];
      PIL.forEach(([, name], i) => fr.push({ n: i + 1, v, say: `<b>${name}</b> is at <b>${ST[v[i]]}</b>: ${tell[v[i]]}.` }));
      const min = Math.min(...v), weak = PIL.filter((_, i) => v[i] === min).map(x => x[1]);
      const avg = v.reduce((a, b) => a + b, 0) / v.length;
      fr.push({ n: 5, v, done: true, min, weak, avg, say: `Average stage ${avg.toFixed(1)} of 3. The weakest ${weak.length > 1 ? 'pillars are' : 'pillar is'} <b>${weak.join(', ')}</b>. ${min === 3 ? 'Every pillar is Optimal. Keep measuring, because new apps and people arrive all the time.' : 'Plan the next stage there first, because attackers look for the weakest path.'}` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, x0 = 200, w = 100;
      ST.forEach((s, j) => D.text(z.g, s, x0 + j * w + w / 2, 30, { a: 'center', s: 12, b: true, c: c.ink2 }));
      PIL.forEach(([, name], i) => {
        const y = 44 + i * 44;
        D.text(z.g, name, 190, y + 22, { a: 'right', s: MLZ.fit(z.g, name, 180, 13, { b: true }), b: true, c: c.ink });
        for (let j = 0; j < 4; j++) MLZ.rr(z.g, x0 + j * w + 2, y + 6, w - 4, 28, 6, { fill: c.bg, stroke: c.line, w: 1 });
        if (i < f.n) {
          const lv = f.v[i], weak = f.done && lv === f.min;
          const col = weak ? c.red : [c.orange, c.yellow, c.teal, c.green][lv];
          for (let j = 0; j <= lv; j++) MLZ.rr(z.g, x0 + j * w + 2, y + 6, w - 4, 28, 6, { fill: col, stroke: c.ink, w: weak ? 2 : 1 });
        }
      });
      if (f.done) banner(z, 278, f.min === 3 ? 'All pillars Optimal' : 'Start next with: ' + f.weak.join(', '), f.min === 3 ? true : undefined);
    }
  });
})();

/* =====================================================================================================
   Foundations 2.2  An HMAC seal: shared secret, message, tag, and what a change does
   ===================================================================================================== */
const ZTH = (() => {
  const { sha256, utf8 } = CYZ;
  function hmac(key, msg) {
    let k = utf8(key);
    if (k.length > 64) k = sha256(k);
    while (k.length < 64) k.push(0);
    const ip = k.map(b => b ^ 0x36), op = k.map(b => b ^ 0x5c);
    return sha256(op.concat(sha256(ip.concat(utf8(msg)))));
  }
  const b64u = bytes => btoa(String.fromCharCode(...bytes)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  return { hmac, b64u };
})();
(() => {
  const { trace, D } = MLZ;
  const { actor, msg } = ZTZ;
  const { banner } = CYP;
  trace('ztseal', {
    title: 'An HMAC seal: same secret, same seal, any change shows',
    sub: 'Ana and the school server share a secret. Ana seals a message. On the way, someone may change it. The server makes its own seal and compares.',
    W: 640, H: 320,
    params: [
      { k: 'secret', label: 'Shared secret', type: 'text', v: 'school-shared-secret-2026' },
      { k: 'msg', label: 'Message Ana sends', type: 'text', v: 'user=ana&role=student' },
      { k: 'tamper', label: 'On the way, the message becomes', type: 'text', v: 'user=ana&role=student', help: 'Change student to teacher to tamper with it' },
      { k: 'guess', label: 'The changer also guesses the secret as', type: 'text', v: '' }
    ],
    tips: [
      { t: 'Play it as it is. Nothing changes, so the seals match.', play: true },
      { t: 'Tamper: change the role to teacher on the way. The seal no longer matches.', set: { tamper: 'user=ana&role=teacher' }, play: true },
      { t: 'Tamper and type the real secret as the guess. Whoever holds the secret can make valid seals, which is the weakness of HMAC.', set: { tamper: 'user=ana&role=teacher', guess: 'school-shared-secret-2026' }, play: true }
    ],
    frames(p) {
      const tag = ZTH.b64u(ZTH.hmac(p.secret, p.msg));
      const changed = p.tamper !== p.msg;
      const sent = changed && p.guess ? ZTH.b64u(ZTH.hmac(p.guess, p.tamper)) : tag;
      const check = ZTH.b64u(ZTH.hmac(p.secret, p.tamper));
      const ok = check === sent;
      return [
        { n: 1, tag, say: `Ana mixes the message <b>${p.msg}</b> with the shared secret through HMAC-SHA256. The 32 byte seal, in base64url, starts <b>${tag.slice(0, 12)}</b>.` },
        { n: 2, tag, sent, changed, say: changed ? `On the way, the message is changed to <b>${p.tamper}</b>. ${p.guess ? 'The changer also makes a new seal using the guessed secret.' : 'The changer cannot make a new seal without the secret, so the old seal travels on.'}` : 'The message and the seal travel to the server unchanged.' },
        { n: 3, tag, sent, check, changed, say: `The server mixes what it received with its own copy of the secret. Its seal starts <b>${check.slice(0, 12)}</b>.` },
        { n: 4, tag, sent, check, ok, changed, say: ok ? (changed ? '<b>The seals match, even though the message was changed.</b> The guessed secret was right. Anyone who holds an HMAC secret can make valid seals, so keep it secret, long and random, and prefer signatures when many parties verify.' : '<b>The seals match.</b> The message was not changed, and it came from someone who knows the secret.') : '<b>The seals do not match.</b> The server rejects the message. One changed letter gives a completely different seal.' }
      ];
    },
    paint(z, f) {
      const c = z.col;
      actor(z, 70, 90, 'Ana', 'user', true);
      actor(z, 570, 90, 'School server', 'server', f.n >= 3);
      MLZ.box(z, 20, 150, 200, 30, 'seal ' + f.tag.slice(0, 16) + '…', { mono: true, s: 11, fill: c.bg });
      if (f.n >= 2) {
        msg(z, 100, 540, 82, f.changed ? 'message changed on the way' : 'message + seal', f.changed ? c.red : c.ink2, f.changed);
        MLZ.box(z, 220, 104, 200, 30, 'sent ' + f.sent.slice(0, 16) + '…', { mono: true, s: 11, fill: f.changed ? CYP.tint(z, 'orange') : c.bg });
      }
      if (f.n >= 3) MLZ.box(z, 420, 150, 200, 30, 'own ' + f.check.slice(0, 16) + '…', { mono: true, s: 11, fill: c.bg });
      if (f.n >= 4) banner(z, 230, f.ok ? (f.changed ? 'Valid seal on a changed message: the secret leaked' : 'Seals match: accepted') : 'Seals differ: rejected', f.ok && !f.changed ? true : f.ok ? false : true);
    }
  });
})();

/* =====================================================================================================
   Foundations 3.1  Build the lab: Docker, Keycloak, realm, user, client, first sign in
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { gate } = ZTZ;
  const { banner, party } = CYP;
  trace('ztlab', {
    title: 'Build your identity lab, one piece at a time',
    sub: 'Each Step adds one piece of the lab. Pick what you type as the client’s redirect URI and whether the user password is temporary, and see what happens at the first sign in.',
    W: 640, H: 320,
    params: [
      { k: 'redir', label: 'Valid redirect URI on the client', type: 'select', v: 'ok', opts: [['ok', 'https://www.keycloak.org/app/*'], ['typo', 'https://www.keycloak.com/app/*'], ['empty', '(left empty)']] },
      { k: 'temp', label: 'Password marked Temporary', type: 'check', v: false }
    ],
    tips: [
      { t: 'Play it as it is. The first sign in works and tokens come back.', play: true },
      { t: 'Pick the .com typo. Keycloak refuses to send the code to an address it does not know.', set: { redir: 'typo' }, play: true },
      { t: 'Tick Temporary. Sign in works, but the user must set a new password first.', set: { redir: 'ok', temp: true }, play: true }
    ],
    frames(p) {
      const parts = [
        ['Docker', 'Runs containers', 'Docker is running. Check with docker run hello-world.'],
        ['Keycloak', '26.8.2 start-dev', 'Keycloak starts on 127.0.0.1:8080. Only your own computer can reach it.'],
        ['Realm', 'myrealm', 'A realm called myrealm keeps your test users and apps apart from the admin realm.'],
        ['User', 'myuser', `A user called myuser with a password${p.temp ? ' marked Temporary' : ''}.`],
        ['Client', 'myclient', p.redir === 'ok' ? 'A client called myclient that may send codes back to https://www.keycloak.org/app/.' : p.redir === 'typo' ? 'A client called myclient, but its redirect URI says keycloak.com instead of keycloak.org.' : 'A client called myclient with no redirect URI at all.']
      ];
      const fr = [];
      parts.forEach((x, i) => fr.push({ n: i + 1, say: `<b>${x[0]}.</b> ${x[2]}` }));
      let end, say;
      if (p.redir !== 'ok') { end = 'bad'; say = 'First sign in: Keycloak shows <b>Invalid parameter: redirect_uri</b>. It will only send a login code to an address that was registered exactly. This rule stops codes being sent to attackers.'; }
      else if (p.temp) { end = 'ask'; say = 'First sign in: the password is accepted, then Keycloak asks myuser to choose a new password, because the old one was Temporary. After that the app receives its tokens.'; }
      else { end = 'ok'; say = 'First sign in works. The app gets a code, swaps it for tokens, and shows the user’s name. Open the Network tab to watch each message.'; }
      fr.push({ n: 6, end, say });
      return fr;
    },
    paint(z, f) {
      const names = [['Docker', 'Runs containers'], ['Keycloak', '26.8.2 start-dev'], ['Realm', 'myrealm'], ['User', 'myuser'], ['Client', 'myclient'], ['Sign in', 'test app']];
      const w = 92, gap = 10, x0 = 16;
      names.forEach(([t, s], i) => {
        const st = i < f.n - (f.n === 6 ? 1 : 0) ? 'ok' : (i === 5 && f.end) ? f.end : '';
        gate(z, x0 + i * (w + gap), 70, w, 92, t, i < f.n ? s : '', st);
        if (i < 5) D.arrow(z.g, x0 + i * (w + gap) + w + 1, 116, x0 + (i + 1) * (w + gap) - 1, 116, z.col.ink2, 1.4, 5);
      });
      if (f.end) {
        banner(z, 220, f.end === 'ok' ? 'Lab ready: tokens received' : f.end === 'ask' ? 'Signed in after setting a new password' : 'Invalid parameter: redirect_uri', f.end === 'ok' ? true : f.end === 'bad' ? false : undefined);
        if (f.end === 'ok') party(z, 440, 180, 180, 36, 7);
      }
    }
  });
})();
