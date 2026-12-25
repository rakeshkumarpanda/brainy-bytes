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

/* ================================================================ 8.10 ad clicks, top lists, metrics, leaderboards */
(() => {
  const { t, cell, pl, last, n, grow } = SDI3;

  CW.trace('sdi3growcount', grow({
    title: 'The click counter grows box by box', sub: 'We begin with one table with a number for each advertisement and add a box only when something hurts. At the end you may switch one box off.',
    ask: 'Which box is there for which pain?',
    take: f => last(f).off ? 'As long as the log has every click, each number behind it can be calculated again.' : 'The raw clicks are the truth. Every other number is a summary, and a summary may be thrown away and made anew.',
    nodes: { phone: ['Phones', '50,000 clicks a second', 10, 130, 134], col: ['Collectors', 'check, answer, write', 180, 130, 130], log: ['Log', 'every click, in order', 346, 130, 130], sum: ['Summing jobs', 'minutes in memory', 346, 20, 130], sums: ['Table of sums', 'ad and minute', 516, 130, 134], dash: ['Dashboard', 'one minute old', 516, 20, 134], raw: ['Raw files', 'kept for a year', 346, 246, 130], night: ['Nightly count', 'counts all again', 516, 246, 134] },
    stages: [
      [['phone', 'col', 'sums'], [['phone', 'col'], ['col', 'sums', '+1']], 'A server adds one to a row for each click. For a shop with a hundred clicks an hour this is enough.', '1 click = 1 change'],
      [['log'], [['col', 'log']], 'A popular advertisement gets 2,000 clicks a second, and one row takes about 200 changes. The servers now only write each click to the end of a log and say thank you.', '200 changes < 2,000 clicks', ['colsums']],
      [['sum'], [['log', 'sum'], ['sum', 'sums']], 'Jobs read the log, add up a minute in memory and write one sum for each advertisement. A thousand clicks became one change.', '1 change for each ad and minute'],
      [['dash'], [['sums', 'dash']], 'Advertisers look at the last hour or at the last year. They read ready sums, and never the clicks.', '60 rows for an hour'],
      [['raw'], [['log', 'raw']], 'The log keeps a week. All raw clicks also go into cheap files, because one day somebody will ask why.', '200 GB each day'],
      [['night'], [['raw', 'night'], ['night', 'sums']], 'The quick sums miss clicks that came very late. Every night a second program counts all raw clicks again, and its number goes on the bill.', 'quick number, then right number', []]],
    out: { sum: ['The summing jobs stand still. No click is lost, because the log goes on growing. The dashboard shows an old minute, and afterwards the jobs catch up.', 'late, not lost'], sums: ['The table of sums is gone. We build it again from the raw files. Until then nobody sees numbers, and no money is lost.', 'raw → sums, again'], log: ['The log does not take clicks. The collectors keep them on their own disks for some minutes and send them later. If that is full too, clicks are really lost.', 'the only dangerous gap'], night: ['The nightly count does not run. The screen still works. No bill is sent until it has run, and that is the right order.', 'no recount, no bill'], raw: ['The files cannot be written. The log still has the last seven days, so we have a week to repair it.', '7 days of patience'], dash: ['The dashboard is gone. Advertisers are nervous, and the counting does not notice.', 'reading apart from counting'] }
  }));

  CW.trace('sdi3window', {
    title: 'When is a minute over',
    sub: 'Each click is written as a letter, the second in which it happened, and the second in which it reached us, for example b50>66. The same letter twice is the same click, sent again. Choose how long to wait after the end of a minute.',
    ask: 'The minute ended five seconds ago. May we print the number?',
    rule: 'COUNT BY THE TIME ON THE PHONE. CLOSE THE MINUTE ONLY AFTER A WAIT',
    take: f => { const l = last(f), a = l.late.length; return `${a ? `${pl(a, 'click')} came after the minute was closed, and the nightly count must add ${a === 1 ? 'it' : 'them'}.` : 'No click came too late.'} ${l.dup ? 'A click that came twice was counted twice, and the advertiser would pay for it.' : `Each number was ready ${l.p.w} seconds after its minute.`}`; },
    W: 660, H: 340,
    params: [{ k: 'e', label: 'Clicks: name, happened > arrived', type: 'text', v: 'a5>7 b50>66 b50>68 c62>63 d58>95 e110>112 f130>131' }, { k: 'w', label: 'Wait after the end, seconds', min: 0, max: 60, step: 5, v: 10 }, { k: 'd', label: 'Same click again', type: 'select', v: 'yes', opts: [['yes', 'Count it once'], ['no', 'Count every line']] }],
    tips: [{ t: 'Wait 10 seconds. One click is too late.', set: { e: 'a5>7 b50>66 b50>68 c62>63 d58>95 e110>112 f130>131', w: 10, d: 'yes' }, play: true }, { t: 'Do not wait at all.', set: { e: 'a5>7 b50>66 b50>68 c62>63 d58>95 e110>112 f130>131', w: 0, d: 'yes' }, play: true }, { t: 'Wait 40 seconds, but count every line.', set: { e: 'a5>7 b50>66 b50>68 c62>63 d58>95 e110>112 f130>131', w: 40, d: 'no' }, play: true }],
    frames(p) {
      const E = String(p.e).trim().split(/\s+/).map(s => { const m = /^([a-z])(\d+)>(\d+)$/i.exec(s); if (!m) throw new Error(`I cannot read ${s}. Write a letter, a second, the sign > and a second, for example b50>66.`); const q = { id: m[1], h: +m[2], a: +m[3] }; if (q.a < q.h) throw new Error(`Click ${q.id} arrives before it happens.`); if (q.h >= 180 || q.a > 260) throw new Error('Clicks must happen before second 180 and arrive before second 260.'); return q; });
      if (E.length > 10) throw new Error('At most 10 clicks, so that the picture stays readable.');
      E.sort((x, y) => x.a - y.a);
      const S = { cnt: [0, 0, 0], closed: [0, 0, 0], late: [], seen: [], dup: 0, now: 0, all: [] }, fr = [];
      const push = (say, calc, o = {}) => fr.push({ p, ...S, cnt: S.cnt.slice(), closed: S.closed.slice(), late: S.late.slice(), all: S.all.slice(), say, calc, ...o });
      push(`Three minutes are open. Each one closes ${pl(p.w, 'second')} after its end.`, `close at ${60 + p.w}, ${120 + p.w}, ${180 + p.w}`);
      const close = until => { for (let m = 0; m < 3; m++) if (!S.closed[m] && (m + 1) * 60 + p.w < until) { S.closed[m] = 1; S.now = (m + 1) * 60 + p.w; push(`Second ${S.now}. Minute ${m + 1} is closed, and its number is written: ${S.cnt[m]}.`, `minute ${m + 1} = ${S.cnt[m]}`, { m }); } };
      E.forEach(q => {
        close(q.a); S.now = q.a; const m = Math.floor(q.h / 60), again = S.seen.includes(q.id);
        if (again && p.d === 'yes') { S.all.push({ ...q, v: 'again' }); push(`Click ${q.id} comes a second time. Its name is known, so nothing changes.`, `${q.id}: seen before`, { m }); return; }
        if (S.closed[m]) { S.late.push(q.id); S.all.push({ ...q, v: 'late' }); push(`Click ${q.id} happened at second ${q.h} and arrives at ${q.a}. Minute ${m + 1} is closed already, so it goes aside for the night.`, `${q.id}: ${q.a} > ${(m + 1) * 60 + p.w} ✗`, { m }); }
        else { S.cnt[m]++; if (again) S.dup++; S.all.push({ ...q, v: 'in' }); push(`Click ${q.id} arrives at second ${q.a}. It happened at ${q.h}, so it belongs to minute ${m + 1}${m !== Math.floor(q.a / 60) ? `, although it came in minute ${Math.floor(q.a / 60) + 1}` : ''}.${again ? ' It is the same click as before, and it is counted again.' : ''}`, `minute ${m + 1}: ${S.cnt[m]}`, { m }); }
        S.seen.push(q.id);
      });
      close(1e9);
      return fr;
    },
    paint(z, f) {
      for (let m = 0; m < 3; m++) {
        const x = 12 + m * 216, c = f.closed[m] ? 'green' : 'accent';
        FDZ.node(z, x, 14, 204, 138, `Minute ${m + 1}: second ${m * 60} to ${m * 60 + 59}`, '', { col: c, on: f.m === m });
        t(z, f.cnt[m], x + 102, 76, { a: 'center', s: 34, b: true }); t(z, f.closed[m] ? 'closed, number written' : `open until second ${(m + 1) * 60 + f.p.w}`, x + 102, 128, { a: 'center', s: 12.5, b: true, c });
      }
      t(z, 'clicks in the order of arrival', 14, 176, { s: 12.5, b: true });
      f.all.forEach((q, i) => cell(z, 12 + (i % 5) * 129, 190 + Math.floor(i / 5) * 40, 122, 32, `${q.id}  ${q.h} > ${q.a}`, q.v === 'in' ? 'green' : q.v === 'late' ? 'orange' : 'purple', { on: i === f.all.length - 1, s: 12.5 }));
      t(z, 'green counted, orange too late, purple a repeat', 14, 286, { s: 12, c: 'ink2' });
      t(z, `second ${f.now}`, 14, 318, { s: 15, b: true, c: 'accent' }); t(z, `kept for the night: ${f.late.length ? f.late.join(' ') : 'none'}`, 646, 318, { a: 'right', s: 14, b: true, c: f.late.length ? 'orange' : 'ink2' });
    }
  });

  CW.trace('sdi3topk', {
    title: 'The winner that nobody sent',
    sub: 'Three servers count songs. At the end each sends its own best ones, and we add up what arrives. Change the counts, how many each one sends, and how the listens are divided.',
    ask: 'A song is only third on every server. Can it be number one of all?',
    rule: 'A TOP LIST CAN BE JOINED ONLY IF ALL COUNTS OF ONE THING ARE IN ONE PLACE',
    take: f => { const l = last(f); return l.got === l.truth ? `The joined list names ${l.got}, and that is right. ${l.p.m === 'home' ? 'Each song lives on one server, so nobody can miss a part of it.' : `This time ${pl(l.p.k, 'song')} from each server ${l.p.k === 1 ? 'was' : 'were'} enough. Nothing guarantees it.`}` : `We announced ${l.got}, but the true winner is ${l.truth}. ${l.miss ? `${pl(l.miss, 'server')} had counted it and did not send it.` : ''}`; },
    W: 660, H: 350,
    params: [{ k: 'a', label: 'Server 1', type: 'text', v: 'ant9 bee8 owl7' }, { k: 'b', label: 'Server 2', type: 'text', v: 'dog9 elk8 owl7' }, { k: 'c', label: 'Server 3', type: 'text', v: 'gnu9 hen8 owl7' }, { k: 'k', label: 'Each one sends its best', min: 1, max: 4, v: 2 }, { k: 'm', label: 'Listens are divided', type: 'select', v: 'any', opts: [['any', 'By chance'], ['home', 'By the name of the song']] }],
    tips: [{ t: 'Each server sends its best two.', set: { a: 'ant9 bee8 owl7', b: 'dog9 elk8 owl7', c: 'gnu9 hen8 owl7', k: 2, m: 'any' }, play: true }, { t: 'The same listens, but each song has a home.', set: { a: 'ant9 bee8 owl7', b: 'dog9 elk8 owl7', c: 'gnu9 hen8 owl7', k: 2, m: 'home' }, play: true }, { t: 'Send three instead of two.', set: { a: 'ant9 bee8 owl7', b: 'dog9 elk8 owl7', c: 'gnu9 hen8 owl7', k: 3, m: 'any' }, play: true }],
    frames(p) {
      const read = (s, i) => { const o = {}; String(s).toLowerCase().trim().split(/\s+/).filter(Boolean).forEach(w => { const m = /^([a-z]{1,6})(\d{1,3})$/.exec(w); if (!m) throw new Error(`Server ${i}: write a short name and a number, for example owl7.`); o[m[1]] = (o[m[1]] || 0) + +m[2]; }); if (Object.keys(o).length > 5) throw new Error('At most 5 songs on one server, please.'); return o; };
      let S = [p.a, p.b, p.c].map((s, i) => read(s, i + 1)); const all = {}; S.forEach(o => Object.entries(o).forEach(([a, v]) => { all[a] = (all[a] || 0) + v; }));
      const sort = o => Object.entries(o).sort((x, y) => y[1] - x[1] || (x[0] < y[0] ? -1 : 1)); if (!sort(all).length) throw new Error('Give at least one song.');
      const truth = sort(all)[0][0], fr = [], sent = [null, null, null], sum = {};
      const push = (say, calc, o = {}) => fr.push({ p, S: S.map(sort), sent: sent.slice(), sum: sort(sum), truth, got: '', miss: 0, say, calc, ...o });
      push('Each server has counted the listens that came to it.', `${Object.keys(all).length} songs on 3 servers`);
      if (p.m === 'home') { const H = [{}, {}, {}]; Object.keys(all).sort().forEach((a, i) => { H[i % 3][a] = all[a]; }); S = H; push('Now every listen goes to the home of its song. All counts of one song are in one place.', `${truth}: ${all[truth]} in one place`); }
      S.forEach((o, i) => { sent[i] = sort(o).slice(0, p.k); sent[i].forEach(([a, v]) => { sum[a] = (sum[a] || 0) + v; }); push(`Server ${i + 1} sends ${sent[i].length ? sent[i].map(x => x.join(' ')).join(' and ') : 'nothing'}.${sort(o).length > p.k ? ' The rest stays at home.' : ''}`, `received: ${sent[i].map(x => x.join(' ')).join(', ')}`); });
      const got = sort(sum)[0][0], miss = S.filter((o, i) => o[truth] && !sent[i].some(x => x[0] === truth)).length;
      push(`We add up what came and announce ${got} with ${sort(sum)[0][1]}.`, `winner: ${got}`, { got });
      push(got === truth ? `With all counts the winner is ${truth} with ${all[truth]}. The announcement was right.` : `With all counts the winner is ${truth} with ${all[truth]}. It did not make it into the best ${p.k} on enough servers.`, `truth: ${truth} ${all[truth]} ${got === truth ? '✓' : '✗'}`, { got, miss, fin: true });
      return fr;
    },
    paint(z, f) {
      f.S.forEach((o, i) => {
        const x = 12 + i * 216; FDZ.node(z, x, 12, 204, 170, `Server ${i + 1}`, '', { col: f.sent[i] ? 'green' : 'accent', on: !!f.sent[i] && !f.sent[i + 1] && !f.got });
        o.forEach(([a, v], j) => { const s = f.sent[i] && f.sent[i].some(q => q[0] === a); cell(z, x + 10, 38 + j * 28, 184, 24, `${a}  ${v}`, a === f.truth && f.fin ? 'purple' : s ? 'green' : f.sent[i] ? '' : 'accent', { s: 12.5, on: s }); });
      });
      t(z, 'joined list', 12, 204, { s: 13, b: true });
      f.sum.slice(0, 5).forEach(([a, v], i) => cell(z, 12 + i * 129, 218, 122, 38, `${i + 1}. ${a}  ${v}`, i === 0 && f.got ? (f.got === f.truth ? 'green' : 'red') : 'accent', { s: 13, on: i === 0 && !!f.got }));
      if (f.fin) cell(z, 12, 284, 636, 44, f.got === f.truth ? `true winner: ${f.truth}, and we said so` : `true winner: ${f.truth}, but we said ${f.got}`, f.got === f.truth ? 'green' : 'red', { s: 14.5, on: true });
    }
  });

  CW.trace('sdi3squeeze', {
    title: 'Many numbers become few, and something disappears',
    sub: 'Old measurements are kept in a coarser form. Type the measurements, choose how many become one, and choose what is written down. Then answer the question of the engineer.',
    ask: 'Last Tuesday the service was terrible for five seconds. Can we still see it?',
    rule: 'KEEP WHAT CAN BE ADDED: COUNT, SUM, SMALLEST, LARGEST',
    take: f => { const l = last(f), m = Math.max(...l.V); return l.p.k === 'avg' ? `The highest value was ${m}, and the largest number that is left says ${Math.max(...l.out.map(o => o.avg))}. The bad moment was averaged away.` : l.p.k === 'max' ? `The bad moment is still there as ${m}. But nobody can calculate the average any more.` : `With count, sum and largest, both questions have an answer: the average is ${SDZ.r(l.V.reduce((a, b) => a + b, 0) / l.V.length)} and the worst was ${m}.`; },
    W: 660, H: 340,
    params: [{ k: 'v', label: 'Measurements in ms', type: 'text', v: '20 22 21 20 24 900 23 21 20 22 25 21' }, { k: 'g', label: 'How many become one', type: 'select', num: true, v: 3, opts: [[2, '2'], [3, '3'], [4, '4'], [6, '6']] }, { k: 'k', label: 'We write down', type: 'select', v: 'avg', opts: [['avg', 'The average'], ['max', 'The largest'], ['all', 'Count, sum and largest']] }],
    tips: [{ t: 'Only the average is kept.', set: { v: '20 22 21 20 24 900 23 21 20 22 25 21', g: 6, k: 'avg' }, play: true }, { t: 'Only the largest is kept.', set: { v: '20 22 21 20 24 900 23 21 20 22 25 21', g: 6, k: 'max' }, play: true }, { t: 'Three numbers that can be added.', set: { v: '20 22 21 20 24 900 23 21 20 22 25 21', g: 6, k: 'all' }, play: true }],
    frames(p) {
      const V = String(p.v).trim().split(/[\s,]+/).map(Number); if (V.length < 2 || V.length > 18 || V.some(x => !(x >= 0 && x <= 5000))) throw new Error('Write 2 to 18 numbers from 0 to 5000 with spaces between them.');
      const out = [], fr = [], push = (say, calc) => fr.push({ p, V, out: out.slice(), say, calc });
      push(`${V.length} measurements, one for each second. This is the fine form, and we can keep it for some days only.`, `${V.length} numbers`);
      for (let i = 0; i < V.length; i += p.g) { const s = V.slice(i, i + p.g), sum = s.reduce((a, b) => a + b, 0), o = { i, n: s.length, sum: SDZ.r(sum), max: Math.max(...s), avg: SDZ.r(sum / s.length) }; out.push(o); push(p.k === 'avg' ? `Seconds ${i + 1} to ${i + s.length} become their average, ${o.avg}.` : p.k === 'max' ? `Of seconds ${i + 1} to ${i + s.length} we keep the largest, ${o.max}.` : `Seconds ${i + 1} to ${i + s.length} become count ${o.n}, sum ${o.sum} and largest ${o.max}.`, p.k === 'avg' ? `(${s.join(' + ')}) ÷ ${s.length} = ${o.avg}` : p.k === 'max' ? `largest = ${o.max}` : `${o.n}, ${o.sum}, ${o.max}`); }
      push('After a week the fine numbers are thrown away. Only the lower row is left.', `${V.length} numbers → ${out.length * (p.k === 'all' ? 3 : 1)}`);
      return fr;
    },
    paint(z, f) {
      const w = 620 / f.V.length, m = Math.max(...f.V, 1), gone = f.out.length * f.p.g >= f.V.length && f.say.startsWith('After');
      t(z, gone ? 'fine numbers, thrown away' : 'fine numbers', 20, 16, { s: 12.5, b: true, c: gone ? 'ink2' : 'ink' });
      f.V.forEach((v, i) => { const h = Math.max(3, v / m * 110), c = gone ? 'ink2' : v === m && m > 100 ? 'red' : 'accent'; MLZ.rr(z.g, 22 + i * w, 146 - h, w - 5, h, 3, { fill: FDZ.tint(z, c, gone ? 0.08 : 0.6), stroke: gone ? z.col.line : FDZ.col(z, c), w: 1 }); t(z, v, 22 + i * w + (w - 5) / 2, 160, { a: 'center', s: 11, w: w - 4, c: gone ? 'ink2' : 'ink' }); });
      t(z, 'what we keep', 20, 194, { s: 12.5, b: true });
      f.out.forEach((o, k) => { const x = 22 + o.i * w, W = o.n * w - 5; cell(z, x, 208, W, 100, '', 'green', { on: k === f.out.length - 1 && !gone }); (f.p.k === 'avg' ? [['average', o.avg]] : f.p.k === 'max' ? [['largest', o.max]] : [['count', o.n], ['sum', o.sum], ['largest', o.max]]).forEach(([a, v], j, A) => { const y = A.length === 1 ? 258 : 228 + j * 30; t(z, W > 96 ? `${a} ${v}` : v, x + W / 2, y, { a: 'center', s: A.length === 1 ? 15 : 13, b: true, w: W - 8 }); }); });
    }
  });
})();

/* ================================================================ 8.11 distributed key value store */
(() => {
  const { t, cell, pl, last, n, grow } = SDI3, COL = ['accent', 'orange', 'green', 'purple'], shade = (z, m) => FDZ.tint(z, COL[m % 4], m > 3 ? 0.38 : 0.85);
  const rnd = seed => { let x = seed >>> 0; return () => { x = (Math.imul(x ^ x >>> 15, 0x2c1b3c6d) + 0x9e3779b9) >>> 0; let y = Math.imul(x ^ x >>> 12, 0x297a2d39); y ^= y >>> 15; return (y >>> 0) / 4294967296; }; };

  CW.trace('sdi3growkv', grow({
    title: 'The store grows box by box', sub: 'We begin with one machine that keeps a table in memory and add a box only when something hurts. At the end you may switch one box off.',
    ask: 'Which box is there for which pain?',
    take: f => last(f).off ? 'There is no box whose loss stops everybody. This is what was bought with all the trouble about versions.' : 'All storage machines are equal. The helpers below only bring copies together that have drifted apart.',
    nodes: { app: ['Programs', 'the shop, the login', 10, 130, 130], coord: ['Front machine', 'asks three, waits for two', 180, 130, 140], a: ['Machine A', 'pieces 0, 6, 12', 420, 8, 230], b: ['Machine B', 'pieces 1, 7, 13', 420, 88, 230], c: ['Machine C', 'pieces 2, 8, 14', 420, 168, 230], d: ['Machine D', 'keeps notes for others', 420, 248, 230], goss: ['Address book', 'who has which piece', 180, 20, 140], repair: ['Comparer', 'finds differences', 180, 246, 140] },
    stages: [
      [['app', 'a'], [['app', 'a']], 'One machine with a table in memory and a diary on its disk. For ten million small values this is a good store.', '1 machine: 10 GB, 100,000 requests/s'],
      [['b', 'c', 'coord'], [['app', 'coord'], ['coord', 'a'], ['coord', 'b'], ['coord', 'c']], 'The data no longer fits, and a dead disk would take everything along. Each key now lives on three machines, and a front machine finds them and waits for two answers.', 'N = 3, W = 2, R = 2', ['appa']],
      [['goss'], [['goss', 'coord']], 'With 60 machines somebody must know who has which piece. Every machine keeps the same address book and passes news on to the others.', '1,024 pieces, one small list'],
      [['d'], [['coord', 'd', '']], 'Two of the three homes are down, and writing would stop. The next healthy machine keeps the value together with a note for its real owner.', 'write now, deliver later'],
      [['repair'], [['repair', 'coord']], 'Notes get lost when a machine dies with them. A comparer looks through all pieces once a week and sends only what differs.', '39 numbers instead of 4,096 keys']],
    out: { a: ['Machine A is gone. Its keys have two more homes, so reading and writing go on. Notes for A pile up on the others.', '2 of 3 is enough'], coord: ['A front machine is gone. Any other machine can do this work, and the programs ask the next one.', 'every machine can be the front'], d: ['Machine D is gone together with its notes. The values are still on at least one other home, and the comparer will bring them to the rest.', 'this is why the comparer exists'], goss: ['No news is passed on. Everybody works with the last address book. Nothing breaks until a machine joins or leaves.', 'old book, still right'], repair: ['The comparer does not run. For days nobody notices. Then a machine that was away for a long time brings back what was deleted.', 'a slow danger'] }
  }));

  CW.trace('sdi3ring', {
    title: 'When one machine dies, who gets its work',
    sub: 'Every machine has one or more places on the ring and answers for the piece in front of each place. Choose how many machines there are, how many places each one has, and which one dies.',
    ask: 'Machine A dies. Do all the others work a little more, or does one work twice as much?',
    rule: 'MANY PLACES FOR EACH MACHINE, AND THE WORK OF A DEAD ONE IS SHARED',
    take: f => { const l = last(f), g = l.after.map((v, i) => v - l.share[i]).filter((v, i) => i !== l.p.d), m = Math.max(...g), k = g.filter(v => v > 0.0005).length; return `The work of ${'ABCDEFGH'[l.p.d]} went to ${pl(k, 'machine')}. The largest gift was ${(m * 100).toFixed(1)} percent of all keys, for a machine that is now at ${(Math.max(...l.after) * 100).toFixed(1)} percent at the most.`; },
    W: 660, H: 330,
    params: [{ k: 'n', label: 'Machines', min: 4, max: 8, v: 6 }, { k: 't', label: 'Places for each machine', type: 'select', num: true, v: 1, opts: [[1, '1'], [4, '4'], [16, '16'], [64, '64']] }, { k: 'd', label: 'Which one dies', type: 'select', num: true, v: 0, opts: [[0, 'A'], [1, 'B'], [2, 'C'], [3, 'D']] }],
    tips: [{ t: 'One place for each machine.', set: { n: 6, t: 1, d: 0 }, play: true }, { t: 'Sixteen places for each.', set: { n: 6, t: 16, d: 0 }, play: true }, { t: 'Eight machines with 64 places.', set: { n: 8, t: 64, d: 1 }, play: true }],
    frames(p) {
      const pts = []; for (let m = 0; m < p.n; m++) { const r = rnd(1158 + m * 7919); r(); r(); for (let i = 0; i < p.t; i++) pts.push([r(), m]); } pts.sort((a, b) => a[0] - b[0]);
      const part = L => { const s = Array(p.n).fill(0); L.forEach((q, i) => { s[q[1]] += i ? q[0] - L[i - 1][0] : q[0] + 1 - L[L.length - 1][0]; }); return s; };
      const share = part(pts), left = pts.filter(q => q[1] !== p.d), after = part(left), N = 'ABCDEFGH', pc = v => (v * 100).toFixed(1) + ' %', big = share.indexOf(Math.max(...share)), small = share.indexOf(Math.min(...share));
      return [
        { p, pts, share, after, st: 0, say: `${pl(p.n, 'machine')} with ${pl(p.t, 'place')} each. The colour of a piece shows who answers for it.`, calc: `${p.n} × ${p.t} = ${p.n * p.t} places` },
        { p, pts, share, after, st: 1, say: `The pieces are not equal, because the places come from a hash. ${N[big]} has ${pc(share[big])} of all keys and ${N[small]} has ${pc(share[small])}.`, calc: `fair would be ${pc(1 / p.n)}` },
        { p, pts: left, share, after, st: 2, say: `Machine ${N[p.d]} dies. Each of its pieces is taken by the next place on the ring.`, calc: `${pl(p.t, 'piece')} find${p.t === 1 ? 's' : ''} a new home` },
        { p, pts: left, share, after, st: 3, say: `The red end of each bar is new work. ${after.filter((v, i) => i !== p.d && v - share[i] > 0.0005).length === 1 ? 'A single neighbour carries everything.' : 'Several machines share it.'}`, calc: `most: ${pc(Math.max(...after))}` }];
    },
    paint(z, f) {
      const g = z.g, cx = 160, cy = 165, r = 116, A = v => v * Math.PI * 2 - Math.PI / 2;
      f.pts.forEach((q, i) => { const from = i ? f.pts[i - 1][0] : f.pts[f.pts.length - 1][0] - 1; g.beginPath(); g.arc(cx, cy, r, A(from), A(q[0])); g.strokeStyle = shade(z, q[1]); g.lineWidth = 34; g.stroke(); });
      if (f.p.t <= 4) f.pts.forEach(q => { const x = cx + Math.cos(A(q[0])) * (r + 29), y = cy + Math.sin(A(q[0])) * (r + 29); t(z, 'ABCDEFGH'[q[1]], x, y, { a: 'center', s: 13, b: true }); });
      t(z, 'the ring', cx, cy - 8, { a: 'center', s: 14, b: true }); t(z, pl(f.p.n * f.p.t, 'place'), cx, cy + 12, { a: 'center', s: 12, c: 'ink2' });
      const top = Math.max(0.3, ...f.after, ...f.share), h = 290 / f.p.n;
      t(z, f.st ? 'share of all keys' : 'machines', 330, 14, { s: 12, c: 'ink2' });
      for (let m = 0; m < f.p.n; m++) {
        const y = 28 + m * h, dead = f.st >= 2 && m === f.p.d, a = f.share[m], b = f.after[m], W = 250;
        t(z, 'ABCDEFGH'[m], 330, y + h / 2 - 3, { s: 14, b: true, c: dead ? 'red' : undefined });
        if (!f.st || dead) { if (dead) cell(z, 352, y, 74, h - 8, 'dead', 'red'); else MLZ.rr(g, 352, y, 74, h - 8, 6, { fill: shade(z, m) }); continue; }
        MLZ.rr(g, 352, y, Math.max(3, a / top * W), h - 8, 4, { fill: shade(z, m) });
        if (f.st === 3 && b - a > 0.0005) cell(z, 352 + a / top * W, y, Math.max(3, (b - a) / top * W), h - 8, '', 'red', { on: true });
        t(z, ((f.st === 3 ? b : a) * 100).toFixed(1) + ' %', 610, y + h / 2 - 3, { s: 12, b: f.st === 3 && b > a });
      }
    }
  });

  CW.trace('sdi3dynamo', {
    title: 'Break the store with your own commands',
    sub: 'The key lives on A, B and C. D and E stand next on the ring. Type commands with commas between them: put milk, get, down A, up A, deliver.',
    ask: 'Two homes were down when you wrote. They come back, and somebody reads. What do they read?',
    rule: 'WRITTEN SOMEWHERE SAFE IS NOT YET WRITTEN WHERE READERS LOOK',
    take: f => { const l = last(f); return `${pl(l.no, 'write')} refused, ${pl(l.old, 'old answer')} given, ${pl(l.D.reduce((s, x) => s + x.hint.length, 0), 'note')} still waiting for ${l.D.reduce((s, x) => s + x.hint.length, 0) === 1 ? 'its' : 'their'} owner.`; },
    W: 660, H: 340,
    params: [{ k: 'c', label: 'Commands', type: 'text', v: 'put tea, down A, down B, put milk, up A, up B, get' }, { k: 'w', label: 'W, answers needed to write', min: 1, max: 3, v: 2 }, { k: 'r', label: 'R, machines asked to read', min: 1, max: 3, v: 2 }, { k: 's', label: 'If a home is down', type: 'select', v: 'yes', opts: [['yes', 'The next machine keeps it'], ['no', 'Nobody replaces it']] }],
    tips: [{ t: 'Two homes are away while you write. Then they return.', set: { c: 'put tea, down A, down B, put milk, up A, up B, get', w: 2, r: 2, s: 'yes' }, play: true }, { t: 'The same, but the notes are delivered first.', set: { c: 'put tea, down A, down B, put milk, up A, up B, deliver, get', w: 2, r: 2, s: 'yes' }, play: true }, { t: 'Nobody replaces a home. The shop says no.', set: { c: 'put tea, down A, down B, put milk, up A, up B, get', w: 2, r: 2, s: 'no' }, play: true }, { t: 'One home down, one answer each. Fast and forgetful.', set: { c: 'put tea, down A, put milk, up A, get, get', w: 1, r: 1, s: 'no' }, play: true }],
    frames(p) {
      const Q = String(p.c).split(',').map(s => s.trim()).filter(Boolean), N = 'ABCDE';
      if (!Q.length) throw new Error('Write at least one command, for example put tea.');
      if (Q.length > 12) throw new Error('At most 12 commands, so that the picture stays readable.');
      const D = [0, 1, 2, 3, 4].map(() => ({ up: true, v: '', k: 0, hint: [] })), fr = []; let ver = 0, good = 0, no = 0, old = 0;
      const push = (i, say, calc, hot = [], ok) => { if (i >= 0) Q[i] = { s: Q[i].s || Q[i], ok }; fr.push({ p, i, Q: Q.map(q => q.s || q), R: Q.map(q => q.ok), D: D.map(d => ({ ...d, hint: d.hint.map(h => ({ ...h })) })), hot, no, old, say, calc }); };
      push(-1, 'Five machines are up and empty. A, B and C are the homes of our key.', `W = ${p.w}, R = ${p.r}`);
      Q.slice().forEach((q, i) => {
        const m = /^(put|down|up|get|deliver)\s*(\S*)$/i.exec(q); if (!m) throw new Error(`I do not know the command ${q}. Use put milk, get, down A, up A or deliver.`);
        const c = m[1].toLowerCase(), a = m[2];
        if (c === 'put') {
          if (!a || a.length > 9) throw new Error('Write put and one word of at most 9 letters.');
          ver++; const said = [], free = [3, 4].filter(j => D[j].up); let txt = [];
          [0, 1, 2].forEach(j => { if (D[j].up) { D[j].v = a; D[j].k = ver; said.push(j); } else if (p.s === 'yes' && free.length) { const h = free.shift(); D[h].hint.push({ to: j, v: a, k: ver }); said.push(h); txt.push(`${N[h]} keeps a note for ${N[j]}`); } });
          const ok = said.length >= p.w; if (ok) good = ver; else no++;
          push(i, `${said.length ? `${said.map(j => N[j]).join(', ')} said yes` : 'Nobody answered'}.${txt.length ? ' ' + txt.join(', and ') + '.' : ''} ${ok ? 'The write counts.' : `The write needs ${p.w} answers and is refused.${said.length ? ' The value stays where it arrived.' : ''}`}`, `${pl(said.length, 'answer')}, ${p.w} needed ${ok ? '✓' : '✗'}`, said, ok);
        } else if (c === 'get') {
          const who = (p.s === 'yes' ? [0, 1, 2, 3, 4] : [0, 1, 2]).filter(j => D[j].up).slice(0, p.r);
          if (who.length < p.r) { push(i, `Only ${pl(who.length, 'machine')} can answer, and we want ${p.r}. The reader gets an error.`, `${who.length} < ${p.r} ✗`, who, false); return; }
          let k = 0, v = 'nothing'; who.forEach(j => { if (D[j].k > k) { k = D[j].k; v = D[j].v; } D[j].hint.forEach(h => { if (h.k > k) { k = h.k; v = h.v; } }); });
          const bad = k < good; if (bad) old++;
          const fixed = who.filter(j => j < 3 && D[j].k < k); fixed.forEach(j => { D[j].k = k; D[j].v = v; });
          push(i, `${who.map(j => N[j]).join(' and ')} answer${who.length === 1 ? 's' : ''}, and the newest version is ${v}.${bad ? ' It is an old value. The newer one was accepted before and is on machines that were not asked.' : k > good ? ' It comes from a write that was refused.' : ''}${fixed.length ? ` ${fixed.map(j => N[j]).join(' and ')} had an older one and ${fixed.length === 1 ? 'is' : 'are'} corrected on the way.` : ''}`, bad ? `read: ${v}, old ✗` : `read: ${v} ✓`, who, !bad);
        } else if (c === 'deliver') {
          const out = []; D.forEach((d, j) => { if (!d.up) return; d.hint = d.hint.filter(h => { if (!D[h.to].up) return true; if (h.k > D[h.to].k) { D[h.to].k = h.k; D[h.to].v = h.v; } out.push([j, h.to]); return false; }); });
          push(i, out.length ? `${out.map(([j, h]) => `${N[j]} gives its note to ${N[h]}`).join(', ')}. The homes are complete again.` : 'There is no note that can be delivered now.', `${pl(out.length, 'note')} delivered`, out.map(o => o[1]), true);
        } else {
          const j = N.indexOf(a.toUpperCase()); if (!a || j < 0) throw new Error(`Write ${c} and one of the machines A, B, C, D, E.`);
          D[j].up = c === 'up';
          push(i, c === 'up' ? `Machine ${N[j]} is back. ${D[j].k ? `It still knows ${D[j].v} from its own disk` : 'Its disk is empty'}, and it does not know what it has missed.` : `Machine ${N[j]} does not answer any more.`, `${N[j]}: ${c}`, [j], true);
        }
      });
      return fr;
    },
    paint(z, f) {
      const k = Math.max(f.Q.length, 7), w = 640 / k;
      f.Q.forEach((q, i) => cell(z, 10 + i * w, 12, w - 5, 34, q, i > f.i ? '' : f.R[i] === false ? 'red' : 'green', { on: i === f.i, s: 12 }));
      t(z, 'homes of the key', 12, 74, { s: 12.5, b: true }); t(z, 'next on the ring', 402, 74, { s: 12.5, b: true });
      f.D.forEach((d, j) => {
        const x = 10 + j * 130, on = f.hot.includes(j);
        FDZ.node(z, x, 90, 120, 128, 'Machine ' + 'ABCDE'[j], '', { col: d.up ? (on ? 'accent' : 'green') : 'red', on });
        if (!d.up) t(z, 'down', x + 60, 128, { a: 'center', s: 12.5, b: true, c: 'red' });
        cell(z, x + 9, 146, 102, 32, d.k ? d.v : 'empty', d.k ? 'accent' : '', { s: 13 }); t(z, d.k ? 'version ' + d.k : '', x + 60, 200, { a: 'center', s: 11.5, c: 'ink2' });
        d.hint.slice(-3).forEach((h, i) => cell(z, x, 230 + i * 32, 120, 27, `for ${'ABC'[h.to]}: ${h.v}`, 'orange', { s: 11.5 }));
      });
      if (!f.D.some(d => d.hint.length)) t(z, 'notes for machines that are away appear here', 330, 262, { a: 'center', s: 12, c: 'ink2' });
    }
  });

  CW.trace('sdi3merkle', {
    title: 'Find the difference without sending everything',
    sub: 'Two machines hold the same million keys in 16 boxes and have calculated a tree of check numbers. Type the numbers of the boxes that differ, from 1 to 16.',
    ask: 'Sixteen boxes, and one of them is different. How many numbers must be compared?',
    rule: 'EQUAL AT THE TOP MEANS EQUAL BELOW',
    take: f => { const l = last(f), b = l.bad.length; return `${pl(l.cmp, 'number')} compared, and ${b ? `${pl(b, 'box', 'boxes')} sent, ${n(b * 62500)} of 1,000,000 keys` : 'nothing had to be sent'}.${b > 8 ? ' When nearly everything differs, the tree saves nothing.' : ''}`; },
    W: 660, H: 330,
    params: [{ k: 'q', label: 'Boxes that differ', type: 'text', v: '11' }],
    tips: [{ t: 'One box differs.', set: { q: '11' }, play: true }, { t: 'Nothing differs.', set: { q: '' }, play: true }, { t: 'Two boxes far apart.', set: { q: '3 14' }, play: true }, { t: 'Everything differs.', set: { q: '1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16' }, play: true }],
    frames(p) {
      const B = [...new Set(String(p.q).split(/[\s,]+/).filter(Boolean).map(Number))]; if (B.some(b => !(b >= 1 && b <= 16 && b % 1 === 0))) throw new Error('Write whole numbers from 1 to 16 with spaces between them.');
      const L = [B.map(b => b - 1)]; for (let i = 0; i < 4; i++) L.unshift([...new Set(L[0].map(b => b >> 1))]);
      const fr = [{ L, bad: B, seen: [], cmp: 0, say: 'Each machine has a check number for every box, one for every pair of boxes, and so on up to one number for everything.', calc: '16 + 8 + 4 + 2 + 1 = 31 numbers' }]; let look = [0], cmp = 0; const seen = [];
      for (let d = 0; d < 5 && look.length; d++) {
        cmp += look.length; seen.push(look); const x = look.filter(i => L[d].includes(i));
        fr.push({ L, bad: B, seen: seen.slice(), cmp, say: d === 0 ? (x.length ? 'The two numbers at the top are different, so somewhere below something is not equal.' : 'The two numbers at the top are equal. The whole million keys are the same, and we are done after one comparison.') : d < 4 ? `Level ${d + 1}. ${pl(look.length, 'number')} compared, ${x.length} different. Below an equal number nobody has to look.` : `The last level. ${pl(x.length, 'box differs', 'boxes differ')}, and only ${x.length === 1 ? 'its' : 'their'} keys are sent.`, calc: `${cmp} compared so far` });
        look = x.flatMap(i => [2 * i, 2 * i + 1]);
      }
      return fr;
    },
    paint(z, f) {
      const X = (d, i) => 14 + (i + 0.5) * 632 / (1 << d), Y = d => 26 + d * 56, state = (d, i) => !f.seen[d] || !f.seen[d].includes(i) ? 0 : f.L[d].includes(i) ? 2 : 1;
      for (let d = 1; d < 5; d++) for (let i = 0; i < 1 << d; i++) MLZ.D.line(z.g, X(d, i), Y(d), X(d - 1, i >> 1), Y(d - 1) + 26, state(d, i) ? z.col.ink2 : z.col.line, state(d, i) ? 1.8 : 1);
      for (let d = 0; d < 5; d++) for (let i = 0; i < 1 << d; i++) { const s = state(d, i), w = d === 4 ? 34 : d === 3 ? 58 : 84; cell(z, X(d, i) - w / 2, Y(d), w, 28, d === 4 ? i + 1 : s === 2 ? 'differs' : s === 1 ? 'equal' : '', s === 2 ? 'red' : s === 1 ? 'green' : '', { on: d === f.seen.length - 1 && s > 0 }); }
      t(z, 'box', 14, Y(4) + 44, { s: 12, c: 'ink2' }); t(z, `numbers compared: ${f.cmp}`, 330, 312, { a: 'center', s: 14.5, b: true });
      t(z, 'red differs, green is equal, white was never compared', 646, Y(4) + 44, { a: 'right', s: 12, c: 'ink2' });
    }
  });

  CW.trace('sdi3gossip', {
    title: 'News without a messenger',
    sub: 'Machine 1 learns something new, for example that a machine has joined. Each second every machine that knows it tells one other machine, chosen by chance. Some messages may get lost.',
    ask: 'Nobody sends the news to all. How long does it take until all know it?',
    rule: 'WHO KNOWS DOUBLES, UNTIL MOST PEOPLE KNOW IT ALREADY',
    take: f => { const l = last(f); return `${l.know.length === l.p.n ? `All ${l.p.n} machines knew it after ${l.r} seconds` : `After ${l.r} seconds ${l.know.length} of ${l.p.n} machines knew it`}, and no machine had to send more than one message in a second. ${l.p.x ? `${pl(l.lost, 'message')} got lost on the way.` : `${pl(l.waste, 'message')} told somebody what they knew already.`}`; },
    W: 660, H: 330,
    params: [{ k: 'n', label: 'Machines', type: 'select', num: true, v: 32, opts: [[8, '8'], [16, '16'], [32, '32'], [64, '64']] }, { k: 'x', label: 'Messages that get lost', type: 'select', num: true, v: 0, opts: [[0, 'none'], [25, '25 percent'], [50, '50 percent']] }, { k: 's', label: 'Another chance', min: 1, max: 20, v: 1 }],
    tips: [{ t: '32 machines.', set: { n: 32, x: 0, s: 1 }, play: true }, { t: 'Twice as many machines.', set: { n: 64, x: 0, s: 1 }, play: true }, { t: 'Half of all messages get lost.', set: { n: 32, x: 50, s: 1 }, play: true }],
    frames(p) {
      const r = rnd(p.s * 1301 + p.n), know = [0], fr = []; let lost = 0, waste = 0;
      fr.push({ p, r: 0, know: [0], fresh: [0], msg: [], lost, waste, say: 'One machine knows the news.', calc: `1 of ${p.n}` });
      for (let s = 1; s <= 30 && know.length < p.n; s++) {
        const msg = [], fresh = [];
        know.slice().forEach(a => { let b = Math.floor(r() * (p.n - 1)); if (b >= a) b++; const gone = r() * 100 < p.x; msg.push([a, b, gone]); if (gone) lost++; else if (know.includes(b) || fresh.includes(b)) waste++; else fresh.push(b); });
        const old = know.length; know.push(...fresh);
        fr.push({ p, r: s, know: know.slice(), fresh, msg, lost, waste, say: `Second ${s}. ${pl(old, 'machine tells', 'machines tell')} somebody, and ${pl(fresh.length, 'machine hears', 'machines hear')} it for the first time.${fresh.length < old / 2 && !p.x ? ' Most of those who are told know it already.' : ''}`, calc: `${know.length} of ${p.n}` });
      }
      return fr;
    },
    paint(z, f) {
      const N = f.p.n, cx = 330, cy = 156, E = a => [cx + Math.cos(a) * 304, cy + Math.sin(a) * 136], run = [0], w = N > 32 ? 24 : N > 16 ? 28 : 38, h = N > 32 ? 17 : 22;
      for (let k = 1; k <= 720; k++) { const A = E((k - 1) * Math.PI / 360 - Math.PI / 2), B = E(k * Math.PI / 360 - Math.PI / 2); run.push(run[k - 1] + Math.hypot(B[0] - A[0], (B[1] - A[1]) * 1.25)); }
      const at = [...Array(N).keys()].map(i => E(run.findIndex(v => v >= i / N * run[720]) * Math.PI / 360 - Math.PI / 2)), P = i => at[i];
      f.msg.forEach(([a, b, gone]) => { const A = P(a), B = P(b); z.g.save(); if (gone) z.g.setLineDash([4, 4]); MLZ.D.line(z.g, A[0], A[1], B[0], B[1], gone ? FDZ.col(z, 'red') : f.fresh.includes(b) ? FDZ.col(z, 'accent') : z.col.line, f.fresh.includes(b) && !gone ? 1.8 : 1); z.g.restore(); });
      for (let i = 0; i < N; i++) { const [x, y] = P(i), k = f.know.includes(i); cell(z, x - w / 2, y - h / 2, w, h, i + 1, f.fresh.includes(i) ? 'accent' : k ? 'green' : '', { on: f.fresh.includes(i), s: 10.5 }); }
      cell(z, 220, 132, 220, 50, `${f.know.length} of ${N} know it`, f.know.length === N ? 'green' : 'accent', { s: 15 });
      t(z, 'blue hears it now, green knew it already', 330, 316, { a: 'center', s: 12, c: 'ink2' });
    }
  });

  CW.trace('sdi3ghost', {
    title: 'The dead come back',
    sub: 'Three machines hold the word salt. On day 2 a customer deletes it, and a mark is written in its place. Machine B was away since day 1. Choose how long B is away, how long the marks are kept, and how often the copies are compared.',
    ask: 'B still has the salt, and the others have nothing. Who is right?',
    rule: 'KEEP THE MARK LONGER THAN ANYBODY CAN MISS IT',
    take: f => { const l = last(f); return l.v.every(x => x === 'salt') ? 'The salt is back on all machines, and no program contains a mistake. A missing value and a deleted value look the same as soon as the mark is gone.' : l.v.includes('salt') ? 'B still has the salt, and nobody has compared the copies yet. The danger is still there.' : 'The salt is gone for good, because the mark reached B before it was thrown away.'; },
    W: 660, H: 320,
    params: [{ k: 'b', label: 'B comes back on day', min: 3, max: 25, v: 15 }, { k: 'g', label: 'Marks are kept, days', min: 1, max: 20, v: 10 }, { k: 'c', label: 'Copies are compared every', type: 'select', num: true, v: 7, opts: [[3, '3 days'], [7, '7 days'], [14, '14 days']] }],
    tips: [{ t: 'B is away for longer than the marks are kept.', set: { b: 15, g: 10, c: 7 }, play: true }, { t: 'B is back early.', set: { b: 5, g: 10, c: 7 }, play: true }, { t: 'B is back in time, but nobody compares in time.', set: { b: 8, g: 10, c: 14 }, play: true }],
    frames(p) {
      const v = ['salt', 'salt', 'salt'], fr = []; let up = true, day = 0;
      const push = (say, calc, cmp) => fr.push({ p, day, v: v.slice(), up, cmp, say, calc });
      push('Day 0. All three machines hold the salt.', 'A, B, C: salt');
      for (day = 1; day <= 40; day++) {
        if (day === 1) { up = false; push('Day 1. Machine B goes away for repair. Its disk still holds the salt.', 'B: away'); }
        if (day === 2) { v[0] = v[2] = 'mark'; push('Day 2. The customer takes the salt out of the basket. A and C write a mark that says deleted. Two of three are enough.', 'A, C: mark'); }
        if (day === 2 + p.g && v.includes('mark')) { v.forEach((x, i) => { if (x === 'mark') v[i] = ''; }); push(`Day ${day}. The marks are ${pl(p.g, 'day')} old. The machines tidy up and throw them away, to get the room back.`, `2 + ${p.g} = ${day}`); }
        if (day === p.b) { up = true; push(`Day ${day}. Machine B is back, with the salt on its disk. The notes for it were kept for a few hours only.`, 'B: back'); }
        if (day % p.c === 0 && day > 2) {
          if (up) {
            const any = v.includes('mark') ? 'mark' : v.includes('salt') ? 'salt' : '', same = v.every(x => x === v[0]);
            if (!same) { v.fill(any); push(any === 'mark' ? `Day ${day}. The copies are compared. The mark is newer than the salt, so B deletes its salt.` : `Day ${day}. The copies are compared. B has a value, and A and C have nothing. So A and C take what they seem to have missed.`, any === 'mark' ? 'mark beats salt' : 'salt beats nothing', true); }
          } else if (day > 2) push(`Day ${day}. The copies are compared, but B is not there.`, 'A and C only', true);
          if (up && day >= 2 + p.g) break;
        }
      }
      return fr;
    },
    paint(z, f) {
      const T = 42, X = d => 20 + d * 620 / T;
      cell(z, X(2), 24, X(2 + f.p.g) - X(2), 26, 'marks are kept', 'purple'); cell(z, X(1), 56, X(f.p.b) - X(1), 26, 'B is away', 'orange');
      for (let d = 0; d <= T; d += 7) { MLZ.D.line(z.g, X(d), 90, X(d), 98, z.col.ink2, 1); t(z, 'day ' + d, X(d), 110, { a: d ? d === T ? 'right' : 'center' : 'left', s: 11, c: 'ink2' }); }
      MLZ.D.line(z.g, X(0), 90, X(T), 90, z.col.ink2, 1.4); MLZ.D.line(z.g, X(f.day), 14, X(f.day), 98, FDZ.col(z, 'red'), 2);
      f.v.forEach((v, i) => {
        const x = 20 + i * 210, off = i === 1 && !f.up; FDZ.node(z, x, 132, 200, 120, 'Machine ' + 'ABC'[i], '', { col: off ? 'orange' : f.cmp ? 'accent' : 'green', on: f.cmp && !off });
        if (off) t(z, 'away', x + 186, 150, { a: 'right', s: 12.5, b: true, c: 'orange' });
        cell(z, x + 20, 176, 160, 52, v === 'mark' ? 'mark: deleted' : v || 'nothing', v === 'salt' ? 'red' : v ? 'purple' : '', { s: 15, on: v === 'salt' && f.day > 2 });
      });
      t(z, f.cmp ? 'the copies are being compared' : '', 330, 284, { a: 'center', s: 13.5, b: true, c: 'accent' });
    }
  });
})();
