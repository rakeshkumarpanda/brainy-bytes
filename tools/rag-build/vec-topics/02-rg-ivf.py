# Inside vector search 1.2: IVF. Checked against Jegou, Douze and Schmid 2011 (inverted file with product quantization),
# Sivic and Zisserman 2003 (Video Google, inverted files over visual words), Lloyd 1982 (k-means), the FAISS wiki
# (IndexIVFFlat, nlist, nprobe, train before add, guidelines for choosing nlist about 4 to 16 times sqrt(n)), and the
# pgvector README (ivfflat with lists, ivfflat.probes, lists = rows / 1000 up to 1M rows and sqrt(rows) above,
# probes = sqrt(lists) to start, build after the table has data, ivfflat.iterative_scan in 0.8.0), checked by running
# the SQL below in PGlite with pgvector 0.8.7.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from rgkit import see, ts, pg, pglab, lab

chapter('rg-ivf')
K = Kit()

K.code('kmeans', r'''
# k-means in plain Python: the training step of an IVF index
import math, random

random.seed(1)
pts = [(random.gauss(cx, 0.6), random.gauss(cy, 0.6)) for cx, cy in [(2, 2), (8, 3), (5, 8)] for _ in range(20)]
centroids = random.sample(pts, 3)
for round_no in range(5):
    lists = {j: [] for j in range(3)}
    for p in pts:
        j = min(range(3), key=lambda j: math.dist(p, centroids[j]))
        lists[j].append(p)
    centroids = [(sum(x for x, _ in L) / len(L), sum(y for _, y in L) / len(L)) for L in lists.values()]
    print(f"round {round_no + 1}: list sizes {[len(L) for L in lists.values()]}")
print("centroids:", [(round(x, 2), round(y, 2)) for x, y in centroids])
''', long=True)

K.code('ivf', r'''
# A tiny IVF index: train centroids, file every vector under its nearest centroid, then probe a few lists
import numpy as np

rng = np.random.default_rng(0)
centres = rng.uniform(0, 10, size=(20, 8))
data = (centres[rng.integers(0, 20, 5000)] + rng.normal(scale=1.0, size=(5000, 8))).astype(np.float32)

# train: k-means with 20 lists (a few rounds are enough here)
cen = data[rng.choice(5000, 20, replace=False)]
for _ in range(10):
    lab = np.argmin(((data[:, None, :] - cen[None]) ** 2).sum(-1), axis=1)
    cen = np.array([data[lab == j].mean(0) if (lab == j).any() else cen[j] for j in range(20)])
lists = {j: np.where(lab == j)[0] for j in range(20)}

def search(q, k, nprobe):
    order = np.argsort(((cen - q) ** 2).sum(1))[:nprobe]
    ids = np.concatenate([lists[j] for j in order])
    d = ((data[ids] - q) ** 2).sum(1)
    return ids[np.argsort(d)[:k]], len(ids)

queries = data[rng.choice(5000, 50, replace=False)] + rng.normal(scale=0.3, size=(50, 8))
truth = [set(np.argsort(((data - q) ** 2).sum(1))[:10]) for q in queries]
for nprobe in [1, 2, 4, 8, 20]:
    rec, scanned = 0, 0
    for q, t in zip(queries, truth):
        got, n = search(q, 10, nprobe)
        rec += len(t & set(got.tolist())) / 10
        scanned += n
    print(f"nprobe {nprobe:2d}: recall@10 {rec / 50:.3f}, scanned {scanned / 50:6.0f} of 5000 vectors")
''', long=True)

K.code('rules', r'''
# pgvector starting points for IVFFlat: lists from the row count, probes from lists
import math

for rows in [10_000, 500_000, 1_000_000, 10_000_000]:
    lists = rows // 1000 if rows <= 1_000_000 else int(math.sqrt(rows))
    probes = max(1, round(math.sqrt(lists)))
    per_list = rows / lists
    print(f"{rows:>10,} rows -> lists {lists:5d}, probes {probes:3d}, about {per_list:7.0f} rows per list,"
          f" scans about {probes * per_list:9,.0f} rows per query")
''')

IVF_TS = '''// Probe the nearest clusters only: the query side of an IVF index
type Vec = number[];
const centroids: Vec[] = [[2, 2], [8, 3], [5, 8]];
const lists: Vec[][] = [
  [[1.5, 2.2], [2.4, 1.6], [2.1, 2.9]],
  [[7.6, 3.3], [8.4, 2.5], [8.9, 3.8]],
  [[4.2, 8.1], [5.6, 7.4], [5.1, 8.9]],
];
const dist = (a: Vec, b: Vec): number => Math.hypot(a[0] - b[0], a[1] - b[1]);

function ivfSearch(q: Vec, k: number, nprobe: number): { found: Vec[]; scanned: number } {
  const order = centroids.map((c, j) => ({ j, d: dist(c, q) })).sort((a, b) => a.d - b.d).slice(0, nprobe);
  const candidates = order.flatMap((o) => lists[o.j]);
  const found = candidates.sort((a, b) => dist(a, q) - dist(b, q)).slice(0, k);
  return { found, scanned: candidates.length };
}

console.log(ivfSearch([6, 5], 2, 1));
console.log(ivfSearch([6, 5], 2, 2));'''

BIG = '''
SELECT setseed(0.42);
CREATE TABLE big AS
SELECT i AS id, (SELECT array_agg(random())::vector(8) FROM generate_series(1, 8) WHERE i > 0) AS embedding
FROM generate_series(1, 20000) AS i;
'''

IVFSQL = '''-- Build an IVFFlat index with 100 lists on 20,000 random 8 number vectors
CREATE INDEX big_ivf ON big USING ivfflat (embedding vector_l2_ops) WITH (lists = 100);

-- Search with only 1 list probed, and keep the answer
SET ivfflat.probes = 1;
CREATE TABLE approx AS
SELECT id FROM big ORDER BY embedding <-> (SELECT embedding FROM big WHERE id = 7) LIMIT 10;

-- The exact answer: turn index scans off so PostgreSQL scans every row
SET enable_indexscan = off;
CREATE TABLE exact AS
SELECT id FROM big ORDER BY embedding <-> (SELECT embedding FROM big WHERE id = 7) LIMIT 10;
RESET enable_indexscan;

-- Recall@10 with probes = 1: how many of the true 10 did the index find?
SELECT count(*) AS found_of_10 FROM approx JOIN exact USING (id);

-- Probe 10 lists instead and measure again
SET ivfflat.probes = 10;
SELECT count(*) AS found_of_10
FROM (SELECT id FROM big ORDER BY embedding <-> (SELECT embedding FROM big WHERE id = 7) LIMIT 10) a
JOIN exact USING (id);'''

PLAN = '''CREATE INDEX big_ivf ON big USING ivfflat (embedding vector_l2_ops) WITH (lists = 100);

-- The plan now uses the index to produce rows in distance order
EXPLAIN (COSTS OFF)
SELECT id FROM big ORDER BY embedding <-> '[0.5,0.5,0.5,0.5,0.5,0.5,0.5,0.5]' LIMIT 5;

-- The operator must match the index's operator class. Cosine distance cannot use an L2 index:
EXPLAIN (COSTS OFF)
SELECT id FROM big ORDER BY embedding <=> '[0.5,0.5,0.5,0.5,0.5,0.5,0.5,0.5]' LIMIT 5;'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'IVF: an index made of clusters', f'''
{talk('Picture a library with a million books and no catalogue. To find books about volcanoes you would have to check every shelf. Now imagine the books are grouped into a few hundred sections, each with a sign saying what it holds. You read the signs, walk to the two or three sections that match volcanoes, and only search those shelves. That is an inverted file index, IVF. Ahead of time the vectors are grouped into clusters with k-means. Each cluster keeps a list of its vectors. At question time you compare the question with the cluster centres only, then search inside the nearest few lists.')}
{wwh('An IVF index groups vectors into nlist clusters with k-means and stores an inverted list per cluster. A search scans only the nprobe nearest lists.',
     'It cuts the work per query from n vectors to about nprobe &times; n / nlist, with a small, tunable loss of recall.',
     'Train centroids on a sample, assign every vector to its nearest centroid, then at query time rank centroids and scan the top nprobe lists exactly.')}
{scene('library sections', '<p>A school library with signs on every section: Science, History, Stories, Sports. Looking for a book on volcanoes, you go straight to Science and maybe Geography. You might miss a volcano story shelved under Stories, which is exactly the recall you trade for speed.</p>')}
{viz('rgivf')}
''', kw=['IVF', 'inverted file', 'clusters', 'centroids', 'nlist', 'nprobe', 'k-means'])

K.lesson('train', 'Training with k-means', f'''
{talk('The clusters come from k-means, an algorithm from the 1950s, published by Stuart Lloyd in 1982. Pick k starting centres. Assign every point to its nearest centre. Move each centre to the average of its points. Repeat until the centres stop moving. For an IVF index, k is nlist, the number of lists. Training needs real data, because the centres must sit where the vectors actually are. That is why FAISS asks you to call train before add, and why pgvector recommends building an IVFFlat index only after the table has data. If you build it on an empty table, the clusters are meaningless and recall suffers.')}
{steps('k-means in four steps', [
    'Choose k starting centres, for example k random vectors.',
    '<b>Assign</b>: every vector joins the list of its nearest centre.',
    '<b>Update</b>: move every centre to the average of its list.',
    'Repeat assign and update until the lists stop changing much.'])}
{run('kmeans')}
{note('If your data changes a lot after the index is built, for example a new product line, the old centres no longer fit. Lists become uneven and recall drops. Rebuild the IVF index from time to time.', 'warn')}
''', kw=['k-means', 'Lloyd', 'training', 'train before add', 'centroids', 'data drift', 'rebuild'])

K.lesson('probe', 'nlist and nprobe: the two dials', f'''
{talk('Two settings control an IVF index. nlist is how many clusters you make when building. More lists means each list is shorter, so scanning one list is faster, but the true neighbours are more likely to be split across lists. nprobe is how many lists you search for each question. It is chosen at query time, so you can tune it without rebuilding. More probes means higher recall and more work. With nprobe equal to nlist you are back to exact search. The program builds a real IVF index on five thousand vectors and shows recall climbing as nprobe grows.')}
{fx('Vectors scanned by one IVF query', 'scanned &asymp; nprobe &times; n / nlist  (+ nlist centroid comparisons)', 'n vectors, nlist lists of about equal size.', key=True)}
{run('ivf')}
{ts('ivf_search.ts', IVF_TS, {12: 'Rank the centroids by distance to the question and keep nprobe of them.', 13: 'Join the lists of those clusters.', 14: 'Exact search, but only inside the probed lists.'})}
''', kw=['nlist', 'nprobe', 'recall', 'speed', 'tuning', 'lists'])

K.lesson('pgvector', 'IVFFlat in pgvector', f'''
{talk('pgvector calls its IVF index IVFFlat, because the vectors in each list are stored in full, flat, with no compression. You create it with USING ivfflat, pick the operator class for your distance, and set lists. At query time you set ivfflat.probes. The first example is a real experiment you can run here: it builds the index, searches with one probe, computes the exact answer with index scans turned off, and counts how many of the true ten neighbours the index found. Then it raises probes to ten and counts again. Press Step to watch each statement.')}
{pg('Measure IVFFlat recall live', IVFSQL, {2: 'lists = 100 clusters, built from the rows already in the table.', 5: 'Search only the single nearest list.', 10: 'Turning index scans off forces an exact scan for the ground truth.', 15: 'Recall@10 with one probe.', 18: 'Ten probes: much closer to exact.'}, setup_sql=BIG)}
{pg('See the index in the plan', PLAN, {4: 'Index Scan using big_ivf: rows come out in distance order.', 8: 'A cosine query cannot use an L2 index, so it falls back to a full scan and sort.'}, setup_sql=BIG)}
{table(['Setting', 'Where', 'Starting point from the pgvector README'], [
    ['lists', 'CREATE INDEX ... WITH (lists = N)', 'rows / 1000 up to 1 million rows, sqrt(rows) above that'],
    ['ivfflat.probes', 'SET ivfflat.probes = N (session or transaction)', 'sqrt(lists), then raise for recall'],
    ['Operator class', 'vector_l2_ops, vector_ip_ops, vector_cosine_ops, bit_hamming_ops', 'Match the query operator'],
    ['Build time', 'After the table has data', 'Rebuild when the data shifts a lot']])}
{run('rules')}
''', kw=['IVFFlat', 'pgvector', 'lists', 'ivfflat.probes', 'operator class', 'EXPLAIN', 'recall measurement'])

K.lesson('limits', 'Strengths and weak spots of IVF', f'''
{talk('IVF builds quickly, uses little extra memory, and pairs naturally with compression: FAISS combines it with product quantisation as IVFPQ to search billions of vectors. Its weak spots are the edges between clusters, where a true neighbour sits just over the border, data drift after training, and very uneven lists. Filters also hurt it: if you ask for the ten nearest red shoes and only a few red shoes live in the probed lists, you get fewer than ten results. pgvector 0.8.0 added iterative index scans for this, which the filtered search chapter covers.')}
{versus('IVF at a glance', ['', 'Good', 'Watch out'], [
    ['Build', 'Fast, little memory', 'Needs data first (training)'],
    ['Search', 'Tunable with nprobe at query time', 'Neighbours across cluster borders'],
    ['Updates', 'Inserts go to the nearest list', 'Drift makes lists uneven, rebuild'],
    ['Scale', 'With PQ, billions of vectors (IVFPQ)', 'Filters can return too few rows']],
    'IVF is simple and cheap. HNSW usually gives better recall per millisecond, as the next chapter shows.')}
{deep('Where the name comes from', '<p>An inverted file is the classic structure of text search engines: for each word, the list of documents that contain it (the inverted index of Foundations 1.2). In 2003 Sivic and Zisserman’s Video Google system used the same idea for images, with clusters of image features as “visual words”. Jégou, Douze and Schmid’s 2011 paper on product quantization built the IVFADC index on top of it, and FAISS made IVF the workhorse of large scale vector search.</p>')}
''', kw=['IVFPQ', 'cluster borders', 'drift', 'uneven lists', 'filters', 'iterative scan', 'Video Google'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Beginners understand the library sections. Intermediate learners build IVFFlat and tune probes. Professionals pick lists from the data size, rebuild after drift, and measure recall against exact search. Experts combine IVF with quantisation, GPUs and re-ranking for billion scale search.')}
{ladder(
    '<p>Sort books into sections, search only the right sections.</p>',
    '<p>k-means, nlist, nprobe, IVFFlat in pgvector, ivfflat.probes.</p>',
    '<p>Rules of thumb for lists and probes, recall measured against exact search, rebuilding after drift.</p>',
    '<p>IVFPQ, GPU IVF in FAISS, balanced clustering, multi-probe tuning per query.</p>')}
{grow('Explain clusters and probes.', 'Build and tune IVFFlat.', 'Run IVF at billion scale with quantisation.')}
{pglab('Recall with 3 probes', 'An IVFFlat index with 100 lists exists on table big. Set <code>ivfflat.probes</code> to <b>3</b>, then return the <b>id</b> of the 5 rows nearest to the embedding of row 7 using the L2 operator, nearest first.',
       "SET ivfflat.probes = 1;\nSELECT id FROM big ORDER BY id LIMIT 5;", """SET ivfflat.probes = 3;
SELECT id FROM big ORDER BY embedding <-> (SELECT embedding FROM big WHERE id = 7) LIMIT 5;""", setup_sql=BIG + 'CREATE INDEX big_ivf ON big USING ivfflat (embedding vector_l2_ops) WITH (lists = 100);\n', hint='Change the SET, then order by the L2 distance to the subquery.')}
{lab('Tune probes on your lab', 'In your Docker lab, load 100,000 random vectors of 128 dimensions, build IVFFlat with lists = 100, and measure recall@10 for probes 1, 3, 10 and 30 with the exact trick from lesson 4. Time each query with <code>\\timing</code> and draw recall against time.')}
''', kw=['beginner', 'expert', 'tuning'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>IVF</b>: k-means into nlist lists, scan only the nprobe nearest lists.',
    '<b>Work</b>: about nprobe &times; n / nlist vectors plus nlist centroids.',
    '<b>Train</b> on real data first. Rebuild after drift.',
    '<b>pgvector IVFFlat</b>: WITH (lists = rows / 1000), SET ivfflat.probes = sqrt(lists) to start.',
    '<b>Weak spots</b>: cluster borders, drift, filters. Strength: cheap, pairs with PQ.'],
    'Inside vector search 1.3: HNSW, the graph index most databases use.')}
{files('Two tasks: assign vectors to their nearest centroid, and estimate the vectors scanned by IVF.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'In IVF, what is a list?', ['A user list', 'The vectors assigned to one cluster centroid', 'A to do list', 'A sorted array of all vectors'], 1, 'One per cluster.', 'Inverted list per centroid.')
K.quiz('e', 'Which algorithm makes the IVF clusters?', ['Quick sort', 'k-means', 'BM25', 'Dijkstra'], 1, 'Centroids.', 'Lloyd’s algorithm.')
K.quiz('e', 'nprobe is', ['The number of clusters to build', 'The number of clusters to search per query', 'The vector size', 'The number of results'], 1, 'Query time.', 'nlist is set at build time.')
K.quiz('m', 'Raising nprobe usually', ['Lowers recall and time', 'Raises recall and time', 'Changes the clusters', 'Deletes data'], 1, 'More lists scanned.', 'Recall against speed.')
K.quiz('m', 'Why build an IVFFlat index only after loading data?', ['Syntax rules', 'The centroids are trained from the data that is there', 'To save disk', 'It is faster to type'], 1, 'Training.', 'Empty table, meaningless centroids.')
K.quiz('m', 'pgvector’s suggested lists for 500,000 rows?', ['50', '500', '5,000', '707'], 1, 'rows / 1000.', 'sqrt(rows) applies above 1 million.')
K.quiz('m', 'nprobe = nlist means', ['Nothing is searched', 'Every list is searched, which is exact search', 'Random results', 'An error'], 1, 'All lists.', 'Plus the centroid comparisons.')
K.quiz('h', 'Why can IVF miss a true neighbour?', ['Bad SQL', 'It may sit in a list just across a cluster border that was not probed', 'Vectors are deleted', 'Floats round'], 1, 'Borders.', 'Probe more lists to catch them.')
K.quiz('h', 'An index uses vector_l2_ops. A query orders by &lt;=&gt;. What happens?', ['It uses the index', 'It cannot use the index and scans every row', 'Error', 'It converts automatically'], 1, 'Operator class.', 'EXPLAIN shows Seq Scan and Sort.')
K.quiz('h', 'FAISS IVFPQ combines IVF with', ['Graphs', 'Product quantisation to compress vectors', 'Encryption', 'BM25'], 1, 'Compression.', 'For billions of vectors.')
K.quiz('x', 'Interview: an IVFFlat index gave 0.95 recall at launch and 0.80 six months later with the same probes. Why, and what do you do?', ['Hardware aged', 'New data drifted away from the trained centroids, making lists uneven. Re-measure, rebuild the index on current data, and schedule rebuilds or move to HNSW', 'Users changed', 'Nothing'], 1, 'Drift.', 'IVF centroids are trained once.')

K.calc('e', '1,000,000 vectors in 1,000 lists of equal size. Vectors per list?', '1000', 'Divide.', ['n = 1,000,000.', 'nlist = 1,000.', eq('1,000 per list')], check=1000)
K.calc('e', 'nprobe = 10 with 1,000 vectors per list. Vectors scanned (ignore centroids)?', '10000', 'Multiply.', ['10 lists.', '1,000 each.', eq('10,000')], check=10000)
K.calc('m', 'pgvector rule: lists for 4,000,000 rows (above 1 million, use sqrt)?', '2000', 'Square root.', ['Above 1 million rows.', 'lists = &radic;4,000,000.', eq('2,000')], check=2000)
K.calc('m', 'Starting probes for 2,500 lists (sqrt rule)?', '50', 'Square root.', ['probes = &radic;lists.', '&radic;2,500.', eq('50')], check=50)
K.calc('h', 'n = 10,000,000, nlist = 4,000, nprobe = 20. Vectors scanned plus centroid checks?', '54000', 'nprobe &times; n / nlist + nlist.', ['n / nlist = 2,500 per list.', '20 &times; 2,500 = 50,000.', eq('50,000 + 4,000 = 54,000')], check=54000)
K.calc('h', 'Speed up of that query over exact search? Give 1 decimal.', '185.2', '10,000,000 / 54,000.', ['Exact scans 10,000,000.', 'IVF checks 54,000.', eq('10,000,000 / 54,000 = 185.2 times')], check=round(10_000_000 / 54_000, 1), tol=0.05)

K.assign('assign', 'e', 'Assign vectors to centroids',
         '<p>Write <code>assign(points, centroids)</code>. Return a list with, for every point, the index of its nearest centroid by Euclidean distance (math.dist). Ties go to the smaller index.</p>',
         '''
import math

def assign(points, centroids):
    # your code here
    pass
''', [('assign([[0, 0], [9, 9], [1, 1]], [[0, 0], [10, 10]])', [0, 1, 0]), ('assign([[5, 5]], [[0, 0], [10, 10]])', [0]), ('assign([], [[1, 1]])', [])],
         '''
import math

def assign(points, centroids):
    return [min(range(len(centroids)), key=lambda j: (math.dist(p, centroids[j]), j)) for p in points]
''', 'For each point, take min over centroid indexes by distance.', '<p>This is the assign step of k-means and of adding vectors to an IVF index.</p>')
K.assign('scan', 'm', 'Estimate IVF work',
         '<p>Write <code>ivf_cost(n, nlist, nprobe)</code> that returns the vectors compared by one query: nprobe &times; n / nlist (as an int, rounded down) plus nlist for the centroids. If nprobe is larger than nlist, treat it as nlist.</p>',
         '''
def ivf_cost(n, nlist, nprobe):
    # your code here
    pass
''', [('ivf_cost(1000000, 1000, 10)', 11000), ('ivf_cost(10000000, 4000, 20)', 54000), ('ivf_cost(100, 10, 50)', 110)],
         '''
def ivf_cost(n, nlist, nprobe):
    nprobe = min(nprobe, nlist)
    return nprobe * n // nlist + nlist
''', 'Clamp nprobe first, then use integer division.', '<p>Use it to compare settings before you run anything.</p>')

K.must('IVF', 'k-means into nlist clusters, inverted list per centroid, query scans the nprobe nearest lists.')
K.must('Cost', 'About nprobe &times; n / nlist vectors plus nlist centroids per query. nprobe = nlist is exact.')
K.must('Training', 'Centroids come from data: train before add, build pgvector IVFFlat after loading, rebuild after drift.')
K.must('pgvector', 'USING ivfflat (col vector_l2_ops) WITH (lists = rows/1000 or sqrt(rows)), SET ivfflat.probes = sqrt(lists) to start.')
K.must('Limits', 'Cluster borders, drift, uneven lists, filters returning too few rows. Strength: cheap and pairs with PQ.')

T = K.topic(
    slug='rg-ivf', topic='rg-ivf', step=(1, 'Exact and clustered search', 'rg-v1', 'Exact search, clustering with IVF and graph search with HNSW.', 'Inside vector search'),
    title='IVF: search only the nearest clusters', short='IVF indexes', badge='1.2', minutes=55,
    lead='How an inverted file index clusters vectors with k-means, how nlist and nprobe trade recall for speed in an animation and a real experiment, and how to build and tune IVFFlat in pgvector while measuring its recall live.',
    desc='IVF, inverted file index, k-means, centroids, nlist, nprobe, IVFFlat, pgvector, ivfflat.probes, lists, recall, training, data drift, IVFPQ, FAISS',
    summary='k-means clusters, nlist and nprobe, IVFFlat in pgvector with live recall measurement, and IVF’s weak spots.',
    keywords=['IVF', 'IVFFlat', 'k-means', 'nprobe', 'recall'],
    recap='<p>Cluster once, search a few clusters per question, and tune probes until recall is good enough for the speed you need.</p>',
    added='2026-12-07')
