/* ===== The k6 practice lab: a small k6 look-alike that runs a k6 script inside the page =====
   Every example on the k6 pages was run with the real k6 when the page was built, and the page shows that real result.
   "Try it in the practice lab" opens the same script here, so a reader can change it and run it again at once.

   How it works, in plain words:
   - The script is real JavaScript. Its import and export lines are rewritten so that 'k6', 'k6/http', 'k6/metrics',
     'k6/data' and 'k6/execution' come from this file.
   - Time is pretend time. A test of 30 seconds finishes in a blink, because sleep() and every request only move a
     clock forward instead of waiting.
   - The server is a copy of the Bytes Cafe practice app (tools/k6-build/practice/cafe.mjs) with the same kitchen of
     6 cooks, so under heavy load requests queue and get slower, just like the real one.
   - Each virtual user (VU) keeps its own clock. The lab always runs the VU whose clock is furthest behind, so the
     requests of different VUs meet in the kitchen in roughly the right order.
   - The executors, thresholds (with abortOnFail), checks, groups, tags, custom metrics, setup, teardown and
     handleSummary follow the k6 documentation. The numbers are a simulation, so they are close to a real run of
     Bytes Cafe on a quiet computer but never exactly the same.
   WebSockets, gRPC and the browser module only run with the real k6. The lab says so if a script imports them.

   K6LAB.open(box)  opens a lab under an example (.k6-ex with a .k6-src script)
   .k6-challenge    a challenge box: data-goal holds checks the lab result must pass ===== */
const K6LAB = (() => {
  const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const BASE = 'http://localhost:3333';
  const LIMIT = { vus: 300, iters: 40000, time: 1800, reqs: 120000 };

  /* ---------- durations: '30s', '1m30s', '500ms', numbers are milliseconds ---------- */
  function dur(v, dflt = 0) {
    if (v === undefined || v === null || v === '') return dflt;
    if (typeof v === 'number') return v / 1000;
    let t = 0, m, any = false;
    const re = /(\d+(?:\.\d+)?)(ms|s|m|h)/g;
    while ((m = re.exec(String(v)))) { any = true; t += +m[1] * { ms: 0.001, s: 1, m: 60, h: 3600 }[m[2]]; }
    if (!any) throw new Error(`"${v}" is not a duration. Write it like "30s", "2m" or "1m30s".`);
    return t;
  }
  const fmtMs = ms => ms >= 1000 ? (ms / 1000).toFixed(2) + 's' : ms >= 1 ? (+ms.toFixed(2)) + 'ms' : (ms * 1000).toFixed(2) + 'µs';
  const fmtDur = s => { s = Math.round(s); const m = Math.floor(s / 60); return (m ? m + 'm' : '') + (s % 60 || !m ? (s % 60) + 's' : ''); };

  /* ---------- repeatable random numbers so a run looks the same every time ---------- */
  function rng(seed) { let s = seed % 2147483647 || 7; return () => (s = s * 16807 % 2147483647) / 2147483647; }

  /* ---------- the Bytes Cafe copy ---------- */
  const MENU = [
    { id: 1, name: 'Masala Dosa', price: 120, veg: true }, { id: 2, name: 'Paneer Wrap', price: 150, veg: true },
    { id: 3, name: 'Chicken Biryani', price: 220, veg: false }, { id: 4, name: 'Veg Thali', price: 180, veg: true },
    { id: 5, name: 'Filter Coffee', price: 40, veg: true }, { id: 6, name: 'Mango Lassi', price: 70, veg: true }];
  const USERS = { asha: 'pass123', ravi: 'pass123', meera: 'pass123', john: 'pass123', fatima: 'pass123' };
  const PAGE = (t, b) => `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>${t}</title></head><body><h1>${t}</h1>${b}</body></html>`;

  function Cafe(rand) {
    const cooks = new Array(6).fill(0), tokens = new Map(), sessions = new Map(), orders = new Map();
    let seq = 1000, flaky = 0, csrfN = 0;
    /* one dish: wait for the first free cook, then cook for ms. Returns when the dish is ready (seconds) */
    function cook(t, ms) {
      let i = 0;
      for (let k = 1; k < cooks.length; k++) if (cooks[k] < cooks[i]) i = k;
      const start = Math.max(t, cooks[i]), end = start + ms / 1000;
      cooks[i] = end;
      return end;
    }
    const J = (code, obj, extra) => ({ code, body: JSON.stringify(obj), type: 'application/json', ...extra });
    function handle(t, req) {
      const u = new URL(req.url), p = u.pathname, m = req.method;
      let body = req.body;
      const ctype = (req.headers['Content-Type'] || req.headers['content-type'] || '');
      let data = null;
      if (body && typeof body === 'object') data = body;
      else if (body) { if (ctype.includes('json') || /^\s*[{[]/.test(body)) { try { data = JSON.parse(body); } catch (e) { data = null; } } else data = Object.fromEntries(new URLSearchParams(body)); }
      const auth = (req.headers.Authorization || req.headers.authorization || '').replace(/^Bearer\s+/, '');
      const who = tokens.get(auth);
      let r;
      const done = (ms, res) => ({ end: ms === null ? t : cook(t, ms), res });
      if (p === '/api/menu' && m === 'GET') {
        const veg = u.searchParams.get('veg');
        return done(8, J(200, MENU.filter(x => veg === null || String(x.veg) === veg)));
      }
      if ((r = p.match(/^\/api\/menu\/(\d+)$/)) && m === 'GET') { const it = MENU.find(x => x.id === +r[1]); return done(6, it ? J(200, it) : J(404, { error: 'no such item' })); }
      if (p === '/api/search' && (m === 'GET' || m === 'QUERY')) {
        const q = (m === 'GET' ? u.searchParams.get('q') || '' : (data && data.term) || '').toLowerCase();
        return done(12, J(200, MENU.filter(x => x.name.toLowerCase().includes(q))));
      }
      if (p === '/api/login' && m === 'POST') {
        if (!data || !data.username) return done(25, J(400, { error: 'username and password are needed' }));
        if (USERS[data.username] !== data.password) return done(25, J(401, { error: 'wrong username or password' }));
        const tk = Math.floor(rand() * 1e16).toString(16).padStart(14, '0') + (tokens.size + 1).toString(16);
        tokens.set(tk, data.username);
        return done(25, J(200, { token: tk, user: data.username }));
      }
      if (p === '/api/me' && m === 'GET') return done(5, who ? J(200, { user: who }) : J(401, { error: 'log in first' }));
      if (p === '/api/orders' && m === 'POST') {
        if (!who) return done(30, J(401, { error: 'log in first' }));
        const it = data && MENU.find(x => x.id === +data.itemId);
        if (!it) return done(30, J(400, { error: 'itemId must be one of 1 to 6' }));
        const qty = Math.max(1, +data.qty || 1), o = { id: ++seq, user: who, item: it.name, qty, total: it.price * qty, status: 'cooking' };
        orders.set(o.id, o);
        return done(30, J(201, o));
      }
      if ((r = p.match(/^\/api\/orders\/(\d+)$/)) && (m === 'GET' || m === 'DELETE')) {
        const o = orders.get(+r[1]);
        if (!who) return done(6, J(401, { error: 'log in first' }));
        if (!o || o.user !== who) return done(6, J(404, { error: 'no such order' }));
        if (m === 'DELETE') { orders.delete(o.id); return done(6, J(200, { deleted: o.id })); }
        return done(6, J(200, o));
      }
      if (p === '/api/slow' && m === 'GET') { const ms = Math.min(5000, Math.max(0, +u.searchParams.get('ms') || 500)); return { end: t + ms / 1000, res: J(200, { waited: ms }) }; }
      if (p === '/api/heavy' && m === 'GET') return done(60, J(200, { done: true, cooks: 6 }));
      if (p === '/api/flaky' && m === 'GET') { flaky++; return done(5, flaky % 10 === 0 ? J(503, { error: 'kitchen busy, try again' }) : J(200, { ok: true })); }
      if ((r = p.match(/^\/api\/status\/(\d{3})$/))) return done(null, J(+r[1], { status: +r[1] }));
      if (p === '/api/echo') return done(null, J(200, { method: m, headers: req.headers, query: Object.fromEntries(u.searchParams), body: typeof body === 'string' ? body : '' }));
      if (p === '/api/health') return done(null, J(200, { status: 'up', cooks: 6 }));
      if (p.startsWith('/api/')) return done(null, J(404, { error: 'not found' }));
      const H = (code, html, extra) => ({ end: t, res: { code, body: html, type: 'text/html', ...extra } });
      if (p === '/' || p === '/index.html') return H(200, PAGE('Bytes Cafe', `<ul id="menu">${MENU.map(x => `<li class="item" data-id="${x.id}">${x.name} <b>Rs ${x.price}</b></li>`).join('')}</ul>`));
      if (p === '/login' && m === 'GET') {
        const c = 'c' + (++csrfN).toString(16).padStart(15, '0'); sessions.set('csrf:' + c, 1);
        return H(200, PAGE('Log in', `<form method="POST" action="/login"><input type="hidden" name="csrf" value="${c}"><input name="username" id="username"><input name="password" id="password" type="password"><button type="submit" id="go">Log in</button></form>`));
      }
      if (p === '/login' && m === 'POST') {
        const b = data || {};
        if (!sessions.delete('csrf:' + b.csrf)) return H(403, PAGE('Forbidden', '<p>The form token is missing or old.</p>'));
        if (USERS[b.username] !== b.password) return H(401, PAGE('Log in failed', '<p>Wrong username or password.</p>'));
        const sid = 's' + Math.floor(rand() * 1e15).toString(16); sessions.set(sid, b.username);
        return H(303, '', { location: '/account', setCookie: 'sid=' + sid });
      }
      if (p === '/account') {
        const sid = (req.cookie || '').match(/sid=(\w+)/), who2 = sid && sessions.get(sid[1]);
        return who2 ? H(200, PAGE('Your account', `<p id="who">Signed in as ${who2}</p>`)) : H(303, '', { location: '/login' });
      }
      return H(404, PAGE('Not found', '<p>No such page.</p>'));
    }
    return { handle };
  }

  /* ---------- turning ES module syntax into plain code ---------- */
  function names(list) {
    return list.split(',').map(x => x.trim()).filter(Boolean).map(x => { const m = x.split(/\s+as\s+/); return m[1] ? `${m[0].trim()}: ${m[1].trim()}` : m[0]; }).join(', ');
  }
  function transform(src) {
    let s = src.replace(/^\s*import\s+([\s\S]*?)\s+from\s+['"]([^'"]+)['"];?/gm, (all, what, mod) => {
      what = what.trim();
      const M = `__mod(${JSON.stringify(mod)})`;
      let m;
      if ((m = what.match(/^\*\s+as\s+(\w+)$/))) return `const ${m[1]} = ${M};`;
      if ((m = what.match(/^(\w+)\s*,\s*\{([\s\S]*)\}$/))) return `const ${m[1]} = ${M}.default; const { ${names(m[2])} } = ${M};`;
      if ((m = what.match(/^\{([\s\S]*)\}$/))) return `const { ${names(m[1])} } = ${M};`;
      return `const ${what} = ${M}.default;`;
    });
    s = s.replace(/^\s*import\s+['"]([^'"]+)['"];?/gm, (a, mod) => `__mod(${JSON.stringify(mod)});`);
    s = s.replace(/export\s+default\s+async\s+function\s*(\w*)\s*\(/g, (a, n) => `__ex.default = async function ${n || 'main'}(`);
    s = s.replace(/export\s+default\s+function\s*(\w*)\s*\(/g, (a, n) => `__ex.default = function ${n || 'main'}(`);
    s = s.replace(/export\s+default\s+/g, '__ex.default = ');
    s = s.replace(/export\s+async\s+function\s+(\w+)\s*\(/g, (a, n) => `__ex.${n} = async function ${n}(`);
    s = s.replace(/export\s+function\s+(\w+)\s*\(/g, (a, n) => `__ex.${n} = function ${n}(`);
    s = s.replace(/export\s+(const|let|var)\s+(\w+)\s*=/g, (a, k, n) => `const ${n} = __ex.${n} =`);
    s = s.replace(/export\s*\{([^}]*)\};?/g, (a, l) => l.split(',').map(x => x.trim()).filter(Boolean).map(x => { const m = x.split(/\s+as\s+/); return `__ex.${(m[1] || m[0]).trim()} = ${m[0].trim()};`; }).join(' '));
    return s;
  }

  /* ---------- statistics ---------- */
  function trend(vals) {
    const v = vals.slice().sort((a, b) => a - b), n = v.length;
    const pct = p => { if (!n) return 0; const r = p / 100 * (n - 1), lo = Math.floor(r), hi = Math.ceil(r); return v[lo] + (v[hi] - v[lo]) * (r - lo); };
    const avg = n ? v.reduce((a, b) => a + b, 0) / n : 0;
    return { avg, min: n ? v[0] : 0, med: pct(50), max: n ? v[n - 1] : 0, 'p(90)': pct(90), 'p(95)': pct(95), pct, count: n };
  }

  /* ---------- one run ---------- */
  function run(src, opt = {}) {
    const out = [], logs = [], reqLog = [];
    const rand = rng(opt.seed || 20261203);
    const cafe = Cafe(rand);
    const M = {};                                    // metric name -> { type, contains, samples: [{v, t, tags}] }
    const metric = (name, type, contains = 'default') => (M[name] = M[name] || { name, type, contains, samples: [] });
    ['http_req_duration', 'http_req_waiting', 'http_req_blocked', 'http_req_connecting', 'http_req_sending', 'http_req_receiving', 'iteration_duration'].forEach(n => metric(n, 'trend', 'time'));
    metric('http_reqs', 'counter'); metric('http_req_failed', 'rate'); metric('iterations', 'counter'); metric('checks', 'rate');
    metric('data_received', 'counter', 'data'); metric('data_sent', 'counter', 'data'); metric('dropped_iterations', 'counter');
    const add = (name, v, t, tags) => { const m = M[name]; if (m) m.samples.push({ v, t, tags }); };
    const checkNames = new Map();
    const groupsSeen = [];
    let NOW = 0;                                     // clock of the VU that is running now (seconds)
    let cur = null;                                  // the VU that is running now
    let stopped = null;
    const ENV = Object.assign({}, opt.env || {});
    const files = opt.files || {};

    /* ---- modules ---- */
    const tagsOf = extra => Object.assign({ scenario: cur ? cur.scen : 'default', group: cur ? cur.group : '' }, cur && cur.tags, extra || {});
    let expected = null;
    function request(method, url, body, params = {}) {
      if (!cur) throw new Error('Requests can only be made in setup, the default function or teardown, not in the init code.');
      if (typeof url === 'object' && url && url.url) url = url.url;
      url = String(url);
      const t0 = NOW;
      let res;
      const headers = Object.assign({}, params.headers || {});
      if (body && typeof body === 'object' && !headers['Content-Type']) { body = new URLSearchParams(body).toString(); headers['Content-Type'] = 'application/x-www-form-urlencoded'; }
      if (!url.startsWith(BASE)) {
        res = { status: 0, body: null, error: `the practice lab only reaches Bytes Cafe at ${BASE}`, error_code: 1101, headers: {}, dur: 0.0001 };
        logs.push(`WARN Request Failed  error="the practice lab only reaches Bytes Cafe at ${BASE}, not ${url.split('/').slice(0, 3).join('/')}"`);
      } else {
        const jar = cur.jar;
        const r = cafe.handle(t0 + 0.0003, { url, method, body, headers, cookie: Object.entries(jar).map(([k, v]) => k + '=' + v).join('; ') });
        const net = 0.0004 + rand() * 0.0006;
        let end = r.end + net;
        res = { status: r.res.code, body: r.res.body, headers: { 'Content-Type': r.res.type }, dur: end - t0 };
        if (r.res.setCookie) { const [k, v] = r.res.setCookie.split('='); jar[k] = v; res.cookies = { [k]: [{ name: k, value: v }] }; }
        if (r.res.location) res.headers.Location = r.res.location;
        if (res.status === 303 && params.redirects !== 0) {
          NOW = end;
          const nxt = request('GET', BASE + r.res.location, null, {});
          return nxt;
        }
      }
      NOW = t0 + res.dur;
      const name = (params.tags && params.tags.name) || url;
      const ok = expected ? expected(res.status) : (res.status >= 200 && res.status < 400);
      const tags = tagsOf(Object.assign({ name, method, status: String(res.status), url, expected_response: String(ok) }, params.tags || {}));
      const ms = res.dur * 1000;
      add('http_req_duration', ms, NOW, tags); add('http_req_waiting', ms * 0.92, NOW, tags);
      add('http_req_sending', 0.02, NOW, tags); add('http_req_receiving', ms * 0.03, NOW, tags);
      add('http_req_blocked', cur.iterSeen ? 0.003 : 0.4, NOW, tags); add('http_req_connecting', cur.iterSeen ? 0 : 0.15, NOW, tags);
      cur.iterSeen = true;
      add('http_reqs', 1, NOW, tags); add('http_req_failed', ok ? 0 : 1, NOW, tags);
      add('data_received', (res.body || '').length + 160, NOW, tags);
      add('data_sent', String(body || '').length + url.length + 70, NOW, tags);
      if (reqLog.length < 40) reqLog.push({ t: t0, vu: cur.id, method, url: url.replace(BASE, ''), status: res.status, ms });
      if (M.http_reqs.samples.length > LIMIT.reqs) throw new Error('STOP:more than ' + LIMIT.reqs + ' requests. The practice lab stops here, so use fewer VUs or a shorter duration.');
      const out = {
        status: res.status, body: res.body, headers: res.headers, url, error: res.error || '', error_code: res.error_code || (ok || res.status < 400 ? 0 : 1000 + res.status),
        timings: { duration: ms, waiting: ms * 0.92, sending: 0.02, receiving: ms * 0.03, blocked: 0.003, connecting: 0 },
        request: { method, url, body: body || '', headers }, cookies: res.cookies || {}, status_text: res.status + '',
        json(sel) {
          let v;
          try { v = JSON.parse(this.body); } catch (e) { throw new Error('cannot parse json due to an error at line 1, the body is not JSON: ' + String(this.body).slice(0, 40)); }
          if (sel) sel.replace(/\[(\d+)\]/g, '.$1').split('.').forEach(k => { if (k === '#') v = v.length; else v = v == null ? undefined : v[k]; });
          return v;
        },
        html() { return htmlDoc(this.body || ''); },
        /* like Response.submitForm: keep the form's hidden inputs, add the given fields, send it with its method */
        submitForm(o = {}) {
          const b = String(this.body || ''), fm = b.match(/<form\b([^>]*)>([\s\S]*?)<\/form>/i);
          if (!fm) throw new Error('submitForm: no form found in the response');
          const at = k => { const a = fm[1].match(new RegExp(`\\b${k}="([^"]*)"`)); return a ? a[1] : ''; };
          const fields = {};
          fm[2].replace(/<input\b([^>]*)>/g, (_, a) => { const n = a.match(/\bname="([^"]*)"/), v = a.match(/\bvalue="([^"]*)"/); if (n) fields[n[1]] = v ? v[1] : ''; return ''; });
          Object.assign(fields, o.fields || {});
          const act = at('action') || url.replace(BASE, '');
          return request((o.submitSelector ? 'POST' : at('method') || 'GET').toUpperCase(), act.startsWith('http') ? act : BASE + act, fields, o.params || {});
        }
      };
      return out;
    }
    function htmlDoc(h) {
      function find(sel) {
        let re;
        const m = sel.match(/^(\w*)(?:\[(\w+)=["']?([^\]"']+)["']?\])?(?:#([\w-]+))?(?:\.([\w-]+))?$/);
        if (!m) throw new Error('The practice lab understands simple selectors like input[name=csrf], #id or .class, not ' + sel);
        re = new RegExp(`<(${m[1] || '\\w+'})\\b([^>]*)>([^<]*)`, 'g');
        const hits = [];
        let x;
        while ((x = re.exec(h))) {
          const at = x[2];
          const attr = k => { const a = at.match(new RegExp(`\\b${k}="([^"]*)"`)); return a ? a[1] : undefined; };
          if (m[2] && attr(m[2]) !== m[3]) continue;
          if (m[4] && attr('id') !== m[4]) continue;
          if (m[5] && !(attr('class') || '').split(/\s+/).includes(m[5])) continue;
          hits.push({ attr, text: x[3] });
        }
        const sel1 = { size: () => hits.length, attr: k => hits[0] ? hits[0].attr(k) : undefined, text: () => hits.map(q => q.text).join(''), first: () => sel1, val: () => hits[0] ? hits[0].attr('value') : undefined };
        return sel1;
      }
      return { find };
    }
    const http = {
      get: (u, p) => request('GET', u, null, p), del: (u, b, p) => request('DELETE', u, b, p), head: (u, p) => request('HEAD', u, null, p),
      post: (u, b, p) => request('POST', u, b, p), put: (u, b, p) => request('PUT', u, b, p), patch: (u, b, p) => request('PATCH', u, b, p),
      options: (u, b, p) => request('OPTIONS', u, b, p), query: (u, b, p) => request('QUERY', u, b, p),
      request: (m, u, b, p) => request(String(m).toUpperCase(), u, b, p),
      batch(list) {
        const t0 = NOW;
        let end = t0;
        const res = (Array.isArray(list) ? list : Object.values(list)).map(r => {
          NOW = t0;
          const x = typeof r === 'string' ? request('GET', r) : Array.isArray(r) ? request(r[0], r[1], r[2], r[3]) : request(r.method || 'GET', r.url, r.body, r.params);
          end = Math.max(end, NOW); return x;
        });
        NOW = end;
        if (!Array.isArray(list)) return Object.fromEntries(Object.keys(list).map((k, i) => [k, res[i]]));
        return res;
      },
      expectedStatuses(...a) { return s => a.some(x => typeof x === 'number' ? x === s : s >= x.min && s <= x.max); },
      setResponseCallback(f) { expected = f; },
      cookieJar() { return { set: (u, k, v) => { cur.jar[k] = v; }, cookiesForURL: () => Object.fromEntries(Object.entries(cur.jar).map(([k, v]) => [k, [v]])), clear: () => { cur.jar = {}; } }; },
      url: (parts, ...vals) => { const u = parts.reduce((a, p, i) => a + p + (i < vals.length ? vals[i] : ''), ''); return { url: u, name: parts.reduce((a, p, i) => a + p + (i < vals.length ? '${}' : ''), '') }; }
    };
    function check(val, sets, tags) {
      let all = true;
      for (const [name, fn] of Object.entries(sets)) {
        let ok = false;
        try { ok = !!(typeof fn === 'function' ? fn(val) : fn); } catch (e) { ok = false; logs.push(`ERRO ${e.message} (inside check "${name}")`); }
        const key = (cur ? cur.group : '') + '::' + name;
        const c = checkNames.get(key) || { name, group: cur ? cur.group : '', pass: 0, fail: 0 };
        c[ok ? 'pass' : 'fail']++; checkNames.set(key, c);
        add('checks', ok ? 1 : 0, NOW, tagsOf(Object.assign({ check: name }, tags)));
        if (!ok) all = false;
      }
      return all;
    }
    function sleep(s) { if (!cur) throw new Error('sleep can only be used inside a VU function.'); NOW += +s; }
    function group(name, fn) {
      const prev = cur.group, t0 = NOW;
      cur.group = prev + '::' + name;
      if (!groupsSeen.includes(cur.group)) groupsSeen.push(cur.group);
      try { return fn(); } finally {
        metric('group_duration', 'trend', 'time');
        add('group_duration', (NOW - t0) * 1000, NOW, tagsOf({ group: cur.group }));
        cur.group = prev;
      }
    }
    function fail(msg) { throw new Error(msg); }
    function mkMetric(type) {
      return function (name, isTime) {
        if (cur && cur.id !== 0) throw new Error('Metrics must be created in the init code, at the top of the script.');
        const m = metric(name, type, isTime ? 'time' : 'default');
        this.name = name;
        this.add = (v, tags) => { if (!cur) throw new Error('Metrics can only be added inside a VU function.'); add(name, type === 'rate' ? (v ? 1 : 0) : +v, NOW, tagsOf(tags)); };
        return this;
      };
    }
    const metrics = { Counter: mkMetric('counter'), Gauge: mkMetric('gauge'), Rate: mkMetric('rate'), Trend: mkMetric('trend') };
    function SharedArray(name, fn) { if (cur && cur.id !== 0) throw new Error('A SharedArray must be made in the init code.'); const a = fn(); if (!Array.isArray(a)) throw new Error('The SharedArray function must return an array.'); return Object.freeze(a.slice()); }
    const execution = {
      get vu() { return { idInTest: cur ? cur.id : 0, idInInstance: cur ? cur.id : 0, iterationInScenario: cur ? cur.iterScen : 0, iterationInInstance: cur ? cur.iter : 0, tags: cur ? cur.tags : {}, metrics: { tags: cur ? cur.tags : {} } }; },
      get scenario() { return { name: cur ? cur.scen : '', executor: cur ? cur.exec : '', startTime: 0, progress: 0, iterationInInstance: cur ? cur.scenIter : 0, iterationInTest: cur ? cur.scenIter : 0 }; },
      get instance() { return { vusActive: active, vusInitialized: allVUs.length, iterationsCompleted: M.iterations.samples.length, iterationsInterrupted: 0, currentTestRunDuration: NOW * 1000 }; },
      test: { abort(msg) { throw new Error('ABORT:' + (msg || 'test aborted')); }, get options() { return OPTS; } }
    };
    function papaparse() { return { parse(text, o = {}) { const rows = String(text).trim().split(/\r?\n/).map(l => l.split(',')); if (o.header) { const h = rows.shift(); return { data: rows.map(r => Object.fromEntries(h.map((k, i) => [k, r[i]]))) }; } return { data: rows }; } }; }
    let textSummaryText = '';
    const MODS = {
      'k6': { check, sleep, group, fail, randomSeed() {}, default: undefined },
      'k6/http': Object.assign({ default: http }, http),
      'k6/metrics': metrics,
      'k6/data': { SharedArray },
      'k6/execution': { default: execution },
      'k6/encoding': { b64encode: s => btoa(s), b64decode: (s, e, f) => atob(s) },
      'k6/timers': { setTimeout: (f, ms) => { NOW += 0; f(); } },
      'https://jslib.k6.io/papaparse/5.1.1/index.js': { default: papaparse() },
      'https://jslib.k6.io/k6-utils/1.4.0/index.js': { randomIntBetween: (a, b) => a + Math.floor(rand() * (b - a + 1)), randomItem: a => a[Math.floor(rand() * a.length)], uuidv4: () => 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, () => Math.floor(rand() * 16).toString(16)) },
      'https://jslib.k6.io/k6-summary/0.1.0/index.js': { textSummary: () => textSummaryText },
      'https://jslib.k6.io/k6-testing/0.6.1/index.js': { expect: v => ({ toBe: w => { if (v !== w) throw new Error(`expect(received).toBe(expected)  Expected: ${w}  Received: ${v}`); }, toEqual: w => { if (JSON.stringify(v) !== JSON.stringify(w)) throw new Error(`expect(received).toEqual(expected)`); }, toBeLessThan: w => { if (!(v < w)) throw new Error(`expect(received).toBeLessThan(expected)  Expected: < ${w}  Received: ${v}`); }, toContain: w => { if (!String(v).includes(w)) throw new Error(`expect(received).toContain(expected)  Expected: ${w}`); } }) }
    };
    const ONLY_REAL = { 'k6/browser': 'the browser module', 'k6/ws': 'WebSockets', 'k6/websockets': 'WebSockets', 'k6/net/grpc': 'gRPC', 'k6/experimental/streams': 'streams', 'k6/crypto': 'k6/crypto', 'k6/secrets': 'secrets' };
    function __mod(name) {
      if (MODS[name]) return MODS[name];
      if (/^https:\/\/jslib\.k6\.io\/papaparse\//.test(name)) return MODS['https://jslib.k6.io/papaparse/5.1.1/index.js'];
      if (/^https:\/\/jslib\.k6\.io\/k6-utils\//.test(name)) return MODS['https://jslib.k6.io/k6-utils/1.4.0/index.js'];
      if (/^https:\/\/jslib\.k6\.io\/k6-summary\//.test(name)) return MODS['https://jslib.k6.io/k6-summary/0.1.0/index.js'];
      if (/^https:\/\/jslib\.k6\.io\/k6-testing\//.test(name)) return MODS['https://jslib.k6.io/k6-testing/0.6.1/index.js'];
      if (ONLY_REAL[name]) throw new Error(`STOP:This script uses ${ONLY_REAL[name]} (${name}), which only runs with the real k6. The real result is shown above the lab.`);
      if (/^\.\.?\//.test(name)) throw new Error(`STOP:The practice lab runs one file, so it cannot import ${name}. The real result is shown above.`);
      throw new Error(`STOP:The practice lab does not have the module ${name}. The real result of this script is shown above.`);
    }
    function open(name) { if (files[name] !== undefined) return files[name]; throw new Error(`open ${name}: no such file or directory (the lab knows only the files shown with this example)`); }
    const consoleObj = { log: (...a) => logs.push('INFO ' + a.map(fmtLog).join(' ')), info: (...a) => logs.push('INFO ' + a.map(fmtLog).join(' ')), warn: (...a) => logs.push('WARN ' + a.map(fmtLog).join(' ')), error: (...a) => logs.push('ERRO ' + a.map(fmtLog).join(' ')), debug() {} };
    function fmtLog(a) { return typeof a === 'object' ? JSON.stringify(a) : String(a); }

    /* ---- load the script (the init code runs once here, as VU 0) ---- */
    const __ex = {};
    const vuGlobals = { __VU: 0, __ITER: 0 };
    const flags = parseArgs(opt.args || '');
    Object.assign(ENV, flags.env);   // -e values must be there before init code runs, as in k6
    cur = { id: 0, group: '', tags: {}, jar: {}, scen: '', iter: 0 };
    const code = transform(src);
    let fn;
    try {
      fn = new Function('__mod', '__ex', '__ENV', 'open', 'console', '__G', `with (__G) {\n${code}\n}`);
    } catch (e) { return { error: 'SyntaxError: ' + e.message + '. Check brackets, quotes and commas.', logs }; }
    try { fn(__mod, __ex, ENV, open, consoleObj, vuGlobals); } catch (e) { return { error: clean(e), logs }; }
    cur = null;
    const OPTS = Object.assign({}, __ex.options || {});
    // command line flags win over the script, as in k6
    if (flags.vus !== undefined || flags.duration !== undefined || flags.iterations !== undefined || flags.stages) { delete OPTS.scenarios; ['vus', 'duration', 'iterations', 'stages'].forEach(k => { if (flags[k] !== undefined) OPTS[k] = flags[k]; }); if (flags.stages) { delete OPTS.duration; delete OPTS.iterations; } }
    if (typeof __ex.default !== 'function' && !(OPTS.scenarios)) return { error: 'The script has no default function. Every k6 script needs  export default function () { ... }', logs };

    /* ---- scenarios ---- */
    let scen;
    try { scen = scenarios(OPTS, __ex); } catch (e) { return { error: e.message, logs }; }
    const allVUs = [];
    let active = 0;
    const timeline = [];
    const maxEnd = Math.min(LIMIT.time, Math.max(...scen.map(s => s.start + s.maxDur + s.grace)));

    function makeVU(s) {
      const v = { id: allVUs.length + 1, scen: s.name, exec: s.executor, group: '', tags: Object.assign({}, s.tags || {}), jar: {}, iter: 0, iterScen: 0, clock: s.start, s, iterSeen: false };
      allVUs.push(v);
      if (allVUs.length > LIMIT.vus) throw new Error('STOP:more than ' + LIMIT.vus + ' VUs. The practice lab stops here. The real k6 can run thousands.');
      return v;
    }
    let setupData;
    function runIter(v, t, s) {
      cur = v; NOW = t; v.group = ''; v.iterSeen = v.iterSeen && true; if (!OPTS.noCookiesReset) v.jar = {};   // k6 empties the cookie jar before every iteration
      vuGlobals.__VU = v.id; vuGlobals.__ITER = v.iter;
      const f = __ex[s.exec || 'default'];
      if (typeof f !== 'function') throw new Error(`STOP:The scenario "${s.name}" runs the function "${s.exec || 'default'}", but the script does not export it.`);
      let interrupted = false;
      try { f(setupData); } catch (e) {
        const m = String(e && e.message || e);
        if (m.startsWith('STOP:') || m.startsWith('ABORT:')) throw e;
        logs.push(`ERRO ${clean(e)}  at ${f.name || 'default'} (script.js)  executor=${s.executor} scenario=${s.name}`);
        interrupted = true;
      }
      v.iter++; v.iterScen++; s.done++;
      if (!interrupted) { add('iterations', 1, NOW, tagsOf()); add('iteration_duration', (NOW - t) * 1000, NOW, tagsOf()); }
      if (NOW - t < 0.0005) NOW = t + 0.0005;    // an empty iteration still takes a little time
      cur = null;
      return NOW;
    }
    function scheduleClosed(s) {
      /* VUs that loop: shared-iterations, per-vu-iterations, constant-vus, ramping-vus */
      const vus = [];
      const n = s.executor === 'ramping-vus' ? Math.max(s.startVUs, ...s.stages.map(x => x.target)) : s.vus;
      for (let i = 0; i < n; i++) vus.push(makeVU(s));
      return { vus, next() {
        let best = null;
        for (let i = 0; i < vus.length; i++) {
          const v = vus[i];
          if (v.out) continue;
          if (s.executor === 'ramping-vus') {
            const t = whenActive(s, i, v.clock);
            if (t === null) { v.out = true; continue; }
            v.clock = Math.max(v.clock, t);
          }
          if (v.clock >= s.start + s.maxDur) { v.out = true; continue; }
          if (s.executor === 'shared-iterations' && s.done + s.running >= s.iterations) { v.out = true; continue; }
          if (s.executor === 'per-vu-iterations' && v.iterScen >= s.iterations) { v.out = true; continue; }
          if (!best || v.clock < best.clock) best = v;
        }
        return best ? { t: best.clock, go() { s.running++; best.clock = runIter(best, best.clock, s); s.running--; } } : null;
      } };
    }
    function target(s, t) {
      /* the number of VUs a ramping-vus scenario wants at time t (seconds since its start) */
      let at = 0, from = s.startVUs;
      for (const st of s.stages) {
        if (t < at + st.d) return Math.round(from + (st.target - from) * (st.d ? (t - at) / st.d : 1));
        at += st.d; from = st.target;
      }
      return null;
    }
    function whenActive(s, i, t) {
      for (let x = t; x < s.start + s.maxDur; x += 0.05) { const want = target(s, x - s.start); if (want === null) return null; if (i < want) return x; }
      return null;
    }
    function scheduleOpen(s) {
      /* arrival rate: start an iteration at fixed times, using any free VU */
      const vus = [];
      for (let i = 0; i < s.preAllocatedVUs; i++) vus.push(makeVU(s));
      const starts = [];
      if (s.executor === 'constant-arrival-rate') {
        const gap = s.timeUnit / s.rate;
        for (let t = 0; t < s.maxDur - 1e-9; t += gap) starts.push(s.start + t);
      } else {
        let t = 0, from = s.startRate, at = 0;
        for (const st of s.stages) {
          while (t < at + st.d) {
            const r = (from + (st.target - from) * (st.d ? (t - at) / st.d : 1)) / s.timeUnit;
            if (r <= 0) { t += 0.05; continue; }
            starts.push(s.start + t); t += 1 / r;
          }
          at += st.d; from = st.target;
        }
      }
      if (starts.length > LIMIT.iters) throw new Error('STOP:this load starts more than ' + LIMIT.iters + ' iterations. Lower the rate or the duration for the practice lab.');
      let k = 0;
      return { vus, next() {
        if (k >= starts.length) return null;
        const t = starts[k];
        return { t, go() {
          k++;
          let v = vus.find(x => x.clock <= t + 1e-9);
          if (!v && vus.length < s.maxVUs) { v = makeVU(s); vus.push(v); }
          if (!v) { add('dropped_iterations', 1, t, { scenario: s.name }); return; }
          v.clock = runIter(v, t, s);
        } };
      } };
    }

    /* ---- setup ---- */
    const setupVU = { id: 0, scen: '', group: '', tags: {}, jar: {}, iter: 0, iterScen: 0 };
    try {
      if (typeof __ex.setup === 'function') { cur = setupVU; NOW = 0; setupData = __ex.setup(); cur = null; }
    } catch (e) { return { error: clean(e) + '  at setup', logs }; }
    const t0setup = NOW;
    scen.forEach(s => { s.start += t0setup; });

    /* ---- the main loop: always run whatever is earliest ---- */
    const plans = scen.map(s => s.open ? scheduleOpen(s) : scheduleClosed(s));
    const thr = parseThresholds(OPTS.thresholds || {});
    let nextEval = 1, exitCode = 0, loops = 0;
    try {
      for (;;) {
        let best = null;
        for (const p of plans) { const n = p.next(); if (n && (!best || n.t < best.t)) best = n; }
        if (!best || best.t > maxEnd) break;
        while (best.t >= nextEval) {
          sampleTimeline(nextEval);
          if (thr.some(th => th.abort && nextEval >= th.delay && !evalThreshold(th, M, nextEval).ok)) { stopped = { t: nextEval, why: 'thresholds' }; break; }
          nextEval += 1;
        }
        if (stopped) break;
        best.go();
        if (++loops > LIMIT.iters * 2) throw new Error('STOP:the lab ran ' + LIMIT.iters + ' iterations and stops here.');
      }
    } catch (e) {
      const m = String(e && e.message || e);
      if (m.startsWith('ABORT:')) { stopped = { t: NOW, why: 'test.abort(): ' + m.slice(6) }; exitCode = 108; }
      else if (m.startsWith('STOP:')) return { error: m.slice(5), logs, reqLog };
      else return { error: clean(e), logs, reqLog };
    }
    function sampleTimeline(t) {
      active = 0;
      plans.forEach(p => p.vus.forEach(v => { if (v.clock >= t - 1 && v.s.start <= t && v.iter > 0) active++; }));
      const reqs = M.http_reqs.samples.filter(x => x.t > t - 1 && x.t <= t).length;
      const durs = M.http_req_duration.samples.filter(x => x.t > t - 1 && x.t <= t).map(x => x.v);
      timeline.push({ t, vus: active, rps: reqs, p95: durs.length ? trend(durs)['p(95)'] : null, err: M.http_req_failed.samples.filter(x => x.t > t - 1 && x.t <= t && x.v).length });
      add2('vus', active, t);
    }
    function add2(name, v, t) { metric(name, 'gauge'); add(name, v, t, {}); }
    const end = stopped ? stopped.t : Math.max(t0setup, ...allVUs.map(v => v.clock || 0), NOW);
    while (nextEval <= end + 1e-9 && timeline.length < 4000) { sampleTimeline(nextEval); nextEval += 1; }
    metric('vus_max', 'gauge'); add('vus_max', allVUs.length, end, {});

    /* ---- teardown ---- */
    try { if (typeof __ex.teardown === 'function') { cur = setupVU; NOW = end; __ex.teardown(setupData); cur = null; } } catch (e) { logs.push('ERRO ' + clean(e) + '  at teardown'); }

    /* ---- results ---- */
    const results = thr.map(th => Object.assign({}, th, evalThreshold(th, M, end)));
    if (results.some(r => !r.ok) && !exitCode) exitCode = 99;
    const summary = summarise(M, results, checkNames, groupsSeen, end, scen, stopped, allVUs);
    textSummaryText = summary;
    let shown = summary, written = [];
    if (typeof __ex.handleSummary === 'function') {
      try {
        const r = __ex.handleSummary(summaryData(M, results, end)) || {};
        shown = r.stdout !== undefined ? String(r.stdout) : '';
        written = Object.keys(r).filter(k => k !== 'stdout' && k !== 'stderr');
      } catch (e) { logs.push('ERRO handleSummary: ' + clean(e)); }
    }
    return { summary: shown, written, logs, reqLog, timeline, exitCode, M, results, end, scen, checks: [...checkNames.values()], options: OPTS, stopped, vusMax: allVUs.length };
  }

  function clean(e) { return String(e && e.message || e).replace(/^(STOP|ABORT):/, ''); }

  function parseArgs(a) {
    const r = { env: {} }, w = String(a).trim().split(/\s+/).filter(Boolean);
    for (let i = 0; i < w.length; i++) {
      const k = w[i], v = w[i + 1];
      if (k === '--vus' || k === '-u') { r.vus = +v; i++; }
      else if (k === '--duration' || k === '-d') { r.duration = v; i++; }
      else if (k === '--iterations' || k === '-i') { r.iterations = +v; i++; }
      else if (k === '--stage' || k === '-s') { r.stages = (r.stages || []).concat([{ duration: v.split(':')[0], target: +v.split(':')[1] }]); i++; }
      else if (k === '-e' || k === '--env') { const [a1, ...b] = v.split('='); r.env[a1] = b.join('='); i++; }
    }
    return r;
  }

  function scenarios(o, ex) {
    const list = [];
    if (o.scenarios) {
      for (const [name, s] of Object.entries(o.scenarios)) list.push(norm(name, s));
    } else if (o.stages && o.stages.length) list.push(norm('default', { executor: 'ramping-vus', startVUs: o.vus || 1, stages: o.stages }));
    else if (o.duration && !o.iterations) list.push(norm('default', { executor: 'constant-vus', vus: o.vus || 1, duration: o.duration }));
    else list.push(norm('default', { executor: 'shared-iterations', vus: o.vus || 1, iterations: o.iterations || o.vus || 1 }));
    if (!list.length) throw new Error('No scenarios to run.');
    return list;
    function norm(name, s) {
      const e = s.executor;
      const x = { name, executor: e, exec: s.exec, tags: s.tags, start: dur(s.startTime), grace: dur(s.gracefulStop, 30), done: 0, running: 0 };
      if (!e) throw new Error(`Scenario "${name}" needs an executor, for example executor: 'constant-vus'.`);
      if (e === 'externally-controlled') throw new Error('The externally-controlled executor was removed in k6 v2.0.0. Use constant-vus, ramping-vus or an arrival rate executor.');
      if (e === 'shared-iterations' || e === 'per-vu-iterations') Object.assign(x, { vus: s.vus || 1, iterations: s.iterations || 1, maxDur: dur(s.maxDuration, 600) });
      else if (e === 'constant-vus') { if (!s.duration) throw new Error(`Scenario "${name}": constant-vus needs a duration.`); Object.assign(x, { vus: s.vus || 1, maxDur: dur(s.duration) }); }
      else if (e === 'ramping-vus') { const st = (s.stages || []).map(q => ({ d: dur(q.duration), target: q.target })); if (!st.length) throw new Error(`Scenario "${name}": ramping-vus needs stages.`); Object.assign(x, { startVUs: s.startVUs ?? 1, stages: st, maxDur: st.reduce((a, q) => a + q.d, 0) }); }
      else if (e === 'constant-arrival-rate') { if (!s.rate || !s.duration || !s.preAllocatedVUs) throw new Error(`Scenario "${name}": constant-arrival-rate needs rate, duration and preAllocatedVUs.`); Object.assign(x, { open: true, rate: s.rate, timeUnit: dur(s.timeUnit || '1s'), maxDur: dur(s.duration), preAllocatedVUs: s.preAllocatedVUs, maxVUs: s.maxVUs || s.preAllocatedVUs }); }
      else if (e === 'ramping-arrival-rate') { const st = (s.stages || []).map(q => ({ d: dur(q.duration), target: q.target })); if (!st.length || !s.preAllocatedVUs) throw new Error(`Scenario "${name}": ramping-arrival-rate needs stages and preAllocatedVUs.`); Object.assign(x, { open: true, startRate: s.startRate || 0, timeUnit: dur(s.timeUnit || '1s'), stages: st, maxDur: st.reduce((a, q) => a + q.d, 0), preAllocatedVUs: s.preAllocatedVUs, maxVUs: s.maxVUs || s.preAllocatedVUs }); }
      else throw new Error(`Unknown executor "${e}". The executors are shared-iterations, per-vu-iterations, constant-vus, ramping-vus, constant-arrival-rate and ramping-arrival-rate.`);
      return x;
    }
  }

  /* ---------- thresholds ---------- */
  function parseThresholds(t) {
    const out = [];
    for (const [key, list] of Object.entries(t)) {
      const m = key.match(/^([\w.]+)(?:\{(.*)\})?$/);
      if (!m) throw new Error('Bad threshold metric ' + key);
      const filt = m[2] ? Object.fromEntries(m[2].split(',').map(p => p.split(':').map(x => x.trim()))) : null;
      (Array.isArray(list) ? list : [list]).forEach(it => {
        const o = typeof it === 'string' ? { threshold: it } : it;
        const e = o.threshold.replace(/\s+/g, '').match(/^(avg|min|max|med|count|rate|value|p\((\d+(?:\.\d+)?)\))(<=|>=|<|>|==|===|!=)(\d+(?:\.\d+)?)$/);
        if (!e) throw new Error(`The threshold "${o.threshold}" cannot be read. Write it like "p(95)<500", "rate<0.01" or "count>100".`);
        out.push({ key, metric: m[1], filt, expr: o.threshold, agg: e[1], p: e[2] ? +e[2] : null, op: e[3], lim: +e[4], abort: !!o.abortOnFail, delay: dur(o.delayAbortEval, 0) });
      });
    }
    return out;
  }
  function evalThreshold(th, M, now) {
    const m = M[th.metric];
    if (!m) return { ok: true, val: null, missing: true };
    const s = m.samples.filter(x => x.t <= now + 1e-9 && (!th.filt || Object.entries(th.filt).every(([k, v]) => String(x.tags[k]) === v)));
    const vals = s.map(x => x.v);
    let val;
    if (th.agg === 'rate') val = vals.length ? vals.reduce((a, b) => a + b, 0) / vals.length : 0;
    else if (th.agg === 'count') val = vals.reduce((a, b) => a + b, 0);
    else if (th.agg === 'value') val = vals.length ? vals[vals.length - 1] : 0;
    else { const T = trend(vals); val = th.p !== null ? T.pct(th.p) : T[th.agg]; }
    const ok = { '<': val < th.lim, '<=': val <= th.lim, '>': val > th.lim, '>=': val >= th.lim, '==': val === th.lim, '===': val === th.lim, '!=': val !== th.lim }[th.op];
    return { ok, val, n: vals.length };
  }

  /* ---------- the end of test summary, laid out like k6 v2 ---------- */
  function summarise(M, results, checks, groups, end, scen, stopped, vus) {
    const L = [];
    const fv = (m, v) => m.contains === 'time' ? fmtMs(v) : m.contains === 'data' ? fmtData(v) : String(+v.toFixed(6));
    if (results.length) {
      L.push('  █ THRESHOLDS ', '');
      const by = {};
      results.forEach(r => { (by[r.key] = by[r.key] || []).push(r); });
      for (const [k, rs] of Object.entries(by)) {
        L.push('    ' + k);
        rs.forEach(r => {
          const m = M[r.metric];
          const show = r.val === null ? 'no data' : r.agg === 'rate' ? `rate=${(r.val * 100).toFixed(2)}%` : r.agg === 'count' ? `count=${r.val}` : `${r.agg}=${m ? fv(m, r.val) : r.val}`;
          L.push(`    ${r.ok ? '✓' : '✗'} '${r.expr}' ${show}`);
        });
        L.push('');
      }
      L.push('');
    }
    L.push('  █ TOTAL RESULTS ', '');
    const ch = M.checks.samples;
    if (ch.length) {
      const ok = ch.filter(x => x.v).length, rate = ok / ch.length;
      L.push(`    checks_total.......: ${pad(ch.length, 7)} ${(ch.length / end).toFixed(6)}/s`);
      L.push(`    checks_succeeded...: ${pad((rate * 100).toFixed(2) + '%', 7)} ${ok} out of ${ch.length}`);
      L.push(`    checks_failed......: ${pad(((1 - rate) * 100).toFixed(2) + '%', 7)} ${ch.length - ok} out of ${ch.length}`, '');
      [...checks.values()].filter(c => !c.group).forEach(c => L.push(checkLine(c)));
      L.push('');
    }
    groups.forEach(g => {
      L.push('    █ ' + g.split('::').filter(Boolean).join(' > '), '');
      [...checks.values()].filter(c => c.group === g).forEach(c => L.push('  ' + checkLine(c)));
      L.push('');
    });
    const tr = (name, m, s) => { const T = trend(s.map(x => x.v)); return `avg=${fv(m, T.avg)} min=${fv(m, T.min)} med=${fv(m, T.med)} max=${fv(m, T.max)} p(90)=${fv(m, T['p(90)'])} p(95)=${fv(m, T['p(95)'])}`; };
    const line = (name, txt, ind = '    ') => L.push(`${ind}${name.padEnd(31, '.')}: ${txt}`);
    const one = (name, ind) => {
      const m = M[name]; if (!m || !m.samples.length) return;
      const s = m.samples;
      if (m.type === 'trend') line(name, tr(name, m, s), ind);
      else if (m.type === 'counter') { const sum = s.reduce((a, b) => a + b.v, 0); line(name, `${pad(fv(m, sum), 6)} ${m.contains === 'data' ? fmtData(sum / end) : (sum / end).toFixed(6)}/s`, ind); }
      else if (m.type === 'rate') { const ok = s.filter(x => x.v).length; line(name, `${pad((ok / s.length * 100).toFixed(2) + '%', 6)} ${ok} out of ${s.length}`, ind); }
      else if (m.type === 'gauge') { const v = s.map(x => x.v); line(name, `${pad(v[v.length - 1], 6)} min=${Math.min(...v)}${' '.repeat(6)} max=${Math.max(...v)}`, ind); }
    };
    if (M.http_reqs.samples.length) {
      L.push('    HTTP');
      one('http_req_duration');
      const exp = M.http_req_duration.samples.filter(x => x.tags.expected_response === 'true');
      if (exp.length) line('  { expected_response:true }', tr('', M.http_req_duration, exp));
      one('http_req_failed'); one('http_reqs'); L.push('');
    }
    L.push('    EXECUTION');
    one('dropped_iterations'); one('iteration_duration'); one('iterations'); one('vus'); one('vus_max'); L.push('');
    if (M.data_received.samples.length) { L.push('    NETWORK'); one('data_received'); one('data_sent'); L.push(''); }
    const custom = Object.values(M).filter(m => !BUILTIN.has(m.name) && m.samples.length);
    if (custom.length) { L.push('    CUSTOM'); custom.forEach(m => one(m.name)); L.push(''); }
    L.push('', '');
    const iters = M.iterations.samples.length;
    L.push(`running (${fmtClock(end)}), 0/${vus.length} VUs, ${iters} complete and 0 interrupted iterations`);
    scen.forEach(s => L.push(`${s.name} ${stopped ? '✗' : '✓'} [ 100% ] ${desc(s)}`));
    if (stopped && stopped.why === 'thresholds') L.push('ERRO thresholds on metrics have been crossed, the test was stopped early by abortOnFail');
    else if (results.some(r => !r.ok)) L.push("ERRO thresholds on metrics '" + [...new Set(results.filter(r => !r.ok).map(r => r.key))].join(', ') + "' have been crossed");
    return L.join('\n');
  }
  const BUILTIN = new Set(['http_req_duration', 'http_req_waiting', 'http_req_blocked', 'http_req_connecting', 'http_req_sending', 'http_req_receiving', 'iteration_duration', 'http_reqs', 'http_req_failed', 'iterations', 'checks', 'data_received', 'data_sent', 'dropped_iterations', 'vus', 'vus_max', 'group_duration']);
  function desc(s) {
    if (s.executor === 'constant-vus') return `${s.vus} VUs  ${fmtDur(s.maxDur)}`;
    if (s.executor === 'shared-iterations') return `${s.vus} VUs  ${s.iterations} shared iters`;
    if (s.executor === 'per-vu-iterations') return `${s.vus} VUs  ${s.iterations} iters each`;
    if (s.executor === 'ramping-vus') return `00/${Math.max(...s.stages.map(x => x.target))} VUs  ${fmtDur(s.maxDur)}`;
    if (s.executor === 'constant-arrival-rate') return `${s.rate}/${fmtDur(s.timeUnit)} iters  ${fmtDur(s.maxDur)}`;
    return `ramping arrival rate  ${fmtDur(s.maxDur)}`;
  }
  const fmtClock = s => { const m = Math.floor(s / 60), r = s - m * 60; return (m ? String(m).padStart(1, '0') + 'm' : '') + (r < 10 && m ? '0' : '') + r.toFixed(1).padStart(4, '0') + 's'; };
  const pad = (v, n) => String(v).padEnd(n);
  const fmtData = b => b >= 1e6 ? (b / 1e6).toFixed(1) + ' MB' : b >= 1e3 ? (b / 1e3).toFixed(1) + ' kB' : Math.round(b) + ' B';
  const checkLine = c => c.fail ? `    ✗ ${c.name}\n      ↳  ${Math.round(c.pass / (c.pass + c.fail) * 100)}% — ✓ ${c.pass} / ✗ ${c.fail}` : `    ✓ ${c.name}`;
  function summaryData(M, results, end) {
    const metrics = {};
    for (const m of Object.values(M)) {
      if (!m.samples.length) continue;
      const v = m.samples.map(x => x.v);
      let values;
      if (m.type === 'trend') { const T = trend(v); values = { avg: T.avg, min: T.min, med: T.med, max: T.max, 'p(90)': T['p(90)'], 'p(95)': T['p(95)'] }; }
      else if (m.type === 'counter') { const s = v.reduce((a, b) => a + b, 0); values = { count: s, rate: s / end }; }
      else if (m.type === 'rate') { const s = v.reduce((a, b) => a + b, 0); values = { rate: s / v.length, passes: s, fails: v.length - s }; }
      else values = { value: v[v.length - 1], min: Math.min(...v), max: Math.max(...v) };
      metrics[m.name] = { type: m.type, contains: m.contains, values };
      const th = results.filter(r => r.metric === m.name);
      if (th.length) metrics[m.name].thresholds = Object.fromEntries(th.map(r => [r.expr, { ok: r.ok }]));
    }
    return { metrics, state: { testRunDurationMs: end * 1000, isStdOutTTY: false }, root_group: { name: '', path: '', groups: [], checks: [] }, options: { summaryTrendStats: ['avg', 'min', 'med', 'max', 'p(90)', 'p(95)'] } };
  }

  /* ---------- the lab on the page ---------- */
  function chart(cv, r) {
    const g = cv.getContext('2d'), W = cv.clientWidth || 600, H = 170, dpr = Math.min(2, devicePixelRatio || 1);
    cv.width = W * dpr; cv.height = H * dpr; g.setTransform(dpr, 0, 0, dpr, 0, 0);
    const cs = getComputedStyle(document.documentElement), col = n => cs.getPropertyValue(n).trim();
    g.clearRect(0, 0, W, H);
    const tl = r.timeline || [];
    if (!tl.length) return;
    const x0 = 44, x1 = W - 44, y0 = 16, y1 = H - 24, n = tl.length;
    const X = i => x0 + (n === 1 ? 0 : i / (n - 1)) * (x1 - x0);
    const maxV = Math.max(1, ...tl.map(p => p.vus)), maxR = Math.max(1, ...tl.map(p => p.rps)), maxP = Math.max(1, ...tl.map(p => p.p95 || 0));
    g.strokeStyle = col('--line'); g.lineWidth = 1; g.strokeRect(x0, y0, x1 - x0, y1 - y0);
    g.font = '11px system-ui, sans-serif'; g.fillStyle = col('--ink2');
    g.fillText('0s', x0 - 4, H - 8); g.textAlign = 'right'; g.fillText(tl[n - 1].t + 's', x1, H - 8); g.textAlign = 'left';
    const bw = Math.max(1, (x1 - x0) / n - 1);
    g.fillStyle = 'rgba(125,100,255,.28)';
    tl.forEach((p, i) => { const h = p.rps / maxR * (y1 - y0); g.fillRect(X(i) - bw / 2, y1 - h, bw, h); });
    const line = (key, max, c) => { g.strokeStyle = c; g.lineWidth = 2; g.beginPath(); let s = false; tl.forEach((p, i) => { if (p[key] === null) return; const y = y1 - p[key] / max * (y1 - y0); s ? g.lineTo(X(i), y) : g.moveTo(X(i), y); s = true; }); g.stroke(); };
    line('vus', maxV, '#16a34a'); line('p95', maxP, '#ea580c');
    g.fillStyle = '#16a34a'; g.fillText(`VUs (max ${maxV})`, x0 + 6, y0 + 12);
    g.fillStyle = '#7d64ff'; g.fillText(`requests per second (max ${maxR})`, x0 + 110, y0 + 12);
    g.fillStyle = '#ea580c'; g.fillText(`p(95) response time (max ${fmtMs(maxP)})`, x0 + 300, y0 + 12);
  }

  function ui(host, src, o = {}) {
    host.innerHTML = `<div class="k6-lab">
      <div class="k6-lab-h"><b>${o.title || 'Practice lab'}</b><span>Change the script and press Run. Time is simulated, so a 30 second test takes a moment, against a copy of Bytes Cafe inside this page.</span></div>
      ${o.task ? `<div class="k6-task">${o.task}</div>` : ''}
      <textarea class="k6-code" spellcheck="false" aria-label="k6 script">${esc(src)}</textarea>
      <div class="k6-lab-ctl"><label>Command line flags <input class="k6-args" type="text" value="${esc(o.args || '')}" placeholder="for example --vus 5 --duration 10s" spellcheck="false"></label>
        <button type="button" class="k6-run">Run</button><button type="button" class="k6-reset">Reset</button></div>
      <div class="k6-lab-out" hidden>
        <div class="k6-status"></div>
        <div class="k6-goals"></div>
        <canvas class="k6-chart" height="170"></canvas>
        <details class="k6-reqs"><summary>First requests, one line each</summary><pre></pre></details>
        <div class="cc-cap">Simulated k6 output</div><pre class="cc-out k6-sum"></pre>
      </div></div>`;
    const ta = host.querySelector('.k6-code'), ar = host.querySelector('.k6-args'), outBox = host.querySelector('.k6-lab-out');
    const fit = () => { ta.style.height = 'auto'; ta.style.height = Math.min(640, ta.scrollHeight + 6) + 'px'; };
    ta.addEventListener('input', () => { fit(); outBox.hidden = true; });
    ar.addEventListener('input', () => { outBox.hidden = true; });
    ta.addEventListener('keydown', e => { if (e.key === 'Tab') { e.preventDefault(); const s = ta.selectionStart; ta.setRangeText('  ', s, ta.selectionEnd, 'end'); } });
    setTimeout(fit, 0);
    host.querySelector('.k6-reset').onclick = () => { ta.value = src; ar.value = o.args || ''; outBox.hidden = true; fit(); };
    host.querySelector('.k6-run').onclick = () => {
      const r = run(ta.value, { args: ar.value, files: o.files, env: o.env });
      outBox.hidden = false;
      const st = host.querySelector('.k6-status');
      const sum = host.querySelector('.k6-sum');
      const logTxt = (r.logs || []).slice(0, 30).map(l => l.replace(/^(INFO|WARN|ERRO)/, m => ({ INFO: 'INFO[0000]', WARN: 'WARN[0000]', ERRO: 'ERRO[0000]' })[m])).join('\n');
      if (r.error) {
        st.className = 'k6-status bad'; st.textContent = 'The script did not run: ' + r.error;
        sum.textContent = logTxt || '(nothing printed)';
        host.querySelector('.k6-chart').hidden = true; host.querySelector('.k6-reqs').hidden = true;
      } else {
        const failed = r.exitCode !== 0;
        st.className = 'k6-status ' + (failed ? 'bad' : 'ok');
        st.textContent = failed ? (r.exitCode === 99 ? `Finished with exit code 99: a threshold was crossed${r.stopped ? ' and abortOnFail stopped the test early' : ''}. In CI this run fails.` : `Finished with exit code ${r.exitCode}: ${r.stopped ? r.stopped.why : ''}`)
          : `Finished with exit code 0. ${r.M.iterations.samples.length} iterations and ${r.M.http_reqs.samples.length} requests in ${r.end.toFixed(1)} simulated seconds with up to ${r.vusMax} VUs.`;
        sum.textContent = (logTxt ? logTxt + '\n\n' : '') + (r.summary || '(handleSummary returned no stdout)') + (r.written.length ? '\n\nhandleSummary would also write: ' + r.written.join(', ') : '');
        host.querySelector('.k6-chart').hidden = false; host.querySelector('.k6-reqs').hidden = false;
        chart(host.querySelector('.k6-chart'), r);
        host.querySelector('.k6-reqs pre').textContent = r.reqLog.map(q => `${q.t.toFixed(3).padStart(8)}s  VU ${String(q.vu).padStart(3)}  ${q.method.padEnd(6)} ${q.url.padEnd(26)} ${q.status}  ${fmtMs(q.ms)}`).join('\n');
      }
      const gl = host.querySelector('.k6-goals');
      gl.innerHTML = '';
      if (o.goals) {
        const res = o.goals.map(gd => { let ok = false; try { ok = !r.error && !!new Function('r', 'src', 'args', 'return (' + gd.test + ')')(r, ta.value, ar.value); } catch (e) { ok = false; } return { ok, t: gd.t }; });
        const all = res.every(x => x.ok);
        gl.innerHTML = `<ul>${res.map(x => `<li class="${x.ok ? 'ok' : 'no'}">${x.ok ? '✓' : '✗'} ${x.t}</li>`).join('')}</ul>` + (all ? '<p class="k6-win">Challenge complete. Well done.</p>' : '');
        if (all && typeof FUN !== 'undefined' && FUN.confetti) { const b = host.querySelector('.k6-run').getBoundingClientRect(); FUN.confetti(b.left + b.width / 2, b.top, 50); }
      }
    };
  }

  function boot() {
    document.querySelectorAll('.k6-ex .k6-try').forEach(b => {
      b.addEventListener('click', () => {
        const box = b.closest('.k6-ex');
        let host = box.nextElementSibling;
        if (host && host.classList.contains('k6-labhost')) { host.hidden = !host.hidden; b.textContent = host.hidden ? 'Try it in the practice lab' : 'Close the practice lab'; return; }
        const s = box.querySelector('.k6-src');
        host = document.createElement('div'); host.className = 'k6-labhost';
        box.after(host);
        const files = {};
        box.querySelectorAll('.se-file[data-lang="text"]').forEach(f => { files[f.querySelector('.se-fname').textContent] = [...f.querySelectorAll('.ln')].map(l => l.textContent).join('\n').trim() + '\n'; });
        ui(host, s.textContent, { args: s.dataset.args, files });
        b.textContent = 'Close the practice lab';
      });
    });
    document.querySelectorAll('.k6-challenge').forEach(c => {
      if (c.dataset.on) return; c.dataset.on = '1';
      const d = JSON.parse(c.querySelector('.k6-goal').textContent);
      const host = c.querySelector('.k6-chost');
      ui(host, d.starter, { title: 'Challenge: ' + d.title, task: d.task, goals: d.goals, args: d.args || '', files: d.files });
    });
    document.querySelectorAll('.k6-ostabs').forEach(t => t.querySelectorAll('.k6-os').forEach(b => b.addEventListener('click', () => {
      t.querySelectorAll('.k6-os').forEach(x => x.classList.toggle('on', x === b));
      t.querySelectorAll('.k6-osp').forEach(p => { p.hidden = p.dataset.i !== b.dataset.i; });
    })));
  }
  if (typeof document !== 'undefined') {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
  }
  return { run, transform, dur, ui, parseThresholds };
})();
if (typeof module !== 'undefined') module.exports = K6LAB;
