/* ===== Interactive animations for the later Node backend chapters (NestJS from the pipeline on) =====
   Load it after assets/nodeviz.js, it uses the helper nd() and the small picture parts from there (VIZ.nd).
   nest-pipeline:         ndpipe (one request through all stations), ndlevel (global, controller, route),
                          ndonion (two interceptors around a handler), ndfilter (which filter gets the error)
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
})();
