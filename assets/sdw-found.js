/* ===== System Design, section 1 Foundations: animations of chapters 1.1 (what a server is) and 1.2 (networking).
   Chapters 1.3 to 1.5 are in assets/sdw-found2.js. Helpers: assets/sdwidgets.js (SDZ) and assets/fdwidgets.js (FDZ). */

/* =====================================================================================================
   1.1  One request from the address bar to the database and back, hop by hop, with the time each hop adds
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const PRE = {
    first: ['First visit: nothing cached', 40, false, false, false],
    back: ['Coming back a minute later', 40, true, true, true],
    far: ['First visit from another continent', 150, false, false, false],
    miss: ['Warm connection, cache miss', 40, true, true, false]
  };
  function hops(p) {
    const rtt = p.rtt, L = [];
    L.push({ k: 'dns', name: 'DNS lookup', who: 'resolver', ms: p.dns ? 0 : rtt + 20, why: p.dns ? 'The browser already knows the address from its DNS cache, so this costs nothing.' : 'The browser asks a DNS resolver for the address of the name. One round trip to the resolver plus its own lookups.' });
    L.push({ k: 'tcp', name: 'TCP connect', who: 'load balancer', ms: p.reuse ? 0 : rtt, why: p.reuse ? 'An open connection is reused, so there is no new handshake.' : 'SYN, SYN-ACK, ACK. One round trip before any data can go.' });
    L.push({ k: 'tls', name: 'TLS 1.3 handshake', who: 'load balancer', ms: p.reuse ? 0 : rtt, why: p.reuse ? 'The reused connection is already encrypted.' : 'The client and server agree keys. TLS 1.3 needs one round trip for a new session.' });
    L.push({ k: 'req', name: 'Request to the edge', who: 'load balancer', ms: rtt / 2, why: 'The HTTP request travels to the load balancer, half a round trip.' });
    L.push({ k: 'lb', name: 'Load balancer picks a server', who: 'app server', ms: 1, why: 'The load balancer forwards the request to one healthy app server inside the data centre, about a millisecond.' });
    L.push({ k: 'app', name: 'App code runs', who: 'app server', ms: 5, why: 'The app server parses the request, checks the session and decides what data it needs.' });
    L.push({ k: 'cache', name: p.hit ? 'Cache hit' : 'Cache miss', who: 'cache', ms: 1, why: p.hit ? 'The answer is in the in-memory cache, so the database is skipped.' : 'The cache does not have it, so the app must ask the database.' });
    if (!p.hit) L.push({ k: 'db', name: 'Database query', who: 'database', ms: 10, why: 'The database reads rows from memory or disk and returns them. Then the app writes the result into the cache for next time.' });
    L.push({ k: 'resp', name: 'Response back to you', who: 'browser', ms: rtt / 2, why: 'The response travels back over the same connection, the other half of the round trip.' });
    return L;
  }
  CW.trace('sdreqpath', {
    title: 'One request, hop by hop',
    sub: 'Choose how far away you are and what is already warm. Each Step adds one hop of the journey from the address bar to the database and back, with the time it costs.',
    ask: 'You type a web address and press Enter. The page takes 300 ms the first time and 50 ms the next time. Where did the other 250 ms go?',
    rule: 'TOTAL TIME = SUM OF EVERY HOP.  A ROUND TRIP (RTT) IS THE COST OF EACH HANDSHAKE',
    take: f => { const l = f[f.length - 1]; const net = l.hops.filter(h => ['dns', 'tcp', 'tls', 'req', 'resp'].includes(h.k)).reduce((a, h) => a + h.ms, 0); return `This request took ${SDZ.r(l.total, 0)} ms and ${SDZ.r(net, 0)} ms of it was the network. Most of a fast page is round trips, so designs win by reusing connections, caching and moving servers closer to users.`; },
    W: 660, H: 410,
    params: [
      { k: 'pick', label: 'Example', type: 'select', v: 'first', opts: Object.entries(PRE).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own settings']]) },
      { k: 'rtt', label: 'Round trip to the server (ms)', min: 2, max: 300, v: 40 },
      { k: 'dns', label: 'Address already in the DNS cache', type: 'check', v: false },
      { k: 'reuse', label: 'Reuse an open connection', type: 'check', v: false },
      { k: 'hit', label: 'Answer is in the cache', type: 'check', v: false }
    ],
    change(z, k) {
      if (k === 'pick' && PRE[z.p.pick]) { const t = PRE[z.p.pick]; z.set({ rtt: t[1], dns: t[2], reuse: t[3], hit: t[4] }); }
      else if (k !== 'pick' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the first visit. DNS, TCP and TLS each cost a round trip before the request even leaves.', set: { pick: 'first', rtt: 40, dns: false, reuse: false, hit: false }, play: true },
      { t: 'Now the return visit. The same page needs only the request, the app and the response.', set: { pick: 'back', rtt: 40, dns: true, reuse: true, hit: true }, play: true },
      { t: 'Move the user to another continent with a 150 ms round trip. The handshakes now dominate everything.', set: { pick: 'far', rtt: 150, dns: false, reuse: false, hit: false }, play: true }
    ],
    code: {
      python: `def request_time(rtt, dns_cached, reuse, cache_hit):
@t0     total = 0
@dns     if not dns_cached: total += rtt + 20     # ask the resolver
@tcp     if not reuse: total += rtt              # SYN, SYN-ACK, ACK
@tls     if not reuse: total += rtt              # TLS 1.3 key exchange
@req     total += rtt / 2                        # request travels out
@app     total += 1 + 5                          # load balancer, app code
@cache     total += 1                              # look in the cache
@db     if not cache_hit: total += 10           # ask the database
@resp     total += rtt / 2                        # response travels back
@ret     return total`
    },
    frames(p) {
      const L = hops(p);
      const fr = [];
      let t = 0;
      fr.push({ n: 0, t: 0, say: `The journey starts in your browser. The server is ${p.rtt} ms away for one round trip, there and back.`, calc: `RTT = ${p.rtt} ms`, line: 't0' });
      L.forEach((h, i) => {
        const t0 = t; t += h.ms;
        fr.push({ n: i + 1, t, say: `${h.name} adds ${SDZ.ms(h.ms)}. ${h.why}`, calc: `${h.name}: ${SDZ.r(t0, 1)} + ${SDZ.r(h.ms, 1)} = ${SDZ.r(t, 1)} ms`, line: h.k === 'lb' ? 'app' : h.k });
      });
      fr.push({ n: L.length, t, fin: true, say: `The page arrives after ${SDZ.r(t, 0)} ms in total. Every hop is added up, and the network round trips are the biggest part.`, calc: `total = ${SDZ.r(t, 0)} ms`, line: 'ret' });
      return fr.map(f => Object.assign(f, { hops: L, total: t, p: { ...p } }));
    },
    paint(z, f) {
      const c = z.col, L = f.hops;
      const WHO = ['browser', 'resolver', 'load balancer', 'app server', 'cache', 'database'];
      const bw = (z.W - 28 - 5 * 8) / 6;
      const cur = f.n ? L[f.n - 1] : null;
      WHO.forEach((w, i) => {
        const used = L.slice(0, f.n).some(h => h.who === w) || w === 'browser';
        const on = cur && cur.who === w;
        const skip = (w === 'resolver' && f.p.dns) || (w === 'database' && f.p.hit);
        FDZ.node(z, 14 + i * (bw + 8), 12, bw, 46, w[0].toUpperCase() + w.slice(1), '', { on, dim: !used || skip, col: on ? 'accent' : used ? 'green' : undefined, tag: skip ? 'skip' : '' });
      });
      // the waterfall
      const X0 = 196, X1 = z.W - 20, top = 78, rowH = Math.min(30, (z.H - top - 70) / L.length);
      const scale = (X1 - X0) / Math.max(1, f.total);
      D.text(z.g, 'hop', 14, top - 4, { s: 11, b: true, c: c.ink2 });
      D.text(z.g, 'time line, 0 to ' + SDZ.r(f.total, 0) + ' ms', X0, top - 4, { s: 11, b: true, c: c.ink2 });
      let t = 0;
      L.forEach((h, i) => {
        const y = top + 6 + i * rowH, shown = i < f.n;
        D.text(z.g, h.name, 14, y + rowH / 2 + 4, { s: MLZ.fit(z.g, h.name, 170, 12, {}), c: shown ? c.ink : c.ink2 });
        D.line(z.g, X0, y + rowH - 2, X1, y + rowH - 2, c.line, 0.6);
        if (shown) {
          const net = ['dns', 'tcp', 'tls', 'req', 'resp'].includes(h.k);
          if (h.ms > 0) MLZ.rr(z.g, X0 + t * scale, y + 4, Math.max(3, h.ms * scale), rowH - 10, 4, { fill: FDZ.col(z, net ? 'orange' : h.k === 'db' ? 'purple' : 'green') });
          const lab = h.ms > 0 ? SDZ.ms(h.ms) : 'free';
          const lx = X0 + (t + h.ms) * scale + 6, right = lx + MLZ.tw(z.g, lab, { s: 11, b: true }) > X1;
          D.text(z.g, lab, right ? X0 + t * scale - 6 : lx, y + rowH / 2 + 3, { a: right ? 'right' : 'left', s: 11, b: true, c: c.ink });
        }
        t += h.ms;
      });
      // legend and total
      const ly = z.H - 40;
      [['orange', 'network round trips'], ['green', 'servers and cache'], ['purple', 'database']].forEach(([k, s], i) => {
        MLZ.rr(z.g, 14 + i * 170, ly - 22, 12, 12, 3, { fill: FDZ.col(z, k) });
        D.text(z.g, s, 32 + i * 170, ly - 12, { s: 11.5, c: c.ink2 });
      });
      if (f.fin) FDZ.banner(z, `Page arrives after ${SDZ.r(f.total, 0)} ms`, f.total < 200);
    }
  });
})();

/* =====================================================================================================
   1.1  A server is a program listening on a port: the OS hands each connection to the right process,
        and a pool of workers serves them while the rest wait in the backlog
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const PROCS = { 22: 'sshd', 443: 'web server', 5432: 'postgres', 6379: 'redis' };
  const parse = s => String(s).split(/[\s,]+/).filter(Boolean).map(x => { const n = +x; if (!Number.isInteger(n) || n < 1 || n > 65535) throw new Error('Each request needs a port number from 1 to 65535, for example 443.'); return n; });
  CW.trace('sdports', {
    title: 'Ports, processes and workers',
    sub: 'Type the ports that requests arrive on. Each Step delivers one request: the operating system finds the process listening on that port, and the web server gives it to a free worker or puts it in the backlog.',
    ask: 'One machine runs a web server, a database and SSH at the same time. When a packet arrives, how does the machine know which program it is for?',
    rule: 'IP ADDRESS FINDS THE MACHINE.  PORT FINDS THE PROCESS.  A WORKER SERVES ONE REQUEST AT A TIME',
    take: f => { const l = f[f.length - 1]; return l.refused ? `${l.refused} request${l.refused > 1 ? 's were' : ' was'} refused because no process listens on that port. ${l.waitMax ? 'The web server had to queue ' + l.waitMax + ' in its backlog because every worker was busy.' : ''} A server is just a program that listens on a port and answers.` : l.waitMax ? `Every request found its process, but the web server had only ${l.p.workers} worker${l.p.workers > 1 ? 's' : ''}, so up to ${l.waitMax} waited in the backlog. More workers or faster requests shrink the line.` : 'Every request found its process and a free worker. A server is just a program that listens on a port and answers.'; },
    W: 660, H: 390,
    params: [
      { k: 'reqs', label: 'Ports of arriving requests', type: 'text', v: '443 443 5432 443 8080 443 22 443' },
      { k: 'workers', label: 'Web server workers', min: 1, max: 6, v: 2 },
      { k: 'hold', label: 'Steps one web request holds a worker', min: 1, max: 4, v: 3 }
    ],
    tips: [
      { t: 'Play the default list. Port 8080 is refused, and the backlog fills when both workers are busy.', set: { reqs: '443 443 5432 443 8080 443 22 443', workers: 2, hold: 3 }, play: true },
      { t: 'Give the web server 6 workers. Nobody waits now.', set: { reqs: '443 443 5432 443 8080 443 22 443', workers: 6, hold: 3 }, play: true },
      { t: 'Send six web requests to a single worker and watch the backlog grow.', set: { reqs: '443 443 443 443 443 443', workers: 1, hold: 2 }, play: true }
    ],
    code: {
      python: `def deliver(port, listening, pool, backlog):
@look     process = listening.get(port)
@none     if process is None:
@ref         return "connection refused"
@web     if process == "web server":
@free         if pool.has_free_worker():
@take             return pool.start(port)
@wait         backlog.append(port)          # waits for a worker
@other     return process + " handles it"`
    },
    frames(p) {
      const reqs = parse(p.reqs);
      if (!reqs.length) throw new Error('Type at least one port, for example 443.');
      if (reqs.length > 14) throw new Error('Type at most 14 ports so the picture stays readable.');
      let workers = Array(p.workers).fill(0), backlog = 0, waitMax = 0, refused = 0;
      const fr = [{ i: -1, workers: workers.slice(), backlog, say: 'The machine has one IP address and four programs listening on ports 22, 443, 5432 and 6379.', calc: 'listening: 22, 443, 5432, 6379', line: 'look', refused, waitMax }];
      reqs.forEach((port, i) => {
        // one step of time passes: busy workers count down and the backlog moves in
        workers = workers.map(w => Math.max(0, w - 1));
        while (backlog > 0 && workers.includes(0)) { workers[workers.indexOf(0)] = p.hold; backlog--; }
        const proc = PROCS[port];
        let say, calc, line, res;
        if (!proc) { refused++; res = 'refused'; say = `A request for port ${port} is refused. No program listens on ${port}, so the operating system answers with a reset.`; calc = `port ${port}: nobody listens, refused`; line = ['look', 'none', 'ref']; }
        else if (proc !== 'web server') { res = proc; say = `A request for port ${port} goes to ${proc}. The operating system looks up the port and hands the connection to that process.`; calc = `port ${port}: ${proc}`; line = ['look', 'other']; }
        else if (workers.includes(0)) { workers[workers.indexOf(0)] = p.hold; res = 'worker'; say = `A web request on port 443 gets a free worker. It holds that worker for ${p.hold} steps while it runs.`; calc = `port 443: worker ${workers.indexOf(p.hold) + 1} busy`; line = ['look', 'web', 'free', 'take']; }
        else { backlog++; waitMax = Math.max(waitMax, backlog); res = 'backlog'; say = `A web request on port 443 waits in the backlog. Every worker is busy, so it queues until one is free.`; calc = `port 443: backlog ${backlog}`; line = ['look', 'web', 'wait']; }
        fr.push({ i, port, res, workers: workers.slice(), backlog, say, calc, line, refused, waitMax });
      });
      return fr.map(f => Object.assign(f, { reqs, p: { ...p }, last: undefined }));
    },
    paint(z, f) {
      const c = z.col, p = f.p;
      // the incoming requests along the top
      const n = f.reqs.length, cw = Math.min(40, (z.W - 28) / n - 4);
      f.reqs.forEach((port, i) => {
        const x = 14 + i * (cw + 4), on = i === f.i, done = i < f.i;
        MLZ.rr(z.g, x, 12, cw, 24, 6, { fill: on ? FDZ.tint(z, 'accent', 0.35) : done ? c.bg : c.surf, stroke: on ? FDZ.col(z, 'accent') : c.line, w: on ? 2 : 1 });
        D.text(z.g, String(port), x + cw / 2, 25, { a: 'center', bl: 'middle', s: MLZ.fit(z.g, String(port), cw - 4, 11, { b: true }), b: true, c: done ? c.ink2 : c.ink });
      });
      // the machine
      MLZ.rr(z.g, 14, 50, z.W - 28, z.H - 104, 12, { fill: FDZ.tint(z, 'cv', 0.06), stroke: c.line, w: 1.4 });
      D.text(z.g, 'One machine, IP 203.0.113.10, operating system routes by port', 26, 70, { s: 12, b: true, c: c.ink2 });
      const ports = [22, 443, 5432, 6379], bw = (z.W - 60 - 3 * 10) / 4;
      ports.forEach((pt, i) => {
        const x = 30 + i * (bw + 10), on = f.port === pt;
        FDZ.node(z, x, 84, bw, 50, ':' + pt, PROCS[pt], { on, col: on ? 'accent' : undefined });
      });
      // web server workers and backlog
      const wy = 150;
      D.text(z.g, 'Web server on :443', 30, wy + 10, { s: 12, b: true, c: c.ink });
      const ww = Math.min(80, (z.W - 200) / p.workers - 8);
      f.workers.forEach((w, i) => {
        const x = 30 + i * (ww + 8);
        MLZ.rr(z.g, x, wy + 20, ww, 40, 8, { fill: w ? FDZ.tint(z, 'green', 0.35) : c.surf, stroke: w ? FDZ.col(z, 'green') : c.line, w: 1.4 });
        D.text(z.g, 'worker ' + (i + 1), x + ww / 2, wy + 35, { a: 'center', s: MLZ.fit(z.g, 'worker ' + (i + 1), ww - 6, 11, { b: true }), b: true, c: c.ink });
        D.text(z.g, w ? 'busy ' + w : 'free', x + ww / 2, wy + 51, { a: 'center', s: 10.5, c: c.ink2 });
      });
      const bx = z.W - 160;
      MLZ.rr(z.g, bx, wy + 20, 130, 40, 8, { fill: c.surf, stroke: f.backlog ? FDZ.col(z, 'orange') : c.line, w: f.backlog ? 2 : 1.2 });
      D.text(z.g, 'backlog: ' + f.backlog, bx + 65, wy + 44, { a: 'center', s: 12.5, b: true, c: c.ink });
      // what happened to this request
      if (f.i >= 0) {
        const t = f.res === 'refused' ? `:${f.port} refused, nobody listens` : f.res === 'backlog' ? ':443 waits in the backlog' : f.res === 'worker' ? ':443 served by a worker' : `:${f.port} handled by ${f.res}`;
        FDZ.node(z, 30, wy + 76, z.W - 60, 40, 'This request', t, { on: true, col: f.res === 'refused' ? 'red' : f.res === 'backlog' ? 'orange' : 'green', s: 11.5 });
      }
      if (f.i === f.reqs.length - 1) FDZ.banner(z, `${f.refused} refused, up to ${f.waitMax} waited`, !f.refused && !f.waitMax);
    }
  });
})();

/* =====================================================================================================
   1.2  Handshakes: how many round trips before the first byte, for TCP + TLS 1.2, TCP + TLS 1.3, QUIC and 0-RTT
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const P = {
    tls12: { name: 'HTTP/1.1 or HTTP/2 over TCP + TLS 1.2', flights: [['c', 'SYN'], ['s', 'SYN-ACK'], ['c', 'ACK + ClientHello'], ['s', 'ServerHello, certificate'], ['c', 'key exchange, Finished'], ['s', 'Finished'], ['c', 'GET /'], ['s', '200 OK, first byte']], why: 'TCP needs one round trip, then TLS 1.2 needs two more before the request can go.' },
    tls13: { name: 'HTTP/2 over TCP + TLS 1.3', flights: [['c', 'SYN'], ['s', 'SYN-ACK'], ['c', 'ACK + ClientHello, key share'], ['s', 'ServerHello, cert, Finished'], ['c', 'Finished + GET /'], ['s', '200 OK, first byte']], why: 'TLS 1.3 sends the key share in the first message, so encryption costs one round trip instead of two.' },
    quic: { name: 'HTTP/3 over QUIC (new connection)', flights: [['c', 'Initial: ClientHello'], ['s', 'Handshake: cert, Finished'], ['c', 'Finished + GET /'], ['s', '200 OK, first byte']], why: 'QUIC runs the transport and the TLS 1.3 handshake together over UDP, so a new connection costs one round trip.' },
    zero: { name: 'HTTP/3 over QUIC with 0-RTT resumption', flights: [['c', 'ClientHello + early data GET /'], ['s', '200 OK, first byte']], why: 'A client that talked to this server before can send its request in the very first flight, using a saved key. The server must only accept 0-RTT for requests that are safe to replay.' }
  };
  CW.trace('sdhandshake', {
    title: 'Round trips before the first byte',
    sub: 'Pick a protocol stack and the round trip time. Each Step sends one flight of packets between the client and the server. The notepad counts round trips until the first byte of the page arrives.',
    ask: 'Your users in Sydney talk to a server in Virginia with a 200 ms round trip. Why does switching to HTTP/3 make their first page faster even though the server code did not change?',
    rule: 'TIME TO FIRST BYTE ≈ (HANDSHAKE ROUND TRIPS + 1) × RTT + SERVER TIME',
    take: f => { const l = f[f.length - 1]; return `${l.pr.name} needs ${l.rtts} round trip${l.rtts > 1 ? 's' : ''} before the first byte, which is ${SDZ.r(l.ttfb, 0)} ms at ${l.p.rtt} ms per round trip. Far away users feel every round trip, so fewer handshakes and reused connections matter more than faster code.`; },
    W: 660, H: 420,
    params: [
      { k: 'proto', label: 'Protocol stack', type: 'select', v: 'tls12', opts: Object.entries(P).map(([k, t]) => [k, t.name]) },
      { k: 'rtt', label: 'Round trip time (ms)', min: 5, max: 300, v: 100 },
      { k: 'srv', label: 'Server think time (ms)', min: 0, max: 200, v: 20 }
    ],
    tips: [
      { t: 'Play TLS 1.2 over TCP. Three round trips go by before the GET is sent.', set: { proto: 'tls12', rtt: 100, srv: 20 }, play: true },
      { t: 'Switch to TLS 1.3. One round trip disappears.', set: { proto: 'tls13', rtt: 100, srv: 20 }, play: true },
      { t: 'Try QUIC with 0-RTT at 200 ms. The request leaves in the very first packet.', set: { proto: 'zero', rtt: 200, srv: 20 }, play: true }
    ],
    code: {
      python: `def time_to_first_byte(stack, rtt, server_ms):
@hs     handshake = {"tcp+tls1.2": 3, "tcp+tls1.3": 2,
@hs2                 "quic": 1, "quic 0-rtt": 0}[stack]
@req     trips = handshake + 1          # the request and its reply
@srv     return trips * rtt + server_ms`
    },
    frames(p) {
      const pr = P[p.proto], F = pr.flights, rtts = F.length / 2, ttfb = rtts * p.rtt + p.srv;
      const fr = [{ k: 0, say: `The client starts with nothing open. ${pr.why}`, calc: `${pr.name}`, line: ['hs', 'hs2'] }];
      F.forEach((fl, i) => {
        const trip = Math.floor(i / 2) + 1, last = i === F.length - 1;
        const half = (i + 1) * p.rtt / 2 + (last ? p.srv : 0);
        fr.push({ k: i + 1, say: `${fl[0] === 'c' ? 'The client sends' : 'The server answers'} ${fl[1]}. ${fl[0] === 's' ? 'Round trip ' + trip + ' is complete.' : 'It takes half a round trip to arrive.'}${last ? ' The first byte of the page is here.' : ''}`, calc: `${fl[1]}: t = ${SDZ.r(half, 0)} ms${last && p.srv ? ' (with ' + p.srv + ' ms server time)' : ''}`, line: last ? ['req', 'srv'] : (i < F.length - 2 ? ['hs', 'hs2'] : 'req') });
      });
      fr.push({ k: F.length, fin: true, say: `The first byte arrived after ${rtts} round trips. That is ${rtts} × ${p.rtt} + ${p.srv} = ${SDZ.r(ttfb, 0)} ms.`, calc: `TTFB = ${rtts} × ${p.rtt} + ${p.srv} = ${SDZ.r(ttfb, 0)} ms`, line: 'srv' });
      return fr.map(f => Object.assign(f, { pr, rtts, ttfb, p: { ...p } }));
    },
    paint(z, f) {
      const c = z.col, F = f.pr.flights;
      const top = 14, bottom = z.H - 60;
      const xs = SDZ.lanes(z, ['Client', 'Server'], 110, z.W - 110, top, bottom, { col: 'cv' });
      const step = Math.min(38, (bottom - top - 50) / F.length);
      for (let i = 0; i < f.k; i++) {
        const fl = F[i], y1 = top + 44 + i * step, y2 = y1 + step - 6, last = i === F.length - 1;
        const [a, b] = fl[0] === 'c' ? [xs[0], xs[1]] : [xs[1], xs[0]];
        SDZ.msg(z, a, b, y1, y2, fl[1], { col: last ? 'green' : fl[1].includes('GET') ? 'purple' : fl[0] === 'c' ? 'accent' : 'orange' });
        if (fl[0] === 's') D.text(z.g, 'RTT ' + Math.ceil((i + 1) / 2), 14, y2 + 4, { s: 11, b: true, c: c.ink2 });
      }
      const done = Math.floor(f.k / 2);
      D.text(z.g, `${done} of ${f.rtts} round trips`, z.W - 14, z.H - 46, { a: 'right', s: 12, b: true, c: c.ink });
      if (f.fin) FDZ.banner(z, `First byte after ${SDZ.r(f.ttfb, 0)} ms (${f.rtts} round trips)`, f.rtts <= 2);
    }
  });
})();

/* =====================================================================================================
   1.2  Head of line blocking: one lost packet with HTTP/1.1, HTTP/2 over TCP and HTTP/3 over QUIC
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const NAMES = { h1: 'HTTP/1.1, one connection', h2: 'HTTP/2 over one TCP connection', h3: 'HTTP/3 over QUIC' };
  const STREAMS = ['html', 'css', 'js'];
  // packets in the order they are sent: HTTP/1.1 sends one file after another, HTTP/2 and 3 interleave the streams
  function order(proto, per) {
    const out = [];
    if (proto === 'h1') STREAMS.forEach((s, si) => { for (let j = 0; j < per; j++) out.push({ s: si, j }); });
    else for (let j = 0; j < per; j++) STREAMS.forEach((s, si) => out.push({ s: si, j }));
    return out.map((x, i) => Object.assign(x, { n: i + 1 }));
  }
  function sim(p) {
    const per = p.per, pk = order(p.proto, per), lost = p.lost;
    if (lost > pk.length) throw new Error(`There are only ${pk.length} packets. Pick a lost packet from 0 (none) to ${pk.length}.`);
    // ticks: packet i arrives at tick i, the lost one arrives again after the retransmit delay
    const arrive = pk.map((x, i) => i + 1 + (x.n === lost ? p.delay : 0));
    const ticks = Math.max(...arrive);
    const rows = [];
    for (let t = 1; t <= ticks; t++) {
      // what the application can read at tick t
      const got = pk.map((x, i) => arrive[i] <= t);
      const usable = pk.map((x, i) => {
        if (!got[i]) return false;
        if (p.proto === 'h3') return pk.every((y, k) => y.s !== x.s || y.j > x.j || got[k]);   // only its own stream must be in order
        return pk.every((y, k) => k > i || got[k]);                                             // TCP: every earlier byte first
      });
      const done = STREAMS.map((_, si) => pk.every((x, i) => x.s !== si || usable[i]));
      rows.push({ t, got, usable, done });
    }
    const finish = STREAMS.map((_, si) => { const r = rows.find(r => r.done[si]); return r ? r.t : ticks; });
    return { pk, arrive, rows, finish, ticks };
  }
  CW.trace('sdhol', {
    title: 'One lost packet: who has to wait?',
    sub: 'Three files (HTML, CSS, JS) are sent as packets. Pick the protocol and which packet is lost. Each Step is one moment in time: arrived packets are coloured, and a file is ready only when the program may read all of it.',
    ask: 'On a train with a patchy mobile signal, one packet out of hundreds is lost. Why does HTTP/2 sometimes feel slower than HTTP/1.1 there, and what does HTTP/3 change?',
    rule: 'TCP DELIVERS BYTES IN ORDER, SO ONE LOSS STALLS EVERY STREAM.  QUIC ORDERS EACH STREAM ON ITS OWN',
    take: f => { const l = f[f.length - 1]; if (!l.p.lost) return 'With no loss, every protocol delivers the files as fast as the packets arrive.'; const lostS = STREAMS[l.pk[l.p.lost - 1].s]; return l.p.proto === 'h3' ? `Only ${lostS.toUpperCase()} waited for the resent packet. QUIC keeps each stream in order on its own, so one loss blocks one stream, not all of them.` : l.p.proto === 'h2' ? `All three files waited for one resent ${lostS.toUpperCase()} packet, because TCP hands bytes to HTTP/2 strictly in order. That is TCP head of line blocking.` : `HTTP/1.1 sends one file after another, so the loss in ${lostS.toUpperCase()} delayed it and every file behind it on this connection.`; },
    W: 660, H: 400,
    params: [
      { k: 'proto', label: 'Protocol', type: 'select', v: 'h2', opts: Object.entries(NAMES) },
      { k: 'lost', label: 'Lost packet number (0 for none)', min: 0, max: 12, v: 1 },
      { k: 'per', label: 'Packets per file', min: 2, max: 4, v: 3 },
      { k: 'delay', label: 'Moments until the resent packet arrives', min: 1, max: 12, v: 10 }
    ],
    tips: [
      { t: 'Play HTTP/2 with packet 1 lost. CSS and JS arrive but must wait for the HTML packet.', set: { proto: 'h2', lost: 1, per: 3, delay: 10 }, play: true },
      { t: 'Same loss with HTTP/3. CSS and JS are ready on time, only HTML waits.', set: { proto: 'h3', lost: 1, per: 3, delay: 10 }, play: true },
      { t: 'Set lost to 0. With no loss the protocols look the same.', set: { proto: 'h2', lost: 0, per: 3, delay: 10 }, play: true }
    ],
    code: {
      python: `def readable(packet, received, protocol):
@got     if packet not in received:
@no         return False
@quic     if protocol == "http/3":     # each stream in order on its own
@q2         return all(p in received for p in earlier_in_stream(packet))
@tcp     return all(p in received for p in earlier_on_wire(packet))`
    },
    frames(p) {
      const s = sim(p), fr = [];
      fr.push({ r: null, say: `${s.pk.length} packets are sent, one per moment. ${p.lost ? 'Packet ' + p.lost + ' will be lost and sent again.' : 'No packet is lost.'}`, calc: `${NAMES[p.proto]}, ${s.pk.length} packets`, line: 'got' });
      let prev = [false, false, false];
      s.rows.forEach(r => {
        const nowArr = s.pk.filter((x, i) => s.arrive[i] === r.t).map(x => x.n);
        const ready = STREAMS.filter((_, si) => r.done[si] && !prev[si]).map(x => x.toUpperCase());
        const blocked = s.pk.filter((x, i) => r.got[i] && !r.usable[i]).length;
        const first = nowArr.length ? `Packet ${nowArr.join(', ')} arrives${nowArr.includes(p.lost) ? ' after being resent' : ''}.` : 'Nothing new arrives this moment.';
        fr.push({ r, say: `${first} ${blocked ? blocked + ' packet' + (blocked > 1 ? 's have' : ' has') + ' arrived but cannot be read yet, they wait behind the missing one.' : ''}${ready.length ? ' ' + ready.join(' and ') + ' is ready.' : ''}`, calc: `t=${r.t}: ready ${STREAMS.filter((_, si) => r.done[si]).map(x => x.toUpperCase()).join(', ') || 'none'}${blocked ? ', ' + blocked + ' blocked' : ''}`, line: blocked ? (p.proto === 'h3' ? ['got', 'quic', 'q2'] : ['got', 'tcp']) : 'got' });
        prev = r.done.slice();
      });
      fr.push({ r: s.rows[s.rows.length - 1], fin: true, say: `Every file is ready. HTML at moment ${s.finish[0]}, CSS at ${s.finish[1]}, JS at ${s.finish[2]}.`, calc: `ready at: HTML ${s.finish[0]}, CSS ${s.finish[1]}, JS ${s.finish[2]}`, line: p.proto === 'h3' ? 'q2' : 'tcp' });
      return fr.map(f => Object.assign(f, s, { p: { ...p } }));
    },
    paint(z, f) {
      const c = z.col, n = f.pk.length;
      const COL = ['accent', 'purple', 'orange'];
      const cw = Math.min(46, (z.W - 120) / n - 4);
      D.text(z.g, 'sent', 14, 34, { s: 11.5, b: true, c: c.ink2 });
      D.text(z.g, 'arrived', 14, 92, { s: 11.5, b: true, c: c.ink2 });
      f.pk.forEach((x, i) => {
        const X = 90 + i * (cw + 4);
        MLZ.rr(z.g, X, 16, cw, 26, 5, { fill: FDZ.tint(z, COL[x.s], 0.3), stroke: FDZ.col(z, COL[x.s]), w: 1 });
        D.text(z.g, STREAMS[x.s] + (x.j + 1), X + cw / 2, 30, { a: 'center', bl: 'middle', s: MLZ.fit(z.g, 'html3', cw - 4, 11, { b: true }), b: true, c: c.ink });
        D.text(z.g, '#' + x.n, X + cw / 2, 54, { a: 'center', s: 10, c: x.n === f.p.lost ? c.red : c.ink2 });
        const r = f.r, got = r && r.got[i], use = r && r.usable[i];
        MLZ.rr(z.g, X, 74, cw, 26, 5, { fill: got ? (use ? FDZ.tint(z, 'green', 0.4) : FDZ.tint(z, 'red', 0.3)) : c.surf, stroke: got ? FDZ.col(z, use ? 'green' : 'red') : c.line, w: got ? 1.6 : 1, dash: got ? undefined : [3, 3] });
        if (got) D.text(z.g, use ? 'read' : 'wait', X + cw / 2, 88, { a: 'center', bl: 'middle', s: MLZ.fit(z.g, 'wait', cw - 4, 10.5, { b: true }), b: true, c: c.ink });
      });
      // the three files
      const y0 = 130, bw = (z.W - 28 - 20) / 3;
      STREAMS.forEach((s, si) => {
        const done = f.r && f.r.done[si];
        FDZ.node(z, 14 + si * (bw + 10), y0, bw, 56, s.toUpperCase(), done ? 'ready at moment ' + f.finish[si] : 'not ready yet', { on: done, col: done ? 'green' : COL[si] });
      });
      // a time line of when each file finished
      const T0 = 90, T1 = z.W - 30, ty = y0 + 86, tmax = f.ticks;
      D.text(z.g, 'moment', 14, ty + 4, { s: 11, b: true, c: c.ink2 });
      D.line(z.g, T0, ty, T1, ty, c.ink2, 1.2);
      for (let t = 1; t <= tmax; t++) { const x = T0 + (T1 - T0) * (t - 1) / Math.max(1, tmax - 1); D.line(z.g, x, ty - 4, x, ty + 4, c.ink2, 1); D.text(z.g, String(t), x, ty + 18, { a: 'center', s: 10, c: c.ink2 }); }
      if (f.r) {
        const x = T0 + (T1 - T0) * (f.r.t - 1) / Math.max(1, tmax - 1);
        D.circle(z.g, x, ty, 6, { fill: FDZ.col(z, 'accent') });
      }
      STREAMS.forEach((s, si) => {
        if (!(f.r && f.r.done[si])) return;
        const x = T0 + (T1 - T0) * (f.finish[si] - 1) / Math.max(1, tmax - 1), y = ty + 34 + si * 18;
        D.line(z.g, T0, y, x, y, FDZ.col(z, COL[si]), 5);
        D.text(z.g, s.toUpperCase(), x + 6, y + 4, { s: 10.5, b: true, c: c.ink });
      });
      if (f.fin) FDZ.banner(z, `Last file ready at moment ${Math.max(...f.finish)}`, f.p.proto === 'h3' || !f.p.lost);
    }
  });
})();

/* =====================================================================================================
   1.2  DNS TTL: you move a service to a new address, and resolvers keep the old answer until their copy expires
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  // when each resolver last asked before the change, in minutes before it (made up, spread across the TTL)
  const CLIENTS = ['ISP resolver A', 'ISP resolver B', 'Office resolver', 'Phone network', 'Public resolver'];
  const FRAC = [0.1, 0.35, 0.6, 0.85, 0.98];
  CW.trace('sddnsttl', {
    title: 'DNS TTL: how long the old address lives',
    sub: 'You change the address of your service at minute 0 and switch the old server off. Set the TTL. Each Step moves time forward. Resolvers that asked shortly before the change keep sending users to the old, dead address until their copy expires.',
    ask: 'At 10:00 you point www at a new load balancer and switch the old one off. Why do some users still reach the old one at 10:40, and how could you have avoided it?',
    rule: 'A RESOLVER MAY KEEP AN ANSWER FOR UP TO TTL SECONDS.  LOWER THE TTL DAYS BEFORE A MOVE, NOT ON THE DAY',
    take: f => { const l = f[f.length - 1]; return l.p.lower ? `With the TTL lowered to 60 seconds a day earlier, every resolver had the new address within a minute. Lower the TTL well before a planned move, then raise it again.` : `With a TTL of ${l.p.ttl} minutes, the last resolver kept the old address until minute ${SDZ.r(l.lastOld, 1)}. Users behind it saw errors all that time. Plan moves with a low TTL set at least one old TTL in advance.`; },
    W: 660, H: 380,
    params: [
      { k: 'ttl', label: 'TTL of the record (minutes)', min: 1, max: 120, v: 60 },
      { k: 'lower', label: 'Lowered the TTL to 1 minute the day before', type: 'check', v: false },
      { k: 'every', label: 'Minutes per Step', min: 1, max: 30, v: 10 }
    ],
    tips: [
      { t: 'Play a 60 minute TTL. Some resolvers send users to the dead address for almost an hour.', set: { ttl: 60, lower: false, every: 10 }, play: true },
      { t: 'Tick the box that lowers the TTL the day before. Everyone moves within a minute.', set: { ttl: 60, lower: true, every: 1 }, play: true },
      { t: 'Try a 5 minute TTL with 1 minute steps. Short TTLs move fast but mean more DNS queries every day.', set: { ttl: 5, lower: false, every: 1 }, play: true }
    ],
    code: {
      python: `def address_seen(resolver, now, ttl):
@exp     expires = resolver.asked_at + ttl
@old     if now < expires:
@keep         return resolver.cached_answer   # still the old address
@ask     resolver.asked_at = now
@new     resolver.cached_answer = lookup()   # the new address
@ret     return resolver.cached_answer`
    },
    frames(p) {
      const ttl = p.lower ? 1 : p.ttl;
      const asked = FRAC.map(x => -x * ttl);           // minutes before the change
      const expires = asked.map(a => a + ttl);
      const lastOld = Math.max(...expires);
      const end = Math.max(p.every, Math.ceil(lastOld / p.every) * p.every);
      const fr = [{ t: 0, say: `At minute 0 the record changes from the old address to the new one, and the old server is switched off. The TTL in caches is ${ttl} minute${ttl > 1 ? 's' : ''}.`, calc: `TTL = ${ttl} min${p.lower ? ' (lowered the day before)' : ''}`, line: 'exp' }];
      for (let t = p.every; t <= end; t += p.every) {
        const old = expires.filter(e => e > t).length;
        fr.push({ t, say: `Minute ${t}: ${old} of ${CLIENTS.length} resolvers still hold the old address. ${old ? 'Their users get errors, because the old server is off.' : 'Every resolver has asked again and has the new address.'}`, calc: `t=${t} min: ${old} old, ${CLIENTS.length - old} new`, line: old ? ['old', 'keep'] : ['ask', 'new', 'ret'] });
      }
      fr[fr.length - 1].fin = true;
      return fr.map(f => Object.assign(f, { ttl, asked, expires, lastOld, end, p: { ...p } }));
    },
    paint(z, f) {
      const c = z.col;
      const X0 = 150, X1 = z.W - 24, tmin = -f.ttl, tmax = Math.max(f.end, 1);
      const X = t => X0 + (t - tmin) / (tmax - tmin) * (X1 - X0);
      const top = 40, rowH = Math.min(46, (z.H - top - 90) / CLIENTS.length);
      D.text(z.g, 'minutes', X1, 22, { a: 'right', s: 11, b: true, c: c.ink2 });
      D.line(z.g, X(0), top - 10, X(0), top + rowH * CLIENTS.length, c.red, 2, [5, 4]);
      D.text(z.g, 'change', X(0), top - 14, { a: 'center', s: 11, b: true, c: c.red });
      D.line(z.g, X(f.t), top - 4, X(f.t), top + rowH * CLIENTS.length, FDZ.col(z, 'accent'), 2.4);
      CLIENTS.forEach((name, i) => {
        const y = top + i * rowH, a = f.asked[i], e = f.expires[i], old = e > f.t;
        D.text(z.g, name, 14, y + rowH / 2 + 4, { s: MLZ.fit(z.g, name, 130, 12, {}), c: c.ink });
        // old answer cached from a until e
        MLZ.rr(z.g, X(a), y + 8, Math.max(3, X(e) - X(a)), rowH - 16, 5, { fill: FDZ.tint(z, 'red', 0.3), stroke: FDZ.col(z, 'red'), w: 1 });
        if (e < tmax) MLZ.rr(z.g, X(e), y + 8, Math.max(3, X(tmax) - X(e)), rowH - 16, 5, { fill: FDZ.tint(z, 'green', 0.3), stroke: FDZ.col(z, 'green'), w: 1 });
        const tag = old ? 'old' : 'new';
        D.circle(z.g, X(f.t), y + rowH / 2, 6, { fill: FDZ.col(z, old ? 'red' : 'green') });
        const near = X(f.t) + 34 > X1;
        D.text(z.g, tag, near ? X(f.t) - 10 : X(f.t) + 10, y + rowH / 2 + 4, { a: near ? 'right' : 'left', s: 10.5, b: true, c: c.ink });
      });
      const by = top + rowH * CLIENTS.length + 18;
      [['red', 'cached old address (users fail)'], ['green', 'new address']].forEach(([k, s], i) => {
        MLZ.rr(z.g, 14 + i * 250, by, 12, 12, 3, { fill: FDZ.col(z, k) });
        D.text(z.g, s, 32 + i * 250, by + 10, { s: 11.5, c: c.ink2 });
      });
      if (f.fin) FDZ.banner(z, `Old address gone from every cache after ${SDZ.r(f.lastOld, 1)} min`, f.lastOld <= 2);
    }
  });
})();
