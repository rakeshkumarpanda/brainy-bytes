/* ===== Interactive animations for the later Node backend chapters (NestJS from the pipeline on) =====
   Load it after assets/nodeviz.js, it uses the helper nd() and the small picture parts from there (VIZ.nd).
   nest-pipeline:         ndpipe (one request through all stations), ndlevel (global, controller, route),
                          ndonion (two interceptors around a handler), ndfilter (which filter gets the error)
   nest-validate-config:  ndquery (address text turned by a schema), ndenv (which source of settings wins),
                          ndpatch (a change sent through three schemas), ndbreak (is this change to a contract safe)
   nest-data:             ndsave (what save() does, question by question), ndnplus (queries and rows for a list),
                          ndtxrepo (a repository inside and outside of a transaction), ndseek (offset and keyset)
   nest-auth:             ndorder (who and may, in which order), ndgate (who, may, whose), ndrefresh (a refresh token
                          that is used twice), ndguess (limits per address and per account, on several servers)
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
    t: 'Where does OPEN_HOUR come from', s: 'Write the value in each place, or a minus when the name is missing there. The rule is a whole number from 0 to 23 with the default 8, and z.coerce turns the text first.',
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

  /* ---------- ndsave: what save() really does ---------- */
  nd('ndsave', {
    t: 'What save() does behind your back', s: 'Dish 1 is in the table with the price 120. Choose the object that you hand to save() and press Play.',
    ctl: [['seg', 'k', [['new', 'no id'], ['loaded', 'loaded before, new price'], ['same', 'loaded before, same price'], ['plain', '{ id: 9, ... } typed by hand']], 'loaded'], ['num', 'p', 'Price in the object', 50, 300, 130]],
    view: s => cols(head('Your object') + out(s.o || 'not handed over yet'), head('Sent to Postgres') + list((s.q || []).map(([t, c]) => [t, '', c]))) + (s.r ? out(s.r, s.cls) : ''),
    steps(v) {
      const p = v.k === 'same' ? 120 : v.p, fr = [{}], q = [], o = v.k === 'new' ? `{ name: "Vada", price: ${p} }` : v.k === 'plain' ? `{ id: 9, name: "Vada", price: ${p} }` : `Dish { id: 1, price: ${p} }`;
      const add = (m, x) => fr.push({ o, q: q.map(y => [...y]), m, ...x });
      add(v.k === 'new' ? 'You hand over an object without an id. So it must be new.' : 'You hand over an object with an id. TypeORM cannot know if such a row exists, or what it looks like now.');
      if (v.k !== 'new') {
        q.push(['SELECT ... WHERE id = ' + (v.k === 'plain' ? 9 : 1), 'on']); add('So it asks the table first. This question is easy to miss, because you never wrote it.');
        q[0][1] = '';
        if (v.k === 'plain') add('No row comes back. TypeORM decides that you want to insert.');
        else if (p === 120) { add('The row looks exactly like your object. There is nothing to do, and no UPDATE is sent.', { r: '1 query, nothing written', cls: 'yes' }); return fr; }
        else add(`It compares the row with your object, field by field. Only the price is different, 120 and ${p}.`);
      }
      q.push(['START TRANSACTION', 'on']); add('Every save runs in a transaction. For one row this is two extra trips.');
      q[q.length - 1][1] = '';
      q.push([v.k === 'loaded' ? `UPDATE SET price = ${p}` : `INSERT Vada, ${p}`, 'on']); add(v.k === 'loaded' ? 'Only the changed column is written. The new value comes from your object, so a change by somebody else in the meantime is lost.' : v.k === 'plain' ? 'The insert carries your own id. A column that is generated always refuses it, and a plain one accepts it and you have a dish 9 that nobody planned.' : 'The insert returns the id that Postgres has given.');
      if (v.k === 'plain') { q[q.length - 1][1] = 'bad'; q.push(['ROLLBACK', '']); add('A wrong id from an address became an attempt to create something. Read first with findOneBy, and answer 404 when nothing is there.', { r: 'an error, or a dish that nobody wanted', cls: 'no' }); return fr; }
      q[q.length - 1][1] = 'ok'; q.push(['COMMIT', '']); add(`Finished. One call of yours was ${q.length} messages to the database.`, { r: `${q.length} messages for one save()`, cls: 'yes' });
      return fr;
    } });

  /* ---------- ndnplus: queries and rows for a list ---------- */
  nd('ndnplus', {
    t: 'A list of orders with their dishes', s: 'Choose how many orders the page shows, how many items each one has, and how you load them. One trip to the database takes 1 ms in this picture.',
    ctl: [['num', 'n', 'Orders on the page', 1, 100, 50], ['num', 'k', 'Items in each order', 1, 10, 3], ['seg', 'w', [['loop', 'a loop with await'], ['join', 'one join'], ['two', 'two queries with IN']], 'loop']],
    view: s => head('Sent to Postgres') + list(s.q || []) + cols(head('Queries') + out(String(s.c ?? 0), s.cc), head('Rows that travel') + out(String(s.r ?? 0), s.rc), head('Time for the trips') + out((s.c ?? 0) + ' ms', s.cc)),
    steps(v) {
      const n = +v.n, k = +v.k, fr = [{}], q = []; let c = 0, r = 0;
      const add = (m, x) => fr.push({ q: q.map(y => [...y]), c, r, m, ...x });
      if (v.w === 'join') {
        q.push(['orders join items join dishes', `${n} × ${k} rows come back`, 'on']); c = 1; r = n * k; add(`One question asks for everything. Postgres returns one row for each item, so ${n} × ${k} = ${r} rows.`);
        add(`Each order stands in ${k} of these rows, with its whole text each time. TypeORM puts them together again into ${n} objects.`);
        add(k >= 5 ? 'One trip, but wide and long. With a second list for each order, for example payments, the numbers would be multiplied again.' : 'One trip, and the repeated text is small. This is a good choice here.', { cc: 'yes', rc: k >= 5 ? 'no' : 'yes' }); return fr;
      }
      q.push(['select from orders', `${n} rows`, 'on']); c = 1; r = n; add(`The first question gets the ${n} orders.`); q[0][2] = '';
      if (v.w === 'two') {
        q.push([`select from items where order_id in (${n} ids)`, `${n * k} rows`, 'on']); c = 2; r += n * k; add(`The second question asks for the items of all ${n} orders at once and brings ${n * k} rows.`);
        add('The program sorts the items to their orders with a Map. That happens in memory and takes no trip.');
        add('The number of queries does not depend on the number of orders, and nothing is sent twice.', { cc: 'yes', rc: 'yes' }); return fr;
      }
      for (let i = 1; i <= Math.min(n, 3); i++) { q.push([`select from items where order_id = ${i}`, `${k} rows`, 'on']); c++; r += k; add(`Order ${i} asks for its own items. The loop waits for the answer before it goes on.`); q[q.length - 1][2] = ''; }
      if (n > 3) { q.push([`and ${n - 3} more of the same`, `${(n - 3) * k} rows`, 'bad']); c = n + 1; r = n + n * k; add(`The other ${n - 3} orders do the same, one after another.`); }
      add(`${n} orders took ${n} + 1 = ${c} queries. On your laptop with 3 orders nobody notices. The number grows with the data and not with the code.`, { cc: n > 5 ? 'no' : '' });
      return fr;
    } });

  /* ---------- ndtxrepo: the repository inside and outside of a transaction ---------- */
  nd('ndtxrepo', {
    t: 'Two connections, one mistake', s: 'There are 5 portions left. Choose how many are ordered and which repository writes the order.',
    ctl: [['num', 'c', 'Portions ordered', 1, 9, 9], ['seg', 'w', [['this', 'this.orders.save'], ['tx', 'tx.getRepository(Order).save']], 'this'], ['num', 'pool', 'Connections in the pool', 1, 5, 5]],
    view: s => cols(head('Connection A, the transaction') + list(s.a || []), head('Connection B') + list(s.b || []), head('What the table holds in the end') + list([['orders', s.o || '0', s.oc], ['portions', s.p || '5', s.pc]])) + (s.r ? out(s.r, s.cls) : ''),
    steps(v) {
      const n = +v.c, own = v.w === 'tx', a = [], b = [], fr = [{}]; let e = {};
      const add = (m, x) => { e = { ...e, ...x }; fr.push({ a: a.map(y => [...y]), b: b.map(y => [...y]), m, ...e }); };
      a.push(['BEGIN', '', 'on']); add('db.transaction takes one connection from the pool and begins a transaction on it.');
      if (own) { a.push(['insert the order', 'not visible for others yet', 'on']); add('The order is written on the same connection. It belongs to the transaction.'); }
      else if (+v.pool === 1) {
        b.push(['no connection free', 'waits', 'bad']); add('this.orders wants a connection of its own, but the pool has only one, and the transaction holds it.');
        add('The transaction waits for the order, and the order waits for the transaction. Nothing moves until a time limit ends it. With a pool of 5, the same happens when 5 requests come at once.', { r: 'stuck', cls: 'no' }); return fr;
      } else { b.push(['insert the order', 'final at once', 'bad']); add('this.orders takes another connection from the pool. There it is a single statement, so it is final at once.', { o: '1', oc: 'on' }); }
      a.push([`take ${n} portions`, n > 5 ? 'refused, the rest would be below 0' : `5 − ${n} = ${5 - n}`, n > 5 ? 'bad' : 'on']); add(n > 5 ? `Now the stock. 5 − ${n} is below zero, and the rule of the table refuses it.` : `Now the stock. 5 − ${n} = ${5 - n} is allowed.`);
      if (n <= 5) { a.push(['COMMIT', '', 'ok']); add(own ? 'Both changes become visible at the same moment.' : 'Everything went well, so nobody notices that there were two connections. This is why the mistake survives the tests.', { o: '1', p: String(5 - n), oc: 'ok', pc: 'ok', r: own ? 'one order, and the stock fits' : 'right, but only by luck', cls: own ? 'yes' : '' }); return fr; }
      a.push(['ROLLBACK', own ? 'the order is undone too' : 'undoes only connection A', 'ok']);
      add(own ? 'ROLLBACK undoes everything on this connection. The table looks as if nothing had happened.' : 'ROLLBACK undoes what happened on connection A. The order was written on B, and it stays.', { o: own ? '0' : '1', oc: own ? 'ok' : 'bad', p: '5', pc: 'ok', r: own ? 'no order, no change' : 'an order for food that does not exist', cls: own ? 'yes' : 'no' });
      return fr;
    } });

  /* ---------- ndseek: offset and keyset ---------- */
  nd('ndseek', {
    t: 'How do you get to page 5', s: 'Each page has 4 orders, the newest first. Choose the page and the way. You can also let a new order arrive while somebody reads.',
    ctl: [['num', 'p', 'Page', 1, 6, 5], ['seg', 'w', [['off', 'by page number'], ['key', 'after the last row']], 'off'], ['seg', 'x', [['0', 'nothing new'], ['1', 'one new order arrives']], '0']],
    view: (s, v) => head('The index, newest first') + pipe((s.i || Array.from({ length: 24 }, (_, i) => 24 - i)).map(n => [String(n), (s.c || {})[n] || ''])) + cols(head('Rows that Postgres walks over') + out(String(s.r ?? 0), s.rc), head('What the reader gets') + out(s.g || 'nothing yet', s.gc)),
    steps(v) {
      const p = +v.p, base = Array.from({ length: 24 }, (_, i) => 24 - i), late = v.x === '1', i = late ? [25, ...base] : base, c = {}, fr = [{}], prev = base.slice((p - 2) * 4, (p - 1) * 4);
      const add = (m, x) => fr.push({ i: fr.length > 1 || !late ? i : base, c: { ...c }, m, ...x });
      if (p > 1) { prev.forEach(n => { c[n] = 'on'; }); add(`The reader has page ${p - 1} on the screen, the orders ${prev[0]} to ${prev.at(-1)}.`); } else add('The reader opens the list for the first time.');
      if (late) add('Now order 25 arrives. It stands at the front, and everything moves back by one place.');
      const start = v.w === 'off' ? (p - 1) * 4 : p > 1 ? i.indexOf(prev.at(-1)) + 1 : 0, got = i.slice(start, start + 4), skip = v.w === 'off' ? start : 0;
      if (v.w === 'off') { for (let k = 0; k < start; k++) c[i[k]] = 'dim'; add(start ? `OFFSET ${start} means read ${start} rows and throw them away. An index does not help, because nobody knows where place ${start} is without counting.` : 'OFFSET 0 throws nothing away. The first page is fast in both ways.', { r: skip }); }
      else { if (p > 1) add(`The reader sends the last row that it has seen, ${prev.at(-1)}. The index jumps to this place at once, as you find a word in a dictionary.`, { r: 0 }); else add('Without a last row, the reading begins at the front.', { r: 0 }); }
      got.forEach(n => { c[n] = 'ok'; });
      const dup = got.filter(n => prev.includes(n) && p > 1);
      dup.forEach(n => { c[n] = 'bad'; });
      add(`Then 4 rows are read, ${got.join(', ')}.${dup.length ? ` Order ${dup[0]} was on the last page already, and the reader sees it twice.` : ''}`, { r: skip + 4, rc: skip > 8 ? 'no' : 'yes', g: got.join(', '), gc: dup.length ? 'no' : 'yes' });
      add(v.w === 'off' ? `For 4 orders, ${skip + 4} were read. On page 5,000 it is 5,000 times as much as on page 1.` : 'The cost is the same for each page. The price is that you can only go to the next page and not jump to page 17.', { r: skip + 4, rc: skip > 8 ? 'no' : 'yes', g: got.join(', '), gc: dup.length ? 'no' : 'yes' });
      return fr;
    } });

  /* ---------- ndorder: two guards, two orders ---------- */
  const AMAY = { customer: [], kitchen: ['orders:cook'], admin: ['menu:write', 'orders:cook'] };
  nd('ndorder', {
    t: 'Two guards ask about one person', s: 'The route removes a dish and needs the right menu:write. Choose who calls, and which guard was registered first.',
    ctl: [['seg', 'w', [['none', 'nobody'], ['customer', 'Ravi, customer'], ['kitchen', 'Meena, kitchen'], ['admin', 'Asha, admin']], 'admin'], ['seg', 'o', [['auth', 'AuthGuard first'], ['perm', 'PermissionGuard first']], 'perm']],
    view: (s, v) => { const L = v.o === 'auth' ? ['AuthGuard', 'PermissionGuard'] : ['PermissionGuard', 'AuthGuard']; return list([[L[0], s.a || '', s.ac], [L[1], s.b || '', s.bc], ['remove()', s.h || '', s.hc]]) + cols(head('req.user') + out(s.u || 'undefined'), head('The client') + out(s.r || 'waiting', s.cls)); },
    steps(v) {
      const fr = [{}]; let s = {}; const add = (m, o) => { s = { ...s, ...o }; fr.push({ ...s, m }); };
      const auth = k => {
        if (v.w === 'none') { add('AuthGuard finds no token in the request. Nobody is logged in.', { [k]: 'no token', [k + 'c']: 'bad' }); add('The answer is 401. Logging in may help.', { r: '401 Please log in', cls: 'no' }); return false; }
        add('AuthGuard checks the signature of the token and writes down who it is.', { [k]: 'the token is real', [k + 'c']: 'ok', u: `{ role: "${v.w}" }` }); return true;
      };
      const perm = k => {
        if (!s.u) { add('PermissionGuard wants to know the role and reads req.user. Nobody has written anything there yet.', { [k]: 'finds no role', [k + 'c']: 'bad' }); add(v.w === 'admin' ? 'So it says no to Asha, who has every right. The check of the token never ran.' : 'So it says no. The answer is 403, even for a stranger who should read 401.', { r: '403 This needs the right menu:write', cls: 'no' }); return false; }
        const ok = AMAY[v.w].includes('menu:write');
        add(`PermissionGuard looks into the table of rights. The role ${v.w} ${ok ? 'has' : 'does not have'} menu:write.`, { [k]: ok ? 'has the right' : 'lacks the right', [k + 'c']: ok ? 'ok' : 'bad' });
        if (!ok) { add('The answer is 403. The person is known, and logging in again changes nothing.', { r: '403 This needs the right menu:write', cls: 'no' }); return false; }
        return true;
      };
      const go = v.o === 'auth' ? auth('a') && perm('b') : perm('a') && auth('b');
      if (go) add('Both have said yes. The method runs.', { h: 'runs', hc: 'ok', r: '200', cls: 'yes' });
      return fr;
    } });

  /* ---------- ndgate: who, may, whose ---------- */
  nd('ndgate', {
    t: 'Three questions about one order', s: 'Order 1 belongs to Ravi, order 2 to Asha. Write a number, choose the token and the way in which the repository asks.',
    ctl: [['num', 'id', 'Order', 1, 4, 2], ['seg', 't', [['none', 'no token'], ['old', 'expired token'], ['good', 'Ravi, valid token']], 'good'], ['seg', 'q', [['any', 'where id = $1'], ['own', 'where id = $1 and customer_id = $2']], 'any']],
    view: s => list([['who are you', s.a || '', s.ac], ['may you do this', s.b || '', s.bc], ['is it yours', s.c || '', s.cc]]) + head('Sent to Postgres') + out(s.sql || 'nothing yet') + head('Ravi reads') + out(s.r || 'waiting', s.cls),
    steps(v) {
      const fr = [{}]; let s = {}; const add = (m, o) => { s = { ...s, ...o }; fr.push({ ...s, m }); };
      if (v.t !== 'good') { add(v.t === 'none' ? 'The guard finds no token.' : 'The signature is right, but the time of the token is over.', { a: v.t === 'none' ? 'nobody knows' : 'too old', ac: 'bad' }); add('The answer is 401. The database was not asked.', { r: '401', cls: 'no' }); return fr; }
      add('The guard checks the token and finds customer 7. That is Ravi.', { a: 'customer 7', ac: 'ok' });
      add('Reading orders needs no special right. Being logged in is enough.', { b: 'yes, every customer may', bc: 'ok' });
      const own = { 1: 7, 2: 8 }[v.id], dish = { 1: 'Idli', 2: 'Vada' }[v.id];
      if (v.q === 'own') {
        add('The query contains both numbers. The 7 comes from the token and not from the address.', { sql: `where id = ${v.id} and customer_id = 7`, cc: 'on' });
        if (own === 7) { add('One row fits. It is his.', { c: 'yes', cc: 'ok', r: `200 { id: ${v.id}, dish: "${dish}" }`, cls: 'yes' }); return fr; }
        add(own ? `Order ${v.id} exists, but no row fits both conditions. The foreign row never reached the code.` : `There is no order ${v.id}, so no row fits.`, { c: 'no row', cc: own ? 'ok' : 'dim' });
        add('He reads 404. For a foreign order and for a missing one, the text is the same.', { r: `404 Order ${v.id} not found`, cls: 'no' }); return fr;
      }
      add('The query asks only for the number in the address. The question whose order it is was never asked.', { sql: `where id = ${v.id}`, c: 'nobody asks', cc: 'bad' });
      if (!own) { add('There is no such order. He reads 404.', { r: `404 Order ${v.id} not found`, cls: 'no' }); return fr; }
      add(own === 7 ? 'It happens to be his own order. A test with only one user is green.' : 'He reads an order of Asha. The token was valid, the status is 200, and no alarm rings.', { r: `200 { id: ${v.id}, customer_id: ${own}, dish: "${dish}" }`, cls: own === 7 ? 'yes' : 'no' });
      return fr;
    } });

  /* ---------- ndrefresh: a refresh token is used twice ---------- */
  nd('ndrefresh', {
    t: 'A ticket for one use', s: 'Ravi has token 1. Somebody else has got a copy of it. Choose who comes first, and what the server does with tokens.',
    ctl: [['seg', 'f', [['ravi', 'Ravi comes first'], ['thief', 'the thief comes first'], ['none', 'nobody has a copy']], 'thief'], ['seg', 's', [['same', 'one token for 30 days'], ['rot', 'a new token each time']], 'rot']],
    view: s => cols(head('Row in the table') + out(s.row || 'valid: 1'), head('Session') + out(s.st || 'open', s.sc)) + list([['Ravi has', s.a || 'token 1', s.ac], ['the thief has', s.b || (s.nob ? 'nothing' : 'a copy of token 1'), s.bc]]),
    steps(v) {
      const nob = v.f === 'none', fr = [{ nob }]; let s = { nob }; const add = (m, o) => { s = { ...s, ac: '', bc: '', ...o }; fr.push({ ...s, m }); };
      if (v.s === 'same') {
        add('Ravi comes with token 1 and gets a new access token. The refresh token stays the same.', { ac: 'ok' });
        if (nob) { add('This works for 30 days. It is simple, and nothing goes wrong as long as nobody copies the token.', { ac: 'ok' }); return fr; }
        add('The thief comes with the same token. For the server, both look alike.', { bc: 'bad' });
        add('Both come back again and again for 30 days. Nobody notices, because nothing unusual happens.', { ac: 'ok', bc: 'bad', st: 'open, for two people', sc: 'no' }); return fr;
      }
      const one = v.f === 'thief' ? 'b' : 'a', two = one === 'a' ? 'b' : 'a', N = { a: 'Ravi', b: 'The thief' };
      add(`${N[one]} comes with token 1. It is valid. The server makes token 2 and remembers that 1 has been used.`, { [one]: 'token 2', [one + 'c']: one === 'a' ? 'ok' : 'bad', row: 'valid: 2\nused: 1' });
      if (nob) { add('Next time he comes with token 2 and gets token 3. Each token works once.', { a: 'token 3', ac: 'ok', row: 'valid: 3\nused: 2' }); return fr; }
      add(`${N[two]} comes with token 1 as well. The server knows that this one has been used before.`, { [two + 'c']: two === 'a' ? 'on' : 'bad', row: 'valid: 2\nused: 1, and it came back' });
      add('Two people hold the same token. The server cannot tell which of them is Ravi, so it closes the whole session.', { row: 'deleted', st: 'closed', sc: 'no' });
      add('Token 2 is worthless now, too. Ravi has to type his password once more. The thief cannot, and he is out.', { a: 'must log in again', b: 'nothing that works', bc: 'dim', st: 'closed', sc: 'no' });
      return fr;
    } });

  /* ---------- ndguess: limits per address, per account ---------- */
  nd('ndguess', {
    t: 'How many guesses get through', s: 'Somebody guesses passwords, 60 times in one minute. The limits are 10 for each address and 5 for each account. Choose how the attack is spread and where the counts are kept.',
    ctl: [['seg', 'a', [['one', 'one address, one account'], ['ips', 'many addresses, one account'], ['acc', 'one address, many accounts'], ['both', 'many addresses, many accounts']], 'ips'], ['num', 'n', 'Servers', 1, 4, 2], ['seg', 'w', [['mem', 'each server counts alone'], ['redis', 'one count in Redis']], 'mem'], ['seg', 'l', [['ip', 'only per address'], ['two', 'per address and per account']], 'ip']],
    view: s => list([['limit per address', s.a || '', s.ac], ['limit per account', s.b || '', s.bc], ['servers', s.c || '', s.cc]]) + head('Guesses that reach the password check') + out(s.r || 'of 60, not counted yet', s.cls),
    steps(v) {
      const fr = [{}]; let s = {}; const add = (m, o) => { s = { ...s, ...o }; fr.push({ ...s, m }); };
      const manyIp = v.a === 'ips' || v.a === 'both', manyAcc = v.a === 'acc' || v.a === 'both', f = v.w === 'mem' ? v.n : 1;
      let cap = 60;
      if (manyIp) add('Every guess comes from another address. Each address has a fresh share, so this limit never closes.', { a: 'never reached', ac: 'bad' });
      else { cap = 10; add('All guesses come from one address. After 10 it is closed for the rest of the minute.', { a: 'closes after 10', ac: 'ok' }); }
      if (v.l === 'ip') add('There is no count for an account.', { b: 'not there', bc: 'dim' });
      else if (manyAcc) add('Every guess tries another account, one common password for all of them. Each account sees a single try.', { b: 'never reached', bc: 'bad' });
      else { cap = Math.min(cap, 5); add('All guesses are for one account. After 5 it is closed, no matter where they come from.', { b: 'closes after 5', bc: 'ok' }); }
      const total = Math.min(60, cap * f);
      add(f > 1 ? `Each of the ${f} servers keeps its own count, so ${cap === 60 ? 'nothing gets stricter' : `the limit of ${cap} is really ${cap} × ${f} = ${cap * f}`}.` : v.n > 1 ? `All ${v.n} servers ask the same counter. The limit means what it says.` : 'There is only one server, so its memory is enough.', { c: f > 1 ? 'count alone' : 'count together', cc: f > 1 ? 'bad' : 'ok' });
      add(total === 60 ? 'All 60 guesses get through. Here you need other means, such as a second factor and a check against lists of leaked passwords.' : `${total} guesses are checked, and ${60 - total} get 429 without a look at the password.`, { r: `${total} of 60`, cls: total > 10 ? 'no' : 'yes' });
      return fr;
    } });
})();
