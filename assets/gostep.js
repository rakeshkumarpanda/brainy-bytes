/* ===== Go Programming: the line by line viewer under every Go program (tools/go-build/gokit.py gorun).
   When the page was built, each program ran once with the Go runner of the Code Playground (tools/go-runner),
   which recorded every line: the line about to run, the call stack, the variables of the current function and how
   much had been printed. That recording sits in <pre class="go-tr" hidden> as JSON {t: steps, o: output, s: input}.
   This script adds Step line by line, Back, Play and Reset buttons, marks the current line in the listing, and shows
   the variables (changed ones are highlighted), the call stack and the output printed so far. ===== */
(() => {
  const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  function mount(box) {
    const raw = box.querySelector('pre.go-tr');
    const src = box.querySelector('pre.go-src');
    if (!raw || !src || box.dataset.gs) return;
    box.dataset.gs = '1';
    let rec;
    try { rec = JSON.parse(raw.textContent); } catch (e) { return; }
    const steps = rec.t || [];
    if (!steps.length) return;
    const lines = [...src.querySelectorAll('.ln')];
    const bar = document.createElement('div');
    bar.className = 'gs-bar vz-ctl';
    bar.innerHTML = '<button type="button" class="main gs-go">Step line by line</button>' +
      '<button type="button" class="gs-back" hidden>Back</button><button type="button" class="gs-play" hidden>Play</button>' +
      '<button type="button" class="gs-reset rs" hidden>Reset</button><span class="gs-pos"></span>';
    const view = document.createElement('div');
    view.className = 'gs-view';
    view.hidden = true;
    view.innerHTML = '<div class="gs-say vz-msg" aria-live="polite"></div><div class="gs-box"><b>Variables in this function</b><div class="gs-vars"></div></div>' +
      '<div class="gs-box"><b>Call stack (top is running now)</b><div class="gs-stack"></div><b style="margin-top:8px">Printed so far</b><pre class="gs-out"></pre></div>';
    raw.insertAdjacentElement('afterend', view);
    raw.insertAdjacentElement('afterend', bar);
    const $ = s => bar.querySelector(s) || view.querySelector(s);
    let i = -1, timer = 0;
    function show() {
      lines.forEach(l => l.classList.remove('cur'));
      const pos = $('.gs-pos');
      if (i < 0) { view.hidden = true; pos.textContent = ''; $('.gs-go').textContent = 'Step line by line'; return; }
      view.hidden = false;
      const s = steps[i], prev = i > 0 ? steps[i - 1] : null;
      const ln = lines[s.line - 1];
      if (ln) { ln.classList.add('cur'); const top = ln.offsetTop - src.clientHeight / 2; if (src.scrollHeight > src.clientHeight) src.scrollTop = Math.max(0, top); }
      const top = s.stack[0] || { fn: 'main', vars: [] };
      const old = prev && prev.stack[0] && prev.stack[0].fn === top.fn && prev.stack.length === s.stack.length ? new Map(prev.stack[0].vars.map(v => [v[0], v[1]])) : null;
      const rows = top.vars.map(v => {
        const cls = old && !old.has(v[0]) ? 'new' : old && old.get(v[0]) !== v[1] ? 'chg' : '';
        return `<tr class="${cls}"><td>${esc(v[0])}</td><td>${esc(v[1])}</td></tr>`;
      }).join('');
      $('.gs-vars').innerHTML = rows ? `<table>${rows}</table>` : '<small>No variables yet.</small>';
      $('.gs-stack').innerHTML = s.stack.map((f, k) => `${k ? '' : '▶ '}${esc(f.fn)}()  line ${f.line}`).join('<br>');
      const out = (rec.o || '').slice(0, s.out);
      $('.gs-out').textContent = out || '(nothing yet)';
      const code = ln ? ln.textContent.trim() : '';
      const changed = old ? top.vars.filter(v => old.has(v[0]) && old.get(v[0]) !== v[1]).map(v => `${v[0]} is now ${v[1]}`) : [];
      const made = old ? top.vars.filter(v => !old.has(v[0])).map(v => `${v[0]} = ${v[1]}`) : [];
      let say = s.ev === 'end' ? 'The program has finished. ' : s.ev === 'error' ? `The program stops here with an error: ${esc(s.msg || '')}. ` : `Line ${s.line} runs next: <code>${esc(code)}</code>. `;
      if (prev && prev.stack.length < s.stack.length) say += `Go has jumped into the function ${esc(top.fn)}. `;
      if (prev && prev.stack.length > s.stack.length) say += `The function returned, and Go is back in ${esc(top.fn)}. `;
      if (made.length) say += `New: ${esc(made.join(', '))}. `;
      if (changed.length) say += `Changed: ${esc(changed.join(', '))}. `;
      if (prev && s.out > prev.out) say += `It printed: ${esc((rec.o || '').slice(prev.out, s.out).trim().slice(0, 120))}. `;
      $('.gs-say').innerHTML = say;
      pos.textContent = `Step ${i + 1} of ${steps.length}`;
      $('.gs-go').textContent = i + 1 < steps.length ? 'Step' : 'Done';
      $('.gs-go').disabled = i + 1 >= steps.length;
      $('.gs-back').disabled = i <= 0;
    }
    function stop() { clearInterval(timer); timer = 0; $('.gs-play').textContent = 'Play'; }
    function step(auto) {
      if (i + 1 >= steps.length) { stop(); return false; }
      if (auto && window.__vtHold && window.__vtHold(box)) return true;
      i++; show(); return true;
    }
    $('.gs-go').onclick = () => { ['.gs-back', '.gs-play', '.gs-reset'].forEach(s => { $(s).hidden = false; }); stop(); step(); };
    $('.gs-back').onclick = () => { stop(); if (i > 0) { i--; show(); } };
    $('.gs-play').onclick = () => {
      if (timer) { stop(); return; }
      ['.gs-back', '.gs-play', '.gs-reset'].forEach(s => { $(s).hidden = false; });
      if (i + 1 >= steps.length) i = -1;
      $('.gs-play').textContent = 'Pause';
      step();
      timer = setInterval(() => { if (!step(true)) stop(); }, 900);
    };
    $('.gs-reset').onclick = () => { stop(); i = -1; ['.gs-back', '.gs-play', '.gs-reset'].forEach(s => { $(s).hidden = true; }); $('.gs-go').disabled = false; show(); };
    show();
  }
  function scan() { document.querySelectorAll('.go-run').forEach(mount); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', scan); else scan();
  new MutationObserver(() => scan()).observe(document.documentElement, { childList: true, subtree: true });
})();
