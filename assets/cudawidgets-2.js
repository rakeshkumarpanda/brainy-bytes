/* ===== GPU Programming animations added in the Dec 2026 gap round (cudawidgets-2). Framework: assets/cvviz.js, helpers in window.CUDAZ. ===== */
(() => {
  const { def, D, f, esc } = CVZ;
  const { cdiv, fmt, W } = window.CUDAZ;
  /* a rounded box with a centred label and an optional second line, drawn bright when on */
  const box = (z, x, y, w, h, t, sub, on, col) => {
    D.rect(z.g, x, y, w, h, { fill: on ? (col || z.col.cv) : z.col.bg, stroke: on ? (col || z.col.cv) : z.col.line });
    W(z, t, x + w / 2, y + (sub ? h / 2 - 2 : h / 2 + 4), { a: 'center', s: 12, b: true, c: on ? '#fff' : z.col.ink2 });
    if (sub) W(z, sub, x + w / 2, y + h / 2 + 13, { a: 'center', s: 10, c: on ? '#fff' : z.col.ink2 });
  };
  const nums = (s, max) => String(s).split(/[\s,]+/).filter(x => x !== '').map(Number).filter(v => isFinite(v)).slice(0, max);
  window.CUDAZ2 = { box, nums };

  /* ---------- 2.1 the path of a .cu file through nvcc to the GPU ---------- */
  const CC = { t4: ['Tesla T4', 75], v100: ['V100', 70], a100: ['A100', 80], r4090: ['RTX 4090', 89], h100: ['H100', 90], b200: ['B200', 100], r5090: ['RTX 5090', 120] };
  def('buildpath', {
    title: 'From hello.cu to a running kernel', sub: 'Step through what nvcc builds and what the driver picks when the program starts on your GPU.',
    W: 620, H: 260,
    params: [
      { k: 'gpu', label: 'GPU the program runs on', type: 'select', v: 't4', opts: Object.entries(CC).map(([k, v]) => [k, `${v[0]} (compute ${v[1] / 10})`]) },
      { k: 'sass', label: 'SASS packed (code=sm_XY)', type: 'select', v: '75', opts: [['0', 'none'], ['70', 'sm_70'], ['75', 'sm_75'], ['80', 'sm_80'], ['86', 'sm_86'], ['90', 'sm_90'], ['100', 'sm_100'], ['120', 'sm_120']] },
      { k: 'ptx', label: 'PTX packed (code=compute_XY)', type: 'select', v: '0', opts: [['0', 'none'], ['75', 'compute_75'], ['80', 'compute_80'], ['90', 'compute_90']] },
      { k: 'tk', label: 'Toolkit', type: 'select', v: '13', opts: [['12', 'CUDA 12.x'], ['13', 'CUDA 13.x']] }
    ],
    tips: [
      { t: 'Colab: a T4 with -arch=sm_75. The SASS matches, so the kernel runs at once.', set: { gpu: 't4', sass: '75', ptx: '0', tk: '13' }, play: true },
      { t: 'Built only for sm_90 and run on a T4: no SASS and no PTX the T4 can use, so "no kernel image is available".', set: { gpu: 't4', sass: '90', ptx: '0', tk: '13' }, play: true },
      { t: 'SASS for sm_75 plus PTX compute_75, run on an H100: the driver compiles the PTX for sm_90 on first launch.', set: { gpu: 'h100', sass: '75', ptx: '75', tk: '13' }, play: true },
      { t: 'SASS for sm_80 runs on an RTX 4090 (8.9): same major number, newer minor.', set: { gpu: 'r4090', sass: '80', ptx: '0', tk: '12' }, play: true },
      { t: 'CUDA 13 asked to build sm_70 for a V100: CUDA 13.0 removed Volta, so nvcc refuses. Switch the toolkit to 12.x.', set: { gpu: 'v100', sass: '70', ptx: '0', tk: '13' }, play: true }
    ],
    steps: () => 5,
    draw(z) {
      const { gpu, tk } = z.p, sass = +z.p.sass, ptx = +z.p.ptx, s = z.step, [gname, gcc] = CC[gpu];
      const tooOld = tk === '13' && ((sass && sass < 75) || (ptx && ptx < 75));
      const sassOk = sass > 0 && Math.floor(sass / 10) === Math.floor(gcc / 10) && sass <= gcc;
      const ptxOk = ptx && ptx <= gcc;
      box(z, 16, 30, 100, 44, 'hello.cu', 'your source', s >= 0);
      box(z, 150, 6, 110, 40, 'host code', 'to g++ or cl', s >= 1, z.col.purple);
      box(z, 150, 58, 110, 40, 'device code', 'kernels', s >= 1, z.col.green);
      box(z, 290, 58, 100, 40, 'PTX', ptx ? 'compute_' + ptx : 'not kept', s >= 2 && !tooOld, z.col.orange);
      box(z, 290, 118, 100, 40, 'SASS', sass ? 'sm_' + sass : 'none', s >= 3 && !tooOld && !!sass, z.col.teal);
      box(z, 420, 70, 90, 50, 'program', 'fat binary', s >= 4 && !tooOld);
      box(z, 530, 70, 76, 50, gname, 'sm_' + gcc, s >= 5 && !tooOld, (sassOk || ptxOk) ? z.col.green : z.col.red);
      D.arrow(z.g, 116, 52, 148, 28, z.col.ink2, 1.5); D.arrow(z.g, 116, 52, 148, 78, z.col.ink2, 1.5);
      D.arrow(z.g, 260, 78, 288, 78, z.col.ink2, 1.5); D.arrow(z.g, 340, 98, 340, 116, z.col.ink2, 1.5);
      D.arrow(z.g, 390, 86, 418, 92, z.col.ink2, 1.5); D.arrow(z.g, 390, 138, 418, 104, z.col.ink2, 1.5); D.arrow(z.g, 510, 95, 528, 95, z.col.ink2, 1.5);
      const verdict = tooOld ? 'nvcc stops: CUDA 13 has no Volta, Pascal or Maxwell targets.'
        : sassOk ? `The driver loads the sm_${sass} SASS. It runs at once.`
        : ptxOk ? `No SASS fits, so the driver compiles compute_${ptx} PTX for sm_${gcc} on the first launch (a short delay, then cached).`
        : 'Nothing fits this GPU: "no kernel image is available for execution on the device".';
      W(z, 'Rule: SASS sm_XY runs on the same major number with an equal or newer minor.', 16, 196, { s: 11.5, c: z.col.ink2 });
      W(z, 'PTX compute_XY can be compiled by the driver for any GPU at XY or newer.', 16, 214, { s: 11.5, c: z.col.ink2 });
      W(z, s >= 5 ? verdict : '', 16, 240, { s: 12, b: true, c: tooOld || !(sassOk || ptxOk) ? z.col.red : z.col.green });
      const say = [
        'You write one .cu file with host code and kernels mixed together.',
        'nvcc splits the file. Host code goes to the normal C++ compiler, device code stays with nvcc.',
        ptx ? `Device code becomes PTX, a virtual assembly. compute_${ptx} PTX is kept inside the program.` : 'Device code becomes PTX first, but no PTX is kept in the program because you did not ask for it.',
        tooOld ? 'ptxas cannot build this target with CUDA 13. Use a 12.x toolkit for that GPU.' : sass ? `ptxas turns the PTX into SASS for sm_${sass}, real machine code for one GPU family.` : 'No SASS is built, so only PTX can be used later.',
        'The linker packs host code, SASS and PTX into one fat binary program.',
        `The program starts on a ${gname} (sm_${gcc}). ${verdict}`];
      return say[s];
    }
  });

  /* ---------- 2.1 reading nvidia-smi field by field ---------- */
  const DRV = [[615, '13.4'], [610, '13.3'], [595, '13.2'], [590, '13.1'], [580, '13.0'], [575.51, '12.9'], [570.26, '12.8'], [560.28, '12.6'], [555.42, '12.5'], [550.54, '12.4'], [545.23, '12.3'], [535.54, '12.2'], [530.3, '12.1'], [525.6, '12.0']];
  const maxCuda = d => { for (const [v, c] of DRV) if (d >= v) return c; return 'older than 12.0'; };
  def('smiread', {
    title: 'Reading nvidia-smi one field at a time', sub: 'Change the numbers, then step through the table. Each step lights one field and says what it means.',
    W: 620, H: 230,
    params: [
      { k: 'drv', label: 'Driver version', v: 550.54, min: 520, max: 620, step: 0.01 },
      { k: 'tk', label: 'Toolkit from nvcc --version', type: 'select', v: '12.4', opts: ['12.0', '12.4', '12.8', '12.9', '13.0', '13.2', '13.4'].map(x => [x, x]) },
      { k: 'mem', label: 'Memory in use (MiB of 15360)', v: 0, min: 0, max: 15360, step: 10 },
      { k: 'util', label: 'GPU-Util (percent)', v: 0, min: 0, max: 100, step: 1 },
      { k: 'pw', label: 'Power now (W of 70)', v: 9, min: 0, max: 70, step: 1 }
    ],
    tips: [
      { t: 'An idle Colab T4: P8, 9 W, 0 percent. Step through every field.', set: { drv: 550.54, tk: '12.4', mem: 0, util: 0, pw: 9 }, play: true },
      { t: 'A busy kernel: 6000 MiB used, 98 percent, 68 W. The state moves to P0.', set: { mem: 6000, util: 98, pw: 68 }, play: true },
      { t: 'Toolkit 13.0 on driver 550.54: the CUDA Version field (12.4) is older than nvcc (13.0), so programs will not start.', set: { drv: 550.54, tk: '13.0' }, play: true }
    ],
    steps: () => 6,
    draw(z) {
      const { drv, tk, mem, util, pw } = z.p, s = z.step, mc = maxCuda(drv);
      const perf = util > 50 ? 'P0' : util > 0 ? 'P2' : 'P8';
      const ok = mc !== 'older than 12.0' && (Math.floor(+tk) < Math.floor(+mc) || (Math.floor(+tk) === Math.floor(+mc)));
      const F = [
        [16, 20, 280, 'Driver Version: ' + drv.toFixed(2)], [310, 20, 290, 'CUDA Version: ' + mc],
        [16, 70, 200, 'Name: Tesla T4'], [230, 70, 120, 'Perf: ' + perf], [360, 70, 240, 'Pwr: ' + pw + 'W / 70W'],
        [16, 120, 300, 'Memory: ' + mem + 'MiB / 15360MiB'], [330, 120, 270, 'GPU-Util: ' + util + '%']];
      const lit = [[0], [1], [2], [3, 4], [5], [6], []][s] || [];
      F.forEach(([x, y, w, t], i) => {
        const on = lit.includes(i);
        D.rect(z.g, x, y, w, 36, { fill: on ? z.col.cv : z.col.bg, stroke: z.col.line });
        W(z, t, x + 10, y + 23, { s: 13, mono: true, c: on ? '#fff' : z.col.ink });
      });
      W(z, `nvcc --version: release ${tk}`, 16, 190, { s: 13, mono: true, b: s === 6 });
      W(z, s === 6 ? (ok ? 'Driver and toolkit agree.' : 'Driver too old for this toolkit.') : '', 330, 190, { s: 13, b: true, c: ok ? z.col.green : z.col.red });
      const say = [
        'Start with the driver. It is the program from NVIDIA that lets the system use the card.',
        `CUDA Version ${mc} is the newest CUDA this driver can run. It is a ceiling, not the toolkit you installed.`,
        'The name tells you the GPU. A Tesla T4 has compute capability 7.5, so you build with -arch=sm_75.',
        `Perf ${perf} is the power state. P0 is full speed and P8 is idle. ${pw} W of a 70 W cap is ${fmt(100 * pw / 70)} percent.`,
        `Memory use is ${fmt(mem)} of 15360 MiB, so ${fmt(15360 - mem)} MiB is free for your arrays.`,
        `GPU-Util ${util} percent is how often a kernel was running in the last sample. ${util < 20 ? 'Low use while your program runs means the GPU is waiting.' : 'High use means kernels keep it busy.'}`,
        ok ? `The check passes. nvcc ${tk} is covered by a driver that runs CUDA ${mc} (${Math.floor(+tk) === 13 ? '13.x needs 580 or newer' : '12.x needs 525 or newer'}).` : `The check fails. nvcc ${tk} needs a driver of ${Math.floor(+tk) === 13 ? '580' : '525'} or newer, and this one is ${drv.toFixed(2)}.`];
      return say[s];
    }
  });

  /* ---------- 2.1 driver against toolkit against GPU ---------- */
  def('drvcheck', {
    title: 'Will it run? Driver, toolkit and GPU', sub: 'Pick a driver, a toolkit and a GPU. Step through the three checks NVIDIA\u2019s release notes describe.',
    W: 620, H: 210,
    params: [
      { k: 'drv', label: 'Driver on the machine', v: 570, min: 500, max: 620, step: 1 },
      { k: 'tk', label: 'Toolkit you install', type: 'select', v: '13.0', opts: ['12.0', '12.4', '12.8', '12.9', '13.0', '13.2', '13.4'].map(x => [x, 'CUDA ' + x]) },
      { k: 'cc', label: 'GPU compute capability', type: 'select', v: '75', opts: [['61', 'GTX 1080 (6.1)'], ['70', 'V100 (7.0)'], ['75', 'T4 (7.5)'], ['86', 'RTX 3090 (8.6)'], ['90', 'H100 (9.0)'], ['100', 'B200 (10.0)'], ['120', 'RTX 5090 (12.0)']] }
    ],
    tips: [
      { t: 'Driver 570 with CUDA 13.0: 570 is below 580, so the first check fails.', set: { drv: 570, tk: '13.0', cc: '75' }, play: true },
      { t: 'A GTX 1080 (Pascal) with CUDA 13: the driver is fine but CUDA 13 cannot build for Pascal. Pick 12.9.', set: { drv: 600, tk: '13.0', cc: '61' }, play: true },
      { t: 'An RTX 5090 (Blackwell, 12.0) with CUDA 12.4: Blackwell support arrived in 12.8.', set: { drv: 600, tk: '12.4', cc: '120' }, play: true },
      { t: 'All green: driver 600, CUDA 13.0, T4.', set: { drv: 600, tk: '13.0', cc: '75' }, play: true }
    ],
    steps: () => 3,
    draw(z) {
      const { drv, tk } = z.p, cc = +z.p.cc, s = z.step, maj = Math.floor(+tk), need = maj === 13 ? 580 : 525;
      const c1 = drv >= need, c2 = maj === 13 ? cc >= 75 : cc >= 50, c3 = cc < 100 || +tk >= 12.8;
      const rows = [
        [`Driver ${drv} against the ${maj}.x minimum ${need}`, c1],
        [`CUDA ${tk} can build for compute ${cc / 10}`, c2],
        [`CUDA ${tk} knows ${cc >= 100 ? 'Blackwell' : 'this GPU family'}`, c3]];
      rows.forEach(([t, ok], i) => {
        const on = s > i;
        D.rect(z.g, 16, 16 + i * 52, 470, 40, { fill: on ? (ok ? z.col.green : z.col.red) : z.col.bg, stroke: z.col.line });
        W(z, `${i + 1}. ${t}`, 28, 41 + i * 52, { s: 13, c: on ? '#fff' : z.col.ink });
        W(z, on ? (ok ? 'pass' : 'fail') : '?', 540, 41 + i * 52, { s: 14, b: true, a: 'center', c: on ? (ok ? z.col.green : z.col.red) : z.col.ink2 });
      });
      const all = c1 && c2 && c3;
      W(z, s === 3 ? (all ? 'It will run.' : 'Fix the red check first.') : '', 16, 190, { s: 14, b: true, c: all ? z.col.green : z.col.red });
      const say = [
        'Three checks decide if a CUDA program builds and runs. Press Step to make them one by one.',
        c1 ? `The driver is new enough. Any ${maj}.x toolkit runs on driver ${need} or newer.` : `The driver is too old. A ${maj}.x toolkit needs driver ${need} or newer, so update the driver or pick a 12.x toolkit.`,
        c2 ? 'The toolkit can compile for this GPU.' : 'The toolkit cannot compile for this GPU. CUDA 13.0 removed Maxwell, Pascal and Volta, so use CUDA 12.x.',
        c3 ? (all ? 'Every check is green, so the program will build and run.' : 'The toolkit knows this family, but an earlier check failed.') : 'This toolkit predates Blackwell. CUDA 12.8 was the first with sm_100 and sm_120.'];
      return say[s];
    }
  });
})();

/* ---------- 5.6 warp primitives: shuffles, ballots, cooperative groups tiles ---------- */
(() => {
  const { def, D } = CVZ, { fmt, W } = CUDAZ, { box, nums } = CUDAZ2;
  def('shuffle', {
    title: 'Warp shuffles: lanes read each other\u2019s registers', sub: 'Each row is one shuffle step. Arrows show which lane each lane reads from. Grey numbers are lanes whose result nobody uses.',
    W: 640, H: 300,
    params: [
      { k: 'mode', label: 'Pattern', type: 'select', v: 'down', opts: [['down', '__shfl_down_sync: reduce into lane 0'], ['xor', '__shfl_xor_sync: every lane gets the sum'], ['up', '__shfl_up_sync: inclusive scan'], ['idx', '__shfl_sync: broadcast one lane']] },
      { k: 'L', label: 'Lanes shown (a real warp has 32)', type: 'select', v: '8', opts: [['8', '8'], ['16', '16'], ['32', '32']] },
      { k: 'vals', label: 'Lane values (missing ones are filled with 1, 2, 3 ...)', type: 'text', v: '3, 1, 7, 0, 4, 1, 6, 3' },
      { k: 'src', label: 'Source lane for the broadcast', v: 0, min: 0, max: 31, step: 1, show: p => p.mode === 'idx' }
    ],
    tips: [
      { t: 'Down: offsets 4, 2, 1 on 8 lanes. Lane 0 ends with 25, the others hold partial or junk sums.', set: { mode: 'down', L: '8', vals: '3, 1, 7, 0, 4, 1, 6, 3' }, play: true },
      { t: 'Xor butterfly: every lane swaps with a partner, so every lane ends with 25.', set: { mode: 'xor', L: '8' }, play: true },
      { t: 'Up: lane l adds lane l − d. The last row is the inclusive scan 3, 4, 11, 11, 15, 16, 22, 25.', set: { mode: 'up', L: '8' }, play: true },
      { t: 'A full warp of 32 lanes with values 1 to 32: five steps, total 528.', set: { mode: 'xor', L: '32', vals: '' }, play: true },
      { t: 'Broadcast lane 5 to all lanes in one step.', set: { mode: 'idx', L: '8', src: 5 }, play: true }
    ],
    steps: z => z.p.mode === 'idx' ? 1 : Math.log2(+z.p.L),
    draw(z) {
      const L = +z.p.L, mode = z.p.mode, g = z.g, src0 = Math.min(z.p.src, L - 1);
      const given = nums(z.p.vals, L), v0 = Array.from({ length: L }, (_, i) => i < given.length ? given[i] : i + 1);
      const rows = [[v0.slice(), [], v0.map(() => true), 'start: every lane holds one value']];
      let v = v0.slice(), good = v0.map(() => true);
      if (mode === 'idx') rows.push([v.map(() => v[src0]), v.map((_, l) => [src0, l]), good, `__shfl_sync(mask, v, ${src0}): every lane reads lane ${src0}`]);
      else {
        const ds = []; if (mode === 'up') for (let d = 1; d < L; d *= 2) ds.push(d); else for (let d = L / 2; d >= 1; d /= 2) ds.push(d);
        for (const d of ds) {
          const ed = [], nv = v.slice(), ng = good.slice();
          for (let l = 0; l < L; l++) {
            if (mode === 'down') { const s = l + d < L ? l + d : l; ed.push([s, l]); nv[l] = v[l] + v[s]; ng[l] = good[l] && l + d < L && good[s]; }
            if (mode === 'xor') { const s = l ^ d; ed.push([s, l]); nv[l] = v[l] + v[s]; }
            if (mode === 'up') { if (l >= d) { ed.push([l - d, l]); nv[l] = v[l] + v[l - d]; } }
          }
          v = nv; good = ng;
          rows.push([v.slice(), ed, good.slice(), mode === 'down' ? `offset ${d}: lane l adds lane l + ${d}` : mode === 'xor' ? `mask bit ${d}: lane l adds lane l XOR ${d}` : `distance ${d}: lanes ${d} and up add lane l − ${d}`]);
        }
      }
      const cw = Math.min(76, 608 / L), rh = Math.min(66, 284 / rows.length), sh = Math.min(z.step, rows.length - 1), fs = cw >= 30 ? 13 : cw >= 18 ? 10 : 8;
      for (let r = 0; r <= sh; r++) {
        const [vals, ed, ok, lab] = rows[r], y = 8 + r * rh, cy = y + rh - 26;
        if (r === sh) ed.forEach(([s, t]) => { if (s !== t) D.line(g, 16 + s * cw + cw / 2, cy - rh + 22, 16 + t * cw + cw / 2, cy, z.col.orange, 1.2); });
        g.save(); g.font = `${r === sh ? 800 : 600} 12px Nunito, system-ui, sans-serif`; const tw = g.measureText(lab).width; g.restore();
        D.rect(g, 14, cy - 19, tw + 6, 15, { fill: z.col.surf || z.col.bg });
        W(z, lab, 16, cy - 7, { s: 12, c: r === sh ? z.col.cv : z.col.ink2, b: r === sh });
        for (let l = 0; l < L; l++) {
          const hit = ed.some(e => e[1] === l && e[0] !== l) && r === sh, junk = !ok[l] && mode === 'down';
          D.rect(g, 16 + l * cw, cy, cw - 2, 22, { fill: hit ? (junk ? z.col.line : z.col.green) : z.col.bg, stroke: z.col.line, w: 0.5 });
          W(z, String(vals[l]), 16 + l * cw + (cw - 2) / 2, cy + 15, { s: fs, a: 'center', mono: true, c: junk ? z.col.ink2 : hit ? '#fff' : z.col.ink });
        }
      }
      const sum = v0.reduce((a, b) => a + b, 0), last = rows[sh][0];
      if (z.step === 0) return `Every lane starts with its own value. The ${L} values add up to ${fmt(sum)}. Press Step to run the first shuffle.`;
      const tail = { down: `Lane 0 holds ${fmt(last[0])}${sh === rows.length - 1 ? `, the full sum ${fmt(sum)}` : ''}.`, xor: `Every lane holds a partial sum of its group of ${2 ** sh} lanes${sh === rows.length - 1 ? `, and now every lane has the full sum ${fmt(sum)}` : ''}.`, up: `Lane l now holds the sum of up to ${2 ** sh} values ending at l.`, idx: `Every lane now holds ${fmt(last[0])}, the value of lane ${src0}.` }[mode];
      return `${rows[sh][3].replace(/^./, c => c.toUpperCase())}. ${tail} That took ${sh} shuffle${sh > 1 ? 's' : ''}, and a full warp needs ${mode === 'idx' ? 1 : 5}.`;
    }
  });

  def('ballot', {
    title: 'Warp votes and one atomic per warp', sub: 'Lanes vote on a question. The ballot packs the answers into one 32 bit number. The leader then reserves slots for the whole warp.',
    W: 640, H: 330,
    params: [
      { k: 'vals', label: 'Lane values (32, others filled with 0)', type: 'text', v: '5 -2 8 0 3 -7 1 9 -1 4 0 6 -3 2 7 -5 0 1 -4 8 2 -6 3 0 9 -8 1 5 -2 0 4 6' },
      { k: 't', label: 'Question: is the value above', v: 0, min: -9, max: 9, step: 1 },
      { k: 'n', label: 'Live lanes (i < n), the rest are past the end', v: 32, min: 1, max: 32, step: 1 },
      { k: 'base', label: 'Counter value before the warp\u2019s atomic', v: 100, min: 0, max: 1000, step: 1 }
    ],
    tips: [
      { t: 'Keep positive values. 18 lanes vote yes, one atomic reserves 18 slots starting at 100.', set: { t: 0, n: 32 }, play: true },
      { t: 'Only 20 lanes have data. The live mask is 0x000fffff and lanes 20 to 31 never vote.', set: { t: 0, n: 20 }, play: true },
      { t: 'Ask "above 8?": only lanes 7 and 24 vote yes, so the leader is lane 7.', set: { t: 8, n: 32 }, play: true },
      { t: 'Ask "above 9?": nobody votes yes, __any_sync is false, and no atomic is needed.', set: { t: 9, n: 32 }, play: true }
    ],
    steps: () => 5,
    draw(z) {
      const { t, n, base } = z.p, s = z.step, g = z.g;
      const given = nums(z.p.vals, 32), v = Array.from({ length: 32 }, (_, i) => i < given.length ? given[i] : 0);
      const live = n >= 32 ? 0xffffffff : (2 ** n - 1), yes = v.map((x, l) => l < n && x > t);
      let m = 0; yes.forEach((y, l) => { if (y) m += 2 ** l; });
      const cnt = yes.filter(Boolean).length, leader = yes.indexOf(true);
      const hex = x => '0x' + (x >>> 0).toString(16).padStart(8, '0');
      const cw = 38, x0 = 16, RH = 58;
      const row = (k, label, cell) => { const y = 16 + k * RH; W(z, label, x0, y + 8, { s: 11, b: true, c: z.col.ink2 }); for (let l = 0; l < 32; l++) { const [txt, fill, ink] = cell(l), yy = y + 13 + (l >= 16 ? 21 : 0), xx = x0 + (l % 16) * cw; D.rect(g, xx, yy, cw - 2, 19, { fill, stroke: z.col.line, w: 0.5 }); W(z, txt, xx + cw / 2 - 1, yy + 14, { s: 11, a: 'center', mono: true, c: ink || z.col.ink }); } };
      row(0, 'lane values: lanes 0 to 15 on top, 16 to 31 below', l => [String(v[l]), l < n ? z.col.bg : z.col.line, l < n ? z.col.ink : z.col.ink2]);
      if (s >= 1) row(1, `live mask = __ballot_sync(0xffffffff, i < n) = ${hex(live)}`, l => [l < n ? '1' : '0', l < n ? z.col.teal : z.col.bg, l < n ? '#fff' : z.col.ink2]);
      if (s >= 2) row(2, `ballot of v > ${t} = ${hex(m)}`, l => [yes[l] ? '1' : '0', yes[l] ? z.col.green : z.col.bg, yes[l] ? '#fff' : z.col.ink2]);
      const rk = l => { let r = 0; for (let k = 0; k < l; k++) if (yes[k]) r++; return r; };
      if (s >= 4) row(3, 'rank = popc(ballot AND lanes below me)', l => yes[l] ? [String(rk(l)), l === leader ? z.col.orange : z.col.cv, '#fff'] : ['', z.col.bg]);
      if (s >= 5 && cnt) row(4, `slot = base ${base} + rank`, l => yes[l] ? [String(base + rk(l)), z.col.purple, '#fff'] : ['', z.col.bg]);
      if (s >= 3) W(z, `popc = ${cnt}   any = ${cnt > 0}   all = ${cnt === n}   leader = ${leader}`, x0, 318, { s: 12, mono: true, b: true, c: z.col.cv });
      const say = [
        `Each of the 32 lanes holds one value. The warp will ask "is my value above ${t}?".`,
        `The live mask comes first. It names the ${n} lanes that have data, and it is made before any branch so every lane takes part.`,
        `Each live lane votes. The ballot packs the ${cnt} yes votes into the single number ${hex(m)}, and every lane gets a copy.`,
        cnt ? `Counting is free now. __popc gives ${cnt} yes votes, __ffs − 1 picks lane ${leader} as leader, and all is ${cnt === n}.` : 'Nobody voted yes. __any_sync is false, so the warp skips the atomic altogether.',
        cnt ? `Each yes lane counts the yes lanes below it. That rank is its place among the warp\u2019s kept values, from 0 to ${cnt - 1}.` : 'With no yes votes there are no ranks to compute.',
        cnt ? `The leader does one atomicAdd(count, ${cnt}) and gets back ${base}. A shuffle shares it, and each lane writes at ${base} + rank. That is 1 atomic instead of ${cnt}.` : 'No atomic and no writes: the cheapest case.'];
      return say[s];
    }
  });

  def('cgtiles', {
    title: 'Cooperative groups: cutting a block into tiles', sub: 'tiled_partition<N> splits the block into tiles of N threads. Pick a thread to see its ranks.',
    W: 640, H: 300,
    params: [
      { k: 'B', label: 'Threads in the block', v: 128, min: 32, max: 256, step: 32 },
      { k: 'N', label: 'Tile size N', type: 'select', v: '16', opts: [['4', '4'], ['8', '8'], ['16', '16'], ['32', '32 (a warp)']] },
      { k: 't', label: 'Look at thread (block.thread_rank())', v: 37, min: 0, max: 255, step: 1 }
    ],
    tips: [
      { t: 'Tiles of 16 in a 128 thread block: 8 tiles. Thread 37 is rank 5 in tile 2.', set: { B: 128, N: '16', t: 37 }, play: true },
      { t: 'Tiles of 32 are warps. Thread 200 of a 256 block is in tile 6 at rank 8.', set: { B: 256, N: '32', t: 200 }, play: true },
      { t: 'Tiles of 4 make 64 little groups in a 256 block, each reduced in 2 shuffle steps.', set: { B: 256, N: '4', t: 9 }, play: true }
    ],
    steps: () => 4,
    draw(z) {
      const B = z.p.B, N = +z.p.N, t = Math.min(z.p.t, B - 1), s = z.step, g = z.g;
      const tile = Math.floor(t / N), rank = t % N, cw = 18, rows = B / 32, cols = [z.col.cv, z.col.purple, z.col.teal, z.col.orange];
      for (let i = 0; i < B; i++) {
        const r = Math.floor(i / 32), c = i % 32, tl = Math.floor(i / N);
        let fill = z.col.bg;
        if (s >= 2) fill = cols[tl % 4];
        if (s >= 3 && tl !== tile) fill = z.col.bg;
        D.rect(g, 16 + c * cw, 24 + r * 22, cw - 1, 20, { fill, stroke: i === t && s >= 3 ? z.col.red : z.col.line, w: i === t && s >= 3 ? 2.5 : 0.5 });
        if (s >= 3 && tl === tile) W(z, String(i % N), 16 + c * cw + 8, 24 + r * 22 + 14, { s: 9, a: 'center', mono: true, c: '#fff' });
      }
      W(z, `block of ${B} threads, ${rows} warp${rows > 1 ? 's' : ''} (one row each)`, 16, 14, { s: 11, b: true, c: z.col.ink2 });
      const y = 24 + rows * 22 + 22;
      if (s >= 1) W(z, `cg::thread_block block = cg::this_thread_block();  block.size() = ${B}`, 16, y, { s: 11.5, mono: true });
      if (s >= 2) W(z, `auto tile = cg::tiled_partition<${N}>(block);  ${B / N} tiles of ${N}`, 16, y + 20, { s: 11.5, mono: true });
      if (s >= 3) W(z, `thread ${t}: tile.meta_group_rank() = ${tile}, tile.thread_rank() = ${rank}`, 16, y + 40, { s: 11.5, mono: true, c: z.col.red });
      if (s >= 4) W(z, `cg::reduce(tile, v, cg::plus<float>()) takes log\u2082 ${N} = ${Math.log2(N)} shuffle steps`, 16, y + 60, { s: 11.5, mono: true, c: z.col.green });
      const say = [
        `A block of ${B} threads starts as one flat list. The hardware runs it as ${rows} warps of 32.`,
        'this_thread_block() names the whole block as an object. Its sync() is the same barrier as __syncthreads().',
        `tiled_partition<${N}> cuts the block into ${B / N} tiles of ${N} threads. Each colour is one tile${N < 32 ? ', and several tiles share a warp' : ', and each tile is exactly one warp'}.`,
        `Thread ${t} sits in tile ${t} ÷ ${N} = ${tile} at rank ${t} mod ${N} = ${rank}. Code inside the tile only ever sees ranks 0 to ${N - 1}.`,
        `Each tile reduces on its own in ${Math.log2(N)} steps, with no mask to write. Tile size must be a power of two up to 32 for these shuffle based tiles.`];
      return say[s];
    }
  });
})();

/* ---------- 6.1 sparse matrices: storage formats and load imbalance ---------- */
(() => {
  const { def, D } = CVZ, { fmt, W } = CUDAZ, { nums } = CUDAZ2;
  const parseM = t => String(t).split(/\n|;|\//).map(r => nums(r, 6)).filter(r => r.length).slice(0, 6);
  def('sparsefmt', {
    title: 'Sparse storage formats, one entry at a time', sub: 'Type a small matrix (rows on new lines or separated by /). Step to place each stored entry and watch the arrays fill.',
    W: 640, H: 300,
    params: [
      { k: 'm', label: 'Matrix (up to 6 × 6)', type: 'area', v: '3 0 1 0\n0 4 0 0\n2 0 5 9\n0 0 0 6' },
      { k: 'f', label: 'Format', type: 'select', v: 'csr', opts: [['coo', 'COO: row, column, value'], ['csr', 'CSR: row pointers'], ['ell', 'ELL: padded, column major'], ['jds', 'JDS: rows sorted by length'], ['hyb', 'HYB: ELL of width K plus COO']] },
      { k: 'K', label: 'ELL width K for HYB', v: 1, min: 1, max: 6, step: 1, show: p => p.f === 'hyb' }
    ],
    tips: [
      { t: 'CSR of the lesson matrix: rowPtr 0, 2, 3, 6, 7. Step through the 7 entries.', set: { f: 'csr' }, play: true },
      { t: 'ELL pads every row to 3 and stores column by column. Watch the slots fill down, not across.', set: { f: 'ell' }, play: true },
      { t: 'JDS sorts rows by length (row 2 first), then stores without padding.', set: { f: 'jds' }, play: true },
      { t: 'HYB with K = 1: one entry per row in ELL, the 3 extra entries of rows 0 and 2 go to COO.', set: { f: 'hyb', K: 1 }, play: true },
      { t: 'One long row: ELL pads every row to 6. Compare the storage line for ELL and CSR.', set: { m: '1 0 0 0 0 0\n0 2 0 0 0 0\n3 4 5 6 7 8\n0 0 0 9 0 0', f: 'ell' }, play: true }
    ],
    steps: z => {
      const A = parseM(z.p.m), m = A.length, len = A.map(r => r.filter(v => v).length), K = Math.max(1, ...len);
      if (z.p.f === 'ell') return m * K;
      return len.reduce((a, b) => a + b, 0);
    },
    draw(z) {
      const A = parseM(z.p.m), m = A.length, n = Math.max(...A.map(r => r.length)), g = z.g, f = z.p.f, s = z.step;
      const ent = []; A.forEach((r, i) => r.forEach((v, j) => { if (v) ent.push([i, j, v]); }));
      const nnz = ent.length, len = A.map(r => r.filter(v => v).length), K = Math.max(1, ...len), HK = Math.min(z.p.K, K);
      /* the order in which this format stores entries: list of [row, col, val, array slot label] */
      let order = [], arrays = [];
      const rowPtr = [0]; len.forEach(l => rowPtr.push(rowPtr[rowPtr.length - 1] + l));
      const byRow = A.map((r, i) => ent.filter(e => e[0] === i));
      if (f === 'coo' || f === 'csr') order = ent.map(e => e.concat([0]));
      if (f === 'ell') { for (let j = 0; j < K; j++) for (let i = 0; i < m; i++) order.push(byRow[i][j] ? byRow[i][j].concat([0]) : [i, -1, 0, 1]); }
      const perm = [...Array(m).keys()].sort((a, b) => len[b] - len[a] || a - b);
      if (f === 'jds') { for (let j = 0; j < K; j++) perm.forEach(i => { if (byRow[i][j]) order.push(byRow[i][j].concat([0])); }); }
      if (f === 'hyb') { for (let j = 0; j < HK; j++) for (let i = 0; i < m; i++) order.push(byRow[i][j] ? byRow[i][j].concat([0]) : [i, -1, 0, 1]); byRow.forEach(r => r.slice(HK).forEach(e => order.push(e.concat([2])))); }
      const shown = order.slice(0, s);
      /* the matrix */
      const cs = Math.min(34, 200 / Math.max(m, n));
      for (let i = 0; i < m; i++) for (let j = 0; j < n; j++) {
        const v = A[i][j] || 0, done = shown.some(e => e[0] === i && e[1] === j), cur = s > 0 && order[s - 1][0] === i && order[s - 1][1] === j;
        D.rect(g, 16 + j * cs, 26 + i * cs, cs - 2, cs - 2, { fill: cur ? z.col.orange : done ? z.col.green : v ? z.col.bg : 'transparent', stroke: z.col.line, w: 0.5 });
        W(z, v ? String(v) : '·', 16 + j * cs + cs / 2 - 1, 26 + i * cs + cs / 2 + 4, { s: 12, a: 'center', mono: true, c: cur || done ? '#fff' : v ? z.col.ink : z.col.ink2 });
      }
      W(z, `${m} × ${n}, ${nnz} non zeros`, 16, 16, { s: 11, b: true, c: z.col.ink2 });
      /* the arrays */
      const ax = 250, aw = 374;
      const arr = (y, name, items) => {
        W(z, name, ax, y - 4, { s: 11, b: true, c: z.col.ink2 });
        const cw = Math.min(30, aw / Math.max(1, items.length));
        items.forEach((it, k) => { const [txt, on] = it; D.rect(g, ax + k * cw, y, cw - 1, 20, { fill: on === 2 ? z.col.orange : on ? z.col.cv : z.col.bg, stroke: z.col.line, w: 0.5 }); W(z, txt, ax + k * cw + cw / 2, y + 14, { s: cw > 22 ? 11 : 9, a: 'center', mono: true, c: on ? '#fff' : z.col.ink2 }); });
      };
      const cell = (k, v, list) => [k < list.length && k < s ? String(v) : '', k === s - 1 ? 2 : k < s ? 1 : 0];
      if (f === 'coo') { arr(40, 'row', order.map((e, k) => cell(k, e[0], order))); arr(90, 'col', order.map((e, k) => cell(k, e[1], order))); arr(140, 'val', order.map((e, k) => cell(k, e[2], order))); }
      if (f === 'csr') {
        const rowsDone = new Set(shown.map(e => e[0]));
        arr(40, 'rowPtr (m + 1)', rowPtr.map((v, i) => [String(v), i === 0 || rowsDone.has(i - 1) && shown.length >= v ? 1 : 0]));
        arr(90, 'col', order.map((e, k) => cell(k, e[1], order))); arr(140, 'val', order.map((e, k) => cell(k, e[2], order)));
      }
      if (f === 'ell' || f === 'hyb') {
        const ell = order.filter(e => e[3] !== 2), coo = order.filter(e => e[3] === 2), kk = f === 'ell' ? K : HK;
        arr(40, `ELL col, column major (${m} × ${kk}, * = padding)`, ell.map((e, k) => [k < s ? (e[3] ? '*' : String(e[1])) : '', k === s - 1 ? 2 : k < s ? 1 : 0]));
        arr(90, 'ELL val', ell.map((e, k) => [k < s ? (e[3] ? '0' : String(e[2])) : '', k === s - 1 ? 2 : k < s ? 1 : 0]));
        if (f === 'hyb') { const off = ell.length; arr(140, 'COO row', coo.map((e, k) => cell(k + off, e[0], order))); arr(190, 'COO col, val', coo.map((e, k) => cell(k + off, `${e[1]},${e[2]}`, order))); }
      }
      if (f === 'jds') {
        const jd = [0]; for (let j = 0; j < K; j++) jd.push(jd[j] + len.filter(l => l > j).length);
        arr(40, 'perm (rows, longest first)', perm.map(i => [String(i), 1])); arr(90, 'jdPtr (K + 1)', jd.map(v => [String(v), 1]));
        arr(140, 'col', order.map((e, k) => cell(k, e[1], order))); arr(190, 'val', order.map((e, k) => cell(k, e[2], order)));
      }
      const words = { COO: 3 * nnz, CSR: 2 * nnz + m + 1, ELL: 2 * m * K, JDS: 2 * nnz + m + K + 1 };
      W(z, `words: COO ${words.COO}   CSR ${words.CSR}   ELL ${words.ELL}   JDS ${words.JDS}   dense ${m * n}`, 16, 286, { s: 12, mono: true, b: true, c: z.col.cv });
      if (s === 0) return `Nothing is stored yet. This ${m} × ${n} matrix has ${nnz} non zeros, and the ${f.toUpperCase()} format will store ${f === 'ell' ? m * K + ' slots including padding' : nnz + ' entries'}.`;
      const e = order[s - 1];
      if (e[3] === 1) return `This slot is padding. Row ${e[0]} has only ${len[e[0]]} entries, but ELL gives every row ${f === 'ell' ? K : HK} slots, so slot ${s - 1} holds a dummy.`;
      const where = f === 'ell' || (f === 'hyb' && e[3] !== 2) ? `ELL slot ${s - 1} (entry ${Math.floor((s - 1) / m)} of row ${e[0]}, column major)` : f === 'hyb' ? 'the COO overflow list' : f === 'jds' ? `position ${s - 1}, in the jagged diagonal of entry ${byRow[e[0]].findIndex(q => q[1] === e[1])} of each sorted row` : `position ${s - 1}`;
      return `Entry (${e[0]}, ${e[1]}) = ${e[2]} is stored at ${where}. ${f === 'csr' ? `Row ${e[0]} owns positions ${rowPtr[e[0]]} to ${rowPtr[e[0] + 1] - 1}.` : f === 'coo' ? 'COO keeps the row number of every entry.' : ''}`;
    }
  });

  def('spmvrow', {
    title: 'One warp, 32 rows: a thread per row or a warp per row', sub: 'Top: each lane gets one row and the warp waits for the longest. Bottom: the warp takes the rows one after another, 32 entries per step plus 5 shuffles.',
    W: 640, H: 290,
    params: [
      { k: 'lens', label: 'Row lengths (32 rows, missing ones copy the last)', type: 'text', v: '3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 300' },
      { k: 'show', label: 'Show the faster choice', type: 'check', v: false, reveal: true }
    ],
    tips: [
      { t: 'One celebrity row of 300 among 31 rows of 3: the thread per row warp waits 300 steps.', set: { lens: '3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 300' }, play: true },
      { t: 'Even short rows of 5 (like a stencil or FEM mesh): a thread per row wins easily.', set: { lens: '5' }, play: true },
      { t: 'Every row has 200 entries: a warp per row reads each row in 7 coalesced steps.', set: { lens: '200' }, play: true },
      { t: 'A power law mix, like a social graph.', set: { lens: '1 2 1 4 1 1 3 1 2 1 1 8 1 2 1 1 40 1 1 2 1 3 1 1 1 2 1 1 120 1 2 1' }, play: true }
    ],
    steps: () => 10,
    draw(z) {
      const g = z.g, s = z.step, raw = nums(z.p.lens, 32).map(v => Math.max(0, Math.round(v)));
      const L = Array.from({ length: 32 }, (_, i) => raw.length ? (i < raw.length ? raw[i] : raw[raw.length - 1]) : 1);
      const work = L.reduce((a, b) => a + b, 0), Tt = Math.max(...L), segs = L.map(l => Math.ceil(l / 32) + 5), Tw = segs.reduce((a, b) => a + b, 0);
      const T = Math.max(Tt, Tw), now = T * s / 10, sx = 520 / T, X = 100;
      W(z, 'thread per row', 16, 24, { s: 11.5, b: true });
      W(z, `${fmt(Tt)} steps`, 16, 40, { s: 11, c: z.col.ink2 });
      L.forEach((l, i) => {
        const y = 10 + i * 4.6;
        D.rect(g, X, y, Math.max(2, l * sx), 3.6, { fill: z.col.line });
        D.rect(g, X, y, Math.max(now > 0 ? 2 : 0, Math.min(l, now) * sx), 3.6, { fill: now >= l ? z.col.cv : z.col.green });
      });
      D.line(g, X + Tt * sx, 10, X + Tt * sx, 146, z.col.red, 1.5, [4, 3]);
      W(z, 'warp per row', 16, 196, { s: 11.5, b: true });
      W(z, `${fmt(Tw)} steps`, 16, 212, { s: 11, c: z.col.ink2 });
      let t0 = 0;
      segs.forEach((d, i) => { D.rect(g, X + t0 * sx, 184, Math.max(1, d * sx - 1), 26, { fill: t0 + d <= now ? (i % 2 ? z.col.cv : z.col.purple) : t0 < now ? z.col.orange : z.col.bg, stroke: z.col.line, w: 0.4 }); t0 += d; });
      D.line(g, X + now * sx, 8, X + now * sx, 220, z.col.ink, 1);
      W(z, `time ${fmt(Math.round(now))} of ${fmt(T)} steps`, X, 244, { s: 12, b: true, c: z.col.cv });
      const et = 100 * work / (32 * Tt), ew = 100 * work / (32 * Tw);
      W(z, `lane efficiency: thread per row ${fmt(Math.round(et * 10) / 10)} %, warp per row ${fmt(Math.round(ew * 10) / 10)} %`, X, 266, { s: 12, c: z.col.ink2 });
      const win = Tt < Tw ? 'a thread per row' : Tt > Tw ? 'a warp per row' : 'neither';
      const head = s === 0 ? `The warp starts on 32 rows holding ${fmt(work)} non zeros.` : s < 10 ? `At step ${fmt(Math.round(now))} the thread per row warp has ${L.filter(l => l > now).length} of 32 lanes still working.` : 'Both ways are finished.';
      return `${head} A thread per row takes as long as the longest row (${fmt(Tt)} steps), and a warp per row takes ⌈len ÷ 32⌉ + 5 steps for each row in turn (${fmt(Tw)} steps).${z.p.show ? ` Here <b>${win}</b> is faster.` : ''}`;
    }
  });
})();

/* ---------- 6.2 merging and sorting: co-rank search, radix passes, bitonic network ---------- */
(() => {
  const { def, D } = CVZ, { fmt, W } = CUDAZ, { nums } = CUDAZ2;
  const sorted = (t, max) => nums(t, max).sort((a, b) => a - b);
  def('corank', {
    title: 'Co-rank: where does output k split A and B?', sub: 'Each step is one round of the binary search. The orange bars mark how many items come from A (i) and from B (j = k − i).',
    W: 640, H: 270,
    params: [
      { k: 'A', label: 'Sorted A', type: 'text', v: '1 7 8 9 10' },
      { k: 'B', label: 'Sorted B', type: 'text', v: '7 10 10 12' },
      { k: 'k', label: 'Output position k', v: 6, min: 0, max: 24, step: 1 }
    ],
    tips: [
      { t: 'k = 6: the search starts at i = 5, j = 1 and both tests pass at once.', set: { A: '1 7 8 9 10', B: '7 10 10 12', k: 6 }, play: true },
      { t: 'k = 3: start at i = 3, too many from A, move down to i = 2.', set: { k: 3 }, play: true },
      { t: 'Long lists: A even numbers, B odd numbers, k = 9. Watch the gap halve.', set: { A: '0 2 4 6 8 10 12 14 16 18 20 22', B: '1 3 5 7 9 11 13 15 17 19 21 23', k: 9 }, play: true },
      { t: 'All of B is smaller than A: the answer is i = 0 for any k up to the length of B.', set: { A: '50 60 70', B: '1 2 3 4 5', k: 4 }, play: true }
    ],
    steps: z => { const A = sorted(z.p.A, 12), B = sorted(z.p.B, 12); return trace(A, B, Math.min(z.p.k, A.length + B.length)).length - 1; },
    draw(z) {
      const A = sorted(z.p.A, 12), B = sorted(z.p.B, 12), m = A.length, n = B.length, k = Math.min(z.p.k, m + n), g = z.g;
      const tr = trace(A, B, k), st = tr[Math.min(z.step, tr.length - 1)], [i, j, why] = st;
      const cw = Math.min(40, 560 / Math.max(m, n, 1));
      const arr = (y, name, a, cut, col) => {
        W(z, name, 16, y + 15, { s: 13, b: true });
        a.forEach((v, q) => { D.rect(g, 60 + q * cw, y, cw - 2, 24, { fill: q < cut ? col : z.col.bg, stroke: z.col.line, w: 0.5 }); W(z, String(v), 60 + q * cw + cw / 2 - 1, y + 16, { s: 12, a: 'center', mono: true, c: q < cut ? '#fff' : z.col.ink }); });
        D.line(g, 60 + cut * cw - 1, y - 6, 60 + cut * cw - 1, y + 30, z.col.orange, 3);
      };
      arr(30, 'A', A, i, z.col.cv);
      W(z, `i = ${i}`, 60 + i * cw + 4, 24, { s: 11, b: true, c: z.col.orange });
      arr(100, 'B', B, j, z.col.purple);
      W(z, `j = ${j}`, 60 + j * cw + 4, 94, { s: 11, b: true, c: z.col.orange });
      const C = []; let a = 0, b = 0; while (a < m || b < n) { if (b >= n || (a < m && A[a] <= B[b])) C.push([A[a++], 0]); else C.push([B[b++], 1]); }
      const cc = Math.min(40, 560 / Math.max(1, m + n));
      W(z, 'C', 16, 185, { s: 13, b: true });
      C.forEach(([v, src], q) => { D.rect(g, 60 + q * cc, 170, cc - 2, 24, { fill: q < k && z.step === tr.length - 1 ? (src ? z.col.purple : z.col.cv) : z.col.bg, stroke: z.col.line, w: 0.5 }); W(z, String(v), 60 + q * cc + cc / 2 - 1, 186, { s: 11, a: 'center', mono: true, c: q < k && z.step === tr.length - 1 ? '#fff' : z.col.ink2 }); });
      D.line(g, 60 + k * cc - 1, 164, 60 + k * cc - 1, 200, z.col.orange, 3);
      W(z, `k = ${k}`, 60 + k * cc + 4, 214, { s: 11, b: true, c: z.col.orange });
      const t1 = i > 0 && j < n ? `A[i − 1] = ${A[i - 1]} > B[j] = ${B[j]}?` : 'A[i − 1] > B[j]? (an edge, so no)';
      const t2 = j > 0 && i < m ? `B[j − 1] = ${B[j - 1]} ≥ A[i] = ${A[i]}?` : 'B[j − 1] ≥ A[i]? (an edge, so no)';
      W(z, `test 1: ${t1}    test 2: ${t2}`, 16, 252, { s: 12, mono: true, c: z.col.ink2 });
      return why;
    }
  });
  function trace(A, B, k) {
    const m = A.length, n = B.length;
    let i = Math.min(k, m), j = k - i, il = Math.max(0, k - n), jl = Math.max(0, k - m);
    const out = [[i, j, `The search starts with as many from A as possible: i = ${i}, j = ${j}. i can only lie between ${il} and ${Math.min(k, m)}.`]];
    for (let guard = 0; guard < 40; guard++) {
      if (i > 0 && j < n && A[i - 1] > B[j]) { const d = (i - il + 1) >> 1; jl = j; i -= d; j += d; out.push([i, j, `Too many came from A, because A[${i + d - 1}] = ${A[i + d - 1]} is bigger than B[${j - d}] = ${B[j - d]}. Move ${d} back: i = ${i}, j = ${j}.`]); }
      else if (j > 0 && i < m && B[j - 1] >= A[i]) { const d = (j - jl + 1) >> 1; il = i; i += d; j -= d; out.push([i, j, `Too many came from B, because B[${j + d - 1}] = ${B[j + d - 1]} is not smaller than A[${i - d}] = ${A[i - d]}. Move ${d} over: i = ${i}, j = ${j}.`]); }
      else { out.push([i, j, `Both tests pass, so the first ${k} outputs are A[0..${i}) and B[0..${j}). This thread can merge from here without asking anyone.`]); break; }
    }
    return out;
  }

  def('radix', {
    title: 'Radix sort, one bit per pass', sub: 'Each pass: flag the keys whose bit is 0, scan the flags, then scatter zeros first and ones after, keeping order.',
    W: 640, H: 280,
    params: [
      { k: 'keys', label: 'Keys (0 to 15, up to 16 of them)', type: 'text', v: '5 2 9 1 7 12 3 8' }
    ],
    tips: [
      { t: 'The lesson keys: four passes, one per bit. After bit 3 the list is sorted.', set: { keys: '5 2 9 1 7 12 3 8' }, play: true },
      { t: 'Equal keys stay in order: watch the two 6s and the two 3s.', set: { keys: '6 3 6 1 3 0 15 9' }, play: true },
      { t: 'Sixteen keys, a full shuffle of 0 to 15.', set: { keys: '11 4 14 0 7 2 13 9 5 15 1 8 3 12 6 10' }, play: true }
    ],
    steps: () => 12,
    draw(z) {
      const g = z.g, s = z.step;
      let keys = nums(z.p.keys, 16).map(v => Math.max(0, Math.min(15, Math.round(v))));
      const nK = keys.length, cw = Math.min(36, 560 / Math.max(1, nK));
      const b = Math.min(3, Math.floor(Math.max(0, s - 1) / 3)), sub = s === 0 ? -1 : (s - 1) % 3;
      for (let q = 0; q < b; q++) keys = splitBy(keys, q);
      const zero = keys.map(k => (k >> b) & 1 ? 0 : 1), before = []; let acc = 0; zero.forEach(f => { before.push(acc); acc += f; });
      const after = splitBy(keys, b);
      const row = (y, name, vals, fill, ink) => { W(z, name, 16, y + 15, { s: 11, b: true, c: z.col.ink2 }); vals.forEach((v, q) => { D.rect(g, 110 + q * cw, y, cw - 2, 24, { fill: fill(q), stroke: z.col.line, w: 0.5 }); W(z, String(v), 110 + q * cw + cw / 2 - 1, y + 16, { s: cw > 30 ? 12 : 10, a: 'center', mono: true, c: ink(q) }); }); };
      const bitOf = k => (k >> b) & 1;
      row(20, 'keys', keys, q => s > 0 ? (bitOf(keys[q]) ? z.col.orange : z.col.cv) : z.col.bg, q => s > 0 ? '#fff' : z.col.ink);
      row(52, `bit ${b} in binary`, keys.map(k => k.toString(2).padStart(4, '0')), () => z.col.bg, () => z.col.ink);
      if (sub >= 0) row(96, 'zero flag', zero, q => zero[q] ? z.col.cv : z.col.bg, q => zero[q] ? '#fff' : z.col.ink2);
      if (sub >= 1) row(128, 'zeros before', before, () => z.col.bg, () => z.col.ink);
      if (sub >= 1) row(160, 'new position', keys.map((k, q) => zero[q] ? before[q] : acc + q - before[q]), q => zero[q] ? z.col.cv : z.col.orange, () => '#fff');
      if (sub >= 2) row(212, 'after the pass', after, q => bitOf(after[q]) ? z.col.orange : z.col.cv, () => '#fff');
      if (s === 0) return `There are ${nK} keys of 4 bits. Radix sort will look at bit 0 first and bit 3 last, never comparing two keys.`;
      if (sub === 0) return `Pass ${b + 1} flags the keys whose bit ${b} is 0. ${acc} keys get a 1 flag, and those will go first.`;
      if (sub === 1) return `An exclusive scan of the flags gives each zero key its place. Each one key goes to ${acc} + (index − zeros before it).`;
      return `The scatter writes every key to its new place in one parallel step. The list is now sorted by its lowest ${b + 1} bit${b ? 's' : ''}${b === 3 ? ', so it is fully sorted' : ''}.`;
    }
  });
  const splitBy = (a, b) => a.filter(k => !((k >> b) & 1)).concat(a.filter(k => (k >> b) & 1));

  def('bitonic', {
    title: 'Bitonic sorting network', sub: 'Each column is one pass. A line joins thread t and its partner t XOR j, and the arrow shows which way the pair is sorted.',
    W: 640, H: 300,
    params: [
      { k: 'vals', label: 'Keys (8 or 16, padded to a power of two)', type: 'text', v: '5 2 9 1 7 12 3 8' }
    ],
    tips: [
      { t: '8 keys: 6 passes of 4 comparators each. Watch runs of 2, then 4, then 8 become sorted.', set: { vals: '5 2 9 1 7 12 3 8' }, play: true },
      { t: '16 keys: 10 passes of 8 comparators.', set: { vals: '11 4 14 0 7 2 13 9 5 15 1 8 3 12 6 10' }, play: true },
      { t: 'Already sorted input still runs every comparator: the network never looks at the data to decide what to do.', set: { vals: '1 2 3 4 5 6 7 8' }, play: true }
    ],
    steps: z => { const n = sz(z.p.vals), L = Math.log2(n); return L * (L + 1) / 2; },
    draw(z) {
      const g = z.g, src = nums(z.p.vals, 16), n = sz(z.p.vals), L = Math.log2(n), P = L * (L + 1) / 2;
      let a = src.concat(Array(n - src.length).fill(99)).slice(0, n);
      const passes = []; for (let k = 2; k <= n; k *= 2) for (let j = k / 2; j >= 1; j /= 2) passes.push([k, j]);
      const top = 14, rh = Math.min(34, 272 / n), x0 = 70, pw = 520 / P;
      for (let t = 0; t < n; t++) D.line(g, x0, top + t * rh + rh / 2, x0 + P * pw, top + t * rh + rh / 2, z.col.line, 1);
      const show = Math.min(z.step, P);
      const vals = [a.slice()];
      passes.forEach(([k, j], q) => { const b = vals[q].slice(); for (let t = 0; t < n; t++) { const p = t ^ j; if (p > t && (b[t] > b[p]) === ((t & k) === 0)) { const x = b[t]; b[t] = b[p]; b[p] = x; } } vals.push(b); });
      passes.forEach(([k, j], q) => {
        const x = x0 + (q + 0.5) * pw, on = q < show, cur = q === show - 1;
        for (let t = 0; t < n; t++) { const p = t ^ j; if (p <= t) continue; const up = (t & k) === 0, y1 = top + t * rh + rh / 2, y2 = top + p * rh + rh / 2, off = ((t % j) / j) * pw * 0.5 - pw * 0.2;
          D.line(g, x + off, y1, x + off, y2, cur ? z.col.orange : on ? z.col.cv : z.col.line, cur ? 2 : 1.2);
          D.circle(g, x + off, up ? y1 : y2, 2.5, { fill: cur ? z.col.orange : on ? z.col.cv : z.col.line }); }
      });
      const now = vals[show];
      for (let t = 0; t < n; t++) {
        W(z, String(a[t] === 99 ? '·' : a[t]), 40, top + t * rh + rh / 2 + 4, { s: Math.min(12, rh * 0.75), a: 'right', mono: true, c: z.col.ink2 });
        const xx = show ? x0 + show * pw - 2 : x0 + 4;
        D.rect(g, xx - 1, top + t * rh + 1, 22, rh - 2, { fill: z.col.surf || z.col.bg });
        W(z, String(now[t] === 99 ? '·' : now[t]), xx + 10, top + t * rh + rh / 2 + 4, { s: Math.min(12, rh * 0.75), a: 'center', mono: true, b: true, c: z.col.ink });
      }
      if (show === 0) return `The network has ${P} passes for ${n} keys, each with ${n / 2} comparators. A dot marks where the smaller key ends up.`;
      const [k, j] = passes[show - 1];
      return `Pass ${show} merges runs of ${k} with partners at distance ${j}. Each thread t compares with t XOR ${j}, ${k === n ? 'and every pair now sorts upward, so the whole list ends sorted.' : `and blocks of ${k} alternate between up and down so the next round sees bitonic runs.`}`;
    }
  });
  const sz = t => { const c = Math.max(2, nums(t, 16).length); return c <= 2 ? 2 : c <= 4 ? 4 : c <= 8 ? 8 : 16; };
})();

/* ---------- 6.3 graph traversal: BFS levels with push or pull, and direction optimising BFS ---------- */
(() => {
  const { def, D } = CVZ, { fmt, W } = CUDAZ;
  const G = {
    small: { n: 8, e: [[0, 1], [0, 2], [1, 3], [2, 3], [3, 4], [4, 5], [2, 6], [6, 7], [7, 5]], xy: [[60, 120], [160, 50], [160, 190], [270, 120], [380, 60], [490, 120], [270, 230], [400, 220]] },
    grid: { n: 16, e: [], xy: [] },
    star: { n: 10, e: [[0, 1], [0, 2], [0, 3], [0, 4], [0, 5], [0, 6], [0, 7], [7, 8], [8, 9], [1, 2]], xy: [[250, 130], [150, 50], [110, 130], [150, 210], [250, 240], [350, 210], [250, 30], [390, 90], [470, 140], [540, 200]] }
  };
  for (let r = 0; r < 4; r++) for (let c = 0; c < 4; c++) { const v = r * 4 + c; G.grid.xy.push([80 + c * 120, 30 + r * 70]); if (c < 3) G.grid.e.push([v, v + 1]); if (r < 3) G.grid.e.push([v, v + 4]); }
  const nbrs = g => { const a = Array.from({ length: g.n }, () => []); g.e.forEach(([x, y]) => { a[x].push(y); a[y].push(x); }); a.forEach(l => l.sort((p, q) => p - q)); return a; };
  const run = (g, s, mode) => {
    const nb = nbrs(g), lv = Array(g.n).fill(-1); lv[s] = 0;
    const out = [{ lv: lv.slice(), front: [s], hot: [], push: 0, pull: 0 }];
    let front = [s], cur = 0;
    while (front.length) {
      const hot = [], next = [];
      let push = 0, pull = 0;
      front.forEach(v => nb[v].forEach(u => { push++; if (mode === 'push') hot.push([v, u]); }));
      for (let v = 0; v < g.n; v++) if (lv[v] === -1) for (const u of nb[v]) { pull++; if (mode === 'pull') hot.push([u, v]); if (lv[u] === cur) break; }
      front.forEach(v => nb[v].forEach(u => { if (lv[u] === -1) { lv[u] = cur + 1; next.push(u); } }));
      out.push({ lv: lv.slice(), front: next, hot, push, pull, from: front });
      front = next; cur++;
    }
    return out;
  };
  def('bfs', {
    title: 'BFS one level per launch: push or pull', sub: 'Orange is the frontier. Bold edges are the ones the kernel looks at in this level. The number on a vertex is its level.',
    W: 600, H: 300,
    params: [
      { k: 'g', label: 'Graph', type: 'select', v: 'small', opts: [['small', 'the lesson graph (8 vertices)'], ['grid', 'a 4 × 4 grid, like a road map'], ['star', 'a hub with many friends, then a chain']] },
      { k: 's', label: 'Source vertex', v: 0, min: 0, max: 15, step: 1 },
      { k: 'mode', label: 'Kernel', type: 'select', v: 'push', opts: [['push', 'push: frontier vertices mark neighbours'], ['pull', 'pull: unvisited vertices look for a parent']] }
    ],
    tips: [
      { t: 'Push from vertex 0 on the lesson graph: levels 0 to 4 reach everyone, and a fifth launch finds nothing.', set: { g: 'small', s: 0, mode: 'push' }, play: true },
      { t: 'The same search with pull: early levels look at many edges because every unvisited vertex searches.', set: { g: 'small', s: 0, mode: 'pull' }, play: true },
      { t: 'The hub: level 1 is huge. Compare the push and pull counts at each level.', set: { g: 'star', s: 0, mode: 'push' }, play: true },
      { t: 'A grid from a corner: the frontier is a diagonal wave, like a rumour crossing a city.', set: { g: 'grid', s: 0, mode: 'push' }, play: true }
    ],
    steps: z => { const g = G[z.p.g]; return run(g, Math.min(z.p.s, g.n - 1), z.p.mode).length - 1; },
    draw(z) {
      const g = G[z.p.g], s = Math.min(z.p.s, g.n - 1), tr = run(g, s, z.p.mode), st = tr[Math.min(z.step, tr.length - 1)], cx = z.g;
      const hot = new Set(st.hot.map(([a, b]) => Math.min(a, b) + ',' + Math.max(a, b)));
      g.e.forEach(([a, b]) => { const on = hot.has(Math.min(a, b) + ',' + Math.max(a, b)); D.line(cx, g.xy[a][0], g.xy[a][1], g.xy[b][0], g.xy[b][1], on ? z.col.orange : z.col.line, on ? 3 : 1.5); });
      const fr = new Set(st.front), from = new Set(st.from || []);
      for (let v = 0; v < g.n; v++) {
        const [x, y] = g.xy[v], l = st.lv[v];
        const fill = fr.has(v) ? z.col.orange : from.has(v) ? z.col.cv : l >= 0 ? z.col.green : z.col.bg;
        D.circle(cx, x, y, 17, { fill, stroke: z.col.ink2 });
        W(z, String(v), x, y + 5, { s: 13, b: true, a: 'center', c: l >= 0 ? '#fff' : z.col.ink });
        W(z, l >= 0 ? 'L' + l : '', x + 20, y - 12, { s: 11, b: true, c: z.col.cv });
      }
      const k = Math.min(z.step, tr.length - 1);
      W(z, k ? `level ${k - 1} → ${k}: push looks at ${st.push} edges, pull at ${st.pull}` : 'level 0: only the source', 16, 290, { s: 12, b: true, c: z.col.ink2 });
      if (k === 0) return `The search starts at vertex ${s} with level 0. It is the whole frontier, coloured orange.`;
      if (!st.front.length) return `Level ${k - 1} found no new vertex, so the host loop stops. Every reachable vertex now has its hop count.`;
      return `Launch ${k} finds ${st.front.length} new ${st.front.length > 1 ? 'vertices' : 'vertex'} at level ${k}: ${st.front.join(', ')}. ${z.p.mode === 'push' ? `Push threads of the ${st.from.length} frontier vertices looked at ${st.push} edges.` : `Pull threads of the unvisited vertices looked at ${st.pull} edges, each stopping at its first parent.`}`;
    }
  });

  /* a seeded random graph so the numbers stay the same for the same inputs */
  const rnd = seed => () => { seed = (seed * 1103515245 + 12345) % 2147483648; return seed / 2147483648; };
  def('diropt', {
    title: 'Direction optimising BFS on a random graph', sub: 'For each level, bars show how many edges push and pull would look at. The rule picks one direction per level.',
    W: 620, H: 280,
    params: [
      { k: 'V', label: 'Vertices', v: 3000, min: 200, max: 6000, step: 100 },
      { k: 'deg', label: 'Average degree', v: 10, min: 2, max: 30, step: 1 },
      { k: 'alpha', label: 'α: switch to pull when frontier edges > unvisited edges ÷ α', v: 14, min: 1, max: 40, step: 1 },
      { k: 'seed', label: 'Random seed', v: 7, min: 1, max: 99, step: 1 }
    ],
    tips: [
      { t: 'Beamer et al.\u2019s α = 14: push for the first levels, pull for the big middle level, push again at the end.', set: { V: 3000, deg: 10, alpha: 14 }, play: true },
      { t: 'A sparse graph of degree 3 has many levels and small frontiers: push is right almost everywhere.', set: { V: 3000, deg: 3 }, play: true },
      { t: 'A dense graph of degree 30 is reached in very few levels, and one big level dominates.', set: { V: 3000, deg: 30 }, play: true }
    ],
    steps: z => sim(z.p).length,
    draw(z) {
      const L = sim(z.p), g = z.g, s = Math.min(z.step, L.length);
      const mx = Math.max(1, ...L.map(l => Math.max(l.push, l.pull))), bw = Math.min(70, 540 / L.length), H = 190;
      L.forEach((l, i) => {
        const x = 50 + i * bw, on = i < s;
        const hp = H * l.push / mx, hq = H * l.pull / mx;
        D.rect(g, x, 20 + H - hp, bw * 0.4, hp, { fill: on ? (l.pick === 'push' ? z.col.cv : z.col.line) : z.col.bg, stroke: z.col.line, w: 0.5 });
        D.rect(g, x + bw * 0.42, 20 + H - hq, bw * 0.4, hq, { fill: on ? (l.pick === 'pull' ? z.col.orange : z.col.line) : z.col.bg, stroke: z.col.line, w: 0.5 });
        W(z, 'L' + i, x + bw * 0.41, 20 + H + 16, { s: 11, a: 'center', c: z.col.ink2 });
      });
      D.line(g, 46, 20 + H, 600, 20 + H, z.col.ink2, 1);
      W(z, 'left bar: push checks, right bar (orange): pull checks. Grey means not chosen', 50, 250, { s: 11.5, c: z.col.ink2 });
      const used = L.slice(0, s).reduce((a, l) => a + (l.pick === 'push' ? l.push : l.pull), 0), allPush = L.slice(0, s).reduce((a, l) => a + l.push, 0);
      W(z, `edges checked so far: ${fmt(used)} with switching, ${fmt(allPush)} with push only`, 50, 270, { s: 12, b: true, c: z.col.cv });
      if (s === 0) return `The graph has ${fmt(z.p.V)} vertices with about ${z.p.deg} edges each. Press Step to run one level at a time.`;
      const l = L[s - 1];
      return `Level ${s - 1} has a frontier of ${fmt(l.front)} vertices. Push would check ${fmt(l.push)} edges and pull ${fmt(l.pull)}, so the rule picks ${l.pick}.`;
    }
  });
  const cache = {};
  function sim(p) {
    const key = [p.V, p.deg, p.alpha, p.seed].join(','); if (cache[key]) return cache[key];
    const r = rnd(p.seed), V = p.V, nb = Array.from({ length: V }, () => []);
    for (let k = 0; k < V * p.deg / 2; k++) { const a = Math.floor(r() * V), b = Math.floor(r() * V); if (a !== b) { nb[a].push(b); nb[b].push(a); } }
    const lv = new Int32Array(V).fill(-1); lv[0] = 0;
    let front = [0], cur = 0, mode = 'push';
    const out = [];
    while (front.length && cur < 40) {
      let push = 0, pull = 0, mu = 0;
      front.forEach(v => { push += nb[v].length; });
      for (let v = 0; v < V; v++) if (lv[v] === -1) { mu += nb[v].length; for (const u of nb[v]) { pull++; if (lv[u] === cur) break; } }
      if (mode === 'push' && push > mu / p.alpha) mode = 'pull'; else if (mode === 'pull' && front.length < V / 24) mode = 'push';
      const next = [];
      front.forEach(v => nb[v].forEach(u => { if (lv[u] === -1) { lv[u] = cur + 1; next.push(u); } }));
      out.push({ front: front.length, push, pull, pick: mode });
      front = next; cur++;
    }
    return (cache[key] = out);
  }
})();

/* ---------- 7.3 launch overhead and graphs, unified memory faults, stream ordered allocation ---------- */
(() => {
  const { def, D } = CVZ, { fmt, W } = CUDAZ, { box } = CUDAZ2;
  def('graphlaunch', {
    title: 'Three ways to launch the same small kernels', sub: 'Each lane is the wall clock time of one way. Green is the GPU running the kernel, grey is time between kernels. Defaults are NVIDIA\u2019s V100 blog measurements.',
    W: 640, H: 250,
    params: [
      { k: 'k', label: 'Kernel run time (µs)', v: 2.9, min: 0.5, max: 50, step: 0.1 },
      { k: 'a', label: 'Per kernel, sync after each (µs)', v: 9.6, min: 0.5, max: 60, step: 0.1 },
      { k: 'b', label: 'Per kernel, one sync per step (µs)', v: 3.8, min: 0.5, max: 60, step: 0.1 },
      { k: 'c', label: 'Per kernel, CUDA graph (µs)', v: 3.4, min: 0.5, max: 60, step: 0.1 },
      { k: 'n', label: 'Kernels shown', v: 10, min: 2, max: 20, step: 1 }
    ],
    tips: [
      { t: 'The blog case: a 2.9 µs kernel. The synced lane spends most of its time between kernels.', set: { k: 2.9, a: 9.6, b: 3.8, c: 3.4, n: 10 }, play: true },
      { t: 'A big 50 µs kernel: overhead hardly matters, all three lanes look alike.', set: { k: 50, a: 56.7, b: 50.9, c: 50.5 }, play: true }
    ],
    steps: z => z.p.n,
    draw(z) {
      const { k, a, b, c, n } = z.p, g = z.g, s = z.step;
      const T = Math.max(a, b, c, k) * n, sx = 480 / T;
      const lanes = [['sync after each kernel', a], ['one sync per step', b], ['CUDA graph', c]];
      lanes.forEach(([name, per], r) => {
        const y = 30 + r * 64, t = Math.max(per, k);
        W(z, name, 16, y - 6, { s: 12, b: true });
        D.rect(g, 140, y, 480, 30, { fill: z.col.bg, stroke: z.col.line, w: 0.5 });
        for (let q = 0; q < Math.min(s, n); q++) { const x0 = 140 + q * t * sx; D.rect(g, x0, y, (t - k) * sx, 30, { fill: z.col.line }); D.rect(g, x0 + (t - k) * sx, y, Math.max(1, k * sx - 1), 30, { fill: z.col.green }); }
        W(z, `${fmt(Math.round(s * t * 10) / 10)} µs, GPU busy ${fmt(Math.round(100 * k / t))} %`, 140, y + 46, { s: 11.5, c: z.col.ink2 });
      });
      if (s === 0) return `Each way will launch ${n} kernels of ${k} µs. Press Step to launch them one by one.`;
      return `After ${s} kernel${s > 1 ? 's' : ''} the synced way has used ${fmt(Math.round(s * Math.max(a, k) * 10) / 10)} µs and the graph ${fmt(Math.round(s * Math.max(c, k) * 10) / 10)} µs. The kernel work is the same ${fmt(Math.round(s * k * 10) / 10)} µs in every lane, only the gaps differ.`;
    }
  });

  def('umfault', {
    title: 'Unified memory: page faults against prefetch', sub: 'Top row: pages in CPU memory. Bottom row: pages in GPU memory. Each step is one access by the GPU (G) or the CPU (C).',
    W: 640, H: 260,
    params: [
      { k: 'p', label: 'Pages in the array', v: 16, min: 4, max: 32, step: 1 },
      { k: 'pat', label: 'Who touches what', type: 'select', v: 'gpu', opts: [['gpu', 'GPU kernel reads every page in order'], ['rand', 'GPU kernel reads pages in random order'], ['ping', 'CPU and GPU take turns on the same pages (thrashing)']] },
      { k: 'pre', label: 'Prefetch to the GPU before the kernel', type: 'check', v: false }
    ],
    tips: [
      { t: 'No prefetch: every first touch by the GPU is a fault, 16 faults for 16 pages.', set: { p: 16, pat: 'gpu', pre: false }, play: true },
      { t: 'With cudaMemPrefetchAsync: one bulk move first, then no faults at all.', set: { p: 16, pat: 'gpu', pre: true }, play: true },
      { t: 'CPU and GPU take turns: the same pages bounce back and forth. Prefetching once cannot help.', set: { p: 8, pat: 'ping', pre: true }, play: true }
    ],
    steps: z => plan(z.p).length,
    draw(z) {
      const g = z.g, P = z.p.p, acc = plan(z.p), s = Math.min(z.step, acc.length);
      const where = Array(P).fill('cpu'); let faults = 0, moves = 0, last = null;
      for (let q = 0; q < s; q++) {
        const [who, pg] = acc[q];
        if (who === 'pre') { for (let i = 0; i < P; i++) where[i] = 'gpu'; moves++; last = [who, -1, false]; continue; }
        const want = who === 'G' ? 'gpu' : 'cpu', f = where[pg] !== want;
        if (f) { faults++; where[pg] = want; }
        last = [who, pg, f];
      }
      const cw = Math.min(36, 600 / P);
      const row = (y, name, side) => { W(z, name, 16, y - 6, { s: 12, b: true }); for (let i = 0; i < P; i++) { const here = where[i] === side, cur = last && last[1] === i; D.rect(g, 16 + i * cw, y, cw - 3, 34, { fill: here ? (cur ? (last[2] ? z.col.red : z.col.orange) : side === 'gpu' ? z.col.green : z.col.cv) : z.col.bg, stroke: z.col.line, w: 0.5 }); if (here) W(z, String(i), 16 + i * cw + cw / 2 - 1, y + 22, { s: cw > 24 ? 12 : 9, a: 'center', mono: true, c: '#fff' }); } };
      row(40, 'CPU memory', 'cpu');
      row(120, 'GPU memory', 'gpu');
      W(z, `faults so far: ${faults}   bulk prefetches: ${moves}   accesses: ${acc.slice(0, s).filter(x => x[0] !== 'pre').length}`, 16, 200, { s: 13, b: true, c: faults ? z.col.red : z.col.green });
      W(z, 'red: this access faulted and the page moved. Orange: this access found the page already local.', 16, 228, { s: 11.5, c: z.col.ink2 });
      if (s === 0) return `All ${P} pages start in CPU memory, because the CPU wrote them first. ${z.p.pre ? 'A prefetch will run before the kernel.' : 'There is no prefetch, so the kernel will fault.'}`;
      if (last[0] === 'pre') return `The prefetch moved all ${P} pages to the GPU in one bulk copy, in stream order. The kernel will find every page local.`;
      return `The ${last[0] === 'G' ? 'GPU' : 'CPU'} touched page ${last[1]}. ${last[2] ? 'It was on the other side, so a page fault stopped the threads while the driver moved it.' : 'It was already local, so there was no fault.'} ${faults} fault${faults === 1 ? '' : 's'} so far.`;
    }
  });
  function plan(p) {
    const P = p.p, out = p.pre ? [['pre', -1]] : [];
    if (p.pat === 'gpu') for (let i = 0; i < P; i++) out.push(['G', i]);
    if (p.pat === 'rand') { const order = [...Array(P).keys()]; let sd = 7; for (let i = P - 1; i > 0; i--) { sd = (sd * 69069 + 1) % 4294967296; const j = sd % (i + 1); [order[i], order[j]] = [order[j], order[i]]; } order.forEach(i => out.push(['G', i])); }
    if (p.pat === 'ping') for (let r = 0; r < 2; r++) for (let i = 0; i < P; i++) { out.push(['G', i]); out.push(['C', i]); }
    return out;
  }

  def('mempool', {
    title: 'cudaMalloc and cudaFree against a stream ordered pool', sub: 'A loop needs a temporary buffer each time. Top: the CPU waits at every cudaFree. Bottom: cudaMallocAsync and cudaFreeAsync queue in the stream. The costs are example inputs.',
    W: 640, H: 240,
    params: [
      { k: 'it', label: 'Loop iterations', v: 6, min: 2, max: 12, step: 1 },
      { k: 'kern', label: 'Kernel time (µs)', v: 40, min: 5, max: 200, step: 5 },
      { k: 'cpu', label: 'cudaMalloc plus cudaFree CPU cost (µs, example)', v: 30, min: 0, max: 200, step: 5 },
      { k: 'pool', label: 'Pool allocation cost (µs, example)', v: 2, min: 0, max: 50, step: 1 }
    ],
    tips: [
      { t: 'Example costs: the synced loop leaves the GPU idle while the CPU allocates and frees.', set: { it: 6, kern: 40, cpu: 30, pool: 2 }, play: true },
      { t: 'Long kernels hide the allocation cost a little, but the CPU still waits for every free.', set: { kern: 150 }, play: true }
    ],
    steps: z => z.p.it,
    draw(z) {
      const { it, kern, cpu, pool } = z.p, g = z.g, s = z.step;
      const tSync = it * (cpu + kern), tPool = pool + it * kern, sx = 470 / Math.max(tSync, tPool);
      const lane = (y, lab) => { W(z, lab, 16, y + 20, { s: 12, b: true }); D.rect(g, 150, y, 470, 30, { fill: z.col.bg, stroke: z.col.line, w: 0.5 }); };
      lane(30, 'malloc and free'); lane(110, 'async pool');
      for (let q = 0; q < s; q++) {
        const x = 150 + q * (cpu + kern) * sx;
        D.rect(g, x, 30, cpu * sx, 30, { fill: z.col.orange }); D.rect(g, x + cpu * sx, 30, Math.max(1, kern * sx - 1), 30, { fill: z.col.green });
        const x2 = 150 + (pool + q * kern) * sx;
        if (q === 0) D.rect(g, 150, 110, pool * sx, 30, { fill: z.col.orange });
        D.rect(g, x2, 110, Math.max(1, kern * sx - 1), 30, { fill: q % 2 ? z.col.green : z.col.teal });
      }
      const done1 = s * (cpu + kern), done2 = s ? pool + s * kern : 0;
      W(z, `${fmt(done1)} µs`, 150, 80, { s: 11.5, c: z.col.ink2 }); W(z, `${fmt(done2)} µs`, 150, 160, { s: 11.5, c: z.col.ink2 });
      W(z, 'orange: allocation work while the GPU waits. Green: kernels.', 16, 200, { s: 11.5, c: z.col.ink2 });
      if (s === 0) return `The loop will run ${it} times, each with a fresh temporary buffer and one ${kern} µs kernel.`;
      return `After ${s} iteration${s > 1 ? 's' : ''} the malloc and free loop has taken ${fmt(done1)} µs and the pool loop ${fmt(done2)} µs. The pool pays for memory once and reuses it in stream order.`;
    }
  });
  /* ---------- 7.4 asynchronous copies: load and compute overlap with S pipeline stages ---------- */
  const pipeSim = p => {
    const n = p.n, S = +p.S, le = [], ce = [], ls = [], cs = [];
    for (let i = 0; i < n; i++) {
      const L = p.load + (p.slow && i % 4 === 3 ? p.slow : 0);
      /* tile i reuses the buffer of tile i - S, so its copy waits until that tile was computed */
      ls[i] = S === 1 ? (i ? ce[i - 1] : 0) : Math.max(i ? le[i - 1] : 0, i - S >= 0 ? ce[i - S] : 0);
      le[i] = ls[i] + L;
      cs[i] = Math.max(le[i], i ? ce[i - 1] : 0);
      ce[i] = cs[i] + p.comp;
    }
    return { ls, le, cs, ce };
  };
  def('asyncpipe', {
    title: 'Load and compute overlap with pipeline stages', sub: 'Top lane: the copy of each tile into shared memory. Bottom lane: the SM computing on it. Stages are the tile buffers in shared memory.',
    W: 640, H: 250,
    params: [
      { k: 'n', label: 'Tiles', v: 8, min: 2, max: 16, step: 1 },
      { k: 'load', label: 'Load time per tile', v: 3, min: 1, max: 8, step: 1 },
      { k: 'comp', label: 'Compute time per tile', v: 2, min: 1, max: 8, step: 1 },
      { k: 'S', label: 'Stages (tile buffers)', type: 'select', v: '2', opts: [['1', '1: load, then compute, no overlap'], ['2', '2: double buffering'], ['3', '3 stages'], ['4', '4 stages']] },
      { k: 'slow', label: 'Extra delay on every 4th load', v: 0, min: 0, max: 8, step: 1 }
    ],
    tips: [
      { t: 'One buffer: the SM waits for every load. 8 tiles take 8 × (3 + 2) = 40.', set: { n: 8, load: 3, comp: 2, S: '1', slow: 0 }, play: true },
      { t: 'Double buffering: the next tile loads while this one is computed. Memory is now the bottleneck.', set: { n: 8, load: 3, comp: 2, S: '2', slow: 0 }, play: true },
      { t: 'Load and compute equal: double buffering almost halves the time.', set: { n: 8, load: 2, comp: 2, S: '2', slow: 0 }, play: true },
      { t: 'A slow load every 4th tile. Compare 2 stages with 4 stages: deeper pipelines absorb the bumps.', set: { n: 12, load: 2, comp: 3, S: '2', slow: 5 }, play: true }
    ],
    steps: z => z.p.n,
    draw(z) {
      const g = z.g, s = z.step, p = z.p, n = p.n, r = pipeSim(p);
      const serial = r.le.reduce((a, _, i) => a + (r.le[i] - r.ls[i]) + p.comp, 0), end = r.ce[n - 1];
      const sx = 480 / Math.max(serial, end);
      const lane = (y, lab) => { W(z, lab, 16, y + 20, { s: 12, b: true }); D.rect(g, 140, y, 480, 30, { fill: z.col.bg, stroke: z.col.line, w: 0.5 }); };
      lane(30, 'copy to shared'); lane(90, 'SM computes');
      for (let i = 0; i < Math.min(s, n); i++) {
        const cur = i === s - 1, c1 = cur ? z.col.orange : z.col.purple, c2 = cur ? z.col.orange : z.col.green;
        D.rect(g, 140 + r.ls[i] * sx, 30, Math.max(1, (r.le[i] - r.ls[i]) * sx - 1), 30, { fill: c1 });
        D.rect(g, 140 + r.cs[i] * sx, 90, Math.max(1, p.comp * sx - 1), 30, { fill: c2 });
        if (sx * Math.min(p.comp, r.le[i] - r.ls[i]) > 14) { W(z, String(i), 140 + r.ls[i] * sx + 4, 50, { s: 11, c: '#fff', mono: true }); W(z, String(i), 140 + r.cs[i] * sx + 4, 110, { s: 11, c: '#fff', mono: true }); }
      }
      D.rect(g, 140 + serial * sx - 1, 24, 2, 104, { fill: z.col.red });
      W(z, `no overlap ends at ${fmt(serial)}`, Math.min(140 + serial * sx, 620), 146, { s: 11, a: 'right', c: z.col.red });
      const S = +p.S, done = s ? r.ce[Math.min(s, n) - 1] : 0;
      W(z, `time so far ${fmt(done)}   finish ${fmt(end)}   speedup ${fmt(Math.round(100 * serial / end) / 100)}`, 16, 180, { s: 13, b: true, c: z.col.cv });
      W(z, `tiles in flight while computing: ${S - 1}   shared memory used: ${S} tile buffer${S > 1 ? 's' : ''}`, 16, 206, { s: 11.5, c: z.col.ink2 });
      W(z, 'purple: copies, green: compute, orange: the tile of this step, red line: the time with no overlap', 16, 232, { s: 11, c: z.col.ink2 });
      if (s === 0) return `There are ${n} tiles to load and compute with ${S} stage${S > 1 ? 's' : ''}. Press Step to follow tile 0.`;
      const i = s - 1, idle = r.cs[i] - (i ? r.ce[i - 1] : 0);
      return `Tile ${i} is copied from ${fmt(r.ls[i])} to ${fmt(r.le[i])} and computed from ${fmt(r.cs[i])} to ${fmt(r.ce[i])}. ${idle > 0 ? `The SM sat idle for ${fmt(idle)} waiting for this copy.` : 'The copy was ready before the SM needed it, so the SM did not wait.'}`;
    }
  });

  /* ---------- 7.4 L2 persistence: a hot table against a big stream ---------- */
  def('l2window', {
    title: 'L2 persistence: keep a hot table, stream the rest', sub: 'Each step launches one kernel that reads a small table and streams a big array once. The bar is L2. The counter adds the table bytes that came from DRAM. A simple model, not a cache simulator.',
    W: 640, H: 260,
    params: [
      { k: 'l2', label: 'L2 size', type: 'select', v: '50', opts: [['40', 'A100: 40 MB'], ['50', 'H100: 50 MB']] },
      { k: 'aside', label: 'Set aside for persisting lines (MiB)', v: 20, min: 0, max: 40, step: 1 },
      { k: 'win', label: 'Window: table size (MiB)', v: 4, min: 1, max: 64, step: 1 },
      { k: 'hit', label: 'hitRatio', v: 1, min: 0, max: 1, step: 0.05 },
      { k: 'big', label: 'Streamed array per kernel (MiB)', v: 256, min: 16, max: 1024, step: 16 },
      { k: 'on', label: 'Use the persistence window', type: 'check', v: true },
      { k: 'K', label: 'Kernels', v: 8, min: 2, max: 16, step: 1 }
    ],
    tips: [
      { t: 'No window: the 256 MiB stream flushes the table out of L2, so every kernel reads it again from DRAM.', set: { on: false, win: 4, big: 256, aside: 20, hit: 1 }, play: true },
      { t: 'With a window: after the first kernel the 4 MiB table stays in the set aside part.', set: { on: true, win: 4, big: 256, aside: 20, hit: 1 }, play: true },
      { t: 'A 30 MiB window with 10 MiB set aside and hitRatio 1: marked lines evict each other. Try hitRatio 0.3.', set: { on: true, win: 30, aside: 10, hit: 1 }, play: true }
    ],
    steps: z => z.p.K,
    draw(z) {
      const g = z.g, p = z.p, s = z.step, L2 = +p.l2, aside = Math.min(p.aside, L2 * 0.75);
      const fitsNormal = p.big + p.win <= L2 - (p.on ? aside : 0);
      const marked = p.on ? p.win * p.hit : 0;
      const kept = !p.on ? (fitsNormal ? p.win : 0) : marked <= aside ? marked + (fitsNormal ? p.win - marked : 0) : aside * aside / marked;
      const perKernel = p.win - Math.min(p.win, kept);
      const dram = s ? p.win + (s - 1) * perKernel : 0;
      const bx = 16, bw = 600, sx = bw / L2;
      W(z, `L2 (${L2} MB)`, bx, 34, { s: 12, b: true });
      D.rect(g, bx, 42, bw, 40, { fill: z.col.bg, stroke: z.col.line });
      if (p.on && aside > 0) { D.rect(g, bx, 42, aside * sx, 40, { fill: z.col.bg, stroke: z.col.purple, w: 2 }); W(z, 'set aside', bx + 4, 98, { s: 11, c: z.col.purple }); }
      if (s > 0) {
        const keptW = Math.min(kept, p.on ? aside : L2) * sx;
        if (keptW > 0) D.rect(g, bx + 2, 46, Math.max(2, keptW - 4), 32, { fill: z.col.green });
        const x0 = bx + (p.on ? aside : keptW / sx) * sx;
        D.rect(g, x0 + 2, 46, Math.max(2, bx + bw - x0 - 4), 32, { fill: z.col.orange });
        W(z, 'streamed lines', bx + bw - 4, 98, { s: 11, a: 'right', c: z.col.orange });
      }
      W(z, `table bytes kept in L2 between kernels: ${fmt(Math.round(kept * 10) / 10)} of ${p.win} MiB`, 16, 136, { s: 12.5, b: true, c: kept >= p.win ? z.col.green : z.col.ink });
      W(z, `marked persisting: ${fmt(Math.round(marked * 10) / 10)} MiB   set aside: ${fmt(p.on ? aside : 0)} MiB`, 16, 162, { s: 11.5, c: marked > aside ? z.col.red : z.col.ink2 });
      W(z, `table bytes read from DRAM after ${s} kernel${s === 1 ? '' : 's'}: ${fmt(Math.round(dram * 10) / 10)} MiB`, 16, 196, { s: 13, b: true, c: z.col.cv });
      W(z, 'green: table lines that survive, orange: lines of the stream, purple frame: the set aside part', 16, 232, { s: 11, c: z.col.ink2 });
      if (s === 0) return `Each of ${p.K} kernels reads a ${p.win} MiB table and streams ${p.big} MiB once. Press Step to launch the first kernel.`;
      if (s === 1) return `The first kernel always reads the table from DRAM. That is ${p.win} MiB.`;
      if (marked > aside && p.on) return `Kernel ${s} runs, but ${fmt(Math.round(marked * 10) / 10)} MiB are marked persisting and only ${fmt(aside)} MiB are set aside. Persisting lines evict each other, so lower hitRatio to about ${fmt(Math.round(100 * aside / p.win) / 100)}.`;
      return `Kernel ${s} runs. ${perKernel > 0 ? `${fmt(Math.round(perKernel * 10) / 10)} MiB of the table had been pushed out and came again from DRAM.` : 'The whole table was still in L2, so it cost no DRAM traffic.'}`;
    }
  });
  /* ---------- 8.3 memory model: which scope do two threads need? ---------- */
  const RANK = ['thread', 'block', 'device', 'system'];
  const PAIRS = { self: ['the same thread', 'thread', [190, 168]], blk: ['another thread of the same block', 'block', [250, 168]], dev: ['a thread in another block on the same GPU', 'device', [345, 168]], gpu: ['a thread on another GPU', 'system', [535, 168]], cpu: ['a CPU thread', 'system', [75, 168]] };
  def('mmscopes', {
    title: 'Thread scopes: who can see whom', sub: 'Thread A (in block 0 on GPU 0) releases a flag. Thread B acquires it. The scope of the operations must include both threads.',
    W: 640, H: 300,
    params: [
      { k: 'pair', label: 'Thread B is', type: 'select', v: 'dev', opts: Object.entries(PAIRS).map(([k, v]) => [k, v[0]]) },
      { k: 'scope', label: 'Scope used by both threads', type: 'select', v: 'block', opts: RANK.map(r => [r, `cuda::thread_scope_${r}`]) },
      { k: 'ans', label: 'Show the smallest scope that works', type: 'check', v: false, reveal: true }
    ],
    tips: [
      { t: 'Two blocks with block scope: the classic bug of the Programming Guide example. It is a data race.', set: { pair: 'dev', scope: 'block' }, play: true },
      { t: 'The fix: device scope covers every block of the GPU.', set: { pair: 'dev', scope: 'device' }, play: true },
      { t: 'A CPU thread polls a flag the GPU sets: only system scope reaches it.', set: { pair: 'cpu', scope: 'device' }, play: true }
    ],
    steps: () => 4,
    draw(z) {
      const g = z.g, s = z.step, pr = PAIRS[z.p.pair], need = pr[1], sc = z.p.scope, ok = RANK.indexOf(sc) >= RANK.indexOf(need);
      const fr = (x, y, w, h, t, hot) => { D.rect(g, x, y, w, h, { fill: hot ? z.col.bg : null, stroke: hot ? (ok ? z.col.green : z.col.red) : z.col.line, w: hot ? 3 : 1 }); W(z, t, x + 6, y + 15, { s: 11, b: true, c: z.col.ink2 }); };
      const area = { thread: null, block: [155, 100, 140, 100], device: [145, 60, 305, 150], system: [10, 24, 620, 200] };
      const hot = s >= 3 ? sc : '';
      fr(10, 24, 620, 200, 'system', hot === 'system');
      fr(20, 60, 112, 150, 'CPU', false);
      fr(145, 60, 305, 150, 'GPU 0 (device)', hot === 'device');
      fr(462, 60, 158, 150, 'GPU 1', false);
      fr(155, 100, 140, 100, 'block 0', hot === 'block');
      fr(300, 100, 140, 100, 'block 1', false);
      fr(472, 100, 138, 100, 'block 0', false);
      const A = [190, 168], B = pr[2];
      if (hot === 'thread') D.circle(g, A[0], A[1], 16, { stroke: ok ? z.col.green : z.col.red, w: 3 });
      if (s >= 1) { D.circle(g, A[0], A[1], 9, { fill: z.col.purple }); W(z, 'A', A[0], A[1] + 4, { s: 11, a: 'center', b: true, c: '#fff' }); }
      if (s >= 2 && z.p.pair !== 'self') { D.circle(g, B[0], B[1], 9, { fill: z.col.orange }); W(z, 'B', B[0], B[1] + 4, { s: 11, a: 'center', b: true, c: '#fff' }); }
      if (s >= 4) W(z, ok ? `Synchronises: ${sc} scope includes thread B.` : `Data race: ${sc} scope does not include thread B.`, 16, 250, { s: 14, b: true, c: ok ? z.col.green : z.col.red });
      if (z.p.ans) W(z, `smallest scope that works: ${need}`, 16, 280, { s: 12, c: z.col.cv });
      if (s === 0) return 'Two threads will share a flag. Press Step to place them.';
      if (s === 1) return 'Thread A sits in block 0 on GPU 0. It writes data and then releases a flag.';
      if (s === 2) return `Thread B is ${pr[0]}. It acquires the flag and then reads the data.`;
      if (s === 3) return `The frame shows what ${sc} scope covers. Every thread inside it can synchronise through this flag.`;
      return ok ? `It works, because ${sc} scope includes both threads. A wider scope would also work but can cost more.` : `It is broken, because thread B is outside ${sc} scope. The Programming Guide calls this a data race, which is undefined behaviour.`;
    }
  });

  /* ---------- 8.3 memory model: the writeXY and readXY litmus test ---------- */
  const litmus = fence => {
    const t1 = [['W', 'X', 10], ['W', 'Y', 20]], t2 = [['R', 'Y', 'B'], ['R', 'X', 'A']];
    const ord = ops => fence ? [ops] : [ops, ops.slice().reverse()], out = [];
    ord(t1).forEach(a => ord(t2).forEach(b => {
      for (let m = 0; m < 16; m++) {
        if ([0, 1, 2, 3].filter(k => m >> k & 1).length !== 2) continue;
        let i = 0, j = 0; const seq = [];
        for (let k = 0; k < 4; k++) seq.push(m >> k & 1 ? ['1', a[i++]] : ['2', b[j++]]);
        const mem = { X: 1, Y: 2 }, reg = {};
        seq.forEach(([, o]) => { if (o[0] === 'W') mem[o[1]] = o[2]; else reg[o[2]] = mem[o[1]]; });
        out.push({ seq, A: reg.A, B: reg.B, swapped: a !== t1 || b !== t2 });
      }
    }));
    return out;
  };
  def('fenceorder', {
    title: 'The writeXY and readXY test: what can thread 2 see?', sub: 'X starts at 1 and Y at 2. Thread 1 writes X = 10 then Y = 20. Thread 2 reads Y into B then X into A. Each step tries one order of the four operations.',
    W: 640, H: 300,
    params: [
      { k: 'fence', label: 'Fence between the two operations in each thread', type: 'check', v: true }
    ],
    tips: [
      { t: 'With fences: only 6 interleavings, and A = 1 with B = 20 never appears.', set: { fence: true }, play: true },
      { t: 'Without fences each thread\u2019s two operations may be seen swapped, so 24 orders, and A = 1, B = 20 appears.', set: { fence: false }, play: true }
    ],
    steps: z => litmus(z.p.fence).length,
    draw(z) {
      const g = z.g, all = litmus(z.p.fence), s = Math.min(z.step, all.length), seen = {};
      all.slice(0, s).forEach(r => { const k = `${r.A},${r.B}`; seen[k] = (seen[k] || 0) + 1; });
      if (s) {
        const r = all[s - 1];
        W(z, `order ${s} of ${all.length}${r.swapped ? ' (a thread\u2019s operations seen swapped)' : ''}`, 16, 30, { s: 12, b: true, c: r.swapped ? z.col.orange : z.col.ink2 });
        r.seq.forEach(([t, o], k) => {
          const x = 16 + k * 150, lab = o[0] === 'W' ? `${o[1]} = ${o[2]}` : `${o[2]} = ${o[1]}`;
          D.rect(g, x, 42, 136, 40, { fill: t === '1' ? z.col.purple : z.col.teal });
          W(z, `thread ${t}`, x + 68, 58, { s: 10, a: 'center', c: '#fff' });
          W(z, lab, x + 68, 75, { s: 13, a: 'center', b: true, mono: true, c: '#fff' });
          if (k < 3) D.arrow(g, x + 137, 62, x + 149, 62, z.col.ink2, 1.5, 5);
        });
        W(z, `result: A = ${r.A}, B = ${r.B}`, 16, 112, { s: 14, b: true, c: r.A === 1 && r.B === 20 ? z.col.red : z.col.cv });
      }
      W(z, 'outcomes found so far', 16, 148, { s: 12, b: true });
      [[1, 2], [10, 20], [10, 2], [1, 20]].forEach(([a, b], k) => {
        const n = seen[`${a},${b}`] || 0, x = 16 + k * 152, bad = a === 1 && b === 20;
        D.rect(g, x, 160, 140, 56, { fill: n ? (bad ? z.col.red : z.col.green) : z.col.bg, stroke: z.col.line, w: 0.5 });
        W(z, `A = ${a}, B = ${b}`, x + 70, 184, { s: 13, a: 'center', b: true, mono: true, c: n ? '#fff' : z.col.ink2 });
        W(z, n ? `${n} order${n > 1 ? 's' : ''}` : 'not seen', x + 70, 204, { s: 11, a: 'center', c: n ? '#fff' : z.col.ink2 });
      });
      W(z, 'A simple model: a missing fence lets the other thread see two operations in swapped order.', 16, 250, { s: 11, c: z.col.ink2 });
      if (s === 0) return `There are ${all.length} orders to try ${z.p.fence ? 'with' : 'without'} fences. Press Step to run the first one.`;
      const r = all[s - 1];
      return `This order gives A = ${r.A} and B = ${r.B}. ${r.A === 1 && r.B === 20 ? 'Thread 2 saw the new Y but the old X, which the fence forbids.' : `${Object.keys(seen).length} different outcome${Object.keys(seen).length > 1 ? 's' : ''} found so far.`}`;
    }
  });

  /* ---------- 8.3 memory model: message passing between two blocks ---------- */
  const FIX = { none: ['plain int data and flag', false], vol: ['volatile flag only', false], fence: ['__threadfence on both sides, volatile flag', true], rel: ['atomic_ref, device scope, release and acquire', true], blk: ['atomic_ref, block scope, release and acquire', false] };
  def('msgpass', {
    title: 'Message passing: data first, then the flag', sub: 'Block 0 writes x = 42 and then sets flag = 1. Block 1 waits for flag = 1 and then reads x. The memory system may deliver the write of x late.',
    W: 640, H: 300,
    params: [
      { k: 'fix', label: 'How the code is written', type: 'select', v: 'none', opts: Object.entries(FIX).map(([k, v]) => [k, v[0]]) },
      { k: 'late', label: 'The write of x is delivered late', type: 'check', v: true }
    ],
    tips: [
      { t: 'Plain code: the flag can arrive before the data, so block 1 reads x = 0.', set: { fix: 'none', late: true }, play: true },
      { t: 'volatile forces real loads and stores, but gives no ordering. Still broken.', set: { fix: 'vol', late: true }, play: true },
      { t: 'Release and acquire at device scope: the flag cannot overtake the data.', set: { fix: 'rel', late: true }, play: true },
      { t: 'Block scope between two blocks: the Programming Guide calls this a data race.', set: { fix: 'blk', late: true }, play: true }
    ],
    steps: () => 5,
    draw(z) {
      const g = z.g, s = z.step, [name, safe] = FIX[z.p.fix], late = z.p.late;
      const xHome = s >= 1 && (!late || (safe && s >= 2) || s >= 5), fHome = s >= 2;
      const readX = s >= 4 ? (xHome ? 42 : 0) : null;
      box(z, 16, 40, 170, 120, 'block 0', 'producer', false);
      box(z, 454, 40, 170, 120, 'block 1', 'consumer', false);
      W(z, 'global memory', 320, 32, { s: 12, b: true, a: 'center' });
      D.rect(g, 230, 40, 180, 120, { fill: z.col.bg, stroke: z.col.line });
      const cell = (y, lab, v, on) => { D.rect(g, 250, y, 140, 34, { fill: on ? z.col.green : z.col.surf || z.col.bg, stroke: z.col.line, w: 0.5 }); W(z, `${lab} = ${v}`, 320, y + 22, { s: 14, a: 'center', b: true, mono: true, c: on ? '#fff' : z.col.ink }); };
      cell(56, 'x', xHome ? 42 : 0, xHome); cell(106, 'flag', fHome ? 1 : 0, fHome);
      if (s >= 1 && !xHome) { D.rect(g, 196, 186, 248, 30, { fill: z.col.orange }); W(z, 'x = 42 still on its way', 320, 206, { s: 12, a: 'center', b: true, c: '#fff' }); }
      if (s >= 1) D.arrow(g, 186, 72, 248, 72, z.col.purple, 2);
      if (s >= 2) D.arrow(g, 186, 122, 248, 122, z.col.purple, 2);
      if (s >= 3) D.arrow(g, 392, 122, 452, 122, z.col.teal, 2);
      if (s >= 4) D.arrow(g, 392, 72, 452, 72, z.col.teal, 2);
      W(z, `code: ${name}`, 16, 246, { s: 12, b: true, c: z.col.ink2 });
      if (s >= 4) W(z, readX === 42 ? 'block 1 read x = 42: correct' : 'block 1 read x = 0: stale data', 16, 276, { s: 14, b: true, c: readX === 42 ? z.col.green : z.col.red });
      if (s === 0) return `Block 0 will send x = 42 to block 1 using a flag. The code uses ${name}.`;
      if (s === 1) return `Block 0 writes x = 42. ${late && !xHome ? 'The write is slow to reach the memory that block 1 reads.' : 'The write lands in memory.'}`;
      if (s === 2) return safe ? `Block 0 sets flag = 1. ${late ? 'The release or fence makes it wait until x = 42 has landed first.' : 'x had already landed.'}` : `Block 0 sets flag = 1. Nothing orders it after the write of x, so the flag can overtake it.`;
      if (s === 3) return 'Block 1 sees flag = 1 and leaves its waiting loop.';
      if (s === 4) return readX === 42 ? 'Block 1 reads x and gets 42. The flag carried the data with it.' : `Block 1 reads x and gets 0. ${z.p.fix === 'blk' ? 'Block scope does not include block 1, so this is a data race.' : 'The flag arrived first, so the message was read before it was complete.'}`;
      return safe ? 'Release on the writer and acquire on the reader together promise that the data is seen before the flag.' : 'Later the write of x does land, but too late. The fix is a release store and an acquire load at device scope.';
    }
  });
})();
/* ---------- chapters 2.2 to 4.1: grid stride loops, async launches, host memory kinds, AoS against SoA, float order ---------- */
(() => {
  const { def, D } = CVZ, { fmt, W } = CUDAZ, { nums } = CUDAZ2;

  /* 2.3 a grid stride loop: a fixed grid walks over an array of any length */
  def('gridstride', {
    title: 'A grid stride loop: few threads, any length', sub: 'Each cell is one array element, coloured by the thread that handles it. Each step is one turn of the loop: every thread jumps ahead by the stride.',
    W: 640, H: 260,
    params: [
      { k: 'n', label: 'Array length n', v: 40, min: 1, max: 96, step: 1 },
      { k: 'b', label: 'Blocks (gridDim.x)', v: 2, min: 1, max: 8, step: 1 },
      { k: 't', label: 'Threads per block (blockDim.x)', v: 8, min: 1, max: 32, step: 1 }
    ],
    tips: [
      { t: '2 blocks of 8 threads cover 40 elements in 3 turns: stride 16.', set: { n: 40, b: 2, t: 8 }, play: true },
      { t: 'One thread per element: a single turn, the loop body runs once.', set: { n: 32, b: 4, t: 8 }, play: true },
      { t: 'Too few threads for a long array: 1 block of 4 threads needs 24 turns for 96 elements.', set: { n: 96, b: 1, t: 4 }, play: true }
    ],
    steps: z => Math.ceil(z.p.n / (z.p.b * z.p.t)),
    draw(z) {
      const { n, b, t } = z.p, g = z.g, S = b * t, turns = Math.ceil(n / S), s = Math.min(z.step, turns);
      const per = 24, cw = Math.min(25, 608 / per), rows = Math.ceil(n / per);
      const pal = [z.col.cv, z.col.purple, z.col.teal, z.col.pink, z.col.orange, z.col.yellow, z.col.green, z.col.accent];
      for (let i = 0; i < n; i++) {
        const x = 16 + (i % per) * cw, y = 24 + Math.floor(i / per) * 34, turn = Math.floor(i / S), th = i % S, done = turn < s, cur = turn === s - 1;
        D.rect(g, x, y, cw - 2, 26, { fill: done ? pal[Math.floor(th / t) % pal.length] : z.col.bg, stroke: cur ? z.col.red : z.col.line, w: cur ? 2 : 0.5 });
        if (done && cw >= 20) W(z, String(th), x + (cw - 2) / 2, y + 17, { s: 10, a: 'center', mono: true, c: '#fff' });
      }
      const y0 = 24 + rows * 34 + 10;
      W(z, `stride = gridDim.x × blockDim.x = ${b} × ${t} = ${S}`, 16, y0 + 10, { s: 12.5, b: true, mono: true });
      W(z, `turns of the loop = ⌈${n} ÷ ${S}⌉ = ${turns}`, 16, y0 + 32, { s: 12.5, mono: true, c: z.col.ink2 });
      W(z, 'numbers: global thread id, colours: blocks, red frame: this turn', 16, y0 + 54, { s: 11, c: z.col.ink2 });
      if (s === 0) return `${S} threads will cover ${n} elements. Press Step to run the first turn of the loop.`;
      const lo = (s - 1) * S, hi = Math.min(n, s * S) - 1;
      return `Turn ${s} handles elements ${lo} to ${hi}. Thread i works on i + ${s - 1} × ${S}${hi - lo + 1 < S ? `, and ${S - (hi - lo + 1)} threads find i ≥ n and leave the loop` : ''}.`;
    }
  });

  /* 2.2 the CPU and GPU timelines of a launch */
  def('asynclaunch', {
    title: 'A kernel launch returns at once', sub: 'Top lane: the CPU thread. Bottom lane: the GPU. Each step is one line of the host program. Times are example inputs.',
    W: 640, H: 250,
    params: [
      { k: 'cp', label: 'Each cudaMemcpy (ms)', v: 2, min: 1, max: 10, step: 1 },
      { k: 'k', label: 'Kernel (ms)', v: 6, min: 1, max: 20, step: 1 },
      { k: 'cpu', label: 'CPU work after the launch (ms)', v: 5, min: 0, max: 20, step: 1 },
      { k: 'sync', label: 'cudaDeviceSynchronize right after the launch', type: 'check', v: false }
    ],
    tips: [
      { t: 'The CPU work runs while the kernel runs. The copy back waits for the kernel.', set: { cp: 2, k: 6, cpu: 5, sync: false }, play: true },
      { t: 'A sync right after the launch makes the CPU wait, so nothing overlaps.', set: { sync: true }, play: true }
    ],
    steps: () => 5,
    draw(z) {
      const { cp, k, cpu, sync } = z.p, g = z.g, s = z.step;
      /* times of each event */
      const t1 = cp, launch = t1 + 0.3, kEnd = t1 + k, cpuStart = sync ? kEnd : launch, cpuEnd = cpuStart + cpu;
      const backStart = Math.max(cpuEnd, kEnd), end = backStart + cp, sx = 470 / Math.max(end, 1);
      const lane = (y, lab) => { W(z, lab, 16, y + 20, { s: 12, b: true }); D.rect(g, 150, y, 470, 30, { fill: z.col.bg, stroke: z.col.line, w: 0.5 }); };
      lane(30, 'CPU thread'); lane(100, 'GPU');
      const bar = (y, a, b2, col, lab) => { if (b2 <= a) return; D.rect(g, 150 + a * sx, y, Math.max(1, (b2 - a) * sx - 1), 30, { fill: col }); if ((b2 - a) * sx > 60) W(z, lab, 150 + a * sx + 4, y + 19, { s: 11, c: '#fff', b: true }); };
      if (s >= 1) { bar(30, 0, t1, z.col.orange, 'memcpy in'); bar(100, 0, t1, z.col.purple, 'copy in'); }
      if (s >= 2) { bar(30, t1, launch, z.col.cv, ''); bar(100, t1, kEnd, z.col.green, 'kernel'); }
      if (s >= 3) { if (sync) bar(30, launch, kEnd, z.col.red, 'waiting'); bar(30, cpuStart, cpuEnd, z.col.teal, 'CPU work'); }
      if (s >= 4) { bar(30, cpuEnd, backStart, z.col.red, 'waiting'); bar(30, backStart, end, z.col.orange, 'memcpy out'); bar(100, backStart, end, z.col.purple, 'copy out'); }
      if (s >= 5) W(z, `total ${fmt(Math.round(end * 10) / 10)} ms, without overlap it would be ${fmt(2 * cp + k + cpu)} ms`, 16, 170, { s: 13, b: true, c: z.col.cv });
      W(z, 'orange: CPU inside cudaMemcpy, red: CPU waiting, teal: CPU doing its own work', 16, 205, { s: 11, c: z.col.ink2 });
      W(z, 'green: kernel, purple: data on the PCIe bus', 16, 225, { s: 11, c: z.col.ink2 });
      const msg = [
        'The host program has five lines: copy in, launch, CPU work, copy back, done. Press Step to run them.',
        'cudaMemcpy host to device returns only when the copy is done, so the CPU waits.',
        'The launch puts the kernel in a queue and returns at once. The GPU starts it while the CPU moves on.',
        sync ? 'cudaDeviceSynchronize makes the CPU wait for the kernel before it does its own work.' : 'The CPU does its own work while the kernel runs. This overlap is free speed.',
        'cudaMemcpy device to host waits for the kernel in the same stream, then copies the result back.',
        `The program is done after ${fmt(Math.round(end * 10) / 10)} ms. ${sync ? 'The early sync cost the overlap.' : 'The overlap saved time.'}`];
      return msg[s];
    }
  });

  /* 3.1 pageable, pinned and managed host memory */
  def('hostmem', {
    title: 'Pageable, pinned and managed memory', sub: 'Copying a buffer to the GPU in chunks. Pageable memory first goes through a pinned staging buffer. The speeds are example inputs, measure your own with bandwidthTest.',
    W: 640, H: 260,
    params: [
      { k: 'mode', label: 'Host memory', type: 'select', v: 'page', opts: [['page', 'pageable (malloc, new)'], ['pin', 'pinned (cudaMallocHost)'], ['um', 'managed (cudaMallocManaged), no prefetch'], ['umpre', 'managed, with cudaMemPrefetchAsync']] },
      { k: 'ch', label: 'Chunks', v: 8, min: 2, max: 16, step: 1 },
      { k: 'stage', label: 'CPU staging copy per chunk (example, ms)', v: 1, min: 0, max: 5, step: 0.5 },
      { k: 'dma', label: 'PCIe transfer per chunk (example, ms)', v: 1, min: 0.5, max: 5, step: 0.5 },
      { k: 'fault', label: 'Extra cost per page fault (example, ms)', v: 1.5, min: 0, max: 5, step: 0.5 }
    ],
    tips: [
      { t: 'Pageable: each chunk is copied by the CPU into a pinned buffer before the DMA engine can send it.', set: { mode: 'page' }, play: true },
      { t: 'Pinned: the DMA engine reads straight from your buffer. Needed for cudaMemcpyAsync overlap.', set: { mode: 'pin' }, play: true },
      { t: 'Managed without prefetch: the kernel faults and pages move one by one.', set: { mode: 'um' }, play: true },
      { t: 'Managed with prefetch: one bulk move before the kernel, close to pinned speed.', set: { mode: 'umpre' }, play: true }
    ],
    steps: z => z.p.ch,
    draw(z) {
      const { mode, ch, stage, dma, fault } = z.p, g = z.g, s = Math.min(z.step, ch);
      const per = mode === 'page' ? stage + dma : mode === 'um' ? dma + fault : dma;
      const total = per * ch, worst = (Math.max(stage, fault) + dma) * ch, sx = 470 / worst;
      W(z, 'host buffer', 16, 52, { s: 12, b: true }); W(z, 'GPU memory', 16, 182, { s: 12, b: true });
      const cw = Math.min(36, 470 / ch);
      for (let i = 0; i < ch; i++) {
        D.rect(g, 150 + i * cw, 34, cw - 3, 28, { fill: i < s ? z.col.line : z.col.cv });
        D.rect(g, 150 + i * cw, 164, cw - 3, 28, { fill: i < s ? z.col.green : z.col.bg, stroke: z.col.line, w: 0.5 });
      }
      if (mode === 'page') { D.rect(g, 150, 92, 120, 26, { fill: s && s < ch ? z.col.orange : z.col.bg, stroke: z.col.orange }); W(z, 'pinned staging buffer', 156, 109, { s: 11, c: s && s < ch ? '#fff' : z.col.ink2 }); }
      if (mode === 'um' && s) W(z, `${s} page fault${s > 1 ? 's' : ''}`, 300, 110, { s: 12, b: true, c: z.col.red });
      if (mode === 'umpre') W(z, 'one prefetch moves everything in stream order', 300, 110, { s: 12, c: z.col.ink2 });
      if (mode === 'pin') W(z, 'DMA reads the buffer directly', 300, 110, { s: 12, c: z.col.ink2 });
      D.rect(g, 150, 214, total * sx * s / ch, 14, { fill: z.col.purple });
      W(z, `time ${fmt(Math.round(per * s * 10) / 10)} of ${fmt(Math.round(total * 10) / 10)} ms`, 16, 226, { s: 12, b: true });
      const name = { page: 'pageable', pin: 'pinned', um: 'managed', umpre: 'prefetched managed' }[mode];
      if (s === 0) return `${ch} chunks of ${name} memory will move to the GPU. Press Step to move the first chunk.`;
      const why = { page: `The CPU first copies the chunk into pinned staging memory (${stage} ms), then the DMA engine sends it (${dma} ms).`, pin: `The DMA engine sends it straight from your buffer in ${dma} ms.`, um: `The GPU touched a page it did not have, so it faulted (${fault} ms) and the driver moved it (${dma} ms).`, umpre: `The prefetch moves it in bulk in ${dma} ms, with no fault.` }[mode];
      return `Chunk ${s} has reached the GPU. ${why}`;
    }
  });

  /* 3.2 array of structs against struct of arrays: what one warp reads */
  def('aossoa', {
    title: 'Array of structs against struct of arrays', sub: '8 threads of a warp each read the field x of particle i. Each box is 4 bytes. Grey lines mark 32 byte sectors, the unit memory is read in.',
    W: 640, H: 270,
    params: [
      { k: 'lay', label: 'Layout', type: 'select', v: 'aos', opts: [['aos', 'array of structs: p[i].x, p[i].y ...'], ['soa', 'struct of arrays: x[i], y[i] ...']] },
      { k: 'f', label: 'Fields per particle (floats)', v: 4, min: 1, max: 8, step: 1 },
      { k: 'lanes', label: 'Threads shown', v: 8, min: 4, max: 16, step: 4 }
    ],
    tips: [
      { t: 'AoS with 4 fields: lanes read every 4th float, so 4 times more sectors than needed.', set: { lay: 'aos', f: 4, lanes: 8 }, play: true },
      { t: 'SoA: the same 8 reads are 32 contiguous bytes, one sector.', set: { lay: 'soa', f: 4, lanes: 8 }, play: true },
      { t: 'AoS with 8 fields: every lane hits its own sector.', set: { lay: 'aos', f: 8, lanes: 8 }, play: true }
    ],
    steps: z => z.p.lanes,
    draw(z) {
      const { lay, f, lanes } = z.p, g = z.g, s = Math.min(z.step, lanes);
      const words = lay === 'aos' ? lanes * f : lanes * f, per = 32, cw = Math.min(19, 608 / per);
      const fieldOf = w => lay === 'aos' ? w % f : Math.floor(w / lanes), itemOf = w => lay === 'aos' ? Math.floor(w / f) : w % lanes;
      const addr = i => lay === 'aos' ? i * f : i;   /* word index of x of particle i */
      const read = new Set(), sectors = new Set();
      for (let i = 0; i < s; i++) { read.add(addr(i)); sectors.add(Math.floor(addr(i) / 8)); }
      const names = 'xyzwabcd';
      for (let w = 0; w < words; w++) {
        const x = 16 + (w % per) * cw, y = 30 + Math.floor(w / per) * 38, hit = read.has(w), sec = sectors.has(Math.floor(w / 8));
        D.rect(g, x, y, cw - 1, 26, { fill: hit ? z.col.red : sec ? z.col.orange : z.col.bg, stroke: z.col.line, w: 0.5 });
        W(z, names[fieldOf(w)], x + (cw - 1) / 2, y + 12, { s: 9, a: 'center', mono: true, c: hit || sec ? '#fff' : z.col.ink2 });
        W(z, String(itemOf(w)), x + (cw - 1) / 2, y + 23, { s: 8, a: 'center', mono: true, c: hit || sec ? '#fff' : z.col.ink2 });
        if (w % 8 === 0) D.line(g, x - 0.5, y - 4, x - 0.5, y + 30, z.col.ink2, 1.5);
      }
      const rowsUsed = Math.ceil(words / per), y0 = 30 + rowsUsed * 38 + 6;
      const need = Math.ceil(lanes * 4 / 32), got = sectors.size, all = new Set(); for (let i = 0; i < lanes; i++) all.add(Math.floor(addr(i) / 8));
      W(z, `sectors read so far: ${got}   at the end: ${all.size}   minimum for ${lanes} floats: ${need}`, 16, y0 + 10, { s: 12.5, b: true, c: all.size > need ? z.col.red : z.col.green });
      W(z, `useful bytes: ${fmt(Math.round(100 * need / all.size))} % of what is fetched`, 16, y0 + 32, { s: 12, c: z.col.ink2 });
      W(z, 'red: the float a lane wants, orange: other bytes of the same sector, fetched anyway', 16, y0 + 54, { s: 11, c: z.col.ink2 });
      if (s === 0) return `${lanes} lanes will read x of particles 0 to ${lanes - 1}. Press Step to follow lane 0.`;
      const a = addr(s - 1);
      return `Lane ${s - 1} reads byte ${a * 4}, in sector ${Math.floor(a / 8)}. ${lay === 'aos' ? `Neighbouring lanes are ${f * 4} bytes apart, so ${f > 1 ? 'the warp drags in fields it does not use' : 'they are contiguous'}.` : 'Neighbouring lanes are 4 bytes apart, so the warp reads whole sectors with no waste.'}`;
    }
  });

  /* 4.1 float addition order: the same numbers, different sums */
  const f32 = Math.fround;
  def('floatorder', {
    title: 'Adding floats in a different order', sub: 'The same numbers added one by one in FP32, in the order you pick. Each step is one addition, rounded to the nearest float.',
    W: 640, H: 270,
    params: [
      { k: 'vals', label: 'Numbers (comma separated)', type: 'text', v: '100000000, 1, 1, 1, 1, 1, 1, 1, 1, -100000000' },
      { k: 'ord', label: 'Order', type: 'select', v: 'left', opts: [['left', 'left to right (one CPU thread)'], ['small', 'smallest magnitude first'], ['tree', 'pairs, like a GPU tree reduction']] },
      { k: 'ans', label: 'Show the exact sum', type: 'check', v: false, reveal: true }
    ],
    tips: [
      { t: 'Left to right: each 1 is lost next to 100,000,000, so the sum is 0, not 8.', set: { vals: '100000000, 1, 1, 1, 1, 1, 1, 1, 1, -100000000', ord: 'left' }, play: true },
      { t: 'Smallest first: the ones add to 8 before they meet the big numbers.', set: { ord: 'small' }, play: true },
      { t: 'Tree order: a GPU reduction pairs neighbours, which gives yet another answer.', set: { ord: 'tree' }, play: true },
      { t: '0.1 ten times: not exactly 1 in FP32.', set: { vals: '0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1', ord: 'left' }, play: true }
    ],
    steps: z => Math.max(0, nums(z.p.vals, 16).length - 1),
    draw(z) {
      const g = z.g, v = nums(z.p.vals, 16).map(f32), ord = z.p.ord;
      const ops = [];  /* [a, b, result, label] */
      if (ord === 'tree') {
        let layer = v.slice();
        while (layer.length > 1) { const nx = []; for (let i = 0; i < layer.length; i += 2) { if (i + 1 < layer.length) { const r = f32(layer[i] + layer[i + 1]); ops.push([layer[i], layer[i + 1], r]); nx.push(r); } else nx.push(layer[i]); } layer = nx; }
      } else {
        const list = ord === 'small' ? v.slice().sort((a, b) => Math.abs(a) - Math.abs(b)) : v.slice();
        let acc = list[0] || 0; for (let i = 1; i < list.length; i++) { const r = f32(acc + list[i]); ops.push([acc, list[i], r]); acc = r; }
      }
      const s = Math.min(z.step, ops.length), exact = v.reduce((a, b) => a + b, 0);
      const show = x => { const t = Number.isInteger(x) ? String(x) : x.toPrecision(9); return t.length > 14 ? x.toExponential(4) : t; };
      const first = Math.max(0, s - 7);
      for (let i = first; i < s; i++) {
        const [a, b, r] = ops[i], y = 34 + (i - first) * 24, lost = f32(r - a) !== b;
        W(z, `${i + 1}.`, 16, y, { s: 12, mono: true, c: z.col.ink2 });
        W(z, `${show(a)} + ${show(b)} = ${show(r)}`, 46, y, { s: 12.5, mono: true, b: i === s - 1, c: lost ? z.col.red : z.col.ink });
        if (lost) W(z, 'rounded', 470, y, { s: 11, c: z.col.red });
      }
      const res = s ? ops[s - 1][2] : (v[0] || 0);
      W(z, `FP32 result so far: ${show(res)}`, 16, 222, { s: 13, b: true, c: z.col.cv });
      if (z.p.ans) W(z, `exact sum (computed in FP64): ${show(exact)}`, 16, 248, { s: 12, c: z.col.ink2 });
      if (s === 0) return `There are ${v.length} numbers to add in FP32, ${ops.length} additions in this order. Press Step for the first one.`;
      const [a, b, r] = ops[s - 1], lost = f32(r - a) !== b;
      return `Addition ${s} gives ${show(r)}. ${lost ? 'The exact answer needed more than 24 bits of mantissa, so it was rounded and part of the smaller number was lost.' : 'This one was exact.'}`;
    }
  });
})();
