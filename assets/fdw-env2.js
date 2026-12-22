/* ===== Forward Deployed Engineer, section 4 (part two): The customer's environment, data and systems (safe data
   access, enterprise integrations, data pipelines). Animations built with CW.trace (assets/clearwhy.js) and the FDZ
   helpers (assets/fdwidgets.js). Networks, identity, security review and compliance live in assets/fdw-env.js. ===== */

/* Shared drawing helpers for this file.
   FDE5.clip(g, s, w, o)               cut a string with an ellipsis so it fits width w at the font in o
   FDE5.box(z, s, x, y, w, h, o)       wrapped text that shrinks (down to 8.5 px) until it fits inside w by h
   FDE5.cell(z, x, y, w, h, s, o)      a small table cell: rounded box with one line of clipped, centred text */
const FDE5 = (() => {
  const { D } = MLZ;
  function clip(g, s, w, o = {}) {
    s = String(s);
    if (MLZ.tw(g, s, o) <= w) return s;
    while (s.length > 1 && MLZ.tw(g, s + '\u2026', o) > w) s = s.slice(0, -1);
    return s + '\u2026';
  }
  function lines(g, s, w, o) {
    const out = [];
    let line = '';
    String(s).split(/\s+/).filter(Boolean).forEach(word => {
      const t = line ? line + ' ' + word : word;
      if (line && MLZ.tw(g, t, o) > w) { out.push(line); line = word; } else line = t;
    });
    if (line) out.push(line);
    return out;
  }
  function box(z, s, x, y, w, h, o = {}) {
    let size = o.s || 12, ls, oo;
    for (;;) {
      oo = Object.assign({}, o, { s: size });
      ls = lines(z.g, s, w, oo);
      const fitsW = ls.every(l => MLZ.tw(z.g, l, oo) <= w);
      if ((ls.length * (size + 3.5) <= h && fitsW) || size <= 8.5) break;
      size -= 0.5;
    }
    const lh = size + 3.5, maxL = Math.max(1, Math.floor(h / lh));
    ls.slice(0, maxL).forEach((l, i) => D.text(z.g, clip(z.g, l, w, oo), x, y + size + i * lh, oo));
  }
  function cell(z, x, y, w, h, s, o = {}) {
    const c = z.col;
    MLZ.rr(z.g, x, y, w, h, 5, { fill: o.fill || c.surf, stroke: o.stroke || c.line, w: o.lw || 1, dash: o.dash });
    const to = { s: o.s || 11, b: o.b, mono: o.mono, c: o.c || c.ink };
    D.text(z.g, clip(z.g, s, w - 8, to), o.left ? x + 5 : x + w / 2, y + h / 2 + 4, Object.assign({ a: o.left ? 'left' : 'center' }, to));
  }
  return { clip, box, cell };
})();

/* =====================================================================================================
   4.5  Does this grant allow the query? A read only role, table grants, hidden columns, a row filter and a row cap
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const TABLES = {
    patients: { cols: ['id', 'name', 'nhs_no', 'region', 'age'], rows: { north: 400, south: 600 } },
    visits: { cols: ['id', 'patient_id', 'ward', 'day', 'region'], rows: { north: 2000, south: 3000 } },
    billing: { cols: ['patient_id', 'amount'], rows: { all: 800 } }
  };
  const FIXED = [
    'SELECT name, age FROM patients',
    'SELECT name, nhs_no FROM patients',
    'SELECT * FROM visits',
    'SELECT SUM(amount) FROM billing',
    'UPDATE visits SET ward = \u2019x-ray\u2019 WHERE id = 7'
  ];
  const PRESET = {
    fde: ['FDE pilot role: two tables, no NHS numbers, north only', 'patients, visits', 'nhs_no', 'north', false, 1000],
    analyst: ['Customer analyst: every table, all rows', 'patients, visits, billing', '', 'all', false, 10000],
    agent: ['Agent role: visits only, small row cap', 'visits', 'name, nhs_no', 'north', false, 100],
    admin: ['Too broad: everything, with writes', 'patients, visits, billing', '', 'all', true, 100000]
  };
  function parse(q) {
    const s = String(q).trim().replace(/;$/, '');
    let m = /^select\s+(.+?)\s+from\s+([a-z_]+)/i.exec(s);
    if (m) {
      const t = m[2].toLowerCase();
      if (!TABLES[t]) throw new Error(`Use one of the tables patients, visits or billing, not ${t}.`);
      const agg = /\b(sum|count|avg|min|max)\s*\(/i.test(m[1]);
      let cols = m[1].split(',').map(x => x.trim().toLowerCase());
      cols = cols.map(x => { const a = /\(\s*([a-z_*]+)\s*\)/.exec(x); return a ? a[1] : x.split(/\s+/)[0]; });
      if (cols.includes('*')) cols = ['*'];
      cols.forEach(x => { if (x !== '*' && !TABLES[t].cols.includes(x)) throw new Error(`The table ${t} has no column ${x}. Its columns are ${TABLES[t].cols.join(', ')}.`); });
      return { text: s, write: false, table: t, cols, agg };
    }
    m = /^(update|delete|insert)\s+(?:into\s+|from\s+)?([a-z_]+)/i.exec(s);
    if (m) {
      const t = m[2].toLowerCase();
      if (!TABLES[t]) throw new Error(`Use one of the tables patients, visits or billing, not ${t}.`);
      return { text: s, write: true, verb: m[1].toUpperCase(), table: t, cols: [], agg: false };
    }
    throw new Error('Write your query as SELECT columns FROM table, or UPDATE, DELETE or INSERT on a table.');
  }
  function judge(g, q) {
    if (q.write && !g.write) return { st: 'DENIED', why: 'the role is read only', key: 'w' };
    if (!g.tables.includes(q.table)) return { st: 'DENIED', why: `no grant on the table ${q.table}`, key: 't' };
    if (q.write) return { st: 'ALLOWED', why: `a ${q.verb} on ${q.table}. Ask why this role can write at all`, key: 'a', warn: true };
    const bad = q.cols.filter(x => g.hide.includes(x));
    if (bad.length) return { st: 'DENIED', why: `column ${bad.join(', ')} is not granted`, key: 'c' };
    const T = TABLES[q.table];
    let rows = T.rows.all !== undefined ? T.rows.all : g.region === 'all' ? T.rows.north + T.rows.south : T.rows[g.region];
    const filt = T.rows.all !== undefined ? 'no region column' : g.region === 'all' ? 'all regions' : `${g.region} only`;
    if (q.agg) rows = 1;
    const hidden = q.cols[0] === '*' ? T.cols.filter(x => g.hide.includes(x)) : [];
    if (rows > g.cap) return { st: 'CAPPED', why: `${rows.toLocaleString('en')} rows (${filt}) is over the cap, returns ${g.cap.toLocaleString('en')}`, key: 'k', rows };
    return { st: 'ALLOWED', why: `${rows.toLocaleString('en')} row${rows === 1 ? '' : 's'} (${q.agg ? 'one total' : filt})${hidden.length ? `, ${hidden.join(', ')} left out of the star` : ''}`, key: 'a', rows };
  }
  const COL = { ALLOWED: 'green', DENIED: 'red', CAPPED: 'orange' };
  CW.trace('fdaccgrant', {
    title: 'Does this grant allow the query?',
    sub: 'Write the grant for a pilot role, or pick one. The trace runs six sample queries against it, one per step: four fixed ones and your own, and says allowed, denied or capped, with the reason.',
    ask: 'A hospital gives your pilot a database login. Should that login be able to read NHS numbers, see every region, and change records?',
    rule: 'READ ONLY \u2192 GRANTED TABLES \u2192 GRANTED COLUMNS \u2192 ROW FILTER \u2192 ROW CAP',
    take: f => { const l = f[f.length - 1]; return `This grant allowed ${l.ok} of ${l.n} queries${l.writes ? ' and let a write through, which a pilot role should never do' : ''}. A good pilot grant is small enough to approve quickly and safe enough to lose.`; },
    W: 660, H: 400,
    params: [
      { k: 'role', label: 'Grant', type: 'select', v: 'fde', opts: Object.entries(PRESET).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own grant']]) },
      { k: 'tables', label: 'Tables granted (patients, visits, billing)', type: 'text', v: PRESET.fde[1] },
      { k: 'hide', label: 'Columns not granted', type: 'text', v: PRESET.fde[2] },
      { k: 'region', label: 'Row filter', type: 'select', v: 'north', opts: [['all', 'All rows'], ['north', 'region = north'], ['south', 'region = south']] },
      { k: 'write', label: 'Role may write', type: 'check', v: false },
      { k: 'cap', label: 'Row cap per query', min: 50, max: 10000, step: 50, v: 1000 },
      { k: 'q', label: 'Your own query (step 6)', type: 'text', v: 'SELECT ward, day FROM visits' }
    ],
    change(z, k) {
      if (k === 'role' && PRESET[z.p.role]) { const t = PRESET[z.p.role]; z.set({ tables: t[1], hide: t[2], region: t[3], write: t[4], cap: Math.min(10000, t[5]) }); }
      else if (k !== 'role' && k !== 'q' && z.p.role !== 'mine') z.set({ role: 'mine' });
    },
    tips: [
      { t: 'Play the FDE pilot role. It reads what the first test needs and nothing more.', set: { role: 'fde', tables: PRESET.fde[1], hide: PRESET.fde[2], region: 'north', write: false, cap: 1000 }, play: true },
      { t: 'Try the too broad role. Every query passes, including the UPDATE.', set: { role: 'admin', tables: PRESET.admin[1], hide: '', region: 'all', write: true, cap: 10000 }, play: true },
      { t: 'Try the agent role with your own query SELECT * FROM visits. The cap stops a large result.', set: { role: 'agent', tables: 'visits', hide: 'name, nhs_no', region: 'north', write: false, cap: 100, q: 'SELECT * FROM visits' }, play: true }
    ],
    code: {
      python: `def run_as(grant, q):
@w     if q.write and not grant.write:
        return "DENIED: read only"
@t     if q.table not in grant.tables:
        return "DENIED: no grant on " + q.table
@c     if set(q.columns) & grant.hidden:
        return "DENIED: column not granted"
@r     rows = count_rows(q.table, grant.row_filter)
@k     if rows > grant.cap:
        return f"CAPPED: {grant.cap} of {rows} rows"
@a     return f"ALLOWED: {rows} rows"`,
      typescript: `function runAs(grant: Grant, q: Query): string {
@w   if (q.write && !grant.write) return "DENIED: read only";
@t   if (!grant.tables.includes(q.table)) return "DENIED: no grant on " + q.table;
@c   if (q.columns.some((c) => grant.hidden.includes(c))) return "DENIED: column not granted";
@r   const rows = countRows(q.table, grant.rowFilter);
@k   if (rows > grant.cap) return \`CAPPED: \${grant.cap} of \${rows} rows\`;
@a   return \`ALLOWED: \${rows} rows\`;
}`
    },
    frames(p) {
      const split = v => String(v).toLowerCase().split(/[\s,;]+/).map(x => x.trim()).filter(Boolean);
      const tables = split(p.tables);
      tables.forEach(t => { if (!TABLES[t]) throw new Error(`Grant only the tables patients, visits or billing. ${t} is not one of them.`); });
      const hide = split(p.hide);
      const g = { tables, hide, region: p.region, write: !!p.write, cap: Math.round(p.cap) };
      if (!FDZ.words(p.q).length) throw new Error('Type your own query for step 6, for example SELECT ward FROM visits.');
      const qs = FIXED.concat([p.q]).map(parse);
      const res = qs.map(q => judge(g, q));
      const fr = [{ ph: 0, say: `The grant: tables <b>${tables.join(', ') || 'none'}</b>, columns not granted <b>${hide.join(', ') || 'none'}</b>, rows <b>${p.region === 'all' ? 'all' : 'region = ' + p.region}</b>, ${g.write ? '<b>writes allowed</b>' : 'read only'}, at most <b>${g.cap.toLocaleString('en')}</b> rows per query.`, calc: `grant = ${tables.length} tables, cap ${g.cap}` }];
      let ok = 0, writes = 0;
      res.forEach((r, i) => {
        if (r.st !== 'DENIED') ok++;
        if (qs[i].write && r.st === 'ALLOWED') writes++;
        const lines = { w: ['w'], t: ['w', 't'], c: ['w', 't', 'c'], k: ['r', 'k'], a: qs[i].write ? ['w', 't', 'a'] : ['r', 'k', 'a'] }[r.key];
        fr.push({ ph: i + 1, say: `${i === 5 ? 'Your query' : 'Query ' + (i + 1)}: <code>${FDZ.esc(qs[i].text)}</code>. <b>${r.st}</b>: ${FDZ.esc(r.why)}.`, calc: `Q${i + 1} ${r.st.toLowerCase()}`, line: lines });
      });
      fr.push({ ph: 7, say: `Done. ${ok} of 6 queries ran${writes ? ', and a write got through. A pilot role should be read only' : ''}. Every query, allowed or not, goes into the access log under your own name.`, calc: `allowed or capped = ${ok} of 6` });
      fr.forEach(f => { f.g = g; f.qs = qs; f.res = res; f.ok = ok; f.n = 6; f.writes = writes; });
      return fr;
    },
    paint(z, f) {
      const c = z.col, g = f.g;
      const gb = FDZ.node(z, 14, 14, 200, 304, 'The grant', '', { on: f.ph === 0, col: 'accent' });
      const rowsG = [['Tables', g.tables.join(', ') || 'none'], ['Not granted', g.hide.join(', ') || 'none'], ['Rows', g.region === 'all' ? 'all rows' : 'region = ' + g.region], ['Writes', g.write ? 'allowed' : 'read only'], ['Row cap', g.cap.toLocaleString('en')]];
      rowsG.forEach(([k, v], i) => {
        D.text(z.g, k, gb.x + 10, gb.y + 50 + i * 52, { s: 11, b: true, c: c.ink2 });
        FDE5.box(z, v, gb.x + 10, gb.y + 54 + i * 52, gb.w - 20, 32, { s: 12.5, b: true, c: k === 'Writes' && g.write ? c.red : c.ink });
      });
      const X = 228, Wq = z.W - X - 14, H = 46;
      f.qs.forEach((q, i) => {
        const y = 14 + i * 51;
        if (f.ph < i + 1) { MLZ.rr(z.g, X, y, Wq, H, 8, { fill: c.surf, stroke: c.line, w: 1, dash: [5, 4] }); D.text(z.g, FDE5.clip(z.g, (i === 5 ? 'Your query: ' : '') + q.text, Wq - 20, { s: 11.5, mono: true }), X + 10, y + 27, { s: 11.5, mono: true, c: c.ink2 }); return; }
        const r = f.res[i], now = f.ph === i + 1;
        MLZ.rr(z.g, X, y, Wq, H, 8, { fill: FDZ.tint(z, COL[r.st], now ? 0.28 : 0.13), stroke: now ? FDZ.col(z, COL[r.st]) : c.line, w: now ? 2.2 : 1 });
        const pw = FDZ.pill(z, X + Wq - 92, y + 6, r.st, FDZ.col(z, COL[r.st]), { s: 10.5 });
        D.text(z.g, FDE5.clip(z.g, q.text, Wq - 112, { s: 11.5, mono: true }), X + 10, y + 19, { s: 11.5, mono: true, c: c.ink });
        D.text(z.g, FDE5.clip(z.g, r.why, Wq - 20, { s: 11 }), X + 10, y + 37, { s: 11, c: c.ink2 });
        void pw;
      });
      if (f.ph >= 7) FDZ.banner(z, `${f.ok} of 6 ran${f.writes ? ', a write got through' : ', no writes'}`, !f.writes);
    }
  });
})();

/* =====================================================================================================
   4.5  Mask a copy: pick a method per column, see the rows change, then check that joins still work
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const ROWS = [
    { nhs: '900 000 0001', name: 'Ana Silva', email: 'ana@example.com', dob: '1990-04-12', post: 'AB1 2CD' },
    { nhs: '900 000 0002', name: 'Ben Okafor', email: 'ben@example.com', dob: '1966-11-30', post: 'AB3 9ZZ' },
    { nhs: '900 000 0003', name: 'Cleo Park', email: 'cleo@example.com', dob: '1953-02-01', post: 'AB1 7QX' }
  ];
  const VISITS = [['900 000 0001', 'cardiology'], ['900 000 0003', 'x-ray'], ['900 000 0001', 'dermatology']];
  const COLS = [['nhs', 'nhs_no'], ['name', 'name'], ['email', 'email'], ['dob', 'birth date'], ['post', 'postcode']];
  const METHODS = {
    keep: 'Keep as it is', drop: 'Drop the column', redact: 'Redact to stars', partial: 'Partial mask',
    token: 'Keyed token (HMAC)', random: 'Random token per row', gen: 'Generalise'
  };
  const PRESET = {
    dev: ['Copy for the dev team', { nhs: 'token', name: 'drop', email: 'partial', dob: 'gen', post: 'gen' }],
    weak: ['A weak copy that looks safe', { nhs: 'random', name: 'redact', email: 'keep', dob: 'keep', post: 'keep' }],
    raw: ['No masking at all', { nhs: 'keep', name: 'keep', email: 'keep', dob: 'keep', post: 'keep' }]
  };
  /* a short keyed hash for the picture (FNV-1a over key and value). The real code uses HMAC-SHA256. */
  function hash(key, v) {
    let h = 0x811c9dc5;
    const s = key + '|' + v;
    for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; }
    return h.toString(16).padStart(8, '0');
  }
  function apply(col, m, v, key, i) {
    if (m === 'keep') return v;
    if (m === 'drop') return '';
    if (m === 'redact') return '*****';
    if (m === 'token') return 'tok_' + hash(key, v).slice(0, 6);
    if (m === 'random') return 'rnd_' + hash('row' + i + col + Math.floor(i * 7.3), v + i).slice(0, 6);
    if (m === 'partial') return col === 'email' ? v[0] + '***@' + v.split('@')[1] : v.slice(0, 2) + '***';
    if (m === 'gen') return col === 'dob' ? v.slice(0, 4) : col === 'post' ? v.split(' ')[0] : col === 'nhs' ? v.slice(0, 3) + ' xxx xxxx' : v.split(' ')[0][0] + '.';
    return v;
  }
  const opts = Object.entries(METHODS);
  CW.trace('fdaccmask', {
    title: 'Mask a copy and check the joins',
    sub: 'Pick a method for each column of a made up patients table. Each step masks one column and shows three rows before and after. The last steps check whether visits still join to patients and whether people can still be singled out.',
    ask: 'The dev team needs realistic patient data to build a dashboard. What can you change so they can still count visits per patient, but cannot tell who anyone is?',
    rule: 'KEYED TOKENS KEEP JOINS \u00b7 GENERALISE QUASI IDENTIFIERS \u00b7 DROP WHAT YOU DO NOT NEED',
    take: f => { const l = f[f.length - 1]; return l.joins && !l.quasi && !l.direct ? 'This copy keeps the joins and hides who people are. It is pseudonymised, so it is still personal data and still needs the agreed controls.' : 'This copy fails a check. Fix the column that leaks or breaks the join before the copy leaves production.'; },
    W: 660, H: 410,
    params: [
      { k: 'pick', label: 'Example', type: 'select', v: 'dev', opts: Object.entries(PRESET).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own choices']]) },
      ...COLS.map(([k, lab]) => ({ k: 'm_' + k, label: lab, type: 'select', v: PRESET.dev[1][k], opts })),
      { k: 'key', label: 'Secret key for tokens (kept by the customer)', type: 'text', v: 'hospital-pilot-key' }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) { const m = PRESET[z.p.pick][1]; const s = {}; COLS.forEach(([c]) => { s['m_' + c] = m[c]; }); z.set(s); }
      else if (k.startsWith('m_') && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the dev copy. Tokens keep the join and generalised dates and postcodes hide people.', set: { pick: 'dev', m_nhs: 'token', m_name: 'drop', m_email: 'partial', m_dob: 'gen', m_post: 'gen' }, play: true },
      { t: 'Play the weak copy. Names are hidden, but a random token breaks the join and the email still names people.', set: { pick: 'weak', m_nhs: 'random', m_name: 'redact', m_email: 'keep', m_dob: 'keep', m_post: 'keep' }, play: true },
      { t: 'Change only the key and play again. Every token changes, so tokens from two projects cannot be linked.', set: { pick: 'dev', m_nhs: 'token', m_name: 'drop', m_email: 'partial', m_dob: 'gen', m_post: 'gen', key: 'another-project-key' }, play: true }
    ],
    code: {
      python: `def token(value, key):
@t     return "tok_" + hmac.new(key, value.encode(), "sha256").hexdigest()[:12]

def mask_row(row, methods, key):
    out = {}
    for col, method in methods.items():
@d         if method == "drop": continue
@m         out[col] = apply(method, row[col], key)
    return out

@j joins = [v for v in visits if token(v["nhs_no"], key) in patient_tokens]
@q quasi = birth_date_kept and postcode_kept`,
      typescript: `function token(value: string, key: string): string {
@t   return "tok_" + hmacSha256(key, value).slice(0, 12);
}
function maskRow(row: Row, methods: Methods, key: string): Row {
  const out: Row = {};
  for (const [col, method] of Object.entries(methods)) {
@d     if (method === "drop") continue;
@m     out[col] = apply(method, row[col], key);
  }
  return out;
}
@j const joins = visits.filter((v) => patientTokens.has(token(v.nhsNo, key)));
@q const quasi = birthDateKept && postcodeKept;`
    },
    frames(p) {
      const key = String(p.key).trim();
      const ms = {};
      COLS.forEach(([c]) => { ms[c] = p['m_' + c]; });
      if ((ms.nhs === 'token') && !key) throw new Error('A keyed token needs a secret key. Type any key.');
      const masked = ROWS.map((r, i) => { const o = {}; COLS.forEach(([c]) => { o[c] = apply(c, ms[c], r[c], key, i); }); return o; });
      const fr = [{ ph: 0, say: 'Three made up patients, as they sit in production. Each column is either a direct identifier (nhs_no, name, email) or a quasi identifier (birth date, postcode) that can single a person out when combined.' }];
      COLS.forEach(([c, lab], i) => {
        const m = ms[c];
        const why = {
          keep: 'kept as it is. Fine for harmless fields, a leak for identifiers',
          drop: 'dropped. The safest choice when the build does not need it',
          redact: 'redacted. Nothing useful is left, and it cannot join',
          partial: 'partly masked. Readable for support, hard to use for lookups',
          token: 'replaced by a keyed token. The same value always gives the same token, so it still joins',
          random: 'replaced by a random token per row. Looks safe, but the same patient now has different tokens',
          gen: 'generalised to a rougher value'
        }[m];
        fr.push({ ph: i + 1, col: c, say: `Column <b>${lab}</b>: ${METHODS[m].toLowerCase()}, ${why}.`, calc: `${lab}: ${m}`, line: m === 'drop' ? 'd' : m === 'token' ? ['t', 'm'] : 'm' });
      });
      const joinable = ms.nhs === 'keep' || ms.nhs === 'token';
      const joined = joinable ? VISITS.length : 0;
      fr.push({ ph: 6, say: joinable ? `Join check: the visits table is masked the same way, so all ${VISITS.length} visits still find their patient. Counting visits per patient still works.` : `Join check: the visits table cannot be matched. ${ms.nhs === 'random' ? 'A random token gives the same patient a different token in each table' : 'The NHS number is gone'}, so 0 of ${VISITS.length} visits join.`, calc: `visits that join = ${joined} of ${VISITS.length}`, line: 'j' });
      const direct = COLS.slice(0, 3).filter(([c]) => ms[c] === 'keep').map(([, l]) => l);
      const quasi = ms.dob === 'keep' && ms.post === 'keep';
      fr.push({ ph: 7, say: `Identity check: ${direct.length ? `direct identifiers left in clear: <b>${direct.join(', ')}</b>. ` : 'no direct identifier is left in clear. '}${quasi ? 'A full birth date with a postcode can still point to one person.' : 'Birth date and postcode are not both kept in full.'}`, calc: `direct left = ${direct.length}, quasi pair = ${quasi ? 'yes' : 'no'}`, line: 'q' });
      fr.forEach(f => { f.ms = ms; f.masked = masked; f.joinable = joinable; f.joined = joined; f.direct = direct.length; f.quasi = quasi; f.joins = joinable; f.key = key; });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      const X = 14, CW_ = (z.W - 28 - 4 * 4) / 5, gap = 4;
      D.text(z.g, 'Production (before)', X, 18, { s: 12, b: true, c: c.ink2 });
      COLS.forEach(([k, lab], j) => {
        const x = X + j * (CW_ + gap);
        FDE5.cell(z, x, 26, CW_, 22, lab, { b: true, fill: c.bg, s: 11 });
        ROWS.forEach((r, i) => FDE5.cell(z, x, 50 + i * 24, CW_, 22, r[k], { s: 10.5, mono: true }));
      });
      D.text(z.g, 'Masked copy (after)', X, 146, { s: 12, b: true, c: c.ink2 });
      COLS.forEach(([k, lab], j) => {
        const x = X + j * (CW_ + gap), done = f.ph >= j + 1, now = f.ph === j + 1, m = f.ms[k];
        FDE5.cell(z, x, 154, CW_, 22, done ? METHODS[m] : lab, { b: true, s: 10, fill: done ? FDZ.tint(z, m === 'keep' ? 'orange' : m === 'random' || m === 'redact' ? 'purple' : 'green', 0.3) : c.bg, stroke: now ? FDZ.col(z, 'accent') : c.line, lw: now ? 2 : 1 });
        f.masked.forEach((r, i) => {
          if (!done) { FDE5.cell(z, x, 178 + i * 24, CW_, 22, '', { dash: [4, 3] }); return; }
          const v = m === 'drop' ? 'dropped' : r[k];
          FDE5.cell(z, x, 178 + i * 24, CW_, 22, v, { s: 10.5, mono: m !== 'drop', c: m === 'drop' ? c.ink2 : m === 'keep' && j < 3 ? c.red : c.ink });
        });
      });
      if (f.ph >= 6) {
        const nb = FDZ.node(z, 14, 262, (z.W - 40) / 2, 92, 'Join check: visits to patients', `${f.joined} of ${VISITS.length} visits still join. ${f.joinable ? 'Counts per patient still work.' : 'Counts per patient are now impossible.'}`, { on: f.ph === 6, col: f.joinable ? 'green' : 'red', tag: f.joinable ? 'joins' : 'broken' });
        void nb;
      }
      if (f.ph >= 7) {
        const ok = !f.direct && !f.quasi;
        FDZ.node(z, 26 + (z.W - 40) / 2, 262, (z.W - 40) / 2, 92, 'Identity check', `${f.direct ? f.direct + ' direct identifier' + (f.direct > 1 ? 's' : '') + ' left in clear. ' : 'No direct identifier in clear. '}${f.quasi ? 'Full birth date and postcode together can single people out.' : 'Quasi identifiers are generalised.'}`, { on: true, col: ok ? 'green' : 'red', tag: ok ? 'pass' : 'leak' });
        const good = f.joinable && ok;
        FDZ.banner(z, good ? 'Safe to use as a dev copy, under the agreed controls' : 'Not safe yet: fix the failing check', good);
      }
    }
  });
})();

/* =====================================================================================================
   4.6  Page through a rate limited API: cursor or offset pages, 429 with Retry-After, a flaky 503 and backoff
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const PRESET = {
    polite: ['A polite client on a busy API', { n: 60, size: 10, style: 'cursor', limit: 4, obey: true, flaky: '3', insert: true }],
    offset: ['Offset pages while new orders arrive', { n: 60, size: 10, style: 'offset', limit: 6, obey: true, flaky: 'none', insert: true }],
    rude: ['A client that ignores Retry-After', { n: 40, size: 10, style: 'cursor', limit: 3, obey: false, flaky: 'none', insert: false }]
  };
  const WIN = 10, CALL = 0.5;
  function simulate(p) {
    const n = Math.round(p.n), size = Math.round(p.size), L = Math.round(p.limit);
    let items = [];
    for (let i = n; i >= 1; i--) items.push(i);              /* newest first, as most APIs sort */
    const rng = MLZ.rng(7), calls = {}, fails = {};
    if (p.flaky !== 'none') fails[+p.flaky] = 2;
    const got = [], log = [];
    let now = 0, page = 1, cursor = null, offset = 0, inserted = false, attempt = 0, done = false, guard = 0;
    while (!done && guard++ < 400) {
      const w = Math.floor(now / WIN);
      calls[w] = (calls[w] || 0) + 1;
      const t = now;
      now += CALL;
      const req = p.style === 'cursor' ? (cursor === null ? 'first page' : 'before id ' + cursor) : 'offset ' + offset;
      if (calls[w] > L) {
        const ra = (w + 1) * WIN - Math.floor(t);
        const wait = p.obey ? ra : CALL;
        log.push({ t, req, st: 429, wait, note: p.obey ? `Retry-After ${ra}s, so wait` : 'ignores Retry-After, tries again' });
        now += wait; continue;
      }
      if (fails[page]) {
        fails[page]--;
        const wait = Math.round(Math.min(8, 2 ** attempt) * rng() * 10) / 10;
        log.push({ t, req, st: 503, wait, note: `backoff ${Math.min(8, 2 ** attempt)}s with jitter` });
        attempt++; now += wait; continue;
      }
      attempt = 0;
      let rows;
      if (p.style === 'cursor') rows = items.filter(id => cursor === null || id < cursor).slice(0, size);
      else rows = items.slice(offset, offset + size);
      got.push(...rows);
      const dup = rows.filter((id, i) => got.indexOf(id) < got.length - rows.length + i).length;
      log.push({ t, req, st: 200, wait: 0, rows: rows.length, dup, note: `${rows.length} rows${dup ? `, ${dup} already seen` : ''}` });
      if (p.insert && !inserted && page === 2) { items = [n + 1].concat(items); inserted = true; }
      if (rows.length < size) done = true;
      else { page++; cursor = rows[rows.length - 1]; offset += size; }
    }
    const uniq = new Set(got).size;
    return { obey: p.obey, log, got: got.length, uniq, dups: got.length - uniq, end: now, n, size, L, newMissed: inserted && !got.includes(n + 1) };
  }
  const STC = { 200: 'green', 429: 'orange', 503: 'red' };
  CW.trace('fdintpage', {
    title: 'Page through a rate limited API',
    sub: 'Set the size of the data, the page size, the pagination style and the server\u2019s rate limit. Each step is one call: the trace shows the answer, the wait and what the client does next, on a fake clock.',
    ask: 'You need every order from a partner API that allows only a few calls every 10 seconds, sometimes fails with 503, and gets new orders while you read. How do you fetch them all, once each, without being blocked?',
    rule: '429: WAIT RETRY-AFTER \u00b7 5XX: BACK OFF WITH JITTER \u00b7 PAGE BY CURSOR, NOT OFFSET',
    take: f => { const l = f[f.length - 1]; return l.s.dups ? `Offset pages repeated ${l.s.dups} row${l.s.dups > 1 ? 's' : ''} when a new order arrived mid read. Cursor pages are stable, so dedupe by id and prefer cursors.` : l.s.obey ? `All ${l.s.uniq} rows arrived once each in ${l.s.end.toFixed(1)} seconds. Waiting for Retry-After costs nothing, because the server would refuse the calls anyway.` : `The rows arrived no sooner, but ${l.n429} calls were refused on the way. Hammering a server that has said no wastes its capacity and often gets the client blocked for longer.`; },
    W: 660, H: 400,
    params: [
      { k: 'pick', label: 'Example', type: 'select', v: 'polite', opts: Object.entries(PRESET).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own settings']]) },
      { k: 'n', label: 'Records on the server', min: 10, max: 120, step: 5, v: 60 },
      { k: 'size', label: 'Page size', min: 5, max: 30, step: 5, v: 10 },
      { k: 'style', label: 'Pagination', type: 'select', v: 'cursor', opts: [['cursor', 'Cursor (before this id)'], ['offset', 'Offset and limit']] },
      { k: 'limit', label: 'Calls allowed per 10 seconds', min: 1, max: 10, v: 4 },
      { k: 'obey', label: 'Client waits for Retry-After', type: 'check', v: true },
      { k: 'flaky', label: 'A page that fails twice with 503', type: 'select', v: '3', opts: [['none', 'None'], ['2', 'Page 2'], ['3', 'Page 3'], ['5', 'Page 5']] },
      { k: 'insert', label: 'A new order arrives after page 2', type: 'check', v: true }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) z.set(Object.assign({}, PRESET[z.p.pick][1]));
      else if (k !== 'pick' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the polite client. It waits when told and backs off on the flaky page.', set: Object.assign({ pick: 'polite' }, PRESET.polite[1]), play: true },
      { t: 'Play offset pages while a new order arrives. One row comes back twice.', set: Object.assign({ pick: 'offset' }, PRESET.offset[1]), play: true },
      { t: 'Play the rude client. It ignores Retry-After and burns many refused calls.', set: Object.assign({ pick: 'rude' }, PRESET.rude[1]), play: true }
    ],
    code: {
      python: `while True:
@call     status, headers, body = api.get(cursor, size)
@r429     if status == 429:
        wait(int(headers["Retry-After"])); continue
@r5xx     if status >= 500:
        wait(min(cap, 2 ** attempt) * random.random()); attempt += 1; continue
@ok     rows += body["data"]; attempt = 0
@next     if len(body["data"]) < size: break
    cursor = body["data"][-1]["id"]`,
      typescript: `while (true) {
@call   const r = api.get(cursor, size);
@r429   if (r.status === 429) { wait(r.retryAfter); continue; }
@r5xx   if (r.status >= 500) { wait(Math.min(cap, 2 ** attempt) * Math.random()); attempt++; continue; }
@ok   rows.push(...r.data); attempt = 0;
@next   if (r.data.length < size) break;
  cursor = r.data[r.data.length - 1].id;
}`
    },
    frames(p) {
      if (p.size > p.n) throw new Error('Make the page size smaller than the number of records.');
      const s = simulate(p);
      const fr = [{ ph: 0, k: -1, say: `The server holds <b>${s.n}</b> orders, newest first, and allows <b>${s.L}</b> call${s.L > 1 ? 's' : ''} per 10 seconds. The client asks for pages of ${s.size} using ${p.style === 'cursor' ? 'a cursor (the last id it saw)' : 'an offset'}. Each call takes half a second.` }];
      s.log.forEach((e, i) => {
        const line = e.st === 429 ? ['call', 'r429'] : e.st === 503 ? ['call', 'r5xx'] : ['call', 'ok', 'next'];
        const say = e.st === 200 ? `At ${e.t.toFixed(1)}s, <b>${e.req}</b>: 200 with ${e.note}.` : e.st === 429 ? `At ${e.t.toFixed(1)}s, <b>${e.req}</b>: 429 too many requests. The client ${e.note}${p.obey ? ` ${e.wait}s` : ''}.` : `At ${e.t.toFixed(1)}s, <b>${e.req}</b>: 503, the server failed. Wait ${e.wait}s (${e.note}).`;
        fr.push({ ph: 1, k: i, say, calc: `t=${e.t.toFixed(1)} ${e.st}${e.wait ? ' wait ' + e.wait : ''}`, line });
      });
      const n429 = s.log.filter(e => e.st === 429).length, n503 = s.log.filter(e => e.st === 503).length;
      fr.push({ ph: 2, k: s.log.length - 1, say: `Done after ${s.log.length} calls and ${s.end.toFixed(1)} seconds: ${s.got} rows received, ${s.uniq} unique${s.dups ? `, <b>${s.dups} repeated</b> because the new order shifted every later offset` : ''}. ${n429} refused with 429, ${n503} failed with 503.${s.newMissed ? ' The new order itself is picked up by the next sync.' : ''}`, calc: `unique = ${s.uniq}, repeats = ${s.dups}` });
      fr.forEach(f => { f.s = s; f.n429 = n429; f.n503 = n503; });
      return fr;
    },
    paint(z, f) {
      const c = z.col, s = f.s;
      const X0 = 20, Wt = z.W - 40, T = Math.max(WIN, Math.ceil(s.end / WIN) * WIN);
      const X = t => X0 + t / T * Wt;
      D.text(z.g, 'Fake clock, seconds', X0, 16, { s: 11, b: true, c: c.ink2 });
      MLZ.rr(z.g, X0, 24, Wt, 30, 6, { fill: c.bg, stroke: c.line, w: 1 });
      for (let t = 0; t <= T; t += WIN) {
        D.line(z.g, X(t), 22, X(t), 58, c.line, 1, [3, 3]);
        if (T / WIN <= 14 || t % 20 === 0) D.text(z.g, String(t), X(t), 70, { a: 'center', s: 10, c: c.ink2 });
      }
      s.log.slice(0, f.k + 1).forEach((e, i) => {
        const x = X(e.t), now = i === f.k && f.ph === 1;
        MLZ.rr(z.g, x - 2, now ? 26 : 30, 4, now ? 26 : 18, 2, { fill: FDZ.col(z, STC[e.st]) });
        if (e.wait && e.st !== 200) D.line(z.g, X(e.t + CALL), 39, X(e.t + CALL + e.wait), 39, FDZ.col(z, STC[e.st]), 1.4, [2, 2]);
      });
      const LX = 14, LW = 396, RH = 36;
      D.text(z.g, 'Call log (latest calls)', LX, 92, { s: 11.5, b: true, c: c.ink2 });
      const first = Math.max(0, f.k - 5);
      s.log.slice(first, f.k + 1).forEach((e, j) => {
        const y = 100 + j * (RH + 4), now = first + j === f.k && f.ph === 1;
        MLZ.rr(z.g, LX, y, LW, RH, 7, { fill: FDZ.tint(z, STC[e.st], now ? 0.3 : 0.12), stroke: now ? FDZ.col(z, STC[e.st]) : c.line, w: now ? 2 : 1 });
        FDZ.pill(z, LX + 8, y + 9, String(e.st), FDZ.col(z, STC[e.st]), { s: 10.5 });
        D.text(z.g, FDE5.clip(z.g, `${e.t.toFixed(1)}s  ${e.req}`, 150, { s: 11, mono: true }), LX + 52, y + 22, { s: 11, mono: true, c: c.ink });
        D.text(z.g, FDE5.clip(z.g, e.note, LW - 220, { s: 11 }), LX + 212, y + 22, { s: 11, c: c.ink2 });
      });
      if (f.k < 0) FDZ.node(z, LX, 100, LW, 60, 'No calls yet', 'Press Step to make the first call.', { dim: true, dash: [5, 4] });
      const done = s.log.slice(0, f.k + 1);
      const rows = done.reduce((a, e) => a + (e.rows || 0), 0), dups = done.reduce((a, e) => a + (e.dup || 0), 0);
      const RX = 424, RW = z.W - RX - 14;
      FDZ.node(z, RX, 84, RW, 236, 'So far', '', { on: f.ph === 2, col: f.ph === 2 ? (dups ? 'orange' : 'green') : undefined });
      FDZ.meter(z, RX + 6, 116, RW - 12, 'Rows', rows, s.n + 1, { lw: 64, col: 'green' });
      FDZ.meter(z, RX + 6, 144, RW - 12, 'Repeats', dups, Math.max(3, dups), { lw: 64, col: 'orange' });
      FDZ.meter(z, RX + 6, 172, RW - 12, '429s', done.filter(e => e.st === 429).length, Math.max(5, f.n429), { lw: 64, col: 'orange' });
      FDZ.meter(z, RX + 6, 200, RW - 12, '503s', done.filter(e => e.st === 503).length, Math.max(2, f.n503), { lw: 64, col: 'red' });
      const tnow = f.k >= 0 ? done[done.length - 1].t + CALL + (done[done.length - 1].wait || 0) : 0;
      D.text(z.g, `Clock: ${tnow.toFixed(1)} s`, RX + 10, 248, { s: 12, b: true, c: c.ink });
      D.text(z.g, `Calls: ${done.length}`, RX + 10, 270, { s: 12, b: true, c: c.ink });
      if (f.ph === 2) FDZ.banner(z, s.dups ? `${s.uniq} unique rows, ${s.dups} repeated: dedupe by id or use a cursor` : `${s.uniq} rows, each once, in ${s.end.toFixed(1)} s`, !s.dups);
    }
  });
})();

/* =====================================================================================================
   4.6  Receive a webhook: HMAC signature, timestamp tolerance, event id store, version order, then process
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  /* real HMAC-SHA256 on top of the SHA-256 in assets/cywidgets.js, so the hex matches Python's hmac module */
  function hmac(key, msg) {
    let k = CYZ.utf8(key);
    if (k.length > 64) k = CYZ.sha256(k);
    while (k.length < 64) k = k.concat([0]);
    const inner = CYZ.sha256(k.map(b => b ^ 0x36).concat(CYZ.utf8(msg)));
    return CYZ.sha256(k.map(b => b ^ 0x5c).concat(inner)).map(b => b.toString(16).padStart(2, '0')).join('');
  }
  const PRESET = {
    good: ['A fresh, genuine event', { tamper: false, age: 1, seen: false, held: 1, version: 2 }],
    dup: ['The same event delivered twice', { tamper: false, age: 1, seen: true, held: 2, version: 2 }],
    tamper: ['The amount was changed on the way', { tamper: true, age: 1, seen: false, held: 1, version: 2 }],
    old: ['A copied event sent again 12 minutes later', { tamper: false, age: 12, seen: false, held: 1, version: 2 }],
    ooo: ['An older event arriving after a newer one', { tamper: false, age: 1, seen: false, held: 3, version: 2 }]
  };
  const TOL = 5;
  CW.trace('fdintwebhook', {
    title: 'Receive a webhook safely',
    sub: 'Edit the event and the delivery, or pick a case. The sender signs the timestamp and body with a shared secret. Each step is one check at your receiver, in the order a real receiver runs them, and the first failing check decides the answer.',
    ask: 'Your endpoint gets a message that says order A1 is paid, 120 dollars. How do you know it came from the payment provider, was not changed, is not an old copy, and has not already been handled?',
    rule: 'SIGNATURE \u2192 TIMESTAMP \u2192 EVENT ID \u2192 VERSION \u2192 STORE, ANSWER 2XX, PROCESS FROM A QUEUE',
    take: f => f[f.length - 1].take,
    W: 660, H: 400,
    params: [
      { k: 'pick', label: 'Case', type: 'select', v: 'good', opts: Object.entries(PRESET).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own case']]) },
      { k: 'eid', label: 'Event id', type: 'text', v: 'evt_1001' },
      { k: 'status', label: 'Order status in the event', type: 'select', v: 'paid', opts: [['created', 'created'], ['paid', 'paid'], ['shipped', 'shipped']] },
      { k: 'amount', label: 'Amount', min: 0, max: 500, step: 10, v: 120 },
      { k: 'version', label: 'Event version', min: 1, max: 5, v: 2 },
      { k: 'secret', label: 'Shared secret', type: 'text', v: 'whsec_demo_secret' },
      { k: 'tamper', label: 'Someone changes the amount on the way', type: 'check', v: false },
      { k: 'age', label: 'Minutes since it was signed', min: 0, max: 20, v: 1 },
      { k: 'seen', label: 'This event id was handled before', type: 'check', v: false },
      { k: 'held', label: 'Version we already hold for order A1', min: 0, max: 5, v: 1 }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) z.set(Object.assign({}, PRESET[z.p.pick][1]));
      else if (['tamper', 'age', 'seen', 'held', 'version'].includes(k) && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the genuine event. Every check passes and the order moves on.', set: Object.assign({ pick: 'good' }, PRESET.good[1]), play: true },
      { t: 'Play the tampered event. The signature no longer matches the body.', set: Object.assign({ pick: 'tamper' }, PRESET.tamper[1]), play: true },
      { t: 'Play the older event after a newer one. It is acknowledged but not applied.', set: Object.assign({ pick: 'ooo' }, PRESET.ooo[1]), play: true }
    ],
    code: {
      python: `def receive(t, sig, body, now):
@sig     if not hmac.compare_digest(sign(secret, f"{t}.{body}"), sig):
        return 401, "bad signature"
@age     if now - t > TOLERANCE:
        return 400, "too old, possible replay"
@seen     if not remember(event["id"]):
        return 200, "duplicate, already handled"
@ver     if held_version(event["order"]) >= event["version"]:
        return 200, "older than what we hold, ignored"
@ok     queue.put(event)
    return 200, "accepted"`,
      typescript: `function receive(t: number, sig: string, body: string, now: number): [number, string] {
@sig   if (!timingSafeEqual(sign(secret, \`\${t}.\${body}\`), sig)) return [401, "bad signature"];
@age   if (now - t > TOLERANCE) return [400, "too old, possible replay"];
@seen   if (!remember(event.id)) return [200, "duplicate, already handled"];
@ver   if (heldVersion(event.order) >= event.version) return [200, "older than what we hold, ignored"];
@ok   queue.push(event);
  return [200, "accepted"];
}`
    },
    frames(p) {
      if (!String(p.secret).trim()) throw new Error('Type a shared secret. Without one nothing can be signed.');
      if (!/^[A-Za-z0-9_-]{1,40}$/.test(String(p.eid).trim())) throw new Error('Use an event id of letters, digits, _ or -, such as evt_1001.');
      const T0 = 1800000000, t = T0, now = T0 + p.age * 60;
      const ev = { id: String(p.eid).trim(), order: 'A1', status: p.status, version: p.version, amount: p.amount };
      const body = JSON.stringify(ev);
      const sent = hmac(p.secret, `${t}.${body}`);
      const recvEv = Object.assign({}, ev, { amount: p.tamper ? p.amount + 900 : p.amount });
      const recvBody = JSON.stringify(recvEv);
      const mine = hmac(p.secret, `${t}.${recvBody}`);
      const fr = [{ ph: 0, say: `The provider builds the event for order A1: status <b>${ev.status}</b>, version ${ev.version}, amount ${ev.amount}. It will be sent to your endpoint over HTTPS.` }];
      fr.push({ ph: 1, say: `The sender signs the text <code>timestamp.body</code> with HMAC-SHA256 and the shared secret, and sends the signature in a header.`, calc: `sig = ${sent.slice(0, 16)}\u2026` });
      fr.push({ ph: 2, say: p.tamper ? `On the way, someone changes the amount from ${p.amount} to <b>${recvEv.amount}</b>. The signature header is left as it was.` : `The event travels to your receiver unchanged.`, calc: `received amount = ${recvEv.amount}` });
      let res = null;
      const ok1 = mine === sent;
      fr.push({ ph: 3, chk: 0, pass: ok1, say: ok1 ? `Check 1, signature: your receiver signs the raw body it got with the same secret. <b>${mine.slice(0, 16)}\u2026 matches</b>, so the event is genuine and unchanged.` : `Check 1, signature: your receiver signs the raw body it got and gets <b>${mine.slice(0, 16)}\u2026</b>, which does not match the header. Reject with 401 and process nothing.`, calc: `${mine.slice(0, 12)}\u2026 ${ok1 ? '=' : '\u2260'} ${sent.slice(0, 12)}\u2026`, line: 'sig' });
      if (!ok1) res = [401, 'Rejected: the signature does not match', 'A signature check on the raw body stops forged and changed events before any other work. Never process an event that fails it.'];
      if (!res) {
        const ok2 = p.age <= TOL;
        fr.push({ ph: 4, chk: 1, pass: ok2, say: ok2 ? `Check 2, timestamp: signed ${p.age} minute${p.age === 1 ? '' : 's'} ago, inside the ${TOL} minute tolerance.` : `Check 2, timestamp: signed <b>${p.age} minutes ago</b>, more than the ${TOL} minute tolerance. The signature is real but this may be an old copy sent again. Reject with 400.`, calc: `age ${p.age} min ${ok2 ? '\u2264' : '>'} ${TOL}`, line: 'age' });
        if (!ok2) res = [400, 'Rejected: too old, a possible replay', 'The timestamp is inside the signature, so a copied event cannot be made to look new. A short tolerance window blocks replays.'];
      }
      if (!res) {
        const ok3 = !p.seen;
        fr.push({ ph: 5, chk: 2, pass: ok3, say: ok3 ? `Check 3, event id: <b>${FDZ.esc(ev.id)}</b> is new. Store it, so a second delivery is spotted.` : `Check 3, event id: <b>${FDZ.esc(ev.id)}</b> is already in the store. Delivery is at least once, so this is a repeat. Answer 200 so the sender stops, and do nothing.`, calc: `${ev.id} ${ok3 ? 'new' : 'seen before'}`, line: 'seen' });
        if (!ok3) res = [200, 'Acknowledged: duplicate, already handled', 'Senders retry, so the same event can arrive twice. Keep the ids you have handled and answer 200 to repeats without doing the work again.'];
      }
      if (!res) {
        const ok4 = p.version > p.held;
        fr.push({ ph: 6, chk: 3, pass: ok4, say: ok4 ? `Check 4, version: this event is version ${p.version} and you hold version ${p.held}, so it is newer.` : `Check 4, version: this event is version ${p.version} but you already hold version <b>${p.held}</b>. It arrived out of order. Acknowledge it and do not apply it, or an old status overwrites a new one.`, calc: `version ${p.version} ${ok4 ? '>' : '\u2264'} held ${p.held}`, line: 'ver' });
        if (!ok4) res = [200, 'Acknowledged: older than what we hold, ignored', 'Events can arrive out of order. Apply only an event newer than the state you hold, and acknowledge the rest.'];
      }
      if (!res) {
        fr.push({ ph: 7, chk: 4, pass: true, say: `Every check passed. Put the event on a queue, answer <b>200</b> at once, and let a worker set order A1 to ${ev.status}. A worker that keeps failing parks the event in the dead letter queue.`, calc: 'queue.put(event), 200', line: 'ok' });
        res = [200, `Accepted: order A1 is now ${ev.status}`, 'Check the signature on raw bytes, reject old timestamps, drop repeats by id, ignore older versions, then answer fast and work from a queue.'];
      }
      fr.push({ ph: 8, say: `Your receiver answers <b>${res[0]}</b>. ${res[1]}.`, calc: `answer ${res[0]}` });
      fr.forEach(f => { f.ev = ev; f.recvEv = recvEv; f.sent = sent; f.mine = mine; f.res = res; f.take = res[2]; f.age = p.age; f.tamper = p.tamper; });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      const sb = FDZ.node(z, 14, 14, 200, 140, 'Provider sends', '', { on: f.ph <= 1, col: 'accent' });
      [['id', f.ev.id], ['order', 'A1'], ['status', f.ev.status], ['version', String(f.ev.version)], ['amount', String(f.ev.amount)]].forEach(([k, v], i) => {
        D.text(z.g, k, sb.x + 10, sb.y + 42 + i * 19, { s: 11, c: c.ink2 });
        D.text(z.g, FDE5.clip(z.g, v, 110, { s: 11.5, b: true, mono: true }), sb.x + 74, sb.y + 42 + i * 19, { s: 11.5, b: true, mono: true, c: c.ink });
      });
      if (f.ph >= 1) {
        FDZ.node(z, 14, 164, 200, 66, 'Signature header', '', { on: f.ph === 1, col: 'purple' });
        D.text(z.g, 't=1800000000', 24, 200, { s: 10.5, mono: true, c: c.ink2 });
        D.text(z.g, 'v1=' + f.sent.slice(0, 18) + '\u2026', 24, 218, { s: 10.5, mono: true, c: c.ink });
      }
      if (f.ph >= 2) {
        FDZ.link(z, { x: 14, y: 14, w: 200, h: 216 }, { x: 262, y: 14, w: 384, h: 216 }, 'POST', { col: f.tamper ? 'red' : 'ink2' });
        FDZ.node(z, 14, 240, 200, 70, 'Body received', `amount ${f.recvEv.amount}${f.tamper ? ', changed on the way' : ', unchanged'}`, { on: f.ph === 2, col: f.tamper ? 'red' : 'green' });
      }
      const CH = ['Signature matches the raw body', 'Timestamp inside 5 minutes', 'Event id not seen before', 'Version newer than held', 'Queue it, answer 200, process'];
      const RX = 262, RW = z.W - RX - 14;
      /* work out which checks ran and how each ended, from the result */
      const failAt = f.res[0] === 401 ? 0 : f.res[0] === 400 ? 1 : /duplicate/.test(f.res[1]) ? 2 : /older/.test(f.res[1]) ? 3 : -1;
      const ran = failAt < 0 ? 5 : failAt + 1;
      CH.forEach((t, i) => {
        const y = 14 + i * 60, shown = i < ran && f.ph >= 3 + i, now = f.ph === 3 + i;
        if (!shown) { FDZ.node(z, RX, y, RW, 50, `${i + 1}. ${t}`, i >= ran && f.ph >= 8 ? 'not reached' : 'waiting', { dim: true, dash: [5, 4] }); return; }
        const bad = i === failAt, soft = bad && f.res[0] === 200;
        const col = bad ? (soft ? 'orange' : 'red') : 'green';
        const body = i === 0 ? (bad ? `mine ${f.mine.slice(0, 14)}\u2026 differs` : `mine ${f.mine.slice(0, 14)}\u2026 matches`) : i === 1 ? `signed ${f.age} min ago` : i === 2 ? (bad ? `${f.ev.id} seen before` : `${f.ev.id} stored`) : i === 3 ? (bad ? 'out of order, not applied' : 'newer, apply it') : 'worker sets the status';
        FDZ.node(z, RX, y, RW, 50, `${i + 1}. ${t}`, body, { on: now, col, tag: bad ? (soft ? 'ack' : 'reject') : 'pass' });
      });
      if (f.ph >= 8) FDZ.banner(z, `${f.res[0]}  ${f.res[1]}`, f.res[0] === 200 && failAt < 0 ? true : f.res[0] === 200 ? undefined : false);
    }
  });
})();

/* =====================================================================================================
   4.7  Kafka by hand: keys pick partitions, a consumer group shares them, offsets commit, a consumer crashes
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const PRESET = {
    safe: ['Commit after the work, idempotent consumer', { keys: 'A1 B7 A1 E5 B7 A1 E5 D2', parts: 3, cons: 2, commit: 'after', crash: 3, idem: true }],
    dup: ['Commit after the work, no duplicate check', { keys: 'A1 B7 A1 E5 B7 A1 E5 D2', parts: 3, cons: 2, commit: 'after', crash: 3, idem: false }],
    loss: ['Commit before the work', { keys: 'A1 B7 A1 E5 B7 A1 E5 D2', parts: 3, cons: 2, commit: 'before', crash: 3, idem: true }],
    idle: ['More consumers than partitions', { keys: 'A1 B7 A1 E5 B7 A1', parts: 2, cons: 3, commit: 'after', crash: 0, idem: true }]
  };
  const hash = k => Array.from(k).reduce((a, ch) => a + ch.charCodeAt(0), 0);
  const assign = (parts, cons) => { const m = {}; cons.forEach(c => { m[c] = []; }); for (let p = 0; p < parts; p++) m[cons[p % cons.length]].push(p); return m; };
  CW.trace('fdpipekafka', {
    title: 'Kafka by hand: partitions, a consumer group and offsets',
    sub: 'Type the order keys of eight or so events, set the partitions and consumers, choose when offsets are committed and when a consumer crashes. Each step produces, assigns or handles one message.',
    ask: 'Claims events flow through Kafka into the warehouse. One loader crashes in the middle of its work. Does a claim get paid twice, get lost, or neither?',
    rule: 'SAME KEY \u2192 SAME PARTITION \u00b7 ONE CONSUMER PER PARTITION \u00b7 COMMIT AFTER THE WORK \u00b7 DEDUPE BY EVENT ID',
    take: f => { const l = f[f.length - 1]; return l.lost ? `${l.lost} event${l.lost > 1 ? 's were' : ' was'} lost: the offset was committed before the work was done. Commit after the work instead.` : l.dups ? `${l.dups} event ran twice: the crash came after the work and before the commit. Make the consumer idempotent with an event id store or an upsert.` : 'Every event was handled exactly once in effect: Kafka delivered at least once, and the idempotent consumer made the repeat harmless.'; },
    W: 660, H: 370,
    params: [
      { k: 'pick', label: 'Case', type: 'select', v: 'safe', opts: Object.entries(PRESET).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own case']]) },
      { k: 'keys', label: 'Order key of each event, in order (up to 10)', type: 'text', v: PRESET.safe[1].keys },
      { k: 'parts', label: 'Partitions', min: 1, max: 4, v: 3 },
      { k: 'cons', label: 'Consumers in the group', min: 1, max: 4, v: 2 },
      { k: 'commit', label: 'Commit the offset', type: 'select', v: 'after', opts: [['after', 'After the work (at least once)'], ['before', 'Before the work (at most once)']] },
      { k: 'crash', label: 'Consumer c1 crashes on its message number (0 = never)', min: 0, max: 8, v: 3 },
      { k: 'idem', label: 'Consumer skips event ids it has done', type: 'check', v: true }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) z.set(Object.assign({}, PRESET[z.p.pick][1]));
      else if (k !== 'pick' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play the safe case. c1 crashes, c2 takes over and skips the event already done.', set: Object.assign({ pick: 'safe' }, PRESET.safe[1]), play: true },
      { t: 'Play the case with no duplicate check. One claim is written twice.', set: Object.assign({ pick: 'dup' }, PRESET.dup[1]), play: true },
      { t: 'Play commit before the work. The crash loses an event for good.', set: Object.assign({ pick: 'loss' }, PRESET.loss[1]), play: true }
    ],
    code: {
      python: `@prod def produce(key, value):
    p = hash_key(key) % partitions
    topic[p].append(value)

@poll for msg in consumer.poll():
@before     if COMMIT_BEFORE: consumer.commit(msg)
@seen     if msg.event_id in done:
        continue
@work     write_to_warehouse(msg)
    done.add(msg.event_id)
@after     if not COMMIT_BEFORE: consumer.commit(msg)`,
      typescript: `@prod function produce(key: string, value: Event) {
  const p = hashKey(key) % partitions;
  topic[p].push(value);
}
@poll for (const msg of consumer.poll()) {
@before   if (COMMIT_BEFORE) consumer.commit(msg);
@seen   if (done.has(msg.eventId)) continue;
@work   writeToWarehouse(msg);
  done.add(msg.eventId);
@after   if (!COMMIT_BEFORE) consumer.commit(msg);
}`
    },
    frames(p) {
      const keys = String(p.keys).trim().split(/[\s,]+/).filter(Boolean);
      if (!keys.length) throw new Error('Type at least one order key, such as A1 B7 A1.');
      if (keys.length > 10) throw new Error('Use at most 10 keys, so the picture fits.');
      keys.forEach(k => { if (!/^[A-Za-z0-9]{1,4}$/.test(k)) throw new Error(`Keep each key short, letters and digits only, such as A1. ${k} is not.`); });
      const P = Math.round(p.parts), N = Math.round(p.cons);
      const topic = Array.from({ length: P }, () => []);
      const snap = st => JSON.parse(JSON.stringify(st));
      const st = { topic, committed: Array(P).fill(0), next: Array(P).fill(0), group: {}, effects: [], crashed: false, cur: null };
      const fr = [{ ph: 0, s: snap(st), say: `A topic with <b>${P}</b> partition${P > 1 ? 's' : ''}. Producers append events, and the key decides the partition: hash(key) modulo ${P}.` }];
      keys.forEach((k, i) => {
        const part = hash(k) % P;
        topic[part].push({ key: k, eid: 'e' + (i + 1), off: topic[part].length });
        st.cur = { p: part, o: topic[part].length - 1, kind: 'prod' };
        fr.push({ ph: 1, s: snap(st), say: `Produce event <b>e${i + 1}</b> for order <b>${FDZ.esc(k)}</b>: hash ${hash(k)} modulo ${P} is ${part}, so it goes to partition ${part} at offset ${topic[part].length - 1}.`, calc: `${k}: ${hash(k)} % ${P} = P${part}`, line: 'prod' });
      });
      let cons = Array.from({ length: N }, (_, i) => 'c' + (i + 1));
      st.group = assign(P, cons);
      st.cur = null;
      const idle = cons.filter(c => !st.group[c].length);
      fr.push({ ph: 2, s: snap(st), say: `The group of ${N} consumer${N > 1 ? 's' : ''} splits the partitions: ${cons.map(c => `${c} gets ${st.group[c].length ? st.group[c].map(x => 'P' + x).join(', ') : 'nothing'}`).join(', ')}.${idle.length ? ` <b>${idle.join(', ')} sit${idle.length > 1 ? '' : 's'} idle</b>, because a partition has only one owner in a group.` : ''}`, calc: `assign ${P} partitions to ${N}`, line: 'poll' });
      const done = new Set(), count = {};
      let handledC1 = 0, lost = 0, dups = 0, guard = 0;
      const nextFor = c => { for (const q of st.group[c]) if (st.next[q] < topic[q].length) return q; return -1; };
      while (guard++ < 60) {
        let any = false;
        for (const c of cons.slice()) {
          if (!st.group[c]) continue;
          const q = nextFor(c);
          if (q < 0) continue;
          any = true;
          const m = topic[q][st.next[q]];
          st.cur = { p: q, o: st.next[q], kind: 'cons', c };
          const crashNow = c === 'c1' && !st.crashed && p.crash > 0 && ++handledC1 === Math.round(p.crash);
          if (p.commit === 'before') st.committed[q] = st.next[q] + 1;
          if (crashNow && p.commit === 'before') {
            st.crashed = true; lost++;
            st.effects.push({ eid: m.eid, lost: true });
            fr.push({ ph: 3, s: snap(st), say: `<b>c1</b> commits offset ${st.next[q] + 1} on P${q} first, then <b>crashes</b> before writing <b>${m.eid}</b>. The group believes it is done.`, calc: `${m.eid}: committed, never written`, line: ['poll', 'before'] });
          } else if (p.idem && done.has(m.eid)) {
            st.committed[q] = st.next[q] + 1;
            fr.push({ ph: 3, s: snap(st), say: `<b>${c}</b> reads <b>${m.eid}</b> again from P${q} offset ${st.next[q]}. Its id is in the done store, so it is skipped and the offset is committed.`, calc: `${m.eid}: seen, skip`, line: ['poll', 'seen', 'after'] });
          } else {
            const again = done.has(m.eid);
            done.add(m.eid); count[m.eid] = (count[m.eid] || 0) + 1;
            if (again) dups++;
            st.effects.push({ eid: m.eid, dup: again });
            if (crashNow) {
              st.crashed = true;
              fr.push({ ph: 3, s: snap(st), say: `<b>c1</b> writes <b>${m.eid}</b> to the warehouse, then <b>crashes</b> before committing offset ${st.next[q] + 1} on P${q}. The group still thinks offset ${st.next[q]} is next.`, calc: `${m.eid}: written, not committed`, line: ['poll', 'work'] });
            } else {
              if (p.commit === 'after') st.committed[q] = st.next[q] + 1;
              fr.push({ ph: 3, s: snap(st), say: `<b>${c}</b> handles <b>${m.eid}</b> (order ${FDZ.esc(m.key)}) from P${q} offset ${st.next[q]}${again ? ', <b>a second time</b>, because nothing checked the event id' : ''}, then the offset ${p.commit === 'after' ? 'is committed' : 'was already committed'}.`, calc: `${c} ${m.eid}${again ? ' again' : ''}`, line: p.commit === 'after' ? ['poll', 'work', 'after'] : ['poll', 'before', 'work'] });
            }
          }
          st.next[q] += 1;
          if (st.crashed && !st.rebal) {
            st.rebal = true;
            cons = cons.filter(x => x !== 'c1');
            const restart = !cons.length;
            if (restart) cons = ['c1'];
            st.next = st.committed.slice();
            st.group = assign(P, cons);
            st.cur = null;
            fr.push({ ph: 4, s: snap(st), say: restart ? `c1 restarts. It reads the committed offsets and carries on from there.` : `Rebalance: c1 is gone, so ${cons.join(', ')} take${cons.length > 1 ? '' : 's'} over its partitions and start${cons.length > 1 ? '' : 's'} from the <b>committed</b> offsets: ${st.committed.map((o, i) => `P${i} at ${o}`).join(', ')}.`, calc: `rebalance: ${cons.join(', ')}`, line: 'poll' });
            if (restart) st.group = assign(P, cons);
            break;
          }
        }
        if (!any) break;
      }
      st.cur = null;
      const total = keys.length, lag = st.committed.map((o, i) => topic[i].length - o);
      fr.push({ ph: 5, s: snap(st), say: `All partitions are read. ${total} events, ${Object.keys(count).length} written${dups ? `, <b>${dups} written twice</b>` : ''}${lost ? `, <b>${lost} lost</b>` : ''}. Lag is ${lag.reduce((a, b) => a + b, 0)}.`, calc: `written ${Object.keys(count).length}, twice ${dups}, lost ${lost}` });
      fr.forEach(f => { f.lost = lost; f.dups = dups; f.P = P; });
      return fr;
    },
    paint(z, f) {
      const c = z.col, s = f.s, P = f.P;
      const LX = 50, LW = 380, LH = 46, gap = 10;
      const maxLen = Math.max(4, ...s.topic.map(t => t.length));
      const bw = Math.min(44, (LW - 10) / maxLen);
      D.text(z.g, 'Topic claims.events', 14, 16, { s: 11.5, b: true, c: c.ink2 });
      s.topic.forEach((lane, p) => {
        const y = 26 + p * (LH + gap);
        D.text(z.g, 'P' + p, 18, y + LH / 2 + 5, { s: 13, b: true, c: c.ink });
        MLZ.rr(z.g, LX, y, LW, LH, 8, { fill: c.bg, stroke: c.line, w: 1 });
        lane.forEach((m, o) => {
          const x = LX + 5 + o * bw, now = s.cur && s.cur.p === p && s.cur.o === o;
          const doneM = o < s.committed[p];
          MLZ.rr(z.g, x, y + 5, bw - 4, LH - 10, 5, { fill: FDZ.tint(z, doneM ? 'green' : 'accent', now ? 0.45 : 0.2), stroke: now ? FDZ.col(z, 'accent') : c.line, w: now ? 2.2 : 1 });
          D.text(z.g, FDE5.clip(z.g, m.key, bw - 8, { s: 10.5, b: true }), x + (bw - 4) / 2, y + 21, { a: 'center', s: 10.5, b: true, c: c.ink });
          D.text(z.g, m.eid, x + (bw - 4) / 2, y + 35, { a: 'center', s: 9.5, c: c.ink2 });
        });
        if (f.ph >= 2) {
          const xm = LX + 3 + s.committed[p] * bw;
          D.line(z.g, xm, y - 2, xm, y + LH + 2, FDZ.col(z, 'orange'), 2.4);
          D.text(z.g, 'commit ' + s.committed[p], Math.min(xm + 3, LX + LW - 52), y + LH + 9, { s: 9.5, b: true, c: FDZ.col(z, 'orange') });
        }
      });
      const RX = 450, RW = z.W - RX - 14;
      D.text(z.g, 'Consumer group', RX, 16, { s: 11.5, b: true, c: c.ink2 });
      if (f.ph >= 2) {
        const names = Object.keys(s.group);
        ['c1', 'c2', 'c3', 'c4'].filter(n => names.includes(n) || (n === 'c1' && s.crashed)).forEach((n, i) => {
          const y = 26 + i * 50, gone = !names.includes(n);
          const own = gone ? 'crashed' : s.group[n].length ? 'owns ' + s.group[n].map(x => 'P' + x).join(', ') : 'idle, no partition';
          FDZ.node(z, RX, y, RW, 42, n, '', { on: s.cur && s.cur.c === n, col: gone ? 'red' : s.group[n] && !s.group[n].length ? 'orange' : 'green', dim: gone, tag: own.length > 14 ? undefined : own });
          if (own.length > 14) D.text(z.g, FDE5.clip(z.g, own, RW - 50, { s: 11 }), RX + 40, y + 18, { s: 11, c: c.ink2 });
        });
      } else FDZ.node(z, RX, 26, RW, 60, 'Not started', 'The group joins after the events are produced.', { dim: true, dash: [5, 4] });
      const EY = 26 + Math.max(P, 3) * (LH + gap) + 12;
      D.text(z.g, 'Writes to the warehouse', 14, EY, { s: 11.5, b: true, c: c.ink2 });
      let x = 14, py = EY + 8;
      s.effects.forEach(e => {
        const col = e.lost ? 'red' : e.dup ? 'orange' : 'green';
        const lab = e.lost ? e.eid + ' lost' : e.dup ? e.eid + ' twice' : e.eid;
        const est = MLZ.tw(z.g, lab, { s: 10.5, b: true }) + 18;
        if (x + est > z.W - 14) { x = 14; py += 24; }
        const w = FDZ.pill(z, x, py, lab, FDZ.col(z, col), { s: 10.5 });
        x += (w || est) + 6;
      });
      if (!s.effects.length) D.text(z.g, 'nothing yet', 14, EY + 22, { s: 11, c: c.ink2 });
      if (f.ph >= 5) FDZ.banner(z, f.lost ? `${f.lost} event lost: commit after the work` : f.dups ? `${f.dups} event written twice: make the consumer idempotent` : 'Every event took effect once', !f.lost && !f.dups);
    }
  });
})();

/* =====================================================================================================
   4.7  Slowly changing dimension: type 1 overwrites history, type 2 keeps a row per version
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const ORDERS = [['O1', 'C1', '2026-01-20', 100], ['O4', 'C2', '2026-01-15', 30], ['O3', 'C2', '2026-02-10', 70], ['O2', 'C1', '2026-03-05', 50]];
  const PRESET = {
    move: ['C1 moves to Leeds in March', '2026-03-01 C1 Leeds'],
    two: ['Both customers move', '2026-03-01 C1 Leeds\n2026-02-01 C2 Hull'],
    back: ['C1 moves away and back', '2026-02-01 C1 Leeds\n2026-03-01 C1 York']
  };
  CW.trace('fdpipescd', {
    title: 'Slowly changing dimension: type 1 or type 2',
    sub: 'Write the address changes of two made up customers, one per line as date, customer and new city, and pick the dimension type. Each step applies one change, then each order joins the dimension, and the last step adds up sales by city.',
    ask: 'A customer who lived in York moves to Leeds in March. Should their January order now count as a Leeds sale in last quarter\u2019s report?',
    rule: 'TYPE 1: OVERWRITE \u00b7 TYPE 2: CLOSE THE OLD ROW, ADD A NEW ONE, JOIN BY DATE',
    take: f => f[f.length - 1].t === '2' ? 'Type 2 keeps every version with valid_from and valid_to, so each order joins the city that was true on its date and old reports do not change.' : 'Type 1 overwrote the city, so old orders now show the new city and last quarter\u2019s report changed. Use type 2 for anything you report over time.',
    W: 660, H: 410,
    params: [
      { k: 'pick', label: 'Example', type: 'select', v: 'move', opts: Object.entries(PRESET).map(([k, t]) => [k, t[0]]).concat([['mine', 'My own changes']]) },
      { k: 'changes', label: 'Changes: date customer city (C1 or C2), one per line, up to 4', type: 'area', v: PRESET.move[1] },
      { k: 't', label: 'Dimension type', type: 'select', v: '2', opts: [['2', 'Type 2: keep history'], ['1', 'Type 1: overwrite']] }
    ],
    change(z, k) {
      if (k === 'pick' && PRESET[z.p.pick]) z.set({ changes: PRESET[z.p.pick][1] });
      else if (k === 'changes' && z.p.pick !== 'mine') z.set({ pick: 'mine' });
    },
    tips: [
      { t: 'Play type 2. The January order stays in York.', set: { pick: 'move', changes: PRESET.move[1], t: '2' }, play: true },
      { t: 'Switch to type 1 and play. The January order moves to Leeds.', set: { pick: 'move', changes: PRESET.move[1], t: '1' }, play: true },
      { t: 'Play both moves with type 2. Four orders join four different versions.', set: { pick: 'two', changes: PRESET.two[1], t: '2' }, play: true }
    ],
    code: {
      python: `def apply_change(dim, customer, city, day, scd_type):
@find     cur = current_row(dim, customer)
@same     if cur.city == city: return
@t1     if scd_type == 1: cur.city = city; return
@close     cur.valid_to = day
@add     dim.append(Row(next_sk(), customer, city, valid_from=day, valid_to=None))

@join def key_at(dim, customer, day):
    return next(r.sk for r in dim if r.customer == customer
                and r.valid_from <= day and (r.valid_to is None or day < r.valid_to))`,
      typescript: `function applyChange(dim: Row[], customer: string, city: string, day: string, scdType: number) {
@find   const cur = currentRow(dim, customer);
@same   if (cur.city === city) return;
@t1   if (scdType === 1) { cur.city = city; return; }
@close   cur.validTo = day;
@add   dim.push({ sk: nextSk(), customer, city, validFrom: day, validTo: null });
}
@join const keyAt = (dim: Row[], c: string, day: string) =>
  dim.find((r) => r.customer === c && r.validFrom <= day && (r.validTo === null || day < r.validTo))!.sk;`
    },
    frames(p) {
      const lines = String(p.changes).split(/\n+/).map(l => l.trim()).filter(Boolean);
      if (lines.length > 4) throw new Error('Use at most 4 changes, so the table fits.');
      const ch = lines.map(l => {
        const m = /^(\d{4}-\d{2}-\d{2})\s+(C1|C2)\s+([A-Za-z][A-Za-z ]{0,14})$/i.exec(l);
        if (!m) throw new Error(`Write each change as date customer city, such as 2026-03-01 C1 Leeds. This line is not: ${l}`);
        if (m[1] <= '2026-01-01' || m[1] > '2026-12-31') throw new Error('Use dates in 2026 after 1 January, when the dimension starts.');
        return { day: m[1], cust: m[2].toUpperCase(), city: m[3].trim().replace(/\b\w/g, x => x.toUpperCase()) };
      }).sort((a, b) => a.day < b.day ? -1 : 1);
      const dim = [{ sk: 1, cust: 'C1', city: 'York', from: '2026-01-01', to: null }, { sk: 2, cust: 'C2', city: 'Bath', from: '2026-01-01', to: null }];
      const cp = () => dim.map(r => Object.assign({}, r));
      const fr = [{ ph: 0, dim: cp(), joins: [], say: 'The customer dimension starts on 1 January: C1 lives in York, C2 in Bath. Each row has a surrogate key sk and a valid_from date.', line: 'find' }];
      ch.forEach((c, i) => {
        const cur = dim.find(r => r.cust === c.cust && r.to === null);
        let say, line, hi;
        if (cur.city === c.city) { say = `${c.day}: ${c.cust} reports ${c.city}, the city it already has. Nothing changes.`; line = ['find', 'same']; hi = cur.sk; }
        else if (p.t === '1') { say = `${c.day}: ${c.cust} moves from ${cur.city} to <b>${c.city}</b>. Type 1 <b>overwrites</b> the city in row sk ${cur.sk}. The old value is gone.`; cur.city = c.city; line = ['find', 't1']; hi = cur.sk; }
        else { cur.to = c.day; const nr = { sk: dim.length + 1, cust: c.cust, city: c.city, from: c.day, to: null }; dim.push(nr); say = `${c.day}: ${c.cust} moves from ${cur.city} to <b>${c.city}</b>. Type 2 closes row sk ${cur.sk} with valid_to ${c.day} and adds row <b>sk ${nr.sk}</b>.`; line = ['find', 'close', 'add']; hi = nr.sk; }
        fr.push({ ph: 1, dim: cp(), joins: [], hi, say, calc: `${c.day} ${c.cust} \u2192 ${c.city}`, line });
      });
      const joins = [];
      ORDERS.forEach(([o, cu, day, amt]) => {
        const row = dim.find(r => r.cust === cu && r.from <= day && (r.to === null || day < r.to)) || dim.find(r => r.cust === cu && r.to === null);
        joins.push({ o, cu, day, amt, sk: row.sk, city: row.city });
        fr.push({ ph: 2, dim: cp(), joins: joins.slice(), hiO: o, hi: row.sk, say: `Order <b>${o}</b> by ${cu} on ${day} for ${amt} joins <b>sk ${row.sk}</b>, so it counts as a <b>${row.city}</b> sale.`, calc: `${o} (${day}) \u2192 sk ${row.sk} ${row.city}`, line: 'join' });
      });
      const tot = {};
      joins.forEach(j => { tot[j.city] = (tot[j.city] || 0) + j.amt; });
      fr.push({ ph: 3, dim: cp(), joins: joins.slice(), tot, say: `Sales by city: ${Object.entries(tot).map(([k, v]) => `${k} ${v}`).join(', ')}.${p.t === '1' && ch.length ? ' Under type 1 every old order follows the customer to the new city.' : ''}`, calc: Object.entries(tot).map(([k, v]) => `${k} = ${v}`).join(', ') });
      fr.forEach(f => { f.t = p.t; });
      return fr;
    },
    paint(z, f) {
      const c = z.col;
      const X = 14, cols = [['sk', 34], ['customer', 70], ['city', 96], ['valid_from', 96], ['valid_to', 96]];
      D.text(z.g, 'dim_customer', X, 16, { s: 11.5, b: true, c: c.ink2 });
      let x = X;
      cols.forEach(([h, w]) => { FDE5.cell(z, x, 22, w - 3, 20, h, { b: true, fill: c.bg, s: 10.5 }); x += w; });
      f.dim.forEach((r, i) => {
        const y = 44 + i * 22, on = f.hi === r.sk;
        x = X;
        [String(r.sk), r.cust, r.city, r.from, r.to || 'current'].forEach((v, j) => {
          FDE5.cell(z, x, y, cols[j][1] - 3, 20, v, { s: 10.5, mono: j !== 2, fill: on ? FDZ.tint(z, 'accent', 0.3) : c.surf, stroke: on ? FDZ.col(z, 'accent') : c.line, c: v === 'current' ? FDZ.col(z, 'green') : c.ink });
          x += cols[j][1];
        });
      });
      const FY = 200;
      D.text(z.g, 'fct_orders joined to the dimension', X, FY - 6, { s: 11.5, b: true, c: c.ink2 });
      const fc = [['order', 50], ['cust', 46], ['day', 96], ['amount', 62], ['sk', 34], ['city', 104]];
      x = X;
      fc.forEach(([h, w]) => { FDE5.cell(z, x, FY, w - 3, 20, h, { b: true, fill: c.bg, s: 10.5 }); x += w; });
      ORDERS.forEach(([o, cu, day, amt], i) => {
        const y = FY + 22 + i * 22, j = f.joins.find(q => q.o === o), on = f.hiO === o;
        x = X;
        [o, cu, day, String(amt), j ? String(j.sk) : '', j ? j.city : ''].forEach((v, k) => {
          FDE5.cell(z, x, y, fc[k][1] - 3, 20, v, { s: 10.5, mono: k < 4, fill: on ? FDZ.tint(z, 'green', 0.3) : c.surf, stroke: on ? FDZ.col(z, 'green') : c.line, dash: !j && k >= 4 ? [3, 3] : undefined });
          x += fc[k][1];
        });
      });
      const RX = 470, RW = z.W - RX - 14;
      FDZ.node(z, RX, 22, RW, 296, 'Sales by city', '', { on: f.ph === 3, col: f.ph === 3 ? (f.t === '2' ? 'green' : 'orange') : undefined });
      const tot = {};
      f.joins.forEach(j => { tot[j.city] = (tot[j.city] || 0) + j.amt; });
      const ent = Object.entries(tot);
      ent.forEach(([k, v], i) => FDZ.meter(z, RX + 6, 52 + i * 30, RW - 12, k, v, 250, { lw: 56, col: 'accent' }));
      if (!ent.length) D.text(z.g, 'No orders joined yet', RX + 10, 60, { s: 11, c: c.ink2 });
      D.text(z.g, f.t === '2' ? 'Type 2: history kept' : 'Type 1: history overwritten', RX + 10, 300, { s: 11.5, b: true, c: f.t === '2' ? FDZ.col(z, 'green') : FDZ.col(z, 'orange') });
      if (f.ph === 3) FDZ.banner(z, f.t === '2' ? 'Each order counts in the city of its own date' : 'Old orders moved city: reports from last quarter changed', f.t === '2');
    }
  });
})();
