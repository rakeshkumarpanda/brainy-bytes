/* Try a program in the runner that the page uses, from the command line. langrun.py calls it.
     node tools/sd-build/play.js file.java java           -> { run, step, out, why } as JSON
     node tools/sd-build/play.js --harness java < json    -> the test program of an assignment
   acorn comes from NODE_PATH ($SD_LANGS/node/node_modules). */
const fs = require('fs'), path = require('path'), vm = require('vm');
const A = path.join(__dirname, '..', '..', 'assets'), P = path.join(A, 'playground');
const SDRUN = require(path.join(A, 'sdrun.js'));
const say = o => { process.stdout.write(JSON.stringify(o)); };
async function main() {
  if (process.argv[2] === '--harness') {
    const d = JSON.parse(fs.readFileSync(0, 'utf8'));
    process.stdout.write(SDRUN.harness(process.argv[3], d.code, d.tests));
    return;
  }
  if (process.argv[2] === '--practice') {     /* a list of {lang, code, tests, head} -> the list of files as text */
    say(JSON.parse(fs.readFileSync(0, 'utf8')).map(d => SDRUN.practice(d.lang, d.code, d.tests, d.head)));
    return;
  }
  const [file, lang] = process.argv.slice(2);
  let code = fs.readFileSync(file, 'utf8');
  let res;
  if (lang === 'java') {
    for (const f of ['node-lite.js', 'cf-parse.js', 'cf-run.js', 'cf-expr.js', 'cf-lib.js', 'cf-check.js']) require(path.join(P, f));
    res = CF.run(code, 'java', { stdin: '', trace: false });
  } else if (lang === 'go') {
    require(path.join(P, 'go-wasm-exec.js'));
    const go = new Go();
    const ready = new Promise(r => { globalThis.postGoReady = r; });
    globalThis.self = globalThis;
    const { instance } = await WebAssembly.instantiate(fs.readFileSync(path.join(P, 'gorun.wasm')), go.importObject);
    go.run(instance);
    await ready;
    res = JSON.parse(await globalThis.goRun(code, '', false, 3000, 28000));
  } else {
    globalThis.self = globalThis;
    require(path.join(P, 'node-lite.js'));
    if (/\brequire\(|\bimport\(|\bprocess\./.test(code) || !BBNODE.has(code)) { say({ run: false, step: false, out: '', why: 'uses Node.js modules' }); return; }
    if (lang === 'typescript') {
      const w = {};
      vm.runInNewContext(fs.readFileSync(path.join(A, 'ts-strip.js'), 'utf8'), { window: w });
      code = w.TSSTRIP(code);
    }
    globalThis.self = globalThis;
    globalThis.acorn = require('acorn');
    vm.runInThisContext(fs.readFileSync(path.join(P, 'js-trace.js'), 'utf8'));
    const ins = JT.instrument(code, null);
    res = ins.error ? { out: [], compile: ins.error } : await JT.run(ins.code, { stdin: '', trace: false });
  }
  const r = SDRUN.answer(res);
  say({ run: !r.err, step: !r.err, out: r.out, why: r.err });
}
// a pipe takes 64 KB at a time, so we leave only when all of the answer is written
const leave = () => process.stdout.write('', () => process.exit(0));
main().then(leave, e => { say({ run: false, step: false, out: '', why: String(e && e.stack || e).slice(0, 500) }); leave(); });
