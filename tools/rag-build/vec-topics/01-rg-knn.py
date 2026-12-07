# Inside vector search 1.1: exact k nearest neighbour search. Checked against the FAISS wiki (IndexFlatL2, IndexFlatIP,
# brute force on CPU and GPU), Johnson, Douze and Jegou 2017 (Billion-scale similarity search with GPUs), Bentley 1975
# (k-d trees), Weber, Schek and Blott 1998 (nearest neighbour search in high dimensions degrades to a scan), the Python
# heapq documentation (nsmallest) and the pgvector README (queries without an index do exact search with perfect recall).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from rgkit import see, ts, pg, pglab, lab

chapter('rg-knn')
K = Kit()

K.code('brute', r'''
# Exact k nearest neighbours: measure the question against every stored vector
import math

store = {
    "p1": [1.0, 2.0], "p2": [4.0, 4.5], "p3": [5.5, 5.0], "p4": [9.0, 1.0],
    "p5": [4.8, 6.1], "p6": [2.0, 8.0], "p7": [6.0, 4.0],
}
q = [5.0, 5.0]
dists = sorted((math.dist(q, v), name) for name, v in store.items())
for d, name in dists[:3]:
    print(f"{name}: {d:.3f}")
print("distance checks:", len(store))
''')

K.code('heap', r'''
# Keep only the best k while scanning, with a heap. Memory stays at k items however many vectors there are.
import heapq, math, random

random.seed(3)
vectors = [[random.random() for _ in range(8)] for _ in range(10_000)]
q = [0.5] * 8
best = heapq.nsmallest(5, range(len(vectors)), key=lambda i: math.dist(q, vectors[i]))
print("nearest 5 ids:", best)
print("checked", len(vectors), "vectors, kept 5")
''', long=True)

K.code('numpy', r'''
# The fast way to do exact search: one matrix product scores every vector at once
import numpy as np

rng = np.random.default_rng(0)
docs = rng.normal(size=(20_000, 384)).astype(np.float32)
docs /= np.linalg.norm(docs, axis=1, keepdims=True)          # unit vectors: dot product = cosine
q = docs[123] + 0.1 * rng.normal(size=384).astype(np.float32)
q /= np.linalg.norm(q)

scores = docs @ q                                             # 20,000 dot products in one call
top = np.argpartition(-scores, 5)[:5]                         # the best 5, in no particular order
top = top[np.argsort(-scores[top])]                           # sort just those 5
print("top 5 ids:", top.tolist())
print("multiply and add steps:", docs.shape[0] * docs.shape[1])
''')

K.code('cost', r'''
# How the work of exact search grows. One modern CPU core does roughly a few billion multiply-adds per second.
for n in [10_000, 1_000_000, 100_000_000]:
    for d in [384, 1536]:
        ops = n * d
        print(f"{n:>11,} vectors x {d:4d} dims = {ops:>16,} multiply-adds per question")
''')

TOPK_TS = '''// Exact top k search in TypeScript: score everything, sort, keep k
type Doc = { id: string; vec: number[] };

const docs: Doc[] = [
  { id: "p1", vec: [1, 2] }, { id: "p2", vec: [4, 4.5] }, { id: "p3", vec: [5.5, 5] },
  { id: "p4", vec: [9, 1] }, { id: "p5", vec: [4.8, 6.1] }, { id: "p7", vec: [6, 4] },
];

function dist(a: number[], b: number[]): number {
  return Math.hypot(...a.map((x, i) => x - b[i]));
}

function topK(q: number[], k: number): string[] {
  return docs
    .map((d) => ({ id: d.id, d: dist(q, d.vec) }))
    .sort((a, b) => a.d - b.d)
    .slice(0, k)
    .map((x) => `${x.id} (${x.d.toFixed(3)})`);
}

console.log(topK([5, 5], 3));'''

SETUP = '''
CREATE TABLE docs (id int PRIMARY KEY, embedding vector(2));
INSERT INTO docs VALUES (1,'[1,2]'),(2,'[4,4.5]'),(3,'[5.5,5]'),(4,'[9,1]'),(5,'[4.8,6.1]'),(6,'[2,8]'),(7,'[6,4]');
'''

EXACT = '''-- No index on the embedding column: PostgreSQL measures every row, so the answer is exact
SELECT id, round((embedding <-> '[5,5]')::numeric, 3) AS distance
FROM docs
ORDER BY embedding <-> '[5,5]'
LIMIT 3;

-- EXPLAIN shows how: a sequential scan of every row, then a sort
EXPLAIN (COSTS OFF)
SELECT id FROM docs ORDER BY embedding <-> '[5,5]' LIMIT 3;'''

BIG = '''-- Make 5,000 random 16 number vectors and run an exact search over all of them
SELECT setseed(0.42);

CREATE TABLE big AS
SELECT i AS id,
       (SELECT array_agg(random())::vector(16) FROM generate_series(1, 16) WHERE i > 0) AS embedding
FROM generate_series(1, 5000) AS i;

SELECT count(*) AS rows, max(vector_dims(embedding)) AS dims FROM big;

SELECT count(*) AS rows_measured
FROM (SELECT id FROM big ORDER BY embedding <-> (SELECT embedding FROM big WHERE id = 1)) t;

SELECT id FROM big ORDER BY embedding <-> (SELECT embedding FROM big WHERE id = 1) LIMIT 3;'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'k nearest neighbours', f'''
{talk('Vector search asks one question again and again: which stored vectors are nearest to this one? The k nearest neighbours, or kNN, are the k stored vectors with the smallest distance to the query. The simplest way to find them is to measure the distance to every single stored vector and keep the best k. This is called exact, brute force or flat search. It never makes a mistake. It is also the yardstick for every faster method: when we say an index has 95 percent recall, we mean it found 95 percent of what exact search would have found.')}
{wwh('Exact kNN search compares the query with every stored vector and returns the k closest. A flat index in FAISS and a pgvector query without an index both do this.',
     'It is always correct, and it is the ground truth used to measure approximate indexes.',
     'Loop over all vectors, compute the distance, keep a heap of the best k. In practice use one matrix product on a CPU or GPU.')}
{scene('finding the nearest shop', '<p>You want the three shops closest to your home. The sure way is to measure the distance to every shop in the city and keep the three smallest. In a small town that is quick. In a city of a million shops you would want a smarter map, which is what the next chapters build.</p>')}
{viz('rgknn')}
''', kw=['k nearest neighbours', 'kNN', 'exact search', 'brute force', 'flat index', 'ground truth'])

K.lesson('code', 'Brute force in code', f'''
{talk('Exact search takes only a few lines. Sort every stored vector by its distance to the question and take the first k. When the store is large, you do not need to sort everything: a heap keeps only the best k seen so far, so memory stays small. Python’s heapq module has nsmallest for exactly this. The TypeScript version below does the same with an array sort.')}
{run('brute')}
{run('heap')}
{ts('top_k.ts', TOPK_TS, {2: 'A type for a stored document: an id and its vector.', 9: 'Euclidean distance with Math.hypot.', 13: 'Score every document.', 15: 'Keep the first k after sorting.'})}
''', kw=['heap', 'heapq', 'nsmallest', 'sorting', 'top k'])

K.lesson('fast', 'Making exact search fast', f'''
{talk('Exact search can be surprisingly fast if you let the hardware work in bulk. Store all vectors as one big matrix, and the scores for every vector become a single matrix times vector product. Libraries such as NumPy call BLAS routines that use every CPU core and special vector instructions. On a GPU, FAISS can do exact search over millions of vectors in milliseconds. Normalise the vectors first and the dot product is the cosine. Then use a partial sort, which finds the best k without sorting the whole list.')}
{run('numpy')}
{fx('Work for one exact search', 'cost &asymp; n &times; d multiply-adds, plus a partial sort of n scores', 'n stored vectors with d dimensions. Doubling either doubles the work.', key=True)}
{run('cost')}
{deep('Why tree indexes do not save us', '<p>For two or three dimensions, k-d trees (Bentley, 1975) split space into boxes and skip boxes that are too far away. In hundreds of dimensions almost every box is “close enough” to need checking, and the tree ends up visiting nearly all points. Weber, Schek and Blott showed in 1998 that above roughly ten dimensions such methods often do no better than a plain scan. That is why vector databases use clustering (IVF), graphs (HNSW) and compression (quantisation) instead.</p>')}
''', kw=['matrix multiplication', 'BLAS', 'NumPy', 'GPU', 'FAISS IndexFlat', 'partial sort', 'k-d tree', 'curse of dimensionality'])

K.lesson('pgvector', 'Exact search in pgvector', f'''
{talk('In pgvector, a query that orders by a distance operator on a column with no vector index does exact search. PostgreSQL reads every row, computes the distance and sorts. EXPLAIN shows the plan: a sequential scan followed by a sort. For tables up to tens of thousands of rows this is often fast enough and gives perfect recall. The second example makes five thousand random vectors inside the database and searches them exactly. Press Step to run it one statement at a time.')}
{pg('Exact search and its plan', EXACT, {2: 'Order by the distance operator and keep three rows.', 8: 'COSTS OFF hides the cost numbers so the plan is easy to read.'}, setup_sql=SETUP)}
{pg('Five thousand random vectors', BIG, {2: 'A fixed seed makes the random numbers the same every run.', 6: 'array_agg of 16 random numbers, cast to a 16 dimension vector.', 11: 'Every one of the 5,000 rows gets a distance.', 14: 'Row 1 itself is distance 0, so it comes first.'})}
{note('Exact search is the right first step. Add an index only when queries are too slow, and then measure recall of the index against this exact result.', 'tip')}
{pglab('The two farthest documents', 'Return the <b>id</b> of the two documents <b>farthest</b> from <code>[5,5]</code> by Euclidean distance, farthest first.',
       "SELECT id FROM docs\nORDER BY embedding <-> '[5,5]'\nLIMIT 2;", "SELECT id FROM docs\nORDER BY embedding <-> '[5,5]' DESC\nLIMIT 2;", setup_sql=SETUP, hint='Sort in the other direction.')}
''', kw=['pgvector exact search', 'sequential scan', 'EXPLAIN', 'perfect recall', 'generate_series'])

K.lesson('when', 'When exact is enough, and when it is not', f'''
{talk('Many real RAG systems are small. A company handbook might have five thousand chunks, a product catalogue fifty thousand. Exact search over these takes a few milliseconds and needs no tuning. Exact search stops being enough when you have millions of vectors, many questions per second or strict latency targets, or when a filter makes you rescan large parts of the table. Then you trade a tiny bit of recall for a big gain in speed with an approximate nearest neighbour index, which the next three chapters open up.')}
{versus('Exact or approximate', ['', 'Exact (flat)', 'Approximate (IVF, HNSW)'], [
    ['Recall', 'Always 100%', 'Usually 90 to 99%, tunable'],
    ['Speed at 10,000 vectors', 'Milliseconds', 'Milliseconds'],
    ['Speed at 100 million vectors', 'Too slow for most apps', 'Milliseconds'],
    ['Extra memory', 'None', 'Index structures'],
    ['Build time', 'None', 'Minutes to hours for big sets'],
    ['Tuning', 'None', 'nlist, nprobe, M, ef']],
    'Start exact. Switch to ANN when data or traffic grows, and measure recall against exact.')}
''', kw=['when to use ANN', 'latency', 'scale', 'trade off', 'approximate nearest neighbour'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Beginners measure every point. Intermediate learners use heaps and matrix products. Professionals know when a flat scan is good enough and use it as ground truth. Experts squeeze exact search with GPUs, quantised re-scoring and batching, and know exactly where approximate indexes start to pay off.')}
{ladder(
    '<p>Measure every shop, keep the closest three.</p>',
    '<p>Heaps, NumPy matrix products, pgvector without an index, EXPLAIN.</p>',
    '<p>Exact search as ground truth, partial sorts, choosing when to add an index.</p>',
    '<p>GPU brute force with FAISS, batched queries, re-scoring after approximate search, cost models.</p>')}
{grow('Find the nearest by measuring all.', 'Use exact search as ground truth.', 'Decide exact or ANN from numbers.')}
{lab('Time exact search', 'In your lab, create a table of 100,000 random 384 dimension vectors with the generate_series trick, then time an ORDER BY embedding &lt;=&gt; query LIMIT 10 with <code>\\timing</code> in psql. Double the rows and time again. The time should roughly double.')}
''', kw=['beginner', 'expert', 'GPU search', 'batching'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>kNN</b>: the k stored vectors nearest to a query. Exact search measures all of them.',
    '<b>Cost</b>: about n &times; d multiply-adds per query. Heaps keep memory at k.',
    '<b>Fast exact</b>: one matrix product with BLAS or a GPU, normalised vectors, partial sort.',
    '<b>pgvector</b>: no index means a sequential scan and perfect recall. EXPLAIN shows it.',
    '<b>Trees fail</b> in high dimensions. Approximate indexes take over at scale.'],
    'Inside vector search 1.2: IVF, search only the nearest clusters.')}
{files('Two tasks: exact top k by Euclidean distance, and counting the multiply-adds of a search.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Exact search compares the query with', ['One random vector', 'Every stored vector', 'Only the newest vector', 'Nothing'], 1, 'All of them.', 'That is why it is always right.')
K.quiz('e', 'The recall of exact search is', ['50%', '90%', '100%', 'Unknown'], 2, 'Perfect.', 'It is the ground truth.')
K.quiz('e', 'In FAISS, which index does exact search?', ['IndexFlatL2', 'IndexHNSWFlat', 'IndexIVFPQ', 'IndexLSH'], 0, 'Flat.', 'Flat means no shortcuts.')
K.quiz('m', 'What does a heap give you while scanning?', ['Faster distance maths', 'The best k so far with memory of only k items', 'Sorted documents', 'An index'], 1, 'Keep k.', 'heapq.nsmallest uses this idea.')
K.quiz('m', 'Doubling the number of stored vectors makes exact search', ['Twice as slow, roughly', 'Four times as slow', 'No slower', 'Faster'], 0, 'Linear.', 'Cost grows with n &times; d.')
K.quiz('m', 'In pgvector, a query with ORDER BY embedding &lt;-&gt; q and no vector index uses', ['An HNSW scan', 'A sequential scan and sort', 'A hash join', 'Nothing'], 1, 'No index.', 'EXPLAIN shows Seq Scan then Sort.')
K.quiz('m', 'Why normalise vectors before a matrix product search?', ['To save disk', 'So the dot product equals the cosine', 'To sort faster', 'It is required by SQL'], 1, 'Unit length.', 'Then one product gives cosine scores.')
K.quiz('h', 'Why do k-d trees fail for 768 dimension embeddings?', ['They are patented', 'In high dimensions almost every region must be checked, so they approach a full scan', 'They need GPUs', 'They only store text'], 1, 'Curse of dimensionality.', 'Weber, Schek and Blott 1998.')
K.quiz('h', 'Your app has 8,000 chunks and 2 questions per second. Best first choice?', ['Distributed ANN cluster', 'Exact search, no index needed yet', 'Product quantisation', 'A GPU farm'], 1, 'Small.', 'Exact is fast and perfect here.')
K.quiz('h', 'np.argpartition is used instead of a full sort because', ['It is more accurate', 'It finds the best k without ordering all n scores', 'It uses less memory than k', 'It is required'], 1, 'Partial sort.', 'Then sort only those k.')
K.quiz('x', 'Interview: how would you measure whether your new HNSW index is good enough?', ['Trust the defaults', 'Run the same test queries with exact search as ground truth, compute recall@k of the index, and plot recall against latency for several settings', 'Check index size only', 'Ask users'], 1, 'Ground truth.', 'Exact search defines what correct means.')

K.calc('e', '1,000 vectors of 4 dimensions. Multiply-adds for one exact search?', '4000', 'n &times; d.', ['n = 1,000.', 'd = 4.', eq('1,000 &times; 4 = 4,000')], check=4000)
K.calc('e', 'Distance from (5, 5) to (4, 4.5)? Give 3 decimals.', '1.118', 'Pythagoras.', ['Differences: 1 and 0.5.', '1 + 0.25 = 1.25.', eq('&radic;1.25 = 1.118')], check=1.118, tol=0.001)
K.calc('m', '1,000,000 vectors of 1,536 dims. Multiply-adds per query, in billions? Give 3 decimals.', '1.536', 'n &times; d.', ['1,000,000 &times; 1,536 = 1,536,000,000.', 'In billions: divide by 10<sup>9</sup>.', eq('1.536 billion')], check=1.536)
K.calc('m', 'A machine does 50 billion multiply-adds per second. How many milliseconds for that one query?', '30.72', 'Divide.', ['1.536 / 50 = 0.03072 seconds.', 'Times 1,000.', eq('30.72 ms')], check=30.72, tol=0.01)
K.calc('h', 'At 30.72 ms per query, how many queries per second can that machine serve?', '32.55', '1,000 / 30.72. Give 2 decimals.', ['1 second = 1,000 ms.', '1,000 / 30.72.', eq('about 32.55 queries per second')], check=round(1000 / 30.72, 2), tol=0.01)
K.calc('h', 'An index finds 47 of the true top 50 neighbours. Recall@50 in percent?', '94', 'Found over true.', ['47 / 50 = 0.94.', 'Times 100.', eq('94%')], check=94)

K.assign('topk', 'e', 'Exact top k by Euclidean distance',
         '<p>Write <code>knn(q, vectors, k)</code>. vectors is a list of lists. Return the indexes of the k vectors nearest to q by Euclidean distance, nearest first, breaking ties by the smaller index. Use math.dist.</p>',
         '''
import math

def knn(q, vectors, k):
    # your code here
    pass
''', [('knn([0, 0], [[3, 4], [1, 0], [0, 2]], 2)', [1, 2]), ('knn([5, 5], [[1, 2], [4, 4.5], [5.5, 5], [9, 1]], 1)', [2]), ('knn([0], [[1], [-1], [2]], 2)', [0, 1])],
         '''
import math

def knn(q, vectors, k):
    return sorted(range(len(vectors)), key=lambda i: (math.dist(q, vectors[i]), i))[:k]
''', 'Sort the indexes by a tuple of (distance, index).', '<p>This is the flat index that every other index is measured against.</p>')
K.assign('ops', 'm', 'Work of a search',
         '<p>Write <code>work(n, d, queries)</code> that returns the total multiply-adds for exact search of <code>queries</code> questions over n vectors of d dimensions, and <code>speedup(n, scanned)</code> that returns n / scanned rounded to 1 decimal, the speed up of an index that only scans <code>scanned</code> vectors.</p>',
         '''
def work(n, d, queries):
    # your code here
    pass

def speedup(n, scanned):
    # your code here
    pass
''', [('work(1000, 4, 1)', 4000), ('work(10, 10, 3)', 300), ('speedup(1000000, 3000)', 333.3), ('speedup(48, 16)', 3.0)],
         '''
def work(n, d, queries):
    return n * d * queries

def speedup(n, scanned):
    return round(n / scanned, 1)
''', 'Multiply for the work, divide for the speed up.', '<p>Engineers do this sum before choosing an index.</p>')

K.must('kNN', 'k nearest stored vectors to a query. Exact (flat) search measures all n and is always correct.')
K.must('Cost', 'n &times; d multiply-adds per query. Heap keeps memory at k. Partial sort with argpartition.')
K.must('Fast exact', 'One matrix product with BLAS or GPU (FAISS IndexFlat). Normalise so dot = cosine.')
K.must('pgvector', 'No vector index means Seq Scan plus Sort and perfect recall. Use EXPLAIN to check.')
K.must('Scale', 'k-d trees fail above about ten dimensions. Use exact as ground truth, ANN when data or traffic grows.')

T = K.topic(
    slug='rg-knn', topic='rg-knn', step=(1, 'Exact and clustered search', 'rg-v1', 'Exact search, clustering with IVF and graph search with HNSW.', 'Inside vector search'),
    title='Exact nearest neighbour search: the baseline every index is measured against', short='Exact search', badge='1.1', minutes=45,
    lead='What k nearest neighbours means, brute force search with heaps and matrix products, why trees fail in high dimensions, exact search in pgvector with EXPLAIN, and when exact is enough.',
    desc='k nearest neighbours, kNN, exact search, brute force, flat index, FAISS IndexFlat, heap, NumPy, BLAS, GPU, pgvector sequential scan, EXPLAIN, k-d tree, ground truth, recall',
    summary='Brute force kNN with heaps and matrix products, exact search in pgvector, and when it stops being enough.',
    keywords=['exact search', 'kNN', 'brute force', 'flat index', 'ground truth'],
    recap='<p>Measuring every vector is always right and is the yardstick. Make it fast with matrix products, and switch to an index only when the numbers say so.</p>',
    added='2026-12-07')
