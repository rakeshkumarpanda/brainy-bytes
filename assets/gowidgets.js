/* ===== Go Programming animations.
   Every animation is a step by step trace built on MLZ.trace (assets/mlwidgets.js). It starts empty. Each press of
   Step adds one piece of the picture and explains it in plain words under the picture, and assets/voiceteach.js
   reads that line aloud when the voice is on. Reset puts every setting back. Every value is worked out in the page
   from the reader's own input, following the rules of the Go language and runtime. ===== */
const GOZ = (() => {
  const { D, box, head, rr, fit, wrap } = MLZ;
  /* a row of boxes with arrows. st[i]: '', 'cur', 'ok', 'bad', 'off'. Returns x centres */
  function flow(z, names, y, st = [], o = {}) {
    const c = z.col, n = names.length, gap = o.gap || 14, x0 = o.x0 ?? 14, w = ((o.w || z.W - 28) - gap * (n - 1)) / n, h = o.h || 54;
    const xs = [];
    names.forEach((nm, i) => {
      const x = x0 + i * (w + gap), s = st[i] || '';
      const fill = s === 'bad' ? tint(z, c.red, 0.25) : s === 'ok' ? tint(z, c.green, 0.25) : s === 'cur' ? tint(z, c.cv, 0.22) : c.surf;
      rr(z.g, x, y, w, h, 10, { fill, stroke: s && s !== 'off' ? c.cv : c.line, w: s && s !== 'off' ? 2.2 : 1.2, dash: s === 'off' ? [5, 4] : undefined });
      const L = String(nm).split('\n');
      L.forEach((ln, k) => D.text(z.g, ln, x + w / 2, y + h / 2 + 5 + (k - (L.length - 1) / 2) * 16, { a: 'center', s: fit(z.g, ln, w - 10, 12.5, { b: k === 0 }), b: k === 0, c: s === 'off' ? c.ink2 : c.ink }));
      if (i < n - 1 && !o.noArrow) D.arrow(z.g, x + w + 2, y + h / 2, x + w + gap - 2, y + h / 2, c.ink2, 1.5);
      xs.push(x + w / 2);
    });
    return xs;
  }
  /* mix a colour with the surface so text stays readable in light and dark mode */
  function tint(z, col, a) {
    const hex = s => { const m = /^#?([\da-f]{2})([\da-f]{2})([\da-f]{2})$/i.exec(String(s).trim()); return m ? [1, 2, 3].map(i => parseInt(m[i], 16)) : null; };
    const rgb = s => { const m = /rgba?\(([^)]+)\)/.exec(String(s)); return m ? m[1].split(',').slice(0, 3).map(Number) : hex(s); };
    const A = rgb(col) || [14, 116, 144], B = rgb(z.col.surf) || [255, 255, 255];
    return `rgb(${A.map((v, i) => Math.round(v * a + B[i] * (1 - a))).join(',')})`;
  }
  /* a memory cell row: cells [{v, hl}] with index labels */
  function cells(z, vals, x, y, cw, o = {}) {
    const c = z.col;
    vals.forEach((v, i) => {
      const hl = o.hl && o.hl(i);
      const dim = o.dim && o.dim(i);
      box(z, x + i * cw, y, cw - 3, o.h || 34, v === undefined ? '' : String(v), { fill: hl ? tint(z, c.cv, 0.35) : dim ? c.bg : c.surf, mono: true, s: 12.5, b: hl, dash: dim ? [4, 3] : undefined, c: dim ? c.ink2 : c.ink });
      if (o.idx !== false) D.text(z.g, String((o.base || 0) + i), x + i * cw + (cw - 3) / 2, y + (o.h || 34) + 14, { a: 'center', s: 10.5, c: c.ink2, mono: true });
    });
  }
  /* a list of lines of text in a panel */
  function panel(z, x, y, w, h, title, rows, o = {}) {
    const c = z.col;
    rr(z.g, x, y, w, h, 10, { fill: o.fill || c.surf, stroke: c.line, w: 1.2 });
    let yy = y + 20;
    if (title) { D.text(z.g, title, x + 10, yy, { s: 12.5, b: true, c: c.ink2 }); yy += 20; }
    rows.forEach(r => {
      const t = typeof r === 'string' ? { t: r } : r;
      if (yy > y + h - 6) return;
      D.text(z.g, t.t, x + 12, yy, { s: fit(z.g, t.t, w - 24, t.s || 12.5, { mono: t.mono !== false }), mono: t.mono !== false, b: t.b, c: t.c || c.ink });
      yy += t.gap || 19;
    });
  }
  const words = s => String(s).split(/[\s,]+/).map(x => x.trim()).filter(Boolean);
  return { flow, tint, cells, panel, words, D, box, head, rr, fit, wrap };
})();

/* =====================================================================================================
   Foundations 1.1  what go build does: one source tree in, one native program out
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { flow, panel, D } = GOZ;
  const OS = { linux: ['Linux', ''], windows: ['Windows', '.exe'], darwin: ['macOS', ''] };
  trace('gobuild', {
    title: 'From main.go to a program you can copy anywhere',
    sub: 'Pick the computer you want to run on. Go compiles your code ahead of time into one native program with no runtime to install.',
    W: 620, H: 300,
    params: [
      { k: 'os', label: 'Target operating system (GOOS)', type: 'select', v: 'linux', opts: [['linux', 'Linux'], ['windows', 'Windows'], ['darwin', 'macOS']] },
      { k: 'arch', label: 'Target processor (GOARCH)', type: 'select', v: 'amd64', opts: [['amd64', 'amd64 (Intel and AMD)'], ['arm64', 'arm64 (Apple M chips, Raspberry Pi 4, phones)']] },
      { k: 'name', label: 'Program name', type: 'text', v: 'hello' }
    ],
    tips: [
      { t: 'Play it to see the four jobs the go command does for you.', play: true },
      { t: 'Pick Windows. The program gets .exe at the end, and you can build it on a Linux or Mac laptop. This is cross compiling.', set: { os: 'windows' }, play: true }
    ],
    frames(p) {
      const name = (String(p.name).trim() || 'hello').replace(/[^\w.-]/g, '');
      const [osName, ext] = OS[p.os];
      const file = name + ext;
      const cmd = `GOOS=${p.os} GOARCH=${p.arch} go build -o ${file} .`;
      return [
        { s: 0, say: `You type <code>${cmd}</code>. The go command reads every .go file of package main in the folder, plus every package they import.` },
        { s: 1, say: 'Step 1, parse: Go reads the text and builds a tree of the program. A missing brace or a typo in a keyword is caught here, before anything runs.' },
        { s: 2, say: 'Step 2, type check: Go makes sure every value is used with the right type, that every import and every variable is used, and that every function gets the arguments it expects. An unused variable is an error in Go, not a warning.' },
        { s: 3, say: `Step 3, compile: each package becomes machine code for ${p.arch}. Go caches compiled packages, so the second build is much faster.` },
        { s: 4, say: `Step 4, link: the machine code, the parts of the standard library you use and the small Go runtime (scheduler and garbage collector) are joined into <b>one file</b>: <code>${file}</code>.` },
        { s: 5, done: true, say: `Copy <code>${file}</code> to any ${osName} computer with a ${p.arch} processor and run it. Nothing else needs to be installed there, not even Go. This single file deploy is a big reason Docker, Kubernetes and Terraform are written in Go.` }
      ].map(f => ({ ...f, cmd, file, osName }));
    },
    paint(z, f) {
      const c = z.col;
      D.text(z.g, f.cmd, 14, 26, { s: 13, mono: true, b: true, c: c.ink });
      const st = [0, 1, 2, 3, 4].map(i => (f.s === i ? 'cur' : f.s > i ? 'ok' : 'off'));
      flow(z, ['main.go\nyour source', 'parse\nsyntax tree', 'type check\nrules', 'compile\nmachine code', 'link\none file'], 50, st);
      if (f.s >= 4) panel(z, 14, 130, 290, 150, 'Inside ' + f.file, ['your code', 'the packages you import', 'Go runtime: scheduler, GC', 'no Go needed to run it'], { fill: c.surf });
      if (f.s >= 5) panel(z, 318, 130, 288, 150, 'Runs on', [f.osName + ' (' + (f.os || '') + ')', 'just copy the file', 'starts in milliseconds', 'one file in a container'].filter(Boolean));
    }
  });
})();

/* =====================================================================================================
   Foundations 1.2  installing Go on each operating system
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { panel, flow } = GOZ;
  const STEPS = {
    windows: [
      ['Download', 'Open go.dev/dl and download the Windows installer go1.27.4.windows-amd64.msi (arm64 for Windows on ARM).'],
      ['Install', 'Double click the .msi and accept the defaults. Go goes to C:\\Program Files\\Go and the installer adds its bin folder to PATH.'],
      ['Or use winget', 'In PowerShell: winget install GoLang.Go'],
      ['Open a new terminal', 'Close and reopen PowerShell so it sees the new PATH.'],
      ['Check', 'go version  prints  go version go1.27.4 windows/amd64']
    ],
    darwin: [
      ['Download', 'Open go.dev/dl and download the macOS package: darwin-arm64.pkg for Apple M chips, darwin-amd64.pkg for Intel Macs.'],
      ['Install', 'Double click the .pkg. Go goes to /usr/local/go and /usr/local/go/bin is added to PATH.'],
      ['Or use Homebrew', 'In Terminal: brew install go'],
      ['Open a new terminal', 'Open a new Terminal window so it sees the new PATH.'],
      ['Check', 'go version  prints  go version go1.27.4 darwin/arm64']
    ],
    linux: [
      ['Download', 'curl -LO https://go.dev/dl/go1.27.4.linux-amd64.tar.gz (linux-arm64 for ARM boards).'],
      ['Remove an old Go', 'sudo rm -rf /usr/local/go  (never unpack over an old copy)'],
      ['Unpack', 'sudo tar -C /usr/local -xzf go1.27.4.linux-amd64.tar.gz'],
      ['Add to PATH', 'echo \'export PATH=$PATH:/usr/local/go/bin\' >> ~/.profile  then  source ~/.profile'],
      ['Check', 'go version  prints  go version go1.27.4 linux/amd64']
    ]
  };
  trace('goinstall', {
    title: 'Install Go step by step',
    sub: 'Pick your operating system. Each step says exactly what to type or click.',
    W: 620, H: 300,
    params: [{ k: 'os', label: 'Your computer', type: 'select', v: 'windows', opts: [['windows', 'Windows 10 or 11'], ['darwin', 'macOS'], ['linux', 'Linux (Ubuntu, Debian, Fedora and others)']] }],
    tips: [{ t: 'Play it for Windows, then pick macOS and Linux to compare.', play: true }, { t: 'Linux has one extra step: you add Go to PATH yourself.', set: { os: 'linux' }, play: true }],
    frames(p) {
      const L = STEPS[p.os];
      const fr = L.map((s, i) => ({ i, say: `<b>${s[0]}.</b> ${s[1].replace(/</g, '&lt;')}` }));
      fr.push({ i: L.length, done: true, say: 'Go is installed. Next set up your editor: install VS Code and its Go extension, which installs gopls (the Go language server) for autocomplete, go to definition and live error marks.' });
      return fr;
    },
    paint(z, f) {
      const L = STEPS[z.p.os];
      flow(z, L.map((s, i) => `${i + 1}\n${s[0]}`), 14, L.map((s, i) => (i === f.i ? 'cur' : i < f.i ? 'ok' : 'off')), { h: 56 });
      const rows = L.slice(0, f.i + 1).map((s, i) => ({ t: `${i + 1}. ${s[1]}`, s: 12, mono: false, c: i === f.i ? z.col.ink : z.col.ink2 }));
      if (f.done) rows.push({ t: 'Done. Editor next: VS Code + Go extension (gopls).', b: true, mono: false, c: z.col.green });
      panel(z, 14, 86, 592, 200, 'What you have done so far', rows);
    }
  });
})();
