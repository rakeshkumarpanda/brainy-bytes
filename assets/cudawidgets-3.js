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
