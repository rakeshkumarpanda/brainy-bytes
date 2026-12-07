/* ===== Real PostgreSQL with pgvector in the browser, for the RAG and Vector Databases subject.
   A .pgv block holds a SQL example. Run all runs every statement, Step runs the next statement only and shows which
   one ran, Reset puts the code back and starts a fresh database. The database is PGlite (PostgreSQL compiled to
   WebAssembly) with the pgvector extension, loaded once per page from a CDN the first time a reader presses a button.
   Until then the block shows the output recorded when the page was built (tools/rag-build/pgrun.mjs runs the same
   code with the same PGlite and pgvector versions).

   A .pgv block with a lab is a checked exercise: Check runs the reader's SQL on a fresh database and compares the
   rows of the last statement that returns rows with the rows of the model answer.

   The functions split, fmt and runStatements are shared with the build (module.exports at the end of the shared part). */
(function () {
  'use strict';
  const PGLITE = '@electric-sql/pglite@0.6.2/dist/index.js';
  const PGVEC = '@electric-sql/pglite-pgvector@0.1.2/dist/index.js';

  /* Split SQL into statements on semicolons that are not inside quotes, comments or dollar quoted bodies.
     Returns [{ sql, line }] where line is the 1 based line where the statement's own code starts. */
  function split(src) {
    const out = [];
    let i = 0, start = 0, line = 1, codeLine = 0;
    const n = src.length;
    const push = end => {
      const raw = src.slice(start, end);
      const code = raw.replace(/--[^\n]*/g, '').replace(/\/\*[\s\S]*?\*\//g, '').trim();
      if (code) out.push({ sql: raw.trim(), line: codeLine || line });
      codeLine = 0;
    };
    while (i < n) {
      const c = src[i], d = src[i + 1];
      if (c === '\n') { line++; i++; continue; }
      if (c === '-' && d === '-') { while (i < n && src[i] !== '\n') i++; continue; }
      if (c === '/' && d === '*') {
        const e = src.indexOf('*/', i + 2), stop = e < 0 ? n : e + 2;
        for (let k = i; k < stop; k++) if (src[k] === '\n') line++;
        i = stop; continue;
      }
      if (!/\s/.test(c) && !codeLine) codeLine = line;
      if (c === "'" || c === '"') {
        i++;
        while (i < n) {
          if (src[i] === '\n') line++;
          if (src[i] === c) { if (src[i + 1] === c) { i += 2; continue; } break; }
          i++;
        }
        i++; continue;
      }
      if (c === '$') {
        const m = /^\$([A-Za-z_]\w*)?\$/.exec(src.slice(i));
        if (m) {
          const tag = m[0], e = src.indexOf(tag, i + tag.length), stop = e < 0 ? n : e + tag.length;
          for (let k = i; k < stop; k++) if (src[k] === '\n') line++;
          i = stop; continue;
        }
      }
      if (c === ';') { push(i); start = i + 1; i++; continue; }
      i++;
    }
    push(n);
    return out;
  }

  /* one value the way psql prints it */
  function fmt(v) {
    if (v === null || v === undefined) return 'NULL';
    if (typeof v === 'boolean') return v ? 't' : 'f';
    if (v instanceof Date) return isNaN(v) ? String(v) : v.toISOString().replace('T00:00:00.000Z', '').replace('T', ' ').replace('.000Z', '');
    if (Array.isArray(v)) return '{' + v.map(fmt).join(',') + '}';
    if (typeof v === 'object') return JSON.stringify(v);
    return String(v);
  }

  function tagOf(sql, r) {
    const words = sql.replace(/--[^\n]*/g, '').replace(/\/\*[\s\S]*?\*\//g, '').trim().split(/\s+/);
    const w = (words[0] || '').toUpperCase();
    const n = r && typeof r.affectedRows === 'number' ? r.affectedRows : 0;
    if (w === 'INSERT') return 'INSERT 0 ' + n;
    if (w === 'UPDATE' || w === 'DELETE' || w === 'MERGE') return w + ' ' + n;
    const two = (w + ' ' + (words[1] || '').toUpperCase()).replace(/[^A-Z ]/g, '');
    if (/^(CREATE|DROP|ALTER) /.test(two)) {
      const obj = words.slice(1, 4).map(x => x.toUpperCase()).find(x => /^(TABLE|INDEX|EXTENSION|VIEW|FUNCTION|SCHEMA|TYPE|ROLE|POLICY|SEQUENCE|TRIGGER|MATERIALIZED)$/.test(x));
      return w + (obj ? ' ' + (obj === 'MATERIALIZED' ? 'MATERIALIZED VIEW' : obj) : '');
    }
    return w || 'OK';
  }

  /* run statements one by one on db, keep going after an error like psql does */
  async function runStatements(db, stmts) {
    const out = [];
    for (const s of stmts) {
      try {
        const r = await db.query(s.sql, [], { rowMode: 'array' });
        if (r.fields && r.fields.length) out.push({ line: s.line, sql: s.sql, cols: r.fields.map(f => f.name), rows: r.rows.map(row => row.map(fmt)) });
        else out.push({ line: s.line, sql: s.sql, tag: tagOf(s.sql, r) });
      } catch (e) {
        out.push({ line: s.line, sql: s.sql, err: 'ERROR: ' + String(e && e.message || e) });
      }
    }
    return out;
  }

  async function fresh(db) {
    try { await db.exec('ROLLBACK'); } catch (e) { /* no open transaction */ }
    await db.exec('DROP SCHEMA IF EXISTS public CASCADE; CREATE SCHEMA public; RESET ALL;');
  }

  const API = { split, fmt, runStatements, fresh, PGLITE, PGVEC };
  if (typeof module === 'object' && module.exports) module.exports = API;
  if (typeof document === 'undefined') return;
  window.PGV = API;

  /* ---------- the browser part ---------- */
  const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  let dbPromise = null, busy = Promise.resolve();
  function cdns() { return window.PGV_CDN ? [window.PGV_CDN] : ['https://cdn.jsdelivr.net/npm/', 'https://unpkg.com/']; }
  function database(status) {
    if (!dbPromise) {
      dbPromise = (async () => {
        let last;
        for (const base of cdns()) {
          try {
            status('Starting PostgreSQL in your browser. The first start downloads about 5 MB, so it can take a few seconds.');
            const m = await import(base + PGLITE), v = await import(base + PGVEC);
            return await m.PGlite.create({ extensions: { vector: v.vector } });
          } catch (e) { last = e; }
        }
        dbPromise = null;
        throw last || new Error('could not load PGlite');
      })();
    }
    return dbPromise;
  }
  /* one block at a time, because every block shares the page's one database */
  function serial(fn) { const p = busy.then(fn, fn); busy = p.catch(() => {}); return p; }

  function table(r, max = 60) {
    const rows = r.rows.slice(0, max);
    const more = r.rows.length > max ? `<div class="pgv-more">${r.rows.length - max} more rows not shown</div>` : '';
    return `<div class="pgv-tw"><table class="pgv-t"><thead><tr>${r.cols.map(c => `<th>${esc(c)}</th>`).join('')}</tr></thead><tbody>` +
      (rows.length ? rows.map(row => `<tr>${row.map(v => `<td${v === 'NULL' ? ' class="nul"' : ''}>${esc(v)}</td>`).join('')}</tr>`).join('')
        : `<tr><td colspan="${r.cols.length}" class="nul">(0 rows)</td></tr>`) +
      `</tbody></table></div><div class="pgv-n">(${r.rows.length} row${r.rows.length === 1 ? '' : 's'})</div>${more}`;
  }
  function result(r, i, total, showSql) {
    const head = `<div class="pgv-rh"><b>Statement ${i + 1}${total ? ' of ' + total : ''}</b><span>line ${r.line}</span></div>`;
    const sql = showSql ? `<pre class="pgv-sq">${esc(r.sql)}</pre>` : '';
    const body = r.err ? `<div class="pgv-err">${esc(r.err)}</div>` : r.cols ? table(r) : `<div class="pgv-tag">${esc(r.tag)}</div>`;
    return `<div class="pgv-r${r.err ? ' bad' : ''}">${head}${sql}${body}</div>`;
  }

  function mount(el) {
    if (el.dataset.on) return;
    el.dataset.on = '1';
    const data = JSON.parse(el.querySelector('pre.pgv-json').textContent);
    const ed = document.createElement('textarea');
    ed.className = 'pgv-ed'; ed.spellcheck = false; ed.setAttribute('aria-label', 'SQL code you can edit');
    ed.value = data.src; ed.rows = Math.min(28, data.src.split('\n').length + 1);
    el.querySelector('.pgv-edw').replaceWith(ed);
    const outEl = el.querySelector('.pgv-out'), st = el.querySelector('.pgv-st');
    const original = ed.value;
    let stepAt = -1, stmts = [];
    const grow = () => { if (!ed.offsetParent) return; ed.style.height = 'auto'; ed.style.height = Math.min(ed.scrollHeight + 4, 560) + 'px'; };
    const status = (t, bad) => { st.textContent = t; st.classList.toggle('bad', !!bad); };
    const showRecorded = () => {
      outEl.innerHTML = `<div class="pgv-rec">Output recorded when this page was built, from PostgreSQL ${esc(data.pg || '')} with pgvector ${esc(data.vec || '')}. Press Run all or Step to run it live in your browser.</div>` +
        data.out.map((r, i) => result(r, i, data.out.length)).join('');
    };
    ed.addEventListener('focus', grow); ed.addEventListener('input', () => { grow(); stepAt = -1; el.querySelector('.pgv-verdict') && (el.querySelector('.pgv-verdict').innerHTML = ''); });
    if (data.out) showRecorded(); else outEl.innerHTML = '<div class="pgv-rec">Write your SQL above, then press Check.</div>';

    async function prepared(db) {
      await fresh(db);
      if (data.setup) {
        const res = await runStatements(db, split(data.setup));
        const bad = res.find(r => r.err);
        if (bad) throw new Error('the hidden setup failed: ' + bad.err);
      }
    }
    const btn = el.querySelector.bind(el);
    btn('.pgv-run').addEventListener('click', () => serial(async () => {
      try {
        const db = await database(status);
        status('Running...');
        await prepared(db);
        stmts = split(ed.value);
        const res = await runStatements(db, stmts);
        outEl.innerHTML = res.map((r, i) => result(r, i, res.length)).join('') || '<div class="pgv-rec">There is no statement to run.</div>';
        stepAt = -1;
        const errs = res.filter(r => r.err).length;
        status(`Ran ${res.length} statement${res.length === 1 ? '' : 's'} live${errs ? `, ${errs} with an error` : ''}.`, errs > 0);
      } catch (e) { status('Could not run: ' + e.message + '. Check your internet connection and try again.', true); }
    }));
    btn('.pgv-step').addEventListener('click', () => serial(async () => {
      try {
        const db = await database(status);
        if (stepAt < 0 || stepAt >= stmts.length) {
          await prepared(db);
          stmts = split(ed.value);
          stepAt = 0;
          outEl.innerHTML = '';
          if (!stmts.length) { status('There is no statement to run.'); return; }
        }
        const [r] = await runStatements(db, [stmts[stepAt]]);
        outEl.insertAdjacentHTML('beforeend', result(r, stepAt, stmts.length, true));
        const last = outEl.lastElementChild;
        if (last && last.scrollIntoView) last.scrollIntoView({ block: 'nearest' });
        stepAt++;
        status(stepAt >= stmts.length ? 'That was the last statement. Press Step again to start over on a fresh database.'
          : `Ran statement ${stepAt} of ${stmts.length}. Press Step for the next one.`, !!r.err);
      } catch (e) { status('Could not run: ' + e.message + '. Check your internet connection and try again.', true); }
    }));
    btn('.pgv-reset').addEventListener('click', () => {
      ed.value = original; grow(); stepAt = -1; stmts = [];
      if (data.out) showRecorded(); else outEl.innerHTML = '<div class="pgv-rec">Write your SQL above, then press Check.</div>';
      const v = el.querySelector('.pgv-verdict'); if (v) v.innerHTML = '';
      const a = el.querySelector('.pgv-ans'); if (a) a.hidden = true;
      status('Back to the start. The next run uses a fresh database.');
    });
    const chk = btn('.pgv-check');
    if (chk) {
      const verdict = btn('.pgv-verdict');
      chk.addEventListener('click', () => serial(async () => {
        try {
          const db = await database(status);
          status('Checking...');
          await prepared(db);
          stmts = split(ed.value);
          const res = await runStatements(db, stmts);
          outEl.innerHTML = res.map((r, i) => result(r, i, res.length)).join('');
          const err = res.find(r => r.err), last = [...res].reverse().find(r => r.cols);
          const want = data.lab.want;
          let ok = false, why = '';
          if (err) why = 'One statement failed. Read the error above, fix it and check again.';
          else if (!last) why = 'Your SQL must end with a query that returns rows, such as a SELECT.';
          else if (last.cols.length !== want.cols.length) why = `Your query returns ${last.cols.length} column${last.cols.length === 1 ? '' : 's'}, the task needs ${want.cols.length}.`;
          else {
            const a = last.rows.map(r => r.join('\u0001')), b = want.rows.map(r => r.join('\u0001'));
            const same = data.lab.ordered ? a.join('\n') === b.join('\n') : a.slice().sort().join('\n') === b.slice().sort().join('\n');
            ok = same;
            if (!same) why = a.length !== b.length ? `Your query returns ${a.length} row${a.length === 1 ? '' : 's'}, the expected answer has ${b.length}.` : 'The rows are not the expected ones yet' + (data.lab.ordered ? ' (the order matters here).' : '.');
          }
          verdict.innerHTML = ok ? '<div class="pgv-ok"><b>Correct.</b> Your rows match the expected answer.</div>'
            : `<div class="pgv-no"><b>Not yet.</b> ${esc(why)}</div><details class="pgv-want"><summary>Expected rows</summary>${table(want)}</details>`;
          status(ok ? 'Checked: correct.' : 'Checked: not yet.', !ok);
        } catch (e) { status('Could not run: ' + e.message + '. Check your internet connection and try again.', true); }
      }));
      btn('.pgv-show').addEventListener('click', () => { const a = btn('.pgv-ans'); a.hidden = !a.hidden; });
    }
  }
  function mountAll() { document.querySelectorAll('.pgv').forEach(mount); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mountAll); else mountAll();
})();
