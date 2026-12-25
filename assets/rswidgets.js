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

/* =====================================================================================================
   Ownership and data 1.1  Ownership on the stack and the heap: move, clone, copy, functions and drop
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { codePanel, slot, heap, link } = RSZ;
  const { banner, face } = CYP;
  /* each frame: l = code line, st = stack slots [name, value, state, heap index or -1], hp = heap blocks [text, state] */
  const SC = {
    move: { t: 'Move a String', code: ['let s1 = String::from("hello");', 'let s2 = s1;', 'println!("{s2}");', '// s1 cannot be used here'],
      fr: [
        { l: 0, st: [['s1', 'ptr len 5 cap 5', 'new', 0]], hp: [['"hello"', 'new']], say: 's1 is made. The stack holds a pointer, the length 5 and the capacity 5. The letters live on the heap.' },
        { l: 1, st: [['s1', 'moved', 'moved', -1], ['s2', 'ptr len 5 cap 5', 'new', 0]], hp: [['"hello"', '']], say: 'let s2 = s1 copies only the pointer, length and capacity. The heap text is not copied. To avoid two owners freeing it twice, s1 is now moved and unusable.' },
        { l: 2, st: [['s1', 'moved', 'moved', -1], ['s2', 'ptr len 5 cap 5', '', 0]], hp: [['"hello"', '']], say: 'Using s2 is fine. It is the one owner of the text.' },
        { l: 3, st: [['s1', 'moved', 'moved', -1], ['s2', 'ptr len 5 cap 5', '', 0]], hp: [['"hello"', '']], bad: 3, say: 'Using s1 here would be error[E0382]: borrow of moved value: s1.' },
        { l: -1, end: true, st: [['s1', 'gone', 'gone', -1], ['s2', 'gone', 'gone', -1]], hp: [['"hello"', 'freed']], say: 'At the end of main, s2 goes out of scope and drop frees the heap text exactly once. s1 does nothing, because it was moved.' }
      ] },
    clone: { t: 'Clone a String', code: ['let s1 = String::from("hello");', 'let s2 = s1.clone();', 'println!("{s1} {s2}");'],
      fr: [
        { l: 0, st: [['s1', 'ptr len 5 cap 5', 'new', 0]], hp: [['"hello"', 'new']], say: 's1 owns "hello" on the heap.' },
        { l: 1, st: [['s1', 'ptr len 5 cap 5', '', 0], ['s2', 'ptr len 5 cap 5', 'new', 1]], hp: [['"hello"', ''], ['"hello" (copy)', 'new']], say: 'clone makes a deep copy: new heap memory with the same letters. Now there are two owners of two separate texts.' },
        { l: 2, st: [['s1', 'ptr len 5 cap 5', '', 0], ['s2', 'ptr len 5 cap 5', '', 1]], hp: [['"hello"', ''], ['"hello" (copy)', '']], say: 'Both can be used. clone costs time and memory, so Rust makes you write it on purpose.' },
        { l: -1, end: true, st: [['s1', 'gone', 'gone', -1], ['s2', 'gone', 'gone', -1]], hp: [['"hello"', 'freed'], ['"hello" (copy)', 'freed']], say: 'At the end both are dropped, s2 first, then s1. Each heap block is freed once.' }
      ] },
    copy: { t: 'Copy a number', code: ['let x = 5;', 'let y = x;', 'println!("{x} {y}");'],
      fr: [
        { l: 0, st: [['x', '5', 'new', -1]], hp: [], say: 'x is an i32. It lives only on the stack and has a known size.' },
        { l: 1, st: [['x', '5', '', -1], ['y', '5', 'new', -1]], hp: [], say: 'i32 implements the Copy trait, so let y = x copies the bits. Nothing is moved.' },
        { l: 2, end: true, st: [['x', '5', '', -1], ['y', '5', '', -1]], hp: [], say: 'Both x and y work. Integers, floats, bool, char and tuples of Copy types are Copy. String and Vec are not, because they own heap memory.' }
      ] },
    func: { t: 'Pass a String to a function', code: ['let s = String::from("hi");', 'takes_ownership(s);', '// s cannot be used here', 'fn takes_ownership(t: String) {', '    println!("{t}");', '} // t is dropped here'],
      fr: [
        { l: 0, st: [['s', 'ptr len 2 cap 2', 'new', 0]], hp: [['"hi"', 'new']], say: 's owns "hi".' },
        { l: 1, st: [['s', 'moved', 'moved', -1], ['t (in the call)', 'ptr len 2 cap 2', 'new', 0]], hp: [['"hi"', '']], say: 'Passing s to a function moves it into the parameter t, just like let t = s.' },
        { l: 4, st: [['s', 'moved', 'moved', -1], ['t (in the call)', 'ptr len 2 cap 2', '', 0]], hp: [['"hi"', '']], say: 'Inside the function, t is the owner and can print.' },
        { l: 5, st: [['s', 'moved', 'moved', -1], ['t (in the call)', 'gone', 'gone', -1]], hp: [['"hi"', 'freed']], say: 'The function ends, t goes out of scope and the text is freed.' },
        { l: 2, end: true, bad: 2, st: [['s', 'moved', 'moved', -1]], hp: [['"hi"', 'freed']], say: 'Back in main, using s would be E0382. To keep using it, pass a reference instead: takes(&s). That is borrowing, the next chapter.' }
      ] },
    scope: { t: 'Drop at the end of a scope', code: ['{', '    let s = String::from("temp");', '    println!("{s}");', '} // drop(s) runs here', 'println!("after");'],
      fr: [
        { l: 0, st: [], hp: [], say: 'A block starts.' },
        { l: 1, st: [['s', 'ptr len 4 cap 4', 'new', 0]], hp: [['"temp"', 'new']], say: 's owns "temp".' },
        { l: 2, st: [['s', 'ptr len 4 cap 4', '', 0]], hp: [['"temp"', '']], say: 's is used.' },
        { l: 3, st: [['s', 'gone', 'gone', -1]], hp: [['"temp"', 'freed']], say: 'The closing brace ends the scope. Rust calls drop and the memory goes back right now. This pattern is called RAII.' },
        { l: 4, end: true, st: [['s', 'gone', 'gone', -1]], hp: [['"temp"', 'freed']], say: 'No garbage collector was needed, and nothing leaked.' }
      ] }
  };
  trace('rsmove', {
    title: 'Ownership: who owns the memory?',
    sub: 'Pick a situation. Each step runs one line and shows the stack (left) and the heap (right). Arrows show which variable owns which heap memory.',
    W: 660, H: 380,
    params: [{ k: 'sc', label: 'Situation', type: 'select', v: 'move', opts: Object.entries(SC).map(([k, v]) => [k, v.t]) }],
    tips: [
      { t: 'Play the classic move.', play: true },
      { t: 'clone makes a second heap block.', set: { sc: 'clone' }, play: true },
      { t: 'Numbers are Copy, nothing moves.', set: { sc: 'copy' }, play: true },
      { t: 'Passing to a function moves too.', set: { sc: 'func' }, play: true }
    ],
    frames: p => SC[p.sc].fr,
    paint(z, f) {
      const S = SC[z.p.sc], c = z.col;
      const y0 = codePanel(z, 16, 12, z.W - 32, S.code, f.l, { bad: f.bad !== undefined ? f.bad : -1 });
      const top = y0 + 26;
      D.text(z.g, 'Stack', 16, top - 6, { s: 12, b: true, c: c.ink2 });
      D.text(z.g, 'Heap', 420, top - 6, { s: 12, b: true, c: c.ink2 });
      const hpos = f.hp.map((h, i) => heap(z, 420, top + i * 40, 220, h[0], h[1]));
      f.st.forEach((s, i) => {
        const a = slot(z, 16, top + i * 40, 300, s[0], s[1], s[2]);
        if (s[3] >= 0 && hpos[s[3]]) link(z, a, hpos[s[3]], c.cv);
      });
      if (f.end) { banner(z, z.H - 40, f.bad !== undefined ? 'Moved values cannot be used' : 'Every heap block freed exactly once', f.bad === undefined); face(z, z.W - 40, z.H - 66, 13, f.bad !== undefined ? 'think' : 'happy'); }
    }
  });
})();

/* =====================================================================================================
   Ownership and data 1.2  The borrow checker: shared and mutable borrows, checked line by line
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { codePanel } = RSZ;
  const { banner, face } = CYP;
  function parse(src) {
    const lines = String(src).split('\n').map(l => l.trim().replace(/;$/, '')).filter(Boolean);
    if (!lines.length) throw new Error('Write a few lines, for example let r1 = &s');
    if (lines.length > 10) throw new Error('Keep it to 10 lines or fewer.');
    return lines.map((L, i) => {
      let m;
      if ((m = L.match(/^let\s+([a-z_]\w*)\s*=\s*&\s*(mut\s+)?s$/))) return { k: 'ref', n: m[1], mut: !!m[2] };
      if ((m = L.match(/^print\s+([a-z_]\w*)$/))) return { k: 'use', n: m[1] };
      if (/^s\.push(_str)?\(.*\)$/.test(L) || /^s\s*=/.test(L)) return { k: 'mutate' };
      throw new Error(`Line ${i + 1}: write let r = &s, let m = &mut s, print r, print s or s.push('!').`);
    });
  }
  trace('rsborrow', {
    title: 'The borrow checker, line by line',
    sub: 'Write lines that borrow a String s. A borrow lives from where it is made to its last use. The checker allows many shared borrows (&s) or one mutable borrow (&mut s), never both at once.',
    W: 660, H: 400,
    params: [{ k: 'src', label: 'Your lines (let r = &s, let m = &mut s, print r, print s, s.push(\'!\'))', type: 'area', v: "let r1 = &s\nlet r2 = &s\nprint r1\nprint r2\nlet m = &mut s\nm.push\nprint m" }],
    tips: [
      { t: 'The Rust book example: r1 and r2 end before m starts, so it compiles.', set: { src: 'let r1 = &s\nlet r2 = &s\nprint r1\nprint r2\nlet m = &mut s\nprint m' }, play: true },
      { t: 'Use r1 after the mutable borrow: error E0502.', set: { src: 'let r1 = &s\nlet m = &mut s\nprint m\nprint r1' }, play: true },
      { t: 'Two mutable borrows alive together: E0499.', set: { src: 'let a = &mut s\nlet b = &mut s\nprint a\nprint b' }, play: true },
      { t: 'Change s while a borrow is still used later.', set: { src: "let first = &s\ns.push('!')\nprint first" }, play: true }
    ],
    frames(p) {
      const src = String(p.src).replace(/^m\.push$/m, 'print m');
      const ops = parse(src), refs = {};
      ops.forEach((o, i) => { if (o.k === 'ref') { if (refs[o.n]) throw new Error(`Line ${i + 1}: ${o.n} is already used. Pick a new name.`); refs[o.n] = { mut: o.mut, from: i, last: i }; } });
      ops.forEach((o, i) => { if (o.k === 'use' && o.n !== 's') { if (!refs[o.n] || refs[o.n].from > i) throw new Error(`Line ${i + 1}: ${o.n} is not a borrow made above.`); refs[o.n].last = i; } });
      const alive = (i, except) => Object.entries(refs).filter(([n, r]) => n !== except && r.from < i && r.last > i);
      const fr = [{ l: -1, refs, i: -1, say: 'let mut s = String::from("hello"); s is the owner. Now your lines run.' }];
      for (let i = 0; i < ops.length; i++) {
        const o = ops[i];
        let err = null;
        if (o.k === 'ref') {
          const live = alive(i, o.n);
          if (o.mut && live.length) err = live.some(([, r]) => r.mut) ? `error[E0499]: cannot borrow s as mutable more than once at a time. ${live.find(([, r]) => r.mut)[0]} is still used on line ${live.find(([, r]) => r.mut)[1].last + 1}.` : `error[E0502]: cannot borrow s as mutable because it is also borrowed as immutable. ${live[0][0]} is still used on line ${live[0][1].last + 1}.`;
          else if (!o.mut && live.some(([, r]) => r.mut)) { const [n, r] = live.find(([, r]) => r.mut); err = `error[E0502]: cannot borrow s as immutable because it is also borrowed as mutable. ${n} is still used on line ${r.last + 1}.`; }
          if (!err) fr.push({ l: i, i, refs, say: `${o.n} borrows s ${o.mut ? 'mutably (it may change s, and nobody else may look while it lives)' : 'shared (read only, other readers are fine)'}. It lives until its last use on line ${refs[o.n].last + 1}.` });
        } else if (o.k === 'mutate') {
          const live = alive(i);
          if (live.length) err = `error[E0502]: cannot borrow s as mutable because it is also borrowed as immutable. ${live[0][0]} is still used on line ${live[0][1].last + 1}, so s cannot change now.`;
          else fr.push({ l: i, i, refs, say: 's changes. No borrow is alive, so the owner may change it.' });
        } else {
          if (o.n === 's') { const live = alive(i).filter(([, r]) => r.mut); if (live.length) err = `error[E0502]: cannot borrow s as immutable because ${live[0][0]} holds a mutable borrow used on line ${live[0][1].last + 1}.`; else fr.push({ l: i, i, refs, say: 'Reading s through the owner is fine, no mutable borrow is alive.' }); }
          else fr.push({ l: i, i, refs, say: `${o.n} is used here.${refs[o.n].last === i ? ` This is its last use, so the borrow ends now.` : ''}` });
        }
        if (err) { fr.push({ l: i, i, refs, bad: true, end: true, say: err + ' The fix: finish using the old borrow first, or clone.' }); return fr; }
      }
      fr.push({ l: -1, i: ops.length, refs, end: true, say: 'It compiles. Every borrow ended before a conflicting one started. This is non lexical lifetimes: a borrow ends at its last use, not at the closing brace.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, lines = String(z.p.src).split('\n').map(l => l.trim()).filter(Boolean);
      const y1 = codePanel(z, 16, 12, 300, lines, f.l, { bad: f.bad ? f.l : -1 });
      D.text(z.g, 'Borrows (bar = alive)', 340, 24, { s: 12, b: true, c: c.ink2 });
      const lh = 19;
      Object.entries(f.refs).forEach(([n, r], k) => {
        const x = 340 + k * 56;
        if (x > z.W - 60) return;
        D.text(z.g, (r.mut ? '&mut ' : '&') + n, x + 4, 40, { s: 11.5, b: true, mono: true, c: r.mut ? c.orange : c.cv });
        if (f.i >= r.from) {
          const yA = 12 + 7 + r.from * lh, yB = 12 + 7 + (Math.min(r.last, Math.max(f.i, r.from)) + 1) * lh;
          MLZ.rr(z.g, x + 14, Math.max(48, yA), 14, Math.max(8, yB - Math.max(48, yA)), 5, { fill: r.mut ? c.orange : c.cv, stroke: c.ink2, w: 0.8 });
        }
      });
      if (f.end) { banner(z, z.H - 40, f.bad ? 'Rejected by the borrow checker' : 'Accepted: no borrows overlap badly', !f.bad); face(z, z.W - 40, z.H - 66, 13, f.bad ? 'sad' : 'happy'); }
    }
  });
})();

/* =====================================================================================================
   Ownership 1.2  String slices: a slice is a pointer into the bytes plus a length
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, face } = CYP;
  const enc = new TextEncoder();
  trace('rsslice', {
    title: 'A slice points into the bytes of a String',
    sub: 'Type any text and a range start..end in bytes. Step through to see which bytes the slice &s[start..end] covers, the pointer and length it stores, and when Rust stops a cut in the middle of a letter.',
    W: 660, H: 360,
    params: [
      { k: 'text', label: 'Text in s', type: 'text', v: 'hello world' },
      { k: 'a', label: 'start (byte)', type: 'range', v: 0, min: 0, max: 24 },
      { k: 'b', label: 'end (byte)', type: 'range', v: 5, min: 0, max: 24 }
    ],
    tips: [
      { t: 'The Rust book example: &s[0..5] is "hello".', set: { text: 'hello world', a: 0, b: 5 }, play: true },
      { t: 'The second word: &s[6..11].', set: { text: 'hello world', a: 6, b: 11 }, play: true },
      { t: 'Cut a two byte letter in half and Rust panics.', set: { text: 'héllo', a: 0, b: 2 }, play: true },
      { t: 'An end past the length panics too.', set: { text: 'hi', a: 0, b: 5 }, play: true }
    ],
    frames(p) {
      const text = String(p.text).slice(0, 24), bytes = [...enc.encode(text)], n = bytes.length;
      const a = +p.a, b = +p.b;
      const starts = new Set(); let k = 0; for (const ch of text) { starts.add(k); k += enc.encode(ch).length; } starts.add(n);
      const fr = [{ i: -1, say: `let s = String::from("${RSZ.say(text)}"); The text takes ${n} bytes on the heap. Letters outside plain English take 2 to 4 bytes each in UTF-8.` }];
      fr.push({ i: 0, say: `let part = &s[${a}..${b}]; A range start..end includes start and stops just before end.` });
      if (a > b) { fr.push({ i: 1, bad: true, end: true, say: `panic: begin <= end (${a} <= ${b}) when slicing. The start must not be after the end.` }); return fr; }
      if (b > n) { fr.push({ i: 1, bad: true, end: true, say: `panic: byte index ${b} is out of bounds of "${RSZ.say(text)}". The text only has ${n} bytes.` }); return fr; }
      const cut = !starts.has(a) ? a : !starts.has(b) ? b : -1;
      if (cut >= 0) { fr.push({ i: 1, bad: true, end: true, say: `panic: byte index ${cut} is not a char boundary. It falls inside a letter that uses more than one byte. A &str must always hold whole UTF-8 letters.` }); return fr; }
      const slice = new TextDecoder().decode(new Uint8Array(bytes.slice(a, b)));
      fr.push({ i: 1, say: `Bytes ${a} to ${b - 1} are covered. Nothing is copied: the slice only points at them.` });
      fr.push({ i: 2, slice, say: `The slice stores two numbers: a pointer to byte ${a} and a length of ${b - a}. On a 64 bit computer that is 16 bytes, a fat pointer.` });
      fr.push({ i: 3, slice, end: true, say: `part is "${RSZ.say(slice)}". While part is alive, s cannot be changed or cleared, or part would point at stale bytes. The borrow checker enforces this.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, text = String(z.p.text).slice(0, 24), bytes = [...enc.encode(text)], n = bytes.length;
      const a = +z.p.a, b = +z.p.b, cw = Math.min(25, (z.W - 40) / Math.max(n, 1)), x0 = 20, y0 = 70;
      D.text(z.g, 's on the heap (one box per byte)', x0, 30, { s: 12, b: true, c: c.ink2 });
      let k = 0, ci = 0;
      const owner = []; for (const ch of text) { const L = enc.encode(ch).length; for (let j = 0; j < L; j++) owner.push([ch, j, ci]); ci++; k += L; }
      bytes.forEach((v, i) => {
        const inSl = f.i >= 1 && !f.bad && i >= a && i < b;
        MLZ.rr(z.g, x0 + i * cw, y0, cw - 2, 34, 4, { fill: inSl ? CYP.tint(z, 'green', 0.35) : owner[i][2] % 2 ? CYP.tint(z, 'blue', 0.1) : c.surf, stroke: c.line, w: 1 });
        D.text(z.g, owner[i][1] === 0 ? owner[i][0] : '·', x0 + i * cw + cw / 2 - 1, y0 + 22, { a: 'center', s: 12, mono: true, c: c.ink });
        D.text(z.g, String(i), x0 + i * cw + cw / 2 - 1, y0 + 50, { a: 'center', s: 9.5, mono: true, c: c.ink2 });
      });
      if (f.i >= 0) {
        const mark = (v, lab, col) => { if (v > n + 2) return; const x = x0 + Math.min(v, n + 1) * cw - 1; z.g.save(); z.g.strokeStyle = col; z.g.lineWidth = 2.2; z.g.beginPath(); z.g.moveTo(x, y0 - 12); z.g.lineTo(x, y0 + 40); z.g.stroke(); z.g.restore(); D.text(z.g, lab, x, y0 - 16, { a: 'center', s: 11, b: true, c: col }); };
        mark(a, 'start ' + a, c.cv); mark(b, 'end ' + b, c.orange);
      }
      if (f.i >= 2) {
        RSZ.slot(z, x0, 160, 220, 'part.ptr', 'byte ' + a, 'borrow');
        RSZ.slot(z, x0, 196, 220, 'part.len', String(b - a), 'borrow');
        RSZ.link(z, [x0 + 220, 175], [x0 + a * cw + cw / 2, y0 + 58], c.cv, [4, 3]);
      }
      if (f.slice !== undefined) MLZ.box(z, 280, 170, 340, 40, `part = "${f.slice}"`, { b: true, mono: true, fill: CYP.tint(z, 'green', 0.25) });
      if (f.end) { banner(z, z.H - 44, f.bad ? 'Panic: this slice is not allowed' : 'A valid &str slice', !f.bad); face(z, z.W - 40, z.H - 70, 13, f.bad ? 'sad' : 'happy'); }
    }
  });
})();

/* =====================================================================================================
   Ownership 1.3  Struct layout: fields, alignment, padding, and how rustc reorders fields
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, face } = CYP;
  const SZ = { u8: 1, bool: 1, i8: 1, u16: 2, i16: 2, char: 4, u32: 4, i32: 4, f32: 4, u64: 8, i64: 8, f64: 8, usize: 8, '&str': 16, String: 24 };
  const AL = t => t === '&str' || t === 'String' ? 8 : SZ[t];
  const lay = fields => { let off = 0, al = 1; const out = []; fields.forEach(f => { const a = AL(f.t); al = Math.max(al, a); const pad = (a - off % a) % a; if (pad) out.push({ pad, at: off }); off += pad; out.push({ ...f, at: off, sz: SZ[f.t] }); off += SZ[f.t]; }); const tail = (al - off % al) % al; if (tail) out.push({ pad: tail, at: off }); return { out, size: off + tail, al }; };
  trace('rsstruct', {
    title: 'How a struct sits in memory',
    sub: 'List the fields of a struct as name: type. Step through to see each field placed at an address that fits its alignment, the padding bytes this needs, and how rustc reorders fields to waste less space.',
    W: 660, H: 400,
    params: [{ k: 'src', label: 'Fields (types: u8 bool u16 u32 i32 f32 char u64 i64 f64 usize &str String)', type: 'area', v: 'active: bool\nid: u64\nage: u8\nscore: u32' }],
    tips: [
      { t: 'The default: 1 + 8 + 1 + 4 bytes of data, laid out two ways.', play: true },
      { t: 'A User like the Rust book: two Strings, a bool and a u64.', set: { src: 'active: bool\nusername: String\nemail: String\nsign_in_count: u64' }, play: true },
      { t: 'Already sorted fields waste nothing.', set: { src: 'a: u64\nb: u32\nc: u16\nd: u8\ne: u8' }, play: true }
    ],
    frames(p) {
      const fields = String(p.src).split('\n').map(s => s.trim()).filter(Boolean).slice(0, 8).map((s, i) => {
        const m = s.match(/^([a-z_][a-z0-9_]*)\s*:\s*(\S+)$/i);
        if (!m) throw new Error(`Line ${i + 1}: write it as name: type, for example age: u8`);
        if (!(m[2] in SZ)) throw new Error(`Line ${i + 1}: ${m[2]} is not in the type list. Try u8, u32, u64, bool, char, f64, &str or String.`);
        return { n: m[1], t: m[2] };
      });
      if (!fields.length) throw new Error('Add at least one field.');
      const c = lay(fields), sorted = [...fields].sort((a, b) => AL(b.t) - AL(a.t)), r = lay(sorted);
      const data = fields.reduce((s, f) => s + SZ[f.t], 0);
      const fr = [{ show: 0, c, r, say: `${fields.length} fields with ${data} bytes of real data. Each type must start at an address that is a multiple of its alignment: u8 at any byte, u32 at multiples of 4, u64 at multiples of 8.` }];
      c.out.forEach((o, i) => fr.push({ show: i + 1, c, r, say: o.pad ? `${o.pad} padding byte${o.pad > 1 ? 's' : ''} at offset ${o.at}, so the next field ${o.at + o.pad === c.size ? 'and the whole struct end on a multiple of ' + c.al : 'starts on its alignment'}.` : `${o.n}: ${o.t} takes ${o.sz} byte${o.sz > 1 ? 's' : ''} at offset ${o.at}.` }));
      fr.push({ show: 99, c, r, say: `In the order you wrote them (what #[repr(C)] keeps) the struct is ${c.size} bytes, ${c.size - data} of them padding.` });
      fr.push({ show: 99, both: true, end: true, c, r, say: `Without repr(C), rustc may reorder fields. Today it puts the largest alignment first, giving ${r.size} bytes. std::mem::size_of shows the real size, and the chapter program prints it.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, W = z.W - 40, row = (L, y, lab, upto) => {
        D.text(z.g, lab, 20, y - 8, { s: 12, b: true, c: c.ink2 });
        const sc = Math.min(18, W / Math.max(L.size, 1));
        L.out.forEach((o, i) => {
          if (i >= upto) return;
          const x = 20 + o.at * sc, w = (o.pad || o.sz) * sc;
          MLZ.rr(z.g, x, y, w - 1, 38, 4, { fill: o.pad ? c.bg : CYP.tint(z, ['blue', 'green', 'purple', 'orange', 'yellow'][i % 5], 0.3), stroke: o.pad ? c.line : c.ink2, w: 1, dash: o.pad ? [3, 3] : undefined });
          const t = o.pad ? 'pad' : o.n;
          if (w > 22) D.text(z.g, t, x + w / 2, y + 16, { a: 'center', s: MLZ.fit(z.g, t, w - 4, 11.5, { mono: true }), mono: true, c: o.pad ? c.ink2 : c.ink });
          if (w > 22 && !o.pad) D.text(z.g, o.t, x + w / 2, y + 31, { a: 'center', s: MLZ.fit(z.g, o.t, w - 4, 10, { mono: true }), mono: true, c: c.ink2 });
          D.text(z.g, String(o.at), x, y + 52, { s: 9.5, mono: true, c: c.ink2 });
        });
      };
      row(f.c, 60, 'Order as written, #[repr(C)]', f.show);
      if (f.show === 99) D.text(z.g, `${f.c.size} bytes`, z.W - 20, 52, { a: 'right', s: 12.5, b: true, c: c.ink });
      if (f.both) { row(f.r, 170, 'Default Rust layout (rustc reorders)', 99); D.text(z.g, `${f.r.size} bytes`, z.W - 20, 162, { a: 'right', s: 12.5, b: true, c: c.ink }); }
      if (f.end) { banner(z, z.H - 44, f.r.size < f.c.size ? `Reordering saves ${f.c.size - f.r.size} bytes per value` : 'No padding to save here', true); face(z, z.W - 40, z.H - 70, 13, 'happy'); }
    }
  });
})();

/* =====================================================================================================
   Ownership 1.4  match: arms are tried top to bottom, and the compiler checks every value is covered
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { codePanel } = RSZ;
  const { banner, face } = CYP;
  /* one arm: a pattern over a u8, an optional guard and a result text */
  function arm(line, i) {
    const m = line.match(/^(.+?)\s*=>\s*(.+)$/);
    if (!m) throw new Error(`Arm ${i + 1}: write it as pattern => result, for example 2 | 3 => "small"`);
    let pat = m[1].trim(), guard = null;
    const g = pat.match(/^(.+?)\s+if\s+(.+)$/);
    if (g) { pat = g[1].trim(); guard = g[2].trim(); }
    const parts = pat.split('|').map(s => s.trim());
    let bind = null;
    const sets = parts.map(p => {
      let r;
      if (p === '_') return [0, 255];
      if (/^[a-z_][a-z0-9_]*$/.test(p)) { bind = p; return [0, 255]; }
      if ((r = p.match(/^(\d+)\s*\.\.=\s*(\d+)$/))) return [+r[1], +r[2]];
      if ((r = p.match(/^(\d+)\s*\.\.\s*(\d+)$/))) return [+r[1], +r[2] - 1];
      if (/^\d+$/.test(p)) return [+p, +p];
      throw new Error(`Arm ${i + 1}: "${p}" is not a pattern this animation knows. Use a number, a range like 4..=9, a name like x, or _.`);
    });
    sets.forEach(([a, b]) => { if (a > 255 || b > 255) throw new Error(`Arm ${i + 1}: n is a u8, so values stop at 255.`); });
    if (guard && !/^[a-z_][a-z0-9_]*\s*(%\s*\d+\s*)?(==|!=|<|>|<=|>=)\s*\d+$/.test(guard)) throw new Error(`Arm ${i + 1}: keep the guard simple, like x % 2 == 0 or x > 100.`);
    return { pat, guard, sets, bind, res: m[2].trim(), text: line.trim() };
  }
  const test = (a, n) => {
    if (!a.sets.some(([x, y]) => n >= x && n <= y)) return false;
    if (!a.guard) return true;
    const g = a.guard.replace(/^[a-z_][a-z0-9_]*/, String(n)).replace(/(\d+)\s*%\s*(\d+)/, (_, p, q) => String(+p % +q));
    const r = g.match(/^(\d+)\s*(==|!=|<=|>=|<|>)\s*(\d+)$/);
    const [x, op, y] = [+r[1], r[2], +r[3]];
    return { '==': x === y, '!=': x !== y, '<': x < y, '>': x > y, '<=': x <= y, '>=': x >= y }[op];
  };
  trace('rsmatch', {
    title: 'match tries each arm in order',
    sub: 'Pick a number n (a u8, 0 to 255) and write the arms. Step through to see each pattern tested top to bottom, and whether the compiler accepts the match as covering every possible value.',
    W: 660, H: 400,
    params: [
      { k: 'n', label: 'n', type: 'range', v: 7, min: 0, max: 255 },
      { k: 'src', label: 'Arms (pattern => result)', type: 'area', v: '0 => "zero"\n1 | 2 | 3 => "small"\n4..=9 => "a digit"\nx if x % 2 == 0 => "even"\n_ => "something else"' }
    ],
    tips: [
      { t: 'n = 7 falls into the range 4..=9.', set: { n: 7 }, play: true },
      { t: 'n = 42 skips the ranges and hits the guard.', set: { n: 42 }, play: true },
      { t: 'Remove the _ arm: the compiler says E0004, because odd numbers above 9 have no arm.', set: { n: 42, src: '0 => "zero"\n1 | 2 | 3 => "small"\n4..=9 => "a digit"\nx if x % 2 == 0 => "even"' }, play: true },
      { t: 'Ranges that cover 0 to 255 need no _ at all.', set: { n: 200, src: '0..=99 => "low"\n100..=199 => "mid"\n200..=255 => "high"' }, play: true }
    ],
    frames(p) {
      const n = +p.n, arms = String(p.src).split('\n').map(s => s.trim()).filter(Boolean).slice(0, 8).map(arm);
      if (!arms.length) throw new Error('Write at least one arm.');
      const cov = new Array(256).fill(false);
      arms.forEach(a => { if (!a.guard) a.sets.forEach(([x, y]) => { for (let v = x; v <= y; v++) cov[v] = true; }); });
      const miss = cov.indexOf(false);
      const fr = [{ l: -1, say: `The compiler first checks that every u8 from 0 to 255 has an arm. Guards (if ...) do not count, because the compiler cannot know they will be true.` }];
      if (miss >= 0) {
        const gaps = []; for (let v = 0; v < 256; v++) if (!cov[v]) { let to = v; while (to < 255 && !cov[to + 1]) to++; gaps.push([v, to]); v = to; }
        const nm = v => v === 255 ? 'u8::MAX' : v + '_u8', gt = gaps.map(([a, b]) => '`' + (a === b ? nm(a) : nm(a) + '..=' + nm(b)) + '`');
        const list = gt.length > 3 ? gt.slice(0, 3).join(', ') + ` and ${gt.length - 3} more` : gt.length > 1 ? gt.slice(0, -1).join(', ') + ' and ' + gt[gt.length - 1] : gt[0];
        fr.push({ l: -1, bad: true, end: true, gaps, say: `error[E0004]: non-exhaustive patterns: ${list} not covered. The program does not compile. Add an arm for these values or a catch all _ arm.` });
        return fr;
      }
      fr.push({ l: -1, say: 'Every value is covered, so it compiles. Now the program runs with n = ' + n + '.' });
      for (let i = 0; i < arms.length; i++) {
        const a = arms[i], hit = test(a, n), inPat = a.sets.some(([x, y]) => n >= x && n <= y);
        fr.push({ l: i, hit, say: hit ? `Arm ${i + 1}: ${a.pat} matches ${n}${a.guard ? ` and the guard ${a.guard} is true` : ''}${a.bind ? `. ${a.bind} is bound to ${n}` : ''}.` : inPat && a.guard ? `Arm ${i + 1}: the pattern ${a.pat} fits, but the guard ${a.guard} is false for ${n}, so move on.` : `Arm ${i + 1}: ${a.pat} does not match ${n}. Try the next arm.` });
        if (hit) { fr.push({ l: i, hit: true, end: true, res: a.res, say: `The match gives ${a.res}. Later arms are never tried: the first match wins.` }); return fr; }
      }
      return fr;
    },
    paint(z, f) {
      const c = z.col, lines = String(z.p.src).split('\n').map(s => s.trim()).filter(Boolean).slice(0, 8);
      const src = [`match n {   // n = ${z.p.n}`, ...lines.map(s => '    ' + s + ','), '}'];
      codePanel(z, 16, 12, 400, src, f.l >= 0 ? f.l + 1 : -1, { bad: f.l >= 0 && !f.hit ? f.l + 1 : -1 });
      const x0 = 436, y0 = 30, cell = 12;
      D.text(z.g, 'Values 0 to 255 (16 per row)', x0, y0 - 8, { s: 11.5, b: true, c: c.ink2 });
      const arms = (() => { try { return lines.map(arm); } catch (e) { return []; } })();
      for (let v = 0; v < 256; v++) {
        const k = arms.findIndex(a => !a.guard && a.sets.some(([x, y]) => v >= x && v <= y));
        const missed = f.gaps && f.gaps.some(([a, b]) => v >= a && v <= b);
        const col = missed ? CYP.tint(z, 'red', 0.6) : k < 0 ? c.bg : CYP.tint(z, ['blue', 'green', 'purple', 'orange', 'yellow', 'blue', 'green', 'purple'][k], 0.35);
        z.g.fillStyle = col; z.g.fillRect(x0 + (v % 16) * cell, y0 + Math.floor(v / 16) * cell, cell - 1, cell - 1);
        if (v === +z.p.n) { z.g.strokeStyle = c.ink; z.g.lineWidth = 2; z.g.strokeRect(x0 + (v % 16) * cell - 1, y0 + Math.floor(v / 16) * cell - 1, cell + 1, cell + 1); }
      }
      if (f.res) MLZ.box(z, 16, z.H - 100, 400, 36, `result: ${f.res}`, { b: true, mono: true, fill: CYP.tint(z, 'green', 0.25) });
      if (f.end) { banner(z, z.H - 44, f.bad ? 'error[E0004]: non-exhaustive patterns' : 'Matched arm ' + (f.l + 1), !f.bad); face(z, z.W - 40, z.H - 70, 13, f.bad ? 'sad' : 'happy'); }
    }
  });
})();

/* =====================================================================================================
   Ownership 1.5  Vec growth: len, capacity, and the copy to a bigger block when it is full
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, face } = CYP;
  /* RawVec::grow_amortized in std: new capacity = max(2 * cap, needed, a minimum of 8 for 1 byte items,
     4 for items up to 1024 bytes and 1 above that) */
  const minCap = sz => sz === 1 ? 8 : sz <= 1024 ? 4 : 1;
  trace('rsvec', {
    title: 'How a Vec grows',
    sub: 'Push items one by one. Watch len count the items and capacity count the reserved slots. When len reaches capacity, the Vec asks for a bigger block, copies everything over and frees the old one.',
    W: 660, H: 380,
    params: [
      { k: 'n', label: 'Items to push', type: 'range', v: 9, min: 1, max: 40 },
      { k: 'sz', label: 'Item type', type: 'select', v: '4', opts: [['1', 'u8 (1 byte)'], ['4', 'i32 (4 bytes)'], ['24', 'String (24 bytes)'], ['2048', 'a 2048 byte struct']] },
      { k: 'pre', label: 'Start with Vec::with_capacity', type: 'range', v: 0, min: 0, max: 40 }
    ],
    tips: [
      { t: 'i32 items: capacity goes 4, 8, 16.', set: { n: 9, sz: '4', pre: 0 }, play: true },
      { t: 'u8 items start at 8 slots.', set: { n: 9, sz: '1', pre: 0 }, play: true },
      { t: 'Reserve 40 up front and no copy ever happens.', set: { n: 40, sz: '4', pre: 40 }, play: true }
    ],
    frames(p) {
      const n = +p.n, sz = +p.sz, pre = +p.pre;
      let cap = pre, moves = 0, copied = 0;
      const fr = [{ len: 0, cap, moves, copied, say: pre ? `Vec::with_capacity(${pre}) reserves room for ${pre} items (${pre * sz} bytes) before any push. len is 0.` : 'Vec::new() allocates nothing yet. len is 0 and capacity is 0.' }];
      for (let i = 1; i <= n; i++) {
        if (i > cap) {
          const nc = Math.max(cap * 2, i, minCap(sz)), was = cap;
          copied += was; moves++; cap = nc;
          fr.push({ len: i - 1, cap, grow: true, was, moves, copied, say: was ? `Push number ${i} does not fit. The Vec allocates a new block of ${nc} slots (double the old ${was}), copies ${was} items over, and frees the old block.` : `The first push allocates ${nc} slots. ${sz === 1 ? 'For 1 byte items the minimum is 8.' : sz <= 1024 ? 'For items up to 1024 bytes the minimum is 4.' : 'Items this big start with just 1 slot.'}` });
        }
        fr.push({ len: i, cap, moves, copied, say: `push: item ${i} goes in slot ${i - 1}. len ${i}, capacity ${cap}.` });
      }
      fr.push({ len: n, cap, moves, copied, end: true, say: `Done. ${n} items, capacity ${cap}. ${moves} allocation${moves === 1 ? '' : 's'} and ${copied} item copies. Doubling keeps the average cost of push constant, even though one push sometimes copies a lot.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, per = 20, cw = Math.min(28, (z.W - 40) / per), x0 = 20, y0 = 70;
      D.text(z.g, `len ${f.len}   capacity ${f.cap}   allocations ${f.moves}   items copied ${f.copied}`, x0, 30, { s: 13, b: true, mono: true, c: c.ink });
      if (f.grow && f.was) {
        D.text(z.g, `old block (${f.was})`, x0, y0 - 10, { s: 11, c: c.ink2 });
        for (let i = 0; i < f.was; i++) MLZ.rr(z.g, x0 + (i % per) * cw, y0 + Math.floor(i / per) * 24, cw - 3, 20, 3, { fill: c.bg, stroke: c.line, w: 1, dash: [3, 3] });
      }
      const y1 = f.grow && f.was ? y0 + Math.ceil(f.was / per) * 24 + 26 : y0;
      D.text(z.g, 'heap block', x0, y1 - 10, { s: 11, c: c.ink2 });
      for (let i = 0; i < f.cap; i++) {
        const used = i < f.len;
        MLZ.rr(z.g, x0 + (i % per) * cw, y1 + Math.floor(i / per) * 24, cw - 3, 20, 3, { fill: used ? CYP.tint(z, f.grow ? 'orange' : 'green', 0.4) : c.surf, stroke: c.ink2, w: 1 });
        if (used && cw > 20) D.text(z.g, String(i + 1), x0 + (i % per) * cw + cw / 2 - 1, y1 + Math.floor(i / per) * 24 + 14, { a: 'center', s: 9.5, mono: true, c: c.ink });
      }
      if (f.end) { banner(z, z.H - 44, `${f.moves} allocation${f.moves === 1 ? '' : 's'} for ${f.len} pushes`, true); face(z, z.W - 40, z.H - 70, 13, 'happy'); }
    }
  });
})();

/* =====================================================================================================
   Ownership 1.6  The ? operator: each step either hands its Ok value on or returns the Err early
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { codePanel } = RSZ;
  const { banner, face } = CYP;
  trace('rsq', {
    title: 'Following an error through ?',
    sub: 'A function reads an age from text in three steps, each ending in ?. Type any text and step through. Each ? either unwraps the Ok value and carries on, or returns the Err to the caller at once.',
    W: 660, H: 380,
    params: [{ k: 'text', label: 'Text typed by the user', type: 'text', v: ' 42 ' }],
    tips: [
      { t: 'A good age: every ? passes its value on.', set: { text: ' 42 ' }, play: true },
      { t: 'Letters fail at parse: ParseIntError comes back.', set: { text: 'forty' }, play: true },
      { t: 'Empty text fails at the first step.', set: { text: '   ' }, play: true },
      { t: 'A number too big for u8 fails at parse too.', set: { text: '300' }, play: true },
      { t: 'A u8 that is not a sensible age fails at the check.', set: { text: '150' }, play: true }
    ],
    frames(p) {
      const raw = String(p.text), t = raw.trim();
      const fr = [{ l: 0, say: `read_age("${RSZ.say(raw)}") starts. Its return type is Result<u8, String>: either Ok with an age or Err with a message.` }];
      if (!t) { fr.push({ l: 1, bad: true, say: 'not_empty(text)? returns Err("empty input"). The ? sees an Err, so it returns it from read_age right now. Later lines never run.' }); fr.push({ l: 1, bad: true, end: true, err: 'Err("empty input")', say: 'The caller gets Err("empty input"). The happy path below did not need any if or match.' }); return fr; }
      fr.push({ l: 1, v: [['trimmed', `"${t}"`]], say: `not_empty gives Ok("${RSZ.say(t)}"). The ? unwraps it, and trimmed is now a plain &str.` });
      let n;
      if (!/^[+]?\d+$/.test(t)) { fr.push({ l: 2, bad: true, v: [['trimmed', `"${t}"`]], say: `"${RSZ.say(t)}".parse::<u8>() fails with ParseIntError { kind: InvalidDigit }. map_err turns it into a String, and ? returns that Err.` }); fr.push({ l: 2, bad: true, end: true, err: 'Err("invalid digit found in string")', say: 'The caller gets Err("invalid digit found in string"), the exact text of ParseIntError.' }); return fr; }
      n = +t;
      if (n > 255) { fr.push({ l: 2, bad: true, v: [['trimmed', `"${t}"`]], say: `${t} does not fit in a u8, which stops at 255. parse returns ParseIntError { kind: PosOverflow }, and ? returns it.` }); fr.push({ l: 2, bad: true, end: true, err: 'Err("number too large to fit in target type")', say: 'The caller gets Err("number too large to fit in target type").' }); return fr; }
      fr.push({ l: 2, v: [['trimmed', `"${t}"`], ['n', String(n)]], say: `parse gives Ok(${n}). The ? unwraps it, so n is a u8 with the value ${n}.` });
      if (n > 130) { fr.push({ l: 3, bad: true, v: [['trimmed', `"${t}"`], ['n', String(n)]], say: `check_age(${n}) returns Err because nobody is ${n} years old. ? returns it.` }); fr.push({ l: 3, bad: true, end: true, err: `Err("${n} is not a real age")`, say: `The caller gets Err("${n} is not a real age"). Three different failures, one short function.` }); return fr; }
      fr.push({ l: 3, v: [['trimmed', `"${t}"`], ['n', String(n)]], say: `check_age(${n}) is Ok, and ? lets it through.` });
      fr.push({ l: 4, end: true, ok: n, v: [['trimmed', `"${t}"`], ['n', String(n)]], say: `Every step passed. read_age returns Ok(${n}).` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, src = ['fn read_age(text: &str) -> Result<u8, String> {', '    let trimmed = not_empty(text)?;', '    let n: u8 = trimmed.parse().map_err(|e| e.to_string())?;', '    check_age(n)?;', '    Ok(n)', '}'];
      codePanel(z, 16, 14, 440, src, f.l, { bad: f.bad ? f.l : -1, s: 11.5 });
      D.text(z.g, 'Values', 476, 30, { s: 12, b: true, c: c.ink2 });
      (f.v || []).forEach((v, i) => RSZ.slot(z, 476, 40 + i * 36, 170, v[0], v[1], 'new'));
      const y = 160;
      ['not_empty', 'parse', 'check_age', 'Ok'].forEach((s, i) => {
        const x = 16 + i * 112, st = f.l > i + 1 || (f.ok !== undefined) ? 'ok' : f.l === i + 1 ? (f.bad ? 'bad' : 'ok') : 'wait';
        MLZ.box(z, x, y, 96, 34, s, { b: true, mono: true, fill: st === 'ok' ? CYP.tint(z, 'green', 0.3) : st === 'bad' ? CYP.tint(z, 'red', 0.35) : c.surf });
        if (i < 3) D.arrow(z.g, x + 98, y + 17, x + 110, y + 17, c.ink2, 1.5);
      });
      if (f.err) { MLZ.box(z, 16, y + 54, 440, 34, 'return ' + f.err, { b: true, mono: true, fill: CYP.tint(z, 'red', 0.25) }); }
      if (f.ok !== undefined) MLZ.box(z, 16, y + 54, 440, 34, `return Ok(${f.ok})`, { b: true, mono: true, fill: CYP.tint(z, 'green', 0.25) });
      if (f.end) { banner(z, z.H - 44, f.err ? 'Returned early with Err' : 'Returned Ok', !f.err); face(z, z.W - 40, z.H - 70, 13, f.err ? 'sad' : 'happy'); }
    }
  });
})();

/* =====================================================================================================
   Abstractions 2.1  Module paths and privacy: every step of a path must be visible from where you call it
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, face } = CYP;
  /* the restaurant crate from The Rust Programming Language chapter 7 */
  const TREE = { name: 'crate', kids: [
    { name: 'front_of_house', mod: true, kids: [
      { name: 'hosting', mod: true, kids: [{ name: 'add_to_waitlist' }, { name: 'seat_at_table' }] },
      { name: 'serving', mod: true, kids: [{ name: 'take_order' }, { name: 'serve_order' }] }] },
    { name: 'back_of_house', mod: true, kids: [{ name: 'fix_incorrect_order' }, { name: 'cook_order' }] },
    { name: 'eat_at_restaurant' }] };
  const flat = []; (function walk(n, path, depth) { flat.push({ n, path, depth }); (n.kids || []).forEach(k => walk(k, path.concat(k.name), depth + 1)); })(TREE, ['crate'], 0);
  trace('rsmod', {
    title: 'Can this path be reached?',
    sub: 'The restaurant crate from the Rust book. List the items you made pub, pick a path, and step through. Each step of the path must be visible from the caller, eat_at_restaurant, which sits at the crate root.',
    W: 660, H: 400,
    params: [
      { k: 'pub', label: 'Items marked pub (one per line)', type: 'area', v: 'hosting\nadd_to_waitlist' },
      { k: 'path', label: 'Path called from eat_at_restaurant', type: 'text', v: 'crate::front_of_house::hosting::add_to_waitlist' }
    ],
    tips: [
      { t: 'The book’s working version: hosting and add_to_waitlist are pub.', set: { pub: 'hosting\nadd_to_waitlist', path: 'crate::front_of_house::hosting::add_to_waitlist' }, play: true },
      { t: 'Forget pub on hosting: error E0603, module hosting is private.', set: { pub: 'add_to_waitlist', path: 'crate::front_of_house::hosting::add_to_waitlist' }, play: true },
      { t: 'A sibling module that is private: serving is not pub.', set: { pub: 'hosting\nadd_to_waitlist\ntake_order', path: 'crate::front_of_house::serving::take_order' }, play: true },
      { t: 'A relative path works too.', set: { pub: 'hosting\nadd_to_waitlist', path: 'front_of_house::hosting::add_to_waitlist' }, play: true }
    ],
    frames(p) {
      const pub = new Set(String(p.pub).split(/[\n,]/).map(s => s.trim()).filter(Boolean));
      let segs = String(p.path).trim().replace(/\(\)$/, '').split('::').map(s => s.trim()).filter(Boolean);
      if (!segs.length) throw new Error('Type a path such as crate::front_of_house::hosting::add_to_waitlist');
      const rel = segs[0] !== 'crate';
      if (rel) segs = ['crate', ...segs];
      const fr = [{ i: 0, segs, pub, say: rel ? 'A relative path starts from the current module. eat_at_restaurant lives in the crate root, so it starts at crate.' : 'An absolute path starts at crate, the root of this crate.' }];
      let node = TREE;
      for (let i = 1; i < segs.length; i++) {
        const k = (node.kids || []).find(x => x.name === segs[i]);
        if (!k) { fr.push({ i, segs, pub, bad: true, end: true, say: `error[E0433]: failed to resolve: there is no ${segs[i]} inside ${segs[i - 1]}.` }); return fr; }
        /* items in the crate root are visible to everything in the crate. Deeper items need pub, unless the caller is inside their parent */
        const visible = i === 1 || pub.has(k.name);
        if (!visible) { fr.push({ i, segs, pub, bad: true, end: true, say: `error[E0603]: ${k.mod ? 'module' : 'function'} ${k.name} is private. eat_at_restaurant is outside ${segs[i - 1]}, so it can only see items there marked pub. Add pub before ${k.mod ? 'mod' : 'fn'} ${k.name}.` }); return fr; }
        fr.push({ i, segs, pub, say: i === 1 ? `${k.name} is a sibling of eat_at_restaurant in the crate root. Siblings can always see each other, pub or not.` : `${k.name} is pub, so code outside ${segs[i - 1]} may use it.` });
        node = k;
      }
      if (node.kids) { fr.push({ i: segs.length - 1, segs, pub, bad: true, end: true, say: `${segs[segs.length - 1]} is a module, not a function, so it cannot be called.` }); return fr; }
      fr.push({ i: segs.length - 1, segs, pub, end: true, say: 'Every step is visible, so the call compiles. In Rust everything is private by default, and pub opens one door at a time.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, lh = 26;
      flat.forEach((it, r) => {
        const x = 24 + it.depth * 28, y = 18 + r * lh;
        const on = f.segs && it.path.length <= f.i + 1 && it.path.every((s, j) => s === f.segs[j]);
        const isBad = f.bad && on && it.path.length === f.i + 1;
        const pub = it.depth >= 2 && f.pub && f.pub.has(it.n.name);
        const label = it.depth === 0 ? 'crate' : `${pub ? 'pub ' : ''}${it.n.mod ? 'mod' : 'fn'} ${it.n.name}`;
        MLZ.rr(z.g, x, y, Math.min(300, label.length * 8 + 20), lh - 4, 5, { fill: isBad ? CYP.tint(z, 'red', 0.35) : on ? CYP.tint(z, 'green', 0.3) : c.surf, stroke: it.n.mod || it.depth === 0 ? c.cv : c.line, w: 1.1 });
        D.text(z.g, label, x + 8, y + 15, { s: 11.5, mono: true, b: !!pub, c: c.ink });
      });
      if (f.segs) {
        D.text(z.g, 'Path', 420, 30, { s: 12, b: true, c: c.ink2 });
        f.segs.forEach((s, j) => MLZ.box(z, 420, 40 + j * 34, 220, 28, s, { mono: true, fill: j < f.i ? CYP.tint(z, 'green', 0.25) : j === f.i ? CYP.tint(z, f.bad ? 'red' : 'green', 0.4) : c.surf }));
      }
      if (f.end) { banner(z, z.H - 44, f.bad ? 'Does not compile' : 'Compiles: every step is visible', !f.bad); face(z, z.W - 40, z.H - 70, 13, f.bad ? 'sad' : 'happy'); }
    }
  });
})();

/* =====================================================================================================
   Abstractions 2.2  Monomorphization: one generic function, one real copy per concrete type used
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { codePanel } = RSZ;
  const { banner, face } = CYP;
  const KNOWN = { i32: ['34', '50', '25', '100', '65'], f64: ['1.5', '0.2', '9.75'], char: ["'y'", "'m'", "'a'", "'q'"], u8: ['7', '200', '13'], '&str': ['"kiwi"', '"apple"', '"mango"'] };
  const cmp = (t, a, b) => t === '&str' || t === 'char' ? (a > b ? 1 : a < b ? -1 : 0) : (+a > +b ? 1 : +a < +b ? -1 : 0);
  trace('rsmono', {
    title: 'One generic function, many real copies',
    sub: 'largest&lt;T: PartialOrd&gt; works for any type that can be compared. List the calls your program makes. Step through to see the compiler write one concrete copy per type, and each call use its own copy.',
    W: 660, H: 400,
    params: [{ k: 'calls', label: 'Calls (one type per line: i32, f64, char, u8, &str)', type: 'area', v: 'i32\nchar\ni32\nf64' }],
    tips: [
      { t: 'Two i32 calls share one copy.', set: { calls: 'i32\nchar\ni32\nf64' }, play: true },
      { t: 'Five types give five copies: faster code, bigger binary.', set: { calls: 'i32\nf64\nchar\nu8\n&str' }, play: true },
      { t: 'Ten calls of one type still make one copy.', set: { calls: 'i32\ni32\ni32\ni32\ni32\ni32\ni32\ni32\ni32\ni32' }, play: true }
    ],
    frames(p) {
      const calls = String(p.calls).split('\n').map(s => s.trim()).filter(Boolean).slice(0, 10);
      calls.forEach((t, i) => { if (!KNOWN[t]) throw new Error(`Line ${i + 1}: ${t} is not in the list. Use i32, f64, char, u8 or &str.`); });
      if (!calls.length) throw new Error('Add at least one call.');
      const fr = [{ made: [], done: -1, calls, say: 'The source has one generic function. Generics cost nothing at run time, because the compiler does the work while compiling.' }];
      const made = [];
      calls.forEach((t, i) => {
        const vals = KNOWN[t], big = vals.reduce((a, b) => cmp(t, b, a) > 0 ? b : a);
        if (!made.includes(t)) { made.push(t); fr.push({ made: [...made], done: i - 1, calls, nw: t, say: `Call ${i + 1} uses T = ${t}. No copy exists for ${t} yet, so the compiler writes largest_${t.replace('&', 'ref_')}, with T replaced by ${t} everywhere. This is called monomorphization.` }); }
        fr.push({ made: [...made], done: i, calls, hit: t, say: `Call ${i + 1}: largest(&[${vals.join(', ')}]) runs the ${t} copy and returns ${big}.` });
      });
      fr.push({ made, done: calls.length, calls, end: true, say: `${calls.length} call${calls.length > 1 ? 's' : ''}, ${made.length} copie${made.length > 1 ? 's' : ''} in the binary. Each copy is as fast as code written by hand for that type. The price is a bigger binary and longer compile times when many types are used.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      codePanel(z, 16, 12, 330, ['fn largest<T: PartialOrd>(list: &[T]) -> &T {', '    let mut largest = &list[0];', '    for item in list {', '        if item > largest { largest = item; }', '    }', '    largest', '}'], -1, { s: 11 });
      D.text(z.g, 'Calls in main', 16, 180, { s: 12, b: true, c: c.ink2 });
      f.calls.forEach((t, i) => MLZ.box(z, 16 + (i % 5) * 66, 190 + Math.floor(i / 5) * 34, 60, 28, t, { mono: true, fill: i <= f.done ? CYP.tint(z, 'green', 0.3) : c.surf }));
      D.text(z.g, 'Copies the compiler writes', 370, 24, { s: 12, b: true, c: c.ink2 });
      f.made.forEach((t, i) => {
        const y = 34 + i * 46;
        MLZ.box(z, 370, y, 270, 38, `fn largest_${t.replace('&', 'ref_')}(list: &[${t}]) -> &${t}`, { mono: true, fill: t === f.nw ? CYP.tint(z, 'yellow', 0.45) : t === f.hit ? CYP.tint(z, 'green', 0.35) : c.surf });
      });
      if (f.hit !== undefined) {
        const i = f.made.indexOf(f.hit), k = f.done;
        RSZ.link(z, [16 + (k % 5) * 66 + 60, 190 + Math.floor(k / 5) * 34 + 14], [370, 34 + i * 46 + 19], c.cv);
      }
      if (f.end) { banner(z, z.H - 44, `${f.calls.length} calls, ${f.made.length} compiled copies`, true); face(z, z.W - 40, z.H - 70, 13, 'happy'); }
    }
  });
})();

/* =====================================================================================================
   Abstractions 2.3  Trait objects: a &dyn Trait is a data pointer plus a vtable pointer
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, face } = CYP;
  const KIND = {
    circle: { area: v => 3.14 * v * v, f: v => `3.14 × ${v} × ${v}` },
    square: { area: v => v * v, f: v => `${v} × ${v}` },
    triangle: { area: v => v * v / 2, f: v => `${v} × ${v} / 2` }
  };
  trace('rsdyn', {
    title: 'How a Vec&lt;Box&lt;dyn Shape&gt;&gt; calls the right area()',
    sub: 'Each line is one shape and its size. The Vec holds boxes of different types. Each element is a fat pointer: one pointer to the data and one to a vtable, the table of that type’s methods. Step through the loop that calls area() on each.',
    W: 660, H: 400,
    params: [
      { k: 'src', label: 'Shapes (circle, square or triangle, then a size)', type: 'area', v: 'circle 2\nsquare 3\ntriangle 4' },
      { k: 'mode', label: 'Dispatch', type: 'select', v: 'dyn', opts: [['dyn', 'dyn Shape: one Vec, mixed types'], ['gen', 'Generic T: Shape, one type per Vec']] }
    ],
    tips: [
      { t: 'Dynamic dispatch: each call goes through a vtable.', set: { mode: 'dyn' }, play: true },
      { t: 'With generics the call is fixed at compile time, but a Vec&lt;T&gt; can hold only one type.', set: { mode: 'gen', src: 'square 2\nsquare 5' }, play: true },
      { t: 'Try mixed types with generics.', set: { mode: 'gen', src: 'circle 1\nsquare 2' }, play: true }
    ],
    frames(p) {
      const items = String(p.src).split('\n').map(s => s.trim()).filter(Boolean).slice(0, 5).map((s, i) => {
        const m = s.match(/^(circle|square|triangle)\s+(\d+(?:\.\d+)?)$/i);
        if (!m) throw new Error(`Line ${i + 1}: write a shape and a size, like circle 2`);
        return { k: m[1].toLowerCase(), v: +m[2] };
      });
      if (!items.length) throw new Error('Add at least one shape.');
      const kinds = [...new Set(items.map(x => x.k))];
      if (p.mode === 'gen' && kinds.length > 1) return [{ items, kinds, say: 'With fn total<T: Shape>(v: &[T]), T is one concrete type.' }, { items, kinds, bad: true, end: true, say: `error[E0308]: mismatched types. A Vec<T> holds one type, but the list mixes ${kinds.join(' and ')}. To mix types, use Vec<Box<dyn Shape>>.` }];
      const fr = [{ items, kinds, say: p.mode === 'dyn' ? `The Vec holds ${items.length} Box<dyn Shape>. Each is 16 bytes: a data pointer and a vtable pointer. There is one vtable per type, here ${kinds.length}.` : `T = ${kinds[0]}. The compiler makes total::<${kinds[0]}> and calls ${kinds[0]}::area directly. No vtable is needed.` }];
      let sum = 0;
      items.forEach((it, i) => {
        const a = KIND[it.k].area(it.v); sum += a;
        if (p.mode === 'dyn') fr.push({ items, kinds, i, step: 'vt', sum, say: `Element ${i + 1}: follow its vtable pointer to the ${it.k} vtable and read the address of ${it.k}::area.` });
        fr.push({ items, kinds, i, step: 'call', sum, say: `Call ${it.k}::area on the data (size ${it.v}): ${KIND[it.k].f(it.v)} = ${+a.toFixed(2)}. Running total ${+sum.toFixed(2)}.` });
      });
      fr.push({ items, kinds, end: true, sum, say: p.mode === 'dyn' ? `Total area ${+sum.toFixed(2)}. Each call cost one extra pointer lookup and cannot be inlined, but one Vec could hold every kind of shape.` : `Total area ${+sum.toFixed(2)}. Static dispatch: the calls were fixed at compile time and can be inlined.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, dyn = z.p.mode === 'dyn';
      D.text(z.g, dyn ? 'Vec<Box<dyn Shape>>' : 'Vec<T>', 20, 26, { s: 12.5, b: true, mono: true, c: c.ink2 });
      const vtY = k => 60 + f.kinds.indexOf(k) * 84;
      f.items.forEach((it, i) => {
        const y = 40 + i * 58, act = f.i === i;
        MLZ.rr(z.g, 20, y, 160, 44, 6, { fill: act ? CYP.tint(z, 'yellow', 0.4) : c.surf, stroke: c.ink2, w: 1.1 });
        D.text(z.g, dyn ? 'data ptr' : it.k, 30, y + 18, { s: 11, mono: true, c: c.ink });
        if (dyn) D.text(z.g, 'vtable ptr', 30, y + 35, { s: 11, mono: true, c: c.ink });
        if (dyn) RSZ.link(z, [180, y + 32], [420, vtY(it.k) + 16], act && f.step === 'vt' ? c.orange : c.line);
        MLZ.box(z, 210, y + 2, 110, 30, `${it.k}(${it.v})`, { mono: true, fill: CYP.tint(z, 'blue', 0.25) });
        RSZ.link(z, [180, y + 14], [210, y + 17], c.ink2);
      });
      if (dyn) f.kinds.forEach(k => {
        const y = vtY(k), hot = f.i !== undefined && f.items[f.i].k === k;
        MLZ.rr(z.g, 420, y, 220, 70, 8, { fill: hot ? CYP.tint(z, 'green', 0.3) : c.surf, stroke: c.cv, w: 1.3 });
        D.text(z.g, `vtable for ${k}`, 430, y + 18, { s: 11.5, b: true, c: c.ink });
        D.text(z.g, `size, align, drop`, 430, y + 36, { s: 10.5, mono: true, c: c.ink2 });
        D.text(z.g, `area -> ${k}::area`, 430, y + 54, { s: 10.5, mono: true, c: c.ink });
      });
      if (f.sum !== undefined) D.text(z.g, `total = ${+f.sum.toFixed(2)}`, 20, z.H - 62, { s: 13, b: true, mono: true, c: c.ink });
      if (f.end) { banner(z, z.H - 44, f.bad ? 'error[E0308]: one T, many types' : dyn ? 'Dynamic dispatch through vtables' : 'Static dispatch, no vtable', !f.bad); face(z, z.W - 40, z.H - 70, 13, f.bad ? 'sad' : 'happy'); }
    }
  });
})();

/* =====================================================================================================
   Abstractions 2.4  Lifetimes: the result of longest<'a> lives only as long as the shorter input
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { codePanel } = RSZ;
  const { banner, face } = CYP;
  function lifeSrc(p) {
    return p.inner
      ? ['fn main() {', '    let string1 = String::from("..."); ', '    let result;', '    {   let string2 = String::from("...");', '        result = longest(&string1, &string2);', p.late ? '        // nothing here' : '        println!("{result}");', '    }', p.late ? '    println!("{result}");' : '    // nothing here', '}']
      : ['fn main() {', '    let string1 = String::from("...");', '    let string2 = String::from("...");', '    let result;', '    result = longest(&string1, &string2);', p.late ? '    // nothing here' : '    println!("{result}");', '    // ...', p.late ? '    println!("{result}");' : '    // nothing here', '}'];
  }
  trace('rslife', {
    title: 'Where can the result of longest be used?',
    sub: 'fn longest&lt;\'a&gt;(x: &amp;\'a str, y: &amp;\'a str) -&gt; &amp;\'a str says the result lives no longer than the shorter of x and y. Choose where string2 is made and where the result is printed, then step through the bars the borrow checker draws.',
    W: 660, H: 400,
    params: [
      { k: 'inner', label: 'Make string2 inside an inner block', type: 'check', v: true },
      { k: 'late', label: 'Print the result after the inner block ends', type: 'check', v: false },
      { k: 'a', label: 'string1', type: 'text', v: 'long string is long' },
      { k: 'b', label: 'string2', type: 'text', v: 'xyz' }
    ],
    tips: [
      { t: 'The book example that compiles: the result is used inside the block.', set: { inner: true, late: false }, play: true },
      { t: 'Use the result after string2 is dropped: error E0597.', set: { inner: true, late: true }, play: true },
      { t: 'Even when string1 is longer, the checker does not look at values, only at lifetimes.', set: { inner: true, late: true, a: 'a very long text', b: 'hi' }, play: true },
      { t: 'Both strings in the outer scope: no problem.', set: { inner: false, late: true }, play: true }
    ],
    frames(p) {
      const src = lifeSrc(p), A = String(p.a), B = String(p.b), res = A.length >= B.length ? A : B;
      const s2end = p.inner ? 6 : src.length - 1, use = p.late ? 7 : 5;
      const fr = [{ l: 1, bars: { s1: [1, src.length - 1] }, say: `string1 owns "${RSZ.say(A)}". Its lifetime runs from here to the end of main.` }];
      fr.push({ l: p.inner ? 3 : 2, bars: { s1: [1, src.length - 1], s2: [p.inner ? 3 : 2, s2end] }, say: p.inner ? `Inside the block, string2 owns "${RSZ.say(B)}". It will be dropped at the closing brace on line 7.` : `string2 owns "${RSZ.say(B)}" in the outer scope, so it lives to the end of main too.` });
      fr.push({ l: 4, bars: { s1: [1, src.length - 1], s2: [p.inner ? 3 : 2, s2end], a: [4, Math.min(src.length - 1, s2end)] }, say: `longest is called. 'a becomes the overlap of both borrows: lines 5 to ${s2end + 1}. The compiler does not know which string will be returned, so the result must be safe for either.` });
      if (use > s2end) {
        fr.push({ l: use, bad: true, bars: { s1: [1, src.length - 1], s2: [3, s2end], a: [4, s2end], r: [4, use] }, say: 'error[E0597]: string2 does not live long enough. The result is used on line 8, outside \'a. If longest had returned string2, it would point at freed memory.' });
        fr.push({ l: use, bad: true, end: true, bars: { s1: [1, src.length - 1], s2: [3, s2end], a: [4, s2end], r: [4, use] }, say: `It does not matter that "${RSZ.say(res)}" is the longer one here. Lifetimes are checked from the signatures, never from the values at run time. Fix: move the println inside the block, or make string2 live longer.` });
        return fr;
      }
      fr.push({ l: use, bars: { s1: [1, src.length - 1], s2: [p.inner ? 3 : 2, s2end], a: [4, s2end], r: [4, use] }, say: `The result is used on line ${use + 1}, inside 'a. It prints: The longest string is ${RSZ.say(res)}` });
      fr.push({ l: use, end: true, bars: { s1: [1, src.length - 1], s2: [p.inner ? 3 : 2, s2end], a: [4, s2end], r: [4, use] }, say: 'It compiles. Every use of the result falls inside the lifetime that both inputs share.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, src = lifeSrc(z.p), lh = 19, top = 14;
      codePanel(z, 16, top, 380, src, f.l, { bad: f.bad ? f.l : -1, s: 11.5 });
      const cols = [['s1', 'string1', c.cv], ['s2', 'string2', c.purple || c.cv], ['a', "'a", c.orange], ['r', 'result used', f.bad ? c.red || c.orange : c.green || c.cv]];
      cols.forEach(([k, name, col], i) => {
        const x = 420 + i * 58;
        D.text(z.g, name, x + 10, top + 4, { a: 'center', s: 10.5, b: true, mono: true, c: c.ink2 });
        const b = f.bars[k]; if (!b) return;
        const y0 = top + 7 + b[0] * lh, y1 = top + 7 + (b[1] + 1) * lh;
        MLZ.rr(z.g, x + 2, y0 + 2, 16, y1 - y0 - 4, 6, { fill: col, stroke: c.ink2, w: 0.8 });
      });
      if (f.end) { banner(z, z.H - 44, f.bad ? 'error[E0597]: string2 does not live long enough' : 'Compiles: the result stays inside \'a', !f.bad); face(z, z.W - 40, z.H - 70, 13, f.bad ? 'sad' : 'happy'); }
    }
  });
})();

/* =====================================================================================================
   Abstractions 2.5  Closures: how a closure captures each variable decides Fn, FnMut or FnOnce
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { codePanel } = RSZ;
  const { banner, face } = CYP;
  const BODY = {
    read: { code: 'println!("{list:?}")', cap: '&list', tr: 'Fn', why: 'It only reads list, so it captures a shared reference.' },
    push: { code: 'list.push(7)', cap: '&mut list', tr: 'FnMut', why: 'It changes list, so it captures a mutable reference.' },
    drop: { code: 'drop(list)', cap: 'list (moved)', tr: 'FnOnce', why: 'It gives list away, so it must own it, and can run only once.' },
    len: { code: 'list.len()', cap: '&list', tr: 'Fn', why: 'len only needs to read.' }
  };
  trace('rsclos', {
    title: 'What does this closure capture?',
    sub: 'Pick what the closure body does with list, whether it is a move closure, and what main does with list afterwards. Step through to see the capture, the trait the closure gets, and whether main may still use list.',
    W: 660, H: 380,
    params: [
      { k: 'body', label: 'Closure body', type: 'select', v: 'push', opts: [['read', 'println!("{list:?}")  reads'], ['len', 'list.len()  reads'], ['push', 'list.push(7)  changes'], ['drop', 'drop(list)  consumes']] },
      { k: 'mv', label: 'Write move before the closure', type: 'check', v: false },
      { k: 'calls', label: 'How many times main calls it', type: 'range', v: 2, min: 1, max: 3 },
      { k: 'after', label: 'Print list after the calls', type: 'check', v: true }
    ],
    tips: [
      { t: 'A closure that changes list borrows it mutably until its last call.', set: { body: 'push', mv: false, calls: 2, after: true }, play: true },
      { t: 'move takes ownership: printing list later fails with E0382.', set: { body: 'read', mv: true, calls: 1, after: true }, play: true },
      { t: 'A closure that drops list can only be called once: E0382 on the second call.', set: { body: 'drop', mv: false, calls: 2, after: false }, play: true }
    ],
    frames(p) {
      const b = BODY[p.body], n = +p.calls, owns = p.mv || p.body === 'drop';
      const cap = owns ? 'list (moved)' : b.cap;
      const fr = [{ l: 0, say: 'let mut list = vec![1, 2, 3]; main owns the Vec.' }];
      fr.push({ l: 1, cap, tr: b.tr, say: `The closure is made. ${b.why}${p.mv && p.body !== 'drop' ? ' But move forces it to take ownership of list anyway, even though the body would not need it.' : ''} Capture: ${cap}. Trait: ${b.tr}.` });
      let lst = [1, 2, 3];
      for (let i = 0; i < n; i++) {
        if (p.body === 'drop' && i === 1) { fr.push({ l: 2 + i, cap, tr: b.tr, bad: true, end: true, say: 'error[E0382]: use of moved value: the closure. Its first call moved list out (into drop), so the closure itself was consumed. An FnOnce closure can be called only once.' }); return fr; }
        if (p.body === 'push') lst = lst.concat(7);
        fr.push({ l: 2 + i, cap, tr: b.tr, lst: p.body === 'drop' ? null : [...lst], say: `Call ${i + 1}: ${p.body === 'push' ? `list.push(7) runs, list is now [${lst.join(', ')}]` : p.body === 'drop' ? 'drop(list) frees the Vec' : p.body === 'len' ? `list.len() gives ${lst.length}` : `prints [${lst.join(', ')}]`}.` });
      }
      if (p.after) {
        if (owns) { fr.push({ l: 5, cap, tr: b.tr, bad: true, end: true, say: 'error[E0382]: borrow of moved value: list. The closure took ownership, so main no longer has list.' }); return fr; }
        fr.push({ l: 5, cap, tr: b.tr, lst: [...lst], say: `The closure’s borrow ended at its last call, so main can use list again: [${lst.join(', ')}].` });
      }
      fr.push({ l: 6, cap, tr: b.tr, end: true, lst: owns ? null : [...lst], say: `It compiles. The closure is ${b.tr}${b.tr === 'Fn' ? ', which also counts as FnMut and FnOnce' : b.tr === 'FnMut' ? ', which also counts as FnOnce' : ''}.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, p = z.p, b = BODY[p.body], n = +p.calls;
      const src = ['let mut list = vec![1, 2, 3];', `let ${p.body === 'push' ? 'mut ' : ''}f = ${p.mv ? 'move ' : ''}|| ${b.code};`, ...[0, 1, 2].map(i => i < n ? 'f();' : ''), p.after ? 'println!("{list:?}");' : '', '// end of main'];
      codePanel(z, 16, 14, 330, src, f.l, { bad: f.bad ? f.l : -1 });
      if (f.cap) {
        MLZ.box(z, 370, 24, 270, 34, `captures: ${f.cap}`, { mono: true, fill: CYP.tint(z, 'purple', 0.2) });
        ['Fn', 'FnMut', 'FnOnce'].forEach((t, i) => {
          const has = ['Fn', 'FnMut', 'FnOnce'].indexOf(f.tr) <= i;
          MLZ.box(z, 370 + i * 92, 72, 84, 30, t, { b: true, mono: true, fill: t === f.tr ? CYP.tint(z, 'green', 0.45) : has ? CYP.tint(z, 'green', 0.15) : c.surf });
        });
        D.text(z.g, 'Fn can be used where FnMut or FnOnce is asked for', 370, 120, { s: 10.5, c: c.ink2 });
      }
      if (f.lst !== undefined) MLZ.box(z, 370, 140, 270, 34, f.lst ? `list = [${f.lst.join(', ')}]` : 'list was moved', { mono: true, fill: f.lst ? c.surf : CYP.tint(z, 'orange', 0.25) });
      if (f.end) { banner(z, z.H - 44, f.bad ? 'error[E0382]: use of moved value' : 'Compiles', !f.bad); face(z, z.W - 40, z.H - 70, 13, f.bad ? 'sad' : 'happy'); }
    }
  });
})();

/* =====================================================================================================
   Abstractions 2.6  Iterators are lazy: each item is pulled through the whole chain, one at a time
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, face } = CYP;
  const FILT = { even: ['|x| x % 2 == 0', x => x % 2 === 0], big: ['|x| x > 3', x => x > 3], all: ['|_| true', () => true] };
  const MAP = { sq: ['|x| x * x', x => x * x], plus: ['|x| x + 10', x => x + 10], same: ['|x| x', x => x] };
  trace('rsiter', {
    title: 'An iterator chain, one item at a time',
    sub: 'v.iter().filter(..).map(..).take(n).collect() does nothing until collect asks for items. Step through to see collect pull each item through filter and map, and take stop the whole chain early.',
    W: 660, H: 380,
    params: [
      { k: 'v', label: 'Numbers in v', type: 'text', v: '1, 2, 3, 4, 5, 6, 7, 8' },
      { k: 'f', label: 'filter', type: 'select', v: 'even', opts: Object.keys(FILT).map(k => [k, FILT[k][0]]) },
      { k: 'm', label: 'map', type: 'select', v: 'sq', opts: Object.keys(MAP).map(k => [k, MAP[k][0]]) },
      { k: 'n', label: 'take(n)', type: 'range', v: 2, min: 1, max: 8 }
    ],
    tips: [
      { t: 'take(2) stops after the second result: 5 to 8 are never even looked at.', set: { v: '1, 2, 3, 4, 5, 6, 7, 8', f: 'even', m: 'sq', n: 2 }, play: true },
      { t: 'When take asks for more than exist, the chain runs to the end.', set: { f: 'big', m: 'plus', n: 8 }, play: true }
    ],
    frames(p) {
      const v = String(p.v).split(/[ ,]+/).filter(Boolean).slice(0, 10).map(Number);
      if (!v.length || v.some(x => !Number.isInteger(x))) throw new Error('Type whole numbers separated by commas.');
      const f = FILT[p.f][1], m = MAP[p.m][1], n = +p.n, out = [];
      const fr = [{ out: [], st: {}, say: 'Building the chain allocates nothing and runs nothing. Iterator adapters are lazy.' }];
      let i = 0;
      for (; i < v.length && out.length < n; i++) {
        const x = v[i];
        fr.push({ i, x, out: [...out], st: { iter: x }, say: `collect asks take, take asks map, map asks filter, filter asks iter. iter hands over ${x}.` });
        if (!f(x)) { fr.push({ i, x, out: [...out], st: { iter: x, filter: 'no' }, say: `filter tests ${x}: false. It drops ${x} and asks iter for the next one.` }); continue; }
        const y = m(x); out.push(y);
        fr.push({ i, x, out: [...out], st: { iter: x, filter: 'yes', map: y, take: out.length }, say: `filter passes ${x}, map turns it into ${y}, take counts ${out.length} of ${n}, and collect pushes ${y}.` });
      }
      const skipped = v.length - i;
      fr.push({ i: v.length, out, st: {}, end: true, skipped, say: out.length >= n && skipped ? `take reached ${n}, so it returns None without asking for more. ${skipped} number${skipped > 1 ? 's were' : ' was'} never touched. Result: [${out.join(', ')}].` : `iter ran out, so every stage returns None. Result: [${out.join(', ')}].` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, v = String(z.p.v).split(/[ ,]+/).filter(Boolean).slice(0, 10).map(Number);
      v.forEach((x, k) => MLZ.box(z, 20 + k * 52, 22, 44, 30, String(x), { mono: true, fill: k === f.i ? CYP.tint(z, 'yellow', 0.5) : f.i !== undefined && k < f.i ? c.bg : c.surf }));
      const stages = [['iter', 'iter()'], ['filter', FILT[z.p.f][0]], ['map', MAP[z.p.m][0]], ['take', `take(${z.p.n})`]];
      stages.forEach(([k, lab], j) => {
        const x = 20 + j * 158, y = 100, val = f.st[k];
        MLZ.box(z, x, y, 140, 34, lab, { mono: true, b: true, fill: val === 'no' ? CYP.tint(z, 'red', 0.3) : val !== undefined ? CYP.tint(z, 'green', 0.3) : c.surf });
        if (val !== undefined) D.text(z.g, val === 'no' ? 'dropped' : val === 'yes' ? 'passed' : k === 'take' ? `${val} of ${z.p.n}` : String(val), x + 70, y + 54, { a: 'center', s: 12, b: true, mono: true, c: c.ink });
        if (j < 3) D.arrow(z.g, x + 142, y + 17, x + 156, y + 17, c.ink2, 1.5);
      });
      D.text(z.g, 'collect() into a Vec', 20, 196, { s: 12, b: true, c: c.ink2 });
      (f.out || []).forEach((y, k) => MLZ.box(z, 20 + k * 60, 206, 52, 30, String(y), { mono: true, fill: CYP.tint(z, 'green', 0.3) }));
      if (f.end) { banner(z, z.H - 44, f.skipped ? `Stopped early, ${f.skipped} never read` : 'Ran to the end', true); face(z, z.W - 40, z.H - 70, 13, 'happy'); }
    }
  });
})();

/* =====================================================================================================
   Abstractions 2.7  cargo test: each #[test] runs, a failed assert_eq! shows left and right
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { codePanel } = RSZ;
  const { banner, face } = CYP;
  const evalBody = (body, a) => {
    if (!/^[a\d\s+\-*/%()]+$/.test(body)) throw new Error('Keep the body to a, numbers and + - * / %, for example a + 2');
    const v = Function('a', `return Math.trunc(${body})`)(a);
    if (!Number.isFinite(v)) throw new Error('That body divides by zero for one of the tests.');
    return v;
  };
  trace('rstest', {
    title: 'Running cargo test',
    sub: 'Write the body of add_two and the tests, as add_two(input) == expected. Step through to watch cargo test run each test, print ok or FAILED, show left and right for a failed assert_eq!, and give the summary line.',
    W: 660, H: 400,
    params: [
      { k: 'body', label: 'Body of fn add_two(a: i64) -> i64', type: 'text', v: 'a + 2' },
      { k: 'tests', label: 'Tests (one per line)', type: 'area', v: 'add_two(2) == 4\nadd_two(0) == 2\nadd_two(-2) == 0' },
      { k: 'filter', label: 'Name filter (cargo test NAME), blank runs all', type: 'text', v: '' }
    ],
    tips: [
      { t: 'All three pass.', set: { body: 'a + 2', filter: '' }, play: true },
      { t: 'Bring in the book’s bug, a + 3, and read the failure.', set: { body: 'a + 3', filter: '' }, play: true },
      { t: 'Run only the tests whose name contains "zero".', set: { body: 'a + 2', filter: 'zero' }, play: true }
    ],
    frames(p) {
      const names = ['two', 'zero', 'negative', 'big', 'five', 'six'];
      const tests = String(p.tests).split('\n').map(s => s.trim()).filter(Boolean).slice(0, 6).map((s, i) => {
        const m = s.match(/^add_two\((-?\d+)\)\s*==\s*(-?\d+)$/);
        if (!m) throw new Error(`Test ${i + 1}: write it as add_two(2) == 4`);
        return { name: `tests::adds_${names[i]}`, a: +m[1], want: +m[2] };
      });
      if (!tests.length) throw new Error('Write at least one test.');
      const flt = String(p.filter).trim(), run = tests.filter(t => !flt || t.name.includes(flt)), skip = tests.length - run.length;
      const lines = [`running ${run.length} test${run.length === 1 ? '' : 's'}`], fails = [];
      const fr = [{ lines: [...lines], say: `cargo test compiles the crate with the test harness and finds ${tests.length} functions marked #[test]. ${skip ? `${skip} do not match the filter "${flt}" and are skipped.` : 'All of them will run, each on its own thread.'}` }];
      run.forEach(t => {
        const got = evalBody(String(p.body), t.a), ok = got === t.want;
        lines.push(`test ${t.name} ... ${ok ? 'ok' : 'FAILED'}`);
        if (!ok) fails.push({ t, got });
        fr.push({ lines: [...lines], cur: t.name, bad: !ok, say: ok ? `${t.name}: add_two(${t.a}) gives ${got}, equal to ${t.want}. The test function returns normally, so it passes.` : `${t.name}: add_two(${t.a}) gives ${got}, not ${t.want}. assert_eq! panics, and a panicking test fails. Other tests still run.` });
      });
      fails.forEach(({ t, got }) => { lines.push('', `---- ${t.name} stdout ----`, 'assertion `left == right` failed', `  left: ${got}`, ` right: ${t.want}`); });
      if (fails.length) fr.push({ lines: [...lines], bad: true, say: 'After all tests finish, cargo prints the captured output of each failure: left is the value you computed, right is what you expected.' });
      lines.push('', `test result: ${fails.length ? 'FAILED' : 'ok'}. ${run.length - fails.length} passed; ${fails.length} failed;`, `    0 ignored; 0 measured; ${skip} filtered out`);
      fr.push({ lines: [...lines], end: true, bad: fails.length > 0, say: fails.length ? `${fails.length} failed, so cargo test exits with an error code and CI marks the build red.` : `Every test passed${skip ? `, ${skip} filtered out` : ''}. The exit code is 0, so CI marks the build green.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      codePanel(z, 16, 14, 280, ['pub fn add_two(a: i64) -> i64 {', `    ${z.p.body}`, '}', '', '#[test]', 'fn adds_two() {', '    assert_eq!(add_two(2), 4);', '}'], -1, { s: 11.5 });
      const x = 312, w = z.W - x - 16, lh = 15, maxL = Math.floor((z.H - 70) / lh), show = f.lines.slice(-maxL);
      MLZ.rr(z.g, x, 14, w, show.length * lh + 16, 8, { fill: '#111827', stroke: c.line, w: 1 });
      show.forEach((t, i) => {
        const col = /FAILED|failed$/.test(t) ? '#f87171' : /\.\.\. ok|result: ok/.test(t) ? '#4ade80' : /left|right/.test(t) ? '#fbbf24' : '#e5e7eb';
        D.text(z.g, t, x + 10, 30 + i * lh, { s: MLZ.fit(z.g, t, w - 20, 11, { mono: true }), mono: true, c: col });
      });
      if (f.end) { banner(z, z.H - 44, f.bad ? 'test result: FAILED' : 'test result: ok', !f.bad); face(z, z.W - 40, z.H - 70, 13, f.bad ? 'sad' : 'happy'); }
    }
  });
})();

/* =====================================================================================================
   Abstractions 2.8  Destructuring patterns: which arm catches each point of the plane
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { codePanel } = RSZ;
  const { banner, face } = CYP;
  const COLS = ['blue', 'green', 'purple', 'orange', 'yellow', 'red'];
  function field(s, i) {
    s = s.trim(); let r;
    if (s === '_' ) return { any: true };
    if (/^[a-z_][a-z0-9_]*$/.test(s)) return { any: true, bind: s };
    if ((r = s.match(/^([a-z_][a-z0-9_]*)\s*@\s*(-?\d+)\s*\.\.=\s*(-?\d+)$/))) return { lo: +r[2], hi: +r[3], bind: r[1] };
    if ((r = s.match(/^(-?\d+)\s*\.\.=\s*(-?\d+)$/))) return { lo: +r[1], hi: +r[2] };
    if (/^-?\d+$/.test(s)) return { lo: +s, hi: +s };
    throw new Error(`Arm ${i + 1}: "${s}" is not a field pattern here. Use a number, a range like 1..=5, a name, n @ 1..=5 or _.`);
  }
  function arm(line, i) {
    const m = line.match(/^Point\s*\{\s*(.*?)\s*\}\s*(?:if\s+(.+?))?\s*=>\s*(.+)$/) || line.match(/^(_)\s*()=>\s*(.+)$/);
    if (!m) throw new Error(`Arm ${i + 1}: write it like Point { x: 0, y } => "on the y axis"`);
    let fx = { any: true }, fy = { any: true };
    if (m[1] !== '_' && m[1] !== '..') {
      m[1].split(',').map(s => s.trim()).filter(Boolean).forEach(part => {
        if (part === '..') return;
        const kv = part.split(':').map(s => s.trim());
        const name = kv[0], pat = kv.length > 1 ? field(kv[1], i) : { any: true, bind: name };
        if (name === 'x') fx = pat; else if (name === 'y') fy = pat; else throw new Error(`Arm ${i + 1}: Point only has fields x and y.`);
      });
    }
    let g = null;
    if (m[2]) {
      const r = m[2].match(/^([a-z_]\w*)\s*(==|!=|<|>|<=|>=)\s*([a-z_]\w*|-?\d+)$/);
      if (!r) throw new Error(`Arm ${i + 1}: keep the guard simple, like x == y or x > 0.`);
      g = r.slice(1);
    }
    return { fx, fy, g, res: m[3].trim(), text: line.trim() };
  }
  const fits = (f, v) => f.any || (v >= f.lo && v <= f.hi);
  function test(a, x, y) {
    if (!fits(a.fx, x) || !fits(a.fy, y)) return false;
    if (!a.g) return true;
    const env = {}; if (a.fx.bind) env[a.fx.bind] = x; if (a.fy.bind) env[a.fy.bind] = y;
    const val = t => /^-?\d+$/.test(t) ? +t : env[t];
    const L = val(a.g[0]), R = val(a.g[2]);
    if (L === undefined || R === undefined) throw new Error(`The guard uses a name that the pattern does not bind.`);
    return { '==': L === R, '!=': L !== R, '<': L < R, '>': L > R, '<=': L <= R, '>=': L >= R }[a.g[1]];
  }
  trace('rspat', {
    title: 'Which arm catches each point?',
    sub: 'A match on a Point { x, y } with fields from -5 to 5. Edit the arms and pick a point. Step through to see the arms tried in order, which names get bound, and a map of which arm catches every point.',
    W: 660, H: 400,
    params: [
      { k: 'x', label: 'x', type: 'range', v: 3, min: -5, max: 5 },
      { k: 'y', label: 'y', type: 'range', v: 3, min: -5, max: 5 },
      { k: 'src', label: 'Arms', type: 'area', v: 'Point { x: 0, y: 0 } => "origin"\nPoint { x: 0, y } => "on the y axis"\nPoint { x, y: 0 } => "on the x axis"\nPoint { x, y } if x == y => "on the diagonal"\nPoint { x: n @ 1..=5, .. } => "right half"\n_ => "somewhere else"' }
    ],
    tips: [
      { t: '(3, 3) lands on the diagonal guard.', set: { x: 3, y: 3 }, play: true },
      { t: '(0, 4) is caught by the y axis arm, and y is bound to 4.', set: { x: 0, y: 4 }, play: true },
      { t: '(2, -1) reaches n @ 1..=5, which binds n = 2.', set: { x: 2, y: -1 }, play: true }
    ],
    frames(p) {
      const arms = String(p.src).split('\n').map(s => s.trim()).filter(Boolean).slice(0, 6).map(arm);
      const x = +p.x, y = +p.y;
      /* x and y are i32, so the check also tries values far outside the picture */
      const pts = [-2147483648, -1000, -6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6, 1000, 2147483647];
      let cov = true; for (const a of pts) { if (!cov) break; for (const b of pts) if (!arms.some(r => !r.g && fits(r.fx, a) && fits(r.fy, b))) { cov = false; break; } }
      const fr = [{ l: -1, arms, say: cov ? `let p = Point { x: ${x}, y: ${y} }; then match p. The map shows which arm would catch every point.` : 'error[E0004]: non-exhaustive patterns. Some points have no arm without a guard. Add a final _ arm.' }];
      if (!cov) { fr[0].bad = true; fr[0].end = true; return fr; }
      for (let i = 0; i < arms.length; i++) {
        const a = arms[i], hit = test(a, x, y);
        const binds = [a.fx.bind && `${a.fx.bind} = ${x}`, a.fy.bind && `${a.fy.bind} = ${y}`].filter(Boolean);
        if (hit) { fr.push({ l: i, arms, hit: true, say: `Arm ${i + 1} matches.${binds.length ? ' It binds ' + binds.join(' and ') + '.' : ' It binds no names.'}${a.g ? ` The guard ${a.g.join(' ')} is true.` : ''}` }); fr.push({ l: i, arms, hit: true, end: true, res: a.res, say: `The match gives ${a.res}.` }); return fr; }
        fr.push({ l: i, arms, say: `Arm ${i + 1} does not match (${x}, ${y})${a.g && fits(a.fx, x) && fits(a.fy, y) ? `: the shape fits but the guard ${a.g.join(' ')} is false` : ''}.` });
      }
      return fr;
    },
    paint(z, f) {
      const c = z.col, src = [`match p {   // Point { x: ${z.p.x}, y: ${z.p.y} }`, ...f.arms.map(a => '    ' + a.text + ','), '}'];
      codePanel(z, 16, 12, 400, src, f.l >= 0 ? f.l + 1 : -1, { s: 10.5 });
      const cx = 540, cy = 150, s = 18;
      for (let a = -5; a <= 5; a++) for (let b = -5; b <= 5; b++) {
        let k = -1; try { k = f.arms.findIndex(r => test(r, a, b)); } catch (e) { k = -1; }
        z.g.fillStyle = k < 0 ? CYP.tint(z, 'red', 0.5) : CYP.tint(z, COLS[k], 0.4);
        z.g.fillRect(cx + a * s - s / 2 + 1, cy - b * s - s / 2 + 1, s - 2, s - 2);
      }
      z.g.strokeStyle = c.ink; z.g.lineWidth = 2.2; z.g.strokeRect(cx + z.p.x * s - s / 2, cy - z.p.y * s - s / 2, s, s);
      D.text(z.g, 'x', cx + 5.5 * s + 4, cy + 4, { s: 11, b: true, c: c.ink2 }); D.text(z.g, 'y', cx - 4, cy - 5.5 * s - 4, { s: 11, b: true, c: c.ink2 });
      f.arms.forEach((a, i) => { z.g.fillStyle = CYP.tint(z, COLS[i], 0.6); z.g.fillRect(16 + i * 66, 262, 12, 12); D.text(z.g, `arm ${i + 1}`, 32 + i * 66, 272, { s: 10.5, c: c.ink2 }); });
      if (f.res) MLZ.box(z, 16, 290, 400, 34, `result: ${f.res}`, { b: true, mono: true, fill: CYP.tint(z, 'green', 0.25) });
      if (f.end) { banner(z, z.H - 44, f.bad ? 'error[E0004]: non-exhaustive patterns' : 'Matched arm ' + (f.l + 1), !f.bad); face(z, z.W - 40, z.H - 70, 13, f.bad ? 'sad' : 'happy'); }
    }
  });
})();

/* =====================================================================================================
   Memory 3.1  Rc and Weak: counting owners, and freeing when the strong count reaches zero
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { codePanel } = RSZ;
  const { banner, face } = CYP;
  trace('rsrc', {
    title: 'Counting owners with Rc',
    sub: 'Write lines that make, clone and drop Rc pointers to one shared value. Step through to see strong_count and weak_count change, and the value freed when the last strong owner goes. A Weak pointer does not keep it alive.',
    W: 660, H: 400,
    params: [{ k: 'src', label: 'Lines: let a = Rc::new, let b = Rc::clone(&a), let w = Rc::downgrade(&a), drop(b), w.upgrade()', type: 'area', v: 'let a = Rc::new\nlet b = Rc::clone(&a)\nlet c = Rc::clone(&a)\ndrop(b)\nlet w = Rc::downgrade(&a)\ndrop(a)\ndrop(c)\nw.upgrade()' }],
    tips: [
      { t: 'Three owners, then they leave one by one. The Weak cannot keep the value alive.', play: true },
      { t: 'upgrade while an owner is alive gives Some.', set: { src: 'let a = Rc::new\nlet w = Rc::downgrade(&a)\nw.upgrade()\ndrop(a)\nw.upgrade()' }, play: true }
    ],
    frames(p) {
      const lines = String(p.src).split('\n').map(s => s.trim()).filter(Boolean).slice(0, 10);
      const strong = new Set(), weak = new Set(); let alive = false, made = false, freed = false;
      const fr = [{ l: -1, strong: [], weak: [], alive, say: 'Rc stands for reference counted. The value lives on the heap next to two counters: strong and weak.' }];
      for (let i = 0; i < lines.length; i++) {
        const s = lines[i]; let m, say;
        const err = t => { fr.push({ l: i, strong: [...strong], weak: [...weak], alive, bad: true, end: true, say: t }); return fr; };
        if ((m = s.match(/^let\s+(\w+)\s*=\s*Rc::new/))) { if (made) return err(`Line ${i + 1}: this animation follows one shared value. Use Rc::clone(&...) for more owners.`); made = alive = true; strong.add(m[1]); say = `${m[1]} = Rc::new(...) puts the value on the heap. strong_count = 1, weak_count = 0.`; }
        else if ((m = s.match(/^let\s+(\w+)\s*=\s*Rc::clone\(&(\w+)\)/))) { if (!strong.has(m[2])) return err(`error[E0382] or E0425: ${m[2]} is not a live Rc owner here.`); strong.add(m[1]); say = `Rc::clone(&${m[2]}) copies only the pointer and adds 1: strong_count = ${strong.size}. The data is not copied.`; }
        else if ((m = s.match(/^let\s+(\w+)\s*=\s*Rc::downgrade\(&(\w+)\)/))) { if (!strong.has(m[2])) return err(`${m[2]} is not a live Rc owner here.`); weak.add(m[1]); say = `Rc::downgrade makes a Weak pointer: weak_count = ${weak.size}. strong_count stays ${strong.size}, so it does not keep the value alive.`; }
        else if ((m = s.match(/^drop\((\w+)\)/))) {
          if (strong.has(m[1])) { strong.delete(m[1]); if (!strong.size) { alive = false; freed = true; say = `drop(${m[1]}): strong_count reaches 0, so the value itself is dropped and its memory freed${weak.size ? '. The counters stay until the Weak pointers are gone too' : ''}.`; } else say = `drop(${m[1]}) subtracts 1: strong_count = ${strong.size}. Others still own it, so nothing is freed.`; }
          else if (weak.has(m[1])) { weak.delete(m[1]); say = `drop(${m[1]}) removes a Weak: weak_count = ${weak.size}.`; }
          else return err(`error[E0382]: use of moved value: ${m[1]} was already dropped, or never made.`);
        } else if ((m = s.match(/^(\w+)\.upgrade\(\)/))) { if (!weak.has(m[1])) return err(`${m[1]} is not a Weak pointer here.`); say = alive ? `${m[1]}.upgrade() returns Some(Rc), a new strong owner for as long as you hold it. The value is still alive.` : `${m[1]}.upgrade() returns None. The value was freed, and Weak can tell, so there is no dangling pointer.`; }
        else return err(`Line ${i + 1}: use let a = Rc::new, let b = Rc::clone(&a), let w = Rc::downgrade(&a), drop(b) or w.upgrade()`);
        fr.push({ l: i, strong: [...strong], weak: [...weak], alive, freed, say });
      }
      fr.push({ l: -1, strong: [...strong], weak: [...weak], alive, freed, end: true, say: alive ? `At the end of main the remaining ${strong.size} owner${strong.size > 1 ? 's go' : ' goes'} out of scope, the count reaches 0 and the value is freed exactly once.` : 'The value was freed exactly once, when its last strong owner left. No garbage collector was needed.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, lines = String(z.p.src).split('\n').map(s => s.trim()).filter(Boolean).slice(0, 10);
      codePanel(z, 16, 12, 250, lines, f.l, { bad: f.bad ? f.l : -1, s: 11 });
      D.text(z.g, 'Stack', 290, 26, { s: 12, b: true, c: c.ink2 }); D.text(z.g, 'Heap', 470, 26, { s: 12, b: true, c: c.ink2 });
      const hx = 470, hy = 120;
      MLZ.rr(z.g, hx, hy, 170, 100, 10, { fill: f.alive ? CYP.tint(z, 'blue', 0.18) : c.bg, stroke: f.alive ? c.cv : c.line, w: 1.4, dash: f.alive ? undefined : [4, 3] });
      D.text(z.g, `strong = ${f.strong.length}`, hx + 12, hy + 24, { s: 12.5, b: true, mono: true, c: c.ink });
      D.text(z.g, `weak = ${f.weak.length}`, hx + 12, hy + 46, { s: 12.5, b: true, mono: true, c: c.ink });
      D.text(z.g, f.alive ? 'value: "shared"' : (f.freed ? 'value: freed' : 'value: not made yet'), hx + 12, hy + 76, { s: 12, mono: true, c: f.alive ? c.ink : c.ink2 });
      [...f.strong.map(n => [n, 'strong']), ...f.weak.map(n => [n, 'weak'])].forEach(([n, k], i) => {
        const y = 40 + i * 38;
        RSZ.slot(z, 290, y, 130, n, k === 'strong' ? 'Rc' : 'Weak', k === 'strong' ? 'borrow' : 'moved');
        RSZ.link(z, [420, y + 15], [hx, hy + 30 + (i % 3) * 20], k === 'strong' ? c.cv : c.line, k === 'weak' ? [4, 3] : undefined);
      });
      if (f.end) { banner(z, z.H - 44, f.bad ? 'Not allowed' : f.alive ? 'Freed at the end of main' : 'Freed exactly once', !f.bad); face(z, z.W - 40, z.H - 70, 13, f.bad ? 'sad' : 'happy'); }
    }
  });
})();

/* =====================================================================================================
   Memory 3.2  Channels: several producer threads, one receiver, and the loop that ends when all senders drop
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, face } = CYP;
  const NAMES = ['A', 'B', 'C'];
  trace('rschan', {
    title: 'Messages through a channel',
    sub: 'Each producer thread owns a clone of tx and sends its messages, then ends, which drops its tx. The receiver loops over rx. Change the counts and the run number: the operating system picks a different order each run, but nothing is lost, and the loop ends only when every tx is gone.',
    W: 660, H: 400,
    params: [
      { k: 'threads', label: 'Producer threads', type: 'range', v: 2, min: 1, max: 3 },
      { k: 'msgs', label: 'Messages per thread', type: 'range', v: 3, min: 1, max: 4 },
      { k: 'seed', label: 'Run number (a different schedule each run)', type: 'range', v: 1, min: 1, max: 9 }
    ],
    tips: [
      { t: 'Two threads, three messages each.', set: { threads: 2, msgs: 3, seed: 1 }, play: true },
      { t: 'Same program, another run: a different order, the same messages.', set: { threads: 2, msgs: 3, seed: 4 }, play: true },
      { t: 'Three threads: the loop ends only after the last sender is dropped.', set: { threads: 3, msgs: 2, seed: 7 }, play: true }
    ],
    frames(p) {
      const T = +p.threads, M = +p.msgs; let seed = +p.seed * 7919;
      const rnd = () => { seed = (seed * 1103515245 + 12345) % 2147483648; return seed / 2147483648; };
      const sent = new Array(T).fill(0), done = new Array(T).fill(false), q = [], got = [];
      const snap = extra => ({ sent: [...sent], done: [...done], q: [...q], got: [...got], ...extra });
      const fr = [snap({ say: `let (tx, rx) = mpsc::channel(); then ${T} thread${T > 1 ? 's' : ''} start, each with tx.clone() moved in. The original tx is dropped in main, so only the threads hold senders.` })];
      let guard = 0;
      while (guard++ < 200) {
        const live = [...Array(T).keys()].filter(i => !done[i]);
        const canRecv = q.length > 0;
        if (!live.length && !canRecv) break;
        if (canRecv && (!live.length || rnd() < 0.4)) { const m = q.shift(); got.push(m); fr.push(snap({ hot: 'rx', say: `main: rx gives "${m}". It prints it. recv waits whenever the queue is empty, it never busy loops.` })); continue; }
        const i = live[Math.floor(rnd() * live.length)];
        if (sent[i] < M) { sent[i]++; const m = `${NAMES[i]}${sent[i]}`; q.push(m); fr.push(snap({ hot: i, say: `thread ${NAMES[i]}: tx.send("${m}"). The String moves into the channel, so thread ${NAMES[i]} cannot touch it any more.` })); }
        else { done[i] = true; fr.push(snap({ hot: i, say: `thread ${NAMES[i]} finishes. Its tx is dropped. ${done.filter(Boolean).length} of ${T} senders gone.` })); }
      }
      fr.push(snap({ end: true, say: `Every sender is gone and the queue is empty, so the for loop over rx ends. ${got.length} messages arrived in this order: ${got.join(', ')}. Each thread’s own messages stay in the order it sent them.` }));
      return fr;
    },
    paint(z, f) {
      const c = z.col, T = f.sent.length, M = +z.p.msgs;
      for (let i = 0; i < T; i++) {
        const y = 30 + i * 86, hot = f.hot === i;
        MLZ.rr(z.g, 16, y, 170, 70, 8, { fill: f.done[i] ? c.bg : hot ? CYP.tint(z, 'yellow', 0.4) : c.surf, stroke: c.ink2, w: 1.1, dash: f.done[i] ? [4, 3] : undefined });
        D.text(z.g, `thread ${NAMES[i]}`, 28, y + 20, { s: 12.5, b: true, c: c.ink });
        D.text(z.g, f.done[i] ? 'finished, tx dropped' : `sent ${f.sent[i]} of ${M}`, 28, y + 42, { s: 11.5, mono: true, c: c.ink2 });
        D.arrow(z.g, 190, y + 35, 226, 190, f.done[i] ? c.line : c.cv, 1.4);
      }
      MLZ.rr(z.g, 230, 168, 260, 44, 8, { fill: CYP.tint(z, 'blue', 0.12), stroke: c.cv, w: 1.3 });
      D.text(z.g, 'channel queue', 236, 160, { s: 11, b: true, c: c.ink2 });
      f.q.slice(0, 7).forEach((m, k) => MLZ.box(z, 238 + k * 36, 176, 32, 28, m, { mono: true, fill: CYP.tint(z, 'green', 0.3) }));
      D.arrow(z.g, 492, 190, 512, 190, c.cv, 1.6);
      MLZ.rr(z.g, 514, 30, 130, 300, 8, { fill: f.hot === 'rx' ? CYP.tint(z, 'yellow', 0.3) : c.surf, stroke: c.ink2, w: 1.1 });
      D.text(z.g, 'main: for m in rx', 522, 50, { s: 11, b: true, mono: true, c: c.ink });
      f.got.slice(-12).forEach((m, k) => D.text(z.g, `got ${m}`, 524, 74 + k * 20, { s: 11.5, mono: true, c: c.ink }));
      if (f.end) { banner(z, z.H - 44, `${f.got.length} messages, none lost, loop ended`, true); face(z, z.W - 40, z.H - 70, 13, 'happy'); }
    }
  });
})();

/* =====================================================================================================
   Memory 3.3  Shared counter: no lock (what C allows), Mutex, or atomic fetch_add
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, face } = CYP;
  const NAMES = ['A', 'B', 'C'];
  trace('rsmutex', {
    title: 'Two threads, one counter',
    sub: 'Each thread adds 1 to a shared counter several times. An add is really three steps: read, add, write. Pick a mode and a run number. Without a lock, updates can be lost. With a Mutex or an atomic, the total is always right. Safe Rust will not even compile the first mode.',
    W: 660, H: 380,
    params: [
      { k: 'mode', label: 'How the counter is shared', type: 'select', v: 'race', opts: [['race', 'No lock (C style, Rust refuses)'], ['mutex', 'Arc of Mutex'], ['atomic', 'AtomicUsize fetch_add']] },
      { k: 'threads', label: 'Threads', type: 'range', v: 2, min: 2, max: 3 },
      { k: 'adds', label: 'Adds per thread', type: 'range', v: 2, min: 1, max: 3 },
      { k: 'seed', label: 'Run number (a different schedule each run)', type: 'range', v: 1, min: 1, max: 9 }
    ],
    tips: [
      { t: 'No lock: watch two threads read the same old value.', set: { mode: 'race', threads: 2, adds: 2, seed: 1 }, play: true },
      { t: 'Same schedule with a Mutex: the second thread waits.', set: { mode: 'mutex', threads: 2, adds: 2, seed: 1 }, play: true },
      { t: 'Atomic: one indivisible step, no waiting.', set: { mode: 'atomic', threads: 3, adds: 2, seed: 3 }, play: true }
    ],
    frames(p) {
      const T = +p.threads, A = +p.adds, mode = p.mode; let seed = +p.seed * 7919;
      const rnd = () => { seed = (seed * 1103515245 + 12345) % 2147483648; return seed / 2147483648; };
      let counter = 0, owner = -1;
      const st = [...Array(T)].map(() => ({ done: 0, phase: 0, reg: null, wait: false }));
      const snap = extra => ({ counter, owner, st: st.map(s => ({ ...s })), ...extra });
      const fr = [snap({ say: `counter starts at 0. ${T} threads will each add 1, ${A} time${A > 1 ? 's' : ''}. The right answer is ${T * A}.` })];
      let guard = 0;
      while (guard++ < 300) {
        const live = [...Array(T).keys()].filter(i => st[i].done < A);
        if (!live.length) break;
        const i = live[Math.floor(rnd() * live.length)], s = st[i], n = NAMES[i];
        st.forEach(x => { x.wait = false; });
        if (mode === 'atomic') {
          const old = counter; counter++; s.done++;
          fr.push(snap({ hot: i, say: `thread ${n}: fetch_add(1) reads ${old} and writes ${counter} in one indivisible step. Nobody can slip in between.` }));
          continue;
        }
        if (mode === 'mutex' && s.phase === 0 && owner !== -1 && owner !== i) {
          s.wait = true;
          fr.push(snap({ hot: i, say: `thread ${n}: lock() but thread ${NAMES[owner]} holds the key, so ${n} waits.` }));
          continue;
        }
        if (s.phase === 0) {
          if (mode === 'mutex') owner = i;
          s.reg = counter; s.phase = 1;
          fr.push(snap({ hot: i, say: `thread ${n}: ${mode === 'mutex' ? 'takes the lock, then ' : ''}reads counter = ${counter} into its own register.` }));
        } else if (s.phase === 1) {
          s.reg++; s.phase = 2;
          fr.push(snap({ hot: i, say: `thread ${n}: adds 1 in its register, now ${s.reg}. The counter in memory is still ${counter}.` }));
        } else {
          const lost = s.reg <= counter;
          counter = s.reg; s.phase = 0; s.done++; s.reg = null;
          if (mode === 'mutex') owner = -1;
          fr.push(snap({ hot: i, bad: lost, say: `thread ${n}: writes ${counter}${mode === 'mutex' ? ' and drops the guard, releasing the lock' : ''}.${lost ? ' Another thread had already written this value, so one update is lost.' : ''}` }));
        }
      }
      const ok = counter === T * A;
      fr.push(snap({ end: true, ok, say: ok ? `Final counter ${counter}, exactly ${T} × ${A}. ${mode === 'mutex' ? 'The Mutex made read, add and write one step for each thread.' : mode === 'atomic' ? 'Each fetch_add was one step.' : 'Lucky schedule this time, try another run number.'}` : `Final counter ${counter}, but it should be ${T * A}. ${T * A - counter} update${T * A - counter > 1 ? 's were' : ' was'} lost. This is a data race, and safe Rust refuses to compile it.` }));
      return fr;
    },
    paint(z, f) {
      const c = z.col, T = f.st.length, A = +z.p.adds, mode = z.p.mode;
      MLZ.rr(z.g, 250, 30, 160, 90, 10, { fill: f.bad ? CYP.tint(z, 'red', 0.25) : CYP.tint(z, 'blue', 0.15), stroke: c.cv, w: 1.5 });
      D.text(z.g, mode === 'atomic' ? 'AtomicUsize' : mode === 'mutex' ? 'Mutex<usize>' : 'shared usize', 262, 52, { s: 12, b: true, mono: true, c: c.ink2 });
      D.text(z.g, `counter = ${f.counter}`, 262, 88, { s: 18, b: true, mono: true, c: c.ink });
      if (mode === 'mutex') D.text(z.g, f.owner >= 0 ? `lock held by ${NAMES[f.owner]}` : 'lock free', 262, 110, { s: 11.5, mono: true, c: f.owner >= 0 ? c.cv : c.ink2 });
      const w = T === 2 ? 220 : 190, gap = (z.W - 32 - T * w) / (T - 1);
      f.st.forEach((s, i) => {
        const x = 16 + i * (w + gap), y = 170, hot = f.hot === i;
        MLZ.rr(z.g, x, y, w, 120, 8, { fill: s.wait ? CYP.tint(z, 'red', 0.15) : hot ? CYP.tint(z, 'yellow', 0.4) : c.surf, stroke: c.ink2, w: 1.1 });
        D.text(z.g, `thread ${NAMES[i]}`, x + 12, y + 22, { s: 12.5, b: true, c: c.ink });
        D.text(z.g, `adds done ${s.done} of ${A}`, x + 12, y + 46, { s: 11.5, mono: true, c: c.ink2 });
        D.text(z.g, `register: ${s.reg === null ? 'empty' : s.reg}`, x + 12, y + 68, { s: 11.5, mono: true, c: c.ink });
        D.text(z.g, s.wait ? 'waiting for lock' : s.done >= A ? 'finished' : mode === 'atomic' ? 'step: fetch_add' : ['next: read', 'next: add', 'next: write'][s.phase], x + 12, y + 92, { s: 11.5, mono: true, c: s.wait ? c.ink : c.ink2 });
        D.arrow(z.g, x + w / 2, y - 4, 330, 124, hot ? c.cv : c.line, 1.3);
      });
      if (f.end) { banner(z, z.H - 44, f.ok ? 'Correct total' : 'Lost updates: a data race', f.ok); face(z, z.W - 40, 60, 13, f.ok ? 'happy' : 'sad'); }
    }
  });
})();

/* =====================================================================================================
   Memory 3.4  One executor, several futures: awaiting one by one versus join, on a timeline
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, face } = CYP;
  const parse = s => String(s).split(',').map(x => Math.round(+x.trim())).filter(x => x > 0 && x <= 900).slice(0, 4);
  trace('rsasync', {
    title: 'One runtime, many waiting futures',
    sub: 'Each future waits for a timer (think: a web request). Type the wait times in ms. With await one by one, the next future starts only when the last is Ready. With join, all start at once and the runtime polls whichever a waker reports ready.',
    W: 660, H: 380,
    params: [
      { k: 'mode', label: 'How the futures are awaited', type: 'select', v: 'seq', opts: [['seq', 'a.await then b.await (one by one)'], ['join', 'tokio::join!(a, b, ...)']] },
      { k: 'waits', label: 'Wait times in ms, comma separated (up to 4)', type: 'text', v: '300, 200, 400' }
    ],
    tips: [
      { t: 'One by one: the total is the sum of the waits.', set: { mode: 'seq', waits: '300, 200, 400' }, play: true },
      { t: 'join: the total is only the longest wait.', set: { mode: 'join', waits: '300, 200, 400' }, play: true },
      { t: 'Four requests of 500 ms: 2000 ms versus 500 ms.', set: { mode: 'join', waits: '500, 500, 500, 500' }, play: true }
    ],
    frames(p) {
      const w = parse(p.waits); if (!w.length) w.push(300);
      const seq = p.mode === 'seq', n = w.length;
      const start = [], end = [];
      let t = 0;
      for (let i = 0; i < n; i++) { start[i] = seq ? t : 0; end[i] = start[i] + w[i]; if (seq) t = end[i]; }
      const total = Math.max(...end);
      const fr = [{ now: 0, start, end, total, state: w.map(() => 'not started'), say: `${n} futures created. Nothing runs yet, futures are lazy. Mode: ${seq ? 'await one by one' : 'join'}.` }];
      const events = [];
      for (let i = 0; i < n; i++) { events.push([start[i], 's', i]); events.push([end[i], 'e', i]); }
      events.sort((a, b) => a[0] - b[0] || (a[1] === 'e' ? -1 : 1));
      const state = w.map(() => 'not started');
      for (const [time, kind, i] of events) {
        if (kind === 's') { state[i] = 'Pending'; fr.push({ now: time, start, end, total, state: [...state], hot: i, say: `t = ${time} ms: the runtime polls future ${i + 1}. It starts its ${w[i]} ms timer and returns Pending. The thread is free.` }); }
        else { state[i] = 'Ready'; fr.push({ now: time, start, end, total, state: [...state], hot: i, say: `t = ${time} ms: the timer fires and wakes future ${i + 1}. The runtime polls it again and it returns Ready.` }); }
      }
      const sum = w.reduce((a, b) => a + b, 0);
      fr.push({ now: total, start, end, total, state: [...state], end_: true, say: `All Ready at ${total} ms. ${seq ? `One by one costs the sum of the waits, ${sum} ms.` : `join costs only the longest wait, ${total} ms instead of ${sum} ms.`} The thread itself was idle almost the whole time.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, n = f.start.length, x0 = 130, x1 = z.W - 30, scale = (x1 - x0) / Math.max(f.total, 1);
      D.text(z.g, 'time (ms)', x0, 26, { s: 11, b: true, c: c.ink2 });
      for (let k = 0; k <= 4; k++) { const v = Math.round(f.total * k / 4), x = x0 + v * scale; D.line(z.g, x, 34, x, 50 + n * 60, c.line, 1, [3, 3]); D.text(z.g, String(v), x - 8, 46 + n * 60 + 16, { s: 10.5, mono: true, c: c.ink2 }); }
      for (let i = 0; i < n; i++) {
        const y = 44 + i * 60, st = f.state[i];
        D.text(z.g, `future ${i + 1}`, 16, y + 20, { s: 12, b: true, c: c.ink });
        D.text(z.g, st, 16, y + 38, { s: 11, mono: true, c: st === 'Ready' ? c.cv : c.ink2 });
        const a = f.start[i], b = Math.min(f.end[i], f.now);
        MLZ.rr(z.g, x0 + a * scale, y + 8, (f.end[i] - a) * scale, 30, 6, { fill: c.bg, stroke: c.line, w: 1, dash: [4, 3] });
        if (b > a) MLZ.rr(z.g, x0 + a * scale, y + 8, (b - a) * scale, 30, 6, { fill: st === 'Ready' ? CYP.tint(z, 'green', 0.35) : CYP.tint(z, 'yellow', f.hot === i ? 0.5 : 0.3), stroke: c.ink2, w: 1 });
      }
      const nx = x0 + f.now * scale;
      D.line(z.g, nx, 30, nx, 50 + n * 60, c.cv, 2);
      if (f.end_) { banner(z, z.H - 44, `Done in ${f.total} ms`, true); face(z, z.W - 40, z.H - 74, 13, 'happy'); }
    }
  });
})();

/* =====================================================================================================
   Memory 3.5  split_at_mut: two raw slices over one buffer, with and without the safety check
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, face } = CYP;
  trace('rsub', {
    title: 'A safe wrapper around unsafe code',
    sub: 'split_at_mut builds two &amp;mut slices from one raw pointer. Pick the length and mid. Turn the assert off to see what the unsafe block would do without its safety check: the right slice reaches memory the vector does not own.',
    W: 660, H: 360,
    params: [
      { k: 'len', label: 'Slice length', type: 'range', v: 6, min: 2, max: 8 },
      { k: 'mid', label: 'mid', type: 'range', v: 2, min: 0, max: 10 },
      { k: 'check', label: 'Keep assert!(mid &lt;= len)', type: 'check', v: true }
    ],
    tips: [
      { t: 'A normal split: two halves that touch but never overlap.', set: { len: 6, mid: 2, check: true }, play: true },
      { t: 'mid past the end with the assert: a clean panic, nothing touched.', set: { len: 4, mid: 6, check: true }, play: true },
      { t: 'Same mistake without the assert: undefined behaviour.', set: { len: 4, mid: 6, check: false }, play: true }
    ],
    frames(p) {
      const len = +p.len, mid = +p.mid, check = p.check === true || p.check === 'true';
      const fr = [{ stage: 0, say: `values is a slice of ${len} i32 numbers. as_mut_ptr() gives a raw pointer to the first one. Making the pointer is safe.` }];
      if (check) {
        fr.push({ stage: 1, say: `assert!(mid <= len): is ${mid} <= ${len}? ${mid <= len ? 'Yes, so we carry on.' : 'No, so the function panics here. A panic is safe: no memory was touched.'}` });
        if (mid > len) { fr.push({ stage: 1, end: true, ok: true, panic: true, say: 'The safe signature held: a bad mid cannot cause undefined behaviour, only a clear panic message.' }); return fr; }
      } else fr.push({ stage: 1, say: 'No check. The unsafe block trusts mid blindly.' });
      fr.push({ stage: 2, say: `from_raw_parts_mut(ptr, ${mid}): the left slice covers items 0 to ${mid - 1 < 0 ? 'none' : mid - 1}.` });
      const rlen = len - mid;
      if (rlen < 0) {
        fr.push({ stage: 3, bad: true, say: `ptr.add(${mid}) already points past the end, and len - mid = ${len} - ${mid} underflows to a huge usize. The right slice claims memory far beyond the vector.` });
        fr.push({ stage: 3, end: true, ok: false, say: 'Undefined behaviour: the program may crash, return garbage or quietly corrupt other data. This is the bug unsafe code must rule out with checks.' });
      } else {
        fr.push({ stage: 3, say: `from_raw_parts_mut(ptr.add(${mid}), ${rlen}): the right slice covers the remaining ${rlen} item${rlen === 1 ? '' : 's'}.` });
        fr.push({ stage: 3, end: true, ok: true, say: `Two &mut slices of ${mid} and ${rlen} items that do not overlap. Callers get this with no unsafe in their own code.` });
      }
      return fr;
    },
    paint(z, f) {
      const c = z.col, len = +z.p.len, mid = +z.p.mid, cells = 12, x0 = 30, w = 48, y = 120;
      D.text(z.g, 'memory', x0, y - 46, { s: 11.5, b: true, c: c.ink2 });
      for (let i = 0; i < cells; i++) {
        const own = i < len, x = x0 + i * w;
        let fill = own ? c.surf : c.bg;
        if (f.stage >= 2 && i < Math.min(mid, len)) fill = CYP.tint(z, 'blue', 0.3);
        if (f.stage >= 3 && i >= mid && i < len) fill = CYP.tint(z, 'green', 0.35);
        if (f.stage >= 3 && f.bad && i >= len) fill = CYP.tint(z, 'red', 0.35);
        MLZ.rr(z.g, x, y, w - 4, 44, 6, { fill, stroke: own ? c.ink2 : c.line, w: 1, dash: own ? undefined : [3, 3] });
        D.text(z.g, own ? String(i + 1) : '?', x + 16, y + 28, { s: 13, b: own, mono: true, c: own ? c.ink : c.ink2 });
        D.text(z.g, String(i), x + 16, y + 62, { s: 10, mono: true, c: c.ink2 });
      }
      D.text(z.g, `the vector owns ${len} cells, the dashed ones belong to someone else`, x0, y + 86, { s: 11, c: c.ink2 });
      D.arrow(z.g, x0 + 20, y - 34, x0 + 20, y - 4, c.cv, 1.5);
      D.text(z.g, 'ptr', x0 + 30, y - 26, { s: 11, b: true, mono: true, c: c.cv });
      if (f.stage >= 3 && !(f.panic)) {
        const mx = x0 + Math.min(mid, cells - 1) * w + 20;
        D.arrow(z.g, mx, y - 34, mx, y - 4, f.bad ? c.ink : c.cv, 1.5);
        D.text(z.g, `ptr.add(${mid})`, mx + (mid === 0 ? 40 : 8), y - 26, { s: 11, b: true, mono: true, c: f.bad ? c.ink : c.cv });
      }
      if (f.stage >= 2 && !f.panic) {
        D.text(z.g, `left: ${Math.min(mid, len)} items`, x0, y + 116, { s: 12, b: true, c: c.ink });
        if (f.stage >= 3) D.text(z.g, f.bad ? 'right: claims a huge length' : `right: ${len - mid} items`, x0 + 220, y + 116, { s: 12, b: true, c: c.ink });
      }
      if (f.end) { banner(z, z.H - 44, f.panic ? 'Panic: safe failure' : f.ok ? 'Sound: two separate slices' : 'Undefined behaviour', f.ok); face(z, z.W - 40, 40, 13, f.ok ? 'happy' : 'sad'); }
    }
  });
})();

/* =====================================================================================================
   Memory 3.6  macro_rules! expansion: match the input against the pattern, then fill in the template
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, face } = CYP;
  const split = s => { const out = []; let depth = 0, cur = ''; for (const ch of String(s)) { if ('([{'.includes(ch)) depth++; if (')]}'.includes(ch)) depth--; if (ch === ',' && depth === 0) { out.push(cur.trim()); cur = ''; } else cur += ch; } out.push(cur.trim()); return out; };
  trace('rsmacro', {
    title: 'How my_vec! expands',
    sub: 'Type what goes inside my_vec![ ... ]. The compiler matches it against the pattern, captures each $x, then writes the template once for every capture. Try a trailing comma with and without the $(,)? part of the pattern.',
    W: 660, H: 400,
    params: [
      { k: 'input', label: 'Inside my_vec![ ... ]', type: 'text', v: '1, 2 + 3, 4' },
      { k: 'trail', label: 'Pattern allows a trailing comma: $(,)?', type: 'check', v: true }
    ],
    tips: [
      { t: 'Three expressions: three push lines.', set: { input: '1, 2 + 3, 4', trail: true }, play: true },
      { t: 'A trailing comma when the pattern allows it.', set: { input: '"red", "green",', trail: true }, play: true },
      { t: 'The same input when the pattern does not allow it.', set: { input: '"red", "green",', trail: false }, play: true }
    ],
    frames(p) {
      const raw = String(p.input).trim(), trail = p.trail === true || p.trail === 'true';
      let parts = raw === '' ? [] : split(raw);
      const hasTrail = parts.length > 0 && parts[parts.length - 1] === '';
      if (hasTrail) parts = parts.slice(0, -1);
      const empty = parts.some(x => x === '');
      const pat = trail ? '( $( $x:expr ),* $(,)? )' : '( $( $x:expr ),* )';
      const fr = [{ pat, parts: [], lines: [], say: `The compiler sees my_vec![${raw}] and tries the rule ${pat}.` }];
      if (empty) { fr.push({ pat, parts: [], lines: [], end: true, ok: false, err: 'expected an expression', say: 'Two commas in a row: there is no expression between them, so the pattern cannot match. error: no rules expected ,' }); return fr; }
      parts.forEach((x, i) => fr.push({ pat, parts: parts.slice(0, i + 1), lines: [], say: `Capture ${i + 1}: $x = ${x}. It is a whole expression, so it stays one unit.` }));
      if (hasTrail && !trail) { fr.push({ pat, parts, lines: [], end: true, ok: false, err: 'unexpected end of macro invocation', say: 'A comma is left over after the last expression, and this pattern has no $(,)? to accept it. error: unexpected end of macro invocation. Add $(,)? to the pattern.' }); return fr; }
      if (hasTrail) fr.push({ pat, parts, lines: [], say: 'The last comma is taken by $(,)?, which matches zero or one comma.' });
      const lines = ['{', '    let mut v = Vec::new();'];
      fr.push({ pat, parts, lines: [...lines], say: 'Matched. Now the template is written out. These first lines appear once.' });
      parts.forEach((x, i) => { lines.push(`    v.push(${x});`); fr.push({ pat, parts, lines: [...lines], hot: lines.length - 1, say: `$( v.push($x); )* repeats: line for capture ${i + 1}.` }); });
      lines.push('    v', '}');
      fr.push({ pat, parts, lines: [...lines], end: true, ok: true, say: `Done. ${parts.length} push line${parts.length === 1 ? '' : 's'}. This is the code that actually gets compiled, cargo expand would show the same.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      D.text(z.g, 'pattern', 16, 26, { s: 11.5, b: true, c: c.ink2 });
      MLZ.rr(z.g, 16, 34, 300, 30, 6, { fill: c.surf, stroke: c.ink2, w: 1 });
      D.text(z.g, f.pat, 26, 54, { s: 11.5, mono: true, c: c.ink });
      D.text(z.g, 'captures', 16, 92, { s: 11.5, b: true, c: c.ink2 });
      f.parts.slice(0, 6).forEach((x, i) => {
        MLZ.rr(z.g, 16, 100 + i * 34, 300, 28, 6, { fill: CYP.tint(z, 'blue', 0.18), stroke: c.cv, w: 1 });
        D.text(z.g, `$x = ${x.length > 30 ? x.slice(0, 29) + '…' : x}`, 26, 119 + i * 34, { s: 11.5, mono: true, c: c.ink });
      });
      D.text(z.g, 'expanded code', 340, 26, { s: 11.5, b: true, c: c.ink2 });
      MLZ.rr(z.g, 340, 34, 304, 300, 8, { fill: c.surf, stroke: c.ink2, w: 1 });
      f.lines.slice(0, 13).forEach((l, i) => {
        if (f.hot === i) MLZ.rr(z.g, 344, 40 + i * 22, 296, 20, 4, { fill: CYP.tint(z, 'yellow', 0.45) });
        D.text(z.g, l.length > 38 ? l.slice(0, 37) + '…' : l, 352, 55 + i * 22, { s: 11.5, mono: true, c: c.ink });
      });
      if (f.end) { banner(z, z.H - 44, f.ok ? 'Expanded' : 'error: ' + f.err, f.ok); face(z, z.W - 40, z.H - 70, 13, f.ok ? 'happy' : 'sad'); }
    }
  });
})();

/* =====================================================================================================
   Real world 4.1  clap parsing: the shell splits the words, then each word is matched to a field
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, face } = CYP;
  const FIELDS = [['name', 'String', 'required, position 1'], ['times', 'u8', '-t, --times, default 1'], ['shout', 'bool', '--shout, default false']];
  trace('rsargs', {
    title: 'How clap reads a command line',
    sub: 'Type a command for the greet program from the lesson. The shell splits it into words (quotes keep spaces together), then clap matches each word to a field of the Cli struct, checks the types and fills in defaults.',
    W: 660, H: 380,
    params: [{ k: 'cmd', label: 'Command', type: 'text', v: 'greet Asha --times 2 --shout' }],
    tips: [
      { t: 'All three arguments.', set: { cmd: 'greet Asha --times 2 --shout' }, play: true },
      { t: 'Quotes and a short option, shout left at its default.', set: { cmd: 'greet "Asha Rao" -t 3' }, play: true },
      { t: 'A value of the wrong type.', set: { cmd: 'greet Asha --times many' }, play: true },
      { t: 'The required name is missing.', set: { cmd: 'greet --shout' }, play: true }
    ],
    frames(p) {
      const words = (String(p.cmd).match(/"[^"]*"|'[^']*'|\S+/g) || []).map(w => w.replace(/^["']|["']$/g, ''));
      const args = words.slice(1);
      const val = { name: null, times: null, shout: null };
      const fr = [{ words, i: -1, val: { ...val }, say: `The shell splits the line into ${words.length} words. args[0] = ${words[0] || '(empty)'} is the program, clap looks at the other ${args.length}.` }];
      const stop = (i, msg) => { fr.push({ words, i, val: { ...val }, end: true, ok: false, err: msg, say: `${msg} clap prints this with a usage line and exits with code 2. Your main never runs.` }); return fr; };
      for (let i = 0; i < args.length; i++) {
        const a = args[i], wi = i + 1;
        if (a === '--help' || a === '-h') { fr.push({ words, i: wi, val: { ...val }, end: true, ok: true, help: true, say: '--help: clap prints the help page built from your doc comments and exits with code 0.' }); return fr; }
        if (a === '--shout') { val.shout = 'true'; fr.push({ words, i: wi, val: { ...val }, hot: 'shout', say: '--shout is a flag, it takes no value. shout = true.' }); continue; }
        if (a === '--times' || a === '-t') {
          const v = args[i + 1];
          if (v === undefined) return stop(wi, `error: a value is required for '--times <TIMES>' but none was supplied.`);
          if (!/^\d+$/.test(v) || +v > 255) return stop(wi + 1, `error: invalid value '${v}' for '--times <TIMES>': ${/^\d+$/.test(v) ? 'number too large to fit in target type' : 'invalid digit found in string'}.`);
          val.times = v; fr.push({ words, i: wi + 1, val: { ...val }, hot: 'times', say: `${a} takes the next word as its value. "${v}" parses as a u8, so times = ${v}.` }); i++; continue;
        }
        if (a.startsWith('-')) return stop(wi, `error: unexpected argument '${a}' found.`);
        if (val.name === null) { val.name = `"${a}"`; fr.push({ words, i: wi, val: { ...val }, hot: 'name', say: `"${a}" does not start with a dash, so it fills the first positional field: name.` }); continue; }
        return stop(wi, `error: unexpected argument '${a}' found.`);
      }
      if (val.name === null) return stop(-1, 'error: the following required arguments were not provided: <NAME>.');
      const filled = [];
      if (val.times === null) { val.times = '1'; filled.push('times = 1'); }
      if (val.shout === null) { val.shout = 'false'; filled.push('shout = false'); }
      if (filled.length) fr.push({ words, i: -1, val: { ...val }, say: `Defaults fill the rest: ${filled.join(', ')}.` });
      fr.push({ words, i: -1, val: { ...val }, end: true, ok: true, say: `Cli {{ name: ${val.name}, times: ${val.times}, shout: ${val.shout} }} is ready, and main prints the greeting ${val.times} time${val.times === '1' ? '' : 's'}.`.replace('{{', '{').replace('}}', '}') });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      D.text(z.g, 'words from the shell', 16, 24, { s: 11.5, b: true, c: c.ink2 });
      let x = 16;
      f.words.slice(0, 8).forEach((w, i) => {
        const t = w.length > 12 ? w.slice(0, 11) + '…' : w, wd = Math.max(46, t.length * 8 + 18);
        if (x + wd > z.W - 16) return;
        MLZ.rr(z.g, x, 34, wd, 30, 6, { fill: i === 0 ? c.bg : f.i === i ? CYP.tint(z, 'yellow', 0.5) : c.surf, stroke: c.ink2, w: 1 });
        D.text(z.g, t, x + 9, 54, { s: 11.5, mono: true, c: i === 0 ? c.ink2 : c.ink });
        D.text(z.g, `[${i}]`, x + 4, 80, { s: 10, mono: true, c: c.ink2 });
        x += wd + 8;
      });
      D.text(z.g, 'struct Cli', 16, 118, { s: 11.5, b: true, mono: true, c: c.ink2 });
      FIELDS.forEach(([k, ty, how], i) => {
        const y = 128 + i * 52, v = f.val[k];
        MLZ.rr(z.g, 16, y, 628, 42, 8, { fill: f.hot === k ? CYP.tint(z, 'green', 0.35) : v !== null ? CYP.tint(z, 'blue', 0.12) : c.surf, stroke: c.ink2, w: 1 });
        D.text(z.g, `${k}: ${ty}`, 28, y + 26, { s: 12.5, b: true, mono: true, c: c.ink });
        D.text(z.g, how, 200, y + 26, { s: 11, c: c.ink2 });
        D.text(z.g, v === null ? 'not set yet' : `= ${v.length > 16 ? v.slice(0, 15) + '…' : v}`, 470, y + 26, { s: 12, mono: true, c: v === null ? c.ink2 : c.ink });
      });
      if (f.end) { banner(z, z.H - 44, f.help ? 'Help printed, exit code 0' : f.ok ? 'Parsed, main runs' : 'Error, exit code 2', f.ok); face(z, z.W - 40, 100, 12, f.ok ? 'happy' : 'sad'); }
    }
  });
})();

/* =====================================================================================================
   Real world 4.2  serde reading JSON into a struct, field by field
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, face } = CYP;
  const FIELDS = [['name', 'String'], ['age', 'u8'], ['email', 'Option<String>'], ['tags', 'Vec<String>']];
  trace('rsserde', {
    title: 'serde reads JSON into a struct',
    sub: 'Edit the JSON. serde walks the fields of struct User, checks each type, uses None for a missing Option, and either fills a missing Vec from Default or stops with an error. Try a wrong type, a missing field and an extra field.',
    W: 660, H: 400,
    params: [
      { k: 'json', label: 'JSON text', type: 'area', v: '{"name": "Asha", "age": 12, "tags": ["chess"]}' },
      { k: 'dflt', label: '#[serde(default)] on tags', type: 'check', v: true },
      { k: 'deny', label: '#[serde(deny_unknown_fields)] on User', type: 'check', v: false }
    ],
    tips: [
      { t: 'A normal user, email missing so it becomes None.', set: { json: '{"name": "Asha", "age": 12, "tags": ["chess"]}', dflt: true, deny: false }, play: true },
      { t: 'Age sent as text.', set: { json: '{"name": "Ravi", "age": "twelve"}', dflt: true, deny: false }, play: true },
      { t: 'Age too big for a u8.', set: { json: '{"name": "Ravi", "age": 300}', dflt: true, deny: false }, play: true },
      { t: 'An extra field with deny_unknown_fields on.', set: { json: '{"name": "Meera", "age": 11, "colour": "red"}', dflt: true, deny: true }, play: true }
    ],
    frames(p) {
      const dflt = p.dflt === true || p.dflt === 'true', deny = p.deny === true || p.deny === 'true';
      const val = {}, fr = [];
      let obj;
      try { obj = JSON.parse(String(p.json)); } catch (e) { return [{ val, say: 'serde_json first reads the text as JSON.' }, { val, end: true, ok: false, err: 'not valid JSON', say: `error: the text is not valid JSON (${String(e.message).slice(0, 80)}). serde_json reports the line and column, and nothing is built.` }]; }
      if (obj === null || typeof obj !== 'object' || Array.isArray(obj)) return [{ val, end: true, ok: false, err: 'invalid type', say: 'error: invalid type, expected struct User. The JSON must be an object in curly braces.' }];
      fr.push({ val: {}, say: 'The JSON is valid. Now serde fills struct User one field at a time.' });
      const fail = (k, msg) => { fr.push({ val: { ...val }, hot: k, bad: true, end: true, ok: false, err: msg, say: `error: ${msg}. from_str returns Err, so bad data never reaches the rest of the program.` }); return fr; };
      const keys = Object.keys(obj);
      for (const [k, ty] of FIELDS) {
        const has = k in obj, v = obj[k];
        if (k === 'name') {
          if (!has) return fail(k, 'missing field `name`');
          if (typeof v !== 'string') return fail(k, `invalid type: ${JSON.stringify(v)}, expected a string`);
          val[k] = JSON.stringify(v); fr.push({ val: { ...val }, hot: k, say: `name: a JSON string fits a String. name = ${val[k]}.` });
        } else if (k === 'age') {
          if (!has) return fail(k, 'missing field `age`');
          if (typeof v !== 'number' || !Number.isInteger(v)) return fail(k, `invalid type: ${typeof v === 'string' ? 'string ' + JSON.stringify(v) : JSON.stringify(v)}, expected u8`);
          if (v < 0 || v > 255) return fail(k, `invalid value: integer \`${v}\`, expected u8`);
          val[k] = String(v); fr.push({ val: { ...val }, hot: k, say: `age: ${v} is a whole number from 0 to 255, so it fits a u8.` });
        } else if (k === 'email') {
          if (!has || v === null) { val[k] = 'None'; fr.push({ val: { ...val }, hot: k, say: `email: ${has ? 'null' : 'not in the JSON'}. An Option field becomes None, no error.` }); }
          else if (typeof v !== 'string') return fail(k, `invalid type: ${JSON.stringify(v)}, expected a string`);
          else { val[k] = `Some(${JSON.stringify(v)})`; fr.push({ val: { ...val }, hot: k, say: `email: a string, so Some(${JSON.stringify(v)}).` }); }
        } else {
          if (!has) {
            if (!dflt) return fail(k, 'missing field `tags`');
            val[k] = '[]'; fr.push({ val: { ...val }, hot: k, say: 'tags: missing, but #[serde(default)] fills it with Vec::default(), an empty list.' });
          } else if (!Array.isArray(v) || v.some(x => typeof x !== 'string')) return fail(k, `invalid type for tags, expected a sequence of strings`);
          else { val[k] = JSON.stringify(v); fr.push({ val: { ...val }, hot: k, say: `tags: a JSON array of ${v.length} string${v.length === 1 ? '' : 's'} becomes a Vec<String>.` }); }
        }
      }
      const extra = keys.filter(k => !FIELDS.some(f => f[0] === k));
      if (extra.length) {
        if (deny) return fail(null, `unknown field \`${extra[0]}\`, expected one of \`name\`, \`age\`, \`email\`, \`tags\``);
        fr.push({ val: { ...val }, say: `Extra field${extra.length > 1 ? 's' : ''} ${extra.join(', ')} ignored. That is serde’s default, turn on deny_unknown_fields to make it an error.` });
      }
      fr.push({ val: { ...val }, end: true, ok: true, say: 'Every field checked. from_str returns Ok(User { ... }).' });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      D.text(z.g, 'struct User', 16, 26, { s: 12, b: true, mono: true, c: c.ink2 });
      FIELDS.forEach(([k, ty], i) => {
        const y = 38 + i * 60, v = f.val[k], hot = f.hot === k;
        MLZ.rr(z.g, 16, y, 628, 48, 8, { fill: hot && f.bad ? CYP.tint(z, 'red', 0.3) : hot ? CYP.tint(z, 'yellow', 0.45) : v !== undefined ? CYP.tint(z, 'green', 0.2) : c.surf, stroke: c.ink2, w: 1 });
        D.text(z.g, k, 30, y + 29, { s: 13, b: true, mono: true, c: c.ink });
        D.text(z.g, ty, 120, y + 29, { s: 12, mono: true, c: c.ink2 });
        const t = v === undefined ? 'waiting' : v;
        D.text(z.g, t.length > 34 ? t.slice(0, 33) + '…' : t, 320, y + 29, { s: 12, mono: true, c: v === undefined ? c.ink2 : c.ink });
      });
      if (f.end) { banner(z, z.H - 44, f.ok ? 'Ok(User)' : 'Err: ' + f.err.slice(0, 60), f.ok); face(z, z.W - 40, 22, 11, f.ok ? 'happy' : 'sad'); }
    }
  });
})();

/* =====================================================================================================
   Real world 4.3  An axum request: route match, method check, extractors, handler, response
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, face } = CYP;
  const ROUTES = [['/', ['GET']], ['/hello/{name}', ['GET']], ['/todos', ['GET', 'POST']], ['/todos/{id}', ['GET']]];
  const match = (pat, path) => { const a = pat.split('/'), b = path.split('/'); if (a.length !== b.length) return null; const caps = {}; for (let i = 0; i < a.length; i++) { if (/^\{\w+\}$/.test(a[i])) { if (!b[i]) return null; caps[a[i].slice(1, -1)] = b[i]; } else if (a[i] !== b[i]) return null; } return caps; };
  trace('rsaxum', {
    title: 'A request travels through axum',
    sub: 'Pick a method, type a path and a JSON body. The router finds the route, checks the method, the extractors read the path and body, and the handler answers. The store starts with todos 1 and 2.',
    W: 660, H: 400,
    params: [
      { k: 'method', label: 'Method', type: 'select', v: 'GET', opts: [['GET', 'GET'], ['POST', 'POST'], ['DELETE', 'DELETE']] },
      { k: 'path', label: 'Path', type: 'text', v: '/todos/2' },
      { k: 'body', label: 'JSON body (POST only)', type: 'text', v: '{"title": "learn axum"}' }
    ],
    tips: [
      { t: 'Read one todo.', set: { method: 'GET', path: '/todos/2' }, play: true },
      { t: 'Create one: 201 Created.', set: { method: 'POST', path: '/todos', body: '{"title": "learn axum"}' }, play: true },
      { t: 'A path part that is not a number: 400.', set: { method: 'GET', path: '/todos/abc' }, play: true },
      { t: 'Valid JSON without a title: 422.', set: { method: 'POST', path: '/todos', body: '{"name": "oops"}' }, play: true },
      { t: 'DELETE where only GET exists: 405.', set: { method: 'DELETE', path: '/todos/1' }, play: true }
    ],
    frames(p) {
      const m = p.method, path = String(p.path).trim() || '/', body = String(p.body);
      const fr = [{ stage: 0, say: `A client sends ${m} ${path}. Tokio accepts the connection and hyper parses the HTTP bytes into a Request.` }];
      const out = (code, text, msg, stage) => { fr.push({ stage, code, resp: text, end: true, ok: code < 400, say: `${msg} Response: ${code}${text ? ' with body ' + text : ''}.` }); return fr; };
      let hit = null, caps = null;
      for (const [pat, ms] of ROUTES) { const c = match(pat, path); if (c) { hit = [pat, ms]; caps = c; break; } }
      if (!hit) return out(404, '', 'No route pattern matches this path, so the router itself answers 404 Not Found.', 1);
      fr.push({ stage: 1, route: hit[0], say: `The router matches the pattern ${hit[0]}${Object.keys(caps).length ? ', capturing ' + Object.entries(caps).map(([k, v]) => k + ' = "' + v + '"').join(', ') : ''}.` });
      if (!hit[1].includes(m)) return out(405, '', `${hit[0]} only has ${hit[1].join(' and ')}. ${m} is not allowed: 405 Method Not Allowed.`, 2);
      fr.push({ stage: 2, route: hit[0], say: `${m} is registered for this route, so axum picks its handler.` });
      if ('id' in caps) {
        if (!/^\d+$/.test(caps.id)) return out(400, '', `Path<u32> cannot turn "${caps.id}" into a number. The extractor rejects the request with 400 Bad Request before your handler runs.`, 3);
        fr.push({ stage: 3, route: hit[0], say: `Path<u32> turns "${caps.id}" into id = ${caps.id}. State<Db> hands over the shared list.` });
        const id = +caps.id;
        if (id < 1 || id > 2) return out(404, `"no todo with id ${id}"`, `The handler looks for id ${id}, finds nothing, and returns Err((NOT_FOUND, message)).`, 4);
        return out(200, `{"id":${id},"title":"${id === 1 ? 'learn axum' : 'drink water'}","done":false}`, 'The handler finds it and returns Ok(Json(todo)), which axum turns into JSON.', 4);
      }
      if ('name' in caps) { fr.push({ stage: 3, route: hit[0], say: `Path<String> gives name = "${caps.name}".` }); return out(200, `Hello, ${caps.name}!`, 'The handler returns a String, which becomes a text response.', 4); }
      if (m === 'POST') {
        let obj;
        try { obj = JSON.parse(body); } catch (e) { return out(400, '', 'Json<NewTodo> cannot even parse the body as JSON: 400 Bad Request.', 3); }
        if (!obj || typeof obj.title !== 'string') return out(422, '', 'The body is valid JSON, but it has no string field title, so Json<NewTodo> rejects it with 422 Unprocessable Entity.', 3);
        fr.push({ stage: 3, route: hit[0], say: `Json<NewTodo> reads the body with serde: title = "${obj.title}".` });
        return out(201, `{"id":3,"title":"${obj.title}","done":false}`, 'The handler pushes todo 3 into the shared list and returns (StatusCode::CREATED, Json(todo)).', 4);
      }
      if (hit[0] === '/') return out(200, 'Welcome to the brainy shop', 'The home handler returns a &str.', 4);
      return out(200, '[{"id":1,...},{"id":2,...}]', 'list locks the Mutex, clones the Vec and returns it as JSON.', 4);
    },
    paint(z, f) {
      const c = z.col, names = ['Request', 'Router', 'Method', 'Extractors', 'Handler'];
      names.forEach((n, i) => {
        const x = 16 + i * 128, on = f.stage >= i, now = f.stage === i;
        MLZ.rr(z.g, x, 40, 112, 56, 10, { fill: now && f.end && !f.ok ? CYP.tint(z, 'red', 0.3) : now ? CYP.tint(z, 'yellow', 0.45) : on ? CYP.tint(z, 'green', 0.25) : c.surf, stroke: c.ink2, w: 1.1 });
        D.text(z.g, n, x + 12, 73, { s: 12.5, b: true, c: on ? c.ink : c.ink2 });
        if (i < 4) D.arrow(z.g, x + 112, 68, x + 126, 68, on ? c.cv : c.line, 1.3);
      });
      D.text(z.g, 'routes', 16, 128, { s: 11.5, b: true, c: c.ink2 });
      ROUTES.forEach(([pat, ms], i) => {
        const y = 138 + i * 34, hit = f.route === pat;
        MLZ.rr(z.g, 16, y, 400, 28, 6, { fill: hit ? CYP.tint(z, 'blue', 0.25) : c.surf, stroke: hit ? c.cv : c.line, w: 1 });
        D.text(z.g, `${ms.join(', ')}  ${pat}`, 26, y + 19, { s: 11.5, mono: true, c: c.ink });
      });
      if (f.code) {
        MLZ.rr(z.g, 430, 138, 214, 130, 8, { fill: c.surf, stroke: c.ink2, w: 1 });
        D.text(z.g, `HTTP ${f.code}`, 442, 164, { s: 16, b: true, mono: true, c: c.ink });
        const t = f.resp || '(empty body)';
        [t.slice(0, 24), t.slice(24, 48), t.slice(48, 72)].filter(Boolean).forEach((l, k) => D.text(z.g, l, 442, 194 + k * 20, { s: 11, mono: true, c: c.ink2 }));
      }
      if (f.end) { banner(z, z.H - 44, `${f.code} ${({ 200: 'OK', 201: 'Created', 400: 'Bad Request', 404: 'Not Found', 405: 'Method Not Allowed', 422: 'Unprocessable Entity' })[f.code]}`, f.ok); face(z, z.W - 40, 300, 13, f.ok ? 'happy' : 'sad'); }
    }
  });
})();

/* =====================================================================================================
   Real world 4.4  A money transfer with and without a transaction, and a crash in the middle
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, face } = CYP;
  trace('rsdb', {
    title: 'All or nothing: a transfer',
    sub: 'asha has 100 and ravi has 20. Send an amount from asha to ravi. Switch the transaction off, or make the program crash between the two UPDATE lines, and watch what happens to the total.',
    W: 660, H: 380,
    params: [
      { k: 'amount', label: 'Amount asha sends', type: 'range', v: 30, min: 10, max: 150, step: 10 },
      { k: 'tx', label: 'Use a transaction', type: 'check', v: true },
      { k: 'crash', label: 'Crash after taking the money', type: 'check', v: false }
    ],
    tips: [
      { t: 'A normal transfer.', set: { amount: 30, tx: true, crash: false }, play: true },
      { t: 'A crash without a transaction: money vanishes.', set: { amount: 30, tx: false, crash: true }, play: true },
      { t: 'The same crash inside a transaction: rolled back.', set: { amount: 30, tx: true, crash: true }, play: true },
      { t: 'Not enough money: the check fails and nothing changes.', set: { amount: 150, tx: true, crash: false }, play: true }
    ],
    frames(p) {
      const amt = +p.amount, tx = p.tx === true || p.tx === 'true', crash = p.crash === true || p.crash === 'true';
      const disk = { asha: 100, ravi: 20 }; let pend = null;
      const snap = (line, extra) => ({ disk: { ...disk }, pend: pend && { ...pend }, line, ...extra });
      const fr = [snap(-1, { say: `On disk: asha 100, ravi 20, total 120. asha wants to send ${amt}.` })];
      const view = () => pend || disk;
      if (tx) { pend = { ...disk }; fr.push(snap(0, { say: 'BEGIN: from now on changes go into the transaction, the saved data does not move yet.' })); }
      const w = view(); w.asha -= amt;
      fr.push(snap(1, { hot: 'asha', say: `UPDATE asha: ${w.asha + amt} becomes ${w.asha}.${tx ? ' Only inside the transaction.' : ' Written straight to disk.'}` }));
      if (crash) {
        fr.push(snap(2, { crash: true, say: 'The program crashes here, before the second UPDATE. Power cut, bug, killed process.' }));
        if (tx) { pend = null; fr.push(snap(-1, { end: true, ok: true, say: 'On restart the database finds an unfinished transaction and rolls it back. asha 100, ravi 20, total 120. Nothing lost.' })); }
        else fr.push(snap(-1, { end: true, ok: false, say: `Without a transaction the first change already reached disk. asha ${disk.asha}, ravi 20, total ${disk.asha + 20}. ${amt} vanished.` }));
        return fr;
      }
      if (w.asha < 0) {
        fr.push(snap(2, { hot: 'asha', say: `Check: asha would have ${w.asha}, below zero.` }));
        if (tx) { pend = null; fr.push(snap(-1, { end: true, ok: true, say: 'The function returns early, the transaction is dropped without commit, so it rolls back. Nothing changed.' })); }
        else { w.asha += amt; fr.push(snap(-1, { end: true, ok: true, say: 'Without a transaction we had to undo the first UPDATE by hand. It worked this time, but every error path needs its own undo code.' })); }
        return fr;
      }
      fr.push(snap(2, { say: `Check: asha has ${w.asha}, not below zero.` }));
      w.ravi += amt;
      fr.push(snap(3, { hot: 'ravi', say: `UPDATE ravi: ${w.ravi - amt} becomes ${w.ravi}.` }));
      if (tx) { Object.assign(disk, pend); pend = null; fr.push(snap(4, { say: 'COMMIT: both changes reach the disk together.' })); }
      fr.push(snap(-1, { end: true, ok: true, say: `asha ${disk.asha}, ravi ${disk.ravi}, total ${disk.asha + disk.ravi}. Money moved, none created or lost.` }));
      return fr;
    },
    paint(z, f) {
      const c = z.col, tx = z.p.tx === true || z.p.tx === 'true';
      const lines = [tx ? 'let tx = db.transaction()?' : '// no transaction', 'UPDATE account SET balance = balance - amt WHERE name = asha', 'if asha < 0 { return Ok(false) }', 'UPDATE account SET balance = balance + amt WHERE name = ravi', tx ? 'tx.commit()?' : '// nothing to commit'];
      lines.forEach((l, i) => {
        if (f.line === i) MLZ.rr(z.g, 16, 22 + i * 26, 628, 24, 4, { fill: f.crash && i === 2 ? CYP.tint(z, 'red', 0.35) : CYP.tint(z, 'yellow', 0.45) });
        D.text(z.g, l, 24, 39 + i * 26, { s: 11.5, mono: true, c: c.ink });
      });
      const box = (x, title, data, dashed) => {
        MLZ.rr(z.g, x, 170, 300, 120, 10, { fill: data ? c.surf : c.bg, stroke: c.ink2, w: 1.1, dash: dashed ? [4, 3] : undefined });
        D.text(z.g, title, x + 12, 192, { s: 12, b: true, c: c.ink2 });
        if (!data) { D.text(z.g, 'nothing pending', x + 12, 230, { s: 12, mono: true, c: c.ink2 }); return; }
        ['asha', 'ravi'].forEach((k, i) => D.text(z.g, `${k}: ${data[k]}`, x + 12, 222 + i * 24, { s: 13, b: f.hot === k, mono: true, c: c.ink }));
        D.text(z.g, `total: ${data.asha + data.ravi}`, x + 12, 276, { s: 12, mono: true, c: data.asha + data.ravi === 120 ? c.ink2 : c.ink });
      };
      box(16, 'Saved on disk', f.disk, false);
      box(344, 'Inside the transaction', tx ? f.pend : null, true);
      if (f.end) { banner(z, z.H - 44, f.ok ? 'Total still 120' : 'Money lost', f.ok); face(z, z.W - 40, z.H - 70, 13, f.ok ? 'happy' : 'sad'); }
    }
  });
})();

/* =====================================================================================================
   Real world 4.5  Passing a string into WebAssembly: encode, copy into linear memory, call, read back
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, face } = CYP;
  const enc = s => Array.from(new TextEncoder().encode(s));
  trace('rswasm', {
    title: 'A string crosses into WebAssembly',
    sub: 'wasm functions only take numbers. To pass text, JavaScript encodes it as UTF-8 bytes, copies them into the module’s linear memory, and passes the start (pointer) and the length. Type some text and pick what the Rust function does.',
    W: 660, H: 400,
    params: [
      { k: 'text', label: 'Text from JavaScript', type: 'text', v: 'hi café' },
      { k: 'fn', label: 'Rust function', type: 'select', v: 'upper', opts: [['upper', 'shout: make a to z capitals in place'], ['count', 'vowels: count a e i o u'], ['rev', 'reverse the bytes (breaks é)']] }
    ],
    tips: [
      { t: 'Capitals in place. é is two bytes and stays as it is.', set: { text: 'hi café', fn: 'upper' }, play: true },
      { t: 'Only a number comes back: no copy out needed.', set: { text: 'webassembly', fn: 'count' }, play: true },
      { t: 'Reversing bytes splits é in half: invalid UTF-8.', set: { text: 'café', fn: 'rev' }, play: true }
    ],
    frames(p) {
      let text = String(p.text).slice(0, 14); while (enc(text).length > 24) text = text.slice(0, -1);
      const fn = p.fn, bytes = enc(text), ptr = 8, n = bytes.length;
      const mem = new Array(32).fill(0);
      const fr = [{ mem: [...mem], say: `JavaScript has the string "${text}". wasm cannot take it directly, only numbers.` }];
      fr.push({ mem: [...mem], bytes, say: `TextEncoder turns it into ${n} UTF-8 bytes: ${bytes.join(' ')}.${bytes.some(b => b > 127) ? ' Characters like é take more than one byte.' : ''}` });
      fr.push({ mem: [...mem], bytes, alloc: true, say: `Rust’s alloc function reserves ${n} bytes in linear memory and returns pointer ${ptr}.` });
      bytes.forEach((b, i) => { mem[ptr + i] = b; });
      fr.push({ mem: [...mem], bytes, alloc: true, copied: true, say: `JavaScript copies the bytes into memory.buffer at ${ptr} to ${ptr + n - 1}. Now the call: ${fn === 'upper' ? 'shout' : fn === 'count' ? 'vowels' : 'reverse'}(${ptr}, ${n}). Two plain numbers.` });
      let ret = 'nothing';
      if (fn === 'upper') { let k = 0; for (let i = 0; i < n; i++) if (mem[ptr + i] >= 97 && mem[ptr + i] <= 122) { mem[ptr + i] -= 32; k++; } ret = k; }
      else if (fn === 'count') { ret = bytes.filter(b => 'aeiouAEIOU'.includes(String.fromCharCode(b))).length; }
      else { const r = bytes.slice().reverse(); r.forEach((b, i) => { mem[ptr + i] = b; }); ret = 'nothing'; }
      fr.push({ mem: [...mem], bytes, alloc: true, copied: true, ran: true, say: fn === 'count' ? `Rust reads the bytes and returns the number ${ret}. A number comes straight back to JavaScript.` : fn === 'upper' ? `Rust changes ${ret} bytes in place (a to z only). The bytes of é are not a to z, so they are untouched.` : 'Rust reverses the bytes in place.' });
      if (fn === 'count') { fr.push({ mem: [...mem], bytes, alloc: true, copied: true, ran: true, end: true, ok: true, say: `Result: ${ret}. Then dealloc frees the ${n} bytes.` }); return fr; }
      const back = mem.slice(ptr, ptr + n);
      let out, ok = true;
      try { out = new TextDecoder('utf-8', { fatal: true }).decode(new Uint8Array(back)); } catch (e) { ok = false; out = 'invalid UTF-8'; }
      fr.push({ mem: [...mem], bytes, alloc: true, copied: true, ran: true, end: true, ok, out, say: ok ? `JavaScript reads ${n} bytes back from memory and decodes them: "${out}". Then dealloc frees them.` : 'Decoding fails: the two bytes of é are now in the wrong order, which is not valid UTF-8. Rust’s String type would never allow this, which is why wasm-bindgen works with whole strings, not raw bytes.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, ptr = 8, n = (f.bytes || []).length;
      D.text(z.g, 'JavaScript', 16, 26, { s: 12, b: true, c: c.ink2 });
      D.text(z.g, `"${String(z.p.text).slice(0, 14)}"`, 16, 50, { s: 14, mono: true, c: c.ink });
      if (f.bytes) D.text(z.g, `UTF-8: [${f.bytes.join(', ')}]`.slice(0, 70), 200, 50, { s: 11, mono: true, c: c.ink2 });
      D.text(z.g, 'WebAssembly linear memory (bytes 0 to 31)', 16, 100, { s: 12, b: true, c: c.ink2 });
      for (let i = 0; i < 32; i++) {
        const x = 16 + (i % 16) * 39, y = 110 + Math.floor(i / 16) * 62, mine = f.alloc && i >= ptr && i < ptr + n;
        MLZ.rr(z.g, x, y, 35, 34, 4, { fill: mine ? (f.ran ? CYP.tint(z, 'green', 0.35) : f.copied ? CYP.tint(z, 'blue', 0.3) : CYP.tint(z, 'yellow', 0.4)) : c.surf, stroke: c.line, w: 1 });
        D.text(z.g, String(f.mem[i]), x + 5, y + 22, { s: 10.5, mono: true, c: mine ? c.ink : c.ink2 });
        D.text(z.g, String(i), x + 10, y + 48, { s: 9, mono: true, c: c.ink2 });
      }
      if (f.alloc) D.text(z.g, `ptr = ${ptr}, len = ${n}`, 16, 258, { s: 12, b: true, mono: true, c: c.cv });
      if (f.out !== undefined) D.text(z.g, `back in JavaScript: ${f.ok ? '"' + f.out + '"' : f.out}`, 16, 290, { s: 13, b: true, mono: true, c: c.ink });
      if (f.end) { banner(z, z.H - 44, f.ok ? 'Round trip done' : 'Broken text: invalid UTF-8', f.ok); face(z, z.W - 40, 26, 11, f.ok ? 'happy' : 'sad'); }
    }
  });
})();

/* =====================================================================================================
   Real world 4.6  SemVer: which published versions does a requirement allow, and which one wins
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, face } = CYP;
  const ver = s => { const m = String(s).trim().match(/^(\d+)\.(\d+)\.(\d+)$/); return m ? [+m[1], +m[2], +m[3]] : null; };
  const cmp = (a, b) => a[0] - b[0] || a[1] - b[1] || a[2] - b[2];
  const range = req => {
    const s = String(req).trim(), op = s[0] === '~' ? '~' : s[0] === '=' ? '=' : '^', v = ver(s.replace(/^[\^~=]/, ''));
    if (!v) return null;
    let hi;
    if (op === '=') hi = [v[0], v[1], v[2] + 1];
    else if (op === '~') hi = [v[0], v[1] + 1, 0];
    else hi = v[0] > 0 ? [v[0] + 1, 0, 0] : v[1] > 0 ? [0, v[1] + 1, 0] : [0, 0, v[2] + 1];
    return { op, lo: v, hi };
  };
  trace('rssemver', {
    title: 'Which version does Cargo pick',
    sub: 'Type a requirement as you would in Cargo.toml (1.2.3 means ^1.2.3, also try ~1.2.3, =1.2.3 or 0.2.3) and the versions published on crates.io. Cargo keeps the ones inside the range and picks the highest, then writes it into Cargo.lock.',
    W: 660, H: 380,
    params: [
      { k: 'req', label: 'Requirement in Cargo.toml', type: 'text', v: '1.2.3' },
      { k: 'list', label: 'Published versions, comma separated', type: 'text', v: '1.1.9, 1.2.3, 1.4.1, 1.9.0, 2.0.0' }
    ],
    tips: [
      { t: 'Caret: anything up to the next major.', set: { req: '1.2.3', list: '1.1.9, 1.2.3, 1.4.1, 1.9.0, 2.0.0' }, play: true },
      { t: 'Tilde: patches only.', set: { req: '~1.2.3', list: '1.2.3, 1.2.8, 1.3.0, 1.9.0' }, play: true },
      { t: 'A 0.x crate: the minor number is the breaking one.', set: { req: '0.2.3', list: '0.2.1, 0.2.9, 0.3.0, 1.0.0' }, play: true },
      { t: 'Nothing fits: cargo reports an error.', set: { req: '3.0.0', list: '1.0.0, 2.5.0' }, play: true }
    ],
    frames(p) {
      const r = range(p.req), vs = String(p.list).split(',').map(s => s.trim()).filter(Boolean).slice(0, 7);
      const st = vs.map(() => 'unchecked');
      if (!r) return [{ vs, st, end: true, ok: false, msg: 'not a version', say: 'The requirement needs the form 1.2.3, with an optional ^, ~ or = in front.' }];
      const fmt = v => v.join('.');
      const fr = [{ vs, st: [...st], r, say: `${p.req} means at least ${fmt(r.lo)} and below ${fmt(r.hi)}.${r.op === '^' && r.lo[0] === 0 ? ' For 0.x versions the breaking number is the minor (or the patch for 0.0.x).' : ''}` }];
      let best = -1;
      vs.forEach((s, i) => {
        const v = ver(s);
        if (!v) { st[i] = 'bad'; fr.push({ vs, st: [...st], r, hot: i, say: `${s} is not a valid version, skipped.` }); return; }
        const ok = cmp(v, r.lo) >= 0 && cmp(v, r.hi) < 0;
        st[i] = ok ? 'ok' : 'no';
        if (ok && (best < 0 || cmp(v, ver(vs[best])) > 0)) best = i;
        fr.push({ vs, st: [...st], r, hot: i, say: `${s}: ${ok ? 'inside the range' : cmp(v, r.lo) < 0 ? 'too old' : 'too new, it could break your code'}.` });
      });
      if (best < 0) { fr.push({ vs, st: [...st], r, end: true, ok: false, msg: 'no matching version', say: `error: failed to select a version for the requirement ${p.req}. Nothing published fits the range.` }); return fr; }
      st[best] = 'pick';
      fr.push({ vs, st: [...st], r, end: true, ok: true, msg: vs[best], say: `Cargo picks the highest match, ${vs[best]}, and records it in Cargo.lock. Every later build uses ${vs[best]} until you run cargo update.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, n = f.vs.length;
      if (f.r) {
        D.text(z.g, `allowed: >= ${f.r.lo.join('.')} and < ${f.r.hi.join('.')}`, 16, 30, { s: 13, b: true, mono: true, c: c.ink });
      }
      f.vs.forEach((s, i) => {
        const x = 16 + i * 90, st = f.st[i];
        const fill = st === 'pick' ? CYP.tint(z, 'green', 0.55) : st === 'ok' ? CYP.tint(z, 'green', 0.22) : st === 'no' ? CYP.tint(z, 'red', 0.2) : st === 'bad' ? c.bg : c.surf;
        MLZ.rr(z.g, x, 70, 80, 60, 8, { fill, stroke: f.hot === i ? c.cv : c.ink2, w: f.hot === i ? 2 : 1 });
        D.text(z.g, s.length > 9 ? s.slice(0, 8) + '…' : s, x + 10, 98, { s: 12.5, b: true, mono: true, c: c.ink });
        D.text(z.g, { pick: 'chosen', ok: 'fits', no: 'outside', bad: 'invalid', unchecked: '' }[st], x + 10, 120, { s: 10.5, c: c.ink2 });
      });
      MLZ.rr(z.g, 16, 160, 300, 110, 8, { fill: c.surf, stroke: c.ink2, w: 1 });
      D.text(z.g, 'Cargo.lock', 28, 184, { s: 12, b: true, c: c.ink2 });
      D.text(z.g, '[[package]]', 28, 210, { s: 11.5, mono: true, c: c.ink });
      D.text(z.g, 'name = "some-crate"', 28, 230, { s: 11.5, mono: true, c: c.ink });
      D.text(z.g, `version = "${f.end && f.ok ? f.msg : '?'}"`, 28, 250, { s: 11.5, mono: true, c: c.ink });
      if (f.end) { banner(z, z.H - 44, f.ok ? `Locked to ${f.msg}` : 'error: ' + f.msg, f.ok); face(z, z.W - 40, z.H - 70, 13, f.ok ? 'happy' : 'sad'); }
    }
  });
})();

/* =====================================================================================================
   Pro 5.1  The cache: walking a grid row by row or column by column, counting slow trips to memory
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, face } = CYP;
  trace('rscache', {
    title: 'Cache lines: order matters',
    sub: 'The grid is stored row after row. Reading one cell fetches its whole cache line (a few neighbours) into the fast cache. The cache here is tiny: it remembers only the last few lines. Walk the grid both ways and compare the slow trips to main memory.',
    W: 660, H: 400,
    params: [
      { k: 'order', label: 'Walk order', type: 'select', v: 'rows', opts: [['rows', 'row by row: grid[r * N + c]'], ['cols', 'column by column: same index, loops swapped']] },
      { k: 'line', label: 'Cells per cache line', type: 'range', v: 4, min: 2, max: 8 },
      { k: 'slots', label: 'Lines the cache can hold', type: 'range', v: 2, min: 1, max: 8 }
    ],
    tips: [
      { t: 'Row by row: one miss per line.', set: { order: 'rows', line: 4, slots: 2 }, play: true },
      { t: 'Column by column: a miss almost every time.', set: { order: 'cols', line: 4, slots: 2 }, play: true },
      { t: 'A bigger cache can hold a whole column’s lines.', set: { order: 'cols', line: 4, slots: 8 }, play: true }
    ],
    frames(p) {
      const N = 8, L = +p.line, S = +p.slots, rows = p.order === 'rows';
      const cache = [], fr = [];
      let miss = 0, hit = 0;
      fr.push({ cache: [], cur: -1, miss, hit, say: `An ${N} × ${N} grid, ${N * N} cells in one long row of memory. Each cache line holds ${L} neighbouring cells, and the cache keeps the last ${S} line${S > 1 ? 's' : ''}.` });
      for (let a = 0; a < N; a++) for (let b = 0; b < N; b++) {
        const r = rows ? a : b, c = rows ? b : a, idx = r * N + c, ln = Math.floor(idx / L);
        const inCache = cache.includes(ln);
        if (inCache) hit++; else { miss++; cache.push(ln); if (cache.length > S) cache.shift(); }
        const show = idx < 6 || (a === 0 && b < 6) || (a === 1 && b < 2);
        fr.push({ cache: [...cache], cur: idx, miss, hit, fast: inCache, quiet: !show, say: `grid[${r}][${c}] is cell ${idx}, in line ${ln}. ${inCache ? 'Already in the cache: fast.' : 'Not in the cache: a slow trip to main memory fetches line ' + ln + '.'}` });
      }
      const keep = fr.filter((f, i) => i < 14 || i === fr.length - 1);
      keep.push({ cache: [...cache], cur: -1, miss, hit, end: true, ok: miss <= N * N / L + 1, say: `Done: ${miss} slow trips and ${hit} fast reads. ${rows ? 'Row by row uses every cell of each fetched line, so only one trip per line.' : miss > N * N / L + 1 ? 'Column by column jumps a whole row each step, so the line is thrown out before its neighbours are used.' : 'The cache was big enough to keep all the lines of a column, so neighbours were still there.'} Real machines have 64 byte lines and much bigger caches, but grids are much bigger too.` });
      return keep;
    },
    paint(z, f) {
      const c = z.col, N = 8, L = +z.p.line, s = 34;
      D.text(z.g, 'grid (stored row after row)', 16, 22, { s: 11.5, b: true, c: c.ink2 });
      for (let i = 0; i < N * N; i++) {
        const r = Math.floor(i / N), cc = i % N, x = 16 + cc * s, y = 30 + r * s, ln = Math.floor(i / L);
        const cached = f.cache.includes(ln);
        MLZ.rr(z.g, x, y, s - 3, s - 3, 4, { fill: f.cur === i ? (f.fast ? CYP.tint(z, 'green', 0.6) : CYP.tint(z, 'red', 0.5)) : cached ? CYP.tint(z, 'blue', 0.22) : c.surf, stroke: c.line, w: 1 });
        D.text(z.g, String(i), x + 6, y + 20, { s: 10, mono: true, c: c.ink2 });
      }
      const x0 = 310;
      D.text(z.g, 'cache', x0, 22, { s: 11.5, b: true, c: c.ink2 });
      f.cache.forEach((ln, k) => {
        MLZ.rr(z.g, x0, 30 + k * 24, 330, 20, 5, { fill: CYP.tint(z, 'blue', 0.22), stroke: c.cv, w: 1 });
        D.text(z.g, `line ${ln}: cells ${ln * L} to ${ln * L + L - 1}`, x0 + 10, 44 + k * 24, { s: 11, mono: true, c: c.ink });
      });
      D.text(z.g, `slow trips: ${f.miss}`, x0, 250, { s: 15, b: true, mono: true, c: c.ink });
      D.text(z.g, `fast reads: ${f.hit}`, x0, 278, { s: 15, b: true, mono: true, c: c.ink });
      if (f.end) { banner(z, z.H - 44, f.ok ? 'Cache friendly' : 'Cache misses everywhere', f.ok); face(z, z.W - 40, 266, 13, f.ok ? 'happy' : 'sad'); }
    }
  });
})();

/* =====================================================================================================
   Pro 5.2  Typestate: each method exists only on one state, so a wrong order never compiles
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, face } = CYP;
  const STATES = ['Unpaid', 'Paid', 'Shipped'];
  const METHODS = { pay: ['Unpaid', 'Paid'], ship: ['Paid', 'Shipped'], track: ['Shipped', 'Shipped'], cancel: ['Unpaid', null] };
  trace('rstypestate', {
    title: 'The compiler follows the order',
    sub: 'Type a chain of method calls after Order::new(42), separated by dots or commas. Each method exists only on one state type: pay on Order&lt;Unpaid&gt;, ship on Order&lt;Paid&gt;, track on Order&lt;Shipped&gt;, cancel on Order&lt;Unpaid&gt;. The compiler checks every step before the program ever runs.',
    W: 660, H: 380,
    params: [{ k: 'calls', label: 'Order::new(42) then', type: 'text', v: 'pay, ship, track' }],
    tips: [
      { t: 'The right order.', set: { calls: 'pay, ship, track' }, play: true },
      { t: 'Shipping before paying.', set: { calls: 'ship' }, play: true },
      { t: 'Paying twice.', set: { calls: 'pay, pay' }, play: true },
      { t: 'Cancel consumes the order: nothing is left to ship.', set: { calls: 'cancel, ship' }, play: true }
    ],
    frames(p) {
      const calls = String(p.calls).split(/[.,\s]+/).map(s => s.replace(/\(\)$/, '')).filter(Boolean).slice(0, 6);
      let st = 'Unpaid';
      const done = [];
      const fr = [{ st, done: [], say: 'Order::new(42) returns an Order<Unpaid>. Only methods in impl Order<Unpaid> can be called on it.' }];
      for (const m of calls) {
        const rule = METHODS[m];
        if (st === null) { fr.push({ st, done: [...done], bad: m, end: true, ok: false, err: `E0599: no method named ${m} found for unit type ()`, say: `cancel returned nothing, the order is gone, so .${m}() has nothing to be called on. Compile error, the program never runs.` }); return fr; }
        if (!rule) { fr.push({ st, done: [...done], bad: m, end: true, ok: false, err: `E0599: no method named ${m} found`, say: `There is no method called ${m} on any state. Compile error.` }); return fr; }
        if (rule[0] !== st) { fr.push({ st, done: [...done], bad: m, end: true, ok: false, err: `E0599: no method named ${m} found for Order<${st}>`, say: `.${m}() only exists on Order<${rule[0]}>, but this value is an Order<${st}>. The compiler stops here with E0599, before any customer is affected.` }); return fr; }
        done.push(m); st = rule[1];
        fr.push({ st, done: [...done], hot: m, say: m === 'track' ? 'track borrows the Order<Shipped> and returns where it is. The state stays Shipped.' : m === 'cancel' ? 'cancel takes the Order<Unpaid> by value and returns (). The order no longer exists.' : `.${m}() takes self by value and returns an Order<${st}>. The old value is moved, so it cannot be used again.` });
      }
      fr.push({ st, done: [...done], end: true, ok: true, say: `Every call matched its state. The program compiles. At run time there are no state checks at all, the type did the work, and PhantomData takes 0 bytes.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      STATES.forEach((s, i) => {
        const x = 40 + i * 210, on = f.st === s;
        MLZ.rr(z.g, x, 60, 146, 60, 12, { fill: on ? CYP.tint(z, 'yellow', 0.5) : c.surf, stroke: on ? c.cv : c.ink2, w: on ? 2 : 1 });
        D.text(z.g, `Order<${s}>`, x + 12, 96, { s: 13, b: true, mono: true, c: c.ink });
        if (i < 2) { D.arrow(z.g, x + 148, 90, x + 208, 90, c.cv, 1.4); D.text(z.g, i === 0 ? '.pay()' : '.ship()', x + 152, 80, { s: 11, mono: true, c: c.ink2 }); }
      });
      D.text(z.g, '.track() stays', 470, 140, { s: 11, mono: true, c: c.ink2 });
      D.text(z.g, '.cancel() ends it', 40, 140, { s: 11, mono: true, c: c.ink2 });
      D.text(z.g, 'calls so far', 40, 180, { s: 11.5, b: true, c: c.ink2 });
      const line = 'Order::new(42)' + f.done.map(m => `.${m}()`).join('') + (f.bad ? `.${f.bad}()` : '');
      D.text(z.g, line.length > 70 ? '…' + line.slice(-69) : line, 40, 206, { s: 12, mono: true, c: c.ink });
      if (f.err) D.text(z.g, 'error[' + f.err.split(':')[0] + ']:' + f.err.split(':').slice(1).join(':'), 40, 240, { s: 11.5, b: true, mono: true, c: c.ink });
      if (f.end) { banner(z, z.H - 44, f.ok ? 'Compiles' : 'Does not compile', f.ok); face(z, z.W - 40, 30, 12, f.ok ? 'happy' : 'sad'); }
    }
  });
})();

/* =====================================================================================================
   Pro 5.3  A GPIO output register: masks set, clear and toggle single bits, and pin 5 drives an LED
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, face } = CYP;
  const b8 = v => v.toString(2).padStart(8, '0');
  trace('rsnostd', {
    title: 'Flipping bits in a register',
    sub: 'An 8 bit output register: each bit drives one pin, and an LED hangs on pin 5. Type operations like set 5, clear 2, toggle 5 or test 0. Each one builds a mask with 1 &lt;&lt; n and combines it with the register.',
    W: 660, H: 380,
    params: [
      { k: 'ops', label: 'Operations, comma separated', type: 'text', v: 'set 5, set 0, set 2, clear 2, toggle 5, test 0' },
      { k: 'start', label: 'Starting value', type: 'range', v: 0, min: 0, max: 255 }
    ],
    tips: [
      { t: 'The steps from the bits example.', set: { ops: 'set 5, set 0, set 2, clear 2, toggle 5, test 0', start: 0 }, play: true },
      { t: 'Blink: toggle pin 5 four times.', set: { ops: 'toggle 5, toggle 5, toggle 5, toggle 5', start: 0 }, play: true },
      { t: 'Clearing a bit leaves the others alone.', set: { ops: 'clear 7, clear 0', start: 255 }, play: true }
    ],
    frames(p) {
      let v = +p.start & 255;
      const ops = String(p.ops).split(',').map(s => s.trim().toLowerCase()).filter(Boolean).slice(0, 8);
      const fr = [{ v, say: `The register starts at ${b8(v)} (${v}). The LED on pin 5 is ${v & 32 ? 'on' : 'off'}.` }];
      for (const op of ops) {
        const m = op.match(/^(set|clear|toggle|test)\s+([0-7])$/);
        if (!m) { fr.push({ v, bad: true, say: `"${op}" is not understood. Use set, clear, toggle or test with a pin from 0 to 7.` }); continue; }
        const n = +m[2], mask = 1 << n, old = v;
        if (m[1] === 'set') v |= mask;
        if (m[1] === 'clear') v &= ~mask & 255;
        if (m[1] === 'toggle') v ^= mask;
        const code = { set: `reg |= 1 << ${n}`, clear: `reg &= !(1 << ${n})`, toggle: `reg ^= 1 << ${n}`, test: `reg & (1 << ${n}) != 0` }[m[1]];
        const maskShown = m[1] === 'clear' ? b8(~mask & 255) : b8(mask);
        fr.push({ v, old, n, mask: maskShown, code, hot: n, say: m[1] === 'test' ? `${code} is ${(v & mask) !== 0}. Testing reads the bit and changes nothing.` : `${code}: mask ${maskShown}. ${b8(old)} becomes ${b8(v)}. Only bit ${n} can change.` });
      }
      fr.push({ v, end: true, ok: true, say: `Final value ${b8(v)} (${v}). The LED is ${v & 32 ? 'on' : 'off'}. On a real chip this is one write_volatile to the register’s address.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      D.text(z.g, 'bit', 16, 46, { s: 11, b: true, c: c.ink2 });
      for (let i = 0; i < 8; i++) {
        const bit = 7 - i, x = 60 + i * 62, on = (f.v >> bit) & 1;
        MLZ.rr(z.g, x, 60, 54, 54, 8, { fill: f.hot === bit ? CYP.tint(z, 'yellow', 0.55) : on ? CYP.tint(z, 'blue', 0.3) : c.surf, stroke: f.hot === bit ? c.cv : c.ink2, w: f.hot === bit ? 2 : 1 });
        D.text(z.g, String(on), x + 21, 94, { s: 18, b: true, mono: true, c: c.ink });
        D.text(z.g, String(bit), x + 23, 48, { s: 11, mono: true, c: c.ink2 });
      }
      if (f.mask) {
        D.text(z.g, 'mask', 16, 140, { s: 11, b: true, c: c.ink2 });
        f.mask.split('').forEach((d, i) => D.text(z.g, d, 60 + i * 62 + 22, 140, { s: 13, b: true, mono: true, c: c.cv }));
        D.text(z.g, f.code, 60, 180, { s: 13, b: true, mono: true, c: c.ink });
      }
      const lit = (f.v >> 5) & 1, lx = 120, ly = 240;
      z.g.save(); z.g.beginPath(); z.g.arc(lx, ly, 20, 0, Math.PI * 2); z.g.fillStyle = lit ? CYP.tint(z, 'yellow', 0.95) : c.bg; z.g.fill(); z.g.strokeStyle = c.ink2; z.g.lineWidth = 1.2; z.g.stroke(); z.g.restore();
      D.text(z.g, `LED on pin 5: ${lit ? 'on' : 'off'}`, lx + 32, ly + 5, { s: 12, b: true, c: c.ink });
      D.text(z.g, `value ${f.v}`, 470, ly + 5, { s: 14, b: true, mono: true, c: c.ink });
      if (f.end) { banner(z, z.H - 44, `Register ${b8(f.v)}`, true); face(z, z.W - 40, 30, 12, 'happy'); }
    }
  });
})();

/* =====================================================================================================
   Pro 5.4  The release train: nightly, then 6 weeks on beta, then stable. Dates are the real release dates
   from Rust's RELEASES.md, and the headline features are taken from the same file.
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, face } = CYP;
  const REL = {
    85: ['2025-02-20', 'Edition 2024 and async closures'], 86: ['2025-04-03', 'Trait upcasting: &dyn Pet becomes &dyn Animal'],
    87: ['2025-05-15', 'std::io::pipe, Vec::extract_if, asm goto'], 88: ['2025-06-26', 'let chains in edition 2024, naked functions'],
    89: ['2025-08-07', 'An underscore can stand for a const argument: [u8; _]'], 90: ['2025-09-18', 'The faster lld linker by default on x86_64 Linux'],
    91: ['2025-10-30', 'Windows on ARM (aarch64-pc-windows-msvc) becomes Tier 1'], 92: ['2025-12-11', 'Never type fallback lints become errors, ready for !'],
    93: ['2026-01-22', 'C style variadic functions for the system ABI, asm cfg'], 94: ['2026-03-05', 'array_windows, LazyLock::get, Unicode 17'],
    95: ['2026-04-16', 'if let guards in match arms, Cargo config include'], 96: ['2026-05-28', 'assert_matches! and debug_assert_matches!'],
    97: ['2026-07-09', 'Integer bit methods like bit_width and highest_one'], 98: ['2026-08-20', 'bool::ok_or, Option::map_or_default'],
    99: ['2026-10-01', 'Defining C variadic functions, a built in debug profile in Cargo'], 100: ['2026-11-12', 'The never type ! and custom allocators are stable']
  };
  const DAY = 86400000;
  const d = s => Date.parse(s + 'T00:00:00Z');
  const fmt = t => new Date(t).toUTCString().slice(5, 16);
  trace('rsrelease', {
    title: 'The six week release train',
    sub: 'Pick a Rust version from 1.85 to 1.100. Every change rides the same train: it lands on nightly, spends six weeks on beta, and then ships as stable. The dates are the real release dates.',
    W: 660, H: 380,
    params: [{ k: 'v', label: 'Rust version 1.', type: 'range', v: 100, min: 85, max: 100 }],
    tips: [
      { t: 'Edition 2024 arrives.', set: { v: 85 }, play: true },
      { t: 'let chains land.', set: { v: 88 }, play: true },
      { t: 'The newest release.', set: { v: 100 }, play: true }
    ],
    frames(p) {
      const v = Math.max(85, Math.min(100, Math.round(+p.v))), [date, what] = REL[v], st = d(date);
      const beta = st - 42 * DAY, night = st - 84 * DAY, next = st + 42 * DAY;
      const years = ((st - d('2015-05-15')) / (365.25 * DAY)).toFixed(1);
      const base = { v, st, beta, night, next, what };
      return [
        { ...base, at: 0, say: `Rust 1.${v}.0 starts on the master branch. From ${fmt(night)} every merged change is built each night as nightly. Only nightly may use unstable features behind #![feature].` },
        { ...base, at: 1, say: `On ${fmt(beta)} the master branch is copied to beta, the same day 1.${v - 1} ships. For six weeks only bug fixes go in, and crater tests the beta against every public crate.` },
        { ...base, at: 2, say: `On ${fmt(st)} beta becomes stable 1.${v}.0. You get it with rustup update. Headline: ${what}.` },
        { ...base, at: 3, end: true, ok: true, say: `Release number ${v} since 1.0 on 15 May 2015, ${years} years earlier. The next stable, 1.${v + 1}.0, is due on ${fmt(next)}. A new release every six weeks, no matter what.` }
      ];
    },
    paint(z, f) {
      const c = z.col, x0 = 120, x1 = 620, t0 = f.night, t1 = f.next;
      const X = t => x0 + (t - t0) / (t1 - t0) * (x1 - x0);
      const lanes = [['nightly', 70, 'purple'], ['beta', 130, 'orange'], ['stable', 190, 'green']];
      lanes.forEach(([n, y, col], i) => {
        D.text(z.g, n, 20, y + 5, { s: 13, b: true, mono: true, c: c.ink });
        D.line(z.g, x0, y, x1, y, c.line, 2);
        if (f.at >= i) MLZ.rr(z.g, i === 0 ? X(f.night) : i === 1 ? X(f.beta) : X(f.st), y - 13, i === 2 ? x1 - X(f.st) : 42 / 126 * (x1 - x0), 26, 6, { fill: CYP.tint(z, col, i === f.at ? 0.55 : 0.25), stroke: c.ink2, w: 1 });
      });
      [[f.night, 'master'], [f.beta, 'beta cut'], [f.st, `1.${f.v}.0`], [f.next, `1.${f.v + 1}.0`]].forEach(([t, l], i) => {
        const x = X(t);
        D.line(z.g, x, 40, x, 210, c.line, 1);
        D.text(z.g, l, x, 236, { a: i === 3 ? 'right' : i === 0 ? 'left' : 'center', s: 11.5, b: true, mono: true, c: c.ink });
        D.text(z.g, fmt(t), x, 254, { a: i === 3 ? 'right' : i === 0 ? 'left' : 'center', s: 10.5, c: c.ink2 });
      });
      if (f.at < 3) {
        const tx = f.at === 0 ? X(f.night) + 21 : f.at === 1 ? X(f.beta) + 21 : X(f.st) + 21, ty = lanes[f.at][1];
        z.g.save(); z.g.beginPath(); z.g.arc(tx, ty, 9, 0, Math.PI * 2); z.g.fillStyle = c.cv; z.g.fill(); z.g.restore();
      }
      D.text(z.g, '6 weeks', (X(f.beta) + X(f.st)) / 2, 108, { a: 'center', s: 11, c: c.ink2 });
      if (f.at >= 2) D.text(z.g, f.what, 20, 290, { s: MLZ.fit(z.g, f.what, 620, 13), b: true, c: c.ink });
      if (f.end) { banner(z, z.H - 44, `Rust 1.${f.v}.0 is stable`, true); face(z, z.W - 40, 24, 12, 'happy'); }
    }
  });
})();

/* =====================================================================================================
   Pro 5.5  A learning path to a Rust job: the shared core, the chapters a role needs, and a portfolio project.
   Hours are a rough plan (3 hours per foundation chapter, 4 per later chapter with its labs, 20 for the project).
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, face } = CYP;
  const CORE = [['Foundations', 6, 3], ['Ownership', 6, 4], ['Abstractions', 8, 4]];
  const ROLES = {
    'Backend web': [['Smart pointers', 'Threads', 'Shared state', 'Async', 'serde', 'Web', 'Databases', 'Cargo'], 'A REST API with axum and SQLite, deployed in a container'],
    'Command line tools': [['Smart pointers', 'Threads', 'CLI tools', 'serde', 'Cargo', 'Performance'], 'A grep like search tool published on crates.io'],
    'Embedded devices': [['Smart pointers', 'Unsafe', 'Macros', 'Design', 'Performance', 'Embedded'], 'A temperature logger on a Raspberry Pi Pico with Embassy'],
    'WebAssembly': [['Smart pointers', 'serde', 'WebAssembly', 'Cargo', 'Performance'], 'An image filter that runs in the browser'],
    'Systems and infrastructure': [['Smart pointers', 'Threads', 'Shared state', 'Async', 'Unsafe', 'Macros', 'Design', 'Performance'], 'A small key value store that speaks over TCP']
  };
  trace('rspath', {
    title: 'Your path to a Rust job',
    sub: 'Pick the kind of Rust work you want and how many hours a week you can study. The path shows the shared core every Rust developer needs, the chapters that role adds, and a project to show employers.',
    W: 660, H: 380,
    params: [
      { k: 'role', label: 'I want to work on', type: 'select', v: 'Backend web', opts: Object.keys(ROLES).map(k => [k, k]) },
      { k: 'hours', label: 'Hours per week', type: 'range', v: 8, min: 2, max: 30 }
    ],
    tips: [
      { t: 'Backend web, 8 hours a week.', set: { role: 'Backend web', hours: 8 }, play: true },
      { t: 'Embedded, weekends only.', set: { role: 'Embedded devices', hours: 4 }, play: true },
      { t: 'Full time study for command line tools.', set: { role: 'Command line tools', hours: 30 }, play: true }
    ],
    frames(p) {
      const role = ROLES[p.role] ? p.role : 'Backend web', [extra, project] = ROLES[role], hw = Math.max(1, +p.hours || 8);
      const nodes = [], fr = [];
      let hrs = 0;
      CORE.forEach(([n, k, h], i) => {
        hrs += k * h; nodes.push({ n: `${n} (${k})`, kind: 'core' });
        fr.push({ nodes: nodes.slice(), hrs, say: [`Everyone starts with the ${k} Foundations chapters: install, variables, types, functions and control flow. About ${k * h} hours.`, `Then the ${k} Ownership chapters: ownership, borrowing, structs, enums, collections and errors. This is the part that makes Rust Rust. About ${k * h} hours.`, `Then the ${k} Abstractions chapters: modules, generics, traits, lifetimes, closures, iterators, testing and patterns. About ${k * h} hours.`][i] });
      });
      extra.forEach(n => nodes.push({ n, kind: 'role' }));
      hrs += extra.length * 4;
      fr.push({ nodes: nodes.slice(), hrs, say: `${role} adds ${extra.length} chapters: ${extra.join(', ')}. About ${extra.length * 4} hours with their labs.` });
      nodes.push({ n: 'Project', kind: 'proj' }); hrs += 20;
      fr.push({ nodes: nodes.slice(), hrs, project, say: `Finish with a portfolio project: ${project}. Put it on GitHub with tests, a README and CI. About 20 hours.` });
      const weeks = Math.ceil(hrs / hw);
      fr.push({ nodes: nodes.slice(), hrs, project, weeks, end: true, say: `About ${hrs} hours in all. At ${hw} hours a week that is roughly ${weeks} weeks, about ${(weeks / 4.35).toFixed(1)} months. A rough plan: some people go faster, and that is fine too.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, n = f.nodes.length, per = 7;
      const at = i => { const row = Math.floor(i / per), col = row % 2 === 0 ? i % per : per - 1 - (i % per); return [60 + col * 90, 70 + row * 110]; };
      for (let i = 1; i < n; i++) { const [a, b] = at(i - 1), [x, y] = at(i); D.line(z.g, a, b, x, y, c.line, 2.5); }
      f.nodes.forEach((nd, i) => {
        const [x, y] = at(i);
        z.g.save(); z.g.beginPath(); z.g.arc(x, y, 16, 0, Math.PI * 2);
        z.g.fillStyle = CYP.tint(z, nd.kind === 'core' ? 'blue' : nd.kind === 'role' ? 'purple' : 'green', i === n - 1 ? 0.7 : 0.35);
        z.g.fill(); z.g.strokeStyle = c.ink2; z.g.lineWidth = 1.2; z.g.stroke(); z.g.restore();
        D.text(z.g, String(i + 1), x, y + 5, { a: 'center', s: 12, b: true, c: c.ink });
        D.text(z.g, nd.n, x, y < 100 ? y - 24 : y + 34, { a: 'center', s: MLZ.fit(z.g, nd.n, 86, 11), c: c.ink });
      });
      if (f.project) D.text(z.g, 'Project: ' + f.project, 24, 290, { s: MLZ.fit(z.g, 'Project: ' + f.project, 610, 12.5), b: true, c: c.ink });
      D.text(z.g, `${f.hrs} hours so far`, 24, 314, { s: 12, b: true, mono: true, c: c.ink2 });
      if (f.end) { banner(z, z.H - 44, `About ${f.weeks} weeks to job ready`, true); face(z, z.W - 40, 300, 12, 'happy'); }
    }
  });
})();

/* ===== Building abstractions 2.9: can this trait be used as dyn? ===== */
(() => {
  const { trace, D } = MLZ;
  const { codePanel } = RSZ;
  const { banner } = CYP;
  trace('rsdyncheck', {
    title: 'Can this trait be a dyn Trait?',
    sub: 'Tick what the trait has. The compiler checks each method for a vtable slot, the way it decides E0038.',
    W: 660, H: 390,
    params: [
      { k: 'selfret', label: 'a method fn dup(&self) -> Self', type: 'check', v: true },
      { k: 'sized', label: '... and that method has where Self: Sized', type: 'check', v: false },
      { k: 'generic', label: 'a generic method fn feed&lt;T&gt;(&amp;self, t: T)', type: 'check', v: false },
      { k: 'noself', label: 'a function with no self: fn new() -> Self where Self: Sized', type: 'check', v: false },
      { k: 'konst', label: 'an associated const MAX: u32', type: 'check', v: false }
    ],
    tips: [
      { t: 'A method that returns Self blocks dyn.', set: { selfret: true, sized: false, generic: false, noself: false, konst: false }, play: true },
      { t: 'Add where Self: Sized to that method.', set: { selfret: true, sized: true, generic: false, noself: false, konst: false }, play: true },
      { t: 'A generic method blocks dyn too.', set: { selfret: false, sized: false, generic: true, noself: true, konst: false }, play: true }
    ],
    frames(p) {
      const on = k => p[k] === true || p[k] === 'true';
      const lines = ['trait Shape {', '    fn area(&self) -> f64;'];
      const checks = [{ line: 1, ok: true, slot: 'area', why: '<code>area(&amp;self)</code> takes self through a pointer and returns a known size. It gets a vtable slot.' }];
      if (on('selfret')) { lines.push(`    fn dup(&self) -> Self${on('sized') ? ' where Self: Sized' : ''};`); checks.push(on('sized') ? { line: lines.length - 1, ok: true, skip: true, why: '<code>dup</code> returns Self, but <code>where Self: Sized</code> leaves it out of the vtable. It still works on concrete types.' } : { line: lines.length - 1, ok: false, why: '<code>dup</code> returns Self. Behind dyn the size of Self is unknown, so it cannot have a vtable slot.' }); }
      if (on('generic')) { lines.push('    fn feed<T>(&self, t: T);'); checks.push({ line: lines.length - 1, ok: false, why: '<code>feed&lt;T&gt;</code> is generic. It would need one slot for every possible T, and a vtable is a fixed table.' }); }
      if (on('noself')) { lines.push('    fn new() -> Self where Self: Sized;'); checks.push({ line: lines.length - 1, ok: true, skip: true, why: '<code>new()</code> has no self, but <code>where Self: Sized</code> excludes it, so it is allowed.' }); }
      if (on('konst')) { lines.push('    const MAX: u32;'); checks.push({ line: lines.length - 1, ok: false, why: 'An associated const belongs to each type, not to a value, so it cannot be read through a dyn pointer.' }); }
      lines.push('}');
      const fr = [{ lines, k: 0, hl: -1, slots: [], say: 'To build <code>Box&lt;dyn Shape&gt;</code>, the compiler must make one vtable for every type: a fixed list of function pointers.' }];
      const slots = [];
      let bad = 0;
      checks.forEach((ch, i) => { if (ch.ok && !ch.skip) slots.push(ch.slot); if (!ch.ok) bad++; fr.push({ lines, k: i + 1, hl: ch.line, badl: ch.ok ? -1 : ch.line, slots: [...slots], say: ch.why }); });
      fr.push({ lines, k: checks.length, hl: -1, slots, end: true, ok: !bad, say: bad ? `error[E0038]: the trait Shape is not dyn compatible. ${bad} part${bad > 1 ? 's' : ''} cannot fit in a vtable. Add <code>where Self: Sized</code> to those methods, or move them to another trait.` : `Shape is dyn compatible. Its vtable has ${slots.length} method slot${slots.length > 1 ? 's' : ''} plus size, alignment and drop.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      codePanel(z, 16, 16, 400, f.lines, f.hl, { bad: f.badl });
      D.text(z.g, 'vtable for Circle', 440, 30, { s: 12, b: true, c: c.ink2 });
      ['drop', 'size', 'align', ...f.slots].forEach((s, i) => {
        MLZ.rr(z.g, 440, 40 + i * 32, 200, 26, 6, { fill: CYP.tint(z, i < 3 ? 'blue' : 'green', i < 3 ? 0.1 : 0.25), stroke: c.line, w: 1 });
        D.text(z.g, i < 3 ? s : `fn ${s}`, 452, 58 + i * 32, { s: 12, mono: true, c: c.ink });
      });
      if (f.end) banner(z, z.H - 44, f.ok ? 'dyn Shape is allowed' : 'error[E0038]: not dyn compatible', f.ok);
    }
  });
})();

/* ===== Memory and concurrency 3.7: a derive macro turns tokens into an impl ===== */
(() => {
  const { trace, D } = MLZ;
  const { codePanel } = RSZ;
  const { banner } = CYP;
  trace('rstokens', {
    title: 'Inside #[derive(Describe)]',
    sub: 'Write a struct with named fields. Step through what the procedural macro receives, what syn builds from it, and the impl that quote! writes back.',
    W: 660, H: 470,
    params: [{ k: 'src', label: 'The struct', type: 'area', v: 'struct Order {\n    id: u32,\n    item: String,\n    paid: bool,\n}' }],
    tips: [{ t: 'Play it for the Order struct.', play: true }, { t: 'Try a struct with two fields.', set: { src: 'struct Point {\n    x: i32,\n    y: i32,\n}' }, play: true }],
    frames(p) {
      const src = String(p.src);
      const m = /struct\s+([A-Z]\w*)\s*\{([\s\S]*)\}/.exec(src);
      if (!m) throw new Error('Write struct Name { field: Type, ... } with a capital letter at the start of the name.');
      const name = m[1];
      const fields = m[2].split(',').map(s => s.trim()).filter(Boolean).slice(0, 6).map(s => { const [f, t] = s.split(':').map(x => x && x.trim()); if (!f || !t || !/^[a-z_]\w*$/.test(f)) throw new Error(`"${s}" should look like name: Type`); return [f, t]; });
      const toks = ['struct', name, '{', ...fields.flatMap(([f, t]) => [f, ':', t, ',']), '}'];
      const fr = [{ stage: 0, toks: [], tree: [], out: [], say: `The compiler sees <code>#[derive(Describe)]</code> on ${name} and calls the derive function in the proc-macro crate, while it compiles your crate.` }];
      fr.push({ stage: 1, toks, tree: [], out: [], say: `The function receives a <b>TokenStream</b>: ${toks.length} tokens, just words and symbols, with no meaning yet.` });
      fr.push({ stage: 2, toks, tree: [`DeriveInput  ident: ${name}`], out: [], say: '<code>syn::parse_macro_input!</code> turns the tokens into a tree, a <code>DeriveInput</code> with the name of the type.' });
      const tree = [`DeriveInput  ident: ${name}`, '  Data::Struct  Fields::Named'];
      fields.forEach(([f, t], i) => { tree.push(`    field ${f}: ${t}`); fr.push({ stage: 2, toks, tree: [...tree], out: [], say: `Field ${i + 1}: syn gives its name <code>${f}</code> and its type <code>${t}</code>.` }); });
      const out = [`impl ${name} {`, '    pub fn describe(&self) -> String {', `        let mut s = String::from("${name}");`, '        s.push_str(" {");'];
      fr.push({ stage: 3, toks, tree, out: [...out], say: '<code>quote!</code> starts writing new Rust code. <code>#name</code> inside quote! is replaced by the real name.' });
      fields.forEach(([f]) => { out.push(`        s.push_str(&format!(" {}={:?}", "${f}", self.${f}));`); fr.push({ stage: 3, toks, tree, out: [...out], hl: out.length - 1, say: `The repetition <code>#( ... )*</code> writes one line for the field <code>${f}</code>.` }); });
      out.push('        s.push_str(" }");', '        s', '    }', '}');
      fr.push({ stage: 4, toks, tree, out, end: true, say: `The new impl goes back to the compiler as tokens and is compiled with the rest of your code. One derive line wrote ${out.length} lines. <code>cargo expand</code> shows them.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      D.text(z.g, '1  TokenStream in', 16, 24, { s: 12, b: true, c: f.stage === 1 ? c.cv : c.ink2 });
      let x = 16, y = 34;
      f.toks.forEach(t => { const w = Math.max(22, t.length * 8 + 12); if (x + w > 316) { x = 16; y += 28; } MLZ.rr(z.g, x, y, w, 22, 5, { fill: CYP.tint(z, 'blue', 0.14), stroke: c.line, w: 1 }); D.text(z.g, t, x + w / 2, y + 15, { a: 'center', s: 11, mono: true, c: c.ink }); x += w + 4; });
      D.text(z.g, '2  syn tree', 340, 24, { s: 12, b: true, c: f.stage === 2 ? c.cv : c.ink2 });
      f.tree.forEach((t, i) => D.text(z.g, t, 340, 46 + i * 20, { s: MLZ.fit(z.g, t, 300, 11.5, { mono: true }), mono: true, c: c.ink }));
      D.text(z.g, '3  quote! writes the impl', 16, 214, { s: 12, b: true, c: f.stage >= 3 ? c.cv : c.ink2 });
      if (f.out.length) codePanel(z, 16, 222, 628, f.out.slice(-13), f.hl != null ? f.hl - Math.max(0, f.out.length - 13) : -1, { s: 11, lh: 17 });
    }
  });
})();

/* ===== Real world Rust 4.7: buffered writes save system calls ===== */
(() => {
  const { trace, D } = MLZ;
  const { banner } = CYP;
  trace('rsbufio', {
    title: 'Why BufWriter is faster',
    sub: 'Each write to a File is a system call, a trip into the operating system. BufWriter collects bytes in memory and makes one trip when the buffer is full.',
    W: 660, H: 360,
    params: [
      { k: 'lines', label: 'Lines to write', type: 'range', v: 12, min: 1, max: 40 },
      { k: 'len', label: 'Bytes per line', type: 'range', v: 20, min: 4, max: 60 },
      { k: 'cap', label: 'Buffer size (bytes)', type: 'range', v: 64, min: 16, max: 256, step: 16 },
      { k: 'buf', label: 'Use BufWriter', type: 'check', v: true }
    ],
    tips: [{ t: 'With a buffer: few trips.', set: { buf: true }, play: true }, { t: 'Without a buffer: one trip per line.', set: { buf: false }, play: true }],
    frames(p) {
      const n = +p.lines, len = +p.len, cap = +p.cap, buf = p.buf === true || p.buf === 'true';
      let fill = 0, calls = 0, written = 0;
      const fr = [{ i: 0, fill, calls, written, cap, say: `The program writes ${n} lines of ${len} bytes, ${n * len} bytes in all.` }];
      for (let i = 1; i <= n; i++) {
        let msg;
        if (!buf) { calls++; written += len; msg = `Line ${i}: <code>file.write_all</code> goes straight to the operating system. System call number ${calls}.`; }
        else if (len >= cap) { if (fill) { calls++; written += fill; fill = 0; } calls++; written += len; msg = `Line ${i} is as big as the buffer, so BufWriter sends what it holds, then this line directly. ${calls} calls so far.`; }
        else if (fill + len > cap) { calls++; written += fill; fill = len; msg = `Line ${i} does not fit, so BufWriter flushes its buffer in one system call (number ${calls}) and keeps the new line in memory.`; }
        else { fill += len; msg = `Line ${i} is copied into the buffer in memory. No system call. Buffer: ${fill} of ${cap} bytes.`; }
        fr.push({ i, fill, calls, written, cap, say: msg });
      }
      if (buf && fill) { calls++; written += fill; fill = 0; fr.push({ i: n, fill, calls, written, cap, say: `The BufWriter is flushed (or dropped) and the last bytes go out in system call number ${calls}.` }); }
      fr.push({ i: n, fill, calls, written, cap, end: true, buf, say: buf ? `${calls} system calls instead of ${n}. The default BufWriter buffer is 8 KB, so real programs save far more.` : `${calls} system calls, one per line. Each one costs far more than copying bytes in memory. Turn on BufWriter.` });
      return fr;
    },
    paint(z, f) {
      const c = z.col, W = 620;
      D.text(z.g, 'your program', 20, 28, { s: 12, b: true, c: c.ink2 });
      D.text(z.g, 'buffer in memory', 20, 88, { s: 12, b: true, c: c.ink2 });
      MLZ.rr(z.g, 20, 96, W, 30, 6, { fill: c.surf, stroke: c.line, w: 1.2 });
      if (f.fill) MLZ.rr(z.g, 20, 96, W * Math.min(1, f.fill / f.cap), 30, 6, { fill: CYP.tint(z, 'blue', 0.35) });
      D.text(z.g, `${f.fill} / ${f.cap} bytes`, 30 + W / 2, 116, { a: 'center', s: 12, mono: true, c: c.ink });
      D.text(z.g, 'line ' + f.i, 20, 56, { s: 12.5, mono: true, c: c.ink });
      D.text(z.g, 'operating system (file on disk)', 20, 170, { s: 12, b: true, c: c.ink2 });
      for (let k = 0; k < Math.min(f.calls, 40); k++) MLZ.rr(z.g, 20 + (k % 20) * 31, 180 + Math.floor(k / 20) * 30, 26, 24, 5, { fill: CYP.tint(z, 'orange', 0.35), stroke: c.line, w: 1 });
      D.text(z.g, `system calls: ${f.calls}   bytes in the file: ${f.written}`, 20, 260, { s: 13, b: true, mono: true, c: c.ink });
      if (f.end) banner(z, z.H - 44, f.buf ? `${f.calls} trips to the OS` : `${f.calls} trips, one per line`, f.buf);
    }
  });
})();

/* =====================================================================================================
   Axum in production A.1  Extractors read a request one part at a time, in the order of the arguments
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, face } = CYP;
  const say = RSZ.say;
  trace('rsextract', {
    title: 'Extractors read the order ticket',
    sub: 'The handler is order(Method, Path&lt;u32&gt;, Query&lt;Rush&gt;, HeaderMap, State&lt;AppState&gt;, Json&lt;NewOrder&gt;). Change the request and watch each extractor take its part, in order, until one says no.',
    W: 660, H: 420,
    params: [
      { k: 'path', label: 'Path and query', type: 'text', v: '/tables/7/orders?rush=yes' },
      { k: 'ctype', label: 'Content-Type', type: 'select', v: 'json', opts: [['json', 'application/json'], ['text', 'text/plain'], ['none', '(none)']] },
      { k: 'body', label: 'Body', type: 'text', v: '{"dish": "dosa", "qty": 2}' },
      { k: 'first', label: 'Put Json first', type: 'check', v: false }
    ],
    tips: [
      { t: 'A good order: every extractor succeeds.', set: { path: '/tables/7/orders?rush=yes', ctype: 'json', body: '{"dish": "dosa", "qty": 2}', first: false }, play: true },
      { t: 'Table seven in words: Path says 400.', set: { path: '/tables/seven/orders', ctype: 'json', body: '{"dish": "dosa", "qty": 2}', first: false }, play: true },
      { t: 'No qty in the body: Json says 422.', set: { path: '/tables/7/orders', ctype: 'json', body: '{"dish": "dosa"}', first: false }, play: true },
      { t: 'Wrong content type: Json says 415.', set: { path: '/tables/7/orders', ctype: 'text', body: '{"dish": "dosa", "qty": 2}', first: false }, play: true },
      { t: 'Json before State: it does not compile.', set: { first: true }, play: true }
    ],
    frames(p) {
      const raw = String(p.path).trim() || '/', [pathPart, qs = ''] = raw.split('?');
      const ctype = p.ctype, body = String(p.body);
      const q = Object.fromEntries(qs.split('&').filter(Boolean).map(s => { const [k, v = ''] = s.split('='); return [k, v]; }));
      const fr = [{ at: -1, got: {}, say: `A request arrives: POST ${say(raw)}. axum calls the extractors one by one, from the first argument to the last.` }];
      if (p.first === true || p.first === 'true') {
        fr.push({ at: -1, got: {}, bad: true, end: true, ok: false, code: 'compile', say: 'Json is the first argument, so it would eat the body before the other extractors run. rustc refuses with the trait Handler is not implemented, and #[debug_handler] says Json must be the last argument.' });
        return fr;
      }
      const got = {};
      const step = (at, val, msg) => { got[at] = val; fr.push({ at, got: { ...got }, say: msg }); };
      const stop = (at, code, msg) => { fr.push({ at, got: { ...got }, bad: true, end: true, ok: false, code, say: msg }); return fr; };
      step(0, 'POST', 'Method reads the method from the head of the request. It cannot fail.');
      const m = /^\/tables\/([^/]+)\/orders$/.exec(pathPart);
      if (!m) return stop(1, 404, `The router finds no route for ${say(pathPart)}, so it answers 404 before any extractor runs.`);
      if (!/^\d+$/.test(m[1]) || +m[1] > 4294967295) return stop(1, 400, `Path&lt;u32&gt; cannot turn "${say(m[1])}" into a number. It rejects with 400 Bad Request and the handler never runs.`);
      step(1, m[1], `Path&lt;u32&gt; takes {table} from the URL: table = ${m[1]}.`);
      if ('rush' in q && !['yes', 'no'].includes(q.rush)) return stop(2, 400, `Query&lt;Rush&gt; wants rush=yes or rush=no, not "${say(q.rush)}". 400 Bad Request.`);
      step(2, q.rush || '(none)', `Query&lt;Rush&gt; reads the part after the question mark: rush = ${say(q.rush || 'not given, so None')}.`);
      step(3, ctype === 'none' ? '(no content-type)' : ctype === 'json' ? 'application/json' : 'text/plain', 'HeaderMap copies every header. It only looks, it does not take the body.');
      step(4, 'shop', 'State&lt;AppState&gt; does not read the request at all. It clones the shared state the router was given.');
      if (ctype !== 'json') return stop(5, 415, 'Json&lt;NewOrder&gt; checks the content type first. It is not application/json, so it rejects with 415 Unsupported Media Type.');
      let o;
      try { o = JSON.parse(body); } catch (e) { return stop(5, 400, 'Json&lt;NewOrder&gt; reads the whole body, but it is not valid JSON. 400 Bad Request.'); }
      if (!o || typeof o !== 'object' || typeof o.dish !== 'string' || !Number.isInteger(o.qty) || o.qty < 0) return stop(5, 422, 'The body is valid JSON, but it does not fit NewOrder (a dish text and a whole number qty). 422 Unprocessable Entity.');
      step(5, `${o.qty} ${o.dish}`, `Json&lt;NewOrder&gt; takes the body, the last part, and serde fills the struct: ${o.qty} × ${say(o.dish)}.`);
      fr.push({ at: 6, got: { ...got }, end: true, ok: true, code: 200, say: 'Every extractor said yes, so the handler finally runs with all six values ready. Your code never sees a broken request.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, g = z.g;
      const names = ['Method', 'Path<u32>', 'Query<Rush>', 'HeaderMap', 'State<AppState>', 'Json<NewOrder>'];
      const parts = ['method', 'path', 'query', 'headers', '(shared state)', 'body'];
      D.text(g, 'the request', 16, 24, { s: 12, b: true, c: c.ink2 });
      const rows = ['POST', String(z.p.path).split('?')[0], '?' + (String(z.p.path).split('?')[1] || ''), 'content-type: ' + ({ json: 'application/json', text: 'text/plain', none: '(none)' })[z.p.ctype], 'not in the request', String(z.p.body)];
      rows.forEach((t, i) => {
        const y = 34 + i * 34, hot = f.at === i, done = f.got && i in f.got;
        MLZ.rr(g, 16, y, 250, 28, 6, { fill: hot ? CYP.tint(z, f.bad ? 'red' : 'yellow', 0.45) : done ? CYP.tint(z, 'green', 0.2) : c.surf, stroke: i === 4 ? c.line : c.ink2, w: 1, dash: i === 4 ? [4, 3] : undefined });
        D.text(g, parts[i], 24, y + 18, { s: 10.5, c: c.ink2 });
        D.text(g, t, 100, y + 18, { s: MLZ.fit(g, t, 160, 11.5, { mono: true }), mono: true, c: c.ink });
      });
      D.text(g, 'the handler arguments, in order', 300, 24, { s: 12, b: true, c: c.ink2 });
      const order = (z.p.first === true || z.p.first === 'true') ? [5, 0, 1, 2, 3, 4] : [0, 1, 2, 3, 4, 5];
      order.forEach((k, i) => {
        const y = 34 + i * 34, hot = f.at === k, done = f.got && k in f.got;
        MLZ.rr(g, 300, y, 160, 28, 6, { fill: hot ? CYP.tint(z, f.bad ? 'red' : 'yellow', 0.45) : done ? CYP.tint(z, 'green', 0.25) : c.surf, stroke: c.ink2, w: 1.1 });
        D.text(g, `${i + 1}. ${names[k]}`, 308, y + 18, { s: MLZ.fit(g, `${i + 1}. ${names[k]}`, 146, 11.5, { mono: true }), mono: true, c: c.ink });
        if (done) { const v = String(f.got[k]); D.text(g, v, 470, y + 18, { s: MLZ.fit(g, v, 176, 11.5, { mono: true }), mono: true, c: c.ink }); }
        if (hot || done) D.arrow(g, 268, 48 + k * 34, 298, 48 + i * 34, hot && f.bad ? c.red : c.cv, 1.3);
      });
      D.text(g, 'parts first (FromRequestParts), the body last (FromRequest)', 300, 252, { s: 11, c: c.ink2 });
      if (f.end) {
        const t = f.code === 'compile' ? 'Does not compile' : f.ok ? 'Handler runs' : `Rejected: ${f.code}`;
        banner(z, z.H - 44, t, f.ok); face(z, z.W - 40, z.H - 90, 13, f.ok ? 'happy' : 'sad');
      }
    }
  });
})();

/* =====================================================================================================
   Axum in production A.1  A tower layer stack: request id, trace, timeout and CORS wrapped round a handler
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, face } = CYP;
  trace('rslayers', {
    title: 'Layers wrap the handler like an onion',
    sub: 'The request goes in through every layer, the handler cooks, and the response comes back out through the same layers in reverse. Change how slow the handler is, the timeout and the origin.',
    W: 660, H: 430,
    params: [
      { k: 'work', label: 'Handler takes (ms)', type: 'range', v: 20, min: 0, max: 3000, step: 10 },
      { k: 'limit', label: 'Timeout (ms)', type: 'range', v: 1000, min: 100, max: 3000, step: 100 },
      { k: 'origin', label: 'Origin header', type: 'select', v: 'none', opts: [['none', '(none, like curl)'], ['shop', 'https://shop.example'], ['evil', 'https://evil.example']] },
      { k: 'off', label: 'No TimeoutLayer', type: 'check', v: false }
    ],
    tips: [
      { t: 'A fast handler: 200 and one log line.', set: { work: 20, limit: 1000, origin: 'none', off: false }, play: true },
      { t: 'A slow handler: the timeout answers 408.', set: { work: 3000, limit: 1000, origin: 'none', off: false }, play: true },
      { t: 'The same slow handler with no timeout.', set: { work: 3000, limit: 1000, origin: 'none', off: true }, play: true },
      { t: 'A browser from another site.', set: { work: 20, limit: 1000, origin: 'evil', off: false }, play: true }
    ],
    frames(p) {
      const work = +p.work, limit = +p.limit, off = p.off === true || p.off === 'true';
      const L = off ? ['RequestId', 'Trace', 'Cors'] : ['RequestId', 'Trace', 'Timeout', 'Cors'];
      const fr = [{ dir: 'in', at: -1, log: [], say: `A GET /hello arrives at the outside of the stack. Layers listed first in ServiceBuilder are the outer ones: ${L.join(', then ')}.` }];
      const log = [];
      const IN = {
        RequestId: 'SetRequestIdLayer gives the request an x-request-id (a new UUID if the client sent none).',
        Trace: 'TraceLayer opens a span for this request and starts a clock.',
        Timeout: `TimeoutLayer starts a ${limit} ms alarm around everything inside it.`,
        Cors: 'CorsLayer notes the Origin header. A plain GET passes straight through.'
      };
      L.forEach((n, i) => fr.push({ dir: 'in', at: i, log: [...log], say: IN[n] }));
      const ti = L.indexOf('Timeout');
      if (!off && work > limit) {
        fr.push({ dir: 'in', at: 4, log: [...log], slow: true, say: `The handler is still working after ${limit} ms. It needs ${work} ms.` });
        fr.push({ dir: 'out', at: ti, log: [...log], cut: true, say: `The alarm rings. TimeoutLayer drops the handler's future, so the handler is cancelled where it was waiting, and the layer answers 408 Request Timeout itself.` });
        for (let i = ti - 1; i >= 0; i--) {
          if (L[i] === 'Trace') log.push(`finished latency=${limit} ms status=408`);
          fr.push({ dir: 'out', at: i, log: [...log], code: 408, say: L[i] === 'Trace' ? `TraceLayer sees the 408 come back and writes the log line with latency=${limit} ms.` : 'PropagateRequestId copies x-request-id onto the response, so the client can quote it to support.' });
        }
        fr.push({ dir: 'out', at: -1, log: [...log], end: true, ok: true, code: 408, say: 'The client got 408 after the limit instead of waiting, and the log shows exactly which request was slow. Its database connection and memory are free again.' });
        return fr;
      }
      fr.push({ dir: 'in', at: L.length, log: [...log], slow: off && work > limit, say: off && work > limit ? `The handler takes ${work} ms and nothing stops it. If it were stuck on a dead database, the request would hold its connection for ever.` : `The handler runs and returns "hello" after ${work} ms.` });
      for (let i = L.length - 1; i >= 0; i--) {
        const n = L[i];
        let msg;
        if (n === 'Cors') msg = p.origin === 'none' ? 'CorsLayer adds access-control-allow-origin: https://shop.example. curl ignores it.' : `CorsLayer adds access-control-allow-origin: https://shop.example. The browser compares it with ${p.origin === 'shop' ? 'https://shop.example: they match' : 'https://evil.example: they do not match'}.`;
        else if (n === 'Timeout') msg = `TimeoutLayer switches the alarm off. ${work} ms is under ${limit} ms.`;
        else if (n === 'Trace') { log.push(`finished latency=${work} ms status=200`); msg = `TraceLayer writes one line: latency=${work} ms status=200.`; }
        else msg = 'PropagateRequestId copies x-request-id onto the response.';
        fr.push({ dir: 'out', at: i, log: [...log], code: 200, say: msg });
      }
      const evil = p.origin === 'evil';
      if (off && work > limit) { fr.push({ dir: 'out', at: -1, log: [...log], end: true, ok: false, code: 200, say: `The answer came, but only after ${work} ms. With no deadline, every slow request keeps a worker, memory and a database connection busy, and a small slowdown can grow into an outage.` }); return fr; }
      fr.push({ dir: 'out', at: -1, log: [...log], end: true, ok: !evil, code: 200, say: evil ? 'The server sent 200 with the data, but the browser on evil.example sees the origin does not match and hides the response from that page. CORS is checked by the browser, so it is not access control. Use auth for that.' : 'The response leaves the stack with its status, a request id and CORS headers, and one log line was written on the way out.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, g = z.g, off = z.p.off === true || z.p.off === 'true';
      const L = off ? ['RequestId', 'Trace', 'Cors'] : ['RequestId', 'Trace', 'Timeout', 'Cors'];
      L.forEach((n, i) => {
        const x = 16 + i * 34, y = 20 + i * 30, w = 420 - i * 68, h = 260 - i * 60;
        const hot = f.at === i, cut = f.cut && f.at === i;
        MLZ.rr(g, x, y, w, h, 12, { fill: cut ? CYP.tint(z, 'red', 0.3) : hot ? CYP.tint(z, 'yellow', 0.4) : CYP.tint(z, ['blue', 'purple', 'green', 'orange'][i], 0.12), stroke: c.ink2, w: 1.1 });
        D.text(g, n + 'Layer', x + 10, y + 20, { s: 12, b: true, c: c.ink });
      });
      const hx = 16 + L.length * 34, hy = 20 + L.length * 30;
      MLZ.rr(g, hx, hy, 148, 36, 8, { fill: f.at === L.length ? CYP.tint(z, f.slow ? 'red' : 'yellow', 0.5) : c.surf, stroke: c.ink, w: 1.3 });
      D.text(g, 'handler', hx + 74, hy + 23, { a: 'center', s: 12.5, b: true, c: c.ink });
      D.text(g, f.dir === 'in' ? 'request going in' : 'response coming out', 460, 30, { s: 12, b: true, c: c.ink2 });
      if (f.code) D.text(g, `status ${f.code}`, 460, 56, { s: 15, b: true, mono: true, c: c.ink });
      D.text(g, 'server log', 16, 304, { s: 12, b: true, c: c.ink2 });
      MLZ.rr(g, 16, 312, 628, 54, 6, { fill: c.surf, stroke: c.line, w: 1 });
      (f.log.length ? f.log : ['(nothing yet)']).slice(-2).forEach((t, i) => D.text(g, t.startsWith('(') ? t : ' INFO request: ' + t, 26, 332 + i * 20, { s: MLZ.fit(g, ' INFO request: ' + t, 600, 11.5, { mono: true }), mono: true, c: f.log.length ? c.ink : c.ink2 }));
      if (f.end) { banner(z, z.H - 44, f.code === 408 ? '408 after the limit' : f.ok ? '200 OK' : off ? 'Slow, nothing stopped it' : 'Browser hides it', f.code === 408 || f.ok); face(z, z.W - 40, 120, 13, f.ok ? 'happy' : 'sad'); }
    }
  });
})();

/* =====================================================================================================
   Axum in production A.2  A sqlx transaction: BEGIN, lock the row, UPDATE, INSERT, then COMMIT or ROLLBACK
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { banner, face } = CYP;
  trace('rssqlxtx', {
    title: 'Borrow a book: commit or roll back',
    sub: 'The handler takes one copy off the shelf and writes a loan, inside one transaction. Pick how many copies are left, where it breaks, and whether a second reader asks for the same book at the same moment.',
    W: 660, H: 420,
    params: [
      { k: 'copies', label: 'Copies on the shelf', type: 'range', v: 2, min: 0, max: 3, step: 1 },
      { k: 'fail', label: 'What goes wrong', type: 'select', v: 'none', opts: [['none', 'nothing'], ['update', 'crash after the UPDATE'], ['insert', 'the INSERT fails']] },
      { k: 'race', label: 'Second reader at the same time', type: 'check', v: false }
    ],
    tips: [
      { t: 'A normal loan: COMMIT.', set: { copies: 2, fail: 'none', race: false }, play: true },
      { t: 'A crash half way: ROLLBACK.', set: { copies: 2, fail: 'update', race: false }, play: true },
      { t: 'No copies left: 409, nothing changes.', set: { copies: 0, fail: 'none', race: false }, play: true },
      { t: 'Two readers, one copy: the lock makes the second wait.', set: { copies: 1, fail: 'none', race: true }, play: true }
    ],
    frames(p) {
      const start = +p.copies, fail = p.fail, race = p.race === true || p.race === 'true';
      let disk = { copies: start, loans: 0 }, pend = null;
      const snap = (line, extra) => ({ disk: { ...disk }, pend: pend && { ...pend }, line, ...extra });
      const fr = [snap(-1, { say: `The shelf has ${start} ${start === 1 ? 'copy' : 'copies'} and there are no loans. A request to borrow arrives.` })];
      pend = { ...disk };
      fr.push(snap(0, { say: 'db.begin() sends BEGIN. Changes now go into the transaction tx, and nobody else sees them until COMMIT.' }));
      fr.push(snap(1, { lock: true, say: 'SELECT copies ... FOR UPDATE reads the row and locks it. Another transaction that wants this row must wait.' }));
      if (race) fr.push(snap(1, { lock: true, wait: true, say: 'The second reader runs the same SELECT FOR UPDATE and has to wait for the lock. It cannot read the old count and take the same copy.' }));
      if (start === 0) {
        pend = null;
        fr.push(snap(2, { say: 'copies is 0, so the handler returns Err(409) early.' }));
        fr.push(snap(-1, { end: true, ok: true, code: 409, say: 'tx is dropped without commit, so sqlx rolls it back and the lock is released. Nothing changed, and the client gets 409 no copies left.' }));
        return fr;
      }
      pend.copies -= 1;
      fr.push(snap(3, { say: `UPDATE books SET copies = copies − 1. Inside tx the shelf now shows ${pend.copies}. On disk it is still ${disk.copies}.` }));
      if (fail === 'update') {
        pend = null;
        fr.push(snap(4, { crash: true, say: 'The handler fails here and returns early with an error, before the INSERT.' }));
        fr.push(snap(-1, { end: true, ok: true, code: 500, say: `tx goes out of scope without commit, so sqlx sends ROLLBACK. The UPDATE is undone: still ${disk.copies} on the shelf and no loan. Without a transaction one copy would be gone with no loan to show for it.` }));
        return fr;
      }
      if (fail === 'insert') {
        pend = null;
        fr.push(snap(5, { crash: true, say: 'INSERT INTO loans fails, for example a foreign key error. The question mark returns the error at once.' }));
        fr.push(snap(-1, { end: true, ok: true, code: 500, say: `The early return drops tx, so the earlier UPDATE is rolled back too. Shelf ${disk.copies}, loans 0. All or nothing.` }));
        return fr;
      }
      pend.loans += 1;
      fr.push(snap(5, { say: 'INSERT INTO loans writes the loan inside tx.' }));
      disk = { ...pend }; pend = null;
      fr.push(snap(6, { say: `tx.commit() sends COMMIT. Both changes reach the database together: shelf ${disk.copies}, loans ${disk.loans}. The lock is released.` }));
      if (race) {
        const left = disk.copies;
        fr.push(snap(1, { wait: false, second: true, say: `The second reader gets the lock now and reads copies = ${left}, the new value.` }));
        if (left === 0) { fr.push(snap(-1, { end: true, ok: true, code: 409, second: true, say: 'It sees 0 and answers 409. One copy, one loan. Without FOR UPDATE both readers could have read 1 and both taken it.' })); return fr; }
        disk.copies -= 1; disk.loans += 1;
        fr.push(snap(-1, { end: true, ok: true, code: 200, second: true, say: `There was another copy, so the second loan commits too: shelf ${disk.copies}, loans ${disk.loans}.` }));
        return fr;
      }
      fr.push(snap(-1, { end: true, ok: true, code: 200, say: `200 OK. Copies plus loans is still ${start}: nothing created, nothing lost.` }));
      return fr;
    },
    paint(z, f) {
      const c = z.col, g = z.g;
      const lines = ['let mut tx = db.begin().await?;', 'SELECT copies FROM books WHERE id = $1 FOR UPDATE', 'if copies == 0 { return Err(409) }', 'UPDATE books SET copies = copies - 1 WHERE id = $1', '(the crash point of the lesson)', 'INSERT INTO loans (member, book_id) VALUES ($1, $2)', 'tx.commit().await?;'];
      lines.forEach((l, i) => {
        if (f.line === i) MLZ.rr(g, 16, 16 + i * 25, 628, 23, 4, { fill: f.crash ? CYP.tint(z, 'red', 0.35) : CYP.tint(z, 'yellow', 0.45) });
        D.text(g, l, 24, 32 + i * 25, { s: MLZ.fit(g, l, 610, 11.5, { mono: true }), mono: true, c: i === 4 ? c.ink2 : c.ink });
      });
      const box = (x, title, data, dashed) => {
        MLZ.rr(g, x, 196, 250, 104, 10, { fill: data ? c.surf : c.bg, stroke: c.ink2, w: 1.1, dash: dashed ? [4, 3] : undefined });
        D.text(g, title, x + 12, 218, { s: 12, b: true, c: c.ink2 });
        if (!data) { D.text(g, 'no open transaction', x + 12, 254, { s: 12, mono: true, c: c.ink2 }); return; }
        D.text(g, `books.copies = ${data.copies}`, x + 12, 248, { s: 13, mono: true, c: c.ink });
        D.text(g, `loans rows   = ${data.loans}`, x + 12, 274, { s: 13, mono: true, c: c.ink });
      };
      box(16, 'Committed in Postgres', f.disk, false);
      box(282, 'Inside tx (only you see it)', f.pend, true);
      MLZ.rr(g, 548, 196, 96, 104, 10, { fill: f.pend && f.line >= 1 ? CYP.tint(z, 'orange', 0.35) : c.surf, stroke: c.line, w: 1 });
      D.text(g, 'row lock', 596, 220, { a: 'center', s: 12, b: true, c: c.ink2 });
      D.text(g, f.pend && f.line >= 1 ? 'held' : 'free', 596, 252, { a: 'center', s: 13, b: true, c: c.ink });
      if (f.wait) D.text(g, 'reader 2 waits', 596, 280, { a: 'center', s: 10.5, c: c.ink });
      else if (f.second) D.text(g, 'reader 2 runs', 596, 280, { a: 'center', s: 10.5, c: c.ink });
      if (f.end) { banner(z, z.H - 44, f.code === 200 ? 'COMMIT: 200' : f.code === 409 ? 'Nothing changed: 409' : 'ROLLBACK: 500, data safe', f.ok); face(z, z.W - 40, z.H - 80, 13, f.code === 200 ? 'happy' : 'think'); }
    }
  });
})();
