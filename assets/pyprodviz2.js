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
