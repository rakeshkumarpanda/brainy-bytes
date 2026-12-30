# Building RAG systems 1.1: ingesting documents. Checked against the PyPI pages of pypdf (BSD), PyMuPDF (AGPL or commercial
# licence), Docling (IBM, MIT), MarkItDown (Microsoft, MIT) and Unstructured (Apache 2.0) in December 2026, the Apache
# Tika and Tesseract OCR project pages, and the PostgreSQL docs for INSERT ... ON CONFLICT and md5().
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from rgkit import see, ts, pg, pglab, lab, setup, stack

chapter('rg-ingest')
K = Kit()

K.code('clean', r'''
# Clean text that came out of a PDF: drop repeated headers, join broken words, tidy spaces
import re
from collections import Counter

pages = [
    "ACME Help Centre | Page 3\nRefund policy\nRefunds for the XJ-4471 are paid with-\nin 7 days of the return.",
    "ACME Help Centre | Page 4\nMoney   goes back to the card\nyou paid with.",
]

lines_per_page = [p.split("\n") for p in pages]
first_lines = Counter(re.sub(r"\d+", "#", lines[0]) for lines in lines_per_page)
repeated = {pattern for pattern, n in first_lines.items() if n == len(pages)}
print("repeated header pattern:", repeated)

clean_pages = []
for lines in lines_per_page:
    kept = [l for l in lines if re.sub(r"\d+", "#", l) not in repeated]
    text = "\n".join(kept)
    text = re.sub(r"-\n(\w)", r"\1", text)      # join a word broken across lines
    text = re.sub(r"\s+", " ", text).strip()     # one space everywhere
    clean_pages.append(text)

for n, t in enumerate(clean_pages, start=3):
    print(f"page {n}: {t}")
''')

K.code('incremental', r'''
# Incremental ingestion: only re-embed files whose content hash changed
import hashlib

def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()[:12]

stored = {                       # what the index already holds: source -> hash
    "refunds.md": sha("Refunds are paid within 7 days."),
    "battery.md": sha("The battery lasts about two days."),
    "old-offer.md": sha("Free case with every phone."),
}
today = {                        # what the folder holds now
    "refunds.md": "Refunds are paid within 5 days.",
    "battery.md": "The battery lasts about two days.",
    "delivery.md": "Delivery takes 2 to 5 days.",
}

new = [s for s in today if s not in stored]
changed = [s for s in today if s in stored and stored[s] != sha(today[s])]
same = [s for s in today if s in stored and stored[s] == sha(today[s])]
gone = [s for s in stored if s not in today]

print("embed (new):     ", new)
print("re-embed (edit): ", changed)
print("skip (same):     ", same)
print("delete (gone):   ", gone)
''')

SECTIONS_TS = '''// Split a Markdown page into sections and keep the heading path as metadata
type Section = { source: string; path: string[]; text: string };

function sections(source: string, md: string): Section[] {
  const out: Section[] = [];
  const path: string[] = [];
  let buf: string[] = [];
  const flush = () => {
    const text = buf.join(" ").trim();
    if (text) out.push({ source, path: [...path], text });
    buf = [];
  };
  for (const line of md.split("\\n")) {
    const m = /^(#{1,3})\\s+(.*)$/.exec(line);
    if (m) { flush(); path.length = m[1].length - 1; path.push(m[2]); }
    else buf.push(line);
  }
  flush();
  return out;
}

const md = "# Help\\n## Refunds\\nPaid within 7 days.\\n## Battery\\nLasts about two days.\\n### Charging\\nStop at 80 percent.";
for (const s of sections("help.md", md)) console.log(s.path.join(" > "), "|", s.text);'''

DOCLING_PY = '''# uv add docling        (downloads layout and table models on first run)
from docling.document_converter import DocumentConverter

converter = DocumentConverter()
result = converter.convert("manuals/xj-4471.pdf")     # PDF, DOCX, PPTX, HTML and images
markdown = result.document.export_to_markdown()        # headings and tables kept as Markdown
open("xj-4471.md", "w").write(markdown)'''

UPSERT = '''INSERT INTO docs AS d (source, content_hash, body)
SELECT source, md5(body), body FROM incoming
ON CONFLICT (source) DO UPDATE
  SET content_hash = EXCLUDED.content_hash, body = EXCLUDED.body, version = d.version + 1
  WHERE d.content_hash <> EXCLUDED.content_hash
RETURNING source, version;
SELECT source, version, left(content_hash, 8) AS hash FROM docs ORDER BY source;'''

DOCS = '''
CREATE TABLE docs (source text PRIMARY KEY, content_hash text, body text, version int DEFAULT 1);
INSERT INTO docs (source, content_hash, body) VALUES
  ('refunds.md', md5('Refunds are paid within 7 days.'), 'Refunds are paid within 7 days.'),
  ('battery.md', md5('The battery lasts about two days.'), 'The battery lasts about two days.');
CREATE TABLE incoming (source text, body text);
INSERT INTO incoming VALUES ('refunds.md', 'Refunds are paid within 5 days.'), ('battery.md', 'The battery lasts about two days.'), ('delivery.md', 'Delivery takes 2 to 5 days.');
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'Garbage in, garbage out', f'''
<h3>Unpacking after moving house</h3>
<p>After moving house there are forty boxes in the living room. On some of them it says &ldquo;kitchen&rdquo;, on others it says nothing. In one there are plates mixed with old newspapers in which they were wrapped. If you simply push everything into the cupboards, newspaper included, you will find a crumpled page of sports news in your soup bowl every day for years.</p>
<p>So you unpack properly. You throw away the packing material, put each thing where it belongs, and write on the shelf what is in it. This takes a whole weekend. Afterwards you never think about it again.</p>
<p>The knowledge of a company also comes in boxes: PDF files, Word documents, slides, web pages, tickets, scanned letters. And in each box there is packing material. A PDF has the same header on every page. A web page has menus, cookie notices and advertising around the actual text. Ingestion is the unpacking. In the end you have clean text, and for each text a note of where it comes from.</p>
<h3>Why this step decides so much</h3>
<p>A faulty text goes through all the stages that follow. If a page number stands in the middle of a sentence, the sentence is torn apart. The chunk becomes strange, the vector of it becomes imprecise, the word search does not find the broken word, and in the end the language model quotes &ldquo;7 Page 14 days&rdquo;. No re-ranker and no expensive model can repair that.</p>
<p>People who have built several RAG systems nearly always say the same: most of the working time went into this step, and most of the improvement came from it. It is also the step that nobody shows in a demo.</p>
{wwh('Ingestion loads documents from their sources, extracts text and structure, cleans it, attaches metadata and keeps the index in step with the source.',
     'Every later step works on this text. A repeated footer or a broken word becomes a wrong chunk, a confusing embedding and a bad answer.',
     'Use a parser that fits the format, remove boilerplate, keep headings and tables, store source, title, page and a content hash, and re-ingest only what changed.')}
<h3>From the raw text to the clean document</h3>
<p>In the animation you see the text of a PDF as an extraction program delivers it. Watch what is wrong with it.</p>
{viz('rgingest')}
<p>There are three typical injuries. The header &ldquo;ACME Help Centre | Page N&rdquo; stands at the top of every page and belongs to none of the sentences. The word &ldquo;within&rdquo; was divided at the end of a line into &ldquo;with-&rdquo; and &ldquo;in&rdquo;. If a customer searches for &ldquo;within 7 days&rdquo;, the word search finds nothing, because this word no longer exists in the text. And there are several spaces in a row, left over from the layout.</p>
<p>After cleaning, a small note is added: the source, the title, and a hash of the text, 895b98ae. This is a fingerprint. If the same file comes again tomorrow and has the same fingerprint, then nothing has changed, and no work is necessary.</p>
''', kw=['ingestion', 'document loading', 'parsing', 'ETL', 'data preparation'])

K.lesson('formats', 'Reading every kind of file', f'''
<h3>Why a PDF is so stubborn</h3>
<p>A Word document knows what a paragraph is. A web page knows what a heading is. A PDF knows neither. It was invented so that a page looks the same on every printer. Inside, it only says: put the letter R at position 72, 700, the letter e at position 79, 700, and so on. It contains no words, no sentences and no order for reading.</p>
<p>A program that wants to get text out of it has to guess. Letters that are close together are probably a word. Lines with a small distance are probably a paragraph. With a simple page this works well. With two columns next to each other, simple programs read straight across both, and out comes a mixture of two articles. With a table the numbers are there, but nobody knows which column they belonged to.</p>
<p>A scanned page is harder still. It is a photograph. It contains no letters at all, only light and dark dots. Here a program first has to recognise the letters. This is called OCR, optical character recognition.</p>
<p>A simple test shows you which kind you have: open the PDF and try to mark a word with the mouse. If you can mark individual words, there is text in it. If only the whole page is marked, it is an image.</p>
<h3>The tools</h3>
{stack([
    ['pypdf', 'Pure Python PDF text extraction', 'Simple text PDFs, no extra installs'],
    ['PyMuPDF', 'Fast PDF text, images and positions', 'Speed, if the AGPL or a paid licence suits you'],
    ['Docling (IBM)', 'Layout and table models, exports Markdown or JSON', 'Reports, manuals, tables, multi column pages'],
    ['MarkItDown (Microsoft)', 'Converts Office files, PDF and HTML to Markdown', 'Mixed folders of everyday files'],
    ['Unstructured', 'Splits files into typed elements such as titles and tables', 'Many formats through one interface'],
    ['Apache Tika', 'Java server that reads over a thousand file types', 'Existing Java stacks'],
    ['Tesseract OCR', 'Turns images of text into text', 'Scans and photos']])}
<p>Do not take the most powerful tool for everything. For ordinary text PDFs, pypdf is enough and is finished in a fraction of a second. Tools with layout models, such as Docling, need seconds per page, and in return they recognise columns, headings and tables. For ten thousand pages this is a difference between minutes and a day.</p>
<p>A sensible way is to begin with the simple tool and to notice when it fails. If a page yields fewer than, say, 100 characters, then it is probably a scan and goes to OCR. If the text contains many short lines with numbers, then it is probably a table and goes to the layout model.</p>
<p>Pay attention to the licences too. PyMuPDF is under the AGPL. If you use it in a product that you do not publish as open source, you need a paid licence. Better clarify this before it is built in.</p>
{show('convert_with_docling.py', DOCLING_PY, {1: 'The first run downloads the layout models.', 5: 'One call for PDF, Office files, HTML or images.', 6: 'Markdown keeps headings and tables, which helps chunking later.'}, 'python')}
<p>The program shows how little code is needed. Docling reads the PDF and writes Markdown. This is a very suitable format for our purpose. Headings begin with <code>#</code>, tables are recognisable as such, and both people and language models can read it. The next chapter uses the headings for cutting.</p>
{note('Open ten converted files and read them before you index thousands. Most ingestion bugs are visible to the eye in minutes.', 'tip')}
<p>This advice is worth more than any tool. Open ten results and really read them. You will see things that you would never have looked for: the first letter of each chapter is missing, because it was printed as a decorative picture. The footnotes stand in the middle of the text. All the umlauts have become question marks. In half an hour you find more errors than in a week of measuring.</p>
''', kw=['PDF parsing', 'pypdf', 'PyMuPDF', 'Docling', 'MarkItDown', 'Unstructured', 'Apache Tika', 'OCR', 'Tesseract', 'HTML extraction'])

K.lesson('clean', 'Cleaning and structure', f'''
<h3>What goes and what stays</h3>
<p>When cleaning there are two opposite mistakes. If you clean too little, rubbish remains. If you clean too much, you throw out what helps to understand the text. So for each rule ask what might get lost through it.</p>
<p>What can go is everything that repeats itself on each page: headers, footers, page numbers, &ldquo;Confidential&rdquo;, copyright notices. On web pages it is menus, cookie notices, &ldquo;You might also like&rdquo;. Why does it disturb so much? Imagine a thousand chunks that all contain the sentence &ldquo;ACME Help Centre, customer service available around the clock&rdquo;. If somebody asks about the customer service, all thousand are a little similar.</p>
<p>What should stay is everything that gives order: headings, lists, tables, and also paragraph breaks.</p>
{run('clean')}
<p>The program shows how to find a header without knowing it beforehand. It takes the first line of each page and replaces the numbers by a sign. &ldquo;Page 3&rdquo; and &ldquo;Page 4&rdquo; then become the same. What occurs on all pages is a header and is removed.</p>
<p>After that it joins broken words with the rule: a hyphen at the end of a line, followed by a letter, is removed. From &ldquo;with-&rdquo; and &ldquo;in&rdquo; we get &ldquo;within&rdquo;. This rule has a weakness. &ldquo;XJ-&rdquo; at the end of a line and &ldquo;4471&rdquo; at the beginning of the next would remain, since a digit follows, and that is good. But &ldquo;long-&rdquo; and &ldquo;term&rdquo; would become &ldquo;longterm&rdquo;. There is no perfect rule. A dictionary could help: if the joined word exists, join it, otherwise keep the hyphen.</p>
<h3>The path of headings</h3>
<p>Imagine a slip of paper with the sentence: &ldquo;Paid within 7 days.&rdquo; It is lying alone on the table. What is paid? A bill, a salary, a refund? In the document it was clear, because &ldquo;Refunds&rdquo; was written above it.</p>
{ts('sections.ts', SECTIONS_TS, {2: 'Each section remembers its file and its heading path.', 14: 'A heading of level n trims the path to n - 1 entries, then adds itself.', 23: 'The heading path is printed before the text, like a breadcrumb.'})}
<p>The TypeScript program goes through a page and remembers the headings for each section. The result is not only &ldquo;Paid within 7 days&rdquo;, but &ldquo;Help > Refunds | Paid within 7 days&rdquo;. Such a path is like the signs in a department store: floor, department, shelf.</p>
<p>If you put this path in front of the text before you calculate the vector, you improve the search noticeably, and it costs nothing. The question &ldquo;how long do refunds take&rdquo; now finds this section, although the word refund does not appear in its text.</p>
{note('Tables flattened into one long line lose their meaning. Keep them as Markdown tables, or write one sentence per row, such as XJ-4471 battery: two days.', 'warn')}
<p>For tables there is a simple trick: write one sentence per row. From a row with XJ-4471, 2 days, 14,999 rupees, you get &ldquo;The XJ-4471 has a battery life of 2 days and costs 14,999 rupees.&rdquo; It is longer, but every sentence can stand on its own and be found on its own.</p>
<h3>Pictures, tables and the same thing five times</h3>
<p>Three kinds of content cause special trouble, and each has a tried and tested solution.</p>
<p>The first are pictures. In a manual there is a drawing with arrows, and beside it only the sentence &ldquo;Connect the cables as shown&rdquo;. Without the drawing this sentence is useless. For your search the drawing does not exist, because it contains no text. There are models that can describe pictures. Let such a model write two or three sentences for each important picture: &ldquo;Drawing of the back of the XJ-4471. The charging cable is plugged into the left socket, the headphones into the right one.&rdquo; This description is stored as text, together with a link to the picture. If it is found, you show the user the picture. Have a person check a sample of the descriptions, since a mix-up of left and right would be worse than no description.</p>
<p>The second are large tables. A price list with 400 rows and 12 columns does not fit into any chunk. If you cut it after every 30 rows, then from the second piece on the header is missing, and nobody knows what the numbers mean. So repeat the header row in every piece. Or write one sentence per row, as described above. And ask yourself whether this table does not rather belong in a database table. If people ask &ldquo;Which is the cheapest?&rdquo;, then it needs a calculation, and no text search can calculate.</p>
<p>The third are duplicates. In companies the same document exists as &ldquo;Policy&rdquo;, &ldquo;Policy final&rdquo;, &ldquo;Policy final 2&rdquo; and as an attachment to four e-mails. An exact fingerprint only recognises completely identical files. If one has a different date in the footer, it is a different file for the hash. For near duplicates you compare the content: divide each text into short overlapping groups of words, and look at what share of them two texts have in common. If it is over 90 percent, it is practically the same document. The method for doing this quickly with many texts is called MinHash.</p>
<p>What should you do with duplicates? Do not simply delete all but one. First decide which one is valid. In most cases it is the most recent one, or the one in the official folder. The others are left out of the index, and a note is kept of where they are. If you leave them in, then in the best case the same text fills three of your five places in the prompt. In the worst case the assistant quotes the version from 2019.</p>
''', kw=['cleaning', 'boilerplate removal', 'headers and footers', 'hyphenation', 'heading path', 'tables', 'Markdown'])

K.lesson('sync', 'Metadata and keeping in sync', f'''
<h3>A label on every box</h3>
<p>For each document note a few things that are not in the text itself. The source, so that the answer can say where it comes from. The title and the section. The date of the last change, so that you can prefer newer ones. Who may see it. And the fingerprint of the content.</p>
<p>These notes are called metadata. They cost hardly any space, and it is very laborious to add them later. If you are unsure whether you will need one, store it.</p>
<h3>Only what has changed</h3>
<p>A company has 50,000 documents. Every night perhaps 200 of them change. If you read in everything again every night and calculate all the vectors anew, this takes hours and costs money, and 49,800 of the results are the same as yesterday.</p>
<p>This is what the fingerprint is for. A hash function calculates a short sequence of characters from any text. The same text always gives the same sequence. If you change a single letter, a completely different one comes out. So you do not have to compare the long texts. You compare two short fingerprints.</p>
{run('incremental')}
<p>The program compares what is stored with what is in the folder today and sorts the files into four groups. <code>delivery.md</code> is new. <code>refunds.md</code> has a different fingerprint, because 7 days became 5. <code>battery.md</code> is the same and is skipped. And <code>old-offer.md</code> no longer exists.</p>
<p>The fourth group is forgotten most often. New files are noticed, since somebody is waiting for them. Deleted ones are not noticed by anyone. Half a year later the assistant still promises &ldquo;a free case with every phone&rdquo;, although the offer ended long ago. In the worst case this is a promise that your company has to keep.</p>
{pg('Upsert only changed documents', UPSERT, {1: 'Insert every incoming document with an md5 hash of its body.', 3: 'A source that already exists becomes an update instead.', 5: 'The WHERE clause skips the update when the hash is the same.', 6: 'RETURNING lists only rows that were inserted or changed, so only these need new embeddings.'}, setup_sql=DOCS)}
<p>In the database you do the same with an upsert. The condition at the end, <code>WHERE d.content_hash &lt;&gt; EXCLUDED.content_hash</code>, makes sure that only documents with a new fingerprint are changed. RETURNING then gives back exactly those that were inserted or changed: refunds.md with version 2 and delivery.md with version 1. For these two you have to calculate vectors. battery.md is not in the list.</p>
<p>One case is not covered by the fingerprint: you change the cleaning rules or the model. Then the documents are the same, but the results would be different. So also store a version number of your processing. If it goes up, everything is calculated again.</p>
<h3>The one that breaks</h3>
<p>Among 50,000 files there is always one that brings the program to a halt: password protected, damaged, 900 pages long, or with zero bytes. If your program stops there, all those after it are missing. So handle each file on its own, catch the error, write it into a list and go on. In the morning somebody looks at the list. A program that says &ldquo;49,997 read, 3 with errors, here are the names&rdquo; is far better than one that has silently left out half of them.</p>
{pglab('Which files need embedding', 'Using <code>incoming</code> and <code>docs</code>, return the <b>source</b> of every incoming file that is new or whose <code>md5(body)</code> differs from the stored <code>content_hash</code>. Order by source.',
       "SELECT source\nFROM incoming\nORDER BY source;",
       "SELECT i.source\nFROM incoming i\nLEFT JOIN docs d ON d.source = i.source\nWHERE d.source IS NULL OR d.content_hash <> md5(i.body)\nORDER BY i.source;",
       setup_sql=DOCS, hint='LEFT JOIN docs on source. Keep rows with no match or a different hash.')}
<p>In the exercise you find out which files need new vectors. There are two reasons for this: the file is not known yet, or its fingerprint is different.</p>
''', kw=['metadata', 'content hash', 'incremental ingestion', 'upsert', 'ON CONFLICT', 'md5', 'deletes', 'sync'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>The work that nobody sees</h3>
<p>A folder with ten text files is read in five minutes. This is fine for learning. The first real collection will teach you humility. There will be a PDF from 1998, a table spread over three pages and a presentation in which everything important is in a picture.</p>
<p>Professionals therefore treat reading in as a machine of its own. It runs at fixed times, counts how many documents it has handled, reports errors, and can be started again at any time without anything being stored twice.</p>
<p>Experts measure the quality of the extraction. They take 50 pages at random, copy the correct text by hand and compare it with what the program delivers. Only then do they know whether the new parser is better than the old one. It is tedious, and it often improves the answers more than a new language model does.</p>
{ladder(
    '<p>Read text files and store them with their names.</p>',
    '<p>Parse PDFs and HTML, remove boilerplate, keep headings.</p>',
    '<p>Hashes, upserts and deletes, run on a schedule, with access metadata.</p>',
    '<p>Layout models, tables, OCR, and measured extraction quality.</p>')}
<p>A wrong belief to finish with: modern models can cope with messy text, so cleaning is not necessary. A language model can indeed often understand a broken sentence. But it only gets the sentence if the search has found it. And the search is much less tolerant.</p>
{grow('Explain why ingestion quality limits RAG.', 'Build an incremental ingester for a folder.', 'Design ingestion for many sources with access rules.')}
{setup('Docling and MarkItDown', [('Install', '<code>uv add docling markitdown</code> in your lab project from the RAG lab chapter.'), ('Convert', 'Run Docling on one PDF and MarkItDown on one Word file, and compare the Markdown.'), ('Read', 'Open both outputs and look for broken tables, headers and lost headings.')])}
<h3>A folder that changes</h3>
<p>In the lab you build the machine in small. The most interesting part is the second run, after you have changed two files and deleted one. If exactly three are handled then, it works properly.</p>
{lab('Ingest a folder', 'Point the incremental program at a folder of 20 files of mixed types. Store source, title, hash and text in a PostgreSQL table. Edit two files and delete one, run again, and check that only those three are touched.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Ingestion makes clean texts with origins out of files. A PDF knows only letters at positions, and a scan does not even know letters, so choose the tool according to the format. Remove what repeats, repair broken words, and keep headings and tables. Put the path of headings in front of the text. A fingerprint shows what has changed, and what has disappeared must be deleted from the index as well. And always read some of the results yourself.</p>
{recap([
    'Ingestion turns files into <b>clean text plus metadata</b>. It sets the ceiling for everything after it.',
    'Pick parsers by format: <b>pypdf</b>, <b>PyMuPDF</b>, <b>Docling</b>, <b>MarkItDown</b>, <b>Unstructured</b>, <b>Tika</b>, and <b>OCR</b> for scans.',
    'Remove headers, footers and menus. Join broken words. Keep <b>headings and tables</b>.',
    'Store source, title, section, access and a <b>content hash</b>.',
    'Re-embed only <b>new or changed</b> files, and delete what is gone.'],
    'Building RAG systems 1.2: chunking strategies.')}
{files('Two tasks: remove a repeated header, and sort files into new, changed, same and gone.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Why does ingestion quality matter so much?', ['It is the slowest step', 'Every later step works on its text, so its mistakes flow into chunks, embeddings and answers', 'It sets the model', 'It does not'], 1, 'Garbage in.', 'Garbage out.')
K.quiz('e', 'A scanned page needs', ['Nothing', 'OCR to turn the image into text', 'A bigger model', 'HTML parsing'], 1, 'It is a picture.', 'For example Tesseract.')
K.quiz('e', 'What is a content hash used for?', ['Encryption', 'Spotting unchanged files so they are not embedded again', 'Ranking', 'Compression'], 1, 'Fingerprint.', 'Same hash, same text.')
K.quiz('e', 'A line repeated at the top of every page is probably', ['The answer', 'A header to remove', 'A table', 'A title to keep'], 1, 'Boilerplate.', 'Drop it.')
K.quiz('m', 'Why keep the heading path with each section?', ['Style', 'It tells search what the text is about and helps citations', 'It is required by PDF', 'Speed'], 1, 'Context.', 'Help, Refunds.')
K.quiz('m', 'PyMuPDF is licensed under', ['MIT', 'AGPL or a commercial licence', 'Public domain', 'GPL 2 only'], 1, 'Check before shipping.', 'Dual licensed.')
K.quiz('m', 'Docling is useful because it', ['Is a vector database', 'Uses layout and table models to keep structure when converting to Markdown', 'Trains embeddings', 'Runs OCR only'], 1, 'Layout.', 'From IBM.')
K.quiz('m', 'A file deleted from the source should', ['Stay in the index', 'Be deleted from the index too', 'Be re-embedded', 'Be hashed again'], 1, 'Stale answers.', 'Sync deletes.')
K.quiz('h', 'ON CONFLICT ... DO UPDATE ... WHERE hash differs does what with an unchanged file?', ['Updates it', 'Skips it, and RETURNING leaves it out', 'Errors', 'Deletes it'], 1, 'The WHERE blocks the update.', 'Only changed rows come back.')
K.quiz('h', 'A flattened table in a chunk is a problem because', ['It is long', 'The link between row and column is lost, so values lose their meaning', 'It has numbers', 'Tables are not text'], 1, 'Structure.', 'Keep Markdown tables.')
K.quiz('x', 'Interview: your RAG bot quotes a discount that ended last month. Likely cause and fix?', ['Model too small', 'Ingestion does not sync deletes or edits. Add hashed incremental runs that also remove documents gone from the source', 'Raise temperature', 'Add more chunks'], 1, 'Stale index.', 'Sync the source.')

K.calc('e', '1,000 files, 40 changed since yesterday. Files to embed with hashing?', '40', 'Only changed.', ['960 are the same.', '40 changed.', eq('40')], check=40)
K.calc('e', 'A PDF has 12 pages and a 1 line header on each. Header lines removed?', '12', 'One per page.', ['12 pages.', '1 each.', eq('12')], check=12)
K.calc('m', '2 million tokens of documents, embedding costs 0.02 dollars per million tokens. Full re-embed cost in dollars?', '0.04', 'Multiply.', ['2 &times; 0.02.', 'Dollars.', eq('0.04 dollars')], check=0.04)
K.calc('m', '5 percent of 10,000 files change each day. Files embedded per day with hashing?', '500', 'Percent of total.', ['10,000 &times; 0.05.', 'Only changes.', eq('500')], check=500)
K.calc('h', 'OCR at 2 seconds a page, 3,000 scanned pages, 4 workers. Minutes?', '25', 'Divide by workers.', ['6,000 seconds of work.', '1,500 seconds with 4 workers.', eq('25 minutes')], check=25)
K.calc('h', 'Full nightly re-embed takes 90 minutes. Hashing skips 95 percent of files. Minutes now?', '4.5', '5 percent remains.', ['90 &times; 0.05.', 'Assume time scales with files.', eq('4.5 minutes')], check=4.5)

K.assign('header', 'e', 'Remove a repeated header',
         '<p>Write <code>strip_header(pages)</code>. Each page is a string with lines separated by <code>\\n</code>. If every page has the same first line, remove it from every page. Return the list of pages.</p>',
         '''
def strip_header(pages):
    # your code here
    pass
''', [('strip_header(["H\\na", "H\\nb"])', ['a', 'b']), ('strip_header(["H\\na", "X\\nb"])', ['H\na', 'X\nb']), ('strip_header(["T\\nx\\ny"])', ['x\ny'])],
         '''
def strip_header(pages):
    firsts = {p.split("\\n")[0] for p in pages}
    if len(firsts) != 1:
        return pages
    return ["\\n".join(p.split("\\n")[1:]) for p in pages]
''', 'Collect the first lines in a set. One value means a shared header.', '<p>Real cleaners also mask page numbers before comparing.</p>')
K.assign('sync', 'm', 'Sort files for a sync',
         '<p>Write <code>plan(stored, today)</code>. Both are dicts of source to hash. Return a dict with keys <code>new</code>, <code>changed</code>, <code>gone</code>, each a sorted list of sources.</p>',
         '''
def plan(stored, today):
    # your code here
    pass
''', [('plan({"a": "1", "b": "2"}, {"a": "1", "b": "3", "c": "4"})', {'new': ['c'], 'changed': ['b'], 'gone': []}), ('plan({"a": "1"}, {})', {'new': [], 'changed': [], 'gone': ['a']})],
         '''
def plan(stored, today):
    return {
        "new": sorted(s for s in today if s not in stored),
        "changed": sorted(s for s in today if s in stored and stored[s] != today[s]),
        "gone": sorted(s for s in stored if s not in today),
    }
''', 'Three comprehensions over the two dicts.', '<p>Unchanged files are skipped, which is the whole point.</p>')

K.must('Ingestion first', 'Clean text plus metadata sets the ceiling for retrieval and answers.')
K.must('Parsers', 'pypdf, PyMuPDF (AGPL), Docling, MarkItDown, Unstructured, Tika, and OCR for scans.')
K.must('Clean', 'Drop headers, footers and menus. Join broken words. Keep headings and tables.')
K.must('Metadata', 'Source, title, section, updated time, access and a content hash on every document.')
K.must('Sync', 'Embed new and changed files only, and delete files gone from the source.')

T = K.topic(
    slug='rg-ingest', topic='rg-ingest', step=(1, 'From files to chunks', 'rg-b1', 'Load and clean documents, then split them into chunks that search well.', 'Building RAG systems'),
    title='Ingesting documents', short='Ingestion', badge='1.1', minutes=40,
    lead='How to turn PDFs, web pages, Office files and scans into clean text with metadata, which parser to use for each, and how to keep the index in sync with hashes and upserts.',
    desc='document ingestion, PDF parsing, pypdf, PyMuPDF, Docling, MarkItDown, Unstructured, Apache Tika, OCR, cleaning, boilerplate, metadata, content hash, incremental ingestion, upsert',
    summary='Parse, clean, keep metadata, and sync only what changed.',
    keywords=['ingestion', 'PDF parsing', 'Docling', 'metadata', 'incremental'],
    recap='<p>Clean, structured text with good metadata is the foundation every other RAG step stands on.</p>',
    added='2026-12-07')
