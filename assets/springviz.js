/* ===== Interactive animations for the Spring Boot chapters, added to the shared VIZ widgets (assets/viz.js) =====
   Every widget takes the reader's own input and replays what Spring does with it, step by step.
   <div class="viz" data-viz="jboot"></div>      the auto configurations Boot checks at start up, and why each one matches or not
   <div class="viz" data-viz="jprops"></div>     one setting looked up in every source, strongest first
   <div class="viz" data-viz="jbeans"></div>     the bean container finding, creating and wiring beans, and the errors when it cannot
   <div class="viz" data-viz="jpick"></div>      which bean fills one constructor parameter: type, qualifier, primary, parameter name
   <div class="viz" data-viz="jscope"></div>     singleton and prototype, injected once or asked for again
   <div class="viz" data-viz="jproxy"></div>     a call going through a Spring proxy, and the self call that skips it
   <div class="viz" data-viz="jdispatch"></div>  one HTTP request on its way through Tomcat, the filters and the DispatcherServlet
   <div class="viz" data-viz="jversion"></div>   which mapping answers which API version, or 400
   <div class="viz" data-viz="jvalid"></div>     Bean Validation checking a request field by field, then the ProblemDetail answer
   The words around each animation (question, rule, takeaway) are in assets/why/java.js. */
(() => {
  const K = VIZ.kit, W = VIZ.widgets, esc = K.esc, $ = K.$;
  const row = (label, inner) => `<div class="vz-row"><span class="jv-lbl">${label}</span>${inner}</div>`;
  const msg = (b, f, n, m) => { $('.vz-msg', b).innerHTML = f ? `<b>Step ${f} of ${n}.</b> ${m}` : m; };
  /* toggle chips: [key, label, on] */
  const chips = (name, items) => `<div class="sv-chips" data-chips="${name}">${items.map(([k, t, on]) => `<button type="button" class="sv-chip${on ? ' on' : ''}" data-c="${k}" aria-pressed="${on ? 'true' : 'false'}">${t}</button>`).join('')}</div>`;
  const wireChips = (b, name, cb) => $(`[data-chips="${name}"]`, b).addEventListener('click', e => {
    const c = e.target.closest('button'); if (!c) return;
    const on = !c.classList.contains('on'); c.classList.toggle('on', on); c.setAttribute('aria-pressed', on ? 'true' : 'false'); cb();
  });
  const isOn = (b, name, k) => !!$(`[data-chips="${name}"] [data-c="${k}"].on`, b);
  if (!document.getElementById('sv-css')) {
    const st = document.createElement('style'); st.id = 'sv-css';
    st.textContent = `.sv-chips{display:flex;flex-wrap:wrap;gap:6px;margin:4px 0}
.sv-chip{border:1.5px solid var(--line);background:var(--surface);color:var(--ink2);border-radius:999px;padding:4px 12px;font:inherit;font-size:13px;font-weight:800;cursor:pointer}
.sv-chip.on{background:var(--ok);border-color:var(--ok-line);color:var(--ink)}
.sv-list{list-style:none;margin:6px 0;padding:0;display:grid;gap:6px}
.sv-list li{border:1.5px solid var(--box-line);background:var(--box);border-radius:10px;padding:6px 10px;font-size:13.5px;transition:all .3s;overflow-wrap:anywhere}
.sv-list li b{font-family:var(--font-mono);font-size:12.5px}
.sv-list li.on{background:var(--hl);border-color:var(--hl-line)}
.sv-list li.ok{background:var(--ok);border-color:var(--ok-line)}
.sv-list li.bad{background:var(--bad);border-color:var(--bad-line)}
.sv-list li.dim{opacity:.55}
.sv-list li small{display:block;color:var(--ink2);font-size:12.5px}
.sv-pipe{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:8px 0}
.sv-pipe .jv-node{font-size:12px;padding:5px 9px}
.sv-pipe .jv-node.bad{background:var(--bad);border-color:var(--bad-line)}
.sv-pipe i{font-style:normal;color:var(--ink2);font-weight:800}
.sv-out{white-space:pre-wrap;overflow-wrap:anywhere;padding:8px 12px;min-height:60px;max-height:280px}
.sv-sel{border:1.5px solid var(--line);background:var(--surface);color:var(--ink);border-radius:10px;padding:6px 8px;font:inherit;font-weight:700}`;
    document.head.appendChild(st);
  }

  /* ---------- jboot: which auto configurations match ---------- */
  W.jboot = el => {
    const b = K.shell(el, 'Which auto configurations switch on', 'Choose the jars on your classpath, add your own bean or a setting, then press Play. Boot checks each auto configuration, the same way the conditions report says.');
    b.innerHTML = `${row('Jars on the classpath', chips('jar', [['web', 'spring-boot-starter-webmvc', 1], ['jdbc', 'spring-boot-starter-jdbc + h2', 0], ['aop', 'spring-boot-starter-aspectj', 0]]))}
      ${row('Your own code', chips('you', [['mapper', '@Bean JsonMapper', 0], ['wl', 'spring.web.error.whitelabel.enabled=false', 0]]))}
      <ul class="sv-list" data-list></ul>
      <p style="margin:6px 0"><span class="jv-res yes" data-pos>0 matched</span> <span class="jv-res no" data-neg>0 did not match</span></p>
      <div class="vz-msg" aria-live="polite"></div><div class="vz-p"></div>`;
    const AC = [
      ['DispatcherServletAutoConfiguration', 'web'], ['TomcatServletWebServerAutoConfiguration', 'web'], ['JacksonAutoConfiguration#jacksonJsonMapper', 'web'],
      ['ErrorMvcAutoConfiguration.WhitelabelErrorViewConfiguration', 'web'], ['DataSourceAutoConfiguration', 'jdbc'], ['AopAutoConfiguration.AspectJAutoProxyingConfiguration', 'aop']];
    let steps = [];
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { res: {}, on: -1, m: 'Press ▶ Play.' };
      $('[data-list]', b).innerHTML = AC.map(([n], i) => { const r = st.res[i]; return `<li class="${i === st.on ? 'on' : r ? (r.ok ? 'ok' : 'bad') : ''}"><b>${n}</b>${r ? `<small>${r.why}</small>` : ''}</li>`; }).join('');
      const v = Object.values(st.res);
      $('[data-pos]', b).textContent = v.filter(r => r.ok).length + ' matched';
      $('[data-neg]', b).textContent = v.filter(r => !r.ok).length + ' did not match';
      msg(b, f, steps.length, st.m);
    }, 1300);
    function build() {
      const web = isOn(b, 'jar', 'web'), jdbc = isOn(b, 'jar', 'jdbc'), aop = isOn(b, 'jar', 'aop'), mine = isOn(b, 'you', 'mapper'), wl = isOn(b, 'you', 'wl');
      const res = {};
      steps = [{ res: {}, on: -1, m: 'SpringApplication.run starts the container. Your own classes become beans first, then Boot reads its list of auto configurations and checks the conditions on each one.' }];
      const add = (i, ok, why, m) => { steps.push({ res: { ...res }, on: i, m }); res[i] = { ok, why }; steps.push({ res: { ...res }, on: -1, m: (ok ? 'It matched, so its beans are created. ' : 'It did not match, so Boot skips it. ') + why }); };
      add(0, web, web ? '@ConditionalOnClass found required class DispatcherServlet' : '@ConditionalOnClass did not find required class DispatcherServlet',
        'DispatcherServletAutoConfiguration asks one question first. Is the class org.springframework.web.servlet.DispatcherServlet on the classpath?');
      add(1, web, web ? '@ConditionalOnClass found Tomcat, and @ConditionalOnMissingBean did not find your own ServletWebServerFactory' : '@ConditionalOnClass did not find required class org.apache.catalina.startup.Tomcat',
        'The Tomcat auto configuration checks for the Tomcat classes. It also checks that you did not make your own web server factory.');
      add(2, web && !mine, !web ? '@ConditionalOnClass did not find required class tools.jackson.databind.json.JsonMapper' : mine ? '@ConditionalOnMissingBean found your bean of type JsonMapper, so Boot backs off and uses yours' : '@ConditionalOnMissingBean did not find any JsonMapper bean, so Boot makes one',
        'Jackson 3 needs a JsonMapper. Boot makes one only if the class is there and you did not already make your own.');
      add(3, web && !wl, !web ? 'ErrorMvcAutoConfiguration needs Spring MVC on the classpath' : wl ? '@ConditionalOnBooleanProperty (spring.web.error.whitelabel.enabled=true) did not match, your setting is false' : '@ConditionalOnBooleanProperty (spring.web.error.whitelabel.enabled=true) matched, true is the default',
        'The white label error page is switched by a setting. Boot reads spring.web.error.whitelabel.enabled, which is true unless you say otherwise.');
      add(4, jdbc, jdbc ? '@ConditionalOnClass found DataSource and EmbeddedDatabaseType, so a HikariCP pool to the H2 database is made' : 'Not in the report at all. Since Boot 4 this auto configuration lives in the spring-boot-jdbc module, and only the JDBC starter brings that module',
        'DataSourceAutoConfiguration would make a database connection pool. It needs the JDBC classes and its own Boot module.');
      add(5, aop, aop ? '@ConditionalOnClass found required class org.aspectj.weaver.Advice' : '@ConditionalOnClass did not find required class org.aspectj.weaver.Advice',
        'AspectJ proxies need the AspectJ weaver jar. The aspectj starter brings it.');
      const pos = Object.values(res).filter(r => r.ok).length;
      steps.push({ res: { ...res }, on: -1, m: `The report is ready: ${pos} of ${AC.length} matched. Start your own app with <code>--debug</code> to print the full CONDITIONS EVALUATION REPORT, with every positive and negative match.` });
      P.load(steps.length + 1);
    }
    wireChips(b, 'jar', build); wireChips(b, 'you', build);
    build();
  };

  /* ---------- jprops: one setting, looked up from the strongest source down ---------- */
  W.jprops = el => {
    const b = K.shell(el, 'Where does app.greeting come from', 'Type a value for each source or leave the box empty, then press Play. Boot asks the strongest source first and stops at the first answer.');
    const S = [['arg', 'Command line argument', '--app.greeting=', ''], ['env', 'Environment variable', 'APP_GREETING=', 'Vanakkam'], ['out', 'yaml beside the jar', 'config/application.yaml', ''], ['in', 'yaml inside the jar', 'application.yaml', 'Hello'], ['def', 'Default in the code', '${app.greeting:...}', '']];
    b.innerHTML = `${S.map(([k, t, , v]) => row(t, `<input class="jv-in" data-in="${k}" value="${v}" placeholder="not set" aria-label="${t}" style="width:170px">`)).join('')}
      <ul class="sv-list" data-list></ul>
      <p style="margin:6px 0"><span class="jv-res" data-res>no value yet</span></p>
      <div class="vz-msg" aria-live="polite"></div><div class="vz-p"></div>`;
    let steps = [];
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { on: -1, seen: {}, res: '', m: 'Press ▶ Play.' };
      $('[data-list]', b).innerHTML = S.map(([, t, how], i) => { const r = st.seen[i]; return `<li class="${i === st.on ? 'on' : r === 'hit' ? 'ok' : r ? 'dim' : ''}"><b>${esc(how)}</b><small>${i + 1}. ${t}${r === 'hit' ? ', found here' : r === 'miss' ? ', not set' : r === 'skip' ? ', never asked' : ''}</small></li>`; }).join('');
      const o = $('[data-res]', b); o.textContent = st.res || 'no value yet'; o.className = 'jv-res' + (st.res ? (st.fail ? ' no' : ' yes') : '');
      msg(b, f, steps.length, st.m);
    }, 1300);
    function build() {
      const val = S.map(([k]) => $(`[data-in="${k}"]`, b).value.trim()), seen = {};
      steps = [{ on: -1, seen: {}, res: '', m: 'The controller asks for app.greeting. Boot holds all its sources in one list, ordered from strong to weak.' }];
      let hit = -1;
      for (let i = 0; i < S.length && hit < 0; i++) {
        steps.push({ on: i, seen: { ...seen }, res: '', m: `Boot asks source ${i + 1}, ${S[i][1].replace(/^[A-Z](?=[a-z])/, c => c.toLowerCase())}. ${val[i] ? 'It has a value.' : 'The setting is not there, so the search goes on.'}` });
        if (val[i]) hit = i; else seen[i] = 'miss';
      }
      if (hit < 0) steps.push({ on: -1, seen: { ...seen }, fail: 1, res: 'the app does not start', m: 'No source knows the setting and the code gives no default. The start fails with <mark>Could not resolve placeholder \'app.greeting\'</mark>.' });
      else {
        seen[hit] = 'hit';
        const weak = []; for (let i = hit + 1; i < S.length; i++) { seen[i] = 'skip'; if (val[i]) weak.push(esc(val[i])); }
        steps.push({ on: -1, seen: { ...seen }, res: 'app.greeting = ' + val[hit], m: `The search stops. The value is <mark>${esc(val[hit])}</mark>. ${weak.length ? `The weaker value${weak.length > 1 ? 's' : ''} ${weak.join(' and ')} ${weak.length > 1 ? 'were' : 'was'} never looked at.` : 'No weaker source had a value.'}` });
      }
      P.load(steps.length + 1);
    }
    b.querySelectorAll('[data-in]').forEach(i => i.addEventListener('input', build));
    build();
  };

  /* ---------- jbeans: the container finds, creates and wires the staff ---------- */
  W.jbeans = el => {
    const b = K.shell(el, 'The container hires and wires your beans', 'Decide how many PaymentGateway beans exist and the scope of Kitchen, then press Play. Watch the container create each bean after the beans it needs.');
    b.innerHTML = `${K.seg('gw', [['0', 'No gateway'], ['1', 'UpiGateway only'], ['2', 'Upi and Card'], ['2p', 'Upi (@Primary) and Card']], '1')}
      ${K.seg('sc', [['singleton', 'Kitchen: singleton'], ['prototype', 'Kitchen: prototype']], 'singleton')}
      <div class="jv-grid2"><div><b>Classes found by the scan</b><ul class="sv-list" data-defs></ul></div><div><b>The container now holds</b><ul class="sv-list" data-made></ul></div></div>
      <div class="vz-msg" aria-live="polite"></div><div class="vz-p"></div>`;
    let gw = '1', sc = 'singleton', steps = [];
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { defs: [], made: [], on: '', bad: '', m: 'Press ▶ Play.' };
      $('[data-defs]', b).innerHTML = st.defs.map(d => `<li class="${d.n === st.on ? 'on' : d.n === st.bad ? 'bad' : ''}"><b>${d.n}</b><small>${d.s}</small></li>`).join('') || '<li class="dim">nothing yet</li>';
      $('[data-made]', b).innerHTML = st.made.map(d => `<li class="ok"><b>${d}</b></li>`).join('') || '<li class="dim">no beans yet</li>';
      msg(b, f, steps.length, st.m);
    }, 1300);
    function build() {
      const defs = [{ n: 'Kitchen', s: `@Component, ${sc}, needs nothing` }];
      if (gw !== '0') defs.push({ n: 'UpiGateway', s: `@Component implements PaymentGateway${gw === '2p' ? ', @Primary' : ''}` });
      if (gw === '2' || gw === '2p') defs.push({ n: 'CardGateway', s: '@Component implements PaymentGateway' });
      defs.push({ n: 'OrderService', s: '@Service, constructor needs Kitchen and PaymentGateway' }, { n: 'OrderController', s: '@RestController, constructor needs OrderService' });
      const made = [];
      steps = [];
      const add = (m, on = '', bad = '', upTo = defs.length) => steps.push({ defs: defs.slice(0, upTo), made: made.slice(), on, bad, m });
      for (let i = 1; i <= defs.length; i++) add(`Component scan finds ${defs[i - 1].n}. It writes down a bean definition: a recipe that says how to make it, not the object itself.`, defs[i - 1].n, '', i);
      add('All recipes are known. The container now creates singletons, and for each one it first creates the beans its constructor needs.');
      made.push('kitchen');
      add(sc === 'singleton' ? 'Kitchen needs nothing, so it is created first. One Kitchen object is kept and shared by everyone.' : 'Kitchen is prototype scoped. The container does not keep one, it makes a new Kitchen each time someone asks.', 'Kitchen');
      if (sc === 'prototype') made.pop();
      if (gw === '0') {
        add('OrderService needs a PaymentGateway. The container looks for a bean of that type and finds none.', 'OrderService', 'OrderService');
        add('Start up stops with <mark>APPLICATION FAILED TO START</mark>: Parameter 1 of constructor in OrderService required a bean of type PaymentGateway that could not be found. Add a @Component that implements it.', '', 'OrderService');
        P.load(steps.length + 1); return;
      }
      made.push('upiGateway'); add('UpiGateway is a PaymentGateway with no needs of its own. It is created.', 'UpiGateway');
      if (gw !== '1') { made.push('cardGateway'); add('CardGateway is created too. Now two beans have the type PaymentGateway.', 'CardGateway'); }
      if (gw === '2') {
        add('OrderService asks for one PaymentGateway and two are found. The container will not guess.', 'OrderService', 'OrderService');
        add('Start up stops with <mark>APPLICATION FAILED TO START</mark>: Parameter 1 of constructor in OrderService required a single bean, but 2 were found. Mark one @Primary, or name the one you want with @Qualifier.', '', 'OrderService');
        P.load(steps.length + 1); return;
      }
      add(`OrderService is next. The container passes ${sc === 'singleton' ? 'the shared Kitchen' : 'a brand new Kitchen'} and ${gw === '2p' ? 'UpiGateway, because it is @Primary' : 'UpiGateway, the only gateway'} into its constructor.`, 'OrderService');
      made.push('orderService');
      add('OrderService exists, with both helpers already inside. Its fields can be final, because they were set in the constructor.', 'OrderService');
      made.push('orderController');
      add('OrderController gets the OrderService through its constructor. Every bean is wired, so Tomcat can start taking requests.', 'OrderController');
      add(`Done: ${made.length} singletons in the container${sc === 'prototype' ? ', and Kitchen is made fresh for each bean that asks' : ''}. You never wrote <code>new</code> for any of them.`);
      P.load(steps.length + 1);
    }
    K.wireSeg(b, 'gw', v => { gw = v; build(); });
    K.wireSeg(b, 'sc', v => { sc = v; build(); });
    build();
  };

  /* ---------- jpick: which bean fills one constructor parameter ---------- */
  W.jpick = el => {
    const b = K.shell(el, 'Which gateway will be injected', 'Choose the beans and the hints, then press Play. The container narrows the candidates step by step and stops when exactly one is left.');
    b.innerHTML = `${row('Beans', chips('bean', [['upi', 'upiGateway', 1], ['card', 'cardGateway', 1], ['fake', 'fakeGateway', 0]]))}
      ${row('@Primary on', K.seg('prim', [['', 'none'], ['upi', 'upiGateway'], ['card', 'cardGateway']], ''))}
      ${row('@Qualifier', K.seg('qual', [['', 'none'], ['card', '"cardGateway"']], ''))}
      ${row('Parameter name', K.seg('par', [['payments', 'payments'], ['upiGateway', 'upiGateway']], 'payments'))}
      <pre class="jv-code sv-out" data-want style="min-height:0"></pre>
      <ul class="sv-list" data-list></ul>
      <p style="margin:6px 0"><span class="jv-res" data-res>not decided yet</span></p>
      <div class="vz-msg" aria-live="polite"></div><div class="vz-p"></div>`;
    let prim = '', qual = '', par = 'payments', steps = [];
    const NAME = { upi: 'upiGateway', card: 'cardGateway', fake: 'fakeGateway' };
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { left: null, m: 'Press ▶ Play.' };
      const have = ['upi', 'card', 'fake'].filter(k => isOn(b, 'bean', k));
      $('[data-want]', b).textContent = `OrderService(${qual ? '@Qualifier("cardGateway") ' : ''}PaymentGateway ${par})`;
      $('[data-list]', b).innerHTML = ['kitchen', ...have].map(k => { const out = st.left && !st.left.includes(k); return `<li class="${st.win === k ? 'ok' : out ? 'dim' : ''}"><b>${NAME[k] || k}</b><small>${k === 'kitchen' ? 'a Kitchen' : 'a PaymentGateway'}${prim === k ? ', @Primary' : ''}${out ? ', out' : ''}</small></li>`; }).join('');
      const o = $('[data-res]', b); o.textContent = st.res || 'not decided yet'; o.className = 'jv-res' + (st.res ? (st.win ? ' yes' : ' no') : '');
      msg(b, f, steps.length, st.m);
    }, 1400);
    function build() {
      let left = ['upi', 'card', 'fake'].filter(k => isOn(b, 'bean', k));
      steps = [{ left: null, m: 'The container wants to call this constructor. It must find one bean for the parameter.' }];
      const end = () => P.load(steps.length + 1);
      const win = (k, why) => { steps.push({ left: [k], win: k, res: NAME[k] + ' is injected', m: `${why} <mark>${NAME[k]}</mark> goes into the constructor.` }); end(); };
      steps.push({ left: left.slice(), m: `Question 1 is the type. Every bean that is not a PaymentGateway drops out, and ${left.length === 1 ? '1 candidate is' : left.length + ' candidates are'} left.` });
      if (!left.length) { steps.push({ left: [], res: 'the start fails', m: 'Nobody can do the job. The start stops with <mark>required a bean of type PaymentGateway that could not be found</mark>.' }); end(); return; }
      if (qual) {
        left = left.filter(k => k === 'card');
        steps.push({ left: left.slice(), m: 'Question 2 is the qualifier. Only a bean named cardGateway may stay, whatever else is marked.' });
        if (!left.length) { steps.push({ left: [], res: 'the start fails', m: 'There is no bean with that name, so nobody is left. A qualifier is a strict wish, and <mark>the start fails</mark>.' }); end(); return; }
      }
      if (left.length === 1) { win(left[0], 'Exactly one is left, so the search is over.'); return; }
      steps.push({ left: left.slice(), m: `${qual ? '' : 'There is no qualifier. '}Question 3 is the primary mark. ${prim && left.includes(prim) ? NAME[prim] + ' carries @Primary.' : 'None of the candidates carries @Primary.'}` });
      if (prim && left.includes(prim)) { win(prim, 'The usual one wins when nobody says more.'); return; }
      const byName = left.find(k => NAME[k] === par);
      steps.push({ left: left.slice(), m: `Question 4 is the name of the parameter, ${par}. ${byName ? 'A bean with this very name exists.' : 'No bean has this name.'}` });
      if (byName) { win(byName, 'The parameter name decides.'); return; }
      steps.push({ left: left.slice(), res: 'the start fails', m: `No question is left and there are still ${left.length} candidates. The start stops with <mark>required a single bean, but ${left.length} were found</mark>.` }); end();
    }
    wireChips(b, 'bean', build);
    K.wireSeg(b, 'prim', v => { prim = v; build(); }); K.wireSeg(b, 'qual', v => { qual = v; build(); }); K.wireSeg(b, 'par', v => { par = v; build(); });
    build();
  };

  /* ---------- jscope: how many plates are made ---------- */
  W.jscope = el => {
    const b = K.shell(el, 'How many plates are made', 'Choose the scope of Plate, how the waiter gets a plate, and the number of guests. Then press Play and count.');
    b.innerHTML = `${row('Scope of Plate', K.seg('sc', [['prototype', 'prototype'], ['singleton', 'singleton']], 'prototype'))}
      ${row('The waiter uses', K.seg('how', [['once', 'the injected plate'], ['fresh', 'plates.getObject()']], 'once'))}
      ${row('Guests', '<input class="jv-in" type="number" min="1" max="6" data-in="n" value="3" aria-label="Guests" style="width:80px">')}
      <div class="jv-grid2"><div><b>Plates that exist</b><ul class="sv-list" data-plates></ul></div><div><b>Who eats from which plate</b><ul class="sv-list" data-guests></ul></div></div>
      <div class="vz-msg" aria-live="polite"></div><div class="vz-p"></div>`;
    let sc = 'prototype', how = 'once', steps = [];
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { p: 0, g: [], on: 0, m: 'Press ▶ Play.' };
      $('[data-plates]', b).innerHTML = Array.from({ length: st.p }, (_, i) => `<li class="${i + 1 === st.on ? 'on' : 'ok'}"><b>Plate ${i + 1}</b></li>`).join('') || '<li class="dim">none yet</li>';
      $('[data-guests]', b).innerHTML = st.g.map((x, i) => `<li><b>guest ${i + 1}</b><small>plate ${x}</small></li>`).join('') || '<li class="dim">no guests yet</li>';
      msg(b, f, steps.length, st.m);
    }, 1200);
    function build() {
      const n = Math.max(1, Math.min(6, Math.round(+$('[data-in="n"]', b).value) || 1));
      const g = []; let p = 1;
      steps = [{ p: 0, g: [], on: 0, m: 'The container creates the waiter. The waiter is a singleton, so this happens once.' }];
      steps.push({ p, g: [], on: 1, m: how === 'once' ? 'The constructor of the waiter asks for a Plate. That is one wish, and plate 1 is made.' : sc === 'singleton' ? 'The shared plate is made at the start, like every singleton. The waiter holds an ObjectProvider, a handle to ask with.' : 'The waiter gets an ObjectProvider, a handle to ask with. No plate is needed for that.' });
      if (how === 'fresh' && sc === 'prototype') { p = 0; steps[1].p = 0; steps[1].on = 0; }
      for (let i = 1; i <= n; i++) {
        if (how === 'fresh' && sc === 'prototype') { p++; g.push(p); steps.push({ p, g: g.slice(), on: p, m: `Guest ${i} arrives and the waiter calls getObject(). A prototype is made new for each wish, so plate ${p} is made.` }); }
        else { g.push(1); steps.push({ p, g: g.slice(), on: 1, m: how === 'once' ? `Guest ${i} arrives. The waiter uses the plate from his constructor, and that is plate 1.` : `Guest ${i} arrives and the waiter calls getObject(). The bean is a singleton, so the container returns plate 1 again.` }); }
      }
      steps.push({ p, g: g.slice(), on: 0, m: `<mark>${n} guest${n > 1 ? 's' : ''}, ${p} plate${p > 1 ? 's' : ''}</mark>. ${p === n && n > 1 ? 'Every guest had a clean plate, because every guest caused a wish of its own.' : how === 'once' && sc === 'prototype' ? 'The scope is prototype, and still all share one plate, because the container was asked only once.' : 'All share the one object.'}` });
      P.load(steps.length + 1);
    }
    $('[data-in="n"]', b).addEventListener('input', build);
    K.wireSeg(b, 'sc', v => { sc = v; build(); }); K.wireSeg(b, 'how', v => { how = v; build(); });
    build();
  };

  /* ---------- jproxy: through the proxy, and around it ---------- */
  W.jproxy = el => {
    const b = K.shell(el, 'A call through a Spring proxy', 'Choose who calls the method, then press Play. The proxy runs the extra work (here a timer, like @Transactional opens a transaction) only when the call goes through it.');
    b.innerHTML = `${K.seg('who', [['ctrl', 'OrderController calls orders.place()'], ['self', 'place() calls this.audit()']], 'ctrl')}
      <div class="sv-pipe" data-pipe></div>
      <pre class="jv-code sv-out" data-log></pre>
      <div class="vz-msg" aria-live="polite"></div><div class="vz-p"></div>`;
    let who = 'ctrl', steps = [];
    const NODES = [['caller', 'Caller'], ['proxy', 'OrderService$$SpringCGLIB$$0'], ['aspect', 'TimingAspect'], ['target', 'real OrderService']];
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { on: [], log: [], m: 'Press ▶ Play.' };
      $('[data-pipe]', b).innerHTML = NODES.map(([k, t]) => `<span class="jv-node${st.on.includes(k) ? ' on' : ''}${st.skip && k === 'aspect' ? ' bad' : ''}">${t}</span>`).join('<i>→</i>');
      $('[data-log]', b).textContent = st.log.join('\n') || '(nothing printed yet)';
      msg(b, f, steps.length, st.m);
    }, 1300);
    function build() {
      const log = [];
      steps = [];
      const add = (on, m, line, skip) => { if (line) log.push(line); steps.push({ on, log: log.slice(), m, skip }); };
      add(['caller'], 'The controller holds a field of type OrderService. The object in it is not your class, it is a proxy that Spring made at start up.');
      add(['caller', 'proxy'], 'The call lands on the proxy first. The proxy is a subclass of OrderService made by CGLIB.');
      add(['proxy', 'aspect'], 'The proxy runs the advice before the method. Here the timing aspect notes the start time.', 'timing: start place');
      add(['aspect', 'target'], 'The advice calls proceed(), and the real place() method runs.', 'placing order for 2 dosas');
      if (who === 'self') {
        add(['target'], 'Inside place(), the code calls this.audit(). The word this means the real object, not the proxy.', '');
        add(['target'], 'So audit() runs with no proxy in between. Its advice is skipped, and nothing is timed for it.', 'audit: order written to the log', true);
        add(['proxy', 'aspect'], 'Back in the aspect, place() is finished and the timing line prints. Only the outer call was advised.', 'timing: place took 3 ms');
        add([], 'This self call trap also hits @Transactional, @Async and @Cacheable. Move the method to another bean, or call it through the injected proxy, if it needs the advice.');
      } else {
        add(['proxy', 'aspect'], 'The method returns to the advice, which prints how long it took.', 'timing: place took 3 ms');
        add(['caller'], 'The result goes back to the controller. The caller never knew a proxy was there.');
        add([], '@Transactional works the same way: the proxy starts a transaction before the call and commits or rolls back after it.');
      }
      P.load(steps.length + 1);
    }
    K.wireSeg(b, 'who', v => { who = v; build(); });
    build();
  };

  /* ---------- jdispatch: one request through the reception desk ---------- */
  W.jdispatch = el => {
    const b = K.shell(el, 'One request through Spring MVC', 'Write your own request or pick one, then press Play. Follow it from Tomcat through the filters and the DispatcherServlet to your controller and back.');
    b.innerHTML = `${row('Request', `<select class="sv-sel" data-in="m" aria-label="Method"><option>GET</option><option>POST</option><option>PUT</option><option>DELETE</option></select> <input class="jv-in" data-in="p" aria-label="Path" value="/dishes/2" style="width:210px">`)}
      ${row('Examples', '<span class="sv-chips" data-ex>' + ['/dishes/2', '/dishes/abc', '/dishes/99', '/dishes?maxPrice=100', '/drinks'].map(p => `<button type="button" class="sv-chip" data-p="${p}">${p}</button>`).join('') + '</span>')}
      ${row('Accept', K.seg('acc', [['json', 'application/json'], ['xml', 'application/xml']], 'json'))}
      ${row('Body (POST)', '<input class="jv-in" data-in="body" aria-label="Body" value=\'{"name":"Vada","price":40,"veg":true}\' style="width:300px;max-width:100%">')}
      <div class="sv-pipe" data-pipe></div>
      <pre class="jv-code sv-out" data-out></pre>
      <div class="vz-msg" aria-live="polite"></div><div class="vz-p"></div>`;
    const NODES = [['tomcat', 'Tomcat thread'], ['filters', 'Filters'], ['ds', 'DispatcherServlet'], ['map', 'HandlerMapping'], ['args', 'Argument resolvers'], ['ctrl', 'DishController'], ['conv', 'Jackson converter']];
    const DISHES = [{ id: 1, name: 'Masala dosa', price: 120, veg: true }, { id: 2, name: 'Idli', price: 60, veg: true }, { id: 3, name: 'Chicken biryani', price: 260, veg: false }];
    let acc = 'json', steps = [];
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { on: '', done: [], bad: '', out: '', m: 'Press ▶ Play.' };
      $('[data-pipe]', b).innerHTML = NODES.map(([k, t]) => `<span class="jv-node${k === st.on ? ' on' : ''}${st.done.includes(k) ? ' ok' : ''}${k === st.bad ? ' bad' : ''}">${t}</span>`).join('<i>→</i>');
      $('[data-out]', b).textContent = st.out || '(no response yet)';
      msg(b, f, steps.length, st.m);
    }, 1300);
    function script() {
      const m = $('[data-in="m"]', b).value, [path, query = ''] = ($('[data-in="p"]', b).value.trim() || '/').split('?'), body = $('[data-in="body"]', b).value.trim();
      const done = [];
      steps = [];
      const add = (on, mm, out = '', bad = '') => { steps.push({ on, done: done.slice(), bad, out, m: mm }); if (on && !bad) done.push(on); };
      const fail = (on, code, title, mm, extra = '') => {
        const out = code === 406 ? 'HTTP/1.1 406' : `HTTP/1.1 ${code}\n${extra}Content-Type: application/json\n\n{"timestamp":"...","status":${code},"error":"${title}","path":"${path}"}`;
        add(on, mm, out, on);
        add('', `The answer is <mark>${code} ${title}</mark>. ${on === 'ctrl' || on === 'conv' ? 'Your method did run this time.' : 'Your method never ran.'}`, out, on);
      };
      add('tomcat', `Tomcat reads <code>${esc(m)} ${esc(path)}</code> from the network. One worker thread, such as http-nio-8080-exec-1, carries this request all the way.`);
      add('filters', 'The request passes the filters, one after the other. Your own filter and those of Spring Security stand here.');
      add('ds', 'The DispatcherServlet is the reception desk. Every request comes to this one object, and it asks others to do each part.');
      const one = path.match(/^\/dishes\/([^/]+)$/), all = path === '/dishes';
      if (!one && !all) return fail('map', 404, 'Not Found', `No controller has a mapping for <code>${esc(path)}</code>. The last entry in the directory looks for a static file of that name, and there is none.`);
      const allowed = all ? ['GET', 'POST'] : ['GET', 'DELETE'];
      if (!allowed.includes(m)) return fail('map', 405, 'Method Not Allowed', `The path is known, but only for ${allowed.join(' and ')}. The header Allow tells the client so.`, `Allow: ${allowed.join(', ')}\n`);
      const method = all ? (m === 'GET' ? 'list(Boolean veg, int maxPrice)' : 'create(NewDish body)') : (m === 'GET' ? 'byId(long id)' : 'delete(long id)');
      add('map', `The mapping <code>${esc(m)} /dishes${one ? '/{id}' : ''}</code> fits. The handler is <code>DishController.${method}</code>.`);
      let id = 0, rows = DISHES, dish = null;
      if (one) {
        if (!/^-?\d{1,18}$/.test(one[1])) return fail('args', 400, 'Bad Request', `The parameter id is a long, and the text <code>${esc(one[1])}</code> cannot become one.`);
        id = +one[1];
        add('args', `The path variable resolver turns the text "${esc(one[1])}" into the long ${id}.`);
      } else if (m === 'POST') {
        try { dish = JSON.parse(body); } catch (e) { dish = null; }
        if (!dish || typeof dish !== 'object' || Array.isArray(dish)) return fail('args', 400, 'Bad Request', 'Jackson cannot read the body as a NewDish.');
        if (dish.price == null || dish.veg == null) return fail('args', 400, 'Bad Request', `The component ${dish.price == null ? 'price' : 'veg'} is missing, and Jackson 3 refuses to put null into a primitive type.`);
        if (isNaN(+dish.price)) return fail('args', 400, 'Bad Request', 'The price is not a number, so Jackson cannot build the record.');
        dish = { id: 4, name: dish.name ?? null, price: +dish.price, veg: dish.veg === true || dish.veg === 'true' };
        add('args', `Jackson reads the body and calls <code>new NewDish(${esc(JSON.stringify(dish.name))}, ${dish.price}, ${dish.veg})</code>.${dish.name === null ? ' Nobody complains about the missing name.' : ''}`);
      } else {
        const q = new URLSearchParams(query), veg = q.get('veg'), max = q.get('maxPrice');
        if (max && !/^-?\d+$/.test(max)) return fail('args', 400, 'Bad Request', `The parameter maxPrice is an int, and <code>${esc(max)}</code> cannot become one.`);
        if (veg && !/^(true|false)$/.test(veg)) return fail('args', 400, 'Bad Request', `The parameter veg is a Boolean, and <code>${esc(veg)}</code> cannot become one.`);
        rows = DISHES.filter(d => !veg || String(d.veg) === veg).filter(d => d.price <= +(max || 100000));
        add('args', `The query gives veg = ${veg || 'null'} and maxPrice = ${max || '100000, the default'}.`);
      }
      const found = DISHES.find(d => d.id === id);
      if (one && !found && m === 'GET') { return fail('ctrl', 404, 'Not Found', `Your method looks for dish ${id}, finds nothing and throws an exception with the status 404.`); }
      if (one && m === 'DELETE') {
        add('ctrl', found ? `delete(${id}) removes the dish and returns a ResponseEntity without a body.` : `delete(${id}) finds nothing to remove and returns a ResponseEntity with the status 404.`);
        add('', `The answer is <mark>${found ? '204 No Content' : '404 Not Found'}</mark>. There is no body, so Jackson had nothing to do.`, found ? 'HTTP/1.1 204' : 'HTTP/1.1 404');
        return;
      }
      add('ctrl', one ? `byId(${id}) runs and returns the Dish.` : m === 'GET' ? `list() runs and returns a List with ${rows.length} ${rows.length === 1 ? 'dish' : 'dishes'}.` : 'create() stores the dish under the next id and returns 201 with a Location.');
      if (acc === 'xml') return fail('conv', 406, 'Not Acceptable', 'The client accepts only XML and no converter here can write it.');
      const out = `HTTP/1.1 ${dish ? '201\nLocation: http://localhost:8080/dishes/4' : '200'}\nContent-Type: application/json\n\n${JSON.stringify(dish || (one ? found : rows))}`;
      add('conv', 'The client accepts JSON, so the Jackson converter writes the result as JSON.', out);
      add('', `The answer goes back past the filters, on the same thread. <mark>${dish ? '201 Created' : '200 OK'}</mark>.`, out);
    }
    function build() { script(); P.load(steps.length + 1); }
    b.querySelectorAll('[data-in]').forEach(i => i.addEventListener('input', build));
    $('[data-ex]', b).addEventListener('click', e => { const c = e.target.closest('[data-p]'); if (c) { $('[data-in="p"]', b).value = c.dataset.p; build(); } });
    K.wireSeg(b, 'acc', x => { acc = x; build(); });
    build();
  };

  /* ---------- jversion: which mapping answers which API version ---------- */
  W.jversion = el => {
    const b = K.shell(el, 'Which method answers this version', 'Pick the version that the client asks for. Then add the mapping for 1.5 or remove the default, and compare.');
    b.innerHTML = `${row('Client asks for', K.seg('ask', [['1.0', '1.0'], ['1.1', '1.1'], ['1.2', '1.2'], ['1.3', '1.3'], ['1.5', '1.5'], ['1.6', '1.6'], ['', 'nothing']], '1.2'))}
      ${row('Service', chips('opt', [['m5', 'add a mapping for 1.5', 0], ['def', 'default: 1.0', 1]]))}
      <p style="margin:6px 0">Supported: <b data-sup></b></p>
      <ul class="sv-list" data-list></ul>
      <div class="vz-msg" aria-live="polite"></div><div class="vz-p"></div>`;
    let ask = '1.2', steps = [], maps = [];
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { c: {}, m: 'Press ▶ Play.' };
      $('[data-list]', b).innerHTML = maps.map(([v, t]) => `<li class="${st.c[v] || ''}"><b>version = "${v}"</b> ${t}</li>`).join('');
      msg(b, f, steps.length, st.m);
    }, 1300);
    function script() {
      const m5 = isOn(b, 'opt', 'm5'), def = isOn(b, 'opt', 'def'), sup = ['1.0', '1.1', '1.2', ...(m5 ? ['1.5'] : []), '1.6'];
      $('[data-sup]', b).textContent = sup.join(', ');
      maps = [['1.0', 'v1(), only this version'], ['1.1+', 'v2(), this version and later ones'], ...(m5 ? [['1.5', 'v5(), only this version']] : [])];
      steps = [];
      let v = ask;
      if (!v) {
        steps.push({ c: {}, m: 'The request has no version header.' });
        if (!def) { steps.push({ c: {}, m: 'There is no default either. The answer is <mark>400 Bad Request</mark>, and this is so for every address of the service.' }); return; }
        v = '1.0';
        steps.push({ c: {}, m: 'The setting <code>default: 1.0</code> steps in. From here on the request counts as 1.0.' });
      } else steps.push({ c: {}, m: `The header says ${v}. The text is taken apart into numbers, so that versions can be compared.` });
      if (!sup.includes(v)) { steps.push({ c: {}, m: `Version ${v} is not in the list of supported versions. The answer is <mark>400 Bad Request</mark>. No method was looked at.` }); return; }
      steps.push({ c: {}, m: `Version ${v} is supported, so the search goes on.` });
      const c = {}, ok = maps.filter(([x]) => parseFloat(x) <= +v);
      maps.forEach(([x]) => { c[x] = parseFloat(x) <= +v ? 'on' : 'dim'; });
      steps.push({ c: { ...c }, m: `Methods that are newer than ${v} drop out. ${ok.length === 1 ? 'One is left.' : ok.length + ' are left.'}` });
      const [w] = ok[ok.length - 1], fits = w.endsWith('+') || w === v;
      ok.forEach(([x]) => { c[x] = 'dim'; }); c[w] = fits ? 'ok' : 'bad';
      steps.push({ c, m: fits ? `The newest of them has <code>version = "${w}"</code>, and it covers ${v}. <mark>This method answers.</mark>`
        : `The newest of them has <code>version = "${w}"</code>. Without a plus sign it covers only ${w}, so the answer is <mark>400 Bad Request</mark>. Spring does not go back to an older method.` });
    }
    function build() { script(); P.load(steps.length + 1); }
    K.wireSeg(b, 'ask', x => { ask = x; build(); });
    wireChips(b, 'opt', build);
    build();
  };

  /* ---------- jvalid: Bean Validation, one field at a time ---------- */
  W.jvalid = el => {
    const b = K.shell(el, 'Validation, field by field', 'Fill in your own booking, then press Play. Each constraint on the record is checked, every failure is collected, and the client gets one ProblemDetail with all of them.');
    b.innerHTML = `${row('name', '<input class="jv-in" data-in="name" value="" style="width:180px">')}
      ${row('email', '<input class="jv-in" data-in="email" value="asha.example.com" style="width:180px">')}
      ${row('guests', '<input class="jv-in" data-in="guests" value="20" style="width:80px">')}
      ${row('day', '<input class="jv-in" data-in="day" type="date" value="2027-08-15" style="width:160px">')}
      <div class="jv-grid2"><div><b>Constraints on BookingRequest</b><ul class="sv-list" data-list></ul></div><div><b>Answer</b><pre class="jv-code sv-out" data-out></pre></div></div>
      <div class="vz-msg" aria-live="polite"></div><div class="vz-p"></div>`;
    const C = [['name', '@NotBlank', v => v.trim().length > 0, 'must not be blank'], ['name', '@Size(max = 40)', v => v.length <= 40, 'size must be between 0 and 40'],
      ['email', '@Email', v => !v || /^[^@\s]+@[^@\s]+$/.test(v), 'must be a well-formed email address'],
      ['guests', '@Min(1)', v => v === '' || +v >= 1, 'must be greater than or equal to 1'], ['guests', '@Max(12)', v => v === '' || +v <= 12, 'must be less than or equal to 12'],
      ['day', '@NotNull', v => v !== '', 'must not be null'], ['day', '@FutureOrPresent', v => !v || v >= new Date().toLocaleDateString('en-CA'), 'must be a date in the present or in the future']];
    let steps = [];
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { res: {}, on: -1, out: '', m: 'Press ▶ Play.' };
      $('[data-list]', b).innerHTML = C.map(([fl, a], i) => { const r = st.res[i]; return `<li class="${i === st.on ? 'on' : r === undefined ? '' : r ? 'ok' : 'bad'}"><b>${fl} ${a}</b></li>`; }).join('');
      $('[data-out]', b).textContent = st.out || '(not answered yet)';
      msg(b, f, steps.length, st.m);
    }, 1100);
    function build() {
      const val = { name: $('[data-in="name"]', b).value, email: $('[data-in="email"]', b).value, guests: $('[data-in="guests"]', b).value.trim(), day: $('[data-in="day"]', b).value };
      const res = {}, errs = [];
      steps = [];
      if (!/^-?\d+$/.test(val.guests)) {
        steps.push({ res: {}, on: -1, out: '', m: `Jackson reads the JSON first. ${val.guests ? `The text "${esc(val.guests)}" cannot` : 'An empty box cannot'} become an int, so binding fails before any constraint is checked.` });
        steps.push({ res: {}, on: -1, out: 'HTTP/1.1 400\nContent-Type: application/problem+json\n\n{"detail":"Failed to read request","status":400,"title":"Bad Request"}', m: 'The answer is <mark>400 Bad Request</mark> with detail "Failed to read request". Validation never ran.' });
        P.load(steps.length + 1); return;
      }
      steps.push({ res: {}, on: -1, out: '', m: 'Jackson reads the JSON into a BookingRequest record. Because the parameter has @Valid, Spring hands the record to Hibernate Validator before your method runs.' });
      C.forEach(([fl, a, ok, text], i) => {
        steps.push({ res: { ...res }, on: i, out: '', m: `The validator checks ${a} on ${fl}. The value is "${esc(val[fl])}".` });
        res[i] = ok(val[fl]);
        if (!res[i]) errs.push([fl, text]);
        steps.push({ res: { ...res }, on: -1, out: '', m: res[i] ? `It passes.` : `It fails, and the validator writes down "${fl}: ${text}". It does not stop, it checks the next constraint too.` });
      });
      if (!errs.length) {
        const out = 'HTTP/1.1 201\nContent-Type: application/json\n\n{"id":1,"name":"' + val.name + '","guests":' + val.guests + ',"day":"' + val.day + '","deposit":' + val.guests * 200 + '}';
        steps.push({ res: { ...res }, on: -1, out, m: 'Every constraint passed. Now your controller method runs and saves the booking. <mark>201 Created</mark>.' });
      } else {
        steps.push({ res: { ...res }, on: -1, out: '', m: `There ${errs.length === 1 ? 'is 1 violation' : `are ${errs.length} violations`}. Spring throws MethodArgumentNotValidException, so your method never runs.` });
        const out = 'HTTP/1.1 400\nContent-Type: application/problem+json\n\n' + JSON.stringify({ detail: errs.length + (errs.length === 1 ? ' field needs' : ' fields need') + ' a change.', status: 400, title: 'Bad Request', errors: errs.map(([fl, t]) => ({ field: fl, message: t })) }, null, 1);
        steps.push({ res: { ...res }, on: -1, out, m: 'The exception becomes a ProblemDetail (RFC 9457). This is the form that our own advice gives it later in this chapter. It has a list of errors, so the client can show a message beside each field. <mark>400 Bad Request</mark>.' });
      }
      P.load(steps.length + 1);
    }
    b.querySelectorAll('[data-in]').forEach(i => i.addEventListener('input', build));
    build();
  };
})();
