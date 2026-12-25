/* ===== Interactive animations for the Spring Boot chapters on validation, data, migrations and security =====
   Loaded after assets/springviz.js, which also brings the styles (sv-...).
   <div class="viz" data-viz="jcascade"></div>   an order with an address and lines: which boxes does the validator open
   <div class="viz" data-viz="jgroups"></div>    validation groups: a rule counts only if its group was asked for
   <div class="viz" data-viz="jadvice"></div>    which @ExceptionHandler answers an exception: the closest type
   <div class="viz" data-viz="jctx"></div>       the persistence context: one entity, its snapshot, and the update at the commit
   <div class="viz" data-viz="jnplus"></div>     N+1: how many statements four ways of loading need, and what the network makes of it
   <div class="viz" data-viz="jtx"></div>        @Transactional: which rows stay after a failure, for each kind of exception and call
   <div class="viz" data-viz="jrace"></div>      two writers and one row: lost update, version, one atomic update
   <div class="viz" data-viz="jpool"></div>      guests and a small connection pool, with the slow call inside or outside the transaction
   <div class="viz" data-viz="jflyway"></div>    files in the jar against the history table: run, skip or refuse
   <div class="viz" data-viz="jexpand"></div>    old and new copies at the same time while a column changes its name
   <div class="viz" data-viz="jlock"></div>      the queue in front of a table when an ALTER TABLE has to wait
   <div class="viz" data-viz="jfill"></div>      filling a column at once or in packets, and how long others wait
   The words around each animation (question, rule, takeaway) are in assets/why/java.js. */
(() => {
  const K = VIZ.kit, W = VIZ.widgets, esc = K.esc, $ = K.$;
  const row = (label, inner) => `<div class="vz-row"><span class="jv-lbl">${label}</span>${inner}</div>`;
  const msg = (b, f, n, m) => { $('.vz-msg', b).innerHTML = f ? `<b>Step ${f} of ${n}.</b> ${m}` : m; };
  const chips = (name, items) => `<div class="sv-chips" data-chips="${name}">${items.map(([k, t, on]) => `<button type="button" class="sv-chip${on ? ' on' : ''}" data-c="${k}" aria-pressed="${on ? 'true' : 'false'}">${t}</button>`).join('')}</div>`;
  const wireChips = (b, name, cb) => $(`[data-chips="${name}"]`, b).addEventListener('click', e => {
    const c = e.target.closest('button'); if (!c) return;
    const on = !c.classList.contains('on'); c.classList.toggle('on', on); c.setAttribute('aria-pressed', on ? 'true' : 'false'); cb();
  });
  const isOn = (b, name, k) => !!$(`[data-chips="${name}"] [data-c="${k}"].on`, b);
  const FOOT = '<div class="vz-msg" aria-live="polite"></div><div class="vz-p"></div>';
  const inp = (k, v, label, w = 90) => `<input class="jv-in" data-in="${k}" value="${esc(String(v))}" aria-label="${label}" style="width:${w}px;max-width:100%">`;
  const sel = (k, label, items, v) => `<select class="sv-sel" data-in="${k}" aria-label="${label}" style="max-width:100%;min-width:0">${items.map(([a, t]) => `<option value="${esc(a)}"${a === v ? ' selected' : ''}>${esc(t)}</option>`).join('')}</select>`;
  const val = (b, k) => $(`[data-in="${k}"]`, b).value.trim();
  const int = (b, k, lo, hi, d) => { const n = Math.round(+val(b, k)); return Number.isFinite(n) && val(b, k) !== '' ? Math.max(lo, Math.min(hi, n)) : d; };
  const watch = (b, build) => b.querySelectorAll('[data-in]').forEach(i => i.addEventListener(i.tagName === 'SELECT' ? 'change' : 'input', build));
  const li = (cls, head, small) => `<li class="${cls}"><b>${head}</b>${small ? `<small>${small}</small>` : ''}</li>`;
  const list = (b, q, html, empty) => { $(`[data-${q}]`, b).innerHTML = html || li('dim', empty); };
  const many = (n, one, more) => `${n} ${n === 1 ? one : more || one + 's'}`;

  /* ---------- jcascade: the officer and the boxes in the crate ---------- */
  W.jcascade = el => {
    const b = K.shell(el, 'Which boxes does the validator open', 'Switch the inner @Valid words on and off, change the order, then press Play. Green rules were checked and hold, red ones are broken, grey ones were never read.');
    b.innerHTML = `${row('In OrderRequest', chips('v', [['addr', '@Valid Address address', 1], ['line', 'List&lt;@Valid Line&gt; lines', 1]]))}
      ${row('PIN', inp('pin', '0560', 'PIN'))}
      ${row('Line 1', inp('d1', 'Idli', 'Dish of line 1') + ' ' + inp('q1', 2, 'Quantity of line 1', 60))}
      ${row('Line 2', inp('d2', '', 'Dish of line 2') + ' ' + inp('q2', 0, 'Quantity of line 2', 60))}
      <ul class="sv-list" data-list></ul>
      <p style="margin:6px 0"><span class="jv-res yes" data-read>0 rules read</span> <span class="jv-res no" data-found>0 violations</span></p>${FOOT}`;
    let steps = [];
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { rows: [], read: 0, bad: 0, m: 'Press ▶ Play.' };
      list(b, 'list', st.rows.map(r => li(r.c, esc(r.n), r.s)).join(''), 'the crate is closed');
      $('[data-read]', b).textContent = many(st.read, 'rule') + ' read'; $('[data-found]', b).textContent = many(st.bad, 'violation');
      msg(b, f, steps.length, st.m);
    }, 1300);
    function build() {
      const q = k => (/^-?\d+$/.test(val(b, k)) ? +val(b, k) : 0), dish = k => val(b, k), pin = val(b, 'pin');
      const boxes = [
        ['the order itself', true, [['lines', '@NotEmpty', true]]],
        ['address', isOn(b, 'v', 'addr'), [['address.street', '@NotBlank', true], ['address.pin', '@Pattern', /^[1-9][0-9]{5}$/.test(pin)]]],
        ['lines[0]', isOn(b, 'v', 'line'), [['lines[0].dish', '@NotBlank', dish('d1') !== ''], ['lines[0].quantity', '@Min(1)', q('q1') >= 1]]],
        ['lines[1]', isOn(b, 'v', 'line'), [['lines[1].dish', '@NotBlank', dish('d2') !== ''], ['lines[1].quantity', '@Min(1)', q('q2') >= 1]]]];
      const rows = []; let read = 0, bad = 0, missed = 0;
      const snap = m => steps.push({ rows: rows.map(r => ({ ...r })), read, bad, m });
      steps = [];
      snap('The controller parameter has @Valid, so the validator may open the outer record. Whether it opens the boxes inside is decided at each field.');
      boxes.forEach(([name, open, rules], i) => {
        if (!open) {
          rules.forEach(([p, a, ok]) => { rows.push({ n: p + ' ' + a, c: 'dim', s: 'never read' }); if (!ok) missed++; });
          snap(`The field of <code>${name}</code> has no @Valid. The validator sees that something is there and walks past it. ${many(rules.length, 'rule')} inside ${rules.length === 1 ? 'is' : 'are'} never read.`); return;
        }
        rules.forEach(([p, a, ok]) => { read++; if (!ok) bad++; rows.push({ n: p + ' ' + a, c: ok ? 'ok' : 'bad', s: ok ? 'holds' : 'broken' }); });
        const broken = rules.filter(r => !r[2]);
        snap(`${i ? `@Valid is there, so <code>${name}</code> is opened.` : 'The rules of the order itself are read.'} ${broken.length ? `Broken: ${broken.map(r => `<code>${r[0]}</code>`).join(' and ')}.` : 'Everything in it holds.'}`);
      });
      snap(`${many(read, 'rule')} read, <mark>${many(bad, 'violation')} found</mark>. ${missed ? `${many(missed, 'broken rule')} stayed in a closed box, and nobody was told.` : 'No broken rule stayed hidden.'} ${bad ? 'The answer is 400.' : 'The controller method runs.'}`);
      P.load(steps.length + 1);
    }
    wireChips(b, 'v', build); watch(b, build); build();
  };

  /* ---------- jgroups: a rule counts only if its group was asked for ---------- */
  W.jgroups = el => {
    const b = K.shell(el, 'Which rules are asked', 'Choose the group of the points rule and the groups that the controller asks for. Then change the guest and press Play.');
    b.innerHTML = `${row('@Min(0) points belongs to', sel('pg', 'Group of the points rule', [['Default', 'no group (Default)'], ['OnCreate', 'OnCreate'], ['OnUpdate', 'OnUpdate'], ['OnCreate,OnUpdate', 'OnCreate and OnUpdate']], 'Default'))}
      ${row('The controller asks for', sel('ask', 'Groups asked for', [['OnCreate', '@Validated(OnCreate.class)'], ['OnUpdate', '@Validated(OnUpdate.class)'], ['OnCreate,Default', '@Validated({OnCreate.class, Default.class})'], ['Default', '@Valid']], 'OnCreate'))}
      ${row('id', inp('id', '', 'id'))} ${row('name', inp('name', 'Asha', 'name'))} ${row('points', inp('points', '-50', 'points'))}
      <ul class="sv-list" data-list></ul>
      <p style="margin:6px 0"><span class="jv-res" data-res>no answer yet</span></p>${FOOT}`;
    let steps = [];
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { rows: [], res: '', m: 'Press ▶ Play.' };
      list(b, 'list', st.rows.map(r => li(r.c, r.n, r.s)).join(''), 'no rule looked at yet');
      const o = $('[data-res]', b); o.textContent = st.res || 'no answer yet'; o.className = 'jv-res' + (st.res ? (st.bad ? ' no' : ' yes') : '');
      msg(b, f, steps.length, st.m);
    }, 1300);
    function build() {
      const ask = val(b, 'ask').split(','), pg = val(b, 'pg').split(','), id = val(b, 'id'), name = val(b, 'name'), pts = +val(b, 'points') || 0;
      const R = [['@Null id', ['OnCreate'], id === '', 'must be null'], ['@NotNull id', ['OnUpdate'], id !== '', 'must not be null'], ['@NotBlank name', ['OnCreate', 'OnUpdate'], name !== '', 'must not be blank'], ['@Min(0) points', pg, pts >= 0, 'must be greater than or equal to 0']];
      const rows = R.map(([n, g]) => ({ n, c: '', s: 'group ' + g.join(', ') }));
      const snap = (m, res, bad) => steps.push({ rows: rows.map(r => ({ ...r })), m, res, bad });
      let bad = 0, hidden = 0;
      steps = [];
      snap(`The controller asks for <mark>${ask.join(' and ')}</mark>. The validator goes through the rules and compares the names of the groups first.`);
      R.forEach(([n, g, ok, text], i) => {
        const hit = g.some(x => ask.includes(x));
        rows[i].c = !hit ? 'dim' : ok ? 'ok' : 'bad'; rows[i].s += !hit ? ', skipped' : ok ? ', holds' : ', ' + text;
        if (hit && !ok) bad++; if (!hit && !ok && g.includes('Default')) hidden++;
        snap(!hit ? `<code>${n}</code> belongs to ${g.join(' and ')}. That was not asked for, so the rule is skipped and the value is not even looked at.` : `<code>${n}</code> belongs to ${g.join(' and ')}, which was asked for. The rule is checked: ${ok ? 'it holds' : text}.`);
      });
      snap(bad ? `${many(bad, 'violation')}, so the answer is <mark>400</mark>.` : `No violation, so the method runs. ${hidden ? `A guest with ${pts} points is stored, because the rule about points was never asked.` : 'Every rule that was asked holds.'}`, bad ? `400, ${many(bad, 'violation')}` : 'accepted', bad || hidden);
      P.load(steps.length + 1);
    }
    watch(b, build); build();
  };

  /* ---------- jadvice: which handler answers ---------- */
  W.jadvice = el => {
    const b = K.shell(el, 'Who answers this exception', 'Choose an exception and the handlers that your advice has, then press Play. Spring counts the steps from the exception up to the type of each handler.');
    const UP = {
      HouseFullException: ['HouseFullException', 'RuntimeException', 'Exception'],
      NullPointerException: ['NullPointerException', 'RuntimeException', 'Exception'],
      MethodArgumentNotValidException: ['MethodArgumentNotValidException', 'BindException', 'Exception'],
      NoResourceFoundException: ['NoResourceFoundException', 'ServletException', 'Exception'] };
    const OWN = { MethodArgumentNotValidException: 400, NoResourceFoundException: 404 };
    b.innerHTML = `${row('Thrown', sel('ex', 'Exception', Object.keys(UP).map(k => [k, k]), 'NoResourceFoundException'))}
      ${row('Your advice has', chips('h', [['HouseFullException', 'HouseFullException → 409', 1], ['RuntimeException', 'RuntimeException → 500', 0], ['Exception', 'Exception → 500', 1], ['parent', 'extends ResponseEntityExceptionHandler', 0]]))}
      <ul class="sv-list" data-list></ul>
      <p style="margin:6px 0"><span class="jv-res" data-res>no answer yet</span></p>${FOOT}`;
    let steps = [];
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { rows: [], res: '', m: 'Press ▶ Play.' };
      list(b, 'list', st.rows.map(r => li(r.c, r.n, r.s)).join(''), 'no handler looked at yet');
      const o = $('[data-res]', b); o.textContent = st.res || 'no answer yet'; o.className = 'jv-res' + (st.res ? (st.bad ? ' no' : ' yes') : '');
      msg(b, f, steps.length, st.m);
    }, 1300);
    function build() {
      const ex = val(b, 'ex'), up = UP[ex], rows = [], hs = [];
      [['HouseFullException', 409], ['RuntimeException', 500], ['Exception', 500]].forEach(([t, s]) => { if (isOn(b, 'h', t)) hs.push([t, s, 'your handler']); });
      if (isOn(b, 'h', 'parent')) Object.entries(OWN).forEach(([t, s]) => hs.push([t, s, 'from the parent class']));
      const snap = (m, res, bad) => steps.push({ rows: rows.map(r => ({ ...r })), m, res, bad });
      steps = [];
      snap(`A <code>${ex}</code> leaves the request. Its family tree is ${up.map(x => `<code>${x}</code>`).join(', then ')}. Spring asks the advice first.`);
      let best = null;
      hs.forEach(([t, s, from]) => {
        const d = up.indexOf(t);
        rows.push({ n: t, c: d < 0 ? 'dim' : 'on', s: d < 0 ? 'does not fit' : `distance ${d}, ${from}` });
        snap(d < 0 ? `The handler for <code>${t}</code> does not fit. This exception is not a kind of ${t}.` : `The handler for <code>${t}</code> fits. It is ${d === 0 ? 'the exact type, distance 0' : many(d, 'step') + ' up'}.`);
        if (d >= 0 && (!best || d < best.d)) best = { t, s, d };
      });
      if (best) {
        rows.forEach(r => { if (r.c === 'on') r.c = r.n === best.t ? 'ok' : 'dim'; });
        const wrong = OWN[ex] && best.s !== OWN[ex];
        snap(`The smallest distance is ${best.d}, so <mark>the handler for ${best.t} answers with ${best.s}</mark>. ${wrong ? `Spring alone would have said ${OWN[ex]}. The wide handler was asked first and took it away.` : 'The order of the methods in the file plays no role.'}`, String(best.s), best.s === 500);
      } else if (OWN[ex]) snap(`No handler of yours fits. Spring has a helper of its own for the errors of the framework, and it answers with <mark>${OWN[ex]}</mark>.`, OWN[ex] + ' from Spring', false);
      else snap('No handler fits, and it is no error of the framework either. Boot writes its plain body with timestamp and path, status <mark>500</mark>.', '500 from Boot', true);
      P.load(steps.length + 1);
    }
    wireChips(b, 'h', build); watch(b, build); build();
  };

  /* ---------- jctx: the working table with its snapshot ---------- */
  W.jctx = el => {
    const b = K.shell(el, 'One dish on the working table', 'Choose a new price and switch the transaction on or off, then press Play. Watch the object in memory, its copy, and the row in the database.');
    b.innerHTML = `${row('New price', inp('p', 75, 'New price', 80))}
      ${row('Around the method', chips('o', [['tx', '@Transactional', 1], ['again', 'ask for the dish a second time', 1]]))}
      <div class="jv-grid2"><div><b>In memory</b><ul class="sv-list" data-mem></ul></div><div><b>In the table dish</b><ul class="sv-list" data-db></ul></div></div>
      <b>SQL so far</b><pre class="jv-code sv-out" data-sql></pre>${FOOT}`;
    let steps = [];
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { mem: [], db: 60, sql: [], m: 'Press ▶ Play.' };
      list(b, 'mem', st.mem.map(x => li(x[2], x[0], x[1])).join(''), 'nothing loaded');
      list(b, 'db', li(st.hot ? 'on' : '', 'Idli ' + st.db, 'id 2'), ''); $('[data-sql]', b).textContent = st.sql.join('\n') || '(none)';
      msg(b, f, steps.length, st.m);
    }, 1400);
    function build() {
      const p = int(b, 'p', 0, 999, 75), tx = isOn(b, 'o', 'tx'), again = isOn(b, 'o', 'again'), sql = []; let mem = [], db = 60;
      const snap = (m, hot) => steps.push({ mem: mem.map(x => x.slice()), db, sql: sql.slice(), m, hot });
      steps = [];
      snap(tx ? 'The proxy opens a transaction, and with it an empty persistence context.' : 'No transaction is open. The repository opens one of its own for each call and closes it again.');
      sql.push('select ... from dish where name = ?');
      mem = tx ? [['dish: Idli 60', 'managed, a normal object', 'on'], ['copy: Idli 60', 'the values as they were loaded', '']] : [['dish: Idli 60', 'detached, nobody watches it', 'on']];
      snap(tx ? 'The row becomes an object. The context keeps the object and a copy of its values.' : 'The row becomes an object. The short transaction of the repository is over, so the context is closed and the copy is gone.');
      mem[0] = [`dish: Idli ${p}`, tx ? 'managed, changed in memory only' : 'detached, changed in memory only', 'on'];
      snap(`changePrice(${p}) sets a field. This is plain Java. No SQL has been sent.`);
      if (again) {
        if (tx) snap('The same id is asked for again. The context has it, so the same object comes back and <mark>no SQL is sent</mark>.');
        else { sql.push('select ... from dish where id = ?'); mem.push(['another dish: Idli 60', 'a second object for the same row', 'on']); snap('The dish is asked for again. Nobody remembers the first one, so there is a second select and a second object with the old price.'); }
      }
      if (tx) {
        const dirty = p !== 60; mem[0][2] = mem[1][2] = dirty ? 'bad' : 'ok';
        snap(`The method ends. Before the commit Hibernate compares the object with its copy: ${p} and 60. ${dirty ? 'They differ.' : 'They are equal.'}`);
        if (dirty) { sql.push('update dish set name = ?, price = ?, veg = ? where id = ?'); db = p; snap('The difference becomes an update. Nobody called save.', true); }
        sql.push('commit'); mem = [];
        snap(dirty ? `The commit makes it final. <mark>The table holds ${p}.</mark>` : 'Nothing to write. The transaction ends without an update.', dirty);
      } else { mem = []; snap(`The method ends and the object is thrown away. <mark>The table still holds 60</mark>, and there was no error.`); }
      P.load(steps.length + 1);
    }
    wireChips(b, 'o', build); watch(b, build); build();
  };

  /* ---------- jnplus: count the trips ---------- */
  W.jnplus = el => {
    const b = K.shell(el, 'How many trips to the database', 'Choose how the lines are loaded, how many orders there are and how long one trip takes. Then press Play and count the statements.');
    const N = { lazy: 'lazy, one by one', batch: 'lazy, in batches of 50', graph: 'entity graph, one join', sum: 'summary in SQL' };
    b.innerHTML = `${row('Loading', sel('s', 'Way of loading', Object.entries(N), 'lazy'))}
      ${row('Orders', inp('n', 200, 'Orders', 80))} ${row('Lines for each', inp('l', 3, 'Lines for each order', 80))} ${row('One trip in ms', inp('ms', 1, 'Milliseconds for one trip', 80))}
      <pre class="jv-code sv-out" data-sql></pre>
      <p style="margin:6px 0"><span class="jv-res" data-c>0 statements</span> <span class="jv-res" data-t>0 ms on the road</span></p>
      <ul class="sv-list" data-list></ul>${FOOT}`;
    let steps = [];
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { sql: [], c: 0, t: 0, m: 'Press ▶ Play.' };
      $('[data-sql]', b).textContent = st.sql.join('\n') || '(nothing sent yet)';
      $('[data-c]', b).textContent = many(st.c, 'statement'); $('[data-t]', b).textContent = +st.t.toFixed(1) + ' ms on the road';
      list(b, 'list', (st.all || []).map(x => li(x[2], x[0], x[1])).join(''), 'the comparison comes at the end');
      msg(b, f, steps.length, st.m);
    }, 1400);
    function build() {
      const n = int(b, 'n', 1, 5000, 200), l = int(b, 'l', 1, 50, 3), ms = Math.max(0, Math.min(200, +val(b, 'ms') || 0)), s = val(b, 's');
      const cnt = { lazy: 1 + n, batch: 1 + Math.ceil(n / 50), graph: 1, sum: 1 }, rows = { lazy: n + n * l, batch: n + n * l, graph: n * l, sum: n };
      const sql = []; let c = 0;
      const snap = (m, all) => steps.push({ sql: sql.slice(), c, t: c * ms, m, all });
      steps = [];
      snap(`We want the number of items for each of ${many(n, 'order')}. The way of loading is: ${N[s]}.`);
      if (s === 'lazy' || s === 'batch') {
        sql.push('select id, guest from orders'); c = 1; snap(`The first statement brings ${many(n, 'order')}. The lines are not in it. Each list is an empty promise.`);
        if (s === 'lazy') {
          for (let i = 1; i <= Math.min(n, 3); i++) { sql.push(`select ... from line where order_id = ${i}`); c++; snap(`The loop adds up the lines of order ${i}. The promise has to be kept now, so one more statement goes out.`); }
          if (n > 3) { sql.push(`... and ${n - 3} more of the same`); c = 1 + n; snap(`This goes on to the last order. 1 + ${n} = <mark>${1 + n} statements</mark>.`); }
        } else { const k = Math.ceil(n / 50); sql.push(`select ... from line where order_id in (up to 50 ids)`); c = 2; snap('The first promise is due. Hibernate uses the trip for more, and asks for the lines of up to 50 orders at once.'); if (k > 1) { sql.push(`... and ${k - 1} more of these`); c = 1 + k; snap(`${n} orders in packets of 50 make ${many(k, 'packet')}. 1 + ${k} = <mark>${1 + k} statements</mark>.`); } }
      } else if (s === 'graph') { sql.push('select ... from orders left join line on ...'); c = 1; snap(`One statement brings everything. The answer has ${n} × ${l} = ${n * l} rows, and the name of each guest stands in ${many(l, 'row')}.`); } else { sql.push('select guest, sum(quantity) from orders join line ... group by ...'); c = 1; snap(`The database adds up by itself. Only ${many(n, 'finished row')} come back, and no entity is created.`); }
      const best = Math.min(...Object.values(cnt));
      snap(`With ${ms} ms for a trip, this way spends <mark>${+(c * ms).toFixed(1)} ms on the road</mark>. Compare it with the others below.`,
        Object.entries(N).map(([k, t]) => [t, `${many(cnt[k], 'statement')}, ${+(cnt[k] * ms).toFixed(1)} ms on the road, ${many(rows[k], 'row')}`, k === s ? 'on' : cnt[k] === best ? 'ok' : '']));
      P.load(steps.length + 1);
    }
    watch(b, build); build();
  };

  /* ---------- jtx: what stays after a failure ---------- */
  W.jtx = el => {
    const b = K.shell(el, 'What is left after a failure', 'The method writes a sale, then lowers the stock, then something may go wrong. Choose the case and press Play.');
    b.innerHTML = `${row('Called', sel('via', 'How the method is called', [['proxy', 'from another bean, orders.sell()'], ['self', 'from the same class, this.sell()']], 'proxy'))}
      ${row('At the end', sel('end', 'What happens at the end', [['ok', 'all goes well'], ['rt', 'a RuntimeException'], ['ck', 'a checked IOException'], ['eat', 'a RuntimeException, caught inside']], 'ck'))}
      ${row('Annotation', chips('o', [['rf', 'rollbackFor = Exception.class', 0]]))}
      <ul class="sv-list" data-list></ul>
      <p style="margin:6px 0"><span class="jv-res" data-res>not finished</span></p>${FOOT}`;
    let steps = [];
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { rows: [], res: '', m: 'Press ▶ Play.' };
      list(b, 'list', st.rows.map(r => li(...r)).join(''), 'nothing written');
      const o = $('[data-res]', b); o.textContent = st.res || 'not finished'; o.className = 'jv-res' + (st.res ? (st.bad ? ' no' : ' yes') : '');
      msg(b, f, steps.length, st.m);
    }, 1400);
    function build() {
      const self = val(b, 'via') === 'self', end = val(b, 'end'), rf = isOn(b, 'o', 'rf'); let rows = [];
      const snap = (m, res, bad) => steps.push({ rows: rows.map(r => r.slice()), m, res, bad });
      const w = self ? ['ok', 'committed at once'] : ['on', 'written, not final'];
      steps = [];
      snap(self ? 'The call goes from the object to itself. The proxy is not on the way, so <mark>no transaction is opened</mark>. Every statement will commit alone.' : 'The call arrives at the proxy. It takes a connection and begins a transaction.');
      rows.push([w[0], 'sale: 2 laddus', w[1]]); snap('The first statement inserts the sale.');
      rows.push([w[0], 'stock: 10 becomes 8', w[1]]); snap('The second statement lowers the stock.');
      const T = { ok: 'The method returns normally.', rt: 'A RuntimeException leaves the method.', ck: 'An IOException leaves the method. It is a checked exception, one that the compiler makes you declare.', eat: 'A RuntimeException is thrown and caught in the same method. Outside nobody hears of it.' };
      snap(T[end]);
      if (self) { snap(end === 'ok' ? 'Both rows are there, but only because nothing went wrong.' : 'Nobody is there who could take the rows back. They were final before the exception came.', end === 'ok' ? 'both stay' : 'both stay, nothing was undone', end !== 'ok'); } else {
        const back = end === 'rt' || (end === 'ck' && rf);
        snap(end === 'ok' || end === 'eat' ? 'The proxy sees a normal return.' : `The proxy looks at the exception. ${end === 'rt' ? 'Runtime exceptions mean rollback.' : rf ? 'rollbackFor includes it, so this means rollback.' : 'By default a checked exception does not mean rollback.'}`);
        rows = rows.map(r => back ? ['dim', r[1], 'taken back'] : ['ok', r[1], 'final']);
        snap(back ? 'Rollback. The database forgets both changes, and the exception goes on to the caller.' : end === 'ck' ? 'Commit. <mark>Both rows stay although the method failed</mark>, and the caller still gets the exception.' : end === 'eat' ? 'Commit. If the caught problem mattered, half a job is now final.' : 'Commit. Both changes become final together.', back ? 'both are gone' : 'both stay', end === 'ck' || end === 'eat');
      }
      P.load(steps.length + 1);
    }
    wireChips(b, 'o', build); watch(b, build); build();
  };

  /* ---------- jrace: two writers, one row ---------- */
  W.jrace = el => {
    const b = K.shell(el, 'Two guests and one row', 'Choose how the seats are written and how many each guest wants. Then press Play and compare the seats sold with the seats left.');
    b.innerHTML = `${row('Way of writing', sel('w', 'Way of writing', [['plain', 'read, then write'], ['ver', 'read, then write, with @Version'], ['one', 'one update with a condition']], 'plain'))}
      ${row('Seats', inp('s', 10, 'Seats', 70))} ${row('Asha wants', inp('a', 3, 'Seats for Asha', 70))} ${row('Ravi wants', inp('r', 3, 'Seats for Ravi', 70))}
      <div class="jv-grid2"><div><b>Asha</b><ul class="sv-list" data-a></ul></div><div><b>Ravi</b><ul class="sv-list" data-r></ul></div></div>
      <p style="margin:6px 0"><span class="jv-res" data-row></span></p>${FOOT}`;
    let steps = [];
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { a: [], r: [], row: 'press Play', m: 'Press ▶ Play.' };
      ['a', 'r'].forEach(k => list(b, k, st[k].map(x => li(...x)).join(''), 'waits'));
      const o = $('[data-row]', b); o.textContent = st.row; o.className = 'jv-res' + (st.bad === undefined ? '' : st.bad ? ' no' : ' yes');
      msg(b, f, steps.length, st.m);
    }, 1500);
    function build() {
      const w = val(b, 'w'), s = int(b, 's', 0, 99, 10), A = int(b, 'a', 1, 99, 3), R = int(b, 'r', 1, 99, 3), a = [], r = []; let seats = s, v = 0, sold = 0;
      const cell = () => `row: ${many(seats, 'seat')}${w === 'ver' ? ', version ' + v : ''}`;
      const snap = (m, bad) => steps.push({ a: a.map(x => x.slice()), r: r.map(x => x.slice()), row: cell(), m, bad });
      steps = [];
      snap(`The row says ${many(s, 'seat')}. Asha wants ${A}, Ravi wants ${R}, and both press the button at the same moment.`);
      if (w === 'one') {
        a.push(['on', `update ... seats - ${A} where seats >= ${A}`, 'locks the row']); snap('The update of Asha arrives first. The database locks the row for it.');
        r.push(['on', `update ... seats - ${R} where seats >= ${R}`, 'has to wait']); snap('The update of Ravi wants the same row. It waits until Asha is finished.');
        const okA = seats >= A; if (okA) { seats -= A; sold += A; } a.push([okA ? 'ok' : 'bad', okA ? 'commit' : '0 rows changed', okA ? 'booked' : 'not enough seats']); snap(okA ? 'Asha commits. The lock is gone.' : 'The condition does not hold for Asha. No row is changed.');
        const okR = seats >= R; r.push(['on', 'looks at the row again', `it says ${seats} now`]); snap('Now the update of Ravi goes on. The database checks its condition against the new value and not against the old one.');
        if (okR) { seats -= R; sold += R; } r.push([okR ? 'ok' : 'bad', okR ? 'commit' : '0 rows changed', okR ? 'booked' : 'not enough seats']);
      } else {
        a.push(['on', `reads ${s}`, w === 'ver' ? 'version 0' : '']); snap('Asha reads the row.');
        r.push(['on', `reads ${s}`, w === 'ver' ? 'version 0' : '']); snap('Ravi reads the row too. Nobody has written yet, so he sees the same number.');
        const okA = s >= A, okR = s >= R;
        if (okA) { seats = s - A; v++; sold += A; } a.push([okA ? 'ok' : 'bad', okA ? `writes ${s} - ${A} = ${s - A}` : 'not enough seats', okA ? 'booked' : '']); snap(okA ? `Asha calculates ${s} - ${A} and writes the result. She commits.` : 'Asha sees that the seats are not enough and stops.');
        if (!okR) r.push(['bad', 'not enough seats', '']);
        else if (w === 'plain') { r.push(['ok', `writes ${s} - ${R} = ${s - R}`, 'booked']); seats = s - R; sold += R; } else if (okA) r.push(['bad', 'update ... where version = 0', 'no such row any more']); else { r.push(['ok', `writes ${s - R}`, 'booked']); seats = s - R; v++; sold += R; }
        snap(!okR ? 'Ravi sees that the seats are not enough and stops.' : w === 'plain' ? `Ravi calculates with the number that he read, ${s} - ${R}. His write replaces the one of Asha.` : okA ? 'Ravi writes only if the version is still 0. It is 1 by now, so no row is changed and he gets an exception.' : 'The version is still 0, so Ravi may write.');
      }
      const right = s - sold; snap(`Sold: ${sold}. Left: ${seats}. ${s} - ${sold} = ${right}. ${right === seats ? '<mark>The numbers fit.</mark>' : `<mark>The row should say ${right}.</mark> The booking of Asha was overwritten.`}`, right !== seats);
      P.load(steps.length + 1);
    }
    watch(b, build); build();
  };

  /* ---------- jpool: a small pool and a slow call ---------- */
  W.jpool = el => {
    const b = K.shell(el, 'Five guests, two connections', 'Change the pool, the guests and the place of the slow call. Yellow is waiting for a connection, green is holding one, red gave up.');
    b.innerHTML = `${row('Bank call', sel('w', 'Place of the bank call', [['in', 'inside the transaction'], ['out', 'before the transaction']], 'in'))}
      ${row('Connections', inp('c', 2, 'Connections', 70))} ${row('Guests', inp('g', 5, 'Guests', 70))} ${row('Bank call in ms', inp('k', 1500, 'Bank call in milliseconds', 80))} ${row('Waiting limit in ms', inp('t', 1000, 'Waiting limit in milliseconds', 80))}
      <ul class="sv-list" data-list></ul>
      <p style="margin:6px 0"><span class="jv-res yes" data-ok>0 paid</span> <span class="jv-res no" data-no>0 gave up</span></p>${FOOT}`;
    let steps = [];
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { rows: [], m: 'Press ▶ Play.' };
      list(b, 'list', st.rows.map(r => `<li><b>Guest ${r.i}</b><span style="display:flex;height:12px;margin:5px 0;border-radius:6px;overflow:hidden;background:var(--line)">${r.bar.map(([w, c]) => `<i style="width:${w.toFixed(2)}%;background:${c}"></i>`).join('')}</span><small>${r.s}</small></li>`).join(''), 'no guests yet');
      const ok = st.rows.filter(r => r.ok).length; $('[data-ok]', b).textContent = ok + ' paid'; $('[data-no]', b).textContent = (st.rows.length - ok) + ' gave up';
      msg(b, f, steps.length, st.m);
    }, 1300);
    function build() {
      const inside = val(b, 'w') === 'in', C = int(b, 'c', 1, 20, 2), G = int(b, 'g', 1, 12, 5), bank = int(b, 'k', 0, 20000, 1500), lim = int(b, 't', 100, 60000, 1000), DB = 10;
      const free = Array(C).fill(0), ask = inside ? 0 : bank, hold = inside ? DB + bank : DB, R = [];
      for (let i = 1; i <= G; i++) {
        const k = free.indexOf(Math.min(...free)), at = Math.max(free[k], ask), wait = at - ask;
        if (wait > lim) R.push({ i, wait: lim, hold: 0 }); else { free[k] = at + hold; R.push({ i, wait, hold, ok: true, end: at + hold }); }
      }
      const max = Math.max(...R.map(r => ask + r.wait + r.hold)) || 1;
      const rows = R.map(r => ({ i: r.i, ok: r.ok, bar: [[ask / max * 100, 'transparent'], [r.wait / max * 100, 'var(--hl-line)'], [(r.ok ? r.hold : 0) / max * 100, 'var(--ok-line)'], [r.ok ? 0 : 2, 'var(--bad-line)']], s: r.ok ? `waited ${r.wait} ms, held a connection for ${r.hold} ms, finished at ${r.end} ms` : `waited ${lim} ms and got an exception` }));
      steps = [{ rows: [], m: `${many(G, 'guest')} pay at the same moment. The pool has ${many(C, 'connection')}, the SQL takes ${DB} ms and the bank ${bank} ms. ${inside ? 'Everyone takes a connection first and then calls the bank.' : 'Everyone calls the bank first, without a connection.'}` }];
      R.forEach((r, i) => steps.push({ rows: rows.slice(0, i + 1), m: r.ok ? (r.wait ? `Guest ${r.i} finds no free connection and waits ${r.wait} ms.` : `Guest ${r.i} gets a connection at once.`) + ` It is held for ${r.hold} ms.` : `Guest ${r.i} waits ${lim} ms. No connection comes back in that time, so the pool throws an exception.` }));
      const ok = R.filter(r => r.ok).length, busy = R.reduce((x, r) => x + r.hold, 0);
      steps.push({ rows, m: `<mark>${ok} of ${G} paid.</mark> The connections were held for ${busy} ms in all, and ${ok * DB} ms of that was work for the database.` });
      P.load(steps.length + 1);
    }
    watch(b, build); build();
  };

  const bars = (name, parts, small, cls = '') => `<li class="${cls}"><b>${name}</b><span style="display:flex;height:12px;margin:5px 0;border-radius:6px;overflow:hidden;background:var(--line)">${parts.map(([w, c]) => `<i style="width:${w.toFixed(2)}%;background:${c}"></i>`).join('')}</span><small>${small}</small></li>`;

  /* ---------- jflyway: files against the history ---------- */
  W.jflyway = el => {
    const b = K.shell(el, 'What Flyway does at the start', 'Choose how far the database has come and what was done to the files. Then press Play. The left list is the jar, the right one is the history table.');
    b.innerHTML = `${row('The database is at', sel('v', 'Version of the database', [['0', 'nothing, it is empty'], ['1', 'version 1'], ['2', 'version 2'], ['3', 'version 3']], '2'))}
      ${row('And somebody', chips('o', [['edit', 'edited the applied file V1', 0], ['late', 'added a late file V1.5', 0], ['typo', 'made a mistake at the end of V3', 0]]))}
      <div class="jv-grid2"><div><b>Files in the jar</b><ul class="sv-list" data-f></ul></div><div><b>flyway_schema_history</b><ul class="sv-list" data-h></ul></div></div>
      <p style="margin:6px 0"><span class="jv-res" data-res>not started</span></p>${FOOT}`;
    let steps = [];
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { f: [], h: [], m: 'Press ▶ Play.' };
      list(b, 'f', st.f.map(x => li(...x)).join(''), 'not read yet'); list(b, 'h', st.h.map(x => li(...x)).join(''), 'no rows');
      const o = $('[data-res]', b); o.textContent = st.res || 'not finished'; o.className = 'jv-res' + (st.res ? (st.bad ? ' no' : ' yes') : '');
      msg(b, f, steps.length, st.m);
    }, 1400);
    function build() {
      const at = +val(b, 'v'), edit = isOn(b, 'o', 'edit'), late = isOn(b, 'o', 'late'), typo = isOn(b, 'o', 'typo');
      const F = [[1, 'V1__create_dish.sql', 5528], ...(late ? [[1.5, 'V1_5__late.sql', 9014]] : []), [2, 'V2__add_veg.sql', 2574], [3, 'V3__add_review.sql', 7130]];
      const f = F.map(([v, n, c]) => ['', n, 'checksum ' + (v === 1 && edit ? 4411 : c)]), h = F.filter(([v]) => v <= at && v !== 1.5).map(([v, , c]) => ['', 'version ' + v, 'checksum ' + c]);
      const snap = (m, res, bad) => steps.push({ f: f.map(x => x.slice()), h: h.map(x => x.slice()), m, res, bad });
      steps = [];
      snap(`Flyway reads the files, sorts them by version and calculates a checksum for each. ${at ? `The history table has ${many(at, 'row')}.` : 'There is no history table yet, so it creates one.'}`);
      for (let i = 0; i < F.length; i++) {
        const [v, n] = F[i]; if (v > at) break;
        if (v === 1.5) { f[i][0] = 'bad'; snap(`<code>${n}</code> is older than version ${at}, but the history does not know it. Other databases may have been built in another order. The start is refused.`, 'refused, a late file', true); P.load(steps.length + 1); return; }
        const k = h.findIndex(x => x[1] === 'version ' + v), ok = !(v === 1 && edit); f[i][0] = h[k][0] = ok ? 'ok' : 'bad';
        snap(ok ? `<code>${n}</code> was applied before. The checksums are equal, so there is nothing to do.` : `<code>${n}</code> was applied before, with another checksum. The file no longer says what was done to this database. The start is refused.`, ok ? '' : 'refused, checksum mismatch', !ok);
        if (!ok) { P.load(steps.length + 1); return; }
      }
      let done = 0;
      for (let i = 0; i < F.length; i++) {
        const [v, n, c] = F[i]; if (v <= at) continue;
        f[i][0] = 'on'; snap(`<code>${n}</code> is new. Flyway opens a transaction and runs it.`);
        if (v === 3 && typo) { f[i][0] = 'bad'; snap(`The last statement fails. PostgreSQL takes back the whole file, the good statements too, and <mark>no row is written</mark>. ${done ? 'The files before it stay applied.' : 'The database is exactly as it was.'} The application does not start.`, 'stopped at version 3', true); P.load(steps.length + 1); return; }
        f[i][0] = 'ok'; h.push(['ok', 'version ' + v, 'checksum ' + (v === 1 && edit ? 4411 : c)]); done++; snap('It worked. The change and the new row in the history are committed together.');
      }
      snap(done ? `<mark>${many(done, 'file')} applied.</mark> The application may start now.` : '<mark>The schema is up to date.</mark> The application may start.', done ? 'now at version 3' : 'up to date');
      P.load(steps.length + 1);
    }
    wireChips(b, 'o', build); watch(b, build); build();
  };

  /* ---------- jexpand: old and new at the same time ---------- */
  W.jexpand = el => {
    const b = K.shell(el, 'Old and new copies side by side', 'Choose the way and add a mistake if you like, then press Play. Each step shows the columns, the copies that are running, and what a guest would see.');
    b.innerHTML = `${row('Way', sel('w', 'Way of changing', [['ren', 'rename the column at once'], ['exp', 'expand, then contract']], 'ren'))}
      ${row('Too hasty', sel('h', 'Mistake', [['no', 'no, wait each time'], ['fill', 'fill while release A still runs'], ['drop', 'drop while release C still runs']], 'no'))}
      <div class="jv-grid2"><div><b>Columns of dish</b><ul class="sv-list" data-c></ul></div><div><b>Running copies</b><ul class="sv-list" data-r></ul></div></div>
      <p style="margin:6px 0"><span class="jv-res" data-res>not started</span></p>${FOOT}`;
    let steps = [];
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { c: [], r: [], m: 'Press ▶ Play.' };
      list(b, 'c', st.c.map(x => li(...x)).join(''), 'press Play'); list(b, 'r', st.r.map(x => li(...x)).join(''), 'press Play');
      const o = $('[data-res]', b); o.textContent = st.res || 'not started'; o.className = 'jv-res' + (st.res ? (st.bad ? ' no' : ' yes') : '');
      msg(b, f, steps.length, st.m);
    }, 1700);
    function build() {
      const w = val(b, 'w'), hasty = val(b, 'h');
      const R = { A: 'reads and writes price', B: 'reads price, writes both', C: 'reads price_paise, writes both', D: 'uses price_paise only', N: 'uses price_paise only' };
      const cp = (k, bad) => [bad ? 'bad' : 'ok', 'release ' + (k === 'N' ? 'B' : k), bad || R[k]];
      const snap = (c, r, m) => { const bad = r.some(x => x[0] === 'bad'); steps.push({ c, r, m, bad, res: bad ? 'guests see errors' : 'guests notice nothing' }); };
      const O = ['', 'price', 'rupees'], X = (t, k = '') => [k, 'price_paise', t];
      steps = [];
      if (w === 'ren') {
        snap([O], [cp('A'), cp('A')], 'Two copies of release A are running. Both read the column <code>price</code>.');
        snap([X('the old column with a new name', 'on')], [cp('A', 'column price does not exist'), cp('A', 'column price does not exist')], 'The migration renames the column. It takes a millisecond, and from now on <mark>every request to the old copies fails</mark>.');
        snap([X('')], [cp('N'), cp('A', 'column price does not exist')], 'The first new copy is up. Half of the requests work, the other half still meets the old copy.');
        snap([X('')], [cp('N'), cp('N')], 'Both copies are new and all is well. If release B has a mistake and you want to go back to A, the column is not there any more.');
      } else {
        snap([O], [cp('A'), cp('A')], 'Two copies of release A are running. Nothing has changed yet.');
        snap([O, X('empty, may be missing', 'on')], [cp('A'), cp('A')], 'V2 adds a second column. Release A does not know it and does not mind.');
        const early = hasty === 'fill';
        snap([O, X(early ? 'filled now, too early' : 'new rows from B only', early ? 'on' : '')], [cp('B'), cp('A')], `Release B arrives, one copy after the other. B writes both columns. A still writes only the old one${early ? ', and it does so <mark>after</mark> V3 has filled the gaps. Its new dish gets no value in price_paise.' : ', so its dishes have a gap in the new column. Nobody reads that column yet.'}`);
        snap([O, X(early ? 'one gap left by A' : 'filled by V3', early ? 'bad' : 'on')], [cp('B'), cp('B')], early ? 'Only B is running now. The fill is already done and will not run again, so the gap stays. Still nobody sees it.' : 'Only B is running, so no new gaps can appear. <mark>Now V3 fills the old rows.</mark> From here on both columns always agree.');
        snap([O, X(early ? 'one gap left by A' : 'complete', early ? 'bad' : '')], early ? [cp('C', 'a dish without a price'), cp('B')] : [cp('C'), cp('B')], early ? 'Release C reads the new column and finds the gap. A dish has no price, and the page of the guest breaks.' : 'Release C reads the new column and still writes both. B reads the old one. They can work side by side.');
        if (early) { P.load(steps.length + 1); return; }
        snap([['on', 'price', 'may be missing now'], X('must be there now', 'on')], [cp('C'), cp('C')], 'Only C is running. V4 swaps the duty. The new column must have a value, the old one may be empty.');
        if (hasty === 'drop') { snap([X('')], [cp('D'), cp('C', 'column price does not exist')], 'V5 drops the old column while a copy of C is still running. C writes both columns, and <mark>each new dish through this copy fails</mark>.'); P.load(steps.length + 1); return; }
        snap([['', 'price', 'nobody reads it'], X('')], [cp('D'), cp('C')], 'Release D forgets the old column. C still writes it. Both are fine.');
        snap([X('', 'on')], [cp('D'), cp('D')], 'Only D is running, and nobody has touched the old column for days. V5 drops it. <mark>No guest saw an error at any step.</mark>');
      }
      P.load(steps.length + 1);
    }
    watch(b, build); build();
  };

  /* ---------- jlock: the queue in front of a table ---------- */
  W.jlock = el => {
    const b = K.shell(el, 'A queue in front of one table', 'A report is reading, a migration wants the table for itself, and guests keep coming. Change the times and press Play. Yellow is waiting, green is working, red gave up.');
    b.innerHTML = `${row('Report runs for ms', inp('q', 3000, 'Report in milliseconds', 80))} ${row('lock_timeout in ms', inp('t', 0, 'lock_timeout in milliseconds, 0 for none', 80))} ${row('Guests, one each 500 ms', inp('g', 4, 'Guests', 70))}
      <ul class="sv-list" data-list></ul>
      <p style="margin:6px 0"><span class="jv-res" data-w>longest wait of a guest: 0 ms</span></p>${FOOT}`;
    let steps = [];
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { rows: '', w: 0, m: 'Press ▶ Play.' };
      list(b, 'list', st.rows, 'nobody at the table');
      const o = $('[data-w]', b); o.textContent = `longest wait of a guest: ${st.w} ms`; o.className = 'jv-res' + (f ? (st.w > 500 ? ' no' : ' yes') : '');
      msg(b, f, steps.length, st.m);
    }, 1400);
    function build() {
      const q = int(b, 'q', 100, 600000, 3000), t = int(b, 't', 0, 600000, 0), g = int(b, 'g', 1, 10, 4), M = 500, ALTER = 10, READ = 20;
      const free = q > M, wait = free ? q - M : 0, gave = t > 0 && wait > t, leave = gave ? M + t : M + wait, end = gave ? leave : leave + ALTER;
      const G = Array.from({ length: g }, (_, i) => { const a = 1000 + i * 500, s = a < end ? end : a; return { a, w: s - a, e: s + READ }; });
      const max = Math.max(q, end, ...G.map(x => x.e)), pc = v => v / max * 100, show = v => Math.max(1, pc(v));
      const W0 = 'var(--hl-line)', OK = 'var(--ok-line)', NO = 'transparent';
      const rows = [bars('report, select ...', [[pc(q), OK]], `works from 0 to ${q} ms`), bars('migration, alter table ...', [[pc(M), NO], [pc(leave - M), W0], gave ? [1.5, 'var(--bad-line)'] : [show(ALTER), OK]], gave ? `waits ${t} ms, then gives up` : `waits ${wait} ms, works ${ALTER} ms`),
        ...G.map((x, i) => bars(`guest ${i + 1}, select ... where id = 7`, [[pc(x.a), NO], [pc(x.w), W0], [show(READ), OK]], `waits ${x.w} ms, works ${READ} ms`))];
      const sofar = k => Math.max(0, ...G.slice(0, k).map(x => x.w));
      steps = [{ rows: rows[0], w: 0, m: 'A report reads the table. It holds the weakest lock, which says only that nobody may change the shape of the table now.' },
        { rows: rows.slice(0, 2).join(''), w: 0, m: free ? `After ${M} ms the migration wants the strongest lock. It gets along with no other, so it has to wait for the report. ${gave ? `After ${t} ms it gives up.` : 'It will wait as long as it takes.'}` : 'The report is finished when the migration arrives. It gets its lock at once.' }];
      G.forEach((x, i) => steps.push({ rows: rows.slice(0, 3 + i).join(''), w: sofar(i + 1), m: x.w ? `Guest ${i + 1} only wants to read one row. He would get along with the report, but <mark>the migration is ahead of him in the queue</mark>. He waits ${x.w} ms.` : `Guest ${i + 1} comes when nobody is waiting for the strong lock. He reads next to the report and is done.` }));
      const worst = sofar(g);
      steps.push({ rows: rows.join(''), w: worst, m: gave ? `The migration failed and nothing was changed. The guests waited ${worst} ms at most. Now the migration can be tried again later.` : `The change itself took ${ALTER} ms. Because of the queue a guest waited up to <mark>${worst} ms</mark>. ${worst > 500 ? 'Set a lock_timeout and compare.' : ''}` });
      P.load(steps.length + 1);
    }
    watch(b, build); build();
  };

  /* ---------- jfill: at once or in packets ---------- */
  W.jfill = el => {
    const b = K.shell(el, 'Fill a column in packets', 'Choose the number of rows and the size of a packet, then press Play. Every row of a packet stays locked until the packet is committed.');
    b.innerHTML = `${row('Rows', inp('n', 300000, 'Rows', 100))} ${row('Rows in a packet', inp('k', 5000, 'Rows in a packet', 90))} ${row('Pause between packets in ms', inp('p', 0, 'Pause in milliseconds', 70))}
      <ul class="sv-list" data-list></ul>${FOOT}`;
    let steps = [];
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { rows: '', m: 'Press ▶ Play.' };
      list(b, 'list', st.rows, 'not started'); msg(b, f, steps.length, st.m);
    }, 1400);
    function build() {
      const n = int(b, 'n', 1, 100000000, 300000), k = Math.min(n, int(b, 'k', 1, 100000000, 5000)), p = int(b, 'p', 0, 10000, 0), US = 2.4, FIX = 1;
      const calc = s => { const c = Math.ceil(n / s), one = Math.min(n, s) * US / 1000 + FIX; return { c, one, all: n * US / 1000 + c * FIX + (c - 1) * p }; };
      const fmt = ms => ms >= 1000 ? +(ms / 1000).toFixed(1) + ' s' : +ms.toFixed(ms < 10 ? 1 : 0) + ' ms', num = x => x.toLocaleString('en-US'), me = calc(k), OK = 'var(--ok-line)', LO = 'var(--bad-line)';
      const prog = (done, lock) => bars('table sale', [[done / n * 100, OK], [lock / n * 100, LO]], `${num(done)} rows final, ${num(lock)} rows locked`);
      steps = [{ rows: prog(0, 0), m: `${num(n)} rows need a value. We take about ${US} thousandths of a millisecond for each row, as in our measurement, and ${FIX} ms for each commit.` }];
      for (let i = 0; i < Math.min(me.c, 3); i++) { const d = i * k, l = Math.min(k, n - d); steps.push({ rows: prog(d, l), m: `Packet ${i + 1} changes ${num(l)} rows and keeps them locked for ${fmt(l * US / 1000 + FIX)}. A cashier who needs one of them waits. ${l < n ? 'All other rows are free.' : 'No row is free.'}` }); }
      if (me.c > 3) steps.push({ rows: prog(n, 0), m: `This goes on, ${num(me.c)} packets in all. If the program stops in the middle, the finished packets stay, and the next run goes on with the gaps.` });
      const cmp = [...new Set([n, 50000, 5000, 100, k])].filter(s => s <= n).sort((x, y) => y - x);
      steps.push({ rows: prog(n, 0) + cmp.map(s => { const r = calc(s); return li(s === k ? 'on' : '', s === n ? 'all at once' : num(s) + ' in a packet', `${num(r.c)} commit${r.c > 1 ? 's' : ''}, longest lock ${fmt(r.one)}, in all ${fmt(r.all)}`); }).join(''), m: `With ${num(k)} in a packet nobody waits longer than about <mark>${fmt(me.one)}</mark>, and the whole work takes ${fmt(me.all)}. Compare the other sizes.` });
      P.load(steps.length + 1);
    }
    watch(b, build); build();
  };
})();
