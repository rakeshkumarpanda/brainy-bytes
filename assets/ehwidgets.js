/* ===== Ethical Hacking (Defence) animations.
   Every animation is a step by step trace built on MLZ.trace (assets/mlwidgets.js). It starts empty. Each press of
   Step adds one piece of the picture and explains it in plain words under the picture, and assets/voiceteach.js
   reads that line aloud when the voice is on. The helpers CYZ (assets/cywidgets.js) and CYP (assets/cywidgets4.js)
   draw boxes, faces, confetti and banners. Everything shown is made up data inside the page. ===== */
const EHZ = (() => {
  const { D } = MLZ;
  /* a gate: a rounded box with a title, a short note and a tick, cross or question mark on top */
  function gate(z, x, y, w, h, title, note, st) {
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
