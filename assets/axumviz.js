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
