/* ===== Clear-why panels for step by step traces (the same five panels as the DSA playkit, assets/playkit.js).
   CW.trace(name, spec) is MLZ.trace (assets/mlwidgets.js) with five optional panels around the picture:

     spec.ask    'a real-life question'            a card above the step text, shown before the first step too
     spec.rule   'THE RULE IN A FEW WORDS'         a strip under the card (a frame may set rule to change it)
     spec.code   { python: '...', typescript: '...', yaml: '...', ... }
                 each line may start with '@key ' to give it a name. A frame lights the lines it names in line.
                 The reader picks the language. The choice is kept in localStorage 'pk-lang', shared with DSA pages.
     spec.take   'the one sentence to remember'    a dark bar on the last step (string, or fn(frames) -> string)
     frame.calc  'working line' or ['line', ...]   written on the notepad. The notepad shows every line from
                 the first frame up to this one, and the newest lines are lit.
     frame.calcSay  words the voice reads for the calc lines (otherwise the symbols are read as words)
     frame.line  a line key or a list of keys      the code lines that run in this step
     frame.rule, frame.take                         change the rule strip, or show a takeaway early

   Everything else (title, sub, W, H, params, tips, frames, paint, speed) is exactly as in MLZ.trace, so the canvas,
   Play, Step, Back, Reset and the reader's own input all work the same. assets/voiceteach.js reads the step line,
   and the notepad words and takeaway travel with it in a visually hidden span. The layout follows the widget's own
   width (container query in assets/clearwhy.css): wide widgets put the notepad and code beside the step text,
   narrow ones stack them and show only the running code line until All lines is pressed. ===== */
const CW = (() => {
  const { D, def, esc } = CVZ;
  const MAXF = 240;
  const NAMES = { python: 'Python', typescript: 'TypeScript', javascript: 'JavaScript', java: 'Java', go: 'Go', sql: 'SQL',
    yaml: 'YAML', dockerfile: 'Dockerfile', hcl: 'Terraform', bash: 'Shell', json: 'JSON', text: 'Text' };
  const arr = v => v === undefined || v === null || v === '' ? [] : Array.isArray(v) ? v : [v];
  const strip = s => String(s).replace(/<[^>]+>/g, '');
  const sayCalc = t => strip(t).replace(/\s[−-]\s/g, ' minus ').replace(/\+/g, ' plus ').replace(/×|\s\*\s/g, ' times ')
    .replace(/≤|<=/g, ' is at most ').replace(/≥|>=/g, ' is at least ').replace(/\s<\s/g, ' is less than ').replace(/\s>\s/g, ' is more than ')
    .replace(/→|->/g, ', so ').replace(/\s=\s/g, ' is ').replace(/✓/g, ' yes').replace(/✗/g, ' no').replace(/\s+/g, ' ').trim();
  const codeLines = src => String(src).replace(/^\n+|\s+$/g, '').split('\n')
    .map(t => { const m = /^@([\w-]+) ?(.*)$/.exec(t); return m ? { k: m[1], t: m[2] } : { k: '', t }; });
  function getLang(code) {
    let l = '';
    try { l = localStorage.getItem('pk-lang') || ''; } catch (e) { /* private mode */ }
    return code[l] ? l : Object.keys(code)[0];
  }

  const talk = (face, who, body) => `<div class="cw-talk"><div class="cw-face" aria-hidden="true">${face}</div><div class="cw-bub"><b class="cw-who">${who}</b>${body}</div></div>`;

  function panels(spec, z, fr, k) {
    const f = k >= 0 ? fr[k] : null;
    const ask = spec.ask ? `<div class="cw-ask"><span class="cw-q" aria-hidden="true">?</span><p>${spec.ask}</p></div>` : '';
    let rule = spec.rule || '';
    for (let j = 0; j <= k; j++) if (fr[j] && fr[j].rule !== undefined) rule = fr[j].rule;
    const last = f && k === fr.length - 1 && fr.length > 1;
    const take = f ? (f.take || (last ? (typeof spec.take === 'function' ? spec.take(fr) : spec.take) : '')) : '';
    const ruleH = rule ? `<div class="cw-rule"><b>Rule</b><span>${rule}</span></div>` : '';
    const takeH = take ? `<div class="cw-take"><b>Remember</b><span>${take}</span></div>` : '';
    let pad = '';
    if (fr.some(x => arr(x.calc).length)) {
      const rows = [];
      if (f) fr.slice(0, k + 1).forEach((x, j) => arr(x.calc).forEach(t => rows.push([t, j === k])));
      pad = `<div class="cw-pad"><div class="cw-ph">Notepad</div><ol class="cw-pl">${rows.length ? rows.map(([t, now]) => `<li${now ? ' class="now"' : ''}>${t}</li>`).join('') : '<li class="cw-pe">The working shows up here, one line per step.</li>'}</ol></div>`;
    }
    let code = '';
    if (spec.code) {
      const lang = getLang(spec.code);
      const on = new Set(f ? arr(f.line) : []);
      const lines = codeLines(spec.code[lang]);
      const open = z.state.cwOpen ? ' open' : '';
      code = `<div class="cw-code${open}"><div class="cw-ch"><b>Code</b><span class="cw-langs" role="group" aria-label="Code language">${Object.keys(spec.code).map(l => `<button type="button" data-cwlang="${l}" aria-pressed="${l === lang}">${NAMES[l] || l}</button>`).join('')}</span><button type="button" class="cw-more" aria-expanded="${!!open}">${open ? 'Running line' : 'All lines'}</button></div>`
        + `<ol class="cw-src">${lines.map((x, i) => `<li class="cw-ln${x.k && on.has(x.k) ? ' on' : ''}" data-n="${i + 1}"><code>${esc(x.t) || ' '}</code></li>`).join('')}</ol></div>`;
    }
    const side = pad || code ? `<div class="cw-side">${code}${pad}</div>` : '';
    let spoken = '';
    if (f) {
      const calcs = arr(f.calc);
      spoken = [f.calcSay || calcs.map(sayCalc).join('. '), take ? 'Remember: ' + strip(take) : ''].filter(Boolean).join(' ');
    }
    return { ask, ruleH, takeH, side, spoken };
  }

  /* Page chrome in the DSA playkit layout: one grid with the question on top, the reader's inputs as a form row,
     the rule strip, the picture beside the code and notepad, Pip's speech bubble, the takeaway, then a media bar
     (first, back, Play, step, last, scrubber). The CVZ nodes are only moved, so every handler keeps working.
     Reset rebuilds the widget's HTML, so this runs on every draw and redoes the wrap when it is missing. */
  function chrome(z, n) {
    const el = z.el;
    el.classList.add('cw-host');
    if (!el.querySelector(':scope > .cw-grid')) {
      const g = document.createElement('div');
      g.className = 'cw-grid';
      while (el.firstChild) g.appendChild(el.firstChild);
      el.appendChild(g);
      const head = g.querySelector('.z-head');
      if (head && !head.querySelector('.cw-badge')) head.insertAdjacentHTML('afterbegin', '<span class="cw-badge">🎬 Try it</span>');
    }
    const ctl = el.querySelector('.z-ctl');
    if (ctl && ctl.querySelector('.play') && !ctl.querySelector('.cw-first')) {
      const stop = () => { const p = ctl.querySelector('.play'); if (p && p.textContent === 'Pause') p.click(); };
      const jump = s => { const live = el.__cwz || z; stop(); live.step = Math.max(0, Math.min(live.state.n || 0, s)); live.redraw(true); };
      const first = document.createElement('button'); first.type = 'button'; first.className = 'cw-first'; first.title = 'Go to the start'; first.setAttribute('aria-label', 'Go to the start');
      const lastB = document.createElement('button'); lastB.type = 'button'; lastB.className = 'cw-last'; lastB.title = 'Go to the last step'; lastB.setAttribute('aria-label', 'Go to the last step');
      const scrub = document.createElement('input'); scrub.type = 'range'; scrub.className = 'cw-scrub'; scrub.min = '0'; scrub.step = '1'; scrub.setAttribute('aria-label', 'Choose a step');
      first.onclick = () => jump(0);
      lastB.onclick = () => jump(1e9);
      scrub.oninput = () => jump(Number(scrub.value));
      ctl.prepend(first, lastB, scrub);
      ctl.querySelector('.bk').title = 'Back one step'; ctl.querySelector('.bk').setAttribute('aria-label', 'Back one step');
      ctl.querySelector('.stp').title = 'Next step'; ctl.querySelector('.stp').setAttribute('aria-label', 'Next step');
    }
    const sc = el.querySelector('.cw-scrub');
    if (sc) { sc.max = String(n); sc.value = String(z.step); sc.style.setProperty('--cw-fill', (n ? z.step / n * 100 : 0) + '%'); }
    z.state.n = n;
  }

  function trace(name, spec) {
    def(name, {
      title: spec.title, sub: spec.sub, W: spec.W || 600, H: spec.H || 340, params: spec.params || [], tips: spec.tips || [],
      startAtZero: true, change: spec.change,
      init(z) {
        if (spec.init) spec.init(z);
        if (z.el.dataset.cwOn) return;
        z.el.dataset.cwOn = '1';
        z.el.addEventListener('click', e => {
          const b = e.target.closest('[data-cwlang], .cw-more');
          if (!b || !z.el.contains(b)) return;
          const live = z.el.__cwz || z;
          if (b.dataset.cwlang) { try { localStorage.setItem('pk-lang', b.dataset.cwlang); } catch (x) { /* private mode */ } }
          else live.state.cwOpen = !live.state.cwOpen;
          live.redraw(true);
        });
      },
      speed: () => spec.speed || 1400,
      steps(z) {
        z.el.__cwz = z;
        try { z.state.fr = spec.frames(z.p, z); z.state.err = ''; } catch (e) { z.state.fr = []; z.state.err = e.message; }
        if (z.state.fr.length > MAXF) z.state.fr = z.state.fr.slice(0, MAXF).concat([{ ...z.state.fr[MAXF - 1], say: `The trace is long, so it stops here after ${MAXF} steps. Try a smaller input.`, cut: true }]);
        return z.state.fr.length;
      },
      draw(z) {
        const fr = z.state.fr || [];
        chrome(z, fr.length);
        if (z.state.err) {
          D.text(z.g, 'Please check the input.', z.W / 2, z.H / 2, { a: 'center', s: 14, c: z.col.red });
          return `<div class="cw">${spec.ask ? panels(spec, z, [], -1).ask : ''}<p class="cai-now"><b class="k">Input problem.</b> ${esc(z.state.err)}</p></div>`;
        }
        const k = z.step - 1;
        const P = panels(spec, z, fr, k);
        let now;
        if (!z.step) {
          D.text(z.g, 'Press Step to begin. The picture builds up one step at a time.', z.W / 2, z.H / 2, { a: 'center', s: 14, c: z.col.ink2 });
          now = talk('🙂', 'Pip', '<p class="cai-now cai-start">Nothing is shown yet. Press <b>Play</b> to watch every step, or the next arrow to go one step at a time. Each step adds one new piece and I explain it here.</p>');
        } else {
          const f = fr[k];
          spec.paint(z, f, fr, k);
          const end = z.step === fr.length && fr.length > 1;
          now = talk(end ? '🥳' : z.step === 1 ? '🙂' : '🤔', end ? 'Pip · All done!' : 'Pip',
            `<div class="cai-now"><b class="k">Step ${z.step} of ${fr.length}.</b> ${f.say}${P.spoken ? `<span class="cw-sr"> ${esc(P.spoken)}</span>` : ''}</div>`) + (f.extra || '');
        }
        const log = z.step > 1 ? `<details class="cai-log"><summary>Earlier steps (${z.step - 1})</summary><ol>${fr.slice(0, k).map(x => `<li>${x.say}</li>`).join('')}</ol></details>` : '';
        return `<div class="cw">${P.ask}${P.ruleH}<div class="cw-main${P.side ? ' has-side' : ''}"><div class="cw-now">${now}</div>${P.side}</div>${P.takeH}${log}</div>`;
      }
    });
  }
  return { trace, sayCalc, codeLines };
})();
