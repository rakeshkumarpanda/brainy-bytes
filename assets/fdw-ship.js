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

/* =====================================================================================================
   5.2  Cloud Rosetta stone: one need, three names, one difference and what to ask the customer
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const NEEDS = {
    store: { t: 'Store files and documents', a: ['S3', 'Buckets in a region. Bucket names are unique across all of AWS.'], z: ['Blob Storage', 'Containers inside a storage account. The account name is part of the URL.'], g: ['Cloud Storage', 'Buckets inside a project. Bucket names are unique across all of Google Cloud.'],
      d: 'Azure adds a storage account above the container, so network rules and keys belong to the account, not to one container.',
      q: { aws: 'Which bucket may we use, in which region, and must calls go through a VPC endpoint?', azure: 'Which storage account and container, and is public network access turned off?', gcp: 'Which bucket in which project, and is it inside a VPC Service Controls perimeter?' },
      w: ['file', 'files', 'document', 'documents', 'storage', 'bucket', 'blob', 'upload', 'pdf', 'pdfs', 'object', 'objects'] },
    queue: { t: 'Hand work to a background worker', a: ['SQS', 'A queue. Each message goes to one consumer.'], z: ['Service Bus', 'Queues for one consumer, and topics for many subscribers.'], g: ['Pub/Sub', 'Topics with subscriptions. Each subscription gets every message.'],
      d: 'SQS hands each message to one worker. Pub/Sub sends each message to every subscription, so give the workers one shared subscription.',
      q: { aws: 'May we create SQS queues, and is a dead letter queue required by your standards?', azure: 'Do you run a shared Service Bus namespace, and which tier?', gcp: 'May we create topics in your project, and how long must messages be kept?' },
      w: ['queue', 'queues', 'message', 'messages', 'event', 'events', 'job', 'jobs', 'background', 'worker', 'async'] },
    secrets: { t: 'Keep passwords and API keys', a: ['Secrets Manager', 'Secrets with rotation, read with an IAM role.'], z: ['Key Vault', 'One vault holds secrets, keys and certificates.'], g: ['Secret Manager', 'Versioned secrets, read with a service account.'],
      d: 'A Key Vault holds secrets, keys and certificates together, so ask for a role that reads secrets only, not the whole vault.',
      q: { aws: 'Which secrets path is ours, and does your team rotate them or do we?', azure: 'Which vault, and will you grant the Key Vault Secrets User role to our managed identity?', gcp: 'Which project holds the secrets, and which service account may read them?' },
      w: ['secret', 'secrets', 'password', 'passwords', 'credential', 'credentials', 'token', 'tokens', 'apikey'] },
    keys: { t: 'Encrypt data with keys the customer controls', a: ['KMS', 'A customer managed key used by S3, EBS, RDS and others.'], z: ['Key Vault keys', 'Customer managed keys, or Managed HSM for stricter needs.'], g: ['Cloud KMS', 'CMEK keys used by storage, databases and more.'],
      d: 'With a customer managed key the customer can disable the key, and your service loses the data at once. Handle that error clearly.',
      q: { aws: 'Which KMS key, and will its key policy allow our role to use it?', azure: 'Which key in which vault, and who approves our identity to use it?', gcp: 'Which key ring and key, and in which location must it live?' },
      w: ['encrypt', 'encryption', 'kms', 'key', 'keys', 'hsm', 'cmek'] },
    model: { t: 'Call a hosted AI model', a: ['Amazon Bedrock', 'Many vendors\u2019 models behind one API, per region.'], z: ['Microsoft Foundry', 'Model deployments you create in a Foundry resource, per region.'], g: ['Gemini Enterprise Agent Platform', 'Formerly Vertex AI. Models per location in a project.'],
      d: 'Each catalogue is different and each region holds a subset. Check the exact model in the exact region from the customer\u2019s own account.',
      q: { aws: 'Is model access enabled in your account, in which region, and what is the tokens per minute quota?', azure: 'Who creates the model deployment, in which region, and with what quota?', gcp: 'Which project and location, and is the model enabled there?' },
      w: ['model', 'models', 'llm', 'ai', 'chat', 'embedding', 'embeddings', 'gpt', 'claude', 'gemini', 'prompt'] },
    private: { t: 'Reach a cloud service without the internet', a: ['PrivateLink', 'An interface VPC endpoint with a private IP.'], z: ['Private Endpoint', 'A private IP for the service inside the VNet.'], g: ['Private Service Connect', 'An endpoint in the VPC for Google APIs or a service.'],
      d: 'All three give the service a private address inside the customer network, and all three need DNS that maps the public name to it.',
      q: { aws: 'Which VPC and subnets, and who creates the endpoint and its private DNS?', azure: 'Which VNet and subnet, and is the private DNS zone linked already?', gcp: 'Which VPC network, and who sets up the endpoint and DNS?' },
      w: ['private', 'endpoint', 'privatelink', 'internet', 'network', 'egress', 'offline', 'vpc', 'vnet'] },
    k8s: { t: 'Run containers on managed Kubernetes', a: ['EKS', 'Managed control plane, node groups or Fargate.'], z: ['AKS', 'Managed control plane, node pools.'], g: ['GKE', 'Standard or Autopilot clusters.'],
      d: 'Pod credentials differ: EKS Pod Identity or IRSA on AWS, Microsoft Entra Workload ID on Azure, Workload Identity Federation on GKE.',
      q: { aws: 'Which cluster and namespace, and how do pods get an IAM role?', azure: 'Which cluster and namespace, and is workload identity turned on?', gcp: 'Standard or Autopilot, and which Kubernetes service account maps to which Google service account?' },
      w: ['kubernetes', 'k8s', 'cluster', 'pod', 'pods', 'container', 'containers', 'helm'] },
    db: { t: 'A managed Postgres database', a: ['RDS or Aurora', 'Managed Postgres with backups and replicas.'], z: ['Database for PostgreSQL', 'Flexible server, managed backups.'], g: ['Cloud SQL or AlloyDB', 'Managed Postgres, AlloyDB for heavier loads.'],
      d: 'Versions and extensions such as pgvector differ per service and per version, so check the exact list before you depend on one.',
      q: { aws: 'May we have our own database, or a schema in yours, and is pgvector allowed?', azure: 'Which server, which version, and is the extension on the allow list?', gcp: 'Cloud SQL or AlloyDB, which version, and through private IP only?' },
      w: ['database', 'db', 'postgres', 'postgresql', 'sql', 'table', 'tables', 'rows', 'pgvector'] }
  };
  const CLOUD = { aws: 'AWS', azure: 'Azure', gcp: 'Google Cloud' };
  function match(text) {
    const ws = FDZ.words(text), score = {};
    Object.entries(NEEDS).forEach(([k, n]) => { score[k] = ws.filter(w => n.w.includes(w)).length; });
    const best = Object.keys(score).sort((a, b) => score[b] - score[a])[0];
    return score[best] ? { k: best, hits: ws.filter(w => NEEDS[best].w.includes(w)) } : null;
  }
  CW.trace('fdcloudrosetta', {
    title: 'Cloud Rosetta stone: one need, three names',
    sub: 'Pick a need, or describe your own in a few words. Each Step names the service on AWS, Azure and Google Cloud, then the one difference that bites, then the question to ask the customer whose cloud you will install in.',
    ask: 'Your app stores PDFs in S3. The new customer only runs Azure. Do you rewrite the app, and what do you ask their cloud team on day one?',
    rule: 'SAME NEED, DIFFERENT NAME \u2192 LEARN THE IDEA, KEEP THE TABLE, ASK ABOUT THE DIFFERENCE',
    take: f => { const e = f[f.length - 1]; return `${NEEDS[e.k].t}: ${NEEDS[e.k].a[0]}, ${NEEDS[e.k].z[0]}, ${NEEDS[e.k].g[0]}. The idea carries over. The difference and the customer\u2019s own rules are what you ask about.`; },
    W: 660, H: 420,
    params: [
      { k: 'need', label: 'Need', type: 'select', v: 'store', opts: Object.entries(NEEDS).map(([k, n]) => [k, n.t]).concat([['mine', 'My own need (type it below)']]) },
      { k: 'words', label: 'Describe the need in a few words', type: 'text', v: 'store the uploaded claim PDFs' },
      { k: 'cloud', label: 'The customer runs', type: 'select', v: 'azure', opts: Object.entries(CLOUD) }
    ],
    change(z, k) { if (k === 'words' && z.p.need !== 'mine') z.set({ need: 'mine' }); },
    tips: [
      { t: 'Play file storage for an Azure customer. Notice the extra storage account layer.', set: { need: 'store', cloud: 'azure' }, play: true },
      { t: 'Type your own need, for example: run background jobs from a message queue.', set: { need: 'mine', words: 'run background jobs from a message queue', cloud: 'gcp' }, play: true },
      { t: 'Try a hosted AI model for an AWS customer. The region decides what is on the shelf.', set: { need: 'model', cloud: 'aws' }, play: true }
    ],
    code: {
      python: `def translate(need, cloud):
@n     aws, azure, gcp = NAMES[need]
@a     print("AWS:", aws)
@z     print("Azure:", azure)
@g     print("Google Cloud:", gcp)
@d     print("Watch out:", DIFFERENCE[need])
@q     return ASK[need][cloud]`,
      typescript: `function translate(need: string, cloud: string): string {
@n   const [aws, azure, gcp] = NAMES[need];
@a   console.log("AWS:", aws);
@z   console.log("Azure:", azure);
@g   console.log("Google Cloud:", gcp);
@d   console.log("Watch out:", DIFFERENCE[need]);
@q   return ASK[need][cloud];
}`
    },
    frames(p) {
      let k = p.need, intro;
      if (k === 'mine') {
        const m = match(p.words);
        if (!m) throw new Error('No need matched those words. Use words such as files, queue, secrets, keys, model, private, kubernetes or database.');
        k = m.k;
        intro = `You wrote <b>${FDZ.esc(p.words)}</b>. The words <b>${m.hits.join(', ')}</b> point to the need: <b>${NEEDS[k].t}</b>.`;
      } else intro = `The need: <b>${NEEDS[k].t}</b>. Every cloud has a service for it.`;
      const n = NEEDS[k];
      const fr = [{ ph: 0, say: intro, calc: `need = ${n.t}`, line: 'n' }];
      fr.push({ ph: 1, say: `On AWS it is <b>${n.a[0]}</b>. ${n.a[1]}`, calc: `AWS: ${n.a[0]}`, line: 'a' });
      fr.push({ ph: 2, say: `On Azure it is <b>${n.z[0]}</b>. ${n.z[1]}`, calc: `Azure: ${n.z[0]}`, line: 'z' });
      fr.push({ ph: 3, say: `On Google Cloud it is <b>${n.g[0]}</b>. ${n.g[1]}`, calc: `Google Cloud: ${n.g[0]}`, line: 'g' });
      fr.push({ ph: 4, say: `The difference that bites: ${n.d}`, calc: 'watch out: one difference', line: 'd' });
      fr.push({ ph: 5, say: `The customer runs <b>${CLOUD[p.cloud]}</b>, so you ask their cloud team: <b>${n.q[p.cloud]}</b>`, calc: `ask ${CLOUD[p.cloud]} team`, line: 'q' });
      fr.forEach(f => { f.k = k; });
      return fr;
    },
    paint(z, f) {
      const n = NEEDS[f.k], p = z.p;
      FDZ.node(z, 16, 12, z.W - 32, 54, 'The need', n.t, { on: true, col: 'accent' });
      const cols = [['aws', 'AWS', n.a], ['azure', 'Azure', n.z], ['gcp', 'Google Cloud', n.g]];
      const w = (z.W - 32 - 2 * 12) / 3;
      cols.forEach(([ck, name, sv], i) => {
        const x = 16 + i * (w + 12), y = 80;
        if (f.ph < i + 1) { FDZ.node(z, x, y, w, 118, name, 'next step', { dim: true, dash: [5, 4] }); return; }
        const theirs = ck === p.cloud;
        FDZ.node(z, x, y, w, 118, name, '', { on: f.ph === i + 1 || theirs, col: theirs ? 'green' : 'purple', tag: theirs ? 'their cloud' : '' });
        z.g.save(); MLZ.wrap(z.g, sv[0], x + 8, y + 40, w - 16, { s: 14, b: true, c: z.col.ink, lh: 17 }); z.g.restore();
        MLZ.wrap(z.g, sv[1], x + 8, y + 76, w - 16, { s: 11, c: z.col.ink2, lh: 14 });
      });
      if (f.ph >= 4) FDZ.node(z, 16, 212, z.W - 32, 72, 'The difference that bites', n.d, { on: f.ph === 4, col: 'orange' });
      if (f.ph >= 5) {
        FDZ.node(z, 16, 294, z.W - 32, 74, 'Ask the ' + CLOUD[p.cloud] + ' team', n.q[p.cloud], { on: true, col: 'green' });
        FDZ.banner(z, `${CLOUD[p.cloud]}: ${n[p.cloud === 'aws' ? 'a' : p.cloud === 'azure' ? 'z' : 'g'][0]}`, true);
      }
    }
  });
})();

/* =====================================================================================================
   5.2  Region check: filter made up regions by residency, model, private endpoint and quota
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const REG = [
    { n: 'EU 1', zn: 'eu', m: ['L', 'M', 'S'], q: 300, pe: true },
    { n: 'EU 2', zn: 'eu', m: ['M', 'S'], q: 150, pe: true },
    { n: 'UK 1', zn: 'uk', m: ['M', 'S'], q: 100, pe: false },
    { n: 'US 1', zn: 'us', m: ['L', 'M', 'S'], q: 400, pe: true },
    { n: 'US 2', zn: 'us', m: ['L', 'S'], q: 200, pe: false },
    { n: 'APAC 1', zn: 'apac', m: ['M', 'S'], q: 200, pe: true }
  ];
  const ZONE = { eu: 'Data must stay in the EU', uk: 'Data must stay in the UK', us: 'Data must stay in the US', any: 'No residency rule' };
  const MODEL = { L: 'Model L, the large one you demoed', M: 'Model M, medium', S: 'Model S, small and cheap' };
  const FIX = {
    zone: 'No region exists in that zone in this made up catalogue. Ask whether a nearby approved zone is allowed, in writing.',
    model: 'The model is not offered where the data may live. Show eval results for the best in region model and let the customer choose.',
    pe: 'No remaining region offers a private endpoint for the service. Ask the network team whether a different path is approved, or wait for support.',
    quota: 'Every remaining region has too little quota. Ask for an increase weeks before go live, consider provisioned capacity, or queue the peak.'
  };
  CW.trace('fdcloudregion', {
    title: 'Region check: where can this deployment live?',
    sub: 'Set the residency rule, the model, whether a private endpoint is required and the peak tokens per minute. Each Step applies one filter to six made up regions and greys out the ones that fail, until the regions that remain are left, or none.',
    ask: 'The demo used the large model in a US region. The customer\u2019s lawyer says the data must stay in the UK. Can you still ship the same thing?',
    rule: 'RESIDENCY \u2192 MODEL \u2192 PRIVATE ENDPOINT \u2192 QUOTA. A REGION MUST PASS ALL FOUR',
    take: f => { const e = f[f.length - 1]; return e.left.length ? `${e.left.join(', ')} can host it. Check the real availability and quota from the customer\u2019s own account before you promise anything.` : `No region passes. ${FIX[e.killer]}`; },
    W: 660, H: 400,
    params: [
      { k: 'zone', label: 'Residency rule', type: 'select', v: 'uk', opts: Object.entries(ZONE) },
      { k: 'model', label: 'Model', type: 'select', v: 'L', opts: Object.entries(MODEL) },
      { k: 'pe', label: 'Private endpoint required (no internet)', type: 'check', v: true },
      { k: 'tpm', label: 'Peak tokens per minute (thousands)', type: 'range', min: 50, max: 450, step: 10, v: 120 }
    ],
    tips: [
      { t: 'Play the UK rule with the large model. The model filter empties the list.', set: { zone: 'uk', model: 'L', pe: true, tpm: 120 }, play: true },
      { t: 'EU rule, medium model, 120 thousand tokens per minute. Two regions pass.', set: { zone: 'eu', model: 'M', pe: true, tpm: 120 }, play: true },
      { t: 'EU rule, large model, 350 thousand tokens per minute. Quota is the last wall.', set: { zone: 'eu', model: 'L', pe: true, tpm: 350 }, play: true }
    ],
    code: {
      python: `def regions(rule, model, private, tpm):
@s     left = ALL_REGIONS
@z     left = [r for r in left if rule == "any" or r.zone == rule]
@m     left = [r for r in left if model in r.models]
@p     left = [r for r in left if not private or r.private_endpoint]
@q     left = [r for r in left if r.quota_tpm >= tpm]
@r     return left`,
      typescript: `function regions(rule: string, model: string, priv: boolean, tpm: number): Region[] {
@s   let left = ALL_REGIONS;
@z   left = left.filter(r => rule === "any" || r.zone === rule);
@m   left = left.filter(r => r.models.includes(model));
@p   left = left.filter(r => !priv || r.privateEndpoint);
@q   left = left.filter(r => r.quotaTpm >= tpm);
@r   return left;
}`
    },
    frames(p) {
      const out = {};
      let left = REG.map(r => r.n), killer = '';
      const fr = [{ ph: 0, out: {}, say: 'Six made up regions. Each offers some models, some quota in thousands of tokens per minute, and maybe a private endpoint. Four filters decide where the deployment may live.', calc: `candidates = ${left.length}`, line: 's' }];
      const apply = (key, test, ph, line, msg) => {
        const before = left.length;
        REG.forEach(r => { if (left.includes(r.n) && !test(r)) out[r.n] = key; });
        left = REG.filter(r => !out[r.n]).map(r => r.n);
        if (before && !left.length && !killer) killer = key;
        fr.push({ ph, out: Object.assign({}, out), say: msg(before - left.length) + ` ${left.length} left${left.length ? ': ' + left.join(', ') : ''}.`, calc: `after ${({ zone: 'residency', model: 'model', pe: 'private endpoint', quota: 'quota' })[key]}: ${left.length} left`, line });
      };
      apply('zone', r => p.zone === 'any' || r.zn === p.zone, 1, 'z', k => `Residency: <b>${ZONE[p.zone]}</b>. ${k} region${k === 1 ? '' : 's'} removed.`);
      apply('model', r => r.m.includes(p.model), 2, 'm', k => `Model: <b>${MODEL[p.model]}</b>. ${k} more removed because the model is not offered there.`);
      apply('pe', r => !p.pe || r.pe, 3, 'p', k => p.pe ? `Private endpoint required. ${k} more removed.` : 'No private endpoint needed, so nothing is removed.');
      apply('quota', r => r.q >= p.tpm, 4, 'q', k => `Peak load is <b>${p.tpm} thousand tokens per minute</b>. ${k} more removed for low quota.`);
      if (!left.length && !killer) killer = 'zone';
      fr.push({ ph: 5, out: Object.assign({}, out), say: left.length ? `<b>${left.join(', ')}</b> pass all four filters.` : `<b>No region passes.</b> The ${killer} filter removed the last one. ${FIX[killer]}`, calc: left.length ? `result = ${left.join(', ')}` : 'result = none', line: 'r' });
      fr.forEach(f => { f.left = left; f.killer = killer; });
      return fr;
    },
    paint(z, f) {
      const c = z.col, p = z.p;
      const cw = (z.W - 32 - 5 * 10) / 6, y = 30, h = 196;
      D.text(z.g, 'Made up regions', 16, 20, { s: 12.5, b: true, c: c.ink2 });
      const LAB = { zone: 'wrong zone', model: 'no model', pe: 'no private link', quota: 'low quota' };
      REG.forEach((r, i) => {
        const x = 16 + i * (cw + 10), gone = f.out[r.n], pass = f.ph >= 5 && !gone;
        MLZ.rr(z.g, x, y, cw, h, 10, { fill: gone ? c.bg : FDZ.tint(z, pass ? 'green' : 'accent', pass ? 0.3 : 0.14), stroke: pass ? FDZ.col(z, 'green') : gone ? c.line : FDZ.col(z, 'accent'), w: pass ? 2.6 : 1.2, dash: gone ? [5, 4] : undefined });
        D.text(z.g, r.n, x + cw / 2, y + 22, { a: 'center', s: 13.5, b: true, c: gone ? c.ink2 : c.ink });
        const rows = [['zone', r.zn.toUpperCase(), 1], ['models', r.m.join(' '), 2], ['private', r.pe ? 'yes' : 'no', 3], ['quota', r.q + 'k', 4]];
        rows.forEach(([k, v, ph], j) => {
          const yy = y + 48 + j * 34, lit = f.ph === ph && !(gone && gone !== ['zone', 'model', 'pe', 'quota'][ph - 1] && f.out[r.n]);
          D.text(z.g, k, x + cw / 2, yy, { a: 'center', s: 10.5, c: c.ink2 });
          D.text(z.g, v, x + cw / 2, yy + 15, { a: 'center', s: MLZ.fit(z.g, v, cw - 8, 12.5, { b: true }), b: true, c: gone ? c.ink2 : lit ? FDZ.col(z, 'orange') : c.ink });
        });
        if (gone) FDZ.pill(z, x + (cw - MLZ.tw(z.g, LAB[gone], { s: 10, b: true }) - 16) / 2, y + h - 28, LAB[gone], 'red', { s: 10 });
      });
      const fy = 240, fw = (z.W - 32 - 3 * 10) / 4;
      const filt = [['Residency', ZONE[p.zone]], ['Model', 'Model ' + p.model], ['Private endpoint', p.pe ? 'required' : 'not needed'], ['Quota', p.tpm + 'k tokens per min']];
      filt.forEach(([t, b], i) => {
        const x = 16 + i * (fw + 10);
        if (f.ph < i + 1) FDZ.node(z, x, fy, fw, 64, t, 'next step', { dim: true, dash: [5, 4] });
        else FDZ.node(z, x, fy, fw, 64, t, b, { on: f.ph === i + 1, col: 'orange' });
      });
      if (f.ph >= 5) {
        FDZ.node(z, 16, 314, z.W - 32, 40, f.left.length ? 'Can host it: ' + f.left.join(', ') : 'No region passes, blocked by ' + ({ zone: 'residency', model: 'the model', pe: 'private endpoint', quota: 'quota' })[f.killer], '', { on: true, col: f.left.length ? 'green' : 'red' });
        FDZ.banner(z, f.left.length ? `${f.left.length} region${f.left.length === 1 ? '' : 's'} pass all four filters` : 'Go back to the customer with options', !!f.left.length);
      }
    }
  });
})();

/* =====================================================================================================
   5.3  Offline bundle: pack images, chart, weights, scanner database, SBOM and checksums, then pick the media
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const MEDIA = { usb64: ['USB drive, 64 GB', 64], disc25: ['Blu-ray discs, 25 GB each', 25], disc100: ['BD-XL discs, 100 GB each', 100] };
  const gb = v => v >= 10 ? v.toFixed(1) : v >= 1 ? v.toFixed(2) : v.toFixed(3);
  CW.trace('fdprembundle', {
    title: 'Offline bundle: what goes in the case?',
    sub: 'Set the number of app images, the model size and bits, whether the scanner database travels, and the media the site accepts. Each Step adds one part to the bundle with its size, then seals it with checksums and works out how many pieces of media you need.',
    ask: 'A defence site has no internet and accepts only discs that pass a scan. What exactly do you carry in, and will it fit?',
    rule: 'EVERYTHING THE SITE NEEDS GOES IN THE BUNDLE, AND EVERY FILE GETS A CHECKSUM',
    take: f => { const e = f[f.length - 1]; return `${gb(e.total)} GB on ${e.pieces} \u00d7 ${MEDIA[e.media][0].split(',')[0]}. The model weights are ${Math.round(e.wshare * 100)} percent of it, so the bits per weight decide the bundle as much as the GPU fit.${e.db ? '' : ' Without the scanner database the site cannot check for new CVEs offline.'}`; },
    W: 660, H: 400,
    params: [
      { k: 'imgs', label: 'App images (about 0.3 GB each)', min: 1, max: 8, v: 4 },
      { k: 'params', label: 'Model size', type: 'select', v: '32', opts: [['8', '8 billion parameters'], ['32', '32 billion parameters'], ['70', '70 billion parameters']] },
      { k: 'bits', label: 'Bits per weight', type: 'select', v: '8', opts: [['16', '16 bit'], ['8', '8 bit'], ['4', '4 bit']] },
      { k: 'db', label: 'Include the scanner database (about 1 GB here)', type: 'check', v: true },
      { k: 'media', label: 'Media the site accepts', type: 'select', v: 'disc25', opts: Object.entries(MEDIA).map(([k, m]) => [k, m[0]]) }
    ],
    tips: [
      { t: 'Play a 32B model at 8 bit on 25 GB discs. The weights decide the disc count.', set: { imgs: 4, params: '32', bits: '8', db: true, media: 'disc25' }, play: true },
      { t: 'Same model at 4 bit. Half the weights, fewer discs.', set: { imgs: 4, params: '32', bits: '4', db: true, media: 'disc25' }, play: true },
      { t: 'A 70B model at 16 bit on a 64 GB USB drive. One file is bigger than the drive.', set: { imgs: 4, params: '70', bits: '16', db: true, media: 'usb64' }, play: true }
    ],
    code: {
      python: `def build_bundle(images, model, bits, db, media_gb):
@s     parts = []
@i     parts += [(img, 0.3) for img in images]
@c     parts.append(("chart", 0.001))
@w     parts.append(("weights", model * bits / 8))
@d     if db: parts.append(("scanner db", 1.0))
@b     parts.append(("sbom and licences", 0.01))
@k     write_sha256sums(parts); sign("SHA256SUMS")
@m     total = sum(size for _, size in parts)
@m2    return math.ceil(total / media_gb)`,
      typescript: `function buildBundle(images: string[], model: number, bits: number, db: boolean, mediaGb: number): number {
@s   const parts: [string, number][] = [];
@i   for (const img of images) parts.push([img, 0.3]);
@c   parts.push(["chart", 0.001]);
@w   parts.push(["weights", model * bits / 8]);
@d   if (db) parts.push(["scanner db", 1.0]);
@b   parts.push(["sbom and licences", 0.01]);
@k   writeSha256sums(parts); sign("SHA256SUMS");
@m   const total = parts.reduce((a, p) => a + p[1], 0);
@m2  return Math.ceil(total / mediaGb);
}`
    },
    frames(p) {
      const n = Math.round(p.imgs), P = +p.params, B = +p.bits, cap = MEDIA[p.media][1];
      const w = P * B / 8, img = n * 0.3;
      const parts = [];
      let total = 0;
      const fr = [{ ph: 0, parts: [], total: 0, say: `An empty bundle. The site has no internet, so anything not in here does not exist for them. The media: <b>${MEDIA[p.media][0]}</b>.`, calc: 'total = 0 GB', line: 's' }];
      const add = (name, size, col, say, line) => { parts.push({ name, size, col }); total += size; fr.push({ ph: parts.length, parts: parts.slice(), total, say, calc: `+ ${name} ${gb(size)} GB, total ${gb(total)} GB`, line }); };
      add(`${n} app image${n === 1 ? '' : 's'}`, img, 'accent', `Add ${n} container image${n === 1 ? '' : 's'}, saved by digest as archive files with skopeo. About ${gb(img)} GB.`, 'i');
      add('Helm chart and offline values', 0.001, 'purple', 'Add the Helm chart and the offline values file. Tiny, but without it nobody knows how to install the images.', 'c');
      add(`model weights, ${P}B at ${B} bit`, w, 'orange', `Add the model weights: ${P} billion weights \u00d7 ${B} bits \u00f7 8 = <b>${gb(w)} GB</b>, plus the model\u2019s licence file.`, 'w');
      if (p.db) add('scanner database', 1, 'teal', 'Add the vulnerability database, so the site can scan these images for known CVEs with no network.', 'd');
      else fr.push({ ph: parts.length + 0.5, parts: parts.slice(), total, say: 'No scanner database. The site can install, but cannot check the images against new CVEs until the next bundle.', calc: 'scanner db skipped', line: 'd' });
      add('SBOM and licence files', 0.01, 'green', 'Add an SBOM per image and every licence notice. The site\u2019s security and legal teams read these before approving the install.', 'b');
      fr.push({ ph: 8, parts: parts.slice(), total, seal: true, say: `Seal it: a sha256 checksum for each of the ${parts.length} parts goes into SHA256SUMS, and that list is signed. The site verifies the signature and every checksum before loading anything.`, calc: `SHA256SUMS for ${parts.length} parts, signed`, line: 'k' });
      const pieces = Math.ceil(total / cap), tooBig = w > cap;
      fr.push({ ph: 9, parts: parts.slice(), total, seal: true, pieces, tooBig, say: `${gb(total)} GB \u00f7 ${cap} GB = <b>${pieces} piece${pieces === 1 ? '' : 's'}</b> of media.${tooBig ? ` The weights file alone is ${gb(w)} GB, bigger than one piece, so split it into parts and list every part in SHA256SUMS.` : ''}`, calc: [`${gb(total)} / ${cap} = ${(total / cap).toFixed(2)}`, `round up = ${pieces}`], line: ['m', 'm2'] });
      fr.forEach(f => { f.pieces = pieces; f.media = p.media; f.db = p.db; f.wshare = w / total; f.final = total; });
      fr[fr.length - 1].total = total;
      return fr;
    },
    paint(z, f) {
      const c = z.col, X = 16, Wl = 400, rh = 40;
      D.text(z.g, 'The bundle', X, 22, { s: 12.5, b: true, c: c.ink2 });
      const big = Math.max(...f.parts.map(q => q.size), 1);
      f.parts.forEach((q, i) => {
        const y = 32 + i * (rh + 6), last = i === f.parts.length - 1 && !f.seal;
        MLZ.rr(z.g, X, y, Wl, rh, 8, { fill: FDZ.tint(z, q.col, last ? 0.34 : 0.16), stroke: last ? FDZ.col(z, q.col) : c.line, w: last ? 2.2 : 1 });
        const bw = Math.max(4, (Wl - 190) * q.size / big);
        MLZ.rr(z.g, X + 180, y + 13, bw, 14, 4, { fill: FDZ.col(z, q.col) });
        D.text(z.g, q.name, X + 10, y + rh / 2 + 4, { s: MLZ.fit(z.g, q.name, 164, 12, { b: true }), b: true, c: c.ink });
        D.text(z.g, gb(q.size) + ' GB', X + Wl - 8, y + rh / 2 + 4, { a: 'right', s: 11.5, b: true, c: c.ink2 });
      });
      if (f.seal) {
        const y = 32 + f.parts.length * (rh + 6);
        FDZ.node(z, X, y, Wl, 36, 'SHA256SUMS and signature', '', { on: true, col: 'green', tag: 'sealed' });
      }
      const bx = 432, bw = z.W - bx - 14;
      FDZ.node(z, bx, 16, bw, 62, 'Media', MEDIA[z.p.media][0], { on: true, col: 'accent' });
      FDZ.meter(z, bx, 92, bw, 'Total', +f.total.toFixed(2), Math.max(f.final, 1), { lw: 46, col: 'orange', fmt: v => gb(v) + ' GB' });
      if (f.ph >= 9) {
        const cap = MEDIA[f.media][1], n = f.pieces, s = Math.min(30, (bw - 8) / Math.min(n, 6) - 6);
        for (let i = 0; i < Math.min(n, 6); i++) {
          const x = bx + 4 + i * (s + 6), y = 128;
          z.g.save(); z.g.strokeStyle = FDZ.col(z, 'accent'); z.g.lineWidth = 2; z.g.fillStyle = FDZ.tint(z, 'accent', 0.25);
          z.g.beginPath(); z.g.arc(x + s / 2, y + s / 2, s / 2, 0, Math.PI * 2); z.g.fill(); z.g.stroke();
          z.g.beginPath(); z.g.arc(x + s / 2, y + s / 2, 3, 0, Math.PI * 2); z.g.stroke(); z.g.restore();
        }
        if (n > 6) D.text(z.g, '+' + (n - 6) + ' more', bx + bw - 4, 148, { a: 'right', s: 11, b: true, c: c.ink2 });
        FDZ.node(z, bx, 172, bw, 96, `${n} \u00d7 ${cap} GB`, f.tooBig ? 'The weights file is bigger than one piece. Split it, and list every part in SHA256SUMS.' : 'Every file fits on the media. Log the chain of custody for each piece.', { on: true, col: f.tooBig ? 'orange' : 'green' });
        if (!f.db) FDZ.node(z, bx, 276, bw, 70, 'No scanner database', 'The site cannot scan for new CVEs offline.', { on: true, col: 'red' });
        FDZ.banner(z, `${gb(f.total)} GB, ${n} piece${n === 1 ? '' : 's'} of media, sealed with checksums`, !f.tooBig && f.db);
      }
    }
  });
})();

/* =====================================================================================================
   5.3  No egress test: run the app with the network off, list every call that tries to leave, then fix each one
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const CALLS = {
    tok: ['Tokenizer download on first use', 'huggingface.co', 'Start up hangs, then a connection error', 'Ship the tokenizer in the bundle, set HF_HUB_OFFLINE=1'],
    tel: ['Usage telemetry', 'telemetry.vendor.example', 'Blocked attempts in the firewall log every 5 minutes', 'telemetry.enabled: false in the values file'],
    upd: ['Update check', 'updates.vendor.example', 'A slow start and a warning banner', 'updateCheck.enabled: false, show the bundle version'],
    cdn: ['Web fonts and scripts from a CDN', 'fonts.cdn.example', 'The web page looks broken', 'Bundle the fonts and scripts with the web app'],
    lic: ['Licence server check', 'licence.vendor.example', 'The app refuses to start', 'An offline signed licence file'],
    fb: ['Hosted model fallback when busy', 'api.model-provider.example', 'Errors only at the busy hour', 'hostedFallback: false, queue requests instead']
  };
  const KEYS = Object.keys(CALLS);
  CW.trace('fdpremegress', {
    title: 'No egress test: what tries to call home?',
    sub: 'Tick the features your build still has. Step 1 starts the app with no network. The next Steps list each call that tries to leave and what the site would see. Then each fix is applied, and the last Step runs the app again to prove nothing leaves.',
    ask: 'Your app works perfectly in the cloud. On the disconnected site it takes four minutes to start and the security team reports blocked connections. What is trying to get out?',
    rule: 'RUN WITH THE NETWORK OFF. EVERY BLOCKED ATTEMPT IS A BUG TO FIX AT THE SOURCE',
    take: f => { const e = f[f.length - 1]; return e.n ? `${e.n} hidden caller${e.n === 1 ? '' : 's'} found and fixed at the source. Keep this test in the release pipeline, because every new library can add one.` : 'Nothing tried to leave. Keep this test in the release pipeline, because every new library can add a caller.'; },
    W: 660, H: 420,
    params: KEYS.map(k => ({ k, label: CALLS[k][0], type: 'check', v: ['tok', 'tel', 'cdn', 'fb'].includes(k) })),
    tips: [
      { t: 'Play the default build: four hidden callers.', set: { tok: true, tel: true, upd: false, cdn: true, lic: false, fb: true }, play: true },
      { t: 'Tick all six. The licence server check alone stops the app from starting on site.', set: { tok: true, tel: true, upd: true, cdn: true, lic: true, fb: true }, play: true },
      { t: 'Untick everything. A clean build passes on the first run.', set: { tok: false, tel: false, upd: false, cdn: false, lic: false, fb: false }, play: true }
    ],
    code: {
      python: `def no_egress_test(app):
@s     box = start(app, network="none")
@c     blocked = box.outbound_attempts()
@b     for call in blocked:
@b2        print("BLOCKED", call.feature, call.host)
@f     for call in blocked:
@f2        fix_at_source(call.feature)
@r     box = start(app, network="none")
@r2    assert box.outbound_attempts() == []`,
      typescript: `function noEgressTest(app: App): void {
@s   let box = start(app, { network: "none" });
@c   const blocked = box.outboundAttempts();
@b   for (const call of blocked) {
@b2    console.log("BLOCKED", call.feature, call.host);
   }
@f   for (const call of blocked) {
@f2    fixAtSource(call.feature);
   }
@r   box = start(app, { network: "none" });
@r2  if (box.outboundAttempts().length) throw new Error("egress");
}`
    },
    frames(p) {
      const on = KEYS.filter(k => p[k]);
      const st = {};
      const fr = [{ ph: 0, st: {}, say: 'Start the app in a sandbox with <b>no network</b>, the same as <code>docker run --network none</code> or a deny all egress policy. Watch every connection it tries to open.', calc: 'network = none', line: 's' }];
      on.forEach((k, i) => {
        st[k] = 'blocked';
        fr.push({ ph: 1, st: Object.assign({}, st), cur: k, say: `Blocked: <b>${CALLS[k][0]}</b> tried to reach <code>${CALLS[k][1]}</code>. On site: ${CALLS[k][2].toLowerCase()}.`, calc: `blocked ${i + 1}: ${CALLS[k][1]}`, line: ['c', 'b', 'b2'] });
      });
      if (!on.length) fr.push({ ph: 1, st: {}, say: 'No connection was attempted. The build is already clean.', calc: 'blocked = 0', line: 'c' });
      on.forEach(k => {
        st[k] = 'fixed';
        fr.push({ ph: 2, st: Object.assign({}, st), cur: k, say: `Fix at the source: <b>${CALLS[k][3]}</b>. Blocking it at the firewall alone would leave the error in the app.`, calc: `fixed: ${CALLS[k][0].toLowerCase()}`, line: ['f', 'f2'] });
      });
      fr.push({ ph: 3, st: Object.assign({}, st), say: `Run again with no network. <b>0 attempts.</b> Hand the security team this run and the empty firewall log as evidence.`, calc: 'rerun: blocked = 0', line: ['r', 'r2'] });
      fr.forEach(f => { f.n = on.length; f.on = on; });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      FDZ.node(z, 16, 30, 176, 110, 'Your app', 'Running in a sandbox with no network', { on: true, col: f.ph >= 3 ? 'green' : 'accent' });
      const wx = 210;
      D.line(z.g, wx, 22, wx, 350, FDZ.col(z, 'red'), 3, [8, 5]);
      D.text(z.g, 'no egress', wx, 16, { a: 'center', s: 11.5, b: true, c: FDZ.col(z, 'red') });
      const rx = 226, rw = z.W - rx - 14, rh = 48;
      const rows = f.on.length ? f.on : [];
      if (!rows.length && f.ph >= 1) FDZ.node(z, rx, 30, rw, 60, 'No outbound attempts', 'Nothing in this build tries to leave.', { on: true, col: 'green' });
      rows.forEach((k, i) => {
        const y = 30 + i * (rh + 6), s = f.st[k];
        if (!s) { FDZ.node(z, rx, y, rw, rh, 'not reached yet', '', { dim: true, dash: [5, 4] }); return; }
        const fixed = s === 'fixed';
        FDZ.node(z, rx, y, rw, rh, CALLS[k][0] + '  \u2192  ' + CALLS[k][1], fixed ? CALLS[k][3] : CALLS[k][2], { on: f.cur === k, col: fixed ? 'green' : 'red', tag: fixed ? 'FIXED' : 'BLOCKED', s: 10.5 });
        if (!fixed) D.arrow(z.g, 192, 85, rx - 4, y + rh / 2, FDZ.col(z, 'red'), 1.2);
      });
      FDZ.meter(z, 16, 160, 180, 'Blocked', rows.filter(k => f.st[k] === 'blocked').length, Math.max(rows.length, 1), { lw: 56, col: 'red' });
      FDZ.meter(z, 16, 186, 180, 'Fixed', rows.filter(k => f.st[k] === 'fixed').length, Math.max(rows.length, 1), { lw: 56, col: 'green' });
      if (f.ph >= 3) {
        FDZ.node(z, 16, 218, 176, 100, 'Rerun: 0 attempts', 'Keep this test in every release pipeline.', { on: true, col: 'green' });
        FDZ.banner(z, f.n ? `${f.n} hidden caller${f.n === 1 ? '' : 's'} fixed, rerun clean` : 'Clean on the first run', true);
      }
    }
  });
})();
