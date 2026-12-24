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
})();
