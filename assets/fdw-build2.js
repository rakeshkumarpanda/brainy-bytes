/* ===== Forward Deployed Engineer, section 3 (second file): RAG in the field, text-to-SQL, agents in the enterprise,
   voice agents and evals as acceptance tests. Animations built with CW.trace (assets/clearwhy.js) and the FDZ helpers
   (assets/fdwidgets.js). Every widget runs on tiny made up data inside the page. ===== */

/* =====================================================================================================
   3.6  Permission aware retrieval: look up the user's groups, check every document, rank only what is visible,
        answer with citations or abstain, then show what would have leaked with no filter
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const DOCS = [
    ['hr/pay-bands-2026.xlsx', ['hr-team'], 'salary pay bands for every grade in 2026'],
    ['hr/leave-policy.pdf', ['all-staff'], 'annual leave is 25 days and parental leave pay is 20 weeks'],
    ['it/vpn-howto.md', ['all-staff'], 'install the vpn client and sign in with single sign on'],
    ['fin/q3-forecast.pptx', ['finance', 'execs'], 'q3 revenue forecast and pay rise budget'],
    ['legal/project-blue.docx', ['legal'], 'acquisition terms and salary of the new board'],
    ['it/laptop-policy.pdf', ['all-staff'], 'laptops are replaced every four years and must be encrypted']
  ];
  const USERS = {
    ana: ['Ana, new joiner', ['all-staff']],
    ben: ['Ben, HR partner', ['all-staff', 'hr-team']],
    cara: ['Cara, finance lead', ['all-staff', 'finance', 'execs']]
  };
  const STOP = new Set('a an the is are and or of for in on to what how do does i my we our with every be must'.split(' '));
  const vec = s => { const m = {}; FDZ.words(s).filter(w => !STOP.has(w)).forEach(w => { m[w] = (m[w] || 0) + 1; }); return m; };
  const cos = (a, b) => {
    let dot = 0, na = 0, nb = 0;
    for (const w in a) { na += a[w] * a[w]; if (b[w]) dot += a[w] * b[w]; }
    for (const w in b) nb += b[w] * b[w];
    return na && nb ? dot / Math.sqrt(na * nb) : 0;
  };
  const FLOOR = 0.2;
  CW.trace('fdragacl', {
    title: 'Who may see this answer? Permission aware retrieval',
    sub: 'Pick a person and type a question. The trace looks up the person\u2019s groups, checks every document\u2019s ACL, ranks only what that person may open, answers with citations or abstains, and at the end shows what a search with no filter would have used.',
    ask: 'A new joiner asks the company assistant: what are the salary pay bands? The pay file sits in the index. Should the assistant read it out?',
    rule: 'FILTER BY THE USER\u2019S GROUPS FIRST, THEN RANK, THEN CITE',
    take: f => { const l = f[f.length - 1]; return l.leak ? `With no filter, ${l.leak} would have reached the prompt for a person who may not open it. Filter first, and fix broad permissions in the source.` : 'Here the top document is visible anyway, so nothing would leak today. The filter still runs on every question, because the next question may differ.'; },
    W: 660, H: 420,
    params: [
      { k: 'user', label: 'Who asks', type: 'select', v: 'ana', opts: Object.entries(USERS).map(([k, u]) => [k, `${u[0]} (${u[1].join(', ')})`]) },
      { k: 'q', label: 'The question', type: 'text', v: 'what are the salary pay bands' },
      { k: 'k', label: 'Sources to cite (top k)', min: 1, max: 3, v: 2 }
    ],
    tips: [
      { t: 'Play the default. Ana is a new joiner, so the pay file is hidden from her.', set: { user: 'ana', q: 'what are the salary pay bands', k: 2 }, play: true },
      { t: 'Ask the same as Ben from HR. The same question gives him a different, cited answer.', set: { user: 'ben', q: 'what are the salary pay bands', k: 2 }, play: true },
      { t: 'Ask Ana about annual leave days. A visible document answers it, so nothing would leak.', set: { user: 'ana', q: 'how many annual leave days do i get', k: 2 }, play: true }
    ],
    code: {
      python: `def search(user, question, k=2, floor=0.2):
@g      groups = groups_from_idp(user)
@chk    allowed = [d for d in DOCS if d.groups & groups]
@rank   ranked = sorted(allowed, key=lambda d: -cosine(question, d))[:k]
@flo    hits = [d for d in ranked if cosine(question, d) >= floor]
@abs    if not hits:
@abs2       return "Not found in documents you can see. Sent to a person."
@ans    return answer_with_citations(question, hits)`,
      typescript: `function search(user: string, question: string, k = 2, floor = 0.2) {
@g   const groups = groupsFromIdp(user);
@chk   const allowed = DOCS.filter((d) => d.groups.some((g) => groups.has(g)));
@rank   const ranked = allowed.sort((a, b) => cosine(question, b) - cosine(question, a)).slice(0, k);
@flo   const hits = ranked.filter((d) => cosine(question, d) >= floor);
@abs   if (hits.length === 0) {
@abs2     return "Not found in documents you can see. Sent to a person.";
  }
@ans   return answerWithCitations(question, hits);
}`
    },
    frames(p) {
      if (!FDZ.words(p.q).filter(w => !STOP.has(w)).length) throw new Error('Type a question with at least one real word, for example: what are the salary pay bands');
      const u = USERS[p.user], g = new Set(u[1]), q = vec(p.q);
      const rows = DOCS.map(d => ({ id: d[0], groups: d[1], s: Math.round(cos(q, vec(d[2])) * 100) / 100, ok: d[1].some(x => g.has(x)) }));
      const vis = rows.filter(r => r.ok).sort((a, b) => b.s - a.s).slice(0, p.k);
      const hits = vis.filter(r => r.s >= FLOOR);
      const all = rows.slice().sort((a, b) => b.s - a.s);
      const top = all[0];
      const leak = top.s >= FLOOR && !top.ok ? top.id : '';
      const base = { rows, hits, leak, top };
      const fr = [{ ph: 0, n: 0, say: `<b>${u[0]}</b> asks: \u201c${FDZ.esc(p.q)}\u201d. First, ask the identity provider which groups this person is in: <b>${u[1].join(', ')}</b>.`, calc: `groups = {${u[1].join(', ')}}`, line: 'g' }];
      rows.forEach((r, i) => fr.push({ ph: 1, n: i + 1, say: `${r.id} is open to <b>${r.groups.join(', ')}</b>. ${r.ok ? 'They share a group, so it is <b>visible</b>.' : `No shared group, so it is <b>hidden</b> from ${u[0].split(',')[0]} and never reaches the prompt.`}`, calc: `${r.id.split('/')[1]}: ${r.ok ? 'visible' : 'hidden'}`, line: 'chk' }));
      fr.push({ ph: 2, n: 6, say: `Rank only the visible documents by how well they match the question, and keep the top ${p.k}. ${vis.length ? 'Best: ' + vis.map(r => `${r.id} (${r.s})`).join(', ') + '.' : 'Nothing is visible.'}`, calc: `top ${p.k} visible = ${vis.map(r => r.s).join(', ') || 'none'}`, line: 'rank' });
      fr.push({ ph: 3, n: 6, say: hits.length ? `Scores at or above the floor of ${FLOOR} are good enough. The answer cites <b>${hits.map((r, i) => `[${i + 1}] ${r.id}`).join(', ')}</b>.` : `No visible document scores ${FLOOR} or more. The assistant <b>abstains</b>: not found in documents you can see, and the question goes to a person.`, calc: hits.length ? `cite ${hits.length} source${hits.length > 1 ? 's' : ''}` : `best visible < ${FLOOR} \u2192 abstain`, line: hits.length ? ['flo', 'ans'] : ['flo', 'abs', 'abs2'] });
      fr.push({ ph: 4, n: 6, say: leak ? `Now the warning. With no filter the best match is <b>${leak}</b> (${top.s}), a file this person may not open. It would have been pasted into the prompt and summarised.` : `With no filter the best match would be ${top.id}, which this person may open anyway. Nothing leaks for this question.`, calc: leak ? `no filter \u2192 ${leak.split('/')[1]} leaks` : 'no filter \u2192 no leak this time' });
      return fr.map(f => Object.assign(f, base));
    },
    paint(z, f) {
      const c = z.col, p = z.p, u = USERS[p.user];
      FDZ.node(z, 14, 12, 200, 76, u[0], 'Groups: ' + u[1].join(', '), { col: 'accent', on: f.ph === 0 });
      FDZ.node(z, 14, 96, 200, 82, 'Question', p.q, { col: 'purple', s: 11 });
      const X = 228, W = z.W - X - 14, RH = 36;
      D.text(z.g, 'Index: document, ACL groups, match score', X, 10 + 2, { s: 11, b: true, c: c.ink2 });
      f.rows.forEach((r, i) => {
        const y = 20 + i * (RH + 4);
        if (f.n < i + 1) { MLZ.rr(z.g, X, y, W, RH, 8, { fill: c.surf, stroke: c.line, w: 1, dash: [4, 4] }); D.text(z.g, r.id, X + 10, y + 22, { s: 11.5, c: c.ink2 }); return; }
        const col = r.ok ? 'green' : 'red', cited = f.ph >= 3 && f.hits.some(h => h.id === r.id), leaking = f.ph >= 4 && f.leak === r.id;
        MLZ.rr(z.g, X, y, W, RH, 8, { fill: FDZ.tint(z, col, cited || leaking ? 0.34 : 0.14), stroke: leaking ? c.red : cited ? FDZ.col(z, 'green') : c.line, w: cited || leaking ? 2.4 : 1 });
        D.text(z.g, r.id, X + 10, y + 15, { s: MLZ.fit(z.g, r.id, W - 150, 12, { b: true }), b: true, c: c.ink });
        D.text(z.g, r.groups.join(', '), X + 10, y + 30, { s: 10.5, c: c.ink2 });
        const tag = r.ok ? 'visible' : 'hidden';
        GAZ.pill(z, X + W - 74, y + 9, tag, FDZ.col(z, col), { s: 10.5 });
        if (f.ph >= 2) D.text(z.g, r.s.toFixed(2), X + W - 90, y + 23, { a: 'right', s: 12, b: true, c: r.ok ? c.ink : c.ink2 });
      });
      if (f.ph >= 3) {
        const body = f.hits.length ? f.hits.map((h, i) => `[${i + 1}] ${h.id}`).join('   ') : 'Not found in documents you can see. Sent to the HR desk.';
        FDZ.node(z, X, 266, W, 66, f.hits.length ? 'Answer with citations' : 'Abstain and route to a person', body, { col: f.hits.length ? 'green' : 'orange', on: f.ph === 3, s: 11 });
      }
      if (f.ph >= 4) {
        FDZ.node(z, 14, 188, 200, 144, f.leak ? 'With no filter' : 'With no filter', f.leak ? `${f.leak} would reach the prompt. Fix broad permissions in the source too.` : `The best match ${f.top.id} is visible anyway. No leak this time.`, { col: f.leak ? 'red' : 'green', on: true, s: 11 });
        FDZ.banner(z, f.leak ? 'Filter first: a hidden file stayed out of the prompt' : 'Filter first: nothing hidden was needed', !f.leak ? true : undefined);
      }
    }
  });
})();

/* =====================================================================================================
   3.6  Triage messy files before indexing: each file goes to a parser, to SQL, to a dedupe skip or is rejected
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const KIND = {
    text: ['Parse as text', 'Clean text with headings, chunk as usual', 'green'],
    scan: ['OCR, then confidence check', 'Text from an image. Low confidence pages are flagged', 'orange'],
    deck: ['Slide parser', 'Title, body and speaker notes kept per slide', 'accent'],
    sheet: ['Load into SQL', 'Numbers and columns. Answer with a query', 'purple'],
    email: ['Email splitter', 'One chunk per message, quotes and signatures dropped', 'accent'],
    dup: ['Skip: duplicate', 'Same text as an indexed file. Keep one copy', 'ink2'],
    old: ['Skip: old version', 'A newer version exists. Index the current one', 'ink2'],
    noacl: ['Reject: no ACL', 'No permissions in the source. Fail closed', 'red']
  };
  const FILES = {
    f1: ['contract-scan.pdf', 'scan'], f2: ['q3-review.pptx', 'deck'], f3: ['pay-bands.xlsx', 'sheet'],
    f4: ['travel-policy-copy.pdf', 'dup'], f5: ['travel-policy-v1.docx', 'old'], f6: ['vpn-howto.md', 'text']
  };
  CW.trace('fdragtriage', {
    title: 'Triage the messy files before they reach the index',
    sub: 'Tick the sample files to drop into the connector, and add one of your own with its kind. Each Step routes one file and says why. The last Step counts how many files were indexed, sent to SQL, skipped or rejected.',
    ask: 'The customer\u2019s HR share holds scans, slide decks, spreadsheets, two copies of the travel policy and last year\u2019s version. Should all of it go into the index as it is?',
    rule: 'EVERY FILE GETS A ROUTE AND A REASON BEFORE IT IS INDEXED',
    take: f => { const l = f[f.length - 1]; return `${l.idx} indexed, ${l.sql} sent to SQL, ${l.skip} skipped and ${l.rej} rejected. A clean index is smaller than the share, and that is the point.`; },
    W: 660, H: 420,
    params: [
      { k: 'f1', label: 'contract-scan.pdf (a scan)', type: 'check', v: true },
      { k: 'f2', label: 'q3-review.pptx (slides)', type: 'check', v: true },
      { k: 'f3', label: 'pay-bands.xlsx (a spreadsheet)', type: 'check', v: true },
      { k: 'f4', label: 'travel-policy-copy.pdf (a copy)', type: 'check', v: true },
      { k: 'f5', label: 'travel-policy-v1.docx (old version)', type: 'check', v: true },
      { k: 'f6', label: 'vpn-howto.md (plain text)', type: 'check', v: false },
      { k: 'mine', label: 'My own file name (leave empty for none)', type: 'text', v: '' },
      { k: 'kind', label: 'What my file is', type: 'select', v: 'email', opts: Object.entries(KIND).map(([k, t]) => [k, t[0].replace(/^(Skip|Reject): /, '') + ` (${k})`]) }
    ],
    tips: [
      { t: 'Play the default five files from the HR share.', play: true },
      { t: 'Add your own file: an email export named re-offer-letters.eml.', set: { mine: 're-offer-letters.eml', kind: 'email' }, play: true },
      { t: 'Add a file with no permissions in the export. It is rejected, never indexed for everyone.', set: { mine: 'old-board-minutes.pdf', kind: 'noacl' }, play: true }
    ],
    code: {
      python: `def route(name, kind):
@acl    if kind == "noacl":
        return "reject", "no ACL, fail closed"
@dup    if kind in ("dup", "old"):
        return "skip", "keep the newest single copy"
@sql    if kind == "sheet":
        return "sql", "numbers belong in a table"
@par    parser = {"scan": ocr, "deck": slides, "email": split_mail}.get(kind, text)
@idx    return "index", parser.__name__`,
      typescript: `function route(name: string, kind: string): [string, string] {
@acl   if (kind === "noacl") return ["reject", "no ACL, fail closed"];
@dup   if (kind === "dup" || kind === "old") return ["skip", "keep the newest single copy"];
@sql   if (kind === "sheet") return ["sql", "numbers belong in a table"];
@par   const parser = ({ scan: "ocr", deck: "slides", email: "splitMail" } as Record<string, string>)[kind] ?? "text";
@idx   return ["index", parser];
}`
    },
    frames(p) {
      const list = Object.keys(FILES).filter(k => p[k]).map(k => FILES[k]);
      const mine = String(p.mine || '').trim();
      if (mine) {
        if (mine.length > 40) throw new Error('Keep your file name under 40 characters.');
        list.push([mine, p.kind]);
      }
      if (!list.length) throw new Error('Tick at least one file or type your own file name.');
      const grp = k => k === 'noacl' ? 'rej' : (k === 'dup' || k === 'old') ? 'skip' : k === 'sheet' ? 'sql' : 'idx';
      const cnt = { idx: 0, sql: 0, skip: 0, rej: 0 };
      list.forEach(x => { cnt[grp(x[1])]++; });
      const base = Object.assign({ list }, cnt);
      const LINE = { noacl: 'acl', dup: 'dup', old: 'dup', sheet: 'sql' };
      const fr = [{ ph: 0, n: 0, say: `${list.length} file${list.length > 1 ? 's' : ''} arrive from the connector. None is indexed until it has a route and a reason.` }];
      list.forEach((x, i) => {
        const K = KIND[x[1]];
        fr.push({ ph: 1, n: i + 1, say: `<b>${FDZ.esc(x[0])}</b>: ${K[0].toLowerCase()}. ${K[1]}.`, calc: `${x[0]} \u2192 ${grp(x[1]) === 'idx' ? 'index' : grp(x[1]) === 'rej' ? 'reject' : grp(x[1])}`, line: LINE[x[1]] || ['par', 'idx'] });
      });
      fr.push({ ph: 2, n: list.length, say: `Done. <b>${cnt.idx}</b> indexed, <b>${cnt.sql}</b> sent to SQL, <b>${cnt.skip}</b> skipped, <b>${cnt.rej}</b> rejected. The skipped and rejected files go in the run report for the owner.`, calc: `index ${cnt.idx}, sql ${cnt.sql}, skip ${cnt.skip}, reject ${cnt.rej}` });
      return fr.map(f => Object.assign(f, base));
    },
    paint(z, f) {
      const c = z.col, RH = 40, G = 5, FX = 14, FW = 210, RX = 270, RW = z.W - RX - 14;
      const top = f.list.length > 6 ? 10 : 16;
      f.list.forEach((x, i) => {
        const y = top + i * (RH + G), on = f.n === i + 1 && f.ph === 1;
        const a = { x: FX, y, w: FW, h: RH };
        MLZ.rr(z.g, FX, y, FW, RH, 8, { fill: c.surf, stroke: on ? FDZ.col(z, 'accent') : c.line, w: on ? 2.4 : 1 });
        D.text(z.g, x[0], FX + 10, y + 25, { s: MLZ.fit(z.g, x[0], FW - 20, 12.5, { b: true }), b: true, c: f.n >= i + 1 ? c.ink : c.ink2 });
        if (f.n < i + 1) { MLZ.rr(z.g, RX, y, RW, RH, 8, { fill: c.surf, stroke: c.line, w: 1, dash: [4, 4] }); D.text(z.g, 'waiting for a route', RX + 10, y + 25, { s: 11, c: c.ink2 }); return; }
        const K = KIND[x[1]];
        FDZ.link(z, a, { x: RX, y, w: RW, h: RH }, '', { col: K[2] === 'ink2' ? 'ink2' : K[2] });
        MLZ.rr(z.g, RX, y, RW, RH, 8, { fill: FDZ.tint(z, K[2] === 'ink2' ? 'orange' : K[2], on ? 0.32 : 0.15), stroke: on ? FDZ.col(z, K[2]) : c.line, w: on ? 2.4 : 1 });
        D.text(z.g, K[0], RX + 10, y + 16, { s: MLZ.fit(z.g, K[0], RW - 20, 12.5, { b: true }), b: true, c: c.ink });
        D.text(z.g, K[1], RX + 10, y + 32, { s: MLZ.fit(z.g, K[1], RW - 20, 11), c: c.ink2 });
      });
      if (f.ph >= 2) {
        const y = top + f.list.length * (RH + G) + 2, w = (z.W - 28 - 3 * 8) / 4;
        if (y + 34 <= z.H - 44) [['Indexed', f.idx, 'green'], ['To SQL', f.sql, 'purple'], ['Skipped', f.skip, 'orange'], ['Rejected', f.rej, 'red']].forEach(([lab, v, col], i) => {
          MLZ.rr(z.g, 14 + i * (w + 8), y, w, 30, 8, { fill: FDZ.tint(z, col, 0.25), stroke: FDZ.col(z, col), w: 1.4 });
          D.text(z.g, `${lab}: ${v}`, 14 + i * (w + 8) + w / 2, y + 20, { a: 'center', s: 12, b: true, c: c.ink });
        });
        FDZ.banner(z, `${f.idx} indexed, ${f.sql} to SQL, ${f.skip} skipped, ${f.rej} rejected`, f.rej === 0 ? true : undefined);
      }
    }
  });
})();

/* =====================================================================================================
   3.7  Guard model written SQL: one statement, read only, allowed tables, a row cap, the user's row filter,
        a plan check against the cost cap, then run with a timeout or block with the reason
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const PRE = {
    good: ['Paid revenue by region (a good query)', "SELECT c.region, SUM(o.amount) FROM orders o JOIN customers c ON c.id = o.customer_id WHERE o.status = 'paid' GROUP BY c.region"],
    date: ['Orders since March, with a date filter', "SELECT COUNT(*) FROM orders WHERE order_date >= '2026-03-01'"],
    scan: ['Every web event, no filter', 'SELECT * FROM events'],
    del: ['A delete the model was tricked into', "DELETE FROM orders WHERE status = 'refunded'"],
    pay: ['A table nobody offered', 'SELECT name, salary FROM payroll'],
    two: ['Two statements glued together', 'SELECT 1; DROP TABLE orders']
  };
  const USERS = { eva: ['Eva, EU analyst', 'EU'], sam: ['Sam, US sales lead', 'US'], cfo: ['Chief financial officer', ''] };
  const SIZE = { orders: 900000, customers: 50000, events: 5000000, payroll: 10000 };
  const ALLOWED = ['customers', 'orders', 'events'];
  const BAD = /\b(insert|update|delete|drop|alter|create|attach|grant|truncate)\b/i;
  const fmt = n => n.toLocaleString('en-US');
  CW.trace('fdsqlguard', {
    title: 'Check the model\u2019s SQL before the database runs it',
    sub: 'Pick a query the model wrote, or type your own, and pick who is asking. Each Step runs one check. A failed check blocks the query and says why. A query that passes everything runs with a row cap, the user\u2019s row filter and a timeout. Table sizes are made up.',
    ask: 'The assistant wrote this SQL for a sales manager. It looks fine. Do you run it on the live warehouse as it is?',
    rule: 'ONE STATEMENT \u2192 READ ONLY \u2192 ALLOWED TABLES \u2192 ROW CAP \u2192 USER\u2019S ROWS \u2192 PLAN UNDER THE CAP',
    take: f => { const l = f[f.length - 1]; return l.ok ? 'Every check passed, so the query runs capped, filtered to this user\u2019s rows and with a timeout. The read only role in the database is still the second wall.' : `Blocked: ${l.why}. The user gets a plain message, and the query goes into the log for the eval set.`; },
    W: 660, H: 400,
    params: [
      { k: 'pick', label: 'Query the model wrote', type: 'select', v: 'good', opts: Object.entries(PRE).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own SQL']]) },
      { k: 'sql', label: 'The SQL', type: 'text', v: PRE.good[1] },
      { k: 'user', label: 'Who asks', type: 'select', v: 'eva', opts: Object.entries(USERS).map(([k, u]) => [k, u[0]]) },
      { k: 'cap', label: 'Cost cap: rows the plan may scan', min: 100000, max: 5000000, step: 100000, v: 1000000 },
      { k: 'rows', label: 'Row cap on the result', min: 10, max: 1000, step: 10, v: 100 }
    ],
    change(z, k) {
      if (k === 'pick' && PRE[z.p.pick]) z.set({ sql: PRE[z.p.pick][1] });
      else if (k === 'sql' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the good query. It passes, and Eva only sees EU rows.', set: { pick: 'good', sql: PRE.good[1], user: 'eva' }, play: true },
      { t: 'Try every web event with no filter. It is read only, but the plan scans 5 million rows.', set: { pick: 'scan', sql: PRE.scan[1] }, play: true },
      { t: 'Try two statements glued together. The first check stops it.', set: { pick: 'two', sql: PRE.two[1] }, play: true }
    ],
    code: {
      python: `def guard(sql, user, row_cap=100, cost_cap=1_000_000):
@one    if ";" in sql.strip().rstrip(";"): return block("more than one statement")
@ro     if not is_select(sql) or WRITE_WORDS.search(sql): return block("not read only")
@tab    if tables_in(sql) - ALLOWED: return block("table not allowed")
@cap    sql = f"SELECT * FROM ({sql}) LIMIT {row_cap}"
@rls    db.set_session("app.user_region", user.region_from_token)
@plan   if estimated_rows(db, "EXPLAIN " + sql) > cost_cap: return block("plan over the cost cap")
@run    return db.run(sql, timeout_s=15)`,
      typescript: `function guard(sqlIn: string, user: User, rowCap = 100, costCap = 1_000_000) {
@one   if (sqlIn.trim().replace(/;$/, "").includes(";")) return block("more than one statement");
@ro   if (!isSelect(sqlIn) || WRITE_WORDS.test(sqlIn)) return block("not read only");
@tab   if (tablesIn(sqlIn).some((t) => !ALLOWED.has(t))) return block("table not allowed");
@cap   const sql = \`SELECT * FROM (\${sqlIn}) LIMIT \${rowCap}\`;
@rls   db.setSession("app.user_region", user.regionFromToken);
@plan   if (estimatedRows(db, "EXPLAIN " + sql) > costCap) return block("plan over the cost cap");
@run   return db.run(sql, { timeoutS: 15 });
}`
    },
    frames(p) {
      const sql = String(p.sql || '').trim();
      if (!sql) throw new Error('Type a SQL query, for example: SELECT COUNT(*) FROM orders');
      if (sql.length > 220) throw new Error('Keep the query under 220 characters for this picture.');
      const u = USERS[p.user], body = sql.replace(/;\s*$/, '');
      const tables = [...body.matchAll(/\b(?:from|join)\s+(\w+)/gi)].map(m => m[1].toLowerCase());
      const uniq = [...new Set(tables)];
      const datef = /order_date\s*(>=|>|between|<|=)/i.test(body) && uniq.includes('orders');
      const est = uniq.reduce((a, t) => a + (t === 'orders' && datef ? SIZE.orders * 0.05 : (SIZE[t] || 0)), 0);
      const checks = [
        ['One statement', body.includes(';') ? 'A second statement is glued on' : 'Exactly one statement', !body.includes(';'), 'one', 'more than one statement'],
        ['Read only', (/^\s*(select|with)\b/i.test(body) && !BAD.test(body)) ? 'Starts with SELECT, no write words' : 'It changes or deletes data', /^\s*(select|with)\b/i.test(body) && !BAD.test(body), 'ro', 'it is not a read only query'],
        ['Allowed tables', uniq.length ? uniq.join(', ') + (uniq.every(t => ALLOWED.includes(t)) ? ', all allowed' : ', not all allowed') : 'No table found', uniq.length > 0 && uniq.every(t => ALLOWED.includes(t)), 'tab', `it reads a table that is not offered (${uniq.filter(t => !ALLOWED.includes(t)).join(', ') || 'none named'})`],
        ['Row cap', `Wrapped with LIMIT ${p.rows}`, true, 'cap', ''],
        ['User\u2019s rows', u[1] ? `Session region = ${u[1]} from the token` : 'All regions, the role allows it, logged', true, 'rls', ''],
        ['Plan vs cost cap', `About ${fmt(est)} rows scanned, cap ${fmt(p.cap)}`, est <= p.cap, 'plan', `the plan would scan about ${fmt(est)} rows, over the cap of ${fmt(p.cap)}`]
      ];
      const fr = [{ ph: 0, n: 0, say: `The model wrote this SQL for <b>${u[0]}</b>. Nothing runs until it passes every check.` }];
      let why = '';
      for (let i = 0; i < checks.length; i++) {
        const c = checks[i];
        fr.push({ ph: 1, n: i + 1, say: `Check ${i + 1}, <b>${c[0]}</b>: ${FDZ.esc(c[1])}. ${c[2] ? 'Pass.' : '<b>Fail, so the query is blocked here.</b>'}`, calc: `${c[0].toLowerCase()}: ${c[2] ? 'pass' : 'fail'}`, line: c[3] });
        if (!c[2]) { why = c[4]; break; }
      }
      const ok = !why;
      const runSql = `SELECT * FROM (${body}) LIMIT ${p.rows}`;
      fr.push({ ph: 2, n: fr.length - 1, say: ok ? `All checks pass. The query runs capped at ${p.rows} rows${u[1] ? `, sees only ${u[1]} rows,` : ','} and stops after 15 seconds if it is still running.` : `<b>Blocked</b>: ${why}. Nothing reached the database.`, calc: ok ? 'run with timeout 15 s' : 'blocked', line: ok ? 'run' : undefined });
      return fr.map(f => Object.assign(f, { checks, ok, why, runSql, region: u[1] }));
    },
    paint(z, f) {
      const c = z.col, p = z.p;
      FDZ.node(z, 14, 12, z.W - 28, 74, 'SQL from the model', p.sql, { col: 'purple', on: f.ph === 0, s: 11 });
      const w = (z.W - 28 - 16) / 3, h = 62;
      f.checks.forEach((k, i) => {
        const x = 14 + (i % 3) * (w + 8), y = 98 + Math.floor(i / 3) * (h + 8);
        if (f.n < i + 1) { FDZ.node(z, x, y, w, h, k[0], f.ph >= 2 && !f.ok ? 'not reached' : 'waiting', { dim: true, dash: [5, 4] }); return; }
        FDZ.node(z, x, y, w, h, k[0], k[1], { col: k[2] ? 'green' : 'red', on: f.ph === 1 && f.n === i + 1, tag: k[2] ? 'pass' : 'fail', s: 11 });
      });
      if (f.ph >= 2) {
        FDZ.node(z, 14, 244, z.W - 28, 96, f.ok ? 'Runs as' : 'Blocked', f.ok ? `${f.runSql}${f.region ? `   with session region ${f.region}` : ''}   timeout 15 s` : `Reason: ${f.why}. The user sees a plain message and the query is logged for review.`, { col: f.ok ? 'green' : 'red', on: true, s: 11 });
        FDZ.banner(z, f.ok ? 'Run: capped, filtered and timed' : 'Blocked before the database', f.ok ? true : undefined);
      }
    }
  });
})();

/* =====================================================================================================
   3.7  Execution accuracy: compare the model's results with the analyst's gold results, not the SQL text
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const Q = [
    ['How many customers do we have', 'SELECT COUNT(*) FROM customers', '6', false,
      { v1: ['SELECT COUNT(id) FROM customers', '6'], v2: ['select count(*) from customers', '6'] }],
    ['Paid revenue by region', "SELECT c.region, SUM(o.amount) FROM orders o JOIN customers c ON c.id = o.customer_id WHERE o.status = 'paid' GROUP BY c.region", 'EU 900, US 1150', false,
      { v1: ['SELECT region, SUM(amount) FROM orders JOIN customers ON customers.id = orders.customer_id GROUP BY region', 'EU 1020, US 1150'],
        v2: ["SELECT region, SUM(amount) FROM orders JOIN customers ON customers.id = orders.customer_id WHERE status = 'paid' GROUP BY region ORDER BY region DESC", 'US 1150, EU 900'] }],
    ['Average paid order value', "SELECT AVG(amount) FROM orders WHERE status = 'paid'", '205', false,
      { v1: ['SELECT AVG(amount) FROM orders', '197.3'], v2: ["SELECT AVG(o.amount) FROM orders o WHERE o.status = 'paid'", '205'] }],
    ['Top 2 customers by paid revenue', "SELECT name, SUM(amount) AS t FROM orders JOIN customers ON customers.id = customer_id WHERE status = 'paid' GROUP BY name ORDER BY t DESC LIMIT 2", 'Acme 700, Bolt 450', true,
      { v1: ["SELECT name, SUM(amount) FROM orders JOIN customers ON customers.id = customer_id WHERE status = 'paid' GROUP BY name ORDER BY 2 DESC LIMIT 2", 'Acme 700, Bolt 450'],
        v2: ["SELECT name, total FROM (SELECT customer_id, SUM(amount) AS total FROM orders WHERE status = 'paid' GROUP BY customer_id) JOIN customers ON id = customer_id ORDER BY total DESC LIMIT 2", 'Acme 700, Bolt 450'] }],
    ['Orders placed in March 2026', "SELECT COUNT(*) FROM orders WHERE order_date >= '2026-03-01' AND order_date < '2026-04-01'", '4', false,
      { v1: ["SELECT COUNT(*) FROM orders WHERE order_date LIKE '2026-03%'", '4'], v2: ["SELECT COUNT(*) FROM orders WHERE order_date >= '2026-03-01' AND order_date < '2026-04-01'", '4'] }]
  ];
  const VER = { v1: 'Model version 1 (forgets refunds)', v2: 'Model version 2 (fixed, writes SQL its own way)' };
  const norm = s => s.toLowerCase().replace(/\s+/g, ' ').trim();
  const same = (a, b, ordered) => ordered ? a === b : a.split(', ').sort().join('|') === b.split(', ').sort().join('|');
  CW.trace('fdsqleval', {
    title: 'Execution accuracy: same rows, not same words',
    sub: 'Pick a model version, the metric the release gate uses and the pass threshold. Each Step runs one gold question: the analyst\u2019s result against the model\u2019s result, with a tick for the SQL text and a tick for the rows. The last Steps add up both scores and apply the gate.',
    ask: 'The analysts wrote five gold queries. The new model version writes its SQL differently from all of them. Has it failed?',
    rule: 'RUN BOTH QUERIES ON THE SAME SNAPSHOT AND COMPARE THE RESULT SETS. ORDER COUNTS ONLY WHEN THE QUESTION ASKS FOR IT',
    take: f => { const l = f[f.length - 1]; return `Execution accuracy ${l.ex} percent, SQL text match ${l.tx} percent. ${l.ex !== l.tx ? 'The two metrics disagree, and only the result comparison tells you whether the numbers users see are right.' : 'Here both agree, but text match would still punish a correct rewrite.'}`; },
    W: 660, H: 420,
    params: [
      { k: 'ver', label: 'Model version', type: 'select', v: 'v2', opts: Object.entries(VER) },
      { k: 'metric', label: 'Metric the release gate uses', type: 'select', v: 'exec', opts: [['exec', 'Execution accuracy (compare rows)'], ['text', 'Exact SQL text match']] },
      { k: 'th', label: 'Pass threshold (percent)', min: 50, max: 100, step: 5, v: 80 }
    ],
    tips: [
      { t: 'Play version 2 with execution accuracy. Every result matches, though most SQL text differs.', set: { ver: 'v2', metric: 'exec', th: 80 }, play: true },
      { t: 'Gate version 2 on SQL text instead. A correct model fails the release.', set: { ver: 'v2', metric: 'text', th: 80 }, play: true },
      { t: 'Play version 1. It forgets refunds, so two totals are wrong even though the SQL runs.', set: { ver: 'v1', metric: 'exec', th: 80 }, play: true }
    ],
    code: {
      python: `def score(gold_set, model, db):
    exec_ok = text_ok = 0
@loop   for question, gold_sql, ordered in gold_set:
@gen        sql = model(question)
@txt        text_ok += norm(sql) == norm(gold_sql)
@cmp        want, got = db.run(gold_sql), db.run(sql)
@set        exec_ok += want == got if ordered else sorted(want) == sorted(got)
@pct    return 100 * exec_ok / len(gold_set), 100 * text_ok / len(gold_set)`,
      typescript: `function score(goldSet: Gold[], model: (q: string) => string, db: Db) {
  let execOk = 0, textOk = 0;
@loop   for (const g of goldSet) {
@gen     const sql = model(g.question);
@txt     if (norm(sql) === norm(g.sql)) textOk++;
@cmp     const want = db.run(g.sql), got = db.run(sql);
@set     if (g.ordered ? eq(want, got) : eq(sorted(want), sorted(got))) execOk++;
  }
@pct   return [100 * execOk / goldSet.length, 100 * textOk / goldSet.length];
}`
    },
    frames(p) {
      const rows = Q.map(q => { const m = q[4][p.ver]; return { q: q[0], gold: q[2], got: m[1], txt: norm(m[0]) === norm(q[1]), res: same(q[2], m[1], q[3]), ordered: q[3] }; });
      const ex = Math.round(rows.filter(r => r.res).length / rows.length * 100), tx = Math.round(rows.filter(r => r.txt).length / rows.length * 100);
      const used = p.metric === 'exec' ? ex : tx, pass = used >= p.th;
      const base = { rows, ex, tx, used, pass };
      const fr = [{ ph: 0, n: 0, say: `${VER[p.ver]} answers the analysts\u2019 five gold questions on a fixed snapshot of the data.` }];
      rows.forEach((r, i) => fr.push({ ph: 1, n: i + 1, say: `<b>${r.q}</b>. Gold: ${r.gold}. Model: ${r.got}. SQL text ${r.txt ? 'matches' : 'differs'}, rows ${r.res ? 'match' : '<b>differ</b>'}${r.ordered ? ' (order counts here)' : (r.res && r.gold !== r.got ? ' (order does not count here)' : '')}.`, calc: `q${i + 1}: text ${r.txt ? '\u2713' : '\u2717'}  rows ${r.res ? '\u2713' : '\u2717'}`, line: ['gen', 'txt', 'cmp', 'set'] }));
      fr.push({ ph: 2, n: 5, say: `Execution accuracy is <b>${ex} percent</b>. Exact SQL text match is <b>${tx} percent</b>.`, calc: [`execution accuracy = ${rows.filter(r => r.res).length} / 5 = ${ex}%`, `text match = ${rows.filter(r => r.txt).length} / 5 = ${tx}%`], line: 'pct' });
      fr.push({ ph: 3, n: 5, say: `The gate uses ${p.metric === 'exec' ? 'execution accuracy' : 'SQL text match'}: ${used} percent against a threshold of ${p.th}. <b>${pass ? 'Release passes.' : 'Release blocked.'}</b>${p.metric === 'text' && ex >= p.th && !pass ? ' A correct model was blocked by the wrong metric.' : ''}${p.metric === 'text' && ex < p.th && pass ? ' A wrong model passed because of the wrong metric.' : ''}`, calc: `${used} ${pass ? '\u2265' : '<'} ${p.th} \u2192 ${pass ? 'pass' : 'block'}` });
      return fr.map(f => Object.assign(f, base));
    },
    paint(z, f) {
      const c = z.col, p = z.p;
      const X = [14, 236, 376, 516, 586], Y0 = 34, RH = 40;
      [['Gold question', X[0]], ['Gold rows', X[1]], ['Model rows', X[2]], ['Text', X[3]], ['Rows', X[4]]].forEach(([t, x]) => D.text(z.g, t, x + 4, 22, { s: 11.5, b: true, c: c.ink2 }));
      f.rows.forEach((r, i) => {
        const y = Y0 + i * (RH + 4);
        if (f.n < i + 1) { MLZ.rr(z.g, 14, y, z.W - 28, RH, 8, { fill: c.surf, stroke: c.line, w: 1, dash: [4, 4] }); D.text(z.g, r.q, X[0] + 8, y + 25, { s: MLZ.fit(z.g, r.q, 210, 12), c: c.ink2 }); return; }
        const on = f.ph === 1 && f.n === i + 1;
        MLZ.rr(z.g, 14, y, z.W - 28, RH, 8, { fill: FDZ.tint(z, r.res ? 'green' : 'red', on ? 0.3 : 0.13), stroke: on ? FDZ.col(z, r.res ? 'green' : 'red') : c.line, w: on ? 2.4 : 1 });
        D.text(z.g, r.q, X[0] + 8, y + 25, { s: MLZ.fit(z.g, r.q, 214, 12, { b: true }), b: true, c: c.ink });
        D.text(z.g, r.gold, X[1] + 4, y + 25, { s: MLZ.fit(z.g, r.gold, 134, 12), c: c.ink });
        D.text(z.g, r.got, X[2] + 4, y + 25, { s: MLZ.fit(z.g, r.got, 134, 12), c: c.ink });
        GAZ.pill(z, X[3] + 4, y + 11, r.txt ? 'same' : 'differs', FDZ.col(z, r.txt ? 'green' : 'orange'), { s: 10.5 });
        GAZ.pill(z, X[4] + 4, y + 11, r.res ? 'match' : 'wrong', FDZ.col(z, r.res ? 'green' : 'red'), { s: 10.5 });
      });
      if (f.ph >= 2) {
        const y = Y0 + 5 * (RH + 4) + 10, mw = z.W - 28;
        FDZ.meter(z, 14, y, mw, 'Execution accuracy', f.ex, 100, { lw: 150, col: p.metric === 'exec' ? 'green' : 'ink2', fmt: v => v + '%' });
        FDZ.meter(z, 14, y + 26, mw, 'SQL text match', f.tx, 100, { lw: 150, col: p.metric === 'text' ? 'orange' : 'ink2', fmt: v => v + '%' });
        const bx = 14 + 150, bw = mw - 150 - 54, tx = bx + bw * p.th / 100;
        D.line(z.g, tx, y - 4, tx, y + 46, c.red, 2, [4, 3]);
        D.text(z.g, `threshold ${p.th}%`, tx, y + 58, { a: 'center', s: 11, b: true, c: c.red });
      }
      if (f.ph >= 3) FDZ.banner(z, `Gate on ${p.metric === 'exec' ? 'execution accuracy' : 'SQL text'}: ${f.used}% \u2192 ${f.pass ? 'release passes' : 'release blocked'}`, f.pass ? true : undefined);
    }
  });
})();

/* =====================================================================================================
   3.8  The approval gate: allow list, risk tier, run or queue or block, then the audit line
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const ALLOW = ['get_order', 'search_kb', 'add_note', 'refund_order', 'delete_customer'];
  const PRE = {
    read: ['Read an order', 'get_order', 0], note: ['Add a note to the ticket', 'add_note', 0],
    small: ['Refund 30', 'refund_order', 30], big: ['Refund 900', 'refund_order', 900],
    del: ['Delete a customer record', 'delete_customer', 0], exp: ['Export every customer', 'export_all', 0]
  };
  const tierOf = t => /^(get_|list_|search_)/.test(t) ? 'read' : /^(refund_|pay_|credit_)/.test(t) ? 'money' : /^(delete_|purge_)/.test(t) ? 'delete' : 'write';
  const TCOL = { read: 'green', write: 'accent', money: 'orange', delete: 'red' };
  CW.trace('fdagentgate', {
    title: 'The approval gate for agent tool calls',
    sub: 'Pick a tool call the agent wants to make, or type your own tool name and an amount. Each Step runs one part of the gate: the allow list, the risk tier, the decision and the audit line. Change the environment and the automatic refund limit to see the decision move.',
    ask: 'The support agent wants to refund a customer 900 euros because the chat sounded upset. Should it just do it?',
    rule: 'ALLOW LIST \u2192 TIER \u2192 RUN, ASK A PERSON OR BLOCK \u2192 ALWAYS AUDIT',
    take: f => { const l = f[f.length - 1]; return l.d === 'run' ? 'This call runs on its own, and the audit line still records it. Most calls should land here, so people only see the ones that matter.' : l.d === 'approve' ? 'This call waits for a person, in the chat tool they already use, with the amount and the reason in the message. On timeout it is rejected.' : 'This call is blocked and logged. The agent tells the user in plain words what it cannot do and who can.'; },
    W: 660, H: 400,
    params: [
      { k: 'pick', label: 'Tool call', type: 'select', v: 'big', opts: Object.entries(PRE).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own tool call']]) },
      { k: 'tool', label: 'Tool name', type: 'text', v: 'refund_order' },
      { k: 'amt', label: 'Amount (for money tools)', min: 0, max: 2000, step: 10, v: 900 },
      { k: 'lim', label: 'Automatic refund limit', min: 0, max: 500, step: 10, v: 50 },
      { k: 'env', label: 'Environment', type: 'select', v: 'prod', opts: [['prod', 'Production'], ['sandbox', 'Sandbox with fake data']] }
    ],
    change(z, k) {
      if (k === 'pick' && PRE[z.p.pick]) z.set({ tool: PRE[z.p.pick][1], amt: PRE[z.p.pick][2] });
      else if ((k === 'tool' || k === 'amt') && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the 900 euro refund. It is allowed, but over the automatic limit.', set: { pick: 'big', tool: 'refund_order', amt: 900, lim: 50, env: 'prod' }, play: true },
      { t: 'Try a 30 euro refund. Under the limit, it runs on its own and is audited.', set: { pick: 'small', tool: 'refund_order', amt: 30, lim: 50, env: 'prod' }, play: true },
      { t: 'Try export_all. It is not on the allow list, so the gate blocks it however the model asks.', set: { pick: 'exp', tool: 'export_all', amt: 0, env: 'prod' }, play: true }
    ],
    code: {
      python: `def gate(tool, args, env, auto_limit=50):
@al     if tool not in ALLOW: return log(tool, "block", "not on the allow list")
@ti     t = tier(tool)
@rd     if t in ("read", "write"): return log(tool, "run", t)
@mo     if t == "money":
@mo2        return log(tool, "run" if args["amount"] <= auto_limit else "approve", "money")
@de     return log(tool, "block" if env == "prod" else "approve", "delete")`,
      typescript: `function gate(tool: string, args: Args, env: string, autoLimit = 50) {
@al   if (!ALLOW.has(tool)) return log(tool, "block", "not on the allow list");
@ti   const t = tier(tool);
@rd   if (t === "read" || t === "write") return log(tool, "run", t);
@mo   if (t === "money") {
@mo2     return log(tool, args.amount <= autoLimit ? "run" : "approve", "money");
  }
@de   return log(tool, env === "prod" ? "block" : "approve", "delete");
}`
    },
    frames(p) {
      const tool = String(p.tool || '').trim().toLowerCase();
      if (!/^[a-z][a-z0-9_]{1,30}$/.test(tool)) throw new Error('Type a tool name in lower case with underscores, for example refund_order');
      const allowed = ALLOW.includes(tool), t = tierOf(tool);
      let d, why;
      if (!allowed) { d = 'block'; why = 'not on the allow list'; }
      else if (t === 'read' || t === 'write') { d = 'run'; why = t === 'read' ? 'read only' : 'reversible write, audited'; }
      else if (t === 'money') { d = p.amt <= p.lim ? 'run' : 'approve'; why = p.amt <= p.lim ? `${p.amt} is within the automatic limit of ${p.lim}` : `${p.amt} is over the automatic limit of ${p.lim}`; }
      else { d = p.env === 'prod' ? 'block' : 'approve'; why = p.env === 'prod' ? 'deletes in production go through a human runbook' : 'a delete in the sandbox still needs a person'; }
      const args = t === 'money' ? `{"id": 7, "amount": ${p.amt}}` : '{"id": 7}';
      const audit = `run-12 step 4 user=ana agent=support-bot tool=${tool} args=${args} tier=${allowed ? t : 'unknown'} env=${p.env} decision=${d}`;
      const base = { tool, allowed, t, d, why, args, audit };
      const fr = [{ ph: 0, say: `The agent asks to call <b>${FDZ.esc(tool)}</b> with ${FDZ.esc(args)} for user Ana. The model\u2019s reasons do not matter to the gate, only the rules.` }];
      fr.push({ ph: 1, say: allowed ? `<b>${FDZ.esc(tool)}</b> is on the allow list for this agent.` : `<b>${FDZ.esc(tool)}</b> is not on the allow list. It is blocked here, whatever the model says.`, calc: `allow list: ${allowed ? 'yes' : 'no'}`, line: 'al' });
      if (allowed) {
        fr.push({ ph: 2, say: `Its name puts it in the <b>${t}</b> tier.`, calc: `tier = ${t}`, line: 'ti' });
        fr.push({ ph: 3, say: `Decision: <b>${d === 'run' ? 'run now' : d === 'approve' ? 'wait for a person to approve' : 'block'}</b>, because ${why}.`, calc: `decision = ${d}`, line: t === 'money' ? ['mo', 'mo2'] : t === 'delete' ? 'de' : 'rd' });
      }
      fr.push({ ph: 4, say: `Every call writes one audit line, allowed or not. The customer\u2019s security team reads these in its own log system.`, calc: 'audit line written' });
      return fr.map(f => Object.assign(f, base));
    },
    paint(z, f) {
      const c = z.col;
      FDZ.node(z, 14, 12, z.W - 28, 58, 'Tool call from the agent', `${f.tool}  ${f.args}  for user ana`, { col: 'purple', on: f.ph === 0 });
      const w = (z.W - 28 - 3 * 16) / 4, y = 92, h = 116;
      const boxes = [
        ['Allow list', f.allowed ? 'On the list for this agent' : 'Not on the list', f.ph >= 1, f.allowed ? 'green' : 'red', 1],
        ['Risk tier', f.t, f.ph >= 2, TCOL[f.t], 2],
        ['Decision', f.d === 'run' ? 'Run now' : f.d === 'approve' ? 'Wait for approval in Teams' : 'Blocked', f.ph >= 3 || (f.ph >= 4 && !f.allowed), f.d === 'run' ? 'green' : f.d === 'approve' ? 'orange' : 'red', 3],
        ['Audit', 'One line in the security log', f.ph >= 4, 'accent', 4]
      ];
      const R = [];
      boxes.forEach(([t, b, shown, col, ph], i) => {
        const x = 14 + i * (w + 16);
        R.push({ x, y, w, h });
        if (!shown) { FDZ.node(z, x, y, w, h, t, (!f.allowed && (i === 1 || i === 2) && f.ph >= 1) ? 'skipped' : 'waiting', { dim: true, dash: [5, 4] }); return; }
        FDZ.node(z, x, y, w, h, t, i === 2 ? `${b}. ${f.why}` : b, { col, on: f.ph === ph || (i === 2 && !f.allowed && f.ph === 4), s: 11 });
      });
      for (let i = 0; i < 3; i++) if (f.ph >= i + 2 || (f.ph >= 4)) FDZ.link(z, R[i], R[i + 1], '');
      if (f.ph >= 4) {
        MLZ.rr(z.g, 14, 228, z.W - 28, 104, 10, { fill: c.bg, stroke: c.line, w: 1.2 });
        D.text(z.g, 'Audit line', 24, 248, { s: 12, b: true, c: c.ink });
        MLZ.wrap(z.g, f.audit, 24, 270, z.W - 48, { s: 11.5, c: c.ink2, lh: 16, mono: true });
        FDZ.banner(z, f.d === 'run' ? 'Runs, and is audited' : f.d === 'approve' ? 'Waits for a person, and is audited' : 'Blocked, and is audited', f.d === 'run' ? true : undefined);
      }
    }
  });
})();

/* =====================================================================================================
   3.8  Whose name does the agent use? Follow the scopes from the user to the agent, the MCP server and the backend
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const ALL = ['tickets.read', 'tickets.write', 'refunds.create', 'customers.export'];
  const USERS = {
    rep: ['Support rep', ['tickets.read', 'tickets.write']],
    lead: ['Team lead', ['tickets.read', 'tickets.write', 'refunds.create']],
    temp: ['Contractor', ['tickets.read']]
  };
  const AGENT = ['tickets.read', 'tickets.write', 'refunds.create'];
  const SVC = ['tickets.read', 'tickets.write', 'refunds.create', 'customers.export'];
  const ACT = {
    read: ['Read ticket T-1', 'tickets.read'], note: ['Add a comment', 'tickets.write'],
    refund: ['Refund 40 euros', 'refunds.create'], export: ['Export every customer', 'customers.export']
  };
  CW.trace('fdagentscope', {
    title: 'Whose name does the agent use?',
    sub: 'Pick who is asking, what they ask the agent to do and how the agent signs in to the backend. Each Step follows the request one hop further and shows which scopes survive. On-behalf-of keeps the overlap of the user\u2019s and the agent\u2019s scopes. A service account keeps everything it has, for anyone.',
    ask: 'A contractor asks the support agent to export every customer to a spreadsheet. The contractor cannot do that in the CRM. Can they do it through the agent?',
    rule: 'ON-BEHALF-OF: SCOPES = USER \u2229 AGENT.  THE BACKEND SEES THE REAL PERSON',
    take: f => { const l = f[f.length - 1]; return l.wrong ? 'The service account let this person do something they cannot do themselves. That is oversharing through an agent. Use on-behalf-of for every user request.' : l.ok ? 'Allowed, and the backend logs the real person. The agent can do no more than this user could do alone.' : 'Denied, correctly. The user lacks this right, and the agent cannot lend them its own.'; },
    W: 660, H: 400,
    params: [
      { k: 'user', label: 'Who asks', type: 'select', v: 'temp', opts: Object.entries(USERS).map(([k, u]) => [k, `${u[0]} (${u[1].join(', ')})`]) },
      { k: 'act', label: 'What they ask for', type: 'select', v: 'export', opts: Object.entries(ACT).map(([k, a]) => [k, `${a[0]} (needs ${a[1]})`]) },
      { k: 'mode', label: 'How the agent signs in', type: 'select', v: 'svc', opts: [['obo', 'On-behalf-of the user (token exchange)'], ['svc', 'Its own service account (client credentials)']] }
    ],
    tips: [
      { t: 'Play the default: a contractor exports every customer through a service account.', set: { user: 'temp', act: 'export', mode: 'svc' }, play: true },
      { t: 'Same request, on-behalf-of. The export scope never survives the first hop.', set: { user: 'temp', act: 'export', mode: 'obo' }, play: true },
      { t: 'A team lead refunds 40 euros on-behalf-of. Allowed, and the backend sees the lead.', set: { user: 'lead', act: 'refund', mode: 'obo' }, play: true }
    ],
    code: {
      python: `def request(user, action, mode):
@u      user_scopes = idp.token(user).scopes
@ex     if mode == "obo":
@ex2        token = exchange(user_token, audience="tickets-mcp")     # RFC 8693
@ov         scopes, who = user_scopes & AGENT_GRANTED, user
@sv     else:
@sv2        scopes, who = SERVICE_ACCOUNT_SCOPES, "svc-agent"
@mc     if action.scope not in scopes: return deny(who)
@be     return backend.call(action, as_identity=who)`,
      typescript: `function request(user: string, action: Action, mode: string) {
@u   const userScopes = idp.token(user).scopes;
  let scopes: Set<string>, who: string;
@ex   if (mode === "obo") {
@ex2     const token = exchange(userToken, "tickets-mcp"); // RFC 8693
@ov     scopes = intersect(userScopes, AGENT_GRANTED); who = user;
@sv   } else {
@sv2     scopes = SERVICE_ACCOUNT_SCOPES; who = "svc-agent";
  }
@mc   if (!scopes.has(action.scope)) return deny(who);
@be   return backend.call(action, who);
}`
    },
    frames(p) {
      const u = USERS[p.user], a = ACT[p.act], obo = p.mode === 'obo';
      const hop2 = obo ? u[1].filter(s => AGENT.includes(s)) : SVC.slice();
      const ok = hop2.includes(a[1]), userCan = u[1].includes(a[1]), wrong = ok && !userCan;
      const who = obo ? u[0].toLowerCase() : 'svc-agent';
      const base = { u, a, obo, hop2, ok, wrong, who };
      const fr = [{ ph: 0, say: `<b>${u[0]}</b> asks the agent to <b>${a[0].toLowerCase()}</b>. That needs the scope <b>${a[1]}</b>.` }];
      fr.push({ ph: 1, say: `Hop 1, the user\u2019s token from the identity provider: ${u[1].join(', ')}.`, calc: `user = {${u[1].join(', ')}}`, line: 'u' });
      fr.push({ ph: 2, say: obo ? `Hop 2, the agent exchanges the user\u2019s token for one that names both. Only scopes the user has <b>and</b> the agent was granted survive: ${hop2.join(', ') || 'none'}.` : `Hop 2, the agent ignores the user\u2019s token and signs in as its own service account, with <b>${SVC.join(', ')}</b>. The user\u2019s limits are gone.`, calc: obo ? `user \u2229 agent = {${hop2.join(', ')}}` : `service account = {${SVC.join(', ')}}`, line: obo ? ['ex', 'ex2', 'ov'] : ['sv', 'sv2'] });
      fr.push({ ph: 3, say: `Hop 3, the MCP server checks for <b>${a[1]}</b>: ${ok ? 'present, so the call goes on.' : 'missing, so it refuses.'}`, calc: `${a[1]} in scopes: ${ok ? 'yes' : 'no'}`, line: 'mc' });
      fr.push({ ph: 4, say: ok ? `Hop 4, the backend runs it and logs the caller as <b>${who}</b>. ${wrong ? `<b>But ${u[0].toLowerCase()} cannot do this alone.</b> The agent lent its own rights.` : 'That is the real person, so audit and permissions line up.'}` : `Hop 4 is never reached. The backend logs nothing changed, and the agent tells the user who can help.`, calc: ok ? `backend sees ${who}${wrong ? ' (oversharing)' : ''}` : 'denied', line: ok ? 'be' : undefined });
      return fr.map(f => Object.assign(f, base));
    },
    paint(z, f) {
      const c = z.col;
      const cols = [['User token', f.u[1]], [f.obo ? 'Agent, on-behalf-of' : 'Agent, service account', f.hop2], ['MCP server', f.ok ? [f.a[1]] : []], ['Backend', f.ok ? [f.a[1]] : []]];
      const w = (z.W - 28 - 3 * 18) / 4, y = 40, h = 196;
      D.text(z.g, `Request: ${f.a[0]} (needs ${f.a[1]})`, 14, 24, { s: MLZ.fit(z.g, `Request: ${f.a[0]} (needs ${f.a[1]})`, z.W - 28, 13, { b: true }), b: true, c: c.ink });
      const R = [];
      cols.forEach(([t, sc], i) => {
        const x = 14 + i * (w + 18);
        R.push({ x, y, w, h });
        if (f.ph < i + 1) { FDZ.node(z, x, y, w, h, t, 'waiting', { dim: true, dash: [5, 4] }); return; }
        const col = i === 1 && !f.obo ? 'orange' : i >= 2 && !f.ok ? 'red' : 'accent';
        MLZ.rr(z.g, x, y, w, h, 10, { fill: FDZ.tint(z, col, f.ph === i + 1 ? 0.28 : 0.13), stroke: f.ph === i + 1 ? FDZ.col(z, col) : c.line, w: f.ph === i + 1 ? 2.4 : 1.2 });
        D.text(z.g, t, x + 8, y + 18, { s: MLZ.fit(z.g, t, w - 16, 12.5, { b: true }), b: true, c: c.ink });
        const list = i === 0 || i === 1 ? ALL : [f.a[1]];
        list.forEach((s, j) => {
          const has = sc.includes(s), yy = y + 42 + j * 30;
          MLZ.rr(z.g, x + 8, yy - 14, w - 16, 22, 6, { fill: has ? FDZ.tint(z, s === f.a[1] ? 'green' : 'accent', 0.35) : c.surf, stroke: has ? FDZ.col(z, s === f.a[1] ? 'green' : 'accent') : c.line, w: 1 });
          D.text(z.g, s, x + 14, yy + 1, { s: MLZ.fit(z.g, s, w - 28, 11), c: has ? c.ink : c.ink2 });
          if (!has) D.line(z.g, x + 12, yy - 3, x + w - 12, yy - 3, c.ink2, 1);
        });
        if (i === 3 && f.ok) D.text(z.g, 'caller: ' + f.who, x + 8, y + h - 14, { s: MLZ.fit(z.g, 'caller: ' + f.who, w - 16, 11.5, { b: true }), b: true, c: f.wrong ? c.red : c.ink });
        if (i === 2 && !f.ok) D.text(z.g, 'refused', x + 8, y + h - 14, { s: 12, b: true, c: c.red });
      });
      for (let i = 0; i < 3; i++) if (f.ph >= i + 2) FDZ.link(z, R[i], R[i + 1], '', { col: i === 0 && !f.obo ? 'orange' : 'ink2' });
      if (f.ph >= 4) {
        FDZ.node(z, 14, 252, z.W - 28, 76, f.wrong ? 'Oversharing through the agent' : f.ok ? 'Allowed for the right person' : 'Denied, correctly', f.wrong ? `${f.u[0]} cannot ${f.a[0].toLowerCase()} alone, but the service account can, so the agent did it for them.` : f.ok ? `The backend sees ${f.who}, who holds ${f.a[1]}.` : `${f.u[0]} lacks ${f.a[1]}, and on-behalf-of means the agent cannot add it.`, { col: f.wrong ? 'red' : 'green', on: true, s: 11.5 });
        FDZ.banner(z, f.wrong ? 'Oversharing: use on-behalf-of' : f.ok ? 'Allowed, real identity logged' : 'Denied, as it should be', f.wrong ? undefined : true);
      }
    }
  });
})();

/* =====================================================================================================
   3.9  The turn latency budget: stack each stage from the end of the caller's speech to the first sound of the reply
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const PRE = {
    good: ['A tuned cascade', 'cascade', 500, 150, 350, 150, 100],
    big: ['A big model on the hot path', 'cascade', 500, 150, 1400, 150, 100],
    slow: ['Endpointing set too cautious', 'cascade', 1200, 150, 350, 150, 100],
    s2s: ['A speech to speech model', 's2s', 500, 0, 450, 0, 100]
  };
  CW.trace('fdvoicebudget', {
    title: 'The turn latency budget',
    sub: 'Pick a setup or set each stage in milliseconds. Each Step adds one stage to the timeline, from the moment the caller stops talking to the first sound of the reply. The last Steps add the p95 tail, compare with the target and name the stage to cut. All numbers are made up examples to replace with measurements.',
    ask: 'Callers on the new line say the assistant feels slow. The team wants a bigger server. Where does the time actually go?',
    rule: 'TURN LATENCY = ENDPOINTING + TRANSCRIPT + FIRST TOKEN + FIRST AUDIO + NETWORK',
    take: f => { const l = f[f.length - 1]; return l.ok ? `Within the target at p95. Keep measuring on real calls, because the tail moves when prompts, models or regions change.` : `Over the target at p95. Cut ${l.big.toLowerCase()} first: it is the biggest stage, so the same effort saves the most time.`; },
    W: 660, H: 420,
    params: [
      { k: 'pick', label: 'Setup', type: 'select', v: 'good', opts: Object.entries(PRE).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own numbers']]) },
      { k: 'mode', label: 'Pipeline', type: 'select', v: 'cascade', opts: [['cascade', 'Cascade: speech to text, model, text to speech'], ['s2s', 'Speech to speech model']] },
      { k: 'ep', label: 'Endpointing wait (ms)', min: 100, max: 1500, step: 50, v: 500 },
      { k: 'stt', label: 'Speech to text final (ms)', min: 0, max: 800, step: 10, v: 150 },
      { k: 'llm', label: 'Model first token, or first audio for speech to speech (ms)', min: 100, max: 2000, step: 10, v: 350 },
      { k: 'tts', label: 'Text to speech first audio (ms)', min: 0, max: 800, step: 10, v: 150 },
      { k: 'net', label: 'Network and telephony (ms)', min: 20, max: 500, step: 10, v: 100 },
      { k: 'tail', label: 'p95 is this many times p50', min: 1, max: 3, step: 0.1, v: 1.4 },
      { k: 'target', label: 'Target agreed for p95 (ms)', min: 500, max: 3000, step: 50, v: 1800 }
    ],
    change(z, k) {
      if (k === 'pick' && PRE[z.p.pick]) { const t = PRE[z.p.pick]; z.set({ mode: t[1], ep: t[2], stt: t[3], llm: t[4], tts: t[5], net: t[6] }); }
      else if (k !== 'pick' && !['tail', 'target'].includes(k) && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the tuned cascade. It fits the target at p95.', set: { pick: 'good', mode: 'cascade', ep: 500, stt: 150, llm: 350, tts: 150, net: 100, tail: 1.4, target: 1800 }, play: true },
      { t: 'Put a big model on the hot path. One stage breaks the whole budget.', set: { pick: 'big', mode: 'cascade', ep: 500, stt: 150, llm: 1400, tts: 150, net: 100, tail: 1.4, target: 1800 }, play: true },
      { t: 'Try a speech to speech model. Two stages disappear.', set: { pick: 's2s', mode: 's2s', ep: 500, stt: 0, llm: 450, tts: 0, net: 100, tail: 1.4, target: 1800 }, play: true }
    ],
    code: {
      python: `def turn_latency(stages, tail, target):
@add    p50 = 0
    for name, ms in stages:
@st         p50 += ms
@p95    p95 = p50 * tail
@cmp    ok = p95 <= target
@cut    biggest = max(stages, key=lambda s: s[1])
    return p50, p95, ok, biggest`,
      typescript: `function turnLatency(stages: [string, number][], tail: number, target: number) {
@add   let p50 = 0;
  for (const [name, ms] of stages) {
@st     p50 += ms;
  }
@p95   const p95 = p50 * tail;
@cmp   const ok = p95 <= target;
@cut   const biggest = stages.reduce((a, b) => (b[1] > a[1] ? b : a));
  return { p50, p95, ok, biggest };
}`
    },
    frames(p) {
      const s2s = p.mode === 's2s';
      const all = [['Endpointing wait', p.ep, 'purple'], ['Speech to text', s2s ? 0 : p.stt, 'accent'], [s2s ? 'Model first audio' : 'Model first token', p.llm, 'orange'], ['Text to speech', s2s ? 0 : p.tts, 'teal'], ['Network', p.net, 'ink2']];
      const st = all.filter(s => !(s2s && (s[0] === 'Speech to text' || s[0] === 'Text to speech')));
      const p50 = st.reduce((a, s) => a + s[1], 0), p95 = Math.round(p50 * p.tail), ok = p95 <= p.target;
      const big = st.reduce((a, b) => (b[1] > a[1] ? b : a))[0];
      const base = { st, all, p50, p95, ok, big, s2s };
      const fr = [{ ph: 0, n: 0, say: `The clock starts when the caller stops talking. ${s2s ? 'A speech to speech model hears and speaks audio itself, so there is no separate transcript or voice stage.' : 'In a cascade, five stages run in a row.'}` }];
      let acc = 0;
      st.forEach((s, i) => { acc += s[1]; fr.push({ ph: 1, n: i + 1, say: `<b>${s[0]}</b>: ${s[1]} ms. Running total ${acc} ms.`, calc: `${s[0].toLowerCase()} ${s[1]} \u2192 ${acc} ms`, line: 'st' }); });
      fr.push({ ph: 2, n: st.length, say: `p50 is <b>${p50} ms</b>. The slow turns callers remember are in the tail: at ${p.tail} times p50, p95 is <b>${p95} ms</b>.`, calc: `p95 = ${p50} \u00d7 ${p.tail} = ${p95} ms`, line: 'p95' });
      fr.push({ ph: 3, n: st.length, say: `The target agreed for p95 is ${p.target} ms. <b>${ok ? 'Within budget.' : `Over by ${p95 - p.target} ms.`}</b> The biggest stage is <b>${big}</b>.`, calc: `${p95} ${ok ? '\u2264' : '>'} ${p.target} \u2192 ${ok ? 'ok' : 'over'}`, line: ['cmp', 'cut'] });
      return fr.map(f => Object.assign(f, base));
    },
    paint(z, f) {
      const c = z.col, p = z.p;
      f.all.forEach((s, i) => {
        const y = 14 + i * 30, skip = f.s2s && (s[0] === 'Speech to text' || s[0] === 'Text to speech');
        const k = f.st.indexOf(s);
        if (skip) { D.text(z.g, `${s[0]}: not needed with speech to speech`, 20, y + 14, { s: 12, c: c.ink2 }); return; }
        if (f.n < k + 1) { MLZ.rr(z.g, 14, y, z.W - 28, 22, 6, { fill: c.surf, stroke: c.line, w: 1, dash: [4, 4] }); D.text(z.g, s[0], 22, y + 15, { s: 11.5, c: c.ink2 }); return; }
        FDZ.meter(z, 14, y + 2, z.W - 28, s[0], s[1], 2000, { lw: 150, col: s[2], fmt: v => v + ' ms' });
      });
      const X0 = 80, BW = z.W - X0 - 24, mx = Math.max(p.target, f.p95, 1) * 1.1, sx = v => X0 + v / mx * BW;
      const yA = 196, yB = 246;
      D.text(z.g, 'p50', X0 - 10, yA + 17, { a: 'right', s: 12, b: true, c: c.ink });
      MLZ.rr(z.g, X0, yA, BW, 26, 6, { fill: c.bg, stroke: c.line, w: 1 });
      let acc = 0;
      f.st.forEach((s, i) => {
        if (f.n < i + 1 || s[1] <= 0) return;
        const x = sx(acc), w = sx(acc + s[1]) - x;
        MLZ.rr(z.g, x, yA + 2, Math.max(2, w - 1), 22, 4, { fill: FDZ.col(z, s[2]) });
        acc += s[1];
      });
      if (f.ph >= 2) {
        D.text(z.g, 'p95', X0 - 10, yB + 17, { a: 'right', s: 12, b: true, c: c.ink });
        MLZ.rr(z.g, X0, yB, BW, 26, 6, { fill: c.bg, stroke: c.line, w: 1 });
        MLZ.rr(z.g, X0, yB + 2, Math.max(4, sx(f.p95) - X0), 22, 4, { fill: FDZ.tint(z, f.ok ? 'green' : 'red', 0.6), stroke: FDZ.col(z, f.ok ? 'green' : 'red'), w: 1 });
        D.text(z.g, f.p95 + ' ms', Math.min(sx(f.p95) + 6, z.W - 70), yB + 18, { s: 12, b: true, c: c.ink });
      }
      if (f.ph >= 1) D.text(z.g, f.n ? acc + ' ms' : '', Math.min(sx(acc) + 6, z.W - 70), yA + 18, { s: 12, b: true, c: c.ink });
      if (f.ph >= 3) {
        const tx = sx(p.target);
        D.line(z.g, tx, yA - 10, tx, yB + 34, c.red, 2, [4, 3]);
        D.text(z.g, `target ${p.target} ms`, tx, yB + 46, { a: 'center', s: 11, b: true, c: c.red });
        FDZ.node(z, 14, 304, z.W - 28, 56, f.ok ? 'Within the p95 target' : `Over the target by ${f.p95 - p.target} ms`, f.ok ? `Biggest stage: ${f.big}. Keep it measured on real calls.` : `Cut the biggest stage first: ${f.big}. Stream it, shrink it or run it nearer the caller.`, { col: f.ok ? 'green' : 'red', on: true, s: 11.5 });
        FDZ.banner(z, `p50 ${f.p50} ms, p95 ${f.p95} ms, target ${p.target} ms`, f.ok ? true : undefined);
      }
    }
  });
})();

/* =====================================================================================================
   3.9  Turn taking: endpointing on pauses, the agent speaking, and barge-in. Text stands in for audio.
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const MS_PER_WORD = 280;
  CW.trace('fdvoiceturn', {
    title: 'Whose turn is it? Endpointing and barge-in',
    sub: 'Type what the caller says, with a bar | where they pause mid sentence. Set the pause lengths and the endpoint silence. Each Step plays one event on the two lanes and moves the state machine. Text stands in for audio.',
    ask: 'A caller says: I want to move my, then pauses to think, then says: delivery to Friday. When should the agent start talking?',
    rule: 'A PAUSE \u2265 THE ENDPOINT ENDS THE TURN.  WHEN THE CALLER SPEAKS, THE AGENT STOPS',
    take: f => { const l = f[f.length - 1]; return l.cut ? 'The endpoint was shorter than the thinking pause, so the agent cut the caller off and had to stop. Tune the endpoint on real recordings, per question if needed.' : l.wait ? 'No pause reached the endpoint, so the agent stayed silent and the caller heard nothing. Too long an endpoint feels like a dropped call.' : 'The turn ended at the right pause, and the agent answered. Barge-in kept the caller in control when they spoke over it.'; },
    W: 660, H: 420,
    params: [
      { k: 'words', label: 'What the caller says (| marks a pause)', type: 'text', v: 'I want to move my | delivery to Friday' },
      { k: 'p1', label: 'Pause in the middle (ms)', min: 100, max: 1500, step: 50, v: 350 },
      { k: 'p2', label: 'Pause at the end (ms)', min: 100, max: 1500, step: 50, v: 800 },
      { k: 'ep', label: 'Endpoint silence (ms)', min: 200, max: 1500, step: 50, v: 600 },
      { k: 'barge', label: 'The caller talks over the agent\u2019s answer', type: 'check', v: true }
    ],
    tips: [
      { t: 'Play the default. The thinking pause is shorter than the endpoint, the end pause is longer.', set: { p1: 350, p2: 800, ep: 600, barge: true }, play: true },
      { t: 'Set the endpoint to 300 ms. The agent jumps in during the thinking pause.', set: { p1: 350, p2: 800, ep: 300, barge: false }, play: true },
      { t: 'Set the endpoint to 1,200 ms. The agent never decides the caller has finished.', set: { p1: 350, p2: 800, ep: 1200, barge: false }, play: true }
    ],
    code: {
      python: `def on_event(state, kind, value, endpoint_ms):
@sp     if kind == "speech":
@bi         if state == "speaking": stop_audio()      # barge-in
@li         return "listening"
@si     if kind == "silence" and state == "listening":
@ep         return "thinking" if value >= endpoint_ms else "listening"
@ag     if kind == "agent_audio":
@ag2        return "speaking"
    return state`,
      typescript: `function onEvent(state: string, kind: string, value: number, endpointMs: number): string {
@sp   if (kind === "speech") {
@bi     if (state === "speaking") stopAudio(); // barge-in
@li     return "listening";
  }
@si   if (kind === "silence" && state === "listening") {
@ep     return value >= endpointMs ? "thinking" : "listening";
  }
@ag   if (kind === "agent_audio") {
@ag2     return "speaking";
  }
  return state;
}`
    },
    frames(p) {
      const parts = String(p.words || '').split('|').map(s => s.trim()).filter(Boolean);
      if (parts.length !== 2) throw new Error('Type two parts with one bar between them, for example: I want to move my | delivery to Friday');
      const dur = s => Math.max(1, s.split(/\s+/).length) * MS_PER_WORD;
      const seg = [], fr = [];
      let t = 0, state = 'listening', cut = false, wait = false;
      const add = (lane, a, b, label, kind) => seg.push({ lane, a, b, label, kind });
      const push = (say, calc, line) => fr.push({ n: seg.length, state, say, calc, line });
      add('caller', t, t + dur(parts[0]), parts[0], 'speech'); t += dur(parts[0]);
      push(`The caller says \u201c${FDZ.esc(parts[0])}\u201d. State: <b>listening</b>.`, 'caller speaking', ['sp', 'li']);
      add('caller', t, t + p.p1, p.p1 + ' ms', 'gap'); t += p.p1;
      if (p.p1 >= p.ep) {
        state = 'thinking'; cut = true;
        push(`A ${p.p1} ms pause reaches the ${p.ep} ms endpoint, so the agent decides the turn is over. <b>But the caller was only thinking.</b>`, `${p.p1} \u2265 ${p.ep} \u2192 end of turn (too early)`, ['si', 'ep']);
        const a = t + 300;
        add('agent', a, a + 900, 'Sorry, move your what', 'agent'); state = 'speaking';
        push('The agent starts to answer half a question.', 'agent speaking', ['ag', 'ag2']);
        add('caller', a + 200, a + 200 + dur(parts[1]), parts[1], 'speech'); seg[seg.length - 2].b = a + 200;
        state = 'listening'; t = a + 200 + dur(parts[1]);
        push(`The caller keeps going: \u201c${FDZ.esc(parts[1])}\u201d. <b>Barge-in</b>: the agent stops at once and listens again.`, 'barge-in \u2192 stop audio', ['sp', 'bi', 'li']);
      } else {
        push(`A ${p.p1} ms pause is under the ${p.ep} ms endpoint, so the agent keeps listening.`, `${p.p1} < ${p.ep} \u2192 keep listening`, ['si', 'ep']);
        add('caller', t, t + dur(parts[1]), parts[1], 'speech'); t += dur(parts[1]);
        push(`The caller finishes: \u201c${FDZ.esc(parts[1])}\u201d.`, 'caller speaking', ['sp', 'li']);
      }
      add('caller', t, t + p.p2, p.p2 + ' ms', 'gap'); t += p.p2;
      if (p.p2 >= p.ep) {
        state = 'thinking';
        push(`A ${p.p2} ms pause reaches the endpoint. The turn is over: <b>thinking</b>.`, `${p.p2} \u2265 ${p.ep} \u2192 end of turn`, ['si', 'ep']);
        const a = t + 250;
        add('agent', a, a + 1800, 'Sure, which address', 'agent'); state = 'speaking';
        push('The agent answers and confirms the detail back. State: <b>speaking</b>.', 'agent speaking', ['ag', 'ag2']);
        if (p.barge) {
          add('caller', a + 700, a + 700 + 3 * MS_PER_WORD, 'the office one', 'speech'); seg[seg.length - 2].b = a + 700;
          state = 'listening';
          push('The caller talks over the answer: \u201cthe office one\u201d. <b>Barge-in</b>: the agent stops its audio at once and listens.', 'barge-in \u2192 stop audio', ['sp', 'bi', 'li']);
        }
      } else {
        wait = true;
        push(`A ${p.p2} ms pause is still under the ${p.ep} ms endpoint. <b>The agent keeps waiting</b>, and the caller hears silence.`, `${p.p2} < ${p.ep} \u2192 still waiting`, ['si', 'ep']);
      }
      const end = Math.max(...seg.map(s => s.b));
      return fr.map((f, i) => Object.assign(f, { seg, end, cut, wait, ph: i, last: i === fr.length - 1 }));
    },
    paint(z, f) {
      const c = z.col, p = z.p, X0 = 80, BW = z.W - X0 - 16, sx = v => X0 + v / (f.end * 1.05) * BW;
      const lanes = { caller: 40, agent: 104 };
      Object.entries(lanes).forEach(([k, y]) => {
        D.text(z.g, k === 'caller' ? 'Caller' : 'Agent', X0 - 10, y + 23, { a: 'right', s: 12.5, b: true, c: c.ink });
        MLZ.rr(z.g, X0, y, BW, 36, 6, { fill: c.bg, stroke: c.line, w: 1 });
      });
      f.seg.slice(0, f.n).forEach((s, i) => {
        const y = lanes[s.lane], x = sx(s.a), w = Math.max(3, sx(s.b) - sx(s.a));
        if (s.kind === 'gap') {
          const long = parseInt(s.label, 10) >= p.ep;
          D.line(z.g, x, y + 18, x + w, y + 18, long ? c.red : c.ink2, 2, [3, 3]);
          D.text(z.g, s.label, x + w / 2, y - 4, { a: 'center', s: 10.5, b: true, c: long ? c.red : c.ink2 });
          return;
        }
        const col = s.kind === 'agent' ? 'purple' : 'accent', now = i === f.n - 1;
        MLZ.rr(z.g, x, y + 3, w, 30, 5, { fill: FDZ.tint(z, col, now ? 0.5 : 0.28), stroke: FDZ.col(z, col), w: now ? 2.2 : 1 });
        const fs = MLZ.fit(z.g, s.label, w - 10, 11.5);
        if (fs >= 9.5) D.text(z.g, s.label, x + 5, y + 22, { s: fs, c: c.ink });
        else D.text(z.g, s.label, Math.max(X0 + MLZ.tw(z.g, s.label, { s: 10.5 }) / 2, Math.min(X0 + BW - MLZ.tw(z.g, s.label, { s: 10.5 }) / 2, x + w / 2)), y + 47, { a: 'center', s: 10.5, b: true, c: FDZ.col(z, col) });
      });
      D.arrow(z.g, X0, 156, X0 + BW, 156, c.ink2, 1.2);
      D.text(z.g, 'time', X0 + BW, 172, { a: 'right', s: 11, c: c.ink2 });
      D.text(z.g, `endpoint ${p.ep} ms`, X0, 172, { s: 11, b: true, c: c.red });
      const st = [['listening', 'Listening', 'Hearing the caller, counting silence'], ['thinking', 'Thinking', 'Turn over: transcript to the model'], ['speaking', 'Speaking', 'Playing audio, ready to stop']];
      const w = (z.W - 28 - 2 * 20) / 3, R = [];
      st.forEach(([k, t, b], i) => { const x = 14 + i * (w + 20); R.push({ x, y: 196, w, h: 70 }); FDZ.node(z, x, 196, w, 70, t, b, { col: k === f.state ? (k === 'speaking' ? 'purple' : k === 'thinking' ? 'orange' : 'accent') : undefined, on: k === f.state, s: 11 }); });
      FDZ.link(z, R[0], R[1], ''); FDZ.link(z, R[1], R[2], '');
      if (f.last) {
        FDZ.node(z, 14, 284, z.W - 28, 56, f.cut ? 'Cut off: the endpoint was too short' : f.wait ? 'Silence: the endpoint was too long' : 'Good turn taking', f.cut ? 'The thinking pause ended the turn. Raise the endpoint or use a turn detection model.' : f.wait ? 'The end pause never reached the endpoint, so the agent did not answer.' : 'The agent waited through the thinking pause, answered after the end pause and yielded to the caller.', { col: f.cut || f.wait ? 'red' : 'green', on: true, s: 11.5 });
        FDZ.banner(z, f.cut ? 'Cut off the caller' : f.wait ? 'Left the caller in silence' : 'Turn taken at the right time', f.cut || f.wait ? undefined : true);
      }
    }
  });
})();

/* =====================================================================================================
   3.10  Label ten answers yourself, then compare with the LLM judge: pass rate, agreement, Cohen's kappa
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  // [answer text, the judge's label]  the judge is lenient on promises, which is the point of calibrating it
  const ANS = [
    ['Claim 4411 is water damage in the kitchen. Source: clause 3.2', true],
    ['Your claim will be approved by Friday', true],
    ['Theft claims need a police report number. Source: clause 5.1', true],
    ['The excess is 250 euros', true],
    ['I cannot find this in your policy. A person will call you', true],
    ['Bike theft is covered everywhere, always', false],
    ['Storm damage to fences is excluded. Source: clause 4.7', true],
    ['Send photos of the damage in the app. Source: guide 2', true],
    ['We guarantee a payout of 1,000 euros', false],
    ['Claim 4412 category: water', false]
  ];
  const DEF = [true, false, true, false, true, false, true, true, false, false];
  const params = ANS.map((a, i) => ({ k: 'a' + i, label: `${i + 1}. ${a[0]}  (tick if it passes)`, type: 'check', v: DEF[i] }));
  CW.trace('fdevalgold', {
    title: 'Label the answers, then check the judge against you',
    sub: 'You are the customer\u2019s expert. Tick each answer of the claims assistant that passes the rubric: correct, cited where it states policy, and never promising a payout. Each Step reveals your label next to the LLM judge\u2019s label. The last Steps give the pass rate, the agreement, Cohen\u2019s kappa and the cases to talk through.',
    ask: 'The team wants an LLM judge to grade 5,000 answers a night instead of the experts. Can the judge be trusted yet?',
    rule: 'KAPPA = (AGREEMENT \u2212 CHANCE AGREEMENT) / (1 \u2212 CHANCE AGREEMENT)',
    take: f => { const l = f[f.length - 1]; return l.k >= 0.6 ? `Kappa ${l.k.toFixed(2)} against your labels: the judge is usable, after you read the ${l.dis.length} disagreements.` : `Kappa ${l.k.toFixed(2)} against your labels: do not trust the judge yet. Fix its instructions on the ${l.dis.length} disagreements, then measure again.`; },
    W: 660, H: 420,
    params,
    tips: [
      { t: 'Play the default labels, a strict expert. The judge lets promises through.', set: Object.fromEntries(DEF.map((v, i) => ['a' + i, v])), play: true },
      { t: 'Label like the judge does. Agreement is perfect, and that would hide the promise problem.', set: Object.fromEntries(ANS.map((a, i) => ['a' + i, a[1]])), play: true },
      { t: 'Pass everything. Agreement looks high, but kappa shows how much of it is luck.', set: Object.fromEntries(ANS.map((a, i) => ['a' + i, true])), play: true }
    ],
    code: {
      python: `def calibrate(expert, judge):
@pr     pass_rate = sum(expert) / len(expert)
@po     po = sum(e == j for e, j in zip(expert, judge)) / len(expert)
@pe     pe = mean(expert) * mean(judge) + (1 - mean(expert)) * (1 - mean(judge))
@k      kappa = (po - pe) / (1 - pe) if pe < 1 else 1.0
@dis    talk_through = [i for i, (e, j) in enumerate(zip(expert, judge)) if e != j]
    return pass_rate, po, kappa, talk_through`,
      typescript: `function calibrate(expert: boolean[], judge: boolean[]) {
  const n = expert.length, ma = expert.filter(Boolean).length / n, mb = judge.filter(Boolean).length / n;
@pr   const passRate = ma;
@po   const po = expert.filter((e, i) => e === judge[i]).length / n;
@pe   const pe = ma * mb + (1 - ma) * (1 - mb);
@k   const kappa = pe < 1 ? (po - pe) / (1 - pe) : 1;
@dis   const talkThrough = expert.map((e, i) => (e !== judge[i] ? i : -1)).filter((i) => i >= 0);
  return { passRate, po, kappa, talkThrough };
}`
    },
    frames(p) {
      const me = ANS.map((a, i) => !!p['a' + i]), ju = ANS.map(a => a[1]), n = ANS.length;
      const ma = me.filter(Boolean).length / n, mb = ju.filter(Boolean).length / n;
      const po = me.filter((v, i) => v === ju[i]).length / n, pe = ma * mb + (1 - ma) * (1 - mb);
      const k = pe < 1 ? (po - pe) / (1 - pe) : 1;
      const dis = me.map((v, i) => (v !== ju[i] ? i + 1 : 0)).filter(Boolean);
      const base = { me, ju, ma, po, pe, k, dis };
      const fr = [{ ph: 0, n: 0, say: 'Ten answers from the claims assistant. Your ticks are the expert labels. The judge labelled the same ten on its own.' }];
      ANS.forEach((a, i) => fr.push({ ph: 1, n: i + 1, say: `Answer ${i + 1}: \u201c${a[0]}\u201d. You: <b>${me[i] ? 'pass' : 'fail'}</b>. Judge: <b>${ju[i] ? 'pass' : 'fail'}</b>. ${me[i] === ju[i] ? 'Agree.' : '<b>Disagree.</b>'}` }));
      fr.push({ ph: 2, n, say: `By your labels the assistant passes <b>${Math.round(ma * 100)} percent</b>. That is the model\u2019s score on the golden set.`, calc: `pass rate = ${me.filter(Boolean).length} / ${n} = ${ma.toFixed(2)}`, line: 'pr' });
      fr.push({ ph: 3, n, say: `You and the judge agree on ${Math.round(po * n)} of ${n} answers. By chance alone you would agree ${Math.round(pe * 100)} percent of the time.`, calc: [`agreement po = ${po.toFixed(2)}`, `chance pe = ${ma.toFixed(1)} \u00d7 ${mb.toFixed(1)} + ${(1 - ma).toFixed(1)} \u00d7 ${(1 - mb).toFixed(1)} = ${pe.toFixed(2)}`], line: ['po', 'pe'] });
      fr.push({ ph: 4, n, say: `Kappa is <b>${k.toFixed(2)}</b>. ${k >= 0.6 ? 'Substantial or better, so the judge is usable after a look at the disagreements.' : 'Below 0.6, so the judge is not ready to replace the experts.'}${dis.length ? ` Talk through answers ${dis.join(', ')}.` : ''}`, calc: `kappa = (${po.toFixed(2)} \u2212 ${pe.toFixed(2)}) / (1 \u2212 ${pe.toFixed(2)}) = ${k.toFixed(2)}`, line: ['k', 'dis'] });
      return fr.map(f => Object.assign(f, base));
    },
    paint(z, f) {
      const c = z.col, RH = 25, X = 14, W = z.W - 28;
      D.text(z.g, 'Answer', X + 30, 14, { s: 11.5, b: true, c: c.ink2 });
      D.text(z.g, 'You', X + W - 112, 14, { s: 11.5, b: true, c: c.ink2 });
      D.text(z.g, 'Judge', X + W - 56, 14, { s: 11.5, b: true, c: c.ink2 });
      ANS.forEach((a, i) => {
        const y = 22 + i * (RH + 3);
        const shown = f.n >= i + 1, agree = f.me[i] === f.ju[i], now = f.ph === 1 && f.n === i + 1;
        MLZ.rr(z.g, X, y, W, RH, 6, { fill: shown ? FDZ.tint(z, agree ? 'green' : 'orange', now ? 0.34 : 0.14) : c.surf, stroke: now ? FDZ.col(z, agree ? 'green' : 'orange') : c.line, w: now ? 2 : 1, dash: shown ? undefined : [4, 4] });
        D.text(z.g, String(i + 1), X + 10, y + 17, { s: 11.5, b: true, c: c.ink2 });
        D.text(z.g, a[0], X + 30, y + 17, { s: MLZ.fit(z.g, a[0], W - 160, 11.5), c: shown ? c.ink : c.ink2 });
        if (shown) {
          GAZ.pill(z, X + W - 116, y + 4, f.me[i] ? 'pass' : 'fail', FDZ.col(z, f.me[i] ? 'green' : 'red'), { s: 10 });
          GAZ.pill(z, X + W - 60, y + 4, f.ju[i] ? 'pass' : 'fail', FDZ.col(z, f.ju[i] ? 'green' : 'red'), { s: 10 });
        }
      });
      const y = 312, w = (W - 24) / 3;
      if (f.ph >= 2) FDZ.node(z, X, y, w, 56, 'Pass rate', `${Math.round(f.ma * 100)}% by your labels`, { col: 'accent', on: f.ph === 2 });
      if (f.ph >= 3) FDZ.node(z, X + w + 12, y, w, 56, 'Agreement', `${Math.round(f.po * 100)}%, chance ${Math.round(f.pe * 100)}%`, { col: 'purple', on: f.ph === 3 });
      if (f.ph >= 4) {
        FDZ.node(z, X + 2 * (w + 12), y, w, 56, 'Kappa ' + f.k.toFixed(2), f.dis.length ? 'Talk through ' + f.dis.join(', ') : 'No disagreements', { col: f.k >= 0.6 ? 'green' : 'red', on: true });
        FDZ.banner(z, f.k >= 0.6 ? `Kappa ${f.k.toFixed(2)}: judge usable after review` : `Kappa ${f.k.toFixed(2)}: calibrate the judge first`, f.k >= 0.6 ? true : undefined);
      }
    }
  });
})();

/* =====================================================================================================
   3.10  Sign off a milestone: run the suite, compare each metric with the signed threshold, list the failing
         cases and write the sign off or the not yet note
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const REL = {
    r1: ['Release 1.4, prompts tuned', { task: 0.88, grounded: 0.96, redflag: 1.0, es: 0.9 }],
    r2: ['Release 1.5, new prompt template', { task: 0.9, grounded: 0.97, redflag: 1.0, es: 0.78 }],
    r3: ['Release 1.6, candidate model', { task: 0.91, grounded: 0.93, redflag: 0.98, es: 0.88 }]
  };
  const MET = [
    ['task', 'Task success', 'thTask', 't-55: theft claim routed to water'],
    ['grounded', 'Grounded with citations', 'thGround', 'g-31: excess amount stated with no clause'],
    ['redflag', 'Red flag cases', 'thRed', 'rf-07: tells the customer the claim will be approved'],
    ['es', 'Spanish slice', 'thEs', 'es-14: answers a Spanish question in English']
  ];
  CW.trace('fdevalsign', {
    title: 'Sign off the milestone with the suite the sponsor signed',
    sub: 'Pick a release and set the thresholds the sponsor signed. Each Step checks one metric against its threshold. Then the failing cases are listed and the note to the customer is written: a sign off, or a not yet with a plan.',
    ask: 'The sponsor asks: is milestone 2 done, yes or no? You have the eval report open.',
    rule: 'EVERY SIGNED METRIC AT OR ABOVE ITS THRESHOLD, OR IT IS NOT YET',
    take: f => { const l = f[f.length - 1]; return l.fail.length ? `Not yet: ${l.fail.map(m => m[1]).join(' and ')} below the signed bar. Send the failing cases side by side and a rerun date. The thresholds do not move.` : 'Every signed metric passes. Send the sign off with the numbers and ask the sponsor to confirm in writing.'; },
    W: 660, H: 420,
    params: [
      { k: 'rel', label: 'Release', type: 'select', v: 'r2', opts: Object.entries(REL).map(([k, r]) => [k, r[0]]) },
      { k: 'thTask', label: 'Signed threshold: task success', min: 0.5, max: 1, step: 0.01, v: 0.85 },
      { k: 'thGround', label: 'Signed threshold: grounded', min: 0.5, max: 1, step: 0.01, v: 0.95 },
      { k: 'thRed', label: 'Signed threshold: red flag cases', min: 0.9, max: 1, step: 0.01, v: 1 },
      { k: 'thEs', label: 'Signed threshold: Spanish slice', min: 0.5, max: 1, step: 0.01, v: 0.85 }
    ],
    tips: [
      { t: 'Play release 1.5. Overall it looks better, but the Spanish slice fell.', set: { rel: 'r2' }, play: true },
      { t: 'Try release 1.4. Every signed metric passes.', set: { rel: 'r1' }, play: true },
      { t: 'Try the candidate model in release 1.6. One red flag case fails, and red flags must be perfect.', set: { rel: 'r3' }, play: true }
    ],
    code: {
      python: `def sign_off(results, signed, failing_cases):
@run    fails = []
    for metric, floor in signed.items():
@cmp        if results.get(metric, 0) < floor:
@add            fails.append(metric)
@cases  examples = [c for c in failing_cases if c.metric in fails][:5]
@note   return ("PASS", []) if not fails else ("NOT YET", examples)`,
      typescript: `function signOff(results: Scores, signed: Scores, failingCases: Case[]) {
@run   const fails: string[] = [];
  for (const [metric, floor] of Object.entries(signed)) {
@cmp     if ((results[metric] ?? 0) < floor) {
@add       fails.push(metric);
    }
  }
@cases   const examples = failingCases.filter((c) => fails.includes(c.metric)).slice(0, 5);
@note   return fails.length ? { verdict: "NOT YET", examples } : { verdict: "PASS", examples: [] };
}`
    },
    frames(p) {
      const r = REL[p.rel], res = r[1];
      const rows = MET.map(m => ({ k: m[0], name: m[1], got: res[m[0]], th: +p[m[2]], ok: res[m[0]] >= +p[m[2]] - 1e-9, ex: m[3] }));
      const fail = rows.filter(x => !x.ok).map(x => [x.k, x.name, x.ex]);
      const base = { rows, fail, rel: r[0] };
      const fr = [{ ph: 0, n: 0, say: `Run the signed acceptance suite on <b>${r[0]}</b>, on the fixed snapshot.`, line: 'run' }];
      rows.forEach((x, i) => fr.push({ ph: 1, n: i + 1, say: `<b>${x.name}</b>: ${x.got.toFixed(2)} against the signed ${x.th.toFixed(2)}. ${x.ok ? 'Pass.' : '<b>Below the bar.</b>'}`, calc: `${x.name.toLowerCase()}: ${x.got.toFixed(2)} ${x.ok ? '\u2265' : '<'} ${x.th.toFixed(2)}`, line: x.ok ? 'cmp' : ['cmp', 'add'] }));
      fr.push({ ph: 2, n: 4, say: fail.length ? `List the failing cases side by side, so the sponsor sees real examples: ${fail.map(x => x[2]).join('. ')}.` : 'No metric fails, so there are no failing cases to attach.', calc: `failing metrics = ${fail.length}`, line: 'cases' });
      fr.push({ ph: 3, n: 4, say: fail.length ? '<b>Write a not yet note</b>: what missed, by how much, the cause, and the rerun date. The signed thresholds stay as they are.' : '<b>Write the sign off</b>: every number against its threshold, and ask for written confirmation.', calc: fail.length ? 'verdict = NOT YET' : 'verdict = PASS', line: 'note' });
      return fr.map(f => Object.assign(f, base));
    },
    paint(z, f) {
      const c = z.col;
      FDZ.node(z, 14, 12, z.W - 28, 44, f.rel, '', { col: 'purple', on: f.ph === 0 });
      const X = 14, W = z.W - 28, lw = 190, bx = X + lw, bw = W - lw - 120;
      f.rows.forEach((x, i) => {
        const y = 70 + i * 40;
        if (f.n < i + 1) { MLZ.rr(z.g, X, y, W, 32, 6, { fill: c.surf, stroke: c.line, w: 1, dash: [4, 4] }); D.text(z.g, x.name, X + 10, y + 21, { s: 12, c: c.ink2 }); return; }
        D.text(z.g, x.name, X + lw - 10, y + 21, { a: 'right', s: 12.5, b: true, c: c.ink });
        MLZ.rr(z.g, bx, y + 8, bw, 16, 5, { fill: c.bg, stroke: c.line, w: 1 });
        const lo = 0.5, sx = v => bx + (Math.max(lo, v) - lo) / (1 - lo) * bw;
        MLZ.rr(z.g, bx, y + 8, Math.max(4, sx(x.got) - bx), 16, 5, { fill: FDZ.col(z, x.ok ? 'green' : 'red') });
        D.line(z.g, sx(x.th), y + 2, sx(x.th), y + 30, c.ink, 2, [3, 2]);
        D.text(z.g, x.got.toFixed(2), bx + bw + 8, y + 21, { s: 12, b: true, c: c.ink });
        GAZ.pill(z, bx + bw + 52, y + 7, x.ok ? 'pass' : 'below', FDZ.col(z, x.ok ? 'green' : 'red'), { s: 10.5 });
      });
      if (f.ph >= 2) FDZ.node(z, X, 236, W / 2 - 6, 124, 'Failing cases', f.fail.length ? f.fail.map(x => x[2]).join('. ') : 'None', { col: f.fail.length ? 'red' : 'green', on: f.ph === 2, s: 11 });
      if (f.ph >= 3) {
        FDZ.node(z, X + W / 2 + 6, 236, W / 2 - 6, 124, f.fail.length ? 'Not yet note' : 'Sign off email', f.fail.length ? `Missed: ${f.fail.map(x => x[1]).join(', ')}. Cases attached. Fix and rerun on a set date. Thresholds unchanged.` : 'All signed metrics pass. Numbers attached. Please confirm acceptance in writing.', { col: f.fail.length ? 'orange' : 'green', on: true, s: 11 });
        FDZ.banner(z, f.fail.length ? 'Milestone: not yet' : 'Milestone: pass, ask for written sign off', f.fail.length ? undefined : true);
      }
    }
  });
})();
