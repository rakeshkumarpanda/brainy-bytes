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
<h3>Which bus takes you to school</h3>
<p>There are three ways to school. The first bus needs 15 minutes, but it takes a different route on some days and drops you at the wrong stop. The second always arrives at the right place, but it needs two hours. The third needs 25 minutes and is wrong once in a year. You would probably take the third one.</p>
<p>To make this choice you had to know two things about each bus: how fast it is, and how often it is right. And there was a third thing that you decided yourself: how often a wrong stop is acceptable. For an ordinary school day once a year is fine. On the day of an examination it is not.</p>
<p>With a vector index it is the same. Every approximate index promises to be fast and almost right. The documentation cannot tell you how fast and how right it will be with your data. So you measure. An orderly measurement of this kind, done with fixed questions and fixed rules, is called a benchmark.</p>
{wwh('A vector search benchmark measures recall@k against exact search, latency percentiles, throughput, build time and memory for each index setting.',
     'Settings like ef_search and probes trade recall for speed. Only measurement on your own data tells you which setting is good enough.',
     'Compute exact answers once, run the index at several settings over the same questions, record recall and time, and keep the Pareto front.')}
<h3>Five numbers belong together</h3>
<p>How right the search is, is told by the recall. How fast a single question is answered is called latency. How many questions per second the system can handle is called throughput, often written as QPS, queries per second. In addition there are two costs: how long it takes to build the index, and how much memory it needs.</p>
<p>If someone shows you only one of these numbers, be careful. Any index can be made extremely fast if nobody asks about the recall. And any index can reach a recall of 100 percent if nobody asks about the time. Only both together say something.</p>
{table(['Measure', 'What it tells you', 'Unit'], [
    ['recall@k', 'Share of the true k nearest returned', '0 to 1'],
    ['Latency p50, p95, p99', 'How long typical and slow questions take', 'milliseconds'],
    ['Throughput', 'Questions answered per second under load', 'QPS'],
    ['Build time', 'Time to create the index', 'seconds or hours'],
    ['Index size and memory', 'RAM and disk needed', 'MB or GB']])}
<h3>Watch a sweep</h3>
<p>The usual way is to ask the same questions again and again and turn one dial a little further each time. This is called a sweep. The animation does it for an IVF index with 1,500 points and 30 groups. The dial is nprobe, the number of groups that are searched. The target is a recall of 90 percent.</p>
{viz('rgbench')}
<p>The first step creates the basis: exact search looks at all 1,500 points, and its answers are the truth. With one group the index finds 71.5 percent and needs only 103 checks. With two it is 89.5 percent, just below the target. With three it reaches 95.5 percent with 190 checks. From six groups on nothing is missing any more, and everything after that is wasted work.</p>
<p>The result in the last step is not &ldquo;the best setting&rdquo;, but &ldquo;the cheapest setting that reaches the target&rdquo;. That is an important difference. Without a target there is no right answer. If you raise the target to 99 percent, the choice falls on another setting.</p>
<p>Look at the shape of the curve once more. It rises steeply at first and then becomes flat. The first bit of extra work brings a lot, the last brings almost nothing. You will see this shape in every benchmark of a vector index.</p>
''', kw=['benchmark', 'recall@k', 'latency', 'throughput', 'QPS', 'build time', 'memory'])

K.lesson('recall', 'Recall, measured properly', f'''
<h3>First the truth, then the comparison</h3>
<p>To know how many correct answers are missing, you need the correct answers. They are called the ground truth. For vector search they are easy to get: you do exact search once for each test question and save the list. That may take an hour, but you only do it once. Afterwards every setting is compared with this list.</p>
<p>For one question, recall@k is the number of results that are in both lists, divided by k. If 9 of the 10 true neighbours were found, recall@10 is 0.9.</p>
{fx('Recall at k for one question', 'recall@k = |found<sub>k</sub> &cap; truth<sub>k</sub>| / k', 'Average it over all test questions.', key=True)}
{run('recall')}
<p>Look at the first line of the output. With a list length of 10 the search found 7 of 10, so recall@10 is 0.7. But recall@1 is 1.0, because the very best result was there. This happens often. The nearest neighbour is easy to find, and what goes missing are the ones on the last places. If your application only shows the best result, recall@1 is what counts for you. If you give ten chunks to a language model, look at recall@10.</p>
<h3>Which questions you should use</h3>
<p>The result is only as good as the questions. Three mistakes are common.</p>
<p>The first is to use random vectors as questions. They lie somewhere in the empty space, and they have no real neighbours. Use real questions from users, turned into vectors with your model. If you do not have users yet, write 50 questions yourself and ask colleagues for more.</p>
<p>The second is to use too few. With 10 questions a single unlucky one changes the result by several percent. Take at least a hundred, better several hundred.</p>
<p>The third is to use the documents themselves as questions, as our SQL example does for simplicity. The nearest neighbour of a document is then always the document itself, with distance 0. This makes the numbers a little nicer than they will be later.</p>
<h3>Two kinds of recall that are often confused</h3>
<p>This is the most frequent misunderstanding in the whole subject. The recall of an index says whether it finds the same neighbours as exact search. It does not say whether these neighbours are of any use to the user.</p>
<p>Imagine a perfect index with a recall of 100 percent, and an embedding model that does not understand your technical terms. The index then returns, without a single error, exactly the ten wrong documents. Turning ef_search will not help. The fault is in the model or in the chunks.</p>
{note('ANN recall compares with exact search. Retrieval metrics like nDCG and MRR compare with human relevance labels. The metrics chapter in Hybrid search covers those.', 'tip')}
<p>So when users complain about bad results, first run the same question with exact search. If that is bad too, the index is innocent.</p>
''', kw=['recall', 'ground truth', 'exact search', 'test questions', 'ANN recall', 'retrieval quality'])

K.lesson('latency', 'Latency percentiles and throughput', f'''
<h3>The average hides the angry people</h3>
<p>A restaurant advertises with an average waiting time of 6 minutes. That is true. 99 guests get their food after 5 minutes, and one waits for an hour and a half. This one guest writes the review.</p>
<p>With computers it is exactly the same. Most questions are answered quickly, and a few take very long, because something had to be fetched from the disk, or because another process was in the way. The average swallows these cases.</p>
<p>Therefore we sort all measured times from the fastest to the slowest and look at certain positions. The value in the middle is called p50 or median: half of the questions were faster. p95 is the value below which 95 of 100 questions remain. p99 is the value for 99 of 100. These positions are called percentiles.</p>
{run('percentiles')}
<p>The program simulates 1,000 questions, and ten of them hit a cold memory. The average is 6.2 milliseconds and looks harmless. The median is 5.0. Even p99 is only 14.6. Not until p99.9 does the trouble show, with 118.7 milliseconds. So one user in a hundred waits more than ten times as long as normal, and the average does not tell you.</p>
<p>One user in a hundred sounds like few. But an application often makes several searches for one page. If a page needs 10 searches and each is slow with a probability of 1 percent, then about 10 percent of all pages are affected, because 1 − 0.99<sup>10</sup> = 0.096. This is why people who run large systems care so much about the end of the list.</p>
{ts('percentile.ts', PCT_TS, {2: 'Sort a copy, then pick by rank.', 4: 'Nearest rank: ceil(p / 100 &times; n).', 9: 'One slow query pulls the mean up but not the median.'})}
<p>The TypeScript program shows how the calculation is done with ten values. Nine lie around 5 milliseconds, one at 95. The average is 14.0, a value that no user ever experienced. The median says 5, and p99 shows the outlier. The method is simple: sort, and take the value at the right position.</p>
<h3>One user is not many</h3>
<p>Latency measured with a single user says little about the everyday situation. A supermarket with one checkout serves a single customer immediately. With twenty customers there is a queue, although the cashier works just as fast as before.</p>
<p>So measure with several simultaneous clients as well. As long as there are free processor cores, the throughput grows with the number of clients, and the latency remains the same. At some point all cores are busy. From then on the throughput stays the same, and only the waiting time grows. You want to know where this point is and stay well below it in operation.</p>
<p>Before you write down numbers, let the system run for a few minutes. At the very beginning the data is still on the disk, and everything is slower. These first measurements are called cold, the later ones warm. Report the warm ones, but remember that after each restart there will be a cold phase.</p>
{deep('Coordinated omission', '<p>Gil Tene pointed out a common mistake in load tests. If the test tool waits for each answer before sending the next question, a slow answer also delays the questions behind it, and those missing questions never get timed. The tail looks better than users really see. Tools that send at a fixed rate and time from the planned send moment avoid this.</p>')}
''', kw=['latency', 'percentile', 'p50', 'p95', 'p99', 'throughput', 'tail latency', 'coordinated omission'])

K.lesson('pgvector', 'Benchmark pgvector yourself', f'''
<h3>A complete benchmark on one page</h3>
<p>You now have everything for a benchmark of your own. The following example contains all three parts: the questions, the truth, and the sweep. It runs in your browser with a real PostgreSQL. There are 20,000 vectors and 20 test questions.</p>
{pg('Recall for five ef_search values', BENCH, {2: '20 questions, one per 1,000 rows.', 6: 'Turn index scans off so the truth is exact.', 11: 'set_config with true changes ef_search for this transaction only.', 20: 'One row per setting: the recall curve.'}, setup_sql=BIGB)}
<p>Go through it in peace, because you can take this pattern into your own project.</p>
<p>The first statement chooses the questions. The second one, <code>SET enable_indexscan = off</code>, forbids PostgreSQL to use the index, so the truth is really exact. If you forget this line, the index will be compared with itself, and the recall is always 100 percent. This has happened to more people than would admit it.</p>
<p>The word LATERAL means &ldquo;for each question run the following query&rdquo;. So a list with 20 × 10 = 200 correct answers is created. The function then sets ef_search, asks the same questions through the index and counts how many of the 200 were found.</p>
<p>The result is the curve that you know from the animation. With ef_search 10 the recall is 0.805, with 40, the default, 0.895, with 100 it is 0.955 and with 200 it is 0.985. If your target is 95 percent, then the default would not have been enough here, and you would never have known without measuring.</p>
<p>Do not take these values as typical. Random vectors with 64 numbers are a hard case. Real embeddings usually do better.</p>
<h3>Size and plan</h3>
{pg('Sizes and a real query plan', SIZE, {2: 'An IVFFlat index for comparison.', 3: 'pg_relation_size gives bytes, pg_size_pretty makes them readable.', 8: 'ANALYZE runs the query and reports real rows. TIMING OFF keeps the output stable here.'}, setup_sql=BIGB)}
<p>The table has 6,144 kilobytes. The HNSW index with 11 megabytes is almost twice as large as the table, and the IVF index with 5,960 kilobytes is about as large as the table. In both indexes the vectors are stored once more. With HNSW the connections are added.</p>
<p><code>EXPLAIN ANALYZE</code> really runs the query and shows what happened. In the output, &ldquo;Buffers: shared hit&rdquo; is especially useful. It tells you how many memory pages were touched. If &ldquo;read&rdquo; appears next to it with a large number, PostgreSQL had to go to the disk, and your index does not fit into the memory. You may also notice that PostgreSQL chose the IVF index here, although there are two. It estimates the cost and takes the cheaper plan, and you should check which one it took before you draw a conclusion.</p>
<h3>Under load</h3>
<p>In the browser there is only one user. On a real server you use <code>pgbench</code>, a tool that comes with PostgreSQL.</p>
{show('query.sql and the pgbench command', PGBENCH, {2: 'pgbench picks a random row id for each transaction.', 6: '-c clients, -j threads, -T seconds, -P progress, -r latency per statement.'}, 'bash')}
<p>The file contains one query with a random row number. The command starts 8 clients, which ask without a pause for 60 seconds. The -n tells pgbench not to clean up its own test tables, which do not exist here. At the end it reports the number of transactions per second and the average latency. If you add <code>--log</code>, every single time is written to a file, and you can calculate p95 and p99 from it.</p>
''', kw=['pgbench', 'hnsw.ef_search', 'EXPLAIN ANALYZE', 'pg_relation_size', 'benchmark in SQL', 'recall table'])

K.lesson('public', 'Public benchmarks and how to read them', f'''
<h3>Test reports from a magazine</h3>
<p>Before you buy a washing machine, you read a test in a magazine. It saves you from trying out forty machines. But the test does not know your water, your clothes or the size of your bathroom. For the final choice you go and look yourself.</p>
<p>Public benchmarks have the same role. ANN-Benchmarks by Martin Aum&uuml;ller, Erik Bernhardsson and Alexander Faithfull runs dozens of libraries on the same machine with the same data sets. The result is a chart with recall on one axis and queries per second on the other. Big-ANN-Benchmarks does this for collections of a billion vectors, and in 2023 also for filtered and sparse search. VectorDBBench by the company Zilliz examines whole databases, with inserting, filtering and many simultaneous users.</p>
{versus('Kinds of benchmark', ['Benchmark', 'Measures', 'Use it for'], [
    ['ANN-Benchmarks', 'Index recall against QPS, one machine', 'Comparing algorithms and libraries'],
    ['Big-ANN-Benchmarks', 'Billion scale, filtered, sparse, streaming tracks', 'Very large collections'],
    ['VectorDBBench', 'Full databases with load, filters, inserts', 'Shortlisting a database'],
    ['BEIR and MTEB', 'Retrieval quality of embedding models', 'Choosing an embedding model'],
    ['Your own run', 'Your data, questions, filters and hardware', 'The final decision']],
    'Use public results to shortlist, your own benchmark to decide.')}
<h3>How to read a chart</h3>
<p>In such a chart each method is a curve, because it was measured with many settings. Up and to the right is good: more questions per second at a higher recall.</p>
{steps('Read a recall against QPS chart', [
    'Find your target recall on the x axis, often 0.9 or 0.95.',
    'Look straight up: the highest curve there is the fastest at that recall.',
    'Check memory and build time, which the chart does not show.',
    'Re-run the top two on your own data before deciding.'])}
<p>Never compare two points with different recall. &ldquo;Our database makes 5,000 queries per second and the other one only 1,000&rdquo; means nothing, if the first was measured at 80 percent recall and the second at 99 percent.</p>
<h3>What the charts do not tell you</h3>
<p>Read the small print. How many dimensions did the vectors have? Many old test sets have 100 or 128, and yours have perhaps 1,024. Was only one processor core used or all of them? Did everything fit into the memory? Were there filters? Was anything written at the same time? Each of these points can turn the order around.</p>
<p>It is also worth looking at who published the numbers. Nearly every maker of a vector database has a benchmark that shows its own product in first place. They need not have lied for that. It is enough that they know the best settings of their own product and use the default values for the others. Zilliz, for example, is also the company behind Milvus. Their tool is open and useful, but you should run it yourself.</p>
<p>The wrong belief here is that there is a best vector database, and you only have to find the right table. For most applications several candidates are good enough. Then the decision depends on other things, such as what your team already knows and operates.</p>
''', kw=['ANN-Benchmarks', 'Big-ANN-Benchmarks', 'VectorDBBench', 'BEIR', 'MTEB', 'Pareto front', 'vendor benchmarks'])

K.lesson('pareto', 'Pick a setting: the Pareto front', f'''
<h3>Sorting out what nobody would buy</h3>
<p>Two telephones are in the shop. One costs 300 and has a good camera. The other costs 400 and has a worse camera. No one would buy the second one, whatever they prefer, because the first is better in both respects. You can remove it from the list without a discussion.</p>
<p>A third telephone costs 600 and has an excellent camera. That one stays. It is more expensive, but it offers something in return. The choice between the first and the third is a matter of taste and money.</p>
<p>After a benchmark you do the same with your settings. A setting is removed if there is another one that is at least as good in recall and in speed. The ones that remain form the Pareto front, named after the Italian economist Vilfredo Pareto.</p>
{run('pareto')}
<p>Of the eight settings, five remain. All three IVF settings are gone. &ldquo;ivf probes50&rdquo; for example reaches 0.98 with 420 queries per second, and &ldquo;hnsw m16 ef100&rdquo; reaches the same recall with 1,100. So there is no reason to take the first one, at least as long as only these two values count.</p>
<p>Among the five that remain, there is no more objective winner. Each is the fastest for its recall. Now the target decides. With 0.95 as the minimum, &ldquo;hnsw m32 ef40&rdquo; with 1,700 queries per second is the right choice. With 0.93 it would be &ldquo;hnsw m16 ef40&rdquo; with 2,100.</p>
<h3>Write the target down first</h3>
<p>Decide on the target before you see the results. This sounds like a formality, but it protects you from yourself. If you see that 0.93 is so wonderfully fast, you suddenly find reasons why 0.93 is enough.</p>
<p>How high should the target be? If a language model gets ten chunks and the answer is usually in the first three, a recall of 0.9 is often fully sufficient. For a search for duplicates, or for legal documents where a missing one can be expensive, you want 0.99, or you take exact search straight away. Think about what happens when a result is missing, and to whom.</p>
<p>Remember also that recall and speed are not everything. In our list there is no column for memory. The setting with m32 needs about twice as much memory for connections as m16. If your server is already full, this may decide the matter.</p>
{note('Re-run the benchmark when the data grows a lot, when you change the embedding model or the index settings, and after upgrading pgvector or the database.', 'warn')}
''', kw=['Pareto front', 'trade off', 'target recall', 'choose settings', 'dominated'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From measuring once to measuring always</h3>
<p>At first a benchmark is an event. You do it once before the start and write down the result. That is already more than many teams do.</p>
<p>Later you notice that the result becomes old. The collection grows from a hundred thousand to two million vectors, and the recall falls quietly, because ef_search has remained the same. No error message appears. So good teams let the measurement run regularly, for example once a week with the same 200 questions, and draw a curve. If it bends down, they notice before the users do.</p>
<p>Experts ask above all whether the test resembles reality. Real users ask in waves, not evenly. They use filters. New documents are written at the same time. A benchmark without all this is like a driving test on an empty car park. It proves something, but not that you can cope with the evening traffic.</p>
{ladder(
    '<p>Fast search can miss a few answers. Measure how many.</p>',
    '<p>recall@k, p50, p95, p99, QPS, index size.</p>',
    '<p>Ground truth tables, ef_search sweeps, pgbench under load, Pareto fronts.</p>',
    '<p>Production shaped traffic, filtered workloads, regression tracking, honest tail measurement.</p>')}
{grow('Explain recall and latency.', 'Run a recall sweep in pgvector.', 'Own the benchmark suite for a search platform.')}
<h3>The truth for one question</h3>
<p>In the exercise you produce the most important ingredient of every benchmark, an exact list. The index is there, and it would like to answer. You have to stop it.</p>
{pglab('Build the ground truth for one question', 'An HNSW index exists on <code>big</code>. Turn index scans off with <code>SET enable_indexscan = off</code>, then return the <b>id</b> of the <b>10</b> rows nearest to the embedding of row <b>5000</b> by L2 distance, nearest first. This exact list is what every recall number is measured against.',
       "SELECT id FROM big ORDER BY embedding <-> (SELECT embedding FROM big WHERE id = 5000) LIMIT 10;",
       """SET enable_indexscan = off;
SELECT id FROM big ORDER BY embedding <-> (SELECT embedding FROM big WHERE id = 5000) LIMIT 10;""",
       setup_sql=BIGB, hint='Put the SET line first. Without it the HNSW index answers, and its answer can differ from the exact one.')}
<h3>With your own data</h3>
<p>In the lab everything comes together. Choose your target and write it on a piece of paper before you begin.</p>
{lab('A real benchmark on your lab', 'With 100,000 of your own embeddings in Docker, save exact answers for 200 real questions, sweep ef_search over 10, 20, 40, 80 and 160, and time each setting with pgbench at 1 and 8 clients. Plot recall against p95 latency and pick the fastest setting at 0.95 recall.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>A benchmark measures how right and how fast a search is, and what it costs. The truth comes from exact search and is saved once. Percentiles show what the slowest users experience, and the average hides them. From all the settings you keep those that no other beats, and among them you take the fastest that reaches your target. The target is set before the measurement.</p>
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
