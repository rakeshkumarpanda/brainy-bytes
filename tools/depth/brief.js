/* All a writer needs to know about a chapter page: its boxes as text, the programs with their real output, and what
   every animation says step by step with its first values.
     node tools/depth/brief.js content/rag/rg-intro.html            needs playwright */
const path = require('path'), { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch();
  for (const f of process.argv.slice(2)) {
    const p = await b.newPage({ viewport: { width: 1280, height: 900 } });
    await p.route('http*://**', r => r.abort());
    await p.goto('file://' + path.resolve(f));
    await p.waitForTimeout(400);
    console.log(await p.evaluate(async () => {
      const out = [], wait = t => new Promise(r => setTimeout(r, t)), T = e => (e.innerText || e.textContent).replace(/[ \t]+/g, ' ').replace(/\n\s*\n+/g, '\n').trim();
      for (const l of document.querySelectorAll('.cv-lesson')) {
        const link = document.querySelector(`.cv-stepper a[data-l="${l.dataset.l}"]`);
        if (link) link.click();
        await wait(150);
        out.push(`\n===== ${l.id} | ${l.querySelector('h2').textContent}`);
        for (const c of l.querySelectorAll('.cc-out, .cv-out, .out pre, .out, .pgv-out, .rg-tsout pre')) if (!c.querySelector('.out, pre') && c.textContent.trim()) out.push('OUTPUT\n' + c.textContent.trim());
        for (const v of l.querySelectorAll('.cvz')) {
          const st = v.cvzState, say = () => { const r = v.querySelector('.z-read'); return r ? T(r) : ''; };
          out.push('ANIMATION ' + (v.querySelector('h3, h4, .z-t') || v).textContent.trim().slice(0, 100));
          const seen = [];
          for (let i = 0; i < 60; i++) {
            const t = say();
            if (t && t !== seen[seen.length - 1]) seen.push(t);
            const n = [...v.querySelectorAll('button')].find(x => /^(step|next)/i.test(x.textContent.trim()) && !x.disabled);
            if (!n) break;
            n.click(); await wait(40);
            if (i > 2 && say() === t) break;
          }
          seen.forEach((t, i) => out.push(`  ${i}. ${t.replace(/\n/g, ' ')}`));
        }
      }
      return out.join('\n');
    }));
    await p.close();
  }
  await b.close();
})();
