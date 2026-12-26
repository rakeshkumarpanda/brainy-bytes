/* ===== System Design, section 3 Data and storage: animations of chapters 3.3 (storage engines), 3.4 (encoding),
   3.5 (replication), 3.6 (partitioning), 3.7 (databases at scale) and 3.8 (sketches).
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

/* =====================================================================================================
   3.5  The log on two machines: what is confirmed, what is copied, and what a crash destroys
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdreplog', {
    title: 'The log travels to a second machine',
    sub: 'Orders arrive at the primary. Each one becomes a record in its log, and the record is sent to the standby. Choose whether the customer has to wait for the standby, and how far it is behind.',
    ask: 'The shop said thank you for your order. A second later the machine burns down. Is the order safe on the other machine?',
    rule: 'SAFE = CONFIRMED TO THE CUSTOMER AND ALREADY IN THE LOG OF THE STANDBY',
    take: f => { const l = f[f.length - 1]; return l.lost.length ? `The customers had a confirmation for order${l.lost.length > 1 ? 's' : ''} ${l.lost.join(', ')}, and the new primary has never heard of ${l.lost.length > 1 ? 'them' : 'it'}. This is the price of not waiting.` : l.mode === 'async' ? 'Nothing was lost this time, because the standby happened to be up to date. Nobody had promised that.' : 'Every confirmed order is on the standby. The price was paid earlier, because each order had to wait for a journey to the other machine and back.'; },
    W: 660, H: 400,
    params: [
      { k: 'mode', label: 'When the customer gets the answer', type: 'select', v: 'async', opts: [['async', 'As soon as the primary has it'], ['sync', 'When the standby has it too']] },
      { k: 'n', label: 'Orders before the crash', min: 2, max: 7, v: 5 },
      { k: 'lag', label: 'Records the standby is behind', min: 0, max: 4, v: 2 }
    ],
    tips: [
      { t: 'The primary answers at once, and the standby is two records behind when the crash comes.', set: { mode: 'async', n: 5, lag: 2 }, play: true },
      { t: 'The customer waits for the standby. Nothing that was confirmed is lost.', set: { mode: 'sync', n: 5, lag: 2 }, play: true },
      { t: 'No waiting, and a standby that keeps up. It goes well, by luck and not by promise.', set: { mode: 'async', n: 5, lag: 0 }, play: true }
    ],
    code: {
      python: `def commit(order):
@log     lsn = my_log.append(order)
@sync     if synchronous:
@wait         standby.wait_until_flushed(lsn)
@ok     return "confirmed"

@ship # in the background: send new records to the standby

@dead # the primary is gone
@prom standby.promote()        # it accepts writes from now on`
    },
    frames(p) {
      const A = [], B = [], ok = [], fr = [], lag = p.mode === 'sync' ? 0 : p.lag;
      const add = o => fr.push({ A: A.slice(), B: B.slice(), ok: ok.slice(), lost: [], mode: p.mode, ...o });
      add({ say: 'Both machines hold the same data. The logs are empty.', calc: 'primary 0, standby 0', line: [] });
      for (let i = 1; i <= p.n; i++) {
        A.push(i); add({ hot: ['A', i], say: `Order ${i} arrives. The primary writes it at the end of its log.`, calc: `primary at ${i}`, line: 'log' });
        if (p.mode === 'sync') {
          B.push(i); add({ hot: ['B', i], ship: true, wait: true, say: `The record travels to the standby, and the standby writes it down. The customer of order ${i} is still waiting.`, calc: `standby at ${i}`, line: ['sync', 'wait'] });
          ok.push(i); add({ hot: ['ok', i], say: `The standby has answered. Only now does the customer read that order ${i} is confirmed.`, calc: `order ${i} confirmed`, line: 'ok' });
        } else {
          ok.push(i);
          if (i - lag > 0) B.push(i - lag);
          add({ hot: ['ok', i], ship: i - lag > 0, say: `Order ${i} is confirmed at once. ${i - lag > 0 ? `The standby has just received record ${i - lag}.` : 'The standby has not received anything yet.'}`, calc: `confirmed ${i}, standby at ${B.length}`, line: ['ok', 'ship'] });
        }
      }
      add({ dead: true, say: 'The primary is gone, with its disk. What counts now is the log of the standby.', calc: `standby at ${B.length}`, line: 'dead' });
      const lost = ok.filter(i => !B.includes(i));
      add({ dead: true, prom: true, lost, fin: true, say: lost.length ? `The standby becomes the new primary. ${lost.length} confirmed order${lost.length > 1 ? 's are' : ' is'} missing, and nothing in the system reports an error.` : 'The standby becomes the new primary. Every confirmed order is there.', calc: `${ok.length} confirmed − ${ok.length - lost.length} copied = ${lost.length} lost`, line: 'prom' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, row = (y, t, L, k, dead, tag) => {
        FDZ.node(z, 14, y, 150, 74, t, dead ? 'destroyed' : `log: ${L.length} record${L.length === 1 ? '' : 's'}`, { col: dead ? 'red' : k === 'A' ? 'accent' : 'purple', on: f.hot && f.hot[0] === k, tag });
        for (let i = 1; i <= 7; i++) {
          const x = 180 + (i - 1) * 66, has = L.includes(i), hot = f.hot && f.hot[0] === k && f.hot[1] === i;
          MLZ.rr(z.g, x, y + 14, 58, 46, 8, { fill: has ? FDZ.tint(z, dead ? 'red' : k === 'A' ? 'accent' : 'purple', hot ? 0.45 : 0.2) : c.surf, stroke: hot ? FDZ.col(z, k === 'A' ? 'accent' : 'purple') : c.line, w: hot ? 2.6 : 1.1, dash: has ? undefined : [4, 4] });
          if (has) D.text(z.g, 'order ' + i, x + 29, y + 38, { a: 'center', bl: 'middle', s: 12, b: true, c: dead ? c.ink2 : c.ink });
        }
      };
      D.text(z.g, 'what customers were told', 14, 34, { s: 12, b: true, c: c.ink2 });
      for (let i = 1; i <= 7; i++) { const x = 180 + (i - 1) * 66, on = f.ok.includes(i), lost = f.lost.includes(i), wait = f.wait && f.hot[1] === i; if (on || wait) { MLZ.rr(z.g, x, 16, 58, 28, 8, { fill: FDZ.tint(z, lost ? 'red' : on ? 'green' : 'orange', 0.3), stroke: FDZ.col(z, lost ? 'red' : on ? 'green' : 'orange'), w: 1.4 }); D.text(z.g, lost ? 'lost' : on ? 'thanks' : 'waits', x + 29, 31, { a: 'center', bl: 'middle', s: 11.5, b: true, c: c.ink }); } }
      row(66, 'primary', f.A, 'A', f.dead); row(218, f.prom ? 'new primary' : 'standby', f.B, 'B', false);
      D.arrow(z.g, 90, 146, 90, 212, f.ship ? FDZ.col(z, 'purple') : c.line, f.ship ? 3 : 1.6);
      D.text(z.g, f.dead ? 'nothing more will come' : 'records of the log', 104, 184, { s: 12, c: c.ink2 });
      if (f.fin) FDZ.banner(z, f.lost.length ? `${f.lost.length} confirmed order${f.lost.length > 1 ? 's' : ''} lost` : 'No confirmed order lost', !f.lost.length);
    }
  });
})();

/* =====================================================================================================
   3.5  Reading from copies that are behind
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const POL = { any: 'Any copy, in turn', one: 'Always the same copy', mark: 'Only a copy that is new enough' };
  CW.trace('sdlag', {
    title: 'Time runs backwards for a reader',
    sub: 'Asha writes two comments on the primary and reloads her page every second. One copy is one second behind, the other is slower. Choose the rule that picks the copy for each reload.',
    ask: 'A comment is there, you reload the page, and it has vanished. Nobody deleted it. How can that happen?',
    rule: 'NEVER SHOW A READER LESS THAN WHAT HE HAS WRITTEN OR SEEN BEFORE',
    take: f => { const l = f[f.length - 1]; return l.bad ? `${l.bad} of the reloads showed less than Asha already knew. No data was lost, and the page still looked broken.` : 'The marker made every reload show at least what Asha already knew. Now and then the primary had to answer instead of a copy.'; },
    W: 660, H: 420,
    params: [
      { k: 'pol', label: 'Which copy answers', type: 'select', v: 'any', opts: Object.entries(POL) },
      { k: 'lag', label: 'Seconds the slow copy is behind', min: 1, max: 5, v: 3 }
    ],
    tips: [
      { t: 'Two copies in turn. Comments come and go.', set: { pol: 'any', lag: 3 }, play: true },
      { t: 'Always the slow copy. Nothing vanishes again, but her own comment appears late.', set: { pol: 'one', lag: 3 }, play: true },
      { t: 'With a marker, a copy may answer only if it has reached what she knows.', set: { pol: 'mark', lag: 3 }, play: true }
    ],
    code: {
      python: `def reload(reader):
@any     copy = next(copies)                  # any copy, in turn
@one     copy = copies[hash(reader) % 2]      # always the same one
@mark     for copy in copies:                  # one that is new enough
@test         if copy.position >= reader.marker:
@use             return copy.read()
@prim     return primary.read()`
    },
    frames(p) {
      const W = [1, 4], fr = [], hist = []; let seen = 0, bad = 0;
      const at = t => W.filter(w => w <= t).length;
      for (let t = 0; t <= 8; t++) {
        const P = at(t), N = at(t - 1), S = at(t - p.lag), wrote = W.includes(t); let src, v, ln;
        if (p.pol === 'any') { src = t % 2 ? 'slow' : 'near'; ln = 'any'; } else if (p.pol === 'one') { src = 'slow'; ln = 'one'; } else { const m = Math.max(seen, P); src = S >= m ? 'slow' : N >= m ? 'near' : 'primary'; ln = src === 'primary' ? ['mark', 'test', 'prim'] : ['mark', 'test', 'use']; }
        v = src === 'slow' ? S : src === 'near' ? N : P;
        const own = v < P, back = v < seen, no = own || back; if (no) bad++;
        hist.push([t, src, v, back ? 'went backwards' : own ? 'own comment missing' : 'fine']);
        fr.push({ t, P, N, S, src, v, no, hist: hist.slice(), bad, line: ln, wrote, calc: `second ${t}: ${src} copy shows ${v} of ${P}${no ? ' ✗' : ' ✓'}`.replace('primary copy', 'primary'),
          say: `${wrote ? `Asha writes comment ${P} on the primary and reloads.` : 'Asha reloads.'} The answer comes from the ${src === 'near' ? 'quick copy' : src === 'slow' ? 'slow copy' : 'primary'} and shows ${v} comment${v === 1 ? '' : 's'}. ${back ? `A moment ago the page showed ${seen}, so it went back in time.` : own ? 'Her own comment is not there yet.' : v === 0 ? 'There is nothing to see yet.' : 'That is everything she knows of.'}` });
        seen = Math.max(seen, v);
      }
      fr[fr.length - 1].fin = true; return fr;
    },
    paint(z, f) {
      const c = z.col, boxes = [['primary', 'primary', f.P, 'accent', 20], ['near', 'quick copy', f.N, 'purple', 130], ['slow', 'slow copy', f.S, 'purple', 240]];
      boxes.forEach(([k, t, v, col, y]) => { const on = f.src === k; FDZ.node(z, 14, y, 250, 92, t, '', { col, on, tag: on ? 'answers' : undefined, tagCol: f.no ? 'red' : 'green' }); for (let i = 1; i <= 2; i++) { const has = v >= i; MLZ.rr(z.g, 28 + (i - 1) * 112, y + 36, 102, 40, 8, { fill: has ? FDZ.tint(z, col, 0.34) : c.surf, stroke: c.line, w: 1.1, dash: has ? undefined : [4, 4] }); D.text(z.g, has ? 'comment ' + i : 'not here', 79 + (i - 1) * 112, y + 57, { a: 'center', bl: 'middle', s: 12, b: has, c: has ? c.ink : c.ink2 }); } });
      SDT.table(z, 300, 40, 'what Asha saw', [['second', 56], ['from', 80], ['comments', 74], ['', 136]], f.hist.map(h => [h[0], h[1] === 'near' ? 'quick copy' : h[1] === 'slow' ? 'slow copy' : 'primary', h[2], h[3]]), { rh: 30, on: [f.hist.length - 1], onCol: f.no ? 'red' : 'green' });
      if (f.fin) FDZ.banner(z, f.bad ? `${f.bad} of 9 reloads looked wrong` : 'Every reload was right', !f.bad);
    }
  });
})();

/* =====================================================================================================
   3.5  Failover: how long to wait, and what happens when the old primary is still alive
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdsplit', {
    title: 'A line is cut, and a watchman must decide',
    sub: 'East is the primary and takes one order each second. At second 3 the line to West and to the watchman is cut. Choose how long the cut lasts, how patient the watchman is, and whether East steps down when it is alone.',
    ask: 'You call the head office and nobody answers. Is the office on fire, or is only the telephone broken?',
    rule: 'SILENCE DOES NOT TELL YOU WHETHER THE OTHER SIDE IS DEAD',
    take: f => { const l = f[f.length - 1]; return l.both ? `For ${l.both} second${l.both > 1 ? 's' : ''} there were two primaries, and both confirmed orders. The two histories cannot simply be put together.` : l.prom ? 'West took over, and East had already stopped, so there was never more than one primary. The orders from the first silent seconds are still missing in West, because they had not been copied.' : 'The line came back before the watchman lost patience. Nothing had to be moved, and nothing was lost.'; },
    W: 660, H: 420,
    params: [
      { k: 'cut', label: 'Seconds the line is cut', min: 1, max: 12, v: 8 },
      { k: 'pat', label: 'Silent seconds until West takes over', min: 1, max: 8, v: 3 },
      { k: 'fence', label: 'East stops when it is alone for as long', type: 'check', v: false }
    ],
    tips: [
      { t: 'A long cut and an East that does not know it was replaced. Count the red orders.', set: { cut: 8, pat: 3, fence: false }, play: true },
      { t: 'The same cut, and East stops by itself in time.', set: { cut: 8, pat: 3, fence: true }, play: true },
      { t: 'A short cut and a nervous watchman. The move was not needed.', set: { cut: 2, pat: 1, fence: false }, play: true },
      { t: 'The same short cut and a patient watchman.', set: { cut: 2, pat: 5, fence: false }, play: true }
    ],
    code: {
      python: `while True:                       # the watchman, once a second
@beat     if heartbeat(east): silent = 0
@miss     else:              silent += 1
@prom     if silent >= patience: promote(west)

while True:                       # East, once a second
@alone     if no_contact >= patience:
@stop         refuse_writes()          # the lease has run out
@take     confirm(next_order)`
    },
    frames(p) {
      const E = [], W = [], fr = []; let sil = 0, prom = 0, both = 0, stop = false;
      const add = o => fr.push({ E: E.slice(), W: W.slice(), prom, both, sil, ...o });
      const T = 14;
      for (let t = 1; t <= T; t++) {
        const cut = t >= 3 && t < 3 + p.cut; sil = cut ? sil + 1 : 0; let s = [], ln = [];
        if (cut && t === 3) s.push('The line is cut. East runs on as if nothing had happened.');
        else if (!cut && t === 3 + p.cut) s.push('The line is back.');
        else s.push(cut ? `The watchman has heard nothing for ${sil} second${sil > 1 ? 's' : ''}.` : 'Everybody hears everybody.');
        if (cut) ln.push('miss'); else ln.push('beat');
        if (p.fence && cut && sil >= p.pat && !stop) { stop = true; s.push('East is alone for too long and refuses new orders.'); ln.push('alone', 'stop'); }
        const now = cut && sil >= p.pat && !prom;
        if (now) { prom = t; s.push(`After ${p.pat} silent second${p.pat > 1 ? 's' : ''} West becomes the primary.`); ln.push('prom'); }
        const back = prom && !cut;
        if (back && t === 3 + p.cut) s.push(stop ? 'East learns that it was replaced and follows West.' : 'East learns that it was replaced. Its late orders contradict those of West.');
        const e = !stop && !back, w = prom && !now;
        if (e) { E.push([t, prom || cut]); ln.push('take'); }
        if (w) W.push([t, false]);
        if (!cut && !prom) W.push([t, false, 1]);
        if (!cut && !prom && t === 3 + p.cut) { E.forEach(o => { if (o[1]) { o[1] = false; W.push([o[0], false, 1]); } }); s.push('West receives the orders it had missed.'); }
        if (prom && e && !now) both++;
        add({ t, cut, stop, e, w: !!w, now, say: s.join(' '), calc: `second ${t}: ${e && w ? 'both confirm ✗' : e ? 'East confirms' : w ? 'West confirms' : 'nobody confirms'}`, line: ln });
      }
      const red = prom ? E.filter(o => o[1]).length : 0;
      add({ t: T, stop, fin: true, red, both, say: red ? `${red} order${red > 1 ? 's' : ''} confirmed by East ${red > 1 ? 'are' : 'is'} not in the history of West. Somebody has to look at ${red > 1 ? 'them' : 'it'} by hand.` : 'Both sides have the same history.', calc: `${red} orders only on East`, line: [] });
      return fr.map(f => Object.assign(f, { hasProm: !!prom }));
    },
    paint(z, f) {
      const c = z.col, east = f.prom && !f.cut && f.t >= f.prom ? 'follows West' : f.stop ? 'refuses writes' : 'accepts orders';
      const e = FDZ.node(z, 14, 50, 190, 70, 'East', east, { col: east === 'accepts orders' ? 'accent' : 'orange', on: f.e, tag: east === 'accepts orders' ? 'primary' : undefined });
      const w = FDZ.node(z, 456, 50, 190, 70, 'West', f.prom ? 'accepts orders' : 'follows East', { col: f.prom ? 'accent' : 'purple', on: f.w, tag: f.prom ? 'primary' : undefined });
      FDZ.link(z, e, w, f.cut ? 'cut' : 'connected', { col: f.cut ? 'red' : 'green', dash: f.cut ? [5, 6] : undefined });
      D.text(z.g, `second ${f.t}`, 330, 24, { a: 'center', s: 14, b: true, c: c.ink });
      const line = (y, t, L) => { D.text(z.g, t, 14, y - 8, { s: 12, b: true, c: c.ink }); for (let i = 1; i <= 14; i++) { const o = L.find(q => q[0] === i), x = 14 + (i - 1) * 45.5, bad = o && f.prom && o[1]; MLZ.rr(z.g, x, y, 40, 38, 7, { fill: o ? FDZ.tint(z, bad ? 'red' : 'green', 0.32) : c.surf, stroke: i === f.t && !f.fin ? c.ink : c.line, w: i === f.t && !f.fin ? 2 : 1, dash: o ? undefined : [3, 4] }); if (o) D.text(z.g, String(i), x + 20, y + 20, { a: 'center', bl: 'middle', s: 13, b: true, c: c.ink }); } };
      line(166, 'orders known in East, by the second in which they were placed', f.E.concat(f.prom && f.E.length && !f.cut && f.t > f.prom && !f.red && f.stop ? f.W : [])); line(246, 'orders known in West', f.W);
      D.text(z.g, f.prom ? 'red: confirmed by East and unknown to West' : 'silent seconds so far: ' + f.sil, 14, 312, { s: 12, c: c.ink2 });
      if (f.fin) FDZ.banner(z, f.red ? `${f.red} orders in dispute` : f.hasProm ? 'A clean handover, with a gap' : 'No failover, nothing lost', !f.red);
    }
  });
})();

/* =====================================================================================================
   3.5  Quorums: the nodes that were written and the nodes that are asked
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdquorum', {
    title: 'Two groups that must share a member',
    sub: 'A new value is written to W of the N copies, and a reader asks R of them. The worst case is played: the reader first asks the copies that missed the write. Copies that are down answer nobody.',
    ask: 'Nobody waits for all copies, neither the writer nor the reader. How can the reader still be certain to meet the new value?',
    rule: 'R + W > N MEANS THAT THE TWO GROUPS OVERLAP',
    take: f => { const l = f[f.length - 1]; return l.st === 'fresh' ? `Even in the worst case one of the copies that were asked knew the new value, because ${l.p.r} + ${l.p.w} is more than ${l.p.n}. The version number shows which answer is newer.` : l.st === 'stale' ? `All copies that were asked had missed the write. With ${l.p.r} + ${l.p.w} ≤ ${l.p.n} this can happen without any failure.` : 'Too few copies were alive, so the operation was refused. The system chose no answer over a wrong one.'; },
    W: 660, H: 410,
    params: [
      { k: 'n', label: 'Copies N', min: 3, max: 6, v: 3 },
      { k: 'w', label: 'Copies that must confirm a write, W', min: 1, max: 6, v: 2 },
      { k: 'r', label: 'Copies that must answer a read, R', min: 1, max: 6, v: 2 },
      { k: 'd', label: 'Copies that are down', min: 0, max: 3, v: 0 }
    ],
    tips: [
      { t: 'Three copies, write two, read two. One of them is always in both groups.', set: { n: 3, w: 2, r: 2, d: 0 }, play: true },
      { t: 'Write one, read one. Fast, and the reader may see the old value.', set: { n: 3, w: 1, r: 1, d: 0 }, play: true },
      { t: 'One copy is down, and two of three still work.', set: { n: 3, w: 2, r: 2, d: 1 }, play: true },
      { t: 'Every copy must confirm. One failure stops all writing.', set: { n: 3, w: 3, r: 1, d: 1 }, play: true }
    ],
    code: {
      python: `def write(key, value):
@send     send (value, version + 1) to all N copies
@wok     wait for W answers, else raise Unavailable

def read(key):
@ask     ask all N copies
@rok     wait for R answers, else raise Unavailable
@max     return the answer with the highest version`
    },
    frames(p) {
      if (p.w > p.n || p.r > p.n) throw new Error('W and R cannot be larger than N.');
      if (p.d >= p.n) throw new Error('At least one copy must be alive.');
      const ver = Array(p.n).fill(1), fr = [], asked = [], up = i => i < p.n - p.d;
      const add = o => fr.push({ ver: ver.slice(), asked: asked.slice(), p: { ...p }, up: ver.map((_, i) => up(i)), ...o });
      add({ say: `${p.n} copies hold version 1.${p.d ? ` ${p.d} of them ${p.d > 1 ? 'are' : 'is'} down.` : ''}`, calc: `R + W = ${p.r + p.w}, N = ${p.n}`, line: [] });
      let got = 0;
      for (let i = 0; i < p.n && got < p.w && up(i); i++) { ver[i] = 2; got++; add({ hot: i, ph: 'w', say: `Copy ${i + 1} stores version 2 and confirms. ${got} of ${p.w} confirmations are in.`, calc: `write: ${got} of ${p.w}`, line: 'send' }); }
      if (got < p.w) { add({ st: 'nowrite', fin: true, say: `No more copies are alive, and ${p.w} confirmations are needed. The write is refused.`, calc: `${got} < ${p.w} ✗`, line: 'wok' }); return fr; }
      add({ say: `The writer is told that version 2 is stored.${got < p.n ? ` The other copies have not received it yet.` : ''}`, calc: `W = ${p.w} reached ✓`, line: 'wok' });
      const order = [...ver.keys()].filter(up).sort((a, b) => ver[a] - ver[b] || b - a);
      let best = 0;
      for (const i of order) { if (asked.length === p.r) break; asked.push(i); best = Math.max(best, ver[i]); add({ hot: i, ph: 'r', best, say: `Copy ${i + 1} answers with version ${ver[i]}. ${asked.length} of ${p.r} answers are in.`, calc: `read: version ${ver[i]}, ${asked.length} of ${p.r}`, line: 'ask' }); }
      if (asked.length < p.r) { add({ st: 'noread', fin: true, say: 'Too few copies can answer. The read is refused.', calc: `${asked.length} < ${p.r} ✗`, line: 'rok' }); return fr; }
      add({ st: best === 2 ? 'fresh' : 'stale', best, fin: true, say: best === 2 ? 'The highest version among the answers is 2. The reader sees the new value.' : 'All answers say version 1. The reader sees the old value, although the write was confirmed.', calc: `highest version: ${best} ${best === 2 ? '✓' : '✗'}`, line: 'max' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, n = f.p.n, w = Math.min(130, 632 / n - 10), gap = (632 - n * w) / (n - 1);
      D.text(z.g, `N = ${n}    W = ${f.p.w}    R = ${f.p.r}    R + W ${f.p.r + f.p.w > n ? '>' : '≤'} N`, 330, 28, { a: 'center', s: 15, b: true, c: c.ink });
      f.ver.forEach((v, i) => {
        const x = 14 + i * (w + gap), on = f.hot === i, dead = !f.up[i], y = 130;
        MLZ.rr(z.g, x, y, w, 96, 12, { fill: dead ? c.surf : FDZ.tint(z, v === 2 ? 'green' : 'accent', on ? 0.45 : 0.2), stroke: on ? c.ink : dead ? c.line : FDZ.col(z, v === 2 ? 'green' : 'accent'), w: on ? 3 : 1.4, dash: dead ? [5, 5] : undefined });
        D.text(z.g, 'copy ' + (i + 1), x + w / 2, y + 26, { a: 'center', bl: 'middle', s: MLZ.fit(z.g, 'copy 1', w - 10, 13, { b: true }), b: true, c: dead ? c.ink2 : c.ink });
        D.text(z.g, dead ? 'down' : 'v' + v, x + w / 2, y + 60, { a: 'center', bl: 'middle', s: dead ? 14 : 24, b: true, c: dead ? c.ink2 : c.ink });
        const mark = (yy, t, col) => { MLZ.rr(z.g, x + w / 2 - Math.min(40, w / 2 - 2), yy, Math.min(80, w - 4), 26, 8, { fill: FDZ.tint(z, col, 0.3), stroke: FDZ.col(z, col), w: 1.6 }); D.text(z.g, t, x + w / 2, yy + 14, { a: 'center', bl: 'middle', s: 12, b: true, c: c.ink }); };
        if (v === 2) mark(88, 'written', 'green'); if (f.asked.includes(i)) mark(242, 'asked', 'orange');
      });
      D.text(z.g, 'the writer waits for these', 14, 70, { s: 12, c: c.ink2 }); D.text(z.g, 'the reader waits for these', 14, 298, { s: 12, c: c.ink2 });
      if (f.fin) FDZ.banner(z, { fresh: 'The reader meets the new value', stale: 'The reader sees an old value', nowrite: 'The write is refused', noread: 'The read is refused' }[f.st], f.st === 'fresh');
    }
  });
})();

/* =====================================================================================================
   3.5  A counter that can be merged in any order: the G-Counter
   ===================================================================================================== */
(() => {
  const { D } = MLZ, N = ['a', 'b', 'c'];
  CW.trace('sdcrdt', {
    title: 'A counter without a boss',
    sub: 'Three phones count likes without a network. a+2 means that phone a counts two likes. a>b means that a sends its state to b. Write your own list, separated by commas.',
    ask: 'Three phones count alone and compare notes later, sometimes twice. How do they agree on the total without counting anything double?',
    rule: 'WRITE ONLY YOUR OWN PLACE. WHEN YOU MERGE, TAKE THE LARGER NUMBER IN EACH PLACE',
    take: f => { const l = f[f.length - 1]; return l.how === 'max' ? (l.same ? 'All phones show the same total, and it is right. The order of the messages did not matter, and neither did a message that came twice.' : 'Nothing is wrong, but not every phone has heard everything yet. When enough messages have passed, all will show the same.') : 'Adding the totals counts a message twice when it arrives twice, and it counts numbers that were already included. The result depends on the order.'; },
    W: 660, H: 400,
    params: [
      { k: 'ops', label: 'What happens', type: 'text', v: 'a+2, b+1, c+4, a>b, b>c, b>c, c>a, c>b' },
      { k: 'how', label: 'How two states are merged', type: 'select', v: 'max', opts: [['max', 'Larger number in each place'], ['add', 'Add the totals']] }
    ],
    tips: [
      { t: 'The message from b to c is sent twice. Nothing is counted double.', set: { ops: 'a+2, b+1, c+4, a>b, b>c, b>c, c>a, c>b', how: 'max' }, play: true },
      { t: 'The same messages, and the totals are simply added.', set: { ops: 'a+2, b+1, c+4, a>b, b>c, b>c, c>a, c>b', how: 'add' }, play: true },
      { t: 'The same likes, and the messages take another way.', set: { ops: 'c+4, b+1, a+2, c>a, b>a, a>b, a>c', how: 'max' }, play: true }
    ],
    code: {
      python: `class Counter:
    def like(self, n):
@inc         self.places[self.me] += n        # only my own place

    def merge(self, other):
@max         for i in range(3):
@max2             self.places[i] = max(self.places[i], other.places[i])

@sum     def total(self): return sum(self.places)

@add # wrong: self.total += other.total`
    },
    frames(p) {
      const ops = String(p.ops).toLowerCase().split(',').map(s => s.trim()).filter(Boolean).map(s => { const m = /^([abc])\s*\+\s*(\d)$/.exec(s), q = /^([abc])\s*>\s*([abc])$/.exec(s); if (m) return ['i', N.indexOf(m[1]), +m[2]]; if (q && q[1] !== q[2]) return ['m', N.indexOf(q[1]), N.indexOf(q[2])]; throw new Error('Write a+2 to count or a>b to send, with the letters a, b and c and a comma between.'); });
      if (!ops.length || ops.length > 14) throw new Error('Type 1 to 14 entries.');
      const S = [[0, 0, 0], [0, 0, 0], [0, 0, 0]], T = [0, 0, 0], fr = []; let real = 0; const mx = p.how === 'max', tot = i => mx ? S[i].reduce((a, b) => a + b, 0) : T[i];
      const add = o => fr.push({ S: S.map(r => r.slice()), T: [0, 1, 2].map(tot), real, how: p.how, ...o });
      add({ say: mx ? 'Each phone keeps three numbers, one place for each phone.' : 'Each phone keeps one number, the total it knows of.', calc: 'all zero', line: [] });
      ops.forEach(([k, i, j]) => {
        if (k === 'i') { S[i][i] += j; T[i] += j; real += j; add({ hot: i, pl: i, say: `Phone ${N[i]} counts ${j} like${j === 1 ? '' : 's'}${mx ? ' in its own place' : ''}.`, calc: mx ? `${N[i]} = [${S[i].join(', ')}]` : `${N[i]} = ${T[i]}`, line: 'inc' }); }
        else if (mx) { const b = S[j].slice(); S[j] = S[j].map((v, q) => Math.max(v, S[i][q])); const ch = S[j].some((v, q) => v !== b[q]); add({ from: i, hot: j, say: `Phone ${N[i]} sends its places to ${N[j]}. ${ch ? `${N[j].toUpperCase()} takes the larger number in each place.` : `${N[j].toUpperCase()} knows all of this already, and nothing changes.`}`, calc: `max([${b.join(', ')}], [${S[i].join(', ')}]) = [${S[j].join(', ')}]`, line: ['max', 'max2'] }); }
        else { const b = T[j]; T[j] += T[i]; add({ from: i, hot: j, say: `Phone ${N[i]} sends its total to ${N[j]}, and ${N[j]} adds it.${T[j] > real ? ' Now the total is larger than the number of likes that were given.' : ''}`, calc: `${b} + ${T[i]} = ${T[j]}`, line: 'add' }); }
      });
      const same = [0, 1, 2].every(i => tot(i) === real);
      add({ fin: true, same, say: same ? `Every phone shows ${real}, and ${real} likes were given.` : `${real} likes were given. The phones show ${[0, 1, 2].map(tot).join(', ')}.`, calc: `true total: ${real}`, line: mx ? 'sum' : 'add' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, X = i => 14 + i * 218, y = 70, w = 196;
      N.forEach((nm, i) => {
        const on = f.hot === i, src = f.from === i;
        MLZ.rr(z.g, X(i), y, w, 200, 14, { fill: FDZ.tint(z, on ? 'green' : src ? 'orange' : 'accent', on || src ? 0.26 : 0.1), stroke: on ? FDZ.col(z, 'green') : src ? FDZ.col(z, 'orange') : c.line, w: on || src ? 2.6 : 1.2 });
        D.text(z.g, 'phone ' + nm, X(i) + w / 2, y + 26, { a: 'center', bl: 'middle', s: 14, b: true, c: c.ink });
        if (f.how === 'max') f.S[i].forEach((v, q) => { const x = X(i) + 13 + q * 58; MLZ.rr(z.g, x, y + 48, 52, 52, 8, { fill: q === i ? FDZ.tint(z, 'purple', 0.3) : c.surf, stroke: c.line, w: 1.2 }); D.text(z.g, String(v), x + 26, y + 70, { a: 'center', bl: 'middle', s: 18, b: true, c: c.ink }); D.text(z.g, 'from ' + N[q], x + 26, y + 90, { a: 'center', bl: 'middle', s: 9.5, c: c.ink2 }); });
        D.text(z.g, 'total', X(i) + w / 2, y + 126, { a: 'center', bl: 'middle', s: 12, c: c.ink2 });
        D.text(z.g, String(f.T[i]), X(i) + w / 2, y + 160, { a: 'center', bl: 'middle', s: 32, b: true, c: f.T[i] > f.real ? FDZ.col(z, 'red') : c.ink });
      });
      if (f.from !== undefined) { const a = X(f.from) + w / 2, b = X(f.hot) + w / 2; D.line(z.g, a, y, a, 44, FDZ.col(z, 'orange'), 2.4); D.line(z.g, a, 44, b, 44, FDZ.col(z, 'orange'), 2.4); D.arrow(z.g, b, 44, b, y - 2, FDZ.col(z, 'orange'), 2.4); }
      D.text(z.g, `likes that were really given: ${f.real}`, 330, 306, { a: 'center', s: 13.5, b: true, c: c.ink });
      if (f.fin) FDZ.banner(z, f.same ? 'All phones agree, and they are right' : f.how === 'max' ? 'Not everybody has heard everything yet' : 'The totals are wrong', f.same);
    }
  });
})();

/* =====================================================================================================
   3.6  Ranges that split: growing keys against scattered keys
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const MADE = { grow: n => 10 + n * 4, mix: n => (n * 37 + 11) % 100, hash: n => (n * 61 + 7) % 100 };
  CW.trace('sdrange', {
    title: 'A range that is full is cut in two',
    sub: 'Rows are sorted by their key, and each range of keys lives on one of three machines. When a range is full, it is split in the middle, and the new half goes to the machine with the fewest rows.',
    ask: 'The table is spread over three machines, and still one of them does all the work. Which kind of key causes that?',
    rule: 'A NEW ROW GOES WHERE ITS KEY BELONGS. FULL RANGES SPLIT IN THE MIDDLE',
    take: f => { const l = f[f.length - 1]; return l.p.kind === 'grow' ? `In the end every machine holds a part of the rows. But all new rows had the largest key so far, and the range at the right end was always the only one that worked. The rows are shared, the work is not.` : 'The keys fall everywhere, so the machines share the writing. Neighbouring rows still stand together, and a range can be read from one machine.'; },
    W: 660, H: 400,
    params: [
      { k: 'kind', label: 'Keys', type: 'select', v: 'grow', opts: [['grow', 'Growing, like a time or a counter'], ['mix', 'Mixed, like names']] },
      { k: 'n', label: 'Rows to insert', min: 4, max: 20, v: 16 },
      { k: 'cap', label: 'Rows in a full range', min: 3, max: 6, v: 4 }
    ],
    tips: [
      { t: 'Growing keys. Watch where each new row lands.', set: { kind: 'grow', n: 16, cap: 4 }, play: true },
      { t: 'The same number of rows with mixed keys.', set: { kind: 'mix', n: 16, cap: 4 }, play: true }
    ],
    code: {
      python: `def insert(key):
@find     r = the range with r.low <= key < r.high
@put     r.rows.add(key)
@full     if len(r.rows) > CAPACITY:
@split         middle = r.rows[len(r.rows) // 2]
@new         new = Range(middle, r.high)
@place         new.machine = the one with the fewest rows`
    },
    frames(p) {
      let R = [{ lo: 0, hi: 100, m: 0, rows: [] }]; const W = [0, 0, 0], fr = []; let far = 0, all = 0;
      const add = o => fr.push({ R: R.map(r => ({ ...r, rows: r.rows.slice() })), W: W.slice(), p: { ...p }, ...o });
      add({ say: 'One range holds all keys from 0 to 99 and lives on machine 1.', calc: '1 range', line: [] });
      for (let n = 0; n < p.n; n++) {
        const k = MADE[p.kind](n), i = R.findIndex(r => k >= r.lo && k < r.hi), r = R[i]; r.rows.push(k); r.rows.sort((a, b) => a - b); W[r.m]++; if (R.length > 1) { all++; if (i === R.length - 1) far++; }
        add({ on: i, k, say: `Key ${k} belongs to the range from ${r.lo} to ${r.hi - 1} on machine ${r.m + 1}.`, calc: `${k} → machine ${r.m + 1}`, line: ['find', 'put'] });
        if (r.rows.length > p.cap) {
          const mid = r.rows[Math.floor(r.rows.length / 2)], up = r.rows.filter(x => x >= mid); r.rows = r.rows.filter(x => x < mid);
          const size = [0, 0, 0]; R.forEach(q => { size[q.m] += q.rows.length; }); const m = size.indexOf(Math.min(...size));
          R.splice(i + 1, 0, { lo: mid, hi: r.hi, m, rows: up }); r.hi = mid;
          add({ on: i + 1, sp: true, say: `This range is full. It is cut at ${mid}, and the upper half ${m === r.m ? 'stays on' : 'moves to'} machine ${m + 1}.`, calc: `split at ${mid}`, line: ['full', 'split', 'new', 'place'] });
        }
      }
      add({ fin: true, far, all, say: `After the first cut there were ${all} writes. ${far === all ? 'All of them' : far + ' of them'} went to the range at the right end.`, calc: `right end: ${far} of ${all}`, line: [] });
      return fr;
    },
    paint(z, f) {
      const c = z.col, COL = ['accent', 'purple', 'orange'], x0 = 14, W = 632;
      D.text(z.g, 'all keys from 0 to 99, cut into ranges', 14, 22, { s: 12.5, b: true, c: c.ink });
      const w = W / f.R.length;
      f.R.forEach((r, i) => {
        const x = x0 + i * w, on = f.on === i;
        MLZ.rr(z.g, x, 34, w - 6, 176, 9, { fill: FDZ.tint(z, COL[r.m], on ? 0.4 : 0.18), stroke: on ? c.ink : FDZ.col(z, COL[r.m]), w: on ? 2.6 : 1.3, dash: f.sp && on ? [5, 4] : undefined });
        const t = `${r.lo} to ${r.hi - 1}`; D.text(z.g, t, x + (w - 6) / 2, 52, { a: 'center', bl: 'middle', s: MLZ.fit(z.g, t, w - 12, 12.5, { b: true }), b: true, c: c.ink });
        r.rows.forEach((k, j) => { const hot = on && k === f.k && !f.sp, bw = Math.min(56, w - 18); MLZ.rr(z.g, x + (w - 6) / 2 - bw / 2, 66 + j * 22, bw, 19, 5, { fill: hot ? FDZ.col(z, 'green') : c.surf, stroke: c.line, w: 1 }); D.text(z.g, String(k), x + (w - 6) / 2, 76 + j * 22, { a: 'center', bl: 'middle', s: 11.5, b: true, c: hot ? '#fff' : c.ink }); });
      });
      [0, 1, 2].forEach(m => { const x = 14 + m * 216, on = f.on !== undefined && f.R[f.on].m === m, rows = f.R.filter(r => r.m === m).reduce((a, r) => a + r.rows.length, 0); FDZ.node(z, x, 232, 200, 88, `machine ${m + 1}`, '', { col: COL[m], on }); D.text(z.g, `rows now: ${rows}`, x + 12, 278, { s: 12.5, c: c.ink }); D.text(z.g, `writes so far: ${f.W[m]}`, x + 12, 300, { s: 12.5, b: true, c: c.ink }); });
      if (f.fin) FDZ.banner(z, `${f.far} of ${f.all} writes hit the range at the right end`, f.far < f.all);
    }
  });
})();

/* =====================================================================================================
   3.6  The ring of a database: owners, copies, and a machine that joins or fails
   ===================================================================================================== */
(() => {
  const { D } = MLZ, COLS = ['accent', 'purple', 'orange', 'teal', 'red'];
  const KEYS = [['asha', 14], ['bilal', 41], ['chen', 77], ['dina', 108], ['emil', 139], ['fatou', 171], ['gita', 204], ['hugo', 236], ['ines', 262], ['jon', 291], ['kofi', 318], ['lena', 347]];
  const BASE = [30, 120, 210, 300];
  CW.trace('sdshardring', {
    title: 'Walk clockwise, and keep copies on the way',
    sub: 'Twelve keys and four machines stand on a circle from 0 to 359. A key belongs to the next machine clockwise, and its copies to the machines after that. Then a machine joins or fails.',
    ask: 'One machine is added to a full database. Which keys have to travel, and which may stay where they are?',
    rule: 'OWNER = THE NEXT MACHINE CLOCKWISE. COPIES = THE NEXT DIFFERENT MACHINES',
    take: f => { const l = f[f.length - 1]; return l.p.what === 'join' ? `${l.moved} of 12 keys got a new owner, and all of them went to the new machine. With hash modulo 4 and then 5 it would have been about 80 percent.` : l.p.copies > 1 ? `${l.moved} keys lost their owner, and the next machine on the ring already had a copy. Nothing was lost, but one new copy has to be made for each key that was on the dead machine.` : `${l.moved} keys were only on the dead machine. The next one is asked now, and it has nothing.`; },
    W: 660, H: 440,
    params: [
      { k: 'what', label: 'What happens', type: 'select', v: 'join', opts: [['join', 'Machine 5 joins at 180'], ['fail', 'Machine 2 fails']] },
      { k: 'copies', label: 'Copies of each key', min: 1, max: 3, v: 1 }
    ],
    tips: [
      { t: 'A machine joins. Only the keys in front of it move.', set: { what: 'join', copies: 1 }, play: true },
      { t: 'Three copies and a failure. The next two machines have everything.', set: { what: 'fail', copies: 3 }, play: true },
      { t: 'One copy and a failure. These keys are gone.', set: { what: 'fail', copies: 1 }, play: true }
    ],
    code: {
      python: `def owners(key, copies):
@hash     place = hash(key) % 360
@walk     for machine in ring_clockwise_from(place):
@diff         if machine not in found:
@add             found.append(machine)
@enough         if len(found) == copies: return found

@chg ring.add("machine 5")     # or ring.remove("machine 2")`
    },
    frames(p) {
      const fr = [], r1 = BASE.map((d, i) => [d, i]), r2 = (p.what === 'join' ? r1.concat([[180, 4]]) : r1.filter(q => q[1] !== 1)).sort((a, b) => a[0] - b[0]);
      const own = (r, h) => { let i = r.findIndex(q => q[0] >= h); if (i < 0) i = 0; const o = []; for (let j = 0; j < r.length && o.length < p.copies; j++) o.push(r[(i + j) % r.length][1]); return o; };
      const A = KEYS.map(k => own(r1, k[1])), B = KEYS.map(k => own(r2, k[1])), nm = o => o.map(x => x + 1).join(', ');
      const add = o => fr.push({ A, B, p: { ...p }, ...o });
      add({ i: -1, r: r1, say: 'Four machines stand on the circle at 30, 120, 210 and 300.', calc: '4 machines', line: [] });
      KEYS.forEach((k, i) => add({ i, r: r1, say: `The hash of ${k[0]} is ${k[1]}. Going clockwise, machine ${A[i][0] + 1} comes next${k[1] > 300 ? ', beyond the top of the circle' : ''}.${p.copies > 1 ? ` The copies go on to ${nm(A[i].slice(1))}.` : ''}`, calc: `${k[0]} at ${k[1]} → ${nm(A[i])}`, line: ['hash', 'walk', 'diff', 'add', 'enough'] }));
      add({ i: 99, r: r2, ph: 1, say: p.what === 'join' ? 'Machine 5 joins at 180. It takes the part of the circle between 120 and 180.' : 'Machine 2, which stood at 120, is gone.', calc: p.what === 'join' ? '+ machine 5 at 180' : '− machine 2', line: 'chg' });
      let moved = 0;
      KEYS.forEach((k, i) => { if (A[i][0] === B[i][0]) return; moved++; const had = A[i].includes(B[i][0]); add({ i, r: r2, ph: 1, moved, say: p.what === 'join' ? `${k[0]} belonged to machine ${A[i][0] + 1} and now meets machine 5 first. It has to travel.` : had ? `${k[0]} belonged to machine 2. Now machine ${B[i][0] + 1} answers, and it already holds a copy.` : `${k[0]} was stored only on machine 2. Machine ${B[i][0] + 1} is asked now and has never seen it.`, calc: `${k[0]}: ${A[i][0] + 1} → ${B[i][0] + 1}${p.what === 'fail' ? had ? ' ✓' : ' ✗' : ''}`, line: ['walk', 'add'] }); });
      add({ i: 99, r: r2, ph: 1, moved, fin: true, say: `${moved} of 12 keys have a new owner. The other ${12 - moved} did not notice anything.`, calc: `${moved} of 12 moved`, line: [] });
      return fr;
    },
    paint(z, f) {
      const c = z.col, cx = 178, cy = 200, R = 128, at = (d, r) => [cx + r * Math.sin(d * Math.PI / 180), cy - r * Math.cos(d * Math.PI / 180)];
      const own = d => (f.r.find(q => q[0] >= d) || f.r[0])[1];
      for (let d = 0; d < 360; d += 3) { const [x1, y1] = at(d, R - 6), [x2, y2] = at(d, R + 6); D.line(z.g, x1, y1, x2, y2, FDZ.col(z, COLS[own(d)]), 6); }
      KEYS.forEach((k, i) => { const now = f.i === i, seen = f.ph || i <= f.i; if (!seen) return; const [x, y] = at(k[1], R - 20); D.circle(z.g, x, y, now ? 6.5 : 4.5, { fill: now ? c.ink : c.ink2 }); });
      if (f.i >= 0 && f.i < 12) { const k = KEYS[f.i], o = (f.ph ? f.B : f.A)[f.i], t = f.r.find(q => q[1] === o[0])[0], end = t < k[1] ? t + 360 : t; for (let d = k[1]; d < end; d += 4) { const [x1, y1] = at(d, R - 34), [x2, y2] = at(Math.min(d + 3, end), R - 34); D.line(z.g, x1, y1, x2, y2, c.ink, 2.4); } D.text(z.g, k[0], cx, cy - 8, { a: 'center', s: 17, b: true, c: c.ink }); D.text(z.g, 'hash ' + k[1], cx, cy + 14, { a: 'center', s: 12.5, c: c.ink2 }); }
      f.r.forEach(([d, m]) => { const [x, y] = at(d, R + 24), cp = f.i >= 0 && f.i < 12 && (f.ph ? f.B : f.A)[f.i].includes(m); D.circle(z.g, x, y, cp ? 16 : 13, { fill: FDZ.col(z, COLS[m]) }); D.text(z.g, String(m + 1), x, y + 1, { a: 'center', bl: 'middle', s: 13, b: true, c: '#fff' }); });
      const X = 372, w = 91;
      KEYS.forEach((k, i) => { const x = X + (i % 3) * (w + 4), y = 40 + Math.floor(i / 3) * 74, seen = f.ph || i <= f.i, ch = f.ph && f.A[i][0] !== f.B[i][0] && (f.i === i || f.i > i || f.fin), o = ch ? f.B[i] : f.A[i];
        const lost = ch && f.p.what === 'fail' && !f.A[i].includes(f.B[i][0]);
        MLZ.rr(z.g, x, y, w, 64, 8, { fill: seen ? FDZ.tint(z, COLS[o[0]], 0.22) : c.surf, stroke: lost ? FDZ.col(z, 'red') : ch || f.i === i ? c.ink : c.line, w: ch || f.i === i ? 2.4 : 1 });
        D.text(z.g, k[0], x + w / 2, y + 18, { a: 'center', bl: 'middle', s: 12.5, b: true, c: c.ink });
        if (seen) { const t = ch ? `${f.A[i][0] + 1} → ${o[0] + 1}` : (o.length > 1 ? 'on ' : 'machine ') + o.map(q => q + 1).join(', '); D.text(z.g, t, x + w / 2, y + 36, { a: 'center', bl: 'middle', s: 11.5, c: c.ink }); if (ch) D.text(z.g, f.p.what === 'join' ? 'travels' : lost ? 'lost' : 'has a copy', x + w / 2, y + 52, { a: 'center', bl: 'middle', s: 10.5, b: true, c: lost ? FDZ.col(z, 'red') : c.ink2 }); } });
      if (f.fin) FDZ.banner(z, f.p.what === 'join' ? `${f.moved} of 12 keys travelled` : f.p.copies > 1 ? 'No key was lost' : `${f.moved} keys were lost`, f.p.what === 'join' || f.p.copies > 1);
    }
  });
})();

/* =====================================================================================================
   3.6  One key that is too popular for any machine
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdhotkey', {
    title: 'A famous key and four machines',
    sub: 'Four machines can each take 1,000 requests per second. Ordinary keys are spread evenly. One key is famous, and its load can be cut into pieces with a number added to the key, or, for reading, served from copies in memory.',
    ask: 'The average load is only 60 percent. Why does one machine refuse requests, and why does adding machines not help?',
    rule: 'ONE KEY LIVES ON ONE MACHINE, HOWEVER MANY MACHINES YOU HAVE',
    take: f => { const l = f[f.length - 1]; return l.over ? `Machine 1 gets ${SDZ.num(l.L[0])} requests and can take 1,000. More machines would lower only the light part of the bar.` : `The famous key was cut into ${l.p.k} pieces, and no machine is overloaded. Each read of this key now has to ask for ${l.p.k === 2 ? 'both' : 'all ' + l.p.k} pieces and put them together.`; },
    W: 660, H: 400,
    params: [
      { k: 'base', label: 'Ordinary requests per second, all together', min: 400, max: 3600, step: 200, v: 1200 },
      { k: 'hot', label: 'Requests per second for the famous key', min: 200, max: 2400, step: 200, v: 1200 },
      { k: 'k', label: 'Pieces of the famous key', min: 1, max: 4, v: 1 }
    ],
    tips: [
      { t: 'The famous key on one machine.', set: { base: 1200, hot: 1200, k: 1 }, play: true },
      { t: 'The same key in two pieces.', set: { base: 1200, hot: 1200, k: 2 }, play: true },
      { t: 'In four pieces every machine carries the same.', set: { base: 1200, hot: 1200, k: 4 }, play: true }
    ],
    code: {
      python: `def write(key, row):
@pick     if key in FAMOUS:
@salt         key = f"{key}#{random.randrange(PIECES)}"
@put     machine_for(key).insert(key, row)

def read(key):
@one     if key not in FAMOUS: return machine_for(key).get(key)
@all     parts = [machine_for(f"{key}#{i}").get(...) for i in range(PIECES)]
@merge     return merge(parts)`
    },
    frames(p) {
      const fr = [], L = [0, 0, 0, 0], H = [0, 0, 0, 0], add = o => fr.push({ L: L.map((v, i) => v + H[i]), B: L.slice(), H: H.slice(), p: { ...p }, ...o });
      add({ say: 'Four machines, and each can take 1,000 requests per second.', calc: 'room for 4,000', line: [] });
      for (let i = 0; i < 4; i++) L[i] = p.base / 4;
      add({ say: `${SDZ.num(p.base)} ordinary requests are spread evenly, ${SDZ.num(p.base / 4)} for each machine.`, calc: `${p.base} ÷ 4 = ${p.base / 4}`, line: 'put' });
      add({ say: `Now the famous key gets ${SDZ.num(p.hot)} requests. On average each machine would have ${SDZ.num((p.base + p.hot) / 4)}, which sounds harmless.`, calc: `average: ${(p.base + p.hot) / 4}`, line: 'pick' });
      for (let i = 0; i < p.k; i++) { H[i] += p.hot / p.k; add({ on: i, say: p.k === 1 ? `The whole key lives on machine 1. All ${SDZ.num(p.hot)} requests go there.` : `Piece ${i} of the key lives on machine ${i + 1} and brings ${SDZ.num(p.hot / p.k)} requests.`, calc: `machine ${i + 1}: ${p.base / 4} + ${SDZ.r(p.hot / p.k, 0)} = ${SDZ.r(p.base / 4 + p.hot / p.k, 0)}`, line: p.k === 1 ? 'put' : ['salt', 'put'] }); }
      const T = L.map((v, i) => v + H[i]), over = T.some(v => v > 1000);
      add({ rd: true, say: p.k === 1 ? 'A reader of the famous key asks one machine.' : `A reader of the famous key must ask for ${p.k === 2 ? 'both' : 'all ' + p.k} pieces and put them together.`, calc: `one read = ${p.k} request${p.k > 1 ? 's' : ''}`, line: p.k === 1 ? 'one' : ['all', 'merge'] });
      add({ fin: true, over, say: over ? `Machine 1 is asked for ${SDZ.num(T[0])} and refuses ${SDZ.num(T[0] - 1000)} requests each second, while the others have room.` : 'Every machine is below its limit.', calc: `fullest: ${SDZ.r(Math.max(...T), 0)} of 1000${over ? ' ✗' : ' ✓'}`, line: [] });
      return fr;
    },
    paint(z, f) {
      const c = z.col, y0 = 296, H = 220, top = 3000, X = i => 62 + i * 150, h = v => v / top * H, yl = y0 - h(1000);
      f.L.forEach((v, i) => {
        const x = X(i), over = v > 1000, on = f.on === i;
        MLZ.rr(z.g, x, y0 - h(Math.max(f.B[i], 6)), 104, h(Math.max(f.B[i], 6)), 4, { fill: FDZ.tint(z, 'accent', 0.5), stroke: c.line, w: 1 });
        if (f.H[i]) { MLZ.rr(z.g, x, y0 - h(v), 104, h(f.H[i]), 4, { fill: FDZ.tint(z, over ? 'red' : 'orange', 0.6), stroke: on || f.rd ? c.ink : c.line, w: on || f.rd ? 2.6 : 1 }); D.text(z.g, f.p.k === 1 ? 'famous' : 'famous #' + i, x + 52, y0 - h(f.B[i] + f.H[i] / 2) + 1, { a: 'center', bl: 'middle', s: 11.5, b: true, c: c.ink }); }
        D.text(z.g, SDZ.num(v), x + 52, y0 - h(Math.max(v, 6)) - 9, { a: 'center', s: 13, b: true, c: over ? FDZ.col(z, 'red') : c.ink });
        D.text(z.g, 'machine ' + (i + 1), x + 52, y0 + 20, { a: 'center', s: 12.5, b: true, c: c.ink });
      });
      D.line(z.g, 40, yl, 646, yl, FDZ.col(z, 'red'), 2, [6, 5]); D.text(z.g, 'limit 1,000', 14, 26, { s: 12, b: true, c: FDZ.col(z, 'red') }); D.line(z.g, 90, 22, 130, 22, FDZ.col(z, 'red'), 2, [6, 5]);
      D.text(z.g, 'blue: ordinary keys, orange or red: the famous key', 646, 26, { a: 'right', s: 12, c: c.ink2 });
      if (f.fin) FDZ.banner(z, f.over ? 'One machine is overloaded' : `Fine, and a read needs ${f.p.k} request${f.p.k > 1 ? 's' : ''}`, !f.over);
    }
  });
})();

/* =====================================================================================================
   3.6  Local and global secondary indexes
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  const CARS = [[1, 'red'], [2, 'blue'], [3, 'red'], [4, 'white'], [5, 'blue'], [6, 'red'], [7, 'white'], [8, 'blue'], [9, 'red']], CO = ['blue', 'white', 'red'];
  CW.trace('sdsecidx', {
    title: 'Where the list of red cars lives',
    sub: 'Nine cars on three machines, divided by the number of the car. The index by colour can be local, each machine lists its own cars, or global, one list for each colour on one machine.',
    ask: 'The cars are divided by their number. Somebody asks for all red ones. How many machines have to look?',
    rule: 'LOCAL: WRITE ONCE, ASK EVERYBODY.  GLOBAL: ASK ONE, WRITE IN SEVERAL PLACES',
    take: f => { const l = f[f.length - 1]; return `This took ${l.touch.length} machine${l.touch.length > 1 ? 's' : ''}. ${l.p.kind === 'local' ? 'A local index makes writing simple and reading by colour a question to everybody.' : 'A global index makes this question cheap for reading. Changing a colour touches other machines, and the list may lag behind.'}`; },
    W: 660, H: 420,
    params: [
      { k: 'kind', label: 'Kind of index', type: 'select', v: 'local', opts: [['local', 'Local, on each machine'], ['global', 'Global, divided by colour']] },
      { k: 'op', label: 'What is asked', type: 'select', v: 'read', opts: [['read', 'Find all red cars'], ['paint', 'Paint car 5 from blue to red'], ['one', 'Find car 5 by its number']] }
    ],
    tips: [
      { t: 'All red cars with local indexes. Everybody is asked.', set: { kind: 'local', op: 'read' }, play: true },
      { t: 'The same question with a global index.', set: { kind: 'global', op: 'read' }, play: true },
      { t: 'Now a car is painted, with local indexes.', set: { kind: 'local', op: 'paint' }, play: true },
      { t: 'Painting with a global index touches three machines.', set: { kind: 'global', op: 'paint' }, play: true }
    ],
    code: {
      python: `# local index
@lr answers = [m.index["red"] for m in machines]   # ask everybody
@lw home(5).update(row and index)                  # one machine

# global index
@gr numbers = machine_of("red").index["red"]        # ask one
@gw home(5).update(row)
@gw2 machine_of("blue").index["blue"].remove(5)
@gw3 machine_of("red").index["red"].add(5)

@pk home(5).get(5)                                  # by number`
    },
    frames(p) {
      const car = CARS.map(x => x.slice()), home = n => (n - 1) % 3, G = p.kind === 'global', ch = c => CO.indexOf(c), fr = [], touch = [], idx = {};
      const build = () => { const I = [0, 1, 2].map(m => G ? { [CO[m]]: car.filter(x => x[1] === CO[m]).map(x => x[0]) } : Object.fromEntries(CO.map(c => [c, car.filter(x => home(x[0]) === m && x[1] === c).map(x => x[0])]))); return I; };
      let I = build(); const t = m => { if (!touch.includes(m)) touch.push(m); };
      const add = o => fr.push({ car: car.map(x => x.slice()), I: JSON.parse(JSON.stringify(I)), touch: touch.slice(), p: { ...p }, ...o });
      add({ say: `Car n lives on one machine by its number. The index by colour is ${G ? 'divided by colour, one list on each machine' : 'kept by each machine for its own cars'}.`, calc: G ? 'one list for each colour' : 'three small indexes', line: [] });
      if (p.op === 'one') { t(home(5)); add({ m: home(5), row: 5, say: 'The number tells us the machine at once. No index by colour is needed.', calc: 'car 5 → machine 2', line: 'pk' }); }
      else if (p.op === 'read') {
        if (G) { t(2); add({ m: 2, key: 'red', say: `Red has its home on machine 3. Its list has all numbers: ${I[2].red.join(', ')}.`, calc: `red: ${I[2].red.join(', ')}`, line: 'gr' }); }
        else for (let m = 0; m < 3; m++) { t(m); add({ m, key: 'red', say: `Machine ${m + 1} looks into its own index and finds ${I[m].red.length ? I[m].red.join(' and ') : 'no red car'}.`, calc: `machine ${m + 1}: ${I[m].red.join(', ') || 'nothing'}`, line: 'lr' }); }
      } else {
        car[4][1] = 'red'; t(1);
        if (!G) { I = build(); add({ m: 1, row: 5, key: 'red', say: 'Car 5 lives on machine 2. The row and the index of this machine change together, in one transaction.', calc: 'machine 2: row and index', line: 'lw' }); }
        else { add({ m: 1, row: 5, say: 'The row of car 5 changes on machine 2. The lists do not know of it yet.', calc: 'machine 2: row', line: 'gw' }); t(0); I[0].blue = I[0].blue.filter(x => x !== 5); add({ m: 0, key: 'blue', say: 'Machine 1 holds the list of blue cars. Car 5 is taken out. At this moment it is in no list at all.', calc: 'machine 1: blue without 5', line: 'gw2' }); t(2); I[2].red = I[2].red.concat([5]).sort((a, b) => a - b); add({ m: 2, key: 'red', say: 'The list of red cars, on machine 3, gets the number 5. Now all agree again.', calc: 'machine 3: red with 5', line: 'gw3' }); }
      }
      add({ fin: true, say: p.op === 'read' && G ? 'One machine gave the whole list. If more than the number is wanted, the cars themselves must still be fetched from their homes.' : `${touch.length} machine${touch.length > 1 ? 's had' : ' had'} to work for this.`, calc: `${touch.length} machine${touch.length > 1 ? 's' : ''}`, line: [] });
      return fr;
    },
    paint(z, f) {
      const c = z.col, C3 = { red: 'red', blue: 'accent', white: 'ink2' };
      [0, 1, 2].forEach(m => {
        const x = 14 + m * 218, on = f.m === m, used = f.touch.includes(m);
        MLZ.rr(z.g, x, 14, 198, 322, 14, { fill: FDZ.tint(z, 'purple', on ? 0.2 : 0.07), stroke: on ? c.ink : used ? FDZ.col(z, 'green') : c.line, w: on ? 2.8 : used ? 2 : 1.2 });
        D.text(z.g, 'machine ' + (m + 1), x + 12, 36, { s: 13, b: true, c: c.ink }); if (used) D.text(z.g, 'asked', x + 186, 36, { a: 'right', s: 11.5, b: true, c: FDZ.col(z, 'green') });
        D.text(z.g, 'cars', x + 12, 60, { s: 11.5, c: c.ink2 });
        f.car.filter(q => (q[0] - 1) % 3 === m).forEach((q, i) => { const hot = on && f.row === q[0]; MLZ.rr(z.g, x + 12, 68 + i * 34, 174, 29, 7, { fill: hot ? FDZ.tint(z, 'orange', 0.35) : c.surf, stroke: hot ? FDZ.col(z, 'orange') : c.line, w: hot ? 2 : 1 }); D.circle(z.g, x + 28, 83 + i * 34, 6, { fill: q[1] === 'white' ? c.bg : FDZ.col(z, C3[q[1]]), stroke: c.ink2 }); D.text(z.g, `car ${q[0]}, ${q[1]}`, x + 42, 83 + i * 34, { bl: 'middle', s: 12.5, c: c.ink }); });
        D.text(z.g, f.p.kind === 'global' ? 'part of the index for all' : 'index of these cars', x + 12, 192, { s: 11.5, c: c.ink2 });
        Object.entries(f.I[m]).forEach(([k, L], i) => { const hot = on && f.key === k; MLZ.rr(z.g, x + 12, 200 + i * 42, 174, 36, 7, { fill: hot ? FDZ.tint(z, 'green', 0.35) : c.surf, stroke: hot ? FDZ.col(z, 'green') : c.line, w: hot ? 2 : 1, dash: hot ? undefined : [4, 3] }); D.text(z.g, `${k}: ${L.join(', ') || 'none'}`, x + 22, 219 + i * 42, { bl: 'middle', s: 12.5, b: hot, c: c.ink }); });
      });
      if (f.fin) FDZ.banner(z, `${f.touch.length} of 3 machines were needed`, f.touch.length === 1);
    }
  });
})();

/* =====================================================================================================
   3.7  A pool of connections: who holds one, who uses one, who waits
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdpool', {
    title: 'A few connections for many requests',
    sub: 'Each request sends a query, does something else for three ticks, such as calling another service, and sends a second query. A query takes one tick. The question is when the connection is given back.',
    ask: 'Eight requests share two connections. How long does it take until all are served, and what are the connections doing in that time?',
    rule: 'LEND A CONNECTION FOR THE WORK IN THE DATABASE, NOT FOR THE THINKING IN BETWEEN',
    take: f => { const l = f[f.length - 1]; return `${l.n} requests were done after ${l.t} ticks. The connections were lent out for ${l.held} ticks and really worked for ${l.busy} of them.`; },
    W: 660, H: 430,
    params: [
      { k: 'n', label: 'Requests at the same moment', min: 2, max: 8, v: 8 },
      { k: 'c', label: 'Connections in the pool', min: 2, max: 4, v: 2 },
      { k: 'mode', label: 'The connection is given back', type: 'select', v: 'whole', opts: [['whole', 'After the whole request'], ['query', 'After each transaction']] }
    ],
    tips: [
      { t: 'The connection is kept for the whole request.', set: { n: 8, c: 2, mode: 'whole' }, play: true },
      { t: 'The same two connections, given back after each transaction.', set: { n: 8, c: 2, mode: 'query' }, play: true },
      { t: 'More connections help the wasteful way, but four are still slower than two that are used well.', set: { n: 8, c: 4, mode: 'whole' }, play: true }
    ],
    code: {
      python: `# after the whole request
@w1 with pool.connection() as db:
@w2     db.execute(first)
@w3     other_service()          # the connection stands idle
@w4     db.execute(second)

# after each transaction
@q1 with pool.connection() as db: db.execute(first)
@q2 other_service()              # the connection serves others
@q3 with pool.connection() as db: db.execute(second)`
    },
    frames(p) {
      const W = p.mode === 'whole', S = Array.from({ length: p.n }, () => ({ st: 0, has: false, row: [] })), q = S.map((_, i) => i), fr = [];
      let t = 0, held = 0, busy = 0, free = p.c;
      const add = o => fr.push({ rows: S.map(s => s.row.slice()), t, held, busy, n: p.n, p: { ...p }, ...o });
      add({ say: `${p.n} requests arrive at the same moment. The pool has ${p.c} connections.`, calc: `${p.n} requests, ${p.c} connections`, line: [] });
      while (S.some(s => s.st < 5) && t < 40) {
        const back = [];
        while (free > 0 && q.length) { const i = q.shift(); S[i].has = true; free--; }
        const nb = [], ni = [], nw = [], nt = [];
        S.forEach((s, i) => {
          if (s.st >= 5) return;
          const query = s.st === 0 || s.st === 4;
          if (query && !s.has) { s.row[t] = 'w'; nw.push(i); return; }
          if (s.has) held++;
          if (query) { s.row[t] = 'q'; busy++; nb.push(i); } else if (s.has) { s.row[t] = 'i'; ni.push(i); } else { s.row[t] = 't'; nt.push(i); }
          s.st++;
          if (s.has && (W ? s.st === 5 : true)) { s.has = false; back.push(i); }
          if (!W && s.st === 4) q.push(i);
        });
        free += back.length; t++;
        const say = ni.length ? `Tick ${t}: ${ni.length} connection${ni.length > 1 ? 's are' : ' is'} lent out and doing nothing, while ${nw.length} request${nw.length === 1 ? ' waits' : 's wait'}.` : nb.length ? `Tick ${t}: ${nb.length} quer${nb.length > 1 ? 'ies run' : 'y runs'}, ${nw.length} request${nw.length === 1 ? ' waits' : 's wait'} for a connection${nt.length ? `, ${nt.length} ${nt.length > 1 ? 'are' : 'is'} busy elsewhere without holding one` : ''}.` : `Tick ${t}: nobody needs a connection. All open requests are busy elsewhere.`;
        add({ say, calc: `worked ${busy} of ${held} lent ticks`, line: W ? (ni.length ? 'w3' : ['w1', 'w2', 'w4']) : (nb.length ? ['q1', 'q3'] : 'q2') });
      }
      add({ fin: true, say: `All ${p.n} requests are done after ${t} ticks. The connections worked for ${busy} of the ${held} ticks for which they were lent.`, calc: `${t} ticks`, line: [] });
      return fr;
    },
    paint(z, f) {
      const c = z.col, x0 = 96, w = Math.min(27, 552 / Math.max(20, f.t)), C = { q: ['accent', 0.75], i: ['orange', 0.6], t: ['green', 0.18], w: ['red', 0.16] };
      [['query', 'q'], ['holds it, idle', 'i'], ['busy elsewhere', 't'], ['waits', 'w']].forEach(([s, k], i) => { const x = 14 + i * 140; MLZ.rr(z.g, x, 14, 18, 18, 4, { fill: FDZ.tint(z, C[k][0], C[k][1]), stroke: c.line, w: 1 }); D.text(z.g, s, x + 25, 24, { bl: 'middle', s: 12, c: c.ink }); });
      f.rows.forEach((r, i) => {
        const y = 48 + i * 39; D.text(z.g, 'request ' + (i + 1), 14, y + 16, { bl: 'middle', s: 12.5, b: true, c: c.ink });
        r.forEach((k, t) => { const last = t === f.t - 1 && !f.fin; MLZ.rr(z.g, x0 + t * w, y, w - 3, 31, 5, { fill: FDZ.tint(z, C[k][0], C[k][1]), stroke: last ? c.ink : c.line, w: last ? 2 : 1 }); });
      });
      if (f.fin) FDZ.banner(z, `${f.t} ticks, connections busy for ${f.busy} of ${f.held}`, f.busy === f.held);
    }
  });
})();

/* =====================================================================================================
   3.7  Old row versions, VACUUM, and somebody who still looks at them
   ===================================================================================================== */
(() => {
  const { D } = MLZ, NM = ['a', 'b', 'c', 'd'];
  CW.trace('sdvacuum', {
    title: 'What an update leaves behind',
    sub: 'A table with four rows. Each page of the file has room for four versions. Every update writes a new version and leaves the old one lying there. VACUUM marks old versions as free space.',
    ask: 'The table always has four rows. Why does its file grow, and why does cleaning sometimes not help?',
    rule: 'VACUUM MAY FREE ONLY WHAT NO OPEN TRANSACTION CAN STILL SEE',
    take: f => { const l = f[f.length - 1]; return `Four rows, and the file has ${l.pages} page${l.pages > 1 ? 's' : ''}. ${l.p.old ? 'The open transaction may still need every version that existed when it began or came after, so VACUUM had to leave them.' : l.p.vac ? 'The space was used again, so the file stopped growing.' : 'Nobody cleaned up, so every change made the file longer.'}`; },
    W: 660, H: 400,
    params: [
      { k: 'rounds', label: 'How often every row is changed', min: 1, max: 3, v: 3 },
      { k: 'vac', label: 'VACUUM after each round', type: 'check', v: true },
      { k: 'old', label: 'An old transaction stays open', type: 'check', v: false }
    ],
    tips: [
      { t: 'Nobody cleans up.', set: { rounds: 3, vac: false, old: false }, play: true },
      { t: 'VACUUM after each round. The file stops growing at two pages.', set: { rounds: 3, vac: true, old: false }, play: true },
      { t: 'VACUUM runs just as often, but somebody forgot to close a transaction.', set: { rounds: 3, vac: true, old: true }, play: true }
    ],
    code: {
      python: `def update(row, value):
@find     place = free_space() or file.extend()
@new     place.write(row, value)
@dead     old_version(row).ended_by = my_transaction

def vacuum():
@each     for v in versions:
@see         if v.ended and nobody_can_see(v):
@free             free_space.add(v.place)`
    },
    frames(p) {
      const S = NM.map((n, i) => ({ n, v: 1, st: 'live' })), cur = [0, 1, 2, 3], ver = [1, 1, 1, 1], fr = [];
      const pages = () => Math.ceil(S.length / 4);
      const add = o => fr.push({ S: S.map(s => ({ ...s })), pages: pages(), p: { ...p }, ...o });
      add({ say: 'Four rows, each in its first version. The file has one page.', calc: '1 page', line: [] });
      if (p.old) add({ say: 'Somebody opens a transaction, reads, and goes to lunch without closing it. It must go on seeing the state of this moment.', calc: 'one old snapshot', line: [] });
      for (let r = 0; r < p.rounds; r++) {
        for (let i = 0; i < 4; i++) {
          let k = S.findIndex(s => s.st === 'free'); const re = k >= 0; if (!re) k = S.length;
          S[cur[i]].st = 'dead'; ver[i]++; S[k] = { n: NM[i], v: ver[i], st: 'live' }; const was = cur[i]; cur[i] = k;
          add({ at: k, was, say: `Row ${NM[i]} is changed. Version ${ver[i]} goes to place ${k + 1}${re ? ', which had been set free' : ' at the end of the file'}. Version ${ver[i] - 1} is dead.`, calc: `${S.filter(s => s.st === 'dead').length} dead, ${pages()} page${pages() > 1 ? 's' : ''}`, line: ['find', 'new', 'dead'] });
        }
        if (p.vac) {
          const d = S.filter(s => s.st === 'dead').length;
          if (!p.old) S.forEach(s => { if (s.st === 'dead') s.st = 'free'; });
          add({ vac: true, say: p.old ? `VACUUM finds ${d} dead versions. The transaction that is still open could ask for them, so all of them stay.` : `VACUUM finds ${d} dead versions that nobody can see. Their places are free for new versions. The file does not get shorter.`, calc: p.old ? `0 of ${d} freed ✗` : `${d} freed ✓`, line: ['each', 'see', 'free'] });
        }
      }
      add({ fin: true, say: `There are still four rows. The file has ${pages()} page${pages() > 1 ? 's' : ''} now.`, calc: `${pages()} page${pages() > 1 ? 's' : ''} for 4 rows`, line: [] });
      return fr;
    },
    paint(z, f) {
      const c = z.col, w = 152;
      for (let g = 0; g < 4; g++) {
        const x = 14 + g * (w + 8), has = g < f.pages; MLZ.rr(z.g, x, 34, w, 246, 12, { fill: has ? FDZ.tint(z, 'purple', 0.08) : c.bg, stroke: has ? c.line : c.line, w: 1.2, dash: has ? undefined : [4, 4] });
        D.text(z.g, has ? 'page ' + (g + 1) : 'not there', x + 12, 54, { s: 12.5, b: has, c: has ? c.ink : c.ink2 });
        for (let i = 0; i < 4 && has; i++) { const k = g * 4 + i, s = f.S[k], y = 66 + i * 52; const L = s && s.st === 'live', dd = s && s.st === 'dead';
          MLZ.rr(z.g, x + 10, y, w - 20, 44, 8, { fill: L ? FDZ.tint(z, 'accent', 0.3) : dd ? FDZ.tint(z, 'red', 0.2) : c.surf, stroke: f.at === k ? c.ink : f.was === k ? FDZ.col(z, 'red') : c.line, w: f.at === k || f.was === k ? 2.6 : 1, dash: s && s.st !== 'free' ? undefined : [4, 3] });
          if (s && s.st !== 'free') { D.text(z.g, `${s.n}, version ${s.v}`, x + 20, y + 16, { bl: 'middle', s: 12.5, b: L, c: c.ink }); D.text(z.g, L ? 'current' : 'dead', x + 20, y + 32, { bl: 'middle', s: 11, c: L ? c.ink2 : FDZ.col(z, 'red') }); } else D.text(z.g, s ? 'free again' : 'never used', x + 20, y + 23, { bl: 'middle', s: 11.5, c: c.ink2 }); }
      }
      D.text(z.g, 'the file of the table', 14, 22, { s: 12.5, b: true, c: c.ink });
      if (f.p.old) D.text(z.g, 'an old transaction is open', 646, 22, { a: 'right', s: 12.5, b: true, c: FDZ.col(z, 'orange') });
      const l = f.S.filter(s => s.st === 'live').length, d = f.S.filter(s => s.st === 'dead').length, e = f.pages * 4 - l - d;
      D.text(z.g, `${l} current, ${d} dead, ${e} free`, 14, 306, { s: 13, b: true, c: c.ink }); if (f.vac) D.text(z.g, 'VACUUM', 646, 306, { a: 'right', s: 13, b: true, c: FDZ.col(z, 'green') });
      if (f.fin) FDZ.banner(z, `4 rows in ${f.pages} page${f.pages > 1 ? 's' : ''}`, f.pages <= 2);
    }
  });
})();

/* =====================================================================================================
   3.7  Transaction numbers on a clock
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdxid', {
    title: 'When the transaction numbers come round again',
    sub: 'A small Postgres with only 16 transaction numbers, 0 to 15, in a circle. Seen from the current number, the 8 numbers behind it are the past and the rest is the future. A row is visible only if its number is in the past. Row A was written by number 2 and row B by number 5.',
    ask: 'Row A is never touched. How can it disappear?',
    rule: 'FREEZE OLD ROWS BEFORE THE CIRCLE REACHES THEM',
    take: f => { const l = f[f.length - 1]; return l.p.how === 'none' ? 'Nothing was deleted, and yet rows became invisible, because an old number suddenly counted as the future. Real databases never let it come this far.' : l.p.how === 'stop' ? 'Postgres stops giving out numbers before a row can vanish. The data is safe, and the shop is closed until VACUUM has run.' : 'A frozen row is visible to everybody, whatever the counter says. Its number no longer matters, and the circle can go on for ever.'; },
    W: 660, H: 420,
    params: [
      { k: 'how', label: 'What protects the rows', type: 'select', v: 'none', opts: [['none', 'Nothing'], ['stop', 'Stop before it is too late'], ['freeze', 'VACUUM freezes rows of age 5']] },
      { k: 'n', label: 'Transactions', min: 6, max: 14, v: 10 }
    ],
    tips: [
      { t: 'Without protection a row vanishes at number 11.', set: { how: 'none', n: 10 }, play: true },
      { t: 'The emergency stop. No row is lost, and nobody can write.', set: { how: 'stop', n: 10 }, play: true },
      { t: 'With freezing the numbers go round and nothing happens.', set: { how: 'freeze', n: 14 }, play: true }
    ],
    code: {
      python: `def visible(row):
@fro     if row.frozen: return True
@age     age = (current - row.number) % 16
@see     return age <= 8

def next_number():
@stop     if oldest_age() >= 7: raise Stop("run VACUUM first")
@next     return (current + 1) % 16

@vac # VACUUM: if age(row) >= 5: row.frozen = True`
    },
    frames(p) {
      const R = [{ n: 'A', x: 2, f: false }, { n: 'B', x: 5, f: false }], fr = []; let cur = 5;
      const age = r => (cur - r.x + 16) % 16, vis = r => r.f || age(r) <= 8;
      const add = o => fr.push({ R: R.map(r => ({ ...r, age: age(r), vis: vis(r) })), cur, p: { ...p }, ...o });
      add({ say: 'The counter stands at 5. Row A was written 3 transactions ago, row B just now. Both numbers lie in the past.', calc: 'age of A: 3, age of B: 0', line: ['age', 'see'] });
      let gone = [];
      for (let i = 0; i < p.n; i++) {
        if (p.how === 'stop' && Math.max(...R.map(age)) >= 7) { add({ stop: true, fin: true, say: `Row A has reached age 7. One step more would be allowed, but the server keeps a reserve and refuses new numbers. Reading still works, writing does not.`, calc: 'age 7 → stop', line: 'stop' }); return fr; }
        cur = (cur + 1) % 16; const now = R.filter(r => !vis(r) && !gone.includes(r.n)); gone = gone.concat(now.map(r => r.n));
        add({ hot: now.map(r => r.n), say: now.length ? `Number ${cur}. The number of row ${now[0].n} is now 9 steps back, which is the same as 7 steps ahead. It counts as the future, and the row is invisible.` : `Transaction ${cur} is given out.${cur === 0 ? ' After 15 comes 0 again.' : ''} ${R.map(r => r.f ? `Row ${r.n} is frozen.` : vis(r) ? `Row ${r.n} has age ${age(r)}.` : `Row ${r.n} cannot be seen.`).join(' ')}`, calc: R.map(r => r.f ? `${r.n}: frozen` : `${r.n}: ${age(r)}`).join(', '), line: now.length ? ['age', 'see'] : 'next' });
        if (p.how === 'freeze') R.forEach(r => { if (!r.f && age(r) >= 5) { const a = age(r); r.f = true; add({ hot: [r.n], say: `VACUUM comes by and finds row ${r.n} with age ${a}. Everybody can see it, so it is marked as frozen.`, calc: `${r.n}: frozen ✓`, line: ['vac', 'fro'] }); } });
      }
      const ok = R.every(vis);
      add({ fin: true, say: ok ? 'Both rows are still visible.' : `${gone.length === 1 ? 'Row ' + gone[0] + ' is' : 'Both rows are'} still in the file, and no query can see ${gone.length === 1 ? 'it' : 'them'}.`, calc: ok ? 'both visible ✓' : 'invisible ✗', line: [] });
      return fr;
    },
    paint(z, f) {
      const c = z.col, cx = 180, cy = 196, R = 128, at = (n, r) => { const a = n / 16 * 2 * Math.PI; return [cx + r * Math.sin(a), cy - r * Math.cos(a)]; };
      for (let n = 0; n < 16; n++) { const back = (f.cur - n + 16) % 16, past = back <= 8, me = n === f.cur, [x, y] = at(n, R); D.circle(z.g, x, y, me ? 20 : 16, { fill: me ? c.ink : past ? FDZ.tint(z, 'green', 0.4) : FDZ.tint(z, 'red', 0.22), stroke: c.line }); D.text(z.g, String(n), x, y + 1, { a: 'center', bl: 'middle', s: me ? 15 : 12.5, b: true, c: me ? c.bg : c.ink }); }
      f.R.forEach(r => { const [x, y] = at(r.x, R + 33); D.text(z.g, r.n, x, y + 1, { a: 'center', bl: 'middle', s: 16, b: true, c: r.vis ? c.ink : FDZ.col(z, 'red') }); });
      D.text(z.g, 'now', cx, cy - 20, { a: 'center', s: 12.5, c: c.ink2 }); D.text(z.g, String(f.cur), cx, cy + 14, { a: 'center', s: 30, b: true, c: c.ink }); const [hx, hy] = at(f.cur, R - 26), [ix, iy] = at(f.cur, 52); D.arrow(z.g, ix, iy, hx, hy, c.ink, 2.4);
      f.R.forEach((r, i) => { const y = 60 + i * 104, hot = (f.hot || []).includes(r.n); MLZ.rr(z.g, 380, y, 266, 88, 12, { fill: FDZ.tint(z, r.f ? 'accent' : r.vis ? 'green' : 'red', 0.18), stroke: hot ? c.ink : c.line, w: hot ? 2.8 : 1.2 }); D.text(z.g, 'row ' + r.n, 396, y + 24, { s: 14.5, b: true, c: c.ink }); D.text(z.g, r.f ? 'frozen, the number is ignored' : `number ${r.x}, age ${r.age}`, 396, y + 46, { s: 12.5, c: c.ink }); D.text(z.g, r.vis ? 'visible' : 'invisible', 396, y + 68, { s: 13, b: true, c: FDZ.col(z, r.vis ? 'green' : 'red') }); });
      MLZ.rr(z.g, 380, 282, 16, 16, 4, { fill: FDZ.tint(z, 'green', 0.4), stroke: c.line, w: 1 }); D.text(z.g, 'the past', 404, 291, { bl: 'middle', s: 12, c: c.ink }); MLZ.rr(z.g, 490, 282, 16, 16, 4, { fill: FDZ.tint(z, 'red', 0.22), stroke: c.line, w: 1 }); D.text(z.g, 'the future', 514, 291, { bl: 'middle', s: 12, c: c.ink });
      if (f.fin) { const ok = f.R.every(r => r.vis) && !f.stop; FDZ.banner(z, f.stop ? 'No new transactions until VACUUM has run' : ok ? 'Both rows are visible' : 'Rows vanished without being deleted', ok); }
    }
  });
})();

/* =====================================================================================================
   3.7  One SQL transaction on a distributed SQL database
   ===================================================================================================== */
(() => {
  const { D } = MLZ, ZN = ['zone A', 'zone B', 'zone C'];
  CW.trace('sdnewsql', {
    title: 'What a distributed SQL database does for one transaction',
    sub: 'The table is cut into ranges, and each range has three copies in three zones. The leader of a range has to hear from a majority before a write counts. In this picture both leaders are in zone A, where the client is too.',
    ask: 'Asha pays Bilal. Their rows lie in two ranges. How many times must messages cross between the zones before the client hears yes?',
    rule: 'EVERY WRITE WAITS FOR A MAJORITY, AND TWO RANGES MUST ALSO AGREE WITH EACH OTHER',
    take: f => { const l = f[f.length - 1]; return l.no ? 'With two of three zones gone there is no majority. The database refuses, and it does so in order not to give a wrong answer.' : `The client waited for ${l.rounds} round${l.rounds > 1 ? 's' : ''} between the zones, ${SDZ.r(l.ms)} ms. On a single Postgres without a waiting standby the same commit costs one write to a local disk.`; },
    W: 660, H: 420,
    params: [
      { k: 'how', label: 'The transaction', type: 'select', v: 'two', opts: [['one', 'Both rows in one range'], ['two', 'Two ranges, one step after the other'], ['par', 'Two ranges, commit sent together with the writes']] },
      { k: 'rtt', label: 'One round between zones, in ms', min: 1, max: 60, v: 2 },
      { k: 'down', label: 'Zones that are down', min: 0, max: 2, v: 0 }
    ],
    tips: [
      { t: 'Two ranges, the plain way: first prepare, then commit.', set: { how: 'two', rtt: 2, down: 0 }, play: true },
      { t: 'If both rows are in one range, a single round is enough.', set: { how: 'one', rtt: 2, down: 0 }, play: true },
      { t: 'The commit record travels together with the writes.', set: { how: 'par', rtt: 2, down: 0 }, play: true },
      { t: 'The copies stand on different continents, and one place is down.', set: { how: 'two', rtt: 60, down: 1 }, play: true },
      { t: 'Two places are down. There is no majority any more.', set: { how: 'one', rtt: 2, down: 2 }, play: true }
    ],
    code: {
      python: `BEGIN
@w1 UPDATE account SET money = money - 100 WHERE name = 'asha'
@w2 UPDATE account SET money = money + 100 WHERE name = 'bilal'
COMMIT

# inside the database
@prep for each range: leader.append(provisional value)
@maj     wait for a majority of its copies
@com record of the transaction = COMMITTED, again by majority
@ok answer the client
@res turn the provisional values into normal ones, later`
    },
    frames(p) {
      const fr = [], two = p.how !== 'one', st = { r: [[0, 0, 0], [0, 0, 0]], rec: [0, 0, 0] }, up = [0, 1, 2].filter(i => i < 3 - p.down); let ms = 0, rounds = 0;
      const add = o => fr.push({ st: JSON.parse(JSON.stringify(st)), ms, rounds, p: { ...p }, ...o });
      add({ say: `Each range has a copy in every zone.${p.down ? ` ${p.down === 1 ? 'Zone C is' : 'Zones B and C are'} down.` : ''}`, calc: `${3 - p.down} of 3 zones work`, line: [] });
      add({ say: two ? 'Asha is in range 1 and Bilal in range 2. The leaders of both ranges note a provisional value.' : 'Asha and Bilal are both in range 1. Its leader notes both changes at once.', calc: 'nothing has left zone A yet', line: ['w1', 'w2', 'prep'], act: two ? [0, 1] : [0], ...(st.r[0][0] = 1, two && (st.r[1][0] = 1), {}) });
      if (p.how === 'par') { st.rec[0] = 1; add({ say: 'The record of the transaction is written at the same time, with the list of the writes that belong to it.', calc: 'record: staging', line: 'com', act: [2] }); }
      if (up.length < 2) { add({ no: true, fin: true, say: 'The leader waits for a second copy and none is there. The transaction is not accepted, although zone A is healthy.', calc: '1 of 3 is no majority ✗', line: 'maj' }); return fr; }
      up.forEach(i => { st.r[0][i] = 1; if (two) st.r[1][i] = 1; if (p.how === 'par') st.rec[i] = 1; }); ms += p.rtt; rounds++;
      add({ go: true, say: `First round. The copies in the other zones store the ${two ? 'values of both ranges, at the same time' : 'change'}, and a majority has answered.`, calc: `${p.rtt} ms`, line: 'maj', act: p.how === 'par' ? [0, 1, 2] : two ? [0, 1] : [0] });
      if (p.how === 'two') {
        st.rec[0] = 1; up.forEach(i => { st.rec[i] = 1; }); ms += p.rtt; rounds++;
        add({ go: true, say: 'Second round. Only now may the record say committed, and this record must be safe on a majority as well. From this moment the transaction counts.', calc: `${p.rtt} + ${p.rtt} = ${ms} ms`, line: 'com', act: [2] });
      }
      add({ ok: true, say: `The client hears yes after about ${ms} ms${p.how === 'par' ? '. Since all writes named in the record are safe, the transaction counts, and no second round was needed' : ''}.`, calc: `${rounds} round${rounds > 1 ? 's' : ''} × ${p.rtt} = ${ms} ms`, line: 'ok' });
      if (two) { st.r = st.r.map(a => a.map(v => v ? 2 : 0)); add({ say: 'Later, without anybody waiting, the provisional values become normal ones.', calc: 'cleaned up afterwards', line: 'res', act: [0, 1] }); }
      add({ fin: true, say: `${rounds} round${rounds > 1 ? 's' : ''} between the zones for one transaction.${p.down === 1 ? ' The failed zone was not needed.' : ''}`, calc: `${ms} ms`, line: [] });
      return fr;
    },
    paint(z, f) {
      const c = z.col, two = f.p.how !== 'one', T = [['range 1', 'asha'], ['range 2', 'bilal'], ['record', 'of the transaction']], use = i => i === 0 || (two && (i < 2 || true));
      ZN.forEach((n, i) => {
        const x = 14 + i * 218, dn = i >= 3 - f.p.down; MLZ.rr(z.g, x, 14, 198, 322, 14, { fill: dn ? FDZ.tint(z, 'red', 0.1) : FDZ.tint(z, 'purple', 0.07), stroke: dn ? FDZ.col(z, 'red') : c.line, w: 1.3, dash: dn ? [5, 4] : undefined });
        D.text(z.g, n, x + 12, 37, { s: 13.5, b: true, c: c.ink }); D.text(z.g, dn ? 'down' : i ? 'copies' : 'leaders and client', x + 186, 37, { a: 'right', s: 11.5, c: dn ? FDZ.col(z, 'red') : c.ink2 });
        T.forEach((t, k) => { const y = 54 + k * 92, off = !use(k), v = k === 2 ? f.st.rec[i] : f.st.r[k][i], on = !dn && !off && (f.act || []).includes(k), s = off ? 'not needed' : dn ? 'no answer' : k === 2 ? (v ? f.p.how === 'par' && !f.ok && !f.fin && f.rounds < 1 ? 'staging' : f.p.how === 'par' && f.rounds < 1 ? 'staging' : 'committed' : 'not written yet') : v === 2 || (v && f.p.how === 'one' && f.rounds) ? 'new value' : v ? 'provisional value' : 'old value';
          MLZ.rr(z.g, x + 12, y, 174, 78, 10, { fill: off || dn ? c.bg : v ? FDZ.tint(z, k === 2 ? 'green' : v === 2 ? 'green' : 'orange', 0.26) : c.surf, stroke: on ? c.ink : c.line, w: on ? 2.6 : 1.1, dash: off ? [4, 3] : undefined });
          D.text(z.g, t[0] + (i === 0 && k < 2 && !off ? ', leader' : ''), x + 24, y + 24, { s: 12.5, b: !off, c: off ? c.ink2 : c.ink }); D.text(z.g, t[1], x + 24, y + 43, { s: 11.5, c: c.ink2 }); D.text(z.g, s, x + 24, y + 63, { s: 12, b: !!v && !dn, c: c.ink }); });
      });
      if (f.go) (f.act || [0]).forEach(k => { const y = 54 + k * 92; if (f.p.down < 2) { D.arrow(z.g, 201, y + 30, 243, y + 30, FDZ.col(z, 'accent'), 2.4); D.arrow(z.g, 243, y + 48, 201, y + 48, FDZ.col(z, 'green'), 2.4); } if (!f.p.down) { const q = y + 85; D.line(z.g, 178, y + 79, 178, q, FDZ.col(z, 'accent'), 2.4); D.line(z.g, 178, q, 482, q, FDZ.col(z, 'accent'), 2.4); D.arrow(z.g, 482, q, 482, y + 76, FDZ.col(z, 'accent'), 2.4); } });
      D.text(z.g, f.no ? 'waiting for a majority' : `waited so far: ${f.ms} ms`, 14, 358, { s: 13, b: true, c: c.ink });
      if (f.fin) FDZ.banner(z, f.no ? 'No majority, so no write' : `${f.rounds} round${f.rounds > 1 ? 's' : ''}, ${f.ms} ms`, !f.no);
    }
  });
})();

/* =====================================================================================================
   3.8  Sketches: a small hash shared by the three animations
   ===================================================================================================== */
const SDH = (s, seed = 0) => { let h = (2166136261 ^ Math.imul(seed + 1, 2654435769)) >>> 0; for (const ch of String(s)) { h ^= ch.codePointAt(0); h = Math.imul(h, 16777619) >>> 0; } h ^= h >>> 16; h = Math.imul(h, 2246822507) >>> 0; h ^= h >>> 13; h = Math.imul(h, 3266489909) >>> 0; return (h ^ (h >>> 16)) >>> 0; };
const SDWORDS = (s, max) => String(s || '').toLowerCase().split(/[\s,]+/).map(x => x.replace(/[^a-z0-9]/g, '').slice(0, 8)).filter(Boolean).slice(0, max);

/* =====================================================================================================
   3.8  Bloom filter
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdbloom', {
    title: 'A row of lamps that remembers words',
    sub: 'Each word switches on a few lamps, chosen by hash functions. Later we ask for other words. Up to 8 words to remember and 4 to ask for, separated by commas.',
    ask: 'The filter does not store a single word. How can it still say with certainty that a word is new?',
    rule: 'ONE DARK LAMP: SURELY NEW.  ALL LAMPS ON: PROBABLY SEEN',
    take: f => { const l = f[f.length - 1]; return `${l.on} of ${l.p.m} lamps are on. ${l.fp ? `${l.fp} new word${l.fp > 1 ? 's were' : ' was'} taken for a known one, because other words had switched on all of its lamps.` : 'This time no new word was mistaken for a known one.'} A word that was put in is never denied.`; },
    W: 660, H: 400,
    params: [
      { k: 'put', label: 'Words to remember', type: 'text', v: 'owl, cat, dog' },
      { k: 'ask', label: 'Words to ask for', type: 'text', v: 'cat, fox, bat' },
      { k: 'm', label: 'Lamps', min: 8, max: 32, step: 4, v: 16 },
      { k: 'k', label: 'Lamps for each word', min: 1, max: 5, v: 2 }
    ],
    tips: [
      { t: 'Three words, two lamps each. Then three questions.', set: { put: 'owl, cat, dog', ask: 'cat, fox, bat', m: 16, k: 2 }, play: true },
      { t: 'Eight words in the same 16 lamps. Nearly everything looks known.', set: { put: 'owl, cat, dog, hen, pig, bee, ant, elk', ask: 'cat, fox, bat, cow', m: 16, k: 2 }, play: true },
      { t: 'The same eight words with 32 lamps.', set: { put: 'owl, cat, dog, hen, pig, bee, ant, elk', ask: 'cat, fox, bat, cow', m: 32, k: 2 }, play: true }
    ],
    code: {
      python: `def places(word):
@pl     return [hash(word, i) % M for i in range(K)]

def add(word):
@add     for p in places(word): lamps[p] = 1

def seen(word):
@ask     for p in places(word):
@no         if lamps[p] == 0: return False   # surely new
@yes     return True                          # probably seen`
    },
    frames(p) {
      const W = SDWORDS(p.put, 8), Q = SDWORDS(p.ask, 4), L = Array(p.m).fill(0), fr = [], done = []; let fp = 0;
      const pl = w => Array.from({ length: p.k }, (_, i) => SDH(w, i) % p.m);
      const add = o => fr.push({ L: L.slice(), on: L.filter(Boolean).length, fp, done: done.map(x => ({ ...x })), p: { ...p }, ...o });
      add({ say: `${p.m} lamps, all dark. Nothing has been seen yet.`, calc: `${p.m} bits`, line: [] });
      W.forEach(w => { const P = pl(w), nu = [...new Set(P.filter(x => !L[x]))]; P.forEach(x => { L[x] = 1; }); add({ hot: P, w, md: 'in', say: `The word ${w} belongs to the lamps ${P.join(' and ')}. ${nu.length ? `Newly switched on: ${nu.join(' and ')}.` : 'All of them were on already.'}`, calc: `${w} → ${P.join(', ')}`, line: ['pl', 'add'] }); });
      Q.forEach(w => { const P = pl(w), bad = P.find(x => !L[x]), real = W.includes(w), yes = bad === undefined; if (yes && !real) fp++; done.push({ w, r: yes ? real ? 'known, and that is right' : 'known, and that is wrong' : 'surely new', bad: yes && !real, yes }); add({ hot: P, w, md: yes ? 'yes' : 'no', dark: bad, say: yes ? `Lamps ${P.join(' and ')} are on, so the filter says that ${w} was probably seen. ${real ? 'It was.' : 'It never was. Other words had switched these lamps on.'}` : `Lamp ${bad} is dark. If ${w} had been put in, this lamp would be on. So it is surely new.`, calc: `${w}: ${P.map(x => L[x]).join(', ')} → ${yes ? 'maybe' : 'no'}`, line: yes ? ['pl', 'ask', 'yes'] : ['pl', 'ask', 'no'] }); });
      const on = L.filter(Boolean).length;
      add({ fin: true, say: `${on} of ${p.m} lamps are on. For a random new word, the chance to meet only burning lamps is ${on}/${p.m} for each lamp, multiplied ${p.k} time${p.k > 1 ? 's' : ''}.`, calc: `(${on}/${p.m})^${p.k} = ${SDZ.r((on / p.m) ** p.k * 100, 1)}%`, line: [] });
      return fr;
    },
    paint(z, f) {
      const c = z.col, m = f.p.m, per = 16, w = 38;
      for (let i = 0; i < m; i++) { const r = Math.floor(i / per), x = 34 + (i % per) * 39.5, y = 74 + r * 76, on = f.L[i], hot = (f.hot || []).includes(i), dk = f.dark === i; D.circle(z.g, x, y, hot ? 17 : 14, { fill: on ? FDZ.col(z, 'orange') : c.surf, stroke: dk ? FDZ.col(z, 'red') : hot ? c.ink : c.line, w: hot ? 3 : 1.4 }); D.text(z.g, on ? '1' : '0', x, y + 1, { a: 'center', bl: 'middle', s: 13, b: true, c: on ? '#1b1b1b' : c.ink2 }); D.text(z.g, String(i), x, y + 31, { a: 'center', s: 11, c: c.ink2 }); }
      if (f.w) D.text(z.g, f.md === 'in' ? `put in: ${f.w}` : `asked for: ${f.w}`, 14, 30, { s: 16, b: true, c: c.ink }); else D.text(z.g, 'the lamps', 14, 30, { s: 14, b: true, c: c.ink });
      D.text(z.g, `${f.on} of ${m} on`, 646, 30, { a: 'right', s: 13, b: true, c: c.ink2 });
      f.done.forEach((q, i) => { const x = 14 + (i % 2) * 320, y = 220 + Math.floor(i / 2) * 60; MLZ.rr(z.g, x, y, 312, 50, 10, { fill: FDZ.tint(z, q.bad ? 'red' : q.yes ? 'green' : 'accent', 0.18), stroke: c.line, w: 1.1 }); D.text(z.g, q.w, x + 14, y + 26, { bl: 'middle', s: 14, b: true, c: c.ink }); D.text(z.g, q.r, x + 298, y + 26, { a: 'right', bl: 'middle', s: 12.5, c: c.ink }); });
      if (f.fin) FDZ.banner(z, f.fp ? `${f.fp} false alarm${f.fp > 1 ? 's' : ''}, no word forgotten` : 'No false alarm, no word forgotten', !f.fp);
    }
  });
})();

/* =====================================================================================================
   3.8  How many hash functions: the curve with a lowest point
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdbloomk', {
    title: 'How many lamps for each word',
    sub: 'The filter has a fixed number of bits for each key. The trace tries 1 to 12 hash functions and calculates the share of false alarms each time.',
    ask: 'More lamps for each word mean more tests for a stranger. Why does the error rise again after a certain point?',
    rule: 'THE BEST FILTER IS HALF FULL',
    take: f => { const l = f[f.length - 1]; return `With ${l.p.b} bits for each key the best number is ${l.best}, with ${SDZ.r(l.E[l.best - 1] * 100, 2)} percent false alarms. At that point about half of the bits are on.`; },
    W: 660, H: 400,
    params: [{ k: 'b', label: 'Bits for each key', min: 4, max: 16, v: 10 }],
    tips: [
      { t: 'Ten bits for each key, a very common choice.', set: { b: 10 }, play: true },
      { t: 'Only five bits for each key.', set: { b: 5 }, play: true },
      { t: 'Sixteen bits. The curve falls very low.', set: { b: 16 }, play: true }
    ],
    code: {
      python: `for k in range(1, 13):
@z     dark = exp(-k / bits_per_key)     # share of bits still 0
@on     on = 1 - dark
@e     error = on ** k                   # k lamps, all on by chance

@best best_k = bits_per_key * ln(2)         # 0.693 × bits`
    },
    frames(p) {
      const E = [], O = [], fr = []; const add = o => fr.push({ E: E.slice(), O: O.slice(), p: { ...p }, ...o });
      add({ say: `Each key may use ${p.b} bits on average. We try one hash function first.`, calc: `m ÷ n = ${p.b}`, line: [] });
      let best = 1;
      for (let k = 1; k <= 12; k++) { const on = 1 - Math.exp(-k / p.b), e = on ** k; E.push(e); O.push(on); const was = best; if (e < E[best - 1]) best = k; add({ k, best, say: `${k} hash function${k > 1 ? 's' : ''}: ${SDZ.r(on * 100, 0)} percent of the bits are on, and a stranger meets only burning ones in ${SDZ.r(e * 100, 2)} percent of the cases. ${k === 1 ? '' : best === k ? 'Better than before.' : was === k - 1 ? 'Worse than before. The filter is getting too full.' : 'Still worse.'}`, calc: `${SDZ.r(on, 3)}^${k} = ${SDZ.r(e * 100, 2)}%`, line: ['z', 'on', 'e'] }); }
      add({ best, fin: true, say: `The lowest point is at ${best}. The formula says ${p.b} × 0.693 = ${SDZ.r(p.b * Math.LN2, 2)}.`, calc: `k = ${best}, error ${SDZ.r(E[best - 1] * 100, 2)}% ✓`, line: 'best' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, y0 = 300, H = 240, mx = Math.max(1 - Math.exp(-1 / f.p.b), 0.02), lo = Math.max(1e-5, 0.6185 ** f.p.b / 2), h = e => Math.max(8, H * (Math.log(e) - Math.log(lo)) / (Math.log(mx) - Math.log(lo)));
      D.text(z.g, 'share of false alarms (each line is ten times less)', 14, 26, { s: 12.5, b: true, c: c.ink });
      for (const t of [0.1, 0.01, 0.001, 0.0001]) if (t < mx && t > lo) { const y = y0 - h(t); D.line(z.g, 58, y, 646, y, c.line, 1, [4, 4]); D.text(z.g, t * 100 + '%', 52, y, { a: 'right', bl: 'middle', s: 11.5, c: c.ink2 }); }
      for (let k = 1; k <= 12; k++) { const x = 66 + (k - 1) * 48.5; D.text(z.g, String(k), x + 20, y0 + 18, { a: 'center', s: 12.5, b: f.best === k && f.fin, c: c.ink }); if (k > f.E.length) continue; const e = f.E[k - 1], hh = h(e), b = f.best === k; MLZ.rr(z.g, x, y0 - hh, 40, hh, 5, { fill: FDZ.tint(z, b ? 'green' : 'accent', b ? 0.7 : 0.45), stroke: f.k === k ? c.ink : c.line, w: f.k === k ? 2.6 : 1 }); D.text(z.g, SDZ.r(e * 100, e < 0.01 ? 2 : 1) + '%', x + 20, y0 - hh - 7, { a: 'center', s: 10.5, b: true, c: c.ink }); }
      D.text(z.g, 'hash functions for each key', 356, y0 + 38, { a: 'center', s: 12, c: c.ink2 });
      if (f.fin) FDZ.banner(z, `Best with ${f.best}, ${SDZ.r(f.O[f.best - 1] * 100, 0)} percent of the bits on`, true);
    }
  });
})();

/* =====================================================================================================
   3.8  Count-min sketch
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdcms', {
    title: 'Counting with a table that is too small',
    sub: 'Three rows of counters, each with its own hash function. Every word adds one in each row. The answer for a word is the smallest of its three counters. Up to 24 words.',
    ask: 'Different words share the same counters. Why is the smallest of the three counters the best answer, and why can it never be too low?',
    rule: 'ADD IN EVERY ROW, ANSWER WITH THE SMALLEST',
    take: f => { const l = f[f.length - 1]; return `${l.bad} of ${l.rows.length} words are counted too high, and none too low. A counter can only receive too much, never too little, and the row with the fewest strangers comes closest to the truth.`; },
    W: 660, H: 430,
    params: [
      { k: 's', label: 'The stream of words', type: 'text', v: 'tea milk tea rice tea salt milk tea corn tea bean milk plum tea oat tea' },
      { k: 'w', label: 'Counters in each row', min: 4, max: 12, v: 6 },
      { k: 'd', label: 'Rows', min: 1, max: 3, v: 3 }
    ],
    tips: [
      { t: 'Sixteen words, three rows.', set: { s: 'tea milk tea rice tea salt milk tea corn tea bean milk plum tea oat tea', w: 6, d: 3 }, play: true },
      { t: 'The same with a single row. Rare words pay for the frequent one.', set: { s: 'tea milk tea rice tea salt milk tea corn tea bean milk plum tea oat tea', w: 6, d: 1 }, play: true },
      { t: 'Twelve counters in each row.', set: { s: 'tea milk tea rice tea salt milk tea corn tea bean milk plum tea oat tea', w: 12, d: 3 }, play: true }
    ],
    code: {
      python: `def add(word):
    for row in range(D):
@add         table[row][hash(word, row) % W] += 1

def count(word):
@min     return min(table[row][hash(word, row) % W] for row in range(D))`
    },
    frames(p) {
      const S = SDWORDS(p.s, 24), T = Array.from({ length: p.d }, () => Array(p.w).fill(0)), fr = [], real = {}; const at = w => T.map((_, r) => SDH(w, r + 40) % p.w); let rows = [], bad = 0;
      const add = o => fr.push({ T: T.map(r => r.slice()), rows: rows.map(r => ({ ...r })), bad, n: S.length, p: { ...p }, ...o });
      add({ say: `${p.d * p.w} counters, all at zero. No word will be stored.`, calc: `${p.d} × ${p.w} counters`, line: [] });
      S.forEach((w, i) => { const A = at(w); A.forEach((c, r) => { T[r][c]++; }); real[w] = (real[w] || 0) + 1; add({ i, w, A, say: `${w} adds one to counter ${A.join(', ')} of the ${p.d > 1 ? p.d + ' rows' : 'row'}.`, calc: `${w} → ${A.join(', ')}`, line: 'add' }); });
      Object.keys(real).sort((a, b) => real[b] - real[a]).slice(0, 8).forEach(w => { const A = at(w), V = A.map((c, r) => T[r][c]), est = Math.min(...V); if (est > real[w]) bad++; rows.push({ w, est, real: real[w] }); add({ w, A, q: V.indexOf(est), say: `Asked for ${w}: the counters say ${V.join(', ')}. The smallest is ${est}, and the truth is ${real[w]}.`, calc: `min(${V.join(', ')}) = ${est}${est === real[w] ? ' ✓' : ' ✗'}`, line: 'min' }); });
      add({ fin: true, say: `${S.length} words went in. ${bad ? `${bad} of ${rows.length} answers ${bad > 1 ? 'are' : 'is'} too high` : 'All answers are right'}, and none is too low.`, calc: `${bad} too high, 0 too low`, line: [] });
      return fr;
    },
    paint(z, f) {
      const c = z.col, W = f.p.w, cw = Math.min(62, 540 / W);
      D.text(z.g, f.w ? f.w : 'three rows of counters'.replace('three rows', f.p.d > 1 ? f.p.d + ' rows' : 'one row'), 14, 28, { s: f.w ? 17 : 14, b: true, c: c.ink }); if (f.i !== undefined) D.text(z.g, `word ${f.i + 1} of ${f.n}`, 646, 28, { a: 'right', s: 12.5, c: c.ink2 });
      f.T.forEach((r, j) => { const y = 44 + j * 56; D.text(z.g, 'row ' + (j + 1), 14, y + 23, { bl: 'middle', s: 12.5, b: true, c: c.ink }); r.forEach((v, i) => { const hot = f.A && f.A[j] === i, x = 84 + i * (cw + 4); MLZ.rr(z.g, x, y, cw, 44, 7, { fill: hot ? FDZ.tint(z, f.q === j ? 'green' : 'orange', 0.45) : v ? FDZ.tint(z, 'accent', Math.min(0.5, 0.08 + v * 0.04)) : c.surf, stroke: hot ? c.ink : c.line, w: hot ? 2.4 : 1 }); D.text(z.g, String(v), x + cw / 2, y + 23, { a: 'center', bl: 'middle', s: 14, b: !!v, c: v ? c.ink : c.ink2 }); }); });
      f.rows.forEach((r, i) => { const x = 14 + (i % 4) * 160, y = 224 + Math.floor(i / 4) * 74, ok = r.est === r.real; MLZ.rr(z.g, x, y, 152, 64, 10, { fill: FDZ.tint(z, ok ? 'green' : 'red', 0.18), stroke: c.line, w: 1 }); D.text(z.g, r.w, x + 12, y + 22, { bl: 'middle', s: 13.5, b: true, c: c.ink }); D.text(z.g, `answer ${r.est}, truth ${r.real}`, x + 12, y + 45, { bl: 'middle', s: 12, c: c.ink }); });
      if (f.fin) FDZ.banner(z, f.bad ? `${f.bad} of ${f.rows.length} too high, none too low` : 'All right this time, none too low', !f.bad);
    }
  });
})();

/* =====================================================================================================
   3.8  HyperLogLog with sixteen registers
   ===================================================================================================== */
(() => {
  const { D } = MLZ;
  CW.trace('sdhll', {
    title: 'Counting visitors by their rarest coin tosses',
    sub: 'The hash of each visitor is a row of random bits. The first four bits choose one of 16 registers. In the rest we count up to the first 1. Each register keeps only the largest number that it has seen.',
    ask: 'Sixteen small numbers are all that is kept. How can they tell whether 20 or 300 different visitors came?',
    rule: 'KEEP ONLY THE RECORD. MANY VISITORS MAKE HIGH RECORDS',
    take: f => { const l = f[f.length - 1]; return `${l.n} different visitors came, and the 16 registers say about ${l.est}. With so few registers an error of about 26 percent is normal. With 16,384 registers, as in Redis, it is 0.81 percent.`; },
    W: 660, H: 420,
    params: [
      { k: 'n', label: 'Different visitors', min: 10, max: 400, step: 10, v: 100 },
      { k: 'seed', label: 'Another crowd', min: 1, max: 9, v: 1 },
      { k: 'twice', label: 'Everybody comes twice', type: 'check', v: false }
    ],
    tips: [
      { t: 'A hundred visitors.', set: { n: 100, seed: 1, twice: false }, play: true },
      { t: 'The same hundred come twice. The registers do not change.', set: { n: 100, seed: 1, twice: true }, play: true },
      { t: 'Four hundred visitors. The records are about two higher.', set: { n: 400, seed: 1, twice: false }, play: true }
    ],
    code: {
      python: `def add(visitor):
@bits     bits = hash(visitor)
@reg     i = first four bits
@run     rank = position of the first 1 in the rest
@max     M[i] = max(M[i], rank)

def count():
@sum     E = 0.673 * 16 * 16 / sum(2 ** -m for m in M)
@small     if E <= 40 and 0 in M: E = 16 * ln(16 / M.count(0))
@ret     return E`
    },
    frames(p) {
      const M = Array(16).fill(0), fr = [], add = o => fr.push({ M: M.slice(), n: p.n, p: { ...p }, ...o });
      const put = i => { const h = SDH('visitor' + i, p.seed * 7), b = h.toString(2).padStart(32, '0'), r = parseInt(b.slice(0, 4), 2), k = b.slice(4).indexOf('1') + 1 || 29, up = k > M[r], was = M[r]; if (up) M[r] = k; return { b, r, k, up, was }; };
      add({ say: 'Sixteen registers, all at 0.', calc: '16 registers', line: [] });
      const one = Math.min(8, p.n);
      for (let i = 0; i < one; i++) { const q = put(i); add({ q, r: q.r, cnt: i + 1, say: `Visitor ${i + 1}. The first four bits are ${q.b.slice(0, 4)}, so register ${q.r} is responsible. After them the first 1 stands at place ${q.k}. ${q.up ? `That is more than ${q.was} and is written down.` : `The register already holds ${q.was}, so nothing changes.`}`, calc: `register ${q.r}: max(${q.was}, ${q.k}) = ${Math.max(q.was, q.k)}`, line: ['bits', 'reg', 'run', 'max'] }); }
      const st = [...new Set([20, 50, 100, 200, 300, 400, p.n].filter(x => x > one && x <= p.n))].sort((a, b) => a - b); let at = one;
      st.forEach(t => { const ch = new Set(); for (; at < t; at++) { const q = put(at); if (q.up) ch.add(q.r); } add({ ch: [...ch], cnt: t, say: `Up to visitor ${t}, ${ch.size} register${ch.size === 1 ? '' : 's'} got a new record. New records become rarer, because they need ever longer runs of zeros.`, calc: `${t} visitors, highest record ${Math.max(...M)}`, line: 'max' }); });
      if (p.twice) { const b4 = M.join(); for (let i = 0; i < p.n; i++) put(i); add({ cnt: p.n, say: `All ${p.n} come again. The same visitor has the same hash, so ${b4 === M.join() ? 'not one register changes' : 'something changed'}.`, calc: '0 new records', line: 'max' }); }
      const S = M.reduce((a, m) => a + 2 ** -m, 0), E = 0.673 * 256 / S, V = M.filter(m => !m).length, sm = E <= 40 && V > 0, est = Math.round(sm ? 16 * Math.log(16 / V) : E);
      add({ cnt: p.n, say: `Now the count. For each register take one half to the power of its record and add them all up. The sum is ${SDZ.r(S, 3)}.`, calc: `0.673 × 16² ÷ ${SDZ.r(S, 3)} = ${SDZ.r(E, 1)}`, line: 'sum' });
      if (sm) add({ cnt: p.n, say: `The result is small and ${V} register${V > 1 ? 's are' : ' is'} still empty. In this case the number of empty ones tells more.`, calc: `16 × ln(16 ÷ ${V}) = ${est}`, line: 'small' });
      add({ cnt: p.n, est, fin: true, say: `The registers say ${est}, and there were ${p.n}. That is ${SDZ.r(Math.abs(est - p.n) / p.n * 100, 0)} percent off.`, calc: `${est} for ${p.n}`, line: 'ret' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, y0 = 312, u = 15;
      if (f.q) { const b = f.q.b, x0 = 14; D.text(z.g, 'hash', x0, 34, { s: 12.5, b: true, c: c.ink }); for (let i = 0; i < 24; i++) { const x = 58 + i * 22, reg = i < 4, one = i === 3 + f.q.k, run = i >= 4 && i < 3 + f.q.k; MLZ.rr(z.g, x, 18, 20, 26, 5, { fill: reg ? FDZ.tint(z, 'purple', 0.35) : one ? FDZ.tint(z, 'green', 0.6) : run ? FDZ.tint(z, 'orange', 0.35) : c.surf, stroke: c.line, w: 1 }); D.text(z.g, b[i], x + 10, 32, { a: 'center', bl: 'middle', s: 13, b: reg || one || run, c: reg || one || run ? c.ink : c.ink2 }); } D.text(z.g, `register ${f.q.r}`, 58, 62, { s: 12, b: true, c: c.ink }); D.text(z.g, `first 1 at place ${f.q.k}`, 150, 62, { s: 12, b: true, c: c.ink }); }
      else D.text(z.g, f.cnt ? `${f.cnt} visitors so far` : 'nobody yet', 14, 34, { s: 15, b: true, c: c.ink });
      f.M.forEach((m, i) => { const x = 16 + i * 40, hot = f.r === i, ch = (f.ch || []).includes(i), hh = Math.min(14, m) * u; if (m) MLZ.rr(z.g, x, y0 - hh, 32, hh, 5, { fill: FDZ.tint(z, hot || ch ? 'orange' : 'accent', 0.55), stroke: hot ? c.ink : c.line, w: hot ? 2.6 : 1 }); else MLZ.rr(z.g, x, y0 - 5, 32, 5, 2, { fill: c.bg, stroke: hot ? c.ink : c.line, w: 1 }); D.text(z.g, String(m), x + 16, y0 - hh - 9, { a: 'center', s: 13.5, b: true, c: c.ink }); D.text(z.g, String(i), x + 16, y0 + 17, { a: 'center', s: 11, c: c.ink2 }); });
      D.text(z.g, 'the sixteen registers and their records', 14, y0 + 38, { s: 12, c: c.ink2 });
      if (f.fin) FDZ.banner(z, `Answer ${f.est}, truth ${f.n}`, Math.abs(f.est - f.n) / f.n <= 0.3);
    }
  });
})();
