/* ===== Interactive animations for the Node backend chapters (Express, NestJS, ...), added to assets/viz.js =====
   Every widget takes the reader's own input and replays what the server does with it, step by step.
   <div class="viz" data-viz="ndroute"></div>   one address tried against a list of Express 5 routes, from top to bottom
   <div class="viz" data-viz="ndasync"></div>   a handler that fails, in Express 4 and 5: who hears about it
   <div class="viz" data-viz="ndzod"></div>     a request body checked field by field with a strict or a coercing schema
   <div class="viz" data-viz="nderr"></div>     one error on its way through the error handler to the client and the log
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
})();
