# Building RAG systems 1.2: chunking. Checked against the LangChain text splitter docs (RecursiveCharacterTextSplitter, default
# separators "\n\n", "\n", " ", ""), langchain-text-splitters 1.2.0 on PyPI (December 2026), Anthropic's Contextual
# Retrieval post of 19 September 2024 (failed top 20 retrievals down 35 percent with contextual embeddings, 49 percent
# with contextual BM25 added, 67 percent with re-ranking added, context of about 50 to 100 tokens per chunk), Gunther et
# al. 2024 (Late Chunking, Jina AI, arXiv 2409.04701), and the LlamaIndex docs for sentence window and parent child
# (auto merging) retrieval.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from rgkit import see, ts, pg, pglab, lab, setup, stack

chapter('rg-chunk')
K = Kit()

K.code('sizes', r'''
# Fixed size chunks with overlap versus packing whole sentences
import re

text = ("Refunds for the XJ-4471 are paid within 7 days of the return. Keep the original box. "
        "Money goes back to the card you paid with. Gift cards are refunded as store credit.")

def fixed(t, size, overlap):
    step = size - overlap
    return [t[i:i + size] for i in range(0, len(t), step) if t[i:i + size].strip()]

def by_sentence(t, size):
    out, cur = [], ""
    for s in re.findall(r"[^.]+\.", t):
        s = s.strip()
        if cur and len(cur) + 1 + len(s) > size:
            out.append(cur)
            cur = s
        else:
            cur = (cur + " " + s).strip()
    return out + [cur] if cur else out

print("fixed 60, overlap 15:")
for c in fixed(text, 60, 15):
    print("  |" + c + "|")
print("whole sentences, up to 90:")
for c in by_sentence(text, 90):
    print("  |" + c + "|")
''')

K.code('semantic', r'''
# Semantic chunking: start a new chunk where neighbouring sentences stop sharing meaning
# (word overlap stands in for embedding similarity here)
sentences = [
    "Refunds are paid within 7 days.",
    "Refunds go back to the card you paid with.",
    "Gift card refunds become store credit.",
    "The battery lasts about two days.",
    "Charge the battery to 80 percent.",
    "Delivery takes 2 to 5 days.",
]
STOP = {"the", "to", "are", "is", "a", "you", "with", "about", "back", "go", "become"}

def words(s):
    return {w.strip(".").lower() for w in s.split()} - STOP

def sim(a, b):
    A, B = words(a), words(b)
    return len(A & B) / len(A | B)

chunks, cur = [], [sentences[0]]
for prev, s in zip(sentences, sentences[1:]):
    score = sim(prev, s)
    print(f"{score:.2f}  {s}")
    if score < 0.1:
        chunks.append(cur)
        cur = []
    cur.append(s)
chunks.append(cur)
for i, c in enumerate(chunks, start=1):
    print(f"chunk {i}: {' '.join(c)}")
''')

K.code('context', r'''
# Contextual chunks: put a short note about the document in front of each chunk before embedding
doc = {"title": "XJ-4471 help centre", "section": "Refunds"}
chunks = ["It is paid within 7 days of the return.", "Gift cards are refunded as store credit."]

def contextualise(chunk, doc):
    # Anthropic's version asks an LLM for 50 to 100 tokens of context per chunk.
    # A heading path is a free, simpler version of the same idea.
    return f"From {doc['title']}, section {doc['section']}. {chunk}"

for c in chunks:
    print(contextualise(c, doc))
''')

RECURSIVE_TS = '''// A recursive splitter: try big separators first, fall back to smaller ones only when a piece is too long
function split(text: string, size: number, seps: string[] = ["\\n\\n", "\\n", ". ", " "]): string[] {
  if (text.length <= size) return [text];
  const [sep, ...rest] = seps;
  if (sep === undefined) return [text.slice(0, size), ...split(text.slice(size), size, [])];
  const parts = text.split(sep).filter(p => p.trim());
  const out: string[] = [];
  let cur = "";
  for (const p of parts) {
    const next = cur ? cur + sep + p : p;
    if (next.length <= size) { cur = next; continue; }
    if (cur) out.push(cur);
    if (p.length > size) { out.push(...split(p, size, rest)); cur = ""; } else cur = p;
  }
  if (cur) out.push(cur);
  return out;
}

const page = "Refunds\\nPaid within 7 days of the return. Keep the box.\\n\\nBattery\\nLasts about two days.";
split(page, 40).forEach((c, i) => console.log(i + 1, JSON.stringify(c)));'''

LC_PY = '''# uv add langchain-text-splitters
from langchain_text_splitters import RecursiveCharacterTextSplitter

splitter = RecursiveCharacterTextSplitter(
    chunk_size=800,          # characters by default
    chunk_overlap=100,
    separators=["\\n\\n", "\\n", " ", ""],   # the default order: paragraphs, lines, words, characters
)
chunks = splitter.split_text(open("xj-4471.md").read())
print(len(chunks), chunks[0][:80])'''

PARENT_SETUP = '''
CREATE TABLE sections (id int PRIMARY KEY, title text, body text);
CREATE TABLE chunks (id int PRIMARY KEY, section_id int REFERENCES sections, body text, embedding vector(3));
INSERT INTO sections VALUES
  (1, 'Refunds', 'Refunds are paid within 7 days. Money goes back to your card. Gift cards become store credit.'),
  (2, 'Battery', 'The battery lasts about two days. Charge to 80 percent. Avoid hot cars.');
INSERT INTO chunks VALUES
  (1, 1, 'Refunds are paid within 7 days.', '[0.9,0.1,0.0]'), (2, 1, 'Money goes back to your card.', '[0.7,0.3,0.1]'),
  (3, 1, 'Gift cards become store credit.', '[0.5,0.2,0.3]'), (4, 2, 'The battery lasts about two days.', '[0.0,0.2,0.9]'),
  (5, 2, 'Charge to 80 percent.', '[0.1,0.1,0.8]'), (6, 2, 'Avoid hot cars.', '[0.2,0.3,0.6]');
'''

PARENT_SQL = '''WITH hits AS (
  SELECT section_id, embedding <=> '[0.8,0.2,0.05]' AS dist
  FROM chunks
  ORDER BY dist
  LIMIT 3
)
SELECT s.title, s.body, round(min(h.dist)::numeric, 3) AS best_dist, count(*) AS chunks_matched
FROM hits h JOIN sections s ON s.id = h.section_id
GROUP BY s.id, s.title, s.body
ORDER BY best_dist;'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'Why we cut documents into pieces', f'''
{talk('A whole manual is too big to embed as one vector and too big to paste into a prompt. One vector for fifty pages would be a blurry average of everything in it. So we cut documents into chunks, embed each chunk, and retrieve only the few that match. The art is in where to cut. Cut in the middle of a sentence and the fact falls apart. Make chunks too big and each one is about many things, so it matches nothing well. Make them too small and they lose the words around them that give them meaning. The animation lets you try three ways to cut the same page.')}
{wwh('Chunking splits each document into retrievable pieces, each with its own embedding and metadata.',
     'Chunk boundaries decide what a search can find. A fact split across two chunks is found by neither.',
     'Split on structure first, keep sentences whole, pick a size by measurement, add small overlap or context, and keep links back to the parent section.')}
{viz('rgchunk')}
{see('genai', 'ga-chunk', 'Generative AI: chunking', 'The short introduction to chunking inside the LLM course.')}
''', kw=['chunking', 'chunk size', 'text splitting', 'chunk boundaries'])

K.lesson('basic', 'Fixed, sentence and recursive splitting', f'''
{talk('The simplest splitter counts characters or tokens and cuts every N, with a little overlap so a sentence cut at the edge also appears in the next chunk. It is quick but blind. A sentence packer adds whole sentences until the next one would not fit. A recursive splitter, the default in LangChain, tries paragraph breaks first, then line breaks, then spaces, and only cuts a word as a last resort. Markdown and HTML aware splitters go further and cut at headings, so each chunk is one section.')}
{run('sizes')}
{ts('recursive_split.ts', RECURSIVE_TS, {2: 'A piece that already fits is returned as it is.', 6: 'Split on the biggest separator still left.', 13: 'A part that is still too long is split again with the smaller separators.'})}
{show('langchain_split.py', LC_PY, {5: 'Size is counted in characters unless you pass a token counting length function.', 7: 'Paragraphs first, then lines, then words, then characters.'}, 'python')}
{note('Size can be counted in characters or tokens. Embedding models have a token limit, so check that your largest chunk fits it.', 'warn')}
''', kw=['fixed size chunking', 'overlap', 'sentence splitting', 'recursive splitter', 'RecursiveCharacterTextSplitter', 'Markdown splitter', 'tokens'])

K.lesson('smart', 'Semantic, contextual and late chunking', f'''
{talk('Smarter methods look at meaning. Semantic chunking embeds each sentence and starts a new chunk where neighbouring sentences stop being similar, so each chunk covers one idea. Contextual chunking fixes a different problem: a chunk that says It is paid within 7 days does not say what it is. Anthropic’s Contextual Retrieval, published in September 2024, asks a language model to write 50 to 100 tokens of context for each chunk and puts it in front before embedding and keyword indexing. In their tests, failed top 20 retrievals fell by 35 percent with contextual embeddings, 49 percent with contextual keyword search added, and 67 percent with re-ranking on top. Late chunking, from Jina AI in 2024, runs the whole document through a long context embedding model first and cuts the token vectors into chunks afterwards, so each chunk vector already knows its surroundings.')}
{run('semantic')}
{run('context')}
{versus('Smarter chunking', ['Method', 'Idea', 'Cost', 'Best for'], [
    ['Semantic', 'Cut where meaning shifts', 'One embedding per sentence', 'Long text without headings'],
    ['Contextual', 'Add a short note about the document to each chunk', 'One LLM call per chunk, once', 'Chunks full of it, they and this'],
    ['Late chunking', 'Embed the whole document, then cut the vectors', 'A long context embedding model', 'Documents that fit the model'],
    ['Heading path', 'Prefix the section titles', 'Free', 'Structured docs, a good first step']],
    'Start with structure and heading paths. Add contextual chunks when the metrics say pronouns and references are hurting.')}
''', kw=['semantic chunking', 'contextual retrieval', 'contextual embeddings', 'late chunking', 'Jina', 'Anthropic'])

K.lesson('parent', 'Small to search, big to read', f'''
{talk('There is a tension. Small chunks match questions precisely, but the model needs more surrounding text to answer well. The answer is to store both. Search over small chunks, then hand the model the larger section each hit belongs to. LlamaIndex calls versions of this sentence window retrieval and auto merging retrieval. Others call it parent document retrieval. In PostgreSQL it is just a foreign key from chunks to sections and a join.')}
{pg('Search small chunks, return their parent section', PARENT_SQL, {2: 'Distance from each small chunk to the question vector.', 5: 'Keep the three closest chunks.', 7: 'Join to the section each chunk came from.', 9: 'Group so one section appears once even if several of its chunks matched.'}, setup_sql=PARENT_SETUP)}
{pglab('Which sections do the battery chunks belong to', 'Return <b>id</b> and the section <b>title</b> of the 2 chunks closest to <code>[0.1,0.2,0.85]</code> by L2 distance (<code>&lt;-&gt;</code>), closest first.',
       "SELECT id, body\nFROM chunks\nORDER BY id\nLIMIT 2;",
       "SELECT c.id, s.title\nFROM chunks c\nJOIN sections s ON s.id = c.section_id\nORDER BY c.embedding <-> '[0.1,0.2,0.85]'\nLIMIT 2;",
       setup_sql=PARENT_SETUP, hint='JOIN chunks to sections on section_id and order by the distance to the given vector.')}
{table(['Setting', 'Common starting point', 'Then'], [
    ['Chunk size', 'A few hundred tokens, one idea each', 'Try smaller and larger on your golden set'],
    ['Overlap', 'About 10 to 20 percent, or one sentence', 'Drop it if you use parent sections'],
    ['Boundaries', 'Headings and paragraphs', 'Never mid sentence'],
    ['Metadata', 'Source, heading path, position', 'Needed for citations and filters']])}
{note('These are starting points used by many teams, not rules. The chunk size that wins is the one that scores best on your own questions in the retrieval metrics chapter.', 'tip')}
''', kw=['parent document retrieval', 'small to big', 'sentence window', 'auto merging', 'chunk size', 'overlap'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Beginners split every N characters. Intermediate learners use recursive or heading aware splitters with overlap. Professionals choose size by measurement and use parent sections. Experts add contextual or late chunking where it pays and handle tables, code and lists with their own rules.')}
{ladder(
    '<p>Cut text into pieces small enough to embed.</p>',
    '<p>Recursive and heading aware splitting, overlap, sentence boundaries.</p>',
    '<p>Measured chunk sizes, parent child retrieval, heading paths.</p>',
    '<p>Contextual and late chunking, special handling for tables and code.</p>')}
{grow('Explain why boundaries matter.', 'Compare three chunk sizes on a golden set.', 'Design chunking for a mixed document library.')}
{lab('Find your chunk size', 'Chunk your lab documents at 200, 400 and 800 tokens with the recursive splitter. Run the golden set from the retrieval metrics chapter against each and compare recall@5. Then add heading paths and run it again.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    'Chunks decide what search can find. <b>Never cut a fact in half.</b>',
    '<b>Recursive</b> splitting tries paragraphs, lines and words in that order. Heading aware splitting keeps sections whole.',
    '<b>Semantic</b> chunking cuts where meaning shifts. <b>Contextual</b> chunks add a note about the document (Anthropic, 2024). <b>Late chunking</b> embeds first, cuts later (Jina, 2024).',
    '<b>Search small, read big</b>: retrieve chunks, pass their parent sections.',
    'Pick size and overlap by measuring on your golden set.'],
    'Building RAG systems 2.1: the full RAG pipeline.')}
{files('Two tasks: pack sentences into chunks, and fixed size chunks with overlap.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Why not embed a whole 50 page manual as one vector?', ['It is illegal', 'One vector would blur everything together and match nothing well', 'It is too fast', 'Vectors cannot hold text'], 1, 'Average.', 'Chunk it.')
K.quiz('e', 'Overlap between chunks helps because', ['It saves space', 'A sentence cut at an edge also appears whole in the next chunk', 'It speeds search', 'It removes duplicates'], 1, 'Edges.', 'A small repeat.')
K.quiz('e', 'The recursive splitter tries which separator first?', ['Spaces', 'Paragraph breaks', 'Characters', 'Commas'], 1, 'Biggest first.', 'Then lines, then words.')
K.quiz('e', 'A fact split across two chunks is', ['Found twice', 'Often found by neither', 'Always found', 'Deleted'], 1, 'Boundaries.', 'Keep sentences whole.')
K.quiz('m', 'Semantic chunking starts a new chunk when', ['A fixed size is reached', 'Neighbouring sentences stop being similar in meaning', 'A comma appears', 'Randomly'], 1, 'Meaning shift.', 'Uses sentence embeddings.')
K.quiz('m', 'Contextual retrieval adds what to each chunk?', ['A vector', 'A short note about the document and where the chunk sits in it', 'A date only', 'Nothing'], 1, '50 to 100 tokens.', 'Anthropic 2024.')
K.quiz('m', 'Parent document retrieval', ['Searches whole books', 'Searches small chunks and returns the larger section they belong to', 'Deletes parents', 'Uses only titles'], 1, 'Small to big.', 'Precise match, full context.')
K.quiz('m', 'Late chunking embeds', ['Each chunk alone', 'The whole document first, then cuts the token vectors into chunks', 'Only titles', 'Nothing'], 1, 'Embed first.', 'Jina 2024.')
K.quiz('h', 'In Anthropic’s tests, contextual embeddings plus contextual BM25 cut failed retrievals by', ['10%', '35%', '49%', '90%'], 2, 'With BM25.', '67% with re-ranking added.')
K.quiz('h', 'Why check the largest chunk against the embedding model’s token limit?', ['Speed', 'Text past the limit may be cut off, so part of the chunk is never embedded', 'Cost only', 'Style'], 1, 'Truncation.', 'Count tokens.')
K.quiz('x', 'Interview: answers miss facts that sit right after a heading. What do you check?', ['Model size', 'The splitter: chunks may separate headings from their text or cut mid section. Split on headings, keep heading paths, and measure recall', 'Temperature', 'Index type'], 1, 'Boundaries.', 'Structure aware chunking.')

K.calc('e', 'A 2,000 character page, fixed chunks of 500, no overlap. Chunks?', '4', 'Divide.', ['2,000 / 500.', 'No overlap.', eq('4')], check=4)
K.calc('e', 'Chunk size 400, overlap 100. How far does each chunk start after the last?', '300', 'Size minus overlap.', ['400 - 100.', 'The step.', eq('300')], check=300)
K.calc('m', '1,000 character text, chunks of 400 starting every 300. Chunks starting at 0, 300, 600, 900. How many?', '4', 'Count the starts.', ['0, 300, 600, 900.', 'All below 1,000.', eq('4')], check=4)
K.calc('m', 'Failed retrievals 5.7 percent fall to 2.9 percent. Relative drop in percent, whole number?', '49', '(old - new) / old.', ['2.8 / 5.7.', '0.491.', eq('49%')], check=49, tol=1)
K.calc('h', '10,000 chunks, contextual note costs 0.0001 dollars each. One time dollars?', '1', 'Multiply.', ['10,000 &times; 0.0001.', 'Once at ingestion.', eq('1 dollar')], check=1)
K.calc('h', 'Overlap of 20 percent on 500 token chunks. Extra tokens stored per 100 chunks?', '10000', '100 tokens each.', ['20% of 500 = 100.', '100 chunks.', eq('10,000 tokens')], check=10000)

K.assign('pack', 'e', 'Pack sentences into chunks',
         '<p>Write <code>pack(sentences, size)</code>. Add sentences to the current chunk, joined by one space, while the result stays within <code>size</code> characters. When the next sentence would not fit, start a new chunk. A single long sentence becomes its own chunk. Return the list of chunks.</p>',
         '''
def pack(sentences, size):
    # your code here
    pass
''', [('pack(["Aa.", "Bb.", "Cc."], 7)', ['Aa. Bb.', 'Cc.']), ('pack(["A very long one.", "B."], 5)', ['A very long one.', 'B.']), ('pack([], 10)', [])],
         '''
def pack(sentences, size):
    out, cur = [], ""
    for s in sentences:
        nxt = s if not cur else cur + " " + s
        if cur and len(nxt) > size:
            out.append(cur)
            cur = s
        else:
            cur = nxt
    if cur:
        out.append(cur)
    return out
''', 'Build the next string first, then decide whether to flush.', '<p>This is the sentence packer from the lesson.</p>')
K.assign('fixed', 'm', 'Fixed size chunks with overlap',
         '<p>Write <code>fixed(text, size, overlap)</code>. Chunks start at 0, then every <code>size - overlap</code> characters, and each is <code>text[start:start + size]</code>. Stop after the chunk that reaches the end of the text.</p>',
         '''
def fixed(text, size, overlap):
    # your code here
    pass
''', [('fixed("abcdefghij", 4, 1)', ['abcd', 'defg', 'ghij']), ('fixed("abc", 5, 0)', ['abc']), ('fixed("abcdef", 3, 0)', ['abc', 'def'])],
         '''
def fixed(text, size, overlap):
    out, start = [], 0
    while True:
        out.append(text[start:start + size])
        if start + size >= len(text):
            return out
        start += size - overlap
''', 'Loop on the start position and stop once a chunk reaches the end.', '<p>Overlap repeats the last characters of one chunk at the start of the next.</p>')

K.must('Boundaries', 'Never cut a sentence or a fact in half. Split on headings and paragraphs first.')
K.must('Recursive', 'Try paragraphs, lines, words, then characters. LangChain’s default order.')
K.must('Smarter', 'Semantic chunking by meaning shifts. Contextual chunks (Anthropic 2024). Late chunking (Jina 2024).')
K.must('Small to big', 'Search small chunks, return their parent section to the model.')
K.must('Measure', 'Chunk size and overlap are chosen on your golden set, not copied from a blog.')

T = K.topic(
    slug='rg-chunk', topic='rg-chunk', step=(1, 'From files to chunks', 'rg-b1', 'Load and clean documents, then split them into chunks that search well.', 'Building RAG systems'),
    title='Chunking strategies', short='Chunking', badge='1.2', minutes=45,
    lead='How to cut documents into pieces that search well: fixed, sentence, recursive and heading aware splitting, semantic, contextual and late chunking, and searching small chunks while reading their parent sections.',
    desc='chunking, chunk size, overlap, recursive character text splitter, semantic chunking, contextual retrieval, contextual embeddings, late chunking, parent document retrieval, small to big, sentence window',
    summary='Fixed, recursive, semantic, contextual and late chunking, plus parent sections.',
    keywords=['chunking', 'chunk size', 'contextual retrieval', 'late chunking', 'parent document'],
    recap='<p>Cut on structure, keep facts whole, add context, and pick sizes by measurement.</p>',
    added='2026-12-07')
