/* ===== Code Playground worker: runs Java, C, C++, C#, Go, JavaScript and TypeScript away from the page =====
   The page starts a fresh worker for every run, so each program starts clean, and Stop can end a program
   that never finishes by ending the worker.

   Message in:  { lang, code, stdin, trace, lineMap }    (TypeScript arrives already compiled to JavaScript)
   Message out: { k: 'done', res }   res = { out: [{s, e}], trace, error, compile, notes, stopped }
                { k: 'fail', msg }   when the runner itself could not load */
const ACORN_URL = 'https://cdn.jsdelivr.net/npm/acorn@8.14.0/dist/acorn.js';
let loaded = '';
function load(kind) {
  if (loaded === kind) return;
  if (kind === 'cf') importScripts('node-lite.js', 'cf-parse.js', 'cf-run.js', 'cf-expr.js', 'cf-lib.js', 'cf-check.js');
  else importScripts(ACORN_URL, 'node-lite.js', 'js-trace.js');
  loaded = kind;
}
/* Go runs on the yaegi Go interpreter compiled to WebAssembly (tools/go-runner). goRun answers with JSON text. */
async function runGo(d) {
  importScripts('go-wasm-exec.js');
  const go = new Go();
  const ready = new Promise(r => { self.postGoReady = r; });
  let inst;
  try {
    inst = (await WebAssembly.instantiateStreaming(fetch('gorun.wasm'), go.importObject)).instance;
  } catch (e) {
    const buf = await (await fetch('gorun.wasm')).arrayBuffer();
    inst = (await WebAssembly.instantiate(buf, go.importObject)).instance;
  }
  go.run(inst);
  await ready;
  const res = JSON.parse(await self.goRun(d.code, d.stdin || '', !!d.trace, d.maxSteps || 3000, 28000));
  if (!d.trace) res.trace = null;
  return res;
}
onmessage = async ev => {
  const d = ev.data || {};
  try {
    if (d.lang === 'go') {
      let res;
      try { res = await runGo(d); } catch (e) { postMessage({ k: 'fail', msg: 'The Go runner could not load. Check your internet connection, then try again.' }); return; }
      postMessage({ k: 'done', res });
      return;
    }
    if (d.lang === 'js' || d.lang === 'ts') {
      try { load('js'); } catch (e) { postMessage({ k: 'fail', msg: 'The JavaScript reader could not load. Check your internet connection, then try again.' }); return; }
      const ins = JT.instrument(d.code, d.lineMap || null);
      if (ins.error) { postMessage({ k: 'done', res: { out: [], trace: null, error: null, compile: ins.error, notes: [] } }); return; }
      const res = await JT.run(ins.code, { stdin: d.stdin, trace: !!d.trace, maxSteps: d.maxSteps, maxOps: d.maxOps });
      postMessage({ k: 'done', res });
      return;
    }
    load('cf');
    const res = CF.run(d.code, d.lang, { stdin: d.stdin || '', trace: !!d.trace, maxSteps: d.maxSteps, maxOps: d.maxOps });
    postMessage({ k: 'done', res });
  } catch (e) {
    postMessage({ k: 'fail', msg: 'The playground hit a problem of its own while running this program: ' + (e && e.message || e) + '. Try a smaller program, or tell us which code caused it.' });
  }
};
