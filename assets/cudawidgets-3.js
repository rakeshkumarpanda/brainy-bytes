/* ===== GPU Programming animations added in the Dec 2026 gap round (cudawidgets-3). Framework: assets/cvviz.js, helpers in window.CUDAZ. ===== */
(() => {
  const { def, D, f, esc } = CVZ;
  const { cdiv, fmt, W } = window.CUDAZ;
})();

/* ---------- 1.4 a GPU server from the inside, and the cost of a training run ---------- */
(() => {
  const { def, D } = CVZ, { fmt, W } = CUDAZ;
  /* link name, GB/s one way, where it sits. Sources: Hopper in-depth blog and H100 page (HBM 3.35 TB/s, NVLink 900 GB/s
     total, PCIe Gen5 64 GB/s each way), B200: DGX B200 page (64 TB/s for 8 GPUs, NVLink 5 1.8 TB/s), ConnectX-7 400 Gb/s. */
  const LINKS = [
    ['GPU chip', 0, 'The H100 SXM chip: 132 SMs, 50 MB of L2 cache, 80 billion transistors.'],
    ['HBM next to the chip', 3350, 'HBM3 stacks sit beside the chip on the same package: 80 GB at 3.35 TB/s.'],
    ['NVLink to the NVSwitch', 450, 'NVLink 4 gives each H100 900 GB/s in total, so about 450 GB/s each way, to every other GPU through the NVSwitch chips.'],
    ['PCIe Gen5 to the CPU', 64, 'PCIe Gen5 x16 carries 64 GB/s each way between the CPU memory and the GPU.'],
    ['Network card to other servers', 50, 'One ConnectX-7 card per GPU at 400 Gb/s, which is 50 GB/s, joins this box to the other boxes in the cluster.']
  ];
  def('gpubox', {
    title: 'Inside an 8 GPU server: how fast is each road?', sub: 'Step from the chip outwards. Each road is slower than the one before. Change the amount of data and see how long each road takes to carry it.',
    W: 620, H: 300,
    params: [
      { k: 'gb', label: 'Data to move (GB)', v: 10, min: 0.1, max: 200, step: 0.1 },
      { k: 'gpu', label: 'Server', type: 'select', v: 'h100', opts: [['h100', 'DGX H100 (8 × H100 SXM)'], ['b200', 'DGX B200 (8 × B200)']] }
    ],
    tips: [
      { t: 'Move 10 GB. HBM carries it in about 3 ms, PCIe needs about 156 ms. That is why data should stay on the GPU.', set: { gb: 10, gpu: 'h100' }, play: true },
      { t: 'Switch to the DGX B200. HBM and NVLink get about twice as fast, PCIe and the network stay the same here.', set: { gb: 10, gpu: 'b200' }, play: true },
      { t: 'Move 140 GB, the size of a 70 billion parameter model in BF16. Even over NVLink it takes a third of a second.', set: { gb: 140, gpu: 'h100' }, play: true }
    ],
    steps: () => LINKS.length + 1,
    draw(z) {
      const g = z.g, s = z.step, b = z.p.gpu === 'b200';
      const bw = LINKS.map(l => l[1]).slice();
      if (b) { bw[1] = 8000; bw[2] = 900; }
      const on = i => s === i + 1 || s === LINKS.length + 1;
      for (let i = 0; i < 8; i++) {
        const x = 16 + i * 74;
        D.rect(g, x, 26, 66, 50, { fill: on(0) && i === 0 ? z.col.cv : z.col.bg, stroke: z.col.line });
        W(z, `GPU ${i}`, x + 33, 47, { s: 11, a: 'center', b: true, c: on(0) && i === 0 ? '#fff' : z.col.ink });
        D.rect(g, x + 6, 56, 54, 14, { fill: on(1) ? z.col.green : z.col.surf, stroke: z.col.line, w: 0.5 });
        W(z, 'HBM', x + 33, 67, { s: 9.5, a: 'center', c: on(1) ? '#fff' : z.col.ink2 });
        D.line(g, x + 33, 76, x + 33, 104, on(2) ? z.col.orange : z.col.line, on(2) ? 3 : 1.5);
        D.line(g, x + 33, 130, x + 33, 158, on(3) ? z.col.purple : z.col.line, on(3) ? 3 : 1.5);
      }
      W(z, b ? 'one 180 GB GPU, 1000 W' : 'one 80 GB GPU, 700 W', 16, 18, { s: 10.5, c: z.col.ink2 });
      D.rect(g, 16, 104, 584, 26, { fill: on(2) ? z.col.orange : z.col.bg, stroke: z.col.line });
      W(z, `NVSwitch chips: every GPU talks to every other GPU at ${fmt(bw[2] * 2)} GB/s in total`, 308, 122, { s: 11, a: 'center', b: true, c: on(2) ? '#fff' : z.col.ink });
      D.rect(g, 16, 158, 280, 30, { fill: on(3) ? z.col.purple : z.col.bg, stroke: z.col.line });
      W(z, '2 CPUs, 2 TB of system memory, PCIe Gen5', 156, 178, { s: 10.5, a: 'center', b: true, c: on(3) ? '#fff' : z.col.ink });
      D.rect(g, 320, 158, 280, 30, { fill: on(4) ? z.col.red : z.col.bg, stroke: z.col.line });
      W(z, '8 network cards, 400 Gb/s each', 460, 178, { s: 10.5, a: 'center', b: true, c: on(4) ? '#fff' : z.col.ink });
      const gb = z.p.gb, rows = [1, 2, 3, 4];
      const tmax = Math.max(...rows.map(i => gb / bw[i]));
      rows.forEach((i, r) => {
        const y = 202 + r * 23, t = gb / bw[i], show = s > i;
        W(z, LINKS[i][0], 16, y + 13, { s: 10.5, c: show ? z.col.ink : z.col.ink2 });
        if (show) {
          const w = Math.max(2, 250 * Math.log10(1 + 9 * t / tmax));
          D.rect(g, 220, y + 2, w, 15, { fill: [z.col.green, z.col.orange, z.col.purple, z.col.red][r] });
          W(z, `${fmt(bw[i])} GB/s: ${t < 1 ? fmt(Math.round(t * 10000) / 10) + ' ms' : fmt(Math.round(t * 100) / 100) + ' s'}`, 226 + w, y + 14, { s: 10.5, mono: true });
        }
      });
      if (s === 0) return 'A server is a set of roads of different speeds. Press Step to walk from the chip outwards.';
      if (s <= LINKS.length) {
        const i = s - 1, extra = i ? ` Carrying ${fmt(gb)} GB takes ${fmt(Math.round(gb / bw[i] * 10000) / 10)} ms.` : '';
        return `${LINKS[i][0]}. ${LINKS[i][2].replace('H100 SXM chip', b ? 'B200 package (two dies that act as one GPU)' : 'H100 SXM chip')}${extra}`;
      }
      return `All roads together. HBM is about ${fmt(Math.round(bw[1] / bw[3]))} times faster than PCIe. Keep data on the GPU, talk to the other GPUs over NVLink, and use the network only for what must leave the box.`;
    }
  });

  def('gpucost', {
    title: 'What does a training run cost?', sub: 'Start from the GPU hours a run needs. Step through how long it takes on your cluster, what it costs on demand and on spot, and how much energy it uses.',
    W: 620, H: 280,
    params: [
      { k: 'mh', label: 'GPU hours (millions)', v: 1.46, min: 0.01, max: 40, step: 0.01, help: 'Llama 3.1 8B used 1.46 million H100 hours (model card).' },
      { k: 'n', label: 'GPUs in your cluster', v: 1024, min: 8, max: 16384, step: 8 },
      { k: 'od', label: 'On demand price per GPU hour ($)', v: 4.59, min: 0.5, max: 15, step: 0.01 },
      { k: 'sp', label: 'Spot price per GPU hour ($)', v: 3.78, min: 0.2, max: 15, step: 0.01 },
      { k: 'lost', label: 'Work redone after spot interruptions (%)', v: 10, min: 0, max: 60, step: 1 },
      { k: 'kw', label: 'Power per GPU (kW, 0.7 = H100 SXM TDP)', v: 0.7, min: 0.1, max: 1.4, step: 0.05 }
    ],
    tips: [
      { t: 'Llama 3.1 8B: 1.46 million H100 hours. On 1024 GPUs that is about 59 days. At $4.59 an hour it costs about $6.7 million.', set: { mh: 1.46, n: 1024, od: 4.59, sp: 3.78, lost: 10, kw: 0.7 }, play: true },
      { t: 'Llama 3.1 405B: 30.84 million GPU hours on 16,384 GPUs. More GPUs make it faster, not cheaper.', set: { mh: 30.84, n: 16384, od: 4.59, sp: 3.78, lost: 10, kw: 0.7 }, play: true },
      { t: 'Spot only pays off while the redone work stays small. Push the redone work to 30 percent and watch the saving shrink.', set: { mh: 1.46, n: 1024, od: 4.59, sp: 3.78, lost: 30, kw: 0.7 }, play: true }
    ],
    steps: () => 5,
    draw(z) {
      const g = z.g, { mh, n, od, sp, lost, kw } = z.p, s = z.step, h = mh * 1e6;
      const days = h / n / 24, cOd = h * od, hSp = h * (1 + lost / 100), cSp = hSp * sp, mwh = h * kw / 1000;
      const M = v => '$' + fmt(Math.round(v / 1e4) / 100) + ' M';
      const rows = [
        ['GPU hours', `${fmt(mh)} million`, 1],
        ['Wall clock', `${fmt(Math.round(days * 10) / 10)} days on ${fmt(n)} GPUs`, 2],
        ['On demand', M(cOd), 3],
        ['Spot (with redo)', `${M(cSp)} for ${fmt(Math.round(hSp / 1e4) / 100)} M hours`, 4],
        ['Energy at full power', `${fmt(Math.round(mwh))} MWh`, 5]
      ];
      rows.forEach(([a, v, k], i) => {
        const y = 20 + i * 34, hit = s === k;
        D.rect(g, 16, y, 588, 28, { fill: hit ? z.col.cv : (s >= k ? z.col.surf : z.col.bg), stroke: z.col.line, w: 0.5 });
        W(z, a, 28, y + 19, { s: 12, b: true, c: hit ? '#fff' : z.col.ink });
        if (s >= k) W(z, v, 220, y + 19, { s: 12, mono: true, c: hit ? '#fff' : z.col.ink });
      });
      if (s >= 4) {
        const mx = Math.max(cOd, cSp), y = 200;
        D.rect(g, 140, y, 400 * cOd / mx, 18, { fill: z.col.orange });
        D.rect(g, 140, y + 26, 400 * cSp / mx, 18, { fill: z.col.green });
        W(z, 'on demand', 16, y + 14, { s: 11 }); W(z, 'spot', 16, y + 40, { s: 11 });
        W(z, cSp < cOd ? `spot saves ${fmt(Math.round(100 * (1 - cSp / cOd)))}%` : 'spot costs more here', 140, y + 68, { s: 12, b: true, c: cSp < cOd ? z.col.green : z.col.red });
      }
      const say = [
        'Every training run starts from one number: how many GPU hours it needs. Press Step.',
        `The run needs ${fmt(mh)} million GPU hours. One GPU hour is one GPU busy for one hour.`,
        `Wall clock days = GPU hours ÷ GPUs ÷ 24 = ${fmt(h)} ÷ ${fmt(n)} ÷ 24 = ${fmt(Math.round(days * 10) / 10)} days. Doubling the GPUs halves the days, if the code scales.`,
        `On demand cost = GPU hours × price = ${fmt(h)} × $${od} = ${M(cOd)}. The number of GPUs does not change the bill, only the days.`,
        `Spot is cheaper per hour but can be taken away. Redoing ${lost}% of the work gives ${fmt(Math.round(hSp))} hours × $${sp} = ${M(cSp)}.`,
        `Energy = GPU hours × kW = ${fmt(h)} × ${kw} = ${fmt(Math.round(mwh))} MWh for the GPUs alone, before CPUs, network and cooling.`
      ];
      return say[s];
    }
  });
})();

/* ---------- 9.4 Hopper and Blackwell: clusters and distributed shared memory, warp specialisation, block scaled FP4 ---------- */
(() => {
  const { def, D } = CVZ, { fmt, W } = CUDAZ;
  def('cluster', {
    title: 'A thread block cluster shares its shared memory', sub: 'Blocks of one cluster run at the same time on nearby SMs and can read each other\'s shared memory. Step through a cluster wide sum and compare with the trip through global memory.',
    W: 620, H: 310,
    params: [
      { k: 'c', label: 'Blocks in the cluster', type: 'select', v: '4', opts: [['2', '2'], ['4', '4'], ['8', '8 (largest portable size)'], ['16', '16 (non portable, H100 only with an opt in)']] },
      { k: 'kb', label: 'Shared memory per block (KB)', v: 64, min: 1, max: 227, step: 1 },
      { k: 'vals', label: 'Partial sum of each block (comma separated)', type: 'text', v: '5, 3, 8, 2, 7, 1, 4, 6, 9, 2, 3, 5, 8, 1, 6, 4' }
    ],
    tips: [
      { t: 'Four blocks each hold a partial sum. After cluster.sync(), block 0 reads the other three directly from their shared memory.', set: { c: '4', kb: 64 }, play: true },
      { t: 'A cluster of 8 is the largest size every Hopper GPU must accept. Shared memory across the cluster adds up to 8 × the per block amount.', set: { c: '8', kb: 64 }, play: true },
      { t: '16 blocks need cudaFuncAttributeNonPortableClusterSizeAllowed. With 227 KB each the cluster holds over 3.5 MB of shared memory.', set: { c: '16', kb: 227 }, play: true }
    ],
    steps: () => 4,
    draw(z) {
      const g = z.g, c = +z.p.c, s = z.step, kb = z.p.kb;
      const v = String(z.p.vals).split(/[ ,]+/).map(Number).filter(x => !isNaN(x));
      while (v.length < c) v.push(0);
      const cols = Math.min(c, 8), rows = Math.ceil(c / 8), bw = 66, bh = 58, gap = 8;
      for (let i = 0; i < c; i++) {
        const x = 16 + (i % 8) * (bw + gap), y = 34 + Math.floor(i / 8) * (bh + 14);
        const hot = s >= 3 && i > 0, me = s >= 3 && i === 0;
        D.rect(g, x, y, bw, bh, { fill: me ? z.col.cv : z.col.bg, stroke: hot ? z.col.orange : z.col.line, w: hot ? 2.5 : 1 });
        W(z, `block ${i}`, x + bw / 2, y + 16, { s: 10.5, a: 'center', b: true, c: me ? '#fff' : z.col.ink });
        W(z, `SM ${i}`, x + bw / 2, y + 30, { s: 9.5, a: 'center', c: me ? '#fff' : z.col.ink2 });
        if (s >= 1) W(z, `part = ${fmt(v[i])}`, x + bw / 2, y + 48, { s: 10, a: 'center', mono: true, c: me ? '#fff' : z.col.ink });
        if (hot && i < 8) D.arrow(g, x + bw / 2, y + bh + 2, 16 + bw / 2 + 4, 34 + bh + 6, z.col.orange, 1.2, 6);
      }
      W(z, `cluster of ${c} block${c > 1 ? 's' : ''}, one GPC`, 16, 22, { s: 11, b: true, c: z.col.ink2 });
      const y0 = 34 + rows * (bh + 14) + 20;
      if (s >= 2) { D.rect(g, 16, y0, 588, 22, { fill: s === 2 ? z.col.purple : z.col.surf }); W(z, 'cluster.sync(): every block of the cluster has written its part', 310, y0 + 15, { s: 11, a: 'center', b: true, c: s === 2 ? '#fff' : z.col.ink }); }
      const tot = v.slice(0, c).reduce((a, b) => a + b, 0);
      if (s >= 3) W(z, `block 0 reads ${c - 1} remote parts with map_shared_rank and adds: total = ${fmt(tot)}`, 16, y0 + 46, { s: 11.5, b: true, c: z.col.cv });
      if (s >= 4) {
        W(z, `shared memory the cluster can reach: ${c} × ${kb} KB = ${fmt(c * kb)} KB`, 16, y0 + 70, { s: 11.5, mono: true });
        W(z, 'without a cluster: write to global memory, end the kernel or use atomics, read back', 16, y0 + 92, { s: 11, c: z.col.ink2 });
      }
      return [
        'A cluster is a group of blocks that the GPU promises to run at the same time. Press Step.',
        `Each block computes its own partial sum in its own shared memory, as in chapter 5.1.`,
        'All blocks wait at cluster.sync(). It is a barrier for the whole cluster, so every part is written before anyone reads it.',
        `Block 0 maps the shared memory of the other blocks into its own address space and reads them directly over the SM to SM network. Total = ${fmt(tot)}.`,
        `Distributed shared memory gives the cluster ${fmt(c * kb)} KB of fast on chip memory. NVIDIA reports about 7 times faster exchange than going through global memory.`
      ][s];
    }
  });

  def('warpspec', {
    title: 'Warp specialisation: producers load, consumers compute', sub: 'One producer warp asks TMA for the next tiles while consumer warp groups run wgmma on the tiles already in shared memory. Change the stages and the times and step through the timeline.',
    W: 620, H: 260,
    params: [
      { k: 'st', label: 'Pipeline stages (tile buffers in shared memory)', v: 2, min: 1, max: 5, step: 1 },
      { k: 'ld', label: 'Time to load one tile (units)', v: 3, min: 1, max: 8, step: 1 },
      { k: 'mm', label: 'Time to multiply one tile (units)', v: 4, min: 1, max: 8, step: 1 },
      { k: 'k', label: 'Tiles along K', v: 6, min: 2, max: 10, step: 1 }
    ],
    tips: [
      { t: 'One stage: the consumer waits for each load, then the producer waits for the buffer. Nothing overlaps.', set: { st: 1, ld: 3, mm: 4, k: 6 }, play: true },
      { t: 'Two stages: loads hide behind multiplies. The run is close to load + K × multiply.', set: { st: 2, ld: 3, mm: 4, k: 6 }, play: true },
      { t: 'Loads slower than multiplies: more stages cannot help, memory is the limit.', set: { st: 4, ld: 6, mm: 3, k: 6 }, play: true }
    ],
    steps: z => z.p.k,
    draw(z) {
      const g = z.g, { st, ld, mm, k } = z.p, s = z.step;
      const L = [], M = [];
      for (let i = 0; i < k; i++) {
        const free = i >= st ? M[i - st][1] : 0;
        const a = Math.max(i ? L[i - 1][1] : 0, free);
        L.push([a, a + ld]);
        const b = Math.max(L[i][1], i ? M[i - 1][1] : 0);
        M.push([b, b + mm]);
      }
      const T = M[k - 1][1], sc = 520 / Math.max(T, k * (ld + mm) * 0.6);
      W(z, 'producer warp (TMA loads)', 16, 36, { s: 11, b: true });
      W(z, 'consumer warp groups (wgmma)', 16, 116, { s: 11, b: true });
      for (let i = 0; i < k; i++) {
        const on = i < s, col = on ? (i === s - 1 ? z.col.cv : z.col.surf) : z.col.bg;
        D.rect(g, 80 + L[i][0] * sc, 46, (L[i][1] - L[i][0]) * sc - 1, 34, { fill: on ? z.col.orange : z.col.bg, stroke: z.col.line, w: 0.5 });
        D.rect(g, 80 + M[i][0] * sc, 126, (M[i][1] - M[i][0]) * sc - 1, 34, { fill: on ? col : z.col.bg, stroke: z.col.line, w: 0.5 });
        if ((L[i][1] - L[i][0]) * sc > 18) W(z, `L${i}`, 80 + L[i][0] * sc + 4, 68, { s: 10, mono: true, c: on ? '#fff' : z.col.ink2 });
        if ((M[i][1] - M[i][0]) * sc > 18) W(z, `M${i}`, 80 + M[i][0] * sc + 4, 148, { s: 10, mono: true, c: on && i === s - 1 ? '#fff' : z.col.ink2 });
      }
      D.line(g, 80, 176, 80 + T * sc, 176, z.col.ink2, 1);
      W(z, `finish at ${T} units`, 80 + T * sc, 194, { s: 11, a: 'right', b: true });
      const serial = k * (ld + mm), best = ld + k * Math.max(ld, mm) + (mm > ld ? 0 : mm - 0);
      W(z, `no overlap would take ${serial} units`, 16, 222, { s: 11.5, mono: true });
      W(z, `the slower of load and multiply (${Math.max(ld, mm)}) sets the pace`, 16, 244, { s: 11.5, mono: true, c: z.col.ink2 });
      if (!s) return 'The producer fills a ring of shared memory buffers, the consumers empty it. Press Step to add one tile at a time.';
      const i = s - 1, wait = M[i][0] - (i ? M[i - 1][1] : L[0][1]);
      return `Tile ${i}: loaded from ${L[i][0]} to ${L[i][1]}, multiplied from ${M[i][0]} to ${M[i][1]}.${i >= st ? ` The producer had to wait for buffer ${i % st} to be freed by tile ${i - st}.` : ''}${wait > 0 ? ` The consumers waited ${wait} units for data.` : ' The consumers did not wait.'} With ${st} stage${st > 1 ? 's' : ''} the whole run takes ${T} units against ${serial} without overlap.`;
    }
  });

  const FP4 = [0, 0.5, 1, 1.5, 2, 3, 4, 6];
  const q4 = x => { const a = Math.min(6, Math.abs(x)); let b = 0; FP4.forEach(v => { if (Math.abs(v - a) < Math.abs(b - a)) b = v; }); return Math.sign(x) * b; };
  const e4m3 = x => { if (x <= 0) return 0; const e = Math.max(-6, Math.floor(Math.log2(x))); return Math.min(448, Math.round(x / 2 ** e * 8) / 8 * 2 ** e); };
  def('blockscale', {
    title: 'Block scaled FP4: one small scale per block of numbers', sub: 'FP4 can only hold 0, 0.5, 1, 1.5, 2, 3, 4 and 6. A shared scale per block stretches that grid over the real values. Type your numbers and step through.',
    W: 620, H: 300,
    params: [
      { k: 'vals', label: 'Numbers in one block', type: 'text', v: '0.12, -0.5, 0.03, 0.9, -1.7, 0.25, 0.6, -0.08, 2.4, 0.01, -0.33, 0.75, 1.1, -0.2, 0.05, 0.4' },
      { k: 'fmt', label: 'Format', type: 'select', v: 'nv', opts: [['nv', 'NVFP4: block of 16, FP8 E4M3 scale'], ['mx', 'MXFP4: block of 32, power of two (E8M0) scale'], ['none', 'Plain FP4, no scale']] }
    ],
    tips: [
      { t: 'NVFP4: the scale is the largest magnitude ÷ 6, stored in FP8. The largest number lands exactly on 6.', set: { fmt: 'nv' }, play: true },
      { t: 'MXFP4: the scale must be a power of two, so the grid fits less tightly and the error is a little larger.', set: { fmt: 'mx' }, play: true },
      { t: 'No scale at all: every small number rounds to 0 or 0.5. This is why FP4 needs block scales.', set: { fmt: 'none' }, play: true },
      { t: 'One outlier (50) in the block: the scale grows and the small numbers lose detail. Smaller blocks limit the harm.', set: { vals: '0.12, -0.5, 0.03, 0.9, 50, 0.25, 0.6, -0.08', fmt: 'nv' }, play: true }
    ],
    steps: () => 4,
    draw(z) {
      const g = z.g, s = z.step, m = z.p.fmt;
      const v = String(z.p.vals).split(/[ ,]+/).map(Number).filter(x => !isNaN(x)).slice(0, 16);
      if (!v.length) v.push(0);
      const amax = Math.max(...v.map(Math.abs)) || 1;
      const sc = m === 'none' ? 1 : m === 'nv' ? e4m3(amax / 6) : 2 ** (Math.floor(Math.log2(amax)) - 2);
      const q = v.map(x => q4(x / sc)), back = q.map(x => x * sc);
      const err = v.reduce((a, x, i) => a + Math.abs(x - back[i]), 0) / v.length;
      const n = v.length, cw = Math.min(36, 580 / n);
      const row = (y, lab, arr, on, hl) => {
        W(z, lab, 16, y - 6, { s: 10.5, b: true, c: on ? z.col.ink : z.col.ink2 });
        arr.forEach((x, i) => {
          D.rect(g, 16 + i * cw, y, cw - 2, 22, { fill: on ? (hl ? z.col.cv : z.col.surf) : z.col.bg, stroke: z.col.line, w: 0.5 });
          if (on) W(z, (Math.abs(x) >= 100 ? x.toFixed(0) : Math.abs(x) >= 10 ? x.toFixed(1) : x.toFixed(2)).replace(/^0\./, '.').replace(/^-0\./, '-.'), 16 + i * cw + (cw - 2) / 2, y + 15, { s: cw > 33 ? 9.5 : 8, a: 'center', mono: true, c: hl ? '#fff' : z.col.ink });
        });
      };
      row(30, 'your numbers', v, true, s === 0);
      row(84, `÷ scale ${m === 'none' ? '(none)' : fmt(+sc.toPrecision(4))}`, v.map(x => x / sc), s >= 1, s === 1);
      row(138, 'rounded to the FP4 grid (stored, 4 bits each)', q, s >= 2, s === 2);
      row(192, '× scale again (what the tensor core uses)', back, s >= 3, s === 3);
      if (s >= 4) {
        W(z, `average error ${fmt(+err.toPrecision(3))}`, 16, 244, { s: 13, b: true, c: z.col.cv });
        const bits = m === 'nv' ? 4 + 8 / 16 : m === 'mx' ? 4 + 8 / 32 : 4;
        W(z, `storage: ${bits} bits per number (${m === 'nv' ? '4 + one 8 bit scale per 16' : m === 'mx' ? '4 + one 8 bit scale per 32' : 'no scale'})`, 16, 268, { s: 11.5, mono: true });
      }
      return [
        `A block of ${n} numbers waits to be stored in 4 bits each. The largest magnitude is ${fmt(amax)}.`,
        m === 'none' ? 'Plain FP4 has no scale, so the numbers go straight onto the grid.' : m === 'nv' ? `NVFP4 picks scale = largest ÷ 6 = ${fmt(+(amax / 6).toPrecision(4))}, rounded to FP8 E4M3 gives ${fmt(+sc.toPrecision(4))}. Dividing puts the largest value near 6, the top of the FP4 grid.` : `MXFP4 picks a power of two: 2^(⌊log₂ ${fmt(amax)}⌋ − 2) = ${fmt(sc)}. The largest value lands between 4 and 8, and anything above 6 is clipped.`,
        'Each scaled value is rounded to the nearest of ±0, 0.5, 1, 1.5, 2, 3, 4, 6. Those 4 bits are what is stored.',
        'To use the numbers, the hardware multiplies them by the block scale again. Blackwell tensor cores do this inside the matrix multiply.',
        `The average error is ${fmt(+err.toPrecision(3))}. NVFP4 also keeps one FP32 scale for the whole tensor, which this picture leaves out.`
      ][s];
    }
  });
})();

/* ---------- 9.5 attention: online softmax, FlashAttention tiles, memory traffic ---------- */
(() => {
  const { def, D } = CVZ, { fmt, W } = CUDAZ;
  const nums = (s, k) => String(s).split(/[ ,]+/).map(Number).filter(x => !isNaN(x) && isFinite(x)).slice(0, k);
  const r4 = x => +x.toFixed(4);
  def('onlinesoftmax', {
    title: 'Online softmax: one pass with a running max and a running sum', sub: 'Read the scores one at a time. Keep only m (the largest so far) and l (the sum of e^(x − m) so far). When a new maximum arrives, shrink the old sum.',
    W: 620, H: 290,
    params: [
      { k: 'vals', label: 'Scores (up to 10)', type: 'text', v: '2, 1, 4, 3' }
    ],
    tips: [
      { t: 'The worked example: 2, 1, 4, 3. At the 4 the maximum jumps, so the old sum is multiplied by e^(2 − 4) = 0.135.', set: { vals: '2, 1, 4, 3' }, play: true },
      { t: 'Scores that only go down: the maximum never changes and no correction is ever needed.', set: { vals: '9, 7, 4, 1, 0' }, play: true },
      { t: 'Huge scores like 1000 would overflow e^x in FP32. Subtracting the running max keeps every exponent at 0 or below.', set: { vals: '1000, 999, 1002, 998' }, play: true }
    ],
    steps: z => nums(z.p.vals, 10).length + 1,
    draw(z) {
      const g = z.g, v = nums(z.p.vals, 10), n = v.length, s = z.step;
      if (!n) return 'Type some scores.';
      let m = -Infinity, l = 0;
      const hist = [];
      for (let i = 0; i < Math.min(s, n); i++) {
        const mn = Math.max(m, v[i]), corr = m === -Infinity ? 0 : Math.exp(m - mn);
        l = l * corr + Math.exp(v[i] - mn);
        hist.push([v[i], m, mn, corr, l]);
        m = mn;
      }
      const cw = Math.min(56, 580 / n);
      W(z, 'scores x', 16, 24, { s: 11, b: true });
      v.forEach((x, i) => {
        const on = i < s, cur = i === s - 1;
        D.rect(g, 16 + i * cw, 32, cw - 4, 28, { fill: cur ? z.col.cv : on ? z.col.surf : z.col.bg, stroke: z.col.line, w: 0.5 });
        W(z, fmt(x), 16 + i * cw + (cw - 4) / 2, 51, { s: 11, a: 'center', mono: true, c: cur ? '#fff' : z.col.ink });
      });
      if (s >= 1) {
        const shown = Math.min(s, n);
        W(z, `running max m = ${fmt(r4(m))}`, 16, 92, { s: 13, b: true, mono: true, c: z.col.orange });
        W(z, `running sum l = ${fmt(r4(l))}`, 16, 116, { s: 13, b: true, mono: true, c: z.col.green });
        const h = hist[shown - 1];
        if (s <= n) W(z, h[3] && h[2] > h[1] ? `new max: old l × e^(${fmt(h[1])} − ${fmt(h[2])}) = × ${fmt(r4(h[3]))}, then + e^(${fmt(h[0])} − ${fmt(h[2])})` : `l = l + e^(${fmt(h[0])} − ${fmt(r4(h[2]))}) = l + ${fmt(r4(Math.exp(h[0] - h[2])))}`, 16, 142, { s: 11.5, mono: true });
      }
      if (s > n) {
        const p = v.map(x => Math.exp(x - m) / l);
        W(z, 'softmax = e^(x − m) ÷ l', 16, 172, { s: 11, b: true });
        p.forEach((x, i) => {
          const hgt = 70 * x;
          D.rect(g, 16 + i * cw, 254 - hgt, cw - 4, hgt, { fill: z.col.cv });
          W(z, x.toFixed(3), 16 + i * cw + (cw - 4) / 2, 272, { s: cw > 50 ? 10.5 : 9, a: 'center', mono: true });
        });
        W(z, `sum = ${p.reduce((a, b) => a + b, 0).toFixed(3)}`, 604, 172, { s: 11, a: 'right', mono: true });
      }
      if (!s) return 'Softmax needs the largest score and the sum of exponentials. Online softmax finds both in one pass. Press Step.';
      if (s <= n) { const h = hist[s - 1]; return `Score ${fmt(h[0])} arrives. ${h[2] > h[1] && h[1] !== -Infinity ? `It is a new maximum, so the old sum is rescaled by e^(old m − new m) = ${fmt(r4(h[3]))}.` : h[1] === -Infinity ? 'It is the first score, so m = ' + fmt(h[0]) + ' and l = 1.' : 'The maximum stays, so we just add its exponential.'} Now m = ${fmt(r4(h[2]))} and l = ${fmt(r4(h[4]))}.`; }
      return `One pass is done. Every output is e^(x − ${fmt(r4(m))}) ÷ ${fmt(r4(l))}, the same answer as the two pass safe softmax, but the scores were read only once.`;
    }
  });

  def('flashtile', {
    title: 'FlashAttention: walk the tiles, never store the N × N matrix', sub: 'A block keeps one tile of Q in shared memory and walks across the tiles of K and V. Each step makes one small tile of scores, updates m, l and O, and throws the scores away.',
    W: 620, H: 300,
    params: [
      { k: 't', label: 'Tiles drawn along each side (the top left corner of the matrix)', v: 4, min: 2, max: 8, step: 1 },
      { k: 'n', label: 'Sequence length N', type: 'select', v: '4096', opts: [['1024', '1024'], ['4096', '4096'], ['16384', '16384'], ['65536', '65536']] },
      { k: 'b', label: 'Tile size (rows of Q and of K, V per tile)', type: 'select', v: '128', opts: [['64', '64'], ['128', '128']] },
      { k: 'd', label: 'Head size d', type: 'select', v: '64', opts: [['64', '64'], ['128', '128']] }
    ],
    tips: [
      { t: 'Four tiles: Q tile 0 meets K and V tiles 0 to 3, then Q tile 1 starts. The score tiles in the middle are made and dropped.', set: { t: 4, n: '4096', b: '128', d: '64' }, play: true },
      { t: 'N = 65536 with d = 128: the full score matrix would be 8 GB per head in FP16, yet each tile needs only a few KB of shared memory.', set: { t: 6, n: '65536', b: '128', d: '128' }, play: true }
    ],
    steps: z => z.p.t * z.p.t,
    draw(z) {
      const g = z.g, T = z.p.t, s = z.step, N = +z.p.n, d = +z.p.d, B = +z.p.b, all = N / B;
      const cell = Math.min(30, 170 / T), x0 = 120, y0 = 70;
      const qi = s ? Math.floor((s - 1) / T) : -1, kj = s ? (s - 1) % T : -1;
      W(z, 'K and V tiles', x0, y0 - 40, { s: 11, b: true });
      for (let j = 0; j < T; j++) { D.rect(g, x0 + j * cell, y0 - 30, cell - 3, 22, { fill: j === kj ? z.col.orange : z.col.bg, stroke: z.col.line, w: 0.5 }); W(z, `K${j}`, x0 + j * cell + (cell - 3) / 2, y0 - 15, { s: 9.5, a: 'center', c: j === kj ? '#fff' : z.col.ink2 }); }
      W(z, 'Q tiles', 16, y0 - 15, { s: 11, b: true });
      for (let i = 0; i < T; i++) {
        D.rect(g, 64, y0 + i * cell, 46, cell - 3, { fill: i === qi ? z.col.cv : z.col.bg, stroke: z.col.line, w: 0.5 });
        W(z, `Q${i}`, 87, y0 + i * cell + cell / 2 + 3, { s: 9.5, a: 'center', c: i === qi ? '#fff' : z.col.ink2 });
        for (let j = 0; j < T; j++) {
          const k = i * T + j + 1, done = k < s, now = k === s;
          D.rect(g, x0 + j * cell, y0 + i * cell, cell - 3, cell - 3, { fill: now ? z.col.purple : done ? z.col.surf : z.col.bg, stroke: z.col.line, w: 0.5, dash: done ? [2, 2] : null });
        }
      }
      const xr = x0 + T * cell + 24;
      W(z, 'in shared memory now', xr, 30, { s: 11, b: true });
      const kb = x => fmt(Math.round(x / 1024 * 10) / 10) + ' KB';
      W(z, `Q tile ${B} × ${d} FP16: ${kb(B * d * 2)}`, xr, 52, { s: 11, mono: true });
      W(z, `K and V tiles: ${kb(2 * B * d * 2)}`, xr, 72, { s: 11, mono: true });
      W(z, `score tile ${B} × ${B}: ${kb(B * B * 4)} FP32`, xr, 92, { s: 11, mono: true });
      W(z, 'kept per Q row: m, l and the O row', xr, 116, { s: 11, c: z.col.ink2 });
      const full = N * N * 2, gb = x => x >= 2 ** 30 ? fmt(Math.round(x / 2 ** 30 * 100) / 100) + ' GB' : fmt(Math.round(x / 2 ** 20 * 10) / 10) + ' MB';
      W(z, `naive stores S: ${gb(full)} per head`, xr, 150, { s: 11.5, b: true, c: z.col.red });
      W(z, 'FlashAttention stores it: 0 bytes', xr, 172, { s: 11.5, b: true, c: z.col.green });
      const kvReads = s ? (qi * T + kj + 1) : 0;
      W(z, `tiles made: ${kvReads} of the ${T * T} drawn`, xr, 206, { s: 11, mono: true });
      W(z, `whole matrix: ${fmt(all * all)} tiles`, xr, 226, { s: 11, mono: true });
      if (!s) return 'The score matrix S = QKᵀ has N × N entries. FlashAttention never stores it. Press Step.';
      return `Q tile ${qi} meets K and V tile ${kj}. The block computes a ${B} × ${B} tile of scores in shared memory, updates the running max m and sum l of each row, rescales its partial output O and adds P × V. ${kj === T - 1 ? `Row block ${qi} is finished: O is divided by l and written to HBM once.` : 'The score tile is then thrown away.'}`;
    }
  });

  def('attnmem', {
    title: 'Where the bytes go in naive attention', sub: 'Step through the four kernels of a plain attention and count what each reads and writes in HBM. Then compare with one fused FlashAttention kernel.',
    W: 620, H: 280,
    params: [
      { k: 'n', label: 'Sequence length N', v: 4096, min: 256, max: 32768, step: 256 },
      { k: 'd', label: 'Head size d', type: 'select', v: '64', opts: [['64', '64'], ['128', '128']] },
      { k: 'br', label: 'FlashAttention Q tile rows', type: 'select', v: '128', opts: [['64', '64'], ['128', '128'], ['256', '256']] }
    ],
    tips: [
      { t: 'N = 4096, d = 64: the N × N matrices are 64 times bigger than Q, K or V. They are almost all of the traffic.', set: { n: 4096, d: '64', br: '128' }, play: true },
      { t: 'Double N to 8192: naive traffic grows about 4 times, the flash traffic about 4 times too in this simple model, but it never needs the N² buffer in memory.', set: { n: 8192, d: '64', br: '128' }, play: true }
    ],
    steps: () => 5,
    draw(z) {
      const g = z.g, N = z.p.n, d = +z.p.d, br = +z.p.br, s = z.step, b = 2;
      const parts = [
        ['S = Q Kᵀ', 'read Q, K, write S', 2 * N * d + N * N],
        ['P = softmax(S)', 'read S, write P', 2 * N * N],
        ['O = P V', 'read P, V, write O', N * N + 2 * N * d],
        ['', '', 0]
      ];
      const naive = (4 * N * d + 4 * N * N) * b, flash = 2 * N * d * (1 + N / br) * b;
      const mb = x => fmt(Math.round(x / 2 ** 20 * 10) / 10) + ' MB';
      const mx = Math.max(naive, flash);
      parts.slice(0, 3).forEach(([a, w, e], i) => {
        const y = 24 + i * 44, on = s > i;
        W(z, `${i + 1}. ${a}`, 16, y + 14, { s: 12, b: true, c: on ? z.col.ink : z.col.ink2 });
        W(z, w, 16, y + 32, { s: 10.5, c: z.col.ink2 });
        if (on) { const wd = Math.max(2, 330 * e * b / mx); D.rect(g, 180, y + 4, wd, 22, { fill: i === s - 1 ? z.col.red : z.col.surf }); W(z, mb(e * b), 186 + wd, y + 20, { s: 11, mono: true }); }
      });
      if (s >= 4) {
        const y = 160;
        W(z, 'naive total', 16, y + 16, { s: 12, b: true });
        D.rect(g, 180, y + 2, 330 * naive / mx, 20, { fill: z.col.red }); W(z, mb(naive), 186 + 330 * naive / mx, y + 17, { s: 11, mono: true, a: naive / mx > 0.8 ? 'left' : 'left' });
      }
      if (s >= 5) {
        const y = 196;
        W(z, 'FlashAttention', 16, y + 16, { s: 12, b: true });
        D.rect(g, 180, y + 2, Math.max(2, 330 * flash / mx), 20, { fill: z.col.green }); W(z, mb(flash), 186 + Math.max(2, 330 * flash / mx), y + 17, { s: 11, mono: true });
        W(z, `naive ÷ flash ≈ ${(naive / flash).toFixed(1)} times less HBM traffic, and no ${mb(N * N * b)} buffer`, 16, 250, { s: 12, b: true, c: z.col.cv });
      }
      return [
        `Plain attention runs three steps, each a separate kernel, and keeps an N × N matrix (${fmt(N)} × ${fmt(N)}) in HBM between them. Press Step.`,
        `Step 1 reads Q and K (N × d each) and writes the N × N score matrix S: ${mb(parts[0][2] * b)} in FP16.`,
        `Step 2 reads all of S and writes P of the same size. It does only a few FLOPs per number, so it is memory bound.`,
        `Step 3 reads P and V and writes O. Again the N × N matrix dominates the bytes.`,
        `In total about (4Nd + 4N²) × 2 bytes = ${mb(naive)} per head. Almost all of it is the N × N matrices.`,
        `One fused kernel reads Q once, reads K and V once per Q tile of ${br} rows and writes O once: about 2Nd(1 + N ÷ ${br}) × 2 bytes = ${mb(flash)}.`
      ][s];
    }
  });
})();

/* ---------- 9.6 LLM inference: decode roofline, KV cache size, paged KV blocks ---------- */
(() => {
  const { def, D } = CVZ, { fmt, W } = CUDAZ;
  /* H100 SXM: 3.35 TB/s, 989 TFLOP/s dense BF16 (product page). B200 HGX: about 8 TB/s, 2.25 PFLOP/s dense BF16. */
  const G = { h100: ['H100 SXM', 3350, 989], b200: ['B200 (HGX)', 8000, 2250] };
  def('decodeai', {
    title: 'One decode step: is it memory or maths?', sub: 'Every new token reads all the weights once. A batch of B sequences shares that read. Step through the bytes, the FLOPs and the time.',
    W: 620, H: 280,
    params: [
      { k: 'p', label: 'Parameters (billions)', v: 8, min: 1, max: 405, step: 1 },
      { k: 'bytes', label: 'Bytes per weight', type: 'select', v: '2', opts: [['2', '2 (BF16)'], ['1', '1 (FP8 or INT8)'], ['0.5', '0.5 (INT4 or FP4)']] },
      { k: 'b', label: 'Batch (sequences decoded together)', v: 1, min: 1, max: 1024, step: 1 },
      { k: 'gpu', label: 'GPU', type: 'select', v: 'h100', opts: Object.entries(G).map(([k, x]) => [k, x[0]]) }
    ],
    tips: [
      { t: 'Llama 3 8B in BF16, batch 1 on an H100: 16 GB per token, about 4.8 ms, so at most about 209 tokens per second. The maths units are almost idle.', set: { p: 8, bytes: '2', b: 1, gpu: 'h100' }, play: true },
      { t: 'Batch 64: the same weight read now serves 64 tokens. The step takes almost the same time, so throughput rises about 64 times.', set: { p: 8, bytes: '2', b: 64, gpu: 'h100' }, play: true },
      { t: 'INT4 weights: a quarter of the bytes, so batch 1 decode is about 4 times faster. This is why weight only quantisation is popular.', set: { p: 8, bytes: '0.5', b: 1, gpu: 'h100' }, play: true },
      { t: 'Batch 512: now the FLOPs take longer than the bytes. Decode has become compute bound.', set: { p: 8, bytes: '2', b: 512, gpu: 'h100' }, play: true }
    ],
    steps: () => 4,
    draw(z) {
      const g = z.g, { p, b } = z.p, by = +z.p.bytes, [name, bw, tf] = G[z.p.gpu], s = z.step;
      const B = p * 1e9 * by, F = 2 * p * 1e9 * b, tm = B / (bw * 1e9) * 1e3, tc = F / (tf * 1e12) * 1e3, t = Math.max(tm, tc);
      const ai = F / B, ridge = tf * 1e12 / (bw * 1e9);
      const rows = [
        ['weights read per step', `${fmt(Math.round(B / 1e9 * 10) / 10)} GB`, 1],
        ['FLOPs per step (2 per weight per token)', `${fmt(Math.round(F / 1e9))} GFLOP`, 2],
        ['time if memory bound', `${fmt(+tm.toPrecision(3))} ms`, 3],
        ['time if compute bound', `${fmt(+tc.toPrecision(3))} ms`, 3]
      ];
      rows.forEach(([a, v, k], i) => {
        const y = 22 + i * 30;
        W(z, a, 16, y + 14, { s: 11.5, c: s >= k ? z.col.ink : z.col.ink2 });
        if (s >= k) W(z, v, 360, y + 14, { s: 12, mono: true, b: true });
      });
      if (s >= 3) {
        const mx = Math.max(tm, tc), y = 150;
        D.rect(g, 180, y, Math.max(2, 300 * tm / mx), 16, { fill: tm >= tc ? z.col.red : z.col.surf });
        D.rect(g, 180, y + 22, Math.max(2, 300 * tc / mx), 16, { fill: tc > tm ? z.col.red : z.col.surf });
        W(z, 'memory', 16, y + 13, { s: 11 }); W(z, 'maths', 16, y + 35, { s: 11 });
      }
      if (s >= 4) {
        W(z, `intensity ${fmt(+ai.toPrecision(3))} FLOP per byte, ridge of ${name} ${fmt(Math.round(ridge))}`, 16, 220, { s: 12, mono: true });
        W(z, `${tm >= tc ? 'memory bound' : 'compute bound'}: ${fmt(Math.round(b * 1000 / t))} tokens per second at most`, 16, 246, { s: 13, b: true, c: tm >= tc ? z.col.red : z.col.green });
      }
      return [
        'In decode the model makes one new token per sequence per step, and every step must read every weight. Press Step.',
        `The weights are ${fmt(p)} billion × ${by} bytes = ${fmt(Math.round(B / 1e9 * 10) / 10)} GB, read once per step whatever the batch.`,
        `Each weight is used in one multiply and one add for each of the ${fmt(b)} tokens: ${fmt(Math.round(F / 1e9))} GFLOP.`,
        `At ${fmt(bw)} GB/s the read takes ${fmt(+tm.toPrecision(3))} ms. At ${fmt(tf)} TFLOP/s the maths takes ${fmt(+tc.toPrecision(3))} ms. The slower one sets the step time.`,
        `Arithmetic intensity is 2 × batch ÷ bytes per weight = ${fmt(+ai.toPrecision(3))}. Below the ridge (${fmt(Math.round(ridge))}) decode is memory bound. This ignores the KV cache, which adds even more bytes.`
      ][s];
    }
  });

  def('kvcache', {
    title: 'How big is the KV cache?', sub: 'For every token, every layer keeps one key and one value vector per KV head. Step through the product and compare it with the GPU memory.',
    W: 620, H: 280,
    params: [
      { k: 'm', label: 'Model', type: 'select', v: 'l8', opts: [['l8', 'Llama 3 8B: 32 layers, 8 KV heads, head size 128'], ['l70', 'Llama 3 70B: 80 layers, 8 KV heads, 128'], ['l405', 'Llama 3 405B: 126 layers, 8 KV heads, 128'], ['mha', 'Same as 8B but 32 KV heads (no GQA)']] },
      { k: 'ctx', label: 'Tokens per sequence', v: 8192, min: 512, max: 131072, step: 512 },
      { k: 'bs', label: 'Sequences in the batch', v: 16, min: 1, max: 256, step: 1 },
      { k: 'by', label: 'Bytes per number', type: 'select', v: '2', opts: [['2', '2 (BF16)'], ['1', '1 (FP8 KV cache)']] }
    ],
    tips: [
      { t: 'Llama 3 8B: 128 KB per token. 16 sequences of 8192 tokens need 16 GB, the same as the weights.', set: { m: 'l8', ctx: 8192, bs: 16, by: '2' }, play: true },
      { t: 'Without grouped query attention (32 KV heads) the cache is 4 times bigger.', set: { m: 'mha', ctx: 8192, bs: 16, by: '2' }, play: true },
      { t: 'Llama 3 70B with one 128K token sequence: 40 GB of cache for a single user.', set: { m: 'l70', ctx: 131072, bs: 1, by: '2' }, play: true },
      { t: 'An FP8 KV cache halves every number.', set: { m: 'l70', ctx: 131072, bs: 1, by: '1' }, play: true }
    ],
    steps: () => 4,
    draw(z) {
      const g = z.g, s = z.step, M = { l8: [32, 8, 128, 8], l70: [80, 8, 128, 70], l405: [126, 8, 128, 405], mha: [32, 32, 128, 8] }[z.p.m];
      const [L, H, dh, P] = M, by = +z.p.by, ctx = z.p.ctx, bs = z.p.bs;
      const per = 2 * L * H * dh * by, seq = per * ctx, tot = seq * bs, w = P * 1e9 * 2;
      const gib = x => x >= 2 ** 30 ? fmt(Math.round(x / 2 ** 30 * 10) / 10) + ' GB' : fmt(Math.round(x / 2 ** 20 * 10) / 10) + ' MB';
      const parts = [['2', 'a key and a value'], [String(L), 'layers'], [String(H), 'KV heads'], [String(dh), 'numbers per head'], [String(by), 'bytes each']];
      parts.forEach(([v, lab], i) => {
        const x = 16 + i * 118, on = s >= 1;
        D.rect(g, x, 24, 100, 46, { fill: on ? z.col.surf : z.col.bg, stroke: z.col.line, w: 0.5 });
        W(z, v, x + 50, 46, { s: 15, a: 'center', b: true, mono: true });
        W(z, lab, x + 50, 62, { s: 9.5, a: 'center', c: z.col.ink2 });
        if (i < 4) W(z, '×', x + 109, 52, { s: 13, a: 'center', b: true });
      });
      if (s >= 1) W(z, `per token: ${fmt(per)} bytes = ${gib(per)}`, 16, 96, { s: 13, b: true, mono: true, c: z.col.cv });
      if (s >= 2) W(z, `per sequence of ${fmt(ctx)} tokens: ${gib(seq)}`, 16, 124, { s: 13, b: true, mono: true });
      if (s >= 3) W(z, `batch of ${bs}: ${gib(tot)}`, 16, 152, { s: 13, b: true, mono: true, c: z.col.orange });
      if (s >= 4) {
        const mx = Math.max(tot, w, 80 * 2 ** 30);
        [['weights in BF16', w, z.col.purple], ['KV cache', tot, z.col.orange], ['one H100 (80 GB)', 80 * 2 ** 30, z.col.line]].forEach(([a, v, c], i) => {
          const y = 176 + i * 30;
          W(z, a, 16, y + 14, { s: 11 });
          D.rect(g, 150, y + 2, Math.max(2, 330 * v / mx), 18, { fill: c });
          W(z, gib(v), 156 + Math.max(2, 330 * v / mx), y + 16, { s: 11, mono: true });
        });
      }
      return [
        'During decode the model keeps the keys and values of every earlier token, so it never recomputes them. That store is the KV cache. Press Step.',
        `One token needs 2 × ${L} × ${H} × ${dh} × ${by} = ${fmt(per)} bytes.`,
        `A sequence of ${fmt(ctx)} tokens needs ${gib(seq)}. It grows by ${gib(per)} with every new token.`,
        `${bs} sequences at once need ${gib(tot)}. Batch size, not the model, often decides how much memory is left.`,
        `Weights ${gib(w)} against cache ${gib(tot)}. ${tot + w > 80 * 2 ** 30 ? 'Together they do not fit in one 80 GB H100.' : 'Together they fit in one 80 GB H100.'} Every decode step also has to read this cache, which adds to the memory traffic.`
      ][s];
    }
  });

  def('pagedkv', {
    title: 'Paged KV cache: blocks instead of one long strip', sub: 'Sequences grow one token per step and end at different times. Compare reserving the maximum length for each with handing out small blocks on demand.',
    W: 620, H: 300,
    params: [
      { k: 'lens', label: 'Final length of each sequence (tokens)', type: 'text', v: '9, 3, 14, 6' },
      { k: 'bsz', label: 'Tokens per block', v: 4, min: 1, max: 8, step: 1 },
      { k: 'max', label: 'Maximum length reserved per sequence', v: 16, min: 4, max: 24, step: 1 }
    ],
    tips: [
      { t: 'Contiguous: each sequence reserves 16 slots on arrival. Paged: blocks of 4 are handed out only when a sequence needs them.', set: { lens: '9, 3, 14, 6', bsz: 4, max: 16 }, play: true },
      { t: 'Block size 1 wastes nothing but needs a huge block table. Bigger blocks waste up to one block per sequence.', set: { lens: '9, 3, 14, 6', bsz: 8, max: 16 }, play: true }
    ],
    steps: z => Math.max(1, ...String(z.p.lens).split(/[ ,]+/).map(Number).filter(x => x > 0).slice(0, 5)),
    draw(z) {
      const g = z.g, s = z.step, bsz = z.p.bsz, mx = z.p.max;
      const L = String(z.p.lens).split(/[ ,]+/).map(Number).filter(x => x > 0).slice(0, 5).map(x => Math.min(x, mx));
      const cols = [z.col.cv, z.col.orange, z.col.green, z.col.purple, z.col.red];
      const cur = L.map(l => Math.min(l, s));
      W(z, 'contiguous: reserve the maximum', 16, 18, { s: 11, b: true });
      const cw = Math.min(16, 280 / mx);
      L.forEach((l, i) => {
        const y = 26 + i * 20;
        for (let k = 0; k < mx; k++) D.rect(g, 16 + k * cw, y, cw - 1, 16, { fill: k < cur[i] ? cols[i] : z.col.bg, stroke: z.col.line, w: 0.4 });
      });
      const resv = L.length * mx, used = cur.reduce((a, b) => a + b, 0);
      W(z, `reserved ${resv} slots, used ${used}`, 16, 26 + L.length * 20 + 14, { s: 11, mono: true });
      const xp = 330;
      W(z, `paged: blocks of ${bsz} tokens`, xp, 18, { s: 11, b: true });
      const blocks = [];
      let next = 0;
      const table = L.map(() => []);
      for (let t = 1; t <= s; t++) L.forEach((l, i) => { if (t <= l && (t - 1) % bsz === 0) { table[i].push(next); blocks.push([i, t]); next++; } });
      const per = 8, bw = Math.min(30, 270 / per);
      for (let b = 0; b < Math.max(next, 1); b++) {
        const x = xp + (b % per) * (bw + 4), y = 26 + Math.floor(b / per) * 24;
        const own = b < next ? blocks[b][0] : -1;
        D.rect(g, x, y, bw, 18, { fill: own >= 0 ? cols[own] : z.col.bg, stroke: z.col.line, w: 0.5 });
        if (own >= 0) W(z, String(b), x + bw / 2, y + 13, { s: 9.5, a: 'center', c: '#fff', mono: true });
      }
      const pagedSlots = next * bsz;
      const yb = 26 + Math.ceil(Math.max(next, 1) / per) * 24 + 12;
      W(z, `${next} blocks = ${pagedSlots} slots, used ${used}`, xp, yb, { s: 11, mono: true });
      L.forEach((l, i) => W(z, `seq ${i}: blocks [${table[i].join(', ')}]`, xp, yb + 22 + i * 16, { s: 10, mono: true, c: cols[i] }));
      const wc = resv - used, wp = pagedSlots - used;
      W(z, `wasted: contiguous ${wc} slots (${Math.round(100 * wc / resv)}%), paged ${wp} slots (${pagedSlots ? Math.round(100 * wp / pagedSlots) : 0}%)`, 16, 286, { s: 12, b: true, c: z.col.cv });
      if (!s) return 'Each sequence will grow one token per step. Press Step to generate tokens.';
      return `Step ${s}: every unfinished sequence adds one token. In the paged cache a sequence gets a new block only when its last block is full, and the block table maps its logical blocks to physical ones anywhere in memory. Waste is at most one partly filled block per sequence, against the whole unused tail of the reserved strip.`;
    }
  });
})();

/* ---------- 10.1 many GPUs: collectives, ring all-reduce, pipeline bubbles ---------- */
(() => {
  const { def, D } = CVZ, { fmt, W } = CUDAZ;
  const COLS = z => [z.col.cv, z.col.orange, z.col.green, z.col.purple, z.col.red, z.col.teal || z.col.cv, z.col.pink || z.col.orange, z.col.yellow || z.col.green];
  /* before and after of each NCCL collective, for N ranks, each holding a vector of N numbers */
  const OPS = {
    allreduce: ['AllReduce: every rank ends with the sum of all', (v, N) => v.map(() => v[0].map((_, j) => v.reduce((a, r) => a + r[j], 0)))],
    broadcast: ['Broadcast: rank 0 sends its data to all', (v, N) => v.map(() => v[0].slice())],
    reduce: ['Reduce: rank 0 ends with the sum, the others keep theirs', (v, N) => v.map((r, i) => i ? r.slice() : v[0].map((_, j) => v.reduce((a, q) => a + q[j], 0)))],
    allgather: ['AllGather: every rank ends with every rank\'s piece', (v, N) => v.map(() => v.map(r => r[0]))],
    reducescatter: ['ReduceScatter: rank i ends with the sum of piece i', (v, N) => v.map((_, i) => [v.reduce((a, r) => a + r[i], 0)])],
    alltoall: ['AlltoAll: piece j of rank i goes to rank j', (v, N) => v.map((_, i) => v.map(r => r[i]))]
  };
  def('collectives', {
    title: 'The collective operations of NCCL', sub: 'Each rank (one GPU) holds a few numbers. Pick an operation and step from before to after.',
    W: 620, H: 280,
    params: [
      { k: 'op', label: 'Operation', type: 'select', v: 'allreduce', opts: Object.entries(OPS).map(([k, x]) => [k, x[0].split(':')[0]]) },
      { k: 'n', label: 'Ranks (GPUs)', v: 4, min: 2, max: 6, step: 1 }
    ],
    tips: [
      { t: 'AllReduce is the one data parallel training uses every step: every GPU ends with the summed gradients.', set: { op: 'allreduce', n: 4 }, play: true },
      { t: 'ReduceScatter then AllGather gives the same result as AllReduce. The ring algorithm does exactly that.', set: { op: 'reducescatter', n: 4 }, play: true },
      { t: 'AlltoAll is what mixture of experts uses to send each token to the GPU that holds its expert.', set: { op: 'alltoall', n: 4 }, play: true }
    ],
    steps: () => 2,
    draw(z) {
      const g = z.g, N = z.p.n, s = z.step, [lab, f] = OPS[z.p.op], C = COLS(z);
      const before = Array.from({ length: N }, (_, i) => Array.from({ length: N }, (_, j) => (i + 1) * 10 + j));
      if (z.p.op === 'allgather') before.forEach((r, i) => r.splice(1));
      const after = f(before, N);
      const show = s >= 1 ? after : before, cw = 34, rh = Math.min(40, 220 / N);
      W(z, s >= 1 ? 'after' : 'before', 16, 20, { s: 12, b: true, c: s >= 1 ? z.col.green : z.col.ink2 });
      show.forEach((r, i) => {
        const y = 30 + i * rh;
        W(z, `rank ${i}`, 16, y + rh / 2 + 4, { s: 11, b: true, c: C[i % C.length] });
        r.forEach((x, j) => {
          D.rect(g, 80 + j * (cw + 4), y + 4, cw, rh - 8, { fill: z.col.bg, stroke: C[i % C.length], w: 1 });
          W(z, String(x), 80 + j * (cw + 4) + cw / 2, y + rh / 2 + 4, { s: 10.5, a: 'center', mono: true });
        });
      });
      W(z, lab, 330, 40, { s: 11.5, b: true });
      const bw = { allreduce: '2(N − 1) ÷ N', broadcast: '1', reduce: '1', allgather: '(N − 1) ÷ N', reducescatter: '(N − 1) ÷ N', alltoall: '(N − 1) ÷ N' }[z.p.op];
      W(z, `bus bandwidth factor: ${bw}`, 330, 64, { s: 11, mono: true });
      if (s >= 2) W(z, `for N = ${N}: ${z.p.op === 'allreduce' ? (2 * (N - 1) / N).toFixed(2) : bw === '1' ? '1' : ((N - 1) / N).toFixed(2)}`, 330, 86, { s: 11, mono: true, c: z.col.cv });
      return [
        `${N} GPUs each hold their own numbers. The value 10 × (rank + 1) + j makes it easy to see where each number goes. Press Step.`,
        `${lab}. Every rank must call the same collective with the same count, or the result is undefined.`,
        'The bus bandwidth factor (from nccl-tests) turns the measured data size ÷ time into a number you can compare with the link speed.'
      ][s];
    }
  });

  def('ringallreduce', {
    title: 'Ring all-reduce: reduce-scatter, then all-gather', sub: 'Each GPU splits its data into N chunks and passes one chunk to its right neighbour per step. After N − 1 steps each GPU owns one fully summed chunk, after N − 1 more every GPU has them all.',
    W: 620, H: 300,
    params: [
      { k: 'n', label: 'GPUs in the ring', v: 4, min: 2, max: 6, step: 1 },
      { k: 'mb', label: 'Data per GPU (MB)', v: 400, min: 1, max: 4000, step: 1 },
      { k: 'bw', label: 'Link speed each way (GB/s)', v: 450, min: 10, max: 900, step: 10 }
    ],
    tips: [
      { t: 'Four GPUs: 3 steps of reduce-scatter, 3 of all-gather. Each GPU sends 2 × 3 ÷ 4 = 1.5 times its data in total.', set: { n: 4, mb: 400, bw: 450 }, play: true },
      { t: 'Six GPUs: the factor 2(N − 1) ÷ N grows toward 2 but never passes it, so the ring scales well.', set: { n: 6, mb: 400, bw: 450 }, play: true },
      { t: 'Over PCIe Gen5 (64 GB/s each way) the same all-reduce takes about 7 times longer than over NVLink.', set: { n: 4, mb: 400, bw: 64 }, play: true }
    ],
    steps: z => 2 * (z.p.n - 1),
    draw(z) {
      const g = z.g, N = z.p.n, s = z.step, C = COLS(z);
      /* gpu i, chunk c: list of ranks whose contribution is already summed in */
      const has = Array.from({ length: N }, (_, i) => Array.from({ length: N }, () => new Set([i])));
      let sent = [];
      for (let t = 0; t < Math.min(s, N - 1); t++) {
        const snap = has.map(r => r.map(x => new Set(x)));
        sent = [];
        for (let i = 0; i < N; i++) { const c = ((i - t) % N + N) % N, to = (i + 1) % N; snap[i][c].forEach(r => has[to][c].add(r)); sent.push([i, to, c]); }
      }
      for (let t = N - 1; t < s; t++) {
        const k = t - (N - 1), snap = has.map(r => r.map(x => new Set(x)));
        sent = [];
        for (let i = 0; i < N; i++) { const c = ((i + 1 - k) % N + N) % N, to = (i + 1) % N; has[to][c] = new Set(snap[i][c]); sent.push([i, to, c]); }
      }
      const cx = 160, cy = 150, R = 105;
      const pos = i => [cx + R * Math.cos(-Math.PI / 2 + 2 * Math.PI * i / N), cy + R * Math.sin(-Math.PI / 2 + 2 * Math.PI * i / N)];
      if (s) sent.forEach(([a, b]) => { const [x1, y1] = pos(a), [x2, y2] = pos(b); D.arrow(g, x1 + (x2 - x1) * 0.25, y1 + (y2 - y1) * 0.25, x1 + (x2 - x1) * 0.75, y1 + (y2 - y1) * 0.75, z.col.orange, 2); });
      for (let i = 0; i < N; i++) {
        const [x, y] = pos(i), w = 14 * N + 4;
        D.rect(g, x - w / 2, y - 18, w, 36, { fill: z.col.bg, stroke: z.col.line });
        W(z, `GPU ${i}`, x, y - 6, { s: 9.5, a: 'center', b: true });
        for (let c = 0; c < N; c++) {
          const full = has[i][c].size === N, k = has[i][c].size;
          D.rect(g, x - w / 2 + 2 + c * 14, y, 12, 14, { fill: full ? C[c % C.length] : z.col.surf, stroke: C[c % C.length], w: 1 });
          if (!full) W(z, String(k), x - w / 2 + 8 + c * 14, y + 11, { s: 8.5, a: 'center', mono: true });
        }
      }
      const fac = 2 * (N - 1) / N, perGpu = fac * z.p.mb, t = perGpu / 1000 / z.p.bw * 1000;
      const xr = 330;
      W(z, s <= N - 1 ? `reduce-scatter step ${Math.min(s, N - 1)} of ${N - 1}` : `all-gather step ${s - (N - 1)} of ${N - 1}`, xr, 40, { s: 12, b: true, c: z.col.cv });
      W(z, 'numbers in a chunk: how many GPUs', xr, 64, { s: 10.5, c: z.col.ink2 });
      W(z, 'are summed in. Filled: all of them.', xr, 80, { s: 10.5, c: z.col.ink2 });
      W(z, `each GPU sends ${N - 1} + ${N - 1} chunks of S ÷ ${N}`, xr, 118, { s: 11, mono: true });
      W(z, `= 2(N − 1) ÷ N × S = ${fac.toFixed(2)} × ${fmt(z.p.mb)} MB`, xr, 138, { s: 11, mono: true });
      W(z, `= ${fmt(Math.round(perGpu))} MB per GPU`, xr, 158, { s: 11, mono: true, b: true });
      W(z, `time at ${fmt(z.p.bw)} GB/s: ${fmt(+t.toPrecision(3))} ms`, xr, 190, { s: 12, b: true, mono: true, c: z.col.green });
      W(z, 'every link busy in every step', xr, 214, { s: 10.5, c: z.col.ink2 });
      if (!s) return `Each of the ${N} GPUs holds its own gradients, split into ${N} chunks. Press Step.`;
      if (s <= N - 1) return `Reduce-scatter step ${s}: every GPU sends one chunk to its right neighbour, which adds it to its own copy. ${s === N - 1 ? 'Now each GPU holds one chunk that contains the sum from all GPUs.' : 'The partial sums grow by one GPU each step.'}`;
      return `All-gather step ${s - N + 1}: every GPU forwards a finished chunk, which the neighbour simply copies. ${s === 2 * (N - 1) ? `Done. Every GPU has every summed chunk after ${2 * (N - 1)} steps.` : ''}`;
    }
  });

  def('pipebubble', {
    title: 'Pipeline parallelism and its bubble', sub: 'The layers are split into p stages on p GPUs. A batch is cut into m micro batches that flow through the stages. Step through the forward passes and count the idle slots.',
    W: 620, H: 260,
    params: [
      { k: 'p', label: 'Stages (GPUs)', v: 4, min: 2, max: 8, step: 1 },
      { k: 'm', label: 'Micro batches', v: 4, min: 1, max: 16, step: 1 }
    ],
    tips: [
      { t: 'p = 4, m = 1: one batch walks through the stages alone. Three quarters of the time each GPU waits.', set: { p: 4, m: 1 }, play: true },
      { t: 'p = 4, m = 16: the bubble shrinks to 3 ÷ 19, about 16 percent.', set: { p: 4, m: 16 }, play: true }
    ],
    steps: z => z.p.m + z.p.p - 1,
    draw(z) {
      const g = z.g, { p, m } = z.p, s = z.step, T = m + p - 1, cw = Math.min(40, 470 / T), rh = Math.min(30, 170 / p), C = COLS(z);
      for (let st = 0; st < p; st++) {
        const y = 24 + st * rh;
        W(z, `GPU ${st}`, 16, y + rh / 2 + 4, { s: 11, b: true });
        for (let t = 0; t < T; t++) {
          const mb = t - st, busy = mb >= 0 && mb < m, on = t < s;
          D.rect(g, 80 + t * cw, y + 2, cw - 2, rh - 4, { fill: !on ? z.col.bg : busy ? C[mb % C.length] : z.col.surf, stroke: z.col.line, w: 0.4 });
          if (on && busy && cw > 22) W(z, String(mb), 80 + t * cw + cw / 2 - 1, y + rh / 2 + 4, { s: 10, a: 'center', c: '#fff', mono: true });
        }
      }
      const idle = p * T - p * m, frac = (p - 1) / T;
      const y = 24 + p * rh + 24;
      W(z, `time slots: m + p − 1 = ${T}, busy slots per GPU: ${m}`, 16, y, { s: 12, mono: true });
      if (s >= T) W(z, `bubble = (p − 1) ÷ (m + p − 1) = ${p - 1} ÷ ${T} = ${(100 * frac).toFixed(1)}% idle (${idle} empty slots)`, 16, y + 24, { s: 12.5, b: true, c: frac > 0.3 ? z.col.red : z.col.green });
      if (!s) return 'Stage k can only start a micro batch after stage k − 1 has finished it. Press Step.';
      return `Time slot ${s}: ${Math.min(s, p)} stage${Math.min(s, p) > 1 ? 's are' : ' is'} filling the pipe. ${s >= T ? `The last micro batch has left GPU ${p - 1}. The grey slots at the start and end are the bubble.` : 'Grey slots are GPUs with nothing to do yet.'}`;
    }
  });
})();

/* ---------- 10.2 portability: warp or wavefront masks, hipify, choosing an API ---------- */
(() => {
  const { def, D } = CVZ, { fmt, W } = CUDAZ;
  def('lanemask', {
    title: 'A ballot on 32 lanes and on 64 lanes', sub: 'Each lane votes on a condition. NVIDIA warps have 32 lanes, AMD Instinct wavefronts have 64. Step through building the mask and see what goes wrong with a 32 bit mask on 64 lanes.',
    W: 620, H: 270,
    params: [
      { k: 'w', label: 'Lanes in a warp or wavefront', type: 'select', v: '64', opts: [['32', '32 (NVIDIA warp)'], ['64', '64 (AMD CDNA wavefront)']] },
      { k: 'cond', label: 'Condition each lane tests', type: 'select', v: 'odd', opts: [['odd', 'lane is odd'], ['big', 'lane ≥ 40'], ['m5', 'lane % 5 == 0']] },
      { k: 'bits', label: 'Mask variable', type: 'select', v: '32', opts: [['32', 'unsigned int (32 bits)'], ['64', 'uint64_t (64 bits)']] }
    ],
    tips: [
      { t: '64 lanes with a 32 bit mask: lanes 32 to 63 cannot be stored, so their votes vanish. The count is wrong.', set: { w: '64', cond: 'odd', bits: '32' }, play: true },
      { t: 'lane ≥ 40 with a 32 bit mask: every true vote is lost and the mask is 0.', set: { w: '64', cond: 'big', bits: '32' }, play: true },
      { t: 'Use a 64 bit mask (and 1ull &lt;&lt; lane) and the same code works on both.', set: { w: '64', cond: 'odd', bits: '64' }, play: true }
    ],
    steps: () => 3,
    draw(z) {
      const g = z.g, n = +z.p.w, s = z.step, bits = +z.p.bits;
      const f = { odd: l => l % 2 === 1, big: l => l >= 40, m5: l => l % 5 === 0 }[z.p.cond];
      const vote = Array.from({ length: n }, (_, l) => f(l));
      const cw = Math.min(18, 580 / 32), rows = n / 32;
      for (let l = 0; l < n; l++) {
        const x = 16 + (l % 32) * cw, y = 30 + Math.floor(l / 32) * 60, lost = s >= 2 && l >= bits;
        D.rect(g, x, y, cw - 2, 22, { fill: s >= 1 ? (vote[l] ? (lost ? z.col.red : z.col.green) : z.col.bg) : z.col.bg, stroke: z.col.line, w: 0.5 });
        if (l % 8 === 0) W(z, String(l), x, y - 4, { s: 9, c: z.col.ink2 });
        if (s >= 1) W(z, vote[l] ? '1' : '0', x + (cw - 2) / 2, y + 15, { s: 9.5, a: 'center', mono: true, c: vote[l] ? '#fff' : z.col.ink2 });
      }
      const want = vote.filter(Boolean).length, got = vote.filter((v, l) => v && l < bits).length;
      const y0 = 30 + rows * 60 + 6;
      if (s >= 2) W(z, `mask = ballot(cond) stored in ${bits} bits: lanes ${bits >= n ? `0 to ${n - 1} all fit` : `${bits} to ${n - 1} do not fit`}`, 16, y0, { s: 11.5, mono: true });
      if (s >= 3) {
        W(z, `popcount(mask) = ${got}, true answer ${want}`, 16, y0 + 26, { s: 13, b: true, c: got === want ? z.col.green : z.col.red });
        W(z, `portable code: read warpSize, use a 64 bit mask type, write 1ull << lane`, 16, y0 + 52, { s: 11, mono: true, c: z.col.ink2 });
      }
      return [
        `A ${n === 32 ? 'warp' : 'wavefront'} of ${n} lanes runs in lock step. Each lane will test its condition. Press Step.`,
        `Each lane votes 1 or 0. ${want} of the ${n} lanes vote 1.`,
        bits >= n ? `A ${bits} bit mask has one bit for every lane.` : `The mask variable has only ${bits} bits, so the votes of lanes ${bits} to ${n - 1} are cut off. On AMD the HIP docs warn that shifts past bit 31 of a 32 bit mask clear the value.`,
        got === want ? 'The count is right. The same code would be right on 32 and on 64 lanes.' : `The count is wrong: ${got} instead of ${want}. Code that assumed a warp of 32 breaks quietly on a wavefront of 64.`
      ][s];
    }
  });

  const SRC = {
    vadd: [
      ['#include <cuda_runtime.h>', '#include <hip/hip_runtime.h>'],
      ['__global__ void add(const float *a, const float *b, float *c, int n) {', '__global__ void add(const float *a, const float *b, float *c, int n) {'],
      ['  int i = blockIdx.x * blockDim.x + threadIdx.x;', '  int i = blockIdx.x * blockDim.x + threadIdx.x;'],
      ['  if (i < n) c[i] = a[i] + b[i];', '  if (i < n) c[i] = a[i] + b[i];'],
      ['}', '}'],
      ['cudaMalloc(&da, bytes);', 'hipMalloc(&da, bytes);'],
      ['cudaMemcpy(da, ha, bytes, cudaMemcpyHostToDevice);', 'hipMemcpy(da, ha, bytes, hipMemcpyHostToDevice);'],
      ['add<<<blocks, 256>>>(da, db, dc, n);', 'add<<<blocks, 256>>>(da, db, dc, n);'],
      ['cudaDeviceSynchronize();', 'hipDeviceSynchronize();'],
      ['cudaFree(da);', 'hipFree(da);']
    ],
    warp: [
      ['#include <cuda_runtime.h>', '#include <hip/hip_runtime.h>'],
      ['unsigned mask = __ballot_sync(0xffffffff, x > 0);', 'unsigned long long mask = __ballot(x > 0);'],
      ['int votes = __popc(mask);', 'int votes = __popcll(mask);'],
      ['v += __shfl_down_sync(0xffffffff, v, 16);', 'v += __shfl_down(v, warpSize / 2);'],
      ['if (threadIdx.x % 32 == 0) out[w] = v;', 'if (threadIdx.x % warpSize == 0) out[w] = v;'],
      ['cudaStreamCreate(&s);', 'hipStreamCreate(&s);'],
      ['cublasSgemm(handle, ...);', 'hipblasSgemm(handle, ...);']
    ]
  };
  def('hipify', {
    title: 'From CUDA to HIP, line by line', sub: 'hipify-perl renames by pattern and hipify-clang by parsing. Step through a file and see which lines change. Warp code needs a human as well as a tool.',
    W: 620, H: 300,
    params: [{ k: 'f', label: 'File', type: 'select', v: 'vadd', opts: [['vadd', 'vector add (host and kernel)'], ['warp', 'warp code (ballot, shuffle, cuBLAS)']] }],
    tips: [
      { t: 'Vector add: the kernel stays the same, only the runtime calls get a hip prefix.', set: { f: 'vadd' }, play: true },
      { t: 'Warp code: a tool renames calls, but the 32 in masks and offsets must be changed by hand for 64 lane wavefronts.', set: { f: 'warp' }, play: true }
    ],
    steps: z => SRC[z.p.f].length,
    draw(z) {
      const g = z.g, L = SRC[z.p.f], s = z.step, rh = Math.min(26, 250 / L.length);
      W(z, 'CUDA', 16, 18, { s: 11, b: true }); W(z, 'HIP', 318, 18, { s: 11, b: true });
      let changed = 0, manual = 0;
      L.forEach(([c, h], i) => {
        const y = 26 + i * rh, on = i < s, diff = c !== h, man = /warpSize|ull|popcll/.test(h) && diff;
        if (on && diff) changed++;
        if (on && man) manual++;
        D.rect(g, 16, y, 296, rh - 3, { fill: i === s - 1 ? z.col.surf : z.col.bg, stroke: z.col.line, w: 0.4 });
        D.rect(g, 318, y, 296, rh - 3, { fill: on ? (man ? z.col.orange : diff ? z.col.green : z.col.surf) : z.col.bg, stroke: z.col.line, w: 0.4 });
        const cut = t => t.length > 46 ? t.slice(0, 45) + '…' : t;
        W(z, cut(c), 20, y + rh / 2 + 2, { s: 8.6, mono: true });
        if (on) W(z, cut(h), 322, y + rh / 2 + 2, { s: 8.6, mono: true, c: man || diff ? '#fff' : z.col.ink });
      });
      W(z, `changed by the tool: ${changed - manual}   needs a person: ${manual}`, 16, 292, { s: 11.5, b: true, c: z.col.cv });
      if (!s) return 'HIP keeps the CUDA programming model, so most lines carry over. Press Step.';
      const [c, h] = L[s - 1];
      return c === h ? 'This line is the same in HIP. Kernels, thread indices, __syncthreads and the triple angle bracket launch keep their names.' : /warpSize|ull|popcll/.test(h) ? 'This line needs thought, not only renaming. AMD Instinct GPUs run 64 lanes, so masks are 64 bit and offsets use warpSize.' : 'A simple rename: hipify replaces the cuda prefix with hip and the library name with its ROCm match.';
    }
  });

  const Q = [
    ['Which GPUs must it run on?', [['only NVIDIA', 'nv'], ['NVIDIA and AMD', 'nva'], ['any vendor, including Intel and phones', 'any'], ['Apple Macs and iPhones', 'apple']]],
    ['Who writes the kernels?', [['you, in C++', 'cpp'], ['you, in Python', 'py'], ['nobody, use libraries', 'lib']]]
  ];
  const PICK = {
    'nv,cpp': 'CUDA C++. The biggest tools, libraries and community, and the newest hardware features first.',
    'nv,py': 'Triton, CuPy or Numba, or PyTorch with custom ops (chapter 11).',
    'nv,lib': 'cuBLAS, cuDNN, CUTLASS and friends through PyTorch or your own C++ (chapter 11.3).',
    'nva,cpp': 'HIP. One source builds with hipcc for AMD and with nvcc for NVIDIA. hipify starts the port.',
    'nva,py': 'Triton or PyTorch. Both have ROCm builds, so the same Python runs on AMD Instinct GPUs.',
    'nva,lib': 'rocBLAS and hipBLAS, MIOpen and RCCL on AMD, matching cuBLAS, cuDNN and NCCL.',
    'any,cpp': 'SYCL (for example oneAPI DPC++ or AdaptiveCpp) for single source C++, or OpenCL for the widest reach.',
    'any,py': 'Vulkan compute through a framework, or a portable framework such as PyTorch with several backends.',
    'any,lib': 'A portable framework (PyTorch, ONNX Runtime) that already has kernels for each vendor.',
    'apple,cpp': 'Metal Shading Language, a C++ based language, with Metal compute pipelines.',
    'apple,py': 'MLX or PyTorch with the MPS backend, both built on Metal.',
    'apple,lib': 'Metal Performance Shaders, Apple\'s library of tuned GPU kernels.'
  };
  def('apipick', {
    title: 'Which GPU language should I pick?', sub: 'Answer two questions and step through the choice. There is no single best answer, only a best fit for where the code must run.',
    W: 620, H: 230,
    params: [
      { k: 'hw', label: Q[0][0], type: 'select', v: 'nva', opts: Q[0][1].map(([a, b]) => [b, a]) },
      { k: 'who', label: Q[1][0], type: 'select', v: 'cpp', opts: Q[1][1].map(([a, b]) => [b, a]) }
    ],
    tips: [
      { t: 'NVIDIA and AMD with C++: HIP, because one source builds for both.', set: { hw: 'nva', who: 'cpp' }, play: true },
      { t: 'Apple and Python: MLX or PyTorch on Metal.', set: { hw: 'apple', who: 'py' }, play: true },
      { t: 'Any vendor and C++: SYCL or OpenCL.', set: { hw: 'any', who: 'cpp' }, play: true }
    ],
    steps: () => 3,
    draw(z) {
      const g = z.g, s = z.step, a = Q[0][1].find(x => x[1] === z.p.hw)[0], b = Q[1][1].find(x => x[1] === z.p.who)[0];
      const box = (x, y, w, t1, t2, on, col) => { D.rect(g, x, y, w, 58, { fill: on ? col : z.col.bg, stroke: z.col.line }); W(z, t1, x + 10, y + 22, { s: 11, b: true, c: on ? '#fff' : z.col.ink2 }); W(z, t2, x + 10, y + 44, { s: 11, c: on ? '#fff' : z.col.ink2 }); };
      box(16, 20, 280, 'Where it runs', a, s >= 1, z.col.cv);
      box(320, 20, 284, 'Who writes kernels', b, s >= 2, z.col.purple);
      if (s >= 1) D.arrow(g, 296, 49, 318, 49, z.col.ink2, 1.5);
      const ans = PICK[`${z.p.hw},${z.p.who}`];
      if (s >= 3) {
        D.rect(g, 16, 100, 588, 100, { fill: z.col.surf, stroke: z.col.green, w: 2 });
        const words = ans.split(' '), lines = [];
        let cur = '';
        words.forEach(w => { if ((cur + ' ' + w).length > 78) { lines.push(cur); cur = w; } else cur = cur ? cur + ' ' + w : w; });
        lines.push(cur);
        lines.forEach((l, i) => W(z, l, 28, 128 + i * 22, { s: 12, b: i === 0 }));
      }
      return ['Two questions decide most of the choice. Press Step.', `First, where must the code run: ${a}?`, `Second, how will kernels be written: ${b}?`, ans][s];
    }
  });
})();

/* ---------- 11.3 the library stack: column major storage, CUTLASS tiles, fused library passes ---------- */
(() => {
  const { def, D } = CVZ, { cdiv, fmt, W } = CUDAZ;
  def('colmajor', {
    title: 'Row major and column major: the same numbers, two orders', sub: 'C and C++ store a matrix row by row. cuBLAS reads it column by column. Step through the memory and see why a row major matrix looks transposed to cuBLAS.',
    W: 620, H: 290,
    params: [
      { k: 'r', label: 'Rows', v: 2, min: 2, max: 5, step: 1 },
      { k: 'c', label: 'Columns', v: 3, min: 2, max: 5, step: 1 },
      { k: 'o', label: 'How the program wrote it', type: 'select', v: 'row', opts: [['row', 'row major (C, C++, NumPy default)'], ['col', 'column major (cuBLAS, Fortran)']] }
    ],
    tips: [
      { t: 'A 2 × 3 matrix written row by row. Watch cuBLAS read the same 6 numbers as a 3 × 2 matrix, the transpose.', set: { r: 2, c: 3, o: 'row' }, play: true },
      { t: 'Written column by column, cuBLAS reads it exactly as it was meant. The leading dimension is the number of rows.', set: { r: 2, c: 3, o: 'col' }, play: true },
      { t: 'A 4 × 4 matrix. Square matrices are the trap: the shape looks right, but the numbers are transposed.', set: { r: 4, c: 4, o: 'row' }, play: true }
    ],
    steps: z => z.p.r * z.p.c + 1,
    draw(z) {
      const g = z.g, { r, c } = z.p, row = z.p.o === 'row', s = z.step, n = r * c;
      const val = (i, j) => i * c + j + 1;
      const order = [];
      for (let k = 0; k < n; k++) order.push(row ? [Math.floor(k / c), k % c] : [k % r, Math.floor(k / r)]);
      const cs = 30, x0 = 20, y0 = 36;
      W(z, `the matrix A, ${r} × ${c}`, x0, 22, { s: 11, b: true });
      for (let i = 0; i < r; i++) for (let j = 0; j < c; j++) {
        const k = order.findIndex(([a, b]) => a === i && b === j), on = k < s;
        D.rect(g, x0 + j * cs, y0 + i * cs, cs - 3, cs - 3, { fill: k === s - 1 ? z.col.orange : on ? z.col.cv : z.col.bg, stroke: z.col.line });
        W(z, String(val(i, j)), x0 + j * cs + (cs - 3) / 2, y0 + i * cs + 19, { s: 11, a: 'center', b: true, c: on ? '#fff' : z.col.ink });
      }
      const mx = 210, mw = Math.min(30, 400 / n);
      W(z, 'memory, address 0 upwards', mx, 22, { s: 11, b: true });
      for (let k = 0; k < n; k++) {
        const on = k < s, [i, j] = order[k];
        D.rect(g, mx + k * mw, y0, mw - 2, 26, { fill: k === s - 1 ? z.col.orange : on ? z.col.cv : z.col.bg, stroke: z.col.line });
        if (on) W(z, String(val(i, j)), mx + k * mw + (mw - 2) / 2, y0 + 17, { s: 10, a: 'center', c: '#fff', b: true });
        if (k % 2 === 0 || n <= 12) W(z, String(k), mx + k * mw + (mw - 2) / 2, y0 + 40, { s: 8.5, a: 'center', c: z.col.ink2 });
      }
      if (s > n) {
        const mem = order.map(([i, j]) => val(i, j)), R = row ? c : r, C = row ? r : c;
        const bx = 210, by = 112;
        W(z, `cuBLAS reads it column major as ${R} × ${C} with lda = ${R}`, bx, by - 8, { s: 11, b: true, c: row ? z.col.red : z.col.green });
        const cw = Math.min(30, 150 / Math.max(R, C));
        for (let i = 0; i < R; i++) for (let j = 0; j < C; j++) {
          D.rect(g, bx + j * cw, by + i * cw, cw - 3, cw - 3, { fill: row ? z.col.red : z.col.green, stroke: z.col.line });
          W(z, String(mem[j * R + i]), bx + j * cw + (cw - 3) / 2, by + i * cw + cw / 2 + 4, { s: 10, a: 'center', c: '#fff', b: true });
        }
        W(z, row ? 'that is Aᵀ, so C = AB in row major is Cᵀ = BᵀAᵀ for cuBLAS' : 'the same matrix A, nothing to fix', 20, 270, { s: 11.5, mono: true, c: z.col.ink2 });
      }
      if (!s) return `A ${r} × ${c} matrix holds ${n} numbers. Memory is one long line, so the program must choose an order. Press Step.`;
      if (s <= n) { const [i, j] = order[s - 1]; return `Address ${s - 1} holds A[${i}][${j}] = ${val(i, j)}. ${row ? 'Row major walks along a row first.' : 'Column major walks down a column first.'}`; }
      return row ? 'cuBLAS sees the transpose. Either pass the operands swapped (compute Cᵀ = BᵀAᵀ) or tell cuBLAS to transpose with CUBLAS_OP_T.' : 'This is the order cuBLAS expects, so A goes in as it is with lda equal to the number of rows.';
    }
  });

  const TILES = { a: [128, 128, 32], b: [128, 256, 64], c: [64, 64, 32] };
  def('cutlasstile', {
    title: 'How CUTLASS cuts a matrix multiply into tiles', sub: 'A GEMM is split into block tiles, each block tile into warp tiles, and each warp tile into tensor core instructions. Step down the levels and count the pieces.',
    W: 620, H: 300,
    params: [
      { k: 'm', label: 'M (rows of C)', v: 4096, min: 256, max: 8192, step: 256 },
      { k: 'n', label: 'N (columns of C)', v: 4096, min: 256, max: 8192, step: 256 },
      { k: 'k', label: 'K (inner size)', v: 4096, min: 256, max: 8192, step: 256 },
      { k: 't', label: 'Block tile BM × BN × BK', type: 'select', v: 'a', opts: [['a', '128 × 128 × 32'], ['b', '128 × 256 × 64'], ['c', '64 × 64 × 32']] }
    ],
    tips: [
      { t: 'A 4096 cube with 128 × 128 block tiles: 1024 blocks, each running 128 steps along K.', set: { m: 4096, n: 4096, k: 4096, t: 'a' }, play: true },
      { t: 'Bigger 128 × 256 tiles reuse each loaded value more, but make fewer blocks. On a small matrix the GPU may not fill up.', set: { m: 1024, n: 1024, k: 4096, t: 'b' }, play: true },
      { t: 'Small 64 × 64 tiles make many blocks but load more bytes for each FLOP.', set: { m: 4096, n: 4096, k: 4096, t: 'c' }, play: true }
    ],
    steps: () => 4,
    draw(z) {
      const g = z.g, { m, n, k } = z.p, [bm, bn, bk] = TILES[z.p.t], s = z.step;
      const wm = Math.min(64, bm), wn = Math.min(64, bn / 2), gm = cdiv(m, bm), gn = cdiv(n, bn);
      const warps = (bm / wm) * (bn / wn), mmas = (wm / 16) * (wn / 8);
      const lvl = (x, label, on) => W(z, label, x, 20, { s: 11, b: true, c: on ? z.col.ink : z.col.ink2 });
      // level 1: the grid of block tiles
      lvl(16, `C is ${fmt(m)} × ${fmt(n)}`, true);
      const sx = 150 / Math.max(m, n), gw = m * sx, gh = n * sx;
      D.rect(g, 16, 32, gh, gw, { fill: z.col.bg, stroke: z.col.line });
      if (s >= 1) {
        const lim = 64;
        for (let i = 0; i < Math.min(gm, lim); i++) for (let j = 0; j < Math.min(gn, lim); j++)
          D.rect(g, 16 + j * gh / gn, 32 + i * gw / gm, gh / gn, gw / gm, { fill: i === 0 && j === 0 ? z.col.orange : 'transparent', stroke: z.col.cv, w: 0.5 });
      }
      // level 2: one block tile and its warp tiles
      if (s >= 2) {
        lvl(210, `block tile ${bm} × ${bn}`, true);
        const bx = 210, by = 32, sc = 150 / Math.max(bm, bn);
        for (let i = 0; i < bm / wm; i++) for (let j = 0; j < bn / wn; j++)
          D.rect(g, bx + j * wn * sc, by + i * wm * sc, wn * sc - 2, wm * sc - 2, { fill: i === 0 && j === 0 ? z.col.orange : z.col.purple, stroke: z.col.line });
      }
      // level 3: one warp tile and its MMA instructions
      if (s >= 3) {
        lvl(410, `warp tile ${wm} × ${wn}`, true);
        const bx = 410, by = 32, sc = 150 / Math.max(wm, wn);
        for (let i = 0; i < wm / 16; i++) for (let j = 0; j < wn / 8; j++)
          D.rect(g, bx + j * 8 * sc, by + i * 16 * sc, 8 * sc - 1, 16 * sc - 1, { fill: z.col.green, stroke: z.col.line, w: 0.4 });
      }
      const ai = bm * bn / (bm + bn);
      const lines = [
        `${fmt(gm * gn)} block tiles (${gm} × ${gn}), one thread block each`,
        `${warps} warp tiles per block, so ${warps} warps = ${warps * 32} threads`,
        `${mmas} tensor core steps of 16 × 8 per warp, per k slice of 16`,
        `${cdiv(k, bk)} trips along K, ${bk} at a time: ${fmt(ai)} FLOP per loaded byte in FP16`
      ];
      lines.forEach((t, i) => { if (s > i) W(z, t, 16, 210 + i * 22, { s: 11.5, b: i === s - 1 }); });
      return [
        'A GEMM computes C = A × B. CUTLASS never works on the whole of C at once. Press Step.',
        `Level 1: C is cut into ${fmt(gm * gn)} block tiles of ${bm} × ${bn}. Each thread block computes one of them.`,
        `Level 2: each block tile is shared by ${warps} warps, each owning a ${wm} × ${wn} warp tile.`,
        `Level 3: a warp tile is made of ${mmas} tensor core tiles of 16 × 8. These are the mma instructions of chapter 9.2.`,
        `Level 4: the block walks along K in ${cdiv(k, bk)} slices. Bigger tiles give more FLOP per loaded byte: ${fmt(ai)} here.`
      ][s];
    }
  });

  def('fusedpass', {
    title: 'Two library calls or one fused call', sub: 'Sum of squares of n floats. Separate calls write a temporary array and read it again. A fused call such as thrust::transform_reduce reads the input once. Step through the memory traffic.',
    W: 620, H: 260,
    params: [
      { k: 'n', label: 'Floats (millions)', v: 100, min: 1, max: 1000, step: 1 },
      { k: 'bw', label: 'Memory bandwidth (GB/s)', v: 2000, min: 100, max: 8000, step: 100 },
      { k: 'how', label: 'Way to call', type: 'select', v: 'sep', opts: [['sep', 'transform, then reduce'], ['fused', 'transform_reduce (fused)']] }
    ],
    tips: [
      { t: 'Two calls on 100 million floats: 1.2 GB of traffic.', set: { n: 100, bw: 2000, how: 'sep' }, play: true },
      { t: 'The fused call reads 400 MB and writes almost nothing, so it is about 3 times faster.', set: { n: 100, bw: 2000, how: 'fused' }, play: true },
      { t: 'A GPU with 8000 GB/s, close to a B200: still the same 3 times, because both are memory bound.', set: { n: 100, bw: 8000, how: 'sep' }, play: true }
    ],
    steps: z => z.p.how === 'sep' ? 3 : 2,
    draw(z) {
      const g = z.g, { n, bw } = z.p, sep = z.p.how === 'sep', s = z.step, B = n * 1e6 * 4;
      const parts = sep ? [['transform reads x', B], ['transform writes y = x²', B], ['reduce reads y', B]] : [['transform_reduce reads x', B]];
      const scale = 560 / (3 * B);
      let x = 20, tot = 0;
      parts.forEach(([t, b], i) => {
        const on = i < s;
        D.rect(g, x, 50, b * scale - 2, 40, { fill: on ? (i === 1 ? z.col.orange : z.col.cv) : z.col.bg, stroke: z.col.line });
        if (on) { W(z, t, x + 6, 110 + (i % 2) * 18, { s: 10.5 }); tot += b; }
        x += b * scale;
      });
      W(z, 'bytes moved through memory', 20, 36, { s: 11, b: true });
      if (s >= parts.length) {
        const ms = tot / 1e6 / bw * 1e3;
        W(z, `total ${fmt(tot / 1e6)} MB = ${fmt(tot / 1e9)} GB`, 20, 170, { s: 13, b: true });
        W(z, `time at ${fmt(bw)} GB/s ≈ ${fmt(ms.toFixed(3))} ms`, 20, 196, { s: 13, b: true, c: sep ? z.col.red : z.col.green });
        W(z, sep ? 'two kernels and a temporary array of n floats' : 'one kernel, no temporary array, one read of x', 20, 226, { s: 11.5, c: z.col.ink2 });
      }
      if (!s) return `Summing x² over ${fmt(n)} million floats is memory bound. Each float is 4 bytes. Press Step.`;
      if (s <= parts.length) return `${parts[s - 1][0]}: ${fmt(B / 1e6)} MB. ${sep ? 'Each separate call goes all the way to memory and back.' : 'The square is done in registers on the way to the sum.'}`;
      return sep ? 'Three trips of n floats each. Fusing the calls would save two thirds of the traffic.' : 'Only one trip of n floats. Libraries with fused calls beat a chain of simple calls.';
    }
  });
})();

/* ---------- 11.4 PyTorch custom ops and Triton: what a call does, Triton blocks and masks, fused softmax traffic ---------- */
(() => {
  const { def, D } = CVZ, { cdiv, fmt, W } = CUDAZ;
  const PATHS = {
    eager: [['you call mylib.vadd(x, y)', 'You call the op like any PyTorch function.'],
      ['dispatcher: real CUDA tensors', 'PyTorch looks at the inputs. They are real tensors on the GPU, so it picks the CUDA kernel you registered.'],
      ['your CUDA kernel runs', 'Your kernel is launched on the current CUDA stream and writes a real output tensor.'],
      ['result: real numbers', 'The answer comes back as a normal tensor.']],
    compile: [['torch.compile traces the model', 'torch.compile runs the model once with fake tensors that have a shape, a dtype and a device but no data.'],
      ['dispatcher: fake tensors', 'Fake tensors cannot go into a real kernel, so PyTorch calls the fake kernel from register_fake.'],
      ['fake kernel returns empty_like(x)', 'The fake kernel only says what the output looks like: its shape, dtype and device.'],
      ['graph knows the output shape', 'Now the compiler can plan the rest of the graph around your op without a graph break.']],
    backward: [['loss.backward()', 'Training needs gradients, so autograd walks back through the graph.'],
      ['autograd finds your op', 'A custom op has no gradient unless you give one with register_autograd.'],
      ['setup_context saved inputs', 'setup_context ran in the forward pass and saved what backward needs, here nothing for an add.'],
      ['backward returns grad, grad', 'For z = x + y the gradient flows unchanged to both inputs.']]
  };
  def('opdispatch', {
    title: 'What happens when PyTorch calls your custom op', sub: 'The same op takes a different path when it runs for real, when torch.compile traces it, and when autograd needs its gradient. Step along each path.',
    W: 620, H: 260,
    params: [{ k: 'm', label: 'Situation', type: 'select', v: 'eager', opts: [['eager', 'normal call on GPU tensors'], ['compile', 'traced by torch.compile'], ['backward', 'backward pass in training']] }],
    tips: [
      { t: 'A normal call: the dispatcher sends real tensors to your CUDA kernel.', set: { m: 'eager' }, play: true },
      { t: 'Under torch.compile the fake kernel answers instead. Without register_fake, tracing fails.', set: { m: 'compile' }, play: true },
      { t: 'In training, register_autograd supplies the backward.', set: { m: 'backward' }, play: true }
    ],
    steps: () => 4,
    draw(z) {
      const g = z.g, P = PATHS[z.p.m], s = z.step, col = { eager: z.col.cv, compile: z.col.purple, backward: z.col.orange }[z.p.m];
      P.forEach(([t], i) => {
        const x = 16 + i * 151, on = i < s;
        D.rect(g, x, 60, 136, 70, { fill: on ? col : z.col.bg, stroke: i === s - 1 ? z.col.ink : z.col.line, w: i === s - 1 ? 2 : 1 });
        const words = t.split(' '), lines = [];
        let cur = '';
        words.forEach(w => { if ((cur + ' ' + w).length > 17) { lines.push(cur); cur = w; } else cur = cur ? cur + ' ' + w : w; });
        lines.push(cur);
        lines.slice(0, 3).forEach((l, k) => W(z, l, x + 8, 82 + k * 17, { s: 10.5, mono: true, c: on ? '#fff' : z.col.ink2 }));
        if (i < P.length - 1) D.arrow(g, x + 137, 95, x + 150, 95, z.col.ink2, 1.5);
      });
      W(z, { eager: 'registered: the CUDA kernel', compile: 'registered: register_fake', backward: 'registered: register_autograd' }[z.p.m], 16, 40, { s: 12, b: true });
      if (s >= 4) W(z, { eager: 'custom_op + CUDA kernel', compile: 'custom_op + register_fake', backward: 'custom_op + register_autograd' }[z.p.m] + ' all checked by torch.library.opcheck', 16, 180, { s: 11.5, mono: true, c: z.col.green });
      return s ? P[s - 1][1] : 'A custom op is a name with a schema, plus one piece of code for each situation. Press Step.';
    }
  });

  def('tritonblock', {
    title: 'Triton programs, offsets and masks', sub: 'In Triton each program handles a whole block of elements. Step through the programs of a vector add and see how the mask stops the last one reading past the end.',
    W: 620, H: 270,
    params: [
      { k: 'n', label: 'n (length of the vectors)', v: 40, min: 1, max: 64, step: 1 },
      { k: 'b', label: 'BLOCK_SIZE', type: 'select', v: '16', opts: [['8', '8'], ['16', '16'], ['32', '32']] }
    ],
    tips: [
      { t: 'n = 40 with blocks of 16: three programs, and the last has 8 lanes masked off.', set: { n: 40, b: '16' }, play: true },
      { t: 'n = 64 with blocks of 32: two programs and no masked lanes.', set: { n: 64, b: '32' }, play: true },
      { t: 'n = 1: one program, 15 of its 16 lanes do nothing.', set: { n: 1, b: '16' }, play: true }
    ],
    steps: z => cdiv(z.p.n, +z.p.b),
    draw(z) {
      const g = z.g, n = z.p.n, B = +z.p.b, P = cdiv(n, B), s = z.step, cw = Math.min(18, 588 / (P * B));
      W(z, `grid = cdiv(${n}, ${B}) = ${P} program${P === 1 ? '' : 's'}`, 16, 22, { s: 12, b: true });
      for (let p = 0; p < P; p++) for (let l = 0; l < B; l++) {
        const i = p * B + l, x = 16 + i * cw, on = p < s, ok = i < n;
        D.rect(g, x, 50, cw - 1, 28, { fill: on ? (ok ? (p === s - 1 ? z.col.orange : z.col.cv) : z.col.red) : (ok ? z.col.bg : z.col.surf), stroke: z.col.line, w: 0.5 });
        if (l === 0) W(z, `pid ${p}`, x, 44, { s: 9.5, c: z.col.ink2 });
      }
      D.line(g, 16 + n * cw, 40, 16 + n * cw, 90, z.col.red, 2);
      W(z, `n = ${n}`, Math.min(16 + n * cw + 4, 560), 102, { s: 10, c: z.col.red });
      if (s) {
        const p = s - 1, lo = p * B, live = Math.min(B, n - lo);
        W(z, `pid = tl.program_id(0) = ${p}`, 16, 140, { s: 11.5, mono: true });
        W(z, `offsets = ${p} * ${B} + tl.arange(0, ${B})  covers ${lo} to ${lo + B - 1}`, 16, 162, { s: 11.5, mono: true });
        W(z, `mask = offsets < ${n}  keeps ${live} of ${B} lanes`, 16, 184, { s: 11.5, mono: true, c: live < B ? z.col.red : z.col.green });
        W(z, 'tl.load(x_ptr + offsets, mask=mask), add, tl.store(..., mask=mask)', 16, 206, { s: 11, mono: true, c: z.col.ink2 });
      }
      if (!s) return `A vector add of ${n} elements in blocks of ${B} needs ${P} programs, one per block. Press Step.`;
      const lo = (s - 1) * B, live = Math.min(B, n - lo);
      return live < B ? `Program ${s - 1} covers ${lo} to ${lo + B - 1}, but only ${live} of these exist. The mask turns the other ${B - live} lanes off, so nothing past the end is read or written.` : `Program ${s - 1} covers ${lo} to ${lo + B - 1}. All ${B} lanes are inside the vector.`;
    }
  });

  def('softmaxfuse', {
    title: 'Softmax in five PyTorch calls or one Triton kernel', sub: 'Row softmax of an M × N matrix. Each separate PyTorch call reads and writes memory. The fused kernel keeps a row on chip. Step through the traffic counted in the Triton tutorial.',
    W: 620, H: 280,
    params: [
      { k: 'M', label: 'Rows M', v: 4096, min: 256, max: 16384, step: 256 },
      { k: 'N', label: 'Columns N', v: 1024, min: 128, max: 8192, step: 128 },
      { k: 'how', label: 'Way', type: 'select', v: 'naive', opts: [['naive', 'five PyTorch calls'], ['fused', 'one fused Triton kernel']] }
    ],
    tips: [
      { t: 'The naive version reads 5MN + 2M and writes 3MN + 2M elements.', set: { M: 4096, N: 1024, how: 'naive' }, play: true },
      { t: 'The fused kernel reads MN and writes MN, about 4 times less.', set: { M: 4096, N: 1024, how: 'fused' }, play: true }
    ],
    steps: z => z.p.how === 'naive' ? 5 : 1,
    draw(z) {
      const g = z.g, { M, N } = z.p, MN = M * N, naive = z.p.how === 'naive', s = z.step;
      const ops = naive ? [['x.max(dim=1)', MN, M], ['z = x - max', MN + M, MN], ['num = exp(z)', MN, MN], ['den = num.sum(dim=1)', MN, M], ['num / den', MN + M, MN]] : [['fused softmax kernel', MN, MN]];
      const full = 8 * MN + 4 * M, sc = 560 / full;
      let x = 20, rd = 0, wr = 0;
      W(z, 'elements read (blue) and written (orange)', 20, 24, { s: 11, b: true });
      ops.forEach(([t, r, w], i) => {
        if (i >= s) return;
        D.rect(g, x, 40, r * sc, 30, { fill: z.col.cv, stroke: z.col.line, w: 0.5 });
        D.rect(g, x, 74, w * sc, 30, { fill: z.col.orange, stroke: z.col.line, w: 0.5 });
        W(z, t, 20, 130 + i * 18, { s: 10.5, mono: true, b: i === s - 1 });
        W(z, `reads ${fmt(r)}, writes ${fmt(w)}`, 260, 130 + i * 18, { s: 10.5, c: z.col.ink2 });
        x += Math.max(r, w) * sc; rd += r; wr += w;
      });
      if (s >= ops.length) {
        const tot = rd + wr;
        W(z, `total ${fmt(tot)} elements = ${(tot / MN).toFixed(2)} × MN, ${fmt(tot * 4 / 1e6)} MB in FP32`, 20, 236, { s: 12.5, b: true, c: naive ? z.col.red : z.col.green });
        W(z, naive ? 'fused would move 2 × MN, about 4 times less' : 'one read and one write of the matrix', 20, 260, { s: 11.5, c: z.col.ink2 });
      }
      if (!s) return `Softmax of each row of a ${fmt(M)} × ${fmt(N)} matrix. Press Step to count the memory traffic.`;
      const [t, r, w] = ops[s - 1];
      return `${t} reads ${fmt(r)} and writes ${fmt(w)} elements. ${naive ? 'Each call is its own kernel, so the data goes to memory and back.' : 'The row is loaded once, the max, exp, sum and divide happen in registers.'}`;
    }
  });
})();

/* ---------- animations added to chapters 5.1, 5.2, 5.5, 8.1, 8.2 and 9.2 in the gap round ---------- */
(() => {
  const { def, D } = CVZ, { fmt, W } = CUDAZ;
  /* a small fixed random generator, so the pictures are the same every time */
  const rng = seed => () => { seed = (seed * 1103515245 + 12345) % 2147483648; return seed / 2147483648; };

  /* 5.1 a warp reduction with __shfl_down_sync or __shfl_xor_sync */
  def('shfldown', {
    title: 'A warp sum with shuffles, five steps for 32 lanes', sub: 'Each step every lane reads the register of another lane and adds it. Follow one lane and its partner. Down shuffles leave the total in lane 0, butterfly (xor) shuffles leave it in every lane.',
    W: 620, H: 280,
    params: [
      { k: 'how', label: 'Shuffle', type: 'select', v: 'down', opts: [['down', '__shfl_down_sync(mask, v, off)'], ['xor', '__shfl_xor_sync(mask, v, off)']] },
      { k: 'vals', label: 'Starting values', type: 'select', v: 'one', opts: [['one', 'every lane holds 1'], ['lane', 'lane i holds i'], ['rand', 'random 0 to 9']] },
      { k: 'f', label: 'Lane to follow', v: 0, min: 0, max: 31, step: 1 }
    ],
    tips: [
      { t: 'Down shuffles with 1 in every lane: lane 0 ends with 32.', set: { how: 'down', vals: 'one', f: 0 }, play: true },
      { t: 'Follow lane 20 with down shuffles. Its partner is past the end in later steps, so its value is not the sum. Only lane 0 is used.', set: { how: 'down', vals: 'lane', f: 20 }, play: true },
      { t: 'Butterfly (xor): every lane ends with the full total, 496 for lanes 0 to 31.', set: { how: 'xor', vals: 'lane', f: 20 }, play: true }
    ],
    steps: () => 5,
    draw(z) {
      const g = z.g, s = z.step, xor = z.p.how === 'xor', fl = z.p.f;
      const r = rng(7), start = Array.from({ length: 32 }, (_, i) => z.p.vals === 'one' ? 1 : z.p.vals === 'lane' ? i : Math.floor(r() * 10));
      let v = start.slice(), part = -1;
      for (let k = 0; k < s; k++) {
        const off = 16 >> k, nv = v.slice();
        for (let i = 0; i < 32; i++) { const src = xor ? i ^ off : i + off; nv[i] = v[i] + (src < 32 ? v[src] : v[i]); }
        if (k === s - 1) part = xor ? fl ^ off : fl + off;
        v = nv;
      }
      const total = start.reduce((a, b) => a + b, 0), cw = 36;
      for (let i = 0; i < 32; i++) {
        const x = 16 + (i % 16) * cw, y = 40 + Math.floor(i / 16) * 70;
        const col = i === fl ? z.col.orange : i === part ? z.col.purple : (v[i] === total && (xor || i === 0) && s === 5) ? z.col.green : z.col.bg;
        D.rect(g, x, y, cw - 3, 30, { fill: col, stroke: z.col.line });
        W(z, String(v[i]), x + (cw - 3) / 2, y + 20, { s: 11, a: 'center', b: true, mono: true, c: col === z.col.bg ? z.col.ink : '#fff' });
        W(z, String(i), x + (cw - 3) / 2, y + 44, { s: 8.5, a: 'center', c: z.col.ink2 });
      }
      W(z, 'lanes 0 to 15', 16, 30, { s: 10, c: z.col.ink2 }); W(z, 'lanes 16 to 31', 16, 100, { s: 10, c: z.col.ink2 });
      const off = s ? 16 >> (s - 1) : 16;
      W(z, s ? `step ${s}: v += ${xor ? '__shfl_xor_sync' : '__shfl_down_sync'}(0xffffffff, v, ${off})` : 'offsets 16, 8, 4, 2, 1', 16, 200, { s: 12, mono: true, b: true });
      W(z, `true total ${total}`, 16, 226, { s: 11.5, c: z.col.ink2 });
      if (!s) return `Every lane holds one value in a register. Lane ${fl} is orange. Press Step.`;
      if (s === 5) return xor ? `All five steps are done. Every lane now holds ${v[0]}, the total, because xor pairs lanes both ways.` : `All five steps are done. Lane 0 holds ${v[0]}, the total. The other lanes hold partial sums nobody uses.`;
      const src = xor ? fl ^ off : fl + off;
      return src < 32 ? `Lane ${fl} reads lane ${src} (purple) and adds it, so it now holds ${v[fl]}. No shared memory and no barrier are needed.` : `Lane ${fl} asks for lane ${src}, which does not exist. The shuffle returns lane ${fl}'s own value, so its sum is no longer useful.`;
    }
  });

  /* 5.2 the two barriers of the tiled matmul */
  def('tilerace', {
    title: 'Why the tiled matmul needs two barriers', sub: 'A fast thread F and a slow thread S share a tile. F needs the value S writes, and S still reads the value F will overwrite. Turn the barriers off and step through the race.',
    W: 620, H: 280,
    params: [
      { k: 'b1', label: 'Barrier 1 (after loading the tile)', type: 'check', v: false },
      { k: 'b2', label: 'Barrier 2 (after using the tile)', type: 'check', v: false }
    ],
    tips: [
      { t: 'No barriers: F reads before S has written, and later overwrites what S still reads.', set: { b1: false, b2: false }, play: true },
      { t: 'Only barrier 1: the first race is gone, the second is still there.', set: { b1: true, b2: false }, play: true },
      { t: 'Both barriers: every read sees the right phase.', set: { b1: true, b2: true }, play: true }
    ],
    steps: () => 5,
    draw(z) {
      const g = z.g, s = z.step, { b1, b2 } = z.p;
      const ev = [
        ['F writes tile[F] = A, phase 0', 'S is still loading (slow memory)', z.col.cv, null],
        [b1 ? 'F waits at barrier 1' : 'F reads tile[S]: it is still old data!', 'S still loading', b1 ? z.col.yellow : z.col.red, b1 ? null : 'read before write'],
        [b1 ? 'barrier opens, F reads tile[S] = phase 0' : 'F computes with the wrong value', 'S writes tile[S], phase 0', b1 ? z.col.green : z.col.red, null],
        [b2 ? 'F waits at barrier 2' : 'F loads phase 1 into tile[F]', 'S reads tile[F] for phase 0', b2 ? z.col.yellow : z.col.red, b2 ? null : 'write after read'],
        [b2 ? 'barrier opens, F loads phase 1' : 'F moves on', b2 ? 'S finished phase 0 correctly' : 'S used the phase 1 value by mistake', b2 ? z.col.green : z.col.red, null]
      ];
      W(z, 'fast thread F', 20, 24, { s: 12, b: true }); W(z, 'slow thread S', 320, 24, { s: 12, b: true });
      ev.forEach(([a, b, col], i) => {
        if (i >= s) return;
        const y = 36 + i * 40, cur = i === s - 1;
        D.rect(g, 16, y, 286, 32, { fill: col, stroke: cur ? z.col.ink : z.col.line, w: cur ? 2 : 1 });
        W(z, a, 24, y + 20, { s: 10.5, c: '#fff' });
        D.rect(g, 316, y, 288, 32, { fill: z.col.surf, stroke: z.col.line });
        W(z, b, 324, y + 20, { s: 10.5 });
      });
      const bugs = (b1 ? 0 : 1) + (b2 ? 0 : 1);
      if (s >= 5) W(z, bugs ? `${bugs} race${bugs > 1 ? 's' : ''}: ${[!b1 && 'read before write (needs barrier 1)', !b2 && 'write after read (needs barrier 2)'].filter(Boolean).join(', ')}` : 'correct: every read sees the right phase', 16, 264, { s: 11.5, b: true, c: bugs ? z.col.red : z.col.green });
      if (!s) return 'Each phase, every thread writes one element of the shared tile, then reads a whole row of it. Press Step.';
      const e = ev[s - 1];
      return e[3] ? `Race: ${e[3]}. ${s === 2 ? 'Nothing makes F wait until S has written its element.' : 'F overwrites the tile while S still needs the old phase.'}` : `${e[0].charAt(0).toUpperCase() + e[0].slice(1)}. ${s === 5 && !bugs ? 'Both barriers make the phases line up.' : 'Meanwhile S: ' + e[1] + '.'}`;
    }
  });

  /* 5.5 stream compaction with a scan */
  const PRED = { even: ['value is even', x => x % 2 === 0], big: ['value > 5', x => x > 5], nz: ['value is not 0', x => x !== 0] };
  def('compact', {
    title: 'Stream compaction: flags, scan, scatter', sub: 'Keep only the values that pass a test. The exclusive scan of the 0 and 1 flags tells every kept value where to write, so all threads write at once.',
    W: 620, H: 290,
    params: [
      { k: 'v', label: 'Values (up to 16)', type: 'text', v: '3 8 0 6 7 2 9 0 4 1 5 8' },
      { k: 'p', label: 'Keep when', type: 'select', v: 'even', opts: Object.entries(PRED).map(([k, a]) => [k, a[0]]) }
    ],
    tips: [
      { t: 'Keep even values. The scan of the flags gives each kept value its slot.', set: { v: '3 8 0 6 7 2 9 0 4 1 5 8', p: 'even' }, play: true },
      { t: 'Remove zeros from a sparse list, the first step of building a sparse matrix.', set: { v: '0 0 5 0 3 0 0 7 1 0 0 2', p: 'nz' }, play: true },
      { t: 'Keep values above 5. The output length is the last scan value plus the last flag.', set: { v: '6 1 9 2 8 3 7 4', p: 'big' }, play: true }
    ],
    steps: () => 4,
    draw(z) {
      const g = z.g, s = z.step, f = PRED[z.p.p][1];
      const a = String(z.p.v).split(/[\s,]+/).filter(Boolean).map(Number).filter(x => Number.isFinite(x)).slice(0, 16);
      const n = a.length, flag = a.map(x => f(x) ? 1 : 0), scan = [];
      let acc = 0;
      flag.forEach(x => { scan.push(acc); acc += x; });
      const cw = Math.min(36, 520 / Math.max(n, 1)), x0 = 80;
      const row = (y, label, vals, on, col) => {
        W(z, label, 12, y + 19, { s: 10.5, b: true, c: on ? z.col.ink : z.col.ink2 });
        vals.forEach((v, i) => { D.rect(g, x0 + i * cw, y, cw - 3, 28, { fill: on ? col(i) : z.col.bg, stroke: z.col.line }); if (on) W(z, String(v), x0 + i * cw + (cw - 3) / 2, y + 19, { s: 11, a: 'center', b: true, c: '#fff' }); });
      };
      row(20, 'input', a, true, i => flag[i] && s >= 1 ? z.col.cv : z.col.ink2);
      row(64, 'flag', flag, s >= 1, i => flag[i] ? z.col.green : z.col.ink2);
      row(108, 'scan', scan, s >= 2, () => z.col.purple);
      if (s >= 3) {
        W(z, 'output', 12, 239, { s: 10.5, b: true });
        for (let i = 0; i < n; i++) if (flag[i]) {
          D.arrow(g, x0 + i * cw + cw / 2, 140, x0 + scan[i] * cw + cw / 2, 218, z.col.orange, 1.2, 5);
        }
        for (let k = 0; k < acc; k++) {
          const i = flag.findIndex((x, j) => x && scan[j] === k);
          D.rect(g, x0 + k * cw, 220, cw - 3, 28, { fill: z.col.orange, stroke: z.col.line });
          W(z, String(a[i]), x0 + k * cw + (cw - 3) / 2, 239, { s: 11, a: 'center', b: true, c: '#fff' });
        }
      }
      if (s >= 4) W(z, `kept ${acc} of ${n} = scan[last] + flag[last] = ${n ? scan[n - 1] : 0} + ${n ? flag[n - 1] : 0}`, 12, 274, { s: 11.5, b: true, c: z.col.green });
      return [
        `${n} values, one per thread. Each thread tests its own value: keep when ${PRED[z.p.p][0]}. Press Step.`,
        `Each thread writes a flag: 1 to keep, 0 to drop. ${acc} values are kept.`,
        'An exclusive scan of the flags counts the kept values before each position. That count is the output slot.',
        'Every kept value writes to out[scan[i]] at the same time. No two threads get the same slot.',
        `The output has ${acc} values, in their original order. This is how the GPU filters, partitions and builds sparse rows.`
      ][s];
    }
  });

  /* 5.5 atomic contention in a histogram */
  def('histcont', {
    title: 'Histogram atomics: how long is the queue?', sub: 'Atomics on the same bin are done one after another. Step through 1024 updates and see the longest queue, then how a private shared memory histogram per block shortens it.',
    W: 620, H: 290,
    params: [
      { k: 'bins', label: 'Bins', type: 'select', v: '16', opts: [['4', '4'], ['16', '16'], ['64', '64']] },
      { k: 'd', label: 'Data', type: 'select', v: 'uni', opts: [['uni', 'spread evenly (random)'], ['skew', 'skewed (most values in one bin, like a photo of the sky)']] },
      { k: 'blocks', label: 'Blocks sharing the 1024 updates', type: 'select', v: '4', opts: [['1', '1'], ['4', '4'], ['16', '16']] }
    ],
    tips: [
      { t: 'Even data in 16 bins: each queue is about 64 long.', set: { bins: '16', d: 'uni', blocks: '4' }, play: true },
      { t: 'Skewed data: one bin gets most updates, and its queue is the whole time.', set: { bins: '16', d: 'skew', blocks: '4' }, play: true },
      { t: 'Skewed data with 16 private histograms: each block queues only on its own copy.', set: { bins: '16', d: 'skew', blocks: '16' }, play: true }
    ],
    steps: () => 3,
    draw(z) {
      const g = z.g, s = z.step, B = +z.p.bins, nb = +z.p.blocks, r = rng(11), N = 1024;
      const data = Array.from({ length: N }, () => z.p.d === 'skew' ? (r() < 0.8 ? 0 : Math.floor(r() * B)) : Math.floor(r() * B));
      const cnt = Array(B).fill(0); data.forEach(b => cnt[b]++);
      const worst = Math.max(...cnt), wb = cnt.indexOf(worst);
      const per = Math.ceil(N / nb), priv = [];
      for (let k = 0; k < nb; k++) { const c = Array(B).fill(0); data.slice(k * per, (k + 1) * per).forEach(b => c[b]++); priv.push(Math.max(...c)); }
      const pw = Math.max(...priv);
      const bx = 20, bw = 580 / B, sc = 150 / worst;
      W(z, 'updates per bin = length of its atomic queue', 20, 22, { s: 11, b: true });
      cnt.forEach((c, i) => {
        const h = s >= 1 ? c * sc : 0;
        D.rect(g, bx + i * bw, 190 - h, bw - 2, h, { fill: s >= 2 && i === wb ? z.col.red : z.col.cv });
      });
      D.line(g, 20, 190, 600, 190, z.col.line, 1);
      if (s >= 2) W(z, `longest queue: ${worst} atomics on bin ${wb}`, 20, 214, { s: 12, b: true, c: z.col.red });
      if (s >= 3) {
        W(z, `private shared memory copies: longest queue ${pw} per block, then ${nb * B} global merges`, 20, 240, { s: 11.5, b: true, c: z.col.green });
        W(z, `depth about ${worst} serial steps against ${pw}, and shared atomics are much faster too`, 20, 264, { s: 11, c: z.col.ink2 });
      }
      return [
        `${N} threads each add 1 to one of ${B} bins with atomicAdd. Press Step.`,
        `The bars show how many updates hit each bin. Updates to different bins run in parallel.`,
        `Updates to the same bin cannot overlap. The longest queue, ${worst} on bin ${wb}, sets the time.`,
        `With ${nb} private histograms in shared memory each block only waits for its own updates: a longest queue of ${pw}.`
      ][s];
    }
  });

  /* 8.1 Peterson's lock with store buffers */
  def('storebuf', {
    title: 'Peterson on real hardware: the store buffer', sub: 'Writes first go into a per thread store buffer and reach memory later. A read can run ahead of them. Step through Peterson with and without a fence between the writes and the read.',
    W: 620, H: 300,
    params: [{ k: 'fence', label: 'Fence (__threadfence) before the wait loop', type: 'check', v: false }],
    tips: [
      { t: 'No fence: both threads read the other flag as false from memory, and both enter.', set: { fence: false }, play: true },
      { t: 'With a fence: the buffered writes reach memory first, and only one thread enters.', set: { fence: true }, play: true }
    ],
    steps: () => 6,
    draw(z) {
      const g = z.g, s = z.step, fen = z.p.fence;
      const mem = { flag0: 0, flag1: 0, turn: 0 }, sb = [[], []], said = ['', ''], inside = [false, false];
      const st = [
        () => { sb[0].push(['flag0', 1]); said[0] = 'flag0 = 1 (buffered)'; },
        () => { sb[0].push(['turn', 1]); said[0] = 'turn = 1 (buffered)'; },
        () => { sb[1].push(['flag1', 1]); said[1] = 'flag1 = 1 (buffered)'; },
        () => { sb[1].push(['turn', 0]); said[1] = 'turn = 0 (buffered)'; },
        () => { if (fen) { [0, 1].forEach(t => { sb[t].forEach(([k, v]) => { mem[k] = v; }); sb[t] = []; }); said[0] = said[1] = 'fence: buffers drain to memory'; } else { said[0] = 'reads memory: flag1 = 0'; said[1] = 'reads memory: flag0 = 0'; } },
        () => {
          inside[0] = !(mem.flag1 && mem.turn === 1); inside[1] = !(mem.flag0 && mem.turn === 0);
          said[0] = inside[0] ? 'enters the critical section' : 'waits'; said[1] = inside[1] ? 'enters the critical section' : 'waits';
        }
      ];
      for (let i = 0; i < s; i++) st[i]();
      [0, 1].forEach(t => {
        const x = t ? 330 : 20;
        W(z, `thread P${t}`, x, 24, { s: 12, b: true });
        D.rect(g, x, 34, 270, 30, { fill: inside[t] ? z.col.orange : z.col.surf, stroke: z.col.line });
        W(z, said[t] || 'idle', x + 8, 54, { s: 10.5, c: inside[t] ? '#fff' : z.col.ink });
        W(z, 'store buffer', x, 86, { s: 10, c: z.col.ink2 });
        D.rect(g, x, 92, 270, 30, { fill: z.col.bg, stroke: z.col.line });
        W(z, sb[t].map(([k, v]) => `${k}=${v}`).join('  ') || 'empty', x + 8, 112, { s: 10.5, mono: true });
      });
      W(z, 'memory everyone sees', 20, 150, { s: 10, c: z.col.ink2 });
      Object.entries(mem).forEach(([k, v], i) => {
        D.rect(g, 20 + i * 130, 156, 120, 34, { fill: z.col.cv, stroke: z.col.line });
        W(z, `${k} = ${v}`, 30 + i * 130, 178, { s: 12, b: true, mono: true, c: '#fff' });
      });
      if (s >= 6) W(z, inside[0] && inside[1] ? 'both inside: mutual exclusion is broken' : 'only one inside: correct', 20, 226, { s: 13, b: true, c: inside[0] && inside[1] ? z.col.red : z.col.green });
      if (s >= 6) W(z, 'Peterson is correct only if each thread\'s writes are seen before its read', 20, 252, { s: 11, c: z.col.ink2 });
      return [
        'P0 and P1 both want the lock. Each writes its flag and turn, then reads the other flag. Press Step.',
        'P0 sets flag0. The write sits in P0\'s store buffer, not yet in memory.',
        'P0 gives the turn to P1. Still only in its buffer.',
        'P1 sets flag1, also buffered.',
        'P1 sets turn = 0, also buffered.',
        fen ? 'The fence makes each thread wait until its buffer has reached memory. P1\'s turn = 0 arrives last.' : 'Without a fence the reads run ahead of the writes. Each thread sees the other flag as 0 in memory.',
        inside[0] && inside[1] ? 'Both threads saw the other flag as 0, so both enter. This is why volatile alone is not enough.' : `turn is ${mem.turn}, so P${mem.turn} waits and P${1 - mem.turn} enters. The lock works again.`
      ][s];
    }
  });

  /* 8.2 the atomicCAS retry loop */
  def('casloop', {
    title: 'The atomicCAS retry loop under contention', sub: 'Each thread reads the old value and tries atomicCAS(p, old, old + v). Only one thread per round sees the value it expected, the others fail and try again. Step through the rounds.',
    W: 620, H: 290,
    params: [
      { k: 'n', label: 'Threads updating the same address', v: 5, min: 2, max: 8, step: 1 },
      { k: 'v', label: 'Each adds', v: 1, min: 1, max: 9, step: 1 }
    ],
    tips: [
      { t: '5 threads: 5 rounds and 15 CAS calls in all, for 5 useful updates.', set: { n: 5, v: 1 }, play: true },
      { t: '8 threads: 36 CAS calls. The cost grows like n², which is why hot atomics hurt.', set: { n: 8, v: 1 }, play: true }
    ],
    steps: z => z.p.n,
    draw(z) {
      const g = z.g, { n, v } = z.p, s = z.step;
      let val = 0, calls = 0;
      const done = Array(n).fill(-1), tries = Array(n).fill(0);
      for (let r = 0; r < s; r++) {
        const left = [...Array(n).keys()].filter(t => done[t] < 0);
        left.forEach(t => { tries[t]++; calls++; });
        done[left[0]] = r; val += v;
      }
      W(z, `*p = ${val}`, 20, 28, { s: 15, b: true, mono: true, c: z.col.cv });
      W(z, `CAS calls so far: ${calls}`, 330, 28, { s: 12, b: true });
      for (let t = 0; t < n; t++) {
        const y = 46 + t * 27, ok = done[t] >= 0, now = ok && done[t] === s - 1;
        W(z, `thread ${t}`, 20, y + 17, { s: 11 });
        for (let k = 0; k < tries[t]; k++) {
          const win = ok && k === tries[t] - 1;
          D.rect(g, 100 + k * 58, y, 52, 21, { fill: win ? z.col.green : z.col.red, stroke: now && win ? z.col.ink : z.col.line, w: now && win ? 2 : 1 });
          W(z, win ? 'wins' : 'fails', 126 + k * 58, y + 15, { s: 9.5, a: 'center', c: '#fff' });
        }
      }
      if (s >= n) W(z, `${n} updates needed ${calls} = n(n + 1) ÷ 2 CAS calls`, 20, 278, { s: 12, b: true, c: z.col.orange });
      if (!s) return `${n} threads want to add ${v} to the same word. Each will loop until its atomicCAS succeeds. Press Step.`;
      const left = n - s + 1;
      return `Round ${s}: ${left} thread${left > 1 ? 's' : ''} try atomicCAS with the value ${val - v}. One wins and writes ${val}. ${left > 1 ? `The other ${left - 1} get back a different old value and must retry.` : 'The last thread succeeds at once.'}`;
    }
  });

  /* 9.2 one tensor core step D = A × B + C */
  def('mmastep', {
    title: 'Inside one tensor core operation: D = A × B + C', sub: 'A Volta tensor core does a 4 × 4 × 4 product per clock: 64 fused multiply adds. Step through k and watch each column of A meet a row of B as an outer product added into D.',
    W: 620, H: 290,
    params: [
      { k: 'vals', label: 'Values in A and B', type: 'select', v: 'small', opts: [['small', 'small integers'], ['one', 'all ones'], ['eye', 'A is the identity']] },
      { k: 'c', label: 'Starting C', type: 'select', v: 'zero', opts: [['zero', 'C = 0'], ['ten', 'C = 10 everywhere']] }
    ],
    tips: [
      { t: 'All ones: each step adds 1 to every entry of D, so D ends at 4.', set: { vals: 'one', c: 'zero' }, play: true },
      { t: 'A is the identity: D ends equal to B (plus C).', set: { vals: 'eye', c: 'ten' }, play: true },
      { t: 'Small integers: follow the orange column of A and row of B each step.', set: { vals: 'small', c: 'zero' }, play: true }
    ],
    steps: () => 4,
    draw(z) {
      const g = z.g, s = z.step, r = rng(5);
      const A = [], B = [];
      for (let i = 0; i < 4; i++) { A.push([]); B.push([]); for (let j = 0; j < 4; j++) {
        A[i].push(z.p.vals === 'one' ? 1 : z.p.vals === 'eye' ? +(i === j) : 1 + Math.floor(r() * 3));
        B[i].push(z.p.vals === 'one' ? 1 : 1 + Math.floor(r() * 4)); } }
      const c0 = z.p.c === 'ten' ? 10 : 0;
      const Dm = [0, 1, 2, 3].map(i => [0, 1, 2, 3].map(j => { let t = c0; for (let k = 0; k < s; k++) t += A[i][k] * B[k][j]; return t; }));
      const cs = 30;
      const mat = (x, y, M, name, hi) => {
        W(z, name, x, y - 8, { s: 11, b: true });
        for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) {
          const h = hi(i, j);
          D.rect(g, x + j * cs, y + i * cs, cs - 3, cs - 3, { fill: h ? z.col.orange : z.col.bg, stroke: z.col.line });
          W(z, String(M[i][j]), x + j * cs + (cs - 3) / 2, y + i * cs + 18, { s: 11, a: 'center', b: true, c: h ? '#fff' : z.col.ink });
        }
      };
      const k = s - 1;
      mat(20, 40, A, 'A (FP16)', (i, j) => s && j === k);
      W(z, '×', 152, 104, { s: 18, b: true });
      mat(172, 40, B, 'B (FP16)', (i, j) => s && i === k);
      W(z, '+ C →', 302, 104, { s: 14, b: true });
      mat(360, 40, Dm, 'D (FP32 accumulator)', () => false);
      W(z, `FMAs done: ${16 * s} of 64`, 20, 200, { s: 12.5, b: true, c: z.col.cv });
      if (s >= 4) W(z, 'one tensor core instruction, one clock on Volta, against 64 clocks for one CUDA core', 20, 228, { s: 11, c: z.col.ink2 });
      if (s >= 4) W(z, 'inputs FP16, sums FP32: the mixed precision of chapter 9.1', 20, 252, { s: 11, c: z.col.ink2 });
      return s ? `k = ${k}: column ${k} of A times row ${k} of B is a 4 × 4 outer product, 16 multiply adds, added into D all at once.` : `D starts as C = ${c0}. A tensor core will add four outer products. Press Step.`;
    }
  });
})();
