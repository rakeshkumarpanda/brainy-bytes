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
