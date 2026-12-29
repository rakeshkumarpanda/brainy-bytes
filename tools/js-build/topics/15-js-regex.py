# Chapter 15: regular expressions in depth: matching engine, lookarounds, unicode, replacing, tokenising, ReDoS and testing patterns.
from kit import part, run, dom, test, show, say, quiz, calc, ex, panel, pkg

MODULE = ('🔬', 'JavaScript in depth', 'js-depth', 'How the engine really works, errors and debugging, regular expressions, functional style, metaprogramming and Node.js in depth.')

CODES = {
    'greedy': run('''
const html = '<b>Sale</b> and <b>New</b>';

console.log(html.match(/<b>.*<\\/b>/)[0]);       // greedy: as much as possible
console.log(html.match(/<b>.*?<\\/b>/)[0]);      // lazy: as little as possible
console.log(html.match(/<b>[^<]*<\\/b>/g));      // a negated class is often clearer and faster

// The engine tries every start position, and backtracks inside each one
const re = /a.*c/;
console.log(re.exec("xxabcbc"), "| found at index", re.exec("xxabcbc").index);
''', 'Greedy, lazy and how the engine searches'),
    'lookaround': run('''
const prices = "Pen ₹40, Book ₹250, Bag $30, Mug ₹120";

console.log(prices.match(/(?<=₹)\\d+/g));             // lookbehind: digits after ₹, without the ₹
console.log(prices.match(/\\b\\w+(?= ₹)/g));          // lookahead: words followed by " ₹"
console.log(prices.match(/(?<!₹)\\b\\d+/g));          // negative lookbehind: numbers not in rupees

// Password rules as lookaheads: each (?=...) checks a rule without moving forward
const strong = /^(?=.*[a-z])(?=.*[A-Z])(?=.*\\d)(?=.*[^\\w\\s]).{8,}$/;
for (const pw of ["Secret1!", "secret1!", "Sec1!", "Secret12"]) console.log(pw.padEnd(9), strong.test(pw));

// Backreferences: \\1 matches the same text the first group matched
console.log("the the test passed passed".match(/\\b(\\w+) \\1\\b/g));
console.log('<a href="x">'.match(/(["']).*?\\1/)[0]);
''', 'Lookahead, lookbehind and backreferences'),
    'flags': run('''
const log = `INFO  start
ERROR db timeout
info  retry
ERROR card declined`;

console.log(log.match(/^ERROR.*$/gm));                // m: ^ and $ work per line
console.log(log.match(/^info.*$/gim).length);          // i: ignore case
console.log(/start.ERROR/.test(log), /start.ERROR/s.test(log));   // s: dot matches a new line

// g with test() remembers lastIndex between calls, a classic bug
const hasError = /ERROR/g;
console.log(hasError.test(log), hasError.test(log), hasError.test(log), "| lastIndex", hasError.lastIndex);

// y (sticky) only matches exactly at lastIndex, which is how tokenisers work
const word = /\\w+/y;
word.lastIndex = 6;
console.log(word.exec(log)?.[0], (word.lastIndex = 5, word.exec(log)));
''', 'Flags in depth: g, m, s, y and the lastIndex trap'),
    'unicode': run('''
const names = ["Zoë", "Ravi", "José", "Łukasz", "東京", "😀 smile"];

console.log(names.filter(n => /^[a-z]+$/i.test(n)));          // ASCII only: drops real names
console.log(names.filter(n => /^\\p{L}+$/u.test(n)));         // any letter in any script
console.log("😀".length, [..."😀"].length, /^.$/.test("😀"), /^.$/u.test("😀"));
console.log("Grüße, Привет, नमस्ते".match(/\\p{Script=Devanagari}+/u)[0]);
console.log("café".normalize("NFD").replace(/\\p{M}/gu, ""));  // strip accents
''', 'Unicode: letters in every language'),
    'replace': run('''
// Replace with named groups and with a function
const iso = "Shipped 2026-10-18, due 2026-10-25";
console.log(iso.replace(/(?<y>\\d{4})-(?<m>\\d\\d)-(?<d>\\d\\d)/g, "$<d>/$<m>/$<y>"));

const cart = "PEN x2 @40, BOOK x1 @250";
console.log(cart.replace(/(\\w+) x(\\d+) @(\\d+)/g, (all, sku, qty, price) => `${sku}=${qty * price}`));

// Mask secrets in logs before they are saved
const line = 'POST /login {"user":"asha","password":"s3cret","card":"4111111111111111"} token=eyJhbGciOi.abc.def';
const masked = line
  .replace(/("password":")[^"]*/, "$1***")
  .replace(/\\b(\\d{4})\\d{8}(\\d{4})\\b/, "$1********$2")
  .replace(/token=[\\w.-]+/, "token=[hidden]");
console.log(masked);

// split keeps captured separators
console.log("a1b22c333".split(/(\\d+)/));
''', 'Replacing with groups and functions, masking secrets'),
    'tokenize': run('''
// A tiny tokeniser for filter expressions such as: status == "failed" && ms > 1000
const rules = [
  ["space", /\\s+/y], ["string", /"(?:[^"\\\\]|\\\\.)*"/y], ["number", /\\d+(?:\\.\\d+)?/y],
  ["op", /==|!=|>=|<=|&&|\\|\\||[<>!]/y], ["name", /[A-Za-z_]\\w*/y], ["paren", /[()]/y],
];

function tokenize(src) {
  const out = [];
  let pos = 0;
  outer: while (pos < src.length) {
    for (const [type, re] of rules) {
      re.lastIndex = pos;
      const m = re.exec(src);
      if (m) {
        if (type !== "space") out.push(`${type}:${m[0]}`);
        pos = re.lastIndex;
        continue outer;
      }
    }
    throw new SyntaxError(`Unexpected "${src[pos]}" at ${pos}`);
  }
  return out;
}
console.log(tokenize('status == "failed" && ms > 1000'));
try { tokenize("ms # 2"); } catch (e) { console.log(e.message); }
''', 'Sticky regexes as a tokeniser'),
    'redos': run('''
// Catastrophic backtracking: nested quantifiers try every way to split the input
const evil = /^(a+)+$/;
const safe = /^a+$/;

function time(re, n) {
  const input = "a".repeat(n) + "!";                  // the ! forces a failure at the end
  const start = performance.now();
  re.test(input);
  return performance.now() - start;
}

time(evil, 5);                                        // warm up, so compiling the regex is not measured
const t22 = time(evil, 22), t26 = time(evil, 26);
console.log("4 more characters made it more than 5 times slower:", t26 / t22 > 5);
console.log("the safe pattern on 100000 characters is instant:", time(safe, 100_000) < 50);
''', 'ReDoS: a pattern that takes forever'),
    'validate': run('''
// Practical patterns. Each one is a trade off, write tests that show the choice.
const patterns = {
  email: /^[^\\s@]+@[^\\s@]+\\.[^\\s@]{2,}$/,             // pragmatic, not the full RFC 5322
  isoDate: /^\\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\\d|3[01])$/, // shape only: 2026-02-31 passes
  uuid: /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i,
  indianPin: /^[1-9]\\d{5}$/,
  semver: /^(0|[1-9]\\d*)\\.(0|[1-9]\\d*)\\.(0|[1-9]\\d*)(?:-[\\w.-]+)?$/,
};
const samples = {
  email: ["asha@example.com", "a@b", "no spaces@x.io"],
  isoDate: ["2026-10-20", "2026-13-01", "2026-02-31"],
  uuid: [crypto.randomUUID(), "1234"],
  indianPin: ["560001", "056001"],
  semver: ["1.56.1", "1.02.0", "2.0.0-rc.1"],
};
for (const [name, list] of Object.entries(samples))
  console.log(name.padEnd(9), list.map(s => patterns[name].test(s)).join(" "));
''', 'Validation patterns and their limits'),
    'regex-tests': test({
        'package.json': pkg('patterns', 'module'),
        'src/patterns.js': '''
export const orderId = /^ORD-\\d{6}$/;
export const price = /^₹(?:0|[1-9]\\d{0,2}(?:,\\d{3})*|[1-9]\\d*)(?:\\.\\d{2})?$/;
''',
        'test/patterns.test.js': '''
import { test } from "node:test";
import assert from "node:assert/strict";
import { orderId, price } from "../src/patterns.js";

// A table of examples that must match and examples that must not
const cases = {
  orderId: { yes: ["ORD-000001", "ORD-104233"], no: ["ord-104233", "ORD-10423", "ORD-1042333", " ORD-104233"] },
  price: { yes: ["₹0", "₹40", "₹1,250", "₹12,500", "₹99.50"], no: ["₹040", "₹1,25", "₹9.5", "40", "₹-5"] },
};

for (const [name, { yes, no }] of Object.entries(cases)) {
  const re = { orderId, price }[name];
  for (const s of yes) test(`${name} accepts ${JSON.stringify(s)}`, () => assert.match(s, re));
  for (const s of no) test(`${name} rejects ${JSON.stringify(s)}`, () => assert.doesNotMatch(s, re));
}
''',
    }, 'node --test --test-reporter=spec', 'Test a regex with a table of cases', show=['src/patterns.js', 'test/patterns.test.js'],
        replace=[(r' \([\d.]+ms\)', ''), (r'ℹ duration_ms [\d.]+', 'ℹ duration_ms 41.2')]),
    'scenario': run('''
// Turn raw access log lines into rows you can check
const logs = `203.0.113.9 - - [20/Oct/2026:09:14:03 +0000] "GET /api/products?page=2 HTTP/1.1" 200 5123 412ms
203.0.113.9 - - [20/Oct/2026:09:14:04 +0000] "POST /api/orders HTTP/1.1" 503 87 2210ms
198.51.100.4 - - [20/Oct/2026:09:14:05 +0000] "GET /health HTTP/1.1" 200 2 3ms
198.51.100.4 - - [20/Oct/2026:09:14:07 +0000] "POST /api/orders HTTP/1.1" 201 312 640ms
garbage line`;

const LINE = /^(?<ip>\\S+) \\S+ \\S+ \\[(?<time>[^\\]]+)\\] "(?<method>[A-Z]+) (?<path>[^ ?"]+)(?:\\?[^ "]*)? HTTP\\/[\\d.]+" (?<status>\\d{3}) (?<bytes>\\d+) (?<ms>\\d+)ms$/;

const rows = [], bad = [];
for (const line of logs.split("\\n")) {
  const m = LINE.exec(line);
  if (m) rows.push({ ...m.groups, status: +m.groups.status, ms: +m.groups.ms });
  else bad.push(line);
}
const errors = rows.filter(r => r.status >= 500);
const slow = rows.filter(r => r.ms > 1000 && r.path !== "/health");
console.log(rows.length, "parsed,", bad.length, "rejected:", bad);
console.log("5xx:", errors.map(r => `${r.method} ${r.path} at ${r.time.split(":").slice(1, 4).join(":")}`));
console.log("slow:", slow.map(r => `${r.path} ${r.ms}ms`), "| p50 of orders:", rows.filter(r => r.path === "/api/orders").map(r => r.ms).toSorted((a, b) => a - b)[0], "ms");
''', 'Parse access logs and find the failures'),
}

LANES = {
    'backtrack': {'t': 'Greedy against lazy on the same text', 'code': '"<b>hi</b>".match(/<.+>/)[0];    // greedy\n"<b>hi</b>".match(/<.+?>/)[0];   // lazy', 'lanes': ['Pattern step', 'Matched so far', 'What happens'], 'tone': [3, 1, 5], 'steps': [{'l': 1, 'v': [['<'], ['<'], ['the first character matches <']], 'm': 'Greedy: the engine starts at position 0, where < matches.'}, {'l': 1, 'v': [['.+'], ['<b>hi</b>'], ['.+ takes everything to the end']], 'm': 'A greedy .+ grabs as many characters as it can, all the way to the end of the text.'}, {'l': 1, 'v': [['>'], ['<b>hi</b>'], ['nothing left, > fails']], 'm': 'Now > must match, but the text has ended. That step fails.'}, {'l': 1, 'v': [['backtrack .+'], ['<b>hi</b'], ['give back one character']], 'm': 'The engine backtracks: .+ gives back its last character, so > can try again.'}, {'l': 1, 'v': [['>'], ['<b>hi</b>'], ['> matches, done']], 'm': 'The given back character is >, so the match succeeds with the whole text, from the first < to the last >. Greedy means as long as possible.'}, {'l': 2, 'v': [['< then .+?'], ['<b'], ['lazy takes one character']], 'm': 'Lazy: .+? takes the fewest characters it can, just one, then lets the rest of the pattern try.'}, {'l': 2, 'v': [['>'], ['<b>'], ['> matches, done']], 'm': 'The next character is >, so the match ends at once with just the opening tag, the first three characters. Lazy means as short as possible.'}]},
}

PARTS = [
    part('engine', '⚙️', 'How the regex engine matches', '''
<h3>A card for the birdwatcher</h3>
<p>A girl sits at the window with a card in her hand. On the card her grandfather has written: small, red breast, thin beak. On the wire outside sit twelve birds. She starts at the left. The first bird is small, but its breast is grey, so she moves on. The second is large, so she moves on at once, without looking at the breast. The third is small, has a red breast and a thin beak. She writes down: third from the left.</p>
<p>She did not know which bird she was looking for. She did not have a name, only a description. And still she found it, by going through the description step by step at each place on the wire.</p>
<p>A <b>regular expression</b>, or regex for short, is such a card for text. You write down what the thing looks like, and the engine walks along the text from left to right and tries the description at every place. In {{ch:js-strings-dates-json}} you met the first few signs. This chapter looks at how the search really works, because nearly all surprises with regexes come from there.</p>
<div class="viz" data-viz="regex"></div>
<p>In this tester you can change the pattern, the flags and the text, and the matches light up while you type. The pattern at the start is <code>(\\d{3})-(\\d{4})</code>. Read it like the card: three digits, then a hyphen, then four digits. <code>\\d</code> stands for one digit, the number in curly brackets says how many, and the round brackets remember a part so that you can use it later. Two places in the text fit. The order number <code>ORD-2024</code> does not, since there are letters in front of the hyphen and not three digits. Now remove the <code>{3}</code> and see what happens. This is by far the quickest way to get a feeling for it.</p>
<h3>Taking too much, and giving back</h3>
<p>At breakfast in a holiday home there is a basket with eight rolls. A hungry boy takes them all onto his plate. Then his mother says that his sister needs one too. So he puts one back. That is enough, and breakfast can go on.</p>
<p>Signs such as <code>*</code> and <code>+</code> behave like the boy. They take as much as they can. Only when the rest of the pattern would go away with nothing do they give back, one character at a time. This is called <b>greedy</b>, and the giving back is called <b>backtracking</b>. If you put a <code>?</code> behind the sign, it becomes the polite sister. She takes one roll, looks whether that is enough for everyone, and only takes another if it is not. That is called <b>lazy</b>.</p>
[[greedy]]
<p>The text holds two pieces in bold. The first pattern, <code>&lt;b&gt;.*&lt;\\/b&gt;</code>, is greedy. The <code>.*</code> runs to the very end of the text and then gives back until <code>&lt;/b&gt;</code> fits. The first place from behind where it fits is the last <code>&lt;/b&gt;</code>, so you get everything from &ldquo;Sale&rdquo; to &ldquo;New&rdquo; in one piece. The second pattern has a <code>?</code> and stops at the first <code>&lt;/b&gt;</code>.</p>
<p>The third says it differently: <code>[^&lt;]*</code> means any number of characters that are not a <code>&lt;</code>. This one cannot run too far at all, because it has been told where to stop.</p>
<p>The last line shows the search from left to right. In &ldquo;xxabcbc&rdquo; nothing fits at place 0 and place 1, since there is no <code>a</code>. At place 2 it does, so the index is 2. And because <code>.*</code> is greedy, the match goes as far as the last <code>c</code>.</p>
<div class="viz" data-viz="lanes" data-k="backtrack"></div>
<p>Go through the animation step by step and watch the middle lane, which shows what has been matched so far. In the greedy half it grows to the end of the text and then shrinks. In the lazy half it grows slowly from the front. Both end with a correct match, but not with the same one.</p>
<p class="key">The engine tries the pattern at every place from left to right. Greedy signs take as much as they can and give back, lazy ones take as little as they can and ask for more.</p>
<div class="tip">When you can say exactly what is allowed, a negated class such as <code>[^&lt;]*</code> or <code>[^"]*</code> is clearer and much faster than <code>.*?</code>, because the engine never needs to backtrack.</div>
<p>The advice in the tip is worth getting used to. If you can say what is allowed, say so. &ldquo;Everything up to the next quotation mark&rdquo; is <code>[^"]*</code>, and a reader understands that faster as well.</p>
''', kw=['regex engine', 'backtracking', 'greedy', 'lazy', 'non greedy', '.*?', 'negated character class', 'match position']),
    part('lookaround', '👀', 'Lookarounds and backreferences', '''
<h3>A seat beside a window</h3>
<p>A man books a train ticket and wants a seat that has a window next to it. The clerk looks at the plan, checks for each seat whether there is a window beside it, and sells him one. On the ticket is written the seat, not the window. The window was a condition, and nobody pays for it.</p>
<p>A <b>lookaround</b> is a condition of this kind. The pattern looks at what stands in front of or behind a place, but what it sees there does not belong to the match. There are four of them, and the table in your head is small. <code>(?=x)</code> means that an x must follow. <code>(?!x)</code> means that no x may follow. <code>(?&lt;=x)</code> means that an x must stand before it. <code>(?&lt;!x)</code> means that none may stand before it.</p>
<p>Without this, you would find the price together with its currency sign and would have to cut it off afterwards. With it, you get the bare number.</p>
<p>The second tool in this section is the <b>backreference</b>. When you take socks out of the drawer, the first may have any colour. The second must have the same colour as the first. That is exactly what <code>\\1</code> says: here must stand the same text that the first pair of brackets has already found.</p>
[[lookaround]]
<p>The first line looks for digits with a ₹ before them and gives three numbers, all without the sign. The second looks the other way round for words that are followed by a space and a ₹. The bag costs dollars, so it is missing.</p>
<p>Take a moment for the third line. It wants digits with no ₹ before them, and yet a <code>\\b</code> is in there as well, the edge of a word. Without it you would get a surprise. In &ldquo;₹40&rdquo; the 4 is not allowed, as a ₹ stands before it. But before the 0 stands a 4, and that is not a ₹. So the engine would proudly report &ldquo;0&rdquo;. The <code>\\b</code> forbids starting in the middle of a number.</p>
<p>Then comes the password rule. It begins with four lookaheads in a row, and each starts again at the beginning of the text. Somewhere there must be a small letter. Somewhere there must be a capital. Somewhere a digit, somewhere a sign that is neither a letter, a digit nor a space. None of them moves forward. Only at the end does <code>.{8,}</code> really walk through the text and ask for at least eight characters. The three rejected passwords each break one rule: no capital, too short, no sign.</p>
<p>The last two lines use the sock rule. <code>\\b(\\w+) \\1\\b</code> finds doubled words, a mistake that the eye gladly skips. And <code>(["']).*?\\1</code> finds a text in quotation marks that ends with the same kind of mark it began with.</p>
<div class="qa-box">Several lookaheads in a row are the standard way to express "must contain a lower case letter, a capital, a digit and a symbol". Each rule becomes a separate test case in your password suite.</div>
<p class="key">A lookaround is a condition on the neighbourhood. It must be fulfilled, but it takes no characters and does not appear in the match.</p>
<p>If you test such a password field, write one password per rule that breaks only this rule. If a password breaks two rules at once and is rejected, you do not know which of the two checks works.</p>
''', qa=True, qa_why='Password rules, price extraction and duplicate word checks in content are everyday test tasks.',
        kw=['lookahead', 'lookbehind', 'negative lookahead', 'negative lookbehind', 'backreference', 'password regex', '\\1', '\\k']),
    part('flags', '🚩', 'Flags in depth and the lastIndex trap', '''
<h3>Small letters behind the pattern</h3>
<p>Two people get the same shopping list, but with a different remark at the bottom. One says &ldquo;the first shop that has it is enough&rdquo;. The other says &ldquo;go to all the shops and write down every price&rdquo;. The list is the same. What people do with it is not.</p>
<p><b>Flags</b> are the remarks at the bottom. They stand behind the closing slash and change how the whole pattern is used. <code>g</code> means find all of them and not just the first. <code>i</code> means that capital and small letters are the same. <code>m</code> means that <code>^</code> and <code>$</code> stand for the beginning and end of each line and not only of the whole text. <code>s</code> means that the dot may also cross a line break. <code>y</code> means that the match must begin exactly at the current place.</p>
[[flags]]
<p>The text is a small log with four lines. With <code>m</code> and <code>g</code> you get the two complete ERROR lines. With <code>i</code> in addition, <code>info</code> is found in both spellings. For the third line, look at the log: &ldquo;start&rdquo; stands at the end of line one and &ldquo;ERROR&rdquo; at the beginning of line two. Between them is a line break, and the dot matches everything except that. So the answer is false, and with <code>s</code> it becomes true.</p>
<h3>A bookmark that nobody took out</h3>
<p>Now comes the part that has already cost many people an afternoon. Somebody reads a cookbook looking for the word &ldquo;vanilla&rdquo;. She finds it on page 40 and puts in a bookmark. In the evening her brother takes the same book and wants to know whether vanilla occurs in it. He starts reading at the bookmark, comes to the end, finds nothing and says no.</p>
<p>A regex with the flag <code>g</code> has such a bookmark. It is called <code>lastIndex</code>. Each call of <code>test</code> continues at the place where the last one ended. In the log there are two errors, so the answers are true, true, false. The text has not changed. Only the bookmark has moved. After the failure it goes back to 0, and the next call would say true again.</p>
<p>In the tests of a project this looks like magic. The check passes, passes, fails, passes. People add waiting times and repeat runs, and the reason is one letter.</p>
<p>The last two lines show <code>y</code>. The bookmark is set by hand to 6, and there stands the s of &ldquo;start&rdquo;, so the word is found. At 5 there is a space, so the result is <code>null</code>. Without <code>y</code> the engine would simply have moved on to the next word.</p>
<div class="warn">Never reuse a regex with the <code>g</code> flag for <code>test()</code> across different strings or calls. The second call starts at the old <code>lastIndex</code> and can fail on text that clearly matches. Drop the <code>g</code> flag for yes or no checks.</div>
<p class="key">With g or y a regex remembers where it stopped. For a yes or no question leave out the g, and the answer depends only on the text.</p>
''', qa=True, qa_why='A shared /g regex in a test helper makes checks pass and fail in turn, a confusing source of flaky tests.',
        kw=['g flag', 'm flag', 'multiline', 's flag', 'dotAll', 'y flag', 'sticky', 'i flag', 'lastIndex', 'stateful regex']),
    part('unicode', '🌍', 'Unicode and every language', '''
<h3>The label machine with 26 letters</h3>
<p>A small firm buys a machine that prints name labels. It has a wheel with the letters A to Z. The first guest is called Ravi, and everything goes well. The second is called Łukasz, and the operator says: &ldquo;This name does not exist.&rdquo; The name has existed for centuries. It is the wheel that is too small.</p>
<p><code>[a-z]</code> is that wheel. It knows the 26 letters of the English alphabet and not one more. For a program that people all over the world use, it is nearly always the wrong choice.</p>
<p>The remedy is the flag <code>u</code>, and the newer <code>v</code> which can do everything <code>u</code> does and more. They allow you to ask for the kind of character: <code>\\p{L}</code> is a letter in whatever script. <code>\\p{Script=Devanagari}</code> is a letter of one particular script. <code>\\p{Emoji}</code> is an emoji, though plain digits also count as such, a peculiarity of the standard.</p>
[[unicode]]
<p>There are six entries. The English wheel lets only Ravi through. The pattern with <code>\\p{L}</code> lets five through and stops only at the smiling face, which is not a letter.</p>
<p>The third line shows a second trap. An emoji has the length 2 in JavaScript, because it is stored in two halves. If you spread it with <code>[...]</code>, it is one. Without <code>u</code> the regex also sees two halves, so &ldquo;exactly one character&rdquo; is false. With <code>u</code> it is true.</p>
<p>The last line takes an accent off. <code>normalize("NFD")</code> splits an é into an e and a separate accent, and <code>\\p{M}</code> finds such marks and removes them. This is handy if a search for &ldquo;cafe&rdquo; is also to find &ldquo;café&rdquo;. For showing a name on the screen it is not allowed. José is not called Jose.</p>
<div class="qa-box">Test name and address fields with names such as Zoë, José, Łukasz, 東京 and right to left Arabic. A form that rejects real names is a bug that hits real customers.</div>
<p class="key">Use the u flag and \\p{L} when you mean letters. The range a to z rejects the real names of real people.</p>
<p>And even a wheel with all letters is not enough for names. Many people have a hyphen, a space or an apostrophe in their name, such as O&rsquo;Brien. With a name field, the best check is often only that it is not empty and not absurdly long.</p>
''', qa=True, qa_why='Internationalisation testing catches validation that only works for English input.',
        kw=['unicode', 'u flag', 'v flag', '\\p{L}', 'Unicode property escapes', 'Script', 'emoji', 'normalize', 'NFD', 'accents', 'i18n testing']),
    part('replace', '✂️', 'Replacing, masking and splitting', '''
<h3>The black marker</h3>
<p>Before a school hangs up a list of prize winners, the secretary goes over it with a black marker. The names stay. The telephone numbers and addresses disappear. She does not know the numbers by heart. She recognises them by their shape.</p>
<p><code>replace</code> works like this marker, but it can do more than cover. It can move parts around, because it remembers what the brackets have found. In the replacement text <code>$1</code> stands for the first pair of brackets, <code>$&lt;name&gt;</code> for a pair with a name and <code>$&amp;</code> for the entire match. And if this is not enough, you hand over a function that gets all the parts and returns whatever you want.</p>
[[replace]]
<p>In the first example the date is taken apart into year, month and day and put together again in a different order. The names in the brackets, <code>(?&lt;y&gt;…)</code>, make this readable. In a year&rsquo;s time you would no longer know what <code>$3</code> was.</p>
<p>The second uses a function. From &ldquo;PEN x2 @40&rdquo; it gets the article, the quantity and the price, multiplies and gives back 80. The parts arrive as text, and the multiplication sign turns them into numbers.</p>
<p>The third is the marker. There are three replacements, one after another. The password disappears completely. Of the card number the first four and last four digits stay, so that a customer can still recognise the card. The token, the ticket that would let anyone in, is hidden too. This has to happen before the line is written into the log. Afterwards it is too late.</p>
<p>At the end <code>split</code> with brackets shows a small extra. Normally the separator is thrown away. If it stands in brackets, it is kept.</p>
<h3>Reading word by word</h3>
<p>For a text with real structure, such as a small language for filters, one big pattern is the wrong tool. A better way is that of somebody who sorts a tin of buttons: take one out, decide what kind it is, lay it down, take the next.</p>
[[tokenize]]
<p>There is a list of rules, and each has the flag <code>y</code>, so it may match only at exactly the current place. The loop asks one rule after the other. The one that fits supplies a <b>token</b>, a piece with a kind and a text, and the place moves on by its length. If none fits, the program says exactly which character at which place it did not understand. So <code>ms # 2</code> does not produce any nonsense but the message <code>Unexpected "#" at 3</code>.</p>
<p class="key">Named groups make replacing readable, a function makes it powerful, and sticky patterns read structured text piece by piece from an exact place.</p>
<p>Look at the order of the operators as well. In the pattern <code>&gt;=</code> stands before the single <code>&gt;</code>. If it were the other way round, the engine would take the <code>&gt;</code> and leave a lonely <code>=</code> behind.</p>
''', qa=True, qa_why='Masking passwords, card numbers and tokens before logs and reports are saved is a security requirement in test frameworks.',
        kw=['replace', 'replaceAll', 'replace function', '$1', '$<name>', 'masking', 'PII', 'split', 'tokenizer', 'sticky', 'lexer']),
    part('redos', '💣', 'ReDoS and safe patterns', '''
<h3>Twenty-six chocolates in a row</h3>
<p>On a table lie 26 chocolates in a row. Somebody asks in how many ways you can divide the row into groups without changing the order. One group of 26. Or 1 and 25. Or 2 and 24. Or 1 and 1 and 24. Between two neighbours you can make a cut or not, and there are 25 gaps. So it is 2 multiplied by itself 25 times, which makes 33,554,432. If you lay down one more chocolate, the number doubles.</p>
<p>The pattern <code>^(a+)+$</code> asks exactly this question. Inside, <code>a+</code> is a group of at least one a. Outside, the <code>+</code> says that there may be several groups. If the text consists only of the letter a, the first attempt works and everything is over in no time. But if there is an exclamation mark at the end, the text cannot match. The engine does not know this. It thinks that perhaps a different division would work, and tries them all.</p>
[[redos]]
<p>The program measures 22 letters against 26. Four more letters mean about sixteen times as much work, and the output confirms cautiously that it is more than five times. With 40 letters you would no longer want to wait. The safe pattern <code>^a+$</code> means the same and needs only a moment for a hundred thousand letters, because there is only one way of dividing.</p>
<p>This has a name: <b>ReDoS</b>, denial of service by regular expression. On a server it is particularly bad, since JavaScript does one thing at a time. While the engine counts chocolates for one visitor, all the others wait. One line in a form is enough, and it may even be typed without any bad intention, for instance by someone whose finger got stuck on a key.</p>
<div class="warn">Danger signs: a quantifier inside a quantified group, such as <code>(a+)+</code>, <code>(\\w*)*</code> or <code>(a|aa)+</code>. Safe habits: limit input length first, prefer specific classes, and run the linter rule <code>regexp/no-super-linear-backtracking</code> from eslint-plugin-regexp.</div>
<p class="key">A repetition inside a repetition can make the work double with each character. Limit the length first, and write patterns with only one way to divide the text.</p>
<p>The first of the safe habits is also the simplest. If an email address may have at most 254 characters, check this before the regex sees it. And in your test plan belongs one line for each field with a pattern: very long input, nearly right, wrong at the last character.</p>
''', qa=True, qa_why='Sending long crafted strings to search and validation fields is a standard security and performance test.',
        kw=['ReDoS', 'catastrophic backtracking', 'nested quantifier', 'denial of service', 'exponential', 'eslint-plugin-regexp', 'input length limit']),
    part('validate', '✅', 'Validation patterns and testing them', '''
<h3>The key fits, but the flat is empty</h3>
<p>A locksmith can see at a glance whether a key belongs to a certain type of lock. He looks at the length, the shape and the notches. What he cannot see is whether anyone lives behind the door.</p>
<p>A regex checks the shape. It says that something looks like a date, an email address or a postcode. Whether the day exists, whether the mailbox has an owner, whether letters arrive at this postcode, it does not know.</p>
[[validate]]
<p>Go through the lines. The email pattern asks for something before the @, something after it, a dot and at least two more characters. It is deliberately simple. The complete rules for email addresses are so extensive that hardly anybody follows them, and in the end only one thing counts: a message with a link that somebody clicks.</p>
<p>With the date you can see the limit very clearly. Month 13 is rejected, because the pattern allows only 01 to 12. But 31 February goes through. Each part on its own looks right. For the rest you need code that knows a calendar, such as <code>Temporal.PlainDate.from</code>.</p>
<p>The Indian postcode may not begin with a 0. And the version number <code>1.02.0</code> is wrong, because the rules for version numbers do not allow a zero in front.</p>
<h3>A list of yes and no</h3>
<p>A pattern that nobody has written down examples for is a riddle after half a year. That is why the examples go right next to it, in a table: this must fit, this must not.</p>
[[regex-tests]]
<p>There are two patterns and sixteen lines. Look at the rejected ones, as they were chosen with care. The order number once with small letters, once with a digit too few, once with one too many, once with a space in front. The price with a zero in front, with the comma in the wrong place, with only one digit after the point, without a sign, and negative. Each line breaks exactly one rule. If one turns red some day, its name already tells you what is broken.</p>
<p class="key">A regex proves the shape and never the meaning. Write down a table of examples that must fit and that must not, and let it run as a test.</p>
''', qa=True, qa_why='Regex validation rules are a frequent source of bugs, and table driven tests show exactly which inputs they accept.',
        kw=['validation', 'email regex', 'date regex', 'UUID regex', 'PIN code', 'semver regex', 'assert.match', 'table driven tests', 'boundary cases']),
    part('scenario', '🎬', 'Real world scenario: mine the access logs', '''
<h3>Reading the visitors&rsquo; book</h3>
<p>A museum keeps a book at the entrance. Each visitor gets a line: time, name, room, how long. If you want to know on a Friday evening who stayed longer than an hour, you do not read it like a novel. You run your finger down one column.</p>
<p>A server also keeps such a book, the <b>access log</b>. Each request gets a line, always in the same order.</p>
<div class="scenario"><b>The situation</b>After a load test, the team wants every failed request and every slow one from the server access log, with the time of each.</div>
[[scenario]]
<p>The pattern looks frightening, but it is only long. Read it from left to right alongside a line of the log. First the address of the caller: <code>\\S+</code>, anything that is not a space. Then two fields that nobody needs here. Then the time in square brackets, written as &ldquo;everything that is not a closing bracket&rdquo;. Then in quotation marks the method, the path and, if there is one, the part after the question mark. At the end three numbers: status, bytes and milliseconds. Each interesting piece has a name, so that you get an object with readable fields.</p>
<p>The result: four lines understood, one rejected, and it is shown. In the list of server errors there is one order at 09:14:04 with the status 503. The same request also took longest, 2,210 milliseconds. The two facts together already tell a story: an order that waited more than two seconds and then failed.</p>
<p>The value for p50 is the middle of the sorted times. With only two orders there is no true middle, so the program takes the smaller. With so few values you should not draw a conclusion from it.</p>
<p>Notice <code>bad</code> as well. It would be tempting to skip lines that do not fit. But if somebody changes the log format next month, the list of errors is suddenly empty, and everybody is happy for the wrong reason. A counter for rejected lines rings the bell.</p>
<h3>A second example: the parish registers of Paros</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Eleni and Stavros from the island of Paros want to put a pile of old lists of boats onto the computer. A helper has typed them out over the winter, 1,900 lines in one file. A line looks like this: &ldquo;Agia Anna, 1931, 7.40 m, Naoussa&rdquo;. Name, year, length, harbour.</p>
<p>Eleni writes a pattern for it, and it finds 1,412 lines. &ldquo;Wonderful,&rdquo; says Stavros, &ldquo;we have nearly all of them.&rdquo; Eleni counts again. Nearly 500 are missing, one in four.</p>
<p>Instead of making the pattern looser until everything fits, she has the rejected lines printed. After ten minutes she sees four groups. In some the length has a comma instead of a point. In some the year is followed by a question mark, because the ink was faded. In some the name is written in Greek letters, and her pattern had <code>[A-Za-z ]+</code> for it. And in 23 lines the harbour is missing.</p>
<p>For the Greek letters she takes <code>\\p{L}</code> with the flag <code>u</code>. She allows comma or point. The question mark gets a group of its own with the name <code>unsure</code>, since this doubt is information too, and it would be a pity to throw it away. For the 23 lines without a harbour she changes nothing. They really are incomplete, and Stavros looks them up in the paper lists.</p>
<p>Then she writes twelve sample lines underneath, nine that must fit and three that must not. When the helper sends 300 further lines in spring, one of them is rejected: &ldquo;Marigo, 1391, 6.10 m&rdquo;. The pattern allows only years from 18 to 20 at the front. Two digits had been swapped.</p>
<h3>A wrong belief: the longer the pattern, the better</h3>
<p>When a pattern lets something wrong through, people like to add another bracket. After a year it is three lines long, and nobody dares to touch it. Often two simple steps are better than one clever one. First check the shape roughly, then check the parts with ordinary code. The date from the last section is the best example: a small pattern for the digits and a calendar for the rest.</p>
<p class="key">Give the interesting parts names, count the lines that do not fit and look at them. They tell you more than those that do.</p>
<h3>What you should take with you</h3>
<p>A regex is a description that is tried at each place in the text. Greedy signs take a lot and give back, and most surprises come from that. Lookarounds check the neighbourhood without taking it along. The flag <code>g</code> leaves a bookmark. Letters are more than a to z. A repetition inside a repetition can bring a server to a standstill. And a pattern says something about the shape and nothing about the truth.</p>
<p>Something for today: open the tester at the top, put in ten lines from a file of your own, perhaps a bank statement or a shopping list, and write a pattern that finds only the amounts. Then add one line that looks nearly right, and make sure that it is not found.</p>
''', qa=True, kw=['log parsing', 'access log', 'named groups', 'load test', '5xx errors', 'slow requests', 'performance analysis']),
]

INFO = {'title': 'Patterns with power', 'panels': [
    panel([['e', '⚙️'], ['t', '.*  vs  .*?', {'b': 1}]], 'Greedy or lazy', 'The engine backtracks to find a match.', 'Negated classes avoid the work.'),
    panel([['e', '👀'], ['t', '(?=.*\\d)(?=.*[A-Z])', {'b': 1, 'size': 11}]], 'Lookarounds', 'Check without consuming.', 'Ideal for password rules.'),
    panel([['e', '🌍'], ['t', '/\\p{L}+/u', {'b': 1}]], 'Every language', 'Letters in any script.', 'Real names pass.'),
    panel([['e', '💣'], ['t', '(a+)+', {'b': 1}]], 'Beware ReDoS', 'Nested quantifiers explode.', 'Limit input and lint patterns.')],
    'remember': 'Know how the engine backtracks, drop g for yes or no checks, use \\p{L} for names, and test every pattern with a table of cases.'}

REAL = [
    ['🧑\u200d🤝\u200d🧑', 'A sign up form', 'Rejected the name "Zoë" because its pattern was [A-Za-z]+. QA added names from twelve languages to the test data and the pattern became \\p{L}.'],
    ['🔥', 'A web API outage', 'Was caused by a regex with nested quantifiers in a user agent check. One long header froze every worker for minutes.'],
    ['🧾', 'A test reporting tool', 'Masks passwords, card numbers and tokens with three replace calls before any log is uploaded to the dashboard.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter goes deep into regular expressions: how the engine backtracks, lookarounds, flags, unicode, replacing, tokenising, ReDoS and testing patterns.',
        'यह अध्याय regular expressions में गहराई से जाता है: engine backtracking, lookarounds, flags, unicode, replace, tokenising, ReDoS और patterns की testing।',
        'ಈ ಅಧ್ಯಾಯ regular expressions ಆಳವಾಗಿ: backtracking, lookarounds, flags, unicode, replace, ReDoS ಮತ್ತು testing.',
        'ଏହି ଅଧ୍ୟାୟ regular expressions ଗଭୀରରେ: backtracking, lookarounds, flags, unicode, replace, ReDoS ଓ testing।',
        'يتعمق هذا الفصل في التعابير النمطية: التراجع في المحرك والنظر حول الموضع والأعلام ويونيكود والاستبدال وهجمات ReDoS واختبار الأنماط.',
        'Dieses Kapitel geht tief in reguläre Ausdrücke: Backtracking, Lookarounds, Flags, Unicode, Ersetzen, ReDoS und Tests.'),
    say('engine', 'The engine', 'The engine tries the pattern at each position and backtracks when a step fails. Greedy takes as much as it can, lazy as little as it can.',
        'Engine हर position पर pattern आज़माता है और step fail होने पर पीछे जाता है। Greedy ज़्यादा लेता है, lazy कम।',
        'Engine ಪ್ರತಿ position ನಲ್ಲಿ pattern ಪ್ರಯತ್ನಿಸಿ ವಿಫಲವಾದರೆ ಹಿಂದೆ ಹೋಗುತ್ತದೆ. Greedy ಹೆಚ್ಚು, lazy ಕಡಿಮೆ.',
        'Engine ପ୍ରତି position ରେ pattern ଚେଷ୍ଟା କରେ, ବିଫଳ ହେଲେ ପଛକୁ ଯାଏ। Greedy ଅଧିକ, lazy କମ୍।',
        'يجرب المحرك النمط عند كل موضع ويتراجع عند فشل خطوة. الجشع يأخذ أكثر ما يمكن والكسول أقل ما يمكن.',
        'Die Engine probiert das Muster an jeder Stelle und geht bei Fehlern zurück. Gierig nimmt viel, faul wenig.'),
    say('lookaround', 'Lookarounds', 'Lookaheads and lookbehinds check text around a position without taking it. Backreferences match the same text again.',
        'Lookaheads और lookbehinds position के आसपास का text बिना लिए जांचते हैं। Backreferences वही text दोबारा मिलाते हैं।',
        'Lookaheads ಮತ್ತು lookbehinds ಸುತ್ತಲಿನ text ಪರಿಶೀಲಿಸುತ್ತವೆ. Backreferences ಅದೇ text ಮತ್ತೆ ಹೊಂದಿಸುತ್ತವೆ.',
        'Lookaheads ଓ lookbehinds ଚାରିପାଖ text ଯାଞ୍ଚ କରନ୍ତି। Backreferences ସେହି text ପୁଣି ମେଳାଏ।',
        'تتحقق النظرات الأمامية والخلفية من النص حول الموضع دون أخذه، وتطابق المراجع الخلفية النص نفسه مرة أخرى.',
        'Lookaheads und Lookbehinds prüfen den Text um eine Stelle, ohne ihn zu nehmen. Rückverweise finden denselben Text erneut.'),
    say('flags', 'Flags', 'The m flag works per line, s lets the dot match new lines, and g and y remember lastIndex. Drop g for yes or no checks.',
        'm flag हर line पर, s dot को new line तक, और g व y lastIndex याद रखते हैं। हां या ना checks के लिए g हटाएं।',
        'm flag ಪ್ರತಿ ಸಾಲಿಗೆ, s dot ಗೆ new line, g ಮತ್ತು y lastIndex ನೆನಪಿಡುತ್ತವೆ.',
        'm flag ପ୍ରତି ଧାଡ଼ିରେ, s dot କୁ new line, g ଓ y lastIndex ମନେ ରଖନ୍ତି।',
        'يعمل العلم m لكل سطر، ويجعل s النقطة تطابق السطر الجديد، ويتذكر g وy قيمة lastIndex. أزل g في فحوص نعم أو لا.',
        'Das m-Flag wirkt pro Zeile, s lässt den Punkt Zeilenumbrüche finden, g und y merken sich lastIndex.'),
    say('unicode', 'Unicode', 'With the u flag, p L matches a letter in any language and an emoji counts as one character.',
        'u flag के साथ p L किसी भी भाषा का अक्षर मिलाता है और emoji एक character गिना जाता है।',
        'u flag ಜೊತೆ p L ಯಾವುದೇ ಭಾಷೆಯ ಅಕ್ಷರ ಹೊಂದಿಸುತ್ತದೆ, emoji ಒಂದು character.',
        'u flag ସହ p L ଯେକୌଣସି ଭାଷାର ଅକ୍ଷର ମେଳାଏ, emoji ଗୋଟିଏ character।',
        'مع العلم u يطابق p L حرفًا من أي لغة ويُعد الرمز التعبيري حرفًا واحدًا.',
        'Mit dem u-Flag findet p L einen Buchstaben jeder Sprache, und ein Emoji zählt als ein Zeichen.'),
    say('replace', 'Replace', 'replace can use group numbers, group names or a function. Use it to mask passwords and card numbers, and use sticky patterns to read tokens.',
        'replace group numbers, names या function इस्तेमाल कर सकता है। Passwords और card numbers छिपाने के लिए इसका उपयोग करें।',
        'replace group numbers, names ಅಥವಾ function ಬಳಸಬಹುದು. Passwords ಮತ್ತು card numbers ಮರೆಮಾಡಲು ಬಳಸಿ.',
        'replace group numbers, names କିମ୍ବା function ବ୍ୟବହାର କରିପାରେ। Passwords ଓ card numbers ଲୁଚାନ୍ତୁ।',
        'يمكن لـ replace استخدام أرقام المجموعات أو أسمائها أو دالة. استخدمه لإخفاء كلمات المرور وأرقام البطاقات.',
        'replace kann Gruppennummern, Namen oder eine Funktion nutzen. Damit maskierst du Passwörter und Kartennummern.'),
    say('redos', 'ReDoS', 'Nested quantifiers can make matching take exponential time. Limit input length, prefer specific classes and lint your patterns.',
        'Nested quantifiers matching को exponential समय तक ले जा सकते हैं। Input की लंबाई सीमित करें और patterns को lint करें।',
        'Nested quantifiers exponential ಸಮಯ ತೆಗೆದುಕೊಳ್ಳಬಹುದು. Input ಉದ್ದ ಮಿತಿಗೊಳಿಸಿ, patterns lint ಮಾಡಿ.',
        'Nested quantifiers exponential ସମୟ ନେଇପାରେ। Input ଲମ୍ବ ସୀମିତ କରନ୍ତୁ, patterns lint କରନ୍ତୁ।',
        'قد تجعل المكممات المتداخلة المطابقة تستغرق وقتًا أسيًا. حدد طول المدخلات وافحص أنماطك بأداة فحص.',
        'Verschachtelte Quantoren können exponentiell lange brauchen. Begrenze die Eingabe und prüfe Muster mit einem Linter.'),
    say('validate', 'Validation', 'A regex checks the shape of text, not its meaning. Keep patterns in one module and test them with tables of matching and non matching strings.',
        'Regex text का आकार जांचता है, अर्थ नहीं। Patterns एक module में रखें और matching व non matching strings की tables से test करें।',
        'Regex text ನ ಆಕಾರ ಪರಿಶೀಲಿಸುತ್ತದೆ, ಅರ್ಥವಲ್ಲ. Patterns ಅನ್ನು tables ನಿಂದ test ಮಾಡಿ.',
        'Regex text ର ଆକାର ଯାଞ୍ଚ କରେ, ଅର୍ଥ ନୁହେଁ। Patterns କୁ tables ରେ test କରନ୍ତୁ।',
        'يتحقق التعبير النمطي من شكل النص لا معناه. احفظ الأنماط في وحدة واحدة واختبرها بجداول من النصوص المطابقة وغير المطابقة.',
        'Ein Regex prüft die Form, nicht die Bedeutung. Teste Muster mit Tabellen passender und unpassender Texte.'),
    say('scenario', 'Scenario', 'One pattern with named groups turns each log line into an object, so failed and slow requests are easy to list.',
        'Named groups वाला एक pattern हर log line को object बना देता है, जिससे failed और slow requests आसानी से मिलते हैं।',
        'Named groups ಇರುವ pattern ಪ್ರತಿ log line ಅನ್ನು object ಮಾಡುತ್ತದೆ.',
        'Named groups ଥିବା pattern ପ୍ରତି log line କୁ object କରେ।',
        'نمط واحد بمجموعات مسماة يحول كل سطر سجل إلى كائن، فيسهل سرد الطلبات الفاشلة والبطيئة.',
        'Ein Muster mit benannten Gruppen macht aus jeder Logzeile ein Objekt, so findest du fehlerhafte und langsame Anfragen.'),
    say('practice', 'Hands-on', 'Practise extracting prices, a password policy with lookaheads, masking card numbers, and parsing key value pairs.',
        'Prices निकालना, lookaheads से password policy, card numbers छिपाना और key value pairs parse करने का अभ्यास करें।',
        'Prices ತೆಗೆಯುವುದು, password policy, card numbers ಮರೆಮಾಡುವುದು ಮತ್ತು key value pairs ಅಭ್ಯಾಸ ಮಾಡಿ.',
        'Prices ବାହାର କରିବା, password policy, card numbers ଲୁଚାଇବା ଓ key value pairs ଅଭ୍ୟାସ କରନ୍ତୁ।',
        'تدرب على استخراج الأسعار وسياسة كلمة مرور بالنظر الأمامي وإخفاء أرقام البطاقات وتحليل أزواج المفتاح والقيمة.',
        'Übe Preise auslesen, eine Passwortregel mit Lookaheads, Kartennummern maskieren und Schlüssel-Wert-Paare lesen.'),
]

QUIZ = [
    quiz('e', 'What does the lazy pattern match?', ['&lt;b&gt;A&lt;/b&gt;', '&lt;b&gt;A&lt;/b&gt;&lt;b&gt;B&lt;/b&gt;', 'A', 'Nothing'], 0, 'Lazy.', 'The ? after * stops at the first closing tag.', code='"<b>A</b><b>B</b>".match(/<b>.*?<\\/b>/)[0];'),
    quiz('e', 'Which flag makes ^ and $ work on every line?', ['m', 's', 'g', 'y'], 0, 'Multiline.', 's is for the dot, g for all matches.'),
    quiz('e', 'Which pattern matches a letter in any language?', ['/\\p{L}/u', '/[a-z]/i', '/\\w/', '/./'], 0, 'Unicode property.', '\\w only covers A to Z, digits and underscore.'),
    quiz('m', 'What does (?<=₹)\\d+ return from "₹40"?', ['40', '₹40', '₹', 'Nothing'], 0, 'Lookbehind does not consume.', 'The ₹ is checked but left out of the match.'),
    quiz('m', 'Why can calling test() twice on the same /x/g regex give different results?', ['It remembers lastIndex between calls', 'Regexes are random', 'test() changes the string', 'The g flag is ignored'], 0, 'State.', 'Drop g for yes or no checks, or reset lastIndex.'),
    quiz('m', 'What does \\1 mean in /(\\w+) \\1/?', ['The same text that group 1 matched', 'The digit 1', 'Group 1 again as a pattern', 'One repetition'], 0, 'Backreference.', 'It finds repeated words such as "the the".'),
    quiz('m', 'In replace(re, fn), what does fn receive after the full match?', ['Each captured group in order', 'Only the index', 'Nothing', 'The flags'], 0, 'Groups first.', 'Then the offset, the whole string and the named groups object.'),
    quiz('h', 'Which pattern is at risk of catastrophic backtracking?', ['/^(a+)+$/', '/^a+$/', '/^[a-z]{3}$/', '/^\\d{6}$/'], 0, 'Nested quantifier.', 'The engine tries every way to split the run of a characters.'),
    quiz('h', 'What does the y flag do?', ['Matches only exactly at lastIndex', 'Ignores case', 'Matches all occurrences', 'Allows lookbehind'], 0, 'Sticky.', 'That is how tokenisers read one token at a time.'),
    quiz('h', 'An ISO date regex accepts 2026-02-31. What is the right fix?', ['Check the shape with the regex, then parse the date with real code', 'Write a longer regex for every month', 'Remove the check', 'Use the s flag'], 0, 'Shape against meaning.', 'Temporal.PlainDate.from rejects 31 February.'),
    quiz('x', 'Why is "😀".length 2?', ['Strings count UTF-16 code units, and this emoji needs two', 'Emoji are two characters', 'A bug in V8', 'Because of the u flag'], 0, 'Surrogate pairs.', 'Spread or the u flag count code points instead.'),
    quiz('x', 'What does "a1b22".split(/(\\d+)/) return?', ['["a", "1", "b", "22", ""]', '["a", "b"]', '["a1", "b22"]', '["1", "22"]'], 0, 'Captured separators stay.', 'A capture group in split keeps the separators in the result.'),
]

CALC = [
    calc('e', 'How many matches does /\\d+/g find in "PEN 2, BOOK 10, BAG 3"?', '3', 'Runs of digits.', ['2, 10 and 3.']),
    calc('e', '/^\\d{6}$/ accepts PIN codes. How many digits must the input have?', '6', 'Exactly.', ['{6} means exactly six, and ^ $ forbid anything else.']),
    calc('m', 'How many strings of only "a" and "b" of length 3 does /^[ab]{3}$/ accept?', '8', 'Two choices per position.', ['<span class="eq">2<sup>3</sup> = 8</span>']),
    calc('m', 'A password must have 4 kinds of character. A test suite checks each missing kind once, plus one valid password and one too short. How many cases?', '6', 'One per rule plus two.', ['<span class="eq">4 + 1 + 1 = 6</span>']),
    calc('m', 'A card number 4111111111111111 is masked to keep the first 4 and last 4 digits. How many asterisks?', '8', '16 digits in total.', ['<span class="eq">16 − 4 − 4 = 8</span>']),
    calc('h', 'With ^(a+)+$, the number of ways to split n letters doubles with each extra letter. Going from 22 to 26 letters multiplies the work by how much?', '16', 'Four doublings.', ['<span class="eq">2<sup>4</sup> = 16</span>']),
    calc('h', 'In the log scenario, how many of the 5 lines failed to match the pattern?', '1', 'Only the garbage line.', ['Four real log lines parsed, one rejected.']),
    calc('x', 'A tokeniser reads status == "failed" && ms > 1000 and skips spaces. How many tokens does it produce?', '7', 'Count names, operators, values.', ['status, ==, "failed", &&, ms, >, 1000.']),
]

EX = [
    ex('prices', 'e', 'Extract rupee prices', '<p>Write <code>rupees(text)</code> that returns every rupee amount in the text as numbers. Amounts look like <code>₹40</code> or <code>₹1,250</code>. Ignore amounts in other currencies.</p>',
       'function rupees(text) {\n  \n}\n',
       [('rupees("Pen ₹40, Bag $30, Book ₹1,250")', [40, 1250]), ('rupees("no prices")', [])],
       'function rupees(text) {\n  return [...text.matchAll(/₹([\\d,]+)/g)].map(m => Number(m[1].replaceAll(",", "")));\n}', hint='<code>matchAll</code> with a group for the digits and commas, then remove the commas.', why='matchAll returns an iterator, and spreading it gives every match with its groups.'),
    ex('policy', 'm', 'A password policy', '<p>Write <code>isStrong(pw)</code> that returns true when the password has at least 8 characters, a lower case letter, a capital, a digit and a symbol (anything that is not a letter, digit or space).</p>',
       'function isStrong(pw) {\n  \n}\n',
       [('isStrong("Secret1!")', True), ('isStrong("secret1!")', False), ('isStrong("SECRET1!")', False), ('isStrong("Secret!!")', False), ('isStrong("Secret12")', False), ('isStrong("Se1!")', False)],
       'function isStrong(pw) {\n  return /^(?=.*[a-z])(?=.*[A-Z])(?=.*\\d)(?=.*[^\\w\\s]).{8,}$/.test(pw);\n}', hint='One lookahead per rule, then <code>.{8,}</code> for the length.', why='Each failing test in the list misses exactly one rule, which is how you design a password test suite.'),
    ex('mask', 'h', 'Mask card numbers', '<p>Write <code>maskCards(text)</code> that replaces every run of 13 to 19 digits with the first 4 digits, then one <code>*</code> per hidden digit, then the last 4 digits. Leave shorter numbers alone.</p>',
       'function maskCards(text) {\n  \n}\n',
       [('maskCards("card 4111111111111111 ok")', 'card 4111********1111 ok'), ('maskCards("order 1042 and 1234567890123")', 'order 1042 and 1234*****0123'), ('maskCards("none")', 'none')],
       'function maskCards(text) {\n  return text.replace(/\\b(\\d{4})(\\d{5,11})(\\d{4})\\b/g, (all, a, mid, b) => a + "*".repeat(mid.length) + b);\n}', hint='Three groups: 4 digits, the middle, 4 digits. A replace function can count the middle.', why='A function replacement is the only way to make the number of stars depend on the input.'),
    ex('kv', 'x', 'Parse key=value pairs', '<p>Write <code>parsePairs(text)</code> that reads pairs such as <code>env=staging retries=2 name="smoke run"</code> into an object. Values in double quotes may contain spaces. Values that are whole numbers become numbers.</p>',
       'function parsePairs(text) {\n  \n}\n',
       [('parsePairs(\'env=staging retries=2 name="smoke run"\')', {'env': 'staging', 'retries': 2, 'name': 'smoke run'}), ('parsePairs("")', {}), ('parsePairs(\'a="1"\')', {'a': 1})],
       'function parsePairs(text) {\n  const out = {};\n  for (const m of text.matchAll(/(\\w+)=(?:"([^"]*)"|(\\S+))/g)) {\n    const raw = m[2] ?? m[3];\n    out[m[1]] = /^-?\\d+$/.test(raw) ? Number(raw) : raw;\n  }\n  return out;\n}',
       hint='An alternation: a quoted value <code>"([^"]*)"</code> or a plain one <code>(\\S+)</code>. Only one of the two groups is filled.', why='CLI flags, test tags and environment strings all use this format.'),
]

T = {
    'slug': 'js-regex', 'title': 'Regular expressions in depth', 'short': 'Regex in depth', 'emoji': '🧷', 'module': MODULE, 'minutes': 18,
    'lead': 'Go beyond the basics of {{ch:js-strings-dates-json}}: how the backtracking engine finds a match, greedy and lazy quantifiers, lookarounds and backreferences, every flag and the lastIndex trap, unicode letters in every language, replacing and masking, a sticky tokeniser, ReDoS, and testing patterns with tables.',
    'desc': 'JavaScript regex in depth: backtracking, greedy and lazy, lookahead, lookbehind, backreferences, flags g m s y u v, lastIndex, unicode property escapes, replace with functions, masking, tokenizer, ReDoS and testing regular expressions.',
    'summary': 'How the backtracking engine matches, greedy against lazy, lookarounds for password rules and backreferences, the m, s, g and y flags and the lastIndex trap, unicode letters and emoji, replacing with groups and functions to mask secrets, a sticky tokeniser, catastrophic backtracking, validation patterns with table driven tests, and parsing access logs.',
    'keywords': ['regex', 'regular expressions', 'backtracking', 'lazy quantifier', 'lookahead', 'lookbehind', 'backreference', 'lastIndex', 'unicode regex', 'replace function', 'masking', 'tokenizer', 'ReDoS', 'validation', 'log parsing', 'interview'],
    'qa_intro': 'Regular expressions check text in assertions, extract ids from pages and logs, mask secrets in reports and find bugs in validation rules. This chapter makes you fluent and safe with them.',
    'parts': PARTS, 'codes': CODES, 'lanes': LANES, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
