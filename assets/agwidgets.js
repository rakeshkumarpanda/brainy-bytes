/* ===== AI Agents and Agentic Workflows animations.
   Every animation is a step by step trace built on MLZ.trace (assets/mlwidgets.js). It starts empty. Each press of
   Step adds one piece of the picture and explains it in plain words under the picture, and assets/voiceteach.js
   reads that line aloud when the voice is on. Reset puts every setting back. CYP (assets/cywidgets4.js) draws
   faces and banners. Every model, tool and server shown here is a tiny made up simulation inside the page, so
   nothing is sent anywhere. ===== */
const AGZ = (() => {
  const { D } = MLZ;
  /* a row of stage boxes. st[i] is '', 'cur', 'hit' (problem), 'ok' (done), 'warn' or 'off'. Returns the x centres */
  function stages(z, names, y, st = [], o = {}) {
    const c = z.col, n = names.length, gap = o.gap || 12, x0 = o.x0 || 16, w = ((o.w || z.W - 32) - gap * (n - 1)) / n, h = o.h || 58;
    const xs = [];
    names.forEach((nm, i) => {
      const x = x0 + i * (w + gap), s = st[i] || '';
      const fill = s === 'hit' ? CYP.tint(z, 'red', 0.3) : s === 'ok' ? CYP.tint(z, 'green', 0.3) : s === 'cur' ? CYP.tint(z, 'blue', 0.22) : s === 'warn' ? CYP.tint(z, 'orange', 0.3) : c.surf;
      MLZ.rr(z.g, x, y, w, h, 10, { fill, stroke: s && s !== 'off' ? c.cv : c.line, w: s && s !== 'off' ? 2.2 : 1.3, dash: s === 'off' ? [5, 4] : undefined });
      const lines = String(nm).split('\n');
      lines.forEach((ln, k) => D.text(z.g, ln, x + w / 2, y + h / 2 + 5 + (k - (lines.length - 1) / 2) * 16, { a: 'center', s: MLZ.fit(z.g, ln, w - 10, 12.5, { b: true }), b: true, c: s === 'off' ? c.ink2 : c.ink }));
      if (i < n - 1 && !o.noArrow) D.arrow(z.g, x + w + 1, y + h / 2, x + w + gap - 1, y + h / 2, c.line, 1.4);
      xs.push(x + w / 2);
    });
    return xs;
  }
  /* a soft panel with a title and wrapped text */
  function panel(z, x, y, w, h, title, text, col) {
    const c = z.col;
    MLZ.rr(z.g, x, y, w, h, 10, { fill: col ? CYP.tint(z, col, 0.16) : c.surf, stroke: c.line, w: 1.2 });
    let yy = y + 20;
    if (title) { D.text(z.g, title, x + 10, yy, { s: MLZ.fit(z.g, title, w - 20, 12.5, { b: true }), b: true, c: c.ink }); yy += 18; }
    if (text) MLZ.wrap(z.g, text, x + 10, yy, w - 20, { s: 12, c: c.ink2 });
  }
  /* a graph of boxes. nodes: [{t, x, y, w, h}] (x, y is the centre). edges: [[a, b, label]]. hot: Set of node
     indexes to light up, done: Set of finished nodes, bad: Set of failed nodes, live: Set of edge indexes */
  function graph(z, nodes, edges, o = {}) {
    const c = z.col, hot = o.hot || new Set(), done = o.done || new Set(), bad = o.bad || new Set(), live = o.live || new Set();
    edges.forEach(([a, b, lb], i) => {
      const A = nodes[a], B = nodes[b];
      const dx = B.x - A.x, dy = B.y - A.y, L = Math.hypot(dx, dy) || 1;
      const ra = edgeCut(A, dx / L, dy / L), rb = edgeCut(B, -dx / L, -dy / L);
      const on = live.has(i);
      D.arrow(z.g, A.x + dx / L * ra, A.y + dy / L * ra, B.x - dx / L * rb, B.y - dy / L * rb, on ? c.cv : c.line, on ? 2.4 : 1.3);
      if (lb) {
        const mx = (A.x + B.x) / 2, my = (A.y + B.y) / 2, vert = Math.abs(dy) > Math.abs(dx) * 1.5;
        const g = z.g, tw = MLZ.tw(g, lb, { s: 10.5, b: on }) + 8, lx = vert ? mx + 6 : mx - tw / 2, ly = vert ? my - 8 : my - 17;
        MLZ.rr(g, lx, ly, tw, 15, 6, { fill: c.bg || c.surf });
        D.text(g, lb, lx + tw / 2, ly + 11, { a: 'center', s: 10.5, b: on, c: on ? c.ink : c.ink2 });
      }
    });
    nodes.forEach((n, i) => {
      const w = n.w || 110, h = n.h || 40;
      const fill = bad.has(i) ? CYP.tint(z, 'red', 0.3) : hot.has(i) ? CYP.tint(z, 'blue', 0.26) : done.has(i) ? CYP.tint(z, 'green', 0.26) : c.surf;
      MLZ.rr(z.g, n.x - w / 2, n.y - h / 2, w, h, 9, { fill, stroke: hot.has(i) || bad.has(i) ? c.cv : c.line, w: hot.has(i) ? 2.4 : 1.3, dash: n.dash ? [5, 4] : undefined });
      const lines = String(n.t).split('\n');
      lines.forEach((ln, k) => D.text(z.g, ln, n.x, n.y + 4 + (k - (lines.length - 1) / 2) * 14, { a: 'center', s: MLZ.fit(z.g, ln, w - 10, 12, { b: true }), b: true, c: c.ink }));
    });
  }
  function edgeCut(n, ux, uy) {
    const w = (n.w || 110) / 2 + 3, h = (n.h || 40) / 2 + 3;
    return Math.min(Math.abs(ux) > 1e-6 ? w / Math.abs(ux) : 1e9, Math.abs(uy) > 1e-6 ? h / Math.abs(uy) : 1e9);
  }
  /* chat style message cards stacked from y. items: [{who, text, col, mono}] Returns the y under the last card */
  function cards(z, items, x, y, w, o = {}) {
    const c = z.col, rh = o.rh || 34, gap = o.gap || 5, lw = o.lw || 112;
    items.forEach(it => {
      MLZ.rr(z.g, x, y, w, rh, 8, { fill: CYP.tint(z, it.col || 'blue', 0.18), stroke: CYP.tint(z, it.col || 'blue', 0.9), w: 1.2 });
      D.text(z.g, it.who, x + 10, y + rh / 2 + 4, { s: MLZ.fit(z.g, it.who, lw - 14, 12, { b: true }), b: true, c: c.ink });
      D.text(z.g, it.text, x + lw, y + rh / 2 + 4, { s: MLZ.fit(z.g, it.text, w - lw - 10, 12.5, { mono: it.mono }), mono: it.mono, c: c.ink });
      y += rh + gap;
    });
    return y;
  }
  /* a horizontal meter: value v of max, with a label on the left */
  function meter(z, x, y, w, label, v, max, col, txt) {
    const c = z.col, lw = 150;
    D.text(z.g, label, x, y + 13, { s: MLZ.fit(z.g, label, lw - 8, 12, { b: true }), b: true, c: c.ink });
    MLZ.rr(z.g, x + lw, y, w - lw, 18, 9, { fill: c.surf, stroke: c.line, w: 1 });
    const f = Math.max(0, Math.min(1, v / (max || 1)));
    if (f > 0) MLZ.rr(z.g, x + lw, y, Math.max(18, (w - lw) * f), 18, 9, { fill: col || c.cv });
    D.text(z.g, txt ?? String(v), x + w - 6, y + 13, { a: 'right', s: 11.5, b: true, c: f > 0.85 ? '#fff' : c.ink });
  }
  const pct = v => (Math.round(v * 1000) / 10).toFixed(1) + '%';
  const words = s => String(s).toLowerCase().replace(/[^a-z0-9 ]/g, ' ').split(/\s+/).filter(Boolean);
  return { stages, panel, graph, cards, meter, pct, words };
})();

/* =====================================================================================================
   Foundations 1.1  The parts of an agent: goal, model, tools, environment, harness and memory, for a chosen task
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { graph, panel } = AGZ;
  const { banner, face } = CYP;
  const TOOLBOX = [
    [/mail|email|reply|inbox|message/, ['search_inbox', 'draft_reply', 'send_email (needs your yes)'], 'your mailbox'],
    [/train|ticket|flight|bus|travel|trip|book/, ['search_trains', 'check_seats', 'book_ticket (needs your yes)'], 'the railway booking website'],
    [/bug|code|test|fix|repo|program/, ['read_file', 'edit_file', 'run_tests'], 'a copy of the code project in a sandbox'],
    [/pdf|report|summar|read|document|paper/, ['open_pdf', 'search_text', 'write_notes'], 'a folder of documents'],
    [/price|shop|buy|compare|cheap|order/, ['search_shops', 'compare_prices', 'place_order (needs your yes)'], 'online shops'],
    [/weather|rain|umbrella|temperature/, ['get_forecast'], 'a weather service']
  ];
  function kit(goal) {
    const g = goal.toLowerCase();
    for (const [re, tools, env] of TOOLBOX) if (re.test(g)) return { tools, env };
    return { tools: ['web_search', 'calculator'], env: 'the open web' };
  }
  const N = [
    { t: 'Goal', x: 90, y: 60, w: 130 }, { t: 'Model\n(the brain)', x: 330, y: 60, w: 140, h: 48 }, { t: 'Harness\n(the loop + rules)', x: 330, y: 170, w: 160, h: 48 },
    { t: 'Tools\n(the hands)', x: 560, y: 170, w: 130, h: 48 }, { t: 'Environment\n(the world)', x: 560, y: 280, w: 140, h: 48 }, { t: 'Memory', x: 90, y: 170, w: 130 }
  ];
  const E = [[0, 1, 'given to'], [1, 2, 'decides'], [2, 3, 'calls'], [3, 4, 'acts on'], [4, 2, 'result'], [2, 5, 'saves'], [5, 1, 'reminds']];
  trace('agparts', {
    title: 'The six parts of an AI agent, for a goal you choose',
    sub: 'Type any goal. The trace builds the agent part by part: what the model is told, which tools it gets, what world those tools touch, how the harness runs the loop and keeps it safe, and what it remembers.',
    W: 680, H: 400,
    params: [
      { k: 'goal', label: 'Goal for the agent', type: 'text', v: 'Book the cheapest train ticket from Pune to Mumbai for Friday' },
      { k: 'limit', label: 'Step limit set by the harness', min: 3, max: 30, v: 12 }
    ],
    tips: [
      { t: 'Play it for the train ticket goal.', play: true },
      { t: 'Try a coding goal: the tools change.', set: { goal: 'Fix the failing login test in my project' }, play: true },
      { t: 'Try an email goal.', set: { goal: 'Reply politely to every email about the school trip' }, play: true }
    ],
    frames(p) {
      const goal = String(p.goal).trim() || 'Answer my question';
      const K = kit(goal);
      return [
        { k: 0, say: `<b>Goal</b>: “${MLZ.esc(goal)}”. An agent always starts from a goal, not from one question. It must keep working until the goal is met or it has to stop.` },
        { k: 1, say: '<b>Model</b>: a large language model is the brain. It reads the goal and everything so far, and writes the next thought or the next tool call. On its own it can only write text.' },
        { k: 3, say: `<b>Tools</b>: the hands. For this goal the agent gets ${K.tools.map(t => '<code>' + MLZ.esc(t) + '</code>').join(', ')}. Each tool is a normal function with a name, a description and a list of inputs.` },
        { k: 4, say: `<b>Environment</b>: the tools act on ${K.env}. This is the real world the agent can change, so it must be chosen and fenced with care.` },
        { k: 2, say: `<b>Harness</b>: plain code that runs the loop. It sends the conversation to the model, runs each tool the model asks for, returns the result, and stops after ${p.limit} steps or when the goal is met. It also asks you before risky steps.` },
        { k: 5, say: '<b>Memory</b>: the conversation so far is short term memory. Notes saved to a file or database are long term memory, so the agent can pick up a task again tomorrow.' },
        { k: -1, end: true, K, say: 'All six parts together make an agent. Change any one of them and the agent behaves differently. Most of an engineer’s work is in the tools and the harness, not in the model.' }
      ];
    },
    paint(z, f, fr, idx) {
      const shown = new Set(fr.slice(0, idx + 1).map(x => x.k).filter(k => k >= 0));
      const nodes = N.map((n, i) => shown.has(i) ? n : { ...n, t: '?', dash: true });
      const live = new Set(E.map((e, i) => shown.has(e[0]) && shown.has(e[1]) ? i : -1).filter(i => i >= 0));
      graph(z, nodes, E, { hot: new Set([f.k]), done: shown, live });
      const K = fr[fr.length - 1].K;
      if (shown.has(3) && K) panel(z, 16, 236, 380, 82, 'Tools for this goal', K.tools.join(',  '), 'purple');
      if (f.end) { banner(z, z.H - 42, 'Goal + model + tools + environment + harness + memory = an agent', true); face(z, z.W - 40, z.H - 66, 13, 'happy'); }
    }
  });
})();

/* =====================================================================================================
   Foundations 1.2  Inside the harness: the messages list grows, stop_reason decides what happens next
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { cards, meter } = AGZ;
  const { banner, face } = CYP;
  const TASK = {
    weather: { q: 'Do I need an umbrella in Kochi tomorrow?', calls: [['get_forecast', '{"city": "Kochi"}', '{"rain_chance": 80}']], ans: 'Yes, there is an 80% chance of rain. Take an umbrella.' },
    shop: { q: 'Total for 3 notebooks at 45 rupees and 2 pens at 12?', calls: [['calculator', '{"expr": "3*45 + 2*12"}', '159']], ans: 'The total is 159 rupees.' },
    trip: { q: 'Find the cheapest Pune to Mumbai train and book it', calls: [['search_trains', '{"from": "Pune", "to": "Mumbai"}', '{"Intercity": 375, "Pragati": 390}'], ['book_ticket', '{"train": "Intercity"}', '{"pnr": "4521"}']], ans: 'Booked the Intercity for 375 rupees. PNR 4521.' }
  };
  trace('agloop', {
    title: 'Inside the harness: messages, tool calls and stop_reason',
    sub: 'The harness keeps one list of messages. Each turn it sends the whole list to the model, reads stop_reason, runs any tools, adds the results and goes round again. Watch the list and the context grow.',
    W: 680, H: 470,
    params: [
      { k: 'task', label: 'User asks', type: 'select', v: 'trip', opts: Object.entries(TASK).map(([k, v]) => [k, v.q]) },
      { k: 'fail', label: 'First tool call fails (timeout)', type: 'check', v: false },
      { k: 'cut', label: 'max_tokens too small on the last reply', type: 'check', v: false },
      { k: 'max', label: 'Step limit (model calls)', min: 1, max: 8, v: 6 }
    ],
    tips: [
      { t: 'Play the train task: two tool calls, then end_turn.', play: true },
      { t: 'Make the first tool fail. The error goes back as a tool_result with is_error, and the model retries.', set: { fail: true }, play: true },
      { t: 'Make max_tokens too small. The harness sees max_tokens and asks the model to continue.', set: { fail: false, cut: true }, play: true },
      { t: 'Set the step limit to 2 and watch the harness stop.', set: { cut: false, max: 2 }, play: true }
    ],
    frames(p) {
      const T = TASK[p.task], msgs = [{ who: 'user', text: T.q, col: 'blue' }], fr = [];
      let tokens = 900 + T.q.length, calls = 0, n = 1;
      const push = (say, extra = {}) => fr.push({ msgs: msgs.slice(), tokens, calls, say, ...extra });
      push('The list starts with the user message. The system prompt and the tool definitions are sent with every call too, about 900 tokens here.');
      let failed = !p.fail;
      for (let i = 0; i < T.calls.length; i++) {
        const [name, args, res] = T.calls[i];
        if (calls >= p.max) { push(`Step limit reached after ${calls} model calls. The harness stops and tells the user what is done and what is not.`, { end: true, stop: true }); return fr; }
        calls++;
        msgs.push({ who: `assistant #${calls}`, text: `tool_use ${name}(${args})`, col: 'purple', mono: true }); tokens += 60;
        push(`Model call ${calls}. The reply has stop_reason <b>tool_use</b>, so the harness must run <code>${name}</code> and send back the result.`);
        if (!failed) {
          failed = true;
          msgs.push({ who: 'user (result)', text: 'tool_result is_error: timeout after 10 s', col: 'red', mono: true }); tokens += 30;
          push('The tool timed out. The harness does not crash. It sends a tool_result with is_error true, so the model can decide what to do.');
          if (calls >= p.max) { push(`Step limit reached after ${calls} model calls. The harness stops and reports the failure.`, { end: true, stop: true }); return fr; }
          calls++;
          msgs.push({ who: `assistant #${calls}`, text: `tool_use ${name}(${args})  retry`, col: 'purple', mono: true }); tokens += 60;
          push(`Model call ${calls}. stop_reason is <b>tool_use</b> again: the model chose to retry once.`);
        }
        msgs.push({ who: 'user (result)', text: `tool_result ${res}`, col: 'green', mono: true }); tokens += 40 + res.length;
        push(`The harness ran <code>${name}</code> and added the result, linked to the call by its tool_use_id. Tool results go in a user turn.`);
        n++;
      }
      if (calls >= p.max) { push(`Step limit reached after ${calls} model calls. The answer was nearly ready, so the limit was too tight for this task.`, { end: true, stop: true }); return fr; }
      calls++;
      if (p.cut) {
        msgs.push({ who: `assistant #${calls}`, text: T.ans.slice(0, 22) + '...', col: 'orange' }); tokens += 20;
        push(`Model call ${calls}. stop_reason is <b>max_tokens</b>: the reply was cut off. The harness must not treat this as the final answer.`);
        if (calls >= p.max) { push('Step limit reached while the answer was cut off. Raise max_tokens for final answers.', { end: true, stop: true }); return fr; }
        calls++;
        msgs.push({ who: `assistant #${calls}`, text: '...' + T.ans.slice(22), col: 'orange' }); tokens += 30;
        push(`Model call ${calls}. The harness asked the model to continue, and the rest arrives with stop_reason end_turn. Better: set max_tokens high enough the first time.`);
      } else {
        msgs.push({ who: `assistant #${calls}`, text: T.ans, col: 'green' }); tokens += 40;
        push(`Model call ${calls}. stop_reason is <b>end_turn</b>: the model finished. No tool requested, so the loop ends.`);
      }
      push(`Done in ${calls} model calls. Every call resent the whole list, so the context grew from about ${900 + T.q.length} to ${tokens} tokens.`, { end: true });
      return fr;
    },
    paint(z, f) {
      const c = z.col, show = f.msgs.slice(-8);
      if (f.msgs.length > 8) D.text(z.g, `${f.msgs.length - 8} earlier messages above`, 20, 14, { s: 10.5, c: c.ink2 });
      cards(z, show, 16, 22, z.W - 32, { rh: 34, lw: 120 });
      meter(z, 16, 340, z.W - 32, 'Context sent (tokens)', f.tokens, 1600, f.tokens > 1400 ? c.orange : c.cv, String(f.tokens));
      meter(z, 16, 366, z.W - 32, 'Model calls', f.calls, 8, c.purple, String(f.calls));
      if (f.end) { banner(z, z.H - 42, f.stop ? 'Stopped by the step limit' : 'Finished: stop_reason end_turn', f.stop ? false : true); face(z, z.W - 40, z.H - 64, 13, f.stop ? 'sad' : 'happy'); }
    }
  });
})();

/* =====================================================================================================
   Foundations 1.3  Workflow or agent? Walk the questions and get the simplest design that fits
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { stages, panel, pct } = AGZ;
  const { banner, face } = CYP;
  const DES = ['One model\ncall', 'Workflow\n(fixed steps)', 'Agent with\napproval', 'Autonomous\nagent'];
  trace('agdecide', {
    title: 'Workflow or agent? Answer four questions',
    sub: 'Describe the task with the four controls. The trace asks the questions from Anthropic’s “Building effective agents” in order and stops at the simplest design that can do the job. It also shows how likely a run is to succeed end to end.',
    W: 680, H: 400,
    params: [
      { k: 'steps', label: 'How many steps does the task need?', min: 1, max: 20, v: 6 },
      { k: 'known', label: 'Can you write the steps down in advance?', type: 'select', v: 'no', opts: [['yes', 'Yes, always the same steps'], ['mostly', 'Mostly, with a few branches'], ['no', 'No, each case is different']] },
      { k: 'risk', label: 'Cost of a mistake', type: 'select', v: 'high', opts: [['low', 'Low (a draft, a search)'], ['high', 'High (money, data, customers)']] },
      { k: 'p', label: 'Chance each step is right', min: 0.8, max: 0.99, step: 0.01, v: 0.95 }
    ],
    tips: [
      { t: 'Play it: an open ended, risky task needs an agent with approval.', play: true },
      { t: 'Steps known in advance: a workflow wins.', set: { known: 'yes' }, play: true },
      { t: 'One step only: a single model call is enough.', set: { steps: 1, known: 'yes' }, play: true },
      { t: 'Open ended but low risk: an autonomous agent inside limits.', set: { steps: 10, known: 'no', risk: 'low' }, play: true }
    ],
    frames(p) {
      const n = +p.steps, ok = Math.pow(+p.p, n), fr = [];
      fr.push({ at: -1, say: `Task: about ${n} step${n > 1 ? 's' : ''}. If each step is right ${pct(+p.p)} of the time, all ${n} are right ${pct(ok)} of the time (p to the power n).`, ok });
      if (n === 1) { fr.push({ at: 0, end: true, ok, say: 'Question 1: does it need more than one step? No. A single well prompted model call, maybe with retrieval, is the simplest and cheapest answer.' }); return fr; }
      fr.push({ at: 0, off: [0], ok, say: 'Question 1: does it need more than one step? Yes, so one call is not enough.' });
      if (p.known === 'yes') { fr.push({ at: 1, end: true, ok, off: [0], say: 'Question 2: can the steps be written in advance? Yes. A workflow: your code runs fixed steps and calls the model inside them. Predictable, testable and cheaper.' }); return fr; }
      if (p.known === 'mostly') { fr.push({ at: 1, end: true, ok, off: [0], say: 'Question 2: mostly fixed steps with a few branches. Use a workflow with routing: a model picks the branch, code runs it. Still predictable.' }); return fr; }
      fr.push({ at: 1, off: [0, 1], ok, say: 'Question 2: can the steps be written in advance? No, each case is different. Only an agent, which picks steps at run time, can handle that.' });
      if (p.risk === 'high') { fr.push({ at: 2, end: true, ok, off: [0, 1], say: `Question 3: is a mistake costly? Yes. Use an agent that pauses for a human yes before payments, deletes or messages. With ${pct(ok)} end to end success, checks between steps matter.` }); return fr; }
      fr.push({ at: 3, end: true, ok, off: [0, 1, 2], say: 'Question 3: is a mistake costly? No. An autonomous agent can run alone, inside step, time and money limits, with logs you review.' });
      return fr;
    },
    paint(z, f) {
      const st = DES.map((_, i) => (f.off || []).includes(i) ? 'off' : i === f.at ? (f.end ? 'ok' : 'cur') : '');
      stages(z, DES, 30, st, { h: 64 });
      const c = z.col;
      D.text(z.g, 'simpler, cheaper, more predictable', 20, 118, { s: 11, c: c.ink2 });
      D.text(z.g, 'more flexible, more risk', z.W - 20, 118, { a: 'right', s: 11, c: c.ink2 });
      D.arrow(z.g, 250, 114, 470, 114, c.line, 1.3);
      AGZ.meter(z, 20, 150, z.W - 40, 'End to end success', f.ok, 1, f.ok > 0.8 ? c.green : f.ok > 0.5 ? c.orange : c.red, pct(f.ok));
      if (f.end) {
        const k = f.at;
        panel(z, 20, 190, z.W - 40, 72, 'Pick: ' + DES[k].replace('\n', ' '), ['Prompt well, add retrieval if facts are needed, and measure answer quality.', 'Write the steps as code. Add gates (code checks) between model calls.', 'Let the model plan, but every risky tool waits for a person. Log every step.', 'Strict limits on steps, time and money, a sandbox, and regular log reviews.'][k], k < 2 ? 'green' : k === 2 ? 'orange' : 'purple');
        banner(z, z.H - 42, 'Use the simplest design that does the job', true); face(z, z.W - 40, z.H - 66, 13, 'happy');
      }
    }
  });
})();

/* =====================================================================================================
   Foundations 2.1  How agents grew: a timeline from Shakey to the Agentic AI Foundation
   ===================================================================================================== */
(() => {
  const { trace, D } = MLZ;
  const { panel } = AGZ;
  const { banner } = CYP;
  const EV = [
    [1966, 'Shakey robot (SRI)', 'The first mobile robot that planned its own actions to reach a goal.', 'classic'],
    [1971, 'STRIPS planner', 'Fikes and Nilsson describe actions by preconditions and effects. Planners still use the idea.', 'classic'],
    [1995, 'BDI agents', 'Rao and Georgeff: agents with beliefs, desires and intentions.', 'classic'],
    [2015, 'DQN plays Atari', 'A deep reinforcement learning agent learns games from pixels (Nature, 2015).', 'rl'],
    [2016, 'AlphaGo', 'An agent beats a top Go player, Lee Sedol, 4 games to 1.', 'rl'],
    [2022, 'ReAct paper', 'Yao and colleagues: language models that reason and act with tools in a loop.', 'llm'],
    [2023, 'Function calling', 'Model APIs let models ask for functions with JSON arguments (OpenAI, June 2023). AutoGPT shows the hype and the limits.', 'llm'],
    [2023.8, 'SWE-bench', 'Agents judged on fixing real GitHub issues, checked by the project’s own tests.', 'llm'],
    [2024.4, 'Tool use for Claude', 'Anthropic makes tool use generally available (May 2024).', 'llm'],
    [2024.8, 'Computer use', 'Claude can look at a screen, move the mouse and type (October 2024).', 'llm'],
    [2024.9, 'MCP', 'Anthropic opens the Model Context Protocol (November 2024): one standard plug for tools.', 'std'],
    [2025.3, 'A2A', 'Google announces Agent2Agent for agents talking to agents (April 2025). The Linux Foundation takes it in June 2025.', 'std'],
    [2025.9, 'Agentic AI Foundation', 'The Linux Foundation forms AAIF (9 December 2025) with MCP, goose and AGENTS.md.', 'std'],
    [2026.2, 'A2A v1.0', 'The first stable A2A version (March 2026), with signed Agent Cards.', 'std'],
    [2026.6, 'Stateless MCP', 'MCP revision 2026-07-28 removes sessions and the initialize handshake.', 'std']
  ];
  const ERA = { classic: ['Classic AI agents', 'purple'], rl: ['Learning agents', 'orange'], llm: ['Language model agents', 'blue'], std: ['Open standards', 'green'] };
  trace('agtime', {
    title: 'How agents grew, one milestone at a time',
    sub: 'Pick a starting year. Each step adds one milestone to the timeline and says why it mattered. Colours show the four eras: classic planning agents, learning agents, language model agents and open standards.',
    W: 680, H: 380,
    params: [{ k: 'from', label: 'Start from', type: 'select', v: 1966, opts: [[1966, '1966 (Shakey)'], [2015, '2015 (deep RL)'], [2022, '2022 (ReAct)'], [2024, '2024 (tools and MCP)']] }],
    tips: [
      { t: 'Play the whole story from 1966.', play: true },
      { t: 'Start at 2022 to see only the language model era.', set: { from: 2022 }, play: true }
    ],
    frames(p) {
      const list = EV.filter(e => e[0] >= +p.from), fr = [];
      list.forEach((e, i) => fr.push({ list, i, say: `<b>${Math.floor(e[0])}: ${e[1]}</b>. ${e[2]}` }));
      fr.push({ list, i: list.length - 1, end: true, say: 'The ideas are old: goals, plans and actions. What changed is that language models made the thinking part general, and open standards made tools plug in everywhere.' });
      return fr;
    },
    paint(z, f) {
      const c = z.col, L = f.list, x0 = 30, x1 = z.W - 30, y = 120;
      const lo = L[0][0], hi = L[L.length - 1][0] + 0.01;
      const X = t => x0 + (t - lo) / (hi - lo || 1) * (x1 - x0);
      D.line(z.g, x0, y, x1, y, c.line, 2);
      D.text(z.g, String(Math.floor(lo)), x0, y + 84, { a: 'center', s: 11, c: c.ink2 });
      D.text(z.g, String(Math.floor(hi)), x1, y + 84, { a: 'center', s: 11, c: c.ink2 });
      L.slice(0, f.i + 1).forEach((e, k) => {
        const cur = k === f.i, col = ERA[e[3]][1], up = k % 2 === 0;
        D.circle(z.g, X(e[0]), y, cur ? 7 : 5, { fill: CYP.tint(z, col, 0.95), stroke: c.ink, w: 1 });
        if (cur || k === f.i - 1 || L.length <= 8) {
          const ly = L.length > 8 ? (cur ? y - 26 : y + 34) : up ? y - 18 - (k % 4 === 0 ? 22 : 0) : y + 28 + (k % 4 === 1 ? 22 : 0);
          D.line(z.g, X(e[0]), y + (up ? -6 : 6), X(e[0]), ly + (up ? 4 : -12), c.line, 1);
          const t = `${Math.floor(e[0])} ${e[1]}`, w = MLZ.tw(z.g, t, { s: 11, b: cur }) + 10;
          const lx = Math.max(6, Math.min(z.W - w - 6, X(e[0]) - w / 2));
          MLZ.rr(z.g, lx, ly - 12, w, 17, 6, { fill: cur ? CYP.tint(z, col, 0.35) : c.surf, stroke: c.line, w: 1 });
          D.text(z.g, t, lx + w / 2, ly + 1, { a: 'center', s: 11, b: cur, c: c.ink });
        }
      });
      const e = L[f.i];
      panel(z, 20, 210, z.W - 40, 90, `${Math.floor(e[0])}  ${e[1]}  (${ERA[e[3]][0]})`, e[2], ERA[e[3]][1]);
      if (f.end) banner(z, z.H - 42, 'Old ideas, new brains, shared plugs', true);
    }
  });
})();

/* =====================================================================================================
   Foundations 3.1  Where should the API key live? Follow the key from your keyboard to the model
   ===================================================================================================== */
(() => {
  const { trace } = MLZ;
  const { stages, panel } = AGZ;
  const { banner, face } = CYP;
  const W = {
    code: { st: ['ok', 'hit', 'hit', 'hit'], name: 'Typed into the code', path: ['You', 'agent.py', 'Git commit', 'Public repo'], say: ['You paste the key into agent.py so it works quickly.', 'The key is now part of the source file.', 'git commit saves it in history forever, even if you delete the line later.', 'Pushed to GitHub. Bots scan public repos for keys within minutes. Revoke the key at once.'] },
    env: { st: ['ok', 'ok', 'ok', 'warn'], name: '.env file listed in .gitignore', path: ['You', '.env file', '.gitignore', 'Your laptop only'], say: ['You write ANTHROPIC_API_KEY=... into a file called .env.', 'Your program loads .env at start, so the code never contains the key.', '.gitignore lists .env, so git never commits it.', 'Safe for learning. Anyone with your laptop can still read it, so keep personal keys low limit.'] },
    shell: { st: ['ok', 'ok', 'ok', 'ok'], name: 'Environment variable in your shell', path: ['You', 'export KEY', 'os.environ', 'SDK reads it'], say: ['You set the key in your terminal or in your shell profile.', 'export ANTHROPIC_API_KEY=... (setx on Windows).', 'The program reads os.environ or process.env. Nothing is in the code.', 'The official SDKs read ANTHROPIC_API_KEY and OPENAI_API_KEY by themselves.'] },
    vault: { st: ['ok', 'ok', 'ok', 'ok'], name: 'Secret manager (production)', path: ['Admin', 'Secret manager', 'Short lived token', 'Agent server'], say: ['An admin stores the key once in a secret manager such as AWS Secrets Manager or Vault.', 'Access is logged and limited to the agent’s service account.', 'The server fetches it at start, often as a short lived credential.', 'Keys can be rotated without touching code. This is the production way.'] }
  };
  trace('agkeys', {
    title: 'Where should your API key live?',
    sub: 'Pick where you put the key. The trace follows it from you to the program and shows where it is safe and where it leaks.',
    W: 680, H: 330,
    params: [{ k: 'w', label: 'Where the key goes', type: 'select', v: 'code', opts: Object.entries(W).map(([k, v]) => [k, v.name]) }],
    tips: [
      { t: 'Play the bad habit: a key typed into code.', play: true },
      { t: 'Now the learning set up: a .env file ignored by git.', set: { w: 'env' }, play: true },
      { t: 'The production way: a secret manager.', set: { w: 'vault' }, play: true }
    ],
    frames(p) {
      const S = W[p.w];
      const fr = S.say.map((s, i) => ({ i, say: s }));
      fr.push({ i: 3, end: true, say: p.w === 'code' ? 'Never put keys in code. Use an environment variable or a secret manager, and set a spending limit on every key.' : 'Good. Also set a monthly spending limit on the key in the provider console.' });
      return fr;
    },
    paint(z, f) {
      const S = W[z.p.w], st = S.path.map((_, i) => i <= f.i ? S.st[i] : '');
      stages(z, S.path, 40, st, { h: 62 });
      panel(z, 20, 130, z.W - 40, 90, S.name, S.say[Math.min(f.i, 3)], S.st[f.i] === 'hit' ? 'red' : S.st[f.i] === 'warn' ? 'orange' : 'green');
      if (f.end) { const bad = z.p.w === 'code'; banner(z, z.H - 42, bad ? 'Leaked: revoke the key now' : 'The key stays out of your code', !bad); face(z, z.W - 40, z.H - 66, 13, bad ? 'sad' : 'happy'); }
    }
  });
})();
