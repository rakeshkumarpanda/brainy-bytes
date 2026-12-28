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
<h3>The three nearest bakeries</h3>
<p>You have moved to a new town and want to know the three nearest bakeries. There is a list of all bakeries with their addresses. The safe method is simple. You take the first address and measure how far away it is. You write it down. You take the second one, measure, and write it down as well. At the end you have measured every bakery, and you keep the three smallest distances.</p>
<p>In a small town with 40 bakeries this takes a few minutes, and the result is certainly right. Nobody can come along and say that you have overlooked one. In a country with 40,000 bakeries you would measure for a month. The method would still be right. It would only be useless, because you wanted bread for breakfast.</p>
{scene('finding the nearest shop', '<p>You want the three shops closest to your home. The sure way is to measure the distance to every shop in the city and keep the three smallest. In a small town that is quick. In a city of a million shops you would want a smarter map, which is what the next chapters build.</p>')}
<p>Vector search has exactly this task. The question is your home. Every stored chunk is a bakery, and its vector is the address. The number of results you want is called k, and the k stored vectors with the smallest distance are called the k nearest neighbours, or kNN for short. Measuring all of them is called exact search. You will also read brute force search or flat search, and all three names mean the same.</p>
<h3>Watch the list of the best</h3>
<p>The animation has 14 points and looks for the 3 nearest ones to the question in the middle. It keeps a short list of the best three. For each new point there is only one decision: is it closer than the worst one on the list. If yes, it goes in and the worst one leaves. If no, it is forgotten.</p>
{viz('rgknn')}
<p>Point 1 came onto the list with a distance of 5.00, simply because the list was still empty. In step 6 it had to leave, when point 5 arrived with 1.65. After that nothing changed any more. Eight more points were measured, and none of them made it onto the list.</p>
<p>Were these eight measurements wasted? In hindsight yes. But the program could not know that in advance. Point 14 might have been the closest of all. As long as we want a guaranteed result and know nothing about the arrangement of the points, we have to look at every one. All faster methods in the coming chapters live from the same idea. They first learn something about the arrangement, and then they leave out the points that are probably far away. The word probably is the price.</p>
{wwh('Exact kNN search compares the query with every stored vector and returns the k closest. A flat index in FAISS and a pgvector query without an index both do this.',
     'It is always correct, and it is the ground truth used to measure approximate indexes.',
     'Loop over all vectors, compute the distance, keep a heap of the best k. In practice use one matrix product on a CPU or GPU.')}
<h3>Why the slow method stays important</h3>
<p>You might think that exact search is only an introduction, which one forgets as soon as the fast methods arrive. In practice it has a permanent task. It is the ruler against which all the others are measured.</p>
<p>If an index returns ten results, how do you know whether they are the right ten? You ask the exact search once and compare. If nine of the ten agree, the index has a recall of 90 percent for this question. Recall means the share of the true neighbours that were found. Without exact search you would have no way of knowing what your fast index leaves out, and it never tells you by itself.</p>
''', kw=['k nearest neighbours', 'kNN', 'exact search', 'brute force', 'flat index', 'ground truth'])

K.lesson('code', 'Brute force in code', f'''
<h3>Measure, sort, take the first</h3>
<p>We write the method down exactly as we would do it by hand. There are seven points and a question at (5, 5). For each point the program calculates the distance, sorts all distances and shows the first three.</p>
{run('brute')}
<p>Point p3 is at (5.5, 5), so it is half a unit away, and it wins with 0.500. The two next ones both show 1.118. Let us check it. Point p2 is at (4, 4.5). It is 1 to the side and 0.5 down, and &radic;(1 + 0.25) = 1.118. Point p5 is at (4.8, 6.1), so 0.2 to the side and 1.1 up, and &radic;(0.04 + 1.21) is also 1.118. They are equally far away. Which of them comes first is decided by the last digits behind the comma, where the computer rounds.</p>
<p>That is a small thing with a practical consequence. If two chunks have the same distance, their order may change after an update or on another machine. A test that checks for an exact order may then fail although nothing is broken. Good tests check whether the right document is among the first k.</p>
<h3>Do not sort what you will throw away</h3>
<p>This program sorts all seven distances and uses three. With ten thousand vectors it would sort ten thousand numbers in order to throw away 9,995 of them. The animation showed a better way: a list that never has more than k entries.</p>
<p>In computer science this list is called a heap. It is a small arrangement in which the worst entry is always at hand. For each new vector you compare it with this worst entry. In most cases it is not better, and the work is done after a single comparison.</p>
{run('heap')}
<p>The program goes through 10,000 vectors and keeps five numbers. The important gain is the memory. The list of the best has five entries, whether there are ten thousand vectors or ten billion. That makes it possible to search through data that does not even fit into the memory: you read it piece by piece from the disk, and only the five best stay.</p>
<p>In TypeScript the simple version looks like this. It sorts everything, which is perfectly fine for a few thousand documents.</p>
{ts('top_k.ts', TOPK_TS, {2: 'A type for a stored document: an id and its vector.', 9: 'Euclidean distance with Math.hypot.', 13: 'Score every document.', 15: 'Keep the first k after sorting.'})}
<p>The result is the same as in Python, with the same two points at 1.118. Look at the last three calls of the function <code>topK</code>: score all, sort, cut off. Every vector search in the world has this shape on the outside. Only the first step is done more cleverly.</p>
''', kw=['heap', 'heapq', 'nsmallest', 'sorting', 'top k'])

K.lesson('fast', 'Making exact search fast', f'''
<h3>Carrying bricks one by one</h3>
<p>A mason needs 1,000 bricks on the second floor. The helper can carry them up one at a time and climb the stairs 1,000 times. Or they can load a pallet and use the lift. The bricks are the same and their weight is the same. Only the way there costs nearly all the time.</p>
<p>Our first program carries bricks one at a time. For each vector Python calls a function, unpacks the numbers, calculates and returns. The calculation itself takes a tiny part of the time. The rest is climbing stairs.</p>
<h3>All vectors in one matrix</h3>
<p>The lift is called matrix multiplication. We put all vectors under each other, one per row, and get a table with 20,000 rows and 384 columns. If you multiply this table with the vector of the question, you receive 20,000 numbers at once, and each one is the dot product of one row with the question.</p>
<p>The computer does the same multiplications as before. But it knows from the beginning what is coming, and so it can use everything it has: all processor cores side by side, and special instructions that multiply 8 or 16 numbers in one step. Libraries for this have been improved for more than forty years. They are known under the name BLAS, and NumPy uses them without you having to do anything.</p>
{run('numpy')}
<p>The question was made from document 123 with a little noise, and document 123 is in first place. The other four are only there because somebody has to take places two to five. The vectors are random, so nothing else is really similar.</p>
<p>Look at the two lines after the product. <code>argpartition</code> brings the five best to the front without sorting anything else. Then only these five are sorted. It is the idea of the heap again, this time in a form that works quickly on a whole table.</p>
<p>Behind one single line of code stand 7,680,000 multiplications. On an ordinary laptop this takes a few milliseconds. The loop in pure Python needs several seconds for the same work, so the difference is a factor of about a thousand.</p>
<h3>How the work grows</h3>
<p>The effort can be calculated in advance. For each of the n vectors all d dimensions are multiplied and added. So the work is n times d.</p>
{fx('Work for one exact search', 'cost &asymp; n &times; d multiply-adds, plus a partial sort of n scores', 'n stored vectors with d dimensions. Doubling either doubles the work.', key=True)}
<p>The formula shows immediately what a change will cost. Twice as many documents means twice the time. A model with 1,536 instead of 384 dimensions means four times the time. The next program puts in some typical sizes.</p>
{run('cost')}
<p>One processor core manages a few billion such steps in a second. With 10,000 vectors the work takes about a thousandth of a second, and nobody notices it. With a million vectors of 384 numbers it is about a tenth of a second. That is acceptable for one user, but not for a hundred at the same time. With 100 million vectors and 1,536 dimensions, 153 billion steps are necessary, and one core works on that for about a minute.</p>
<p>With this table you can decide at your desk whether you need an index at all. Many people build one because everybody does, and then they have 8,000 chunks, for which the calculation takes less time than sending the question through the network.</p>
<p>In reality the memory is often the limit and not the calculating. The numbers have to travel from the main memory to the processor first, and a million vectors with 1,536 numbers are 6 gigabytes. For this reason large systems like to use graphics cards. Their memory is much faster, and with a library such as FAISS they search millions of vectors exactly in a few milliseconds.</p>
<h3>Why the old trick with boxes does not help</h3>
<p>For maps there has been a good solution for a long time. You divide the country into boxes, and each box into smaller boxes. If you look for the nearest bakery, you open only your own box and the ones next to it. The box on the other side of the country cannot contain anything closer, so you may skip it with complete certainty. Such structures are called trees, and the best known one is the k-d tree.</p>
<p>With embeddings this does not work. In two dimensions a box has eight neighbours around it. In three dimensions it has 26. In 10 dimensions there are already 59,048, and in 384 dimensions the number has more than 180 digits. The question always lies near some wall, and behind each wall there could be something closer. So the search has to open nearly every box, and in the end it has looked at everything, only with more effort.</p>
{deep('Why tree indexes do not save us', '<p>For two or three dimensions, k-d trees (Bentley, 1975) split space into boxes and skip boxes that are too far away. In hundreds of dimensions almost every box is “close enough” to need checking, and the tree ends up visiting nearly all points. Weber, Schek and Blott showed in 1998 that above roughly ten dimensions such methods often do no better than a plain scan. That is why vector databases use clustering (IVF), graphs (HNSW) and compression (quantisation) instead.</p>')}
<p>This is the reason why the next chapters use quite different ideas. They give up the certainty and gain enormous speed.</p>
''', kw=['matrix multiplication', 'BLAS', 'NumPy', 'GPU', 'FAISS IndexFlat', 'partial sort', 'k-d tree', 'curse of dimensionality'])

K.lesson('pgvector', 'Exact search in pgvector', f'''
<h3>Nothing to set up</h3>
<p>If you have a table with a vector column and no index on it, you already have exact search. You do not need to switch on anything. PostgreSQL reads each row, calculates the distance, sorts and returns the first ones. That is the heap from the second lesson, inside the database.</p>
<p>You can check it. The command <code>EXPLAIN</code> in front of a query does not run it. It shows the plan, the list of steps that the database has decided on.</p>
{pg('Exact search and its plan', EXACT, {2: 'Order by the distance operator and keep three rows.', 8: 'COSTS OFF hides the cost numbers so the plan is easy to read.'}, setup_sql=SETUP)}
<p>The first result is known to you: documents 3, 5 and 2 with the distances 0.500, 1.118 and 1.118. The plan has to be read from the inside to the outside, so from the bottom line to the top. &ldquo;Seq Scan on docs&rdquo; means that the table is read sequentially, from the first to the last row. &ldquo;Sort&rdquo; puts the rows in order of the distance. &ldquo;Limit&rdquo; stops after three.</p>
<p>Remember the words Seq Scan. As long as they stand there, the search is exact. When you later build an index, &ldquo;Index Scan&rdquo; should appear in this place. If it still says Seq Scan, your index is not used, and the plan tells you before your users do.</p>
<h3>A larger table</h3>
<p>Seven rows are not a test. The second example lets the database itself produce 5,000 random vectors with 16 numbers each. Then it searches with the vector of row 1 as the question.</p>
{pg('Five thousand random vectors', BIG, {2: 'A fixed seed makes the random numbers the same every run.', 6: 'array_agg of 16 random numbers, cast to a 16 dimension vector.', 11: 'Every one of the 5,000 rows gets a distance.', 14: 'Row 1 itself is distance 0, so it comes first.'})}
<p>Each of the 5,000 rows was measured, as the third result shows, and the search in the end returned row 1 in first place. That must be so, because its distance to itself is 0. This is a good first test for any vector search. Ask with the vector of a document that is stored, and the document itself must come first. If it does not, something is wrong with the storage, the measure or the index.</p>
{note('Exact search is the right first step. Add an index only when queries are too slow, and then measure recall of the index against this exact result.', 'tip')}
<h3>From which size on it becomes slow</h3>
<p>Exact search in PostgreSQL is slower than in NumPy, because the rows have to be read from their pages and unpacked. As a rough guide, some ten thousand rows take a few milliseconds up to a few dozen, and a million rows take one second or more. It depends on the number of dimensions and on whether the table fits into the memory. Do not rely on such numbers. Measure on your own machine with <code>EXPLAIN ANALYZE</code>, which really runs the query and shows the time.</p>
<h3>Your turn</h3>
<p>This time we look for the opposite. Which two documents fit the question worst. Think about the direction of sorting before you run it.</p>
{pglab('The two farthest documents', 'Return the <b>id</b> of the two documents <b>farthest</b> from <code>[5,5]</code> by Euclidean distance, farthest first.',
       "SELECT id FROM docs\nORDER BY embedding <-> '[5,5]'\nLIMIT 2;", "SELECT id FROM docs\nORDER BY embedding <-> '[5,5]' DESC\nLIMIT 2;", setup_sql=SETUP, hint='Sort in the other direction.')}
<p>A task like this has a practical use too. If you look at the farthest documents of a collection, you often find things that do not belong there: empty chunks, pages in another language or a table of contents.</p>
''', kw=['pgvector exact search', 'sequential scan', 'EXPLAIN', 'perfect recall', 'generate_series'])

K.lesson('when', 'When exact is enough, and when it is not', f'''
<h3>Two teams</h3>
<p>The first team builds an assistant for the employee handbook. It has 300 pages, which are about 2,000 chunks. There are perhaps 50 questions per hour. Exact search takes about a millisecond here. An index would save a part of this millisecond, and the answer from the language model takes two seconds. Nobody would ever notice the difference. In return the team would have an index that must be built, tuned and monitored, and that sometimes leaves out the right chunk.</p>
<p>The second team builds the search of a news archive with 60 million chunks and 200 questions per second. A single exact search would keep a core busy for many seconds. Here there is no choice. Without an index the product does not exist.</p>
<p>Most teams that you will meet are closer to the first one, and many of them behave as if they were the second.</p>
<h3>What you give up</h3>
<p>An approximate index looks at a small part of the vectors and returns results that are nearly always the right ones. It typically finds 90 to 99 percent of the true neighbours, and you can choose how much time you want to spend on it. That sounds like a loss, and strictly speaking it is one. But remember where the vectors come from. The embedding model itself is not perfect either. Whether a chunk is in place 9 or in place 11 often says little about its usefulness. If the index loses 3 percent of the neighbours, the answers of the RAG system usually change much less than 3 percent.</p>
<p>It becomes dangerous only if the one passage with the answer is missing. That is why you do not measure only the recall of the index, but also how often the right passage arrives in the prompt.</p>
{versus('Exact or approximate', ['', 'Exact (flat)', 'Approximate (IVF, HNSW)'], [
    ['Recall', 'Always 100%', 'Usually 90 to 99%, tunable'],
    ['Speed at 10,000 vectors', 'Milliseconds', 'Milliseconds'],
    ['Speed at 100 million vectors', 'Too slow for most apps', 'Milliseconds'],
    ['Extra memory', 'None', 'Index structures'],
    ['Build time', 'None', 'Minutes to hours for big sets'],
    ['Tuning', 'None', 'nlist, nprobe, M, ef']],
    'Start exact. Switch to ANN when data or traffic grows, and measure recall against exact.')}
<h3>When the change is due</h3>
<p>Three signs tell you that exact search is no longer enough. The measured time per query exceeds what your users accept. Or the processors of the database are busy with searching nearly all the time. Or the table has become so large that it no longer fits into the main memory and has to be read from the disk for each question.</p>
<p>There is an often overlooked case in which exact search wins even with large data. If a filter leaves few rows, for example all documents of one customer, then the database first picks these 500 rows with an ordinary index and then compares only them. That is exact and fast at the same time. The chapter about filtered search comes back to this.</p>
<p>So the advice is: start exact, measure, and switch when a number forces you to. And keep the exact search after that as the judge of the faster one.</p>
''', kw=['when to use ANN', 'latency', 'scale', 'trade off', 'approximate nearest neighbour'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Judging before building</h3>
<p>You can learn to write an exact search in an hour. The judgement when it is enough takes longer. A good exercise is to estimate before you measure. How many vectors, how many dimensions, how many questions per second. Multiply, divide by a few billion, and you have an expectation. If the measurement then shows ten times as much, you have found something interesting, for example a table that is read from the disk.</p>
<p>Experts even use exact search in places where others expect an index. They pack 100 questions together and calculate them as one large product, since a graphics card can do this with little additional time. Or they let an approximate index find 200 candidates and then compare these exactly with the full vectors. This last step is called re-scoring, and it appears in nearly every large system.</p>
{ladder(
    '<p>Measure every shop, keep the closest three.</p>',
    '<p>Heaps, NumPy matrix products, pgvector without an index, EXPLAIN.</p>',
    '<p>Exact search as ground truth, partial sorts, choosing when to add an index.</p>',
    '<p>GPU brute force with FAISS, batched queries, re-scoring after approximate search, cost models.</p>')}
{grow('Find the nearest by measuring all.', 'Use exact search as ground truth.', 'Decide exact or ANN from numbers.')}
<h3>Feel how the time grows</h3>
<p>In the following task you measure the straight line yourself. If the time does not double, look for the reason. The first run is often slower, since the table has to be loaded into the memory first. Repeat each measurement a few times.</p>
{lab('Time exact search', 'In your lab, create a table of 100,000 random 384 dimension vectors with the generate_series trick, then time an ORDER BY embedding &lt;=&gt; query LIMIT 10 with <code>\\timing</code> in psql. Double the rows and time again. The time should roughly double.')}
''', kw=['beginner', 'expert', 'GPU search', 'batching'])

K.lesson('recap', 'Chapter summary', f'''
<p>Exact search measures every stored vector and keeps the best k. It is always right, it needs no preparation, and its effort grows in a straight line with the number of vectors and dimensions. As one large matrix product it is much faster than people expect, and for many RAG systems it is sufficient. For all others it remains the ruler with which the fast methods are tested.</p>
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
