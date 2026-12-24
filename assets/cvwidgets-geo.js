/* ===== Computer Vision animations added in the Dec 2026 gap round (cvwidgets-geo). Framework: assets/cvviz.js.
   Chapters: 1.3 the lab, 2.4 edges corners lines, 2.5 binary shapes, 2.6 geometric transforms,
   3.1 homography and stitching, 3.2 camera calibration, 3.3 stereo depth, 3.4 SfM, SLAM and NeRF. ===== */
(() => {
  const { def, D, f, clamp } = CVZ;
  const T = (g, s, x, y, o) => D.text(g, s, x, y, o);
  const nums = (s, fb) => { const v = String(s).trim().split(/[\s,]+/).map(Number).filter(a => isFinite(a)); return v.length ? v : fb; };
  const grey = v => { const c = clamp(Math.round(v)); return `rgb(${c},${c},${c})`; };
  const inkOn = v => (v > 128 ? '#0b1a2e' : '#ffffff');

  /* ------------------------------------------------------------------ 1.3 the lab */
  /* a 6 x 8 picture in R, G, B: sky, a yellow sun at row 0 column 6, a red house and green grass */
  const LABIMG = (() => {
    const S = [135, 190, 235], Y = [255, 215, 60], R = [200, 70, 50], W = [240, 230, 200], G = [70, 160, 70], B = [110, 70, 40];
    return [
      [S, S, S, S, S, S, Y, S],
      [S, S, R, R, S, S, S, S],
      [S, R, R, R, R, S, S, S],
      [S, W, B, W, W, S, S, S],
      [G, W, B, W, W, G, G, G],
      [G, G, G, G, G, G, G, G]];
  })();
  def('geo-array', {
    title: 'An image is a NumPy array',
    sub: 'img.shape is (height, width, channels). You always give the row (y) first, then the column (x). OpenCV keeps the channels in the order B, G, R.',
    W: 560, H: 270,
    params: [
      { k: 'op', label: 'What to do', type: 'select', v: 'index', opts: [['index', 'Read one pixel: img[y, x]'], ['crop', 'Crop: img[y0:y1, x0:x1]'], ['chan', 'One channel: img[:, :, c]'], ['flip', 'Mirror: img[:, ::-1]']] },
      { k: 'y', label: 'Row y (or y0)', type: 'range', min: 0, max: 5, v: 2 },
      { k: 'x', label: 'Column x (or x0)', type: 'range', min: 0, max: 7, v: 5 },
      { k: 'h', label: 'Crop height', type: 'range', min: 1, max: 6, v: 3, show: p => p.op === 'crop' },
      { k: 'w', label: 'Crop width', type: 'range', min: 1, max: 8, v: 4, show: p => p.op === 'crop' },
      { k: 'c', label: 'Channel c', type: 'select', v: 0, num: true, opts: [[0, '0 (blue in OpenCV)'], [1, '1 (green)'], [2, '2 (red in OpenCV)']], show: p => p.op === 'chan' }
    ],
    tips: [
      { t: 'Read pixel y = 0, x = 6, the sun. Its three numbers come out as blue first, then green, then red.', set: { op: 'index', y: 0, x: 6 }, play: true },
      { t: 'Crop 3 rows and 4 columns from (1, 2). The result has shape (3, 4, 3), height first.', set: { op: 'crop', y: 1, x: 2, h: 3, w: 4 }, play: true },
      { t: 'Show channel 0 only. In OpenCV that is blue, so the sky is bright and the sun is dark.', set: { op: 'chan', c: 0 }, play: true }
    ],
    startAtZero: true,
    steps: () => 3,
    draw(z) {
      const { g, p, step } = z;
      const H = 6, W = 8, cell = 28, X0 = 30, Y0 = 46;
      const y0 = Math.min(p.y, H - 1), x0 = Math.min(p.x, W - 1);
      const y1 = Math.min(H, y0 + p.h), x1 = Math.min(W, x0 + p.w);
      T(g, 'img.shape = (6, 8, 3)', X0, 18, { b: true, s: 13, c: z.col.ink });
      for (let c = 0; c < W; c++) T(g, String(c), X0 + (c + 0.5) * cell, Y0 - 6, { a: 'center', s: 10, mono: true, c: z.col.ink2 });
      for (let r = 0; r < H; r++) T(g, String(r), X0 - 8, Y0 + (r + 0.5) * cell + 4, { a: 'right', s: 10, mono: true, c: z.col.ink2 });
      const inSel = (r, c) => {
        if (p.op === 'index') return (step >= 1 && r === y0 && (step === 1 || c === x0));
        if (p.op === 'crop') return step >= 1 && r >= y0 && r < y1 && (step === 1 || (c >= x0 && c < x1));
        return step >= 1;
      };
      for (let r = 0; r < H; r++) for (let c = 0; c < W; c++) {
        let v = LABIMG[r][c];
        let fill = `rgb(${v[0]},${v[1]},${v[2]})`;
        if (p.op === 'chan' && step >= 2) { const ch = [v[2], v[1], v[0]][p.c]; fill = grey(ch); }
        D.rect(g, X0 + c * cell, Y0 + r * cell, cell, cell, { fill, stroke: 'rgba(0,0,0,.2)', w: 0.8 });
        if (step >= 1 && !inSel(r, c) && p.op !== 'chan' && p.op !== 'flip') D.rect(g, X0 + c * cell, Y0 + r * cell, cell, cell, { fill: 'rgba(128,128,128,.55)' });
      }
      if (p.op === 'index' && step >= 2) D.rect(g, X0 + x0 * cell, Y0 + y0 * cell, cell, cell, { stroke: z.col.red, w: 3 });
      if (p.op === 'crop' && step >= 2) D.rect(g, X0 + x0 * cell, Y0 + y0 * cell, (x1 - x0) * cell, (y1 - y0) * cell, { stroke: z.col.red, w: 3 });
      if (p.op === 'index' && step === 1) D.rect(g, X0, Y0 + y0 * cell, W * cell, cell, { stroke: z.col.orange, w: 3 });
      if (p.op === 'flip' && step >= 2) D.arrow(g, X0 + W * cell - 8, Y0 + H * cell + 14, X0 + 8, Y0 + H * cell + 14, z.col.orange, 2);
      const RX = 300, lines = [];
      const px = LABIMG[y0][x0], bgr = [px[2], px[1], px[0]];
      let msg = '';
      if (p.op === 'index') {
        lines.push(`code: img[${y0}, ${x0}]`);
        if (step >= 1) lines.push(`step 1: go down to row y = ${y0}`);
        if (step >= 2) lines.push(`step 2: go across to column x = ${x0}`);
        if (step >= 3) { lines.push(`step 3: read 3 numbers B, G, R`); lines.push(`        = [${bgr.join(', ')}]`); lines.push(`img[${y0}, ${x0}, 2] = ${bgr[2]} (red)`); }
        msg = ['Press Step to read one pixel.', `Row first: y = ${y0} picks a whole row.`, `Then the column: x = ${x0} picks one cell in that row.`, `The pixel holds three numbers, blue, green and red, so img[${y0}, ${x0}] is [${bgr.join(', ')}].`][step];
      } else if (p.op === 'crop') {
        lines.push(`code: img[${y0}:${y1}, ${x0}:${x1}]`);
        if (step >= 1) lines.push(`step 1: keep rows ${y0} to ${y1 - 1}`);
        if (step >= 2) lines.push(`step 2: keep columns ${x0} to ${x1 - 1}`);
        if (step >= 3) { lines.push(`step 3: shape = (${y1 - y0}, ${x1 - x0}, 3)`); lines.push('the end index is not included'); }
        msg = ['Press Step to crop.', `The first slice keeps rows ${y0} up to but not including ${y1}.`, `The second slice keeps columns ${x0} up to but not including ${x1}.`, `A crop is just two slices, and its shape is (${y1 - y0}, ${x1 - x0}, 3).`][step];
      } else if (p.op === 'chan') {
        const nm = ['blue', 'green', 'red'][p.c];
        lines.push(`code: img[:, :, ${p.c}]`);
        if (step >= 1) lines.push(': means every row and column');
        if (step >= 2) lines.push(`step 2: keep only channel ${p.c} (${nm})`);
        if (step >= 3) lines.push('step 3: shape = (6, 8), one grey map');
        msg = ['Press Step to pull out one channel.', 'A colon keeps everything along that axis.', `Only channel ${p.c} is kept. In OpenCV that is ${nm}, shown here as grey.`, 'One channel is a 2D array of shape (6, 8), a grey picture of how much of that colour each pixel has.'][step];
      } else {
        lines.push('code: img[:, ::-1]');
        if (step >= 1) lines.push('step 1: keep every row');
        if (step >= 2) lines.push('step 2: walk columns backwards');
        if (step >= 3) lines.push('step 3: shape stays (6, 8, 3)');
        msg = ['Press Step to mirror the picture.', 'The first colon keeps every row as it is.', 'The step of −1 walks the columns from the last to the first.', 'The picture is mirrored left to right and the shape does not change.'][step];
      }
      if (p.op === 'flip' && step >= 2) {
        for (let r = 0; r < H; r++) for (let c = 0; c < W; c++) { const v = LABIMG[r][W - 1 - c]; D.rect(g, X0 + c * cell, Y0 + r * cell, cell, cell, { fill: `rgb(${v[0]},${v[1]},${v[2]})`, stroke: 'rgba(0,0,0,.2)', w: 0.8 }); }
      }
      lines.forEach((s, i) => T(g, s, RX, 60 + i * 24, { mono: true, s: 12, b: i === 0, c: i === 0 ? z.col.cv : z.col.ink }));
      return `<b>${msg}</b><br>NumPy indexes images as img[row, column, channel]. Row is y, going down, and column is x, going right, so the y always comes first.`;
    }
  });

  def('geo-bgr', {
    title: 'The BGR gotcha: same numbers, wrong colour',
    sub: 'cv2.imread gives the three numbers of each pixel in the order blue, green, red. Matplotlib and most other libraries expect red, green, blue.',
    W: 560, H: 250,
    params: [
      { k: 'r', label: 'True red', type: 'range', min: 0, max: 255, v: 230 },
      { k: 'gg', label: 'True green', type: 'range', min: 0, max: 255, v: 120 },
      { k: 'b', label: 'True blue', type: 'range', min: 0, max: 255, v: 30 },
      { k: 'view', label: 'How you show it', type: 'select', v: 'plt', opts: [['plt', 'plt.imshow(img) straight away'], ['fix', 'plt.imshow(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))'], ['cv', 'cv2.imshow(img)']] }
    ],
    tips: [
      { t: 'An orange (230, 120, 30) shown straight with Matplotlib turns blue. Red and blue have swapped places.', set: { r: 230, gg: 120, b: 30, view: 'plt' }, play: true },
      { t: 'Now convert first with cv2.cvtColor. The colour is right again.', set: { view: 'fix' }, play: true },
      { t: 'A pure green (0, 200, 0) looks right either way, because green sits in the middle of both orders.', set: { r: 0, gg: 200, b: 0, view: 'plt' }, play: true }
    ],
    startAtZero: true,
    steps: () => 3,
    draw(z) {
      const { g, p, step } = z;
      const tr = [p.r, p.gg, p.b];
      const arr = [p.b, p.gg, p.r];
      const shown = p.view === 'plt' ? [arr[0], arr[1], arr[2]] : tr;
      const bx = [16, 152, 288, 424], w = 120, Y = 40, h = 110;
      const heads = ['1. colour in the file', '2. array from imread', '3. viewer reads it as', '4. what you see'];
      heads.forEach((s, i) => T(g, s, bx[i] + w / 2, 26, { a: 'center', s: 11.5, b: true, c: i < step + 1 || (i === 0) ? z.col.ink : z.col.ink2 }));
      const sw = (i, c) => D.rect(g, bx[i], Y, w, h, { fill: `rgb(${c[0]},${c[1]},${c[2]})`, stroke: z.col.line });
      sw(0, tr);
      T(g, `R ${tr[0]}  G ${tr[1]}  B ${tr[2]}`, bx[0] + w / 2, Y + h + 20, { a: 'center', s: 11, mono: true, c: z.col.ink });
      if (step >= 1) {
        D.rect(g, bx[1], Y, w, h, { fill: z.col.bg, stroke: z.col.line });
        ['B', 'G', 'R'].forEach((n, i) => T(g, `[${i}] ${n} = ${arr[i]}`, bx[1] + 12, Y + 32 + i * 28, { s: 12, mono: true, b: true, c: [z.col.cv, z.col.green, z.col.red][i] }));
        D.arrow(g, bx[0] + w + 2, Y + h / 2, bx[1] - 2, Y + h / 2, z.col.ink2, 1.5);
      }
      if (step >= 2) {
        D.rect(g, bx[2], Y, w, h, { fill: z.col.bg, stroke: z.col.line });
        const order = p.view === 'plt' ? ['R', 'G', 'B'] : p.view === 'fix' ? ['R', 'G', 'B'] : ['B', 'G', 'R'];
        const vals = p.view === 'fix' ? tr : arr;
        order.forEach((n, i) => T(g, `[${i}] as ${n} = ${vals[i]}`, bx[2] + 8, Y + 32 + i * 28, { s: 11.5, mono: true, b: true, c: z.col.ink }));
        D.arrow(g, bx[1] + w + 2, Y + h / 2, bx[2] - 2, Y + h / 2, z.col.ink2, 1.5);
        if (p.view === 'fix') T(g, 'after BGR2RGB', bx[2] + w / 2, Y + h + 20, { a: 'center', s: 11, c: z.col.green, b: true });
      }
      if (step >= 3) {
        sw(3, shown);
        D.arrow(g, bx[2] + w + 2, Y + h / 2, bx[3] - 2, Y + h / 2, z.col.ink2, 1.5);
        const ok = shown[0] === tr[0] && shown[2] === tr[2];
        T(g, ok ? 'correct colour' : 'red and blue swapped', bx[3] + w / 2, Y + h + 20, { a: 'center', s: 11.5, b: true, c: ok ? z.col.green : z.col.red });
      }
      const gyR = 0.299 * tr[0] + 0.587 * tr[1] + 0.114 * tr[2], gyW = 0.299 * arr[0] + 0.587 * arr[1] + 0.114 * arr[2];
      T(g, `grey with COLOR_BGR2GRAY = ${Math.round(gyR)}    grey with the wrong order = ${Math.round(gyW)}`, 16, 218, { s: 11.5, mono: true, c: z.col.ink2 });
      const msg = ['Press Step to follow one pixel from the file to your screen.', 'imread stores the pixel as [blue, green, red], so index 0 is blue.', p.view === 'cv' ? 'cv2.imshow expects BGR, so it reads the numbers in the order they were stored.' : p.view === 'fix' ? 'cvtColor swapped index 0 and index 2 before the viewer read them.' : 'Matplotlib expects RGB, so it reads index 0 as red. That number was really blue.', p.view === 'plt' ? 'The picture shows with red and blue swapped. Convert with cv2.cvtColor(img, cv2.COLOR_BGR2RGB) first.' : 'The colour is right, because the viewer and the array agree on the order.'][step];
      return `<b>${msg}</b><br>Rule: OpenCV functions want BGR. Everything else (Matplotlib, PIL, PyTorch models) wants RGB. Convert once, at the border between them.`;
    }
  });

  def('geo-uint8', {
    title: 'uint8 overflow: why 250 + 10 can give 4',
    sub: 'A uint8 pixel holds only 0 to 255. Plain NumPy arithmetic wraps round like a car odometer. cv2.add stops at the edge instead (saturates).',
    W: 560, H: 250,
    params: [
      { k: 'row', label: 'Pixel values (8 numbers, 0 to 255)', type: 'text', v: '0 40 80 120 160 200 230 250' },
      { k: 'add', label: 'Add this amount', type: 'range', min: -255, max: 255, v: 60 },
      { k: 'mode', label: 'How you add', type: 'select', v: 'np', opts: [['np', 'img + n in plain NumPy (wraps)'], ['cv', 'cv2.add (saturates)'], ['fl', 'float32, then np.clip and astype(uint8)']] }
    ],
    tips: [
      { t: 'Add 60 with plain NumPy. 200 + 60 = 260 is stored as 260 − 256 = 4, so a bright pixel turns almost black.', set: { add: 60, mode: 'np' }, play: true },
      { t: 'Same values with cv2.add. Anything above 255 stops at 255, which is what a brightness slider should do.', set: { add: 60, mode: 'cv' }, play: true },
      { t: 'Subtract 100 with NumPy. 40 − 100 = −60 wraps to 196, so dark pixels turn bright.', set: { add: -100, mode: 'np' }, play: true }
    ],
    startAtZero: true,
    steps: () => 8,
    draw(z) {
      const { g, p, step } = z;
      let v = nums(p.row, [0, 40, 80, 120, 160, 200, 230, 250]).map(a => clamp(Math.round(a))).slice(0, 8);
      while (v.length < 8) v.push(0);
      const res = v.map(a => { const s = a + p.add; return p.mode === 'np' ? ((s % 256) + 256) % 256 : clamp(s); });
      const X0 = 70, cw = 58, Y1 = 30, Y2 = 120, ch = 46;
      T(g, 'before', 8, Y1 + ch / 2 + 4, { s: 12, b: true, c: z.col.ink });
      T(g, 'after', 8, Y2 + ch / 2 + 4, { s: 12, b: true, c: z.col.ink });
      v.forEach((a, i) => {
        D.rect(g, X0 + i * cw, Y1, cw - 4, ch, { fill: grey(a), stroke: z.col.line });
        T(g, String(a), X0 + i * cw + (cw - 4) / 2, Y1 + ch / 2 + 4, { a: 'center', s: 12, mono: true, c: inkOn(a) });
        if (i < step) {
          const r = res[i], wrapped = p.mode === 'np' && (a + p.add > 255 || a + p.add < 0);
          D.rect(g, X0 + i * cw, Y2, cw - 4, ch, { fill: grey(r), stroke: wrapped ? z.col.red : z.col.line, w: wrapped ? 3 : 1 });
          T(g, String(r), X0 + i * cw + (cw - 4) / 2, Y2 + ch / 2 + 4, { a: 'center', s: 12, mono: true, c: inkOn(r) });
          D.arrow(g, X0 + i * cw + (cw - 4) / 2, Y1 + ch + 4, X0 + i * cw + (cw - 4) / 2, Y2 - 4, wrapped ? z.col.red : z.col.ink2, 1.5);
        } else D.rect(g, X0 + i * cw, Y2, cw - 4, ch, { fill: z.col.bg, stroke: z.col.line, dash: [3, 3] });
      });
      let line = '';
      if (step > 0) {
        const i = step - 1, a = v[i], s = a + p.add;
        D.rect(g, X0 + i * cw - 3, Y1 - 3, cw + 2, Y2 + ch - Y1 + 6, { stroke: z.col.orange, w: 2 });
        if (p.mode === 'np') line = s > 255 ? `${a} + ${p.add} = ${s}, too big: ${s} − 256 = ${res[i]}` : s < 0 ? `${a} + ${p.add} = ${s}, below 0: ${s} + 256 = ${res[i]}` : `${a} + ${p.add} = ${s}, fits, stored as ${s}`;
        else line = s > 255 ? `${a} + ${p.add} = ${s}, stopped at 255` : s < 0 ? `${a} + ${p.add} = ${s}, stopped at 0` : `${a} + ${p.add} = ${s}, fits, stored as ${s}`;
        T(g, `pixel ${i}: ${line}`, 12, 200, { s: 12.5, mono: true, b: true, c: z.col.ink });
      }
      const nWrap = v.slice(0, step).filter(a => p.mode === 'np' && (a + p.add > 255 || a + p.add < 0)).length;
      T(g, p.mode === 'np' ? `wrapped so far: ${nWrap}` : 'no wrap: values are clipped to 0 to 255', 12, 228, { s: 11.5, c: nWrap ? z.col.red : z.col.ink2 });
      const msg = step === 0 ? 'Press Step to add the amount to one pixel at a time.' : p.mode === 'np' ? (line.includes('fits') ? 'This pixel fits inside 0 to 255, so nothing goes wrong.' : 'This pixel wrapped round, because uint8 keeps only the remainder after dividing by 256.') : (line.includes('fits') ? 'This pixel fits, so the sum is stored as it is.' : 'This pixel was clipped to the nearest end of the range, which looks natural.');
      return `<b>${msg}</b><br>NumPy uint8 sums keep (a + b) mod 256. cv2.add and np.clip on a wider type keep the value inside 0 to 255 instead.`;
    }
  });
  /* ------------------------------------------------------------------ 2.4 edges, corners and lines */
  const PATS24 = {
    square: (r, c) => (r >= 3 && r <= 7 && c >= 3 && c <= 7 ? 200 : 50),
    fade: (r, c) => (r >= 2 && r <= 7 && c >= 2 && c <= 7 ? 230 - 16 * c : 60),
    step: (r, c) => (c >= 5 ? 190 : 60),
    disc: (r, c) => (Math.hypot(r - 4.5, c - 4.5) < 3.2 ? 210 : 40),
    corner: (r, c) => (r >= 4 && c >= 4 ? 200 : 50),
    flat: () => 120,
    cross: (r, c) => ((r === 4 || c === 4) ? 210 : 50)
  };
  const mkImg = (pat, n, noise, seed) => { const R = CVZ.rng(seed); const out = []; for (let r = 0; r < n; r++) { const row = []; for (let c = 0; c < n; c++) row.push(clamp(Math.round(PATS24[pat](r * 10 / n, c * 10 / n) + CVZ.gauss(R) * noise))); out.push(row); } return out; };

  function cannyAll(p) {
    const N = 10;
    const img = mkImg(p.pat, N, p.noise, p.seed);
    const sm = p.blur ? CVZ.convolve(img, CVZ.gaussKernel(5, 1), 'replicate', true) : img.map(r => r.slice());
    const S = CVZ.sobel(sm);
    const mag = S.mag, ang = S.ang;
    const nms = mag.map((row, y) => row.map((m, x) => {
      let a = ang[y][x] * 180 / Math.PI; if (a < 0) a += 180;
      const d = a < 22.5 || a >= 157.5 ? [0, 1] : a < 67.5 ? [1, 1] : a < 112.5 ? [1, 0] : [1, -1];
      const get = (yy, xx) => (yy >= 0 && yy < N && xx >= 0 && xx < N ? mag[yy][xx] : 0);
      return m >= get(y + d[0], x + d[1]) && m >= get(y - d[0], x - d[1]) ? m : 0;
    }));
    const cls = nms.map(row => row.map(m => (m >= p.high ? 2 : m >= p.low ? 1 : 0)));
    const layers = [];
    let edge = cls.map(row => row.map(v => v === 2));
    layers.push(edge.map(r => r.slice()));
    for (let it = 0; it < 30; it++) {
      const nxt = edge.map(r => r.slice()); let grew = false;
      for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
        if (edge[y][x] || cls[y][x] !== 1) continue;
        for (let dy = -1; dy <= 1 && !nxt[y][x]; dy++) for (let dx = -1; dx <= 1; dx++) { const yy = y + dy, xx = x + dx; if (yy >= 0 && yy < N && xx >= 0 && xx < N && edge[yy][xx]) { nxt[y][x] = true; grew = true; break; } }
      }
      if (!grew) break;
      edge = nxt; layers.push(edge.map(r => r.slice()));
    }
    return { N, img, sm, mag, ang, nms, cls, layers };
  }
  def('geo-canny', {
    title: 'Canny edge detector, one stage at a time',
    sub: 'Blur, measure the gradient, thin the edges to one pixel, sort them with two thresholds, then let weak edge pixels join only if they touch a strong one.',
    W: 560, H: 300,
    params: [
      { k: 'pat', label: 'Picture', type: 'select', v: 'fade', opts: [['fade', 'Square that fades to the right'], ['square', 'Bright square'], ['disc', 'Bright disc'], ['step', 'Vertical step'], ['corner', 'Corner']] },
      { k: 'noise', label: 'Noise', type: 'range', min: 0, max: 40, v: 12 },
      { k: 'seed', label: 'Noise seed', type: 'range', min: 1, max: 20, v: 3 },
      { k: 'blur', label: 'Gaussian blur first (5 × 5, σ = 1)', type: 'check', v: true },
      { k: 'low', label: 'Low threshold', type: 'range', min: 10, max: 600, step: 10, v: 120 },
      { k: 'high', label: 'High threshold', type: 'range', min: 20, max: 900, step: 10, v: 300 }
    ],
    tips: [
      { t: 'Play the whole pipeline on the fading square. The right side is fainter, so its pixels are weak and join the outline only through strong neighbours.', set: { pat: 'fade', noise: 12, blur: true, low: 120, high: 300 }, play: true },
      { t: 'Turn the blur off with noise 30. Noise makes many small gradient spikes, and some survive as fake edges.', set: { blur: false, noise: 30 }, play: true },
      { t: 'Set the low threshold equal to the high one. There is no weak class any more, so the outline breaks into pieces.', set: { pat: 'fade', blur: true, noise: 12, low: 300, high: 300 }, play: true }
    ],
    startAtZero: true,
    steps(z) { return 4 + cannyAll(z.p).layers.length; },
    speed: () => 900,
    draw(z) {
      const { g, p, step } = z;
      const C = cannyAll(p), N = C.N, cell = 25, X0 = 12, Y0 = 34;
      const hyst = step - 5;
      const stageName = ['input picture', '1. Gaussian blur', '2. gradient magnitude', '3. non maximum suppression', '4. double threshold', '5. hysteresis'][Math.min(step, 5)];
      T(g, stageName, X0, 20, { b: true, s: 13, c: z.col.ink });
      const maxM = Math.max(1, ...C.mag.flat());
      for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
        let fill, txt = '', v;
        if (step === 0) { v = C.img[y][x]; fill = grey(v); txt = String(v); }
        else if (step === 1) { v = C.sm[y][x]; fill = grey(v); txt = String(Math.round(v)); }
        else if (step === 2 || step === 3) { const m = step === 2 ? C.mag[y][x] : C.nms[y][x]; v = 255 * m / maxM; fill = grey(v); txt = m ? String(Math.round(m)) : ''; }
        else if (step === 4) { const k = C.cls[y][x]; fill = k === 2 ? z.col.red : k === 1 ? z.col.orange : z.col.bg; v = k ? 0 : 255; }
        else { const lay = C.layers[Math.min(hyst, C.layers.length - 1)]; const k = C.cls[y][x]; fill = lay[y][x] ? z.col.red : k === 1 ? 'rgba(240,150,40,.35)' : z.col.bg; v = lay[y][x] ? 0 : 255; }
        D.rect(g, X0 + x * cell, Y0 + y * cell, cell, cell, { fill, stroke: 'rgba(128,128,128,.35)', w: 0.6 });
        if (txt) T(g, txt, X0 + (x + 0.5) * cell, Y0 + (y + 0.5) * cell + 3.5, { a: 'center', s: txt.length > 2 ? 8 : 9, mono: true, c: inkOn(v) });
      }
      const RX = 290;
      const st = ['1. blur: remove noise', '2. Sobel: size of change', '3. NMS: keep the ridge', '4. two thresholds', '5. hysteresis: grow'];
      st.forEach((s2, i) => T(g, s2, RX, 50 + i * 24, { s: 12.5, b: step === i + 1 || (i === 4 && step >= 5), c: step >= i + 1 ? z.col.ink : z.col.ink2 }));
      const strong = C.cls.flat().filter(v => v === 2).length, weak = C.cls.flat().filter(v => v === 1).length;
      const fin = C.layers[C.layers.length - 1].flat().filter(Boolean).length;
      T(g, `low ${p.low}, high ${p.high}`, RX, 190, { s: 12, mono: true, c: z.col.ink });
      if (step >= 4) { D.rect(g, RX, 204, 12, 12, { fill: z.col.red }); T(g, `strong (≥ high): ${strong}`, RX + 18, 214, { s: 12, mono: true, c: z.col.ink }); D.rect(g, RX, 224, 12, 12, { fill: z.col.orange }); T(g, `weak (low to high): ${weak}`, RX + 18, 234, { s: 12, mono: true, c: z.col.ink }); }
      if (step >= 5) T(g, `edge pixels now: ${C.layers[Math.min(hyst, C.layers.length - 1)].flat().filter(Boolean).length} of final ${fin}`, RX, 262, { s: 12, mono: true, b: true, c: z.col.red });
      const msg = [
        'Press Step to run Canny on this small picture.',
        p.blur ? 'The blur averages each pixel with its neighbours, so single noisy pixels stop looking like edges.' : 'The blur is switched off, so noise goes straight into the gradient.',
        'Sobel measures how fast brightness changes at each pixel. Edges are wide ridges a few pixels thick.',
        'Each pixel compares itself with its two neighbours across the edge and survives only if it is the largest.',
        'Pixels above the high threshold are strong edges, those between low and high are weak and must wait.',
        hyst === 0 ? 'Hysteresis starts from the strong pixels only.' : hyst < C.layers.length - 1 ? `Round ${hyst}: weak pixels touching an edge pixel join the edge.` : 'No more weak pixels touch the edge, so the rest are thrown away. This is the final edge map.'][Math.min(step, 5)];
      return `<b>${msg}</b><br>cv2.Canny(img, low, high) runs the same four stages. Canny suggested a high threshold two to three times the low one.`;
    }
  });

  function harrisAll(p) {
    const N = 9, img = mkImg(p.pat, N, p.noise, 5);
    const S = CVZ.sobel(img), r = p.win >> 1;
    const M = (y, x) => { let a = 0, b = 0, c = 0; for (let i = -r; i <= r; i++) for (let j = -r; j <= r; j++) { const yy = clamp(y + i, 0, N - 1), xx = clamp(x + j, 0, N - 1); const gx = S.gx[yy][xx] / 204, gy = S.gy[yy][xx] / 204; a += gx * gx; b += gx * gy; c += gy * gy; } return [a, b, c]; };
    const R = [], Ms = [];
    for (let y = 0; y < N; y++) { const row = [], mr = []; for (let x = 0; x < N; x++) { const [a, b, c] = M(y, x); mr.push([a, b, c]); row.push(a * c - b * b - p.k * (a + c) * (a + c)); } R.push(row); Ms.push(mr); }
    return { N, img, S, R, Ms };
  }
  def('geo-harris', {
    title: 'Harris corners: slide a window and see what changes',
    sub: 'Pick a pixel. The window around it collects the gradients into a 2 × 2 matrix M. Two big eigenvalues mean a corner, one means an edge, none means a flat area.',
    W: 560, H: 300,
    params: [
      { k: 'pat', label: 'Picture', type: 'select', v: 'corner', opts: [['corner', 'Corner'], ['square', 'Square'], ['step', 'Straight edge'], ['flat', 'Flat'], ['cross', 'Cross']] },
      { k: 'y', label: 'Pixel row y', type: 'range', min: 0, max: 8, v: 4 },
      { k: 'x', label: 'Pixel column x', type: 'range', min: 0, max: 8, v: 4 },
      { k: 'k', label: 'Harris k', type: 'range', min: 0.02, max: 0.2, step: 0.01, v: 0.05 },
      { k: 'win', label: 'Window size', type: 'select', v: 3, num: true, opts: [[3, '3 × 3'], [5, '5 × 5']] },
      { k: 'noise', label: 'Noise', type: 'range', min: 0, max: 30, v: 0 }
    ],
    tips: [
      { t: 'On the corner picture, sit on pixel (4, 4). Both eigenvalues are large, so R is large and positive.', set: { pat: 'corner', y: 4, x: 4 }, play: true },
      { t: 'Move along the straight edge to (4, 2). One eigenvalue is large and the other is near 0, so R turns negative.', set: { pat: 'step', y: 4, x: 4 }, play: true },
      { t: 'Raise k to 0.2. More pixels count as edges and fewer as corners, because the trace term weighs more.', set: { pat: 'square', k: 0.2, y: 3, x: 3 }, play: true }
    ],
    startAtZero: true,
    steps: () => 4,
    click(z, x, y) { const cx = Math.floor((x - 12) / 24), cy = Math.floor((y - 34) / 24); if (cx >= 0 && cx < 9 && cy >= 0 && cy < 9) z.set({ x: cx, y: cy }); },
    draw(z) {
      const { g, p, step } = z;
      const H = harrisAll(p), N = H.N, cell = 24, X0 = 12, Y0 = 34;
      const maxR = Math.max(1e-9, ...H.R.flat().map(Math.abs));
      T(g, step >= 3 ? 'R map: red corner, blue edge' : 'picture (click a pixel)', X0, 20, { b: true, s: 12.5, c: z.col.ink });
      for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
        let fill = grey(H.img[y][x]);
        if (step >= 3) { const v = H.R[y][x] / maxR; fill = v > 0.02 ? `rgba(220,50,50,${0.25 + 0.75 * v})` : v < -0.02 ? `rgba(40,110,220,${0.25 + 0.75 * -v})` : z.col.bg; }
        D.rect(g, X0 + x * cell, Y0 + y * cell, cell, cell, { fill, stroke: 'rgba(128,128,128,.35)', w: 0.6 });
      }
      const r = p.win >> 1;
      if (step >= 1) D.rect(g, X0 + (p.x - r) * cell, Y0 + (p.y - r) * cell, p.win * cell, p.win * cell, { stroke: z.col.orange, w: 2.5 });
      D.rect(g, X0 + p.x * cell, Y0 + p.y * cell, cell, cell, { stroke: z.col.red, w: 2.5 });
      if (step >= 1 && step < 3) {
        for (let i = -r; i <= r; i++) for (let j = -r; j <= r; j++) {
          const yy = clamp(p.y + i, 0, N - 1), xx = clamp(p.x + j, 0, N - 1), cx = X0 + (p.x + j + 0.5) * cell, cy = Y0 + (p.y + i + 0.5) * cell;
          const gx = H.S.gx[yy][xx], gy = H.S.gy[yy][xx], L = Math.hypot(gx, gy);
          if (L > 8 && p.x + j >= 0 && p.x + j < N && p.y + i >= 0 && p.y + i < N) D.arrow(g, cx, cy, cx + gx / L * 10, cy + gy / L * 10, z.col.cv, 1.6, 5);
        }
      }
      const [a, b, c] = H.Ms[p.y][p.x];
      const det = a * c - b * b, tr = a + c, Rv = det - p.k * tr * tr;
      const disc = Math.sqrt(Math.max(0, (a - c) * (a - c) / 4 + b * b)), l1 = tr / 2 + disc, l2 = tr / 2 - disc;
      const RX = 250;
      if (step >= 2) {
        T(g, 'M = Σ window of', RX, 50, { s: 12, c: z.col.ink2 });
        T(g, `[ Ix²  IxIy ]   [ ${a.toFixed(1).padStart(6)} ${b.toFixed(1).padStart(6)} ]`, RX, 72, { s: 11.5, mono: true, c: z.col.ink });
        T(g, `[ IxIy  Iy² ] = [ ${b.toFixed(1).padStart(6)} ${c.toFixed(1).padStart(6)} ]`, RX, 90, { s: 11.5, mono: true, c: z.col.ink });
        T(g, `det = ${det.toFixed(1)}   trace = ${tr.toFixed(1)}`, RX, 116, { s: 12, mono: true, c: z.col.ink });
        T(g, `λ1 = ${l1.toFixed(1)}   λ2 = ${l2.toFixed(1)}`, RX, 136, { s: 12, mono: true, c: z.col.ink });
        T(g, `R = det − k·trace² = ${Rv.toFixed(1)}`, RX, 158, { s: 12, mono: true, b: true, c: Rv > 0 ? z.col.red : z.col.cv });
      }
      if (step >= 4) {
        const corners = [];
        for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const v = H.R[y][x]; if (v > 0.1 * maxR && [-1, 0, 1].every(i => [-1, 0, 1].every(j => { const yy = y + i, xx = x + j; return yy < 0 || yy >= N || xx < 0 || xx >= N || H.R[yy][xx] <= v; }))) corners.push([y, x]); }
        corners.forEach(([y, x]) => D.circle(g, X0 + (x + 0.5) * cell, Y0 + (y + 0.5) * cell, 7, { stroke: z.col.green, w: 3 }));
        T(g, `corners kept: ${corners.length}`, RX, 190, { s: 12, mono: true, b: true, c: z.col.green });
      }
      if (step >= 2) T(g, `this pixel looks like: ${Rv > 0.01 * maxR ? 'a corner' : Rv < -0.01 * maxR ? 'an edge' : 'a flat area'}`, RX, 214, { s: 12.5, b: true, c: z.col.ink });
      const msg = ['Press Step to test the red pixel.', 'The orange window holds the gradient arrows near the pixel. Each arrow points from dark to bright.', 'Squaring and adding the arrows in the window gives M. Its eigenvalues say how much the window changes when it moves each way.', 'R is worked out at every pixel. Red is a corner, where moving any way changes the window, and blue is an edge.', 'Only pixels whose R is above 10% of the largest R and is the biggest in its 3 × 3 neighbourhood are kept as corners.'][step];
      return `<b>${msg}</b><br>Harris: R = det(M) − k (trace M)², with k about 0.04 to 0.06. Shi and Tomasi keep min(λ1, λ2) instead.`;
    }
  });

  def('geo-hough', {
    title: 'Hough transform: every edge point votes for every line through it',
    sub: 'A line is written ρ = x cos θ + y sin θ. One point gives a wave of possible (θ, ρ) pairs on the right. Points on the same line make their waves cross in one bright cell.',
    W: 560, H: 280,
    params: [
      { k: 'th', label: 'True line angle θ (degrees)', type: 'range', min: 0, max: 175, step: 5, v: 60 },
      { k: 'rho', label: 'True line distance ρ', type: 'range', min: 10, max: 110, v: 70 },
      { k: 'n', label: 'Points on the line', type: 'range', min: 3, max: 12, v: 6 },
      { k: 'out', label: 'Noise points', type: 'range', min: 0, max: 8, v: 3 },
      { k: 'seed', label: 'Random seed', type: 'range', min: 1, max: 30, v: 4 }
    ],
    tips: [
      { t: 'Play it. Each point draws a wave. The waves of the line points all cross in one cell, which wins the vote.', set: { th: 60, rho: 70, n: 6, out: 3 }, play: true },
      { t: 'Use many noise points and only 3 line points. The peak gets weak, which is why Hough needs a vote threshold.', set: { n: 3, out: 8 }, play: true },
      { t: 'Set θ to 0. The line is vertical, the case where y = mx + b fails but ρ and θ work fine.', set: { th: 0, rho: 60, n: 6, out: 2 }, play: true }
    ],
    startAtZero: true,
    steps(z) { return z.p.n + z.p.out + 1; },
    speed: () => 650,
    draw(z) {
      const { g, p, step } = z;
      const R = CVZ.rng(p.seed), S = 120, th = p.th * Math.PI / 180;
      const pts = [];
      const cx = p.rho * Math.cos(th), cy = p.rho * Math.sin(th), dx = -Math.sin(th), dy = Math.cos(th);
      for (let i = 0; i < p.n; i++) { const t = -60 + 120 * (i + 0.5) / p.n + (R() - 0.5) * 6; const x = cx + t * dx, y = cy + t * dy; if (x >= 0 && x <= S && y >= 0 && y <= S) pts.push([x, y, 1]); else pts.push([clamp(x, 0, S), clamp(y, 0, S), 1]); }
      for (let i = 0; i < p.out; i++) pts.push([R() * S, R() * S, 0]);
      const order = pts.map((q, i) => i).sort((a, b) => ((a * 7919) % 13) - ((b * 7919) % 13));
      const used = order.slice(0, Math.min(step, pts.length)).map(i => pts[i]);
      const X0 = 14, Y0 = 30, sc = 1.8;
      T(g, 'image space (x, y)', X0, 20, { b: true, s: 12, c: z.col.ink });
      D.rect(g, X0, Y0, S * sc, S * sc, { fill: z.col.bg, stroke: z.col.line });
      pts.forEach(q => { const on = used.includes(q); D.circle(g, X0 + q[0] * sc, Y0 + q[1] * sc, on ? 5 : 3.5, { fill: on ? (q[2] ? z.col.cv : z.col.orange) : z.col.ink2 }); });
      const TB = 36, RB = 32, RMAX = 170;
      const acc = Array.from({ length: RB }, () => new Array(TB).fill(0));
      used.forEach(([x, y]) => { for (let t = 0; t < TB; t++) { const a = t * Math.PI / TB, r = x * Math.cos(a) + y * Math.sin(a); const rb = Math.floor((r + RMAX) / (2 * RMAX) * RB); if (rb >= 0 && rb < RB) acc[rb][t]++; } });
      const AX = 262, AY = 30, AW = 288, AH = 216, cw = AW / TB, ch = AH / RB;
      T(g, 'votes in (θ, ρ)', AX, 20, { b: true, s: 12, c: z.col.ink });
      const mx = Math.max(1, ...acc.flat());
      for (let rb = 0; rb < RB; rb++) for (let t = 0; t < TB; t++) { const v = acc[rb][t] / mx; D.rect(g, AX + t * cw, AY + rb * ch, cw + 0.3, ch + 0.3, { fill: v ? `rgba(220,60,40,${0.12 + 0.88 * v})` : z.col.bg }); }
      D.rect(g, AX, AY, AW, AH, { stroke: z.col.line });
      T(g, 'θ 0°', AX, AY + AH + 14, { s: 10.5, c: z.col.ink2 });
      T(g, '180°', AX + AW, AY + AH + 14, { s: 10.5, a: 'right', c: z.col.ink2 });
      T(g, 'ρ from −170 (top) to 170', AX + AW / 2, AY + AH + 14, { s: 10.5, a: 'center', c: z.col.ink2 });
      let best = [0, 0, 0];
      acc.forEach((row, rb) => row.forEach((v, t) => { if (v > best[0]) best = [v, rb, t]; }));
      const done = step > pts.length;
      if (done) {
        const a = best[2] * Math.PI / TB + Math.PI / TB / 2, r = (best[1] + 0.5) / RB * 2 * RMAX - RMAX;
        D.rect(g, AX + best[2] * cw - 1, AY + best[1] * ch - 1, cw + 2, ch + 2, { stroke: z.col.green, w: 2.5 });
        g.save(); g.beginPath(); g.rect(X0, Y0, S * sc, S * sc); g.clip();
        const px = r * Math.cos(a), py = r * Math.sin(a), ux = -Math.sin(a), uy = Math.cos(a);
        D.line(g, X0 + (px - 300 * ux) * sc, Y0 + (py - 300 * uy) * sc, X0 + (px + 300 * ux) * sc, Y0 + (py + 300 * uy) * sc, z.col.green, 2.5);
        g.restore();
        T(g, `peak: θ ≈ ${Math.round(a * 180 / Math.PI)}°, ρ ≈ ${Math.round(r)}, votes ${best[0]}`, X0, Y0 + S * sc + 16, { s: 11.5, mono: true, b: true, c: z.col.green });
      } else if (step > 0) { const q = pts[order[step - 1]]; T(g, `new point (${Math.round(q[0])}, ${Math.round(q[1])}) ${q[2] ? 'on the line' : 'noise'}`, X0, Y0 + S * sc + 16, { s: 11.5, mono: true, c: z.col.ink }); }
      const msg = step === 0 ? 'Press Step to let the points vote one by one.' : done ? 'The fullest cell wins, and its θ and ρ give the green line.' : pts[order[step - 1]][2] ? 'This point lies on the line, so its wave passes through the same cell as the others.' : 'This is a noise point. Its wave adds one vote to many cells, but they do not pile up.';
      return `<b>${msg}</b><br>cv2.HoughLines returns (ρ, θ) pairs with enough votes. cv2.HoughLinesP returns line segments, and cv2.HoughCircles does the same trick for circles with three numbers (a, b, r).`;
    }
  });

  /* 32 bit binary descriptors. Each query has one true partner in image B. Repeated windows give a twin that is almost as close. */
  const pop = v => { let c = 0; while (v) { c += v & 1; v >>>= 1; } return c; };
  function ratioData(p) {
    const R = CVZ.rng(p.seed), rnd32 = () => (Math.floor(R() * 65536) << 16 | Math.floor(R() * 65536)) >>> 0;
    const flip = (d, n) => { let o = d; for (let i = 0; i < n; i++) o ^= 1 << Math.floor(R() * 32); return o >>> 0; };
    const Q = [], B = [];
    for (let i = 0; i < 7; i++) {
      const d = rnd32(), rep = p.scene === 'building' ? i < 4 : i === 2;
      Q.push({ d, x: 20 + (i % 4) * 50 + R() * 20, y: 50 + Math.floor(i / 4) * 90 + R() * 30 });
      B.push({ d: flip(d, 3 + Math.floor(R() * 3)), true: i, x: 20 + (i % 4) * 50 + R() * 20 + 8, y: 50 + Math.floor(i / 4) * 90 + R() * 30 + 6 });
      if (rep) B.push({ d: flip(d, 3 + Math.floor(R() * 3)), true: -1, x: 15 + R() * 200, y: 40 + R() * 170 });
    }
    for (let i = 0; i < 3; i++) B.push({ d: rnd32(), true: -1, x: 15 + R() * 200, y: 40 + R() * 170 });
    const res = Q.map((q, i) => { const ds = B.map((b, j) => [pop((q.d ^ b.d) >>> 0), j]).sort((a, b) => a[0] - b[0]); return { i, d1: ds[0][0], d2: ds[1][0], j: ds[0][1], ok: B[ds[0][1]].true === i }; });
    return { Q, B, res };
  }
  def('geo-ratio', {
    title: 'Matching binary descriptors with Lowe\'s ratio test',
    sub: 'Each keypoint on the left is a string of 32 bits. Its best and second best partners on the right are found by Hamming distance. Keep the match only if the best is clearly better than the second.',
    W: 560, H: 290,
    params: [
      { k: 'ratio', label: 'Ratio threshold', type: 'range', min: 0.5, max: 1, step: 0.05, v: 0.8 },
      { k: 'scene', label: 'Scene', type: 'select', v: 'building', opts: [['building', 'Building with repeated windows'], ['poster', 'Poster with unique details']] },
      { k: 'seed', label: 'Random seed', type: 'range', min: 1, max: 20, v: 2 }
    ],
    tips: [
      { t: 'Play the building at ratio 0.8. Windows look alike, so their best and second best are close and the test rejects them.', set: { ratio: 0.8, scene: 'building' }, play: true },
      { t: 'Raise the ratio to 1.0. Ambiguous matches now slip through and some are wrong (red lines). Only exact ties are still dropped.', set: { ratio: 1, scene: 'building' }, play: true },
      { t: 'Switch to the poster. Most points are unique, so nearly all pass and nearly all are right.', set: { ratio: 0.8, scene: 'poster' }, play: true }
    ],
    startAtZero: true,
    steps: () => 7,
    speed: () => 900,
    draw(z) {
      const { g, p, step } = z;
      const Dt = ratioData(p), LX = 10, RXo = 300, W2 = 240, Y = 28, H2 = 220;
      D.rect(g, LX, Y, W2, H2, { fill: z.col.bg, stroke: z.col.line });
      D.rect(g, RXo, Y, W2, H2, { fill: z.col.bg, stroke: z.col.line });
      T(g, 'image A (query points)', LX, 20, { b: true, s: 12, c: z.col.ink });
      T(g, 'image B', RXo, 20, { b: true, s: 12, c: z.col.ink });
      Dt.B.forEach(b => D.circle(g, RXo + b.x, Y + b.y - 20, 4, { fill: z.col.ink2 }));
      let kept = 0, good = 0;
      Dt.Q.forEach((q, i) => {
        D.circle(g, LX + q.x, Y + q.y - 20, 5, { fill: i < step ? z.col.cv : z.col.ink2 });
        T(g, String(i + 1), LX + q.x + 7, Y + q.y - 24, { s: 10, c: z.col.ink2 });
        if (i >= step) return;
        const r = Dt.res[i], pass = r.d1 / Math.max(1, r.d2) < p.ratio || (r.d2 === 0 && r.d1 === 0 && p.ratio >= 1);
        if (pass) { kept++; if (r.ok) good++; const b = Dt.B[r.j]; D.line(g, LX + q.x, Y + q.y - 20, RXo + b.x, Y + b.y - 20, r.ok ? z.col.green : z.col.red, i === step - 1 ? 2.5 : 1.5); }
      });
      let line = '';
      if (step > 0) {
        const r = Dt.res[step - 1], q = r.d1 / Math.max(1, r.d2), pass = q < p.ratio;
        line = `point ${step}: d1 = ${r.d1} bits, d2 = ${r.d2} bits, ratio ${f(q, 2)} ${pass ? '<' : '≥'} ${p.ratio}: ${pass ? 'keep' : 'reject'}`;
        T(g, line, LX, Y + H2 + 18, { s: 11.5, mono: true, b: true, c: pass ? (r.ok ? z.col.green : z.col.red) : z.col.ink2 });
      }
      T(g, `kept ${kept}, right ${good}, wrong ${kept - good}`, RXo + W2, Y + H2 + 36, { s: 11.5, mono: true, a: 'right', c: z.col.ink });
      const r = step ? Dt.res[step - 1] : null;
      const msg = !r ? 'Press Step to match the query points one by one.' : r.d1 / Math.max(1, r.d2) < p.ratio ? (r.ok ? 'The best partner is clearly closer than the second best, so the match is kept, and it is right.' : 'This match passed the test but is wrong. A looser ratio lets such mistakes in.') : 'The two closest partners are almost equally close, so the match is ambiguous and is thrown away.';
      return `<b>${msg}</b><br>Hamming distance counts differing bits, which a computer does with one XOR and a bit count. Lowe used a ratio of 0.8 for SIFT, and 0.7 to 0.8 is common for ORB too.`;
    }
  });
  /* ------------------------------------------------------------------ 2.5 binary images and shapes */
  const OTSU_PRESETS = {
    coins: '2 6 14 22 18 9 4 2 3 8 17 24 16 7 3 1',
    paper: '1 2 3 5 8 6 3 2 2 4 9 18 30 26 12 4',
    one: '1 3 6 11 17 22 24 21 16 11 7 4 2 1 1 0'
  };
  function otsuScan(h) {
    const L = h.length, N = h.reduce((a, b) => a + b, 0) || 1, mu = h.reduce((a, v, i) => a + i * v, 0) / N;
    const out = [];
    let w0 = 0, s0 = 0;
    for (let t = 1; t < L; t++) {
      w0 += h[t - 1] / N; s0 += (t - 1) * h[t - 1] / N;
      const w1 = 1 - w0, m0 = w0 > 0 ? s0 / w0 : 0, m1 = w1 > 0 ? (mu - s0) / w1 : 0;
      out.push({ t, w0, w1, m0, m1, vb: w0 * w1 * (m0 - m1) * (m0 - m1) });
    }
    return out;
  }
  def('geo-otsu', {
    title: 'Otsu\'s method: try every threshold, keep the one that splits best',
    sub: 'For each threshold t, pixels below are class 0 and the rest class 1. Otsu picks the t that makes the two class means as far apart as possible, weighted by how many pixels each class has.',
    W: 560, H: 290,
    params: [
      { k: 'pre', label: 'Histogram', type: 'select', v: 'coins', opts: [['coins', 'Dark table, bright coins'], ['paper', 'Text on white paper'], ['one', 'One hump only'], ['mine', 'My own counts']] },
      { k: 'mine', label: 'My 16 bin counts', type: 'text', v: '0 0 5 10 5 0 0 0 0 0 0 5 10 5 0 0', show: p => p.pre === 'mine' },
      { k: 'ans', label: 'Show the answer', type: 'check', v: false, reveal: true }
    ],
    tips: [
      { t: 'Play the coins histogram. The orange curve rises as t moves into the gap between the two humps and falls after it.', set: { pre: 'coins' }, play: true },
      { t: 'Text on paper: far more paper pixels than ink. Otsu still finds the valley, because the weights ω0 and ω1 balance the classes.', set: { pre: 'paper' }, play: true },
      { t: 'One hump only. The curve has no clear peak, so any threshold is a poor split. Otsu always returns a number, even when it should not.', set: { pre: 'one' }, play: true }
    ],
    startAtZero: true,
    steps: () => 16,
    speed: () => 600,
    draw(z) {
      const { g, p, step } = z;
      let h = nums(p.pre === 'mine' ? p.mine : OTSU_PRESETS[p.pre], [1]).map(v => Math.max(0, v)).slice(0, 16);
      while (h.length < 16) h.push(0);
      const sc = otsuScan(h), best = sc.reduce((a, b) => (b.vb > a.vb ? b : a), sc[0]);
      const X = 40, Y = 30, W = 250, Hh = 160, bw = W / 16, mx = Math.max(1, ...h);
      const t = step >= 1 && step <= 15 ? step : step >= 16 ? best.t : 0;
      T(g, 'histogram (16 bins of brightness)', X, 20, { b: true, s: 12, c: z.col.ink });
      h.forEach((v, i) => { const hh = v / mx * Hh; D.rect(g, X + i * bw + 1, Y + Hh - hh, bw - 2, hh, { fill: t && i < t ? z.col.cv : t ? z.col.orange : z.col.ink2 }); });
      D.rect(g, X, Y, W, Hh, { stroke: z.col.line });
      for (let i = 0; i < 16; i += 3) T(g, String(i), X + (i + 0.5) * bw, Y + Hh + 14, { a: 'center', s: 10, c: z.col.ink2 });
      if (t) { D.line(g, X + t * bw, Y - 4, X + t * bw, Y + Hh + 4, z.col.red, 2.5); T(g, `t = ${t}`, X + t * bw, Y + Hh + 30, { a: 'center', s: 11.5, b: true, c: z.col.red }); }
      const PX = 330, PY = 30, PW = 210, PH = 110, vmax = Math.max(1e-9, ...sc.map(o => o.vb));
      T(g, 'between class variance σB²(t)', PX, 20, { b: true, s: 12, c: z.col.ink });
      D.rect(g, PX, PY, PW, PH, { fill: z.col.bg, stroke: z.col.line });
      const upto = step >= 16 ? 15 : step;
      g.save(); g.strokeStyle = z.col.orange; g.lineWidth = 2; g.beginPath();
      for (let i = 0; i < upto; i++) { const o = sc[i], x = PX + (o.t - 0.5) / 16 * PW * 16 / 15.5, y = PY + PH - o.vb / vmax * (PH - 8); if (i === 0) g.moveTo(x, y); else g.lineTo(x, y); }
      g.stroke(); g.restore();
      for (let i = 0; i < upto; i++) { const o = sc[i]; D.circle(g, PX + (o.t - 0.5) / 16 * PW * 16 / 15.5, PY + PH - o.vb / vmax * (PH - 8), 2.5, { fill: z.col.orange }); }
      if (t) {
        const o = sc[t - 1];
        const rows = [`ω0 = ${o.w0.toFixed(3)}   μ0 = ${o.m0.toFixed(2)}`, `ω1 = ${o.w1.toFixed(3)}   μ1 = ${o.m1.toFixed(2)}`, `σB² = ω0 ω1 (μ0 − μ1)²`, `    = ${o.vb.toFixed(3)}`];
        rows.forEach((r, i) => T(g, r, PX, PY + PH + 26 + i * 20, { s: 12, mono: true, b: i === 3, c: i < 2 ? [z.col.cv, z.col.orange][i] : z.col.ink }));
      }
      if (step >= 16 && p.ans) T(g, `best t = ${best.t}`, PX + PW, PY + 14, { a: 'right', s: 12, b: true, c: z.col.red });
      const msg = step === 0 ? 'Press Step to try the thresholds from left to right.' : step <= 15 ? (sc[step - 1].vb >= vmax * 0.999 ? 'This threshold gives the largest split so far, right in the valley between the humps.' : `Threshold ${step} splits the pixels into a blue class and an orange class. Compare their means.`) : (p.ans ? `Otsu keeps t = ${best.t}, where σB² is largest.` : 'All thresholds are tried. Find the peak of the curve, then tick Show the answer.');
      return `<b>${msg}</b><br>cv2.threshold(img, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU) does exactly this over all 256 levels and returns the chosen threshold first.`;
    }
  });

  const MORPH0 = [
    '000000000000000',
    '000000000000000',
    '001111000000100',
    '001111000001110',
    '001111000000100',
    '001111000000000',
    '001111000000000',
    '000000000000000',
    '000000001111100',
    '000000001101100',
    '000100001111100',
    '000000000000000',
    '000000000000000'];
  const gridOf = rows => rows.map(r => r.split('').map(Number));
  function morphPass(img, kind, se) {
    const H = img.length, W = img[0].length;
    return img.map((row, y) => row.map((v, x) => {
      const vals = se.map(([dy, dx]) => { const yy = y + dy, xx = x + dx; return yy >= 0 && yy < H && xx >= 0 && xx < W ? img[yy][xx] : (kind === 'erode' ? 1 : 0); });
      return kind === 'erode' ? Math.min(...vals) : Math.max(...vals);
    }));
  }
  const SE = { square: [-1, 0, 1].flatMap(a => [-1, 0, 1].map(b => [a, b])), cross: [[0, 0], [-1, 0], [1, 0], [0, -1], [0, 1]] };
  def('geo-morph', {
    title: 'Erosion, dilation, opening and closing, row by row',
    sub: 'A structuring element slides over a black and white mask. Erosion keeps a pixel only if the whole element fits inside the white. Dilation turns a pixel white if the element touches any white. Click the left grid to paint.',
    W: 560, H: 300,
    params: [
      { k: 'op', label: 'Operation', type: 'select', v: 'open', opts: [['erode', 'Erosion'], ['dilate', 'Dilation'], ['open', 'Opening (erode, then dilate)'], ['close', 'Closing (dilate, then erode)'], ['grad', 'Gradient (dilation minus erosion)']] },
      { k: 'se', label: 'Structuring element', type: 'select', v: 'square', opts: [['square', '3 × 3 square'], ['cross', '3 × 3 cross']] }
    ],
    tips: [
      { t: 'Opening: the lonely speck at row 10 and the small plus sign vanish, while the solid rectangle keeps its size.', set: { op: 'open', se: 'square' }, play: true },
      { t: 'Closing: the hole inside the right shape fills in. Closing fills gaps smaller than the element.', set: { op: 'close' }, play: true },
      { t: 'Gradient: only a band about two pixels wide around each outline is left. Shapes too thin to erode stay whole. It is a quick edge detector for masks.', set: { op: 'grad' }, play: true }
    ],
    init(z) { z.state.img = gridOf(MORPH0); },
    click(z, x, y, kind) {
      if (kind !== 'down') return;
      const c = Math.floor((x - 14) / 16), r = Math.floor((y - 36) / 16);
      if (r >= 0 && r < 13 && c >= 0 && c < 15) { z.state.img[r][c] ^= 1; z.n = this.steps(z); z.step = z.n; }
    },
    startAtZero: true,
    steps(z) { return ['open', 'close', 'grad'].includes(z.p.op) ? 26 : 13; },
    speed: () => 350,
    draw(z) {
      const { g, p, step } = z;
      const img = z.state.img || gridOf(MORPH0), se = SE[p.se];
      const two = ['open', 'close', 'grad'].includes(p.op);
      const k1 = p.op === 'dilate' || p.op === 'close' ? 'dilate' : 'erode', k2 = p.op === 'open' ? 'dilate' : p.op === 'close' ? 'erode' : null;
      const A = morphPass(img, k1, se);
      let fin;
      if (p.op === 'grad') { const Dl = morphPass(img, 'dilate', se); fin = Dl.map((r, y) => r.map((v, x) => v - A[y][x])); }
      else fin = k2 ? morphPass(A, k2, se) : A;
      const pass = step > 13 ? 2 : 1, row = step === 0 ? -1 : (step - 1) % 13;
      const cell = 16, LX = 14, RX = 300, Y0 = 36;
      const src = pass === 1 ? img : (p.op === 'grad' ? img : A);
      const dst = pass === 1 ? (p.op === 'grad' ? A : A) : fin;
      const nm = { erode: 'erosion', dilate: 'dilation' };
      T(g, pass === 1 ? 'input mask (click to paint)' : (p.op === 'grad' ? 'input mask' : `after ${nm[k1]}`), LX, 24, { b: true, s: 12, c: z.col.ink });
      T(g, two ? (pass === 1 ? (p.op === 'grad' ? 'pass 1: erosion' : `pass 1: ${nm[k1]}`) : (p.op === 'grad' ? 'pass 2: dilation − erosion' : `pass 2: ${nm[k2]}`)) : `output: ${nm[k1]}`, RX, 24, { b: true, s: 12, c: z.col.ink });
      for (let y = 0; y < 13; y++) for (let x = 0; x < 15; x++) {
        D.rect(g, LX + x * cell, Y0 + y * cell, cell, cell, { fill: src[y][x] ? z.col.ink : z.col.bg, stroke: z.col.line, w: 0.6 });
        const shown = step > 0 && (y <= row || (pass === 2 && false));
        const v = dst[y][x];
        D.rect(g, RX + x * cell, Y0 + y * cell, cell, cell, { fill: shown ? (v ? z.col.cv : z.col.bg) : z.col.surf, stroke: z.col.line, w: 0.6 });
      }
      if (row >= 0) {
        D.rect(g, LX - 2, Y0 + row * cell, 15 * cell + 4, cell, { stroke: z.col.orange, w: 2 });
        D.rect(g, RX - 2, Y0 + row * cell, 15 * cell + 4, cell, { stroke: z.col.orange, w: 2 });
      }
      const ey = Y0 + 13 * cell + 22;
      T(g, 'element:', LX, ey + 4, { s: 11.5, c: z.col.ink2 });
      se.forEach(([dy, dx]) => D.rect(g, LX + 60 + (dx + 1) * 9, ey - 10 + (dy + 1) * 9, 8, 8, { fill: z.col.orange }));
      const cnt = a => a.flat().reduce((s2, v) => s2 + v, 0);
      T(g, `white pixels: in ${cnt(img)}, out ${step >= z.n ? cnt(fin) : '?'}`, RX, ey + 4, { s: 11.5, mono: true, c: z.col.ink });
      const msg = step === 0 ? 'Press Step to slide the element over the mask one row at a time.' : (pass === 1 ? (k1 === 'erode' ? `Row ${row}: a pixel stays white only if every cell of the element over it is white.` : `Row ${row}: a pixel turns white if any cell of the element over it is white.`) : (p.op === 'grad' ? `Row ${row}: the outline is what dilation adds plus what erosion removes.` : (k2 === 'dilate' ? `Row ${row}: dilation grows the shapes that survived erosion back to their size.` : `Row ${row}: erosion shrinks the grown shapes back, but the filled holes stay filled.`)));
      return `<b>${msg}</b><br>cv2.erode, cv2.dilate and cv2.morphologyEx(mask, cv2.MORPH_OPEN or cv2.MORPH_CLOSE, kernel), with the kernel from cv2.getStructuringElement.`;
    }
  });

  const CCL0 = ['0000000000000', '0110000011000', '0110000001100', '0000110000110', '0000110000000', '0100000111100', '0010000100100', '0001000111100', '0000000000000'];
  function cclAll(img, conn) {
    const H = img.length, W = img[0].length, lab = img.map(r => r.map(() => 0)), comps = [];
    const nb = conn === 8 ? [[-1, -1], [-1, 0], [-1, 1], [0, -1], [0, 1], [1, -1], [1, 0], [1, 1]] : [[-1, 0], [1, 0], [0, -1], [0, 1]];
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      if (!img[y][x] || lab[y][x]) continue;
      const id = comps.length + 1, st = [[y, x]], px = []; lab[y][x] = id;
      while (st.length) { const [a, b] = st.pop(); px.push([a, b]); nb.forEach(([dy, dx]) => { const yy = a + dy, xx = b + dx; if (yy >= 0 && yy < H && xx >= 0 && xx < W && img[yy][xx] && !lab[yy][xx]) { lab[yy][xx] = id; st.push([yy, xx]); } }); }
      const ys = px.map(q => q[0]), xs = px.map(q => q[1]);
      comps.push({ id, px, area: px.length, x0: Math.min(...xs), y0: Math.min(...ys), x1: Math.max(...xs), y1: Math.max(...ys), seed: [y, x] });
    }
    return comps;
  }
  def('geo-ccl', {
    title: 'Connected components: give every blob its own number',
    sub: 'Scan the mask row by row. At each white pixel that has no label yet, start a new label and flood it to every white pixel you can reach. Click the grid to paint.',
    W: 560, H: 260,
    params: [
      { k: 'conn', label: 'Neighbours', type: 'select', v: 4, num: true, opts: [[4, '4 (up, down, left, right)'], [8, '8 (diagonals too)']] }
    ],
    tips: [
      { t: 'With 4 neighbours the diagonal line at the left counts as three separate blobs.', set: { conn: 4 }, play: true },
      { t: 'Switch to 8 neighbours. The diagonal pixels now touch, so the line and the staircase on the right become single blobs.', set: { conn: 8 }, play: true }
    ],
    init(z) { z.state.img = gridOf(CCL0); },
    click(z, x, y, kind) {
      if (kind !== 'down') return;
      const c = Math.floor((x - 14) / 22), r = Math.floor((y - 34) / 22);
      if (r >= 0 && r < 9 && c >= 0 && c < 13) { z.state.img[r][c] ^= 1; z.n = this.steps(z); z.step = z.n; }
    },
    startAtZero: true,
    steps(z) { return cclAll(z.state.img || gridOf(CCL0), z.p.conn).length; },
    speed: () => 800,
    draw(z) {
      const { g, p, step } = z;
      const img = z.state.img || gridOf(CCL0), comps = cclAll(img, p.conn);
      const cols = [z.col.cv, z.col.orange, z.col.green, z.col.purple, z.col.red, z.col.teal, z.col.pink, z.col.yellow];
      const cell = 22, X0 = 14, Y0 = 34;
      T(g, `mask, ${p.conn} neighbour labelling`, X0, 22, { b: true, s: 12, c: z.col.ink });
      const lab = img.map(r => r.map(() => 0));
      comps.slice(0, step).forEach(c => c.px.forEach(([a, b]) => { lab[a][b] = c.id; }));
      for (let y = 0; y < img.length; y++) for (let x = 0; x < img[0].length; x++) {
        const L = lab[y][x];
        D.rect(g, X0 + x * cell, Y0 + y * cell, cell, cell, { fill: L ? cols[(L - 1) % cols.length] : img[y][x] ? z.col.ink2 : z.col.bg, stroke: z.col.line, w: 0.6 });
        if (L) T(g, String(L), X0 + (x + 0.5) * cell, Y0 + (y + 0.5) * cell + 4, { a: 'center', s: 10.5, b: true, mono: true, c: '#fff' });
      }
      if (step > 0) { const c = comps[step - 1]; D.rect(g, X0 + c.x0 * cell - 1, Y0 + c.y0 * cell - 1, (c.x1 - c.x0 + 1) * cell + 2, (c.y1 - c.y0 + 1) * cell + 2, { stroke: z.col.red, w: 2.5, dash: [4, 3] }); }
      const RX = 314;
      T(g, 'label  area  box (x, y, w, h)', RX, 22, { s: 11.5, mono: true, b: true, c: z.col.ink });
      comps.slice(0, Math.min(step, 9)).forEach((c, i) => T(g, `${String(c.id).padStart(3)}    ${String(c.area).padStart(3)}   (${c.x0}, ${c.y0}, ${c.x1 - c.x0 + 1}, ${c.y1 - c.y0 + 1})`, RX, 44 + i * 20, { s: 11.5, mono: true, c: cols[i % cols.length] }));
      if (step > 9) T(g, `... and ${step - 9} more`, RX, 44 + 9 * 20, { s: 11, c: z.col.ink2 });
      const msg = step === 0 ? 'Press Step to find the blobs one at a time.' : step < z.n ? `Blob ${step} starts at row ${comps[step - 1].seed[0]}, column ${comps[step - 1].seed[1]} and floods ${comps[step - 1].area} pixels.` : `All ${z.n} blobs are labelled. Each now has an area and a bounding box.`;
      return `<b>${msg}</b><br>cv2.connectedComponentsWithStats(mask, connectivity=${p.conn}) returns the count (plus 1 for the background), the label image, these stats and the centroids.`;
    }
  });

  function shapePoly(kind, e, n) {
    const pts = [];
    if (kind === 'circle') for (let i = 0; i < 72; i++) { const a = i / 72 * 2 * Math.PI; pts.push([Math.cos(a), Math.sin(a) / e]); }
    else if (kind === 'rect') pts.push([-1, -1 / e], [1, -1 / e], [1, 1 / e], [-1, 1 / e]);
    else if (kind === 'tri') pts.push([0, -1], [0.866, 0.5], [-0.866, 0.5]);
    else for (let i = 0; i < 2 * n; i++) { const a = i / (2 * n) * 2 * Math.PI - Math.PI / 2, r = i % 2 ? 0.45 : 1; pts.push([r * Math.cos(a), r * Math.sin(a)]); }
    return pts;
  }
  def('geo-shape', {
    title: 'Shape measures: area, perimeter, box and circularity',
    sub: 'Once a blob has an outline (a contour), a few numbers describe its shape. Circularity 4πA ÷ P² is 1 for a perfect circle and smaller for anything stretched or spiky.',
    W: 560, H: 260,
    params: [
      { k: 'kind', label: 'Shape', type: 'select', v: 'circle', opts: [['circle', 'Circle or ellipse'], ['rect', 'Square or rectangle'], ['tri', 'Triangle'], ['star', 'Star']] },
      { k: 'e', label: 'Stretch (width ÷ height)', type: 'range', min: 1, max: 4, step: 0.25, v: 1, show: p => p.kind === 'circle' || p.kind === 'rect' },
      { k: 'n', label: 'Star points', type: 'range', min: 4, max: 9, v: 5, show: p => p.kind === 'star' },
      { k: 'ans', label: 'Show circularity', type: 'check', v: false, reveal: true }
    ],
    tips: [
      { t: 'A circle has circularity 1. Stretch it to 3 and the value drops, so a coin seen at an angle scores lower.', set: { kind: 'circle', e: 3, ans: true }, play: true },
      { t: 'A square scores π ÷ 4 ≈ 0.785 whatever its size. Circularity ignores size, only shape counts.', set: { kind: 'rect', e: 1, ans: true }, play: true },
      { t: 'A star has a long outline for its area, so its circularity is low. Guess first, then tick the answer.', set: { kind: 'star', n: 5 }, play: true }
    ],
    startAtZero: true,
    steps: () => 4,
    draw(z) {
      const { g, p, step } = z;
      const S = 80, CX = 130, CY = 135;
      const pts = shapePoly(p.kind, p.e, p.n).map(([x, y]) => [CX + x * S, CY + y * S]);
      let A = 0, P = 0;
      for (let i = 0; i < pts.length; i++) { const [x1, y1] = pts[i], [x2, y2] = pts[(i + 1) % pts.length]; A += x1 * y2 - x2 * y1; P += Math.hypot(x2 - x1, y2 - y1); }
      A = Math.abs(A) / 2;
      const xs = pts.map(q => q[0]), ys = pts.map(q => q[1]), bw = Math.max(...xs) - Math.min(...xs), bh = Math.max(...ys) - Math.min(...ys);
      const circ = 4 * Math.PI * A / (P * P);
      g.save(); g.beginPath(); pts.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.closePath();
      g.fillStyle = step >= 1 ? 'rgba(14,116,144,.35)' : z.col.bg; g.fill();
      g.strokeStyle = step >= 2 ? z.col.orange : z.col.ink2; g.lineWidth = step >= 2 ? 3 : 1.5; g.stroke(); g.restore();
      if (step >= 3) D.rect(g, Math.min(...xs), Math.min(...ys), bw, bh, { stroke: z.col.red, w: 1.5, dash: [5, 3] });
      const RX = 290, rows = [];
      if (step >= 1) rows.push([`area A = ${f(A, 0)} px²`, z.col.cv]);
      if (step >= 2) rows.push([`perimeter P = ${f(P, 1)} px`, z.col.orange]);
      if (step >= 3) { rows.push([`box = ${f(bw, 0)} × ${f(bh, 0)}, aspect ${f(bw / bh, 2)}`, z.col.red]); rows.push([`extent A ÷ box = ${f(A / (bw * bh), 3)}`, z.col.ink]); }
      if (step >= 4) rows.push([p.ans ? `circularity 4πA ÷ P² = ${f(circ, 3)}` : 'circularity 4πA ÷ P² = ?', z.col.green]);
      rows.forEach(([t2, c], i) => T(g, t2, RX, 50 + i * 28, { s: 12.5, mono: true, b: i === rows.length - 1, c }));
      const msg = ['Press Step to measure the shape.', 'Area counts the pixels inside the outline. cv2.contourArea gives it from the contour.', 'Perimeter is the length of the outline. cv2.arcLength(contour, True) gives it.', 'The bounding box is the smallest upright rectangle around the shape, from cv2.boundingRect.', p.ans ? 'Circularity compares the area with the outline length. Only a circle reaches 1.' : 'Circularity compares the area with the outline length. Guess, then tick Show circularity.'][step];
      return `<b>${msg}</b><br>Coins score near 1, keys and screws much lower, so one number separates them in a sorting machine.`;
    }
  });
  /* ------------------------------------------------------------------ 2.6 geometric transforms */
  const mul3 = (A, B) => A.map((r, i) => [0, 1, 2].map(j => r[0] * B[0][j] + r[1] * B[1][j] + r[2] * B[2][j]));
  const app3 = (M, x, y) => { const X = M[0][0] * x + M[0][1] * y + M[0][2], Y = M[1][0] * x + M[1][1] * y + M[1][2], W = M[2][0] * x + M[2][1] * y + M[2][2]; return [X / W, Y / W, W, X, Y]; };
  const inv3 = M => {
    const [a, b, c] = M[0], [d, e, f2] = M[1], [g2, h, i] = M[2];
    const A = e * i - f2 * h, B = -(d * i - f2 * g2), C = d * h - e * g2, det = a * A + b * B + c * C;
    return [[A / det, -(b * i - c * h) / det, (b * f2 - c * e) / det], [B / det, (a * i - c * g2) / det, -(a * f2 - c * d) / det], [C / det, -(a * h - b * g2) / det, (a * e - b * d) / det]];
  };
  const HOUSE = [[0, 0], [2, 0], [2, 1.4], [1, 2.2], [0, 1.4]];
  function warpMatrix(p) {
    const a = p.ang * Math.PI / 180;
    if (p.kind === 'trans') return [[1, 0, p.tx], [0, 1, p.ty], [0, 0, 1]];
    if (p.kind === 'rot') return [[Math.cos(a), -Math.sin(a), 0], [Math.sin(a), Math.cos(a), 0], [0, 0, 1]];
    if (p.kind === 'scale') return [[p.s, 0, 0], [0, p.s2, 0], [0, 0, 1]];
    if (p.kind === 'shear') return [[1, p.sh, 0], [0, 1, 0], [0, 0, 1]];
    if (p.kind === 'sim') return [[p.s * Math.cos(a), -p.s * Math.sin(a), p.tx], [p.s * Math.sin(a), p.s * Math.cos(a), p.ty], [0, 0, 1]];
    return [[1, p.sh, p.tx], [0, 1, p.ty], [p.px, p.py, 1]];
  }
  def('geo-warp', {
    title: 'Transforms as 3 × 3 matrices, one corner at a time',
    sub: 'Each corner (x, y) is written as (x, y, 1) and multiplied by the matrix. For a perspective transform the third number w is not 1, so you divide by it at the end.',
    W: 560, H: 300,
    params: [
      { k: 'kind', label: 'Transform', type: 'select', v: 'rot', opts: [['trans', 'Translation (2 numbers)'], ['rot', 'Rotation about the origin'], ['scale', 'Scaling'], ['shear', 'Shear'], ['sim', 'Similarity: rotate, scale, move'], ['persp', 'Perspective (projective)']] },
      { k: 'tx', label: 'Move x (tx)', type: 'range', min: -2, max: 2, step: 0.1, v: 0.5, show: p => ['trans', 'sim', 'persp'].includes(p.kind) },
      { k: 'ty', label: 'Move y (ty)', type: 'range', min: -2, max: 2, step: 0.1, v: 0.3, show: p => ['trans', 'sim', 'persp'].includes(p.kind) },
      { k: 'ang', label: 'Angle (degrees)', type: 'range', min: -180, max: 180, step: 5, v: 30, show: p => ['rot', 'sim'].includes(p.kind) },
      { k: 's', label: 'Scale x (or s)', type: 'range', min: 0.3, max: 2, step: 0.1, v: 1.5, show: p => ['scale', 'sim'].includes(p.kind) },
      { k: 's2', label: 'Scale y', type: 'range', min: 0.3, max: 2, step: 0.1, v: 0.7, show: p => p.kind === 'scale' },
      { k: 'sh', label: 'Shear', type: 'range', min: -1.5, max: 1.5, step: 0.1, v: 0.5, show: p => ['shear', 'persp'].includes(p.kind) },
      { k: 'px', label: 'Perspective g (row 3, column 1)', type: 'range', min: -0.4, max: 0.4, step: 0.02, v: 0.2, show: p => p.kind === 'persp' },
      { k: 'py', label: 'Perspective h (row 3, column 2)', type: 'range', min: -0.4, max: 0.4, step: 0.02, v: 0, show: p => p.kind === 'persp' }
    ],
    tips: [
      { t: 'Rotation by 30°. Lengths and angles stay the same, only the direction changes.', set: { kind: 'rot', ang: 30 }, play: true },
      { t: 'Shear by 0.5. The house leans but parallel walls stay parallel. That is the mark of an affine map.', set: { kind: 'shear', sh: 0.5 }, play: true },
      { t: 'Perspective with g = 0.2. w changes from corner to corner, so the far side shrinks and parallel walls meet. Only straight lines survive.', set: { kind: 'persp', px: 0.2, py: 0, sh: 0, tx: 0, ty: 0 }, play: true }
    ],
    startAtZero: true,
    steps: () => HOUSE.length + 2,
    speed: () => 800,
    draw(z) {
      const { g, p, step } = z;
      const M = warpMatrix(p), O = [140, 170], S = 38;
      const P = ([x, y]) => [O[0] + x * S, O[1] - y * S];
      g.save(); g.beginPath(); g.rect(0, 0, 290, 300); g.clip();
      for (let i = -4; i <= 4; i++) { D.line(g, ...P([i, -4]), ...P([i, 4]), z.col.line, 0.6); D.line(g, ...P([-4, i]), ...P([4, i]), z.col.line, 0.6); }
      D.line(g, ...P([-4, 0]), ...P([4, 0]), z.col.ink2, 1); D.line(g, ...P([0, -4]), ...P([0, 4]), z.col.ink2, 1);
      const poly = (pts, c, fill, dash) => { g.save(); g.beginPath(); pts.forEach((q, i) => { const [a, b] = P(q); if (i) g.lineTo(a, b); else g.moveTo(a, b); }); g.closePath(); if (fill) { g.fillStyle = fill; g.fill(); } g.strokeStyle = c; g.lineWidth = 2; if (dash) g.setLineDash(dash); g.stroke(); g.restore(); };
      poly(HOUSE, z.col.cv, 'rgba(14,116,144,.15)', [5, 3]);
      const out = HOUSE.map(([x, y]) => app3(M, x, y));
      const k = Math.min(step - 1, HOUSE.length);
      if (step >= HOUSE.length + 2) poly(out.map(o => [o[0], o[1]]), z.col.orange, 'rgba(240,140,40,.25)');
      for (let i = 0; i < Math.max(0, k); i++) { D.circle(g, ...P([out[i][0], out[i][1]]), 4.5, { fill: z.col.orange }); D.line(g, ...P(HOUSE[i]), ...P([out[i][0], out[i][1]]), z.col.orange, 1, [3, 3]); }
      g.restore();
      const RX = 300;
      if (step >= 1) {
        T(g, 'matrix M', RX, 26, { b: true, s: 12, c: z.col.ink });
        M.forEach((r, i) => T(g, '[ ' + r.map(v => f(v, 2).padStart(6)).join(' ') + ' ]', RX, 48 + i * 18, { s: 12, mono: true, c: i === 2 && p.kind === 'persp' ? z.col.red : z.col.ink }));
      }
      if (step >= 2 && step <= HOUSE.length + 1) {
        const i = step - 2, [x, y] = HOUSE[i], o = out[i];
        T(g, `corner ${i + 1}: (x, y, 1) = (${f(x, 1)}, ${f(y, 1)}, 1)`, RX, 126, { s: 12, mono: true, c: z.col.cv });
        T(g, `M times it = (${f(o[3], 2)}, ${f(o[4], 2)}, ${f(o[2], 2)})`, RX, 148, { s: 12, mono: true, c: z.col.ink });
        T(g, `divide by w = ${f(o[2], 2)}:`, RX, 170, { s: 12, mono: true, c: z.col.ink2 });
        T(g, `(x', y') = (${f(o[0], 2)}, ${f(o[1], 2)})`, RX, 192, { s: 12.5, mono: true, b: true, c: z.col.orange });
      }
      const dof = { trans: 2, rot: 1, scale: 2, shear: 1, sim: 4, persp: 8 }[p.kind];
      const kinds = { trans: 'translation', rot: 'rotation', scale: 'scaling', shear: 'shear', sim: 'similarity', persp: 'perspective' };
      if (step >= HOUSE.length + 2) {
        T(g, `${kinds[p.kind]}: ${dof} free number${dof > 1 ? 's' : ''} used here`, RX, 130, { s: 12, b: true, c: z.col.ink });
        T(g, p.kind === 'persp' ? 'straight lines stay straight' : 'parallel lines stay parallel', RX, 152, { s: 12, c: z.col.green, b: true });
        T(g, p.kind === 'persp' ? 'parallel lines may meet' : (['trans', 'rot', 'sim'].includes(p.kind) ? 'angles are kept too' : 'angles can change'), RX, 174, { s: 12, c: z.col.ink2 });
      }
      const msg = step === 0 ? 'Press Step to build the matrix and move the corners one by one.' : step === 1 ? 'This is the 3 × 3 matrix. The last column holds the move and the last row holds the perspective part.' : step <= HOUSE.length + 1 ? (p.kind === 'persp' ? 'Multiply, then divide the first two numbers by w. That division is what makes far things smaller.' : 'Multiply the matrix by (x, y, 1). The last number stays 1, so no division is needed.') : 'All corners are moved, so the whole shape is moved. Every pixel of a picture goes through the same matrix.';
      return `<b>${msg}</b><br>[x', y', w']<sup>T</sup> = M [x, y, 1]<sup>T</sup>, then x' ÷ w' and y' ÷ w'. OpenCV: cv2.warpAffine uses the top two rows, cv2.warpPerspective all three.`;
    }
  });

  const SRC6 = [[30, 30, 30, 30, 30, 30], [30, 220, 220, 220, 220, 30], [30, 220, 90, 90, 220, 30], [30, 220, 90, 90, 220, 30], [30, 220, 220, 220, 220, 30], [30, 30, 30, 30, 30, 30]];
  def('geo-inverse', {
    title: 'Forward warping leaves holes, inverse warping does not',
    sub: 'Forward: push every source pixel to where it lands, rounded. Inverse: for every output pixel, ask where it came from, and read the source there. The output grid is 10 × 10.',
    W: 560, H: 280,
    params: [
      { k: 'mode', label: 'Method', type: 'select', v: 'fwd', opts: [['fwd', 'Forward mapping'], ['inv', 'Inverse mapping (what OpenCV does)']] },
      { k: 'sc', label: 'Scale', type: 'range', min: 0.8, max: 1.7, step: 0.05, v: 1.6 },
      { k: 'ang', label: 'Rotation (degrees)', type: 'range', min: -45, max: 45, step: 5, v: 15 }
    ],
    tips: [
      { t: 'Forward mapping at scale 1.6. 36 source pixels cannot cover 100 output pixels, so dark holes appear.', set: { mode: 'fwd', sc: 1.6, ang: 15 }, play: true },
      { t: 'Inverse mapping with the same values. Every output pixel looks back into the source, so there are no holes.', set: { mode: 'inv', sc: 1.6, ang: 15 }, play: true }
    ],
    startAtZero: true,
    steps: z => (z.p.mode === 'fwd' ? 6 : 10),
    speed: () => 600,
    draw(z) {
      const { g, p, step } = z;
      const a = p.ang * Math.PI / 180, c = Math.cos(a) * p.sc, sn = Math.sin(a) * p.sc;
      const ctr = 2.5, oc = 4.5;
      const fw = (x, y) => [c * (x - ctr) - sn * (y - ctr) + oc, sn * (x - ctr) + c * (y - ctr) + oc];
      const bw = (X, Y) => { const u = X - oc, v = Y - oc, d = p.sc * p.sc; return [(c * u + sn * v) / d + ctr, (-sn * u + c * v) / d + ctr]; };
      const cs = 22, SX = 14, SY = 40, cd = 22, DX = 300, DY = 40;
      T(g, 'source 6 × 6', SX, 26, { b: true, s: 12, c: z.col.ink });
      T(g, 'output 10 × 10', DX, 26, { b: true, s: 12, c: z.col.ink });
      for (let y = 0; y < 6; y++) for (let x = 0; x < 6; x++) D.rect(g, SX + x * cs, SY + y * cs, cs, cs, { fill: grey(SRC6[y][x]), stroke: z.col.line, w: 0.5 });
      const out = Array.from({ length: 10 }, () => new Array(10).fill(null));
      let cur = null;
      if (p.mode === 'fwd') {
        for (let y = 0; y < Math.min(step, 6); y++) for (let x = 0; x < 6; x++) { const [X, Y] = fw(x, y), xi = Math.round(X), yi = Math.round(Y); if (xi >= 0 && xi < 10 && yi >= 0 && yi < 10) out[yi][xi] = SRC6[y][x]; }
        if (step >= 1 && step <= 6) { cur = step - 1; D.rect(g, SX - 1, SY + cur * cs, 6 * cs + 2, cs, { stroke: z.col.orange, w: 2.5 }); }
      } else {
        for (let Y = 0; Y < Math.min(step, 10); Y++) for (let X = 0; X < 10; X++) { const [x, y] = bw(X, Y), xi = Math.round(x), yi = Math.round(y); out[Y][X] = xi >= 0 && xi < 6 && yi >= 0 && yi < 6 ? SRC6[yi][xi] : -1; }
        if (step >= 1 && step <= 10) { cur = step - 1; D.rect(g, DX - 1, DY + cur * cd, 10 * cd + 2, cd, { stroke: z.col.orange, w: 2.5 }); for (let X = 0; X < 10; X += 3) { const [x, y] = bw(X, cur); if (x > -0.5 && x < 5.5 && y > -0.5 && y < 5.5) { D.circle(g, SX + (x + 0.5) * cs, SY + (y + 0.5) * cs, 3.5, { fill: z.col.orange }); } } }
      }
      let holes = 0, inside = 0;
      for (let Y = 0; Y < 10; Y++) for (let X = 0; X < 10; X++) {
        const v = out[Y][X];
        const [x, y] = bw(X, Y), ins = x > -0.5 && x < 5.5 && y > -0.5 && y < 5.5;
        if (ins) inside++;
        const filled = v !== null && v >= 0;
        if (ins && !filled && (p.mode === 'fwd' ? step >= 6 : false)) holes++;
        D.rect(g, DX + X * cd, DY + Y * cd, cd, cd, { fill: filled ? grey(v) : (v === -1 ? z.col.surf : (ins && p.mode === 'fwd' && step >= 6 ? z.col.red : z.col.bg)), stroke: z.col.line, w: 0.5 });
      }
      D.text(g, p.mode === 'fwd' ? (step >= 6 ? `holes (red): ${holes} of ${inside} pixels inside the shape` : 'pushing source rows forward') : 'pulling each output row from the source', SX, SY + 6 * cs + 26, { s: 12, b: true, c: holes ? z.col.red : z.col.ink });
      D.text(g, p.mode === 'fwd' ? 'x\' = round(M x)' : 'x = M⁻¹ x\', then read the source there', SX, SY + 6 * cs + 48, { s: 12, mono: true, c: z.col.ink2 });
      const msg = step === 0 ? 'Press Step to warp the picture.' : p.mode === 'fwd' ? (step < 6 ? `Source row ${cur} is pushed to the output. Each pixel lands on one rounded spot.` : holes ? 'Some output pixels were never hit. Those are holes, because the picture got bigger.' : 'At this scale every output pixel happened to be hit, but that is luck, not a rule.') : (step < 10 ? `Output row ${cur} asks the inverse matrix where each pixel came from, shown as orange dots on the source.` : 'Every output pixel got a value, so there are no holes. The pale cells fell outside the source.');
      return `<b>${msg}</b><br>cv2.warpAffine and cv2.warpPerspective always work backwards with the inverse matrix, and then interpolate between source pixels.`;
    }
  });

  const cubicW = (t, A) => { const x = Math.abs(t); return x <= 1 ? (A + 2) * x ** 3 - (A + 3) * x ** 2 + 1 : x < 2 ? A * x ** 3 - 5 * A * x ** 2 + 8 * A * x - 4 * A : 0; };
  def('geo-interp', {
    title: 'Nearest, bilinear and bicubic: reading between samples',
    sub: 'Six source pixels in a row are stretched four times. Each new sample sits between source pixels and is a weighted mix of its neighbours: 1 for nearest, 2 for linear, 4 for cubic.',
    W: 560, H: 280,
    params: [
      { k: 'm', label: 'Method', type: 'select', v: 'lin', opts: [['near', 'Nearest (INTER_NEAREST)'], ['lin', 'Linear (INTER_LINEAR)'], ['cub', 'Cubic (INTER_CUBIC, a = −0.75)']] },
      { k: 'v', label: 'Six pixel values', type: 'text', v: '40 40 200 200 90 60' }
    ],
    tips: [
      { t: 'Nearest: the curve is a staircase. Blocky, but it never invents a value that was not there.', set: { m: 'near' }, play: true },
      { t: 'Linear: straight ramps between pixels. Smooth enough for most work and the OpenCV default.', set: { m: 'lin' }, play: true },
      { t: 'Cubic: smoother, and near the jump it overshoots above 200 and below 40. That ringing shows up as halos on edges.', set: { m: 'cub' }, play: true }
    ],
    startAtZero: true,
    steps: () => 21,
    speed: () => 350,
    draw(z) {
      const { g, p, step } = z;
      let v = nums(p.v, [40, 40, 200, 200, 90, 60]).slice(0, 6).map(a => clamp(a));
      while (v.length < 6) v.push(v[v.length - 1] || 0);
      const at = i => v[clamp(i, 0, 5)];
      const val = x => {
        if (p.m === 'near') return at(Math.round(x));
        const i = Math.floor(x), t = x - i;
        if (p.m === 'lin') return at(i) * (1 - t) + at(i + 1) * t;
        let sm = 0; for (let k = -1; k <= 2; k++) sm += at(i + k) * cubicW(t - k, -0.75); return sm;
      };
      const X0 = 50, Y0 = 30, PW = 470, PH = 170, sx = x => X0 + x / 5 * PW, sy = y => Y0 + PH - (y + 30) / 300 * PH;
      D.rect(g, X0, Y0, PW, PH, { fill: z.col.bg, stroke: z.col.line });
      [0, 100, 200].forEach(y => { D.line(g, X0, sy(y), X0 + PW, sy(y), z.col.line, 0.6, [3, 3]); T(g, String(y), X0 - 6, sy(y) + 4, { a: 'right', s: 10.5, c: z.col.ink2 }); });
      T(g, '255', X0 - 6, sy(255) + 4, { a: 'right', s: 10.5, c: z.col.ink2 });
      D.line(g, X0, sy(255), X0 + PW, sy(255), z.col.red, 0.8, [2, 3]);
      v.forEach((a, i) => { D.circle(g, sx(i), sy(a), 5.5, { fill: z.col.cv }); T(g, String(a), sx(i), sy(a) - 10, { a: 'center', s: 10.5, b: true, c: z.col.cv }); });
      const N = 21, xs = Array.from({ length: N }, (_, k) => k * 5 / 20);
      g.save(); g.strokeStyle = z.col.orange; g.lineWidth = 2; g.beginPath();
      for (let k = 0; k < Math.min(step, N); k++) { const X = sx(xs[k]), Y = sy(val(xs[k])); if (k === 0) g.moveTo(X, Y); else g.lineTo(X, Y); }
      g.stroke(); g.restore();
      for (let k = 0; k < Math.min(step, N); k++) D.circle(g, sx(xs[k]), sy(val(xs[k])), 3, { fill: z.col.orange });
      if (step >= 1) {
        const x = xs[step - 1], i = Math.floor(x), t = x - i;
        let ws = [];
        if (p.m === 'near') ws = [[Math.round(x), 1]];
        else if (p.m === 'lin') ws = [[i, 1 - t], [i + 1, t]];
        else ws = [-1, 0, 1, 2].map(k => [i + k, cubicW(t - k, -0.75)]);
        ws.filter(([j]) => j >= 0 && j <= 5).forEach(([j, w]) => { if (Math.abs(w) > 1e-9) D.line(g, sx(x), sy(val(x)), sx(j), sy(at(j)), w < 0 ? z.col.red : z.col.green, 1 + 2.5 * Math.abs(w)); });
        D.line(g, sx(x), Y0, sx(x), Y0 + PH, z.col.orange, 1, [4, 3]);
        const wtxt = ws.map(([j, w]) => `w${clamp(j, 0, 5)} = ${f(w, 3)}`).join('   ');
        T(g, `x = ${f(x, 2)}:  ${wtxt}`, X0, Y0 + PH + 24, { s: 11.5, mono: true, c: z.col.ink });
        T(g, `value = ${f(val(x), 1)}`, X0, Y0 + PH + 44, { s: 12, mono: true, b: true, c: z.col.orange });
      }
      const all = xs.map(val), lo = Math.min(...all), hi = Math.max(...all);
      if (step >= N) T(g, `range of new values: ${f(lo, 1)} to ${f(hi, 1)}`, X0 + PW, Y0 + PH + 44, { a: 'right', s: 11.5, mono: true, c: hi > Math.max(...v) + 0.5 || lo < Math.min(...v) - 0.5 ? z.col.red : z.col.ink2 });
      const msg = step === 0 ? 'Press Step to make new samples between the source pixels.' : step < N ? (p.m === 'near' ? 'Nearest copies the closest source pixel, so its one weight is 1.' : p.m === 'lin' ? 'Linear mixes the two neighbours, the closer one weighing more.' : 'Cubic mixes four neighbours. The outer two can get small negative weights (red lines).') : 'The orange curve is the stretched row. Compare its shape for the three methods.';
      return `<b>${msg}</b><br>Weights always add up to 1, so flat areas stay flat. For shrinking, use cv2.INTER_AREA, which averages the pixels that fall into each new one.`;
    }
  });

  const PYR0 = (() => { const n = 32, o = []; for (let y = 0; y < n; y++) { const r = []; for (let x = 0; x < n; x++) { const d = Math.hypot(x - 16, y - 16); r.push(clamp(Math.round(128 + 110 * Math.cos(d * d / 24)))); } o.push(r); } return o; })();
  const K5 = [1, 4, 6, 4, 1].map(a => a / 16);
  const pyrDown = (img, blur) => {
    const H = img.length, W = img[0].length;
    let b = img;
    if (blur) { const t = img.map((r, y) => r.map((_, x) => K5.reduce((s2, k, i) => s2 + k * r[clamp(x + i - 2, 0, W - 1)], 0))); b = t.map((r, y) => r.map((_, x) => K5.reduce((s2, k, i) => s2 + k * t[clamp(y + i - 2, 0, H - 1)][x], 0))); }
    const o = []; for (let y = 0; y < H; y += 2) { const r = []; for (let x = 0; x < W; x += 2) r.push(b[y][x]); o.push(r); } return o;
  };
  def('geo-pyramid', {
    title: 'An image pyramid: blur, then keep every second pixel',
    sub: 'Each level is half as wide as the one before. Blurring first removes detail too fine for the smaller grid. Skip the blur and fine rings turn into false patterns (aliasing).',
    W: 560, H: 250,
    params: [
      { k: 'blur', label: 'Blur with [1 4 6 4 1] ÷ 16 before dropping pixels', type: 'check', v: true },
      { k: 'lap', label: 'Show the Laplacian pyramid (detail lost at each level)', type: 'check', v: false }
    ],
    tips: [
      { t: 'Play with the blur on. The rings fade smoothly to grey as the levels shrink, because fine rings cannot be shown on a coarse grid.', set: { blur: true, lap: false }, play: true },
      { t: 'Turn the blur off. The outer rings come back as wrong, coarse patterns at levels 2 and 3. That is aliasing, the same moiré you see on striped shirts on TV.', set: { blur: false, lap: false }, play: true },
      { t: 'Show the Laplacian pyramid. Each level keeps only the detail that the next smaller level lost.', set: { blur: true, lap: true }, play: true }
    ],
    startAtZero: true,
    steps: () => 3,
    speed: () => 1000,
    draw(z) {
      const { g, p, step } = z;
      const G = [PYR0]; for (let i = 0; i < 3; i++) G.push(pyrDown(G[i], p.blur));
      const up = small => { const H = small.length * 2, W = small[0].length * 2; return Array.from({ length: H }, (_, y) => Array.from({ length: W }, (_, x) => small[Math.min(small.length - 1, y >> 1)][Math.min(small[0].length - 1, x >> 1)])); };
      const show = i => (p.lap && i < 3 && i < step ? G[i].map((r, y) => r.map((v, x) => clamp(128 + 2 * (v - up(G[i + 1])[y][x])))) : G[i]);
      const sizes = [160, 160, 160, 160];
      const xs = [14, 190, 316, 412];
      for (let i = 0; i <= Math.min(step, 3); i++) {
        const img = show(i), n = img.length, cell = (i === 0 ? 160 : [0, 112, 80, 64][i]) / n;
        D.image(g, img.map(r => r.map(v => Math.round(v))), xs[i], 40, cell);
        D.rect(g, xs[i], 40, n * cell, n * cell, { stroke: z.col.line });
        T(g, `${p.lap && i < 3 && i < step ? 'L' : 'G'}${i}: ${n} × ${n}`, xs[i], 30, { s: 12, b: true, c: z.col.ink });
      }
      void sizes;
      for (let i = 1; i <= Math.min(step, 3); i++) D.arrow(g, xs[i] - 22, 90, xs[i] - 6, 90, z.col.orange, 2);
      T(g, p.blur ? 'each arrow: blur with [1 4 6 4 1] ÷ 16, then drop every second row and column' : 'each arrow: drop every second row and column, no blur', 14, 226, { s: 11.5, c: p.blur ? z.col.ink2 : z.col.red });
      const msg = step === 0 ? 'Press Step to build the next, smaller level.' : p.lap ? `L${step - 1} is G${step - 1} minus the enlarged G${step}, the detail that level ${step} cannot hold (grey is zero).` : p.blur ? `Level ${step} is half the size. The fine outer rings are blurred away before they can cause trouble.` : `Level ${step} is half the size, but the outer rings were too fine for it and turned into false patterns.`;
      return `<b>${msg}</b><br>cv2.pyrDown halves an image with exactly this blur, cv2.pyrUp doubles it. Keeping the Laplacian levels lets you rebuild the original exactly.`;
    }
  });
  /* ------------------------------------------------------------------ 3.1 homography, RANSAC and stitching */
  /* solve A x = b by Gaussian elimination with partial pivoting */
  function solve(A, b) {
    const n = b.length, M = A.map((r, i) => [...r, b[i]]);
    for (let c = 0; c < n; c++) {
      let piv = c; for (let r = c + 1; r < n; r++) if (Math.abs(M[r][c]) > Math.abs(M[piv][c])) piv = r;
      if (Math.abs(M[piv][c]) < 1e-12) return null;
      [M[c], M[piv]] = [M[piv], M[c]];
      for (let r = 0; r < n; r++) if (r !== c) { const k = M[r][c] / M[c][c]; for (let j = c; j <= n; j++) M[r][j] -= k * M[c][j]; }
    }
    return M.map((r, i) => r[n] / r[i]);
  }
  /* the 8 x 8 DLT system with h33 = 1, from 4 pairs (x, y) -> (u, v) */
  function dlt4(src, dst) {
    const A = [], b = [];
    for (let i = 0; i < 4; i++) {
      const [x, y] = src[i], [u, v] = dst[i];
      A.push([x, y, 1, 0, 0, 0, -u * x, -u * y]); b.push(u);
      A.push([0, 0, 0, x, y, 1, -v * x, -v * y]); b.push(v);
    }
    const h = solve(A, b);
    return { A, b, H: h ? [[h[0], h[1], h[2]], [h[3], h[4], h[5]], [h[6], h[7], 1]] : null };
  }
  const QUADS = {
    tilt: [[60, 40], [210, 70], [200, 200], [50, 230]],
    side: [[40, 60], [230, 20], [230, 250], [40, 210]],
    flat: [[40, 40], [220, 40], [220, 220], [40, 220]],
    twist: [[120, 30], [230, 130], [130, 240], [20, 140]]
  };
  def('geo-homog', {
    title: 'A homography from 4 point pairs (DLT)',
    sub: 'The flat poster on the left is seen in the photo on the right as a four sided shape. Each corner pair gives two equations, so four pairs fix the 8 unknowns of H. Click the right picture to move the nearest corner.',
    W: 560, H: 290,
    params: [
      { k: 'q', label: 'Photo view', type: 'select', v: 'tilt', opts: [['tilt', 'Tilted, from the left'], ['side', 'Seen from the side'], ['flat', 'Straight on'], ['twist', 'Turned 45 degrees']] },
      { k: 'ans', label: 'Show the solved H', type: 'check', v: false, reveal: true }
    ],
    tips: [
      { t: 'Play it. Step 2 builds 8 equations, step 3 solves them, step 4 maps the whole grid with H.', set: { q: 'tilt' }, play: true },
      { t: 'Straight on: H is just a scale and a shift. Its bottom row is [0, 0, 1], so it is affine.', set: { q: 'flat', ans: true }, play: true },
      { t: 'Seen from the side: the bottom row of H is no longer zero. That perspective part makes the far edge shorter.', set: { q: 'side', ans: true }, play: true }
    ],
    init(z) { z.state.quad = null; },
    change(z, k) { if (k === 'q') z.state.quad = null; },
    click(z, x, y, kind) {
      const q = z.state.quad || QUADS[z.p.q].map(c => c.slice());
      const X = x - 300, Y = y - 20;
      if (kind === 'down') { let best = 0, bd = 1e9; q.forEach((c, i) => { const d = Math.hypot(c[0] - X, c[1] - Y); if (d < bd) { bd = d; best = i; } }); z.state.drag = best; }
      if (z.state.drag !== undefined && X >= 0 && X <= 250 && Y >= 0 && Y <= 260) q[z.state.drag] = [X, Y];
      z.state.quad = q;
    },
    startAtZero: true,
    steps: () => 5,
    draw(z) {
      const { g, p, step } = z;
      const src = [[0, 0], [1, 0], [1, 1], [0, 1]];
      const dst = (z.state.quad || QUADS[p.q]).map(c => c.slice());
      const { H } = dlt4(src, dst);
      const LX = 20, LY = 40, LS = 200;
      T(g, 'poster (u, v from 0 to 1)', LX, 26, { b: true, s: 12, c: z.col.ink });
      T(g, 'photo (pixels)', 300, 14, { b: true, s: 12, c: z.col.ink });
      D.rect(g, LX, LY, LS, LS, { fill: z.col.bg, stroke: z.col.ink2 });
      D.rect(g, 300, 20, 250, 260, { stroke: z.col.line });
      const cols = [z.col.red, z.col.orange, z.col.green, z.col.purple];
      for (let i = 1; i < 6; i++) { D.line(g, LX + i * LS / 6, LY, LX + i * LS / 6, LY + LS, z.col.line, 0.8); D.line(g, LX, LY + i * LS / 6, LX + LS, LY + i * LS / 6, z.col.line, 0.8); }
      D.circle(g, LX + 0.62 * LS, LY + 0.35 * LS, 6, { fill: z.col.cv });
      src.forEach((c, i) => D.circle(g, LX + c[0] * LS, LY + c[1] * LS, 6, { fill: cols[i] }));
      g.save(); g.beginPath(); dst.forEach((c, i) => (i ? g.lineTo(300 + c[0], 20 + c[1]) : g.moveTo(300 + c[0], 20 + c[1]))); g.closePath(); g.strokeStyle = z.col.ink2; g.lineWidth = 1.5; g.stroke(); g.restore();
      if (step >= 1) dst.forEach((c, i) => { D.circle(g, 300 + c[0], 20 + c[1], 6, { fill: cols[i] }); D.line(g, LX + src[i][0] * LS, LY + src[i][1] * LS, 300 + c[0], 20 + c[1], cols[i], 1, [3, 4]); });
      if (step >= 4 && H) {
        for (let i = 0; i <= 6; i++) {
          const a = [], b2 = [];
          for (let j = 0; j <= 20; j++) { const t = j / 20; a.push(app3(H, i / 6, t)); b2.push(app3(H, t, i / 6)); }
          [a, b2].forEach(ln => { g.save(); g.beginPath(); ln.forEach((o, k) => (k ? g.lineTo(300 + o[0], 20 + o[1]) : g.moveTo(300 + o[0], 20 + o[1]))); g.strokeStyle = 'rgba(14,116,144,.55)'; g.lineWidth = 1; g.stroke(); g.restore(); });
        }
      }
      if (step >= 5 && H) { const o = app3(H, 0.62, 0.35); D.circle(g, 300 + o[0], 20 + o[1], 6, { fill: z.col.cv }); D.line(g, LX + 0.62 * LS, LY + 0.35 * LS, 300 + o[0], 20 + o[1], z.col.cv, 1.5); }
      const by = LY + LS + 20;
      if (step === 2) T(g, '8 equations: 2 per pair, 8 unknowns (h33 = 1)', LX, by, { s: 11.5, mono: true, c: z.col.ink });
      if (step >= 3 && H) {
        if (p.ans) H.forEach((r, i) => T(g, `[ ${r.map(v => (Math.abs(v) < 1e-9 ? 0 : v).toFixed(i === 2 ? 4 : 1).padStart(8)).join(' ')} ]`, LX, by - 6 + i * 15, { s: 10.5, mono: true, c: i === 2 ? z.col.red : z.col.ink }));
        else T(g, 'H is solved. Tick Show the solved H.', LX, by, { s: 11.5, c: z.col.ink2 });
      }
      if (!H) T(g, 'three corners lie on one line: no homography', LX, by + 30, { s: 11.5, b: true, c: z.col.red });
      const msg = ['Press Step to find the homography from the four corners.', 'Each coloured corner of the poster is matched with the same corner in the photo. That gives four point pairs.', 'Each pair gives two equations, one for u and one for v. Four pairs give eight equations for the eight unknown numbers of H.', 'Solving the eight equations gives H. Its bottom row holds the perspective part.', 'H now maps every point of the poster. The grid lines stay straight, but parallel lines can meet.', 'Any other poster point, like the blue dot, lands exactly where H sends it. This is how a scanner app flattens a page.'][step];
      return `<b>${msg}</b><br>[u, v, 1] ∝ H [x, y, 1]. cv2.getPerspectiveTransform solves exactly 4 pairs. cv2.findHomography takes many pairs and can use RANSAC.`;
    }
  });

  function ransacData(p) {
    const R = CVZ.rng(p.seed), n = 30, pts = [];
    const no = Math.round(n * p.e);
    for (let i = 0; i < n - no; i++) { const x = 10 + R() * 220; pts.push([x, 0.45 * x + 50 + CVZ.gauss(R) * 4, 1]); }
    for (let i = 0; i < no; i++) pts.push([10 + R() * 220, 10 + R() * 200, 0]);
    const runs = [];
    let best = null;
    for (let it = 0; it < p.N; it++) {
      const i = Math.floor(R() * n); let j = Math.floor(R() * n); if (j === i) j = (j + 1) % n;
      const [x1, y1] = pts[i], [x2, y2] = pts[j];
      const a = y1 - y2, b = x2 - x1, c = x1 * y2 - x2 * y1, L = Math.hypot(a, b) || 1;
      const inl = pts.map(q => Math.abs(a * q[0] + b * q[1] + c) / L < p.thr);
      const cnt = inl.filter(Boolean).length;
      if (!best || cnt > best.cnt) best = { a, b, c, cnt, inl, it };
      runs.push({ i, j, a, b, c, cnt, inl, best: { ...best } });
    }
    let fit = null;
    if (best) {
      const P = pts.filter((q, k) => best.inl[k]), m = P.length;
      const sx = P.reduce((s2, q) => s2 + q[0], 0), sy = P.reduce((s2, q) => s2 + q[1], 0), sxx = P.reduce((s2, q) => s2 + q[0] * q[0], 0), sxy = P.reduce((s2, q) => s2 + q[0] * q[1], 0);
      const sl = (m * sxy - sx * sy) / (m * sxx - sx * sx || 1); fit = { sl, ic: (sy - sl * sx) / m };
    }
    const all = (() => { const m = n, sx = pts.reduce((s2, q) => s2 + q[0], 0), sy = pts.reduce((s2, q) => s2 + q[1], 0), sxx = pts.reduce((s2, q) => s2 + q[0] * q[0], 0), sxy = pts.reduce((s2, q) => s2 + q[0] * q[1], 0); const sl = (m * sxy - sx * sy) / (m * sxx - sx * sx || 1); return { sl, ic: (sy - sl * sx) / m }; })();
    return { pts, runs, fit, all };
  }
  def('geo-ransac', {
    title: 'RANSAC: guess from two points, count who agrees, keep the best',
    sub: 'Thirty points, some on a line and some outliers. Each round picks two points at random, draws the line through them and counts the points within the threshold. Least squares on all points is pulled away by the outliers.',
    W: 560, H: 290,
    params: [
      { k: 'e', label: 'Share of outliers e', type: 'range', min: 0, max: 0.7, step: 0.05, v: 0.4 },
      { k: 'thr', label: 'Inlier threshold (pixels)', type: 'range', min: 2, max: 30, v: 8 },
      { k: 'N', label: 'Rounds N', type: 'range', min: 1, max: 30, v: 12 },
      { k: 'seed', label: 'Random seed', type: 'range', min: 1, max: 50, v: 7 }
    ],
    tips: [
      { t: 'Play with 40% outliers. Most rounds pick at least one outlier and find few friends. The best round wins.', set: { e: 0.4, N: 12, thr: 8 }, play: true },
      { t: 'Raise the outliers to 70% and use only 3 rounds. Now RANSAC often never draws two good points, and fails.', set: { e: 0.7, N: 3 }, play: true },
      { t: 'Set the threshold to 30. Outliers near the line now count as inliers, so the final line is less accurate.', set: { e: 0.4, N: 12, thr: 30 }, play: true }
    ],
    startAtZero: true,
    steps: z => z.p.N + 1,
    speed: () => 650,
    draw(z) {
      const { g, p, step } = z;
      const Dt = ransacData(p), X0 = 14, Y0 = 20, W = 250, H = 250;
      D.rect(g, X0, Y0, W, H, { fill: z.col.bg, stroke: z.col.line });
      const P = q => [X0 + q[0], Y0 + H - q[1]];
      const clipLine = (a, b, c, col, w, dash) => { g.save(); g.beginPath(); g.rect(X0, Y0, W, H); g.clip(); if (Math.abs(b) > 1e-9) { const y1 = -(a * 0 + c) / b, y2 = -(a * 250 + c) / b; D.line(g, ...P([0, y1]), ...P([250, y2]), col, w, dash); } else { const x = -c / a; D.line(g, ...P([x, 0]), ...P([x, 260]), col, w, dash); } g.restore(); };
      const r = step >= 1 && step <= p.N ? Dt.runs[step - 1] : null, fin = step > p.N;
      const inl = fin ? Dt.runs[p.N - 1].best.inl : r ? r.inl : null;
      Dt.pts.forEach((q, k) => D.circle(g, ...P(q), r && (k === r.i || k === r.j) ? 6 : 4, { fill: inl ? (inl[k] ? z.col.green : z.col.ink2) : z.col.cv, stroke: r && (k === r.i || k === r.j) ? z.col.red : null, w: 2.5 }));
      if (r) { clipLine(r.a, r.b, r.c, z.col.orange, 2); clipLine(r.best.a, r.best.b, r.best.c, z.col.green, 1.5, [5, 4]); }
      if (fin) { clipLine(-Dt.all.sl, 1, -Dt.all.ic, z.col.red, 1.5, [4, 4]); if (Dt.fit) clipLine(-Dt.fit.sl, 1, -Dt.fit.ic, z.col.green, 2.5); }
      const RX = 285;
      T(g, 'round  inliers  best so far', RX, 26, { s: 11.5, mono: true, b: true, c: z.col.ink });
      const shown = Dt.runs.slice(0, Math.min(step, p.N)), from = Math.max(0, shown.length - 9);
      shown.slice(from).forEach((o, k) => T(g, `${String(from + k + 1).padStart(4)}   ${String(o.cnt).padStart(5)}   ${String(o.best.cnt).padStart(8)}${o.best.it === from + k ? '  new best' : ''}`, RX, 48 + k * 20, { s: 11.5, mono: true, c: o.best.it === from + k ? z.col.green : z.col.ink }));
      const trueIn = Dt.pts.filter(q => q[2]).length;
      T(g, `points on the true line: ${trueIn} of 30`, RX, 240, { s: 11.5, c: z.col.ink2 });
      if (fin) T(g, `final fit on ${Dt.runs[p.N - 1].best.cnt} inliers (green)`, RX, 262, { s: 11.5, b: true, c: z.col.green });
      const msg = step === 0 ? 'Press Step to run one round of RANSAC at a time.' : r ? (r.best.it === step - 1 ? `Round ${step} picked the two red ringed points and found ${r.cnt} points that agree, the best so far.` : `Round ${step} found only ${r.cnt} points that agree, fewer than the best of ${r.best.cnt}, so it is forgotten.`) : 'The best round\'s inliers are fitted again with least squares (green). The red dashed line is least squares on all points, pulled away by outliers.';
      return `<b>${msg}</b><br>RANSAC = random sample consensus (Fischler and Bolles, 1981). It never needs to know which points are outliers. It only needs one lucky sample with no outliers in it.`;
    }
  });

  def('geo-ransacn', {
    title: 'How many RANSAC rounds are enough?',
    sub: 'Build the formula one piece at a time. e is the share of outliers, s the points per sample, p the confidence you want that at least one sample is clean.',
    W: 560, H: 270,
    params: [
      { k: 's', label: 'Points per sample s', type: 'select', v: 4, num: true, opts: [[2, '2 (a line)'], [3, '3 (an affine map)'], [4, '4 (a homography)'], [7, '7 (fundamental matrix, 7 point)'], [8, '8 (fundamental matrix, 8 point)']] },
      { k: 'e', label: 'Outlier share e', type: 'range', min: 0.05, max: 0.8, step: 0.05, v: 0.5 },
      { k: 'p', label: 'Confidence p', type: 'select', v: 0.99, num: true, opts: [[0.9, '0.90'], [0.95, '0.95'], [0.99, '0.99'], [0.999, '0.999']] },
      { k: 'ans', label: 'Show N', type: 'check', v: false, reveal: true }
    ],
    tips: [
      { t: 'A homography (s = 4) with half the matches wrong needs about 72 rounds for 99% confidence. Work it out, then tick Show N.', set: { s: 4, e: 0.5, p: 0.99 }, play: true },
      { t: 'Switch to s = 8 with the same e. The rounds jump to over a thousand. Small samples are why minimal solvers matter.', set: { s: 8, e: 0.5, p: 0.99, ans: true }, play: true },
      { t: 'Back to s = 4, outliers at 20%. Only 9 rounds. Good matches (ratio test first) make RANSAC fast.', set: { s: 4, e: 0.2, p: 0.99, ans: true }, play: true }
    ],
    startAtZero: true,
    steps: () => 5,
    draw(z) {
      const { g, p, step } = z;
      const N = x => Math.ceil(Math.log(1 - p.p) / Math.log(1 - (1 - x) ** p.s));
      const good = 1 - p.e, all = good ** p.s, fail = 1 - all, Nv = N(p.e);
      const lines = [
        [`one point is an inlier:      1 − e = ${f(good, 3)}`, 1],
        [`all ${p.s} points are inliers:  (1 − e)^${p.s} = ${f(all, 4)}`, 2],
        [`one sample is spoiled:       1 − (1 − e)^${p.s} = ${f(fail, 4)}`, 3],
        [`all N samples are spoiled:   (${f(fail, 4)})^N = 1 − p = ${f(1 - p.p, 3)}`, 4],
        [p.ans ? `N = log(1 − p) ÷ log(1 − (1 − e)^s) = ${Nv}` : 'N = log(1 − p) ÷ log(1 − (1 − e)^s) = ?', 5]
      ];
      lines.forEach(([t2, k], i) => { if (step >= k) T(g, t2, 14, 26 + i * 22, { s: 12, mono: true, b: k === 5, c: k === 5 ? z.col.red : z.col.ink }); });
      const X = 60, Y = 140, Wd = 470, Ht = 100;
      const ymax = Math.log10(5000);
      D.rect(g, X, Y, Wd, Ht, { fill: z.col.bg, stroke: z.col.line });
      [1, 10, 100, 1000].forEach(v => { const y = Y + Ht - Math.log10(v) / ymax * Ht; D.line(g, X, y, X + Wd, y, z.col.line, 0.6, [3, 3]); T(g, String(v), X - 6, y + 4, { a: 'right', s: 10.5, c: z.col.ink2 }); });
      [0, 0.2, 0.4, 0.6, 0.8].forEach(v => T(g, String(v), X + v / 0.8 * Wd, Y + Ht + 14, { a: 'center', s: 10.5, c: z.col.ink2 }));
      T(g, 'outlier share e', X + Wd, Y + Ht + 28, { a: 'right', s: 11, c: z.col.ink2 });
      T(g, 'N (log scale)', X, Y - 6, { s: 11, c: z.col.ink2 });
      if (step >= 5) {
        g.save(); g.beginPath(); g.rect(X, Y, Wd, Ht); g.clip(); g.strokeStyle = z.col.orange; g.lineWidth = 2; g.beginPath();
        for (let i = 1; i <= 80; i++) { const e = i / 100, y = Y + Ht - Math.log10(Math.max(1, N(e))) / ymax * Ht; if (i === 1) g.moveTo(X + e / 0.8 * Wd, y); else g.lineTo(X + e / 0.8 * Wd, y); }
        g.stroke(); g.restore();
        if (p.ans) D.circle(g, X + p.e / 0.8 * Wd, Y + Ht - Math.min(1, Math.log10(Math.max(1, Nv)) / ymax) * Ht, 5, { fill: z.col.red });
      }
      const msg = ['Press Step to build the formula.', 'A point picked at random is good with chance 1 − e.', `A sample needs all ${p.s} points good, so the chances multiply: (1 − e)^${p.s}.`, 'So a sample is spoiled by at least one outlier with chance 1 − (1 − e)^s.', 'RANSAC fails only if every one of N samples is spoiled. We want that chance to be at most 1 − p.', p.ans ? `Taking logs gives N = ${Nv} rounds. The orange curve shows N for every e.` : 'Taking logs of both sides gives N. Work it out, then tick Show N.'][step];
      return `<b>${msg}</b><br>The curve explodes as e grows and as s grows, which is why a good matcher before RANSAC and a small sample size both pay off.`;
    }
  });

  const PAN = CVZ.sceneRGB(96, 40);
  def('geo-stitch', {
    title: 'Stitching two photos into a panorama',
    sub: 'Two photos overlap. Find features, match them, let RANSAC keep the matches that agree on one motion, warp photo B onto photo A, then hide the seam.',
    W: 560, H: 284,
    params: [
      { k: 'exp', label: 'Photo B is brighter by', type: 'range', min: 0, max: 60, v: 35 },
      { k: 'blend', label: 'Seam', type: 'select', v: 'feather', opts: [['none', 'Hard cut'], ['feather', 'Feather (fade across the overlap)']] }
    ],
    tips: [
      { t: 'Play it with feathering. Wrong matches (red) are thrown out by RANSAC, and the fade hides the brightness step.', set: { blend: 'feather', exp: 35 }, play: true },
      { t: 'Use a hard cut. The exposure difference shows as a sharp line down the sky. Real stitchers also correct exposure and blend many frequency bands.', set: { blend: 'none', exp: 35 }, play: true }
    ],
    startAtZero: true,
    steps: () => 5,
    speed: () => 1100,
    draw(z) {
      const { g, p, step } = z;
      const A0 = 0, B0 = 40, Wc = 56, Hh = 40, cell = 4.2, dy = 0;
      const crop = (x0, add) => PAN.map(r => r.slice(x0, x0 + Wc).map(c => c.map(v => clamp(v + add))));
      const A = crop(A0, 0), B = crop(B0, p.exp);
      const AX = 14, BX = 300, Y = 30;
      const feats = [[44, 8], [48, 20], [52, 30], [46, 34], [50, 12], [54, 24], [42, 26]];
      const wrong = [[45, 15, 10, 30], [51, 6, 5, 34]];
      if (step < 4) {
        D.image(g, A, AX, Y, cell); D.image(g, B, BX, Y, cell);
        T(g, 'photo A', AX, 22, { b: true, s: 12, c: z.col.ink }); T(g, 'photo B', BX, 22, { b: true, s: 12, c: z.col.ink });
        if (step >= 1) { feats.forEach(([x, y]) => { D.circle(g, AX + x * cell, Y + y * cell, 4, { stroke: '#ffeb3b', w: 2 }); D.circle(g, BX + (x - B0) * cell, Y + y * cell, 4, { stroke: '#ffeb3b', w: 2 }); }); wrong.forEach(([x, y, x2, y2]) => { D.circle(g, AX + x * cell, Y + y * cell, 4, { stroke: '#ffeb3b', w: 2 }); D.circle(g, BX + x2 * cell, Y + y2 * cell, 4, { stroke: '#ffeb3b', w: 2 }); }); }
        if (step >= 2) {
          feats.forEach(([x, y]) => D.line(g, AX + x * cell, Y + y * cell, BX + (x - B0) * cell, Y + y * cell, step >= 3 ? z.col.green : z.col.cv, 1.5));
          wrong.forEach(([x, y, x2, y2]) => D.line(g, AX + x * cell, Y + y * cell, BX + x2 * cell, Y + y2 * cell, step >= 3 ? z.col.red : z.col.cv, 1.5, step >= 3 ? [4, 3] : null));
        }
        if (step >= 3) T(g, `RANSAC: ${feats.length} inliers agree on a shift of ${B0} pixels, ${wrong.length} outliers rejected`, AX, Y + Hh * cell + 22, { s: 11.5, b: true, c: z.col.ink });
      } else {
        const tot = B0 + Wc, sc = 532 / (tot * cell), c2 = cell * sc;
        const out = [];
        for (let y = 0; y < Hh; y++) { const row = []; for (let x = 0; x < tot; x++) { const inA = x < Wc, inB = x >= B0; let c; if (inA && inB) { const wB = p.blend === 'feather' && step >= 5 ? (x - B0) / (Wc - B0) : (step >= 5 ? (x >= (B0 + Wc) / 2 ? 1 : 0) : 1); const a = A[y][x], b = B[y + dy][x - B0]; c = a.map((v, k) => Math.round(v * (1 - wB) + b[k] * wB)); } else c = inA ? A[y][x] : B[y][x - B0]; row.push(c); } out.push(row); }
        D.image(g, out, 14, Y, c2);
        D.rect(g, 14 + B0 * c2, Y, (Wc - B0) * c2, Hh * c2, { stroke: z.col.orange, w: 2, dash: [5, 3] });
        T(g, step >= 5 ? (p.blend === 'feather' ? 'panorama, feathered seam' : 'panorama, hard cut in the middle of the overlap') : 'photo B warped onto photo A (B drawn on top)', 14, 22, { b: true, s: 12, c: z.col.ink });
        T(g, 'orange box: the overlap', 14, Y + Hh * c2 + 20, { s: 11.5, c: z.col.orange });
      }
      const msg = ['Press Step to stitch.', 'Keypoints such as ORB corners are found in both photos (yellow rings).', 'Descriptors are matched. Most matches are right, but two point to the wrong place.', 'RANSAC fits one motion from the matches. Here it is a pure shift. Real panoramas need a homography from 4 matches per sample.', 'Photo B is warped into the coordinates of photo A and drawn over it. The brightness step is plain to see.', p.blend === 'feather' ? 'Across the overlap the weight slides from A to B, so the step fades away.' : 'A hard cut keeps one photo on each side of a line, and the exposure difference stays visible.'][step];
      return `<b>${msg}</b><br>cv2.Stitcher_create() runs this whole pipeline for many photos: features, matching, RANSAC, bundle adjustment, warping, exposure compensation and multi band blending.`;
    }
  });
  /* ------------------------------------------------------------------ 3.2 camera model and calibration */
  /* rotation about the vertical axis: + turns the camera left, so things ahead move right in the picture */
  const yawR = a => { const c = Math.cos(a), s = Math.sin(a); return [[c, 0, s], [0, 1, 0], [-s, 0, c]]; };
  const rotX = a => { const c = Math.cos(a), s = Math.sin(a); return [[1, 0, 0], [0, c, -s], [0, s, c]]; };
  const mm3 = (A, B) => A.map((r, i) => B[0].map((_, j) => r[0] * B[0][j] + r[1] * B[1][j] + r[2] * B[2][j]));
  const mv3 = (A, v) => A.map(r => r[0] * v[0] + r[1] * v[1] + r[2] * v[2]);

  def('geo-pinhole', {
    title: 'The pinhole camera: similar triangles',
    sub: 'Side view. Light from the top of the object goes straight through the hole and lands on the back wall, upside down. Move the object and change the focal length.',
    W: 560, H: 320,
    params: [
      { k: 'f', label: 'Focal length f (pixels)', type: 'range', min: 200, max: 1000, step: 50, v: 600 },
      { k: 'X', label: 'Object height X (m)', type: 'range', min: 0.5, max: 3, step: 0.1, v: 1.8 },
      { k: 'Z', label: 'Distance Z (m)', type: 'range', min: 3, max: 8, step: 0.5, v: 4 },
      { k: 'ans', label: 'Show the image height', type: 'check', v: false, reveal: true }
    ],
    tips: [
      { t: 'Play it. Work out f X ÷ Z yourself before the last step, then tick the answer box.', set: { f: 600, X: 1.8, Z: 4 }, play: true },
      { t: 'Set Z to 8. The object is twice as far, so its picture is exactly half as tall.', set: { Z: 8, ans: true }, play: true },
      { t: 'Set f to 1000. A longer focal length makes everything bigger, like zooming in.', set: { f: 1000, Z: 4, ans: true }, play: true }
    ],
    startAtZero: true,
    steps: () => 5,
    draw(z) {
      const { g, p, step } = z;
      const PX = 150, AY = 165, F = p.f / 12, Dz = p.Z * 40, Hc = p.X * 40;
      const OX = PX + Dz, img = F * Hc / Dz, px = p.f * p.X / p.Z;
      D.line(g, 20, AY, 545, AY, z.col.line, 1, [4, 4]);
      T(g, 'optical axis', 20, AY - 6, { s: 11, c: z.col.ink2 });
      D.rect(g, PX - 3, AY - 120, 6, 108, { fill: z.col.ink2 });
      D.rect(g, PX - 3, AY + 12, 6, 70, { fill: z.col.ink2 });
      T(g, 'pinhole', PX + 8, AY - 110, { s: 11, c: z.col.ink2 });
      if (step >= 1) {
        D.line(g, OX, AY, OX, AY - Hc, z.col.green, 4);
        D.circle(g, OX, AY - Hc, 5, { fill: z.col.green });
        T(g, `X = ${f(p.X, 1)} m`, OX + 8, AY - Hc / 2 + 4, { s: 11.5, b: true, c: z.col.green });
        D.arrow(g, PX + 8, AY + 28, OX, AY + 28, z.col.ink2, 1.2, 6);
        T(g, `Z = ${f(p.Z, 1)} m`, (PX + 8 + OX) / 2, AY + 46, { a: 'center', s: 11.5, c: z.col.ink2 });
      }
      if (step >= 2) {
        D.line(g, PX - F, AY - 60, PX - F, AY + 88, z.col.ink, 2);
        D.line(g, OX, AY - Hc, PX - F, AY + img, z.col.orange, 1.5);
        D.line(g, PX - F, AY, PX - F, AY + img, z.col.red, 4);
      }
      if (step >= 3) {
        D.line(g, PX + F, AY - 60, PX + F, AY + 4, z.col.cv, 2, [3, 3]);
        D.line(g, PX + F, AY, PX + F, AY - img, z.col.red, 4);
      }
      if (step >= 4) { g.save(); g.fillStyle = 'rgba(234,88,12,.12)'; g.beginPath(); g.moveTo(PX, AY); g.lineTo(OX, AY); g.lineTo(OX, AY - Hc); g.closePath(); g.fill(); g.restore(); }
      if (step >= 5) {
        const O2 = PX + Dz * 2;
        if (O2 < 545) { D.line(g, O2, AY, O2, AY - Hc, z.col.green, 2, [4, 3]); D.line(g, O2, AY - Hc, PX + F, AY - img / 2, z.col.orange, 1, [4, 3]); }
        D.line(g, PX + F + 7, AY, PX + F + 7, AY - img / 2, z.col.purple, 4);
      }
      const L1 = 270;
      if (step >= 2) T(g, step >= 3 ? 'solid black line: back wall    blue dashed: image plane in front' : 'solid black line: the back wall of the box', 20, L1, { s: 11.5, c: z.col.ink2 });
      if (step >= 4) T(g, `x ÷ f = X ÷ Z, so x = f X ÷ Z = ${p.f} × ${f(p.X, 1)} ÷ ${f(p.Z, 1)}`, 20, L1 + 20, { s: 12, mono: true, c: z.col.ink });
      if (step >= 4) T(g, p.ans ? `x = ${f(px, 1)} pixels${step >= 5 ? `, twice as far: ${f(px / 2, 1)} pixels` : ''}` : 'x = ? pixels (tick Show the image height)', 20, L1 + 40, { s: 12, mono: true, b: true, c: z.col.red });
      const msg = ['Press Step to follow one ray of light.', 'An object of height X stands at distance Z in front of the hole.', 'The ray from its top goes straight through the hole and hits the back wall below the axis. The picture is upside down.', 'Vision draws the picture on a plane at distance f in front of the hole instead. Same size, but the right way up.', 'The small triangle (x and f) and the big one (X and Z) have the same angles, so x ÷ f = X ÷ Z.', 'Put the object twice as far away (dashed) and the ray is half as steep, so its picture (purple) is half as tall. Size falls as 1 ÷ Z.'][step];
      return `<b>${msg}</b><br>x = f X ÷ Z. Only the ratio X ÷ Z survives, so a small near object and a big far one can look exactly the same.`;
    }
  });

  const CUBE = (() => { const v = []; for (const a of [-0.75, 0.75]) for (const b of [-0.75, 0.75]) for (const c of [-0.75, 0.75]) v.push([a, b, 6 + c]); return v; })();
  const CUBE_E = [[0, 1], [2, 3], [4, 5], [6, 7], [0, 2], [1, 3], [4, 6], [5, 7], [0, 4], [1, 5], [2, 6], [3, 7]];
  def('geo-kproj', {
    title: 'From the world to a pixel: P = K [R | t]',
    sub: 'Seen from above on the left, a cube 6 m in front of the world origin. On the right, the 1280 × 720 picture. Turn and move the camera, change f, and follow one corner through each step.',
    W: 560, H: 300,
    params: [
      { k: 'yaw', label: 'Camera turn (degrees, + is left)', type: 'range', min: -30, max: 30, v: 10 },
      { k: 'tx', label: 'Camera moved sideways (m)', type: 'range', min: -2, max: 2, step: 0.25, v: 0.5 },
      { k: 'f', label: 'Focal length f (pixels)', type: 'range', min: 400, max: 1200, step: 50, v: 800 },
      { k: 'ans', label: 'Show the pixel of the red corner', type: 'check', v: false, reveal: true }
    ],
    tips: [
      { t: 'Play it and watch the red corner. Step 1 moves it into camera coordinates, step 2 divides by depth, step 3 applies K.', set: { yaw: 10, tx: 0.5, f: 800 }, play: true },
      { t: 'Set the turn to 0 and the shift to 0. The cube sits in the middle of the picture, and the far face looks smaller than the near face.', set: { yaw: 0, tx: 0, ans: true }, play: true },
      { t: 'Raise f to 1200. The camera zooms in, so the cube grows and may leave the picture.', set: { yaw: 0, tx: 0, f: 1200, ans: true }, play: true }
    ],
    startAtZero: true,
    steps: () => 4,
    draw(z) {
      const { g, p, step } = z;
      const R = yawR(p.yaw * Math.PI / 180), C = [p.tx, 0, 0];
      const toCam = X => mv3(R, [X[0] - C[0], X[1] - C[1], X[2] - C[2]]);
      const cx = 640, cy = 360;
      const pix = Xc => [p.f * Xc[0] / Xc[2] + cx, p.f * Xc[1] / Xc[2] + cy];
      const S = 22, OX = 140, OY = 198;
      const top = (x, zz) => [OX + x * S, OY - zz * S];
      D.rect(g, 10, 30, 260, 172, { fill: z.col.bg, stroke: z.col.line });
      T(g, 'top view (x across, Z forward)', 10, 22, { b: true, s: 12, c: z.col.ink });
      CUBE_E.forEach(([a, b]) => D.line(g, ...top(CUBE[a][0], CUBE[a][2]), ...top(CUBE[b][0], CUBE[b][2]), z.col.ink2, 1.5));
      D.circle(g, ...top(CUBE[1][0], CUBE[1][2]), 5, { fill: z.col.red });
      const cam = top(C[0], 0.4), fw = [-Math.sin(p.yaw * Math.PI / 180), Math.cos(p.yaw * Math.PI / 180)];
      D.circle(g, cam[0], cam[1], 6, { fill: z.col.cv });
      D.arrow(g, cam[0], cam[1], cam[0] + fw[0] * 40, cam[1] - fw[1] * 40, z.col.cv, 2, 7);
      T(g, 'camera', cam[0] + 10, cam[1] + 4, { s: 11, c: z.col.cv });
      const IX = 290, IY = 30, sc = 0.2;
      D.rect(g, IX, IY, 256, 144, { fill: z.col.bg, stroke: z.col.ink2 });
      T(g, 'the picture, 1280 × 720', IX, 22, { b: true, s: 12, c: z.col.ink });
      const Xc = toCam(CUBE[1]), nx = Xc[0] / Xc[2], ny = Xc[1] / Xc[2], uv = pix(Xc);
      if (step >= 4) {
        g.save(); g.beginPath(); g.rect(IX, IY, 256, 144); g.clip();
        CUBE_E.forEach(([a, b]) => { const A = toCam(CUBE[a]), B = toCam(CUBE[b]); if (A[2] > 0.1 && B[2] > 0.1) { const pa = pix(A), pb = pix(B); D.line(g, IX + pa[0] * sc, IY + pa[1] * sc, IX + pb[0] * sc, IY + pb[1] * sc, z.col.cv, 1.8); } });
        g.restore();
      }
      if (step >= 3 && p.ans && uv[0] >= 0 && uv[0] <= 1280 && uv[1] >= 0 && uv[1] <= 720) D.circle(g, IX + uv[0] * sc, IY + uv[1] * sc, 5, { fill: z.col.red });
      D.circle(g, IX + cx * sc, IY + cy * sc, 3, { fill: z.col.ink2 });
      T(g, 'grey dot: the principal point (640, 360)', IX, IY + 144 + 18, { s: 11, c: z.col.ink2 });
      const L = 20, Y0 = 228, fm = v => f(v, 2);
      T(g, `red corner in the world  X = (${CUBE[1].map(v => fm(v)).join(', ')})`, L, Y0, { s: 11.5, mono: true, c: z.col.ink });
      if (step >= 1) T(g, `1. camera coords R(X − C) = (${Xc.map(fm).join(', ')})`, L, Y0 + 18, { s: 11.5, mono: true, c: z.col.ink });
      if (step >= 2) T(g, `2. divide by Z: (x, y) = (${f(nx, 3)}, ${f(ny, 3)})`, L, Y0 + 36, { s: 11.5, mono: true, c: z.col.ink });
      if (step >= 3) T(g, p.ans ? `3. u = f x + cx = ${f(uv[0], 1)}, v = f y + cy = ${f(uv[1], 1)}` : '3. u = f x + cx = ?, v = f y + cy = ? (tick the answer box)', L, Y0 + 54, { s: 11.5, mono: true, b: true, c: z.col.red });
      const msg = ['Press Step to send the red corner through the camera.', 'Rotate and shift the world so the camera sits at the origin looking along Z. This is the job of R and t, the extrinsics.', 'Divide by the depth Z. Far points shrink towards the centre. This one division is all of perspective.', 'Multiply by K: scale by the focal length and add the principal point to get pixel numbers.', 'Do the same for every corner and join them. The far face of the cube is smaller than the near face.'][step];
      return `<b>${msg}</b><br>P = K [R | t] does all of this in one 3 × 4 matrix, and then you divide by the third number. t = −R C, where C is the camera position.`;
    }
  });

  const dist5 = (x, y, q) => { const r2 = x * x + y * y, k = 1 + q.k1 * r2 + q.k2 * r2 * r2; return [x * k + 2 * q.p1 * x * y + q.p2 * (r2 + 2 * x * x), y * k + q.p1 * (r2 + 2 * y * y) + 2 * q.p2 * x * y]; };
  def('geo-distort', {
    title: 'Radial and tangential lens distortion',
    sub: 'A straight grid seen through a lens. k1 and k2 bend it radially (barrel or pincushion), p1 and p2 skew it when the lens is not parallel to the sensor. The last step undoes it by iteration.',
    W: 560, H: 290,
    params: [
      { k: 'k1', label: 'k1 (radial)', type: 'range', min: -0.5, max: 0.5, step: 0.05, v: -0.3 },
      { k: 'k2', label: 'k2 (radial, r⁴)', type: 'range', min: -0.2, max: 0.2, step: 0.02, v: 0.06 },
      { k: 'p1', label: 'p1 (tangential)', type: 'range', min: -0.05, max: 0.05, step: 0.01, v: 0 },
      { k: 'p2', label: 'p2 (tangential)', type: 'range', min: -0.05, max: 0.05, step: 0.01, v: 0 },
      { k: 'ans', label: 'Show where the red point lands', type: 'check', v: false, reveal: true }
    ],
    tips: [
      { t: 'Play with k1 = −0.3. The edges are pulled in, so straight lines bulge out like a barrel. Wide lenses do this.', set: { k1: -0.3, k2: 0.06, p1: 0, p2: 0 }, play: true },
      { t: 'Set k1 to +0.3. Now the corners are pushed out and the lines pinch in: pincushion distortion.', set: { k1: 0.3, k2: 0, p1: 0, p2: 0 }, play: true },
      { t: 'Keep k1 = 0 and set p1 to 0.05. The grid shifts and leans, the mark of a tilted lens.', set: { k1: 0, k2: 0, p1: 0.05, p2: 0 }, play: true }
    ],
    startAtZero: true,
    steps: () => 4,
    draw(z) {
      const { g, p, step } = z;
      const BX = 20, BY = 26, BS = 240, M = v => BX + BS / 2 + v * BS / 2 / 1.0, N = v => BY + BS / 2 + v * BS / 2 / 1.0;
      const q = { k1: step >= 1 ? p.k1 : 0, k2: step >= 1 ? p.k2 : 0, p1: step >= 2 ? p.p1 : 0, p2: step >= 2 ? p.p2 : 0 };
      const full = { k1: p.k1, k2: p.k2, p1: p.p1, p2: p.p2 };
      D.rect(g, BX, BY, BS, BS, { fill: z.col.bg, stroke: z.col.line });
      g.save(); g.beginPath(); g.rect(BX, BY, BS, BS); g.clip();
      const lim = 0.8, n = 8;
      for (let i = 0; i <= n; i++) {
        const c = -lim + 2 * lim * i / n;
        [0, 1].forEach(dir => {
          g.beginPath();
          for (let j = 0; j <= 40; j++) {
            const t = -lim + 2 * lim * j / 40, x = dir ? c : t, y = dir ? t : c;
            const [a, b] = step >= 4 ? [x, y] : dist5(x, y, q);
            if (j) g.lineTo(M(a), N(b)); else g.moveTo(M(a), N(b));
          }
          g.strokeStyle = step >= 4 ? z.col.green : z.col.cv; g.lineWidth = 1.3; g.stroke();
        });
      }
      g.restore();
      const P0 = [0.6, 0.45], Pd = dist5(P0[0], P0[1], full);
      if (step >= 3) {
        D.circle(g, M(P0[0]), N(P0[1]), 5, { stroke: z.col.ink, w: 2 });
        if (p.ans) { D.arrow(g, M(P0[0]), N(P0[1]), M(Pd[0]), N(Pd[1]), z.col.red, 2, 6); D.circle(g, M(Pd[0]), N(Pd[1]), 4, { fill: z.col.red }); }
      }
      const RX = 285, L = (s, i, o = {}) => T(g, s, RX, 40 + i * 20, Object.assign({ s: 11.5, mono: true, c: z.col.ink }, o));
      const r2 = P0[0] ** 2 + P0[1] ** 2, rad = 1 + p.k1 * r2 + p.k2 * r2 * r2;
      L(`k1 = ${f(p.k1, 2)}  k2 = ${f(p.k2, 2)}`, 0);
      L(`p1 = ${f(p.p1, 2)}  p2 = ${f(p.p2, 2)}`, 1);
      if (step >= 3) {
        L(`ideal point (x, y) = (0.6, 0.45)`, 3);
        L(`r² = ${f(r2, 4)}`, 4);
        L(`radial factor = ${f(rad, 4)}`, 5);
        L(p.ans ? `lands at (${f(Pd[0], 3)}, ${f(Pd[1], 3)})` : 'lands at ? (tick the answer box)', 6, { b: true, c: z.col.red });
      }
      if (step >= 4) {
        let x = Pd[0], y = Pd[1];
        const tr = [];
        for (let i = 0; i < 4; i++) { const rr = x * x + y * y, k = 1 + p.k1 * rr + p.k2 * rr * rr; const dx = 2 * p.p1 * x * y + p.p2 * (rr + 2 * x * x), dy = p.p1 * (rr + 2 * y * y) + 2 * p.p2 * x * y; x = (Pd[0] - dx) / k; y = (Pd[1] - dy) / k; tr.push([x, y]); }
        tr.forEach(([a, b], i) => L(`undo, round ${i + 1}: (${f(a, 4)}, ${f(b, 4)})`, 8 + i * 0.85, { s: 11, c: z.col.green }));
      }
      const msg = ['Press Step to look through the lens.', 'Radial distortion scales each point by 1 + k1 r² + k2 r⁴. The further from the centre, the stronger the bend.', 'Tangential distortion adds a small push that depends on x y, from a lens tilted against the sensor.', 'Follow one point. Work out r², the radial factor and where the lens puts it.', 'Undistortion runs the model backwards by guessing and correcting a few times, and the grid is straight again.'][step];
      return `<b>${msg}</b><br>OpenCV keeps (k1, k2, p1, p2, k3) in that order and applies them to x = X ÷ Z, y = Y ÷ Z before K. cv2.undistort straightens a whole picture.`;
    }
  });

  /* three views of a 7 x 5 corner board, 3 cm squares, with a known pose. Detected corners carry seeded noise. */
  const CB_VIEWS = [[0.4, 0.1, [0.02, 0, 0.45]], [-0.35, 0.3, [-0.03, 0.02, 0.5]], [0.1, -0.45, [0, -0.02, 0.42]]];
  function calibData(p) {
    const R0 = CVZ.rng(p.seed), out = [];
    CB_VIEWS.forEach(([a, b, t]) => {
      const R = mm3(yawR(a), rotX(b)), pts = [];
      for (let j = 0; j < 5; j++) for (let i = 0; i < 7; i++) { const Xb = [(i - 3) * 0.03, (j - 2) * 0.03, 0]; const Xc = mv3(R, Xb).map((v, k) => v + t[k]); pts.push({ Xc, det: [800 * Xc[0] / Xc[2] + 320 + CVZ.gauss(R0) * p.noise, 800 * Xc[1] / Xc[2] + 240 + CVZ.gauss(R0) * p.noise] }); }
      out.push(pts);
    });
    const rms = fg => { let s = 0, n = 0; out.forEach(v => v.forEach(o => { const u = fg * o.Xc[0] / o.Xc[2] + 320, w = fg * o.Xc[1] / o.Xc[2] + 240; s += (u - o.det[0]) ** 2 + (w - o.det[1]) ** 2; n++; })); return Math.sqrt(s / n); };
    let best = 500, bv = 1e9; for (let fg = 500; fg <= 1100; fg += 1) { const e = rms(fg); if (e < bv) { bv = e; best = fg; } }
    return { views: out, rms, best, bestErr: bv };
  }
  def('geo-calib', {
    title: 'Calibration: choose the f that makes the reprojection error smallest',
    sub: 'A checkerboard seen from three tilts (640 × 480 photos). Crosses are the detected corners. Circles are where your guess of f says they should be. The pose of each board is kept fixed so only f is free.',
    W: 560, H: 290,
    params: [
      { k: 'fg', label: 'Your guess of f (pixels)', type: 'range', min: 500, max: 1100, step: 10, v: 650 },
      { k: 'view', label: 'Photo shown', type: 'select', v: 0, num: true, opts: [[0, 'View 1'], [1, 'View 2'], [2, 'View 3']] },
      { k: 'noise', label: 'Corner detection noise (pixels)', type: 'range', min: 0, max: 3, step: 0.25, v: 0.5 },
      { k: 'seed', label: 'Random seed', type: 'range', min: 1, max: 40, v: 3 },
      { k: 'ans', label: 'Show the best f', type: 'check', v: false, reveal: true }
    ],
    tips: [
      { t: 'Play it with f = 650. The circles miss the crosses, and the arrows (drawn 3 times longer) show by how much.', set: { fg: 650, noise: 0.5 }, play: true },
      { t: 'Slide f until the RMS error is smallest, then tick Show the best f to check yourself.', set: { fg: 850 }, play: true },
      { t: 'Raise the noise to 3 pixels. The best f is still near the truth, but the smallest error can no longer reach zero.', set: { noise: 3, ans: true }, play: true }
    ],
    startAtZero: true,
    steps: () => 5,
    draw(z) {
      const { g, p, step } = z;
      const Dd = calibData(p), V = Dd.views[p.view], IX = 14, IY = 30, sc = 0.4;
      D.rect(g, IX, IY, 256, 192, { fill: z.col.bg, stroke: z.col.ink2 });
      T(g, `photo ${p.view + 1} of 3`, IX, 22, { b: true, s: 12, c: z.col.ink });
      const at = (u, v) => [IX + u * sc, IY + v * sc];
      g.save(); g.beginPath(); g.rect(IX, IY, 256, 192); g.clip();
      for (let j = 0; j < 4; j++) for (let i = 0; i < 6; i++) if ((i + j) % 2 === 0) {
        const c = [V[j * 7 + i], V[j * 7 + i + 1], V[(j + 1) * 7 + i + 1], V[(j + 1) * 7 + i]].map(o => at(800 * o.Xc[0] / o.Xc[2] + 320, 800 * o.Xc[1] / o.Xc[2] + 240));
        g.beginPath(); c.forEach((q, k) => (k ? g.lineTo(...q) : g.moveTo(...q))); g.closePath(); g.fillStyle = 'rgba(100,116,139,.35)'; g.fill();
      }
      V.forEach(o => {
        const d = at(...o.det);
        if (step >= 1) { D.line(g, d[0] - 3, d[1], d[0] + 3, d[1], z.col.ink, 1.5); D.line(g, d[0], d[1] - 3, d[0], d[1] + 3, z.col.ink, 1.5); }
        const pr = at(p.fg * o.Xc[0] / o.Xc[2] + 320, p.fg * o.Xc[1] / o.Xc[2] + 240);
        if (step >= 2) D.circle(g, pr[0], pr[1], 3, { stroke: z.col.orange, w: 1.5 });
        if (step >= 3) D.arrow(g, d[0], d[1], d[0] + (pr[0] - d[0]) * 3, d[1] + (pr[1] - d[1]) * 3, z.col.red, 1, 4);
      });
      g.restore();
      const e = Dd.rms(p.fg);
      if (step >= 3) T(g, `RMS error with f = ${p.fg}: ${f(e, 2)} px`, IX, IY + 192 + 20, { s: 12, mono: true, b: true, c: z.col.red });
      const X = 330, Y = 40, Wd = 215, Ht = 150;
      if (step >= 4) {
        const emax = Math.max(Dd.rms(500), Dd.rms(1100));
        const sx = v => X + (v - 500) / 600 * Wd, sy = v => Y + Ht - v / emax * Ht;
        D.rect(g, X, Y, Wd, Ht, { fill: z.col.bg, stroke: z.col.line });
        T(g, 'RMS error (px) against f', X, Y - 10, { s: 11.5, b: true, c: z.col.ink2 });
        [500, 800, 1100].forEach(v => T(g, String(v), sx(v), Y + Ht + 14, { a: 'center', s: 10.5, c: z.col.ink2 }));
        g.save(); g.strokeStyle = z.col.orange; g.lineWidth = 2; g.beginPath();
        for (let v = 500; v <= 1100; v += 10) { const yy = sy(Dd.rms(v)); if (v === 500) g.moveTo(sx(v), yy); else g.lineTo(sx(v), yy); }
        g.stroke(); g.restore();
        D.circle(g, sx(p.fg), sy(e), 5, { fill: z.col.red });
        if (step >= 5 && p.ans) { D.line(g, sx(Dd.best), Y, sx(Dd.best), Y + Ht, z.col.green, 1.5, [4, 3]); T(g, `best f = ${Dd.best}, ${f(Dd.bestErr, 2)} px`, X, Y + Ht + 34, { s: 12, mono: true, b: true, c: z.col.green }); }
        else if (step >= 5) T(g, 'best f = ? (tick the answer box)', X, Y + Ht + 34, { s: 12, mono: true, c: z.col.ink2 });
      }
      const msg = ['Press Step to calibrate one number.', 'The detector finds the inner corners of the board in each photo (crosses).', 'Your guess of f projects the known 3D corners back into the photo (circles).', 'The gaps between crosses and circles are the reprojection errors. Their root mean square is the score.', 'Try every f and plot the score. It has one clear lowest point.', 'Calibration picks the f at the bottom of the curve. Real calibration searches over K, distortion and every pose at once in the same way.'][step];
      return `<b>${msg}</b><br>The true f here is 800. cv2.calibrateCamera returns the RMS reprojection error first, so you can see how well the model fits.`;
    }
  });

  /* ------------------------------------------------------------------ 3.3 stereo and depth */
  def('geo-disparity', {
    title: 'Two cameras, one point: disparity and depth',
    sub: 'Seen from above. Two cameras a baseline B apart look the same way. The point lands at different places in the left and right pictures (the strips on the right, 640 pixels wide). The jump d gives the depth.',
    W: 560, H: 300,
    params: [
      { k: 'Z', label: 'Depth Z of the point (m)', type: 'range', min: 1, max: 10, step: 0.5, v: 4 },
      { k: 'X', label: 'Sideways X (m)', type: 'range', min: -0.8, max: 0.8, step: 0.1, v: 0.2 },
      { k: 'B', label: 'Baseline B (m)', type: 'range', min: 0.05, max: 0.5, step: 0.05, v: 0.2 },
      { k: 'f', label: 'Focal length f (pixels)', type: 'range', min: 300, max: 1200, step: 50, v: 700 },
      { k: 'ans', label: 'Show the depth from d', type: 'check', v: false, reveal: true }
    ],
    tips: [
      { t: 'Play it. Read x<sub>L</sub> and x<sub>R</sub>, subtract, and work out Z = fB ÷ d before ticking the answer.', set: { Z: 4, X: 0.2, B: 0.2, f: 700 }, play: true },
      { t: 'Move the point to 8 m. The disparity halves, and the red error bar on the curve grows four times.', set: { Z: 8, ans: true }, play: true },
      { t: 'Widen the baseline to 0.5 m. Disparities grow, so the same 1 pixel mistake costs far less depth.', set: { Z: 8, B: 0.5, ans: true }, play: true }
    ],
    startAtZero: true,
    steps: () => 5,
    draw(z) {
      const { g, p, step } = z;
      const wx = X => 140 + X * 110, wy = Zm => 262 - Zm * 22;
      const xl = p.f * p.X / p.Z + 320, xr = p.f * (p.X - p.B) / p.Z + 320, d = xl - xr, Zc = p.f * p.B / d;
      D.rect(g, 8, 30, 272, 262, { fill: z.col.bg, stroke: z.col.line });
      T(g, 'top view', 8, 22, { b: true, s: 12, c: z.col.ink });
      const cl = [wx(0), wy(0)], cr = [wx(p.B), wy(0)], P = [wx(p.X), wy(p.Z)];
      D.circle(g, ...cl, 6, { fill: z.col.cv }); D.circle(g, ...cr, 6, { fill: z.col.purple });
      T(g, 'L', cl[0] - 12, cl[1] + 4, { s: 11, b: true, c: z.col.cv }); T(g, 'R', cr[0] + 9, cr[1] + 4, { s: 11, b: true, c: z.col.purple });
      D.line(g, cl[0], cl[1] + 14, cr[0], cr[1] + 14, z.col.ink2, 1.2);
      T(g, `B = ${f(p.B, 2)} m`, (cl[0] + cr[0]) / 2, cl[1] + 26, { a: 'center', s: 10.5, c: z.col.ink2 });
      D.circle(g, ...P, 6, { fill: z.col.green });
      T(g, `Z = ${f(p.Z, 1)} m`, P[0] + 10, P[1] + 4, { s: 11, b: true, c: z.col.green });
      if (step >= 1) D.line(g, ...cl, ...P, z.col.cv, 1.5);
      if (step >= 2) D.line(g, ...cr, ...P, z.col.purple, 1.5);
      const SX = 300, SW = 240, sx = u => SX + u / 640 * SW;
      const strip = (y, lab, col, u, show) => {
        T(g, lab, SX, y - 6, { s: 11.5, b: true, c: col });
        D.rect(g, SX, y, SW, 14, { fill: z.col.bg, stroke: z.col.line });
        D.line(g, sx(320), y, sx(320), y + 14, z.col.line, 1, [2, 2]);
        if (show && u >= 0 && u <= 640) D.circle(g, sx(u), y + 7, 5, { fill: col });
      };
      strip(44, step >= 1 ? `left picture: x\u2097 = ${f(xl, 1)}` : 'left picture', z.col.cv, xl, step >= 1);
      strip(86, step >= 2 ? `right picture: x\u1d63 = ${f(xr, 1)}` : 'right picture', z.col.purple, xr, step >= 2);
      if (step >= 3) {
        D.line(g, sx(xl), 58, sx(xl), 86, z.col.cv, 1, [3, 3]);
        T(g, `d = x\u2097 − x\u1d63 = ${f(d, 1)} pixels`, SX, 124, { s: 12, mono: true, b: true, c: z.col.ink });
      }
      if (step >= 4) T(g, p.ans ? `Z = f B ÷ d = ${p.f} × ${f(p.B, 2)} ÷ ${f(d, 1)} = ${f(Zc, 2)} m` : 'Z = f B ÷ d = ? (tick the box)', SX, 144, { s: 12, mono: true, b: true, c: z.col.red });
      if (step >= 5) {
        const X0 = 330, Y0 = 168, Wd = 210, Ht = 96, dmax = Math.max(8, p.f * p.B / 1);
        const px = dd => X0 + dd / dmax * Wd, py = Zm => Y0 + Ht - Math.min(Zm, 12) / 12 * Ht;
        D.rect(g, X0, Y0, Wd, Ht, { fill: z.col.bg, stroke: z.col.line });
        T(g, 'Z (m) against d', X0 - 30, Y0 - 6, { s: 11, c: z.col.ink2 });
        T(g, '12', X0 - 4, Y0 + 9, { a: 'right', s: 10, c: z.col.ink2 }); T(g, '0', X0 - 4, Y0 + Ht, { a: 'right', s: 10, c: z.col.ink2 });
        T(g, `d from 0 to ${f(dmax, 0)} px`, X0 + Wd, Y0 + Ht + 14, { a: 'right', s: 10, c: z.col.ink2 });
        g.save(); g.beginPath(); g.rect(X0, Y0, Wd, Ht); g.clip(); g.strokeStyle = z.col.orange; g.lineWidth = 2; g.beginPath();
        for (let i = 1; i <= 120; i++) { const dd = dmax * i / 120, yy = py(p.f * p.B / dd); if (i === 1) g.moveTo(px(dd), yy); else g.lineTo(px(dd), yy); }
        g.stroke();
        if (d > 1) D.line(g, px(d), py(p.f * p.B / (d - 1)), px(d), py(p.f * p.B / (d + 1)), z.col.red, 4);
        g.restore();
        D.circle(g, px(d), py(Zc), 4, { fill: z.col.green });
      }
      const dz = p.Z * p.Z / (p.f * p.B);
      const msg = ['Press Step to look at the point with both cameras.', 'The left camera sees the point along its ray and records it at x\u2097.', 'The right camera, B metres to the side, sees it along a different ray at x\u1d63.', 'The difference is the disparity d. It shrinks as the point moves away.', 'Similar triangles give Z = f B ÷ d. Here a 1 pixel error in d moves Z by about ' + f(dz, 2) + ' m.', 'Z falls as 1 ÷ d. The red bar shows Z for d ± 1 pixel: small for near points, huge for far ones.'][step];
      return `<b>${msg}</b><br>d = f B ÷ Z and ΔZ ≈ Z² Δd ÷ (f B). This only holds for parallel cameras, which rectification arranges.`;
    }
  });

  def('geo-epipolar', {
    title: 'Epipolar lines: where can the match be?',
    sub: 'A pixel in the left picture could come from any depth along its ray. Seen from the right camera, all those candidates fall on one line. The right camera is 0.3 m to the right and may be turned inwards.',
    W: 560, H: 300,
    params: [
      { k: 'u', label: 'Left pixel u', type: 'range', min: 20, max: 230, v: 90 },
      { k: 'v', label: 'Left pixel v', type: 'range', min: 20, max: 160, v: 60 },
      { k: 'Z', label: 'True depth of the point (m)', type: 'range', min: 1, max: 10, step: 0.5, v: 3 },
      { k: 'a', label: 'Right camera turned in (degrees)', type: 'range', min: -20, max: 20, v: 12 }
    ],
    tips: [
      { t: 'Play it. The coloured dots are the same left pixel at depths from 0.5 m (red) to 20 m (blue). They all lie on one line.', set: { a: 12, u: 90, v: 60 }, play: true },
      { t: 'Move the pixel up and down. The epipolar line tilts, and all lines pass through one point, the epipole.', set: { a: 12, v: 150 }, play: true },
      { t: 'Set the turn to 0. The cameras are parallel and the line becomes the same row as the left pixel. That is what rectification creates.', set: { a: 0 }, play: true }
    ],
    startAtZero: true,
    steps: () => 5,
    draw(z) {
      const { g, p, step } = z;
      const fk = 220, cx = 125, cy = 90, B = 0.3, a = p.a * Math.PI / 180;
      const R = yawR(a), C = [B, 0, 0];
      const proj2 = (X, Rm) => { const Xc = mv3(Rm, [X[0] - C[0], X[1] - C[1], X[2] - C[2]]); return Xc[2] > 0.01 ? [fk * Xc[0] / Xc[2] + cx, fk * Xc[1] / Xc[2] + cy] : null; };
      const ray = Zm => [Zm * (p.u - cx) / fk, Zm * (p.v - cy) / fk, Zm];
      const LX = 10, RX = 300, Y = 36, W = 250, H = 180;
      [[LX, 'left picture'], [RX, step >= 5 ? 'right picture, rectified' : 'right picture']].forEach(([x, s]) => { D.rect(g, x, Y, W, H, { fill: z.col.bg, stroke: z.col.ink2 }); T(g, s, x, Y - 8, { b: true, s: 12, c: z.col.ink }); });
      const clipLine = (x0, pa, pb, col, w, dash) => {
        if (!pa || !pb) return;
        const dx = pb[0] - pa[0], dy = pb[1] - pa[1];
        g.save(); g.beginPath(); g.rect(x0, Y, W, H); g.clip();
        D.line(g, x0 + pa[0] - dx * 50, Y + pa[1] - dy * 50, x0 + pa[0] + dx * 50, Y + pa[1] + dy * 50, col, w, dash);
        g.restore();
      };
      D.circle(g, LX + p.u, Y + p.v, 5, { fill: z.col.green });
      const Rv = step >= 5 ? yawR(0) : R;
      const depths = [0.5, 0.8, 1.2, 2, 3, 5, 8, 20];
      if (step >= 2) {
        const pa = proj2(ray(0.5), Rv), pb = proj2(ray(50), Rv);
        clipLine(RX, pa, pb, z.col.orange, 2);
        clipLine(LX, [p.u, p.v], [p.u + 10, p.v], z.col.orange, 1.2, [4, 3]);
      }
      if (step >= 1) {
        g.save(); g.beginPath(); g.rect(RX, Y, W, H); g.clip();
        depths.forEach((Zm, i) => { const q = proj2(ray(Zm), Rv); if (q) D.circle(g, RX + q[0], Y + q[1], 4, { fill: `hsl(${i / (depths.length - 1) * 220}, 75%, 50%)` }); });
        g.restore();
      }
      const m = proj2(ray(p.Z), Rv);
      if (step >= 3 && m) D.circle(g, RX + m[0], Y + m[1], 7, { stroke: z.col.green, w: 3 });
      const e = proj2([0, 0, 0], Rv);
      const inBox = q => q && q[0] >= 0 && q[0] <= W && q[1] >= 0 && q[1] <= H;
      if (step === 4 && inBox(e)) D.circle(g, RX + e[0], Y + e[1], 5, { fill: z.col.red });
      const tR = mv3(R, C).map(v => -v), tx = [[0, -tR[2], tR[1]], [tR[2], 0, -tR[0]], [-tR[1], tR[0], 0]], E = mm3(tx, R);
      const xn = [(p.u - cx) / fk, (p.v - cy) / fk, 1], l = mv3(E, xn), ln = Math.hypot(l[0], l[1]) || 1;
      const Lr = 238;
      const sg = v => (v < 0 ? `− ${f(-v, 3)}` : `+ ${f(v, 3)}`);
      T(g, `left pixel (${p.u}, ${p.v}), true depth ${f(p.Z, 1)} m`, LX, Lr, { s: 11.5, mono: true, c: z.col.ink });
      if (step >= 2) T(g, `line E x\u2081 in rays: ${f(l[0] / ln, 3)} x ${sg(l[1] / ln)} y ${sg(l[2] / ln)} = 0`, LX, Lr + 18, { s: 11.5, mono: true, c: z.col.orange });
      if (step >= 3 && m) T(g, `true match at (${f(m[0], 1)}, ${f(m[1], 1)}), on the line`, LX, Lr + 36, { s: 11.5, mono: true, c: z.col.green });
      if (step === 4) T(g, inBox(e) ? `epipole (red) at (${f(e[0], 0)}, ${f(e[1], 0)}): the left camera seen from the right` : 'the epipole is outside this picture, but every line still meets there', LX, Lr + 54, { s: 11.5, c: z.col.red });
      if (step >= 5) T(g, `after rectifying, the line is row v = ${p.v}, the same row as on the left`, LX, Lr + 54, { s: 11.5, c: z.col.ink });
      const msg = ['Press Step to search for the match of the green pixel.', 'The pixel could come from any depth. Projected into the right camera, those candidates (red near, blue far) fall in a row.', 'They lie on one straight line, the epipolar line. The match must be on it, so a 2D search becomes 1D.', 'The true point, at the chosen depth, is one of the candidates on the line (green ring).', 'Every epipolar line in the right picture passes through the epipole, the image of the left camera centre.', 'Rectification turns the right camera back so both look the same way. Now the epipolar line is simply the matching row.'][step];
      return `<b>${msg}</b><br>x\u2082ᵀ E x\u2081 = 0 with E = [t]× R for rays, and p\u2082ᵀ F p\u2081 = 0 with F = K⁻ᵀ E K⁻¹ for pixels.`;
    }
  });

  const hash2 = (y, x, s) => { let h = (y * 374761393 + x * 668265263 + s * 2147483647) | 0; h = (h ^ (h >>> 13)) * 1274126177 | 0; return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
  function stereoPair(tex) {
    const Hh = 8, Wd = 28, Bg = (y, x) => (tex === 'flat' ? 120 : 40 + Math.round(hash2(y, x, 1) * 170)), Ob = (y, x) => 30 + Math.round(hash2(y, x, 7) * 200);
    const inObjL = (y, x) => y >= 2 && y <= 5 && x >= 10 && x <= 17, L = [], R = [], truth = [];
    for (let y = 0; y < Hh; y++) {
      const a = [], b = [], t = [];
      for (let x = 0; x < Wd; x++) {
        a.push(inObjL(y, x) ? Ob(y, x) : Bg(y, x)); t.push(inObjL(y, x) ? 5 : 2);
        b.push(y >= 2 && y <= 5 && x + 5 >= 10 && x + 5 <= 17 ? Ob(y, x + 5) : Bg(y, x + 2));
      }
      L.push(a); R.push(b); truth.push(t);
    }
    return { L, R, truth, Hh, Wd };
  }
  const sadAt = (S, y, x, d, r) => { let s = 0; for (let i = -r; i <= r; i++) for (let j = -r; j <= r; j++) { const yy = clamp(y + i, 0, S.Hh - 1), xl = clamp(x + j, 0, S.Wd - 1), xr = clamp(x + j - d, 0, S.Wd - 1); s += Math.abs(S.L[yy][xl] - S.R[yy][xr]); } return s; };
  def('geo-blockmatch', {
    title: 'Block matching along a row',
    sub: 'Top: the left picture. Below: the right one. A box near the cameras shifts 5 pixels, the wall behind it shifts 2. Slide the window from the left picture along the same row of the right picture and keep the shift with the smallest SAD.',
    W: 560, H: 300,
    params: [
      { k: 'x', label: 'Pixel column x', type: 'range', min: 6, max: 26, v: 13 },
      { k: 'y', label: 'Pixel row y', type: 'range', min: 0, max: 7, v: 3 },
      { k: 'r', label: 'Window radius (0 = one pixel)', type: 'range', min: 0, max: 3, v: 1 },
      { k: 'maxd', label: 'Largest disparity tried', type: 'range', min: 4, max: 8, v: 7 },
      { k: 'tex', label: 'The wall behind', type: 'select', v: 'tex', opts: [['tex', 'has texture'], ['flat', 'is plain white (no texture)']] }
    ],
    tips: [
      { t: 'Play it on the box (x = 13). The cost dips to zero at d = 5, the box\'s true shift.', set: { x: 13, y: 3, r: 1, tex: 'tex' }, play: true },
      { t: 'Pick a wall pixel (x = 22, y = 0). Now the lowest cost is at d = 2. Watch the final map: near is bright, far is dark.', set: { x: 22, y: 0, r: 1, tex: 'tex' }, play: true },
      { t: 'Make the wall plain and pick x = 22, y = 0 again. The cost is flat, every shift looks the same, and the map has holes and guesses there.', set: { x: 22, y: 0, r: 1, tex: 'flat' }, play: true }
    ],
    startAtZero: true,
    steps: z => z.p.maxd + 3,
    draw(z) {
      const { g, p, step } = z;
      const S = stereoPair(p.tex), cell = 9, LX = 14, LY = 30, RY = 130;
      T(g, 'left picture', LX, LY - 8, { b: true, s: 12, c: z.col.ink }); T(g, 'right picture (same row)', LX, RY - 8, { b: true, s: 12, c: z.col.ink });
      D.image(g, S.L, LX, LY, cell); D.image(g, S.R, LX, RY, cell);
      const box = (x0, y0, cx, col) => D.rect(g, x0 + (cx - p.r) * cell, y0 + (p.y - p.r) * cell, (2 * p.r + 1) * cell, (2 * p.r + 1) * cell, { stroke: col, w: 2.5 });
      box(LX, LY, p.x, z.col.green);
      const costs = []; for (let d = 0; d <= p.maxd; d++) costs.push(sadAt(S, p.y, p.x, d, p.r));
      const best = costs.indexOf(Math.min(...costs));
      const cur = step >= 1 && step <= p.maxd + 1 ? step - 1 : (step > p.maxd + 1 ? best : -1);
      if (cur >= 0) box(LX, RY, p.x - cur, step > p.maxd + 1 ? z.col.green : z.col.orange);
      const BX = 300, BY = 40, BW = 245, BH = 90, mx = Math.max(1, ...costs), bw = BW / (p.maxd + 1);
      D.rect(g, BX, BY, BW, BH, { fill: z.col.bg, stroke: z.col.line });
      T(g, 'SAD cost for each shift d', BX, BY - 8, { b: true, s: 12, c: z.col.ink });
      for (let d = 0; d <= Math.min(p.maxd, step - 1); d++) {
        const h = Math.max(2, costs[d] / mx * (BH - 6));
        D.rect(g, BX + d * bw + 3, BY + BH - h, bw - 6, h, { fill: step > p.maxd + 1 && d === best ? z.col.green : d === cur ? z.col.orange : z.col.cv });
      }
      for (let d = 0; d <= p.maxd; d++) T(g, String(d), BX + (d + 0.5) * bw, BY + BH + 13, { a: 'center', s: 10.5, c: z.col.ink2 });
      if (cur >= 0 && step <= p.maxd + 1) T(g, `d = ${cur}: SAD = ${costs[cur]}`, BX, BY + BH + 32, { s: 12, mono: true, c: z.col.orange });
      if (step > p.maxd + 1) T(g, Math.max(...costs) === Math.min(...costs) ? `a tie, d = ${best} is a guess (true ${S.truth[p.y][p.x]})` : `best d = ${best} (true ${S.truth[p.y][p.x]})`, BX, BY + BH + 32, { s: 12, mono: true, b: true, c: z.col.green });
      if (step > p.maxd + 2) {
        const map = []; for (let y = 0; y < S.Hh; y++) { const row = []; for (let x = 0; x < S.Wd; x++) { let bd = 0, bc = 1e9; for (let d = 0; d <= p.maxd; d++) { const c = sadAt(S, y, x, d, p.r); if (c < bc) { bc = c; bd = d; } } row.push(Math.round(bd / p.maxd * 255)); } map.push(row); }
        T(g, 'disparity map (bright = near)', BX, 190, { b: true, s: 12, c: z.col.ink });
        D.image(g, map, BX, 200, 8);
      }
      const msg = step === 0 ? 'Press Step to try one shift at a time.' : step <= p.maxd + 1 ? `Shift ${step - 1}: compare the green window with the orange one and add up the absolute differences.` : step === p.maxd + 2 ? `The smallest cost wins: this pixel has disparity ${best}.` : 'Do the same for every pixel to get a disparity map. Look for errors at the box edges, where one camera sees wall the other cannot.';
      return `<b>${msg}</b><br>Z = f B ÷ d turns each disparity into depth. cv2.StereoBM does exactly this, cv2.StereoSGBM adds smoothness between neighbours.`;
    }
  });

  /* ------------------------------------------------------------------ 3.4 SfM, SLAM, NeRF and splatting */
  def('geo-triangulate', {
    title: 'Triangulation and the triangulation angle',
    sub: 'Seen from above. Each camera measures the direction to the point with a little noise. Where the two measured rays cross is the estimate. The shaded diamond is where the point could be for errors of one noise step either way.',
    W: 560, H: 300,
    params: [
      { k: 'B', label: 'Distance between cameras (m)', type: 'range', min: 0.2, max: 4, step: 0.2, v: 1 },
      { k: 'Z', label: 'Depth of the point (m)', type: 'range', min: 2, max: 10, step: 0.5, v: 6 },
      { k: 'sd', label: 'Pixel noise (f = 500)', type: 'range', min: 0, max: 5, step: 0.5, v: 2 },
      { k: 'seed', label: 'Random seed', type: 'range', min: 1, max: 30, v: 4 },
      { k: 'ans', label: 'Show the depth error', type: 'check', v: false, reveal: true }
    ],
    tips: [
      { t: 'Play it. Look at the shape of the diamond: it is much longer along the rays than across them.', set: { B: 1, Z: 6, sd: 2 }, play: true },
      { t: 'Bring the cameras close together (0.2 m). The rays are almost parallel, and the diamond stretches into a long needle.', set: { B: 0.2, Z: 6, sd: 2, ans: true }, play: true },
      { t: 'Spread the cameras to 4 m. The crossing angle is wide and the point is pinned down well.', set: { B: 4, Z: 6, sd: 2, ans: true }, play: true }
    ],
    startAtZero: true,
    steps: () => 5,
    draw(z) {
      const { g, p, step } = z;
      const s = 24, OX = 150, OY = 282, W2 = v => [OX + v[0] * s, OY - v[1] * s];
      const c1 = [-p.B / 2, 0], c2 = [p.B / 2, 0], X = [0, p.Z];
      const Rn = CVZ.rng(p.seed), e = p.sd / 500, n1 = CVZ.gauss(Rn) * e, n2 = CVZ.gauss(Rn) * e;
      const ang = c => Math.atan2(X[0] - c[0], X[1] - c[1]);
      const meet = (a1, a2) => { const d1 = [Math.sin(a1), Math.cos(a1)], d2 = [Math.sin(a2), Math.cos(a2)], den = d1[0] * d2[1] - d1[1] * d2[0]; if (Math.abs(den) < 1e-12) return null; const w = [c2[0] - c1[0], c2[1] - c1[1]], t = (w[0] * d2[1] - w[1] * d2[0]) / den; return [c1[0] + t * d1[0], c1[1] + t * d1[1]]; };
      const a1 = ang(c1), a2 = ang(c2), est = meet(a1 + n1, a2 + n2);
      D.rect(g, 8, 26, 284, 266, { fill: z.col.bg, stroke: z.col.line });
      T(g, 'top view', 8, 18, { b: true, s: 12, c: z.col.ink });
      g.save(); g.beginPath(); g.rect(8, 26, 284, 266); g.clip();
      const rayL = (c, a, col, w, dash) => { const q = W2(c); D.line(g, q[0], q[1], q[0] + Math.sin(a) * 600, q[1] - Math.cos(a) * 600, col, w, dash); };
      if (step >= 4 && e > 0) {
        const pts = [meet(a1 - e, a2 - e), meet(a1 - e, a2 + e), meet(a1 + e, a2 + e), meet(a1 + e, a2 - e)];
        if (pts.every(Boolean)) { g.beginPath(); pts.forEach((q, i) => { const r = W2(q); if (i) g.lineTo(...r); else g.moveTo(...r); }); g.closePath(); g.fillStyle = 'rgba(234,88,12,.28)'; g.fill(); g.strokeStyle = z.col.orange; g.lineWidth = 1; g.stroke(); }
      }
      if (step >= 1) rayL(c1, a1 + n1, z.col.cv, 1.5);
      if (step >= 2) rayL(c2, a2 + n2, z.col.purple, 1.5);
      D.circle(g, ...W2(X), 5, { stroke: z.col.green, w: 2.5 });
      if (step >= 3 && est) D.circle(g, ...W2(est), 4, { fill: z.col.red });
      g.restore();
      D.circle(g, ...W2(c1), 6, { fill: z.col.cv }); D.circle(g, ...W2(c2), 6, { fill: z.col.purple });
      const tri = Math.abs(a1 - a2) * 180 / Math.PI, dz = p.Z * p.Z * e / (p.B || 1);
      const RX = 306, L = (t, i, o = {}) => T(g, t, RX, 44 + i * 22, Object.assign({ s: 12, mono: true, c: z.col.ink }, o));
      L(`baseline ${f(p.B, 1)} m, point at ${f(p.Z, 1)} m`, 0);
      L('green ring: the true point', 1, { c: z.col.green });
      if (step >= 3) L(`triangulation angle ${f(tri, 2)}°`, 2);
      if (step >= 3 && est) L(p.ans ? `estimated depth ${f(est[1], 2)} m` : 'estimated depth ? (tick the box)', 3, { b: true, c: z.col.red });
      if (step >= 3 && est && p.ans) L(`depth error ${f(Math.abs(est[1] - p.Z) * 100, 1)} cm`, 4, { b: true, c: z.col.red });
      if (step >= 4) L(`diamond length about ±${f(dz, 2)} m`, 5, { c: z.col.orange });
      if (step >= 5) { L('narrow angle: long diamond', 7, { s: 11.5, c: z.col.ink2 }); L('wide angle: small diamond', 8, { s: 11.5, c: z.col.ink2 }); }
      const msg = ['Press Step to measure the point from both cameras.', 'The left camera measures a direction to the point. The noise turns it slightly.', 'The right camera measures its own direction, with its own small error.', 'The estimate is where the two measured rays cross (red). It misses the true point (green ring).', 'Every error up to one noise step gives a point inside the diamond. It is stretched along the rays.', 'The depth uncertainty grows with Z² ÷ B. Wide baselines and wide angles give good points.'][step];
      return `<b>${msg}</b><br>In 3D, noisy rays usually miss each other completely, so methods take the midpoint of the closest approach or solve x × P X = 0 by SVD.`;
    }
  });

  /* a flat world bundle adjustment: 3 cameras (x, z, heading) and 8 points, 1D images u = f xc ÷ zc */
  const BA_CAMS = [[-1.5, 0, 0.25], [0, -0.3, 0], [1.5, 0, -0.25]];
  const BA_PTS = [[-1, 4], [-0.4, 5], [0.3, 4.5], [0.9, 5.5], [1.4, 4.2], [0, 3.5], [-1.3, 5.2], [0.6, 3.8]];
  const baProj = (c, q) => { const dx = q[0] - c[0], dz = q[1] - c[1], co = Math.cos(c[2]), si = Math.sin(c[2]); return 300 * (co * dx - si * dz) / (si * dx + co * dz); };
  function baRun(p) {
    const R = CVZ.rng(p.seed);
    const obs = BA_CAMS.map(c => BA_PTS.map(q => baProj(c, q) + CVZ.gauss(R) * p.noise));
    /* unknowns: points (16), camera 2 z and heading, camera 3 x, z, heading. Camera 1 and camera 2 x stay fixed */
    const pack = (cams, pts) => [...pts.flat(), cams[1][1], cams[1][2], cams[2][0], cams[2][1], cams[2][2]];
    const unpack = v => { const pts = BA_PTS.map((_, i) => [v[2 * i], v[2 * i + 1]]), k = 16; return { pts, cams: [BA_CAMS[0].slice(), [BA_CAMS[1][0], v[k], v[k + 1]], [v[k + 2], v[k + 3], v[k + 4]]] }; };
    const res = v => { const { cams, pts } = unpack(v), r = []; cams.forEach((c, j) => pts.forEach((q, i) => r.push(baProj(c, q) - obs[j][i]))); return r; };
    const pert = () => CVZ.gauss(R) * p.start;
    let v = pack(BA_CAMS.map(c => [c[0] + pert(), c[1] + pert(), c[2] + pert() * 0.2]), BA_PTS.map(q => [q[0] + pert(), q[1] + pert()]));
    v[16] = BA_CAMS[1][1] + pert(); v[17] = BA_CAMS[1][2] + pert() * 0.2;
    const rms = r => Math.sqrt(r.reduce((a, b) => a + b * b, 0) / r.length);
    const out = [{ v: v.slice(), e: rms(res(v)) }];
    let lam = 1e-2;
    for (let it = 0; it < 8; it++) {
      const r0 = res(v), n = v.length, m = r0.length, J = Array.from({ length: m }, () => new Array(n).fill(0));
      for (let k = 0; k < n; k++) { const v2 = v.slice(); v2[k] += 1e-6; const r2 = res(v2); for (let i = 0; i < m; i++) J[i][k] = (r2[i] - r0[i]) / 1e-6; }
      const A = Array.from({ length: n }, (_, a) => Array.from({ length: n }, (_, b) => { let s = 0; for (let i = 0; i < m; i++) s += J[i][a] * J[i][b]; return s; }));
      const bvec = Array.from({ length: n }, (_, a) => { let s = 0; for (let i = 0; i < m; i++) s -= J[i][a] * r0[i]; return s; });
      let ok = false;
      for (let tries = 0; tries < 8 && !ok; tries++) {
        const Ad = A.map((row, a) => row.map((x, b) => (a === b ? x * (1 + lam) + 1e-9 : x)));
        const dlt = solve(Ad, bvec);
        if (dlt) { const v2 = v.map((x, k) => x + dlt[k]); if (rms(res(v2)) < rms(r0)) { v = v2; lam = Math.max(1e-6, lam / 3); ok = true; } else lam *= 4; } else lam *= 4;
      }
      out.push({ v: v.slice(), e: rms(res(v)) });
    }
    return { out, unpack };
  }
  def('geo-bundle', {
    title: 'Bundle adjustment: move every camera and point until the rays fit',
    sub: 'A flat world seen from above: 3 cameras (triangles) and 8 points. Green rings are the truth. The blue estimate starts wrong. Each step is one Levenberg-Marquardt round over all cameras and points at once.',
    W: 560, H: 300,
    params: [
      { k: 'start', label: 'How wrong the start is (m)', type: 'range', min: 0, max: 0.6, step: 0.05, v: 0.3 },
      { k: 'noise', label: 'Image noise (pixels)', type: 'range', min: 0, max: 3, step: 0.25, v: 0.5 },
      { k: 'seed', label: 'Random seed', type: 'range', min: 1, max: 30, v: 2 }
    ],
    tips: [
      { t: 'Play it. The error falls fast in the first rounds, then settles near the image noise.', set: { start: 0.3, noise: 0.5 }, play: true },
      { t: 'Set the noise to 0. Now the estimate lands exactly on the green rings.', set: { start: 0.3, noise: 0 }, play: true },
      { t: 'Raise the noise to 3 pixels. The points end close to, but not on, the truth. No method can beat noisy data.', set: { start: 0.3, noise: 3 }, play: true }
    ],
    startAtZero: true,
    steps: () => 8,
    draw(z) {
      const { g, p, step } = z;
      const run = baRun(p), cur = run.unpack(run.out[step].v);
      const sx = x => 145 + x * 62, sy = zz => 282 - (zz + 0.5) * 38;
      D.rect(g, 8, 26, 274, 266, { fill: z.col.bg, stroke: z.col.line });
      T(g, 'top view', 8, 18, { b: true, s: 12, c: z.col.ink });
      g.save(); g.beginPath(); g.rect(8, 26, 274, 266); g.clip();
      cur.cams.forEach(c => cur.pts.forEach(q => D.line(g, sx(c[0]), sy(c[1]), sx(q[0]), sy(q[1]), 'rgba(14,116,144,.18)', 1)));
      BA_PTS.forEach(q => D.circle(g, sx(q[0]), sy(q[1]), 6, { stroke: z.col.green, w: 2 }));
      cur.pts.forEach(q => D.circle(g, sx(q[0]), sy(q[1]), 3.5, { fill: z.col.cv }));
      const tri = (c, col, fill) => { const h = c[2], a = [Math.sin(h), Math.cos(h)], o = [Math.cos(h), -Math.sin(h)], X0 = sx(c[0]), Y0 = sy(c[1]); g.beginPath(); g.moveTo(X0 + a[0] * 12, Y0 - a[1] * 12); g.lineTo(X0 + o[0] * 7, Y0 - o[1] * 7); g.lineTo(X0 - o[0] * 7, Y0 + o[1] * 7); g.closePath(); if (fill) { g.fillStyle = col; g.fill(); } else { g.strokeStyle = col; g.lineWidth = 2; g.stroke(); } };
      BA_CAMS.forEach(c => tri(c, z.col.green, false));
      cur.cams.forEach(c => tri(c, z.col.cv, true));
      g.restore();
      const RX = 300, BX = 300, BY = 150, BW = 245, BH = 110, emax = Math.max(...run.out.map(o => o.e), 1e-6);
      T(g, 'RMS reprojection error per round', RX, 40, { b: true, s: 12, c: z.col.ink });
      T(g, `round ${step}: ${f(run.out[step].e, 3)} px`, RX, 64, { s: 12, mono: true, b: true, c: z.col.red });
      T(g, `start: ${f(run.out[0].e, 2)} px, image noise: ${f(p.noise, 2)} px`, RX, 86, { s: 11.5, mono: true, c: z.col.ink2 });
      T(g, '21 unknowns, 24 measurements', RX, 108, { s: 11.5, c: z.col.ink2 });
      D.rect(g, BX, BY, BW, BH, { fill: z.col.bg, stroke: z.col.line });
      const bw = BW / 9;
      run.out.forEach((o, i) => { if (i <= step) { const h = Math.max(1.5, o.e / emax * (BH - 6)); D.rect(g, BX + i * bw + 3, BY + BH - h, bw - 6, h, { fill: i === step ? z.col.red : z.col.cv }); } T(g, String(i), BX + (i + 0.5) * bw, BY + BH + 14, { a: 'center', s: 10.5, c: z.col.ink2 }); });
      const msg = step === 0 ? 'Press Step to run one round of bundle adjustment.' : step === 1 ? 'One round moves all 21 numbers together, guided by how each one changes every reprojection error.' : step < 5 ? `Round ${step}: cameras and points keep sliding towards positions where all rays agree.` : 'The error has settled. What is left is the noise in the images, which no adjustment can remove.';
      return `<b>${msg}</b><br>Camera 1 and the x of camera 2 stay fixed. Without that, the whole scene could slide, turn or grow and the error would not change.`;
    }
  });

  def('geo-loop', {
    title: 'SLAM drift and loop closure',
    sub: 'A robot drives a 4 m square and returns to its start. Each turn its odometry gets the heading a little wrong, so the estimated path (blue) drifts from the truth (green). When it recognises the start, the error is spread back along the path.',
    W: 560, H: 300,
    params: [
      { k: 'bias', label: 'Heading error per turn (degrees)', type: 'range', min: 0, max: 12, v: 6 },
      { k: 'nz', label: 'Step length noise (%)', type: 'range', min: 0, max: 10, v: 3 },
      { k: 'seed', label: 'Random seed', type: 'range', min: 1, max: 30, v: 5 }
    ],
    tips: [
      { t: 'Play it. The blue path drifts more with every turn, then snaps back when the loop is closed.', set: { bias: 6, nz: 3 }, play: true },
      { t: 'Set the heading error to 12 degrees. The end misses the start by far more, yet loop closure still pulls it back.', set: { bias: 12 }, play: true },
      { t: 'Set both errors to 0. Odometry alone is perfect, and loop closure has nothing to fix.', set: { bias: 0, nz: 0 }, play: true }
    ],
    startAtZero: true,
    steps: () => 18,
    draw(z) {
      const { g, p, step } = z;
      const R = CVZ.rng(p.seed), truth = [[0, 0]], est = [[0, 0]], odo = [];
      let h = 0, he = 0, x = 0, y = 0, xe = 0, ye = 0;
      for (let i = 0; i < 16; i++) {
        if (i > 0 && i % 4 === 0) { h += Math.PI / 2; he += Math.PI / 2 + p.bias * Math.PI / 180; }
        const L = 1 + CVZ.gauss(R) * p.nz / 100;
        x += Math.cos(h); y += Math.sin(h); xe += L * Math.cos(he); ye += L * Math.sin(he);
        truth.push([x, y]); est.push([xe, ye]); odo.push([L, he]);
      }
      const n = 16, ex = est[n][0], ey = est[n][1];
      /* the loop closure also says the final heading is 270 degrees: spread the heading error first, then the position error */
      const dh = odo[n - 1][1] - 1.5 * Math.PI, rot = [[0, 0]];
      odo.forEach(([L, hh], i) => { const hc = hh - dh * (i + 1) / n, q = rot[i]; rot.push([q[0] + L * Math.cos(hc), q[1] + L * Math.sin(hc)]); });
      const rx = rot[n][0], ry = rot[n][1], fixed = rot.map((q, i) => [q[0] - rx * i / n, q[1] - ry * i / n]);
      const S = 46, OX = 70, OY = 250, P = q => [OX + q[0] * S, OY - q[1] * S];
      D.rect(g, 8, 26, 300, 266, { fill: z.col.bg, stroke: z.col.line });
      T(g, 'map seen from above', 8, 18, { b: true, s: 12, c: z.col.ink });
      g.save(); g.beginPath(); g.rect(8, 26, 300, 266); g.clip();
      const path = (pts, k, col, w, dash) => { g.save(); g.strokeStyle = col; g.lineWidth = w; if (dash) g.setLineDash(dash); g.beginPath(); pts.slice(0, k + 1).forEach((q, i) => { const r = P(q); if (i) g.lineTo(...r); else g.moveTo(...r); }); g.stroke(); g.restore(); };
      const k = Math.min(step, 16);
      path(truth, 16, z.col.green, 2, [5, 4]);
      if (step <= 17) path(est, k, z.col.cv, 2.5);
      if (step <= 17) D.circle(g, ...P(est[k]), 5, { fill: z.col.cv });
      if (step === 17) { D.line(g, ...P(est[16]), ...P([0, 0]), z.col.red, 2, [4, 3]); }
      if (step >= 18) { path(est, 16, 'rgba(14,116,144,.3)', 1.5); path(fixed, 16, z.col.purple, 2.5); }
      D.circle(g, ...P([0, 0]), 6, { stroke: z.col.ink, w: 2 });
      g.restore();
      const RX = 324, L = (t, i, o = {}) => T(g, t, RX, 44 + i * 22, Object.assign({ s: 12, mono: true, c: z.col.ink }, o));
      const err = q => Math.hypot(q[0] - truth[Math.min(step, 16)][0], q[1] - truth[Math.min(step, 16)][1]);
      L(`step ${Math.min(step, 16)} of 16`, 0);
      if (step <= 16) L(`position error ${f(err(est[k]), 2)} m`, 1, { c: z.col.cv, b: true });
      if (step >= 16) L(`end misses start by ${f(Math.hypot(ex, ey), 2)} m`, 2, { c: z.col.red });
      if (step >= 17) L('loop detected: this view', 3, { s: 11.5, c: z.col.red });
      if (step >= 17) L('matches the first keyframe', 4, { s: 11.5, c: z.col.red });
      if (step >= 18) { const worst = Math.max(...fixed.map((q, i) => Math.hypot(q[0] - truth[i][0], q[1] - truth[i][1]))); L(`after: worst error ${f(worst, 2)} m`, 6, { c: z.col.purple, b: true }); L('heading error spread first,', 7, { s: 11.5, c: z.col.ink2 }); L('then the position error', 8, { s: 11.5, c: z.col.ink2 }); }
      const msg = step === 0 ? 'Press Step to drive the robot one metre at a time.' : step < 16 ? (step % 4 === 0 ? 'A turn. Odometry gets the angle slightly wrong, and every later step inherits the error.' : 'Each step adds a little error to the estimate. Drift only grows.') : step === 16 ? 'Back at the start in reality, but the estimate ends somewhere else.' : step === 17 ? 'Place recognition finds that this view matches the first keyframe: a loop closure.' : 'The pose graph optimiser spreads the correction along the path, so the whole map snaps into shape.';
      return `<b>${msg}</b><br>ORB-SLAM detects loops with a bag of visual words, then optimises the pose graph and the map. Here every step is trusted equally, so the correction is spread evenly.`;
    }
  });

  def('geo-volrender', {
    title: 'Volume rendering: how NeRF turns a ray into a pixel colour',
    sub: 'One camera ray passes a red object and then a blue one. At each sample the density σ says how much light is stopped. The pixel blends the samples from front to back. The background is white.',
    W: 560, H: 300,
    params: [
      { k: 'dA', label: 'Density of the red object', type: 'range', min: 0, max: 8, step: 0.5, v: 2 },
      { k: 'pos', label: 'Where the red object sits along the ray', type: 'range', min: 0.15, max: 0.55, step: 0.05, v: 0.35 },
      { k: 'N', label: 'Samples along the ray', type: 'select', v: 16, num: true, opts: [[8, '8'], [16, '16'], [32, '32']] },
      { k: 'ans', label: 'Show the pixel colour', type: 'check', v: false, reveal: true }
    ],
    tips: [
      { t: 'Play it with density 2. The red object stops part of the light, so the blue one behind it still adds some colour.', set: { dA: 2, N: 16 }, play: true },
      { t: 'Raise the red density to 8. It becomes solid: the transmittance drops to 0 and the blue object is hidden.', set: { dA: 8, ans: true }, play: true },
      { t: 'Set the red density to 0. The ray passes straight through to blue, like glass.', set: { dA: 0, ans: true }, play: true }
    ],
    startAtZero: true,
    steps: () => 5,
    draw(z) {
      const { g, p, step } = z;
      const N = p.N, delta = 1 / N, X0 = 40, X1 = 540, xs = i => X0 + (i + 0.5) / N * (X1 - X0);
      const blob = (t, c, w) => Math.exp(-(((t - c) / w) ** 2));
      const S = [];
      let Tr = 1, col = [0, 0, 0];
      for (let i = 0; i < N; i++) {
        const t = (i + 0.5) / N, sa = p.dA * 6 * blob(t, p.pos, 0.07), sb = 30 * blob(t, 0.8, 0.07), sig = sa + sb;
        const c = sig > 0 ? [Math.round((sa * 220 + sb * 40) / sig), Math.round((sa * 40 + sb * 70) / sig), Math.round((sa * 40 + sb * 220) / sig)] : [255, 255, 255];
        const a = 1 - Math.exp(-sig * delta), w = Tr * a;
        S.push({ sig, a, T: Tr, w, c });
        col = col.map((v, k) => v + w * c[k]); Tr *= 1 - a;
      }
      const pix = col.map(v => Math.round(v + Tr * 255));
      T(g, 'camera', 6, 44, { s: 11, c: z.col.ink2 });
      D.arrow(g, X0 - 4, 56, X1 + 10, 56, z.col.ink2, 1.5, 7);
      S.forEach((o, i) => D.circle(g, xs(i), 56, step >= 1 ? 3 + Math.min(1, o.sig / 20) * 4 : 3, { fill: step >= 1 && o.sig > 0.05 ? `rgb(${o.c.join(',')})` : z.col.ink2 }));
      const CX = X0, CY = 90, CW = X1 - X0, CH = 120;
      D.rect(g, CX, CY, CW, CH, { fill: z.col.bg, stroke: z.col.line });
      const rows = [null, ['density σ', o => o.sig, Math.max(1, ...S.map(o => o.sig))], ['α = 1 − e^(−σδ), the share of light stopped here', o => o.a, 1], ['T, the light still left when the ray arrives', o => o.T, 1], ['weight T α, how much this sample adds to the pixel', o => o.w, 1]];
      const r = rows[Math.min(step, 4)];
      if (r) {
        T(g, r[0], CX, CY - 8, { s: 11.5, b: true, c: z.col.ink });
        const bw = CW / N;
        S.forEach((o, i) => { const h = r[1](o) / r[2] * (CH - 8); D.rect(g, CX + i * bw + 1, CY + CH - h, Math.max(1, bw - 2), h, { fill: step >= 4 ? `rgb(${o.c.join(',')})` : step === 3 ? z.col.orange : z.col.cv }); });
      }
      const sumw = S.reduce((a, o) => a + o.w, 0);
      const LY = 236;
      if (step >= 4) T(g, `weights add up to ${f(sumw, 3)}, the background gets the rest: ${f(Tr, 3)}`, CX, LY, { s: 12, mono: true, c: z.col.ink });
      if (step >= 5) {
        T(g, p.ans ? `pixel = Σ T α c + T_end × white = rgb(${pix.join(', ')})` : 'pixel = Σ T α c + T_end × white = ? (tick the box)', CX, LY + 22, { s: 12, mono: true, b: true, c: z.col.red });
        if (p.ans) D.rect(g, X1 - 40, LY + 8, 40, 40, { fill: `rgb(${pix.join(',')})`, stroke: z.col.ink });
      }
      const msg = ['Press Step to render one pixel.', 'NeRF asks its network for a density and a colour at each sample along the ray.', 'Each sample stops a share α of the light that reaches it. Dense samples stop almost all of it.', 'The transmittance T falls as the ray passes stuff. Behind a solid object it is nearly zero.', 'Each sample adds T × α of its colour. Near solid things win, hidden things add almost nothing.', 'Add the coloured weights and the leftover background. Training compares this colour with the real photo and adjusts the network.'][step];
      return `<b>${msg}</b><br>C = Σ T<sub>i</sub> α<sub>i</sub> c<sub>i</sub>. Gaussian splatting blends its projected blobs with the same front to back rule, but without asking a network at every sample.`;
    }
  });
})();
