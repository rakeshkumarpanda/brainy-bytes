/* ===== Control flow animations: if, if-else, else-if ladder, nested if, switch or match, for, while, do-while,
   for-each, nested loops, break, continue and the infinite loop mistake (assets/flowkit.js) =====
   A lesson page adds one of these where the concept is taught:
     <div class="viz" data-viz="pk" data-pk="cf-if" data-lang="python"></div>
   data-lang names the code shown beside the flowchart: python, java, javascript, typescript, go, rust or bash.
   Several names (data-lang="javascript typescript") give a language switch. Each language shows only what it really
   has: Python, Go, Rust and bash have no do-while, so their tab shows how that language writes it.

   The widgets are playkit widgets (assets/playkit.js, the DSA pilot look) with a flowchart layer. The box that runs
   lights up yellow, the road already taken turns green, the road not taken fades, and the code line, the notepad,
   the variables and a small output screen follow every step. assets/voiceteach.js loads this file when a page has
   one of these widgets. It brings in assets/viz.js and assets/playkit.js (and their styles) when the page has none,
   and mounts the widgets itself, so no page script has to change.
   The layers it adds to PK.draw:
     {t: 'cfflow', w, h, nodes: [[id, x, y, text, shape]], edges: [[a, b, label, {f, t, via, miss}]], ncls, ecls}
        shape 'term' (start or end), 'box' (a statement), 'dia' (a question), 'io' (print or input)
        f and t: the side an edge leaves and enters ('b', 't', 'l', 'r'), via: corner points of a line that goes around
        node classes cur, yes, skip and edge classes run, yes, skip, miss
     {t: 'cfout', lines: [...]}   what the program has printed so far
   Node ids double as code line names, so the box that runs and the line that runs light up together. ===== */
(() => {
  if (window.FLOWKIT) return;
  window.FLOWKIT = true;
  const me = document.currentScript;
  const base = me && me.src ? new URL('.', me.src).href : '../../assets/';
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

  /* ---------- loading what the page does not have yet ---------- */
  const css = href => new Promise(res => {
    if ([...document.querySelectorAll('link[rel="stylesheet"]')].some(l => l.href.endsWith('/' + href))) return res();
    const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = base + href; l.onload = l.onerror = res; document.head.appendChild(l);
  });
  const js = src => new Promise(res => { const s = document.createElement('script'); s.src = base + src; s.onload = s.onerror = res; document.head.appendChild(s); });
  const hasViz = () => typeof VIZ !== 'undefined';
  async function boot() {
    if (!hasViz()) { await css('viz.css'); await js('viz.js'); }
    if (!window.PK) { await css('playkit.css'); await js('playkit.js'); }
    await css('flowkit.css');
    if (!hasViz() || !window.PK) return;
    define();
    mount();
  }
  /* a page script may have mounted these before the widgets were known: build them again, fresh */
  function mount() {
    document.querySelectorAll('.viz[data-pk^="cf-"]').forEach(el => {
      if (el.classList.contains('vz-done')) {
        if (el.querySelector('.pk-stage')) return;
        const n = document.createElement('div');
        [...el.attributes].forEach(a => n.setAttribute(a.name, a.value));
        n.classList.remove('vz-done');
        n.innerHTML = '';
        el.replaceWith(n);
        el = n;
      }
      const host = document.createElement('div');
      el.replaceWith(host); host.appendChild(el);
      try { VIZ.mountAll(host); } catch (e) { console.error(e); }
      host.replaceWith(...host.childNodes);
    });
  }

  /* ---------- the flowchart layer ---------- */
  const CH = 7.3;                        /* width of one 12px mono letter */
  function size(n) {
    const len = String(n[3]).length, sh = n[4];
    if (sh === 'dia') return [Math.max(120, len * CH + 58), 50];
    if (sh === 'term') return [Math.max(84, len * CH + 30), 30];
    if (sh === 'io') return [Math.max(110, len * CH + 40), 32];
    return [Math.max(100, len * CH + 26), 32];
  }
  function anchor(n, side) {
    const [w, h] = size(n), x = n[1], y = n[2];
    return { b: [x, y + h / 2], t: [x, y - h / 2], l: [x - w / 2, y], r: [x + w / 2, y] }[side];
  }
  const vert = s => s === 'b' || s === 't';
  function route(a, b, o) {
    const f = o.f || 'b', t = o.t || 't', s = anchor(a, f), e = anchor(b, t), via = o.via || [];
    const pts = [s, ...via, e], out = [s];
    for (let i = 1; i < pts.length; i++) {
      const p = out[out.length - 1], q = pts[i];
      if (p[0] !== q[0] && p[1] !== q[1]) {
        if (i === 1 && !via.length && vert(f) && vert(t)) { const my = (p[1] + q[1]) / 2; out.push([p[0], my], [q[0], my]); }
        else if (i === 1 && vert(f)) out.push([p[0], q[1]]);
        else out.push([q[0], p[1]]);
      }
      out.push(q);
    }
    return out;
  }
  function shapeSvg(n) {
    const [w, h] = size(n), x = n[1], y = n[2], sh = n[4] || 'box';
    if (sh === 'dia') return `<path d="M${x} ${y - h / 2} L${x + w / 2} ${y} L${x} ${y + h / 2} L${x - w / 2} ${y} Z"/>`;
    if (sh === 'term') return `<rect x="${x - w / 2}" y="${y - h / 2}" width="${w}" height="${h}" rx="${h / 2}"/>`;
    if (sh === 'io') { const k = 9; return `<path d="M${x - w / 2 + k} ${y - h / 2} L${x + w / 2} ${y - h / 2} L${x + w / 2 - k} ${y + h / 2} L${x - w / 2} ${y + h / 2} Z"/>`; }
    return `<rect x="${x - w / 2}" y="${y - h / 2}" width="${w}" height="${h}" rx="9"/>`;
  }
  function flow(L) {
    const w = L.w || 360, h = L.h || 300, pos = {}, ncls = L.ncls || {}, ecls = L.ecls || {}, lines = [], labels = [];
    L.nodes.forEach(n => { pos[n[0]] = n; });
    (L.edges || []).forEach(e => {
      const a = pos[e[0]], b = pos[e[1]];
      if (!a || !b) return;
      const pts = route(a, b, e[3] || {}), c = ecls[e[0] + '-' + e[1]] || '';
      lines.push(`<polyline class="fk-e ${c}" points="${pts.map(p => p.join(',')).join(' ')}" marker-end="url(#fk-arrow-${c || 'n'})"/>`);
      if (e[2]) {
        const [sx, sy] = pts[0], [nx, ny] = pts[1];
        let lx, ly, at = 'start';
        if (sy === ny) { lx = sx + (nx > sx ? 6 : -6); ly = sy - 7; at = nx > sx ? 'start' : 'end'; }
        else { lx = sx + 7; ly = sy + (ny > sy ? 15 : -8); }
        labels.push(`<text class="fk-el ${c}" x="${lx}" y="${ly}" text-anchor="${at}">${esc(e[2])}</text>`);
      }
    });
    const nodes = L.nodes.map(n => `<g class="fk-n fk-${n[4] || 'box'} ${ncls[n[0]] || ''}" data-id="${esc(n[0])}">${shapeSvg(n)}<text x="${n[1]}" y="${n[2] + 4}">${esc(n[3])}</text></g>`).join('');
    const marks = ['n', 'run', 'yes', 'skip', 'miss'].map(k => `<marker id="fk-arrow-${k}" viewBox="0 0 10 10" refX="9" refY="5" markerUnits="userSpaceOnUse" markerWidth="11" markerHeight="11" orient="auto-start-reverse"><path class="fk-m ${k}" d="M0,0 L10,5 L0,10 z"/></marker>`).join('');
    return `${L.label ? `<div class="pk-lab">${L.label}</div>` : ''}<div class="pk-gw fk-wrap"><svg class="fk-svg" viewBox="0 0 ${w} ${h}" style="max-width:${w}px" role="img" aria-label="Flowchart"><defs>${marks}</defs>${lines.join('')}${nodes}${labels.join('')}</svg></div>`;
  }
  function out(L) {
    const ls = L.lines || [];
    return `<div class="pk-lab">${L.label || '🖥️ Screen'}</div><div class="fk-out">${ls.length ? ls.map((t, i) => `<div${i === ls.length - 1 && L.fresh ? ' class="new"' : ''}>${esc(t)}</div>`).join('') : '<span class="fk-none">nothing printed yet</span>'}</div>`;
  }

  /* chart = {w, h, nodes, edges, screen}. s.at(node, {skip, print, from, more, f: frame}) adds one visit */
  function story(chart) {
    const ek = new Set(chart.edges.map(e => e[0] + '-' + e[1]));
    const vis = new Set(), evis = new Set(), skipBy = {}, printed = [], F = [];
    let prev = null;
    return {
      at(n, o = {}) {
        let run = '';
        if (o.from !== undefined) prev = o.from;
        if (prev !== null && ek.has(prev + '-' + n)) { run = prev + '-' + n; evis.add(run); }
        if (o.skip) skipBy[n] = o.skip;
        if (o.print !== undefined) printed.push(String(o.print));
        const skip = new Set(Object.values(skipBy).flat()), ncls = {}, ecls = {};
        chart.nodes.forEach(([id]) => { ncls[id] = id === n ? 'cur' : skip.has(id) && !vis.has(id) ? 'skip' : vis.has(id) ? 'yes' : ''; });
        chart.edges.forEach(([a, b, , op]) => { const k = a + '-' + b; ecls[k] = op && op.miss ? 'miss' : k === run ? 'run' : skip.has(k) ? 'skip' : evis.has(k) ? 'yes' : ''; });
        vis.add(n);
        const layers = [{ t: 'cfflow', w: chart.w, h: chart.h, nodes: chart.nodes, edges: chart.edges, ncls, ecls }];
        if (o.more) layers.push(...[].concat(o.more));
        if (chart.screen !== false) layers.push({ t: 'cfout', lines: printed.slice(-6), fresh: o.print !== undefined });
        F.push(Object.assign({ layers }, o.f));
        prev = n;
      },
      frames: () => F
    };
  }

  /* ---------- the code beside the flowchart, one list per language ----------
     A row is [name, text]. The name lights the line when the box with the same id runs. */
  const ZW = '\u200b';                                    /* lets a top level line carry a name: '@name' + ZW + text */
  const rows = list => list.map(r => typeof r === 'string' ? r : r[0] ? '@' + r[0] + ZW + r[1] : r[1]);
  const C_LIKE = ['java', 'javascript', 'typescript'];
  const CODE = {
    'cf-if': {
      python: [['set', 'temp = int(input("Temperature today: "))'], ['c', 'if temp > 30:'], ['b', '    print("Carry a water bottle")'], ['a', 'print("Off to school")']],
      java: [['set', 'int temp = scanner.nextInt();'], ['c', 'if (temp > 30) {'], ['b', '    System.out.println("Carry a water bottle");'], '}', ['a', 'System.out.println("Off to school");']],
      javascript: [['set', 'const temp = Number(prompt("Temperature today:"));'], ['c', 'if (temp > 30) {'], ['b', '  console.log("Carry a water bottle");'], '}', ['a', 'console.log("Off to school");']],
      typescript: [['set', 'const temp: number = Number(prompt("Temperature today:"));'], ['c', 'if (temp > 30) {'], ['b', '  console.log("Carry a water bottle");'], '}', ['a', 'console.log("Off to school");']],
      go: [['set', 'var temp int'], ['set', 'fmt.Scan(&temp)'], ['c', 'if temp > 30 {'], ['b', '\tfmt.Println("Carry a water bottle")'], '}', ['a', 'fmt.Println("Off to school")']],
      rust: [['set', 'let temp: i32 = line.trim().parse().unwrap(); // line is what you typed'], ['c', 'if temp > 30 {'], ['b', '    println!("Carry a water bottle");'], '}', ['a', 'println!("Off to school");']],
      bash: [['set', 'read -p "Temperature today: " temp'], ['c', 'if [ "$temp" -gt 30 ]; then'], ['b', '    echo "Carry a water bottle"'], 'fi', ['a', 'echo "Off to school"']]
    },
    'cf-ifelse': {
      python: [['set', 'age = int(input("Your age: "))'], ['c', 'if age >= 18:'], ['y', '    print("You can vote")'], ['el', 'else:'], ['n', '    print(f"Wait {18 - age} more years")'], ['a', 'print("Thank you")']],
      java: [['set', 'int age = scanner.nextInt();'], ['c', 'if (age >= 18) {'], ['y', '    System.out.println("You can vote");'], ['el', '} else {'], ['n', '    System.out.println("Wait " + (18 - age) + " more years");'], '}', ['a', 'System.out.println("Thank you");']],
      javascript: [['set', 'const age = Number(prompt("Your age:"));'], ['c', 'if (age >= 18) {'], ['y', '  console.log("You can vote");'], ['el', '} else {'], ['n', '  console.log(`Wait ${18 - age} more years`);'], '}', ['a', 'console.log("Thank you");']],
      typescript: [['set', 'const age: number = Number(prompt("Your age:"));'], ['c', 'if (age >= 18) {'], ['y', '  console.log("You can vote");'], ['el', '} else {'], ['n', '  console.log(`Wait ${18 - age} more years`);'], '}', ['a', 'console.log("Thank you");']],
      go: [['set', 'var age int'], ['set', 'fmt.Scan(&age)'], ['c', 'if age >= 18 {'], ['y', '\tfmt.Println("You can vote")'], ['el', '} else {'], ['n', '\tfmt.Println("Wait", 18-age, "more years")'], '}', ['a', 'fmt.Println("Thank you")']],
      rust: [['set', 'let age: i32 = line.trim().parse().unwrap(); // line is what you typed'], ['c', 'if age >= 18 {'], ['y', '    println!("You can vote");'], ['el', '} else {'], ['n', '    println!("Wait {} more years", 18 - age);'], '}', ['a', 'println!("Thank you");']],
      bash: [['set', 'read -p "Your age: " age'], ['c', 'if [ "$age" -ge 18 ]; then'], ['y', '    echo "You can vote"'], ['el', 'else'], ['n', '    echo "Wait $((18 - age)) more years"'], 'fi', ['a', 'echo "Thank you"']]
    },
    'cf-elif': {
      python: [['set', 'marks = int(input("Marks out of 100: "))'], ['c1', 'if marks >= 90:'], ['g1', '    grade = "A"'], ['c2', 'elif marks >= 75:'], ['g2', '    grade = "B"'], ['c3', 'elif marks >= 50:'], ['g3', '    grade = "C"'], ['el', 'else:'], ['g4', '    grade = "Keep trying"'], ['p', 'print(grade)']],
      java: [['set', 'int marks = scanner.nextInt();'], ['set', 'String grade;'], ['c1', 'if (marks >= 90) {'], ['g1', '    grade = "A";'], ['c2', '} else if (marks >= 75) {'], ['g2', '    grade = "B";'], ['c3', '} else if (marks >= 50) {'], ['g3', '    grade = "C";'], ['el', '} else {'], ['g4', '    grade = "Keep trying";'], '}', ['p', 'System.out.println(grade);']],
      javascript: [['set', 'const marks = Number(prompt("Marks out of 100:"));'], ['set', 'let grade;'], ['c1', 'if (marks >= 90) {'], ['g1', '  grade = "A";'], ['c2', '} else if (marks >= 75) {'], ['g2', '  grade = "B";'], ['c3', '} else if (marks >= 50) {'], ['g3', '  grade = "C";'], ['el', '} else {'], ['g4', '  grade = "Keep trying";'], '}', ['p', 'console.log(grade);']],
      typescript: [['set', 'const marks: number = Number(prompt("Marks out of 100:"));'], ['set', 'let grade: string;'], ['c1', 'if (marks >= 90) {'], ['g1', '  grade = "A";'], ['c2', '} else if (marks >= 75) {'], ['g2', '  grade = "B";'], ['c3', '} else if (marks >= 50) {'], ['g3', '  grade = "C";'], ['el', '} else {'], ['g4', '  grade = "Keep trying";'], '}', ['p', 'console.log(grade);']],
      go: [['set', 'var marks int'], ['set', 'fmt.Scan(&marks)'], ['set', 'var grade string'], ['c1', 'if marks >= 90 {'], ['g1', '\tgrade = "A"'], ['c2', '} else if marks >= 75 {'], ['g2', '\tgrade = "B"'], ['c3', '} else if marks >= 50 {'], ['g3', '\tgrade = "C"'], ['el', '} else {'], ['g4', '\tgrade = "Keep trying"'], '}', ['p', 'fmt.Println(grade)']],
      rust: [['set', 'let marks: i32 = line.trim().parse().unwrap(); // line is what you typed'], ['c1', 'let grade = if marks >= 90 {'], ['g1', '    "A"'], ['c2', '} else if marks >= 75 {'], ['g2', '    "B"'], ['c3', '} else if marks >= 50 {'], ['g3', '    "C"'], ['el', '} else {'], ['g4', '    "Keep trying"'], '};', ['p', 'println!("{}", grade);']],
      bash: [['set', 'read -p "Marks out of 100: " marks'], ['c1', 'if [ "$marks" -ge 90 ]; then'], ['g1', '    grade="A"'], ['c2', 'elif [ "$marks" -ge 75 ]; then'], ['g2', '    grade="B"'], ['c3', 'elif [ "$marks" -ge 50 ]; then'], ['g3', '    grade="C"'], ['el', 'else'], ['g4', '    grade="Keep trying"'], 'fi', ['p', 'echo "$grade"']]
    },
    'cf-nested': {
      python: [['set', 'has_ticket = True   # from the buttons above'], ['set', 'age = int(input("Age: "))'], ['c1', 'if has_ticket:'], ['c2', '    if age >= 13:'], ['en', '        print("Enjoy the movie")'], ['el2', '    else:'], ['ad', '        print("Come with an adult")'], ['el1', 'else:'], ['buy', '    print("Buy a ticket first")'], ['bye', 'print("Bye")']],
      java: [['set', 'boolean hasTicket = true; // from the buttons above'], ['set', 'int age = scanner.nextInt();'], ['c1', 'if (hasTicket) {'], ['c2', '    if (age >= 13) {'], ['en', '        System.out.println("Enjoy the movie");'], ['el2', '    } else {'], ['ad', '        System.out.println("Come with an adult");'], '    }', ['el1', '} else {'], ['buy', '    System.out.println("Buy a ticket first");'], '}', ['bye', 'System.out.println("Bye");']],
      javascript: [['set', 'const hasTicket = true; // from the buttons above'], ['set', 'const age = Number(prompt("Age:"));'], ['c1', 'if (hasTicket) {'], ['c2', '  if (age >= 13) {'], ['en', '    console.log("Enjoy the movie");'], ['el2', '  } else {'], ['ad', '    console.log("Come with an adult");'], '  }', ['el1', '} else {'], ['buy', '  console.log("Buy a ticket first");'], '}', ['bye', 'console.log("Bye");']],
      typescript: [['set', 'const hasTicket: boolean = true; // from the buttons above'], ['set', 'const age: number = Number(prompt("Age:"));'], ['c1', 'if (hasTicket) {'], ['c2', '  if (age >= 13) {'], ['en', '    console.log("Enjoy the movie");'], ['el2', '  } else {'], ['ad', '    console.log("Come with an adult");'], '  }', ['el1', '} else {'], ['buy', '  console.log("Buy a ticket first");'], '}', ['bye', 'console.log("Bye");']],
      go: [['set', 'hasTicket := true // from the buttons above'], ['set', 'var age int'], ['set', 'fmt.Scan(&age)'], ['c1', 'if hasTicket {'], ['c2', '\tif age >= 13 {'], ['en', '\t\tfmt.Println("Enjoy the movie")'], ['el2', '\t} else {'], ['ad', '\t\tfmt.Println("Come with an adult")'], '\t}', ['el1', '} else {'], ['buy', '\tfmt.Println("Buy a ticket first")'], '}', ['bye', 'fmt.Println("Bye")']],
      rust: [['set', 'let has_ticket = true; // from the buttons above'], ['set', 'let age: i32 = line.trim().parse().unwrap();'], ['c1', 'if has_ticket {'], ['c2', '    if age >= 13 {'], ['en', '        println!("Enjoy the movie");'], ['el2', '    } else {'], ['ad', '        println!("Come with an adult");'], '    }', ['el1', '} else {'], ['buy', '    println!("Buy a ticket first");'], '}', ['bye', 'println!("Bye");']],
      bash: [['set', 'has_ticket=true   # from the buttons above'], ['set', 'read -p "Age: " age'], ['c1', 'if [ "$has_ticket" = true ]; then'], ['c2', '    if [ "$age" -ge 13 ]; then'], ['en', '        echo "Enjoy the movie"'], ['el2', '    else'], ['ad', '        echo "Come with an adult"'], '    fi', ['el1', 'else'], ['buy', '    echo "Buy a ticket first"'], 'fi', ['bye', 'echo "Bye"']]
    },
    'cf-switch': {
      java: [['set', 'String light = scanner.nextLine();'], ['sw', 'switch (light) {'], ['c1', '    case "red":'], ['g1', '        System.out.println("Stop");'], ['brk1', '        break;'], ['c2', '    case "yellow":'], ['g2', '        System.out.println("Slow down");'], ['brk2', '        break;'],
        ['c3', '    case "green":'], ['g3', '        System.out.println("Go");'], ['brk3', '        break;'], ['cd', '    default:'], ['gd', '        System.out.println("Careful, light is broken");'], '}'],
      javascript: [['set', 'const light = prompt("Light colour:");'], ['sw', 'switch (light) {'], ['c1', '  case "red":'], ['g1', '    console.log("Stop");'], ['brk1', '    break;'], ['c2', '  case "yellow":'], ['g2', '    console.log("Slow down");'], ['brk2', '    break;'],
        ['c3', '  case "green":'], ['g3', '    console.log("Go");'], ['brk3', '    break;'], ['cd', '  default:'], ['gd', '    console.log("Careful, light is broken");'], '}'],
      typescript: [['set', 'const light: string = prompt("Light colour:") ?? "";'], ['sw', 'switch (light) {'], ['c1', '  case "red":'], ['g1', '    console.log("Stop");'], ['brk1', '    break;'], ['c2', '  case "yellow":'], ['g2', '    console.log("Slow down");'], ['brk2', '    break;'],
        ['c3', '  case "green":'], ['g3', '    console.log("Go");'], ['brk3', '    break;'], ['cd', '  default:'], ['gd', '    console.log("Careful, light is broken");'], '}'],
      python: [['set', 'light = input("Light colour: ")'], ['sw', 'match light:'], ['c1', '    case "red":'], ['g1', '        print("Stop")'], ['c2', '    case "yellow":'], ['g2', '        print("Slow down")'], ['c3', '    case "green":'], ['g3', '        print("Go")'], ['cd', '    case _:'], ['gd', '        print("Careful, light is broken")']],
      go: [['set', 'var light string'], ['set', 'fmt.Scan(&light)'], ['sw', 'switch light {'], ['c1', 'case "red":'], ['g1', '\tfmt.Println("Stop")'], ['c2', 'case "yellow":'], ['g2', '\tfmt.Println("Slow down")'], ['c3', 'case "green":'], ['g3', '\tfmt.Println("Go")'], ['cd', 'default:'], ['gd', '\tfmt.Println("Careful, light is broken")'], '}'],
      rust: [['set', 'let light = line.trim(); // line is what you typed'], ['sw', 'match light {'], ['c1', '    "red" => {'], ['g1', '        println!("Stop");'], '    }', ['c2', '    "yellow" => {'], ['g2', '        println!("Slow down");'], '    }', ['c3', '    "green" => {'], ['g3', '        println!("Go");'], '    }', ['cd', '    _ => {'], ['gd', '        println!("Careful, light is broken");'], '    }', '}'],
      bash: [['set', 'read -p "Light colour: " light'], ['sw', 'case "$light" in'], ['c1', '    red)'], ['g1', '        echo "Stop"'], ['brk1', '        ;;'], ['c2', '    yellow)'], ['g2', '        echo "Slow down"'], ['brk2', '        ;;'], ['c3', '    green)'], ['g3', '        echo "Go"'], ['brk3', '        ;;'], ['cd', '    *)'], ['gd', '        echo "Careful, light is broken"'], '        ;;', 'esac']
    },
    'cf-for': {
      python: [['tot', 'total = 0'], ['c', 'for i in range(start, stop, step):'], ['body', '    total += i'], ['p', 'print(total)']],
      java: [['tot', 'int total = 0;'], ['c', 'for (int i = start; i < stop; i += step) {'], ['body', '    total += i;'], '}', ['p', 'System.out.println(total);']],
      javascript: [['tot', 'let total = 0;'], ['c', 'for (let i = start; i < stop; i += step) {'], ['body', '  total += i;'], '}', ['p', 'console.log(total);']],
      typescript: [['tot', 'let total: number = 0;'], ['c', 'for (let i = start; i < stop; i += step) {'], ['body', '  total += i;'], '}', ['p', 'console.log(total);']],
      go: [['tot', 'total := 0'], ['c', 'for i := start; i < stop; i += step {'], ['body', '\ttotal += i'], '}', ['p', 'fmt.Println(total)']],
      rust: [['tot', 'let mut total = 0;'], ['c', 'for i in (start..stop).step_by(step) {'], ['body', '    total += i;'], '}', ['p', 'println!("{}", total);']],
      bash: [['tot', 'total=0'], ['c', 'for ((i = start; i < stop; i += step)); do'], ['body', '    total=$((total + i))'], 'done', ['p', 'echo "$total"']]
    },
    'cf-while': {
      python: [['set', 'money = 0'], ['set', 'weeks = 0'], ['c', 'while money < goal:'], ['b1', '    money += save'], ['b2', '    weeks += 1'], ['p', 'print(weeks, "weeks")']],
      java: [['set', 'int money = 0;'], ['set', 'int weeks = 0;'], ['c', 'while (money < goal) {'], ['b1', '    money += save;'], ['b2', '    weeks++;'], '}', ['p', 'System.out.println(weeks + " weeks");']],
      javascript: [['set', 'let money = 0;'], ['set', 'let weeks = 0;'], ['c', 'while (money < goal) {'], ['b1', '  money += save;'], ['b2', '  weeks++;'], '}', ['p', 'console.log(`${weeks} weeks`);']],
      typescript: [['set', 'let money: number = 0;'], ['set', 'let weeks: number = 0;'], ['c', 'while (money < goal) {'], ['b1', '  money += save;'], ['b2', '  weeks++;'], '}', ['p', 'console.log(`${weeks} weeks`);']],
      go: [['set', 'money := 0'], ['set', 'weeks := 0'], ['c', 'for money < goal { // Go writes while as for'], ['b1', '\tmoney += save'], ['b2', '\tweeks++'], '}', ['p', 'fmt.Println(weeks, "weeks")']],
      rust: [['set', 'let mut money = 0;'], ['set', 'let mut weeks = 0;'], ['c', 'while money < goal {'], ['b1', '    money += save;'], ['b2', '    weeks += 1;'], '}', ['p', 'println!("{} weeks", weeks);']],
      bash: [['set', 'money=0'], ['set', 'weeks=0'], ['c', 'while [ "$money" -lt "$goal" ]; do'], ['b1', '    money=$((money + save))'], ['b2', '    weeks=$((weeks + 1))'], 'done', ['p', 'echo "$weeks weeks"']]
    },
    'cf-dowhile': {
      java: [['set', 'int tries = 0;'], ['set', 'String guess;'], ['do', 'do {'], ['g', '    guess = keypad.next();'], ['t', '    tries++;'], ['c', '} while (!guess.equals(pin) && tries < 3);'], ['p', 'System.out.println(guess.equals(pin) ? "Unlocked" : "Locked");']],
      javascript: [['set', 'let tries = 0;'], ['set', 'let guess;'], ['do', 'do {'], ['g', '  guess = nextTry();'], ['t', '  tries++;'], ['c', '} while (guess !== pin && tries < 3);'], ['p', 'console.log(guess === pin ? "Unlocked" : "Locked");']],
      typescript: [['set', 'let tries: number = 0;'], ['set', 'let guess: string;'], ['do', 'do {'], ['g', '  guess = nextTry();'], ['t', '  tries++;'], ['c', '} while (guess !== pin && tries < 3);'], ['p', 'console.log(guess === pin ? "Unlocked" : "Locked");']],
      python: [['set', 'tries = 0'], ['do', 'while True:          # Python has no do-while'], ['g', '    guess = next_try()'], ['t', '    tries += 1'], ['c', '    if guess == pin or tries == 3:'], ['cb', '        break'], ['p', 'print("Unlocked" if guess == pin else "Locked")']],
      go: [['set', 'tries := 0'], ['set', 'var guess string'], ['do', 'for { // Go has no do-while'], ['g', '\tguess = nextTry()'], ['t', '\ttries++'], ['c', '\tif guess == pin || tries == 3 {'], ['cb', '\t\tbreak'], '\t}', '}', ['p', 'if guess == pin {'], ['p', '\tfmt.Println("Unlocked")'], ['p', '} else {'], ['p', '\tfmt.Println("Locked")'], '}'],
      rust: [['set', 'let mut tries = 0;'], ['do', 'let guess = loop { // Rust has no do-while'], ['g', '    let guess = next_try();'], ['t', '    tries += 1;'], ['c', '    if guess == pin || tries == 3 {'], ['cb', '        break guess;'], '    }', '};', ['p', 'println!("{}", if guess == pin { "Unlocked" } else { "Locked" });']],
      bash: [['set', 'tries=0'], ['do', 'while true; do       # bash has no do-while'], ['g', '    read -p "PIN: " guess'], ['t', '    tries=$((tries + 1))'], ['c', '    if [ "$guess" = "$pin" ] || [ "$tries" -eq 3 ]; then'], ['cb', '        break'], '    fi', 'done', ['p', 'if [ "$guess" = "$pin" ]; then echo "Unlocked"; else echo "Locked"; fi']]
    },
    'cf-foreach': {
      python: [['set', 'basket = input("Fruits: ").split(", ")'], ['c', 'for fruit in basket:'], ['pr', '    print("Wash the", fruit)'], ['d', 'print("All clean")']],
      java: [['set', 'String[] basket = scanner.nextLine().split(", ");'], ['c', 'for (String fruit : basket) {'], ['pr', '    System.out.println("Wash the " + fruit);'], '}', ['d', 'System.out.println("All clean");']],
      javascript: [['set', 'const basket = prompt("Fruits:").split(", ");'], ['c', 'for (const fruit of basket) {'], ['pr', '  console.log("Wash the", fruit);'], '}', ['d', 'console.log("All clean");']],
      typescript: [['set', 'const basket: string[] = (prompt("Fruits:") ?? "").split(", ");'], ['c', 'for (const fruit of basket) {'], ['pr', '  console.log("Wash the", fruit);'], '}', ['d', 'console.log("All clean");']],
      go: [['set', 'basket := strings.Split(line, ", ") // line is what you typed'], ['c', 'for _, fruit := range basket {'], ['pr', '\tfmt.Println("Wash the", fruit)'], '}', ['d', 'fmt.Println("All clean")']],
      rust: [['set', 'let basket: Vec<&str> = line.trim().split(", ").collect();'], ['c', 'for fruit in &basket {'], ['pr', '    println!("Wash the {}", fruit);'], '}', ['d', 'println!("All clean");']],
      bash: [['set', 'IFS=", " read -r -p "Fruits: " -a basket'], ['c', 'for fruit in "${basket[@]}"; do'], ['pr', '    echo "Wash the $fruit"'], 'done', ['d', 'echo "All clean"']]
    },
    'cf-nested-loops': {
      python: [['oc', 'for r in range(1, rows + 1):'], ['ic', '    for c in range(1, cols + 1):'], ['body', '        print(r * c, end=" ")'], ['nl', '    print()']],
      java: [['oc', 'for (int r = 1; r <= rows; r++) {'], ['ic', '    for (int c = 1; c <= cols; c++) {'], ['body', '        System.out.print(r * c + " ");'], '    }', ['nl', '    System.out.println();'], '}'],
      javascript: [['oc', 'for (let r = 1; r <= rows; r++) {'], '  let line = "";', ['ic', '  for (let c = 1; c <= cols; c++) {'], ['body', '    line += r * c + " ";'], '  }', ['nl', '  console.log(line);'], '}'],
      typescript: [['oc', 'for (let r = 1; r <= rows; r++) {'], '  let line: string = "";', ['ic', '  for (let c = 1; c <= cols; c++) {'], ['body', '    line += r * c + " ";'], '  }', ['nl', '  console.log(line);'], '}'],
      go: [['oc', 'for r := 1; r <= rows; r++ {'], ['ic', '\tfor c := 1; c <= cols; c++ {'], ['body', '\t\tfmt.Print(r*c, " ")'], '\t}', ['nl', '\tfmt.Println()'], '}'],
      rust: [['oc', 'for r in 1..=rows {'], ['ic', '    for c in 1..=cols {'], ['body', '        print!("{} ", r * c);'], '    }', ['nl', '    println!();'], '}'],
      bash: [['oc', 'for ((r = 1; r <= rows; r++)); do'], ['ic', '    for ((c = 1; c <= cols; c++)); do'], ['body', '        printf "%d " $((r * c))'], '    done', ['nl', '    echo'], 'done']
    },
    'cf-break': {
      python: [['set', 'nums = [4, 9, 7, 2, 8]   # the drawers you typed'], ['c', 'for x in nums:'], ['t', '    if x == target:'], ['fb', '        print("Found", x)'], ['brk', '        break'], ['d', 'print("Done")']],
      java: [['set', 'int[] nums = {4, 9, 7, 2, 8}; // the drawers you typed'], ['c', 'for (int x : nums) {'], ['t', '    if (x == target) {'], ['fb', '        System.out.println("Found " + x);'], ['brk', '        break;'], '    }', '}', ['d', 'System.out.println("Done");']],
      javascript: [['set', 'const nums = [4, 9, 7, 2, 8]; // the drawers you typed'], ['c', 'for (const x of nums) {'], ['t', '  if (x === target) {'], ['fb', '    console.log("Found", x);'], ['brk', '    break;'], '  }', '}', ['d', 'console.log("Done");']],
      typescript: [['set', 'const nums: number[] = [4, 9, 7, 2, 8]; // the drawers you typed'], ['c', 'for (const x of nums) {'], ['t', '  if (x === target) {'], ['fb', '    console.log("Found", x);'], ['brk', '    break;'], '  }', '}', ['d', 'console.log("Done");']],
      go: [['set', 'nums := []int{4, 9, 7, 2, 8} // the drawers you typed'], ['c', 'for _, x := range nums {'], ['t', '\tif x == target {'], ['fb', '\t\tfmt.Println("Found", x)'], ['brk', '\t\tbreak'], '\t}', '}', ['d', 'fmt.Println("Done")']],
      rust: [['set', 'let nums = [4, 9, 7, 2, 8]; // the drawers you typed'], ['c', 'for &x in &nums {'], ['t', '    if x == target {'], ['fb', '        println!("Found {}", x);'], ['brk', '        break;'], '    }', '}', ['d', 'println!("Done");']],
      bash: [['set', 'nums=(4 9 7 2 8)   # the drawers you typed'], ['c', 'for x in "${nums[@]}"; do'], ['t', '    if [ "$x" -eq "$target" ]; then'], ['fb', '        echo "Found $x"'], ['brk', '        break'], '    fi', 'done', ['d', 'echo "Done"']]
    },
    'cf-continue': {
      python: [['tot', 'total = 0'], ['c', 'for x in steps:'], ['t', '    if x < 0:'], ['cont', '        continue'], ['add', '    total += x'], ['p', 'print(total)']],
      java: [['tot', 'int total = 0;'], ['c', 'for (int x : steps) {'], ['t', '    if (x < 0) {'], ['cont', '        continue;'], '    }', ['add', '    total += x;'], '}', ['p', 'System.out.println(total);']],
      javascript: [['tot', 'let total = 0;'], ['c', 'for (const x of steps) {'], ['t', '  if (x < 0) {'], ['cont', '    continue;'], '  }', ['add', '  total += x;'], '}', ['p', 'console.log(total);']],
      typescript: [['tot', 'let total: number = 0;'], ['c', 'for (const x of steps) {'], ['t', '  if (x < 0) {'], ['cont', '    continue;'], '  }', ['add', '  total += x;'], '}', ['p', 'console.log(total);']],
      go: [['tot', 'total := 0'], ['c', 'for _, x := range steps {'], ['t', '\tif x < 0 {'], ['cont', '\t\tcontinue'], '\t}', ['add', '\ttotal += x'], '}', ['p', 'fmt.Println(total)']],
      rust: [['tot', 'let mut total = 0;'], ['c', 'for &x in &steps {'], ['t', '    if x < 0 {'], ['cont', '        continue;'], '    }', ['add', '    total += x;'], '}', ['p', 'println!("{}", total);']],
      bash: [['tot', 'total=0'], ['c', 'for x in "${steps[@]}"; do'], ['t', '    if [ "$x" -lt 0 ]; then'], ['cont', '        continue'], '    fi', ['add', '    total=$((total + x))'], 'done', ['p', 'echo "$total"']]
    },
    'cf-infinite': {
      python: [['set', 'i = 1'], ['c', 'while i <= 3:'], ['pr', '    print(i)'], ['up', '    i += 1'], ['d', 'print("Done")']],
      java: [['set', 'int i = 1;'], ['c', 'while (i <= 3) {'], ['pr', '    System.out.println(i);'], ['up', '    i++;'], '}', ['d', 'System.out.println("Done");']],
      javascript: [['set', 'let i = 1;'], ['c', 'while (i <= 3) {'], ['pr', '  console.log(i);'], ['up', '  i++;'], '}', ['d', 'console.log("Done");']],
      typescript: [['set', 'let i: number = 1;'], ['c', 'while (i <= 3) {'], ['pr', '  console.log(i);'], ['up', '  i++;'], '}', ['d', 'console.log("Done");']],
      go: [['set', 'i := 1'], ['c', 'for i <= 3 {'], ['pr', '\tfmt.Println(i)'], ['up', '\ti++'], '}', ['d', 'fmt.Println("Done")']],
      rust: [['set', 'let mut i = 1;'], ['c', 'while i <= 3 {'], ['pr', '    println!("{}", i);'], ['up', '    i += 1;'], '}', ['d', 'println!("Done");']],
      bash: [['set', 'i=1'], ['c', 'while [ "$i" -le 3 ]; do'], ['pr', '    echo "$i"'], ['up', '    i=$((i + 1))'], 'done', ['d', 'echo "Done"']]
    }
  };
  const NAME = { python: 'Python', java: 'Java', javascript: 'JavaScript', typescript: 'TypeScript', go: 'Go', rust: 'Rust', bash: 'bash' };

  /* ---------- the widgets ---------- */
  function define() {
    PK.draw.cfflow = flow;
    PK.draw.cfout = out;
    const D = PK.defs;
    const ints = s => { const v = PK.parseList(s); return v && v.every(Number.isInteger) ? v : null; };
    const words = s => String(s).split(',').map(x => x.trim()).filter(Boolean);
    const tf = b => b ? 'True' : 'False';
    const langsOf = el => { const l = (el.dataset.lang || 'python').split(/[\s,]+/).filter(x => NAME[x]); return l.length ? l : ['python']; };
    const codeFor = (key, langs) => { const o = {}; langs.forEach(l => { if (CODE[key][l]) o[l] = rows(CODE[key][l]); }); return o; };
    /* go(node, message, extras) adds one step, V holds the variables shown under the picture */
    function tale(chart) {
      const s = story(chart), V = {};
      const go = (n, msg, x = {}) => s.at(n, { skip: x.skip, print: x.print, from: x.from, more: x.more,
        f: { msg, line: 'line' in x ? x.line : n, calc: x.calc, vars: Object.keys(V).length ? Object.assign({}, V) : undefined, mood: x.mood || 'look', fx: x.fx, take: x.take } });
      return { go, V, frames: s.frames };
    }
    const row = (label, cells, cur, cls = {}) => ({ t: 'row', label, cells, idx: false, cls: Object.assign({}, cls, cur >= 0 ? { [cur]: 'look' } : {}), ptr: cur >= 0 ? { [cur]: 'now' } : {} });
    const add = (key, make) => { D[key] = el => { const langs = langsOf(el), o = make(langs[0], langs, el); o.code = codeFor(key, langs); return PK.widget(el, o); }; };
    const inside = l => l === 'python' ? 'indented' : l === 'bash' ? 'between then and fi' : 'inside the braces';

    /* 1. if */
    add('cf-if', l => ({
      title: 'if: run a line only when the answer is yes', sub: 'Type a temperature and watch which boxes light up.',
      ask: 'Before school your mum checks the weather. If it is hotter than 30 degrees you carry a water bottle. How does a program make the same choice?',
      rule: 'The lines inside an if run only when the condition is true',
      inputs: [{ k: 't', label: 'Temperature', type: 'num', val: 34, min: -20, max: 55 }],
      random: () => ({ t: 20 + Math.floor(Math.random() * 20) }),
      check: v => Number.isInteger(v.t) && v.t >= -20 && v.t <= 55 ? '' : 'Type a whole number from -20 to 55.',
      take: 'An if is a yes or no gate. The lines inside it run only on yes, and the line after the if runs every time.',
      frames: ({ t }) => {
        const C = { w: 340, h: 345, nodes: [['s', 170, 22, 'Start', 'term'], ['set', 170, 72, 'temp = ' + t], ['c', 170, 138, 'temp > 30 ?', 'dia'],
          ['b', 170, 208, 'print "Carry water"', 'io'], ['a', 170, 270, 'print "Off to school"', 'io'], ['e', 170, 322, 'End', 'term']],
          edges: [['s', 'set'], ['set', 'c'], ['c', 'b', 'Yes'], ['b', 'a'], ['c', 'a', 'No', { f: 'r', t: 'r', via: [[318, 138], [318, 270]] }], ['a', 'e']] };
        const { go, V, frames } = tale(C), yes = t > 30;
        go('s', 'The program starts at the top. It runs one line at a time, like reading a recipe.', { line: '', mood: 'idle' });
        V.temp = t;
        go('set', `The number goes into a box called temp. Now temp is ${t}.`, { calc: `temp = ${t}`, mood: 'work' });
        go('c', `The if asks one yes or no question. Is ${t} more than 30? ${yes ? 'Yes' : 'No'}.`, { calc: `${t} > 30 → ${tf(yes)}`, mood: 'think', skip: yes ? ['c-a'] : ['c-b', 'b', 'b-a'] });
        if (yes) go('b', `The answer is yes, so the line ${inside(l)} runs. It prints a reminder.`, { print: 'Carry a water bottle', mood: 'work', calc: 'condition true → run the inside line' });
        go('a', yes ? 'This line is outside the if. It runs whatever the answer was.' : `The answer is no, so the program jumps over the line ${inside(l)} and lands here. Try a hotter day and see the other path.`, { print: 'Off to school', mood: yes ? 'work' : 'look', calc: yes ? '' : 'condition false → skip the inside line' });
        go('e', `Done. ${yes ? 'Both' : 'Only one of the'} print lines ran.`, { line: '', mood: 'happy', fx: 'burst' });
        return frames();
      }
    }));

    /* 2. if-else */
    add('cf-ifelse', l => ({
      title: 'if-else: pick one of two roads', sub: 'One road for yes, one road for no. Exactly one of them runs.',
      ask: 'At a polling booth the officer checks your age. If you are 18 or older you vote, else you are told how long to wait. How does a program choose between two answers?',
      rule: 'if runs on true, else runs on false, never both',
      inputs: [{ k: 'a', label: 'Age', type: 'num', val: 15, min: 0, max: 120 }],
      random: () => ({ a: 10 + Math.floor(Math.random() * 20) }),
      check: v => Number.isInteger(v.a) && v.a >= 0 && v.a <= 120 ? '' : 'Type an age from 0 to 120.',
      take: 'With else, one of the two roads always runs. The if road on true, the else road on false.',
      frames: ({ a }) => {
        const C = { w: 360, h: 355, nodes: [['s', 180, 22, 'Start', 'term'], ['set', 180, 72, 'age = ' + a], ['c', 180, 138, 'age >= 18 ?', 'dia'],
          ['y', 90, 212, 'print "Vote!"', 'io'], ['n', 270, 212, 'print "Wait"', 'io'], ['a', 180, 280, 'print "Thank you"', 'io'], ['e', 180, 332, 'End', 'term']],
          edges: [['s', 'set'], ['set', 'c'], ['c', 'y', 'Yes', { f: 'l' }], ['c', 'n', 'No', { f: 'r' }], ['y', 'a'], ['n', 'a'], ['a', 'e']] };
        const { go, V, frames } = tale(C), yes = a >= 18;
        go('s', 'The program starts at the top.', { line: '', mood: 'idle' });
        V.age = a;
        go('set', `The age you typed goes into the box age. Now age is ${a}.`, { calc: `age = ${a}`, mood: 'work' });
        go('c', `Is ${a} at least 18? ${yes ? 'Yes, so the left road opens.' : 'No, so the right road, the else, opens.'}`, { calc: `${a} >= 18 → ${tf(yes)}`, mood: 'think', skip: yes ? ['c-n', 'n', 'n-a'] : ['c-y', 'y', 'y-a'] });
        if (yes) go('y', 'The if road runs. The else road is skipped completely.', { print: 'You can vote', mood: 'happy' });
        else go('n', `The else road runs. ${18 - a} more year${18 - a === 1 ? '' : 's'} to wait.`, { print: `Wait ${18 - a} more years`, line: ['el', 'n'], mood: 'work', calc: `18 − ${a} = ${18 - a}` });
        go('a', 'Both roads meet again here. This line runs for everyone.', { print: 'Thank you', mood: 'work' });
        go('e', 'Done. Exactly one of the two roads ran.', { line: '', mood: 'happy', fx: 'burst' });
        return frames();
      }
    }));

    /* 3. else-if ladder */
    add('cf-elif', l => {
      const elif = l === 'python' || l === 'bash' ? 'elif' : 'else if';
      return {
        title: `if, ${elif}, else: a ladder of questions`, sub: 'The program asks from the top and stops at the first yes.',
        ask: 'Your teacher turns marks into a grade: 90 and above is A, 75 and above is B, 50 and above is C. If someone has 95, why do they not also get B and C?',
        rule: 'Check from the top. The first true wins, the rest are skipped',
        inputs: [{ k: 'm', label: 'Marks', type: 'num', val: 72, min: 0, max: 100 }],
        random: () => ({ m: Math.floor(Math.random() * 101) }),
        check: v => Number.isInteger(v.m) && v.m >= 0 && v.m <= 100 ? '' : 'Type marks from 0 to 100.',
        take: `In an ${elif} ladder only one step runs: the first one whose question is true. Put the strictest question at the top.`,
        frames: ({ m }) => {
          const T = [['c1', 'g1', 90, 'A'], ['c2', 'g2', 75, 'B'], ['c3', 'g3', 50, 'C']], X = 362, Y = [135, 205, 275];
          const nodes = [['s', 120, 22, 'Start', 'term'], ['set', 120, 70, 'marks = ' + m]], edges = [['s', 'set'], ['set', 'c1']];
          T.forEach(([c, g, lim, gr], i) => {
            nodes.push([c, 120, Y[i], `marks >= ${lim} ?`, 'dia'], [g, 285, Y[i], `grade = "${gr}"`]);
            edges.push([c, g, 'Yes', { f: 'r', t: 'l' }], [c, i < 2 ? T[i + 1][0] : 'g4', 'No'], [g, 'p', '', { f: 'r', t: 'r', via: [[X, Y[i]], [X, 400]] }]);
          });
          nodes.push(['g4', 120, 340, 'grade = "Keep trying"'], ['p', 120, 400, 'print(grade)', 'io'], ['e', 120, 452, 'End', 'term']);
          edges.push(['g4', 'p'], ['p', 'e']);
          const { go, V, frames } = tale({ w: 380, h: 475, nodes, edges });
          go('s', 'The program starts at the top.', { line: '', mood: 'idle' });
          V.marks = m;
          go('set', `marks is now ${m}.`, { calc: `marks = ${m}`, mood: 'work' });
          let won = -1;
          for (let i = 0; i < T.length; i++) {
            const [c, g, lim, gr] = T[i], yes = m >= lim, rest = [];
            if (yes) { for (let j = i + 1; j < T.length; j++) rest.push(T[j][0], T[j][1]); rest.push(i < 2 ? c + '-' + T[i + 1][0] : c + '-g4', 'g4'); }
            go(c, `${i ? `${elif} asks the next question.` : 'The ladder starts.'} Is ${m} at least ${lim}? ${yes ? 'Yes!' : 'No, so go one step down.'}`, { calc: `${m} >= ${lim} → ${tf(yes)}`, mood: 'think', skip: yes ? rest : [c + '-' + g, g] });
            if (yes) { V.grade = gr; go(g, `The first yes wins. grade becomes "${gr}". Every question below is skipped, so ${m} does not also get the lower grades.`, { calc: `grade = "${gr}"`, mood: 'happy' }); won = i; break; }
          }
          if (won < 0) { V.grade = 'Keep trying'; go('g4', 'Every question said no, so the else at the bottom catches it.', { line: ['el', 'g4'], calc: 'all false → else', mood: 'work' }); }
          go('p', 'All the roads meet here, and the grade is printed.', { print: V.grade, mood: 'work' });
          go('e', 'Done. Exactly one grade line ran.', { line: '', mood: 'happy', fx: 'burst' });
          return frames();
        }
      };
    });

    /* 4. nested if */
    add('cf-nested', () => ({
      title: 'Nested if: a question inside a question', sub: 'The inside question is asked only when the outside answer is yes.',
      ask: 'At the cinema the guard first asks: do you have a ticket? Only if you do, the next question comes: are you 13 or older for this film? How does code ask a question inside another?',
      rule: 'The inner if is checked only when the outer if is true',
      inputs: [{ k: 'tk', label: 'Ticket', type: 'seg', val: 'yes', opts: [['yes', '🎟️ Has ticket'], ['no', '🚫 No ticket']] }, { k: 'a', label: 'Age', type: 'num', val: 10, min: 1, max: 100 }],
      check: v => Number.isInteger(v.a) && v.a >= 1 && v.a <= 100 ? '' : 'Type an age from 1 to 100.',
      take: 'A nested if is a gate behind a gate. Without a ticket, the age question is never even asked.',
      frames: ({ tk, a }) => {
        const T = tk === 'yes';
        const C = { w: 440, h: 392, nodes: [['s', 220, 22, 'Start', 'term'], ['c1', 220, 80, 'has_ticket ?', 'dia'], ['c2', 120, 160, 'age >= 13 ?', 'dia'], ['buy', 345, 160, 'print "Buy ticket"', 'io'],
          ['en', 75, 245, 'print "Enjoy"', 'io'], ['ad', 240, 245, 'print "Need adult"', 'io'], ['bye', 220, 318, 'print "Bye"', 'io'], ['e', 220, 370, 'End', 'term']],
          edges: [['s', 'c1'], ['c1', 'c2', 'Yes', { f: 'l' }], ['c1', 'buy', 'No', { f: 'r' }], ['c2', 'en', 'Yes'], ['c2', 'ad', 'No', { f: 'r' }],
            ['en', 'bye'], ['ad', 'bye'], ['buy', 'bye', '', { via: [[345, 281]] }], ['bye', 'e']] };
        const { go, V, frames } = tale(C);
        V.has_ticket = tf(T); V.age = a;
        go('s', `The program starts. has_ticket is ${tf(T)} and age is ${a}.`, { line: 'set', calc: `has_ticket = ${tf(T)}, age = ${a}`, mood: 'idle' });
        go('c1', `The outer question: has a ticket? ${T ? 'Yes, so we go inside.' : 'No, so the whole inside part is skipped.'}`, { calc: `has_ticket → ${tf(T)}`, mood: 'think', skip: T ? ['c1-buy', 'buy', 'buy-bye'] : ['c1-c2', 'c2', 'c2-en', 'c2-ad', 'en', 'ad', 'en-bye', 'ad-bye'] });
        if (T) {
          const old = a >= 13;
          go('c2', `Now the inner question is asked. Is ${a} at least 13? ${old ? 'Yes.' : 'No.'}`, { calc: `${a} >= 13 → ${tf(old)}`, mood: 'think', skip: old ? ['c2-ad', 'ad', 'ad-bye'] : ['c2-en', 'en', 'en-bye'] });
          if (old) go('en', 'Both answers were yes, so the deepest line runs.', { print: 'Enjoy the movie', mood: 'happy' });
          else go('ad', 'Ticket yes, but age no, so the inner else runs.', { print: 'Come with an adult', line: ['el2', 'ad'], mood: 'work' });
        } else go('buy', 'The outer else runs. Notice the age question was never asked at all.', { print: 'Buy a ticket first', line: ['el1', 'buy'], mood: 'work' });
        go('bye', 'All roads meet here. This line is not inside any if.', { print: 'Bye', mood: 'work' });
        go('e', T ? 'Done. Two questions were asked.' : 'Done. Only one question was asked.', { line: '', mood: 'happy', fx: 'burst' });
        return frames();
      }
    }));

    /* 5. switch, match or case */
    add('cf-switch', (l, langs, el) => {
      const word = { python: 'match', rust: 'match', bash: 'case' }[l] || 'switch';
      const fall = C_LIKE.includes(l), stopWord = fall ? 'break' : l === 'bash' ? ';;' : 'done';
      const dflt = { python: 'case _', rust: '_', bash: '*)' }[l] || 'default';
      const inputs = [{ k: 'lt', label: 'Light', type: 'seg', val: 'red', opts: [['red', '🔴 Red'], ['yellow', '🟡 Yellow'], ['green', '🟢 Green'], ['blue', '🔵 Blue']] }];
      if (fall) inputs.push({ k: 'bk', label: 'break after red', type: 'seg', val: 'keep', opts: [['keep', '✅ Keep it'], ['forget', '🙈 Forget it']] });
      return {
        title: `${word}: one value, many cases`, sub: fall ? 'Pick a light colour. Then try forgetting a break.' : 'Pick a light colour and watch which case runs.',
        ask: 'At a traffic signal red means stop, yellow means slow down, green means go. When one value can have many answers, is there a neater way than a long if-else ladder?',
        rule: fall ? 'The value is matched with each case. The matching case runs, break jumps out' : 'The value is matched with each case. The first match runs, then the program leaves',
        inputs,
        take: fall ? `${word} picks one case for one value. A missing break lets the code fall into the next case, so put a break at the end of every case.`
          : l === 'bash' ? 'case picks the first pattern that fits. ;; ends that branch, and *) catches everything else.'
          : `${word} picks one case for one value and stops by itself. It never falls into the next case.`,
        frames: ({ lt, bk }) => {
          const forget = fall && bk === 'forget';
          el.classList.toggle('cf-nobrk', forget);
          const K = [['c1', 'g1', 'red', 'Stop'], ['c2', 'g2', 'yellow', 'Slow down'], ['c3', 'g3', 'green', 'Go']], X = 435, Y = [135, 205, 275];
          const nodes = [['s', 125, 22, 'Start', 'term'], ['set', 125, 70, `light = "${lt}"`]], edges = [['s', 'set'], ['set', 'c1']];
          K.forEach(([c, g, col, say], i) => {
            nodes.push([c, 125, Y[i], `case "${col}" ?`, 'dia'], [g, 330, Y[i], `print "${say}"`, 'io']);
            edges.push([c, g, 'Yes', { f: 'r', t: 'l' }], [c, i < 2 ? K[i + 1][0] : 'gd', 'No']);
            if (!(i === 0 && forget)) edges.push([g, 'e', stopWord, { f: 'r', t: 'r', via: [[X, Y[i]], [X, 400]] }]);
          });
          if (forget) edges.push(['g1', 'g2', 'no break!']);
          nodes.push(['gd', 125, 340, 'print "Careful"', 'io'], ['e', 125, 400, 'End', 'term']);
          edges.push(['gd', 'e']);
          const { go, V, frames } = tale({ w: 450, h: 422, nodes, edges });
          go('s', 'The program starts.', { line: '', mood: 'idle' });
          V.light = `"${lt}"`;
          go('set', `light is now "${lt}".`, { calc: `light = "${lt}"`, line: ['set', 'sw'], mood: 'work' });
          const hit = K.findIndex(k => k[2] === lt);
          for (let i = 0; i < K.length; i++) {
            const [c, g, col] = K[i], yes = i === hit;
            go(c, `Does "${lt}" match the case "${col}"? ${yes ? 'Yes!' : 'No, try the next case.'}`, { calc: `"${lt}" == "${col}" → ${tf(yes)}`, mood: 'think', skip: yes ? [] : [c + '-' + g, g] });
            if (yes) {
              go(g, 'The matching case runs.', { print: K[i][3], mood: 'work' });
              if (i === 0 && forget) {
                go('g2', 'There is no break here, so the program falls into the next case and runs it too, without checking yellow.', { print: 'Slow down', mood: 'sad', fx: 'shake', calc: 'no break → fall through', from: 'g1' });
                go('e', 'The break under yellow finally jumps out. Two lines printed for one red light: that is the fall through bug.', { line: 'brk2', mood: 'sad', from: 'g2' });
              } else go('e', fall ? 'break jumps straight to the end. The cases below are not checked.' : l === 'bash' ? ';; ends this branch and jumps to esac. The patterns below are not checked.' : `The ${word} is finished after one case. The cases below are not checked.`,
                { line: fall || l === 'bash' ? 'brk' + (i + 1) : '', mood: 'happy', fx: 'burst', calc: 'one case ran → leave' });
              return frames();
            }
          }
          go('gd', `No case matched, so ${dflt} runs. It catches every value you did not plan for.`, { print: 'Careful, light is broken', line: ['cd', 'gd'], mood: 'work', calc: `no match → ${dflt}` });
          go('e', `Done. ${dflt} is the safety net.`, { line: '', mood: 'happy', fx: 'burst' });
          return frames();
        }
      };
    });

    /* 6. for loop */
    add('cf-for', l => ({
      title: 'for loop: count from start to stop', sub: 'Pick where to start, where to stop and how big each jump is.',
      ask: 'A teacher adds the roll numbers 1, 2, 3, 4 and 5 on the board one at a time. How does a program repeat the same adding step a fixed number of times?',
      rule: 'Set i, check i, run the body, move i, check again',
      inputs: [{ k: 'a', label: 'start', type: 'num', val: 1, min: -20, max: 50 }, { k: 'b', label: 'stop', type: 'num', val: 6, min: -20, max: 60 }, { k: 'st', label: 'step', type: 'num', val: 1, min: 1, max: 10 }],
      random: () => { const a = Math.floor(Math.random() * 5), st = 1 + Math.floor(Math.random() * 3); return { a, b: a + st * (2 + Math.floor(Math.random() * 4)), st }; },
      check: v => [v.a, v.b, v.st].every(Number.isInteger) && v.st >= 1 && v.st <= 10 && Math.max(0, Math.ceil((v.b - v.a) / v.st)) <= 10 ? '' : 'Use whole numbers, a step from 1 to 10, and at most 10 rounds.',
      take: l === 'python' ? 'range(start, stop, step) stops before stop. The three parts of the loop hide inside range.'
        : l === 'rust' ? 'start..stop stops before stop, and step_by sets the jump. The loop moves i for you.'
        : 'The for line holds three parts: where i starts, the check, and the jump. The check runs before every round.',
      frames: ({ a, b, st }) => {
        const C = { w: 380, h: 448, nodes: [['s', 190, 22, 'Start', 'term'], ['tot', 190, 68, 'total = 0'], ['ini', 190, 116, `i = ${a}`], ['c', 190, 180, `i < ${b} ?`, 'dia'],
          ['body', 190, 250, 'total += i'], ['up', 190, 305, `i += ${st}`], ['p', 190, 375, 'print(total)', 'io'], ['e', 190, 425, 'End', 'term']],
          edges: [['s', 'tot'], ['tot', 'ini'], ['ini', 'c'], ['c', 'body', 'Yes'], ['body', 'up'], ['up', 'c', '', { f: 'l', t: 'l', via: [[40, 305], [40, 180]] }],
            ['c', 'p', 'No', { f: 'r', t: 'r', via: [[340, 180], [340, 375]] }], ['p', 'e']] };
        const { go, V, frames } = tale(C);
        let total = 0, i = a, round = 0;
        go('s', 'The program starts.', { line: '', mood: 'idle' });
        V.total = 0;
        go('tot', 'total starts at 0, an empty piggy bank.', { calc: 'total = 0', mood: 'work' });
        V.i = i;
        go('ini', `The loop sets i to the start, ${a}. This happens only once.`, { line: 'c', calc: `i = ${a}`, mood: 'work' });
        for (;;) {
          const yes = i < b;
          go('c', `Check: is ${i} less than ${b}? ${yes ? 'Yes, so run the body.' : 'No, so the loop is over.'}`, { line: 'c', calc: `${i} < ${b} → ${tf(yes)}`, mood: 'think', skip: yes ? ['c-p'] : ['c-body'] });
          if (!yes) break;
          round++; total += i; V.total = total; V.round = round;
          go('body', `Round ${round}. Add ${i} to total. total is now ${total}.`, { calc: `total = ${total - i} + ${i} = ${total}`, mood: 'work' });
          i += st; V.i = i;
          go('up', `Move i forward by ${st}. i is now ${i}. Then back up to the check.`, { line: 'c', calc: `i = ${i - st} + ${st} = ${i}`, mood: 'work' });
        }
        go('p', `The loop ran ${round} time${round === 1 ? '' : 's'}. Print the total.`, { print: total, mood: 'work' });
        go('e', `Done. ${round ? `i went from ${a} up to ${i}, and ${b} itself was never added.` : 'The check said no on the very first try, so the body never ran.'}`, { line: '', mood: 'happy', fx: 'burst' });
        return frames();
      }
    }));

    /* 7. while loop */
    add('cf-while', l => ({
      title: 'while loop: repeat until the goal is reached', sub: 'You do not know the number of rounds in advance. The loop keeps going while the question says yes.',
      ask: 'You want a cricket bat that costs 500 rupees and you save 120 rupees every week. How many weeks will it take?',
      rule: 'Check first, run the body, come back and check again',
      inputs: [{ k: 'goal', label: 'goal', type: 'num', val: 500, min: 0, max: 5000, w: 90 }, { k: 'save', label: 'save per week', type: 'num', val: 120, min: 1, max: 5000, w: 90 }],
      random: () => ({ goal: 100 * (2 + Math.floor(Math.random() * 8)), save: 50 + 10 * Math.floor(Math.random() * 15) }),
      check: v => Number.isInteger(v.goal) && Number.isInteger(v.save) && v.goal >= 0 && v.save >= 1 && Math.ceil(v.goal / v.save) <= 12 ? '' : 'Pick numbers so the goal is reached in 12 weeks or fewer.',
      take: (l === 'go' ? 'Go has no while keyword: for with only a condition is its while loop. ' : '') + 'A while loop is for "keep going until". Something inside the body must change, here money, or the question never turns into no.',
      frames: ({ goal, save }) => {
        const C = { w: 380, h: 420, nodes: [['s', 190, 22, 'Start', 'term'], ['set', 190, 70, 'money = 0, weeks = 0'], ['c', 190, 140, `money < ${goal} ?`, 'dia'],
          ['b1', 190, 212, `money += ${save}`], ['b2', 190, 266, 'weeks += 1'], ['p', 190, 345, 'print(weeks)', 'io'], ['e', 190, 397, 'End', 'term']],
          edges: [['s', 'set'], ['set', 'c'], ['c', 'b1', 'Yes'], ['b1', 'b2'], ['b2', 'c', '', { f: 'l', t: 'l', via: [[30, 266], [30, 140]] }],
            ['c', 'p', 'No', { f: 'r', t: 'r', via: [[350, 140], [350, 345]] }], ['p', 'e']] };
        const { go, V, frames } = tale(C);
        let money = 0, weeks = 0;
        go('s', 'The program starts.', { line: '', mood: 'idle' });
        V.money = 0; V.weeks = 0;
        go('set', 'Both counters start at 0.', { calc: 'money = 0, weeks = 0', mood: 'work' });
        for (;;) {
          const yes = money < goal;
          go('c', `Is ${money} less than ${goal}? ${yes ? 'Yes, not enough yet. Save again.' : 'No, the goal is reached. Leave the loop.'}`, { calc: `${money} < ${goal} → ${tf(yes)}`, mood: 'think', skip: yes ? ['c-p'] : ['c-b1'] });
          if (!yes) break;
          money += save; V.money = money;
          go('b1', `Put ${save} more in the box. money is now ${money}.`, { calc: `money = ${money - save} + ${save} = ${money}`, mood: 'work' });
          weeks++; V.weeks = weeks;
          go('b2', `One more week has passed. weeks is ${weeks}. Back to the question.`, { calc: `weeks = ${weeks}`, mood: 'work' });
        }
        go('p', `It takes ${weeks} week${weeks === 1 ? '' : 's'}.`, { print: `${weeks} weeks`, mood: 'happy' });
        go('e', `Done. The loop ran ${weeks} time${weeks === 1 ? '' : 's'}, and nobody had to say that number in advance.`, { line: '', mood: 'happy', fx: 'burst' });
        return frames();
      }
    }));

    /* 8. do-while, or how a language without it writes it */
    add('cf-dowhile', l => {
      const real = C_LIKE.includes(l), how = { python: 'while True with a break at the bottom', go: 'for with a break at the bottom', rust: 'loop with a break at the bottom', bash: 'while true with a break at the bottom' }[l];
      return {
        title: real ? 'do-while: run first, ask after' : 'Run first, ask after (do-while)', sub: real ? 'Type the phone PIN and the tries someone makes. The body always runs at least once.' : `${NAME[l]} has no do-while, so it writes the same idea as ${how}.`,
        ask: 'A phone asks for your PIN at least once, even if you type it right the first time. After 3 wrong tries it locks. Which loop asks the question at the end instead of the start?',
        rule: 'The body runs once before the first check',
        inputs: [{ k: 'pin', label: 'PIN', type: 'text', val: '2580', w: 80 }, { k: 'tries', label: 'Tries typed', type: 'text', val: '1111, 2580', w: 180 }],
        random: () => [{ pin: '2580', tries: '2580' }, { pin: '2580', tries: '1111, 2580' }, { pin: '4321', tries: '1234, 0000, 9999' }][Math.floor(Math.random() * 3)],
        check: v => { const t = words(v.tries); return /^\d{4}$/.test(String(v.pin).trim()) && t.length >= 1 && t.length <= 3 && t.every(x => /^\d{4}$/.test(x)) && (t.includes(String(v.pin).trim()) || t.length === 3) ? '' : 'Use a 4 digit PIN and 1 to 3 tries of 4 digits. Either include the right PIN or give all 3 tries.'; },
        take: real ? 'Use do-while when the body must run at least once, like asking for a PIN or showing a menu.' : `Use this pattern when the body must run at least once. In ${NAME[l]} it is ${how}.`,
        frames: ({ pin, tries }) => {
          pin = String(pin).trim();
          const T = words(tries);
          const C = { w: 395, h: 392, nodes: [['s', 190, 22, 'Start', 'term'], ['set', 190, 68, 'tries = 0'], ['g', 190, 124, 'guess = next try', 'io'], ['t', 190, 176, 'tries += 1'],
            ['c', 190, 244, 'wrong and tries < 3 ?', 'dia'], ['p', 190, 318, 'print result', 'io'], ['e', 190, 368, 'End', 'term']],
            edges: [['s', 'set'], ['set', 'g'], ['g', 't'], ['t', 'c'], ['c', 'g', 'Yes, again', { f: 'r', t: 'r', via: [[378, 244], [378, 124]] }], ['c', 'p', 'No'], ['p', 'e']] };
          const { go, V, frames } = tale(C);
          let n = 0, guess = '';
          go('s', 'The program starts.', { line: '', mood: 'idle' });
          V.tries = 0;
          go('set', 'tries starts at 0. Notice there is no question before the body.', { calc: 'tries = 0', mood: 'work' });
          for (;;) {
            guess = T[n]; V.guess = guess;
            go('g', n ? 'Back to the top of the body. Read the next try.' : 'Just run the body. Read the first try without asking anything.', { line: ['do', 'g'], calc: `guess = ${guess}`, mood: 'work' });
            n++; V.tries = n;
            go('t', `Count the try. tries is ${n}.`, { calc: `tries = ${n}`, mood: 'work' });
            const again = guess !== pin && n < 3;
            go('c', `Now, at the bottom, the question. Wrong PIN and fewer than 3 tries? ${again ? 'Yes, so go round again.' : guess === pin ? 'No, the PIN is right.' : 'No, 3 tries are used up.'}`,
              { line: ['c', 'cb'], calc: `${guess} ≠ ${pin} → ${tf(guess !== pin)}, ${n} < 3 → ${tf(n < 3)}`, mood: 'think', skip: again ? ['c-p'] : ['c-g'] });
            if (!again) break;
          }
          const ok = guess === pin;
          go('p', ok ? `Unlocked after ${n} tr${n === 1 ? 'y' : 'ies'}.` : 'Three wrong tries. The phone locks.', { print: ok ? 'Unlocked' : 'Locked', mood: ok ? 'happy' : 'sad', fx: ok ? 'burst' : 'shake' });
          go('e', n === 1 ? 'Done. The body ran once before the question was ever asked. A plain while asks first.' : `Done. The body ran ${n} times, and the question came after each run.`, { line: '', mood: 'happy' });
          return frames();
        }
      };
    });

    /* 9. for-each */
    add('cf-foreach', () => ({
      title: 'for-each: visit every item once', sub: 'Type what is in the basket. The loop picks each item in turn.',
      ask: 'You bring a basket of fruit home and wash each one. You do not count, you just take the next fruit until the basket is empty. How does code do the same?',
      rule: 'The body runs once for each item, in order',
      inputs: [{ k: 'items', label: 'Basket', type: 'text', val: 'apple, banana, mango', w: 230 }],
      random: () => ({ items: [['guava', 'grapes'], ['kiwi', 'apple', 'plum', 'pear'], ['mango']][Math.floor(Math.random() * 3)].join(', ') }),
      check: v => { const t = words(v.items); return t.length <= 6 && t.every(x => x.length <= 12) ? '' : 'Up to 6 items, each 12 letters or fewer, split by commas.'; },
      take: 'for-each hides the counting. No index, no off by one mistakes: every item is visited exactly once.',
      frames: ({ items }) => {
        const B = words(items);
        const C = { w: 360, h: 362, nodes: [['s', 180, 22, 'Start', 'term'], ['c', 180, 90, 'next item left ?', 'dia'], ['f', 180, 160, 'fruit = next item'], ['pr', 180, 222, 'print "Wash", fruit', 'io'],
          ['d', 180, 290, 'print "All clean"', 'io'], ['e', 180, 340, 'End', 'term']],
          edges: [['s', 'c'], ['c', 'f', 'Yes'], ['f', 'pr'], ['pr', 'c', '', { f: 'l', t: 'l', via: [[22, 222], [22, 90]] }], ['c', 'd', 'No', { f: 'r', t: 'r', via: [[338, 90], [338, 290]] }], ['d', 'e']] };
        const { go, V, frames } = tale(C), done = {};
        const bask = cur => row('🧺 basket', B, cur, done);
        go('s', `The basket has ${B.length} item${B.length === 1 ? '' : 's'}.`, { line: 'set', mood: 'idle', more: bask(-1), calc: `basket = [${B.join(', ')}]` });
        B.forEach((x, i) => {
          go('c', `Is there another item? Yes, item ${i + 1} of ${B.length}.`, { calc: `${B.length - i} left → True`, mood: 'think', more: bask(-1), skip: ['c-d'] });
          V.fruit = x;
          go('f', `The loop hands you the next one. fruit is now "${x}".`, { line: 'c', calc: `fruit = "${x}"`, mood: 'work', more: bask(i) });
          go('pr', `Wash the ${x}.`, { print: `Wash the ${x}`, mood: 'work', more: bask(i) });
          done[i] = 'done';
        });
        go('c', 'Is there another item? No, the basket is empty.', { calc: '0 left → False', mood: 'think', more: bask(-1), skip: ['c-f'] });
        go('d', 'The loop is over. This line runs once.', { print: 'All clean', mood: 'happy', more: bask(-1) });
        go('e', `Done. The body ran ${B.length} time${B.length === 1 ? '' : 's'}, once for each item.`, { line: '', mood: 'happy', fx: 'burst', more: bask(-1) });
        return frames();
      }
    }));

    /* 10. nested loops */
    add('cf-nested-loops', () => ({
      title: 'Nested loops: a loop inside a loop', sub: 'The inner loop runs all the way through for every single round of the outer loop.',
      ask: 'The minute hand goes round 60 times for each single hour. A times table works the same way: for each row, you fill every column. How does code repeat inside a repeat?',
      rule: 'For each outer round, the inner loop runs from start to end',
      inputs: [{ k: 'rows', label: 'rows', type: 'num', val: 3, min: 1, max: 4 }, { k: 'cols', label: 'cols', type: 'num', val: 4, min: 1, max: 5 }],
      random: () => ({ rows: 2 + Math.floor(Math.random() * 3), cols: 2 + Math.floor(Math.random() * 4) }),
      check: v => Number.isInteger(v.rows) && Number.isInteger(v.cols) && v.rows >= 1 && v.rows <= 4 && v.cols >= 1 && v.cols <= 5 ? '' : 'Use 1 to 4 rows and 1 to 5 columns.',
      take: 'The inner body runs rows × cols times. That is why two loops inside each other can get slow on big inputs.',
      frames: ({ rows: R, cols: Q }) => {
        const C = { w: 400, h: 372, screen: false, nodes: [['s', 200, 22, 'Start', 'term'], ['oc', 200, 80, 'next r ?', 'dia'], ['ic', 200, 155, 'next c ?', 'dia'], ['body', 200, 225, 'print r × c', 'io'],
          ['nl', 200, 290, 'new line', 'io'], ['e', 200, 350, 'End', 'term']],
          edges: [['s', 'oc'], ['oc', 'ic', 'Yes'], ['ic', 'body', 'Yes'], ['body', 'ic', '', { f: 'l', t: 'l', via: [[70, 225], [70, 155]] }], ['ic', 'nl', 'No', { f: 'r', t: 'r', via: [[350, 155], [350, 290]] }],
            ['nl', 'oc', '', { f: 'l', t: 'l', via: [[28, 290], [28, 80]] }], ['oc', 'e', 'No', { f: 'r', t: 'r', via: [[385, 80], [385, 350]] }]] };
        const { go, V, frames } = tale(C);
        const grid = Array.from({ length: R }, () => Array(Q).fill(null)), lines = [''];
        const pic = (cr, cc) => [{ t: 'grid', label: '🧮 Times table', rows: grid.map(r => r.slice()), rlab: grid.map((_, i) => 'r=' + (i + 1)), clab: Array.from({ length: Q }, (_, j) => 'c=' + (j + 1)), cls: cr >= 0 ? { [cr + ',' + cc]: 'look' } : {}, sq: true },
          { t: 'cfout', lines: lines.filter((x, i) => x || i < lines.length - 1).slice(-5), fresh: true }];
        let runs = 0;
        go('s', `The outer loop will give ${R} rows. For each row the inner loop gives ${Q} columns.`, { line: '', mood: 'idle', more: pic(-1) });
        for (let r = 1; r <= R; r++) {
          V.r = r; delete V.c;
          go('oc', `Outer loop: next row? Yes, r = ${r}.`, { calc: `r = ${r}`, mood: 'think', skip: ['oc-e'], more: pic(-1) });
          for (let c = 1; c <= Q; c++) {
            V.c = c;
            go('ic', `Inner loop: next column? Yes, c = ${c}.`, { calc: `c = ${c}`, mood: 'think', skip: ['ic-nl'], more: pic(-1) });
            grid[r - 1][c - 1] = r * c; lines[lines.length - 1] += (r * c) + ' '; runs++;
            V.runs = runs;
            go('body', `Print ${r} × ${c} = ${r * c}.`, { calc: `${r} × ${c} = ${r * c}`, mood: 'work', more: pic(r - 1, c - 1) });
          }
          go('ic', `Inner loop: next column? No, all ${Q} done for this row.`, { mood: 'think', skip: ['ic-body'], more: pic(-1) });
          lines.push('');
          go('nl', 'Start a new line. Then back to the outer loop.', { mood: 'work', more: pic(-1) });
        }
        go('oc', 'Outer loop: next row? No, every row is done.', { mood: 'think', skip: ['oc-ic'], more: pic(-1) });
        go('e', `Done. The inner body ran ${R} × ${Q} = ${runs} times.`, { line: '', mood: 'happy', fx: 'burst', calc: `${R} × ${Q} = ${runs}`, more: pic(-1) });
        return frames();
      }
    }));

    /* 11. break */
    add('cf-break', () => ({
      title: 'break: stop the loop early', sub: 'Search a list. As soon as the number is found, break jumps out.',
      ask: 'You are looking for your house key in a row of drawers. Once you find it, you stop opening drawers. How does a loop stop before the end?',
      rule: 'break leaves the loop at once, the rest of the items are not visited',
      inputs: [{ k: 'nums', label: 'Drawers', type: 'text', val: '4, 9, 7, 2, 8', w: 170 }, { k: 'target', label: 'Look for', type: 'num', val: 7 }],
      random: () => { const a = Array.from({ length: 6 }, () => 1 + Math.floor(Math.random() * 20)); return { nums: a.join(', '), target: Math.random() < 0.8 ? a[Math.floor(Math.random() * 6)] : 99 }; },
      check: v => { const a = ints(v.nums); return a && a.length >= 1 && a.length <= 8 && Number.isInteger(v.target) ? '' : 'Give 1 to 8 whole numbers split by commas, and a whole number to find.'; },
      take: 'break saves work: once the answer is found there is no reason to keep looking.',
      frames: ({ nums, target }) => {
        const A = ints(nums);
        const C = { w: 380, h: 414, nodes: [['s', 190, 22, 'Start', 'term'], ['c', 190, 80, 'next x ?', 'dia'], ['t', 190, 150, `x == ${target} ?`, 'dia'], ['fb', 190, 220, 'print "Found"', 'io'],
          ['brk', 190, 276, 'break'], ['d', 190, 340, 'print "Done"', 'io'], ['e', 190, 392, 'End', 'term']],
          edges: [['s', 'c'], ['c', 't', 'Yes'], ['t', 'fb', 'Yes'], ['fb', 'brk'], ['t', 'c', 'No', { f: 'l', t: 'l', via: [[36, 150], [36, 80]] }], ['brk', 'd', 'jump out'],
            ['c', 'd', 'No more', { f: 'r', t: 'r', via: [[350, 80], [350, 340]] }], ['d', 'e']] };
        const { go, V, frames } = tale(C), st = {};
        const drawers = cur => row('🗄️ drawers', A, cur, st);
        go('s', `${A.length} drawers to search for ${target}.`, { line: 'set', mood: 'idle', more: drawers(-1) });
        let found = false;
        for (let i = 0; i < A.length; i++) {
          const x = A[i]; V.x = x;
          go('c', `Take the next drawer. x = ${x}.`, { calc: `x = ${x}`, mood: 'work', skip: ['c-d'], more: drawers(i) });
          const yes = x === target;
          go('t', `Is ${x} the one? ${yes ? 'Yes!' : 'No, go back for the next drawer.'}`, { calc: `${x} == ${target} → ${tf(yes)}`, mood: 'think', skip: yes ? ['t-c'] : ['t-fb'], more: drawers(i) });
          if (yes) {
            st[i] = 'yes';
            go('fb', 'Found it.', { print: `Found ${x}`, mood: 'happy', fx: 'burst', more: drawers(-1) });
            for (let j = i + 1; j < A.length; j++) st[j] = 'ghost';
            const left = A.length - i - 1;
            go('brk', `break jumps out of the loop now. ${left ? `The other ${left} drawer${left === 1 ? ' is' : 's are'} never opened.` : 'It was the last drawer anyway.'}`, { mood: 'wow', more: drawers(-1) });
            found = true; break;
          }
          st[i] = 'done';
        }
        if (!found) go('c', `No more drawers. ${target} was not there, so break never ran.`, { calc: 'list finished → leave loop', mood: 'sad', skip: ['c-t'], more: drawers(-1) });
        go('d', found ? 'After break, the program continues after the loop.' : 'The loop ended the normal way.', { print: 'Done', mood: 'work', more: drawers(-1), from: found ? 'brk' : 'c' });
        go('e', 'Done.', { line: '', mood: 'happy', more: drawers(-1) });
        return frames();
      }
    }));

    /* 12. continue */
    add('cf-continue', () => ({
      title: 'continue: skip this round, keep looping', sub: 'Add up steps walked each day. A -1 means the watch was off that day, so skip it.',
      ask: 'Your smart watch records steps, but on days it was charging it shows -1. When you add up the week, you want to skip those days and carry on. How?',
      rule: 'continue skips the rest of this round and jumps to the next item',
      inputs: [{ k: 'nums', label: 'Steps per day', type: 'text', val: '3000, -1, 4500, 2000, -1', w: 240 }],
      random: () => ({ nums: Array.from({ length: 5 }, () => Math.random() < 0.3 ? -1 : 1000 * (1 + Math.floor(Math.random() * 8))).join(', ') }),
      check: v => { const a = ints(v.nums); return a && a.length >= 1 && a.length <= 7 ? '' : 'Give 1 to 7 whole numbers split by commas.'; },
      take: 'continue does not stop the loop. It only skips what is left of this round. break stops the whole loop.',
      frames: ({ nums }) => {
        const A = ints(nums);
        const C = { w: 400, h: 430, nodes: [['s', 215, 22, 'Start', 'term'], ['tot', 215, 66, 'total = 0'], ['c', 215, 124, 'next x ?', 'dia'], ['t', 215, 194, 'x < 0 ?', 'dia'],
          ['cont', 75, 194, 'continue'], ['add', 215, 262, 'total += x'], ['p', 215, 345, 'print(total)', 'io'], ['e', 215, 400, 'End', 'term']],
          edges: [['s', 'tot'], ['tot', 'c'], ['c', 't', 'Yes'], ['t', 'cont', 'Yes', { f: 'l', t: 'r' }], ['t', 'add', 'No'],
            ['cont', 'c', '', { f: 't', t: 'l', via: [[75, 150], [14, 150], [14, 124]] }], ['add', 'c', '', { f: 'l', t: 'l', via: [[14, 262], [14, 124]] }],
            ['c', 'p', 'No more', { f: 'r', t: 'r', via: [[375, 124], [375, 345]] }], ['p', 'e']] };
        const { go, V, frames } = tale(C), st = {};
        const days = cur => row('⌚ steps', A, cur, st);
        let total = 0;
        go('s', `${A.length} days to add up.`, { line: '', mood: 'idle', more: days(-1) });
        V.total = 0;
        go('tot', 'total starts at 0.', { calc: 'total = 0', mood: 'work', more: days(-1) });
        A.forEach((x, i) => {
          V.x = x;
          go('c', `Next day: x = ${x}.`, { calc: `x = ${x}`, mood: 'work', skip: ['c-p'], more: days(i) });
          const bad = x < 0;
          go('t', `Is ${x} below 0? ${bad ? 'Yes, the watch was off.' : 'No, a real count.'}`, { calc: `${x} < 0 → ${tf(bad)}`, mood: 'think', skip: bad ? ['t-add'] : ['t-cont'], more: days(i) });
          if (bad) { st[i] = 'no'; go('cont', 'continue: skip the adding line and go straight to the next day. The loop does not stop.', { mood: 'look', more: days(-1) }); }
          else { total += x; V.total = total; st[i] = 'yes'; go('add', `Add it. total is now ${total}.`, { calc: `total = ${total - x} + ${x} = ${total}`, mood: 'work', more: days(-1) }); }
        });
        go('c', 'No more days. Leave the loop.', { calc: 'list finished → leave loop', mood: 'think', skip: ['c-t'], more: days(-1) });
        go('p', `The real steps add up to ${total}.`, { print: total, mood: 'happy', more: days(-1) });
        const skipped = A.filter(x => x < 0).length;
        go('e', `Done. ${skipped} day${skipped === 1 ? ' was' : 's were'} skipped with continue, and the loop still visited every day.`, { line: '', mood: 'happy', fx: 'burst', more: days(-1) });
        return frames();
      }
    }));

    /* 13. the infinite loop mistake */
    add('cf-infinite', (l, langs, el) => ({
      title: 'The infinite loop mistake', sub: 'Forget one line and the loop never ends. Try both buttons.',
      ask: 'A child is told: keep clapping while the count is 3 or less. But nobody counts. The clapping would never stop. What goes wrong in code the same way?',
      rule: 'Something in the body must move the loop towards its end',
      inputs: [{ k: 'fix', label: 'The line that adds 1 to i', type: 'seg', val: 'with', opts: [['with', '✅ Keep it'], ['forgot', '🙈 Forget it']] }],
      take: 'If nothing in the body changes the condition, the loop runs forever and the program hangs. Always check what moves the loop to its end.',
      frames: ({ fix }) => {
        const ok = fix === 'with';
        el.classList.toggle('cf-noinc', !ok);
        const C = { w: 360, h: 392, nodes: [['s', 180, 22, 'Start', 'term'], ['set', 180, 68, 'i = 1'], ['c', 180, 130, 'i <= 3 ?', 'dia'], ['pr', 180, 200, 'print(i)', 'io'],
          ['up', 180, 256, ok ? 'i += 1' : 'i += 1  (missing)'], ['d', 180, 320, 'print "Done"', 'io'], ['e', 180, 370, 'End', 'term']],
          edges: [['s', 'set'], ['set', 'c'], ['c', 'pr', 'Yes'], ['c', 'd', 'No', { f: 'r', t: 'r', via: [[330, 130], [330, 320]] }], ['d', 'e']] };
        if (ok) C.edges.push(['pr', 'up'], ['up', 'c', '', { f: 'l', t: 'l', via: [[36, 256], [36, 130]] }]);
        else C.edges.push(['pr', 'up', '', { miss: true }], ['pr', 'c', '', { f: 'l', t: 'l', via: [[36, 200], [36, 130]] }]);
        const { go, V, frames } = tale(C);
        let i = 1;
        go('s', 'The program starts.', { line: '', mood: 'idle', skip: ok ? [] : ['up'] });
        V.i = 1;
        go('set', 'i starts at 1.', { calc: 'i = 1', mood: 'work' });
        for (let round = 1; ; round++) {
          const yes = i <= 3;
          go('c', `Is ${i} at most 3? ${yes ? 'Yes.' : 'No, leave the loop.'}`, { calc: `${i} <= 3 → ${tf(yes)}`, mood: 'think', skip: yes ? ['c-d'] : ['c-pr'] });
          if (!yes) break;
          go('pr', `Round ${round}. Print ${i}.`, { print: i, mood: 'work' });
          if (ok) { i++; V.i = i; go('up', `i grows to ${i}. The loop moves one step nearer its end.`, { calc: `i = ${i}`, mood: 'work' }); }
          else if (round === 5) {
            go('c', 'Stop! i is still 1 after 5 rounds. The question is true every time, so a real program would print 1 forever and hang.', { calc: '1 <= 3 → True, forever', mood: 'sad', fx: 'shake', line: 'c', take: 'If nothing in the body changes the condition, the loop runs forever. Put back the line that adds 1 to i and the loop ends after 3 rounds.' });
            return frames();
          }
        }
        go('d', 'The loop ended because i became 4.', { print: 'Done', mood: 'happy' });
        go('e', 'Done. 3 rounds, then a clean exit.', { line: '', mood: 'happy', fx: 'burst' });
        return frames();
      }
    }));
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})();
