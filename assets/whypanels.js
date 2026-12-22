/* ===== Clear-why panels: the same animation pattern on every subject =====
   Around every animation of the site this script adds, in this order:
     a question card   a real-life question the animation answers
     a rule strip      the rule in a few words
     (the animation itself, with its own inputs, Play, Step, Back and Reset)
     a notepad         one short line per step, rebuilt when the reader goes back or resets
     a takeaway bar    the one sentence to remember, shown on the last step
   The look is the one of the panels inside assets/playkit.js (first used on the DSA pages). A playkit widget that
   brings its own ask, rule, calc and take keeps them, and this script leaves it alone.

   It works from outside, so no engine and no page has to change: it finds the .cvz animations of assets/cvviz.js and
   the .viz players of assets/viz.js (also the copies written into older pages), and follows their step counter
   (.z-pos or .vz-cnt) and their explanation line (.z-read or .vz-msg).

   The words live in assets/why/<subject folder>.js, one entry for each animation:
     WHY.add({ key: ['question', 'rule', 'takeaway'] })
   key is the data-viz name. Shared names add what they draw: 'pk:heapify' (data-pk), and for data-k drawings, which
   belong to one page, 'flow:collections/hashput' (page name / data-k). An entry 'key@page' wins on that page only.
   All three are HTML. tools/why-build/check.js lists every animation that still has no entry.
   assets/voiceteach.js loads this file on every chapter page, and reads the takeaway aloud. ===== */
window.WHY = window.WHY || (() => {
  const here = (document.currentScript && document.currentScript.src) || '';
  const DATA = {};
  const pm = decodeURIComponent(location.pathname).match(/\/content\/([^/]+)\/([^/]+)\.html$/) || [];
  const page = pm[2] || '';
  const el = (tag, cls, html) => { const d = document.createElement(tag); d.className = cls; d.innerHTML = html || ''; return d; };

  function keyOf(w) {
    const d = w.dataset;
    if (d.viz === 'pk') return 'pk:' + d.pk;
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

  const ST = new WeakMap();
  function attach(w) {
    const e = entry(w);
    if (!e || w.querySelector('.pk-ask, .cw-ask')) return null;
    const cvz = w.classList.contains('cvz');
    const body = cvz ? w.querySelector(':scope > .z-body') : (w.querySelector('.vz-body') || w.querySelector('.vz-b'));
    if (!body) return null;
    const read = cvz ? w.querySelector(':scope > .z-read') : body.querySelector('.vz-msg');
    const ask = el('div', 'why why-ask', '<span class="why-q" aria-hidden="true">?</span><p></p>');
    ask.lastChild.innerHTML = e[0];
    const rule = el('div', 'why why-rule', `<b>Rule</b><span>${e[1]}</span>`);
    const pad = el('div', 'why why-pad', '<div class="why-h"><b>✏️ Notepad</b></div><ol class="why-pl"></ol>');
    const take = el('div', 'why why-take', `<b>Remember</b><span>${e[2]}</span>`);
    pad.hidden = take.hidden = true;
    if (cvz) { body.before(ask, rule); body.after(pad, take); }
    else {
      const main = body.querySelector(':scope > .pk-main');
      body.prepend(ask);
      if (main) main.before(rule); else ask.after(rule);
      const line = read && (read.closest('.pk-talk') || read);
      if (line) line.before(pad, take); else body.append(pad, take);
    }
    const s = { ask, pad, take, read, list: pad.querySelector('ol'), notes: new Map(), n: -1, last: '', cvz };
    ST.set(w, s);
    return s;
  }
  function counter(w, cvz) {
    const c = w.querySelector(cvz ? '.z-pos' : '.vz-cnt');
    const m = c && /(\d+)\s*(?:of|\/)\s*(\d+)/.exec(c.textContent);
    return m ? [+m[1], +m[2]] : null;
  }
  function update(w) {
    if (w.classList.contains('cvz') ? !w.dataset.on : !w.classList.contains('vz-done')) return;
    let s = ST.get(w);
    if (!s || !s.ask.isConnected) s = attach(w);
    if (!s) return;
    if (s.read && !s.read.isConnected) s.read = w.querySelector(s.cvz ? ':scope > .z-read' : '.vz-msg');
    const pos = counter(w, s.cvz);
    if (!pos || pos[1] < 1) { s.take.hidden = false; return; }          /* nothing to step through, so the takeaway stays in view */
    const [k, n] = pos;
    if (n !== s.n || k === 0) { s.notes.clear(); s.n = n; }
    if (k > 0 && s.read) { const t = note(s.read); if (t) s.notes.set(k, t); else s.notes.delete(k); }
    const rows = [...s.notes].filter(x => x[0] <= k).sort((a, b) => a[0] - b[0]);
    const html = n > 1 && s.read ? (rows.length ? rows.map(([i, t]) => `<li value="${i}"${i === k ? ' class="now"' : ''}></li>`).join('') : '<li class="why-e">One short line for each step shows up here.</li>') : '';
    s.pad.hidden = !html;
    const sig = html + rows.map(x => x[1]).join('|');
    if (sig !== s.last) {
      s.last = sig;
      s.list.innerHTML = html;
      rows.forEach((r, i) => { s.list.children[i].innerHTML = line(r[1]); });
      s.list.scrollTop = s.list.scrollHeight;
    }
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
      if (!t || t.closest('.why')) return;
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
.why-pl{list-style:none!important;margin:0!important;padding:6px 12px 8px!important;max-height:150px;overflow:auto}
.why-pl li{margin:0;font:500 13px/1.6 var(--wm);font-variant-ligatures:none;white-space:pre-wrap;overflow-wrap:anywhere;color:var(--wi2);padding:1px 6px;border-radius:6px}
.why-pl li.now{color:var(--wi);font-weight:700;background:var(--wh);animation:why-write .45s ease-out}
.why-pl li.why-e{font:italic 500 13px/1.6 var(--wf)}
.cvz>.why{margin-left:14px;margin-right:14px}
.cvz>.why-ask{margin-top:4px}
.cvz>.why-pad{margin-top:12px;margin-bottom:12px}
.cvz>.why-take{margin-top:0;margin-bottom:12px}
.viz .why-pad{margin:10px 0}
@keyframes why-write{from{clip-path:inset(0 100% 0 0)}to{clip-path:inset(0)}}
@keyframes why-rise{from{transform:translateY(6px);opacity:0}to{transform:none;opacity:1}}
@media (prefers-reduced-motion:reduce){.why-pl li.now,.why-take{animation:none}}
@media print{.why-pl{max-height:none}}`;
  const st = document.createElement('style'); st.id = 'why-css'; st.textContent = css; document.head.append(st);
  if (pm[1] && here) {
    const d = document.createElement('script');
    d.src = new URL('why/' + pm[1] + '.js', here).href;
    d.onload = () => { if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start(); };
    d.onerror = () => d.remove();                                       /* a subject without words has no panels */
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
