/* The code beside the System Design animations in Java, JavaScript, TypeScript, Go and Rust.
   One file for each animation: langs/_widgets/<name>.txt with the parts  //== java  //== typescript  //== go  //== rust
   and, only where it cannot be made from the TypeScript part,  //== javascript . Each line may begin with the same
   @name as in the Python code of the animation, followed by one space and the line.
     node tools/sd-build/animcode.js --list                 the animations with Python code that have no file yet
     node tools/sd-build/animcode.js --show name [name...]  the Python code
     node tools/sd-build/animcode.js --check [name...]      line names and syntax of every file (needs javac, gofmt, rustfmt)
     node tools/sd-build/animcode.js --json                 what langkit.py packs into assets/sdlang-code.js */
const fs = require('fs'), os = require('os'), path = require('path'), vm = require('vm'), { spawnSync } = require('child_process');
const A = path.join(__dirname, '..', '..', 'assets'), D = path.join(__dirname, 'langs', '_widgets');
const LANGS = ['java', 'javascript', 'typescript', 'go', 'rust'];

function python() {
  const out = {};
  const any = () => new Proxy(function () {}, { get: (t, k) => k === Symbol.toPrimitive ? () => '' : k === Symbol.iterator ? undefined : k === 'trace' ? (n, o) => { if (o && o.code && o.code.python) out[n] = o.code.python; } : any(), apply: any, construct: any, set: () => true });
  for (const f of fs.readdirSync(A).filter(f => /^sdw.*\.js$/.test(f)).sort()) {
    const has = { CW: any(), console, Math, JSON, setTimeout() {}, Object, Array, String, Number, Set, Map, Error, Date, Infinity, isNaN, parseInt, parseFloat, isFinite, RegExp, Symbol, BigInt, Boolean, undefined };
    has.window = new Proxy(has, { get: (t, k) => k in t ? t[k] : any() });
    vm.runInNewContext('with (scope) {\n' + fs.readFileSync(path.join(A, f), 'utf8') + '\n}', { scope: new Proxy(has, { has: () => true, get: (t, k) => k === Symbol.unscopables ? undefined : k in t ? t[k] : any() }) });
  }
  return out;
}
const names = t => [...new Set((t.match(/^@[\w-]+/gm) || []).map(x => x.slice(1)))].sort();
const plain = t => t.split('\n').map(l => l.replace(/^@[\w-]+ ?/, '')).join('\n');

/* whole functions between other lines go in front, so that Go and Java can read the rest as the body of a function */
function hoist(src, start) {
  const top = [], rest = []; let inside = false;
  for (const l of src.split('\n')) {
    if (!inside && start.test(l) && l.trimEnd().endsWith('{')) inside = true;
    (inside ? top : rest).push(l);
    if (inside && /^\}/.test(l)) inside = false;
  }
  return [top.join('\n'), rest.join('\n')];
}
const GOF = /^func /, JAVAF = /^(?!(if|for|while|try|switch|else|do|return|synchronized|new)\b)[\w<>\[\], .]+ \w+\([^=]*\)[^=]*\{/;

const w = {};
vm.runInNewContext(fs.readFileSync(path.join(A, 'ts-strip.js'), 'utf8'), { window: w });
function toJs(ts) {
  const marks = ts.split('\n').map(l => (l.match(/^@[\w-]+ ?/) || [''])[0]);
  const src = plain(ts), js = w.TSSTRIP(src).split('\n'), src2 = src.split('\n');
  if (js.length !== marks.length) throw new Error('the number of lines changed');
  return js.map((l, i) => {
    const ind = src2[i].match(/^ */)[0];
    return (marks[i] + ind + l.trim().replace(/(\S) {2,}(?=[=,;{])/g, '$1 ').replace(/ +\)/g, ')').replace(/(\w)\s+([,;])/g, '$1$2')).replace(/\s+$/, '');
  }).join('\n');
}
function read(name) {
  const parts = fs.readFileSync(path.join(D, name + '.txt'), 'utf8').split(/^\/\/== *(\w+) *\n/m), o = {};
  for (let i = 1; i < parts.length; i += 2) o[parts[i]] = parts[i + 1].replace(/\s+$/, '');
  if (o.typescript && !o.javascript) o.javascript = toJs(o.typescript);
  return Object.fromEntries(LANGS.filter(l => o[l]).map(l => [l, o[l]]));
}
const files = () => fs.existsSync(D) ? fs.readdirSync(D).filter(f => f.endsWith('.txt')).map(f => f.slice(0, -4)).sort() : [];

function check(list) {
  const py = python(), bad = [], tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'anim-')), java = [];
  const all = {};
  for (const n of list) {
    if (!py[n]) { bad.push(`${n}: there is no animation with this name and Python code`); continue; }
    let o; try { o = read(n); } catch (e) { bad.push(`${n} typescript: ${e.message}`); continue; }
    all[n] = o;
    const want = names(py[n]).join(' ');
    for (const l of LANGS) {
      if (!o[l]) { bad.push(`${n}: ${l} is missing`); continue; }
      const got = names(o[l]).join(' ');
      if (got !== want) bad.push(`${n} ${l}: the line names must be [${want}], found [${got}]`);
      const long = plain(o[l]).split('\n').find(x => x.length > 88);
      if (long) bad.push(`${n} ${l}: longer than 88 characters: ${long.trim()}`);
    }
    if (o.javascript) try { new vm.Script(`async function* _() {for (;;) {\n${plain(o.javascript)}\n}}`); } catch (e) { bad.push(`${n} javascript: ${e.message}`); }
    if (o.go) { const src = plain(o.go), [top, body] = hoist(src, GOF), t = [src, `${top}\nfunc _() {\nfor {\n${body}\n}\n}`].map(s => spawnSync('gofmt', ['-e'], { input: 'package p\n' + s, encoding: 'utf8' })); if (t.every(r => r.status)) bad.push(`${n} go: ${t[/^(func|type|var|const) /m.test(src) ? 0 : 1].stderr.split('\n')[0]}`); }
    if (o.rust) { const src = plain(o.rust), t = [src, `fn _a() {\nloop {\n${src}\n}\n}`].map(s => spawnSync('rustfmt', ['--edition', '2024', '--emit', 'stdout'], { input: s, encoding: 'utf8' })); if (t.every(r => r.status)) bad.push(`${n} rust: ${t[/^(fn|struct|impl|enum|async fn|const|type) /m.test(src) ? 0 : 1].stderr.split('\n').slice(0, 4).join(' ')}`); }
    if (o.java) { const [top, body] = hoist(plain(o.java), JAVAF); [`class A {\n${plain(o.java)}\n}`, `class A { Object m() throws Exception { for (;;) {\n${body}\n} }\n${top}\n}`].forEach((s, i) => { const f = path.join(tmp, `${n}__${i}.java`); fs.writeFileSync(f, s); java.push(f); }); }
  }
  if (java.length) {
    fs.writeFileSync(path.join(tmp, 'P.java'), `import javax.tools.*; import com.sun.source.util.*; import java.util.*; import java.nio.file.*;
public class P { public static void main(String[] a) throws Exception { var c = ToolProvider.getSystemJavaCompiler(); var fm = c.getStandardFileManager(null, null, null);
for (String f : Files.readAllLines(Path.of(a[0]))) { var d = new DiagnosticCollector<JavaFileObject>(); var t = (JavacTask) c.getTask(null, fm, d, List.of("--enable-preview", "--release", "21"), null, fm.getJavaFileObjects(f)); t.parse();
String e = ""; for (var x : d.getDiagnostics()) if (x.getKind() == Diagnostic.Kind.ERROR) { e = (x.getLineNumber() - 1) + ": " + x.getMessage(null); break; } System.out.println(f + "\\t" + e.replace("\\n", " ")); } } }`);
    fs.writeFileSync(path.join(tmp, 'list'), java.join('\n'));
    const r = spawnSync('java', [path.join(tmp, 'P.java'), path.join(tmp, 'list')], { encoding: 'utf8' }), e = {};
    if (r.status) bad.push('java: ' + r.stderr);
    r.stdout.split('\n').filter(Boolean).forEach(l => { const [f, m] = l.split('\t'); const n = path.basename(f).split('__'); (e[n[0]] = e[n[0]] || []).push(m); });
    for (const n in e) if (e[n].every(Boolean)) bad.push(`${n} java: line ${e[n][/^(static|class|record|interface|public|private)\b/.test(plain(all[n].java)) ? 0 : 1]}`);
  }
  fs.rmSync(tmp, { recursive: true });
  return bad;
}

const [cmd, ...rest] = process.argv.slice(2);
if (cmd === '--list') { const have = new Set(files()), py = python(), todo = Object.keys(py).filter(n => !have.has(n)); console.log(todo.join('\n')); console.error(`${Object.keys(py).length - todo.length} of ${Object.keys(py).length} done`); }
else if (cmd === '--show') { const py = python(); for (const n of rest) console.log(`=== ${n}\n${py[n]}\n`); }
else if (cmd === '--json') { const o = {}; for (const n of files()) o[n] = read(n); console.log(JSON.stringify(o)); }
else if (cmd === '--check') { const list = rest.length ? rest : files(), bad = check(list); console.log(bad.join('\n') || `${list.length} files, no problem`); process.exitCode = bad.length ? 1 : 0; }
else console.log(fs.readFileSync(__filename, 'utf8').split('*/')[0]);
