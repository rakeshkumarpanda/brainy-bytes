# pgvector and vector databases 4.3: scaling vector search. Checked against the pgvector README (Scaling: halfvec and
# binary quantisation for a smaller working set, vertical scaling, replicas, Citus or PgDog for sharding, 32 TB per
# table, partitioning, indexes need not fit in memory but run faster when they do), the PostgreSQL 19 docs (hash
# partitioning, partition wise Merge Append, hot standby read replicas), Subramanya et al. 2019 (DiskANN, NeurIPS: a
# billion vectors on one workstation with 64 GB of RAM and an SSD, over 95 percent 1-recall@1 under 5 ms), the
# pgvectorscale README (Timescale, StreamingDiskANN index, Statistical Binary Quantization, PostgreSQL licence, Rust with
# pgrx), and the Citus docs (distributed tables, shards). SQL below run in PGlite with pgvector 0.8.7.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from rgkit import see, ts, pg, pglab, lab

chapter('rg-scale')
K = Kit()

K.code('capacity', r'''
# Capacity plan: memory for vectors plus HNSW links, for different formats and sizes
def plan(n, dims, bytes_per_num, m=16):
    vectors = n * dims * bytes_per_num
    links = n * 2 * m * 8                      # rough: 2m neighbours on the bottom layer, 8 bytes each
    return (vectors + links) / 2**30

for n in [1_000_000, 10_000_000, 100_000_000]:
    f32, f16 = plan(n, 1024, 4), plan(n, 1024, 2)
    print(f"{n:>11,} vectors x 1,024 dims: float32 {f32:7.1f} GiB, halfvec {f16:7.1f} GiB")
''')

K.code('scatter', r'''
# Scatter and gather: every shard returns its own top k, the coordinator merges them
import heapq, random

random.seed(3)
data = [(i, random.random()) for i in range(30_000)]          # (id, distance to the question)
shards = [[row for row in data if row[0] % 4 == s] for s in range(4)]

def top_k(rows, k):
    return heapq.nsmallest(k, rows, key=lambda r: r[1])

k = 5
partials = [top_k(s, k) for s in shards]                     # in real life these run in parallel
merged = heapq.nsmallest(k, [r for p in partials for r in p], key=lambda r: r[1])
print("merged ids:", [r[0] for r in merged])
print("single index ids:", [r[0] for r in top_k(data, k)])
print("rows scanned per shard:", [len(s) for s in shards])
''', long=True)

K.code('replicas', r'''
# How many read replicas for a target query rate, with headroom
import math

def replicas(qps_target, qps_per_node, headroom=0.7):
    return math.ceil(qps_target / (qps_per_node * headroom))

for target in [200, 1_000, 5_000]:
    print(f"{target:5d} QPS target, 400 QPS per node at 70% load -> {replicas(target, 400)} nodes")
''')

MERGE_TS = '''// Merge sorted top k lists from several shards with a simple k way merge
type Hit = { id: number; d: number };

function mergeTopK(lists: Hit[][], k: number): Hit[] {
  const idx = lists.map(() => 0);
  const out: Hit[] = [];
  while (out.length < k) {
    let best = -1;
    lists.forEach((l, s) => {
      if (idx[s] < l.length && (best < 0 || l[idx[s]].d < lists[best][idx[best]].d)) best = s;
    });
    if (best < 0) break;
    out.push(lists[best][idx[best]++]);
  }
  return out;
}

const shardA = [{ id: 4, d: 0.11 }, { id: 8, d: 0.3 }];
const shardB = [{ id: 1, d: 0.05 }, { id: 9, d: 0.42 }];
const shardC = [{ id: 6, d: 0.2 }, { id: 2, d: 0.25 }];
console.log(mergeTopK([shardA, shardB, shardC], 3));'''

PART = '''-- Split one big table into 4 hash partitions. Each gets its own HNSW index.
CREATE TABLE chunks (id bigint, embedding vector(3)) PARTITION BY HASH (id);
CREATE TABLE chunks_p0 PARTITION OF chunks FOR VALUES WITH (MODULUS 4, REMAINDER 0);
CREATE TABLE chunks_p1 PARTITION OF chunks FOR VALUES WITH (MODULUS 4, REMAINDER 1);
CREATE TABLE chunks_p2 PARTITION OF chunks FOR VALUES WITH (MODULUS 4, REMAINDER 2);
CREATE TABLE chunks_p3 PARTITION OF chunks FOR VALUES WITH (MODULUS 4, REMAINDER 3);
INSERT INTO chunks SELECT i, ARRAY[random(), random(), random()]::vector(3) FROM generate_series(1, 4000) i;
CREATE INDEX ON chunks USING hnsw (embedding vector_l2_ops);

-- Rows per partition
SELECT tableoid::regclass AS partition, count(*) FROM chunks GROUP BY 1 ORDER BY 1;

-- One query, four index scans, merged in distance order: scatter and gather inside one server
SET enable_seqscan = off;
EXPLAIN (COSTS OFF)
SELECT id FROM chunks ORDER BY embedding <-> '[0.5,0.5,0.5]' LIMIT 5;'''

CITUS = '''-- With the Citus extension, the same idea spreads across servers
CREATE EXTENSION citus;
CREATE TABLE chunks (id bigserial, tenant_id bigint, body text, embedding vector(768), PRIMARY KEY (tenant_id, id));
SELECT create_distributed_table('chunks', 'tenant_id');       -- rows are sharded by tenant
CREATE INDEX ON chunks USING hnsw (embedding vector_cosine_ops);  -- created on every shard

-- A query for one tenant goes to one shard only
SELECT id FROM chunks WHERE tenant_id = 42 ORDER BY embedding <=> $1 LIMIT 5;'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'When one machine is not enough', f'''
{talk('A single PostgreSQL server with pgvector handles millions of vectors well. Growth brings three kinds of pressure. More vectors than memory can hold, more questions per second than one machine can answer, and more writes than one index can absorb while staying fast. Each has its own fix. Shrink the data so more fits. Add read replicas for more questions. Split the data into shards or partitions so each piece is smaller. And for truly huge collections, use indexes designed to live on fast disks instead of memory.')}
{wwh('Scaling vector search means growing beyond one node’s memory, query rate or write rate with compression, replicas, partitions, shards and disk based indexes.',
     'Without a plan, latency jumps when the index stops fitting in memory, and one busy tenant slows everyone.',
     'Measure first, shrink vectors, add replicas for reads, partition or shard by tenant or hash, and consider disk based indexes such as DiskANN at very large scale.')}
{viz('rgshard')}
''', kw=['scaling', 'memory', 'replicas', 'sharding', 'partitioning', 'DiskANN'])

K.lesson('up', 'Scale up first: memory and compression', f'''
{talk('The cheapest step is often a bigger machine, because an HNSW index is fastest when it fits in memory. The next is a smaller working set: halfvec halves the vectors, binary quantisation shrinks the index dramatically with a re-rank step, and a shorter Matryoshka vector can cut size again. The program estimates memory for vectors and graph links at different sizes, so you can see when a single server stops being enough.')}
{run('capacity')}
{fx('Rough HNSW memory', 'memory &asymp; n &times; (d &times; bytes per number + 2m &times; 8)', 'A planning estimate only. Measure the real index with pg_relation_size.', key=True)}
{see('rag', 'rg-quant', 'Quantisation', 'halfvec, binary codes and re-ranking, the first tools for a smaller working set.')}
''', kw=['vertical scaling', 'memory planning', 'halfvec', 'binary quantization', 'working set'])

K.lesson('out', 'Scale out: replicas, partitions and shards', f'''
{talk('Read replicas are copies of the database that follow the main server through its write ahead log. Questions can go to any copy, so more copies answer more questions per second, while writes still go to the main server. Partitions split one table into pieces on the same server, each with its own smaller index, and PostgreSQL merges their results in distance order. Shards spread pieces across servers, with tools such as Citus or PgDog for PostgreSQL. The trick for sharding is the key: shard by tenant, and most questions touch one shard only. Shard by a hash of the id, and every question must ask every shard and merge.')}
{pg('Partitions with one index each', PART, {2: 'A hash of the id picks the partition.', 8: 'Creating the index on the parent creates one per partition.', 11: 'About a quarter of the rows in each.', 16: 'Merge Append combines four index scans in distance order.'})}
{show('Citus sharding', CITUS, {2: 'Citus turns PostgreSQL into a distributed database.', 4: 'Shard by tenant so each tenant lives on one shard.', 8: 'One tenant, one shard, one small index.'}, 'sql')}
{run('scatter')}
{ts('merge_topk.ts', MERGE_TS, {4: 'Each shard list is already sorted by distance.', 9: 'Pick the shard whose next hit is closest.', 13: 'Take it and move that shard’s pointer.'})}
''', kw=['read replicas', 'partitioning', 'sharding', 'Citus', 'PgDog', 'scatter gather', 'Merge Append', 'shard key'])

K.lesson('disk', 'Indexes that live on disk', f'''
{talk('HNSW wants its graph in memory. In 2019 Microsoft researchers published DiskANN, a graph index built for solid state drives. It kept compressed vectors in memory for steering and the full graph and vectors on the SSD, and their paper searched a billion vectors on one workstation with 64 gigabytes of memory, finding the true nearest neighbour over 95 percent of the time in under five milliseconds. Several systems now offer DiskANN style indexes. For PostgreSQL, the pgvectorscale extension from Timescale adds a StreamingDiskANN index and statistical binary quantisation on top of pgvector.')}
{versus('Memory graph or disk graph', ['', 'HNSW in memory', 'DiskANN style on SSD'], [
    ['Speed', 'Fastest when it fits in RAM', 'A few disk reads per query, still milliseconds'],
    ['Cost', 'RAM is expensive at billions of vectors', 'SSD is far cheaper per gigabyte'],
    ['Updates', 'Inserts are easy', 'Streaming variants handle inserts, deletes need care'],
    ['Where', 'pgvector, most vector databases', 'pgvectorscale, Milvus, several cloud services']],
    'Move to disk based indexes when RAM cost, not query speed, becomes the limit.')}
{note('Do not shard or move to disk indexes too early. Every step adds moving parts. Measure the real bottleneck first.', 'warn')}
''', kw=['DiskANN', 'SSD', 'pgvectorscale', 'StreamingDiskANN', 'billion scale', 'Vamana'])

K.lesson('plan', 'A scaling plan', f'''
{talk('Put the steps in order and only take the next one when measurements say so. Start with one server and HNSW. Shrink vectors with halfvec when memory gets tight. Add read replicas when queries per second climb. Partition by tenant or time when tables get huge. Shard across servers when one server cannot hold the data or the writes. Consider disk based indexes when memory cost dominates. At every step keep measuring recall and p95 latency, because each step can quietly change both.')}
{run('replicas')}
{steps('Scale step by step', [
    'One server, HNSW, recall and p95 dashboards.',
    'Bigger memory, halfvec, binary index with re-rank.',
    'Read replicas behind a pool for more queries per second.',
    'Partitions by tenant or time for smaller indexes.',
    'Shards across servers (Citus, PgDog, or a distributed vector database).',
    'Disk based indexes when RAM cost dominates.'])}
''', kw=['scaling plan', 'capacity planning', 'headroom', 'replicas count', 'roadmap'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Beginners know big data needs more machines. Intermediate learners know replicas help reads and partitions shrink indexes. Professionals plan capacity and pick shard keys. Experts run billion scale systems with disk based indexes and multi region replicas.')}
{ladder(
    '<p>Too many vectors for one machine means splitting the work.</p>',
    '<p>Replicas for reads, partitions for smaller indexes, compression first.</p>',
    '<p>Capacity math, shard keys, scatter and gather, Citus or PgDog.</p>',
    '<p>DiskANN style indexes, multi region, billion scale operations.</p>')}
{grow('Explain replicas and shards.', 'Partition a pgvector table.', 'Plan a billion vector platform.')}
{pglab('Search one partition', 'The partitioned <code>chunks</code> table from lesson 3 exists. Return the <b>id</b> of the <b>3</b> rows nearest to <code>[0.2,0.8,0.5]</code> by L2 distance, searching only the partition <code>chunks_p2</code>, nearest first.',
       "SELECT id FROM chunks ORDER BY embedding <-> '[0.2,0.8,0.5]' LIMIT 3;",
       "SELECT id FROM chunks_p2 ORDER BY embedding <-> '[0.2,0.8,0.5]' LIMIT 3;",
       setup_sql="SELECT setseed(0.3);\n" + PART.split('-- Rows per partition')[0].split('\n', 1)[1], hint='Query the partition table chunks_p2 directly.')}
{lab('Partition your lab table', 'Convert your chunks table into 4 hash partitions, load 400,000 vectors, and compare index build time, index size and p95 latency with the single table version.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Pressures</b>: data beyond RAM, queries beyond one node, writes beyond one index.',
    '<b>Scale up first</b>: more RAM, halfvec, binary index with re-rank.',
    '<b>Scale out</b>: replicas for reads, partitions and shards for size, shard by tenant when you can.',
    '<b>Scatter and gather</b>: every shard returns its top k, merge to the final top k.',
    '<b>Disk indexes</b>: DiskANN style for billions when RAM cost dominates.'],
    'Hybrid search and ranking 1.1: sparse vectors and learned keywords.')}
{files('Two tasks: merge top k lists from shards, and estimate HNSW memory.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Read replicas mainly help with', ['Writes', 'More questions per second', 'Smaller vectors', 'Better recall'], 1, 'Reads.', 'Writes still go to the main server.')
K.quiz('e', 'Sharding means', ['Compressing vectors', 'Splitting data across several servers', 'Deleting old data', 'Encrypting data'], 1, 'Pieces on servers.', 'Citus, PgDog, distributed databases.')
K.quiz('e', 'The cheapest first step when an index no longer fits in RAM?', ['Shard immediately', 'More RAM or a smaller working set like halfvec', 'Drop the index', 'Add replicas'], 1, 'Scale up first.', 'Fewer moving parts.')
K.quiz('m', 'With hash sharding by id, a question must', ['Go to one shard', 'Go to every shard and merge the results', 'Wait', 'Be rewritten'], 1, 'No locality.', 'Scatter and gather.')
K.quiz('m', 'Sharding by tenant helps because', ['Hashes are slow', 'Most questions touch one tenant, so one shard', 'It saves disk', 'It improves embeddings'], 1, 'Locality.', 'One small index per question.')
K.quiz('m', 'The plan shows Merge Append over four index scans. It means', ['An error', 'Each partition’s index is scanned and results merged in distance order', 'A full scan', 'A join'], 1, 'Partitions.', 'Scatter and gather in one server.')
K.quiz('m', 'DiskANN keeps the full graph and vectors', ['In RAM', 'On SSD, with compressed vectors in RAM', 'In the cloud only', 'In the browser'], 1, 'Disk based.', 'NeurIPS 2019.')
K.quiz('h', 'pgvectorscale adds', ['A new SQL language', 'A StreamingDiskANN index and statistical binary quantisation', 'Sharding', 'Embeddings'], 1, 'From Timescale.', 'On top of pgvector.')
K.quiz('h', 'Merging top 5 from 4 shards, how many candidates does the coordinator sort?', ['5', '20', '4', 'All rows'], 1, '4 &times; 5.', 'Then keep 5.')
K.quiz('h', 'Why can sharding lower recall with approximate indexes?', ['It cannot', 'Each shard’s approximate search may miss rows, and errors add up across shards', 'Networks lose packets', 'Hashes collide'], 1, 'Per shard misses.', 'Measure recall end to end.')
K.quiz('x', 'Interview: p95 doubled after data grew 3 times. Steps?', ['Shard now', 'Check if the index still fits in RAM, measure buffer hits, try halfvec or binary with re-rank, add RAM, then replicas or partitions if load or size still demands', 'Lower k', 'Restart'], 1, 'Measure then act.', 'Smallest change first.')

K.calc('e', '4 shards, top 5 each. Candidates to merge?', '20', 'Multiply.', ['4 shards.', '5 each.', eq('20')], check=20)
K.calc('e', '1,000 QPS target, 400 QPS per node. Nodes without headroom (round up)?', '3', 'Divide, round up.', ['1,000 / 400 = 2.5.', 'Round up.', eq('3 nodes')], check=3)
K.calc('m', 'Same with 70 percent headroom (400 &times; 0.7 per node)?', '4', '1,000 / 280.', ['280 QPS per node.', '1,000 / 280 = 3.57.', eq('4 nodes')], check=4)
K.calc('m', '10M vectors &times; 1,024 floats: GiB for vectors only? 1 decimal.', '38.1', 'n &times; d &times; 4.', ['40,960,000,000 bytes.', '/ 2<sup>30</sup>.', eq('38.1 GiB')], check=round(10_000_000 * 4096 / 2**30, 1), tol=0.05)
K.calc('h', 'Add links: 10M &times; 32 &times; 8 bytes. Total GiB with vectors? 1 decimal.', '40.5', 'Add the two.', ['Links 2,560,000,000 bytes = 2.4 GiB.', 'Vectors 38.1 GiB.', eq('40.5 GiB')], check=round((10_000_000 * 4096 + 10_000_000 * 256) / 2**30, 1), tol=0.05)
K.calc('h', 'Same with halfvec: GiB? 1 decimal.', '21.5', 'n &times; d &times; 2 plus links.', ['Vectors 20,480,000,000 bytes.', 'Links 2,560,000,000 bytes.', eq('23,040,000,000 / 2<sup>30</sup> = 21.5 GiB')], check=round((10_000_000 * 2048 + 10_000_000 * 256) / 2**30, 1), tol=0.05)

K.assign('mergek', 'e', 'Merge shard results',
         '<p>Write <code>merge(lists, k)</code>. Each list holds (id, distance) pairs. Return the ids of the k pairs with the smallest distance across all lists, ties by id.</p>',
         '''
def merge(lists, k):
    # your code here
    pass
''', [('merge([[(4, 0.11), (8, 0.3)], [(1, 0.05), (9, 0.42)], [(6, 0.2)]], 3)', [1, 4, 6]), ('merge([[], [(2, 0.5)]], 5)', [2])],
         '''
def merge(lists, k):
    allhits = [h for l in lists for h in l]
    return [i for i, d in sorted(allhits, key=lambda h: (h[1], h[0]))[:k]]
''', 'Flatten, sort by (distance, id), take k.', '<p>The coordinator step of every sharded search.</p>')
K.assign('hnswmem', 'm', 'Estimate HNSW memory',
         '<p>Write <code>hnsw_gib(n, dims, bytes_per_num, m=16)</code> returning (n &times; dims &times; bytes_per_num + n &times; 2 &times; m &times; 8) / 2**30, rounded to 1 decimal.</p>',
         '''
def hnsw_gib(n, dims, bytes_per_num, m=16):
    # your code here
    pass
''', [('hnsw_gib(10_000_000, 1024, 4)', 40.5), ('hnsw_gib(10_000_000, 1024, 2)', 21.5), ('hnsw_gib(1_000_000, 384, 4, 8)', 1.5)],
         '''
def hnsw_gib(n, dims, bytes_per_num, m=16):
    return round((n * dims * bytes_per_num + n * 2 * m * 8) / 2**30, 1)
''', 'Two terms: vectors and links.', '<p>A planning number. Always confirm with pg_relation_size.</p>')

K.must('Pressures', 'Data beyond RAM, query rate beyond one node, writes beyond one index. Measure which one first.')
K.must('Up', 'More RAM, halfvec, binary quantised index with re-rank, shorter Matryoshka vectors.')
K.must('Out', 'Read replicas for queries per second. Partitions and shards for size. Shard by tenant for locality.')
K.must('Merge', 'Hash shards: scatter to all, each returns top k, coordinator keeps the best k. Recall must be measured end to end.')
K.must('Disk', 'DiskANN (2019): a billion vectors on one machine with an SSD. pgvectorscale brings StreamingDiskANN to PostgreSQL.')

T = K.topic(
    slug='rg-scale', topic='rg-scale', step=(2, 'Vector databases', 'rg-p2', 'Pinecone, the wider vector database landscape, and scaling vector search.', 'pgvector and vector databases'),
    title='Scaling vector search', short='Scaling', badge='2.3', minutes=50,
    lead='What to do when one server is not enough: scale up and shrink vectors first, then read replicas, partitions and shards with scatter and gather, and disk based indexes such as DiskANN, with a live partitioned pgvector table and capacity maths.',
    desc='scaling vector search, read replicas, partitioning, sharding, Citus, PgDog, scatter gather, Merge Append, DiskANN, pgvectorscale, StreamingDiskANN, capacity planning, HNSW memory',
    summary='Scale up, replicas, partitions, shards, scatter and gather, disk based indexes and a step by step plan.',
    keywords=['scaling', 'sharding', 'replicas', 'DiskANN', 'partitioning'],
    recap='<p>Measure the bottleneck, take the smallest step that fixes it, and keep measuring recall and latency.</p>',
    added='2026-12-07')
