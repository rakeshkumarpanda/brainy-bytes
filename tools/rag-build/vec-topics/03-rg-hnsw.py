# Inside vector search 1.3: HNSW. Checked against Malkov and Yashunin 2016 (arXiv 1603.09320, IEEE TPAMI 2018,
# Efficient and robust approximate nearest neighbor search using Hierarchical Navigable Small World graphs: layers,
# level probability with mL = 1 / ln(M), greedy search on upper layers, ef on the bottom layer, M and efConstruction),
# Malkov et al. 2014 (navigable small world graphs), Watts and Strogatz 1998 (small world networks), the hnswlib README
# and the pgvector README (hnsw index, m default 16, ef_construction default 64, hnsw.ef_search default 40, can be built
# on an empty table, maintenance_work_mem, parallel builds, dimension limits 2,000 for vector and 4,000 for halfvec),
# checked by running the SQL below in PGlite with pgvector 0.8.7.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from rgkit import see, ts, pg, pglab, lab

chapter('rg-hnsw')
K = Kit()

K.code('levels', r'''
# How HNSW picks a level for each new vector: most stay on layer 0, few climb higher
import math, random

random.seed(5)
M = 16
mL = 1 / math.log(M)                         # the normalisation factor from the HNSW paper
counts = {}
for _ in range(100_000):
    level = int(-math.log(random.random()) * mL)
    counts[level] = counts.get(level, 0) + 1
for level in sorted(counts):
    print(f"layer {level}: {counts[level]:6d} vectors reach it as their top layer")
print("expected share above layer 0 is about 1 / M =", round(1 / M, 4))
''', long=True)

K.code('nsw', r'''
# A one layer navigable graph with beam search (the bottom layer of HNSW), and recall as ef grows
import numpy as np

rng = np.random.default_rng(2)
X = rng.normal(size=(2000, 8)).astype(np.float32)
M = 8
# link each point to its M nearest neighbours (built exactly here, HNSW builds it greedily)
d2 = ((X[:, None, :] - X[None, :, :]) ** 2).sum(-1)
nbrs = np.argsort(d2, axis=1)[:, 1:M + 1]

def search(q, ef, start=0):
    dist = lambda i: float(((X[i] - q) ** 2).sum())
    seen, cand, best = {start}, [(dist(start), start)], [(dist(start), start)]
    checks = 1
    while cand:
        cand.sort(); d, c = cand.pop(0)
        if d > best[-1][0] and len(best) >= ef:
            break
        for n in nbrs[c]:
            if n in seen:
                continue
            seen.add(n); checks += 1
            dn = dist(n)
            if len(best) < ef or dn < best[-1][0]:
                cand.append((dn, n)); best.append((dn, n)); best.sort(); best = best[:ef]
    return [i for _, i in best], checks

Q = rng.normal(size=(30, 8)).astype(np.float32)
truth = [set(np.argsort(((X - q) ** 2).sum(1))[:10]) for q in Q]
for ef in [10, 20, 40, 80]:
    rec, work = 0, 0
    for q, t in zip(Q, truth):
        got, c = search(q, ef)
        rec += len(t & set(got[:10])) / 10
        work += c
    print(f"ef {ef:3d}: recall@10 {rec / 30:.3f}, distance checks {work / 30:6.0f} of 2000")
''', long=True)

K.code('memory', r'''
# Rough HNSW memory: the vectors plus about 2 * M links of 4 bytes each on layer 0
def hnsw_mb(n, dims, M=16, bytes_per_num=4):
    vectors = n * dims * bytes_per_num
    links = n * 2 * M * 4 * 1.07            # layer 0 has up to 2M links, upper layers add a few percent
    return vectors / 1e6, links / 1e6

for n, d in [(100_000, 384), (1_000_000, 768), (10_000_000, 1536)]:
    v, l = hnsw_mb(n, d)
    print(f"{n:>11,} x {d:4d}: vectors {v:9.0f} MB + links {l:7.0f} MB = {v + l:9.0f} MB")
''')

GREEDY_TS = '''// Greedy search on a small graph: always hop to the neighbour closest to the question
type P = [number, number];
const pts: P[] = [[1, 1], [3, 2], [5, 1], [6, 4], [4, 6], [8, 7], [9, 3], [2, 8]];
const links: number[][] = [[1, 7], [0, 2, 4], [1, 3, 6], [2, 4, 6], [1, 3, 5, 7], [4, 6], [2, 3, 5], [0, 4]];
const d = (a: P, b: P): number => Math.hypot(a[0] - b[0], a[1] - b[1]);

function greedy(q: P, start: number): number[] {
  const path = [start];
  let cur = start;
  while (true) {
    const next = links[cur].reduce((b, n) => (d(pts[n], q) < d(pts[b], q) ? n : b), cur);
    if (next === cur) return path;            // no neighbour is closer: stop
    cur = next;
    path.push(cur);
  }
}

console.log("path to (8, 6):", greedy([8, 6], 0));
console.log("path to (2, 7):", greedy([2, 7], 2));'''

BIG = '''
SELECT setseed(0.42);
CREATE TABLE big AS
SELECT i AS id, (SELECT array_agg(random())::vector(8) FROM generate_series(1, 8) WHERE i > 0) AS embedding
FROM generate_series(1, 20000) AS i;
SET enable_indexscan = off;
CREATE TABLE exact AS
SELECT id FROM big ORDER BY embedding <-> (SELECT embedding FROM big WHERE id = 7) LIMIT 10;
RESET enable_indexscan;
'''

HNSWSQL = '''-- An HNSW index with 8 links per vector and a build time candidate list of 32
CREATE INDEX big_hnsw ON big USING hnsw (embedding vector_l2_ops) WITH (m = 8, ef_construction = 32);

-- ef_search is the size of the candidate list at query time (default 40)
SET hnsw.ef_search = 10;
SELECT count(*) AS found_of_10
FROM (SELECT id FROM big ORDER BY embedding <-> (SELECT embedding FROM big WHERE id = 7) LIMIT 10) a
JOIN exact USING (id);

SET hnsw.ef_search = 100;
SELECT count(*) AS found_of_10
FROM (SELECT id FROM big ORDER BY embedding <-> (SELECT embedding FROM big WHERE id = 7) LIMIT 10) a
JOIN exact USING (id);

EXPLAIN (COSTS OFF)
SELECT id FROM big ORDER BY embedding <-> (SELECT embedding FROM big WHERE id = 7) LIMIT 10;'''

EMPTY = '''-- Unlike IVFFlat, HNSW needs no training, so it can be created on an empty table
CREATE TABLE notes (id bigserial PRIMARY KEY, body text, embedding vector(3));
CREATE INDEX ON notes USING hnsw (embedding vector_cosine_ops);

INSERT INTO notes (body, embedding) VALUES
  ('volcano facts', '[0.9,0.1,0.2]'), ('cricket scores', '[0.1,0.9,0.1]'), ('earthquakes', '[0.8,0.2,0.3]');

SELECT body FROM notes ORDER BY embedding <=> '[0.85,0.1,0.25]' LIMIT 2;

-- Index size on disk
SELECT pg_size_pretty(pg_relation_size('notes_embedding_idx')) AS index_size;'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'HNSW: a map with motorways and side streets', f'''
<h3>The way to a friend&rsquo;s house</h3>
<p>You want to visit a friend in another part of the country. You do not look at each street of the country to find the right one. You take the motorway first and drive until you are near the city. Then you leave it and take a main road into the right district. Only at the end do you turn into small streets and look at house numbers.</p>
<p>Every road has its purpose. The motorway has few exits and covers a long distance in a short time, but it does not lead to any house. The small street leads to the house, but nobody would cross a country on small streets. The trick is to use the large roads first and the small ones last.</p>
{scene('driving to a friend’s house', '<p>Motorway to the right city, main road to the right area, side streets to the right door. You never look at most streets in the country, yet you arrive at the exact house. HNSW visits most vectors never, yet lands on the nearest ones.</p>')}
<p>HNSW is this road network for vectors. The letters stand for Hierarchical Navigable Small World. Hierarchical means in several layers. Navigable means that you can find your way in it by a simple rule. What a small world is, the next lesson explains. Yury Malkov and Dmitry Yashunin published the method in 2016, and today nearly every vector database uses it or a close relative of it: pgvector, Qdrant, Weaviate, Milvus, Elasticsearch and many others.</p>
<h3>How the network is built</h3>
<p>Each vector becomes a point, and it is connected with a few of its nearest neighbours. Such a structure of points and connections is called a graph. All vectors are in the bottom layer, each with short connections to its surroundings. These are the small streets.</p>
<p>A small part of the points, about one in sixteen, is also in the layer above. Since there are fewer points there, the nearest neighbour is farther away, and so the connections are longer. These are the main roads. One layer higher there are still fewer points and still longer connections. At the very top are only a handful of points. One of them is the entry point, and every search begins there.</p>
<h3>How a search travels</h3>
<p>The rule for travelling is very simple. You stand on a point and look at its neighbours. If one of them is closer to the destination than you are, go there. If none is closer, go down one layer and continue. In the bottom layer you do not stop at the first good point. You look around more carefully, and for this you keep a short list of the best points so far. The length of this list is called ef.</p>
<p>Now watch it. The question is at (3, 9), and the entry point is point 8, far away on the other side. Count the hops on the top layer.</p>
{viz('rghnsw')}
<p>The search began at a distance of 7.89. The first hop on the top layer led to point 13, and the distance was suddenly only 2.11. This one jump covered nearly the whole way. The next hops brought very little, from 2.11 to 1.98 and then to 1.89 on the middle layer. That is exactly the picture of the motorway and the main road.</p>
<p>In the bottom layer the list with four places did its work. It contained the points 31, 25, 16 and 1 at first. Then point 19 came in, and through point 19 the search found point 10, the true nearest neighbour. After 24 distance checks it was done. Exact search would have needed 36. With such a tiny collection the gain is small. With a million vectors it is a few hundred or a few thousand checks in place of a million.</p>
<p>Now use the second suggestion, which sets ef to 1. The list then has only one place. The search arrives at point 31, sees no neighbour that is closer, and stops. Point 10 was closer, but the way to it led through point 19, and point 19 is a little farther away than 31. With only one place in the list there was no room for a detour. This is the most important picture of this chapter: a short list finds something good quickly, and a longer list finds the best.</p>
{wwh('HNSW is a graph index: every vector links to its nearest neighbours, and a few vectors also appear on higher, sparser layers with long links.',
     'It finds near neighbours by visiting a few hundred vectors out of millions, with very high recall. It is the most popular ANN index today.',
     'Search greedily from the entry point on the top layer down to layer 0, then run a beam search that keeps ef candidates. Tune M, ef_construction and ef_search.')}
''', kw=['HNSW', 'hierarchical navigable small world', 'graph index', 'layers', 'Malkov', 'greedy search'])

K.lesson('small', 'Small worlds and greedy search', f'''
<h3>Six handshakes</h3>
<p>Think of a farmer in Peru whom you have never met. How many acquaintances lie between the two of you? You know somebody, that person knows somebody else, and so on. Experiments and calculations again and again give surprisingly small numbers, often about six. With more than eight billion people this sounds impossible.</p>
<p>In 1998 Duncan Watts and Steven Strogatz explained how it comes about. Most people know mainly people in their neighbourhood. If that were all, the way to Peru would be endlessly long, from village to village. But a few people have a friend far away. Someone has an aunt in Lima. These few long connections are enough to shorten all ways dramatically. A network with many short and a few long connections is called a small world.</p>
<p>For the search this is good news. We do not have to connect every point with every other. A few connections per point are enough, if some of them reach far.</p>
<h3>Finding the way without a map</h3>
<p>It is not enough that a short way exists. You have to find it, and you do not have a map. You only see the neighbours of the point on which you are standing. The rule is called greedy search: always go to the neighbour that is closest to the destination, and stop when none is closer than you are.</p>
<p>The program has eight points on a sheet of paper and follows this rule twice.</p>
{ts('greedy.ts', GREEDY_TS, {4: 'Each point lists the points it links to.', 11: 'Pick the neighbour closest to the question.', 12: 'If none is closer than where we stand, stop.'})}
<p>Follow the first search. It starts at point 0, at (1, 1), and wants to go to (8, 6). Point 0 has two neighbours: point 1 at (3, 2) and point 7 at (2, 8). The distances to the destination are 6.40 and 6.32. So it goes to point 7, by a hair. From there it goes to point 4 at (4, 6) and then to point 5 at (8, 7). None of the neighbours of point 5 is closer, so it stops. It has reached the nearest point after three hops, without ever having seen the whole map.</p>
<p>You can also see that the way over point 7 is not the most elegant one. The greedy rule does not plan ahead. It only looks at the next step.</p>
<h3>The dead end</h3>
<p>Sometimes the rule fails. Imagine a hiker in thick fog who wants to reach the highest mountain and always walks uphill. They arrive at the top of a small hill. Every direction from there leads downwards. They stop and believe they have arrived, while the real mountain stands behind the next valley. In the language of search this small hill is called a local minimum, since we look for the smallest distance.</p>
<p>HNSW has two remedies. The upper layers bring the search with long jumps into the right region before it begins to look closely. And in the bottom layer it does not hold just one point, but a list of the ef best ones. It continues from each of them. If one way ends on a hill, there are still others in the list. This wider search is called beam search.</p>
<p>The next program shows what the list achieves. It has 2,000 points with 8 numbers each, every point is connected with its 8 nearest neighbours, and there is only one layer. It searches with four different lengths of the list.</p>
{run('nsw')}
<p>With a list of 10 the search looks at only 84 of 2,000 points and finds about 69 percent of the true ten neighbours. With 40 it is already 96 percent after 182 points, less than a tenth of all. With 80 it is 98 percent. Each doubling of the list costs about one and a half times as much work, and each brings less than the one before.</p>
<p>This curve is typical of all approximate indexes. You buy the last few percent dearly. Whether you need them depends on what happens if a neighbour is missing.</p>
''', kw=['small world', 'Watts and Strogatz', 'navigable', 'greedy', 'local minimum', 'beam search'])

K.lesson('layers', 'Layers, M and ef', f'''
<h3>A lottery decides who goes up</h3>
<p>Who decides which vector may stand on the upper layers? You could think of a clever selection, for example the points in the middle of each region. HNSW does something simpler: it draws lots. When a new vector arrives, the computer rolls the dice. In fifteen of sixteen cases the vector stays only in the bottom layer. In one of sixteen cases it may go one layer up, and there it rolls again with the same chance.</p>
<p>Chance is a good choice here. It distributes the upper points evenly over the whole space, without anybody having to know what that space looks like. No later change can spoil the order either, because no one has planned it. If you know the skip list from a course on data structures, you will recognise the principle.</p>
<p>The number 16 is not a law of nature. It is the setting M, the number of connections that a point may have on each layer. With M = 16 about one in 16 vectors goes up.</p>
{fxs(fx('Level of a new vector', 'level = &lfloor; &minus;ln(U) &times; m<sub>L</sub> &rfloor;,  m<sub>L</sub> = 1 / ln(M)', 'U is a random number in (0, 1). So the share of vectors on layer 1 or above is about 1 / M.', key=True),
     fx('Rough memory', 'vectors &times; dims &times; 4 bytes + vectors &times; 2M &times; 4 bytes', 'Layer 0 allows up to 2M links per vector.'))}
<p>The program draws the lots for 100,000 vectors.</p>
{run('levels')}
<p>Of 100,000 vectors, 93,846 stay on the bottom. 5,715 have layer 1 as their highest, 415 have layer 2, and only 24 go higher. In each layer there is about a sixteenth of the one below. The number of layers therefore grows very slowly: for a hundred thousand vectors five are enough, and for a hundred million there are only a few more. This is why the search hardly becomes slower when the collection becomes ten times as large.</p>
<h3>The three dials</h3>
<p>M is the first dial. More connections per point mean more ways and fewer dead ends, so better recall. They also mean more memory and more comparisons at each point. Values between 8 and 48 are usual, and 16 is a good beginning.</p>
<p>The second dial is ef_construction. When a new vector is inserted, the index has to find its neighbours, and it does that with its own search. The length of the list in this search is ef_construction. With a short one the vector may be connected to points that are not really its nearest. Then the road network has bad roads for ever. A larger value costs time only once, when building.</p>
<p>The third dial is ef_search, the length of the list when answering questions. It is the only one that you can change at any time without building again. It must be at least as large as the number of results you want. If you ask for 50 results with a list of 40, you can receive at most 40.</p>
{table(['Setting', 'When it is used', 'Effect of raising it', 'pgvector default'], [
    ['M (m in pgvector)', 'Build', 'Better recall, more memory, slower build', '16'],
    ['ef_construction', 'Build', 'Better graph, slower build', '64'],
    ['ef_search (hnsw.ef_search)', 'Each query', 'Better recall, slower query. Must be at least k', '40']])}
<p>If the recall is too low, always turn ef_search first, because it costs nothing to try. Only if a very long list does not help is the graph itself the problem. Then you build it again with a higher M or a higher ef_construction.</p>
<h3>The price is memory</h3>
<p>A graph is of use only if the computer can jump quickly from one point to the next. Each hop leads to a completely different place in the memory. From main memory this takes a ten thousandth of a millisecond. From an SSD it takes about a tenth of a millisecond, a thousand times longer. So the whole index should be in the main memory, the vectors and the connections.</p>
{run('memory')}
<p>For a million vectors with 768 numbers it is about 3.2 gigabytes. The connections make up only 137 megabytes of that, about 4 percent. The vectors themselves are the heavy part. With ten million vectors and 1,536 numbers it is already 63 gigabytes, and you need a large and expensive machine. This is why the next chapter is about making the vectors smaller. That saves far more than saving on connections.</p>
''', kw=['M', 'ef_construction', 'ef_search', 'levels', 'skip list', 'memory', 'defaults'])

K.lesson('pgvector', 'HNSW in pgvector', f'''
<h3>One line, no training</h3>
<p>In pgvector you write <code>USING hnsw</code> and the operator class for your measure. If you do not specify anything else, m is 16 and ef_construction is 64. At query time the setting is called <code>hnsw.ef_search</code>, and its default is 40.</p>
<p>There is a pleasant difference to IVFFlat. HNSW has no centroids and therefore needs no training. Each vector is inserted alone and connected with those that are already there. So you may create the index on an empty table on the first day, and it grows along with the data.</p>
<h3>The experiment</h3>
<p>It is the same table with 20,000 vectors as in the last chapter, and the exact answer is stored in the table <code>exact</code>. We build a small graph with 8 connections per point and measure the recall with a short and a long list.</p>
{pg('Measure HNSW recall live', HNSWSQL, {2: 'm = 8 links, ef_construction = 32 for a quick build in the browser.', 5: 'A small candidate list.', 10: 'A large candidate list.', 15: 'Index Scan using big_hnsw.'}, setup_sql=BIG)}
<p>Both searches found all 10 true neighbours, even the one with a list of only 10 places. In the last chapter IVFFlat found 7 of 10 with one probe on the same data. A single question is not proof, of course. With another row in place of 7 you may well see a 9. But it fits what larger comparisons show again and again: at the same speed HNSW usually has the better recall.</p>
<p>The last statement shows the plan. The line &ldquo;Index Scan using big_hnsw&rdquo; is what you want to see. The part above it, InitPlan, only fetches the vector of row 7, which serves as the question.</p>
<h3>An index from the first day</h3>
{pg('HNSW on an empty table', EMPTY, {3: 'No training step, so an empty table is fine.', 8: 'volcano facts and earthquakes are nearest.', 11: 'pg_relation_size reports the index size on disk.'})}
<p>The table was empty when the index was created, and still the search finds the two texts about nature, volcano facts and earthquakes, and leaves out cricket. The index takes up 16 kilobytes here. Keep the function <code>pg_relation_size</code> in mind. If you know how large your index is, you know how much memory the server should have.</p>
<p>One practical piece of advice for large tables: if the data is already there, build the index afterwards and not before the loading. Building in one go is faster than inserting a million rows one at a time into a graph. Give the database enough working memory for it with the setting <code>maintenance_work_mem</code>. As soon as the graph no longer fits into it, building becomes many times slower, and pgvector prints a notice about that. Several processor cores can work on it at the same time.</p>
<p>If the table is in use, write <code>CREATE INDEX CONCURRENTLY</code>. It takes longer, but the others can go on writing in the meantime.</p>
{note('pgvector HNSW indexes vectors up to 2,000 dimensions, halfvec up to 4,000, and bit up to 64,000. For a 3,072 dimension model, store halfvec or use Matryoshka to shorten the vectors.', 'exam')}
<p>The limits in the box have a simple reason. PostgreSQL stores everything in pages of 8 kilobytes, and an entry of the index must fit into one page. A vector with 2,000 numbers of 4 bytes takes exactly 8,000 bytes. The type <code>halfvec</code> uses 2 bytes per number, so 4,000 numbers fit. This will help you if your model delivers 3,072 dimensions.</p>
''', kw=['pgvector HNSW', 'USING hnsw', 'hnsw.ef_search', 'm', 'ef_construction', 'maintenance_work_mem', 'parallel build', 'dimension limit'])

K.lesson('compare', 'HNSW against IVF', f'''
<h3>Two ways of sorting a city</h3>
<p>IVF divides the city into districts and searches one district completely. HNSW builds roads and drives to the destination. Both ideas are good, and each has its own trouble.</p>
<p>With IVF you always read whole lists, including the many entries that are far away from the question. With HNSW every step leads closer, and the search looks almost only at points near the destination. For the same recall it needs fewer comparisons. In public comparisons such as ANN-Benchmarks, graph indexes have been at the top for years, as long as everything fits into the memory.</p>
<h3>What HNSW is bad at</h3>
<p>The first is memory, which you have already seen. The second is the time for building. To insert one vector, the index must search for its neighbours, and with a million vectors these are a million searches. IVF needs only a sample for the training and one pass.</p>
<p>The third is deleting. If you remove a point from a road network, all roads through it are interrupted. So most systems only mark it as deleted at first. The search still travels over it but does not return it. In pgvector the regular cleaning, called vacuum, later removes it and repairs the connections. If you delete or change a lot, this work becomes noticeable. If half of all vectors change every night, then building a new index is often more sensible.</p>
<p>The fourth concerns filters. A graph leads to the nearest points, and it does not know that you only want those with the colour red. This is the same problem as with IVF, and it has a chapter of its own.</p>
{versus('HNSW or IVF', ['', 'HNSW', 'IVF (IVFFlat)'], [
    ['Recall per ms', 'Usually best', 'Good'],
    ['Build', 'Slower, more memory', 'Fast after training'],
    ['Training needed', 'No', 'Yes (k-means)'],
    ['Empty table', 'Fine', 'Build after loading data'],
    ['Query dial', 'ef_search', 'probes'],
    ['Deletes', 'Marked, repaired by vacuum', 'Removed from lists'],
    ['Very large scale', 'Memory heavy', 'With PQ, billions']],
    'Pick HNSW by default. Pick IVF for very large or memory tight systems, or when builds must be fast.')}
<h3>How to decide</h3>
<p>Take HNSW if your vectors fit into the memory and change moderately. That is true for most RAG systems, up to some ten million chunks. Take IVF if memory is scarce, if the index is rebuilt from scratch often, or if you want to combine it with strong compression for hundreds of millions of vectors. And take neither if you have 5,000 chunks. Exact search is then fast enough and never misses anything.</p>
<p>A frequent misunderstanding is that HNSW returns the exact result because the recall in tests was 100 percent. It never guarantees that. A vector can be connected so badly that no way leads to it, and then it is not found by any question, no matter how long the list is. This is rare, but it is a good reason to compare with exact search from time to time.</p>
{deep('Relatives of HNSW', '<p>DiskANN from Microsoft Research (Vamana graph, 2019) keeps the graph on SSD with compressed vectors in memory, so one machine can search a billion vectors. Microsoft also added DiskANN to PostgreSQL through the pg_diskann extension on Azure, and pgvectorscale from Timescale offers StreamingDiskANN for PostgreSQL. CAGRA in NVIDIA cuVS builds graph indexes on GPUs. All share HNSW’s core idea of greedy search over a proximity graph.</p>')}
''', kw=['HNSW vs IVF', 'ANN-Benchmarks', 'deletes', 'vacuum', 'DiskANN', 'pgvectorscale', 'CAGRA'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Learning to read the graph</h3>
<p>At the beginning the default values are enough, and for many projects they stay for ever. The first real task is usually the wish for better recall, and you now know in which order the dials are turned: first ef_search, then the graph.</p>
<p>The next step is planning. How large will the index be in a year, does it fit into the memory of the server, and how long does it take to rebuild it if something goes wrong. A building time of six hours is not a problem until the night when you need the index in one hour.</p>
<p>Experts look at how the connections are chosen. HNSW does not simply take the M nearest points. It also makes sure that they lie in different directions, because otherwise all roads would lead into the same small heap, and the way out would be missing. This detail of the paper is responsible for a large part of the good quality.</p>
{ladder(
    '<p>Big roads first, small streets last.</p>',
    '<p>Layers, M, ef_construction, ef_search, USING hnsw in pgvector.</p>',
    '<p>Recall against latency, memory planning, build in parallel, dimension limits and halfvec.</p>',
    '<p>Neighbour selection heuristics, deletes and repair, DiskANN, GPU graph indexes.</p>')}
{grow('Explain the layered map.', 'Build and tune HNSW in pgvector.', 'Size, operate and benchmark graph indexes.')}
<h3>Turn the most important dial</h3>
<p>In this exercise the index exists already. Set the length of the list to 60 and ask for ten neighbours.</p>
{pglab('Ten neighbours with ef_search 60', 'An HNSW index exists on table big. Set <code>hnsw.ef_search</code> to <b>60</b>, then return the <b>id</b> of the 10 rows nearest to the embedding of row 7 using the L2 operator, nearest first.',
       "SET hnsw.ef_search = 10;\nSELECT id FROM big ORDER BY id LIMIT 10;", """SET hnsw.ef_search = 60;
SELECT id FROM big ORDER BY embedding <-> (SELECT embedding FROM big WHERE id = 7) LIMIT 10;""", setup_sql=BIG + 'CREATE INDEX big_hnsw ON big USING hnsw (embedding vector_l2_ops) WITH (m = 8, ef_construction = 32);\n', hint='Set ef_search, then order by distance to the subquery and take 10.')}
<h3>Measure it properly</h3>
<p>In your own lab you can use more data, and there the difference between a short and a long list becomes visible. Write down recall and time for each setting. The point at which the time doubles and the recall hardly grows is the setting you are looking for.</p>
{lab('Recall against ef_search', 'In your Docker lab, load 200,000 random 128 dimension vectors, build HNSW with default settings, and measure recall@10 and time for ef_search 10, 20, 40, 80 and 160. Then rebuild with m = 32 and compare memory with pg_relation_size.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>HNSW connects every vector with its neighbours and puts a few of them on higher layers with long connections. A search jumps from the top into the right region and looks around carefully at the bottom. The list with the length ef decides how carefully. The index needs a lot of memory and time to build, and in return it answers quickly and almost always correctly.</p>
{recap([
    '<b>HNSW</b>: layered proximity graph. Greedy hops on upper layers, beam search with ef at the bottom.',
    '<b>Levels</b>: random, share above layer 0 about 1 / M (m<sub>L</sub> = 1 / ln M).',
    '<b>Dials</b>: M (links), ef_construction (build quality), ef_search (query recall). pgvector defaults 16, 64, 40.',
    '<b>pgvector</b>: USING hnsw, no training, empty table fine, 2,000 dims for vector and 4,000 for halfvec.',
    '<b>Versus IVF</b>: better recall per ms, more memory and slower builds.'],
    'Inside vector search 2.1: quantisation, making vectors smaller.')}
{files('Two tasks: the level of a new vector, and greedy search on a small graph.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What does the H in HNSW stand for?', ['Hash', 'Hierarchical', 'Heap', 'Hybrid'], 1, 'Layers.', 'Hierarchical Navigable Small World.')
K.quiz('e', 'Which layer holds every vector?', ['The top layer', 'Layer 0, the bottom', 'The middle layer', 'None'], 1, 'Bottom.', 'Upper layers hold fewer vectors.')
K.quiz('e', 'Where does an HNSW search start?', ['A random bottom point', 'The entry point on the top layer', 'The newest vector', 'The query'], 1, 'Top.', 'Then it works down.')
K.quiz('m', 'Raising hnsw.ef_search', ['Rebuilds the index', 'Keeps more candidates, raising recall and query time', 'Lowers memory', 'Changes M'], 1, 'Query dial.', 'Set per session or transaction.')
K.quiz('m', 'pgvector’s default m for HNSW?', ['4', '16', '64', '200'], 1, 'Links.', 'ef_construction defaults to 64.')
K.quiz('m', 'Can you create a pgvector HNSW index on an empty table?', ['No, it needs training', 'Yes, HNSW needs no training', 'Only with IVFFlat', 'Only in Pinecone'], 1, 'No k-means.', 'IVFFlat is the one that needs data first.')
K.quiz('m', 'Pure greedy graph search can fail because of', ['Too much memory', 'Local minima, where no neighbour is closer but the true nearest is elsewhere', 'SQL errors', 'Normalisation'], 1, 'Stuck.', 'Layers and ef reduce it.')
K.quiz('h', 'About what share of vectors appear above layer 0 with M = 16?', ['Half', 'About 1 in 16', 'All', 'None'], 1, '1 / M.', 'From mL = 1 / ln(M).')
K.quiz('h', 'A model gives 3,072 dimensions. pgvector HNSW on vector type allows up to', ['16,000', '2,000, so use halfvec (up to 4,000) or shorten the vectors', 'Unlimited', '512'], 1, 'Limit.', 'halfvec indexes up to 4,000 dimensions.')
K.quiz('h', 'Which costs more memory for the same data?', ['HNSW', 'IVFFlat', 'Both equal', 'Neither uses memory'], 0, 'Links.', 'The graph adds about 2M links per vector.')
K.quiz('x', 'Interview: queries are fast but recall@10 is 0.88 on HNSW with defaults. You need 0.97 with p95 under 30 ms. Plan?', ['Switch to exact', 'Raise ef_search step by step and measure recall and p95 each time. If ef_search alone is not enough, rebuild with higher m or ef_construction, and check that the query operator matches the index', 'Lower M', 'Add more rows'], 1, 'Tune and measure.', 'ef_search first because it needs no rebuild.')

K.calc('e', 'An HNSW search visits 600 of 1,000,000 vectors. What fraction in percent?', '0.06', 'Divide, times 100.', ['600 / 1,000,000 = 0.0006.', 'Times 100.', eq('0.06%')], check=0.06, tol=1e-9)
K.calc('e', 'With M = 16, about how many of 160,000 vectors reach layer 1 or higher?', '10000', 'Divide by M.', ['Share is about 1 / 16.', '160,000 / 16.', eq('10,000')], check=10000)
K.calc('m', 'm<sub>L</sub> = 1 / ln(M). For M = 16, give 3 decimals.', '0.361', 'ln 16 = 2.773.', ['ln(16) = 2.7726.', '1 / 2.7726.', eq('0.361')], check=0.361, tol=0.001)
K.calc('m', 'Layer 0 links: 1,000,000 vectors &times; 2M with M = 16, 4 bytes each. Megabytes?', '128', 'Multiply.', ['2M = 32 links per vector.', '1,000,000 &times; 32 &times; 4 = 128,000,000 bytes.', eq('128 MB')], check=128)
K.calc('h', 'Vectors: 1,000,000 &times; 768 &times; 4 bytes. Add the 128 MB of links. Total MB?', '3200', 'Add both.', ['768 &times; 4 = 3,072 bytes per vector.', '3,072 MB for a million vectors.', eq('3,072 + 128 = 3,200 MB')], check=3200)
K.calc('h', 'Recall went from 6 of 10 at ef_search 10 to 10 of 10 at ef_search 100. Gain in percentage points?', '40', 'Difference.', ['60% to 100%.', '100 &minus; 60.', eq('40 points')], check=40)

K.assign('level', 'e', 'The level of a new vector',
         '<p>Write <code>hnsw_level(u, M)</code> that returns floor(&minus;ln(u) &times; 1 / ln(M)) for a random number 0 &lt; u &le; 1. Use math.log and math.floor.</p>',
         '''
import math

def hnsw_level(u, M):
    # your code here
    pass
''', [('hnsw_level(0.5, 16)', 0), ('hnsw_level(0.01, 16)', 1), ('hnsw_level(0.0001, 16)', 3), ('hnsw_level(1.0, 4)', 0)],
         '''
import math

def hnsw_level(u, M):
    return math.floor(-math.log(u) / math.log(M))
''', 'Divide minus ln(u) by ln(M) and round down.', '<p>Small u is rare, so high levels are rare.</p>')
K.assign('greedy', 'm', 'Greedy graph search',
         '<p>Write <code>greedy(points, links, q, start)</code>. points is a list of [x, y], links[i] lists the neighbours of point i. From start, repeatedly move to the neighbour closest to q (math.dist) if it is closer than the current point. Return the list of visited point indexes, start included.</p>',
         '''
import math

def greedy(points, links, q, start):
    # your code here
    pass
''', [('greedy([[1, 1], [3, 2], [5, 1], [6, 4]], [[1], [0, 2], [1, 3], [2]], [6, 4], 0)', [0, 1, 2, 3]), ('greedy([[0, 0], [5, 5]], [[1], [0]], [0, 1], 0)', [0]), ('greedy([[0, 0], [2, 0], [9, 9]], [[1], [0], []], [8, 8], 0)', [0, 1])],
         '''
import math

def greedy(points, links, q, start):
    path, cur = [start], start
    while True:
        best = cur
        for n in links[cur]:
            if math.dist(points[n], q) < math.dist(points[best], q):
                best = n
        if best == cur:
            return path
        cur = best
        path.append(cur)
''', 'Loop until no neighbour beats the current point.', '<p>The third test shows a local minimum: point 2 is nearer but unreachable.</p>')

K.must('HNSW', 'Layered proximity graph (Malkov and Yashunin 2016). Greedy down the layers, beam search with ef at layer 0.')
K.must('Levels', 'level = floor(&minus;ln U &times; mL), mL = 1 / ln M. About 1 / M of vectors above layer 0.')
K.must('Dials', 'M: links and memory. ef_construction: build quality. ef_search: query recall, at least k. pgvector 16, 64, 40.')
K.must('pgvector', 'USING hnsw (col vector_cosine_ops) WITH (m, ef_construction), SET hnsw.ef_search. No training. 2,000 dims vector, 4,000 halfvec.')
K.must('Versus IVF', 'Better recall per ms, more memory, slower builds, deletes repaired by vacuum. DiskANN keeps graphs on SSD.')

T = K.topic(
    slug='rg-hnsw', topic='rg-hnsw', step=(1, 'Exact and clustered search', 'rg-v1', 'Exact search, clustering with IVF and graph search with HNSW.', 'Inside vector search'),
    title='HNSW: graph search with motorways and side streets', short='HNSW indexes', badge='1.3', minutes=60,
    lead='How the Hierarchical Navigable Small World index hops through layers in an animation, small world graphs and greedy search, the M and ef dials, HNSW in pgvector with live recall measurement, and how it compares with IVF.',
    desc='HNSW, hierarchical navigable small world, graph index, layers, greedy search, beam search, M, ef_construction, ef_search, pgvector hnsw, recall, memory, DiskANN, Malkov and Yashunin',
    summary='The layered graph, greedy and beam search, M and ef, HNSW in pgvector with live recall, and HNSW against IVF.',
    keywords=['HNSW', 'graph index', 'ef_search', 'M', 'pgvector'],
    recap='<p>Long links to get close fast, short links to finish precisely, and ef_search to buy recall with a little time.</p>',
    added='2026-12-07')
