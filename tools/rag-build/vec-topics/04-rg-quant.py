# Inside vector search 2.1: quantisation. Checked against Jegou, Douze and Schmid 2011 (product quantization for nearest
# neighbor search, IEEE TPAMI), Kusupati et al. 2022 (Matryoshka Representation Learning, NeurIPS), the OpenAI
# text-embedding-3 announcement (January 2024, dimensions parameter), the Cohere embed v3 int8 and binary embedding
# types, the FAISS wiki (IndexScalarQuantizer, IndexPQ, IndexIVFPQ) and the pgvector README (halfvec with 2 bytes per
# element, bit type, binary_quantize, expression indexes on halfvec and bit, re-ranking with a subquery, subvector,
# index limits 2,000 dimensions for vector, 4,000 for halfvec, 64,000 for bit, storage 4 x dims + 8 bytes for vector,
# 2 x dims + 8 for halfvec, dims / 8 + 8 for bit), checked by running the SQL below in PGlite with pgvector 0.8.7.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from rgkit import see, ts, pg, pglab, lab

chapter('rg-quant')
K = Kit()

K.code('scalar', r'''
# Scalar quantisation to int8: four times smaller, and the ranking barely changes
import numpy as np

rng = np.random.default_rng(3)
data = rng.normal(size=(4000, 128)).astype(np.float32)
queries = rng.normal(size=(30, 128)).astype(np.float32)

lo, hi = data.min(axis=0), data.max(axis=0)          # one range per dimension, learned from the data
scale = (hi - lo) / 255
codes = np.round((data - lo) / scale).astype(np.uint8)  # 1 byte per number
rebuilt = codes * scale + lo

def top10(base, q):
    return set(np.argsort(((base - q) ** 2).sum(1))[:10].tolist())

recall = np.mean([len(top10(data, q) & top10(rebuilt, q)) / 10 for q in queries])
print("float32 size:", data.nbytes // 1024, "KiB")
print("int8 size:   ", codes.nbytes // 1024, "KiB")
print("largest change in any number:", round(float(np.abs(rebuilt - data).max()), 4))
print("recall@10 of int8 search against float32 search:", round(float(recall), 3))
''', long=True)

K.code('binary', r'''
# Binary quantisation: keep only the sign, search with Hamming distance, then re-rank with the full vectors
import numpy as np

rng = np.random.default_rng(5)
centres = rng.normal(size=(50, 384))                   # real embeddings form topic groups, so do these
data = (centres[rng.integers(0, 50, 5000)] + rng.normal(scale=0.5, size=(5000, 384))).astype(np.float32)
data /= np.linalg.norm(data, axis=1, keepdims=True)
queries = data[rng.choice(5000, 30, replace=False)] + rng.normal(scale=0.02, size=(30, 384))

bits = data > 0                                        # 384 bits = 48 bytes instead of 1,536 bytes

def exact(q):
    return np.argsort(-(data @ q))[:10]

def binary_rerank(q, shortlist):
    ham = (bits != (q > 0)).sum(1)                     # Hamming distance: count differing bits
    cand = np.argsort(ham, kind="stable")[:shortlist]  # cheap first pass over bits
    return cand[np.argsort(-(data[cand] @ q))[:10]]    # exact scores for the shortlist only

for shortlist in [10, 40, 100]:
    r = np.mean([len(set(exact(q)) & set(binary_rerank(q, shortlist))) / 10 for q in queries])
    label = "binary only" if shortlist == 10 else f"binary + re-rank {shortlist}"
    print(f"{label:22s} recall@10 = {r:.3f}")
print("memory per vector:", data[0].nbytes, "bytes as float32,", 384 // 8, "bytes as bits")
''', long=True)

K.code('pq', r'''
# Product quantisation: split each vector into parts and store, for each part, the id of its nearest small centroid
import numpy as np

rng = np.random.default_rng(7)
d, m, ks = 16, 4, 16                    # 16 numbers, 4 parts of 4 numbers, 16 centroids per part
data = rng.normal(size=(3000, d)).astype(np.float32)
sub = d // m

books, codes = [], np.zeros((3000, m), dtype=np.uint8)
for j in range(m):
    part = data[:, j * sub:(j + 1) * sub]
    cen = part[rng.choice(3000, ks, replace=False)]
    for _ in range(8):                  # a few k-means rounds per part
        lab = np.argmin(((part[:, None] - cen[None]) ** 2).sum(-1), axis=1)
        cen = np.array([part[lab == c].mean(0) if (lab == c).any() else cen[c] for c in range(ks)])
    books.append(cen)
    codes[:, j] = lab

def pq_dist(q):
    tables = [((books[j] - q[j * sub:(j + 1) * sub]) ** 2).sum(1) for j in range(m)]  # m small lookup tables
    return sum(tables[j][codes[:, j]] for j in range(m))

q = rng.normal(size=d)
true10 = set(np.argsort(((data - q) ** 2).sum(1))[:10].tolist())
pq100 = np.argsort(pq_dist(q))[:100]
print("bytes per vector:", data[0].nbytes, "as float32,", m, "as PQ codes")
print("true top 10 inside the PQ top 100:", len(true10 & set(pq100.tolist())), "of 10")
''', long=True)

K.code('memory', r'''
# Memory for 10 million vectors of 1,024 numbers in each format (pgvector adds 8 bytes per value)
n, d = 10_000_000, 1024
formats = [("vector (float32)", 4 * d + 8), ("halfvec (float16)", 2 * d + 8),
           ("int8 scalar", d + 8), ("bit (binary)", d // 8 + 8), ("vector, 256 dims (Matryoshka)", 4 * 256 + 8)]
for name, per in formats:
    print(f"{name:30s} {per:5d} bytes each, {n * per / 2**30:6.1f} GiB in all")
''')

BQ_TS = '''// Binary quantisation and Hamming distance, the cheap first pass of a two step search
const quantise = (v: number[]): number[] => v.map((x) => (x > 0 ? 1 : 0));
const hamming = (a: number[], b: number[]): number => a.reduce((s, bit, i) => s + (bit !== b[i] ? 1 : 0), 0);

const docs: Record<string, number[]> = {
  cat: [0.8, -0.2, 0.5, -0.7, 0.1, 0.3],
  kitten: [0.7, -0.1, 0.6, -0.6, 0.2, 0.2],
  truck: [-0.5, 0.9, -0.4, 0.3, -0.8, 0.1],
};
const q = [0.75, -0.3, 0.4, -0.5, 0.05, 0.4];
const qb = quantise(q);
for (const [name, v] of Object.entries(docs)) {
  console.log(name, quantise(v).join(""), "hamming", hamming(qb, quantise(v)));
}'''

BIGQ = '''
SELECT setseed(0.5);
CREATE TABLE big AS
SELECT i AS id, (SELECT array_agg(random() - 0.5)::vector(64) FROM generate_series(1, 64) WHERE i > 0) AS embedding
FROM generate_series(1, 5000) AS i;
'''

SIZES = '''-- How many bytes does one 8 number value take in each type?
SELECT pg_column_size('[1,2,3,4,5,6,7,8]'::vector)  AS vector_bytes,
       pg_column_size('[1,2,3,4,5,6,7,8]'::halfvec) AS halfvec_bytes,
       pg_column_size(binary_quantize('[1,2,3,4,5,6,7,8]'::vector)) AS bit_bytes;

-- binary_quantize keeps one bit per number: 1 when the number is above zero
SELECT binary_quantize('[0.3,-0.2,0.9,-0.4]'::vector) AS bits;

-- Shorter Matryoshka style vectors: keep the first numbers, then normalise again
SELECT subvector('[3,4,5,6]'::vector, 1, 2) AS first_two,
       l2_normalize(subvector('[3,4,5,6]'::vector, 1, 2)) AS first_two_normalised;'''

RERANK = '''-- An index on the bits only: 8 bytes per row instead of 256
CREATE INDEX big_bq ON big USING hnsw ((binary_quantize(embedding)::bit(64)) bit_hamming_ops);

-- Step 1: 40 candidates by Hamming distance on bits. Step 2: re-rank them with the full vectors.
CREATE TABLE twostep AS
SELECT id FROM (
  SELECT id, embedding FROM big
  ORDER BY binary_quantize(embedding)::bit(64) <~> binary_quantize((SELECT embedding FROM big WHERE id = 7))
  LIMIT 40
) candidates
ORDER BY embedding <-> (SELECT embedding FROM big WHERE id = 7)
LIMIT 10;

-- The exact top 10, for comparison
CREATE TABLE exact AS
SELECT id FROM big ORDER BY embedding <-> (SELECT embedding FROM big WHERE id = 7) LIMIT 10;

SELECT count(*) AS found_of_10 FROM twostep JOIN exact USING (id);'''

HALF = '''-- Keep full vectors in the table, but index them as halfvec to halve the index size
CREATE INDEX big_half ON big USING hnsw ((embedding::halfvec(64)) halfvec_l2_ops);

-- The query must use the same expression so PostgreSQL can use the index
EXPLAIN (COSTS OFF)
SELECT id FROM big ORDER BY embedding::halfvec(64) <-> (SELECT embedding FROM big WHERE id = 7)::halfvec(64) LIMIT 5;'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'Why shrink vectors', f'''
{talk('A single embedding of 1,024 numbers takes about four kilobytes. That sounds tiny. Now multiply by ten million chunks of documents: forty gigabytes, before any index. Graph indexes like HNSW want to sit in memory, and memory is the expensive part of a server. Quantisation means storing each number with fewer bits. Think of a photo saved at lower quality: the file gets much smaller and you can still tell who is in it. With vectors, the question is how much the ranking changes. Usually far less than you would fear, and a quick re-rank with the full numbers fixes most of the rest.')}
{wwh('Quantisation stores each vector with fewer bits: float16, int8, a single bit per number, or short codes from product quantisation.',
     'Memory and disk shrink by 2 to 32 times or more, more vectors fit in RAM, and distance maths gets faster.',
     'Map every number (or group of numbers) to a smaller code, search on the codes, then optionally re-rank the best candidates with the original vectors.')}
{scene('photos on a phone', '<p>Your phone keeps a small thumbnail of every photo so the gallery scrolls fast. When you tap a thumbnail, it opens the full photo. Binary search with re-ranking works the same way: scan the small codes quickly, then open the full vectors for the shortlist only.</p>')}
{viz('rgquant')}
''', kw=['quantisation', 'quantization', 'memory', 'compression', 'float16', 'int8', 'binary'])

K.lesson('scalar', 'Scalar quantisation: float16 and int8', f'''
{talk('The simplest trick is to keep every number but store it in a smaller type. float16, which pgvector calls halfvec, uses two bytes instead of four and keeps about three significant digits, which is plenty for embeddings. int8 goes further: learn the smallest and largest value, split that range into 256 steps, and store the step number in one byte. That is four times smaller than float32. The program quantises four thousand random vectors to int8 and measures how often the top ten results stay the same.')}
{fx('int8 scalar quantisation of one number', 'code = round((x - min) / (max - min) &times; 255),   x&#770; = min + code &times; (max - min) / 255', 'min and max are learned per dimension (or per vector) from the data.', key=True)}
{run('scalar')}
{table(['Format', 'Bytes per number', 'Smaller than float32', 'Typical effect on ranking'], [
    ['float32 (vector)', '4', '1 times', 'The reference'],
    ['float16 (halfvec)', '2', '2 times', 'Almost no change'],
    ['int8', '1', '4 times', 'Small loss, often under a percent of recall'],
    ['1 bit (binary)', '1/8', '32 times', 'Large loss alone, small after re-ranking']])}
''', kw=['scalar quantization', 'int8', 'float16', 'halfvec', 'min max', 'range'])

K.lesson('binary', 'Binary quantisation and re-ranking', f'''
{talk('Binary quantisation is the extreme: keep only whether each number is above zero. A vector of 1,024 numbers becomes 1,024 bits, which is 128 bytes. Comparing two bit strings is very fast: count the positions where they differ. That count is the Hamming distance. On its own it is a rough guide. The trick is two steps. First, use the bits to pick a shortlist, say a hundred candidates. Then compute the real distance for those hundred with the full vectors and keep the best ten. The program shows recall climbing from about a third to almost all of the true ten as the shortlist grows. The SQL example below uses only 64 numbers of random data, so its two step search finds fewer of the true ten, which shows why binary codes suit long vectors. It works best for long vectors from models trained with this in mind, which several embedding providers now offer directly.')}
{run('binary')}
{ts('binary_quantise.ts', BQ_TS, {2: 'One bit per number: 1 above zero, 0 otherwise.', 3: 'Hamming distance counts the bits that differ.', 13: 'kitten shares almost every bit with the question, truck almost none.'})}
{note('Binary codes keep the direction of a vector only roughly. They suit vectors with hundreds or thousands of dimensions. On 8 or 16 numbers too much is lost.', 'tip')}
''', kw=['binary quantization', 'Hamming distance', 're-ranking', 'shortlist', 'bit', 'two step search'])

K.lesson('pq', 'Product quantisation', f'''
{talk('Product quantisation, PQ, was published by Jégou, Douze and Schmid in 2011 and powers billion scale search in FAISS. Cut each vector into m parts. For each part, run k-means and learn, say, 256 small centroids. Now store a vector as m one byte numbers: for each part, which centroid is nearest. A 1,024 number vector cut into 64 parts takes 64 bytes instead of 4,096. To search, build m small tables of distances from the question part to every centroid, then add up table entries for each stored code. No vector is ever rebuilt in full.')}
{steps('PQ in four steps', [
    'Split every vector into m equal parts.',
    'Train k-means on each part separately, 256 centroids per part is common.',
    'Store every vector as m centroid ids, one byte each.',
    'At query time, build m distance tables and sum the looked up entries for each code.'])}
{fx('PQ memory per vector', 'bytes = m &times; log<sub>2</sub>(k*) / 8', 'm parts, k* centroids per part. With k* = 256, one byte per part.')}
{run('pq')}
{deep('Optimised PQ and IVFPQ', '<p>Plain PQ treats every part the same. Optimised PQ (Ge and others, 2013) rotates the vectors first so the parts carry balanced information. IVFPQ puts PQ codes inside IVF lists, and many systems store PQ codes for a fast first pass and the full vectors on disk for re-ranking, which is how DiskANN style systems keep billions of vectors on a single machine.</p>')}
''', kw=['product quantization', 'PQ', 'codebook', 'subvectors', 'IVFPQ', 'FAISS', 'distance tables'])

K.lesson('pgvector', 'Quantisation in pgvector', f'''
{talk('pgvector gives you three tools. The halfvec type stores two bytes per number and its index supports up to 4,000 dimensions, double the 2,000 of the plain vector index. The bit type with binary_quantize gives one bit per number and Hamming distance with the &lt;~&gt; operator. And expression indexes let you keep full vectors in the table while the index stores the smaller form. The second example builds an index on the bits, takes forty candidates, re-ranks them with the full vectors and counts how many of the true ten it found. Press Step to watch it.')}
{pg('Sizes, bits and shorter vectors', SIZES, {2: 'vector: 4 bytes per number plus an 8 byte header.', 3: 'halfvec: 2 bytes per number plus 8.', 4: 'bit: 1 byte for 8 bits plus 8.', 7: 'Positive numbers become 1, others 0.', 10: 'subvector keeps the first numbers. Normalise again before cosine search.'})}
{pg('Binary first pass, full re-rank', RERANK, {2: 'Expression index on the bits of each embedding.', 7: 'Hamming distance on 64 bits picks 40 candidates.', 10: 'Real L2 distance re-ranks those 40.', 18: 'How many of the true 10 the two step search found.'}, setup_sql=BIGQ)}
{pg('A halfvec index over full vectors', HALF, {2: 'The table keeps float32. Only the index uses float16.', 6: 'Cast the column and the question the same way so the plan uses big_half.'}, setup_sql=BIGQ)}
{note('The query must repeat the exact expression of the index, including the cast and its size, or PostgreSQL will not use the index. Check with EXPLAIN.', 'warn')}
''', kw=['halfvec', 'bit', 'binary_quantize', 'bit_hamming_ops', 'expression index', 'subvector', 're-rank'])

K.lesson('matryoshka', 'Shorter vectors: Matryoshka embeddings', f'''
{talk('Another way to save space is to keep fewer numbers. Matryoshka Representation Learning, from Kusupati and others in 2022, trains a model so that the first 64, 128 or 256 numbers of an embedding are already a useful embedding on their own, like nesting dolls. OpenAI’s text-embedding-3 models, released in January 2024, accept a dimensions setting for this, and many open models do the same. Cut the vector, normalise it again, and you have a smaller vector for a first pass. Only cut vectors from models trained this way: cutting an ordinary embedding throws away meaning at random.')}
{run('memory')}
{versus('Which saving to use', ['Method', 'Saving', 'Cost', 'Best for'], [
    ['halfvec', '2 times', 'Almost none', 'Default choice for large tables in pgvector'],
    ['int8', '4 times', 'Small recall loss', 'Vector databases with built in scalar quantisation'],
    ['Binary + re-rank', '32 times for the index', 'A second pass', 'Long vectors, very large collections'],
    ['PQ', '16 to 64 times', 'Training, lower recall', 'Billion scale in FAISS style systems'],
    ['Matryoshka cut', 'Depends on length kept', 'Needs a Matryoshka model', 'Fast first pass, cheaper storage']],
    'Start with halfvec. Measure recall before and after every saving.')}
{see('genai', 'ga-vectordb', 'Generative AI: vector databases', 'How the vector database fits into a RAG application.')}
''', kw=['Matryoshka', 'dimensions', 'text-embedding-3', 'truncation', 'shorter embeddings', 'normalise'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Beginners understand the photo thumbnail idea. Intermediate learners switch to halfvec and try binary search with a re-rank. Professionals measure recall for every format and pick the cheapest one that meets the target. Experts combine PQ, re-ranking from disk and Matryoshka models to serve billions of vectors.')}
{ladder(
    '<p>Store numbers with fewer bits, check the answers still look right.</p>',
    '<p>halfvec, int8, binary_quantize and Hamming distance with a re-rank step.</p>',
    '<p>Expression indexes, recall measured per format, shortlist size tuned.</p>',
    '<p>PQ and OPQ, IVFPQ, disk based re-ranking, Matryoshka first passes.</p>')}
{grow('Explain why smaller numbers save memory.', 'Use halfvec and binary re-ranking in pgvector.', 'Design a compressed index for billions of vectors.')}
{pglab('Re-rank a binary shortlist', 'Return the <b>id</b> of the <b>5</b> rows nearest to row 7 by L2 distance, but only among the <b>20</b> rows whose <code>binary_quantize(embedding)::bit(64)</code> is closest to row 7’s by Hamming distance <code>&lt;~&gt;</code>. Nearest first.',
       "SELECT id FROM big ORDER BY embedding <-> (SELECT embedding FROM big WHERE id = 7) LIMIT 5;",
       """SELECT id FROM (
  SELECT id, embedding FROM big
  ORDER BY binary_quantize(embedding)::bit(64) <~> binary_quantize((SELECT embedding FROM big WHERE id = 7))
  LIMIT 20
) c
ORDER BY embedding <-> (SELECT embedding FROM big WHERE id = 7)
LIMIT 5;""", setup_sql=BIGQ, hint='A subquery with LIMIT 20 ordered by Hamming distance, then an outer ORDER BY with &lt;-&gt; and LIMIT 5.')}
{lab('Measure the saving on your lab', 'In your Docker lab, store 100,000 embeddings from your local model in a vector column. Build one HNSW index on the column and one on <code>embedding::halfvec</code>. Compare their sizes with <code>pg_relation_size</code> and their recall@10 on 50 questions.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Quantisation</b> stores fewer bits per number to save memory and time.',
    '<b>halfvec</b> halves size with almost no loss. <b>int8</b> saves 4 times.',
    '<b>Binary</b> saves 32 times. Use it for a shortlist, then re-rank with full vectors.',
    '<b>PQ</b> stores each vector as a few centroid ids, for billion scale search.',
    '<b>Matryoshka</b> models let you cut vectors short. Always measure recall.'],
    'Inside vector search 2.2: benchmarks and recall.')}
{files('Two tasks: int8 quantisation of a vector, and Hamming distance between bit strings.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What does quantisation do to a vector?', ['Adds numbers', 'Stores its numbers with fewer bits', 'Sorts it', 'Encrypts it'], 1, 'Smaller.', 'Less memory per number.')
K.quiz('e', 'How many bytes does halfvec use per number?', ['1', '2', '4', '8'], 1, 'Half of float32.', 'float16.')
K.quiz('e', 'binary_quantize turns a number into 1 when', ['It is above zero', 'It is below zero', 'It is even', 'Always'], 0, 'Sign.', 'Otherwise 0.')
K.quiz('m', 'The Hamming distance between 1010 and 1001 is', ['0', '1', '2', '4'], 2, 'Count differences.', 'Last two bits differ.')
K.quiz('m', 'Why re-rank after a binary search?', ['To save memory', 'Bits are rough, the full vectors fix the order of the shortlist', 'For style', 'It is required by SQL'], 1, 'Accuracy.', 'Cheap first pass, exact second pass.')
K.quiz('m', 'int8 is how many times smaller than float32?', ['2', '4', '8', '32'], 1, '1 byte against 4.', 'Four times.')
K.quiz('m', 'pgvector’s HNSW index on halfvec supports up to', ['2,000 dimensions', '4,000 dimensions', '64,000 dimensions', '16 dimensions'], 1, 'Double vector.', 'vector indexes stop at 2,000.')
K.quiz('h', 'In product quantisation with 32 parts and 256 centroids each, a vector takes', ['32 bytes', '256 bytes', '8 bytes', '1,024 bytes'], 0, 'One byte per part.', 'log2(256) = 8 bits.')
K.quiz('h', 'An index is on (embedding::halfvec(64)). Which ORDER BY can use it?', ['embedding &lt;-&gt; q', 'embedding::halfvec(64) &lt;-&gt; q::halfvec(64)', 'embedding::vector &lt;-&gt; q', 'Any'], 1, 'Same expression.', 'Check with EXPLAIN.')
K.quiz('h', 'Cutting an ordinary (not Matryoshka) embedding to its first 128 numbers', ['Works the same', 'Throws away meaning unpredictably', 'Improves it', 'Is illegal'], 1, 'Training.', 'Only Matryoshka trained models keep meaning in the first numbers.')
K.quiz('x', 'Interview: 50 million vectors of 1,536 numbers do not fit in RAM for HNSW. Plan?', ['Buy a bigger server only', 'Measure recall, then index as halfvec or binary with a re-rank step, or use a Matryoshka cut for a first pass, and keep full vectors on disk', 'Drop half the data', 'Use LIKE'], 1, 'Compress and re-rank.', 'Always measure recall per option.')

K.calc('e', 'Bytes for one float32 vector of 768 numbers (ignore headers)?', '3072', '4 bytes each.', ['768 numbers.', '4 bytes each.', eq('3,072 bytes')], check=3072)
K.calc('e', 'Same vector as halfvec?', '1536', '2 bytes each.', ['768 numbers.', '2 bytes each.', eq('1,536 bytes')], check=1536)
K.calc('m', 'Same vector as bits (bytes)?', '96', '8 bits per byte.', ['768 bits.', 'Divide by 8.', eq('96 bytes')], check=96)
K.calc('m', 'pgvector bit value size for 1,024 dims including the 8 byte header?', '136', 'dims / 8 + 8.', ['1,024 / 8 = 128.', 'Add 8.', eq('136 bytes')], check=136)
K.calc('h', 'PQ with m = 48 parts and 256 centroids: bytes per vector?', '48', 'One byte per part.', ['256 centroids need 8 bits.', '48 parts.', eq('48 bytes')], check=48)
K.calc('h', '10 million vectors of 1,024 floats: GiB as float32 (no headers, 1 GiB = 2^30 bytes)? 1 decimal.', '38.1', 'n &times; d &times; 4.', ['10,000,000 &times; 1,024 &times; 4 = 40,960,000,000 bytes.', 'Divide by 1,073,741,824.', eq('38.1 GiB')], check=round(10_000_000 * 1024 * 4 / 2**30, 1), tol=0.05)

K.assign('int8', 'e', 'Quantise a vector to int8',
         '<p>Write <code>to_int8(v)</code>. Find the largest absolute value m in v. Return each number as <code>round(x / m * 127)</code>. If m is 0, return all zeros.</p>',
         '''
def to_int8(v):
    # your code here
    pass
''', [('to_int8([0.5, -1.0, 0.25])', [64, -127, 32]), ('to_int8([0, 0])', [0, 0]), ('to_int8([2.0, 1.0])', [127, 64])],
         '''
def to_int8(v):
    m = max((abs(x) for x in v), default=0)
    if m == 0:
        return [0 for _ in v]
    return [round(x / m * 127) for x in v]
''', 'Find m with max(abs(x)), then scale and round.', '<p>This is symmetric scalar quantisation with one scale per vector.</p>')
K.assign('hamming', 'm', 'Binary quantise and compare',
         '<p>Write <code>bq_distance(a, b)</code>. Turn each vector into bits (1 when a number is above zero, else 0) and return the number of positions where the bits differ.</p>',
         '''
def bq_distance(a, b):
    # your code here
    pass
''', [('bq_distance([0.3, -0.2, 0.9, -0.4], [0.1, 0.5, 0.7, -0.1])', 1), ('bq_distance([1, 1], [-1, -1])', 2), ('bq_distance([0, 2], [-3, 4])', 0)],
         '''
def bq_distance(a, b):
    return sum((x > 0) != (y > 0) for x, y in zip(a, b))
''', 'Compare x &gt; 0 with y &gt; 0 for each pair.', '<p>Zero counts as 0, the same as pgvector binary_quantize.</p>')

K.must('Why', 'Vectors are large: 4 bytes per number. Quantisation stores fewer bits so more vectors fit in RAM.')
K.must('Scalar', 'halfvec is 2 bytes per number with almost no loss. int8 is 1 byte, 4 times smaller, small recall loss.')
K.must('Binary', 'One bit per number, Hamming distance &lt;~&gt;, 32 times smaller. Always re-rank a shortlist with full vectors.')
K.must('PQ', 'Split into m parts, k-means per part, store m one byte ids, search with distance tables. FAISS IVFPQ.')
K.must('pgvector', 'Expression indexes on embedding::halfvec(n) or binary_quantize(embedding)::bit(n). The query must repeat the expression.')

T = K.topic(
    slug='rg-quant', topic='rg-quant', step=(2, 'Smaller, measured, filtered', 'rg-v2', 'Compress vectors, measure recall and speed, and combine vector search with filters.', 'Inside vector search'),
    title='Quantisation: smaller vectors, same answers', short='Quantisation', badge='2.1', minutes=55,
    lead='How to store embeddings with fewer bits using float16, int8, binary codes and product quantisation, how re-ranking wins back accuracy, and how to use halfvec, bit and expression indexes in pgvector with a live recall check.',
    desc='quantization, quantisation, halfvec, float16, int8, scalar quantization, binary quantization, binary_quantize, Hamming distance, re-ranking, product quantization, PQ, IVFPQ, Matryoshka embeddings, dimensions, pgvector expression index',
    summary='float16, int8, binary and PQ codes, re-ranking a shortlist, Matryoshka cuts, and halfvec and bit indexes in pgvector.',
    keywords=['quantization', 'halfvec', 'binary', 'PQ', 'Matryoshka'],
    recap='<p>Shrink the vectors, keep a re-rank step, and measure recall every time you change the format.</p>',
    added='2026-12-07')
