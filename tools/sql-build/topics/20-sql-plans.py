# Chapter 7.2: query plans and tuning: the query optimizer, EXPLAIN QUERY PLAN in SQLite and EXPLAIN / EXPLAIN ANALYZE
# elsewhere, join algorithms (nested loop, hash, merge), join order, statistics and ANALYZE, sargable predicates, keyset
# pagination versus OFFSET, the N+1 query problem, and a tuning routine.
# Sources: sqlite.org eqp.html (EXPLAIN QUERY PLAN output: SCAN, SEARCH, COVERING INDEX, USE TEMP B-TREE, AUTOMATIC
# INDEX), optoverview.html (nested loop joins, automatic indexes), queryplanner-ng.html (NGQP), lang_analyze.html
# (sqlite_stat1), postgresql.org using-explain.html (cost, rows, EXPLAIN ANALYZE, hash and merge joins),
# Selinger et al. 1979 "Access Path Selection in a Relational Database Management System" (System R optimizer).
from cvkit import fx, fxs, ladder, scene, note, deep, table, steps, eq
from sqlkit import SKit, pk, value, grid

K = SKit()

K.lesson('explain', 'Asking the optimizer: EXPLAIN QUERY PLAN', f'''
<h3>The taxi driver and the route</h3>
<p>You get into a taxi and say: &ldquo;To the station, please.&rdquo; You do not say which streets. The driver looks at the time, thinks of the building site at the bridge and chooses a route. Another driver might take a different one. In the end both arrive at the station.</p>
<p>In SQL you are the passenger. You say what you want and not how it is done. The part of the database that chooses the way is called the optimizer or planner. For one single query with three tables there are dozens of possible ways, and the quickest can be a thousand times faster than the slowest. All give the same result.</p>
<p>Usually you need not worry about this. But if a journey takes two hours, you would like to know which way the driver took. <code>EXPLAIN</code> is the question to the driver before the journey: which way are you going to take?</p>
{pk('sqplan')}
<p>Look at the plan in the animation without an index, and then switch the two indexes on. The query remains the same, and each line of the plan changes. Then type in a query of your own.</p>
{table(['Plan line in SQLite', 'Meaning'], [
    ['SCAN t', 'read every row of t'],
    ['SCAN t USING COVERING INDEX i', 'read all of index i, which is smaller than the table'],
    ['SEARCH t USING INDEX i (col=?)', 'jump into index i, then fetch matching rows'],
    ['SEARCH t USING INTEGER PRIMARY KEY (rowid=?)', 'jump straight to rows by their key'],
    ['USE TEMP B-TREE FOR ORDER BY', 'sort the result in a temporary structure'],
    ['AUTOMATIC COVERING INDEX', 'build a throwaway index for this one query'],
    ['SCALAR SUBQUERY, CORRELATED SCALAR SUBQUERY', 'an inner query run once, or once per outer row']])}
<p>For a start two words are enough. <code>SCAN</code> means going through everything. <code>SEARCH</code> means jumping to the place. If you see <code>SCAN</code> with a table of ten rows, there is nothing wrong with it. If you see it with ten million, you have probably found the reason.</p>
<p>The third thing to look out for is <code>USE TEMP B-TREE</code>. It means that the database has to put something aside in order to sort it. With small amounts nobody notices. With large ones this is often the most expensive part.</p>
{K.sql('eqp', """EXPLAIN QUERY PLAN
SELECT c.name, COUNT(*) AS orders
FROM customers c JOIN orders o ON o.customer_id = c.id
GROUP BY c.id
ORDER BY orders DESC;""", title='Read a plan from the top', notes={3: 'One table is scanned, the other is reached by key or a temporary index.', 5: 'Sorting by a computed count always needs a temporary B-tree.'})}
<p>Read the plan from the top to the bottom. First all the orders are gone through. For each order one jumps to the customer by the key. Then the result is grouped with the help of an intermediate sorting, and at the end sorted once more by the number.</p>
<p>The interesting thing is the first line. In the query <code>customers</code> stands in front, but the plan begins with the orders. The database has turned the order round. It is allowed to do this, because with an inner join it makes no difference to the result.</p>
{note('PostgreSQL and MySQL write EXPLAIN, and EXPLAIN ANALYZE also runs the query and reports real row counts and times. SQL Server shows graphical execution plans. The ideas are the same.', 'tip')}
<h3>Reading a plan aloud</h3>
<p>At first a plan looks like a secret language. It helps to translate each line into a sentence with a person in it. <code>SCAN orders</code> becomes &ldquo;somebody goes through all the orders&rdquo;. <code>SEARCH customers USING INTEGER PRIMARY KEY</code> becomes &ldquo;and for each one reaches straight for the customer&rdquo;. <code>USE TEMP B-TREE FOR ORDER BY</code> becomes &ldquo;and at the end puts everything on the table and sorts it&rdquo;.</p>
<p>Then ask of each sentence: how often does this happen. This is the question that really counts. The first line is carried out once. The second one is carried out for each row of the first. If the first line produces 10 rows, it does not matter much what the second one does. If it produces two million, each tiny thing in the second line is done two million times.</p>
<p>So look for the line that is carried out often and is a <code>SCAN</code> at the same time. A walk through everything, repeated for every row, is the most expensive combination there is. Everything else can wait. Whoever tries to improve all the lines at once usually spends their time on something that hardly costs anything.</p>
''', kw=['query optimizer', 'query planner', 'EXPLAIN QUERY PLAN', 'EXPLAIN ANALYZE', 'SCAN', 'SEARCH', 'TEMP B-TREE'])
K.talk('explain', '''SQL says what you want, not how to get it. A part of the engine called the query optimizer decides how, choosing which index to use, which table to
read first and whether to sort. EXPLAIN QUERY PLAN shows that choice without running the query. Each line names a step. SCAN means read every row,
SEARCH means jump in through an index, and USE TEMP B TREE means sort the result. In the animation, type a query or pick one, switch indexes on and off,
and read the real plan SQLite chooses. PostgreSQL and MySQL have EXPLAIN and EXPLAIN ANALYZE, which also shows real timings. Think of a taxi app that
plans the route before the driver sets off.''')

K.lesson('joins', 'How joins are executed', f'''
<h3>Three ways of matching socks</h3>
<p>In the washing basket lie fifty single socks, and next to it on the bed lie another fifty. You want to find the pairs.</p>
<p>The first way: take a sock from the basket, go through all on the bed until the right one comes, take the next. With fifty that is annoying, but it works. If the socks on the bed were already sorted by colour, you would reach for the right place at once.</p>
<p>The second way: spread the socks from the bed out in drawers, one drawer for each colour. Then take one after the other out of the basket and open only the right drawer. The spreading out costs time once, afterwards it goes quickly.</p>
<p>The third way: sort both piles by colour and lay them next to each other. Then go along with both hands at the same time.</p>
{table(['Algorithm', 'How it works', 'Good when'], [
    ['Nested loop', 'for each row of the outer table, look up matching rows in the inner table', 'the inner table has an index on the join column'],
    ['Hash join', 'build a hash table of the smaller input, then probe it with each row of the other', 'big unsorted inputs, equality joins (PostgreSQL, MySQL 8, SQL Server)'],
    ['Merge join', 'sort both inputs on the key, then walk them side by side', 'inputs already sorted, for example by an index']])}
<p>These are the three algorithms, and the names say what is done. Nested loop is the first, a loop within a loop. Hash join is the one with the drawers. Merge join is the one with the two sorted piles.</p>
<p>None is the best. It depends on how many socks there are and whether something is already sorted. This is precisely why there is an optimizer.</p>
{K.sql('nl', """EXPLAIN QUERY PLAN
SELECT p.name, oi.qty
FROM order_items oi JOIN products p ON p.id = oi.product_id;""", title='SQLite uses nested loops', notes={3: 'Scan order_items, and for each line jump to its product by primary key.'})}
<p>SQLite is small and always uses the first way. The plan shows it: <code>SCAN oi</code> is the hand that takes one line after the other, <code>SEARCH p</code> is the reach for the right product. Because <code>products</code> has its primary key, the reaching is quick.</p>
<h3>When no order exists</h3>
{K.sql('auto', """CREATE TABLE visits (customer_id INTEGER, page TEXT);
INSERT INTO visits VALUES (1, 'home'), (2, 'cart'), (1, 'cart');
EXPLAIN QUERY PLAN
SELECT c.name, v.page FROM customers c JOIN visits v ON v.customer_id = c.id;""", title='No useful index: the plan still finds a way', notes={4: 'The plan either scans visits and looks up customers by key, or builds an automatic index when that is cheaper. Either way, an index on visits(customer_id) would remove the guesswork.'})}
<p>The new table <code>visits</code> has no index at all. The database nevertheless finds a clever way. It goes through the visits and looks up the customers, because with the customers there is an order. The other way round it would have had to go through all visits for each customer.</p>
<p>If there is no index on either side, SQLite sometimes builds one just for this query and throws it away afterwards. Then you read <code>AUTOMATIC INDEX</code> in the plan. It is a friendly hint. The database is telling you: I am building this each time anew, you could do it once for good.</p>
{steps('Cost of a nested loop join', [
    'Outer table with N rows, inner table with M rows.',
    'Without an index: each outer row scans the inner table.',
    'With an index on the inner join column: each outer row does about log M steps.',
    eq('N × M without an index, about N × log M with one')])}
<p>Put in numbers. With 10,000 customers and 1,000,000 orders, going through everything means ten thousand million comparisons. With an index on the join column there are about 10,000 times 20, that is 200,000. The factor between them is fifty thousand. It is the difference between a blink of an eye and a night.</p>
<p>From this follows a simple rule that covers most cases: put an index on each foreign key. The primary key gets one by itself, the foreign key does not in most databases, and it is used in nearly every join.</p>
''', kw=['nested loop join', 'hash join', 'merge join', 'join order', 'automatic index', 'join algorithm'])
K.talk('joins', '''A join is a question, and the engine has several ways to answer it. A nested loop join takes each row of one table and looks up matches in the
other, which is fast when the inner table has an index on the join column. A hash join builds a hash table from the smaller input and probes it with the
other, which suits big unsorted tables. A merge join sorts both sides and walks them together. SQLite uses nested loops and can build a temporary index
when none exists, which is a hint that you should create one. The optimizer also chooses which table drives the loop. Think of matching socks, by
picking one and searching the pile, or by sorting both piles first.''')

K.lesson('stats', 'Statistics and the cost based optimizer', f'''
<h3>Guessing how many people are coming</h3>
<p>Someone who cooks for a village festival has to estimate. Two hundred? Eight hundred? The estimate decides whether one cooks in pots or rents a field kitchen. If one is off by ten people, nobody notices. If one is off by a factor of ten, the evening is ruined, even though everybody did good work.</p>
<p>The optimizer is in the same position. Before it begins, it has to guess how many rows come out of each step. If it expects five, it takes the simple loop. If it expects five million, it takes the drawers. So that it does not have to guess blindly, it keeps statistics.</p>
{K.sql('analyze', """CREATE INDEX idx_status ON orders(status);
ANALYZE;
SELECT tbl, idx, stat FROM sqlite_stat1 WHERE tbl = 'orders';""", title='ANALYZE gathers statistics', notes={2: 'Reads the tables and indexes and stores summaries.', 3: 'stat holds the row count and the average rows per distinct key, for example 10 3.'})}
<p><code>ANALYZE</code> goes through the tables and writes down a few key figures. <code>10 3</code> means: there are ten orders, and to each status there belong three on average. If somebody asks for one status, the optimizer expects about three rows.</p>
{table(['Engine', 'Gather statistics', 'See estimates and reality'], [
    ['SQLite', 'ANALYZE, or PRAGMA optimize', 'EXPLAIN QUERY PLAN'],
    ['PostgreSQL', 'ANALYZE (autovacuum runs it automatically)', 'EXPLAIN ANALYZE: estimated rows versus actual rows'],
    ['MySQL', 'ANALYZE TABLE', 'EXPLAIN ANALYZE (8.0.18+)'],
    ['SQL Server', 'UPDATE STATISTICS, automatic by default', 'actual execution plan']])}
<p>The word average is the weak spot. Suppose out of a million orders 999,000 are delivered and 200 pending. On average a status then has hundreds of thousands. For &ldquo;pending&rdquo; this estimate is completely wrong. Larger servers therefore keep a more precise picture, with a list of the most frequent values and how they are spread out. SQLite manages with less.</p>
{scene('the report that got slow overnight', '<p>A sales report ran in one second for months, then suddenly took two minutes. A bulk import had added millions of rows, but the statistics still described the old, small table. The optimizer kept choosing a nested loop that was perfect for a few rows. Running ANALYZE gave it fresh numbers, it switched to a hash join, and the report was fast again.</p>')}
<p>This story happens in every company sooner or later. The clue is that nobody has changed the query. If something becomes slow overnight, and the text is the same as yesterday, then the data have changed or the estimate of them.</p>
{note('When estimated and actual row counts in EXPLAIN ANALYZE differ by a factor of 10 or more, look at statistics first. Bad estimates are the most common cause of bad plans.', 'tip')}
<h3>Estimate and reality side by side</h3>
<p>With PostgreSQL and MySQL <code>EXPLAIN ANALYZE</code> really carries out the query and writes two numbers next to each step: expected and actual. This is the most valuable piece of information there is when looking for the reason.</p>
<p>Go from the inside to the outside and look for the first place at which the two numbers lie far apart. If it expected 1 and got 80,000, everything that follows was planned on a wrong basis. That is where one starts. All the oddities further out are only consequences.</p>
<p>But be careful with commands that change something. <code>EXPLAIN ANALYZE DELETE ...</code> really does delete. For such a thing one puts a transaction around it and takes everything back.</p>
''', kw=['cost based optimizer', 'statistics', 'ANALYZE', 'sqlite_stat1', 'cardinality estimate', 'System R', 'Selinger'])
K.talk('stats', '''Most optimizers are cost based. For each possible plan they estimate how many rows every step will return, add up a cost, and pick the cheapest. The
idea comes from IBM's System R research in nineteen seventy nine. Those estimates rely on statistics about the data, such as how many rows a table has
and how many rows share each value. ANALYZE gathers these statistics. If they go stale, for example after a big import, the optimizer can choose a plan
that was right for a small table and terrible for a large one. Think of a delivery company planning routes with last year's traffic map.''')

K.lesson('tuning', 'Writing queries the optimizer can help', f'''
<h3>Asking so that the other can answer quickly</h3>
<p>You ask at the archive: &ldquo;Give me all the letters whose date, if one leaves out the day, is June 2025.&rdquo; The archivist has to take each letter in their hand, cover the day with a finger and look. You could also have said: &ldquo;Give me all from the 1st to the 30th of June.&rdquo; The letters are sorted by date. They go to the drawer and bring the pile.</p>
<p>Both questions mean the same. The second one fits the order that already exists. There is an unwieldy word for this, sargable, made up from &ldquo;search argument able&rdquo;. It means a condition with which an index can be searched.</p>
{table(['Slow pattern', 'Faster rewrite'], [
    ["WHERE substr(order_date, 1, 7) = '2025-06'", "WHERE order_date >= '2025-06-01' AND order_date < '2025-07-01'"],
    ['WHERE price * 1.18 > 1000', 'WHERE price > 1000 / 1.18'],
    ['SELECT * when you need two columns', 'name the columns, which may allow a covering index'],
    ['LIMIT 10 OFFSET 100000', 'keyset paging: WHERE id > last_seen_id ORDER BY id LIMIT 10'],
    ['one query per customer inside a loop in the app', 'one query with a JOIN or IN for all customers']])}
{K.sql('sarg', """CREATE INDEX idx_date ON orders(order_date);
EXPLAIN QUERY PLAN SELECT id FROM orders WHERE substr(order_date, 1, 7) = '2025-06';
EXPLAIN QUERY PLAN SELECT id FROM orders WHERE order_date >= '2025-06-01' AND order_date < '2025-07-01';""", title='Same rows, different plans', notes={2: 'A function on the column: the index cannot be searched.', 3: 'A plain range on the column: SEARCH using idx_date.'})}
<p>Look at the difference of a single word: once <code>SCAN</code>, once <code>SEARCH</code>. In the first query each date has to go through the function <code>substr</code> before it can be compared. In the second the column stands there naked, with a beginning and an end.</p>
<p>Notice too how the end is written: <code>&lt; '2025-07-01'</code> and not <code>&lt;= '2025-06-30'</code>. If there are times of day with it, then &ldquo;30 June, 14:00&rdquo; is greater than &ldquo;2025-06-30&rdquo; and would be lost. The spelling with &ldquo;smaller than the first of the next month&rdquo; is always right, also in February.</p>
<h3>Turning pages without counting again from the front</h3>
{K.sql('keyset', """SELECT id, order_date FROM orders ORDER BY id LIMIT 3 OFFSET 6;
SELECT id, order_date FROM orders WHERE id > 106 ORDER BY id LIMIT 3;""", title='OFFSET paging versus keyset paging', notes={1: 'OFFSET still walks past the first 6 rows. On page 10,000 that is a lot of wasted reading.', 2: 'Keyset paging remembers the last id shown and jumps straight there.'})}
<p>Both queries bring the same page. With <code>OFFSET 6</code> the database fetches nine rows and throws away the first six. With page 10,000 it fetches a hundred thousand and throws nearly all of them away. This is as though you were reading a novel from the first page again every evening to get to your bookmark.</p>
<p>The second one remembers where one had stopped, with number 106, and jumps there. Page 10,000 is as quick as page 2. The price: one can only go forwards and backwards, not to &ldquo;page 734&rdquo;. For an endless list on the telephone this is no disadvantage at all, since nobody jumps there anyway.</p>
<p>There is even a second advantage. If a new row is added at the front while someone is turning pages, with <code>OFFSET</code> everything slips by one, and an entry appears twice. With the bookmark this does not happen.</p>
<h3>Going to the shop fifty one times</h3>
{scene('the N+1 problem', '<p>A web page lists 50 customers with their order counts. The code runs one query for the customers, then one more query per customer: 51 queries, each with network delay. Rewriting it as one query with a JOIN and GROUP BY returns the same page in a single round trip. ORM tools make this mistake easy, and most offer eager loading to avoid it.</p>')}
<p>Think of shopping. You could write down everything that is missing and go once. Or you go for the milk, come home, see that eggs are missing, and go again. Each of the trips is short. The time is lost on the way.</p>
<p>This mistake is so frequent because one does not see it in the program. There stands a harmless loop: for each customer, show the number of orders. That behind it a query is started each time can only be seen in the log of the database. If you see the same query fifty times in a row there with a different number each time, you have found it.</p>
{K.lab('l-sarg', 'm', 'June orders, the sargable way', 'Show the <code>id</code> of every order placed in June 2025 using a range on <code>order_date</code>, not a function.',
"""SELECT id FROM orders WHERE order_date >= '2025-06-01' AND order_date < '2025-07-01';""", hint="order_date >= '2025-06-01' AND order_date < '2025-07-01'", why='ISO dates sort as text in date order, so a range works and an index on order_date can be searched.')}
{K.lab('l-keyset', 'm', 'The next page', 'Orders are shown 3 per page in id order. The last id on the current page was 104. Show the <code>id</code> and <code>status</code> of the next page using keyset paging.',
"""SELECT id, status FROM orders WHERE id > 104 ORDER BY id LIMIT 3;""", hint='WHERE id > 104 ORDER BY id LIMIT 3', why='The next page starts right after the last id seen.', ordered=True)}
{K.lab('l-nplus', 'h', 'Fix the N+1', 'Replace one query per customer with one query: show every customer’s <code>name</code> and number of orders as <code>orders</code>, including customers with none.',
"""SELECT c.name, COUNT(o.id) AS orders FROM customers c LEFT JOIN orders o ON o.customer_id = c.id GROUP BY c.id;""", hint='LEFT JOIN orders and GROUP BY the customer.', why='One round trip replaces nine.')}
<h3>A sheet of paper before and after</h3>
<p>When you try to make something faster, write down four things: the query, the time before, what you changed and the time after. Change only one thing at a time. If you add an index and rewrite the condition at the same time, you do not know afterwards which of the two helped, and you keep both, although one of them only costs.</p>
<p>Measure several times. The first run is often slower, because the data have to come from the disk. The second time they are already in the memory. If you compare the first run before with the second run after, you congratulate yourself on an improvement that does not exist.</p>
<p>And measure with realistic amounts. With ten rows each query is fast. A copy of the real table, or an invented one with a million rows, shows the truth. With <code>WITH RECURSIVE</code> from chapter 6.2 you can produce such a table in a few seconds.</p>
<p>Finally decide beforehand when you will stop. &ldquo;The page should be there in under half a second&rdquo; is a goal. &ldquo;As fast as possible&rdquo; is none, and with it one easily spends a week on the last hundredth of a second that nobody will ever notice.</p>
''', kw=['sargable', 'query tuning', 'keyset pagination', 'OFFSET', 'N+1 problem', 'SELECT star', 'rewrite'])
K.talk('tuning', '''Many slow queries are fixed with small rewrites. A condition the engine can answer through an index is called sargable. Wrapping the column in a
function, such as taking the first seven characters of a date, hides it from the index, while a plain date range lets the engine search. Name only the
columns you need. For paging, OFFSET still walks past every skipped row, so on deep pages remember the last id and ask for ids after it. And watch for
the N plus one problem, where an app runs one query per item in a loop instead of one join for all of them. Think of buying all your groceries in one trip
instead of one trip per item.''')

K.lesson('levels', 'From intuition to research', f'''
<h3>From the taxi driver to System R</h3>
{ladder(
    '<p>The database decides how to run your query. EXPLAIN shows its plan, and you can help with indexes and simple conditions.</p>',
    '<p>Read plans for scans, searches and sorts. Know nested loop, hash and merge joins. Keep statistics fresh. Write sargable predicates and avoid N+1 query patterns.</p>',
    '<p>Optimizers enumerate join orders with dynamic programming (System R) or rule based search spaces (Volcano and Cascades, Graefe 1993 to 1995). Cardinality estimation errors grow with each join and are the main source of bad plans (Leis et al., "How Good Are Query Optimizers, Really", VLDB 2015).</p>',
    '<p>Research explores learned optimizers and learned cardinality estimators, adaptive query processing that changes plan mid flight, and worst case optimal join algorithms for many way joins.</p>')}
{deep('Why join order matters so much', '<p>Joining 3 tables of 1,000, 1,000,000 and 10 rows: starting with the 10 row table and reaching the others by index touches a few thousand rows. Starting with the million row table and nesting the others without indexes can touch billions. For n tables there are n! orders, so optimizers prune the search with dynamic programming and heuristics.</p>')}
<h3>A second example: the theatre box office in Namur</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Élise looks after the computers of a small theatre in Namur. The box office complains: the overview of the evening takes nine seconds, and in front of the counter there is a queue. &ldquo;The computer is too old,&rdquo; says the box office manager, Benoît, and has already got an offer for a new one.</p>
<p>Élise asks him for ten minutes. First she looks for the slow query. In the log there is not one slow query. There are 412 quick ones, one for each seat in the hall. Each takes twenty thousandths of a second including the way. Together this makes a bit more than eight seconds.</p>
<p>She rewrites it as a single query with a <code>LEFT JOIN</code> from seats to tickets. That is now one query, and it takes 1.4 seconds. Better, but strange for 412 rows.</p>
<p>So she looks at the plan. It says <code>SCAN tickets</code>. In the table there are all tickets from the last eleven years, 900,000 of them. The condition reads <code>date(starts_at) = '2026-11-14'</code>. The function wraps up the column, and the index that exists on <code>starts_at</code> is lying around unused. She writes a range from midnight to midnight. Now the plan says <code>SEARCH</code>, and the time is so short that the display shows 0.</p>
<p>Benoît does not believe it at first and presses the button five times. Then he asks what the new computer would have done. Élise calculates: perhaps half the time, so four and a half seconds instead of nine. For two thousand euros.</p>
<p>She writes the two causes on a piece of paper that is hung up in the office. &ldquo;Do not ask once for each seat. Do not wrap up the date.&rdquo; No more is needed for most cases.</p>
<h3>A wrong belief: &ldquo;whoever writes the tables in the right order gets a faster query&rdquo;</h3>
<p>This advice comes from very old times and still goes around. &ldquo;The smallest table has to stand in front.&rdquo; With today&rsquo;s optimizers the order in which you write inner joins hardly matters. You saw it in the first plan: the database turned it round by itself.</p>
<p>What does matter are three other things. Are there indexes on the columns that you join and filter by. Are the statistics up to date. Do the columns stand naked in the condition. If you look after these three, the optimizer usually finds a better order than you do.</p>
<h3>What you should take with you</h3>
<ul><li>You say what you want. The optimizer chooses the way, and <code>EXPLAIN</code> shows it.</li><li><code>SCAN</code> reads everything, <code>SEARCH</code> jumps, <code>TEMP B-TREE</code> means additional sorting.</li><li>There are three ways of joining. Which one is good depends on the amount and on what is already sorted.</li><li>Put an index on each foreign key.</li><li>If something becomes slow overnight without a change, look at the statistics first.</li><li>Write conditions so that the column stands alone, turn pages with a bookmark, and do not ask once for each row.</li></ul>
<p>Something for today: pick any query from an earlier chapter, write <code>EXPLAIN QUERY PLAN</code> in front of it in the playground, and say aloud in one sentence what each line means. After five plans you will read them like a shopping list.</p>
''', kw=['join ordering', 'dynamic programming', 'Cascades', 'cardinality estimation', 'learned optimizer', 'adaptive query processing'])
K.talk('levels', '''Here is the ladder. For a beginner, the database decides how to run your query, and EXPLAIN shows the plan. At college level, read plans for scans and
sorts, know the three join algorithms, keep statistics fresh and write sargable conditions. At masters level, optimizers search join orders with dynamic
programming, and errors in row estimates grow with every join. At research level, people build optimizers that learn from past queries and adapt plans
while they run. Think of a sat nav that learns which roads are busy at which hour.''')

K.quiz('e', 'Which part of the engine chooses how to run a query?', ['The parser', 'The optimizer', 'The disk', 'The client'], 1, 'Planner.', 'The query optimizer picks the plan.')
K.quiz('e', 'In a SQLite plan, SCAN means', ['Jump through an index', 'Read every row', 'Sort', 'Join'], 1, 'Every row.', 'A full scan.')
K.quiz('e', 'EXPLAIN QUERY PLAN', ['Runs the query twice', 'Shows the plan without running it', 'Deletes the plan', 'Creates indexes'], 1, 'Shows.', 'It only describes the plan.')
K.quiz('e', 'USE TEMP B-TREE FOR ORDER BY means', ['An index sorted it', 'A temporary sort was needed', 'An error', 'No sorting'], 1, 'Temporary.', 'No index gave the order, so it sorts.')
K.quiz('m', 'A hash join suits', ['Tiny tables with indexes', 'Big unsorted inputs with equality conditions', 'Range conditions only', 'No joins'], 1, 'Hash.', 'Build a hash table of one input, probe with the other.')
K.quiz('m', 'Which join algorithm does SQLite use?', ['Hash join', 'Merge join', 'Nested loop', 'All three'], 2, 'Loops.', 'SQLite uses nested loops, with automatic indexes when useful.')
K.quiz('m', 'ANALYZE', ['Runs every query', 'Gathers statistics for the optimizer', 'Checks syntax', 'Backs up data'], 1, 'Statistics.', 'Fresh numbers give better estimates.')
K.quiz('m', "WHERE substr(order_date, 1, 7) = '2025-06' is", ['Sargable', 'Not sargable', 'Invalid', 'A join'], 1, 'Function on column.', 'Rewrite as a date range.')
K.quiz('m', 'Keyset paging uses', ['OFFSET', 'WHERE id > last_id ORDER BY id LIMIT n', 'RANDOM()', 'GROUP BY'], 1, 'Remember the last key.', 'It jumps straight to the next page.')
K.quiz('h', 'The N+1 problem is', ['A math error', 'One query per item instead of one query for all', 'A missing index', 'A NULL bug'], 1, 'Many round trips.', 'Replace the loop with one join.')
K.quiz('x', 'Which 1979 system introduced cost based join ordering?', ['Ingres', 'System R', 'Oracle 2', 'PostgreSQL'], 1, 'IBM.', 'Selinger et al., System R.')

K.calc('e', 'Outer table 1,000 rows, inner table 1,000 rows, no index. How many row pairs does a nested loop compare?', '1000000', 'N × M.',
       ['Each outer row scans the inner table.', 'That is 1,000 comparisons per outer row.', eq('1,000 × 1,000 = 1,000,000')], check=1000 * 1000)
K.calc('e', 'Same tables, with an index on the inner join column (about 10 steps per lookup). About how many steps?', '10000', 'N × log M.',
       ['Each outer row does one index lookup.', 'log₂ 1,000 ≈ 10.', eq('1,000 × 10 = 10,000')], check=10000)
K.calc('m', 'A page shows 20 rows. Page 500 with LIMIT 20 OFFSET n. What is n?', '9980', '(page − 1) × size.',
       ['Pages before page 500: 499.', 'Each page has 20 rows.', eq('499 × 20 = 9,980')], check=499 * 20)
K.calc('m', 'With OFFSET 9980 LIMIT 20, how many rows does the engine walk past before returning results?', '9980', 'It reads and discards them.',
       ['OFFSET does not jump.', 'It produces and throws away the skipped rows.', eq('9,980 rows wasted')], check=9980)
K.calc('m', 'A page lists 50 customers and runs one extra query per customer. How many queries in total?', '51', 'N + 1.',
       ['1 query for the list.', '50 queries, one per customer.', eq('1 + 50 = 51')], check=51)
K.calc('m', 'Each query costs 2 ms of network delay. How much delay does fixing the N+1 above save?', '100', 'Queries saved × delay.',
       ['Before: 51 queries. After: 1 query.', '50 queries saved.', eq('50 × 2 = 100 ms')], check=100)
st = value('shop', "SELECT stat FROM sqlite_stat1 WHERE idx = 'idx_status'", setup='CREATE INDEX idx_status ON orders(status); ANALYZE;')
K.calc('h', f'After ANALYZE, sqlite_stat1 says "{st}" for idx_status. The first number is the row count. What is the average number of rows per status, the second number?', st.split()[1], 'Rows ÷ distinct statuses, rounded up.',
       ['10 orders.', '4 distinct statuses: delivered, shipped, cancelled, pending.', eq(f'10 ÷ 4 = 2.5, stored as {st.split()[1]}')], check=int(st.split()[1]))
K.calc('h', 'How many possible join orders exist for 5 tables (left deep, any order)?', '120', 'n factorial.',
       ['Choose the first of 5, then 4, and so on.', 'Multiply.', eq('5! = 5 × 4 × 3 × 2 × 1 = 120')], check=120)

K.must('Optimizer', 'SQL says what, the optimizer decides how. EXPLAIN QUERY PLAN or EXPLAIN shows its choice.')
K.must('Plan words', 'SCAN reads all rows, SEARCH jumps by index, COVERING INDEX skips the table, TEMP B-TREE sorts.')
K.must('Joins', 'Nested loop wants an index on the inner column, hash join suits big equality joins, merge join suits sorted inputs.')
K.must('Statistics', 'Cost based optimizers need fresh statistics. Run ANALYZE after big changes.')
K.must('Rewrites', 'Sargable ranges instead of functions on columns, keyset instead of deep OFFSET, one join instead of N+1 queries.')

T = K.topic(
    slug='sql-plans', topic='sql-plans', step=(7, 'Performance and transactions', 'sql-perf', 'How indexes and query plans make queries fast, and how transactions keep data correct when many people work at once.', 'Advanced'),
    title='Query plans and tuning', short='Query plans', badge='7.2', minutes=40, added='2026-11-23',
    lead='Read what the optimizer plans to do with EXPLAIN, understand join algorithms and statistics, and rewrite slow queries so indexes can help.',
    desc='The query optimizer, EXPLAIN QUERY PLAN and EXPLAIN ANALYZE, SCAN, SEARCH, covering index and temp B-tree, nested loop, hash and merge joins, join order, ANALYZE and statistics, sargable conditions, keyset pagination, the N+1 problem.',
    summary='Reading query plans, join algorithms, statistics and rewriting slow queries.',
    keywords=['query plan', 'EXPLAIN', 'optimizer', 'hash join', 'ANALYZE', 'sargable', 'N+1'],
    recap='<p>The optimizer picks the plan, EXPLAIN shows it, statistics guide it, and sargable conditions let indexes do their job.</p>')
