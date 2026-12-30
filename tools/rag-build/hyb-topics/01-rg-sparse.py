# Hybrid search and ranking 1.1: sparse vectors. Checked against Robertson and Zaragoza 2009 (BM25), Formal, Piwowarski
# and Clinchant 2021 (SPLADE, SIGIR) and Formal et al. 2021 (SPLADE v2), Chen et al. 2024 (BGE-M3: dense, sparse and
# multi-vector outputs from one model), the Elastic docs (ELSER, Elastic Learned Sparse EncodeR), the Qdrant docs (sparse
# vectors), and the pgvector README (sparsevec type, {index:value}/dims format with indexes from 1, 8 x non zero + 16
# bytes, up to 16,000 non zero elements, HNSW on sparsevec up to 1,000 non zero elements, sparsevec_ip_ops). SQL run in
# PGlite with pgvector 0.8.7.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from rgkit import see, ts, pg, pglab, lab

chapter('rg-sparse')
K = Kit()

K.code('bm25sparse', r'''
# BM25 written as sparse vectors: document weights x query ones = the BM25 score
import math

docs = ["refund policy for gift cards", "delivery time for orders", "refund time is seven days"]
toks = [d.split() for d in docs]
N, avgdl, k1, b = len(docs), sum(map(len, toks)) / len(docs), 1.2, 0.75
vocab = sorted({w for t in toks for w in t})
df = {w: sum(w in t for t in toks) for w in vocab}

def doc_vector(t):                       # one BM25 weight per distinct word, everything else is zero
    out = {}
    for w in set(t):
        tf = t.count(w)
        idf = math.log(1 + (N - df[w] + 0.5) / (df[w] + 0.5))
        out[vocab.index(w) + 1] = round(idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * len(t) / avgdl)), 4)
    return out

def query_vector(q):
    return {vocab.index(w) + 1: 1.0 for w in q.split() if w in vocab}

D = [doc_vector(t) for t in toks]
q = query_vector("refund time")
for d, vec in zip(docs, D):
    score = sum(vec.get(i, 0) * x for i, x in q.items())   # sparse inner product
    print(f"{score:.4f}  {d}")
print("sparse text of doc 3:", "{" + ",".join(f"{i}:{v}" for i, v in sorted(D[2].items())) + f"}}/{len(vocab)}")
''', long=True)

K.code('expand', r'''
# Why learned expansion helps: the question and the page share no word until related words are added
page = {"money": 1.1, "back": 0.7, "return": 0.9}
question = {"refund": 1.0}
expanded = {"refund": 1.0, "money": 0.5, "return": 0.4}    # what a SPLADE style model might add

def ip(a, b):
    return sum(v * b.get(k, 0) for k, v in a.items())

print("plain words:", ip(question, page))
print("with expansion:", round(ip(expanded, page), 2))
''')

SP_TS = '''// Sparse vectors as maps: store only the non zero slots, multiply only shared keys
type Sparse = Map<number, number>;

function innerProduct(a: Sparse, b: Sparse): number {
  const [small, big] = a.size <= b.size ? [a, b] : [b, a];
  let s = 0;
  for (const [i, v] of small) s += v * (big.get(i) ?? 0);
  return s;
}

const doc: Sparse = new Map([[17, 1.2], [342, 0.8], [900, 0.4]]);
const query: Sparse = new Map([[17, 1], [900, 1]]);
console.log("score", innerProduct(doc, query).toFixed(2));
console.log("bytes as pgvector sparsevec:", 8 * doc.size + 16);'''

SPSQL = '''-- A sparse column: up to 10,000 vocabulary slots, only a few are not zero
CREATE TABLE docs (id int, body text, terms sparsevec(10000));
INSERT INTO docs VALUES
  (1, 'refund policy', '{17:1.2,342:0.8}/10000'),
  (2, 'delivery time', '{55:1.1,900:0.9}/10000'),
  (3, 'refund time',   '{17:1.0,900:0.7}/10000');

-- HNSW works on sparsevec with up to 1,000 non zero elements
CREATE INDEX ON docs USING hnsw (terms sparsevec_ip_ops);

-- Query words 17 (refund) and 900 (time). <#> is the negative inner product, so smallest first is best.
SELECT id, body, round((terms <#> '{17:1,900:1}/10000')::numeric, 2) AS neg_inner_product
FROM docs ORDER BY terms <#> '{17:1,900:1}/10000' LIMIT 3;

-- Inner product only multiplies slots both vectors share
SELECT inner_product('{1:2,3:1}/5'::sparsevec, '{3:4,5:1}/5'::sparsevec) AS shared_slot_3;'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'Dense and sparse', f'''
<h3>Two ways of describing a dish</h3>
<p>You eat a soup and want to describe it to a friend. You can say: &ldquo;It is warm, a bit sour, reminds me of the sea and tastes like holidays.&rdquo; Your friend gets a feeling for it. Or you can say: &ldquo;Tomatoes, prawns, lemon grass, two chillies.&rdquo; Now they know exactly what is in it.</p>
<p>The first description is good for finding similar soups. The second is good if someone is allergic to prawns.</p>
<p>An embedding from a normal model is like the first description. It has 768 numbers, and all of them are in use. Together they describe the meaning. No single one can be read. Nobody can tell you what number 412 stands for. Such vectors are called dense.</p>
<p>A sparse vector is like the list of ingredients. It has one place for every word of a vocabulary, for example 30,000 places. A short text uses only a few of them, and all others are zero. But each place has a name. If there is a 1.79 in the place for &ldquo;refund&rdquo;, then you know: the word refund is important in this text.</p>
<h3>Why we need the list of ingredients too</h3>
<p>You have seen in the first part how well dense vectors deal with different wording. &ldquo;Get my money back&rdquo; finds &ldquo;refund&rdquo;. In return they blur what has to be exact. &ldquo;Error E-4012&rdquo; and &ldquo;Error E-4021&rdquo; have practically the same meaning for a model: some error number. For the technician who is looking for the solution, they are two different worlds. It is similar with names of medicines, paragraphs of a law, part numbers and the names of persons.</p>
<p>Sparse vectors keep the exact word. That is their strength, and this is why they have not disappeared, although many thought that embeddings would replace them.</p>
{wwh('A sparse vector has thousands of possible slots, one per word or word piece, with only a few non zero weights.',
     'Sparse vectors catch exact words, names, codes and rare terms that dense embeddings blur, and they are easy to read and debug.',
     'Weight words with BM25 or a learned model such as SPLADE, store only non zero slots, and score with an inner product over shared slots.')}
<h3>Watch how a list of ingredients is made</h3>
<p>The animation takes a sentence and turns it into a sparse vector. It throws out the little words and gives a weight to those that remain.</p>
{viz('rgsparse')}
<p>Three words were left: cancel, get and refund. The weights are different. &ldquo;cancel&rdquo; occurs in only 1 of 8 sentences of the help desk and receives 1.79. &ldquo;get&rdquo; occurs in 4 of 8 and receives only 0.69. A word that stands everywhere says little about the content. You know this idea from BM25, where it was called IDF.</p>
<p>The last step is about size. The vocabulary has 30,000 words. As a dense vector that would be 30,000 × 4 + 8 = 120,008 bytes. As a sparse vector only the three occupied places are stored, with 8 bytes each and 16 for the head, so 40 bytes. It is 3,000 times smaller, without anything having been lost.</p>
''', kw=['sparse vectors', 'dense vectors', 'vocabulary', 'non zero', 'keyword search'])

K.lesson('bm25', 'BM25 is a sparse vector', f'''
<h3>An old acquaintance in new clothes</h3>
<p>In the first part you learned about BM25, the formula that has ranked texts in search engines for decades. Now comes a surprise: BM25 was vector search all the time. Only nobody called it that.</p>
<p>Let us set it up. For each document we make a vector with one place per word. In the place of a word we write the complete BM25 weight of this word in this document. Everything that the formula needs is contained in it: how often the word occurs, how rare it is, and how long the document is. For the question we make a vector with a 1 in the place of each word asked for.</p>
<p>If we now multiply the two vectors place by place and add everything up, then something nice happens. Wherever the question has a 0, the product is 0 too. Only the places of the words asked for remain, and there the weight is multiplied by 1. The sum is exactly the BM25 score.</p>
{fx('Score as a sparse inner product', 'score(q, d) = &Sigma;<sub>i</sub> q<sub>i</sub> &times; d<sub>i</sub>  (only slots where both are non zero)', 'With BM25 weights in d and ones in q this is the BM25 score.', key=True)}
<p>Because nearly all products are zero anyway, they are not calculated at all. Only the places that both vectors have in common count.</p>
{run('bm25sparse')}
<p>Calculate the third document by hand. The question is &ldquo;refund time&rdquo;. In the document &ldquo;refund time is seven days&rdquo;, refund has the weight 0.4567 and time also 0.4567, since both occur in two of three documents. The sum is 0.9134. The first document contains only refund and receives 0.4567. The second contains only time and gets 0.4992. That is a little more for the same kind of word, because the document is shorter, with 4 words in place of 5, and BM25 gives short texts a small advantage.</p>
<p>In the last line you see how the vector is written for pgvector. The vocabulary has 11 words, and 5 places are occupied.</p>
<h3>What follows from this</h3>
<p>If BM25 is a vector search, then it can use the same machinery. You can store the sparse vectors in the same table as the dense ones, right beside each other. You can build an index for them. And you can combine both searches with one query. This is why nearly all vector databases now support sparse vectors.</p>
<p>There is one difficulty. The weight contains the IDF, and this depends on all documents. If a thousand new ones are added, the rarity of the words shifts, and strictly speaking all the stored weights would have to be calculated again. In practice nobody does that every day. Either you accept a small inaccuracy and calculate anew once a month, or you store only the part that belongs to the document and put the IDF into the vector of the question. Then it is always current, since the question is calculated freshly every time.</p>
{see('rag', 'rg-keyword', 'Keyword search and BM25', 'Where the BM25 formula and its k1 and b settings come from.')}
<h3>How an inverted index finds the answer without looking at every document</h3>
<p>We have said that the zeros are not calculated. But how does the computer know where there are no zeros, without looking? The answer is a second list that is sorted the other way round.</p>
<p>Normally you store for each document which words it contains. An inverted index stores for each word which documents contain it. It looks like the index at the back of a book. Under &ldquo;refund&rdquo; you find: document 1 with 0.46, document 3 with 0.46. Under &ldquo;time&rdquo;: document 2 with 0.50, document 3 with 0.46. Such a list for one word is called a posting list.</p>
<p>Now the question &ldquo;refund time&rdquo; arrives. The computer opens exactly two lists. It goes through the first one and notes 0.46 points each for documents 1 and 3. It goes through the second one and notes 0.50 for document 2 and adds 0.46 to document 3. At the end document 3 has 0.91 and wins. If there were a million other documents in which neither word occurs, not one of them would have been touched.</p>
<p>From this follows how long a sparse search takes. It does not depend on the number of documents but on the length of the lists that are opened. A rare word such as &ldquo;XJ-4471&rdquo; has a list with three entries, and the search is finished before you notice it. A frequent word such as &ldquo;please&rdquo; may have a list with half a million entries. This is one more reason for leaving out the filler words, besides the fact that they say nothing.</p>
<p>It also explains why learned sparse models are slower than BM25. They add words to each question and each document. A question with 3 words becomes one with 30, so thirty lists have to be opened in place of three, and each list is longer, because more documents have been given this word. Search engines therefore use a trick: they remember for each part of a list the highest weight that occurs in it. If even this highest weight can no longer lift a document into the best ten, the whole part is skipped. The method is called WAND, or in a newer form Block-Max WAND, and it is built into the well-known text search engines.</p>
''', kw=['BM25', 'term weights', 'inner product', 'sparse representation', 'inverted index'])

K.lesson('learned', 'Learned sparse: SPLADE, ELSER and BGE-M3', f'''
<h3>A shop assistant who thinks along</h3>
<p>You ask in a shop for &ldquo;something against mosquitoes&rdquo;. A new assistant looks for a package with the word mosquito on it. An experienced one knows that you could also be helped by insect repellent, by a net for the window or by a certain candle. In their mind they add words that you did not say.</p>
<p>BM25 is the new assistant. It finds only what is written there. If the question says &ldquo;refund&rdquo; and the page says &ldquo;money back&rdquo;, then they have no word in common, and the result is zero.</p>
<p>In 2021 Thibault Formal, Benjamin Piwowarski and St&eacute;phane Clinchant published SPLADE. This is a language model that produces a sparse vector. It does two things at once. It gives important words a high weight and unimportant ones a low one, and it judges by the context and not only by the rarity. And it switches on places for words that do not occur in the text but would fit. This is called expansion.</p>
{run('expand')}
<p>The page contains money, back and return. The question contains only refund. With plain words the result is 0.0, the page is not found. The model adds &ldquo;money&rdquo; with 0.5 and &ldquo;return&rdquo; with 0.4 to the question. Now it is 0.5 × 1.1 + 0.4 × 0.9 = 0.55 + 0.36 = 0.91. The page is found.</p>
<p>And you can still read it. If somebody asks why this page appeared, you can answer: because of money and return. With a dense vector you could not give any reason.</p>
<h3>The relatives</h3>
<p>SPLADE has some relatives. ELSER is a model of this kind by the company Elastic for its own search engine. BGE-M3 of 2024 delivers three kinds of vectors from a single run: a dense one, a sparse one and one with many vectors per text. So you get the material for a hybrid search with a single call.</p>
{versus('Kinds of vectors', ['', 'Dense', 'BM25 sparse', 'Learned sparse'], [
    ['Made by', 'Embedding model', 'Counting words', 'Model like SPLADE or ELSER'],
    ['Size', 'Hundreds to thousands of numbers', 'Few non zero slots', 'Tens to hundreds of non zero slots'],
    ['Strength', 'Meaning, paraphrases', 'Exact words, names, codes', 'Exact words plus related words'],
    ['Weakness', 'Rare names and codes', 'Synonyms', 'Needs a model, language specific'],
    ['Readable', 'No', 'Yes', 'Mostly']],
    'Dense and sparse catch different things. The next chapter combines them.')}
<h3>What this costs</h3>
<p>A learned model has to run. BM25 only counts words, and that takes microseconds. For SPLADE every document and every question has to go through a neural network. For documents this happens once. For questions it happens each time and takes a few milliseconds on a graphics card and considerably longer without one.</p>
<p>The vectors also become longer. A text with 100 different words has 100 places with BM25, and with SPLADE it may be 200 or 300. That makes the search slower. So it is common to keep only the 100 heaviest weights of each text. The light ones hardly change the order.</p>
<p>And the model was trained with a certain language and a certain kind of text. A SPLADE model for English web pages is of little use for Tamil contracts. BM25 does not care about the language, as long as you can divide the text into words. So always measure whether the learned model is really better with your texts than the old formula. It is often surprising how good BM25 is.</p>
''', kw=['SPLADE', 'ELSER', 'BGE-M3', 'learned sparse', 'expansion', 'vocabulary gap'])

K.lesson('pg', 'Sparse vectors in pgvector', f'''
<h3>The type sparsevec</h3>
<p>pgvector has a type of its own for such vectors. You write it as pairs of position and weight, followed by a slash and the size of the vocabulary: <code>{{17:1.2,342:0.8}}/10000</code>. The numbers 17 and 342 stand for words. Which ones, only you know. The database does not know your vocabulary.</p>
{pg('Store, index and search sparse vectors', SPSQL, {2: 'sparsevec(10000): the vocabulary size.', 4: 'Positions are word ids from your tokenizer or model.', 9: 'sparsevec_ip_ops: inner product, the usual choice for sparse.', 12: 'refund time shares both words, so it wins.', 16: 'Only slot 3 is in both: 1 &times; 4 = 4.'})}
<p>Let us follow the search. The question contains the places 17, refund, and 900, time. Document 3 has both, with 1.0 and 0.7, so the inner product is 1.7. Document 1 has only refund, with 1.2. Document 2 has only time, with 0.9.</p>
<p>In the output the values are negative. You already know the reason: PostgreSQL can only go through an index in ascending order, so <code>&lt;#&gt;</code> returns the negative inner product. The smallest value, −1.70, is the best match.</p>
<p>The last query shows that only common places count. The first vector has something in the places 1 and 3, the second in 3 and 5. They meet only in place 3, and 1 × 4 = 4.</p>
<p>The same HNSW index that you know from dense vectors works here as well. It has a limit of 1,000 occupied places per vector. For single chunks that is plenty.</p>
{ts('sparse_ip.ts', SP_TS, {4: 'Loop over the smaller map, look up in the bigger one.', 12: '1.2 + 0.4 = 1.6.', 13: 'Eight bytes per non zero slot plus sixteen.'})}
<p>The TypeScript program shows how this is calculated quickly. A Map contains only the occupied places. The loop goes through the smaller of the two and looks up in the larger one. With a question of 3 words and a document of 200, three look-ups are enough.</p>
<h3>Who knows what number 17 means</h3>
{note('Keep the vocabulary mapping (word to position) with your data, versioned. A different tokenizer or model means different positions, and old sparse vectors stop matching new questions.', 'warn')}
<p>This warning is worth a story. A team trained its own list of words, alphabetically, from all documents. A year later new documents were added, and the list was created anew. A new word at the beginning of the alphabet moved all the others by one place. From this day on &ldquo;refund&rdquo; was number 18, but in the old vectors it was still under 17, and 17 now meant &ldquo;refrigerator&rdquo;. No error message appeared. The search only became stranger every day.</p>
<p>So never number a list anew. Add new words at the end. If you use a ready-made model such as SPLADE, its vocabulary is fixed, and this problem does not arise as long as you do not change the model.</p>
<h3>Do you need sparsevec at all</h3>
<p>PostgreSQL has had its own full text search for a long time, with the type <code>tsvector</code>. It divides texts into words, reduces them to their stem and finds exact matches quickly. For many applications this is sufficient, and the next chapter uses it. You need sparsevec when you want to work with learned weights, or when you want to have BM25 exactly as the formula says, which the built-in search does not offer.</p>
<p>A wrong belief that you often read: sparse vectors are the old technique and dense ones the new. In fact the two see different things. In tests with many different collections, sometimes one is ahead and sometimes the other, and both together are nearly always better than either alone.</p>
''', kw=['sparsevec', 'sparsevec_ip_ops', 'HNSW sparse', 'vocabulary mapping', 'pgvector sparse'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From zeros to decisions</h3>
<p>At first it is a relief that a vector can also be read. You see the words, you see the weights, and you understand why something was found. Use this whenever a result surprises you. Print the common places of question and document, and in most cases the reason is right there.</p>
<p>Later you will meet the finer questions. How many weights do I keep per text. Is the expansion worth it, or does it bring in words that lead astray. If &ldquo;apple&rdquo; also switches on &ldquo;fruit&rdquo;, this is good for a recipe page and bad for a computer shop.</p>
{ladder(
    '<p>A weight for each important word, zero for the rest.</p>',
    '<p>BM25 as sparse vectors, inner product scoring.</p>',
    '<p>SPLADE, ELSER, BGE-M3 sparse output, sparsevec with HNSW.</p>',
    '<p>Vocabulary versioning, pruning to the top weights, multilingual sparse models, latency tuning.</p>')}
{grow('Explain a sparse vector.', 'Store and search sparse vectors in pgvector.', 'Run learned sparse retrieval in production.')}
<h3>Refund and policy</h3>
<p>In the exercise the question has the places 17 and 342. Work out in your head which document must win before you press the button. Document 1 has both places. Then write the sorting with the right operator.</p>
{pglab('Best match for two words', 'The <code>docs</code> table from lesson 4 exists. Return the <b>id</b> and <b>body</b> of the <b>2</b> rows with the highest inner product with the query <code>{17:1,342:1}/10000</code>, best first.',
       "SELECT id, body FROM docs ORDER BY id LIMIT 2;",
       "SELECT id, body FROM docs ORDER BY terms <#> '{17:1,342:1}/10000' LIMIT 2;",
       setup_sql=SPSQL.split('-- HNSW works')[0], hint='Order by terms &lt;#&gt; the query, ascending, because &lt;#&gt; is the negative inner product.')}
<h3>Look into a real model</h3>
<p>The most interesting part of the lab is not the ranking but the words themselves. Print the ten heaviest words that the model has given to one of your chunks, and mark those that do not appear in the text. This way you see with your own eyes what expansion is.</p>
{lab('Sparse vectors from a real model', 'In your lab, use a learned sparse model (for example the sparse output of BGE-M3) on 200 chunks. Keep the top 100 weights per chunk, store them as sparsevec with an HNSW index, and compare the top 3 for 20 questions with your dense search.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>A sparse vector has a place for every word, and nearly all of them are zero. It can be read, and it keeps exact words, numbers and names that dense vectors blur. BM25 is the inner product of two such vectors. Learned models such as SPLADE set better weights and add related words, and for this they need a neural network. pgvector stores them as sparsevec. The list of words must never be numbered anew.</p>
{recap([
    '<b>Sparse</b>: one slot per word, almost all zero, readable.',
    '<b>BM25</b> is a sparse inner product of document weights and query ones.',
    '<b>Learned sparse</b> (SPLADE, ELSER, BGE-M3) adds related words.',
    '<b>pgvector</b>: sparsevec {i:w}/dims, 8 &times; nnz + 16 bytes, HNSW up to 1,000 non zero, &lt;#&gt;.',
    '<b>Keep</b> the vocabulary mapping versioned with the data.'],
    'Hybrid search and ranking 1.2: hybrid search.')}
{files('Two tasks: sparse inner product, and turning word weights into sparsevec text.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'A sparse vector has', ['No zeros', 'Mostly zeros, a few non zero weights', 'Only ones', 'Random numbers'], 1, 'Few slots used.', 'One slot per word.')
K.quiz('e', 'Which is good at exact names and product codes?', ['Dense only', 'Sparse (keyword) vectors', 'Neither', 'Images'], 1, 'Exact words.', 'Dense vectors can blur rare names.')
K.quiz('e', 'SPLADE is', ['A database', 'A learned sparse retrieval model', 'A file format', 'A distance'], 1, '2021.', 'Built on BERT.')
K.quiz('m', 'The inner product of {1:2,3:1} and {3:4,5:1} is', ['8', '4', '2', '0'], 1, 'Shared slot 3.', '1 &times; 4.')
K.quiz('m', 'Expansion in learned sparse models means', ['Making vectors longer', 'Adding related words the text did not contain', 'Compressing', 'Translating'], 1, 'Vocabulary gap.', 'Refund can match money back.')
K.quiz('m', 'Bytes for a sparsevec with 120 non zero values?', ['136', '976', '960', '1,016'], 1, '8 &times; 120 + 16.', '976.')
K.quiz('m', 'Max non zero elements for an HNSW index on sparsevec?', ['100', '1,000', '16,000', 'No limit'], 1, 'Index limit.', 'Storage allows 16,000.')
K.quiz('h', 'Why is BM25 a sparse inner product?', ['It is not', 'Document slots hold BM25 term weights, query slots hold ones, and summing the products of shared slots gives the score', 'Because of cosine', 'Because of HNSW'], 1, 'Sum over shared words.', 'The same machinery as vectors.')
K.quiz('h', 'You switch tokenizers. Old sparse vectors', ['Still match', 'Stop matching, because word positions changed', 'Become dense', 'Get faster'], 1, 'Vocabulary mapping.', 'Re-encode everything.')
K.quiz('h', 'BGE-M3 can output', ['Only dense', 'Dense, sparse and multi vector representations', 'Only images', 'Only BM25'], 1, 'Three kinds.', '2024.')
K.quiz('x', 'Interview: users search part numbers like XJ-4471 and dense RAG misses them. Fix?', ['Bigger embedding model', 'Add sparse or keyword retrieval (BM25 or learned sparse) and combine it with dense search, checking that the tokenizer keeps codes intact', 'Lower temperature', 'More chunks'], 1, 'Exact match.', 'Hybrid search is next.')

K.calc('e', 'Sparsevec with 50 non zero values: bytes?', '416', '8 &times; 50 + 16.', ['400.', 'Add 16.', eq('416 bytes')], check=416)
K.calc('e', 'Dense vector of 30,000 floats: bytes (4 &times; d + 8)?', '120008', 'Multiply.', ['4 &times; 30,000 = 120,000.', 'Add 8.', eq('120,008 bytes')], check=120008)
K.calc('m', 'Inner product of {2:1.5,7:2} and {2:2,9:3}?', '3', 'Shared slot 2.', ['Only slot 2 is shared.', '1.5 &times; 2.', eq('3')], check=3)
K.calc('m', 'Query ones on slots 17 and 900, doc weights 1.0 and 0.7. Score?', '1.7', 'Add.', ['1 &times; 1.0.', '1 &times; 0.7.', eq('1.7')], check=1.7, tol=0.001)
K.calc('h', 'Sparse vector saving against 30,000 floats with 50 non zero? Times smaller, 1 decimal.', '288.5', '120,008 / 416.', ['Dense 120,008 bytes.', 'Sparse 416 bytes.', eq('288.5 times')], check=round(120008 / 416, 1), tol=0.05)
K.calc('h', 'BM25 idf with N = 3 and df = 2: ln(1 + (N - df + 0.5) / (df + 0.5)), 4 decimals.', '0.47', 'Lucene style idf.', ['(3 - 2 + 0.5) = 1.5.', '1.5 / 2.5 = 0.6.', eq('ln(1.6) = 0.4700')], check=0.47, tol=0.0005)

K.assign('spip', 'e', 'Sparse inner product',
         '<p>Write <code>sparse_ip(a, b)</code> where a and b are dicts from slot to weight. Return the sum of a[i] &times; b[i] over slots in both, rounded to 4 decimals.</p>',
         '''
def sparse_ip(a, b):
    # your code here
    pass
''', [('sparse_ip({1: 2, 3: 1}, {3: 4, 5: 1})', 4), ('sparse_ip({17: 1.2, 900: 0.4}, {17: 1, 900: 1})', 1.6), ('sparse_ip({}, {1: 1})', 0)],
         '''
def sparse_ip(a, b):
    small, big = (a, b) if len(a) <= len(b) else (b, a)
    return round(sum(v * big.get(i, 0) for i, v in small.items()), 4)
''', 'Loop over the smaller dict and use get on the other.', '<p>The same trick search engines use: touch only shared slots.</p>')
K.assign('spfmt', 'm', 'Word weights to sparsevec text',
         '<p>Write <code>to_sparsevec(weights, vocab, dims)</code>. weights maps words to weights. vocab maps words to positions starting at 1. Skip words not in vocab. Return text like <code>{3:0.5,10:1.2}/dims</code> with positions in increasing order and values written with <code>f"{v:g}"</code>.</p>',
         '''
def to_sparsevec(weights, vocab, dims):
    # your code here
    pass
''', [('to_sparsevec({"refund": 1.2, "time": 0.5, "zzz": 9}, {"time": 3, "refund": 10}, 50)', '{3:0.5,10:1.2}/50'), ('to_sparsevec({}, {}, 5)', '{}/5')],
         '''
def to_sparsevec(weights, vocab, dims):
    pairs = sorted((vocab[w], v) for w, v in weights.items() if w in vocab)
    return "{" + ",".join(f"{i}:{v:g}" for i, v in pairs) + "}/" + str(dims)
''', 'Build (position, weight) pairs, sort, then join.', '<p>This is how you load learned sparse output into pgvector.</p>')

K.must('Sparse', 'One slot per vocabulary word, almost all zero. Readable, exact on words, names and codes.')
K.must('BM25', 'Document BM25 weights times query ones, summed over shared words, is the BM25 score.')
K.must('Learned', 'SPLADE (2021), ELSER, BGE-M3 sparse output: learned weights plus expansion to related words.')
K.must('pgvector', 'sparsevec {i:w}/dims, positions from 1, 8 &times; nnz + 16 bytes, HNSW with sparsevec_ip_ops up to 1,000 non zero.')
K.must('Care', 'Version the vocabulary mapping. Changing tokenizer or model means re-encoding every document.')

T = K.topic(
    slug='rg-sparse', topic='rg-sparse', step=(1, 'Two kinds of search, together', 'rg-h1', 'Sparse vectors and hybrid search that combines keyword and meaning.', 'Hybrid search and ranking'),
    title='Sparse vectors and learned keywords', short='Sparse vectors', badge='1.1', minutes=45,
    lead='How sparse vectors give each word its own weight, why BM25 is a sparse inner product, how learned sparse models such as SPLADE add related words, and how to store, index and search sparse vectors in pgvector.',
    desc='sparse vectors, dense versus sparse, BM25 sparse, inner product, SPLADE, ELSER, BGE-M3, learned sparse retrieval, term expansion, sparsevec, sparsevec_ip_ops, vocabulary',
    summary='Sparse vectors, BM25 as an inner product, SPLADE style expansion and sparsevec in pgvector.',
    keywords=['sparse', 'SPLADE', 'BM25', 'sparsevec', 'learned sparse'],
    recap='<p>Sparse vectors keep exact words. Learned ones add related words. Both pair well with dense search.</p>',
    added='2026-12-07')
