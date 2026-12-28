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
<h3>The small picture on the phone</h3>
<p>Your phone shows 5,000 photographs in a gallery, and you can scroll through them without waiting. That is only possible because the phone does not open the real photographs. For each one it has made a tiny copy, a thumbnail. On the thumbnail you cannot read the text on a sign, but you recognise the beach, the dog and the birthday cake. When you have found the right picture, you tap on it, and only now the large file is opened.</p>
<p>Small copies for searching, and the original for looking closely: this is the whole idea of the chapter.</p>
{scene('photos on a phone', '<p>Your phone keeps a small thumbnail of every photo so the gallery scrolls fast. When you tap a thumbnail, it opens the full photo. Binary search with re-ranking works the same way: scan the small codes quickly, then open the full vectors for the shortlist only.</p>')}
<h3>Why the originals become a burden</h3>
<p>An embedding with 1,024 numbers takes 4 bytes for each number, so about 4 kilobytes. That is as much as two pages of text. For a single chunk nobody cares. With 10 million chunks it is about 40 gigabytes, and for HNSW all of it should be in the main memory, together with the connections of the graph. A server with that much memory costs many times more than one with 16 gigabytes.</p>
<p>The question is therefore how exactly we need to know these numbers. A float32 number has about seven reliable digits. In an embedding you find something like 0.0312745. Would the search find different documents if it said 0.0313 there, or 0.03, or only &ldquo;positive&rdquo;?</p>
<p>Remember what we use the numbers for. We never look at one alone. We add up a thousand products and compare the sums. If each number is a tiny bit wrong, sometimes too large and sometimes too small, then the errors cancel each other for the most part. The order of the results changes surprisingly little. This is why vectors can be stored much more coarsely than you would dare with money or measurements.</p>
<p>Storing numbers with fewer bits is called quantisation.</p>
{wwh('Quantisation stores each vector with fewer bits: float16, int8, a single bit per number, or short codes from product quantisation.',
     'Memory and disk shrink by 2 to 32 times or more, more vectors fit in RAM, and distance maths gets faster.',
     'Map every number (or group of numbers) to a smaller code, search on the codes, then optionally re-rank the best candidates with the original vectors.')}
<h3>See what gets lost</h3>
<p>The animation takes a vector with 8 numbers and stores it in different formats. It starts with int8, where one byte is available for each number. Watch the third step, which turns the small codes back into numbers and shows the largest error.</p>
{viz('rgquant')}
<p>With int8 the largest error was 0.00346, and the memory became four times smaller. Now try the suggestion with the binary format. Only the sign of each number remains, plus or minus. That is brutal, and yet the cosine distance between the original and the rebuilt vector is only 0.148. The arrow still points roughly in the same direction. With float16, the third suggestion, the error is 0.00021, which is practically nothing.</p>
<p>You have now seen the three levels that this chapter covers in detail: halving without any noticeable loss, a quarter with a small loss, and one thirty-second with a large loss that has to be repaired afterwards.</p>
''', kw=['quantisation', 'quantization', 'memory', 'compression', 'float16', 'int8', 'binary'])

K.lesson('scalar', 'Scalar quantisation: float16 and int8', f'''
<h3>Writing prices without the cents</h3>
<p>You make a list of 1,000 prices and leave out the cents. An individual price may now be wrong by up to 50 cents. But if you compare two shopping baskets with 40 items each, you will nearly always still know which one is cheaper. That is how scalar quantisation works. Scalar only means that each number is treated for itself.</p>
<h3>float16: half the size, nearly for free</h3>
<p>A computer has several formats for decimal numbers. The usual one, float32, takes 32 bits. The smaller one, float16, takes 16 bits and has about three reliable digits. So 0.0312745 becomes about 0.03128. For embeddings that is more than enough.</p>
<p>pgvector calls this type <code>halfvec</code>. If you remember only one thing from this chapter, take this: for a large table, halfvec is almost always the right first step. You save half of the memory, and you will hardly be able to measure a difference in the results.</p>
<h3>int8: a ruler with 256 marks</h3>
<p>With one byte you can tell 256 different values apart, the whole numbers from 0 to 255. How do you press a decimal number into that? You look at which values occur at all. Suppose that in some dimension all values lie between −0.5 and 0.5. Then you lay a ruler with 256 marks over this range and write down the number of the nearest mark.</p>
<p>Let us calculate one example. The range is 1.0 wide, so the distance between two marks is 1.0 ÷ 255 = 0.0039. The value 0.2 is 0.7 above the lower end, and 0.7 × 255 = 178.5, rounded to 178 or 179. If we calculate back from 179, we get −0.5 + 179 × 0.0039 = 0.202. The error is 0.002, at most half the distance between two marks.</p>
{fx('int8 scalar quantisation of one number', 'code = round((x - min) / (max - min) &times; 255),   x&#770; = min + code &times; (max - min) / 255', 'min and max are learned per dimension (or per vector) from the data.', key=True)}
<p>The formula says the same thing for any range. The lower and the upper end are not guessed. They are read from the data. That is also the weak spot. If a single vector contains an exceptional value of 8, the ruler has to reach that far, and all normal values are squeezed into a few marks. For this reason many systems leave out the most extreme one percent when they determine the range.</p>
<p>The program does it with 4,000 vectors and compares the search in the codes with the search in the originals.</p>
{run('scalar')}
<p>The size falls from 2,000 to 500 kibibytes. No number is wrong by more than 0.0167. Of the true ten best results, the search with codes finds 98 percent. The 2 percent that are missing are results from places 9 and 10, which had almost the same distance as the eleventh.</p>
<p>These are random vectors, and random vectors are the hardest case, because everything is about equally far away. With real embeddings int8 usually does even better.</p>
{table(['Format', 'Bytes per number', 'Smaller than float32', 'Typical effect on ranking'], [
    ['float32 (vector)', '4', '1 times', 'The reference'],
    ['float16 (halfvec)', '2', '2 times', 'Almost no change'],
    ['int8', '1', '4 times', 'Small loss, often under a percent of recall'],
    ['1 bit (binary)', '1/8', '32 times', 'Large loss alone, small after re-ranking']])}
<p>There is another gain which does not appear in the table. A processor can calculate with small whole numbers faster than with decimal numbers, and more of them fit into its fast internal memory. So the search with int8 is often not only four times smaller, but also two to three times faster.</p>
''', kw=['scalar quantization', 'int8', 'float16', 'halfvec', 'min max', 'range'])

K.lesson('binary', 'Binary quantisation and re-ranking', f'''
<h3>Only plus and minus</h3>
<p>We now go to the extreme. For each number we keep only the answer to one question: is it greater than zero. A vector with 1,024 numbers becomes 1,024 bits, which is 128 bytes, in place of 4,096 bytes. It is 32 times smaller.</p>
<p>To compare two such rows of bits, you count the places where they differ. This is the Hamming distance from the first section. The processor does 64 places in one step, so this comparison is about the fastest thing a computer can do.</p>
<p>The small TypeScript program shows how much information is left in the signs.</p>
{ts('binary_quantise.ts', BQ_TS, {2: 'One bit per number: 1 above zero, 0 otherwise.', 3: 'Hamming distance counts the bits that differ.', 13: 'kitten shares almost every bit with the question, truck almost none.'})}
<p>The question and the cat have exactly the same six signs, so the distance is 0. The truck differs in five of six places. But look at the kitten: it also has distance 0. The bits cannot say whether the cat or the kitten fits better. The rough direction is there, and the fine order is gone.</p>
<h3>Two steps make it good again</h3>
<p>This is where the gallery on the phone returns. You do not demand that the thumbnail decides. You use it to choose a shortlist, and then you open the originals of this shortlist.</p>
<p>Step one: compare the bits of the question with the bits of all documents, or let an index do that, and take the best 100. Step two: read the full vectors of these 100, calculate the exact distances and return the best 10. The second step is called re-ranking or re-scoring. For it you need the originals, but they may lie on the disk, because only 100 of them are read.</p>
<p>The program does this with 5,000 vectors with 384 numbers and tries three lengths of the shortlist.</p>
{run('binary')}
<p>With bits alone only 33 percent of the true ten best are found. That would be useless. With a shortlist of 40 it is already 72 percent, and with 100 it is 99.3 percent. The 100 candidates are 2 percent of all vectors, and only for these the full numbers were needed. The bits did not have to get the order right. They only had to make sure that the good ones were somewhere among the first 100.</p>
<p>In this experiment the documents lie in groups by subject, as real texts do. Within one group they differ only a little, and that is precisely the difference that the bits cannot see. This is why 10 were not enough.</p>
<h3>When it works and when it does not</h3>
<p>Binary codes need long vectors. Each sign is only a vague hint, and you need many hints for a reliable judgement. With 1,024 or more dimensions it works well, with 384 it is possible with a longer shortlist, and with 64 it is poor, as you will see in the SQL lesson.</p>
<p>It also matters whether the model fits. If in some dimension nearly all values are positive, this bit is always 1 and says nothing. Some models were trained so that their signs are well balanced, and their makers mention it in the model card. With other models you have to try it out.</p>
{note('Binary codes keep the direction of a vector only roughly. They suit vectors with hundreds or thousands of dimensions. On 8 or 16 numbers too much is lost.', 'tip')}
''', kw=['binary quantization', 'Hamming distance', 're-ranking', 'shortlist', 'bit', 'two step search'])

K.lesson('pq', 'Product quantisation', f'''
<h3>Describing faces with a catalogue</h3>
<p>The police want to describe a face over the telephone. Nobody dictates every millimetre. There is a catalogue with 256 kinds of noses, 256 kinds of eyes, 256 mouths and 256 chins. The witness says &ldquo;nose 17, eyes 203, mouth 88, chin 5&rdquo;. Four small numbers, and at the other end somebody can put together a face that is quite similar.</p>
<p>Although each part has only 256 variants, there are 256 × 256 × 256 × 256 possible faces, more than four billion. With little memory you can describe very many different things, because the parts can be combined freely.</p>
<p>Product quantisation, PQ for short, does exactly this with vectors. It was published in 2011 by Herv&eacute; J&eacute;gou, Matthijs Douze and Cordelia Schmid.</p>
<h3>How the catalogue is made</h3>
<p>First each vector is cut into parts. A vector with 1,024 numbers may be divided into 64 parts with 16 numbers each. For each part we need a catalogue with 256 typical pieces. We find them with k-means, the same algorithm that made the groups for IVF: for the first part of all vectors it looks for 256 centres, then for the second part, and so on.</p>
<p>Then each vector is stored as a list of catalogue numbers. For each part we note which of the 256 typical pieces resembles it the most. A number between 0 and 255 fits into one byte. So 64 parts give 64 bytes in place of 4,096, and the vector is 64 times smaller.</p>
{steps('PQ in four steps', [
    'Split every vector into m equal parts.',
    'Train k-means on each part separately, 256 centroids per part is common.',
    'Store every vector as m centroid ids, one byte each.',
    'At query time, build m distance tables and sum the looked up entries for each code.'])}
{fx('PQ memory per vector', 'bytes = m &times; log<sub>2</sub>(k*) / 8', 'm parts, k* centroids per part. With k* = 256, one byte per part.')}
<h3>Calculating distances without unpacking</h3>
<p>Now comes the elegant part. You might think that for each comparison the vector has to be put together again from the catalogue. That is not necessary.</p>
<p>When a question arrives, it is cut into parts too. For the first part we calculate its distance to all 256 entries of the first catalogue and write the results into a small table. We do the same for each of the other parts. These are 64 tables with 256 numbers, calculated once per question.</p>
<p>For each stored vector we then only have to look up and add. Its first code is 17, so we read number 17 in the first table. Its second code is 203, so we read number 203 in the second table. After 64 look-ups and 64 additions we have the distance. For a hundred million vectors this is an enormous saving compared with a thousand multiplications each.</p>
{run('pq')}
<p>In the program each vector has 16 numbers, so 64 bytes, and it is stored in 4 bytes. Only 16 catalogue entries per part are used. In spite of this strong compression, all of the true ten best results are among the first 100 of the PQ search. If you then look at these 100 with the full vectors, you have the exact result.</p>
<h3>When you need it</h3>
<p>PQ is a tool for very large collections, from about a hundred million vectors on. It has to be trained, the training has to fit the data, and as with IVF it loses quality when the data changes. For a RAG system with a million chunks it is not worth the effort. There halfvec or the binary method achieves the goal with less trouble. pgvector itself does not offer PQ. You find it in FAISS, Milvus and some other systems.</p>
{deep('Optimised PQ and IVFPQ', '<p>Plain PQ treats every part the same. Optimised PQ (Ge and others, 2013) rotates the vectors first so the parts carry balanced information. IVFPQ puts PQ codes inside IVF lists, and many systems store PQ codes for a fast first pass and the full vectors on disk for re-ranking, which is how DiskANN style systems keep billions of vectors on a single machine.</p>')}
''', kw=['product quantization', 'PQ', 'codebook', 'subvectors', 'IVFPQ', 'FAISS', 'distance tables'])

K.lesson('pgvector', 'Quantisation in pgvector', f'''
<h3>Three tools in one table</h3>
<p>pgvector offers two smaller types. <code>halfvec</code> stores 2 bytes per number. <code>bit</code> stores one bit per number, and the function <code>binary_quantize</code> makes such bits from a vector. The first example shows what this means in bytes.</p>
{pg('Sizes, bits and shorter vectors', SIZES, {2: 'vector: 4 bytes per number plus an 8 byte header.', 3: 'halfvec: 2 bytes per number plus 8.', 4: 'bit: 1 byte for 8 bits plus 8.', 7: 'Positive numbers become 1, others 0.', 10: 'subvector keeps the first numbers. Normalise again before cosine search.'})}
<p>A vector with 8 numbers takes 40 bytes, 32 for the numbers and 8 for the head of the value. As halfvec it takes 24 bytes, and as bits only 9. For such short vectors the head is noticeable. With 1,024 numbers it plays no role.</p>
<p>The third statement shows how to shorten a vector. <code>subvector</code> takes the first two of four numbers, 3 and 4. Then <code>l2_normalize</code> brings the result back to the length 1, and we get 0.6 and 0.8. You need this for the Matryoshka vectors in the next lesson.</p>
<h3>The table keeps the original</h3>
<p>You do not have to decide for one form. PostgreSQL can build an index on the result of a calculation. Such an index is called an expression index. The full vectors stay in the table, and only the index contains the small ones. This is exactly the gallery with thumbnails.</p>
{pg('Binary first pass, full re-rank', RERANK, {2: 'Expression index on the bits of each embedding.', 7: 'Hamming distance on 64 bits picks 40 candidates.', 10: 'Real L2 distance re-ranks those 40.', 18: 'How many of the true 10 the two step search found.'}, setup_sql=BIGQ)}
<p>The inner query works with bits and an index of its own. It brings 40 candidates. The outer query sorts these 40 with the full vectors and keeps 10. At the end the result is compared with the exact one, and 6 of 10 were found.</p>
<p>Why only 6, when the Python example reached 99 percent? The vectors here have only 64 numbers, and they are completely random. 64 signs are too few hints. If you change the 40 to 400 and run the last three steps again, the result becomes much better, because the shortlist is longer. The example is meant to show both things: how the method is written, and that you have to measure before you trust it.</p>
<h3>The mildest version</h3>
<p>If you only want to halve the index, use the same trick with halfvec.</p>
{pg('A halfvec index over full vectors', HALF, {2: 'The table keeps float32. Only the index uses float16.', 6: 'Cast the column and the question the same way so the plan uses big_half.'}, setup_sql=BIGQ)}
<p>The plan shows that the index big_half is used. For that the query has to contain exactly the same expression as the index: <code>embedding::halfvec(64)</code>. If you leave out the cast, or write another number, PostgreSQL does not recognise the connection and reads the entire table.</p>
{note('The query must repeat the exact expression of the index, including the cast and its size, or PostgreSQL will not use the index. Check with EXPLAIN.', 'warn')}
<p>You could go one step further and store the column itself as halfvec. Then the table becomes smaller too, and the queries become simpler, without the cast. This is what many teams do with new projects. The full numbers are lost then, but for almost all applications you will never miss them.</p>
''', kw=['halfvec', 'bit', 'binary_quantize', 'bit_hamming_ops', 'expression index', 'subvector', 're-rank'])

K.lesson('matryoshka', 'Shorter vectors: Matryoshka embeddings', f'''
<h3>Fewer numbers in place of smaller numbers</h3>
<p>So far we have kept all numbers and stored each one more coarsely. The other way is to leave numbers out completely. For normal embeddings this is a bad idea, since the meaning is spread over all of them. For Matryoshka models it is planned. They were trained so that the first 256 numbers form a usable embedding by themselves. You know the idea from the chapter on embeddings.</p>
<p>The two methods can be combined. You can cut a vector with 1,024 numbers down to 512 and store these as halfvec. Then it takes 1 kilobyte in place of 4.</p>
{run('memory')}
<p>The program compares the formats for 10 million vectors. The original needs 38.2 gibibytes. halfvec halves that to 19.1. int8 and the shortened Matryoshka vector are equal, with 9.6. As bits everything fits into 1.3 gibibytes, less than the memory of an old phone.</p>
<p>If you read the last two columns as money, it becomes interesting. For the first line you need a server with 64 gigabytes of memory, and the index is not even included. For the last line a small one is enough, and the originals can stay on the disk.</p>
{versus('Which saving to use', ['Method', 'Saving', 'Cost', 'Best for'], [
    ['halfvec', '2 times', 'Almost none', 'Default choice for large tables in pgvector'],
    ['int8', '4 times', 'Small recall loss', 'Vector databases with built in scalar quantisation'],
    ['Binary + re-rank', '32 times for the index', 'A second pass', 'Long vectors, very large collections'],
    ['PQ', '16 to 64 times', 'Training, lower recall', 'Billion scale in FAISS style systems'],
    ['Matryoshka cut', 'Depends on length kept', 'Needs a Matryoshka model', 'Fast first pass, cheaper storage']],
    'Start with halfvec. Measure recall before and after every saving.')}
<h3>A sensible order</h3>
<p>Start with halfvec. It costs one word in the definition of the table and has practically no disadvantage. If the memory is still too small, check whether your model supports Matryoshka and measure with 512 or 256 numbers. If that is not enough either, build the two steps with bits. Only with hundreds of millions of vectors do you need PQ.</p>
<p>After each step you measure the recall against the exact search, with your own questions. A saving that nobody has measured is a guess.</p>
<p>The most widespread wrong belief is that quantisation is only something for giants. It also helps small teams, only in another way. An index that is half as large fits into the memory of the cheaper server, and an index in the memory is ten or a hundred times faster than one on the disk. Sometimes halfvec saves you the move to a larger machine.</p>
{see('genai', 'ga-vectordb', 'Generative AI: vector databases', 'How the vector database fits into a RAG application.')}
''', kw=['Matryoshka', 'dimensions', 'text-embedding-3', 'truncation', 'shorter embeddings', 'normalise'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From the trick to the calculation</h3>
<p>First you learn that numbers may be coarse without the search noticing. That contradicts the feeling that more precision is always better, and it takes a while to trust it. The measurement helps with that.</p>
<p>Later you turn it around. You no longer ask what a format saves, but what you can buy with the saving. With bits in the memory you can afford a shortlist of 500, and with the full vectors behind it the result may be better than before, on the same machine. At this level quantisation is not a compromise. It is a way of spending the memory where it brings the most.</p>
{ladder(
    '<p>Store numbers with fewer bits, check the answers still look right.</p>',
    '<p>halfvec, int8, binary_quantize and Hamming distance with a re-rank step.</p>',
    '<p>Expression indexes, recall measured per format, shortlist size tuned.</p>',
    '<p>PQ and OPQ, IVFPQ, disk based re-ranking, Matryoshka first passes.</p>')}
{grow('Explain why smaller numbers save memory.', 'Use halfvec and binary re-ranking in pgvector.', 'Design a compressed index for billions of vectors.')}
<h3>Write the two steps yourself</h3>
<p>The exercise asks for exactly the method with the gallery: 20 candidates by bits, of these the 5 best by the full vectors. Think about which of the two LIMITs belongs inside and which outside.</p>
{pglab('Re-rank a binary shortlist', 'Return the <b>id</b> of the <b>5</b> rows nearest to row 7 by L2 distance, but only among the <b>20</b> rows whose <code>binary_quantize(embedding)::bit(64)</code> is closest to row 7’s by Hamming distance <code>&lt;~&gt;</code>. Nearest first.',
       "SELECT id FROM big ORDER BY embedding <-> (SELECT embedding FROM big WHERE id = 7) LIMIT 5;",
       """SELECT id FROM (
  SELECT id, embedding FROM big
  ORDER BY binary_quantize(embedding)::bit(64) <~> binary_quantize((SELECT embedding FROM big WHERE id = 7))
  LIMIT 20
) c
ORDER BY embedding <-> (SELECT embedding FROM big WHERE id = 7)
LIMIT 5;""", setup_sql=BIGQ, hint='A subquery with LIMIT 20 ordered by Hamming distance, then an outer ORDER BY with &lt;-&gt; and LIMIT 5.')}
<p>If your result comes back in the wrong order, the outer ORDER BY is missing. The order of the inner query does not survive the outer one.</p>
<h3>On real embeddings</h3>
<p>With random numbers the methods look worse than they are. So repeat the measurement with real texts. Most people are surprised by how little changes with halfvec.</p>
{lab('Measure the saving on your lab', 'In your Docker lab, store 100,000 embeddings from your local model in a vector column. Build one HNSW index on the column and one on <code>embedding::halfvec</code>. Compare their sizes with <code>pg_relation_size</code> and their recall@10 on 50 questions.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Vectors may be stored coarsely, because a search adds up hundreds of small contributions, and errors cancel each other. halfvec halves the memory almost without loss, int8 quarters it, and bits make it 32 times smaller but need a second look with the full vectors. Product quantisation describes vectors with catalogue numbers and is meant for very large collections. Every saving is followed by a measurement.</p>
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
