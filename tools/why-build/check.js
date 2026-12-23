/* Lists the animations of the site and checks their clear-why words (assets/why/<subject>.js).
   Usage:  node tools/why-build/check.js [subject folder ...] [--dump file.json] [--width 390]
     no option    opens every chapter page, mounts every animation, and prints the ones without an entry,
                  entries nothing uses, entries shared by different animations, panels that did not show, parts of the
                  layout that are missing or cover each other, player bars that do not work, text wider than
                  its box and page errors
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
    /* the frame of the DSA pilot: every part in its place, nothing over anything else, and a player bar that works */
    const frame = [];
    const box = x => x && !x.hidden && x.getBoundingClientRect().height > 1 ? x.getBoundingClientRect() : null;
    if (cvz ? !w.querySelector('.cw-grid') : !w.querySelector('.an-main, .pk-ask')) frame.push('no frame');
    else {
      const parts = ['.z-head, .vz-head', '.why-ask, .cw-ask, .pk-ask', '.z-panel', '.why-rule, .cw-rule, .pk-rule', '.z-cwrap, .an-pic, .pk-stage', '.why-pad, .cw-side, .pk-side', '.cw-talk, .pk-talk', '.why-take, .cw-take, .pk-take', '.z-ctl, .vz-ctl', '.z-tips']
        .map(q => [q.split(',')[0], [...w.querySelectorAll(q)].find(box)]).filter(x => x[1]).map(([q, x]) => [q, x, box(x)]);
      const W = w.getBoundingClientRect();
      parts.forEach(([q, , a]) => { if (a.right > W.right + 2 || a.left < W.left - 2) frame.push(q + ' sticks out'); });
      for (let i = 0; i < parts.length; i++) for (let j = i + 1; j < parts.length; j++) {
        const [q, x, a] = parts[i], [r, y, c] = parts[j];
        if (x.contains(y) || y.contains(x)) continue;
        if (Math.min(a.right, c.right) - Math.max(a.left, c.left) > 3 && Math.min(a.bottom, c.bottom) - Math.max(a.top, c.top) > 3) frame.push(`${q} over ${r}`);
      }
      if (parts.length && !parts.some(x => x[0] === '.cw-talk')) frame.push('no speech bubble');
      if (n > 1) {
        const bar = w.querySelector(cvz ? '.z-ctl' : '.vz-ctl:has(.vz-play)'), sl = bar.querySelector('input[type=range]'), hit = q => { const b = bar.querySelector(q); if (b) b.click(); return !!b; };
        const at = v => cnt()[0] === v, is = (ok, what) => { if (!ok) frame.push(what); };
        hit(cvz ? '.cw-first' : '[data-a="reset"]');
        const z = cnt()[0];                                             /* some players count from 0 and some from 1 */
        is(z < 2, 'first button');
        is(hit(cvz ? '.stp' : '[data-a="fwd"]') && at(z + 1), 'next button');
        is(hit(cvz ? '.bk' : '[data-a="back"]') && at(z), 'back button');
        if (sl) { sl.value = 1; sl.dispatchEvent(new Event('input', { bubbles: true })); is(at(z + 1), 'slider'); } else is(false, 'no slider');
        is(hit(cvz ? '.cw-last' : '[data-a="end"]') && at(n), 'last button');
        await wait(40);
        const lines = w.querySelectorAll('.why-pl li:not(.why-e)').length;
        if (!native && w.querySelector('.why-pad:not([hidden])') && lines < Math.min(n, 3) - 1) frame.push(`notepad has ${lines} of ${n} lines`);
        is(!!bar.querySelector('select'), 'no speed');
      }
    }
    out.push({
      frame, key, title: tidy(head && head.querySelector('b,h3,h4') || head, 120), sub: tidy(head && head.querySelector('span:not(.vz-badge),p') || w.querySelector('.vz-sub'), 260),
      steps: n, say: tidy(now, 330), has: native || !!(window.WHY && WHY.entry(w)), native,
      shown: native || !!(ask && take && !take.hidden && (!n || n < 2 || !w.querySelector('.vz-msg,.z-read') || !w.querySelector('.why-pad').hidden)), wide
    });
    /* Reset builds the animation again, and the frame must come back with it */
    const rs = w.querySelector(cvz ? '.rs' : '.vz-reset');
    if (rs && !native) {
      const spot = document.createComment(''); w.before(spot);
      rs.click();
      await wait(30);
      const again = () => spot.nextElementSibling && spot.nextElementSibling.querySelector('.why-ask');
      for (let i = 0; i < 25 && !again(); i++) await wait(40);
      if (!again() && out[out.length - 1].has) frame.push('Reset loses the layout');
      spot.remove();
    }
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
    const bent = l.filter(x => x.frame.length).map(x => `${x.page} ${x.key}: ${x.frame.join(', ')}`);
    /* one entry must not serve two different animations. OK lists the pairs whose words fit both */
    const OK = ['pk:fibtree'], names = {};
    l.forEach(x => { const k = (words[s] || []).includes(x.key + '@' + x.page) ? x.key + '@' + x.page : x.key; (names[k] = names[k] || new Set()).add(x.title); });
    const shared = Object.keys(names).filter(k => names[k].size > 1 && !OK.includes(k));
    missing += no.length + hid.length + wide.length + bent.length + shared.length;
    console.log(`${s}: ${l.length} animations, ${new Set(l.map(x => x.key)).size} different, ${no.length} without words`);
    if (no.length && !dump) console.log('  missing: ' + no.join(', '));
    if (extra.length) console.log('  unused: ' + extra.join(', '));
    if (hid.length) console.log('  panels not shown: ' + hid.join(', '));
    if (bent.length) console.log('  layout: ' + bent.join('\n          '));
    if (shared.length) console.log('  same words for different animations: ' + shared.join(', '));
    if (wide.length) console.log('  too wide: ' + wide.join(', '));
  }
  bad.forEach(x => console.log('PROBLEM ' + x));
  if (dump) fs.writeFileSync(dump, JSON.stringify(res));
  process.exit(missing || bad.length ? 1 : 0);
})();
