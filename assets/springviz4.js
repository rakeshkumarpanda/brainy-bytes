/* ===== Interactive animations for the Spring Boot chapters on background work, modules, shipping and the last chapter =====
   Loaded after assets/springviz.js, which also brings the styles (sv-...).
   <div class="viz" data-viz="jqpool"></div>     tasks for a pool: run, queue, extra thread or refusal
   <div class="viz" data-viz="jqwait"></div>     guests who wait: 200 threads, virtual threads or an event loop
   <div class="viz" data-viz="jqclock"></div>    two jobs on the clock with one thread or two
   <div class="viz" data-viz="jqcommit"></div>   a listener before or after the commit, and what goes wrong
   <div class="viz" data-viz="jqtray"></div>     the outbox and a crash at a chosen moment
   <div class="viz" data-viz="jqskip"></div>     workers at one table of jobs, with and without skip locked
   <div class="viz" data-viz="jqpart"></div>     keys, partitions and the readers of a group (the hash is the one of Kafka)
   <div class="viz" data-viz="jzfar"></div>      calls between parts: in one program or over the network, time and failures
   <div class="viz" data-viz="jzwall"></div>     may this class use that one: the rules of Spring Modulith
   <div class="viz" data-viz="jzcycle"></div>    arrows between modules, and whether they form a circle
   <div class="viz" data-viz="jzreg"></div>      the registry of events: failure, plug, restart and trying again
   <div class="viz" data-viz="jhlayer"></div>    what has to travel at a release: one big file or layers
   <div class="viz" data-viz="jhcache"></div>    does the AOT cache fit: folder, options, jar
   <div class="viz" data-viz="jhstop"></div>     the last seconds of a copy: list, wait, signal, deadline
   <div class="viz" data-viz="jhpool"></div>     answers a second for a pool, and the connections of all copies
   <div class="viz" data-viz="jhmem"></div>      heap and the rest in a box with a limit
   The words around each animation (question, rule, takeaway) are in assets/why/java.js.
   All widgets use stage(): inputs at the top, a build function that returns the steps, a list as the picture. */
(() => {
  const K = VIZ.kit, W = VIZ.widgets, esc = K.esc, $ = K.$;
  const row = (label, inner) => `<div class="vz-row"><span class="jv-lbl">${label}</span>${inner}</div>`;
  const chips = (name, items) => `<div class="sv-chips" data-chips="${name}">${items.map(([k, t, on]) => `<button type="button" class="sv-chip${on ? ' on' : ''}" data-c="${k}" aria-pressed="${on ? 'true' : 'false'}">${t}</button>`).join('')}</div>`;
  const isOn = (b, name, k) => !!$(`[data-chips="${name}"] [data-c="${k}"].on`, b);
  const inp = (k, v, label, w = 90) => `<input class="jv-in" data-in="${k}" value="${esc(String(v))}" aria-label="${label}" style="width:${w}px;max-width:100%">`;
  const sel = (k, label, items, v) => `<select class="sv-sel" data-in="${k}" aria-label="${label}" style="max-width:100%;min-width:0">${items.map(([a, t]) => `<option value="${esc(a)}"${a === v ? ' selected' : ''}>${esc(t)}</option>`).join('')}</select>`;
  const val = (b, k) => $(`[data-in="${k}"]`, b).value.trim();
  const int = (b, k, lo, hi, d) => { const n = Math.round(+val(b, k)); return Number.isFinite(n) && val(b, k) !== '' ? Math.max(lo, Math.min(hi, n)) : d; };
  const li = (cls, head, small) => `<li class="${cls}"><b>${head}</b>${small ? `<small>${small}</small>` : ''}</li>`;
  const many = (n, one, more) => `${num(n)} ${n === 1 ? one : more || one + 's'}`;
  const num = x => x.toLocaleString('en-US');
  const OK = 'var(--ok-line)', HOT = 'var(--hl-line)', NO = 'var(--bad-line)', GAP = 'transparent';
  /* a line with a coloured bar: parts are [width in percent, colour] */
  const bar = (head, parts, small, cls = '') => `<li class="${cls}"><b>${head}</b><span style="display:flex;height:12px;border-radius:6px;overflow:hidden;background:var(--surface);margin:4px 0">${parts.map(([w, c]) => `<span style="width:${Math.max(0, w)}%;background:${c}"></span>`).join('')}</span><small>${small}</small></li>`;
  const secs = ms => ms < 1000 ? Math.round(ms) + ' ms' : ms < 120000 ? +(ms / 1000).toFixed(1) + ' s' : +(ms / 60000).toFixed(1) + ' minutes';
  /* o: title, sub, top (inputs), empty (text before the first step), res (first text of the result), build(b) -> [{rows, m, res, bad}] */
  const stage = (el, o) => {
    const b = K.shell(el, o.title, o.sub);
    b.innerHTML = `${o.top}<ul class="sv-list" data-list></ul>${o.res ? '<p style="margin:6px 0"><span class="jv-res" data-res></span></p>' : ''}<div class="vz-msg" aria-live="polite"></div><div class="vz-p"></div>`;
    let steps = [];
    const P = K.Player($('.vz-p', b), f => {
      const st = f ? steps[f - 1] : { rows: '', m: 'Press ▶ Play.' };
      $('[data-list]', b).innerHTML = st.rows || li('dim', o.empty);
      if (o.res) { const r = $('[data-res]', b); r.textContent = st.res || o.res; r.className = 'jv-res' + (st.res ? (st.bad ? ' no' : ' yes') : ''); }
      $('.vz-msg', b).innerHTML = f ? `<b>Step ${f} of ${steps.length}.</b> ${st.m}` : st.m;
    }, o.speed || 1500);
    const go = () => { steps = o.build(b); P.load(steps.length + 1); };
    b.querySelectorAll('[data-chips]').forEach(c => c.addEventListener('click', e => {
      const x = e.target.closest('button'); if (!x) return;
      const on = !x.classList.contains('on'); x.classList.toggle('on', on); x.setAttribute('aria-pressed', on ? 'true' : 'false'); go();
    }));
    b.querySelectorAll('[data-in]').forEach(i => i.addEventListener(i.tagName === 'SELECT' ? 'change' : 'input', go));
    go();
  };

  /* ---------- jqpool: what a pool does with tasks that arrive together ---------- */
  W.jqpool = el => stage(el, {
    title: 'Where does each letter go', sub: 'Letters arrive in the same moment. Choose the pool, then press Play and follow where they end up.',
    top: `${row('Letters', inp('n', 20, 'Letters', 60))} ${row('core-size', inp('c', 8, 'core-size', 50))} ${row('max-size', inp('m', 8, 'max-size', 50))} ${row('queue-capacity, 0 for no limit', inp('q', 0, 'queue-capacity', 60))} ${row('Seconds for each', inp('t', 1, 'Seconds', 50))}`,
    empty: 'nobody writes', res: 'nothing done yet',
    build: b => {
      const n = int(b, 'n', 1, 100000, 20), c = int(b, 'c', 1, 1000, 8), m = Math.max(c, int(b, 'm', 1, 1000, 8)), q = int(b, 'q', 0, 1e6, 0), t = int(b, 't', 1, 600, 1);
      const run = Math.min(n, c), que = q ? Math.min(q, n - run) : n - run, extra = q ? Math.min(m - c, n - run - que) : 0, no = n - run - que - extra, W0 = run + extra, rounds = Math.ceil((n - no) / W0), rows = [], out = [];
      const add = (l, msg, res, bad) => { rows.push(l); out.push({ rows: rows.join(''), m: msg, res, bad }); };
      add(li('ok', `${many(run, 'letter')} on the desks`, `${num(run)} of ${num(c)} core threads write`), `The first ones get a thread each, up to core-size, which is ${num(c)}.`);
      add(li(que ? 'on' : 'dim', `${many(que, 'letter')} in the queue`, q ? `room for ${num(q)}` : 'no limit'), que ? `All core threads are busy, so the next ones <mark>wait in the queue</mark>. ${q ? '' : 'It has no limit, so it takes everything, and max-size never matters.'}` : 'Nobody has to wait in the queue.');
      if (q) add(li(extra ? 'on' : 'dim', `${many(extra, 'extra thread')}`, `up to max-size ${num(m)}`), extra ? `Only now, <mark>when the queue is full</mark>, the pool hires more threads, up to ${num(m)}.` : que < q ? 'The queue is not full, so nobody is hired.' : 'The queue is full, and max-size allows no more threads.');
      if (q) add(li(no ? 'bad' : 'ok', `${many(no, 'letter')} refused`, no ? 'TaskRejectedException' : 'nobody was sent away'), no ? 'No thread, no room. The caller gets a <mark>TaskRejectedException</mark> and can tell the guest to come back later.' : 'There was room for all.', undefined, no > 0);
      add(li(rounds * t > 30 ? 'bad' : 'ok', `the last letter is out after ${num(rounds * t)} s`, `${num(n - no)} letters, ${num(W0)} at a time, ${num(rounds)} rounds of ${t} s`), `${num(W0)} write at the same time, so it takes ${many(rounds, 'round')}. ${que > 100 ? 'If the machine is switched off now, everything in the queue is gone.' : 'Until then the letters exist only in memory.'}`, `done after ${num(rounds * t)} s${no ? `, ${num(no)} refused` : ''}`, rounds * t > 30 || no > 0);
      return out;
    } });

  /* ---------- jqwait: how many can wait at the same time ---------- */
  W.jqwait = el => stage(el, {
    title: 'Who waits for the soup', sub: 'All guests come at once, and each soup needs some time on the stove. Choose who serves, then press Play.',
    top: `${row('Guests', inp('n', 1000, 'Guests', 70))} ${row('Seconds of waiting each', inp('t', 1, 'Seconds', 50))} ${row('Served by', sel('k', 'Served by', [['pool', '200 platform threads'], ['virt', 'virtual threads'], ['loop', 'WebFlux on 4 threads, code that never waits'], ['block', 'WebFlux on 4 threads, with Thread.sleep']], 'pool'))}`,
    empty: 'no guest yet', res: 'not measured yet',
    build: b => {
      const n = int(b, 'n', 1, 1e6, 1000), t = int(b, 't', 1, 600, 1), k = val(b, 'k'), w = { pool: 200, virt: Infinity, loop: Infinity, block: 4 }[k], r = w === Infinity ? 1 : Math.ceil(n / w), rows = [], out = [];
      const first = Math.min(n, w), show = Math.min(r, 5);
      out.push({ rows: li('on', `${many(n, 'guest')} at the door`, `each soup needs ${t} s of waiting and almost no work`), m: { pool: 'Each guest needs a thread for the whole time. There are 200.', virt: 'Each guest gets a thread of his own. A virtual thread that waits lies in memory and occupies nobody.', loop: 'Nobody waits at all. Each request leaves a note that says what to do later, and the thread goes on to the next guest.', block: 'The code tells one of the four threads to stand still. The other guests on that thread cannot even be greeted.' }[k] });
      for (let i = 1; i <= show; i++) { const last = i === show && r > show, x = last ? r : i, done = Math.min(n, first * x); rows.push(bar(`after ${num(x * t)} s`, [[done / n * 100, OK]], `${num(done)} of ${num(n)} served`)); out.push({ rows: rows.join(''), m: r === 1 ? `All ${num(n)} waited at the same time, so all are served after <mark>${t} s</mark>.` : `${last ? 'And so on. ' : ''}${num(first)} at a time. ${done < n ? `${num(n - done)} still stand outside.` : 'The last guest has his soup.'}`, res: `${num(done)} served after ${num(x * t)} s`, bad: r > 5 }); }
      out.push({ rows: rows.join(''), m: `The rule: guests / places × seconds, rounded up to whole rounds. ${w === Infinity ? 'Here waiting needs no place. On a real machine some time is added for opening so many connections, and <mark>the partner has to bear the crowd</mark>.' : `${num(n)} / ${w} = ${+(n / w).toFixed(2)}, so ${many(r, 'round')} of ${t} s.`}`, res: `the last guest waits ${num(r * t)} s`, bad: r > 5 });
      return out;
    } });

  /* ---------- jqclock: two jobs on the clock ---------- */
  W.jqclock = el => stage(el, {
    title: 'When does the oven get a look', sub: 'The oven should be looked at every second. A second job needs some seconds. Press Play and follow the clock.',
    top: `${row('The slow job begins at second', inp('a', 2, 'Begin of the slow job', 50))} ${row('and needs seconds', inp('d', 3, 'Length of the slow job', 50))} ${row('Threads for jobs', sel('p', 'Threads', [['1', '1, as Boot has it'], ['2', '2']], '1'))} ${row('The oven', sel('k', 'Kind', [['rate', 'fixedRate = 1000'], ['delay', 'fixedDelay = 1000']], 'rate'))}`,
    empty: 'the clock stands at 0', res: 'nothing missed yet',
    build: b => {
      const a = int(b, 'a', 1, 6, 2), d = int(b, 'd', 1, 8, 3), two = val(b, 'p') === '2', rate = val(b, 'k') === 'rate', end = Math.min(a + d + 2, 14), out = [], rows = []; let late = 0, worst = 0, owed = 0;
      for (let s = 1; s <= end; s++) {
        const busy = !two && s > a && s < a + d, back = !two && s === a + d;
        if (busy) { owed++; worst = Math.max(worst, owed); late++; rows.push(li('bad', `second ${s}`, 'the only thread counts the stock, nobody looks at the oven')); out.push({ rows: rows.join(''), m: `The oven is due, but the one thread is <mark>busy with the stock</mark>. ${rate ? 'The visit is put on the list.' : 'With a fixed delay the next visit simply has to wait.'}`, res: `${many(late, 'visit')} late`, bad: true }); continue; }
        const runs = back && rate ? owed + 1 : 1; const slow = s === a ? ', the stock job begins' : s === a + d ? ', the stock job has ended' : two && s > a && s < a + d ? ', the stock job runs beside it' : '';
        rows.push(li(back && owed ? 'on' : 'ok', `second ${s}`, `${runs === 1 ? 'one look' : runs + ' looks'} at the oven${slow}`));
        out.push({ rows: rows.join(''), m: back && owed ? (rate ? `The thread is free, and the ${many(runs, 'visit')} of the list happen <mark>all at once</mark>. fixedRate makes up for what was missed.` : 'The thread is free. One visit, and from its end the pause of a second begins anew.') : slow && s === a ? (two ? 'The slow job begins on the second thread.' : 'The slow job begins, and it takes the only thread with it.') : 'The oven is looked at on time.', res: late ? `${many(late, 'visit')} late` : 'nothing missed', bad: late > 0 }); if (back) owed = 0;
      }
      out.push({ rows: rows.join(''), m: late ? `From second ${a} to second ${a + d} nobody looked. Give the scheduler <mark>as many threads as jobs that may overlap</mark>.` : 'With a thread for each job nobody has to wait for the other.', res: late ? `${many(late, 'visit')} late` : 'nothing missed', bad: late > 0 });
      return out;
    } });

  /* ---------- jqcommit: a listener and the commit ---------- */
  W.jqcommit = el => stage(el, {
    title: 'The order and the mail', sub: 'Choose when the listener writes the mail and what goes wrong. In the end both should be there, or none.',
    top: `${row('The listener', sel('k', 'The listener', [['at', '@EventListener'], ['after', '@TransactionalEventListener']], 'at'))} ${row('What goes wrong', sel('w', 'What goes wrong', [['ok', 'nothing'], ['mail', 'the mail server says no'], ['card', 'the card is refused at the end'], ['plug', 'the plug is pulled right after the commit']], 'card'))}`,
    empty: 'no order yet', res: 'nothing decided yet',
    build: b => {
      const after = val(b, 'k') === 'after', w = val(b, 'w'), out = []; let o = ['dim', 'nothing'], m = ['dim', 'not written'];
      const push = (now, msg, res, bad) => out.push({ rows: li('on', 'now', now) + li(o[0], 'order in the table', o[1]) + li(m[0], 'mail to the guest', m[1]), m: msg, res, bad });
      const end = () => { const a = o[0] === 'ok', c = m[0] === 'ok', good = a === c; push('the end', good ? (a ? 'Order and mail are both there.' : 'Neither order nor mail. The guest gets an error and can try again.') : a ? '<mark>An order without a mail.</mark> Nobody will send it later, because nobody remembers it.' : '<mark>A mail for an order that does not exist.</mark> It cannot be called back.', good ? 'both or none' : a ? 'order without mail' : 'mail without order', !good); return out; };
      o = ['on', 'written, not yet valid']; push('insert into orders', 'The transaction has begun, and the order is written into it.');
      push('publishEvent(OrderPlaced)', after ? 'The event is announced. Spring notes it and <mark>waits for the commit</mark>.' : 'The event is announced, and the listener runs <mark>at once</mark>, in the middle of the transaction.');
      if (!after) {
        if (w === 'mail') { m = ['bad', 'refused']; o = ['dim', 'taken back']; push('the listener throws', 'The exception flies through publishEvent into the service, and the transaction is rolled back. The mail server decides about the order.'); return end(); }
        m = ['ok', 'out, cannot be called back']; push('the listener writes the mail', 'The mail leaves the house. The order is still not valid.');
      }
      if (w === 'card') { o = ['dim', 'taken back']; push('rollback', `The card is refused, and the order is taken back. ${after ? 'The noted event is thrown away.' : 'The mail is not taken back. No database can do that.'}`); return end(); }
      o = ['ok', 'valid for everybody']; push('commit', 'Now the order is stored for good.');
      if (w === 'plug') { if (after) { push('the plug is pulled', 'The listener would have been next. The note about it was only in memory.'); } else push('the plug is pulled', 'The mail was already out, so nothing is missing.'); return end(); }
      if (after) { m = w === 'mail' ? ['bad', 'refused'] : ['ok', 'out']; push(w === 'mail' ? 'the listener throws' : 'the listener writes the mail', w === 'mail' ? 'The mail server says no. The order stays, because the commit is done. An error stands in the log, and nothing tries again.' : 'Only now the mail leaves the house, for an order that really exists.'); }
      return end();
    } });

  /* ---------- jqtray: the outbox and a crash ---------- */
  W.jqtray = el => stage(el, {
    title: 'How often is the dish cooked', sub: 'The relay takes a letter from the tray to the kitchen. Choose the order of its steps, the moment of the crash, and whether the kitchen keeps a list of numbers.',
    top: `${row('The relay', sel('o', 'Order of the steps', [['dt', 'delivers, then ticks off'], ['td', 'ticks off, then delivers']], 'dt'))} ${row('The plug is pulled', sel('c', 'Moment of the crash', [['no', 'never'], ['before', 'before both steps'], ['mid', 'between the two steps'], ['after', 'after both steps']], 'mid'))} ${row('The kitchen', chips('k', [['seen', 'keeps a list of numbers', 0]]))}`,
    empty: 'the tray is empty', res: 'not cooked yet',
    build: b => {
      const dt = val(b, 'o') === 'dt', c = val(b, 'c'), seen = isOn(b, 'k', 'seen'), out = []; let tick = false, pot = 0, got = 0, list = false;
      const push = (msg, res, bad) => out.push({ rows: li(tick ? 'ok' : 'on', 'tray', `letter 1: cook for Asha, ${tick ? 'ticked off' : 'open'}`) + li(pot > 1 ? 'bad' : pot ? 'ok' : 'dim', 'kitchen', `${many(got, 'letter')} arrived, ${many(pot, 'dish', 'dishes')} cooked`) + (seen ? li(list ? 'ok' : 'dim', 'list of the kitchen', list ? 'number 1' : 'empty') : ''), m: msg, res, bad });
      const deliver = () => { got++; if (seen && list) return push('The letter arrives. Number 1 is on the list already, so the kitchen <mark>throws it away</mark>.'); pot++; list = seen; push(`The letter arrives, and the kitchen cooks. ${seen ? 'In the same transaction it writes number 1 on its list.' : got > 1 ? '<mark>It does not know that it has cooked this before.</mark>' : ''}`); };
      const ticking = () => { tick = true; push('The relay ticks the letter off. From now on nobody will pick it up.'); };
      const round = crash => { if (crash === 'before') return push('The plug is pulled before anything has happened.'); (dt ? deliver : ticking)(); if (crash === 'mid') return push('<mark>The plug is pulled between the two steps.</mark> Table and kitchen know different things now.'); (dt ? ticking : deliver)(); if (crash === 'after') push('The plug is pulled after both steps.'); };
      push('Order and letter were stored in one transaction. The letter lies in the tray and survives every crash.');
      round(c);
      if (c !== 'no') { push(`The program starts again and looks into the tray. The letter is ${tick ? 'ticked off, so there is nothing to do.' : 'still open.'}`); if (!tick) round('no'); }
      push(pot === 1 ? 'One order, one dish.' : pot ? 'Asha gets two dishes and pays for one. This happens with <mark>every system that delivers at least once</mark>. Let the kitchen keep a list.' : 'The letter was ticked off and never delivered. <mark>Asha waits for ever.</mark> This is why one delivers first and ticks off afterwards.', `cooked ${pot === 1 ? 'once' : pot ? pot + ' times' : 'never'}`, pot !== 1);
      return out;
    } });

  /* ---------- jqskip: workers at one table of jobs ---------- */
  W.jqskip = el => stage(el, {
    title: 'Four washers and one pile', sub: 'Every washer takes the oldest plate that is not done. Choose the lock, then press Play.',
    top: `${row('Plates', inp('n', 8, 'Plates', 50))} ${row('Washers', inp('w', 4, 'Washers', 50))} ${row('A plate takes, ms', inp('t', 100, 'Milliseconds', 60))} ${row('Lock', sel('l', 'Lock', [['no', 'no lock at all'], ['up', 'for update'], ['skip', 'for update skip locked']], 'up'))}`,
    empty: 'nobody washes', res: 'nothing washed yet', speed: 1300,
    build: b => {
      const n = int(b, 'n', 1, 40, 8), w = int(b, 'w', 1, 10, 4), t = int(b, 't', 1, 60000, 100), l = val(b, 'l'), out = []; let done = 0, time = 0, wash = 0;
      const who = k => Array.from({ length: w }, (_, i) => 'washer ' + (i + 1)).slice(0, k), max = 6;
      const view = busy => { const rows = []; for (let i = 0; i < Math.min(n, 12); i++) rows.push(li(i < done ? 'ok' : busy[i] ? (busy[i].length > 1 ? 'bad' : 'on') : '', `plate ${i + 1}`, i < done ? 'clean' : busy[i] ? busy[i].join(', ') : 'waits')); if (n > 12) rows.push(li('dim', `and ${n - 12} more`, '')); return rows.join(''); };
      let r = 0;
      while (done < n) {
        const busy = {}, left = n - done, k = l === 'skip' ? Math.min(w, left) : 1; r++;
        if (l === 'skip') who(k).forEach((x, i) => { busy[done + i] = [x]; }); else busy[done] = l === 'no' ? who(w) : [who(1)[0]];
        time += t; wash += l === 'no' ? w : k;
        if (r <= max || left <= k) out.push({ rows: view(busy), m: l === 'skip' ? `Each washer skips the plates that somebody holds. ${many(k, 'plate')} at the same time.` : l === 'up' ? (w > 1 ? `Washer 1 holds plate ${done + 1}. The other ${w - 1} want the same one and <mark>stand in line behind it</mark>.` : 'One washer, one plate.') : (w > 1 ? `Nobody holds anything, so all ${w} take plate ${done + 1}. <mark>It is washed ${w} times.</mark>` : 'With one washer no lock is needed.'), res: `${secs(time)}, ${num(wash)} times washed`, bad: l === 'no' && w > 1 });
        done += k;
      }
      done = n;
      out.push({ rows: view({}), m: l === 'skip' ? `${num(n)} plates, ${num(w)} at a time: <mark>${secs(time)}</mark>. One washer alone would need ${secs(n * t)}.` : l === 'up' ? `${num(n)} plates one after the other: ${secs(time)}. ${w > 1 ? `The other ${w - 1} washers have not helped at all.` : ''}` : `${num(wash)} times washed for ${num(n)} plates. With invoices instead of plates each guest would pay ${many(w, 'time')}.`, res: `${secs(time)}, ${num(wash)} times washed`, bad: l !== 'skip' && w > 1 });
      return out;
    } });

  /* ---------- jqpart: keys and partitions, with the hash of Kafka ---------- */
  const murmur2 = s => { const d = new TextEncoder().encode(s), M = 0x5bd1e995; let h = 0x9747b28c ^ d.length, i = 0; for (; d.length - i >= 4; i += 4) { let k = d[i] | d[i + 1] << 8 | d[i + 2] << 16 | d[i + 3] << 24; k = Math.imul(k, M); k ^= k >>> 24; k = Math.imul(k, M); h = Math.imul(h, M) ^ k; } const r = d.length - i; if (r >= 3) h ^= d[i + 2] << 16; if (r >= 2) h ^= d[i + 1] << 8; if (r >= 1) { h ^= d[i]; h = Math.imul(h, M); } h ^= h >>> 13; h = Math.imul(h, M); h ^= h >>> 15; return h & 0x7fffffff; };
  W.jqpart = el => stage(el, {
    title: 'Which list does the message go to', sub: 'Write the keys in the order in which the messages come, with commas. The same key always goes to the same partition.',
    top: `${row('Keys', inp('k', '7, 4, 7, 9, 4', 'Keys', 180))} ${row('Partitions', inp('p', 3, 'Partitions', 50))} ${row('Readers in the group', inp('r', 3, 'Readers', 50))}`,
    empty: 'the topic is empty', res: 'nothing written yet',
    build: b => {
      const keys = val(b, 'k').split(',').map(x => x.trim()).filter(Boolean).slice(0, 12), p = int(b, 'p', 1, 8, 3), r = int(b, 'r', 1, 12, 3), log = Array.from({ length: p }, () => []), out = [], list = keys.length ? keys : ['7'];
      const per = Math.floor(p / r), more = p % r, own = []; let at = 0; for (let i = 0; i < r; i++) { const c = per + (i < more ? 1 : 0); for (let j = 0; j < c; j++) own[at++] = i + 1; }
      const view = (hot, read) => log.map((x, i) => li(i === hot ? 'on' : x.length ? 'ok' : 'dim', `partition ${i}${read ? `, reader ${own[i]}` : ''}`, x.length ? x.map((k, o) => `${o}: ${esc(k)}`).join(' &nbsp; ') : 'empty')).join('');
      list.forEach(k => { const i = murmur2(k) % p; log[i].push(k); out.push({ rows: view(i), m: `The key is ${esc(k)}. Its hash, divided by ${p}, leaves <mark>${i}</mark>. The message goes to the end of partition ${i} and gets the offset ${log[i].length - 1}.`, res: `partition ${i}, offset ${log[i].length - 1}` }); });
      const idle = Math.max(0, r - p), used = log.filter(x => x.length).length;
      out.push({ rows: view(-1, true) + (idle ? li('bad', `${many(idle, 'reader')} without work`, 'more readers than partitions') : ''), m: `${r === 1 ? 'The one reader reads all partitions.' : `The partitions are shared among the ${r} readers, and each partition has exactly one.`} ${idle ? `<mark>${many(idle, 'reader')} stand${idle === 1 ? 's' : ''} idle.</mark>` : ''} Within a partition the order is kept, between two partitions it is not. ${used < p ? 'Some partitions got nothing, because these keys do not lead there.' : ''}`, res: `${many(list.length, 'message')} in ${many(used, 'partition')}`, bad: idle > 0 });
      return out;
    } });
  /* ---------- jzfar: calls inside a program and over the network ---------- */
  W.jzfar = el => stage(el, {
    title: 'What does a wall of network cost', sub: 'One request needs several other parts, one after the other. Choose how they are reached, then press Play.',
    top: `${row('Parts that are asked', inp('n', 5, 'Parts', 50))} ${row('One call over the network, ms', inp('t', 2, 'Milliseconds', 50))} ${row('Each part is up, percent', inp('p', 99.9, 'Percent', 60))} ${row('The parts are', sel('k', 'Where', [['one', 'modules of one program'], ['net', 'services of their own']], 'net'))}`,
    empty: 'nobody has been asked', res: 'nothing asked yet', speed: 1200,
    build: b => {
      const n = int(b, 'n', 1, 12, 5), t = Math.max(0, Math.min(1000, +val(b, 't') || 0)), p = Math.max(50, Math.min(100, +val(b, 'p') || 99.9)), net = val(b, 'k') === 'net', rows = [], out = [], f = x => +x.toFixed(2);
      for (let i = 1; i <= n; i++) { rows.push(li(net ? 'on' : 'ok', `part ${i}`, net ? `${f(i * t)} ms on the way so far, all up with ${f(Math.pow(p / 100, i) * 100)} percent` : 'a call of a method, less than a thousandth of a ms')); out.push({ rows: rows.join(''), m: net ? `Another call through the network. It adds ${t} ms, and it <mark>can fail</mark>.` : 'A call of a method. It cannot get lost on the way.', res: net ? `${f(i * t)} ms only for the way` : 'no way at all' }); }
      const all = net ? Math.pow(p / 100, n) * 100 : p, min = (100 - all) / 100 * 30 * 24 * 60;
      out.push({ rows: rows.join('') + li(net ? 'bad' : 'ok', 'a month of 30 days', `${num(Math.round(min))} minutes in which such a request fails`), m: net ? `All ${n} must be up at the same time: ${p} percent to the power of ${n} is <mark>${f(all)} percent</mark>. ${n > 1 ? `One part alone would be away for ${num(Math.round((100 - p) / 100 * 43200))} minutes a month.` : ''}` : `There is one program, and it is up or not. ${f(all)} percent stay ${f(all)} percent, however many modules it has.`, res: net ? `${f(n * t)} ms, ${f(all)} percent` : `0 ms, ${f(all)} percent`, bad: net && n > 1 });
      return out;
    } });

  /* ---------- jzwall: the rules of verify() ---------- */
  W.jzwall = el => stage(el, {
    title: 'May the till use this', sub: 'The module till wants to use something of the kitchen. Choose what it is and what the till has written down as allowed. Then press Play.',
    top: `${row('The till uses', sel('u', 'What is used', [['api', 'kitchen.Kitchen'], ['int', 'kitchen.internal.Stove'], ['ev', 'kitchen.events.DishReady'], ['sql', '"select ... from dish"']], 'int'))} ${row('The package kitchen.events is', sel('n', 'Named interface', [['no', 'not marked'], ['yes', '@NamedInterface("events")']], 'yes'))} ${row('allowedDependencies of the till', sel('a', 'Allowed', [['none', 'not set'], ['kit', '"kitchen"'], ['ev', '"kitchen :: events"'], ['empty', '{ }, nothing']], 'none'))}`,
    empty: 'the wall is closed', res: 'not checked yet',
    build: b => {
      const u = val(b, 'u'), n = val(b, 'n') === 'yes', a = val(b, 'a'), rows = [], out = [], name = { api: 'kitchen.Kitchen', int: 'kitchen.internal.Stove', ev: 'kitchen.events.DishReady', sql: 'the table dish' }[u];
      const push = (l, m, res, bad) => { rows.push(l); out.push({ rows: rows.join(''), m, res, bad }); };
      push(li('ok', 'the compiler', u === 'sql' ? 'sees a text' : `${name} is public`), u === 'sql' ? 'For the compiler this is a string like any other.' : 'The class is public, so Java allows it from everywhere.');
      if (u === 'sql') { push(li('ok', 'verify()', 'sees no class of the kitchen'), 'verify() looks at classes that use other classes. <mark>A table is no class</mark>, so it finds nothing.', 'passes, and the wall has a hole', true); return out; }
      const exposed = u === 'api' || (u === 'ev' && n);
      push(li(exposed ? 'ok' : 'bad', 'first rule: is it exposed', u === 'api' ? 'it lies in the package of the module itself' : exposed ? 'its package is a named interface' : 'it lies in a package below the module'), exposed ? 'What lies directly in the package of the module, or in a package with @NamedInterface, is a door.' : `Everything in packages below the module is <mark>internal</mark>, whatever its name is${u === 'ev' ? ', until you mark the package' : ''}.`, exposed ? undefined : 'violation: non-exposed type', !exposed);
      if (!exposed) return out;
      const ok = a === 'none' || (a === 'kit' && u === 'api') || (a === 'ev' && u === 'ev');
      push(li(ok ? 'ok' : 'bad', 'second rule: is it on the list', { none: 'there is no list, so every door may be used', kit: 'only the main door of the kitchen', ev: 'only the door with the name events', empty: 'the list is empty' }[a]), ok ? (a === 'none' ? 'The till has no list, so it may use every door of every module.' : 'This door is on the list.') : 'The door exists, but the till has written down <mark>something else</mark>. This keeps new dependencies from slipping in.', ok ? 'allowed' : 'violation: not on the list', !ok);
      if (ok) push(li('ok', 'third rule: no circle', 'the kitchen does not use the till'), 'Nothing leads back from the kitchen to the till, so there is no circle.', 'allowed');
      return out;
    } });

  /* ---------- jzcycle: arrows between modules ---------- */
  const ARR = [['ok', 'orders', 'kitchen'], ['kt', 'kitchen', 'till'], ['to', 'till', 'orders'], ['ot', 'orders', 'till'], ['ko', 'kitchen', 'orders'], ['kg', 'kitchen', 'guests'], ['og', 'orders', 'guests']];
  W.jzcycle = el => stage(el, {
    title: 'Is there a circle', sub: 'Switch arrows on and off. An arrow means that the first module uses the second. Then press Play.',
    top: row('Arrows', chips('a', ARR.map(([k, x, y]) => [k, `${x} → ${y}`, k === 'ok' || k === 'kt' || k === 'to' || k === 'og' ? 1 : 0]))),
    empty: 'no module checked', res: 'not checked yet',
    build: b => {
      const E = ARR.filter(x => isOn(b, 'a', x[0])), all = ['orders', 'kitchen', 'till', 'guests'], left = new Set(all), order = [], out = [];
      const view = hot => all.map(x => { const to = E.filter(e => e[1] === x).map(e => e[2]); return li(hot === x ? 'on' : order.includes(x) ? 'ok' : 'dim', x, `${to.length ? 'uses ' + to.join(' and ') : 'uses nobody'}${order.includes(x) ? `, place ${order.indexOf(x) + 1}` : ''}`); }).join('');
      out.push({ rows: view(), m: `${many(E.length, 'arrow')}. We try to put the modules into a row, so that each one uses only those that stand before it.` });
      for (;;) {
        const x = [...left].find(m => E.filter(e => e[1] === m).every(e => !left.has(e[2]))); if (!x) break;
        left.delete(x); order.push(x); out.push({ rows: view(x), m: `<mark>${x}</mark> uses ${E.some(e => e[1] === x) ? 'only modules that already have a place' : 'nobody'}. It gets place ${order.length}.`, res: `row: ${order.join(', ')}` });
      }
      if (!left.size) { out.push({ rows: view(), m: `All have a place, so there is <mark>no circle</mark>. In this order you can understand, test and pull out the modules one by one, the first ones without knowing the others.`, res: `row: ${order.join(', ')}` }); return out; }
      let at = [...left][0]; const path = []; while (!path.includes(at)) { path.push(at); at = E.find(e => e[1] === at && left.has(e[2]))[2]; } const ring = [...path.slice(path.indexOf(at)), at];
      out.push({ rows: all.map(x => li(ring.includes(x) ? 'bad' : order.includes(x) ? 'ok' : 'dim', x, ring.includes(x) ? 'in the circle' : order.includes(x) ? `place ${order.indexOf(x) + 1}` : 'waits for the circle')).join(''), m: `Nobody is left who could come next. <mark>${ring.join(' → ')}</mark> is a circle. Each of them needs the others, so in truth they are one module. Turn one arrow round with an event.`, res: `circle: ${ring.join(' → ')}`, bad: true });
      return out;
    } });

  /* ---------- jzreg: the registry of events ---------- */
  W.jzreg = el => stage(el, {
    title: 'The life of an event', sub: 'Choose what happens to the listener, and what you do about it later. Then press Play and watch the row in event_publication.',
    top: `${row('The listener', sel('l', 'The listener', [['ok', 'does its work'], ['fail', 'throws an exception'], ['plug', 'is hit by a power cut']], 'fail'))} ${row('Afterwards', sel('a', 'Afterwards', [['no', 'only a restart'], ['re', 'failed.resubmit(...)'], ['on', 'restart with republish-outstanding-events-on-restart'], ['st', 'staleness.processing=5m, then resubmit']], 're'))}`,
    empty: 'no event yet', res: 'no row yet',
    build: b => {
      const l = val(b, 'l'), a = val(b, 'a'), out = []; let st = 'none', n = 0, dish = 0;
      const push = (now, m, res, bad) => out.push({ rows: li('on', 'now', now) + li({ COMPLETED: 'ok', FAILED: 'bad', none: 'dim' }[st] || 'on', 'row in event_publication', st === 'none' ? 'none' : `status ${st}, attempts ${n}`) + li(dish ? 'ok' : 'dim', 'kitchen', dish ? 'the dish is cooked' : 'nothing cooked'), m, res, bad });
      st = 'PUBLISHED'; push('commit of the order', 'Order and row were written in the same transaction. <mark>From here on the event cannot be forgotten.</mark>');
      st = 'PROCESSING'; n = 1; push('the listener begins', 'Another thread begins. The row says that somebody is at work.');
      if (l === 'ok') { st = 'COMPLETED'; dish = 1; push('the listener is done', 'The work is done, and the row gets a date. It stays in the table until somebody tidies up.', 'cooked'); return out; }
      if (l === 'fail') { st = 'FAILED'; push('the listener throws', 'The exception is written into the log, and the row says <mark>FAILED</mark>. Nothing tries again by itself.'); }
      else push('the power is gone', 'Nobody was there to write anything. The row still says <mark>PROCESSING</mark>, although nobody works.');
      const again = why => { st = 'RESUBMITTED'; push('trying again', why); st = 'PROCESSING'; n = 2; push('the listener begins again', 'This time the cause is gone.'); st = 'COMPLETED'; dish = 1; push('the listener is done', 'The dish is cooked at the second attempt.', 'cooked, late'); };
      if (a === 'no') { push('restart', 'After a normal restart nothing happens. The row lies there and waits for you.', 'not cooked', true); return out; }
      if (a === 'on') { again('At the start all rows without a date are sent out again, the failed ones and the ones in work. With several copies this is dangerous, because another copy may really be working on one of them.'); return out; }
      if (a === 'st') { if (l === 'plug') { st = 'FAILED'; push('five minutes later', 'The monitor finds a row that has been in work for more than five minutes, and calls it FAILED.'); } again('Failed rows are sent out again.'); return out; }
      if (l === 'plug') { push('failed.resubmit(...)', 'This looks only for FAILED, and the row says PROCESSING. <mark>It is not found.</mark> Set a time after which work counts as stuck.', 'not cooked', true); return out; }
      again('Your code asks for all failed events and sends them out again.');
      return out;
    } });

  /* ---------- jhlayer: what travels at a release (sizes of the shop in the chapter, the base image is an example) ---------- */
  W.jhlayer = el => stage(el, {
    title: 'What has to travel', sub: 'Choose what has changed since the last release and how the shop is packed. Then press Play and see which boxes are sent.',
    top: `${row('Changed', sel('c', 'Changed', [['app', 'one line of our code'], ['lib', 'the version of one library'], ['base', 'the image with Java'], ['none', 'nothing']], 'app'))} ${row('Packed as', sel('p', 'Packed as', [['jar', 'one big jar'], ['lay', 'layers'], ['aot', 'layers with an AOT cache']], 'lay'))} ${row('Servers', inp('n', 30, 'Servers', 60))} ${row('Mbit a second for each', inp('m', 100, 'Mbit a second', 70))}`,
    empty: 'the lorry is empty', res: 'nothing sent yet',
    build: b => {
      const c = val(b, 'c'), p = val(b, 'p'), n = int(b, 'n', 1, 10000, 30), m = int(b, 'm', 1, 100000, 100), L = { base: ['image with Java', 90000, 'an example value of 90 MB'], lib: ['dependencies', 52700, '75 libraries'], app: ['application', 12, 'our classes and settings'], aot: ['shop.aot', 93300, 'made for exactly these jars'], jar: ['the big jar', 52712, 'our code and 75 libraries in one file'] };
      const order = { jar: ['base', 'jar'], lay: ['base', 'lib', 'app'], aot: ['base', 'lib', 'app', 'aot'] }[p], out = [], rows = []; let sum = 0;
      order.forEach(k => {
        const own = k === c || (k === 'jar' && (c === 'app' || c === 'lib')) || (k === 'aot' && c !== 'none'); if (own) sum += L[k][1];
        rows.push(li(own ? 'bad' : 'ok', `${L[k][0]}, ${L[k][1] < 1000 ? L[k][1] + ' KB' : +(L[k][1] / 1000).toFixed(1) + ' MB'}`, own ? 'new content, is sent' : `already there, ${L[k][2]}`));
        out.push({ rows: rows.join(''), m: own ? (k === 'aot' ? 'The cache fits only the jars and the JVM it was made with. <mark>Any change makes a new one necessary.</mark> This is what the quick start costs at a release.' : `This box has a new content. <mark>It must be sent.</mark> ${k === 'jar' ? 'One changed line is enough, because the jar is one single file.' : ''}`) : 'The fingerprint is the same as last time. Each server has this box already and keeps it.', res: `${num(sum)} KB for each server`, bad: sum > 10000 });
      });
      const s = sum * 8 / 1000 / m, all = sum * n < 1000 ? num(sum * n) + ' KB' : num(Math.round(sum * n / 1000)) + ' MB';
      out.push({ rows: rows.join(''), m: sum ? `${num(sum)} KB × ${num(n)} servers = <mark>${all}</mark>. One server waits ${s < 0.1 ? 'less than a tenth of a second' : +s.toFixed(1) + ' seconds'} for it.` : 'Nothing has changed, so nothing travels.', res: `${all} in total`, bad: sum > 10000 });
      return out;
    } });

  /* ---------- jhcache: does the cache fit (tried against the JVM of the chapter) ---------- */
  W.jhcache = el => stage(el, {
    title: 'Does the memory fit the place', sub: 'The cache was made in the folder app, from shop-1.0.0.jar. Choose how the shop is started today, then press Play.',
    top: `${row('Start', sel('f', 'Folder', [['in', 'cd app, java -jar shop-1.0.0.jar'], ['out', 'java -jar app/shop-1.0.0.jar']], 'in'))} ${row('Jar', sel('j', 'Jar', [['same', 'the same as in training'], ['new', 'built again since then']], 'same'))} ${row('Options', sel('o', 'Options', [['same', 'as in training'], ['compact', 'with -XX:+UseCompactObjectHeaders']], 'same'))} ${row('AOTMode', sel('m', 'AOTMode', [['auto', 'auto, the default'], ['on', 'on']], 'auto'))}`,
    empty: 'the JVM has not started', res: 'not started yet',
    build: b => {
      const out = [], rows = []; let bad = false; const strict = val(b, 'm') === 'on';
      const ask = (head, ok, yes, no) => { if (bad) return; rows.push(li(ok ? 'ok' : 'bad', head, ok ? yes[0] : no[0])); bad = !ok; out.push({ rows: rows.join(''), m: ok ? yes[1] : no[1], res: ok ? 'fits so far' : 'does not fit', bad: !ok }); };
      ask('options of the JVM', val(b, 'o') === 'same', ['equal', 'The options that change how objects lie in memory are the same as in training.'], ['UseCompactObjectHeaders differs', 'With this option each object has a shorter head. The stored objects have the long one, so <mark>they cannot be used</mark>.']);
      ask('path of the jar', val(b, 'f') === 'in', ['shop-1.0.0.jar, as in training', 'The path is compared as it was typed. It is the same.'], ['app/shop-1.0.0.jar is not shop-1.0.0.jar', 'It is the same file, but the cache looks for <mark>the name that was used in training</mark>, seen from the folder of today. There is nothing.']);
      ask('content of the jar', val(b, 'j') === 'same', ['unchanged', 'Size and date of the jar are the same as in training.'], ['another size or date', 'The classes may have changed, so <mark>the stored ones cannot be trusted</mark>.']);
      if (!bad) { rows.push(bar('start', [[1319 / 3026 * 100, OK]], '1,319 ms until the first answer')); out.push({ rows: rows.join(''), m: 'The classes come ready from the cache. In our measurement the first guest was served <mark>after 1.3 seconds</mark>.', res: 'cache used, 1.3 s' }); }
      else if (strict) { rows.push(li('bad', 'the JVM ends', 'exit code 1')); out.push({ rows: rows.join(''), m: 'With <b>on</b> the JVM does not start without its cache. That is <mark>right for a test in the build</mark>, and dangerous in production.', res: 'does not start', bad: true }); }
      else { rows.push(bar('start', [[100, HOT]], '3,026 ms until the first answer')); out.push({ rows: rows.join(''), m: 'With <b>auto</b> the JVM goes on without the cache. Everything works, only as slowly as before. <mark>Nobody notices, unless somebody measures.</mark>', res: 'cache ignored, 3.0 s', bad: true }); }
      return out;
    } });

  /* ---------- jhstop: the last seconds of a copy ---------- */
  W.jhstop = el => stage(el, {
    title: 'The last seconds of a copy', sub: 'A guest has just begun to pay, and the copy is to be replaced. Set the times in seconds, then press Play.',
    top: `${row('The guest needs', inp('g', 8, 'The guest needs', 55))} ${row('The door reads the new list after', inp('d', 3, 'The door reads the new list after', 55))} ${row('preStop wait', inp('w', 0, 'preStop wait', 55))} ${row('timeout-per-shutdown-phase', inp('t', 30, 'timeout-per-shutdown-phase', 55))} ${row('terminationGracePeriodSeconds', inp('k', 30, 'terminationGracePeriodSeconds', 55))}`,
    empty: 'the copy works as always', res: 'nothing lost yet',
    build: b => {
      const g = int(b, 'g', 0, 600, 8), d = int(b, 'd', 0, 60, 3), w = int(b, 'w', 0, 600, 0), t = int(b, 't', 1, 600, 30), k = int(b, 'k', 1, 3600, 30), out = [], rows = []; let lost = 0; const add = (cls, h, s, m, bad) => { if (bad) lost++; rows.push(li(cls, h, s)); out.push({ rows: rows.join(''), m, res: lost ? `${many(lost, 'kind')} of guests lost`.replace('kinds of', 'kinds of') : 'nobody lost', bad: lost > 0 }); };
      add('on', 'second 0', 'the copy is taken off the list, and its clock begins', 'Two things begin at the same moment: the news that this copy must get no more guests, and the stop itself.');
      const sig = Math.min(w, k);
      if (w) add('on', w >= k ? `second ${k}` : `seconds 0 to ${w}`, 'the copy waits and works on', w >= k ? 'The wait is longer than the whole grace period. The copy never gets the polite signal in time.' : `During the wait the copy <mark>serves everybody who still comes</mark>.`);
      add('on', `second ${sig}`, 'SIGTERM', 'Tomcat closes its door. Guests inside may finish, and nobody new is let in.');
      if (d > sig) add('bad', `seconds ${sig} to ${d}`, 'guests in front of a closed door', `The door still has the old list for ${many(d - sig, 'second')}. <mark>These guests get a 502.</mark> Wait before the signal.`, true);
      else add('ok', `second ${d}`, 'the door has the new list', 'The door reads the new list while the copy still works. No guest is sent to a closed door.');
      const soft = sig + t, end = Math.min(soft, k);
      if (g <= end) add('ok', `second ${Math.max(g, sig)}`, 'the paying guest is done', g <= sig ? 'He was finished before the signal came.' : 'The shutdown waited for him.');
      else if (k <= soft) add('bad', `second ${k}`, 'SIGKILL', `The grace period is over, and the process is <mark>killed in the middle of the payment</mark>. It must be longer than wait and timeout together, so more than ${w + Math.min(t, g)} here.`, true);
      else add('bad', `second ${soft}`, 'Boot gives up waiting', `The timeout of ${t} s is over, and the connection of the guest is <mark>cut</mark>.`, true);
      out.push({ rows: rows.join(''), m: lost ? 'Change one of the numbers and play again.' : `Nobody noticed anything. The copy is gone after ${num(Math.max(sig, g))} seconds.`, res: lost ? `${lost === 1 ? 'one kind' : 'two kinds'} of guests lost` : 'nobody lost', bad: lost > 0 });
      return out;
    } });

  /* ---------- jhpool: throughput of a pool, and the connections of all copies ---------- */
  W.jhpool = el => stage(el, {
    title: 'How many connections are enough', sub: 'A query calculates for some time and waits for some time. Set the numbers, then press Play. The model leaves out all other costs.',
    top: `${row('Pool of a copy', inp('p', 10, 'Pool', 55))} ${row('Copies', inp('c', 4, 'Copies', 55))} ${row('ms that a query calculates', inp('q', 5, 'ms calculating', 55))} ${row('ms that it waits', inp('w', 5, 'ms waiting', 55))} ${row('Cores of the database', inp('k', 8, 'Cores', 55))} ${row('max_connections', inp('m', 100, 'max_connections', 65))}`,
    empty: 'no query yet', res: 'not calculated yet',
    build: b => {
      const p = int(b, 'p', 1, 1000, 10), c = int(b, 'c', 1, 500, 4), q = int(b, 'q', 0, 10000, 5), w = int(b, 'w', 0, 10000, 5), k = int(b, 'k', 1, 256, 8), m = int(b, 'm', 5, 100000, 100), all = p * c, one = Math.max(1, q + w), byPool = all * 1000 / one, byCpu = q ? k * 1000 / q : Infinity, best = Math.min(byPool, byCpu), need = q ? Math.ceil(k * one / q) : all, free = m - 3, out = [], rows = [];
      const add = (cls, h, s, msg, res, bad) => { rows.push(li(cls, h, s)); out.push({ rows: rows.join(''), m: msg, res, bad }); };
      add('on', `${num(all)} connections together`, `${num(c)} copies × ${num(p)}`, 'First count all connections. The database does not see copies, it sees connections.', `${num(all)} connections`);
      add('on', `the pools allow ${num(Math.round(byPool))} a second`, `${num(all)} × 1,000 ms / ${one} ms`, `Each query holds its connection for ${one} ms, so one connection manages ${num(Math.round(1000 / one))} a second.`, `at most ${num(Math.round(byPool))} a second`);
      add('on', q ? `the cores allow ${num(Math.round(byCpu))} a second` : 'the cores have nothing to do', q ? `${k} × 1,000 ms / ${q} ms` : 'the query only waits', q ? `A core that calculates ${q} ms for each query manages ${num(Math.round(1000 / q))} a second. There are ${k}.` : 'Without calculating the cores set no limit.', `at most ${num(Math.round(best))} a second`);
      add(byPool > byCpu * 1.5 ? 'bad' : 'ok', byPool <= byCpu ? 'the pool is the narrow place' : 'the cores are the narrow place', q ? `about ${num(need)} connections keep the cores busy` : 'more connections, more answers', byPool <= byCpu ? `More connections would still help${q ? `, up to about ${num(need)} for all copies together` : ''}.` : `More connections bring <mark>not one answer more</mark>. ${byPool > byCpu * 1.5 ? 'They only stand in line inside the database instead of in front of it.' : 'The size fits well.'}`, `${num(Math.round(best))} a second`, byPool > byCpu * 1.5);
      const roll = (c + 1) * p, over = roll > free;
      add(over ? 'bad' : 'ok', `${num(roll)} during a release`, `one copy more for a moment, ${num(free)} places in the database`, over ? `At a release a new copy starts before an old one goes. Then ${num(roll)} are wanted and there are only ${num(free)}. <mark>The new copy does not start</mark>, on a day when nothing else is wrong.` : `At a release there is one copy more for a moment. That fits too, because three of the ${num(m)} places are kept for the administrator.`, over ? 'the next release fails' : `${num(Math.round(best))} a second`, over);
      return out;
    } });

  /* ---------- jhmem: heap and the rest in a box ---------- */
  W.jhmem = el => stage(el, {
    title: 'What fits into the box', sub: 'Set the limit of the container and the share of the heap. Then fill the cellar and press Play. The part beside the heap is the one we measured, about 150 MB.',
    top: `${row('Limit of the container, MB', inp('l', 512, 'Limit', 65))} ${row('MaxRAMPercentage', inp('p', 90, 'MaxRAMPercentage', 55))} ${row('Beside the heap, MB', inp('o', 150, 'Beside the heap', 60))} ${row('Things to keep, MB', inp('n', 400, 'Things to keep', 60))}`,
    empty: 'an empty box', res: 'not started yet',
    build: b => {
      const l = int(b, 'l', 128, 1e6, 512), p = int(b, 'p', 5, 100, 25), o = int(b, 'o', 50, 10000, 150), n = int(b, 'n', 0, 1e6, 200), heap = Math.floor(l * p / 100), base = 50, out = [], w = x => x / Math.max(l, heap + o) * 100, live = base + n, rows = [];
      const add = (r, m, res, bad) => { rows.push(r); out.push({ rows: rows.join(''), m, res, bad }); };
      add(bar(`limit ${num(l)} MB`, [[w(l), HOT]], 'the walls of the box'), 'The system counts everything that the process uses. If it is more than this, <mark>the process is killed</mark>.');
      add(bar(`beside the heap ${num(o)} MB`, [[w(o), NO]], 'classes, compiled code, stacks, buffers'), 'This part has no single switch. It grows with libraries, threads and network buffers.');
      add(bar(`heap at most ${num(heap)} MB`, [[w(o), GAP], [w(heap), OK]], `${p} percent of ${num(l)}`), `${p} percent of ${num(l)} MB are ${num(heap)} MB. ${heap + o > l ? `Together with the rest this would be ${num(heap + o)} MB. <mark>More is promised than there is.</mark>` : `Together with the rest ${num(heap + o)} MB, so it fits. ${num(l - heap - o)} MB stay free.`}`, heap + o > l ? 'promised too much' : 'fits', heap + o > l);
      const oome = live > heap, dead = !oome && live + o > l;
      add(bar(`in use ${num(Math.min(live, heap) + o)} MB`, [[w(o), NO], [w(Math.min(live, heap)), oome || dead ? HOT : OK]], `${num(n)} MB of things and about ${base} MB of the shop itself`), oome ? `${num(live)} MB do not fit into a heap of ${num(heap)} MB. Java throws an <mark>OutOfMemoryError</mark>, you get a line in the log, and the box is not even full.` : dead ? `The heap has room, but the box is full: ${num(live)} + ${num(o)} = ${num(live + o)} MB. The system sends <mark>SIGKILL</mark>. There is no exception, no log and no farewell, only exit code 137.` : 'Heap and box both have room.', oome ? 'OutOfMemoryError' : dead ? 'killed, exit code 137' : 'works', oome || dead);
      return out;
    } });
})();
