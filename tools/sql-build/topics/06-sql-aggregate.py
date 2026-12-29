# Chapter 2.3: aggregates, GROUP BY, HAVING and the logical order of a query. Sources: sqlite.org lang_aggfunc.html
# (count, sum, total, avg, min, max, group_concat, string_agg since 3.44.0, DISTINCT in aggregates, FILTER clause),
# lang_select.html (aggregate without GROUP BY gives one row, bare columns, processing order), PostgreSQL SELECT docs.
from cvkit import fx, fxs, ladder, scene, note, deep, table, steps, eq
from sqlkit import SKit, pk, value, grid

K = SKit()

K.lesson('agg', 'Squeezing many rows into one answer', f'''
<h3>Counting the till in the evening</h3>
<p>At eight in the evening the shop closes. All day long there were individual sales, 214 of them. Now the owner does not want to read 214 receipts. She wants to know: how many were there? How much was it altogether? What was the largest? What did people spend on average?</p>
<p>Four questions, and each makes one number out of 214. Functions that do this are called aggregate functions. In the last chapters one row went in and one row came out. Now many go in, and one comes out.</p>
{table(['Function', 'Gives', 'NULLs'], [
    ['<code>COUNT(*)</code>', 'number of rows', 'counted'],
    ['<code>COUNT(col)</code>', 'number of values that are not NULL', 'skipped'],
    ['<code>COUNT(DISTINCT col)</code>', 'number of different values', 'skipped'],
    ['<code>SUM(col)</code>', 'total', 'skipped, and SUM of no values is NULL'],
    ['<code>AVG(col)</code>', 'average (mean)', 'skipped'],
    ['<code>MIN(col)</code>, <code>MAX(col)</code>', 'smallest, biggest', 'skipped'],
    ['<code>group_concat(col, sep)</code>', 'all values joined into one text', 'skipped (string_agg in PostgreSQL and SQLite 3.44+)']])}
<p>Read the right-hand column too. Every one of them except <code>COUNT(*)</code> skips what is missing. You know why from the last chapter.</p>
{K.sql('totals', """SELECT COUNT(*)              AS products,
       COUNT(DISTINCT category) AS categories,
       SUM(stock)            AS items_in_store,
       ROUND(AVG(price), 2)  AS average_price,
       MIN(price)            AS cheapest,
       MAX(price)            AS dearest
FROM products;""", title='The whole shop in one row', notes={1: 'With no GROUP BY, the whole table is one group, so exactly one row comes back.', 2: 'Each different category counted once.'})}
<p>One single row for the entire shop. Ten products in four categories, 395 pieces in the store. The average price is 540.20. Look at this number again. Is there a product that costs about 540? No. Six of them cost less than 400, and two cost more than 1,200 and pull the average upwards. An average is like the average depth of a lake. One can drown in one that is half a metre deep on average. So always look at the smallest and the largest as well.</p>
{note('An aggregate query with no GROUP BY always returns exactly one row, even when the table is empty. COUNT then gives 0 and SUM gives NULL.', 'exam')}
<h3>Counting different ones</h3>
<p>There is a small word that changes a lot. <code>COUNT(category)</code> counts how many products have a category, that is, ten. <code>COUNT(DISTINCT category)</code> counts how many different ones there are, that is, four. In a museum it is the difference between &ldquo;today 800 people came through the door&rdquo; and &ldquo;today 650 different people were there&rdquo;. Some went out for a coffee and came back. Newspapers like to mix up the two.</p>
{K.lab('l-stats', 'e', 'Order statistics', 'Return one row with two columns: <code>orders</code>, the number of orders, and <code>first_day</code>, the earliest <code>order_date</code>.', 'SELECT COUNT(*) AS orders, MIN(order_date) AS first_day FROM orders;', hint='COUNT(*) and MIN(order_date).', why='MIN works on text too, and ISO dates compare correctly.')}
<h3>The one in the middle</h3>
<p>In a street live nine families and one football star. Take the average income, and everybody in the street is a millionaire. Take the one in the middle, that is, line all ten up according to income and look at the middle, and you see how people really live here.</p>
<p>This value in the middle is called the median. In our shop the prices sorted by size are 60, 95, 120, 180, 250, 399, 699, 850, 1250 and 1499. With ten values there are two in the middle, 250 and 399, and one takes the average of these two, 324.50. The normal average was 540.20. Between the two there are more than 200 rupees, although it is about the same ten products.</p>
<p>SQLite has no ready made function for this in its basic form, PostgreSQL has <code>percentile_cont</code>. Remember the thought and not the function. When there are a few very large values, such as with incomes, prices of houses or waiting times, show the median as well. If the two lie far apart, there is a story behind it.</p>
<h3>Averages that one must not average</h3>
<p>There is a mistake that even large companies make. For each category somebody has the average price: 1149, 324.50, 515 and 92. Now they want the average of everything and take the average of these four numbers. This makes 520. The right one is 540.20.</p>
<p>Why? In electronics and stationery there are three products each, in the two others only two. In an average of averages each category counts the same, no matter how many are in it. The more unequal the piles, the more wrong the result. If one school has 20 pupils and another 900, their two averages must not simply be added and halved.</p>
<p>The rule is: always go back to the single rows or take along the total and the number of each group. The sum of the sums divided by the sum of the numbers is right. Sums and numbers may be added up further. Averages may not.</p>
''', kw=['aggregate', 'COUNT', 'SUM', 'AVG', 'MIN', 'MAX', 'COUNT DISTINCT', 'group_concat', 'string_agg'])
K.talk('agg', '''Aggregate functions take many rows and give back one answer. COUNT star counts rows, COUNT of a column counts known values, and COUNT
DISTINCT counts different values. SUM adds, AVG finds the mean, and MIN and MAX find the smallest and biggest. group_concat joins many values
into one piece of text. All of them except COUNT star skip NULLs. When a query has an aggregate but no GROUP BY, the whole table becomes one
big group, so exactly one row comes back, even from an empty table. In that case COUNT gives zero and SUM gives NULL. Think of a teacher
reading out only the class total and the class average, instead of every single mark.''')

K.lesson('groupby', 'GROUP BY: one answer per group', f'''
<h3>Sorting laundry</h3>
<p>After washing there is a mountain of laundry on the bed. Before anybody can say how many shirts Tim has, the mountain must be sorted. One pile per person. Then you count each pile. At the end you have a short list: Tim 7, Mila 9, Papa 5.</p>
<p><code>GROUP BY</code> sorts into piles, and the aggregate function counts each pile. From a mountain with 21 pieces a list with three rows has been made. One row stands for one pile and no longer for one shirt. This is the thought at which most people get stuck for a while, so take your time over it.</p>
{pk('sqgroup')}
<p>Let it sort by category first and watch each product fall into its bucket. Then choose <code>SUM(stock)</code> instead of <code>COUNT(*)</code>. The buckets remain the same. Only what one does with them has changed. Then group by &ldquo;out of stock?&rdquo; and suddenly there are only two buckets.</p>
{K.sql('grp', """SELECT category,
       COUNT(*)   AS products,
       SUM(stock) AS items,
       MAX(price) AS dearest
FROM products
GROUP BY category
ORDER BY products DESC, category;""", title='Products per category', notes={6: 'One group for each different category.', 1: 'category can be shown because it is the grouping column, the same for every row in the group.'})}
<p>There are four rows because there are four categories. In the electronics pile there are 3 products with 42 pieces altogether, and the most expensive costs 1,499. Notice that you can no longer ask what the individual products are called. They are in the pile. &ldquo;What is the name of the shirt pile?&rdquo; is not a sensible question.</p>
{steps('The golden rule of GROUP BY', [
    'After grouping, each result row stands for a whole group of rows.',
    'A column in the SELECT list must be either in GROUP BY or inside an aggregate.',
    'Otherwise the engine does not know which row’s value to show. PostgreSQL, SQL Server and MySQL (by default) refuse such a query.',
    eq('SQLite allows these bare columns and takes the value from some row of the group. Avoid relying on it')])}
<p>This is the reason for the golden rule. After sorting, a column may appear only if it is the label of the pile or if you have squeezed it together with a function. If somebody writes <code>SELECT category, name, COUNT(*)</code>, most engines rightly ask: which name out of the three should I take? SQLite does not ask. It simply takes any one, and that is more dangerous than an error message.</p>
<h3>Piles within piles</h3>
{K.sql('multi', """SELECT o.customer_id, o.status, COUNT(*) AS orders
FROM orders AS o
GROUP BY o.customer_id, o.status
ORDER BY o.customer_id, o.status;""", title='Group by two columns', notes={3: 'A group is now each different pair of customer and status.'})}
<p>You can also sort by two things. Now a pile is each pair of customer and status. Asha, customer 1, has three piles: delivered, shipped and pending, with one order each. It is as if you had sorted the laundry not only by person but also by colour. More piles, and fewer pieces in each.</p>
<p>What is not there also says something. There is no pile for customer 4. Kabir has never ordered anything. An empty pile does not exist, and therefore it does not appear, not even with a zero. If you want to see zeros, you need the next chapter but one.</p>
{K.lab('l-percat', 'm', 'Stock per category', 'Show each <code>category</code> with the column <code>total_stock</code>, the sum of stock in that category.', 'SELECT category, SUM(stock) AS total_stock FROM products GROUP BY category;', hint='GROUP BY category and SUM(stock).', why='GROUP BY makes one row per category and SUM adds the stock inside each.')}
<h3>Grouping by something that does not stand there</h3>
<p>By what one sorts into piles does not have to be a column. It can be something that you work out from it. &ldquo;Sales per month&rdquo; is the best known example. In the table there is a day, but no month. So one makes one: <code>GROUP BY strftime('%Y-%m', order_date)</code>. In our shop this gives two piles, June with 8 orders and July with 2.</p>
<p>In the same way one makes price classes out of prices, with a <code>CASE</code> that says &ldquo;cheap&rdquo;, &ldquo;medium&rdquo; and &ldquo;expensive&rdquo;, and then groups by it. Or age groups out of dates of birth. Or the first letter out of names. Each time you invent the labels of the piles yourself.</p>
<p>Look at the two numbers for the months again before you show them to anybody. June 8, July 2. Has the shop collapsed? No. The data end on 5 July. A pile that is not full yet looks like a bad month. In every report with months the last one is such a trap, and it helps to leave it out or to write &ldquo;until the 5th&rdquo; next to it.</p>
''', kw=['GROUP BY', 'group', 'bare column', 'grouping columns', 'one row per group'])
K.talk('groupby', '''GROUP BY is how you get one answer per group instead of one for the whole table. The engine puts rows that share a value into the same
bucket, and then runs the aggregate once in each bucket, so every bucket becomes one row of the result. Watch the animation drop each product
into its category bucket. There is one golden rule. Every column you show must either be a grouping column or sit inside an aggregate, because
a group has many rows and the engine must know which value to show. Most engines refuse to break this rule, while SQLite allows it and picks
a value from some row. Think of sorting laundry into piles by colour, then counting each pile.''')

K.lesson('having', 'HAVING filters groups, WHERE filters rows', f'''
<h3>The clubs in the town hall</h3>
<p>A town wants to support sports clubs. There are two conditions. Only members under 18 count. And only clubs with at least 30 such members get money.</p>
<p>The first condition concerns single people. One can check it at the door. The second concerns whole clubs. One can only check it after everybody has been counted. So there have to be two places where one checks. <code>WHERE</code> stands at the entrance and looks at single rows. <code>HAVING</code> stands at the exit and looks at finished piles.</p>
{K.sql('having', """SELECT category, COUNT(*) AS products
FROM products
WHERE stock > 0
GROUP BY category
HAVING COUNT(*) >= 2;""", title='WHERE first, HAVING later', notes={3: 'Rows first: products that are sold out never join a group.', 5: 'Groups next: only categories with 2 or more in stock products survive.'})}
<p>Go through it by hand. First the sold-out ones go out: the lunch box and the desk lamp. Then piles are made of the eight that are left. Electronics has two, stationery three, sports two, and kitchen only one, the water bottle. Then <code>HAVING</code> comes and throws out the pile with only one. Without the <code>WHERE</code> the kitchen would have had two and would have stayed in.</p>
{K.sql('bad', """SELECT category, COUNT(*)
FROM products
WHERE COUNT(*) >= 2
GROUP BY category;""", title='This fails, try it', err=True, notes={3: 'WHERE cannot use an aggregate, because the groups do not exist yet.'})}
<p>This is what happens if one asks at the wrong place. &ldquo;Misuse of aggregate&rdquo; means in plain English: you are asking the doorman how large the club is, but nobody has counted yet. Read this message carefully once. You will get it again some day.</p>
{table(['', 'WHERE', 'HAVING'], [
    ['Filters', 'single rows', 'whole groups'],
    ['Runs', 'before GROUP BY', 'after GROUP BY'],
    ['Can use aggregates', 'no', 'yes'],
    ['Example', '<code>WHERE stock &gt; 0</code>', '<code>HAVING SUM(stock) &gt; 100</code>']])}
{fxs(fx('Grouped query', '<code>SELECT g, agg(x) FROM t WHERE row_test GROUP BY g HAVING group_test ORDER BY ...;</code>', 'Clauses must be written in this order.', key=True),
     fx('Conditional count', '<code>COUNT(*) FILTER (WHERE cond)</code> or <code>SUM(CASE WHEN cond THEN 1 ELSE 0 END)</code>', 'Counts only some rows of each group. FILTER works in PostgreSQL and SQLite 3.30+.'))}
<h3>Which of the two when in doubt</h3>
<p>Sometimes both work, for example with <code>category &lt;&gt; 'Kitchen'</code>. One could throw it out before or afterwards. Then take <code>WHERE</code>. Whoever is turned away at the door does not have to be sorted. The database has less work, and the reader sees at once that it concerns single rows. <code>HAVING</code> is only for what one can know only after counting.</p>
<p>The conditional counting in the second box is a little pearl. <code>SUM(CASE WHEN status = 'delivered' THEN 1 ELSE 0 END)</code> counts only certain rows while all the others also remain in the pile. In this way you get &ldquo;orders in total&rdquo; and &ldquo;of which delivered&rdquo; next to one another in a single row.</p>
{K.lab('l-busy', 'm', 'Loyal customers', 'Show the <code>customer_id</code> and the number of orders (<code>orders</code>) for every customer with 2 or more orders.', 'SELECT customer_id, COUNT(*) AS orders FROM orders GROUP BY customer_id HAVING COUNT(*) >= 2;', hint='GROUP BY customer_id, then HAVING COUNT(*) &gt;= 2.', why='The test is on the number of orders in a group, so it belongs in HAVING.')}
''', kw=['HAVING', 'WHERE vs HAVING', 'filter groups', 'FILTER clause', 'conditional aggregation'])
K.talk('having', '''WHERE and HAVING both filter, but they filter different things at different times. WHERE tests single rows before any groups are made,
so it can never use COUNT or SUM. HAVING tests whole groups after they are made, so it can use aggregates freely. In the example, WHERE first
throws away sold out products, then the groups form, then HAVING keeps only categories with at least two products left. Try the second block,
it fails because WHERE cannot use COUNT. A neat trick is the FILTER clause or a SUM of CASE, which counts only some rows inside each group.
Think of a school picking only students who passed, then keeping only classes with ten or more of them.''')

K.lesson('order', 'The order SQL really runs in', f'''
<h3>Cooking in a different order from reading</h3>
<p>A menu says: &ldquo;Grilled salmon with potatoes and dill.&rdquo; The most important thing first. In the kitchen it goes differently. First somebody goes to the store, then potatoes are peeled, then things are cooked, and right at the end it is arranged on the plate.</p>
<p>SQL is written like a menu and carried out like cooking. You begin with <code>SELECT</code>, because this is what you are interested in. But the database begins with <code>FROM</code>.</p>
{pk('sqpipe')}
<p>This is one of the most important animations in the entire subject. Go through it slowly. The table gets smaller at every station: first the cancelled one is gone, then piles are formed, then small piles disappear, then what you want to see is chosen, then it is sorted and cut off. Change the <code>HAVING</code> to <code>COUNT(*) &gt;= 3</code> and see at which station something changes and at which one it does not.</p>
{table(['Step', 'Clause', 'What it does', 'So you can'], [
    ['1', 'FROM (and JOIN)', 'picks and combines tables', 'refer to their columns'],
    ['2', 'WHERE', 'keeps rows', 'not use aggregates or SELECT aliases yet'],
    ['3', 'GROUP BY', 'makes groups', 'only group columns survive as plain values'],
    ['4', 'HAVING', 'keeps groups', 'use aggregates'],
    ['5', 'SELECT', 'works out the result columns and aliases', 'name things with AS'],
    ['6', 'DISTINCT', 'removes duplicate rows', ''],
    ['7', 'ORDER BY', 'sorts', 'use aliases from SELECT'],
    ['8', 'LIMIT / OFFSET', 'cuts the list', '']])}
<h3>Riddles that suddenly are none</h3>
<p>With this order you can explain nearly all the odd error messages.</p>
<ul><li>Why can one not use an alias from <code>SELECT</code> in <code>WHERE</code>? Because <code>WHERE</code> comes earlier. The name tag has not been written yet.</li><li>Why does it work in <code>ORDER BY</code>? Because that comes later.</li><li>Why no <code>COUNT</code> in <code>WHERE</code>? Because there are no piles yet.</li><li>Why does <code>LIMIT</code> cut off the wrong ones without <code>ORDER BY</code>? Because before cutting nobody had sorted.</li></ul>
<p>Do not learn these four by heart. Learn the order, and you can work out the four yourself.</p>
{note('This is the logical order, which defines what a query means. The engine may physically do things in another order, for example use an index to avoid sorting, as long as the answer is the same.', 'tip')}
{scene('the monthly sales report', '<p>A manager asks for "the top 3 cities by revenue last month, only cities with more than 10 orders". Read it in the logical order: FROM orders joined to customers, WHERE the date is in last month, GROUP BY city, HAVING COUNT(*) &gt; 10, SELECT city and SUM of the amounts as revenue, ORDER BY revenue DESC, LIMIT 3. Each phrase of the request lands in exactly one clause.</p>')}
<p>Try to translate a question of your own in this way. Take the sentence apart. Where does the material come from? Which single things do not count? By what do I sort into piles? Which piles do I not want? What do I show? In which order? How many? If you can answer these seven questions, the query is already finished. Writing is then only copying.</p>
{K.lab('l-top', 'h', 'Busiest status', 'Show the <code>status</code> and number of orders (<code>n</code>) for the single most common order status.', 'SELECT status, COUNT(*) AS n FROM orders GROUP BY status ORDER BY n DESC LIMIT 1;', hint='Group by status, order by the count descending, keep 1.', why='ORDER BY can use the alias n because it runs after SELECT.')}
<h3>A question taken apart from beginning to end</h3>
<p>&ldquo;Which customers have at least two orders that were not cancelled, the most diligent at the top?&rdquo; Answer the seven questions one after the other.</p>
<p>Where does the material come from? From the orders. Which single things do not count? The cancelled ones, so <code>WHERE status &lt;&gt; 'cancelled'</code>. By what do I sort into piles? By customer. Which piles do I not want? Those with fewer than two, so <code>HAVING COUNT(*) &gt;= 2</code>. What do I show? The customer number and the count. In which order? By the count, downwards. How many? All.</p>
<p>Three rows come out: customer 1 with 3, customers 2 and 3 with 2 each. Now leave out the <code>WHERE</code> as an experiment. Suddenly customer 5 is there too. That is Sara. She has two orders, but one of them was cancelled. A single forgotten condition, and somebody is regarded as a regular customer who is not one.</p>
<p>And notice something else. Whoever has only cancelled orders would not appear with a zero here. After the <code>WHERE</code> nothing is left of them, and an empty pile does not exist. You already know this from the ferry café, further down on this page you can read how it cost a cheesecake.</p>
''', kw=['logical query processing', 'order of execution', 'FROM', 'WHERE', 'GROUP BY', 'HAVING', 'SELECT', 'ORDER BY', 'LIMIT'])
K.talk('order', '''You write SELECT first, but the engine thinks about FROM first. The logical order is FROM, then WHERE, then GROUP BY, then HAVING, then
SELECT, then DISTINCT, then ORDER BY, and finally LIMIT. Knowing this order explains the classic errors. WHERE cannot see a column alias,
because the select list has not been worked out yet. ORDER BY can use the alias, because it comes after. HAVING can use aggregates, because
the groups already exist. In the animation, change the parts and watch the table shrink at each stage. Real engines may do the work in a
cleverer physical order, but the answer must match this logical order. Think of making tea, boil, add leaves, strain, then pour.''')

K.lesson('levels', 'From intuition to research', f'''
<h3>From the laundry pile to the data cube</h3>
{ladder(
    '<p>GROUP BY sorts things into piles, the aggregate counts or adds each pile, and HAVING throws away piles you do not want.</p>',
    '<p>Grouping is done with a sort or a hash table. Engines also support ROLLUP, CUBE and GROUPING SETS (PostgreSQL, SQL Server, Oracle, MySQL has WITH ROLLUP) to get subtotals and a grand total in one query.</p>',
    '<p>Aggregates can be split for parallel work: SUM and COUNT combine easily, AVG is computed as SUM and COUNT combined at the end. MEDIAN cannot be combined so simply, which is why exact medians on huge data are expensive.</p>',
    '<p>Analytics engines use approximate aggregates such as HyperLogLog for COUNT DISTINCT on billions of rows, trading a small, known error for huge speed. Column stores keep each column separately, so SUM(price) reads only the price column.</p>')}
{deep('ROLLUP in action', '<p>In PostgreSQL, <code>SELECT category, status, SUM(qty) FROM sales GROUP BY ROLLUP (category, status)</code> returns one row per category and status, one subtotal row per category (status shown as NULL) and one grand total row. SQLite has no ROLLUP, but a UNION ALL of three grouped queries gives the same result.</p>')}
<h3>A second example: the ferry café of Hvar</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On the ferry between Split and the island of Hvar there is a small café. Ante sells coffee, sandwiches and ice cream there, on six crossings a day. The till writes down every sale: time, crossing, what, how much. In August there are 19,000 rows.</p>
<p>The owner, Mrs Kovač, asks which crossing is worth it. Ante groups by crossing and adds up the takings. The one at two in the afternoon is at the top. &ldquo;Then we&rsquo;ll put a second person there,&rdquo; she says.</p>
<p>Ante&rsquo;s sister Lucija, who studies statistics, looks at the query. &ldquo;On how many days did the two o&rsquo;clock one sail?&rdquo; On every day, 31 times. &ldquo;And the one at six in the morning?&rdquo; Only at the weekend, 9 times. She divides the takings by the number of days, <code>SUM(amount) / COUNT(DISTINCT day)</code>, and the morning one is in front. Many tired people want coffee and nobody has had breakfast. There had only been fewer mornings.</p>
<p>Then they look for the products that are not worthwhile. Ante writes <code>HAVING SUM(amount) &lt; 100</code>. Five things appear, among them the vegetable juice. Mrs Kovač wants to take it off the list. &ldquo;And which ones are not on this list at all?&rdquo; asks Lucija. Nobody has an answer. They compare with the menu. The cheesecake is missing completely. Not a single one was sold in the whole of August, and precisely for this reason it does not appear. A pile with nothing in it does not exist.</p>
<p>It turns out that the cheesecake had been sold out since 28 July and nobody had reordered it.</p>
<p>They now have two sheets of paper on the wall. On the first stands what was sold. On the second: what was not sold. Lucija says that the second one is more interesting.</p>
<h3>A wrong belief: a total is always right</h3>
<p>A total looks so final. But it is only as good as the pile over which it was formed. If a sale was entered twice by mistake, it is in there twice. If one joins two tables beforehand and in doing so rows are multiplied, the takings are suddenly three times as high. If something is missing, the total does not say so.</p>
<p>Make it a habit to print <code>COUNT(*)</code> next to every <code>SUM</code>. &ldquo;Takings 48,000 from 19,000 sales.&rdquo; If one of the two numbers is strange, one looks more closely. On its own the total would have got through.</p>
<h3>What you should take with you</h3>
<ul><li>Aggregate functions make one value out of many rows.</li><li><code>GROUP BY</code> sorts into piles. One pile is one row in the result.</li><li>After sorting you may show only the label of the pile or something squeezed together.</li><li><code>WHERE</code> checks single rows before sorting, <code>HAVING</code> checks finished piles.</li><li>The order is: FROM, WHERE, GROUP BY, HAVING, SELECT, ORDER BY, LIMIT.</li><li>Empty piles do not appear. What is missing one has to look for separately.</li><li>Next to every total print the number as well.</li></ul>
<p>Something for today: show for each customer number how many orders there are and how many of them have been delivered. Use the trick with <code>SUM(CASE ...)</code>. Then leave only those with at least one that has not been delivered yet.</p>
''', kw=['ROLLUP', 'CUBE', 'GROUPING SETS', 'hash aggregation', 'HyperLogLog', 'column store'])
K.talk('levels', '''For a child, GROUP BY makes piles, the aggregate counts each pile, and HAVING throws away the piles you do not want. At college level,
engines group using sorting or hash tables, and features like ROLLUP add subtotals and a grand total in one query. At masters level, sums
and counts can be split across many workers and joined later, and an average is just a sum and a count combined at the end, but a median
cannot be split so easily. At research level, analytics systems use clever approximate counting to handle billions of rows quickly. Think
of a census, where every district counts its people and the country simply adds the district totals.''')

K.quiz('e', 'Which function counts rows?', ['SUM(*)', 'COUNT(*)', 'TOTAL(*)', 'ROWS()'], 1, 'Count.', 'COUNT(*) counts rows.')
K.quiz('e', 'What does GROUP BY category do?', ['Sorts by category', 'Makes one group per different category', 'Removes categories', 'Counts categories'], 1, 'Buckets.', 'Rows with the same category form one group.')
K.quiz('e', 'Which clause filters groups?', ['WHERE', 'HAVING', 'ORDER BY', 'LIMIT'], 1, 'After grouping.', 'HAVING tests groups.')
K.quiz('e', 'An aggregate query with no GROUP BY returns how many rows?', ['One', 'None', 'One per row', 'It fails'], 0, 'Whole table is one group.', 'Exactly one row.')
K.quiz('m', 'Why does WHERE COUNT(*) &gt; 2 fail?', ['COUNT needs a column', 'WHERE runs before groups exist', 'Wrong spelling', 'It does not fail'], 1, 'Order.', 'Aggregates belong in HAVING.')
K.quiz('m', 'COUNT(DISTINCT city) counts', ['All rows', 'Different known cities', 'Cities including NULL', 'Rows with NULL city'], 1, 'Distinct, no NULL.', 'Different values, NULL skipped.')
K.quiz('m', 'Which runs first logically?', ['SELECT', 'WHERE', 'ORDER BY', 'HAVING'], 1, 'FROM, WHERE, ...', 'WHERE comes right after FROM.')
K.quiz('m', 'Can ORDER BY use an alias defined in SELECT?', ['Yes', 'No', 'Only in SQLite', 'Only with quotes'], 0, 'Runs after SELECT.', 'ORDER BY sees the result columns.')
K.quiz('h', 'SELECT category, name, COUNT(*) FROM products GROUP BY category is a problem because', ['name is not grouped or aggregated', 'COUNT needs a column', 'category is a keyword', 'It has no WHERE'], 0, 'Golden rule.', 'Which name of the group should be shown is undefined.')
K.quiz('h', 'SUM over zero rows returns', ['0', 'NULL', 'An error', '1'], 1, 'Nothing to add.', 'SUM of no values is NULL. COUNT gives 0.')
K.quiz('x', 'Why is an exact MEDIAN harder to parallelise than AVG?', ['MEDIAN is not standard', 'AVG combines from partial sums and counts, a median needs the whole order', 'MEDIAN skips NULLs', 'AVG is approximate'], 1, 'Combinable.', 'Partial results for AVG merge easily, a median needs all values ordered.')

K.calc('e', 'How many products are in the Electronics category?', str(value('shop', "SELECT count(*) FROM products WHERE category = 'Electronics'")), 'Count the group.',
       ['Electronics: Headphones, Phone charger, Desk lamp.', 'Count them.', eq('3')], check=value('shop', "SELECT count(*) FROM products WHERE category = 'Electronics'"))
K.calc('e', 'What is SUM(stock) over all products?', str(value('shop', 'SELECT sum(stock) FROM products')), 'Add the stock column.',
       ['40 + 150 + 25 + 0 + 12 = 227.', '30 + 60 + 8 + 0 + 70 = 168.', eq(f"227 + 168 = {value('shop', 'SELECT sum(stock) FROM products')}")], check=value('shop', 'SELECT sum(stock) FROM products'))
K.calc('m', 'What is the average price of Stationery products, to 2 decimals?', f"{value('shop', "SELECT round(avg(price), 2) FROM products WHERE category = 'Stationery'"):.2f}", 'Three products.',
       ['Prices: 120, 60, 95.', 'Sum = 275.', eq('275 / 3 ≈ 91.67')], check=value('shop', "SELECT round(avg(price), 2) FROM products WHERE category = 'Stationery'"), tol=0.005)
K.calc('m', 'How many rows does SELECT category FROM products GROUP BY category HAVING COUNT(*) &gt;= 3 return?', str(value('shop', 'SELECT count(*) FROM (SELECT category FROM products GROUP BY category HAVING count(*) >= 3)')), 'Count per category first.',
       ['Stationery 3, Kitchen 2, Electronics 3, Sports 2.', 'Keep groups with 3 or more.', eq('2 rows')], check=value('shop', 'SELECT count(*) FROM (SELECT category FROM products GROUP BY category HAVING count(*) >= 3)'))
K.calc('m', 'How many different customers have placed an order?', str(value('shop', 'SELECT count(DISTINCT customer_id) FROM orders')), 'COUNT(DISTINCT customer_id).',
       ['Customer ids in orders: 1, 2, 1, 3, 5, 7, 2, 3, 5, 1.', 'Different ones: 1, 2, 3, 5, 7.', eq('5 customers')], check=value('shop', 'SELECT count(DISTINCT customer_id) FROM orders'))
K.calc('m', 'Total quantity of items in order 101?', str(value('shop', 'SELECT sum(qty) FROM order_items WHERE order_id = 101')), 'SUM(qty) for that order.',
       ['Order 101 has 2 pencil boxes and 5 notebooks.', 'Add the quantities.', eq('2 + 5 = 7')], check=value('shop', 'SELECT sum(qty) FROM order_items WHERE order_id = 101'))
K.calc('h', 'Using WHERE stock &gt; 0, GROUP BY category, HAVING COUNT(*) &gt;= 2: how many categories remain?', str(value('shop', 'SELECT count(*) FROM (SELECT category FROM products WHERE stock > 0 GROUP BY category HAVING count(*) >= 2)')), 'Remove sold out rows first.',
       ['Sold out: Lunch box (Kitchen) and Desk lamp (Electronics).', 'In stock counts: Stationery 3, Kitchen 1, Electronics 2, Sports 2.', eq('Kitchen drops out: 3 categories')], check=value('shop', 'SELECT count(*) FROM (SELECT category FROM products WHERE stock > 0 GROUP BY category HAVING count(*) >= 2)'))
K.calc('h', 'What is SELECT SUM(price) FROM products WHERE price &gt; 5000? Answer 0 if you think 0, or type -1 for NULL.', '-1', 'No rows match.',
       ['No product costs more than 5000.', 'SUM of no values is NULL, not 0.', eq('NULL, typed -1')], check=-1 if value('shop', 'SELECT sum(price) FROM products WHERE price > 5000') is None else 0)

K.must('Aggregates', 'COUNT(*), COUNT(col), COUNT(DISTINCT col), SUM, AVG, MIN, MAX. All but COUNT(*) skip NULLs.')
K.must('No GROUP BY', 'An aggregate query without GROUP BY returns exactly one row. COUNT of nothing is 0, SUM of nothing is NULL.')
K.must('GROUP BY', 'One result row per group. Show only grouping columns or aggregates.')
K.must('WHERE vs HAVING', 'WHERE filters rows before grouping, HAVING filters groups after, and only HAVING can use aggregates.')
K.must('Logical order', 'FROM, WHERE, GROUP BY, HAVING, SELECT, DISTINCT, ORDER BY, LIMIT.')

T = K.topic(
    slug='sql-aggregate', topic='sql-aggregate', step=(2, 'Shaping results', 'sql-shape', 'Functions and CASE, the truth about NULL, and squeezing many rows into answers with GROUP BY.', 'Beginner'),
    title='Aggregates, GROUP BY and HAVING', short='GROUP BY and HAVING', badge='2.3', minutes=45, added='2026-11-23',
    lead='Count, add and average many rows at once, split them into groups, keep only the groups you want, and learn the real order in which SQL runs a query.',
    desc='COUNT, SUM, AVG, MIN, MAX, COUNT DISTINCT and group_concat, aggregates without GROUP BY, GROUP BY with one and two columns, the bare column rule, HAVING versus WHERE, FILTER, the logical processing order, ROLLUP.',
    summary='Aggregate functions, GROUP BY, HAVING versus WHERE, and the logical order of a query.',
    keywords=['aggregate', 'COUNT', 'SUM', 'AVG', 'GROUP BY', 'HAVING', 'order of execution'],
    recap='<p>Aggregates squeeze rows into one value, GROUP BY gives one value per group, HAVING filters the groups, and the logical order FROM, WHERE, GROUP BY, HAVING, SELECT, ORDER BY, LIMIT explains every rule.</p>')
