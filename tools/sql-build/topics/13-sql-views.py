# Chapter 4.3: views and common table expressions: CREATE VIEW, using and dropping views, read only views in SQLite,
# materialized views, WITH clauses with several steps, CTE versus subquery versus view versus temporary table.
# Sources: sqlite.org lang_createview.html (views are read only unless INSTEAD OF triggers exist), lang_with.html
# (ordinary CTEs, MATERIALIZED and NOT MATERIALIZED hints since 3.35.0), lang_createtable.html (TEMP tables),
# postgresql.org sql-createview.html (simple views are automatically updatable), sql-creatematerializedview.html.
from cvkit import fx, fxs, ladder, scene, note, deep, table, steps, eq
from sqlkit import SKit, pk, value, grid

K = SKit()

SPEND = """SELECT o.customer_id, SUM(oi.qty * p.price) AS total
FROM orders o
JOIN order_items oi ON oi.order_id = o.id
JOIN products p ON p.id = oi.product_id
WHERE o.status <> 'cancelled'
GROUP BY o.customer_id"""

K.lesson('views', 'Views: a saved query with a name', f'''
<h3>The window in the wall of the bakery</h3>
<p>In some bakeries there is a window between the shop and the bakehouse. Whoever stands in the shop sees the baker, the oven and the bread that is just coming out. The window does not contain any bread itself. If the baker takes a loaf away, it is gone from the window at the same moment. And from the shop one does not see everything. The store room and the office with the bills lie outside the frame.</p>
<p>A view is such a window. It has a name, it has a frame, and it shows what is happening behind it right now. It does not own a single row.</p>
<p>The reason why one builds windows is usually a question that keeps coming back. The boss wants to know every Monday how much each customer has spent. The query for it goes over three tables, it is ten lines long, and in it there is an easily forgotten condition: cancelled orders do not count. The first person writes it down correctly. The second copies it. The third writes it from memory and forgets the condition. Now there are two different figures in the meeting, and half an hour goes by with the question of which one is right.</p>
{fxs(fx('Make a view', '<code>CREATE VIEW name AS SELECT ... ;</code>', 'Only the query is stored, not the rows.', key=True),
     fx('Remove a view', '<code>DROP VIEW IF EXISTS name;</code>', 'The underlying tables are untouched.'))}
<p>You write <code>CREATE VIEW name AS</code>, and behind it comes a perfectly normal <code>SELECT</code>. More is not needed. From then on you use the name wherever otherwise the name of a table would stand.</p>
{K.sql('view', f"""CREATE VIEW customer_spend AS
{SPEND};

SELECT c.name, s.total
FROM customer_spend s JOIN customers c ON c.id = s.customer_id
ORDER BY s.total DESC;""", title='Save the spending query once, use it like a table', notes={1: 'The view stores this SELECT, not its result.', 10: 'Now the view joins like any table.'})}
<p>The first command creates the window and does not answer anything. The database has only made a note of the text of the query. In the second command <code>customer_spend</code> stands in the <code>FROM</code>, as if it were a table with two columns. It is joined to the customers, sorted and shown. Ravi is in front with 3697.</p>
<p>Look at how short the second query is. The three joins, the multiplication and the condition about the cancelled orders have disappeared behind the name. Whoever reads the second query understands at once what it is about. And whoever wants to know what exactly &ldquo;spend&rdquo; means looks it up in one single place.</p>
<h3>The window shows the present</h3>
{K.sql('viewlive', f"""CREATE VIEW low_stock AS
SELECT name, stock FROM products WHERE stock < 20;

SELECT * FROM low_stock;
UPDATE products SET stock = 5 WHERE name = 'Notebook';
SELECT * FROM low_stock;""", title='A view always shows the current data', notes={4: 'Lunch box, Desk lamp, Headphones and Football.', 6: 'Notebook now has stock 5, and the view includes it straight away.'})}
<p>Between the two identical queries something happened: the notebook was reduced to 5 pieces. The first answer has four rows, the second has five. Nobody touched the view.</p>
<p>That is because the database runs the saved query again each time. This is the strength and at the same time the price. The strength is that the answer is never out of date. The price is that a slow query does not become any faster because it has got a name. If the ten lines need twenty seconds, then the short name needs twenty seconds as well.</p>
{table(['Why people use views', 'Example'], [
    ['Hide a long query behind a short name', 'SELECT * FROM customer_spend'],
    ['Give each team only the columns it needs', 'a view of employees without the salary column'],
    ['Keep one definition of a business rule', 'what counts as an active customer, written once'],
    ['Keep old programs working after a table changes', 'a view with the old table name and old column names']])}
<h3>Moving behind the window</h3>
<p>The last line of the table deserves a story. A company has one table of customers with a column <code>name</code>. Twelve programs read from it. Now the name is to be split into first name and surname.</p>
<p>Without a view all twelve programs have to be changed on the same evening. With a view it goes differently. The new table gets a new name and two columns. Then one creates a view that has the old name and joins the two parts together again. The twelve programs notice nothing. They look through the window, and behind it the furniture has been moved.</p>
<p>After that one can change one program after another, in peace. When the last one has switched over, the window is taken out.</p>
<h3>Views on views, and where it becomes dark</h3>
<p>One can build a view on a view. The spending view is used by a view for good customers, and this one by a view for the good customers of the month. Two storeys are still pleasant.</p>
<p>With five storeys nobody knows any more what is being calculated down there. A harmless looking query with one line sets off five big joins, and three of them are not needed at all. When it becomes slow, somebody has to go down floor by floor to find the reason. A good rule of thumb is: at most two, and the lower one should be something that has a real meaning in the company.</p>
{note('In SQLite a view is read only: you cannot INSERT, UPDATE or DELETE through it unless you add INSTEAD OF triggers (chapter 8.1). PostgreSQL and MySQL allow changes through simple views on one table.', 'tip')}
{K.lab('l-view', 'e', 'A view of cheap products', 'Create a view <code>cheap</code> holding the <code>name</code> and <code>price</code> of products under 200. Then select every row from the view.',
"""CREATE VIEW cheap AS SELECT name, price FROM products WHERE price < 200;
SELECT * FROM cheap;""", hint='CREATE VIEW cheap AS SELECT ..., then SELECT * FROM cheap.', why='The view runs its saved query when you select from it.')}
''', kw=['view', 'CREATE VIEW', 'DROP VIEW', 'saved query', 'virtual table', 'read only view', 'updatable view'])
K.talk('views', '''Some questions get asked again and again, like how much money each customer has spent. A view stores that query under a name, so afterwards you
can select from it as if it were a table. Only the query is saved, not the rows, so each time you use the view the engine runs the query again on
the current data. Change a product's stock and the low stock view shows the change at once. Teams use views to hide long queries, to show each
group only the columns it may see, and to keep one agreed definition of a business rule. In SQLite a view is read only. Think of a saved search in
your email app, which shows the latest matching messages each time you open it.''')

K.lesson('cte', 'WITH: common table expressions', f'''
<h3>The recipe with interim results</h3>
<p>A good recipe for lasagne does not consist of a single sentence. It says: first the sauce. Then the béchamel. Then layer both with the pasta. Each part has a name, and later in the text one simply says &ldquo;the sauce&rdquo; without explaining again how it is made.</p>
<p>Now imagine the same recipe in one sentence, the way nested subqueries read: layer pasta with what you get when you let what you get when you fry onions with minced meat simmer with tomatoes. It is correct. Nobody wants to cook from it.</p>
<p><code>WITH</code> turns the second form into the first. Each step gets a name, stands at the top, and the steps are read from top to bottom. This is what the clumsy term common table expression stands for, and everyone just says CTE.</p>
{pk('sqcte')}
<p>Go through the animation slowly and look at each interim result. First the total for each customer. Then only those who are above the limit. Then the names. Change the limit to 3000 and watch which step changes. The first remains the same, because it knows nothing about the limit. This is exactly the point: each step has one task.</p>
{K.sql('cte', f"""WITH spend AS (
  {SPEND.replace(chr(10), chr(10) + '  ')}
),
big AS (
  SELECT customer_id, total FROM spend WHERE total >= 2000
)
SELECT c.name, b.total
FROM big b JOIN customers c ON c.id = b.customer_id
ORDER BY b.total DESC;""", title='Two named steps, then the answer', notes={1: 'Step 1: total per customer.', 10: 'Step 2 reads step 1 by its name.', 12: 'The final query reads step 2.'})}
<p>The first step is called <code>spend</code>, the second is called <code>big</code>, and <code>big</code> reads from <code>spend</code>, as though it were a table. Between two steps there is a comma. The word <code>WITH</code> stands only once at the very beginning. After the last step there is no comma, and then the real query begins. These two commas are where nearly every first attempt fails.</p>
<p>After the semicolon both names are forgotten. In the next command there is no <code>spend</code> any more. This is the difference to a view. The view is a jar in the cupboard with a label. The step is the bowl on the worktop which is washed up after cooking.</p>
<h3>Comparing each with its own group</h3>
{K.sql('cteavg', """WITH cat AS (
  SELECT category, AVG(price) AS avg_price
  FROM products GROUP BY category
)
SELECT p.name, p.category, p.price, ROUND(cat.avg_price) AS category_avg
FROM products p JOIN cat ON cat.category = p.category
WHERE p.price > cat.avg_price
ORDER BY p.category;""", title='Products priced above their own category’s average', notes={2: 'One average per category.', 7: 'Each product is compared with the average of its own category.'})}
<p>This is one of the most useful patterns in the whole of SQL. The question is: which products cost more than is usual in their own category. For this one needs two things side by side that do not live in one table, the single price and the average of the group.</p>
<p>The step <code>cat</code> works out one average for each category. After that each product is joined with the average of its category, and in the end the comparison remains. The desk lamp for 1250 is above 1149. The pencil box for 120 is above 92. If one compared all products with one single average, only electronics would remain, because there everything is expensive. The comparison within the group is the fairer one.</p>
<p>You have already seen this question in the chapter on subqueries, there with a query inside that ran again for each row. Both ways lead to the same rows. This one reads better.</p>
<h3>From the inside out to top down</h3>
{steps('Turning a nested subquery into a CTE', [
    'Find the innermost subquery in FROM.',
    'Move it to the top: <code>WITH step1 AS ( that subquery )</code>.',
    'Replace it in the main query with the name step1.',
    'Repeat for the next level. The query now reads top to bottom instead of inside out.'])}
<p>Do this once with a query of your own that is nested. You will notice two things. First, you have to find a name for each step. If you cannot think of a good name, the step often does two things at once and should be split. Second, you can now check each step on its own. Just replace the last query by <code>SELECT * FROM spend</code> and look at what comes out. With nested brackets this is laborious, here it is one line.</p>
<p>When a number is wrong, this is how one finds the reason within minutes. One looks at the first step, then at the second, and at one of them one says: aha.</p>
{K.lab('l-cte', 'm', 'Busy customers by name', 'Using a CTE named <code>n</code> that counts orders per <code>customer_id</code>, show the <code>name</code> and order count <code>orders</code> of customers with 2 or more orders.',
"""WITH n AS (SELECT customer_id, COUNT(*) AS orders FROM orders GROUP BY customer_id)
SELECT c.name, n.orders FROM n JOIN customers c ON c.id = n.customer_id WHERE n.orders >= 2;""", hint='WITH n AS (SELECT customer_id, COUNT(*) AS orders FROM orders GROUP BY customer_id) then join customers.', why='The CTE does the counting, the main query adds names and filters.')}
<h3>Checking an interim result</h3>
<p>The greatest advantage of the steps shows itself when a number is wrong. Say the boss is certain that Ravi has spent more than 3697. In a nested query you now have to take brackets apart. With <code>WITH</code> you leave everything as it is and only change the last query: <code>SELECT * FROM spend WHERE customer_id = 2</code>. You see Ravi&rsquo;s total in the first step. If it is right there, the mistake lies further down. If it is wrong there, it lies further up.</p>
<p>You can go further and look at Ravi&rsquo;s single order lines. In doing so you find that he has another order that was cancelled or that has not been entered yet. In nine out of ten cases the query is right and somebody has a different idea of what counts. This too can be cleared up much more quickly if there is a step with a name to which both can point with a finger.</p>
''', kw=['CTE', 'WITH', 'common table expression', 'named step', 'readability', 'nested subquery'])
K.talk('cte', '''A common table expression, or CTE, is like a view that lives for just one statement. You write WITH, a name, and a query in brackets, before the
main SELECT. The main query, and any later CTE, can read it by that name. This turns a long, nested query into a short list of named steps that you
read from top to bottom. In the animation, the first step adds up spending per customer, the second keeps the big spenders, and the last step adds
their names. Change the spending limit and watch each step work again. Think of a recipe that says first boil the rice, then fry the onions, then
mix them, instead of one long sentence.''')

K.lesson('compare', 'CTE, subquery, view or temporary table', f'''
<h3>Note, sticky label, window or photograph</h3>
<p>You need the telephone number of the plumber. If you need it only now, you keep it in your head while you are dialling. If you need it during the whole conversation, you write it on a slip of paper that later goes into the bin. If the whole family needs it again and again, it gets a fixed place on the kitchen wall.</p>
<p>For interim results in SQL it is the same. The question is always how long it is needed and by how many.</p>
{table(['Tool', 'Lives for', 'Stores rows', 'Use it when'], [
    ['Subquery', 'one spot in one query', 'no', 'a small inner step used once'],
    ['CTE (WITH)', 'one statement', 'usually no', 'a long query reads better as named steps'],
    ['View', 'until dropped', 'no', 'many queries or people need the same logic'],
    ['Temporary table', 'until the connection closes', 'yes', 'a big result is reused by several statements'],
    ['Materialized view', 'until dropped, refreshed on demand', 'yes', 'a slow report that may be a little out of date']])}
<p>Read the second column first, the one with the lifetime. It decides most cases by itself. A subquery lives in one place. A CTE lives for one command. A temporary table lives until you hang up. A view lives until somebody pulls it down.</p>
<p>The third column contains the second question. Only the temporary table really stores rows. The others are texts that are carried out when needed.</p>
{K.sql('temp', """CREATE TEMP TABLE june AS
SELECT * FROM orders WHERE order_date LIKE '2025-06%';

SELECT status, COUNT(*) AS n FROM june GROUP BY status;
SELECT COUNT(DISTINCT customer_id) AS buyers FROM june;""", title='A temporary table reused by two queries', notes={1: 'The rows are copied once into a table that disappears when the connection closes.', 4: 'Both queries read the stored copy.'})}
<p>The orders from June are fetched once and put down. After that two different questions are asked, and both read what has been put down. With small tables you do not notice any difference. If fetching takes three minutes, you wait three minutes once instead of twice.</p>
<p>And the numbers are certain to match. If between the two questions a new June order came in, the temporary table does not know about it. Both answers belong to the same moment. With a view the second answer could already contain one order more.</p>
<p>Nobody else sees this table, not even if they are connected to the same database at the same time. Two colleagues can each have a table called <code>june</code> without getting in each other&rsquo;s way.</p>
<h3>The photograph of the window</h3>
<p>There is also something in between. A view always shows the present but has to calculate each time. A table is fast but knows only the past. A materialized view is a photograph of the window, hung up on the wall. Whoever looks at it sees a picture at once. How old the picture is depends on when it was last taken.</p>
{scene('the morning sales dashboard', '<p>A retail chain shows managers yesterday’s sales by store on a dashboard. The query scans millions of rows and takes a minute. The team stores it as a materialized view and refreshes it at 6 every morning. Opening the dashboard now takes a fraction of a second, and nobody minds that it ignores sales from the last few hours.</p>')}
<p>For yesterday&rsquo;s sales a photograph from six in the morning is perfect. Yesterday does not change any more. For the question of how many seats are still free on the flight the same photograph would be a disaster.</p>
<p>So before building such a photograph ask one question of the person who is going to look at it: how old may this number be. The answer is hardly ever &ldquo;no time at all&rdquo;. Most people say an hour or a day, and with this the choice is already made. Then write the time at which the picture was taken next to it. A number with &ldquo;as at 6:00&rdquo; is honest. The same number without it will be mistaken for the present by somebody.</p>
{note('SQLite and PostgreSQL 12+ accept <code>WITH x AS MATERIALIZED (...)</code> or <code>NOT MATERIALIZED</code> to ask the planner to compute a CTE once or to fold it into the main query. Without the hint the planner decides.', 'tip')}
<h3>A small decision guide</h3>
<p>Start with the CTE. For most queries it is the right thing, it leaves nothing behind and it can be read well.</p>
<p>If you notice that you have copied the same CTE into a third query, it wants to become a view. If the calculation is slow and you need the result several times in one session, make a temporary table. And only if many people wait for the same slow answer each day do you need the photograph with a fixed time.</p>
{K.lab('l-temp', 'm', 'A temporary list of big orders', 'Create a temporary table <code>big_lines</code> with every row of <code>order_items</code> whose <code>qty</code> is at least 3. Then show how many rows it has, as <code>n</code>.',
"""CREATE TEMP TABLE big_lines AS SELECT * FROM order_items WHERE qty >= 3;
SELECT COUNT(*) AS n FROM big_lines;""", hint='CREATE TEMP TABLE big_lines AS SELECT ... WHERE qty >= 3', why='The temporary table stores the copied rows, and COUNT(*) counts them.')}
''', kw=['temporary table', 'TEMP TABLE', 'materialized view', 'REFRESH', 'CTE vs view', 'MATERIALIZED hint'])
K.talk('compare', '''Subqueries, CTEs, views and temporary tables all give a name or a home to an in between result, and they differ in how long they live. A
subquery lives in one spot of one query. A CTE lives for one statement. A view lives until you drop it, but stores only the query. A temporary table
really stores rows, and disappears when your connection closes, which is useful when several statements reuse the same big result. A materialized
view stores the result too, and is refreshed when you ask, which makes slow reports fast at the cost of being a little out of date. Think of the
difference between a sticky note, a page in a notebook, and a printed report on the notice board.''')

K.lesson('levels', 'From intuition to research', f'''
<h3>The window, seen from four floors</h3>
{ladder(
    '<p>A view is a saved question with a name. A CTE is a named step inside one big question.</p>',
    '<p>Views give logical data independence: programs read the view, and the tables behind it can change. CTEs make long queries readable and let one step be reused several times in the same statement.</p>',
    '<p>The planner usually inlines views and CTEs into the main query, as if you had typed the subquery. Updatable views need a clear mapping from each view row to one base row. CTEs may be computed once and reused when that is cheaper.</p>',
    '<p>Keeping materialized views fresh without recomputing them from scratch is incremental view maintenance, a long running research area. Systems such as Materialize and features like Oracle fast refresh update only the rows affected by each change.</p>')}
{deep('Security through views', '<p>In server databases you can GRANT SELECT on a view without granting it on the table behind it. An analyst can then read <code>employees_public</code>, which leaves out salary and phone number, but cannot read the full employees table. Chapter 8.2 covers GRANT and row level security.</p>')}
<h3>A second example: the choir festival in Tartu</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Every summer Liis organises a small choir festival in Tartu. There are 31 choirs, seven stages and a database with four tables: choirs, singers, performances and stages.</p>
<p>Three groups constantly want something from her. The stage managers want to know who sings on their stage next. The kitchen wants to know how many people will come to eat each day. The press wants a list of the choirs with the country and the number of singers, but by no means the telephone numbers.</p>
<p>In the first year Liis answered every message by hand. For the kitchen she counted the singers of all choirs performing that day. On the second day she was in a hurry and forgot that one choir was performing twice, and 44 people were counted double. The kitchen threw away a lot of soup.</p>
<p>This year she builds three windows. <code>stage_plan</code> joins performances, stages and choirs and sorts by time. <code>meals_per_day</code> has two steps with <code>WITH</code>: the first fetches each choir only once per day, the second adds up the singers. The name of the first step is <code>choirs_that_day</code>, and just because she had to find this name, she noticed the mistake of last year. <code>press_list</code> contains three columns and nothing else.</p>
<p>On the third day it rains. Stage 4 is closed, five performances move to other stages. Liis changes five rows in the table <code>performances</code>. A minute later the stage managers see the new plan, and she did not have to inform anybody.</p>
<p>Her helper Karl suggests taking a photograph of the meals list each night, so that it opens faster. Liis measures it. The query takes a fifteenth of a second. So she leaves it. One does not have to make something faster that nobody is waiting for.</p>
<p>At the end of the week the press asks for the average age of the singers. The column exists in the table, but not in the window. Liis thinks about it and says no. This is the second task of a window: it shows something, and at the same time it determines what is not shown.</p>
<h3>A wrong belief: &ldquo;a view makes the query fast&rdquo;</h3>
<p>This is probably said in every office at some time. &ldquo;We have made a view out of it, now it is quicker.&rdquo; It really was quicker, namely to type.</p>
<p>The database does the same work as before. It takes the saved text, puts it into your query and carries out both together. Sometimes it can even leave out parts that are not needed. But it has not calculated anything in advance.</p>
<p>If you want speed, there are other ways, and each has a price. An index helps with finding, you will read about it in chapter 7.1. A materialized view helps with calculating, but it grows old. A view helps the human being, and this is a good enough reason.</p>
<h3>What you should take with you</h3>
<ul><li>A view is a saved query with a name. It always shows the current state and does not own any rows.</li><li>It puts a rule that everybody needs in one place, and it hides what not everybody should see.</li><li>A CTE with <code>WITH</code> gives names to the steps of a single query. After the semicolon they are gone.</li><li>If you cannot find a name for a step, it is probably doing two things.</li><li>A temporary table really stores the rows, for you alone and until you disconnect.</li><li>A materialized view is a photograph. Always write next to it when it was taken.</li></ul>
<p>Something for today: think of a question that is asked in your family or at work again and again, for example who has which day off or what is still in the freezer. Decide whether for this a window, a note or a photograph on the wall would be the right thing, and how old the answer may be.</p>
''', kw=['logical data independence', 'view inlining', 'incremental view maintenance', 'GRANT on view', 'materialize'])
K.talk('levels', '''Time for the ladder. For a beginner, a view is a saved question and a CTE is a named step in one big question. At college level, views give data
independence, so programs read the view while the tables behind it can change. At masters level, the planner usually folds views and CTEs into the
main query as if you had typed the subquery yourself. At research level, people study how to keep materialized views fresh by updating only the rows
that changed, called incremental view maintenance. Think of a newspaper that prints a corrections box instead of reprinting the whole paper.''')

K.quiz('e', 'A view stores', ['A copy of the rows', 'A saved query', 'An index', 'A backup'], 1, 'Only the query.', 'The rows are computed when you read it.')
K.quiz('e', 'A CTE starts with the word', ['VIEW', 'WITH', 'TEMP', 'USING'], 1, 'With.', 'WITH name AS (query).')
K.quiz('e', 'After a base table changes, a normal view shows', ['The old data', 'The current data', 'An error', 'Nothing'], 1, 'Runs again.', 'The saved query runs on current data.')
K.quiz('e', 'How long does a CTE live?', ['Forever', 'One statement', 'One day', 'Until DROP'], 1, 'One statement.', 'It vanishes when the statement ends.')
K.quiz('m', 'Which really stores rows?', ['View', 'CTE', 'Temporary table', 'Subquery'], 2, 'A table.', 'A temporary table stores rows until the connection closes.')
K.quiz('m', 'Can a later CTE read an earlier one in the same WITH?', ['No', 'Yes', 'Only in PostgreSQL', 'Only with RECURSIVE'], 1, 'Chain.', 'Each CTE can use those defined before it.')
K.quiz('m', 'In SQLite, UPDATE on a view without INSTEAD OF triggers', ['Works', 'Fails, views are read only', 'Updates the view only', 'Drops the view'], 1, 'Read only.', 'SQLite views are read only.')
K.quiz('m', 'A materialized view is fresh', ['Always', 'As of its last refresh', 'Never', 'Only on Mondays'], 1, 'Refresh.', 'It stores a result that must be refreshed.')
K.quiz('m', 'Which gives a team access to some columns only?', ['A view of those columns', 'A CTE', 'A temporary table', 'An index'], 0, 'Lasting and shareable.', 'Grant access on a view that lists only those columns.')
K.quiz('h', 'What does NOT MATERIALIZED ask the planner to do with a CTE?', ['Store it on disk', 'Fold it into the main query', 'Drop it', 'Refresh it'], 1, 'Inline.', 'It asks for the CTE to be inlined.')
K.quiz('x', 'Updating a materialized view by touching only changed rows is called', ['Vacuum', 'Incremental view maintenance', 'Normalization', 'Sharding'], 1, 'Incremental.', 'Incremental view maintenance avoids a full recompute.')

spend = SPEND.replace('\n', ' ')
nbig = value('shop', f'SELECT count(*) FROM ({spend}) WHERE total >= 2000')
top = value('shop', f'SELECT max(total) FROM ({spend})')
asha = value('shop', f'SELECT total FROM ({spend}) WHERE customer_id = 1')
K.calc('e', 'How many customers have spent at least 2000 (cancelled orders left out)?', str(nbig), 'Read the spend step.',
       ['Work out the total per customer.', 'Keep totals of 2000 or more.', eq(f'{nbig} customers')], check=nbig)
K.calc('e', 'What is Asha’s total spend (orders 101, 103, 110)?', str(asha), 'qty × price for each line.',
       ['101: 2 × 120 + 5 × 60 = 540.', '103: 1 × 250 + 3 × 180 = 790. 110: 1 × 850 = 850.', eq(f'540 + 790 + 850 = {asha}')], check=asha)
K.calc('m', 'What is the largest total in customer_spend?', str(top), 'The top row.',
       ['Compute every customer total.', 'Take the biggest.', eq(f'{top}')], check=top)
nlow = value('shop', 'SELECT count(*) FROM products WHERE stock < 20')
nlow2 = value('shop', 'SELECT count(*) FROM products WHERE stock < 20', setup="UPDATE products SET stock = 5 WHERE name = 'Notebook';")
K.calc('m', 'The view low_stock shows products with stock under 20. How many rows does it show before and after Notebook drops to 5? Give the after count.', str(nlow2), 'The view reruns.',
       [f'Before: {nlow} rows.', 'Notebook now has stock 5, under 20.', eq(f'{nlow} + 1 = {nlow2}')], check=nlow2)
nabove = value('shop', 'WITH cat AS (SELECT category, AVG(price) AS a FROM products GROUP BY category) SELECT count(*) FROM products p JOIN cat ON cat.category = p.category WHERE p.price > cat.a')
K.calc('m', 'How many products cost more than the average of their own category?', str(nabove), 'Compare each with its category.',
       ['Stationery average 91.67: Pencil box, Geometry set. Kitchen 324.5: Lunch box.', 'Electronics 1149.33: Headphones, Desk lamp. Sports 515: Football.', eq(f'{nabove} products')], check=nabove)
june = value('shop', "SELECT COUNT(DISTINCT customer_id) FROM orders WHERE order_date LIKE '2025-06%'")
K.calc('m', 'How many different customers ordered in June 2025?', str(june), 'Distinct customer ids.',
       ['June orders are 101 to 108.', 'Their customers: 1, 2, 3, 5, 7.', eq(f'{june} customers')], check=june)
big3 = value('shop', 'SELECT count(*) FROM order_items WHERE qty >= 3')
K.calc('h', 'How many order lines have qty of at least 3?', str(big3), 'Scan the qty column.',
       ['Lines with qty 5, 3, 10, 4 and 3.', 'Count them.', eq(f'{big3} lines')], check=big3)
K.calc('h', 'A report reads a materialized view refreshed at 06:00. A sale happens at 09:30. At 10:00, how many hours of sales is the view missing?', '4', 'Since the refresh.',
       ['The view holds data up to 06:00.', 'From 06:00 to 10:00 is 4 hours.', eq('4 hours')], check=4)

K.must('View', 'CREATE VIEW stores a query under a name. It shows current data each time. Read only in SQLite.')
K.must('CTE', 'WITH name AS (query) names a step for one statement. Later steps and the main query can read it.')
K.must('Temporary table', 'CREATE TEMP TABLE stores rows until the connection closes, good for reuse.')
K.must('Materialized view', 'Stores the result, fast to read, as fresh as its last REFRESH. PostgreSQL, Oracle, SQL Server indexed views.')
K.must('Choosing', 'Subquery for once, CTE for readable steps, view for shared logic, temp table or materialized view for reused heavy results.')

T = K.topic(
    slug='sql-views', topic='sql-views', step=(4, 'Building and changing data', 'sql-make', 'Create your own tables with types and rules, change rows safely, and name steps with views and CTEs.', 'Intermediate'),
    title='Views and CTEs: naming your queries', short='Views and CTEs', badge='4.3', minutes=35, added='2026-11-23',
    lead='Save a query as a view, break a long query into named WITH steps, and choose between subqueries, CTEs, views, temporary tables and materialized views.',
    desc='CREATE VIEW and DROP VIEW, live views, read only views in SQLite, WITH and several CTEs, rewriting nested subqueries, temporary tables, materialized views and refresh, MATERIALIZED hints.',
    summary='Views, CTEs, temporary tables and materialized views.',
    keywords=['view', 'CTE', 'WITH', 'temporary table', 'materialized view'],
    recap='<p>A view is a saved query, a CTE is a named step for one statement, a temporary table stores rows for one connection, and a materialized view stores a result until refreshed.</p>')
