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
<h3>The bakery that became too small</h3>
<p>A baker has a small shop. In the first year they manage everything alone. Then more people come, and one morning the queue stands out into the street.</p>
<p>What should they do? It depends on what is actually too small. If the bread no longer fits on the shelves, they need larger shelves or smaller loaves. If there is enough bread but only one person is selling, they need a second person at the counter. If the oven cannot keep up, they need a second oven. Whoever buys an oven when a salesperson is missing has spent a lot of money and still has the queue.</p>
<p>With a vector database there are also three different ways in which it can become too small.</p>
<p>The first: the vectors no longer fit into the memory. You notice it because the search, which always took 5 milliseconds, suddenly takes 200. The second: too many questions arrive at the same time. A single question is fast, but at noon everyone has to wait. The third: too much is written. New documents arrive so fast that inserting them into the index holds up everything else.</p>
<p>Each of these has its own remedy, and none of them helps against the other two. That is the most important sentence of this chapter. So always find out first which of the three you have.</p>
{wwh('Scaling vector search means growing beyond one node’s memory, query rate or write rate with compression, replicas, partitions, shards and disk based indexes.',
     'Without a plan, latency jumps when the index stops fitting in memory, and one busy tenant slows everyone.',
     'Measure first, shrink vectors, add replicas for reads, partition or shard by tenant or hash, and consider disk based indexes such as DiskANN at very large scale.')}
<h3>Many small searches make one large one</h3>
<p>The best-known remedy is to distribute the data over several machines. Each machine then holds one part. Such a part is called a shard. But how can you find the nearest neighbours if they are lying around on different machines. The animation shows it with 48 vectors on 3 machines.</p>
{viz('rgshard')}
<p>The question goes to all three. Each one searches through its 16 vectors and reports its three best. Nobody knows at this point who has the overall winner. Then one machine, the coordinator, takes the three short lists and picks out the three best of these nine. The result is 25, 27 and 45, the same as with one large index.</p>
<p>Why does each machine have to send three and not only one? Because it is possible that all three winners are on the same machine. In our run 25 comes from the first machine and 27 and 45 come from the third. If each had sent only its best, 45 would be missing. So for the k best results each shard has to deliver its k best. This procedure is called scatter and gather: distribute the question and collect the answers.</p>
<p>It also has a dark side. The answer is ready only when the slowest machine has answered. With three machines this is hardly noticeable. With a hundred there is nearly always one that is busy with something else at that moment, and then everybody waits for it.</p>
''', kw=['scaling', 'memory', 'replicas', 'sharding', 'partitioning', 'DiskANN'])

K.lesson('up', 'Scale up first: memory and compression', f'''
<h3>The larger machine is not a disgrace</h3>
<p>Among engineers it is considered elegant to distribute a system over many machines. It is considered boring to simply buy a larger one. But boring is good. A larger machine changes nothing about the program, brings no new errors and is ready after a restart. Today you can rent single servers with several hundred gigabytes of memory. For most RAG systems that is enough for ever.</p>
<p>So first calculate whether you even have a problem.</p>
{fx('Rough HNSW memory', 'memory &asymp; n &times; (d &times; bytes per number + 2m &times; 8)', 'A planning estimate only. Measure the real index with pg_relation_size.', key=True)}
<p>For one million vectors with 1,024 numbers as float32 this is: 1,000,000 × (1,024 × 4 + 2 × 16 × 8) = 1,000,000 × 4,352 bytes, or about 4.1 gibibytes. The program continues the table.</p>
{run('capacity')}
<p>One million vectors fit onto any laptop. Ten million need 40 gibibytes, an ordinary server. Only with a hundred million, at 405 gibibytes, does it become uncomfortable. And even there, halfvec brings it down to 215.</p>
<p>Leave some space free. The operating system, PostgreSQL itself, the tables with the texts and the building of a new index all need memory as well. A good rule is that the index should take up no more than half to two thirds of the memory.</p>
<h3>Smaller loaves</h3>
<p>Before you buy a second machine, make the vectors smaller. You know the tools from the chapter on quantisation. halfvec takes one word in the definition and halves everything. With a Matryoshka model you can go from 1,024 down to 512 numbers and halve it again. With binary codes in the index and the full vectors on the disk, a hundred million vectors take up less than 40 gibibytes in the memory, the connections included.</p>
<p>Compare this with the alternative. Four times less memory through a smaller format costs you two days including the measurement. Four times as many machines cost money every month, and somebody has to look after them.</p>
{see('rag', 'rg-quant', 'Quantisation', 'halfvec, binary codes and re-ranking, the first tools for a smaller working set.')}
''', kw=['vertical scaling', 'memory planning', 'halfvec', 'binary quantization', 'working set'])

K.lesson('out', 'Scale out: replicas, partitions and shards', f'''
<h3>A second person at the counter</h3>
<p>If there are too many questions, copies help. PostgreSQL can keep a second server up to date that repeats every change of the first. Such a copy is called a read replica. It answers questions, and all changes continue to go to the main server.</p>
<p>Two copies answer about twice as many questions, five answer five times as many. This is the simplest form of growth, because every copy contains everything. No question has to be divided.</p>
<p>Two things must be observed. Every copy needs the full amount of memory, because it holds the entire index. So copies do not help if the vectors do not fit. And a copy lags behind a little, usually by a few milliseconds, under heavy load also by seconds. If someone uploads a document and searches for it immediately, they may not find it on the copy. For such cases send the question to the main server.</p>
<h3>Several smaller drawers</h3>
<p>A partition divides one table into parts on the same server. For your queries it still looks like one table. Each part has its own index.</p>
{pg('Partitions with one index each', PART, {2: 'A hash of the id picks the partition.', 8: 'Creating the index on the parent creates one per partition.', 11: 'About a quarter of the rows in each.', 16: 'Merge Append combines four index scans in distance order.'})}
<p>In the example 4,000 rows are distributed over four parts, according to a hash of the identifier. A hash is a calculation that turns every number into another one that looks random, and so the distribution is about even: 984, 1,007, 1,018 and 991.</p>
<p>The plan shows four index scans, and above them &ldquo;Merge Append&rdquo;. This is scatter and gather inside a single server. What is gained by that, if all four have to be asked anyway? With the search, hardly anything. The gain is in the maintenance. Four small indexes can be built and renewed one after another, and each fits into the working memory. An old part can be deleted in one step.</p>
<p>It becomes really good if you divide by something that also appears in the questions. If you divide by customer, or by year, then PostgreSQL only opens the one part that matters. That is not four times a quarter of the work. It is a quarter of the work.</p>
<h3>Several ovens</h3>
<p>If the data no longer fits onto one server, the parts are distributed over several. This is sharding. For PostgreSQL there are extensions such as Citus, which hide this from your program.</p>
{show('Citus sharding', CITUS, {2: 'Citus turns PostgreSQL into a distributed database.', 4: 'Shard by tenant so each tenant lives on one shard.', 8: 'One tenant, one shard, one small index.'}, 'sql')}
<p>The most important decision is by what you divide. In the example it is the customer, called tenant. All data of customer 42 is on one machine. A question from customer 42 goes to this one only, and the others do not notice anything. A hundred machines can then serve a hundred times as many customers.</p>
<p>If you divided by the identifier in place of the customer, the data would be distributed more evenly, but every question would have to go to all machines. Then more machines bring more space, but not more questions per second.</p>
<p>Dividing by customer has a danger too. If one customer has as much data as all the others together, their machine is overloaded while the rest are bored. Large customers are therefore often given a machine of their own. The key by which you divide is very difficult to change later, since nearly every row would have to move. Think about it for longer than you think about anything else.</p>
<h3>Joining the lists</h3>
{run('scatter')}
<p>The program distributes 30,000 rows over four parts, asks each for its best five and joins them. The comparison in the last lines shows that the result is identical to the one from a single list. Each part looked at only 7,500 rows, and in reality this happens at the same time.</p>
{ts('merge_topk.ts', MERGE_TS, {4: 'Each shard list is already sorted by distance.', 9: 'Pick the shard whose next hit is closest.', 13: 'Take it and move that shard’s pointer.'})}
<p>In TypeScript you see how joining is done cleverly. Each list is already sorted. So you only have to compare the first elements and take the smallest one each time. For the best 3 out of 3 lists, only a few comparisons are needed and not a new sorting.</p>
<p>One subtlety for experts: with approximate indexes the joined result can even be better than that of a single large index. Each part searches with its own ef_search, so in total more candidates are examined. More work was done for it, too.</p>
<h3>Why the slowest machine sets the pace</h3>
<p>A school class goes on an excursion. The bus leaves when the last child is on board. If you have three children, somebody is rarely late. If you have forty, there is nearly always one.</p>
<p>With a question that goes to all shards it is the same. The answer is ready only when the last shard has answered. Suppose that each machine is quick in 99 of 100 cases and slow in one, for example because it is tidying up at that moment. With a single machine 1 percent of the questions are slow. With 10 machines the question is only quick if all ten are quick, and the probability of this is 0.99<sup>10</sup> = 0.904. So about 10 percent are slow. With 100 machines it is 0.99<sup>100</sup> = 0.366, and then 63 percent of all questions are slow, although each individual machine is still as good as before.</p>
<p>This calculation is one of the most important in the whole field of distributed systems. It explains why people do not simply take a hundred small machines.</p>
<p>There are three remedies. The best one is to choose the division so that a question only has to go to one shard. The second is a time limit: if nine of ten shards have answered after 100 milliseconds, take these nine and do without the tenth. The result then has a small gap, but it is there. For a search for similar products this is fine. For a legal search it is not. The third is to send the question a second time to a copy as soon as a shard takes unusually long, and to take whichever answer comes first. This is called a hedged request. It costs a few percent more work and removes most of the slow cases.</p>
''', kw=['read replicas', 'partitioning', 'sharding', 'Citus', 'PgDog', 'scatter gather', 'Merge Append', 'shard key'])

K.lesson('disk', 'Indexes that live on disk', f'''
<h3>A warehouse in place of a shop</h3>
<p>Goods in the shop window are at hand at once, but the rent in the city centre is high. A warehouse on the edge of the city is cheap, but every trip there takes time. A good dealer therefore keeps the small samples in the shop and the large pieces in the warehouse, and only drives out for what the customer really wants.</p>
<p>HNSW keeps everything in the shop, in the main memory. With a billion vectors that is no longer affordable. In 2019 researchers at Microsoft published DiskANN, an index for the warehouse, that is, for SSDs. In the memory there are only the strongly compressed vectors. With them the search finds its way. The full vectors and the connections are on the SSD and are only read for the points that the search actually visits.</p>
<p>An SSD needs about a tenth of a millisecond per access. HNSW often makes hundreds of jumps, and that would take too long. DiskANN therefore builds its graph so that the search gets there in fewer steps, with a few long connections, and it reads several points at a time. In the paper the authors searched a billion vectors on a single machine with 64 gigabytes of memory. In more than 95 percent of the cases they found the nearest neighbour, in less than 5 milliseconds.</p>
{versus('Memory graph or disk graph', ['', 'HNSW in memory', 'DiskANN style on SSD'], [
    ['Speed', 'Fastest when it fits in RAM', 'A few disk reads per query, still milliseconds'],
    ['Cost', 'RAM is expensive at billions of vectors', 'SSD is far cheaper per gigabyte'],
    ['Updates', 'Inserts are easy', 'Streaming variants handle inserts, deletes need care'],
    ['Where', 'pgvector, most vector databases', 'pgvectorscale, Milvus, several cloud services']],
    'Move to disk based indexes when RAM cost, not query speed, becomes the limit.')}
<p>For PostgreSQL there is the extension pgvectorscale, which adds such an index to pgvector. Several cloud services use the same idea on the inside, without you noticing.</p>
{note('Do not shard or move to disk indexes too early. Every step adds moving parts. Measure the real bottleneck first.', 'warn')}
<p>When does it make sense? Not when the search is too slow, but when the memory is too expensive. With ten million vectors halfvec in the memory is simpler and faster. With several hundred million you should calculate it through.</p>
''', kw=['DiskANN', 'SSD', 'pgvectorscale', 'StreamingDiskANN', 'billion scale', 'Vamana'])

K.lesson('plan', 'A scaling plan', f'''
<h3>One step after the other</h3>
<p>A doctor does not begin with the operation. They begin with what does the least harm, wait to see whether it helps, and only then take the next step. For growing systems the same order has proved itself.</p>
{steps('Scale step by step', [
    'One server, HNSW, recall and p95 dashboards.',
    'Bigger memory, halfvec, binary index with re-rank.',
    'Read replicas behind a pool for more queries per second.',
    'Partitions by tenant or time for smaller indexes.',
    'Shards across servers (Citus, PgDog, or a distributed vector database).',
    'Disk based indexes when RAM cost dominates.'])}
<p>Each of these steps makes your system more complicated. A single server has one way of failing. Ten servers have many, and some of them occur only when two things go wrong at the same time. So do not go further than your measurements demand. Many teams have built systems for a billion vectors and today have two million.</p>
<p>Before each step, write down three numbers: the recall, the latency at p95 and the questions per second. Write them down again afterwards. A step can be faster and still worse, if the recall has fallen without anybody noticing.</p>
<h3>How many copies</h3>
<p>For the third step there is a simple calculation.</p>
{run('replicas')}
<p>One server manages 400 questions per second when it is fully loaded. But nobody should plan with full load. If a server is loaded to the limit, a queue forms with every small disturbance. So we calculate with 70 percent, which is 280 questions per second. For 1,000 questions we need 1,000 ÷ 280 = 3.6, rounded up to 4 servers. For 5,000 it is 18.</p>
<p>One case is missing from this calculation: the failure of a server. If you have 4 and one breaks, the other three have to carry everything. Then each has to manage 333 questions, 83 percent of its maximum. It will just about work. With only two servers, one alone would have to do everything. So plan for one more than the calculation says.</p>
<p>For the first line the result is 1. That is correct for the load and still wrong for the operation, because with one server a failure means standstill. Two is the smallest number for something that must always be available.</p>
<h3>The cheapest question is the one not asked</h3>
<p>One remedy is missing in the list, and it often helps more than all the others. Many users ask the same things. If you keep the answers to frequent questions for a while, these questions do not even reach the database. The chapter on performance in the last part shows how. Look at it before you order a third server.</p>
<p>A wrong belief to finish with: that a distributed system is always faster. A single question is usually slower there, because it has to travel over the network and wait for the slowest machine. What becomes larger is the number of questions and the amount of data. If your problem is that one single question takes too long, distributing is often the wrong medicine.</p>
''', kw=['scaling plan', 'capacity planning', 'headroom', 'replicas count', 'roadmap'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Knowing when to do nothing</h3>
<p>At first growth looks like a matter of technology: which extension, which index, how many machines. After some time you see that it is mostly a matter of measuring. Whoever knows that memory is the bottleneck needs no discussion about copies.</p>
<p>The real skill of experienced people is to do nothing for as long as possible, and to know precisely when this is over. They have a curve of the number of vectors, a line for the memory, and they know that both will meet in October. In August they begin with the next step, calmly and not at night.</p>
{ladder(
    '<p>Too many vectors for one machine means splitting the work.</p>',
    '<p>Replicas for reads, partitions for smaller indexes, compression first.</p>',
    '<p>Capacity math, shard keys, scatter and gather, Citus or PgDog.</p>',
    '<p>DiskANN style indexes, multi region, billion scale operations.</p>')}
{grow('Explain replicas and shards.', 'Partition a pgvector table.', 'Plan a billion vector platform.')}
<h3>Ask one part directly</h3>
<p>In the exercise the table is divided into four parts. You know that what you are looking for is in <code>chunks_p2</code>. Ask only this one. In everyday life PostgreSQL does this by itself as soon as your WHERE contains the key by which the table was divided.</p>
{pglab('Search one partition', 'The partitioned <code>chunks</code> table from lesson 3 exists. Return the <b>id</b> of the <b>3</b> rows nearest to <code>[0.2,0.8,0.5]</code> by L2 distance, searching only the partition <code>chunks_p2</code>, nearest first.',
       "SELECT id FROM chunks ORDER BY embedding <-> '[0.2,0.8,0.5]' LIMIT 3;",
       "SELECT id FROM chunks_p2 ORDER BY embedding <-> '[0.2,0.8,0.5]' LIMIT 3;",
       setup_sql="SELECT setseed(0.3);\n" + PART.split('-- Rows per partition')[0].split('\n', 1)[1], hint='Query the partition table chunks_p2 directly.')}
<h3>Compare before and after</h3>
<p>Divide the table in your lab and measure three things: how long the building takes, how large the indexes are, and how fast the search is. You will probably find that the search did not become faster. That is a valuable result.</p>
{lab('Partition your lab table', 'Convert your chunks table into 4 hash partitions, load 400,000 vectors, and compare index build time, index size and p95 latency with the single table version.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>A vector database can become too small in three ways: too much data, too many questions or too many changes. First make the vectors smaller or the machine larger. Copies help against many questions, partitions make maintenance easier, and shards distribute the data over several machines. The key by which you divide decides how many machines a question has to visit. Indexes on the disk pay off when memory becomes the largest item on the bill. Measure before and after each step.</p>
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
