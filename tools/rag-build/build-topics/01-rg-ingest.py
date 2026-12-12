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
{talk('Before anything can be searched it has to be read. Company knowledge lives in PDFs, Word files, slide decks, web pages, wikis, tickets and scanned forms. Each format hides text in its own way. A PDF stores letters at positions on a page, so headers, page numbers and words broken across lines come out mixed with the real text. A web page wraps the useful words in menus and scripts. Ingestion is the job of turning all of that into clean text with a note of where it came from. Teams that build RAG often say most of their time went here, not into the model.')}
{wwh('Ingestion loads documents from their sources, extracts text and structure, cleans it, attaches metadata and keeps the index in step with the source.',
     'Every later step works on this text. A repeated footer or a broken word becomes a wrong chunk, a confusing embedding and a bad answer.',
     'Use a parser that fits the format, remove boilerplate, keep headings and tables, store source, title, page and a content hash, and re-ingest only what changed.')}
{viz('rgingest')}
''', kw=['ingestion', 'document loading', 'parsing', 'ETL', 'data preparation'])

K.lesson('formats', 'Reading every kind of file', f'''
{talk('Pick the parser by format. Plain text and Markdown need nothing. HTML needs the main content pulled out of the page furniture. PDFs are the hard case. A text based PDF can be read with pypdf, which is pure Python, or PyMuPDF, which is fast but licensed under the AGPL unless you buy a commercial licence. When layout matters, with columns and tables, newer tools such as IBM’s Docling run layout models and write Markdown that keeps headings and tables. Microsoft’s MarkItDown converts many Office formats to Markdown. A scanned page is only a picture, so it needs OCR, such as Tesseract, before any text exists.')}
{stack([
    ['pypdf', 'Pure Python PDF text extraction', 'Simple text PDFs, no extra installs'],
    ['PyMuPDF', 'Fast PDF text, images and positions', 'Speed, if the AGPL or a paid licence suits you'],
    ['Docling (IBM)', 'Layout and table models, exports Markdown or JSON', 'Reports, manuals, tables, multi column pages'],
    ['MarkItDown (Microsoft)', 'Converts Office files, PDF and HTML to Markdown', 'Mixed folders of everyday files'],
    ['Unstructured', 'Splits files into typed elements such as titles and tables', 'Many formats through one interface'],
    ['Apache Tika', 'Java server that reads over a thousand file types', 'Existing Java stacks'],
    ['Tesseract OCR', 'Turns images of text into text', 'Scans and photos']])}
{show('convert_with_docling.py', DOCLING_PY, {1: 'The first run downloads the layout models.', 5: 'One call for PDF, Office files, HTML or images.', 6: 'Markdown keeps headings and tables, which helps chunking later.'}, 'python')}
{note('Open ten converted files and read them before you index thousands. Most ingestion bugs are visible to the eye in minutes.', 'tip')}
''', kw=['PDF parsing', 'pypdf', 'PyMuPDF', 'Docling', 'MarkItDown', 'Unstructured', 'Apache Tika', 'OCR', 'Tesseract', 'HTML extraction'])

K.lesson('clean', 'Cleaning and structure', f'''
{talk('Cleaning removes what repeats and repairs what broke. A line that appears at the top of every page is a header, so drop it. A word cut with a hyphen at the end of a line should be joined again. Odd spacing becomes one space. At the same time keep the structure that carries meaning: headings, lists and tables. A heading such as Refunds tells search what the next paragraph is about. Keeping the heading path, like Help, Refunds, with each section is one of the cheapest ways to improve retrieval.')}
{run('clean')}
{ts('sections.ts', SECTIONS_TS, {2: 'Each section remembers its file and its heading path.', 14: 'A heading of level n trims the path to n - 1 entries, then adds itself.', 23: 'The heading path is printed before the text, like a breadcrumb.'})}
{note('Tables flattened into one long line lose their meaning. Keep them as Markdown tables, or write one sentence per row, such as XJ-4471 battery: two days.', 'warn')}
''', kw=['cleaning', 'boilerplate removal', 'headers and footers', 'hyphenation', 'heading path', 'tables', 'Markdown'])

K.lesson('sync', 'Metadata and keeping in sync', f'''
{talk('Every document should carry metadata: where it came from, its title, the page or section, when it changed, who may see it, and a hash of its content. The source lets the answer cite it. The access field is used for filtering, which the security chapter covers. The hash is a short fingerprint of the text. If the fingerprint is the same as last time, the file did not change and there is no need to embed it again, which saves time and money. Files that disappear from the source must be deleted from the index too, or the bot keeps quoting an old offer.')}
{run('incremental')}
{pg('Upsert only changed documents', UPSERT, {1: 'Insert every incoming document with an md5 hash of its body.', 3: 'A source that already exists becomes an update instead.', 5: 'The WHERE clause skips the update when the hash is the same.', 6: 'RETURNING lists only rows that were inserted or changed, so only these need new embeddings.'}, setup_sql=DOCS)}
{pglab('Which files need embedding', 'Using <code>incoming</code> and <code>docs</code>, return the <b>source</b> of every incoming file that is new or whose <code>md5(body)</code> differs from the stored <code>content_hash</code>. Order by source.',
       "SELECT source\nFROM incoming\nORDER BY source;",
       "SELECT i.source\nFROM incoming i\nLEFT JOIN docs d ON d.source = i.source\nWHERE d.source IS NULL OR d.content_hash <> md5(i.body)\nORDER BY i.source;",
       setup_sql=DOCS, hint='LEFT JOIN docs on source. Keep rows with no match or a different hash.')}
''', kw=['metadata', 'content hash', 'incremental ingestion', 'upsert', 'ON CONFLICT', 'md5', 'deletes', 'sync'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Beginners load a folder of text files. Intermediate learners parse PDFs and web pages, clean them and keep metadata. Professionals run incremental, hashed ingestion on a schedule with deletes. Experts handle layout heavy documents, tables and scans with layout models and OCR, and check extraction quality with samples.')}
{ladder(
    '<p>Read text files and store them with their names.</p>',
    '<p>Parse PDFs and HTML, remove boilerplate, keep headings.</p>',
    '<p>Hashes, upserts and deletes, run on a schedule, with access metadata.</p>',
    '<p>Layout models, tables, OCR, and measured extraction quality.</p>')}
{grow('Explain why ingestion quality limits RAG.', 'Build an incremental ingester for a folder.', 'Design ingestion for many sources with access rules.')}
{setup('Docling and MarkItDown', [('Install', '<code>uv add docling markitdown</code> in your lab project from the RAG lab chapter.'), ('Convert', 'Run Docling on one PDF and MarkItDown on one Word file, and compare the Markdown.'), ('Read', 'Open both outputs and look for broken tables, headers and lost headings.')])}
{lab('Ingest a folder', 'Point the incremental program at a folder of 20 files of mixed types. Store source, title, hash and text in a PostgreSQL table. Edit two files and delete one, run again, and check that only those three are touched.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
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
