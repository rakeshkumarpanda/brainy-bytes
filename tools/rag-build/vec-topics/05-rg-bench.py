# Inside vector search 2.2: benchmarks. Checked against Aumueller, Bernhardsson and Faithfull (ANN-Benchmarks, SISAP 2017
# and Information Systems 2020: recall against queries per second plots, datasets such as glove-100-angular and
# sift-128-euclidean), the Big-ANN-Benchmarks NeurIPS 2021 and 2023 competitions, the VectorDBBench project (Zilliz),
# Thakur et al. 2021 (BEIR) and Muennighoff et al. 2022 (MTEB) for retrieval quality, Gil Tene on latency percentiles
# and coordinated omission, the PostgreSQL 19 docs (EXPLAIN ANALYZE, pg_relation_size, pgbench options -n -f -c -j -T -P
# -r and \set with random()) and the pgvector README (hnsw.ef_search, measuring recall against exact search), with the
# SQL below run in PGlite with pgvector 0.8.7.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from rgkit import see, ts, pg, pglab, lab

chapter('rg-bench')
K = Kit()

K.code('recall', r'''
# recall@k: what share of the true k nearest did the fast search return?
def recall_at_k(found, truth, k):
    return len(set(found[:k]) & set(truth[:k])) / k

truth = [4, 9, 1, 7, 3, 8, 2, 6, 5, 0]          # exact search, nearest first
runs = {
    "ef_search 10":  [4, 9, 1, 3, 12, 8, 2, 15, 6, 11],
    "ef_search 40":  [4, 9, 1, 7, 3, 8, 2, 6, 14, 5],
    "ef_search 200": [4, 9, 1, 7, 3, 8, 2, 6, 5, 0],
}
for name, found in runs.items():
    print(f"{name:14s} recall@10 = {recall_at_k(found, truth, 10):.1f}   recall@1 = {recall_at_k(found, truth, 1):.1f}")
''')

K.code('percentiles', r'''
# Why the average hides slow queries: look at p50, p95 and p99
import random, statistics

random.seed(4)
lat = [random.lognormvariate(1.6, 0.35) for _ in range(990)]   # most queries take about 5 ms
lat += [random.uniform(60, 120) for _ in range(10)]             # 1 in 100 hits a cold cache

def pct(values, p):
    s = sorted(values)
    return s[min(len(s) - 1, int(round(p / 100 * len(s) + 0.5)) - 1)]   # nearest rank

print(f"mean {statistics.mean(lat):6.1f} ms")
for p in (50, 95, 99, 99.9):
    print(f"p{p:<4} {pct(lat, p):6.1f} ms")
print("slowest", round(max(lat), 1), "ms")
''', long=True)

K.code('pareto', r'''
# Keep only the settings no other setting beats on both recall and speed (the Pareto front)
runs = [  # (setting, recall@10, queries per second) from a benchmark run
    ("hnsw m16 ef20", 0.86, 2900), ("hnsw m16 ef40", 0.93, 2100), ("hnsw m16 ef100", 0.98, 1100),
    ("hnsw m32 ef40", 0.95, 1700), ("ivf probes5", 0.81, 2400), ("ivf probes20", 0.94, 900),
    ("ivf probes50", 0.98, 420), ("exact scan", 1.00, 35),
]
front = [r for r in runs if not any(o[1] >= r[1] and o[2] >= r[2] and o != r for o in runs)]
for name, rec, qps in sorted(front, key=lambda r: r[1]):
    print(f"{name:15s} recall {rec:.2f}  {qps:5d} QPS")

target = 0.95
best = max((r for r in front if r[1] >= target), key=lambda r: r[2])
print("fastest setting with recall >=", target, "->", best[0])
''')

PCT_TS = '''// Latency percentiles with the nearest rank method
function percentile(values: number[], p: number): number {
  const s = [...values].sort((a, b) => a - b);
  const rank = Math.ceil((p / 100) * s.length);
  return s[Math.max(0, rank - 1)];
}

const latencies = [4.1, 5.0, 4.8, 5.3, 4.6, 6.2, 4.9, 5.1, 95.0, 5.4];
const mean = latencies.reduce((a, b) => a + b, 0) / latencies.length;
console.log("mean", mean.toFixed(1), "ms");
console.log("p50", percentile(latencies, 50), "ms");
console.log("p90", percentile(latencies, 90), "ms");
console.log("p99", percentile(latencies, 99), "ms");'''

BIGB = '''
SELECT setseed(0.42);
CREATE TABLE big AS
SELECT i AS id, (SELECT array_agg(random())::vector(64) FROM generate_series(1, 64) WHERE i > 0) AS embedding
FROM generate_series(1, 20000) AS i;
CREATE INDEX big_hnsw ON big USING hnsw (embedding vector_l2_ops);
'''

BENCH = '''-- 20 test questions taken from the table itself
CREATE TABLE queries AS SELECT id AS qid, embedding AS q FROM big WHERE id % 1000 = 0;

-- Ground truth: the exact 10 nearest for every question, with index scans turned off
SET enable_indexscan = off;
CREATE TABLE truth AS
SELECT qq.qid, n.id FROM queries qq, LATERAL (SELECT id FROM big ORDER BY embedding <-> qq.q LIMIT 10) n;
RESET enable_indexscan;

-- recall@10 over all 20 questions for one ef_search value
CREATE FUNCTION recall_at(ef int) RETURNS numeric LANGUAGE plpgsql AS $$
BEGIN
  PERFORM set_config('hnsw.ef_search', ef::text, true);
  RETURN (SELECT round(count(*) / 200.0, 3)
          FROM queries qq, LATERAL (SELECT id FROM big ORDER BY embedding <-> qq.q LIMIT 10) n, truth t
          WHERE t.qid = qq.qid AND t.id = n.id);
END $$;

-- The benchmark table: one row per setting
SELECT ef AS ef_search, recall_at(ef) AS recall_at_10 FROM unnest(ARRAY[10, 20, 40, 100, 200]) AS ef;'''

SIZE = '''-- Memory and disk matter as much as speed: compare the table and index sizes
CREATE INDEX big_ivf ON big USING ivfflat (embedding vector_l2_ops) WITH (lists = 100);
SELECT pg_size_pretty(pg_relation_size('big'))      AS table_size,
       pg_size_pretty(pg_relation_size('big_hnsw')) AS hnsw_size,
       pg_size_pretty(pg_relation_size('big_ivf'))  AS ivf_size;

-- How the database answers one question, with real row counts
EXPLAIN (ANALYZE, COSTS OFF, TIMING OFF, SUMMARY OFF)
SELECT id FROM big ORDER BY embedding <-> (SELECT embedding FROM big WHERE id = 5) LIMIT 10;'''

PGBENCH = '''# query.sql: one random question per transaction
\\set qid random(1, 20000)
SELECT id FROM big ORDER BY embedding <-> (SELECT embedding FROM big WHERE id = :qid) LIMIT 10;

# Run it: 8 clients, 4 threads, 60 seconds, progress every 10 s, latency per statement
pgbench -n -f query.sql -c 8 -j 4 -T 60 -P 10 -r ragdb'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'What to measure', f'''
{talk('Every approximate index promises to be fast and nearly right. A benchmark checks both promises with your own data. You measure how right it is with recall, the share of the true nearest neighbours that came back. You measure how fast it is with latency, how long one question takes, and throughput, how many questions per second it can answer. You also note what it costs: build time, memory and disk. Think of choosing a bus route to school. The fastest route is useless if it sometimes drops you at the wrong school, and the safest is useless if it takes three hours. You want the quickest route that is right often enough.')}
{wwh('A vector search benchmark measures recall@k against exact search, latency percentiles, throughput, build time and memory for each index setting.',
     'Settings like ef_search and probes trade recall for speed. Only measurement on your own data tells you which setting is good enough.',
     'Compute exact answers once, run the index at several settings over the same questions, record recall and time, and keep the Pareto front.')}
{table(['Measure', 'What it tells you', 'Unit'], [
    ['recall@k', 'Share of the true k nearest returned', '0 to 1'],
    ['Latency p50, p95, p99', 'How long typical and slow questions take', 'milliseconds'],
    ['Throughput', 'Questions answered per second under load', 'QPS'],
    ['Build time', 'Time to create the index', 'seconds or hours'],
    ['Index size and memory', 'RAM and disk needed', 'MB or GB']])}
{viz('rgbench')}
''', kw=['benchmark', 'recall@k', 'latency', 'throughput', 'QPS', 'build time', 'memory'])

K.lesson('recall', 'Recall, measured properly', f'''
{talk('Recall at k needs ground truth: the exact k nearest neighbours for each test question. Compute them once with a full scan, save them, and compare every approximate run against them. Use realistic questions, ideally real user questions embedded with your model, not random points. Use enough of them, a few hundred at least, so one odd question does not swing the result. And keep two ideas apart. ANN recall measures whether the index found the same neighbours as exact search. Retrieval quality measures whether those neighbours are actually relevant to the question. A perfect index over a poor embedding model still returns poor results.')}
{fx('Recall at k for one question', 'recall@k = |found<sub>k</sub> &cap; truth<sub>k</sub>| / k', 'Average it over all test questions.', key=True)}
{run('recall')}
{note('ANN recall compares with exact search. Retrieval metrics like nDCG and MRR compare with human relevance labels. The metrics chapter in Hybrid search covers those.', 'tip')}
''', kw=['recall', 'ground truth', 'exact search', 'test questions', 'ANN recall', 'retrieval quality'])

K.lesson('latency', 'Latency percentiles and throughput', f'''
{talk('An average hides the slow questions. If 99 questions take 5 milliseconds and one takes 100, the average is about 6, which sounds great, but one user in a hundred waits twenty times longer. So we report percentiles. p50 is the median: half the questions are faster. p95 means 95 out of 100 are faster. p99 catches the slow tail that users complain about. Throughput is how many questions per second the system answers while many people ask at once. Measure both, because a system can be fast for one user and slow down badly under load.')}
{run('percentiles')}
{ts('percentile.ts', PCT_TS, {2: 'Sort a copy, then pick by rank.', 4: 'Nearest rank: ceil(p / 100 &times; n).', 9: 'One slow query pulls the mean up but not the median.'})}
{deep('Coordinated omission', '<p>Gil Tene pointed out a common mistake in load tests. If the test tool waits for each answer before sending the next question, a slow answer also delays the questions behind it, and those missing questions never get timed. The tail looks better than users really see. Tools that send at a fixed rate and time from the planned send moment avoid this.</p>')}
''', kw=['latency', 'percentile', 'p50', 'p95', 'p99', 'throughput', 'tail latency', 'coordinated omission'])

K.lesson('pgvector', 'Benchmark pgvector yourself', f'''
{talk('Here is a complete small benchmark you can run in this page with real PostgreSQL and pgvector. It takes twenty test questions, saves their exact ten nearest neighbours, and then a small function measures recall at ten for one value of hnsw.ef_search. The last line runs it for five values and prints the benchmark table. The second example compares the sizes of the table and two indexes and shows a query plan with real row counts. On your own server, add timing with pgbench so many clients ask at once.')}
{pg('Recall for five ef_search values', BENCH, {2: '20 questions, one per 1,000 rows.', 6: 'Turn index scans off so the truth is exact.', 11: 'set_config with true changes ef_search for this transaction only.', 20: 'One row per setting: the recall curve.'}, setup_sql=BIGB)}
{pg('Sizes and a real query plan', SIZE, {2: 'An IVFFlat index for comparison.', 3: 'pg_relation_size gives bytes, pg_size_pretty makes them readable.', 8: 'ANALYZE runs the query and reports real rows. TIMING OFF keeps the output stable here.'}, setup_sql=BIGB)}
{show('query.sql and the pgbench command', PGBENCH, {2: 'pgbench picks a random row id for each transaction.', 6: '-c clients, -j threads, -T seconds, -P progress, -r latency per statement.'}, 'bash')}
''', kw=['pgbench', 'hnsw.ef_search', 'EXPLAIN ANALYZE', 'pg_relation_size', 'benchmark in SQL', 'recall table'])

K.lesson('public', 'Public benchmarks and how to read them', f'''
{talk('ANN-Benchmarks, by Aumüller, Bernhardsson and Faithfull, runs many libraries on the same datasets, such as GloVe word vectors and SIFT image features, and plots recall against queries per second. The Big-ANN-Benchmarks competitions at NeurIPS in 2021 and 2023 pushed the same idea to a billion vectors and to filtered and sparse search. VectorDBBench, from Zilliz, tests whole databases with inserts, filters and concurrency. These are great for seeing the shape of the trade off. They do not replace testing on your data: dimensions, data shape, filters, hardware and settings all change the result, and every vendor’s chart happens to show its own product winning.')}
{versus('Kinds of benchmark', ['Benchmark', 'Measures', 'Use it for'], [
    ['ANN-Benchmarks', 'Index recall against QPS, one machine', 'Comparing algorithms and libraries'],
    ['Big-ANN-Benchmarks', 'Billion scale, filtered, sparse, streaming tracks', 'Very large collections'],
    ['VectorDBBench', 'Full databases with load, filters, inserts', 'Shortlisting a database'],
    ['BEIR and MTEB', 'Retrieval quality of embedding models', 'Choosing an embedding model'],
    ['Your own run', 'Your data, questions, filters and hardware', 'The final decision']],
    'Use public results to shortlist, your own benchmark to decide.')}
{steps('Read a recall against QPS chart', [
    'Find your target recall on the x axis, often 0.9 or 0.95.',
    'Look straight up: the highest curve there is the fastest at that recall.',
    'Check memory and build time, which the chart does not show.',
    'Re-run the top two on your own data before deciding.'])}
''', kw=['ANN-Benchmarks', 'Big-ANN-Benchmarks', 'VectorDBBench', 'BEIR', 'MTEB', 'Pareto front', 'vendor benchmarks'])

K.lesson('pareto', 'Pick a setting: the Pareto front', f'''
{talk('After a benchmark you have a list of settings, each with a recall and a speed. Some settings are simply worse than another one on both counts, so you can drop them. What is left is called the Pareto front, named after the economist Vilfredo Pareto. Then apply your target: the fastest setting on the front that reaches the recall you need. Write the target down before you measure, so the decision is not bent to fit the results.')}
{run('pareto')}
{note('Re-run the benchmark when the data grows a lot, when you change the embedding model or the index settings, and after upgrading pgvector or the database.', 'warn')}
''', kw=['Pareto front', 'trade off', 'target recall', 'choose settings', 'dominated'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Beginners know that fast search can be slightly wrong and that we measure how wrong. Intermediate learners compute recall at k and latency percentiles. Professionals run repeatable benchmarks with real questions, load and filters. Experts design benchmarks that match production traffic, track them over time and avoid traps like coordinated omission.')}
{ladder(
    '<p>Fast search can miss a few answers. Measure how many.</p>',
    '<p>recall@k, p50, p95, p99, QPS, index size.</p>',
    '<p>Ground truth tables, ef_search sweeps, pgbench under load, Pareto fronts.</p>',
    '<p>Production shaped traffic, filtered workloads, regression tracking, honest tail measurement.</p>')}
{grow('Explain recall and latency.', 'Run a recall sweep in pgvector.', 'Own the benchmark suite for a search platform.')}
{pglab('Build the ground truth for one question', 'An HNSW index exists on <code>big</code>. Turn index scans off with <code>SET enable_indexscan = off</code>, then return the <b>id</b> of the <b>10</b> rows nearest to the embedding of row <b>5000</b> by L2 distance, nearest first. This exact list is what every recall number is measured against.',
       "SELECT id FROM big ORDER BY embedding <-> (SELECT embedding FROM big WHERE id = 5000) LIMIT 10;",
       """SET enable_indexscan = off;
SELECT id FROM big ORDER BY embedding <-> (SELECT embedding FROM big WHERE id = 5000) LIMIT 10;""",
       setup_sql=BIGB, hint='Put the SET line first. Without it the HNSW index answers, and its answer can differ from the exact one.')}
{lab('A real benchmark on your lab', 'With 100,000 of your own embeddings in Docker, save exact answers for 200 real questions, sweep ef_search over 10, 20, 40, 80 and 160, and time each setting with pgbench at 1 and 8 clients. Plot recall against p95 latency and pick the fastest setting at 0.95 recall.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Measure</b> recall@k, latency percentiles, throughput, build time and memory.',
    '<b>Ground truth</b> comes from exact search, computed once and saved.',
    '<b>Percentiles</b> beat averages. Watch p95 and p99.',
    '<b>Public benchmarks</b> shortlist. Your data decides.',
    '<b>Pareto front</b>: drop dominated settings, pick the fastest one above your target.'],
    'Inside vector search 2.3: vector search with filters.')}
{files('Two tasks: recall at k, and nearest rank percentiles.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'recall@10 = 0.9 means', ['90 percent faster', '9 of the true 10 nearest were returned, on average', '10 errors', '0.9 seconds'], 1, 'Share of truth.', 'Averaged over questions.')
K.quiz('e', 'Ground truth for ANN recall comes from', ['User votes', 'Exact search over every vector', 'The index itself', 'Random choice'], 1, 'Full scan.', 'Compute once, save it.')
K.quiz('e', 'p99 latency is', ['The average', 'The time 99 percent of questions finish within', 'The fastest query', '99 ms'], 1, 'Tail.', 'Only 1 in 100 is slower.')
K.quiz('m', 'Why not report only the mean latency?', ['It is hard to compute', 'It hides slow outliers that users feel', 'It is always zero', 'Databases do not allow it'], 1, 'Tails.', 'Use percentiles.')
K.quiz('m', 'QPS stands for', ['Queries per second', 'Quality per search', 'Quick probe size', 'Query plan stats'], 0, 'Throughput.', 'Under load.')
K.quiz('m', 'A setting is dominated when another setting is', ['Newer', 'At least as good on both recall and speed and better on one', 'Cheaper to type', 'Default'], 1, 'Pareto.', 'Drop it.')
K.quiz('m', 'ANN-Benchmarks plots', ['Price against size', 'Recall against queries per second', 'Accuracy against epochs', 'Memory against time'], 1, 'Trade off curve.', 'Higher curves are better.')
K.quiz('h', 'High ANN recall but poor answers. Most likely cause?', ['The index', 'The embedding model or chunks do not capture relevance', 'Too much RAM', 'Recall is broken'], 1, 'Two kinds of quality.', 'ANN recall only compares with exact search.')
K.quiz('h', 'In the SQL benchmark, why SET enable_indexscan = off before building truth?', ['Speed', 'To force an exact scan so the truth is exact', 'To drop the index', 'Habit'], 1, 'Exact.', 'Otherwise the truth would be approximate.')
K.quiz('h', 'Coordinated omission makes tail latency look', ['Worse than reality', 'Better than reality', 'Unchanged', 'Random'], 1, 'Missing samples.', 'Slow answers delay questions that never get timed.')
K.quiz('x', 'Interview: a vendor chart shows their database 10 times faster. What do you do?', ['Buy it', 'Check recall level, dataset, hardware, filters and settings, then benchmark the shortlist on your own data and traffic', 'Ignore all benchmarks', 'Ask for a discount'], 1, 'Own benchmark.', 'Same recall, same data, same load.')

K.calc('e', '7 of the true 10 returned. recall@10?', '0.7', 'Divide by k.', ['7 found.', 'k = 10.', eq('0.7')], check=0.7, tol=0.001)
K.calc('e', '20 questions, total hits 170 out of 200. Average recall@10?', '0.85', 'Divide.', ['200 possible.', '170 found.', eq('0.85')], check=0.85, tol=0.001)
K.calc('m', 'Nearest rank p90 of 20 sorted latencies: which position?', '18', 'ceil(0.9 &times; 20).', ['n = 20.', '0.9 &times; 20 = 18.', eq('18th value')], check=18)
K.calc('m', 'One server does 400 QPS. How many for 3,000 QPS (round up)?', '8', '3000 / 400.', ['3,000 / 400 = 7.5.', 'Round up.', eq('8 servers')], check=8)
K.calc('h', '99 queries take 5 ms and 1 takes 105 ms. Mean latency in ms?', '6', 'Sum over count.', ['99 &times; 5 = 495.', '495 + 105 = 600.', eq('600 / 100 = 6 ms')], check=6)
K.calc('h', 'Same data: p50 in ms?', '5', 'Median.', ['Sort the 100 values.', 'The 50th value is 5.', eq('5 ms')], check=5)

K.assign('recallk', 'e', 'Average recall at k',
         '<p>Write <code>mean_recall(found_lists, truth_lists, k)</code>. For each pair, compute the share of the first k of truth found in the first k of found. Return the average, rounded to 3 decimals.</p>',
         '''
def mean_recall(found_lists, truth_lists, k):
    # your code here
    pass
''', [('mean_recall([[1, 2, 3]], [[1, 2, 4]], 3)', 0.667), ('mean_recall([[1, 2], [5, 6]], [[1, 2], [6, 7]], 2)', 0.75), ('mean_recall([[9]], [[9]], 1)', 1.0)],
         '''
def mean_recall(found_lists, truth_lists, k):
    vals = [len(set(f[:k]) & set(t[:k])) / k for f, t in zip(found_lists, truth_lists)]
    return round(sum(vals) / len(vals), 3)
''', 'Use set intersection on the first k items.', '<p>This is the number every ANN benchmark reports.</p>')
K.assign('pct', 'm', 'Nearest rank percentile',
         '<p>Write <code>percentile(values, p)</code>. Sort the values and return the item at rank ceil(p / 100 &times; n), counting from 1. Use math.ceil.</p>',
         '''
import math

def percentile(values, p):
    # your code here
    pass
''', [('percentile([5, 1, 4, 2, 3], 50)', 3), ('percentile([5, 1, 4, 2, 3], 100)', 5), ('percentile(list(range(1, 101)), 95)', 95)],
         '''
import math

def percentile(values, p):
    s = sorted(values)
    rank = max(1, math.ceil(p / 100 * len(s)))
    return s[rank - 1]
''', 'Sort, compute the rank with math.ceil, subtract 1 for the index.', '<p>The nearest rank method always returns a real measured value.</p>')

K.must('Measures', 'recall@k against exact search, latency p50 p95 p99, QPS under load, build time, index size and memory.')
K.must('Truth', 'Exact top k for a few hundred realistic questions, computed once with a full scan and saved.')
K.must('Two qualities', 'ANN recall compares with exact search. Retrieval quality (nDCG, MRR) compares with relevance labels.')
K.must('Public', 'ANN-Benchmarks, Big-ANN-Benchmarks, VectorDBBench to shortlist. BEIR and MTEB rate embedding models.')
K.must('Choose', 'Keep the Pareto front, set the target recall first, pick the fastest setting above it, re-run after changes.')

T = K.topic(
    slug='rg-bench', topic='rg-bench', step=(2, 'Smaller, measured, filtered', 'rg-v2', 'Compress vectors, measure recall and speed, and combine vector search with filters.', 'Inside vector search'),
    title='Benchmarks: recall, speed and cost', short='Benchmarks', badge='2.2', minutes=50,
    lead='How to measure an approximate index honestly: recall at k against exact search, latency percentiles, throughput and memory, a full recall benchmark you run in real pgvector, public benchmarks, and choosing a setting from the Pareto front.',
    desc='benchmark, recall@k, ground truth, latency, p95, p99, QPS, throughput, pgbench, EXPLAIN ANALYZE, ANN-Benchmarks, Big-ANN-Benchmarks, VectorDBBench, BEIR, MTEB, Pareto front, coordinated omission',
    summary='recall@k, latency percentiles, a pgvector recall sweep, public benchmarks and the Pareto front.',
    keywords=['benchmark', 'recall', 'latency', 'QPS', 'Pareto'],
    recap='<p>Decide the recall you need, measure on your own data, and pick the fastest setting that meets it.</p>',
    added='2026-12-07')
