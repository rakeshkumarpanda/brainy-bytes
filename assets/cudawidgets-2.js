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
