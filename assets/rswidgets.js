/* ===== Rust animations.
   Every animation is a step by step trace built on MLZ.trace (assets/mlwidgets.js). It starts empty. Each press of
   Step adds one piece of the picture and explains it in plain words under the picture, and assets/voiceteach.js
   reads that line aloud when the voice is on. Reset puts every setting back. Faces and banners come from CYP
   (assets/cywidgets4.js). Everything the animations compute (overflow, borrow rules, capacities, dates) follows
   what rustc 1.100 and the standard library really do, and the chapters show a real program for each one. ===== */
const RSZ = (() => {
  const { D } = MLZ;
  /* a code panel: lines of code with the current line marked. hl is a 0 based line index, bad marks an error line */
  function codePanel(z, x, y, w, lines, hl = -1, o = {}) {
    const c = z.col, lh = o.lh || 19, h = lines.length * lh + 14;
    MLZ.rr(z.g, x, y, w, h, 8, { fill: c.surf, stroke: c.line, w: 1.2 });
    lines.forEach((t, i) => {
      const yy = y + 7 + i * lh;
      if (i === hl) MLZ.rr(z.g, x + 3, yy, w - 6, lh, 4, { fill: CYP.tint(z, o.bad === i ? 'red' : 'blue', 0.25) });
      else if (o.bad === i) MLZ.rr(z.g, x + 3, yy, w - 6, lh, 4, { fill: CYP.tint(z, 'red', 0.2) });
      D.text(z.g, String(i + 1), x + 16, yy + 14, { a: 'right', s: 10.5, c: c.ink2, mono: true });
      D.text(z.g, t, x + 24, yy + 14, { s: MLZ.fit(z.g, t, w - 30, o.s || 12.5, { mono: true }), mono: true, c: c.ink });
    });
    return y + h;
  }
  /* a stack slot: name, value and a state colour. Returns its right edge middle point for arrows */
  function slot(z, x, y, w, name, val, st = '') {
    const c = z.col;
    const fill = st === 'moved' ? CYP.tint(z, 'orange', 0.2) : st === 'gone' ? c.bg : st === 'new' ? CYP.tint(z, 'green', 0.25) : st === 'bad' ? CYP.tint(z, 'red', 0.3) : st === 'borrow' ? CYP.tint(z, 'purple', 0.2) : st === 'mut' ? CYP.tint(z, 'yellow', 0.3) : c.surf;
    MLZ.rr(z.g, x, y, w, 30, 7, { fill, stroke: st === 'gone' ? c.line : c.ink2, w: 1.2, dash: st === 'gone' || st === 'moved' ? [4, 3] : undefined });
    D.text(z.g, name, x + 8, y + 19, { s: 12.5, b: true, mono: true, c: st === 'gone' ? c.ink2 : c.ink });
    D.text(z.g, val, x + w - 8, y + 19, { a: 'right', s: MLZ.fit(z.g, val, w * 0.6, 12, { mono: true }), mono: true, c: st === 'moved' || st === 'gone' ? c.ink2 : c.ink });
    return [x + w, y + 15];
  }
  /* a heap block */
  function heap(z, x, y, w, text, st = '') {
    const c = z.col;
    const fill = st === 'freed' ? c.bg : st === 'new' ? CYP.tint(z, 'green', 0.25) : CYP.tint(z, 'blue', 0.14);
    MLZ.rr(z.g, x, y, w, 30, 7, { fill, stroke: st === 'freed' ? c.line : c.cv, w: 1.4, dash: st === 'freed' ? [4, 3] : undefined });
    D.text(z.g, st === 'freed' ? text + '  (freed)' : text, x + w / 2, y + 19, { a: 'center', s: MLZ.fit(z.g, text, w - 10, 12, { mono: true }), mono: true, c: st === 'freed' ? c.ink2 : c.ink });
    return [x, y + 15];
  }
  /* column titles for a stack and heap picture */
  function heads(z, xs, y, names) { names.forEach((n, i) => D.text(z.g, n, xs[i], y, { s: 12, b: true, c: z.col.ink2 })); }
  /* a curved arrow between two points */
  function link(z, a, b, col, dash) {
    const g = z.g;
    g.save(); g.strokeStyle = col || z.col.cv; g.lineWidth = 1.8; if (dash) g.setLineDash(dash);
    g.beginPath(); g.moveTo(a[0], a[1]); g.bezierCurveTo(a[0] + 40, a[1], b[0] - 40, b[1], b[0], b[1]); g.stroke(); g.restore();
    D.arrow(z.g, b[0] - 8, b[1], b[0], b[1], col || z.col.cv, 1.8);
  }
  const say = s => String(s).replace(/</g, '&lt;');
  return { codePanel, slot, heap, heads, link, say };
})();

/* =====================================================================================================
   Foundations 1.1  Which bug can Rust stop? A classic memory bug in C and what rustc says instead
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { codePanel, panel } = { ...RSZ, panel: (z, x, y, w, h, t, s, col) => { MLZ.rr(z.g, x, y, w, h, 10, { fill: CYP.tint(z, col, 0.16), stroke: z.col.line, w: 1.2 }); D.text(z.g, t, x + 10, y + 20, { s: 12.5, b: true, c: z.col.ink }); MLZ.wrap(z.g, s, x + 10, y + 38, w - 20, { s: 12, c: z.col.ink2 }); } };
  const { banner, face } = CYP;
  const BUGS = {
    uaf: { t: 'Use after free', c: ['char *name = malloc(8);', 'free(name);', 'printf("%s", name); // reads freed memory'],
      r: ['let name = String::from("Asha");', 'drop(name);', 'println!("{name}"); // error[E0382]'], at: 2,
      cbad: 'C compiles it. At run time it may print junk, crash, or let an attacker take over.', rs: 'rustc stops: error[E0382] borrow of moved value. The program never runs.' },
    dbl: { t: 'Double free', c: ['char *p = malloc(8);', 'free(p);', 'free(p); // freed twice'],
      r: ['let p = Box::new(8);', 'drop(p);', 'drop(p); // error[E0382]'], at: 2,
      cbad: 'C compiles it. Freeing twice can corrupt the memory manager.', rs: 'rustc stops: use of moved value. Each value has exactly one owner, so it is freed once.' },
    oob: { t: 'Buffer overflow', c: ['int a[3] = {1, 2, 3};', 'int i = 5;', 'printf("%d", a[i]); // past the end'],
      r: ['let a = [1, 2, 3];', 'let i = 5;', 'println!("{}", a[i]); // checked'], at: 2,
      cbad: 'C reads whatever sits after the array. This is how many famous attacks start.', rs: 'Rust checks the index. A known index is a compile error, an unknown one stops the program safely with a panic: index out of bounds.' },
    nul: { t: 'Null pointer', c: ['struct User *u = find(42);', '// forgot to check for NULL', 'printf("%s", u->name);'],
      r: ['let u: Option<User> = find(42);', 'match u { Some(u) => ..., None => ... }', '// u.name alone does not compile'], at: 2,
      cbad: 'C crashes with a segmentation fault when find returns NULL.', rs: 'Rust has no null. A maybe missing value is Option, and the compiler makes you handle None.' },
    race: { t: 'Data race', c: ['int count = 0;', '// two threads run count++', 'count++; // lost updates'],
      r: ['let mut count = 0;', 'thread::spawn(|| count += 1);', '// error[E0373] or E0499'], at: 2,
      cbad: 'C compiles it. Two threads change count at once and some updates vanish, only sometimes.', rs: 'rustc refuses to share a plain mutable value between threads. Use Arc and Mutex or an atomic, and it is correct every time.' }
  };
  trace('rsbugs', {
    title: 'Which bug can Rust stop?',
    sub: 'Pick a famous memory bug. The trace runs the C version first, then shows what the Rust compiler or runtime does with the same idea.',
    W: 660, H: 360,
    params: [{ k: 'bug', label: 'Bug', type: 'select', v: 'uaf', opts: Object.entries(BUGS).map(([k, v]) => [k, v.t]) }],
    tips: [
      { t: 'Play the use after free bug.', play: true },
      { t: 'A data race happens only sometimes in C. Rust rejects it at compile time.', set: { bug: 'race' }, play: true },
      { t: 'Null pointers: Rust uses Option instead.', set: { bug: 'nul' }, play: true }
    ],
    frames(p) {
      const B = BUGS[p.bug], fr = [];
      B.c.forEach((_, i) => fr.push({ side: 'c', l: i, say: i < B.at ? `C line ${i + 1}: ${RSZ.say(B.c[i])}. Looks fine so far.` : `C line ${i + 1}: here is the bug. ${B.cbad}` }));
      B.r.forEach((_, i) => fr.push({ side: 'r', l: i, say: i < B.at ? `Rust line ${i + 1}: ${RSZ.say(B.r[i])}` : `Rust line ${i + 1}: ${B.rs}` }));
      fr.push({ side: 'r', l: B.at, end: true, say: `Same idea, two results. C trusts you and the bug ships. Rust checks ownership, borrowing and bounds, so this ${B.t.toLowerCase()} cannot reach users.` });
      return fr;
    },
    paint(z, f) {
      const B = BUGS[z.p.bug], c = z.col, w = (z.W - 48) / 2;
      D.text(z.g, 'C', 16, 22, { s: 14, b: true, c: c.ink2 });
      D.text(z.g, 'Rust', 32 + w, 22, { s: 14, b: true, c: '#ce422b' });
      codePanel(z, 16, 32, w, B.c, f.side === 'c' ? f.l : -1, { bad: f.side === 'r' || f.l >= B.at ? B.at : -1 });
      if (f.side === 'r') codePanel(z, 32 + w, 32, w, B.r, f.l, { bad: f.l >= B.at ? B.at : -1 });
      if (f.side === 'c' && f.l >= B.at) panel(z, 16, 112, w, 90, 'What happens in C', B.cbad, 'red');
      if (f.side === 'r') panel(z, 16, 112, w, 90, 'What happens in C', B.cbad, 'red');
      if (f.side === 'r' && f.l >= B.at) panel(z, 32 + w, 112, w, 90, 'What Rust does', B.rs, 'green');
      if (f.end) { banner(z, z.H - 44, 'Caught before it can hurt anyone', true); face(z, z.W - 40, z.H - 70, 13, 'happy'); }
    }
  });
})();

/* =====================================================================================================
   Foundations 1.2  What cargo does: from cargo new to a running program
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, face } = CYP;
  const CMD = {
    run: ['cargo run', ['Read Cargo.toml', 'Fetch crates', 'Compile (rustc)', 'Link', 'Run'], 'target/debug/'],
    build: ['cargo build', ['Read Cargo.toml', 'Fetch crates', 'Compile (rustc)', 'Link'], 'target/debug/'],
    release: ['cargo build --release', ['Read Cargo.toml', 'Fetch crates', 'Compile, optimised', 'Link'], 'target/release/'],
    check: ['cargo check', ['Read Cargo.toml', 'Fetch crates', 'Check only'], '(no program made)'],
    test: ['cargo test', ['Read Cargo.toml', 'Fetch crates', 'Compile tests', 'Link', 'Run tests'], 'target/debug/deps/']
  };
  const WHY = {
    'Read Cargo.toml': 'Cargo reads the package name, the edition (2024) and the list of dependencies from Cargo.toml.',
    'Fetch crates': 'Any crate not yet on your computer is downloaded from crates.io, and exact versions are written to Cargo.lock.',
    'Compile (rustc)': 'Cargo calls the compiler rustc. It parses the code, checks types, ownership and borrowing, then LLVM turns it into machine code.',
    'Compile, optimised': 'The same compile with optimisation level 3. It takes longer and the program runs much faster.',
    'Check only': 'rustc checks types and borrowing but stops before making machine code. This is the fastest way to see errors.',
    'Compile tests': 'rustc compiles the code with every #[test] function plus a small test runner.',
    'Link': 'The linker joins your code and the standard library into one program file.',
    'Run': 'Cargo starts the program and you see what it prints.',
    'Run tests': 'Each test runs, by default in parallel threads, and Cargo prints ok or FAILED for each.'
  };
  trace('rsbuild', {
    title: 'What happens when you type a cargo command',
    sub: 'Type a project name and pick a command. Each step lights one stage of the Cargo pipeline and says what it does.',
    W: 660, H: 330,
    params: [
      { k: 'name', label: 'Project name', type: 'text', v: 'hello_rust' },
      { k: 'cmd', label: 'Command', type: 'select', v: 'run', opts: Object.entries(CMD).map(([k, v]) => [k, v[0]]) },
      { k: 'fresh', label: 'Crates already downloaded and compiled once', type: 'check', v: false }
    ],
    tips: [
      { t: 'Play cargo run for a new project.', play: true },
      { t: 'cargo check skips making a program, so it is the quickest error check.', set: { cmd: 'check' }, play: true },
      { t: 'Second build: crates are cached, so that stage is skipped.', set: { fresh: true }, play: true }
    ],
    frames(p) {
      const name = String(p.name).trim();
      if (!/^[a-zA-Z][a-zA-Z0-9_-]*$/.test(name)) throw new Error('A package name starts with a letter and uses letters, digits, - or _.');
      const C = CMD[p.cmd], fr = [{ k: -1, say: `You are inside the folder ${name}, made by cargo new ${name}. You type ${C[0]}.` }];
      C[1].forEach((s, i) => fr.push({ k: i, skip: p.fresh && s === 'Fetch crates', say: p.fresh && s === 'Fetch crates' ? 'Fetch crates: nothing to do. Every crate is already downloaded and compiled, so Cargo reuses it.' : `${s}: ${WHY[s]}` }));
      const exe = name.replace(/-/g, '_') === name ? name : name;
      fr.push({ k: C[1].length, end: true, say: p.cmd === 'check' ? 'Done. No errors means the code is type and borrow correct, but no program file was written.' : `Done. The program file is in ${C[2]}${p.cmd === 'test' ? '' : exe}${p.cmd === 'test' ? '' : ' (with .exe on Windows)'}.` });
      return fr;
    },
    paint(z, f) {
      const C = CMD[z.p.cmd], c = z.col, n = C[1].length, w = (z.W - 32 - (n - 1) * 12) / n;
      MLZ.box(z, 16, 14, z.W - 32, 34, '$ ' + C[0], { mono: true, fill: c.bg, b: true });
      C[1].forEach((s, i) => {
        const x = 16 + i * (w + 12), done = i < f.k || f.end, cur = i === f.k;
        const skip = z.p.fresh && s === 'Fetch crates' && (done || cur);
        MLZ.rr(z.g, x, 78, w, 64, 10, { fill: skip ? c.bg : cur ? CYP.tint(z, 'blue', 0.25) : done ? CYP.tint(z, 'green', 0.25) : c.surf, stroke: cur ? c.cv : c.line, w: cur ? 2.2 : 1.2, dash: skip ? [5, 4] : undefined });
        s.split(' ').reduce((a, wd) => { const l = a[a.length - 1]; if ((l + ' ' + wd).length > 12 && l) a.push(wd); else a[a.length - 1] = (l + ' ' + wd).trim(); return a; }, ['']).forEach((ln, j, all) =>
          D.text(z.g, ln, x + w / 2, 112 + (j - (all.length - 1) / 2) * 16, { a: 'center', s: 12.5, b: true, c: c.ink }));
        if (i < n - 1) D.arrow(z.g, x + w + 1, 110, x + w + 11, 110, c.line, 1.4);
      });
      if (f.k >= 0 && !f.end) MLZ.wrap(z.g, WHY[C[1][f.k]] || '', 20, 176, z.W - 40, { s: 13, c: c.ink });
      if (f.end) { banner(z, z.H - 44, z.p.cmd === 'check' ? 'Checked, no program written' : 'Built ' + C[2], true); face(z, z.W - 40, z.H - 70, 13, 'happy'); }
    }
  });
})();

/* =====================================================================================================
   Foundations 2.1  let, mut and shadowing: which box holds which value
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { codePanel, slot } = RSZ;
  const { banner, face } = CYP;
  /* lines like: let x = 5 | let mut x = 5 | x = 6 | let x = x * 2 | { | } | print x */
  function run(src) {
    const lines = String(src).split('\n').map(l => l.trim().replace(/;$/, '')).filter(Boolean);
    if (!lines.length) throw new Error('Write at least one line, for example let x = 5');
    if (lines.length > 9) throw new Error('Keep it to 9 lines or fewer.');
    const fr = [], vars = [];
    let depth = 0;
    const val = (e, i) => {
      const t = e.replace(/\b[a-z_]\w*\b/g, n => { const v = [...vars].reverse().find(b => b.n === n && !b.gone); if (!v) throw new Error(`Line ${i + 1}: ${n} is not defined here.`); return '(' + v.v + ')'; });
      if (!/^[\d\s+\-*/()%]+$/.test(t)) throw new Error(`Line ${i + 1}: use whole numbers, names and + - * / only.`);
      const r = Function('return ' + t)();
      if (!Number.isFinite(r)) throw new Error(`Line ${i + 1}: the value is not a number.`);
      return Math.trunc(r);
    };
    for (let i = 0; i < lines.length; i++) {
      const L = lines[i];
      let m;
      if (L === '{') { depth++; fr.push({ l: i, vars: vars.map(v => ({ ...v })), say: 'A new block starts. Names made inside it disappear at the closing brace.' }); continue; }
      if (L === '}') {
        if (!depth) throw new Error(`Line ${i + 1}: there is no open block to close.`);
        vars.forEach(v => { if (v.d === depth && !v.gone) v.gone = true; });
        vars.forEach(v => { if (!v.gone && v.hidden && !vars.some(w => w !== v && !w.gone && w.n === v.n && vars.indexOf(w) > vars.indexOf(v))) v.hidden = false; });
        depth--;
        fr.push({ l: i, vars: vars.map(v => ({ ...v })), say: 'The block ends. Every name made inside it goes out of scope, and an outer name with the same spelling is visible again.' });
        continue;
      }
      if ((m = L.match(/^let\s+(mut\s+)?([a-z_]\w*)\s*=\s*(.+)$/))) {
        const v = val(m[3], i), old = [...vars].reverse().find(b => b.n === m[2] && !b.gone);
        if (old) old.hidden = true;
        vars.push({ n: m[2], v, mut: !!m[1], d: depth, fresh: true });
        fr.push({ l: i, vars: vars.map(x => ({ ...x })), say: old ? `Shadowing: a brand new ${m[1] ? 'mutable ' : ''}variable also called ${m[2]} gets ${v}. The old ${m[2]} (${old.v}) still exists but is hidden${old.d < depth ? ' until this block ends' : ''}.` : `let makes a new ${m[1] ? 'mutable' : 'immutable'} variable ${m[2]} = ${v}.` });
        vars.forEach(x => { x.fresh = false; });
        continue;
      }
      if ((m = L.match(/^([a-z_]\w*)\s*([+\-*/]?=)\s*(.+)$/))) {
        const b = [...vars].reverse().find(x => x.n === m[1] && !x.gone);
        if (!b) throw new Error(`Line ${i + 1}: ${m[1]} is not defined here.`);
        if (!b.mut) { fr.push({ l: i, bad: true, vars: vars.map(x => ({ ...x })), say: `error[E0384]: cannot assign twice to immutable variable ${m[1]}. Make it let mut ${m[1]}, or shadow it with a new let.` }); return fr; }
        const r = val(m[3], i), nv = m[2] === '=' ? r : val(`${b.v} ${m[2][0]} ${r}`, i);
        b.v = nv; b.chg = true;
        fr.push({ l: i, vars: vars.map(x => ({ ...x })), say: `${m[1]} is mut, so its value changes in the same box to ${nv}. No new variable is made.` });
        b.chg = false;
        continue;
      }
      if ((m = L.match(/^print\s+([a-z_]\w*)$/))) { const b = [...vars].reverse().find(x => x.n === m[1] && !x.gone); if (!b) throw new Error(`Line ${i + 1}: ${m[1]} is not defined here.`); fr.push({ l: i, out: `${m[1]} = ${b.v}`, vars: vars.map(x => ({ ...x })), say: `println! shows the newest visible ${m[1]}, which is ${b.v}.` }); continue; }
      throw new Error(`Line ${i + 1}: write let x = 5, let mut x = 5, x = 6, x += 1, print x, { or }.`);
    }
    fr.push({ l: -1, end: true, vars: vars.map(x => ({ ...x })), say: 'Done. let makes a new box, mut lets a box change, and shadowing reuses a name for a new box.' });
    return fr;
  }
  trace('rsshadow', {
    title: 'let, mut and shadowing',
    sub: 'Write a few lines. Each step runs one line and shows the boxes (variables) on the stack. Try an assignment to a name without mut to see the real error.',
    W: 660, H: 360,
    params: [{ k: 'src', label: 'Your lines (let, let mut, x = ..., x += ..., print x, { and })', type: 'area', v: 'let x = 5\nlet x = x + 1\n{\nlet x = x * 2\nprint x\n}\nprint x' }],
    tips: [
      { t: 'The example from the Rust book: shadowing inside a block.', play: true },
      { t: 'Change a variable without mut and watch the compiler stop it.', set: { src: 'let count = 1\ncount = 2' }, play: true },
      { t: 'With mut the same box changes.', set: { src: 'let mut count = 1\ncount += 4\nprint count' }, play: true }
    ],
    frames: p => run(p.src),
    paint(z, f) {
      const c = z.col, lines = String(z.p.src).split('\n').map(l => l.trim()).filter(Boolean);
      codePanel(z, 16, 14, 300, lines, f.l, { bad: f.bad ? f.l : -1 });
      D.text(z.g, 'Stack (newest at the bottom)', 340, 28, { s: 12, b: true, c: c.ink2 });
      f.vars.slice(-8).forEach((v, i) => slot(z, 340, 38 + i * 36, 300, (v.mut ? 'mut ' : '') + v.n, v.gone ? 'out of scope' : v.hidden ? v.v + '  (shadowed)' : String(v.v), v.gone ? 'gone' : v.hidden ? 'moved' : v.fresh || v.chg ? 'new' : ''));
      if (f.out) MLZ.box(z, 16, z.H - 86, 300, 30, 'prints: ' + f.out, { mono: true, fill: c.bg });
      if (f.bad) { banner(z, z.H - 44, 'error[E0384]: cannot assign twice to immutable variable', false); face(z, z.W - 40, z.H - 70, 13, 'sad'); }
      if (f.end) { banner(z, z.H - 44, 'Every value checked by the compiler', true); face(z, z.W - 40, z.H - 70, 13, 'happy'); }
    }
  });
})();

/* =====================================================================================================
   Foundations 2.2  Integer overflow: what each kind of arithmetic does
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, face } = CYP;
  const T = { u8: [8, false], i8: [8, true], u16: [16, false], i16: [16, true], u32: [32, false], i32: [32, true] };
  const range = t => { const [b, s] = T[t]; return s ? [-(2 ** (b - 1)), 2 ** (b - 1) - 1] : [0, 2 ** b - 1]; };
  const wrap = (v, t) => { const [b, s] = T[t], m = 2 ** b; let r = ((v % m) + m) % m; if (s && r >= m / 2) r -= m; return r; };
  const bits = (v, t) => { const [b] = T[t], m = 2 ** b; return (((v % m) + m) % m).toString(2).padStart(b, '0'); };
  trace('rsint', {
    title: 'What happens when a number does not fit?',
    sub: 'Pick an integer type, two numbers and an operation. The trace shows the bits and what Rust does in a debug build, a release build, and with the checked, wrapping and saturating methods.',
    W: 660, H: 380,
    params: [
      { k: 't', label: 'Type', type: 'select', v: 'u8', opts: Object.keys(T).map(k => [k, k]) },
      { k: 'a', label: 'a', type: 'text', v: '250', num: true },
      { k: 'op', label: 'Operation', type: 'select', v: '+', opts: [['+', 'a + b'], ['-', 'a - b'], ['*', 'a * b']] },
      { k: 'b', label: 'b', type: 'text', v: '10', num: true }
    ],
    tips: [
      { t: 'u8 holds 0 to 255. 250 + 10 does not fit.', play: true },
      { t: 'i8 holds -128 to 127. 100 + 50 wraps to a negative number.', set: { t: 'i8', a: 100, b: 50, op: '+' }, play: true },
      { t: 'A sum that fits: every method agrees.', set: { t: 'u8', a: 100, b: 50, op: '+' }, play: true },
      { t: 'Unsigned minus below zero.', set: { t: 'u32', a: 3, b: 5, op: '-' }, play: true }
    ],
    frames(p) {
      const [lo, hi] = range(p.t), a = Math.trunc(+p.a), b = Math.trunc(+p.b);
      if (!Number.isFinite(a) || !Number.isFinite(b)) throw new Error('a and b must be whole numbers.');
      if (a < lo || a > hi || b < lo || b > hi) throw new Error(`a and b must each fit in ${p.t}: ${lo} to ${hi}.`);
      const exact = p.op === '+' ? a + b : p.op === '-' ? a - b : a * b, fits = exact >= lo && exact <= hi;
      const w = wrap(exact, p.t), s = Math.min(hi, Math.max(lo, exact));
      return [
        { k: 0, say: `${p.t} has ${T[p.t][0]} bits and holds ${lo} to ${hi}.` },
        { k: 1, say: `The true answer of ${a} ${p.op} ${b} is ${exact}. ${fits ? 'It fits.' : 'It does NOT fit in ' + p.t + '.'}` },
        { k: 2, say: fits ? `Debug build: the answer ${exact}.` : 'Debug build (cargo run): the program panics with "attempt to ' + ({ '+': 'add', '-': 'subtract', '*': 'multiply' })[p.op] + ' with overflow". Overflow is treated as a bug.' },
        { k: 3, say: fits ? `Release build: ${exact} as well.` : `Release build (--release): no check, the bits wrap around to ${w}. Silent, so do not rely on it.` },
        { k: 4, say: `checked_${({ '+': 'add', '-': 'sub', '*': 'mul' })[p.op]} gives ${fits ? 'Some(' + exact + ')' : 'None'}, wrapping gives ${w}, saturating gives ${s}.` },
        { k: 5, end: true, fits, say: fits ? 'No overflow, so every way gives the same number.' : 'Pick on purpose: checked when overflow is an error, wrapping for hashes and counters that may roll over, saturating for things like volume or health bars.' }
      ];
    },
    paint(z, f) {
      const c = z.col, p = z.p, [lo, hi] = range(p.t), a = Math.trunc(+p.a), b = Math.trunc(+p.b);
      const exact = p.op === '+' ? a + b : p.op === '-' ? a - b : a * b, fits = exact >= lo && exact <= hi;
      D.text(z.g, `${p.t}: ${lo} ... ${hi}`, 16, 26, { s: 14, b: true, mono: true, c: c.ink });
      const bitRow = (y, label, v) => {
        D.text(z.g, label, 16, y + 16, { s: 12, b: true, c: c.ink2 });
        const s = bits(v, p.t), n = s.length, cw = Math.min(26, (z.W - 200) / n);
        [...s].forEach((ch, i) => MLZ.box(z, 150 + i * cw, y, cw - 2, 22, ch, { mono: true, s: 11, r: 3, fill: ch === '1' ? CYP.tint(z, 'blue', 0.3) : c.surf }));
        D.text(z.g, String(v), 150 + n * cw + 8, y + 16, { s: 12, mono: true, c: c.ink });
      };
      if (f.k >= 1) { bitRow(46, 'a', a); bitRow(74, 'b', b); }
      if (f.k >= 1) D.text(z.g, `true answer ${exact}`, 16, 124, { s: 13, b: true, c: fits ? c.green : c.red });
      const rows = [['debug build', fits ? String(exact) : 'panic: overflow'], ['release build', String(wrap(exact, p.t))],
        ['checked_*', fits ? `Some(${exact})` : 'None'], ['wrapping_*', String(wrap(exact, p.t))], ['saturating_*', String(Math.min(hi, Math.max(lo, exact)))]];
      rows.forEach((r, i) => {
        const show = (i === 0 && f.k >= 2) || (i === 1 && f.k >= 3) || (i >= 2 && f.k >= 4);
        if (!show) return;
        MLZ.box(z, 16, 140 + i * 34, 180, 28, r[0], { b: true, s: 12 });
        MLZ.box(z, 204, 140 + i * 34, 200, 28, r[1], { mono: true, s: 12, fill: !fits && i === 0 ? CYP.tint(z, 'red', 0.25) : c.surf });
      });
      if (f.end) { banner(z, z.H - 40, f.fits ? 'It fits: all the same' : 'Choose checked, wrapping or saturating on purpose', f.fits); face(z, z.W - 40, z.H - 66, 13, f.fits ? 'happy' : 'think'); }
    }
  });
})();

/* =====================================================================================================
   Foundations 3.1  Statements and expressions: what value does a block give back?
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { codePanel } = RSZ;
  const { banner, face } = CYP;
  trace('rsexpr', {
    title: 'A block gives back its last expression',
    sub: 'A function adds a bonus to a score. Change the numbers, or put a semicolon after the last line, and step through to see what the function returns.',
    W: 660, H: 340,
    params: [
      { k: 'score', label: 'score', type: 'range', v: 40, min: 0, max: 100 },
      { k: 'bonus', label: 'bonus', type: 'range', v: 5, min: 0, max: 20 },
      { k: 'semi', label: 'Put a semicolon after the last line', type: 'check', v: false }
    ],
    tips: [
      { t: 'Play it: the last line has no semicolon, so its value is returned.', play: true },
      { t: 'Add the semicolon and see the real compiler error E0308.', set: { semi: true }, play: true }
    ],
    frames(p) {
      const s = +p.score, b = +p.bonus, d = s * 2, t = d + b;
      const fr = [
        { l: 0, say: `total(${s}, ${b}) is called. The parameters score = ${s} and bonus = ${b} are ready.` },
        { l: 1, v: [['doubled', d]], say: `let doubled = score * 2; is a statement. It stores ${d} and gives back no value.` }
      ];
      if (p.semi) {
        fr.push({ l: 2, bad: true, v: [['doubled', d]], say: 'doubled + bonus; now ends with a semicolon, which turns it into a statement. The value is thrown away and the block gives back (), the unit value.' });
        fr.push({ l: 2, bad: true, end: true, v: [['doubled', d]], say: 'error[E0308]: mismatched types. The function promised to return u32 but the block gives (). The compiler even says: remove this semicolon to return this value.' });
      } else {
        fr.push({ l: 2, v: [['doubled', d]], ret: t, say: `doubled + bonus has no semicolon, so it is an expression and its value ${t} is what the block gives back.` });
        fr.push({ l: 3, end: true, ret: t, v: [['doubled', d]], say: `The function returns ${t}. No return keyword needed: the last expression of a block is its value.` });
      }
      return fr;
    },
    paint(z, f) {
      const c = z.col, src = ['fn total(score: u32, bonus: u32) -> u32 {', '    let doubled = score * 2;', '    doubled + bonus' + (z.p.semi ? ';' : ''), '}'];
      codePanel(z, 16, 14, 400, src, f.l, { bad: f.bad ? 2 : -1 });
      D.text(z.g, 'Values', 440, 30, { s: 12, b: true, c: c.ink2 });
      [['score', z.p.score], ['bonus', z.p.bonus], ...(f.v || [])].forEach((v, i) => RSZ.slot(z, 440, 40 + i * 36, 200, v[0], String(v[1]), i >= 2 ? 'new' : ''));
      if (f.ret !== undefined) MLZ.box(z, 16, 120, 400, 34, `the block gives back ${f.ret}`, { b: true, fill: CYP.tint(z, 'green', 0.25) });
      if (f.bad && f.end) MLZ.box(z, 16, 120, 400, 34, 'the block gives back ()  but u32 was promised', { b: true, fill: CYP.tint(z, 'red', 0.25) });
      if (f.end) { banner(z, z.H - 44, f.bad ? 'error[E0308]: remove the semicolon to return the value' : 'Returned ' + f.ret, !f.bad); face(z, z.W - 40, z.H - 70, 13, f.bad ? 'sad' : 'happy'); }
    }
  });
})();

/* =====================================================================================================
   Foundations 3.2  Loops: for over a range, with continue and a break that carries a value
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { codePanel } = RSZ;
  const { banner, face } = CYP;
  trace('rsloop', {
    title: 'Step through a loop',
    sub: 'The loop counts from start to end. Numbers that divide by skip are skipped with continue, and the loop stops with break at the first number bigger than stop. Watch the running total.',
    W: 660, H: 360,
    params: [
      { k: 'a', label: 'start', type: 'range', v: 1, min: 0, max: 10 },
      { k: 'b', label: 'end (inclusive, ..=)', type: 'range', v: 8, min: 1, max: 15 },
      { k: 'skip', label: 'skip multiples of', type: 'range', v: 3, min: 2, max: 9 },
      { k: 'stop', label: 'break when n is bigger than', type: 'range', v: 6, min: 1, max: 15 }
    ],
    tips: [
      { t: 'Play: 3 and 6 are skipped, and the loop breaks at 7.', play: true },
      { t: 'Make stop large so the loop reaches the end of the range.', set: { stop: 15 }, play: true },
      { t: 'An empty range: start bigger than end runs zero times.', set: { a: 9, b: 4 }, play: true }
    ],
    frames(p) {
      const a = +p.a, b = +p.b, sk = +p.skip, st = +p.stop, fr = [{ l: 0, n: null, t: 0, say: 'let mut total = 0; makes the running total.' }];
      let t = 0, ended = false;
      if (a > b) fr.push({ l: 1, t, say: `${a}..=${b} is empty because start is bigger than end, so the body never runs.` });
      for (let n = a; n <= b; n++) {
        fr.push({ l: 1, n, t, say: `for gives the next number: n = ${n}.` });
        if (n > st) { fr.push({ l: 2, n, t, brk: true, say: `${n} > ${st}, so break leaves the loop right now.` }); ended = true; break; }
        if (n % sk === 0) { fr.push({ l: 3, n, t, skip: true, say: `${n} % ${sk} == 0, so continue jumps to the next number. Nothing is added.` }); continue; }
        t += n;
        fr.push({ l: 4, n, t, say: `total += ${n}, so total is now ${t}.` });
      }
      if (!ended && a <= b) fr.push({ l: 5, t, say: 'The range is used up, so the loop ends by itself.' });
      fr.push({ l: 6, t, end: true, say: `println! prints total = ${t}.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, p = z.p;
      const src = ['let mut total = 0;', `for n in ${p.a}..=${p.b} {`, `    if n > ${p.stop} { break; }`, `    if n % ${p.skip} == 0 { continue; }`, '    total += n;', '}', 'println!("total = {total}");'];
      codePanel(z, 16, 14, 330, src, f.l);
      const a = +p.a, b = +p.b, w = Math.min(36, (z.W - 380) / Math.max(1, b - a + 1));
      for (let n = a; n <= b; n++) {
        const x = 370 + (n - a) * w, cur = f.n === n;
        const skipped = n % +p.skip === 0, past = f.n !== null && f.n !== undefined && n < f.n;
        MLZ.box(z, x, 30, w - 3, 30, String(n), { mono: true, s: 12, b: cur, fill: cur ? CYP.tint(z, f.brk ? 'red' : f.skip ? 'orange' : 'blue', 0.35) : past ? (skipped ? c.bg : CYP.tint(z, 'green', 0.2)) : c.surf });
      }
      D.text(z.g, 'range', 370, 22, { s: 12, b: true, c: c.ink2 });
      MLZ.box(z, 370, 90, 200, 40, 'total = ' + f.t, { b: true, mono: true, s: 15, fill: CYP.tint(z, 'green', 0.18) });
      if (f.end) { banner(z, z.H - 44, 'total = ' + f.t, true); face(z, z.W - 40, z.H - 70, 13, 'happy'); }
    }
  });
})();
