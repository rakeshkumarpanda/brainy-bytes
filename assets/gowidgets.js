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
