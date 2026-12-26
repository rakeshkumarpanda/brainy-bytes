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

/* ================================================================ A.3 logins */
(() => {
  const { t, cell, last, arrow, yes, esc } = AXV;
  // a toy, only to show equal and different results. It protects nothing
  const toy = s => { let h = 2166136261; for (const c of s) { h ^= c.codePointAt(0); h = Math.imul(h, 16777619) >>> 0; } return h.toString(16).padStart(8, '0'); };

  CW.trace('axvhash', {
    title: 'What a thief sees in the table',
    sub: 'Three members choose passwords. Decide how the service stores them, then look at the table with the eyes of somebody who stole it. The short codes come from a toy function, real ones are longer.',
    ask: 'Two people have the same key ring. Must everybody see that?',
    rule: 'STORE A SLOW HASH WITH ITS OWN SALT',
    take: f => last(f).open === 3 ? 'Every password lies open. The thief can try them on the mail accounts of the members as well.' : last(f).open ? 'Equal passwords have equal codes, so one good guess opens several accounts.' : 'Each row has to be attacked on its own, and each guess is slow.',
    W: 400, H: 290,
    params: [
      { k: 'a', label: 'Password of asha', type: 'text', v: 'dune1965' },
      { k: 'b', label: 'Password of ravi', type: 'text', v: 'dune1965' },
      { k: 'c', label: 'Password of zoe', type: 'text', v: 'tea and rain' },
      { k: 'how', label: 'Stored as', type: 'select', v: 'fast', opts: [['plain', 'the password itself'], ['fast', 'a fast hash, no salt'], ['slow', 'Argon2id with a salt']] }
    ],
    tips: [{ t: 'The password itself.', set: { how: 'plain' }, play: true }, { t: 'A hash without salt: look for equal rows.', set: { how: 'fast' }, play: true }, { t: 'With a salt the equal passwords look different.', set: { how: 'slow' }, play: true }],
    code: { rust: '@in let password = login.password;\n@salt // 16 random bytes, new for each member\n@hash let text = argon.hash_password(&bytes)?;\n@save INSERT INTO members (name, password)\n@look -- somebody steals the table' },
    frames(p) {
      const pw = [p.a, p.b, p.c].map(x => String(x).slice(0, 14)), who = ['asha', 'ravi', 'zoe'], salts = ['k7', '3f', 'q9'], fr = [], rows = ['', '', ''];
      if (pw.some(x => !x)) throw new Error('Give each member a password.');
      const S = o => fr.push({ rows: rows.slice(), how: p.how, eq: [], ...o });
      S({ line: 'in', say: 'The table is empty. Three members choose their passwords.', calc: 'members: 3' });
      pw.forEach((x, i) => {
        rows[i] = p.how === 'plain' ? x : p.how === 'fast' ? toy(x) : salts[i] + ' + ' + toy(salts[i] + x);
        S({ at: i, line: p.how === 'plain' ? 'save' : p.how === 'fast' ? ['hash', 'save'] : ['salt', 'hash', 'save'], say: p.how === 'plain' ? `The password of ${who[i]} goes into the table as it is.` : p.how === 'fast' ? `The password of ${who[i]} becomes a code. The same password always gives the same code.` : `${who[i]} gets the salt ${salts[i]}. It is mixed with the password before the hash and stored beside it.`, calc: `${who[i]} → ${esc(rows[i])}` });
      });
      const same = [0, 1, 2].filter(i => rows.some((r, k) => k !== i && r === rows[i]));
      if (p.how === 'plain') S({ open: 3, eq: [0, 1, 2], line: 'look', say: 'The thief reads all three passwords. No work was needed.', calc: 'open at once: 3 of 3' });
      else if (p.how === 'fast') S({ open: same.length, eq: same, line: 'look', say: same.length ? 'Equal codes mean equal passwords. With one common guess the thief opens all of these at once.' : 'All codes differ here. But the thief can compare all rows with one long prepared list of common passwords.', calc: same.length ? `equal rows: ${same.length}` : '1 guess tests 3 rows' });
      else S({ open: 0, line: 'look', say: 'No two rows are equal, even when the passwords are. One guess tests one row only, and it takes milliseconds instead of nanoseconds.', calc: '1 guess tests 1 row' });
      return fr;
    },
    paint(z, f) {
      t(z, 'name', 8, 14, { b: true, c: 'ink2' }); t(z, 'column password', 106, 14, { b: true, c: 'ink2' });
      ['asha', 'ravi', 'zoe'].forEach((n, i) => { const y = 26 + i * 60; cell(z, 8, y, 90, 50, n, '', { on: f.at === i }); cell(z, 106, y, 286, 50, f.rows[i], f.eq.includes(i) ? 'red' : f.rows[i] ? 'cv' : '', { mono: true, on: f.at === i || f.eq.includes(i), dash: f.rows[i] ? undefined : [4, 3] }); });
      cell(z, 8, 218, 384, 56, f.open === undefined ? 'nobody is looking' : f.open ? 'the thief knows something' : 'the thief has to guess row by row', f.open === undefined ? '' : f.open ? 'red' : 'green', { on: f.open !== undefined });
    }
  });

  CW.trace('axvlogin', {
    title: 'What the time of an answer gives away',
    sub: 'Only asha is a member. Choose who tries to log in and how the handler is written, then look at the clock.',
    ask: 'You ring at a door. No answer after one second or after ten. What do you learn about the people inside?',
    rule: 'SAME WORDS, SAME WORK, SAME TIME',
    take: f => last(f).leak ? 'The words were careful and the clock was not. Somebody can find out who is a member without knowing one password.' : 'Words and time say the same for every name that fails.',
    W: 400, H: 290,
    params: [
      { k: 'who', label: 'Name', type: 'select', v: 'zoe', opts: [['asha', 'asha, a member'], ['zoe', 'zoe, unknown']] },
      { k: 'ok', label: 'The password is right', type: 'check', v: false },
      { k: 'way', label: 'The handler', type: 'select', v: 'hasty', opts: [['hasty', 'leaves early'], ['even', 'always checks a hash']] }
    ],
    tips: [{ t: 'An unknown name, and a handler that leaves early.', set: { who: 'zoe', ok: false, way: 'hasty' }, play: true }, { t: 'A known name with a wrong password.', set: { who: 'asha', ok: false, way: 'hasty' }, play: true }, { t: 'The even handler for the unknown name.', set: { who: 'zoe', ok: false, way: 'even' }, play: true }],
    code: { rust: '@find let stored = members.get(name);\n@none // unknown: leave, or take the dummy\n@hash let ok = verify(password, stored);\n@end if ok && known { open_session() }\n@end else { Err(WrongLogin) }' },
    frames(p) {
      const known = p.who === 'asha', ok = known && yes(p.ok), even = p.way === 'even', fr = []; let ms = 0;
      const S = o => fr.push({ ms, who: p.who, st: 0, ...o });
      S({ line: 'find', say: `The handler looks for ${p.who} in the table.`, calc: '0 ms' });
      ms = 1; S({ st: 1, known, line: 'none', say: known ? 'The row is there, with an Argon2 text.' : even ? 'There is no such row. The handler takes the hash of a password that nobody has.' : 'There is no such row. The handler sees no reason to go on.', calc: '1 ms' });
      if (known || even) { ms += 15; S({ st: 2, known, line: 'hash', say: `Argon2 calculates for about 15 ms. The result: ${ok ? 'it fits' : 'it does not fit'}.`, calc: `1 + 15 = ${ms} ms` }); }
      S({ st: 3, known, ok, leak: !known && !even, line: 'end', say: ok ? 'The session is opened.' : `The answer is 401, name or password is wrong. It took ${ms} ms.${!known && !even ? ' For a member it takes 16.' : ''}`, calc: ok ? '204 ✓' : `401 after ${ms} ms` });
      return fr;
    },
    paint(z, f) {
      const s = ['look for the name', f.st >= 1 ? (f.known ? 'found' : 'not found') : 'found or not', 'Argon2, 15 ms'];
      s.forEach((x, i) => { cell(z, 8 + i * 130, 14, 124, 60, x, f.st === i ? 'cv' : i === 2 && f.st === 3 && f.ms < 5 ? '' : f.st > i ? 'green' : '', { on: f.st === i, dash: i === 2 && f.st === 3 && f.ms < 5 ? [4, 3] : undefined }); });
      t(z, 'the clock', 8, 102, { b: true, c: 'ink2' });
      cell(z, 8, 114, 384, 40, '', '');
      cell(z, 8, 114, Math.max(14, 384 * f.ms / 20), 40, '', f.leak ? 'red' : 'orange', { on: true });
      t(z, f.ms + ' ms', 200, 172, { b: true, a: 'center' });
      cell(z, 8, 200, 384, 72, f.st < 3 ? 'no answer yet' : f.ok ? '204, welcome' : '401, name or password is wrong', f.st < 3 ? '' : f.ok ? 'green' : f.leak ? 'red' : 'cv', { on: f.st === 3, sub: f.st < 3 ? undefined : f.leak ? 'too fast: this name does not exist' : f.ok ? undefined : 'as slow as for every other name' });
    }
  });

  CW.trace('axvsess', {
    title: 'A token in the browser, a row in the table',
    sub: 'Asha logs in, uses the service and logs out. Choose what happens afterwards.',
    ask: 'You give the cloakroom ticket back and get your coat. What is a photo of the ticket worth now?',
    rule: 'THE TICKET IS WORTH WHAT THE TABLE SAYS',
    take: f => last(f).in ? 'As long as the row is there and not too old, whoever holds the token is Asha.' : 'Without a good row the token is only a long number. The server decides, and it decides at once.',
    W: 400, H: 290,
    params: [
      { k: 'then', label: 'Then', type: 'select', v: 'out', opts: [['use', 'she comes back'], ['out', 'she logs out, the old cookie is sent again'], ['old', 'she comes back much later'], ['db', 'somebody sends the hash from the table']] },
      { k: 'days', label: 'Days later', type: 'range', v: 3, min: 1, max: 30 }
    ],
    tips: [{ t: 'Back after three days.', set: { then: 'use', days: 3 }, play: true }, { t: 'A copy of the cookie after the logout.', set: { then: 'out' }, play: true }, { t: 'Back after twenty days.', set: { then: 'old', days: 20 }, play: true }, { t: 'A thief with a copy of the table.', set: { then: 'db' }, play: true }],
    code: { rust: '@new let token = new_token()?;\n@ins INSERT INTO sessions (hash(token), ...)\n@set jar.add(cookie) // to the browser\n@ask WHERE token_hash = $1\n@ask   AND expires_at > now()\n@del DELETE FROM sessions WHERE ...' },
    frames(p) {
      const tk = 'c151f7', h = '9ab04e', d = +p.days, fr = []; let cook = '', row = '';
      const S = o => fr.push({ cook, row, ...o });
      S({ line: 'new', say: 'Name and password are right. The server makes a random token of 32 bytes. We show only the first letters.', calc: `token ${tk}…` });
      row = h; S({ on: 'r', line: 'ins', say: 'The table gets the SHA-256 of the token, the member and an end date in 14 days.', calc: `SHA-256(${tk}…) = ${h}…` });
      cook = tk; S({ on: 'c', line: 'set', say: 'The browser gets the token as a cookie and will send it with every request.', calc: `cookie: ${tk}…` });
      if (p.then === 'out') { row = ''; cook = ''; S({ on: 'r', line: 'del', say: 'Asha logs out. The row is deleted and the browser forgets the cookie.', calc: 'DELETE: 1 row' }); }
      const send = p.then === 'db' ? h : tk, day = p.then === 'out' || p.then === 'db' ? 1 : d, seen = p.then === 'db' ? '5d2c81' : h;
      S({ on: 'q', send, line: 'ask', say: p.then === 'out' ? 'A copy of the old cookie arrives.' : p.then === 'db' ? 'The thief knows the text in the table and sends it as a cookie.' : `After ${day} ${day === 1 ? 'day' : 'days'} a request with the cookie arrives.`, calc: `SHA-256(${send}…) = ${seen}…` });
      const good = row && seen === row && day < 14;
      S({ on: 'r', send, end: true, in: !!good, line: 'ask', say: good ? `The row is there and ${14 - day} ${14 - day === 1 ? 'day is' : 'days are'} left. The request belongs to Asha.` : !row ? 'There is no such row any more. The answer is 401.' : seen !== row ? 'The hash of the hash is something else, so no row fits. The answer is 401.' : `The row ended after 14 days, and it is day ${day}. The answer is 401.`, calc: good ? `day ${day} of 14 ✓` : '401 ✗' });
      return fr;
    },
    paint(z, f) {
      t(z, 'the browser', 8, 14, { b: true, c: 'ink2' }); t(z, 'the table sessions', 392, 14, { b: true, c: 'ink2', a: 'right' });
      cell(z, 8, 26, 160, 66, f.cook ? f.cook + '…' : 'no cookie', f.cook ? 'cv' : '', { on: f.on === 'c', mono: !!f.cook, sub: f.cook ? 'the token' : undefined, dash: f.cook ? undefined : [4, 3] });
      cell(z, 232, 26, 160, 66, f.row ? f.row + '…' : 'no row', f.row ? 'orange' : '', { on: f.on === 'r', mono: !!f.row, sub: f.row ? 'asha, 14 days' : undefined, dash: f.row ? undefined : [4, 3] });
      cell(z, 60, 124, 280, 54, f.send ? 'cookie: ' + f.send + '…' : 'no request yet', f.send ? 'cv' : '', { on: f.on === 'q', mono: !!f.send, dash: f.send ? undefined : [4, 3] });
      if (f.send) arrow(z, 300, 122, 312, 96, 'cv');
      cell(z, 8, 210, 384, 62, !f.end ? 'the server decides later' : f.in ? 'this is asha' : '401, please log in', !f.end ? '' : f.in ? 'green' : 'red', { on: f.end });
    }
  });

  CW.trace('axvjwt', {
    title: 'Four questions to a signed token',
    sub: 'A token was made for member 7. Change something about it and see which question stops it.',
    ask: 'A letter has a wax seal. You change one word inside. What does the seal say now?',
    rule: 'THE SERVER CHOOSES THE ALGORITHM, NEVER THE TOKEN',
    take: f => last(f).ok ? 'All four answers were yes. Nothing was looked up in a table, and so nobody could have taken this token back.' : 'One no is enough. The handler never sees what the token says.',
    W: 400, H: 290,
    params: [
      { k: 'alg', label: 'The head says', type: 'select', v: 'HS256', opts: [['HS256', 'HS256'], ['none', 'none'], ['HS512', 'HS512']] },
      { k: 'role', label: 'Role in the body', type: 'select', v: 'member', opts: [['member', 'member, as it was made'], ['librarian', 'librarian, changed later']] },
      { k: 'age', label: 'Age in minutes', type: 'range', v: 5, min: 0, max: 30 },
      { k: 'aud', label: 'Made for', type: 'select', v: 'library', opts: [['library', 'library'], ['cafe', 'cafe']] }
    ],
    tips: [{ t: 'An untouched token.', set: { alg: 'HS256', role: 'member', age: 5, aud: 'library' }, play: true }, { t: 'A member makes himself a librarian.', set: { alg: 'HS256', role: 'librarian', age: 5, aud: 'library' }, play: true }, { t: 'The head asks to skip the signature.', set: { alg: 'none', role: 'librarian', age: 5, aud: 'library' }, play: true }, { t: 'Twenty minutes old.', set: { alg: 'HS256', role: 'member', age: 20, aud: 'library' }, play: true }],
    code: { rust: '@alg let mut rules = Validation::new(HS256);\n@aud rules.set_audience(&["library"]);\n@sig decode::<Claims>(token, &key, &rules)?\n@exp // exp is checked as well, by default' },
    frames(p) {
      const fr = [], ans = [], age = +p.age, S = o => fr.push({ alg: p.alg, role: p.role, age, aud: p.aud, ans: ans.slice(), ...o });
      S({ line: 'alg', say: 'The token arrives. Everybody can read it, so nothing in it is believed yet.', calc: `role = ${p.role} ?` });
      const q = [['alg', p.alg === 'HS256', `The head says ${p.alg}. We accept only HS256.`, `${p.alg} ${p.alg === 'HS256' ? '=' : '≠'} HS256`],
        ['sig', p.role === 'member', p.role === 'member' ? 'We sign head and body again with our secret and get the same signature.' : 'We sign head and body again with our secret and get another signature. Somebody changed the text.', p.role === 'member' ? 'signature =' : 'signature ≠'],
        ['exp', age <= 15, `The token is ${age} minutes old, and it was good for 15.`, `${age} ${age <= 15 ? '≤' : '>'} 15`],
        ['aud', p.aud === 'library', `The token was made for ${p.aud}.`, `${p.aud} ${p.aud === 'library' ? '=' : '≠'} library`]];
      for (const [k, ok, say, calc] of q) { ans.push(ok); S({ line: k, say: say + (ok ? '' : ' The answer is 401.'), calc: calc + (ok ? ' ✓' : ' ✗'), bad: !ok }); if (!ok) return fr; }
      S({ ok: true, line: 'sig', say: 'Now the handler may believe the body: member 7, role member.', calc: 'member 7 ✓' });
      return fr;
    },
    paint(z, f) {
      cell(z, 8, 12, 120, 60, f.alg, 'cv', { sub: 'head' }); cell(z, 134, 12, 132, 60, f.role, f.role === 'member' ? 'orange' : 'red', { sub: 'body' }); cell(z, 272, 12, 120, 60, '9LmyaW…', '', { sub: 'signature', mono: true });
      ['algorithm', 'signature', 'time', 'made for us'].forEach((n, i) => { const a = f.ans[i]; cell(z, 8 + i * 97, 100, 91, 76, n, a === undefined ? '' : a ? 'green' : 'red', { on: i === f.ans.length - 1, sub: a === undefined ? '?' : a ? 'yes' : 'no', dash: a === undefined ? [4, 3] : undefined }); });
      cell(z, 8, 206, 384, 66, f.ok ? 'member 7, role member' : f.bad ? '401, the token is refused' : 'nothing is believed yet', f.ok ? 'green' : f.bad ? 'red' : '', { on: f.ok || f.bad });
    }
  });

  CW.trace('axvguard', {
    title: 'Three questions before the handler works',
    sub: 'Loan 1 belongs to asha. Choose who comes and what that person wants.',
    ask: 'A ticket gets you into the theatre. Does it also get you behind the stage?',
    rule: 'WHO ARE YOU, MAY YOU DO THIS, IS IT YOURS',
    take: f => last(f).code >= 400 ? `The answer ${last(f).code} came before anything was read or changed for this person.` : 'All questions that this route asks were answered with yes.',
    W: 400, H: 290,
    params: [
      { k: 'who', label: 'Who comes', type: 'select', v: 'ravi', opts: [['stranger', 'somebody without a cookie'], ['asha', 'asha, member'], ['ravi', 'ravi, member'], ['meera', 'meera, librarian']] },
      { k: 'do', label: 'The request', type: 'select', v: 'read', opts: [['add', 'POST /books'], ['read', 'GET /loans/1'], ['lend', 'POST /books/1/loans']] }
    ],
    tips: [{ t: 'Ravi asks for the loan of asha.', set: { who: 'ravi', do: 'read' }, play: true }, { t: 'Asha wants to add a book.', set: { who: 'asha', do: 'add' }, play: true }, { t: 'Nobody is logged in.', set: { who: 'stranger', do: 'lend' }, play: true }, { t: 'The librarian may read every loan.', set: { who: 'meera', do: 'read' }, play: true }],
    code: { rust: '@who async fn one(me: Member, ...)\n@role async fn add_book(who: Librarian, ...)\n@own WHERE l.id = $1\n@own   AND (l.member = $2 OR $3)\n@ok Ok(Json(loan))' },
    frames(p) {
      const fr = [], ans = ['', '', ''], S = o => fr.push({ who: p.who, do: p.do, ans: ans.slice(), ...o }), lib = p.who === 'meera';
      S({ line: 'who', say: 'The request arrives. The extractor in the arguments of the handler goes first.', calc: p.do === 'add' ? 'POST /books' : p.do === 'read' ? 'GET /loans/1' : 'POST /books/1/loans' });
      if (p.who === 'stranger') { ans[0] = 'no'; S({ at: 0, code: 401, line: 'who', say: 'There is no session. The answer is 401, please log in.', calc: '401 ✗' }); return fr; }
      ans[0] = 'yes'; S({ at: 0, line: 'who', say: `The session belongs to ${p.who}, role ${lib ? 'librarian' : 'member'}.`, calc: `${p.who} ✓` });
      if (p.do === 'add') {
        ans[1] = lib ? 'yes' : 'no'; S({ at: 1, code: lib ? undefined : 403, line: 'role', say: lib ? 'The route wants a librarian, and Meera is one.' : `The route wants a librarian. We know ${p.who}, and the answer is still no: 403.`, calc: lib ? 'librarian ✓' : '403 ✗' });
        if (!lib) return fr; ans[2] = 'not asked';
      } else if (p.do === 'read') {
        ans[1] = 'all members'; const own = p.who === 'asha' || lib; ans[2] = own ? 'yes' : 'no';
        S({ at: 2, code: own ? undefined : 404, line: 'own', say: p.who === 'asha' ? 'The query finds the loan, because it belongs to her.' : lib ? 'A librarian may see every loan, so the query finds it.' : 'The query asks for loan 1 of ravi. There is none, so the answer is 404, the same as for a loan that does not exist.', calc: own ? '1 row ✓' : '0 rows → 404 ✗' });
        if (!own) return fr;
      } else { ans[1] = 'all members'; ans[2] = 'from the session'; S({ at: 2, line: 'own', say: `The form has no field for the name. The loan is written for ${p.who}, whatever the body says.`, calc: `member = ${p.who}` }); }
      S({ code: p.do === 'read' ? 200 : 201, line: 'ok', say: 'The handler does its work and answers.', calc: p.do === 'read' ? '200 ✓' : '201 ✓' });
      return fr;
    },
    paint(z, f) {
      cell(z, 8, 12, 186, 54, f.who, 'cv', { sub: f.who === 'meera' ? 'librarian' : f.who === 'stranger' ? 'no cookie' : 'member' });
      cell(z, 206, 12, 186, 54, f.do === 'add' ? 'add a book' : f.do === 'read' ? 'read loan 1' : 'borrow book 1', '', { sub: 'the wish' });
      ['Who are you?', 'May you?', 'Is it yours?'].forEach((n, i) => { const a = f.ans[i]; cell(z, 8 + i * 130, 96, 124, 78, n, a === 'no' ? 'red' : a === 'yes' ? 'green' : '', { on: f.at === i, sub: a || '...', dash: a ? undefined : [4, 3] }); });
      cell(z, 8, 206, 384, 66, f.code ? String(f.code) : 'no answer yet', f.code ? (f.code >= 400 ? 'red' : 'green') : '', { on: !!f.code, sub: f.code ? { 401: 'please log in', 403: 'you may not do this', 404: 'not found', 200: 'here is the loan', 201: 'done' }[f.code] : undefined });
    }
  });
})();

/* ================================================================ A.4 tests */
(() => {
  const { t, cell, last, arrow, pl, yes } = AXV;

  const LEVELS = [['fn', 'one function', 1], ['shot', 'the router, no network', 5], ['db', 'router and database', 120], ['all', 'the whole system', 9000]];
  const BUGS = {
    calc: ['the fine is off by one day', 0], status: ['a wrong day count gives 500, not 422', 1], sql: ['the query forgets the owner', 2], race: ['two people get the last copy', 2], proxy: ['the proxy cuts off a header', 3]
  };
  CW.trace('axvlevel', {
    title: 'Which test finds which mistake',
    sub: 'Pick a mistake in the library and the test you start with. The tests go from small to large. The times are typical ones for a project like ours.',
    ask: 'Water drips from the ceiling. Do you look at the pipe above it first, or at the waterworks?',
    rule: 'THE SMALLEST TEST THAT CAN SEE THE MISTAKE',
    take: f => last(f).found ? 'A smaller test could not see this mistake. A larger one could, but it is slower and tells you less about the place.' : 'None of these tests saw it.',
    W: 400, H: 290,
    params: [
      { k: 'bug', label: 'The mistake', type: 'select', v: 'sql', opts: Object.entries(BUGS).map(([k, v]) => [k, v[0]]) },
      { k: 'from', label: 'Start with', type: 'select', v: '0', opts: LEVELS.map((l, i) => [String(i), l[1]]) }
    ],
    tips: [{ t: 'A mistake in the query.', set: { bug: 'sql', from: '0' }, play: true }, { t: 'A mistake in a calculation.', set: { bug: 'calc', from: '0' }, play: true }, { t: 'The same one, found by the largest test.', set: { bug: 'calc', from: '3' }, play: true }],
    code: { rust: '@fn assert_eq!(fine(3), 60);\n@shot app(shelf).oneshot(request).await\n@db #[sqlx::test] async fn t(db: PgPool)\n@all curl https://test.library.example' },
    frames(p) {
      const need = BUGS[p.bug][1], from = +p.from, fr = []; let ms = 0; const res = {};
      fr.push({ res: {}, ms, say: `The mistake: ${BUGS[p.bug][0]}. Nobody knows about it yet.`, calc: '0 ms' });
      for (let i = from; i < 4; i++) {
        ms += LEVELS[i][2]; const hit = i >= need; res[i] = hit;
        fr.push({ res: { ...res }, at: i, ms, found: hit, line: LEVELS[i][0], say: hit ? `The test of ${LEVELS[i][1]} turns red. ${i === need ? 'The place is close to the mistake.' : 'It says that something is wrong, and the search for the place begins.'}` : `The test of ${LEVELS[i][1]} is green. It cannot see this mistake.`, calc: `${LEVELS[i][2]} ms, together ${ms} ms${hit ? ' ✗' : ''}` });
        if (hit) break;
      }
      return fr;
    },
    paint(z, f) {
      LEVELS.forEach((l, i) => { const y = 12 + i * 52, w = 180 + i * 68; cell(z, 200 - w / 2, y, w, 44, l[1], f.res[i] === undefined ? '' : f.res[i] ? 'red' : 'green', { on: f.at === i, sub: f.res[i] === undefined ? undefined : f.res[i] ? 'red: found' : 'green: not seen' }); });
      cell(z, 8, 226, 384, 50, f.ms + ' ms of testing', f.found ? 'orange' : '', { on: f.found });
    }
  });

  CW.trace('axvshot', {
    title: 'A request that never touches the network',
    sub: 'The same request, once through a real port and once straight into the router. Book 1 has one copy.',
    ask: 'You want to know whether the soup is good. Must you open the restaurant for that?',
    rule: 'A ROUTER IS A FUNCTION FROM REQUEST TO RESPONSE',
    take: f => last(f).net ? 'It works too. But the port can be taken, the server has to be ready, and all of that is not what you wanted to test.' : 'Layers, extractors, handler and error answers all ran for real. Only the port was missing.',
    W: 400, H: 290,
    params: [
      { k: 'way', label: 'The way', type: 'select', v: 'shot', opts: [['shot', 'oneshot'], ['net', 'through a port']] },
      { k: 'id', label: 'Book', type: 'range', v: 1, min: 1, max: 2 },
      { k: 'days', label: 'Days', type: 'range', v: 14, min: 0, max: 40 }
    ],
    tips: [{ t: 'A good loan.', set: { way: 'shot', id: 1, days: 14 }, play: true }, { t: 'Too many days.', set: { way: 'shot', id: 1, days: 30 }, play: true }, { t: 'With a port there is one more step.', set: { way: 'net', id: 1, days: 14 }, play: true }],
    code: { rust: '@app let app = app(shelf);\n@bind // TcpListener::bind, serve, connect\n@req let req = Request::post(path).body(..);\n@shot let res = app.oneshot(req).await?;\n@ass assert_eq!(res.status(), 201);' },
    frames(p) {
      const net = p.way === 'net', id = +p.id, d = +p.days, fr = [], S = o => fr.push({ net, ...o });
      S({ st: 0, line: 'app', say: 'The test builds the service with app(). It is a value like any other.', calc: 'app: Router' });
      if (net) S({ st: 0, port: true, line: 'bind', say: 'A port is opened, a server task is started, and a client connects to it.', calc: 'port, task, client' });
      S({ st: 1, port: net, line: 'req', say: `The request is built: book ${id}, ${pl(d, 'day')}.`, calc: `POST /books/${id}/loans` });
      const code = d < 1 || d > 28 ? 422 : id !== 1 ? 404 : 201;
      S({ st: 2, port: net, line: 'shot', say: `${net ? 'The bytes travel through the port, and then the' : 'The'} router finds the route and the extractors read path and body.`, calc: `id = ${id}, days = ${d}` });
      S({ st: 3, port: net, code, line: 'shot', say: code === 422 ? `The handler refuses ${pl(d, 'day')}.` : code === 404 ? 'The handler finds no such book.' : 'The handler takes the copy off the shelf.', calc: String(code) });
      S({ st: 4, port: net, code, line: 'ass', say: `The test looks at the response. ${code === 201 ? 'It is the 201 it wanted.' : `It wanted 201 and got ${code}, so it is red. For this request that is the wrong expectation.`}`, calc: `${code} ${code === 201 ? '= 201 ✓' : '≠ 201 ✗'}` });
      return fr;
    },
    paint(z, f) {
      cell(z, 8, 14, 110, 70, 'the test', f.st === 1 || f.st === 4 ? 'cv' : '', { on: f.st === 1 || f.st === 4 });
      cell(z, 145, 14, 110, 70, 'port 3000', f.port ? 'orange' : '', { dash: f.port ? undefined : [4, 3], sub: f.port ? 'open' : 'not used' });
      cell(z, 282, 14, 110, 70, 'router', f.st >= 2 ? 'cv' : '', { on: f.st === 2, sub: 'and layers' });
      cell(z, 282, 124, 110, 70, 'handler', f.st >= 3 ? 'cv' : '', { on: f.st === 3 }); if (f.st >= 2) arrow(z, 337, 86, 337, 120, 'cv');
      if (f.st >= 1) arrow(z, 120, 49, 142, 49, 'cv'); if (f.st >= 2) arrow(z, 257, 49, 279, 49, 'cv');
      cell(z, 8, 124, 247, 70, f.code ? 'status ' + f.code : 'no response yet', f.code ? (f.code < 400 ? 'green' : 'red') : '', { on: !!f.code }); if (f.code) arrow(z, 280, 159, 258, 159, 'cv');
      cell(z, 8, 222, 384, 52, f.st < 4 ? 'not checked yet' : f.code === 201 ? 'the test is green' : 'the test is red', f.st < 4 ? '' : f.code === 201 ? 'green' : 'red', { on: f.st === 4 });
    }
  });

  CW.trace('axvcases', {
    title: 'Mistakes live at the edges',
    sub: 'A loan may last from 1 to 28 days. Somebody has written the check wrongly. Choose the mistake and the days you test.',
    ask: 'A fence has a hole. Do you look in the middle of the meadow or along the fence?',
    rule: 'TEST THE LAST GOOD AND THE FIRST BAD VALUE',
    take: f => last(f).hits ? 'The case beside the border found it. The ones in the middle were green with and without the mistake.' : last(f).bug === 'ok' ? 'The check is right, and all cases agree.' : 'All green, and the mistake is still there. More cases from the middle would not have helped.',
    W: 400, H: 290,
    params: [
      { k: 'bug', label: 'The check in the code', type: 'select', v: 'lt', opts: [['ok', '1 <= days && days <= 28'], ['lt', '1 <= days && days < 28'], ['zero', '0 <= days && days <= 28'], ['none', '1 <= days']] },
      { k: 'set', label: 'Tested days', type: 'select', v: 'mid', opts: [['mid', '7, 14, 21'], ['edge', '0, 1, 28, 29']] }
    ],
    tips: [{ t: 'Three cases from the middle.', set: { bug: 'lt', set: 'mid' }, play: true }, { t: 'The same mistake, tested at the edges.', set: { bug: 'lt', set: 'edge' }, play: true }, { t: 'No upper limit at all.', set: { bug: 'none', set: 'edge' }, play: true }],
    code: { rust: '@c let cases = [(28, 201), (29, 422), ...];\n@go for (days, want) in cases {\n@go     let got = post(&app, days).await;\n@eq     if got != want { wrong.push(...) }\n@end assert!(wrong.is_empty());' },
    frames(p) {
      const days = p.set === 'mid' ? [7, 14, 21] : [0, 1, 28, 29], ok = d => d >= 1 && d <= 28, code = { ok, lt: d => d >= 1 && d < 28, zero: d => d >= 0 && d <= 28, none: d => d >= 1 }[p.bug], res = [], fr = [];
      const S = o => fr.push({ days, res: res.slice(), bug: p.bug, hits: res.filter(r => !r.ok).length, ...o });
      S({ line: 'c', say: `There are ${days.length} cases. For each one we know what should happen.`, calc: `cases: ${days.length}` });
      days.forEach((d, i) => { const w = ok(d) ? 201 : 422, g = code(d) ? 201 : 422; res.push({ g, w, ok: g === w }); S({ at: i, line: ['go', 'eq'], say: `${pl(d, 'day')}: wanted ${w}, got ${g}.${g === w ? '' : ' That is the mistake.'}`, calc: `${d}: ${g} ${g === w ? '= ' + w + ' ✓' : '≠ ' + w + ' ✗'}` }); });
      const h = res.filter(r => !r.ok).length;
      S({ end: true, line: 'end', say: h ? `${pl(h, 'case is', 'cases are')} wrong, so the test is red and names the days.` : 'No case is wrong, so the test is green.', calc: `wrong: ${h}` });
      return fr;
    },
    paint(z, f) {
      t(z, 'days', 8, 14, { b: true, c: 'ink2' });
      const n = f.days.length, w = (384 - 8 * (n - 1)) / n;
      f.days.forEach((d, i) => { const r = f.res[i], x = 8 + i * (w + 8); cell(z, x, 26, w, 52, d, 'cv', { on: f.at === i }); cell(z, x, 90, w, 72, r ? r.g : '', r ? (r.ok ? 'green' : 'red') : '', { on: f.at === i, sub: r ? 'wanted ' + r.w : undefined, dash: r ? undefined : [4, 3] }); });
      cell(z, 8, 196, 384, 70, f.end ? (f.hits ? 'the test is red' : 'the test is green') : 'the test is running', f.end ? (f.hits ? 'red' : 'green') : '', { on: f.end, sub: f.end && !f.hits && f.bug !== 'ok' ? 'and the check is wrong' : undefined });
    }
  });

  CW.trace('axviso', {
    title: 'One database for all tests, or one for each',
    sub: 'Two tests run at the same time. Each one adds books and then counts them. Choose whether they share a database.',
    ask: 'Two cooks season the same pot, each after his own recipe. How does the soup taste?',
    rule: 'EACH TEST STARTS WITH ITS OWN CLEAN DATABASE',
    take: f => last(f).bad ? 'Nothing is wrong with the service. The tests disturbed each other, and tomorrow the order may be another one.' : 'Neither test could see the other, in whatever order the steps came.',
    W: 400, H: 290,
    params: [
      { k: 'own', label: 'Each test has its own database', type: 'check', v: false },
      { k: 'a', label: 'Books of test A', type: 'range', v: 2, min: 1, max: 4 },
      { k: 'b', label: 'Books of test B', type: 'range', v: 1, min: 1, max: 4 },
      { k: 'ord', label: 'The order', type: 'select', v: 'mix', opts: [['mix', 'steps mixed'], ['seq', 'A first, then B']] }
    ],
    tips: [{ t: 'Shared, with mixed steps.', set: { own: false, ord: 'mix' }, play: true }, { t: 'Shared, one after the other: B still fails.', set: { own: false, ord: 'seq' }, play: true }, { t: 'A database for each.', set: { own: true, ord: 'mix' }, play: true }],
    code: { rust: '@new #[sqlx::test] // a new database\n@ins INSERT INTO books ...\n@cnt let n = SELECT count(*) FROM books;\n@cnt assert_eq!(n, mine);\n@del // green: the database is dropped' },
    frames(p) {
      const own = yes(p.own), N = [+p.a, +p.b], db = [0, 0], res = [null, null], fr = [], ix = i => own ? i : 0, nm = 'AB';
      const S = o => fr.push({ own, db: db.slice(), res: res.slice(), ...o });
      S({ line: own ? 'new' : undefined, say: own ? 'sqlx makes a new database for each test and runs the migrations in it.' : 'Both tests use the database library_test. It is empty.', calc: own ? 'databases: 2' : 'databases: 1' });
      const ins = i => { db[ix(i)] += N[i]; S({ at: i, line: 'ins', say: `Test ${nm[i]} adds ${pl(N[i], 'book')}.`, calc: `${own ? 'database ' + nm[i] : 'library_test'}: ${db[ix(i)]}` }); };
      const cnt = i => { const g = db[ix(i)]; res[i] = g === N[i]; S({ at: i, line: 'cnt', bad: res.includes(false), say: `Test ${nm[i]} counts ${g} and wanted ${N[i]}.${g === N[i] ? ' Green.' : ' Red, although the service did nothing wrong.'}`, calc: `${g} ${g === N[i] ? '=' : '≠'} ${N[i]} ${g === N[i] ? '✓' : '✗'}` }); };
      (p.ord === 'mix' ? [[ins, 0], [ins, 1], [cnt, 0], [cnt, 1]] : [[ins, 0], [cnt, 0], [ins, 1], [cnt, 1]]).forEach(([f, i]) => f(i));
      return fr;
    },
    paint(z, f) {
      [0, 1].forEach(i => { const r = f.res[i]; cell(z, 8 + i * 198, 14, 186, 70, 'test ' + 'AB'[i], r === null ? 'cv' : r ? 'green' : 'red', { on: f.at === i, sub: r === null ? undefined : r ? 'green' : 'red' }); });
      if (f.own) [0, 1].forEach(i => { cell(z, 8 + i * 198, 140, 186, 80, pl(f.db[i], 'book'), 'orange', { sub: 'database ' + 'AB'[i], on: f.at === i }); if (f.at === i) arrow(z, 101 + i * 198, 88, 101 + i * 198, 136, 'cv'); });
      else { cell(z, 60, 140, 280, 80, pl(f.db[0], 'book'), 'orange', { sub: 'library_test', on: f.at !== undefined }); if (f.at !== undefined) arrow(z, 101 + f.at * 198, 88, 150 + f.at * 100, 136, 'cv'); }
      t(z, f.own ? 'nothing is shared' : 'everything is shared', 200, 252, { b: true, c: 'ink2', a: 'center' });
    }
  });

  CW.trace('axvclock', {
    title: 'A clock that the test can turn',
    sub: 'A call fails some times, and the program waits longer after each failure. Compare the time inside the program with the time on your wall.',
    ask: 'In a film ten years pass between two scenes. How long did you sit in the cinema?',
    rule: 'WHEN EVERYBODY SLEEPS, JUMP TO THE NEXT ALARM',
    take: f => last(f).paused ? 'The program believes that all these seconds have passed. The test took no time and gives the same result every day.' : 'The test is right and slow. With a hundred tests like this nobody will run them.',
    W: 400, H: 290,
    params: [
      { k: 'fail', label: 'Failures before it works', type: 'range', v: 3, min: 0, max: 5 },
      { k: 'first', label: 'First pause, seconds', type: 'range', v: 1, min: 1, max: 5 },
      { k: 'paused', label: 'start_paused = true', type: 'check', v: true }
    ],
    tips: [{ t: 'Three failures with a stopped clock.', set: { fail: 3, first: 1, paused: true }, play: true }, { t: 'The same with the real clock.', set: { fail: 3, first: 1, paused: false }, play: true }, { t: 'Five failures, first pause 5 seconds.', set: { fail: 5, first: 5, paused: true }, play: true }],
    code: { rust: '@t #[tokio::test(start_paused = true)]\n@call if let Ok(v) = f().await { return v }\n@sleep tokio::time::sleep(pause).await;\n@dbl pause *= 2;' },
    frames(p) {
      const n = +p.fail, paused = yes(p.paused), fr = [], tries = []; let now = 0, pause = +p.first;
      const S = o => fr.push({ now, wall: paused ? 0 : now, paused, tries: tries.slice(), ...o });
      S({ line: 't', say: paused ? 'The test starts with a stopped clock.' : 'The test uses the normal clock.', calc: '0 s' });
      for (let i = 0; i <= n; i++) {
        const ok = i === n; tries.push([now, ok]);
        S({ at: i, line: 'call', say: `Attempt ${i + 1} at second ${now}: ${ok ? 'it works.' : 'it fails.'}`, calc: `second ${now} ${ok ? '✓' : '✗'}` });
        if (ok) break;
        now += pause; S({ line: ['sleep', 'dbl'], say: `The program sleeps for ${pl(pause, 'second')}.${paused ? ' Nobody else has work, so Tokio turns the clock forward at once.' : ' The test sleeps too.'}`, calc: `${now - pause} + ${pause} = ${now} s` }); pause *= 2;
      }
      return fr;
    },
    paint(z, f) {
      cell(z, 8, 14, 186, 78, f.now + ' s', 'cv', { sub: 'inside the program', on: true }); cell(z, 206, 14, 186, 78, f.wall + ' s', f.wall ? 'red' : 'green', { sub: 'on your wall', on: true });
      t(z, 'attempts, with their second', 8, 120, { b: true, c: 'ink2' });
      for (let i = 0; i < 6; i++) { const a = f.tries[i]; cell(z, 8 + i * 65, 134, 59, 60, a ? a[0] : '', a ? (a[1] ? 'green' : 'orange') : '', { on: f.at === i, dash: a ? undefined : [4, 3], sub: a ? (a[1] ? 'works' : 'fails') : undefined }); }
      cell(z, 8, 224, 384, 50, f.paused ? 'the clock is turned by Tokio' : 'the clock runs by itself', '');
    }
  });
})();

/* ================================================================ A.5 production */
(() => {
  const { t, cell, last, pl, yes } = AXV;

  CW.trace('axvtrace', {
    title: 'Where did the time go',
    sub: 'One request asks for a page with loans. Choose how long each part takes and how the book titles are fetched, then read the spans.',
    ask: 'Your parcel took nine days. Would you like to know on which table it lay for seven of them?',
    rule: 'A TRACE SHOWS THE PARTS, A LOG LINE ONLY THE SUM',
    take: f => { const l = last(f); return `The longest part is ${l.big}, with ${l.bigMs} of ${l.total} ms. Work on that one first.`; },
    W: 400, H: 290,
    params: [
      { k: 'auth', label: 'Check the session, ms', type: 'range', v: 5, min: 1, max: 40 },
      { k: 'n', label: 'Loans on the page', type: 'range', v: 6, min: 1, max: 8 },
      { k: 'q', label: 'One query, ms', type: 'range', v: 10, min: 2, max: 30 },
      { k: 'one', label: 'All titles in one query', type: 'check', v: false }
    ],
    tips: [{ t: 'A query for each title.', set: { auth: 5, n: 6, q: 10, one: false }, play: true }, { t: 'All titles at once.', set: { auth: 5, n: 6, q: 10, one: true }, play: true }, { t: 'A slow session check.', set: { auth: 40, n: 2, q: 5, one: true }, play: true }],
    code: { rust: '@req info_span!("request", method, route)\n@auth #[instrument] async fn session(..)\n@list #[instrument] async fn loans(..)\n@tit #[instrument] async fn title(id)\n@done info!(ms, "done"); // one line' },
    frames(p) {
      const spans = [], fr = []; let now = 0; const add = (name, ms, k) => { spans.push({ name, from: now, ms, k }); now += ms; };
      const n = +p.n, q = +p.q; add('session', +p.auth, 'auth'); add('loans', q, 'list'); if (yes(p.one)) add('titles', q, 'tit'); else for (let i = 0; i < n; i++) add('title ' + (i + 1), q, 'tit');
      const total = now, sum = k => spans.filter(s => s.k === k).reduce((a, s) => a + s.ms, 0), parts = [['the session', sum('auth')], ['the list of loans', sum('list')], [yes(p.one) ? 'the query for all titles' : 'the titles together', sum('tit')]].sort((a, b) => b[1] - a[1]);
      const S = o => fr.push({ total, spans, big: parts[0][0], bigMs: parts[0][1], ...o });
      S({ upto: 0, line: 'req', say: 'The request arrives and the outer span begins.', calc: '0 ms' });
      spans.forEach((s, i) => S({ upto: i + 1, line: s.k, say: `The span ${s.name} runs from ${s.from} to ${s.from + s.ms} ms.`, calc: `${s.from} + ${s.ms} = ${s.from + s.ms} ms` }));
      S({ upto: spans.length, end: true, line: 'done', say: `The answer is ready after ${total} ms. The log line says only this number.`, calc: `total ${total} ms` });
      return fr;
    },
    paint(z, f) {
      const X = ms => 90 + 302 * ms / f.total, row = (y, name, a, b, c, on) => { t(z, name, 8, y + 10, { c: 'ink2' }); cell(z, X(a), y, Math.max(6, X(b) - X(a)), 20, '', c, { on }); };
      const now = f.upto ? f.spans[f.upto - 1].from + f.spans[f.upto - 1].ms : 0;
      row(10, 'request', 0, Math.max(1, now), 'cv', f.end);
      f.spans.slice(0, f.upto).forEach((s, i) => row(34 + i * 21, s.name, s.from, s.from + s.ms, s.k === 'tit' ? 'orange' : 'green', i === f.upto - 1 && !f.end));
      cell(z, 8, 250, 384, 34, f.end ? f.total + ' ms in all' : now + ' ms so far', f.end ? 'cv' : '', { on: f.end });
    }
  });

  CW.trace('axvhist', {
    title: 'The average hides the slow ones',
    sub: 'A hundred requests come in. Most are fast. Choose how many are slow and how slow they are.',
    ask: 'One guest has eaten two chickens and the other none. On average everybody had one. Who is hungry?',
    rule: 'LOOK AT THE SLOWEST PERCENT, NOT AT THE MEAN',
    take: f => { const l = last(f); return `The mean is ${l.mean} ms. But ${pl(l.slow, 'visitor')} of 100 waited ${l.ms} ms, and the mean does not tell you.`; },
    W: 400, H: 290,
    params: [
      { k: 'slow', label: 'Slow ones of 100', type: 'range', v: 5, min: 0, max: 40 },
      { k: 'ms', label: 'A slow one takes, ms', type: 'range', v: 900, min: 100, max: 3000, step: 100 },
      { k: 'p', label: 'Percentile', type: 'select', v: '99', opts: [['50', 'p50'], ['90', 'p90'], ['95', 'p95'], ['99', 'p99']] }
    ],
    tips: [{ t: 'Five slow ones, and p99.', set: { slow: 5, ms: 900, p: '99' }, play: true }, { t: 'The same with p50.', set: { slow: 5, ms: 900, p: '50' }, play: true }, { t: 'Twenty very slow ones.', set: { slow: 20, ms: 3000, p: '90' }, play: true }],
    code: { rust: '@rec histogram!("http_seconds").record(t);\n@buc // buckets: 0.05, 0.25, 1.0, more\n@mean // mean = sum / count\n@pct // p99: 99 of 100 were not slower' },
    frames(p) {
      const slow = +p.slow, ms = +p.ms, q = +p.p, fast = 20, b = [0, 0, 0, 0], fr = [], idx = v => v <= 50 ? 0 : v <= 250 ? 1 : v <= 1000 ? 2 : 3;
      const mean = Math.round(((100 - slow) * fast + slow * ms) / 100), S = o => fr.push({ slow, ms, mean, b: b.slice(), ...o });
      S({ line: 'rec', say: 'Each request writes down its time when it ends.', calc: '0 requests' });
      b[0] += 100 - slow; S({ at: 0, line: 'buc', say: `${pl(100 - slow, 'request')} took ${fast} ms and ${100 - slow === 1 ? 'falls' : 'fall'} into the first bucket.`, calc: `${100 - slow} × ${fast} ms` });
      if (slow) { b[idx(ms)] += slow; S({ at: idx(ms), line: 'buc', say: `${pl(slow, 'request')} took ${ms} ms.`, calc: `${slow} × ${ms} ms` }); }
      S({ show: 'mean ' + mean + ' ms', line: 'mean', say: `The mean is ${mean} ms.`, calc: `(${100 - slow} × ${fast} + ${slow} × ${ms}) / 100 = ${mean}` });
      const v = q <= 100 - slow ? fast : ms;
      S({ show: `p${q} = ${v} ms`, hot: v !== fast, line: 'pct', say: `Sorted by time, number ${q} of 100 took ${v} ms. So p${q} is ${v} ms.`, calc: `${100 - slow} fast, number ${q} → ${v} ms` });
      return fr;
    },
    paint(z, f) {
      ['to 50 ms', 'to 250 ms', 'to 1 s', 'more'].forEach((n, i) => { const x = 8 + i * 97, h = 130 * f.b[i] / 100; cell(z, x, 12, 91, 134, '', '', { dash: [4, 3] }); if (h) cell(z, x, 12 + 134 - Math.max(4, h), 91, Math.max(4, h), '', i ? 'orange' : 'green', { on: f.at === i }); t(z, String(f.b[i]), x + 45, 162, { b: true, a: 'center' }); t(z, n, x + 45, 182, { a: 'center', c: 'ink2' }); });
      cell(z, 8, 212, 384, 60, f.show || 'no number yet', f.show ? (f.hot ? 'red' : 'cv') : '', { on: !!f.show });
    }
  });

  CW.trace('axvqueue', {
    title: 'Jobs in a table, workers that do not collide',
    sub: 'Each job takes one second. A job that fails is tried again after 2 seconds, and after 3 attempts it is put aside.',
    ask: 'Three people wash dishes from the same pile. How do they avoid grabbing the same plate?',
    rule: 'LOCK ONE, SKIP WHAT IS LOCKED',
    take: f => last(f).dead ? 'The broken job did not stop the others. It waits as dead, until a person looks at it.' : 'No job was done twice at the same time, and none was forgotten.',
    W: 400, H: 290,
    params: [
      { k: 'jobs', label: 'Jobs', type: 'range', v: 5, min: 1, max: 6 },
      { k: 'w', label: 'Workers', type: 'range', v: 2, min: 1, max: 3 },
      { k: 'bad', label: 'Job 1 fails', type: 'select', v: 'always', opts: [['no', 'never'], ['once', 'once'], ['always', 'always']] }
    ],
    tips: [{ t: 'Two workers, one hopeless job.', set: { jobs: 5, w: 2, bad: 'always' }, play: true }, { t: 'It works at the second attempt.', set: { jobs: 5, w: 2, bad: 'once' }, play: true }, { t: 'A single worker.', set: { jobs: 6, w: 1, bad: 'no' }, play: true }],
    code: { rust: '@get SELECT ... WHERE run_at <= now()\n@get   LIMIT 1 FOR UPDATE SKIP LOCKED\n@ok state = \'done\'\n@err attempts + 1, run_at = later\n@dead state = \'dead\' after 3 attempts' },
    frames(p) {
      const J = Array.from({ length: +p.jobs }, (_, i) => ({ s: 'waiting', at: 0, n: 0, i })), w = +p.w, fr = []; let now = 0;
      const S = o => fr.push({ now, w, j: J.map(x => ({ ...x })), hold: [], dead: J.some(x => x.s === 'dead'), ...o });
      S({ say: `${pl(J.length, 'job')} ${J.length === 1 ? 'waits' : 'wait'} in the table.`, calc: `waiting: ${J.length}` });
      while (J.some(x => x.s === 'waiting') && now < 20) {
        const take = J.filter(x => x.s === 'waiting' && x.at <= now).sort((a, b) => a.at - b.at || a.i - b.i).slice(0, w);
        if (!take.length) { now++; continue; }
        S({ hold: take.map(x => x.i), line: 'get', say: `Second ${now}: ${take.map((x, k) => `worker ${k + 1} locks job ${x.i + 1}`).join(', ')}.`, calc: `locked: ${take.map(x => x.i + 1).join(', ')}` });
        now++; const msg = [], ln = new Set();
        take.forEach(x => { x.n++; const bad = x.i === 0 && (p.bad === 'always' || (p.bad === 'once' && x.n === 1)); if (!bad) { x.s = 'done'; ln.add('ok'); msg.push(`job ${x.i + 1} is done`); } else if (x.n >= 3) { x.s = 'dead'; ln.add('dead'); msg.push(`job ${x.i + 1} failed for the third time and is dead`); } else { x.at = now + 2; ln.add('err'); msg.push(`job ${x.i + 1} failed and waits until second ${x.at}`); } });
        S({ line: [...ln], say: `Second ${now}: ${msg.join(', ')}.`, calc: `done: ${J.filter(x => x.s === 'done').length} of ${J.length}` });
      }
      return fr;
    },
    paint(z, f) {
      t(z, 'the table jobs', 8, 14, { b: true, c: 'ink2' }); t(z, 'second ' + f.now, 392, 14, { a: 'right', b: true });
      f.j.forEach((x, i) => { const h = f.hold.includes(i); cell(z, 8 + (i % 3) * 130, 28 + Math.floor(i / 3) * 70, 124, 62, 'job ' + (i + 1), h ? 'cv' : x.s === 'done' ? 'green' : x.s === 'dead' ? 'red' : '', { on: h, sub: h ? 'locked' : x.s === 'waiting' && x.at > f.now ? 'again at ' + x.at : x.s }); });
      t(z, 'the workers', 8, 188, { b: true, c: 'ink2' });
      const W = (384 - 6 * (f.w - 1)) / f.w;
      for (let k = 0; k < f.w; k++) { const h = f.hold[k]; cell(z, 8 + k * (W + 6), 202, W, 66, 'worker ' + (k + 1), h === undefined ? '' : 'cv', { on: h !== undefined, sub: h === undefined ? 'free' : 'has job ' + (h + 1) }); }
    }
  });

  CW.trace('axvstop', {
    title: 'How to leave without dropping anybody',
    sub: 'The server is asked to stop at second 0. One long request is running. The load balancer looks at /ready every 2 seconds, and a visitor comes in at second 1.',
    ask: 'A shop closes at six. What happens to the people who are still inside, and to the one with a hand on the door?',
    rule: 'SAY IT, WAIT, CLOSE THE DOOR, FINISH, LEAVE',
    take: f => last(f).lost ? `${pl(last(f).lost, 'visitor')} got an error during a release that was meant to be harmless.` : 'Nobody noticed that the server was replaced.',
    W: 400, H: 290,
    params: [
      { k: 'how', label: 'The program', type: 'select', v: 'good', opts: [['good', 'waits, then closes'], ['fast', 'closes at once, finishes requests'], ['none', 'does not listen to SIGTERM']] },
      { k: 'len', label: 'The request needs, s', type: 'range', v: 5, min: 1, max: 14 },
      { k: 'max', label: 'Patience of the platform, s', type: 'range', v: 10, min: 4, max: 15 }
    ],
    tips: [{ t: 'The polite way.', set: { how: 'good', len: 5, max: 10 }, play: true }, { t: 'The door closes at once.', set: { how: 'fast', len: 5, max: 10 }, play: true }, { t: 'A request that is longer than the patience.', set: { how: 'good', len: 14, max: 10 }, play: true }, { t: 'No handler for the signal.', set: { how: 'none', len: 5, max: 10 }, play: true }],
    code: { rust: '@sig term.recv().await; // SIGTERM\n@rdy leaving.store(true) // /ready: 503\n@wait sleep(notice).await;\n@close // graceful shutdown: no new ones\n@bye server.await; tasks.wait().await;' },
    frames(p) {
      const len = +p.len, max = +p.max, fr = []; let lost = 0; const S = o => fr.push({ lost, max, len, door: 'open', req: 'running', newc: 'on the way', ...o });
      S({ now: 0, line: 'sig', say: 'The platform sends SIGTERM and starts to count.', calc: `patience: ${max} s` });
      if (p.how === 'none') { lost = 2; S({ now: 0, door: 'gone', req: 'cut off', newc: 'refused', line: 'sig', say: 'The program does not handle the signal, so it ends at once. The running request is cut off, and the next visitor finds nobody.', calc: 'lost: 2' }); return fr; }
      let door = 'open';
      if (p.how === 'good') { S({ now: 0, line: 'rdy', say: 'The address /ready now says 503. The program goes on answering.', calc: '/ready: 503' }); S({ now: 1, newc: 'answered', line: 'wait', say: 'The load balancer does not know yet and sends a visitor. He is served.', calc: 'second 1: 200' }); S({ now: 3, newc: 'answered', door: 'closed', line: 'close', say: 'By now the load balancer has looked and sends nobody any more. The door closes.', calc: 'waited 3 s' }); }
      else { S({ now: 0, door: 'closed', line: 'close', say: 'The door closes at once. The running request may finish.', calc: 'no new ones' }); lost = 1; S({ now: 1, door: 'closed', newc: 'refused', line: 'close', say: 'The load balancer does not know yet and sends a visitor. He gets an error.', calc: 'lost: 1' }); }
      door = 'closed'; const newc = p.how === 'good' ? 'answered' : 'refused';
      if (len > max) { lost++; S({ now: max, door: 'gone', req: 'cut off', newc, line: 'bye', say: `At second ${max} the patience ends, and the platform sends SIGKILL. The request needed ${len} seconds.`, calc: `${len} > ${max} ✗` }); }
      else { const e = Math.max(len, p.how === 'good' ? 3 : 1); S({ now: e, door: 'gone', req: 'answered', newc, line: 'bye', say: `The long request is answered at second ${len}. The program ends by itself.`, calc: `${e} ≤ ${max} ✓` }); }
      return fr;
    },
    paint(z, f) {
      cell(z, 8, 14, 384, 60, f.door === 'open' ? 'the door is open' : f.door === 'closed' ? 'no new visitors' : 'the program has ended', f.door === 'open' ? 'green' : f.door === 'closed' ? 'orange' : '', { on: true });
      cell(z, 8, 92, 186, 74, 'the long request', f.req === 'cut off' ? 'red' : f.req === 'answered' ? 'green' : 'cv', { sub: f.req }); cell(z, 206, 92, 186, 74, 'the next visitor', f.newc === 'refused' ? 'red' : f.newc === 'answered' ? 'green' : '', { sub: f.newc });
      cell(z, 8, 194, 384, 30, '', ''); cell(z, 8, 194, Math.max(8, 384 * Math.min(1, f.now / f.max)), 30, '', 'orange', { on: true });
      t(z, `second ${f.now} of ${f.max}`, 200, 250, { b: true, a: 'center' });
    }
  });

  CW.trace('axvshed', {
    title: 'Too many visitors at once',
    sub: 'All requests arrive together. A place works on one request at a time. Choose how many may wait, and how long a visitor stays.',
    ask: 'A queue of two hours stands in front of a small ice cream shop. What would an honest sign say?',
    rule: 'SAY NO EARLY, OR WORK FOR PEOPLE WHO HAVE LEFT',
    take: f => last(f).waste ? `${pl(last(f).waste, 'answer')} ${last(f).waste === 1 ? 'was' : 'were'} made for somebody who had already left. That work was wasted.` : 'Everybody who was let in got an answer in time, and the others knew at once.',
    W: 400, H: 290,
    params: [
      { k: 'n', label: 'Requests', type: 'range', v: 40, min: 4, max: 80, step: 4 },
      { k: 'c', label: 'Places at work', type: 'range', v: 4, min: 1, max: 8 },
      { k: 'lim', label: 'May be inside', type: 'select', v: 'all', opts: [['all', 'everybody'], ['12', '12'], ['24', '24']] },
      { k: 'pat', label: 'Patience, ms', type: 'range', v: 1000, min: 200, max: 3000, step: 200 }
    ],
    tips: [{ t: 'Everybody may come in.', set: { n: 40, c: 4, lim: 'all', pat: 1000 }, play: true }, { t: 'Only 12 inside.', set: { n: 40, c: 4, lim: '12', pat: 1000 }, play: true }, { t: 'Twice as many places.', set: { n: 40, c: 8, lim: 'all', pat: 1000 }, play: true }],
    code: { rust: '@shed .layer(LoadShedLayer::new())\n@lim .layer(GlobalConcurrencyLimitLayer\n@lim     ::new(inside))\n@run let _place = places.acquire().await;\n@run query().await // 200 ms' },
    frames(p) {
      const n = +p.n, c = +p.c, ins = p.lim === 'all' ? n : Math.min(n, +p.lim), pat = +p.pat, no = n - ins, fr = []; let ok = 0, waste = 0;
      const S = o => fr.push({ n, c, no, ok, waste, inn: ins, ...o });
      S({ now: 0, no: 0, inn: n, line: 'shed', say: `${n} requests arrive at the same moment. ${pl(c, 'place')} can work.`, calc: `${n} requests` });
      if (no) S({ now: 0, line: ['shed', 'lim'], say: `${ins} may come in. ${no} get 503 at once and can try again later.`, calc: `${n} − ${ins} = ${no} × 503` });
      const r = Math.ceil(ins / c);
      for (let i = 1; i <= r; i++) { const k = Math.min(c, ins - (i - 1) * c), t1 = i * 200; if (t1 <= pat) ok += k; else waste += k; if (i <= 2 || i === r || i % Math.ceil(r / 5) === 0) S({ now: t1, inn: ins - ok - waste, line: 'run', say: `After ${t1} ms ${pl(ok + waste, 'request')} ${ok + waste === 1 ? 'is' : 'are'} finished.${t1 > pat ? ` The visitors left after ${pat} ms.` : ''}`, calc: `${t1} ms: in time ${ok}, too late ${waste}` }); }
      return fr;
    },
    paint(z, f) {
      const bar = (y, name, v, c) => { t(z, name, 8, y + 18, { c: 'ink2' }); cell(z, 130, y, 262, 36, '', '', { dash: [4, 3] }); if (v) cell(z, 130, y, Math.max(10, 262 * v / f.n), 36, '', c, { on: true }); t(z, String(v), 384, y + 18, { a: 'right', b: true }); };
      bar(12, 'inside, waiting', f.inn, 'cv'); bar(58, 'answered in time', f.ok, 'green'); bar(104, 'answered too late', f.waste, 'red'); bar(150, 'told no at once', f.no, 'orange');
      cell(z, 8, 212, 384, 60, f.now + ' ms', '', { on: true });
    }
  });
})();
