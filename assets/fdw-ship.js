/* ===== Forward Deployed Engineer, section 5: Ship and operate (chapters 5.1 to 5.3). Animations built with CW.trace
   (assets/clearwhy.js) and the FDZ helpers (assets/fdwidgets.js). Chapters 5.4 to 5.6 keep theirs in fdw-ship2.js. ===== */

/* =====================================================================================================
   5.1  Layer cake: change one input of a Dockerfile and watch which layers come from the cache
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const SINGLE = [
    { t: 'FROM python:3.12', w: 'base', mb: 1000, st: 'ship' },
    { t: 'WORKDIR /app', mb: 0, st: 'ship' },
    { t: 'COPY . .', w: 'code deps', mb: 5, st: 'ship' },
    { t: 'RUN pip install -r requirements.txt', mb: 150, st: 'ship' },
    { t: 'USER 10001', mb: 0, st: 'ship', user: true },
    { t: 'CMD ["python", "app.py"]', mb: 0, st: 'ship' }
  ];
  const MULTI = [
    { t: 'FROM python:3.12-slim AS build', w: 'base', mb: 130, st: 'build' },
    { t: 'COPY requirements.txt .', w: 'deps', mb: 1, st: 'build' },
    { t: 'RUN pip wheel -r requirements.txt', mb: 150, st: 'build' },
    { t: 'FROM python:3.12-slim', w: 'base', mb: 130, st: 'ship' },
    { t: 'COPY --from=build /wheels ...', mb: 150, st: 'ship', from: true },
    { t: 'COPY app/ ./app', w: 'code', mb: 5, st: 'ship' },
    { t: 'USER 10001', mb: 0, st: 'ship', user: true },
    { t: 'CMD ["python", "-m", "app"]', mb: 0, st: 'ship' }
  ];
  const CHANGE = { none: 'Nothing, build again', code: 'One line of app code', deps: 'requirements.txt (a new library)', base: 'The base image (a new Python patch)' };
  function layers(p) { return (p.style === 'multi' ? MULTI : SINGLE).filter(l => !l.user || p.user); }
  function simulate(p) {
    const ls = layers(p), dirty = { build: false, ship: false }, out = [];
    ls.forEach(l => {
      if (l.t.startsWith('FROM')) dirty[l.st] = p.change === 'base';
      else if (l.w && l.w.split(' ').includes(p.change)) dirty[l.st] = true;
      if (l.from && dirty.build) dirty.ship = true;
      out.push(Object.assign({}, l, { re: dirty[l.st] }));
    });
    return out;
  }
  CW.trace('fdcontlayers', {
    title: 'Layer cake: what does Docker rebuild?',
    sub: 'Pick a Dockerfile style and what you changed. Each Step walks one line down the Dockerfile and says whether Docker reuses the cached layer or rebuilds it, then adds up the image size and checks who the container runs as.',
    ask: 'You fixed a typo in one line of app code. Should the build wait two minutes to download every Python library again?',
    rule: 'ONE LAYER CHANGES \u2192 IT AND EVERY LAYER AFTER IT IN THAT STAGE REBUILD',
    take: f => { const e = f[f.length - 1]; return `Rebuilt ${e.reb} MB, shipped image ${e.size} MB, runs as ${e.root ? 'root, which most customer reviews reject' : 'user 10001'}. Put slow, stable lines first and your code last, ship only the final stage, and end with a numeric USER.`; },
    W: 660, H: 400,
    params: [
      { k: 'style', label: 'Dockerfile', type: 'select', v: 'single', opts: [['single', 'Naive: one stage, COPY . . before pip install'], ['multi', 'Multi-stage: library list first, code last']] },
      { k: 'change', label: 'What did you change?', type: 'select', v: 'code', opts: Object.entries(CHANGE) },
      { k: 'user', label: 'Add a USER 10001 line (run as non-root)', type: 'check', v: false }
    ],
    tips: [
      { t: 'Play the naive Dockerfile after a one line code change. Watch the 150 MB install rebuild.', set: { style: 'single', change: 'code', user: false }, play: true },
      { t: 'Now the multi-stage file with the same change. Only the last 5 MB layer rebuilds.', set: { style: 'multi', change: 'code', user: true }, play: true },
      { t: 'Change requirements.txt in the multi-stage file. The build stage rebuilds and the copy of the wheels follows.', set: { style: 'multi', change: 'deps', user: true }, play: true }
    ],
    code: {
      python: `def build(layers, changed):
@s     dirty = False
@l     for layer in layers:
@w         if changed in layer.inputs:
@w2            dirty = True
@r         if dirty:
@r2            rebuild(layer)
@k         else:
@k2            use_cache(layer)
@u     print("runs as", user or "root")`,
      typescript: `function build(layers: Layer[], changed: string): void {
@s   let dirty = false;
@l   for (const layer of layers) {
@w     if (layer.inputs.includes(changed)) {
@w2      dirty = true;
     }
@r     if (dirty) {
@r2      rebuild(layer);
@k     } else {
@k2      useCache(layer);
     }
   }
@u   console.log("runs as", user ?? "root");
}`
    },
    frames(p) {
      const ls = simulate(p);
      const fr = [{ ph: 0, k: -1, say: `You changed: <b>${CHANGE[p.change]}</b>. Docker walks the Dockerfile from the top. For each line it asks: did this line or anything it copies change since the last build?`, calc: 'rebuilt = 0 MB', line: 's' }];
      let reb = 0;
      ls.forEach((l, i) => {
        if (l.re) reb += l.mb;
        const why = l.t.startsWith('FROM') ? (l.re ? 'The base image changed, so this stage starts again from scratch.' : 'Same base image, reuse it.')
          : l.from ? (l.re ? 'The wheels it copies were rebuilt in the build stage, so this copy is new too.' : 'The wheels in the build stage did not change.')
            : l.re && l.w && l.w.split(' ').includes(p.change) ? `This line reads the file you changed, so its layer is new.`
              : l.re ? 'A layer above it in this stage changed, so the cache stops here and this rebuilds.'
                : 'Its inputs and every layer above are unchanged, so Docker reuses the cached layer.';
        fr.push({ ph: 1, k: i, say: `Line ${i + 1}, <code>${FDZ.esc(l.t)}</code>: <b>${l.re ? 'rebuilt' : 'cached'}</b>. ${why}${l.re && l.mb >= 100 ? ` That is ${l.mb} MB of work again.` : ''}`, calc: l.re ? `line ${i + 1}: rebuilt +${l.mb} MB, total ${reb} MB` : `line ${i + 1}: cached`, line: l.re ? (l.w && l.w.split(' ').includes(p.change) ? ['w', 'w2', 'r2'] : ['r', 'r2']) : ['k', 'k2'] });
      });
      const size = ls.filter(l => l.st === 'ship').reduce((a, l) => a + l.mb, 0);
      const root = !p.user;
      fr.push({ ph: 2, k: ls.length, say: `Done. Docker rebuilt <b>${reb} MB</b>. The shipped image is <b>${size} MB</b>${p.style === 'multi' ? ', because only the last stage ships and the build stage is thrown away' : ''}. It runs as <b>${root ? 'root' : 'user 10001'}</b>${root ? ', so a pod with runAsNonRoot will refuse it' : ''}.`, calc: [`shipped size = ${size} MB`, `user = ${root ? 'root' : '10001'}`], line: 'u' });
      fr.forEach(f => { f.reb = reb; f.size = size; f.root = root; f.ls = ls; });
      return fr;
    },
    paint(z, f) {
      const c = z.col, ls = f.ls;
      const X = 16, Wl = 408, rh = Math.min(36, (z.H - 40 - 44 - 8) / ls.length), Y0 = 40;
      D.text(z.g, 'Dockerfile, top to bottom', X, 24, { s: 12.5, b: true, c: c.ink2 });
      let rebSoFar = 0;
      ls.forEach((l, i) => {
        const y = Y0 + i * rh, reached = f.k >= i;
        if (reached && l.re) rebSoFar += l.mb;
        const fill = !reached ? c.surf : FDZ.tint(z, l.re ? 'orange' : 'green', f.k === i ? 0.36 : 0.18);
        MLZ.rr(z.g, X, y, Wl, rh - 5, 6, { fill, stroke: f.k === i ? FDZ.col(z, l.re ? 'orange' : 'green') : c.line, w: f.k === i ? 2.2 : 1 });
        D.text(z.g, String(i + 1), X + 12, y + rh / 2 + 1, { a: 'center', s: 11, b: true, c: c.ink2 });
        if (l.t.startsWith('FROM')) MLZ.rr(z.g, X + 22, y + 4, 4, rh - 13, 2, { fill: FDZ.col(z, l.st === 'build' ? 'purple' : 'accent') });
        const tw = Wl - 34 - 132;
        D.text(z.g, l.t, X + 32, y + rh / 2 + 1, { s: MLZ.fit(z.g, l.t, tw, 12, { mono: true }), mono: true, c: c.ink });
        D.text(z.g, l.mb ? l.mb + ' MB' : '0 MB', X + Wl - 84, y + rh / 2 + 1, { a: 'right', s: 11, c: c.ink2 });
        if (reached) FDZ.pill(z, X + Wl - 76, y + (rh - 5) / 2 - 9, l.re ? 'REBUILT' : 'CACHED', l.re ? 'orange' : 'green', { s: 10.5 });
      });
      const bx = 440, bw = z.W - bx - 14;
      FDZ.node(z, bx, 16, bw, 66, 'You changed', CHANGE[z.p.change], { on: true, col: 'accent' });
      if (z.p.style === 'multi') {
        MLZ.rr(z.g, bx, 92, 10, 10, 2, { fill: FDZ.col(z, 'purple') }); D.text(z.g, 'build stage, thrown away', bx + 16, 101, { s: 11, c: c.ink2 });
        MLZ.rr(z.g, bx, 110, 10, 10, 2, { fill: FDZ.col(z, 'accent') }); D.text(z.g, 'ship stage, the image you ship', bx + 16, 119, { s: 11, c: c.ink2 });
      }
      FDZ.meter(z, bx, 140, bw, 'Rebuilt', rebSoFar, 1300, { lw: 64, col: 'orange', fmt: v => v + ' MB' });
      if (f.ph >= 2) {
        FDZ.meter(z, bx, 166, bw, 'Image', f.size, 1300, { lw: 64, col: 'accent', fmt: v => v + ' MB' });
        FDZ.node(z, bx, 198, bw, 70, f.root ? 'Runs as root' : 'Runs as user 10001', f.root ? 'Add a numeric USER line. Customer policies often block root pods.' : 'Passes runAsNonRoot checks in the cluster.', { on: true, col: f.root ? 'red' : 'green' });
        FDZ.node(z, bx, 278, bw, 62, 'Wasted rebuild', f.reb >= 100 ? 'Slow: move code below the library install.' : 'Small: the cache did its job.', { on: true, col: f.reb >= 100 ? 'orange' : 'green' });
        FDZ.banner(z, `Rebuilt ${f.reb} MB, image ${f.size} MB, ${f.root ? 'root' : 'non-root'}`, f.reb < 100 && !f.root);
      }
    }
  });
})();

/* =====================================================================================================
   5.1  Rolling update: replace pods one at a time and read the event when the new image is broken
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const IMG = {
    good: ['app:1.4.2, works', null],
    crash: ['app:1.4.2, but the DB_URL setting is missing', ['CrashLoopBackOff', 'Warning BackOff: Back-off restarting failed container app', 'kubectl logs --previous shows KeyError: \u2018DB_URL\u2019. Add DB_URL to the ConfigMap.']],
    pull: ['app:1.4.3, a tag that was never pushed', ['ImagePullBackOff', 'Warning Failed: Failed to pull image "app:1.4.3": not found', 'The tag does not exist in the customer\u2019s registry. Push or mirror it, or fix the tag.']],
    probe: ['app:1.4.2, readiness path changed to /ready', ['Running, 0/1 ready', 'Warning Unhealthy: Readiness probe failed: HTTP probe failed with statuscode: 404', 'The probe still calls /healthz. Point readinessProbe at the new path.']]
  };
  CW.trace('fdcontrollout', {
    title: 'Rolling update: why did my rollout stop?',
    sub: 'Set the replicas, maxSurge and maxUnavailable, and pick the new image. Each Step is one move of the Deployment controller: start a new pod, see if it becomes ready, or stop an old one. A broken image halts the rollout, and the last steps read the event that tells you why.',
    ask: 'You upgrade the customer\u2019s app at 2 p.m. and the new pods never get ready. Are users already seeing errors, and where do you look first?',
    rule: 'READY PODS NEVER DROP BELOW REPLICAS \u2212 maxUnavailable, AND PODS NEVER PASS REPLICAS + maxSurge',
    take: f => { const e = f[f.length - 1]; return e.bad ? `The rollout halted with ${e.minReady} of ${e.R} pods still serving. The old pods kept users safe. Read status, then events, then logs, and roll back with kubectl rollout undo while you fix it.` : 'A good image rolls through one pod at a time and users never lose capacity. maxUnavailable 0 and maxSurge 1 is the safe default for small customer clusters.'; },
    W: 660, H: 400,
    params: [
      { k: 'img', label: 'New image', type: 'select', v: 'crash', opts: Object.entries(IMG).map(([k, t]) => [k, t[0]]) },
      { k: 'R', label: 'replicas', min: 2, max: 6, v: 3 },
      { k: 'S', label: 'maxSurge (extra pods allowed)', min: 0, max: 2, v: 1 },
      { k: 'U', label: 'maxUnavailable (pods allowed down)', min: 0, max: 2, v: 0 }
    ],
    tips: [
      { t: 'Play the missing setting with surge 1 and unavailable 0. The old pods keep serving.', set: { img: 'crash', R: 3, S: 1, U: 0 }, play: true },
      { t: 'Same broken image with maxUnavailable 1. Watch the ready count drop before anything new works.', set: { img: 'crash', R: 3, S: 1, U: 1 }, play: true },
      { t: 'Now a good image. It rolls through one pod at a time.', set: { img: 'good', R: 3, S: 1, U: 0 }, play: true }
    ],
    code: {
      python: `@l while old or len(ok) < n:
@k     if old and ready() - 1 >= n - unav:
@k2        stop(old.pop())
@n     elif alive() < n + surge:
@n2        pod = start(new_image)
@c         wait_ready(pod)
@h     else:
@h2        break  # halted, read events`,
      typescript: `@l while (old.length || ok.length < n) {
@k   if (old.length && ready() - 1 >= n - unav) {
@k2    stop(old.pop());
@n   } else if (alive() < n + surge) {
@n2    const pod = start(newImage);
@c     waitReady(pod);
@h   } else {
@h2    break; // halted, read events
   }
}`
    },
    frames(p) {
      const R = p.R, S = p.S, U = p.U;
      if (S === 0 && U === 0) throw new Error('maxSurge and maxUnavailable cannot both be 0, or the rollout could never start. Kubernetes rejects it too.');
      const bad = IMG[p.img][1];
      const pods = [];
      for (let i = 0; i < R; i++) pods.push({ v: 'old', st: 'ready' });
      const snap = () => pods.filter(q => q.st !== 'gone').map(q => Object.assign({}, q));
      const ready = () => pods.filter(q => q.st === 'ready').length;
      const alive = () => pods.filter(q => q.st !== 'gone').length;
      const fr = [{ ph: 0, pods: snap(), rd: ready(), say: `${R} pods run the old version 1.4.1 and all are ready. You apply the new image <b>${FDZ.esc(IMG[p.img][0])}</b>. The limits: at most ${R + S} pods at once, and at least ${Math.max(0, R - U)} ready.`, calc: [`max pods = ${R} + ${S} = ${R + S}`, `min ready = ${R} - ${U} = ${Math.max(0, R - U)}`] }];
      let minReady = R;
      for (let guard = 0; guard < 40; guard++) {
        const oldAlive = pods.filter(q => q.v === 'old' && q.st !== 'gone');
        const newAlive = pods.filter(q => q.v === 'new' && q.st !== 'gone').length;
        if (oldAlive.length && ready() - 1 >= R - U) {
          oldAlive[0].st = 'gone';
          minReady = Math.min(minReady, ready());
          fr.push({ ph: 1, pods: snap(), rd: ready(), say: `Stop one old pod. Ready pods go to ${ready()}, which is still at least the minimum of ${Math.max(0, R - U)}.`, calc: `ready = ${ready()} \u2265 ${Math.max(0, R - U)}`, line: ['k', 'k2'] });
        } else if (alive() < R + S && newAlive < R) {
          const q = { v: 'new', st: 'starting' };
          pods.push(q);
          fr.push({ ph: 1, pods: snap(), rd: ready(), say: `Start a new pod with the new image. That makes ${alive()} pods, within the maximum of ${R + S}.`, calc: `pods = ${alive()} \u2264 ${R + S}`, line: ['n', 'n2'] });
          q.st = bad ? 'fail' : 'ready';
          fr.push({ ph: 1, pods: snap(), rd: ready(), say: bad ? `The new pod does not become ready: <b>${bad[0]}</b>. The controller will not stop more old pods for it.` : `The new pod passes its readiness probe. Ready pods: ${ready()}.`, calc: bad ? `new pod: ${bad[0]}` : `ready = ${ready()}`, line: 'c' });
        } else break;
      }
      if (bad) {
        fr.push({ ph: 2, pods: snap(), rd: ready(), say: `No move is allowed now, so the rollout halts. After progressDeadlineSeconds, 600 s by default, the Deployment reports <b>ProgressDeadlineExceeded</b>. ${ready()} of ${R} pods still serve users.`, calc: `halted, ready = ${ready()} of ${R}`, line: ['h', 'h2'] });
        fr.push({ ph: 3, pods: snap(), rd: ready(), ev: bad, say: `Read the event with <code>kubectl describe pod</code>: <b>${FDZ.esc(bad[1])}</b>. ${bad[2]}`, calc: 'kubectl describe pod, then kubectl logs --previous' });
      } else {
        fr.push({ ph: 2, pods: snap(), rd: ready(), say: `Every pod now runs the new image and all ${R} are ready. The rollout is complete and users never lost capacity below ${minReady} ready pods.`, calc: `rollout complete, ready = ${R}`, line: 'l' });
      }
      fr.forEach(f => { f.bad = !!bad; f.R = R; f.min = Math.max(0, R - U); f.minReady = Math.min(minReady, ready()); });
      return fr;
    },
    paint(z, f) {
      const c = z.col, n = Math.max(f.pods.length, 1), gap = 8;
      const R = f.R;
      D.text(z.g, 'Pods in the Deployment', 16, 24, { s: 12.5, b: true, c: c.ink2 });
      const bw = Math.min(86, (z.W - 32 - gap * (8 - 1)) / 8);
      f.pods.forEach((q, i) => {
        const x = 16 + i * (bw + gap), y = 36;
        const cl = q.v === 'old' ? 'accent' : q.st === 'ready' ? 'green' : q.st === 'fail' ? 'red' : 'yellow';
        MLZ.rr(z.g, x, y, bw, 70, 8, { fill: FDZ.tint(z, cl, 0.25), stroke: FDZ.col(z, cl), w: 1.8 });
        D.text(z.g, q.v === 'old' ? '1.4.1' : 'new', x + bw / 2, y + 22, { a: 'center', s: 13, b: true, c: c.ink });
        const lab = q.st === 'ready' ? 'ready' : q.st === 'fail' ? 'failing' : 'starting';
        D.text(z.g, lab, x + bw / 2, y + 44, { a: 'center', s: MLZ.fit(z.g, lab, bw - 8, 11.5), c: c.ink2 });
        D.text(z.g, q.v === 'old' ? 'old' : 'new pod', x + bw / 2, y + 60, { a: 'center', s: 10.5, c: c.ink2 });
      });
      if (!f.pods.length) D.text(z.g, 'No pods are running', 16, 76, { s: 13, b: true, c: c.red });
      // ready meter with the minimum line
      const mx = 16, my = 132, mw = z.W - 32;
      D.text(z.g, `Ready pods: ${f.rd} of ${R}`, mx, my - 6, { s: 12.5, b: true, c: c.ink });
      MLZ.rr(z.g, mx, my, mw, 18, 6, { fill: c.bg, stroke: c.line, w: 1 });
      if (f.rd > 0) MLZ.rr(z.g, mx, my, Math.min(1, f.rd / R) * mw, 18, 6, { fill: FDZ.col(z, f.rd >= f.min ? 'green' : 'red') });
      const tx = mx + f.min / R * mw;
      D.line(z.g, tx, my - 4, tx, my + 24, c.red, 2, [4, 3]);
      D.text(z.g, `minimum ${f.min}`, Math.min(Math.max(tx, mx + 40), mx + mw - 40), my + 36, { a: 'center', s: 11, b: true, c: c.red });
      if (f.ph >= 2) FDZ.node(z, 16, 186, z.W - 32, 54, f.bad ? 'Rollout halted' : 'Rollout complete', f.bad ? 'ProgressDeadlineExceeded after 600 s. Old pods keep serving.' : 'All pods run the new image and are ready.', { on: true, col: f.bad ? 'orange' : 'green' });
      if (f.ph >= 3 && f.ev) {
        FDZ.node(z, 16, 250, z.W - 32, 96, 'Event: ' + f.ev[0], f.ev[1] + '. ' + f.ev[2], { on: true, col: 'red' });
      }
      if (f.ph >= 3 || (f.ph >= 2 && !f.bad)) FDZ.banner(z, f.bad ? 'Halted safely: read the event, then kubectl rollout undo' : 'Rolled out with no lost capacity', !f.bad);
    }
  });
})();
