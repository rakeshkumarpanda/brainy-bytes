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

/* =====================================================================================================
   Concurrency 1.1  the scheduler: goroutines (G) run on processors (P), each with a local run queue
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint, panel } = GOZ;
  const WORK = [3, 1, 2, 4, 2, 1, 3, 2, 1, 2, 3, 1];
  trace('gosched', {
    title: 'How Go runs many goroutines on a few CPU cores',
    sub: 'Each P (processor, GOMAXPROCS of them) has a queue of goroutines and runs one at a time for a short slice. A P with an empty queue steals half of another P\'s queue. Numbers are units of work left.',
    W: 620, H: 330,
    params: [
      { k: 'g', label: 'Goroutines started', type: 'range', v: 8, min: 1, max: 12 },
      { k: 'p', label: 'GOMAXPROCS (Ps)', type: 'range', v: 2, min: 1, max: 4 },
      { k: 'slice', label: 'Time slice (units before a goroutine is switched out)', type: 'range', v: 2, min: 1, max: 4 }
    ],
    tips: [{ t: 'Play it. New goroutines go to the queue of the P that started them, so P1 soon has nothing and steals.', play: true }, { t: 'Set GOMAXPROCS to 1. Everything still finishes, just one at a time: concurrency without parallelism.', set: { p: 1 }, play: true }],
    frames(p) {
      const G = Array.from({ length: p.g }, (_, i) => ({ id: i + 1, w: WORK[i] }));
      const P = Array.from({ length: p.p }, () => ({ q: [], run: null, used: 0 }));
      P[0].q = G.map(g => g.id);
      const left = {}; G.forEach(g => { left[g.id] = g.w; });
      const done = [];
      const snap = (say, t) => ({ t, P: P.map(x => ({ q: x.q.slice(), run: x.run })), left: { ...left }, done: done.slice(), say });
      const fr = [snap(`main starts ${p.g} goroutine${p.g > 1 ? 's' : ''} with <code>go work(i)</code>. They all land in the local queue of P0, the processor running main. Starting a goroutine costs about 2 KB of stack, so even a million is fine.`, 0)];
      let t = 0;
      while (done.length < G.length && t < 40) {
        t++;
        const notes = [];
        P.forEach((x, i) => {
          if (x.run === null) {
            if (!x.q.length) {
              const v = P.map((y, j) => [y.q.length, j]).filter(a => a[1] !== i).sort((a, b) => b[0] - a[0])[0];
              if (v && v[0] > 1) { const take = Math.floor(v[0] / 2); x.q = P[v[1]].q.splice(P[v[1]].q.length - take, take); notes.push(`P${i} was idle and <b>stole</b> ${take} goroutine${take > 1 ? 's' : ''} from P${v[1]}.`); }
            }
            if (x.q.length) { x.run = x.q.shift(); x.used = 0; }
          }
          if (x.run !== null) {
            left[x.run]--; x.used++;
            if (left[x.run] === 0) { notes.push(`G${x.run} finished on P${i}.`); done.push(x.run); x.run = null; }
            else if (x.used >= p.slice) { notes.push(`G${x.run} used its time slice on P${i} and goes to the back of the queue.`); x.q.push(x.run); x.run = null; }
          }
        });
        fr.push(snap(`Time ${t}. ${notes.join(' ') || 'Every P keeps running its goroutine.'}`, t));
      }
      fr.push({ ...snap(`All ${G.length} goroutines finished after ${t} time units with ${p.p} P${p.p > 1 ? 's' : ''}. The total work was ${G.reduce((a, g) => a + g.w, 0)} units, so ${p.p} Ps split it. Real Go switches goroutines in nanoseconds and also preempts any goroutine that runs longer than about 10 ms.`, t), done: done.slice(), fin: true });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      const n = f.P.length, h = Math.min(70, 230 / n);
      f.P.forEach((x, i) => {
        const y = 14 + i * (h + 8);
        box(z, 14, y, 60, h, `P${i}`, { b: true, fill: tint(z, c.cv, 0.15) });
        box(z, 84, y, 90, h, x.run ? `G${x.run} (${f.left[x.run]})` : 'idle', { b: !!x.run, mono: true, s: 12.5, fill: x.run ? tint(z, c.green, 0.3) : c.surf });
        D.text(z.g, 'queue', 186, y + 14, { s: 10.5, c: c.ink2 });
        x.q.slice(0, 9).forEach((g, k) => box(z, 186 + k * 46, y + 20, 42, h - 26, `G${g}`, { mono: true, s: 11.5 }));
      });
      D.text(z.g, `done: ${f.done.map(d => 'G' + d).join(' ') || '-'}`, 14, 300, { s: 13, b: true, mono: true, c: c.ink });
      D.text(z.g, `time ${f.t}`, 606, 300, { a: 'right', s: 13, b: true, c: c.ink2 });
    }
  });
})();

/* =====================================================================================================
   Concurrency 1.2  a channel: buffer, waiting senders and waiting receivers
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint, words } = GOZ;
  trace('gochan', {
    title: 'What happens inside a channel',
    sub: 'ch := make(chan int, capacity). Each word below is done by its own goroutine: s5 sends 5, r receives, close closes. Watch the buffer and the goroutines that have to wait.',
    W: 620, H: 320,
    params: [
      { k: 'cap', label: 'Capacity (0 = unbuffered)', type: 'range', v: 0, min: 0, max: 3 },
      { k: 'ops', label: 'Operations in order', type: 'text', v: 's1 s2 r r s3 close r r' }
    ],
    tips: [{ t: 'Play with capacity 0. Every send waits until a receiver comes: a hand to hand delivery.', play: true }, { t: 'Set capacity 2. Sends finish at once while there is room in the buffer.', set: { cap: 2 }, play: true }, { t: 'Send after close: s9 after close panics.', set: { ops: 's1 close s9' }, play: true }],
    frames(p) {
      const ops = words(p.ops).slice(0, 12);
      const buf = [], sq = [], rq = [], got = [];
      let closed = false, gid = 0, err = null;
      const fr = [{ buf: [], sq: [], rq: [], got: [], say: `<code>ch := make(chan int, ${p.cap})</code>. ${p.cap ? `It can hold ${p.cap} value${p.cap > 1 ? 's' : ''} without anyone receiving.` : 'Unbuffered: a send and a receive must meet.'}` }];
      const snap = say => fr.push({ buf: buf.slice(), sq: sq.map(x => ({ ...x })), rq: rq.slice(), got: got.slice(), closed, err, say });
      for (const op of ops) {
        if (err) break;
        gid++;
        if (/^s-?\d+$/.test(op)) {
          const v = +op.slice(1);
          if (closed) { err = 'panic: send on closed channel'; snap(`G${gid}: <code>ch &lt;- ${v}</code> on a closed channel. <b>panic: send on closed channel</b>. Only the sender should close, and only when it is done sending.`); break; }
          if (rq.length) { const r = rq.shift(); got.push(`G${r} got ${v}`); snap(`G${gid}: <code>ch &lt;- ${v}</code>. G${r} was already waiting to receive, so ${v} is handed straight to it. Both carry on.`); }
          else if (buf.length < p.cap) { buf.push(v); snap(`G${gid}: <code>ch &lt;- ${v}</code>. There is room in the buffer, so it is stored and G${gid} carries on.`); }
          else { sq.push({ g: gid, v }); snap(`G${gid}: <code>ch &lt;- ${v}</code>. ${p.cap ? 'The buffer is full' : 'No receiver is waiting'}, so G${gid} <b>blocks</b> and waits in the send queue.`); }
        } else if (op === 'r') {
          if (buf.length) { const v = buf.shift(); got.push(`G${gid} got ${v}`); let more = ''; if (sq.length) { const s = sq.shift(); buf.push(s.v); more = ` A waiting sender G${s.g} now moves ${s.v} into the freed slot and wakes up.`; } snap(`G${gid}: <code>v := &lt;-ch</code> takes ${v} from the front of the buffer.${more}`); }
          else if (sq.length) { const s = sq.shift(); got.push(`G${gid} got ${s.v}`); snap(`G${gid}: <code>v := &lt;-ch</code>. G${s.g} was waiting to send ${s.v}, so it is handed over directly and G${s.g} wakes up.`); }
          else if (closed) { got.push(`G${gid} got 0, ok=false`); snap(`G${gid}: <code>v, ok := &lt;-ch</code>. The channel is closed and empty, so it returns at once with the zero value 0 and ok = false. This is how <code>for v := range ch</code> knows to stop.`); }
          else { rq.push(gid); snap(`G${gid}: <code>v := &lt;-ch</code>. Nothing to take, so G${gid} <b>blocks</b> and waits in the receive queue.`); }
        } else if (op === 'close') {
          if (closed) { err = 'panic: close of closed channel'; snap('<code>close(ch)</code> again: <b>panic: close of closed channel</b>.'); break; }
          closed = true;
          const woke = rq.splice(0); woke.forEach(r => got.push(`G${r} got 0, ok=false`));
          snap(`<code>close(ch)</code>. No more values will come.${woke.length ? ` The ${woke.length} waiting receiver${woke.length > 1 ? 's wake' : ' wakes'} up with 0 and ok = false.` : ''} Values already in the buffer can still be received.${sq.length ? ' The senders still waiting will panic.' : ''}`);
        } else snap(`"${op}" is not understood. Use s followed by a number, r, or close.`);
      }
      const last = fr[fr.length - 1];
      fr.push({ ...last, done: true, say: last.err ? 'The program crashed with that panic.' : `Finished. ${sq.length + rq.length ? `${sq.length + rq.length} goroutine${sq.length + rq.length > 1 ? 's are' : ' is'} still blocked forever. If main also waits, Go reports <b>fatal error: all goroutines are asleep - deadlock!</b>` : 'Nobody is left waiting.'}` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, cap = z.p.cap;
      D.text(z.g, `buffer (cap ${cap})${f.closed ? '  CLOSED' : ''}`, 200, 30, { s: 12.5, b: true, c: f.closed ? c.red : c.ink2 });
      for (let i = 0; i < Math.max(cap, 1); i++) box(z, 200 + i * 60, 40, 54, 44, cap ? (f.buf[i] !== undefined ? String(f.buf[i]) : '') : '—', { mono: true, b: true, fill: f.buf[i] !== undefined ? tint(z, c.cv, 0.3) : c.surf, dash: cap ? undefined : [4, 3] });
      D.text(z.g, 'waiting senders', 14, 120, { s: 12.5, b: true, c: c.ink2 });
      f.sq.forEach((s, i) => box(z, 14 + i * 96, 130, 90, 36, `G${s.g} → ${s.v}`, { mono: true, fill: tint(z, c.orange, 0.25) }));
      D.text(z.g, 'waiting receivers', 330, 120, { s: 12.5, b: true, c: c.ink2 });
      f.rq.forEach((r, i) => box(z, 330 + i * 70, 130, 64, 36, `G${r}`, { mono: true, fill: tint(z, c.orange, 0.25) }));
      D.text(z.g, 'received', 14, 196, { s: 12.5, b: true, c: c.ink2 });
      f.got.slice(-6).forEach((g, i) => D.text(z.g, g, 14 + (i % 3) * 200, 220 + Math.floor(i / 3) * 22, { s: 12.5, mono: true, c: c.ink }));
      if (f.err) box(z, 14, 268, 590, 36, f.err, { b: true, mono: true, fill: tint(z, c.red, 0.3) });
    }
  });
})();

/* =====================================================================================================
   Concurrency 1.3  select: wait on several channels, pick one ready case at random
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint } = GOZ;
  trace('goselect', {
    title: 'How select chooses a case',
    sub: 'select { case v := <-orders: ... case m := <-chat: ... case <-time.After(timeout): ... default: ... }. Choose what is ready when select runs.',
    W: 620, H: 300,
    params: [
      { k: 'a', label: 'orders has a value ready', type: 'check', v: true },
      { k: 'b', label: 'chat has a value ready', type: 'check', v: true },
      { k: 'def', label: 'select has a default case', type: 'check', v: false },
      { k: 'late', label: 'If nothing is ready, a value arrives on chat after (ms)', type: 'range', v: 300, min: 0, max: 2000, step: 100 },
      { k: 'to', label: 'Timeout (ms)', type: 'range', v: 1000, min: 100, max: 2000, step: 100 },
      { k: 'seed', label: 'Random roll when both are ready', type: 'range', v: 1, min: 1, max: 6 }
    ],
    tips: [{ t: 'Both ready: Go picks one at random, so no channel can starve the other. Change the roll.', play: true }, { t: 'Nothing ready and no default: select waits. Make the late value slower than the timeout to see the timeout win.', set: { a: false, b: false, late: 1500 }, play: true }, { t: 'Add default with nothing ready: select does not wait at all.', set: { a: false, b: false, def: true }, play: true }],
    frames(p) {
      const ready = [p.a && 'orders', p.b && 'chat'].filter(Boolean);
      const fr = [{ st: 0, ready, say: `select looks at every case at once. Ready now: ${ready.length ? ready.join(' and ') : 'nothing'}.` }];
      let win;
      if (ready.length === 2) { win = p.seed % 2 ? 'orders' : 'chat'; fr.push({ st: 1, ready, win, say: `More than one case is ready, so Go picks one <b>uniformly at random</b> (roll ${p.seed}): <b>${win}</b>. The other value stays in its channel for next time.` }); }
      else if (ready.length === 1) { win = ready[0]; fr.push({ st: 1, ready, win, say: `Only ${win} is ready, so that case runs.` }); }
      else if (p.def) { win = 'default'; fr.push({ st: 1, ready, win, say: 'Nothing is ready and there is a default case, so default runs at once. This makes a <b>non blocking</b> send or receive.' }); }
      else {
        fr.push({ st: 1, ready, say: 'Nothing is ready and there is no default, so the goroutine <b>blocks</b> until one case can go.' });
        win = p.late < p.to ? 'chat' : 'timeout';
        fr.push({ st: 2, ready, win, say: win === 'chat' ? `After ${p.late} ms a value arrives on chat, before the ${p.to} ms timeout. The chat case runs.` : `${p.to} ms pass with nothing on the channels. time.After fires and the <b>timeout</b> case runs. This is how you stop waiting forever.` });
      }
      fr.push({ st: 3, ready, win, done: true, say: `Ran the <b>${win}</b> case. A select with no cases at all, <code>select {}</code>, blocks forever.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      const cases = ['orders', 'chat', 'timeout', 'default'];
      cases.forEach((k, i) => {
        const y = 20 + i * 58, rd = f.ready.includes(k), on = f.win === k;
        const off = k === 'default' && !z.p.def;
        box(z, 20, y, 300, 46, `case ${k === 'orders' ? 'v := <-orders' : k === 'chat' ? 'm := <-chat' : k === 'timeout' ? `<-time.After(${z.p.to}ms)` : 'default'}`, { mono: true, b: on, fill: on ? tint(z, c.green, 0.35) : rd ? tint(z, c.cv, 0.18) : c.surf, dash: off ? [4, 3] : undefined, c: off ? c.ink2 : c.ink });
        D.text(z.g, on ? 'chosen' : rd ? 'ready' : off ? 'not in this select' : 'not ready', 340, y + 28, { s: 13, b: on, c: on ? c.green : rd ? c.cv : c.ink2 });
      });
    }
  });
})();

/* =====================================================================================================
   Concurrency 2.1  a data race: counter++ is read, add, write. Two goroutines can lose an update
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint, panel } = GOZ;
  trace('gorace', {
    title: 'Why counter++ from two goroutines loses updates',
    sub: 'Goroutines A and B each run counter++ several times. counter++ is three steps: read, add 1, write back. Watch the steps interleave.',
    W: 620, H: 300,
    params: [
      { k: 'n', label: 'counter++ per goroutine', type: 'range', v: 2, min: 1, max: 4 },
      { k: 'mu', label: 'Protect it with mu.Lock() and mu.Unlock()', type: 'check', v: false }
    ],
    tips: [{ t: 'Play without the mutex. A and B both read the same old value, so one increment disappears.', play: true }, { t: 'Tick the mutex. Only one goroutine is inside at a time, and the total is always right.', set: { mu: true }, play: true }],
    frames(p) {
      let mem = 0;
      const regs = { A: null, B: null }, cnt = { A: 0, B: 0 };
      const fr = [{ mem, regs: { ...regs }, say: `counter starts at 0. The right answer is ${2 * p.n}.` }];
      const step = (g, what) => {
        if (what === 'read') { regs[g] = mem; fr.push({ mem, regs: { ...regs }, g, say: `${g} reads counter: ${mem}.` }); }
        if (what === 'add') { regs[g]++; fr.push({ mem, regs: { ...regs }, g, say: `${g} adds 1 in its own register: ${regs[g]}.` }); }
        if (what === 'write') { mem = regs[g]; cnt[g]++; fr.push({ mem, regs: { ...regs }, g, say: `${g} writes ${mem} back to counter.` }); }
      };
      if (p.mu) {
        for (let i = 0; i < p.n; i++) for (const g of ['A', 'B']) {
          fr.push({ mem, regs: { ...regs }, g, lock: g, say: `${g} calls mu.Lock(). It gets the lock, so the other goroutine has to wait.` });
          step(g, 'read'); step(g, 'add'); step(g, 'write');
          fr.push({ mem, regs: { ...regs }, g, say: `${g} calls mu.Unlock().` });
        }
      } else {
        for (let i = 0; i < p.n; i++) { step('A', 'read'); step('B', 'read'); step('A', 'add'); step('B', 'add'); step('A', 'write'); step('B', 'write'); }
      }
      const ok = mem === 2 * p.n;
      fr.push({ mem, regs: { ...regs }, done: true, ok, say: ok ? `counter = ${mem}, correct. A sync.Mutex (or atomic.Int64) makes the read, add and write happen as one.` : `counter = <b>${mem}</b>, but ${2 * p.n} increments ran. ${2 * p.n - mem} were lost because both read the same value. <code>go run -race</code> reports this as a DATA RACE.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      box(z, 220, 20, 180, 60, `counter = ${f.mem}`, { b: true, s: 17, mono: true, fill: f.done ? tint(z, f.ok ? c.green : c.red, 0.3) : tint(z, c.cv, 0.15) });
      ['A', 'B'].forEach((g, i) => {
        const x = i ? 420 : 20;
        panel(z, x, 120, 180, 110, `goroutine ${g}${f.lock === g ? '  (has the lock)' : ''}`, [{ t: `register: ${f.regs[g] === null ? '-' : f.regs[g]}`, s: 15, b: true }], { fill: f.g === g ? tint(z, c.cv, 0.18) : c.surf });
        D.arrow(z.g, x + 90, 118, i ? 380 : 240, 82, f.g === g ? c.cv : c.line, f.g === g ? 2.4 : 1.2);
      });
    }
  });
})();

/* =====================================================================================================
   Concurrency 2.2  context: cancel and deadlines flow down the tree of calls, never up
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint } = GOZ;
  trace('goctx', {
    title: 'A deadline flows down to every call',
    sub: 'An HTTP handler makes ctx with a timeout and passes it to a database query and a cache lookup. Each one stops when its own work is done or when ctx is cancelled.',
    W: 620, H: 300,
    params: [
      { k: 'to', label: 'Handler timeout (ms)', type: 'range', v: 500, min: 100, max: 1000, step: 100 },
      { k: 'db', label: 'Database query takes (ms)', type: 'range', v: 800, min: 100, max: 1200, step: 100 },
      { k: 'cache', label: 'Cache lookup takes (ms)', type: 'range', v: 100, min: 100, max: 1200, step: 100 },
      { k: 'user', label: 'The user closes the page after (ms, 0 = never)', type: 'range', v: 0, min: 0, max: 1000, step: 100 }
    ],
    tips: [{ t: 'Play it. The cache answers in time, the slow query is cancelled at 500 ms and returns context.DeadlineExceeded.', play: true }, { t: 'The user leaves at 200 ms. The request context is cancelled and everything below stops with context.Canceled.', set: { user: 200 }, play: true }],
    frames(p) {
      const stopAt = p.user && p.user < p.to ? p.user : p.to, why = p.user && p.user < p.to ? 'Canceled' : 'DeadlineExceeded';
      const kids = [['db.QueryContext', p.db], ['cache.Get', p.cache]];
      const fr = [{ t: 0, st: {}, say: `<code>ctx, cancel := context.WithTimeout(r.Context(), ${p.to}*time.Millisecond)</code> and <code>defer cancel()</code>. Both calls get ctx.` }];
      const events = [...kids.map(k => [k[1], k[0]]), [stopAt, 'ctx']].sort((a, b) => a[0] - b[0]);
      const st = {};
      for (const [t, who] of events) {
        if (who === 'ctx') {
          const cut = kids.filter(k => !st[k[0]]).map(k => k[0]);
          cut.forEach(k => { st[k] = 'stop'; });
          st.ctx = why;
          fr.push({ t, st: { ...st }, say: `${t} ms: ctx is done (<code>ctx.Err()</code> = context.${why}). ${cut.length ? `${cut.join(' and ')} see <code>&lt;-ctx.Done()</code> close and give up at once, freeing the database connection.` : 'Both calls had already finished.'}` });
          if (!cut.length) break;
        } else if (!st[who]) {
          st[who] = 'ok';
          fr.push({ t, st: { ...st }, say: `${t} ms: ${who} finished in time.` });
        }
      }
      fr.push({ t: fr[fr.length - 1].t, st: { ...st }, done: true, say: `Cancellation goes <b>down</b> from parent to children, never up. A child calling its own cancel does not stop the parent. Always pass ctx as the first parameter and always call cancel.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      const col = s => s === 'ok' ? tint(z, c.green, 0.3) : s === 'stop' ? tint(z, c.red, 0.25) : c.surf;
      box(z, 200, 14, 220, 46, 'r.Context() (request)', { mono: true, s: 12.5, fill: f.st.ctx === 'Canceled' ? tint(z, c.red, 0.25) : c.surf });
      box(z, 200, 90, 220, 46, `WithTimeout ${z.p.to}ms`, { mono: true, s: 12.5, b: true, fill: f.st.ctx ? tint(z, c.red, 0.25) : tint(z, c.cv, 0.15) });
      D.arrow(z.g, 310, 62, 310, 88, c.ink2);
      [['db.QueryContext', 90, z.p.db], ['cache.Get', 390, z.p.cache]].forEach(([k, x, ms]) => {
        box(z, x, 180, 160, 56, '', { fill: col(f.st[k]) });
        D.text(z.g, k, x + 80, 202, { a: 'center', s: 12.5, b: true, mono: true, c: c.ink });
        D.text(z.g, f.st[k] === 'ok' ? 'done' : f.st[k] === 'stop' ? 'cancelled' : `needs ${ms} ms`, x + 80, 224, { a: 'center', s: 12, c: c.ink2 });
        D.arrow(z.g, 310, 138, x + 80, 178, c.ink2);
      });
      D.text(z.g, `t = ${f.t} ms`, 606, 286, { a: 'right', s: 13, b: true, c: c.ink2 });
    }
  });
})();

/* =====================================================================================================
   Concurrency 3.1  a worker pool: N jobs shared by K workers through a channel
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint } = GOZ;
  const DUR = [3, 1, 2, 4, 2, 1, 3, 2, 1, 2, 3, 1];
  trace('gopool', {
    title: 'A worker pool on a timeline',
    sub: 'Jobs go into a jobs channel. K worker goroutines each take the next job when they are free. Job lengths are 3, 1, 2, 4, 2, 1 ... seconds.',
    W: 620, H: 320,
    params: [
      { k: 'jobs', label: 'Jobs', type: 'range', v: 8, min: 1, max: 12 },
      { k: 'w', label: 'Workers', type: 'range', v: 3, min: 1, max: 5 }
    ],
    tips: [{ t: 'Play it. Each free worker grabs the next job from the channel, so short jobs do not wait behind long ones.', play: true }, { t: 'Try 1 worker, then 5. More workers help until the longest job or the number of jobs is the limit.', set: { w: 1 }, play: true }],
    frames(p) {
      const free = Array(p.w).fill(0), bars = [];
      const fr = [{ bars: [], say: `${p.jobs} jobs are sent into <code>jobs := make(chan Job)</code>, and ${p.w} worker${p.w > 1 ? 's run' : ' runs'} <code>for j := range jobs</code>.` }];
      for (let j = 0; j < p.jobs; j++) {
        const w = free.indexOf(Math.min(...free));
        const s = free[w], d = DUR[j];
        free[w] = s + d;
        bars.push({ j, w, s, d });
        fr.push({ bars: bars.slice(), say: `Job ${j + 1} (${d}s) goes to worker ${w + 1}, the first one free, at ${s}s. It finishes at ${s + d}s.` });
      }
      const total = Math.max(...free), seq = DUR.slice(0, p.jobs).reduce((a, b) => a + b, 0);
      fr.push({ bars, total, done: true, say: `All done at <b>${total}s</b>, against ${seq}s one by one: ${(seq / total).toFixed(1)} times faster. Close the jobs channel so workers exit, and use a WaitGroup to wait for them.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, W = z.p.w, sc = 540 / Math.max(10, DUR.slice(0, z.p.jobs).reduce((a, b) => a + b, 0) / Math.max(1, W / 1.5));
      const X = s => 60 + s * Math.min(40, sc), h = Math.min(44, 240 / W);
      for (let i = 0; i < W; i++) D.text(z.g, `w${i + 1}`, 14, 30 + i * (h + 6) + h / 2, { s: 12.5, b: true, c: c.ink2 });
      f.bars.forEach(b => box(z, X(b.s), 20 + b.w * (h + 6), X(b.s + b.d) - X(b.s) - 2, h, `J${b.j + 1}`, { s: 12, b: true, fill: tint(z, b.j % 2 ? c.cv : c.green, 0.3) }));
      if (f.total) { D.line(z.g, X(f.total), 14, X(f.total), 20 + W * (h + 6), c.red, 2); D.text(z.g, `${f.total}s`, X(f.total) + 4, 28 + W * (h + 6), { s: 12.5, b: true, c: c.red }); }
    }
  });
})();

/* =====================================================================================================
   Concurrency 3.2  happens before: why a plain flag is not enough to publish data
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint, panel } = GOZ;
  trace('gohb', {
    title: 'Happens before: publishing data safely',
    sub: 'Goroutine A sets data = 42 and then marks it ready. Goroutine B waits for ready and then reads data. Choose how ready is signalled.',
    W: 620, H: 300,
    params: [{ k: 'how', label: 'ready is signalled with', type: 'select', v: 'flag', opts: [['flag', 'a plain bool variable'], ['chan', 'a channel: close(done)'], ['atomic', 'an atomic.Bool'], ['mutex', 'a sync.Mutex around both']] }],
    tips: [{ t: 'Play with a plain bool. Nothing orders the two goroutines, so B may see ready but an old data, or never see ready at all.', play: true }, { t: 'Switch to a channel. close(done) happens before the receive that sees it, so B must see 42.', set: { how: 'chan' }, play: true }],
    frames(p) {
      const safe = p.how !== 'flag';
      const sig = { flag: ['ready = true', 'for !ready { }'], chan: ['close(done)', '<-done'], atomic: ['ready.Store(true)', 'for !ready.Load() { }'], mutex: ['mu.Unlock()', 'mu.Lock()'] }[p.how];
      return [
        { st: 1, safe, sig, say: 'A writes <code>data = 42</code>.' },
        { st: 2, safe, sig, say: `A signals with <code>${sig[0]}</code>.` },
        { st: 3, safe, sig, say: `B waits with <code>${sig[1]}</code>.` },
        { st: 4, safe, sig, say: safe ? `The Go memory model says <code>${sig[0]}</code> is <b>synchronized before</b> <code>${sig[1]}</code> that observes it. So everything A did before (data = 42) happens before everything B does after.` : 'A plain variable creates <b>no</b> happens before edge. The compiler may keep ready in a register so B loops forever, and the CPU or compiler may reorder the two writes in A.' },
        { st: 5, safe, sig, done: true, say: safe ? 'B reads data and is guaranteed to get <b>42</b>.' : 'B may read data = 0, or hang. This is a data race, and the race detector (go run -race) reports it. Do not reason about it, synchronise it.' }
      ];
    },
    paint(z, f) {
      const c = z.col;
      panel(z, 20, 20, 210, 200, 'goroutine A', [{ t: 'data = 42', b: f.st >= 1 }, { t: f.sig[0], b: f.st >= 2 }], { fill: f.st <= 2 ? tint(z, c.cv, 0.15) : c.surf });
      panel(z, 390, 20, 210, 200, 'goroutine B', [{ t: f.sig[1], b: f.st >= 3 }, { t: 'print(data)', b: f.st >= 5 }], { fill: f.st >= 3 ? tint(z, c.cv, 0.15) : c.surf });
      if (f.st >= 4) { D.arrow(z.g, 234, 80, 386, 80, f.safe ? c.green : c.red, 3, 9); D.text(z.g, f.safe ? 'happens before' : 'no ordering', 310, 70, { a: 'center', s: 12.5, b: true, c: f.safe ? c.green : c.red }); }
      if (f.done) box(z, 20, 240, 580, 44, f.safe ? 'B prints 42, always' : 'B may print 0, or never finish', { b: true, s: 15, fill: tint(z, f.safe ? c.green : c.red, 0.25) });
    }
  });
})();

/* =====================================================================================================
   Standard library 1.1  fmt verbs: width, precision and flags worked out step by step
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint } = GOZ;
  function fmtGo(verb, kind, raw) {
    const m = /^%([-+ #0]*)(\d+)?(?:\.(\d+))?([a-zA-Z%])$/.exec(verb);
    if (!m) throw new Error('Write a verb like %d, %5.2f, %-8s, %x or %q.');
    const [, flags, w, pr, c] = m;
    let v, s;
    if (kind === 'int') { v = parseInt(raw, 10); if (isNaN(v)) throw new Error('Type a whole number.'); }
    else if (kind === 'float') { v = parseFloat(raw); if (isNaN(v)) throw new Error('Type a number.'); }
    else if (kind === 'bool') v = raw.trim() === 'true';
    else v = raw;
    const note = [];
    switch (c) {
      case 'v': s = kind === 'float' ? String(+v) : String(v); note.push('%v prints the default format for the type.'); break;
      case 'd': if (kind !== 'int') return { s: `%!d(${kind === 'float' ? 'float64' : kind}=${v})`, note: ['%d is only for integers, so fmt prints a %!d(...) warning in the output. go vet catches this before you run.'] }; s = String(Math.abs(v)); if (v < 0) s = '-' + s; else if (flags.includes('+')) s = '+' + s; note.push('%d prints an integer in base 10.'); break;
      case 'b': case 'o': case 'x': case 'X': if (kind !== 'int') return { s: `%!${c}(${kind}=${v})`, note: ['Wrong type for this verb.'] }; s = Math.abs(v).toString({ b: 2, o: 8, x: 16, X: 16 }[c]); if (c === 'X') s = s.toUpperCase(); if (flags.includes('#')) s = { b: '0b', o: '0', x: '0x', X: '0X' }[c] + s; if (v < 0) s = '-' + s; note.push(`%${c} prints base ${{ b: 2, o: 8, x: 16, X: 16 }[c]}${flags.includes('#') ? ' with a prefix because of #' : ''}.`); break;
      case 'f': case 'e': if (kind === 'string' || kind === 'bool') return { s: `%!${c}(${kind}=${v})`, note: ['Wrong type for this verb.'] }; { const p = pr === undefined ? 6 : +pr; s = c === 'f' ? Number(v).toFixed(p) : Number(v).toExponential(p).replace(/e([+-])(\d)$/, 'e$10$2'); if (flags.includes('+') && v >= 0) s = '+' + s; note.push(`${c === 'f' ? '%f' : '%e'} with precision ${p}${pr === undefined ? ' (the default)' : ''}: ${p} digits after the point, rounded.`); } break;
      case 's': s = String(v); if (pr !== undefined) { s = [...s].slice(0, +pr).join(''); note.push(`Precision .${pr} on a string keeps at most ${pr} characters.`); } else note.push('%s prints the string as it is.'); break;
      case 'q': s = kind === 'string' ? JSON.stringify(String(v)) : kind === 'int' ? `'${String.fromCodePoint(v)}'` : `%!q(${kind}=${v})`; note.push('%q adds Go quotes and escapes.'); break;
      case 't': s = kind === 'bool' ? String(v) : `%!t(${kind}=${v})`; note.push('%t is for bools.'); break;
      case 'c': s = kind === 'int' ? String.fromCodePoint(v) : `%!c(${kind}=${v})`; note.push('%c prints the character with that code point.'); break;
      case 'U': s = kind === 'int' ? 'U+' + v.toString(16).toUpperCase().padStart(4, '0') : `%!U(${kind}=${v})`; note.push('%U prints the Unicode code point.'); break;
      case 'T': s = { int: 'int', float: 'float64', string: 'string', bool: 'bool' }[kind]; note.push('%T prints the type.'); break;
      case '%': s = '%'; note.push('%% prints a percent sign.'); break;
      default: throw new Error(`%${c} is not handled here. Try d, b, o, x, f, e, s, q, t, c, U, v or T.`);
    }
    if (w !== undefined && s.length < +w) {
      const pad = +w - [...s].length;
      if (flags.includes('-')) { s = s + ' '.repeat(pad); note.push(`Width ${w} with - pads on the right.`); }
      else if (flags.includes('0') && /[dbxXofe]/.test(c)) { const sign = /^[-+]/.test(s) ? s[0] : ''; s = sign + '0'.repeat(pad) + s.slice(sign.length); note.push(`Width ${w} with 0 pads with zeros after the sign.`); }
      else { s = ' '.repeat(pad) + s; note.push(`Width ${w} pads with spaces on the left.`); }
    }
    return { s, note };
  }
  trace('goverbs', {
    title: 'Build a fmt.Printf verb and see the result',
    sub: 'A verb is % then optional flags (- + 0 # space), width, .precision and a letter. Choose a value and a verb.',
    W: 620, H: 260,
    params: [
      { k: 'kind', label: 'Value type', type: 'select', v: 'float', opts: [['int', 'int'], ['float', 'float64'], ['string', 'string'], ['bool', 'bool']] },
      { k: 'val', label: 'Value', type: 'text', v: '3.14159' },
      { k: 'verb', label: 'Verb', type: 'text', v: '%8.2f' }
    ],
    tips: [{ t: 'Play it: %8.2f rounds to 2 places and pads to 8 characters.', play: true }, { t: 'Price table style: an int with %05d.', set: { kind: 'int', val: '42', verb: '%05d' }, play: true }, { t: 'Use %d on a float to see the warning fmt prints.', set: { kind: 'float', val: '2.5', verb: '%d' }, play: true }],
    frames(p) {
      const r = fmtGo(String(p.verb).trim(), p.kind, String(p.val));
      const fr = [{ out: '', say: `<code>fmt.Printf("[${p.verb}]", ${p.kind === 'string' ? JSON.stringify(p.val) : p.val})</code>. The brackets show where the padding goes.` }];
      r.note.forEach((n, i) => fr.push({ out: i === r.note.length - 1 ? r.s : '', say: n }));
      fr.push({ out: r.s, done: true, say: `Printed: <code>[${r.s.replace(/ /g, '&nbsp;')}]</code>. Use fmt.Sprintf to get the same text as a string instead of printing it.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      D.text(z.g, `fmt.Printf("[${z.p.verb}]\\n", value)`, 20, 40, { s: 14, mono: true, b: true, c: c.ink });
      const s = f.out || '';
      const cw = 30;
      [...('[' + s + ']')].forEach((ch, i) => box(z, 20 + i * cw, 80, cw - 2, 44, ch === ' ' ? '·' : ch, { mono: true, s: 15, b: true, fill: ch === '[' || ch === ']' ? c.surf : ch === ' ' ? tint(z, c.orange, 0.15) : tint(z, c.cv, 0.18) }));
      if (s) D.text(z.g, `${[...s].length} characters (· marks a padding space)`, 20, 160, { s: 12.5, c: c.ink2 });
    }
  });
})();

/* =====================================================================================================
   Standard library 1.2  encoding/json: which fields appear and under which name
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint, panel } = GOZ;
  trace('gojson', {
    title: 'json.Marshal, field by field',
    sub: 'type User struct { Name string `json:"name"`, Age int `json:"age,omitempty"`, Email string `json:"-"`, City string, password string }. Change the values and tags.',
    W: 620, H: 320,
    params: [
      { k: 'name', label: 'Name', type: 'text', v: 'Asha' },
      { k: 'age', label: 'Age', type: 'range', v: 0, min: 0, max: 99 },
      { k: 'omit', label: 'Age tag has omitempty', type: 'check', v: true },
      { k: 'city', label: 'City', type: 'text', v: 'Pune' }
    ],
    tips: [{ t: 'Age 0 with omitempty: the field disappears from the JSON.', play: true }, { t: 'Untick omitempty: "age":0 appears.', set: { omit: false }, play: true }],
    frames(p) {
      const parts = [];
      const fields = [
        ['Name', 'string', 'json:"name"', true, () => ['name', JSON.stringify(p.name)], 'The tag renames Name to name.'],
        ['Age', 'int', `json:"age${p.omit ? ',omitempty' : ''}"`, !(p.omit && p.age === 0), () => ['age', String(p.age)], p.omit && p.age === 0 ? 'Age is 0, the zero value, and the tag says omitempty, so it is left out.' : `Age goes out as "age":${p.age}.`],
        ['Email', 'string', 'json:"-"', false, null, 'The tag "-" means never put this field in JSON.'],
        ['City', 'string', '(no tag)', true, () => ['City', JSON.stringify(p.city)], 'No tag: the Go field name City is used as the key.'],
        ['password', 'string', '(unexported)', false, null, 'password starts with a small letter, so encoding/json cannot see it at all.']
      ];
      const fr = [{ k: -1, parts: [], say: '<code>b, err := json.Marshal(u)</code> walks the exported fields in order.' }];
      fields.forEach((fd, i) => { if (fd[3]) parts.push(fd[4]()); fr.push({ k: i, parts: parts.slice(), inc: fd[3], say: `${fd[0]} ${fd[1]} ${fd[2]}: ${fd[5]}` }); });
      fr.push({ k: 9, parts, done: true, say: 'Done. json.Unmarshal goes the other way and matches keys to fields without caring about upper or lower case. Go 1.27 also has encoding/json/v2, which is stricter and faster.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      const rows = ['Name string `json:"name"`', `Age int \`json:"age${z.p.omit ? ',omitempty' : ''}"\``, 'Email string `json:"-"`', 'City string', 'password string'];
      rows.forEach((r, i) => box(z, 14, 14 + i * 44, 300, 38, r, { mono: true, s: 12, b: f.k === i, fill: f.k === i ? tint(z, f.inc ? c.green : c.orange, 0.3) : c.surf }));
      panel(z, 330, 14, 276, 214, 'JSON output', ['{'].concat(f.parts.map((p, i) => `  "${p[0]}": ${p[1]}${i < f.parts.length - 1 ? ',' : ''}`)).concat(['}']));
    }
  });
})();

/* =====================================================================================================
   Standard library 1.3  time formatting with the reference time Mon Jan 2 15:04:05 MST 2006
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint } = GOZ;
  const TOK = ['January', 'Monday', '2006', '-0700', 'Z07:00', '.000', 'Jan', 'Mon', 'MST', '__2', '_2', '01', '02', '03', '04', '05', '06', '15', 'PM', 'pm', '1', '2', '3', '4', '5'];
  const MON = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  const DAY = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
  trace('gotime', {
    title: 'Go time layouts: write the reference time the way you want',
    sub: 'Go has no YYYY-MM-DD codes. You write how the reference time Mon Jan 2 15:04:05 MST 2006 should look (1 2 3 4 5 6 7: month, day, hour, minute, second, year, zone) and Go formats your time the same way.',
    W: 620, H: 300,
    params: [
      { k: 'layout', label: 'Layout', type: 'text', v: '02 Jan 2006, 3:04 PM' },
      { k: 'when', label: 'Your time (YYYY-MM-DD hh:mm:ss, IST +05:30)', type: 'text', v: '2026-12-03 14:07:09' }
    ],
    tips: [{ t: 'Play it. Each piece of the layout is matched to a part of the reference time.', play: true }, { t: 'ISO 8601: time.RFC3339 is 2006-01-02T15:04:05Z07:00.', set: { layout: '2006-01-02T15:04:05Z07:00' }, play: true }, { t: 'A common bug: 2006-02-01 swaps month and day.', set: { layout: '2006-02-01' }, play: true }],
    frames(p) {
      const m = /^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2}):(\d{2})$/.exec(String(p.when).trim());
      if (!m) throw new Error('Write the time as 2026-12-03 14:07:09.');
      const [Y, Mo, Dd, h, mi, se] = m.slice(1).map(Number);
      const dow = new Date(Date.UTC(Y, Mo - 1, Dd)).getUTCDay();
      const h12 = h % 12 || 12;
      const val = { January: MON[Mo - 1], Monday: DAY[dow], 2006: String(Y), '-0700': '+0530', 'Z07:00': '+05:30', '.000': '.000', Jan: MON[Mo - 1].slice(0, 3), Mon: DAY[dow].slice(0, 3), MST: 'IST', __2: String(Math.round((Date.UTC(Y, Mo - 1, Dd) - Date.UTC(Y, 0, 1)) / 864e5) + 1).padStart(3, ' '), _2: String(Dd).padStart(2, ' '), '01': String(Mo).padStart(2, '0'), '02': String(Dd).padStart(2, '0'), '03': String(h12).padStart(2, '0'), '04': String(mi).padStart(2, '0'), '05': String(se).padStart(2, '0'), '06': String(Y).slice(2), 15: String(h).padStart(2, '0'), PM: h < 12 ? 'AM' : 'PM', pm: h < 12 ? 'am' : 'pm', 1: String(Mo), 2: String(Dd), 3: String(h12), 4: String(mi), 5: String(se) };
      const what = { January: 'full month', Monday: 'full weekday', 2006: 'year', '-0700': 'zone offset', 'Z07:00': 'zone offset with colon', '.000': 'milliseconds', Jan: 'short month', Mon: 'short weekday', MST: 'zone name', __2: 'day of the year', _2: 'day padded with a space', '01': 'month, 2 digits', '02': 'day, 2 digits', '03': 'hour 1 to 12, 2 digits', '04': 'minute', '05': 'second', '06': 'year, 2 digits', 15: 'hour 0 to 23', PM: 'AM or PM', pm: 'am or pm', 1: 'month', 2: 'day', 3: 'hour 1 to 12', 4: 'minute', 5: 'second' };
      const L = String(p.layout).slice(0, 40);
      let i = 0, out = '';
      const fr = [{ out: '', at: 0, say: `<code>t.Format("${L}")</code>. Go reads the layout from left to right and looks for pieces of the reference time.` }];
      while (i < L.length) {
        const t = TOK.find(k => L.startsWith(k, i));
        if (t) { out += val[t]; fr.push({ out, at: i + t.length, hl: [i, t.length], say: `"${t}" is the <b>${what[t]}</b> of the reference time, so it becomes <b>${val[t].replace(/ /g, '&nbsp;')}</b>.` }); i += t.length; }
        else { let j = i; while (j < L.length && !TOK.some(k => L.startsWith(k, j))) j++; const lit = L.slice(i, j); out += lit; fr.push({ out, at: j, hl: [i, j - i], say: `"${lit.replace(/ /g, '&nbsp;')}" is not part of the reference time, so it is copied as it is.` }); i = j; }
      }
      fr.push({ out, at: L.length, done: true, say: `Result: <b>${out}</b>. Parsing uses the same layout: <code>time.Parse("${L}", text)</code>.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, L = String(z.p.layout).slice(0, 40);
      D.text(z.g, 'layout', 20, 30, { s: 12.5, b: true, c: c.ink2 });
      const cw = Math.min(22, 580 / Math.max(L.length, 1));
      [...L].forEach((ch, k) => box(z, 20 + k * cw, 40, cw - 2, 40, ch === ' ' ? '·' : ch, { mono: true, s: 13, fill: f.hl && k >= f.hl[0] && k < f.hl[0] + f.hl[1] ? tint(z, c.cv, 0.35) : k < f.at ? tint(z, c.green, 0.15) : c.surf }));
      D.text(z.g, 'reference: Mon Jan 2 15:04:05 MST 2006', 20, 120, { s: 12.5, mono: true, c: c.ink2 });
      box(z, 20, 150, 580, 56, f.out || ' ', { mono: true, s: 16, b: true, fill: f.done ? tint(z, c.green, 0.25) : c.surf });
    }
  });
})();

/* =====================================================================================================
   Standard library 2.1  a table driven test with t.Run subtests
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint } = GOZ;
  const FN = {
    good: n => Math.abs(n),
    bug: n => n,
    off: n => n < 0 ? -n - 1 : n
  };
  trace('gotable', {
    title: 'Running a table driven test',
    sub: 'TestAbs loops over a table of {name, in, want} and runs t.Run for each row. Pick the Abs you are testing and edit the table: one row per line as name in want.',
    W: 620, H: 320,
    params: [
      { k: 'fn', label: 'Abs implementation', type: 'select', v: 'bug', opts: [['good', 'correct: if n < 0 { return -n }'], ['bug', 'buggy: forgot negatives, return n'], ['off', 'off by one: return -n - 1 for negatives']] },
      { k: 'rows', label: 'Test table (name in want)', type: 'area', v: 'positive 5 5\nzero 0 0\nnegative -3 3\nbig -1000 1000' }
    ],
    tips: [{ t: 'Play with the buggy Abs. go test runs every row and reports each failing subtest by name.', play: true }, { t: 'Switch to the correct one. Every row passes.', set: { fn: 'good' }, play: true }],
    frames(p) {
      const rows = String(p.rows).split('\n').map(l => l.trim().split(/\s+/)).filter(r => r.length === 3 && !isNaN(+r[1]) && !isNaN(+r[2])).slice(0, 6);
      if (!rows.length) throw new Error('Write rows like: negative -3 3');
      const res = [];
      const fr = [{ res: [], say: `<code>go test -run TestAbs -v</code>. The table has ${rows.length} rows.` }];
      rows.forEach(r => {
        const got = FN[p.fn](+r[1]), ok = got === +r[2];
        res.push({ name: r[0], ok, got, want: +r[2], in: +r[1] });
        fr.push({ res: res.slice(), say: `<code>t.Run("${r[0]}", ...)</code>: Abs(${r[1]}) = ${got}, want ${r[2]}. ${ok ? 'PASS' : `<b>FAIL</b>: t.Errorf("Abs(%d) = %d, want %d") is called, and the other rows still run.`}` });
      });
      const bad = res.filter(r => !r.ok).length;
      fr.push({ res, done: true, say: bad ? `${bad} of ${res.length} subtests failed, so TestAbs fails and go test exits with status 1. Rerun one row with <code>go test -run 'TestAbs/${res.find(r => !r.ok).name}'</code>.` : `All ${res.length} subtests passed: <code>ok</code>. Adding a case is one more line in the table.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      D.text(z.g, '=== RUN   TestAbs', 20, 30, { s: 13, mono: true, c: c.ink2 });
      f.res.forEach((r, i) => box(z, 20, 44 + i * 42, 580, 36, `${r.ok ? '--- PASS' : '--- FAIL'}: TestAbs/${r.name}   Abs(${r.in}) = ${r.got}, want ${r.want}`, { mono: true, s: 12.5, b: !r.ok, fill: tint(z, r.ok ? c.green : c.red, 0.22) }));
      if (f.done) { const bad = f.res.some(r => !r.ok); D.text(z.g, bad ? 'FAIL' : 'ok', 20, 44 + f.res.length * 42 + 24, { s: 15, b: true, mono: true, c: bad ? c.red : c.green }); }
    }
  });
})();

/* =====================================================================================================
   Standard library 2.2  fuzzing: mutate inputs until a property breaks
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint, panel } = GOZ;
  const valid = b => { try { new TextDecoder('utf-8', { fatal: true }).decode(new Uint8Array(b)); return true; } catch (e) { return false; } };
  trace('gofuzz', {
    title: 'How go test -fuzz finds a bug',
    sub: 'FuzzReverse checks a property for every input: Reverse(s) must be valid UTF-8 when s is. The fuzzer starts from your seed corpus and keeps changing the input.',
    W: 620, H: 300,
    params: [
      { k: 'seed', label: 'Seed input (f.Add)', type: 'text', v: 'hello' },
      { k: 'impl', label: 'Reverse works on', type: 'select', v: 'bytes', opts: [['bytes', 'bytes: b := []byte(s)'], ['runes', 'runes: r := []rune(s)']] }
    ],
    tips: [{ t: 'Play it. Plain English letters pass, but as soon as the fuzzer tries a 2 byte letter the byte version breaks it.', play: true }, { t: 'Switch to runes. The same inputs all pass.', set: { impl: 'runes' }, play: true }],
    frames(p) {
      const seed = String(p.seed).slice(0, 12) || 'a';
      const muts = [seed, seed.split('').reverse().join(''), seed + '!', seed.slice(0, 2) + 'é' + seed.slice(2), '世' + seed.slice(1), seed.toUpperCase()];
      const fr = [{ rows: [], say: '<code>go test -fuzz=FuzzReverse</code>. The fuzzer first runs the seed corpus, then generates new inputs by mutating them.' }];
      const rows = [];
      for (const s of muts) {
        const enc = [...new TextEncoder().encode(s)];
        const rev = p.impl === 'bytes' ? enc.slice().reverse() : [...new TextEncoder().encode([...s].reverse().join(''))];
        const ok = valid(rev);
        rows.push({ s, ok, n: enc.length });
        fr.push({ rows: rows.slice(), say: `Input "${s}" (${enc.length} bytes): reversed ${p.impl === 'bytes' ? 'byte by byte' : 'rune by rune'} is ${ok ? 'valid UTF-8. Pass.' : '<b>not valid UTF-8</b>. The property fails!'}` });
        if (!ok) { fr.push({ rows: rows.slice(), fail: s, done: true, say: `Failing input found. Go saves it in testdata/fuzz/FuzzReverse/ so plain <code>go test</code> runs it from now on as a regression test. Fix: reverse runes, not bytes.` }); return fr; }
      }
      fr.push({ rows, done: true, say: 'No failure in these inputs. A real fuzz run tries millions of inputs per minute until you stop it or set -fuzztime.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      f.rows.forEach((r, i) => box(z, 20, 14 + i * 40, 400, 34, `"${r.s}"  (${r.n} bytes)  ${r.ok ? 'pass' : 'FAIL'}`, { mono: true, s: 12.5, b: !r.ok, fill: tint(z, r.ok ? c.green : c.red, 0.22) }));
      panel(z, 440, 14, 166, 110, 'property', ['Reverse(s) is', 'valid UTF-8', 'when s is']);
    }
  });
})();

/* =====================================================================================================
   Standard library 3.1  the Go tools: what each check catches before your users do
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint } = GOZ;
  const BUGS = [
    ['fmt', 'A file is not gofmt formatted', 'gofmt -l .', 'file not formatted'],
    ['printf', 'fmt.Printf("%d", "hi") uses the wrong verb', 'go vet ./...', 'wrong Printf verb'],
    ['unused', 'An unused result of strings.ToUpper is thrown away', 'staticcheck ./...', 'result thrown away'],
    ['race', 'Two goroutines write a map without a lock', 'go test -race ./...', 'DATA RACE on a map'],
    ['vuln', 'go.mod uses a module version with a known security hole', 'govulncheck ./...', 'vulnerable module called'],
    ['old', 'Old style code: a hand written min loop', 'go fix ./... (Go 1.26)', 'rewrites to min()']
  ];
  trace('gotools', {
    title: 'Which tool catches which problem',
    sub: 'Tick the problems hiding in a project. The checks run in the order a CI pipeline uses, and each one reports only what it is built to find.',
    W: 620, H: 330,
    params: BUGS.map((b, i) => ({ k: b[0], label: b[1], type: 'check', v: i % 2 === 1 })),
    tips: [{ t: 'Play it. Each tool catches a different kind of problem, so a good CI runs all of them.', play: true }],
    frames(p) {
      const fr = [{ k: -1, say: 'A typical CI pipeline for Go runs these commands one after another.' }];
      BUGS.forEach((b, i) => fr.push({ k: i, hit: !!p[b[0]], say: `<code>${b[2]}</code>: ${p[b[0]] ? `<b>reports</b> that ${b[1].charAt(0).toLowerCase() + b[1].slice(1)}.` : 'nothing found.'}` }));
      const n = BUGS.filter(b => p[b[0]]).length;
      fr.push({ k: 9, done: true, say: `${n} problem${n === 1 ? '' : 's'} caught before release. gopls in your editor runs gofmt, vet and many staticcheck checks as you type.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      BUGS.forEach((b, i) => {
        const on = f.k === i, past = f.k > i, hit = !!z.p[b[0]];
        box(z, 14, 12 + i * 50, 260, 42, b[2], { mono: true, s: 12, b: on, fill: on ? tint(z, c.cv, 0.25) : c.surf });
        if (on || past) D.text(z.g, hit ? `caught: ${b[3]}` : 'clean', 290, 12 + i * 50 + 26, { s: 12, b: hit, c: hit ? c.red : c.green });
      });
    }
  });
})();

/* =====================================================================================================
   Real systems 1.1  how http.ServeMux (Go 1.22 patterns) picks a handler
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint, panel } = GOZ;
  const ROUTES = [
    ['GET', '/items', 'listItems'],
    ['GET', '/items/{id}', 'getItem'],
    ['POST', '/items', 'createItem'],
    ['DELETE', '/items/{id}', 'deleteItem'],
    ['', '/static/', 'fileServer'],
    ['', '/{$}', 'home']
  ];
  /* returns {vals} when the pattern path matches the request path, else null */
  function match(pat, path) {
    if (pat.endsWith('/{$}')) return path === pat.slice(0, -3) ? {} : null;
    if (pat.endsWith('/') && !pat.includes('{')) return path.startsWith(pat) ? {} : null;
    const a = pat.split('/'), b = path.split('/');
    if (a.length !== b.length) return null;
    const vals = {};
    for (let i = 0; i < a.length; i++) {
      const m = /^\{(\w+)\}$/.exec(a[i]);
      if (m) { if (!b[i]) return null; vals[m[1]] = b[i]; } else if (a[i] !== b[i]) return null;
    }
    return vals;
  }
  trace('gomux', {
    title: 'Which handler answers this request',
    sub: 'Go 1.22 ServeMux patterns can name a method and wildcards like {id}. Type a request and watch the router test each pattern.',
    W: 620, H: 330,
    params: [
      { k: 'method', label: 'Method', type: 'select', v: 'GET', opts: [['GET', 'GET'], ['POST', 'POST'], ['DELETE', 'DELETE'], ['PUT', 'PUT'], ['HEAD', 'HEAD']] },
      { k: 'path', label: 'Path', type: 'text', v: '/items/42' }
    ],
    tips: [
      { t: 'Play it. /items/42 matches GET /items/{id} and r.PathValue("id") is 42.', play: true },
      { t: 'PUT /items/7: a path matches but no pattern allows PUT, so Go answers 405 Method Not Allowed.', set: { method: 'PUT', path: '/items/7' }, play: true },
      { t: 'GET /static/css/site.css: a pattern ending in / matches the whole subtree.', set: { method: 'GET', path: '/static/css/site.css' }, play: true },
      { t: 'GET /nothing: no pattern matches, so 404 Not Found.', set: { method: 'GET', path: '/nothing' }, play: true }
    ],
    frames(p) {
      const path = ('/' + String(p.path).trim().replace(/^\/+/, '')).split('?')[0];
      const fr = [{ k: -1, say: `Request: <code>${p.method} ${path}</code>. The mux checks every pattern and keeps the most specific one that matches.` }];
      let best = -1, pathHit = false;
      const sts = [];
      ROUTES.forEach((r, i) => {
        const v = match(r[1], path);
        const mOk = !r[0] || r[0] === p.method || (r[0] === 'GET' && p.method === 'HEAD');
        if (v) pathHit = true;
        const ok = v && mOk;
        if (ok && best < 0) best = i;
        sts.push(ok ? 'ok' : v ? 'meth' : 'no');
        fr.push({ k: i, sts: sts.slice(), say: `<code>${(r[0] + ' ' + r[1]).trim()}</code>: ${!v ? 'path does not match.' : !mOk ? `path matches but the method is ${r[0]}, not ${p.method}.` : 'matches' + (Object.keys(v).length ? ', with ' + Object.entries(v).map(([a, b]) => `${a} = ${b}`).join(', ') : '') + '.'}` });
      });
      let res;
      if (best >= 0) { const v = match(ROUTES[best][1], path); res = { code: 200, h: ROUTES[best][2], v }; }
      else if (pathHit) res = { code: 405, h: 'Method Not Allowed' };
      else res = { code: 404, h: 'Not Found' };
      fr.push({ k: 9, sts: sts.slice(), res, done: true, say: res.code === 200 ? `Handler <b>${res.h}</b> runs${Object.keys(res.v).length ? ' and reads ' + Object.keys(res.v).map(a => `<code>r.PathValue("${a}")</code>`).join(', ') : ''}. Status 200 if it writes nothing else.` : res.code === 405 ? 'A path matched but no method did, so the mux replies <b>405 Method Not Allowed</b> with an Allow header.' : 'Nothing matched, so the mux replies <b>404 Not Found</b>.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      ROUTES.forEach((r, i) => {
        const st = (f.sts || [])[i] || '';
        const fill = f.k === i ? tint(z, c.cv, 0.25) : st === 'ok' ? tint(z, c.green, 0.22) : st === 'meth' ? tint(z, c.orange || c.red, 0.18) : c.surf;
        box(z, 14, 12 + i * 44, 250, 36, (r[0] + ' ' + r[1]).trim(), { mono: true, s: 12.5, b: f.k === i, fill });
        D.text(z.g, r[2], 276, 12 + i * 44 + 23, { s: 12, c: c.ink2, mono: true });
      });
      if (f.res) {
        const r = f.res;
        panel(z, 390, 60, 216, 120, 'response', [{ t: `${r.code} ${r.code === 200 ? 'OK' : r.h}`, b: true, c: r.code === 200 ? c.green : c.red }, r.code === 200 ? `handler: ${r.h}` : '', ...(r.v ? Object.entries(r.v).map(([a, b]) => `PathValue("${a}") = ${b}`) : [])]);
      }
    }
  });
})();

/* =====================================================================================================
   Real systems 1.2  middleware: handlers wrapped like layers
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, rr, tint } = GOZ;
  trace('gomiddle', {
    title: 'A request passing through middleware',
    sub: 'Each middleware is a func(http.Handler) http.Handler. The request goes in through every layer, and the response comes back out the same way.',
    W: 620, H: 320,
    params: [
      { k: 'token', label: 'Request has a valid token', type: 'check', v: true },
      { k: 'panic', label: 'Handler panics', type: 'check', v: false }
    ],
    tips: [
      { t: 'Play it with a valid token: in through Logger, Recover, Auth, the handler, then out again.', play: true },
      { t: 'No token: Auth stops the request with 401 and the handler never runs.', set: { token: false, panic: false }, play: true },
      { t: 'Handler panics: Recover turns the crash into a 500 reply and the server keeps running.', set: { token: true, panic: true }, play: true }
    ],
    frames(p) {
      const L = ['Logger', 'Recover', 'Auth'];
      const fr = [{ d: 0, say: 'handler := Logger(Recover(Auth(items))). The outer layer sees the request first.' }];
      fr.push({ d: 1, say: '<b>Logger</b> notes the start time and calls next.ServeHTTP.' });
      fr.push({ d: 2, say: '<b>Recover</b> sets up defer with recover(), then calls next.' });
      let code;
      if (!p.token) {
        fr.push({ d: 3, stop: 3, say: '<b>Auth</b> finds no valid token. It writes <b>401 Unauthorized</b> and returns without calling next.' });
        code = 401;
      } else {
        fr.push({ d: 3, say: '<b>Auth</b> checks the token, it is fine, so it calls next.' });
        if (p.panic) {
          fr.push({ d: 4, bad: true, say: 'The <b>handler</b> panics. The panic travels back up the stack.' });
          fr.push({ d: 2, up: true, say: '<b>Recover</b> catches it in its deferred function and writes <b>500 Internal Server Error</b>.' });
          code = 500;
        } else {
          fr.push({ d: 4, say: 'The <b>handler</b> runs and writes 200 with the list of items.' });
          code = 200;
        }
      }
      fr.push({ d: 1, up: true, code, say: `Back in <b>Logger</b>: it logs the method, path, status ${code} and how long it took.` });
      fr.push({ d: 0, up: true, code, done: true, say: `The client gets <b>${code}</b>. Order in: ${L.join(', ')}. Order out: the reverse.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      const names = ['Logger', 'Recover', 'Auth', 'handler'];
      names.forEach((n, i) => {
        const x = 20 + i * 38, y = 20 + i * 34, w = 580 - i * 76, h = 270 - i * 68;
        const on = f.d === i + 1;
        rr(z.g, x, y, w, h, 14, { fill: on ? tint(z, f.bad && i === 3 ? c.red : c.cv, 0.22) : tint(z, c.cv, 0.04 + i * 0.03), stroke: on ? c.cv : c.line, w: on ? 2.4 : 1.2 });
        D.text(z.g, n, x + 12, y + 20, { s: 13, b: true, c: on ? c.ink : c.ink2 });
      });
      if (f.code) D.text(z.g, 'status ' + f.code, 300, 300, { a: 'center', s: 14, b: true, c: f.code === 200 ? c.green : c.red });
    }
  });
})();

/* =====================================================================================================
   Real systems 1.2  a JSON REST API: one request, its steps and its status code
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { flow, panel, D } = GOZ;
  trace('gorest', {
    title: 'One REST request from start to status code',
    sub: 'The API stores books in memory. Pick a request and a JSON body and follow decode, validate, store and reply.',
    W: 620, H: 300,
    params: [
      { k: 'req', label: 'Request', type: 'select', v: 'post', opts: [['post', 'POST /books'], ['get1', 'GET /books/1'], ['get9', 'GET /books/9'], ['put', 'PUT /books/1'], ['del', 'DELETE /books/1']] },
      { k: 'body', label: 'JSON body (POST and PUT)', type: 'text', v: '{"title": "Go in Action", "year": 2015}' }
    ],
    tips: [
      { t: 'Play it: a good POST is decoded, validated, stored and answered with 201 Created.', play: true },
      { t: 'Break the JSON: the decoder fails and the API answers 400 Bad Request.', set: { req: 'post', body: '{"title": "Go", "year": }' }, play: true },
      { t: 'Empty title: the JSON is fine but validation fails, so 422 Unprocessable Content.', set: { req: 'post', body: '{"title": "", "year": 2020}' }, play: true },
      { t: 'GET a book that does not exist: 404 Not Found.', set: { req: 'get9' }, play: true },
      { t: 'DELETE answers 204 No Content with an empty body.', set: { req: 'del' }, play: true }
    ],
    frames(p) {
      const R = { post: ['POST', '/books'], get1: ['GET', '/books/1'], get9: ['GET', '/books/9'], put: ['PUT', '/books/1'], del: ['DELETE', '/books/1'] }[p.req];
      const store = { 1: { id: 1, title: 'The Go Programming Language', year: 2015 } };
      const st = ['', '', '', ''];
      const fr = [];
      const push = (i, s, say, res) => { st[i] = s; fr.push({ st: st.slice(), say, res }); };
      fr.push({ st: st.slice(), say: `Request <code>${R[0]} ${R[1]}</code> arrives at the handler.` });
      let body = null;
      if (R[0] === 'POST' || R[0] === 'PUT') {
        try { body = JSON.parse(p.body); } catch (e) { push(0, 'bad', '<code>json.NewDecoder(r.Body).Decode(&amp;in)</code> fails: the body is not valid JSON.', [400, '{"error": "bad JSON"}']); return fr; }
        push(0, 'ok', `Decode works: title = "${String(body.title ?? '')}", year = ${body.year ?? 0}.`);
        if (!body.title || typeof body.title !== 'string' || !String(body.title).trim()) { push(1, 'bad', 'Validate: title must not be empty.', [422, '{"error": "title is required"}']); return fr; }
        if (!Number.isInteger(body.year) || body.year < 1450 || body.year > 2026) { push(1, 'bad', 'Validate: year must be a whole number between 1450 and 2026.', [422, '{"error": "year is out of range"}']); return fr; }
        push(1, 'ok', 'Validate: title present and year in range.');
      } else { push(0, 'off', 'No body to decode for ' + R[0] + '.'); push(1, 'off', 'Nothing to validate.'); }
      const id = +R[1].split('/')[2] || 0;
      if (R[0] === 'POST') { push(2, 'ok', 'Store: lock the mutex, give it id 2, save it, unlock.'); push(3, 'ok', 'Reply with 201 Created, a Location header and the new book as JSON.', [201, JSON.stringify({ id: 2, title: body.title, year: body.year })]); return fr; }
      if (!store[id]) { push(2, 'bad', `Store: no book with id ${id}.`); push(3, 'bad', 'Reply 404 Not Found.', [404, '{"error": "not found"}']); return fr; }
      if (R[0] === 'GET') { push(2, 'ok', 'Store: read book 1 under a read lock.'); push(3, 'ok', 'Reply 200 OK with the book as JSON.', [200, JSON.stringify(store[1])]); return fr; }
      if (R[0] === 'PUT') { push(2, 'ok', 'Store: replace book 1.'); push(3, 'ok', 'Reply 200 OK with the updated book.', [200, JSON.stringify({ id: 1, title: body.title, year: body.year })]); return fr; }
      push(2, 'ok', 'Store: delete book 1.'); push(3, 'ok', 'Reply 204 No Content. There is no body.', [204, '(empty)']);
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      flow(z, ['decode\nJSON', 'validate', 'store\n(mutex)', 'reply'], 30, f.st, { h: 60 });
      if (f.res) panel(z, 14, 130, 592, 120, 'response', [{ t: `HTTP ${f.res[0]}`, b: true, c: f.res[0] < 300 ? c.green : c.red }, 'Content-Type: application/json', f.res[1]]);
    }
  });
})();

/* =====================================================================================================
   Real systems 1.3  database/sql connection pool: who gets a connection and who waits
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint } = GOZ;
  trace('godbpool', {
    title: 'The connection pool of database/sql',
    sub: 'sql.DB is a pool, not one connection. With SetMaxOpenConns(n), at most n queries run at once and the others wait in line.',
    W: 620, H: 320,
    params: [
      { k: 'max', label: 'SetMaxOpenConns', type: 'range', v: 3, min: 1, max: 8 },
      { k: 'req', label: 'Requests arriving together', type: 'range', v: 7, min: 1, max: 12 },
      { k: 'ms', label: 'Each query takes (ms)', type: 'range', v: 40, min: 10, max: 100, step: 10 }
    ],
    tips: [
      { t: 'Play it: 7 requests, 3 connections. They run in waves of 3.', play: true },
      { t: 'Give it 8 connections: everything runs in one wave, but the database must handle 8 at once.', set: { max: 8, req: 7 }, play: true },
      { t: 'Only 1 connection: every query waits for the one before it.', set: { max: 1, req: 5 }, play: true }
    ],
    frames(p) {
      const n = +p.max, r = +p.req, ms = +p.ms, waves = Math.ceil(r / n);
      const fr = [{ w: -1, say: `${r} requests call <code>db.QueryContext</code> at the same moment. The pool has room for ${n}.` }];
      for (let w = 0; w < waves; w++) {
        const from = w * n, to = Math.min(r, from + n);
        fr.push({ w, say: `Wave ${w + 1}, from ${w * ms} to ${(w + 1) * ms} ms: requests ${from + 1} to ${to} hold a connection${to < r ? `, ${r - to} still wait` : ''}.` });
      }
      fr.push({ w: waves, done: true, say: `All done after ${waves} &times; ${ms} = <b>${waves * ms} ms</b>. The last request waited ${(waves - 1) * ms} ms for a free connection. Watch <code>db.Stats().WaitCount</code> in production.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, n = +z.p.max, r = +z.p.req;
      D.text(z.g, 'requests', 14, 22, { s: 12, b: true, c: c.ink2 });
      for (let i = 0; i < r; i++) {
        const w = Math.floor(i / n), state = f.w > w || f.done ? 'done' : f.w === w ? 'run' : 'wait';
        box(z, 14 + (i % 6) * 98, 32 + Math.floor(i / 6) * 44, 90, 36, `#${i + 1} ${state}`, { s: 12, mono: true, b: state === 'run', fill: state === 'run' ? tint(z, c.cv, 0.3) : state === 'done' ? tint(z, c.green, 0.22) : c.surf });
      }
      D.text(z.g, `pool: ${n} connection${n > 1 ? 's' : ''}`, 14, 150, { s: 12, b: true, c: c.ink2 });
      for (let k = 0; k < n; k++) {
        const busy = f.w >= 0 && !f.done && f.w * n + k < r;
        box(z, 14 + k * 74, 160, 66, 36, busy ? 'busy' : 'idle', { s: 12, mono: true, fill: busy ? tint(z, c.cv, 0.3) : c.surf });
      }
      D.text(z.g, 'database server', 300, 250, { a: 'center', s: 13, b: true, c: c.ink2 });
      box(z, 160, 260, 280, 40, `${Math.ceil(r / n)} wave(s) of up to ${n} queries`, { s: 12.5, mono: true });
    }
  });
})();

/* =====================================================================================================
   Real systems 2.1  protobuf on the wire: one field becomes a tag byte plus a varint
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, cells, panel } = GOZ;
  const hex = b => b.toString(16).padStart(2, '0');
  function varint(v) { const out = []; do { let b = v % 128; v = Math.floor(v / 128); if (v > 0) b += 128; out.push(b); } while (v > 0); return out; }
  trace('goproto', {
    title: 'How protobuf writes an int field',
    sub: 'gRPC sends messages as protobuf bytes. For int32 id = 1, the value 150 becomes a tag byte plus a varint: 7 bits per byte, low bits first.',
    W: 620, H: 300,
    params: [
      { k: 'field', label: 'Field number', type: 'range', v: 1, min: 1, max: 15 },
      { k: 'val', label: 'Value', type: 'range', v: 150, min: 0, max: 100000 }
    ],
    tips: [
      { t: 'Play it: field 1 with 150 is the classic example from the protobuf docs, bytes 08 96 01.', play: true },
      { t: 'A value below 128 fits in one byte.', set: { val: 42 }, play: true },
      { t: 'A bigger value needs three varint bytes after the tag. JSON needs the digits as text plus the field name.', set: { val: 70000, field: 2 }, play: true }
    ],
    frames(p) {
      const f = +p.field, v = +p.val, tag = (f << 3) | 0, vb = varint(v), all = [tag, ...vb];
      const fr = [{ n: 0, say: `Field ${f}, wire type 0 (varint). Tag = (${f} &lt;&lt; 3) | 0 = <b>${tag}</b>, byte <code>${hex(tag)}</code>.` }];
      let rest = v;
      vb.forEach((b, i) => {
        const low = rest % 128; rest = Math.floor(rest / 128);
        fr.push({ n: i + 2, say: `Take the low 7 bits of ${rest * 128 + low}: ${low}. ${rest > 0 ? `More bits remain, so set the top bit: ${low} + 128 = ${b}` : 'Nothing remains, so the top bit stays 0'}. Byte <code>${hex(b)}</code>.` });
      });
      const json = `{"f${f}":${v}}`;
      fr.push({ n: all.length, done: true, say: `Done: <b>${all.map(hex).join(' ')}</b>, ${all.length} bytes. The same data as JSON, <code>${json}</code>, is ${json.length} bytes, and the field name is sent every time.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, v = +z.p.val, ff = +z.p.field, all = [(ff << 3), ...varint(v)];
      D.text(z.g, `message Item { int32 f${ff} = ${ff} }  value ${v}`, 14, 24, { s: 13, mono: true, b: true });
      cells(z, all.map((b, i) => i < f.n || f.done ? hex(b) : '?'), 14, 50, 70, { hl: i => i === f.n - 1 || (f.n === 0 && i === 0), idx: true });
      panel(z, 14, 120, 592, 150, 'bits of each byte', all.map((b, i) => (i < Math.max(f.n, 1) || f.done) ? `${hex(b)} = ${b.toString(2).padStart(8, '0')}  ${i === 0 ? 'tag: field ' + ff + ', type 0' : (b & 128 ? 'top bit 1: more bytes follow' : 'top bit 0: last byte')}` : '').filter(Boolean));
    }
  });
})();

/* =====================================================================================================
   Real systems 3.1  how the flag package reads a command line
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint, panel } = GOZ;
  const DEF = { port: ['int', 8080], v: ['bool', false], name: ['string', 'site'] };
  trace('goflags', {
    title: 'flag.Parse reads your command line',
    sub: 'The program defines -port (int, 8080), -v (bool) and -name (string, "site"). Flags come first. Parsing stops at the first word that is not a flag.',
    W: 620, H: 300,
    params: [{ k: 'args', label: 'Arguments after the program name', type: 'text', v: '-port 9000 -v serve ./public' }],
    tips: [
      { t: 'Play it. serve and ./public are left over in flag.Args().', play: true },
      { t: 'Use -port=7000 and --name docs. One or two dashes both work.', set: { args: '-port=7000 --name docs build' }, play: true },
      { t: 'A flag after a normal word is not parsed: -v stays in Args.', set: { args: 'serve -v' }, play: true },
      { t: 'A bad number: flag prints an error and the usage, and exits with status 2.', set: { args: '-port abc' }, play: true }
    ],
    frames(p) {
      const words = String(p.args).trim().split(/\s+/).filter(Boolean);
      const val = { port: 8080, v: false, name: 'site' };
      const fr = [{ i: -1, val: { ...val }, say: 'Defaults: port 8080, v false, name "site".' }];
      let i = 0;
      while (i < words.length) {
        const w = words[i];
        if (w === '--') { fr.push({ i, val: { ...val }, say: '<code>--</code> ends the flags.' }); i++; break; }
        if (!/^--?[^-]/.test(w)) { fr.push({ i, val: { ...val }, say: `"${w}" is not a flag, so parsing stops here.` }); break; }
        let [nm, eqv] = w.replace(/^--?/, '').split(/=(.*)/s);
        if (!DEF[nm]) { fr.push({ i, err: true, val: { ...val }, say: `<code>flag provided but not defined: -${nm}</code>. Usage is printed and the program exits with status 2.` }); return fr; }
        const t = DEF[nm][0];
        if (t === 'bool') { val[nm] = eqv === undefined ? true : eqv === 'true' || eqv === '1'; fr.push({ i, val: { ...val }, say: `-${nm} is a bool flag, so it needs no value: ${val[nm]}.` }); i++; continue; }
        let raw = eqv;
        if (raw === undefined) { raw = words[i + 1]; i++; }
        if (raw === undefined) { fr.push({ i, err: true, val: { ...val }, say: `<code>flag needs an argument: -${nm}</code>. Exit status 2.` }); return fr; }
        if (t === 'int' && !/^-?\d+$/.test(raw)) { fr.push({ i, err: true, val: { ...val }, say: `<code>invalid value "${raw}" for flag -${nm}: parse error</code>. Usage is printed and the program exits with status 2.` }); return fr; }
        val[nm] = t === 'int' ? +raw : raw;
        fr.push({ i, val: { ...val }, say: `-${nm} = ${t === 'string' ? '"' + raw + '"' : raw}.` });
        i++;
      }
      const rest = words.slice(Math.min(i, words.length));
      fr.push({ i: words.length, val: { ...val }, rest, done: true, say: `Parsed. flag.Args() = [${rest.map(x => '"' + x + '"').join(', ')}], flag.NArg() = ${rest.length}.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, words = String(z.p.args).trim().split(/\s+/).filter(Boolean);
      let x = 14;
      words.slice(0, 8).forEach((w, k) => {
        const wd = Math.min(140, 18 + w.length * 8.2);
        if (x + wd > 606) return;
        const restFrom = f.rest ? words.length - f.rest.length : Infinity, left = k >= restFrom;
        box(z, x, 16, wd, 34, w, { mono: true, s: 12, b: k === f.i, dash: left ? [4, 3] : undefined, fill: k === f.i ? tint(z, f.err ? c.red : c.cv, 0.28) : k < f.i && !left ? tint(z, c.green, 0.18) : c.surf });
        x += wd + 6;
      });
      panel(z, 14, 74, 290, 120, 'flag values', [`port = ${f.val.port}`, `v    = ${f.val.v}`, `name = "${f.val.name}"`]);
      if (f.rest) panel(z, 316, 74, 290, 120, 'flag.Args()', f.rest.length ? f.rest.map(r => `"${r}"`) : ['(none)']);
      if (f.err) D.text(z.g, 'exit status 2', 14, 230, { s: 14, b: true, c: c.red });
    }
  });
})();

/* =====================================================================================================
   Real systems 3.2  a rolling deploy: SIGTERM, graceful shutdown and the grace period
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, rr, tint, words } = GOZ;
  trace('goshutdown', {
    title: 'What happens to requests when a pod is stopped',
    sub: 'Kubernetes sends SIGTERM, waits terminationGracePeriodSeconds (30 by default), then SIGKILL. Your Shutdown timeout decides which requests finish.',
    W: 620, H: 300,
    params: [
      { k: 'left', label: 'Seconds each in flight request still needs', type: 'text', v: '2 8 14 40' },
      { k: 'sd', label: 'srv.Shutdown timeout (s)', type: 'range', v: 25, min: 0, max: 40 },
      { k: 'graceful', label: 'Program handles SIGTERM', type: 'check', v: true }
    ],
    tips: [
      { t: 'Play it: three requests finish, the 40 s one is cut at the 25 s Shutdown timeout.', play: true },
      { t: 'No SIGTERM handling: the process dies at once and every request fails.', set: { graceful: false }, play: true },
      { t: 'Shutdown timeout 40 is longer than the 30 s grace period, so SIGKILL ends it at 30.', set: { graceful: true, sd: 40 }, play: true }
    ],
    frames(p) {
      const reqs = words(p.left).map(Number).filter(x => x >= 0).slice(0, 6);
      const cut = !p.graceful ? 0 : Math.min(+p.sd, 30);
      const fr = [{ t: 0, cut, reqs, say: `SIGTERM arrives at 0 s with ${reqs.length} requests in flight. ${p.graceful ? 'signal.NotifyContext wakes main, which calls srv.Shutdown.' : 'Nothing handles it, so Go exits at once.'}` }];
      reqs.forEach((s, i) => fr.push({ t: Math.min(s, cut), cut, reqs, i, say: `Request ${i + 1} needs ${s} s: ${s <= cut ? '<b>finishes</b> with its normal reply.' : `<b>cut off</b> at ${cut} s. The client sees a broken connection.`}` }));
      const ok = reqs.filter(s => s <= cut).length;
      fr.push({ t: cut, cut, reqs, done: true, say: `${ok} of ${reqs.length} requests finished. ${!p.graceful ? 'Handle SIGTERM.' : +p.sd > 30 ? 'Keep the Shutdown timeout below the grace period, or raise terminationGracePeriodSeconds.' : 'Long jobs belong in a queue, not in a request.'}` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, X = s => 60 + Math.min(s, 40) * 13.5;
      D.line(z.g, X(0), 250, X(40), 250, c.ink2, 1.2);
      [0, 10, 20, 30, 40].forEach(s => D.text(z.g, s + ' s', X(s), 268, { a: 'center', s: 11, c: c.ink2 }));
      D.line(z.g, X(30), 20, X(30), 250, c.red, 1.5);
      D.text(z.g, 'SIGKILL', X(30), 16, { a: 'center', s: 11, b: true, c: c.red });
      f.reqs.forEach((s, i) => {
        const y = 30 + i * 36, ok = s <= f.cut, shown = f.done || (f.i !== undefined && i <= f.i);
        D.text(z.g, 'req ' + (i + 1), 14, y + 18, { s: 12, c: c.ink2 });
        rr(z.g, X(0), y, Math.max(4, X(Math.min(s, 40)) - X(0)), 26, 6, { fill: shown ? tint(z, ok ? c.green : c.red, 0.3) : c.surf, stroke: c.line, w: 1 });
        if (shown && !ok) D.line(z.g, X(f.cut), y - 2, X(f.cut), y + 28, c.red, 2.5);
      });
    }
  });
})();

/* =====================================================================================================
   Under the hood 1.1  the tri colour mark of the garbage collector
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, tint, words } = GOZ;
  const POS = { A: [70, 60], B: [200, 40], C: [200, 130], D: [330, 60], E: [330, 160], F: [460, 100], G: [470, 210], H: [120, 210] };
  trace('gogc', {
    title: 'How the garbage collector finds garbage',
    sub: 'Objects start white. Roots (globals and stacks) turn grey. The GC takes a grey object, greys what it points to, and blackens it. White objects left at the end are freed.',
    W: 620, H: 290,
    params: [
      { k: 'edges', label: 'Pointers (from>to, space separated)', type: 'text', v: 'A>B A>C B>D D>F E>G G>E' },
      { k: 'roots', label: 'Roots (objects a stack or global points to)', type: 'text', v: 'A H' }
    ],
    tips: [
      { t: 'Play it. E and G point to each other, but nothing reachable points to them, so they are freed. Cycles are no problem.', play: true },
      { t: 'Make E a root too: now E and G survive.', set: { roots: 'A H E' }, play: true },
      { t: 'Remove the pointer D>F: F becomes garbage.', set: { edges: 'A>B A>C B>D E>G G>E', roots: 'A H' }, play: true }
    ],
    frames(p) {
      const E = words(p.edges).map(s => s.toUpperCase().split('>')).filter(e => POS[e[0]] && POS[e[1]]);
      const roots = words(p.roots).map(s => s.toUpperCase()).filter(r => POS[r]);
      const col = {}; Object.keys(POS).forEach(k => (col[k] = 'w'));
      const fr = [{ col: { ...col }, E, say: 'All 8 objects start white: not yet known to be alive.' }];
      const grey = [];
      roots.forEach(r => { if (col[r] === 'w') { col[r] = 'g'; grey.push(r); } });
      fr.push({ col: { ...col }, E, say: `Mark the roots grey: ${roots.join(', ') || 'none'}.` });
      while (grey.length) {
        const o = grey.shift();
        const kids = E.filter(e => e[0] === o).map(e => e[1]).filter(k => col[k] === 'w');
        kids.forEach(k => { col[k] = 'g'; grey.push(k); });
        col[o] = 'b';
        fr.push({ col: { ...col }, E, cur: o, say: `Scan ${o}: ${kids.length ? 'grey ' + kids.join(', ') : 'no new white objects'}. ${o} turns black.` });
      }
      const dead = Object.keys(POS).filter(k => col[k] === 'w');
      fr.push({ col: { ...col }, E, done: true, dead, say: `No grey left. Sweep frees the white ones: <b>${dead.join(', ') || 'none'}</b>. The program kept running during marking, helped by a write barrier.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      f.E.forEach(([a, b]) => { const [x1, y1] = POS[a], [x2, y2] = POS[b]; const dx = x2 - x1, dy = y2 - y1, L = Math.hypot(dx, dy) || 1; D.arrow(z.g, x1 + dx / L * 24, y1 + dy / L * 24, x2 - dx / L * 24, y2 - dy / L * 24, c.ink2, 1.4); });
      Object.entries(POS).forEach(([k, [x, y]]) => {
        const s = f.col[k], fill = s === 'b' ? c.ink : s === 'g' ? tint(z, c.cv, 0.55) : f.done ? tint(z, c.red, 0.25) : c.surf;
        z.g.beginPath(); z.g.arc(x, y, 22, 0, 7); z.g.fillStyle = fill; z.g.fill(); z.g.lineWidth = k === f.cur ? 3 : 1.3; z.g.strokeStyle = k === f.cur ? c.cv : c.line; z.g.stroke();
        D.text(z.g, k, x, y + 5, { a: 'center', s: 14, b: true, c: s === 'b' ? c.surf : c.ink });
      });
      D.text(z.g, 'white = unknown, grey = to scan, black = alive', 560, 270, { a: 'right', s: 11.5, c: c.ink2 });
    }
  });
})();

/* =====================================================================================================
   Under the hood 1.2  escape analysis: stack or heap
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { flow, panel } = GOZ;
  const CASES = {
    local: ['x := 42; return x * 2', false, 'x is only used inside the function and copied out.'],
    ptr: ['x := 42; return &x', true, 'a pointer to x leaves the function, so x must outlive the call.'],
    slice: ['s := make([]int, 8); sum(s)', false, 'a small slice with a constant size that does not leave stays on the stack.'],
    big: ['s := make([]int, n); return s', true, 'the slice is returned, so its backing array must outlive the call.'],
    iface: ['fmt.Println(x)', true, 'x is stored in an interface (any) that fmt keeps, so it escapes.'],
    closure: ['go func() { use(x) }()', true, 'a goroutine may run after the function returns, so captured x escapes.']
  };
  trace('goescape', {
    title: 'Stack or heap: what escape analysis decides',
    sub: 'The compiler checks if a value can outlive its function. If not, it lives on the fast stack. If it might, it moves to the heap, which the GC must clean.',
    W: 620, H: 260,
    params: [{ k: 'c', label: 'Code inside a function', type: 'select', v: 'ptr', opts: Object.entries(CASES).map(([k, v]) => [k, v[0]]) }],
    tips: [
      { t: 'Play it: returning &x moves x to the heap.', play: true },
      { t: 'Return a copy instead: it stays on the stack, no GC work.', set: { c: 'local' }, play: true },
      { t: 'Printing with fmt makes the value escape. See it with go build -gcflags=-m.', set: { c: 'iface' }, play: true }
    ],
    frames(p) {
      const [code, esc, why] = CASES[p.c];
      return [
        { s: ['cur', '', ''], say: `The compiler reads <code>${code}</code>.` },
        { s: ['ok', 'cur', ''], say: `Escape analysis: ${why}` },
        { s: ['ok', 'ok', esc ? 'bad' : 'ok'], esc, done: true, say: esc ? 'Decision: <b>heap</b>. go build -gcflags=-m prints "escapes to heap" or "moved to heap".' : 'Decision: <b>stack</b>. Freed for free when the function returns.' }
      ];
    },
    paint(z, f) {
      const c = z.col;
      flow(z, ['your code', 'escape\nanalysis', f.esc === undefined ? 'stack or heap' : f.esc ? 'heap\n(GC cleans)' : 'stack\n(free)'], 30, f.s, { h: 64 });
      panel(z, 14, 130, 592, 100, 'cost', [{ t: 'stack: a pointer bump, freed when the function returns', c: c.green }, { t: 'heap: allocation plus later GC marking and sweeping', c: c.red }, 'check: go build -gcflags=-m ./...']);
    }
  });
})();

/* =====================================================================================================
   Under the hood 2.1  functional options build a config
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint, panel } = GOZ;
  const OPTS = [['port', 'WithPort(9000)', 'port', 9000], ['tls', 'WithTLS("cert.pem")', 'tls', 'cert.pem'], ['timeout', 'WithTimeout(5 * time.Second)', 'timeout', '5s'], ['logger', 'WithLogger(log)', 'logger', 'custom']];
  trace('gooptions', {
    title: 'Functional options: NewServer(opts ...Option)',
    sub: 'Start from safe defaults, then each option is a small function that changes one field. Callers pass only what they need.',
    W: 620, H: 280,
    params: OPTS.map((o, i) => ({ k: o[0], label: o[1], type: 'check', v: i % 2 === 0 })),
    tips: [{ t: 'Play it: defaults first, then each chosen option in order.', play: true }, { t: 'Pick no options: the server still works with the defaults.', set: { port: false, tls: false, timeout: false, logger: false }, play: true }],
    frames(p) {
      const cfg = { port: 8080, tls: 'off', timeout: '30s', logger: 'default' };
      const fr = [{ cfg: { ...cfg }, k: -1, say: 'NewServer sets the defaults: port 8080, no TLS, 30 s timeout, default logger.' }];
      OPTS.forEach((o, i) => { if (p[o[0]]) { cfg[o[2]] = o[3]; fr.push({ cfg: { ...cfg }, k: i, say: `<code>${o[1]}</code> runs: it sets ${o[2]} = ${o[3]}.` }); } });
      fr.push({ cfg: { ...cfg }, k: 9, done: true, say: 'Done. Adding a new option later never breaks existing callers.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      OPTS.forEach((o, i) => box(z, 14, 14 + i * 48, 270, 38, o[1], { mono: true, s: 12, b: f.k === i, fill: f.k === i ? tint(z, c.cv, 0.28) : z.p[o[0]] ? c.surf : c.bg, dash: z.p[o[0]] ? undefined : [4, 3] }));
      panel(z, 310, 14, 296, 186, 'Server config', Object.entries(f.cfg).map(([k, v]) => `${k.padEnd(8)}= ${v}`));
    }
  });
})();

/* =====================================================================================================
   Under the hood 2.2  why secrets need a constant time compare
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { cells, panel } = GOZ;
  trace('gotiming', {
    title: 'A timing leak in a password check',
    sub: 'A normal compare stops at the first wrong byte, so a closer guess takes longer. Attackers can measure that. subtle.ConstantTimeCompare always checks every byte.',
    W: 620, H: 260,
    params: [
      { k: 'secret', label: 'Secret token', type: 'text', v: 'k3y9' },
      { k: 'guess', label: 'Attacker guess', type: 'text', v: 'k3a0' },
      { k: 'ct', label: 'Use subtle.ConstantTimeCompare', type: 'check', v: false }
    ],
    tips: [
      { t: 'Play it: the early exit compare stops after 3 bytes, which tells the attacker the first 2 bytes are right.', play: true },
      { t: 'Turn on the constant time compare: every guess takes 4 steps, so time reveals nothing.', set: { ct: true }, play: true }
    ],
    frames(p) {
      const s = String(p.secret).slice(0, 8), g = String(p.guess).slice(0, 8), n = Math.max(s.length, g.length);
      const fr = [{ i: -1, steps: 0, say: `Compare the guess "${g}" with the secret.` }];
      let steps = 0, ok = s.length === g.length;
      for (let i = 0; i < n; i++) {
        steps++;
        const same = s[i] === g[i];
        if (!same) ok = false;
        fr.push({ i, steps, same, say: `Byte ${i}: ${same ? 'same' : 'different'}.${!same && !p.ct ? ' The early exit compare stops here.' : ''}` });
        if (!same && !p.ct) break;
      }
      fr.push({ i: n, steps, done: true, say: `${ok ? 'Match' : 'No match'} after <b>${steps}</b> step${steps > 1 ? 's' : ''}. ${p.ct ? 'Always the full length, so timing leaks nothing.' : 'The number of steps leaks how many leading bytes were right.'}` });
      return fr;
    },
    paint(z, f) {
      const s = String(z.p.secret).slice(0, 8).split(''), g = String(z.p.guess).slice(0, 8).split('');
      cells(z, s.map(() => '*'), 14, 20, 60, { hl: i => i === f.i, idx: true });
      cells(z, g, 14, 80, 60, { hl: i => i === f.i, idx: false });
      panel(z, 14, 140, 592, 90, 'time taken', [`steps: ${f.steps}`, z.p.ct ? 'subtle.ConstantTimeCompare(a, b) == 1' : 'string(a) == string(b) or bytes.Equal']);
    }
  });
})();

/* =====================================================================================================
   Under the hood 3.1  a Go learning and career path
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { flow, panel } = GOZ;
  const ROLES = {
    backend: ['Backend developer', ['net/http and REST', 'SQL with database/sql or pgx', 'gRPC and protobuf', 'testing and httptest', 'Docker'], 'Build APIs for apps and websites'],
    cloud: ['Cloud and platform engineer', ['Docker and Kubernetes', 'client-go and operators', 'Terraform providers', 'observability with OpenTelemetry', 'CI pipelines'], 'Build the tools that run other software'],
    sre: ['Site reliability engineer', ['profiling with pprof', 'Prometheus metrics', 'graceful shutdown and limits', 'incident tooling CLIs', 'Linux and networking'], 'Keep large systems fast and up'],
    tools: ['Developer tools engineer', ['flag and Cobra CLIs', 'go/ast and analyzers', 'cross compiling and releases', 'file and process handling', 'fuzzing'], 'Build tools other developers use daily'],
    data: ['Data and streaming engineer', ['Kafka clients', 'concurrency patterns', 'encoding and compression', 'backpressure with channels', 'benchmarks'], 'Move large amounts of data fast']
  };
  trace('gocareer', {
    title: 'Your Go path, step by step',
    sub: 'Every path starts with the same core. Pick a role to see what to learn next.',
    W: 620, H: 290,
    params: [{ k: 'role', label: 'Role', type: 'select', v: 'backend', opts: Object.entries(ROLES).map(([k, v]) => [k, v[0]]) }],
    tips: [{ t: 'Play it for backend development.', play: true }, { t: 'Switch to cloud and platform: Kubernetes itself is written in Go.', set: { role: 'cloud' }, play: true }],
    frames(p) {
      const [name, skills, goal] = ROLES[p.role];
      const fr = [{ st: ['cur', '', '', ''], n: 0, say: 'Core first: syntax, slices, maps, structs, interfaces, errors.' },
        { st: ['ok', 'cur', '', ''], n: 0, say: 'Then concurrency: goroutines, channels, select, sync, context.' },
        { st: ['ok', 'ok', 'cur', ''], n: 0, say: 'Then the standard library and testing: io, JSON, time, go test, the tools.' }];
      skills.forEach((s, i) => fr.push({ st: ['ok', 'ok', 'ok', 'cur'], n: i + 1, say: `${name}: learn <b>${s}</b>.` }));
      fr.push({ st: ['ok', 'ok', 'ok', 'ok'], n: skills.length, done: true, say: `${name}: ${goal}. Build two or three real projects and put them on GitHub.` });
      return fr;
    },
    paint(z, f) {
      const [name, skills] = ROLES[z.p.role];
      flow(z, ['core\nlanguage', 'concurrency', 'stdlib and\ntesting', name.split(' ')[0] + '\nskills'], 20, f.st, { h: 60 });
      panel(z, 14, 104, 592, 160, name, skills.slice(0, f.n).map(s => '+ ' + s));
    }
  });
})();

/* =====================================================================================================
   Under the hood 1.3  a struct tag validator walking fields with reflection
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint, panel } = GOZ;
  trace('govalid', {
    title: 'Reflection checks every field against its tag',
    sub: 'One field per line: name, type (string or int), the validate tag (or -), and the value (- means empty). Step through the checks.',
    W: 620, H: 380,
    params: [{ k: 'rows', label: 'Fields (name type tag value)', type: 'area', v: 'Name string required,min=3 Al\nEmail string required -\nAge int min=18 15\nRef string - -' }],
    tips: [{ t: 'Play it: three rules fail.', play: true }, { t: 'Fix the values so every check passes.', set: { rows: 'Name string required,min=3 Asha\nEmail string required asha@example.com\nAge int min=18 21\nRef string - -' }, play: true }],
    frames(p) {
      const rows = String(p.rows).split('\n').map(l => l.trim()).filter(Boolean).slice(0, 6).map(l => {
        const [n, t, tag, ...rest] = l.split(/\s+/);
        if (!n || !/^[A-Z]\w*$/.test(n)) throw new Error(`"${n || ''}" must be an exported field name that starts with a capital letter.`);
        if (t !== 'string' && t !== 'int') throw new Error(`The type of ${n} must be string or int.`);
        let v = rest.join(' ');
        if (v === '-' || v === '') v = t === 'int' ? '0' : '';
        if (t === 'int' && !/^-?\d+$/.test(v)) throw new Error(`${n} is an int, so its value must be a whole number.`);
        return { n, t, tag: tag && tag !== '-' ? tag : '', v, st: [] };
      });
      const probs = [];
      const fr = [{ i: -1, rows: JSON.parse(JSON.stringify(rows)), probs: [], say: 'validate(x) gets the struct as an <code>any</code>. <code>reflect.ValueOf(x).Fields()</code> walks the fields one by one.' }];
      rows.forEach((r, i) => {
        if (!r.tag) { r.res = 'skip'; fr.push({ i, rows: JSON.parse(JSON.stringify(rows)), probs: probs.slice(), say: `<b>${r.n}</b> has no validate tag, so <code>Tag.Get("validate")</code> returns "" and the field is skipped.` }); return; }
        const zero = r.t === 'int' ? Number(r.v) === 0 : r.v === '';
        let bad = false; const said = [];
        r.tag.split(',').forEach(rule => {
          const [name, arg] = rule.split('='), n = Number(arg);
          if (name === 'required') { if (zero) { bad = true; probs.push(`${r.n} is required`); said.push('<code>required</code>: IsZero is true, so it fails'); } else said.push('<code>required</code>: has a value, passes'); }
          else if (name === 'min' && r.t === 'string') { if (r.v.length < n) { bad = true; probs.push(`${r.n} needs at least ${n} letters`); said.push(`<code>min=${n}</code>: Len is ${r.v.length}, too short`); } else said.push(`<code>min=${n}</code>: Len is ${r.v.length}, passes`); }
          else if (name === 'min' && r.t === 'int') { if (Number(r.v) < n) { bad = true; probs.push(`${r.n} must be at least ${n}`); said.push(`<code>min=${n}</code>: Int is ${r.v}, too small`); } else said.push(`<code>min=${n}</code>: Int is ${r.v}, passes`); }
          else said.push(`<code>${rule}</code> is not a rule this validator knows, so it is ignored`);
        });
        r.res = bad ? 'bad' : 'ok';
        fr.push({ i, rows: JSON.parse(JSON.stringify(rows)), probs: probs.slice(), say: `<b>${r.n}</b> (${r.t}) tag <code>validate:"${r.tag}"</code>. ${said.join('. ')}.` });
      });
      fr.push({ i: rows.length, rows, probs, done: true, say: probs.length ? `${probs.length} problem${probs.length > 1 ? 's' : ''} found. The same function works for any struct, because reflection reads the fields at run time.` : 'Every rule passed, so validate returns an empty list.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      ['field', 'type', 'tag', 'value', 'result'].forEach((h, k) => D.text(z.g, h, [20, 120, 190, 340, 470][k], 22, { s: 12, b: true, c: c.ink2 }));
      f.rows.forEach((r, i) => {
        const y = 32 + i * 34, on = i === f.i;
        box(z, 14, y, 96, 28, r.n, { mono: true, s: 12.5, b: true, fill: on ? tint(z, c.cv, 0.25) : c.surf });
        D.text(z.g, r.t, 120, y + 19, { s: 12.5, mono: true });
        D.text(z.g, r.tag || '-', 190, y + 19, { s: 12, mono: true, c: r.tag ? c.ink : c.ink2 });
        D.text(z.g, r.t === 'string' ? JSON.stringify(r.v) : r.v, 340, y + 19, { s: 12.5, mono: true });
        if (r.res) box(z, 466, y, 140, 28, r.res === 'ok' ? 'passes' : r.res === 'bad' ? 'fails' : 'no tag', { s: 12.5, b: true, fill: tint(z, r.res === 'ok' ? c.green : r.res === 'bad' ? c.red : c.ink2, 0.22) });
      });
      panel(z, 14, 244, 592, 128, 'problems returned', f.probs.length ? f.probs.slice(-5) : ['none yet']);
    }
  });
})();

/* =====================================================================================================
   Building real systems 1.4  html/template escapes the same text differently in each place
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint, panel } = GOZ;
  const html = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&#34;').replace(/'/g, '&#39;').replace(/\+/g, '&#43;');
  const url = s => encodeURIComponent(s).replace(/[!'()*]/g, ch => '%' + ch.charCodeAt(0).toString(16).toUpperCase());
  const js = s => JSON.stringify(s).replace(/</g, '\\u003c').replace(/>/g, '\\u003e').replace(/&/g, '\\u0026').replace(/'/g, '\\u0027').replace(/\+/g, '\\u002b');
  const PLACES = [
    ['HTML text', '<p>{{.}}</p>', v => `<p>${html(v)}</p>`, 'Inside normal text, < > & " and \' become HTML entities, so a script tag shows as text.'],
    ['Attribute', '<a title="{{.}}">', v => `<a title="${html(v)}">`, 'Inside an attribute, quotes are escaped too, so the value cannot close the attribute and add onclick.'],
    ['URL query', '<a href="/s?q={{.}}">', v => `<a href="/s?q=${url(v)}">`, 'Inside a URL, the text is percent encoded, so & and spaces cannot start a new parameter.'],
    ['JavaScript', '<script>var q = {{.}}</script>', v => `<script>var q = ${js(v)}</script>`, 'Inside a script, the value becomes a quoted JavaScript string with < and > written as \\u003c and \\u003e.']
  ];
  trace('gohtmlesc', {
    title: 'One value, four places, four kinds of escaping',
    sub: 'Type what a user might enter. html/template works out where {{.}} sits in the page and escapes the value for that place.',
    W: 620, H: 330,
    params: [{ k: 'v', label: 'User input', type: 'text', v: '<script>alert("hi")</script> & more' }, { k: 'raw', label: 'Use text/template (no escaping)', type: 'check', v: false }],
    tips: [{ t: 'Play it with a script tag as input.', play: true }, { t: 'Turn on text/template to see the attack get through.', set: { raw: true }, play: true }, { t: 'Try a value that breaks out of an attribute.', set: { v: '" onmouseover="alert(1)', raw: false }, play: true }],
    frames(p) {
      const v = String(p.v).slice(0, 60);
      const fr = [{ k: 0, say: `The template gets the value <code>${html(v)}</code>. ${p.raw ? 'text/template pastes it in exactly as it is.' : 'html/template parses the page first and knows the context of every {{.}}.'}` }];
      PLACES.forEach((pl, i) => fr.push({ k: i + 1, say: `<b>${pl[0]}</b>: ${p.raw ? 'pasted in unchanged. A browser would run or break on it.' : pl[3]}` }));
      fr.push({ k: PLACES.length, done: true, say: p.raw ? 'With text/template every place is open to cross site scripting. Use html/template for anything a browser shows.' : 'Every place is safe, and you did not write a single escape call. This is called contextual autoescaping.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, v = String(z.p.v).slice(0, 60);
      PLACES.forEach((pl, i) => {
        const y = 14 + i * 76, on = i < f.k;
        D.text(z.g, pl[0], 20, y + 16, { s: 12.5, b: true, c: i === f.k - 1 ? c.cv : c.ink2 });
        D.text(z.g, pl[1], 130, y + 16, { s: 12, mono: true, c: c.ink2 });
        if (on) {
          const out = z.p.raw ? pl[1].replace('{{.}}', v) : pl[2](v);
          box(z, 14, y + 26, 592, 36, out.length > 84 ? out.slice(0, 82) + '…' : out, { mono: true, s: 11.5, fill: tint(z, z.p.raw ? c.red : c.green, 0.18) });
        }
      });
    }
  });
})();

/* =====================================================================================================
   Standard library 3.2  log levels decide which slog records reach the output
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint, panel } = GOZ;
  const LV = { DEBUG: -4, INFO: 0, WARN: 4, ERROR: 8 };
  const q = s => /^[\w.:\/@-]+$/.test(s) ? s : JSON.stringify(s);
  trace('goslevel', {
    title: 'Which log lines get through',
    sub: 'One log call per line: LEVEL message key=value ... Pick the handler level and format, then step through the calls.',
    W: 620, H: 330,
    params: [
      { k: 'calls', label: 'Log calls', type: 'area', v: 'DEBUG cache miss key=shoes:p1\nINFO search q=shoes user=asha\nWARN slow query ms=850\nERROR payment failed order=1042' },
      { k: 'lv', label: 'Handler level', type: 'select', v: 'INFO', opts: [['DEBUG', 'Debug (everything)'], ['INFO', 'Info (the default)'], ['WARN', 'Warn'], ['ERROR', 'Error only']] },
      { k: 'fmt', label: 'Handler', type: 'select', v: 'json', opts: [['text', 'TextHandler'], ['json', 'JSONHandler']] }
    ],
    tips: [{ t: 'Play it with the default Info level.', play: true }, { t: 'Switch to Debug, as you might while chasing a bug.', set: { lv: 'DEBUG' }, play: true }, { t: 'Now Error only, as a noisy service might in production.', set: { lv: 'ERROR', fmt: 'text' }, play: true }],
    frames(p) {
      const calls = String(p.calls).split('\n').map(l => l.trim()).filter(Boolean).slice(0, 6).map(l => {
        const m = /^(DEBUG|INFO|WARN|ERROR)\s+(.*)$/i.exec(l);
        if (!m) throw new Error('Start each line with DEBUG, INFO, WARN or ERROR.');
        const words = m[2].split(/\s+/), kv = words.filter(w => w.includes('=')).map(w => w.split('=')), msg = words.filter(w => !w.includes('=')).join(' ');
        return { lv: m[1].toUpperCase(), msg, kv };
      });
      const min = LV[p.lv];
      const out = [];
      const fr = [{ k: 0, out: [], say: `The handler level is <b>${p.lv}</b> (${min}). Each record is kept only if its level is at least ${min}. Levels are numbers: DEBUG -4, INFO 0, WARN 4, ERROR 8.` }];
      calls.forEach((cl, i) => {
        const keep = LV[cl.lv] >= min;
        if (keep) out.push(p.fmt === 'json' ? JSON.stringify(Object.assign({ level: cl.lv, msg: cl.msg }, Object.fromEntries(cl.kv.map(([k, v]) => [k, /^-?\d+(\.\d+)?$/.test(v) ? Number(v) : v])))) : `level=${cl.lv} msg=${q(cl.msg)} ${cl.kv.map(([k, v]) => k + '=' + q(v)).join(' ')}`.trim());
        cl.keep = keep;
        fr.push({ k: i + 1, out: out.slice(), say: `<code>slog.${cl.lv[0] + cl.lv.slice(1).toLowerCase()}("${cl.msg}"${cl.kv.map(([k, v]) => `, "${k}", ${/^-?\d+$/.test(v) ? v : '"' + v + '"'}`).join('')})</code>: level ${LV[cl.lv]} ${keep ? '≥' : '<'} ${min}, so it is ${keep ? '<b>written</b>' : 'dropped before any formatting work is done'}.` });
      });
      fr.push({ k: calls.length, out, done: true, calls, say: `${out.length} of ${calls.length} records were written. Changing a <code>slog.LevelVar</code> changes this while the program runs, with no restart.` });
      fr.forEach(x => { x.calls = calls; });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      f.calls.forEach((cl, i) => {
        const y = 12 + i * 30, seen = i < f.k;
        box(z, 14, y, 70, 24, cl.lv, { s: 11.5, b: true, fill: tint(z, { DEBUG: c.ink2, INFO: c.cv, WARN: c.orange || c.cv, ERROR: c.red }[cl.lv], 0.25) });
        D.text(z.g, cl.msg, 94, y + 17, { s: 12.5, c: seen && !cl.keep ? c.ink2 : c.ink });
        if (seen) D.text(z.g, cl.keep ? 'written' : 'dropped', 600, y + 17, { s: 12, a: 'right', b: true, c: cl.keep ? c.green : c.ink2 });
      });
      panel(z, 14, 200, 592, 122, 'stdout', f.out.length ? f.out.slice(-5).map(s => ({ t: s, s: 11 })) : ['(nothing yet)']);
    }
  });
})();

/* =====================================================================================================
   Go services 1.1  the Gin router: a radix tree that matches a path one piece at a time
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint, panel } = GOZ;
  const esc = CVZ.esc;
  /* the tree Gin builds for the GET routes of the lesson. kind: s static, p :param, c *catch all. row and col place it */
  const T = { p: '/', k: 's', h: 'home', col: 0, row: 0, kids: [
    { p: 'api/v1/', k: 's', col: 1, row: 0, kids: [
      { p: 'users', k: 's', h: 'listUsers', col: 2, row: 0, kids: [
        { p: '/', k: 's', col: 3, row: 0, kids: [
          { p: ':id', k: 'p', h: 'getUser', col: 4, row: 0, kids: [
            { p: '/orders', k: 's', h: 'userOrders', col: 5, row: 0, kids: [] }] }] }] },
      { p: 'posts', k: 's', h: 'listPosts', col: 2, row: 1, kids: [] }] },
    { p: 'static/', k: 's', col: 1, row: 2, kids: [
      { p: '*filepath', k: 'c', h: 'serveFile', col: 2, row: 2, kids: [] }] },
    { p: 'health', k: 's', h: 'health', col: 1, row: 3, kids: [] }] };
  const all = []; (function walk(n, par) { n.par = par; all.push(n); n.kids.forEach(k => walk(k, n)); })(T, null);
  /* returns the frames of a match, Gin style: static children first, then the :param child, then *catch all */
  function match(path, fr, params) {
    let n = T, rest = path;
    for (;;) {
      if (n.k === 's') {
        if (!rest.startsWith(n.p)) { fr.push({ cur: n, bad: true, rest, params: { ...params }, say: `Node <code>${esc(n.p)}</code> does not match the start of <code>${esc(rest) || '(empty)'}</code>. This branch is a dead end.` }); return null; }
        rest = rest.slice(n.p.length);
        fr.push({ cur: n, rest, params: { ...params }, say: `Node <code>${esc(n.p)}</code> matches, so those ${n.p.length} characters are eaten. Left to match: <code>${esc(rest) || '(nothing)'}</code>.` });
      } else if (n.k === 'p') {
        const i = rest.indexOf('/'), v = i < 0 ? rest : rest.slice(0, i);
        if (!v) { fr.push({ cur: n, bad: true, rest, params: { ...params }, say: 'A <code>:id</code> parameter needs at least one character before the next slash.' }); return null; }
        params[n.p.slice(1)] = v; rest = i < 0 ? '' : rest.slice(i);
        fr.push({ cur: n, rest, params: { ...params }, say: `Parameter node <code>${n.p}</code> takes everything up to the next slash: <code>${n.p.slice(1)} = "${esc(v)}"</code>.` });
      } else {
        params[n.p.slice(1)] = '/' + rest; rest = '';
        fr.push({ cur: n, rest, params: { ...params }, say: `Catch all node <code>${n.p}</code> takes the whole rest: <code>${n.p.slice(1)} = "${esc(params[n.p.slice(1)])}"</code>.` });
      }
      if (!rest) return n.h ? n : (fr.push({ cur: n, bad: true, rest, params: { ...params }, say: 'The path ends here, but this node has no handler.' }), null);
      const st = n.kids.find(k => k.k === 's' && rest.startsWith(k.p)) || n.kids.find(k => k.k === 's' && k.p[0] === rest[0]);
      const wild = n.kids.find(k => k.k !== 's');
      const next = st || wild;
      if (!next) { fr.push({ cur: n, bad: true, rest, params: { ...params }, say: `No child of <code>${esc(n.p)}</code> starts with <code>${esc(rest[0])}</code>. Nothing can match the rest.` }); return null; }
      fr.push({ cur: n, look: next, rest, params: { ...params }, say: `Pick the child to try next. ${st ? `The static child <code>${esc(st.p)}</code> starts with the same character, and static children are always tried first.` : `There is no static child for <code>${esc(rest[0])}</code>, so the wildcard child <code>${next.p}</code> is tried.`}` });
      n = next;
    }
  }
  trace('gintree', {
    title: 'How Gin finds the handler for a path',
    sub: 'Gin keeps one radix tree per HTTP method. Shared prefixes are stored once. Type a path and watch the router walk the tree, piece by piece.',
    W: 620, H: 330,
    params: [
      { k: 'path', label: 'Request path (GET)', type: 'text', v: '/api/v1/users/42/orders' },
      { k: 'slash', label: 'RedirectTrailingSlash (Gin default: on)', type: 'check', v: true }
    ],
    tips: [
      { t: 'Play it: the router eats /, then api/v1/, then users, then /, then 42 as :id, then /orders.', play: true },
      { t: 'A catch all route: everything after static/ becomes filepath.', set: { path: '/static/css/site.css' }, play: true },
      { t: 'A trailing slash: Gin answers 301 and points to the path without it.', set: { path: '/api/v1/posts/' }, play: true },
      { t: 'No such route: Gin answers 404 Not Found.', set: { path: '/api/v2/users' }, play: true }
    ],
    frames(p) {
      let path = String(p.path).trim();
      if (!path.startsWith('/')) throw new Error('A path starts with a slash, for example /api/v1/users/42.');
      if (/\s/.test(path) || path.length > 60) throw new Error('Use a path with no spaces, at most 60 characters.');
      path = path.split('?')[0];
      const fr = [{ cur: null, rest: path, params: {}, say: `A request arrives: <code>GET ${esc(path)}</code>. The router takes the tree for GET and starts at its root.` }];
      const hit = match(path, fr, {});
      if (hit) {
        const ps = Object.entries(fr[fr.length - 1].params).map(([k, v]) => `c.Param("${k}") = "${esc(v)}"`).join(', ');
        fr.push({ cur: hit, ok: true, rest: '', params: fr[fr.length - 1].params, done: true, code: 200, say: `The whole path is eaten at a node with a handler, so Gin calls <b>${hit.h}</b>. ${ps ? 'Inside it, ' + ps + '.' : 'There are no path parameters.'} The cost depended on the length of the path, not on how many routes exist.` });
        return fr;
      }
      const alt = path.endsWith('/') && path.length > 1 ? path.slice(0, -1) : path + '/';
      const tmp = [];
      if (p.slash && match(alt, tmp, {})) {
        fr.push({ cur: null, rest: '', params: {}, done: true, code: 301, say: `No handler for <code>${esc(path)}</code>, but <code>${esc(alt)}</code> has one. With RedirectTrailingSlash on, Gin answers <b>301 Moved Permanently</b> with Location: ${esc(alt)} (307 for methods other than GET).` });
        return fr;
      }
      fr.push({ cur: null, rest: '', params: {}, done: true, code: 404, say: 'No route matches, so Gin answers <b>404 Not Found</b>. Every route was ruled out without testing them one by one.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, cw = 98, X = col => 12 + col * (cw + 3), Y = row => 18 + row * 58;
      all.forEach(n => {
        if (n.par) { const a = n.par; D.line(z.g, X(a.col) + (a.row === n.row ? cw : cw / 2), Y(a.row) + (a.row === n.row ? 17 : 34), X(n.col) + (a.row === n.row ? 0 : 4), Y(n.row) + 17, c.ink2, 1.2); }
      });
      all.forEach(n => {
        const on = f.cur === n, look = f.look === n;
        const fill = on ? tint(z, f.bad ? c.red : f.ok ? c.green : c.cv, 0.3) : look ? tint(z, c.cv, 0.12) : n.k !== 's' ? tint(z, c.orange || c.cv, 0.12) : c.surf;
        box(z, X(n.col), Y(n.row), cw, 34, n.p, { mono: true, s: 12.5, b: on, fill, stroke: on || look ? c.cv : c.line, w: on ? 2.4 : 1.2, dash: look ? [5, 3] : undefined });
        if (n.h) D.text(z.g, n.h, X(n.col) + cw / 2, Y(n.row) + 47, { a: 'center', s: 10.5, c: c.ink2 });
      });
      const ps = Object.entries(f.params || {}).map(([k, v]) => `${k} = "${v}"`);
      panel(z, 12, 248, 596, 74, 'router state', [
        { t: 'left to match: ' + (f.rest === '' ? '(nothing)' : f.rest) },
        { t: 'params: ' + (ps.length ? ps.join(', ') : '(none)') + (f.code ? '     status ' + f.code : ''), b: !!f.code, c: f.code ? (f.code === 200 ? c.green : f.code === 301 ? c.cv : c.red) : c.ink }]);
    }
  });
})();

/* =====================================================================================================
   Go services 1.1  binding and validation: ShouldBindJSON, then the binding tags, field by field
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint, panel } = GOZ;
  const esc = CVZ.esc;
  const RULES = [
    { f: 'Name', j: 'name', tag: 'required,min=2,max=40' },
    { f: 'Email', j: 'email', tag: 'required,email' },
    { f: 'Age', j: 'age', tag: 'gte=13,lte=130' },
    { f: 'Plan', j: 'plan', tag: 'required,oneof=free pro team' }
  ];
  function check(r, v) {
    const has = v !== undefined && v !== null && v !== '' && v !== 0;
    for (const t of r.tag.split(',')) {
      const [k, a] = t.split('=');
      if (k === 'required' && !has) return ['required', 'is required'];
      if (!has) return null;
      if (k === 'min' && String(v).length < +a) return [t, `must be at least ${a} characters`];
      if (k === 'max' && String(v).length > +a) return [t, `must be at most ${a} characters`];
      if (k === 'email' && !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(String(v))) return ['email', 'must be an email address'];
      if (k === 'gte' && !(+v >= +a)) return [t, `must be ${a} or more`];
      if (k === 'lte' && !(+v <= +a)) return [t, `must be ${a} or less`];
      if (k === 'oneof' && !a.split(' ').includes(String(v))) return [t, `must be one of ${a.split(' ').join(', ')}`];
    }
    return null;
  }
  trace('ginbind', {
    title: 'ShouldBindJSON and binding tags, one field at a time',
    sub: 'The handler binds the body into a SignUp struct. First the JSON is decoded, then the validator checks each binding tag. Edit the body and watch which rule stops it.',
    W: 620, H: 300,
    params: [{ k: 'body', label: 'JSON body', type: 'area', v: '{"name": "Asha", "email": "asha@example.com", "age": 29, "plan": "pro"}' }],
    tips: [
      { t: 'Play it: every rule passes, so the handler answers 201 Created.', play: true },
      { t: 'Broken JSON: decoding fails before any rule is checked, so 400.', set: { body: '{"name": "Asha", "email": }' }, play: true },
      { t: 'Two broken rules: the validator reports both fields, and the API answers 422 with a list.', set: { body: '{"name": "A", "email": "not-an-email", "age": 29, "plan": "pro"}' }, play: true },
      { t: 'A plan that is not in oneof: 422 for plan only.', set: { body: '{"name": "Ravi", "email": "ravi@example.com", "age": 40, "plan": "gold"}' }, play: true }
    ],
    frames(p) {
      const st = RULES.map(() => ''), errs = [];
      const fr = [{ st: st.slice(), errs: [], say: 'The handler calls <code>c.ShouldBindJSON(&amp;in)</code>. Gin reads the body and decodes it into the struct.' }];
      let v;
      try { v = JSON.parse(p.body); } catch (e) {
        fr.push({ st: st.slice(), errs: [], code: 400, say: 'Decoding fails, because the body is not valid JSON. No rule is checked. The handler answers <b>400 Bad Request</b>.', res: '{"error":"body is not valid JSON"}' });
        return fr;
      }
      if (typeof v !== 'object' || Array.isArray(v) || v === null) { fr.push({ st, errs, code: 400, say: 'The body must be a JSON object, so the handler answers <b>400</b>.', res: '{"error":"body must be an object"}' }); return fr; }
      fr.push({ st: st.slice(), errs: [], say: 'Decoding works. Missing fields keep their zero value: an empty string or 0.' });
      RULES.forEach((r, i) => {
        const bad = check(r, v[r.j]);
        st[i] = bad ? 'bad' : 'ok';
        if (bad) errs.push({ field: r.j, rule: bad[0], msg: bad[1] });
        fr.push({ st: st.slice(), errs: errs.slice(), say: `${bad ? 'A rule fails.' : 'All rules pass.'} Field <code>${r.f}</code> has value <code>${esc(JSON.stringify(v[r.j] ?? null))}</code> and tag <code>binding:"${r.tag}"</code>${bad ? `: it ${bad[1]} (rule <code>${esc(bad[0])}</code>).` : '.'}` });
      });
      if (errs.length) fr.push({ st, errs, code: 422, say: `The validator returns <code>validator.ValidationErrors</code> with ${errs.length} field error${errs.length > 1 ? 's' : ''}. The handler turns them into <b>422 Unprocessable Content</b> with one entry per field.`, res: JSON.stringify({ errors: errs.map(e => ({ field: e.field, rule: e.rule })) }) });
      else fr.push({ st, errs, code: 201, say: 'Every rule passes. The handler saves the sign up and answers <b>201 Created</b>.', res: JSON.stringify({ name: v.name, plan: v.plan }) });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      RULES.forEach((r, i) => {
        const y = 14 + i * 44, s = f.st[i];
        box(z, 14, y, 120, 36, r.f, { b: true, mono: true, fill: s === 'bad' ? tint(z, c.red, 0.25) : s === 'ok' ? tint(z, c.green, 0.22) : c.surf });
        D.text(z.g, `binding:"${r.tag}"`, 146, y + 23, { s: 12.5, mono: true, c: c.ink });
        if (s) D.text(z.g, s === 'ok' ? 'pass' : 'fail', 604, y + 23, { a: 'right', s: 12.5, b: true, c: s === 'ok' ? c.green : c.red });
      });
      if (f.code) panel(z, 14, 196, 592, 96, 'response', [{ t: 'HTTP ' + f.code, b: true, c: f.code === 201 ? c.green : c.red }, { t: f.res || '', s: 11.5 }]);
    }
  });
})();

/* =====================================================================================================
   Go services 1.2  the middleware onion: c.Next() goes in, c.Abort() stops the way in, the way out still runs
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, rr, tint } = GOZ;
  const CH = [
    ['RequestID', 'set X-Request-Id', 'nothing more to do'],
    ['Logger', 'start := time.Now()', 'log status and time'],
    ['Recovery', 'defer recover()', 'write 500 if it panicked'],
    ['Auth', 'check the JWT', 'nothing more to do'],
    ['RequireRole', 'role == "admin"?', 'nothing more to do'],
    ['handler', 'delete the order', '']
  ];
  trace('ginonion', {
    title: 'The Gin middleware chain: c.Next() and c.Abort()',
    sub: 'A route group has the chain RequestID, Logger, Recovery, Auth, RequireRole("admin") and the handler. Gin keeps an index into this list. c.Next() moves it forward. c.Abort() makes it jump to the end.',
    W: 620, H: 330,
    params: [
      { k: 'tok', label: 'Authorization header', type: 'select', v: 'admin', opts: [['admin', 'valid token, role admin'], ['user', 'valid token, role user'], ['none', 'no token'], ['exp', 'expired token']] },
      { k: 'panic', label: 'The handler panics', type: 'check', v: false }
    ],
    tips: [
      { t: 'Play it: an admin goes all the way in, then the way out runs in reverse.', play: true },
      { t: 'A normal user: RequireRole calls c.AbortWithStatusJSON(403). The handler never runs, but Logger still logs.', set: { tok: 'user', panic: false }, play: true },
      { t: 'No token: Auth aborts with 401 before RequireRole runs.', set: { tok: 'none', panic: false }, play: true },
      { t: 'A panic in the handler: Recovery turns it into 500 and the server keeps running.', set: { tok: 'admin', panic: true }, play: true }
    ],
    frames(p) {
      const fr = [], open = [];
      let code = 0;
      const go = (i, say, o = {}) => { fr.push({ i, open: open.slice(), code, say, ...o }); };
      go(-1, 'A request <code>DELETE /admin/orders/7</code> arrives. Gin finds the route and its chain of 6 handlers. The index starts at 0.');
      for (let i = 0; i < 5; i++) {
        const [n, before] = CH[i];
        if (i === 3 && (p.tok === 'none' || p.tok === 'exp')) {
          code = 401; open.push(i);
          go(i, `${n} runs: ${p.tok === 'none' ? 'there is no Bearer token' : 'the token signature is fine but exp is in the past'}. It calls <code>c.AbortWithStatusJSON(401, ...)</code> and returns. Abort sets the index past the end, so nothing deeper runs.`, { abort: true });
          break;
        }
        if (i === 4 && p.tok === 'user') {
          code = 403; open.push(i);
          go(i, `${n} runs: the token is valid but its role claim is "user", not "admin". It calls <code>c.AbortWithStatusJSON(403, ...)</code>. Authenticated, but not allowed.`, { abort: true });
          break;
        }
        open.push(i);
        go(i, `${n} runs its code before <code>c.Next()</code>: ${before}. Then <code>c.Next()</code> moves the index to ${i + 1} and calls the next handler.`);
      }
      if (open.length === 5) {
        open.push(5);
        if (p.panic) { go(5, 'The handler panics with a nil map write. The panic unwinds the stack through every middleware above it.', { bad: true }); }
        else { code = 204; go(5, 'The handler runs: it deletes order 7 and writes <b>204 No Content</b>. It does not call c.Next(), the chain is over.'); }
      }
      for (let k = open.length - 1; k >= 0; k--) {
        const i = open[k], [n, , after] = CH[i];
        if (i === 5) { open.pop(); continue; }
        if (i === 2 && p.panic && !code) { code = 500; go(i, 'Recovery catches it. Its deferred <code>recover()</code> stops the panic, logs the stack and writes <b>500 Internal Server Error</b>. The server keeps serving other requests.', { out: true }); }
        else if (p.panic && !code) { go(i, `The panic passes through ${n}. Its code after <code>c.Next()</code> does not run, because the stack is unwinding.`, { out: true, bad: true }); }
        else go(i, `Back in ${n}, after <code>c.Next()</code> returned: ${after}.${i === 1 ? ` It logs status ${code}${code === 401 || code === 403 ? ', even though the request was aborted' : code === 500 ? ' with the request id, because Recovery sits inside Logger' : ''}.` : ''}`, { out: true });
        open.pop();
      }
      fr.push({ i: -1, open: [], code, done: true, say: `The client gets <b>${code}</b>. Order in: ${CH.slice(0, Math.max(...fr.map(f => f.i)) + 1).map(x => x[0]).join(', ')}. Order out: the reverse. ${p.panic ? "Below Recovery, the code after c.Next() was skipped by the panic. Above it, everything ran normally." : "Code after c.Next() runs for every middleware that was entered, even after an abort."}` });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      CH.forEach(([n, before, after], i) => {
        const x = 10 + i * 30, y = 10 + i * 26, w = 600 - i * 60, h = 290 - i * 46;
        const on = f.i === i, open = f.open.includes(i);
        const col = on && (f.abort || f.bad) ? c.red : on ? c.cv : c.cv;
        rr(z.g, x, y, w, h, 12, { fill: on ? tint(z, col, 0.28) : open ? tint(z, c.cv, 0.1) : c.surf, stroke: on ? col : c.line, w: on ? 2.4 : 1.1 });
        D.text(z.g, `${i}  ${n}`, x + 10, y + 18, { s: 12.5, b: true, mono: true, c: open || on ? c.ink : c.ink2 });
        if (on && i < 5) D.text(z.g, f.out ? 'after c.Next()' : f.abort ? 'c.Abort()' : 'c.Next()', x + w - 10, y + 18, { a: 'right', s: 12, b: true, mono: true, c: f.abort ? c.red : c.ink });
      });
      if (f.code) D.text(z.g, 'status ' + f.code, 310, 322, { a: 'center', s: 13.5, b: true, c: f.code < 400 ? c.green : c.red });
    }
  });
})();

/* =====================================================================================================
   Go services 1.2  rate limiting with a token bucket (golang.org/x/time/rate)
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint } = GOZ;
  trace('ginbucket', {
    title: 'A token bucket rate limiter, request by request',
    sub: 'rate.NewLimiter(r, b) fills a bucket with r tokens per second, up to b. Each request takes one token. An empty bucket means 429 Too Many Requests.',
    W: 620, H: 300,
    params: [
      { k: 'r', label: 'Tokens per second (r)', type: 'range', v: 2, min: 1, max: 10 },
      { k: 'b', label: 'Bucket size (burst b)', type: 'range', v: 3, min: 1, max: 8 },
      { k: 't', label: 'Request times in seconds', type: 'text', v: '0 0 0 0 0.2 0.6 1.5 1.5' }
    ],
    tips: [
      { t: 'Play it: 3 tokens allow a burst of 3, the 4th request at the same moment gets 429.', play: true },
      { t: 'A bigger bucket lets a bigger burst through.', set: { b: 6 }, play: true },
      { t: 'Steady traffic below the rate never sees a 429.', set: { r: 2, b: 1, t: '0 0.5 1 1.5 2 2.5' }, play: true }
    ],
    frames(p) {
      const r = +p.r, b = +p.b;
      const ts = String(p.t).trim().split(/[\s,]+/).filter(Boolean).map(Number);
      if (!ts.length || ts.some(x => isNaN(x) || x < 0)) throw new Error('Type times in seconds, for example 0 0 0.5 1.');
      if (ts.length > 16) throw new Error('Use at most 16 requests.');
      for (let i = 1; i < ts.length; i++) if (ts[i] < ts[i - 1]) throw new Error('Times must not go backwards.');
      let tok = b, last = 0;
      const rows = [];
      const fr = [{ rows: [], tok, t: 0, say: `The bucket starts full with ${b} token${b > 1 ? 's' : ''}. It refills at ${r} per second and never holds more than ${b}.` }];
      ts.forEach((t, i) => {
        const add = (t - last) * r;
        tok = Math.min(b, tok + add); last = t;
        const ok = tok >= 1 - 1e-9;
        const before = tok;
        if (ok) tok -= 1;
        const wait = ok ? 0 : (1 - before) / r;
        rows.push({ t, ok, left: tok });
        fr.push({ rows: rows.slice(), tok, t, say: `${ok ? 'Allowed.' : 'Refused.'} Request ${i + 1} comes at ${t} s. ${add > 0 ? `The bucket refilled by ${(Math.round(add * 100) / 100)} to ${Math.round(before * 100) / 100}. ` : ''}${ok ? `It takes one token, ${Math.round(tok * 100) / 100} left, and the handler runs.` : `Less than one token is there, so the middleware answers <b>429</b> with Retry-After of about ${Math.ceil(wait)} s (a token is back in ${Math.round(wait * 100) / 100} s).`}` });
      });
      const n = rows.filter(x => x.ok).length;
      fr.push({ rows, tok, t: last, done: true, say: `${n} of ${rows.length} requests were allowed. Over a long time the limiter lets through about r per second, plus one burst of b.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, b = +z.p.b;
      D.text(z.g, 'bucket', 14, 22, { s: 12, b: true, c: c.ink2 });
      for (let i = 0; i < b; i++) {
        const fill = Math.max(0, Math.min(1, f.tok - i));
        box(z, 14 + i * 44, 32, 38, 38, '', { fill: fill > 0.99 ? tint(z, c.cv, 0.5) : fill > 0 ? tint(z, c.cv, 0.2) : c.surf });
      }
      D.text(z.g, `${Math.round(f.tok * 100) / 100} tokens at ${f.t} s`, 14 + b * 44 + 10, 56, { s: 12.5, c: c.ink, mono: true });
      f.rows.forEach((row, i) => {
        const x = 14 + (i % 8) * 74, y = 100 + Math.floor(i / 8) * 90;
        box(z, x, y, 68, 40, row.ok ? '200' : '429', { b: true, mono: true, fill: tint(z, row.ok ? c.green : c.red, 0.25) });
        D.text(z.g, row.t + ' s', x + 34, y + 56, { a: 'center', s: 11, c: c.ink2, mono: true });
      });
    }
  });
})();

/* =====================================================================================================
   Go services 2.1  a pgx pool lends a connection, a transaction commits or rolls back
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint, panel } = GOZ;
  trace('pgxtx', {
    title: 'pgxpool and a money transfer inside one transaction',
    sub: 'Requests borrow a connection from the pool. Request 1 moves money from account A to account B with BEGIN, two UPDATEs and COMMIT. Any error means ROLLBACK, and nobody ever sees half a transfer.',
    W: 620, H: 330,
    params: [
      { k: 'max', label: 'pool MaxConns', type: 'range', v: 2, min: 1, max: 4 },
      { k: 'req', label: 'Requests at the same moment', type: 'range', v: 3, min: 1, max: 6 },
      { k: 'bal', label: 'Balance of A', type: 'range', v: 100, min: 0, max: 200, step: 10 },
      { k: 'amt', label: 'Amount to move', type: 'range', v: 30, min: 10, max: 250, step: 10 },
      { k: 'fail', label: 'Something goes wrong', type: 'select', v: 'none', opts: [['none', 'nothing'], ['app', 'an error after the first UPDATE'], ['cancel', 'the client gives up (context cancelled)']] }
    ],
    tips: [
      { t: 'Play it: the transfer commits and both rows change together.', play: true },
      { t: 'Move more than A has: the CHECK (balance >= 0) constraint fails and everything rolls back.', set: { amt: 150, fail: 'none' }, play: true },
      { t: 'An error between the two UPDATEs: the deferred Rollback undoes the first one.', set: { amt: 30, fail: 'app' }, play: true },
      { t: 'One connection only: every other request waits until request 1 releases it.', set: { max: 1, req: 4, fail: 'none', amt: 30 }, play: true }
    ],
    frames(p) {
      const N = +p.max, R = +p.req, A0 = +p.bal, B0 = 50, amt = +p.amt;
      const S = (o) => Object.assign({ N, R, held: Math.min(N, R), ca: A0, cb: B0, ta: null, tb: null, tx: '' }, o);
      const fr = [S({ held: 0, say: `${R} request${R > 1 ? 's' : ''} call <code>pool.Begin(ctx)</code> or <code>pool.Query(ctx)</code> at once. The pool has room for ${N} connection${N > 1 ? 's' : ''}.` })];
      fr.push(S({ say: `${Math.min(N, R)} request${Math.min(N, R) > 1 ? 's get' : ' gets'} a connection.${R > N ? ` ${R - N} wait${R - N > 1 ? '' : 's'} inside Acquire until one comes back.` : ''} Request 1 holds connection 1.` }));
      fr.push(S({ tx: 'BEGIN', ta: A0, tb: B0, say: '<code>tx, err := pool.Begin(ctx)</code> sends BEGIN. From now on, request 1 sees its own changes. Everyone else still sees the committed rows.' }));
      fr.push(S({ tx: 'BEGIN', ta: A0, tb: B0, say: '<code>defer tx.Rollback(ctx)</code> is written straight away. If the function returns early, the transaction is undone. After Commit it does nothing.' }));
      if (A0 - amt < 0) {
        fr.push(S({ tx: 'ERROR', ta: A0, tb: B0, bad: true, say: `The first UPDATE fails. A would be ${A0} - ${amt} = ${A0 - amt}, which breaks <code>CHECK (balance &gt;= 0)</code>. Postgres returns SQLSTATE 23514, and pgx returns it as a *pgconn.PgError.` }));
        return end(fr, S, 'the check failed', A0, B0, R, N);
      }
      fr.push(S({ tx: 'UPDATE A', ta: A0 - amt, tb: B0, say: `<code>UPDATE accounts SET balance = balance - ${amt} WHERE id = 'A'</code>. Inside the transaction A is now ${A0 - amt}. Other connections still read ${A0}.` }));
      if (p.fail !== 'none') {
        fr.push(S({ tx: 'ERROR', ta: A0 - amt, tb: B0, bad: true, say: p.fail === 'app' ? 'The Go code returns an error before the second UPDATE, for example a fraud check said no.' : 'The client hangs up. The request context is cancelled, so pgx stops the next query and returns context.Canceled.' }));
        return end(fr, S, p.fail === 'app' ? 'the function returned an error' : 'the context was cancelled', A0, B0, R, N);
      }
      fr.push(S({ tx: 'UPDATE B', ta: A0 - amt, tb: B0 + amt, say: `<code>UPDATE accounts SET balance = balance + ${amt} WHERE id = 'B'</code>. Inside the transaction B is ${B0 + amt}. The total is still ${A0 + B0}.` }));
      fr.push(S({ tx: 'COMMIT', ca: A0 - amt, cb: B0 + amt, ta: null, tb: null, ok: true, say: `<code>tx.Commit(ctx)</code>. Both changes become visible together: A = ${A0 - amt}, B = ${B0 + amt}. The deferred Rollback later does nothing.` }));
      fr.push(S({ held: Math.min(N, R) - 1, ca: A0 - amt, cb: B0 + amt, done: true, ok: true, say: release(R, N) }));
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      D.text(z.g, `pool (MaxConns ${f.N})`, 14, 20, { s: 12, b: true, c: c.ink2 });
      for (let i = 0; i < f.N; i++) {
        const busy = i < f.held;
        box(z, 14 + i * 76, 30, 70, 36, i === 0 && busy ? 'conn 1: req 1' : busy ? `conn ${i + 1}: busy` : `conn ${i + 1}: idle`, { s: 11, mono: true, fill: busy ? tint(z, i === 0 ? c.cv : c.ink2, 0.25) : c.surf });
      }
      const wait = Math.max(0, f.R - f.N);
      D.text(z.g, wait ? `${wait} waiting in Acquire` : 'nobody waits', 14, 86, { s: 12, c: wait ? c.red : c.ink2 });
      const tbl = (x, title, a, b, hl) => {
        D.text(z.g, title, x, 116, { s: 12, b: true, c: c.ink2 });
        box(z, x, 124, 130, 30, 'id', { s: 12, b: true, fill: c.bg }); box(z, x + 130, 124, 130, 30, 'balance', { s: 12, b: true, fill: c.bg });
        [['A', a], ['B', b]].forEach(([id, v], k) => {
          box(z, x, 154 + k * 30, 130, 30, id, { mono: true, s: 12.5 });
          box(z, x + 130, 154 + k * 30, 130, 30, v === null ? '-' : String(v), { mono: true, s: 12.5, b: hl, fill: hl ? tint(z, f.bad ? c.red : c.cv, 0.18) : c.surf });
        });
      };
      tbl(14, 'committed rows (what everyone sees)', f.ca, f.cb, f.ok);
      tbl(330, 'inside the transaction of request 1', f.ta, f.tb, f.ta !== null);
      if (f.tx) box(z, 14, 236, 592, 36, 'last statement: ' + f.tx, { mono: true, s: 12.5, b: true, fill: tint(z, f.bad ? c.red : f.ok ? c.green : c.cv, 0.18) });
      panel(z, 14, 282, 592, 40, '', [{ t: `total money: ${f.ca + f.cb} committed`, s: 12 }]);
    }
  });
  function release(R, N) {
    return `Request 1 returns and its connection goes back to the pool.${R > N ? ' The first waiting request takes it at once.' : ''}`;
  }
  function end(fr, S, why, A0, B0, R, N) {
    fr.push(S({ tx: 'ROLLBACK', ta: null, tb: null, ca: A0, cb: B0, say: `The deferred <code>tx.Rollback(ctx)</code> runs because ${why}. Postgres throws away every change of the transaction. A is still ${A0}, B is still ${B0}.` }));
    fr.push(S({ held: Math.min(N, R) - 1, ca: A0, cb: B0, done: true, say: release(R, N) + ' The handler answers with an error, and no money was lost or made.' }));
    return fr;
  }
})();

/* =====================================================================================================
   Go services 2.1  goose migrations: up and down, one file at a time, each in its own transaction
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint, panel } = GOZ;
  const M = [
    ['00001_create_accounts.sql', 'CREATE TABLE accounts', 'DROP TABLE accounts'],
    ['00002_add_email.sql', 'ADD COLUMN email text', 'DROP COLUMN email'],
    ['00003_index_email.sql', 'CREATE UNIQUE INDEX', 'DROP INDEX'],
    ['00004_add_balance_check.sql', 'ADD CHECK (balance >= 0)', 'DROP CONSTRAINT']
  ];
  trace('goosemig', {
    title: 'goose up and goose down',
    sub: 'goose keeps the applied version in a table called goose_db_version. up applies every newer file in order. down undoes the newest one. Each file runs in its own transaction.',
    W: 620, H: 300,
    params: [
      { k: 'cur', label: 'Version the database is at', type: 'range', v: 1, min: 0, max: 4 },
      { k: 'cmd', label: 'Command', type: 'select', v: 'up', opts: [['up', 'goose up'], ['down', 'goose down'], ['to2', 'goose up-to 2'], ['reset', 'goose reset']] },
      { k: 'bad', label: 'File 00004 fails (old rows have a negative balance)', type: 'check', v: false }
    ],
    tips: [
      { t: 'Play it: from version 1, goose up applies 2, 3 and 4.', play: true },
      { t: 'A failing file: 00004 rolls back by itself and goose stops at version 3.', set: { cur: 1, cmd: 'up', bad: true }, play: true },
      { t: 'goose down undoes only the newest migration.', set: { cur: 4, cmd: 'down', bad: false }, play: true }
    ],
    frames(p) {
      let v = +p.cur;
      const fr = [{ v, run: -1, say: `<code>goose_db_version</code> says the database is at version ${v}. goose reads the migrations folder and compares.` }];
      const up = to => {
        if (v >= to) { fr.push({ v, run: -1, done: true, say: `Nothing to do. The database is already at version ${v}.` }); return; }
        while (v < to) {
          const i = v;
          if (i === 3 && p.bad) {
            fr.push({ v, run: i, bad: true, say: `Running ${M[i][0]}: ${M[i][1]} fails, because an old row breaks the check. Its transaction rolls back, so the table is exactly as before.` });
            fr.push({ v, run: -1, done: true, bad: true, say: `goose stops with an error and the version stays ${v}. Fix the data with a new migration first, then run up again. Never edit a migration that already ran somewhere else.` });
            return;
          }
          fr.push({ v, run: i, say: `Running ${M[i][0]} inside BEGIN and COMMIT: ${M[i][1]}.` });
          v++;
          fr.push({ v, run: -1, say: `It worked. goose writes version ${v} into goose_db_version in the same transaction.` });
        }
        fr.push({ v, run: -1, done: true, say: `Done. The database is at version ${v}. Running up again does nothing, so it is safe in every deploy.` });
      };
      const down = to => {
        if (v <= to) { fr.push({ v, run: -1, done: true, say: 'Nothing to undo.' }); return; }
        while (v > to) {
          const i = v - 1;
          fr.push({ v, run: i, down: true, say: `Running the Down part of ${M[i][0]}: ${M[i][2]}.` });
          v--;
          fr.push({ v, run: -1, say: `Version ${v + 1} is removed from goose_db_version. The database is at version ${v}.` });
        }
        fr.push({ v, run: -1, done: true, say: `Done at version ${v}. A Down that drops a table or column also drops its data, so in production teams often roll forward with a new fix instead.` });
      };
      if (p.cmd === 'up') up(4); else if (p.cmd === 'to2') { if (v > 2) { fr.push({ v, run: -1, done: true, say: 'up-to only goes forward. The database is already past version 2, so nothing happens.' }); } else up(2); }
      else if (p.cmd === 'down') down(v - 1); else down(0);
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      M.forEach((m, i) => {
        const y = 14 + i * 48, applied = i < f.v, on = f.run === i;
        box(z, 14, y, 250, 40, m[0], { mono: true, s: 12, b: on, fill: on ? tint(z, f.bad ? c.red : f.down ? c.orange || c.cv : c.cv, 0.3) : applied ? tint(z, c.green, 0.2) : c.surf, dash: applied || on ? undefined : [5, 3] });
        D.text(z.g, on ? (f.down ? m[2] : m[1]) : applied ? 'applied' : 'pending', 278, y + 25, { s: 12.5, mono: on, b: on, c: on ? c.ink : applied ? c.green : c.ink2 });
      });
      panel(z, 14, 212, 592, 80, 'goose_db_version', [{ t: `current version: ${f.v}`, b: true }, { t: f.v ? `rows for versions 1 to ${f.v}, each with is_applied = true` : 'only the row for version 0' }]);
    }
  });
})();

/* =====================================================================================================
   Go services 2.2  a table test, run case by case with t.Run
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint, panel } = GOZ;
  const esc = CVZ.esc;
  const CASES = [
    ['good book', '{"title":"Go","year":2015}', 201],
    ['empty title', '{"title":"","year":2015}', 422],
    ['year too old', '{"title":"Old","year":1400}', 422],
    ['year 1450 is fine', '{"title":"Bible","year":1450}', 201],
    ['broken JSON', '{"title":', 400],
    ['missing year', '{"title":"No year"}', 422]
  ];
  const real = (bug, body) => {
    let v;
    try { v = JSON.parse(body); } catch (e) { return 400; }
    if (!v.title && bug !== 'title') return 422;
    const y = v.year || 0;
    if (bug === 'edge' ? y <= 1450 : y < 1450) return 422;
    if (y > 2026) return 422;
    return 201;
  };
  trace('gosvctable', {
    title: 'A table test, case by case',
    sub: 'TestCreateBook has one table of cases. A loop calls t.Run for each one, sends the body to the handler with httptest, and compares the status with the want column.',
    W: 620, H: 330,
    params: [
      { k: 'bug', label: 'Put a bug in the handler', type: 'select', v: 'none', opts: [['none', 'no bug'], ['edge', 'year check also refuses 1450 (off by one)'], ['title', 'forgot to check the title']] },
      { k: 'run', label: 'go test -run (pattern, empty = all)', type: 'text', v: '' }
    ],
    tips: [
      { t: 'Play it: six cases, six passes.', play: true },
      { t: 'An off by one bug: only the edge case at exactly 1450 catches it.', set: { bug: 'edge', run: '' }, play: true },
      { t: 'Run only some cases, as with go test -run TestCreateBook/year.', set: { bug: 'none', run: 'year' }, play: true }
    ],
    frames(p) {
      const pat = String(p.run).trim();
      let re = null;
      try { re = pat ? new RegExp(pat.replace(/ /g, '_')) : null; } catch (e) { throw new Error('The -run pattern is a regular expression. Check its brackets.'); }
      const rows = CASES.map(([n, b, w]) => ({ n, b, w, got: null, st: '' }));
      const fr = [{ rows: rows.map(r => ({ ...r })), cur: -1, say: `The table has ${rows.length} cases. Each row is a name, a request body and the status we want.` }];
      let pass = 0, fail = 0, skip = 0;
      rows.forEach((r, i) => {
        const name = r.n.replace(/ /g, '_');
        if (re && !re.test(name)) { r.st = 'skip'; skip++; fr.push({ rows: rows.map(x => ({ ...x })), cur: i, say: `Skipped. <code>${esc(name)}</code> does not match <code>-run ${esc(pat)}</code>, so t.Run does not run it.` }); return; }
        r.got = real(p.bug, r.b);
        r.st = r.got === r.w ? 'ok' : 'bad';
        if (r.st === 'ok') pass++; else fail++;
        fr.push({ rows: rows.map(x => ({ ...x })), cur: i, say: `${r.st === 'ok' ? 'PASS.' : 'FAIL.'} <code>t.Run("${esc(name)}")</code> posts <code>${esc(r.b)}</code>. Got ${r.got}, want ${r.w}.${r.st === 'bad' ? ` It prints <code>got ${r.got}, want ${r.w}</code> and carries on with the next case.` : ''}` });
      });
      fr.push({ rows: rows.map(x => ({ ...x })), cur: -1, done: true, fail, say: fail ? `<b>FAIL</b>: ${fail} case${fail > 1 ? 's' : ''} failed, ${pass} passed${skip ? `, ${skip} skipped` : ''}. Each failure names its case, so you know exactly which input broke.` : `<b>ok</b>: ${pass} passed${skip ? `, ${skip} skipped by -run` : ''}. Adding a new case is one new line in the table.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      const cols = [['name', 150], ['body', 250], ['want', 60], ['got', 60], ['', 72]];
      let x = 14;
      cols.forEach(([h, w]) => { box(z, x, 10, w, 28, h, { b: true, s: 12, fill: c.bg }); x += w; });
      f.rows.forEach((r, i) => {
        const y = 38 + i * 34, on = f.cur === i;
        let xx = 14;
        const fill = on ? tint(z, c.cv, 0.18) : c.surf;
        [r.n, r.b, String(r.w), r.got === null ? '' : String(r.got)].forEach((t, k) => { box(z, xx, y, cols[k][1], 34, t, { mono: k > 0, s: 12, fill: k === 3 && r.st === 'bad' ? tint(z, c.red, 0.25) : fill }); xx += cols[k][1]; });
        box(z, xx, y, 72, 34, r.st === 'ok' ? 'PASS' : r.st === 'bad' ? 'FAIL' : r.st === 'skip' ? 'skip' : '', { b: true, s: 12, fill: r.st === 'ok' ? tint(z, c.green, 0.25) : r.st === 'bad' ? tint(z, c.red, 0.25) : fill, c: r.st === 'skip' ? c.ink2 : c.ink });
      });
      if (f.done) panel(z, 14, 256, 592, 64, 'go test', [{ t: f.fail ? '--- FAIL: TestCreateBook' : 'ok  example.com/books', b: true, c: f.fail ? c.red : c.green }]);
    }
  });
})();

/* =====================================================================================================
   Go services 2.2  fakes by interface: the handler talks to a Store, the test chooses which one
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { D, box, tint, panel, flow } = GOZ;
  trace('gofake', {
    title: 'One handler, three stores behind one interface',
    sub: 'The handler only knows the BookStore interface. A test can plug in a fake that keeps books in a map, a fake that always fails, or the real Postgres store.',
    W: 620, H: 300,
    params: [
      { k: 'store', label: 'Store the test plugs in', type: 'select', v: 'map', opts: [['map', 'memFake: a map in memory'], ['err', 'failFake: always returns an error'], ['pg', 'PGStore: real Postgres']] },
      { k: 'n', label: 'How many handler tests use it', type: 'range', v: 200, min: 10, max: 2000, step: 10 }
    ],
    tips: [
      { t: 'Play it: the map fake is quick and needs nothing installed.', play: true },
      { t: 'The failing fake tests the error path, which is hard to cause with a real database.', set: { store: 'err' }, play: true },
      { t: 'The real store proves the SQL works, but every test needs a database.', set: { store: 'pg' }, play: true }
    ],
    frames(p) {
      const s = p.store, n = +p.n;
      const fr = [{ st: ['cur', '', ''], say: 'The test builds the router with <code>NewRouter(store)</code>. The handler holds a <code>BookStore</code>, which is an interface with Create and Get.' }];
      fr.push({ st: ['ok', 'cur', ''], say: 'The test sends <code>POST /books</code> through httptest. The handler decodes and validates, then calls <code>store.Create(ctx, b)</code>.' });
      if (s === 'map') fr.push({ st: ['ok', 'ok', 'ok'], code: 201, say: 'memFake puts the book in a map under a mutex and returns id 1. No network, no disk.' });
      else if (s === 'err') fr.push({ st: ['ok', 'ok', 'bad'], code: 500, say: 'failFake returns <code>errors.New("disk full")</code>. Now the test can check that the handler answers 500 and does not leak the message.' });
      else fr.push({ st: ['ok', 'ok', 'ok'], code: 201, say: 'PGStore runs a real INSERT on Postgres. If the SQL has a typo or a constraint is wrong, this test fails, and a fake never would.' });
      fr.push({ st: ['ok', 'ok', s === 'err' ? 'bad' : 'ok'], code: s === 'err' ? 500 : 201, done: true, say: s === 'pg' ? `The real store found real bugs, but each of the ${n} tests now needs a running Postgres and a clean table. Keep these tests fewer and focused on the SQL.` : `A fake has no network and no disk, so all ${n} tests can run in parallel in well under a second. Use fakes for handler logic and a smaller set of tests on the real store.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      flow(z, ['test\n(httptest)', 'handler', 'BookStore\ninterface'], 24, f.st, { w: 592, h: 60 });
      const which = z.p.store;
      [['map', 'memFake'], ['err', 'failFake'], ['pg', 'PGStore']].forEach(([k, t], i) => {
        const on = which === k;
        box(z, 14 + i * 202, 130, 188, 50, t, { b: on, mono: true, fill: on ? tint(z, k === 'err' ? c.red : c.cv, 0.25) : c.surf, dash: on ? undefined : [5, 3] });
      });
      if (f.code) panel(z, 14, 206, 592, 80, 'what the test sees', [{ t: 'status ' + f.code, b: true, c: f.code === 201 ? c.green : c.red }]);
    }
  });
})();
