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
   <div class="viz" data-viz="jsdoor"></div>     one request walks through the security filters: 200, 401 or 403
   <div class="viz" data-viz="jsrules"></div>    rules for addresses: the first one that fits decides
   <div class="viz" data-viz="jshash"></div>     the cost of BCrypt for the service and for a thief
   <div class="viz" data-viz="jstoken"></div>    five checks on a signed token
   <div class="viz" data-viz="jsowner"></div>    whose order is it: no check, check after loading, search with the name
   <div class="viz" data-viz="jsbrowser"></div>  cookies and foreign pages: CSRF check, SameSite, CORS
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

  /* ---------- jsdoor: one request walks through the filters ---------- */
  const PEOPLE = { none: ['nobody', null, null], asha: ['asha, right password', 'asha', 'WAITER'], bad: ['asha, wrong password', null, null], meera: ['meera, right password', 'meera', 'MANAGER'] };
  W.jsdoor = el => {
    const b = K.shell(el, 'One request walks through the filters', 'Choose a request and a caller, then press Play. Each line is one guard. Green lets the request go on, red sends it back.');
    b.innerHTML = `${row('Request', sel('r', 'Request', [['m', 'GET /menu'], ['o', 'POST /orders'], ['d', 'DELETE /menu/Idli'], ['x', 'GET /reports/today']], 'd'))}
      ${row('Caller', sel('w', 'Caller', Object.entries(PEOPLE).map(([k, v]) => [k, v[0]]), 'asha'))}
      <ul class="sv-list" data-list></ul><p style="margin:6px 0"><span class="jv-res" data-res>no answer yet</span></p>${FOOT}`;
    let steps = [];
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { rows: [], m: 'Press ▶ Play.' };
      list(b, 'list', st.rows.map(r => li(...r)).join(''), 'the request is still outside');
      const o = $('[data-res]', b); o.textContent = st.res || 'no answer yet'; o.className = 'jv-res' + (st.res ? (st.res.startsWith('200') ? ' yes' : ' no') : '');
      msg(b, f, steps.length, st.m);
    }, 1400);
    function build() {
      const r = val(b, 'r'), w = val(b, 'w'), [, name, role] = PEOPLE[w], rows = []; steps = [];
      const add = (cls, head, small, m, res) => { rows.push([cls, head, small]); steps.push({ rows: rows.map(x => x.slice()), m, res }); };
      const RULE = { m: ['everybody', true], o: ['whoever is logged in', !!name], d: ['only MANAGER', role === 'MANAGER'], x: ['nobody, the last rule', false] }[r];
      add('ok', 'HeaderWriterFilter', 'notes the protective headers', 'The first guards prepare the answer. They note headers such as X-Content-Type-Options, whatever happens later.');
      if (w === 'bad') { add('bad', 'BasicAuthenticationFilter', 'name and password do not fit', 'There is a name with a password, and the password is wrong. The request ends here. <mark>The rules for addresses were not even read</mark>, so this happens for the public menu as well.', '401'); P.load(steps.length + 1); return; }
      add('ok', 'BasicAuthenticationFilter', name ? `this is ${name}, role ${role}` : 'no password was sent', name ? `The password fits. From now on the request carries the name ${name} and the role ${role}.` : 'No password was sent. This guard does not complain. It only looks at what is there.');
      add('ok', 'AnonymousAuthenticationFilter', name ? 'nothing to do' : 'gives the name anonymous', name ? 'The caller already has a name.' : 'Nobody has said who calls, so the request gets the label anonymous.');
      if (RULE[1]) {
        add('ok', 'AuthorizationFilter', `rule: ${RULE[0]}`, 'The last guard looks for the first rule that fits the address. The rule is fulfilled.');
        add('ok', 'MenuController', 'your method runs', 'Only now does the request reach the DispatcherServlet and your method.', '200');
      } else {
        add('bad', 'AuthorizationFilter', `rule: ${RULE[0]}`, 'The last guard finds the rule for this address, and it is not fulfilled. It throws an AccessDeniedException.');
        add('bad', 'ExceptionTranslationFilter', name ? 'known, but not allowed' : 'nobody has logged in', name ? `We know that this is ${name}, and logging in again would not help. The answer is <mark>403</mark>.` : 'We do not know who this is. Logging in might help, so the answer is <mark>401</mark>.', name ? '403' : '401');
      }
      P.load(steps.length + 1);
    }
    watch(b, build); build();
  };

  /* ---------- jsrules: the first rule that fits decides ---------- */
  W.jsrules = el => {
    const b = K.shell(el, 'The first rule that fits decides', 'Choose a list of rules, write a method and an address, and press Play. Grey rules were never read.');
    const ANY = '/**', SETS = {
      good: ['narrow first, the rest closed', [['GET', '/menu', 'all'], ['DELETE', '/menu/*', 'MANAGER'], ['', '/orders', 'in'], ['', ANY, 'none']]],
      wide: ['a wide rule on top', [['', '/menu/**', 'all'], ['DELETE', '/menu/*', 'MANAGER'], ['', '/orders', 'in'], ['', ANY, 'none']]],
      open: ['the rest open', [['GET', '/menu', 'all'], ['DELETE', '/menu/*', 'MANAGER'], ['', '/orders', 'in'], ['', ANY, 'all']]] };
    const TX = { all: 'permitAll', MANAGER: 'hasRole MANAGER', in: 'authenticated', none: 'denyAll' };
    b.innerHTML = `${row('Rules', sel('s', 'List of rules', Object.entries(SETS).map(([k, v]) => [k, v[0]]), 'good'))}
      ${row('Request', sel('m', 'Method', ['GET', 'POST', 'DELETE'].map(x => [x, x]), 'DELETE') + ' ' + inp('p', '/menu/Idli', 'Address', 150))}
      ${row('Caller', sel('w', 'Caller', [['none', 'nobody'], ['asha', 'asha, WAITER'], ['meera', 'meera, MANAGER']], 'none'))}
      <ul class="sv-list" data-list></ul><p style="margin:6px 0"><span class="jv-res" data-res>not decided yet</span></p>${FOOT}`;
    let steps = [];
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { rows: [], m: 'Press ▶ Play.' };
      list(b, 'list', st.rows.map(r => li(...r)).join(''), 'the list is not open yet');
      const o = $('[data-res]', b); o.textContent = st.res || 'not decided yet'; o.className = 'jv-res' + (st.res ? (st.res.startsWith('passes') ? ' yes' : ' no') : '');
      msg(b, f, steps.length, st.m);
    }, 1300);
    const fits = (pat, p) => new RegExp('^' + pat.replace(/\/\*\*$/, '@').replace('*', '[^/]+').replace('@', '(/.*)?') + '$').test(p);
    function build() {
      const R = SETS[val(b, 's')][1], m = val(b, 'm'), w = val(b, 'w'); let p = val(b, 'p').split('?')[0]; if (p[0] !== '/') p = '/' + p;
      const role = { asha: 'WAITER', meera: 'MANAGER' }[w], txt = r => `${r[0] || 'any method'} ${r[1] === ANY ? 'any address' : r[1]}`;
      const show = (k, hit) => R.map((r, i) => [i > k ? 'dim' : i < k ? '' : hit === undefined ? 'on' : hit ? 'ok' : 'bad', txt(r), TX[r[2]] + (i < k ? ', does not fit' : i > k ? ', not read' : '')]);
      const at = R.findIndex(r => (!r[0] || r[0] === m) && fits(r[1], p)); steps = [];
      R.slice(0, at + 1).forEach((r, i) => {
        if (i < at) return steps.push({ rows: show(i), m: `Rule ${i + 1} wants ${txt(r)}. The request is ${m} ${esc(p)}. It does not fit, so the next rule is read.` });
        steps.push({ rows: show(i), m: `Rule ${i + 1} fits the request. From here on <mark>no other rule is read</mark>.` });
        const ok = r[2] === 'all' || (r[2] === 'in' && role) || r[2] === role, code = role ? '403' : '401';
        const danger = ok && r[2] === 'all' && !(m === 'GET' && p === '/menu');
        steps.push({ rows: show(i, ok), res: ok ? 'passes' : code, m: ok ? (danger ? 'It lets everybody through. <mark>A stranger reaches an address that nobody meant to open</mark>, and no error tells you.' : 'The rule is fulfilled. The request goes on to the controller.') : `The rule is not fulfilled. ${role ? 'The caller is known, so the answer is 403.' : 'Nobody is logged in, so the answer is 401.'}` });
      });
      P.load(steps.length + 1);
    }
    watch(b, build); build();
  };

  /* ---------- jshash: what a slow hash costs both sides ---------- */
  W.jshash = el => {
    const b = K.shell(el, 'What a slow hash costs both sides', 'Choose the cost of BCrypt, the logins in your busiest second, and how many guesses a thief wants to make. Each step of the cost doubles the work.');
    b.innerHTML = `${row('Cost', inp('c', 10, 'Cost of BCrypt', 60))} ${row('Logins in one second', inp('l', 20, 'Logins in one second', 70))} ${row('Guesses for one password', inp('g', 1000000, 'Guesses', 100))}
      <ul class="sv-list" data-list></ul>${FOOT}`;
    let steps = [];
    const P = K.Player($('.vz-p', b), f => { const st = f ? steps[f - 1] : { rows: '', m: 'Press ▶ Play.' }; list(b, 'list', st.rows, 'nothing calculated yet'); msg(b, f, steps.length, st.m); }, 1400);
    function build() {
      const c = int(b, 'c', 4, 18, 10), l = int(b, 'l', 1, 100000, 20), g = int(b, 'g', 1, 1e12, 1e6), ms = 60 * 2 ** (c - 10), num = x => x.toLocaleString('en-US');
      const dur = s => s < 1 ? +(s * 1000).toFixed(1) + ' ms' : s < 120 ? +s.toFixed(1) + ' s' : s < 7200 ? +(s / 60).toFixed(1) + ' minutes' : s < 172800 ? +(s / 3600).toFixed(1) + ' hours' : s < 63072000 ? num(+(s / 86400).toFixed(1)) + ' days' : num(Math.round(s / 31536000)) + ' years';
      const cores = l * ms / 1000, r1 = li('on', `cost ${c}`, `2 to the power of ${c} is ${num(2 ** c)} rounds, about ${dur(ms / 1000)} for one hash`), r2 = li(cores > 8 ? 'bad' : 'ok', 'your service', `${num(l)} × ${dur(ms / 1000)} = ${dur(cores)} of work in each second, so ${num(Math.max(1, Math.ceil(cores)))} processor core${cores > 1 ? 's' : ''}`), r3 = li('ok', 'the thief, on one core like yours', `${num(g)} guesses take ${dur(g * ms / 1000)}`);
      steps = [{ rows: r1, m: `Our runs needed between 60 and 80 ms at cost 10, and we calculate with 60. Each step up doubles it, each step down halves it. Cost ${c} means about <mark>${dur(ms / 1000)}</mark>.` },
        { rows: r1 + r2, m: `You pay this once for each login. ${cores > 8 ? 'That is a lot. The logins alone would keep a large machine busy.' : 'That is bearable.'}` },
        { rows: r1 + r2 + r3, m: `The thief pays it for each guess and for each person again, because every hash has its own salt. He may own much faster machines, so take the number as a comparison.` },
        { rows: r1 + r2 + r3 + [c - 2, c + 2].filter(x => x >= 4).map(x => li('', `cost ${x}`, `one hash ${dur(60 * 2 ** (x - 10) / 1000)}, the guesses ${dur(g * 60 * 2 ** (x - 10) / 1000)}`)).join(''), m: 'Two steps are a factor of four, for you and for him. Choose the highest cost that your busiest second can bear.' }];
      P.load(steps.length + 1);
    }
    watch(b, build); build();
  };

  /* ---------- jstoken: the checks on a signed token ---------- */
  W.jstoken = el => {
    const b = K.shell(el, 'Five checks on one token', 'Fill in the token and choose what happened to its signature. The request is DELETE /menu/Idli at the service desk, and it needs the scope menu.write.');
    b.innerHTML = `${row('scope', inp('s', 'menu.write', 'Scope', 130))} ${row('aud, made for', inp('a', 'desk', 'Audience', 80))} ${row('Minutes since it was made', inp('g', 3, 'Age in minutes', 60))}
      ${row('Signature', sel('k', 'Signature', [['ok', 'untouched'], ['ch', 'text changed afterwards'], ['no', 'removed, alg says none']], 'ok'))}
      <ul class="sv-list" data-list></ul><p style="margin:6px 0"><span class="jv-res" data-res>no answer yet</span></p>${FOOT}`;
    let steps = [];
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { rows: [], m: 'Press ▶ Play.' };
      list(b, 'list', st.rows.map(r => li(...r)).join(''), 'the token is still in the envelope');
      const o = $('[data-res]', b); o.textContent = st.res || 'no answer yet'; o.className = 'jv-res' + (st.res ? (st.res === '200' ? ' yes' : ' no') : '');
      msg(b, f, steps.length, st.m);
    }, 1300);
    function build() {
      const s = val(b, 's'), a = val(b, 'a'), g = int(b, 'g', 0, 100000, 3), k = val(b, 'k'), rows = [], has = s.split(/\s+/).includes('menu.write'); steps = [];
      const C = [['algorithm', k !== 'no', 'RS256, as agreed', 'none is not on our list', 'The header names the method of signing. The service accepts only the one it was set up for.'],
        ['signature', k !== 'ch', 'fits text and public key', 'does not fit the text', 'The service calculates with the public key whether exactly this text was signed.'],
        ['exp', g < 16, g < 15 ? `${many(15 - g, 'minute')} left` : 'just over, within the 60 seconds of tolerance', `over since ${many(g - 15, 'minute')}`, 'A token lives for 15 minutes here. One more minute is allowed, because two clocks never agree exactly.'],
        ['aud', a === 'desk', 'made for desk', `made for ${esc(a) || 'nobody'}`, 'The token names the service for which it was made.'],
        ['scope', has, 'contains menu.write', `is ${esc(s) || 'empty'}`, 'Now it is clear who is asking. The last question is what this token allows.']];
      for (const [n, ok, y, no, m] of C) {
        const res = ok ? (n === 'scope' ? '200' : '') : n === 'scope' ? '403' : '401';
        rows.push([ok ? 'ok' : 'bad', n, ok ? y : no]);
        steps.push({ rows: rows.map(x => x.slice()), res, m: m + (ok ? '' : ` The answer is <mark>${res}</mark>, ${n === 'scope' ? 'known but not allowed' : 'and the rest of the token is not believed'}.`) });
        if (!ok) break;
      }
      P.load(steps.length + 1);
    }
    watch(b, build); build();
  };

  /* ---------- jsowner: whose order is it ---------- */
  W.jsowner = el => {
    const b = K.shell(el, 'Whose order is it', 'Asha owns the orders 1 and 4, Ravi owns 2 and 3, and there is no other. Choose who asks, which number, and how the method protects itself.');
    b.innerHTML = `${row('Caller', sel('w', 'Caller', [['asha', 'asha, WAITER'], ['ravi', 'ravi, WAITER'], ['meera', 'meera, MANAGER']], 'asha'))} ${row('GET /orders/', inp('i', 2, 'Number of the order', 60))}
      ${row('Protection', sel('g', 'Protection', [['no', 'only logged in'], ['post', 'check the owner after loading'], ['q', 'search with number and name']], 'no'))}
      <ul class="sv-list" data-list></ul><p style="margin:6px 0"><span class="jv-res" data-res>no answer yet</span></p>${FOOT}`;
    let steps = [];
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { rows: [], m: 'Press ▶ Play.' };
      list(b, 'list', st.rows.map(r => li(...r)).join(''), 'nobody has asked');
      const o = $('[data-res]', b); o.textContent = st.res || 'no answer yet'; o.className = 'jv-res' + (st.res ? (st.bad ? ' no' : ' yes') : '');
      msg(b, f, steps.length, st.m);
    }, 1400);
    function build() {
      const w = val(b, 'w'), i = int(b, 'i', 0, 1e9, 2), g = val(b, 'g'), own = { 1: 'asha', 4: 'asha', 2: 'ravi', 3: 'ravi' }[i], boss = w === 'meera', rows = []; steps = [];
      const add = (r, m, res, bad) => { rows.push(r); steps.push({ rows: rows.map(x => x.slice()), m, res, bad }); };
      add(['ok', 'door', `${w} is logged in`], 'The password fits, and the address is open for everybody who is logged in. So far each protection looks the same.');
      if (g === 'q') {
        const hit = own && (boss || own === w);
        add([hit ? 'ok' : 'on', 'search', boss ? `id = ${i}, managers may see all` : `id = ${i} and guest = ${w}`], 'The name of the caller is part of the search. Rows of others are not even loaded.');
        add([hit ? 'ok' : 'on', 'result', hit ? `order ${i} of ${own}` : 'nothing found'], hit ? 'The row belongs to the caller, or the caller is a manager.' : `Nothing was found. The answer is the same for an order of somebody else and for one that does not exist, so <mark>the caller learns nothing</mark>.`, hit ? '200' : '404', !hit);
      } else {
        add([own ? 'on' : 'dim', 'load', own ? `order ${i} of ${own}` : `there is no order ${i}`], 'The method loads the row with this number.');
        if (!own) add(['on', 'result', 'nothing to give'], 'There is no such order. This answer should be a 404.', '404', true);
        else if (g === 'no') add([own === w || boss ? 'ok' : 'bad', 'result', `order ${i} is sent to ${w}`], own === w || boss ? 'This time it is all right. Now try the number of somebody else.' : `<mark>${w} reads the order of ${own}</mark>. The answer is a friendly 200, and no log shows an error.`, own === w || boss ? '200' : '200, and that is wrong', !(own === w || boss));
        else { const ok = own === w || boss; add([ok ? 'ok' : 'bad', 'rule', ok ? (own === w ? 'owner and caller are the same' : 'managers may see all') : `owner ${own}, caller ${w}`], ok ? 'The rule is fulfilled, and the order goes out.' : 'The rule stops the order on its way out. The 403 still tells the caller that an order with this number exists.', ok ? '200' : '403', !ok); }
      }
      P.load(steps.length + 1);
    }
    watch(b, build); build();
  };

  /* ---------- jsbrowser: cookies, foreign pages, CSRF and CORS ---------- */
  W.jsbrowser = el => {
    const b = K.shell(el, 'Who made the browser send this', 'Asha is logged in at the shop and has a second page open. Choose who sends the POST to the shop, how Asha is recognised and which protections are on.');
    b.innerHTML = `${row('Sent by', sel('f', 'Sender', [['own', 'the page of the shop'], ['form', 'a form on a foreign page'], ['js', 'a script on a foreign page, with JSON']], 'form'))}
      ${row('Recognised by', sel('p', 'Proof of login', [['ck', 'a session cookie'], ['hd', 'a token in the Authorization header']], 'ck'))}
      ${row('Protection', chips('o', [['csrf', 'CSRF check', 0], ['same', 'SameSite=Lax', 0], ['cors', 'CORS allows every origin', 0]]))}
      <ul class="sv-list" data-list></ul><p style="margin:6px 0"><span class="jv-res" data-res>no answer yet</span></p>${FOOT}`;
    let steps = [];
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { rows: [], m: 'Press ▶ Play.' };
      list(b, 'list', st.rows.map(r => li(...r)).join(''), 'both pages are open');
      const o = $('[data-res]', b); o.textContent = st.res || 'no answer yet'; o.className = 'jv-res' + (st.res ? (st.bad ? ' no' : ' yes') : '');
      msg(b, f, steps.length, st.m);
    }, 1500);
    function build() {
      const f = val(b, 'f'), ck = val(b, 'p') === 'ck', on = k => isOn(b, 'o', k), rows = []; steps = [];
      const add = (r, m, res, bad) => { rows.push(r); steps.push({ rows: rows.map(x => x.slice()), m, res, bad }); };
      const own = f === 'own';
      add(['on', own ? 'page of the shop' : 'foreign page', f === 'js' ? 'a script calls fetch' : own ? 'Asha presses Order' : 'sends a hidden form by itself'], own ? 'Asha presses the button. Her own page builds the request.' : 'Asha pressed nothing. She only opened the foreign page.');
      if (f === 'js') {
        add([on('cors') ? 'ok' : 'bad', 'browser asks first', on('cors') ? 'the shop allows this origin' : 'the shop does not allow this origin'], `A foreign script wants to send JSON. The browser asks the shop first with OPTIONS. ${on('cors') ? 'The shop allows every origin, so the browser goes on.' : 'The shop does not name this origin, so <mark>the browser does not send the POST</mark>.'}`, on('cors') ? '' : 'stopped by the browser', false);
        if (!on('cors')) { P.load(steps.length + 1); return; }
      }
      const sent = own || (ck && !on('same'));
      add([sent ? 'ok' : 'on', ck ? 'cookie' : 'Authorization header', sent ? 'goes along' : 'stays at home'], ck ? (own ? 'The browser adds the cookie of the shop.' : on('same') ? 'The request comes from another site and is a POST. With SameSite=Lax the browser leaves the cookie out.' : 'The browser adds the cookie of the shop <mark>although another page made the request</mark>. That is the whole problem.') : own ? 'The script of the shop puts the token into the header.' : 'Nobody adds this header by itself, and the foreign page does not know the token.');
      if (!sent) add(['ok', 'shop', '401, no login'], 'The shop sees a request without a login and refuses it. Nothing happened.', '401, Asha is safe', false);
      else {
        if (ck && on('csrf')) add([own ? 'ok' : 'bad', 'CSRF check', own ? 'the token in the header fits' : 'no token in the header'], own ? 'The page of the shop read the second cookie and copied it into a header. A foreign page cannot read it.' : 'The cookie is there, but the copy in the header is missing. A foreign page cannot read the cookies of the shop.', own ? '' : '403, Asha is safe', false);
        if (own || !(ck && on('csrf'))) add([own ? 'ok' : 'bad', 'shop', 'an order for asha'], own ? 'The order is placed, as Asha wanted.' : 'The shop sees a valid login and places the order. <mark>Asha has bought something without knowing it.</mark>', own ? '200' : '200, and that is wrong', !own);
      }
      P.load(steps.length + 1);
    }
    wireChips(b, 'o', build); watch(b, build); build();
  };
})();
