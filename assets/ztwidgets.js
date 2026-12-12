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

/* =====================================================================================================
   Authentication 1.1  Checking a password against leaks with k-anonymity
   ===================================================================================================== */
const ZTSHA1 = s => {
  const m = Array.from(new TextEncoder().encode(s)), ml = m.length * 8;
  m.push(0x80); while (m.length % 64 !== 56) m.push(0);
  for (let i = 7; i >= 0; i--) m.push(Math.floor(ml / 2 ** (8 * i)) & 255);
  let h = [0x67452301, 0xEFCDAB89, 0x98BADCFE, 0x10325476, 0xC3D2E1F0];
  const rl = (x, n) => (x << n) | (x >>> (32 - n));
  for (let o = 0; o < m.length; o += 64) {
    const w = [];
    for (let i = 0; i < 16; i++) w[i] = (m[o + 4 * i] << 24) | (m[o + 4 * i + 1] << 16) | (m[o + 4 * i + 2] << 8) | m[o + 4 * i + 3];
    for (let i = 16; i < 80; i++) w[i] = rl(w[i - 3] ^ w[i - 8] ^ w[i - 14] ^ w[i - 16], 1);
    let [a, b, c, d, e] = h;
    for (let i = 0; i < 80; i++) {
      const f = i < 20 ? (b & c) | (~b & d) : i < 40 ? b ^ c ^ d : i < 60 ? (b & c) | (b & d) | (c & d) : b ^ c ^ d;
      const k = i < 20 ? 0x5A827999 : i < 40 ? 0x6ED9EBA1 : i < 60 ? 0x8F1BBCDC : 0xCA62C1D6;
      const t = (rl(a, 5) + f + e + k + w[i]) | 0;
      e = d; d = c; c = rl(b, 30); b = a; a = t;
    }
    h = h.map((v, i) => (v + [a, b, c, d, e][i]) | 0);
  }
  return h.map(v => (v >>> 0).toString(16).padStart(8, '0')).join('').toUpperCase();
};
(() => {
  const { trace, D } = MLZ;
  const { actor, msg } = ZTZ;
  const { banner } = CYP;
  /* a few famous leaked passwords with their real counts from the range API are not stored here. The counts are
     made up so the page never claims a live number. */
  const LEAKED = { 'password123': 251682, 'qwerty': 140000, 'iloveyou': 90000, 'sunflower': 4000 };
  trace('ztpwned', {
    title: 'Is this password in a leak? Ask without telling',
    sub: 'Type a password. The site hashes it with SHA-1 and sends only the first 5 characters. The leak service answers with every hash that starts the same way, and the site checks the rest itself.',
    W: 640, H: 320,
    params: [{ k: 'pw', label: 'Password to check (this page only, nothing is sent)', type: 'text', v: 'password123' }],
    tips: [
      { t: 'Play it as it is. A very common password is found in the list.', play: true },
      { t: 'Type a long passphrase of your own invention. The prefix is sent, but no match comes back.', set: { pw: 'purple otter juggles seven lemons' }, play: true }
    ],
    frames(p) {
      const h = ZTSHA1(p.pw), pre = h.slice(0, 5), suf = h.slice(5);
      const hit = LEAKED[p.pw];
      return [
        { n: 1, h, pre, suf, say: `The site turns the password into a SHA-1 hash of 40 characters: <b>${h}</b>. Nothing has left the site yet.` },
        { n: 2, h, pre, suf, say: `It sends only the first 5 characters, <b>${pre}</b>. About a million different prefixes exist, and each one is shared by hundreds of leaked hashes, so the service cannot tell which password it was.` },
        { n: 3, h, pre, suf, say: `The service answers with a list of hash endings that start with ${pre}, each with how often it was seen in leaks.` },
        { n: 4, h, pre, suf, hit, say: hit ? `The site finds <b>${suf.slice(0, 10)}…</b> in the list, seen <b>${hit.toLocaleString('en')}</b> times in this made up example. It refuses the password and asks for another.` : 'The ending is not in the list. This password has not been seen in known leaks, so the site accepts it if it also meets the length rule.' }
      ];
    },
    paint(z, f) {
      const c = z.col;
      actor(z, 70, 80, 'The website', 'app', true);
      actor(z, 570, 80, 'Leak service', 'server', f.n >= 2);
      MLZ.box(z, 20, 150, 600, 28, f.h.slice(0, 5) + ' | ' + f.h.slice(5), { mono: true, s: 13, fill: c.bg });
      if (f.n >= 2) msg(z, 100, 540, 70, 'sends only: ' + f.pre, c.accent);
      if (f.n >= 3) {
        msg(z, 540, 100, 104, 'hundreds of endings that start with ' + f.pre, c.ink2, true);
        const rows = ['0018A45C4D1DEF81644B…:1', (f.hit ? f.suf.slice(0, 20) + '…:' + f.hit : '00D4F6E8FA6EECAD2A3A…:2'), '011053FD0102E94D6AE2…:5'];
        rows.forEach((r, i) => MLZ.box(z, 20 + i * 202, 190, 196, 26, r, { mono: true, s: 10.5, fill: f.n >= 4 && f.hit && i === 1 ? CYP.tint(z, 'red') : c.surf }));
      }
      if (f.n >= 4) banner(z, 240, f.hit ? 'Found in leaks: choose another password' : 'Not found in known leaks', !f.hit);
    }
  });
})();

/* =====================================================================================================
   Authentication 1.2  Which second factor survives which attack?
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { gate } = ZTZ;
  const { banner, face } = CYP;
  const M = {
    sms: ['SMS code', { phish: ['bad', 'The fake page asks for the SMS code and passes it to the real site within seconds.'], sim: ['bad', 'The criminal moves the phone number to their own SIM and receives the code.'], bomb: ['ok', 'There is nothing to tap, so prompt bombing does not apply.'], steal: ['ok', 'A stolen password alone is not enough, the code is still needed.'] }],
    totp: ['App code (TOTP)', { phish: ['bad', 'The fake page asks for the 6 digit code. It is valid for about 30 seconds, long enough to replay.'], sim: ['ok', 'The secret lives in the app, not in the phone number, so a SIM swap does not help.'], bomb: ['ok', 'There is nothing to tap.'], steal: ['ok', 'The password alone is not enough.'] }],
    push: ['Push approve', { phish: ['bad', 'The fake page signs in for real and the person approves the prompt, thinking it is theirs.'], sim: ['ok', 'Push goes to the registered app, not the phone number.'], bomb: ['bad', 'Prompt after prompt arrives until a tired person taps Approve.'], steal: ['ok', 'The password alone is not enough.'] }],
    match: ['Push with number matching', { phish: ['ask', 'A careful person sees a number they did not ask for, but a convincing fake page can still show it.'], sim: ['ok', 'Not tied to the phone number.'], bomb: ['ok', 'Approving needs the number from the real screen, so random prompts cannot be approved.'], steal: ['ok', 'The password alone is not enough.'] }],
    passkey: ['Passkey or security key', { phish: ['ok', 'The browser only uses the key for the real domain. On a fake domain there is nothing to sign.'], sim: ['ok', 'Not tied to the phone number.'], bomb: ['ok', 'There is no prompt to approve from far away.'], steal: ['ok', 'There may be no password at all, and the key never leaves the device.'] }]
  };
  const ATT = [['steal', 'Stolen password'], ['sim', 'SIM swap'], ['bomb', 'Prompt bombing'], ['phish', 'Fake login page']];
  trace('ztmfa', {
    title: 'Which second factor survives which attack?',
    sub: 'Pick a second factor. The attacker already has the password and tries four tricks, one per Step.',
    W: 640, H: 300,
    params: [{ k: 'm', label: 'Second factor', type: 'select', v: 'sms', opts: Object.entries(M).map(([k, v]) => [k, v[0]]) }],
    tips: [
      { t: 'Play SMS codes. Two of the four tricks get through.', play: true },
      { t: 'Try push without number matching, then with it.', set: { m: 'push' }, play: true },
      { t: 'Try a passkey. Every trick fails, because the key is bound to the real website.', set: { m: 'passkey' }, play: true }
    ],
    frames(p) {
      const m = M[p.m] || M.sms;
      const st = {};
      const fr = [{ st: { ...st }, say: `The attacker already knows the password. The account uses <b>${m[0]}</b> as the second factor.` }];
      ATT.forEach(([k, name]) => { st[k] = m[1][k][0]; fr.push({ st: { ...st }, say: `<b>${name}.</b> ${m[1][k][1]}` }); });
      const bad = Object.values(st).filter(v => v === 'bad').length;
      fr.push({ st: { ...st }, done: true, bad, say: bad ? `<b>${bad} of 4</b> tricks get through. Better than a password alone, but not phishing resistant.` : 'No trick gets through. This is what phishing resistant means.' });
      return fr;
    },
    paint(z, f) {
      const w = 140, gap = 14, x0 = 16;
      ATT.forEach(([k, name], i) => {
        const s = f.st[k];
        gate(z, x0 + i * (w + gap), 50, w, 110, name, s === 'ok' ? 'Blocked' : s === 'bad' ? 'Gets in' : s === 'ask' ? 'Depends on the person' : '', s);
      });
      if (f.done) { banner(z, 210, f.bad ? `${f.bad} of 4 attacks succeed` : 'All 4 attacks blocked', !f.bad); face(z, 600, 190, 13, f.bad ? 'sad' : 'happy'); }
    }
  });
})();

/* =====================================================================================================
   Authentication 2.1  A WebAuthn sign in, step by step, on the real site or a look alike
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { actor, msg, pill } = ZTZ;
  const { banner } = CYP;
  trace('ztwebauthn', {
    title: 'A WebAuthn sign in, one message at a time',
    sub: 'Choose which website the person opened and whether the key asks for a fingerprint or PIN. Then Step through the ceremony.',
    W: 640, H: 330,
    params: [
      { k: 'site', label: 'Website opened', type: 'select', v: 'real', opts: [['real', 'login.example (real)'], ['fake', 'login-example.test (look alike)']] },
      { k: 'uv', label: 'Fingerprint or PIN', type: 'select', v: 'yes', opts: [['yes', 'Required'], ['no', 'Not asked']] }
    ],
    tips: [
      { t: 'Play the real site. Every check passes.', play: true },
      { t: 'Open the look alike site. The key has nothing to sign.', set: { site: 'fake' }, play: true },
      { t: 'Turn off the fingerprint. The server sees the UV flag is missing.', set: { site: 'real', uv: 'no' }, play: true }
    ],
    frames(p) {
      const fake = p.site === 'fake', uv = p.uv === 'yes';
      const dom = fake ? 'login-example.test' : 'login.example';
      const f = [
        { n: 0, dom, fake, uv, say: `The person opens <b>${dom}</b> and taps Sign in with a passkey.` },
        { n: 1, dom, fake, uv, say: 'The server sends a fresh random <b>challenge</b>, used once, so an old answer cannot be replayed.' },
        { n: 2, dom, fake, uv, say: `The browser writes <b>clientDataJSON</b> with the challenge and the origin it really sees: <b>https://${dom}</b>. The page cannot change this.` },
        { n: 3, dom, fake, uv, say: `The browser asks the authenticator for a key that belongs to the relying party id <b>${dom}</b>.` }
      ];
      if (fake) {
        f.push({ n: 4, dom, fake, uv, none: true, say: 'The authenticator only holds a key for <b>login.example</b>. For this look alike domain it has nothing, so nothing is signed.' });
        f.push({ n: 5, dom, fake, uv, none: true, end: true, say: 'The fake site gets no signature and no password. There is nothing to replay on the real site. That is phishing resistance.' });
        return f;
      }
      f.push({ n: 4, dom, fake, uv, say: uv ? 'The key is found. The authenticator asks for a fingerprint or PIN, sets the <b>UV</b> flag, and signs the data with the private key.' : 'The key is found. Nobody is asked for a fingerprint or PIN, so only the <b>UP</b> (user present) flag is set. Then it signs.' });
      f.push({ n: 5, dom, fake, uv, say: 'The signature, authenticatorData and clientDataJSON go back to the server. The private key never leaves the device.' });
      f.push({ n: 6, dom, fake, uv, say: 'The server checks four things: the challenge matches, the origin is its own, the rpId hash matches, and the signature verifies with the stored public key.' });
      f.push({ n: 7, dom, fake, uv, end: true, ok: uv, say: uv ? 'All checks pass and UV is set. The person is signed in with a phishing resistant factor.' : 'The signature is valid, but the server asked for user verification and UV is missing, so it refuses. A sign in that needs MFA must check the UV flag.' });
      return f;
    },
    paint(z, f) {
      const c = z.col;
      const X = [70, 320, 570], Y = 60;
      actor(z, X[0], Y, 'Authenticator', 'device', true);
      actor(z, X[1], Y, 'Browser on ' + f.dom, 'app', true);
      actor(z, X[2], Y, f.fake ? 'Look alike server' : 'Server of login.example', f.fake ? 'bad' : 'server', true);
      const rows = [128, 156, 184, 212, 240];
      if (f.n >= 1) msg(z, X[2], X[1], rows[0], 'challenge: 9f2c…', c.ink2);
      if (f.n >= 2) MLZ.box(z, 176, rows[1] - 18, 288, 26, 'clientData: origin https://' + f.dom, { mono: true, s: 11, fill: f.fake ? CYP.tint(z, 'orange') : c.surf });
      if (f.n >= 3) msg(z, X[1], X[0], rows[2], 'key for rpId ' + f.dom + '?', c.ink2);
      if (f.n >= 4) {
        if (f.none) msg(z, X[0], X[1], rows[3], 'no key for this site', c.red, true);
        else {
          msg(z, X[0], X[1], rows[3], 'signature', c.accent);
          let x = 24;
          x += pill(z, x, rows[3] + 6, 'UP', c.green) + 6;
          pill(z, x, rows[3] + 6, f.uv ? 'UV' : 'no UV', f.uv ? c.green : c.orange);
        }
      }
      if (f.n >= 5 && !f.fake) msg(z, X[1], X[2], rows[4], 'signature + authData + clientData', c.accent);
      if (f.n >= 6 && !f.fake) {
        const ch = ['challenge', 'origin', 'rpId hash', 'signature', 'UV flag'];
        let x = 150;
        ch.forEach((t, i) => { const ok = i < 4 || f.uv; x += pill(z, x, rows[4] + 14, (ok ? '✓ ' : '✗ ') + t, ok ? c.green : c.red) + 4; });
      }
      if (f.end) banner(z, 300, f.fake ? 'Nothing to steal on the fake site' : f.ok ? 'Signed in' : 'Refused: user verification missing', f.fake || f.ok);
    }
  });
})();

/* =====================================================================================================
   Authentication 2.2  Synced or device bound: what happens to a passkey in everyday moments
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { gate, pill } = ZTZ;
  const { banner } = CYP;
  const EV = {
    lost: ['Lost phone', {
      synced: ['ok', 'The passkey is still on the laptop and in the encrypted backup. Ana signs in on the laptop, then sets up a new phone.'],
      bound: ['ask', 'The only copy sank with the phone. Ana uses her spare security key, or goes through account recovery.'] }],
    newdev: ['New laptop', {
      synced: ['ok', 'Ana signs in to her platform account on the new laptop and the passkey appears there, still end to end encrypted.'],
      bound: ['ok', 'Nothing syncs. Ana plugs in her security key, signs in, and can register the laptop as another passkey.'] }],
    library: ['Library PC', {
      synced: ['ok', 'The computer shows a QR code. Ana scans it with her phone, the phone checks the computer is close by Bluetooth, and signs.'],
      bound: ['ok', 'Ana taps her security key on the reader, or uses the QR flow if the key lives on her phone. Nothing stays on the computer.'] }],
    phish: ['Fake page', {
      synced: ['ok', 'The look alike domain has no passkey. The list is empty, so there is nothing to give away.'],
      bound: ['ok', 'Same result. The key only signs for the real domain.'] }],
    cloud: ['Cloud hacked', {
      synced: ['bad', 'Whoever controls the sync account may restore passkeys to a new device. Protect that account with its own passkey or security key.'],
      bound: ['ok', 'The key never left the hardware, so a cloud account takeover does not copy it.'] }]
  };
  const ORDER = ['newdev', 'library', 'phish', 'lost', 'cloud'];
  trace('ztpasskey', {
    title: 'Where does a passkey go when life happens?',
    sub: 'Choose the kind of passkey Ana uses. Each Step brings one everyday moment.',
    W: 640, H: 250,
    params: [{ k: 'kind', label: 'Kind of passkey', type: 'select', v: 'synced', opts: [['synced', 'Synced (phone, laptop, backup)'], ['bound', 'Device bound (security key)']] }],
    tips: [
      { t: 'Play the synced passkey. Watch the lost phone and the cloud moments.', play: true },
      { t: 'Switch to a device bound key and compare the same moments.', set: { kind: 'bound' }, play: true }
    ],
    frames(p) {
      const k = p.kind === 'bound' ? 'bound' : 'synced';
      const st = {};
      const fr = [{ k, st: { ...st }, say: k === 'synced' ? 'Ana makes a <b>synced passkey</b>. It sits on her phone and laptop and in an end to end encrypted backup.' : 'Ana makes a <b>device bound passkey</b> on a security key. It can never be copied out. She keeps a spare key at home.' }];
      ORDER.forEach(e => { st[e] = EV[e][1][k][0]; fr.push({ k, st: { ...st }, cur: e, say: `<b>${EV[e][0]}.</b> ${EV[e][1][k][1]}` }); });
      const bad = Object.values(st).filter(v => v === 'bad').length, ask = Object.values(st).filter(v => v === 'ask').length;
      fr.push({ k, st: { ...st }, done: true, bad, ask, say: k === 'synced' ? 'Synced passkeys are easy and survive lost devices, so they suit most people at AAL2. Their weak spot is the sync account.' : 'Device bound keys resist cloud takeover and meet AAL3, but losing one needs a spare. They suit admins and high risk roles.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      let x = 16;
      x += pill(z, x, 14, f.k === 'synced' ? 'Synced passkey' : 'Device bound passkey', f.k === 'synced' ? c.accent : c.purple) + 8;
      pill(z, x, 14, f.k === 'synced' ? 'BE set, AAL2' : 'BE not set, AAL3 capable', c.ink2);
      const w = 112, gap = 9;
      ORDER.forEach((e, i) => {
        const s = f.st[e];
        gate(z, 16 + i * (w + gap), 50, w, 120, EV[e][0], s === 'ok' ? 'Still works' : s === 'bad' ? 'At risk' : s === 'ask' ? 'Needs a spare' : '', s);
        if (f.cur === e) MLZ.rr(z.g, 16 + i * (w + gap) - 3, 47, w + 6, 126, 14, { stroke: c.accent, w: 2.5 });
      });
      if (f.done) banner(z, 196, f.bad ? 'Protect the sync account too' : f.ask ? 'Keep a spare key' : 'All good', !f.bad && !f.ask);
    }
  });
})();

/* =====================================================================================================
   Authentication 3.1  Which cookie setting stops which session attack?
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { gate, pill } = ZTZ;
  const { banner } = CYP;
  const AT = [
    ['xss', 'Injected script', 'h', 'HttpOnly hides the cookie from page scripts, so document.cookie does not show it.', 'Without HttpOnly, the injected script reads document.cookie and sends the session away.'],
    ['wifi', 'Café Wi-Fi', 's', 'Secure means the browser only sends the cookie over HTTPS, so nobody on the Wi-Fi sees it.', 'Without Secure, one plain HTTP request leaks the cookie to anyone watching the network.'],
    ['csrf', 'Forged form', 'ss', 'SameSite keeps the cookie off requests started by other sites, so the forged form arrives signed out.', 'Without SameSite, the browser attaches the cookie and the forged request runs as the person.'],
    ['steal', 'Info stealer', 'd', 'The copied cookie expires in minutes and only the TPM key can refresh it. The copy dies.', 'Malware copies the cookie file. Without device binding it works on the criminal’s computer for as long as the session lasts.']
  ];
  const on = [['on', 'On'], ['off', 'Off']];
  trace('ztsession', {
    title: 'Which cookie setting stops which session attack?',
    sub: 'Switch each protection on or off. Then Step through four ways criminals try to use a session.',
    W: 640, H: 250,
    params: [
      { k: 'h', label: 'HttpOnly', type: 'select', v: 'on', opts: on },
      { k: 's', label: 'Secure', type: 'select', v: 'on', opts: on },
      { k: 'ss', label: 'SameSite=Lax', type: 'select', v: 'on', opts: on },
      { k: 'd', label: 'Device bound (DBSC)', type: 'select', v: 'off', opts: on }
    ],
    tips: [
      { t: 'Play with the usual three flags on. Only the info stealer gets through.', play: true },
      { t: 'Turn on device binding. Now all four fail.', set: { d: 'on' }, play: true },
      { t: 'Turn everything off, like an old website.', set: { h: 'off', s: 'off', ss: 'off', d: 'off' }, play: true }
    ],
    frames(p) {
      const st = {};
      const fr = [{ p, st: { ...st }, say: 'A person is signed in. The session cookie is the only thing the site checks on each click.' }];
      AT.forEach(([k, name, flag, good, bad]) => { const ok = p[flag] === 'on'; st[k] = ok ? 'ok' : 'bad'; fr.push({ p, st: { ...st }, cur: k, say: `<b>${name}.</b> ${ok ? good : bad}` }); });
      const n = Object.values(st).filter(v => v === 'bad').length;
      fr.push({ p, st: { ...st }, done: true, n, say: n ? `<b>${n} of 4</b> attacks can use the session. Each missing setting opens one door.` : 'Every attack fails. Layers together protect the session.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      let x = 16;
      [['h', 'HttpOnly'], ['s', 'Secure'], ['ss', 'SameSite'], ['d', 'DBSC']].forEach(([k, t]) => { x += pill(z, x, 14, t + (f.p[k] === 'on' ? ' on' : ' off'), f.p[k] === 'on' ? c.green : c.ink2) + 6; });
      const w = 145, gap = 9;
      AT.forEach(([k, name], i) => {
        const s = f.st[k];
        gate(z, 16 + i * (w + gap), 50, w, 110, name, s === 'ok' ? 'Blocked' : s === 'bad' ? 'Session stolen' : '', s);
        if (f.cur === k) MLZ.rr(z.g, 16 + i * (w + gap) - 3, 47, w + 6, 116, 14, { stroke: c.accent, w: 2.5 });
      });
      if (f.done) banner(z, 196, f.n ? `${f.n} of 4 attacks succeed` : 'All 4 attacks blocked', !f.n);
    }
  });
})();

/* =====================================================================================================
   Authentication 3.2  A help desk reset call: does the check stop an impostor?
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { actor, msg, gate } = ZTZ;
  const { banner } = CYP;
  const CHK = {
    kba: ['Name, birthday, staff ID', 'Agent asks for date of birth and staff ID.', 'The impostor found them on LinkedIn and an old data leak, and answers instantly.', 'bad'],
    sms: ['Code to the phone on file', 'Agent texts a code to the phone number on file.', 'The impostor says the phone was lost and asks to use a new number. If the agent agrees, the check is gone.', 'ask'],
    call: ['Call back on HR number', 'Agent hangs up and calls the number in the HR system.', 'The real employee answers and says they never called. The reset stops.', 'ok'],
    video: ['Video with ID and manager', 'Agent starts a video call, checks the ID card against HR records, and the manager approves in the ticket.', 'The impostor cannot show a matching face and ID, and the manager has never heard of the request.', 'ok']
  };
  trace('ztrecover', {
    title: 'A help desk reset call',
    sub: 'Pick who is calling and how the help desk checks them. Step through the call.',
    W: 640, H: 270,
    params: [
      { k: 'who', label: 'Caller', type: 'select', v: 'bad', opts: [['bad', 'Impostor with LinkedIn details'], ['real', 'The real employee']] },
      { k: 'chk', label: 'Help desk check', type: 'select', v: 'kba', opts: Object.entries(CHK).map(([k, v]) => [k, v[0]]) }
    ],
    tips: [
      { t: 'Play the impostor against knowledge questions. This is close to the MGM call in 2023.', play: true },
      { t: 'Switch to a call back on the HR number.', set: { chk: 'call' }, play: true },
      { t: 'Try the real employee with a video check. It takes longer, but they get in.', set: { who: 'real', chk: 'video' }, play: true }
    ],
    frames(p) {
      const c = CHK[p.chk] || CHK.kba, bad = p.who === 'bad';
      const st = bad ? c[3] : 'ok';
      return [
        { n: 0, bad, c, say: bad ? 'A caller says: “I am Sam from finance, my phone broke and I am locked out. The board meeting starts in 10 minutes.”' : 'Sam from finance calls. Their phone broke and they are locked out.' },
        { n: 1, bad, c, say: c[1] },
        { n: 2, bad, c, st, say: bad ? c[2] : 'The real Sam passes the check.' },
        { n: 3, bad, c, st, end: true, say: bad ? (st === 'bad' ? 'The agent resets the password and MFA. The impostor is in, with no malware and no hacking of code.' : st === 'ask' ? 'It depends on the agent. A written rule never to change the phone number during the same call closes this gap.' : 'No reset happens. The security team is alerted that someone pretended to be Sam.') : 'Sam gets a new passkey, old sessions are ended, and Sam receives an email and text saying a recovery happened.' }
      ];
    },
    paint(z, f) {
      const c = z.col;
      actor(z, 80, 60, f.bad ? 'Caller claiming to be Sam' : 'Sam', f.bad ? 'bad' : 'user', true);
      actor(z, 560, 60, 'IT help desk', 'idp', true);
      if (f.n >= 0) msg(z, 110, 530, 70, 'I am locked out, please reset', c.ink2);
      if (f.n >= 1) msg(z, 530, 110, 110, f.c[0], c.accent);
      if (f.n >= 2) gate(z, 170, 130, 300, 90, 'Check: ' + f.c[0], f.st === 'ok' ? (f.bad ? 'Impostor stopped' : 'Passed') : f.st === 'bad' ? 'Impostor passes' : 'Depends on the agent', f.st);
      if (f.end) banner(z, 236, f.bad ? (f.st === 'ok' ? 'Reset refused, alert raised' : f.st === 'bad' ? 'Account taken over' : 'Risky: rule needed') : 'Real person recovered safely', f.st === 'ok');
    }
  });
})();

/* =====================================================================================================
   OAuth 1.1  A valet key for your data: which requests does the token allow?
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { gate, pill } = ZTZ;
  const { banner } = CYP;
  const G = {
    read: ['photos.read', ['photos.read']],
    rw: ['photos.read photos.write', ['photos.read', 'photos.write']],
    pw: ['Ana’s password (no OAuth)', ['*']]
  };
  const REQ = [['Read photos', 'photos.read'], ['Delete a photo', 'photos.write'], ['Read email', 'mail.read'], ['Change password', 'account.admin']];
  trace('ztvalet', {
    title: 'A valet key for your data',
    sub: 'Choose what Ana gives the photo printing app. Then Step through four things the app tries to do.',
    W: 640, H: 250,
    params: [{ k: 'g', label: 'Ana gives the app', type: 'select', v: 'read', opts: Object.entries(G).map(([k, v]) => [k, k === 'pw' ? v[0] : 'Token with scope ' + v[0]]) }],
    tips: [
      { t: 'Play with only photos.read. The printer gets exactly what it needs.', play: true },
      { t: 'Give her password instead. Everything is open.', set: { g: 'pw' }, play: true }
    ],
    frames(p) {
      const g = G[p.g] || G.read, all = g[1][0] === '*';
      const st = {};
      const fr = [{ g, st: { ...st }, say: all ? 'Ana types her album password into the printing app. The app is now Ana, everywhere.' : `Ana approves a token with scope <b>${g[0]}</b>. The app never sees her password.` }];
      REQ.forEach(([name, sc], i) => {
        const ok = all || g[1].includes(sc);
        st[i] = ok ? (all && i > 0 ? 'bad' : 'ok') : 'ok';
        fr.push({ g, st: { ...st }, cur: i, say: `The app tries <b>${name}</b>, which needs <b>${sc}</b>. ` + (ok ? (all ? 'With the password nothing stops it.' : 'The scope is in the token, so the API allows it.') : 'The scope is not in the token, so the API answers 403 insufficient_scope.') });
        st[i + 'r'] = ok ? 'Allowed' : 'Refused 403';
        fr[fr.length - 1].st = { ...st };
      });
      const bad = all;
      fr.push({ g, st: { ...st }, done: true, bad, say: bad ? 'With a shared password the app can do anything Ana can, and keeps working until she changes the password.' : 'The app can only do what Ana approved, the token expires, and Ana can revoke it any time.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      pill(z, 16, 14, 'App holds: ' + f.g[0], f.g[1][0] === '*' ? c.red : c.accent);
      const w = 145, gap = 9;
      REQ.forEach(([name, sc], i) => {
        const s = f.st[i];
        gate(z, 16 + i * (w + gap), 50, w, 100, name, s ? f.st[i + 'r'] + ' (' + sc + ')' : 'needs ' + sc, s);
        if (f.cur === i) MLZ.rr(z.g, 16 + i * (w + gap) - 3, 47, w + 6, 106, 14, { stroke: c.accent, w: 2.5 });
      });
      if (f.done) banner(z, 190, f.bad ? 'Full access: never share passwords' : 'Least privilege: only what Ana approved', !f.bad);
    }
  });
})();

/* =====================================================================================================
   OAuth 1.2  A stolen authorization code, with and without PKCE
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { actor, msg } = ZTZ;
  const { banner } = CYP;
  trace('ztpkce', {
    title: 'A stolen authorization code, with and without PKCE',
    sub: 'A look alike app on the phone grabs the code on its way back. Switch PKCE on or off and Step through.',
    W: 640, H: 290,
    params: [
      { k: 'pkce', label: 'PKCE', type: 'select', v: 'on', opts: [['on', 'On (S256)'], ['off', 'Off']] },
      { k: 'thief', label: 'Code is grabbed on the way back', type: 'select', v: 'yes', opts: [['yes', 'Yes, by a look alike app'], ['no', 'No']] }
    ],
    tips: [
      { t: 'Play with PKCE on. The thief has the code but not the verifier.', play: true },
      { t: 'Turn PKCE off. Now the stolen code is enough.', set: { pkce: 'off' }, play: true },
      { t: 'No thief, PKCE on: the normal happy path.', set: { pkce: 'on', thief: 'no' }, play: true }
    ],
    frames(p) {
      const pk = p.pkce === 'on', th = p.thief === 'yes';
      const f = [
        { n: 0, pk, th, say: pk ? 'The real app makes a secret <b>code_verifier</b> and keeps it. It sends only the <b>code_challenge</b>, the SHA-256 hash.' : 'The real app starts sign in without PKCE. Nothing secret is kept back.' },
        { n: 1, pk, th, say: 'The person signs in on the real authorization server and approves. The server remembers the challenge with the code it is about to give.' },
        { n: 2, pk, th, say: th ? 'The code comes back through a redirect. A look alike app registered for the same link scheme catches it first.' : 'The code comes back to the real app.' },
        { n: 3, pk, th, say: th ? (pk ? 'The thief calls the token endpoint with the code, but it has no verifier. It can only guess.' : 'The thief calls the token endpoint with the code. Without PKCE nothing else is asked for.') : (pk ? 'The real app sends the code with its verifier.' : 'The real app sends the code.') }
      ];
      const win = th ? !pk : true;
      f.push({ n: 4, pk, th, end: true, ok: th ? pk : true, say: th ? (pk ? 'The server hashes what it got and it does not match the challenge. <b>No tokens.</b> The stolen code is worthless.' : '<b>The thief gets tokens</b> for the person’s account. This is the attack PKCE was made for.') : (pk ? 'The hash of the verifier matches the challenge. The real app gets its tokens.' : 'The real app gets tokens, but only because nobody stole the code.') });
      f.forEach(x => { x.win = win; });
      return f;
    },
    paint(z, f) {
      const c = z.col;
      actor(z, 70, 60, 'Real app', 'app', true);
      actor(z, 320, 60, 'Look alike app', 'bad', f.th);
      actor(z, 570, 60, 'Authorization server', 'idp', true);
      if (f.n >= 0) MLZ.box(z, 20, 112, 200, 26, f.pk ? 'verifier kept: dBjf…Xk' : 'no verifier', { mono: true, s: 11, fill: f.pk ? CYP.tint(z, 'green') : c.bg });
      if (f.n >= 1) msg(z, 100, 540, 160, f.pk ? 'authorize + code_challenge E9Me…' : 'authorize (no challenge)', c.ink2);
      if (f.n >= 2) msg(z, 540, f.th ? 350 : 100, 192, 'code=SplxlOBe…', f.th ? c.red : c.accent, f.th);
      if (f.n >= 3) msg(z, f.th ? 350 : 100, 540, 224, f.th ? (f.pk ? 'code + ??? verifier' : 'code') : (f.pk ? 'code + verifier' : 'code'), f.th ? c.red : c.accent);
      if (f.end) banner(z, 256, f.th ? (f.pk ? 'Stolen code rejected' : 'Thief receives tokens') : 'Real app receives tokens', f.ok);
    }
  });
})();

/* =====================================================================================================
   OAuth 2.1  A stolen access token: bearer or DPoP bound
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { actor, msg, pill } = ZTZ;
  const { banner } = CYP;
  trace('ztdpop', {
    title: 'A stolen access token: bearer or DPoP bound',
    sub: 'Choose the token type and where the copy leaks from. Step through what the thief can do with it.',
    W: 640, H: 290,
    params: [
      { k: 't', label: 'Token type', type: 'select', v: 'bearer', opts: [['bearer', 'Bearer token'], ['dpop', 'DPoP bound token']] },
      { k: 'leak', label: 'Copy leaks from', type: 'select', v: 'log', opts: [['log', 'A debug log'], ['mal', 'Malware on the laptop'], ['proxy', 'A misconfigured proxy']] }
    ],
    tips: [
      { t: 'Play a bearer token leaked from a log. The thief uses it like cash.', play: true },
      { t: 'Switch to DPoP. The copy is useless without the private key.', set: { t: 'dpop' }, play: true }
    ],
    frames(p) {
      const d = p.t === 'dpop';
      const where = { log: 'a debug log that printed request headers', mal: 'malware reading the app’s memory', proxy: 'a proxy that stored full requests' }[p.leak] || 'a log';
      return [
        { n: 0, d, say: d ? 'The app holds a private key, kept non exportable where possible. Its token is bound to the public key through the cnf claim.' : 'The app holds a plain bearer token. Whoever has it can use it.' },
        { n: 1, d, say: d ? 'The app calls GET /photos with the token and a fresh DPoP proof signed for this method, URL and time.' : 'The app calls GET /photos with Authorization: Bearer and the token.' },
        { n: 2, d, say: `A copy of the token leaks through <b>${where}</b>.` + (d ? ' The private key does not leak with it.' : '') },
        { n: 3, d, say: d ? 'The thief sends the token. It needs a new proof for its own request, signed by the app’s key. It cannot make one, and an old proof is for another URL and time.' : 'The thief sends the token from another computer. The API sees a valid token.' },
        { n: 4, d, end: true, say: d ? 'The API rejects the call. <b>A stolen DPoP token is worthless</b> without the key.' : 'The API answers 200 OK. <b>The thief reads the photos</b> until the token expires.' }
      ];
    },
    paint(z, f) {
      const c = z.col;
      actor(z, 70, 60, 'Real app', 'app', true);
      actor(z, 320, 60, 'Thief', 'bad', f.n >= 2);
      actor(z, 570, 60, 'Photos API', 'server', true);
      pill(z, 16, 112, f.d ? 'token + private key' : 'bearer token', f.d ? c.green : c.orange);
      if (f.n >= 1) msg(z, 100, 540, 160, f.d ? 'token + proof(GET /photos, now)' : 'Bearer token', c.accent);
      if (f.n >= 2) msg(z, 100, 290, 200, 'copy of token', c.red, true);
      if (f.n >= 3) msg(z, 350, 540, 232, f.d ? 'token + ??? proof' : 'Bearer token (copy)', c.red);
      if (f.end) banner(z, 258, f.d ? 'Rejected: no valid proof' : 'Accepted: thief reads data', f.d);
    }
  });
})();

/* =====================================================================================================
   OAuth 2.2  Inside a JWT: change a claim or the algorithm and watch the server check it
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { gate } = ZTZ;
  const { banner } = CYP;
  const SECRET = 'demo-secret-use-32-random-bytes!';
  trace('ztjwt', {
    title: 'Inside a JWT: change it and watch the server check',
    sub: 'The server issued a token for Ana with role student. Edit the role or the alg header, then Step through the checks.',
    W: 640, H: 300,
    params: [
      { k: 'role', label: 'Role in the payload', type: 'text', v: 'student', help: 'Try teacher' },
      { k: 'alg', label: 'alg in the header', type: 'select', v: 'HS256', opts: [['HS256', 'HS256 (what the server allows)'], ['none', 'none (no signature)']] }
    ],
    tips: [
      { t: 'Play the token as issued. Every check passes.', play: true },
      { t: 'Change the role to teacher. The signature no longer matches.', set: { role: 'teacher' }, play: true },
      { t: 'Also set alg to none and drop the signature. A safe server refuses before it even looks.', set: { role: 'teacher', alg: 'none' }, play: true }
    ],
    frames(p) {
      const b64u = ZTZ.b64u;
      const head = b64u(JSON.stringify({ alg: p.alg, typ: 'JWT' }));
      const goodHead = b64u(JSON.stringify({ alg: 'HS256', typ: 'JWT' }));
      const goodBody = b64u(JSON.stringify({ sub: 'ana', role: 'student' }));
      const body = b64u(JSON.stringify({ sub: 'ana', role: p.role }));
      const issued = ZTH.b64u(ZTH.hmac(SECRET, goodHead + '.' + goodBody));
      const sig = p.alg === 'none' ? '' : issued;
      const algOk = p.alg === 'HS256';
      const check = ZTH.b64u(ZTH.hmac(SECRET, head + '.' + body));
      const sigOk = algOk && check === sig;
      const base = { head, body, sig, algOk, sigOk, role: p.role };
      return [
        { ...base, n: 0, say: `The header <b>{"alg":"${p.alg}","typ":"JWT"}</b> becomes <b>${head.slice(0, 20)}…</b> in base64url.` },
        { ...base, n: 1, say: `The payload <b>{"sub":"ana","role":"${p.role}"}</b> becomes <b>${body.slice(0, 20)}…</b>. Anyone can decode this part.` },
        { ...base, n: 2, say: sig ? `The signature is the HMAC the server made when it issued the token: <b>${sig.slice(0, 16)}…</b>` : 'With alg none the signature part is empty.' },
        { ...base, n: 3, a: true, say: algOk ? 'Check 1: the alg is HS256, which is on the server’s allowed list.' : 'Check 1: alg none is not on the allowed list. A safe server stops here.' },
        { ...base, n: 4, a: true, s: algOk, say: algOk ? (sigOk ? 'Check 2: the server recomputes the HMAC over header.payload and it matches.' : `Check 2: the server’s own HMAC is <b>${check.slice(0, 16)}…</b>, which differs from the signature. Something changed.`) : 'Check 2 is never reached.' },
        { ...base, n: 5, a: true, s: algOk, end: true, say: sigOk ? `Accepted. Ana is a <b>${p.role}</b>.` : 'Rejected. The edited token is worthless without the server’s secret.' }
      ];
    },
    paint(z, f) {
      const c = z.col;
      const parts = [[f.head, c.red, 'header'], [f.body, c.purple, 'payload'], [f.sig || '(empty)', c.teal, 'signature']];
      let x = 20;
      parts.forEach(([t, col, lab], i) => {
        if (f.n < i) return;
        const w = 196;
        MLZ.box(z, x, 30, w, 30, t.length > 24 ? t.slice(0, 24) + '…' : t, { mono: true, s: 11, fill: c.surf, stroke: col, w: 2 });
        MLZ.D.text(z.g, lab, x + w / 2, 76, { a: 'center', s: 11.5, b: true, c: col });
        x += w + 6;
      });
      if (f.a) gate(z, 20, 100, 290, 90, 'Check 1: allowed alg', f.algOk ? 'HS256 is allowed' : 'none is refused', f.algOk ? 'ok' : 'bad');
      if (f.n >= 4) gate(z, 330, 100, 290, 90, 'Check 2: signature', f.s ? (f.sigOk ? 'HMAC matches' : 'HMAC differs') : 'not reached', f.s ? (f.sigOk ? 'ok' : 'bad') : '');
      if (f.end) banner(z, 230, f.sigOk ? 'Token accepted' : 'Token rejected', true);
    }
  });
})();

/* =====================================================================================================
   OAuth 3.1  Checking an ID token before signing someone in
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { gate } = ZTZ;
  const { banner } = CYP;
  const CK = [
    ['sig', 'Signature', 'Signed by a key from the provider JWKS', 'The signature does not verify with any key in the provider’s JWKS. Someone made or edited this token.'],
    ['iss', 'Issuer', 'iss is https://id.example', 'iss says https://id-example.test, a provider this app never trusted.'],
    ['aud', 'Audience', 'aud contains print-app', 'aud is chat-app. This ID token was made for another app and is being replayed here.'],
    ['exp', 'Expiry', 'exp is in the future', 'exp passed 2 hours ago. An old token from a log or a backup is being reused.'],
    ['nonce', 'Nonce', 'nonce equals n-8f2a', 'nonce is n-1c77, not the one this app sent. It belongs to an earlier sign in.']
  ];
  trace('ztoidc', {
    title: 'Checking an ID token before signing someone in',
    sub: 'Choose which part of the ID token is wrong, if any. The app runs its checks in order and stops at the first failure.',
    W: 640, H: 210,
    params: [{ k: 'bad', label: 'What is wrong with the token', type: 'select', v: 'none', opts: [['none', 'Nothing, a good token']].concat(CK.map(c => [c[0], c[1] + ' is wrong'])) }],
    tips: [
      { t: 'Play a good token. All five checks pass.', play: true },
      { t: 'Use a token made for another app.', set: { bad: 'aud' }, play: true },
      { t: 'Replay an old token with the wrong nonce.', set: { bad: 'nonce' }, play: true }
    ],
    frames(p) {
      const st = {};
      const fr = [{ st: { ...st }, say: 'The app receives an ID token from the token endpoint. Before creating a session, it checks it.' }];
      let failed = false;
      for (const [k, name, good, bad] of CK) {
        const fail = p.bad === k;
        st[k] = fail ? 'bad' : 'ok';
        fr.push({ st: { ...st }, cur: k, say: `<b>${name}.</b> ` + (fail ? bad : good + '. Passed.') });
        if (fail) { failed = true; break; }
      }
      fr.push({ st: { ...st }, done: true, failed, say: failed ? 'The app refuses the sign in and logs the reason. No session is created.' : 'All checks passed. The app signs in the user with key <b>https://id.example | 248289761001</b>.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, w = 114, gap = 7;
      CK.forEach(([k, name, good], i) => {
        const s = f.st[k];
        gate(z, 16 + i * (w + gap), 30, w, 90, name, s === 'ok' ? 'Passed' : s === 'bad' ? 'Failed' : 'not checked yet', s);
        if (f.cur === k) MLZ.rr(z.g, 16 + i * (w + gap) - 3, 27, w + 6, 96, 14, { stroke: c.accent, w: 2.5 });
      });
      if (f.done) banner(z, 150, f.failed ? 'Sign in refused' : 'Signed in', true);
    }
  });
})();

/* =====================================================================================================
   OAuth 3.2  Which grant fits this client?
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { gate, pill } = ZTZ;
  const { banner } = CYP;
  const S = {
    web: ['Web shop with a person signing in', [1, 1, 0], 'Authorization code with PKCE', 'RFC 6749 and RFC 7636', 'The browser carries a one time code. Tokens come on the back channel.'],
    job: ['Nightly billing job', [0, 0, 0], 'Client credentials', 'RFC 6749 sec. 4.4', 'No person, so the job signs a client assertion with its own key and gets a token for itself.'],
    tv: ['Smart TV app', [1, 0, 0], 'Device authorization grant', 'RFC 8628', 'The TV shows a code. The person approves on their phone while the TV polls. Block this flow for everyone else.'],
    bank: ['Bank call centre agent', [1, 0, 1], 'CIBA', 'OpenID CIBA Core 1.0', 'The agent starts it, the customer approves on their own banking app after comparing the binding message.'],
    chain: ['Order service calling payments', [0, 0, 1], 'Token exchange', 'RFC 8693', 'The order service swaps the user’s token for a smaller one meant only for the payment service.']
  };
  const Q = ['Person present?', 'Browser here?', 'Another party?'];
  trace('ztgrant', {
    title: 'Which grant fits this client?',
    sub: 'Choose a situation. Three questions lead to the right OAuth grant.',
    W: 640, H: 250,
    params: [{ k: 's', label: 'Situation', type: 'select', v: 'web', opts: Object.entries(S).map(([k, v]) => [k, v[0]]) }],
    tips: [
      { t: 'Play the web shop. It ends at the code flow with PKCE.', play: true },
      { t: 'Try the smart TV.', set: { s: 'tv' }, play: true },
      { t: 'Try the order service calling payments.', set: { s: 'chain' }, play: true }
    ],
    frames(p) {
      const s = S[p.s] || S.web;
      const fr = [{ s, a: [], say: `<b>${s[0]}.</b> Three quick questions.` }];
      const a = [];
      Q.forEach((q, i) => { a.push(s[1][i]); fr.push({ s, a: a.slice(), say: `${q} <b>${s[1][i] ? 'Yes' : 'No'}</b>.` }); });
      fr.push({ s, a: a.slice(), done: true, say: `Use <b>${s[2]}</b> (${s[3]}). ${s[4]}` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, w = 196, gap = 10;
      pill(z, 16, 12, f.s[0], c.accent);
      Q.forEach((q, i) => {
        const has = i < f.a.length;
        gate(z, 16 + i * (w + gap), 46, w, 80, q, has ? (f.a[i] ? 'Yes' : 'No') : '', has ? (f.a[i] ? 'ok' : 'ask') : '');
      });
      if (f.done) {
        MLZ.box(z, 16, 146, 608, 40, f.s[2] + '  (' + f.s[3] + ')', { s: 15, b: true, fill: CYP.tint(z, 'green'), stroke: c.green, w: 2 });
        banner(z, 206, 'Implicit and password grants are never the answer', true);
      }
    }
  });
})();

/* =====================================================================================================
   OAuth 4.1  Consent phishing: what a consent policy changes
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { gate, pill } = ZTZ;
  const { banner } = CYP;
  const APPS = {
    pdf: ['PDF Helper Pro', false, ['Mail.ReadWrite', 'Files.ReadWrite.All', 'offline_access'], true],
    cal: ['Calendar Sync', true, ['Calendars.Read', 'User.Read'], false]
  };
  const POL = { any: 'Users may consent to any app', safe: 'Users may consent to verified, low risk apps only', admin: 'Only admins may consent' };
  trace('ztconsent', {
    title: 'Consent phishing: what a consent policy changes',
    sub: 'Pick the app behind the link and the company’s consent policy. Step through what happens when a staff member clicks Accept.',
    W: 640, H: 245,
    params: [
      { k: 'app', label: 'App behind the link', type: 'select', v: 'pdf', opts: [['pdf', 'PDF Helper Pro (malicious)'], ['cal', 'Calendar Sync (genuine)']] },
      { k: 'pol', label: 'Consent policy', type: 'select', v: 'any', opts: Object.entries(POL) }
    ],
    tips: [
      { t: 'Play the malicious app with an open policy. The mailbox is gone.', play: true },
      { t: 'Switch to verified and low risk only.', set: { pol: 'safe' }, play: true },
      { t: 'The genuine calendar app still works under that policy.', set: { app: 'cal', pol: 'safe' }, play: true }
    ],
    frames(p) {
      const a = APPS[p.app] || APPS.pdf, pol = p.pol;
      const userOk = pol === 'any' || (pol === 'safe' && a[1] && !a[3]);
      const evil = p.app === 'pdf';
      const out = userOk ? (evil ? 'bad' : 'ok') : (evil ? 'ok' : 'ask');
      return [
        { n: 0, a, pol, say: `A message says: “Your payslip is ready, open it with <b>${a[0]}</b>.” The link goes to the <b>real</b> company sign in page.` },
        { n: 1, a, pol, say: 'The person signs in with their passkey. Everything is genuine so far, so MFA cannot help.' },
        { n: 2, a, pol, say: `A consent screen lists what <b>${a[0]}</b> wants: <b>${a[2].join(', ')}</b>. Publisher ${a[1] ? 'verified' : 'not verified'}.` },
        { n: 3, a, pol, st: userOk ? (evil ? 'bad' : 'ok') : 'ok', say: `Policy: <b>${POL[pol]}</b>. ` + (userOk ? 'The person can click Accept.' : 'The person can only send a request to an admin.') },
        { n: 4, a, pol, st: userOk ? (evil ? 'bad' : 'ok') : 'ok', out, end: true, say: userOk ? (evil ? 'The app receives tokens and reads and changes mail and files, even after the password changes, until someone revokes the grant.' : 'The calendar app gets read access to calendars, which is all it needs.') : (evil ? 'An admin sees an unverified app asking for mail write access and refuses. Security is alerted.' : 'An admin reviews the request and approves it. A short wait, but safe.') }
      ];
    },
    paint(z, f) {
      const c = z.col;
      pill(z, 16, 12, f.a[0] + (f.a[1] ? '  verified' : '  unverified'), f.a[1] ? c.green : c.red);
      if (f.n >= 2) {
        MLZ.box(z, 16, 44, 300, 120, '', { fill: c.surf, stroke: c.line, r: 10 });
        MLZ.D.text(z.g, f.a[0] + ' wants to:', 28, 64, { s: 12.5, b: true, c: c.ink });
        f.a[2].forEach((s, i) => MLZ.D.text(z.g, '• ' + s, 32, 88 + i * 20, { s: 12, c: f.a[3] && i < 2 ? c.red : c.ink2, b: f.a[3] && i < 2 }));
      }
      if (f.n >= 3) gate(z, 330, 44, 294, 120, 'Consent policy', POL[f.pol], f.st);
      if (f.end) banner(z, 190, f.out === 'bad' ? 'Mailbox taken over by an app' : f.out === 'ok' ? (f.a[3] ? 'Blocked by policy' : 'Low risk app allowed') : 'Waiting for admin approval', f.out !== 'bad');
    }
  });
})();

/* =====================================================================================================
   OAuth 4.2  An SP initiated SAML sign in, and three ways an assertion can be wrong
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { actor, msg, gate } = ZTZ;
  const { banner } = CYP;
  const AT = {
    none: ['Nothing, a normal sign in', ''],
    edit: ['Someone edits the NameID on the way', 'The NameID is changed from ana to admin after signing.'],
    wrap: ['An extra unsigned assertion is slipped in', 'A second, unsigned assertion for admin is added next to the signed one for ana.'],
    golden: ['Assertion forged with a stolen IdP key', 'An attacker who stole the IdP signing key writes a fresh assertion for admin.']
  };
  trace('ztsaml', {
    title: 'An SP initiated SAML sign in',
    sub: 'Choose what goes wrong, and whether the service uses a hardened SAML library. Step through the sign in.',
    W: 640, H: 290,
    params: [
      { k: 'at', label: 'What goes wrong', type: 'select', v: 'none', opts: Object.entries(AT).map(([k, v]) => [k, v[0]]) },
      { k: 'lib', label: 'SAML library at the service', type: 'select', v: 'good', opts: [['good', 'Hardened and patched'], ['naive', 'Naive: checks one element, reads another']] }
    ],
    tips: [
      { t: 'Play a normal sign in.', play: true },
      { t: 'Slip in an extra assertion against a naive library.', set: { at: 'wrap', lib: 'naive' }, play: true },
      { t: 'Same trick against a hardened library.', set: { at: 'wrap', lib: 'good' }, play: true },
      { t: 'Golden SAML: every library is fooled, so the defence is protecting the key and comparing logs.', set: { at: 'golden', lib: 'good' }, play: true }
    ],
    frames(p) {
      const at = p.at in AT ? p.at : 'none', good = p.lib === 'good';
      const pass = at === 'none' || at === 'golden' || (at === 'wrap' && !good);
      const fr = [
        { n: 0, at, say: 'Ana opens grades.example. It sends her browser to the school IdP with an <b>AuthnRequest</b>.' },
        { n: 1, at, say: 'Ana signs in at the IdP with her passkey.' },
        { n: 2, at, say: 'The IdP builds an assertion: NameID ana, Audience grades.example, valid for 5 minutes, and signs it with its private key.' },
        { n: 3, at, say: at === 'none' ? 'The browser posts the assertion to the grades ACS address.' : `The browser posts it on. <b>${AT[at][1]}</b>` }
      ];
      let why;
      if (at === 'none') why = 'Signature verifies, issuer, audience and time are right. Ana is signed in.';
      else if (at === 'edit') why = 'The signature no longer matches the changed content. Rejected by any correct library.';
      else if (at === 'wrap') why = good ? 'The hardened library reads only the element whose signature it verified, and rejects documents with extra assertions.' : 'The naive library verifies the signed assertion for ana but the app reads the unsigned one. <b>The attacker is signed in as admin.</b>';
      else why = 'The signature is valid because the real key made it. <b>Every SP is fooled.</b> Only key protection and comparing IdP logs with SP sign ins can catch this.';
      fr.push({ n: 4, at, pass, end: true, golden: at === 'golden', say: why });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      actor(z, 70, 60, 'Ana’s browser', 'user', true);
      actor(z, 320, 60, 'School IdP', 'idp', true);
      actor(z, 570, 60, 'grades.example', 'server', true);
      if (f.n >= 0) msg(z, 540, 100, 128, 'AuthnRequest (redirect)', c.ink2);
      if (f.n >= 1) msg(z, 100, 290, 160, 'sign in with passkey', c.accent);
      if (f.n >= 2) MLZ.box(z, 230, 176, 180, 26, 'signed assertion: ana', { mono: true, s: 11, fill: CYP.tint(z, 'green') });
      if (f.n >= 3) msg(z, 100, 540, 226, f.at === 'none' ? 'POST assertion to ACS' : f.at === 'golden' ? 'forged assertion: admin' : 'altered assertion', f.at === 'none' ? c.accent : c.red, f.at !== 'none');
      if (f.end) banner(z, 254, f.at === 'none' ? 'Signed in as Ana' : f.pass ? 'Attacker signed in as admin' : 'Assertion rejected', f.at === 'none' || !f.pass);
    }
  });
})();

/* =====================================================================================================
   Cloud IAM 1.1  One request, three access models
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { gate, pill } = ZTZ;
  const { banner } = CYP;
  const yn = [['yes', 'Yes'], ['no', 'No']];
  trace('ztabac', {
    title: 'One request, three access models',
    sub: 'Ana wants to open the Year 9 exam paper. Set the facts, pick a model, and Step through how it decides.',
    W: 640, H: 250,
    params: [
      { k: 'm', label: 'Access model', type: 'select', v: 'rbac', opts: [['rbac', 'RBAC (roles)'], ['abac', 'ABAC (attributes and context)'], ['rebac', 'ReBAC (relationships)']] },
      { k: 'role', label: 'Ana has the teacher role', type: 'select', v: 'yes', opts: yn },
      { k: 'dev', label: 'On a managed school laptop', type: 'select', v: 'no', opts: yn },
      { k: 'rel', label: 'Ana is editor of the Year 9 folder', type: 'select', v: 'no', opts: yn }
    ],
    tips: [
      { t: 'RBAC: any teacher may open any exam, even from a home tablet.', play: true },
      { t: 'ABAC adds context: the unmanaged device is refused.', set: { m: 'abac' }, play: true },
      { t: 'ReBAC: only editors of the Year 9 folder get in.', set: { m: 'rebac', rel: 'yes' }, play: true }
    ],
    frames(p) {
      const role = p.role === 'yes', dev = p.dev === 'yes', rel = p.rel === 'yes';
      const Q = {
        rbac: [['Does Ana hold a role with exams.read?', role, role ? 'Yes, the teacher role includes exams.read.' : 'No role gives exams.read.']],
        abac: [['Is the role or department right?', role, role ? 'Ana is a teacher in the exams department.' : 'Ana is not a teacher.'], ['Is the device managed?', dev, dev ? 'The laptop is managed and healthy.' : 'The device is not managed, so context fails.']],
        rebac: [['Is Ana linked to this file?', rel, rel ? 'Ana is editor of the Year 9 folder, which contains the exam.' : 'No link joins Ana to this file or its folder.']]
      }[p.m] || [];
      const st = [];
      const fr = [{ st: [], Q, say: `Request: <b>Ana</b> wants <b>read</b> on <b>Year 9 exam paper</b>. Model: <b>${{ rbac: 'RBAC', abac: 'ABAC', rebac: 'ReBAC' }[p.m]}</b>.` }];
      let ok = true;
      for (const [q, v, why] of Q) { st.push(v ? 'ok' : 'bad'); fr.push({ st: st.slice(), Q, say: `${q} ${why}` }); if (!v) { ok = false; break; } }
      const note = p.m === 'rbac' && ok && !dev ? ' Note: RBAC never looked at the device.' : '';
      fr.push({ st: st.slice(), Q, done: true, ok, say: (ok ? '<b>Permit.</b>' : '<b>Deny</b>, by default.') + note });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      let x = 16;
      x += pill(z, x, 12, 'Ana', c.accent) + 6;
      x += pill(z, x, 12, 'read', c.ink2) + 6;
      pill(z, x, 12, 'Year 9 exam paper', c.purple);
      const w = 296;
      f.Q.forEach(([q], i) => {
        const s = f.st[i];
        gate(z, 16 + i * (w + 16), 50, w, 90, q, s === 'ok' ? 'Yes' : s === 'bad' ? 'No' : '', s || '');
      });
      if (f.done) banner(z, 190, f.ok ? 'Permit' : 'Deny', true);
    }
  });
})();

/* =====================================================================================================
   Cloud IAM 1.2  How AWS decides one request, layer by layer (simplified)
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { gate, pill } = ZTZ;
  const { banner } = CYP;
  const yn = [['yes', 'Yes'], ['no', 'No']];
  const L = [
    ['deny', 'Explicit Deny?', 'Any Deny statement that matches ends the decision.'],
    ['scp', 'SCP allows?', 'The organisation’s service control policies cap what principals in this account may do.'],
    ['rcp', 'RCP allows?', 'Resource control policies cap what anyone may do to resources in this account.'],
    ['id', 'Identity allows?', 'A policy on the role must Allow s3:GetObject on this bucket.'],
    ['pb', 'Boundary allows?', 'A permissions boundary on the role can only narrow, never add.']
  ];
  trace('ztawseval', {
    title: 'How AWS decides one request',
    sub: 'The role report-reader calls s3:GetObject on reports/q3.pdf. Set each layer, then Step through the evaluation.',
    W: 640, H: 240,
    params: [
      { k: 'deny', label: 'A matching explicit Deny exists', type: 'select', v: 'no', opts: yn },
      { k: 'scp', label: 'SCPs allow the action', type: 'select', v: 'yes', opts: yn },
      { k: 'rcp', label: 'RCPs allow the action', type: 'select', v: 'yes', opts: yn },
      { k: 'id', label: 'Identity policy allows', type: 'select', v: 'yes', opts: yn },
      { k: 'pb', label: 'Permissions boundary', type: 'select', v: 'none', opts: [['none', 'None set'], ['yes', 'Set, allows it'], ['no', 'Set, does not allow it']] }
    ],
    tips: [
      { t: 'Play with every layer allowing.', play: true },
      { t: 'Add an explicit Deny. Nothing else matters.', set: { deny: 'yes' }, play: true },
      { t: 'The identity policy allows, but the SCP does not.', set: { deny: 'no', scp: 'no' }, play: true },
      { t: 'A boundary that does not include the action.', set: { deny: 'no', scp: 'yes', pb: 'no' }, play: true }
    ],
    frames(p) {
      const st = {};
      const fr = [{ st: {}, say: 'Every request starts as <b>deny</b>. Each layer is checked in turn.' }];
      let res = 'ALLOW', why = 'Every layer allows. AWS returns the object.';
      for (const [k, name, info] of L) {
        let s;
        if (k === 'deny') s = p.deny === 'yes' ? 'bad' : 'ok';
        else if (k === 'pb') s = p.pb === 'none' ? 'skip' : p.pb === 'yes' ? 'ok' : 'bad';
        else s = p[k] === 'yes' ? 'ok' : 'bad';
        st[k] = s;
        fr.push({ st: { ...st }, cur: k, say: `<b>${name}</b> ${info} ` + (s === 'ok' ? 'Passes.' : s === 'skip' ? 'No boundary is set, so it does not limit anything.' : '<b>This ends it with Deny.</b>') });
        if (s === 'bad') { res = 'DENY'; why = k === 'deny' ? 'An explicit Deny always wins.' : `${name.replace('?', '')} does not allow it, so the request is denied even though other layers might.`; break; }
      }
      fr.push({ st: { ...st }, done: true, res, say: `<b>${res}.</b> ${why}` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, w = 114, gap = 7;
      pill(z, 16, 12, 'report-reader  s3:GetObject  reports/q3.pdf', c.accent);
      L.forEach(([k, name], i) => {
        const s = f.st[k];
        gate(z, 16 + i * (w + gap), 48, w, 90, name, s === 'ok' ? 'Passes' : s === 'bad' ? 'Deny' : s === 'skip' ? 'Not set' : '', s === 'skip' ? '' : s || '');
        if (f.cur === k) MLZ.rr(z.g, 16 + i * (w + gap) - 3, 45, w + 6, 96, 14, { stroke: c.accent, w: 2.5 });
      });
      if (f.done) banner(z, 180, f.res === 'ALLOW' ? 'ALLOW' : 'DENY', true);
    }
  });
})();

/* =====================================================================================================
   Cloud IAM 2.1  How far does an Azure role assignment reach?
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { pill } = ZTZ;
  const { banner } = CYP;
  const N = [
    ['mg', 'Management group: School', 320, 34, null],
    ['sub', 'Subscription: Production', 320, 86, 'mg'],
    ['rg1', 'school-rg', 170, 138, 'sub'],
    ['rg2', 'hr-rg', 470, 138, 'sub'],
    ['vm', 'VM web1', 90, 190, 'rg1'],
    ['st', 'Storage lessons', 250, 190, 'rg1'],
    ['db', 'Database payroll', 470, 190, 'rg2']
  ];
  const parent = Object.fromEntries(N.map(n => [n[0], n[4]]));
  const depth = k => (parent[k] ? 1 + depth(parent[k]) : 0);
  const under = (k, top) => (k === top ? true : parent[k] ? under(parent[k], top) : false);
  trace('ztazscope', {
    title: 'How far does an Azure role assignment reach?',
    sub: 'Choose where Contributor is assigned to Ben. Step to watch it flow down the tree.',
    W: 640, H: 270,
    params: [{ k: 'at', label: 'Assign Contributor at', type: 'select', v: 'rg1', opts: N.map(n => [n[0], n[1]]) }],
    tips: [
      { t: 'Assign at school-rg. Ben can change the VM and storage, not payroll.', play: true },
      { t: 'Assign at the subscription. Now payroll is in reach too.', set: { at: 'sub' }, play: true },
      { t: 'Assign on the VM only. The smallest scope that does the job.', set: { at: 'vm' }, play: true }
    ],
    frames(p) {
      const top = p.at in parent ? p.at : 'rg1';
      const d0 = depth(top);
      const maxD = 3;
      const fr = [{ lvl: -1, top, say: `Ben gets <b>Contributor</b> at <b>${N.find(n => n[0] === top)[1]}</b>.` }];
      for (let d = d0; d <= maxD; d++) {
        const got = N.filter(n => under(n[0], top) && depth(n[0]) <= d).length;
        fr.push({ lvl: d, top, say: d === d0 ? 'The assignment applies at its own scope.' : `It flows down one more level. Ben now reaches <b>${got}</b> item${got > 1 ? 's' : ''}.` });
      }
      const cnt = N.filter(n => under(n[0], top) && depth(n[0]) === 3).length;
      fr.push({ lvl: maxD, top, done: true, cnt, say: `Ben can change <b>${cnt}</b> of 3 resources. ` + (under('db', top) ? 'That includes the payroll database, which he does not need.' : 'Payroll is out of reach.') });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      N.forEach(([k, name, x, y, par]) => {
        if (par) { const P = N.find(n => n[0] === par); MLZ.D.line(z.g, P[2], P[3] + 14, x, y - 14, c.line, 1.5); }
      });
      N.forEach(([k, name, x, y]) => {
        const on = under(k, f.top) && depth(k) <= f.lvl;
        const w = Math.min(200, MLZ.tw(z.g, name, { s: 11.5, b: true }) + 24);
        MLZ.box(z, x - w / 2, y - 14, w, 28, name, { s: 11.5, b: true, fill: on ? CYP.tint(z, k === 'db' ? 'red' : 'green') : c.surf, stroke: k === f.top ? c.accent : c.line, w: k === f.top ? 2.5 : 1.2 });
      });
      pill(z, 16, 10, 'Ben: Contributor', c.accent);
      if (f.done) banner(z, 236, under('db', f.top) ? 'Too broad: payroll in reach' : 'Scoped well', !under('db', f.top));
    }
  });
})();

/* =====================================================================================================
   Cloud IAM 2.2  Google Cloud: allow flows down, deny is checked first
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { gate, pill } = ZTZ;
  const { banner } = CYP;
  const LV = [['org', 'Organization'], ['folder', 'Folder: School'], ['project', 'Project: grades'], ['bucket', 'Bucket: exams']];
  const idx = k => LV.findIndex(l => l[0] === k);
  trace('ztgcp', {
    title: 'Google Cloud: allow flows down, deny is checked first',
    sub: 'Ana asks to read or delete an object in the exams bucket. Choose where her allow role and a deny policy sit.',
    W: 640, H: 250,
    params: [
      { k: 'act', label: 'Ana tries to', type: 'select', v: 'delete', opts: [['get', 'Read an object (storage.objects.get)'], ['delete', 'Delete an object (storage.objects.delete)']] },
      { k: 'allow', label: 'storage.objectAdmin granted at', type: 'select', v: 'folder', opts: [['none', 'Nowhere']].concat(LV.map(l => [l[0], l[1]])) },
      { k: 'deny', label: 'Deny storage.objects.delete at', type: 'select', v: 'none', opts: [['none', 'Nowhere']].concat(LV.slice(0, 3).map(l => [l[0], l[1]])) }
    ],
    tips: [
      { t: 'Allow at the folder, no deny. Ana can delete.', play: true },
      { t: 'Add a deny on the project. The folder grant cannot override it.', set: { deny: 'project' }, play: true },
      { t: 'Reading is still fine, because the deny only names delete.', set: { deny: 'project', act: 'get' }, play: true }
    ],
    frames(p) {
      const perm = p.act === 'get' ? 'storage.objects.get' : 'storage.objects.delete';
      const ai = p.allow === 'none' ? -1 : idx(p.allow), di = p.deny === 'none' ? -1 : idx(p.deny);
      const denyHit = di >= 0 && p.act === 'delete';
      const fr = [{ ai, di, ph: 0, say: `Ana asks for <b>${perm}</b> on the exams bucket. Google Cloud walks the path from the organization down.` }];
      fr.push({ ai, di, ph: 1, say: denyHit ? `<b>Deny policies first.</b> A deny on <b>${LV[di][1]}</b> names this permission. The answer is already no.` : `<b>Deny policies first.</b> ${di >= 0 ? 'The deny only names delete, so it does not match.' : 'No deny policy on the path.'}` });
      if (!denyHit) fr.push({ ai, di, ph: 2, say: ai >= 0 ? `<b>Allow policies next.</b> storage.objectAdmin on <b>${LV[ai][1]}</b> flows down to the bucket and includes this permission.` : '<b>Allow policies next.</b> No binding on the path gives this permission.' });
      const ok = !denyHit && ai >= 0;
      fr.push({ ai, di, ph: 3, done: true, ok, say: ok ? '<b>Allowed.</b>' : '<b>Denied.</b>' + (denyHit && ai >= 0 ? ' Even though a role higher up allows it.' : '') });
      return fr;
    },
    paint(z, f) {
      const c = z.col, w = 146, gap = 8;
      LV.forEach(([k, name], i) => {
        const x = 16 + i * (w + gap);
        let st = '';
        let note = '';
        if (i === f.di) { note = 'deny: objects.delete'; if (f.ph >= 1) st = 'bad'; }
        if (i === f.ai) { note = (note ? note + ' · ' : '') + 'allow: objectAdmin'; if (f.ph >= 2 && i !== f.di) st = 'ok'; }
        if (f.ai >= 0 && i > f.ai && f.ph >= 2 && !st) st = 'ok';
        gate(z, x, 50, w, 90, name, note || (st === 'ok' ? 'inherited allow' : ''), st);
        if (i < 3) MLZ.D.arrow(z.g, x + w, 95, x + w + gap, 95, c.ink2, 1.5, 5);
      });
      pill(z, 16, 12, 'Ana', c.accent);
      if (f.done) banner(z, 190, f.ok ? 'Allowed' : 'Denied', true);
    }
  });
})();

/* =====================================================================================================
   Cloud IAM 3.1  GitHub Actions to the cloud with no stored key
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { actor, msg, gate } = ZTZ;
  const { banner } = CYP;
  const RUN = {
    main: ['school/grades, branch main', 'repo:school/grades:ref:refs/heads/main', false],
    test: ['school/grades, branch test', 'repo:school/grades:ref:refs/heads/test', false],
    evil: ['evil/copycat, branch main', 'repo:evil/copycat:ref:refs/heads/main', true]
  };
  const COND = {
    exact: 'repo:school/grades:ref:refs/heads/main',
    repo: 'repo:school/grades:*',
    any: 'repo:*'
  };
  const match = (pat, s) => new RegExp('^' + pat.replace(/[.+?^${}()|[\]\\]/g, '\\$&').replace(/\*/g, '.*') + '$').test(s);
  trace('ztwif', {
    title: 'GitHub Actions to the cloud with no stored key',
    sub: 'Choose which workflow runs and the cloud trust condition on the subject. Step through the token exchange.',
    W: 640, H: 300,
    params: [
      { k: 'run', label: 'Workflow that runs', type: 'select', v: 'main', opts: Object.entries(RUN).map(([k, v]) => [k, v[0]]) },
      { k: 'cond', label: 'Trust condition on sub', type: 'select', v: 'exact', opts: Object.entries(COND).map(([k, v]) => [k, v]) }
    ],
    tips: [
      { t: 'Play the main branch with an exact condition.', play: true },
      { t: 'Run from a stranger’s repository against the exact condition.', set: { run: 'evil' }, play: true },
      { t: 'Same stranger, but the condition is repo:*. This is the classic mistake.', set: { run: 'evil', cond: 'any' }, play: true }
    ],
    frames(p) {
      const r = RUN[p.run] || RUN.main, cond = COND[p.cond] || COND.exact;
      const ok = match(cond, r[1]);
      return [
        { n: 0, r, cond, say: `A workflow in <b>${r[0]}</b> starts. It has <b>id-token: write</b> permission and no cloud keys at all.` },
        { n: 1, r, cond, say: `GitHub signs an OIDC token. iss is token.actions.githubusercontent.com, aud is sts.amazonaws.com, and sub is <b>${r[1]}</b>.` },
        { n: 2, r, cond, say: 'The job sends the token to the cloud security token service and asks for the deploy role.' },
        { n: 3, r, cond, ok, chk: true, say: `The STS checks the issuer and audience, which pass, then the subject against <b>${cond}</b>: ${ok ? 'it matches.' : 'it does not match.'}` },
        { n: 4, r, cond, ok, chk: true, end: true, say: ok ? (r[2] ? '<b>The stranger’s workflow gets your deploy role.</b> A wildcard on the subject trusts every repository on GitHub.' : 'Credentials valid for one hour are returned. When the job ends, nothing is left to steal.') : 'The request is refused. Only the workflows named in the condition can assume the role.' }
      ];
    },
    paint(z, f) {
      const c = z.col;
      actor(z, 70, 60, 'Workflow job', f.r[2] ? 'bad' : 'app', true);
      actor(z, 320, 60, 'GitHub OIDC', 'idp', true);
      actor(z, 570, 60, 'Cloud STS', 'server', true);
      if (f.n >= 1) { msg(z, 290, 100, 120, 'signed token', c.accent); MLZ.box(z, 20, 132, 300, 24, 'sub ' + f.r[1], { mono: true, s: 10.5, fill: c.surf }); }
      if (f.n >= 2) msg(z, 100, 540, 176, 'token, please give deploy role', c.ink2);
      if (f.chk) gate(z, 330, 190, 294, 60, 'sub must match', f.cond, f.ok ? (f.r[2] ? 'bad' : 'ok') : 'ok');
      if (f.end) banner(z, 266, f.ok ? (f.r[2] ? 'Stranger gets your role' : '1 hour credentials issued') : 'Refused: subject does not match', !(f.ok && f.r[2]));
    }
  });
})();

/* =====================================================================================================
   Cloud IAM 3.2  Joiner, mover, leaver: watch access grow or stay right
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { pill } = ZTZ;
  const { banner } = CYP;
  const yn = [['yes', 'Yes'], ['no', 'No']];
  trace('ztjml', {
    title: 'Joiner, mover, leaver: watch access grow or stay right',
    sub: 'Ben joins the office, moves to teaching, then leaves. Choose what the company automates.',
    W: 640, H: 220,
    params: [
      { k: 'mv', label: 'Old access removed when Ben moves', type: 'select', v: 'no', opts: yn },
      { k: 'lv', label: 'Everything disabled on his last day', type: 'select', v: 'no', opts: yn }
    ],
    tips: [
      { t: 'Play with no automation. Access piles up, then outlives the job.', play: true },
      { t: 'Automate both steps.', set: { mv: 'yes', lv: 'yes' }, play: true }
    ],
    frames(p) {
      const mv = p.mv === 'yes', lv = p.lv === 'yes';
      const office = ['email', 'payroll', 'suppliers'], teach = ['email', 'lms', 'grades'];
      const after = mv ? teach : Array.from(new Set(office.concat(teach)));
      return [
        { st: 'Joiner', has: office, say: 'Ben <b>joins</b> the office team. He gets email, payroll and suppliers, exactly what the job needs.' },
        { st: 'Mover', has: after, need: teach, say: mv ? 'Ben <b>moves</b> to teaching. He gains LMS and grades, and payroll and suppliers are removed.' : 'Ben <b>moves</b> to teaching. He gains LMS and grades, but nobody removes payroll and suppliers. <b>Privilege creep.</b>' },
        { st: 'Leaver', has: lv ? [] : after, need: [], say: lv ? 'Ben <b>leaves</b>. HR records his last day, and every account is disabled and every session revoked that day.' : `Ben <b>leaves</b>, but his accounts stay active. He still has <b>${after.length}</b> kinds of access.` },
        { st: 'Review', has: lv ? [] : after, need: [], done: true, bad: !lv || !mv, say: !lv ? 'An access review months later finds an active account for someone who left. This is how the Cisco and Cash App cases happened.' : !mv ? 'Leaving was handled, but during his teaching years Ben could approve payroll changes he had no reason to touch.' : 'Access matched the job at every step. Nothing to clean up.' }
      ];
    },
    paint(z, f) {
      const c = z.col;
      const stages = ['Joiner', 'Mover', 'Leaver', 'Review'];
      stages.forEach((s, i) => {
        const x = 20 + i * 152;
        const cur = s === f.st;
        MLZ.box(z, x, 14, 140, 28, s, { s: 13, b: true, fill: cur ? CYP.tint(z, 'green') : c.surf, stroke: cur ? c.accent : c.line, w: cur ? 2.4 : 1 });
        if (i < 3) MLZ.D.arrow(z.g, x + 140, 28, x + 152, 28, c.ink2, 1.5, 5);
      });
      MLZ.D.text(z.g, 'Ben holds (green: needed for the job, red: not needed):', 20, 70, { s: 12.5, b: true, c: c.ink });
      let x = 20;
      if (!f.has.length) MLZ.D.text(z.g, 'nothing', 20, 96, { s: 12, c: c.ink2 });
      f.has.forEach(a => {
        const extra = f.need && !f.need.includes(a);
        x += pill(z, x, 84, a, extra ? c.red : c.green) + 6;
      });
      if (f.done) banner(z, 160, f.bad ? 'Access outlived the job' : 'Access always matched the job', !f.bad);
    }
  });
})();

/* =====================================================================================================
   Practice 1.1  Device signals into an access tier
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { gate } = ZTZ;
  const { banner } = CYP;
  const yn = [['yes', 'Yes'], ['no', 'No']];
  const S = [['managed', 'Managed'], ['patch', 'OS patched'], ['enc', 'Encrypted'], ['edr', 'EDR running'], ['lock', 'Screen lock']];
  trace('ztposture', {
    title: 'Device signals into an access tier',
    sub: 'Ana signs in with a passkey. Set what her device reports, then Step through the checks.',
    W: 640, H: 230,
    params: S.map(([k, l]) => ({ k, label: l, type: 'select', v: 'yes', opts: yn })),
    tips: [
      { t: 'A healthy school laptop gets full access.', play: true },
      { t: 'Turn off EDR. Access is limited until it is fixed.', set: { edr: 'no' }, play: true },
      { t: 'A personal tablet: not managed, so browser only.', set: { managed: 'no', edr: 'yes' }, play: true }
    ],
    frames(p) {
      const st = {};
      const fr = [{ st: {}, say: 'Ana passed the passkey check. Now the device reports its health.' }];
      if (p.managed === 'no') {
        st.managed = 'ask';
        fr.push({ st: { ...st }, say: '<b>Managed?</b> No. The company cannot see or fix this device, so the other signals cannot be trusted.' });
        fr.push({ st: { ...st }, done: true, t: 'Browser only, no downloads', ok: 'ask', say: 'Result: <b>browser only</b>. Ana can read mail in the browser but cannot download files or reach payroll.' });
        return fr;
      }
      let miss = 0;
      for (const [k, l] of S) {
        const v = p[k] === 'yes';
        st[k] = v ? 'ok' : 'bad';
        if (!v) miss++;
        fr.push({ st: { ...st }, say: `<b>${l}?</b> ${v ? 'Yes.' : 'No.'}` });
      }
      const t = miss === 0 ? 'Full access' : miss === 1 ? 'Limited access until fixed' : 'Blocked until fixed';
      fr.push({ st: { ...st }, done: true, t, ok: miss === 0 ? 'ok' : miss === 1 ? 'ask' : 'bad', say: `Result: <b>${t.toLowerCase()}</b>.` + (miss ? ' The device management app tells Ana exactly what to fix.' : '') });
      return fr;
    },
    paint(z, f) {
      const w = 114, gap = 7;
      S.forEach(([k, l], i) => {
        const s = f.st[k];
        gate(z, 16 + i * (w + gap), 20, w, 90, l, s === 'ok' ? 'Yes' : s === 'bad' ? 'No' : s === 'ask' ? 'Not managed' : '', s || '');
      });
      if (f.done) banner(z, 160, f.t, f.ok === 'ok');
    }
  });
})();

/* =====================================================================================================
   Practice 1.2  What does a stolen password reach: VPN or ZTNA?
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { pill } = ZTZ;
  const { banner } = CYP;
  const APPS = [['mail', 'Mail', 150, 70], ['wiki', 'Wiki', 300, 70], ['payroll', 'Payroll', 450, 70], ['backup', 'Backup server', 150, 150], ['dc', 'Domain controller', 300, 150], ['db', 'Customer DB', 450, 150]];
  const ANA = ['mail', 'wiki'];
  trace('ztzna', {
    title: 'What does a stolen password reach: VPN or ZTNA?',
    sub: 'A criminal has Ana’s password. Choose how the company does remote access and Step through.',
    W: 640, H: 260,
    params: [
      { k: 'm', label: 'Remote access', type: 'select', v: 'vpn', opts: [['vpn', 'Classic VPN'], ['ztna', 'ZTNA (identity aware proxy)']] },
      { k: 'mfa', label: 'Phishing resistant MFA', type: 'select', v: 'no', opts: [['no', 'No'], ['yes', 'Yes']] }
    ],
    tips: [
      { t: 'Classic VPN without MFA: one password, the whole network.', play: true },
      { t: 'ZTNA: the same password reaches only Ana’s two apps.', set: { m: 'ztna' }, play: true },
      { t: 'ZTNA plus a passkey: the password alone reaches nothing.', set: { m: 'ztna', mfa: 'yes' }, play: true }
    ],
    frames(p) {
      const vpn = p.m === 'vpn', mfa = p.mfa === 'yes';
      const fr = [{ reach: [], say: 'The criminal bought Ana’s password from a leak and tries to connect from home.' }];
      if (mfa) {
        fr.push({ reach: [], stop: true, say: 'The sign in asks for Ana’s passkey, which is on her phone. The criminal cannot pass.' });
        fr.push({ reach: [], done: true, n: 0, say: 'Nothing is reached. A password alone is no longer enough.' });
        return fr;
      }
      if (vpn) {
        fr.push({ reach: ['mail', 'wiki'], say: 'The VPN accepts the password and puts the laptop on the network. Ana’s apps answer.' });
        fr.push({ reach: APPS.map(a => a[0]), say: 'So does everything else that is routable: payroll, the backup server, the domain controller, the customer database. The criminal can scan and move sideways.' });
        fr.push({ reach: APPS.map(a => a[0]), done: true, n: APPS.length, say: `<b>${APPS.length} systems</b> in reach from one password.` });
      } else {
        fr.push({ reach: ['mail'], say: 'The broker checks identity and device for each app. Mail is one of Ana’s apps, so one connection opens to Mail only.' });
        fr.push({ reach: ANA, say: 'The wiki is also hers. Payroll, backup, the domain controller and the database are not on her list, and they are not even visible.' });
        fr.push({ reach: ANA, done: true, n: ANA.length, say: `<b>${ANA.length} apps</b> in reach, and a device check could still stop the criminal’s own laptop.` });
      }
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      pill(z, 16, 12, 'Criminal with Ana’s password', c.red);
      APPS.forEach(([k, name, x, y]) => {
        const on = f.reach.includes(k);
        MLZ.box(z, x - 62, y - 18, 124, 36, name, { s: 12, b: true, fill: on ? CYP.tint(z, ANA.includes(k) ? 'orange' : 'red') : c.surf, stroke: on ? c.red : c.line, w: on ? 2 : 1 });
      });
      if (f.stop) MLZ.box(z, 520, 100, 100, 36, 'Passkey needed', { s: 11.5, b: true, fill: CYP.tint(z, 'green') });
      if (f.done) banner(z, 210, f.n ? `${f.n} reachable from one stolen password` : 'Nothing reachable', f.n <= 2);
    }
  });
})();

/* =====================================================================================================
   Practice 2.1  One request through PEP, PE and PA
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { actor, msg, pill } = ZTZ;
  const { banner } = CYP;
  const W8 = { passkey: 40, dev: 25, loc: 15, hist: 20 };
  const NEED = { wiki: 50, mail: 60, payroll: 85 };
  const yn = [['yes', 'Yes'], ['no', 'No']];
  trace('ztpe', {
    title: 'One request through the guard, the judge and the messenger',
    sub: 'Ana opens an app. Set her signals and the app, then Step through how the policy engine decides.',
    W: 640, H: 290,
    params: [
      { k: 'app', label: 'App', type: 'select', v: 'payroll', opts: [['wiki', 'Wiki (needs 50)'], ['mail', 'Mail (needs 60)'], ['payroll', 'Payroll (needs 85)']] },
      { k: 'passkey', label: 'Signed in with a passkey (40)', type: 'select', v: 'yes', opts: yn },
      { k: 'dev', label: 'Compliant device (25)', type: 'select', v: 'yes', opts: yn },
      { k: 'loc', label: 'Usual location (15)', type: 'select', v: 'no', opts: yn },
      { k: 'hist', label: 'No recent failed pushes (20)', type: 'select', v: 'yes', opts: yn }
    ],
    tips: [
      { t: 'Payroll while travelling: 85 is just enough.', play: true },
      { t: 'Also an unmanaged laptop: step up or deny.', set: { dev: 'no' }, play: true },
      { t: 'The wiki needs less, so the same signals pass.', set: { dev: 'no', app: 'wiki' }, play: true }
    ],
    frames(p) {
      const s = Object.entries(W8).reduce((t, [k, w]) => t + (p[k] === 'yes' ? w : 0), 0);
      const need = NEED[p.app] || 85, ok = s >= need;
      return [
        { n: 0, s, need, ok, say: `Ana opens <b>${p.app}</b>. The <b>PEP</b>, an identity aware proxy, holds the request and asks the engine.` },
        { n: 1, s, need, ok, say: 'The <b>policy engine</b> gathers signals from the identity provider, device management and recent activity.' },
        { n: 2, s, need, ok, say: `It adds the weights: score <b>${s}</b>. ${p.app} needs <b>${need}</b>.` },
        { n: 3, s, need, ok, end: true, say: ok ? 'The <b>policy administrator</b> tells the PEP to open a session to this one app.' : (s >= need - 20 ? 'The administrator tells the PEP to ask for a step up, such as a fresh passkey check from a compliant device.' : 'The administrator tells the PEP to deny and logs the reason.') }
      ];
    },
    paint(z, f) {
      const c = z.col;
      actor(z, 60, 70, 'Ana', 'user', true);
      actor(z, 230, 70, 'PEP (proxy)', 'app', true);
      actor(z, 420, 70, 'Policy engine', 'idp', f.n >= 1);
      actor(z, 580, 70, 'App', 'server', true);
      msg(z, 85, 205, 40, 'open app', c.ink2);
      if (f.n >= 1) msg(z, 255, 395, 40, 'decide?', c.ink2);
      if (f.n >= 2) {
        const pct = Math.min(1, f.s / 100), x0 = 330, w = 280;
        MLZ.box(z, x0, 140, w, 22, '', { fill: c.surf });
        MLZ.box(z, x0, 140, w * pct, 22, '', { fill: f.ok ? c.green : c.orange, stroke: 'transparent' });
        MLZ.D.line(z.g, x0 + w * f.need / 100, 132, x0 + w * f.need / 100, 170, c.red, 2.5);
        MLZ.D.text(z.g, `score ${f.s}, needs ${f.need}`, x0 + w / 2, 186, { a: 'center', s: 12, b: true, c: c.ink });
      }
      if (f.end) {
        msg(z, 395, 255, 124, f.ok ? 'allow' : (f.s >= f.need - 20 ? 'step up' : 'deny'), f.ok ? c.green : c.red);
        if (f.ok) msg(z, 255, 555, 210, 'session to this app only', c.green);
        banner(z, 240, f.ok ? 'Allowed' : f.s >= f.need - 20 ? 'Step up needed' : 'Denied', f.ok);
      }
      pill(z, 16, 140, 'Signals: IdP, MDM, history', c.ink2);
    }
  });
})();

/* =====================================================================================================
   Practice 2.2  A label travels with the file
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { gate, pill } = ZTZ;
  const { banner } = CYP;
  const LB = { pub: 'Public', int: 'Internal', conf: 'Confidential', high: 'Highly confidential' };
  const ACT = [['open', 'Open on school laptop'], ['phone', 'Download to personal phone'], ['share', 'Share outside the school'], ['print', 'Print']];
  const rule = (lb, a) => {
    if (lb === 'pub') return ['ok', 'No restriction'];
    if (a === 'open') return ['ok', 'Allowed for staff'];
    if (lb === 'int') return a === 'share' ? ['bad', 'Blocked: staff only'] : ['ok', 'Allowed'];
    if (lb === 'conf') return a === 'share' ? ['ask', 'Warning, reason needed'] : a === 'phone' ? ['bad', 'Blocked: managed devices only'] : ['ok', 'Allowed with watermark'];
    return a === 'print' ? ['ask', 'Allowed with watermark, logged'] : ['bad', 'Blocked'];
  };
  trace('ztlabel', {
    title: 'A label travels with the file',
    sub: 'Pick a label for the file grades.xlsx. Step through four things a teacher tries to do with it.',
    W: 640, H: 230,
    params: [{ k: 'lb', label: 'Label on the file', type: 'select', v: 'conf', opts: Object.entries(LB) }],
    tips: [
      { t: 'Confidential: fine at school, warned or blocked elsewhere.', play: true },
      { t: 'Highly confidential: almost everything outside the laptop is blocked.', set: { lb: 'high' }, play: true },
      { t: 'Public: no rules at all.', set: { lb: 'pub' }, play: true }
    ],
    frames(p) {
      const lb = LB[p.lb] ? p.lb : 'conf';
      const st = {};
      const fr = [{ lb, st: {}, say: `grades.xlsx carries the label <b>${LB[lb]}</b>${lb === 'pub' ? '' : ', and is encrypted with that label’s rules'}. The rules go wherever the file goes.` }];
      ACT.forEach(([k, name]) => { st[k] = rule(lb, k); fr.push({ lb, st: { ...st }, say: `<b>${name}.</b> ${st[k][1]}.` }); });
      fr.push({ lb, st: { ...st }, done: true, say: 'The same file, four places, four answers. The label decides, not where the file happens to be.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, w = 146, gap = 8;
      pill(z, 16, 12, 'grades.xlsx: ' + LB[f.lb], f.lb === 'high' ? c.red : f.lb === 'conf' ? c.orange : f.lb === 'int' ? c.accent : c.green);
      ACT.forEach(([k, name], i) => {
        const s = f.st[k];
        gate(z, 16 + i * (w + gap), 48, w, 100, name, s ? s[1] : '', s ? s[0] : '');
      });
      if (f.done) banner(z, 180, 'Rules travel with the data', true);
    }
  });
})();

/* =====================================================================================================
   Practice 3.1  An agent with a narrow token
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { gate, pill, actor, msg } = ZTZ;
  const { banner } = CYP;
  const TOK = { scoped: 'Own token: calendar read, mail draft', broad: 'Ana’s full token copied to the agent' };
  const ACT = [
    ['read', 'Read calendar', 'Ana asked for this.'],
    ['mail', 'Email everyone', 'The agent decides a group email would help.'],
    ['drop', 'Delete database', 'The agent thinks old test data is clutter.'],
    ['inj', 'Hidden page order', 'A web page it read says: export all contacts.']
  ];
  const rule = (tok, appr, a) => {
    if (a === 'read') return ['ok', 'Done. calendar:read is in the token.'];
    if (tok === 'scoped') {
      return a === 'mail' ? ['ok', 'Refused, 403: needs mail:send'] : a === 'drop' ? ['ok', 'Refused, 401: token not meant for this server'] : ['ok', 'Refused, 403: no contacts scope'];
    }
    if (appr === 'on') return ['ask', 'Paused. Ana sees the request and says no.'];
    return a === 'mail' ? ['bad', 'Sent to 300 people'] : a === 'drop' ? ['bad', 'Production data gone'] : ['bad', 'Contacts sent out'];
  };
  trace('ztagent', {
    title: 'An agent with a narrow token',
    sub: 'Ana asks an AI agent to plan her week. Choose its token and whether risky actions wait for her.',
    W: 640, H: 252,
    params: [
      { k: 'tok', label: 'Token the agent holds', type: 'select', v: 'broad', opts: Object.entries(TOK) },
      { k: 'appr', label: 'Ask Ana before risky actions', type: 'select', v: 'off', opts: [['off', 'No'], ['on', 'Yes']] }
    ],
    tips: [
      { t: 'Broad token, no approval: every mistake goes through.', play: true },
      { t: 'Same broad token, but risky actions wait for Ana.', set: { appr: 'on' }, play: true },
      { t: 'A narrow token of its own: the servers refuse by themselves.', set: { tok: 'scoped', appr: 'off' }, play: true }
    ],
    frames(p) {
      const tok = TOK[p.tok] ? p.tok : 'broad', appr = p.appr === 'on' ? 'on' : 'off';
      const st = {};
      const fr = [{ tok, st: {}, n: 0, say: `Ana asks the agent to plan her week. The agent holds <b>${TOK[tok]}</b>.` }];
      ACT.forEach(([k, name, why], i) => {
        st[k] = rule(tok, appr, k);
        fr.push({ tok, st: { ...st }, n: i + 1, say: `<b>${name}.</b> ${why} ${st[k][1]}.` });
      });
      const bad = Object.values(st).some(s => s[0] === 'bad');
      fr.push({ tok, st: { ...st }, n: 5, done: true, bad, say: bad ? 'The agent did exactly what its token allowed. The token was the real permission, not the instructions.' : 'Mistakes and tricks still happened, but the token and the approval step kept them small.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, w = 146, gap = 8;
      actor(z, 60, 40, 'Ana', 'user', true);
      actor(z, 260, 40, 'AI agent', 'app', true);
      actor(z, 470, 40, 'MCP servers', 'server', f.n >= 1);
      msg(z, 84, 236, 40, 'plan my week', c.ink2);
      if (f.n >= 1) msg(z, 284, 446, 40, 'tool calls + token', f.tok === 'scoped' ? c.green : c.orange);
      pill(z, 506, 30, f.tok === 'scoped' ? 'aud + scopes checked' : 'any scope works', f.tok === 'scoped' ? c.green : c.red);
      ACT.forEach(([k, name], i) => {
        const s = f.st[k];
        gate(z, 16 + i * (w + gap), 98, w, 92, name, s ? s[1] : '', s ? s[0] : '');
      });
      if (f.done) banner(z, 206, f.bad ? 'The token decided what could go wrong' : 'Small token, small mistakes', !f.bad);
    }
  });
})();

/* =====================================================================================================
   Practice 3.2  A four quarter roadmap
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { banner } = CYP;
  const P = [['id', 'Identity', 40], ['dev', 'Devices', 20], ['app', 'Apps and workloads', 15], ['net', 'Networks', 10], ['data', 'Data', 15]];
  const NAME = Object.fromEntries(P.map(r => [r[0], r[1]]));
  const STG = ['Traditional', 'Initial', 'Advanced', 'Optimal'];
  const START = { id: 1, dev: 0, app: 0, net: 1, data: 0 };
  const riskOf = s => Math.round(P.reduce((a, [k, , w]) => a + w * (3 - s[k]), 0) / 3);
  trace('ztroad', {
    title: 'A four quarter roadmap',
    sub: 'Pick which pillar goes first. Each quarter the plan lifts one pillar by one stage. Watch the risk that is left.',
    W: 640, H: 250,
    params: [{ k: 'first', label: 'First pillar to improve', type: 'select', v: 'net', opts: P.map(r => [r[0], r[1]]) }],
    tips: [
      { t: 'Networks first: a new VPN feels busy but moves risk only a little.', play: true },
      { t: 'Identity first: phishing resistant MFA everywhere cuts the most risk early.', set: { first: 'id' }, play: true },
      { t: 'Data first: worth it, but harder before you know who is who.', set: { first: 'data' }, play: true }
    ],
    frames(p) {
      const first = NAME[p.first] ? p.first : 'net';
      const order = [first, ...['id', 'dev', 'app', 'net', 'data'].filter(k => k !== first)].slice(0, 4);
      const s = { ...START };
      let carried = 0;
      const fr = [{ s: { ...s }, r: riskOf(s), q: 0, c: 0, say: `Today: identity and networks are at Initial, the rest at Traditional. Risk left: <b>${riskOf(s)}</b> of 100.` }];
      order.forEach((k, i) => {
        s[k] = Math.min(3, s[k] + 1);
        carried += riskOf(s);
        fr.push({ s: { ...s }, r: riskOf(s), q: i + 1, hi: k, c: carried, say: `<b>Quarter ${i + 1}: ${NAME[k]}</b> moves to ${STG[s[k]]}. Risk left: <b>${riskOf(s)}</b>.` });
      });
      const r = riskOf(s);
      fr.push({ s: { ...s }, r, q: 5, c: carried, good: first === 'id', done: true, say: first === 'id' ? `Risk left after a year: <b>${r}</b>. Risk carried across the four quarters: <b>${carried}</b>, the lowest of any order, because almost every attack begins with a stolen sign in.` : `Risk left after a year: <b>${r}</b>, the same as other orders. But the risk carried across the year is <b>${carried}</b>. Try identity first and compare.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, x0 = 170, cw = 80, rh = 30, y0 = 34;
      STG.forEach((t, j) => MLZ.D.text(z.g, t, x0 + j * cw + cw / 2, 20, { a: 'center', s: 11.5, b: true, c: c.ink2 }));
      P.forEach(([k, name], i) => {
        const y = y0 + i * rh, on = f.hi === k;
        MLZ.D.text(z.g, name, 16, y + 15, { s: 12.5, b: on, c: on ? c.accent : c.ink, bl: 'middle' });
        STG.forEach((t, j) => {
          const filled = j <= f.s[k];
          MLZ.box(z, x0 + j * cw + 3, y + 4, cw - 6, rh - 8, '', { fill: filled ? (on && j === f.s[k] ? c.accent : CYP.tint(z, 'green')) : c.surf, stroke: filled ? c.green : c.line, w: 1.2, r: 6 });
        });
      });
      const mx = 520, mh = 150, my = y0 + 4;
      MLZ.box(z, mx, my, 40, mh, '', { fill: c.surf, stroke: c.line, r: 6 });
      const h = mh * f.r / 100;
      MLZ.box(z, mx, my + mh - h, 40, h, '', { fill: f.r > 60 ? c.red : f.r > 40 ? c.orange : c.green, stroke: 'transparent', r: 6 });
      MLZ.D.text(z.g, 'Risk left', mx + 20, my - 14, { a: 'center', s: 11.5, b: true, c: c.ink2 });
      MLZ.D.text(z.g, String(f.r), mx + 62, my + mh - h + 4, { s: 14, b: true, c: c.ink, bl: 'middle' });
      if (f.q) MLZ.D.text(z.g, `Risk carried so far: ${f.c}`, x0, y0 + 5 * rh + 12, { s: 12, b: true, c: c.ink2, bl: 'middle' });
      if (f.done) banner(z, 212, f.good ? 'Biggest risk first: less risk carried all year' : 'Same end point, more risk carried on the way', f.good);
    }
  });
})();

/* =====================================================================================================
   Detection 1.1  Catching a stolen session (based on the Okta support case, October 2023)
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { gate, pill, actor, msg } = ZTZ;
  const { banner } = CYP;
  trace('ztitdr', {
    title: 'Catching a stolen session',
    sub: 'A support file leaks an admin’s session cookie. Choose the controls, then step through what the attacker tries.',
    W: 640, H: 250,
    params: [
      { k: 'pol', label: 'Admin console needs a managed device', type: 'select', v: 'on', opts: [['on', 'Yes'], ['off', 'No']] },
      { k: 'api', label: 'Same check on admin API calls', type: 'select', v: 'off', opts: [['off', 'No'], ['on', 'Yes']] },
      { k: 'itdr', label: 'Identity threat detection watching', type: 'select', v: 'on', opts: [['on', 'Yes'], ['off', 'No']] }
    ],
    tips: [
      { t: 'What happened in 2023: the console was blocked, the API was not, detection caught the new account.', play: true },
      { t: 'Check the API too: the attacker gets nowhere.', set: { api: 'on' }, play: true },
      { t: 'No detection and no API check: a hidden admin account stays.', set: { api: 'off', itdr: 'off' }, play: true }
    ],
    frames(p) {
      const pol = p.pol !== 'off', api = p.api === 'on', itdr = p.itdr !== 'off';
      const st = {};
      const fr = [{ st: {}, n: 0, say: 'An admin uploads a browser log file to a support case. It contains a live <b>session cookie</b>. The support system is breached and the file is stolen.' }];
      st.replay = itdr ? ['ask', 'Alert: same session, new network and country'] : ['', 'No one is looking'];
      fr.push({ st: { ...st }, n: 1, say: `Within 30 minutes the attacker replays the cookie from a VPN address. ${itdr ? 'Detection flags the session: same cookie, new network.' : 'Nothing watches sessions, so nothing is raised.'}` });
      st.console = pol ? ['ok', 'Blocked: needs Okta Verify on a managed device'] : ['bad', 'Admin console opens'];
      fr.push({ st: { ...st }, n: 2, say: `The attacker opens the admin console. ${pol ? 'A policy that needs a managed device blocks it.' : 'Nothing stops it.'}` });
      const through = !pol || !api;
      st.api = through ? ['bad', 'Admin API works with the cookie'] : ['ok', 'Blocked: API checked like the console'];
      fr.push({ st: { ...st }, n: 3, say: `The attacker switches to the <b>admin API</b>. ${through ? 'The API accepts the session cookie.' : 'The same device check applies, so the call fails.'}` });
      if (through) st.acct = itdr ? ['ok', 'svc_network_backup created, then disabled by the defenders'] : ['bad', 'svc_network_backup stays hidden'];
      else st.acct = ['ok', 'Never created'];
      fr.push({ st: { ...st }, n: 4, say: through ? `The attacker creates a backdoor account named like a service account. ${itdr ? 'Detection spots a new admin-like account and the team disables it and revokes the session.' : 'Nobody notices.'}` : 'With every door checked there is no account to create.' });
      const bad = Object.values(st).some(s => s[0] === 'bad') && !itdr;
      fr.push({ st: { ...st }, n: 5, done: true, bad, say: bad ? 'The stolen cookie became a lasting foothold. Detection on identity activity is what turns a theft into a short story.' : 'Layered checks and identity detection kept the stolen cookie from becoming a foothold.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, w = 146, gap = 8;
      actor(z, 60, 40, 'Stolen cookie', 'bad', true);
      actor(z, 300, 40, 'Identity provider', 'idp', true);
      actor(z, 540, 40, 'Defenders', 'user', f.n >= 1);
      if (f.n >= 1) msg(z, 84, 276, 40, 'replay session', c.red);
      if (f.n >= 1 && f.st.replay && f.st.replay[0]) msg(z, 324, 516, 40, 'alert', c.orange);
      [['replay', 'Replay'], ['console', 'Admin console'], ['api', 'Admin API'], ['acct', 'Backdoor account']].forEach(([k, name], i) => {
        const s = f.st[k];
        gate(z, 16 + i * (w + gap), 98, w, 92, name, s ? s[1] : '', s ? s[0] : '');
      });
      if (f.done) banner(z, 206, f.bad ? 'A stolen session became a foothold' : 'Caught and closed', !f.bad);
    }
  });
})();

/* =====================================================================================================
   Detection 1.2  Six identity breaches, one pattern
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { gate, pill } = ZTZ;
  const { banner } = CYP;
  const B = {
    colonial: ['Colonial Pipeline, May 2021', ['Old VPN account with no MFA. Its password was in a leak.', 'Reached the IT network', 'Ransomware. Pipeline shut for days.'], 'Remove unused accounts, MFA on every remote path'],
    uber: ['Uber, September 2022', ['Contractor password, MFA push spam, then a fake IT message', 'Admin secrets in a script on a share', 'Internal tools and Slack'], 'Number matching or passkeys, secrets in a vault'],
    mgm: ['MGM Resorts, September 2023', ['Phone call to the help desk to reset a login', 'Admin rights in the identity provider', 'Ransomware, about $100 million hit'], 'Strong caller checks at the help desk'],
    storm: ['Storm-0558, 2023', ['Stolen Microsoft signing key used to forge tokens', 'Forged tokens accepted by Exchange Online', 'Mail read at about 25 organisations'], 'Keys in HSMs, strict token checks, logs for all'],
    change: ['Change Healthcare, February 2024', ['Citrix portal with stolen credentials and no MFA', 'Nine days inside before ransomware', 'Payments stopped. About 190 million people.'], 'Phishing resistant MFA on all remote access'],
    snowflake: ['Snowflake customers, 2024', ['Infostealer passwords, no MFA, no allow lists', 'Bulk queries on data warehouses', 'Data stolen at about 165 organisations'], 'MFA and network policy on data platforms']
  };
  trace('ztbreach', {
    title: 'Six identity breaches, one pattern',
    sub: 'Pick a breach. Step through how they got in, what they did inside and the damage, then the control that would have stopped step 1.',
    W: 640, H: 250,
    params: [{ k: 'b', label: 'Breach', type: 'select', v: 'change', opts: Object.entries(B).map(([k, v]) => [k, v[0]]) }],
    tips: [
      { t: 'Change Healthcare: one portal without MFA.', play: true },
      { t: 'MGM: a phone call to the help desk.', set: { b: 'mgm' }, play: true },
      { t: 'Storm-0558: forged tokens, caught by logs.', set: { b: 'storm' }, play: true }
    ],
    frames(p) {
      const b = B[p.b] ? p.b : 'change', d = B[b];
      const fr = [{ b, n: 0, say: `<b>${d[0]}</b>. Step through the attack.` }];
      ['Got in', 'Moved inside', 'Damage'].forEach((t, i) => fr.push({ b, n: i + 1, say: `<b>${t}.</b> ${d[1][i]}.` }));
      fr.push({ b, n: 4, done: true, say: `<b>Would have stopped step 1:</b> ${d[2]}. In every case the way in was an identity.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, d = B[f.b], w = 196, gap = 10;
      pill(z, 16, 12, d[0], c.accent);
      ['Got in', 'Moved inside', 'Damage'].forEach((t, i) => {
        gate(z, 16 + i * (w + gap), 48, w, 96, t, f.n > i ? d[1][i] : '', f.n > i ? 'bad' : '');
        if (i < 2 && f.n > i + 1) MLZ.D.arrow(z.g, 16 + i * (w + gap) + w + 1, 96, 16 + (i + 1) * (w + gap) - 1, 96, c.red, 2, 6);
      });
      if (f.done) {
        gate(z, 16, 156, 608, 40, 'Fix: ' + d[2], '', 'ok');
        banner(z, 212, 'Every one started with an identity', true);
      }
    }
  });
})();

/* =====================================================================================================
   Detection 2.1  Show only what is needed (selective disclosure)
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { pill, actor, msg } = ZTZ;
  const { banner } = CYP;
  const CL = [['name', 'Name: Ana Rao'], ['birth', 'Birth date: 2001-04-09'], ['over18', 'Age over 18: yes'], ['addr', 'Address: 12 Lake Rd'], ['nat', 'Nationality: IN']];
  const V = { bar: ['Café selling wine', ['over18']], hotel: ['Hotel check in', ['name', 'nat']], bank: ['Opening a bank account', ['name', 'birth', 'addr', 'nat']] };
  trace('ztwallet', {
    title: 'Show only what is needed',
    sub: 'Ana’s wallet holds a signed ID. Pick who asks and how much the wallet shares.',
    W: 640, H: 250,
    params: [
      { k: 'v', label: 'Who asks', type: 'select', v: 'bar', opts: Object.entries(V).map(([k, v]) => [k, v[0]]) },
      { k: 'm', label: 'What the wallet shares', type: 'select', v: 'min', opts: [['min', 'Only what is asked'], ['all', 'The whole card']] }
    ],
    tips: [
      { t: 'Café: only “over 18” is shown. No name, no birth date.', play: true },
      { t: 'The same café with a plain photo of the card.', set: { m: 'all' }, play: true },
      { t: 'A bank needs more, by law, and still gets no more than that.', set: { v: 'bank', m: 'min' }, play: true }
    ],
    frames(p) {
      const v = V[p.v] ? p.v : 'bar', all = p.m === 'all';
      const need = V[v][1], shown = all ? CL.map(r => r[0]) : need;
      return [
        { v, n: 0, shown: [], say: 'The government signs a list of <b>hashes</b>, one per fact, and gives Ana the facts with their salts. The wallet keeps them.' },
        { v, n: 1, shown: [], say: `<b>${V[v][0]}</b> asks for: ${need.map(k => CL.find(r => r[0] === k)[1].split(':')[0]).join(', ')}.` },
        { v, n: 2, shown, say: all ? 'The wallet hands over everything, like a photo of the card.' : 'The wallet sends only the asked facts, plus the signed hash list. Ana approves on her phone.' },
        { v, n: 3, shown, say: 'The verifier hashes each shown fact and finds it in the signed list. The signature proves nobody changed it.' },
        { v, n: 4, shown, done: true, extra: shown.length - need.length, say: shown.length > need.length ? `${shown.length - need.length} facts were shared that nobody needed. Each is something that can leak later.` : `Shared ${shown.length} of ${CL.length} facts. The rest stay hidden but are still covered by the signature.` }
      ];
    },
    paint(z, f) {
      const c = z.col;
      actor(z, 60, 40, 'Ana’s wallet', 'user', true);
      actor(z, 560, 40, V[f.v][0], 'server', f.n >= 1);
      if (f.n >= 1) msg(z, 536, 84, 40, 'please show', c.ink2, true);
      if (f.n >= 2) msg(z, 84, 536, 62, 'chosen facts + signed hashes', c.accent);
      CL.forEach(([k, t], i) => {
        const on = f.shown.includes(k), needed = V[f.v][1].includes(k);
        const y = 96 + i * 22;
        MLZ.box(z, 16, y, 200, 18, '', { fill: on ? (needed ? CYP.tint(z, 'green') : CYP.tint(z, 'red')) : c.surf, stroke: on ? (needed ? c.green : c.red) : c.line, r: 5, w: 1.2 });
        MLZ.D.text(z.g, t, 24, y + 9, { s: 11.5, c: c.ink, bl: 'middle', b: on });
        if (f.n >= 2) MLZ.D.text(z.g, on ? (f.n >= 3 ? 'shown, hash matches' : 'shown') : 'hidden', 228, y + 9, { s: 11.5, c: on ? c.ink : c.ink2, bl: 'middle' });
      });
      pill(z, 400, 104, 'Issuer signature', c.teal);
      pill(z, 400, 132, f.n >= 3 ? 'Signature valid' : 'Not checked yet', f.n >= 3 ? c.green : c.ink2);
      if (f.done) banner(z, 212, f.extra > 0 ? 'Over-shared: more facts than needed' : 'Only what was needed', !(f.extra > 0));
    }
  });
})();

/* =====================================================================================================
   Detection 2.2  Career ladders in identity and zero trust
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { gate, pill } = ZTZ;
  const { banner } = CYP;
  const R = {
    iam: ['IAM engineer', [['Start', 'Help desk or sysadmin. Accounts, groups, MFA resets'], ['Junior', 'SSO set up, SCIM, conditional access rules'], ['Mid', 'OAuth and OIDC apps, PAM, joiner mover leaver'], ['Senior', 'Identity platform owner, cloud IAM at scale']]],
    arch: ['Zero trust architect', [['Start', 'Network or cloud engineer'], ['Junior', 'ZTNA, device compliance, segmentation'], ['Mid', 'Policy engine design, maturity scoring'], ['Senior', 'Multi year roadmap, board reporting']]],
    itdr: ['Identity threat analyst', [['Start', 'SOC analyst. Sign in logs and alerts'], ['Junior', 'Detections for MFA fatigue and token replay'], ['Mid', 'Hunting in IdP and cloud audit logs'], ['Senior', 'Lead identity incident response']]],
    ciam: ['CIAM developer', [['Start', 'Web developer'], ['Junior', 'Login with OIDC and PKCE, passkeys'], ['Mid', 'Token design, consent, account recovery'], ['Senior', 'Customer identity platform, wallets']]]
  };
  trace('ztcareer', {
    title: 'Career ladders in identity and zero trust',
    sub: 'Pick a role and climb its four rungs.',
    W: 640, H: 240,
    params: [{ k: 'r', label: 'Role', type: 'select', v: 'iam', opts: Object.entries(R).map(([k, v]) => [k, v[0]]) }],
    tips: [
      { t: 'IAM engineer: the most common way in.', play: true },
      { t: 'Identity threat analyst: from the SOC.', set: { r: 'itdr' }, play: true },
      { t: 'CIAM developer: from web development.', set: { r: 'ciam' }, play: true }
    ],
    frames(p) {
      const r = R[p.r] ? p.r : 'iam';
      const fr = [{ r, n: 0, say: `<b>${R[r][0]}</b>. Four rungs, each about one to three years.` }];
      R[r][1].forEach(([t, s], i) => fr.push({ r, n: i + 1, done: i === 3, say: `<b>${t}.</b> ${s}.` }));
      return fr;
    },
    paint(z, f) {
      const c = z.col, d = R[f.r][1], w = 146, gap = 8;
      pill(z, 16, 12, R[f.r][0], c.accent);
      d.forEach(([t, s], i) => {
        gate(z, 16 + i * (w + gap), 112 - i * 22, w, 84, t, f.n > i ? s : '', f.n > i ? 'ok' : '');
      });
      if (f.done) banner(z, 208, 'Build, then specialise', true);
    }
  });
})();
