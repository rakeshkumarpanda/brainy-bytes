/* ===== Forward Deployed Engineer, section 4: The customer's environment (networks, identity, security review,
   compliance). Animations built with CW.trace (assets/clearwhy.js) and the FDZ helpers (assets/fdwidgets.js).
   Data access, integrations and pipelines live in assets/fdw-env2.js. ===== */

/* Shared drawing helper for this file: wrapped text that shrinks until it fits inside a box of height h. */
const FDE4 = (() => {
  const { D } = MLZ;
  function lines(g, s, w, o) {
    const out = [];
    let line = '';
    String(s).split(/\s+/).filter(Boolean).forEach(word => {
      const t = line ? line + ' ' + word : word;
      if (line && MLZ.tw(g, t, o) > w) { out.push(line); line = word; } else line = t;
    });
    if (line) out.push(line);
    return out;
  }
  /* draw text wrapped into the box x, y, w, h (y is the top). Shrinks the font from o.s down to 8.5 to fit. */
  function box(z, s, x, y, w, h, o = {}) {
    let size = o.s || 12, ls;
    for (;;) {
      const oo = Object.assign({}, o, { s: size });
      ls = lines(z.g, s, w, oo);
      const fitsW = ls.every(l => MLZ.tw(z.g, l, oo) <= w);
      if ((ls.length * (size + 3.5) <= h && fitsW) || size <= 8.5) break;
      size -= 0.5;
    }
    const lh = size + 3.5, maxL = Math.max(1, Math.floor(h / lh));
    ls.slice(0, maxL).forEach((l, i) => D.text(z.g, l, x, y + size + i * lh, Object.assign({}, o, { s: size })));
  }
  /* a box with a title and fitted body text */
  function card(z, x, y, w, h, title, body, o = {}) {
    FDZ.node(z, x, y, w, h, title, '', o);
    if (body) box(z, body, x + 8, y + 26, w - 16, h - 32, { s: o.s || 11.5, c: o.dim ? z.col.ink2 : z.col.ink, mono: o.mono });
    return { x, y, w, h };
  }
  return { box, card, lines };
})();

/* =====================================================================================================
   4.1  Why did my request die? Walk one request hop by hop through a corporate network
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const CASES = {
    day1: ['First morning: no proxy set', { host: 'api.vendor.example', where: 'public', dns: 'corp', proxy: false, noproxy: false, ca: false, allow: true }],
    tls: ['Proxy set, company root CA missing', { host: 'api.vendor.example', where: 'public', dns: 'corp', proxy: true, noproxy: false, ca: false, allow: true }],
    deny: ['Host not on the proxy allow list', { host: 'api.vendor.example', where: 'public', dns: 'corp', proxy: true, noproxy: false, ca: true, allow: false }],
    inside: ['Internal host sent to the proxy', { host: 'warehouse.corp.example', where: 'internal', dns: 'corp', proxy: true, noproxy: false, ca: true, allow: true }],
    docker: ['Container with a public resolver', { host: 'warehouse.corp.example', where: 'internal', dns: 'public', proxy: true, noproxy: true, ca: true, allow: true }],
    good: ['Everything set up right', { host: 'api.vendor.example', where: 'public', dns: 'corp', proxy: true, noproxy: false, ca: true, allow: true }]
  };
  const HOPS = ['1 Route', '2 DNS', '3 Proxy or firewall', '4 TLS', '5 App'];
  function walk(p) {
    const host = p.host.trim().toLowerCase();
    const via = p.proxy && !p.noproxy, pub = p.where === 'public';
    const out = [];
    out.push({ ok: true, body: via ? 'through proxy.corp.example' : 'direct to ' + host,
      say: via ? `HTTPS_PROXY is set and <b>${FDZ.esc(host)}</b> is not in NO_PROXY, so the request goes <b>through the proxy</b>.` : p.proxy ? `The host matches NO_PROXY, so the request goes <b>direct</b>, past the proxy.` : `No HTTPS_PROXY is set, so the program tries to go <b>direct</b>.`,
      calc: `route = ${via ? 'proxy' : 'direct'}`, line: 'r' });
    const name = via ? 'proxy.corp.example' : host;
    if (p.dns === 'public') {
      const priv = !pub || via;
      out.push({ ok: false, body: 'no answer for ' + name,
        say: `The program asks a public resolver for <b>${name}</b>. ${priv ? 'That name only exists in the company\u2019s private zone, so the public phone book has no entry.' : 'The company blocks DNS traffic to outside resolvers, so the question never gets an answer.'}`,
        err: priv ? `socket.gaierror: [Errno -2] Name or service not known (${name})` : 'socket.gaierror: [Errno -3] Temporary failure in name resolution',
        fix: 'Use the company DNS servers. Check /etc/resolv.conf, and start containers with --dns set to the company resolvers.',
        calc: `resolve(${name}) \u2192 fail`, line: 'd' });
      return out;
    }
    out.push({ ok: true, body: name + ' found', say: `The company resolver knows <b>${name}</b> and returns an address.`, calc: `resolve(${name}) \u2192 ok`, line: 'd' });
    let bad = null;
    if (via && !pub) bad = ['ProxyError: Tunnel connection failed: 403 Forbidden', 'The proxy refuses internal destinations. Add .corp.example to NO_PROXY so internal calls go direct.', 'The proxy is for the internet. It refuses to tunnel to an internal host.'];
    else if (via && !p.allow) bad = ['ProxyError: Tunnel connection failed: 403 Forbidden', 'Ask for the host on the proxy allow list with a change request: exact host, port 443, reason, data, expiry.', 'The proxy checks its allow list and the host is not on it.'];
    else if (!via && pub) bad = [`ConnectTimeoutError: Connection to ${host} timed out (connect timeout=10)`, 'Direct internet is blocked. Set HTTPS_PROXY to the company proxy, and NO_PROXY for internal names.', 'The firewall silently drops direct traffic to the internet, so the program waits until it gives up.'];
    else if (!via && !p.allow) bad = [`ConnectTimeoutError: Connection to ${host} timed out (connect timeout=10)`, 'Ask the network team for an internal firewall rule from your app servers to this host and port.', 'An internal firewall sits between your subnet and that server, and no rule lets you through.'];
    if (bad) {
      out.push({ ok: false, body: via ? 'CONNECT refused' : 'packets dropped', say: bad[2], err: bad[0], fix: bad[1], calc: `connect \u2192 fail`, line: 'c' });
      return out;
    }
    out.push({ ok: true, body: via ? '200 Connection established' : 'TCP connected', say: via ? `The proxy checks its allow list, finds the host and answers <b>200 Connection established</b>.` : `The internal firewall has a rule for this path, so the TCP connection opens.`, calc: 'connect \u2192 ok', line: 'c' });
    if (!p.ca) {
      out.push({ ok: false, body: 'issuer not trusted',
        say: pub ? 'The proxy inspects TLS. It shows a certificate it signed with the <b>company root</b>, and your program does not trust that root.' : 'Internal servers use certificates from the company\u2019s own CA, and your program does not trust that root.',
        err: 'SSLCertVerificationError: certificate verify failed: unable to get local issuer certificate',
        fix: 'Get the company root CA file. Set REQUESTS_CA_BUNDLE or SSL_CERT_FILE (Python) and NODE_EXTRA_CA_CERTS (Node). Never verify=False.',
        calc: 'verify(chain) \u2192 fail', line: 't' });
      return out;
    }
    out.push({ ok: true, body: 'chain ends at Corp Root CA', say: 'The certificate chain ends at the company root, which is in the trust bundle, so TLS succeeds.', calc: 'verify(chain) \u2192 ok', line: 't' });
    out.push({ ok: true, body: 'HTTP 200 OK', say: `The request reaches <b>${FDZ.esc(host)}</b> and the app answers <b>HTTP 200</b>. Every hop is green.`, calc: 'GET /health \u2192 200', line: 'a' });
    return out;
  }
  CW.trace('fdnetreq', {
    title: 'Why did my request die? One hop at a time',
    sub: 'Pick a first-morning problem or set the switches yourself. Each Step walks the request through one hop of a corporate network and stops at the first one that fails, with the exact error and the fix.',
    ask: 'Your code called the vendor API fine from the office. At the bank it fails. Is it DNS, the proxy, the firewall, the certificate or your app?',
    rule: 'ROUTE \u2192 DNS \u2192 PROXY OR FIREWALL \u2192 TLS \u2192 APP. FIX THE FIRST RED HOP.',
    take: f => f[f.length - 1].fail ? `The request died at hop ${f[f.length - 1].fail}. Fix that hop safely and run the walk again, because the next hop may fail too.` : 'Every hop passed. Save this output, because the next site will break a different hop.',
    W: 660, H: 400,
    params: [
      { k: 'case', label: 'Problem', type: 'select', v: 'tls', opts: Object.entries(CASES).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own settings']]) },
      { k: 'host', label: 'Target host', type: 'text', v: 'api.vendor.example' },
      { k: 'where', label: 'Where the host lives', type: 'select', v: 'public', opts: [['public', 'On the internet'], ['internal', 'Inside the company']] },
      { k: 'dns', label: 'Resolver the program uses', type: 'select', v: 'corp', opts: [['corp', 'Company DNS'], ['public', 'A public resolver']] },
      { k: 'proxy', label: 'HTTPS_PROXY is set', type: 'check', v: true },
      { k: 'noproxy', label: 'Host is listed in NO_PROXY', type: 'check', v: false },
      { k: 'ca', label: 'Company root CA is trusted', type: 'check', v: false },
      { k: 'allow', label: 'Proxy or firewall allows the host', type: 'check', v: true }
    ],
    change(z, k) {
      if (k === 'case' && CASES[z.p.case]) z.set(Object.assign({}, CASES[z.p.case][1]));
      else if (k !== 'case' && z.p.case !== 'mine') z.set({ case: 'mine' });
    },
    tips: [
      { t: 'Play the default. The proxy is set but the company root is missing, a classic first-day failure.', play: true },
      { t: 'Send an internal host through the proxy and see the proxy refuse it.', set: Object.assign({ case: 'inside' }, CASES.inside[1]), play: true },
      { t: 'Turn everything on and watch every hop go green.', set: Object.assign({ case: 'good' }, CASES.good[1]), play: true }
    ],
    code: {
      python: `def call(host, env):
@r     proxy = env.get("HTTPS_PROXY") if not bypass(host, env.get("NO_PROXY", "")) else None
@d     ip = resolve("proxy.corp.example" if proxy else host)
@c     tunnel = connect_via(proxy, host, 443) if proxy else connect(ip, 443)
@t     tls = handshake(tunnel, cafile=env.get("REQUESTS_CA_BUNDLE"))
@a     return tls.get("/health")`,
      typescript: `function call(host: string, env: Record<string, string>) {
@r   const proxy = bypass(host, env.NO_PROXY ?? "") ? null : env.HTTPS_PROXY;
@d   const ip = resolve(proxy ? "proxy.corp.example" : host);
@c   const tunnel = proxy ? connectVia(proxy, host, 443) : connect(ip, 443);
@t   const tls = handshake(tunnel, env.NODE_EXTRA_CA_CERTS);
@a   return tls.get("/health");
}`
    },
    frames(p) {
      const host = p.host.trim();
      if (!/^[a-z0-9.-]+\.[a-z]{2,}$/i.test(host)) throw new Error('Type a host name such as api.vendor.example.');
      const hops = walk(p);
      const fr = [{ ph: 0, n: 0, say: `Your program calls <b>https://${FDZ.esc(host.toLowerCase())}/health</b>. Walk it one hop at a time.` }];
      hops.forEach((h, i) => fr.push({ ph: 1, n: i + 1, say: h.say, calc: h.calc, line: h.line }));
      const last = hops[hops.length - 1];
      if (!last.ok) fr.push({ ph: 2, n: hops.length, say: `Hop ${hops.length} failed. The fix: ${last.fix}`, calc: `fix hop ${hops.length}` });
      fr.forEach(f => { f.hops = hops; f.fail = last.ok ? 0 : hops.length; });
      return fr;
    },
    paint(z, f) {
      const c = z.col, p = z.p;
      const gap = 12, w = (z.W - 32 - 4 * gap) / 5, y = 16, h = 80;
      const boxes = HOPS.map((t, i) => {
        const x = 16 + i * (w + gap), hp = f.hops[i];
        if (i >= f.n || !hp) return FDE4.card(z, x, y, w, h, t, i >= f.hops.length && f.n >= f.hops.length ? 'not reached' : 'waiting', { dim: true, dash: [5, 4] });
        return FDE4.card(z, x, y, w, h, t, hp.body, { on: i === f.n - 1, col: hp.ok ? 'green' : 'red', s: 11 });
      });
      for (let i = 0; i < 4; i++) if (i < f.n - 1) FDZ.link(z, boxes[i], boxes[i + 1], '', { col: 'green' });
      D.text(z.g, 'Settings', 16, 122, { s: 12, b: true, c: c.ink2 });
      let x = 80;
      [['HTTPS_PROXY', p.proxy], ['NO_PROXY match', p.noproxy], ['Company CA', p.ca], ['Allowed', p.allow], [p.dns === 'corp' ? 'Company DNS' : 'Public DNS', p.dns === 'corp']].forEach(([t, on]) => {
        x += FDZ.pill(z, x, 108, t + (on ? ' yes' : ' no'), on ? 'green' : 'ink2', { s: 11 }) + 6;
      });
      if (f.n === 0) {
        FDE4.card(z, 16, 150, z.W - 32, 70, 'The request', `GET https://${p.host.trim().toLowerCase()}/health from a server inside the customer network`, { on: true, col: 'accent' });
        return;
      }
      const hp = f.hops[f.n - 1];
      if (!hp.ok) {
        FDE4.card(z, 16, 150, z.W - 32, 78, 'What your program prints', hp.err, { on: true, col: 'red', mono: true, s: 12 });
        if (f.ph >= 2) FDE4.card(z, 16, 240, z.W - 32, 78, 'The safe fix', hp.fix, { on: true, col: 'green', s: 12 });
      } else {
        FDE4.card(z, 16, 150, z.W - 32, 78, HOPS[f.n - 1] + ' passed', hp.body, { on: true, col: 'green', s: 12 });
      }
      if (f.n === f.hops.length && (f.ph >= 2 || hp.ok)) FDZ.banner(z, f.fail ? `Stopped at ${HOPS[f.fail - 1]}` : 'HTTP 200: every hop passed', !f.fail);
    }
  });
})();

/* =====================================================================================================
   4.1  Would a security reviewer approve this firewall request? Check one field per step
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const PRESET = {
    good: ['A tight request', { src: '10.20.4.0/28', dst: 'api.vendor.example', port: '443', why: 'Send redacted claim text to the vendor model API, ticket CLM-123', data: 'redacted', days: 90 }],
    lazy: ['A lazy request', { src: 'any', dst: '*', port: 'any', why: 'needed for project', data: 'unknown', days: 0 }],
    wide: ['Almost right', { src: '10.0.0.0/8', dst: 'api.vendor.example', port: '80', why: 'Call the vendor API for the claims pilot', data: 'personal', days: 180 }]
  };
  const DATA = { redacted: 'Redacted or no personal data', personal: 'Personal data crosses', unknown: 'Not stated' };
  function checks(p) {
    const r = [];
    const src = p.src.trim(), m = /^(\d{1,3}\.){3}\d{1,3}\/(\d{1,2})$/.exec(src);
    if (src === 'any' || src === '0.0.0.0/0') r.push(['fail', 'Source', src, 'Any source means every machine. Name the exact servers.']);
    else if (!m) r.push(['fail', 'Source', src, 'Write the source as an address range such as 10.20.4.0/28.']);
    else { const pre = +m[2], n = 2 ** (32 - pre); r.push(pre < 24 ? ['fail', 'Source', src, `/${pre} is ${n.toLocaleString('en')} addresses. Narrow it to your servers.`] : ['ok', 'Source', src, `/${pre} is ${n} addresses, tight enough.`]); }
    const dst = p.dst.trim();
    r.push(dst === 'any' || dst.includes('*') || !dst ? ['fail', 'Destination', dst || '(empty)', 'Wildcards open whole services. Name the exact host.'] : ['ok', 'Destination', dst, 'One named host. The reviewer can look it up.']);
    const port = p.port.trim();
    if (port === 'any' || port.includes('-') || !port) r.push(['fail', 'Port', port || '(empty)', 'Port ranges open far more than you need. Ask for the one port.']);
    else if (port.split(',').map(s => s.trim()).includes('80')) r.push(['warn', 'Port', port, 'Port 80 is plain HTTP. Ask for 443 so the data is encrypted.']);
    else r.push(['ok', 'Port', port, 'Specific port, encrypted protocol.']);
    const words = FDZ.words(p.why);
    if (words.length < 5) r.push(['fail', 'Reason', p.why || '(empty)', 'Too short. Say what the business gets and link a ticket.']);
    else if (!/\d/.test(p.why)) r.push(['warn', 'Reason', p.why, 'Clear, but add a ticket number so it can be traced.']);
    else r.push(['ok', 'Reason', p.why, 'A business reason with a ticket reference.']);
    r.push(p.data === 'redacted' ? ['ok', 'Data', DATA[p.data], 'Low risk data, the reviewer can approve fast.'] : p.data === 'personal' ? ['warn', 'Data', DATA[p.data], 'Needs a privacy check. Say how it is protected.'] : ['fail', 'Data', DATA[p.data], 'A reviewer must know what data crosses.']);
    const d = +p.days;
    r.push(d === 0 ? ['fail', 'Expiry', 'permanent', 'Permanent rules pile up. Give an end date and an owner.'] : d > 365 ? ['fail', 'Expiry', d + ' days', 'Over a year is close to permanent.'] : d > 90 ? ['warn', 'Expiry', d + ' days', 'Fine, but 90 days with a review is easier to approve.'] : ['ok', 'Expiry', d + ' days', 'Short and reviewable.']);
    return r;
  }
  const KEYS = ['s', 'd', 'p', 'r', 'x', 'e'];
  CW.trace('fdnetfw', {
    title: 'Would the security team approve this firewall request?',
    sub: 'Fill in the request, or start from a preset. Each Step checks one field the way a reviewer would and marks it OK, question or send back. The last step gives the verdict.',
    ask: 'You need your app servers to reach one vendor API. What should the request say so that a busy reviewer can say yes the same day?',
    rule: 'EXACT SOURCE + EXACT HOST + ONE PORT + REASON + DATA + EXPIRY',
    take: f => { const v = f[f.length - 1].verdict; return v === 'fail' ? 'Every field marked red will come back to you. Fix them before you send, and a week of waiting becomes a day.' : v === 'warn' ? 'It will pass, but each question costs a round trip. Answer them in the ticket before the reviewer asks.' : 'A small, exact, expiring request is the fastest way through a firewall team.'; },
    W: 660, H: 400,
    params: [
      { k: 'pick', label: 'Preset', type: 'select', v: 'wide', opts: Object.entries(PRESET).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own request']]) },
      { k: 'src', label: 'Source range', type: 'text', v: PRESET.wide[1].src },
      { k: 'dst', label: 'Destination host', type: 'text', v: PRESET.wide[1].dst },
      { k: 'port', label: 'Port', type: 'text', v: PRESET.wide[1].port },
      { k: 'why', label: 'Business reason', type: 'text', v: PRESET.wide[1].why },
      { k: 'data', label: 'Data that crosses', type: 'select', v: 'personal', opts: Object.entries(DATA) },
      { k: 'days', label: 'Expiry in days (0 = permanent)', min: 0, max: 730, step: 30, v: 180 }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) z.set(Object.assign({}, PRESET[z.p.pick][1]));
      else if (k !== 'pick' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the default. It is almost right, but the source is far too wide and port 80 is plain HTTP.', play: true },
      { t: 'Try the lazy request: any to any, forever.', set: Object.assign({ pick: 'lazy' }, PRESET.lazy[1]), play: true },
      { t: 'Try the tight request and see every field pass.', set: Object.assign({ pick: 'good' }, PRESET.good[1]), play: true }
    ],
    code: {
      python: `def review(src, dst, port, reason, data, days):
    notes = []
@s     if src == "any" or prefix(src) < 24: notes.append("source too wide")
@d     if dst == "any" or "*" in dst: notes.append("destination too wide")
@p     if port == "any" or "-" in port: notes.append("port too wide")
@r     if len(reason.split()) < 5: notes.append("no reason")
@x     if data == "unknown": notes.append("say what data crosses")
@e     if days == 0 or days > 365: notes.append("no expiry")
@v     return "approve" if not notes else "send back"`,
      typescript: `function review(src: string, dst: string, port: string, reason: string, data: string, days: number): string {
  const notes: string[] = [];
@s   if (src === "any" || prefix(src) < 24) notes.push("source too wide");
@d   if (dst === "any" || dst.includes("*")) notes.push("destination too wide");
@p   if (port === "any" || port.includes("-")) notes.push("port too wide");
@r   if (reason.split(/\\s+/).length < 5) notes.push("no reason");
@x   if (data === "unknown") notes.push("say what data crosses");
@e   if (days === 0 || days > 365) notes.push("no expiry");
@v   return notes.length === 0 ? "approve" : "send back";
}`
    },
    frames(p) {
      const r = checks(p);
      const fr = [{ ph: 0, n: 0, say: 'A reviewer reads the request one field at a time. Each field gets OK, a question, or send back.' }];
      let fails = 0, warns = 0;
      r.forEach((c, i) => {
        if (c[0] === 'fail') fails++; else if (c[0] === 'warn') warns++;
        fr.push({ ph: 1, n: i + 1, say: `<b>${c[1]}</b>: ${FDZ.esc(c[3])}`, calc: `${c[1].toLowerCase()}: ${c[0] === 'ok' ? 'OK' : c[0] === 'warn' ? 'question' : 'send back'}`, line: KEYS[i] });
      });
      const verdict = fails ? 'fail' : warns ? 'warn' : 'ok';
      fr.push({ ph: 2, n: r.length, say: verdict === 'fail' ? `<b>${fails} field${fails > 1 ? 's' : ''} would send this back.</b> Fix them before you submit.` : verdict === 'warn' ? `<b>Approved with ${warns} question${warns > 1 ? 's' : ''}.</b> Answer them in the ticket.` : '<b>Approved.</b> Small, exact and expiring.', calc: `${fails} send back, ${warns} questions`, line: 'v' });
      fr.forEach(f => { f.r = r; f.verdict = verdict; f.fails = fails; f.warns = warns; });
      return fr;
    },
    paint(z, f) {
      const c = z.col, rh = 48, y0 = 12;
      const COL = { ok: 'green', warn: 'orange', fail: 'red' }, TAG = { ok: 'OK', warn: 'Question', fail: 'Send back' };
      f.r.forEach((row, i) => {
        const y = y0 + i * (rh + 4), on = i < f.n;
        D.text(z.g, row[1], 20, y + 28, { s: 12.5, b: true, c: c.ink });
        MLZ.rr(z.g, 110, y + 4, 230, rh - 8, 8, { fill: c.surf, stroke: c.line, w: 1 });
        D.text(z.g, row[2], 118, y + 28, { s: MLZ.fit(z.g, row[2], 214, 12, { mono: true }), mono: true, c: c.ink });
        if (on) {
          MLZ.rr(z.g, 350, y + 2, z.W - 366, rh - 4, 8, { fill: FDZ.tint(z, COL[row[0]], i === f.n - 1 && f.ph === 1 ? 0.32 : 0.16), stroke: FDZ.col(z, COL[row[0]]), w: i === f.n - 1 && f.ph === 1 ? 2.2 : 1 });
          const pw = FDZ.pill(z, 358, y + 13, TAG[row[0]], COL[row[0]], { s: 10.5 });
          FDE4.box(z, row[3], 366 + pw, y + 5, z.W - 366 - pw - 22, rh - 10, { s: 11, c: c.ink });
        } else MLZ.rr(z.g, 350, y + 2, z.W - 366, rh - 4, 8, { stroke: c.line, w: 1, dash: [5, 4] });
      });
      if (f.ph >= 2) {
        const msg = f.verdict === 'fail' ? `Send back: ${f.fails} field${f.fails > 1 ? 's' : ''} to fix` : f.verdict === 'warn' ? `Approve with ${f.warns} question${f.warns > 1 ? 's' : ''}` : 'Approve';
        FDZ.banner(z, msg, f.verdict === 'ok' ? true : f.verdict === 'fail' ? false : undefined);
      }
    }
  });
})();
