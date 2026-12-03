# RAG 1.3: chunking and document preparation. Checked against the LangChain text splitters documentation
# (RecursiveCharacterTextSplitter with chunk_size and chunk_overlap, separators paragraph, line, space), the
# sentence-transformers model card for all-MiniLM-L6-v2 (input longer than 256 word pieces is truncated), Anthropic's
# Contextual Retrieval post (September 2024: contextual embeddings plus contextual BM25 cut failed retrievals by 49%,
# and by 67% with reranking, using a short context written by Claude for each chunk with prompt caching), the
# LlamaIndex documentation (node parsers, small to big and parent document retrieval) and OpenAI's embedding pricing
# page (text-embedding-3-small at 0.02 dollars per million tokens).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from gakit import see, api, lab, setup, stack

chapter('ga-chunk')
K = Kit()

K.code('fixed', r'''
# Fixed size chunks with overlap, counted in words for simplicity (real systems count tokens)
text = ("Refunds are paid within 5 working days. To ask for a refund, open your order and press Return. "
        "Items must be unused and in the original box. Shoes and clothes can be returned within 30 days. "
        "Electronics can be returned within 7 days. Gift cards cannot be returned.")
words = text.split()

def chunk(words, size, overlap):
    step = size - overlap
    out = []
    for start in range(0, len(words), step):
        out.append(" ".join(words[start:start + size]))
        if start + size >= len(words):
            break
    return out

for i, c in enumerate(chunk(words, 15, 4), 1):
    print(i, c)
''')

K.code('recursive', r'''
# A small recursive splitter: try to cut at paragraphs, then lines, then sentences, then spaces
def split(text, limit, seps=("\n\n", "\n", ". ", " ")):
    if len(text) <= limit:
        return [text]
    sep = next((s for s in seps if s in text), None)
    if sep is None:
        return [text[i:i + limit] for i in range(0, len(text), limit)]
    parts, out, cur = text.split(sep), [], ""
    for p in parts:
        piece = p if not cur else cur + sep + p
        if len(piece) <= limit:
            cur = piece
        else:
            if cur:
                out.append(cur)
            cur = p if len(p) <= limit else ""
            if len(p) > limit:
                out += split(p, limit, seps[seps.index(sep) + 1:])
    if cur:
        out.append(cur)
    return out

doc = "Returns\nItems must be unused. Keep the box.\n\nRefunds\nRefunds take 5 days. Card refunds may take longer."
for c in split(doc, 40):
    print(repr(c))
''')

K.code('context', r'''
# Give each chunk its context: document title and heading path go in front before embedding
doc_title = "Acme Store Help Centre"
sections = [
    (["Returns", "Shoes and clothes"], "You can return them within 30 days."),
    (["Returns", "Electronics"], "You can return them within 7 days."),
]
for path, body in sections:
    enriched = f"{doc_title} > {' > '.join(path)}: {body}"
    print(enriched)
print("Without the heading, 'You can return them within 7 days' does not say what 'them' is.")
''')

SPLITTER = '''from langchain_text_splitters import RecursiveCharacterTextSplitter

text = open("handbook.txt", encoding="utf-8").read()
splitter = RecursiveCharacterTextSplitter(
    chunk_size=800,          # characters per chunk
    chunk_overlap=100,       # characters shared with the previous chunk
)
chunks = splitter.split_text(text)
print(len(chunks), "chunks")
print(chunks[0])'''

CONTEXTUAL = '''import anthropic

client = anthropic.Anthropic()
document = open("annual_report.txt", encoding="utf-8").read()

def situate(chunk):
    reply = client.messages.create(
        model="claude-haiku-5-5",
        max_tokens=150,
        system=[{"type": "text", "text": f"<document>\\n{document}\\n</document>",
                 "cache_control": {"type": "ephemeral"}}],      # the long document is cached
        messages=[{"role": "user", "content":
            f"Here is a chunk from the document:\\n<chunk>\\n{chunk}\\n</chunk>\\n"
            "Give a short context that places this chunk within the whole document, "
            "to improve search retrieval of the chunk. Answer only with the context."}],
    )
    return reply.content[0].text + "\\n\\n" + chunk     # embed and index this enriched text'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why we split documents into chunks', f'''
{talk('You cannot embed a whole 300 page manual as one vector. Embedding models have an input limit. For example, the small all-MiniLM-L6-v2 model cuts off text after 256 word pieces. Even if a model took a whole book, one vector cannot capture hundreds of separate topics, so search would match the book in general and nothing in particular. So we split documents into chunks of a few paragraphs, embed each one and retrieve only the pieces that match. Chunking looks like a boring step, but it quietly decides what retrieval can ever find. A fact cut in half, or a chunk without its heading, can make the right answer impossible to retrieve.')}
{wwh('Chunking splits documents into smaller pieces that are embedded, stored and retrieved one by one.',
     'Embedding models have input limits, one vector cannot hold many topics, and the prompt has room for only a few passages. Good chunks make the right fact easy to find.',
     'Pick a size and overlap, cut at natural boundaries such as headings and paragraphs, keep the heading and source with each chunk, and tune with an evaluation set.')}
{scene('notes for revision', '<p>Before an exam you do not copy the whole textbook onto one card. You make one card per topic, each with a heading. One giant card is useless, and cards cut mid sentence are confusing. Chunks are those revision cards.</p>')}
''', kw=['chunking', 'chunks', 'input limit', 'truncation', 'retrieval quality', 'document splitting'])

K.lesson('size', 'Size and overlap', f'''
{talk('Two numbers matter most. Chunk size is how long each piece is. Small chunks match questions sharply, but may lose the context around a fact. Large chunks carry more context, but their vector blends several ideas and they eat prompt space. Overlap repeats the end of one chunk at the start of the next, so a fact that sits on a boundary appears whole in at least one chunk. A common starting point is a few hundred tokens with an overlap of around 10 to 20 percent, but the right setting depends on your documents and questions, so measure it. In the animation, change size, overlap and the cutting mode and watch the chunks change.')}
{viz('gachunk')}
{run('fixed')}
{fx('Number of chunks with overlap', 'chunks &asymp; ceil((N &minus; size) / (size &minus; overlap)) + 1', 'N is the document length. Each new chunk starts size &minus; overlap after the last one.', key=True)}
{versus('Small or large chunks', ['', 'Small (about 100 to 200 tokens)', 'Large (about 800 to 1,500 tokens)'], [
    ['Match', 'Sharp, one idea per vector', 'Blurred across several ideas'],
    ['Context', 'May lose surrounding facts', 'Keeps surrounding facts'],
    ['Prompt room', 'Many chunks fit', 'Few chunks fit'],
    ['Good for', 'FAQs, short facts', 'Long explanations, legal text']],
    'Start in the middle, then test both directions on real questions.')}
''', kw=['chunk size', 'overlap', 'tokens', 'boundary', 'fixed size', 'trade off'])

K.lesson('strategies', 'Smarter cuts: recursive, structural and semantic', f'''
{talk('Cutting every 500 tokens ignores the document’s shape. Better splitters respect it. A recursive splitter first tries to cut at blank lines between paragraphs, then at line breaks, then at sentences, and only cuts inside a sentence as a last resort. This is how LangChain’s RecursiveCharacterTextSplitter works. Structure aware splitting goes further: split Markdown and HTML at headings, code at functions and classes, and slides at slide boundaries. Semantic chunking embeds each sentence and starts a new chunk where the meaning shifts, that is, where the similarity between neighbouring sentences drops. More clever splitters cost more time, so use them where they help.')}
{run('recursive')}
{api('split.py', SPLITTER, {1: 'pip install langchain-text-splitters', 5: 'Size here is in characters, not tokens.', 6: 'Overlap keeps facts on a boundary whole in one chunk.', 8: 'Cuts at paragraphs first, then lines, then spaces.'})}
{table(['Strategy', 'How it cuts', 'Best for'], [
    ['Fixed size', 'Every N tokens, with overlap', 'Plain text, quick start'],
    ['Recursive', 'Paragraphs, then lines, then sentences', 'Most prose'],
    ['Structure aware', 'Headings, sections, functions, slides', 'Docs, wikis, code, slide decks'],
    ['Semantic', 'Where sentence meaning shifts', 'Long text without headings'],
    ['Small to big', 'Search small chunks, return their parent section', 'Precise match with full context']])}
''', kw=['recursive splitter', 'RecursiveCharacterTextSplitter', 'LangChain', 'structure aware', 'Markdown headings', 'semantic chunking', 'small to big', 'parent document'])

K.lesson('context', 'Keep context with each chunk', f'''
{talk('A chunk that says “You can return them within 7 days” is useless on its own: return what? Always keep context with the chunk. The cheapest way is to prepend the document title and the heading path, such as “Help Centre, Returns, Electronics”. Store the source, page, date and access rights as metadata too, for filters and citations. In September 2024 Anthropic described contextual retrieval: a small model writes one or two sentences that place each chunk within its whole document, and that text is added before the chunk is embedded and indexed for keyword search. In their tests this cut failed retrievals by 49 percent, and by 67 percent when combined with reranking. Prompt caching keeps the cost low, because the same document is reused for every chunk.')}
{run('context')}
{api('contextual.py', CONTEXTUAL, {4: 'The whole document, sent once per chunk.', 10: 'cache_control caches the long document, so later chunks are cheap.', 13: 'Ask for a short situating context only.', 17: 'Embed and index the context plus the chunk.'})}
{fx('Contextual retrieval result (Anthropic, 2024)', 'failed retrievals &minus;49%, or &minus;67% with reranking', 'Measured as the top 20 retrieval failure rate across their test sets.')}
''', kw=['contextual retrieval', 'heading path', 'metadata', 'chunk context', 'prompt caching', 'Anthropic 2024'])

K.lesson('loaders', 'Getting clean text out of real files', f'''
{talk('Before chunking you must read the files, and real files are messy. PDFs store text by position on the page, so columns, headers, footers and page numbers get mixed in. Tables can come out as a jumble of numbers. Scanned pages need optical character recognition. Web pages carry menus and cookie banners. Loader libraries help: PyMuPDF and pypdf read PDF text, Unstructured and Docling detect titles, lists and tables, and Beautiful Soup cleans HTML. Always open a sample of the extracted text and read it. If it is garbled, no embedding model can fix it.')}
{table(['File type', 'Common problem', 'What helps'], [
    ['PDF', 'Columns mixed, headers repeated on every page', 'Layout aware loaders, strip headers and footers'],
    ['Scanned PDF or photo', 'No text at all', 'OCR such as Tesseract'],
    ['Tables', 'Rows lose their column names', 'Convert each row to “column: value” text, or keep tables as Markdown'],
    ['Web pages', 'Menus, ads, cookie text', 'Extract the main article, drop navigation'],
    ['Slides', 'Short phrases without context', 'Keep the deck and slide title with each slide']])}
{lab('Compare three chunkings', 'Take one long document you know. Make three chunkings: fixed 200 words, fixed 600 words, and by headings. Index each in a separate Chroma collection. Ask the same eight questions to all three and count how often the right passage is in the top 3. Write down which chunking won and why.')}
''', kw=['document loaders', 'PDF', 'OCR', 'tables', 'PyMuPDF', 'Unstructured', 'Docling', 'Beautiful Soup', 'data cleaning'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner splits text into pieces with a little overlap. A student uses recursive and structure aware splitters and keeps headings and sources with each chunk. A professional cleans real documents, handles tables and scans, and tunes size and overlap with an evaluation set. An expert uses semantic chunking, small to big retrieval and contextual retrieval, and re-chunks only what changed.')}
{ladder(
    '<p>Split long documents into short, overlapping pieces before embedding.</p>',
    '<p>Recursive and heading based splitting, size and overlap choices, title and heading path on every chunk.</p>',
    '<p>Clean loaders for PDFs, tables and scans, metadata for filters, and chunking settings chosen by measured recall.</p>',
    '<p>Semantic chunking, parent and child chunks, contextual retrieval with caching, and incremental re-chunking at scale.</p>')}
{grow('Split documents sensibly.', 'Keep context and structure with each chunk.', 'Tune chunking with measurements on real data.')}
''', kw=['beginner', 'expert', 'incremental indexing'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why</b>: input limits, one idea per vector, limited prompt room.',
    '<b>Size and overlap</b>: small is sharp, large keeps context. Overlap protects facts on boundaries. Tune with tests.',
    '<b>Strategies</b>: fixed, recursive, structure aware, semantic, small to big.',
    '<b>Context</b>: title and heading path, metadata, and contextual retrieval (&minus;49% failed retrievals, &minus;67% with reranking).',
    '<b>Loaders</b>: read the extracted text. Fix PDFs, tables, scans and web clutter first.'],
    'RAG 2.1: better retrieval with BM25, hybrid search, reranking and query rewriting.')}
{files('Two tasks: fixed size chunks with overlap and adding a heading path to chunks.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Why chunk documents?', ['To delete them', 'Embedding limits, sharper matching and limited prompt room', 'To encrypt them', 'For fun'], 1, 'Pieces.', 'One vector cannot hold a whole manual.')
K.quiz('e', 'What does overlap do?', ['Removes words', 'Repeats some words between neighbouring chunks so boundary facts stay whole', 'Doubles the model size', 'Sorts chunks'], 1, 'Shared edges.', 'A fact on a cut appears whole in one chunk.')
K.quiz('e', 'A recursive splitter first tries to cut at', ['Random places', 'Paragraph breaks', 'Every letter', 'Numbers'], 1, 'Biggest natural break.', 'Then lines, then sentences, then spaces.')
K.quiz('m', 'Very large chunks tend to', ['Match sharply', 'Blur several ideas into one vector and use more prompt space', 'Lower cost', 'Remove context'], 1, 'Blur.', 'Trade context for precision.')
K.quiz('m', 'A chunk says “They can be returned within 7 days”. Best fix?', ['Delete it', 'Prepend the title and heading path, such as Returns, Electronics', 'Make it longer randomly', 'Translate it'], 1, 'Context.', 'The heading tells what “they” is.')
K.quiz('m', 'Semantic chunking starts a new chunk when', ['A fixed count is reached', 'Similarity between neighbouring sentences drops', 'A comma appears', 'The page ends'], 1, 'Meaning shift.', 'It follows the topic, not the length.')
K.quiz('m', 'Small to big retrieval', ['Searches large chunks only', 'Searches small chunks and returns their parent section', 'Uses no embeddings', 'Deletes small chunks'], 1, 'Two levels.', 'Sharp match, full context.')
K.quiz('h', 'Contextual retrieval adds what to each chunk before indexing?', ['Random words', 'A short model written context that places it in the whole document', 'Its page number only', 'Its embedding twice'], 1, 'Situating text.', 'Anthropic, September 2024.')
K.quiz('h', 'Anthropic reported contextual retrieval with reranking cut failed retrievals by about', ['5%', '67%', '100%', '20%'], 1, 'Big drop.', '49% without reranking, 67% with it.')
K.quiz('h', 'A PDF table comes out as a jumble of numbers. Sensible fix?', ['Ignore tables', 'Turn each row into “column: value” text or keep the table as Markdown', 'Use bigger chunks', 'Raise temperature'], 1, 'Keep column names.', 'Numbers without labels cannot be matched.')
K.quiz('x', 'Interview: recall is poor on a legal corpus with long numbered sections. What chunking do you try?', ['Fixed 50 word chunks', 'Section aware chunks with the section number and heading path, small to big retrieval, measured on a labelled set', 'One chunk per file', 'No chunking'], 1, 'Structure and context.', 'Use the document’s own structure and measure.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A 3,000 word document is cut into 300 word chunks with no overlap. How many chunks?', '10', 'Divide.', ['3,000 / 300.', 'No overlap, so no extra chunks.', eq('10 chunks')], check=10)
K.calc('e', 'Chunk size 500 tokens, overlap 100. How far apart do chunks start?', '400', 'Size minus overlap.', ['Each chunk shares 100 tokens with the last.', '500 &minus; 100.', eq('400 tokens')], check=400)
K.calc('m', 'A 10,000 token document, size 500, overlap 100. How many chunks?', '25', 'ceil((N &minus; size) / step) + 1.', ['Step = 400.', '(10,000 &minus; 500) / 400 = 23.75, round up to 24.', eq('24 + 1 = 25 chunks')], check=25)
K.calc('m', 'Those 25 chunks of 500 tokens are stored. How many tokens in total, and how many percent more than the 10,000 token document? Give the percent.', '25', 'Total stored over original.', ['Stored: 25 &times; 500 = 12,500 tokens.', '12,500 / 10,000 = 1.25.', eq('25% more')], check=25)
K.calc('h', 'Embedding 40 million tokens at 0.02 dollars per million. Cost in dollars?', '0.8', 'Tokens in millions times price.', ['40 million tokens.', '40 &times; 0.02.', eq('0.80 dollars')], check=0.8)
K.calc('h', 'Retrieval failure rate was 5.7%. Contextual retrieval cuts failures by 49%. New failure rate in percent? Give 2 decimals.', '2.91', 'Multiply by 0.51.', ['Remaining share: 1 &minus; 0.49 = 0.51.', '5.7 &times; 0.51 = 2.907.', eq('about 2.91%')], check=2.91)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('windows', 'e', 'Fixed size chunks with overlap',
         '<p>Write <code>windows(words, size, overlap)</code>. words is a list of strings. Return a list of chunks (each a list of words). Chunk i starts at i &times; (size &minus; overlap). Stop after the first chunk that reaches the end. An empty list gives [].</p>',
         '''
def windows(words, size, overlap):
    # your code here
    pass
''', [('windows(list("abcdefg"), 3, 1)', [['a', 'b', 'c'], ['c', 'd', 'e'], ['e', 'f', 'g']]), ('windows(list("abcde"), 2, 0)', [['a', 'b'], ['c', 'd'], ['e']]), ('windows([], 3, 1)', []), ('windows(list("ab"), 5, 2)', [['a', 'b']])],
         '''
def windows(words, size, overlap):
    out, step = [], size - overlap
    for start in range(0, len(words), step):
        out.append(words[start:start + size])
        if start + size >= len(words):
            break
    return out
''', 'range with a step of size minus overlap, and break once a chunk reaches the end.', '<p>This is the simplest chunker, and a good baseline.</p>')
K.assign('headed', 'm', 'Add heading paths',
         '<p>Write <code>with_headings(lines)</code>. lines is a list of strings from a Markdown file. A line starting with "# " sets the level 1 heading (and clears level 2). A line starting with "## " sets the level 2 heading. Any other non empty line becomes a chunk "H1 > H2: text", or "H1: text" when there is no level 2 heading, or just "text" when there is no heading. Return the list of chunks.</p>',
         '''
def with_headings(lines):
    # your code here
    pass
''', [('with_headings(["# Returns", "Keep the box.", "## Electronics", "7 days."])', ['Returns: Keep the box.', 'Returns > Electronics: 7 days.']), ('with_headings(["Hello", "", "# A", "## B", "x", "# C", "y"])', ['Hello', 'A > B: x', 'C: y'])],
         '''
def with_headings(lines):
    h1 = h2 = None
    out = []
    for line in lines:
        if line.startswith("# "):
            h1, h2 = line[2:].strip(), None
        elif line.startswith("## "):
            h2 = line[3:].strip()
        elif line.strip():
            path = " > ".join(h for h in (h1, h2) if h)
            out.append(f"{path}: {line.strip()}" if path else line.strip())
    return out
''', 'Track the current level 1 and level 2 headings as you walk the lines.', '<p>Heading paths are the cheapest context you can give a chunk.</p>')

K.must('Why chunk', 'Embedding input limits (MiniLM truncates after 256 word pieces), one idea per vector, limited prompt room.')
K.must('Size and overlap', 'Small = sharp, large = context. Overlap keeps boundary facts whole. chunks &asymp; ceil((N &minus; size)/(size &minus; overlap)) + 1. Tune on real questions.')
K.must('Strategies', 'Fixed, recursive (paragraph, line, sentence, space), structure aware (headings, functions), semantic (meaning shift), small to big.')
K.must('Context', 'Title and heading path on every chunk, metadata for filters. Contextual retrieval: &minus;49% failed retrievals, &minus;67% with reranking (Anthropic 2024).')
K.must('Loaders', 'Read extracted text first. PDFs mix columns and footers, tables lose labels, scans need OCR, web pages carry menus.')

T = K.topic(
    slug='ga-chunk', topic='ga-chunk', step=(1, 'Search by meaning', 'ga-r1', 'Vector databases, the RAG pipeline from question to cited answer, and how to chunk documents.', 'Retrieval augmented generation'),
    title='Chunking: preparing documents for retrieval', short='Chunking', badge='1.3', minutes=45,
    lead='Why documents are split, size and overlap you can play with, recursive, structure aware and semantic splitting, keeping context with every chunk including contextual retrieval, and getting clean text out of real files.',
    desc='chunking, chunk size, overlap, recursive splitter, RecursiveCharacterTextSplitter, LangChain, structure aware, semantic chunking, small to big, parent document, heading path, metadata, contextual retrieval, document loaders, PDF, OCR, tables',
    summary='Chunk size and overlap, recursive, structural and semantic splitting, contextual retrieval and cleaning real files.',
    keywords=['chunking', 'chunk overlap', 'recursive splitter', 'contextual retrieval', 'semantic chunking'],
    recap='<p>Cut at natural boundaries, overlap a little, keep the heading and source with every chunk, and choose settings by measuring retrieval.</p>',
    added='2026-12-02')
