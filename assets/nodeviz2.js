/* ===== Interactive animations for the later Node backend chapters (NestJS from the pipeline on) =====
   Load it after assets/nodeviz.js, it uses the helper nd() and the small picture parts from there (VIZ.nd).
   nest-pipeline:         ndpipe (one request through all stations), ndlevel (global, controller, route),
                          ndonion (two interceptors around a handler), ndfilter (which filter gets the error)
   nest-validate-config:  ndquery (address text turned by a schema), ndenv (which source of settings wins),
                          ndpatch (a change sent through three schemas), ndbreak (is this change to a contract safe)
   The words around each animation are in assets/why/javascript.js. */
(() => {
  const { nd, list, pipe, head, out, cols } = VIZ.nd, esc = VIZ.kit.esc;

  /* ---------- ndpipe: one request through all stations ---------- */
  const ST = ['middleware', 'guard', 'interceptor in', 'pipe', 'handler', 'interceptor out', 'filter'];
  nd('ndpipe', {
    t: 'One request walks through the building', s: 'The route is DELETE /menu/:id. It needs a staff key, and the id must be a whole number. The menu holds the dishes 1 and 2. Type an id and choose the key, then press Play.',
    ctl: [['text', 'id', 'id in the address', '2'], ['seg', 'k', [['0', 'no key'], ['1', 'a good key']], '1'], ['seg', 'p', [['ok', 'path is right'], ['typo', 'path has a typo']], 'ok']],
    view: s => pipe(ST.map(n => [n, (s.c || {})[n] || ''])) + cols(head('In the hands of this station') + out(s.v || 'the request has not arrived'), head('The client') + out(s.r || 'waiting', s.cls)),
    steps(v) {
      const fr = [{}], c = {}, id = v.id.trim(); let now = {};
      const add = (n, k, m, o = {}) => { for (const q in c) if (c[q] === 'on') c[q] = 'ok'; if (n) c[n] = k; now = { ...now, ...o }; fr.push({ ...now, c: { ...c }, m }); };
      const no = (n, status, text, m) => { add(n, n === 'middleware' ? 'ok' : 'bad', m); ST.slice(ST.indexOf(n) + 1, 6).forEach(q => { c[q] = 'dim'; }); add('filter', 'on', `The error goes straight to the filter. It turns it into an answer with the status ${status}. The stations in between are skipped.`, { r: `${status}\n${text}`, cls: 'no', v: 'an error object' }); return fr; };
      add('middleware', 'on', 'Middleware comes first. It gives the request a number. It sees only a path, and it does not know which method will answer.', { v: `DELETE /${v.p === 'ok' ? 'menu' : 'mneu'}/${esc(id)}` });
      if (v.p !== 'ok') return no('middleware', 404, 'Cannot DELETE /mneu/' + esc(id), 'Express looks for a route and finds none for this path. No guard is asked, because a guard belongs to a method and there is none.');
      add('guard', 'on', 'The route is found. Now the guard asks who is there. It can read the labels on the method.', { v: v.k === '1' ? 'x-staff-key: asha-...' : 'no x-staff-key' });
      if (v.k !== '1') return no('guard', 401, 'A staff key is needed', 'There is no key, so the guard throws. The id has not been looked at, even if it is nonsense.');
      add('interceptor in', 'on', 'The key belongs to Asha. The first half of the interceptor runs and starts a stopwatch.', { v: 'staff: Asha' });
      add('pipe', 'on', `The pipe takes the piece out of the address. It is text at this moment, ${esc(JSON.stringify(id))}.`, { v: 'id = ' + esc(JSON.stringify(id)) });
      if (!/^-?\d+$/.test(id)) return no('pipe', 400, 'Validation failed (numeric string is expected)', 'This text is not a whole number. The pipe throws, and the handler is never called.');
      const n = Number(id);
      add('handler', 'on', `Now it is the number ${n}. Your method runs and asks the service to remove the dish.`, { v: 'remove(' + n + ')' });
      if (n !== 1 && n !== 2) return no('handler', 404, `Dish ${n} is not on the menu`, `The service does not know dish ${n} and throws an error. The method does not catch it, and that is fine.`);
      add('interceptor out', 'on', 'The method returned a value. The second half of the interceptor runs, stops the watch and may change the value.', { v: `{ removed: ${n} }` });
      add(null, '', 'Nest turns the value into JSON and sends it. The filter had nothing to do.', { r: `200\n{"removed":${n}}`, cls: 'yes' });
      c.filter = 'dim'; fr[fr.length - 1].c = { ...c };
      return fr;
    } });

  /* ---------- ndlevel: global, controller, route ---------- */
  nd('ndlevel', {
    t: 'Three levels, and who comes first', s: 'The same kind of station stands at all three levels. Choose the kind, and choose the level that stops the request. For filters, choose the level that knows the error.',
    ctl: [['seg', 'k', [['guard', 'guards'], ['pipe', 'pipes'], ['inter', 'interceptors'], ['filter', 'filters']], 'guard'], ['seg', 'w', [['none', 'nobody'], ['global', 'global'], ['controller', 'controller'], ['route', 'route']], 'none']],
    view: s => list((s.r || []).map(x => x)) + (s.res ? out(s.res, s.cls) : ''),
    steps(v) {
      const L = ['global', 'controller', 'route'], fr = [{ r: [...L.map(l => [l, '']), ['your method', '']] }];
      const st = {}, add = (m, o) => fr.push({ r: [...L, 'your method'].map(l => [l, ...(st[l] || ['', ''])]), m, ...o });
      if (v.k === 'filter') {
        st['your method'] = ['throws an error', 'bad']; add('The method throws. Filters are asked from the inside to the outside, so the nearest one comes first.');
        for (const l of [...L].reverse()) {
          if (l === v.w) { st[l] = ['catches it and answers', 'ok']; add(`The filter at the level ${l} knows this error. It writes the answer, and nobody else is asked.`, { res: `answered by the ${l} filter`, cls: 'yes' }); return fr; }
          st[l] = ['does not know this error', 'dim']; add(`The filter at the level ${l} has other names in its brackets. The search goes on.`);
        }
        add('None of yours fits. The filter that Nest brings along answers with 500 and writes the error into the log.', { res: '500 Internal server error', cls: 'no' }); return fr;
      }
      const no = { guard: 'says no', pipe: 'refuses the value', inter: 'has the answer already' }[v.k], yes = { guard: 'says yes', pipe: 'passes the value on', inter: 'first half done' }[v.k];
      const back = [];
      for (const l of L) {
        if (l === v.w) {
          st[l] = [no, v.k === 'inter' ? 'ok' : 'bad'];
          add(`The one at the level ${l} ${no}. Whatever lies further inside is never called.`);
          if (v.k !== 'inter') { add(`The error leaves for the filters.`, { res: v.k === 'guard' ? '401 or 403' : '400', cls: 'no' }); return fr; }
          for (const b of back.reverse()) { st[b] = ['second half done', 'ok']; add(`On the way out the level ${b} sees the value as well.`); }
          add('The client gets an answer, and your method did not run.', { res: `answered by the ${l} interceptor`, cls: 'yes' }); return fr;
        }
        st[l] = [yes, 'on']; back.push(l); add(`${{ global: 'The global one comes first.', controller: 'Then the one on the controller.', route: 'Then the one on the method itself.' }[l]} It ${v.k === 'inter' ? 'does its first half and calls next.handle()' : yes}.`);
      }
      st['your method'] = ['runs', 'ok']; add('All three have let the request pass. Your method runs.');
      if (v.k === 'inter') for (const b of back.reverse()) { st[b] = ['second half done', 'ok']; add(`The way out is the way in, read backwards. Now the second half at the level ${b}.`); }
      add(v.k === 'inter' ? 'The first one in was the last one out.' : 'From the outside to the inside, and one no is enough.', { res: '200', cls: 'yes' });
      return fr;
    } });

  /* ---------- ndonion: two interceptors around a handler ---------- */
  nd('ndonion', {
    t: 'Two layers around one method', s: 'One layer packs the answer into { data }, the other writes down what it sees. Choose which one lies outside and what happens in the middle.',
    ctl: [['text', 'x', 'The method returns', 'Idli'], ['seg', 'o', [['log', 'the diary outside'], ['pack', 'the packer outside']], 'log'], ['seg', 'h', [['ok', 'the method returns'], ['bad', 'the method throws'], ['mem', 'the inner layer remembers the answer']], 'ok']],
    view: (s, v) => { const A = v.o === 'log' ? ['diary', 'packer'] : ['packer', 'diary']; return list([['outside: ' + A[0], s.a, s.ac], ['inside: ' + A[1], s.b, s.bc], ['the method', s.h, s.hc]]) + cols(head('What flows') + out(s.v || 'nothing yet', s.vc), head('Written in the diary') + out(s.d || 'empty')); },
    steps(v) {
      const fr = [{}], A = v.o === 'log' ? ['diary', 'packer'] : ['packer', 'diary']; let s = {}, val = JSON.stringify(v.x);
      const add = (m, o) => { s = { ...s, ac: '', bc: '', hc: '', ...o }; fr.push({ ...s, m }); };
      add(`The request reaches the outer layer first, the ${A[0]}. It calls next.handle(), and that is the way in.`, { a: 'waits for the answer', ac: 'on' });
      if (v.h === 'mem') add(`The inner layer, the ${A[1]}, has the answer of the last minute in its pocket. It does not call next.handle(), so the method sleeps on.`, { b: 'answers by itself', bc: 'ok', h: 'was never called', hc: 'dim', v: esc(val) });
      else {
        add(`Then the inner layer, the ${A[1]}. It calls next.handle() too.`, { b: 'waits for the answer', bc: 'on' });
        if (v.h === 'bad') {
          add('The method throws an error. From here an error flows outwards and not a value.', { h: 'throws', hc: 'bad', v: 'Error: no stove', vc: 'no' });
          add('map() and tap(fn) are only for values. The packer does nothing with an error.', { [A[1] === 'packer' ? 'b' : 'a']: 'steps aside' });
          add('A diary with only tap(fn) stays empty. The one in this chapter also has catchError, so it writes a line and throws the same error again.', { d: 'failed: no stove', [A[0] === 'diary' ? 'a' : 'b']: 'wrote, and passed it on' });
          add('The error leaves both layers and goes to the filters.', { v: 'filter: 500', vc: 'no' }); return fr;
        }
        add('The method returns its value.', { h: 'returned', hc: 'ok', v: esc(val) });
      }
      const act = (who, key) => {
        if (who === 'packer') { val = `{"data":${val}}`; add('The packer puts the value into a box, map(data => ({ data })).', { [key]: 'packed it', [key + 'c']: 'ok', v: esc(val) }); }
        else add('The diary looks at the value with tap and writes it down. It changes nothing.', { [key]: 'wrote it down', [key + 'c']: 'ok', d: esc(val) });
      };
      act(A[1], 'b'); act(A[0], 'a');
      add(v.o === 'log' ? 'The diary was outside, so it saw the packed value, the same one that the client gets.' : 'The diary was inside, so it saw the bare value and knows nothing about the box.', { v: '200 ' + esc(val), vc: 'yes' });
      return fr;
    } });

  /* ---------- ndfilter: which filter gets the error ---------- */
  const FE = { dish: ['DishNotFound', 'Dish 9 is not on the menu'], http: ['BadRequestException', 'Validation failed (numeric string is expected)'], bug: ['Error', 'connect ECONNREFUSED 10.2.0.7:5432'] };
  nd('ndfilter', {
    t: 'An error looks for its filter', s: 'Choose what went wrong and which filters are registered, in which order. Watch what the client learns and what only the log learns.',
    ctl: [['seg', 'e', [['dish', 'the dish does not exist'], ['http', 'a pipe says 400'], ['bug', 'the database is down']], 'dish'], ['seg', 'f', [['none', 'no filter of ours'], ['good', '[Last, Menu]'], ['bad', '[Menu, Last]']], 'good']],
    view: s => list(s.q || []) + cols(head('The client reads') + out(s.c || 'nothing yet', s.cc), head('The log reads') + out(s.l || 'nothing yet')),
    steps(v) {
      const [name, msg] = FE[v.e], fr = [{}];
      const names = { Menu: '@Catch(DishNotFound, SoldOut)', Last: '@Catch(), everything', Nest: 'the filter that Nest brings along' };
      const order = v.f === 'none' ? ['Nest'] : v.f === 'good' ? ['Menu', 'Last', 'Nest'] : ['Last', 'Menu', 'Nest'], q = order.map(n => [n, names[n], '']);
      let s = {}; const add = (m, o) => { s = { ...s, ...o }; fr.push({ ...s, q: q.map(x => [...x]), m }); };
      add(`A ${name} flies out of the method. ${v.f === 'none' ? 'You have registered no filter.' : 'Nest asks the filter that stands last in your list first.'}`);
      for (let i = 0; i < order.length; i++) {
        const n = order[i];
        if (n === 'Menu' && v.e !== 'dish') { q[i][2] = 'dim'; add(`The names in the brackets of MenuFilter do not fit ${name}. The next one is asked.`); continue; }
        q[i][2] = 'ok';
        if (n === 'Menu') { add('The class fits. MenuFilter knows that this means 404 and that its text may be shown.', { c: `404 DishNotFound\n${msg}`, cc: 'yes', l: 'nothing, this was expected' }); return fr; }
        if (v.e === 'http') { add(`${n === 'Last' ? 'LastFilter' : 'The filter of Nest'} sees an HttpException. It carries its own status, so this status is sent.`, { c: `400\n${msg}`, cc: 'yes', l: 'nothing, this was expected' }); return fr; }
        if (v.e === 'dish') {
          add(n === 'Last' ? 'LastFilter takes everything. MenuFilter would have known better, but nobody asks it now.' : 'Nest knows only its own HttpException. Every other error is a surprise for it.', { l: `ERROR ${msg}` });
          add('A customer who typed a wrong number reads that the server is broken. Somebody may even be woken up at night.', { c: '500 Something went wrong', cc: 'no' }); return fr;
        }
        add('This is a real surprise. The address of the database belongs into the log and to nobody else.', { l: `ERROR ${msg}` });
        add('The client gets a general sentence. With LastFilter there is also a number that connects the answer with the log.', { c: n === 'Last' ? '500 Something went wrong. Quote E1.' : '500 Internal server error', cc: 'no' }); return fr;
      }
      return fr;
    } });

  /* ---------- ndquery: what a schema makes of the text in an address ---------- */
  nd('ndquery', {
    t: 'Text in an address meets a schema', s: 'The rules are max: z.coerce.number().int().positive(), and veg in two forms. Write what stands behind max= and veg=. Leave a box empty to send an empty text, or write a minus to leave the name out.',
    ctl: [['text', 'max', 'max=', '100'], ['text', 'veg', 'veg=', 'false'], ['seg', 'b', [['string', 'veg: z.stringbool()'], ['coerce', 'veg: z.coerce.boolean()']], 'string']],
    view: s => head('What arrives') + out(s.a ? esc(s.a) : 'nothing yet') + cols(head('Fields') + list(s.f || []), head('What the method gets') + out(s.r || 'not called yet', s.cls)),
    steps(v) {
      const fr = [{}], got = {}, f = []; let bad = 0;
      for (const k of ['max', 'veg']) if (v[k].trim() !== '-') got[k] = v[k];
      const a = JSON.stringify(got), add = (m, o) => fr.push({ a, f: f.map(x => [...x]), m, ...o });
      add('Express cuts the address at the question mark, at each & and at each =. Everything is text, even what looks like a number.');
      const data = {};
      if (!('max' in got)) { f.push(['max', 'not sent, allowed to be missing', 'dim']); add('max was not sent. It is optional, so nothing is checked.'); }
      else {
        const n = Number(got.max);
        f.push(['max', `Number(${JSON.stringify(got.max)}) gives ${n}`, 'on']); add(`Coercion comes first. JavaScript turns the text ${esc(JSON.stringify(got.max))} into ${n}.${got.max.trim() === '' ? ' An empty text becomes 0, and that surprises many people.' : ''}`);
        const why = Number.isNaN(n) ? 'expected number, received NaN' : !Number.isInteger(n) ? 'expected int' : n <= 0 ? 'expected number to be >0' : '';
        f[0] = ['max', esc(why || `${n} is a whole number above 0`), why ? 'bad' : 'ok']; if (why) bad++; else data.max = n;
        add(why ? `Then the rules look at ${n}. They refuse it.` : 'Then the rules look at the number. It passes.');
      }
      if (!('veg' in got)) { f.push(['veg', 'not sent, the default is false', 'dim']); data.veg = false; add('veg was not sent. The default steps in, and the method gets false.'); }
      else if (v.b === 'coerce') {
        const b = Boolean(got.veg), odd = b && /^(false|no|0|off)$/i.test(got.veg.trim()); data.veg = b; f.push(['veg', `Boolean(${esc(JSON.stringify(got.veg))}) gives ${b}`, odd ? 'bad' : 'ok']);
        add(`z.coerce.boolean() asks only if the text is empty. ${b ? 'This one is not, so it counts as true.' : 'It is, so it counts as false.'}${odd ? ' The caller said no, and we understood yes. No error appears.' : ''}`);
      } else {
        const t = got.veg.toLowerCase(), y = ['true', '1', 'yes', 'on', 'y', 'enabled'].includes(t), n = ['false', '0', 'no', 'off', 'n', 'disabled'].includes(t);
        f.push(['veg', y || n ? `the word ${esc(t)} means ${y}` : 'not a word that means yes or no', y || n ? 'ok' : 'bad']); if (y || n) data.veg = y; else bad++;
        add(y || n ? 'z.stringbool() knows a short list of words for yes and no. This one is on it.' : 'z.stringbool() has a short list of words for yes and no. This text is not on it, so it is refused.');
      }
      add(bad ? `${bad} field${bad > 1 ? 's' : ''} refused. The method is never called.` : 'All fields are clean. The method gets real numbers and real yes or no values.', { r: bad ? '400 Bad Request' : esc(JSON.stringify(data)), cls: bad ? 'no' : 'yes' });
      return fr;
    } });

  /* ---------- ndenv: which source of a setting wins ---------- */
  nd('ndenv', {
    t: 'Where does OPEN_HOUR come from', s: 'Write the value in each place, or a minus when the name is missing there. The rule is z.coerce.number().int().min(0).max(23).default(8).',
    ctl: [['text', 'env', 'environment', '-'], ['text', 'dot', 'file .env', '9'], ['seg', 's', [['loose', 'rule as above'], ['tight', 'refuse an empty text first']], 'loose']],
    view: s => list(s.q || [['environment of the process', ''], ['file .env', ''], ['default in the schema', '']]) + cols(head('Raw text') + out(s.raw === undefined ? 'not known yet' : esc(s.raw)), head('settings.get("OPEN_HOUR")') + out(s.r || 'not known yet', s.cls)),
    steps(v) {
      const fr = [{}], q = [['environment of the process', '', ''], ['file .env', '', ''], ['default in the schema', '8', '']]; let raw;
      const e = v.env.trim(), d = v.dot.trim(), add = (m, o) => fr.push({ q: q.map(x => [...x]), raw, m, ...o });
      const lit = t => t === '' ? 'an empty text' : esc(t);
      if (e !== '-') {
        q[0] = [q[0][0], lit(e), 'ok']; raw = JSON.stringify(e); add('The environment is asked first. The name is there, so this value wins.');
        if (d !== '-') { q[1] = [q[1][0], lit(d) + ', ignored', 'dim']; add('The file has a value too, and it is ignored. A server in the cloud can overrule a file that somebody left in the folder.'); }
      } else {
        q[0] = [q[0][0], 'not there', 'dim']; add('The environment is asked first. The name is not there.');
        if (d !== '-') { q[1] = [q[1][0], lit(d), 'ok']; raw = JSON.stringify(d); add('Then the file .env. The name is there.'); }
        else { q[1] = [q[1][0], 'not there', 'dim']; q[2][2] = 'ok'; raw = 'undefined'; add('The file does not have it either. The value is undefined, so the default of the schema steps in.', {}); add('The service starts with 8.', { r: '8', cls: 'yes' }); return fr; }
      }
      const t = JSON.parse(raw);
      if (t === '' && v.s === 'tight') { add('The first rule refuses an empty text. The start stops with a clear message, and the old version keeps running.', { r: 'start refused', cls: 'no' }); return fr; }
      const n = Number(t);
      add(`The schema turns the text into a number. Number(${esc(raw)}) gives ${n}.`);
      if (!Number.isInteger(n) || n < 0 || n > 23) add('The number does not pass the rules. The start stops, and the message names the setting.', { r: 'start refused', cls: 'no' });
      else if (t === '') add('0 is a whole number from 0 to 23, so it passes. The kitchen opens at midnight, and nobody wrote a zero anywhere.', { r: '0', cls: 'no' });
      else add('It passes. From now on every part of the app reads a number, not a text.', { r: String(n), cls: 'yes' });
      return fr;
    } });

  /* ---------- ndpatch: one change through three schemas ---------- */
  nd('ndpatch', {
    t: 'A caller changes only the price', s: 'The stored dish has the tags veg and spicy. Choose the schema for changes and what the caller sends.',
    ctl: [['num', 'p', 'New price', 50, 200, 130], ['seg', 's', [['lazy', 'NewDish.partial()'], ['right', 'tags without a default'], ['full', 'NewDish, not partial']], 'lazy'], ['seg', 'w', [['price', 'only price'], ['tags', 'price and tags: []'], ['none', 'an empty object']], 'price']],
    view: s => cols(head('Sent') + out(s.a || 'nothing yet'), head('After the schema') + out(s.b || 'nothing yet', s.bc)) + head('The dish in the table') + out(s.d || '{"name":"Masala dosa","price":120,"tags":["veg","spicy"]}', s.dc),
    steps(v) {
      const sent = v.w === 'none' ? {} : v.w === 'tags' ? { price: v.p, tags: [] } : { price: v.p }, fr = [{}]; let st = { a: JSON.stringify(sent) };
      const add = (m, o) => { st = { ...st, ...o }; fr.push({ ...st, m }); };
      add('The caller sends only what should change. That is what PATCH means.');
      if (v.s === 'full') { add('This schema wants a name every time, because it was made for new dishes. The change is refused.', { b: '400, name is missing', bc: 'no' }); add('The caller now has to send the whole dish. That is PUT and not PATCH.'); return fr; }
      const out1 = { ...sent };
      if (v.s === 'lazy' && !('tags' in sent)) { out1.tags = []; add('partial() allows every field to be missing. But the default of tags is still there, and a default fills in what is missing.', { b: JSON.stringify(out1), bc: 'no' }); }
      else if (v.s === 'right' && v.w === 'none') { add('Nothing was sent. The extra rule at the end wants at least one field.', { b: '400, send at least one field', bc: 'no' }); return fr; }
      else add('Missing fields stay missing. Only what was sent comes out.', { b: JSON.stringify(out1), bc: 'yes' });
      const d = { name: 'Masala dosa', price: 120, tags: ['veg', 'spicy'], ...out1 }, lost = v.w !== 'tags' && !d.tags.length;
      add(lost ? 'The change is laid over the stored dish. The empty list replaces the two tags. The caller never spoke about tags, and they are gone.' : v.w === 'tags' ? 'The change is laid over the stored dish. This caller asked for an empty list, so it is right that the tags are gone.' : 'The change is laid over the stored dish. The price is new and the tags are untouched.', { d: JSON.stringify(d), dc: lost ? 'no' : 'yes' });
      return fr;
    } });

  /* ---------- ndbreak: is this change to a contract safe ---------- */
  const BR = {
    addopt: ['a new field, not required', { in: [1, 'Old callers do not send it, and nothing asks for it.'], out: [1, 'Old readers see one field more and ignore it, if they were written with care.'] }],
    addreq: ['a new field that is always there', { in: [0, 'Old callers do not send it. Every one of their requests now gets 400.'], out: [1, 'Old readers see one field more and ignore it. A promise was added and none was taken away.'] }],
    drop: ['a field is removed', { in: [1, 'Old callers may still send it. A plain object ignores it, but a strict object refuses it, so check which one you have.'], out: [0, 'Old readers look for it and find undefined.'] }],
    type: ['a number becomes a text', { in: [0, 'Old callers still send a number. They get 400.'], out: [0, 'Old readers calculate with it. 120 plus "120" gives nonsense and no error.'] }],
    wider: ['a list of words gets one more', { in: [1, 'Old callers send the old words, and these are still allowed.'], out: [0, 'Old readers meet a word that they have never heard of. A switch without a default does nothing or crashes.'] }] };
  nd('ndbreak', {
    t: 'Will an old client survive this change', s: 'The app of a customer was built a year ago and will not be updated tonight. Choose the change, and choose whether it is in what the client sends or in what it reads.',
    ctl: [['seg', 'd', [['in', 'in what it sends'], ['out', 'in what it reads']], 'in'], ['seg', 'c', Object.entries(BR).map(([k, x]) => [k, x[0]]), 'addreq']],
    view: (s, v) => cols(head('The old client') + list([[v.d === 'in' ? 'sends the old form' : 'expects the old form', s.o || '', s.oc]]), head('The new server') + list([[BR[v.c][0], s.n || '', s.nc]])) + (s.r ? out(s.r, s.cls) : ''),
    steps(v) {
      const [name, x] = BR[v.c], [ok, why] = x[v.d], fr = [{}]; let s = {};
      const add = (m, o) => { s = { ...s, ...o }; fr.push({ ...s, m }); };
      add(`The change is deployed: ${name}, ${v.d === 'in' ? 'in the body of a request' : 'in the answer'}. The old app in the pocket of the customer knows nothing about it.`, { nc: 'on' });
      add(v.d === 'in' ? 'The old app sends a request as it always did. The new schema looks at it.' : 'The new server answers in the new form. The old app reads it as it always did.', { oc: 'on' });
      add(why, { oc: ok ? 'ok' : 'bad', o: ok ? 'works as before' : 'broken', r: ok ? 'safe, one version is enough' : 'breaks old clients', cls: ok ? 'yes' : 'no' });
      add(ok ? 'You can deploy it today without asking anybody.' : 'Add the new form beside the old one, wait until nobody uses the old one, and then remove it. If that is impossible, open a second version.');
      return fr;
    } });
})();
