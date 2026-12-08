# Hybrid search and ranking 5.1: sparse vectors. Checked against Robertson and Zaragoza 2009 (BM25), Formal, Piwowarski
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
{talk('An embedding from a model like embeddinggemma is dense: every one of its 768 numbers is used, and no single number means anything you can read. A sparse vector is the opposite. It has one slot for every word in a vocabulary of tens of thousands, and almost all slots are zero. The few slots that are not zero say exactly which words matter and how much. Keyword search, like BM25 from Foundations, is secretly sparse vector search. Learned sparse models go further and add related words the text did not say, so a question about a refund can match a page about getting money back.')}
{wwh('A sparse vector has thousands of possible slots, one per word or word piece, with only a few non zero weights.',
     'Sparse vectors catch exact words, names, codes and rare terms that dense embeddings blur, and they are easy to read and debug.',
     'Weight words with BM25 or a learned model such as SPLADE, store only non zero slots, and score with an inner product over shared slots.')}
{viz('rgsparse')}
''', kw=['sparse vectors', 'dense vectors', 'vocabulary', 'non zero', 'keyword search'])

K.lesson('bm25', 'BM25 is a sparse vector', f'''
{talk('Write every document as a sparse vector where each word slot holds its BM25 weight, which mixes how often the word appears, how rare it is overall and how long the document is. Write the question as a sparse vector with a one in each of its word slots. Their inner product, adding up the products of matching slots, is exactly the BM25 score. That is why search engines can store BM25 in the same machinery as vectors. The program builds these vectors by hand and prints the sparsevec text that pgvector accepts.')}
{fx('Score as a sparse inner product', 'score(q, d) = &Sigma;<sub>i</sub> q<sub>i</sub> &times; d<sub>i</sub>  (only slots where both are non zero)', 'With BM25 weights in d and ones in q this is the BM25 score.', key=True)}
{run('bm25sparse')}
{see('rag', 'rg-keyword', 'Keyword search and BM25', 'Where the BM25 formula and its k1 and b settings come from.')}
''', kw=['BM25', 'term weights', 'inner product', 'sparse representation', 'inverted index'])

K.lesson('learned', 'Learned sparse: SPLADE, ELSER and BGE-M3', f'''
{talk('Plain BM25 only knows the words that are there. In 2021 Formal, Piwowarski and Clinchant published SPLADE, a model built on BERT that outputs a weight for every word piece in its vocabulary. It learns to raise the weights of important words and also switches on related words that were not in the text, which is called expansion. Elastic offers a similar model called ELSER for Elasticsearch. BGE-M3, from 2024, gives a dense vector, a sparse vector and multi vector outputs from one model. Learned sparse vectors keep the exact match strength of keywords while closing part of the vocabulary gap.')}
{run('expand')}
{versus('Kinds of vectors', ['', 'Dense', 'BM25 sparse', 'Learned sparse'], [
    ['Made by', 'Embedding model', 'Counting words', 'Model like SPLADE or ELSER'],
    ['Size', 'Hundreds to thousands of numbers', 'Few non zero slots', 'Tens to hundreds of non zero slots'],
    ['Strength', 'Meaning, paraphrases', 'Exact words, names, codes', 'Exact words plus related words'],
    ['Weakness', 'Rare names and codes', 'Synonyms', 'Needs a model, language specific'],
    ['Readable', 'No', 'Yes', 'Mostly']],
    'Dense and sparse catch different things. The next chapter combines them.')}
''', kw=['SPLADE', 'ELSER', 'BGE-M3', 'learned sparse', 'expansion', 'vocabulary gap'])

K.lesson('pg', 'Sparse vectors in pgvector', f'''
{talk('pgvector stores sparse vectors in the sparsevec type, written as position colon weight pairs with positions from one, then a slash and the vocabulary size. It stores eight bytes per non zero slot plus sixteen, and HNSW can index sparse vectors with up to a thousand non zero slots. Use the inner product operator, because learned sparse models are trained for it. Press Step to build a small sparse table, index it and search it.')}
{pg('Store, index and search sparse vectors', SPSQL, {2: 'sparsevec(10000): the vocabulary size.', 4: 'Positions are word ids from your tokenizer or model.', 9: 'sparsevec_ip_ops: inner product, the usual choice for sparse.', 12: 'refund time shares both words, so it wins.', 16: 'Only slot 3 is in both: 1 &times; 4 = 4.'})}
{ts('sparse_ip.ts', SP_TS, {4: 'Loop over the smaller map, look up in the bigger one.', 12: '1.2 + 0.4 = 1.6.', 13: 'Eight bytes per non zero slot plus sixteen.'})}
{note('Keep the vocabulary mapping (word to position) with your data, versioned. A different tokenizer or model means different positions, and old sparse vectors stop matching new questions.', 'warn')}
''', kw=['sparsevec', 'sparsevec_ip_ops', 'HNSW sparse', 'vocabulary mapping', 'pgvector sparse'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Beginners know sparse vectors are mostly zeros with a weight per word. Intermediate learners see BM25 as a sparse inner product. Professionals use learned sparse models and store them in sparsevec or a vector database. Experts tune vocabularies, pruning and hybrid weights per language and domain.')}
{ladder(
    '<p>A weight for each important word, zero for the rest.</p>',
    '<p>BM25 as sparse vectors, inner product scoring.</p>',
    '<p>SPLADE, ELSER, BGE-M3 sparse output, sparsevec with HNSW.</p>',
    '<p>Vocabulary versioning, pruning to the top weights, multilingual sparse models, latency tuning.</p>')}
{grow('Explain a sparse vector.', 'Store and search sparse vectors in pgvector.', 'Run learned sparse retrieval in production.')}
{pglab('Best match for two words', 'The <code>docs</code> table from lesson 4 exists. Return the <b>id</b> and <b>body</b> of the <b>2</b> rows with the highest inner product with the query <code>{17:1,342:1}/10000</code>, best first.',
       "SELECT id, body FROM docs ORDER BY id LIMIT 2;",
       "SELECT id, body FROM docs ORDER BY terms <#> '{17:1,342:1}/10000' LIMIT 2;",
       setup_sql=SPSQL.split('-- HNSW works')[0], hint='Order by terms &lt;#&gt; the query, ascending, because &lt;#&gt; is the negative inner product.')}
{lab('Sparse vectors from a real model', 'In your lab, use a learned sparse model (for example the sparse output of BGE-M3) on 200 chunks. Keep the top 100 weights per chunk, store them as sparsevec with an HNSW index, and compare the top 3 for 20 questions with your dense search.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Sparse</b>: one slot per word, almost all zero, readable.',
    '<b>BM25</b> is a sparse inner product of document weights and query ones.',
    '<b>Learned sparse</b> (SPLADE, ELSER, BGE-M3) adds related words.',
    '<b>pgvector</b>: sparsevec {i:w}/dims, 8 &times; nnz + 16 bytes, HNSW up to 1,000 non zero, &lt;#&gt;.',
    '<b>Keep</b> the vocabulary mapping versioned with the data.'],
    'Hybrid search and ranking 5.2: hybrid search.')}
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
    title='Sparse vectors and learned keywords', short='Sparse vectors', badge='5.1', minutes=45,
    lead='How sparse vectors give each word its own weight, why BM25 is a sparse inner product, how learned sparse models such as SPLADE add related words, and how to store, index and search sparse vectors in pgvector.',
    desc='sparse vectors, dense versus sparse, BM25 sparse, inner product, SPLADE, ELSER, BGE-M3, learned sparse retrieval, term expansion, sparsevec, sparsevec_ip_ops, vocabulary',
    summary='Sparse vectors, BM25 as an inner product, SPLADE style expansion and sparsevec in pgvector.',
    keywords=['sparse', 'SPLADE', 'BM25', 'sparsevec', 'learned sparse'],
    recap='<p>Sparse vectors keep exact words. Learned ones add related words. Both pair well with dense search.</p>',
    added='2026-12-07')
