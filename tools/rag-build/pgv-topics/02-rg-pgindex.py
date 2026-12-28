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
<h3>The first day at a new school</h3>
<p>On the first day thirty children come into an empty classroom one after another. The teacher does not assign the seats. Each child looks around, talks to those who are already there, and sits down beside the ones who are most similar to them. One likes dinosaurs, another football.</p>
<p>A child in a hurry talks to two others and sits down. Perhaps the best friend would have been in the back row, but they did not get that far. A child who takes their time talks to twenty others and ends up in exactly the right place. If all of them take their time, the seating is excellent in the end, but the morning is over.</p>
<p>In the same way an HNSW index is built. Each row of the table is a child. How many others it looks at before it sits down is called ef_construction. How many friends it holds on to is called m.</p>
<h3>Why the building deserves its own chapter</h3>
<p>You know from the chapter on HNSW how a search works. Building seems to be only the preparation. In practice this is where most of the trouble happens. The build takes three hours in place of ten minutes, because a setting was forgotten. The table is locked in the meantime, and the shop cannot save any orders. The index is finished at last, and the query does not use it, because a sign in the SQL is different. All of this can be avoided if you know what goes on.</p>
{wwh('A pgvector index (HNSW or IVFFlat) is built with CREATE INDEX ... USING hnsw (column opclass) and used by queries that ORDER BY the matching distance operator with a LIMIT.',
     'It turns a full scan into a search that touches a small part of the data, which is what makes millions of vectors fast.',
     'Choose the operator class, set m and ef_construction (defaults 16 and 64), give the build memory and workers, then tune hnsw.ef_search per query.')}
<h3>Watch the children come in</h3>
<p>The animation builds an index out of 26 rows. Each row searches with its list of 4, looks for its nearest neighbours and connects with 3 of them. The text says each time how many of the connections really lead to the nearest rows.</p>
{viz('rgbuild')}
<p>Follow the number of distance checks. Row 2 needed only 1, row 11 needed 10, and row 26 needed 16. The more rows are already there, the more work a new one causes, but it does not grow as fast as the number of rows. Row 26 did not have to look at all 25 others.</p>
<p>Row 21 is interesting. Only 2 of its 3 connections lead to its true nearest neighbours. It overlooked one, because its search was too short. At the end 99 percent of the connections are right, after 240 checks in total. If every row had looked at every earlier row, it would have been 325.</p>
<p>Now set ef_construction to the smallest value and build again. The number of checks falls, and so does the share of good connections. These bad connections stay in the index for ever. No later setting can repair them, except building again.</p>
''', kw=['CREATE INDEX', 'HNSW build', 'ef_construction', 'm', 'operator class', 'index'])

K.lesson('build', 'Build it right', f'''
<h3>Good roads cost time once</h3>
<p>When a road is being built, you can lay it properly or quickly. The driver notices the difference for the next thirty years. With an index it is similar: you build it once and search in it a million times. So a few extra minutes when building are usually well spent.</p>
<p>The program builds the same small graph with three different values of ef_construction and then measures the recall, each time with the same length of the search list.</p>
{run('efc')}
<p>With 2 the build needs 9,726 checks, and the search later finds only 39 percent. With 8 it needs more than twice as many checks, and the recall doubles to 78 percent. With 32 there are 46,022 checks and 88 percent. The search itself did exactly the same amount of work each time. Only the roads were better.</p>
<p>Note also that the last step from 8 to 32 cost the most and brought the least. There is a limit to what better building achieves. The default value in pgvector is 64, and for most projects this is a good place. If the recall is too low even with a long search list, try 128 or 200.</p>
<h3>Memory decides between minutes and hours</h3>
<p>While the graph is being built, PostgreSQL jumps back and forth between its points. If the whole graph fits into the working memory, this is fast. If it does not fit, then it has to be read from the disk and written back again and again. The difference is not 20 percent. It can be a factor of ten or more.</p>
<p>How much memory the building may use is said by the setting <code>maintenance_work_mem</code>. It is often only 64 megabytes. For a million vectors with 768 numbers, the graph needs about 3 to 4 gigabytes. If you leave the setting as it is, pgvector prints a notice at some point saying that the graph no longer fits into the memory. Do not ignore this message. It means: from here on it will be slow.</p>
<p>Set the value only for your own connection and only for the building. If you enter 8 gigabytes there for the whole server and five maintenance jobs run at the same time, then 40 gigabytes are gone, and the operating system begins to end processes.</p>
<h3>Several hands</h3>
<p>PostgreSQL can build with several processor cores at the same time. By default it uses two helpers besides the main process. On a machine with 16 cores you can raise <code>max_parallel_maintenance_workers</code> to 7 and will be finished in perhaps a third of the time. The searches of your users need cores too, so do not take all of them.</p>
{table(['Setting', 'Default', 'Effect'], [
    ['m', '16', 'Links per row. Higher: better recall, bigger index, slower build'],
    ['ef_construction', '64', 'Candidates while inserting. Higher: better graph, slower build'],
    ['maintenance_work_mem', 'Server setting', 'Build is much faster when the graph fits'],
    ['max_parallel_maintenance_workers', '2', 'More workers, faster builds (plus the leader)'],
    ['hnsw.ef_search', '40', 'Query time candidates. Higher: better recall, slower queries']])}
<h3>First fill, then build</h3>
<p>It is faster to first load all rows and then create the index than the other way round. When building in one go, PostgreSQL holds the graph in the memory and writes it at the end. When inserting row by row, it has to read and write pages on the disk for each new row. With an existing table this order is given. When you fill a new one, you have the choice, and you should use it.</p>
{note('Do not set maintenance_work_mem so high that it exhausts the memory of the server. The pgvector guide also suggests keeping m and ef_construction at their defaults unless recall is low.', 'warn')}
<h3>Why a page of eight kilobytes decides about your bill</h3>
<p>There is a detail that surprises even experienced people when they see the size of their index for the first time. PostgreSQL stores everything in pages of 8 kilobytes. A vector in an index must fit completely into one page. It may not be split over two.</p>
<p>Think of parking spaces that are all six metres long. Two small cars of three metres fit into one space. If each car is only ten centimetres longer, just one fits, and half of the space stays empty. You pay for the whole space either way.</p>
<p>We measured this with pgvector 0.8.7 and 1,000 random rows for each case. With 384 dimensions the HNSW index needed about 2,056 bytes per row. With 768 dimensions it needed 4,104 bytes. That is twice as much, as you would expect. With 1,024 dimensions, however, it needed 8,200 bytes per row, and with 1,536 dimensions also 8,200. A vector with 1,024 numbers is 4,096 bytes long, and with its small header two of them just no longer fit into one page. So half of each page remains empty.</p>
<p>Now take a million rows. With 768 dimensions the index has about 4.1 gigabytes, with 1,024 dimensions about 8.2. The vectors became a third longer, and the index became twice as large. If you may choose the number of dimensions, as with Matryoshka models, this is a good reason to try 768.</p>
<p>The other way out is <code>halfvec</code>. The same 1,024 dimensions then needed 2,744 bytes per row, a third of the original. With 1,536 dimensions it was 4,104 bytes, half. This is why halfvec helps so much in pgvector, even more than the plain halving would suggest.</p>
<p>You can do this calculation before you build anything. Take the number of dimensions times 4, or times 2 for halfvec, and add about 250 bytes for the connections of the row. Ask how many times the result fits into about 8,100 bytes, and count only whole rows. With 384 dimensions it is 1,786 bytes, so 4 rows per page. With 768 it is 3,322 bytes, so 2 rows. Then divide the number of rows in your table by this. The result is the number of pages, and multiplied by 8,192 it is roughly the size of your index.</p>
''', kw=['maintenance_work_mem', 'parallel workers', 'build time', 'm', 'ef_construction', 'load then index'])

K.lesson('used', 'Will my query use the index', f'''
<h3>The index is there and nobody uses it</h3>
<p>A library has just bought an expensive catalogue, sorted by author. A visitor comes and asks for all books with a blue cover. The librarian leaves the catalogue closed and walks along the shelves. The catalogue is not bad. It just does not fit the question.</p>
<p>PostgreSQL behaves in the same way. For each query it considers which ways there are and what each will cost. If the question does not exactly fit the index, it reads the whole table. You receive the right answer, and therefore you do not notice at first. You only wonder why it takes two seconds.</p>
<h3>The three conditions</h3>
<p>A vector index is used only if all three things are true. First: the query sorts with ORDER BY by a distance, using one of the special operators. Second: it sorts in ascending order, so the smallest distance first. Third: there is a LIMIT.</p>
<p>In addition the operator has to match the index. An index is built for one particular distance. The operator class tells which one: <code>vector_cosine_ops</code> belongs to <code>&lt;=&gt;</code>, <code>vector_l2_ops</code> belongs to <code>&lt;-&gt;</code>, and <code>vector_ip_ops</code> belongs to <code>&lt;#&gt;</code>. An index for cosine cannot answer a question about Euclidean distance, because the neighbours are different ones.</p>
{pg('Build an index and read the plans', BUILD, {2: 'Memory for the build.', 5: 'vector_cosine_ops serves the &lt;=&gt; operator.', 8: 'Like the pgvector guide, discourage plain scans to see the index plan.', 10: 'Index Scan using items_hnsw: good.', 14: 'Sort on an expression: no index.', 18: 'Wrong operator for this index: no index.'}, setup_sql=ITEMS)}
<p>Look at the three plans one after another. In the first one you read &ldquo;Index Scan using items_hnsw&rdquo;. That is how it should be.</p>
<p>In the second somebody wanted to show the similarity in place of the distance and wrote <code>ORDER BY 1 - (distance) DESC</code>. For a person this is the same order. The smallest distance is the greatest similarity. PostgreSQL does not think that way. It sees an expression that it does not know from the index, reads all rows and sorts them. &ldquo;Seq Scan on items&rdquo; and &ldquo;Sort&rdquo; are the signs for this.</p>
<p>If you want to display the similarity, then sort by the distance and calculate the similarity in the SELECT part: <code>SELECT id, 1 - (embedding &lt;=&gt; $1) AS similarity ... ORDER BY embedding &lt;=&gt; $1 LIMIT 5</code>. This way the index works, and you still get the number you want.</p>
<p>In the third plan the operator is <code>&lt;-&gt;</code>, but the index was made for <code>&lt;=&gt;</code>. Again everything is read. This happens when somebody changes the operator in the program and does not know about the index.</p>
{run('choose')}
<p>The program prints the matching pairs. You can keep this list beside your keyboard. Most of these errors come from pairs that do not match.</p>
<h3>When PostgreSQL is right not to use it</h3>
<p>With 2,000 rows a full reading takes a millisecond or two. PostgreSQL estimates that this is cheaper and leaves the index alone. That is not an error. It is only confusing when you want to test the index with a small table. For this there is <code>SET enable_seqscan = off</code>, as in the example. In a real application you should not set it, since it takes a decision away from the database that it usually makes better than we do.</p>
<p>The habit that helps against all of this is simple: write EXPLAIN in front of every new query and look for the name of the index. It takes ten seconds.</p>
<h3>A Monday morning with a slow search</h3>
<p>Let us go through a complete case. A colleague reports that the search has taken two seconds since the weekend, and before that it was always fast. Nobody has changed anything, they say.</p>
<p>The first step is to look and not to guess. You write <code>EXPLAIN (ANALYZE, BUFFERS)</code> in front of the query. ANALYZE really runs it and measures the time. BUFFERS shows how many pages were touched, and where they came from.</p>
<p>In the plan you find the name of the index. So the index is used, and the most frequent reason is ruled out. Then you see a line such as &ldquo;Buffers: shared hit=310 read=2,870&rdquo;. The word hit means that the page was already in the memory. The word read means that it had to be fetched from the disk. In this case nine out of ten pages came from the disk. A search in HNSW jumps back and forth, and each jump to a page on the disk costs time.</p>
<p>The second question is why. You ask for the size of the index with <code>pg_relation_size</code> and get 9 gigabytes. The server has 8 gigabytes of memory in total. On Friday somebody had imported a new collection of documents, &ldquo;only a few old manuals&rdquo;. With this the index grew beyond the memory, and the search became slow all at once and not little by little. That is typical. As long as everything fits, you notice nothing. As soon as it no longer fits, the time rises sharply.</p>
<p>Now there are three ways. You can take a larger machine. You can build the index with halfvec and so reduce it to half or less. Or you can ask whether the old manuals are needed at all. In this story the third way was the right one, since nobody had ever asked about them.</p>
<p>What can be learned from it is the order. First the plan: is the index used. Then the buffers: does it fit into the memory. Then the number of rows: is a filter throwing away too much. These three looks take five minutes and explain nearly every slow vector search.</p>
''', kw=['EXPLAIN', 'index not used', 'ORDER BY', 'operator class', 'enable_seqscan', 'planner'])

K.lesson('run', 'Running indexes day to day', f'''
<h3>One question that needs more care</h3>
<p>Most questions in your application are fine with the default setting. But there is one page for lawyers, on which nothing may be overlooked. For this page ef_search should be 200, and for all others 40.</p>
<p>You could write <code>SET hnsw.ef_search = 200</code>. But that applies to the entire connection until it is closed. In most applications connections are not closed. They are kept in a pool and handed to the next request. The next user, who only wants to search quickly for shoes, then unknowingly gets the slow setting. Such errors are nasty, because they depend on who came before.</p>
<p>The solution is <code>SET LOCAL</code>. It applies only up to the end of the current transaction. After that everything is as before.</p>
{pg('SET LOCAL, deletes, reindex and empty tables', LOCAL, {3: 'Only inside this transaction.', 8: 'Default 40 again after COMMIT.', 11: 'Half the rows deleted: dead entries in the index.', 12: 'Rebuild, then VACUUM, which is faster.', 18: 'HNSW on an empty table is fine.'}, setup_sql=ITEMS + 'CREATE INDEX items_hnsw ON items USING hnsw (embedding vector_cosine_ops);\n')}
<p>In the output you can see it: inside the transaction ef_search is 100, and after COMMIT it is 40 again. From a program it looks like this.</p>
{ts('set_local.ts', TX_TS, {3: 'Validate before building SQL text.', 6: 'SET LOCAL lasts until COMMIT.', 7: 'The vector itself goes in as a parameter, never pasted into the SQL.'})}
<p>The function first checks the number, because it is inserted into the SQL text. SET does not accept parameters with $1, so the check is the only protection. The vector itself is passed as a parameter, as it should be.</p>
<h3>What remains after deleting</h3>
<p>When you delete a row, PostgreSQL does not remove it at once. It marks it as dead. Other transactions may still be reading it. The clean-up comes later and is called VACUUM. Normally this happens automatically in the background.</p>
<p>With an HNSW index the clean-up is hard work. Each dead entry may have connections to dozens of others, and these connections have to be repaired so that no holes appear in the road network. If you have deleted half of a large table, this can take very long.</p>
<p>In such a case it is faster to build the index anew and to vacuum afterwards. The new index contains only living rows, so there is nothing left to repair in it. The example does exactly that: it deletes 2,500 of 5,000 rows, runs REINDEX and then VACUUM. On a server in use, write <code>REINDEX INDEX CONCURRENTLY</code>, so that the others can go on working.</p>
<p>An update is by the way also a deletion. PostgreSQL writes a new version of the row and marks the old one as dead. So if you replace all embeddings with those of a new model, half of the table is dead afterwards, and the index contains both. A new column or a new table with its own index is cleaner.</p>
<h3>Starting empty</h3>
<p>The last two statements create an index on an empty table. With HNSW this is allowed, because there is nothing to train. Every new row simply looks for its place. For a new application this is convenient: the index is part of the first setup, and nobody has to remember to create it later. With IVFFlat you should wait until the data is there, because its centroids have to be calculated from the data.</p>
''', kw=['SET LOCAL', 'hnsw.ef_search', 'VACUUM', 'REINDEX', 'dead tuples', 'empty table'])

K.lesson('prod', 'Building indexes in production', f'''
<h3>Repairing the bridge while the cars are driving</h3>
<p>If a bridge is renewed, you can close the road for three months. That is the quickest way for the workers. Or you can leave one lane open all the time. That takes longer, but the people get to work.</p>
<p>A normal CREATE INDEX closes the road. Reading is still possible, but no one can insert, change or delete a row until it is done. With a large table this can take an hour, and in this hour every order in your shop hangs.</p>
<p><code>CREATE INDEX CONCURRENTLY</code> leaves the lane open. PostgreSQL goes through the table twice, so that it also catches the changes that were made in the meantime. It takes longer, but nobody notices anything. For a table in use this is always the right choice.</p>
{show('Production index build', PROD, {2: 'Memory for the graph, within what the server can spare.', 3: 'Seven workers plus the leader. max_parallel_workers may need raising too.', 4: 'CONCURRENTLY: writes continue during the build.', 7: 'For HNSW the phases are initializing and loading tuples.', 10: 'Find indexes left invalid by a failed build.'}, 'sql')}
<h3>Look at how far it is</h3>
<p>A build that says nothing for two hours makes people nervous. In a second connection you can ask how far it has got. The view <code>pg_stat_progress_create_index</code> shows the phase and the number of blocks that are done. From two such readings you can estimate the remaining time.</p>
{run('progress')}
<p>After 60 seconds, 1,800 of 9,000 blocks were done, 20 percent. The program calculates 1,800 ÷ 60 = 30 blocks per second, and for the remaining 7,200 blocks that makes 240 seconds. After 120 seconds the estimate is 172. Be careful with such estimates for HNSW. As long as the graph fits into the memory, the speed stays roughly constant. From the moment it no longer fits, everything becomes much slower, and the estimate is no longer true.</p>
<h3>When it breaks off</h3>
<p>If a concurrent build is interrupted, for example because the disk is full or somebody closed the connection, an invalid index stays behind. It is of no use for searching, but it is updated with every insert and costs time and space. PostgreSQL does not remove it by itself. The query in the example finds such leftovers. Delete them and start again.</p>
{steps('A safe index change', [
    'Check free memory and disk. An index can be larger than the table.',
    'Run CREATE INDEX CONCURRENTLY with suitable memory and workers.',
    'Watch pg_stat_progress_create_index from another session.',
    'Check for invalid indexes. Drop and retry if the build failed.',
    'Run EXPLAIN on real queries and measure recall before switching traffic.'])}
<p>The last step in the list is the one that is most often left out. An index that has been built is not yet a good index. Compare the results of twenty real questions with the exact search before you let users at it.</p>
<p>If you already have an old index and build a new one with other settings, both can exist side by side. PostgreSQL chooses one of them. Build the new one, check it, and only then delete the old one. In this way there is no moment without an index.</p>
<p>A wrong belief to finish with: more indexes do not make everything faster. Each index has to be updated with each insert, and an HNSW index is especially expensive in this respect. An index that no query uses only costs. In the view <code>pg_stat_user_indexes</code> you can see how often each one was used. If there is a 0 after four weeks, ask yourself whether you need it.</p>
''', kw=['CREATE INDEX CONCURRENTLY', 'pg_stat_progress_create_index', 'invalid index', 'production', 'locks', 'parallel build'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From the default to a plan</h3>
<p>The beginner writes one line and has an index. That is really enough for the first hundred thousand rows. Then questions come up one after another, and always in the same order. Why is my index not used. Why does the building take so long. Why does the search become slower after a big deletion. You now have the answers.</p>
<p>A professional writes down before the build how large the index will be, how long it will take and what to do if it goes wrong. An expert has practised this plan on a copy before it is needed. The rebuilding of an index at three in the morning is a bad time for a first attempt.</p>
{ladder(
    '<p>CREATE INDEX ... USING hnsw with the defaults.</p>',
    '<p>Operator classes, EXPLAIN, ORDER BY with LIMIT, ef_search.</p>',
    '<p>maintenance_work_mem, parallel workers, SET LOCAL, REINDEX and VACUUM.</p>',
    '<p>Concurrent builds, invalid index recovery, capacity planning, recall regression checks.</p>')}
{grow('Create a working vector index.', 'Make every query use it.', 'Run index changes safely on a busy database.')}
<h3>Find the matching pair</h3>
<p>In the exercise the given text creates an index for the wrong distance and uses the wrong operator. Two places have to be changed, and they must fit together. Remember that <code>&lt;#&gt;</code> returns the negative inner product, so that the best result has the smallest number and comes first.</p>
{pglab('Index for inner product', 'Create an HNSW index named <code>items_ip</code> for <b>inner product</b> on <code>items.embedding</code>, then return the <b>id</b> of the <b>5</b> rows with the largest inner product with row 1 using the matching operator, best first.',
       "CREATE INDEX items_ip ON items USING hnsw (embedding vector_l2_ops);\nSELECT id FROM items ORDER BY embedding <-> (SELECT embedding FROM items WHERE id = 1) LIMIT 5;",
       """CREATE INDEX items_ip ON items USING hnsw (embedding vector_ip_ops);
SELECT id FROM items ORDER BY embedding <#> (SELECT embedding FROM items WHERE id = 1) LIMIT 5;""", setup_sql=ITEMS, hint='vector_ip_ops and the &lt;#&gt; operator, which returns the negative inner product so ascending order is best first.')}
<h3>Feel the difference in memory</h3>
<p>You only believe how important maintenance_work_mem is when you have experienced it yourself. In the lab you build the same index twice, once with little memory and once with a lot. Watch for the notice.</p>
{lab('Time a build', 'On your lab load 200,000 vectors of 768 numbers. Build HNSW with maintenance_work_mem at 64MB and again at 2GB, and with 2 and then 6 parallel workers. Record the times and any notice, and watch pg_stat_progress_create_index while it runs.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Building an HNSW index means that each row looks for its neighbours. More care when building gives better roads for ever. Enough memory and several workers decide between minutes and hours. A query uses the index only with ORDER BY, the matching operator in ascending order and LIMIT, and EXPLAIN shows it. SET LOCAL changes a setting for one transaction only. In operation, build with CONCURRENTLY and check before you switch over.</p>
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
    title='Building and running pgvector indexes', short='pgvector indexes', badge='1.2', minutes=55,
    lead='How an HNSW index is built row by row, which settings make builds fast, why a query sometimes ignores the index, and how to tune, maintain and build indexes safely in production, with real plans from PostgreSQL 19.',
    desc='pgvector index, CREATE INDEX hnsw, operator class, vector_cosine_ops, m, ef_construction, maintenance_work_mem, max_parallel_maintenance_workers, EXPLAIN, index not used, SET LOCAL, hnsw.ef_search, REINDEX, VACUUM, CREATE INDEX CONCURRENTLY, pg_stat_progress_create_index',
    summary='HNSW builds, build settings, when queries use the index, SET LOCAL tuning, maintenance and concurrent builds.',
    keywords=['pgvector index', 'HNSW', 'EXPLAIN', 'CONCURRENTLY', 'ef_search'],
    recap='<p>Build after loading, match the operator, tune per query and change indexes without blocking writes.</p>',
    added='2026-12-07')
