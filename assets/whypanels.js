/* ===== Clear-why panels: the same animation pattern on every subject =====
   Around every animation of the site this script adds, in this order:
     a question card   a real-life question the animation answers
     its own inputs    in one row
     a rule strip      the rule in a few words
     the picture       with a notepad beside it: one short line per step, or per try when there are no steps
     Pip               a speech bubble around the explanation of the step
     a takeaway bar    the one sentence to remember, shown on the last step
     the player bar    first, back, Play, next, last, a slider, the step count and the speed
   The layout is in assets/animframe.css and is shared by every subject. The look is the one of the panels inside assets/playkit.js (first used on the DSA pages). A playkit widget that
   brings its own ask, rule, calc and take keeps them, and this script leaves it alone.

   It works from outside, so no engine and no page has to change: it finds the .cvz animations of assets/cvviz.js and
   the .viz players of assets/viz.js (also the copies written into older pages), and follows their step counter
   (.z-pos or .vz-cnt) and their explanation line (.z-read or .vz-msg).

   The words live in assets/why/<subject folder>.js, one entry for each animation:
     WHY.add({ key: ['question', 'rule', 'takeaway'] })
   key is the data-viz name. Shared names add what they draw: 'pk:heapify' (data-pk), and for data-k drawings, which
   belong to one page, 'flow:collections/hashput' (page name / data-k), or
   'walk:vectors/centroid-of-three-customers' (page name / title) for a worked example. An entry 'key@page' wins on that page only.
   All three are HTML. tools/why-build/check.js lists every animation that still has no entry.
   assets/voiceteach.js loads this file on every chapter page, and reads the takeaway aloud. ===== */
window.WHY = window.WHY || (() => {
  const here = (document.currentScript && document.currentScript.src) || '';
  const DATA = {};
  const pm = decodeURIComponent(location.pathname).match(/\/content\/([^/]+)\/([^/]+)\.html$/) || [];
  const page = pm[2] || '';
  const el = (tag, cls, html) => { const d = document.createElement(tag); d.className = cls; d.innerHTML = html || ''; return d; };

  const slug = t => t.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, '-').replace(/^-+/, '').slice(0, 100).replace(/-+$/, '');
  function keyOf(w) {
    const d = w.dataset;
    if (d.viz === 'pk') return 'pk:' + d.pk;
    if (d.viz === 'walk' && d.title) return `walk:${page}/${slug(d.title)}`;   /* a worked example is named by its title */
    return d.k ? `${d.viz}:${page}/${d.k}` : d.viz;
  }
  const entry = w => { const k = keyOf(w); return DATA[k + '@' + page] || DATA[k]; };

  /* one short line for the notepad: the arithmetic of the step when it has some, else its first sentence */
  function note(read) {
    const src = read.querySelector('.cai-now') || read;
    const c = src.cloneNode(true);
    c.querySelectorAll('table, pre, details, canvas, svg, button, .cai-log').forEach(x => x.remove());
    c.querySelectorAll('br, p, div, li').forEach(x => x.append(' '));
    /* powers and indexes keep their place: marked here, turned back into <sup> and <sub> by line() */
    c.querySelectorAll('sup').forEach(x => { x.textContent = '\uE001' + x.textContent.trim() + '\uE002'; });
    c.querySelectorAll('sub').forEach(x => { x.textContent = '\uE003' + x.textContent.trim() + '\uE004'; });
    const t = c.textContent.replace(/\s+/g, ' ').trim().replace(/^Step \d+( of \d+)?[.:]\s*/i, '');
    if (!t) return '';
    const m = /^(.+?[.!?])(?=\s+[A-Z0-9"'“]|$)/.exec(t);
    let one = m ? m[1] : t;
    if (one.length < 34 && m) { const n = /^(.+?[.!?])(?=\s|$)/.exec(t.slice(one.length).trim()); if (n) one += ' ' + n[1]; }
    if (one.length > 130) one = one.slice(0, 126).replace(/\s+\S*$/, '') + ' …';
    return one;
  }

  const TAG = { '\uE001': '<sup>', '\uE002': '</sup>', '\uE003': '<sub>', '\uE004': '</sub>', '&': '&amp;', '<': '&lt;', '>': '&gt;' };
  const line = t => t.replace(/[\uE001-\uE004&<>]/g, m => TAG[m]);

  /* ---------- the frame ----------
     Every animation gets the layout of the DSA pilot pages: badge, question, inputs in a row, rule, the picture with
     the notepad beside it, Pip's speech bubble, takeaway, player bar. The styles are in assets/animframe.css. The parts
     are only moved, so the handlers of every engine keep working. */
  const FACE = { start: '🙂', mid: '🤔', end: '🥳' };
  const talkBox = () => el('div', 'cw-talk', `<div class="cw-face" aria-hidden="true">${FACE.start}</div><div class="cw-bub"><b class="cw-who">Pip</b></div>`);
  function mood(w, k, n) {
    const t = w.querySelector('.cw-talk');
    if (!t || w.querySelector('.cw')) return;
    const end = n > 0 && k === n, f = end ? FACE.end : n && k > 0 ? FACE.mid : FACE.start;
    const face = t.firstChild, who = t.querySelector('.cw-who'), name = end ? 'Pip · All done!' : 'Pip';
    if (face.textContent !== f) face.textContent = f;
    if (who.textContent !== name) who.textContent = name;
  }

  /* a canvas animation (assets/cvviz.js). Reset builds its HTML again, so this runs again when the grid is gone */
  function frameCvz(w) {
    if (w.querySelector(':scope > .cw-grid') || !w.querySelector(':scope > .z-body')) return;
    const g = el('div', 'cw-grid');
    g.append(...[...w.childNodes].filter(x => !(x.classList && x.classList.contains('md-fsb'))));   /* the full screen button stays in its corner */
    w.append(g);
    w.classList.add('cw-host');
    const head = g.querySelector('.z-head'), ctl = g.querySelector('.z-ctl'), read = g.querySelector('.z-read');
    if (head) { head.prepend(el('span', 'cw-badge', '🎬 Try it')); const rs = ctl && ctl.querySelector('.rs'); if (rs) head.firstChild.after(rs); }
    if (read && !read.querySelector('.cw')) { const t = talkBox(); read.before(t); t.lastChild.append(read); }
    if (!ctl || !ctl.querySelector('.play') || !w.cvzState) return;
    const z = w.cvzState;
    const button = (cls, name) => { const b = el('button', cls); b.type = 'button'; b.title = name; b.setAttribute('aria-label', name); return b; };
    const first = button('cw-first', 'Go to the start'), last = button('cw-last', 'Go to the last step');
    const scrub = el('input', 'cw-scrub'); scrub.type = 'range'; scrub.min = 0; scrub.step = 1; scrub.setAttribute('aria-label', 'Choose a step');
    const rate = el('select', 'cw-rate', '<option value="0.5">0.5×</option><option value="1" selected>1×</option><option value="2">2×</option><option value="4">4×</option>'); rate.setAttribute('aria-label', 'Speed');
    first.onclick = () => z.go(0);
    last.onclick = () => z.go(z.n);
    scrub.oninput = () => z.go(+scrub.value);
    rate.onchange = () => z.setSpeed(+rate.value);
    ctl.append(first, last, scrub, rate);
    [['.bk', 'Back one step'], ['.stp', 'Next step']].forEach(([q, t]) => { const b = ctl.querySelector(q); b.title = t; b.setAttribute('aria-label', t); });
  }

  /* a .viz player: its body is a list of inputs, then the drawing, then the explanation and the player bar */
  const INPUT = '.vz-row, .vz-seg, .vz-ops, .vz-sl, .pk-form, .pk-rule, .pv-top, .pww-langs, .pwv-row, .mv-inp, .m2-sls, .m2-inputs, .mp-tr, .jp-chips, .an-form, input, textarea, select, button, label';
  const TAIL = '.vz-msg, .pk-talk, .pk-take, .vz-p, .vz-ctl';
  function frameViz(w, body, ask, rule, pad, take) {
    body.prepend(ask);
    /* the maths plots keep sliders and values in a column of their own: the sliders join the inputs row */
    const mv = body.querySelector(':scope > .mv-wrap'), mside = mv && !mv.querySelector('.vz-play') && mv.querySelector(':scope > .mv-side');
    if (mside) {
      const form = el('div', 'an-form');
      form.append(...[...mside.children].filter(x => x.matches('.vz-sl, .vz-row, .vz-seg, label')));
      if (form.childElementCount) mv.before(form);
      mv.classList.add('an-flat');
    }
    const kids = [...body.children].filter(x => x !== ask);
    let from = 0;
    while (from < kids.length && kids[from].matches(INPUT)) from++;
    let to = from;
    while (to < kids.length && !kids[to].matches(TAIL)) to++;
    if (to === from) from = Math.max(0, from - 1);                      /* only inputs: the last one is the thing to look at */
    const main = el('div', 'an-main'), pic = el('div', 'an-pic'), side = el('div', 'an-side');
    if (kids[from]) kids[from].before(rule, main); else body.append(rule, main);
    pic.append(...kids.slice(from, to));
    main.append(pic, side);
    main.after(take);
    /* Pip says the explanation line. A player without one lets Pip say its values, or the current line of a worked example */
    let read = body.querySelector('.vz-msg'), talk = read && read.closest('.pk-talk');
    if (!read) read = pic.querySelector('.mv-read, .mv-calc, [aria-live]');
    const steps = !read && pic.querySelector('.wk-steps');
    if (!talk) {
      talk = talkBox();
      const bub = talk.lastChild;
      if (read && pic.contains(read) && read.matches('.vz-msg')) { read.before(talk); bub.append(read); talk = null; }
      else if (read) bub.append(read);
      else bub.append(el('div', 'an-say'));
    }
    if (talk) main.append(talk);
    if (mside) { if (mside.childElementCount) side.append(mside); else mside.remove(); }
    side.append(pad);
    return { main, pic, read: read || steps || null, say: talk && talk.querySelector('.an-say') };
  }
  /* a drawing that does not fit beside the notepad takes the full width */
  const slides = x => x.clientWidth > 0 && x.scrollWidth > x.clientWidth + 4;
  function fit(f) {
    f.main.classList.remove('an-wide');
    if (f.pic.clientWidth && (slides(f.pic) || [...f.pic.querySelectorAll('.vz-scroll, .tw, pre, .pk-gw, .pk-row')].some(slides))) f.main.classList.add('an-wide');
  }
  const RO = typeof ResizeObserver === 'function' ? new ResizeObserver(l => l.forEach(x => { const f = FIT.get(x.target); if (f && f.w !== Math.round(x.contentRect.width)) { f.w = Math.round(x.contentRect.width); fit(f); } })) : null;
  const FIT = new WeakMap();

  const ST = new WeakMap();
  function attach(w) {
    const cvz = w.classList.contains('cvz');
    if (cvz) frameCvz(w);
    const e = entry(w);
    if (!e || w.querySelector('.pk-ask, .cw-ask')) return null;         /* no words yet, or panels of its own */
    const body = cvz ? w.querySelector(':scope > .cw-grid') : (w.querySelector('.vz-body') || w.querySelector('.vz-b'));
    if (!body) return null;
    const ask = el('div', 'why why-ask', '<span class="why-q" aria-hidden="true">?</span><p></p>');
    ask.lastChild.innerHTML = e[0];
    const rule = el('div', 'why why-rule', `<b>Rule</b><span>${e[1]}</span>`);
    const pad = el('div', 'why why-pad', '<div class="why-h"><b>✏️ Notepad</b></div><ol class="why-pl"></ol>');
    const take = el('div', 'why why-take', `<b>Remember</b><span>${e[2]}</span>`);
    pad.hidden = take.hidden = true;
    let read, f = null;
    if (cvz) { read = w.querySelector('.z-read'); body.querySelector('.z-body').before(ask, rule); body.querySelector('.z-body').after(pad, take); }
    else {
      f = frameViz(w, body, ask, rule, pad, take);
      read = f.read;
      FIT.set(f.main, f);
      if (RO) RO.observe(f.main); else fit(f);
    }
    const s = { ask, pad, take, read, f, list: pad.querySelector('ol'), notes: new Map(), tries: [], n: -1, last: '', cvz };
    ST.set(w, s);
    return s;
  }
  function counter(w, cvz) {
    const c = w.querySelector(cvz ? '.z-pos' : '.vz-cnt');
    const m = c && /(\d+)\s*(?:of|\/)\s*(\d+)/.exec(c.textContent);
    return m ? [+m[1], +m[2]] : null;
  }
  /* the notepad line of the step on screen */
  function lineOf(s) {
    const r = s.read;
    if (!r) return '';
    if (r.matches('.wk-steps')) {                                       /* a worked example: only its equations */
      const li = r.querySelector('li.cur');
      if (!li) return '';
      const q = [...li.querySelectorAll('.eq')].map(x => note(x)).filter(Boolean);
      return q.length ? q.join('\n') : note(li);
    }
    if (r.matches('.mv-read, .mv-calc')) {                              /* a list of values: the ones that changed */
      const now = r.innerHTML.split(/<br\s*\/?>|<\/div>|<\/p>/).map(h => note(el('div', '', h))).filter(Boolean);
      const old = s.vals || [], ch = now.filter(x => !old.includes(x));
      s.vals = now;
      return (ch.length ? ch : now).slice(0, 2).join('\n');
    }
    return note(r);
  }
  /* what Pip says when the player has no explanation line of its own */
  function pipLine(s, k, n) {
    let t = 'Try it. Press, move or type something and watch the picture change.';
    if (n > 0 && s.read && s.read.matches('.wk-steps')) {
      const li = s.read.querySelector('li.cur');
      if (!li || !k) t = 'Press Play, or the next arrow. We solve it one line at a time.';
      else {
        const c = li.cloneNode(true), q = c.querySelector('.eq');
        if (q) { while (q.nextSibling) q.nextSibling.remove(); let p = q; while (p !== c) { while (p.nextSibling) p.nextSibling.remove(); p = p.parentNode; } q.remove(); }
        const h = c.textContent.replace(/\s+/g, ' ').trim().replace(/[\s:,=(]+$/, '');
        t = `Step ${k} of ${n}. ${h.length > 3 ? h + (/[.!?]$/.test(h) ? '' : '.') : 'Read the line that is lit.'}`;
      }
    } else if (n > 0) t = k ? `Step ${k} of ${n}. Watch what changed in the picture.` : 'Press Play, or the next arrow, to go one step at a time.';
    if (s.f.say.textContent !== t) s.f.say.textContent = t;
  }
  /* After a jump (last step, slider, or an animation that opens on its last step) the steps in between are shown once
     and noted, so the notepad has every line. It stops after a short time on heavy animations. */
  function fill(w, s, k, n) {
    const miss = [];
    for (let i = 1; i < k; i++) if (!s.notes.has(i)) miss.push(i);
    if (!miss.length || s.filled === n) return false;
    const z = s.cvz && w.cvzState, play = w.querySelector('.vz-play'), range = !s.cvz && play && play.parentElement.querySelector('input[type=range]');
    const go = z ? i => { z.step = i; z.redraw(true); } : range ? i => { range.value = i - (n - range.max); range.dispatchEvent(new Event('input')); } : null;
    if (!go) return false;
    const t0 = performance.now();
    s.filled = n;
    for (const i of miss.slice(-60)) { go(i); s.notes.set(i, lineOf(s)); if (performance.now() - t0 > 150) break; }
    go(k);
    w.querySelectorAll('.pk-bit-fx').forEach(x => x.remove());
    return true;
  }
  const playing = w => /pause/i.test((w.querySelector('.play, .vz-play') || {}).textContent || '');
  function rowsOut(s, rows, now, empty) {
    const html = s.read ? (rows.length ? rows.map(([i, t]) => `<li value="${i}"${i === now ? ' class="now"' : ''}></li>`).join('') : `<li class="why-e">${empty}</li>`) : '';
    s.pad.hidden = !html;
    const sig = html + rows.map(x => x[1]).join('|');
    if (sig === s.last) return;
    s.last = sig;
    s.list.innerHTML = html;
    rows.forEach((r, i) => { s.list.children[i].innerHTML = line(r[1]); });
    s.list.scrollTop = s.list.scrollHeight;
  }
  function update(w) {
    const cvz = w.classList.contains('cvz');
    if (cvz ? !w.dataset.on : !w.classList.contains('vz-done')) return;
    let s = ST.get(w);
    if (!s || !s.ask.isConnected) s = attach(w);
    const pos = counter(w, cvz), [k, n] = pos || [0, 0];
    const sc = cvz && w.querySelector('.cw-scrub');
    if (sc) { sc.max = n; sc.value = k; sc.style.setProperty('--cw-fill', (n ? k / n * 100 : 0) + '%'); }
    if (!s) {                                                           /* its own panels are drawn again on each step: show the newest line */
      const pad = w.querySelector('.cw-pl'), on = w.querySelector('.cw-src .on');
      if (pad) pad.scrollTop = pad.scrollHeight;
      if (on) on.parentNode.scrollTop = Math.max(0, on.offsetTop - on.parentNode.offsetTop - 40);
      return;
    }
    if (s.read && !s.read.isConnected) s.read = w.querySelector(cvz ? '.z-read' : '.vz-msg');
    mood(w, k, n);
    if (s.f && s.f.say) pipLine(s, k, n);
    if (n < 2) {
      /* nothing to step through: the takeaway stays in view, and the notepad keeps what each try of the reader gave */
      s.take.hidden = false;
      const t = s.read ? lineOf(s) : '';
      clearTimeout(s.wait);
      const put = () => { if (t && t !== s.tries[s.tries.length - 1]) { s.tries.push(t); if (s.tries.length > 12) s.tries.shift(); } rowsOut(s, s.tries.map((x, i) => [i + 1, x]), s.tries.length, 'Change something. What you find is written here.'); };
      if (s.tries.length) s.wait = setTimeout(put, 450); else put();
      return;
    }
    if (n !== s.n || k === 0) { s.notes.clear(); s.n = n; s.filled = 0; }
    if (k > 1 && s.read && !s.notes.has(k - 1) && !playing(w)) fill(w, s, k, n);
    if (k > 0 && s.read) { const t = lineOf(s); if (t) s.notes.set(k, t); else s.notes.delete(k); }
    rowsOut(s, [...s.notes].filter(x => x[0] <= k && x[1]).sort((a, b) => a[0] - b[0]), k, 'One short line for each step shows up here.');
    s.take.hidden = k < n;
  }

  /* repaint at most once a frame, however many parts of an animation changed */
  const dirty = new Set();
  let queued = false;
  const mark = w => { if (!w) return; dirty.add(w); if (!queued) { queued = true; requestAnimationFrame(flush); } };
  function flush() { queued = false; const l = [...dirty]; dirty.clear(); l.forEach(w => { if (w.isConnected) update(w); }); }
  const all = root => root.querySelectorAll('.cvz[data-viz], .viz[data-viz]').forEach(mark);
  function start() {
    all(document);
    new MutationObserver(ms => ms.forEach(m => {
      const t = m.target.nodeType === 1 ? m.target : m.target.parentElement;
      if (!t || t.closest('.why, .an-say, .cw-face, .cw-who, .vt-vb')) return;
      const w = t.closest('.cvz[data-viz], .viz[data-viz]');
      if (w) { mark(w); return; }
      m.addedNodes.forEach(x => { if (x.nodeType !== 1) return; if (x.matches('.cvz[data-viz], .viz[data-viz]')) mark(x); else if (x.firstElementChild) all(x); });
    })).observe(document.body, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ['data-on'] });
  }
  function add(map) { Object.assign(DATA, map); if (document.body) all(document); }

  const css = `
.why[hidden],.why-pad[hidden]{display:none!important}
.why{--wl:var(--md-primary,var(--accent,#4f46e5));--wb:var(--md-outline-variant,var(--line,#d5d9e5));--wi:var(--md-on-surface,var(--ink,#1d2335));--wi2:var(--md-on-surface-variant,var(--ink2,#555e75));
  --ws:var(--md-sc-lowest,var(--surface,#fff));--ws2:var(--md-sc-low,var(--bg,#f6f7fb));--wf:var(--md-font,var(--font,system-ui));--wm:var(--md-mono,var(--font-mono,monospace));--wh:color-mix(in srgb,var(--wl) 14%,transparent);box-sizing:border-box}
.why-ask{display:flex;gap:12px;align-items:center;margin:4px 0 10px;padding:12px 16px;border-radius:20px;background:var(--ws);border:1.5px solid var(--wb)}
.why-ask p{margin:0;font:700 15.5px/1.4 var(--wf);color:var(--wi)}
.why-q{flex:none;width:32px;height:32px;border-radius:50%;display:grid;place-items:center;font:800 17px var(--wf);background:var(--md-primary-container,var(--accent-soft,#e6e4ff));color:var(--md-on-primary-container,var(--accent-deep,#312e81))}
.why-rule,.why-take{display:flex;flex-wrap:wrap;gap:4px 10px;align-items:baseline;border-radius:14px;padding:8px 14px;margin:0 0 10px}
.why-rule{background:var(--ws2);border:1.5px dashed var(--wb)}
.why-rule b,.why-take b{font:800 11px var(--wf);letter-spacing:1.2px;text-transform:uppercase;opacity:.8}
.why-rule sup,.why-rule sub,.why-pl sup,.why-pl sub{font-size:.78em;line-height:0}
.why-rule span{min-width:0;overflow-wrap:anywhere;font:700 13px/1.5 var(--wm);font-variant-ligatures:none;color:var(--wl)}
.why-take{margin:10px 0;background:var(--md-inverse-surface,#1d2335);color:var(--md-inverse-on-surface,#f2f4ff);animation:why-rise .5s ease-out}
.why-take span{font:700 14.5px/1.45 var(--wf);flex:1 1 220px}
.why-pad{border-radius:16px;border:1.5px solid var(--wb);overflow:hidden;min-width:0;background:var(--ws2)}
.why-h{display:flex;align-items:center;gap:6px;padding:7px 12px;border-bottom:1px solid var(--wb);color:var(--wi)}
.why-h b{font:800 12.5px var(--wf);margin-right:auto}
.why-pl{list-style:none!important;margin:0!important;padding:6px 12px 8px!important;max-height:230px;overflow:auto}
.why-pl li{margin:0;font:500 13px/1.6 var(--wm);font-variant-ligatures:none;white-space:pre-wrap;overflow-wrap:anywhere;color:var(--wi2);padding:1px 6px;border-radius:6px}
.why-pl li.now{color:var(--wi);font-weight:700;background:var(--wh);animation:why-write .45s ease-out}
.why-pl li.why-e{font:italic 500 13px/1.6 var(--wf)}
@keyframes why-write{from{clip-path:inset(0 100% 0 0)}to{clip-path:inset(0)}}
@keyframes why-rise{from{transform:translateY(6px);opacity:0}to{transform:none;opacity:1}}
@media (prefers-reduced-motion:reduce){.why-pl li.now,.why-take{animation:none}}
@media print{.why-pl{max-height:none}}`;
  const st = document.createElement('style'); st.id = 'why-css'; st.textContent = css; document.head.append(st);
  if (here) { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = new URL('animframe.css', here).href; document.head.append(l); }
  if (pm[1] && here) {
    const d = document.createElement('script');
    d.src = new URL('why/' + pm[1] + '.js', here).href;
    const go = () => { if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start(); };
    d.onload = go;
    d.onerror = () => { d.remove(); go(); };                            /* a subject without words still gets the frame */
    document.head.append(d);
  }
  return {
    add, data: DATA, keyOf, entry,
    /* what the voice adds after the explanation of a step */
    say(w) {
      const s = w && ST.get(w), c = s && s.ask.isConnected && counter(w, s.cvz);
      return c && c[0] === c[1] && c[0] > 0 ? ' Remember: ' + s.take.lastChild.textContent : '';
    }
  };
})();
