/* ===== System Design, section 3 Data and storage: animations of chapters 3.3 (storage engines) and 3.4 (encoding).
   Chapters 3.1 and 3.2 are in assets/sdw-data.js, which also holds the SDT table helper. Helpers: assets/sdwidgets.js
   (SDZ) and assets/fdwidgets.js (FDZ). */

/* =====================================================================================================
   3.3  Bitcask: a log that only grows, and a table in memory that knows where the newest value is
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdbitcask', {
    title: 'A log and a table of places',
    sub: 'Write commands such as set a 1, del b or get a, separated by commas. Every change is written at the end of the file. A small table in memory remembers where the newest record of each key begins.',
    ask: 'The quickest way to write is to add at the end and never go back. How can you then find anything again?',
    rule: 'WRITE: ADD AT THE END.  READ: LOOK UP THE PLACE IN MEMORY, THEN ONE READ',
    take: f => { const l = f[f.length - 1]; return `The file grew to ${l.log.length} records, and only ${l.live} of them are needed. Merging copies the living records into a new file and throws the old one away. Every key must fit into memory, and that is the limit of this design.`; },
    W: 660, H: 400,
    params: [
      { k: 'ops', label: 'Commands', type: 'text', v: 'set a 1, set b 5, set a 2, get a, set c 9, del b, get b' },
      { k: 'merge', label: 'Merge the file at the end', type: 'check', v: true }
    ],
    tips: [
      { t: 'Play the default. The value of a is written twice, and the table points to the second one.', set: { ops: 'set a 1, set b 5, set a 2, get a, set c 9, del b, get b', merge: true }, play: true },
      { t: 'One key is changed again and again. The file is full of old values until it is merged.', set: { ops: 'set a 1, set a 2, set a 3, set a 4, set a 5, get a', merge: true }, play: true }
    ],
    code: {
      python: `def set(key, value):
@app     place = file.append(key, value)
@dir     keydir[key] = place

def get(key):
@look     place = keydir.get(key)
@miss     if place is None: return None
@read     return file.read_at(place)

def delete(key):
@tomb     file.append(key, TOMBSTONE)
@rm     keydir.pop(key, None)

@merge # merge: copy the record that keydir points to, drop all others`
    },
    frames(p) {
      const ops = String(p.ops).toLowerCase().split(',').map(s => s.trim()).filter(Boolean).map(s => { const m = /^(set)\s+([a-z])\s+(-?\d{1,4})$|^(get|del)\s+([a-z])$/.exec(s); if (!m) throw new Error('Write set a 1, get a or del a, with one letter as the key and a comma between the commands.'); return m[1] ? ['set', m[2], m[3]] : [m[4], m[5]]; });
      if (!ops.length || ops.length > 12) throw new Error('Type 1 to 12 commands.');
      let log = [], dir = {};
      const fr = [], add = o => fr.push({ log: log.slice(), dir: { ...dir }, ...o });
      add({ say: 'The file is empty, and so is the table in memory. The table is called the keydir.', calc: 'file: 0 records', line: [] });
      ops.forEach(o => {
        const [c, k, v] = o;
        if (c === 'set') { const had = k in dir; log = log.concat([[k, v]]); dir[k] = log.length - 1; add({ hot: log.length - 1, key: k, say: `set ${k} ${v} adds record ${log.length - 1} at the end of the file. ${had ? 'The old record of ' + k + ' stays where it is, and the table now points to the new one.' : 'The table notes that ' + k + ' begins there.'}`, calc: `${k} → record ${log.length - 1}`, line: ['app', 'dir'] }); }
        else if (c === 'del') { log = log.concat([[k, 'gone']]); delete dir[k]; add({ hot: log.length - 1, say: `del ${k} also adds a record, a mark that says gone. It is called a tombstone. The key leaves the table.`, calc: `${k} → tombstone in record ${log.length - 1}`, line: ['tomb', 'rm'] }); }
        else { const at = dir[k]; add({ hot: at, rd: true, key: k, say: at === undefined ? `get ${k} finds no entry in the table. The answer is nothing, and the file was not touched.` : `get ${k} finds place ${at} in the table and reads that one record. The value is ${log[at][1]}.`, calc: at === undefined ? `${k}: not found` : `${k} → record ${at} = ${log[at][1]}`, line: at === undefined ? ['look', 'miss'] : ['look', 'read'] }); }
      });
      const live = Object.keys(dir).length, full = log.length;
      if (p.merge) {
        const keep = Object.entries(dir).sort((a, b) => a[1] - b[1]);
        add({ mark: true, say: `Now the file is merged. Only the ${live} record${live === 1 ? '' : 's'} that the table points to ${live === 1 ? 'is' : 'are'} still needed.`, calc: `${full} records, ${live} alive`, line: 'merge' });
        const n2 = keep.map(([k, i]) => log[i]); const d2 = {}; keep.forEach(([k], i) => { d2[k] = i; });
        const old = log; log = n2; dir = d2;
        add({ fin: true, was: old.length, say: `The new file has ${log.length} record${log.length === 1 ? '' : 's'} and the old one is deleted. The table points to the new places.`, calc: `${full} → ${log.length} records`, line: 'merge' });
        log = old;
      } else add({ fin: true, was: full, say: `The file has ${full} records and ${live} of them ${live === 1 ? 'is' : 'are'} alive. Without merging it would grow for ever.`, calc: `${full} records, ${live} alive`, line: [] });
      return fr.map(f => Object.assign(f, { live, log2: f.log })).map(f => Object.assign(f, f.fin ? { shown: f.log, log } : { shown: f.log }));
    },
    paint(z, f) {
      const c = z.col, L = f.shown;
      D.text(z.g, 'file on disk, new records at the end', 14, 24, { s: 12.5, b: true, c: c.ink });
      L.forEach((r, i) => {
        const x = 14 + (i % 6) * 106, y = 36 + Math.floor(i / 6) * 74, alive = f.dir[r[0]] === i, hot = f.hot === i;
        MLZ.rr(z.g, x, y, 98, 58, 8, { fill: hot ? FDZ.tint(z, f.rd ? 'green' : 'orange', 0.34) : f.mark && !alive ? FDZ.tint(z, 'red', 0.2) : alive ? FDZ.tint(z, 'accent', 0.16) : c.surf, stroke: hot ? FDZ.col(z, f.rd ? 'green' : 'orange') : c.line, w: hot ? 2.4 : 1 });
        D.text(z.g, 'record ' + i, x + 8, y + 15, { s: 10, c: c.ink2 });
        D.text(z.g, r[1] === 'gone' ? r[0] + ' gone' : r[0] + ' = ' + r[1], x + 8, y + 40, { s: 15, b: true, c: alive ? c.ink : c.ink2 });
      });
      const ks = Object.keys(f.dir).sort();
      D.text(z.g, 'table in memory (keydir)', 14, 204, { s: 12.5, b: true, c: c.ink });
      if (!ks.length) D.text(z.g, 'empty', 14, 230, { s: 12, c: c.ink2 });
      ks.slice(0, 12).forEach((k, i) => {
        const x = 14 + (i % 6) * 106, y = 214 + Math.floor(i / 6) * 38, on = f.key === k;
        MLZ.rr(z.g, x, y, 98, 30, 7, { fill: on ? FDZ.tint(z, 'purple', 0.3) : c.surf, stroke: on ? FDZ.col(z, 'purple') : c.line, w: on ? 2.2 : 1 });
        D.text(z.g, `${k} → record ${f.dir[k]}`, x + 49, y + 16, { a: 'center', bl: 'middle', s: 11.5, b: on, c: c.ink });
      });
      D.text(z.g, 'blue records are alive, white ones are old values or tombstones', 14, 316, { s: 11, c: c.ink2 });
      if (f.fin) FDZ.banner(z, `${f.was} records written, ${f.live} needed`, true);
    }
  });
})();

/* =====================================================================================================
   3.3  LSM tree: memtable, sorted files, a read from new to old, and compaction
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdlsm', {
    title: 'Memtable, sorted files and compaction',
    sub: 'Type keys in the order in which they are written, numbers from 1 to 99. The value is the number of the write, so a later write of the same key has a higher value. When the memtable is full it becomes a sorted file. The last steps read one key and merge the files.',
    ask: 'A sorted file is quick to search and terrible to insert into. How can a database take in millions of writes and still keep everything sorted?',
    rule: 'WRITE TO MEMORY, SAVE SORTED FILES, READ FROM NEW TO OLD, MERGE LATER',
    take: f => { const l = f[f.length - 1]; return `Every write went to memory first and reached the disk in sorted files, written from start to end. The read looked into ${l.looked} place${l.looked === 1 ? '' : 's'}, and merging turned ${l.filesBefore} file${l.filesBefore === 1 ? '' : 's'} into one and dropped ${l.dropped} old value${l.dropped === 1 ? '' : 's'}.`; },
    W: 660, H: 360,
    params: [
      { k: 'keys', label: 'Keys in order of writing', type: 'text', v: '42 7 65 7 90 13 42 28 71 5' },
      { k: 'size', label: 'Entries in the memtable', min: 3, max: 5, v: 3 },
      { k: 'find', label: 'Key to read at the end', min: 1, max: 99, v: 7 }
    ],
    tips: [
      { t: 'Play the default. Key 7 was written twice, and the read finds the newer value first.', set: { keys: '42 7 65 7 90 13 42 28 71 5', size: 3, find: 7 }, play: true },
      { t: 'Read a key that does not exist. Every file must be asked, and this is where Bloom filters help.', set: { keys: '42 7 65 7 90 13 42 28 71 5', size: 3, find: 50 }, play: true },
      { t: 'A larger memtable makes fewer and larger files.', set: { keys: '42 7 65 7 90 13 42 28 71 5', size: 5, find: 42 }, play: true }
    ],
    code: {
      python: `def put(key, value):
@log     wal.append(key, value)
@mem     memtable[key] = value
@full     if len(memtable) == LIMIT:
@flush         files.insert(0, sorted(memtable.items()))
@clear         memtable.clear()

def get(key):
@gm     if key in memtable: return memtable[key]
@gf     for file in files:                 # newest first
@gb         if key in file: return file[key]
@none     return None

@comp # compaction: merge the files, keep the newest value of each key`
    },
    frames(p) {
      const K = SDT.ints(p.keys, 1, 99, 'Keys', 14);
      let mem = {}, files = []; const fr = [];
      const add = o => fr.push({ mem: { ...mem }, files: files.map(f => f.slice()), ...o });
      add({ say: 'Everything is empty. The memtable is a small sorted table in memory.', calc: `limit = ${p.size} entries`, line: [] });
      K.forEach((k, i) => {
        const v = i + 1, had = k in mem;
        mem[k] = v;
        add({ hot: k, say: `Write number ${v} puts key ${k} into the memtable. ${had ? 'The key was there already, so its value is replaced in memory.' : 'It takes its place in sorted order.'} A line in the log protects it against a crash.`, calc: `${k} = ${v}, memtable ${Object.keys(mem).length} of ${p.size}`, line: ['log', 'mem'] });
        if (Object.keys(mem).length === p.size) {
          files.unshift(Object.entries(mem).map(([a, b]) => [+a, b]).sort((a, b) => a[0] - b[0])); mem = {};
          add({ newf: true, say: `The memtable is full and is written to disk as one sorted file. The file will never be changed again, and the memtable starts empty.`, calc: `file ${files.length}: ${files[0].map(e => e[0]).join(' ')}`, line: ['full', 'flush', 'clear'] });
        }
      });
      const t = p.find; let looked = 1, val = mem[t];
      add({ look: 'mem', find: t, ok: val !== undefined, say: val !== undefined ? `We read key ${t}. The memtable has it, with the value ${val}, and it is the newest there can be.` : `We read key ${t}. The memtable is asked first and does not have it.`, calc: `memtable: ${val !== undefined ? '= ' + val + ' ✓' : 'no'}`, line: 'gm' });
      if (val === undefined) for (let i = 0; i < files.length; i++) {
        looked++; const h = files[i].find(e => e[0] === t); val = h && h[1];
        add({ look: i, find: t, ok: !!h, say: h ? `File ${files.length - i} has it, with the value ${val}. We stop here, because all other files are older.` : `File ${files.length - i} does not have it. The file is sorted, so a few looks were enough to know.`, calc: `file ${files.length - i}: ${h ? '= ' + val + ' ✓' : 'no'}`, line: h ? ['gf', 'gb'] : 'gf' });
        if (h) break;
      }
      const filesBefore = files.length, before = files.reduce((a, f) => a + f.length, 0); const m = {};
      files.slice().reverse().forEach(f => f.forEach(([k, v]) => { m[k] = v; }));
      if (files.length) files = [Object.entries(m).map(([a, b]) => [+a, b]).sort((a, b) => a[0] - b[0])];
      const dropped = before - (files[0] ? files[0].length : 0);
      add({ fin: true, newf: true, say: filesBefore > 1 ? `Compaction merges ${filesBefore} files into one. Where a key appears twice, the newest value wins, and ${dropped} old value${dropped === 1 ? ' is' : 's are'} dropped.` : 'There was at most one file, so compaction has nothing to merge.', calc: `${before} entries → ${before - dropped}`, line: 'comp' });
      return fr.map(f => Object.assign(f, { looked, filesBefore, dropped, val, p: { ...p } }));
    },
    paint(z, f) {
      const c = z.col;
      const cells = (E, x, y, hotKey, col) => E.forEach(([k, v], j) => {
        const on = hotKey === k, bx = x + (j % 12) * 47, by = y + Math.floor(j / 12) * 32;
        MLZ.rr(z.g, bx, by, 43, 28, 6, { fill: on ? FDZ.tint(z, col, 0.38) : c.surf, stroke: on ? FDZ.col(z, col) : c.line, w: on ? 2.2 : 1 });
        D.text(z.g, String(k), bx + 21, by + 11, { a: 'center', bl: 'middle', s: 12, b: true, c: c.ink });
        D.text(z.g, 'v' + v, bx + 21, by + 22, { a: 'center', bl: 'middle', s: 9.5, c: c.ink2 });
      });
      const row = (y, h, name, E, on, ok, hot) => {
        MLZ.rr(z.g, 10, y, 640, h, 9, { fill: on ? FDZ.tint(z, ok ? 'green' : 'orange', 0.12) : c.bg, stroke: on ? FDZ.col(z, ok ? 'green' : 'orange') : c.line, w: on ? 2.4 : 1 });
        D.text(z.g, name, 18, y + h / 2 + 1, { bl: 'middle', s: 11.5, b: true, c: c.ink });
        if (E.length) cells(E, 82, y + 6, hot, ok === undefined ? 'orange' : 'green'); else D.text(z.g, 'empty', 86, y + h / 2 + 1, { bl: 'middle', s: 11.5, c: c.ink2 });
      };
      D.text(z.g, 'memory', 14, 18, { s: 12, b: true, c: c.ink2 });
      row(26, 40, 'memtable', Object.entries(f.mem).map(([a, b]) => [+a, b]).sort((a, b) => a[0] - b[0]), f.look === 'mem', f.look === 'mem' ? f.ok : undefined, f.look !== undefined ? f.find : f.hot);
      D.text(z.g, 'disk, newest file on top', 14, 88, { s: 12, b: true, c: c.ink2 });
      let y = 96;
      f.files.forEach((F, i) => {
        const h = F.length > 12 ? 72 : 40, on = f.look === i;
        if (y + h > 322) return;
        row(y, h, f.fin ? 'merged' : 'file ' + (f.files.length - i), F, on || (f.newf && i === 0), on ? f.ok : f.newf ? true : undefined, on ? f.find : undefined);
        y += h + 6;
      });
      if (f.fin) FDZ.banner(z, f.val === undefined ? `Key ${f.p.find} was not found after ${f.looked} looks` : `Key ${f.p.find} = v${f.val}, found after ${f.looked} look${f.looked === 1 ? '' : 's'}`, f.val !== undefined);
    }
  });
})();

/* =====================================================================================================
   3.3  A B+tree grows: insert, overflow, split, and a new root
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const CAP = 3;
  CW.trace('sdbtree', {
    title: 'A B-tree grows by splitting pages',
    sub: 'Type numbers in the order in which they are inserted. A page holds at most three numbers. When a fourth one arrives, the page splits into two halves and the page above gets one more signpost.',
    ask: 'A sorted book is full, and a new entry belongs on page 12. Do you have to move everything after it?',
    rule: 'FULL PAGE: SPLIT IT IN TWO AND TELL THE PAGE ABOVE.  ALL LEAVES STAY ON ONE LEVEL',
    take: f => { const l = f[f.length - 1]; return `${l.keys} numbers live in ${l.leaves} leaf pages on ${l.depth} level${l.depth > 1 ? 's' : ''}, and ${l.splits} page${l.splits === 1 ? '' : 's'} had to be split. The leaves are ${SDZ.r(l.keys / (l.leaves * CAP) * 100, 0)} percent full. A split touches only the page, its new twin and the page above.`; },
    W: 660, H: 380,
    params: [{ k: 'keys', label: 'Numbers to insert (1 to 99)', type: 'text', v: '30 10 50 20 40 25 60 70 80 15' }],
    tips: [
      { t: 'Play the default. Watch the fourth number: the only page is full, splits, and a root appears above.', set: { keys: '30 10 50 20 40 25 60 70 80 15' }, play: true },
      { t: 'Insert growing numbers. All of the work happens at the right edge.', set: { keys: '10 20 30 40 50 60 70 80 90' }, play: true },
      { t: 'Enough numbers to split the root itself. The tree grows at the top and not at the bottom.', set: { keys: '10 20 30 40 50 60 70 80 90 95 97 98 99' }, play: true }
    ],
    code: {
      python: `def insert(key):
@down     leaf = walk_down_from_root(key)
@put     leaf.insert_sorted(key)
@over     if len(leaf) > CAPACITY:
@split         left, right = halves(leaf)
@up         parent.add(first_key(right), right)
@pover         # the parent may be too full now and splits in the same way
@root     # a root that splits gets a new root above it`
    },
    frames(p) {
      const K = SDT.ints(p.keys, 1, 99, 'Numbers', 14);
      if (new Set(K).size !== K.length) throw new Error('Each number may appear only once.');
      let root = { k: [] }, splits = 0; const fr = [];
      const snap = o => { const cl = n => ({ k: n.k.slice(), id: n.id, c: n.c && n.c.map(cl) }); fr.push({ t: cl(root), ...o }); };
      let id = 0; root.id = id++;
      snap({ say: 'The tree is one empty page. This page is the root and a leaf at the same time.', calc: 'room for 3 numbers', line: [] });
      K.forEach((key, n) => {
        const path = []; let x = root;
        while (x.c) { path.push(x); let i = 0; while (i < x.k.length && key >= x.k[i]) i++; x = x.c[i]; }
        x.k.push(key); x.k.sort((a, b) => a - b);
        const over = x.k.length > CAP;
        snap({ key, on: path.map(q => q.id).concat(x.id), bad: over ? x.id : -1, say: `${key} belongs into the page with ${x.k.filter(v => v !== key).join(', ') || 'nothing yet'}. ${path.length ? 'The signposts above led there. ' : ''}${over ? 'Now the page has four numbers, one too many.' : 'There is room, so nothing else changes.'}`, calc: `insert ${key}: ${x.k.length} of ${CAP}${over ? ' ✗' : ''}`, line: over ? ['down', 'put', 'over'] : ['down', 'put'] });
        let node = x;
        while (node.k.length > CAP) {
          splits++; let sep, right;
          if (node.c) { sep = node.k[2]; right = { id: id++, k: node.k.slice(3), c: node.c.slice(3) }; node.k = node.k.slice(0, 2); node.c = node.c.slice(0, 3); }
          else { right = { id: id++, k: node.k.slice(2) }; node.k = node.k.slice(0, 2); sep = right.k[0]; }
          let par = path.pop(), nr = false;
          if (!par) { par = { id: id++, k: [sep], c: [node, right] }; root = par; nr = true; }
          else { const i = par.c.indexOf(node); par.k.splice(i, 0, sep); par.c.splice(i + 1, 0, right); }
          const po = par.k.length > CAP;
          snap({ on: [node.id, right.id, par.id], bad: po ? par.id : -1, say: `The page splits into two halves${node.c ? '' : `, ${node.k.join(', ')} and ${right.k.join(', ')}`}. The page above gets the signpost ${sep}: everything from ${sep} on is to the right.${nr ? ' There was no page above, so a new root is made and the tree is one level higher.' : ''}${po ? ' Now that page is too full as well.' : ''}`, calc: `split, signpost ${sep}${nr ? ', new root' : ''}`, line: nr ? ['split', 'up', 'root'] : po ? ['split', 'up', 'pover'] : ['split', 'up'] });
          node = par;
        }
      });
      let leaves = 0, depth = 1; const w = (n, d) => { depth = Math.max(depth, d); if (n.c) n.c.forEach(q => w(q, d + 1)); else leaves++; }; w(root, 1);
      snap({ fin: true, on: [], say: `All ${K.length} numbers are stored. A search needs ${depth} page${depth > 1 ? 's' : ''}, whatever number you look for.`, calc: `${leaves} leaves, ${depth} level${depth > 1 ? 's' : ''}, ${splits} splits`, line: [] });
      return fr.map(f => Object.assign(f, { keys: K.length, leaves, depth, splits }));
    },
    paint(z, f) {
      const c = z.col, leaves = []; const lev = {};
      const walk = (n, d) => { n.d = d; if (n.c) n.c.forEach(q => walk(q, d + 1)); else leaves.push(n); (lev[d] = lev[d] || []).push(n); };
      walk(f.t, 0);
      const H = Object.keys(lev).length, gap = 10, w = Math.min(120, (632 - gap * (leaves.length - 1)) / leaves.length);
      const x0 = (660 - (leaves.length * w + (leaves.length - 1) * gap)) / 2;
      leaves.forEach((n, i) => { n.x = x0 + i * (w + gap); n.w = w; });
      for (let d = H - 2; d >= 0; d--) lev[d].forEach(n => { const a = n.c[0], b = n.c[n.c.length - 1]; n.w = Math.max(70, n.k.length * 32 + 12); n.x = (a.x + b.x + b.w) / 2 - n.w / 2; });
      const Y = d => 40 + d * 92;
      const dr = n => {
        if (n.c) n.c.forEach(q => { D.line(z.g, n.x + n.w / 2, Y(n.d) + 40, q.x + q.w / 2, Y(q.d), f.on && f.on.includes(n.id) && f.on.includes(q.id) ? FDZ.col(z, 'accent') : c.line, f.on && f.on.includes(n.id) && f.on.includes(q.id) ? 2.4 : 1.2); dr(q); });
        const on = f.on && f.on.includes(n.id), bad = f.bad === n.id;
        MLZ.rr(z.g, n.x, Y(n.d), n.w, 40, 8, { fill: bad ? FDZ.tint(z, 'red', 0.3) : on ? FDZ.tint(z, n.c ? 'purple' : 'accent', 0.24) : c.surf, stroke: bad ? FDZ.col(z, 'red') : on ? FDZ.col(z, n.c ? 'purple' : 'accent') : c.line, w: on || bad ? 2.2 : 1.2 });
        const s = Math.min(14, (n.w - 6) / Math.max(1, n.k.length) * 0.62);
        n.k.forEach((k, i) => D.text(z.g, String(k), n.x + n.w * (i + 0.5) / n.k.length, Y(n.d) + 21, { a: 'center', bl: 'middle', s, b: k === f.key, c: c.ink }));
      };
      dr(f.t);
      D.text(z.g, H > 1 ? 'top: signposts, bottom: the leaf pages with all numbers' : 'one page, root and leaf at once', 14, 22, { s: 11.5, c: c.ink2 });
      if (f.fin) FDZ.banner(z, `${f.leaves} leaf pages on ${f.depth} level${f.depth > 1 ? 's' : ''}`, true);
    }
  });
})();

/* =====================================================================================================
   3.3  Write ahead log: crash at any moment and recover
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const EV = [
    { k: 'log', t: 'T1: a 5 → 4', set: ['a', 4], tx: 1, say: 'Transaction 1 takes 1 from account a. The change goes into the log and into the page in memory. The page on disk is still old.' },
    { k: 'log', t: 'T1: b 3 → 4', set: ['b', 4], tx: 1, say: 'Transaction 1 gives 1 to account b. Again one line in the log, and the page in memory.' },
    { k: 'commit', t: 'T1: COMMIT', tx: 1, say: 'COMMIT writes one more line and forces the log onto the disk. Only then does the database answer yes.' },
    { k: 'page', p: 'a', say: 'Some time later the page of account a is written to its place. The page of b is still waiting in memory.' },
    { k: 'log', t: 'T2: a 4 → 1', set: ['a', 1], tx: 2, say: 'Transaction 2 takes 3 from account a.' },
    { k: 'log', t: 'T2: b 4 → 7', set: ['b', 7], tx: 2, say: 'Transaction 2 gives 3 to account b. It has not committed yet.' },
    { k: 'commit', t: 'T2: COMMIT', tx: 2, say: 'Transaction 2 commits. The log is safe on the disk, and the pages are old again.' },
    { k: 'page', p: 'ab', say: 'A checkpoint writes all changed pages to their places. From now on the older lines of the log are not needed for recovery.' }
  ];
  CW.trace('sdwal', {
    title: 'Crash whenever you like',
    sub: 'Two transfers between the accounts a and b, which hold 8 together. Choose after which event the power fails, and whether the database has a log. Each Step is one event, then come the crash and the recovery.',
    ask: 'The database said yes, and one second later the power went out. The changed page had not been written yet. How can the change still be there?',
    rule: 'LOG FIRST, PAGE LATER.  AFTER A CRASH: REPEAT WHAT WAS COMMITTED',
    take: f => { const l = f[f.length - 1]; return l.good ? (l.p.log === 'yes' ? 'The log told the whole story. Every confirmed transfer is there, and the unfinished one left no trace.' : 'It went well by luck, because the pages happened to be on the disk. Try another moment.') : `Without a log the disk shows a = ${l.disk.a} and b = ${l.disk.b}, together ${l.disk.a + l.disk.b} in place of 8, or a confirmed transfer is missing.`; },
    W: 660, H: 410,
    params: [
      { k: 'at', label: 'The power fails after event', min: 1, max: 8, v: 4 },
      { k: 'log', label: 'Recovery', type: 'select', v: 'yes', opts: [['yes', 'With the log'], ['no', 'Without a log, only the pages']] }
    ],
    tips: [
      { t: 'Crash after event 4 with a log. Page b was never written, and the log repairs it.', set: { at: 4, log: 'yes' }, play: true },
      { t: 'The same crash without a log. One half of the transfer is on the disk.', set: { at: 4, log: 'no' }, play: true },
      { t: 'Crash after event 6. Transaction 2 never committed, so recovery leaves it out.', set: { at: 6, log: 'yes' }, play: true }
    ],
    code: {
      python: `def change(tx, page, value):
@log     log.append((tx, page, value))
@mem     memory[page] = value

def commit(tx):
@com     log.append((tx, "COMMIT"))
@sync     log.fsync()                    # wait for the disk
@yes     return "yes"

@page # later, in the background: disk[page] = memory[page]

def recover():
@who     done = {tx for tx, what in log if what == "COMMIT"}
@redo     for tx, page, value in log:
@if         if tx in done: disk[page] = value`
    },
    frames(p) {
      let mem = { a: 5, b: 3 }, disk = { a: 5, b: 3 }, log = []; const fr = [];
      const add = o => fr.push({ mem: mem && { ...mem }, disk: { ...disk }, log: log.map(l => ({ ...l })), ...o });
      add({ say: 'Account a holds 5 and account b holds 3. Memory and disk agree.', calc: 'a + b = 8', line: [] });
      let conf = { a: 5, b: 3 };
      EV.slice(0, p.at).forEach((e, i) => {
        if (e.set) { log.push({ t: e.t, tx: e.tx, set: e.set }); mem[e.set[0]] = e.set[1]; }
        if (e.k === 'commit') { log.push({ t: e.t, tx: e.tx, com: true }); log.forEach(l => { l.safe = true; }); conf = { ...mem }; }
        if (e.k === 'page') for (const q of e.p) disk[q] = mem[q];
        add({ ev: e.k, pg: e.p || (e.set && e.set[0]), say: `${e.say}`, calc: `${i + 1}. ${e.t || 'write page ' + e.p.split('').join(' and ')}`, line: e.k === 'log' ? ['log', 'mem'] : e.k === 'commit' ? ['com', 'sync', 'yes'] : 'page' });
      });
      mem = null;
      log = log.filter(l => l.safe);
      add({ crash: true, say: 'The power fails. Everything in memory is gone, also the last lines of the log if they had not been forced to the disk.', calc: 'crash', line: [] });
      if (p.log === 'yes') {
        const done = new Set(log.filter(l => l.com).map(l => l.tx));
        log.filter(l => l.set).forEach(l => { if (done.has(l.tx)) { disk[l.set[0]] = l.set[1]; add({ redo: l.t, pg: l.set[0], say: `Recovery repeats the line ${l.t}. Its transaction has a COMMIT in the log.`, calc: `disk ${l.set[0]} = ${l.set[1]}`, line: ['who', 'redo', 'if'] }); } });
        if (!done.size) add({ say: 'Recovery finds no COMMIT in the log. Nothing was confirmed, so nothing has to be repeated.', calc: 'nothing to repeat', line: ['who'] });
      }
      const good = disk.a === conf.a && disk.b === conf.b;
      add({ fin: true, say: good ? `The disk shows a = ${disk.a} and b = ${disk.b}. This is exactly what was confirmed.` : `The disk shows a = ${disk.a} and b = ${disk.b}. Confirmed were a = ${conf.a} and b = ${conf.b}.`, calc: `a + b = ${disk.a + disk.b}${good ? ' ✓' : ' ✗'}`, line: [] });
      return fr.map(f => Object.assign(f, { good, p: { ...p }, disk2: disk })).map(f => f);
    },
    paint(z, f) {
      const c = z.col;
      const box = (x, y, t, V, col, gone) => {
        D.text(z.g, t, x, y - 8, { s: 12.5, b: true, c: c.ink });
        ['a', 'b'].forEach((k, i) => {
          const on = f.pg && f.pg.includes(k) && ((col === 'orange' && f.ev === 'log') || (col === 'green' && (f.ev === 'page' || f.redo)));
          MLZ.rr(z.g, x + i * 100, y, 92, 56, 9, { fill: on ? FDZ.tint(z, col, 0.32) : gone ? c.bg : c.surf, stroke: on ? FDZ.col(z, col) : c.line, w: on ? 2.4 : 1.2, dash: gone ? [5, 4] : undefined });
          D.text(z.g, 'page ' + k, x + i * 100 + 8, y + 16, { s: 10.5, c: c.ink2 });
          D.text(z.g, gone ? 'lost' : String(V[k]), x + i * 100 + 46, y + 40, { a: 'center', s: gone ? 13 : 18, b: true, c: gone ? c.ink2 : c.ink });
        });
      };
      box(14, 38, 'memory, quick and forgetful', f.mem || {}, 'orange', !f.mem);
      box(14, 150, 'pages on disk', f.disk, 'green');
      D.text(z.g, `together on disk: ${f.disk.a + f.disk.b}`, 14, 230, { s: 12, b: true, c: f.disk.a + f.disk.b === 8 ? c.ink : c.red });
      const lx = 250; D.text(z.g, f.p.log === 'yes' ? 'log on disk, written line by line' : 'what the log would have said', lx, 30, { s: 12.5, b: true, c: c.ink });
      if (!f.log.length) D.text(z.g, 'empty', lx, 56, { s: 12, c: c.ink2 });
      f.log.forEach((l, i) => {
        const y = 38 + i * 33, on = f.redo === l.t, nw = i === f.log.length - 1 && (f.ev === 'log' || f.ev === 'commit');
        MLZ.rr(z.g, lx, y, 396, 28, 6, { fill: on ? FDZ.tint(z, 'green', 0.34) : nw ? FDZ.tint(z, 'orange', 0.26) : l.com ? FDZ.tint(z, 'purple', 0.16) : c.surf, stroke: on ? FDZ.col(z, 'green') : c.line, w: on ? 2 : 1 });
        D.text(z.g, l.t, lx + 12, y + 15, { bl: 'middle', s: 12.5, b: true, c: f.p.log === 'yes' ? c.ink : c.ink2 });
        D.text(z.g, l.safe ? 'safe on disk' : 'not forced yet', lx + 384, y + 15, { a: 'right', bl: 'middle', s: 11, c: c.ink2 });
      });
      if (f.crash) { MLZ.rr(z.g, 230, 308, 200, 42, 10, { fill: FDZ.tint(z, 'red', 0.3), stroke: FDZ.col(z, 'red'), w: 2.4 }); D.text(z.g, 'the power fails', 330, 330, { a: 'center', bl: 'middle', s: 14, b: true, c: c.ink }); }
      if (f.fin) FDZ.banner(z, f.good ? 'Exactly what was confirmed' : 'Confirmed work is missing or half done', f.good);
    }
  });
})();

/* =====================================================================================================
   3.3  Row layout against column layout: which blocks does a question read
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const C = ['id', 'day', 'land', 'sum'];
  const R = [[1, 'Mo', 'IN', 40], [2, 'Mo', 'IN', 25], [3, 'Mo', 'DE', 90], [4, 'Tu', 'IN', 15], [5, 'Tu', 'US', 70], [6, 'Tu', 'IN', 60]];
  CW.trace('sdrowcol', {
    title: 'The same table, laid out by rows or by columns',
    sub: 'Six orders with four columns make 24 values. The disk is read in blocks of six values. Choose a layout and a question. Each Step reads or writes one block.',
    ask: 'A report adds up one column of a table with a hundred columns. Why does it read the other ninety nine?',
    rule: 'BY ROWS: ONE ORDER IS TOGETHER.  BY COLUMNS: ONE COLUMN IS TOGETHER',
    take: f => { const l = f[f.length - 1]; return `This took ${l.B.length} of 4 blocks${l.p.lay === 'col' ? ' in the column layout' : ' in the row layout'}. ${l.p.q === 'sum' || l.p.q === 'land' ? 'Reports touch few columns of many rows, and the column layout is made for them.' : 'Work on one order touches all columns of one row, and the row layout is made for it.'}`; },
    W: 660, H: 390,
    params: [
      { k: 'lay', label: 'Layout on disk', type: 'select', v: 'row', opts: [['row', 'Row after row'], ['col', 'Column after column']] },
      { k: 'q', label: 'Question', type: 'select', v: 'sum', opts: [['sum', 'Total of sum'], ['land', 'Total of sum for land = IN'], ['one', 'Show order 2'], ['add', 'Change order 2 completely']] }
    ],
    tips: [
      { t: 'The total with rows. All four blocks are read for six numbers.', set: { lay: 'row', q: 'sum' }, play: true },
      { t: 'The total with columns. One block has them all.', set: { lay: 'col', q: 'sum' }, play: true },
      { t: 'One whole order with columns. Now every block is needed.', set: { lay: 'col', q: 'one' }, play: true }
    ],
    code: {
      sql: `@sum SELECT sum(sum) FROM orders;
@land SELECT sum(sum) FROM orders WHERE land = 'IN';
@one SELECT * FROM orders WHERE id = 2;
@add UPDATE orders SET day = 'We', land = 'BR', sum = 33 WHERE id = 2;`
    },
    frames(p) {
      const cells = []; if (p.lay === 'row') R.forEach((r, i) => r.forEach((v, j) => cells.push([i, j, v]))); else C.forEach((_, j) => R.forEach((r, i) => cells.push([i, j, r[j]])));
      const need = ([i, j]) => p.q === 'sum' ? j === 3 : p.q === 'land' ? j >= 2 : i === 1;
      const B = [0, 1, 2, 3].filter(b => cells.slice(b * 6, b * 6 + 6).some(need));
      const nd = cells.filter(need).length, fr = [{ n: 0, say: `The table lies on the disk ${p.lay === 'row' ? 'row after row, each order in one piece' : 'column after column, all values of one kind together'}.`, calc: '24 values, 4 blocks', line: p.q }];
      B.forEach((b, i) => { const u = cells.slice(b * 6, b * 6 + 6).filter(need); fr.push({ n: i + 1, say: `Block ${b + 1} is ${p.q === 'add' ? 'read and written again' : 'read'}. ${u.length} of its 6 values ${u.length === 1 ? 'is' : 'are'} needed: ${u.map(x => x[2]).join(', ')}.`, calc: `block ${b + 1}: ${u.length} of 6 useful`, line: p.q }); });
      const res = p.q === 'sum' ? 'The total is ' + R.reduce((a, r) => a + r[3], 0) + '.' : p.q === 'land' ? 'The total for IN is ' + R.filter(r => r[2] === 'IN').reduce((a, r) => a + r[3], 0) + '.' : p.q === 'one' ? 'The order is complete.' : 'The order is changed.';
      fr.push({ n: B.length, fin: true, say: `${res} We moved ${B.length * 6} values to use ${nd} of them.`, calc: `${nd} ÷ ${B.length * 6} = ${SDZ.r(nd / (B.length * 6) * 100, 0)} percent useful`, line: p.q });
      return fr.map(f => Object.assign(f, { cells, B, p: { ...p }, need }));
    },
    paint(z, f) {
      const c = z.col, col = ['purple', 'accent', 'green', 'orange'];
      SDT.table(z, 14, 34, 'the table orders', C.map(n => [n, 62]), R, { rh: 20 });
      C.forEach((n, j) => { MLZ.rr(z.g, 330, 44 + j * 26, 16, 16, 4, { fill: FDZ.col(z, col[j]) }); D.text(z.g, ['id, the order number', 'day', 'land, the country', 'sum, the amount'][j], 354, 57 + j * 26, { s: 12, c: c.ink }); });
      D.text(z.g, 'the disk, 4 blocks of 6 values', 14, 200, { s: 12.5, b: true, c: c.ink });
      const done = f.B.slice(0, f.n), now = f.n && !f.fin ? f.B[f.n - 1] : -1;
      for (let b = 0; b < 4; b++) {
        const x = 14 + (b % 2) * 320, y = 210 + Math.floor(b / 2) * 66, on = done.includes(b);
        MLZ.rr(z.g, x, y, 310, 58, 9, { fill: on ? FDZ.tint(z, 'orange', 0.12) : c.bg, stroke: now === b ? FDZ.col(z, 'red') : on ? FDZ.col(z, 'orange') : c.line, w: now === b ? 2.8 : on ? 2 : 1 });
        D.text(z.g, 'block ' + (b + 1), x + 8, y + 14, { s: 10, c: c.ink2 });
        f.cells.slice(b * 6, b * 6 + 6).forEach((q, j) => {
          const u = f.need(q) && on;
          MLZ.rr(z.g, x + 8 + j * 50, y + 20, 45, 30, 5, { fill: FDZ.tint(z, col[q[1]], u ? 0.55 : 0.2), stroke: u ? c.ink : c.line, w: u ? 2 : 0.8 });
          D.text(z.g, String(q[2]), x + 30 + j * 50, y + 36, { a: 'center', bl: 'middle', s: 12.5, b: u, c: c.ink });
        });
      }
      if (f.fin) FDZ.banner(z, `${f.B.length} of 4 blocks`, f.B.length <= 2);
    }
  });
})();

/* =====================================================================================================
   3.4  A number on its way into bytes: groups of seven bits, and a tag in front
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdvarint', {
    title: 'A number becomes a few bytes',
    sub: 'Protocol Buffers write a small number in one byte and a large one in more. Type a number and the number of its field. Each Step does one part of the work.',
    ask: 'Most numbers in real messages are small. Why should the number 5 take as much room as a number with eighteen digits?',
    rule: 'SEVEN BITS IN EACH BYTE. THE TOP BIT SAYS WHETHER MORE FOLLOWS',
    take: f => { const l = f[f.length - 1]; return `The value takes ${l.by.length} byte${l.by.length === 1 ? '' : 's'} and the tag ${l.tag.length}. The tag holds the number of the field and never its name, so the names cost nothing and the numbers must never change.`; },
    W: 660, H: 380,
    params: [
      { k: 'n', label: 'Value', min: 0, max: 2000000, v: 150 },
      { k: 'f', label: 'Number of the field', min: 1, max: 30, v: 1 }
    ],
    tips: [
      { t: 'The example from the documentation: 150 in field 1.', set: { n: 150, f: 1 }, play: true },
      { t: 'A small value needs one byte for itself and one for the tag.', set: { n: 5, f: 1 }, play: true },
      { t: 'Field number 16 makes the tag one byte longer, in every message.', set: { n: 5, f: 16 }, play: true }
    ],
    code: {
      python: `def varint(n):
    out = bytearray()
@more     while n > 127:
@seven         out.append(n & 127 | 128)   # seven bits, more follows
@shift         n >>= 7
@last     out.append(n)                   # the last group, top bit 0
    return bytes(out)

@tag tag = varint(field_number << 3 | 0)   # 0 stands for varint
@msg message = tag + varint(value)`
    },
    frames(p) {
      const enc = n => { const o = []; while (n > 127) { o.push((n & 127) | 128); n = Math.floor(n / 128); } o.push(n); return o; };
      const by = enc(p.n), tag = enc(p.f * 8), bits = p.n.toString(2), g = by.map(b => (b & 127).toString(2).padStart(7, '0'));
      const B = { by, tag, bits, g, p: { ...p } }, fr = [], hx = a => a.map(b => b.toString(16).padStart(2, '0')).join(' ');
      const add = o => fr.push({ ...B, ...o });
      add({ st: 0, say: `The value ${p.n} is ${bits} in binary. These are ${bits.length} bit${bits.length === 1 ? '' : 's'}.`, calc: `${p.n} = ${bits}`, line: [] });
      add({ st: 1, say: `We cut the bits into groups of seven, beginning on the right. ${g.length === 1 ? 'One group is enough.' : `There are ${g.length} groups.`} Empty places on the left are filled with 0.`, calc: g.slice().reverse().join(' | '), line: 'seven' });
      by.forEach((b, i) => add({ st: 2, i, say: i < by.length - 1 ? `Byte ${i + 1} takes the group ${g[i]}, the lowest one that is left. Its top bit is 1, which says that more bytes follow.` : `Byte ${i + 1} takes the group ${g[i]}. Its top bit is 0, so the reader knows that the number ends here.`, calc: `${b.toString(2).padStart(8, '0')} = ${b.toString(16).padStart(2, '0')} in hex`, line: i < by.length - 1 ? ['more', 'seven', 'shift'] : 'last' }));
      add({ st: 3, say: `A tag goes in front. It is the number of the field, ${p.f}, shifted by three bits, and the three bits hold the kind of the value. ${tag.length > 1 ? 'From field number 16 on the tag needs two bytes.' : 'Up to field number 15 it fits into one byte.'}`, calc: `${p.f} × 8 + 0 = ${p.f * 8} → ${hx(tag)}`, line: 'tag' });
      add({ st: 4, fin: true, say: `The message is ${hx(tag.concat(by))}, ${tag.length + by.length} bytes. As JSON with the name amount it would be ${('{"amount":' + p.n + '}').length} bytes.`, calc: hx(tag.concat(by)), line: 'msg' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, G = f.g.slice().reverse(), hx = b => b.toString(16).padStart(2, '0');
      D.text(z.g, `the value ${f.p.n} in binary${f.st ? ', cut into groups of seven' : ''}`, 14, 24, { s: 12.5, b: true, c: c.ink });
      const cur = f.st === 2 ? G.length - 1 - f.i : -1;
      if (!f.st) f.bits.split('').forEach((b, i) => { MLZ.rr(z.g, 14 + i * 27, 36, 24, 34, 5, { fill: FDZ.tint(z, 'accent', b === '1' ? 0.34 : 0.1), stroke: c.line }); D.text(z.g, b, 26 + i * 27, 54, { a: 'center', bl: 'middle', s: 14, b: true, c: c.ink }); });
      else G.forEach((g, k) => { const x = 14 + k * 206; MLZ.rr(z.g, x, 34, 196, 38, 7, { fill: cur === k ? FDZ.tint(z, 'orange', 0.26) : c.bg, stroke: cur === k ? FDZ.col(z, 'orange') : c.line, w: cur === k ? 2.4 : 1.2 }); g.split('').forEach((b, i) => D.text(z.g, b, x + 20 + i * 26, 54, { a: 'center', bl: 'middle', s: 15, b: b === '1', c: c.ink })); });
      D.text(z.g, 'bytes of the value, lowest group first', 14, 112, { s: 12.5, b: true, c: c.ink });
      f.by.forEach((b, k) => {
        if (f.st < 2 || (f.st === 2 && k > f.i)) return; const x = 14 + k * 206, s = b.toString(2).padStart(8, '0'), on = f.st === 2 && k === f.i;
        MLZ.rr(z.g, x, 122, 196, 58, 7, { fill: c.surf, stroke: on ? FDZ.col(z, 'orange') : c.line, w: on ? 2.4 : 1.2 });
        s.split('').forEach((q, i) => { MLZ.rr(z.g, x + 6 + i * 23, 128, 21, 26, 4, { fill: FDZ.tint(z, i ? 'accent' : 'purple', i ? 0.14 : 0.4) }); D.text(z.g, q, x + 16.5 + i * 23, 142, { a: 'center', bl: 'middle', s: 13, b: true, c: c.ink }); });
        D.text(z.g, `${hx(b)} in hex, ${b > 127 ? 'more follows' : 'the end'}`, x + 98, 168, { a: 'center', bl: 'middle', s: 11, c: c.ink2 });
      });
      D.text(z.g, 'the message', 14, 222, { s: 12.5, b: true, c: c.ink });
      if (f.st >= 3) f.tag.concat(f.st === 4 ? f.by : []).forEach((b, i) => { const t = i < f.tag.length; MLZ.rr(z.g, 14 + i * 70, 232, 62, 44, 7, { fill: FDZ.tint(z, t ? 'green' : 'accent', 0.26), stroke: FDZ.col(z, t ? 'green' : 'accent'), w: 1.6 }); D.text(z.g, hx(b), 45 + i * 70, 250, { a: 'center', bl: 'middle', s: 16, b: true, c: c.ink }); D.text(z.g, t ? 'tag' : 'value', 45 + i * 70, 267, { a: 'center', bl: 'middle', s: 10, c: c.ink2 }); });
      else D.text(z.g, 'not ready yet', 14, 250, { s: 12, c: c.ink2 });
      if (f.fin) FDZ.banner(z, `${f.tag.length + f.by.length} bytes`, true);
    }
  });
})();

/* =====================================================================================================
   3.4  Avro: walk through the bytes with the writer's schema, answer in the reader's shape
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const S = {
    v1: [['id', 'int'], ['name', 'string']],
    city: [['id', 'int'], ['name', 'string'], ['city', 'string', 'unknown']],
    short: [['name', 'string']],
    swap: [['name', 'string'], ['id', 'int']],
    age: [['id', 'int'], ['name', 'string'], ['age', 'int']]
  };
  CW.trace('sdavro', {
    title: 'Two schemas read one message',
    sub: 'The writer used the schema on the left. The bytes carry no names at all. The reader walks through them with the schema of the writer and then fills in its own schema on the right.',
    ask: 'The bytes contain neither names nor numbers of fields. How can a program with a newer schema still read them?',
    rule: "READ WITH THE WRITER'S SCHEMA. ANSWER IN THE READER'S SCHEMA. MATCH BY NAME",
    take: f => { const l = f[f.length - 1]; return l.bad ? 'The reader wants a field that the writer never wrote, and it has no default. Reading fails, and this is why new fields need defaults.' : 'Fields are matched by their names. A field that only the writer has is skipped, and a field that only the reader has gets its default.'; },
    W: 660, H: 380,
    params: [
      { k: 'id', label: 'id', min: 0, max: 63, v: 27 },
      { k: 'name', label: 'name (up to 6 letters)', type: 'text', v: 'Asha' },
      { k: 'r', label: 'Schema of the reader', type: 'select', v: 'city', opts: [['v1', 'The same'], ['city', 'A new field city with a default'], ['age', 'A new field age without a default'], ['short', 'Only the name'], ['swap', 'Another order']] }
    ],
    tips: [
      { t: 'The reader is newer and knows a city. The default fills the gap.', set: { id: 27, name: 'Asha', r: 'city' }, play: true },
      { t: 'The new field has no default, and reading fails.', set: { id: 27, name: 'Asha', r: 'age' }, play: true },
      { t: 'The reader wants the fields in another order. It does not matter, because names are compared.', set: { id: 27, name: 'Asha', r: 'swap' }, play: true }
    ],
    code: {
      python: `def read(data, writer, reader):
@walk     for name, kind in writer:            # the order of the bytes
@take         found[name] = next_value(data, kind)
@each     for name, kind, default in reader:
@has         if name in found:   result[name] = found[name]
@def         elif default given: result[name] = default
@err         else:               raise SchemaError(name)`
    },
    frames(p) {
      const nm = String(p.name); if (!/^[A-Za-z]{1,6}$/.test(nm)) throw new Error('Type a name of 1 to 6 letters without accents.');
      const R = S[p.r], W = S.v1, bytes = [[p.id * 2, 'id'], [nm.length * 2, 'len']].concat(nm.split('').map(ch => [ch.charCodeAt(0), 'name', ch]));
      const vals = { id: p.id, name: nm }, fr = [], h = b => b.toString(16).padStart(2, '0'); let found = {}, res = {}, bad = false;
      const add = o => fr.push({ found: { ...found }, res: { ...res }, ...o });
      add({ say: `The message has ${bytes.length} bytes. There is no name of a field in it, only values one after another.`, calc: bytes.map(b => h(b[0])).join(' '), line: [] });
      found.id = p.id; add({ w: 0, b: [0, 0], say: `The writer's schema says that an int comes first. The byte ${h(p.id * 2)} is ${p.id * 2}. Avro doubles numbers that are not negative, so the value is ${p.id}.`, calc: `${p.id * 2} ÷ 2 = ${p.id}`, line: ['walk', 'take'] });
      found.name = nm; add({ w: 1, b: [1, bytes.length - 1], say: `Next comes a string. The byte ${h(nm.length * 2)} gives its length, ${nm.length}, and then the letters follow.`, calc: `length ${nm.length} → ${nm}`, line: ['walk', 'take'] });
      R.forEach((q, i) => {
        if (bad) return;
        if (q[0] in found) { res[q[0]] = vals[q[0]]; add({ r: i, say: `The reader wants ${q[0]}. The writer had a field with this name, so the value is taken over.`, calc: `${q[0]} = ${vals[q[0]]}`, line: ['each', 'has'] }); }
        else if (q.length > 2) { res[q[0]] = q[2]; add({ r: i, d: true, say: `The reader wants ${q[0]}, which the writer did not know. The default ${q[2]} steps in.`, calc: `${q[0]} = ${q[2]} (default)`, line: ['each', 'def'] }); }
        else { bad = true; add({ r: i, x: true, say: `The reader wants ${q[0]}, the writer did not know it, and there is no default. The reader has to give up.`, calc: `${q[0]}: no value ✗`, line: ['each', 'err'] }); }
      });
      const skipped = W.filter(w => !R.some(q => q[0] === w[0])).map(w => w[0]);
      add({ fin: true, say: bad ? 'Reading failed. The message is fine, but these two schemas do not fit together.' : `The record is complete in the shape of the reader.${skipped.length ? ` The field ${skipped.join(', ')} was read and dropped.` : ''}`, calc: bad ? 'error' : JSON.stringify(res), line: [] });
      return fr.map(f => Object.assign(f, { bytes, R, W, bad }));
    },
    paint(z, f) {
      const c = z.col;
      D.text(z.g, 'the bytes of the message', 14, 24, { s: 12.5, b: true, c: c.ink });
      f.bytes.forEach((b, i) => { const on = f.b && i >= f.b[0] && i <= f.b[1]; MLZ.rr(z.g, 14 + i * 58, 34, 52, 42, 7, { fill: on ? FDZ.tint(z, 'orange', 0.32) : c.surf, stroke: on ? FDZ.col(z, 'orange') : c.line, w: on ? 2.2 : 1.2 }); D.text(z.g, b[0].toString(16).padStart(2, '0'), 40 + i * 58, 50, { a: 'center', bl: 'middle', s: 15, b: true, c: c.ink }); D.text(z.g, b[1] === 'name' ? b[2] : b[1] === 'len' ? 'length' : 'number', 40 + i * 58, 67, { a: 'center', bl: 'middle', s: 10, c: c.ink2 }); });
      const side = (x, t, L, hot, V, col) => {
        D.text(z.g, t, x, 112, { s: 12.5, b: true, c: c.ink });
        L.forEach((q, i) => { const y = 122 + i * 58, on = hot === i, bad = on && f.x; MLZ.rr(z.g, x, y, 300, 50, 8, { fill: on ? FDZ.tint(z, bad ? 'red' : f.d ? 'purple' : col, 0.26) : c.surf, stroke: on ? FDZ.col(z, bad ? 'red' : f.d ? 'purple' : col) : c.line, w: on ? 2.4 : 1.2 });
          D.text(z.g, `${q[0]}: ${q[1]}${q.length > 2 ? ', default ' + q[2] : ''}`, x + 12, y + 18, { bl: 'middle', s: 12, c: c.ink2 });
          D.text(z.g, bad ? 'no value' : q[0] in V ? String(V[q[0]]) : 'waiting', x + 12, y + 37, { bl: 'middle', s: 14, b: q[0] in V, c: q[0] in V || bad ? c.ink : c.ink2 }); });
      };
      side(14, "the writer's schema", f.W, f.w, f.found, 'orange');
      side(346, "the reader's schema", f.R, f.r, f.res, 'green');
      if (f.fin) FDZ.banner(z, f.bad ? 'These schemas do not fit' : 'Read without loss for the reader', !f.bad);
    }
  });
})();

/* =====================================================================================================
   3.4  A rolling update: writers and readers of two versions at the same time
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const CH = { def: ['Add a field with a default', 1, 1], req: ['Add a field without a default', 0, 1], del: ['Remove a field without a default', 1, 0], ren: ['Rename a field', 0, 0] };
  CW.trace('sdrollout', {
    title: 'Old and new at the same time',
    sub: 'Three programs write messages into a queue, and three others read them. They are updated one at a time. A red line is a pair in which the reader cannot understand what the writer sends.',
    ask: 'You have tested the new version, and it works perfectly. Why do errors appear only while you are rolling it out?',
    rule: 'DURING AN UPDATE, EVERY WRITER MUST FIT EVERY READER THAT IS RUNNING',
    take: f => { const l = f[f.length - 1]; return l.worst ? `At the worst moment ${l.worst} of 9 pairs did not fit. A change of this kind needs another order, or several smaller steps.` : 'No pair broke at any moment. This change may be rolled out in this order.'; },
    W: 660, H: 400,
    params: [
      { k: 'ch', label: 'Change of the schema', type: 'select', v: 'def', opts: Object.entries(CH).map(([k, v]) => [k, v[0]]) },
      { k: 'or', label: 'Order of the update', type: 'select', v: 'r', opts: [['r', 'All readers first'], ['w', 'All writers first'], ['m', 'Mixed']] }
    ],
    tips: [
      { t: 'A field with a default is safe in any order.', set: { ch: 'def', or: 'm' }, play: true },
      { t: 'A field without a default, readers first. The new readers cannot live with old messages.', set: { ch: 'req', or: 'r' }, play: true },
      { t: 'The same change with the writers first goes well.', set: { ch: 'req', or: 'w' }, play: true },
      { t: 'Renaming breaks in every order.', set: { ch: 'ren', or: 'w' }, play: true }
    ],
    code: {
      python: `def update(order):
@next     for program in order:
@inst         program.version = "new"
@pairs         for writer in writers:
@fit             for reader in readers:
@bad                 assert reader.can_read(writer.version)

@back # backward compatible: a new reader reads old data
@forw # forward compatible:  an old reader reads new data`
    },
    frames(p) {
      const [nm, back, forw] = CH[p.ch], w = [0, 0, 0], r = [0, 0, 0], O = { r: ['r0', 'r1', 'r2', 'w0', 'w1', 'w2'], w: ['w0', 'w1', 'w2', 'r0', 'r1', 'r2'], m: ['r0', 'w0', 'r1', 'w1', 'r2', 'w2'] }[p.or];
      const ok = (a, b) => a === b || (b ? !!back : !!forw), fr = []; let worst = 0;
      const add = o => { const bad = []; w.forEach((a, i) => r.forEach((b, j) => { if (!ok(a, b)) bad.push([i, j]); })); worst = Math.max(worst, bad.length); fr.push({ w: w.slice(), r: r.slice(), bad, ...o }); return bad.length; };
      add({ say: 'All six programs run the old version and understand each other.', calc: '9 of 9 pairs fit', line: 'pairs' });
      O.forEach(q => {
        const L = q[0] === 'w' ? w : r, i = +q[1]; L[i] = 1; let n = 0; w.forEach(a => r.forEach(b => { if (!ok(a, b)) n++; }));
        const nr = w.includes(0) && r.includes(1), or = w.includes(1) && r.includes(0), all = w.concat(r).every(Boolean);
        const why = n ? (nr && !back && or && !forw ? 'New readers fail on old messages, and old readers fail on new ones.' : nr && !back ? 'New readers fail on the messages of old writers.' : 'Old readers fail on the messages of new writers.') : all ? 'All programs are new now.' : nr && or ? 'Every mixture works.' : nr ? 'New readers understand the old messages.' : or ? 'Old readers understand the new messages.' : '';
        add({ hot: q, say: `${q[0] === 'w' ? 'Writer' : 'Reader'} ${i + 1} gets the new version. ${why}`, calc: `${9 - n} of 9 pairs fit${n ? ' ✗' : ' ✓'}`, line: n ? ['next', 'inst', 'bad', nr && !back ? 'back' : 'forw'] : ['next', 'inst', 'pairs', 'fit'] });
      });
      add({ fin: true, say: worst ? `The update is over. On the way, up to ${worst} pairs did not fit, and their messages failed.${p.or === 'r' && !back ? ' Old messages that still wait in the queue would fail even now.' : ''}` : 'The update is over, and nobody noticed anything.', calc: `worst moment: ${9 - worst} of 9`, line: [] });
      return fr.map(f => Object.assign(f, { worst, nm }));
    },
    paint(z, f) {
      const c = z.col, y = i => 58 + i * 92;
      D.text(z.g, f.nm, 330, 24, { a: 'center', s: 13, b: true, c: c.ink });
      f.w.forEach((_, i) => f.r.forEach((__, j) => { const b = f.bad.some(q => q[0] === i && q[1] === j); D.line(z.g, 174, y(i) + 32, 486, y(j) + 32, b ? FDZ.col(z, 'red') : FDZ.col(z, 'green'), b ? 2.6 : 1.3); }));
      const box = (x, t, L, k) => L.forEach((v, i) => { const on = f.hot === k + i; MLZ.rr(z.g, x, y(i), 160, 64, 10, { fill: FDZ.tint(z, v ? 'purple' : 'accent', on ? 0.42 : 0.18), stroke: FDZ.col(z, v ? 'purple' : 'accent'), w: on ? 3 : 1.6 }); D.text(z.g, `${t} ${i + 1}`, x + 80, y(i) + 26, { a: 'center', bl: 'middle', s: 14, b: true, c: c.ink }); D.text(z.g, v ? 'new version' : 'old version', x + 80, y(i) + 46, { a: 'center', bl: 'middle', s: 11.5, c: c.ink2 }); });
      box(14, 'writer', f.w, 'w'); box(486, 'reader', f.r, 'r');
      if (f.fin) FDZ.banner(z, f.worst ? `Up to ${f.worst} of 9 pairs failed` : 'No failure at any moment', !f.worst);
    }
  });
})();

/* =====================================================================================================
   3.4  Expand, copy, contract: renaming a column under a running system
   ===================================================================================================== */
(() => {
  CW.trace('sdexpand', {
    title: 'Rename a column in small steps',
    sub: 'The column name shall become full_name, while an old and a new version of the program are running. The old one knows only name, the new one only full_name. Leave out a step and see who suffers.',
    ask: 'Renaming a column takes a millisecond. Why do careful teams spend two weeks on it?',
    rule: 'EXPAND, WRITE BOTH, COPY, SWITCH, AND ONLY THEN CONTRACT',
    take: f => { const l = f[f.length - 1]; return l.err ? `There ${l.err === 1 ? 'was 1 problem' : 'were ' + l.err + ' problems'} on the way. Each step of the pattern protects one program that is still running.` : 'At no moment did a program ask for something that was not there. Each step could be stopped or taken back until the last one.'; },
    W: 660, H: 390,
    params: [{ k: 'sk', label: 'What the team does', type: 'select', v: 'no', opts: [['no', 'All steps in order'], ['one', 'Rename in one step'], ['both', 'Forget to write both columns'], ['copy', 'Forget to copy the old rows']] }],
    tips: [
      { t: 'All steps. Watch both columns fill up before the old one goes.', set: { sk: 'no' }, play: true },
      { t: 'Rename in one step. The old program breaks at once.', set: { sk: 'one' }, play: true },
      { t: 'Forget the copy. Nothing fails with an error, but an old name is missing.', set: { sk: 'copy' }, play: true }
    ],
    code: {
      sql: `@one ALTER TABLE person RENAME COLUMN name TO full_name;   -- in one step

@exp ALTER TABLE person ADD COLUMN full_name text;          -- expand
@both CREATE TRIGGER keep_both BEFORE INSERT ON person ...;  -- write both
@copy UPDATE person SET full_name = name WHERE full_name IS NULL;
@sw -- roll out the new program, server by server
@con ALTER TABLE person DROP COLUMN name;                   -- contract`
    },
    frames(p) {
      let R = [[1, 'Asha', undefined], [2, 'Bilal', undefined]], cols = 'n', id = 3, both = false, err = 0; const fr = [];
      const add = o => fr.push({ R: R.map(r => r.slice()), cols, err, ...o });
      const old = nm => {
        if (cols === 'f') { err++; return add({ who: 'old', bad: true, say: `The old program wants to store ${nm} in the column name. This column does not exist any more, and the request fails.`, calc: 'column name does not exist ✗', line: [] }); }
        R.push([id++, nm, both ? nm : undefined]); add({ who: 'old', on: R.length - 1, say: `The old program stores ${nm} in the column name.${both ? ' The trigger fills full_name as well.' : cols === 'b' ? ' Nobody fills full_name.' : ''}`, calc: `name = ${nm}`, line: both ? 'both' : [] });
      };
      const nu = nm => {
        R.push([id++, both ? nm : undefined, nm]); const miss = R.filter(r => r[2] === undefined).length;
        if (miss) err++;
        add({ who: 'new', on: R.length - 1, bad: !!miss, say: `The new program stores ${nm} and shows the list from full_name.${miss ? ` ${miss} name${miss === 1 ? ' is' : 's are'} missing in it, and no error says so.` : ' All names are there.'}`, calc: `${R.length - miss} of ${R.length} names shown${miss ? ' ✗' : ' ✓'}`, line: 'sw' });
      };
      add({ say: 'The table has two rows, and only the old program is running.', calc: 'column: name', line: [] });
      if (p.sk === 'one') {
        R = R.map(r => [r[0], undefined, r[1]]); cols = 'f'; add({ say: 'The column is renamed in one step. It took a millisecond.', calc: 'name → full_name', line: 'one' });
        old('Chen'); nu('Dina');
      } else {
        cols = 'b'; add({ say: 'Expand: a second, empty column is added. The old program does not notice it.', calc: 'columns: name, full_name', line: 'exp' });
        if (p.sk !== 'both') { both = true; add({ say: 'A trigger copies every new value into the other column, whoever writes it.', calc: 'write both', line: 'both' }); }
        old('Chen');
        if (p.sk !== 'copy') { R.forEach(r => { if (r[2] === undefined) r[2] = r[1]; }); add({ copy: true, say: 'The rows from before are copied, in small portions in a real system.', calc: 'full_name = name', line: 'copy' }); }
        old('Dina');
        nu('Emil');
        if (p.sk === 'both') { const m = R.filter(r => r[1] === undefined).length; err++; add({ who: 'old', bad: true, say: `The old program shows its list from name. ${m} name is missing there, because the new program does not fill it.`, calc: `${R.length - m} of ${R.length} names shown ✗`, line: [] }); }
        cols = 'f'; const lost = R.filter(r => r[2] === undefined).length; add({ say: `No old program is left, so the old column is removed.${lost ? ` For ${lost} row${lost === 1 ? '' : 's'} the name is lost for ever.` : ''}`, calc: lost ? `${lost} names lost ✗` : 'contract', line: 'con' });
      }
      add({ fin: true, say: err ? 'The rename is done, and somebody was hurt on the way.' : 'The rename is done, and nobody noticed it.', calc: `${err} problem${err === 1 ? '' : 's'}`, line: [] });
      return fr.map(f => Object.assign(f, { p: { ...p }, err: f.fin ? err : f.err }));
    },
    paint(z, f) {
      const c = z.col, C = [['id', 60]].concat(f.cols !== 'f' ? [['name', 130]] : [], f.cols !== 'n' ? [['full_name', 130]] : []);
      const V = f.R.map(r => [r[0]].concat(f.cols !== 'f' ? [r[1] === undefined ? 'null' : r[1]] : [], f.cols !== 'n' ? [r[2] === undefined ? 'null' : r[2]] : []));
      SDT.table(z, 300, 60, 'the table person', C, V, { rh: 34, on: f.on === undefined ? [] : [f.on], onCol: f.bad ? 'red' : 'green' });
      [['old', 'old program', 'knows only the column name'], ['new', 'new program', 'knows only the column full_name']].forEach(([k, t, q], i) => { const on = f.who === k, B = { x: 14, y: 70 + i * 110, w: 210, h: 66 }; FDZ.node(z, B.x, B.y, B.w, B.h, t, q, { col: on ? (f.bad ? 'red' : 'green') : k === 'old' ? 'accent' : 'purple', on }); if (on) FDZ.link(z, B, { x: 300, y: B.y, w: 10, h: B.h }, '', { col: f.bad ? 'red' : 'green' }); });
      if (f.fin) FDZ.banner(z, f.err ? `${f.err} problem${f.err === 1 ? '' : 's'} on the way` : 'Nobody noticed', !f.err);
    }
  });
})();
