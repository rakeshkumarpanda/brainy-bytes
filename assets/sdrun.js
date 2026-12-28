/* ===== Run a program in Java, JavaScript, TypeScript, Go or Rust from a lesson page =====
   SDRUN.run(lang, code, onStatus)      -> { out, err }          out is what it printed, err is a compile or runtime error
   SDRUN.test(lang, code, tests, onStatus) -> { res: [{ok, got, err}] } or { error }
   SDRUN.stop()
   SDRUN.harness(lang, code, exprs)     the learner's code plus a main that prints '#0 result' for every test.
   Java, JavaScript, TypeScript and Go run inside the browser with the runners of the Code Playground
   (assets/playground/pg-worker.js). Rust cannot be compiled in a browser, so it goes to the official Rust Playground
   (assets/rsplay.js). tools/sd-build/play.js uses this file too, so the build checks the same programs. ===== */
const SDRUN = (() => {
  const here = typeof document !== 'undefined' && document.currentScript ? new URL('.', document.currentScript.src).href : '';
  const TEXT = { java: 'Java', javascript: 'JavaScript', typescript: 'TypeScript', go: 'Go', rust: 'Rust' };
  const PG = { java: 'java', javascript: 'js', typescript: 'ts', go: 'go' };
  const LIMIT = 30000;
  let worker = null, ended = null;

  /* ---------- the program that runs the tests of an assignment ---------- */
  function harness(lang, code, exprs) {
    code = code.replace(/\s+$/, '');
    if (lang === 'java') {
      const imports = [], body = [];
      code.split('\n').forEach(l => (/^\s*import\s+[\w.*\s]+;/.test(l) ? imports : body).push(l));
      const own = imports.map(s => s.trim());
      const base = ['import java.util.*;', 'import java.util.function.*;', 'import java.util.stream.*;', 'import java.util.concurrent.Callable;'].filter(i => !own.includes(i));
      return `${[...base, ...own].join('\n')}\n\npublic class Main {\n${body.join('\n').replace(/^\n+/, '')}\n\n` +
        '    static void check(int number, Callable<Object> test) {\n        try {\n            System.out.println("#" + number + " " + String.valueOf(test.call()).replace("\\n", "\\\\n"));\n' +
        '        } catch (Throwable problem) {\n            System.out.println("#" + number + " !" + problem.toString().replace("\\n", " "));\n        }\n    }\n\n' +
        `    public static void main(String[] args) {\n${exprs.map((e, i) => `        check(${i}, () -> ${e});`).join('\n')}\n    }\n}\n`;
    }
    if (lang === 'go') {
      const c = code.replace(/^\s*package\s+main\s*\n/, '').replace(/^\n+/, '');
      return `package main\n\nimport (\n\tbbytes "bytes"\n\tbjson "encoding/json"\n\tbfmt "fmt"\n\tbstrings "strings"\n)\n\n${c}\n\n` +
        'func bbCheck(number int, test func() any) {\n\tdefer func() {\n\t\tif problem := recover(); problem != nil {\n\t\t\tbfmt.Printf("#%d !%v\\n", number, problem)\n\t\t}\n\t}()\n' +
        '\tvar text bbytes.Buffer\n\tpen := bjson.NewEncoder(&text)\n\tpen.SetEscapeHTML(false)\n\tif problem := pen.Encode(test()); problem != nil {\n\t\tbfmt.Printf("#%d !%v\\n", number, problem)\n\t\treturn\n\t}\n' +
        '\tbfmt.Printf("#%d %s\\n", number, bstrings.TrimSpace(text.String()))\n}\n\n' +
        `func main() {\n${exprs.map((e, i) => `\tbbCheck(${i}, func() any {\n\t\treturn ${e}\n\t})`).join('\n')}\n}\n`;
    }
    if (lang === 'rust') {
      return `#![allow(dead_code, unused)]\n${code}\n\nfn main() {\n    std::panic::set_hook(Box::new(|_| {}));\n` +
        exprs.map((e, i) => `    match std::panic::catch_unwind(|| format!("{:?}", ${e})) {\n        Ok(text) => println!("#${i} {}", text),\n        Err(_) => println!("#${i} !a panic (todo!, unwrap on None, an index out of range or similar)"),\n    }`).join('\n') + '\n}\n';
    }
    const T = lang === 'typescript';
    return `${code}\n\nfunction bbShow(v${T ? ': unknown' : ''})${T ? ': string' : ''} {\n  const plain = (k${T ? ': string' : ''}, x${T ? ': unknown' : ''}) => x instanceof Map ? Object.fromEntries(x) : x instanceof Set ? [...x] : typeof x === 'bigint' ? Number(x) : x;\n  const s = JSON.stringify(v, plain);\n  return s === undefined ? 'null' : s;\n}\n` +
      `async function bbCheck(number${T ? ': number' : ''}, test${T ? ': () => unknown' : ''}) {\n  try {\n    console.log('#' + number + ' ' + bbShow(await test()));\n  } catch (problem) {\n    console.log('#' + number + ' !' + String(problem));\n  }\n}\n` +
      `async function bbMain() {\n${exprs.map((e, i) => `  await bbCheck(${i}, () => ${e});`).join('\n')}\n}\nbbMain();\n`;
  }

  /* the same program as a file for the reader's own computer: it says PASS or FAIL for every test */
  function practice(lang, code, tests, head) {
    const q = s => JSON.stringify(String(s));
    let s = harness(lang, code, tests.map(t => t.call));
    const name = { java: 'check(', go: 'bbCheck(', rust: '', javascript: 'bbCheck(', typescript: 'bbCheck(' }[lang];
    /* every call gets two more values: the call as text and the answer that is expected */
    tests.forEach((t, i) => {
      if (lang === 'rust') {
        s = s.replace(`        Ok(text) => println!("#${i} {}", text),\n        Err(_) => println!("#${i} !a panic (todo!, unwrap on None, an index out of range or similar)"),`,
          () => `        Ok(text) => report(${rs(t.call)}, &text, ${rs(t.want)}),\n        Err(_) => report(${rs(t.call)}, "a panic", ${rs(t.want)}),`);
      } else s = s.split('\n').map(l => l.trimStart().replace(/^await /, '').startsWith(`${name}${i}, `) ? l.replace(`${name}${i}, `, () => `${name}${q(t.call)}, ${q(t.want)}, `) : l).join('\n');
    });
    const put = (a, b) => { if (!s.includes(a)) throw new Error(`practice ${lang}: harness changed near ${a}`); s = s.replace(a, () => b); };
    if (lang === 'java') {
      put('check(int number, ', 'check(String call, String want, ');
      put(`            System.out.println("#" + number + " " + String.valueOf(test.call()).replace("\\n", "\\\\n"));`,
        `            String got = String.valueOf(test.call());\n            System.out.println(got.equals(want) ? "PASS " + call : "FAIL " + call + " should give " + want + ", it gave " + got);`);
      put(`System.out.println("#" + number + " !" + problem.toString().replace("\\n", " "));`, `System.out.println("FAIL " + call + " stopped with " + problem);`);
    } else if (lang === 'go') {
      put('bbCheck(number int, ', 'bbCheck(call, want string, ');
      put('bfmt.Printf("#%d !%v\\n", number, problem)', 'bfmt.Println("FAIL", call, "stopped with", problem)');
      put('bfmt.Printf("#%d !%v\\n", number, problem)', 'bfmt.Println("FAIL", call, "stopped with", problem)');
      put('\tbfmt.Printf("#%d %s\\n", number, bstrings.TrimSpace(text.String()))', '\tgot := bstrings.TrimSpace(text.String())\n\tif got == want {\n\t\tbfmt.Println("PASS", call)\n\t} else {\n\t\tbfmt.Println("FAIL", call, "should give", want, "but it gave", got)\n\t}');
    } else if (lang === 'rust') {
      put('\nfn main() {', '\nfn report(call: &str, got: &str, want: &str) {\n    if got == want {\n        println!("PASS {call}");\n    } else {\n        println!("FAIL {call} should give {want}, it gave {got}");\n    }\n}\n\nfn main() {');
    } else {
      const T = lang === 'typescript';
      put(`bbCheck(number${T ? ': number' : ''}, `, T ? 'bbCheck(call: string, want: string, ' : 'bbCheck(call, want, ');
      put("    console.log('#' + number + ' ' + bbShow(await test()));", "    const got = bbShow(await test());\n    console.log(got === want ? 'PASS ' + call : `FAIL ${call} should give ${want}, it gave ${got}`);");
      put("console.log('#' + number + ' !' + String(problem));", "console.log('FAIL ' + call + ' stopped with ' + String(problem));");
    }
    return head + '\n' + s;
  }
  const rs = s => { const n = /"#/.test(s) ? '##' : '#'; return `r${n}"${s}"${n}`; };

  /* ---------- running ---------- */
  const script = (src, ready) => ready() ? Promise.resolve() : new Promise((ok, no) => {
    const s = document.createElement('script');
    s.src = here + src; s.onload = ok; s.onerror = () => no(new Error('could not load ' + src));
    document.head.appendChild(s);
  });
  function answer(res) {
    const out = (res.out || []).map(o => o.s).join('');
    let err = '';
    if (res.compile) err = `Line ${res.compile.line || '?'}: ${res.compile.msg}` + (res.compile.hint ? '\n' + res.compile.hint : '');
    else if (res.error) err = (res.error.line ? `Line ${res.error.line}: ` : '') + (res.error.msg || res.error.text || JSON.stringify(res.error));
    else if (res.stopped) err = typeof res.stopped === 'string' ? res.stopped : 'Stopped. The program did too much work for the browser.';
    return { out: out.replace(/\n$/, ''), err };
  }
  async function run(lang, code, onStatus) {
    stop();
    const say = onStatus || (() => {});
    if (lang === 'rust') {
      await script('rsplay.js', () => typeof RSPLAY !== 'undefined');
      const lines = [], errs = [];
      const r = await RSPLAY.run(code, '', (k, t) => (k === 'error' ? errs : lines).push(t), say);
      say('');
      if (r.k === 'fatal') return { out: '', err: r.t, off: true };
      if (r.k === 'timeout') return { out: '', err: 'No answer after 30 seconds. Look for a loop that never ends, or try again.' };
      return { out: lines.join('\n'), err: errs.join('\n') };
    }
    let js = code;
    if (lang === 'typescript') {
      await script('ts-strip.js', () => typeof window.TSSTRIP !== 'undefined');
      try { js = window.TSSTRIP(code); } catch (e) { return { out: '', err: e.message }; }
    }
    say(lang === 'go' ? 'Starting Go in your browser. The first time takes a few seconds' : `Running ${TEXT[lang]} in your browser`);
    return new Promise(done => {
      const w = worker = new Worker(here + 'playground/pg-worker.js');
      const end = r => { clearTimeout(timer); w.terminate(); if (worker === w) worker = null; ended = null; say(''); done(r); };
      const timer = setTimeout(() => end({ out: '', err: 'Stopped after 30 seconds. Look for a loop that never ends.' }), LIMIT);
      ended = () => end({ out: '', err: 'Stopped.' });
      w.onmessage = e => end(e.data.k === 'done' ? answer(e.data.res) : { out: '', err: e.data.msg });
      w.onerror = e => end({ out: '', err: e.message || 'The runner could not start.' });
      w.postMessage({ lang: PG[lang], code: js, stdin: '', trace: false });
    });
  }
  function stop() {
    if (typeof RSPLAY !== 'undefined') RSPLAY.stop();
    if (ended) ended();
  }
  /* the Java runner of the browser writes a double without a fraction as 3, Java itself as 3.0 */
  const flat = s => String(s).replace(/\s+/g, ' ').replace(/(\d)\.0(?!\d)/g, '$1').trim();
  async function test(lang, code, tests, onStatus) {
    if (/\b(fn|func)\s+main\s*\(|\bstatic\s+void\s+main\s*\(/.test(code)) return { error: 'Remove the main function from your answer. The tests bring their own main.' };
    const r = await run(lang, harness(lang, code, tests.map(t => t.call)), onStatus);
    const got = {};
    r.out.replace(/^#(\d+) (.*)$/gm, (_, i, t) => { got[i] = t; });
    if (!Object.keys(got).length) return { error: r.err ? (r.off || r.err === 'Stopped.' ? '' : 'Your code did not run. ') + r.err : 'Your code did not run.' };
    return { res: tests.map((t, i) => got[i] === undefined ? { ok: false, err: r.err || 'no result' } : got[i][0] === '!' ? { ok: false, err: got[i].slice(1) } : { ok: flat(got[i]) === flat(t.want), got: got[i] }) };
  }
  return { run, test, stop, harness, practice, answer, TEXT };
})();
if (typeof module !== 'undefined') module.exports = SDRUN;
