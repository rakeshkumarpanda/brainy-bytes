# Chapter 8.3: databases at scale: vertical and horizontal scaling, partitioning (range, list, hash), replication (primary
# and replicas, synchronous and asynchronous, replication lag), sharding and shard keys, the CAP theorem, OLTP versus OLAP,
# row and column storage, data warehouses and star schemas, and where NoSQL and NewSQL systems fit.
# Sources: postgresql.org ddl-partitioning.html (declarative partitioning since 10, partition pruning), high-availability.html
# (streaming replication), MySQL replication docs, Brewer 2000 (CAP conjecture), Gilbert and Lynch 2002 (CAP proof),
# Stonebraker et al. 2005 "C-Store: A Column-oriented DBMS", Kimball and Ross "The Data Warehouse Toolkit" (star schema),
# Corbett et al. 2012 "Spanner".
from cvkit import fx, fxs, ladder, scene, note, deep, table, steps, eq
from sqlkit import SKit, pk, value, grid

K = SKit()

SALES = """CREATE TABLE sales_2024 (id INTEGER, sold_on TEXT CHECK (sold_on LIKE '2024-%'), amount INTEGER);
CREATE TABLE sales_2025 (id INTEGER, sold_on TEXT CHECK (sold_on LIKE '2025-%'), amount INTEGER);
INSERT INTO sales_2024 VALUES (1, '2024-11-02', 500), (2, '2024-12-15', 700);
INSERT INTO sales_2025 VALUES (3, '2025-01-09', 300), (4, '2025-03-21', 900), (5, '2025-06-30', 400);
CREATE VIEW sales AS SELECT * FROM sales_2024 UNION ALL SELECT * FROM sales_2025;"""

K.lesson('grow', 'When one server is not enough', f'''
<h3>The bakery with the queue</h3>
<p>A small bakery has become popular. On Saturday the queue reaches round the corner. The baker can now do several things, and they are of very different cost.</p>
<p>She can look at where the time is lost. Perhaps every customer waits because the till is slow. She can put the ten most popular rolls ready in a basket. She can hire a second person for selling. She can buy a bigger oven. And quite at the end she can open a second bakery at the other end of town, with all that goes with it: two teams, two deliveries, and the question of which customer goes where.</p>
<p>Nobody would begin with the second bakery. In computing this happens surprisingly often. Somebody has read how a company with a billion users does it, and builds the same for four hundred.</p>
{table(['Direction', 'What it means', 'Limits'], [
    ['Scale up (vertical)', 'a bigger machine: more CPU, memory, faster disks', 'one machine has a ceiling, and it is a single point of failure'],
    ['Scale out (horizontal)', 'more machines sharing the work', 'harder: data must be copied or split, and kept consistent']])}
<p>Up means: the same bakery with a bigger oven. This is boring, and it is nearly always the right first step. A rented server today can have more than a hundred processor cores and terabytes of memory. Out means: more bakeries. There is no upper limit to this, but from now on they have to coordinate.</p>
{steps('The usual order of fixes', [
    'Fix the queries and indexes first (chapters 7.1 and 7.2). It is the cheapest win.',
    'Add caching for repeated reads, for example Redis in front of the database.',
    'Add read replicas for read heavy traffic.',
    'Partition very large tables inside one server.',
    'Shard across servers only when one primary cannot take the writes.'])}
<p>Read this list as a staircase, and take the steps one after the other. The first one often brings a factor of a hundred and costs an afternoon. The last one costs months, and there is hardly a way back.</p>
{note('Most apps never need sharding. Each step above adds moving parts, so take the next step only when measurements say the current one is not enough.', 'tip')}
<h3>How to tell where the shoe pinches</h3>
<p>Before you do something, you have to know what is actually running out. With a computer there are four candidates. The processor has too much to calculate. The memory is too small, so that it has to go to the disk constantly. The disk cannot keep up. Or everybody is waiting for the same row, and a lock is the bottleneck.</p>
<p>A bigger machine helps with the first three. With the fourth it does nothing at all. If a hundred people are waiting for one key, it does not help to make the corridor wider. So look at the figures first. Every database can tell you what the queries are waiting for at the moment.</p>
''', kw=['scalability', 'scale up', 'scale out', 'vertical scaling', 'horizontal scaling', 'caching', 'read replica'])
K.talk('grow', '''A single database server can do a surprising amount of work, and SQLite alone runs inside countless phone apps. When one server is no longer enough,
you can scale up, buying a bigger machine, or scale out, spreading the work over many machines. Scaling out is much harder, because data must be copied
or split and still stay correct. The sensible order is to fix queries and indexes first, then cache repeated reads, then add read replicas, then partition
big tables, and only then shard across servers. Most apps never need the last step. Think of a busy restaurant that first speeds up its kitchen before
opening a second branch.''')

K.lesson('partition', 'Partitioning a big table', f'''
<h3>Folders for each year</h3>
<p>The tax documents of a household are in one box. When the box is full, one buys folders and writes a year on the spine of each. From then on searching goes quickly. If you need the bill for the heating from 2024, you do not touch the other folders. And when a year is old enough to be thrown away, you take out one folder and do not have to go through a box sheet by sheet.</p>
<p>This is partitioning. One large table is divided into several smaller ones according to a simple rule, all on the same server. For whoever asks, it still looks like one table.</p>
{K.sql('part', SALES + """
SELECT strftime('%Y', sold_on) AS year, SUM(amount) AS total FROM sales GROUP BY year;""", db='', title='The same idea in SQLite: one table per year behind a UNION ALL view', notes={1: 'CHECK rules say which rows belong in each piece.', 5: 'Queries use the view as if it were one table.'})}
<p>Two tables, one for each year, and a view that lays both under each other. The <code>CHECK</code> is the label on the spine: only dates from this year may go in here. Whoever queries <code>sales</code> does not notice that there are two behind it. 1200 for 2024 and 1600 for 2025.</p>
<p>In PostgreSQL the database does this by itself, as you can see in the box above. When inserting, it puts each row into the right folder. When querying, it reads the condition, sees &ldquo;only 2025&rdquo; and does not even open the other folders. This is called pruning, like cutting off branches.</p>
{table(['Partition type', 'Rule', 'Example'], [
    ['Range', 'a range of values per piece', 'one piece per month or year'],
    ['List', 'a list of values per piece', 'one piece per country'],
    ['Hash', 'hash of the key mod N', 'spread customers evenly over 8 pieces']])}
<h3>When it helps and when it does not</h3>
<p>It helps if nearly all queries contain the rule. If you divide by month and always ask for a month, it is wonderful. If you divide by month and always ask for a customer, each query now has to open 60 folders in place of one box. You have made it slower.</p>
<p>The second big advantage has nothing to do with searching. Old data can be got rid of in a second. <code>DELETE</code> for thirty million rows keeps a server busy for hours. <code>DROP TABLE sales_2019</code> is done before you have let go of the key. For many teams this alone is the reason.</p>
<p>A common mistake is making the folders too small. One per day for ten years makes over 3,600 pieces, and the planner has to think about each of them. Usually months are fine. And below a few million rows one does not need any folders at all. An index is enough there.</p>
{K.lab('l-part', 'm', 'Sales in 2025', 'The pieces <code>sales_2024</code> and <code>sales_2025</code> and the view <code>sales</code> exist. Return one value <code>total</code>: the sum of amounts sold in 2025, reading only the 2025 piece.',
"""SELECT SUM(amount) AS total FROM sales_2025;""", db='', setup=SALES, hint='Read sales_2025 directly, which is what partition pruning does for you in PostgreSQL.', why='300 + 900 + 400 = 1600.')}
''', kw=['partitioning', 'partition pruning', 'range partition', 'list partition', 'hash partition', 'PARTITION BY'])
K.talk('partition', '''Partitioning splits one huge table into smaller pieces on the same server, using a rule such as the year of each sale. When a query asks for 2025,
the engine reads only the 2025 piece and skips the rest, which is called partition pruning. Dropping a whole old year becomes instant, instead of deleting
millions of rows one by one. Pieces can follow ranges such as months, lists such as countries, or a hash that spreads keys evenly. PostgreSQL has this built
in, and in SQLite you can imitate it with one table per year behind a UNION ALL view. Think of a filing cabinet with one drawer per year.''')

K.lesson('replicate', 'Replication: copies of the whole database', f'''
<h3>The recipe that hangs in three kitchens</h3>
<p>A canteen has three kitchens. The head cook writes the recipe book. In each kitchen hangs a copy, and if she changes something, an assistant runs round and enters it in the copies. Cooks who only want to read look at the copy in their own kitchen. Only the head cook writes, and only in the original.</p>
<p>This is replication. One server is the original, called the primary. All changes go to it. The others are copies, called replicas. They serve those who only want to read. Since in most applications people read far more often than they write, a great deal of work can be taken off the primary in this way.</p>
<p>And if the original burns, there are still the copies. This is the second benefit, and for many it is the more important one.</p>
{table(['Mode', 'How a write is confirmed', 'Trade off'], [
    ['Asynchronous', 'as soon as the primary has it', 'fast, but a crash can lose the last few changes, and replicas lag behind'],
    ['Synchronous', 'only when at least one replica also has it', 'no loss on failover, but every write waits for the network'],
    ['Semi synchronous (MySQL)', 'when a replica has received it', 'a middle ground']])}
<p>The table describes one single question: does the head cook wait until the assistant is back before she says &ldquo;changed&rdquo;. If she does not wait, she is quick. If the kitchen burns in this very minute, the last change is lost. If she waits, nothing is lost, but each change takes as long as the longest way.</p>
<h3>The comment that was gone</h3>
{scene('the vanishing comment', '<p>You post a comment on a social site and the page reloads without it. The write went to the primary, but the reload read from a replica a second behind. That gap is <b>replication lag</b>. Apps fix it by reading your own recent writes from the primary for a short time, called read your writes consistency.</p>')}
<p>This is how you explain it to somebody who does not work with computers: you called the head cook and told her something, then you walked into kitchen 3 and looked at the copy. The assistant was still on the stairs.</p>
<p>The remedy is simple. Whoever has just written something reads from the original for a few seconds. All the others read from the copy. That they see the comment one second later is noticed by nobody.</p>
{K.sql('lag', """CREATE TABLE heartbeat (server TEXT, last_change TEXT);
INSERT INTO heartbeat VALUES ('primary', '2025-07-15 10:00:05'), ('replica1', '2025-07-15 10:00:04'), ('replica2', '2025-07-15 09:59:35');
SELECT server, CAST((julianday((SELECT last_change FROM heartbeat WHERE server = 'primary')) - julianday(last_change)) * 86400 AS INTEGER) AS lag_seconds
FROM heartbeat;""", db='', title='Measuring replication lag', notes={3: 'How many seconds each copy is behind the primary. replica2 is 30 seconds behind.'})}
<p>It is measured with a heartbeat. The original enters the time every second, and on each copy one looks at which time has arrived there. Replica 2 is far behind.</p>
<p>Look at the numbers carefully, there is something to learn. From 09:59:35 to 10:00:05 it is 30 seconds, but the result says 29. And replica 1 is one second behind, but it says 0. The reason is the calculation with days as decimal fractions. The result is 29.99999 and <code>CAST</code> cuts off everything after the point. If one wrote <code>ROUND</code> around it, 30 and 1 would come out. For an alarm that goes off at 60 seconds it does not matter. For a bill it would.</p>
<h3>When the original fails</h3>
{steps('Failover', [
    'The primary stops answering.',
    'Monitoring notices after a few missed heartbeats.',
    'The most up to date replica is promoted to primary.',
    'Apps reconnect to the new primary. With asynchronous replication, the newest changes may be lost.'])}
<p>It sounds simple, and still two things have to be considered. The first is the false alarm. If only the line between the guard and the original is broken, the original is still alive. If a copy is now promoted, there are two head cooks, and each writes in her own book. Putting these books together again afterwards is terrible work. So at least three have to agree before a new one is chosen.</p>
<p>The second is practice. A failover that has never been tried out does not work on the day on which it is needed. Good teams switch over on purpose every few months, on a Tuesday morning when everybody is there.</p>
<p>And a copy is not a backup. If somebody deletes the wrong table, the assistant runs off at once and deletes it in all the kitchens. Against this only a backup from yesterday helps.</p>
''', kw=['replication', 'primary', 'replica', 'read replica', 'replication lag', 'synchronous replication', 'failover', 'read your writes'])
K.talk('replicate', '''Replication keeps full copies of the database on other servers. The primary takes every write and streams its change log to replicas, which answer
read queries and can take over if the primary fails. With asynchronous replication, a write is confirmed as soon as the primary has it, which is fast,
but replicas run a little behind, and a crash can lose the newest changes. Synchronous replication waits for a replica too, so nothing is lost, but every
write is slower. The delay is called replication lag, and it is why a comment you just posted can seem to vanish on reload. Think of a teacher's notes
being copied by students who write a little slower.''')

K.lesson('shard', 'Sharding and the CAP theorem', f'''
<h3>The polling stations</h3>
<p>On election day a town has one electoral roll. If all voters had to go to one single table, the queue would reach to the station. So the roll is divided: streets A to F at the primary school, G to M at the town hall, N to Z at the gymnasium. Each voter goes to exactly one place, and each place knows only its own voters.</p>
<p>This is sharding. A shard is a splinter, a piece of the whole. In contrast to replication each server here has different rows. This is why it also helps with writing: three servers can take in three times as much.</p>
{pk('sqshard')}
<p>Choose &ldquo;customer_id mod N&rdquo; in the animation first, and look at how the orders are spread out. Then choose &ldquo;order month&rdquo;. Suddenly one server has a lot to do and the others hardly anything. Then change the number of servers from 3 to 4 and pay attention to how many orders have to move. With this one click you see the most expensive problem of this technique.</p>
{K.sql('shardkey', """SELECT id, name, id % 3 AS shard FROM customers ORDER BY shard, id;""", title='Hash sharding customers over 3 servers', notes={1: 'Each customer and all of their orders would live on server id mod 3.'})}
<p>Each customer goes to the server that corresponds to the remainder when dividing by 3. Asha has number 1, 1 divided by 3 leaves 1. Meera has number 3, remainder 0. The orders of Asha live on the same server as Asha herself, so her page can be shown without asking anybody else.</p>
<h3>The choice for which one pays for years</h3>
{table(['Good shard key', 'Bad shard key'], [
    ['spreads data and traffic evenly (customer id)', 'creates hot spots (today’s date sends all new writes to one server)'],
    ['most queries include it', 'most queries must ask every shard'],
    ['keeps related rows together', 'splits rows that are always read together']])}
<p>The column that decides on the distribution is called the shard key. One can hardly change it later on, because nearly every row would have to move house.</p>
<p>A bad choice is easy to recognize with the polling stations. If one divided by age group, one queue would be empty and the other endless. If one divided by the date of registration, all the new ones would come to the last table. And if a family lives in one flat but was spread over three stations, everybody would have to walk a lot.</p>
<p>After the division some things are difficult that used to be simple. &ldquo;All sales of yesterday&rdquo; now has to be asked of each server and put together. A transaction over two shards needs an agreement between two machines. A <code>UNIQUE</code> rule over all shards does not exist just like that. So the question of whether it is really necessary is not laziness.</p>
<h3>When the line breaks</h3>
{table(['Choice during a network split', 'Behaviour', 'Examples'], [
    ['Consistency (CP)', 'some requests fail until the split heals', 'Spanner, CockroachDB, etcd'],
    ['Availability (AP)', 'every server answers, copies may disagree for a while', 'Cassandra and DynamoDB in default modes']])}
<p>Two bank branches share one customer. The telephone line between them is broken. The customer stands in branch A and wants to withdraw everything. Branch A cannot ask whether he was in branch B an hour ago.</p>
<p>There are only two answers. &ldquo;I am sorry, not at the moment&rdquo;, this is correct and annoying. Or &ldquo;here you are&rdquo;, this is friendly and perhaps wrong. There is no third one, and that is all the theorem says. It applies only while the line is broken. For the rest of the time you can have both.</p>
<p>Which is right depends on the matter. With money one says rather &ldquo;not at the moment&rdquo;. With the number of likes one says rather &ldquo;here you are&rdquo; and corrects it later.</p>
{K.lab('l-shard', 'e', 'Which server holds each customer', 'Show each customer’s <code>name</code> and <code>server</code>, their id mod 4, for 4 servers, ordered by id.',
"""SELECT name, id % 4 AS server FROM customers ORDER BY id;""", hint='id % 4', why='Ids 4 and 8 go to server 0, ids 1 and 5 to server 1, and so on.', ordered=True)}
''', kw=['sharding', 'shard key', 'hot spot', 'hash sharding', 'CAP theorem', 'consistency', 'availability', 'network partition'])
K.talk('shard', '''Sharding splits the rows of a table across several servers, so writes are shared out, which replication alone cannot do. The shard key decides where
each row lives. A good key, such as customer id, spreads data evenly and appears in most queries. A bad key, such as today's date, sends every new write to
one server. In the animation, choose a key and the number of servers, and see which servers a query must visit. The CAP theorem says that when the network
between servers breaks, a database must choose between staying consistent and refusing some requests, or staying available and risking old answers.
Think of a library split across several buildings.''')

K.lesson('olap', 'OLTP, OLAP and column stores', f'''
<h3>The till and the annual report</h3>
<p>At the till of a supermarket something small happens every second: a packet of butter, a price, one less on the shelf. In the office on the first floor somebody asks once a month: how did butter develop in all branches over the past five years.</p>
<p>Both are questions about the same butter. The first concerns one row and has to be answered in a hundredth of a second. The second concerns two hundred million rows and may take ten seconds. If one lets both run on the same server, the queue at the till stands still as soon as somebody upstairs opens their report.</p>
{table(['', 'OLTP', 'OLAP'], [
    ['Typical query', 'fetch order 105, insert one row', 'total sales by region by month for 5 years'],
    ['Rows touched', 'a few', 'millions or billions'],
    ['Design', 'normalized (3NF)', 'star schema, denormalized dimensions'],
    ['Storage', 'row store', 'column store'],
    ['Examples', 'PostgreSQL, MySQL, SQL Server, SQLite', 'Snowflake, BigQuery, Redshift, ClickHouse, DuckDB']])}
<h3>Stored in a different direction</h3>
<p>There is also a difference in how the data lie on the disk. Think of a register with index cards. On each card stands everything about one person. If you want to know the average age, you have to take out each card and read one single number from it.</p>
<p>Now somebody has made a second copy, in which the columns were cut out. One long strip with only the ages, one with only the towns. For the average age you take one strip and leave all the others lying. This is a column store. And because on one strip similar things stand next to each other, it can be packed very tightly: &ldquo;Pune, Pune, Pune&rdquo; becomes &ldquo;Pune, three times&rdquo;.</p>
<p>For the till this would be a bad idea. To enter one new customer one would have to write on ten strips. So for each purpose there is its own form.</p>
{K.sql('star', """CREATE TABLE dim_product (product_key INTEGER PRIMARY KEY, name TEXT, category TEXT);
CREATE TABLE dim_date (date_key TEXT PRIMARY KEY, month TEXT);
CREATE TABLE fact_sales (date_key TEXT, product_key INTEGER, qty INTEGER, amount INTEGER);
INSERT INTO dim_product SELECT id, name, category FROM products;
INSERT INTO dim_date SELECT DISTINCT order_date, substr(order_date, 1, 7) FROM orders;
INSERT INTO fact_sales SELECT o.order_date, oi.product_id, oi.qty, oi.qty * p.price
  FROM orders o JOIN order_items oi ON oi.order_id = o.id JOIN products p ON p.id = oi.product_id WHERE o.status <> 'cancelled';
SELECT d.month, p.category, SUM(f.amount) AS sales
FROM fact_sales f JOIN dim_date d USING (date_key) JOIN dim_product p USING (product_key)
GROUP BY d.month, p.category ORDER BY d.month, sales DESC;""", title='A tiny star schema built from the shop', notes={3: 'The fact table holds the numbers, one row per sale line.', 9: 'Reports join the facts to a few dimensions and group.'})}
<p>In the middle stands the fact table with the numbers: what was sold, when, how much. Around it stand small tables that explain: which product belongs to which category, which date to which month. If one draws it, it looks like a star, hence the name.</p>
<p>The query at the end joins the star and adds up by month and category. In June electronics is in front with 5095. Such a query always looks the same, no matter what one wants to know. This is why report programs can put it together by themselves with a few clicks.</p>
{note('Many companies copy data from OLTP databases into a warehouse every night or continuously (ETL or ELT), so heavy reports never slow down the app.', 'tip')}
{K.lab('l-star', 'h', 'Sales by category', 'Using the shop data, show each product <code>category</code> and <code>sales</code>, the total of qty × price over order lines of orders that were not cancelled, highest first.',
"""SELECT p.category, SUM(oi.qty * p.price) AS sales FROM orders o JOIN order_items oi ON oi.order_id = o.id JOIN products p ON p.id = oi.product_id WHERE o.status <> 'cancelled' GROUP BY p.category ORDER BY sales DESC;""", hint='Join orders, order_items and products, filter cancelled, GROUP BY category.', why='This is the shape of almost every analytics query: join, filter, group, sum.', ordered=True)}
''', kw=['OLTP', 'OLAP', 'column store', 'row store', 'data warehouse', 'star schema', 'fact table', 'dimension table', 'ETL'])
K.talk('olap', '''Databases do two different jobs. OLTP, online transaction processing, runs the app with many small reads and writes, like placing an order. OLAP,
online analytical processing, answers big questions over years of history, like total sales by region by month. OLAP systems often store data by column
instead of by row, so a query that sums one column reads only that column, and similar values compress well. Warehouses use a star schema, with one big
fact table of numbers joined to small dimension tables such as date and product. Data is copied from the app database into the warehouse so reports never
slow down the shop. Think of a shop's till receipts versus the yearly accounts book.''')

K.lesson('levels', 'From intuition to research', f'''
<h3>From the bakery to distributed systems</h3>
{ladder(
    '<p>When one server is too small, copy the data to more servers for reading, or split it so each server holds a part.</p>',
    '<p>Partitioning splits a table on one server, replication copies the whole database, sharding splits rows across servers. OLTP and OLAP need different designs.</p>',
    '<p>Consensus protocols (Paxos, Raft) keep replicas in agreement. Consistency models range from linearizable to eventual. Distributed SQL engines combine sharding, replication and transactions: Spanner, CockroachDB, YugabyteDB, TiDB.</p>',
    '<p>Research explores disaggregated storage (Amazon Aurora, 2017, ships only the log to a shared storage layer), serverless databases that scale to zero, and lakehouse formats such as Apache Iceberg and Delta Lake that bring tables and transactions to files in object storage.</p>')}
{deep('NoSQL and NewSQL', '<p>Around 2009 many systems dropped SQL and joins to scale out more easily: key value stores, document stores (MongoDB), wide column stores (Cassandra) and graph databases (Neo4j). Later, NewSQL and distributed SQL systems showed that SQL and transactions can also scale out, and many NoSQL systems added SQL like query languages. Choose by data shape and access pattern, not by fashion.</p>')}
<h3>A second example: the ticket shop in Kristiansand</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Solveig looks after the ticket shop for concerts in Kristiansand. On most days there are a few hundred visitors. On the day when tickets for the summer festival go on sale there are 30,000 in one quarter of an hour. Last year the page stood still for forty minutes.</p>
<p>The managing director has been to a conference and says: &ldquo;We need sharding.&rdquo; Solveig asks for a week.</p>
<p>On the first day she looks at the figures of last year. The processor was hardly busy, the disk neither. Nearly all queries were waiting, and all for the same thing: a row in the table <code>events</code> with the number of remaining tickets. Each buyer locked this row from the first click until payment, about four minutes long.</p>
<p>So it was not the oven, it was the key. Ten servers would have waited just as much as one. She changes the flow. When clicking, a ticket is reserved with one short <code>UPDATE</code>, that takes three thousandths of a second. Payment runs without any lock, and what has not been paid after ten minutes is released again.</p>
<p>On the third day she sees that the page with the programme asks the database eleven times, for each visitor, although the programme never changes on that day. She keeps the finished page for 30 seconds. With this 95 per cent of all questions fall away.</p>
<p>On the fourth day she sets up a replica, not for speed but in case the server fails. On the fifth day the team lets 50,000 simulated visitors loose on a copy. The page remains quick. The server is bored.</p>
<p>On the day of the sale all goes well. Afterwards the director asks what has become of the sharding. Solveig says that they would need it if all of Norway bought tickets every day. He writes that down for the next conference.</p>
<h3>A wrong belief: &ldquo;SQL databases do not scale&rdquo;</h3>
<p>This sentence comes from about 2009, when several very big companies built their own systems. It has been wrong for a long time. One well looked after server with PostgreSQL or MySQL handles more than most companies will ever need. Behind it come replicas and partitions, and there are now systems that offer SQL and distribute it over many servers by themselves.</p>
<p>What does not scale is a query without an index, a lock that lasts four minutes or a page that asks fifty questions. These things are slow on a hundred servers as well, only more expensive.</p>
<h3>What you should take with you</h3>
<ul><li>First queries and indexes, then caching, then replicas, then partitions, and sharding only at the very end.</li><li>Look at what is being waited for before you buy anything. A bigger machine does not help against a lock.</li><li>Partitions are folders on the same server. They help if the rule stands in the query, and with throwing away.</li><li>Replicas are copies for reading and for emergencies. They lag behind a little, and they are not a backup.</li><li>Shards divide the rows among servers. The choice of the key can hardly be changed later.</li><li>The till and the annual report need different databases, or at least a copy.</li></ul>
<p>Something for today: think of a queue in which you stood this week, at the doctor, at the post office, in traffic. Work out what was really the bottleneck, and whether a second counter would have helped or whether everybody was waiting for the same key.</p>
''', kw=['Raft', 'Paxos', 'eventual consistency', 'distributed SQL', 'Aurora', 'lakehouse', 'NoSQL', 'NewSQL'])
K.talk('levels', '''Let us climb the ladder. For a beginner, when one server is too small, copy the data for reading or split it into parts. At college level, know
partitioning, replication and sharding, and that OLTP and OLAP need different designs. At masters level, consensus protocols such as Raft keep copies in
agreement, and distributed SQL engines combine all of these with transactions. At research level, storage is separated from compute, and table formats
bring transactions to files in cloud storage. Think of a newspaper printed in many cities from the same master copy.''')

K.quiz('e', 'Buying a bigger server is', ['Scaling out', 'Scaling up', 'Sharding', 'Replication'], 1, 'Vertical.', 'Scale up means a bigger machine.')
K.quiz('e', 'A read replica', ['Takes all writes', 'Serves reads from a copy', 'Deletes old data', 'Is an index'], 1, 'Copy.', 'It copies the primary and answers reads.')
K.quiz('e', 'Partitioning splits a table', ['Across the internet', 'Into pieces on the same server', 'Into views', 'Into columns only'], 1, 'Same server.', 'Sharding splits across servers.')
K.quiz('e', 'OLTP systems mostly run', ['Huge reports', 'Many small reads and writes', 'Backups', 'Machine learning'], 1, 'Transactions.', 'They run the live app.')
K.quiz('m', 'Partition pruning means', ['Deleting partitions', 'Reading only the partitions a query needs', 'Compressing data', 'Sorting'], 1, 'Skip pieces.', 'Matching pieces only.')
K.quiz('m', 'Replication lag causes', ['Lost tables', 'Replicas showing slightly old data', 'Syntax errors', 'Deadlocks'], 1, 'Behind.', 'Replicas may be a moment behind.')
K.quiz('m', 'A shard key of today’s date tends to create', ['Even load', 'A hot spot', 'Fewer servers', 'Smaller indexes'], 1, 'All new writes together.', 'Every new write hits one shard.')
K.quiz('m', 'A column store is fastest for', ['Fetching one whole row', 'Summing one column over many rows', 'Single row inserts', 'Locks'], 1, 'Columns together.', 'It reads only the needed columns.')
K.quiz('m', 'In a star schema, the big central table is the', ['Dimension table', 'Fact table', 'Lookup table', 'View'], 1, 'Facts.', 'Numbers live in the fact table.')
K.quiz('h', 'CAP says that during a network partition a system must choose between', ['Speed and size', 'Consistency and availability', 'SQL and NoSQL', 'Rows and columns'], 1, 'C or A.', 'It cannot guarantee both while the split lasts.')
K.quiz('x', 'Which protocol is used by etcd and CockroachDB to keep replicas in agreement?', ['TCP', 'Raft', 'HTTP', 'SMTP'], 1, 'Consensus.', 'Raft.')

y25 = value('', 'SELECT SUM(amount) FROM sales_2025', setup=SALES)
K.calc('e', 'What is the total amount in the 2025 partition?', str(y25), 'Add three sales.',
       ['Sales of 300, 900 and 400.', 'Add them.', eq(f'300 + 900 + 400 = {y25}')], check=y25)
K.calc('e', 'A query for 2025 reads only the 2025 piece. Of 5 rows in total, how many does it skip?', '2', 'The 2024 rows.',
       ['sales_2024 has 2 rows.', 'Pruning skips that whole piece.', eq('2 rows skipped')], check=value('', 'SELECT count(*) FROM sales_2024', setup=SALES))
lag2 = value('', "SELECT CAST((julianday('2025-07-15 10:00:05') - julianday('2025-07-15 09:59:35')) * 86400 AS INTEGER)")
K.calc('m', 'The primary’s last change was at 10:00:05 and replica2’s at 09:59:35. How many seconds is replica2 behind?', str(lag2), 'Subtract the times.',
       ['From 09:59:35 to 10:00:00 is 25 seconds.', 'Then 5 more seconds.', eq(f'25 + 5 = {lag2} seconds')], check=lag2)
s0 = value('shop', 'SELECT count(*) FROM customers WHERE id % 3 = 0')
K.calc('m', 'With 8 customers hashed by id mod 3, how many land on server 0?', str(s0), 'Ids divisible by 3.',
       ['Ids 1 to 8.', 'Divisible by 3: 3 and 6.', eq(f'{s0} customers')], check=s0)
K.calc('m', 'A table of 100 million rows is hash partitioned into 16 pieces. About how many rows per piece?', '6250000', 'Divide.',
       ['Hash spreads rows evenly.', '100,000,000 ÷ 16.', eq('6,250,000 rows')], check=100_000_000 // 16)
K.calc('m', 'One primary and 3 read replicas each handle 2,000 reads per second. What is the total read capacity?', '8000', 'Add all servers that serve reads.',
       ['The primary also serves reads here.', '4 servers × 2,000.', eq('8,000 reads per second')], check=8000)
K.calc('h', 'A column store reads 1 of 20 equal size columns for a SUM. What fraction of the data does it read compared with a row store?', '0.05', 'One twentieth.',
       ['A row store reads whole rows, all 20 columns.', 'The column store reads 1 column.', eq('1 ÷ 20 = 0.05')], check=0.05)
cat = value('shop', "SELECT SUM(oi.qty * p.price) FROM orders o JOIN order_items oi ON oi.order_id = o.id JOIN products p ON p.id = oi.product_id WHERE o.status <> 'cancelled' AND p.category = 'Electronics'")
K.calc('h', 'In the star schema, what are total Electronics sales (cancelled orders left out)?', str(cat), 'Electronics lines.',
       ['Headphones 1499 twice (orders 102, 107).', 'Phone chargers: 2 in order 104, 1 in order 107, at 699.', eq(f'2 × 1499 + 3 × 699 = {cat}')], check=cat)

K.must('Order of fixes', 'Tune queries and indexes, cache, add read replicas, partition, and shard last.')
K.must('Partitioning', 'Range, list or hash pieces of one table on one server. Pruning reads only the pieces needed.')
K.must('Replication', 'Primary takes writes, replicas copy the log and serve reads. Async is fast but lags, sync waits but loses nothing.')
K.must('Sharding and CAP', 'Rows spread across servers by a shard key. During a network split, choose consistency or availability.')
K.must('OLTP and OLAP', 'Small transactions in normalized row stores, big analytics in star schemas and column stores.')

T = K.topic(
    slug='sql-scale', topic='sql-scale', step=(8, 'Professional SQL', 'sql-pro', 'Logic inside the database, security, scaling to many machines, and the differences between engines.', 'Advanced'),
    title='Databases at scale', short='Scaling databases', badge='8.3', minutes=40, added='2026-11-23',
    lead='Learn what happens when one server is not enough: partitioning big tables, replicating to read replicas, sharding across servers, the CAP theorem, and the difference between OLTP apps and OLAP warehouses.',
    desc='Scale up and scale out, caching, partitioning with pruning, replication modes and lag, failover, sharding and shard keys, the CAP theorem, OLTP and OLAP, column stores, star schemas, NoSQL and distributed SQL.',
    summary='Partitioning, replication, sharding, CAP, OLTP versus OLAP and column stores.',
    keywords=['scaling', 'partitioning', 'replication', 'sharding', 'CAP theorem', 'OLAP', 'column store'],
    recap='<p>Tune first, then cache, replicate for reads, partition big tables and shard for writes, and use column stores for analytics.</p>')
