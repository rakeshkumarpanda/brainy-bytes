/* ===== System Design in the language of the reader =====
   Every program, download, assignment and link to another subject on the page follows one choice: Python, Java,
   JavaScript, TypeScript, Go or Rust. The choice is kept in localStorage 'pk-lang', the same key that the code beside
   the animations and the DSA subject use, so it is made once for the whole site.

   The page holds the Python programs. The other languages lie in files/<chapter>/langs.js, which is loaded when the
   reader picks one of them. tools/sd-build/langkit.py writes that file, and tools/sd-build/langrun.py ran every
   program in it for real. Each page has <script id="sdlangs"> with the list of what exists, then this script. ===== */
const SDLANG = (() => {
  const LANGS = [['python', 'Python', 'py', 'py'], ['java', 'Java', 'java', 'java'], ['javascript', 'JavaScript', 'js', 'js'], ['typescript', 'TypeScript', 'ts', 'js'], ['go', 'Go', 'go', 'go'], ['rust', 'Rust', 'rs', 'rs']];
  const NAME = {}, EXT = {}, HL = {};
  LANGS.forEach(([k, n, e, h]) => { NAME[k] = n; EXT[k] = e; HL[k] = h; });
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const PAGE = window.CVPAGE, slug = PAGE.data.slug, HAVE = JSON.parse($('#sdlangs').textContent);
  let store = null, loading = null, failed = false;

  function read() {
    let l = '';
    try { l = localStorage.getItem('pk-lang') || ''; } catch (e) { /* private mode */ }
    return NAME[l] ? l : 'python';
  }
  let lang = read();
  function pick(l) {
    if (!NAME[l]) return;
    try { localStorage.setItem('pk-lang', l); } catch (e) { /* private mode */ }
    document.dispatchEvent(new CustomEvent('bb-lang', { detail: l }));
  }
  document.addEventListener('bb-lang', e => { if (NAME[e.detail] && e.detail !== lang) { lang = e.detail; paint(); } });
  window.addEventListener('storage', e => { if (e.key === 'pk-lang' && NAME[e.newValue] && e.newValue !== lang) pick(e.newValue); });

  /* ---------- the file with the other languages ---------- */
  function data(d) { store = d; }
  function load() {
    if (store) return Promise.resolve();
    return loading || (loading = new Promise(done => {
      const s = document.createElement('script');
      s.src = `./files/${slug}/langs.js`;
      s.onload = done;
      s.onerror = () => { failed = true; loading = null; done(); };
      document.head.appendChild(s);
    }));
  }

  /* ---------- choosing ---------- */
  const buttons = (list, on) => list.map(l => `<button type="button" data-sdl="${l}" aria-pressed="${l === on}">${NAME[l]}</button>`).join('');
  document.addEventListener('click', e => {
    const b = e.target.closest('[data-sdl]');
    if (!b) return;
    /* the page above the button may change its height, so keep the button where the finger is */
    const y = b.getBoundingClientRect().top;
    pick(b.dataset.sdl);
    const hold = () => { if (b.isConnected) window.scrollBy({ top: b.getBoundingClientRect().top - y, behavior: 'instant' }); };
    hold(); load().then(() => requestAnimationFrame(hold));
  });

  const bar = document.createElement('div');
  bar.className = 'sdl-bar';
  const tabs = $('.cv-tabs');
  tabs.parentNode.insertBefore(bar, tabs);

  /* ---------- programs ---------- */
  const progs = [];
  $$('.cv-code[data-k], .sdl-real[data-k]').forEach(el => {
    const key = el.dataset.k, have = HAVE.programs[key];
    if (!have || el.closest('.sdl')) return;
    const box = document.createElement('div');
    box.className = 'sdl';
    box.innerHTML = `<div class="sdl-tabs" role="group" aria-label="Language of this program"></div><div class="sdl-py"></div><div class="sdl-x" data-no-voice hidden></div>`;
    const real = el.classList.contains('sdl-real');
    /* the download row (and the note for programs that run at home) stand right after the box */
    const mine = [el];
    for (let n = el.nextElementSibling; !real && n && (n.classList.contains('py-dlrow') || n.classList.contains('py-local')); n = n.nextElementSibling) mine.push(n);
    el.parentNode.insertBefore(box, el);
    $('.sdl-py', box).append(...mine);
    progs.push({ key, box, real, have: ['python', ...LANGS.map(l => l[0]).filter(l => have.includes(l))] });
  });

  const lines = (code, l) => LEARN.hl(code, HL[l]).split('\n').map(t => `<span class="ln">${t || ' '}</span>`).join('');
  function copy(b, text) {
    const done = () => { b.textContent = 'Copied'; setTimeout(() => { b.textContent = 'Copy'; }, 1200); };
    if (navigator.clipboard) navigator.clipboard.writeText(text).then(done, done); else done();
  }
  function showProgram(P) {
    const has = P.have.includes(lang), l = has ? lang : 'python';
    $('.sdl-tabs', P.box).innerHTML = buttons(P.have, l) + (has ? '' : `<span>This program has no ${NAME[lang]} version yet, so you see Python.</span>`);
    const py = $('.sdl-py', P.box), x = $('.sdl-x', P.box);
    py.hidden = l !== 'python'; x.hidden = l === 'python';
    if (l === 'python' || x.dataset.at === l) return;
    const c = store && store.programs[P.key] && store.programs[P.key][l];
    if (!c) { x.dataset.at = ''; x.innerHTML = `<p class="sdl-wait">${failed ? `The ${NAME[l]} programs could not be loaded. Check your internet connection and press the button again.` : `Loading the ${NAME[l]} version`}</p>`; return; }
    x.dataset.at = l;
    const file = `${P.key}.${EXT[l]}`;
    const where = P.real ? ($('.sd-out b', py) || { textContent: '' }).textContent.replace(/^Output \((.*)\)$/, '$1') : '';
    const cap = P.real ? `Output of the ${NAME[l]} program (${esc(where)})` : `Output of the ${NAME[l]} program`;
    const need = P.real ? ($('.py-local', py) || { innerHTML: '' }).innerHTML : '';
    const servers = /It needs ([^<]*?), which a browser tab cannot give/.exec(need);
    x.innerHTML = (c.note ? `<p class="sdl-note"><b>In ${NAME[l]}.</b> ${esc(c.note)}</p>` : '') +
      `<div class="cv-code"><div class="cc-bar"><span class="lbl">${NAME[l]}</span>${c.step ? '<button type="button" class="x-step">Run line by line</button>' : ''}${c.run ? '<button type="button" class="x-edit">Edit and run</button>' : ''}<button type="button" class="x-copy">Copy</button></div>
      <pre class="cc-src" data-no-try>${lines(c.src, l)}</pre>
      <div class="cc-cap">${cap}</div><pre class="cc-out">${esc(c.out)}</pre><div class="cc-live"></div></div>` +
      (c.notes ? `<ol class="pl-notes">${c.notes.map(([n, t]) => `<li><b>Line ${n}</b> ${esc(t)}</li>`).join('')}</ol>` : '') +
      (c.varies ? `<p class="sdl-note"><b>The numbers differ from the lesson text.</b> ${esc(c.varies)} The text quotes the run of the Python program.</p>` : '') +
      (servers ? `<div class="py-local"><b>Run this one on your own computer.</b> It needs ${servers[1]}, which a browser tab cannot give, so the page shows the output of a real run instead of a Run button.</div>` : '') +
      `<div class="py-dlrow"><a class="py-dl" href="./files/${slug}/${file}" download>Download this program (.${EXT[l]})</a><span>${c.how}</span></div>`;
    const live = $('.cc-live', x);
    $('.x-copy', x).onclick = e => { const ed = $('.cc-ed', x); copy(e.target, ed ? ed.value : c.src); };
    if (c.step) $('.x-step', x).onclick = () => {
      const ed = $('.cc-ed', x);
      if (!window.PLAYSIDE) return;
      window.PLAYSIDE.open(l, ed ? ed.value : c.src, `The ${NAME[l]} program of the lesson is in the editor. Press Step line by line to watch every line and every variable.`);
    };
    if (c.run) $('.x-edit', x).onclick = e => {
      const on = !e.target.classList.contains('on');
      e.target.classList.toggle('on', on);
      live.innerHTML = '';
      if (on) editor(live, l, c.src);
    };
  }

  function editor(host, l, src) {
    host.innerHTML = `<div class="cc-cap">Your copy. Change any value, then run it</div><textarea class="cc-ed" spellcheck="false" aria-label="${NAME[l]} code"></textarea>
      <div class="st-ctl"><button type="button" class="r-run">Run</button><button type="button" class="r-stop" hidden>Stop</button><button type="button" class="r-reset">Reset the code</button></div>
      <div class="cc-status" role="status"></div><pre class="cc-out"></pre>`;
    const ed = $('.cc-ed', host), out = $('.cc-out', host), status = $('.cc-status', host), stop = $('.r-stop', host), run = $('.r-run', host);
    prepare(ed, src, 520);
    run.onclick = async () => {
      out.textContent = ''; stop.hidden = false; run.disabled = true;
      const r = await SDRUN.run(l, ed.value, t => { status.textContent = t; });
      stop.hidden = true; run.disabled = false;
      out.textContent = r.out;
      if (r.err) { const s = document.createElement('span'); s.className = 'err'; s.textContent = (r.out ? '\n' : '') + r.err; out.appendChild(s); }
      status.textContent = r.err ? '' : l === 'rust' ? 'Compiled and run on the official Rust Playground.' : `Finished in your browser.`;
    };
    stop.onclick = () => SDRUN.stop();
    $('.r-reset', host).onclick = () => { ed.value = src; };
  }
  function prepare(ed, text, max) {
    ed.value = text;
    ed.style.height = Math.min(max, 30 + 21 * text.split('\n').length) + 'px';
    ed.addEventListener('keydown', e => {
      if (e.key === 'Tab' && !e.shiftKey) { e.preventDefault(); ed.setRangeText('    ', ed.selectionStart, ed.selectionEnd, 'end'); ed.dispatchEvent(new Event('input')); }
    });
  }

  /* ---------- assignments ---------- */
  function showAssign(item) {
    const id = item.dataset.id, have = ['python', ...LANGS.map(l => l[0]).filter(l => (HAVE.assign[id] || []).includes(l))];
    if (have.length < 2) return;
    let row = $('.sdl-tabs', item), box = $('.sdl-as', item);
    if (!row) {
      row = document.createElement('div'); row.className = 'sdl-tabs'; row.setAttribute('role', 'group'); row.setAttribute('aria-label', 'Language of this assignment');
      box = document.createElement('div'); box.className = 'sdl-as'; box.hidden = true;
      const task = $('.as-task', item);
      task.after(row);
      /* the Python editor, buttons, tests and answer share one box, so they can hide together */
      const py = document.createElement('div'); py.className = 'sdl-aspy';
      let n = row.nextElementSibling;
      while (n) { const nx = n.nextElementSibling; py.appendChild(n); n = nx; }
      row.after(py, box);
    }
    const l = have.includes(lang) ? lang : 'python';
    row.innerHTML = buttons(have, l);
    $('.sdl-aspy', item).hidden = l !== 'python';
    box.hidden = l === 'python';
    if (l === 'python' || box.dataset.at === l) return;
    const a = store && store.assign[id] && store.assign[id][l];
    if (!a) { box.dataset.at = ''; box.innerHTML = `<p class="sdl-wait">${failed ? 'This language could not be loaded. Check your internet connection and press the button again.' : 'Loading'}</p>`; return; }
    box.dataset.at = l;
    const A = PAGE.data.assign.find(x => x.id === id), key = `code-${id}-${l}`;
    box.innerHTML = `<p class="sdl-note">The task above uses the Python names. In ${NAME[l]} the function has the name that stands in the box${l === 'java' ? '. Write static methods, the class around them is added for you' : ''}.</p>
      <textarea class="cc-ed" spellcheck="false" aria-label="Your solution in ${NAME[l]}"></textarea>
      <div class="st-ctl">${a.run ? '<button type="button" class="a-run">Run the tests</button><button type="button" class="r-stop" hidden>Stop</button>' : ''}<button type="button" class="a-hint">Hint</button><button type="button" class="a-sol">Show the model answer</button><button type="button" class="a-reset">Reset</button></div>
      <div class="cc-status" role="status">${a.run ? '' : `This one needs parts of ${NAME[l]} that the browser runner does not have. Write it in your own editor and compare with the model answer.`}</div>
      <ul class="as-tests">${a.tests.map(t => `<li>${esc(t.call)} should give ${esc(t.want)}</li>`).join('')}</ul>
      <div class="as-more"><div class="a-hintbox" hidden>${A.hint}</div><div class="a-solbox" hidden><pre class="cc-src" data-no-try>${lines(a.solution, l)}</pre><div>${A.why}</div></div></div>`;
    const ed = $('.cc-ed', box), status = $('.cc-status', box), flip = s => { const h = $(s, box); h.hidden = !h.hidden; };
    prepare(ed, PAGE.store.get(key, a.starter), 480);
    ed.addEventListener('input', () => PAGE.store.set(key, ed.value));
    $('.a-hint', box).onclick = () => flip('.a-hintbox');
    $('.a-sol', box).onclick = () => flip('.a-solbox');
    $('.a-reset', box).onclick = () => { ed.value = a.starter; PAGE.store.set(key, a.starter); };
    if (!a.run) return;
    const run = $('.a-run', box), stop = $('.r-stop', box);
    stop.onclick = () => SDRUN.stop();
    run.onclick = async () => {
      status.textContent = 'Running the tests'; stop.hidden = false; run.disabled = true;
      const r = await SDRUN.test(l, ed.value, a.tests, t => { status.textContent = t; });
      stop.hidden = true; run.disabled = false;
      if (r.error) { status.textContent = r.error; return; }
      const lis = $$('.as-tests li', box);
      let good = 0;
      r.res.forEach((x, k) => {
        lis[k].className = x.ok ? 'ok' : 'bad';
        if (x.ok) good++;
        lis[k].textContent = `${x.ok ? 'Pass' : 'Fail'}: ${a.tests[k].call} should give ${a.tests[k].want}` + (x.ok ? '' : x.err ? `, it stopped with ${x.err}` : `, it gave ${x.got}`);
      });
      const all = good === r.res.length;
      status.textContent = all ? 'Every test passes. Well done.' : `${good} of ${r.res.length} tests pass.`;
      if (all) { PAGE.store.set('as-' + id, true); const s = $('.as-state', item); s.textContent = 'Passed'; s.classList.add('ok'); FUN.confetti(); }
    };
  }
  document.addEventListener('cv-built', e => { if (e.detail === 'assign') paintAssign(); });
  function paintAssign() { $$('.as-item').forEach(showAssign); }

  /* the card with practice.py and solutions.py at the end of the last lesson */
  const kit = ($('.py-dl2 a[href$="/practice.py"]') || document.createElement('a')).closest('.ck-nb'), kitPy = kit && kit.innerHTML;
  function paintKit() {
    if (!kit) return;
    const ids = PAGE.data.assign.filter(a => (HAVE.assign[a.id] || []).includes(lang));
    if (lang === 'python' || !ids.length) { if (kit.dataset.at) { kit.innerHTML = kitPy; kit.dataset.at = ''; } return; }
    kit.dataset.at = lang;
    kit.innerHTML = kitPy;
    const e = EXT[lang];
    $('.ck-nb-i', kit).textContent = '.' + e;
    $('small', kit).textContent = `Every assignment has a ${NAME[lang]} file with the starter code and its tests, and a second file with the model answer. Both print PASS or FAIL for every test.`;
    $('.py-dl2', kit).outerHTML = `<div class="sdl-kit">${ids.map(a => `<div><span>${a.title}</span><a href="./files/${slug}/practice-${a.id}.${e}" download>Practice file</a><a href="./files/${slug}/solution-${a.id}.${e}" download>Model answer</a></div>`).join('')}</div>`;
  }

  /* ---------- links to other subjects ---------- */
  const url = t => `../../subject.html?s=${t[0]}&t=${t[1]}`;
  const SUBJ = { python: 1, java: 1, javascript: 1, golang: 1, rust: 1 };
  /* a card in the text that leads to a chapter of a language subject belongs to one of the topics of SDLINKS */
  const cards = $$('.ga-see a.ck-nb-a').map(a => {
    const m = /[?&]s=([\w-]+)&t=([\w-]+)/.exec(a.getAttribute('href'));
    if (!m || !SUBJ[m[1]]) return null;
    const topic = Object.keys(SDLINKS).find(k => Object.values(SDLINKS[k].at).some(t => t[0] === m[1] && t[1] === m[2]));
    const box = a.closest('.ga-see');
    return topic ? { a, topic, box, subject: m[1], href: a.getAttribute('href'), title: $('b', box).innerHTML, why: $('span', box).innerHTML } : null;
  }).filter(Boolean);
  /* a page that already shows one card for each language keeps them all, with the picked language on top */
  const allLangs = cards.length > 2;
  const ends = [];
  (SDCHAPTER[slug] || '').split(' ').filter(t => t && !allLangs && !cards.some(c => c.topic === t)).forEach(topic => {
    const last = $$('.cv-lesson').pop(), nav = last && $('.cv-lnav', last);
    if (!nav) return;
    const box = document.createElement('div');
    box.className = 'ml-link ga-see sdl-end';
    nav.before(box);
    ends.push({ topic, box });
  });
  const LINKLANG = t => LANGS.map(l => l[0]).filter(l => SDLINKS[t].at[l]);
  function target(topic) { const at = SDLINKS[topic].at; return at[lang] ? lang : LINKLANG(topic)[0]; }
  const others = (topic, now) => LINKLANG(topic).filter(l => l !== now && SDLINKS[topic].at[l][1] !== SDLINKS[topic].at[now][1]).map(l => { const t = SDLINKS[topic].at[l]; return `<a href="${url(t)}" target="_top" title="${esc(t[2])}">${NAME[l]}</a>`; }).join('');
  function paintLinks() {
    if (allLangs) {
      const mine = cards.find(c => c.subject === (SDLINKS[c.topic].at[lang] || [])[0]);
      if (mine) cards.find(c => !(c.box.previousElementSibling && c.box.previousElementSibling.classList.contains('ga-see'))).box.before(mine.box);
    } else cards.forEach(c => {
      const l = target(c.topic), t = SDLINKS[c.topic].at[l], own = c.subject === t[0] && c.href.includes('t=' + t[1]);
      c.a.href = own ? c.href : url(t);
      $('b', c.box).innerHTML = own ? c.title : `${esc(SDLINKS[c.topic].what)}, in ${NAME[l]}`;
      $('span', c.box).innerHTML = own ? c.why : `The chapter is called: ${esc(t[2])}.`;
      let row = $('.sdl-also', c.box);
      if (!row) { row = document.createElement('div'); row.className = 'sdl-also'; $('div', c.box).appendChild(row); }
      const o = others(c.topic, l);
      row.innerHTML = (l === lang ? '' : `<small>The ${NAME[lang]} subject has no chapter on this yet.</small>`) + (o ? `<small>The same topic in</small>${o}` : '');
    });
    ends.forEach(c => {
      const l = target(c.topic), t = SDLINKS[c.topic].at[l], o = others(c.topic, l);
      c.box.innerHTML = `<div><b>${esc(SDLINKS[c.topic].what)}, in ${NAME[l]}</b><span>${l === lang ? '' : `The ${NAME[lang]} subject has no chapter on this yet. `}${esc(t[2])}. You do not need it to understand this chapter. It shows the same ideas with the tools of the language.</span>${o ? `<div class="sdl-also"><small>The same topic in</small>${o}</div>` : ''}</div><a class="ck-nb-a" href="${url(t)}" target="_top">Open that chapter</a>`;
    });
  }

  /* the chapters that show one program in four or six tabs (object oriented design) follow the choice too */
  const paintTabs = () => $$('.sd-four').forEach(f => { const b = $(`.ld-t[data-ld="${lang}"]`, f); if (b && !b.classList.contains('on')) b.click(); });
  document.addEventListener('click', e => { const b = e.target.closest('.sd-four .ld-t'); if (b && e.isTrusted) pick(b.dataset.ld); });

  function paint() {
    const many = progs.length || Object.keys(HAVE.assign).length || $('.sd-four');
    bar.hidden = !many && !cards.length && !ends.length;
    bar.innerHTML = `<b>Your programming language</b><div class="sdl-tabs" role="group" aria-label="Programming language of the page">${buttons(LANGS.map(l => l[0]), lang)}</div><span>Programs, downloads, assignments and links to other subjects follow this choice.</span>`;
    const show = () => { progs.forEach(showProgram); paintAssign(); };
    show(); paintKit(); paintLinks(); paintTabs();
    if (lang !== 'python' && !store && (progs.length || Object.keys(HAVE.assign).length)) load().then(show);
  }
  paint();
  return { data, pick, get lang() { return lang; } };
})();
