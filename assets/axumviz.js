/* ===== Axum in production animations (tools/rust-build/axum-topics/), on the shared frame CW.trace (assets/clearwhy.js).
   Every widget carries its own question (ask), rule, takeaway (take), notepad lines (calc) and Rust code, so
   assets/why/rust.js needs no entry for them. All names start with axv.
     AXV.t(z, text, x, y, o)               one line of text, middle aligned on y. o.a align, o.s size, o.b bold, o.c colour, o.w fits into w
     AXV.cell(z, x, y, w, h, text, col, o) a coloured box with a centred label. col is a key of z.col (red, green, cv, orange) or ''.
                                           o.on strong border, o.dash, o.mono, o.s, o.sub second line
     AXV.pl(n, word)                       '1 query', '3 queries' (give the plural as third argument when it is not +s)
   Keep W at 400 (assets/rust.css lets these canvases shrink): then the whole picture fits a phone of 390 px. ===== */
const AXV = (() => {
  const { D } = MLZ;
  function tint(z, col, a) {
    const hex = s => { const m = /^#?([\da-f]{2})([\da-f]{2})([\da-f]{2})$/i.exec(String(s).trim()); return m ? [1, 2, 3].map(i => parseInt(m[i], 16)) : null; };
    const rgb = s => { const m = /rgba?\(([^)]+)\)/.exec(String(s)); return m ? m[1].split(',').slice(0, 3).map(Number) : hex(s); };
    const A = rgb(col) || [14, 116, 144], B = rgb(z.col.surf) || [255, 255, 255];
    return `rgb(${A.map((v, i) => Math.round(v * a + B[i] * (1 - a))).join(',')})`;
  }
  const t = (z, s, x, y, o = {}) => D.text(z.g, String(s), x, y, { a: o.a, bl: 'middle', s: o.w ? MLZ.fit(z.g, String(s), o.w, o.s || 13, { b: o.b, mono: o.mono }) : (o.s || 13), b: o.b, mono: o.mono, c: o.c ? z.col[o.c] || o.c : z.col.ink });
  function cell(z, x, y, w, h, s, col, o = {}) {
    const c = z.col, k = col ? c[col] : null;
    MLZ.rr(z.g, x, y, w, h, 8, { fill: k ? tint(z, k, o.on ? 0.34 : 0.18) : c.surf, stroke: k ? k : c.line, w: o.on ? 2.6 : 1.2, dash: o.dash });
    if (o.sub) { t(z, s, x + w / 2, y + h / 2 - 8, { a: 'center', b: true, w: w - 8, mono: o.mono, s: o.s }); t(z, o.sub, x + w / 2, y + h / 2 + 10, { a: 'center', w: w - 8, s: 11.5, c: 'ink2' }); }
    else if (s !== '' && s !== undefined) t(z, s, x + w / 2, y + h / 2 + 1, { a: 'center', b: true, w: w - 8, mono: o.mono, s: o.s });
  }
  const arrow = (z, x1, y1, x2, y2, col) => D.arrow(z.g, x1, y1, x2, y2, z.col[col || 'ink2'] || col, 2);
  const line = (z, x1, y1, x2, y2, col, w) => D.line(z.g, x1, y1, x2, y2, z.col[col || 'line'] || col, w || 2);
  const pl = (n, w, m) => `${n} ${n === 1 ? w : m || w + 's'}`;
  const last = f => f[f.length - 1];
  const yes = v => v === true || v === 'true';
  return { t, cell, pl, last, arrow, line, yes, tint, esc: CVZ.esc };
})();

/* ================================================================ A.1 the service */
(() => {
  const { t, cell, last, arrow, line, pl, yes, esc } = AXV;

  CW.trace('axvextract', {
    title: 'Four extractors read one request',
    sub: 'The handler asks for a path number, a query, the headers and a JSON body, in this order. Change the request until one of them says no.',
    ask: 'At the library desk they check your card, then the book, then the form. What do they do with the form when the card is already wrong?',
    rule: 'IN THE ORDER OF THE ARGUMENTS, AND THE FIRST NO ENDS IT',
    take: f => last(f).code === 200 ? 'All four said yes, so the handler starts with four finished values.' : `The answer ${last(f).code} was written by axum. Not one line of the handler ran.`,
    W: 400, H: 290,
    params: [
      { k: 'id', label: 'Book in the path', type: 'text', v: '2' },
      { k: 'q', label: 'Query after ?', type: 'text', v: 'remind=true' },
      { k: 'ct', label: 'Content type', type: 'select', v: 'json', opts: [['json', 'application/json'], ['form', 'form (curl -d)'], ['none', 'none']] },
      { k: 'body', label: 'Body', type: 'text', v: '{"member":"asha","days":14}' }
    ],
    tips: [{ t: 'A good request passes all four.', set: { id: '2', q: 'remind=true', ct: 'json', body: '{"member":"asha","days":14}' }, play: true }, { t: 'A word in the path: 400, and the body is never read.', set: { id: 'two', ct: 'json' }, play: true }, { t: 'No days in the body: 422.', set: { id: '2', ct: 'json', body: '{"member":"asha"}' }, play: true }, { t: 'curl -d without a content type for JSON: 415.', set: { id: '2', ct: 'form', body: '{"member":"asha","days":14}' }, play: true }],
    code: { rust: 'async fn lend(\n@0   Path(book): Path<u32>,\n@1   Query(p): Query<Remind>,\n@2   headers: HeaderMap,\n@3   Json(loan): Json<NewLoan>,\n@run ) -> Json<Value> { ... }' },
    frames(p) {
      const ok = [], fr = [], S = o => fr.push({ ok: ok.slice(), at: -1, ...o });
      S({ say: 'A POST request arrives and the router has found the handler. Now axum fills the arguments from the first to the last.', calc: 'arguments: 4' });
      const no = (at, code, say, calc) => { S({ at, code, bad: true, line: String(at), say, calc }); return fr; };
      const id = String(p.id).trim();
      if (!/^\d{1,10}$/.test(id) || +id > 4294967295) return no(0, 400, `Path wants a number and finds ${esc(id) || 'nothing'}. It answers 400 Bad Request.`, 'Path: 400 ✗');
      ok.push(id); S({ at: 0, line: '0', say: `Path takes the piece of the address where {id} stands and turns it into the number ${+id}.`, calc: `book = ${+id} ✓` });
      const m = /(?:^|&)remind=([^&]*)/.exec(String(p.q));
      if (m && !/^(true|false)$/.test(m[1])) return no(1, 400, `Query wants true or false for remind and finds "${esc(m[1])}". It answers 400 Bad Request.`, 'Query: 400 ✗');
      ok.push(m ? m[1] : 'None'); S({ at: 1, line: '1', say: m ? `Query reads the text after the question mark. remind is ${m[1]}.` : 'Query finds no remind. The field is an Option, so that is fine and it becomes None.', calc: `remind = ${m ? m[1] : 'None'} ✓` });
      ok.push('all'); S({ at: 2, line: '2', say: 'HeaderMap copies all headers. It only looks at the head of the request and it cannot fail.', calc: 'headers ✓' });
      if (p.ct !== 'json') return no(3, 415, 'Json looks at the content type before it reads the body. It is not application/json, so it answers 415 Unsupported Media Type.', 'Json: 415 ✗');
      let o; try { o = JSON.parse(String(p.body)); } catch (e) { return no(3, 400, 'Json reads the whole body, but this is not JSON. It answers 400 Bad Request.', 'Json: 400 ✗'); }
      if (!o || typeof o.member !== 'string' || !Number.isInteger(o.days) || o.days < 0) return no(3, 422, 'The body is proper JSON, but it does not fit the struct NewLoan. Json answers 422 Unprocessable Entity.', 'Json: 422 ✗');
      ok.push(`${o.member}, ${o.days} days`); S({ at: 3, line: '3', say: 'Json takes the body off the network, and serde fills the struct NewLoan from it. The body is now used up.', calc: `loan = ${esc(o.member)}, ${o.days} ✓` });
      S({ at: 4, code: 200, line: 'run', say: 'All arguments are ready, so the handler runs at last.', calc: 'handler runs' });
      return fr;
    },
    paint(z, f) {
      ['Path<u32>', 'Query<Remind>', 'HeaderMap', 'Json<NewLoan>'].forEach((n, i) => {
        const y = 10 + i * 52, bad = f.bad && f.at === i, done = i < f.ok.length;
        cell(z, 8, y, 170, 42, n, bad ? 'red' : done ? 'green' : '', { on: f.at === i, mono: true, sub: ['the path', 'after the ?', 'the head', 'the body'][i] });
        if (done || bad) { arrow(z, 180, y + 21, 212, y + 21, bad ? 'red' : 'green'); cell(z, 216, y, 176, 42, bad ? 'status ' + f.code : f.ok[i], bad ? 'red' : 'green', { mono: true }); }
      });
      cell(z, 8, 226, 384, 50, 'the handler', f.at === 4 ? 'green' : f.bad ? 'red' : '', { on: f.at === 4, dash: f.at === 4 ? undefined : [4, 3], sub: f.at === 4 ? 'runs with four values' : f.bad ? 'never starts' : 'waits' });
    }
  });

  CW.trace('axvstate', {
    title: 'What a clone of the state really copies',
    sub: 'axum clones the state for every request. Choose what the state holds, and how many people borrow a book.',
    ask: 'Ten people get a key to the same cupboard, or ten people get a cupboard of their own. In which case is the last book really gone?',
    rule: 'CLONING AN Arc COPIES THE KEY, NOT THE CUPBOARD',
    take: f => last(f).left === last(f).want ? 'All clones pointed to one map, so every change was seen by everyone.' : 'Each request changed its own copy and threw it away. The code ran without an error and the shelf never changed.',
    W: 400, H: 290,
    params: [
      { k: 'how', label: 'The state holds', type: 'select', v: 'arc', opts: [['arc', 'Arc<RwLock<HashMap>>'], ['own', 'HashMap (no Arc)']] },
      { k: 'copies', label: 'Copies on the shelf', type: 'range', v: 3, min: 1, max: 5 },
      { k: 'n', label: 'Requests to borrow', type: 'range', v: 3, min: 1, max: 6 }
    ],
    tips: [{ t: 'With Arc: three requests take three copies.', set: { how: 'arc', copies: 3, n: 3 }, play: true }, { t: 'Without Arc: nothing ever changes.', set: { how: 'own', copies: 3, n: 3 }, play: true }, { t: 'More requests than copies.', set: { how: 'arc', copies: 2, n: 5 }, play: true }],
    code: { rust: '@clone let s = state.clone();\n@lock let mut shelf = s.shelf.write().unwrap();\n@take *copies -= 1;\n@drop // s and the lock end here' },
    frames(p) {
      const arc = p.how === 'arc', c0 = +p.copies, n = +p.n, fr = []; let c = c0, lent = 0;
      const S = o => fr.push({ arc, c, c0, n, r: 0, mine: null, res: [], ...o }), res = [];
      S({ say: arc ? `One map lies in memory with ${pl(c0, 'copy', 'copies')}. The state holds only an Arc, a counted pointer to it.` : `The state holds the map itself with ${pl(c0, 'copy', 'copies')}.`, calc: `copies = ${c0}` });
      for (let i = 1; i <= n; i++) {
        S({ r: i, mine: arc ? null : c0, line: 'clone', res: res.slice(), say: arc ? `Request ${i} gets a clone of the state. That is one more pointer to the same map.` : `Request ${i} gets a clone of the state. The whole map is copied, so it now has a map of its own.`, calc: arc ? `request ${i}: pointer` : `request ${i}: own copy of ${c0}` });
        if (arc) { if (c > 0) { c--; lent++; res.push(201); } else res.push(409); } else { lent++; res.push(201); }
        const r = res[i - 1];
        S({ r: i, mine: arc ? null : c0 - 1, line: r === 201 ? ['lock', 'take'] : 'lock', res: res.slice(), say: r === 201 ? (arc ? `It locks the map and takes one copy. The shelf now shows ${c} for everybody.` : `It takes one copy from its own map and answers 201. Then the request ends and its map is thrown away.`) : 'It locks the map and finds 0 copies. The answer is 409.', calc: r === 201 ? (arc ? `${c + 1} − 1 = ${c}` : `own map: ${c0} − 1 = ${c0 - 1}`) : '0 left → 409' });
      }
      S({ res: res.slice(), left: c, want: Math.max(0, c0 - n), end: true, line: 'drop', say: `${pl(lent, 'book')} went out, and the shelf shows ${c}.`, calc: `${c0} − ${lent} = ${c0 - lent}${c === c0 - lent ? ' ✓' : `, but the shelf says ${c} ✗`}` });
      return fr;
    },
    paint(z, f) {
      cell(z, 110, 10, 180, 58, 'the shelf', f.end ? (f.left === f.want ? 'green' : 'red') : 'cv', { on: true, sub: f.c + ' in the shared state' });
      if (f.r) {
        if (f.arc) { cell(z, 110, 118, 180, 54, 'request ' + f.r, 'orange', { on: true, sub: 'holds a pointer' }); arrow(z, 200, 116, 200, 72, 'orange'); }
        else { cell(z, 20, 118, 150, 54, 'request ' + f.r, 'orange', { on: true, sub: 'holds a map' }); arrow(z, 172, 145, 222, 145, 'orange'); cell(z, 226, 118, 154, 54, 'its own map', 'orange', { sub: f.mine + ' copies', dash: [4, 3] }); }
      }
      t(z, 'the answers', 8, 206, { b: true, c: 'ink2' });
      for (let i = 0; i < f.n; i++) cell(z, 8 + i * 64, 220, 58, 44, f.res[i] || '', f.res[i] ? (f.res[i] === 201 ? 'green' : 'orange') : '', { mono: true, dash: f.res[i] ? undefined : [4, 3] });
    }
  });

  const ERR = {
    ok: ['all goes well', 'Ok(book)', 201, 'asha has Dune', ''],
    nf: ['the book does not exist', 'NotFound', 404, 'no such book', ''],
    nc: ['all copies are lent', 'NoCopies', 409, 'all copies of Dune are lent', ''],
    db: ['our own file is broken', 'Internal', 500, 'something went wrong on our side', 'counter file is broken']
  };
  CW.trace('axverr', {
    title: 'Where an error goes: ? or unwrap',
    sub: 'Choose what happens in the handler, and whether the code uses the question mark or unwrap.',
    ask: 'Something breaks in the kitchen. Does the guest get a polite answer, or does the waiter just vanish?',
    rule: '? HANDS THE ERROR ON, unwrap ENDS THE TASK',
    take: f => last(f).dead ? 'A panic gives the client no answer at all. Keep unwrap out of handlers, and put a catch panic layer around them as a safety net.' : last(f).code === 500 ? 'The client reads one harmless sentence. The details stand only in the log.' : 'One type, one place that turns it into a status, and every answer has the same shape.',
    W: 400, H: 290,
    params: [
      { k: 'e', label: 'In the handler', type: 'select', v: 'nc', opts: Object.keys(ERR).map(k => [k, ERR[k][0]]) },
      { k: 'u', label: 'The code uses', type: 'select', v: 'q', opts: [['q', 'the question mark'], ['u', 'unwrap()']] }
    ],
    tips: [{ t: 'All copies are lent: 409 with a clear text.', set: { e: 'nc', u: 'q' }, play: true }, { t: 'Our own fault: 500, details only in the log.', set: { e: 'db', u: 'q' }, play: true }, { t: 'The same fault with unwrap: no answer at all.', set: { e: 'db', u: 'u' }, play: true }],
    code: { rust: '@call let x = find(id)\n@q   .map_err(AppError::from)?;\n@u   .unwrap();   // the other way\n@into impl IntoResponse for AppError {\n@into   // variant -> status + JSON\n@log   // Internal: tracing::error!\n@into }' },
    frames(p) {
      const [, v, code, msg, log] = ERR[p.e], fr = [], S = o => fr.push({ v, stage: 0, ...o });
      S({ line: 'call', say: 'The handler calls a function that may fail. It returns a Result, which is either Ok or Err.', calc: 'Result<_, _>' });
      if (p.e === 'ok') { S({ stage: 1, code, msg, line: p.u === 'q' ? 'q' : 'u', say: 'It returns Ok, so both ways do the same. They unpack the value and the handler goes on.', calc: 'Ok → 201' }); return fr; }
      S({ line: 'call', say: `This time it returns Err. The reason is ${v}.`, calc: `Err(${v})` });
      if (p.u === 'u') {
        S({ stage: 1, dead: true, line: 'u', log: 'panicked at main.rs', say: 'unwrap finds an Err and panics. The task of this connection ends at this line.', calc: 'panic ✗' });
        S({ stage: 3, dead: true, code: '–', msg: 'Empty reply from server', log: 'panicked at main.rs', say: 'Nobody writes a response. The connection closes and the client only learns that something went wrong.', calc: 'no status at all' });
        return fr;
      }
      S({ stage: 1, line: 'q', say: 'The question mark leaves the handler at once and hands the error to axum. No panic happens.', calc: `return Err(${v})` });
      S({ stage: 2, line: log ? ['into', 'log'] : 'into', log, say: log ? 'into_response writes the details into the log and picks a harmless sentence for the client.' : 'into_response looks at the variant and picks the status and the message.', calc: `${v} → ${code}` });
      S({ stage: 3, code, msg, log, line: 'into', say: `The client gets ${code} and a JSON body. A program can read the error code, a person can read the message.`, calc: `status ${code} ✓` });
      return fr;
    },
    paint(z, f) {
      cell(z, 8, 14, 116, 56, 'handler', f.dead ? 'red' : f.stage === 0 ? 'cv' : 'green', { on: f.stage === 0 || f.dead, sub: f.dead ? 'panicked' : f.stage ? 'has returned' : 'working' });
      cell(z, 142, 14, 116, 56, 'AppError', f.stage === 2 ? 'cv' : '', { on: f.stage === 2, sub: 'into_response', dash: f.dead ? [4, 3] : undefined });
      cell(z, 276, 14, 116, 56, 'client', f.code ? (f.dead ? 'red' : f.code < 400 ? 'green' : 'orange') : '', { on: !!f.code, sub: f.code ? (f.dead ? 'no answer' : 'status ' + f.code) : 'waits' });
      if (!f.dead) { arrow(z, 126, 42, 140, 42, f.stage ? 'cv' : 'line'); arrow(z, 260, 42, 274, 42, f.stage === 3 ? 'cv' : 'line'); }
      t(z, 'what the client reads', 8, 98, { b: true, c: 'ink2' }); cell(z, 8, 110, 384, 52, f.msg || '', f.msg ? (f.dead ? 'red' : 'cv') : '', { dash: f.msg ? undefined : [4, 3] });
      t(z, 'what our log says', 8, 190, { b: true, c: 'ink2' }); cell(z, 8, 202, 384, 52, f.log || '', f.log ? 'orange' : '', { mono: true, dash: f.log ? undefined : [4, 3] });
    }
  });

  CW.trace('axvonion', {
    title: 'In through the layers, out in reverse',
    sub: 'Set how long the handler works and where the time limit stands. Watch what the log line can see.',
    ask: 'You put on a shirt, a jumper and a coat. Which one comes off first?',
    rule: 'THE FIRST LAYER IN THE LIST IS THE OUTERMOST',
    take: f => last(f).blind ? 'The trace stood inside the limit, so it was cut off together with the handler and wrote nothing. Keep it outside.' : last(f).code === 504 ? 'The client waited no longer than the limit, and the log knows which request was slow.' : 'The order on the way out is the way in, backwards.',
    W: 400, H: 290,
    params: [
      { k: 'work', label: 'The handler needs, ms', type: 'range', v: 20, min: 0, max: 3000, step: 20 },
      { k: 'lim', label: 'Time limit, ms', type: 'range', v: 1000, min: 100, max: 2000, step: 100 },
      { k: 'ord', label: 'Order of the lines', type: 'select', v: 'good', opts: [['good', 'id, trace, limit'], ['bad', 'id, limit, trace']] }
    ],
    tips: [{ t: 'A quick handler.', set: { work: 20, lim: 1000, ord: 'good' }, play: true }, { t: 'Too slow: the limit answers, and the trace sees it.', set: { work: 3000, lim: 1000, ord: 'good' }, play: true }, { t: 'The trace inside the limit: a slow request leaves no line.', set: { work: 3000, lim: 1000, ord: 'bad' }, play: true }],
    code: { rust: '@in ServiceBuilder::new()\n@id   .layer(request_id)\n@tr   .layer(trace)\n@to   .layer(timeout)\n@h // then the handler' },
    frames(p) {
      const w = +p.work, lim = +p.lim, L = p.ord === 'good' ? ['id', 'tr', 'to'] : ['id', 'to', 'tr'], N = { id: 'request id', tr: 'trace', to: 'time limit' }, fr = []; let log = '';
      const S = o => fr.push({ L, N, at: -1, log, ...o }), IN = { id: 'The request gets a number, unless it brought one.', tr: 'The trace opens a span and looks at the clock.', to: `The limit sets an alarm for ${lim} ms.` };
      S({ line: 'in', dir: 'in', say: 'A request arrives at the outside of the stack.', calc: 'layers: 3' });
      L.forEach((k, i) => S({ at: i, dir: 'in', line: k, say: IN[k], calc: `in: ${N[k]}` }));
      let from = 2, code = 200; const slow = w > lim;
      S({ at: 3, dir: 'in', line: 'h', slow, say: slow ? `The handler is still busy after ${lim} ms. It would need ${w} ms.` : `The handler is done after ${w} ms.`, calc: slow ? `${w} > ${lim} ✗` : `${w} ≤ ${lim} ✓` });
      if (slow) { from = L.indexOf('to'); code = 504; }
      for (let i = from; i >= 0; i--) {
        const k = L[i]; let say;
        if (k === 'to') say = slow ? 'The alarm rings. The limit drops everything inside it and writes 504 itself.' : 'The alarm is switched off.';
        else if (k === 'tr') { log = `status=${code} latency=${slow ? lim : w} ms`; say = `The trace writes one line with status ${code} and the time.`; }
        else say = 'The number is copied onto the response.';
        S({ at: i, dir: 'out', line: k, code, cut: slow && k === 'to', say, calc: `out: ${N[k]}` });
      }
      S({ dir: 'out', code, blind: !log, end: true, say: `The client gets ${code} after ${slow ? lim : w} ms.${log ? '' : ' The log is empty.'}`, calc: log ? `log: ${log}` : 'log: nothing ✗' });
      return fr;
    },
    paint(z, f) {
      f.L.forEach((k, i) => { const x = 8 + i * 30, y = 8 + i * 30, w = 384 - i * 60, h = 206 - i * 60; cell(z, x, y, w, h, '', f.cut && f.at === i ? 'red' : f.at === i ? 'cv' : '', { on: f.at === i }); t(z, f.N[k], x + 10, y + 15, { b: true, s: 12.5 }); t(z, f.at === i ? (f.dir === 'in' ? 'way in' : 'way out') : '', x + w - 10, y + 15, { a: 'right', s: 12, c: 'ink2' }); });
      cell(z, 104, 101, 192, 40, 'handler', f.at === 3 ? (f.slow ? 'red' : 'green') : '', { on: f.at === 3 });
      cell(z, 8, 224, 90, 52, f.code || '…', f.code ? (f.code === 200 ? 'green' : 'orange') : '', { mono: true, sub: 'status' });
      cell(z, 104, 224, 288, 52, f.log || 'no line yet', f.log ? 'green' : f.end ? 'red' : '', { mono: true, sub: 'our log' });
    }
  });

  CW.trace('axvblock', {
    title: 'Waiting politely, or sitting on the thread',
    sub: 'All requests arrive together. Each takes the same time. Choose whether a handler gives its thread back while it waits.',
    ask: 'A cook puts a pot on the stove. Does he stand beside it for half an hour, or does he start the next dish?',
    rule: 'A THREAD THAT IS BLOCKED SERVES NOBODY ELSE',
    take: f => last(f).total > last(f).ms ? `The last answer took ${last(f).total} ms, although the work of each was ${last(f).ms} ms. The rest was waiting for a thread.` : 'Nobody waited for a thread, so all of them were done after the time of one.',
    W: 400, H: 290,
    params: [
      { k: 'how', label: 'The handler', type: 'select', v: 'block', opts: [['block', 'blocks (std::thread::sleep)'], ['await', 'awaits (tokio::time::sleep)'], ['spawn', 'uses spawn_blocking']] },
      { k: 'n', label: 'Requests at once', type: 'range', v: 8, min: 1, max: 12 },
      { k: 'th', label: 'Worker threads', type: 'range', v: 2, min: 1, max: 4 },
      { k: 'ms', label: 'Each takes, ms', type: 'range', v: 300, min: 100, max: 500, step: 50 }
    ],
    tips: [{ t: 'The run of the lesson: 8 blocking requests on 2 threads.', set: { how: 'block', n: 8, th: 2, ms: 300 }, play: true }, { t: 'The same requests with await.', set: { how: 'await', n: 8, th: 2, ms: 300 }, play: true }, { t: 'Moved to the blocking pool.', set: { how: 'spawn', n: 8, th: 2, ms: 300 }, play: true }],
    code: { rust: '@block std::thread::sleep(d);\n@await tokio::time::sleep(d).await;\n@spawn spawn_blocking(work).await' },
    frames(p) {
      const n = +p.n, th = +p.th, ms = +p.ms, b = p.how === 'block', fr = [], done = [];
      const S = o => fr.push({ n, th, ms, how: p.how, run: [], done: done.slice(), busy: 0, ...o });
      S({ now: 0, say: `${pl(n, 'request')} arrive${n === 1 ? 's' : ''} together. The program has ${pl(th, 'worker thread')}.`, calc: `${pl(n, "request")}, ${pl(th, "thread")}` });
      const all = [...Array(n).keys()];
      if (!b) {
        S({ now: 0, run: all, busy: 0, line: p.how, say: p.how === 'await' ? 'Each handler starts, reaches the await and gives its thread back. All of them wait at the same time and no thread is busy.' : 'Each handler sends its work to a separate pool and awaits the result. The worker threads stay free.', calc: 'worker threads busy: 0' });
        done.push(...all); S({ now: ms, total: ms, line: p.how, say: `After ${ms} ms all answers are ready.`, calc: `total = ${ms} ms ✓` }); return fr;
      }
      const w = Math.ceil(n / th);
      for (let i = 0; i < w; i++) {
        const ids = all.slice(i * th, (i + 1) * th), rest = Math.max(0, n - (i + 1) * th);
        S({ now: i * ms, run: ids, busy: ids.length, line: 'block', say: `At ${i * ms} ms ${pl(ids.length, 'handler')} sit${ids.length === 1 ? 's' : ''} on ${ids.length === 1 ? 'a thread' : ids.length + ' threads'}. ${rest ? pl(rest, 'request') + (rest === 1 ? ' has' : ' have') + ' not even started.' : 'Nobody is left outside.'}`, calc: `round ${i + 1}: ${i * ms} to ${(i + 1) * ms} ms` });
        done.push(...ids);
      }
      S({ now: w * ms, total: w * ms, line: 'block', say: `The last answer is ready after ${w * ms} ms.`, calc: `${w} × ${ms} = ${w * ms} ms${w > 1 ? ' ✗' : ''}` });
      return fr;
    },
    paint(z, f) {
      t(z, 'worker threads', 8, 14, { b: true, c: 'ink2' });
      const w = (384 - 6 * (f.th - 1)) / f.th;
      for (let i = 0; i < f.th; i++) cell(z, 8 + i * (w + 6), 26, w, 50, i < f.busy ? 'request ' + (f.run[i] + 1) : 'free', i < f.busy ? 'red' : 'green', { on: i < f.busy });
      t(z, 'the requests', 8, 104, { b: true, c: 'ink2' });
      for (let i = 0; i < f.n; i++) { const s = f.done.includes(i) ? 'green' : f.run.includes(i) ? 'orange' : ''; cell(z, 8 + (i % 6) * 65, 118 + Math.floor(i / 6) * 50, 59, 42, i + 1, s, { on: s === 'orange', dash: s ? undefined : [4, 3] }); }
      cell(z, 8, 234, 384, 42, f.now + ' ms on the clock', 'orange');
    }
  });
})();

/* ================================================================ A.2 the database */
(() => {
  const { t, cell, last, arrow, pl, yes, esc } = AXV;

  CW.trace('axvpool', {
    title: 'A few connections, many handlers',
    sub: 'All handlers want the database at the same moment. Choose the size of the pool, how long a query takes, and how long a handler is willing to wait.',
    ask: 'Three boats, twelve people, and each trip takes ten minutes. When does the last one get on the water?',
    rule: 'ROUNDS = QUERIES / CONNECTIONS, ROUNDED UP',
    take: f => last(f).late ? 'The late ones got the error PoolTimedOut. An honest no after a short time is better than a queue without end.' : 'The queries took turns. The last one waited longer than its own work took.',
    W: 400, H: 290,
    params: [
      { k: 'n', label: 'Handlers at once', type: 'range', v: 6, min: 1, max: 12 },
      { k: 'c', label: 'max_connections', type: 'range', v: 3, min: 1, max: 6 },
      { k: 'ms', label: 'One query, ms', type: 'range', v: 200, min: 50, max: 400, step: 50 },
      { k: 'lim', label: 'acquire_timeout, ms', type: 'range', v: 500, min: 100, max: 1000, step: 100 }
    ],
    tips: [{ t: 'The run of the lesson.', set: { n: 6, c: 3, ms: 200, lim: 500 }, play: true }, { t: 'Slow queries: the last ones give up.', set: { n: 12, c: 3, ms: 300, lim: 500 }, play: true }, { t: 'A single connection: all in a row.', set: { n: 4, c: 1, ms: 100, lim: 1000 }, play: true }],
    code: { rust: 'PgPoolOptions::new()\n@size   .max_connections(c)\n@wait   .acquire_timeout(limit)\n@q sqlx::query(sql).execute(&db).await\n@back // done: the connection goes back' },
    frames(p) {
      const n = +p.n, c = +p.c, ms = +p.ms, lim = +p.lim, w = Math.ceil(n / c), fr = [], done = [];
      const S = o => fr.push({ n, c, run: [], gone: [], done: done.slice(), ...o });
      S({ now: 0, line: 'size', say: `${pl(n, 'handler')} need${n === 1 ? 's' : ''} the database. The pool may open ${pl(c, 'connection')}.`, calc: `${n} / ${c} → ${pl(w, 'round')}` });
      for (let i = 0; i < w; i++) {
        const ids = []; for (let k = i * c; k < Math.min(n, (i + 1) * c); k++) ids.push(k);
        if (i && i * ms > lim) { const g = []; for (let k = i * c; k < n; k++) g.push(k); S({ now: lim, gone: g, late: g.length, line: 'wait', say: `At ${lim} ms the patience ends. ${pl(g.length, 'handler')} get${g.length === 1 ? 's' : ''} the error PoolTimedOut.`, calc: `${g.length} gave up at ${lim} ms` }); return fr; }
        const rest = Math.max(0, n - (i + 1) * c);
        S({ now: i * ms, run: ids, line: 'q', say: `At ${i * ms} ms, ${ids.length === 1 ? 'one query runs' : ids.length + ' queries run'}. ${rest ? pl(rest, 'handler') + (rest === 1 ? ' waits' : ' wait') + ' inside our program.' : 'Nobody waits any more.'}`, calc: `round ${i + 1}: ${i * ms} to ${(i + 1) * ms} ms` });
        done.push(...ids);
      }
      S({ now: w * ms, line: 'back', say: `At ${w * ms} ms the last connection comes back to the pool. It stays open for the next query.`, calc: `${w} × ${ms} = ${w * ms} ms` });
      return fr;
    },
    paint(z, f) {
      t(z, 'the pool', 8, 14, { b: true, c: 'ink2' });
      const w = (384 - 6 * (f.c - 1)) / f.c;
      for (let i = 0; i < f.c; i++) cell(z, 8 + i * (w + 6), 26, w, 50, f.run[i] === undefined ? 'free' : (f.c > 4 ? '' : 'handler ') + (f.run[i] + 1), f.run[i] === undefined ? '' : 'cv', { on: f.run[i] !== undefined });
      t(z, 'the handlers', 8, 104, { b: true, c: 'ink2' });
      for (let i = 0; i < f.n; i++) { const s = f.gone.includes(i) ? 'red' : f.done.includes(i) ? 'green' : f.run.includes(i) ? 'cv' : ''; cell(z, 8 + (i % 6) * 65, 118 + Math.floor(i / 6) * 50, 59, 42, i + 1, s, { on: s === 'cv' || s === 'red', dash: s ? undefined : [4, 3] }); }
      cell(z, 8, 234, 384, 42, f.now + ' ms on the clock', 'orange');
    }
  });

  const COL = { id: ['int8', 'i64', false], title: ['text', 'String', false], copies: ['int4', 'i32', false] };
  CW.trace('axvcheck', {
    title: 'The compiler asks the database',
    sub: 'The table books has id, title and copies. Choose a column and what the Rust code expects, then watch the macro at work while the program compiles.',
    ask: 'You order curtains. Do you find out that they are too short when they hang, or when the tailor calls you before cutting?',
    rule: 'WRONG NAMES AND TYPES STOP THE BUILD, NOT THE SERVICE',
    take: f => last(f).bad ? 'The mistake was found on your desk, before the program existed. No customer ever sees it.' : 'The macro wrote Rust types that fit the table, and the finished program does not repeat the check.',
    W: 400, H: 290,
    params: [
      { k: 'col', label: 'SELECT ... FROM books', type: 'text', v: 'title' },
      { k: 'ty', label: 'The code expects', type: 'select', v: 'String', opts: ['String', 'i64', 'i32'].map(x => [x, x]) },
      { k: 'src', label: 'The facts come from', type: 'select', v: 'db', opts: [['db', 'the database'], ['off', 'the folder .sqlx']] }
    ],
    tips: [{ t: 'Everything fits.', set: { col: 'title', ty: 'String' }, play: true }, { t: 'A typing mistake in the column.', set: { col: 'titel', ty: 'String', src: 'db' }, play: true }, { t: 'The wrong Rust type.', set: { col: 'copies', ty: 'String' }, play: true }, { t: 'A count can look empty: try count(*).', set: { col: 'count(*)', ty: 'i64' }, play: true }],
    code: { rust: '@q let x: T = sqlx::query_scalar!(\n@q   "SELECT ... FROM books")\n@ask // compiling: ask for the columns\n@ty // compiling: write the types\n@run   .fetch_one(&db).await?; // at run time' },
    frames(p) {
      const col = String(p.col).trim(), off = p.src === 'off', fr = [], S = o => fr.push({ col, off, st: 0, ...o });
      if (!/^[\w()* ]{1,20}$/.test(col)) throw new Error('Write one column of the table, for example title, copies or count(*).');
      S({ line: 'q', say: 'cargo build reaches the macro. The program does not exist yet.', calc: `SELECT ${esc(col)} FROM books` });
      S({ st: 1, line: 'ask', say: off ? 'The macro looks for this exact text in the folder .sqlx. No database is asked.' : 'The macro sends the text to PostgreSQL and asks what would come back. The query itself does not run.', calc: off ? 'read .sqlx/query-….json' : 'PostgreSQL: describe' });
      const cnt = /^count\(\*\)$/i.test(col), c = cnt ? ['int8', 'i64', true] : COL[col.toLowerCase()];
      if (!c) { S({ st: 2, bad: true, ans: off ? 'not in .sqlx' : 'no such column', line: 'ask', say: off ? 'Nobody has prepared this query. The build stops.' : `PostgreSQL answers that column "${esc(col)}" does not exist. The build stops here.`, calc: 'error: build stopped ✗' }); return fr; }
      const rt = c[2] ? `Option<${c[1]}>` : c[1];
      S({ st: 2, ans: c[0] + (c[2] ? ', maybe null' : ', not null'), line: 'ty', say: `The answer is ${c[0]}${c[2] ? ', and nobody can promise that it is never empty' : ' and never empty'}. The macro writes the Rust type ${esc(rt)}.`, calc: `${c[0]} → ${esc(rt)}` });
      const ok = rt === p.ty;
      S({ st: 3, ans: c[0], rt, bad: !ok, good: ok, line: 'ty', say: ok ? 'The type is what the code expects. The build goes on.' : `The code expects ${p.ty} and gets ${esc(rt)}. rustc reports mismatched types.${c[2] && p.ty === c[1] ? ' Write AS "n!" to promise that it is never empty.' : ''}`, calc: `${esc(rt)} ${ok ? '=' : '≠'} ${p.ty} ${ok ? '✓' : '✗'}` });
      if (ok) S({ st: 4, ans: c[0], rt, good: true, line: 'run', say: 'Later the finished program sends the query with its values. The check is not repeated.', calc: 'program built' });
      return fr;
    },
    paint(z, f) {
      cell(z, 8, 12, 384, 46, 'SELECT ' + f.col + ' FROM books', f.st === 0 ? 'cv' : '', { on: f.st === 0, mono: true });
      arrow(z, 200, 60, 200, 80, f.st ? 'cv' : 'line');
      cell(z, 60, 84, 280, 54, f.off ? 'the folder .sqlx' : 'PostgreSQL', f.st === 2 && f.bad ? 'red' : f.st >= 1 ? 'orange' : '', { on: f.st === 1 || f.st === 2, sub: f.ans ? 'says: ' + f.ans : f.st ? 'is asked' : 'waits' });
      arrow(z, 200, 140, 200, 160, f.st >= 2 && !(f.st === 2 && f.bad) ? 'cv' : 'line');
      cell(z, 60, 164, 280, 46, f.rt || 'the Rust type', f.rt ? (f.bad ? 'red' : 'green') : '', { mono: true, on: f.st === 3, dash: f.rt ? undefined : [4, 3] });
      cell(z, 8, 228, 384, 48, f.bad ? 'the build stops' : f.st === 4 ? 'the program runs' : f.good ? 'the build goes on' : 'compiling', f.bad ? 'red' : f.good ? 'green' : '', { on: f.bad || f.st === 4 });
    }
  });

  CW.trace('axvmig', {
    title: 'A new column while the old program still runs',
    sub: 'Old and new release run side by side during a deploy. Choose how the required column language is added.',
    ask: 'The door of a shop gets a new lock. In which order do you change the lock and hand out the new keys?',
    rule: 'ADD, FILL, THEN DEMAND',
    take: f => last(f).broke ? 'A change that the old program cannot live with breaks it at once. Split such a change over several releases.' : 'The old program never noticed the change, and at the end the rule is in place.',
    W: 400, H: 290,
    params: [
      { k: 'way', label: 'The plan', type: 'select', v: 'good', opts: [['good', 'expand, switch, fill, contract'], ['early', 'expand, fill, contract, switch'], ['once', 'one step: NOT NULL at once']] },
      { k: 'rows', label: 'Rows in the table', type: 'range', v: 2, min: 0, max: 4 }
    ],
    tips: [{ t: 'The patient plan.', set: { way: 'good', rows: 2 }, play: true }, { t: 'The rule comes before the old program is gone.', set: { way: 'early', rows: 2 }, play: true }, { t: 'All in one step, on an empty table: it even succeeds.', set: { way: 'once', rows: 0 }, play: true }],
    code: { rust: '@exp ADD COLUMN language text\n@sw  -- deploy: the new release writes it\n@fill UPDATE books SET language = \'en\'\n@fill   WHERE language IS NULL\n@con ALTER COLUMN language SET NOT NULL' },
    frames(p) {
      const n0 = +p.rows, rows = Array(n0).fill('–'), fr = []; let col = false, nn = false, oldOn = true, broke = 0;
      const S = o => fr.push({ rows: rows.slice(), col, nn, oldOn, broke, ...o });
      const old = () => { if (!oldOn) return; if (nn) { broke++; S({ line: 'con', op: 'old: INSERT', bad: true, say: 'The old release inserts a book without a language. The database refuses it, and customers see errors.', calc: 'old insert ✗' }); } else { if (rows.length < 6) rows.push(col ? 'null' : '–'); S({ op: 'old: INSERT', say: col ? 'The old release inserts a book. It does not know the column, so the field is empty.' : 'The old release inserts a book.', calc: 'old insert ✓' }); } };
      S({ say: `The table has ${pl(n0, 'book')}. The old release is running.`, calc: `rows: ${n0}` });
      if (p.way === 'once') {
        if (n0) { S({ line: 'con', op: 'ADD ... NOT NULL', bad: true, broke: 1, say: 'The rows that exist have no language, so the database refuses the change. The deploy stops.', calc: 'contains null values ✗' }); return fr; }
        col = true; nn = true; S({ line: 'con', op: 'ADD ... NOT NULL', say: 'The table is empty, so nothing contradicts the rule and the change succeeds.', calc: 'NOT NULL ✓' }); old(); return fr;
      }
      col = true; rows.fill('null'); S({ line: 'exp', op: 'expand', say: 'The column is added and may be empty. This takes a moment, however many rows there are.', calc: 'column added ✓' }); old();
      const sw = () => { oldOn = false; S({ line: 'sw', op: 'switch', say: 'The new release runs everywhere and writes the language. The old one is switched off.', calc: 'old release: off' }); };
      const fill = () => { const k = rows.filter(x => x === 'null').length; rows.forEach((x, i) => { if (x === 'null') rows[i] = 'en'; }); S({ line: 'fill', op: 'fill', say: `${pl(k, 'empty field')} ${k === 1 ? 'is' : 'are'} filled.`, calc: `filled: ${k}` }); };
      const con = () => { if (rows.includes('null')) { broke = 1; S({ line: 'con', op: 'contract', bad: true, say: 'The old release had written one more empty field after the fill. The database refuses the rule.', calc: 'contains null values ✗' }); return; } nn = true; S({ line: 'con', op: 'contract', say: 'All fields are filled, so the rule can be switched on.', calc: 'NOT NULL ✓' }); };
      if (p.way === 'good') { sw(); fill(); con(); } else { fill(); old(); con(); if (!broke) sw(); }
      return fr;
    },
    paint(z, f) {
      cell(z, 8, 12, 186, 50, 'old release', f.oldOn ? (f.bad && f.op === 'old: INSERT' ? 'red' : 'cv') : '', { sub: f.oldOn ? 'running' : 'switched off', on: f.op === 'old: INSERT', dash: f.oldOn ? undefined : [4, 3] });
      cell(z, 206, 12, 186, 50, 'new release', f.oldOn ? '' : 'green', { sub: f.oldOn ? 'not yet' : 'running', dash: f.oldOn ? [4, 3] : undefined });
      t(z, 'column language', 8, 86, { b: true, c: 'ink2' }); t(z, f.col ? (f.nn ? 'NOT NULL' : 'may be empty') : 'does not exist', 392, 86, { a: 'right', c: 'ink2' });
      for (let i = 0; i < 6; i++) { const v = f.rows[i]; cell(z, 8 + i * 65, 100, 59, 48, v === undefined ? '' : v === '–' ? 'book' : v, v === undefined ? '' : v === 'null' ? 'orange' : v === 'en' ? 'green' : 'cv', { dash: v === undefined ? [4, 3] : undefined, mono: v === 'null' || v === 'en' }); }
      cell(z, 8, 176, 384, 48, f.op || 'before the change', f.bad ? 'red' : f.op ? 'cv' : '', { on: !!f.op });
      cell(z, 8, 238, 384, 40, f.bad ? 'the database says no' : 'the database says yes', f.bad ? 'red' : 'green');
    }
  });

  CW.trace('axvtx', {
    title: 'Two writes, both or none',
    sub: 'A loan takes one copy off the shelf and writes one row. Choose where it breaks, and whether a transaction is around it.',
    ask: 'The phone rings after the book left the shelf and before the card was written. Who has the book?',
    rule: 'NO COMMIT, NO CHANGE',
    take: f => last(f).lost ? 'One copy is gone and nobody has it. The sum tells you, and no error message does.' : 'Copies and loans together are the same number as before. Nothing got lost.',
    W: 400, H: 290,
    params: [
      { k: 'c', label: 'Copies on the shelf', type: 'range', v: 3, min: 1, max: 5 },
      { k: 'fail', label: 'What goes wrong', type: 'select', v: 'mid', opts: [['none', 'nothing'], ['mid', 'the second write fails'], ['com', 'commit() is forgotten']] },
      { k: 'tx', label: 'With a transaction', type: 'check', v: true }
    ],
    tips: [{ t: 'The second write fails inside a transaction.', set: { fail: 'mid', tx: true }, play: true }, { t: 'The same without one.', set: { fail: 'mid', tx: false }, play: true }, { t: 'All goes well.', set: { fail: 'none', tx: true }, play: true }, { t: 'Everything right, but commit is missing.', set: { fail: 'com', tx: true }, play: true }],
    code: { rust: '@beg let mut tx = db.begin().await?;\n@upd UPDATE books ... execute(&mut *tx)\n@ins INSERT INTO loans ... (&mut *tx)\n@com tx.commit().await?;\n@drop } // tx is dropped: ROLLBACK' },
    frames(p) {
      const c = +p.c, tx = yes(p.tx), fr = []; let pub = [c, 0], mine = null;
      const S = o => fr.push({ c, tx, pub: pub.slice(), mine: mine && mine.slice(), ...o });
      S({ say: `There are ${pl(c, 'copy', 'copies')} and no loans. The sum is ${c}.`, calc: `${c} + 0 = ${c}` });
      if (tx) { mine = pub.slice(); S({ line: 'beg', say: 'begin opens a transaction. From now on our changes are visible only to us.', calc: 'BEGIN' }); }
      (mine || pub)[0]--; S({ line: 'upd', say: tx ? 'The first write takes a copy. Everybody else still sees the old number.' : 'The first write takes a copy. It counts at once, for everybody.', calc: `copies = ${c - 1}` });
      if (p.fail === 'mid') {
        S({ line: 'ins', bad: true, say: 'The second write fails, because the name of the member is missing. The question mark leaves the function.', calc: 'INSERT ✗' });
        if (tx) { mine = null; S({ line: 'drop', say: 'tx is dropped without a commit, and the database takes the first write back.', calc: `ROLLBACK: ${c} + 0 = ${c} ✓` }); }
        else S({ lost: true, say: 'Nobody takes the first write back. The shelf has one copy less and there is no loan.', calc: `${c - 1} + 0 = ${c - 1}, not ${c} ✗` });
        return fr;
      }
      (mine || pub)[1]++; S({ line: 'ins', say: 'The second write adds the loan.', calc: 'loans = 1' });
      if (!tx) { S({ say: 'Both writes worked, so the sum is right. This time.', calc: `${c - 1} + 1 = ${c} ✓` }); return fr; }
      if (p.fail === 'com') { mine = null; S({ line: 'drop', say: 'The function ends and tx is dropped. All changes disappear, and there is no error.', calc: `ROLLBACK: ${c} + 0 = ${c}` }); return fr; }
      pub = mine; mine = null; S({ line: 'com', say: 'commit makes both changes visible in the same instant.', calc: `COMMIT: ${c - 1} + 1 = ${c} ✓` });
      return fr;
    },
    paint(z, f) {
      const row = (y, name, v, col) => { t(z, name, 8, y, { b: true, c: 'ink2' }); cell(z, 8, y + 12, 186, 56, v ? v[0] : '', v ? col : '', { sub: v ? 'on the shelf' : undefined, dash: v ? undefined : [4, 3] }); cell(z, 206, y + 12, 186, 56, v ? v[1] : '', v ? col : '', { sub: v ? 'lent' : undefined, dash: v ? undefined : [4, 3] }); };
      row(14, 'what everybody sees', f.pub, f.lost ? 'red' : 'green'); row(106, f.tx ? 'what only our transaction sees' : 'no transaction', f.mine, 'orange');
      cell(z, 8, 212, 384, 62, f.bad ? 'the second write fails' : f.lost ? 'one copy is missing' : 'sum for everybody: ' + (f.pub[0] + f.pub[1]), f.bad || f.lost ? 'red' : 'cv', { on: true });
    }
  });

  CW.trace('axvrace', {
    title: 'Two people and the last copy',
    sub: 'Two loans run at the same moment. Choose how each of them takes a copy.',
    ask: 'Two friends read on the fridge that one egg is left. Both plan an omelette. Who is wrong?',
    rule: 'LOOK AND CHANGE IN ONE STEP, OR LOCK FIRST',
    take: f => last(f).lent > last(f).c ? 'Both read the same old number, and both wrote the same new one. The database saw two correct transactions.' : 'The second one saw what the first had done, so no copy was lent twice.',
    W: 400, H: 290,
    params: [
      { k: 'c', label: 'Copies', type: 'range', v: 1, min: 1, max: 3 },
      { k: 'how', label: 'The way', type: 'select', v: 'rw', opts: [['rw', 'read, then write'], ['fu', 'read FOR UPDATE, then write'], ['one', 'one statement']] }
    ],
    tips: [{ t: 'Read, then write: one copy, two loans.', set: { c: 1, how: 'rw' }, play: true }, { t: 'With a lock the second one waits.', set: { c: 1, how: 'fu' }, play: true }, { t: 'One statement does both.', set: { c: 1, how: 'one' }, play: true }],
    code: { rust: '@r SELECT copies ... [FOR UPDATE]\n@if if copies == 0 { return Ok(false) }\n@w UPDATE books SET copies = $1\n@c tx.commit().await?;\n@one UPDATE ... SET copies = copies - 1\n@one   WHERE id = 1 AND copies > 0' },
    frames(p) {
      const c = +p.c, fr = []; let db = c, lent = 0; const A = { s: 'starts' }, B = { s: 'starts' };
      const S = o => fr.push({ c, db, lent, a: A.s, b: B.s, ...o });
      S({ say: `The shelf shows ${c}. Two requests arrive together.`, calc: `copies = ${c}` });
      if (p.how === 'rw') {
        A.s = 'read ' + c; S({ on: 'a', line: 'r', say: `The first reads ${c}.`, calc: `A reads ${c}` });
        B.s = 'read ' + c; S({ on: 'b', line: 'r', say: `The second reads ${c} as well, since nothing has changed yet.`, calc: `B reads ${c}` });
        db = c - 1; lent = 1; A.s = 'wrote ' + db; S({ on: 'a', line: ['w', 'c'], say: `The first writes ${db} and commits.`, calc: `A writes ${c} − 1 = ${db}` });
        lent = 2; B.s = 'wrote ' + db; S({ on: 'b', line: ['w', 'c'], bad: true, say: `The second also writes ${c} − 1 = ${db}. The number on the shelf does not move.`, calc: `B writes ${c} − 1 = ${db}` });
      } else if (p.how === 'fu') {
        A.s = 'lock, read ' + c; S({ on: 'a', lock: 'A', line: 'r', say: `The first locks the row and reads ${c}.`, calc: `A locks, reads ${c}` });
        B.s = 'waits'; S({ on: 'b', lock: 'A', line: 'r', say: 'The second wants the lock too and has to wait.', calc: 'B waits' });
        db--; lent++; A.s = 'done'; S({ on: 'a', line: ['w', 'c'], say: `The first writes ${db} and commits. The lock is free.`, calc: `A writes ${db}` });
        B.s = 'read ' + db; S({ on: 'b', lock: 'B', line: 'r', say: `Now the second gets the lock and reads the new number, ${db}.`, calc: `B reads ${db}` });
        if (db > 0) { db--; lent++; B.s = 'done'; S({ on: 'b', line: ['w', 'c'], say: `It writes ${db} and commits.`, calc: `B writes ${db}` }); } else { B.s = '409'; S({ on: 'b', line: 'if', say: 'Zero copies, so it answers 409.', calc: 'B: 409' }); }
      } else {
        db--; lent++; A.s = '1 row'; S({ on: 'a', line: 'one', say: `The first statement checks and subtracts in one step. The shelf shows ${db}.`, calc: `A: 1 row, copies ${db}` });
        if (db > 0) { db--; lent++; B.s = '1 row'; S({ on: 'b', line: 'one', say: `The second does the same with the new number. The shelf shows ${db}.`, calc: `B: 1 row, copies ${db}` }); } else { B.s = '0 rows'; S({ on: 'b', line: 'one', say: 'The second finds no row with copies above zero. It changed 0 rows, so it answers 409.', calc: 'B: 0 rows → 409' }); }
      }
      S({ end: true, bad: lent > c || db !== c - lent, say: `${pl(lent, 'loan')} for ${pl(c, 'copy', 'copies')}, and the shelf shows ${db}.`, calc: `${c} − ${lent} = ${c - lent}${db === c - lent ? ' ✓' : `, shelf ${db} ✗`}` });
      return fr;
    },
    paint(z, f) {
      cell(z, 120, 12, 160, 62, f.db + (f.db === 1 ? ' copy' : ' copies'), f.end && f.bad ? 'red' : 'cv', { on: true, sub: f.lock ? 'locked by ' + (f.lock === 'A' ? 'the first' : 'the second') : 'the row in the table' });
      [['a', 'first', 8], ['b', 'second', 206]].forEach(([k, n, x]) => { cell(z, x, 118, 186, 62, 'the ' + n, f.on === k ? 'orange' : f[k] === '409' || f[k] === '0 rows' ? 'red' : '', { on: f.on === k, sub: f[k] }); if (f.on === k) arrow(z, x + 93, 116, 200 + (k === 'a' ? -30 : 30), 78, 'orange'); });
      cell(z, 8, 212, 384, 62, pl(f.lent, 'person', 'people') + ' with a book', f.lent > f.c ? 'red' : f.end ? 'green' : '', { on: f.end, sub: 'there were ' + f.c });
    }
  });
})();
