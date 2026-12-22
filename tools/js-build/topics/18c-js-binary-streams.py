# Chapter: binary data and streams in depth. Reading a real file format with DataView, base64 and hex built into
# Uint8Array, text encodings that break, Blob and File, resizable buffers and Float16Array, Web Streams with
# TransformStream, gzip with CompressionStream, backpressure, and a 200,000 row CSV report that streams.
from kit import part, run, dom, test, show, say, quiz, calc, ex, panel, pkg

MODULE = ('🔬', 'JavaScript in depth', 'js-depth', 'How the engine really works, errors and debugging, regular expressions, functional programming, metaprogramming and Node.js internals.')

CODES = {
    'png': run('''
import { crc32 } from "node:zlib";

// The first 33 bytes of a real PNG photo, 640 × 480 pixels, as they sit on disk
const file = Uint8Array.fromHex(
  "89504e470d0a1a0a" +                 // signature: every PNG starts with these 8 bytes
  "0000000d" + "49484452" +            // chunk length 13, chunk type "IHDR"
  "00000280" + "000001e0" +            // width, height (big endian 32 bit numbers)
  "08" + "02" + "00" + "00" + "00" +   // bit depth, colour type, compression, filter, interlace
  "bab34bb3"                           // CRC check of the chunk
);

const view = new DataView(file.buffer);
const isPng = file.subarray(0, 8).toHex() === "89504e470d0a1a0a";
const type = new TextDecoder().decode(file.subarray(12, 16));
const width = view.getUint32(16);          // DataView reads big endian unless told otherwise
const height = view.getUint32(20);
const colour = { 0: "grey", 2: "RGB", 3: "palette", 4: "grey + alpha", 6: "RGBA" }[file[25]];
console.log({ isPng, type, width, height, bitDepth: file[24], colour });

// Is the chunk damaged? Recompute its CRC over type + data and compare
const stored = view.getUint32(29);
const actual = crc32(file.subarray(12, 29));
console.log("CRC ok:", stored === actual, stored.toString(16), actual.toString(16));

// The same 4 bytes read the other way round give nonsense
console.log("width read little endian:", view.getUint32(16, true));
''', 'Read a PNG header byte by byte'),
    'b64': run('''
// Text becomes bytes with an encoding. UTF-8 uses 1 to 4 bytes per character.
const bytes = new TextEncoder().encode("Chai ☕ ₹20");
console.log(bytes.length, "bytes:", bytes.toHex());

// btoa only understands characters 0 to 255, so it fails on real text
try { btoa("Chai ☕ ₹20"); } catch (e) { console.log("btoa:", e.name); }

// Uint8Array has base64 and hex built in (ECMAScript 2026)
const b64 = bytes.toBase64();
console.log("base64:", b64);
console.log("url safe:", bytes.toBase64({ alphabet: "base64url", omitPadding: true }));
const back = Uint8Array.fromBase64(b64);
console.log("decoded:", new TextDecoder().decode(back));

// A broken byte sequence: the decoder can replace it or refuse it
const broken = Uint8Array.of(0x43, 0x68, 0xe2, 0x98);          // "Ch" plus half of ☕
console.log("lenient:", new TextDecoder().decode(broken));
try { new TextDecoder("utf-8", { fatal: true }).decode(broken); }
catch (e) { console.log("strict:", e.name); }
''', 'Text, bytes, base64 and hex'),
    'modern': run('''
// Resizable buffers (ECMAScript 2024): grow memory without copying into a new buffer by hand
const buf = new ArrayBuffer(4, { maxByteLength: 64 });
const view = new Uint8Array(buf);                 // a length-tracking view follows the buffer
view.set([1, 2, 3, 4]);
buf.resize(8);
console.log(buf.byteLength, view.length, view.join(" "));

// transfer(): move the bytes to a new buffer and detach the old one
const moved = buf.transfer();
console.log("old:", buf.byteLength, buf.detached, " new:", moved.byteLength);

// Float16Array (ECMAScript 2025): half the size of Float32, used for AI model weights and graphics
const weights = [0.1, 3.14159, 65504, 70000];
const f16 = Float16Array.from(weights);
console.log(f16.join(", "));
console.log("bytes per number:", Float16Array.BYTES_PER_ELEMENT, "against", Float32Array.BYTES_PER_ELEMENT);
''', 'Resizable buffers, transfer() and Float16Array'),
    'blob': run('''
// A Blob is an immutable lump of bytes with a type. A File is a Blob with a name and a date.
const csv = "name,amount\\nAsha,250\\nRavi,120\\n";
const file = new File([csv], "bills.csv", { type: "text/csv", lastModified: Date.UTC(2026, 11, 1) });
console.log(file.name, file.type, file.size, "bytes");

// Read it in different shapes. All of these return promises.
console.log(JSON.stringify(await file.text()));
const bytes = await file.bytes();                 // Uint8Array
console.log("first bytes:", bytes.subarray(0, 4).toHex());

// slice() makes a new Blob without reading anything, so huge files can be read piece by piece
const head = file.slice(0, 11);
console.log("header:", await head.text());

// Build a file from parts, then turn it into a URL a page could download (browsers) or send with fetch
const report = new Blob(["total,", String(370), "\\n"], { type: "text/csv" });
const res = new Response(report);
console.log(res.headers.get("content-type"), await res.text());
''', 'Blob and File: bytes with a name and a type'),
    'streams': run('''
// A ReadableStream hands out chunks one at a time. Here the source is a list of log lines.
const lines = ["GET /menu 200", "GET /cart 500", "POST /pay 200", "GET /menu 404"];
const source = new ReadableStream({
  pull(controller) {                          // called whenever the reader wants more
    if (lines.length) controller.enqueue(lines.shift());
    else controller.close();
  },
});

// A TransformStream changes chunks as they pass. This one keeps only errors.
const onlyErrors = new TransformStream({
  transform(line, controller) {
    const status = Number(line.split(" ").at(-1));
    if (status >= 400) controller.enqueue(`⚠ ${line}`);
  },
});

for await (const chunk of source.pipeThrough(onlyErrors)) console.log(chunk);

// Built-in transforms: text to bytes, gzip, and back again
const text = "chai ".repeat(2000);
const gz = ReadableStream.from([text])
  .pipeThrough(new TextEncoderStream())
  .pipeThrough(new CompressionStream("gzip"));
const zipped = await new Response(gz).bytes();
console.log(`${text.length} bytes of text became ${zipped.length} bytes of gzip`);

let unzipped = "";
const back = new Blob([zipped]).stream()
  .pipeThrough(new DecompressionStream("gzip"))
  .pipeThrough(new TextDecoderStream());
for await (const piece of back) unzipped += piece;
console.log("round trip ok:", unzipped === text);
''', 'Web Streams: filter log lines, then gzip and back'),
    'pressure': run('''
// A fast producer and a slow consumer. Backpressure makes the producer wait instead of filling memory.
const sleep = ms => new Promise(r => setTimeout(r, ms));
let made = 0;

const fast = new ReadableStream({
  async pull(controller) {
    made++;
    controller.enqueue(`photo ${made}`);
    console.log(`made photo ${made}   (room left in the queue: ${controller.desiredSize})`);
    if (made === 6) controller.close();
  },
}, { highWaterMark: 2 });                     // keep at most 2 chunks waiting

const slow = new WritableStream({
  async write(chunk) {
    await sleep(30);                           // uploading is slow
    console.log(`   uploaded ${chunk}`);
  },
}, { highWaterMark: 1 });

await fast.pipeTo(slow);
console.log("done, and never more than a few photos waited in memory");
''', 'Backpressure between a fast producer and a slow consumer'),
    'csv': run('''
import http from "node:http";

// A server sends 200,000 sales rows as one long CSV, written piece by piece
const cities = ["Pune", "Delhi", "Chennai", "Kolkata"];
const server = http.createServer(async (req, res) => {
  res.writeHead(200, { "Content-Type": "text/csv" });
  res.write("city,amount\\n");
  for (let i = 0; i < 200_000; i++) {
    const ok = res.write(`${cities[i % 4]},${(i % 50) + 1}\\n`);
    if (!ok) await new Promise(r => res.once("drain", r));     // Node's own backpressure
  }
  res.end();
}).listen(0);

// Turns text pieces into whole lines. A piece can end in the middle of a line, so keep the rest.
function splitLines() {
  let rest = "";
  return new TransformStream({
    transform(piece, controller) {
      const parts = (rest + piece).split("\\n");
      rest = parts.pop();                                        // the unfinished last line
      for (const line of parts) controller.enqueue(line);
    },
    flush(controller) { if (rest) controller.enqueue(rest); },
  });
}

const res = await fetch(`http://localhost:${server.address().port}/sales.csv`);
const rows = res.body.pipeThrough(new TextDecoderStream()).pipeThrough(splitLines());

const totals = {};
let count = -1;                                       // -1 skips the header line
for await (const line of rows) {
  count++;
  if (count === 0) continue;
  const [city, amount] = line.split(",");
  totals[city] = (totals[city] ?? 0) + Number(amount);
}
console.log("rows:", count.toLocaleString("en-IN"));
console.log(totals);
server.close();
''', 'Stream a 200,000 row CSV and total it without loading it all'),
}

PARTS = [
    part('why', '🧱', 'Files are just bytes', '''
<p>A photo, a song, a PDF and a ZIP file are all long rows of numbers from 0 to 255 called <b>bytes</b>. {{Ch:js-collections-iterators}} introduced ArrayBuffer, typed arrays and DataView. This chapter uses them for real work. Every file format starts with a few known bytes, called a <b>signature</b> or magic number, followed by fields at fixed positions. Reading a format means knowing which byte means what, like reading a railway ticket where the PNR is always in the same box.</p>
<div class="viz" data-viz="jsbytes"></div>
<p>PNG stores its numbers <b>big endian</b>, the largest byte first, as most network protocols do. Read the same four bytes little endian and the width becomes a number in the billions. A CRC check at the end of every chunk tells a program when a download was damaged.</p>
[[png]]
''', qa=True, qa_why='Testers check uploads with real files: a renamed .exe pretending to be a .png is caught by its signature, not by its name.',
        kw=['bytes', 'file signature', 'magic number', 'PNG', 'IHDR', 'DataView', 'getUint32', 'big endian', 'little endian', 'CRC', 'crc32', 'file format', 'subarray']),
    part('encode', '🔤', 'Text, base64, hex and newer buffers', '''
<p>Text becomes bytes through an <b>encoding</b>. UTF-8, the encoding of almost the whole web, uses one byte for English letters and up to four for other characters, so "Chai ☕ ₹20" is 10 characters but 14 bytes. <b>Base64</b> turns any bytes into safe letters for JSON, email and URLs, and <b>hex</b> writes each byte as two digits. The old <code>btoa</code> breaks on anything outside the first 256 characters. ECMAScript 2026 added <code>toBase64</code>, <code>fromBase64</code>, <code>toHex</code> and <code>fromHex</code> straight on <code>Uint8Array</code>.</p>
[[b64]]
<p>A cut off download can end halfway through a character. A normal <code>TextDecoder</code> shows the replacement sign �, and one made with <code>fatal: true</code> throws, which is safer when the data matters.</p>
<p>Buffers also learned new tricks. ECMAScript 2024 gave ArrayBuffer a <code>resize</code> method and <code>transfer()</code>, and ECMAScript 2025 added <b>Float16Array</b>, half sized decimal numbers used for AI model weights and graphics. Half size means less precision: 0.1 becomes 0.0999755859375, and anything above 65504 becomes Infinity.</p>
[[modern]]
''', kw=['UTF-8', 'TextEncoder', 'TextDecoder', 'fatal', 'replacement character', 'base64', 'base64url', 'hex', 'toBase64', 'fromBase64', 'toHex', 'fromHex', 'btoa', 'resizable ArrayBuffer', 'maxByteLength', 'transfer', 'detached', 'Float16Array']),
    part('files', '📎', 'Blob and File', '''
<p>A <b>Blob</b> is a lump of bytes with a type such as <code>text/csv</code> or <code>image/png</code>. A <b>File</b> is a Blob with a name and a date, which is exactly what an <code>&lt;input type="file"&gt;</code> gives you. Blobs are read with promises: <code>text()</code>, <code>bytes()</code>, <code>arrayBuffer()</code> or <code>stream()</code>. <code>slice()</code> cuts a piece without reading anything, so a 2 GB video can be uploaded in 5 MB parts that resume after a failure.</p>
[[blob]]
<p>In a browser, <code>URL.createObjectURL(blob)</code> gives a link for a download button or an image preview. Call <code>URL.revokeObjectURL</code> when you are done, or the bytes stay in memory until the page closes.</p>
''', qa=True, qa_why='Upload tests use Blob and File objects to send files of exact sizes, including the size just over the limit.',
        kw=['Blob', 'File', 'input type file', 'text()', 'bytes()', 'arrayBuffer()', 'stream()', 'slice', 'chunked upload', 'resumable upload', 'createObjectURL', 'revokeObjectURL', 'MIME type']),
    part('streams', '🚰', 'Web Streams', '''
<p>Reading a whole file before using it is like filling a bucket before you can drink. A <b>stream</b> hands out the data in chunks as it arrives, so work starts at once and memory stays small. Web Streams have three kinds: a <b>ReadableStream</b> gives chunks, a <b>WritableStream</b> takes them, and a <b>TransformStream</b> sits in between and changes them. <code>pipeThrough</code> joins them into a pipeline, and <code>for await</code> reads the end.</p>
[[streams]]
<p>The same API works in browsers, Node.js, Deno and Bun. <code>fetch</code> bodies are ReadableStreams, and the built in <code>TextDecoderStream</code>, <code>CompressionStream</code> and <code>DecompressionStream</code> plug straight into a pipeline. Node.js also has its older streams, and <code>Readable.fromWeb</code> and <code>Readable.toWeb</code> convert between the two.</p>
''', kw=['ReadableStream', 'WritableStream', 'TransformStream', 'pipeThrough', 'pipeTo', 'for await', 'chunks', 'TextEncoderStream', 'TextDecoderStream', 'CompressionStream', 'DecompressionStream', 'gzip', 'ReadableStream.from', 'Readable.fromWeb']),
    part('pressure', '🚦', 'Backpressure', '''
<p>What if the producer is faster than the consumer, such as a phone taking photos faster than the network can upload them? Without control the waiting chunks pile up until the app runs out of memory. <b>Backpressure</b> is the signal that flows backwards: the consumer is full, so the producer pauses. Each stream has a <b>highWaterMark</b>, the number of chunks it is happy to hold, and <code>desiredSize</code> says how much room is left.</p>
<div class="viz" data-viz="jspressure"></div>
[[pressure]]
<p>Pipes handle backpressure for you. Code that calls <code>controller.enqueue</code> in a loop without looking at <code>desiredSize</code>, or Node code that ignores the <code>false</code> returned by <code>write</code>, loses it and fills memory.</p>
''', kw=['backpressure', 'highWaterMark', 'desiredSize', 'queue', 'slow consumer', 'pull', 'drain event', 'write returns false', 'memory growth']),
    part('scenario', '🎬', 'Real world scenario: a sales report that never ran out of memory', '''
<div class="scenario"><b>The situation</b>A shop chain's admin page downloaded the whole sales export, a CSV with 200,000 rows, then split it into lines. On older office laptops the tab crashed with "Aw, Snap! Out of memory" every month end.</div>
<p>The fix streams the response. Bytes become text with <code>TextDecoderStream</code>, a small transform cuts text into lines, keeping any half line for the next chunk, and the totals are added up as the lines pass. Memory stays flat however big the file grows, and the server side uses Node's own backpressure with the <code>drain</code> event.</p>
[[csv]]
<div class="tw"><table class="jt"><tr><th>Step</th><th>Tool</th></tr>
<tr><td>Bytes from the network</td><td><code>res.body</code>, a ReadableStream</td></tr>
<tr><td>Bytes to text</td><td><code>TextDecoderStream</code>, which handles characters split across chunks</td></tr>
<tr><td>Text to lines</td><td>a TransformStream that keeps the unfinished line</td></tr>
<tr><td>Totals</td><td><code>for await</code> over the lines</td></tr>
<tr><td>A huge export to save</td><td><code>pipeThrough(new CompressionStream("gzip"))</code> before writing</td></tr></table></div>
''', kw=['streaming CSV', 'line splitter', 'TextDecoderStream', 'fetch body', 'out of memory', 'drain', 'large export', 'report']),
]

INFO = {'title': 'Bytes and streams', 'panels': [
    panel([['e', '🧱'], ['t', 'view.getUint32(16)', {'b': 1}]], 'DataView', 'Read fields at known places.', 'Mind the byte order.'),
    panel([['e', '🔤'], ['t', 'bytes.toBase64()', {'b': 1}]], 'Base64 and hex', 'Built into Uint8Array.', 'btoa breaks on ₹ and ☕.'),
    panel([['e', '🚰'], ['t', 'body.pipeThrough(t)', {'b': 1, 'size': 10}]], 'Streams', 'Chunks, not buckets.', 'Work starts at once.'),
    panel([['e', '🚦'], ['t', 'highWaterMark: 2', {'b': 1}]], 'Backpressure', 'A full consumer pauses the producer.', 'Memory stays flat.')],
    'remember': 'Files are bytes at known places, so read them with DataView and the right byte order. Use TextEncoder and TextDecoder for text, and the Uint8Array base64 and hex methods instead of btoa. Treat Blobs and Files as promises of bytes, and process big data as streams that respect backpressure.'}

REAL = [
    ['🖼️', 'An image upload form', 'Checks the first bytes of a file to make sure a "photo.png" really is a PNG before it uploads anything.'],
    ['🎥', 'A video platform', 'Slices big files into parts with Blob.slice, so a failed upload restarts from the last part instead of the start.'],
    ['📊', 'An admin dashboard', 'Streams a large CSV export line by line, so the browser tab never runs out of memory.'],
]

SAY = [
    say('top', 'Welcome', 'Welcome to binary data and streams. We will read real file bytes and process big data in small chunks.',
        'Binary data और streams में स्वागत है। हम असली file bytes पढ़ेंगे और बड़े data को छोटे chunks में संभालेंगे।',
        'Binary data ಮತ್ತು streams ಗೆ ಸ್ವಾಗತ.',
        'Binary data ଓ streams କୁ ସ୍ୱାଗତ।',
        'مرحبًا بك في البيانات الثنائية والتدفقات، سنقرأ بايتات ملفات حقيقية ونعالج البيانات الكبيرة على أجزاء صغيرة.',
        'Willkommen zu Binärdaten und Streams. Wir lesen echte Dateibytes und verarbeiten große Daten in kleinen Stücken.'),
    say('why', 'Files are bytes', 'Every file starts with known bytes. Data view reads fields at fixed places, and the byte order must match the format.',
        'हर file कुछ जाने पहचाने bytes से शुरू होती है। Data view तय जगहों से fields पढ़ता है, और byte order format से मेल खाना चाहिए।',
        'ಪ್ರತಿ file ತಿಳಿದ bytes ನಿಂದ ಆರಂಭ.',
        'ପ୍ରତି file ଜଣା bytes ରୁ ଆରମ୍ଭ।',
        'يبدأ كل ملف ببايتات معروفة، ويقرأ DataView الحقول من أماكن ثابتة، ويجب أن يطابق ترتيب البايتات الصيغة.',
        'Jede Datei beginnt mit bekannten Bytes. DataView liest Felder an festen Stellen, und die Bytereihenfolge muss passen.'),
    say('encode', 'Encodings', 'UTF-8 turns text into one to four bytes per character. Use the new base64 and hex methods on Uint8Array instead of btoa.',
        'UTF-8 हर character को एक से चार bytes में बदलता है। btoa की जगह Uint8Array के नए base64 और hex methods इस्तेमाल करें।',
        'UTF-8 ಒಂದರಿಂದ ನಾಲ್ಕು bytes.',
        'UTF-8 ଏକରୁ ଚାରି bytes।',
        'يحوّل UTF-8 كل حرف إلى بايت واحد حتى أربعة، واستخدم طرق base64 وhex الجديدة بدل btoa.',
        'UTF-8 macht aus jedem Zeichen ein bis vier Bytes. Nutze die neuen base64- und hex-Methoden statt btoa.'),
    say('files', 'Blob and File', 'A blob is bytes with a type, and a file adds a name. Read them with promises, and slice big files into parts.',
        'Blob type वाले bytes हैं, और file उसमें नाम जोड़ती है। इन्हें promises से पढ़ें, और बड़ी files को हिस्सों में काटें।',
        'Blob ಮತ್ತು File.',
        'Blob ଓ File।',
        'الـ Blob بايتات لها نوع، والملف يضيف اسمًا، اقرأها بالوعود وقسّم الملفات الكبيرة إلى أجزاء.',
        'Ein Blob sind Bytes mit Typ, eine Datei hat zusätzlich einen Namen. Lies sie mit Promises und teile große Dateien.'),
    say('streams', 'Streams', 'Streams hand out data in chunks. Transform streams change each chunk, and pipe through joins them into a pipeline.',
        'Streams data को chunks में देते हैं। Transform streams हर chunk बदलते हैं, और pipe through उन्हें pipeline में जोड़ता है।',
        'Streams chunks ನಲ್ಲಿ ಕೊಡುತ್ತವೆ.',
        'Streams chunks ରେ ଦିଏ।',
        'تعطي التدفقات البيانات على أجزاء، وتغيّر تدفقات التحويل كل جزء، وتربطها pipeThrough في خط واحد.',
        'Streams geben Daten in Stücken aus. Transform-Streams ändern jedes Stück, und pipeThrough verbindet sie.'),
    say('pressure', 'Backpressure', 'When the consumer is slow, backpressure pauses the producer, so waiting chunks never fill the memory.',
        'जब consumer धीमा हो, backpressure producer को रोक देता है, ताकि इंतज़ार करते chunks memory न भरें।',
        'Backpressure producer ಅನ್ನು ನಿಲ್ಲಿಸುತ್ತದೆ.',
        'Backpressure producer କୁ ଅଟକାଏ।',
        'عندما يكون المستهلك بطيئًا يوقف الضغط العكسي المنتج، فلا تملأ الأجزاء المنتظرة الذاكرة.',
        'Ist der Verbraucher langsam, bremst Backpressure den Erzeuger, damit wartende Stücke den Speicher nicht füllen.'),
    say('scenario', 'Scenario', 'A huge sales export is streamed, decoded, split into lines and totalled as it arrives, so memory stays flat.',
        'बड़ा sales export stream होता है, decode होता है, lines में बँटता है और आते आते जुड़ता है, इसलिए memory स्थिर रहती है।',
        'CSV stream ಆಗುತ್ತದೆ.',
        'CSV stream ହୁଏ।',
        'يُبث تصدير مبيعات ضخم ويُفك ترميزه ويُقسم إلى أسطر ويُجمع أثناء وصوله، فتبقى الذاكرة ثابتة.',
        'Ein riesiger Verkaufsexport wird gestreamt, dekodiert, in Zeilen geteilt und summiert, der Speicher bleibt flach.'),
    say('practice', 'Hands-on', 'Practise writing hex, reading a big endian number, splitting chunks into lines and counting UTF-8 bytes.',
        'Hex लिखना, big endian number पढ़ना, chunks को lines में बाँटना और UTF-8 bytes गिनना अभ्यास करें।',
        'Hex, endian, lines ಅಭ್ಯಾಸ.',
        'Hex, endian, lines ଅଭ୍ୟାସ।',
        'تدرّب على كتابة hex وقراءة عدد big endian وتقسيم الأجزاء إلى أسطر وعدّ بايتات UTF-8.',
        'Übe Hex schreiben, Big-Endian-Zahlen lesen, Stücke in Zeilen teilen und UTF-8-Bytes zählen.'),
]

QUIZ = [
    quiz('e', 'How many bytes does UTF-8 use for the letter "A"?', ['1', '2', '4', '8'], 0, 'English letters are small.', 'ASCII characters take one byte in UTF-8.'),
    quiz('e', 'Why does <code>btoa("₹20")</code> throw?', ['btoa only handles characters 0 to 255', 'The string is too short', 'Base64 cannot hold numbers', 'btoa needs await'], 0, 'Old API.', 'Encode to bytes first, or use Uint8Array.prototype.toBase64.'),
    quiz('e', 'What does a File add to a Blob?', ['A name and a last modified date', 'Compression', 'A stream of events', 'Nothing'], 0, 'Name and date.', 'Both have size, type and the read methods.'),
    quiz('m', 'PNG stores width as 00 00 02 80. Read big endian, what is the width?', ['640', '128', '2147614720', '2'], 0, '0x280.', '2 × 256 + 128 = 640.'),
    quiz('m', 'What does <code>blob.slice(0, 1000)</code> read from disk?', ['Nothing yet, it makes a new Blob that points at those bytes', 'The whole file', 'The first 1000 lines', 'One kilobyte of text'], 0, 'Lazy.', 'Bytes are read only when text(), bytes() or stream() is called.'),
    quiz('m', 'What does a TransformStream do?', ['Takes chunks in and gives changed chunks out', 'Stores chunks on disk', 'Sends chunks over the network', 'Sorts all chunks'], 0, 'Middle of the pipe.', 'Examples are TextDecoderStream and CompressionStream.'),
    quiz('m', 'What does <code>desiredSize</code> of 0 tell a producer?', ['The queue is full, so wait', 'The stream has closed', 'Send exactly one more chunk', 'An error happened'], 0, 'Backpressure.', 'It is highWaterMark minus what is queued.'),
    quiz('h', 'A line splitter gets the chunks "a,1\\nb" and ",2\\n". Why must it keep "b" for later?', ['The line was cut in the middle by the chunk boundary', 'Because b is the header', 'Streams reverse order', 'It does not need to'], 0, 'Half lines.', 'Chunks do not respect line endings, so the rest joins the next chunk.'),
    quiz('h', 'What happens to 70000 stored in a Float16Array?', ['It becomes Infinity', 'It is stored exactly', 'It becomes 65535', 'It throws an error'], 0, 'Too big.', 'The largest finite half float is 65504.'),
    quiz('h', 'Node <code>res.write()</code> returned false. What should the code do?', ['Wait for the drain event before writing more', 'Write faster', 'Close the response', 'Ignore it'], 0, 'Node backpressure.', 'false means the internal buffer is over its highWaterMark.'),
]

CALC = [
    calc('e', 'How many hex digits does one byte take?', '2', 'Two digits from 00 to ff.', ['One byte is 0 to 255, which is 00 to ff in hex.']),
    calc('e', 'How many bytes does UTF-8 use for "Chai ☕ ₹20"?', '14', 'Count each character.', ['"Chai", two spaces and "20" are 8 one byte characters.', '☕ and ₹ take 3 bytes each.', '<span class="eq">8 + 3 + 3 = 14</span>']),
    calc('m', 'Base64 turns every 3 bytes into 4 letters. How many letters does 300 bytes become?', '400', 'Groups of three.', ['<span class="eq">300 ÷ 3 = 100 groups</span>', '<span class="eq">100 × 4 = 400 letters</span>']),
    calc('m', 'Read the two bytes 01 00 as a little endian Uint16. What number is it?', '1', 'Smallest byte first.', ['Little endian puts the low byte first.', '<span class="eq">0x01 + 0x00 × 256 = 1</span>']),
    calc('m', 'A 2 GB video (2048 MB) is uploaded in 5 MB parts. How many parts?', '410', 'Round up.', ['<span class="eq">2048 ÷ 5 = 409.6</span>', 'The last part is smaller, so 410 parts.']),
    calc('h', 'A Float32Array holds 1,000,000 weights. How many MB does a Float16Array of the same weights save? (1 MB = 1,000,000 bytes)', '2', 'Bytes per number.', ['<span class="eq">1,000,000 × 4 = 4 MB</span>', '<span class="eq">1,000,000 × 2 = 2 MB</span>', '<span class="eq">4 − 2 = 2 MB saved</span>']),
    calc('h', 'A stream has highWaterMark 5 and 3 chunks queued. What is desiredSize?', '2', 'Room left.', ['<span class="eq">5 − 3 = 2</span>']),
    calc('x', 'Each CSV row is about 12 bytes. Loading 200,000 rows at once as text needs at least how many KB? (1 KB = 1000 bytes)', '2400', 'Rows times size.', ['<span class="eq">200,000 × 12 = 2,400,000 bytes</span>', '<span class="eq">2,400,000 ÷ 1000 = 2400 KB</span>', 'Splitting it into line strings costs several times more, which is why streaming wins.']),
]

EX = [
    ex('hex', 'e', 'Bytes to hex', '<p>Write <code>toHex(bytes)</code> that turns an array of numbers from 0 to 255 into a hex string with two lowercase digits per byte, without using <code>Uint8Array.prototype.toHex</code>.</p>',
       'function toHex(bytes) {\n  \n}\n',
       [('toHex([0, 255, 16])', '00ff10'), ('toHex([137, 80, 78, 71])', '89504e47'), ('toHex([])', '')],
       'function toHex(bytes) {\n  return bytes.map(b => b.toString(16).padStart(2, "0")).join("");\n}',
       hint='<code>b.toString(16)</code> gives hex, and <code>padStart(2, "0")</code> adds the missing zero.', why='Hex dumps are how developers look inside files and network packets.'),
    ex('u32', 'm', 'Read a big endian number', '<p>Write <code>readU32BE(bytes, at)</code> that reads four bytes starting at index <code>at</code> as one unsigned big endian number, without DataView.</p>',
       'function readU32BE(bytes, at) {\n  \n}\n',
       [('readU32BE([0, 0, 2, 128], 0)', 640), ('readU32BE([9, 0, 0, 1, 224], 1)', 480), ('readU32BE([255, 255, 255, 255], 0)', 4294967295)],
       'function readU32BE(bytes, at) {\n  return bytes[at] * 2 ** 24 + bytes[at + 1] * 2 ** 16 + bytes[at + 2] * 2 ** 8 + bytes[at + 3];\n}',
       hint='The first byte is worth 2²⁴, the next 2¹⁶, then 2⁸, then 1. Avoid <code>&lt;&lt; 24</code>, which turns big values negative.', why='This is what <code>getUint32</code> does inside every image and font reader.'),
    ex('lines', 'h', 'Chunks to lines', '<p>Write <code>toLines(chunks)</code>. <code>chunks</code> is an array of text pieces that may cut lines anywhere. Return the complete lines (split on <code>\\n</code>), including a last line without a newline, and no empty lines.</p>',
       'function toLines(chunks) {\n  \n}\n',
       [('toLines(["a,1\\nb", ",2\\nc,3"])', ['a,1', 'b,2', 'c,3']), ('toLines(["x\\n", "y\\n"])', ['x', 'y']), ('toLines(["he", "llo"])', ['hello'])],
       'function toLines(chunks) {\n  const out = [];\n  let rest = "";\n  for (const c of chunks) {\n    const parts = (rest + c).split("\\n");\n    rest = parts.pop();\n    out.push(...parts.filter(Boolean));\n  }\n  if (rest) out.push(rest);\n  return out;\n}',
       hint='Keep the last piece after splitting, because it may be unfinished.', why='This is the heart of every streaming CSV, log and JSON lines reader.'),
    ex('utf8', 'x', 'Count UTF-8 bytes', '<p>Write <code>utf8Length(text)</code> that returns how many bytes the text takes in UTF-8, without TextEncoder or Blob. Code points below 128 take 1 byte, below 2048 take 2, below 65536 take 3, and the rest take 4.</p>',
       'function utf8Length(text) {\n  \n}\n',
       [('utf8Length("Chai ☕ ₹20")', 14), ('utf8Length("é")', 2), ('utf8Length("😀")', 4), ('utf8Length("")', 0)],
       'function utf8Length(text) {\n  let n = 0;\n  for (const ch of text) {\n    const cp = ch.codePointAt(0);\n    n += cp < 128 ? 1 : cp < 2048 ? 2 : cp < 65536 ? 3 : 4;\n  }\n  return n;\n}',
       hint='<code>for...of</code> walks whole characters, so an emoji counts once, and <code>codePointAt(0)</code> gives its number.', why='Databases and APIs limit size in bytes, not characters, so "255 characters" of Hindi text may not fit.'),
]

T = {
    'slug': 'js-binary-streams', 'title': 'Binary data and streams in depth', 'short': 'Binary data and streams', 'emoji': '🚰', 'module': MODULE, 'minutes': 25,
    'lead': 'Photos, PDFs, uploads and exports are bytes, and big ones should never be loaded in one go. This chapter reads a real PNG header with DataView, converts text with UTF-8, base64 and hex, uses Blob and File, tries resizable buffers and Float16Array, then builds Web Stream pipelines with gzip, backpressure and a 200,000 row CSV that streams.',
    'desc': 'Binary data and streams in depth: file signatures and DataView byte order, CRC checks, UTF-8 with TextEncoder and TextDecoder, Uint8Array toBase64, fromBase64, toHex and fromHex, Blob and File, slice for chunked uploads, resizable ArrayBuffer, transfer and Float16Array, ReadableStream, WritableStream and TransformStream, CompressionStream, backpressure with highWaterMark, and streaming a large CSV.',
    'summary': 'A PNG header read byte by byte, text encodings and the new base64 and hex methods, Blob and File, resizable buffers and Float16Array, Web Stream pipelines with gzip, backpressure between a fast and a slow side, and a big CSV report that streams instead of crashing.',
    'keywords': ['ArrayBuffer', 'DataView', 'endianness', 'file signature', 'UTF-8', 'base64', 'hex', 'Blob', 'File', 'Float16Array', 'ReadableStream', 'TransformStream', 'CompressionStream', 'backpressure', 'highWaterMark'],
    'qa_intro': 'Testers feed apps real and broken files: wrong signatures, cut off downloads, huge exports and slow networks, and check that nothing crashes or silently corrupts data.',
    'parts': PARTS, 'codes': CODES, 'dg': {}, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
