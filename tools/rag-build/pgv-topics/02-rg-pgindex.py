# pgvector and vector databases 3.2: building and running vector indexes. Checked against the pgvector 0.8.7 README
# (operator classes vector_l2_ops, vector_ip_ops, vector_cosine_ops, vector_l1_ops, bit_hamming_ops, bit_jaccard_ops,
# halfvec_ and sparsevec_ variants, m 16 and ef_construction 64 by default, hnsw.ef_search 40, SET LOCAL in a transaction,
# maintenance_work_mem and the "hnsw graph no longer fits" notice, max_parallel_maintenance_workers 2 by default and
# max_parallel_workers 8, index after loading, CREATE INDEX CONCURRENTLY, pg_stat_progress_create_index with phases
# initializing and loading tuples for HNSW, REINDEX INDEX CONCURRENTLY before VACUUM, why a query does not use an index
# (ORDER BY a distance operator ascending with LIMIT), SET LOCAL enable_seqscan = off, HNSW can be built on an empty
# table, IVFFlat needs data), the PostgreSQL 19 docs on CREATE INDEX CONCURRENTLY and pg_stat_user_indexes, and the SQL
# below run in PGlite with pgvector 0.8.7.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from rgkit import see, ts, pg, pglab, lab

chapter('rg-pgindex')
K = Kit()

K.code('efc', r'''
# Build a one layer HNSW style graph with different ef_construction values and measure search recall
import numpy as np

rng = np.random.default_rng(1)
data = rng.normal(size=(500, 8)).astype(np.float32)
queries = data[rng.choice(500, 25, replace=False)] + rng.normal(scale=0.1, size=(25, 8))
dist = lambda a, B: ((B - a) ** 2).sum(-1)

def beam(nb, q, ef, n):
    seen, found, front, checks = {0}, [0], [0], 1
    while front:
        front.sort(key=lambda j: dist(q, data[j]))
        cur = front.pop(0)
        if len(found) >= ef and dist(q, data[cur]) > dist(q, data[found[-1]]):
            break
        for j in nb[cur]:
            if j in seen or j >= n:
                continue
            seen.add(j); checks += 1
            found.append(j); front.append(j)
            found.sort(key=lambda k: dist(q, data[k])); found = found[:ef]
    return found, checks

def build(M, efc):
    nb, total = [[] for _ in data], 0
    for i in range(1, len(data)):
        cand, c = beam(nb, data[i], efc, i)
        total += c
        for j in cand[:M]:
            nb[i].append(j); nb[j].append(i)
            if len(nb[j]) > 2 * M:
                nb[j] = sorted(nb[j], key=lambda k: dist(data[j], data[k]))[:2 * M]
    return nb, total

for efc in [2, 8, 32]:
    nb, cost = build(4, efc)
    rec = np.mean([len(set(beam(nb, q, 10, len(data))[0][:10]) & set(np.argsort(dist(q, data))[:10].tolist())) / 10 for q in queries])
    print(f"ef_construction {efc:3d}: build checks {cost:7d}, search recall@10 {rec:.3f}")
''', long=True)

K.code('progress', r'''
# Turn pg_stat_progress_create_index rows into a percent and a rough time left
samples = [(0, "loading tuples", 0, 9000), (60, "loading tuples", 1800, 9000), (120, "loading tuples", 3700, 9000)]
for t, phase, done, total in samples:
    pct = 100 * done / total if total else 0
    rate = done / t if t else 0
    left = (total - done) / rate if rate else float("nan")
    print(f"t={t:3d}s {phase:15s} {pct:5.1f}%  about {left:5.0f} s left" if rate else f"t={t:3d}s {phase:15s} {pct:5.1f}%")
''')

K.code('choose', r'''
# Pick the operator class from the distance your embedding model expects
OPS = {("vector", "cosine"): "vector_cosine_ops", ("vector", "l2"): "vector_l2_ops", ("vector", "inner"): "vector_ip_ops",
       ("halfvec", "cosine"): "halfvec_cosine_ops", ("bit", "hamming"): "bit_hamming_ops", ("sparsevec", "inner"): "sparsevec_ip_ops"}
OPERATOR = {"cosine": "<=>", "l2": "<->", "inner": "<#>", "hamming": "<~>"}

for col_type, metric in [("vector", "cosine"), ("halfvec", "cosine"), ("vector", "inner"), ("bit", "hamming")]:
    print(f"{col_type:8s} {metric:7s} -> CREATE INDEX ... USING hnsw (embedding {OPS[(col_type, metric)]}), "
          f"query with ORDER BY embedding {OPERATOR[metric]} :q LIMIT k")
''')

TX_TS = '''// Build the SQL for one query with its own ef_search, scoped by SET LOCAL to a transaction
function searchSql(efSearch: number, k: number): string[] {
  if (!Number.isInteger(efSearch) || efSearch < 1 || efSearch > 1000) throw new Error("ef_search must be 1 to 1000");
  return [
    "BEGIN",
    `SET LOCAL hnsw.ef_search = ${efSearch}`,
    `SELECT id FROM chunks ORDER BY embedding <=> $1 LIMIT ${k}`,
    "COMMIT",
  ];
}

searchSql(100, 5).forEach((s) => console.log(s + ";"));'''

ITEMS = '''
SELECT setseed(0.42);
CREATE TABLE items AS
SELECT i AS id, (SELECT array_agg(random())::vector(32) FROM generate_series(1, 32) WHERE i > 0) AS embedding
FROM generate_series(1, 5000) AS i;
'''

BUILD = '''-- More memory for the build: the graph should fit in maintenance_work_mem
SET maintenance_work_mem = '64MB';

-- Pick the operator class for your distance. m and ef_construction are shown with their defaults.
CREATE INDEX items_hnsw ON items USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64);

-- A query uses the index when it orders by the same operator, ascending, with a LIMIT
SET enable_seqscan = off;
EXPLAIN (COSTS OFF)
SELECT id FROM items ORDER BY embedding <=> (SELECT embedding FROM items WHERE id = 1) LIMIT 5;

-- Ordering by an expression of the distance cannot use the index
EXPLAIN (COSTS OFF)
SELECT id FROM items ORDER BY 1 - (embedding <=> (SELECT embedding FROM items WHERE id = 1)) DESC LIMIT 5;

-- A different operator (L2) cannot use a cosine index either
EXPLAIN (COSTS OFF)
SELECT id FROM items ORDER BY embedding <-> (SELECT embedding FROM items WHERE id = 1) LIMIT 5;'''

LOCAL = '''-- SET LOCAL changes a setting for one transaction only
BEGIN;
SET LOCAL hnsw.ef_search = 100;
SHOW hnsw.ef_search;
COMMIT;

-- Back to the default afterwards
SHOW hnsw.ef_search;

-- Deletes leave dead entries. Rebuild the index, then vacuum, as the pgvector guide suggests.
DELETE FROM items WHERE id % 2 = 0;
REINDEX INDEX items_hnsw;
VACUUM items;
SELECT pg_size_pretty(pg_relation_size('items_hnsw')) AS index_size;

-- HNSW needs no training, so it can be built on an empty table. IVFFlat should wait for data.
CREATE TABLE fresh (id int, e vector(3));
CREATE INDEX ON fresh USING hnsw (e vector_l2_ops);'''

PROD = '''-- Production: build without blocking writes, with more parallel workers
SET maintenance_work_mem = '8GB';          -- not more than the server can spare
SET max_parallel_maintenance_workers = 7;  -- plus the leader
CREATE INDEX CONCURRENTLY chunks_embedding_idx ON chunks USING hnsw (embedding vector_cosine_ops);

-- In a second session: watch progress
SELECT phase, round(100.0 * blocks_done / nullif(blocks_total, 0), 1) AS "%" FROM pg_stat_progress_create_index;

-- If a concurrent build fails it leaves an INVALID index: drop it and retry
SELECT indexrelid::regclass FROM pg_index WHERE NOT indisvalid;
DROP INDEX CONCURRENTLY chunks_embedding_idx;'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'From a table to an index', f'''
{talk('Without an index, every vector query reads every row. That is exact and fine for a few thousand rows. For millions you build an approximate index, almost always HNSW. Building one is like a school making a seating chart on the first day: each child who walks in looks around, finds a few classmates who are most alike, and sits near them. The more carefully each child looks, the better the chart, and the longer the first day takes. In pgvector, how carefully each row looks is ef_construction, and how many neighbours it keeps is m.')}
{wwh('A pgvector index (HNSW or IVFFlat) is built with CREATE INDEX ... USING hnsw (column opclass) and used by queries that ORDER BY the matching distance operator with a LIMIT.',
     'It turns a full scan into a search that touches a small part of the data, which is what makes millions of vectors fast.',
     'Choose the operator class, set m and ef_construction (defaults 16 and 64), give the build memory and workers, then tune hnsw.ef_search per query.')}
{viz('rgbuild')}
''', kw=['CREATE INDEX', 'HNSW build', 'ef_construction', 'm', 'operator class', 'index'])

K.lesson('build', 'Build it right', f'''
{talk('Three things make an HNSW build fast. Memory: the graph builds much faster when it fits in maintenance_work_mem, and pgvector prints a notice when it no longer fits. Workers: max_parallel_maintenance_workers is two by default, and raising it lets more cores help. Order: load the data first, then build the index, which is faster than inserting into an existing index row by row. The program shows the quality side: a bigger ef_construction gives better links and better recall, at the cost of more work while building.')}
{run('efc')}
{table(['Setting', 'Default', 'Effect'], [
    ['m', '16', 'Links per row. Higher: better recall, bigger index, slower build'],
    ['ef_construction', '64', 'Candidates while inserting. Higher: better graph, slower build'],
    ['maintenance_work_mem', 'Server setting', 'Build is much faster when the graph fits'],
    ['max_parallel_maintenance_workers', '2', 'More workers, faster builds (plus the leader)'],
    ['hnsw.ef_search', '40', 'Query time candidates. Higher: better recall, slower queries']])}
{note('Do not set maintenance_work_mem so high that it exhausts the memory of the server. The pgvector guide also suggests keeping m and ef_construction at their defaults unless recall is low.', 'warn')}
''', kw=['maintenance_work_mem', 'parallel workers', 'build time', 'm', 'ef_construction', 'load then index'])

K.lesson('used', 'Will my query use the index', f'''
{talk('The most common surprise is a query that ignores the index. The rule from the pgvector guide is simple: the query needs ORDER BY on a distance operator, ascending, and a LIMIT. The operator must match the operator class of the index. Writing ORDER BY 1 minus the cosine distance descending gives the same order to a human, but not to the planner. On small tables PostgreSQL may also decide a plain scan is cheaper, which is often true. Press Step to see each plan.')}
{pg('Build an index and read the plans', BUILD, {2: 'Memory for the build.', 5: 'vector_cosine_ops serves the &lt;=&gt; operator.', 8: 'Like the pgvector guide, discourage plain scans to see the index plan.', 10: 'Index Scan using items_hnsw: good.', 14: 'Sort on an expression: no index.', 18: 'Wrong operator for this index: no index.'}, setup_sql=ITEMS)}
{run('choose')}
''', kw=['EXPLAIN', 'index not used', 'ORDER BY', 'operator class', 'enable_seqscan', 'planner'])

K.lesson('run', 'Running indexes day to day', f'''
{talk('Once the index exists, you tune and look after it. Set hnsw.ef_search per query with SET LOCAL inside a transaction, so one heavy query does not change the setting for every other query on the connection. Deleted and updated rows leave dead entries behind, and vacuuming an HNSW index can take a while, so the pgvector guide suggests reindexing first and vacuuming after. HNSW has no training step, so you can even create it on an empty table and let rows join the graph as they arrive.')}
{pg('SET LOCAL, deletes, reindex and empty tables', LOCAL, {3: 'Only inside this transaction.', 8: 'Default 40 again after COMMIT.', 11: 'Half the rows deleted: dead entries in the index.', 12: 'Rebuild, then VACUUM, which is faster.', 18: 'HNSW on an empty table is fine.'}, setup_sql=ITEMS + 'CREATE INDEX items_hnsw ON items USING hnsw (embedding vector_cosine_ops);\n')}
{ts('set_local.ts', TX_TS, {3: 'Validate before building SQL text.', 6: 'SET LOCAL lasts until COMMIT.', 7: 'The vector itself goes in as a parameter, never pasted into the SQL.'})}
''', kw=['SET LOCAL', 'hnsw.ef_search', 'VACUUM', 'REINDEX', 'dead tuples', 'empty table'])

K.lesson('prod', 'Building indexes in production', f'''
{talk('A plain CREATE INDEX blocks writes to the table while it runs, which can be hours for a big table. CREATE INDEX CONCURRENTLY lets inserts and updates continue, at the cost of a slower build. You can watch progress from another session in pg_stat_progress_create_index. If a concurrent build fails, PostgreSQL leaves an invalid index behind, which you drop and build again. Run these on your lab, not in this page.')}
{show('Production index build', PROD, {2: 'Memory for the graph, within what the server can spare.', 3: 'Seven workers plus the leader. max_parallel_workers may need raising too.', 4: 'CONCURRENTLY: writes continue during the build.', 7: 'For HNSW the phases are initializing and loading tuples.', 10: 'Find indexes left invalid by a failed build.'}, 'sql')}
{run('progress')}
{steps('A safe index change', [
    'Check free memory and disk. An index can be larger than the table.',
    'Run CREATE INDEX CONCURRENTLY with suitable memory and workers.',
    'Watch pg_stat_progress_create_index from another session.',
    'Check for invalid indexes. Drop and retry if the build failed.',
    'Run EXPLAIN on real queries and measure recall before switching traffic.'])}
''', kw=['CREATE INDEX CONCURRENTLY', 'pg_stat_progress_create_index', 'invalid index', 'production', 'locks', 'parallel build'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Beginners create an index with the defaults. Intermediate learners pick the operator class and read EXPLAIN. Professionals tune memory, workers and ef_search, and keep indexes healthy after deletes. Experts plan concurrent builds, capacity and recall checks for billions of rows.')}
{ladder(
    '<p>CREATE INDEX ... USING hnsw with the defaults.</p>',
    '<p>Operator classes, EXPLAIN, ORDER BY with LIMIT, ef_search.</p>',
    '<p>maintenance_work_mem, parallel workers, SET LOCAL, REINDEX and VACUUM.</p>',
    '<p>Concurrent builds, invalid index recovery, capacity planning, recall regression checks.</p>')}
{grow('Create a working vector index.', 'Make every query use it.', 'Run index changes safely on a busy database.')}
{pglab('Index for inner product', 'Create an HNSW index named <code>items_ip</code> for <b>inner product</b> on <code>items.embedding</code>, then return the <b>id</b> of the <b>5</b> rows with the largest inner product with row 1 using the matching operator, best first.',
       "CREATE INDEX items_ip ON items USING hnsw (embedding vector_l2_ops);\nSELECT id FROM items ORDER BY embedding <-> (SELECT embedding FROM items WHERE id = 1) LIMIT 5;",
       """CREATE INDEX items_ip ON items USING hnsw (embedding vector_ip_ops);
SELECT id FROM items ORDER BY embedding <#> (SELECT embedding FROM items WHERE id = 1) LIMIT 5;""", setup_sql=ITEMS, hint='vector_ip_ops and the &lt;#&gt; operator, which returns the negative inner product so ascending order is best first.')}
{lab('Time a build', 'On your lab load 200,000 vectors of 768 numbers. Build HNSW with maintenance_work_mem at 64MB and again at 2GB, and with 2 and then 6 parallel workers. Record the times and any notice, and watch pg_stat_progress_create_index while it runs.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Build</b>: USING hnsw (col opclass) WITH (m = 16, ef_construction = 64), after loading data.',
    '<b>Speed</b>: maintenance_work_mem large enough for the graph, more parallel workers.',
    '<b>Use</b>: ORDER BY the matching operator, ascending, with LIMIT. Check with EXPLAIN.',
    '<b>Run</b>: SET LOCAL hnsw.ef_search per query, REINDEX then VACUUM after many deletes.',
    '<b>Production</b>: CREATE INDEX CONCURRENTLY, watch progress, drop invalid indexes.'],
    'pgvector 3.3: a complete app in Python and TypeScript.')}
{files('Two tasks: pick the operator class, and check whether a query can use the index.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Default m for a pgvector HNSW index?', ['8', '16', '40', '64'], 1, 'Links per layer.', 'ef_construction defaults to 64.')
K.quiz('e', 'Which operator class serves cosine distance on vector?', ['vector_l2_ops', 'vector_cosine_ops', 'vector_ip_ops', 'bit_hamming_ops'], 1, 'Match the operator.', '&lt;=&gt; is cosine.')
K.quiz('e', 'Which ORDER BY can use a cosine HNSW index?', ['ORDER BY 1 - (e &lt;=&gt; q) DESC', 'ORDER BY e &lt;=&gt; q LIMIT 5', 'ORDER BY e &lt;-&gt; q LIMIT 5', 'ORDER BY id'], 1, 'Operator ascending plus LIMIT.', 'Expressions cannot.')
K.quiz('m', 'Why build the index after loading data?', ['SQL rules', 'It is faster than inserting into an existing index row by row', 'Indexes need empty tables', 'To save disk'], 1, 'Bulk build.', 'The pgvector guide says the same.')
K.quiz('m', 'What does SET LOCAL hnsw.ef_search = 100 do?', ['Changes it forever', 'Changes it for the current transaction only', 'Rebuilds the index', 'Nothing'], 1, 'Scoped.', 'Use BEGIN and COMMIT around it.')
K.quiz('m', 'pgvector prints a notice during an HNSW build. Most likely about', ['Syntax', 'The graph no longer fitting in maintenance_work_mem', 'Disk full', 'Locks'], 1, 'Memory.', 'The build continues, much slower.')
K.quiz('m', 'Can an HNSW index be created on an empty table?', ['No', 'Yes, it has no training step', 'Only with IVFFlat', 'Only on halfvec'], 1, 'No k-means.', 'IVFFlat should wait for data.')
K.quiz('h', 'Why CREATE INDEX CONCURRENTLY in production?', ['It is faster', 'Writes can continue during the build', 'It uses less memory', 'It gives better recall'], 1, 'No blocking.', 'It is actually slower.')
K.quiz('h', 'A concurrent build failed halfway. What is left?', ['Nothing', 'An INVALID index to drop and rebuild', 'A working index', 'A corrupt table'], 1, 'indisvalid = false.', 'DROP INDEX CONCURRENTLY.')
K.quiz('h', 'Many deletes, VACUUM on the HNSW table is slow. The guide suggests', ['Turn off autovacuum', 'REINDEX INDEX CONCURRENTLY first, then VACUUM', 'Raise ef_search', 'Drop the table'], 1, 'Rebuild first.', 'Vacuuming HNSW can take a while.')
K.quiz('x', 'Interview: after adding an index, a query still shows Seq Scan. Walk through your checks.', ['Restart PostgreSQL', 'Check the ORDER BY is the matching operator ascending with LIMIT, the opclass matches, casts match any expression index, the table is big enough, then compare with SET LOCAL enable_seqscan = off', 'Add more RAM', 'Drop the index'], 1, 'Planner rules.', 'Small tables may rightly use a scan.')

K.calc('e', 'Default max_parallel_maintenance_workers is 2. Processes building with the leader?', '3', 'Workers plus leader.', ['2 workers.', 'Plus 1 leader.', eq('3')], check=3)
K.calc('e', 'Progress shows blocks_done 1,800 of 9,000. Percent?', '20', 'Divide.', ['1,800 / 9,000 = 0.2.', 'Times 100.', eq('20%')], check=20)
K.calc('m', 'That took 60 s. Seconds left at the same rate?', '240', 'Remaining / rate.', ['Rate 30 blocks per second.', '7,200 blocks left.', eq('240 s')], check=240)
K.calc('m', 'ef_search 40 by default. How many times larger is 200?', '5', 'Divide.', ['200 / 40.', 'Ratio.', eq('5 times')], check=5)
K.calc('h', 'm = 16: links per row on layer 0 in pgvector HNSW (2 &times; m)?', '32', 'Bottom layer keeps 2m.', ['m = 16.', 'Layer 0 allows 2 &times; m.', eq('32')], check=32)
K.calc('h', '10 million rows &times; 32 links &times; 8 bytes per link: GiB for links alone? 1 decimal.', '2.4', 'Multiply then divide.', ['10,000,000 &times; 32 = 320,000,000 links.', '&times; 8 = 2,560,000,000 bytes.', eq('/ 2<sup>30</sup> = 2.4 GiB')], check=round(2_560_000_000 / 2**30, 1), tol=0.05)

K.assign('opclass', 'e', 'Pick the operator class',
         '<p>Write <code>opclass(col_type, metric)</code>. col_type is vector, halfvec or sparsevec. metric is l2, inner, cosine or l1. Return the pgvector operator class, for example vector_cosine_ops or halfvec_ip_ops. Inner product uses the short name ip.</p>',
         '''
def opclass(col_type, metric):
    # your code here
    pass
''', [('opclass("vector", "cosine")', 'vector_cosine_ops'), ('opclass("halfvec", "inner")', 'halfvec_ip_ops'), ('opclass("sparsevec", "l2")', 'sparsevec_l2_ops')],
         '''
def opclass(col_type, metric):
    short = {"l2": "l2", "inner": "ip", "cosine": "cosine", "l1": "l1"}[metric]
    return f"{col_type}_{short}_ops"
''', 'Map inner to ip, then join with underscores.', '<p>bit columns use bit_hamming_ops and bit_jaccard_ops instead.</p>')
K.assign('usable', 'm', 'Can this query use the index?',
         '<p>Write <code>uses_index(order_by, has_limit, index_op)</code>. Return True only when has_limit is True and order_by is exactly <code>"embedding " + index_op + " :q"</code> (ascending, no expression, no DESC).</p>',
         '''
def uses_index(order_by, has_limit, index_op):
    # your code here
    pass
''', [('uses_index("embedding <=> :q", True, "<=>")', True), ('uses_index("1 - (embedding <=> :q) DESC", True, "<=>")', False), ('uses_index("embedding <=> :q", False, "<=>")', False), ('uses_index("embedding <-> :q", True, "<=>")', False)],
         '''
def uses_index(order_by, has_limit, index_op):
    return has_limit and order_by.strip() == f"embedding {index_op} :q"
''', 'Compare the text exactly and require the LIMIT.', '<p>A toy version of the planner rule from the pgvector guide.</p>')

K.must('Create', 'CREATE INDEX ON t USING hnsw (col vector_cosine_ops) WITH (m = 16, ef_construction = 64). One index per distance you query.')
K.must('Fast builds', 'Load first, then index. Graph inside maintenance_work_mem. Raise max_parallel_maintenance_workers (default 2).')
K.must('Used', 'ORDER BY col &lt;op&gt; :q ascending with LIMIT, operator matches the opclass. Check with EXPLAIN.')
K.must('Day to day', 'SET LOCAL hnsw.ef_search in a transaction. After many deletes: REINDEX CONCURRENTLY, then VACUUM.')
K.must('Production', 'CREATE INDEX CONCURRENTLY, watch pg_stat_progress_create_index, drop invalid indexes and retry.')

T = K.topic(
    slug='rg-pgindex', topic='rg-pgindex', step=(1, 'pgvector in depth', 'rg-p1', 'Store, index and query vectors in PostgreSQL, and build an app on top.', 'pgvector and vector databases'),
    title='Building and running pgvector indexes', short='pgvector indexes', badge='3.2', minutes=55,
    lead='How an HNSW index is built row by row, which settings make builds fast, why a query sometimes ignores the index, and how to tune, maintain and build indexes safely in production, with real plans from PostgreSQL 19.',
    desc='pgvector index, CREATE INDEX hnsw, operator class, vector_cosine_ops, m, ef_construction, maintenance_work_mem, max_parallel_maintenance_workers, EXPLAIN, index not used, SET LOCAL, hnsw.ef_search, REINDEX, VACUUM, CREATE INDEX CONCURRENTLY, pg_stat_progress_create_index',
    summary='HNSW builds, build settings, when queries use the index, SET LOCAL tuning, maintenance and concurrent builds.',
    keywords=['pgvector index', 'HNSW', 'EXPLAIN', 'CONCURRENTLY', 'ef_search'],
    recap='<p>Build after loading, match the operator, tune per query and change indexes without blocking writes.</p>',
    added='2026-12-07')
