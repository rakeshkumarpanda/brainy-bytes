// Prints the project map: every subject with its folder, chapters, builder, own scripts and styles, and how deep it is written.
// node tools/map/map.js            the table, as Markdown
// node tools/map/map.js <subject>  one subject in full, with every chapter and its paragraph words
const fs = require('fs'), vm = require('vm'), path = require('path');
const ROOT = path.join(__dirname, '../..');
const at = (...p) => path.join(ROOT, ...p);
const ctx = { window: {} };
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(at('data/catalog.js'), 'utf8'), ctx);
const CAT = ctx.window.CATALOG;

const BUILDER = {
  dsa: 'dsa-build', java: 'java-build', javascript: 'js-build', python: 'python-build, py-build', golang: 'go-build', rust: 'rust-build',
  'manual-testing': 'mt-build', testng: 'path-build', 'api-manual-testing': 'api-build', 'api-automation': 'api-build', selenium: 'se-build',
  playwright: 'pw-build', k6: 'k6-build', jmeter: 'jmeter-build', sql: 'sql-build', 'ml-maths': 'mlmath-build', 'machine-learning': 'ml-build',
  'deep-learning': 'ml-build', mlops: 'ml-build', 'computer-vision': 'cv-build', nlp: 'nlp-build', genai: 'genai-build', rag: 'rag-build',
  agents: 'agent-build', 'ai-security': 'aisec-build', ai: 'ai-build', 'edge-ai': 'edgeai-build', 'master-claude': 'claude-build',
  'cyber-security': 'cyber-build', 'ethical-hacking': 'eh-build', 'zero-trust': 'zt-build', 'code-playground': 'playground-build',
  'system-design': 'sd-build', fde: 'fde-build', linux: 'linux-build', git: 'git-build', cuda: 'cuda-build'
};

// every chapter link inside a subject, in the order of the catalog
function chapters(s) {
  const out = [];
  (function walk(v) {
    if (!v || typeof v !== 'object') return;
    if (typeof v.page === 'string' && /^content\/.*\.html/.test(v.page)) out.push({ title: v.title || '', href: v.page.split('#')[0] });
    for (const k of Object.keys(v)) walk(v[k]);
  })(s.modules);
  const seen = new Set();
  return out.filter(c => !seen.has(c.href) && seen.add(c.href) && fs.existsSync(at(c.href)));
}
// words of the paragraphs a reader can see, without quiz, code and hidden voice text
function words(href) {
  const h = fs.readFileSync(at(href), 'utf8').replace(/<script[\s\S]*?<\/script>|<style[\s\S]*?<\/style>/g, '');
  let n = 0;
  for (const m of h.matchAll(/<p(?=[\s>])([^>]*)>([\s\S]*?)<\/p>/g)) {
    if (/vt-talk/.test(m[1])) continue;
    n += m[2].replace(/<[^>]+>/g, ' ').split(/\s+/).filter(Boolean).length;
  }
  return n;
}
const median = a => a.length ? a.slice().sort((x, y) => x - y)[a.length >> 1] : 0;
function own(href, ext) {
  const h = fs.readFileSync(at(href), 'utf8');
  return [...h.matchAll(new RegExp(`assets/([\\w.-]+\\.${ext})`, 'g'))].map(m => m[1]);
}

const list = Array.isArray(CAT.subjects) ? CAT.subjects : Object.values(CAT.subjects);
const where = {};
for (const d of CAT.domains) for (const c of d.categories) for (const id of [...c.subjects, ...(c.groups || []).flatMap(g => g.subjects)]) where[id] = where[id] || c.title;
const pages = Object.fromEntries(list.map(s => [s.id, chapters(s)]));
// a script or style that only a few subjects load belongs to those subjects
const uses = {};
for (const s of list) for (const e of ['js', 'css']) for (const f of new Set(pages[s.id].flatMap(c => own(c.href, e)))) (uses[f] = uses[f] || []).push(s.id);

const want = process.argv[2];
if (want) {
  const s = list.find(x => x.id === want);
  if (!s) { console.error('no subject ' + want + '. Known: ' + list.map(x => x.id).join(', ')); process.exit(1); }
  console.log(`${s.title} (${s.id}), builder tools/${BUILDER[s.id] || '?'}`);
  for (const c of pages[s.id]) console.log(String(words(c.href)).padStart(6), c.href, ' ', c.title);
} else {
  console.log('| Subject id | Category | Pages | Median words | Folder | Builder (tools/) | Own scripts and styles |\n|---|---|---|---|---|---|---|');
  for (const s of list) {
    const p = pages[s.id];
    const mine = Object.keys(uses).filter(f => uses[f].length <= 2 && uses[f].includes(s.id)).sort();
    const dirs = [...new Set(p.map(c => path.dirname(c.href)))].join(', ');
    console.log(`| ${s.id} | ${where[s.id] || 'not in a category'} | ${p.length} | ${median(p.map(c => words(c.href)))} | ${dirs} | ${BUILDER[s.id] || ''} | ${mine.join(', ')} |`);
  }
  const all = list.flatMap(s => pages[s.id]);
  console.log(`\n${list.length} subjects, ${all.length} pages.`);
}
