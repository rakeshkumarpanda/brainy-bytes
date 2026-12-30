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
<h3>A library without signs</h3>
<p>A library has one million books and not a single sign. Someone wants to read about volcanoes. The only sure way is to walk along every shelf and look at every book. This is the exact search from the last chapter.</p>
<p>Now the librarians take a week and sort. They form a few hundred sections, and at the entrance of each section hangs a sign: natural sciences, travel, cooking, history. The next visitor reads the signs first. That takes a minute. Then they go to the section natural sciences, perhaps also to travel, and look through only these shelves.</p>
<p>Two things have changed. The visitor finds books about volcanoes after ten minutes and not after a month. And they may miss one, because a novel about a volcano stands among the novels, and nobody went there. Speed was bought with a small risk.</p>
{scene('library sections', '<p>A school library with signs on every section: Science, History, Stories, Sports. Looking for a book on volcanoes, you go straight to Science and maybe Geography. You might miss a volcano story shelved under Stories, which is exactly the recall you trade for speed.</p>')}
<h3>The same with vectors</h3>
<p>An IVF index does the week of sorting for vectors. IVF stands for inverted file. The vectors are divided into groups in such a way that similar ones land in the same group. Such a group is called a cluster. For each cluster the index calculates the middle, the average of all its vectors, which is called the centroid. The centroid is the sign at the entrance. And each cluster has a list with the vectors that belong to it.</p>
<p>The search has two steps. First the question is compared only with the centroids. If there are 1,000 clusters, these are 1,000 comparisons. Then the nearest clusters are chosen, for example ten, and only the vectors in these ten lists are compared exactly.</p>
<p>Let us calculate what is gained. With a million vectors in 1,000 clusters, each list has about 1,000 entries. Ten lists are 10,000 vectors. Together with the centroids this is 11,000 comparisons and not 1,000,000. That is about ninety times less.</p>
{wwh('An IVF index groups vectors into nlist clusters with k-means and stores an inverted list per cluster. A search scans only the nprobe nearest lists.',
     'It cuts the work per query from n vectors to about nprobe &times; n / nlist, with a small, tunable loss of recall.',
     'Train centroids on a sample, assign every vector to its nearest centroid, then at query time rank centroids and scan the top nprobe lists exactly.')}
<h3>See the border do its damage</h3>
<p>In the animation there are 48 points in 6 clusters. The diamonds are the centroids. The question lies at (5.2, 4.6), and at first only one list is searched. Look closely at the points around the question: do they really all have the same colour?</p>
{viz('rgivf')}
<p>One list was searched. That cost 9 distance checks and 6 more for the centroids, so 15 in place of 48. Five results came back, but only 4 of them belong to the true five nearest. The recall is 80 percent. The missing neighbour is close to the question, but it carries another colour. It lies just behind the border of the neighbouring cluster, and that list was never opened.</p>
<p>This is the typical mistake of IVF, and it always happens in the same place. A question in the middle of a cluster has all its neighbours around it in the same list. A question near a border has some of them on the other side. Now raise the number of lists to 2 and play it again. The neighbour from the other side appears, and the number of comparisons grows.</p>
''', kw=['IVF', 'inverted file', 'clusters', 'centroids', 'nlist', 'nprobe', 'k-means'])

K.lesson('train', 'Training with k-means', f'''
<h3>Where do good groups come from</h3>
<p>The librarians knew what the books are about. An index knows nothing about its vectors. It must find the groups in the numbers alone, and it uses a method for this that is called k-means. The k is the number of groups that you want.</p>
<p>Imagine a village festival with people standing all over a meadow, and three tents have to be placed so that nobody has a long way. You put the three tents anywhere. Every person walks to the nearest one. Now you see that one tent stands at the edge of its group, so you move each tent into the middle of the people who came to it. For some people another tent is now nearer, and they change. You move the tents again. After a few rounds nobody changes any more, and each tent stands in the middle of its group.</p>
<p>That is the entire algorithm. The people are the vectors, and the tents are the centroids.</p>
{steps('k-means in four steps', [
    'Choose k starting centres, for example k random vectors.',
    '<b>Assign</b>: every vector joins the list of its nearest centre.',
    '<b>Update</b>: move every centre to the average of its list.',
    'Repeat assign and update until the lists stop changing much.'])}
<p>The method is old. Stuart Lloyd described it at Bell Labs in 1957 for a problem in telephone technology, and it was published officially only in 1982.</p>
<h3>Watch it settle down</h3>
<p>The program scatters 60 points around three places: 20 around (2, 2), 20 around (8, 3) and 20 around (5, 8). It does not tell the algorithm where these places are. The three starting centroids are chosen at random from the points. After each round the program prints how many points each group has.</p>
{run('kmeans')}
<p>After the first round the groups have 27, 9 and 24 points. The start was unlucky: probably two centroids were in the same heap. After the second round there are 20 in each group, and then nothing changes any more. The three centroids at the end are at (8.02, 2.92), (2.04, 2.09) and (4.96, 7.78). These are almost exactly the places around which we had scattered the points. The algorithm has found the structure without being told of it.</p>
<p>With real embeddings it is not so tidy. There are no three clear heaps, but a large cloud with denser and thinner regions. Then k-means simply divides the cloud into reasonable pieces. For the search this is good enough. The groups do not have to mean anything. They only have to keep neighbours together most of the time.</p>
<h3>Why an index needs data before it is built</h3>
<p>From this follows a rule that surprises many people. The centroids can only be placed sensibly if the vectors are already there. If you create the index on an empty table and add the data afterwards, the tents were put up before anybody came to the festival. They stand anywhere, and all later vectors are assigned to these poor centroids. The search works, but with bad recall.</p>
<p>So the order is: first fill the table, then build the index. The library FAISS makes this very clear by having a separate step called train, which must run before the first vector is added.</p>
<p>It is not necessary to use all vectors for the training. A sample of about 50 to 250 for each cluster is enough to find good centroids. That is why training on many millions of vectors still takes only minutes.</p>
<h3>When the world changes</h3>
<p>After the building, new vectors keep coming. Each is put into the list of the nearest centroid, and the centroids stay where they are. This works well as long as the new texts resemble the old ones. If a shop for clothes starts to sell furniture, then all the furniture lands in the one or two lists that happen to be nearest. These lists become very long, and each search that opens them becomes slow.</p>
<p>This slow change is called drift. You recognise it by lists of very different lengths, and by a recall that falls although nobody has changed anything. The remedy is to build the index again, with centroids that fit the data of today.</p>
{note('If your data changes a lot after the index is built, for example a new product line, the old centres no longer fit. Lists become uneven and recall drops. Rebuild the IVF index from time to time.', 'warn')}
''', kw=['k-means', 'Lloyd', 'training', 'train before add', 'centroids', 'data drift', 'rebuild'])

K.lesson('probe', 'nlist and nprobe: the two dials', f'''
<h3>Two decisions</h3>
<p>An IVF index has two dials. The first is the number of clusters, usually called nlist. You choose it when you build the index, and it cannot be changed afterwards without building again. The second is the number of lists that are opened for a question, called nprobe. You choose it for each search, and you can change it at any time.</p>
<p>Let us think about what each dial does. If you make many clusters, each list is short and quickly read. But the space is cut into many small pieces, so there are more borders, and the neighbours of a question are distributed over more lists. If you make few clusters, there are fewer borders, but each list is long. With one single cluster you would have exact search again.</p>
<p>If you open many lists, you find more neighbours and need more time. If you open all of them, you have looked at everything, and the result is exact.</p>
{fx('Vectors scanned by one IVF query', 'scanned &asymp; nprobe &times; n / nlist  (+ nlist centroid comparisons)', 'n vectors, nlist lists of about equal size.', key=True)}
<p>The formula says how many vectors are read. With 1,000,000 vectors, 1,000 lists and 10 probes it is 10 × 1,000,000 ÷ 1,000 = 10,000. On top of that come the 1,000 comparisons with the centroids. If you made 100,000 lists, each of them would have only 10 vectors, but then the 100,000 comparisons with centroids would be the expensive part. This is why sensible values lie somewhere in the middle, often near the square root of the number of vectors.</p>
<h3>A real index in forty lines</h3>
<p>The next program builds the entire thing: 5,000 vectors with 8 numbers, k-means with 20 clusters, and a search with an adjustable number of lists. For 50 questions it compares the result with the exact search and prints the recall and the number of vectors that were read.</p>
{run('ivf')}
<p>The first line is remarkable. With a single list the search reads 280 of 5,000 vectors, less than 6 percent, and finds 98.8 percent of the true neighbours. With four lists it finds all of them and has read a fifth. The last line with all 20 lists is the exact search, and it brings nothing more.</p>
<p>Be careful with this result. It is so good because our data consists of 20 clear heaps and we made exactly 20 clusters. Real embeddings have no such clear heaps, and there one list often gives a recall of only 40 to 70 percent. The shape of the curve is the same, however: it rises steeply in the beginning and then becomes flat. The first additional lists bring a lot, and the later ones only cost time. You look for the point where the curve bends.</p>
<h3>A miss that you can calculate by hand</h3>
<p>The TypeScript program has three clusters with three vectors each, and the question lies at (6, 5), between two of them.</p>
{ts('ivf_search.ts', IVF_TS, {12: 'Rank the centroids by distance to the question and keep nprobe of them.', 13: 'Join the lists of those clusters.', 14: 'Exact search, but only inside the probed lists.'})}
<p>With one list the second result is (8.9, 3.8). With two lists it is (5.6, 7.4). Let us calculate the distances. From (6, 5) to (8.9, 3.8) it is &radic;(2.9² + 1.2²) = 3.14. To (5.6, 7.4) it is &radic;(0.4² + 2.4²) = 2.43. So the second one is clearly closer, and the search with one list has missed it.</p>
<p>Why did it not open that list? The centroids are at (8, 3) and (5, 8). The question is 2.83 away from the first and 3.16 from the second. So the first list was the nearest, although the better neighbour was in the second. The centroid says where the middle of a group is. It does not say how far the group reaches in your direction.</p>
''', kw=['nlist', 'nprobe', 'recall', 'speed', 'tuning', 'lists'])

K.lesson('pgvector', 'IVFFlat in pgvector', f'''
<h3>The name says how it stores</h3>
<p>In pgvector this index is called IVFFlat. Flat means that the vectors stand in the lists completely and without compression. You build it with one line. You choose the operator class, which must match your measure, and the number of lists.</p>
<p>The number of lists belongs to the index. The number of probes is a setting of your session: <code>SET ivfflat.probes = 10</code>. It is a good idea to use <code>SET LOCAL</code> inside a transaction, because then the setting ends with the transaction. Otherwise it stays with the connection, and the next user of that connection gets your value too.</p>
<h3>Measure the recall yourself</h3>
<p>The following example is a real experiment with 20,000 vectors. It builds an index with 100 lists, asks one question with a single probe, and stores the ten results. Then it switches the index off, asks the same question exactly, and counts how many of the results agree. After that it repeats the search with 10 probes. Run it step by step.</p>
{pg('Measure IVFFlat recall live', IVFSQL, {2: 'lists = 100 clusters, built from the rows already in the table.', 5: 'Search only the single nearest list.', 10: 'Turning index scans off forces an exact scan for the ground truth.', 15: 'Recall@10 with one probe.', 18: 'Ten probes: much closer to exact.'}, setup_sql=BIG)}
<p>With one probe the index found 7 of the true 10 neighbours. It read about 1 percent of the table for this. With ten probes it found all 10 and read about a tenth. These random vectors are hard for IVF, since they have no clusters at all. That is why one list was not enough here, while it was nearly enough in the Python example.</p>
<p>Note the trick with <code>enable_indexscan</code>. You do not have to delete the index to get an exact result. You only forbid its use for a moment. With this method you can check the recall of a running system at any time with real questions, and you should do so regularly.</p>
<h3>Is the index used at all</h3>
<p>An index that is not used costs memory and brings nothing. So we look at the plan.</p>
{pg('See the index in the plan', PLAN, {4: 'Index Scan using big_ivf: rows come out in distance order.', 8: 'A cosine query cannot use an L2 index, so it falls back to a full scan and sort.'}, setup_sql=BIG)}
<p>In the first plan it says &ldquo;Index Scan using big_ivf&rdquo;. The second query is the same except for one sign: it asks for the cosine distance, and the index was built for the Euclidean one. PostgreSQL then reads the whole table with a Seq Scan. The result is correct and slow. Mistakes like this do not cause an error, so it helps to look at the plan once for every query in your program.</p>
<p>There is a second frequent reason. The index only works if the query has the form ORDER BY distance LIMIT number. Without LIMIT the database would have to sort everything anyway and ignores the index.</p>
<h3>Values to start with</h3>
<p>The authors of pgvector give a rule of thumb. For up to a million rows, take the number of rows divided by 1,000 as the number of lists. Above that, take the square root of the number of rows. For the probes start with the square root of the number of lists.</p>
{table(['Setting', 'Where', 'Starting point from the pgvector README'], [
    ['lists', 'CREATE INDEX ... WITH (lists = N)', 'rows / 1000 up to 1 million rows, sqrt(rows) above that'],
    ['ivfflat.probes', 'SET ivfflat.probes = N (session or transaction)', 'sqrt(lists), then raise for recall'],
    ['Operator class', 'vector_l2_ops, vector_ip_ops, vector_cosine_ops, bit_hamming_ops', 'Match the query operator'],
    ['Build time', 'After the table has data', 'Rebuild when the data shifts a lot']])}
<p>The program calculates these values for four sizes.</p>
{run('rules')}
<p>With a million rows this gives 1,000 lists and 32 probes, so about 32,000 rows are read per question, a thirtieth of the table. With ten million it is 177,000 rows. You see that the work grows even with a good index, only much more slowly than the table does. These values are a starting point. The right number of probes is the one with which your own measured recall is high enough.</p>
''', kw=['IVFFlat', 'pgvector', 'lists', 'ivfflat.probes', 'operator class', 'EXPLAIN', 'recall measurement'])

K.lesson('limits', 'Strengths and weak spots of IVF', f'''
<h3>What speaks for it</h3>
<p>IVF is a simple and honest index. It is built quickly, since k-means on a sample and one pass over the data are enough. It needs hardly any additional memory, because it only stores the centroids and the assignment. And it can be combined very well with compression. In the form IVFPQ the vectors in the lists are packed so small that a billion of them fit on one machine. The next chapters explain how that packing works.</p>
<p>It is also a good choice when data is loaded once and then only read, for example an archive that is rebuilt every night. Then drift cannot happen.</p>
<h3>What speaks against it</h3>
<p>You already know the first weak spot, the borders. The second is drift. A third appears with filters. Suppose you look for the ten nearest red shoes. The index opens its 10 nearest lists and finds 5,000 shoes in them, but only four of them are red. Then you receive four results, although the shop has hundreds of red shoes. They stand in lists that were not opened. Since version 0.8.0 pgvector can continue to open lists in such a case until enough results are found. The chapter about filtered search shows how.</p>
<p>The fourth is the comparison with HNSW, the index of the next chapter. For the same recall it usually answers faster. It pays for this with more memory and a longer time for building. If you have no special reason, you will probably choose HNSW. If the memory is short or the index has to be rebuilt often, IVF is worth a test.</p>
{versus('IVF at a glance', ['', 'Good', 'Watch out'], [
    ['Build', 'Fast, little memory', 'Needs data first (training)'],
    ['Search', 'Tunable with nprobe at query time', 'Neighbours across cluster borders'],
    ['Updates', 'Inserts go to the nearest list', 'Drift makes lists uneven, rebuild'],
    ['Scale', 'With PQ, billions of vectors (IVFPQ)', 'Filters can return too few rows']],
    'IVF is simple and cheap. HNSW usually gives better recall per millisecond, as the next chapter shows.')}
<h3>A wrong conclusion</h3>
<p>Some people test IVF with one probe, see a recall of 60 percent and conclude that the index is bad. One probe is the default value in pgvector, and it was chosen for speed and not for quality. Nobody has to accept it. An index without its setting is like a camera that has not been focused. So never compare two indexes by their default values. Compare the time that each of them needs to reach the same recall.</p>
{deep('Where the name comes from', '<p>An inverted file is the classic structure of text search engines: for each word, the list of documents that contain it (the inverted index of Foundations 1.2). In 2003 Sivic and Zisserman’s Video Google system used the same idea for images, with clusters of image features as “visual words”. Jégou, Douze and Schmid’s 2011 paper on product quantization built the IVFADC index on top of it, and FAISS made IVF the workhorse of large scale vector search.</p>')}
''', kw=['IVFPQ', 'cluster borders', 'drift', 'uneven lists', 'filters', 'iterative scan', 'Video Google'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From the picture to the number</h3>
<p>The picture of the library sections is quickly understood. The craft begins with the question of how many sections and how many of them you open. For this you need a measured curve: recall on one side, time on the other, one point for each number of probes. With such a curve you can answer the question &ldquo;how much slower does it become if we want 98 percent&rdquo; with a number, and that is a very different conversation than one about opinions.</p>
<p>Experts then look at the lists themselves. How long is the longest one? If it has ten times the average length, then some questions take ten times as long, and these are the ones that users complain about. There are variants of k-means that keep the lists at about the same length.</p>
{ladder(
    '<p>Sort books into sections, search only the right sections.</p>',
    '<p>k-means, nlist, nprobe, IVFFlat in pgvector, ivfflat.probes.</p>',
    '<p>Rules of thumb for lists and probes, recall measured against exact search, rebuilding after drift.</p>',
    '<p>IVFPQ, GPU IVF in FAISS, balanced clustering, multi-probe tuning per query.</p>')}
{grow('Explain clusters and probes.', 'Build and tune IVFFlat.', 'Run IVF at billion scale with quantisation.')}
<h3>Set the dial yourself</h3>
<p>In the first exercise the index already exists. You only have to change the number of probes and ask for five neighbours. Row 7 itself should come first, since it is identical to the question.</p>
{pglab('Recall with 3 probes', 'An IVFFlat index with 100 lists exists on table big. Set <code>ivfflat.probes</code> to <b>3</b>, then return the <b>id</b> of the 5 rows nearest to the embedding of row 7 using the L2 operator, nearest first.',
       "SET ivfflat.probes = 1;\nSELECT id FROM big ORDER BY id LIMIT 5;", """SET ivfflat.probes = 3;
SELECT id FROM big ORDER BY embedding <-> (SELECT embedding FROM big WHERE id = 7) LIMIT 5;""", setup_sql=BIG + 'CREATE INDEX big_ivf ON big USING ivfflat (embedding vector_l2_ops) WITH (lists = 100);\n', hint='Change the SET, then order by the L2 distance to the subquery.')}
<h3>Draw your own curve</h3>
<p>The second task runs in your own lab and is worth the hour. After it you will no longer choose the number of probes by feeling.</p>
{lab('Tune probes on your lab', 'In your Docker lab, load 100,000 random vectors of 128 dimensions, build IVFFlat with lists = 100, and measure recall@10 for probes 1, 3, 10 and 30 with the exact trick from lesson 4. Time each query with <code>\\timing</code> and draw recall against time.')}
''', kw=['beginner', 'expert', 'tuning'])

K.lesson('recap', 'Chapter summary', f'''
<p>IVF sorts the vectors into groups in advance and searches only in the nearest groups. The number of groups is fixed when the index is built, and the number of opened groups can be changed for every question. Neighbours behind a border can be missed, and more probes bring them back at the price of time. Build it when the data is there, and build it again when the data has changed.</p>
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
