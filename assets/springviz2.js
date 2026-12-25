/* ===== Interactive animations for the Spring Boot chapters on validation, data, migrations and security =====
   Loaded after assets/springviz.js, which also brings the styles (sv-...).
   <div class="viz" data-viz="jcascade"></div>   an order with an address and lines: which boxes does the validator open
   <div class="viz" data-viz="jgroups"></div>    validation groups: a rule counts only if its group was asked for
   <div class="viz" data-viz="jadvice"></div>    which @ExceptionHandler answers an exception: the closest type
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
})();
