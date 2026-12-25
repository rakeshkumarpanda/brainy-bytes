/* ===== Interactive animations for the Node backend chapters (Express, NestJS, ...), added to assets/viz.js =====
   Every widget takes the reader's own input and replays what the server does with it, step by step.
   <div class="viz" data-viz="ndroute"></div>   one address tried against a list of Express 5 routes, from top to bottom
   <div class="viz" data-viz="ndasync"></div>   a handler that fails, in Express 4 and 5: who hears about it
   <div class="viz" data-viz="ndzod"></div>     a request body checked field by field with a strict or a coercing schema
   <div class="viz" data-viz="nderr"></div>     one error on its way through the error handler to the client and the log
   <div class="viz" data-viz="ndsql"></div>     a visitor's text glued into SQL, or sent beside it as a parameter
   <div class="viz" data-viz="ndmig"></div>     which migration files run on a database, and what a broken one undoes
   <div class="viz" data-viz="ndtx"></div>      a transfer with and without a transaction, and a crash in the middle
   <div class="viz" data-viz="ndrace"></div>    two withdrawals at once: read and write, row lock, one statement, version column
   <div class="viz" data-viz="ndjwt"></div>     a token with chosen claims, signature and age in front of a guard
   <div class="viz" data-viz="ndlimit"></div>   password guesses against a limit, counted per server or in Redis
   <div class="viz" data-viz="ndproxy"></div>   X-Forwarded-For, trust proxy and the address that Express takes from it
   <div class="viz" data-viz="nddrain"></div>   SIGTERM during a request: no handler, close at once, or not ready first
   <div class="viz" data-viz="ndbox"></div>     the NestJS container builds one object: order, reuse, a forgotten provider
   <div class="viz" data-viz="ndmod"></div>     imports, exports, @Global() and a service that is listed twice
   <div class="viz" data-viz="ndscope"></div>   default, transient and request scope: how many objects for how many requests
   The words around each animation (question, rule, takeaway) are in assets/why/javascript.js.

   To add one: nd('ndname', { t: title, s: subtitle, ctl: [controls], view: (step, values) => html, steps: values => [step, ...] }).
   A control is ['seg', key, [[value, label], ...], start] or ['text', key, label, start] or ['num', key, label, min, max, start].
   The first step of the list is the picture before Play. Every other step has m, the explanation. */
(() => {
  const K = VIZ.kit, W = VIZ.widgets, esc = K.esc, $ = K.$;
  if (!document.getElementById('nd-css')) {
    const st = document.createElement('style'); st.id = 'nd-css';
    st.textContent = `.nd-list{list-style:none;margin:6px 0;padding:0;display:grid;gap:6px}
.nd-list li{border:1.5px solid var(--box-line);background:var(--box);border-radius:10px;padding:6px 10px;font-size:13.5px;transition:all .3s;overflow-wrap:anywhere;min-width:0}
.nd-list li b{font-family:var(--font-mono);font-size:12.5px}
.nd-list li small{display:block;color:var(--ink2);font-size:12.5px}
.nd-list li.on,.nd-pipe span.on{background:var(--hl);border-color:var(--hl-line)}
.nd-list li.ok,.nd-pipe span.ok{background:var(--ok);border-color:var(--ok-line)}
.nd-list li.bad,.nd-pipe span.bad{background:var(--bad);border-color:var(--bad-line)}
.nd-list li.dim,.nd-pipe span.dim{opacity:.5}
.nd-pipe{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:8px 0}
.nd-pipe span{padding:5px 9px;border-radius:10px;border:1.5px solid var(--box-line);background:var(--box);font-family:var(--font-mono);font-weight:800;font-size:12px;transition:all .3s;overflow-wrap:anywhere}
.nd-cols{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,190px),1fr));gap:10px;margin:8px 0}
.nd-cols>div{min-width:0}
.nd-h{font-weight:800;font-size:13px;color:var(--ink2);margin:6px 0 2px}
.nd-out{margin:6px 0;padding:8px 12px;border-radius:10px;border:1.5px solid var(--line);background:var(--surface2);font-family:var(--font-mono);font-size:12.5px;font-weight:700;white-space:pre-wrap;overflow-wrap:anywhere;min-height:20px}
.nd-out.yes{background:var(--ok);border-color:var(--ok-line)}
.nd-out.no{background:var(--bad);border-color:var(--bad-line)}`;
    document.head.appendChild(st);
  }
  /* pieces of a picture. cls is '', on, ok, bad or dim */
  const list = items => `<ul class="nd-list">${items.length ? items.map(([h, t, cls]) => `<li class="${cls || ''}"><b>${h}</b>${t ? `<small>${t}</small>` : ''}</li>`).join('') : '<li class="dim">nothing yet</li>'}</ul>`;
  const pipe = items => `<div class="nd-pipe">${items.map(([t, cls]) => `<span class="${cls || ''}">${t}</span>`).join('')}</div>`;
  const head = t => `<div class="nd-h">${t}</div>`;
  const out = (t, cls) => `<div class="nd-out ${cls || ''}">${t}</div>`;
  const cols = (...c) => `<div class="nd-cols">${c.map(x => `<div>${x}</div>`).join('')}</div>`;

  function nd(name, { t, s, ctl, view, steps, ms = 1300 }) {
    W[name] = el => {
      const b = K.shell(el, t, s), v = {};
      b.innerHTML = ctl.map(([kind, key, x, y, z, start]) => {
        if (kind === 'seg') { v[key] = y; return K.seg(key, x, y); }
        if (kind === 'num') { v[key] = start; return `<div class="vz-row">${K.slider(key, x, y, z, start, 1)}</div>`; }
        v[key] = y; return `<div class="vz-row"><span class="jv-lbl">${x}</span><input class="jv-in" data-in="${key}" value="${esc(y)}" aria-label="${x}" maxlength="60" style="flex:0 1 290px;width:290px;max-width:100%"></div>`;
      }).join('') + '<div data-view></div><div class="vz-msg" aria-live="polite"></div><div class="vz-p"></div>';
      let fr = [];
      const P = K.Player($('.vz-p', b), f => {
        $('[data-view]', b).innerHTML = view(fr[f] || {}, v);
        $('.vz-msg', b).innerHTML = f ? `<b>Step ${f} of ${fr.length - 1}.</b> ${fr[f].m}` : 'Press ▶ Play.';
      }, ms);
      const build = () => { fr = steps(v); P.load(fr.length); };
      ctl.forEach(([kind, key]) => {
        if (kind === 'seg') K.wireSeg(b, key, x => { v[key] = x; build(); });
        else if (kind === 'num') K.wireSlider(b, key, x => { v[key] = +x; build(); });
        else $(`[data-in="${key}"]`, b).addEventListener('input', e => { v[key] = e.target.value; build(); });
      });
      build();
    };
  }

  VIZ.nd = { nd, list, pipe, head, out, cols };   // for assets/nodeviz2.js, which holds the animations of the later chapters

  /* ---------- ndroute: which route answers ---------- */
  const ROUTES = [['GET', '/api/menu'], ['GET', '/api/menu/:id'], ['GET', '/api/menu/special'], ['POST', '/api/menu'], ['GET', '/files/*filepath'], ['GET', '/report{.:format}']];
  function matchRoute(pattern, path) {
    if (pattern === '/report{.:format}') { const m = /^\/report(?:\.([^/.]+))?\/?$/i.exec(path); return m ? (m[1] ? { format: m[1] } : {}) : null; }
    const p = pattern.split('/').filter(Boolean), q = path.split('/').filter(Boolean), r = {};
    for (let i = 0; i < p.length; i++) {
      if (p[i][0] === '*') { if (i >= q.length) return null; r[p[i].slice(1)] = q.slice(i); return r; }
      if (i >= q.length) return null;
      if (p[i][0] === ':') r[p[i].slice(1)] = q[i]; else if (p[i].toLowerCase() !== q[i].toLowerCase()) return null;
    }
    return p.length === q.length ? r : null;
  }
  nd('ndroute', {
    t: 'Which route answers this address', s: 'Type your own path and choose a method, then press Play. Express tries the routes in the order in which they were added and stops at the first one that fits.',
    ctl: [['seg', 'm', [['GET', 'GET'], ['POST', 'POST'], ['DELETE', 'DELETE']], 'GET'], ['text', 'p', 'Path', '/api/menu/special?veg=true']],
    view: s => list(ROUTES.map(([m, p], i) => [`${m} ${esc(p)}`, s.why && s.why[i], s.on === i ? 'on' : s.why && s.why[i] ? (s.hit === i ? 'ok' : 'dim') : ''])) + out(s.res || 'no answer yet', s.cls),
    steps(v) {
      const raw = v.p.trim().startsWith('/') ? v.p.trim() : '/' + v.p.trim(), [path, query] = raw.split('?'), why = {}, fr = [{}];
      const add = (m, o) => fr.push({ why: { ...why }, m, ...o });
      add(query === undefined ? `The path is <mark>${esc(path)}</mark>. There is no question mark, so req.query is empty.` : `The question mark ends the path. <mark>${esc(path)}</mark> is compared with the routes, and <mark>${esc(query)}</mark> goes into req.query.`);
      for (let i = 0; i < ROUTES.length; i++) {
        const [m, p] = ROUTES[i], r = matchRoute(p, path);
        if (r && m === v.m) {
          why[i] = 'fits, params ' + esc(JSON.stringify(r));
          const over = i === 1 && path.toLowerCase().replace(/\/$/, '') === '/api/menu/special';
          add(`Route ${i + 1} fits. ${Object.keys(r).length ? `The named parts are filled: <mark>${esc(JSON.stringify(r))}</mark>. Every value is text.` : 'It has no named parts, so req.params is empty.'}`, { on: i });
          add(`Express calls this handler and the search is over. ${over ? 'The route for the fixed word special stands further down and is never reached. Put fixed words above parameters.' : 'Routes further down are not even looked at.'}`, { hit: i, res: `handler of ${m} ${esc(p)} runs`, cls: 'yes' });
          return fr;
        }
        why[i] = r ? `the path fits, but the method is ${m}` : 'the path does not fit';
        add(r ? `Route ${i + 1} fits the path, but it was added for ${m} and the request is ${v.m}. Express goes on.` : `Route ${i + 1} does not fit this path. Express goes on.`, { on: i });
      }
      add('The list is finished and no route answered. Without a handler of your own, Express sends status 404.', { res: '404 Not Found', cls: 'no' });
      return fr;
    } });

  /* ---------- ndasync: a failing handler, Express 4 and 5 ---------- */
  nd('ndasync', {
    t: 'The handler fails. Who hears about it', s: 'Choose the Express version and the way in which the handler fails, then press Play. Watch the promise, the client and the process.',
    ctl: [['seg', 'v', [['4', 'Express 4'], ['5', 'Express 5']], '4'], ['seg', 'k', [['await', 'awaited call fails'], ['forget', 'promise nobody awaits'], ['timer', 'throw inside a timer'], ['next', 'timer calls next(err)']], 'await']],
    view: s => cols(head('The handler') + out(s.h || 'waiting for a request', s.hc), head('The client') + out(s.c || 'no request yet', s.cc), head('The process') + out(s.p || 'running', s.pc)),
    steps(v) {
      const five = v.v === '5', fr = [{}];
      let st = {};
      const add = (m, o) => { st = { ...st, ...o }; fr.push({ ...st, m }); };
      const dead = (ev) => add(`Node.js finds an ${ev} and ends the process with code 1. Every other customer loses the connection too, not only this one.`, { p: `ended with code 1\n${ev}`, pc: 'no', c: v.k === 'forget' ? '201 Created\nthe next request: refused' : 'connection closed, no answer', cc: 'no' });
      add('A request arrives. Express finds the route and calls the handler.', { h: 'running', c: 'waiting' });
      if (v.k === 'await') {
        add('The handler waits for the database. An async function that waits has already given a promise back to Express.', { h: 'promise: pending' });
        add('The database call fails. The await throws, nobody in the handler catches it, and the promise is rejected.', { h: 'promise: rejected', hc: 'no' });
        if (five) {
          add('Express 5 kept the promise and was listening to it. It calls <mark>next(err)</mark> with the error.', { h: 'promise: rejected\nExpress heard it', hc: '' });
          add('The error handler sends status 500. The process is healthy and serves the next request.', { c: '500 something went wrong', cc: 'yes', pc: 'yes' });
        } else {
          add('Express 4 never looked at the value that the handler returned. The error handler is not called.', { h: 'promise: rejected\nnobody listens' });
          dead('unhandled rejection');
        }
      } else if (v.k === 'forget') {
        add('The handler starts to send an email and does not wait for it. That creates a second promise, and the handler does not return it.', { h: 'answering\nemail promise: pending' });
        add('The handler sends 201. For Express this request is finished.', { c: '201 Created', cc: 'yes', h: 'finished\nemail promise: pending' });
        add('Now the email fails. Express has never seen this promise, in version 4 or in version 5.', { h: 'finished\nemail promise: rejected', hc: 'no' });
        dead('unhandled rejection');
      } else {
        add('The handler sets a timer and returns at once. For Express the call is over, and all it can do is wait for an answer.', { h: 'returned\ntimer: waiting' });
        if (v.k === 'timer') {
          add('The timer runs later, called by Node.js and not by Express. The throw inside it finds no catch around it.', { h: 'timer: throws', hc: 'no' });
          dead('uncaught exception');
        } else {
          add('The timer runs later and hands the error over itself with <mark>next(err)</mark>. This works in both versions.', { h: 'timer: next(err)' });
          add('The error handler sends status 500, and the process goes on.', { c: '500 something went wrong', cc: 'yes', pc: 'yes' });
        }
      }
      return fr;
    } });

  /* ---------- ndzod: a body checked field by field ---------- */
  nd('ndzod', {
    t: 'A stranger sends an order', s: 'Type the fields as they would stand in the JSON text and choose the schema, then press Play. Try "3" with quotes, 2.5, true or an empty box, which leaves the field out.',
    ctl: [['text', 'dish', 'dish', '"  Dosa "'], ['text', 'qty', 'qty', '"2"'], ['text', 'admin', 'admin', 'true'],
      ['seg', 'q', [['strict', 'qty: z.number()'], ['coerce', 'qty: z.coerce.number()']], 'strict'], ['seg', 'o', [['strictObject', 'z.strictObject'], ['object', 'z.object']], 'strictObject']],
    view: s => cols(head('Checks') + list(s.rows || []), head('Clean data so far') + out(esc(JSON.stringify(s.data || {}, null, 1)), s.done === 'ok' ? 'yes' : '') + head('Issues') + out(s.issues && s.issues.length ? s.issues.map(esc).join('\n') : 'none', s.issues && s.issues.length ? 'no' : '')) + (s.res ? out(s.res, s.done === 'ok' ? 'yes' : 'no') : ''),
    steps(v) {
      const fr = [{}], rows = [], data = {}, issues = [];
      const val = {};
      let badText = '';
      for (const k of ['dish', 'qty', 'admin']) { const x = v[k].trim(); if (x) { try { val[k] = JSON.parse(x); } catch { badText = badText || k; } } }
      const add = (m, o) => fr.push({ rows: rows.map(r => [...r]), data: { ...data }, issues: [...issues], m, ...o });
      if (badText) { add(`The text for ${badText} is not valid JSON. Words need double quotes. express.json() refuses the whole body, and the schema is never asked.`, { res: '400, the body is not valid JSON', done: 'bad' }); return fr; }
      const type = x => x === null ? 'null' : Array.isArray(x) ? 'array' : typeof x;
      const row = (h, t, c) => { rows.push([h, t, c]); };
      add(`express.json() turned the text into an object: <mark>${esc(JSON.stringify(val))}</mark>. Its fields can still be anything.`);
      const d = val.dish;
      if (typeof d !== 'string') { issues.push(`dish: Invalid input: expected string, received ${'dish' in val ? type(d) : 'undefined'}`); row('dish', 'must be text', 'bad'); add('The rule for dish asks for text. This is something else, so an issue goes on the list. The check goes on with the next field.'); }
      else {
        const t = d.trim();
        if (t.length < 2) { issues.push('dish: Too small: expected string to have >=2 characters'); row('dish', 'needs 2 to 40 characters', 'bad'); add(`dish is text. After trim() it has ${t.length} character${t.length === 1 ? '' : 's'}, and the rule asks for at least 2.`); }
        else if (t.length > 40) { issues.push('dish: Too big: expected string to have <=40 characters'); row('dish', 'needs 2 to 40 characters', 'bad'); add('dish is longer than 40 characters.'); }
        else { data.dish = t; row('dish', 'text of 2 to 40 characters', 'ok'); add(`dish is text of the right length. ${t !== d ? 'trim() removed the spaces around it, so the clean value differs from what was sent.' : 'It is copied into the clean data.'}`); }
      }
      let q = val.qty; const had = 'qty' in val;
      if (v.q === 'coerce') { const old = q; q = Number(q); if (typeof old !== 'number') add(`Coercion runs first: Number(${old === undefined ? 'undefined' : esc(JSON.stringify(old))}) gives <mark>${q}</mark>.${old === '' || old === null || typeof old === 'boolean' ? ' JavaScript turned something that was not a number into one. This is why coercion belongs to addresses, not to JSON bodies.' : ''}`); }
      if (typeof q !== 'number' || Number.isNaN(q)) { issues.push(`qty: Invalid input: expected number, received ${v.q === 'coerce' ? 'NaN' : had ? type(q) : 'undefined'}`); row('qty', 'must be a number', 'bad'); add('qty is not a number for this rule. The issue is added.'); }
      else if (!Number.isInteger(q)) { issues.push('qty: Invalid input: expected int, received number'); row('qty', 'must be a whole number', 'bad'); add('qty is a number, but nobody can order half a dish. The rule int() refuses it.'); }
      else if (q < 1) { issues.push('qty: Too small: expected number to be >=1'); row('qty', 'from 1 to 20', 'bad'); add('qty is a whole number below 1.'); }
      else if (q > 20) { issues.push('qty: Too big: expected number to be <=20'); row('qty', 'from 1 to 20', 'bad'); add('qty is a whole number above 20.'); }
      else { data.qty = q; row('qty', 'whole number from 1 to 20', 'ok'); add('qty is a whole number from 1 to 20. It joins the clean data.'); }
      if ('admin' in val) {
        if (v.o === 'strictObject') { issues.push('Unrecognized key: "admin"'); row('admin', 'not in the schema', 'bad'); add('The schema does not know a field admin. A strict object reports it.'); }
        else { row('admin', 'not in the schema, dropped', 'dim'); add('The schema does not know a field admin. A plain object drops it without a word, so it never reaches the clean data.'); }
      }
      add(issues.length ? `${issues.length} issue${issues.length > 1 ? 's' : ''} in one answer. The client can repair everything at once, and the handler never runs.` : 'No issues. The handler receives the clean data, not the original body.', { res: issues.length ? '400, invalid request' : 'handler runs with the clean data', done: issues.length ? 'bad' : 'ok' });
      return fr;
    } });

  /* ---------- nderr: one error through the error handler ---------- */
  nd('nderr', {
    t: 'What the client sees and what the log keeps', s: 'Choose what goes wrong, then press Play. The error handler asks its questions in order and decides what may leave the building.',
    ctl: [['seg', 'e', [['nf', 'order 42 does not exist'], ['json', 'broken JSON'], ['bug', 'a bug in the code'], ['route', 'unknown path'], ['half', 'fails after half the answer']], 'bug']],
    view: s => list([['1. res.headersSent', 'has an answer already started to leave?', (s.q || {})[1]], ['2. err instanceof HttpError', 'did our own code throw this on purpose?', (s.q || {})[2]], ['3. err.type is entity.parse.failed', 'did the body parser refuse the text?', (s.q || {})[3]], ['4. everything else', 'a bug, or a part that is down', (s.q || {})[4]]])
      + cols(head('The client gets') + out(s.c || 'nothing yet', s.cc), head('The log keeps') + out(s.l || 'nothing yet')),
    steps(v) {
      const fr = [{}], q = {}; let st = {};
      const add = (m, o = {}) => { st = { ...st, ...o }; fr.push({ ...st, q: { ...q }, m }); };
      add({ nf: 'The handler looked for order 42 and threw notFound("Order 42"). This is an error that we expected.', json: 'The client sent a comma too much. express.json() cannot read the body and calls next(err). The handler never runs.', bug: 'The handler read a property of undefined. JavaScript threw a TypeError that nobody planned.', route: 'No route fits. The function after all the routes makes a notFound error and calls next(err).', half: 'The handler had already sent the status 200 and two rows. Then the database went away.' }[v.e]);
      q[1] = 'on'; add('First question: has an answer already started to leave?');
      if (v.e === 'half') { q[1] = 'bad'; add('Yes. The status 200 is on its way and cannot be called back. The only honest signal left is to cut the connection, so the handler passes the error on to Express.', { c: '200, two rows, then the connection breaks', cc: 'no', l: 'Error: lost the database in the middle' }); return fr; }
      q[1] = 'dim'; q[2] = 'on'; add('No, nothing has been sent. Second question: is it one of our own HttpError objects?');
      if (v.e === 'nf' || v.e === 'route') { q[2] = 'ok'; const w = v.e === 'nf' ? 'Order 42 was not found' : 'Route DELETE /nothing-here was not found'; add('Yes. We wrote its message ourselves, so it is safe to show. The status comes from the error.', { c: `404 Not Found\n${w}`, cc: 'yes', l: 'no stack trace needed' }); return fr; }
      q[2] = 'dim'; q[3] = 'on'; add('No. Third question: does it come from the body parser?');
      if (v.e === 'json') { q[3] = 'ok'; add('Yes. The mistake is in the request, so the status is 400. The text of the parser is replaced by a plain sentence.', { c: '400 Bad Request\nThe body is not valid JSON', cc: 'yes', l: 'no stack trace needed' }); return fr; }
      q[3] = 'dim'; q[4] = 'ok'; add('No. So it is a surprise. Its message may name files, tables or addresses, and none of that belongs in an answer.');
      add('The client gets a general sentence and a request id. The log gets the message and the stack under the same id, and that id connects the two.', { c: '500 Internal Server Error\nSomething went wrong. Quote the request id.\nrequestId: req-4', cc: 'no', l: '[req-4] TypeError: Cannot read\nproperties of undefined' });
      return fr;
    } });

  /* ---------- ndsql: a value glued into SQL, or sent beside it ---------- */
  const PEOPLE = ['Asha', 'Ravi', 'Meera', "O'Brien"];
  nd('ndsql', {
    t: 'The same input, glued in or sent beside', s: "Type a name as a visitor would, then press Play. Try Asha, then O'Brien, then a text with quotes that adds a second condition.",
    ctl: [['text', 'n', 'Name', "x' or '1'='1"], ['seg', 'k', [['glue', 'glued into the text'], ['param', 'sent as $1']], 'glue']],
    view: s => head('SQL text that Postgres reads') + out(s.sql || 'nothing sent yet', s.sc) + (s.par !== undefined ? head('Values beside it') + out(s.par) : '') + head('Rows that come back') + pipe(PEOPLE.map(p => [esc(p), s.rows ? (s.rows.includes(p) ? 'ok' : 'dim') : ''])),
    steps(v) {
      const n = v.n, fr = [{}]; let st = {};
      const add = (m, o) => { st = { ...st, ...o }; fr.push({ ...st, m }); };
      if (v.k === 'param') {
        add('The program sends a fixed text. Where the name belongs there is only the mark $1.', { sql: 'select name from users where name = $1' });
        add('Postgres reads this text and makes a plan. The plan has one gap, for one value. At this moment Postgres has not seen the name at all.', { sc: 'yes' });
        add('Now the name arrives in its own part of the message. Whatever stands in it, it can only fill the gap.', { par: esc(JSON.stringify([n])) });
        const r = PEOPLE.filter(p => p === n);
        add(r.length ? `Postgres compares each name with the value and finds ${esc(r[0])}. Exactly one row comes back.` : 'Postgres compares each name with the whole text, quotes and all. Nobody has such a name, so no row comes back. Nothing broke and nothing leaked.', { rows: r });
        return fr;
      }
      add('The program builds one long text and puts the name between two quotes.', { sql: `select name from users where name = '<mark>${esc(n)}</mark>'` });
      let i = 0; const t = n + "'";
      while (i < t.length && !(t[i] === "'" && t[i + 1] !== "'")) i += t[i] === "'" ? 2 : 1;
      const val = t.slice(0, i).replace(/''/g, "'"), rest = t.slice(i + 1);
      if (!rest.trim()) {
        const r = PEOPLE.filter(p => p === val);
        add('Postgres reads up to the closing quote. This time the quote is the one that the program wrote, so the text means what we wanted.', { sc: 'yes' });
        add(r.length ? 'One row comes back. This is why the fault survives every test with friendly names.' : 'Nobody has this name. No row comes back.', { rows: r });
        return fr;
      }
      add('Postgres reads up to the first closing quote. That quote came from the visitor and not from the program.', { sql: `select name from users where name = '${esc(val)}'<mark>${esc(rest)}</mark>`, sc: 'no' });
      const m = /^\s*or\s+(?:'([^']*)'\s*=\s*'([^']*)'|(\d+)\s*=\s*(\d+))\s*(?:'|--.*)?$/i.exec(rest);
      if (m) {
        const yes = m[1] !== undefined ? m[1] === m[2] : m[3] === m[4], r = PEOPLE.filter(p => yes || p === val);
        add(`Everything after it is now read as SQL. The visitor has added a second condition, ${yes ? 'and this one is true for every row' : 'though this one is false for every row'}.`);
        add(yes ? 'All rows come back, to somebody who asked for one name. The value has become part of the question.' : 'The rows are the same as before, but the visitor has learned that the door is open.', { rows: r, sc: 'no' });
      } else if (/^\s*--/.test(rest)) add('Two dashes start a comment in SQL, so the rest is ignored. The visitor has decided where our question ends.', { rows: PEOPLE.filter(p => p === val) });
      else add('Everything after it is read as SQL, and it makes no sense. Postgres answers with a syntax error, and an honest visitor gets status 500.', { rows: [] });
      return fr;
    } });

  /* ---------- ndmig: the migrator compares files and the table of applied migrations ---------- */
  nd('ndmig', {
    t: 'Which migration files run on this database', s: 'Choose how many files the project has and how many this database has already seen. Make the last file broken if you like, then press Play.',
    ctl: [['num', 'files', 'Files in the folder', 1, 5, 4], ['num', 'done', 'Already applied here', 0, 5, 1], ['seg', 'bad', [['0', 'all files are fine'], ['1', 'the last file is broken']], '0']],
    view: (s, v) => cols(head('Folder drizzle/') + list(Array.from({ length: v.files }, (_, i) => [`000${i}_step.sql`, (s.f || [])[i] && s.f[i][0], (s.f || [])[i] ? s.f[i][1] : ''])), head('Table __drizzle_migrations') + list((s.t || Array.from({ length: Math.min(v.done, v.files) }, (_, i) => i)).map(i => [`row ${i + 1}: file 000${i}`, '', i >= Math.min(v.done, v.files) ? 'on' : '']))) + (s.res ? out(s.res, s.cls) : ''),
    steps(v) {
      const n = v.files, d = Math.min(v.done, n), fr = [{}], f = [], t = Array.from({ length: d }, (_, i) => i);
      const add = (m, o) => fr.push({ f: f.map(x => [...x]), t: [...t], m, ...o });
      add(d ? `The migrator asks the table for the last row. It belongs to file 000${d - 1}.` : 'The table is empty or does not exist yet, so the migrator creates it. This database is new.');
      for (let i = 0; i < d; i++) f[i] = ['older, skipped', 'dim'];
      if (d) add(`${d === 1 ? 'File 0000 is' : `Files 0000 to 000${d - 1} are`} not newer than that row, so ${d === 1 ? 'it is' : 'they are'} skipped. Their text is not compared. Nobody would notice an edit here.`);
      if (d === n) { add('No newer file is left. The migrator ends without changing anything, and running it again is harmless.', { res: 'nothing to do', cls: 'yes' }); return fr; }
      add('BEGIN. All new files run in one transaction.');
      for (let i = d; i < n; i++) {
        f[i] = ['running', 'on']; add(`File 000${i} is newer, so its SQL is sent.`);
        if (v.bad === '1' && i === n - 1) {
          f[i] = ['error', 'bad']; add('Postgres refuses this statement. It names a table that does not exist.');
          for (let k = d; k < i; k++) f[k] = ['undone', 'dim'];
          t.length = d;
          add(`ROLLBACK. ${i > d ? 'The good files of this run are undone as well, so the database looks exactly as it did before.' : 'The database looks exactly as it did before.'} The deploy must stop here, and the old version of the app keeps working.`, { res: 'failed, nothing changed', cls: 'no' });
          return fr;
        }
        f[i] = ['done', 'ok']; t.push(i); add(`It worked. A row for file 000${i} goes into the table.`);
      }
      add('COMMIT. The new tables and the new rows become visible at the same moment.', { res: `${n - d} applied`, cls: 'yes' });
      return fr;
    } });

  /* ---------- ndtx: a transfer, with or without a transaction, and a crash in the middle ---------- */
  nd('ndtx', {
    t: 'Asha sends money to Ravi', s: 'Choose the amount, whether the two updates share a transaction, and whether the server dies between them. Then press Play.',
    ctl: [['num', 'amt', 'Amount', 10, 150, 30], ['seg', 'tx', [['0', 'two loose updates'], ['1', 'one transaction']], '0'], ['seg', 'cr', [['0', 'server stays up'], ['1', 'server dies in the middle']], '1']],
    view: (s, v) => cols(head('What everybody else sees') + list([['Asha', String(s.a ?? 100), s.ac], ['Ravi', String(s.r ?? 50), s.rc]]), head('Our private changes') + list(s.p || [])) + out(`total ${(s.a ?? 100) + (s.r ?? 50)}, should be 150`, (s.a ?? 100) + (s.r ?? 50) === 150 ? 'yes' : 'no'),
    steps(v) {
      const x = +v.amt, tx = v.tx === '1', fr = [{}]; let st = { a: 100, r: 50, p: [] };
      const add = (m, o) => { st = { ...st, ac: '', rc: '', ...o }; fr.push({ ...st, m }); };
      if (tx) add('BEGIN. From now on this connection keeps its changes to itself.');
      add(tx ? `Ravi gets ${x} more. Only our own connection can see it.` : `Ravi gets ${x} more. Without BEGIN each statement is final at once, so everybody sees it.`, tx ? { p: [['Ravi', String(50 + x), 'on']] } : { r: 50 + x, rc: 'on' });
      if (v.cr === '1') {
        add('The server process dies here. The second update is never sent.');
        add(tx ? 'Postgres notices that the connection is gone and throws the private changes away. It is as if we had never begun.' : `Nobody repairs this. Ravi has ${x} that Asha never lost, and no error is stored anywhere.`, tx ? { p: [] } : { rc: 'bad' });
        return fr;
      }
      if (x > 100) {
        add(`Asha would have ${100 - x}. The check on the table forbids a balance below zero, so Postgres refuses the second update.`, tx ? { p: [['Ravi', String(50 + x), 'on'], ['Asha', 'refused', 'bad']] } : { ac: 'bad' });
        add(tx ? 'ROLLBACK. The first update disappears together with the second. Nobody ever saw it.' : 'The first update has already happened and stays. Our program would now have to find out how to undo it by itself.', tx ? { p: [] } : { rc: 'bad' });
        return fr;
      }
      add(tx ? `Asha gets ${x} less. Still private.` : `Asha gets ${x} less. Between the two updates everybody could see a wrong total.`, tx ? { p: [['Ravi', String(50 + x), ''], ['Asha', String(100 - x), 'on']] } : { a: 100 - x, ac: 'on' });
      if (tx) add('COMMIT. Both changes become visible in the same instant. No other connection ever saw one without the other.', { a: 100 - x, r: 50 + x, p: [], ac: 'ok', rc: 'ok' });
      else add('This time it went well. It goes well almost always, and that is why the fault is found so late.');
      return fr;
    } });

  /* ---------- ndrace: two withdrawals at the same moment, four ways ---------- */
  nd('ndrace', {
    t: 'Two withdrawals at the same moment', s: 'Choose the balance, the two amounts and the way in which the code protects itself, then press Play. Compare what was paid with what the row says.',
    ctl: [['num', 'b', 'Balance', 50, 200, 100], ['num', 'x', 'A takes', 10, 100, 70], ['num', 'y', 'B takes', 10, 100, 70], ['seg', 'k', [['plain', 'read, then write'], ['lock', 'FOR UPDATE'], ['one', 'one statement'], ['ver', 'version column']], 'plain']],
    view: (s, v) => cols(head('Request A') + list(s.A || []), head('Request B') + list(s.B || []), head('The row') + list([[`balance ${s.b ?? v.b}`, s.lock || (s.ver ? `version ${s.ver}` : ''), s.bc]])) + (s.res ? out(s.res, s.cls) : ''),
    steps(v) {
      const fr = [{}], A = [], B = []; let b = v.b, paid = 0, ver = v.k === 'ver' ? 1 : 0, lock = '';
      const add = (m, o) => fr.push({ A: A.map(q => [...q]), B: B.map(q => [...q]), b, ver, lock, m, ...o });
      const end = () => { const ok = paid + b === v.b; add(ok ? `Paid out ${paid}, the row fell by ${v.b - b}. The books are right.` : `Paid out ${paid}, but the row fell only by ${v.b - b}. The shop has lost ${paid - (v.b - b)}, and no error was reported.`, { res: `started with ${v.b}, paid ${paid}, row says ${b}`, cls: ok ? 'yes' : 'no' }); return fr; };
      if (v.k === 'plain') {
        A.push([`reads ${b}`]); B.push([`reads ${b}`]); add(`Both requests read ${b}. Reading never waits for reading.`);
        const ra = b, okA = ra >= v.x, okB = ra >= v.y;
        A.push([okA ? `${ra} − ${v.x} = ${ra - v.x}` : 'too little, refuse']); B.push([okB ? `${ra} − ${v.y} = ${ra - v.y}` : 'too little, refuse']); add('Each computes in JavaScript, with the number it has read. Neither knows of the other.');
        if (okA) { b = ra - v.x; paid += v.x; A.push([`writes ${b}`, 'pays ' + v.x, 'ok']); add(`A writes ${b} and pays ${v.x}.`, { bc: 'on' }); }
        if (okB) { b = ra - v.y; paid += v.y; B.push([`writes ${b}`, 'pays ' + v.y, okA ? 'bad' : 'ok']); add(okA ? `B writes ${b}, computed from the old number. The change made by A is overwritten.` : `B writes ${b}.`, { bc: okA ? 'bad' : 'on' }); }
        return end();
      }
      if (v.k === 'lock') {
        A.push([`reads ${b}, takes the lock`]); lock = 'locked by A'; add(`A reads ${b} with FOR UPDATE. The row is now locked.`, { bc: 'on' });
        B.push(['waits', '', 'dim']); add('B asks for the same row with FOR UPDATE and has to wait. Its connection from the pool waits with it.');
        const okA = b >= v.x; if (okA) { b -= v.x; paid += v.x; } A.push([okA ? `writes ${b}` : 'refuses', 'COMMIT', okA ? 'ok' : '']); lock = ''; add('A decides, writes and commits. The commit opens the lock.', { bc: 'on' });
        B[0] = [`reads ${b}`]; lock = 'locked by B'; add(`Only now does B get its answer, and it is the new number, ${b}.`, { bc: 'on' });
        const okB = b >= v.y; if (okB) { b -= v.y; paid += v.y; } B.push([okB ? `writes ${b}` : 'refuses', 'COMMIT', okB ? 'ok' : '']); lock = ''; add(okB ? `${b + v.y} is enough for ${v.y}. B writes ${b}.` : `${b} is less than ${v.y}. B refuses, and that is the right answer.`);
        return end();
      }
      if (v.k === 'one') {
        add('Both send one statement: set balance = balance - amount where balance >= amount. No number travels to JavaScript.');
        const okA = b >= v.x; if (okA) { b -= v.x; paid += v.x; } A.push([okA ? '1 row changed' : '0 rows changed', okA ? 'pays ' + v.x : 'refuses', okA ? 'ok' : '']); B.push(['waits for the row', '', 'dim']); add('Postgres runs the statement of A first. It locks the row by itself for this moment.', { bc: 'on' });
        const okB = b >= v.y; if (okB) { b -= v.y; paid += v.y; } B[0] = [okB ? '1 row changed' : '0 rows changed', okB ? 'pays ' + v.y : 'refuses', okB ? 'ok' : '']; add(okB ? 'Then B. Postgres checks the condition again with the new balance, and it still holds.' : `Then B. Postgres checks the condition again with the new balance, and it no longer holds. Zero rows change, and the program reads that as no.`, { bc: 'on' });
        return end();
      }
      const r = b, vv = ver; A.push([`reads ${b}, version ${vv}`]); B.push([`reads ${b}, version ${vv}`]); add('Both read the balance and the version. Nobody locks anything.');
      const okA = r >= v.x; if (okA) { b = r - v.x; paid += v.x; ver++; A.push([`writes ${b} if version is ${vv}`, 'it is, so 1 row', 'ok']); add('A writes, but only if the version is still the one it has read. It is, and the version goes up.', { bc: 'on' }); } else { A.push(['refuses']); add('A has too little and refuses.'); }
      if (r < v.y) { B.push(['refuses']); add('B has too little and refuses.'); return end(); }
      if (!okA) { b = r - v.y; paid += v.y; ver++; B.push([`writes ${b}`, '1 row', 'ok']); add('B writes. The version is unchanged, so it works.', { bc: 'on' }); return end(); }
      B.push([`writes ${r - v.y} if version is ${vv}`, 'it is not, so 0 rows', 'bad']); add(`B tries the same, but the version is ${ver} now. Zero rows change. B knows that it was too late.`);
      B.push([`reads again: ${b}, version ${ver}`]); add('B starts again from the beginning, with fresh numbers.');
      if (b >= v.y) { b -= v.y; paid += v.y; ver++; B.push([`writes ${b}`, '1 row', 'ok']); add('Now it is enough, and nobody is in the way.', { bc: 'on' }); } else { B.push(['refuses']); add(`${b} is less than ${v.y}, so B refuses.`); }
      return end();
    } });

  /* ---- one token in front of a guard ---- */
  nd('ndjwt', {
    t: 'A token knocks at the door', s: 'Write a token, choose how it was made and how old it is, and send DELETE /orders/1 with it. The route wants the role admin.',
    ctl: [['seg', 'role', [['customer', 'role customer'], ['admin', 'role admin']], 'admin'], ['seg', 'k', [['ours', 'signed by our login'], ['edit', 'edited after signing'], ['other', 'signed with another key'], ['none', 'alg none']], 'ours'], ['seg', 'aud', [['orders-api', 'for orders-api'], ['billing-api', 'for billing-api']], 'orders-api'], ['num', 'age', 'Age in minutes', 0, 40, 3], ['seg', 'g', [['strict', 'jwtVerify'], ['lax', 'decodeJwt only']], 'strict']],
    view: (s, v) => cols(head('The token') + list([[`alg: ${v.k === 'none' ? 'none' : 'HS256'}`, 'header'], [`role: ${v.role}, aud: ${v.aud}`, `claims, it lives 15 minutes and is ${v.age} old`], [{ ours: 'signature fits', edit: 'signature of the old text', other: 'signature of a stranger', none: 'no signature' }[v.k], 'signature']]), head('The guard') + list(s.c || [])) + (s.res ? out(s.res, s.cls) : ''),
    steps(v) {
      const fr = [{}], c = [], add = (m, o) => fr.push({ c: c.map(q => [...q]), m, ...o });
      const end = (n, m, bad) => { add(m, { res: n, cls: bad ? 'no' : 'yes' }); return fr; };
      const role = () => {
        const forged = v.k !== 'ours' || v.aud !== 'orders-api' || v.age > 15;
        c.push(['role', `needs admin, the token says ${v.role}`, v.role === 'admin' ? 'ok' : 'bad']);
        if (v.role !== 'admin') return end('403 forbidden', v.g === 'lax' && forged ? 'The answer is 403, but only because the sender wrote customer. One changed word would open the door.' : 'We know who this is, and this person may not delete. That is 403, not 401.');
        return v.g === 'lax' && forged ? end('204 deleted', 'The order is gone. The server believed a token that it should have refused. No line in the log looks unusual.', 1) : end('204 deleted', 'Every check has passed, so the order is deleted.');
      };
      c.push(['three parts', 'header, claims, signature', 'ok']); add('The guard cuts the token at the dots. Up to now it has only read text, and anybody can write text.');
      if (v.g === 'lax') { c.push(['signature', 'not checked', 'dim'], ['audience and age', 'not checked', 'dim']); add('decodeJwt opens the claims and stops there. Nobody has asked who wrote them.'); return role(); }
      if (v.k === 'none') { c.push(['algorithm', 'none is not in our list', 'bad']); add('Our list of algorithms holds only HS256. The token asks for none.'); return end('401 ERR_JOSE_ALG_NOT_ALLOWED', 'Refused. The token does not get to decide how it is checked.'); }
      c.push(['algorithm', 'HS256 is in our list', 'ok']); add('The header names HS256, and that is the one on our list.');
      if (v.k !== 'ours') { c.push(['signature', 'does not fit', 'bad']); add(v.k === 'edit' ? 'The guard computes the signature of the text it has received. The text was changed, so the result is another one.' : 'The guard computes the signature with our key. The stranger had another key, so the result is another one.'); return end('401 ERR_JWS_SIGNATURE_VERIFICATION_FAILED', 'Refused. Without our key nobody can make a signature that fits.'); }
      c.push(['signature', 'fits', 'ok']); add('The guard computes the signature with our key and gets the same one. The text is ours and unchanged.');
      if (v.aud !== 'orders-api') { c.push(['audience', 'made for billing-api', 'bad']); add('The token is real, but it was made for another service.'); return end('401 ERR_JWT_CLAIM_VALIDATION_FAILED', 'Refused. A key for the flat upstairs does not open this one.'); }
      c.push(['issuer and audience', 'made by us, for this service', 'ok']); add('It names the right issuer and the right audience.');
      if (v.age > 15) { c.push(['age', `${v.age} minutes, allowed are 15`, 'bad']); add('The token was good once. Its time is over.'); return end('401 ERR_JWT_EXPIRED', 'Refused. The client has to ask for a new token.'); }
      c.push(['age', `${v.age} of 15 minutes`, 'ok']); add('It is still valid.');
      return role();
    } });

  /* ---- a login limit on several servers ---- */
  nd('ndlimit', {
    t: 'How many guesses get through', s: 'Set the limit, the number of servers and where they count. A script then guesses passwords as fast as it can, within one minute.',
    ctl: [['num', 'l', 'Limit per minute', 1, 10, 3], ['num', 'n', 'Guesses', 1, 60, 12], ['num', 'k', 'Servers', 1, 4, 2], ['seg', 's', [['mem', 'each counts alone'], ['red', 'shared count in Redis']], 'mem']],
    view: (s, v) => { const c = s.c || Array(v.s === 'red' ? 1 : v.k).fill(0);
      return cols(head('Counters') + list(c.map((x, i) => [`${v.s === 'red' ? 'Redis' : 'server ' + (i + 1)}: ${x}`, x > v.l ? 'over the limit' : `limit ${v.l}`, x > v.l ? 'bad' : i === s.at ? 'on' : ''])), head('Answers') + list([[`401: ${s.ok || 0}`, 'the guess was checked'], [`429: ${s.no || 0}`, 'refused at the door']])) + (s.res ? out(s.res, s.cls) : ''); },
    steps(v) {
      const N = v.s === 'red' ? 1 : v.k, c = Array(N).fill(0), fr = [{}]; let ok = 0, no = 0;
      const hit = i => { const j = i % N; c[j]++; if (c[j] > v.l) no++; else ok++; return j; };
      const add = (m, o) => fr.push({ c: [...c], ok, no, m, ...o });
      const show = Math.min(v.n, 6);
      for (let i = 0; i < show; i++) { const j = hit(i), who = v.k > 1 ? `The balancer sends guess ${i + 1} to server ${i % v.k + 1}.` : `Guess ${i + 1} arrives.`;
        add(`${who} ${v.s === 'red' ? 'The count in Redis' : 'Its own count'} is now ${c[j]}. ${c[j] > v.l ? 'That is over the limit, so the answer is 429 and no password is checked.' : 'That is allowed, so the password is checked and it is wrong.'}`, { at: j }); }
      if (v.n > show) { for (let i = show; i < v.n; i++) hit(i); add(`The other ${v.n - show} guesses follow in the same minute.`); }
      add(`${ok} of ${v.n} guesses were checked. You wrote a limit of ${v.l}.`, { res: ok > v.l ? `${ok} guesses a minute, the limit says ${v.l}` : `${ok} checked, ${no} refused`, cls: ok > v.l ? 'no' : 'yes' });
      c.fill(0); add('The minute is over and the counting starts again from zero. A limit slows a script down. It does not stop it for ever.');
      return fr;
    } });

  /* ---- whose address is it ---- */
  nd('ndproxy', {
    t: 'Whose address does the server see', s: 'The caller really lives at 203.0.113.9. Type what the caller claims, choose how many proxies stand in between and what you told Express.',
    ctl: [['text', 'x', 'X-Forwarded-For written by the caller', '1.2.3.4'], ['seg', 'h', [['0', 'no proxy'], ['1', '1 proxy'], ['2', '2 proxies']], '1'], ['seg', 'tr', [['0', 'trust proxy off'], ['1', '1'], ['2', '2'], ['all', 'true']], '1']],
    view: (s, v) => head('Header on its way') + out(s.hd ? 'X-Forwarded-For: ' + esc(s.hd) : 'no X-Forwarded-For') + head('Read from the near end') + pipe((s.p || []).map(([t, c]) => [esc(t), c])) + (s.res ? out(esc(s.res), s.cls) : ''),
    steps(v) {
      const me = '203.0.113.9', px = ['10.0.0.1', '10.0.0.2'], h = Number(v.h), fr = [{}];
      const parts = v.x.split(',').map(a => a.trim()).filter(Boolean); let hd = parts.join(', ');
      const add = (m, o) => fr.push({ hd, m, ...o });
      add(parts.length ? `The caller sends a header with the text ${esc(hd)}. Anybody can write anything there.` : 'The caller sends no such header.');
      let peer = me; for (let i = 0; i < h; i++) { hd = hd ? hd + ', ' + peer : peer; add(`Proxy ${i + 1} adds the address that it sees on its own line, ${peer}, at the end.`); peer = px[i]; }
      const chain = [peer, ...hd.split(',').map(a => a.trim()).filter(Boolean).reverse()], n = v.tr === 'all' ? chain.length : Number(v.tr);
      const at = Math.min(n, chain.length - 1), paint = k => chain.map((a, i) => [a, i < k ? 'dim' : i === k ? 'on' : '']);
      add(`Express starts with the machine that holds the line to it, ${peer}. Then it reads the header from the end.`, { p: paint(0) });
      add(n === 0 ? 'You told it to trust nobody, so it ignores the header.' : v.tr === 'all' ? 'You told it to trust everybody, so it walks to the far end.' : `You told it to trust ${n}, so it steps over ${at} and takes the next one.`, { p: paint(at) });
      const ip = chain[at]; add(ip === me ? 'That is the true address. Limits and logs are right.' : px.includes(ip) ? 'That is your own proxy. All visitors look like one, and they share one budget.' : 'That is what the caller typed. With another text in each request, the caller gets a new budget each time.', { p: paint(at), res: 'req.ip = ' + ip, cls: ip === me ? 'yes' : 'no' });
      return fr;
    } });

  /* ---- SIGTERM in the middle of a request ---- */
  nd('nddrain', {
    t: 'The server is told to stop', s: 'A request is running when SIGTERM arrives. Choose how long it still needs, how patient the platform is and what your code does. The balancer in this picture needs 2 seconds to notice.',
    ctl: [['num', 'r', 'The request needs, seconds', 3, 60, 8], ['num', 'g', 'Grace period, seconds', 10, 60, 30], ['seg', 'k', [['none', 'no handler'], ['close', 'close at once'], ['wait', 'not ready, wait 5 s, close']], 'none']],
    view: (s, v) => head(`Clock: ${s.t ?? 0} s of ${v.g} s`) + cols(head('The running request') + list([[s.a || `needs ${v.r} s more`, '', s.ac]]), head('A new request after 1 s') + list([[s.b || 'not here yet', '', s.bc]]), head('The process') + list([[s.p || 'serving', '', s.pc]])) + (s.res ? out(s.res, s.cls) : ''),
    steps(v) {
      const fr = [{}], S = { t: 0 }, add = (m, o) => { Object.assign(S, o); fr.push({ ...S, m }); };
      if (v.k === 'none') {
        add('SIGTERM arrives. Nobody listens for it, so Node.js ends the process. That is the default.', { p: 'ended', pc: 'bad' });
        add('The line of the running request breaks. The client sees a network error and cannot know if the work was done.', { a: 'cut off', ac: 'bad' });
        add('The balancer has not noticed yet and sends one more request. Nobody is there.', { t: 1, b: 'connection refused', bc: 'bad' });
        add('Two failed requests, and this happens at every deploy.', { res: '2 requests failed', cls: 'no' }); return fr;
      }
      let lost = 0;
      if (v.k === 'close') {
        add('SIGTERM arrives. server.close() shuts the door for new connections and waits for the running request.', { p: 'draining', pc: 'on' });
        add('The balancer has not noticed yet and sends one more request. The door is shut.', { t: 1, b: 'connection refused', bc: 'bad' }); lost++;
        add('After 2 seconds the balancer has taken this server off its list.', { t: 2 });
      } else {
        add('SIGTERM arrives. The server answers 503 on /readyz from now on, and it goes on serving.', { p: 'not ready, still serving', pc: 'on' });
        add('The balancer has not noticed yet and sends one more request. It is served as usual.', { t: 1, b: 'answered with 200', bc: 'ok' });
        add('After 2 seconds the balancer has noticed the 503 and sends nothing more.', { t: 2 });
        if (v.r <= 5) add('The running request is finished.', { t: Math.max(2, v.r), a: 'answered with 200', ac: 'ok' });
        add('After 5 seconds the server closes the door. Nobody stands in front of it any more.', { t: 5, p: 'draining' });
      }
      const from = v.k === 'wait' ? 5 : 0, end = Math.max(from, v.r);
      if (end >= v.g) { lost++;
        add(`The clock reaches ${v.g} seconds. The platform sends SIGKILL, and no program can catch that one.`, { t: v.g, p: 'killed', pc: 'bad', a: 'cut off', ac: 'bad' });
add('The request was longer than the patience of the platform. Raise the grace period, or move such long work to a queue.', { res: `${lost} request${lost > 1 ? 's' : ''} failed`, cls: 'no' }); return fr; }
      if (!(v.k === 'wait' && v.r <= 5)) add('The running request is finished.', { t: end, a: 'answered with 200', ac: 'ok' });
      add('Now nobody needs the database. The pool is closed and the process ends with code 0.', { p: 'ended, code 0', pc: 'ok', res: lost ? 'the running request was saved, 1 new one failed' : 'no request failed', cls: lost ? 'no' : 'yes' });
      return fr;
    } });

  /* ---- how the container builds one object ---- */
  const NEEDS = { AuditLog: [], PriceService: [], MenuService: ['PriceService'], OrdersService: ['MenuService', 'PriceService', 'AuditLog'], OrdersController: ['OrdersService'] };
  nd('ndbox', {
    t: 'Ask the container for one object', s: 'Choose what you want and what somebody forgot to register. Then watch in which order the objects are made.',
    ctl: [['seg', 'w', [['OrdersController', 'OrdersController'], ['OrdersService', 'OrdersService'], ['MenuService', 'MenuService']], 'OrdersController'], ['seg', 'x', [['', 'all registered'], ['PriceService', 'no PriceService'], ['MenuService', 'no MenuService'], ['AuditLog', 'no AuditLog']], '']],
    view: (s, v) => cols(head('What the constructors ask for') + list(Object.keys(NEEDS).filter(k => k !== v.x).map(k => [k, NEEDS[k].length ? 'needs ' + NEEDS[k].join(', ') : 'needs nothing', s.now === k ? 'on' : '']).reverse()), head('Made so far') + list((s.made || []).map((k, i) => [k, 'object ' + (i + 1), s.fresh === k ? 'ok' : s.again === k ? 'on' : '']))) + (s.path ? head('On the way') + pipe(s.path.map((k, i) => [k, i === s.path.length - 1 ? (s.bad ? 'bad' : 'on') : ''])) : '') + (s.res ? out(s.res, s.cls) : ''),
    steps(v) {
      const fr = [{}], made = [], add = (m, o) => fr.push({ made: [...made], m, ...o });
      const get = (k, path) => {
        const p = [...path, k];
        if (k === v.x) { add(`${path.at(-1) || 'You'} asked for ${k}, and nobody has registered it.`, { path: p, bad: 1, res: path.length ? `Nest can't resolve dependencies of the ${path.at(-1)}` : `${k} is not registered`, cls: 'no' }); return false; }
        if (made.includes(k)) { add(`${path.at(-1)} needs ${k}. There is one already, so it gets the same object.`, { path: p, again: k }); return true; }
        add(NEEDS[k].length ? `${k} is wanted. Its constructor asks for ${NEEDS[k].join(' and ')}, so these come first.` : `${k} is wanted. It needs nothing.`, { path: p, now: k });
        for (const n of NEEDS[k]) if (!get(n, p)) return false;
        made.push(k); add(NEEDS[k].length ? `Everything for ${k} is there. Now new ${k}(${NEEDS[k].join(', ')}) is called.` : `new ${k}() is called and the object is kept.`, { path: p, fresh: k }); return true;
      };
      if (get(v.w, [])) add('Finished. The parts were made before the whole, and each of them once.', { res: made.join(' → '), cls: 'yes' });
      else add('The start stops here. A forgotten line shows up now and not at the first visitor.', { res: `Nest can't resolve dependencies`, cls: 'no' });
      return fr;
    } });

  /* ---- may this module use that service ---- */
  nd('ndmod', {
    t: 'Can OrdersService get a MenuService', s: 'MenuModule owns MenuService. OrdersModule wants to use it. Turn the four switches and see what Nest does at the start.',
    ctl: [['seg', 'e', [['1', 'MenuModule exports it'], ['0', 'no exports']], '1'], ['seg', 'i', [['1', 'OrdersModule imports MenuModule'], ['0', 'no imports']], '0'], ['seg', 'g', [['0', 'normal module'], ['1', '@Global()']], '0'], ['seg', 'o', [['0', 'not listed again'], ['1', 'listed again in OrdersModule']], '0']],
    view: (s, v) => cols(head('MenuModule' + (v.g === '1' ? ', global' : '')) + list([['MenuService', v.e === '1' ? 'exported, may be seen outside' : 'private', s.a]]), head('OrdersModule') + list([['OrdersService', 'needs MenuService', s.b], ...(v.o === '1' ? [['MenuService', 'listed here as well', s.c]] : [])])) + (s.res ? out(s.res, s.cls) : ''),
    steps(v) {
      const fr = [{}], add = (m, o) => fr.push({ ...fr.at(-1), m, ...o });
      add('Nest wants to make OrdersService. Its constructor asks for MenuService.', { b: 'on' });
      if (v.o === '1') {
        add('It looks into the providers of OrdersModule first. MenuService stands there, so a new one is made for this module.', { c: 'ok' });
        add('MenuModule makes its own MenuService as well. There are two objects now, and what one learns the other does not know.', { a: 'bad', b: 'ok', res: 'it starts, with 2 MenuService objects', cls: 'no' });
        add('No error appears. You notice it on the day when a price is changed in one of them.'); return fr;
      }
      add('It looks into the providers of OrdersModule first. Nothing is there.');
      if (v.i === '0' && v.g === '0') { add('OrdersModule imports nothing, and MenuModule is not global. Nest looks no further, even if the service is one folder away.', { b: 'bad', res: `Nest can't resolve dependencies of the OrdersService (?)`, cls: 'no' }); add('The cure is imports: [MenuModule].'); return fr; }
      add(v.i === '1' ? 'Then it looks into the imported MenuModule, but only at the things that are exported.' : 'MenuModule is global, so its exports count as imported everywhere.', { a: 'on' });
      if (v.e === '0') { add('MenuService is private there.', { a: 'bad', b: 'bad', res: `Nest can't resolve dependencies of the OrdersService (?)`, cls: 'no' }); add('The cure is exports: [MenuService] in MenuModule.'); return fr; }
      add('MenuService is exported. OrdersService gets the one that MenuModule owns.', { a: 'ok', b: 'ok', res: 'it starts, with 1 MenuService object', cls: 'yes' });
      if (v.g === '1' && v.i === '0') add('It works, but nothing in OrdersModule tells a reader where the service comes from. Keep @Global() for very few things.'); else add('Both files say what is going on. One lends, the other borrows.');
      return fr;
    } });

  /* ---- how many objects ---- */
  nd('ndscope', {
    t: 'How many objects are made', s: 'Two controllers use one service. Choose how long the service lives and how many requests come in, and count.',
    ctl: [['seg', 'k', [['s', 'default'], ['t', 'TRANSIENT'], ['r', 'REQUEST']], 's'], ['num', 'a', 'Requests to controller A', 0, 5, 2], ['num', 'b', 'Requests to controller B', 0, 5, 1]],
    view: (s, v) => cols(head('Controllers') + list((s.c || []).map(([n, o, x]) => [n, o, x])), head('Services') + list((s.s || []).map(([n, o, x]) => [n, o, x]))) + (s.res ? out(s.res, s.cls) : ''),
    steps(v) {
      const fr = [{}], c = [], sv = []; let cls = 'yes';
      const add = (m, o) => { fr.push({ c: c.map(q => [...q]), s: sv.map(q => [...q]), m, ...o }); [...c, ...sv].forEach(q => { q[2] = ''; }); };
      if (v.k === 's') { sv.push(['service 1', 'shared by all', 'ok']); c.push(['A', 'holds service 1', 'ok'], ['B', 'holds service 1', 'ok']); add('At the start one service is made. Both controllers hold the same one.'); }
      if (v.k === 't') { sv.push(['service 1', 'belongs to A', 'ok'], ['service 2', 'belongs to B', 'ok']); c.push(['A', 'holds service 1', 'ok'], ['B', 'holds service 2', 'ok']); add('At the start each controller gets a service of its own.'); }
      if (v.k === 'r') { cls = 'no'; add('At the start nothing is made. The service belongs to a request, and there is none yet. So the controllers must wait as well.'); }
      let nr = 0;
      for (const [n, k] of [['A', v.a], ['B', v.b]]) for (let i = 0; i < k; i++) { nr++;
        if (v.k === 'r') { sv.push([`service ${nr}`, `for request ${nr}`, 'ok']); c.push([`${n} number ${i + 1}`, `for request ${nr}`, 'ok']); add(`Request ${nr} goes to ${n}. A new service is made for it, and a new controller ${n} to hold it. Afterwards both are thrown away.`); }
        else { const j = n === 'A' ? 0 : 1; c[j][2] = 'on'; sv[v.k === 't' ? j : 0][2] = 'on'; add(`Request ${nr} goes to ${n}. Everything is there already, so nothing is made.`); } }
      add(v.k === 'r' ? 'The number grows with the traffic. You wrote one word at the service, and the controllers changed as well.' : 'The number does not depend on the traffic. Do not keep the data of one visitor in such an object, because the next one sees it too.', { res: `${sv.length} service${sv.length === 1 ? '' : 's'}, ${c.length} controller${c.length === 1 ? '' : 's'} for ${nr} request${nr === 1 ? '' : 's'}`, cls });
      return fr;
    } });
})();
