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
<h3>Cutting a cake with writing on it</h3>
<p>There is a birthday cake on the table with writing on it: &ldquo;Happy birthday, dear Meera&rdquo;. It has to be cut, because nobody can eat it whole. But how? If you cut without looking, one guest gets &ldquo;ppy bi&rdquo; and another &ldquo;eera&rdquo;. If you cut between the words, everybody has something they can read.</p>
<p>A document must be cut too. An embedding model can only take a limited amount of text, and a language model should not have to read a hundred pages to find one sentence. The pieces are called chunks, and the cutting is called chunking.</p>
<h3>Why not one vector per document</h3>
<p>You could simply calculate one vector for the entire manual. But remember what a vector is: a point that stands for the meaning of the text. A manual with 50 pages is about refunds, batteries, delivery, warranty and the address of the company. The point lies somewhere in the middle of all these subjects, and that means near none of them. It is like mixing all the colours of a paintbox. The result is brown, whatever was in it.</p>
<p>If you ask about the battery, you want the vector of the paragraph about the battery. So each paragraph needs a vector of its own.</p>
<p>And why not cut as small as possible, one vector for each sentence? &ldquo;It is paid within 7 days.&rdquo; That is a wonderfully short piece. But what is &ldquo;it&rdquo;? The sentence before it said so, and that is now in another piece. Too large means blurred, too small means without context. Chunking is the search for the middle.</p>
{wwh('Chunking splits each document into retrievable pieces, each with its own embedding and metadata.',
     'Chunk boundaries decide what a search can find. A fact split across two chunks is found by neither.',
     'Split on structure first, keep sentences whole, pick a size by measurement, add small overlap or context, and keep links back to the parent section.')}
<h3>See a fact cut in half</h3>
<p>The animation cuts a page with three paragraphs. It begins with the simplest method: a cut every 60 characters, no matter what stands there.</p>
{viz('rgchunk')}
<p>Read the first two pieces. One ends with &ldquo;are paid within 7 day&rdquo;, and the next begins with &ldquo;s of the return&rdquo;. The most important fact on this page, the 7 days, has been cut in two. A question about it now finds a piece in which the sentence stops in the middle.</p>
<p>You notice something else too. The fourth piece contains the end of the refund rules and the beginning of the battery care. It is about two subjects, and its vector lies between them.</p>
<p>Now choose the second and the third method with the controls. When cutting at sentences each piece can be read. When cutting at paragraphs each piece is about one subject. The page has not changed, nor has the model. Only the scissors were moved, and the search becomes better.</p>
{see('genai', 'ga-chunk', 'Generative AI: chunking', 'The short introduction to chunking inside the LLM course.')}
''', kw=['chunking', 'chunk size', 'text splitting', 'chunk boundaries'])

K.lesson('basic', 'Fixed, sentence and recursive splitting', f'''
<h3>The blind scissors</h3>
<p>The simplest method counts characters and cuts every N. To soften the damage a little, one lets the pieces overlap. The end of one is repeated at the beginning of the next. If a sentence is cut at the edge, it stands complete in the neighbouring piece, provided it is not longer than the overlap.</p>
{run('sizes')}
<p>Compare both halves of the output. With the blind scissors the first piece ends exactly after &ldquo;return&rdquo;, without the full stop, and that was luck. The third begins with &ldquo;goes back to the card&rdquo;, without anyone knowing what goes back. In the second half whole sentences are packed until the next would no longer fit. The result is two pieces, and each can be understood.</p>
<p>The overlap has a price. With 60 characters and an overlap of 15, a quarter of everything is stored twice. This costs space, and the search often brings two neighbouring pieces that say nearly the same. In the prompt this wastes room that could have been used for something new.</p>
<h3>Scissors that can see</h3>
<p>Better scissors look at how the text is built. A text consists of paragraphs, these of lines, these of sentences, and these of words. The larger the boundary, the better the place for a cut. Recursive splitting tries the boundaries from large to small.</p>
<p>First it cuts at the empty lines between paragraphs. If a piece is small enough, it stays. If it is too large, only this piece is cut further, now at line breaks. If there is still a piece that is too large, then at the end of a sentence, and only in the greatest need between two words.</p>
{ts('recursive_split.ts', RECURSIVE_TS, {2: 'A piece that already fits is returned as it is.', 6: 'Split on the biggest separator still left.', 13: 'A part that is still too long is split again with the smaller separators.'})}
<p>The word recursive means that the function calls itself, each time with the next smaller boundary. The page in the example has two paragraphs, and the limit is 40 characters. The second paragraph fits and stays whole, including its heading &ldquo;Battery&rdquo;. The first one is too long and is divided further: &ldquo;Refunds&rdquo;, &ldquo;Paid within 7 days of the return&rdquo;, &ldquo;Keep the box.&rdquo;</p>
<p>Look at the result critically. &ldquo;Refunds&rdquo; now stands alone as a piece of its own. This is a heading without a text, useless for the search. And the sentence below it has lost its heading. Forty characters are simply too few. With real sizes of a few hundred this happens less often, but it does happen, and we will solve it in the next lesson with the path of headings.</p>
{show('langchain_split.py', LC_PY, {5: 'Size is counted in characters unless you pass a token counting length function.', 7: 'Paragraphs first, then lines, then words, then characters.'}, 'python')}
<p>In practice you do not have to write this function yourself. LangChain&rsquo;s text splitter is widely used and works in just this way. If your documents are in Markdown, there are splitters that cut at the headings. This is usually the best choice of all, because the author of the text has already told you where a subject ends.</p>
<h3>Characters are not tokens</h3>
{note('Size can be counted in characters or tokens. Embedding models have a token limit, so check that your largest chunk fits it.', 'warn')}
<p>Embedding models count in tokens, not in characters. A token is a piece of a word. In English one token corresponds to about 4 characters, so 800 characters are about 200 tokens. In Hindi, Tamil or in program code it can be twice as many tokens for the same length or even more.</p>
<p>If a piece is longer than the model allows, one of two things happens. Either you get an error message. Or the rest is cut off without a word, and nobody notices that the last third of every piece is not in the vector. So check it once with your longest piece.</p>
<h3>Doing the numbers for your own collection</h3>
<p>Before you cut anything, a short calculation helps, because the size of the pieces decides about the cost of everything that comes later.</p>
<p>Suppose you have 2,000 documents with 6 pages each, and a page has about 500 words. That is 6 million words. In English one word is about 1.3 tokens, so roughly 8 million tokens.</p>
<p>If you cut pieces of 400 tokens without an overlap, you get 20,000 pieces. With an overlap of 50 tokens each new piece only moves 350 tokens forward, so there are about 23,000. With pieces of 200 tokens and an overlap of 50 it is 8,000,000 ÷ 150, about 53,000. The same documents, only cut differently, and your table is more than twice as large.</p>
<p>With 1,024 numbers per vector, 23,000 pieces need about 94 megabytes, and 53,000 need about 217. Both fit easily on any computer. With a hundred times as many documents this would be 9 and 22 gigabytes, and then the size of the piece decides which server you have to rent.</p>
<p>The same calculation tells you what goes into the prompt. Five pieces of 400 tokens are 2,000 tokens. If one question in your system costs about one cent, then most of that is these 2,000 tokens. Pieces of 800 tokens would nearly double the price of each question.</p>
<p>The overlap is paid for twice, once in the table and once in the prompt when two neighbouring pieces are both found. That is why an overlap of 10 to 20 percent is usual and not more. If you cut at the ends of sentences and paragraphs, you can often leave it out completely, for no sentence is torn apart any more.</p>
''', kw=['fixed size chunking', 'overlap', 'sentence splitting', 'recursive splitter', 'RecursiveCharacterTextSplitter', 'Markdown splitter', 'tokens'])

K.lesson('smart', 'Semantic, contextual and late chunking', f'''
<h3>Cutting where the subject changes</h3>
<p>What do you do with a text without headings, such as the transcript of a conversation? You would read it and draw a line wherever something new begins. Semantic chunking does precisely this. It calculates a vector for each sentence and compares neighbours. As long as they are similar, they belong together. If the similarity suddenly drops, a new piece begins.</p>
{run('semantic')}
<p>The program uses common words in place of real vectors. Between the sentences about refunds the similarity is 0.33. Between &ldquo;gift card&rdquo; and &ldquo;battery&rdquo; it is 0.00, so a cut is made there. Between the two battery sentences it is 0.14, and to the delivery sentence it is 0.00 again. The result is three pieces with one subject each.</p>
<p>It sounds convincing, but it is not always worth it. A vector has to be calculated for every sentence, and the threshold has to be found. In several comparisons simple recursive splitting was just as good for well-structured texts. Take semantic chunking for texts that really have no structure.</p>
<h3>Who is &ldquo;it&rdquo;</h3>
<p>The second problem is the context. &ldquo;It is paid within 7 days of the return.&rdquo; You know which product and which rule are meant, because you have the document before you. The search only has this sentence.</p>
<p>The solution is to put a small note in front of every piece before it is turned into a vector.</p>
{run('context')}
<p>The program takes the title of the document and the section for this. &ldquo;It is paid within 7 days&rdquo; becomes &ldquo;From XJ-4471 help centre, section Refunds. It is paid within 7 days of the return.&rdquo; Now this piece can be found by &ldquo;refund&rdquo; and by &ldquo;XJ-4471&rdquo;, and both words were missing before. This costs nothing, because the headings are already there.</p>
<p>Anthropic went one step further in September 2024 and called it Contextual Retrieval. A language model reads the whole document and writes a short explanation for every single piece, 50 to 100 tokens long. For example: &ldquo;This section comes from the return policy for the XJ-4471 and describes when the money is refunded.&rdquo; In their tests the number of failed searches fell by 35 percent with contextual vectors alone. With contextual word search in addition it was 49 percent, and with re-ranking after that 67 percent.</p>
<p>One call per piece sounds expensive. But it is needed only once, and since the same document is sent again and again, many providers offer a considerable discount for repeated text.</p>
<h3>First read, then cut</h3>
<p>Late chunking by Jina AI, also from 2024, turns the order around. Normally the text is cut first, and then every piece is read by the model separately. Here the model first reads the entire document. In doing so, each word gets a vector that already knows its surroundings. The word &ldquo;it&rdquo; knows that it means the refund. Only then are the word vectors grouped into pieces and averaged.</p>
<p>This is elegant, and it needs no language model. But the embedding model must be able to read long texts, and the document has to fit into it.</p>
{versus('Smarter chunking', ['Method', 'Idea', 'Cost', 'Best for'], [
    ['Semantic', 'Cut where meaning shifts', 'One embedding per sentence', 'Long text without headings'],
    ['Contextual', 'Add a short note about the document to each chunk', 'One LLM call per chunk, once', 'Chunks full of it, they and this'],
    ['Late chunking', 'Embed the whole document, then cut the vectors', 'A long context embedding model', 'Documents that fit the model'],
    ['Heading path', 'Prefix the section titles', 'Free', 'Structured docs, a good first step']],
    'Start with structure and heading paths. Add contextual chunks when the metrics say pronouns and references are hurting.')}
<h3>Five documents, five pairs of scissors</h3>
<p>Let us look at five real kinds of documents and decide for each one.</p>
<p>A page with questions and answers. Each question together with its answer is a piece, no matter how long or short it is. If you cut at 400 tokens, then sooner or later the question will be in one piece and the answer in the next. The search finds the question, because it resembles the user&rsquo;s question so beautifully, and the language model receives a question without an answer.</p>
<p>A contract. It is divided into numbered clauses, and each clause is a piece. In front of it you put the name of the contract, the parties and the heading of the section. &ldquo;The period is 30 days&rdquo; is worthless if you do not know which contract it comes from. Pay attention to references too: if clause 7 says &ldquo;subject to clause 12&rdquo;, then note this number with the piece. When clause 7 is found, clause 12 can be fetched as well.</p>
<p>Program code. A function stays together with its comment. If it is too long, cut it between blocks and repeat the first line with the name in each piece. The path of the file belongs in front of it. There are splitters that know the grammar of a programming language and do this correctly.</p>
<p>A recording of a meeting. There are no headings, and people jump from one subject to another. Cut where the speaker or the subject changes, and note the time and the names. &ldquo;I would postpone that&rdquo; only means something if you know who said it and about what.</p>
<p>A product with a table of technical data. Write one short sentence per property, with the name of the product in each one. &ldquo;The XJ-4471 weighs 182 grams.&rdquo; A piece that only says &ldquo;Weight: 182 g&rdquo; will be found for every product and for none.</p>
<p>The common idea behind all five is always the same question: what is the smallest unit that a person could understand on its own. That is your piece. The number of tokens is only an upper limit that prevents such a unit from becoming too large for the model.</p>
''', kw=['semantic chunking', 'contextual retrieval', 'contextual embeddings', 'late chunking', 'Jina', 'Anthropic'])

K.lesson('parent', 'Small to search, big to read', f'''
<h3>The index at the back of the book</h3>
<p>At the back of a specialist book there is an index. You look for &ldquo;refund&rdquo; and find &ldquo;page 84&rdquo;. You do not read the index in place of the book. You turn to page 84 and read the whole section.</p>
<p>This is how a contradiction can be resolved that has accompanied us through the whole chapter. For finding, small pieces are better, because each is about just one thing. For answering, large pieces are better, because the language model needs the context. So take both. Search in the small ones, and give the language model the large one to which the hit belongs.</p>
<p>This is called parent document retrieval. The small piece is the child, the section is the parent. In a database you need nothing more than a column with the number of the section.</p>
{pg('Search small chunks, return their parent section', PARENT_SQL, {2: 'Distance from each small chunk to the question vector.', 5: 'Keep the three closest chunks.', 7: 'Join to the section each chunk came from.', 9: 'Group so one section appears once even if several of its chunks matched.'}, setup_sql=PARENT_SETUP)}
<p>The search finds the three nearest small pieces. All three belong to the section about refunds. The JOIN fetches this section, and GROUP BY makes sure that it appears only once and not three times. In the output you see one row: Refunds, the full text, the best distance 0.011, and 3 pieces that matched.</p>
<p>This last number is useful. A section in which three pieces match is probably more relevant than one in which a single sentence happened to fit.</p>
{pglab('Which sections do the battery chunks belong to', 'Return <b>id</b> and the section <b>title</b> of the 2 chunks closest to <code>[0.1,0.2,0.85]</code> by L2 distance (<code>&lt;-&gt;</code>), closest first.',
       "SELECT id, body\nFROM chunks\nORDER BY id\nLIMIT 2;",
       "SELECT c.id, s.title\nFROM chunks c\nJOIN sections s ON s.id = c.section_id\nORDER BY c.embedding <-> '[0.1,0.2,0.85]'\nLIMIT 2;",
       setup_sql=PARENT_SETUP, hint='JOIN chunks to sections on section_id and order by the distance to the given vector.')}
<p>There is a simpler variant of this. You search for single sentences and give the model two sentences before and two after each hit. This is called sentence window retrieval. It works well for flowing text without clear sections.</p>
<h3>Which size is right</h3>
{table(['Setting', 'Common starting point', 'Then'], [
    ['Chunk size', 'A few hundred tokens, one idea each', 'Try smaller and larger on your golden set'],
    ['Overlap', 'About 10 to 20 percent, or one sentence', 'Drop it if you use parent sections'],
    ['Boundaries', 'Headings and paragraphs', 'Never mid sentence'],
    ['Metadata', 'Source, heading path, position', 'Needed for citations and filters']])}
<p>There is no number that is right for everyone. But there is a way of finding yours. Cut your documents three times, with 200, 400 and 800 tokens. Ask the questions of your golden set each time and compare the recall. This takes half a day and answers the question better than any article.</p>
<p>In doing so compare fairly. If you put 5 pieces of 800 tokens into the prompt, then it is 4,000 tokens. With pieces of 200 tokens the same space holds 20. So compare 5 large ones with 20 small ones, and not 5 with 5.</p>
{note('These are starting points used by many teams, not rules. The chunk size that wins is the one that scores best on your own questions in the retrieval metrics chapter.', 'tip')}
<p>Different kinds of documents need different scissors. A collection of questions and answers is cut so that each question stays with its answer. A contract is cut by paragraphs. In program code one function stays together. In a table every piece gets the header row again. If you handle all of this with a single rule, you will be fighting the same three kinds of documents for ever.</p>
''', kw=['parent document retrieval', 'small to big', 'sentence window', 'auto merging', 'chunk size', 'overlap'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Many small decisions</h3>
<p>The beginner cuts every 1,000 characters and is happy that it works. This is all right for a first attempt. Then the first strange answer comes, and on looking more closely they see a sentence that was cut in the middle.</p>
<p>After that they look at the pieces, and that is the most important step. Print fifty of them at random and read them. For each one ask yourself: if I found this slip of paper on the street, would I know what it is about? If the answer is often no, then headings or context are missing. This test needs no technology and is astonishingly reliable.</p>
<p>Professionals measure sizes and use parent sections. Experts decide separately for each kind of document. And all of them have had the experience that a better cut has brought more than a better model.</p>
{ladder(
    '<p>Cut text into pieces small enough to embed.</p>',
    '<p>Recursive and heading aware splitting, overlap, sentence boundaries.</p>',
    '<p>Measured chunk sizes, parent child retrieval, heading paths.</p>',
    '<p>Contextual and late chunking, special handling for tables and code.</p>')}
<p>A wrong belief: since language models can now read hundreds of thousands of words, chunking is a thing of the past. The model does not have to read everything just because it can. You would pay for the whole manual with each question and wait for it, and the one important sentence would have to be found among a hundred thousand others. Cutting remains, only the pieces may be larger today.</p>
{grow('Explain why boundaries matter.', 'Compare three chunk sizes on a golden set.', 'Design chunking for a mixed document library.')}
<h3>Find your own size</h3>
<p>The lab is the experiment that was described above. Add the path of headings at the end and measure once more. In many collections this one line brings more than the whole search for the best size.</p>
{lab('Find your chunk size', 'Chunk your lab documents at 200, 400 and 800 tokens with the recursive splitter. Run the golden set from the retrieval metrics chapter against each and compare recall@5. Then add heading paths and run it again.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Large documents are cut into pieces, because a single vector for many subjects says nothing. Too large blurs, too small loses the context. Cut at paragraphs and headings and never in the middle of a sentence. A path of headings or a short note tells each piece where it comes from. Search in small pieces and give the model the section around them. You find the right size by measuring with your own questions.</p>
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
