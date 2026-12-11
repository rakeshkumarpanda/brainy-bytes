/* ===== Edge AI and Small Models animations and live demos.
   Every animation is a step by step trace built on MLZ.trace (assets/mlwidgets.js). It starts empty. Each press of
   Step adds one piece of the picture and explains it in plain words under the picture, and assets/voiceteach.js
   reads that line aloud when the voice is on. Reset puts every setting back. CYP (assets/cywidgets4.js) gives tints,
   banners and faces, EAZ below has the same stage boxes and panels as ASZ in assets/aswidgets.js.
   The live demos at the end (.ea-live[data-live]) load ONNX Runtime Web from a CDN and run a real tiny ONNX model,
   made by tools/edgeai-build/models.py, on the reader's own device. ===== */
const EAZ = (() => {
  const { D } = MLZ;
  /* a row of stage boxes. st[i] is '', 'cur', 'hit' (problem here), 'ok' (defended here) or 'off'. Returns the x centres */
  function stages(z, names, y, st = [], o = {}) {
    const c = z.col, n = names.length, gap = o.gap || 12, x0 = o.x0 || 16, w = ((o.w || z.W - 32) - gap * (n - 1)) / n, h = o.h || 58;
    const xs = [];
    names.forEach((nm, i) => {
      const x = x0 + i * (w + gap), s = st[i] || '';
      const fill = s === 'hit' ? CYP.tint(z, 'red', 0.3) : s === 'ok' ? CYP.tint(z, 'green', 0.3) : s === 'cur' ? CYP.tint(z, 'blue', 0.22) : s === 'warn' ? CYP.tint(z, 'orange', 0.3) : c.surf;
      MLZ.rr(z.g, x, y, w, h, 10, { fill, stroke: s && s !== 'off' ? c.cv : c.line, w: s && s !== 'off' ? 2.2 : 1.3, dash: s === 'off' ? [5, 4] : undefined });
      const lines = String(nm).split('\n');
      lines.forEach((ln, k) => D.text(z.g, ln, x + w / 2, y + h / 2 + 5 + (k - (lines.length - 1) / 2) * 16, { a: 'center', s: MLZ.fit(z.g, ln, w - 10, 12.5, { b: true }), b: true, c: s === 'off' ? c.ink2 : c.ink }));
      if (i < n - 1 && !o.noArrow) D.arrow(z.g, x + w + 1, y + h / 2, x + w + gap - 1, y + h / 2, c.line, 1.4);
      xs.push(x + w / 2);
    });
    return xs;
  }
  /* a soft panel with wrapped text */
  function panel(z, x, y, w, h, title, text, col) {
    const c = z.col;
    MLZ.rr(z.g, x, y, w, h, 10, { fill: col ? CYP.tint(z, col, 0.16) : c.surf, stroke: c.line, w: 1.2 });
    let yy = y + 20;
    if (title) { D.text(z.g, title, x + 10, yy, { s: 12.5, b: true, c: c.ink }); yy += 18; }
    if (text) MLZ.wrap(z.g, text, x + 10, yy, w - 20, { s: 12, c: c.ink2 });
  }
  /* a labelled horizontal meter: value v of max, with a limit line */
  function meter(z, x, y, w, label, v, max, o = {}) {
    const c = z.col, h = o.h || 18, frac = Math.max(0, Math.min(1, v / max));
    D.text(z.g, label, x, y - 5, { s: 12, b: true, c: c.ink });
    MLZ.rr(z.g, x, y, w, h, 6, { fill: c.surf, stroke: c.line, w: 1.1 });
    if (frac > 0) MLZ.rr(z.g, x, y, Math.max(6, w * frac), h, 6, { fill: o.col || (o.bad ? CYP.tint(z, 'red', 0.7) : CYP.tint(z, 'green', 0.7)) });
    if (o.limit !== undefined) { const lx = x + w * Math.min(1, o.limit / max); D.line(z.g, lx, y - 4, lx, y + h + 4, c.red || '#dc2626', 2, [4, 3]); }
    if (o.txt) D.text(z.g, o.txt, x + w, y - 5, { a: 'right', s: 12, c: c.ink2 });
  }
  /* a row of small cells holding numbers, for weights before and after quantisation */
  function cells(z, vals, x, y, cw, ch, o = {}) {
    vals.forEach((v, i) => MLZ.box(z, x + i * cw, y, cw - 4, ch, o.fmt ? o.fmt(v, i) : String(v),
      { fill: o.hl && o.hl(i) ? CYP.tint(z, o.hlc || 'blue', 0.28) : z.col.surf, s: o.s || 12, mono: true, r: 5 }));
  }
  const fmtB = b => b >= 1e9 ? (b / 1e9).toFixed(b >= 1e10 ? 0 : 1) + ' GB' : b >= 1e6 ? (b / 1e6).toFixed(b >= 1e7 ? 0 : 1) + ' MB' : b >= 1e3 ? (b / 1e3).toFixed(1) + ' KB' : Math.round(b) + ' B';
  return { meter, cells, fmtB, stages, panel };
})();

/* ===== the live demos: a real ONNX model running in this page ===== */
(() => {
  const ORT_VER = '1.31.1';
  const CDN = `https://cdn.jsdelivr.net/npm/onnxruntime-web@${ORT_VER}/dist/`;
  let ortP = null;
  function loadOrt() {
    if (window.ort) return Promise.resolve(window.ort);
    if (ortP) return ortP;
    ortP = new Promise((ok, bad) => {
      const s = document.createElement('script');
      s.src = CDN + 'ort.min.js';
      s.onload = () => { const o = window.ort; o.env.wasm.wasmPaths = CDN; o.env.wasm.numThreads = 1; ok(o); };
      s.onerror = () => { ortP = null; bad(new Error('Could not download ONNX Runtime Web. Check the internet connection and try again.')); };
      document.head.appendChild(s);
    });
    return ortP;
  }
  const base = () => new URL('./models/', location.href).href;
  const kb = b => (b / 1024).toFixed(1) + ' KB';

  function mountDigits(el, mode) {
    const box = el.querySelector('.ea-live-b');
    const both = mode === 'compare';
    box.innerHTML = `
      <div class="ea-live-row"><button type="button" data-a="load">Load the model</button>
        <span class="ea-live-st">Not loaded yet.</span></div>
      <div class="ea-live-row"><canvas width="160" height="160" aria-label="Draw a digit here"></canvas>
        <div style="flex:1;min-width:200px">
          <div class="ea-live-row"><label>Try a test image</label><select data-a="sample"><option value="">Pick one</option></select></div>
          <div class="ea-live-row"><button type="button" class="alt" data-a="clear">Clear</button>
            <button type="button" data-a="run" disabled>Run the model</button></div>
          ${both ? '' : '<div class="ea-live-row"><label>Model</label><select data-a="which"><option value="fp32">FP32 (32 bit floats)</option><option value="int8">INT8 (8 bit weights)</option></select></div>'}
          <div class="ea-live-row"><label>Repeat runs</label><input type="number" data-a="reps" value="50" min="1" max="500" style="width:80px"></div>
        </div></div>
      <div class="ea-live-bars"></div><div class="ea-live-out">Draw a digit from 0 to 9 with your mouse or finger, or pick a test image.</div>`;
    const cv = box.querySelector('canvas'), g = cv.getContext('2d');
    const st = box.querySelector('.ea-live-st'), out = box.querySelector('.ea-live-out'), bars = box.querySelector('.ea-live-bars');
    const runB = box.querySelector('[data-a=run]'), sel = box.querySelector('[data-a=sample]');
    let sess = {}, info = null, drawn = false;
    function clear() { g.fillStyle = '#fff'; g.fillRect(0, 0, 160, 160); drawn = false; bars.innerHTML = ''; }
    clear();
    let down = false;
    const pos = e => { const r = cv.getBoundingClientRect(), t = e.touches ? e.touches[0] : e; return [(t.clientX - r.left) * 160 / r.width, (t.clientY - r.top) * 160 / r.height]; };
    const dot = e => { const [x, y] = pos(e); g.fillStyle = '#000'; g.beginPath(); g.arc(x, y, 9, 0, 7); g.fill(); drawn = true; };
    cv.addEventListener('pointerdown', e => { down = true; sel.value = ''; dot(e); });
    cv.addEventListener('pointermove', e => { if (down) dot(e); });
    addEventListener('pointerup', () => { down = false; });
    /* turn the 160 by 160 drawing into the 8 by 8 grid of 0 to 1 values the model was trained on */
    function pixels() {
      const d = g.getImageData(0, 0, 160, 160).data, p = new Float32Array(64);
      for (let r = 0; r < 8; r++) for (let c = 0; c < 8; c++) {
        let s = 0;
        for (let y = r * 20; y < r * 20 + 20; y++) for (let x = c * 20; x < c * 20 + 20; x++) s += 255 - d[(y * 160 + x) * 4];
        p[r * 8 + c] = Math.min(1, s / (400 * 255) * 1.6);
      }
      return p;
    }
    function paint(p) {
      for (let r = 0; r < 8; r++) for (let c = 0; c < 8; c++) { const v = 255 - Math.round(p[r * 8 + c] * 255); g.fillStyle = `rgb(${v},${v},${v})`; g.fillRect(c * 20, r * 20, 20, 20); }
      drawn = true;
    }
    async function run() {
      const p = pixels(), reps = Math.max(1, Math.min(500, +box.querySelector('[data-a=reps]').value || 1));
      const names = both ? ['fp32', 'int8'] : [box.querySelector('[data-a=which]').value];
      let txt = '', shown = null;
      for (const nm of names) {
        const s = sess[nm], feeds = { pixels: new window.ort.Tensor('float32', p, [1, 64]) };
        await s.run(feeds);   // a warm up run, never timed
        /* browsers round performance.now() to about 0.1 ms, so time the whole loop and divide */
        let probs;
        const t0 = performance.now();
        for (let i = 0; i < reps; i++) probs = (await s.run(feeds)).probs.data;
        const avg = (performance.now() - t0) / reps;
        const best = probs.indexOf(Math.max(...probs));
        txt += `${nm.toUpperCase()} model (${kb(info[nm + '_bytes'])}): says ${best} with ${(probs[best] * 100).toFixed(1)}% confidence. Average time ${avg.toFixed(3)} ms over ${reps} runs. Test accuracy ${(info[nm + '_acc'] * 100).toFixed(1)}% on ${info.test_n} images.\n`;
        if (!shown) shown = probs;
      }
      bars.innerHTML = Array.from(shown).map((v, i) => `<span>${i}</span><i style="width:${Math.max(1, v * 100)}%"></i><span>${(v * 100).toFixed(1)}%</span>`).join('');
      out.textContent = txt + (drawn ? '' : 'The canvas is empty, so the answer is a guess.');
    }
    box.querySelector('[data-a=clear]').onclick = clear;
    sel.onchange = () => { if (info && sel.value !== '') { paint(info.samples[+sel.value].pixels); if (runB.disabled === false) run(); } };
    runB.onclick = () => run().catch(e => { out.textContent = 'Error: ' + e.message; });
    box.querySelector('[data-a=load]').onclick = async ev => {
      ev.target.disabled = true; st.textContent = 'Downloading ONNX Runtime Web and the model...';
      try {
        const ort = await loadOrt();
        info = await (await fetch(base() + 'digits.json')).json();
        for (const nm of ['fp32', 'int8']) sess[nm] = await ort.InferenceSession.create(base() + `digits-${nm}.onnx`, { executionProviders: ['wasm'] });
        info.samples.forEach((s, i) => sel.insertAdjacentHTML('beforeend', `<option value="${i}">A test image of a ${s.label}</option>`));
        st.textContent = `Loaded ONNX Runtime Web ${ORT_VER} with the WebAssembly backend. Both models are ready on this device.`;
        runB.disabled = false;
      } catch (e) { st.textContent = e.message; ev.target.disabled = false; }
    };
  }
  function mount() {
    document.querySelectorAll('.ea-live[data-live]').forEach(el => {
      if (el.dataset.m) return;
      el.dataset.m = '1';
      const n = el.dataset.live;
      if (n === 'digits' || n === 'compare') mountDigits(el, n);
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mount); else mount();
})();

/* =====================================================================================================
   Foundations 1.1  Cloud or edge? Follow one request both ways and add up the time
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { stages } = EAZ;
  const TASK = {
    door: { t: 'Doorbell: is that a person?', kb: 120, dev: 35, srv: 10 },
    voice: { t: 'Voice typing: 2 seconds of speech', kb: 64, dev: 60, srv: 25 },
    photo: { t: 'Photo search: one 12 MP photo', kb: 2400, dev: 80, srv: 15 },
    brake: { t: 'Car: obstacle ahead?', kb: 200, dev: 8, srv: 5 }
  };
  const NET = { wifi: ['Home wifi', 50, 20], g5: ['5G', 60, 30], g4: ['4G', 10, 50], weak: ['Weak signal', 1, 150], off: ['No network', 0, 0] };
  trace('eaedge', {
    title: 'Cloud or edge? One request, both ways',
    sub: 'Pick a task and a network. The trace sends the data to the cloud and back, then runs the same model on the device, and adds up the milliseconds.',
    W: 660, H: 330,
    params: [
      { k: 'task', label: 'Task', type: 'select', v: 'door', opts: Object.entries(TASK).map(([k, v]) => [k, v.t]) },
      { k: 'net', label: 'Network', type: 'select', v: 'g4', opts: Object.entries(NET).map(([k, v]) => [k, v[0]]) },
      { k: 'dev', label: 'Device time in ms (0 uses the task default)', type: 'range', v: 0, min: 0, max: 400, step: 5 }
    ],
    tips: [
      { t: 'Play the doorbell on 4G.', play: true },
      { t: 'A big photo on a weak signal: the upload takes seconds.', set: { task: 'photo', net: 'weak' }, play: true },
      { t: 'No network at all: only the edge can answer.', set: { net: 'off' }, play: true }
    ],
    frames(p) {
      const T = TASK[p.task], N = NET[p.net], dev = p.dev || T.dev;
      const up = N[1] ? T.kb * 8 / (N[1] * 1000) * 1000 : Infinity;
      const cloud = N[1] ? N[2] + up + T.srv : Infinity;
      const f = [{ k: 0, say: `${T.t}. The data to send is about ${T.kb} KB.` }];
      if (!N[1]) f.push({ k: 1, up, cloud, dev, say: 'There is no network, so the cloud path cannot even start. A cloud only design simply fails here.' });
      else {
        f.push({ k: 1, up, cloud, dev, say: `Upload: ${T.kb} KB is ${T.kb * 8} kilobits. At ${N[1]} Mbps that takes ${up.toFixed(1)} ms.` });
        f.push({ k: 2, up, cloud, dev, say: `Network round trip on ${N[0]}: about ${N[2]} ms there and back. The server model takes ${T.srv} ms.` });
        f.push({ k: 3, up, cloud, dev, say: `Cloud total: ${N[2]} + ${up.toFixed(1)} + ${T.srv} = ${cloud.toFixed(1)} ms.` });
      }
      f.push({ k: 4, up, cloud, dev, say: `On the device the same task takes ${dev} ms and nothing leaves the device.` });
      const win = dev < cloud ? 'edge' : 'cloud';
      f.push({ k: 5, up, cloud, dev, end: true, win, say: win === 'edge' ? `The edge answers first${isFinite(cloud) ? `, ${(cloud - dev).toFixed(1)} ms sooner` : ''}, works offline and keeps the data private.` : `Here the cloud is ${(dev - cloud).toFixed(1)} ms faster, because the device is slow for this model. A smaller model or the device NPU would change that.` });
      return f;
    },
    paint(z, f) {
      const T = TASK[z.p.task], N = NET[z.p.net], c = z.col;
      MLZ.box(z, 16, 10, z.W - 32, 30, T.t + ' on ' + N[0], { fill: CYP.tint(z, 'blue', 0.14), s: 13, b: true });
      D.text(z.g, 'Cloud path', 16, 66, { s: 12.5, b: true, c: c.ink });
      stages(z, ['Device', 'Upload', 'Network', 'Server', 'Answer'], 74, [f.k >= 0 ? 'cur' : '', f.k >= 1 ? (N[1] ? 'cur' : 'hit') : '', f.k >= 2 ? 'cur' : '', f.k >= 2 ? 'cur' : '', f.k >= 3 ? 'ok' : ''], { h: 44 });
      D.text(z.g, 'Edge path', 16, 150, { s: 12.5, b: true, c: c.ink });
      stages(z, ['Device', 'Model on the device', 'Answer'], 158, [f.k >= 4 ? 'cur' : '', f.k >= 4 ? 'cur' : '', f.k >= 4 ? 'ok' : ''], { h: 44 });
      const mx = Math.max(isFinite(f.cloud) ? f.cloud : 0, f.dev || 0, 1) * 1.1;
      if (f.k >= 3 && isFinite(f.cloud)) EAZ.meter(z, 16, 236, z.W - 32, 'Cloud time', f.cloud, mx, { txt: f.cloud.toFixed(1) + ' ms', bad: f.win === 'edge' });
      if (f.k >= 1 && !isFinite(f.cloud)) MLZ.box(z, 16, 222, z.W - 32, 30, 'Cloud: no answer without a network', { fill: CYP.tint(z, 'red', 0.25), s: 12.5, b: true });
      if (f.k >= 4) EAZ.meter(z, 16, 284, z.W - 32, 'Edge time', f.dev, mx, { txt: f.dev + ' ms', bad: f.win === 'cloud' });
    }
  });
})();

/* =====================================================================================================
   Foundations 1.2  Which chip, and is it compute bound or memory bound? A roofline walk for one workload
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { fmtB } = EAZ;
  const WORK = {
    conv: { t: 'One 3x3 convolution layer (int8)', ops: 2 * 56 * 56 * 64 * 64 * 9, bytes: 56 * 56 * 64 * 2 + 64 * 64 * 9 },
    mnet: { t: 'A whole MobileNet V2 image (int8)', ops: 0.6e9, bytes: 3.5e6 + 6e6 },
    tok: { t: 'One token of a 1B LLM at 4 bits', ops: 2e9, bytes: 0.5e9 },
    kws: { t: 'A keyword spotter on 1 s of audio (int8)', ops: 6e6, bytes: 0.08e6 }
  };
  const CHIP = {
    cpu: ['Phone CPU', 0.5, 40, 3.0], gpu: ['Phone GPU', 2.0, 60, 2.5], npu: ['Phone NPU', 35, 60, 1.0], mcu: ['Microcontroller', 0.0003, 0.4, 0.03]
  };
  trace('eachips', {
    title: 'Compute or memory? Time one workload on one chip',
    sub: 'Pick a workload and a chip. The trace works out the compute time and the memory time, shows which one limits the speed (the roofline), then the energy.',
    W: 660, H: 340,
    params: [
      { k: 'w', label: 'Workload', type: 'select', v: 'conv', opts: Object.entries(WORK).map(([k, v]) => [k, v.t]) },
      { k: 'c', label: 'Chip', type: 'select', v: 'npu', opts: Object.entries(CHIP).map(([k, v]) => [k, `${v[0]} (${v[1]} TOPS, ${v[2]} GB/s)`]) },
      { k: 'u', label: 'Share of peak compute you really get (percent)', type: 'range', v: 40, min: 5, max: 100, step: 5 }
    ],
    tips: [
      { t: 'A convolution on the NPU: lots of maths per byte.', play: true },
      { t: 'One LLM token: very few operations per byte, so memory decides.', set: { w: 'tok' }, play: true },
      { t: 'The same token on the CPU.', set: { w: 'tok', c: 'cpu' }, play: true }
    ],
    frames(p) {
      const W = WORK[p.w], C = CHIP[p.c];
      const tc = W.ops / (C[1] * 1e12 * p.u / 100) * 1000, tm = W.bytes / (C[2] * 1e9) * 1000, t = Math.max(tc, tm);
      const I = W.ops / W.bytes, e = C[3] * t;
      const f = (k, say, x = {}) => ({ k, tc, tm, t, I, e, say, ...x });
      return [
        f(0, `${W.t}: about ${(W.ops / 1e9).toFixed(3)} billion operations and ${fmtB(W.bytes)} of data to move.`),
        f(1, `Arithmetic intensity = operations / bytes = ${I.toFixed(1)} operations per byte.`),
        f(2, `Compute time on the ${C[0]}: ${(W.ops / 1e9).toFixed(3)} billion / (${C[1]} TOPS x ${p.u}%) = ${tc.toFixed(4)} ms.`),
        f(3, `Memory time: ${fmtB(W.bytes)} / ${C[2]} GB/s = ${tm.toFixed(4)} ms.`),
        f(4, `The slower one wins: ${tc > tm ? 'compute' : 'memory'} bound, ${t.toFixed(4)} ms. ${tc > tm ? 'A faster chip or fewer operations helps.' : 'More TOPS will not help. Fewer bytes (fewer bits) or more bandwidth will.'}`),
        f(5, `Energy = ${C[3]} W x ${t.toFixed(4)} ms = ${e.toFixed(4)} mJ per run.`, { end: true })
      ];
    },
    paint(z, f) {
      const W = WORK[z.p.w], C = CHIP[z.p.c], c = z.col;
      MLZ.box(z, 16, 10, z.W - 32, 30, `${W.t} on the ${C[0]}`, { fill: CYP.tint(z, 'blue', 0.14), s: 13, b: true });
      if (f.k >= 1) MLZ.box(z, 16, 52, 300, 34, `Intensity: ${f.I.toFixed(1)} ops per byte`, { fill: c.surf, s: 12.5, b: true });
      const mx = Math.max(f.tc, f.tm) * 1.15;
      if (f.k >= 2) EAZ.meter(z, 16, 118, z.W - 32, 'Compute time', f.tc, mx, { txt: f.tc.toFixed(4) + ' ms', col: f.k >= 4 && f.tc >= f.tm ? CYP.tint(z, 'red', 0.7) : CYP.tint(z, 'blue', 0.6) });
      if (f.k >= 3) EAZ.meter(z, 16, 168, z.W - 32, 'Memory time', f.tm, mx, { txt: f.tm.toFixed(4) + ' ms', col: f.k >= 4 && f.tm > f.tc ? CYP.tint(z, 'red', 0.7) : CYP.tint(z, 'blue', 0.6) });
      if (f.k >= 4) MLZ.box(z, 16, 210, z.W - 32, 40, `${f.tc > f.tm ? 'Compute bound' : 'Memory bound'}: ${f.t.toFixed(4)} ms per run`, { fill: CYP.tint(z, 'orange', 0.22), s: 14, b: true });
      if (f.k >= 5) MLZ.box(z, 16, 264, z.W - 32, 40, `Energy: ${f.e.toFixed(4)} mJ per run at ${C[3]} W`, { fill: CYP.tint(z, 'green', 0.22), s: 14, b: true });
      if (f.k < 1) D.text(z.g, 'Press Step to work it out.', z.W / 2, 170, { a: 'center', s: 13, c: c.ink2 });
    }
  });
})();

/* =====================================================================================================
   Foundations 2.1  Will it fit? Memory, latency and battery for a model on a device
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { fmtB } = EAZ;
  const DEV = {
    mid: ['Mid range phone', 1500, 40, 15], top: ['Flagship phone', 3500, 70, 19], lap: ['Laptop with 16 GB', 8000, 120, 60], pi: ['Raspberry Pi 5 with 8 GB', 5000, 17, 0]
  };
  trace('eabudget', {
    title: 'Will this language model fit? Memory and speed on a device',
    sub: 'Choose a model size, the bits per weight, a context length and a device. The trace adds weights, KV cache and overhead against what one app may use, then estimates tokens per second from memory bandwidth.',
    W: 660, H: 340,
    params: [
      { k: 'b', label: 'Parameters (billions)', type: 'range', v: 1, min: 0.1, max: 8, step: 0.1 },
      { k: 'bits', label: 'Bits per weight', type: 'select', v: '4', num: true, opts: [['16', '16 (float16)'], ['8', '8 (int8)'], ['4', '4 (int4)'], ['2', '2']] },
      { k: 'ctx', label: 'Context length (tokens)', type: 'range', v: 4096, min: 512, max: 32768, step: 512 },
      { k: 'd', label: 'Device', type: 'select', v: 'mid', opts: Object.entries(DEV).map(([k, v]) => [k, `${v[0]} (about ${v[1]} MB for one app)`]) }
    ],
    tips: [
      { t: 'A 1B model at 4 bits on a mid range phone.', play: true },
      { t: 'A 4B model at 16 bits: far too big.', set: { b: 4, bits: '16' }, play: true },
      { t: 'The same 4B model at 4 bits on a flagship.', set: { b: 4, bits: '4', d: 'top' }, play: true }
    ],
    frames(p) {
      const D = DEV[p.d], bits = +p.bits, params = p.b * 1e9;
      const wb = params * bits / 8;
      const layers = Math.round(16 + p.b * 4), kv = 2 * layers * 8 * 64 * p.ctx * 2;   // a rough shape: 8 KV heads of size 64
      const over = 200e6, tot = wb + kv + over, lim = D[1] * 1e6;
      const tps = D[2] * 1e9 / wb;
      const f = (k, say, x = {}) => ({ k, wb, kv, over, tot, lim, tps, say, ...x });
      return [
        f(0, `${p.b} billion parameters at ${bits} bits on a ${D[0]}. One app may use about ${D[1]} MB.`),
        f(1, `Weights: ${p.b} billion x ${bits} / 8 bytes = ${fmtB(wb)}.`),
        f(2, `KV cache for ${p.ctx} tokens (about ${layers} layers, 8 KV heads of size 64, float16): ${fmtB(kv)}.`),
        f(3, `Runtime, activations and buffers: about ${fmtB(over)}. Total: ${fmtB(tot)}.`),
        f(4, tot <= lim ? `It fits: ${fmtB(tot)} of ${fmtB(lim)}.` : `It does not fit: ${fmtB(tot)} is more than ${fmtB(lim)}. Use fewer bits, a smaller model or a shorter context.`, { fit: tot <= lim }),
        f(5, `Speed: each token reads all the weights once. ${D[2]} GB/s / ${fmtB(wb)} = at most ${tps.toFixed(1)} tokens per second. People read about 5 to 10.`, { end: true, fit: tot <= lim })
      ];
    },
    paint(z, f) {
      const D = DEV[z.p.d];
      MLZ.box(z, 16, 10, z.W - 32, 30, `${z.p.b}B model, ${z.p.bits} bit, ${z.p.ctx} tokens, ${D[0]}`, { fill: CYP.tint(z, 'blue', 0.14), s: 13, b: true });
      const mx = Math.max(f.tot, f.lim) * 1.1;
      if (f.k >= 1) EAZ.meter(z, 16, 76, z.W - 32, 'Weights', f.wb, mx, { txt: EAZ.fmtB(f.wb), limit: f.lim, col: CYP.tint(z, 'blue', 0.6) });
      if (f.k >= 2) EAZ.meter(z, 16, 124, z.W - 32, 'KV cache', f.kv, mx, { txt: EAZ.fmtB(f.kv), limit: f.lim, col: CYP.tint(z, 'purple', 0.6) });
      if (f.k >= 3) EAZ.meter(z, 16, 172, z.W - 32, 'Total with runtime and activations (red line: app limit)', f.tot, mx, { txt: EAZ.fmtB(f.tot), limit: f.lim, bad: f.tot > f.lim });
      if (f.k >= 4) MLZ.box(z, 16, 208, z.W - 32, 38, f.fit ? 'Fits in the memory budget' : 'Does not fit: shrink it', { fill: CYP.tint(z, f.fit ? 'green' : 'red', 0.25), s: 14, b: true });
      if (f.k >= 5) MLZ.box(z, 16, 258, z.W - 32, 38, `At most ${f.tps.toFixed(1)} tokens per second from memory bandwidth`, { fill: CYP.tint(z, 'orange', 0.2), s: 14, b: true });
    }
  });
})();

/* =====================================================================================================
   Foundations 2.2  The edge pipeline: what happens to the file and the accuracy at each stage
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { stages, fmtB } = EAZ;
  trace('eapipe', {
    title: 'From a trained model to the device, stage by stage',
    sub: 'Choose which compression steps to use. The trace follows one image model of 25 million parameters through the pipeline and shows the file size and a typical accuracy at each stage.',
    W: 660, H: 320,
    params: [
      { k: 'prune', label: 'Prune 50 percent of the weights', type: 'check', v: false },
      { k: 'q', label: 'Quantise', type: 'select', v: 'int8', opts: [['none', 'No, keep float32'], ['fp16', 'To float16'], ['int8', 'To int8'], ['int4', 'To int4 weights']] },
      { k: 'acc', label: 'Accuracy of the trained model (percent)', type: 'range', v: 76, min: 50, max: 95, step: 1 }
    ],
    tips: [
      { t: 'The usual path: export, then int8.', play: true },
      { t: 'Pruning plus int4: the smallest file, a bigger accuracy drop.', set: { prune: true, q: 'int4' }, play: true }
    ],
    frames(p) {
      let size = 25e6 * 4, acc = p.acc;
      const f = [{ k: 0, size, acc, say: `A trained PyTorch model: 25 million float32 weights = ${fmtB(size)}, accuracy ${acc.toFixed(1)}%.` }];
      if (p.prune) { size = size * 0.5 * 1.1; acc -= 0.6; f.push({ k: 1, size, acc, say: `Pruning half the weights and fine tuning: stored sparse it is about ${fmtB(size)}. Accuracy drops a little, to about ${acc.toFixed(1)}%.` }); }
      else f.push({ k: 1, size, acc, skip: true, say: 'No pruning this time.' });
      const Q = { none: [1, 0, 'float32'], fp16: [0.5, 0.05, 'float16'], int8: [0.25, 0.5, 'int8'], int4: [0.125, 1.8, 'int4'] }[p.q];
      size *= Q[0]; acc -= Q[1];
      f.push({ k: 2, size, acc, skip: p.q === 'none', say: p.q === 'none' ? 'No quantisation: the weights stay float32.' : `Quantising to ${Q[2]}: the file shrinks to about ${fmtB(size)} and accuracy is about ${acc.toFixed(1)}%. Always measure this on your own test set.` });
      size *= 1.01;
      f.push({ k: 3, size, acc, say: `Exporting to ONNX adds a little graph information: about ${fmtB(size)}. Check the outputs match the framework.` });
      f.push({ k: 4, size, acc, say: 'The runtime on the device loads the file and sends each layer to the CPU, GPU or NPU.' });
      f.push({ k: 5, size, acc, end: true, say: `On the device: ${fmtB(size)} instead of ${fmtB(1e8)}, about ${(1e8 / size).toFixed(1)} times smaller, accuracy about ${acc.toFixed(1)}%.` });
      return f;
    },
    paint(z, f, fr) {
      const st = ['Train', 'Prune', 'Quantise', 'Export\nONNX', 'Runtime', 'Device'].map((_, i) => i < f.k ? (fr[i] && fr[i].skip ? 'off' : 'ok') : i === f.k ? (f.skip ? 'off' : 'cur') : '');
      stages(z, ['Train', 'Prune', 'Quantise', 'Export\nONNX', 'Runtime', 'Device'], 20, st, { h: 56 });
      EAZ.meter(z, 16, 120, z.W - 32, 'File size', f.size, 1e8 * 1.05, { txt: fmtB(f.size), col: CYP.tint(z, 'blue', 0.6) });
      EAZ.meter(z, 16, 172, z.W - 32, 'Accuracy', f.acc, 100, { txt: f.acc.toFixed(1) + '%', col: CYP.tint(z, 'green', 0.6) });
      if (f.end) MLZ.box(z, 16, 216, z.W - 32, 40, `${(1e8 / f.size).toFixed(1)} times smaller, ${(z.p.acc - f.acc).toFixed(1)} points of accuracy lost`, { fill: CYP.tint(z, 'orange', 0.22), s: 14, b: true });
    }
  });
})();

/* =====================================================================================================
   Small models 1.1  Standard convolution versus depthwise separable: count the multiply adds
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const big = v => v >= 1e9 ? (v / 1e9).toFixed(2) + ' B' : v >= 1e6 ? (v / 1e6).toFixed(2) + ' M' : v >= 1e3 ? (v / 1e3).toFixed(1) + ' K' : String(Math.round(v));
  trace('eadwsep', {
    title: 'One convolution layer, two ways: count the work',
    sub: 'Set the picture size, the channels and the filter size. The trace counts the multiply adds of a normal convolution, then of the depthwise and pointwise steps that replace it.',
    W: 660, H: 330,
    params: [
      { k: 'df', label: 'Picture size (pixels per side)', type: 'range', v: 56, min: 7, max: 224, step: 7 },
      { k: 'm', label: 'Input channels M', type: 'range', v: 64, min: 1, max: 512, step: 1 },
      { k: 'n', label: 'Output channels N', type: 'range', v: 64, min: 1, max: 512, step: 1 },
      { k: 'k', label: 'Filter size', type: 'select', v: '3', num: true, opts: [['3', '3 by 3'], ['5', '5 by 5'], ['7', '7 by 7']] }
    ],
    tips: [
      { t: 'A typical middle layer.', play: true },
      { t: 'Only 3 input channels, like the first layer: the saving is small.', set: { m: 3, n: 32, df: 112 }, play: true },
      { t: 'Wide late layer with 5 by 5 filters: the saving is large.', set: { m: 512, n: 512, df: 14, k: '5' }, play: true }
    ],
    frames(p) {
      const K = +p.k, F = p.df * p.df;
      const std = F * p.m * p.n * K * K, dw = F * p.m * K * K, pw = F * p.m * p.n, sep = dw + pw;
      const f = (k, say, x = {}) => ({ k, std, dw, pw, sep, say, ...x });
      return [
        f(0, `A layer on a ${p.df} by ${p.df} picture with ${p.m} channels in and ${p.n} out, ${K} by ${K} filters.`),
        f(1, `Standard: every output pixel of every output channel looks at ${K}x${K} pixels in all ${p.m} channels. ${p.df}x${p.df} x ${p.m} x ${p.n} x ${K * K} = ${big(std)} multiply adds.`),
        f(2, `Depthwise step: one ${K}x${K} filter per input channel, no mixing. ${p.df}x${p.df} x ${p.m} x ${K * K} = ${big(dw)}.`),
        f(3, `Pointwise step: a 1x1 filter mixes the ${p.m} channels into ${p.n} at each pixel. ${p.df}x${p.df} x ${p.m} x ${p.n} = ${big(pw)}.`),
        f(4, `Separable total: ${big(dw)} + ${big(pw)} = ${big(sep)}, which is ${(std / sep).toFixed(1)} times less work. The formula 1/N + 1/K squared gives ${(1 / (1 / p.n + 1 / (K * K))).toFixed(1)} times.`, { end: true })
      ];
    },
    paint(z, f) {
      const c = z.col, mx = f.std * 1.05;
      const sq = (x, y, s, n, col) => { for (let i = 0; i < n; i++) MLZ.rr(z.g, x + i * 6, y - i * 6, s, s, 4, { fill: CYP.tint(z, col, 0.25), stroke: c.line, w: 1 }); };
      if (f.k >= 1) { D.text(z.g, 'Standard', 30, 30, { s: 13, b: true, c: c.ink }); sq(30, 70, 54, 4, 'blue'); D.arrow(z.g, 120, 70, 170, 70, c.line, 1.6); sq(180, 70, 54, 4, 'purple'); }
      if (f.k >= 2) { D.text(z.g, 'Depthwise, then pointwise', 340, 30, { s: 13, b: true, c: c.ink }); sq(340, 70, 54, 4, 'blue'); D.arrow(z.g, 430, 70, 455, 70, c.line, 1.6); sq(462, 70, 54, 4, 'green'); }
      if (f.k >= 3) { D.arrow(z.g, 550, 70, 575, 70, c.line, 1.6); MLZ.rr(z.g, 582, 46, 54, 54, 4, { fill: CYP.tint(z, 'purple', 0.25), stroke: c.line }); }
      if (f.k >= 1) EAZ.meter(z, 16, 160, z.W - 32, 'Standard', f.std, mx, { txt: big(f.std), col: CYP.tint(z, 'red', 0.6) });
      if (f.k >= 2) EAZ.meter(z, 16, 206, z.W - 32, 'Depthwise', f.dw, mx, { txt: big(f.dw), col: CYP.tint(z, 'green', 0.6) });
      if (f.k >= 3) EAZ.meter(z, 16, 252, z.W - 32, 'Pointwise', f.pw, mx, { txt: big(f.pw), col: CYP.tint(z, 'purple', 0.6) });
      if (f.k >= 4) MLZ.box(z, 16, 284, z.W - 32, 34, `Separable: ${big(f.sep)}, ${(f.std / f.sep).toFixed(1)} times less`, { fill: CYP.tint(z, 'orange', 0.22), s: 13.5, b: true });
    }
  });
})();

/* =====================================================================================================
   Small models 1.2  Where do the parameters of a small language model go?
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  trace('easlm', {
    title: 'Inside a small language model: embeddings versus layers',
    sub: 'Set the vocabulary, the hidden size and the number of layers. The trace counts the embedding table and the transformer layers, and shows how much of a small model is just the word table.',
    W: 660, H: 320,
    params: [
      { k: 'v', label: 'Vocabulary (thousands of tokens)', type: 'range', v: 128, min: 16, max: 262, step: 2 },
      { k: 'd', label: 'Hidden size', type: 'range', v: 2048, min: 256, max: 4096, step: 128 },
      { k: 'l', label: 'Layers', type: 'range', v: 16, min: 2, max: 48, step: 1 },
      { k: 'tied', label: 'Tie the input and output tables', type: 'check', v: true },
      { k: 'gqa', label: 'Grouped query attention (KV heads a quarter of query heads)', type: 'check', v: true }
    ],
    tips: [
      { t: 'A Llama 3.2 1B like shape.', play: true },
      { t: 'A big 262K vocabulary on a small model: the table is a big share.', set: { v: 262, d: 1152, l: 26 }, play: true },
      { t: 'Untie the tables and see the cost double.', set: { tied: false }, play: true }
    ],
    frames(p) {
      const V = p.v * 1000, d = p.d;
      const emb = V * d * (p.tied ? 1 : 2);
      const attn = 2 * d * d + 2 * d * d * (p.gqa ? 0.25 : 1), ffn = 3 * d * 4 * d, per = attn + ffn, body = per * p.l, tot = emb + body;
      const M = v => (v / 1e6).toFixed(0) + ' M';
      const f = (k, say, x = {}) => ({ k, emb, body, tot, attn, ffn, say, ...x });
      return [
        f(0, `Vocabulary ${V.toLocaleString()} tokens, hidden size ${d}, ${p.l} layers.`),
        f(1, `Embedding table: ${V.toLocaleString()} x ${d} = ${M(V * d)} parameters${p.tied ? ', shared for input and output' : ', twice because the output table is separate'}: ${M(emb)}.`),
        f(2, `Attention in one layer: query and output ${M(2 * d * d)}, key and value ${M(2 * d * d * (p.gqa ? 0.25 : 1))}${p.gqa ? ' (smaller thanks to GQA)' : ''}.`),
        f(3, `Feed forward in one layer (three matrices, 4 times wider): ${M(ffn)}. One layer is ${M(per)}, ${p.l} layers are ${M(body)}.`),
        f(4, `Total about ${(tot / 1e9).toFixed(2)} billion. The embedding table is ${(emb / tot * 100).toFixed(1)}% of it. In big models it is a few percent, in small ones it can be a quarter or more.`, { end: true })
      ];
    },
    paint(z, f) {
      const mx = f.tot * 1.05;
      MLZ.box(z, 16, 10, z.W - 32, 30, `${z.p.v}K vocabulary, hidden ${z.p.d}, ${z.p.l} layers`, { fill: CYP.tint(z, 'blue', 0.14), s: 13, b: true });
      if (f.k >= 1) EAZ.meter(z, 16, 80, z.W - 32, 'Embedding table', f.emb, mx, { txt: (f.emb / 1e6).toFixed(0) + ' M', col: CYP.tint(z, 'orange', 0.7) });
      if (f.k >= 2) EAZ.meter(z, 16, 130, z.W - 32, 'Attention, one layer', f.attn, mx, { txt: (f.attn / 1e6).toFixed(1) + ' M', col: CYP.tint(z, 'blue', 0.6) });
      if (f.k >= 3) EAZ.meter(z, 16, 180, z.W - 32, 'All layers', f.body, mx, { txt: (f.body / 1e6).toFixed(0) + ' M', col: CYP.tint(z, 'purple', 0.6) });
      if (f.k >= 4) {
        const w = z.W - 32, e = w * f.emb / f.tot;
        MLZ.rr(z.g, 16, 222, e, 34, 6, { fill: CYP.tint(z, 'orange', 0.7) });
        MLZ.rr(z.g, 16 + e, 222, w - e, 34, 6, { fill: CYP.tint(z, 'purple', 0.5) });
        MLZ.box(z, 16, 268, w, 34, `Embeddings ${(f.emb / f.tot * 100).toFixed(1)}% of ${(f.tot / 1e9).toFixed(2)} B parameters`, { fill: z.col.surf, s: 13.5, b: true });
      }
    }
  });
})();

/* =====================================================================================================
   Small models 2.1  Distillation: soften the teacher, compare the student, build the loss
   ===================================================================================================== */
(() => {
  const { trace, nums, D } = MLZ;
  const sm = (z, T) => { const m = Math.max(...z), e = z.map(v => Math.exp((v - m) / T)), s = e.reduce((a, b) => a + b, 0); return e.map(v => v / s); };
  const NAMES = ['cat', 'dog', 'fox', 'car', 'bus', 'cup'];
  trace('eadistill', {
    title: 'Teacher, temperature and student: the distillation loss step by step',
    sub: 'Type the teacher and student scores (logits) for the classes, pick a temperature and the mix. The trace softens both, measures the gap with KL divergence and builds the loss. Class 1 is the true label.',
    W: 660, H: 340,
    params: [
      { k: 't', label: 'Teacher logits', type: 'text', v: '6 4 3 -2' },
      { k: 's', label: 'Student logits', type: 'text', v: '5 3.5 2.5 -1' },
      { k: 'T', label: 'Temperature T', type: 'range', v: 4, min: 1, max: 10, step: 0.5 },
      { k: 'a', label: 'Weight of the teacher part (alpha)', type: 'range', v: 0.7, min: 0, max: 1, step: 0.05 }
    ],
    tips: [
      { t: 'A good student, T = 4.', play: true },
      { t: 'T = 1: the small probabilities almost vanish.', set: { T: 1 }, play: true },
      { t: 'A poor student that thinks the cat is a car.', set: { s: '3 -1 0 2', T: 4 }, play: true }
    ],
    frames(p) {
      const t = nums(p.t), s = nums(p.s);
      if (t.length < 2 || t.length > 6 || s.length !== t.length) throw new Error('Give the same number of logits for teacher and student, between 2 and 6.');
      const pt1 = sm(t, 1), pt = sm(t, p.T), ps = sm(s, p.T), ps1 = sm(s, 1);
      const kl = pt.reduce((a, v, i) => a + v * Math.log(v / ps[i]), 0), hard = -Math.log(ps1[0]);
      const loss = p.a * p.T * p.T * kl + (1 - p.a) * hard;
      const f = (k, say, x = {}) => ({ k, pt1, pt, ps, kl, hard, loss, say, ...x });
      return [
        f(1, `Teacher at T = 1: ${pt1.map((v, i) => NAMES[i] + ' ' + v.toFixed(3)).join(', ')}. The small values barely show.`),
        f(2, `Teacher at T = ${p.T}: ${pt.map((v, i) => NAMES[i] + ' ' + v.toFixed(3)).join(', ')}. Now the student can see which wrong answers are close.`),
        f(3, `Student at T = ${p.T}: ${ps.map((v, i) => NAMES[i] + ' ' + v.toFixed(3)).join(', ')}.`),
        f(4, `KL divergence (teacher to student) = ${kl.toFixed(4)}. Zero would mean a perfect copy.`),
        f(5, `Hard loss with the true label ${NAMES[0]} at T = 1: -ln(${ps1[0].toFixed(3)}) = ${hard.toFixed(4)}.`),
        f(6, `Loss = ${p.a} x ${p.T}² x ${kl.toFixed(4)} + ${(1 - p.a).toFixed(2)} x ${hard.toFixed(4)} = ${loss.toFixed(4)}.`, { end: true })
      ];
    },
    paint(z, f) {
      const c = z.col, n = f.pt.length, x0 = 110, bw = (z.W - x0 - 30) / n;
      const row = (y, label, ps, col) => {
        D.text(z.g, label, 16, y + 34, { s: 12.5, b: true, c: c.ink });
        ps.forEach((v, i) => {
          const h = Math.max(1, v * 58);
          MLZ.rr(z.g, x0 + i * bw + 6, y + 60 - h, bw - 12, h, 4, { fill: CYP.tint(z, col, 0.7) });
          D.text(z.g, v.toFixed(2), x0 + i * bw + bw / 2, y + 60 - h - 4, { a: 'center', s: 11, c: c.ink });
          D.text(z.g, NAMES[i], x0 + i * bw + bw / 2, y + 74, { a: 'center', s: 11, c: c.ink2 });
        });
      };
      row(4, f.k === 1 ? 'Teacher T=1' : 'Teacher T=' + z.p.T, f.k === 1 ? f.pt1 : f.pt, 'blue');
      if (f.k >= 3) row(96, 'Student T=' + z.p.T, f.ps, 'green');
      if (f.k >= 4) MLZ.box(z, 16, 190, z.W - 32, 32, `KL(teacher, student) = ${f.kl.toFixed(4)}`, { fill: c.surf, s: 13, b: true });
      if (f.k >= 5) MLZ.box(z, 16, 232, z.W - 32, 32, `Hard label loss = ${f.hard.toFixed(4)}`, { fill: c.surf, s: 13, b: true });
      if (f.k >= 6) MLZ.box(z, 16, 276, z.W - 32, 40, `Distillation loss = ${f.loss.toFixed(4)}`, { fill: CYP.tint(z, 'orange', 0.24), s: 14, b: true });
    }
  });
})();

/* =====================================================================================================
   Small models 2.2  A hardware aware search: evolve designs scored by accuracy and measured latency
   ===================================================================================================== */
(() => {
  const { trace, rng, D } = MLZ;
  const LUT = { '16,3': 0.21, '16,5': 0.34, '24,3': 0.30, '24,5': 0.52, '32,3': 0.41, '32,5': 0.70 };
  const CH = []; [1, 2, 3].forEach(d => [16, 24, 32].forEach(w => [3, 5].forEach(k => CH.push([d, w, k]))));
  const lat = a => a.reduce((s, [d, w, k]) => s + d * LUT[w + ',' + k], 0);
  const acc = a => 0.6 + 0.2 * (1 - Math.exp(-a.reduce((s, [d, w, k]) => s + d * w * (k === 5 ? 1.3 : 1), 0) / 120));
  const name = a => a.map(([d, w, k]) => `${d}x${w}k${k}`).join(' ');
  trace('eanas', {
    title: 'A tiny hardware aware search with the MnasNet reward',
    sub: 'Each design has 3 stages of (blocks x width, kernel). Latency comes from a lookup table measured on a phone. Each generation keeps the best four and mutates them. Change the target latency and watch the winner change.',
    W: 660, H: 340,
    params: [
      { k: 'T', label: 'Target latency (ms)', type: 'range', v: 2.5, min: 1, max: 5, step: 0.25 },
      { k: 'w', label: 'Latency weight w', type: 'select', v: '-0.07', num: true, opts: [['-0.07', '-0.07 (MnasNet, soft)'], ['-0.3', '-0.3 (strict)'], ['0', '0 (ignore speed)']] },
      { k: 'seed', label: 'Random seed', type: 'range', v: 3, min: 1, max: 20, step: 1 }
    ],
    tips: [
      { t: 'The MnasNet weight with a 2.5 ms target.', play: true },
      { t: 'Ignore speed: the search grows the model.', set: { w: '0' }, play: true },
      { t: 'A strict 1.5 ms target.', set: { w: '-0.3', T: 1.5 }, play: true }
    ],
    frames(p) {
      const r = rng(p.seed), pick = () => CH[Math.floor(r() * CH.length)], w = +p.w;
      const rew = a => acc(a) * Math.pow(lat(a) / p.T, w);
      let pop = Array.from({ length: 8 }, () => [pick(), pick(), pick()]);
      const fr = [];
      for (let g = 0; g < 6; g++) {
        pop.sort((a, b) => rew(b) - rew(a));
        const b = pop[0];
        fr.push({ g, pop: pop.map(a => ({ a, l: lat(a), acc: acc(a), r: rew(a) })), say: `Generation ${g}: best ${name(b)}, accuracy ${(acc(b) * 100).toFixed(1)}%, ${lat(b).toFixed(2)} ms, reward ${rew(b).toFixed(4)}.` });
        pop = pop.slice(0, 4).concat(pop.slice(0, 4).map(a => { const c = a.slice(); c[Math.floor(r() * 3)] = pick(); return c; }));
      }
      fr[fr.length - 1].end = true;
      fr[fr.length - 1].say += ` ${lat(fr[fr.length - 1].pop[0].a) <= p.T ? 'It meets the target.' : 'It is slower than the target, because w lets accuracy win.'}`;
      return fr;
    },
    paint(z, f) {
      const c = z.col, P = MLZ.plot(z, [16, 10, 420, 300], [0, 6.5], [0.6, 0.82], { xl: 'latency (ms)', yl: 'accuracy', dy: 2 });
      D.line(z.g, P.X(z.p.T), P.Y(0.6), P.X(z.p.T), P.Y(0.82), c.red || '#dc2626', 1.6, [5, 4]);
      f.pop.forEach((q, i) => D.circle(z.g, P.X(Math.min(6.4, q.l)), P.Y(q.acc), i === 0 ? 8 : 5, { fill: i === 0 ? CYP.tint(z, 'orange', 0.9) : i < 4 ? CYP.tint(z, 'blue', 0.6) : CYP.tint(z, 'blue', 0.25), stroke: c.line }));
      const b = f.pop[0];
      MLZ.box(z, 450, 20, 194, 30, `Generation ${f.g}`, { fill: CYP.tint(z, 'blue', 0.15), s: 13, b: true });
      [['Best design', name(b.a)], ['Accuracy', (b.acc * 100).toFixed(1) + '%'], ['Latency', b.l.toFixed(2) + ' ms'], ['Reward', b.r.toFixed(4)]].forEach(([k, v], i) => {
        D.text(z.g, k, 456, 80 + i * 48, { s: 12, b: true, c: c.ink2 });
        D.text(z.g, v, 456, 98 + i * 48, { s: MLZ.fit(z.g, v, 186, 13, { mono: true }), mono: true, c: c.ink });
      });
    }
  });
})();

/* =====================================================================================================
   Compression 1.1  Affine and symmetric quantisation of a few numbers onto an integer grid
   ===================================================================================================== */
(() => {
  const { trace, nums, D } = MLZ;
  trace('eaquant', {
    title: 'Squeeze real numbers onto a small integer grid',
    sub: 'Type a few weights, choose the bits and the scheme. The trace finds the range, the scale and the zero point, rounds every value to an integer, turns it back into a real number and shows the error.',
    W: 660, H: 340,
    params: [
      { k: 'x', label: 'Values (up to 8)', type: 'text', v: '-1.8 -0.6 0 0.35 1.2 2.9' },
      { k: 'bits', label: 'Bits', type: 'select', v: '4', num: true, opts: [['2', '2 bits (4 levels)'], ['3', '3 bits (8 levels)'], ['4', '4 bits (16 levels)'], ['8', '8 bits (256 levels)']] },
      { k: 'm', label: 'Scheme', type: 'select', v: 'asym', opts: [['asym', 'Affine (asymmetric, unsigned)'], ['sym', 'Symmetric (signed, zero point 0)']] }
    ],
    tips: [
      { t: '4 bit affine: watch the zero point.', play: true },
      { t: '8 bits: the error almost disappears.', set: { bits: '8' }, play: true },
      { t: 'Symmetric 3 bit: half the grid is wasted on the small negative side.', set: { bits: '3', m: 'sym' }, play: true }
    ],
    frames(p) {
      const x = nums(p.x), b = +p.bits;
      if (x.length < 2 || x.length > 8) throw new Error('Type between 2 and 8 numbers.');
      let lo, hi, s, zp, qmin, qmax;
      if (p.m === 'asym') {
        lo = Math.min(0, ...x); hi = Math.max(0, ...x); qmin = 0; qmax = 2 ** b - 1;
        s = (hi - lo) / (qmax - qmin) || 1; zp = Math.round(qmin - lo / s);
      } else {
        const a = Math.max(...x.map(Math.abs)); qmax = 2 ** (b - 1) - 1; qmin = -qmax; lo = -a; hi = a;
        s = a / qmax || 1; zp = 0;
      }
      const q = x.map(v => Math.min(qmax, Math.max(qmin, Math.round(v / s) + zp)));
      const xh = q.map(v => s * (v - zp)), err = x.map((v, i) => xh[i] - v);
      const mae = err.reduce((a, e) => a + Math.abs(e), 0) / err.length, mx = Math.max(...err.map(Math.abs));
      const f = (k, say, o = {}) => ({ k, x, b, lo, hi, s, zp, qmin, qmax, q, xh, err, mae, mx, say, ...o });
      return [
        f(0, `${x.length} real numbers, to be stored in ${b} bits each, which gives ${2 ** b} possible integers.`),
        f(1, p.m === 'asym' ? `Range to cover: from ${lo.toFixed(3)} to ${hi.toFixed(3)}. It always includes 0, so zero is stored exactly.` : `Symmetric range: from -${hi.toFixed(3)} to ${hi.toFixed(3)}, set by the largest absolute value.`),
        f(2, p.m === 'asym' ? `Scale s = (${hi.toFixed(3)} - (${lo.toFixed(3)})) / ${qmax} = ${s.toFixed(4)}. Zero point z = 0 - round(${lo.toFixed(3)} / ${s.toFixed(4)}) = ${zp}.` : `Scale s = ${hi.toFixed(3)} / ${qmax} = ${s.toFixed(4)}. The zero point is 0, and integers go from ${qmin} to ${qmax}.`),
        f(3, `Quantise: q = clamp(round(x / s) + ${zp}). The integers are ${q.join(', ')}.`),
        f(4, `Dequantise: x hat = s x (q - ${zp}). The model now uses ${xh.map(v => v.toFixed(3)).join(', ')}.`),
        f(5, `Mean absolute error ${mae.toFixed(4)}, largest ${mx.toFixed(4)}. Rounding never moves a value more than half a step, s / 2 = ${(s / 2).toFixed(4)}.`, { end: true })
      ];
    },
    paint(z, f) {
      const c = z.col, n = f.x.length;
      MLZ.box(z, 16, 10, z.W - 32, 30, `${f.b} bit ${z.p.m === 'asym' ? 'affine' : 'symmetric'} quantisation of ${n} values`, { fill: CYP.tint(z, 'blue', 0.14), s: 13, b: true });
      const r0 = Math.min(f.lo, ...f.x) - 0.1, r1 = Math.max(f.hi, ...f.x) + 0.1, X = v => 40 + (v - r0) / (r1 - r0) * 580, y = 88;
      D.line(z.g, 30, y, 630, y, c.line, 1.5);
      if (f.k >= 2 && f.qmax - f.qmin <= 32) for (let q = f.qmin; q <= f.qmax; q++) D.line(z.g, X(f.s * (q - f.zp)), y - 6, X(f.s * (q - f.zp)), y + 6, c.ink2, 1);
      if (f.k >= 2 && f.qmax - f.qmin > 32) D.text(z.g, `${f.qmax - f.qmin + 1} grid points, too close to draw`, 330, y + 24, { a: 'center', s: 11, c: c.ink2 });
      if (f.k >= 1) [f.lo, f.hi].forEach(v => { D.line(z.g, X(v), y - 22, X(v), y + 14, c.red || '#dc2626', 1.6, [4, 3]); D.text(z.g, v.toFixed(2), X(v), y - 26, { a: 'center', s: 11, c: c.ink2 }); });
      D.line(z.g, X(0), y - 3, X(0), y + 3, c.ink, 2);
      f.x.forEach(v => D.circle(z.g, X(v), y - 10, 5, { fill: CYP.tint(z, 'blue', 0.85), stroke: c.line }));
      if (f.k >= 4) f.xh.forEach(v => D.circle(z.g, X(v), y + 10, 5, { fill: CYP.tint(z, 'orange', 0.9), stroke: c.line }));
      const cw = Math.min(86, (z.W - 126) / n), rows = [['x', f.x, 0, v => v.toFixed(2)], ['q', f.q, 3, v => String(v)], ['x hat', f.xh, 4, v => v.toFixed(3)], ['error', f.err, 5, v => v.toFixed(3)]];
      rows.forEach(([lab, vals, k, fmt], i) => {
        if (f.k < k) return;
        const yy = 130 + i * 42;
        D.text(z.g, lab, 16, yy + 21, { s: 12.5, b: true, c: c.ink });
        EAZ.cells(z, vals, 110, yy, cw, 32, { fmt, s: 12, hl: () => k === f.k, hlc: 'orange' });
      });
      if (f.k >= 5) MLZ.box(z, 16, 302, z.W - 32, 30, `Mean error ${f.mae.toFixed(4)}, half a step ${(f.s / 2).toFixed(4)}`, { fill: CYP.tint(z, 'green', 0.22), s: 13, b: true });
    }
  });
})();

/* =====================================================================================================
   Compression 1.2  Calibration: min max against percentile and MSE ranges when one spike appears
   ===================================================================================================== */
(() => {
  const { trace, rng, D } = MLZ;
  const fq = (v, s, qm) => s * Math.max(-qm, Math.min(qm, Math.round(v / s)));
  trace('eaptq', {
    title: 'Calibration: how one spike can ruin a min max range',
    sub: 'A layer produced 2000 activations during calibration. Most sit near zero, two are rare spikes. Choose the spike size, an observer and the bits. The trace picks the clipping range and measures the error. Real tools see millions of values, so they often use 99.99 percent or higher.',
    W: 660, H: 340,
    params: [
      { k: 'sp', label: 'Biggest spike', type: 'range', v: 30, min: 4, max: 80, step: 1 },
      { k: 'ob', label: 'Observer', type: 'select', v: 'pct', opts: [['pct', 'Percentile 99.9'], ['mse', 'MSE search'], ['mm', 'Min max']] },
      { k: 'bits', label: 'Bits', type: 'select', v: '4', num: true, opts: [['4', '4 bits'], ['8', '8 bits']] }
    ],
    tips: [
      { t: 'Percentile clipping at 4 bits with a spike of 30.', play: true },
      { t: 'The MSE observer at 4 bits.', set: { ob: 'mse' }, play: true },
      { t: 'At 8 bits the steps are already fine, so clipping matters less.', set: { bits: '8' }, play: true }
    ],
    frames(p) {
      const r = rng(7), qm = 2 ** (+p.bits - 1) - 1, N = 2000;
      const a = [];
      for (let i = 0; i < N; i++) { const u = Math.max(1e-9, r()), v = r(); a.push(Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v)); }
      a[3] = p.sp; a[777] = -p.sp * 0.45;
      const mse = c => { const s = c / qm; return a.reduce((t, v) => t + (fq(v, s, qm) - v) ** 2, 0) / N; };
      const mm = Math.max(...a.map(Math.abs)), srt = a.map(Math.abs).sort((x, y) => x - y), pct = srt[Math.floor(0.999 * (N - 1))];
      let best = mm, bm = mse(mm);
      for (let i = 1; i <= 200; i++) { const c = mm * i / 200, e = mse(c); if (e < bm) { bm = e; best = c; } }
      const ch = p.ob === 'mm' ? mm : p.ob === 'pct' ? pct : best;
      const eMM = mse(mm), eCh = mse(ch);
      const nm = { pct: 'percentile 99.9', mse: 'MSE search', mm: 'min max' }[p.ob];
      const f = (k, say, o = {}) => ({ k, a, mm, ch, eMM, eCh, qm, say, ...o });
      return [
        f(0, `2000 activations. Almost all are between -3 and 3, but one spike reaches ${p.sp}.`),
        f(1, `Min max range: plus or minus ${mm.toFixed(2)}. With ${2 * qm + 1} levels one step is ${(mm / qm).toFixed(4)}.`),
        f(2, `The ${nm} observer picks plus or minus ${ch.toFixed(2)}. Values outside are clipped to the edge.`),
        f(3, `Step size now ${(ch / qm).toFixed(4)}, so the crowd near zero gets ${(mm / ch).toFixed(1)} times finer steps.`),
        f(4, `Mean squared error: min max ${eMM.toExponential(2)}, ${nm} ${eCh.toExponential(2)}.`),
        f(5, eCh < eMM ? `Clipping a few spikes cut the total error ${(eMM / eCh).toFixed(1)} times. The spikes lose detail, the crowd gains it.` : `Here min max is the better or equal choice. Clipping helps only when spikes are rare and large.`, { end: true })
      ];
    },
    paint(z, f) {
      const c = z.col, B = 60, lo = -f.mm, hi = f.mm, h = new Array(B).fill(0);
      f.a.forEach(v => { h[Math.min(B - 1, Math.floor((v - lo) / (hi - lo) * B))]++; });
      const x0 = 30, w = 600, y0 = 30, hh = 150, mx = Math.max(...h), X = v => x0 + (v - lo) / (hi - lo) * w;
      D.text(z.g, 'How many activations had each value (height uses a square root so rare values show)', 16, 18, { s: 12, b: true, c: c.ink });
      h.forEach((n, i) => { if (n) { const bh = Math.max(2, Math.sqrt(n / mx) * hh); MLZ.rr(z.g, x0 + i * w / B + 1, y0 + hh - bh, w / B - 2, bh, 2, { fill: CYP.tint(z, 'blue', 0.6) }); } });
      D.line(z.g, x0, y0 + hh, x0 + w, y0 + hh, c.line, 1.2);
      D.text(z.g, lo.toFixed(1), x0, y0 + hh + 16, { s: 11, c: c.ink2 }); D.text(z.g, hi.toFixed(1), x0 + w, y0 + hh + 16, { a: 'right', s: 11, c: c.ink2 });
      if (f.k >= 1) [lo, hi].forEach(v => D.line(z.g, X(v) + (v < 0 ? 1 : -1), y0 - 4, X(v) + (v < 0 ? 1 : -1), y0 + hh + 4, c.red || '#dc2626', 2, [5, 4]));
      if (f.k >= 2) [-f.ch, f.ch].forEach(v => D.line(z.g, X(v), y0 - 4, X(v), y0 + hh + 4, CYP.tint(z, 'green', 1), 2.4));
      if (f.k >= 3) MLZ.box(z, 16, 206, z.W - 32, 28, `Range plus or minus ${f.ch.toFixed(2)}, step ${(f.ch / f.qm).toFixed(4)} (red: min max, green: chosen)`, { fill: c.surf, s: 12.5, b: true });
      const top = Math.max(f.eMM, f.eCh) * 1.05;
      if (f.k >= 4) {
        EAZ.meter(z, 16, 262, z.W - 32, 'Error with min max', f.eMM, top, { txt: f.eMM.toExponential(2), col: CYP.tint(z, 'red', 0.6) });
        EAZ.meter(z, 16, 306, z.W - 32, 'Error with the chosen range', f.eCh, top, { txt: f.eCh.toExponential(2), col: CYP.tint(z, 'green', 0.7) });
      }
    }
  });
})();

/* =====================================================================================================
   Compression 1.3  Quantisation aware training: fake quantisation forward, straight through backward
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  trace('eaqat', {
    title: 'One weight learning with fake quantisation and the straight through estimator',
    sub: 'A single weight w must make the output match a target. The forward pass uses fq(w), the weight snapped to the grid. The backward pass pretends rounding was not there. Watch the hidden float weight glide while the used weight jumps.',
    W: 660, H: 340,
    params: [
      { k: 't', label: 'Target output', type: 'range', v: 0.6, min: -1.2, max: 1.2, step: 0.05 },
      { k: 's', label: 'Grid step s', type: 'select', v: '0.25', num: true, opts: [['0.5', '0.5 (coarse, like 2 to 3 bits)'], ['0.25', '0.25'], ['0.1', '0.1 (fine, like 5 bits)']] },
      { k: 'lr', label: 'Learning rate', type: 'range', v: 0.3, min: 0.05, max: 0.6, step: 0.05 }
    ],
    tips: [
      { t: 'A target between two grid points.', play: true },
      { t: 'A target right on the grid: the loss reaches zero.', set: { t: 0.5 }, play: true },
      { t: 'A coarse grid.', set: { s: '0.5', t: 0.7 }, play: true }
    ],
    frames(p) {
      const s = +p.s, qm = Math.floor(1.5 / s + 1e-9), fq = w => s * Math.max(-qm, Math.min(qm, Math.round(w / s)));
      let w = -0.9;
      const hist = [], fr = [];
      for (let i = 0; i <= 8; i++) {
        const q = fq(w), g = 2 * (q - p.t), L = (q - p.t) ** 2;
        hist.push({ w, q });
        const say = i === 0 ? `Start: hidden weight w = ${w.toFixed(3)}, forward uses fq(w) = ${q.toFixed(2)}, loss ${L.toFixed(4)}.`
          : `Step ${i}: w = ${w.toFixed(3)}, fq(w) = ${q.toFixed(2)}, loss ${L.toFixed(4)}. Straight through gradient ${g.toFixed(3)}, so w moves by ${(-p.lr * g).toFixed(3)}.`;
        fr.push({ i, w, q, g, L, hist: hist.slice(), say });
        w -= p.lr * g;
      }
      const last = fr[fr.length - 1];
      last.end = true;
      const lo = s * Math.floor(p.t / s + 1e-9), hi = lo + s;
      last.say += last.L < 1e-9 ? ` The target sits on the grid, so the used weight lands on it and the loss is zero.` : ` ${p.t} sits between the grid points ${lo.toFixed(2)} and ${hi.toFixed(2)}, so the hidden weight hovers at the border and the used weight can hop between them. Nagel and colleagues (2022) called this oscillation, and damped or froze such weights late in training.`;
      last.say += ' The true gradient of round() is zero almost everywhere, so without the straight through trick w would never move.';
      return fr;
    },
    paint(z, f) {
      const c = z.col, s = +z.p.s, X = v => 40 + (v + 1.5) / 3 * 580, y = 60;
      D.text(z.g, 'The number line: grid points, target (green), hidden w (blue), used fq(w) (orange)', 16, 18, { s: 12, b: true, c: c.ink });
      D.line(z.g, 30, y, 630, y, c.line, 1.4);
      const qm = Math.floor(1.5 / s + 1e-9), ev = Math.ceil(0.25 / s - 1e-9);
      for (let q = -qm; q <= qm; q++) { D.line(z.g, X(q * s), y - 7, X(q * s), y + 7, c.ink2, 1); if (q % ev === 0) D.text(z.g, (q * s).toFixed(2), X(q * s), y + 22, { a: 'center', s: 10, c: c.ink2 }); }
      D.line(z.g, X(z.p.t), y - 18, X(z.p.t), y + 10, CYP.tint(z, 'green', 1), 2.4, [4, 3]);
      D.circle(z.g, X(Math.max(-1.5, Math.min(1.5, f.w))), y - 12, 6, { fill: CYP.tint(z, 'blue', 0.9), stroke: c.line });
      D.circle(z.g, X(f.q), y + 2, 7, { fill: CYP.tint(z, 'orange', 0.9), stroke: c.line });
      const P = MLZ.plot(z, [16, 100, 420, 230], [0, 8], [-1.5, 1.5], { xl: 'training step', yl: 'value' });
      D.line(z.g, P.X(0), P.Y(z.p.t), P.X(8), P.Y(z.p.t), CYP.tint(z, 'green', 1), 1.6, [5, 4]);
      f.hist.forEach((h, i) => {
        if (i) { const g = f.hist[i - 1]; D.line(z.g, P.X(i - 1), P.Y(g.w), P.X(i), P.Y(h.w), CYP.tint(z, 'blue', 0.9), 2); D.line(z.g, P.X(i - 1), P.Y(g.q), P.X(i), P.Y(g.q), CYP.tint(z, 'orange', 0.9), 2); D.line(z.g, P.X(i), P.Y(g.q), P.X(i), P.Y(h.q), CYP.tint(z, 'orange', 0.9), 2); }
        D.circle(z.g, P.X(i), P.Y(h.w), 3.5, { fill: CYP.tint(z, 'blue', 0.9) });
      });
      [['Step', String(f.i)], ['Hidden w', f.w.toFixed(3)], ['Used fq(w)', f.q.toFixed(2)], ['Gradient (STE)', f.g.toFixed(3)], ['Loss', f.L.toFixed(4)]].forEach(([k, v], i) => {
        D.text(z.g, k, 456, 116 + i * 44, { s: 12, b: true, c: c.ink2 });
        D.text(z.g, v, 456, 134 + i * 44, { s: 13, mono: true, c: c.ink });
      });
    }
  });
})();

/* =====================================================================================================
   Compression 2.1  Group wise 4 bit quantisation of a weight row with an outlier
   ===================================================================================================== */
(() => {
  const { trace, rng, D } = MLZ;
  const run = (w, g, qm) => {
    const groups = [];
    for (let i = 0; i < w.length; i += g) {
      const part = w.slice(i, i + g), s = Math.max(...part.map(Math.abs)) / qm || 1;
      const q = part.map(v => Math.max(-qm, Math.min(qm, Math.round(v / s))));
      groups.push({ i, s, q, xh: q.map(v => v * s) });
    }
    const xh = groups.flatMap(G => G.xh), err = w.map((v, i) => Math.abs(xh[i] - v));
    return { groups, xh, err, mae: err.reduce((a, b) => a + b, 0) / w.length };
  };
  trace('eallmq', {
    title: 'Group wise quantisation: one scale per small group',
    sub: 'A row of 16 weights from a language model layer, sometimes with one outlier. Choose the group size and the bits. Each group gets its own scale, so the outlier only hurts its own group.',
    W: 660, H: 340,
    params: [
      { k: 'g', label: 'Group size', type: 'select', v: '4', num: true, opts: [['16', '16 (one scale for the row)'], ['8', '8'], ['4', '4']] },
      { k: 'bits', label: 'Bits per weight', type: 'select', v: '4', num: true, opts: [['4', '4 bits'], ['3', '3 bits']] },
      { k: 'out', label: 'Outlier weight', type: 'select', v: 'yes', opts: [['yes', 'Yes, one weight is 8 times bigger'], ['no', 'No outlier']] }
    ],
    tips: [
      { t: 'Groups of 4 with an outlier.', play: true },
      { t: 'One scale for the whole row.', set: { g: '16' }, play: true },
      { t: 'No outlier, one scale.', set: { g: '16', out: 'no' }, play: true }
    ],
    frames(p) {
      const r = rng(11), g = +p.g, qm = 2 ** (+p.bits - 1) - 1;
      const w = Array.from({ length: 16 }, () => +((r() - 0.5) * 0.5).toFixed(2));
      if (p.out === 'yes') w[5] = 2.1;
      const R = run(w, g, qm), one = run(w, 16, qm), bpw = +p.bits + 16 / g;
      const f = (k, say, o = {}) => ({ k, w, g, R, say, ...o });
      return [
        f(0, `16 weights in a row${p.out === 'yes' ? '. Weight 6 is an outlier, 2.1, while the rest stay under 0.25' : ', all small'}.`),
        f(1, `Split into ${16 / g} group${g === 16 ? '' : 's'} of ${g}. Symmetric ${p.bits} bit integers go from -${qm} to ${qm}.`),
        f(2, `Each group scale = its largest absolute value / ${qm}: ${R.groups.map(G => G.s.toFixed(4)).join(', ')}.`),
        f(3, `Integers: ${R.groups.map(G => G.q.join(' ')).join(' | ')}. A big scale turns small weights into 0.`),
        f(4, `Dequantised and compared. Mean absolute error ${R.mae.toFixed(4)}${g < 16 ? `, against ${one.mae.toFixed(4)} with one scale for the row` : ''}.`),
        f(5, `Cost: ${p.bits} bits + 16 bit scale / ${g} = ${bpw.toFixed(2)} bits per weight. Smaller groups mean less error but more bits for scales.`, { end: true, bpw })
      ];
    },
    paint(z, f) {
      const c = z.col, cw = 38.5, x0 = 16, cols = ['blue', 'purple', 'green', 'orange'];
      MLZ.box(z, 16, 6, z.W - 32, 28, `Group size ${f.g}, ${z.p.bits} bit integers`, { fill: CYP.tint(z, 'blue', 0.14), s: 13, b: true });
      if (f.k >= 1) f.R.groups.forEach((G, j) => MLZ.rr(z.g, x0 + G.i * cw - 2, 42, f.g * cw, 248, 8, { fill: CYP.tint(z, cols[j % 4], 0.1), stroke: c.line, w: 1 }));
      D.text(z.g, 'weights', x0 + 2, 58, { s: 11, b: true, c: c.ink2 });
      EAZ.cells(z, f.w, x0, 64, cw, 28, { fmt: v => v.toFixed(2), s: 10.5, hl: i => Math.abs(f.w[i]) > 1, hlc: 'red' });
      if (f.k >= 2) { D.text(z.g, 'scale per group', x0 + 2, 112, { s: 11, b: true, c: c.ink2 }); f.R.groups.forEach(G => D.text(z.g, 's=' + G.s.toFixed(3), x0 + G.i * cw + f.g * cw / 2 - 2, 132, { a: 'center', s: MLZ.fit(z.g, 's=' + G.s.toFixed(3), f.g * cw - 8, 11.5, { mono: true }), mono: true, c: c.ink })); }
      if (f.k >= 3) { D.text(z.g, 'integers', x0 + 2, 156, { s: 11, b: true, c: c.ink2 }); EAZ.cells(z, f.R.groups.flatMap(G => G.q), x0, 162, cw, 28, { s: 11, hl: i => f.R.groups[Math.floor(i / f.g)].q[i % f.g] === 0, hlc: 'orange' }); }
      if (f.k >= 4) {
        D.text(z.g, 'dequantised', x0 + 2, 208, { s: 11, b: true, c: c.ink2 }); EAZ.cells(z, f.R.xh, x0, 214, cw, 28, { fmt: v => v.toFixed(2), s: 10.5 });
        D.text(z.g, 'error', x0 + 2, 258, { s: 11, b: true, c: c.ink2 });
        f.R.err.forEach((e, i) => MLZ.rr(z.g, x0 + i * cw + 2, 264, cw - 8, Math.max(2, Math.min(20, e * 120)), 3, { fill: CYP.tint(z, 'red', 0.7) }));
      }
      if (f.k >= 5) MLZ.box(z, 16, 300, z.W - 32, 32, `${f.bpw.toFixed(2)} bits per weight, mean error ${f.R.mae.toFixed(4)}`, { fill: CYP.tint(z, 'orange', 0.24), s: 13.5, b: true });
    }
  });
})();

/* =====================================================================================================
   Compression 2.2  Pruning a weight matrix: unstructured, 2:4 and whole rows
   ===================================================================================================== */
(() => {
  const { trace, rng, D } = MLZ;
  trace('eaprune', {
    title: 'Prune a weight matrix three ways',
    sub: 'An 8 by 8 weight matrix. Choose the pruning pattern and the sparsity. The trace scores the weights, sets the least important to zero and tells you whether real hardware can run the result faster.',
    W: 660, H: 340,
    params: [
      { k: 'm', label: 'Pattern', type: 'select', v: 'un', opts: [['un', 'Unstructured (any weight)'], ['nm', '2:4 semi structured'], ['row', 'Structured (whole rows)']] },
      { k: 'sp', label: 'Sparsity (2:4 is always 50%)', type: 'range', v: 0.5, min: 0.125, max: 0.875, step: 0.125 },
      { k: 'seed', label: 'Random seed', type: 'range', v: 4, min: 1, max: 20, step: 1 }
    ],
    tips: [
      { t: 'Unstructured, half the weights.', play: true },
      { t: '2:4: two of every four in a row.', set: { m: 'nm' }, play: true },
      { t: 'Remove whole rows (output channels).', set: { m: 'row', sp: 0.375 }, play: true }
    ],
    frames(p) {
      const r = rng(p.seed), n = 8;
      const W = Array.from({ length: n }, (_, i) => Array.from({ length: n }, () => +(((r() - 0.5) * 2) * (0.4 + (i % 3) * 0.4)).toFixed(1)));
      const keep = W.map(row => row.map(() => true)), sp = p.m === 'nm' ? 0.5 : p.sp;
      let how;
      if (p.m === 'un') {
        const all = W.flat().map(Math.abs).sort((a, b) => a - b), th = all[Math.round(sp * 64) - 1];
        let cut = Math.round(sp * 64);
        W.forEach((row, i) => row.forEach((v, j) => { if (Math.abs(v) <= th && cut > 0) { keep[i][j] = false; cut--; } }));
        how = `Score = |w|. Every weight with |w| up to ${th.toFixed(1)} goes, wherever it is.`;
      } else if (p.m === 'nm') {
        W.forEach((row, i) => { for (let b = 0; b < n; b += 4) { const idx = [0, 1, 2, 3].map(t => b + t).sort((x, y) => Math.abs(row[x]) - Math.abs(row[y])); keep[i][idx[0]] = keep[i][idx[1]] = false; } });
        how = 'In each block of 4 neighbours in a row, the 2 smallest |w| go.';
      } else {
        const norm = W.map(row => Math.sqrt(row.reduce((a, v) => a + v * v, 0)));
        const order = norm.map((v, i) => i).sort((a, b) => norm[a] - norm[b]).slice(0, Math.round(sp * n));
        order.forEach(i => keep[i].fill(false));
        how = `Score = size (L2 norm) of each row. Rows ${order.map(i => i + 1).sort((a, b) => a - b).join(', ')} are the weakest.`;
      }
      let tot = 0, kept = 0, zeros = 0;
      W.forEach((row, i) => row.forEach((v, j) => { tot += v * v; if (keep[i][j]) kept += v * v; else zeros++; }));
      const speed = { un: 'Unstructured zeros are scattered. Dense hardware still multiplies them, so you need sparse kernels and usually above 70 to 90 percent sparsity to gain speed.', nm: '2:4 is the pattern NVIDIA Ampere and newer sparse tensor cores run at up to 2 times the speed.', row: `The matrix simply becomes ${8 - zeros / 8} by 8 and dense. Every chip runs it faster with no special support.` }[p.m];
      const f = (k, say, o = {}) => ({ k, W, keep, say, ...o });
      return [
        f(0, 'The 8 by 8 weights. Darker means bigger in size, blue positive, red negative.'),
        f(1, how),
        f(2, `${zeros} of 64 weights set to zero: sparsity ${(zeros / 64 * 100).toFixed(1)}%.`, { show: true }),
        f(3, `Energy kept (sum of squares of the surviving weights): ${(kept / tot * 100).toFixed(1)}%. Big weights carry most of it.`, { show: true, en: kept / tot }),
        f(4, speed + ' Then fine tune to win back accuracy.', { show: true, en: kept / tot, end: true })
      ];
    },
    paint(z, f) {
      const c = z.col, cs = 34, x0 = 16, y0 = 20;
      const M = Math.max(...f.W.flat().map(Math.abs));
      f.W.forEach((row, i) => row.forEach((v, j) => {
        const off = f.show && !f.keep[i][j], sel = f.k === 1 && !f.keep[i][j];
        MLZ.rr(z.g, x0 + j * cs, y0 + i * cs, cs - 3, cs - 3, 4, { fill: off ? c.surf : CYP.tint(z, v >= 0 ? 'blue' : 'red', 0.15 + 0.7 * Math.abs(v) / M), stroke: sel ? (c.red || '#dc2626') : c.line, w: sel ? 2.4 : 1, dash: off ? [3, 3] : undefined });
        D.text(z.g, off ? '0' : v.toFixed(1), x0 + j * cs + (cs - 3) / 2, y0 + i * cs + cs / 2 + 2, { a: 'center', s: 10, mono: true, c: off ? c.ink2 : c.ink });
      }));
      const nm = { un: 'Unstructured', nm: '2:4 semi structured', row: 'Structured rows' }[z.p.m];
      MLZ.box(z, 310, 20, 334, 30, nm, { fill: CYP.tint(z, 'blue', 0.14), s: 13, b: true });
      if (f.k >= 2) { const zeros = f.keep.flat().filter(k => !k).length; EAZ.meter(z, 310, 84, 334, 'Sparsity', zeros, 64, { txt: (zeros / 64 * 100).toFixed(1) + '%', col: CYP.tint(z, 'purple', 0.6) }); }
      if (f.k >= 3) EAZ.meter(z, 310, 138, 334, 'Energy kept', f.en, 1, { txt: (f.en * 100).toFixed(1) + '%' });
      if (f.k >= 4) EAZ.panel(z, 310, 176, 334, 120, 'Will it run faster?', { un: 'Only with sparse kernels and very high sparsity.', nm: 'Yes, up to 2 times on GPUs with sparse tensor cores.', row: 'Yes, on any chip: the matrix is smaller and dense.' }[z.p.m], z.p.m === 'un' ? 'orange' : 'green');
    }
  });
})();

/* =====================================================================================================
   Compression 2.3  Low rank: singular values, energy kept and the parameter count at rank r
   ===================================================================================================== */
(() => {
  const { trace, rng, D } = MLZ;
  const ortho = (r, rows, k) => {
    const Q = [];
    for (let j = 0; j < k; j++) {
      let v = Array.from({ length: rows }, () => r() - 0.5);
      Q.forEach(q => { const d = q.reduce((a, x, i) => a + x * v[i], 0); v = v.map((x, i) => x - d * q[i]); });
      const n = Math.sqrt(v.reduce((a, x) => a + x * x, 0)); Q.push(v.map(x => x / n));
    }
    return Q;
  };
  trace('ealowrank', {
    title: 'Low rank: keep the strongest directions of a weight matrix',
    sub: 'A 12 by 8 weight matrix whose singular values fall at the speed you choose. Pick the rank r to keep. The trace shows the energy kept, the rebuilt matrix and the parameter count of the two smaller layers.',
    W: 660, H: 340,
    params: [
      { k: 'dec', label: 'How fast the singular values fall', type: 'range', v: 0.5, min: 0.2, max: 0.95, step: 0.05 },
      { k: 'r', label: 'Rank r to keep', type: 'range', v: 2, min: 1, max: 8, step: 1 },
      { k: 'seed', label: 'Random seed', type: 'range', v: 2, min: 1, max: 20, step: 1 }
    ],
    tips: [
      { t: 'Fast falling values, rank 2.', play: true },
      { t: 'Slowly falling values: rank 2 is not enough.', set: { dec: 0.9 }, play: true },
      { t: 'Rank 5 saves nothing on such a small matrix.', set: { r: 5 }, play: true }
    ],
    frames(p) {
      const R = rng(p.seed), m = 12, n = 8, U = ortho(R, m, n), V = ortho(R, n, n);
      const sg = Array.from({ length: n }, (_, i) => 3 * p.dec ** i);
      const mat = r => Array.from({ length: m }, (_, i) => Array.from({ length: n }, (_, j) => { let s = 0; for (let k = 0; k < r; k++) s += sg[k] * U[k][i] * V[k][j]; return s; }));
      const A = mat(n), Ar = mat(p.r), tot = sg.reduce((a, s) => a + s * s, 0), E = sg.slice(0, p.r).reduce((a, s) => a + s * s, 0) / tot;
      const pr = p.r * (m + n), pd = m * n;
      const f = (k, say, o = {}) => ({ k, A, Ar, sg, E, pr, pd, say, ...o });
      return [
        f(0, 'The original 12 by 8 matrix: 96 numbers. Blue is positive, red negative.'),
        f(1, `Its singular values, biggest first: ${sg.map(s => s.toFixed(2)).join(', ')}.`),
        f(2, `Keep the first ${p.r}. They are the ${p.r} strongest directions.`),
        f(3, `Energy kept E(${p.r}) = ${(E * 100).toFixed(1)}%. The relative error of the rebuilt matrix is the square root of what is lost: ${(Math.sqrt(1 - E) * 100).toFixed(1)}%.`),
        f(4, `The rank ${p.r} matrix rebuilt from U, the kept values and V. Compare it with the original.`),
        f(5, `Parameters: ${p.r} x (12 + 8) = ${pr} instead of 12 x 8 = ${pd}. ${pr < pd ? `That saves ${((1 - pr / pd) * 100).toFixed(0)}%.` : 'No saving: the rank is above 96 / 20 = 4.8.'} On a 4096 by 4096 layer, rank 256 keeps only ${(256 * 8192 / 4096 / 4096 * 100).toFixed(1)}% of the parameters.`, { end: true })
      ];
    },
    paint(z, f) {
      const c = z.col, cs = 15, M = Math.max(...f.A.flat().map(Math.abs));
      const heat = (B, x0, y0, lab) => {
        D.text(z.g, lab, x0, y0 - 6, { s: 12, b: true, c: c.ink });
        B.forEach((row, i) => row.forEach((v, j) => MLZ.rr(z.g, x0 + j * cs, y0 + i * cs, cs - 1, cs - 1, 2, { fill: CYP.tint(z, v >= 0 ? 'blue' : 'red', Math.min(0.95, 0.05 + 0.9 * Math.abs(v) / M)) })));
      };
      heat(f.A, 16, 30, 'Original');
      if (f.k >= 4) heat(f.Ar, 160, 30, `Rank ${z.p.r}`);
      if (f.k >= 1) {
        const x0 = 320, bw = 38, base = 210, mx = f.sg[0];
        D.text(z.g, 'Singular values', x0, 24, { s: 12, b: true, c: c.ink });
        f.sg.forEach((s, i) => {
          const h = Math.max(2, s / mx * 170), on = f.k >= 2 && i < z.p.r;
          MLZ.rr(z.g, x0 + i * bw, base - h, bw - 8, h, 4, { fill: CYP.tint(z, on ? 'orange' : 'blue', on ? 0.85 : 0.4) });
          D.text(z.g, s.toFixed(2), x0 + i * bw + (bw - 8) / 2, base + 14, { a: 'center', s: 10, c: c.ink2 });
        });
      }
      if (f.k >= 3) EAZ.meter(z, 16, 254, z.W - 32, 'Energy kept', f.E, 1, { txt: (f.E * 100).toFixed(1) + '%' });
      if (f.k >= 5) EAZ.meter(z, 16, 306, z.W - 32, `Parameters at rank ${z.p.r} (red line: the full matrix)`, f.pr, Math.max(f.pr, f.pd) * 1.1, { txt: `${f.pr} of ${f.pd}`, limit: f.pd, bad: f.pr >= f.pd });
    }
  });
})();

/* =====================================================================================================
   ONNX and runtimes 1.1  Graph optimisation passes: fold constants, drop no-ops, fuse patterns
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const G = {
    cnn: ['Conv', 'BatchNorm', 'Relu', 'Dropout', 'Conv', 'BatchNorm', 'Relu', 'GlobalAvgPool', 'Flatten', 'Transpose (weight)', 'Gemm'],
    tf: ['ReduceMean', 'Sub', 'Pow', 'ReduceMean', 'Add', 'Sqrt', 'Div', 'Mul', 'Add', 'MatMul', 'Add', 'Div', 'Erf', 'Add', 'Mul', 'Mul', 'Identity']
  };
  const PASS = {
    cnn: [['basic', 'Constant folding', 'single', ['Transpose (weight)'], null, 'The Transpose only touches a weight, so it is computed once now and stored.'],
           ['basic', 'Remove no-ops', 'single', ['Dropout', 'Identity'], null, 'Dropout does nothing at inference time, so it is removed.'],
           ['basic', 'Fuse Conv + BatchNorm', 'seq', ['Conv', 'BatchNorm'], 'Conv', 'BatchNorm is folded into the Conv weights and bias.'],
           ['extended', 'Fuse Conv + Relu', 'seq', ['Conv', 'Relu'], 'Conv+Relu', 'The Relu is applied inside the Conv kernel, saving one trip through memory.']],
    tf: [['basic', 'Remove no-ops', 'single', ['Identity'], null, 'Identity copies its input, so it is removed.'],
         ['basic', 'Fuse MatMul + Add', 'seq', ['MatMul', 'Add'], 'Gemm', 'A matrix multiply followed by adding a bias becomes one Gemm.'],
         ['extended', 'Fuse layer norm', 'seq', ['ReduceMean', 'Sub', 'Pow', 'ReduceMean', 'Add', 'Sqrt', 'Div', 'Mul', 'Add'], 'LayerNorm', 'Nine small nodes that compute layer normalisation become one LayerNormalization kernel.'],
         ['extended', 'Fuse GELU', 'seq', ['Div', 'Erf', 'Add', 'Mul', 'Mul'], 'Gelu', 'Five nodes of the GELU formula become one Gelu kernel.']]
  };
  function find(list, kind, pat) {
    const hit = [];
    if (kind === 'single') list.forEach((n, i) => { if (pat.includes(n)) hit.push([i]); });
    else for (let i = 0; i + pat.length <= list.length; i++) if (pat.every((p, k) => list[i + k] === p) && !hit.some(h => h.includes(i))) { hit.push(pat.map((_, k) => i + k)); i += pat.length - 1; }
    return hit;
  }
  trace('eagraph', {
    title: 'Watch a runtime shrink a graph before it runs',
    sub: 'Choose a small network and an optimisation level. Each pass first marks the nodes it will change, then rewrites them. Fewer nodes means fewer trips through memory.',
    W: 660, H: 340,
    params: [
      { k: 'm', label: 'Network', type: 'select', v: 'cnn', opts: [['cnn', 'A small CNN block'], ['tf', 'A transformer layer norm, linear and GELU']] },
      { k: 'lv', label: 'Optimisation level', type: 'select', v: 'extended', opts: [['basic', 'Basic'], ['extended', 'Extended (includes basic)']] }
    ],
    tips: [
      { t: 'The CNN at the extended level.', play: true },
      { t: 'The transformer at the basic level.', set: { m: 'tf', lv: 'basic' }, play: true },
      { t: 'The transformer at the extended level.', set: { m: 'tf', lv: 'extended' }, play: true }
    ],
    frames(p) {
      let list = G[p.m].slice();
      const n0 = list.length, fr = [{ list: list.slice(), mark: [], say: `The exported graph has ${n0} nodes.`, pass: 'As exported' }];
      PASS[p.m].filter(q => p.lv === 'extended' || q[0] === 'basic').forEach(([lv, name, kind, pat, to, why]) => {
        const hits = find(list, kind, pat);
        if (!hits.length) return;
        fr.push({ list: list.slice(), mark: hits.flat(), say: `${name} (${lv}): ${hits.length} match${hits.length > 1 ? 'es' : ''}. ${why}`, pass: name });
        const drop = new Set(hits.flat());
        const out = [];
        list.forEach((n, i) => { const h = hits.find(x => x[0] === i); if (h && to) out.push(to); else if (!drop.has(i)) out.push(n); });
        list = out;
        fr.push({ list: list.slice(), mark: [], fresh: to, say: `After ${name.toLowerCase()}: ${list.length} nodes.`, pass: name });
      });
      const last = fr[fr.length - 1];
      last.end = true;
      last.say += ` From ${n0} to ${list.length} nodes, and the answers stay the same.`;
      return fr;
    },
    paint(z, f) {
      const c = z.col, cols = 5, w = 120, h = 34, gx = 6, gy = 12;
      MLZ.box(z, 16, 8, z.W - 32, 30, `${f.pass}: ${f.list.length} nodes`, { fill: CYP.tint(z, 'blue', 0.14), s: 13, b: true });
      f.list.forEach((n, i) => {
        const r = Math.floor(i / cols), cc = i % cols, x = 16 + cc * (w + gx), y = 54 + r * (h + gy);
        const mk = f.mark.includes(i), nw = f.fresh && n === f.fresh;
        MLZ.rr(z.g, x, y, w, h, 8, { fill: mk ? CYP.tint(z, 'red', 0.3) : nw ? CYP.tint(z, 'green', 0.3) : c.surf, stroke: mk ? (c.red || '#dc2626') : c.line, w: mk ? 2 : 1.1 });
        D.text(z.g, n, x + w / 2, y + h / 2 + 4, { a: 'center', s: MLZ.fit(z.g, n, w - 10, 12, { b: true }), b: true, c: c.ink });
        if (cc < cols - 1 && i < f.list.length - 1) D.arrow(z.g, x + w, y + h / 2, x + w + gx, y + h / 2, c.line, 1.2);
      });
      const n0 = G[z.p.m].length;
      EAZ.meter(z, 16, 314, z.W - 32, 'Nodes left (red line: as exported)', f.list.length, n0 * 1.05, { txt: `${f.list.length} of ${n0}`, limit: n0, col: CYP.tint(z, 'green', 0.7) });
    }
  });
})();

/* =====================================================================================================
   ONNX and runtimes 1.2  Execution providers: how a graph is split between an accelerator and the CPU
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const NODES = ['Conv', 'Relu', 'Conv', 'Resize', 'Conv', 'Relu', 'MatMul', 'Softmax', 'TopK', 'NonMaxSuppression'];
  const EP = {
    big: ['An NPU provider with many operators', ['Conv', 'Relu', 'Resize', 'MatMul', 'Softmax', 'TopK']],
    small: ['An older NPU with few operators', ['Conv', 'Relu', 'MatMul']],
    cpu: ['CPU only', []]
  };
  trace('eaep', {
    title: 'Who runs which node? Partitioning a graph between providers',
    sub: 'A detection model with 10 nodes. Pick a provider and whether to move the last step out of the model into app code. The trace assigns nodes, finds the pieces and adds up an example cost: 0.5 ms per node on the accelerator, 2 ms on the CPU, 1 ms per copy between them.',
    W: 660, H: 340,
    params: [
      { k: 'ep', label: 'Accelerator provider', type: 'select', v: 'small', opts: Object.entries(EP).map(([k, v]) => [k, v[0]]) },
      { k: 'cut', label: 'NonMaxSuppression', type: 'select', v: 'in', opts: [['in', 'Inside the model'], ['out', 'Moved to app code after the model']] }
    ],
    tips: [
      { t: 'An older NPU: the graph is cut into many pieces.', play: true },
      { t: 'A richer NPU provider.', set: { ep: 'big' }, play: true },
      { t: 'The richer NPU, with the last step moved out.', set: { ep: 'big', cut: 'out' }, play: true }
    ],
    frames(p) {
      const nodes = p.cut === 'out' ? NODES.slice(0, -1) : NODES.slice();
      const sup = EP[p.ep][1], on = nodes.map(n => sup.includes(n) ? 'acc' : 'cpu');
      const pieces = []; on.forEach((o, i) => { if (!i || o !== on[i - 1]) pieces.push([o, i, i]); else pieces[pieces.length - 1][2] = i; });
      const sw = pieces.length - 1, acc = on.filter(o => o === 'acc').length, cpu = on.length - acc;
      const t = acc * 0.5 + cpu * 2 + sw, tcpu = nodes.length * 2;
      const f = (k, say, o = {}) => ({ k, nodes, on, pieces, sw, t, tcpu, say, ...o });
      return [
        f(0, `${nodes.length} nodes in order. The providers are asked in order: ${p.ep === 'cpu' ? 'only the CPU' : 'the accelerator first, then the CPU'}.`),
        f(1, p.ep === 'cpu' ? 'Every node goes to the CPU provider.' : `The accelerator takes ${acc} nodes it supports. The CPU catches the other ${cpu}.`),
        f(2, `That makes ${pieces.length} piece${pieces.length > 1 ? 's' : ''} and ${sw} switch${sw === 1 ? '' : 'es'}, and each switch copies a tensor between memories.`),
        f(3, `Example cost: ${acc} x 0.5 + ${cpu} x 2 + ${sw} x 1 = ${t.toFixed(1)} ms, against ${tcpu} ms on the CPU alone.${p.cut === 'out' ? ' The app then runs NonMaxSuppression itself on a few boxes.' : ''}`, { end: true })
      ];
    },
    paint(z, f) {
      const c = z.col, n = f.nodes.length, gap = 6, w = (z.W - 32 - gap * (n - 1)) / n, y = 70;
      MLZ.box(z, 16, 8, z.W - 32, 30, EP[z.p.ep][0], { fill: CYP.tint(z, 'blue', 0.14), s: 13, b: true });
      f.nodes.forEach((nm, i) => {
        const x = 16 + i * (w + gap), who = f.k >= 1 ? f.on[i] : '';
        MLZ.rr(z.g, x, y, w, 56, 8, { fill: who === 'acc' ? CYP.tint(z, 'green', 0.35) : who === 'cpu' ? CYP.tint(z, 'orange', 0.35) : c.surf, stroke: c.line, w: 1.1 });
        const lines = nm === 'NonMaxSuppression' ? ['NonMax', 'Suppr.'] : [nm];
        lines.forEach((ln, k) => D.text(z.g, ln, x + w / 2, y + 26 + k * 14 - (lines.length - 1) * 7, { a: 'center', s: MLZ.fit(z.g, ln, w - 6, 11.5, { b: true }), b: true, c: c.ink }));
        if (f.k >= 1) D.text(z.g, who === 'acc' ? 'ACC' : 'CPU', x + w / 2, y + 74, { a: 'center', s: 11, b: true, c: c.ink2 });
      });
      if (f.k >= 2) f.pieces.forEach(([o, a, b], j) => {
        const x0 = 16 + a * (w + gap), x1 = 16 + b * (w + gap) + w;
        MLZ.rr(z.g, x0, y + 86, x1 - x0, 22, 6, { fill: CYP.tint(z, o === 'acc' ? 'green' : 'orange', 0.6) });
        D.text(z.g, `piece ${j + 1}`, (x0 + x1) / 2, y + 101, { a: 'center', s: MLZ.fit(z.g, `piece ${j + 1}`, x1 - x0 - 4, 11, { b: true }), b: true, c: c.ink });
        if (j) D.text(z.g, 'copy', x0 - gap / 2, y + 124, { a: 'center', s: 10, c: c.red || '#dc2626' });
      });
      if (f.k >= 3) {
        const mx = Math.max(f.t, f.tcpu) * 1.1;
        EAZ.meter(z, 16, 248, z.W - 32, 'With this split (example cost)', f.t, mx, { txt: f.t.toFixed(1) + ' ms', col: CYP.tint(z, f.t < f.tcpu ? 'green' : 'red', 0.65) });
        EAZ.meter(z, 16, 298, z.W - 32, 'CPU alone', f.tcpu, mx, { txt: f.tcpu + ' ms', col: CYP.tint(z, 'orange', 0.6) });
      }
    }
  });
})();

/* =====================================================================================================
   ONNX and runtimes 2.1  QDQ: from a float graph with Q and DQ marks to a fused integer kernel
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { stages } = EAZ;
  trace('eaqdq', {
    title: 'How a runtime turns QDQ marks into an integer kernel',
    sub: 'Type an input value and a scale. The trace quantises and dequantises it as the Q and DQ nodes would, then shows what the runtime does with the pattern on a provider that has an int8 Conv and on one that does not.',
    W: 660, H: 340,
    params: [
      { k: 'x', label: 'Input value x', type: 'range', v: 0.7, min: -2, max: 2, step: 0.01 },
      { k: 's', label: 'Scale s (zero point 0, int8)', type: 'select', v: '0.02', num: true, opts: [['0.02', '0.02'], ['0.05', '0.05'], ['0.1', '0.1']] },
      { k: 'ep', label: 'Provider', type: 'select', v: 'int8', opts: [['int8', 'Has an int8 Conv kernel'], ['none', 'Has no int8 Conv kernel']] }
    ],
    tips: [
      { t: 'A provider with int8 kernels.', play: true },
      { t: 'A provider without them.', set: { ep: 'none' }, play: true },
      { t: 'A value outside the int8 range at scale 0.01 to 0.02.', set: { x: 2 }, play: true }
    ],
    frames(p) {
      const s = +p.s, q = Math.max(-128, Math.min(127, Math.round(p.x / s))), xh = q * s;
      const f = (k, say, o = {}) => ({ k, q, xh, say, ...o });
      const fused = p.ep === 'int8';
      return [
        f(0, 'The float graph: input, Conv, Relu, output. Everything is float32.'),
        f(1, 'The quantiser adds QuantizeLinear (Q) and DequantizeLinear (DQ) around the Conv input, its weight and its output.'),
        f(2, `Q: round(${p.x} / ${s}) = ${q}${Math.abs(p.x / s) > 127.5 ? ', clipped to the int8 range' : ''}. DQ: ${q} x ${s} = ${xh.toFixed(3)}. Without fusion the Conv still sees a float, now on the grid.`),
        f(3, fused ? 'The provider spots the pattern DQ, Conv, Q and replaces it with one integer Conv. Values stay int8 between the layers.' : 'The provider has no int8 Conv, so it runs DQ, a float Conv and Q one after another.'),
        f(4, fused ? 'Result: an int8 kernel, about 4 times less memory traffic than float32, and Relu merged into it.' : 'Result: the same float work as before plus the Q and DQ steps, so it can be slower than the plain float model. Check which provider you got.', { end: true, fused })
      ];
    },
    paint(z, f) {
      const st = f.k >= 3 ? (f.fused ? ['ok', 'ok', 'ok'] : ['warn', 'hit', 'warn']) : [];
      MLZ.box(z, 16, 8, z.W - 32, 30, z.p.ep === 'int8' ? 'Provider with int8 kernels' : 'Provider without int8 kernels', { fill: CYP.tint(z, 'blue', 0.14), s: 13, b: true });
      stages(z, ['input', 'Conv', 'Relu', 'output'], 52, f.k === 0 ? ['', 'cur', 'cur', ''] : []);
      if (f.k >= 1) stages(z, ['Q', 'DQ', 'Conv\n(float)', 'Q', 'DQ'], 132, f.k === 2 ? ['cur', 'cur', '', '', ''] : []);
      if (f.k >= 3) stages(z, f.fused ? ['int8 in', 'QLinearConv\n+ Relu', 'int8 out'] : ['DQ', 'float Conv', 'Q'], 212, st);
      if (f.k >= 2) MLZ.box(z, 16, 290, z.W - 32, 34, `x = ${z.p.x} becomes q = ${f.q}, and DQ gives ${f.xh.toFixed(3)}`, { fill: CYP.tint(z, 'orange', 0.2), s: 13.5, b: true, mono: true });
    }
  });
})();

/* =====================================================================================================
   ONNX and runtimes 2.2  The browser AI stack: download, cache, backend and hardware
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { stages } = EAZ;
  const HW = { wasm: ['WebAssembly', 'CPU (SIMD)'], webgpu: ['WebGPU', 'GPU'], webnn: ['WebNN', 'OS AI stack: CPU, GPU or NPU'] };
  trace('eawebstack', {
    title: 'What happens when a page runs a model',
    sub: 'Choose the model size, the connection, the backend and whether the visitor came before. The trace walks from the page down to the hardware and works out the download wait. The runtime itself is counted as about 15 MB.',
    W: 660, H: 340,
    params: [
      { k: 'mb', label: 'Model size (MB)', type: 'select', v: '14', num: true, opts: [['0.01', '0.01 (the digits demo)'], ['14', '14 (small vision model)'], ['120', '120'], ['700', '700 (1B language model, 4 bit)']] },
      { k: 'mbps', label: 'Connection (Mbit/s)', type: 'range', v: 20, min: 2, max: 500, step: 2 },
      { k: 'be', label: 'Backend', type: 'select', v: 'wasm', opts: Object.entries(HW).map(([k, v]) => [k, v[0]]) },
      { k: 'seen', label: 'Visitor', type: 'select', v: 'new', opts: [['new', 'First visit'], ['back', 'Came back (files cached)']] }
    ],
    tips: [
      { t: 'A small vision model, first visit.', play: true },
      { t: 'A language model on WebGPU, first visit.', set: { mb: '700', be: 'webgpu' }, play: true },
      { t: 'The same visitor comes back.', set: { mb: '700', be: 'webgpu', seen: 'back' }, play: true }
    ],
    frames(p) {
      const tot = p.mb + 15, dl = p.seen === 'new' ? tot * 8 / p.mbps : 0;
      const H = HW[p.be];
      const f = (k, say, o = {}) => ({ k, dl, tot, say, ...o });
      return [
        f(0, 'The page asks for the runtime and the model file.'),
        f(1, p.seen === 'new' ? `Download ${tot.toFixed(2)} MB at ${p.mbps} Mbit/s: ${tot.toFixed(2)} x 8 / ${p.mbps} = ${dl.toFixed(1)} s.` : 'Both files come from the Cache API on the device: no network wait.'),
        f(2, `The session is created on ${H[0]}. ${p.be === 'webgpu' ? 'Shaders are compiled for this GPU on the first run.' : p.be === 'webnn' ? 'The graph is handed to the operating system, which plans it for its hardware.' : 'The WebAssembly code is compiled once.'}`),
        f(3, `Each run goes from JavaScript through ONNX Runtime Web to ${H[1]}. Your inputs never leave the device.`),
        f(4, dl > 10 ? `A ${dl.toFixed(0)} s wait needs a progress bar and a cache, or a smaller, more quantised model.` : 'The wait is short. Cache the files anyway so the next visit starts at once.', { end: true })
      ];
    },
    paint(z, f) {
      const H = HW[z.p.be];
      const st = ['', '', '', ''];
      if (f.k >= 1) st[0] = 'ok';
      if (f.k >= 2) st[1] = st[2] = 'cur';
      if (f.k >= 3) st[3] = 'cur';
      stages(z, ['Web page\n(JavaScript)', 'ONNX Runtime\nWeb', H[0], H[1]], 12, st, { h: 64 });
      if (f.k >= 1) EAZ.meter(z, 16, 120, z.W - 32, z.p.seen === 'new' ? 'Download wait on the first visit (red line: 10 s)' : 'Download wait (cached)', f.dl, Math.max(12, f.dl * 1.1), { txt: f.dl.toFixed(1) + ' s', limit: 10, bad: f.dl > 10 });
      if (f.k >= 2) EAZ.panel(z, 16, 160, 300, 120, 'Start up', z.p.be === 'webgpu' ? 'First run compiles shaders. Warm up before timing.' : z.p.be === 'webnn' ? 'WebNN is new. Check support and keep a Wasm fallback.' : 'Works on every device. Threads need cross origin isolation.', 'blue');
      if (f.k >= 3) EAZ.panel(z, 330, 160, 314, 120, 'Privacy', 'The picture, voice or text stays on this device. Only the model files were downloaded.', 'green');
    }
  });
})();

/* =====================================================================================================
   ONNX and runtimes 2.3  From framework to hardware: a first guess at the runtime path
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { stages } = EAZ;
  const PATH = {
    'android,vision': ['LiteRT (.tflite)', 'GPU or NPU delegate', 'Or ExecuTorch with the QNN backend, or ONNX Runtime with QNN.'],
    'android,llm': ['LiteRT-LM or llama.cpp', 'GPU or CPU', 'Gemma class models at 4 bits are the usual choice.'],
    'ios,vision': ['Core ML (.mlpackage)', 'Neural Engine', 'Or ExecuTorch with the Core ML backend.'],
    'ios,llm': ['Core ML, llama.cpp or MLC LLM', 'GPU and Neural Engine', 'Apple’s own on device model is another option for apps.'],
    'pc,vision': ['ONNX Runtime / Windows ML', 'NPU, GPU or CPU', 'OpenVINO on Intel machines.'],
    'pc,llm': ['llama.cpp or ONNX Runtime GenAI', 'GPU or NPU', 'GGUF or ONNX with MatMulNBits weights.'],
    'jetson,vision': ['TensorRT engine', 'NVIDIA GPU', 'Build the engine on the same Jetson and version.'],
    'jetson,llm': ['TensorRT-LLM or llama.cpp', 'NVIDIA GPU', 'Watch memory: the GPU shares it with the CPU.'],
    'browser,vision': ['ONNX Runtime Web', 'WebGPU or Wasm', 'Cache the model file.'],
    'browser,llm': ['Transformers.js or WebLLM', 'WebGPU', 'Downloads of hundreds of MB: show progress.'],
    'mcu,vision': ['LiteRT for Microcontrollers', 'Arm Cortex-M or Ethos-U NPU', 'Or ExecuTorch with Arm Ethos-U. int8 only, kilobytes of RAM.'],
    'mcu,llm': ['Not realistic', 'none', 'Language models need far more memory than a microcontroller has. Use a small classifier instead.']
  };
  trace('earuntime', {
    title: 'From your framework to the chip: pick a runtime path',
    sub: 'Choose where the model must run, what kind of model it is and which framework trained it. The trace builds the usual path and the format at each step. Treat it as a first guess to check by measuring.',
    W: 660, H: 340,
    params: [
      { k: 't', label: 'Target', type: 'select', v: 'android', opts: [['android', 'Android phone'], ['ios', 'iPhone or iPad'], ['pc', 'Windows or Linux PC'], ['jetson', 'NVIDIA Jetson'], ['browser', 'Web browser'], ['mcu', 'Microcontroller']] },
      { k: 'm', label: 'Model', type: 'select', v: 'vision', opts: [['vision', 'Vision or audio model'], ['llm', 'Language model']] },
      { k: 'fw', label: 'Trained in', type: 'select', v: 'pytorch', opts: [['pytorch', 'PyTorch'], ['tf', 'TensorFlow or Keras']] }
    ],
    tips: [
      { t: 'A PyTorch vision model on Android.', play: true },
      { t: 'A language model on a PC.', set: { t: 'pc', m: 'llm' }, play: true },
      { t: 'A vision model on a microcontroller.', set: { t: 'mcu' }, play: true }
    ],
    frames(p) {
      const P = PATH[p.t + ',' + p.m], fw = p.fw === 'pytorch' ? 'PyTorch' : 'TensorFlow';
      const ex = P[0].startsWith('ONNX') || P[0].startsWith('TensorRT') ? 'ONNX file' : P[0].startsWith('ExecuTorch') ? '.pte' : P[0].startsWith('Core ML') ? 'coremltools' : P[0].startsWith('LiteRT') ? (fw === 'PyTorch' ? 'convert to .tflite' : 'TFLite converter') : P[0].includes('llama') ? 'GGUF' : 'export';
      const f = (k, say, o = {}) => ({ k, P, fw, ex, say, ...o });
      return [
        f(0, `Start: a ${p.m === 'llm' ? 'language' : 'vision or audio'} model trained in ${fw}.`),
        f(1, `Export step: ${ex}.`),
        f(2, `Runtime: ${P[0]}.`),
        f(3, `Hardware: ${P[1]}.`),
        f(4, `${P[2]} Then check the answers match the original model and measure on the slowest real device.`, { end: true })
      ];
    },
    paint(z, f) {
      const st = [0, 1, 2, 3].map(i => i < f.k ? 'ok' : i === f.k ? 'cur' : '');
      if (f.P[0] === 'Not realistic' && f.k >= 2) st[2] = st[3] = 'hit';
      stages(z, [f.fw, f.k >= 1 ? f.ex : '?', f.k >= 2 ? f.P[0] : '?', f.k >= 3 ? f.P[1] : '?'], 30, st, { h: 70 });
      if (f.k >= 4) EAZ.panel(z, 16, 130, z.W - 32, 110, 'Notes', f.P[2], f.P[0] === 'Not realistic' ? 'red' : 'green');
      if (f.k >= 4) EAZ.panel(z, 16, 254, z.W - 32, 70, 'Before you commit', 'Convert, compare outputs, measure latency, memory and energy on real devices.', 'blue');
    }
  });
})();

/* =====================================================================================================
   Deploying on devices 1.1  A camera frame from sensor to screen against the frame budget
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const MODEL = { cpu32: ['float32 on the CPU', 42], cpu8: ['int8 on the CPU', 16], gpu16: ['float16 on the GPU', 9], npu8: ['int8 on the NPU', 4.5] };
  trace('eamobile', {
    title: 'One camera frame from sensor to screen',
    sub: 'Choose where the model runs, the frame rate and where the resize happens. The trace adds every step of the frame and compares it with the budget. Times are example values for a mid range phone, so measure your own.',
    W: 660, H: 340,
    params: [
      { k: 'm', label: 'Model', type: 'select', v: 'cpu8', opts: Object.entries(MODEL).map(([k, v]) => [k, `${v[0]} (${v[1]} ms)`]) },
      { k: 'fps', label: 'Target frames per second', type: 'select', v: '30', num: true, opts: [['15', '15'], ['30', '30'], ['60', '60']] },
      { k: 'pre', label: 'Resize and normalise on', type: 'select', v: 'cpu', opts: [['cpu', 'The CPU (6 ms)'], ['gpu', 'The GPU (1.5 ms)']] }
    ],
    tips: [
      { t: 'int8 on the CPU at 30 fps.', play: true },
      { t: 'float32 on the CPU: far too slow.', set: { m: 'cpu32' }, play: true },
      { t: 'NPU and GPU resize at 60 fps.', set: { m: 'npu8', fps: '60', pre: 'gpu' }, play: true }
    ],
    frames(p) {
      const steps = [['Camera frame', 1], ['Resize and normalise', p.pre === 'cpu' ? 6 : 1.5], ['Model: ' + MODEL[p.m][0], MODEL[p.m][1]], ['Decode outputs', 2], ['Draw on screen', 4]];
      const B = 1000 / p.fps;
      let acc = 0;
      const fr = steps.map(([n, ms], i) => { acc += ms; return { i, steps, acc, B, say: `${n}: ${ms} ms. Running total ${acc.toFixed(1)} ms of a ${B.toFixed(1)} ms budget.` }; });
      const ok = acc <= B;
      fr.push({ i: 5, steps, acc, B, end: true, ok, say: ok ? `Total ${acc.toFixed(1)} ms fits in ${B.toFixed(1)} ms, with ${(B - acc).toFixed(1)} ms to spare for the rest of the app.` : `Total ${acc.toFixed(1)} ms misses the ${B.toFixed(1)} ms budget. The app can only reach ${(1000 / acc).toFixed(0)} frames per second, or must skip frames.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, x0 = 16, w = z.W - 32, sc = w / Math.max(f.B, f.acc) * 0.95, cols = ['blue', 'purple', 'orange', 'green', 'blue'];
      MLZ.box(z, 16, 8, z.W - 32, 30, `${MODEL[z.p.m][0]} at ${z.p.fps} frames per second`, { fill: CYP.tint(z, 'blue', 0.14), s: 13, b: true });
      let x = x0;
      f.steps.forEach(([n, ms], i) => {
        if (i > f.i) return;
        const ww = ms * sc;
        MLZ.rr(z.g, x, 80, Math.max(3, ww - 2), 44, 5, { fill: CYP.tint(z, cols[i], i === f.i ? 0.8 : 0.5) });
        D.text(z.g, n.replace('Model: ', ''), 16, 160 + i * 22, { s: 12, b: i === f.i, c: c.ink });
        D.text(z.g, ms + ' ms', 330, 160 + i * 22, { s: 12, mono: true, c: c.ink2 });
        MLZ.rr(z.g, 400, 150 + i * 22, 14, 14, 3, { fill: CYP.tint(z, cols[i], 0.6) });
        x += ww;
      });
      const bx = x0 + f.B * sc;
      D.line(z.g, bx, 66, bx, 136, c.red || '#dc2626', 2.2, [5, 4]);
      D.text(z.g, `budget ${f.B.toFixed(1)} ms`, Math.min(bx, z.W - 70), 60, { a: 'center', s: 11.5, b: true, c: c.red || '#dc2626' });
      if (f.end) MLZ.box(z, 16, 288, z.W - 32, 36, f.ok ? `Fits: ${f.acc.toFixed(1)} of ${f.B.toFixed(1)} ms` : `Misses: ${f.acc.toFixed(1)} ms, about ${(1000 / f.acc).toFixed(0)} fps`, { fill: CYP.tint(z, f.ok ? 'green' : 'red', 0.25), s: 14, b: true });
    }
  });
})();

/* =====================================================================================================
   Deploying on devices 1.2  A local chat reply: prefill, then token by token decode, and the KV cache
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const DEV = { phone: ['Flagship phone', 60, 10], laptop: ['Laptop', 120, 30], mac: ['Mac with fast unified memory', 400, 30] };
  trace('eallmrun', {
    title: 'A local chat reply: read the prompt, then write token by token',
    sub: 'Choose a model size, bits per weight, prompt length and device. The trace estimates prefill from compute, decode from memory bandwidth, and shows the KV cache growing. These are upper limit estimates, real engines are slower.',
    W: 660, H: 340,
    params: [
      { k: 'b', label: 'Parameters (billions)', type: 'select', v: '4', num: true, opts: [['1', '1'], ['4', '4'], ['8', '8']] },
      { k: 'bpw', label: 'Bits per weight', type: 'select', v: '4.89', num: true, opts: [['16', '16 (F16)'], ['8.5', '8.5 (Q8_0)'], ['4.89', '4.89 (Q4_K_M)']] },
      { k: 'pt', label: 'Prompt tokens', type: 'range', v: 500, min: 50, max: 4000, step: 50 },
      { k: 'd', label: 'Device', type: 'select', v: 'laptop', opts: Object.entries(DEV).map(([k, v]) => [k, `${v[0]} (${v[1]} GB/s, ${v[2]} TOPS)`]) }
    ],
    tips: [
      { t: 'A 4B model at Q4_K_M on a laptop.', play: true },
      { t: 'The same model in F16: twice slower or worse.', set: { bpw: '16' }, play: true },
      { t: 'An 8B model on a Mac.', set: { b: '8', d: 'mac' }, play: true }
    ],
    frames(p) {
      const D0 = DEV[p.d], wgb = p.b * p.bpw / 8, tps = D0[1] / wgb, pre = 2 * p.b * 1e9 * p.pt / (D0[2] * 1e12);
      const layers = p.b <= 1 ? 16 : p.b <= 4 ? 34 : 32, kvTok = 2 * layers * 8 * 128 * 2, out = 200;
      const f = (k, say, o = {}) => ({ k, wgb, tps, pre, kv0: kvTok * p.pt / 1e9, kv1: kvTok * (p.pt + out) / 1e9, say, ...o });
      return [
        f(0, `${p.b}B parameters at ${p.bpw} bits: weights ${wgb.toFixed(2)} GB.`),
        f(1, `Prefill: ${p.pt} prompt tokens need about 2 x ${p.b}e9 x ${p.pt} operations. At ${D0[2]} TOPS that is at least ${pre.toFixed(2)} s before the first word.`),
        f(2, `The KV cache now holds ${p.pt} tokens: about ${(kvTok * p.pt / 1e9).toFixed(2)} GB.`),
        f(3, `Decode: each new token reads all ${wgb.toFixed(2)} GB. ${D0[1]} / ${wgb.toFixed(2)} = at most ${tps.toFixed(1)} tokens per second.`),
        f(4, `A 200 token answer takes at least ${(out / tps).toFixed(1)} s and grows the cache to ${(kvTok * (p.pt + out) / 1e9).toFixed(2)} GB.`, { end: true })
      ];
    },
    paint(z, f) {
      const c = z.col;
      MLZ.box(z, 16, 8, z.W - 32, 30, `${z.p.b}B at ${z.p.bpw} bits on a ${DEV[z.p.d][0]}`, { fill: CYP.tint(z, 'blue', 0.14), s: 13, b: true });
      EAZ.meter(z, 16, 70, z.W - 32, 'Weights read for every token', f.wgb, 17, { txt: f.wgb.toFixed(2) + ' GB', col: CYP.tint(z, 'blue', 0.6) });
      if (f.k >= 1) EAZ.meter(z, 16, 120, z.W - 32, 'Prefill time (compute bound)', f.pre, Math.max(1, f.pre * 1.2), { txt: f.pre.toFixed(2) + ' s', col: CYP.tint(z, 'purple', 0.6) });
      if (f.k >= 2) EAZ.meter(z, 16, 170, z.W - 32, 'KV cache', f.k >= 4 ? f.kv1 : f.kv0, Math.max(0.5, f.kv1 * 1.2), { txt: (f.k >= 4 ? f.kv1 : f.kv0).toFixed(2) + ' GB', col: CYP.tint(z, 'orange', 0.6) });
      if (f.k >= 3) {
        D.text(z.g, 'Decode: one token at a time', 16, 215, { s: 12, b: true, c: c.ink });
        const n = Math.min(24, Math.max(1, Math.round(f.tps / 2)));
        for (let i = 0; i < n; i++) MLZ.rr(z.g, 16 + i * 26, 224, 22, 22, 4, { fill: CYP.tint(z, 'green', 0.4 + 0.5 * (i / n)) });
        D.text(z.g, `${f.tps.toFixed(1)} tokens/s (one square = 2 tokens in one second)`, 16, 266, { s: 11.5, c: c.ink2 });
      }
      if (f.k >= 4) MLZ.box(z, 16, 284, z.W - 32, 36, `200 tokens in about ${(200 / f.tps).toFixed(1)} s after ${f.pre.toFixed(2)} s of prefill`, { fill: CYP.tint(z, 'orange', 0.22), s: 13.5, b: true });
    }
  });
})();

/* =====================================================================================================
   Deploying on devices 2.1  A microcontroller memory map: flash for code and weights, RAM for the arena
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const BOARD = { nano: ['Arduino Nano 33 BLE Sense', 1024, 256], esp: ['ESP32-S3 (no PSRAM)', 8192, 512], small: ['A small Cortex-M0+ board', 256, 32] };
  trace('eatiny', {
    title: 'Does the model fit on the microcontroller?',
    sub: 'Choose a board, the model size and its peak activation memory. The trace fills flash with firmware and weights, and RAM with the stack, buffers and tensor arena, then says whether it fits.',
    W: 660, H: 340,
    params: [
      { k: 'b', label: 'Board', type: 'select', v: 'nano', opts: Object.entries(BOARD).map(([k, v]) => [k, `${v[0]} (${v[1]} KB flash, ${v[2]} KB RAM)`]) },
      { k: 'w', label: 'Model weights (KB, int8)', type: 'range', v: 60, min: 10, max: 900, step: 10 },
      { k: 'act', label: 'Peak activations (KB)', type: 'range', v: 16, min: 2, max: 400, step: 2 },
      { k: 'fmt', label: 'Number format', type: 'select', v: 'int8', opts: [['int8', 'int8'], ['f32', 'float32 (4 times bigger)']] }
    ],
    tips: [
      { t: 'A keyword spotting model on the Nano.', play: true },
      { t: 'The same model in float32.', set: { fmt: 'f32' }, play: true },
      { t: 'A small vision model on a tiny board.', set: { b: 'small', w: 250, act: 96 }, play: true }
    ],
    frames(p) {
      const B = BOARD[p.b], m = p.fmt === 'f32' ? 4 : 1, fw = 120, wt = p.w * m, stack = 8, buf = 12, arena = Math.ceil(p.act * m * 1.2);
      const flash = fw + wt, ram = stack + buf + arena;
      const f = (k, say, o = {}) => ({ k, B, fw, wt, stack, buf, arena, flash, ram, say, ...o });
      return [
        f(0, `${B[0]}: ${B[1]} KB of flash and ${B[2]} KB of RAM.`),
        f(1, `Flash: firmware and runtime about ${fw} KB, plus weights ${wt} KB = ${flash} KB of ${B[1]} KB.`),
        f(2, `RAM: stack ${stack} KB and audio or image buffers ${buf} KB.`),
        f(3, `Tensor arena: peak activations ${p.act * m} KB plus 20 percent for scratch = ${arena} KB. RAM total ${ram} KB of ${B[2]} KB.`),
        f(4, flash <= B[1] && ram <= B[2] ? 'It fits. Measure AllocateTensors on the board and trim the arena.' : `It does not fit: ${flash > B[1] ? 'flash' : ''}${flash > B[1] && ram > B[2] ? ' and ' : ''}${ram > B[2] ? 'RAM' : ''} overflow. Use int8, a smaller model, or a bigger board.`, { end: true, ok: flash <= B[1] && ram <= B[2] })
      ];
    },
    paint(z, f) {
      const B = f.B;
      MLZ.box(z, 16, 8, z.W - 32, 30, B[0], { fill: CYP.tint(z, 'blue', 0.14), s: 13, b: true });
      if (f.k >= 1) {
        EAZ.meter(z, 16, 76, z.W - 32, 'Flash: firmware', f.fw, Math.max(B[1], f.flash) * 1.05, { txt: f.fw + ' KB', limit: B[1], col: CYP.tint(z, 'purple', 0.6) });
        EAZ.meter(z, 16, 124, z.W - 32, 'Flash: firmware + weights (red line: flash size)', f.flash, Math.max(B[1], f.flash) * 1.05, { txt: `${f.flash} of ${B[1]} KB`, limit: B[1], bad: f.flash > B[1] });
      }
      if (f.k >= 2) EAZ.meter(z, 16, 180, z.W - 32, 'RAM: stack + buffers', f.stack + f.buf, Math.max(B[2], f.ram) * 1.05, { txt: (f.stack + f.buf) + ' KB', limit: B[2], col: CYP.tint(z, 'purple', 0.6) });
      if (f.k >= 3) EAZ.meter(z, 16, 228, z.W - 32, 'RAM: + tensor arena (red line: RAM size)', f.ram, Math.max(B[2], f.ram) * 1.05, { txt: `${f.ram} of ${B[2]} KB`, limit: B[2], bad: f.ram > B[2] });
      if (f.k >= 4) MLZ.box(z, 16, 276, z.W - 32, 40, f.ok ? 'Fits on this board' : 'Does not fit', { fill: CYP.tint(z, f.ok ? 'green' : 'red', 0.25), s: 14, b: true });
    }
  });
})();

/* =====================================================================================================
   Deploying on devices 2.2  Non maximum suppression on a handful of boxes, step by step
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const BOX = [[60, 60, 180, 200, 0.92], [75, 70, 195, 215, 0.85], [68, 72, 172, 206, 0.6], [300, 90, 420, 230, 0.8], [315, 100, 440, 245, 0.75], [470, 150, 560, 250, 0.35]];
  const iou = (a, b) => { const w = Math.max(0, Math.min(a[2], b[2]) - Math.max(a[0], b[0])), h = Math.max(0, Math.min(a[3], b[3]) - Math.max(a[1], b[1])), i = w * h; return i / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i); };
  trace('eanms', {
    title: 'Non maximum suppression: one box per object',
    sub: 'A detector gave six boxes for two cats and a faint shape. Choose the score threshold and the IoU threshold. Each step keeps the best remaining box and removes boxes that overlap it too much.',
    W: 660, H: 340,
    params: [
      { k: 'iou', label: 'IoU threshold', type: 'range', v: 0.5, min: 0.1, max: 0.95, step: 0.05 },
      { k: 'sc', label: 'Score threshold', type: 'range', v: 0.3, min: 0.1, max: 0.9, step: 0.05 }
    ],
    tips: [
      { t: 'The usual IoU of 0.5.', play: true },
      { t: 'IoU 0.9: duplicates survive.', set: { iou: 0.9 }, play: true },
      { t: 'Score 0.5: the faint shape goes first.', set: { sc: 0.5 }, play: true }
    ],
    frames(p) {
      const st = BOX.map(b => (b[4] < p.sc ? 'low' : 'open'));
      const fr = [{ st: st.slice(), say: `${BOX.length} boxes. ${st.filter(s => s === 'low').length} are below the score threshold ${p.sc} and are dropped first.` }];
      while (st.includes('open')) {
        let best = -1;
        st.forEach((s, i) => { if (s === 'open' && (best < 0 || BOX[i][4] > BOX[best][4])) best = i; });
        st[best] = 'keep';
        const gone = [];
        st.forEach((s, i) => { if (s === 'open' && iou(BOX[best], BOX[i]) >= p.iou) { st[i] = 'gone'; gone.push(`${i + 1} (IoU ${iou(BOX[best], BOX[i]).toFixed(2)})`); } });
        fr.push({ st: st.slice(), cur: best, say: `Keep box ${best + 1} (score ${BOX[best][4]}). ${gone.length ? 'Remove ' + gone.join(', ') + '.' : 'No other box overlaps it enough.'}` });
      }
      const last = fr[fr.length - 1];
      last.end = true;
      last.say += ` Result: ${st.filter(s => s === 'keep').length} boxes kept.`;
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      MLZ.rr(z.g, 16, 16, 628, 262, 8, { fill: c.surf, stroke: c.line, w: 1 });
      BOX.forEach((b, i) => {
        const s = f.st[i], col = s === 'keep' ? 'green' : s === 'gone' ? 'red' : s === 'low' ? 'grey' : 'blue';
        MLZ.rr(z.g, b[0], b[1], b[2] - b[0], b[3] - b[1], 4, { fill: 'transparent', stroke: col === 'grey' ? c.line : CYP.tint(z, col, 1), w: i === f.cur ? 3.4 : 2, dash: s === 'gone' || s === 'low' ? [5, 4] : undefined });
        const ty = i === 2 ? b[3] - 24 : i === 1 || i === 4 ? b[3] + 14 : b[1] - 6, tx = i === 2 ? b[0] + 6 : i === 1 || i === 4 ? b[2] : b[0];
        D.text(z.g, `${i + 1}: ${b[4]}`, tx, ty, { a: i === 1 || i === 4 ? 'right' : 'left', s: 11.5, b: true, c: c.ink });
      });
      const keep = f.st.filter(s => s === 'keep').length, gone = f.st.filter(s => s === 'gone').length, low = f.st.filter(s => s === 'low').length;
      MLZ.box(z, 16, 290, z.W - 32, 32, `kept ${keep}, removed by overlap ${gone}, below score ${low}`, { fill: CYP.tint(z, 'blue', 0.14), s: 13, b: true });
    }
  });
})();

/* =====================================================================================================
   Deploying on devices 3.1  CPU, GPU or NPU: time and energy for one model
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const U = { cpu: ['CPU', 2, 15], gpu: ['GPU', 20, 25], npu: ['NPU', 45, 4] };
  trace('eapc', {
    title: 'CPU, GPU or NPU: which runs this model best?',
    sub: 'Type the work of one run and how much of the NPU’s peak the model reaches, and choose whether some operators fall back to the CPU. Example peaks and powers: CPU 2 TOPS at 15 W (50 percent use), GPU 20 TOPS at 25 W (30 percent), NPU 45 TOPS at 4 W.',
    W: 660, H: 340,
    params: [
      { k: 'g', label: 'Billions of operations per run', type: 'range', v: 8, min: 1, max: 60, step: 1 },
      { k: 'use', label: 'Share of NPU peak reached', type: 'range', v: 0.25, min: 0.05, max: 0.8, step: 0.05 },
      { k: 'fb', label: 'Operators the NPU lacks', type: 'select', v: 'none', opts: [['none', 'None'], ['some', '10 percent of the work falls back to the CPU, with 2 copies of 1 ms']] }
    ],
    tips: [
      { t: 'A model that fits the NPU well.', play: true },
      { t: 'The same model with CPU fallback.', set: { fb: 'some' }, play: true },
      { t: 'A big model with poor NPU use.', set: { g: 40, use: 0.1 }, play: true }
    ],
    frames(p) {
      const t = (g, tops, use) => g * 1e9 / (tops * 1e12 * use) * 1000;
      const cpu = t(p.g, 2, 0.5), gpu = t(p.g, 20, 0.3);
      let npu = t(p.g, 45, p.use), extra = 0;
      if (p.fb === 'some') { extra = t(p.g * 0.1, 2, 0.5) + 2; npu = t(p.g * 0.9, 45, p.use) + extra; }
      const E = { cpu: cpu * 15, gpu: gpu * 25, npu: p.fb === 'some' ? (npu - extra) * 4 + (extra - 2) * 15 + 2 * 4 : npu * 4 };
      const T = { cpu, gpu, npu };
      const fast = Object.keys(T).reduce((a, b) => (T[a] < T[b] ? a : b)), green = Object.keys(E).reduce((a, b) => (E[a] < E[b] ? a : b));
      const f = (k, say, o = {}) => ({ k, T, E, fast, green, say, ...o });
      return [
        f(1, `CPU: ${p.g} billion operations at 2 TOPS x 50% = ${cpu.toFixed(2)} ms, ${E.cpu.toFixed(1)} mJ at 15 W.`),
        f(2, `GPU: at 20 TOPS x 30% = ${gpu.toFixed(2)} ms, ${E.gpu.toFixed(1)} mJ at 25 W.`),
        f(3, `NPU: at 45 TOPS x ${Math.round(p.use * 100)}% = ${npu.toFixed(2)} ms${p.fb === 'some' ? ' including CPU fallback and copies' : ''}, ${E.npu.toFixed(1)} mJ.`),
        f(4, `Fastest: ${U[fast][0]}. Least energy: ${U[green][0]}. Measure on the real machine before you decide.`, { end: true })
      ];
    },
    paint(z, f) {
      const keys = ['cpu', 'gpu', 'npu'], mt = Math.max(...keys.map(k => f.T[k])) * 1.1, me = Math.max(...keys.map(k => f.E[k])) * 1.1;
      keys.forEach((k, i) => {
        if (f.k < i + 1) return;
        EAZ.meter(z, 16, 40 + i * 50, 300, `${U[k][0]} time`, f.T[k], mt, { txt: f.T[k].toFixed(2) + ' ms', col: CYP.tint(z, 'blue', 0.6) });
        EAZ.meter(z, 344, 40 + i * 50, 300, `${U[k][0]} energy`, f.E[k], me, { txt: f.E[k].toFixed(1) + ' mJ', col: CYP.tint(z, 'green', 0.65) });
      });
      if (f.k >= 4) {
        EAZ.panel(z, 16, 200, 300, 110, 'Fastest', `${U[f.fast][0]}: ${f.T[f.fast].toFixed(2)} ms per run.`, 'blue');
        EAZ.panel(z, 344, 200, 300, 110, 'Least energy', `${U[f.green][0]}: ${f.E[f.green].toFixed(1)} mJ per run.`, 'green');
      }
    }
  });
})();

/* =====================================================================================================
   Deploying on devices 3.2  Ten minutes of steady use: warm up, throttling and the latency tail
   ===================================================================================================== */
(() => {
  const { trace, rng, D } = MLZ;
  trace('eabench', {
    title: 'Ten minutes on a phone: warm up, heat and the slow tail',
    sub: 'A model runs steadily for ten minutes. Choose the cooling and how often background work interrupts. Each step adds one minute and the trace keeps the median, the p99 and the temperature. The phone is simulated.',
    W: 660, H: 340,
    params: [
      { k: 'cool', label: 'Device', type: 'select', v: 'phone', opts: [['phone', 'Phone, no fan'], ['case', 'Phone in a thick case'], ['fan', 'Board with a fan']] },
      { k: 'hic', label: 'Interruptions (percent of runs)', type: 'range', v: 2, min: 0, max: 10, step: 1 },
      { k: 'seed', label: 'Random seed', type: 'range', v: 1, min: 1, max: 20, step: 1 }
    ],
    tips: [
      { t: 'A phone with no fan.', play: true },
      { t: 'In a thick case: hotter, sooner.', set: { cool: 'case' }, play: true },
      { t: 'A board with a fan and no interruptions.', set: { cool: 'fan', hic: 0 }, play: true }
    ],
    frames(p) {
      const r = rng(p.seed), heat = { phone: 3, case: 4.5, fan: 0.8 }[p.cool];
      let temp = 30, base = 9;
      const hist = [], fr = [];
      for (let m = 0; m <= 10; m++) {
        if (temp > 42) base *= 1.1;
        const runs = Array.from({ length: 1000 }, () => base + (r() - 0.5) * 0.8 + (r() * 100 < p.hic ? 5 + r() * 10 : 0)).sort((a, b) => a - b);
        const med = runs[500], p99 = runs[990];
        hist.push({ m, temp, med, p99 });
        fr.push({ hist: hist.slice(), say: m === 0 ? `Minute 0 after warm up: median ${med.toFixed(1)} ms, p99 ${p99.toFixed(1)} ms, ${temp.toFixed(0)} C.` : `Minute ${m}: ${temp.toFixed(1)} C, median ${med.toFixed(1)} ms, p99 ${p99.toFixed(1)} ms${temp > 42 ? ', the chip is throttling' : ''}.` });
        temp = Math.min(48, temp + heat * (temp < 44 ? 1 : 0.1));
      }
      const L = hist[hist.length - 1], F = hist[0];
      fr[fr.length - 1].end = true;
      fr[fr.length - 1].say += ` After 10 minutes the median is ${(L.med / F.med).toFixed(2)} times the first minute. Report this sustained number, not the first one.`;
      return fr;
    },
    paint(z, f) {
      const c = z.col, P = MLZ.plot(z, [16, 10, 440, 300], [0, 10], [0, 35], { xl: 'minutes', yl: 'ms per run' });
      const line = (k, col, w) => f.hist.forEach((h, i) => { if (i) D.line(z.g, P.X(f.hist[i - 1].m), P.Y(Math.min(35, f.hist[i - 1][k])), P.X(h.m), P.Y(Math.min(35, h[k])), col, w); D.circle(z.g, P.X(h.m), P.Y(Math.min(35, h[k])), 3, { fill: col }); });
      D.line(z.g, P.X(0), P.Y(16.7), P.X(10), P.Y(16.7), c.red || '#dc2626', 1.4, [5, 4]);
      line('med', CYP.tint(z, 'blue', 0.95), 2.2);
      line('p99', CYP.tint(z, 'orange', 0.95), 2.2);
      const h = f.hist[f.hist.length - 1];
      [['Minute', String(h.m)], ['Temperature', h.temp.toFixed(1) + ' C'], ['Median (blue)', h.med.toFixed(1) + ' ms'], ['p99 (orange)', h.p99.toFixed(1) + ' ms'], ['Red line', '16.7 ms (60 fps)']].forEach(([k, v], i) => {
        D.text(z.g, k, 474, 40 + i * 52, { s: 12, b: true, c: c.ink2 });
        D.text(z.g, v, 474, 58 + i * 52, { s: 13, mono: true, c: c.ink });
      });
    }
  });
})();

/* =====================================================================================================
   Production and careers 1.1  A cascade: the device answers when it is sure, the cloud takes the rest
   ===================================================================================================== */
(() => {
  const { trace, rng, D } = MLZ;
  /* 24 example requests: how sure the small model is, and whether each model would be right */
  function requests(n, seed) {
    const r = rng(seed), out = [];
    for (let i = 0; i < n; i++) {
      const conf = 1 - 0.65 * Math.pow(r(), 1.6);
      out.push({ conf, small: r() < conf, big: r() < 0.96 });
    }
    return out;
  }
  const REQ = requests(24, 5), MANY = requests(10000, 17);
  function score(list, thr, off) {
    let loc = 0, right = 0, cloud = 0;
    list.forEach(q => {
      const local = q.conf >= thr || off;
      if (q.conf >= thr) loc++;
      if (!local) cloud++;
      right += (local ? q.small : q.big) ? 1 : 0;
    });
    return { loc: loc / list.length, acc: right / list.length, cloud };
  }
  trace('eahybrid', {
    title: 'A cascade between a small device model and a big cloud model',
    sub: 'Each tile is one request, showing how sure the small model is. At or above the threshold the device answers (green). Below it, the request goes to the cloud (blue). A red border marks a wrong answer. The requests are simulated.',
    W: 660, H: 340,
    params: [
      { k: 'thr', label: 'Confidence threshold', type: 'range', v: 0.8, min: 0, max: 1, step: 0.05 },
      { k: 'net', label: 'Network', type: 'select', v: 'on', opts: [['on', 'Online'], ['off', 'Offline: the device answers everything']] }
    ],
    tips: [
      { t: 'Threshold 0.8, online.', play: true },
      { t: 'Threshold 0: the device answers everything.', set: { thr: 0 }, play: true },
      { t: 'Threshold 0.95: most requests go to the cloud.', set: { thr: 0.95 }, play: true },
      { t: 'No network: the cascade falls back to the device.', set: { net: 'off' }, play: true }
    ],
    frames(p) {
      const off = p.net === 'off', fr = [];
      for (let row = 0; row < 4; row++) {
        const sub = REQ.slice(0, (row + 1) * 6), s = score(sub, p.thr, off), part = REQ.slice(row * 6, row * 6 + 6);
        const nl = part.filter(q => q.conf >= p.thr).length;
        fr.push({ n: (row + 1) * 6, s, say: `Requests ${row * 6 + 1} to ${row * 6 + 6}: ${nl} are at or above ${p.thr.toFixed(2)} and answered on the device${off ? ', and with no network the other ' + (6 - nl) + ' get the device answer too' : ', ' + (6 - nl) + ' go to the cloud'}. So far ${(s.acc * 100).toFixed(0)} percent are right.` });
      }
      const m = score(MANY, p.thr, off);
      fr.push({ n: 24, s: score(REQ, p.thr, off), m, end: true, say: `Over 10,000 such requests: ${(m.loc * 100).toFixed(1)} percent answered on the device, accuracy ${(m.acc * 100).toFixed(1)} percent, ${off ? 'no cloud calls possible' : m.cloud.toLocaleString('en') + ' cloud calls'}. Move the threshold to trade accuracy against cost and speed.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, off = z.p.net === 'off';
      D.text(z.g, `Threshold ${z.p.thr.toFixed(2)}${off ? ', offline' : ''}`, 16, 24, { s: 13, b: true, c: c.ink });
      REQ.slice(0, f.n).forEach((q, i) => {
        const x = 16 + (i % 6) * 58, y = 40 + Math.floor(i / 6) * 58, local = q.conf >= z.p.thr, used = local || off;
        const right = used ? q.small : q.big;
        MLZ.rr(z.g, x, y, 52, 48, 7, { fill: CYP.tint(z, local ? 'green' : off ? 'orange' : 'blue', 0.3), stroke: right ? c.line : (c.red || '#dc2626'), w: right ? 1.2 : 2.6 });
        D.text(z.g, q.conf.toFixed(2), x + 26, y + 21, { a: 'center', s: 13, mono: true, b: true, c: c.ink });
        D.text(z.g, local ? 'device' : off ? 'device*' : 'cloud', x + 26, y + 39, { a: 'center', s: 10.5, c: c.ink2 });
      });
      EAZ.meter(z, 384, 58, 260, 'Answered on the device', f.s.loc, 1, { txt: (f.s.loc * 100).toFixed(0) + '%', col: CYP.tint(z, 'green', 0.65) });
      EAZ.meter(z, 384, 118, 260, 'Right answers', f.s.acc, 1, { txt: (f.s.acc * 100).toFixed(0) + '%', col: CYP.tint(z, 'blue', 0.6) });
      EAZ.meter(z, 384, 178, 260, 'Cloud calls', f.s.cloud, 24, { txt: String(f.s.cloud), col: CYP.tint(z, 'purple', 0.55) });
      if (f.end) EAZ.panel(z, 384, 214, 260, 104, 'On 10,000 requests', `${(f.m.loc * 100).toFixed(1)}% on device, ${(f.m.acc * 100).toFixed(1)}% right, ${off ? 'no cloud' : f.m.cloud.toLocaleString('en') + ' cloud calls'}.`, 'green');
      D.text(z.g, off ? 'device* means the device answered because the cloud was unreachable' : 'Green: device. Blue: cloud. Red border: wrong.', 16, 288, { s: 11.5, c: c.ink2 });
    }
  });
})();

/* =====================================================================================================
   Production and careers 1.2  Federated averaging: local training on each phone, then a weighted average
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const N = [80, 30, 120, 50], H = [1.0, 2.5, 0.6, 1.5], NAME = ['A', 'B', 'C', 'D'];
  const OPT = { noniid: [[1, 3.8], [4.2, 4], [3.8, 1.2], [1.2, 1]], iid: [[2.1, 2.8], [2.9, 2.7], [2.8, 2.0], [2.0, 2.1]] };
  const DIR = [[-1, -1], [1, -1], [1, 1], [-1, 1]];
  trace('eafedavg', {
    title: 'Federated averaging on four phones',
    sub: 'Each phone has its own data, so its own best weights (squares). Each round, every phone trains from the global weights for some local steps, then the server averages the results, weighted by how much data each phone has. The ring marks the best weights for all the data together.',
    W: 660, H: 340,
    params: [
      { k: 'data', label: 'Data on the phones', type: 'select', v: 'noniid', opts: [['noniid', 'Different on each phone (non IID)'], ['iid', 'Similar on every phone (IID)']] },
      { k: 'E', label: 'Local training steps per round', type: 'select', v: '5', num: true, opts: [['1', '1'], ['5', '5'], ['20', '20']] }
    ],
    tips: [
      { t: 'Different data, 5 local steps.', play: true },
      { t: '1 local step: slow but steady.', set: { E: '1' }, play: true },
      { t: '20 local steps: fast, but the phones drift.', set: { E: '20' }, play: true },
      { t: 'Similar data: easy.', set: { data: 'iid' }, play: true }
    ],
    frames(p) {
      const O = OPT[p.data], lr = 0.1, wt = N.map((n, i) => n * H[i]), sw = wt.reduce((a, b) => a + b, 0);
      const best = [0, 1].map(d => O.reduce((a, o, i) => a + wt[i] * o[d], 0) / sw);
      const dist = w => Math.hypot(w[0] - best[0], w[1] - best[1]);
      let w = [0.4, 4.6];
      const trail = [w.slice()], fr = [{ w, trail: trail.slice(), best, loc: null, say: `Round 0: the server starts with weights (${w.map(v => v.toFixed(2)).join(', ')}), ${dist(w).toFixed(2)} away from the best weights for everyone.` }];
      for (let r = 1; r <= 5; r++) {
        const loc = O.map((o, i) => { const k = Math.pow(1 - lr * H[i], p.E); return [o[0] + (w[0] - o[0]) * k, o[1] + (w[1] - o[1]) * k]; });
        fr.push({ w, from: w, trail: trail.slice(), best, loc, say: `Round ${r}: each phone trains ${p.E} step${p.E > 1 ? 's' : ''} on its own data and moves toward its own square. Only these weights are sent, never the data.` });
        const tot = N.reduce((a, b) => a + b, 0), from = w;
        w = [0, 1].map(d => loc.reduce((a, l, i) => a + N[i] * l[d], 0) / tot);
        trail.push(w.slice());
        fr.push({ w, from, trail: trail.slice(), best, loc, say: `Round ${r}: the server averages, weighting by data size (${N.join(', ')} examples). New global weights (${w.map(v => v.toFixed(2)).join(', ')}), ${dist(w).toFixed(2)} from the best.` });
      }
      const L = fr[fr.length - 1];
      L.end = true;
      L.say += dist(w) > 0.25 && p.E >= 20 ? ' With many local steps each phone runs all the way to its own square, so the average settles at the wrong place. This is client drift, which FedProx tackles.' : dist(w) > 0.25 ? ' Still on its way: more rounds are needed.' : ' Close to the best weights without collecting any data.';
      return fr;
    },
    paint(z, f) {
      const c = z.col, P = MLZ.plot(z, [16, 10, 400, 320], [0, 5], [0, 5], { xl: 'weight 1', yl: 'weight 2' });
      const O = OPT[z.p.data];
      O.forEach((o, i) => {
        const col = MLZ.klass(z, i);
        MLZ.rr(z.g, P.X(o[0]) - 6, P.Y(o[1]) - 6, 12, 12, 2, { fill: col });
        D.text(z.g, 'Phone ' + NAME[i], P.X(o[0]) + DIR[i][0] * 10, P.Y(o[1]) + (DIR[i][1] < 0 ? -10 : 20), { a: DIR[i][0] < 0 ? 'right' : 'left', s: 11.5, b: true, c: col });
      });
      D.circle(z.g, P.X(f.best[0]), P.Y(f.best[1]), 10, { stroke: c.ink, w: 2.2 });
      for (let i = 1; i < f.trail.length; i++) D.line(z.g, P.X(f.trail[i - 1][0]), P.Y(f.trail[i - 1][1]), P.X(f.trail[i][0]), P.Y(f.trail[i][1]), c.ink2, 1.6, [4, 3]);
      if (f.loc) f.loc.forEach((l, i) => { D.line(z.g, P.X(f.from[0]), P.Y(f.from[1]), P.X(l[0]), P.Y(l[1]), MLZ.klass(z, i), 1.2); D.circle(z.g, P.X(l[0]), P.Y(l[1]), 5, { fill: MLZ.klass(z, i), stroke: c.line }); });
      D.circle(z.g, P.X(f.w[0]), P.Y(f.w[1]), 8, { fill: c.ink, stroke: c.surf });
      const d = Math.hypot(f.w[0] - f.best[0], f.w[1] - f.best[1]);
      D.text(z.g, 'Phones', 432, 30, { s: 12.5, b: true, c: c.ink });
      N.forEach((n, i) => D.text(z.g, `${NAME[i]}: ${n} examples`, 432, 52 + i * 20, { s: 12, c: MLZ.klass(z, i) }));
      EAZ.meter(z, 432, 160, 212, 'Distance to the best', d, 4, { txt: d.toFixed(2), col: CYP.tint(z, d > 0.25 ? 'orange' : 'green', 0.7) });
      EAZ.panel(z, 432, 200, 212, 120, 'Legend', 'Squares: each phone’s best. Dots: weights after local training. Black dot: global. Ring: best for all.', 'blue');
    }
  });
})();

/* =====================================================================================================
   Production and careers 2.1  A staged rollout that halts itself
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const FLEET = 1000000, STAGES = [0.01, 0.05, 0.2, 0.5, 1], BASE = { crash: 0.002, ms: 18 };
  const LIM = { crash: BASE.crash * 1.5, ms: BASE.ms * 1.1 };
  trace('earollout', {
    title: 'Rolling out a new model to a million devices',
    sub: 'The old model crashes on 0.20 percent of devices a day and has a median of 18 ms. The rules, set in advance: halt if the crash rate passes 0.30 percent or the median passes 19.8 ms. Choose how the new model really behaves.',
    W: 660, H: 340,
    params: [
      { k: 'crash', label: 'New model crash rate', type: 'select', v: '0.0025', num: true, opts: [['0.002', '0.20 percent (same as now)'], ['0.0025', '0.25 percent (a little worse)'], ['0.009', '0.90 percent (much worse)']] },
      { k: 'ms', label: 'New model median ms', type: 'range', v: 18.5, min: 16, max: 24, step: 0.5 }
    ],
    tips: [
      { t: 'A healthy model goes all the way.', play: true },
      { t: 'A crashing model stops at 1 percent.', set: { crash: '0.009' }, play: true },
      { t: 'A slower model is caught too.', set: { ms: 21 }, play: true }
    ],
    frames(p) {
      const fr = [];
      for (let i = 0; i < STAGES.length; i++) {
        const dev = Math.round(STAGES[i] * FLEET), crashes = Math.round(dev * p.crash);
        const badC = p.crash > LIM.crash, badM = p.ms > LIM.ms, halt = badC || badM;
        fr.push({ i, halt, dev, crashes, say: `${(STAGES[i] * 100).toFixed(0)} percent of devices (${dev.toLocaleString('en')}): ${crashes.toLocaleString('en')} crashes a day (${(p.crash * 100).toFixed(2)} percent), median ${p.ms} ms. ${halt ? 'Rule broken: ' + (badC ? 'crash rate' : 'median time') + '. Halt and switch these devices back to the old model.' : 'Within the rules, so widen the rollout.'}` });
        if (halt) break;
      }
      const L = fr[fr.length - 1];
      L.end = true;
      L.say += L.halt ? ` Only ${L.dev.toLocaleString('en')} devices ever saw the bad model, not a million.` : ' The new model now runs everywhere. Keep watching, since some problems only appear later.';
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      const st = STAGES.map((s, i) => i < f.i ? 'ok' : i === f.i ? (f.halt ? 'hit' : f.end ? 'ok' : 'cur') : 'off');
      EAZ.stages(z, STAGES.map(s => `${(s * 100).toFixed(0)}%\n${(s * FLEET).toLocaleString('en')}`), 20, st, { h: 62 });
      EAZ.meter(z, 16, 130, 300, 'Crash rate', z.p.crash, 0.01, { txt: (z.p.crash * 100).toFixed(2) + '%', limit: LIM.crash, bad: z.p.crash > LIM.crash });
      EAZ.meter(z, 344, 130, 300, 'Median time', z.p.ms, 30, { txt: z.p.ms + ' ms', limit: LIM.ms, bad: z.p.ms > LIM.ms });
      D.text(z.g, 'Red dashed lines are the halt limits.', 16, 180, { s: 11.5, c: c.ink2 });
      EAZ.panel(z, 16, 196, z.W - 32, 60, `Stage ${f.i + 1} of 5`, `${f.dev.toLocaleString('en')} devices, ${f.crashes.toLocaleString('en')} crashes a day.`, f.halt ? 'red' : 'blue');
      if (f.end) MLZ.box(z, 16, 274, z.W - 32, 40, f.halt ? `Halted at ${(STAGES[f.i] * 100).toFixed(0)} percent and rolled back` : 'Rolled out to every device', { fill: CYP.tint(z, f.halt ? 'red' : 'green', 0.25), s: 14, b: true });
    }
  });
})();

/* =====================================================================================================
   Production and careers 2.2  Guard rails: checks before loading the model and around every answer
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const STEPS = ['Download', 'Hash check', 'Signature\ncheck', 'Load model', 'Input check', 'Run model', 'Confidence\ncheck', 'Act'];
  const CASE = {
    ok: ['Normal day', [0.05, 0.92, 0.03], 0],
    corrupt: ['File damaged in download', [0.05, 0.92, 0.03], 1],
    tamper: ['File and its hash replaced', [0.05, 0.92, 0.03], 2],
    input: ['Broken camera sends values of 7', [0.05, 0.92, 0.03], 4],
    unsure: ['A strange picture', [0.4, 0.35, 0.25], 6]
  };
  const TXT = [
    'The app downloads the new model file and its expected SHA-256 hash.',
    'It hashes the file and compares the result with the expected hash.',
    'It checks the signature with the public key built into the app. Only the build server holds the private key.',
    'All checks passed, so the model is loaded, decrypted into memory only if it is encrypted.',
    'Each input is checked: shape 224 by 224 by 3, finite values between 0 and 1.',
    'The model runs and gives a probability for each class.',
    'The top probability is compared with the threshold.',
    'The app acts on the answer.'
  ];
  const FAIL = {
    1: 'The hash does not match. The file is refused and the old model stays in use.',
    2: 'The hash matched, because the attacker replaced it too, but the signature does not. Refused.',
    4: 'Values outside 0 to 1. The input is rejected before the model sees it.'
  };
  trace('eaguard', {
    title: 'Guard rails around an on-device model',
    sub: 'Choose what happens today and the confidence the app needs before it acts. The trace walks through every check, from download to action, and stops where a check catches the problem.',
    W: 660, H: 340,
    params: [
      { k: 'sc', label: 'What happens', type: 'select', v: 'ok', opts: Object.entries(CASE).map(([k, v]) => [k, v[0]]) },
      { k: 'thr', label: 'Confidence needed to act', type: 'range', v: 0.8, min: 0.5, max: 0.95, step: 0.05 }
    ],
    tips: [
      { t: 'A normal day: every check passes.', play: true },
      { t: 'A tampered file is caught by the signature.', set: { sc: 'tamper' }, play: true },
      { t: 'An unsure answer is passed to a person.', set: { sc: 'unsure' }, play: true }
    ],
    frames(p) {
      const [, probs, failAt] = CASE[p.sc], top = Math.max(...probs), fr = [];
      for (let i = 0; i < STEPS.length; i++) {
        let bad = failAt && i === failAt && FAIL[i];
        let say = TXT[i];
        if (i === 6) { say += ` Top probability ${top.toFixed(2)} against ${p.thr.toFixed(2)}.`; if (top < p.thr) bad = 'Not sure enough, so the app asks the user or a second check instead of acting.'; }
        if (i === 7) say = `The app acts on class ${probs.indexOf(top)} with probability ${top.toFixed(2)}.`;
        fr.push({ i, bad, probs, top, say: bad ? `${say} ${bad}` : say });
        if (bad) break;
      }
      const L = fr[fr.length - 1];
      L.end = true;
      L.say += L.bad ? (L.i === 6 ? ' This is a safe outcome too.' : ' The guard did its job.') : ' Every guard passed.';
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      const st = i => i < f.i ? 'ok' : i === f.i ? (f.bad ? (f.i === 6 ? 'warn' : 'hit') : f.end ? 'ok' : 'cur') : 'off';
      D.text(z.g, 'When a new model arrives', 16, 22, { s: 12.5, b: true, c: c.ink2 });
      EAZ.stages(z, STEPS.slice(0, 4), 32, [0, 1, 2, 3].map(st), { h: 56 });
      D.text(z.g, 'For every input', 16, 118, { s: 12.5, b: true, c: c.ink2 });
      EAZ.stages(z, STEPS.slice(4), 128, [4, 5, 6, 7].map(st), { h: 56 });
      if (f.i >= 5) f.probs.forEach((v, k) => EAZ.meter(z, 16 + k * 214, 220, 196, `class ${k}`, v, 1, { txt: v.toFixed(2), limit: z.p.thr, col: CYP.tint(z, v === f.top ? 'blue' : 'purple', 0.55) }));
      if (f.end) MLZ.box(z, 16, 268, z.W - 32, 46, f.bad ? (f.i === 6 ? 'Unsure: ask the user or a second check' : 'Stopped at: ' + STEPS[f.i].replace('\n', ' ')) : `Acted on class ${f.probs.indexOf(f.top)}`, { fill: CYP.tint(z, f.bad ? (f.i === 6 ? 'orange' : 'red') : 'green', 0.25), s: 14, b: true });
    }
  });
})();

/* =====================================================================================================
   Production and careers 3.1  Real products read through the five design questions
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const Q = ['Why on device?', 'Which model?', 'Which hardware?', 'What is sent away?', 'How it stays good'];
  const CASES = {
    caption: ['Live Caption (Android 10, 2019)', ['Works offline, keeps audio private and shows captions instantly.', 'A compact speech recognition model.', 'The phone itself.', 'Nothing. Audio and captions stay on the phone.', 'Updated with new versions of the phone software.']],
    gboard: ['Gboard next word suggestions', ['What you type is private.', 'A small language model on the phone.', 'The phone.', 'Model updates, never the text you typed.', 'Federated learning across many phones (Hard et al., 2018).']],
    faceid: ['Face ID on iPhone', ['Security and speed: unlocking must be instant.', 'Neural networks that compare your face with a stored model.', 'Neural Engine, with face data in the Secure Enclave.', 'Nothing. Face data never leaves the chip.', 'It adapts to changes in your appearance over time.']],
    wake: ['Smart speaker wake word', ['Privacy and bandwidth: it listens all the time.', 'A tiny keyword spotting model.', 'The speaker’s own chip.', 'Only the request after the wake word.', 'Measured by missed wakes and false wakes.']],
    studio: ['Windows Studio Effects', ['Video calls need effects on every frame without draining the battery.', 'Vision models for background blur, eye contact and framing.', 'The NPU on Copilot+ PCs.', 'Nothing extra. Effects are applied to the camera stream locally.', 'Updated with Windows and drivers.']],
    spray: ['See and Spray (John Deere)', ['Decisions in milliseconds at driving speed, in fields with weak networks.', 'Computer vision that tells weeds from crops.', 'Cameras and computers on the sprayer.', 'Nothing is needed to decide. Records can be uploaded later.', 'Measure missed weeds and wasted sprays, not only savings.']]
  };
  trace('eacase', {
    title: 'Five questions for any edge AI product',
    sub: 'Choose a real product. Each step answers one of the five design questions from this chapter, so you can compare how different products made the same choices.',
    W: 660, H: 340,
    params: [{ k: 'c', label: 'Product', type: 'select', v: 'wake', opts: Object.entries(CASES).map(([k, v]) => [k, v[0]]) }],
    tips: [
      { t: 'A smart speaker wake word.', play: true },
      { t: 'Face ID.', set: { c: 'faceid' }, play: true },
      { t: 'See and Spray on a farm.', set: { c: 'spray' }, play: true }
    ],
    frames(p) {
      const [name, A] = CASES[p.c];
      const fr = Q.map((q, i) => ({ k: i, say: `${q.replace('?', '')}: ${A[i]}` }));
      fr[fr.length - 1].end = true;
      fr[fr.length - 1].say += ` That is ${name} in five answers. Notice the small, focused job on the device.`;
      return fr;
    },
    paint(z, f) {
      const c = z.col, [name, A] = CASES[z.p.c];
      MLZ.box(z, 16, 8, z.W - 32, 32, name, { fill: CYP.tint(z, 'blue', 0.14), s: 14, b: true });
      Q.forEach((q, i) => {
        const y = 52 + i * 56, on = i <= f.k;
        MLZ.box(z, 16, y, 160, 46, q, { fill: on ? CYP.tint(z, i === f.k ? 'blue' : 'green', i === f.k ? 0.3 : 0.18) : c.surf, s: 12.5, b: true, c: on ? c.ink : c.ink2 });
        MLZ.rr(z.g, 186, y, z.W - 202, 46, 8, { fill: on ? c.surf : 'transparent', stroke: c.line, w: 1.1, dash: on ? undefined : [4, 4] });
        if (on) MLZ.wrap(z.g, A[i], 196, y + 19, z.W - 222, { s: 12, c: c.ink, lh: 16 });
      });
    }
  });
})();

/* =====================================================================================================
   Production and careers 3.2  Which edge AI role fits you? Skill gaps for each role
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const SK = ['ml', 'systems', 'hardware', 'mobile'], SKN = { ml: 'Machine learning', systems: 'Systems and code', hardware: 'Hardware sense', mobile: 'Mobile apps' };
  const STUDY = { ml: 'Small models and Compression', systems: 'ONNX and runtimes, Benchmarking', hardware: 'Hardware, budgets, TinyML and AI PCs', mobile: 'Phones and local language models' };
  const ROLES = [
    ['On-device ML engineer', { ml: 4, systems: 4, hardware: 3, mobile: 3 }],
    ['Embedded ML engineer', { ml: 3, systems: 4, hardware: 5, mobile: 1 }],
    ['ML compiler or kernel engineer', { ml: 3, systems: 5, hardware: 5, mobile: 1 }],
    ['Mobile ML developer', { ml: 3, systems: 3, hardware: 2, mobile: 5 }],
    ['Edge MLOps engineer', { ml: 3, systems: 5, hardware: 2, mobile: 2 }]
  ];
  trace('eacareer', {
    title: 'Which edge AI role fits you best?',
    sub: 'Rate yourself from 0 to 5 on each skill. Each step compares you with one role and adds up only the skills where you fall short. The smallest gap is a good place to start.',
    W: 660, H: 340,
    params: SK.map((k, i) => ({ k, label: SKN[k], type: 'range', v: [4, 3, 2, 4][i], min: 0, max: 5, step: 1 })),
    tips: [
      { t: 'A data scientist who builds apps.', play: true },
      { t: 'An embedded engineer new to ML.', set: { ml: 1, systems: 4, hardware: 5, mobile: 0 }, play: true },
      { t: 'A backend engineer who runs servers.', set: { ml: 2, systems: 5, hardware: 1, mobile: 1 }, play: true }
    ],
    frames(p) {
      const gaps = ROLES.map(([, need]) => SK.reduce((a, s) => a + Math.max(0, need[s] - p[s]), 0));
      const fr = ROLES.map(([name, need], i) => {
        const short = SK.filter(s => need[s] > p[s]).map(s => `${SKN[s].toLowerCase()} by ${need[s] - p[s]}`);
        return { k: i, gaps, say: `${name}: ${short.length ? 'you are short on ' + short.join(', ') : 'you already meet every need'}. Gap ${gaps[i]}.` };
      });
      const best = gaps.indexOf(Math.min(...gaps)), need = ROLES[best][1];
      const worst = SK.reduce((a, s) => (need[s] - p[s] > need[a] - p[a] ? s : a), SK[0]);
      const L = fr[fr.length - 1];
      L.end = true;
      L.best = best;
      L.worst = need[worst] > p[worst] ? worst : null;
      L.say += ` Best start: ${ROLES[best][0]}.${L.worst ? ' To close its biggest gap, study ' + STUDY[worst] + '.' : ' You already meet its needs, so build a measured portfolio project.'}`;
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      D.text(z.g, 'You', 16, 24, { s: 13, b: true, c: c.ink });
      SK.forEach((s, i) => EAZ.meter(z, 16, 52 + i * 48, 200, SKN[s], z.p[s], 5, { txt: String(z.p[s]), col: CYP.tint(z, 'blue', 0.6) }));
      D.text(z.g, 'Gap for each role (smaller is better)', 244, 24, { s: 13, b: true, c: c.ink });
      ROLES.forEach(([name], i) => {
        if (i > f.k) return;
        const g = f.gaps[i], y = 40 + i * 40, best = f.end && i === f.best;
        D.text(z.g, name, 244, y + 15, { s: MLZ.fit(z.g, name, 200, 12, { b: best }), b: best, c: c.ink });
        MLZ.rr(z.g, 450, y + 2, Math.max(4, g * 14), 18, 4, { fill: CYP.tint(z, best ? 'green' : 'orange', 0.6) });
        D.text(z.g, String(g), 456 + Math.max(4, g * 14), y + 16, { s: 12, b: true, c: c.ink });
      });
      if (f.end) EAZ.panel(z, 244, 246, z.W - 260, 78, `Start with: ${ROLES[f.best][0]}`, f.worst ? `Study next: ${STUDY[f.worst]}.` : 'Build a measured portfolio project next.', 'green');
    }
  });
})();
