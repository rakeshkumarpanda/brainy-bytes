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
  const median = a => { const b = [...a].sort((x, y) => x - y); return b[Math.floor(b.length / 2)]; };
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
        const ts = [];
        let probs;
        for (let i = 0; i < reps; i++) { const t0 = performance.now(); probs = (await s.run(feeds)).probs.data; ts.push(performance.now() - t0); }
        const best = probs.indexOf(Math.max(...probs));
        txt += `${nm.toUpperCase()} model (${kb(info[nm + '_bytes'])}): says ${best} with ${(probs[best] * 100).toFixed(1)}% confidence. Median time ${median(ts).toFixed(3)} ms over ${reps} runs. Test accuracy ${(info[nm + '_acc'] * 100).toFixed(1)}% on ${info.test_n} images.\n`;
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
