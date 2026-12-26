/* ===== Production web backends, animations of the chapters 2.1 to 3.2 (streaming, observing, shipping, Django in
   production). Loaded after assets/pyprodviz.js, which holds the painters PPV.cards and PPV.lanes and the frame format.
   Words around each animation: assets/why/python.js. ===== */

/* =====================================================================================================
   Production 2.1  one answer: collected, streamed, or streamed and then held back by a proxy
   ===================================================================================================== */
PPV.lanes('pystreamtime', {
  title: 'When does the reader see the first word?',
  sub: 'The model makes one word per beat. Choose how many words it makes, how long a word takes, what the server does with them, and when the reader loses patience.',
  params: [
    { k: 'n', label: 'Words in the answer', min: 3, max: 10, v: 6 },
    { k: 'per', label: 'Seconds per word', min: 1, max: 3, v: 1 },
    { k: 'way', label: 'The server', type: 'select', v: 'stream', opts: [['full', 'collects, then answers'], ['stream', 'sends each word at once'], ['proxy', 'sends each word, a proxy collects 4']] },
    { k: 'pat', label: 'Leaves after so many seconds with an empty screen', min: 2, max: 30, v: 30 }
  ],
  tips: [
    { t: 'Collected: the screen is empty until the end.', set: { way: 'full', n: 8, per: 2, pat: 30 }, play: true },
    { t: 'The same answer, streamed.', set: { way: 'stream', n: 8, per: 2, pat: 30 }, play: true },
    { t: 'An impatient reader and a collecting server.', set: { way: 'full', n: 8, per: 2, pat: 5 }, play: true },
    { t: 'A proxy that holds back what the server sends.', set: { way: 'proxy', n: 8, per: 1, pat: 30 }, play: true }
  ],
  H: 330,
  frames(p) {
    const n = +p.n, per = +p.per, pat = +p.pat, fr = [], end = n * per, max = end + Math.max(1, end * 0.12);
    const out = [];
    for (let i = 1; i <= n; i++) {
      if (p.way === 'stream') out.push({ at: i * per, a: i, b: i });
      else if (p.way === 'proxy') { if (i % 4 === 0 || i === n) out.push({ at: i * per, a: Math.floor((i - 1) / 4) * 4 + 1, b: i }); }
      else if (i === n) out.push({ at: end, a: 1, b: n });
    }
    const first = out[0].at, gone = pat < first ? pat : 0;
    const view = now => {
      const made = Math.min(n, Math.floor(now / per + 1e-9)), seen = gone && now >= gone ? [] : out.filter(o => o.at <= now);
      const bars = [];
      for (let i = 0; i < made; i++) bars.push({ a: i * per, b: (i + 1) * per - 0.04 * per, t: String(i + 1), k: gone && i * per >= gone ? 'bad' : 'on' });
      return [
        { n: 'model works', bars },
        { n: 'on the wire', marks: seen.map(o => ({ x: o.at, k: 'on' })) },
        { n: 'screen', bars: (gone ? [{ a: 0, b: Math.min(now, gone), k: 'wait', t: 'empty' }] : [{ a: 0, b: Math.max(0.05, Math.min(now, first)), k: 'wait', t: now >= first ? 'empty' : '' }])
          .concat(seen.map((o, i) => ({ a: o.at, b: (out[i + 1] || { at: max }).at, k: 'good', t: `${o.b}` }))),
          marks: gone && now >= gone ? [{ x: gone, t: 'left', k: 'bad' }] : [] }];
    };
    const how = { full: 'The server will put all words into one answer.', stream: 'The server will send each word as soon as it exists.', proxy: 'The server will send each word, but a proxy in front of it waits for four.' }[p.way];
    fr.push({ say: `<b>The request arrives and the screen is empty.</b> ${how}`, now: 0, max, lanes: view(0) });
    for (let i = 1; i <= n; i++) {
      const t = i * per, o = out.find(x => x.at === t), dead = gone && t > gone;
      if (gone && gone > (i - 1) * per && gone <= t) fr.push({ say: `<b>After ${gone} s of an empty screen the reader leaves.</b> The model does not know it. If nobody cancels the work, it goes on.`, now: gone, max, lanes: view(gone) });
      const what = dead ? 'Nobody will read it, and it is paid all the same.' : !o ? (p.way === 'proxy' ? 'It is sent, and the proxy keeps it.' : 'It goes into a list in the memory of the server.') : o.a === o.b ? 'It is sent at once, and the reader sees it.' : `Now words ${o.a} to ${o.b} go out together.`;
      fr.push({ say: `<b>At ${t} s word ${i} is ready.</b> ${what}`, now: t, max, lanes: view(t) });
    }
    fr.push({ say: gone ? `<b>The model worked ${end} s for nobody.</b> A streamed answer would have shown the first word after ${per} s.` : `<b>The first word was on the screen after ${first} s, the last after ${end} s.</b> ${first === end ? 'The reader waited for everything before seeing anything.' : 'The total time is the same as with a collected answer. Only the empty screen became shorter.'}`,
      now: end, max, lanes: view(end), foot: gone ? `The reader left at ${gone} s and saw nothing` : `Empty screen: ${first} s of ${end} s`, fk: gone || first === end ? 'bad' : 'good' });
    return fr;
  }
});

/* =====================================================================================================
   Production 2.1  Server-Sent Events: the connection is cut, and the id decides what the client gets next
   ===================================================================================================== */
PPV.cards('pyssecut', {
  title: 'The line is cut. What does the client miss?',
  sub: 'The server has a numbered list of events. Choose after which event the line is cut, how many events happen while nobody listens, and what the server does when the client comes back.',
  params: [
    { k: 'n', label: 'Events in total', min: 3, max: 6, v: 5 },
    { k: 'cut', label: 'Cut after event', min: 1, max: 5, v: 2 },
    { k: 'gap', label: 'Events while the client is away', min: 0, max: 3, v: 2 },
    { k: 'way', label: 'After the reconnect the server', type: 'select', v: 'id', opts: [['id', 'reads Last-Event-ID'], ['live', 'sends only what is new'], ['all', 'starts from the first event']] }
  ],
  tips: [
    { t: 'With the id nothing is missing and nothing is double.', set: { way: 'id' }, play: true },
    { t: 'Only new events: the gap is lost for ever.', set: { way: 'live' }, play: true },
    { t: 'From the start: some events arrive twice.', set: { way: 'all' }, play: true }
  ],
  H: 400,
  frames(p) {
    const n = +p.n, cut = Math.min(+p.cut, n - 1), gap = Math.min(+p.gap, n - cut), fr = [], got = [];
    const names = ['paid', 'packed', 'sent', 'in your city', 'at the door', 'delivered'];
    let up = true, last = 0;
    const snap = (say, i, ex = {}) => fr.push({ say, cols: [
      { h: 'Table of events', w: 1, items: Array.from({ length: n }, (_, j) => ({ t: `id ${j + 1}: ${names[j]}`, s: j < i ? 'happened' : 'not yet', k: j === i - 1 ? 'on' : j < i ? '' : 'dim' })) },
      { h: 'Connection', w: 0.8, items: [{ t: up ? 'open' : 'cut', s: up ? 'events flow' : 'nobody listens', k: up ? 'good' : 'bad' }, { t: `last id = ${last || 'none'}`, s: 'the client remembers it', mono: true }] },
      { h: 'What the client has', w: 1, items: got.length ? got.map(g => ({ t: `id ${g.i}: ${names[g.i - 1]}`, s: g.d ? 'for the second time' : 'received', k: g.d ? 'bad' : 'good' })) : [{ t: 'nothing yet', k: 'dim' }] }], ...ex });
    const recv = i => { got.push({ i, d: got.some(g => g.i === i) }); last = i; };
    snap('<b>The client opens one connection and waits.</b> It is a normal GET request whose answer does not end.', 0);
    for (let i = 1; i <= cut; i++) { recv(i); snap(`<b>Event ${i} is sent with the line "id: ${i}".</b> The client shows it and remembers the number.`, i); }
    up = false;
    snap(`<b>The line is cut after event ${cut}.</b> The browser notices it and will try again by itself after the time in "retry".`, cut);
    for (let i = cut + 1; i <= cut + gap; i++) snap(`<b>Event ${i} happens while nobody listens.</b> It is a row in the table, and it was sent to no one.`, i);
    up = true;
    const now = cut + gap;
    if (p.way === 'id') {
      snap(`<b>The browser connects again and sends Last-Event-ID: ${cut}.</b> The server asks its table for everything with a larger id.`, now);
      for (let i = cut + 1; i <= now; i++) { recv(i); snap(`<b>Event ${i} is delivered late.</b> The gap closes in the right order.`, now); }
    } else if (p.way === 'live') { snap('<b>The browser connects again, and the server ignores the id.</b> It waits for the next event.', now); } else {
      snap('<b>The browser connects again, and the server starts from the beginning.</b>', now);
      for (let i = 1; i <= now; i++) { recv(i); snap(`<b>Event ${i} is sent${got.at(-1).d ? ' again' : ''}.</b> ${got.at(-1).d ? 'The client has it already. A message would now be on the screen twice.' : 'This one was really missing.'}`, now); }
    }
    for (let i = now + 1; i <= n; i++) { recv(i); snap(`<b>Event ${i} arrives live.</b>`, i); }
    const miss = Array.from({ length: n }, (_, j) => j + 1).filter(i => !got.some(g => g.i === i)), dbl = got.filter(g => g.d).length;
    snap(miss.length ? `<b>${miss.length} ${miss.length === 1 ? 'event is' : 'events are'} missing: ${miss.join(', ')}.</b> The client does not know it, because no error was shown.` : dbl ? `<b>Nothing is missing, but ${dbl} ${dbl === 1 ? 'event came' : 'events came'} twice.</b>` : '<b>Every event arrived exactly once on the screen.</b> The number and the table did it together.', n,
      { foot: miss.length ? `Lost: ${miss.map(i => 'id ' + i).join(', ')}` : dbl ? `${dbl} doubles` : `${n} of ${n} events, no gap`, fk: miss.length || dbl ? 'bad' : 'good' });
    return fr;
  }
});

/* =====================================================================================================
   Production 2.1  a slow reader: wait for him, let him have an endless queue, drop, or send him away
   ===================================================================================================== */
PPV.cards('pyslowreader', {
  title: 'One slow reader in the room',
  sub: 'The server sends one update per tick. Ann reads every update at once. Bob needs several ticks for each. Choose what the server does with updates that Bob has not read.',
  params: [
    { k: 'ticks', label: 'Updates', min: 4, max: 12, v: 8 },
    { k: 'slow', label: 'Ticks Bob needs for one', min: 2, max: 6, v: 3 },
    { k: 'way', label: 'Rule for Bob', type: 'select', v: 'drop', opts: [['wait', 'the sender waits for him'], ['grow', 'a queue without a limit'], ['drop', 'queue of 3, drop the oldest'], ['kick', 'queue of 3, close when full']] }
  ],
  tips: [
    { t: 'The sender waits, and Ann waits with him.', set: { way: 'wait' }, play: true },
    { t: 'A queue without a limit only grows.', set: { way: 'grow', ticks: 12, slow: 6 }, play: true },
    { t: 'Prices: only the newest counts, so drop the old ones.', set: { way: 'drop' }, play: true },
    { t: 'Chat: nothing may be missing, so let him reconnect.', set: { way: 'kick' }, play: true }
  ],
  H: 420,
  frames(p) {
    const T = +p.ticks, slow = +p.slow, way = p.way, fr = [];
    let q = [], busy = 0, cur = 0, ann = 0, annT = 0, bob = [], drop = [], out = false, most = 0;
    const snap = (say, i, ex = {}) => fr.push({ say, cols: [
      { h: 'Ann reads at once', w: 0.8, items: [{ t: ann ? `has update ${ann}` : 'nothing yet', s: ann && annT > ann ? `${annT - ann} ticks late` : 'up to date', k: annT > ann ? 'bad' : ann ? 'good' : '' }] },
      { h: 'Waiting for Bob', w: 0.9, items: q.length ? q.slice(0, 6).map((x, j) => ({ t: `update ${x}`, k: 'wait' })).concat(q.length > 6 ? [{ t: `and ${q.length - 6} more`, k: 'bad' }] : []) : [{ t: 'empty', k: 'dim' }] },
      { h: 'Bob', w: 0.9, items: [out ? { t: 'closed', s: 'must connect again', k: 'bad' } : { t: cur ? `reads update ${cur}` : 'idle', s: `${bob.length} read so far`, k: cur ? 'on' : '' }, { t: drop.length ? `${drop.length} never seen` : 'nothing dropped', s: drop.length ? 'the oldest went first' : '', k: drop.length ? 'wait' : '' }] }], ...ex });
    snap('<b>Two readers are connected.</b> The server holds one queue for Bob. Ann never needs hers.', 0);
    let t = 0;
    const step = () => { t++; if (busy && --busy === 0) { bob.push(cur); cur = 0; } if (!cur && q.length && !out) { cur = q.shift(); busy = slow; } };
    for (let i = 1; i <= T; i++) {
      step();
      let say;
      if (way === 'wait') {
        let w = 0;
        while (cur) { step(); w++; }
        cur = i; busy = slow; ann = i; annT = t;
        say = w ? `<b>Update ${i} had to wait ${w} ${w === 1 ? 'tick' : 'ticks'} until Bob was ready.</b> Ann was ready the whole time and got it late as well.` : `<b>Update ${i} goes to both.</b> Bob starts reading, and it takes him ${slow} ticks.`;
      } else {
        ann = annT = i;
        if (out) say = `<b>Update ${i} goes to Ann only.</b> Bob&#39;s connection is closed, so he costs nothing any more.`;
        else if (!cur) { cur = i; busy = slow; say = `<b>Update ${i} goes to Ann, and Bob starts reading it.</b> It takes him ${slow} ticks.`; }
        else if (way === 'grow' || q.length < 3) { q.push(i); most = Math.max(most, q.length); say = `<b>Ann has update ${i} at once.</b> For Bob it goes into his queue, where ${q.length} ${q.length === 1 ? 'is' : 'are'} waiting now.`; }
        else if (way === 'drop') { const d = q.shift(); drop.push(d); q.push(i); say = `<b>Bob&#39;s queue is full, so update ${d} is dropped.</b> Update ${i} takes a place at the end. He will jump over one, and he stays near the present.`; }
        else { out = true; q = []; cur = 0; busy = 0; say = `<b>Bob&#39;s queue is full, so the server closes his connection.</b> His app will connect again with the last id it has and load what is missing.`; }
      }
      snap(say, i);
    }
    const late = way === 'wait' ? t - T : 0;
    snap(way === 'wait' ? `<b>${T} updates needed ${t} ticks.</b> One slow reader set the speed for the whole room.` : way === 'grow' ? `<b>${q.length} updates still wait, and the number only rises.</b> With large messages and a thousand readers like Bob the memory is gone.` : way === 'drop' ? `<b>Ann saw all ${T}. Bob missed ${drop.length}.</b> His queue never held more than 3, so the memory is known in advance.` : out ? '<b>Ann saw everything, and the server is free of Bob.</b> He pays for his slow line himself, with a reconnect.' : '<b>Bob was slow, and his queue never became full.</b> Nobody noticed anything.',
      T, { foot: way === 'wait' ? `Ann waited ${late} ticks for Bob` : way === 'grow' ? `Longest queue: ${most}, and no limit` : way === 'drop' ? 'Memory: at most 3 updates for Bob' : out ? 'Bob reconnects, Ann never waited' : 'No limit was reached', fk: way === 'wait' || way === 'grow' ? 'bad' : 'good' });
    return fr;
  }
});

/* =====================================================================================================
   Production 2.1  a chat room spread over several processes
   ===================================================================================================== */
PPV.cards('pyfanout', {
  title: 'Who hears the message?',
  sub: 'Four people are in one chat room. The load balancer has given each of them to a server process. Choose how many processes there are, who speaks, and how the processes talk to each other.',
  params: [
    { k: 'n', label: 'Server processes', min: 1, max: 3, v: 2 },
    { k: 'who', label: 'Who speaks', type: 'select', v: '0', opts: [['0', 'Ann'], ['1', 'Bob'], ['2', 'Cy'], ['3', 'Dan']] },
    { k: 'bus', label: 'Between the processes', type: 'select', v: 'redis', opts: [['none', 'nothing, each has its own memory'], ['redis', 'Redis pub/sub']] },
    { k: 'away', label: 'Dan is in a tunnel at this moment', type: 'check', v: false }
  ],
  tips: [
    { t: 'One process: memory is enough.', set: { n: 1, bus: 'none', away: false }, play: true },
    { t: 'A second process, and half of the room hears nothing.', set: { n: 2, bus: 'none', away: false }, play: true },
    { t: 'Redis brings it to every process.', set: { n: 3, bus: 'redis', away: false }, play: true },
    { t: 'Pub/sub forgets: Dan never gets it.', set: { n: 2, bus: 'redis', away: true, who: '0' }, play: true }
  ],
  H: 340,
  frames(p) {
    const N = +p.n, names = ['Ann', 'Bob', 'Cy', 'Dan'], me = +p.who, fr = [], proc = i => i % N, L = i => 'ABC'[i];
    const away = p.away && me !== 3, st = names.map((_, i) => away && i === 3 ? 'away' : '');
    let bus = '', on = -1;
    const snap = (say, ex = {}) => fr.push({ say, cols: [
      { h: 'People', w: 1, items: names.map((x, i) => ({ t: x, s: st[i] === 'away' ? 'no connection' : st[i] === 'got' ? 'has the message' : `connected to ${L(proc(i))}`, k: st[i] === 'got' ? 'good' : st[i] === 'away' ? 'bad' : i === me && on === -1 ? 'on' : '' })) },
      { h: 'Processes', w: 1.1, items: Array.from({ length: N }, (_, j) => ({ t: `Process ${L(j)}`, s: 'knows ' + (names.filter((_, i) => proc(i) === j && st[i] !== 'away').join(', ') || 'nobody'), k: on === j ? 'on' : '' })) },
      { h: 'Redis channel', w: 0.8, items: [p.bus === 'redis' ? { t: bus || 'room', s: bus ? 'one message' : `${N} ${N === 1 ? 'listener' : 'listeners'}`, k: bus ? 'on' : '' } : { t: 'not used', k: 'dim' }] }], ...ex });
    snap(`<b>${names[me]} types a message.</b> It travels over the open WebSocket to process ${L(proc(me))}, because that is where the connection ends.`);
    on = proc(me);
    if (p.bus === 'none') {
      names.forEach((x, i) => { if (proc(i) === on && st[i] !== 'away') st[i] = 'got'; });
      snap(`<b>Process ${L(on)} sends it to every socket in its own set.</b> The set lives in the memory of this one process.`);
    } else {
      bus = '"hello"';
      snap(`<b>Process ${L(on)} does not send it to anybody. It publishes it.</b> Redis gives a copy to each process that has subscribed to the channel.`);
      for (let j = 0; j < N; j++) {
        on = j; names.forEach((x, i) => { if (proc(i) === j && st[i] !== 'away') st[i] = 'got'; });
        snap(`<b>Process ${L(j)} hears the channel and sends to its own sockets.</b> ${j === proc(me) ? 'The process of the speaker hears its own message in the same way.' : 'It never saw the speaker, and it does not need to.'}`);
      }
      bus = '';
    }
    on = 9;
    const deaf = names.filter((_, i) => st[i] !== 'got');
    snap(!deaf.length ? '<b>All four have the message.</b>' : p.bus === 'none' && N > 1 ? `<b>${deaf.join(' and ')} got nothing, and nobody saw an error.</b> With one process on your laptop this can never happen, so you find it in production.` : `<b>${deaf.join(' and ')} got nothing.</b> Pub/sub keeps no copy. For people who come back, write the message into a table or a Redis stream as well.`,
      { foot: deaf.length ? `Missing: ${deaf.join(', ')}` : 'Everybody heard it', fk: deaf.length ? 'bad' : 'good' });
    return fr;
  }
});

/* =====================================================================================================
   Production 2.2  log lines of several requests mixed together, then filtered by the request id
   ===================================================================================================== */
PPV.cards('pylogfilter', {
  title: 'Whose line is this?',
  sub: 'Several requests run in one process and write into one log. One of them fails. Choose how many run together, which one fails, and whether each line carries the id of its request.',
  params: [
    { k: 'n', label: 'Requests at the same moment', min: 1, max: 3, v: 3 },
    { k: 'bad', label: 'The one that fails', min: 1, max: 3, v: 2 },
    { k: 'id', label: 'Each line carries the request id', type: 'check', v: true }
  ],
  tips: [
    { t: 'One request at a time: even a poor log can be read.', set: { n: 1, bad: 1, id: false }, play: true },
    { t: 'Three together without an id.', set: { n: 3, bad: 2, id: false }, play: true },
    { t: 'Three together with an id, then a filter.', set: { n: 3, bad: 2, id: true }, play: true }
  ],
  H: 470,
  frames(p) {
    const n = +p.n, bad = Math.min(+p.bad, n), ids = ['a1', 'b2', 'c3'], fr = [], log = [];
    const text = [['order received'], ['charging'], ['payment done', 'ERROR payment failed']];
    let state = Array(n).fill('starts'), filter = false;
    const snap = (say, i, ex = {}) => fr.push({ say, cols: [
      { h: 'Requests', w: 0.8, items: state.map((s, j) => ({ t: `Request ${j + 1}`, s, k: j === i ? 'on' : s === 'failed' ? 'bad' : s === 'done' ? 'good' : '' })) },
      { h: filter ? 'Log, filtered by the id' : 'Log', w: 1.6, items: log.length ? log.filter(l => !filter || l.r === bad - 1).map(l => ({ t: (p.id ? `${ids[l.r]}  ` : '') + l.t, mono: true, k: l.t.startsWith('ERROR') ? 'bad' : l.r === i ? 'on' : '' })) : [{ t: 'empty', k: 'dim' }] }], ...ex });
    snap(`<b>${n} ${n === 1 ? 'request arrives' : 'requests arrive together'}.</b> ${n === 1 ? 'Its lines will stand one below the other.' : 'At each await the event loop changes to another one, so their lines will mix.'}`, -1);
    for (let s = 0; s < 3; s++) for (let r = 0; r < n; r++) {
      const err = s === 2 && r === bad - 1, t = err ? text[2][1] : text[s][0];
      log.push({ r, t }); state[r] = s < 2 ? 'waits' : err ? 'failed' : 'done';
      snap(err ? `<b>One payment failed.</b> ${p.id ? `The line says it was request ${ids[r]}.` : n > 1 ? `The line does not say whose payment it was. ${n} orders could be meant.` : 'With one request there is no doubt whose it was.'}` : `<b>Request ${r + 1} writes "${t}".</b> ${s < 2 ? 'Then it waits, and another one may go on.' : 'It is finished.'}`, r);
    }
    if (p.id) { filter = true; snap(`<b>You search for request_id = ${ids[bad - 1]}.</b> Three lines remain, in order: the complete story of the request that failed.`, bad - 1, { foot: 'One id, one story', fk: 'good' }); }
    else snap(n > 1 ? `<b>You want to know which order failed.</b> The lines give no answer, and tomorrow there are not nine but nine million.` : '<b>With one request at a time the log is clear.</b> A real service is never in this position.', -1, { foot: n > 1 ? `The failure belongs to one of ${n} requests` : 'Clear, because nobody else was there', fk: n > 1 ? 'bad' : 'good' });
    return fr;
  }
});

/* =====================================================================================================
   Production 2.2  a histogram: counting into buckets and reading a percentile from them
   ===================================================================================================== */
PPV.cards('pybuckets', {
  title: 'From buckets to a percentile',
  sub: 'Each request falls into the first bucket that is large enough. Type the times in milliseconds, set the limits of the buckets, and choose the percentile.',
  params: [
    { k: 'times', label: 'Times in ms, with commas', type: 'text', v: '12, 18, 20, 22, 24, 30, 45, 48, 90, 900' },
    { k: 'lim', label: 'Bucket limits in ms, growing', type: 'text', v: '25, 50, 100, 1000' },
    { k: 'q', label: 'Percentile', type: 'select', v: '50', opts: [['50', 'p50, half are faster'], ['90', 'p90'], ['95', 'p95']] }
  ],
  tips: [
    { t: 'Half of the requests: a fair estimate.', set: { q: '50', lim: '25, 50, 100, 1000' }, play: true },
    { t: 'p95 falls into a very wide bucket, so the estimate is poor.', set: { q: '95', lim: '25, 50, 100, 1000' }, play: true },
    { t: 'More limits where it matters.', set: { q: '95', lim: '25, 50, 100, 800, 1000' }, play: true }
  ],
  H: 420,
  frames(p) {
    const nums = s => String(s).split(',').map(x => x.trim()).filter(Boolean).map(Number);
    const T = nums(p.times), L = nums(p.lim), q = +p.q / 100, fr = [];
    if (!T.length || T.length > 12 || T.some(x => !(x > 0))) throw new Error('Type 1 to 12 times, each larger than 0, with commas between them.');
    if (!L.length || L.length > 6 || L.some((x, i) => !(x > 0) || (i && x <= L[i - 1]))) throw new Error('Type 1 to 6 limits, each larger than the one before.');
    if (Math.max(...T) > L.at(-1)) throw new Error(`${Math.max(...T)} ms is larger than the last limit. Prometheus would only know "more than ${L.at(-1)}", so add a limit.`);
    const cnt = L.map(() => 0);
    const snap = (say, b, k, right, ex = {}) => fr.push({ say, cols: [
      { h: 'Bucket, up to', w: 1, items: L.map((x, i) => ({ t: `${x} ms`, s: `${cnt[i]} here, ${cnt.slice(0, i + 1).reduce((a, c) => a + c, 0)} up to here`, k: i === b ? k : '' })) },
      { h: 'What happens', w: 1.1, items: right }], ...ex });
    snap(`<b>The histogram is empty.</b> It has ${L.length} counters and will never store a single time.`, -1, '', [{ t: `${T.length} requests will come`, k: 'dim' }]);
    T.forEach((x, i) => { const b = L.findIndex(l => x <= l); cnt[b]++; snap(`<b>${x} ms goes into the bucket up to ${L[b]} ms.</b> One counter goes up by one, and the exact time is forgotten.`, b, 'on', [{ t: `${x} ms`, s: `request ${i + 1} of ${T.length}`, k: 'on', mono: true }]); });
    const want = q * T.length;
    snap(`<b>Now we look for p${p.q}.</b> ${p.q} percent of ${T.length} requests are ${+want.toFixed(2)}. We walk through the buckets until we have counted that many.`, -1, '', [{ t: `${p.q}% of ${T.length} = ${+want.toFixed(2)}`, k: 'on', mono: true }]);
    let below = 0, b = 0;
    while (below + cnt[b] < want) { below += cnt[b]; b++; }
    const low = b ? L[b - 1] : 0, est = low + (L[b] - low) * (want - below) / cnt[b], S = [...T].sort((a, c) => a - c), exact = S[Math.max(0, Math.ceil(want) - 1)];
    snap(`<b>The answer lies in the bucket from ${low} to ${L[b]} ms.</b> Before it there are ${below}, and in it ${cnt[b]}.`, b, 'on', [{ t: `${below} before it`, s: `need ${+(want - below).toFixed(2)} of the ${cnt[b]} in it`, mono: true }]);
    const off = Math.abs(est - exact) / exact;
    snap(`<b>We go ${+((want - below) / cnt[b] * 100).toFixed(0)} percent of the way through the bucket and get ${Math.round(est)} ms.</b> The real value was ${exact} ms. ${off > 0.2 ? 'The bucket is wide, so the estimate is far off.' : 'The bucket is narrow enough.'}`, b, off > 0.2 ? 'bad' : 'good', [{ t: `estimate ${Math.round(est)} ms`, s: 'from the counters', k: off > 0.2 ? 'bad' : 'good', mono: true }, { t: `exact ${exact} ms`, s: 'nobody has stored it', mono: true }],
      { foot: `p${p.q} about ${Math.round(est)} ms, really ${exact} ms`, fk: off > 0.2 ? 'bad' : 'good' });
    return fr;
  }
});

/* =====================================================================================================
   Production 2.2  a trace as a waterfall: one after another, one query per row, or together
   ===================================================================================================== */
PPV.lanes('pywaterfall', {
  title: 'Read the picture of one request',
  sub: 'The request loads a list, then something for each row, then asks another service. Each unit is 10 ms. Change the numbers and the way the code is written, and look at the shape.',
  params: [
    { k: 'rows', label: 'Rows in the list', min: 1, max: 6, v: 4 },
    { k: 'q', label: 'One query takes (x 10 ms)', min: 1, max: 3, v: 1 },
    { k: 'svc', label: 'The other service takes (x 10 ms)', min: 1, max: 12, v: 6 },
    { k: 'way', label: 'The code', type: 'select', v: 'loop', opts: [['loop', 'a query for each row, then the service'], ['one', 'one query for all rows, then the service'], ['both', 'one query, and the service at the same time']] }
  ],
  tips: [
    { t: 'A staircase of equal bars: N + 1.', set: { way: 'loop', rows: 6 }, play: true },
    { t: 'The staircase is gone.', set: { way: 'one', rows: 6 }, play: true },
    { t: 'Two things that do not need each other run together.', set: { way: 'both', rows: 6 }, play: true }
  ],
  H: 400,
  frames(p) {
    const r = +p.rows, q = +p.q, s = +p.svc, fr = [], L = [];
    let t = 0;
    const add = (n, d, k, at = t) => { L.push({ n, a: at, b: at + d, k }); };
    add('list', q, 'on'); t = q;
    if (p.way === 'loop') { for (let i = 1; i <= r; i++) { add(`row ${i}`, q, 'bad'); t += q; } } else { add('all rows', q, 'good'); if (p.way === 'one') t += q; }
    add('service', s, 'wait', t);
    const end = Math.max(...L.map(x => x.b)), max = end * 1.08 + 0.3;
    const view = k => [{ n: 'whole request', bars: [{ a: 0, b: k >= L.length ? end : Math.max(0.1, ...L.slice(0, k).map(x => x.b)), k: 'on', t: k >= L.length ? `${end * 10} ms` : '' }] }]
      .concat(L.map((x, i) => ({ n: x.n, bars: i < k ? [{ a: x.a, b: x.b, k: x.k, t: `${(x.b - x.a) * 10}` }] : [] })));
    const push = (say, k, ex = {}) => fr.push({ say, now: k ? Math.max(...L.slice(0, k).map(x => x.b)) : 0, max, unit: 'x 10 ms', lanes: view(k), ...ex });
    push('<b>The request arrives and the first span begins.</b> A span is one bar: a name, a start and an end.', 0);
    L.forEach((x, i) => push(x.n === 'list' ? `<b>The first query loads the list.</b> It needs ${q * 10} ms and lies inside the bar of the request.` : x.n.startsWith('row') ? `<b>Query number ${i + 1} loads one row.</b> It starts only when the one before is done, so the bars form a staircase.` : x.n === 'all rows' ? `<b>One query loads what all ${r} rows need.</b> One bar instead of ${r}.` : p.way === 'both' ? `<b>The other service is asked at the same time.</b> Its bar begins where the second query begins, at ${x.a * 10} ms.` : `<b>Now the other service is asked, for ${s * 10} ms.</b> It had to wait until all queries were done.`, i + 1));
    const base = q + r * q + s;
    push(p.way === 'loop' ? `<b>The request took ${end * 10} ms, and ${r * q * 10} of them were the staircase.</b> Each query alone looks quick. Only the picture shows the mistake.` : end < base ? `<b>The request took ${end * 10} ms instead of ${base * 10}.</b> ${p.way === 'both' ? 'The longer of the two bars decides now, not their sum.' : 'What is left is the other service, and that is where to look next.'}` : `<b>The request took ${end * 10} ms.</b> With so few rows nothing was gained.`, L.length, { foot: `${end * 10} ms, with one query per row ${base * 10} ms`, fk: p.way === 'loop' && r > 1 ? 'bad' : 'good' });
    return fr;
  }
});

/* =====================================================================================================
   Production 2.2  an error budget that is used up day by day
   ===================================================================================================== */
PPV.lanes('pybudget', {
  title: 'How long does the budget last?',
  sub: 'The goal says how much may fail in 30 days. Set the goal and the normal share of errors, then add a bad day, and see on which day the budget is gone.',
  params: [
    { k: 'goal', label: 'Goal', type: 'select', v: '99.9', opts: [['99', '99 percent'], ['99.5', '99.5 percent'], ['99.9', '99.9 percent']] },
    { k: 'base', label: 'Normal errors, per 10,000 requests', min: 0, max: 20, v: 4 },
    { k: 'day', label: 'Bad day', min: 2, max: 28, v: 10 },
    { k: 'bad', label: 'Errors on the bad day, in percent', min: 0, max: 10, v: 1 }
  ],
  tips: [
    { t: 'A quiet month with one bad day.', set: { goal: '99.9', base: 4, day: 10, bad: 1 }, play: true },
    { t: 'The same month with a worse day.', set: { goal: '99.9', base: 4, day: 10, bad: 5 }, play: true },
    { t: 'A slow leak, without any bad day.', set: { goal: '99.9', base: 15, day: 10, bad: 0 }, play: true }
  ],
  H: 330,
  frames(p) {
    const per = 10000, budget = Math.round(30 * per * (100 - +p.goal) / 100), fr = [], used = [];
    let sum = 0, out = 0;
    for (let d = 1; d <= 30; d++) { sum += d === +p.day ? Math.max(+p.base, per * +p.bad / 100) : +p.base; used.push(sum); if (!out && sum > budget) out = d; }
    const pct = d => used[d - 1] / budget * 100;
    const view = d => [
      { n: 'days', bars: d ? [{ a: 0, b: d, k: out && d >= out ? 'bad' : 'good', t: `day ${d}` }] : [] },
      { n: 'should be used', bars: d ? [{ a: 0, b: d, k: 'on', t: `${Math.round(d / 30 * 100)}%` }] : [] },
      { n: 'really used', bars: d ? [{ a: 0, b: Math.min(30, pct(d) * 0.3), k: pct(d) > 100 ? 'bad' : pct(d) > d / 30 * 100 ? 'wait' : 'good', t: `${Math.round(pct(d))}%` }] : [] }];
    const push = (say, d, ex = {}) => fr.push({ say, now: d, max: 31, unit: 'days', lanes: view(d), ...ex });
    push(`<b>${(30 * per).toLocaleString('en-US')} requests in 30 days, and ${budget.toLocaleString('en-US')} of them may fail.</b> That is the budget. A full bar means it is empty.`, 0);
    const stops = [...new Set([1, 5, +p.day - 1, +p.day, 15, 20, 25, 30, out].filter(d => d >= 1 && d <= 30))].sort((a, b) => a - b);
    for (const d of stops) {
      const u = Math.round(pct(d)), s = Math.round(d / 30 * 100);
      push(d === out ? `<b>On day ${d} the budget is used up.</b> The promise for this month is broken, ${30 - d} days before its end. Most teams now stop new features and repair.` : d === +p.day && +p.bad * 100 > +p.base ? `<b>Day ${d} is the bad day: ${p.bad} percent fail.</b> It costs ${Math.round(per * +p.bad / 100 / budget * 100)} percent of the budget of the whole month.` : `<b>Day ${d}: ${u} percent are used, and ${s} percent of the month is over.</b> ${u > s ? 'It burns faster than it should.' : 'There is room for a risk, such as a large deploy.'}`, d);
    }
    push(out ? `<b>The month ends with ${Math.round(pct(30))} percent used.</b> ${out === +p.day ? 'One day decided it.' : 'It was the sum of many small losses.'}` : `<b>The month ends with ${Math.round(pct(30))} percent used.</b> The goal was kept, although ${used[29].toLocaleString('en-US')} requests failed.`, 30, { foot: out ? `Budget gone on day ${out}` : `Goal kept, ${100 - Math.round(pct(30))} percent left`, fk: out ? 'bad' : 'good' });
    return fr;
  }
});
