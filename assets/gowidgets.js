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

/* =====================================================================================================
   Foundations 2.1  declaring variables: type, zero value and size in memory
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { panel, D, box, tint } = GOZ;
  const T = {
    int: ['0', 8, 'whole numbers, 64 bits on 64 bit computers'], int8: ['0', 1, '-128 to 127'], int32: ['0', 4, 'about plus or minus 2.1 billion'],
    int64: ['0', 8, 'about plus or minus 9.2 quintillion'], uint8: ['0', 1, '0 to 255, also called byte'], float64: ['0', 8, 'decimals, about 15 digits'],
    float32: ['0', 4, 'decimals, about 7 digits'], bool: ['false', 1, 'true or false'], string: ['""', 16, 'pointer plus length, text is stored elsewhere'],
    rune: ['0', 4, 'one Unicode character, same as int32'], byte: ['0', 1, 'same as uint8'], '[]int': ['nil', 24, 'pointer, length, capacity'],
    'map[string]int': ['nil', 8, 'pointer to a hash table'], '*int': ['nil', 8, 'an address'], error: ['nil', 16, 'interface: type plus value']
  };
  trace('gozero', {
    title: 'Every Go variable starts with a zero value',
    sub: 'Type variable names and their types, one per line, like  age int. Go gives each one a safe starting value and a fixed size.',
    W: 620, H: 320,
    params: [{ k: 'decl', label: 'Variables (name type)', type: 'area', v: 'age int\nprice float64\nok bool\nname string\nscores []int' }],
    tips: [{ t: 'Play it to see what Go fills in when you write var with no value.', play: true }, { t: 'Add a line  ch rune  and a line  m map[string]int  then play again.', set: { decl: 'ch rune\nm map[string]int\nb byte' }, play: true }],
    frames(p) {
      const rows = String(p.decl).split('\n').map(l => l.trim()).filter(Boolean).slice(0, 7).map(l => {
        const [n, t] = l.split(/\s+/);
        if (!t || !T[t]) throw new Error(`Write "name type" with a type from: ${Object.keys(T).join(', ')}`);
        if (!/^[A-Za-z_]\w*$/.test(n)) throw new Error(`${n} is not a valid Go name. Start with a letter or _.`);
        return { n, t, z: T[t][0], b: T[t][1], what: T[t][2] };
      });
      const fr = [{ k: 0, rows, say: 'In Go every variable has a type that never changes. If you do not give a value, Go does not leave rubbish in memory as C can. It fills in the <b>zero value</b> of the type.' }];
      rows.forEach((r, i) => fr.push({ k: i + 1, rows, say: `<code>var ${r.n} ${r.t}</code>: Go reserves ${r.b} byte${r.b > 1 ? 's' : ''} and stores <b>${r.z}</b>. ${r.t} holds ${r.what}.` }));
      const tot = rows.reduce((s, r) => s + r.b, 0);
      fr.push({ k: rows.length, rows, done: true, say: `All ${rows.length} variables are ready to use and take ${tot} bytes in total. Numbers start at 0, bool at false, string at the empty string, and slices, maps, pointers and errors at nil.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      D.text(z.g, 'name', 20, 26, { s: 12, b: true, c: c.ink2 }); D.text(z.g, 'type', 140, 26, { s: 12, b: true, c: c.ink2 }); D.text(z.g, 'zero value', 300, 26, { s: 12, b: true, c: c.ink2 }); D.text(z.g, 'bytes', 450, 26, { s: 12, b: true, c: c.ink2 });
      f.rows.forEach((r, i) => {
        const y = 38 + i * 38, on = i < f.k;
        box(z, 14, y, 110, 30, r.n, { mono: true, s: 13, b: true, fill: on ? tint(z, c.cv, 0.2) : c.surf, dash: on ? undefined : [4, 3] });
        D.text(z.g, r.t, 140, y + 20, { s: 13, mono: true, c: on ? c.ink : c.ink2 });
        if (on) {
          box(z, 300, y, 130, 30, r.z, { mono: true, s: 13, b: true, fill: tint(z, c.green, 0.2) });
          for (let k = 0; k < Math.min(r.b, 16); k++) D.rect(z.g, 450 + k * 9, y + 6, 7, 18, { fill: tint(z, c.cv, 0.5) });
          D.text(z.g, String(r.b), 600, y + 20, { s: 12, a: 'right', c: c.ink2 });
        }
      });
    }
  });
})();

/* =====================================================================================================
   Foundations 2.2  the three part for loop: init, condition, body, post
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint, panel } = GOZ;
  trace('goloop', {
    title: 'How a for loop runs, one check at a time',
    sub: 'for i := start; i < end; i += step { sum += i }. Change the numbers and watch Go check the condition before every pass.',
    W: 620, H: 300,
    params: [
      { k: 'a', label: 'start', type: 'range', v: 1, min: 0, max: 5 },
      { k: 'b', label: 'end (loop runs while i < end)', type: 'range', v: 6, min: 0, max: 12 },
      { k: 's', label: 'step', type: 'range', v: 2, min: 1, max: 4 }
    ],
    tips: [{ t: 'Play it. The condition is checked before every pass, including the last check that stops the loop.', play: true }, { t: 'Make end equal to start. The body never runs, because the first check is already false.', set: { a: 3, b: 3 }, play: true }],
    frames(p) {
      const fr = [];
      let i = p.a, sum = 0, n = 0;
      fr.push({ part: 0, i, sum, say: `<b>init</b> runs once: <code>i := ${p.a}</code>. sum starts at 0.` });
      for (;;) {
        const ok = i < p.b;
        fr.push({ part: 1, i, sum, ok, say: `<b>condition</b>: is ${i} &lt; ${p.b}? ${ok ? 'Yes, so the body runs.' : 'No, so the loop ends and Go moves to the line after it.'}` });
        if (!ok || n > 20) break;
        sum += i; n++;
        fr.push({ part: 2, i, sum, say: `<b>body</b>: sum += i, so sum = ${sum - i} + ${i} = <b>${sum}</b>. That was pass ${n}.` });
        i += p.s;
        fr.push({ part: 3, i, sum, say: `<b>post</b>: i += ${p.s}, so i is now ${i}. Back to the condition.` });
      }
      fr.push({ part: 4, i, sum, done: true, say: `The loop ran ${n} time${n === 1 ? '' : 's'} and sum is <b>${sum}</b>. Go has only one loop keyword, <code>for</code>. Leave out init and post to get a while loop, and leave out everything to loop forever.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      const parts = [['init', `i := ${z.p.a}`], ['condition', `i < ${z.p.b}`], ['body', 'sum += i'], ['post', `i += ${z.p.s}`]];
      const pos = [[40, 40], [330, 40], [330, 170], [40, 170]];
      parts.forEach((pt, k) => {
        const on = f.part === k;
        box(z, pos[k][0], pos[k][1], 240, 70, '', { fill: on ? tint(z, k === 1 && f.ok === false ? c.red : c.cv, 0.25) : c.surf, stroke: on ? c.cv : c.line, w: on ? 2.4 : 1.2 });
        D.text(z.g, pt[0], pos[k][0] + 120, pos[k][1] + 28, { a: 'center', s: 13, b: true, c: c.ink2 });
        D.text(z.g, pt[1], pos[k][0] + 120, pos[k][1] + 52, { a: 'center', s: 15, b: true, mono: true, c: c.ink });
      });
      D.arrow(z.g, 282, 75, 328, 75, c.ink2); D.arrow(z.g, 450, 112, 450, 168, c.ink2); D.arrow(z.g, 328, 205, 282, 205, c.ink2); D.arrow(z.g, 200, 168, 330, 112, c.ink2);
      panel(z, 40, 252, 530, 40, '', [{ t: `i = ${f.i}     sum = ${f.sum}`, b: true, s: 14 }]);
    }
  });
})();

/* =====================================================================================================
   Foundations 2.3  defer: calls wait on a stack and run in reverse when the function returns
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint, panel, words } = GOZ;
  trace('godefer', {
    title: 'defer runs last in, first out',
    sub: 'Type what main defers, in order. Each defer waits on a stack. When main returns, Go runs them from the top of the stack down.',
    W: 620, H: 320,
    params: [{ k: 'd', label: 'Deferred calls, in the order they appear', type: 'text', v: 'closeFile unlock logDone' }, { k: 'panic', label: 'main panics after the defers', type: 'check', v: false }],
    tips: [{ t: 'Play it. The last defer runs first, like taking plates off a pile.', play: true }, { t: 'Tick panic. Deferred calls still run while the panic unwinds, which is why defer is used to release locks and close files.', set: { panic: true }, play: true }],
    frames(p) {
      const d = words(p.d).slice(0, 6);
      if (!d.length) throw new Error('Type at least one name.');
      const fr = [];
      d.forEach((x, i) => fr.push({ st: d.slice(0, i + 1), ran: [], say: `<code>defer ${x}()</code>: Go does not run it now. It saves the call on main's defer stack. The stack now holds ${i + 1} call${i ? 's' : ''}.` }));
      fr.push({ st: d.slice(), ran: [], say: p.panic ? 'main now panics. Before the program dies, Go runs every deferred call, newest first.' : 'main reaches its end and returns. Now Go runs the deferred calls, newest first.' });
      const st = d.slice(), ran = [];
      while (st.length) { const x = st.pop(); ran.push(x); fr.push({ st: st.slice(), ran: ran.slice(), say: `Run <code>${x}()</code>, the top of the stack.` }); }
      fr.push({ st: [], ran, done: true, say: `Order: ${ran.join(', ')}. ${p.panic ? 'Then the panic message is printed and the program exits with status 2, unless a deferred function called recover().' : 'Then main is really finished.'}` });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      D.text(z.g, 'defer stack (top first)', 30, 26, { s: 12.5, b: true, c: c.ink2 });
      f.st.slice().reverse().forEach((x, i) => box(z, 30, 40 + i * 40, 220, 34, x + '()', { mono: true, s: 13, b: i === 0, fill: i === 0 ? tint(z, c.cv, 0.25) : c.surf }));
      if (!f.st.length) D.text(z.g, '(empty)', 140, 64, { a: 'center', s: 13, c: c.ink2 });
      panel(z, 320, 30, 270, 260, 'Ran, in this order', f.ran.map((x, i) => `${i + 1}. ${x}()`));
    }
  });
})();

/* =====================================================================================================
   Foundations 2.4  minimal version selection: which version of each module the build uses
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint, panel } = GOZ;
  trace('gomvs', {
    title: 'Minimal version selection: how go picks module versions',
    sub: 'Your module and its dependencies each say the lowest version of a module they need. Go picks the highest of those minimums, never something newer.',
    W: 620, H: 320,
    params: [
      { k: 'me', label: 'Your go.mod requires log at v1.', type: 'range', v: 2, min: 0, max: 9 },
      { k: 'a', label: 'Module A requires log at v1.', type: 'range', v: 4, min: 0, max: 9 },
      { k: 'b', label: 'Module B requires log at v1.', type: 'range', v: 3, min: 0, max: 9 },
      { k: 'latest', label: 'Newest log release is v1.', type: 'range', v: 9, min: 0, max: 9 }
    ],
    tips: [{ t: 'Play it. Go takes the biggest of the minimums (v1.4.0), not the newest release (v1.9.0).', play: true }, { t: 'Raise your own requirement to 7. Now your module decides.', set: { me: 7 }, play: true }],
    frames(p) {
      const need = [['your module', p.me], ['module A', p.a], ['module B', p.b]];
      const pick = Math.max(p.me, p.a, p.b);
      const fr = [{ k: 0, pick, say: 'go build reads your go.mod and the go.mod of every module you depend on. Each one lists the <b>minimum</b> version it needs of the log module.' }];
      need.forEach((n, i) => fr.push({ k: i + 1, pick, say: `${n[0]} needs log <b>v1.${n[1]}.0</b> or newer.` }));
      fr.push({ k: 4, pick, say: `Every one of them is happy with v1.${pick}.0, because it is at least what each asked for. Go picks the <b>highest minimum</b>: v1.${pick}.0.` });
      fr.push({ k: 5, pick, done: true, say: `Go does not jump to v1.${p.latest}.0 just because it exists. Builds stay the same until someone edits a go.mod (for example with <code>go get log@latest</code>). The chosen versions are pinned by go.sum checksums.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, p = z.p;
      const need = [['your module', p.me], ['module A', p.a], ['module B', p.b]];
      const X = v => 160 + v * 46;
      D.text(z.g, 'log versions', 20, 30, { s: 12.5, b: true, c: c.ink2 });
      for (let v = 0; v <= 9; v++) { D.text(z.g, `1.${v}`, X(v), 30, { a: 'center', s: 11.5, mono: true, c: v === p.latest ? c.orange : c.ink2 }); D.line(z.g, X(v), 38, X(v), 230, c.line, 0.6, [2, 3]); }
      need.forEach((n, i) => {
        if (f.k < i + 1) return;
        const y = 50 + i * 54;
        D.text(z.g, n[0], 20, y + 22, { s: 13, b: true, c: c.ink });
        GOZ.rr(z.g, X(n[1]), y + 6, X(9) - X(n[1]) + 10, 24, 6, { fill: tint(z, c.cv, 0.22), stroke: c.cv });
        D.text(z.g, `≥ v1.${n[1]}`, X(n[1]) + 6, y + 23, { s: 12, b: true, mono: true, c: c.ink });
      });
      if (f.k >= 4) {
        D.line(z.g, X(f.pick), 40, X(f.pick), 230, c.green, 3);
        box(z, X(f.pick) - 60, 240, 120, 34, `v1.${f.pick}.0 chosen`, { b: true, fill: tint(z, c.green, 0.25), s: 12.5 });
      }
      if (f.done) D.text(z.g, `newest v1.${p.latest}.0 not used`, 600, 300, { a: 'right', s: 12, c: c.orange, b: true });
    }
  });
})();

/* =====================================================================================================
   Data 1.1  slices: a small header (pointer, len, cap) over a backing array that append may replace
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint, cells, panel } = GOZ;
  trace('goslice', {
    title: 'What append really does to a slice',
    sub: 's := make([]int, 0, cap), then append 10, 20, 30 and so on. Watch the header (ptr, len, cap) and the array behind it.',
    W: 620, H: 330,
    params: [
      { k: 'cap', label: 'Starting capacity', type: 'range', v: 0, min: 0, max: 4 },
      { k: 'n', label: 'Number of appends', type: 'range', v: 6, min: 1, max: 9 },
      { k: 'sub', label: 'Also take t := s[0:2] before the last append and keep it', type: 'check', v: false }
    ],
    tips: [{ t: 'Play it with capacity 0. The capacity doubles 1, 2, 4, 8 and every time it grows Go copies into a new array.', play: true }, { t: 'Start with capacity 4. The first four appends need no new array, which is why make with a good capacity is faster.', set: { cap: 4 }, play: true }, { t: 'Tick the sub slice. t keeps pointing at the old array after s moves to a new one.', set: { sub: true, n: 5 }, play: true }],
    frames(p) {
      const fr = [];
      let arr = new Array(p.cap).fill(undefined), id = 1, len = 0, t = null;
      fr.push({ arr: arr.slice(), id, len, t, say: `<code>s := make([]int, 0, ${p.cap})</code>. The header says len 0, cap ${p.cap}. ${p.cap ? `An array of ${p.cap} ints is ready behind it.` : 'No array yet.'}` });
      for (let k = 1; k <= p.n; k++) {
        const v = k * 10;
        if (p.sub && k === p.n && len >= 2) { t = { id, len: 2, arr: arr.slice() }; fr.push({ arr: arr.slice(), id, len, t, say: '<code>t := s[0:2]</code> makes a second header that shares the same array. No copy is made.' }); }
        if (len < arr.length) {
          arr[len] = v; len++;
          fr.push({ arr: arr.slice(), id, len, t, say: `<code>s = append(s, ${v})</code>: there is room (len ${len - 1} &lt; cap ${arr.length}), so Go writes ${v} into the same array. len is now ${len}.` });
        } else {
          const nc = arr.length === 0 ? 1 : arr.length * 2;
          const na = new Array(nc).fill(undefined);
          arr.forEach((x, i) => { na[i] = x; });
          na[len] = v; len++; id++;
          arr = na;
          fr.push({ arr: arr.slice(), id, len, t, grow: true, say: `<code>s = append(s, ${v})</code>: the array is full. Go makes a <b>new array</b> with cap ${nc}, copies the ${len - 1} old value${len - 1 === 1 ? '' : 's'}, then adds ${v}. ${t && t.id !== id ? 'The old array stays alive because t still points to it.' : 'The old array becomes garbage.'}${arr.length === 1 ? ' (Since Go 1.26 a slice that stays inside its function may start with a 32 byte stack buffer instead, room for 4 ints.)' : ''}` });
        }
      }
      fr.push({ arr: arr.slice(), id, len, t, done: true, say: `Done: len ${len}, cap ${arr.length}. Small slices double. Beyond 256 elements the runtime grows more gently (about 1.25 times) and rounds up to a memory size class, so real caps can be a little bigger.${t ? ` t still sees ${t.arr.slice(0, 2).join(' and ')} in array ${t.id}.` : ''}` });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      box(z, 20, 20, 250, 70, '', { fill: tint(z, c.cv, 0.12) });
      D.text(z.g, 's (header)', 32, 40, { s: 12.5, b: true, c: c.ink2 });
      D.text(z.g, `ptr → array ${f.id}   len ${f.len}   cap ${f.arr.length}`, 32, 70, { s: 13, mono: true, b: true, c: c.ink });
      const cw = Math.min(62, 560 / Math.max(1, f.arr.length));
      D.text(z.g, `array ${f.id}`, 20, 128, { s: 12.5, b: true, c: f.grow ? c.green : c.ink2 });
      if (f.arr.length) cells(z, f.arr, 20, 138, cw, { hl: i => i === f.len - 1, dim: i => i >= f.len });
      else D.text(z.g, '(nil, no array)', 20, 160, { s: 13, c: c.ink2 });
      D.arrow(z.g, 140, 92, 40, 136, c.cv, 2);
      if (f.t) {
        box(z, 330, 20, 260, 70, '', { fill: tint(z, c.orange, 0.15) });
        D.text(z.g, 't := s[0:2]', 342, 40, { s: 12.5, b: true, c: c.ink2 });
        D.text(z.g, `ptr → array ${f.t.id}   len 2   cap ${f.t.arr.length}`, 342, 70, { s: 13, mono: true, b: true, c: c.ink });
        if (f.t.id !== f.id) {
          D.text(z.g, `old array ${f.t.id} (kept alive by t)`, 20, 222, { s: 12.5, b: true, c: c.orange });
          cells(z, f.t.arr, 20, 232, Math.min(62, 560 / f.t.arr.length), { hl: i => i < 2, dim: i => i >= 2 });
        }
      }
    }
  });
})();

/* =====================================================================================================
   Data 1.2  maps: a Swiss table (Go 1.24 and newer) with groups of 8 slots and a control byte per slot
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint, words } = GOZ;
  const fnv = s => { let h = 0x811c9dc5; for (const ch of new TextEncoder().encode(s)) { h ^= ch; h = Math.imul(h, 0x01000193) >>> 0; } return h >>> 0; };
  trace('gomap', {
    title: 'Inside a Go map: groups, slots and control bytes',
    sub: 'Since Go 1.24 a map is a Swiss table. The hash of a key is split in two: the high part picks a group of 8 slots, the low 7 bits (h2) are kept in a control byte so most slots are skipped without comparing keys. A simple stand-in hash (FNV-1a) is used here.',
    W: 620, H: 340,
    params: [
      { k: 'keys', label: 'Keys to insert', type: 'text', v: 'apple banana cherry mango kiwi grape lime pear plum fig' },
      { k: 'find', label: 'Then look up', type: 'text', v: 'mango' }
    ],
    tips: [{ t: 'Play it. Each key lands in the group chosen by its hash. When the table is 7/8 full it grows to twice the groups and every key is placed again.', play: true }, { t: 'Look up a key that is not there. Go checks the control bytes of the group, finds no match and an empty slot, so the answer is the zero value.', set: { find: 'papaya' }, play: true }],
    frames(p) {
      const keys = [...new Set(words(p.keys))].slice(0, 14);
      if (!keys.length) throw new Error('Type at least one key.');
      let G = 2, slots = [];
      const empty = () => Array.from({ length: G }, () => new Array(8).fill(null));
      const place = (tab, k) => { const h = fnv(k), h1 = h >>> 7, h2 = h & 127; let g = h1 % G, probes = [g]; for (;;) { const s = tab[g].indexOf(null); if (s >= 0) { tab[g][s] = { k, h2 }; return { g, s, h, h1, h2, probes }; } g = (g + 1) % G; probes.push(g); } };
      slots = empty();
      const fr = [{ tab: slots.map(r => r.slice()), G, say: `An empty map with ${G} groups of 8 slots. A control byte per slot says empty or holds 7 bits of the hash.` }];
      let n = 0;
      keys.forEach(k => {
        if (n + 1 > G * 8 * 7 / 8) {
          const old = slots.flat().filter(Boolean).map(x => x.k);
          G *= 2; slots = empty(); old.forEach(o => place(slots, o));
          fr.push({ tab: slots.map(r => r.slice()), G, grow: true, say: `The table is 7/8 full, so it <b>grows</b> to ${G} groups and every key is placed again. This is why a map has no fixed order and why <code>make(map[K]V, n)</code> with a size hint avoids growing.` });
        }
        const r = place(slots, k); n++;
        fr.push({ tab: slots.map(r2 => r2.slice()), G, at: [r.g, r.s], say: `<code>m["${k}"] = …</code>: hash ${r.h.toString(16)}. h1 % ${G} = group ${r.probes[0]}${r.probes.length > 1 ? `, which is full, so Go probes on to group ${r.g}` : ''}. Slot ${r.s} takes it, and its control byte stores h2 = ${r.h2}.` });
      });
      const q = String(p.find).trim() || keys[0];
      const h = fnv(q), h2 = h & 127; let g = (h >>> 7) % G, found = null, seen = [];
      for (let t = 0; t < G; t++) {
        seen.push(g);
        const row = slots[g];
        const hits = row.map((x, i) => x && x.h2 === h2 ? i : -1).filter(i => i >= 0);
        const real = hits.find(i => row[i].k === q);
        if (real !== undefined) { found = [g, real]; break; }
        if (row.includes(null)) break;
        g = (g + 1) % G;
      }
      fr.push({ tab: slots, G, look: seen, at: found, say: `Look up "${q}": hash ${h.toString(16)}, h2 = ${h2}. Go compares the 8 control bytes of group ${seen[0]} at once (one machine instruction on most CPUs) and only compares full keys where h2 matches.` });
      fr.push({ tab: slots, G, look: seen, at: found, done: true, say: found ? `Found "${q}" in group ${found[0]}, slot ${found[1]}. <code>v, ok := m["${q}"]</code> gives ok = true.` : `"${q}" is not there: the group has an empty slot and no matching key. <code>m["${q}"]</code> returns the zero value, and <code>v, ok :=</code> gives ok = false.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, rows = f.tab.length, rh = Math.min(48, 290 / rows);
      f.tab.forEach((row, gi) => {
        const y = 14 + gi * rh;
        D.text(z.g, `group ${gi}`, 14, y + rh / 2 + 4, { s: 12, b: true, c: f.look && f.look.includes(gi) ? c.orange : c.ink2 });
        row.forEach((x, si) => {
          const on = f.at && f.at[0] === gi && f.at[1] === si;
          box(z, 80 + si * 66, y + 2, 62, rh - 6, x ? `${x.k}` : '', { fill: on ? tint(z, c.green, 0.35) : x ? tint(z, c.cv, 0.12) : c.surf, s: 11.5, b: on, dash: x ? undefined : [3, 3] });
          if (x && rh > 34) D.text(z.g, `h2 ${x.h2}`, 80 + si * 66 + 31, y + rh - 8, { a: 'center', s: 9.5, mono: true, c: c.ink2 });
        });
      });
    }
  });
})();

/* =====================================================================================================
   Data 1.3  strings are bytes: UTF-8 encoding, len, runes and what for range gives
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint } = GOZ;
  trace('gorunes', {
    title: 'A Go string is bytes in UTF-8',
    sub: 'Type any text, including Hindi, Chinese or emoji. Each character (a rune) takes 1 to 4 bytes. len(s) counts bytes, and for i, r := range s walks rune by rune.',
    W: 620, H: 300,
    params: [{ k: 's', label: 'The string', type: 'text', v: 'Go café 世' }],
    tips: [{ t: 'Play it. é takes 2 bytes and 世 takes 3, so len is bigger than the number of characters.', play: true }, { t: 'Try Hindi: नमस्ते. Each letter takes 3 bytes and some letters are two runes joined together.', set: { s: 'नमस्ते' }, play: true }],
    frames(p) {
      const s = String(p.s).slice(0, 14);
      if (!s) throw new Error('Type some text.');
      const enc = new TextEncoder();
      const runes = [...s].map(ch => ({ ch, b: [...enc.encode(ch)], cp: ch.codePointAt(0) }));
      let at = 0;
      runes.forEach(r => { r.at = at; at += r.b.length; });
      const fr = [{ k: -1, runes, say: `<code>s := "${s}"</code>. Go stores the text as UTF-8 bytes. <code>len(s)</code> is <b>${at}</b> bytes.` }];
      runes.forEach((r, i) => fr.push({ k: i, runes, say: `for range gives <code>i = ${r.at}</code>, <code>r = '${r.ch}'</code> (U+${r.cp.toString(16).toUpperCase().padStart(4, '0')}). It uses ${r.b.length} byte${r.b.length > 1 ? 's' : ''}: ${r.b.map(x => x.toString(16).padStart(2, '0')).join(' ')}.` }));
      fr.push({ k: runes.length, runes, done: true, say: `${runes.length} runes in ${at} bytes. Count runes with <code>utf8.RuneCountInString(s)</code> or <code>len([]rune(s))</code>. s[i] gives a single byte, not a character.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      const total = f.runes.reduce((a, r) => a + r.b.length, 0), bw = Math.min(40, 580 / Math.max(total, 1));
      D.text(z.g, 'runes', 20, 40, { s: 12.5, b: true, c: c.ink2 });
      D.text(z.g, 'bytes', 20, 150, { s: 12.5, b: true, c: c.ink2 });
      f.runes.forEach((r, i) => {
        const x = 20 + r.at * bw, w = r.b.length * bw - 3, on = i === f.k;
        box(z, x, 52, w, 54, r.ch, { s: 20, b: on, fill: on ? tint(z, c.cv, 0.3) : c.surf });
        r.b.forEach((b, j) => {
          box(z, x + j * bw, 162, bw - 3, 34, b.toString(16).padStart(2, '0'), { mono: true, s: 11.5, fill: on ? tint(z, c.green, 0.28) : c.surf });
          D.text(z.g, String(r.at + j), x + j * bw + (bw - 3) / 2, 212, { a: 'center', s: 10, mono: true, c: c.ink2 });
        });
        if (on) D.line(z.g, x + w / 2, 108, x + w / 2, 160, c.cv, 2);
      });
      D.text(z.g, `len(s) = ${total}   runes = ${f.runes.length}`, 20, 260, { s: 14, b: true, mono: true, c: c.ink });
    }
  });
})();

/* =====================================================================================================
   Data 2.1  value receiver against pointer receiver: who gets changed
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint, panel } = GOZ;
  trace('goptr', {
    title: 'Value or pointer: who gets the change',
    sub: 'acc := Account{Balance: 100}, then acc.Deposit(amount). Pick the receiver type and watch the frames.',
    W: 620, H: 300,
    params: [
      { k: 'kind', label: 'Deposit has a', type: 'select', v: 'value', opts: [['value', 'value receiver: func (a Account) Deposit'], ['ptr', 'pointer receiver: func (a *Account) Deposit']] },
      { k: 'amt', label: 'amount', type: 'range', v: 50, min: 10, max: 200, step: 10 }
    ],
    tips: [{ t: 'Play with a value receiver. Deposit changes its own copy, and acc in main stays 100.', play: true }, { t: 'Switch to a pointer receiver. a holds the address of acc, so the change is seen in main.', set: { kind: 'ptr' }, play: true }],
    frames(p) {
      const v = p.kind === 'value', a = p.amt;
      return [
        { st: 0, m: 100, say: '<code>acc := Account{Balance: 100}</code> lives in main\'s frame.' },
        { st: 1, m: 100, d: 100, say: v ? `<code>acc.Deposit(${a})</code> with a value receiver: Go <b>copies</b> the whole struct into a, a new variable in Deposit's frame.` : `<code>acc.Deposit(${a})</code> with a pointer receiver: Go passes <b>&amp;acc</b>, the address. a points at acc in main. (Go takes the address for you.)` },
        { st: 2, m: v ? 100 : 100 + a, d: 100 + a, say: v ? `<code>a.Balance += ${a}</code> changes the copy to ${100 + a}.` : `<code>a.Balance += ${a}</code> follows the pointer and changes acc itself to ${100 + a}.` },
        { st: 3, m: v ? 100 : 100 + a, done: true, say: v ? 'Deposit returns and its copy is thrown away. acc.Balance is still <b>100</b>. Use a pointer receiver when a method must change the value, or when the struct is large.' : `Deposit returns. acc.Balance is now <b>${100 + a}</b>. Rule of thumb: if one method needs a pointer receiver, give all methods of the type pointer receivers.` }
      ];
    },
    paint(z, f) {
      const c = z.col, v = z.p.kind === 'value';
      panel(z, 20, 20, 250, 120, 'main', [{ t: `acc  Account`, b: true }, { t: `Balance: ${f.m}`, s: 15, b: true }], { fill: tint(z, c.cv, 0.1) });
      if (f.st >= 1 && f.st < 3) {
        panel(z, 340, 20, 260, 120, 'Deposit', v ? [{ t: 'a  Account (a copy)', b: true }, { t: `Balance: ${f.d}`, s: 15, b: true }] : [{ t: 'a  *Account', b: true }, { t: `→ &acc`, s: 15, b: true }], { fill: tint(z, v ? c.orange : c.green, 0.14) });
        D.arrow(z.g, 338, 80, 274, 80, v ? c.orange : c.green, 2.4);
        D.text(z.g, v ? 'copied' : 'points to', 306, 70, { a: 'center', s: 11.5, b: true, c: v ? c.orange : c.green });
      }
      box(z, 20, 190, 580, 50, `acc.Balance in main = ${f.m}`, { b: true, s: 16, fill: f.done ? tint(z, f.m === 100 ? c.orange : c.green, 0.22) : c.surf });
    }
  });
})();

/* =====================================================================================================
   Data 2.2  an interface value is two words: a type and a pointer to the data
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint, panel } = GOZ;
  const SH = {
    circle: { t: 'Circle', d: 'Circle{R: 2}', area: '12.57', ok: true },
    square: { t: 'Square', d: 'Square{S: 3}', area: '9', ok: true },
    nilptr: { t: '*Circle', d: 'nil pointer', area: '', ok: true },
    none: { t: 'nil', d: 'nil', area: '', ok: false },
    text: { t: 'string', d: '"hello"', area: '', ok: false, bad: true }
  };
  trace('goiface', {
    title: 'What is inside an interface value',
    sub: 'var s Shape = ... where Shape has Area() float64. An interface value holds two words: the dynamic type and the data. Pick what goes in.',
    W: 620, H: 300,
    params: [{ k: 'v', label: 'Put into s', type: 'select', v: 'circle', opts: [['circle', 'Circle{R: 2}'], ['square', 'Square{S: 3}'], ['nilptr', 'a nil *Circle'], ['none', 'nothing (s stays nil)'], ['text', 'the string "hello"']] }],
    tips: [{ t: 'Play with Circle. s.Area() looks up Area for the type Circle and calls it.', play: true }, { t: 'Pick a nil *Circle. The type word is set, so s == nil is false. This is the most famous Go gotcha.', set: { v: 'nilptr' }, play: true }],
    frames(p) {
      const x = SH[p.v];
      if (x.bad) return [{ x, say: '<code>var s Shape = "hello"</code> does not compile: string has no Area method, so it does not satisfy Shape. Go checks this at compile time. There is no implements keyword. Having the methods is enough.' }, { x, done: true, say: 'Compile error: string does not implement Shape (missing method Area).' }];
      const fr = [{ x, st: 1, say: p.v === 'none' ? '<code>var s Shape</code>: both words are nil. This is a nil interface.' : `<code>var s Shape = ${x.d}</code>. The type word records <b>${x.t}</b>, the data word points to the value.` }];
      fr.push({ x, st: 2, say: `<code>s == nil</code> is <b>${p.v === 'none'}</b>. An interface is nil only when <b>both</b> words are nil.${p.v === 'nilptr' ? ' Here the type word is *Circle, so s is not nil even though the pointer inside is.' : ''}` });
      fr.push({ x, st: 3, done: true, say: p.v === 'none' ? '<code>s.Area()</code> panics: nil pointer dereference, because there is no type to find Area on.' : p.v === 'nilptr' ? '<code>s.Area()</code> calls (*Circle).Area with a nil receiver. If Area reads c.R it panics. Return a plain nil, not a typed nil pointer, from functions that return an interface.' : `<code>s.Area()</code>: Go finds Area in the method table for ${x.t} and calls it. Result ${x.area}. <code>c, ok := s.(Circle)</code> gives ok = ${p.v === 'circle'}.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, x = f.x;
      if (x.bad) { box(z, 20, 60, 580, 70, 'string has no Area() method', { b: true, s: 16, fill: tint(z, c.red, 0.22) }); return; }
      D.text(z.g, 's  (Shape)', 20, 30, { s: 13, b: true, c: c.ink2 });
      box(z, 20, 42, 200, 50, `type: ${x.t}`, { mono: true, b: true, fill: x.t === 'nil' ? c.surf : tint(z, c.cv, 0.22) });
      box(z, 20, 98, 200, 50, `data: ${x.t === 'nil' ? 'nil' : '●'}`, { mono: true, b: true, fill: x.d === 'nil' ? c.surf : tint(z, c.cv, 0.12) });
      if (x.t !== 'nil') {
        D.arrow(z.g, 222, 123, 330, 123, c.ink2, 2);
        box(z, 332, 98, 260, 50, x.d, { mono: true, fill: x.d === 'nil pointer' ? tint(z, c.orange, 0.2) : c.surf });
        panel(z, 332, 20, 260, 70, 'method table', [{ t: `${x.t}.Area` }]);
      }
      if (f.st >= 2) box(z, 20, 180, 280, 44, `s == nil → ${x.t === 'nil'}`, { mono: true, b: true, s: 15, fill: tint(z, x.t === 'nil' ? c.green : c.orange, 0.2) });
      if (f.st >= 3) box(z, 320, 180, 272, 44, x.area ? `s.Area() = ${x.area}` : 's.Area() → panic risk', { mono: true, b: true, s: 14, fill: tint(z, x.area ? c.green : c.red, 0.2) });
    }
  });
})();

/* =====================================================================================================
   Data 2.3  error wrapping with %w and how errors.Is walks the chain
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint } = GOZ;
  trace('goerrwrap', {
    title: 'Wrapping errors and finding the cause with errors.Is',
    sub: 'The deepest function returns a base error. Each caller wraps it with fmt.Errorf("context: %w", err). errors.Is then walks down the chain.',
    W: 620, H: 330,
    params: [
      { k: 'layers', label: 'Callers that wrap, from inner to outer', type: 'text', v: 'open config, load settings, start server' },
      { k: 'base', label: 'Base error', type: 'select', v: 'notexist', opts: [['notexist', 'fs.ErrNotExist (file does not exist)'], ['perm', 'fs.ErrPermission (permission denied)']] },
      { k: 'v', label: 'Use %v instead of %w in the middle', type: 'check', v: false }
    ],
    tips: [{ t: 'Play it. errors.Is unwraps layer by layer until it meets fs.ErrNotExist.', play: true }, { t: 'Tick %v. The chain breaks there, so errors.Is can no longer see the cause even though the text looks the same.', set: { v: true }, play: true }],
    frames(p) {
      const L = String(p.layers).split(',').map(s => s.trim()).filter(Boolean).slice(0, 4);
      const baseTxt = p.base === 'notexist' ? 'file does not exist' : 'permission denied';
      const mid = Math.floor(L.length / 2);
      const chain = [{ t: p.base === 'notexist' ? 'fs.ErrNotExist' : 'fs.ErrPermission', msg: baseTxt, w: true }];
      const fr = [{ chain: chain.slice(), say: `The deepest call fails with <code>${chain[0].t}</code>: "${baseTxt}".` }];
      L.forEach((l, i) => {
        const w = !(p.v && i === mid);
        chain.unshift({ t: l, msg: `${l}: ${chain[0].msg}`, w });
        fr.push({ chain: chain.slice(), say: `<code>return fmt.Errorf("${l}: ${w ? '%w' : '%v'}", err)</code>. ${w ? 'The new error <b>wraps</b> the old one, so Unwrap() returns it.' : 'With %v only the <b>text</b> is copied. Unwrap() returns nil, so the chain ends here.'}` });
      });
      const target = 'fs.ErrNotExist';
      fr.push({ chain: chain.slice(), say: `main prints err: "${chain[0].msg}". Now <code>errors.Is(err, ${target})</code>.` });
      let found = false;
      for (let i = 0; i < chain.length; i++) {
        const hit = chain[i].t === target;
        fr.push({ chain: chain.slice(), at: i, hit, say: hit ? `Layer ${i + 1} <b>is</b> ${target}. errors.Is returns true.` : `Layer ${i + 1} (${chain[i].t}) is not ${target}. ${chain[i].w && i < chain.length - 1 ? 'Unwrap and look deeper.' : 'It does not wrap anything, so the search stops.'}` });
        if (hit) { found = true; break; }
        if (!chain[i].w) break;
      }
      fr.push({ chain: chain.slice(), done: true, found, say: found ? 'errors.Is(err, fs.ErrNotExist) is <b>true</b>, so main can say "create the config file first". Use errors.As to pull out a typed error such as *fs.PathError.' : 'errors.Is is <b>false</b>. Always wrap with %w when callers may need to check the cause.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, n = f.chain.length, h = Math.min(52, 290 / n);
      f.chain.forEach((e, i) => {
        const y = 14 + i * h, on = f.at === i;
        box(z, 20 + i * 18, y, 400 - i * 18, h - 8, e.t, { s: 13, b: on, fill: on ? tint(z, f.hit ? c.green : c.orange, 0.3) : tint(z, c.cv, 0.08 + i * 0.05) });
        if (i < n - 1) D.text(z.g, e.w ? 'wraps (%w)' : 'text only (%v)', 440, y + h / 2, { s: 12, b: true, c: e.w ? c.green : c.red });
      });
    }
  });
})();

/* =====================================================================================================
   Data 3.1  generics: does a type argument satisfy the constraint
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint, panel } = GOZ;
  const TY = {
    int: { u: 'int', ord: true, ex: 'Max(3, 7)', r: '7' },
    float64: { u: 'float64', ord: true, ex: 'Max(2.5, 1.5)', r: '2.5' },
    string: { u: 'string', ord: true, ex: 'Max("kiwi", "apple")', r: '"kiwi"' },
    Celsius: { u: 'float64', ord: true, named: true, ex: 'Max(Celsius(21), Celsius(30))', r: '30' },
    bool: { u: 'bool', ord: false, ex: 'Max(true, false)' },
    slice: { u: '[]int', ord: false, ex: 'Max([]int{1}, []int{2})' }
  };
  trace('gogen', {
    title: 'Can this type use Max[T cmp.Ordered]',
    sub: 'func Max[T cmp.Ordered](a, b T) T. cmp.Ordered is a set of types: ~int, ~int8 ... ~float64, ~string. The ~ means any type whose underlying type is one of them.',
    W: 620, H: 300,
    params: [{ k: 't', label: 'Call Max with', type: 'select', v: 'int', opts: [['int', 'two ints'], ['float64', 'two float64s'], ['string', 'two strings'], ['Celsius', 'type Celsius float64'], ['bool', 'two bools'], ['slice', 'two []int']] }],
    tips: [{ t: 'Pick Celsius. Its underlying type is float64 and cmp.Ordered says ~float64, so it is allowed.', set: { t: 'Celsius' }, play: true }, { t: 'Pick bool. bool cannot be compared with <, so the call does not compile.', set: { t: 'bool' }, play: true }],
    frames(p) {
      const x = TY[p.t];
      const name = p.t === 'slice' ? '[]int' : p.t;
      return [
        { st: 1, x, say: `<code>${x.ex}</code>. Go <b>infers</b> T from the arguments: T = ${name}. You may also write it: Max[${name}](...).` },
        { st: 2, x, say: x.named ? `${name} is a named type. Its <b>underlying type</b> is ${x.u}.` : `The underlying type of ${name} is ${x.u}.` },
        { st: 3, x, say: x.ord ? `cmp.Ordered contains ~${x.u}, so ${name} is in the type set. The constraint is satisfied.` : `cmp.Ordered has no ~${x.u}. ${name} values cannot be ordered with &lt;, so it is not in the type set.` },
        { st: 4, x, done: true, say: x.ord ? `Compiles. The compiler makes Max work for ${name} (sharing code between types with the same shape) and the call returns ${x.r}.` : `Compile error: ${name} does not satisfy cmp.Ordered. Generics are checked when you compile, never at run time.` }
      ];
    },
    paint(z, f) {
      const c = z.col, x = f.x;
      panel(z, 20, 20, 250, 250, 'cmp.Ordered type set', ['~int ~int8 ~int16', '~int32 ~int64', '~uint ~uint8 ~uint16', '~uint32 ~uint64 ~uintptr', '~float32 ~float64', '~string'].map(t => ({ t, b: f.st >= 3 && t.split(' ').includes('~' + x.u), c: f.st >= 3 && t.split(' ').includes('~' + x.u) ? c.green : undefined })));
      if (f.st >= 1) box(z, 320, 30, 270, 44, `T = ${z.p.t === 'slice' ? '[]int' : z.p.t}`, { mono: true, b: true, fill: tint(z, c.cv, 0.2) });
      if (f.st >= 2) box(z, 320, 90, 270, 44, `underlying: ${x.u}`, { mono: true, fill: c.surf });
      if (f.st >= 3) box(z, 320, 150, 270, 44, x.ord ? 'in the type set' : 'not in the type set', { b: true, fill: tint(z, x.ord ? c.green : c.red, 0.25) });
      if (f.st >= 4) box(z, 320, 210, 270, 44, x.ord ? `returns ${x.r}` : 'does not compile', { mono: true, b: true, fill: tint(z, x.ord ? c.green : c.red, 0.25) });
    }
  });
})();

/* =====================================================================================================
   Data 3.2  range over a function: the iterator pushes values with yield until the loop says stop
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint, panel } = GOZ;
  trace('goiter', {
    title: 'How for range over an iterator works',
    sub: 'Countdown(n) returns func(yield func(int) bool). The for loop body becomes the yield function. When the body breaks, yield returns false and the iterator must stop.',
    W: 620, H: 300,
    params: [
      { k: 'n', label: 'Countdown from', type: 'range', v: 5, min: 1, max: 8 },
      { k: 'stop', label: 'break when v equals (0 means never)', type: 'range', v: 2, min: 0, max: 8 }
    ],
    tips: [{ t: 'Play it. Control goes back and forth: the iterator calls yield, the body runs, yield returns true.', play: true }, { t: 'Set break to 0. The iterator runs to the end and returns by itself.', set: { stop: 0 }, play: true }],
    frames(p) {
      const fr = [{ side: 'loop', got: [], say: `<code>for v := range Countdown(${p.n})</code>. Go turns the loop body into a function and passes it to the iterator as yield.` }];
      const got = [];
      for (let v = p.n; v >= 1; v--) {
        fr.push({ side: 'iter', v, got: got.slice(), say: `Iterator: <code>if !yield(${v}) { return }</code>. It hands ${v} to the loop.` });
        if (v === p.stop) { fr.push({ side: 'loop', v, brk: true, got: got.slice(), say: `Body: v is ${v}, so <code>break</code>. yield returns <b>false</b>.` }); fr.push({ side: 'iter', v, got: got.slice(), done: true, say: 'The iterator sees false and returns at once. If it called yield again Go would panic. The loop is over.' }); return fr; }
        got.push(v);
        fr.push({ side: 'loop', v, got: got.slice(), say: `Body runs with v = ${v} and prints it. yield returns <b>true</b>: carry on.` });
      }
      fr.push({ side: 'iter', got, done: true, say: `The iterator has no more values and returns. The loop ends. Printed: ${got.join(' ')}. Ready made iterators: slices.All, slices.Values, maps.Keys, strings.Lines.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      panel(z, 20, 20, 240, 150, 'iterator Countdown', [`for i := ${z.p.n}; i >= 1; i-- {`, '  if !yield(i) {', '    return', '  }', '}'], { fill: f.side === 'iter' ? tint(z, c.cv, 0.18) : c.surf });
      panel(z, 360, 20, 240, 150, 'loop body (yield)', ['v := ...', `if v == ${z.p.stop} { break }`, 'fmt.Println(v)'], { fill: f.side === 'loop' ? tint(z, c.green, 0.18) : c.surf });
      if (f.v !== undefined) {
        if (f.side === 'iter') D.arrow(z.g, 264, 95, 356, 95, c.cv, 2.5); else D.arrow(z.g, 356, 125, 264, 125, f.brk ? c.red : c.green, 2.5);
        D.text(z.g, f.side === 'iter' ? `yield(${f.v})` : f.brk ? 'false' : 'true', 310, f.side === 'iter' ? 86 : 145, { a: 'center', s: 12, b: true, c: f.side === 'iter' ? c.cv : f.brk ? c.red : c.green });
      }
      box(z, 20, 200, 580, 44, `printed: ${f.got.join(' ') || '(nothing yet)'}`, { mono: true, b: true, s: 14 });
    }
  });
})();
