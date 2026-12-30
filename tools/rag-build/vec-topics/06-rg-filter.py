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
<h3>Ten pairs of red shoes</h3>
<p>You go into a shoe shop, show a pair of running shoes and say: &ldquo;Please bring me the ten pairs that are most like these, but only in red.&rdquo;</p>
<p>The first assistant goes to the shelf, takes the forty most similar pairs and carries them to the front. There they look at the colour. Thirty-six pairs are not red and go back. They put four pairs in front of you and say that this is all there is. But that is not true. There are hundreds of red pairs on the shelf, only a little farther back.</p>
<p>The second assistant goes about it differently. They bring forty pairs, count four red ones and go to the shelf again. They bring the next forty, and the next, until ten red pairs are standing in front of you.</p>
{scene('the shoe shop', '<p>You ask a shop assistant for the ten shoes most like the pair you are holding, but only in red. A lazy assistant grabs the forty most similar pairs from the shelf, then removes the ones that are not red, and comes back with four. A careful one keeps fetching until there are ten red pairs. pgvector 0.8 taught its index to be the careful assistant.</p>')}
<h3>Nearly every real question has a condition</h3>
<p>In the lessons up to now the questions were pure: find the nearest vectors. In real life there is almost always something added. The help article should be about refunds, but it has to apply to India and be from this year. The shoes should be similar, but in size 9 and under 2,000 rupees. The document should answer the question, but the person asking must be allowed to read it.</p>
<p>In SQL that is a WHERE in front of the ORDER BY. With exact search it is no problem at all: the database looks at every row, throws out what does not fit, and sorts the rest. The result is right.</p>
<p>With an approximate index it gets difficult. The index was built from the vectors alone. It leads you to the nearest points, and it knows nothing about colour, country or permission. So the question is in which order you search and filter. If you filter after the search, too little may be left over. If you filter before it, you cannot use the index any more.</p>
{wwh('Filtered vector search returns the k nearest vectors that also satisfy conditions on other columns, such as category, date, language, tenant or permissions.',
     'Almost every real RAG system needs it, for relevance (only current documents) and for safety (only documents this user may read).',
     'Pre filter then scan exactly, post filter after an approximate index scan, scan the index iteratively until enough rows pass, or split the index by partial indexes or partitions.')}
<h3>See it happen</h3>
<p>In the animation there are 60 products, and 5 of them are hats. We want the 5 nearest hats. The index delivers 8 candidates at a time.</p>
{viz('rgfilter')}
<p>The 8 nearest products came, and not one of them was a hat. The result is empty: 0 of 5. The search was not broken. It did exactly what it was told, and then the filter threw everything away. This is the dangerous thing about this error. No error message appears. The user sees an empty page and believes that there are no hats.</p>
<p>Now switch on the iterative scan with one of the suggestions and watch how further batches are fetched until the five hats are there. That is the second assistant.</p>
''', kw=['filtered search', 'WHERE clause', 'metadata filter', 'conditions', 'permissions', 'category'])

K.lesson('post', 'Post filtering and the missing rows', f'''
<h3>How many remain, in one multiplication</h3>
<p>Filtering after the search is called post filtering. You can estimate in your head how many results survive.</p>
<p>You need two numbers. The first is how many candidates the index delivers. In pgvector with HNSW it is ef_search, so 40 if you have not changed anything. The second is the share of rows that pass the filter. It is called the selectivity. If 10 percent of all products are hats, then the selectivity is 0.1.</p>
{fx('Rows expected after post filtering', 'rows &asymp; ef<sub>search</sub> &times; selectivity', 'selectivity = share of rows that pass the filter. Capped at k.', key=True)}
<p>So with 40 candidates and a share of 10 percent, about 4 remain. You asked for 10 and receive 4. The program calculates this for some other cases.</p>
{run('expect')}
<p>If the filter lets through half of all rows, 20 of 40 remain, and nobody notices anything. That explains why the error is so often overlooked in tests. With 2 percent less than one row remains on average, and with half a percent practically nothing. Even an ef_search of 200 yields only a single row in that case.</p>
<p>The formula assumes that the filter has nothing to do with the meaning. In reality it often does. If someone searches for &ldquo;warm hat for the winter&rdquo; and filters by hats, then there are many hats among the nearest neighbours anyway, and more remain than calculated. The other way round it can be worse: somebody searches for &ldquo;running shoe&rdquo; and filters by hats by mistake.</p>
<h3>The two assistants as a program</h3>
{run('post')}
<p>There are 5,000 products, 45 percent shoes and 10 percent hats. With shoes, post filtering brings all 10 results. With hats it brings only 3. The iterative search fetches further groups of 40 and has 10 hats after 120 candidates. That is three times the work, but only for those questions that need it. For shoes it stops after the first group, as before.</p>
{note('Raising ef_search to 400 hides the problem for common filters but not for rare ones, and makes every query slower. Use iterative scans or one of the other strategies instead.', 'warn')}
<p>The simple way out would be to set ef_search to 400 for everything. Then all questions become slower, including the many that did not have a problem, and with a rare category it is still not enough. So we need something better.</p>
''', kw=['post filtering', 'ef_search', 'selectivity', 'too few results', 'missing rows'])

K.lesson('iterative', 'Iterative index scans in pgvector 0.8', f'''
<h3>Go on until there are enough</h3>
<p>Since version 0.8.0 of October 2024, pgvector can do what the second assistant does. It is called an iterative index scan. The index delivers its candidates, the filter checks them, and if there are too few, the index continues the search from where it stopped. It does not start again from the beginning. This saves a lot of work.</p>
<p>The feature is switched off by default. You switch it on with one line, and there are two variants.</p>
<p>With <code>strict_order</code> the results come in the exact order of their distance. With <code>relaxed_order</code> the index may mix up the order a little between the groups. In return it finds a bit more and is somewhat faster.</p>
<h3>The error and its repair, live</h3>
<p>The example has a shop with 20,000 products. The category c3 makes up 10 percent, and the category rare 1 percent. Watch the number of rows that come back each time.</p>
{pg('The problem and the fix, live', PROBLEM, {2: 'Small tables would use a plain scan. Large ones use the index, so we force that here.', 5: 'Index Scan with a Filter line underneath: the filter runs after the index.', 10: 'About 4 of 10 rows come back.', 15: 'Nothing passes the rare filter in the first 40 candidates.', 20: 'strict_order keeps scanning until 10 rows match.'}, setup_sql=SHOP)}
<p>Look at the plan in the second statement first. Under the line &ldquo;Index Scan using shop_hnsw&rdquo; there is a line with &ldquo;Filter&rdquo;. This is the pattern that you should learn to recognise. It means: the index delivers, and the filter is applied afterwards.</p>
<p>Then comes the damage. For c3 we wanted 10 rows and got 3, where the formula had predicted about 4. For rare we got 0. Finally the iterative scan is switched on, and the same question delivers all 10. One line has made the difference between an empty page and a correct answer.</p>
<p>The first line, <code>enable_seqscan = off</code>, is only there because the table is small. PostgreSQL would otherwise read it completely, which would be right and fast. With millions of rows it chooses the index by itself, and that is when the problem appears. It is therefore an error that shows up only when your company grows.</p>
<h3>Restoring the order</h3>
{pg('relaxed_order with an exact re-sort', RELAXED, {2: 'Better recall, ordering may slip slightly.', 5: 'MATERIALIZED stops PostgreSQL from merging the CTE into the outer query.', 9: '+ 0 is needed on PostgreSQL 17 and later so the outer sort really happens.'}, setup_sql=SHOP + 'SET enable_seqscan = off;\n')}
<p>With relaxed_order you have to sort once more at the end. The query first collects the results in a WITH part and sorts them outside again. MATERIALIZED forces PostgreSQL to finish the inner part first. The strange <code>+ 0</code> at the end prevents it from believing that the rows are already sorted. Without it, PostgreSQL would see that the inner query is ordered by distance and leave out the second sorting.</p>
<p>If you do not want to think about this, take strict_order. It is a little slower and always right.</p>
<h3>Where the search ends</h3>
<p>What happens if there are only 3 hats in the entire shop and you ask for 10? The iterative search would have to look at everything. To prevent a single question from occupying the server for minutes, there is a limit.</p>
{table(['Setting', 'Default', 'What it does'], [
    ['hnsw.iterative_scan', 'off', 'strict_order or relaxed_order turn iterative scans on'],
    ['ivfflat.iterative_scan', 'off', 'relaxed_order turns them on for IVFFlat'],
    ['hnsw.max_scan_tuples', '20,000', 'Approximate cap on rows visited'],
    ['hnsw.scan_mem_multiplier', '1', 'Memory cap as a multiple of work_mem'],
    ['ivfflat.max_probes', 'all lists', 'Cap on lists opened while iterating']])}
<p>With HNSW it ends at about 20,000 rows. If a filter lets through only one row in 100,000, then even the iterative scan may come back with empty hands. You can raise the limit. But for such rare values there is a better way, and it comes in the next lesson.</p>
''', kw=['iterative scan', 'strict_order', 'relaxed_order', 'hnsw.max_scan_tuples', 'ivfflat.max_probes', 'materialized CTE', 'pgvector 0.8'])

K.lesson('other', 'Pre filtering, partial indexes and partitions', f'''
<h3>When only a few remain, forget the index</h3>
<p>A customer has 200 documents in your database of 10 million, and is allowed to search only in those. Why should the index look for the nearest neighbours among 10 million, of which 9,999,800 are forbidden.</p>
<p>Take the 200 documents and calculate all 200 distances. That takes less than a millisecond and is exact. To find the 200 quickly, you need an entirely normal index on the column with the customer number, a B-tree. This way of proceeding is called pre-filtering: first the condition, then the distances.</p>
<p>A useful rule of thumb: if fewer than about 10,000 rows remain after the filter, then pre-filtering is the best solution. It is simple, it is exact, and it is fast.</p>
<p>PostgreSQL decides by itself which way it takes. It estimates how many rows the filter lets through and compares the costs. For this it needs current statistics, so <code>ANALYZE</code> should have been run after large changes.</p>
<h3>A small index for each frequent value</h3>
<p>If you have five languages and nearly every question is asked in one language, then you can build a separate HNSW index for each language. PostgreSQL calls this a partial index. It contains only the rows that satisfy its condition. If you search in it, everything you find already fits the filter, and nothing is thrown away.</p>
<p>This works well with a few fixed values. With 5,000 customers you would need 5,000 indexes, and then it becomes unmanageable.</p>
<h3>A separate house for each tenant</h3>
<p>If your software is used by many companies whose data must never be mixed, then there is a third way: partitions. The table is divided into parts, one per company or per group of companies. Each part has its own index. A question from company A only touches the part of company A.</p>
<p>This is good for the speed and also for safety. And if a company leaves, you delete its part in one step, without having to repair a large index.</p>
{pg('Partial index, B-tree and partitions', OTHER, {2: 'A small HNSW index that holds only rare rows.', 4: 'The plan uses shop_rare: no filtering after the fact.', 8: 'A plain index on the category column.', 10: 'Bitmap scan on shop_cat finds the c3 rows, then an exact sort.', 14: 'One partition per tenant.', 17: 'Creating the index on the parent creates one per partition.'}, setup_sql=SHOP)}
<p>Compare the two plans in the output. In the first there is only &ldquo;Index Scan using shop_rare&rdquo;, and there is no Filter line any more. The small index contains nothing but rare products. In the second you see &ldquo;Bitmap Index Scan on shop_cat&rdquo; and a sorting above it. That is pre-filtering: find the rows by category, calculate all distances, sort. At the end you can see that the three documents lie in two separate partitions.</p>
<h3>Which one should I take</h3>
<p>The program puts the decision into a few lines.</p>
{run('plan')}
<p>It first asks about tenants, then about the share that remains, and then about the number of different values. If none of the special cases fits, the iterative scan is the answer. In practice you should start with it and only add one of the others when a measurement shows that it is worth it.</p>
{versus('Filter strategies', ['Strategy', 'Exact', 'Best when'], [
    ['Pre filter with B-tree', 'Yes', 'The filter keeps few rows (under about 1 percent)'],
    ['Post filter', 'No', 'The filter keeps most rows'],
    ['Iterative scan', 'No, but fills k', 'Mixed filters, the general default in pgvector 0.8'],
    ['Partial index', 'No', 'A few filter values used all the time'],
    ['Partitioning', 'No', 'Tenants or large categories that must be separate']],
    'Check the plan with EXPLAIN and measure recall with the filter on.')}
''', kw=['pre filtering', 'partial index', 'B-tree', 'partitioning', 'multitenancy', 'tenant isolation'])

K.lesson('vdb', 'Filters in vector databases', f'''
<h3>The same problem in other houses</h3>
<p>Specialised vector databases know this difficulty as well, and each has an answer built in. It is worth knowing the ideas, because they show what is possible.</p>
<p>In Pinecone you attach data to each vector, called metadata, and send a filter along with the question. The filter is applied during the search and not afterwards. For separating customers there are namespaces, which are similar to partitions.</p>
<p>Qdrant looks first at how many points the filter lets through. If there are few, it goes through them directly, as in pre-filtering. If there are many, it walks through the graph and skips the points that do not fit. For this to work it adds extra connections between points with the same value when it builds the graph.</p>
<h3>Why the graph falls apart</h3>
<p>The extra connections have a reason. Think of the road network from the HNSW chapter and imagine that you may only enter red towns. If 90 percent of the towns are closed, then most roads are closed too. There are still red towns behind them, but no way leads there. The graph falls apart into islands.</p>
<p>The method ACORN, published in 2024 by Liana Patel and others, solves this by giving each point many more connections when building and by looking at the neighbours of the neighbours during the search. So the closed towns can be skipped. The price is a larger index.</p>
<h3>The language of filters</h3>
<p>Most systems describe filters with a small notation in JSON. The TypeScript program implements three of the usual operators, so that you can see how little is behind it.</p>
{ts('metadata_filter.ts', FILTER_TS, {3: 'A tiny subset of the operators real vector databases accept.', 5: 'A record passes only if every field condition passes.', 16: 'lang in en or ta, and year 2025 or later.'})}
<p>The filter demands that the language is English or Tamil and the year is at least 2025. The first document is English but from 2024, so it fails. The second is from 2026 but in Hindi, so it fails too. Only the third meets both conditions. All conditions must hold at the same time, that is what <code>every</code> stands for.</p>
<h3>Permission is not a wish</h3>
<p>There are two kinds of filters, and you should keep them strictly apart in your mind. &ldquo;Only from this year&rdquo; is a wish about quality. If one goes wrong, the answer is a bit worse. &ldquo;Only documents that this person may read&rdquo; is a protection. If that one goes wrong, someone reads the salary list of their colleagues.</p>
{note('Permission filters are a security control, not a ranking hint. Apply them inside the database query so a document the user may not read can never reach the prompt. The Production part covers this in depth.', 'warn')}
<p>A protective filter belongs in the query to the database, at the same place for all questions. It must never be left to the language model, with an instruction such as &ldquo;please do not mention secret documents&rdquo;. What has once arrived in the text for the model can come out again.</p>
{see('genai', 'ga-retrieve', 'Generative AI: retrieval strategies', 'How filters fit into the wider retrieval step of a RAG system.')}
''', kw=['metadata filtering', 'Pinecone filter', 'namespaces', 'Qdrant', 'filterable HNSW', 'ACORN', 'permissions'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>The question you should always ask</h3>
<p>As a beginner you now know something that many experienced developers learn only from an angry customer: a filter can make results disappear without anyone noticing.</p>
<p>The most valuable habit is a small test. For each filter in your application, ask with the rarest value that occurs, and count the rows. If you ask for 10 and there are at least 10 suitable ones in the table, then 10 must come back. This test takes five minutes, and you can have it run automatically every night.</p>
<p>Later you will measure recall separately for each filter. The average over all questions may be 0.97, while the customers with the rare language have 0.4. They will not be visible in the average, but they will be among those who cancel.</p>
{ladder(
    '<p>Searching then filtering can leave too few answers.</p>',
    '<p>Post and pre filtering, iterative scans, strict and relaxed order.</p>',
    '<p>Partial indexes, partitions, B-tree pre filters, recall with filters measured.</p>',
    '<p>Filter aware graphs (ACORN, filterable HNSW), tenant isolation at scale, permission aware retrieval.</p>')}
{grow('Spot a filter that returns too few rows.', 'Fix it with iterative scans or a partial index.', 'Design filtered search for a multi tenant platform.')}
<h3>Repair the empty page</h3>
<p>In the exercise the index exists, and the category is rare. If you press Check with the given text, you will see too few rows. Add what is missing.</p>
{pglab('Ten rare rows, in order', 'The HNSW index <code>shop_hnsw</code> exists and plain scans are turned off. Turn on <b>strict</b> iterative scans, then return the <b>id</b> of the <b>10</b> rows with category <code>rare</code> nearest to row 1 by L2 distance, nearest first.',
       "SELECT id FROM shop WHERE category = 'rare' ORDER BY embedding <-> (SELECT embedding FROM shop WHERE id = 1) LIMIT 10;",
       """SET hnsw.iterative_scan = strict_order;
SELECT id FROM shop WHERE category = 'rare' ORDER BY embedding <-> (SELECT embedding FROM shop WHERE id = 1) LIMIT 10;""",
       setup_sql=SHOP + 'SET enable_seqscan = off;\n', hint='Put SET hnsw.iterative_scan = strict_order on its own line before the filtered query.')}
<h3>Three languages in your lab</h3>
<p>The lab repeats the experiment with your own documents. Pay special attention to the language with only 5 percent.</p>
{lab('Filters on your lab', 'Add a <code>lang</code> column to your document table with three languages in a 70, 25 and 5 percent mix. Measure how many of 10 rows come back for each language with iterative scans off, strict and relaxed, and time each with <code>\\timing</code>.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>An approximate index does not know your conditions. If you filter only after the search, about ef times the selectivity remains, and with rare values nothing. Iterative scans keep fetching until enough rows fit. If very few rows pass the filter, search among them exactly. Partial indexes suit a few frequent values, and partitions suit tenants. Filters for permissions are a protection and belong in the query.</p>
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
