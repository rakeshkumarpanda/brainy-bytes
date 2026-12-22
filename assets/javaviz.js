/* ===== Interactive animations for the newer Java chapters, added to the shared VIZ widgets =====
   Every widget takes the reader's own input and replays what Java does with it, step by step.
   <div class="viz" data-viz="jstream"></div>     a stream pipeline, one element at a time, showing laziness and short circuits
   <div class="viz" data-viz="jlambda"></div>     the built in functional interfaces, with a lambda you can call
   <div class="viz" data-viz="jswitch"></div>     a pattern matching switch choosing its case, guards included
   <div class="viz" data-viz="jvthreads"></div>   platform threads against virtual threads for blocking work
   <div class="viz" data-viz="jclassload"></div>  class loader delegation and the loading, linking, initialising phases
   <div class="viz" data-viz="jcf"></div>         CompletableFuture: calls one after another against calls in parallel
   <div class="viz" data-viz="jsql"></div>        a JDBC query built by gluing strings against a PreparedStatement
   <div class="viz" data-viz="jrelease"></div>    what you gain when you move from one Java version to another
   <div class="viz" data-viz="jtime"></div>       a wall clock time turned into a ZonedDateTime, an Instant and other cities' clocks
   <div class="viz" data-viz="jfmt"></div>        a DateTimeFormatter pattern read letter by letter, with the YYYY trap
   <div class="viz" data-viz="jmvn"></div>        the Maven phases one command runs, and where a failing test stops them
   <div class="viz" data-viz="jresolve"></div>    two versions of one library: nearest wins in Maven, highest wins in Gradle
   <div class="viz" data-viz="jjunit"></div>      the order JUnit runs lifecycle methods and tests, with a fresh object per test
   <div class="viz" data-viz="jmock"></div>       stubbing a Mockito mock, running the real code, then verifying the recorded calls
   <div class="viz" data-viz="jdecor"></div>      decorators wrapping a coffee, with cost() going in and the prices coming back out
   <div class="viz" data-viz="jobserver"></div>   one event published to the listeners that are subscribed
   JAVAPAGE.start(opts) wires the whole page: comic, quiz, narrator, diagrams and the line by line viewer. */
(() => {
  const K = VIZ.kit, W = VIZ.widgets, esc = K.esc, $ = K.$;
  const row = (label, inner) => `<div class="vz-row"><span class="jv-lbl">${label}</span>${inner}</div>`;
  const nums = s => String(s).split(/[\s,]+/).filter(Boolean).map(Number).filter(n => Number.isFinite(n)).slice(0, 12);

  /* ---------- jstream: filter, map and limit, element by element ---------- */
  W.jstream = el => {
    const b = K.shell(el, 'Watch a stream pull one element at a time', 'Type your own numbers, change the pipeline, then press Play. Elements travel down one by one, and limit stops the source early.');
    b.innerHTML = `${row('Numbers', '<input class="jv-in" data-in="src" value="7, 2, 9, 4, 12, 5, 8, 3" style="width:260px">')}
      ${row('filter', 'keep x &gt; <input class="jv-in" data-in="min" value="4" style="width:60px">')}
      ${row('map', 'x × <input class="jv-in" data-in="mul" value="10" style="width:60px">')}
      ${row('limit', '<input class="jv-in" data-in="lim" value="3" style="width:60px">')}
      <pre class="jv-code" data-code style="margin:8px 0"></pre>
      <div class="jv-lanes" data-lanes></div><div class="vz-msg" aria-live="polite"></div><div class="vz-p"></div>`;
    const lanesEl = $('[data-lanes]', b), msg = $('.vz-msg', b);
    const names = ['Source', 'filter', 'map', 'limit', 'Result list'];
    lanesEl.innerHTML = names.map((n, i) => `<div class="jv-lane"><b>${n}</b><div data-lane="${i}"></div></div>`).join('');
    let steps = [];
    const P = K.Player($('.vz-p', b), f => show(f), 900);
    function build() {
      const src = nums($('[data-in="src"]', b).value), min = +$('[data-in="min"]', b).value || 0;
      const mul = +$('[data-in="mul"]', b).value || 1, lim = Math.max(0, Math.floor(+$('[data-in="lim"]', b).value || 0));
      $('[data-code]', b).innerHTML = esc(`List.of(${src.join(', ')}).stream()\n    .filter(x -> x > ${min})\n    .map(x -> x * ${mul})\n    .limit(${lim})\n    .toList();`);
      steps = [];
      const out = [];
      let pulled = 0;
      const lane = () => [src.slice(pulled).map(String), [], [], [], out.map(String)];
      if (lim === 0) { steps.push({ v: lane(), m: 'limit(0) needs nothing, so the source is never even read. That is laziness.' }); return; }
      for (const x of src) {
        pulled++;
        let v = lane(); v[1] = [String(x)];
        steps.push({ v, m: `The terminal operation asks for one more element. The source hands over <mark>${x}</mark> to filter.` });
        if (!(x > min)) { v = lane(); steps.push({ v, m: `${x} &gt; ${min} is false, so filter drops ${x} and asks the source for the next one.` }); continue; }
        v = lane(); v[2] = [String(x)];
        steps.push({ v, m: `${x} &gt; ${min} is true, so ${x} moves on to map.` });
        v = lane(); v[3] = [String(x * mul)];
        steps.push({ v, m: `map turns ${x} into ${x * mul}.` });
        out.push(x * mul);
        v = lane();
        steps.push({ v, m: `limit lets it through (${out.length} of ${lim}) and toList stores ${x * mul}.` });
        if (out.length >= lim) {
          steps.push({ v: lane(), m: `limit has its ${lim} elements, so the pipeline stops. ${src.length - pulled} element(s) were never read at all. Result: [${out.join(', ')}]` });
          return;
        }
      }
      steps.push({ v: lane(), m: `The source ran out. Result: [${out.join(', ')}]` });
    }
    function show(f) {
      const st = f ? steps[f - 1] : { v: [nums($('[data-in="src"]', b).value).map(String), [], [], [], []], m: 'Press ▶ Play. Nothing happens until a terminal operation (here toList) asks for elements.' };
      st.v.forEach((items, i) => { lanesEl.querySelector(`[data-lane="${i}"]`).innerHTML = items.map(x => `<span class="jv-chip t${i}">${esc(x)}</span>`).join(''); });
      msg.innerHTML = f ? `<b>Step ${f} of ${steps.length}.</b> ${st.m}` : st.m;
    }
    b.querySelectorAll('[data-in]').forEach(i => i.addEventListener('input', () => { build(); P.load(steps.length + 1); }));
    build();
    P.load(steps.length + 1);
  };

  /* ---------- jlambda: the core functional interfaces ---------- */
  W.jlambda = el => {
    const F = {
      Predicate: { sig: 'boolean test(T t)', lam: 's -> s.length() > 5', ref: 'String::isBlank', use: 'Filtering: keep only test names longer than 5 letters.', run: s => String(s.length > 5) },
      Function: { sig: 'R apply(T t)', lam: 's -> s.length()', ref: 'String::length', use: 'Mapping: turn each value into another value.', run: s => String(s.length) },
      Consumer: { sig: 'void accept(T t)', lam: 's -> System.out.println(s)', ref: 'System.out::println', use: 'Doing something with each value, such as printing or logging.', run: s => 'prints ' + s },
      Supplier: { sig: 'T get()', lam: '() -> "user_" + counter++', ref: 'UUID::randomUUID', use: 'Creating values on demand, such as test data or lazy defaults.', run: (s, n) => 'user_' + n },
      UnaryOperator: { sig: 'T apply(T t)', lam: 's -> s.toUpperCase()', ref: 'String::toUpperCase', use: 'Same type in and out: clean up or transform a value.', run: s => s.toUpperCase() },
      BiFunction: { sig: 'R apply(T t, U u)', lam: '(s, n) -> s.repeat(n)', ref: 'String::repeat', use: 'Two inputs, one output.', run: s => s.repeat(2) },
    };
    const b = K.shell(el, 'Pick an interface, then call its lambda', 'Every lambda is an object that implements one abstract method. Pick an interface, type an input and press Call.');
    b.innerHTML = `${K.seg('fi', Object.keys(F).map(k => [k, k]), 'Predicate')}
      <div class="jv-time" style="grid-template-columns:150px 1fr"><span>Abstract method</span><code data-o="sig"></code><span>As a lambda</span><code data-o="lam"></code><span>As a method ref</span><code data-o="ref"></code><span>Used for</span><span data-o="use"></span></div>
      ${row('Input t', '<input class="jv-in" data-in="t" value="checkout">')}<button type="button" class="vz-go" data-go>▶ Call it</button>
      <div class="vz-msg" aria-live="polite"></div>`;
    let cur = 'Predicate', calls = 0;
    const fill = () => { const f = F[cur]; ['sig', 'lam', 'ref', 'use'].forEach(k => { $(`[data-o="${k}"]`, b).textContent = f[k]; }); $('.vz-msg', b).innerHTML = 'Press ▶ Call it to run the lambda body with your input.'; };
    K.wireSeg(b, 'fi', v => { cur = v; calls = 0; fill(); });
    $('[data-go]', b).onclick = () => {
      const t = $('[data-in="t"]', b).value, f = F[cur];
      calls++;
      const arg = cur === 'Supplier' ? '' : cur === 'BiFunction' ? `"${t}", 2` : `"${t}"`;
      const res = f.run(t, calls - 1);
      $('.vz-msg', b).innerHTML = `<code>${esc(cur === 'Consumer' ? 'consumer.accept(' + arg + ')' : cur === 'Supplier' ? 'supplier.get()' : cur.toLowerCase() + '.' + f.sig.split(' ')[1].split('(')[0] + '(' + arg + ')')}</code> runs the body <code>${esc(f.lam.split('->')[1].trim())}</code> and gives <mark>${esc(res)}</mark>.`;
    };
    fill();
  };

  /* ---------- jswitch: pattern matching for switch ---------- */
  W.jswitch = el => {
    const b = K.shell(el, 'Which case wins', 'Choose a shape and its size. Java checks the cases from top to bottom, and the first pattern that matches (with its guard) wins.');
    const code = ['String describe(Shape s) {', '  return switch (s) {', '    case Circle c when c.r() > 10 -> "big circle";', '    case Circle c                 -> "circle, area " + area(c);', '    case Square sq when sq.side() == 0 -> "empty square";', '    case Square sq                -> "square, area " + area(sq);', '    case Rect(double w, double h) -> "rectangle " + w + " x " + h;', '  };', '}'];
    b.innerHTML = `${K.seg('shape', [['Circle', 'Circle'], ['Square', 'Square'], ['Rect', 'Rect']], 'Circle')}
      ${row('Size', '<input class="jv-in" data-in="a" value="12" style="width:80px"> <input class="jv-in" data-in="b" value="3" style="width:80px" hidden>')}
      <pre class="jv-code">${code.map((l, i) => `<div data-l="${i + 1}">${esc(l)}</div>`).join('')}</pre><div class="vz-msg" aria-live="polite"></div><div class="vz-p"></div>`;
    let shape = 'Circle', steps = [];
    const P = K.Player($('.vz-p', b), f => {
      b.querySelectorAll('.jv-code div').forEach(d => d.classList.toggle('on', f > 0 && +d.dataset.l === steps[f - 1].l));
      $('.vz-msg', b).innerHTML = f ? `<b>Step ${f} of ${steps.length}.</b> ${steps[f - 1].m}` : 'Press ▶ Play to see the cases checked in order.';
    }, 1100);
    function build() {
      const a = +$('[data-in="a"]', b).value || 0, h = +$('[data-in="b"]', b).value || 0;
      $('[data-in="b"]', b).hidden = shape !== 'Rect';
      const obj = shape === 'Circle' ? `Circle[r=${a}]` : shape === 'Square' ? `Square[side=${a}]` : `Rect[w=${a}, h=${h}]`;
      steps = [{ l: 2, m: `The switch receives <code>${obj}</code>.` }];
      const cases = [
        [3, 'Circle', () => a > 10, `Type matches Circle, and the guard r &gt; 10 is ${a > 10}.`, 'big circle'],
        [4, 'Circle', () => true, 'Type matches Circle, no guard.', `circle, area ${(Math.PI * a * a).toFixed(2)}`],
        [5, 'Square', () => a === 0, `Type matches Square, and the guard side == 0 is ${a === 0}.`, 'empty square'],
        [6, 'Square', () => true, 'Type matches Square, no guard.', `square, area ${(a * a).toFixed(1)}`],
        [7, 'Rect', () => true, `Record pattern: Java pulls out w = ${a} and h = ${h} for you.`, `rectangle ${a.toFixed(1)} x ${h.toFixed(1)}`]];
      for (const [l, t, g, why, res] of cases) {
        if (t !== shape) { steps.push({ l, m: `Not a ${t}, so this case is skipped.` }); continue; }
        if (!g()) { steps.push({ l, m: why + ' The guard fails, so Java moves on.' }); continue; }
        steps.push({ l, m: why + ` This case wins and the switch gives <mark>"${esc(res)}"</mark>.` });
        break;
      }
      P.load(steps.length + 1);
    }
    K.wireSeg(b, 'shape', v => { shape = v; build(); });
    b.querySelectorAll('[data-in]').forEach(i => i.addEventListener('input', build));
    build();
  };

  /* ---------- jvthreads: blocking work on platform and virtual threads ---------- */
  W.jvthreads = el => {
    const b = K.shell(el, 'Ten thousand waiting tasks', 'Each task waits for a slow service (blocking I/O). Change the numbers and compare a fixed pool of platform threads with one virtual thread per task.');
    b.innerHTML = `${K.slider('tasks', 'Tasks', 10, 10000, 1000, 10)} ${K.slider('wait', 'Wait per task (ms)', 50, 2000, 500, 50)} ${K.slider('pool', 'Platform pool size', 1, 400, 100, 1)}
      <div class="jv-time" data-t></div><div class="vz-msg" aria-live="polite"></div>`;
    function draw() {
      const n = +$('[data-sl="tasks"]', b).value, w = +$('[data-sl="wait"]', b).value, p = +$('[data-sl="pool"]', b).value;
      const plat = Math.ceil(n / p) * w, virt = w + Math.ceil(n / 2000) * 5, max = Math.max(plat, virt);
      const bar = (ms, c) => `<div style="display:flex;align-items:center;gap:8px;min-width:0"><div class="jv-bar" style="flex:0 0 auto;width:calc(${Math.max(2, ms / max * 100)}% - 60px);min-width:6px;padding:0;background:${c}"></div><b style="white-space:nowrap">${ms >= 1000 ? (ms / 1000).toFixed(1) + ' s' : ms + ' ms'}</b></div>`;
      $('[data-t]', b).innerHTML = `<span>Platform pool of ${p}</span>${bar(plat, 'var(--orange)')}<span>Virtual threads</span>${bar(virt, 'var(--green)')}`;
      $('.vz-msg', b).innerHTML = `With ${p} platform threads only ${p} tasks can wait at the same time, so ${n} tasks need ${Math.ceil(n / p)} rounds of ${w} ms. Each platform thread also holds about 1 MB of stack. A virtual thread that blocks is <b>unmounted</b> from its carrier thread, so all ${n} tasks can wait together on a few carrier threads (one per CPU core). That is about <mark>${(plat / virt).toFixed(1)}×</mark> faster here. Virtual threads help when tasks <b>wait</b>. For pure calculation, the number of CPU cores is still the limit.`;
    }
    ['tasks', 'wait', 'pool'].forEach(s => K.wireSlider(b, s, draw));
    draw();
  };

  /* ---------- jclassload: delegation and the three phases ---------- */
  W.jclassload = el => {
    const b = K.shell(el, 'Who loads this class', 'Type a class name, or pick one, then press Play. The application class loader always asks its parent first.');
    b.innerHTML = `${row('Class', '<input class="jv-in" data-in="cls" value="com.shop.Cart" style="width:240px">')}
      ${K.seg('pick', [['java.lang.String', 'String'], ['java.sql.Connection', 'java.sql'], ['com.shop.Cart', 'Your class'], ['org.missing.Ghost', 'Missing']], 'com.shop.Cart')}
      <div class="jv-tree"><div class="jv-node" data-n="boot">Bootstrap loader (java.base: java.lang, java.util ...)</div><div class="jv-node" data-n="plat">Platform loader (java.sql, java.net.http, java.xml ...)</div><div class="jv-node" data-n="app">Application loader (your classpath and module path)</div></div>
      <div class="jv-row" data-phases><span class="jv-node" data-n="load">1. Load</span><span class="jv-node" data-n="verify">2. Verify</span><span class="jv-node" data-n="prepare">3. Prepare</span><span class="jv-node" data-n="resolve">4. Resolve</span><span class="jv-node" data-n="init">5. Initialise</span></div>
      <div class="vz-msg" aria-live="polite"></div><div class="vz-p"></div>`;
    let steps = [];
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { on: [], ok: [], m: 'Press ▶ Play.' };
      b.querySelectorAll('.jv-node').forEach(n => { n.classList.toggle('on', st.on.includes(n.dataset.n)); n.classList.toggle('ok', (st.ok || []).includes(n.dataset.n)); });
      $('.vz-msg', b).innerHTML = f ? `<b>Step ${f} of ${steps.length}.</b> ${st.m}` : st.m;
    }, 1300);
    function build() {
      const c = $('[data-in="cls"]', b).value.trim() || 'com.shop.Cart';
      const where = /^java\.(lang|util|io|nio|time|math|net|text)\b/.test(c) ? 'boot' : /^java\.(sql|net\.http|xml|logging)\b|^javax\./.test(c) ? 'plat' : /missing|ghost/i.test(c) ? null : 'app';
      steps = [{ on: ['app'], m: `Your code mentions <code>${esc(c)}</code> for the first time. The JVM asks the application class loader.` },
        { on: ['plat'], m: 'Rule one is <b>delegation</b>: before looking itself, the application loader asks its parent, the platform loader.' },
        { on: ['boot'], m: 'The platform loader asks its own parent, the bootstrap loader, which is built into the JVM.' }];
      if (where === 'boot') steps.push({ on: ['boot'], ok: ['boot'], m: 'Found in java.base. Core classes always come from the bootstrap loader, so nobody can replace java.lang.String with a fake.' });
      else {
        steps.push({ on: ['plat'], m: 'Bootstrap does not have it, so the request comes back down to the platform loader.' });
        if (where === 'plat') steps.push({ on: ['plat'], ok: ['plat'], m: 'Found in a platform module.' });
        else {
          steps.push({ on: ['app'], m: 'Not there either, so the application loader finally searches the classpath.' });
          if (!where) { steps.push({ on: ['app'], m: `Nobody has it. The result is <mark>ClassNotFoundException</mark> when loading by name, or NoClassDefFoundError when a compiled class was there at build time but is missing now.` }); P.load(steps.length + 1); return; }
          steps.push({ on: ['app'], ok: ['app'], m: 'Found in your JAR or classes folder.' });
        }
      }
      steps.push({ on: ['load'], ok: [where], m: 'Loading: the bytes of the .class file are read and a Class object is created in the metaspace.' },
        { on: ['verify'], ok: [where, 'load'], m: 'Verifying: the bytecode verifier checks the code is safe, for example no jumps outside the method and correct types on the operand stack.' },
        { on: ['prepare'], ok: [where, 'load', 'verify'], m: 'Preparing: memory for static fields is set up with default values such as 0, false and null.' },
        { on: ['resolve'], ok: [where, 'load', 'verify', 'prepare'], m: 'Resolving: symbolic names such as java/util/List in the constant pool are turned into real references, often lazily.' },
        { on: ['init'], ok: [where, 'load', 'verify', 'prepare', 'resolve'], m: 'Initialising: static field values and static blocks run, once, just before first real use.' });
      P.load(steps.length + 1);
    }
    K.wireSeg(b, 'pick', v => { $('[data-in="cls"]', b).value = v; build(); });
    $('[data-in="cls"]', b).addEventListener('input', build);
    build();
  };

  /* ---------- jcf: sequential calls against CompletableFuture ---------- */
  W.jcf = el => {
    const b = K.shell(el, 'Three slow services', 'A product page needs price, stock and reviews from three services. Drag the delays and compare calling them one after another with supplyAsync and allOf.');
    b.innerHTML = `${K.slider('p', 'Price service (ms)', 50, 2000, 400, 50)} ${K.slider('s', 'Stock service (ms)', 50, 2000, 700, 50)} ${K.slider('r', 'Reviews service (ms)', 50, 2000, 300, 50)}
      <div class="jv-time" data-t style="grid-template-columns:150px 1fr"></div><div class="vz-msg" aria-live="polite"></div>`;
    function draw() {
      const p = +$('[data-sl="p"]', b).value, s = +$('[data-sl="s"]', b).value, r = +$('[data-sl="r"]', b).value;
      const seq = p + s + r, par = Math.max(p, s, r);
      const lane = (start, len, c) => `<div style="position:relative;height:26px;overflow:hidden"><div class="jv-bar" style="position:absolute;left:${Math.min(start / seq * 100, 98)}%;width:max(4px, ${len / seq * 100}%);padding:0;background:${c}"></div></div>`;
      $('[data-t]', b).innerHTML = `<b>One after another</b><span>${seq} ms in total</span>
        <span>price ${p} ms</span>${lane(0, p, 'var(--orange)')}<span>stock ${s} ms</span>${lane(p, s, 'var(--blue)')}<span>reviews ${r} ms</span>${lane(p + s, r, 'var(--purple)')}
        <b>supplyAsync + allOf</b><span>${par} ms in total</span>
        <span>price ${p} ms</span>${lane(0, p, 'var(--orange)')}<span>stock ${s} ms</span>${lane(0, s, 'var(--blue)')}<span>reviews ${r} ms</span>${lane(0, r, 'var(--purple)')}`;
      $('.vz-msg', b).innerHTML = `Sequential time is the <b>sum</b>: ${p} + ${s} + ${r} = ${seq} ms. In parallel the page waits only for the <b>slowest</b> call: max(${p}, ${s}, ${r}) = ${par} ms, a saving of <mark>${seq - par} ms</mark>. This only works when the calls do not need each other's results.`;
    }
    ['p', 's', 'r'].forEach(x => K.wireSlider(b, x, draw));
    draw();
  };

  /* ---------- jsql: string concatenation against PreparedStatement ---------- */
  W.jsql = el => {
    const users = [['asha', 'admin'], ['ravi', 'customer'], ['meera', 'customer']];
    const b = K.shell(el, 'Type a login name like an attacker would', 'Try a normal name such as ravi, then try  x\' OR \'1\'=\'1  and compare the two ways of building the query.');
    b.innerHTML = `${row('Name typed in the form', '<input class="jv-in" data-in="n" value="ravi" style="width:240px">')}
      <div class="jv-grid2"><div><b>❌ Glued string</b><pre class="jv-code" data-a style="margin:6px 0"></pre><div data-ra></div></div><div><b>✅ PreparedStatement</b><pre class="jv-code" data-b style="margin:6px 0"></pre><div data-rb></div></div></div><div class="vz-msg" aria-live="polite"></div>`;
    function draw() {
      const n = $('[data-in="n"]', b).value;
      const glued = `SELECT name, role FROM users WHERE name = '${n}'`;
      $('[data-a]', b).innerHTML = esc(`"SELECT ... WHERE name = '" + name + "'"\n\nsent to the database:\n${glued}`);
      $('[data-b]', b).innerHTML = esc(`"SELECT ... WHERE name = ?"\nps.setString(1, name)\n\nsent to the database:\nquery plan + one value: "${n}"`);
      const injected = /'\s*or\s*'?\d'?\s*=\s*'?\d/i.test(n) || /'\s*or\s+1\s*=\s*1/i.test(n);
      const ra = injected ? users : users.filter(u => u[0] === n);
      const rb = users.filter(u => u[0] === n);
      const list = rs => rs.length ? rs.map(u => `<span class="jv-res ${rs === ra && injected ? 'no' : 'yes'}">${u[0]} (${u[1]})</span>`).join(' ') : '<span class="jv-res">no rows</span>';
      $('[data-ra]', b).innerHTML = list(ra);
      $('[data-rb]', b).innerHTML = list(rb);
      $('.vz-msg', b).innerHTML = injected
        ? 'The quote in the input closed the string early, and <code>OR \'1\'=\'1\'</code> is always true, so the glued query returns <mark>every user</mark>. The prepared statement sent the text as one plain value, so it simply found no user with that strange name.'
        : 'With normal input both versions return the same rows. The difference only shows up with hostile input, which is exactly why security tests type quotes into every field.';
    }
    $('[data-in="n"]', b).addEventListener('input', draw);
    draw();
  };

  /* ---------- jrelease: what you gain by upgrading ---------- */
  const REL = [
    [8, 2014, 1, 'Lambdas, streams, Optional, java.time, default methods'], [9, 2017, 0, 'Modules (JPMS), jshell, List.of and Map.of, private interface methods'],
    [10, 2018, 0, 'var for local variables'], [11, 2018, 1, 'HttpClient, String.isBlank, lines, strip, repeat, run java Hello.java directly'],
    [12, 2019, 0, 'Switch expressions (preview)'], [13, 2019, 0, 'Text blocks (preview)'], [14, 2020, 0, 'Switch expressions final, helpful NullPointerException messages'],
    [15, 2020, 0, 'Text blocks final, ZGC ready for production'], [16, 2021, 0, 'Records and pattern matching for instanceof final, Stream.toList()'],
    [17, 2021, 1, 'Sealed classes final, strong encapsulation of JDK internals'], [18, 2022, 0, 'UTF-8 by default, simple web server (jwebserver)'],
    [19, 2022, 0, 'Virtual threads and record patterns (preview)'], [20, 2023, 0, 'Scoped values (incubator)'],
    [21, 2023, 1, 'Virtual threads, record patterns, pattern matching for switch, sequenced collections, generational ZGC'],
    [22, 2024, 0, 'Unnamed variables _, foreign function and memory API, launch multi file programs'], [23, 2024, 0, 'Markdown in documentation comments'],
    [24, 2025, 0, 'Stream gatherers, class file API, virtual threads no longer pinned by synchronized, quantum safe ML-KEM and ML-DSA'],
    [25, 2025, 1, 'Compact source files and instance main, module import declarations, flexible constructor bodies, scoped values, key derivation API, compact object headers'],
    [26, 2026, 0, 'HTTP/3 for HttpClient, applet API removed, warnings before final fields can be changed by reflection, AOT object caching with any GC'],
    [27, 2026, 0, 'G1 is the default collector everywhere, compact object headers by default, post quantum hybrid key exchange for TLS 1.3'],
  ];
  W.jrelease = el => {
    const b = K.shell(el, 'Plan an upgrade', 'Pick the Java version your project runs today and the one you want. The list shows every headline feature you gain. LTS versions get years of updates.');
    const opts = v => REL.map(r => `<option value="${r[0]}"${r[0] === v ? ' selected' : ''}>Java ${r[0]}${r[2] ? ' LTS' : ''}</option>`).join('');
    b.innerHTML = `${row('From', `<select class="jv-in" data-in="a">${opts(11)}</select>`)}${row('To', `<select class="jv-in" data-in="b">${opts(25)}</select>`)}<ol class="jv-steps" data-l></ol><div class="vz-msg" aria-live="polite"></div>`;
    function draw() {
      const a = +$('[data-in="a"]', b).value, z = +$('[data-in="b"]', b).value;
      const gain = REL.filter(r => r[0] > Math.min(a, z) && r[0] <= Math.max(a, z));
      $('[data-l]', b).innerHTML = gain.map(r => `<li${r[2] ? ' class="on"' : ''}><b>Java ${r[0]}</b> (${r[1]}${r[2] ? ', LTS' : ''}): ${esc(r[3])}</li>`).join('') || '<li>Pick two different versions.</li>';
      const lts = gain.filter(r => r[2]).length;
      $('.vz-msg', b).innerHTML = a === z ? 'Same version, nothing to gain.' : `${gain.length} releases and ${lts} LTS step(s). Teams usually jump from LTS to LTS (8, 11, 17, 21, 25), test on the new version in CI first, and use preview features only in experiments.`;
    }
    b.querySelectorAll('[data-in]').forEach(s => s.addEventListener('change', draw));
    draw();
  };

  /* ---------- jtime: a wall clock time becomes a ZonedDateTime, an Instant, and other cities' clocks ---------- */
  const TZS = [['Asia/Kolkata', 'Kolkata'], ['Europe/London', 'London'], ['America/New_York', 'New York'], ['Asia/Tokyo', 'Tokyo'], ['Australia/Sydney', 'Sydney']];
  const tzf = {};
  const wallOf = (zone, ms) => {
    const f = tzf[zone] || (tzf[zone] = new Intl.DateTimeFormat('en-US', { timeZone: zone, hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit' }));
    const p = {};
    f.formatToParts(new Date(ms)).forEach(x => { p[x.type] = x.value; });
    return Date.UTC(+p.year, +p.month - 1, +p.day, +p.hour % 24, +p.minute, +p.second);
  };
  const offMin = (zone, ms) => Math.round((wallOf(zone, ms) - ms) / 60000);
  const p2 = n => String(n).padStart(2, '0');
  const offStr = m => m === 0 ? 'Z' : (m < 0 ? '-' : '+') + p2(Math.floor(Math.abs(m) / 60)) + ':' + p2(Math.abs(m) % 60);
  const isoT = ms => { const d = new Date(ms); return `${d.getUTCFullYear()}-${p2(d.getUTCMonth() + 1)}-${p2(d.getUTCDate())}T${p2(d.getUTCHours())}:${p2(d.getUTCMinutes())}`; };
  W.jtime = el => {
    const b = K.shell(el, 'One wall clock time, step by step to an Instant', 'Type a local date and time, pick its zone and press Play. Try a tip to see the hour that never happens and the hour that happens twice.');
    b.innerHTML = `${row('LocalDateTime', '<input class="jv-in" data-in="t" value="2026-07-01T19:30" style="width:190px">')}
      ${row('ZoneId', `<select class="jv-in" data-in="z" style="width:200px">${TZS.map(z => `<option value="${z[0]}">${z[0]}</option>`).join('')}</select>`)}
      ${K.seg('tip', [['2026-07-01T19:30|Asia/Kolkata', 'Cricket in Kolkata'], ['2026-03-08T02:30|America/New_York', 'Spring gap'], ['2026-11-01T01:30|America/New_York', 'Autumn overlap']], '2026-07-01T19:30|Asia/Kolkata')}
      <pre class="jv-code" data-code></pre><div class="jv-lanes" data-rows style="grid-template-columns:repeat(auto-fit,minmax(150px,1fr))"></div><div class="vz-msg" aria-live="polite"></div><div class="vz-p"></div>`;
    let steps = [];
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { l: -1, rows: [], m: 'Press ▶ Play to follow the value through each type.' };
      b.querySelectorAll('[data-code] div').forEach((d, i) => d.classList.toggle('on', i === st.l));
      $('[data-rows]', b).innerHTML = st.rows.map(r => `<div class="jv-lane"><b>${esc(r[0])}</b><div><span class="jv-chip ${r[2] || 't0'}">${esc(r[1])}</span></div></div>`).join('');
      $('.vz-msg', b).innerHTML = f ? `<b>Step ${f} of ${steps.length}.</b> ${st.m}` : st.m;
    }, 1300);
    function build() {
      const txt = $('[data-in="t"]', b).value.trim(), zone = $('[data-in="z"]', b).value;
      const code = [`LocalDateTime t = LocalDateTime.parse("${txt}");`, `ZonedDateTime z = t.atZone(ZoneId.of("${zone}"));`, 'Instant i = z.toInstant();', 'z.withZoneSameInstant(other)   // for every other city'];
      $('[data-code]', b).innerHTML = code.map(l => `<div>${esc(l)}</div>`).join('');
      const m = txt.match(/^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})$/);
      steps = [];
      if (!m) { steps.push({ l: 0, rows: [], m: 'LocalDateTime.parse throws <mark>DateTimeParseException</mark>. Write it as ISO text, for example 2026-07-01T19:30.' }); P.load(2); return; }
      const [y, mo, d, h, mi] = m.slice(1).map(Number);
      const wall = Date.UTC(y, mo - 1, d, h, mi), chk = new Date(wall);
      if (chk.getUTCMonth() !== mo - 1 || chk.getUTCDate() !== d || h > 23 || mi > 59) { steps.push({ l: 0, rows: [], m: 'That date or time does not exist, so java.time throws <mark>DateTimeParseException</mark> instead of rolling it over like Calendar did.' }); P.load(2); return; }
      const rows = [['LocalDateTime', isoT(wall).replace('T', ' '), 't0']];
      steps.push({ l: 0, rows: rows.slice(), m: `A <b>LocalDateTime</b> is only a wall clock reading: ${isoT(wall)}. It is not yet a moment, because this reading happens at a different time in every city.` });
      const cands = [...new Set([offMin(zone, wall - 86400000), offMin(zone, wall + 86400000)])];
      const valid = cands.map(o => wall - o * 60000).filter(u => offMin(zone, u) * 60000 === wall - u).sort((a, c) => a - c);
      let utc, off, kind = 'normal';
      if (valid.length === 1) { utc = valid[0]; off = offMin(zone, utc); }
      else if (valid.length === 2) { kind = 'overlap'; utc = valid[0]; off = offMin(zone, utc); }
      else { kind = 'gap'; const o1 = Math.min(...cands), o2 = Math.max(...cands); utc = wall - o1 * 60000; off = o2; }
      const shown = utc + off * 60000;
      rows.push(['ZonedDateTime', `${isoT(shown).replace('T', ' ')}${offStr(off)} [${zone}]`, kind === 'normal' ? 't1' : 't3']);
      const msg = kind === 'normal' ? `atZone looks up the rules of ${zone}. On this date the offset is <b>${offStr(off)}</b>, and there is exactly one such moment.`
        : kind === 'gap' ? `The clocks in ${zone} jump forward that night, so ${isoT(wall).slice(11)} <b>never happens</b>. java.time moves the time forward by the length of the gap and gives <mark>${isoT(shown).slice(11)}${offStr(off)}</mark>.`
        : `The clocks in ${zone} go back that night, so ${isoT(wall).slice(11)} <b>happens twice</b>. java.time keeps the earlier offset <mark>${offStr(off)}</mark>. Call withLaterOffsetAtOverlap() for the second one (${offStr(offMin(zone, valid[1]))}).`;
      steps.push({ l: 1, rows: rows.slice(), m: msg });
      rows.push(['Instant (UTC)', isoT(utc) + ':00Z', 't2']);
      steps.push({ l: 2, rows: rows.slice(), m: `toInstant subtracts the offset: the moment is <b>${isoT(utc)}Z</b> on the UTC timeline. This is what a server should store.` });
      TZS.filter(z => z[0] !== zone).forEach(([z, n]) => {
        const o = offMin(z, utc), w = utc + o * 60000;
        rows.push([n, `${isoT(w).replace('T', ' ')} ${offStr(o)}`, 't4']);
        steps.push({ l: 3, rows: rows.slice(), m: `withZoneSameInstant(${z}): the same instant on ${n}'s clock is <b>${isoT(w).replace('T', ' ')}</b> (UTC${offStr(o)}).` });
      });
      steps.push({ l: 3, rows: rows.slice(), m: 'Every row is <b>one and the same moment</b>. Only the numbers on the wall clocks differ.' });
      P.load(steps.length + 1);
    }
    K.wireSeg(b, 'tip', v => { const [t, z] = v.split('|'); $('[data-in="t"]', b).value = t; $('[data-in="z"]', b).value = z; build(); });
    b.querySelectorAll('[data-in]').forEach(i => i.addEventListener(i.tagName === 'SELECT' ? 'change' : 'input', build));
    build();
  };

  /* ---------- jfmt: a DateTimeFormatter pattern read letter by letter, with the YYYY trap ---------- */
  W.jfmt = el => {
    const b = K.shell(el, 'Read a pattern letter by letter', 'Type a date and a pattern, then press Play. Each letter group turns into part of the text. Try YYYY with a date in the last days of December.');
    b.innerHTML = `${row('LocalDateTime', '<input class="jv-in" data-in="d" value="2025-12-29T18:05" style="width:190px">')}
      ${row('Pattern', '<input class="jv-in" data-in="p" value="dd MMM yyyy, hh:mm a" style="width:230px">')}
      ${K.seg('tip', [['dd MMM yyyy, hh:mm a', 'Ticket style'], ['YYYY-MM-dd', 'The YYYY trap'], ['EEEE d MMMM uuuu HH:mm', 'Long form']], 'dd MMM yyyy, hh:mm a')}
      <div class="jv-lanes" data-out style="grid-template-columns:repeat(auto-fit,minmax(110px,1fr))"></div><p style="margin:8px 0"><b>Result:</b> <span class="jv-res" data-res></span></p><div class="vz-msg" aria-live="polite"></div><div class="vz-p"></div>`;
    const MON = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
    const DOW = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
    /* Locale.US week based year: weeks start on Sunday, week 1 is the week that contains 1 January */
    const weekYear = dt => { const y = dt.getUTCFullYear(), dec31 = Date.UTC(y, 11, 31), jan1Next = new Date(Date.UTC(y + 1, 0, 1)); const startW1 = Date.UTC(y + 1, 0, 1) - jan1Next.getUTCDay() * 86400000; return dt.getTime() >= startW1 && dt.getTime() <= dec31 ? y + 1 : y; };
    let steps = [];
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { parts: [], res: '', m: 'Press ▶ Play.' };
      $('[data-out]', b).innerHTML = st.parts.map((p, i) => `<div class="jv-lane"><b style="text-transform:none;font-family:var(--font-mono)">${esc(p[0])}</b><div><span class="jv-chip t${i % 5}"${p[2] ? ' style="background:var(--bad);border-color:var(--bad-line)"' : ''}>${esc(p[1])}</span></div></div>`).join('');
      $('[data-res]', b).textContent = st.res || ' ';
      $('.vz-msg', b).innerHTML = f ? `<b>Step ${f} of ${steps.length}.</b> ${st.m}` : st.m;
    }, 1000);
    function build() {
      const ds = $('[data-in="d"]', b).value.trim(), pat = $('[data-in="p"]', b).value;
      const m = ds.match(/^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})$/);
      steps = [];
      if (!m) { steps.push({ parts: [], res: 'DateTimeParseException', m: 'Write the date as 2025-12-29T18:05.' }); P.load(2); return; }
      const [y, mo, d, h, mi] = m.slice(1).map(Number), dt = new Date(Date.UTC(y, mo - 1, d, h, mi));
      const toks = pat.match(/([A-Za-z])\1*|'[^']*'|[^A-Za-z']+/g) || [];
      const parts = [];
      let res = '';
      for (const t of toks) {
        const c = t[0], n = t.length;
        let v, m2, bad = false;
        if (!/[A-Za-z]/.test(c)) { v = t.replace(/^'|'$/g, ''); m2 = `Text that is not a letter is copied as it is: "${esc(v)}".`; }
        else if (c === 'y' || c === 'u') { v = n === 2 ? String(y).slice(2) : String(y).padStart(n, '0'); m2 = `<code>${t}</code> is the calendar year: ${v}.`; }
        else if (c === 'Y') { const wy = weekYear(dt); v = n === 2 ? String(wy).slice(2) : String(wy); bad = wy !== y; m2 = `<code>${t}</code> is the <b>week based year</b>. ${bad ? `This date sits in the week that contains 1 January ${wy}, so it prints <mark>${wy}</mark>, a year ahead. Use yyyy or uuuu.` : 'On this date it equals the calendar year, which is why the bug hides most of the year.'}`; }
        else if (c === 'M') { v = n >= 4 ? MON[mo - 1] : n === 3 ? MON[mo - 1].slice(0, 3) : String(mo).padStart(n, '0'); m2 = `<code>${t}</code> is the month: ${v}.`; }
        else if (c === 'd') { v = String(d).padStart(n, '0'); m2 = `<code>${t}</code> is the day of the month: ${v}.`; }
        else if (c === 'D') { const doy = Math.round((Date.UTC(y, mo - 1, d) - Date.UTC(y, 0, 1)) / 86400000) + 1; v = String(doy).padStart(n, '0'); bad = true; m2 = `<code>${t}</code> is the <b>day of the year</b> (${doy}), not the day of the month. A common slip when people meant dd.`; }
        else if (c === 'E') { v = n >= 4 ? DOW[dt.getUTCDay()] : DOW[dt.getUTCDay()].slice(0, 3); m2 = `<code>${t}</code> is the day of the week: ${v}.`; }
        else if (c === 'H') { v = String(h).padStart(n, '0'); m2 = `<code>${t}</code> is the hour on a 24 hour clock: ${v}.`; }
        else if (c === 'h') { v = String(h % 12 || 12).padStart(n, '0'); m2 = `<code>${t}</code> is the hour on a 12 hour clock: ${v}. Pair it with a, or 06:05 is ambiguous.`; }
        else if (c === 'm') { v = String(mi).padStart(n, '0'); m2 = `<code>${t}</code> is minutes: ${v}. Capital MM would be the month.`; }
        else if (c === 'a') { v = h < 12 ? 'AM' : 'PM'; m2 = `<code>a</code> adds AM or PM: ${v}.`; }
        else if (c === 's') { v = '00'.slice(0, Math.max(n, 2)); m2 = `<code>${t}</code> is seconds: ${v}.`; }
        else { v = '?'; bad = true; m2 = `<code>${t}</code> is not handled in this demo. With a LocalDateTime, zone letters such as z throw an exception because there is no zone.`; }
        res += v;
        parts.push([t, v, bad]);
        steps.push({ parts: parts.slice(), res, m: m2 });
      }
      steps.push({ parts: parts.slice(), res, m: `The formatter joined every piece: <mark>${esc(res)}</mark>.` });
      P.load(steps.length + 1);
    }
    K.wireSeg(b, 'tip', v => { $('[data-in="p"]', b).value = v; build(); });
    b.querySelectorAll('[data-in]').forEach(i => i.addEventListener('input', build));
    build();
  };

  /* ---------- jmvn: one Maven command runs every phase up to the one asked for ---------- */
  W.jmvn = el => {
    const PH = [['validate', '', 'checks the pom.xml is complete and correct'], ['compile', 'resources:resources, compiler:compile', 'copies resources and compiles src/main/java into target/classes'],
      ['test', 'resources:testResources, compiler:testCompile, surefire:test', 'compiles src/test/java and runs every unit test'], ['package', 'jar:jar', 'packs target/classes into target/tipcalc-1.0.0.jar'],
      ['verify', '(failsafe, checkstyle, jacoco if configured)', 'runs integration tests and quality checks'], ['install', 'install:install', 'copies the jar into ~/.m2/repository so your other projects can use it'],
      ['deploy', 'deploy:deploy', 'uploads the jar to a shared repository such as Nexus']];
    const b = K.shell(el, 'What does one Maven command run', 'Pick the phase you type after mvn, choose whether a test fails, then press Play.');
    b.innerHTML = `${K.seg('ph', PH.slice(1).map(p => [p[0], 'mvn ' + p[0]]), 'package')}
      ${K.seg('t', [['ok', 'All tests pass'], ['fail', 'One test fails']], 'ok')}
      <div class="jv-row" data-ph style="flex-wrap:wrap">${PH.map(p => `<span class="jv-node" data-n="${p[0]}">${p[0]}</span>`).join('')}</div>
      <div class="vz-msg" aria-live="polite"></div><div class="vz-p"></div>`;
    let want = 'package', fail = false, steps = [];
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { on: '', ok: [], bad: '', m: 'Press ▶ Play.' };
      b.querySelectorAll('[data-ph] .jv-node').forEach(n => { n.classList.toggle('on', n.dataset.n === st.on); n.classList.toggle('ok', st.ok.includes(n.dataset.n)); n.style.outline = n.dataset.n === st.bad ? '3px solid var(--red)' : ''; });
      $('.vz-msg', b).innerHTML = f ? `<b>Step ${f} of ${steps.length}.</b> ${st.m}` : st.m;
    }, 1200);
    function build() {
      steps = [];
      const ok = [];
      const last = PH.findIndex(p => p[0] === want);
      for (let i = 0; i <= last; i++) {
        const [n, goals, what] = PH[i];
        if (n === 'test' && fail) {
          steps.push({ on: n, ok: ok.slice(), bad: n, m: `<b>test</b>: surefire runs the tests and one fails. <mark>BUILD FAILURE</mark>. Maven stops here, so ${PH.slice(i + 1, last + 1).map(p => p[0]).join(', ') || 'nothing else'} never run${last > i ? '' : 's'} and no jar is made.` });
          P.load(steps.length + 1);
          return;
        }
        steps.push({ on: n, ok: ok.slice(), bad: '', m: `<b>${n}</b>${goals ? ` (${esc(goals)})` : ''}: ${what}.` });
        ok.push(n);
      }
      steps.push({ on: '', ok: ok.slice(), bad: '', m: `<mark>BUILD SUCCESS</mark>. <code>mvn ${want}</code> ran ${last + 1} phases, every one before ${want} and ${want} itself.` });
      P.load(steps.length + 1);
    }
    K.wireSeg(b, 'ph', v => { want = v; build(); });
    K.wireSeg(b, 't', v => { fail = v === 'fail'; build(); });
    build();
  };

  /* ---------- jresolve: two paths ask for different versions of one library ---------- */
  W.jresolve = el => {
    const b = K.shell(el, 'Two libraries, two versions, one winner', 'Your app uses two libraries that both need jackson-databind. Change the versions and the depth, then press Play to see what Maven and Gradle each put on the classpath.');
    b.innerHTML = `${row('Path A brings version', '<input class="jv-in" data-in="va" value="2.17.0" style="width:100px"> at depth <input class="jv-in" data-in="da" value="2" style="width:50px">')}
      ${row('Path B brings version', '<input class="jv-in" data-in="vb" value="2.19.2" style="width:100px"> at depth <input class="jv-in" data-in="db" value="3" style="width:50px">')}
      <pre class="jv-code" data-tree style="white-space:pre;padding:10px 12px"></pre>
      <div class="jv-grid2"><div><b>Maven picks</b> <span class="jv-res" data-m>?</span></div><div><b>Gradle picks</b> <span class="jv-res" data-g>?</span></div></div>
      <div class="vz-msg" aria-live="polite"></div><div class="vz-p"></div>`;
    const cmp = (x, y) => { const a = x.split('.').map(Number), c = y.split('.').map(Number); for (let i = 0; i < Math.max(a.length, c.length); i++) { const d = (a[i] || 0) - (c[i] || 0); if (d) return d; } return 0; };
    let steps = [];
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { m: 'Press ▶ Play.', mv: '?', gr: '?' };
      $('[data-m]', b).textContent = st.mv; $('[data-g]', b).textContent = st.gr;
      $('.vz-msg', b).innerHTML = f ? `<b>Step ${f} of ${steps.length}.</b> ${st.m}` : st.m;
    }, 1300);
    function build() {
      const va = $('[data-in="va"]', b).value.trim() || '1.0', vb = $('[data-in="vb"]', b).value.trim() || '1.0';
      const da = Math.min(5, Math.max(1, Math.floor(+$('[data-in="da"]', b).value || 1))), db = Math.min(5, Math.max(1, Math.floor(+$('[data-in="db"]', b).value || 1)));
      const chain = (lib, d, v) => { let s = '', pad = '   '; for (let i = 1; i < d; i++) { s += `${pad.repeat(i)}\\- ${lib}-${i === 1 ? 'client' : 'core' + i}\n`; } return s + `${pad.repeat(d)}\\- jackson-databind:${v}`; };
      $('[data-tree]', b).textContent = `com.shop:app\n${chain('payments', da, va)}\n${chain('search', db, vb)}`;
      const near = da < db ? va : db < da ? vb : va, high = cmp(va, vb) >= 0 ? va : vb;
      steps = [
        { m: `Path A reaches jackson-databind <b>${esc(va)}</b> at depth ${da}. Path B reaches <b>${esc(vb)}</b> at depth ${db}. Only one copy can be on the classpath.`, mv: '?', gr: '?' },
        { m: da === db ? `Maven looks for the nearest. Both are at depth ${da}, so the one <b>declared first</b> wins: ${esc(va)}.` : `Maven looks for the <b>nearest</b> to your project: depth ${Math.min(da, db)} beats depth ${Math.max(da, db)}, so Maven picks <b>${esc(near)}</b>.`, mv: near, gr: '?' },
        { m: `Gradle compares the version numbers and picks the <b>highest</b>: ${esc(high)}.`, mv: near, gr: high },
        { m: near === high ? 'Here both tools agree. Change a depth or a version to see them disagree.' : `The tools disagree. With Maven, the library that needed ${esc(high)} may call a method that ${esc(near)} does not have, and crash with <mark>NoSuchMethodError</mark>. Fix it by declaring the version you want in dependencyManagement or a BOM.`, mv: near, gr: high }];
      P.load(steps.length + 1);
    }
    b.querySelectorAll('[data-in]').forEach(i => i.addEventListener('input', build));
    build();
  };

  /* ---------- jjunit: the order JUnit calls lifecycle methods and tests ---------- */
  W.jjunit = el => {
    const b = K.shell(el, 'The order JUnit runs things in', 'Choose how many tests the class has and which one fails, then press Play. Watch the fresh test object made for every test.');
    b.innerHTML = `${K.slider('n', 'Tests in the class', 1, 5, 3, 1)} ${row('Failing test number (0 for none)', '<input class="jv-in" data-in="f" value="2" style="width:60px">')}
      <pre class="jv-code" data-log style="min-height:120px;max-height:260px"></pre>
      <p style="margin:6px 0"><span class="jv-res yes" data-pass>0 passed</span> <span class="jv-res no" data-fail>0 failed</span></p>
      <div class="vz-msg" aria-live="polite"></div><div class="vz-p"></div>`;
    let steps = [];
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { log: [], pass: 0, fail: 0, m: 'Press ▶ Play.' };
      $('[data-log]', b).innerHTML = st.log.map((l, i) => `<div class="${i === st.log.length - 1 ? (l.bad ? 'bad' : 'on') : ''}">${esc(l.t)}</div>`).join('');
      const lg = $('[data-log]', b); lg.scrollTop = lg.scrollHeight;
      $('[data-pass]', b).textContent = st.pass + ' passed'; $('[data-fail]', b).textContent = st.fail + ' failed';
      $('.vz-msg', b).innerHTML = f ? `<b>Step ${f} of ${steps.length}.</b> ${st.m}` : st.m;
    }, 900);
    function build() {
      const n = +$('[data-sl="n"]', b).value, bad = Math.floor(+$('[data-in="f"]', b).value || 0);
      const log = []; let pass = 0, fail = 0;
      const add = (t, m, isBad) => { log.push({ t, bad: isBad }); steps.push({ log: log.slice(), pass, fail, m }); };
      steps = [];
      add('@BeforeAll startOnce()   // static', '@BeforeAll runs <b>once</b>, before any test, so it must be static. Good for expensive setup such as a test database.');
      for (let i = 1; i <= n; i++) {
        const id = 100 + i * 37;
        add(`new CartTest()            // object #${id}`, `JUnit makes a <b>fresh object</b> of the test class for test ${i}, so fields left over from another test can never leak in.`);
        add('  @BeforeEach freshCart()', '@BeforeEach runs before this test and builds a new Cart.');
        if (i === bad) { fail++; add(`  @Test test${i}()   ✘ expected: <5> but was: <4>`, `Test ${i} fails. JUnit records it and <b>keeps going</b> with the other tests.`, true); }
        else { pass++; add(`  @Test test${i}()   ✔`, `Test ${i} passes.`); }
        add('  @AfterEach cleanUp()', '@AfterEach runs even when the test failed, so clean up always happens.');
      }
      add('@AfterAll endOnce()       // static', `@AfterAll runs once at the end. Result: ${pass} passed, ${fail} failed${fail ? ', so the build is red' : ', so the build is green'}.`, fail > 0);
      P.load(steps.length + 1);
    }
    K.wireSlider(b, 'n', build);
    $('[data-in="f"]', b).addEventListener('input', build);
    build();
  };

  /* ---------- jmock: stubbing a mock, running the code, verifying the calls ---------- */
  W.jmock = el => {
    const b = K.shell(el, 'Inside a Mockito test', 'Decide what the stubbed gateway answers and which email the test expects, then press Play to follow the calls.');
    b.innerHTML = `${K.seg('ans', [['true', 'charge returns true'], ['false', 'charge returns false'], ['throw', 'charge throws']], 'true')}
      ${row('Customer email', '<input class="jv-in" data-in="e" value="asha@example.com" style="width:220px">')}
      <div class="jv-grid2"><div><b>Calls the mocks recorded</b><pre class="jv-code" data-rec style="min-height:70px;white-space:pre-wrap;padding:8px 12px"></pre></div><div><b>Result</b><div data-res style="margin-top:6px"></div></div></div>
      <div class="vz-msg" aria-live="polite"></div><div class="vz-p"></div>`;
    let ans = 'true', steps = [];
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { rec: [], res: '', m: 'Press ▶ Play.' };
      $('[data-rec]', b).textContent = st.rec.join('\n') || '(no calls yet)';
      $('[data-res]', b).innerHTML = st.res;
      $('.vz-msg', b).innerHTML = f ? `<b>Step ${f} of ${steps.length}.</b> ${st.m}` : st.m;
    }, 1300);
    function build() {
      const e = $('[data-in="e"]', b).value.trim() || 'asha@example.com';
      const rec = [];
      steps = [];
      const add = (m, res = '') => steps.push({ rec: rec.slice(), res, m });
      add('<code>@Mock</code> made two fake objects, a PaymentGateway and a Mailer. Every method on them does nothing and returns a default (false, 0 or null) until you stub it.');
      add(ans === 'throw' ? '<code>when(gateway.charge(...)).thenThrow(new IllegalStateException("gateway timeout"))</code> tells the fake gateway to fail.' : `<code>when(gateway.charge("4111", 250.0)).thenReturn(${ans})</code> decides the answer before the code runs.`);
      rec.push('gateway.charge("4111", 250.0)');
      add('The test calls the <b>real</b> OrderService.checkout. It calls the gateway, and the mock records the call with its arguments.');
      if (ans === 'throw') {
        add('The gateway throws, so checkout never reaches the mailer.', '<span class="jv-res no">IllegalStateException</span>');
        add('<code>assertThrows</code> passes, and <code>verifyNoInteractions(mailer)</code> passes too: no email was sent for a failed payment.', '<span class="jv-res yes">test passes</span>');
      } else if (ans === 'false') {
        add('The gateway answered false, so checkout returns "DECLINED" without touching the mailer.', '<span class="jv-res">"DECLINED"</span>');
        add('<code>verify(mailer, never()).send(anyString(), anyString())</code> checks the recording: no send call. The test passes.', '<span class="jv-res yes">test passes</span>');
      } else {
        rec.push(`mailer.send("${e}", "Paid 250.0. Thank you!")`);
        add('The gateway answered true, so checkout sends the receipt. The mailer mock records that call too.', '<span class="jv-res">"PAID"</span>');
        const ok = e === 'asha@example.com';
        add(ok ? '<code>verify(mailer).send("asha@example.com", ...)</code> finds exactly this call in the recording. The test passes.'
          : `The test expects <code>send("asha@example.com", ...)</code> but the recording has <code>send("${esc(e)}", ...)</code>. Mockito fails with <mark>Argument(s) are different!</mark> and shows both calls.`,
          ok ? '<span class="jv-res yes">test passes</span>' : '<span class="jv-res no">test fails</span>');
      }
      P.load(steps.length + 1);
    }
    K.wireSeg(b, 'ans', v => { ans = v; build(); });
    $('[data-in="e"]', b).addEventListener('input', build);
    build();
  };

  /* ---------- jdecor: decorators wrap layer by layer, and cost() travels in and back out ---------- */
  W.jdecor = el => {
    const ADD = { Milk: 30, Caramel: 45, Cream: 25, Shot: 40 };
    const b = K.shell(el, 'Wrap a coffee in decorators', 'Type the add-ons from the inside out, separated by commas, then press Play. cost() is passed inward to the espresso and the prices are added on the way back out.');
    b.innerHTML = `${row('Add-ons (Milk, Caramel, Cream, Shot)', '<input class="jv-in" data-in="a" value="Milk, Milk, Caramel" style="width:240px">')}
      <div data-box style="margin:10px 0"></div><pre class="jv-code" data-code style="white-space:pre-wrap;padding:8px 12px"></pre><div class="vz-msg" aria-live="polite"></div><div class="vz-p"></div>`;
    let layers = [], steps = [];
    const draw = (on, sums) => {
      let html = `<span class="jv-chip t0" style="display:inline-block;${on === 0 ? 'outline:3px solid var(--yellow)' : ''}">Espresso 120${sums[0] != null ? ' → ' + sums[0] : ''}</span>`;
      layers.forEach((l, i) => { html = `<div style="border:2px solid var(--line);border-radius:12px;padding:8px;margin:2px;${on === i + 1 ? 'outline:3px solid var(--yellow);' : ''}background:var(--g${(i % 4) + 1})"><b style="font-size:13px">${l} +${ADD[l]}${sums[i + 1] != null ? ' → ' + sums[i + 1] : ''}</b>${html}</div>`; });
      $('[data-box]', b).innerHTML = html;
    };
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { on: -1, sums: [], m: 'Press ▶ Play.' };
      draw(st.on, st.sums);
      $('.vz-msg', b).innerHTML = f ? `<b>Step ${f} of ${steps.length}.</b> ${st.m}` : st.m;
    }, 1100);
    function build() {
      const raw = $('[data-in="a"]', b).value.split(',').map(s => s.trim()).filter(Boolean);
      const bad = raw.filter(x => !(x in ADD));
      layers = raw.filter(x => x in ADD).slice(0, 6);
      let expr = 'new Espresso()';
      layers.forEach(l => { expr = `new ${l}(${expr})`; });
      $('[data-code]', b).textContent = `Coffee order = ${expr};\norder.cost();`;
      steps = [];
      const n = layers.length;
      if (bad.length) steps.push({ on: -1, sums: [], m: `${esc(bad.join(', '))} is not a decorator here, so it was left out. Pick from Milk, Caramel, Cream and Shot.` });
      for (let i = n; i >= 1; i--) steps.push({ on: i, sums: [], m: `<b>${layers[i - 1]}</b>.cost() cannot answer alone, so it calls <code>inner.cost()</code> on the layer inside it.` });
      const sums = [120];
      steps.push({ on: 0, sums: sums.slice(), m: 'The espresso in the middle knows its own price: <b>120</b>. Now the answers travel back out.' });
      for (let i = 1; i <= n; i++) { sums[i] = sums[i - 1] + ADD[layers[i - 1]]; steps.push({ on: i, sums: sums.slice(), m: `${layers[i - 1]} takes ${sums[i - 1]} from inside and adds ${ADD[layers[i - 1]]}: <b>${sums[i]}</b>.` }); }
      steps.push({ on: -1, sums: sums.slice(), m: `The order costs <mark>${sums[n]} rupees</mark>. No class had to change to make this combination. Every layer has the same Coffee interface, so they stack in any order.` });
      P.load(steps.length + 1);
    }
    $('[data-in="a"]', b).addEventListener('input', build);
    build();
  };

  /* ---------- jobserver: one event published to whichever listeners are subscribed ---------- */
  W.jobserver = el => {
    const LS = [['email', 'Email receipt', () => true], ['stock', 'Reserve stock', () => true], ['fraud', 'Fraud check (over 5000)', a => a > 5000], ['points', 'Loyalty points (1 per 100)', () => true]];
    const b = K.shell(el, 'Publish one order event', 'Tick the listeners that are subscribed, type the order amount, then press Play. The bus calls each listener in the order they subscribed.');
    b.innerHTML = `<div class="jv-row" style="flex-wrap:wrap;gap:10px">${LS.map(l => `<label><input type="checkbox" data-l="${l[0]}" checked> ${l[1]}</label>`).join('')}</div>
      ${row('Order amount', '<input class="jv-in" data-in="amt" value="8800" style="width:110px">')}
      <div class="jv-lanes" data-ls style="grid-template-columns:repeat(auto-fit,minmax(150px,1fr))"></div><div class="vz-msg" aria-live="polite"></div><div class="vz-p"></div>`;
    let steps = [];
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { st: {}, m: 'Press ▶ Play.' };
      $('[data-ls]', b).innerHTML = LS.filter(l => $(`[data-l="${l[0]}"]`, b).checked).map(l => `<div class="jv-lane"><b>${l[1]}</b><div>${st.st[l[0]] ? `<span class="jv-chip ${st.st[l[0]][0]}">${esc(st.st[l[0]][1])}</span>` : '<span class="jv-chip">waiting</span>'}</div></div>`).join('') || '<p>No listeners. Publishing still works, nobody hears it.</p>';
      $('.vz-msg', b).innerHTML = f ? `<b>Step ${f} of ${steps.length}.</b> ${st.m}` : st.m;
    }, 1100);
    function build() {
      const amt = Math.max(0, +$('[data-in="amt"]', b).value || 0), on = LS.filter(l => $(`[data-l="${l[0]}"]`, b).checked);
      const state = {};
      steps = [{ st: {}, m: `<code>bus.publish(new OrderPlaced("A-102", ${amt}))</code>. The order code only knows the bus, not who is listening.` }];
      for (const [id, name, when] of on) {
        const acts = when(amt);
        const out = id === 'points' ? `+${Math.floor(amt / 100)} points` : id === 'fraud' ? (acts ? 'review A-102' : 'ignored, small order') : id === 'email' ? 'receipt sent' : 'items reserved';
        state[id] = [acts ? 't2' : 't0', out];
        steps.push({ st: { ...state }, m: `The bus calls <b>${name}</b>.accept(event): ${esc(out)}.` });
      }
      steps.push({ st: { ...state }, m: on.length ? `${on.length} listener(s) reacted to one publish. Adding a new one is one more <code>subscribe</code> call, and the order code never changes.` : 'With no listeners the event simply goes nowhere. The sender does not break.' });
      P.load(steps.length + 1);
    }
    b.querySelectorAll('[data-l], [data-in]').forEach(i => i.addEventListener(i.type === 'checkbox' ? 'change' : 'input', build));
    build();
  };

  /* ---------- the page ---------- */
  function start(opts) {
    document.getElementById('comic').innerHTML = PAGE.info ? XTRA.infoHtml(PAGE.info) : '';
    document.getElementById('real-life').innerHTML = PAGE.real ? XTRA.realHtml(PAGE.real) : '';
    document.getElementById('quiz').innerHTML = LEARN.quizHtml(PAGE.quiz || [], { lang: 'java' });
    document.getElementById('numbers').innerHTML = LEARN.calcHtml(PAGE.calc || [], { lang: 'java' });
    VIZ.mountAll(document);
    XTRA.wire(document);
    LEARN.wire();
    FUN.initScroll();
    FUN.observe();
    VOICE.setup({ title: opts.title, segments: PAGE.say || [] });
    document.getElementById('listenAll').onclick = () => VOICE.playAll();
    document.addEventListener('click', e => {
      const c = e.target.closest('.codebar .copy');
      if (c) {
        const txt = c.closest('.codewrap').querySelector('pre.src.main, pre.src').textContent;
        const done = () => { c.textContent = 'Copied'; setTimeout(() => { c.textContent = 'Copy'; }, 1200); };
        if (navigator.clipboard) navigator.clipboard.writeText(txt).then(done, done); else done();
        return;
      }
      const t = e.target.closest('.codebar .xv-try');
      if (!t) return;
      const wrap = t.closest('.codewrap');
      let host = wrap.querySelector(':scope > .xv-host');
      const on = t.getAttribute('aria-pressed') !== 'true';
      if (!host) {
        host = document.createElement('div');
        host.className = 'xv-host';
        wrap.querySelector('pre.src.main').after(host);
      }
      t.setAttribute('aria-pressed', String(on));
      t.textContent = on ? '✖ Close the replay' : '👣 Run line by line';
      if (on) {
        const pre = wrap.querySelector('pre.src.main');
        host.hidden = false;
        XV.mount(host, { key: wrap.dataset.trace, code: pre.textContent, lang: 'java', html: pre.innerHTML });
        host.querySelector('.xv').focus({ preventScroll: true });
      } else {
        XV.unmountIn(host);
        host.hidden = true;
      }
    });
    /* inside the portal, chapter links open in the portal so the contents list stays in sync */
    if (FUN.inFrame) document.querySelectorAll('.pager a[data-topic]').forEach(a => { a.href = '../../subject.html?s=java&t=' + a.dataset.topic; a.target = '_top'; });
    else document.querySelector('.home-link').removeAttribute('target');
  }
  window.JAVAPAGE = { start };
})();
