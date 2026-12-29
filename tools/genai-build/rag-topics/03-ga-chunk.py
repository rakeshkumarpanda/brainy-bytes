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
        max_tokens=150, thinking={"type": "disabled"},   # a short note needs no thinking
        system=[{"type": "text", "text": f"<document>\\n{document}\\n</document>",
                 "cache_control": {"type": "ephemeral"}}],      # the long document is cached
        messages=[{"role": "user", "content":
            f"Here is a chunk from the document:\\n<chunk>\\n{chunk}\\n</chunk>\\n"
            "Give a short context that places this chunk within the whole document, "
            "to improve search retrieval of the chunk. Answer only with the context."}],
    )
    return next(b.text for b in reply.content if b.type == "text") + "\\n\\n" + chunk     # embed and index this enriched text'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why we split documents into chunks', f'''
<h3>Cutting up the newspaper</h3>
<p>A grandmother collects articles. If she put whole newspapers in the cupboard, then &ldquo;the thing about the tomatoes&rdquo; would be somewhere in 400 of them. If she cut out every single sentence, she would have a box of slips on one of which it says, &ldquo;Then water them well.&rdquo; Water what? So she cuts out the article. With the headline. And writes the date on it in pencil.</p>
<p>Pieces that are too large cannot be found. Pieces that are too small cannot be understood. This is all there is to this chapter. The pieces are called chunks.</p>
{wwh('Chunking splits documents into smaller pieces that are embedded, stored and retrieved one by one.',
     'Embedding models have input limits, one vector cannot hold many topics, and the prompt has room for only a few passages. Good chunks make the right fact easy to find.',
     'Pick a size and overlap, cut at natural boundaries such as headings and paragraphs, keep the heading and source with each chunk, and tune with an evaluation set.')}
{scene('notes for revision', '<p>Before an exam you do not copy the whole textbook onto one card. You make one card per topic, each with a heading. One giant card is useless, and cards cut mid sentence are confusing. Chunks are those revision cards.</p>')}
<h3>Why a whole book has no address</h3>
<p>An embedding is one point on a map. Put a cookery book on it as a whole. Soups, cakes, how to sharpen knives. The one point then lies somewhere in the middle of &ldquo;food&rdquo;. Somebody asks how long a hard-boiled egg takes. The book lies fairly close, together with 300 other cookery books. If you cut it into pieces, then the piece &ldquo;Eggs&rdquo; lies precisely there where the question lies.</p>
<p>There is a second, quite mechanical reason. Embedding models read only up to a certain length. The well-known small one reads 256 pieces of words, about 180 words. What comes after that it silently throws away. No error, no warning. If you give it a page with 600 words, then two thirds of it do not exist for the search. Many people find this out after three months.</p>
<h3>The quiet decision</h3>
<p>Nobody likes to talk about cutting. It is in the second line of the example code, with a number that somebody has copied from somewhere. And yet it decides what can ever be found. If the sentence &ldquo;Electronics can be returned within&rdquo; is at the end of one piece and &ldquo;7 days&rdquo; at the beginning of the next, then there is no piece in the whole cupboard that contains the answer. No model in the world can mend this afterwards.</p>
<h3>The same question with three ways of cutting</h3>
<p>A handbook for a coffee machine, 40 pages. The question is, &ldquo;Why is the red light flashing?&rdquo;</p>
<p>Cut into whole chapters: &ldquo;Troubleshooting&rdquo; is found, six pages. The answer is in there, together with 30 other faults. The model has to look for it, and you pay for six pages each time.</p>
<p>Cut into single sentences: &ldquo;If it flashes, fill the tank.&rdquo; is found. Which light? The model says, &ldquo;Fill the tank&rdquo;, and it was the light for the descaling.</p>
<p>Cut into sections with the heading: &ldquo;Troubleshooting > Red light: flashes slowly when the water tank is empty, quickly when the machine has to be descaled.&rdquo; One piece, four lines, everything is in it. The model asks, &ldquo;Is it flashing slowly or quickly?&rdquo; This is the answer that you would like to have from a good shop assistant.</p>
<p>The model was the same all three times. So was the question.</p>
''', kw=['chunking', 'chunks', 'input limit', 'truncation', 'retrieval quality', 'document splitting'])

K.lesson('size', 'Size and overlap', f'''
<h3>Slices of bread</h3>
<p>If you cut the bread too thin, the cheese falls through. Too thick, and it does not fit in the toaster. And if there is a nut precisely where you are cutting, you have half a nut in each slice.</p>
<p>Two numbers: how thick, and how much the slices overlap. With bread there is no overlap, with texts there is. The last sentences of one piece are repeated at the beginning of the next. So whatever lies on the cut is whole at least once.</p>
{viz('gachunk')}
<h3>The animation</h3>
<p>69 words about how plants make food. Pieces of 20 words, with 5 repeated. Each new one begins 15 words later. Out come five pieces, the last one with only 9 words.</p>
<p>Read the first one to the end: &ldquo;... Roots pull water up&rdquo;. From where to where? It is cut off. The second begins with &ldquo;chlorophyll. Roots pull water up from the soil.&rdquo; There the sentence is whole. This is what the overlap is for.</p>
<p>The price is in the last step. 69 words have become 89. You store 29% more, and you pay for it.</p>
<p>Then set it to whole sentences. No sentence is cut any more. The pieces now have different lengths, and that does no harm at all.</p>
{fx('Number of chunks with overlap', 'chunks &asymp; ceil((N &minus; size) / (size &minus; overlap)) + 1', 'N is the document length. Each new chunk starts size &minus; overlap after the last one.', key=True)}
<h3>Checking the formula</h3>
<p>69 words, 20 long, 5 shared. (69 − 20) ÷ (20 − 5) = 49 ÷ 15 = 3.27. Rounded up 4. Plus 1: five. It is right.</p>
<p>If you make the overlap nearly as large as the piece, 19 for instance, then each piece begins only one word later. 50 pieces for 69 words. It happens by mistake more often than you would think.</p>
{run('fixed')}
<h3>A shop&rsquo;s rules, cut blindly</h3>
<p>Fifteen words a piece, four shared. Look at pieces 3 and 4. &ldquo;Electronics&rdquo; is the last word of number 3, and what applies to electronics is in number 4. Here the overlap saves it: number 4 begins with &ldquo;within 30 days. Electronics can be returned within 7 days&rdquo;.</p>
<p>But look at the beginning of number 4 once more. &ldquo;within 30 days. Electronics&rdquo;. A hasty reader could think that electronics have 30 days. Models are sometimes hasty readers. A cut at the end of the sentence would have prevented this.</p>
{versus('Small or large chunks', ['', 'Small (about 100 to 200 tokens)', 'Large (about 800 to 1,500 tokens)'], [
    ['Match', 'Sharp, one idea per vector', 'Blurred across several ideas'],
    ['Context', 'May lose surrounding facts', 'Keeps surrounding facts'],
    ['Prompt room', 'Many chunks fit', 'Few chunks fit'],
    ['Good for', 'FAQs, short facts', 'Long explanations, legal text']],
    'Start in the middle, then test both directions on real questions.')}
<h3>A sensible beginning</h3>
<p>For ordinary texts: 300 to 500 tokens, so a longish paragraph or two, with about a tenth of overlap. Then test in both directions. For frequently asked questions one question with its answer is one piece, however long it is. For contracts a whole paragraph, even if it is long, since half a paragraph can mean the opposite.</p>
<h3>What a change costs</h3>
<p>If you change the size, everything has to be done again. All the documents have to be cut again, turned into numbers again and stored again. With 10,000 pages this is an hour and a few cents. With ten million it is a week.</p>
<p>So do your trials with a small part. Take 200 pages from which your test questions come. Try three sizes on them, on one afternoon. Only then let it loose on everything. And write down next to each piece with which settings it was made. One day half of the cupboard will be cut in the old way and half in the new one, and then you will be glad about this line.</p>
''', kw=['chunk size', 'overlap', 'tokens', 'boundary', 'fixed size', 'trade off'])

K.lesson('strategies', 'Smarter cuts: recursive, structural and semantic', f'''
<h3>Breaking a bar of chocolate</h3>
<p>A bar of chocolate has grooves. If you break it there, it is easy, and the pieces are clean. If you break it across, there are crumbs. Texts have grooves too. The largest are the headings. Then paragraphs. Then ends of sentences. Then the gaps between words.</p>
<p>A clever cutter first tries the large groove. If the piece is still too large, the next smaller one. Only in an emergency across.</p>
{run('recursive')}
<h3>The result</h3>
<p>&ldquo;Returns&rdquo; is a piece of its own, &ldquo;Items must be unused. Keep the box.&rdquo; another one, then &ldquo;Refunds&rdquo;, and so on. No sentence has been cut through. This is nicer than before.</p>
<p>But there is a flaw, and it is worth noticing. &ldquo;Returns&rdquo; stands all on its own. A heading without a text is worth nothing, and the text without its heading is worth less. Good cutters therefore put headings together with what comes underneath. You will see this in the next lesson.</p>
{api('split.py', SPLITTER, {1: 'pip install langchain-text-splitters', 5: 'Size here is in characters, not tokens.', 6: 'Overlap keeps facts on a boundary whole in one chunk.', 8: 'Cuts at paragraphs first, then lines, then spaces.'})}
<h3>The ready-made one</h3>
<p>You do not have to write it yourself. Note one line: the size here is in characters, not in tokens. 1,000 characters are about 250 tokens. Whoever mixes this up gets pieces that are four times too small and wonders why the assistant has become so forgetful.</p>
{table(['Strategy', 'How it cuts', 'Best for'], [
    ['Fixed size', 'Every N tokens, with overlap', 'Plain text, quick start'],
    ['Recursive', 'Paragraphs, then lines, then sentences', 'Most prose'],
    ['Structure aware', 'Headings, sections, functions, slides', 'Docs, wikis, code, slide decks'],
    ['Semantic', 'Where sentence meaning shifts', 'Long text without headings'],
    ['Small to big', 'Search small chunks, return their parent section', 'Precise match with full context']])}
<h3>The other kinds</h3>
<p>By structure: for a wiki, cut at the headings. For program code at the functions, never in the middle of one. For slides, one slide is one piece.</p>
<p>By meaning: each sentence is turned into numbers, and where two neighbours suddenly become very different, there is a cut. It sounds best. It costs the most, and in many tests it was only a little better than cutting by paragraphs. So try it last and not first.</p>
<p>Small to big: this is a really good idea. One searches with small pieces, because they are sharp. But one hands the model the whole section in which the small piece stands. Like in a library, where you search for a sentence and then get the book opened at the right page.</p>
''', kw=['recursive splitter', 'RecursiveCharacterTextSplitter', 'LangChain', 'structure aware', 'Markdown headings', 'semantic chunking', 'small to big', 'parent document'])

K.lesson('context', 'Keep context with each chunk', f'''
<h3>The slip of paper in the coat pocket</h3>
<p>In your winter coat you find a slip of paper in your own handwriting. &ldquo;Tuesday, 4 o&rsquo;clock, do not forget the blue one!!&rdquo; When you wrote it, everything was clear. Now you have no idea. Which Tuesday? Where? The blue what?</p>
<p>Every piece that has been cut out of a document is such a slip of paper. In the document it was clear. &ldquo;You can return them within 7 days.&rdquo; Above it stood the heading &ldquo;Electronics&rdquo;, and above that &ldquo;Returns&rdquo;. The scissors have cut both off.</p>
{run('context')}
<h3>Writing the address on it</h3>
<p>The program puts the way there in front: &ldquo;Acme Store Help Centre > Returns > Electronics: You can return them within 7 days.&rdquo; Now the piece can stand on its own, and it will be found as well when somebody asks about a &ldquo;laptop&rdquo;, since electronics is in it.</p>
<p>It costs ten words per piece and is probably the best thing that you can do in an afternoon.</p>
{api('contextual.py', CONTEXTUAL, {4: 'The whole document, sent once per chunk.', 10: 'cache_control caches the long document, so later chunks are cheap.', 13: 'Ask for a short situating context only.', 17: 'Embed and index the context plus the chunk.'})}
<h3>Having the address written</h3>
<p>Not every document has good headings. In September 2024 Anthropic described a method for this. A small, cheap model gets the whole document and one piece of it, and is asked, &ldquo;Write in one or two sentences where this belongs.&rdquo; Out of &ldquo;Turnover rose by 3%&rdquo; comes, &ldquo;This is from the report of the Acme company for the second quarter of 2023, section Europe. Turnover rose by 3%.&rdquo;</p>
<p>In the program the document is marked so that it stays lying ready. It is the same for each of the pieces, so one pays the full price only once. In the line below, the thinking is switched off. For two sentences nobody has to ponder for long, and with a limit of 150 there would be no room for it.</p>
{fx('Contextual retrieval result (Anthropic, 2024)', 'failed retrievals &minus;49%, or &minus;67% with reranking', 'Measured as the top 20 retrieval failure rate across their test sets.')}
<h3>Half as many misses</h3>
<p>In their tests the searches that failed became 49% fewer. Together with a careful sorting afterwards 67%. In absolute numbers: from 5.7 out of 100 to 1.9.</p>
<p>This is more than most people get from a new, more expensive model. A piece of paper with an address on it.</p>
<h3>What else belongs on the label</h3>
<p>Besides the text there are things that nobody reads aloud, but that help with searching. They are called metadata.</p>
<p>The source and the page, so that somebody can look it up. The date, so that the newer one wins. The language. The product, so that whoever asks about the K200 gets nothing about the K300. Who may read it. And a number for the document, so that you can find all of its pieces again when it is replaced. If this number is missing, then with every new version the old pieces stay lying in the cupboard, and after a year you have the holiday rules in there five times.</p>
<p>It is like with jars in the cellar. The jam does not get any better because there is a label on it. But without one you will be opening twelve of them.</p>
''', kw=['contextual retrieval', 'heading path', 'metadata', 'chunk context', 'prompt caching', 'Anthropic 2024'])

K.lesson('loaders', 'Getting clean text out of real files', f'''
<h3>The jigsaw puzzle from the attic</h3>
<p>You find a puzzle in the attic. In the box there are also pieces from two other puzzles, a dead moth, and an old bus ticket. Before you begin to build, you tip everything out and sort it. Nobody enjoys it. But if you do not do it, you will be looking for a piece of sky that has never been there.</p>
<p>Real files are this box.</p>
{table(['File type', 'Common problem', 'What helps'], [
    ['PDF', 'Columns mixed, headers repeated on every page', 'Layout aware loaders, strip headers and footers'],
    ['Scanned PDF or photo', 'No text at all', 'OCR such as Tesseract'],
    ['Tables', 'Rows lose their column names', 'Convert each row to “column: value” text, or keep tables as Markdown'],
    ['Web pages', 'Menus, ads, cookie text', 'Extract the main article, drop navigation'],
    ['Slides', 'Short phrases without context', 'Keep the deck and slide title with each slide']])}
<h3>What happens with a PDF</h3>
<p>A PDF does not know what a paragraph is. It only knows, &ldquo;Print this letter at this place.&rdquo; A page with two columns is read straight across in the worst case. &ldquo;The contract ends on The rent is due on&rdquo; and the next line continues in the same way. To the eye it looks fine. To the model it is gibberish.</p>
<p>Tables are the worst. &ldquo;Shoes 30, Electronics 7, Gift cards 0&rdquo; turns into &ldquo;Shoes Electronics Gift cards 30 7 0&rdquo;. Which number belongs to what? Turn each row into a sentence: &ldquo;Electronics, days for return: 7.&rdquo; It is ugly and works splendidly.</p>
<p>With a scan there is no text in it at all, only a picture. Your program then loads 40 pages, reports success, and has stored 40 times nothing.</p>
<h3>The most important ten minutes</h3>
<p>Take five documents at random. Look at what came out of them, with your own eyes, as text. Not whether it worked, but what is there. You will find &ldquo;Accept cookies&rdquo; 300 times, page numbers in the middle of sentences, and one file with nothing but question marks.</p>
<p>Nobody wants to do this. Everybody who builds such systems for a living tells the same story: after weeks of trying out models they looked at the texts, and there it was.</p>
{lab('Compare three chunkings', 'Take one long document you know. Make three chunkings: fixed 200 words, fixed 600 words, and by headings. Index each in a separate Chroma collection. Ask the same eight questions to all three and count how often the right passage is in the top 3. Write down which chunking won and why.')}
<h3>Tables deserve a page of their own</h3>
<p>Take a price list: rows are rooms, columns are seasons. &ldquo;Double room, winter 90, summer 140.&rdquo; As a table it is beautiful. Cut across, there is a piece that says &ldquo;90 140&rdquo;, without a heading.</p>
<p>There are three ways of rescuing it. Write each row as a sentence: &ldquo;Double room: 90 euros in winter, 140 euros in summer.&rdquo; This can be found very well. Or keep the table in one piece, with its heading, and put one sentence in front of it that says what it is about. Or, if the table is long and people want to calculate with it, do not put it into this cupboard at all but into a proper database, and let the model ask there. &ldquo;Which is the cheapest room in August?&rdquo; is not a question for a search by meaning. It is a question for a calculation.</p>
''', kw=['document loaders', 'PDF', 'OCR', 'tables', 'PyMuPDF', 'Unstructured', 'Docling', 'Beautiful Soup', 'data cleaning'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Split long documents into short, overlapping pieces before embedding.</p>',
    '<p>Recursive and heading based splitting, size and overlap choices, title and heading path on every chunk.</p>',
    '<p>Clean loaders for PDFs, tables and scans, metadata for filters, and chunking settings chosen by measured recall.</p>',
    '<p>Semantic chunking, parent and child chunks, contextual retrieval with caching, and incremental re-chunking at scale.</p>')}
{grow('Split documents sensibly.', 'Keep context and structure with each chunk.', 'Tune chunking with measurements on real data.')}
<h3>A second example: the recipe box of the Ferreira family</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In the Ferreira family there is an exercise book. The great-grandmother began it in 1931, and four generations have written in it. 212 pages, with stains. The granddaughter Beatriz wants to make something out of it that one can ask. &ldquo;How long does the lamb take?&rdquo; She photographs everything, has it read, and puts each page into the box as one piece.</p>
<p>She asks about the lamb. She gets page 88. On page 88 there is the lamb, but also a cake, the telephone number of a plumber, and a remark about Uncle Zé. The answer: &ldquo;180 degrees, 40 minutes.&rdquo; That was the cake.</p>
<p>So she cuts it up. Every five lines. Now she asks again. &ldquo;Turn it over and leave it for another two hours.&rdquo; Turn what over? In which oven? It was the lamb, but it could just as well be a mattress.</p>
<p>Her mother looks at it over her shoulder. &ldquo;Why do you not cut where a recipe stops?&rdquo; Every recipe has a title with a line underneath. Beatriz is silent for a moment. Then she cuts there.</p>
<p>It is much better. But the long ones, the Christmas bread for example, over three pages, are too large. There she cuts between &ldquo;Dough&rdquo;, &ldquo;Filling&rdquo; and &ldquo;Baking&rdquo;. And on each piece she writes at the top: &ldquo;Christmas bread, great-grandmother, part 2 of 3, filling.&rdquo; The first question after that is, &ldquo;How many eggs go into the filling of the Christmas bread?&rdquo; Five. It is right.</p>
<p>Then comes the trouble with the handwriting. The great-grandmother&rsquo;s 1 looks like a 7. According to the machine 7 kilos of sugar go into the quince jelly. Nobody notices until her cousin rings from the shop and asks whether this is meant seriously. Beatriz takes a Sunday and reads all 212 pages against the photographs. She finds 34 mistakes. And on page 140 a recipe that everybody had thought was lost.</p>
<p>One thing remained. In many recipes it says, &ldquo;as with the almond cake&rdquo;. Whoever finds only this piece knows nothing. So she has a sentence written in front of each: what it is, from whom, and what it refers to. &ldquo;Lemon cake by Aunt Rosa, baked like the almond cake on page 61: slowly, at the bottom.&rdquo;</p>
<p>At Easter her nephew, who is nine, asks the box how long the lamb takes. &ldquo;Three and a half hours, says Great-great-grandmother, and do not open the oven to look.&rdquo; He looks at the oven. He does not open it.</p>
<h3>A wrong belief</h3>
<p>&ldquo;There is one right size for chunks.&rdquo; In every forum somebody asks about it, and somebody answers, &ldquo;512.&rdquo; It depends on your texts and on your questions. For a list of telephone numbers one line is right. For a judgment two pages. Anybody who names a number without having seen your documents is guessing. The honest answer takes an afternoon: three sizes, twenty questions, counting.</p>
''', kw=['beginner', 'expert', 'incremental indexing'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take a page out of an instruction manual and a pair of scissors. Cut it up into pieces of about five lines each, without looking at the contents. Mix them up. Give somebody one piece and ask, &ldquo;What is this about?&rdquo; Count how many they can explain.</p>
<p>Then a second page. This time cut at the subheadings, and write the title of the manual and the subheading at the top of each piece in pencil. Count again. This is the whole chapter in ten minutes.</p>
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
