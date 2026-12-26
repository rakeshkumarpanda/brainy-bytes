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

/* =====================================================================================================
   Production 2.3  the event loop with a blocking call, a thread pool, or an await
   ===================================================================================================== */
PPV.lanes('pyloopblock', {
  title: 'Who has to wait for whom?',
  sub: 'All requests arrive at second 0, and a health check right after them. Each request waits for a slow partner. Choose how the endpoint is written.',
  params: [
    { k: 'n', label: 'Requests', min: 1, max: 6, v: 4 },
    { k: 'd', label: 'Seconds the partner needs', min: 1, max: 3, v: 1 },
    { k: 'way', label: 'The endpoint', type: 'select', v: 'block', opts: [['block', 'async def with a blocking call'], ['def', 'def, runs in a thread'], ['await', 'async def with await']] },
    { k: 't', label: 'Threads in the pool', min: 1, max: 6, v: 2 }
  ],
  tips: [
    { t: 'One blocking line, and even the health check waits.', set: { way: 'block', n: 5 }, play: true },
    { t: 'Threads: as many at once as the pool allows.', set: { way: 'def', n: 6, t: 3 }, play: true },
    { t: 'With await all of them wait at the same time.', set: { way: 'await', n: 6 }, play: true }
  ],
  H: 440,
  frames(p) {
    const n = +p.n, d = +p.d, T = +p.t, fr = [], plan = [], free = Array(T).fill(0);
    for (let i = 0; i < n; i++) {
      if (p.way === 'block') plan.push({ a: i * d, k: 'bad', t: 'loop stands' });
      else if (p.way === 'await') plan.push({ a: 0, k: 'on', t: 'waits' });
      else { const c = free.indexOf(Math.min(...free)); plan.push({ a: free[c], k: 'on', t: `thread ${c + 1}` }); free[c] += d; }
    }
    const end = Math.max(...plan.map(x => x.a + d)), hc = p.way === 'block' ? n * d : 0.05, max = end + 0.6;
    const view = now => plan.map((x, i) => ({ n: `request ${i + 1}`, bars: [...(x.a > 0 ? [{ a: 0, b: Math.max(0.1, Math.min(now, x.a)), k: 'wait', t: now >= x.a ? 'waits' : '' }] : []), ...(x.a <= now ? [{ a: x.a, b: x.a + d, k: x.k, t: x.t }] : [])] }))
      .concat([{ n: 'health check', bars: hc > 1 ? [{ a: 0, b: Math.max(0.1, Math.min(now, hc)), k: 'wait', t: 'waits' }] : [], marks: now >= hc ? [{ x: hc, t: 'ok', k: hc > 1 ? 'bad' : 'good' }] : [] }]);
    const push = (say, now, ex = {}) => fr.push({ say, now, max, lanes: view(now), ...ex });
    const times = [...new Set(plan.map(x => x.a))].sort((a, b) => a - b);
    for (const t of times) {
      const c = plan.filter(x => x.a === t).length, i = plan.findIndex(x => x.a === t) + 1;
      push(p.way === 'block' ? `<b>At ${t} s request ${i} calls its partner and blocks.</b> The loop is one thread, and it stands inside this call. ${i < n ? 'Nothing else can move.' : 'It is the last one.'}`
        : p.way === 'await' ? `<b>All ${n} send their question and say await.</b> The loop is free at once, and it answers the health check in between.`
          : t === 0 ? `<b>${c} ${c === 1 ? 'request gets' : 'requests get'} a thread.</b> The threads wait for the partner, and the loop stays free for the health check.` : `<b>At ${t} s ${c} ${c === 1 ? 'thread is' : 'threads are'} free again.</b> The next ${c === 1 ? 'request takes it' : 'requests take them'}.`, t);
    }
    push(p.way === 'block' ? `<b>All are done after ${end} s, one after the other.</b> The health check was answered at ${hc} s. A platform that waits less than that would call this healthy process dead.` : `<b>All are done after ${end} s.</b> ${p.way === 'await' ? 'It took as long as one of them.' : end > d ? `More than ${T} at once was not possible, because the pool has ${T} ${T === 1 ? 'thread' : 'threads'}.` : 'There was a thread for each.'}`, end,
      { foot: `${n} requests in ${end} s, health check ${hc > 1 || p.way === 'block' ? `after ${hc} s` : 'at once'}`, fk: p.way === 'block' && n > 1 ? 'bad' : 'good' });
    return fr;
  }
});

/* =====================================================================================================
   Production 2.3  how many processes: memory and database connections set the limit
   ===================================================================================================== */
PPV.cards('pyworkersize', {
  title: 'How many workers fit?',
  sub: 'Each worker is a full copy of the app, with its own memory and its own connection pool. Change the numbers and see which limit is reached first.',
  params: [
    { k: 'c', label: 'Containers', min: 1, max: 12, v: 4 },
    { k: 'w', label: 'Workers in each', min: 1, max: 8, v: 4 },
    { k: 'mb', label: 'MB per worker', min: 100, max: 600, step: 50, v: 200 },
    { k: 'ram', label: 'MB allowed per container', min: 256, max: 2048, step: 256, v: 1024 },
    { k: 'pool', label: 'Connections per worker, pool and overflow', min: 2, max: 20, v: 10 }
  ],
  tips: [
    { t: 'The default pool of 5 plus 10, and the database says no.', set: { c: 4, w: 4, pool: 15 }, play: true },
    { t: 'Too many workers for the memory.', set: { w: 8, mb: 200, ram: 1024 }, play: true },
    { t: 'One worker per container, small pools.', set: { c: 12, w: 1, pool: 5, mb: 200, ram: 512 }, play: true }
  ],
  H: 330,
  frames(p) {
    const c = +p.c, w = +p.w, mb = +p.mb, ram = +p.ram, pool = +p.pool, fr = [], top = 100, keep = 10;
    const need = w * mb, conn = c * w * pool, dep = (c + 1) * w * pool, R = [];
    const inp = [{ t: `${c} containers`, s: 'one more during a deploy' }, { t: `${w} ${w === 1 ? 'worker' : 'workers'} each`, s: `${mb} MB and ${pool} connections` }, { t: `${ram} MB`, s: 'limit of a container' }, { t: `${top} connections`, s: 'default of PostgreSQL' }];
    const snap = (say, i, ex = {}) => fr.push({ say, cols: [{ h: 'Given', w: 1, items: inp.map((x, j) => ({ ...x, k: i.includes(j) ? 'on' : '' })) }, { h: 'Worked out', w: 1.3, items: R.length ? R.map(x => ({ ...x })) : [{ t: 'nothing yet', k: 'dim' }] }], ...ex });
    snap(`<b>${c * w} ${c * w === 1 ? 'process' : 'processes'} will run your app.</b> They share nothing. Each has loaded all modules and opens its own connections.`, [0, 1]);
    R.push({ t: `${w} x ${mb} = ${need} MB`, s: need > ram ? `more than ${ram}: killed` : `fits into ${ram} MB`, k: need > ram ? 'bad' : 'good' });
    snap(need > ram ? `<b>The workers of one container need ${need} MB, and ${ram} are allowed.</b> The kernel kills one, the supervisor starts it again, and this goes on all day.` : `<b>The workers of one container need ${need} MB.</b> That is ${Math.round(need / ram * 100)} percent of what is allowed.`, [1, 2]);
    R.push({ t: `${c * w} x ${pool} = ${conn}`, s: 'connections on a busy day', k: conn > top - keep ? 'bad' : 'good' });
    snap(`<b>All pools together can open ${conn} connections.</b> PostgreSQL allows ${top}, and about ${keep} should stay free for you and for migrations.`, [0, 1, 3]);
    R.push({ t: `${(c + 1) * w} x ${pool} = ${dep}`, s: 'while old and new run together', k: dep > top - keep ? 'bad' : 'good' });
    snap(`<b>During a deploy one more container runs, so it can be ${dep}.</b> This is the number that counts, because deploys happen on busy days too.`, [0, 3]);
    const bad = need > ram || dep > top - keep, fit = Math.floor((top - keep) / ((c + 1) * w));
    snap(!bad ? '<b>Both limits are kept, also during a deploy.</b>' : dep > top - keep ? (fit >= 1 ? `<b>Too many connections.</b> With ${fit} per worker it would fit. The other ways are fewer workers or a pooler such as PgBouncer.` : '<b>Too many connections, even with one per worker.</b> Take fewer workers or put a pooler such as PgBouncer in between.') : `<b>Too little memory.</b> ${Math.floor(ram / mb)} ${Math.floor(ram / mb) === 1 ? 'worker fits' : 'workers fit'} into one container.`, [],
      { foot: bad ? (need > ram ? 'Killed for too much memory' : 'FATAL: sorry, too many clients already') : 'It fits', fk: bad ? 'bad' : 'good' });
    return fr;
  }
});

/* =====================================================================================================
   Production 2.3  the stop signal in a container
   ===================================================================================================== */
PPV.lanes('pystopsignal', {
  title: 'Ten seconds to say goodbye',
  sub: 'The platform wants to stop the container. It sends SIGTERM to the first process, waits, and then uses SIGKILL. Choose how the server was started and how long its last request takes.',
  params: [
    { k: 'way', label: 'Started with', type: 'select', v: 'exec', opts: [['exec', 'CMD ["uvicorn", ...] or exec'], ['shell', 'a shell script without exec']] },
    { k: 'last', label: 'Last request needs (s)', min: 1, max: 14, v: 4 },
    { k: 'grace', label: 'Platform waits (s)', min: 5, max: 30, step: 5, v: 10 }
  ],
  tips: [
    { t: 'The signal reaches the server, and it finishes.', set: { way: 'exec', last: 4, grace: 10 }, play: true },
    { t: 'The shell is in the way: nobody stops.', set: { way: 'shell', last: 4, grace: 10 }, play: true },
    { t: 'A request that is longer than the patience.', set: { way: 'exec', last: 14, grace: 10 }, play: true }
  ],
  H: 340,
  frames(p) {
    const s = 3, last = +p.last, g = +p.grace, kill = s + g, ex = p.way === 'exec', done = s + last, ok = ex && last < g, fr = [], max = Math.max(kill, done) + 2;
    const L = { first: [], srv: [], req: [], mk: [] };
    const snap = (say, now, o = {}) => fr.push({ say, now, max, lanes: [{ n: 'signal', marks: L.mk.map(x => ({ ...x })) }, { n: 'process 1', bars: L.first.map(x => ({ ...x })) }, { n: 'uvicorn', bars: L.srv.map(x => ({ ...x })) }, { n: 'last request', bars: L.req.map(x => ({ ...x })) }], ...o });
    L.first.push({ a: 0, b: s, k: 'on', t: ex ? 'uvicorn' : 'sh' }); L.srv.push({ a: 0, b: s, k: 'good', t: 'serves' });
    snap(ex ? '<b>uvicorn itself is process number 1.</b> Whatever the platform sends goes to it.' : '<b>Process number 1 is the shell, and uvicorn is its child.</b> The platform knows only the shell.', 0);
    L.req.push({ a: s - 0.4, b: Math.min(done, max), k: 'on', t: `${last} s` }); L.mk.push({ x: s, t: 'SIGTERM', k: 'wait' });
    snap(`<b>At ${s} s the platform sends SIGTERM.</b> One request has just begun and will need ${last} s.`, s);
    if (ex) {
      const e = ok ? done : kill;
      L.srv.push({ a: s, b: e, k: 'wait', t: 'finishes' }); L.first.push({ a: s, b: e, k: 'on', t: '' });
      snap('<b>uvicorn takes no new requests and waits for the running one.</b> The load balancer has other copies for the rest.', s + 1);
      if (ok) { L.srv.push({ a: done, b: done + 0.8, k: 'good', t: '' }); snap(`<b>At ${done} s the answer is sent, the lifespan closes the pool and the process ends.</b> ${g - last} s of patience were left.`, done, { foot: 'Nobody noticed the stop', fk: 'good' }); return fr; }
    } else { L.srv.push({ a: s, b: kill, k: 'bad', t: 'knows nothing, serves' }); L.first.push({ a: s, b: kill, k: 'wait', t: 'sh ignores it' }); snap('<b>The shell does not pass the signal on.</b> As process number 1 it is also not ended by it. uvicorn takes new requests as if nothing had happened.', s + 1); }
    L.mk.push({ x: kill, t: 'SIGKILL', k: 'bad' }); L.req[0].b = Math.min(L.req[0].b, kill); if (!ex || last >= g) L.req[0].k = !ex && done <= kill ? 'on' : 'bad';
    snap(`<b>At ${kill} s the patience is over and SIGKILL comes.</b> No program can handle it. ${ex ? 'The request is cut off in the middle.' : 'Every request that runs now is cut off, and the lifespan never closes anything.'}`, kill,
      { foot: ex ? `The request needed ${last} s, the platform gave ${g}` : `${g} s wasted, then a hard end`, fk: 'bad' });
    return fr;
  }
});

/* =====================================================================================================
   Production 2.3  replacing a version: the balancer learns late
   ===================================================================================================== */
PPV.lanes('pyrollout', {
  title: 'The moment of the change',
  sub: 'One old copy is replaced by a new one. The load balancer hears about each change a little late. Choose the order, how late it is, and how long the old copy keeps serving after the stop signal.',
  params: [
    { k: 'boot', label: 'The new copy starts in (s)', min: 1, max: 5, v: 2 },
    { k: 'late', label: 'The balancer learns after (s)', min: 0, max: 4, v: 2 },
    { k: 'duck', label: 'The old copy serves on for (s)', min: 0, max: 6, v: 0 },
    { k: 'first', label: 'Start the new one before stopping the old one', type: 'check', v: true }
  ],
  tips: [
    { t: 'Stop first: nobody serves while the new one starts.', set: { first: false, duck: 0 }, play: true },
    { t: 'New one first, but the old one is gone before the balancer knows.', set: { first: true, late: 2, duck: 0 }, play: true },
    { t: 'The old one serves a little longer.', set: { first: true, late: 2, duck: 3 }, play: true }
  ],
  H: 340,
  frames(p) {
    const boot = +p.boot, late = +p.late, duck = +p.duck, s = 1, fr = [];
    const stop = p.first ? s + boot : s, ready = p.first ? s + boot : s + boot, closed = stop + duck, moved = Math.max(stop, ready) + late;
    const max = Math.max(moved, closed, ready) + 2.5, gapA = closed, gapB = moved, gap = Math.max(0, gapB - gapA);
    const L = { old: [{ a: 0, b: stop, k: 'good', t: 'serves' }], nw: [], lb: [{ a: 0, b: moved, k: 'on', t: 'to the old one' }], u: [] };
    const cut = (bars, now) => bars.filter(b => b.a <= now).map(b => ({ ...b, b: Math.max(b.a + 0.08, Math.min(b.b, Math.max(now, b.a + 0.08))) })).map(b => b.b - b.a < 0.9 ? { ...b, t: '' } : b);
    if (duck) L.old.push({ a: stop, b: closed, k: 'wait', t: 'still serves' });
    L.nw.push({ a: p.first ? s : s, b: ready, k: 'wait', t: 'starts' }, { a: ready, b: max, k: 'good', t: 'serves' });
    L.lb.push({ a: moved, b: max, k: 'good', t: 'to the new one' });
    if (gap) L.u.push({ a: 0, b: gapA, k: 'good', t: 'fine' }, { a: gapA, b: gapB, k: 'bad', t: 'errors' }, { a: gapB, b: max, k: 'good', t: 'fine' }); else L.u.push({ a: 0, b: max, k: 'good', t: 'fine' });
    const snap = (say, now, o = {}) => fr.push({ say, now, max, lanes: [{ n: 'old copy', bars: cut(L.old, now) }, { n: 'new copy', bars: cut(L.nw, now) }, { n: 'balancer sends', bars: cut(L.lb, now) }, { n: 'users see', bars: cut(L.u, now) }], ...o });
    snap('<b>One copy serves, and the balancer sends everything to it.</b> A new version has just been built.', 0.9);
    if (!p.first) snap('<b>The old copy gets the stop signal first.</b> Its place will be taken by the new one, which only begins to start.', stop);
    snap(`<b>At ${ready} s the new copy answers its readiness check.</b> ${p.first ? 'Only now may the old one be stopped.' : duck >= boot ? 'The old one still served, so by luck there was no hole.' : `For ${boot - duck} s nobody was there.`}`, ready);
    if (p.first) snap(duck ? `<b>The old copy gets SIGTERM and goes on serving for ${duck} s.</b> It closes each connection after its answer, so that clients come back over the balancer.` : '<b>The old copy gets SIGTERM and closes its port.</b> The balancer does not know that yet.', stop + 0.1);
    if (late) snap(`<b>For ${late} s the balancer still works with its old list.</b> ${gap ? 'Requests go to a closed port.' : 'That is harmless, since the old copy is still there.'}`, Math.max(stop, ready) + late * 0.6);
    snap(`<b>At ${moved} s everything goes to the new copy.</b>`, moved + 0.5);
    snap(gap ? `<b>Users saw errors for ${gap} s.</b> ${p.first ? `${late} s of serving on would have closed the gap.` : late ? 'The order was wrong, and the late balancer made it longer.' : 'The order was wrong.'}` : '<b>No request was lost.</b> At every moment the place to which the balancer sent was open.', max, { foot: gap ? `${gap} s of errors` : 'Not a single error', fk: gap ? 'bad' : 'good' });
    return fr;
  }
});

/* =====================================================================================================
   Production 3.1  Django fetch modes: who asks the database when a relation is touched
   ===================================================================================================== */
PPV.cards('pyfetchmodes', {
  title: 'One loop, three fetch modes',
  sub: 'The loop prints the author of each book. The books were loaded without their authors. Choose how many books there are, how many different authors, and the fetch mode.',
  params: [
    { k: 'n', label: 'Books in the list', min: 1, max: 6, v: 4 },
    { k: 'a', label: 'Different authors', min: 1, max: 4, v: 2 },
    { k: 'way', label: 'The books are loaded with', type: 'select', v: 'one', opts: [['one', 'FETCH_ONE, the default'], ['peers', 'FETCH_PEERS'], ['raise', 'FETCH_RAISE'], ['join', "select_related('author')"]] }
  ],
  tips: [
    { t: 'The default asks again for every book.', set: { way: 'one', n: 6, a: 2 }, play: true },
    { t: 'The first book asks for all of them.', set: { way: 'peers', n: 6, a: 4 }, play: true },
    { t: 'A forbidden query becomes an error.', set: { way: 'raise', n: 4 }, play: true },
    { t: 'The JOIN brings everything at once.', set: { way: 'join', n: 6 }, play: true }
  ],
  H: 420,
  frames(p) {
    const n = +p.n, A = Math.min(+p.a, n), way = p.way, fr = [], names = ['Lem', 'Le Guin', 'Butler', 'Borges'];
    const au = i => i % A, has = Array(n).fill(false), Q = [], out = [];
    const snap = (say, i, ex = {}) => fr.push({ say, cols: [
      { h: 'Books in memory', w: 1, items: has.map((h, j) => ({ t: `Book ${j + 1}, author_id ${au(j) + 1}`, s: h ? `author: ${names[au(j)]}` : 'author: not loaded', k: j === i ? 'on' : h ? 'good' : '' })) },
      { h: `Queries: ${Q.length}`, w: 1.1, items: Q.length > 7 ? [{ t: `${Q.length - 6} earlier ones`, k: 'dim' }, ...Q.slice(-6)] : Q.length ? Q.map(x => ({ ...x })) : [{ t: 'none yet', k: 'dim' }] },
      { h: 'Printed', w: 0.6, items: out.length ? out.map(t => ({ t })) : [{ t: 'nothing', k: 'dim' }] }], ...ex });
    snap('<b>The loop is about to start.</b> A QuerySet sends nothing until somebody reads it.', -1);
    Q.push({ t: way === 'join' ? 'books JOIN authors' : 'all books', s: `${n} ${n === 1 ? 'row' : 'rows'}`, k: 'on' });
    if (way === 'join') has.fill(true);
    snap(way === 'join' ? '<b>One query brings the books together with their authors.</b> Each row is wider, and nothing is missing.' : `<b>One query brings ${n} ${n === 1 ? 'book' : 'books'}.</b> Each one knows the number of its author, and not the name.`, -1);
    for (let i = 0; i < n; i++) {
      Q.forEach(q => { q.k = ''; });
      if (!has[i]) {
        if (way === 'raise') { Q.push({ t: 'refused', s: 'FieldFetchBlocked', k: 'bad' }); snap(`<b>Book ${i + 1} has no author loaded, and the mode forbids to fetch it.</b> The view stops with an error instead of becoming slow in silence.`, i, { foot: 'Add select_related and it works', fk: 'bad' }); return fr; }
        if (way === 'one') { has[i] = true; Q.push({ t: `author ${au(i) + 1}`, s: `only for book ${i + 1}`, k: 'bad' }); snap(`<b>Book ${i + 1} has no author loaded, so one query fetches one author.</b> ${i >= A ? 'This author was fetched before for another book, and nobody looks there.' : 'The other books get nothing from it.'}`, i); }
        else { has.fill(true); Q.push({ t: `authors ${Array.from({ length: A }, (_, j) => j + 1).join(', ')}`, s: 'for all books of this list', k: 'good' }); snap(`<b>Book ${i + 1} has no author loaded, and it asks for its peers as well.</b> One query fills in all ${n} books.`, i); }
      }
      out.push(names[au(i)]);
      if (way !== 'one' || i === n - 1) snap(`<b>"${names[au(i)]}" is printed.</b> ${way === 'one' ? 'It was fetched a moment ago.' : 'It was in memory already.'}`, i);
    }
    snap(way === 'one' ? `<b>${n + 1} queries for ${n} ${n === 1 ? 'book' : 'books'}.</b> With 200 books it would be 201.` : way === 'peers' ? '<b>Two queries, however long the list is.</b> Nobody had to write down which relation is needed.' : '<b>One query.</b> You had to know in advance that the author is needed.', -1, { foot: `${Q.length} ${Q.length === 1 ? 'query' : 'queries'} for ${n} ${n === 1 ? 'book' : 'books'}`, fk: way === 'one' && n > 1 ? 'bad' : 'good' });
    return fr;
  }
});

/* =====================================================================================================
   Production 3.1  a cached value runs out while many people want it
   ===================================================================================================== */
PPV.lanes('pycacheherd', {
  title: 'The moment the value runs out',
  sub: 'A popular value has just expired. Several visitors arrive one after the other. Choose how many, how long it takes to build the value again, and what the code does.',
  params: [
    { k: 'n', label: 'Visitors', min: 2, max: 6, v: 5 },
    { k: 'd', label: 'Seconds to build the value', min: 1, max: 5, v: 3 },
    { k: 'way', label: 'When the value is not fresh', type: 'select', v: 'plain', opts: [['plain', 'everybody builds it'], ['lock', 'one builds, the others wait'], ['old', 'one builds, the others get the old one']] }
  ],
  tips: [
    { t: 'Everybody builds the same thing.', set: { way: 'plain', n: 6, d: 4 }, play: true },
    { t: 'A lock protects the database, not the patience.', set: { way: 'lock', n: 6, d: 4 }, play: true },
    { t: 'The old value is good enough for a moment.', set: { way: 'old', n: 6, d: 4 }, play: true }
  ],
  H: 440,
  frames(p) {
    const n = +p.n, d = +p.d, way = p.way, gap = 0.5, fr = [], at = i => i * gap;
    const V = Array.from({ length: n }, (_, i) => {
      const a = at(i);
      if (way === 'plain') return a >= d ? { a, b: a, k: 'hit' } : { a, b: a + d, k: 'build' };
      if (i === 0) return { a, b: d, k: 'build' };
      if (a >= d) return { a, b: a, k: 'hit' };
      return way === 'lock' ? { a, b: d, k: 'wait' } : { a, b: a, k: 'old' };
    });
    const max = Math.max(...V.map(v => v.b), at(n - 1)) + 1, builds = V.filter(v => v.k === 'build').length;
    const view = now => V.map((v, i) => ({ n: `visitor ${i + 1}`,
      bars: v.a <= now && v.b > v.a ? [{ a: v.a, b: Math.max(v.a + 0.15, Math.min(now, v.b)), k: v.k === 'build' ? 'bad' : 'wait', t: now - v.a > 0.9 ? (v.k === 'build' ? 'builds it' : 'waits') : '' }] : [],
      marks: now >= v.b && v.a <= now ? [{ x: v.b + (v.b > v.a ? 0.15 : 0), t: v.k === 'old' ? 'old value' : 'has it', k: v.k === 'old' ? 'wait' : 'good' }] : [] }));
    const load = now => V.filter(v => v.k === 'build' && v.a <= now && now < v.b).length;
    const push = (say, now, ex = {}) => fr.push({ say, now, max, lanes: view(now), foot: `The database builds it ${load(now)} ${load(now) === 1 ? 'time' : 'times'} at this moment`, fk: load(now) > 1 ? 'bad' : 'good', ...ex });
    V.forEach((v, i) => push(v.k === 'build' ? (i === 0 ? `<b>Visitor 1 finds nothing fresh and starts to build.</b> It will take ${d} s. ${way === 'plain' ? 'Nobody else knows about it.' : 'It has set a mark in the cache: I am on it.'}` : `<b>Visitor ${i + 1} finds nothing either and starts the same work.</b> The database now does it ${load(v.a)} times at once, and in real life each one gets slower by that.`)
      : v.k === 'wait' ? `<b>Visitor ${i + 1} sees the mark and waits.</b> The database is spared. The visitor is not.`
        : v.k === 'old' ? `<b>Visitor ${i + 1} sees the mark and takes the old value.</b> It is a little out of date, and it is there at once.` : `<b>Visitor ${i + 1} finds the new value in the cache.</b>`, v.a + 0.02));
    push(`<b>At ${d} s the new value is in the cache.</b> ${way === 'plain' && builds > 1 ? `The other ${builds - 1} ${builds === 2 ? 'goes' : 'go'} on building something that already exists.` : way === 'lock' && n > 1 ? 'All who waited read it now.' : 'The next visitor will get it.'}`, d + 0.02);
    const worst = Math.max(...V.map(v => v.b - v.a)), waits = V.filter(v => v.b > v.a).length;
    push(way === 'plain' ? `<b>The value was built ${builds} times and is needed once.</b> With 500 visitors in ${d} s the database would get 500 of these.` : way === 'lock' ? `<b>Built once, and ${waits} ${waits === 1 ? 'visitor' : 'visitors'} had to wait up to ${worst} s.</b>` : '<b>Built once, and only the first visitor waited.</b> A background job could spare even him.', max - 0.02,
      { foot: `Built ${builds} ${builds === 1 ? 'time' : 'times'}, ${waits} of ${n} had to wait`, fk: builds > 1 ? 'bad' : 'good' });
    return fr;
  }
});

/* =====================================================================================================
   Production 3.1  three calls to partners in one async view
   ===================================================================================================== */
PPV.lanes('pygather', {
  title: 'Three letters, one afternoon',
  sub: 'The view needs answers from three partners. Choose how long each one takes and how the view asks. In the third way the price can only be asked when the stock is known.',
  params: [
    { k: 'a', label: 'Stock answers after (s)', min: 1, max: 5, v: 2 },
    { k: 'b', label: 'Price answers after (s)', min: 1, max: 5, v: 3 },
    { k: 'c', label: 'Rating answers after (s)', min: 1, max: 5, v: 1 },
    { k: 'way', label: 'The view', type: 'select', v: 'one', opts: [['one', 'await, await, await'], ['all', 'asyncio.gather of all three'], ['dep', 'price needs stock, rating beside them']] },
    { k: 'lim', label: 'Gives up on the rating after (s), 6 = never', min: 1, max: 6, v: 6 }
  ],
  tips: [
    { t: 'Three times await: the times add up.', set: { way: 'one', a: 2, b: 3, c: 4, lim: 6 }, play: true },
    { t: 'gather: only the slowest one counts.', set: { way: 'all', a: 2, b: 3, c: 4, lim: 6 }, play: true },
    { t: 'A chain inside: two steps cannot be shortened.', set: { way: 'dep', a: 2, b: 3, c: 4, lim: 6 }, play: true },
    { t: 'The rating is slow and not important, so leave without it.', set: { way: 'all', a: 1, b: 2, c: 5, lim: 2 }, play: true }
  ],
  H: 330,
  frames(p) {
    const T = [+p.a, +p.b, +p.c], N = ['stock', 'price', 'rating'], way = p.way, lim = +p.lim, cut = lim < 6 && lim < T[2], fr = [];
    const S = way === 'one' ? [0, T[0], T[0] + T[1]] : way === 'all' ? [0, 0, 0] : [0, T[0], 0], E = S.map((s, i) => s + (i === 2 && cut ? lim : T[i]));
    const end = Math.max(...E), max = end + 1, sum = T[0] + T[1] + (cut ? lim : T[2]);
    const view = now => [...N.map((x, i) => ({ n: x, bars: S[i] <= now ? [{ a: S[i], b: Math.max(S[i] + 0.1, Math.min(now, E[i])), k: i === 2 && cut && now >= E[i] ? 'bad' : now >= E[i] ? 'good' : 'on', t: now - S[i] > 0.7 ? (now >= E[i] ? (i === 2 && cut ? 'given up' : 'answer') : 'waits') : '' }] : [] })),
      { n: 'visitor', bars: [{ a: 0, b: Math.max(0.1, now), k: now >= end ? 'good' : 'wait', t: now > 1 ? (now >= end ? 'has the page' : 'waits') : '' }] }];
    const push = (say, now, ex = {}) => fr.push({ say, now, max, lanes: view(now), ...ex });
    push(way === 'one' ? '<b>The view asks for the stock and waits.</b> The other two questions have not been sent yet.' : way === 'all' ? '<b>The view sends all three questions at once.</b> Then it waits for the answers together.' : '<b>The view asks for stock and rating at once.</b> The question for the price needs the answer about the stock.', 0.05);
    [...new Set(E)].sort((x, y) => x - y).forEach(t => {
      const done = N.filter((_, i) => E[i] === t), next = N.filter((_, i) => S[i] === t && t > 0), quit = cut && E[2] === t, got = done.filter(x => !(quit && x === 'rating'));
      push(`<b>At ${t} s ${got.length ? `${got.join(' and ')} ${got.length === 1 ? 'has' : 'have'} answered` : 'the time for the rating is over'}.</b> ${quit && got.length ? 'The time for the rating is over, and the page will be shown without it. ' : ''}${next.length ? `Now the view asks for the ${next.join(' and ')}.` : t === end ? 'Nothing is open any more.' : 'The view waits for the rest.'}`, t);
    });
    push(end < sum ? `<b>The page was ready after ${end} s instead of ${sum} s.</b> The partners were not faster. They only worked at the same time.` : `<b>The page was ready after ${end} s, the sum of all three.</b> ${way === 'one' ? 'The view was async and still did one thing after the other.' : ''}`, end + 0.5,
      { foot: `${end} s for the visitor, ${sum} s of waiting in total`, fk: end < sum ? 'good' : 'bad' });
    return fr;
  }
});

/* =====================================================================================================
   Production 3.1  opening, keeping and sharing database connections
   ===================================================================================================== */
PPV.cards('pyconnuse', {
  title: 'Who opens the line to the database?',
  sub: 'Requests come in groups. Each needs a connection for a moment. Choose the setting, how many requests run together, and see how many connections are opened and how many exist at the same time.',
  params: [
    { k: 'g', label: 'Requests at the same time', min: 1, max: 6, v: 4 },
    { k: 'r', label: 'Groups, one after the other', min: 1, max: 4, v: 3 },
    { k: 'way', label: 'Setting', type: 'select', v: 'none', opts: [['none', 'nothing set, close after each request'], ['age', 'WSGI threads with CONN_MAX_AGE'], ['pool', 'a pool with at most 3']] }
  ],
  tips: [
    { t: 'Nothing set: a new connection for each request.', set: { way: 'none', g: 4, r: 3 }, play: true },
    { t: 'Each thread keeps its own.', set: { way: 'age', g: 4, r: 3 }, play: true },
    { t: 'A pool: more requests than connections.', set: { way: 'pool', g: 6, r: 3 }, play: true }
  ],
  H: 420,
  frames(p) {
    const g = +p.g, r = +p.r, way = p.way, lim = way === 'pool' ? 3 : 99, fr = []; let opened = 0, most = 0, con = [], req = [];
    const snap = (say, ex = {}) => fr.push({ say, cols: [
      { h: 'Requests now', w: 1, items: req.length ? req.map(x => ({ ...x })) : [{ t: 'quiet', k: 'dim' }] },
      { h: 'Open connections', w: 1, items: con.length ? con.map(x => ({ t: `connection ${x.id}`, s: x.busy ? 'in use' : 'open, waiting for work', k: x.busy ? 'on' : 'good' })) : [{ t: 'none', k: 'dim' }] },
      { h: 'Counted', w: 0.9, items: [{ t: `${opened} opened so far`, s: 'each costs a handshake and a login', k: opened > 6 ? 'bad' : '' }, { t: `${most} at the same time`, s: 'PostgreSQL allows 100' }] }], ...ex });
    snap('<b>Nobody is there, and Django has no connection.</b> It opens one when the first query is sent.');
    for (let k = 1; k <= r; k++) {
      let fresh = 0; const use = Math.min(g, lim);
      for (let i = 0; i < use; i++) if (con[i]) con[i].busy = true; else { con.push({ id: ++opened, busy: true }); fresh++; }
      most = Math.max(most, con.length);
      req = Array.from({ length: g }, (_, i) => ({ t: `request ${(k - 1) * g + i + 1}`, s: i < use ? 'runs its query' : 'waits for a connection', k: i < use ? 'on' : 'wait' }));
      snap(`<b>Group ${k}: ${g} ${g === 1 ? 'request needs' : 'requests need'} the database.</b> ${fresh ? `${fresh} new ${fresh === 1 ? 'connection is' : 'connections are'} opened.` : 'All of them find a connection that is already open.'}${g > use ? ` ${g - use} must wait a moment for one of the 3.` : ''}`);
      if (g > use) { req = req.map((x, i) => i < use ? { t: x.t, s: 'done, gave it back', k: 'good' } : { t: x.t, s: 'runs its query', k: 'on' }); con.forEach((c, i) => { c.busy = i < g - use; }); snap('<b>The first ones give their connection back, and the others take it.</b> No new one was opened.'); }
      req = []; if (way === 'none') con = []; else con.forEach(c => { c.busy = false; });
      snap(way === 'none' ? '<b>The requests are done, and all connections are closed.</b> The next group starts from zero.' : `<b>The requests are done, and ${con.length} ${con.length === 1 ? 'connection stays' : 'connections stay'} open.</b> ${way === 'age' ? 'Each belongs to one thread of the server.' : 'They belong to the pool, and anyone may borrow them.'}`);
    }
    snap(way === 'none' ? `<b>${opened} connections for ${g * r} requests.</b> A short query can take less time than opening the line.` : `<b>${opened} ${opened === 1 ? 'connection' : 'connections'} for ${g * r} requests.</b> ${way === 'pool' ? 'And never more than 3, whatever happens.' : 'The number of threads is the upper limit. Under ASGI there is no such limit.'}`,
      { foot: `${opened} opened, at most ${most} at once`, fk: way === 'none' && r > 1 ? 'bad' : 'good' });
    return fr;
  }
});

/* =====================================================================================================
   Production 3.2  a changed CSS file and the memory of a browser
   ===================================================================================================== */
PPV.cards('pystatichash', {
  title: 'The new page with the old colours',
  sub: 'A visitor has been here before, and her browser remembers the CSS file. You change the colour from navy to teal and deploy. Choose how the file is named, how long browsers may keep it, and when she comes back.',
  params: [
    { k: 'way', label: 'Name of the file', type: 'select', v: 'plain', opts: [['plain', 'shop.css, always the same'], ['hash', 'with a hash of the content']] },
    { k: 'm', label: 'Browsers may keep it for (days)', min: 0, max: 30, v: 7 },
    { k: 'd', label: 'She comes back after (days)', min: 1, max: 30, v: 3 },
    { k: 'keep', label: 'Keep the files of the last release', type: 'check', v: true }
  ],
  tips: [
    { t: 'Same name, long memory: she sees the old colour.', set: { way: 'plain', m: 7, d: 3 }, play: true },
    { t: 'Same name, no memory: right, and loaded again each time.', set: { way: 'plain', m: 0, d: 3 }, play: true },
    { t: 'A new name for a new content: right and quick.', set: { way: 'hash', m: 30, d: 3, keep: true }, play: true },
    { t: 'The old file is gone, and an open page needs it.', set: { way: 'hash', m: 30, d: 3, keep: false }, play: true }
  ],
  H: 340,
  frames(p) {
    const hash = p.way === 'hash', m = +p.m, d = +p.d, fr = [], A = hash ? 'shop.e4d1.css' : 'shop.css', B = hash ? 'shop.6b7d.css' : 'shop.css';
    let srv = [{ t: A, s: 'navy' }], br = [], see = [{ t: 'nothing yet', k: 'dim' }], loads = 0;
    const snap = (say, ex = {}) => fr.push({ say, cols: [{ h: 'On the server', w: 1, items: srv.map(x => ({ ...x })) }, { h: 'In her browser', w: 1, items: br.length ? br.map(x => ({ ...x })) : [{ t: 'empty', k: 'dim' }] }, { h: 'She sees', w: 0.9, items: see.map(x => ({ ...x })) }], ...ex });
    snap(`<b>Release 1 is online.</b> The page asks for ${A}.`);
    br = [{ t: A, s: `navy, good for ${m} ${m === 1 ? 'day' : 'days'}`, k: 'on' }]; see = [{ t: 'navy', s: 'correct', k: 'good' }]; loads = 1;
    snap(`<b>Her first visit loads the file.</b> The header Cache-Control allows the browser to keep it for ${m} ${m === 1 ? 'day' : 'days'}.`);
    br[0].k = ''; srv = hash ? [...(p.keep ? [{ t: A, s: 'navy, from release 1' }] : []), { t: B, s: 'teal', k: 'on' }] : [{ t: B, s: 'teal', k: 'on' }];
    snap(hash ? `<b>Release 2 is online.</b> The content is different, so the name is different. ${p.keep ? 'The old file stays for pages that are still open.' : 'The old file was thrown away.'}` : '<b>Release 2 is online under the same name.</b> Nobody tells her browser that the content has changed.');
    srv.forEach(x => { x.k = ''; });
    if (hash) { see = p.keep ? [{ t: 'open tab: navy', s: 'old page, old file, both fit', k: 'good' }] : [{ t: 'open tab: no style', s: '404 for the old file', k: 'bad' }];
      snap(p.keep ? '<b>A tab from yesterday loads the old file once more and gets it.</b> Old page and old file fit together.' : '<b>A tab from yesterday, or an old server during the deploy, still asks for the old name.</b> The answer is 404, and the page has no style.'); }
    const stale = !hash && d < m, ask = hash ? B : A;
    snap(`<b>After ${d} ${d === 1 ? 'day' : 'days'} she opens the shop again.</b> The new page asks for ${ask}. ${hash ? 'Her browser does not know this name.' : stale ? 'Her browser has a file with this name, and it is still allowed to use it.' : 'Her copy is too old, so the browser asks the server.'}`);
    if (!stale) { loads++; br = hash ? [{ t: A, s: 'navy, no longer used', k: 'dim' }, { t: B, s: 'teal', k: 'on' }] : [{ t: B, s: 'teal', k: 'on' }]; }
    see = [{ t: stale ? 'navy' : 'teal', s: stale ? 'the new page with old colours' : 'correct', k: stale ? 'bad' : 'good' }];
    const bad = stale || hash && !p.keep;
    snap(stale ? `<b>She sees the old colour for up to ${m - d} more ${m - d === 1 ? 'day' : 'days'}.</b> You see teal on your computer and do not understand the complaint.` : hash ? `<b>She sees the new colour at once.</b> And as long as nothing changes, the file is never loaded again.` : '<b>She sees the new colour.</b> The price is that a file with a short life is asked for again and again.', { foot: stale ? 'New page, old file' : bad ? 'Right for her, broken for open pages' : 'Page and file fit together', fk: bad ? 'bad' : 'good' });
    return fr;
  }
});

/* =====================================================================================================
   Production 3.2  which script may run under a Content Security Policy
   ===================================================================================================== */
PPV.cards('pycspgate', {
  title: 'The guest list for scripts',
  sub: 'Five scripts are in one page. Two of them came in through a comment of an attacker. Choose the policy, and the browser decides for each script whether it may run.',
  params: [
    { k: 'way', label: 'script-src', type: 'select', v: 'nonce', opts: [['none', 'no policy at all'], ['self', "'self'"], ['nonce', "'self' and a nonce"], ['inline', "'self' and 'unsafe-inline'"]] },
    { k: 'ro', label: 'Only report, do not block', type: 'check', v: false }
  ],
  tips: [
    { t: 'No policy: everything runs, also the foreign ones.', set: { way: 'none', ro: false }, play: true },
    { t: 'The nonce lets your own inline script in.', set: { way: 'nonce', ro: false }, play: true },
    { t: 'unsafe-inline opens the door for the comment too.', set: { way: 'inline', ro: false }, play: true },
    { t: 'Test mode: nothing is stopped, and you read what would be.', set: { way: 'nonce', ro: true }, play: true }
  ],
  H: 400,
  frames(p) {
    const S = [
      { t: '/static/shop.js', s: 'your file', bad: false, self: 1 }, { t: 'startShop()', s: 'your inline script, has the nonce', bad: false, nonce: 1, inl: 1 },
      { t: 'sendCookiesAway()', s: 'inline, from the comment', bad: true, inl: 1 }, { t: 'evil.example/x.js', s: 'foreign file, from the comment', bad: true }, { t: 'onclick="buy()"', s: 'your button, old style', bad: false, inl: 1 }];
    const w = p.way, ok = x => w === 'none' || !!x.self || w === 'nonce' && !!x.nonce || w === 'inline' && !!x.inl, st = [], fr = [], ro = p.ro && w !== 'none';
    const rule = { none: ['no header'], self: ["'self'"], nonce: ["'self'", "'nonce-r4nd0m'"], inline: ["'self'", "'unsafe-inline'"] }[w];
    const snap = (say, i, ex = {}) => fr.push({ say, cols: [
      { h: 'Scripts in the page', w: 1.15, items: S.map((x, j) => ({ t: x.t, s: x.s, k: j === i ? 'on' : j < st.length ? '' : 'dim' })) },
      { h: 'The list', w: 0.75, items: rule.map(t => ({ t, mono: true })).concat(ro ? [{ t: 'report only', k: 'wait' }] : []) },
      { h: 'The browser', w: 0.85, items: st.length ? st.map(x => ({ ...x })) : [{ t: 'has not decided', k: 'dim' }] }], ...ex });
    snap(w === 'none' ? '<b>The page arrives without a policy.</b> The browser has no way to know what belongs to you.' : '<b>The page arrives with a policy in its header.</b> The header comes from your server. The comment cannot change it.', -1);
    S.forEach((x, i) => {
      const yes = ok(x), run = yes || ro;
      st.push({ t: yes ? 'runs' : ro ? 'runs, reported' : 'blocked', s: x.bad ? 'from the attacker' : 'from you', k: x.bad ? (run ? 'bad' : 'good') : run ? 'good' : 'wait' });
      const why = w === 'none' ? 'Without a list everybody may enter.' : x.self ? 'It comes from your own address.' : x.inl ? (w === 'nonce' ? (x.nonce ? 'It carries the number that stands in the header of this answer.' : x.bad ? 'It has no nonce, and the attacker cannot know it.' : 'An attribute cannot carry a nonce, so it must move into a file.') : w === 'inline' ? 'unsafe-inline allows every script that stands inside the page, whoever wrote it.' : 'Scripts inside the page are not on the list.') : 'Its address is not on the list.';
      snap(`<b>${x.t} ${yes ? 'may run' : ro ? 'would be blocked' : 'is blocked'}.</b> ${why}${ro && !yes ? ' In test mode it runs all the same, and a report is sent.' : ''}`, i);
    });
    const evil = S.filter(x => x.bad && (ok(x) || ro)).length, own = S.filter(x => !x.bad && !ok(x) && !ro).length;
    snap(evil ? `<b>${evil} of the 2 foreign scripts ran.</b> ${ro ? 'Test mode protects nobody. It shows you what to repair before you switch on.' : 'They can do everything that your own code can do on this page.'}` : `<b>None of the foreign scripts ran.</b> ${own ? `${own} of your own ${own === 1 ? 'was' : 'were'} stopped too, and you have to ${w === 'nonce' ? 'move it into a file' : `move ${own === 1 ? 'it' : 'them'} into a file${w === 'self' ? ' or use a nonce' : ''}`}.` : ''}`, -1, { foot: evil ? `Foreign scripts that ran: ${evil} of 2` : `Foreign scripts: 0 of 2, your own to repair: ${own}`, fk: evil ? 'bad' : 'good' });
    return fr;
  }
});

/* =====================================================================================================
   Production 3.2  a quick migration that waits for a slow report
   ===================================================================================================== */
PPV.lanes('pymiglock', {
  title: 'One slow reader, one quick change, and everybody behind it',
  sub: 'A report has begun to read the table. A migration wants to change the table, which takes no time. Visitors arrive every second. Choose how long the report still needs and how long the migration may wait.',
  params: [
    { k: 'r', label: 'The report ends at (s)', min: 2, max: 10, v: 7 },
    { k: 'lt', label: 'lock_timeout (s), 0 = none', min: 0, max: 4, v: 0 },
    { k: 'n', label: 'Visitors', min: 1, max: 4, v: 4 }
  ],
  tips: [
    { t: 'Without a limit the whole site waits for the report.', set: { r: 9, lt: 0, n: 4 }, play: true },
    { t: 'The migration gives up after a second.', set: { r: 9, lt: 1, n: 4 }, play: true },
    { t: 'Without a report nobody would have noticed.', set: { r: 2, lt: 0, n: 4 }, play: true }
  ],
  H: 420,
  frames(p) {
    const r = +p.r, lt = +p.lt, n = +p.n, m = 1, gives = lt > 0 && m + lt < r, free = gives ? m + lt : r, fr = [];
    const V = Array.from({ length: n }, (_, i) => { const a = 1.5 + i; return { a, b: Math.max(a, free) }; });
    const max = Math.max(r, ...V.map(v => v.b), free) + 1.5;
    const bar = (a, b, now, k, t, kd) => a > now ? [] : [{ a, b: Math.max(a + 0.12, Math.min(b, now)), k: now >= b ? kd || k : k, t: Math.min(b, now) - a > 1.1 ? t : '' }];
    const view = now => [{ n: 'report', bars: bar(0, r, now, 'on', 'reads') }, { n: 'migration', bars: bar(m, free, now, 'wait', 'waits'), marks: now >= free ? [{ x: free + 0.15, t: gives ? 'gave up' : 'done', k: gives ? 'bad' : 'good' }] : [] },
      ...V.map((v, i) => ({ n: `visitor ${i + 1}`, bars: v.b > v.a ? bar(v.a, v.b, now, 'bad', 'waits') : [], marks: now >= v.b && now >= v.a ? [{ x: v.b + 0.15, t: 'ok', k: 'good' }] : [] }))];
    const push = (say, now, ex = {}) => fr.push({ say, now, max, lanes: view(now), ...ex });
    push('<b>The report reads the table.</b> Others can read and write at the same time. Nobody notices it.', 0.6);
    push(`<b>At 1 s the migration asks for the table for itself alone.</b> It has to wait until the report is finished. ${lt ? `It has permission to wait ${lt} s.` : 'It will wait as long as it takes.'}`, m + 0.05);
    const ev = [...V.map((v, i) => ({ t: v.a, i })), { t: free, end: 1 }].sort((a, b) => a.t - b.t || (a.end ? -1 : 1));
    for (const e of ev) {
      if (e.end) push(gives ? `<b>At ${free} s the migration gives up.</b> The way is free again, and all who stood behind it go on. The deploy reports an error and tries again later.` : `<b>At ${free} s the report is finished, and the migration gets the table.</b> It needs a few milliseconds. Then all the others go on.`, free + 0.2);
      else { const v = V[e.i], w = v.b > v.a; push(w ? `<b>Visitor ${e.i + 1} only wants to read, and he has to wait.</b> The report would not disturb him. The migration stands before him in the queue.` : `<b>Visitor ${e.i + 1} is served at once.</b> Nothing stands in his way.`, v.a + 0.1); }
    }
    const worst = Math.max(...V.map(v => v.b - v.a)), cnt = V.filter(v => v.b > v.a).length, f = x => Math.round(x * 10) / 10;
    push(cnt ? `<b>${cnt} ${cnt === 1 ? 'visitor' : 'visitors'} waited, the longest ${f(worst)} s.</b> ${gives ? 'Without the limit it would have been until the report ended.' : 'The migration itself was quick. Waiting for its turn stopped the site.'}` : '<b>Nobody had to wait.</b>', max - 0.05, { foot: gives ? `Longest wait ${f(worst)} s, migration must be repeated` : `Longest wait ${f(worst)} s, migration done`, fk: worst > 2 ? 'bad' : 'good' });
    return fr;
  }
});

/* =====================================================================================================
   Production 3.2  the old and the new code on the same table
   ===================================================================================================== */
PPV.cards('pydeploysteps', {
  title: 'Two versions, one table',
  sub: 'While a deploy runs, both versions of the code work on the same table. Choose the change and the way, and watch whether both can live with every state of the table.',
  params: [
    { k: 'ch', label: 'The change', type: 'select', v: 'del', opts: [['add', 'add the column pages, not empty'], ['del', 'remove the column blurb'], ['ren', 'rename blurb to summary']] },
    { k: 'way', label: 'The way', type: 'select', v: 'once', opts: [['once', 'one migration, then the code'], ['steps', 'in small steps']] }
  ],
  tips: [
    { t: 'Remove at once: the old code asks for a column that is gone.', set: { ch: 'del', way: 'once' }, play: true },
    { t: 'Remove in steps: first from the code, much later from the table.', set: { ch: 'del', way: 'steps' }, play: true },
    { t: 'Add with default only: the old code cannot write any more.', set: { ch: 'add', way: 'once' }, play: true },
    { t: 'A rename is an add, a copy and a removal.', set: { ch: 'ren', way: 'steps' }, play: true }
  ],
  H: 340,
  frames(p) {
    const off = { t: 'not running', k: 'dim' }, ok = s => ({ t: 'works', s, k: 'good' }), no = s => ({ t: 'breaks', s, k: 'bad' }), B = ['id', 'title', 'blurb'];
    const X = {
      'add once': [[['id', 'title'], ok('writes title'), off, 'Version 1 is running.', 'The table fits its code.'],
        [['id', 'title', 'pages, no default'], no('writes a row without pages'), off, 'The migration adds the column with default=0.', 'Django gives the old rows a 0 and then takes the default away from the table. Version 1 does not send pages, and the database refuses.'],
        [['id', 'title', 'pages, no default'], off, ok('writes pages'), 'Now version 2 is running everywhere.', 'All is well again. In between nobody could save a book.']],
      'add steps': [[['id', 'title'], ok('writes title'), off, 'Version 1 is running.', 'The table fits its code.'],
        [['id', 'title', 'pages, default 0'], ok('the table fills in 0'), off, 'The migration adds the column with db_default=0.', 'The default stays in the table, so a row without pages gets a 0.'],
        [['id', 'title', 'pages, default 0'], ok('the table fills in 0'), ok('writes pages'), 'Both versions run side by side.', 'Each of them can read and write.'],
        [['id', 'title', 'pages, default 0'], off, ok('writes pages'), 'Version 1 is gone.', 'Nothing has to be cleaned up. The default may stay.']],
      'del once': [[B, ok('uses blurb'), off, 'Version 1 is running.', 'It reads all columns by name, also those that no page shows.'],
        [['id', 'title'], no('SELECT ... blurb'), off, 'The migration drops the column.', 'Version 1 is still running, and each of its queries names blurb. Every page with books fails.'],
        [['id', 'title'], off, ok('does not know blurb'), 'Now version 2 is running everywhere.', 'The errors stop when the last old copy is gone.']],
      'del steps': [[B, ok('uses blurb'), off, 'Version 1 is running.', 'It reads all columns by name.'],
        [['id', 'title', 'blurb, default empty'], ok('uses blurb'), off, 'Release A gives the column a default in the table.', 'Nobody needs it yet. The next version will.'],
        [['id', 'title', 'blurb, default empty'], ok('uses blurb'), ok('does not send blurb'), 'Release B removes the field from the code only.', 'SeparateDatabaseAndState tells Django that it is gone and leaves the table alone. Both versions work.'],
        [['id', 'title', 'blurb, default empty'], off, ok('does not send blurb'), 'Version 1 is gone.', 'Wait some days. As long as the column is there, you can go back.'],
        [['id', 'title'], off, ok('does not miss it'), 'Release C drops the column.', 'Nobody asks for it any more.']],
      'ren once': [[B, ok('uses blurb'), off, 'Version 1 is running.', 'It knows the name blurb.'],
        [['id', 'title', 'summary'], no('blurb does not exist'), off, 'The migration renames the column.', 'For version 1 it is as if the column had been deleted.'],
        [['id', 'title', 'summary'], off, ok('uses summary'), 'Now version 2 is running everywhere.', 'The errors stop with the last old copy.']],
      'ren steps': [[B, ok('uses blurb'), off, 'Version 1 is running.', 'It knows the name blurb.'],
        [['id', 'title', 'blurb', 'summary, default'], ok('uses blurb'), off, 'Release A adds the new column beside the old one.', 'With a default in the table, so that version 1 can go on writing.'],
        [['id', 'title', 'blurb', 'summary, default'], ok('uses blurb'), ok('writes both, reads blurb'), 'Version 2 writes into both and still reads the old one.', 'What version 1 writes is only in blurb, so nobody may trust summary yet.'],
        [['id', 'title', 'blurb', 'summary, filled'], off, ok('writes both, reads blurb'), 'Version 1 is gone, and a job copies the old rows.', 'In groups of some thousand. Afterwards both columns are equal.'],
        [['id', 'title', 'blurb', 'summary, filled'], off, ok('then reads summary'), 'Release B reads the new column, and release C stops writing the old one.', 'Each of them can live with the one before.'],
        [['id', 'title', 'summary, filled'], off, ok('uses summary'), 'Release D drops the old column.', 'Four releases for a better name. Often the old name is good enough, with db_column in the model.']]
    }[`${p.ch} ${p.way}`];
    const fr = X.map(([tb, a, b, h, t], i) => ({ say: `<b>${h}</b> ${t}`, cols: [
      { h: 'Columns of the table', w: 1.1, items: tb.map(c => ({ t: c, k: i && !X[i - 1][0].includes(c) ? 'on' : '' })) }, { h: 'Version 1', w: 1, items: [a] }, { h: p.way === 'steps' ? 'Newer version' : 'Version 2', w: 1, items: [b] }] }));
    const bad = X.some(x => x[1].k === 'bad' || x[2].k === 'bad'), l = fr[fr.length - 1];
    fr.push({ ...l, say: bad ? '<b>Everything works at the end, and in the middle the site was broken.</b> A test at the end would find nothing.' : '<b>At no moment did a running version meet a table that it could not use.</b>', foot: bad ? 'Broken while the deploy was running' : 'Every state fits every running version', fk: bad ? 'bad' : 'good' });
    return fr;
  }
});
