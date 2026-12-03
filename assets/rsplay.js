/* ===== Rust chapters: run Rust on the official Rust Playground =====
   RSPLAY has the same calls as PYPLAY (assets/pyplay.js), so assets/cv.js can use either one:
     RSPLAY.run(code, stdin, onLine(kind, text), onStatus)  ->  { k: 'done' | 'fatal' | 'timeout' | 'stopped', t }
     RSPLAY.runTests(code, tests, onStatus)                  ->  { res: [{ ok, got, err }] } or { error }
     RSPLAY.stop(), RSPLAY.link(code)                         stop waiting for a run, a link that opens the code on play.rust-lang.org
   A browser cannot compile Rust by itself, so the code is sent to https://play.rust-lang.org/evaluate.json, the same
   service the official Rust books use for their Run buttons. It compiles with the latest stable Rust, edition 2024,
   and sends back what the program printed. It needs an internet connection.
   The "Run line by line" viewer on each example replays a recording made with GDB when the page was built
   (tools/rust-build/gdbrec.py), because the Playground cannot step through a program.
   Assignment tests: the learner's functions plus a main() that runs every test, caught one by one with catch_unwind.
   tools/rust-build/build.py harness() writes exactly the same program, so a model answer that passed there passes here. */
const RSPLAY = (() => {
  const URL = 'https://play.rust-lang.org/evaluate.json';
  const LIMIT = 30000;
  let ctrl = null, stopped = false;

  async function evaluate(code, onStatus) {
    stopped = false;
    ctrl = typeof AbortController !== 'undefined' ? new AbortController() : null;
    const timer = setTimeout(() => ctrl && ctrl.abort(), LIMIT);
    onStatus && onStatus('Compiling and running on the Rust Playground');
    try {
      const r = await fetch(URL, {
        method: 'POST', mode: 'cors', headers: { 'Content-Type': 'application/json' }, signal: ctrl ? ctrl.signal : undefined,
        body: JSON.stringify({ version: 'stable', optimize: '0', edition: '2024', code })
      });
      if (!r.ok) return { fatal: `The Rust Playground answered with status ${r.status}. Try again in a minute, or use Open in the Rust Playground.` };
      const j = await r.json();
      return { out: String(j.result || ''), error: j.error ? String(j.error) : '' };
    } catch (e) {
      if (stopped) return { stopped: true };
      if (e && e.name === 'AbortError') return { timeout: true };
      return { fatal: 'Could not reach the Rust Playground. Check your internet connection, or use Open in the Rust Playground.' };
    } finally {
      clearTimeout(timer);
      ctrl = null;
    }
  }

  /* compiler output and program output come back as one text. A compile error starts with "error" lines. */
  const failed = t => /(^|\n)error(\[E\d+\])?:/.test(t);

  async function run(code, stdin, onLine, onStatus) {
    const r = await evaluate(code, onStatus);
    if (r.stopped) return { k: 'stopped' };
    if (r.timeout) return { k: 'timeout' };
    if (r.fatal) return { k: 'fatal', t: r.fatal };
    onStatus && onStatus('');
    const text = (r.error ? r.error + '\n' : '') + r.out;
    const bad = failed(text) || /panicked at/.test(text);
    text.replace(/\n$/, '').split('\n').forEach(l => onLine(bad && /^(error|thread 'main' panicked|warning)/.test(l) ? 'error' : 'out', l));
    if (!text.trim()) onLine('out', '(the program printed nothing)');
    return { k: 'done' };
  }

  function harness(code, tests) {
    /* a want made only of literals is written as its own Debug text, so it is compared as text (same rule as the builder) */
    const LIT = /^(?:\s|Ok|Err|Some|None|true|false|-?\d+(?:\.\d+)?|"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)'|[()\[\],])*$/;
    const wexpr = w => LIT.test(w.trim()) ? `String::from(r#"${w.trim()}"#)` : `format!("{:?}", ${w})`;
    const body = tests.map((t, i) => `    { let __g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", ${t.call}))); let __w = ${wexpr(t.want)}; match __g { Ok(g) if g == __w => println!("@@T${i} ok"), Ok(g) => println!("@@T${i} got {}", g), Err(_) => println!("@@T${i} panic") } }`);
    return '#![allow(unused, dead_code, unused_variables, unused_mut, unused_imports)]\n' + code.replace(/\n+$/, '') +
      '\n\nfn main() {\n    std::panic::set_hook(Box::new(|_| {}));\n' + body.join('\n') + '\n}\n';
  }

  async function runTests(code, tests, onStatus) {
    if (/\bfn\s+main\s*\(/.test(code)) return { error: 'Remove fn main from your answer. The tests bring their own main.' };
    const r = await evaluate(harness(code, tests), onStatus);
    if (r.stopped) return { error: 'Stopped.' };
    if (r.timeout) return { error: 'No answer after 30 seconds. Look for a loop that never ends, or try again.' };
    if (r.fatal) return { error: r.fatal };
    const text = (r.error ? r.error + '\n' : '') + r.out;
    if (!/@@T\d/.test(text)) {
      const first = text.split('\n').filter(l => /^error/.test(l)).slice(0, 3).join(' | ');
      return { error: 'Your code did not compile. ' + (first || text.slice(0, 300)) };
    }
    const res = tests.map((_, i) => {
      const m = text.match(new RegExp('^@@T' + i + ' (.*)$', 'm'));
      if (!m) return { ok: false, err: 'no result' };
      if (m[1] === 'ok') return { ok: true };
      if (m[1] === 'panic') return { ok: false, err: 'a panic (todo!, unwrap on None, an index out of range or similar)' };
      return { ok: false, got: m[1].replace(/^got /, '') };
    });
    onStatus && onStatus('');
    return { res };
  }

  function stop() { stopped = true; if (ctrl) ctrl.abort(); }
  const link = code => 'https://play.rust-lang.org/?version=stable&mode=debug&edition=2024&code=' + encodeURIComponent(code);

  return {
    run, runTests, stop, link, harness, version: 'stable',
    recNote: 'Recorded with a real debugger (GDB) stepping the program compiled by rustc 1.100.1 when this page was built.',
    doneNote: 'Compiled and run on the official Rust Playground with the latest stable Rust, edition 2024.',
    failCap: 'This program does not compile on purpose. Here is the real rustc 1.100.1 error',
    assignNote: 'Write real Rust in the box and press Run the tests. Your code and the tests are compiled and run on the official Rust Playground, so you need an internet connection. Do not write fn main, the tests bring their own. Every model answer passed the same tests with rustc 1.100.1 when this page was built.'
  };
})();
