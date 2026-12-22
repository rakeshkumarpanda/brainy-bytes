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
      fr.push({ ph: 2, n: r.length, say: verdict === 'fail' ? `<b>${fails} field${fails > 1 ? 's' : ''} would send this back.</b> Fix ${fails > 1 ? 'them' : 'it'} before you submit.` : verdict === 'warn' ? `<b>Approved with ${warns} question${warns > 1 ? 's' : ''}.</b> Answer ${warns > 1 ? 'them' : 'it'} in the ticket.` : '<b>Approved.</b> Small, exact and expiring.', calc: `${fails} send back, ${warns} question${warns === 1 ? '' : 's'}`, line: 'v' });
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
        const vs = MLZ.fit(z.g, row[2], 214, 12, { mono: true });
        if (vs >= 10) D.text(z.g, row[2], 118, y + 28, { s: vs, mono: true, c: c.ink });
        else FDE4.box(z, row[2], 118, y + 8, 214, rh - 14, { s: 11, mono: true, c: c.ink });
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

/* =====================================================================================================
   4.2  Follow one sign in: every redirect, token and check between the browser, your app and the IdP
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const CASES = {
    oidc: ['OIDC, everything right', { proto: 'oidc', start: 'sp', assigned: true, keys: true, aud: true, skew: 1 }],
    saml: ['SAML, everything right', { proto: 'saml', start: 'sp', assigned: true, keys: true, aud: true, skew: 0 }],
    tile: ['SAML from the IdP portal tile', { proto: 'saml', start: 'idp', assigned: true, keys: true, aud: true, skew: 0 }],
    roll: ['IdP rolled its signing key', { proto: 'oidc', start: 'sp', assigned: true, keys: false, aud: true, skew: 0 }],
    aud: ['Token meant for another app', { proto: 'oidc', start: 'sp', assigned: true, keys: true, aud: false, skew: 0 }],
    clock: ['Server clock 7 minutes slow', { proto: 'saml', start: 'sp', assigned: true, keys: true, aud: true, skew: 7 }],
    noassign: ['User not assigned to the app', { proto: 'oidc', start: 'sp', assigned: false, keys: true, aud: true, skew: 0 }]
  };
  const LANES = [['u', 'Browser'], ['a', 'Your app'], ['i', 'Customer IdP']];
  const SKEW = 5;
  function rows(p) {
    const o = p.proto === 'oidc', user = p.user.trim();
    const r = [];
    if (p.start === 'idp') {
      r.push({ f: 'u', t: 'i', l: 'click the app tile in the IdP portal', say: `${FDZ.esc(user)} starts in the IdP portal and clicks your app\u2019s tile. This is <b>IdP-initiated</b> login.` });
      if (o) r.push({ f: 'i', t: 'a', l: 'open the app\u2019s login URL', say: 'For OIDC the tile only opens your login URL. Your app then starts a normal code flow, which is the safer pattern.', line: 's' });
    } else r.push({ f: 'u', t: 'a', l: 'GET /claims, no session yet', say: `${FDZ.esc(user)} opens your app. There is no session, so the app must send them to the customer\u2019s IdP. This is <b>SP-initiated</b> login.`, line: 's' });
    const viaApp = o || p.start === 'sp';
    if (viaApp) r.push({ f: 'a', t: 'i', l: o ? 'redirect: /authorize, state, nonce, PKCE' : 'redirect: SAML AuthnRequest, ID, RelayState', say: o ? 'The app redirects the browser to the IdP with its client ID, a random <b>state</b> and <b>nonce</b>, and a PKCE challenge. It saves them to match the answer later.' : 'The app redirects the browser to the IdP with a SAML <b>AuthnRequest</b>. It saves the request ID to match the answer later.', line: 'r', calc: o ? 'save state, nonce' : 'save request ID' });
    r.push({ s: 'i', l: 'sign in, MFA, is the user assigned?', say: 'The IdP signs the person in with their password and MFA, applies conditional access, and checks that they are <b>assigned</b> to your app.', ok: p.assigned,
      err: 'IdP: the user is not assigned to this application', fix: 'Ask the IdP admin to add the person to a group assigned to the app, such as APP-Claims-Agents.', calc: 'assigned? ' + (p.assigned ? 'yes' : 'no') });
    if (!p.assigned) return r;
    if (o) {
      r.push({ f: 'i', t: 'a', l: 'redirect back: code + state', say: 'The IdP sends the browser back to your redirect URI with a short lived <b>authorization code</b> and the same state.', line: 'b' });
      r.push({ f: 'a', t: 'i', l: 'back channel: POST /token, code + verifier', say: 'Your server swaps the code for tokens directly with the IdP, proving it holds the PKCE verifier. The tokens never pass through the browser.', line: 'x' });
      r.push({ f: 'i', t: 'a', l: 'ID token (JWT) + access token', say: 'The IdP returns a signed <b>ID token</b> with the user\u2019s claims and groups.', line: 'x' });
    } else r.push({ f: 'i', t: 'a', l: 'POST to ACS URL: signed SAML Response', say: p.start === 'idp' ? 'The IdP posts a signed assertion that nobody asked for, an <b>unsolicited response</b>. There is no request ID to match.' : 'The IdP posts a signed SAML assertion through the browser to your ACS URL.', line: 'b' });
    r.push({ s: 'a', l: o ? 'check signature: kid in JWKS' : 'check XML signature with IdP certificate', say: o ? 'Check the signature with the IdP key named by <b>kid</b>, taken from the JWKS URL.' : 'Check the XML signature with the IdP\u2019s signing certificate from its metadata.', ok: p.keys, line: 'g',
      err: o ? 'invalid_token: no key in the cached key set matches kid k2' : 'SAML response signature is invalid: certificate does not match',
      fix: o ? 'Fetch keys from the JWKS URL on a schedule and whenever an unknown kid arrives. Never paste keys by hand.' : 'Load the IdP metadata URL on a schedule and trust the old and new certificates during the rollover.', calc: 'signature ' + (p.keys ? 'ok' : 'fail') });
    if (!p.keys) return r;
    r.push({ s: 'a', l: o ? 'check iss, aud and nonce' : (p.start === 'idp' ? 'check Issuer, Audience, assertion ID unused' : 'check Issuer, Audience, InResponseTo'), say: `Check the issuer is the customer\u2019s IdP, the <b>audience</b> is this app${o ? ' and the nonce matches' : p.start === 'idp' ? ' and this assertion ID was never used before, which stops replay' : ' and InResponseTo matches the saved request ID'}.`, ok: p.aud, line: 'a',
      err: o ? 'invalid_token: aud is api://hr-app, expected claims-app' : 'Audience restriction failed: expected https://claims.bank.example/saml',
      fix: 'Set the expected audience to the client ID or entity ID registered for this app, exactly as the IdP has it.', calc: 'audience ' + (p.aud ? 'ok' : 'fail') });
    if (!p.aud) return r;
    const late = p.skew > SKEW;
    r.push({ s: 'a', l: o ? `check exp and iat, skew ${p.skew} min` : `check NotBefore, NotOnOrAfter, skew ${p.skew} min`, say: `Check the time window. The server clock is <b>${p.skew} minutes</b> behind the IdP and the app allows ${SKEW}.`, ok: !late, line: 't',
      err: o ? `token issued in the future: iat 12:00, server time ${'11:' + String(60 - p.skew).padStart(2, '0')}` : 'Assertion is not yet valid: NotBefore is after the server time',
      fix: 'Sync every server clock with NTP. Keep the allowed skew to a few minutes, do not raise it to hide a bad clock.', calc: `skew ${p.skew} ${late ? '>' : '\u2264'} ${SKEW}` });
    if (late) return r;
    r.push({ f: 'a', t: 'u', l: 'session cookie, roles from groups', say: 'Every check passed. The app maps the groups claim to roles and sets its own session cookie.', line: 'e', calc: 'session created' });
    return r;
  }
  CW.trace('fdidsso', {
    title: 'Follow one sign in, redirect by redirect',
    sub: 'Pick OIDC or SAML, how the login starts, and what is broken. Each Step adds one message between the browser, your app and the customer\u2019s IdP, or one check your app makes, and stops at the first check that fails.',
    ask: 'The bank switched your app to SSO this morning and half the staff cannot sign in. Which message or check failed, and what is the fix?',
    rule: 'SIGNATURE + ISSUER + AUDIENCE + TIME + MATCH, OR NO SESSION',
    take: f => f[f.length - 1].fail ? 'Read the first failing check, fix that one setting, and keep every other check switched on.' : 'Your app trusts the IdP only after every check passes. Each check stops a different forged or misdirected sign in.',
    W: 660, H: 420,
    params: [
      { k: 'case', label: 'Situation', type: 'select', v: 'roll', opts: Object.entries(CASES).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own settings']]) },
      { k: 'proto', label: 'Protocol', type: 'select', v: 'oidc', opts: [['oidc', 'OIDC'], ['saml', 'SAML 2.0']] },
      { k: 'start', label: 'Login starts at', type: 'select', v: 'sp', opts: [['sp', 'Your app (SP-initiated)'], ['idp', 'The IdP portal (IdP-initiated)']] },
      { k: 'user', label: 'User', type: 'text', v: 'priya@bank.example' },
      { k: 'assigned', label: 'User is assigned to the app in the IdP', type: 'check', v: true },
      { k: 'keys', label: 'App has the IdP\u2019s current signing key', type: 'check', v: false },
      { k: 'aud', label: 'Expected audience matches the app', type: 'check', v: true },
      { k: 'skew', label: 'Server clock behind the IdP (minutes)', min: 0, max: 15, v: 0 }
    ],
    change(z, k) {
      if (k === 'case' && CASES[z.p.case]) z.set(Object.assign({}, CASES[z.p.case][1]));
      else if (k !== 'case' && k !== 'user' && z.p.case !== 'mine') z.set({ case: 'mine' });
    },
    tips: [
      { t: 'Play the default. The IdP rolled to a new signing key and the app only knows the old one.', play: true },
      { t: 'Try SAML started from the IdP portal tile, with no request to match.', set: Object.assign({ case: 'tile' }, CASES.tile[1]), play: true },
      { t: 'Set the server clock 7 minutes behind and watch the time check fail.', set: Object.assign({ case: 'clock' }, CASES.clock[1]), play: true }
    ],
    code: {
      python: `def sign_in(request):
@s     if not request.session: start_login()
@r     redirect_to_idp(state=new_state(), nonce=new_nonce())
@b     code, state = read_callback(request)
@x     tokens = post_token_endpoint(code, pkce_verifier)
@g     claims = verify_signature(tokens.id_token, jwks_by_kid())
@a     require(claims.iss == ISSUER and claims.aud == CLIENT_ID and claims.nonce == saved_nonce)
@t     require(claims.iat <= now() + SKEW and now() <= claims.exp + SKEW)
@e     return new_session(roles_for(claims.groups))`,
      typescript: `async function signIn(req: Req): Promise<Session> {
@s   if (!req.session) startLogin();
@r   redirectToIdp({ state: newState(), nonce: newNonce() });
@b   const { code, state } = readCallback(req);
@x   const tokens = await postTokenEndpoint(code, pkceVerifier);
@g   const claims = await verifySignature(tokens.idToken, jwksByKid());
@a   require(claims.iss === ISSUER && claims.aud === CLIENT_ID && claims.nonce === savedNonce);
@t   require(claims.iat <= now() + SKEW && now() <= claims.exp + SKEW);
@e   return newSession(rolesFor(claims.groups));
}`
    },
    frames(p) {
      const user = p.user.trim();
      if (!/^[^@\s]+@[^@\s]+\.[a-z]{2,}$/i.test(user)) throw new Error('Type the user as an email address, such as priya@bank.example.');
      const r = rows(p);
      const fr = [{ n: 0, say: `${p.proto === 'oidc' ? 'OIDC' : 'SAML'} sign in for <b>${FDZ.esc(user)}</b>. Three parties take part: the browser, your app and the customer\u2019s IdP.` }];
      r.forEach((x, i) => fr.push({ n: i + 1, say: x.ok === false ? `${x.say} <b>It fails.</b>` : x.say, calc: x.calc, line: x.line }));
      const last = r[r.length - 1];
      const fail = last.ok === false;
      if (fail) fr.push({ n: r.length, fix: true, say: `What the logs say: <b>${FDZ.esc(last.err)}</b>. The fix: ${last.fix}`, calc: 'no session' });
      fr.forEach(f => { f.r = r; f.fail = fail; });
      return fr;
    },
    paint(z, f) {
      const c = z.col, X = { u: 100, a: 330, i: 560 }, top = 12, rh = 25, y0 = 54;
      LANES.forEach(([k, t]) => {
        FDZ.node(z, X[k] - 75, top, 150, 30, t, '', { on: true, col: k === 'a' ? 'accent' : k === 'i' ? 'purple' : 'green' });
        D.line(z.g, X[k], top + 30, X[k], y0 + 11 * rh, c.line, 1.2, [4, 4]);
      });
      f.r.slice(0, f.n).forEach((x, i) => {
        const y = y0 + i * rh, now = i === f.n - 1, bad = x.ok === false;
        const colr = bad ? FDZ.col(z, 'red') : x.ok ? FDZ.col(z, 'green') : now ? FDZ.col(z, 'accent') : c.ink2;
        if (x.s) {
          const w = 250, bx = Math.min(z.W - 12 - w, Math.max(12, X[x.s] - w / 2));
          MLZ.rr(z.g, bx, y + 2, w, rh - 4, 6, { fill: FDZ.tint(z, bad ? 'red' : 'green', now ? 0.32 : 0.16), stroke: colr, w: now ? 2 : 1 });
          const t = (bad ? 'FAIL: ' : x.ok ? 'OK: ' : '') + x.l;
          D.text(z.g, t, bx + w / 2, y + rh / 2 + 1, { a: 'center', bl: 'middle', s: MLZ.fit(z.g, t, w - 12, 11, { b: now }), b: now, c: c.ink });
        } else {
          const x1 = X[x.f], x2 = X[x.t], ay = y + rh - 6;
          D.arrow(z.g, x1, ay, x2, ay, colr, now ? 2.2 : 1.4);
          const mx = (x1 + x2) / 2, maxw = Math.abs(x2 - x1) - 16;
          const s = MLZ.fit(z.g, x.l, maxw, 10.5, { b: now });
          const tw = MLZ.tw(z.g, x.l, { s, b: now }) + 10;
          MLZ.rr(z.g, mx - tw / 2, y + 1, tw, 14, 4, { fill: c.surf });
          D.text(z.g, x.l, mx, y + 8, { a: 'center', bl: 'middle', s, b: now, c: now ? c.ink : c.ink2 });
        }
      });
      if (f.fix) {
        const last = f.r[f.r.length - 1];
        FDE4.card(z, 14, 334 - 4, z.W - 28, 44, 'Fix', last.fix, { on: true, col: 'green', s: 11 });
      }
      if (f.n === f.r.length && (f.fix || !f.fail)) FDZ.banner(z, f.fail ? 'No session: ' + f.r[f.r.length - 1].err : 'Signed in: every check passed', !f.fail);
    }
  });
})();

/* =====================================================================================================
   4.2  Groups to roles, and the day someone leaves: deny by default, then JIT against SCIM
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const MAP = { 'app-claims-readers': 'viewer', 'app-claims-agents': 'agent', 'app-claims-admins': 'admin' };
  const NAMES = ['Priya', 'Omar', 'Lee'];
  const PRESET = {
    scim: ['Clean setup with SCIM, Lee leaves', { g1: 'Staff-All, APP-Claims-Agents', g2: 'Staff-All', g3: 'APP-Claims-Readers', prov: 'scim', leaver: '3' }],
    jit: ['JIT only, Lee leaves', { g1: 'Staff-All, APP-Claims-Agents', g2: 'Staff-All', g3: 'APP-Claims-Readers', prov: 'jit', leaver: '3' }],
    sprawl: ['Role sprawl, nobody leaves', { g1: 'APP-Claims-Agents, APP-Claims-Admins', g2: 'Staff-All, APP-Claims-Readers', g3: 'APP-Claims-Admins', prov: 'scim', leaver: '0' }]
  };
  function judge(groups) {
    const roles = [...new Set(groups.map(g => MAP[g.toLowerCase()]).filter(Boolean))].sort();
    if (!roles.length) return { roles, st: 'deny', note: 'No mapped group, so sign in is refused. That is correct.' };
    if (roles.includes('admin') && roles.length > 1) return { roles, st: 'fail', note: 'Admin plus other roles. Ask the owner to split duties.' };
    if (roles.includes('admin')) return { roles, st: 'warn', note: 'Admin. Needs a named approver and a quarterly review.' };
    return { roles, st: 'ok', note: 'Least privilege for the job.' };
  }
  CW.trace('fdidgroups', {
    title: 'Groups to roles, and the day someone leaves',
    sub: 'Type the IdP groups for three people, choose JIT or SCIM and pick who leaves. Each Step maps one person\u2019s groups to app roles with deny by default, then follows the leaver and shows whether their access really ends.',
    ask: 'Lee left the bank on Friday and IT disabled the account. On Monday, can Lee\u2019s API key still read claims from your app?',
    rule: 'NO MAPPED GROUP = NO ACCESS. LEAVER = SESSIONS AND KEYS GONE.',
    take: f => { const l = f[f.length - 1]; return l.leak ? 'With JIT alone nothing tells your app that someone left. Add SCIM, or a daily check against the IdP, before production.' : l.bad ? 'Mixed admin roles are a separation of duties finding. Fix the groups in the IdP, not in your code.' : 'Deny by default plus SCIM deactivation means the customer controls access from one place.'; },
    W: 660, H: 420,
    params: [
      { k: 'pick', label: 'Preset', type: 'select', v: 'jit', opts: Object.entries(PRESET).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own groups']]) },
      { k: 'g1', label: 'Priya\u2019s groups (comma separated)', type: 'text', v: PRESET.jit[1].g1 },
      { k: 'g2', label: 'Omar\u2019s groups', type: 'text', v: PRESET.jit[1].g2 },
      { k: 'g3', label: 'Lee\u2019s groups', type: 'text', v: PRESET.jit[1].g3 },
      { k: 'prov', label: 'Provisioning', type: 'select', v: 'jit', opts: [['jit', 'JIT only (account made at first sign in)'], ['scim', 'SCIM 2.0 from the IdP']] },
      { k: 'leaver', label: 'Who leaves', type: 'select', v: '3', opts: [['0', 'Nobody'], ['1', 'Priya'], ['2', 'Omar'], ['3', 'Lee']] }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) z.set(Object.assign({}, PRESET[z.p.pick][1]));
      else if (k !== 'pick' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the default. JIT only, and Lee leaves.', play: true },
      { t: 'Same people with SCIM. Watch the deactivation reach the app.', set: Object.assign({ pick: 'scim' }, PRESET.scim[1]), play: true },
      { t: 'Try role sprawl: two people with admin, one mixed with agent.', set: Object.assign({ pick: 'sprawl' }, PRESET.sprawl[1]), play: true }
    ],
    code: {
      python: `def roles_for(groups):
@m     return sorted({MAPPING[g] for g in groups if g in MAPPING})

def on_sign_in(user, groups):
@d     roles = roles_for(groups)
@n     if not roles: raise Forbidden("no mapped group")

def on_scim_patch(user_id, active):
@x     if not active: end_sessions(user_id), revoke_keys(user_id)`,
      typescript: `function rolesFor(groups: string[]): string[] {
@m   return [...new Set(groups.filter((g) => g in MAPPING).map((g) => MAPPING[g]))].sort();
}
function onSignIn(user: string, groups: string[]) {
@d   const roles = rolesFor(groups);
@n   if (roles.length === 0) throw new Forbidden("no mapped group");
}
function onScimPatch(userId: string, active: boolean) {
@x   if (!active) { endSessions(userId); revokeKeys(userId); }
}`
    },
    frames(p) {
      const people = [p.g1, p.g2, p.g3].map((s, i) => {
        const groups = String(s).split(',').map(t => t.trim()).filter(Boolean);
        if (groups.some(g => !/^[A-Za-z0-9 _.-]+$/.test(g))) throw new Error(`Use letters, digits, dots, dashes or underscores in ${NAMES[i]}\u2019s groups.`);
        return Object.assign({ name: NAMES[i], groups }, judge(groups));
      });
      const fr = [{ n: 0, say: `The mapping file turns three app groups into roles. Every other group maps to nothing. Provisioning is <b>${p.prov === 'scim' ? 'SCIM' : 'JIT only'}</b>.`, line: 'm' }];
      people.forEach((u, i) => fr.push({ n: i + 1, say: `<b>${u.name}</b> is in ${u.groups.length ? FDZ.esc(u.groups.join(', ')) : 'no groups'}. Roles: <b>${u.roles.join(', ') || 'none'}</b>. ${u.note}`, calc: `${u.name}: ${u.roles.join('+') || 'deny'}`, line: u.roles.length ? 'd' : 'n' }));
      const li = +p.leaver - 1;
      let leak = false;
      if (li >= 0) {
        const u = people[li];
        fr.push({ n: 4, ph: 'leave', say: `<b>${u.name}</b> leaves. IT disables the account in the IdP, so no new SSO sign in works.`, calc: `${u.name}: IdP disabled` });
        if (u.roles.length === 0) fr.push({ n: 4, ph: 'end', say: `${u.name} never had a role in the app, so there is nothing to remove.`, calc: 'nothing to remove' });
        else if (p.prov === 'scim') fr.push({ n: 4, ph: 'end', say: 'The IdP sends <b>PATCH active: false</b> to your SCIM endpoint. The app ends open sessions and revokes refresh tokens and API keys. Access is gone.', calc: 'sessions 0, keys revoked', line: 'x' });
        else { leak = true; fr.push({ n: 4, ph: 'end', say: `Nothing reaches the app. ${u.name}\u2019s app account stays active, the open session runs until it expires and the <b>personal API key still works</b>.`, calc: 'API key still valid' }); }
      }
      const bad = people.some(u => u.st === 'fail');
      const warns = people.filter(u => u.st === 'warn').length;
      fr.push({ n: 5, ph: 'sum', say: leak ? '<b>Finding:</b> a leaver keeps access. An auditor will ask for SCIM or a daily reconciliation job.' : bad ? '<b>Finding:</b> mixed admin roles. Ask the owner to fix the groups.' : warns ? `Clean, with ${warns} admin account${warns > 1 ? 's' : ''} to review each quarter.` : 'Clean: deny by default works and leavers lose access.', calc: leak ? 'finding: leaver access' : bad ? 'finding: mixed roles' : 'clean' });
      fr.forEach(f => { f.people = people; f.leak = leak; f.bad = bad; f.li = li; });
      return fr;
    },
    paint(z, f) {
      const c = z.col, p = z.p;
      FDE4.card(z, 16, 12, 300, 108, 'role-mapping.yaml', '', { on: f.n === 0, col: 'accent' });
      [['APP-Claims-Readers', 'viewer'], ['APP-Claims-Agents', 'agent'], ['APP-Claims-Admins', 'admin'], ['anything else', 'no access']].forEach(([g, r], i) => {
        D.text(z.g, g, 26, 50 + i * 18, { s: 11, mono: true, c: c.ink });
        D.text(z.g, r, 300, 50 + i * 18, { a: 'right', s: 11, b: true, c: r === 'no access' ? FDZ.col(z, 'red') : c.ink });
      });
      FDE4.card(z, 330, 12, 314, 108, p.prov === 'scim' ? 'Provisioning: SCIM 2.0' : 'Provisioning: JIT only', p.prov === 'scim' ? 'The IdP creates, updates and deactivates users through your /Users endpoint as soon as they change.' : 'An account is made at first sign in. Nothing tells the app when a person changes groups or leaves.', { on: f.n === 0, col: p.prov === 'scim' ? 'green' : 'orange' });
      const COL = { ok: 'green', warn: 'orange', fail: 'red', deny: 'ink2' };
      f.people.forEach((u, i) => {
        const y = 132 + i * 54, on = i < f.n, gone = f.li === i && f.ph === 'end' || (f.li === i && f.n >= 5);
        FDE4.card(z, 16, y, 90, 48, u.name, gone && !f.leak && u.roles.length ? 'left, removed' : gone ? 'left' : '', { on: i === f.n - 1, col: 'accent', s: 10.5 });
        MLZ.rr(z.g, 114, y, 220, 48, 8, { fill: c.surf, stroke: c.line, w: 1 });
        FDE4.box(z, u.groups.join(', ') || '(no groups)', 122, y + 4, 204, 40, { s: 11, mono: true, c: c.ink });
        if (!on) { MLZ.rr(z.g, 344, y, z.W - 360, 48, 8, { stroke: c.line, w: 1, dash: [5, 4] }); return; }
        MLZ.rr(z.g, 344, y, z.W - 360, 48, 8, { fill: FDZ.tint(z, COL[u.st] === 'ink2' ? 'yellow' : COL[u.st], 0.16), stroke: FDZ.col(z, COL[u.st]), w: i === f.n - 1 ? 2 : 1 });
        let x = 352;
        (u.roles.length ? u.roles : ['no role']).forEach(r => { x += FDZ.pill(z, x, y + 5, r, u.roles.length ? COL[u.st] : 'ink2', { s: 10 }) + 5; });
        FDE4.box(z, u.note, 352, y + 27, z.W - 376, 19, { s: 10.5, c: c.ink });
      });
      if (f.li >= 0 && f.n >= 4) {
        const u = f.people[f.li], done = f.ph !== 'leave';
        const body = !done ? `IdP account disabled. Waiting to see what reaches the app.` : u.roles.length === 0 ? 'Never had a role, nothing to remove.' : f.leak ? 'App account active, session alive, personal API key still reads claims.' : 'SCIM PATCH active false received. Sessions ended, tokens and API keys revoked.';
        FDE4.card(z, 16, 298, z.W - 32, 50, `${u.name} leaves`, body, { on: true, col: !done ? 'orange' : f.leak ? 'red' : 'green', s: 11.5 });
      }
      if (f.ph === 'sum') FDZ.banner(z, f.leak ? 'Finding: a leaver keeps access' : f.bad ? 'Finding: mixed admin roles' : 'Clean: deny by default and leavers removed', f.leak || f.bad ? false : true);
    }
  });
})();

/* =====================================================================================================
   4.3  Answer a security questionnaire from the library: domain, best match, or an engineer
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const LIB = [
    ['ENC-01', 'Is customer data encrypted at rest and in transit', 'Encryption policy, SOC 2 report'],
    ['AI-01', 'Do you train or fine tune models on customer data', 'DPA clause 4, provider terms'],
    ['AI-02', 'How long are prompts and model outputs retained', 'Retention policy, ZDR letter'],
    ['AI-03', 'Which model version is used and how are model changes announced', 'Model change policy'],
    ['IAM-01', 'Do you support single sign on with SAML or OIDC and enforce MFA', 'SSO guide, SOC 2 report'],
    ['IR-01', 'Describe your incident response and breach notification process', 'Incident policy, DPA clause 9'],
    ['VEN-01', 'List the subprocessors that process customer data and their locations', 'Subprocessor list'],
    ['SDL-01', 'Do you run penetration tests at least once a year', 'Pen test summary letter']
  ];
  const DOMAINS = [
    ['AI and models', ['model', 'models', 'train', 'prompt', 'prompts', 'ai', 'llm', 'agent', 'agents', 'output', 'outputs', 'injection']],
    ['Access', ['sso', 'mfa', 'saml', 'oidc', 'password', 'access', 'role', 'roles', 'sign']],
    ['Encryption', ['encrypt', 'encrypted', 'encryption', 'key', 'keys', 'tls', 'kms']],
    ['Data handling', ['retain', 'retention', 'delete', 'deletion', 'residency', 'region', 'stored', 'store']],
    ['Vendors', ['subprocessor', 'subprocessors', 'third', 'vendor', 'vendors']],
    ['Incidents', ['incident', 'incidents', 'breach', 'notify', 'notification']],
    ['Development', ['pen', 'penetration', 'vulnerability', 'vulnerabilities', 'scan', 'code', 'tests']]
  ];
  const STOP = new Set('a an the of and or to in on at for do does you your our we is are be will can how what which who where when with by from used use any all their there this that it as'.split(' '));
  const PRESET = {
    typical: ['A typical mix', ['Will our prompts be used to train your models?', 'Is data encrypted in transit and at rest?', 'How long do you retain prompts and outputs?', 'Do you enforce MFA for all users through SSO?', 'Can the agent send emails to our customers without approval?', 'Where are your subprocessors located?']],
    ai: ['The new AI block', ['Do you use customer data to fine tune models?', 'How are model version changes announced to us?', 'Is zero data retention available for our prompts?', 'How do you stop prompt injection from uploaded documents?', 'What is your breach notification process?', 'Do you run penetration tests every year?']]
  };
  const terms = s => FDZ.words(s).filter(w => !STOP.has(w));
  function score(a, b) {
    const A = new Set(a), B = new Set(b);
    const shared = [...A].filter(w => B.has(w)).length;
    return shared ? shared / Math.min(A.size, B.size) : 0;
  }
  function domain(ws) {
    let best = ['Other', 0];
    DOMAINS.forEach(([d, keys]) => { const n = ws.filter(w => keys.includes(w)).length; if (n > best[1]) best = [d, n]; });
    return best[0];
  }
  CW.trace('fdsrq', {
    title: 'Answer a questionnaire from the library',
    sub: 'Type six questions or pick a set. Each Step takes one question, sorts it into a security domain, finds the closest approved answer in the library and either uses it with its evidence or sends the question to an engineer.',
    ask: 'The bank sent 280 questions due Friday. Which ones can you answer from approved answers today, and which need an engineer to write something new?',
    rule: 'LIBRARY FIRST. BELOW THE THRESHOLD, AN ENGINEER. NEVER INVENT A CONTROL.',
    take: f => { const l = f[f.length - 1]; return `${l.hit} of ${l.rows.length} answered from the library with evidence, ${l.rows.length - l.hit} sent to an engineer. Raise the threshold and more go to engineers, lower it and wrong answers slip through.`; },
    W: 660, H: 400,
    params: [
      { k: 'set', label: 'Question set', type: 'select', v: 'typical', opts: Object.entries(PRESET).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own questions']]) },
      { k: 'q1', label: 'Question 1', type: 'text', v: PRESET.typical[1][0] },
      { k: 'q2', label: 'Question 2', type: 'text', v: PRESET.typical[1][1] },
      { k: 'q3', label: 'Question 3', type: 'text', v: PRESET.typical[1][2] },
      { k: 'q4', label: 'Question 4', type: 'text', v: PRESET.typical[1][3] },
      { k: 'q5', label: 'Question 5', type: 'text', v: PRESET.typical[1][4] },
      { k: 'q6', label: 'Question 6', type: 'text', v: PRESET.typical[1][5] },
      { k: 'th', label: 'Match threshold (shared words, percent of the shorter text)', min: 10, max: 80, step: 5, v: 30 }
    ],
    change(z, k) {
      if (k === 'set' && PRESET[z.p.set]) { const q = PRESET[z.p.set][1]; z.set({ q1: q[0], q2: q[1], q3: q[2], q4: q[3], q5: q[4], q6: q[5] }); }
      else if (/^q\d$/.test(k) && z.p.set !== 'mine') z.set({ set: 'mine' });
    },
    tips: [
      { t: 'Play the typical mix. One question asks about something the library has never covered.', play: true },
      { t: 'Try the new AI block of questions.', set: { set: 'ai', q1: PRESET.ai[1][0], q2: PRESET.ai[1][1], q3: PRESET.ai[1][2], q4: PRESET.ai[1][3], q5: PRESET.ai[1][4], q6: PRESET.ai[1][5] }, play: true },
      { t: 'Raise the threshold to 60 percent and see how many questions fall to engineers.', set: { th: 60 }, play: true }
    ],
    code: {
      python: `def triage(question, library, threshold):
@w     words = terms(question)
@d     area = domain(words)
@m     score, key = max((overlap(words, terms(text)), k) for k, text in library)
@a     if score >= threshold: return area, key, evidence[key]
@e     return area, "ENGINEER", None`,
      typescript: `function triage(question: string, library: [string, string][], threshold: number) {
@w   const words = terms(question);
@d   const area = domain(words);
@m   const [key, score] = bestMatch(words, library);
@a   if (score >= threshold) return { area, key, evidence: evidence[key] };
@e   return { area, key: "ENGINEER", evidence: null };
}`
    },
    frames(p) {
      const qs = [p.q1, p.q2, p.q3, p.q4, p.q5, p.q6].map(q => String(q).trim());
      qs.forEach((q, i) => { if (terms(q).length < 2) throw new Error(`Question ${i + 1} needs at least two real words.`); });
      const th = p.th / 100;
      const rows = qs.map(q => {
        const ws = terms(q);
        let best = null;
        LIB.forEach(([k, t, ev]) => { const s = score(ws, terms(t)); if (!best || s > best.s) best = { k, s, ev }; });
        const hit = best.s >= th;
        return { q, d: domain(ws), k: hit ? best.k : 'ENGINEER', near: best.k, s: best.s, ev: hit ? best.ev : 'Needs a new answer with an owner and evidence', hit };
      });
      const fr = [{ n: 0, say: `Six questions and a library of ${LIB.length} approved answers. A match needs at least <b>${p.th} percent</b> of the shorter text\u2019s words in common.` }];
      rows.forEach((r, i) => fr.push({ n: i + 1, say: `Question ${i + 1} is about <b>${r.d}</b>. ${r.hit ? `Closest answer <b>${r.k}</b> at ${Math.round(r.s * 100)} percent, so use it with its evidence: ${FDZ.esc(r.ev)}.` : `The closest answer, ${r.near}, shares only ${Math.round(r.s * 100)} percent, so it goes to an <b>engineer</b>. Guessing here would invent a control.`}`, calc: `q${i + 1}: ${r.k} (${Math.round(r.s * 100)}%)`, line: r.hit ? ['m', 'a'] : ['m', 'e'] }));
      const hit = rows.filter(r => r.hit).length;
      fr.push({ n: 7, say: `<b>${hit}</b> answered from the library, <b>${rows.length - hit}</b> for engineers. Each engineer answer is reviewed and added to the library so the next customer gets it for free.`, calc: `library ${hit}, engineer ${rows.length - hit}` });
      fr.forEach(f => { f.rows = rows; f.hit = hit; });
      return fr;
    },
    paint(z, f) {
      const c = z.col, rh = 52, y0 = 10;
      f.rows.forEach((r, i) => {
        const y = y0 + i * rh, on = i < f.n, now = i === f.n - 1;
        MLZ.rr(z.g, 16, y, 300, rh - 6, 8, { fill: c.surf, stroke: now ? FDZ.col(z, 'accent') : c.line, w: now ? 2 : 1 });
        FDE4.box(z, `${i + 1}. ${r.q}`, 24, y + 4, 284, rh - 14, { s: 11, c: c.ink });
        if (!on) { MLZ.rr(z.g, 326, y, z.W - 342, rh - 6, 8, { stroke: c.line, w: 1, dash: [5, 4] }); return; }
        const col = r.hit ? 'green' : 'red';
        MLZ.rr(z.g, 326, y, z.W - 342, rh - 6, 8, { fill: FDZ.tint(z, col, now ? 0.3 : 0.15), stroke: FDZ.col(z, col), w: now ? 2 : 1 });
        const pw = FDZ.pill(z, 334, y + 4, r.d, 'purple', { s: 10 });
        const tag = r.hit ? `${r.k}  ${Math.round(r.s * 100)}%` : `Engineer  ${Math.round(r.s * 100)}%`;
        D.text(z.g, tag, 342 + pw, y + 16, { s: MLZ.fit(z.g, tag, z.W - 360 - pw, 11.5, { b: true }), b: true, c: c.ink });
        FDE4.box(z, r.ev, 334, y + 24, z.W - 358, rh - 30, { s: 10.5, c: c.ink });
      });
      if (f.n === 7) FDZ.banner(z, `${f.hit} from the library, ${f.rows.length - f.hit} to engineers`, f.hit === f.rows.length ? true : undefined);
    }
  });
})();

/* =====================================================================================================
   4.3  Threat model a data flow: zones, trust boundaries, STRIDE at each crossing, then the table
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const ZONES = { internet: ['Internet or staff devices', 'orange'], customer: ['Customer network', 'green'], vendor: ['Vendor or model provider', 'purple'] };
  const RULES = {
    'internet>customer': [['S', 'Someone pretends to be a staff member', 'SSO with MFA on every request'], ['D', 'A flood of requests', 'Rate limits per user and per tenant'], ['T', 'Input carries hidden instructions', 'Treat user text as data, never as instructions']],
    'internet>vendor': [['S', 'A forged sender or caller', 'Verify the sender or the API token'], ['T', 'Inbound text carries injected instructions', 'Mark it as untrusted data before the model sees it'], ['D', 'Runaway volume and cost', 'Quotas and token budgets in code']],
    'customer>vendor': [['I', 'Customer data leaves the network', 'Redact first, DPA and zero retention terms'], ['T', 'The request is read or changed in transit', 'TLS, PrivateLink where offered'], ['R', 'Nobody can tell who sent what', 'Request IDs logged on both sides']],
    'vendor>customer': [['T', 'The answer carries injected instructions', 'Validate output against a schema'], ['E', 'The answer triggers a tool the user may not use', 'Tools run with the user\u2019s rights, approval for risky actions'], ['R', 'An action has no owner', 'Audit log of every tool call with the user']],
    'customer>internet': [['I', 'Data goes to an unknown site', 'Egress allow list through the proxy'], ['S', 'A fake endpoint', 'Certificate validation, pinned host names']],
    'vendor>internet': [['I', 'Data goes to a third party', 'Allow list, subprocessor list'], ['E', 'An agent acts on the open web', 'Read only tools, human approval']]
  };
  const PRESET = {
    claims: ['Claims assistant with a model API', 'Staff browser:internet > Claims app:customer > Model API:vendor > Trace store:vendor'],
    support: ['Support bot that reads email', 'Customer email:internet > Support bot:vendor > Model API:vendor > CRM tool:customer'],
    onprem: ['Everything inside the bank', 'Staff browser:internet > Claims app:customer > Local model:customer > Vector index:customer']
  };
  function parse(s) {
    const parts = String(s).split('>').map(t => t.trim()).filter(Boolean);
    if (parts.length < 2 || parts.length > 5) throw new Error('Write 2 to 5 boxes separated by >, such as Browser:internet > App:customer > Model API:vendor.');
    return parts.map(t => {
      const m = /^(.+?):\s*(internet|customer|vendor)$/i.exec(t);
      if (!m) throw new Error(`Write each box as Name:zone, where zone is internet, customer or vendor. Check "${t}".`);
      return { name: m[1].trim().slice(0, 22), zone: m[2].toLowerCase() };
    });
  }
  CW.trace('fdsrthreat', {
    title: 'Threat model a data flow, one crossing at a time',
    sub: 'Write your flow as boxes with zones, or pick one. The trace draws the boxes, adds the trust boundaries, then walks each arrow that crosses a boundary with its STRIDE threats and one control each, and ends with the table you hand the reviewer.',
    ask: 'The bank\u2019s security architect asks you to walk through your diagram. Where will they push hardest, and what control do you show for each worry?',
    rule: 'ZONES \u2192 BOUNDARIES \u2192 STRIDE AT EACH CROSSING \u2192 ONE CONTROL EACH',
    take: f => { const l = f[f.length - 1]; return l.cross.length ? `${l.cross.length} crossing${l.cross.length > 1 ? 's' : ''} and ${l.total} threats, each with a control. Look hardest where control of the data changes hands.` : 'No arrow crosses a boundary, so the review moves to what happens inside the zone: access, logging and patching.'; },
    W: 660, H: 400,
    params: [
      { k: 'pick', label: 'Flow', type: 'select', v: 'claims', opts: Object.entries(PRESET).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own flow']]) },
      { k: 'flow', label: 'Boxes as Name:zone separated by >', type: 'text', v: PRESET.claims[1] },
      { k: 'pii', label: 'Personal data in the flow', type: 'check', v: true }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) z.set({ flow: PRESET[z.p.pick][1] });
      else if (k === 'flow' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the claims assistant. Two arrows cross a boundary.', play: true },
      { t: 'Try the support bot that reads customer email and writes to the CRM.', set: { pick: 'support', flow: PRESET.support[1] }, play: true },
      { t: 'Keep everything inside the bank and see how few crossings remain.', set: { pick: 'onprem', flow: PRESET.onprem[1] }, play: true }
    ],
    code: {
      python: `def threat_table(nodes, flows, personal):
    rows = []
@z     for src, dst in flows:
@b         if nodes[src] == nodes[dst]: continue
@s         for letter, threat, control in RULES[(nodes[src], nodes[dst])]:
@c             rows.append((src, dst, letter, threat, control))
@p         if personal and nodes[dst] != "customer": rows.append((src, dst, "I", "personal data", "minimise"))
@t     return rows`,
      typescript: `function threatTable(nodes: Record<string, string>, flows: [string, string][], personal: boolean) {
  const rows: string[][] = [];
@z   for (const [src, dst] of flows) {
@b     if (nodes[src] === nodes[dst]) continue;
@s     for (const [letter, threat, control] of RULES[nodes[src] + ">" + nodes[dst]]) {
@c       rows.push([src, dst, letter, threat, control]);
    }
@p     if (personal && nodes[dst] !== "customer") rows.push([src, dst, "I", "personal data", "minimise"]);
  }
@t   return rows;
}`
    },
    frames(p) {
      const nodes = parse(p.flow);
      const cross = [];
      for (let i = 0; i + 1 < nodes.length; i++) {
        const a = nodes[i], b = nodes[i + 1];
        if (a.zone === b.zone) continue;
        const th = RULES[a.zone + '>' + b.zone].map(r => r.slice());
        if (p.pii && b.zone !== 'customer' && !th.some(r => r[0] === 'I')) th.push(['I', 'Personal data crosses', 'Send only the fields needed, masked']);
        cross.push({ i, a, b, th });
      }
      const total = cross.reduce((s, x) => s + x.th.length, 0);
      const zones = [...new Set(nodes.map(n => n.zone))];
      const fr = [{ ph: 0, say: `Draw the ${nodes.length} boxes and the arrows between them: ${nodes.map(n => FDZ.esc(n.name)).join(', then ')}.`, line: 'z' }];
      fr.push({ ph: 1, say: `Shade the zones and draw a trust boundary wherever the zone changes. There ${zones.length === 1 ? 'is one zone' : `are ${zones.length} zones`} and <b>${cross.length}</b> arrow${cross.length === 1 ? '' : 's'} cross a boundary.`, calc: `${cross.length} crossing${cross.length === 1 ? '' : 's'}`, line: 'b' });
      cross.forEach((x, k) => fr.push({ ph: 2, k, say: `Crossing ${k + 1}: <b>${FDZ.esc(x.a.name)}</b> to <b>${FDZ.esc(x.b.name)}</b>, ${x.a.zone} to ${x.b.zone}. STRIDE gives ${x.th.map(t => t[0]).join(', ')}, each with a control.`, calc: `crossing ${k + 1}: ${x.th.map(t => t[0]).join(' ')}`, line: ['s', 'c'].concat(p.pii ? ['p'] : []) }));
      fr.push({ ph: 3, say: cross.length ? `Export the table: <b>${total} threats</b> on ${cross.length} crossing${cross.length > 1 ? 's' : ''}. This is what you hand the reviewer, with the evidence for each control.` : 'No crossings. Review the inside of the zone next: access, logging and patching.', calc: `table: ${total} rows`, line: 't' });
      fr.forEach(f => { f.nodes = nodes; f.cross = cross; f.total = total; });
      return fr;
    },
    paint(z, f) {
      const c = z.col, n = f.nodes.length, gap = 28, bw = (z.W - 32 - (n - 1) * gap) / n, by = 44, bh = 50;
      const X = i => 16 + i * (bw + gap);
      if (f.ph >= 1) {
        let s = 0;
        for (let i = 1; i <= n; i++) {
          if (i === n || f.nodes[i].zone !== f.nodes[s].zone) {
            const zn = ZONES[f.nodes[s].zone], x1 = X(s) - 8, x2 = X(i - 1) + bw + 8;
            MLZ.rr(z.g, x1, 12, x2 - x1, 92, 10, { fill: FDZ.tint(z, zn[1], 0.12), stroke: FDZ.col(z, zn[1]), w: 1.2, dash: [6, 4] });
            D.text(z.g, zn[0], x1 + 6, 26, { s: MLZ.fit(z.g, zn[0], x2 - x1 - 12, 10.5, { b: true }), b: true, c: c.ink2 });
            s = i;
          }
        }
      }
      const boxes = f.nodes.map((nd, i) => FDZ.node(z, X(i), by, bw, bh, nd.name, nd.zone, { on: f.ph === 0, col: f.ph >= 1 ? ZONES[nd.zone][1] : 'accent', s: 10.5 }));
      for (let i = 0; i + 1 < n; i++) {
        const k = f.cross.findIndex(x => x.i === i);
        const hot = k >= 0 && f.ph >= 1;
        FDZ.link(z, boxes[i], boxes[i + 1], hot ? String(k + 1) : '', { col: hot ? 'red' : 'ink2' });
      }
      if (f.ph === 2) {
        const x = f.cross[f.k];
        FDE4.card(z, 16, 116, z.W - 32, 24 + x.th.length * 50, `Crossing ${f.k + 1}: ${x.a.name} to ${x.b.name}`, '', { on: true, col: 'red' });
        x.th.forEach((t, j) => {
          const y = 144 + j * 50;
          FDZ.pill(z, 26, y + 4, t[0], 'red', { s: 12 });
          FDE4.box(z, t[1], 62, y, 250, 42, { s: 11.5, b: true, c: c.ink });
          FDE4.box(z, 'Control: ' + t[2], 322, y, z.W - 350, 42, { s: 11.5, c: c.ink });
        });
      }
      if (f.ph === 3) {
        const rows = [];
        f.cross.forEach((x, k) => x.th.forEach(t => rows.push([k + 1, t])));
        const rh = Math.min(26, 212 / Math.max(1, rows.length));
        D.text(z.g, 'Threat table', 16, 132, { s: 12.5, b: true, c: c.ink });
        rows.forEach(([k, t], j) => {
          const y = 140 + j * rh;
          MLZ.rr(z.g, 16, y, z.W - 32, rh - 3, 5, { fill: j % 2 ? c.surf : FDZ.tint(z, 'accent', 0.08), stroke: c.line, w: 0.8 });
          const s = Math.min(11, rh - 10);
          D.text(z.g, `${k}  ${t[0]}`, 24, y + rh / 2, { bl: 'middle', s, b: true, mono: true, c: FDZ.col(z, 'red') });
          D.text(z.g, t[1], 70, y + rh / 2, { bl: 'middle', s: MLZ.fit(z.g, t[1], 250, s), c: c.ink });
          D.text(z.g, t[2], 330, y + rh / 2, { bl: 'middle', s: MLZ.fit(z.g, t[2], z.W - 356, s), c: c.ink });
        });
        FDZ.banner(z, f.cross.length ? `${f.total} threats on ${f.cross.length} crossing${f.cross.length > 1 ? 's' : ''}, each with a control` : 'No boundary crossings: review inside the zone', f.cross.length ? true : undefined);
      }
    }
  });
})();

/* =====================================================================================================
   4.4  Which rules apply? Add one regime per step from region, data, use and hosting, with its duties
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const R = { eu: 'European Union', uk: 'United Kingdom', us: 'United States', other: 'Elsewhere' };
  const DATA = { none: 'No personal data', personal: 'Personal data', health: 'Health records', card: 'Payment card numbers', records: 'Regulated financial records' };
  const USE = { search: 'Internal document search', chatbot: 'Chatbot for the public', hiring: 'Screening job applicants', credit: 'Credit decisions' };
  const HOST = { vendor: 'Vendor cloud', customer: 'Customer cloud', gov: 'Government cloud' };
  const PRESET = {
    bank: ['EU bank chatbot', { region: 'eu', data: 'personal', use: 'chatbot', host: 'vendor' }],
    hospital: ['US hospital search', { region: 'us', data: 'health', use: 'search', host: 'customer' }],
    hire: ['EU hiring screen', { region: 'eu', data: 'personal', use: 'hiring', host: 'vendor' }],
    agency: ['US agency records', { region: 'us', data: 'records', use: 'credit', host: 'gov' }]
  };
  function regimes(p) {
    const out = [['Contract and SOC 2', 'accent', ['Act only on the MSA and DPA instructions', 'Share the SOC 2 report under NDA', 'Keep the subprocessor list current']]];
    if (p.data !== 'none') {
      if (p.region === 'eu' || p.region === 'uk') out.push([p.region === 'eu' ? 'GDPR' : 'UK GDPR', 'green', ['Use data only for the agreed purpose', 'Answer access and erasure requests within one month', 'Help the customer report a breach within 72 hours']]);
      else if (p.region === 'us') out.push(['US privacy laws', 'green', ['Ask counsel which state laws apply', 'Honour access and deletion requests the customer passes on', 'Use data only as the contract says']]);
      else out.push(['Local privacy law', 'green', ['Ask counsel which law applies', 'Map where every copy lives', 'Plan deletion before go live']]);
    }
    if (p.data === 'health') out.push(p.region === 'us' ? ['HIPAA', 'red', ['Sign a BAA before touching PHI', 'Log every access to PHI', 'Report breaches to the covered entity']] : ['Health data overlay', 'red', ['Health is a special category of personal data', 'Strict access control and audit logs', 'Prefer de-identified data in the pilot']]);
    if (p.data === 'card') out.push(['PCI DSS', 'orange', ['Keep card numbers out, use tokens', 'Stored card data puts systems in audit scope', 'Never log card numbers']]);
    if (p.data === 'records') out.push(['Financial record keeping', 'orange', ['Ask which records are regulated', 'Keep them for the set period', 'Store them so they cannot be altered']]);
    if (p.host === 'gov') out.push(['FedRAMP or impact level', 'purple', ['Host only in an authorised environment', 'Check staff screening rules', 'Expect review of every subprocessor']]);
    const risky = p.use === 'hiring' || p.use === 'credit';
    if (p.region === 'eu') {
      if (risky) out.push(['EU AI Act: high risk use', 'red', ['Use it as instructed with competent human oversight', 'Keep the logs the system generates', 'Inform the people decisions are about']]);
      else if (p.use === 'chatbot') out.push(['EU AI Act: transparency', 'purple', ['Tell people they are talking to an AI', 'Label generated content where required', 'Train staff in AI literacy']]);
      else out.push(['EU AI Act: minimal risk use', 'purple', ['No extra duties for this use itself', 'Staff AI literacy still applies', 'Recheck if the purpose changes']]);
    } else if (risky) out.push(['Automated decision rules', 'red', ['Ask counsel about local rules on automated decisions', 'Keep a person in the decision', 'Record the reasons for each decision']]);
    return out;
  }
  CW.trace('fdcomprules', {
    title: 'Which rules apply to this deployment?',
    sub: 'Set where the people are, what data you touch, what the AI is used for and where it runs. Each Step adds one rule set and the three duties it puts on your code. It is a map for questions to counsel, not legal advice.',
    ask: 'A new customer wants the assistant live next month. Before you copy one row, which rules will their lawyers and auditors hold your code to?',
    rule: 'WHERE + WHAT DATA + WHAT USE + WHERE HOSTED = THE DUTIES',
    take: f => `${f[f.length - 1].list.length} rule sets and ${f[f.length - 1].list.length * 3} duties. Take this list to the customer\u2019s counsel in week one, and build the duties into the design before real data arrives.`,
    W: 660, H: 420,
    params: [
      { k: 'pick', label: 'Customer', type: 'select', v: 'bank', opts: Object.entries(PRESET).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own customer']]) },
      { k: 'region', label: 'Where the people are', type: 'select', v: 'eu', opts: Object.entries(R) },
      { k: 'data', label: 'Data you touch', type: 'select', v: 'personal', opts: Object.entries(DATA) },
      { k: 'use', label: 'What the AI is used for', type: 'select', v: 'chatbot', opts: Object.entries(USE) },
      { k: 'host', label: 'Where it runs', type: 'select', v: 'vendor', opts: Object.entries(HOST) }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) z.set(Object.assign({}, PRESET[z.p.pick][1]));
      else if (k !== 'pick' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the EU bank chatbot.', play: true },
      { t: 'Switch to screening job applicants in the EU and see the AI Act tier change.', set: Object.assign({ pick: 'hire' }, PRESET.hire[1]), play: true },
      { t: 'Try a US hospital with health records.', set: Object.assign({ pick: 'hospital' }, PRESET.hospital[1]), play: true }
    ],
    code: {
      python: `def rule_sets(region, data, use, host):
@c     out = ["Contract and SOC 2"]
@p     if data != "none": out.append(privacy_law(region))
@s     if data in ("health", "card", "records"): out.append(SECTOR[data])
@g     if host == "gov": out.append("FedRAMP or impact level")
@a     if region == "eu": out.append(ai_act_tier(use))
@r     return out`,
      typescript: `function ruleSets(region: string, data: string, use: string, host: string): string[] {
@c   const out = ["Contract and SOC 2"];
@p   if (data !== "none") out.push(privacyLaw(region));
@s   if (["health", "card", "records"].includes(data)) out.push(SECTOR[data]);
@g   if (host === "gov") out.push("FedRAMP or impact level");
@a   if (region === "eu") out.push(aiActTier(use));
@r   return out;
}`
    },
    frames(p) {
      const list = regimes(p);
      const line = t => t.startsWith('Contract') ? 'c' : /privacy|GDPR/.test(t) ? 'p' : /HIPAA|Health|PCI|Financial/.test(t) ? 's' : /FedRAMP/.test(t) ? 'g' : 'a';
      const fr = [{ n: 0, say: `The customer: people in <b>${R[p.region]}</b>, <b>${DATA[p.data].toLowerCase()}</b>, used for <b>${USE[p.use].toLowerCase()}</b>, running in a <b>${HOST[p.host].toLowerCase()}</b>.` }];
      list.forEach((r, i) => fr.push({ n: i + 1, say: `Add <b>${r[0]}</b>. Duties for your code: ${r[2].map(d => d.charAt(0).toLowerCase() + d.slice(1)).join(', ')}.`, calc: `+ ${r[0]}`, line: line(r[0]) }));
      fr.push({ n: list.length + 1, say: `<b>${list.length} rule sets</b> apply. Confirm each one with the customer\u2019s counsel and add its duties to the design and the acceptance tests.`, calc: `${list.length} rule sets, ${list.length * 3} duties`, line: 'r' });
      fr.forEach(f => { f.list = list; });
      return fr;
    },
    paint(z, f) {
      const c = z.col, p = z.p;
      let x = 16;
      [R[p.region], DATA[p.data], USE[p.use], HOST[p.host]].forEach((t, i) => { x += FDZ.pill(z, x, 10, t, ['accent', 'green', 'purple', 'orange'][i], { s: 10.5 }) + 6; });
      const cw = (z.W - 44) / 2, ch = 100;
      f.list.forEach((r, i) => {
        const cx = 16 + (i % 2) * (cw + 12), cy = 44 + Math.floor(i / 2) * (ch + 6);
        if (i >= f.n) { MLZ.rr(z.g, cx, cy, cw, ch, 10, { stroke: c.line, w: 1, dash: [5, 4] }); return; }
        FDZ.node(z, cx, cy, cw, ch, r[0], '', { on: i === f.n - 1, col: r[1] });
        r[2].forEach((d, j) => FDE4.box(z, '\u2022 ' + d, cx + 10, cy + 25 + j * 24, cw - 20, 22, { s: 11, c: c.ink }));
      });
      if (f.n > f.list.length) FDZ.banner(z, `${f.list.length} rule sets apply: confirm each with counsel`, true);
    }
  });
})();

/* =====================================================================================================
   4.4  Erase one person through the whole AI stack: one store per step, with delete, mask or keep-with-reason
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const PEOPLE = { ana: 'ana@example.com', ben: 'ben@example.com' };
  const DATA = {
    'ana@example.com': { db: ['customer 1', 'claim 10', 'claim 11'], index: ['chunk c1', 'chunk c4'], logs: ['line 3', 'line 9', 'line 14'], evals: ['case 7'], cache: ['answer a81'], model: ['support chats'] },
    'ben@example.com': { db: ['customer 2', 'claim 12'], index: ['chunk c2'], logs: ['line 5'], evals: [], cache: [], model: [] }
  };
  const STORES = [['db', 'Database'], ['index', 'Vector index'], ['logs', 'Logs and traces'], ['evals', 'Eval set'], ['cache', 'Answer cache'], ['provider', 'Model provider'], ['model', 'Fine tuned model'], ['backups', 'Backups']];
  function act(key, email, p) {
    const d = DATA[email] || {};
    const items = d[key] || [];
    if (key === 'db') {
      if (!items.length) return ['none', 'No rows for this email.', 'nothing found'];
      const held = p.hold && items.includes('claim 11');
      return [held ? 'mix' : 'delete', held ? `Delete ${items.length - 1} rows. Claim 11 is on legal hold, keep it and record the reason.` : `Delete ${items.length} rows.`, held ? `${items.length - 1} delete, 1 hold` : `${items.length} delete`];
    }
    if (key === 'index') return items.length ? ['delete', `Delete ${items.join(' and ')} by the subject ID stored with each chunk.`, `${items.length} chunks`] : ['none', 'No chunks carry this subject ID.', 'nothing found'];
    if (key === 'logs') return items.length ? ['mask', `Mask the email in ${items.length} lines. Logs past 30 days are already gone.`, `${items.length} masked`] : ['none', 'No log lines mention this email.', 'nothing found'];
    if (key === 'evals') return items.length ? ['replace', 'Replace the real case with a synthetic one, so the eval still tests the same thing.', '1 replaced'] : ['none', 'No eval case uses this person.', 'nothing found'];
    if (key === 'cache') return items.length ? ['delete', 'Purge the cached answer keyed to this user.', '1 purged'] : ['none', 'Nothing cached for this user.', 'nothing found'];
    if (key === 'provider') return p.zdr ? ['none', 'Zero data retention: the provider stored nothing after each call.', 'nothing stored'] : ['ask', 'The provider keeps calls for a set period under its terms. Ask it to delete, under the DPA, and record the reply.', 'request sent'];
    if (key === 'model') return p.ft && items.length ? ['retrain', 'This person\u2019s chats were in the training set. Retrain without them at the next release and record the decision.', 'retrain planned'] : ['none', p.ft ? 'This person was not in the training set.' : 'No model was trained on customer data.', 'nothing to do'];
    return ['expire', 'Backups expire after 35 days. Re-apply this deletion if any backup is restored before then.', 'expire in 35 days'];
  }
  const COL = { delete: 'green', mask: 'green', replace: 'green', expire: 'orange', ask: 'orange', retrain: 'red', mix: 'orange', none: 'ink2' };
  const TAG = { delete: 'Delete', mask: 'Mask', replace: 'Replace', expire: 'Expire', ask: 'Request', retrain: 'Retrain', mix: 'Delete + hold', none: 'Nothing' };
  CW.trace('fdcompdsr', {
    title: 'Erase one person through the whole AI stack',
    sub: 'Pick a person or type an email, and set the legal hold, the provider\u2019s retention and whether a model was trained on customer chats. Each Step searches one store and decides delete, mask, replace, expire or keep with a reason.',
    ask: 'Ana asked the insurer to delete everything about her. The database row is gone. Is she really gone from the assistant?',
    rule: 'EVERY STORE, EVERY COPY. LEGAL HOLD WINS. WRITE DOWN WHY.',
    take: f => { const l = f[f.length - 1]; return l.retrain ? 'A fine tuned model is the hardest store to erase from. Keep personal data out of training sets from the start.' : `${l.done} of ${STORES.length} stores needed an action. The report lists every store, even the empty ones, so the customer can prove it.`; },
    W: 660, H: 420,
    params: [
      { k: 'who', label: 'Person', type: 'select', v: 'ana', opts: [['ana', 'Ana Silva'], ['ben', 'Ben Okafor'], ['mine', 'Another email']] },
      { k: 'email', label: 'Email', type: 'text', v: 'ana@example.com' },
      { k: 'hold', label: 'Claim 11 is under legal hold', type: 'check', v: true },
      { k: 'zdr', label: 'Provider has zero data retention', type: 'check', v: true },
      { k: 'ft', label: 'A model was fine tuned on support chats', type: 'check', v: false }
    ],
    change(z, k) {
      if (k === 'who' && PEOPLE[z.p.who]) z.set({ email: PEOPLE[z.p.who] });
      else if (k === 'email' && z.p.who !== 'mine') z.set({ who: 'mine' });
    },
    tips: [
      { t: 'Play Ana with a legal hold on one claim.', play: true },
      { t: 'Turn on the fine tuned model and see the hardest store.', set: { who: 'ana', email: 'ana@example.com', ft: true }, play: true },
      { t: 'Turn off zero data retention and see what you must ask the provider.', set: { zdr: false, ft: false }, play: true }
    ],
    code: {
      python: `def erase(email, stores, dry_run=True):
    report = []
@f     for store in stores:
@s         items = store.find(email)
@h         held = [i for i in items if i.legal_hold]
@a         action = store.erase(items, skip=held, dry_run=dry_run)
@w         report.append((store.name, len(items), action, "legal hold" if held else ""))
@r     return report`,
      typescript: `function erase(email: string, stores: Store[], dryRun = true) {
  const report: Row[] = [];
@f   for (const store of stores) {
@s     const items = store.find(email);
@h     const held = items.filter((i) => i.legalHold);
@a     const action = store.erase(items, { skip: held, dryRun });
@w     report.push({ store: store.name, found: items.length, action, reason: held.length ? "legal hold" : "" });
  }
@r   return report;
}`
    },
    frames(p) {
      const email = p.email.trim().toLowerCase();
      if (!/^[^@\s]+@[^@\s]+\.[a-z]{2,}$/.test(email)) throw new Error('Type an email address, such as ana@example.com.');
      const rows = STORES.map(([k, t]) => { const a = act(k, email, p); return { k, t, kind: a[0], say: a[1], short: a[2] }; });
      const fr = [{ n: 0, say: `A deletion request for <b>${FDZ.esc(email)}</b>. Search every store, not just the database.` }];
      rows.forEach((r, i) => fr.push({ n: i + 1, say: `<b>${r.t}</b>: ${r.say}`, calc: `${r.t.toLowerCase()}: ${r.short}`, line: r.kind === 'mix' ? ['s', 'h', 'a'] : ['s', 'a'] }));
      const done = rows.filter(r => r.kind !== 'none').length;
      const retrain = rows.some(r => r.kind === 'retrain');
      fr.push({ n: 9, say: `Write the report: every store, what was found, what was done and why anything was kept. ${DATA[email] ? 'Send it to the customer, who answers Ana within the one month limit.' : 'This email was found nowhere, and the report says so.'}`, calc: `report: ${STORES.length} stores`, line: ['w', 'r'] });
      fr.forEach(f => { f.rows = rows; f.done = done; f.retrain = retrain; });
      return fr;
    },
    paint(z, f) {
      const c = z.col, rh = 38, y0 = 10;
      f.rows.forEach((r, i) => {
        const y = y0 + i * rh, on = i < f.n, now = i === f.n - 1;
        FDZ.node(z, 16, y, 150, rh - 5, r.t, '', { on: now, col: 'accent', s: 10.5 });
        if (!on) { MLZ.rr(z.g, 176, y, z.W - 192, rh - 5, 8, { stroke: c.line, w: 1, dash: [5, 4] }); return; }
        const col = COL[r.kind];
        MLZ.rr(z.g, 176, y, z.W - 192, rh - 5, 8, { fill: FDZ.tint(z, col === 'ink2' ? 'yellow' : col, now ? 0.3 : 0.14), stroke: FDZ.col(z, col), w: now ? 2 : 1 });
        const pw = FDZ.pill(z, 184, y + 6, TAG[r.kind], col, { s: 10 });
        FDE4.box(z, r.say, 192 + pw, y + 3, z.W - 220 - pw, rh - 10, { s: 10.5, c: c.ink });
      });
      if (f.n === 9) FDZ.banner(z, f.retrain ? 'Report sent: retrain planned for the fine tuned model' : 'Report sent: every store searched and recorded', f.retrain ? undefined : true);
    }
  });
})();
