# Inside vector search 2.3: filtered search. Checked against the pgvector README (Filtering: index on the filter column,
# multicolumn indexes, filtering applied after an approximate index scan so a 10 percent condition with ef_search 40
# returns about 4 rows, partial indexes, list partitioning, multitenancy, iterative index scans from 0.8.0 with
# hnsw.iterative_scan strict_order or relaxed_order, ivfflat.iterative_scan, hnsw.max_scan_tuples 20,000 by default,
# hnsw.scan_mem_multiplier, ivfflat.max_probes, the materialized CTE with ORDER BY distance + 0 for PostgreSQL 17 and
# later), Patel et al. 2024 (ACORN, SIGMOD), the Qdrant docs (payload indexes and filterable HNSW) and the Pinecone docs
# (metadata filters with $eq, $in, $gte and namespaces), with the SQL below run in PGlite with pgvector 0.8.7.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from rgkit import see, ts, pg, pglab, lab

chapter('rg-filter')
K = Kit()

K.code('post', r'''
# Post filtering: take ef candidates from the index, then drop rows that fail the filter
import random

random.seed(2)
rows = [{"id": i, "cat": random.choices(["shoes", "shirts", "hats"], [45, 45, 10])[0], "dist": random.random()} for i in range(5000)]
by_dist = sorted(rows, key=lambda r: r["dist"])            # what an index would hand over, nearest first

def post_filter(cat, ef, k):
    return [r["id"] for r in by_dist[:ef] if r["cat"] == cat][:k]

def iterative(cat, ef, k, max_scan=20000):
    got, scanned = [], 0
    while len(got) < k and scanned < min(max_scan, len(by_dist)):
        batch = by_dist[scanned:scanned + ef]
        scanned += len(batch)
        got += [r["id"] for r in batch if r["cat"] == cat]
    return got[:k], scanned

for cat in ["shoes", "hats"]:
    print(f"{cat:6s} post filter, ef 40: {len(post_filter(cat, 40, 10))} of 10 rows")
    found, scanned = iterative(cat, 40, 10)
    print(f"{cat:6s} iterative scan:     {len(found)} of 10 rows after {scanned} candidates")
''', long=True)

K.code('expect', r'''
# How many rows survive a post filter on average? ef x selectivity
for selectivity in [0.5, 0.1, 0.02, 0.005]:
    for ef in [40, 200]:
        expected = ef * selectivity
        print(f"filter keeps {selectivity:6.1%} of rows, ef {ef:3d}: about {expected:5.1f} rows survive")
''')

K.code('plan', r'''
# Pick a strategy from the share of rows the filter keeps and how many distinct values it has
def strategy(selectivity, distinct_values, tenants=False):
    if tenants:
        return "partition by tenant (or a table per tenant)"
    if selectivity <= 0.01:
        return "B-tree index on the filter column, exact scan of the few rows"
    if distinct_values <= 10:
        return "partial HNSW index per value"
    return "HNSW with iterative scans (relaxed_order plus a re-sort)"

cases = [(0.002, 50000, False), (0.3, 3, False), (0.05, 2000, False), (0.01, 900, True)]
for sel, distinct, ten in cases:
    print(f"keeps {sel:5.1%}, {distinct:5d} values, tenants={ten!s:5s} -> {strategy(sel, distinct, ten)}")
''')

FILTER_TS = '''// Pinecone style metadata filter, evaluated on plain objects
type Meta = Record<string, string | number>;
type Cond = { $eq?: string | number; $in?: (string | number)[]; $gte?: number };

function matches(meta: Meta, filter: Record<string, Cond>): boolean {
  return Object.entries(filter).every(([field, cond]) => {
    const v = meta[field];
    if (cond.$eq !== undefined && v !== cond.$eq) return false;
    if (cond.$in !== undefined && !cond.$in.includes(v)) return false;
    if (cond.$gte !== undefined && !(typeof v === "number" && v >= cond.$gte)) return false;
    return true;
  });
}

const docs: Meta[] = [{ lang: "en", year: 2024 }, { lang: "hi", year: 2026 }, { lang: "en", year: 2026 }];
const filter = { lang: { $in: ["en", "ta"] }, year: { $gte: 2025 } };
console.log(docs.map((d) => matches(d, filter)));'''

SHOP = '''
SELECT setseed(0.42);
CREATE TABLE shop AS
SELECT i AS id,
       CASE WHEN i % 100 = 0 THEN 'rare' ELSE 'c' || (i % 10) END AS category,
       (SELECT array_agg(random())::vector(32) FROM generate_series(1, 32) WHERE i > 0) AS embedding
FROM generate_series(1, 20000) AS i;
CREATE INDEX shop_hnsw ON shop USING hnsw (embedding vector_l2_ops);
'''

PROBLEM = '''-- On a big table PostgreSQL would pick the HNSW index. Make it do so here too.
SET enable_seqscan = off;

-- The plan: the index produces rows by distance, and the filter runs afterwards
EXPLAIN (COSTS OFF)
SELECT id FROM shop WHERE category = 'c3'
ORDER BY embedding <-> (SELECT embedding FROM shop WHERE id = 1) LIMIT 10;

-- c3 is 10 percent of rows. With ef_search 40, about 4 rows survive.
SELECT count(*) AS rows_back FROM (
  SELECT id FROM shop WHERE category = 'c3'
  ORDER BY embedding <-> (SELECT embedding FROM shop WHERE id = 1) LIMIT 10) r;

-- 'rare' is 1 percent of rows: usually nothing survives
SELECT count(*) AS rows_back FROM (
  SELECT id FROM shop WHERE category = 'rare'
  ORDER BY embedding <-> (SELECT embedding FROM shop WHERE id = 1) LIMIT 10) r;

-- pgvector 0.8: keep scanning the index until 10 rows match
SET hnsw.iterative_scan = strict_order;
SELECT count(*) AS rows_back FROM (
  SELECT id FROM shop WHERE category = 'rare'
  ORDER BY embedding <-> (SELECT embedding FROM shop WHERE id = 1) LIMIT 10) r;'''

RELAXED = '''-- relaxed_order finds more rows, but they may come slightly out of order
SET hnsw.iterative_scan = relaxed_order;

-- A materialized CTE plus ORDER BY distance + 0 puts them back in exact order
WITH relaxed AS MATERIALIZED (
  SELECT id, embedding <-> (SELECT embedding FROM shop WHERE id = 1) AS distance
  FROM shop WHERE category = 'rare' ORDER BY distance LIMIT 5
)
SELECT id, round(distance::numeric, 3) AS distance FROM relaxed ORDER BY distance + 0;'''

OTHER = '''-- Few distinct values you query often: a partial index per value
CREATE INDEX shop_rare ON shop USING hnsw (embedding vector_l2_ops) WHERE (category = 'rare');
EXPLAIN (COSTS OFF)
SELECT id FROM shop WHERE category = 'rare'
ORDER BY embedding <-> (SELECT embedding FROM shop WHERE id = 1) LIMIT 5;

-- A selective filter: a plain B-tree finds the rows, then an exact sort
CREATE INDEX shop_cat ON shop (category);
EXPLAIN (COSTS OFF)
SELECT id FROM shop WHERE category = 'c3'
ORDER BY embedding <-> (SELECT embedding FROM shop WHERE id = 1) LIMIT 5;

-- Many tenants: one partition per tenant keeps each tenant's index separate
CREATE TABLE docs (tenant int, embedding vector(3)) PARTITION BY LIST (tenant);
CREATE TABLE docs_t1 PARTITION OF docs FOR VALUES IN (1);
CREATE TABLE docs_t2 PARTITION OF docs FOR VALUES IN (2);
CREATE INDEX ON docs USING hnsw (embedding vector_l2_ops);
INSERT INTO docs VALUES (1, '[1,0,0]'), (1, '[0.9,0.1,0]'), (2, '[1,0,0]');
SELECT tableoid::regclass AS partition, count(*) FROM docs GROUP BY 1 ORDER BY 1;'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'Search with a condition', f'''
{talk('Real questions come with conditions. Show me running shoes like this one, but only in size nine and under two thousand rupees. Find help articles about refunds, but only for India and only from this year. Search my company’s documents, but only the ones I am allowed to see. Each of these is a nearest neighbour search plus a WHERE clause. That sounds easy, but approximate indexes were built to find the nearest vectors, not the nearest vectors that also pass a test. The order in which you search and filter changes both the answer and the speed.')}
{wwh('Filtered vector search returns the k nearest vectors that also satisfy conditions on other columns, such as category, date, language, tenant or permissions.',
     'Almost every real RAG system needs it, for relevance (only current documents) and for safety (only documents this user may read).',
     'Pre filter then scan exactly, post filter after an approximate index scan, scan the index iteratively until enough rows pass, or split the index by partial indexes or partitions.')}
{scene('the shoe shop', '<p>You ask a shop assistant for the ten shoes most like the pair you are holding, but only in red. A lazy assistant grabs the forty most similar pairs from the shelf, then removes the ones that are not red, and comes back with four. A careful one keeps fetching until there are ten red pairs. pgvector 0.8 taught its index to be the careful assistant.</p>')}
{viz('rgfilter')}
''', kw=['filtered search', 'WHERE clause', 'metadata filter', 'conditions', 'permissions', 'category'])

K.lesson('post', 'Post filtering and the missing rows', f'''
{talk('With an approximate index, PostgreSQL asks the index for the nearest rows, and the index returns up to ef_search of them, forty by default. Only then is the WHERE clause checked. If the condition matches ten percent of rows, about four of the forty survive, so a query asking for ten results gets four. If it matches one percent, you usually get none. The program simulates this, and the SQL example shows it in real pgvector.')}
{fx('Rows expected after post filtering', 'rows &asymp; ef<sub>search</sub> &times; selectivity', 'selectivity = share of rows that pass the filter. Capped at k.', key=True)}
{run('expect')}
{run('post')}
{note('Raising ef_search to 400 hides the problem for common filters but not for rare ones, and makes every query slower. Use iterative scans or one of the other strategies instead.', 'warn')}
''', kw=['post filtering', 'ef_search', 'selectivity', 'too few results', 'missing rows'])

K.lesson('iterative', 'Iterative index scans in pgvector 0.8', f'''
{talk('pgvector 0.8.0, released in October 2024, added iterative index scans. When too few rows pass the filter, the index keeps going and hands over more candidates, until enough rows match or a limit is reached. strict_order keeps results in exact distance order. relaxed_order finds more rows and allows small ordering slips, which you fix with a materialized CTE and a final sort. For HNSW, hnsw.max_scan_tuples caps the work, twenty thousand by default. For IVFFlat, ivfflat.max_probes caps how many lists it may open. Press Step on the examples to watch the rare category go from zero rows to ten.')}
{pg('The problem and the fix, live', PROBLEM, {2: 'Small tables would use a plain scan. Large ones use the index, so we force that here.', 5: 'Index Scan with a Filter line underneath: the filter runs after the index.', 10: 'About 4 of 10 rows come back.', 15: 'Nothing passes the rare filter in the first 40 candidates.', 20: 'strict_order keeps scanning until 10 rows match.'}, setup_sql=SHOP)}
{pg('relaxed_order with an exact re-sort', RELAXED, {2: 'Better recall, ordering may slip slightly.', 5: 'MATERIALIZED stops PostgreSQL from merging the CTE into the outer query.', 9: '+ 0 is needed on PostgreSQL 17 and later so the outer sort really happens.'}, setup_sql=SHOP + 'SET enable_seqscan = off;\n')}
{table(['Setting', 'Default', 'What it does'], [
    ['hnsw.iterative_scan', 'off', 'strict_order or relaxed_order turn iterative scans on'],
    ['ivfflat.iterative_scan', 'off', 'relaxed_order turns them on for IVFFlat'],
    ['hnsw.max_scan_tuples', '20,000', 'Approximate cap on rows visited'],
    ['hnsw.scan_mem_multiplier', '1', 'Memory cap as a multiple of work_mem'],
    ['ivfflat.max_probes', 'all lists', 'Cap on lists opened while iterating']])}
''', kw=['iterative scan', 'strict_order', 'relaxed_order', 'hnsw.max_scan_tuples', 'ivfflat.max_probes', 'materialized CTE', 'pgvector 0.8'])

K.lesson('other', 'Pre filtering, partial indexes and partitions', f'''
{talk('Iterative scans are not the only tool. When the filter keeps very few rows, say one customer’s two hundred documents out of ten million, the fastest plan is to find those rows with a normal B-tree index and measure each one exactly. That is pre filtering, and it is exact. When a few filter values are used all the time, a partial index builds a separate small HNSW graph for each value. And when every tenant must be kept apart, list partitioning gives each tenant its own table and its own index, so one tenant’s data never affects another’s recall or speed.')}
{pg('Partial index, B-tree and partitions', OTHER, {2: 'A small HNSW index that holds only rare rows.', 4: 'The plan uses shop_rare: no filtering after the fact.', 8: 'A plain index on the category column.', 10: 'Bitmap scan on shop_cat finds the c3 rows, then an exact sort.', 14: 'One partition per tenant.', 17: 'Creating the index on the parent creates one per partition.'}, setup_sql=SHOP)}
{run('plan')}
{versus('Filter strategies', ['Strategy', 'Exact', 'Best when'], [
    ['Pre filter with B-tree', 'Yes', 'The filter keeps few rows (under about 1 percent)'],
    ['Post filter', 'No', 'The filter keeps most rows'],
    ['Iterative scan', 'No, but fills k', 'Mixed filters, the general default in pgvector 0.8'],
    ['Partial index', 'No', 'A few filter values used all the time'],
    ['Partitioning', 'No', 'Tenants or large categories that must be separate']],
    'Check the plan with EXPLAIN and measure recall with the filter on.')}
''', kw=['pre filtering', 'partial index', 'B-tree', 'partitioning', 'multitenancy', 'tenant isolation'])

K.lesson('vdb', 'Filters in vector databases', f'''
{talk('Dedicated vector databases face the same problem and solve it inside the index. Pinecone lets you attach metadata to each record and pass a filter with operators like $eq, $in and $gte, and namespaces keep tenants apart. Qdrant builds payload indexes and adds extra graph links so the HNSW graph stays connected inside common filter values. The ACORN method, published by Patel and others at SIGMOD 2024, builds a denser graph so a search can skip rows that fail the filter without getting stuck. The lesson is the same everywhere: test recall with your real filters turned on.')}
{ts('metadata_filter.ts', FILTER_TS, {3: 'A tiny subset of the operators real vector databases accept.', 5: 'A record passes only if every field condition passes.', 16: 'lang in en or ta, and year 2025 or later.'})}
{note('Permission filters are a security control, not a ranking hint. Apply them inside the database query so a document the user may not read can never reach the prompt. The Production part covers this in depth.', 'warn')}
{see('genai', 'ga-retrieve', 'Generative AI: retrieval strategies', 'How filters fit into the wider retrieval step of a RAG system.')}
''', kw=['metadata filtering', 'Pinecone filter', 'namespaces', 'Qdrant', 'filterable HNSW', 'ACORN', 'permissions'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Beginners know a filter can remove too many answers. Intermediate learners use iterative scans and partial indexes. Professionals choose a strategy from the filter’s selectivity and test recall with filters on. Experts design filter aware indexes and tenant layouts for millions of customers.')}
{ladder(
    '<p>Searching then filtering can leave too few answers.</p>',
    '<p>Post and pre filtering, iterative scans, strict and relaxed order.</p>',
    '<p>Partial indexes, partitions, B-tree pre filters, recall with filters measured.</p>',
    '<p>Filter aware graphs (ACORN, filterable HNSW), tenant isolation at scale, permission aware retrieval.</p>')}
{grow('Spot a filter that returns too few rows.', 'Fix it with iterative scans or a partial index.', 'Design filtered search for a multi tenant platform.')}
{pglab('Ten rare rows, in order', 'The HNSW index <code>shop_hnsw</code> exists and plain scans are turned off. Turn on <b>strict</b> iterative scans, then return the <b>id</b> of the <b>10</b> rows with category <code>rare</code> nearest to row 1 by L2 distance, nearest first.',
       "SELECT id FROM shop WHERE category = 'rare' ORDER BY embedding <-> (SELECT embedding FROM shop WHERE id = 1) LIMIT 10;",
       """SET hnsw.iterative_scan = strict_order;
SELECT id FROM shop WHERE category = 'rare' ORDER BY embedding <-> (SELECT embedding FROM shop WHERE id = 1) LIMIT 10;""",
       setup_sql=SHOP + 'SET enable_seqscan = off;\n', hint='Put SET hnsw.iterative_scan = strict_order on its own line before the filtered query.')}
{lab('Filters on your lab', 'Add a <code>lang</code> column to your document table with three languages in a 70, 25 and 5 percent mix. Measure how many of 10 rows come back for each language with iterative scans off, strict and relaxed, and time each with <code>\\timing</code>.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Post filtering</b> after an approximate scan returns about ef &times; selectivity rows.',
    '<b>Iterative scans</b> (pgvector 0.8.0): strict_order or relaxed_order keep scanning until k rows match.',
    '<b>Pre filter</b> with a B-tree when the filter keeps very few rows. It is exact.',
    '<b>Partial indexes</b> for a few hot values, <b>partitions</b> for tenants.',
    '<b>Permissions</b> belong in the query, always. Measure recall with filters on.'],
    'pgvector and vector databases 3.1: pgvector in depth.')}
{files('Two tasks: rows left after post filtering, and a simple metadata filter.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Post filtering means', ['Filter first, then search', 'Search the index first, then drop rows that fail the condition', 'Send results by post', 'No filtering'], 1, 'Order matters.', 'The filter runs after the index.')
K.quiz('e', 'Why can a filtered HNSW query return fewer than LIMIT rows?', ['Bug in SQL', 'The index gives ef_search candidates and many fail the filter', 'The table is empty', 'LIMIT is ignored'], 1, 'ef_search.', 'Default 40 candidates.')
K.quiz('e', 'Which pgvector version added iterative index scans?', ['0.5.0', '0.7.0', '0.8.0', '1.0'], 2, 'October 2024.', 'hnsw.iterative_scan.')
K.quiz('m', 'A filter matches 10 percent of rows, ef_search is 40. Rows expected after post filtering?', ['40', '10', 'About 4', '0'], 2, 'ef &times; selectivity.', 'The pgvector README gives the same example.')
K.quiz('m', 'relaxed_order differs from strict_order because it', ['Is exact', 'May return rows slightly out of distance order, with better recall', 'Only works for IVF', 'Turns filters off'], 1, 'Order slips.', 'Re-sort with a materialized CTE.')
K.quiz('m', 'Why ORDER BY distance + 0 in the outer query?', ['Speed', 'On PostgreSQL 17 and later it forces a real re-sort', 'Rounding', 'Style'], 1, 'README note.', 'Otherwise the sort may be skipped.')
K.quiz('m', 'A filter keeps 0.1 percent of 10 million rows. Best plan?', ['HNSW post filter', 'B-tree on the filter column, then an exact scan of those rows', 'Raise ef_search to 10,000', 'No index'], 1, 'Few rows.', '10,000 exact checks are cheap.')
K.quiz('h', 'Which pgvector setting caps the rows an iterative HNSW scan visits?', ['ivfflat.probes', 'hnsw.max_scan_tuples', 'work_mem', 'ef_construction'], 1, '20,000 by default.', 'Approximate cap.')
K.quiz('h', 'For strict tenant isolation in pgvector the README suggests', ['One shared index', 'List partitioning or separate tables', 'A bigger ef', 'Binary quantisation'], 1, 'Separate indexes.', 'One tenant cannot affect another’s recall.')
K.quiz('h', 'ACORN (SIGMOD 2024) is', ['A database', 'A method for predicate agnostic filtered search with a denser graph', 'A tokenizer', 'A file format'], 1, 'Filter aware graph.', 'Search can skip failing rows.')
K.quiz('x', 'Interview: users of a small tenant get empty RAG results while big tenants are fine. Cause and fix?', ['Model bias', 'Shared HNSW index with post filtering on tenant: the small tenant’s rows rarely appear in the first ef candidates. Partition by tenant or pre filter with a B-tree, and enable iterative scans', 'Network', 'Cache'], 1, 'Selectivity.', 'Small tenants have tiny selectivity.')

K.calc('e', 'ef_search 40, filter keeps 25 percent. Rows expected?', '10', 'Multiply.', ['ef = 40.', 'Selectivity 0.25.', eq('10 rows')], check=10)
K.calc('e', 'ef_search 40, filter keeps 2 percent. Rows expected?', '0.8', 'Multiply.', ['ef = 40.', 'Selectivity 0.02.', eq('0.8 rows')], check=0.8, tol=0.001)
K.calc('m', 'You want 10 rows and the filter keeps 5 percent. ef needed on average?', '200', 'k / selectivity.', ['k = 10.', 'Selectivity 0.05.', eq('10 / 0.05 = 200')], check=200)
K.calc('m', '10 million rows, filter keeps 0.1 percent. Rows a pre filter scans?', '10000', 'Multiply.', ['10,000,000 rows.', '0.001 kept.', eq('10,000 rows')], check=10000)
K.calc('h', 'Iterative scan in batches of 40 with selectivity 0.01. Batches expected for 10 rows?', '25', 'Rows per batch then divide.', ['40 &times; 0.01 = 0.4 rows per batch.', '10 rows needed.', eq('10 / 0.4 = 25 batches')], check=25)
K.calc('h', 'Candidates visited in those batches? Does it stay under max_scan_tuples 20,000?', '1000', 'Batches &times; 40.', ['25 batches.', '40 each.', eq('1,000, well under 20,000')], check=1000)

K.assign('survive', 'e', 'Rows after post filtering',
         '<p>Write <code>post_filter(candidates, allowed, k)</code>. candidates is a list of (id, category) pairs, nearest first. Return the ids of the first k candidates whose category is in the set allowed.</p>',
         '''
def post_filter(candidates, allowed, k):
    # your code here
    pass
''', [('post_filter([(1, "a"), (2, "b"), (3, "a"), (4, "a")], {"a"}, 2)', [1, 3]), ('post_filter([(1, "a"), (2, "b")], {"c"}, 5)', []), ('post_filter([(5, "x"), (6, "y")], {"x", "y"}, 5)', [5, 6])],
         '''
def post_filter(candidates, allowed, k):
    return [i for i, cat in candidates if cat in allowed][:k]
''', 'A list comprehension with a condition, then slice to k.', '<p>Run it on 40 candidates and you see why rare filters return so few rows.</p>')
K.assign('meta', 'm', 'A small metadata filter',
         '<p>Write <code>matches(meta, flt)</code>. flt maps a field to a dict with any of the keys "eq", "in" and "gte". Return True only if every condition holds for meta. A missing field fails.</p>',
         '''
def matches(meta, flt):
    # your code here
    pass
''', [('matches({"lang": "en", "year": 2026}, {"lang": {"in": ["en", "ta"]}, "year": {"gte": 2025}})', True), ('matches({"lang": "hi"}, {"lang": {"eq": "en"}})', False), ('matches({}, {"year": {"gte": 1}})', False)],
         '''
def matches(meta, flt):
    for field, cond in flt.items():
        if field not in meta:
            return False
        v = meta[field]
        if "eq" in cond and v != cond["eq"]:
            return False
        if "in" in cond and v not in cond["in"]:
            return False
        if "gte" in cond and not v >= cond["gte"]:
            return False
    return True
''', 'Loop over the conditions and return False at the first one that fails.', '<p>This mirrors the $eq, $in and $gte operators of Pinecone style filters.</p>')

K.must('Problem', 'Approximate indexes filter after the scan: about ef_search &times; selectivity rows survive, often fewer than k.')
K.must('Iterative', 'pgvector 0.8.0: SET hnsw.iterative_scan = strict_order or relaxed_order. Caps: hnsw.max_scan_tuples, ivfflat.max_probes.')
K.must('Relaxed', 'relaxed_order plus WITH ... AS MATERIALIZED and ORDER BY distance + 0 gives exact order again.')
K.must('Other tools', 'B-tree pre filter for very selective filters, partial indexes for hot values, list partitions for tenants.')
K.must('Safety', 'Permission filters run inside the query. Always measure recall with real filters on.')

T = K.topic(
    slug='rg-filter', topic='rg-filter', step=(2, 'Smaller, measured, filtered', 'rg-v2', 'Compress vectors, measure recall and speed, and combine vector search with filters.', 'Inside vector search'),
    title='Filtered search: nearest, but only these', short='Filtered search', badge='2.3', minutes=55,
    lead='Why a WHERE clause can make an approximate index return too few rows, how pgvector 0.8 iterative scans fix it, and when to use pre filtering, partial indexes or partitions instead, all shown live in real pgvector.',
    desc='filtered vector search, metadata filtering, post filtering, pre filtering, iterative index scans, hnsw.iterative_scan, strict_order, relaxed_order, hnsw.max_scan_tuples, partial index, partitioning, multitenancy, ACORN, Qdrant filterable HNSW, Pinecone metadata filter',
    summary='Post and pre filtering, pgvector 0.8 iterative scans, partial indexes, partitions and filter aware vector databases.',
    keywords=['filtering', 'iterative scan', 'partial index', 'partitioning', 'metadata'],
    recap='<p>Know your filter’s selectivity, pick the strategy that fits it, and measure recall with the filter on.</p>',
    added='2026-12-07')
