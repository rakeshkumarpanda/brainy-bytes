/* ===== System Design, section 8 Interviews: animations of the case chapters 8.9 (web crawler and job scheduler),
   8.10 (ad clicks, top lists, metrics, leaderboards), 8.11 (key value store) and 8.12 (LLM gateway). The other chapters
   of the section use sdw-iv.js, sdw-iv2.js and sdw-iv4.js, and this file does not need them. All names begin with sdi3.
   Helpers: SDZ, FDZ and SDI3 below.
     SDI3.t(z, text, x, y, o)               one line of text, middle aligned on y. o.a, o.s, o.b, o.c, o.w (fits into w)
     SDI3.cell(z, x, y, w, h, text, col, o) a small box with a centred label. o.on, o.s, o.dash
     SDI3.pl(n, word, many)                 '1 page', '3 pages'
     SDI3.n(v)                              a whole number with commas
     SDI3.grow(c)                           the growing drawing: {title, sub, ask, take, nodes: {id: [title, body, x, y, w]},
                                            stages: [[ids, links, say, calc, cut]], out: {id: [say, calc]}} ===== */
const SDI3 = (() => {
  const { D } = MLZ, H = 58;
  const t = (z, s, x, y, o = {}) => D.text(z.g, String(s), x, y, { a: o.a, bl: 'middle', s: o.w ? MLZ.fit(z.g, String(s), o.w, o.s || 12, { b: o.b }) : (o.s || 12), b: o.b, c: o.c ? FDZ.col(z, o.c) : z.col.ink });
  function cell(z, x, y, w, h, s, col, o = {}) {
    if (col) MLZ.rr(z.g, x, y, w, h, 6, { fill: z.col.surf });
    MLZ.rr(z.g, x, y, w, h, 6, { fill: col ? FDZ.tint(z, col, o.on ? 0.42 : 0.2) : z.col.surf, stroke: col ? FDZ.col(z, col) : z.col.line, w: o.on ? 2.4 : 1, dash: o.dash });
    if (s !== '' && s !== undefined) t(z, s, x + w / 2, y + h / 2 + 1, { a: 'center', s: o.s || 11.5, b: true, w: w - 6 });
  }
  const pl = (n, w, many) => `${n} ${n === 1 ? w : many || w + 's'}`;
  const last = f => f[f.length - 1];
  const n = v => Math.round(v).toString().replace(/\B(?=(\d{3})+$)/g, ',');
  function grow(c) {
    return {
      title: c.title, sub: c.sub, ask: c.ask, rule: 'NAME THE PAIN, THEN ADD ONE BOX', W: 660, H: 330, take: c.take,
      params: [{ k: 'x', label: 'At the end, switch off', type: 'select', v: 'none', opts: [['none', 'Nothing']].concat(Object.keys(c.out).map(k => [k, c.nodes[k][0]])) }],
      tips: Object.keys(c.out).map(k => ({ t: `Switch off: ${c.nodes[k][0]}.`, set: { x: k }, play: true })),
      frames(p) {
        const on = [], li = [], fr = [];
        c.stages.forEach(([ids, links, say, calc, cut]) => { if (cut) cut.forEach(q => { const i = li.findIndex(l => l[0] + l[1] === q); if (i >= 0) li.splice(i, 1); }); on.push(...ids); li.push(...links); fr.push({ on: on.slice(), li: li.slice(), fresh: ids, say, calc }); });
        if (p.x !== 'none') fr.push({ on: on.slice(), li: li.slice(), fresh: [], off: p.x, say: c.out[p.x][0], calc: c.out[p.x][1] });
        return fr;
      },
      paint(z, f) {
        const B = id => { const [, , x, y, w] = c.nodes[id]; return { x, y, w: w || 140, h: H }; };
        f.li.forEach(([a, b, s]) => FDZ.link(z, B(a), B(b), s || '', { col: f.off === a || f.off === b ? 'red' : f.fresh.includes(a) || f.fresh.includes(b) ? 'accent' : 'ink2', dash: f.off === a || f.off === b ? [4, 4] : undefined }));
        f.on.forEach(id => { const [nm, body] = c.nodes[id], b = B(id); MLZ.rr(z.g, b.x, b.y, b.w, H, 10, { fill: z.col.surf }); FDZ.node(z, b.x, b.y, b.w, H, nm, f.off === id ? 'does not answer' : body, { col: f.off === id ? 'red' : f.fresh.includes(id) ? 'accent' : 'green', on: f.fresh.includes(id) || f.off === id, s: 11 }); });
        if (f.off) t(z, 'one box is dark', 330, 316, { a: 'center', s: 13, b: true, c: 'red' });
      }
    };
  }
  return { t, cell, pl, last, n, grow };
})();

/* ================================================================ 8.9 web crawler and job scheduler */
(() => {
  const { t, cell, pl, last, n, grow } = SDI3, COL = ['accent', 'orange', 'green', 'purple', 'red', 'teal'];

  CW.trace('sdi3growcrawl', grow({
    title: 'The crawler grows box by box', sub: 'We begin with one program that follows links and add a box only when something hurts. At the end you may switch one box off.',
    ask: 'Which box is there for which pain?',
    take: f => last(f).off ? 'The list of pages still to visit and the memory of what was seen are the heart. Fetchers and parsers are hands, and hands can be replaced.' : 'The hard boxes are not the ones that fetch. They are the ones that decide what to fetch next and what never to fetch again.',
    nodes: { web: ['The web', 'other people\u2019s servers', 10, 130, 130], fetch: ['Fetchers', '400 open requests', 184, 130, 130], store: ['Page store', 'raw pages, packed', 184, 246, 130], parse: ['Parsers', 'text and links', 358, 246, 124], seen: ['Seen filter', 'was here before', 524, 246, 126], front: ['Frontier', 'one line per site', 524, 130, 126], rules: ['Rules and DNS', 'robots.txt, addresses', 184, 16, 140], sched: ['Scheduler', 'when to come again', 440, 16, 140] },
    stages: [
      [['fetch', 'web'], [['web', 'fetch']], 'One program fetches a page, looks for links and follows them. For a site with 500 pages this is all you need.', '1 page each second'],
      [['store', 'parse'], [['fetch', 'store'], ['store', 'parse']], 'Fetching waits for strangers, and parsing needs our own processor. We separate them, and a page that is stored can be parsed again without asking its owner.', 'fetch once, parse often'],
      [['front'], [['parse', 'front', 'links'], ['front', 'fetch', 'next']], 'Hundreds of fetchers ran to the same popular site and brought it down. The frontier keeps one line for each site and gives out only what may be asked now.', '1 request for each site at a time'],
      [['seen'], [['parse', 'seen'], ['seen', 'front', 'new only']], 'The same links come up again and again. A filter remembers what was seen, so that only new addresses reach the frontier.', '10 billion addresses → 12 GB', ['parsefront']],
      [['rules'], [['rules', 'fetch']], 'Every site may say what robots must leave alone. We read this once a day and keep it, together with the addresses of the servers.', 'keep ≤ 24 hours'],
      [['sched'], [['sched', 'front', 'due again']], 'Pages change. A scheduler puts an address back into the frontier when it is time to look again, a newspaper each hour and an old essay twice a year.', 'due time for each page']],
    out: { front: ['The frontier is gone. Fetchers finish what they hold and then stand still. It is kept on disk in several parts, so another machine opens the same lines and goes on.', 'stand still, lose nothing'], seen: ['The filter is gone. We could fetch on, but we would fetch the same pages again. It is built again from the list of known addresses, and until then the crawl pauses.', 'pause and rebuild'], parse: ['The parsers stand still. Fetchers go on for a while and fill the store. No owner of a site is asked twice because of it.', 'work waits in the store'], rules: ['We cannot read the rules of new sites. Known sites go on with the kept copy, and unknown ones have to wait. Without rules we do not enter.', 'no rules → no visit'], sched: ['The scheduler is gone. New pages still come in through links. Known pages grow old, and nobody notices before tomorrow.', 'older, not broken'] }
  }));

  CW.trace('sdi3front', {
    title: 'One line for all, or one line for each site',
    sub: 'Each letter is a page on the site with this letter. A fetch takes one second. After the start of a fetch, the same site must be left alone for the pause you choose. Type your own pages.',
    ask: 'Twelve pages are waiting and only one site needs a rest. Why does everybody stand still?',
    rule: 'WAIT FOR A SITE, NEVER BEHIND A SITE',
    take: f => { const l = last(f); return `${pl(l.p.w, 'fetcher')} needed ${l.end} seconds, and ${l.idle} of them were spent waiting. The site with the most pages needs at least ${l.floor} seconds, whatever you do.`; },
    W: 660, H: 330,
    params: [{ k: 'q', label: 'Pages in the order in which they were found', type: 'text', v: 'a a a a b b c d' }, { k: 'g', label: 'Pause for one site, seconds', min: 1, max: 12, v: 5 }, { k: 'w', label: 'Fetchers', min: 1, max: 4, v: 1 }, { k: 'm', label: 'Order', type: 'select', v: 'one', opts: [['one', 'One line for all'], ['each', 'One line for each site']] }],
    tips: [{ t: 'One line. The first site blocks everybody.', set: { q: 'a a a a b b c d', g: 5, w: 1, m: 'one' }, play: true }, { t: 'The same pages with one line for each site.', set: { q: 'a a a a b b c d', g: 5, w: 1, m: 'each' }, play: true }, { t: 'Four fetchers, and still one large site.', set: { q: 'a a a a a a b c', g: 5, w: 4, m: 'each' }, play: true }],
    frames(p) {
      const Q = String(p.q).toLowerCase().split(/[\s,]+/).filter(Boolean);
      if (!Q.length || Q.some(x => !/^[a-f]$/.test(x))) throw new Error('Write letters from a to f with spaces between them, one for each page.');
      if (Q.length > 14) throw new Error('At most 14 pages, so that the picture stays readable.');
      const sites = [...new Set(Q)], rest = {}, free = Array(p.w).fill(0), wait = Q.slice(), plan = [], floor = Math.max(...sites.map(s => (Q.filter(x => x === s).length - 1) * p.g + 1)), fr = [];
      let line = 0;
      const push = (say, calc) => fr.push({ p, sites, plan: plan.slice(), wait: wait.slice(), say, calc, floor, end: Math.max(0, ...plan.map(q => q.at + 1)), idle: 0 });
      push(`${pl(Q.length, 'page')} on ${pl(sites.length, 'site')} wait to be fetched.`, `pause ${p.g} s, ${pl(p.w, 'fetcher')}`);
      while (wait.length) {
        let w = 0; free.forEach((v, i) => { if (v < free[w]) w = i; });
        let i = 0;
        if (p.m === 'each') wait.forEach((s, j) => { if (Math.max(free[w], rest[s] || 0) < Math.max(free[w], rest[wait[i]] || 0)) i = j; });
        const s = wait[i], at = Math.max(free[w], rest[s] || 0, p.m === 'one' ? line : 0), lost = at - free[w];
        wait.splice(i, 1); rest[s] = at + p.g; free[w] = at + 1; line = at; plan.push({ s, at, w });
        push(lost ? `The fetcher waits ${pl(lost, 'second')}, because ${p.m === 'one' ? `the next page in the line belongs to site ${s}, which needs its rest` : 'every site with pages left needs its rest'}. Then it fetches from ${s}.` : `A page of site ${s} is fetched at second ${at}. Site ${s} rests until second ${at + p.g}.`, `${s} at ${at} s${lost ? `, ${lost} s lost` : ''}`);
      }
      const l = last(fr); l.idle = l.end * p.w - Q.length;
      return fr;
    },
    paint(z, f) {
      const X0 = 64, W = 580, T = Math.max(f.floor, 12, ...f.plan.map(q => q.at + f.p.g)), X = v => X0 + v * W / (T + 1), h = Math.min(38, 200 / f.sites.length);
      f.sites.forEach((s, i) => {
        const y = 40 + i * (h + 6), c = COL['abcdef'.indexOf(s)];
        t(z, 'site ' + s, 12, y + h / 2, { s: 12.5, b: true, c });
        MLZ.D.line(z.g, X0, y + h, X0 + W, y + h, z.col.line, 1);
        f.plan.filter(q => q.s === s).forEach(q => { const e = Math.min(X(q.at + f.p.g), X0 + W); MLZ.rr(z.g, X(q.at), y + 2, e - X(q.at), h - 4, 4, { fill: FDZ.tint(z, c, 0.14) }); cell(z, X(q.at), y + 2, Math.max(9, X(q.at + 1) - X(q.at)), h - 4, '', c, { on: q === last(f.plan) }); });
      });
      const y = 52 + f.sites.length * (h + 6), st = T > 30 ? 10 : 5;
      for (let v = 0; v <= T; v += st) t(z, v + ' s', X(v), y, { a: 'center', s: 11, c: 'ink2' });
      t(z, 'dark: the fetch, light: the site rests', X0, 20, { s: 12, c: 'ink2' });
      t(z, f.wait.length ? 'still waiting:' : 'ready:', 12, 304, { s: 12.5, b: true });
      f.wait.forEach((s, i) => cell(z, 104 + i * 30, 291, 26, 26, s, COL['abcdef'.indexOf(s)]));
      t(z, f.wait.length ? '' : `all fetched after ${f.end} seconds`, 104, 304, { s: 14, b: true, c: 'green' });
    }
  });

  CW.trace('sdi3clean', {
    title: 'How many pages are behind these links',
    sub: 'We stand on the page https://shop.example/tea/ and found these links. Each one is brought into one standard form and looked up in the memory. Type your own links with spaces between them.',
    ask: 'Six links look different. Must we fetch six pages?',
    rule: 'FIRST CLEAN, THEN LOOK UP, THEN FETCH',
    take: f => { const l = last(f); return `${pl(l.rows.length, 'link')}, ${pl(l.rows.filter(r => r.v === 'new').length, 'visit')}. ${l.rows.some(r => r.v === 'too deep') ? 'The memory cannot help against a site that invents new addresses for ever. Only a limit can.' : l.p.m === 'raw' ? 'Without cleaning, each spelling counts as a new page, and the owner of the site pays for it.' : 'Cleaning needs no request at all. It is the cheapest page that you never fetch.'}`; },
    W: 660, H: 330,
    params: [{ k: 'u', label: 'Links on the page', type: 'text', v: 'green?size=2&colour=red HTTPS://SHOP.example/tea/green?colour=red&size=2 green?size=2&colour=red&utm_source=mail green?size=2&colour=red#price ../coffee' }, { k: 'm', label: 'Before the lookup', type: 'select', v: 'clean', opts: [['clean', 'Bring into standard form'], ['raw', 'Take the link as it is']] }, { k: 'd', label: 'Longest path, in parts', min: 1, max: 8, v: 5 }],
    tips: [{ t: 'Five links, cleaned first.', set: { u: 'green?size=2&colour=red HTTPS://SHOP.example/tea/green?colour=red&size=2 green?size=2&colour=red&utm_source=mail green?size=2&colour=red#price ../coffee', m: 'clean', d: 5 }, play: true }, { t: 'The same links without cleaning.', set: { u: 'green?size=2&colour=red HTTPS://SHOP.example/tea/green?colour=red&size=2 green?size=2&colour=red&utm_source=mail green?size=2&colour=red#price ../coffee', m: 'raw', d: 5 }, play: true }, { t: 'A trap: the links grow longer and longer.', set: { u: 'next next/next next/next/next next/next/next/next next/next/next/next/next', m: 'clean', d: 4 }, play: true }],
    frames(p) {
      const L = String(p.u).split(/\s+/).filter(Boolean), base = 'https://shop.example/tea/', noise = ['utm_source', 'utm_medium', 'sessionid', 'ref'], seen = new Set(), rows = [], fr = [];
      if (!L.length) throw new Error('Write at least one link.'); if (L.length > 6) throw new Error('At most 6 links, so that the picture stays readable.');
      const push = (say, calc) => fr.push({ p, rows: rows.map(r => ({ ...r })), size: seen.size, say, calc });
      push(`The parser found ${pl(L.length, 'link')} on the page. The memory is still empty.`, 'seen: 0');
      L.forEach((raw, i) => {
        let u; try { u = new URL(raw, base); } catch (e) { throw new Error(`I cannot read the link ${raw}.`); }
        if (!/^https?:$/.test(u.protocol)) throw new Error('Use links that begin with http or https, or relative ones.');
        const did = [];
        if (!/^https?:/i.test(raw)) did.push('made it a full address');
        if (/^https?:\/\/[^/]*[A-Z]/.test(raw) || /^HTTPS?:/.test(raw)) did.push('wrote the host in small letters');
        if (u.hash) did.push('dropped the part after #'); u.hash = '';
        const q = [...u.searchParams], k = q.filter(([a]) => !noise.includes(a)); if (k.length < q.length) did.push('dropped a tracking part');
        const s = k.slice().sort((a, b) => (a[0] + a[1] < b[0] + b[1] ? -1 : 1)); if (s.some((x, j) => x !== k[j])) did.push('sorted the parameters');
        u.search = s.length ? '?' + s.map(x => x.join('=')).join('&') : '';
        const key = p.m === 'raw' ? raw : u.href, deep = u.pathname.split('/').filter(Boolean).length > p.d;
        const v = deep ? 'too deep' : seen.has(key) ? 'seen' : 'new'; if (v === 'new') seen.add(key);
        rows.push({ raw, key, v });
        push(`${p.m === 'raw' ? 'We take the link as it is.' : did.length ? `We ${did.join(', ')}.` : 'This link was clean already.'} ${v === 'new' ? 'The memory does not know it, so it goes to the frontier.' : v === 'seen' ? 'The memory knows it, so nobody fetches it again.' : `The path has more than ${pl(p.d, 'part')}. It looks like a trap, and we leave it.`}`, `link ${i + 1}: ${v}`);
      });
      return fr;
    },
    paint(z, f) {
      t(z, 'link as found', 16, 20, { s: 12, b: true, c: 'ink2' }); t(z, f.p.m === 'raw' ? 'what we look up' : 'standard form', 236, 20, { s: 12, b: true, c: 'ink2' });
      f.rows.forEach((r, i) => {
        const y = 34 + i * 40, c = r.v === 'new' ? 'green' : r.v === 'seen' ? 'accent' : 'orange', on = i === f.rows.length - 1;
        cell(z, 12, y, 210, 32, '', '', {}); t(z, r.raw.length > 38 ? r.raw.slice(0, 36) + '…' : r.raw, 18, y + 17, { s: 11.5, w: 198 });
        cell(z, 230, y, 330, 32, '', c, { on }); t(z, r.key.length > 60 ? r.key.slice(0, 58) + '…' : r.key, 236, y + 17, { s: 11.5, w: 318 });
        cell(z, 568, y, 80, 32, r.v, c, { on });
      });
      t(z, `addresses in the memory: ${f.size}`, 16, 300, { s: 14, b: true }); t(z, `visits saved: ${f.rows.length - f.size}`, 646, 300, { a: 'right', s: 14, b: true, c: 'green' });
    }
  });

  CW.trace('sdi3lease', {
    title: 'A job is lent, not given',
    sub: 'Worker A borrows a job and freezes after 10 seconds. Another worker asks for work every 5 seconds. Choose the length of the loan, the work, the pause, and which of the two protections is on.',
    ask: 'Worker A does not answer. Is it dead, or is it only slow?',
    rule: 'A LOAN ENDS BY ITSELF. A NUMBER TELLS THE OLD BORROWER FROM THE NEW ONE',
    take: f => { const l = last(f), a = l.res.filter(r => r.ok).length; return a > 1 ? `The result was written ${a} times. Nobody did anything wrong, but nobody checked the number either.` : l.lanes.length > 1 ? `${pl(l.lanes.length, 'worker')} did the job, and only one result counts. The work was done again, the record is right.` : 'The loan was long enough, or it was renewed in time. One worker, one result.'; },
    W: 660, H: 330,
    params: [{ k: 'l', label: 'Length of the loan, seconds', min: 10, max: 90, step: 5, v: 30 }, { k: 'w', label: 'Seconds of work', min: 10, max: 60, step: 5, v: 20 }, { k: 'p', label: 'Pause of worker A, seconds', min: 0, max: 90, step: 5, v: 40 }, { k: 'h', label: 'Renew the loan while working', type: 'select', v: 'yes', opts: [['yes', 'Yes'], ['no', 'No']] }, { k: 'f', label: 'Check the number at the end', type: 'select', v: 'no', opts: [['no', 'No'], ['yes', 'Yes']] }],
    tips: [{ t: 'A freezes, B takes over, and both write.', set: { l: 30, w: 20, p: 40, h: 'yes', f: 'no' }, play: true }, { t: 'The same with a check of the number.', set: { l: 30, w: 20, p: 40, h: 'yes', f: 'yes' }, play: true }, { t: 'No pause, but the loan is shorter than the work.', set: { l: 15, w: 40, p: 0, h: 'no', f: 'yes' }, play: true }, { t: 'A long loan, and A freezes for good. See how late B begins.', set: { l: 90, w: 20, p: 90, h: 'no', f: 'yes' }, play: true }],
    frames(p) {
      const lanes = [], res = [], fr = []; let until = 0, tok = 0, done = false, now = 0;
      const push = (say, calc) => fr.push({ p, now, lanes: lanes.map(a => ({ ...a, busy: a.busy.map(b => b.slice()) })), res: res.slice(), until, tok, done, say, calc });
      const N = 'ABCD';
      for (now = 0; now <= 260; now += 5) {
        for (const a of lanes) {
          if (a.end) continue;
          if (a.i === 0 && p.p && now === 10) { a.frozen = [10, 10 + p.p]; push(`At second 10 worker A stops in the middle of its work. It does not know it, and nobody else does either.`, 'A: pause begins'); }
          const f = a.frozen && now >= a.frozen[0] && now < a.frozen[1];
          if (a.frozen && now === a.frozen[1]) push(`At second ${now} worker A wakes up. For A no time has passed, so it goes on working.${a.tok < tok ? ` The job carries number ${tok} now, and A still holds number ${a.tok}.` : ''}`, `A: awake at ${now} s`);
          const slept = a.frozen && now - 5 >= a.frozen[0] && now - 5 < a.frozen[1];
          if (!slept && now > a.from) { const b = a.busy; if (b.length && b[b.length - 1][1] === now - 5) b[b.length - 1][1] = now; else b.push([now - 5, now]); a.did += 5; }
          if (!f && p.h === 'yes' && a.tok === tok && until > now && !done) until = now + p.l;
          if (a.did >= p.w) {
            a.end = now; const ok = p.f === 'yes' ? a.tok === tok && !done : true; res.push({ who: N[a.i], ok, at: now, tok: a.tok }); if (ok) done = true;
            push(`At second ${now} worker ${N[a.i]} is ready and writes its result${p.f === 'yes' ? ` with number ${a.tok}` : ''}. ${ok ? (res.filter(r => r.ok).length > 1 ? 'It is the second result for the same job.' : 'The job is done.') : `The job ${done ? 'is done with' : 'carries'} number ${tok}, so no row is changed.`}`, `${N[a.i]} writes: ${ok ? 'taken' : 'refused'}`);
          }
        }
        if (!done && now >= until && lanes.length < 4 && (now === 0 || lanes.length)) {
          tok++; until = now + p.l; lanes.push({ i: lanes.length, from: now, tok, did: 0, busy: [], end: 0 });
          push(now ? `At second ${now} the loan has ended. Worker ${N[lanes.length - 1]} asks for work and gets the job with number ${tok}.` : `Worker A borrows the job. It gets number 1 and must be back by second ${p.l}.`, `${N[lanes.length - 1]}: number ${tok}, until ${until} s`);
        }
        if (done && lanes.every(a => a.end || a.frozen && a.frozen[1] > 250)) break;
      }
      return fr;
    },
    paint(z, f) {
      const T = 150, X = v => 76 + Math.min(v, T) * 560 / T;
      for (let v = 0; v <= T; v += 25) { MLZ.D.line(z.g, X(v), 34, X(v), 236, z.col.line, 1); t(z, v + ' s', X(v), 22, { a: 'center', s: 11, c: 'ink2' }); }
      MLZ.D.line(z.g, X(f.now), 34, X(f.now), 236, FDZ.col(z, 'red'), 2);
      f.lanes.forEach((a, i) => {
        const y = 44 + i * 48; t(z, 'worker ' + 'ABCD'[i], 10, y + 14, { s: 12.5, b: true }); t(z, 'number ' + a.tok, 10, y + 30, { s: 11, c: 'ink2' });
        if (a.frozen && f.now > a.frozen[0]) cell(z, X(a.frozen[0]), y + 4, X(Math.min(f.now, a.frozen[1])) - X(a.frozen[0]), 30, 'frozen', 'purple', { dash: [4, 3] });
        a.busy.forEach(b => cell(z, X(b[0]), y + 4, Math.max(3, X(b[1]) - X(b[0])), 30, b[1] - b[0] > 9 ? 'works' : '', 'accent'));
        const r = f.res.find(q => q.who === 'ABCD'[i]); if (r) cell(z, Math.min(X(r.at) + 4, 578), y + 4, 72, 30, r.ok ? 'written' : 'refused', r.ok ? 'green' : 'orange', { on: true });
      });
      const k = f.res.filter(r => r.ok).length;
      cell(z, 12, 254, 206, 54, f.done ? 'job: done' : `lent until second ${f.until}`, f.done ? 'green' : 'accent', { s: 13.5 }); cell(z, 228, 254, 206, 54, `number of the job: ${f.tok}`, 'purple', { s: 13.5 }); cell(z, 444, 254, 204, 54, `results written: ${k}`, k > 1 ? 'red' : k ? 'green' : '', { s: 13.5, on: k > 1 });
    }
  });

  CW.trace('sdi3herd', {
    title: 'Everybody wants midnight',
    sub: 'Many jobs were planned for the same minute. Each runs for 30 seconds in one place. Choose how many places there are and over how many minutes the jobs are spread.',
    ask: 'The machines sleep all day. Why are the reports late every morning?',
    rule: 'PLACES NEEDED = STARTS PER SECOND × SECONDS FOR EACH JOB',
    take: f => { const l = last(f), need = l.p.s ? Math.ceil(l.p.n / (l.p.s * 60) * 30) : l.p.n; return `The last job was ready after ${l.at} minutes, and the line was ${n(l.top)} jobs long at its worst. Without any waiting this plan needs ${n(need)} places.`; },
    W: 660, H: 320,
    params: [{ k: 'n', label: 'Jobs', type: 'select', num: true, v: 100000, opts: [[20000, '20,000'], [50000, '50,000'], [100000, '100,000']] }, { k: 'c', label: 'Places', type: 'select', num: true, v: 1000, opts: [[500, '500'], [1000, '1,000'], [2000, '2,000']] }, { k: 's', label: 'Spread over', type: 'select', num: true, v: 0, opts: [[0, 'one moment'], [15, '15 minutes'], [30, '30 minutes'], [60, '60 minutes']] }],
    tips: [{ t: 'All at midnight.', set: { n: 100000, c: 1000, s: 0 }, play: true }, { t: 'The same jobs within an hour.', set: { n: 100000, c: 1000, s: 60 }, play: true }, { t: 'Twice the places instead.', set: { n: 100000, c: 2000, s: 0 }, play: true }],
    frames(p) {
      const cap = p.c / 30 * 300, fr = []; let wait = p.s ? 0 : p.n, came = p.s ? 0 : p.n, done = 0, top = wait; const hist = [wait];
      const push = (at, say, calc) => fr.push({ p, at, wait, came, done, top, hist: hist.slice(), say, calc });
      push(0, p.s ? 'It is midnight. The jobs come evenly, one after the other.' : `It is midnight, and ${n(p.n)} jobs are due in the same second.`, `can do ${n(cap)} in 5 minutes`);
      for (let m = 5; m <= 120 && done < p.n - 0.5; m += 5) {
        const c = p.s ? Math.min(p.n - came, p.n * 5 / p.s) : 0; came += c; const d = Math.min(wait + c, cap); wait = Math.max(0, wait + c - d); done = done + d; top = Math.max(top, wait); hist.push(wait);
        push(m, `After ${m} minutes ${n(done)} jobs are ready. ${wait > 0.5 ? `${n(wait)} stand in the line.` : 'Nobody is waiting.'}`, `waiting ${n(wait)}`);
      }
      return fr;
    },
    paint(z, f) {
      t(z, 'jobs in the line, every 5 minutes', 16, 20, { s: 12.5, b: true });
      const w = 616 / 25; MLZ.D.line(z.g, 20, 220, 640, 220, z.col.line, 1.4);
      f.hist.forEach((v, i) => { const h = Math.max(v ? 3 : 0, v / f.p.n * 170); if (h) MLZ.rr(z.g, 22 + i * w, 220 - h, w - 4, h, 3, { fill: FDZ.tint(z, 'orange', 0.7), stroke: FDZ.col(z, 'orange'), w: 1 }); if (i % 4 === 0) t(z, i * 5 + ' min', 22 + i * w + 10, 234, { a: 'center', s: 10.5, c: 'ink2' }); });
      if (f.top < 1) t(z, 'the line stays empty', 330, 130, { a: 'center', s: 15, b: true, c: 'green' });
      cell(z, 16, 254, 202, 46, `waiting: ${n(f.wait)}`, f.wait ? 'orange' : 'green', { s: 13.5 }); cell(z, 229, 254, 202, 46, `ready: ${n(f.done)}`, 'green', { s: 13.5 }); cell(z, 442, 254, 202, 46, `places: ${n(f.p.c)}`, 'accent', { s: 13.5 });
    }
  });
})();
