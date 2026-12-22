/* Lists the animations of the site and checks their clear-why words (assets/why/<subject>.js).
   Usage:  node tools/why-build/check.js [subject folder ...] [--dump file.json] [--width 390]
     no option    opens every chapter page, mounts every animation, and prints the ones without an entry,
                  entries nothing uses, panels that did not show, text wider than its box and page errors
     --width n    width of the window in pixels, 1280 when not given, 390 for a phone
     --dump file  also writes key, page, title, subtitle, steps and the last explanation of each animation, which is
                  what you need to read before writing an entry
   Run it after a new chapter or animation is added. Exit code 1 when something is missing. */
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const ROOT = path.resolve(__dirname, '../..');
const args = process.argv.slice(2);
const di = args.indexOf('--dump');
const dump = di >= 0 ? args.splice(di, 2)[1] : null;
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.wasm': 'application/wasm', '.png': 'image/png' };
const wi = args.indexOf('--width');
const width = wi >= 0 ? +args.splice(wi, 2)[1] : 1280;
const C = path.join(ROOT, 'content');
const subjects = args.length ? args : fs.readdirSync(C).filter(d => fs.statSync(path.join(C, d)).isDirectory() && d !== '_template');

const inPage = async () => {
  const tidy = (e, n) => e ? e.textContent.replace(/\s+/g, ' ').trim().slice(0, n) : '';
  const wait = ms => new Promise(r => setTimeout(r, ms));
  dispatchEvent(new Event('beforeprint'));
  try { if (typeof CVZ !== 'undefined') CVZ.mountAll(document); } catch (e) { /* no canvas animations here */ }
  try { VIZ.mountAll(document); } catch (e) { /* no players here */ }
  /* show every lesson, so that sizes can be measured */
  const st = document.createElement('style');
  st.textContent = '[data-l],.jsec,.cv-lesson,.ps-pane,.cv-pane{display:block!important}'; document.head.append(st);
  document.querySelectorAll('.cv-lesson[hidden],.jsec[hidden],.cv-pane[hidden],section[hidden]').forEach(x => { x.hidden = false; });
  await wait(250);
  const out = [];
  for (const w of document.querySelectorAll('.cvz[data-viz], .viz[data-viz]')) {
    const cvz = w.classList.contains('cvz');
    const key = window.WHY ? WHY.keyOf(w) : '';
    const cnt = () => { const m = /(\d+)\s*(?:of|\/)\s*(\d+)/.exec(tidy(w.querySelector(cvz ? '.z-pos' : '.vz-cnt'), 40)); return m ? [+m[1], +m[2]] : [0, 0]; };
    let [k, n] = cnt();
    if (n) {
      if (cvz) { const b = w.querySelector('.stp'); for (let i = k; i < Math.min(n, 260); i++) b.click(); }
      else { const b = w.querySelector('[data-a="end"]'); if (b) b.click(); }
    }
    /* the panels repaint on the next frame, which can be late when several checks run at once */
    const pad = () => { const a = w.querySelector('.why-take'), q = w.querySelector('.why-pad'); return a && !a.hidden && q && !q.hidden; };
    await wait(30);
    for (let i = 0; i < 25 && !pad(); i++) { if (!w.querySelector('.why-ask') || (!n && i > 3)) break; await wait(40); }
    const read = w.querySelector(cvz ? '.z-read' : '.vz-msg');
    const now = read && (read.querySelector('.cai-now') || read);
    const head = w.querySelector(cvz ? '.z-head' : '.vz-head');
    const native = !!w.querySelector('.pk-ask, .cw-ask'), ask = w.querySelector('.why-ask'), take = w.querySelector('.why-take');
    const wide = [...w.querySelectorAll('.why')].filter(x => !x.hidden && x.scrollWidth > x.clientWidth + 1).map(x => x.className);
    out.push({
      key, title: tidy(head && head.querySelector('b,h3,h4') || head, 120), sub: tidy(head && head.querySelector('span:not(.vz-badge),p') || w.querySelector('.vz-sub'), 260),
      steps: n, say: tidy(now, 330), has: native || !!(window.WHY && WHY.entry(w)), native,
      shown: native || !!(ask && take && !take.hidden && (!n || n < 2 || !w.querySelector('.vz-msg,.z-read') || !w.querySelector('.why-pad').hidden)), wide
    });
  }
  return { out, words: window.WHY ? Object.keys(WHY.data) : [], page: location.pathname.split('/').pop().replace('.html', '') };
};

(async () => {
  const b = await chromium.launch();
  const jobs = [];
  subjects.forEach(s => fs.readdirSync(path.join(C, s)).filter(f => f.endsWith('.html')).forEach(f => {
    if (/class="c?viz"|class="cvz"/.test(fs.readFileSync(path.join(C, s, f), 'utf8'))) jobs.push([s, f]);
  }));
  const res = {}, words = {}, bad = [];
  subjects.forEach(s => { res[s] = []; });
  const worker = async () => {
    const ctx = await b.newContext({ viewport: { width, height: 900 } });
    /* the pages are served from disk under a made up address, because fetch (sql.js, data files) is refused on file:// */
    await ctx.route(/^https?:/, r => {
      const u = new URL(r.request().url()), f = path.join(ROOT, decodeURIComponent(u.pathname));
      if (u.host !== 'site.test' || !fs.existsSync(f) || fs.statSync(f).isDirectory()) return r.abort();
      return r.fulfill({ path: f, contentType: TYPES[path.extname(f)] || 'application/octet-stream' });
    });
    while (jobs.length) {
      const [s, f] = jobs.shift();
      const p = await ctx.newPage();
      p.on('pageerror', e => bad.push(`${s}/${f}: page error ${e.message}`));
      try {
        await p.goto(`http://site.test/content/${s}/${f}`, { waitUntil: 'load', timeout: 60000 });
        await p.waitForTimeout(300);
        const r = await p.evaluate(inPage);
        r.out.forEach(x => res[s].push({ page: r.page, ...x }));
        words[s] = r.words;
      } catch (e) { bad.push(`${s}/${f}: ${e.message.split('\n')[0]}`); }
      await p.close();
    }
  };
  await Promise.all(Array.from({ length: 4 }, worker));
  await b.close();
  let missing = 0;
  for (const s of subjects) {
    const l = res[s]; if (!l.length) continue;
    const no = [...new Set(l.filter(x => !x.has).map(x => x.key))].sort();
    const used = new Set(l.flatMap(x => [x.key, x.key + '@' + x.page]));
    const extra = (words[s] || []).filter(k => !used.has(k));
    const hid = l.filter(x => x.has && !x.shown).map(x => x.page + ' ' + x.key), wide = l.filter(x => x.wide.length).map(x => `${x.page} ${x.key} ${x.wide}`);
    missing += no.length + hid.length + wide.length;
    console.log(`${s}: ${l.length} animations, ${new Set(l.map(x => x.key)).size} different, ${no.length} without words`);
    if (no.length && !dump) console.log('  missing: ' + no.join(', '));
    if (extra.length) console.log('  unused: ' + extra.join(', '));
    if (hid.length) console.log('  panels not shown: ' + hid.join(', '));
    if (wide.length) console.log('  too wide: ' + wide.join(', '));
  }
  bad.forEach(x => console.log('PROBLEM ' + x));
  if (dump) fs.writeFileSync(dump, JSON.stringify(res));
  process.exit(missing || bad.length ? 1 : 0);
})();
