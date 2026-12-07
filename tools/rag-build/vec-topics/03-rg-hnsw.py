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
{talk('Think about driving to a friend’s house in another city. You do not take side streets all the way. You get on a motorway, drive close to the right city, take a main road into the right area, and only then use small streets to reach the exact house. HNSW, Hierarchical Navigable Small World, organises vectors the same way. The bottom layer holds every vector, linked to a few close neighbours, like side streets. Fewer vectors appear on the layers above, with longer links, like main roads and motorways. A search starts at the top, hops greedily towards the question, drops down a layer and repeats, then does a careful local search at the bottom. Yury Malkov and Dmitry Yashunin published it in 2016, and today pgvector, Pinecone, Qdrant, Weaviate, Milvus, Elasticsearch and OpenSearch all use it or a close cousin.')}
{wwh('HNSW is a graph index: every vector links to its nearest neighbours, and a few vectors also appear on higher, sparser layers with long links.',
     'It finds near neighbours by visiting a few hundred vectors out of millions, with very high recall. It is the most popular ANN index today.',
     'Search greedily from the entry point on the top layer down to layer 0, then run a beam search that keeps ef candidates. Tune M, ef_construction and ef_search.')}
{scene('driving to a friend’s house', '<p>Motorway to the right city, main road to the right area, side streets to the right door. You never look at most streets in the country, yet you arrive at the exact house. HNSW visits most vectors never, yet lands on the nearest ones.</p>')}
{viz('rghnsw')}
''', kw=['HNSW', 'hierarchical navigable small world', 'graph index', 'layers', 'Malkov', 'greedy search'])

K.lesson('small', 'Small worlds and greedy search', f'''
{talk('HNSW rests on an old idea: small world networks. In 1998 Duncan Watts and Steven Strogatz showed that a network of mostly local links plus a few long range links lets you reach any node in a handful of hops, the six degrees of separation effect. A navigable small world graph lets a simple greedy rule find the way: from where you stand, move to whichever neighbour is closest to the target, and stop when no neighbour is closer. The weakness of pure greedy search is that it can get stuck in a local minimum, a point where every neighbour is farther even though a closer point exists elsewhere. HNSW fights this with the layers, which give long jumps early, and with a candidate list at the bottom.')}
{ts('greedy.ts', GREEDY_TS, {4: 'Each point lists the points it links to.', 11: 'Pick the neighbour closest to the question.', 12: 'If none is closer than where we stand, stop.'})}
{run('nsw')}
''', kw=['small world', 'Watts and Strogatz', 'navigable', 'greedy', 'local minimum', 'beam search'])

K.lesson('layers', 'Layers, M and ef', f'''
{talk('Each new vector gets a random top layer. Most get layer 0 only. About one in M also reaches layer 1, about one in M squared reaches layer 2, and so on, like a skip list. On every layer it reaches, the vector is linked to up to M neighbours, found by a search with a candidate list of size ef_construction. At query time ef_search sets how many candidates the bottom layer search keeps. Bigger M means more links, better recall and more memory. Bigger ef_construction means a better graph and a slower build. Bigger ef_search means better recall and slower queries, and it can change per query.')}
{fxs(fx('Level of a new vector', 'level = &lfloor; &minus;ln(U) &times; m<sub>L</sub> &rfloor;,  m<sub>L</sub> = 1 / ln(M)', 'U is a random number in (0, 1). So the share of vectors on layer 1 or above is about 1 / M.', key=True),
     fx('Rough memory', 'vectors &times; dims &times; 4 bytes + vectors &times; 2M &times; 4 bytes', 'Layer 0 allows up to 2M links per vector.'))}
{run('levels')}
{table(['Setting', 'When it is used', 'Effect of raising it', 'pgvector default'], [
    ['M (m in pgvector)', 'Build', 'Better recall, more memory, slower build', '16'],
    ['ef_construction', 'Build', 'Better graph, slower build', '64'],
    ['ef_search (hnsw.ef_search)', 'Each query', 'Better recall, slower query. Must be at least k', '40']])}
{run('memory')}
''', kw=['M', 'ef_construction', 'ef_search', 'levels', 'skip list', 'memory', 'defaults'])

K.lesson('pgvector', 'HNSW in pgvector', f'''
{talk('In pgvector you create an HNSW index with USING hnsw, the operator class for your distance, and optional m and ef_construction. At query time you set hnsw.ef_search. The experiment below builds an HNSW index on twenty thousand vectors and measures recall against the exact answer at two ef_search values. Unlike IVFFlat, HNSW needs no training, so it can be created on an empty table and filled later. Builds are faster when the graph fits in maintenance_work_mem, and pgvector builds HNSW in parallel when PostgreSQL allows parallel maintenance workers.')}
{pg('Measure HNSW recall live', HNSWSQL, {2: 'm = 8 links, ef_construction = 32 for a quick build in the browser.', 5: 'A small candidate list.', 10: 'A large candidate list.', 15: 'Index Scan using big_hnsw.'}, setup_sql=BIG)}
{pg('HNSW on an empty table', EMPTY, {3: 'No training step, so an empty table is fine.', 8: 'volcano facts and earthquakes are nearest.', 11: 'pg_relation_size reports the index size on disk.'})}
{note('pgvector HNSW indexes vectors up to 2,000 dimensions, halfvec up to 4,000, and bit up to 64,000. For a 3,072 dimension model, store halfvec or use Matryoshka to shorten the vectors.', 'exam')}
''', kw=['pgvector HNSW', 'USING hnsw', 'hnsw.ef_search', 'm', 'ef_construction', 'maintenance_work_mem', 'parallel build', 'dimension limit'])

K.lesson('compare', 'HNSW against IVF', f'''
{talk('Benchmarks such as ANN-Benchmarks consistently place graph indexes like HNSW at the top for recall per millisecond on memory resident data. The price is memory, since the graph links take space, and build time. Deletes are also awkward in graphs: removed points are usually marked and cleaned up later, and pgvector relies on vacuum to repair the graph. IVF is cheaper to build and smaller, and with product quantisation it scales to billions on modest hardware. A sensible default for most RAG systems below a few tens of millions of vectors is HNSW.')}
{versus('HNSW or IVF', ['', 'HNSW', 'IVF (IVFFlat)'], [
    ['Recall per ms', 'Usually best', 'Good'],
    ['Build', 'Slower, more memory', 'Fast after training'],
    ['Training needed', 'No', 'Yes (k-means)'],
    ['Empty table', 'Fine', 'Build after loading data'],
    ['Query dial', 'ef_search', 'probes'],
    ['Deletes', 'Marked, repaired by vacuum', 'Removed from lists'],
    ['Very large scale', 'Memory heavy', 'With PQ, billions']],
    'Pick HNSW by default. Pick IVF for very large or memory tight systems, or when builds must be fast.')}
{deep('Relatives of HNSW', '<p>DiskANN from Microsoft Research (Vamana graph, 2019) keeps the graph on SSD with compressed vectors in memory, so one machine can search a billion vectors. Microsoft also added DiskANN to PostgreSQL through the pg_diskann extension on Azure, and pgvectorscale from Timescale offers StreamingDiskANN for PostgreSQL. CAGRA in NVIDIA cuVS builds graph indexes on GPUs. All share HNSW’s core idea of greedy search over a proximity graph.</p>')}
''', kw=['HNSW vs IVF', 'ANN-Benchmarks', 'deletes', 'vacuum', 'DiskANN', 'pgvectorscale', 'CAGRA'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Beginners picture motorways and side streets. Intermediate learners create HNSW indexes and tune ef_search. Professionals size memory, plan builds and measure recall per setting. Experts understand graph construction heuristics, deletion repair and disk based graph indexes.')}
{ladder(
    '<p>Big roads first, small streets last.</p>',
    '<p>Layers, M, ef_construction, ef_search, USING hnsw in pgvector.</p>',
    '<p>Recall against latency, memory planning, build in parallel, dimension limits and halfvec.</p>',
    '<p>Neighbour selection heuristics, deletes and repair, DiskANN, GPU graph indexes.</p>')}
{grow('Explain the layered map.', 'Build and tune HNSW in pgvector.', 'Size, operate and benchmark graph indexes.')}
{pglab('Ten neighbours with ef_search 60', 'An HNSW index exists on table big. Set <code>hnsw.ef_search</code> to <b>60</b>, then return the <b>id</b> of the 10 rows nearest to the embedding of row 7 using the L2 operator, nearest first.',
       "SET hnsw.ef_search = 10;\nSELECT id FROM big ORDER BY id LIMIT 10;", """SET hnsw.ef_search = 60;
SELECT id FROM big ORDER BY embedding <-> (SELECT embedding FROM big WHERE id = 7) LIMIT 10;""", setup_sql=BIG + 'CREATE INDEX big_hnsw ON big USING hnsw (embedding vector_l2_ops) WITH (m = 8, ef_construction = 32);\n', hint='Set ef_search, then order by distance to the subquery and take 10.')}
{lab('Recall against ef_search', 'In your Docker lab, load 200,000 random 128 dimension vectors, build HNSW with default settings, and measure recall@10 and time for ef_search 10, 20, 40, 80 and 160. Then rebuild with m = 32 and compare memory with pg_relation_size.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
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
