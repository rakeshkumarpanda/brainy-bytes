/* The JavaScript version of a TypeScript program: takes the types out and tidies the lines that become empty.
   node tools/sd-build/langs/_env/ts2js.js <slug>/<key>.ts ...      (paths below tools/sd-build/langs, writes the .js beside it)
   Read the result: a class field with only a type stays as an empty field, and a note may speak about types. */
const fs = require('fs'), path = require('path'), vm = require('vm');
const L = path.join(__dirname, '..'), w = {};
vm.runInNewContext(fs.readFileSync(path.join(L, '..', '..', '..', 'assets', 'ts-strip.js'), 'utf8'), { window: w });
for (const f of process.argv.slice(2)) {
  const src = fs.readFileSync(path.join(L, f), 'utf8');
  /* the parts of an assignment are separate programs */
  const js = src.split(/^(\/\/== *\w+ *)$/m).map(p => (/^\/\/==/.test(p) ? p : strip(p))).join('');
  fs.writeFileSync(path.join(L, f.replace(/\.ts$/, '.js')), js);
  console.log(f.replace(/\.ts$/, '.js'));
}
function strip(p) {
  p = p.split('\n').map(l => (/^\s*\/\/@/.test(l) ? l.replace(/TypeScript/g, 'JavaScript') : l)).join('\n');
  p = p.replace(/^(\s*\/\/@.*)$/gm, l => l.replace(/TypeScript/g, 'JavaScript'));
  const a = p.split('\n'), out = [];
  const j = w.TSSTRIP(p).split('\n');
  j.forEach((l, i) => { if (l.trim() || !(a[i] || '').trim()) out.push(l.replace(/\s+$/, '')); });
  return out.join('\n').replace(/\n{3,}/g, '\n\n').replace(/(\S) {2,}(?=[=,;{])/g, '$1 ').replace(/\((\w+) +\)/g, '($1)').replace(/(\S) {2,}\)/g, '$1)');
}
