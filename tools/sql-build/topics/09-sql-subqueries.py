# Chapter 3.3: subqueries: scalar, IN and NOT IN, EXISTS and NOT EXISTS, correlated subqueries, derived tables in
# FROM, subqueries in SELECT, ANY and ALL in other engines. Sources: sqlite.org lang_expr.html (scalar subquery takes
# the first row, EXISTS, IN with subquery), lang_select.html (subqueries in FROM), PostgreSQL docs 9.23 (ANY, ALL).
from cvkit import fx, fxs, ladder, scene, note, deep, table, steps, eq
from sqlkit import SKit, pk, value, grid

K = SKit()

K.lesson('scalar', 'A query inside a query', f'''
<h3>The question before the question</h3>
<p>&ldquo;Bring everybody who is taller than the average.&rdquo; You cannot begin with that. First you have to measure everybody and calculate the average. Only then can you go round again and compare. The task contains a second task.</p>
<p>In SQL you may write this smaller question into the larger one, in brackets. It is called a subquery. The database answers the inner one first, puts the result in its place, and then goes on as if you had written a number there yourself.</p>
{K.sql('above', """SELECT name, price
FROM products
WHERE price > (SELECT AVG(price) FROM products)
ORDER BY price;""", title='Products above the average price', notes={3: f"The subquery returns one value, the average ({value('shop', 'SELECT round(avg(price), 1) FROM products')}). The outer WHERE compares every price with it."})}
<p>Cover the bracket with your thumb and write 540.2 above it. Then it says <code>WHERE price &gt; 540.2</code>, and you know that from chapter 1.3. Why not write the number down right away? Because tomorrow another product will be added. Then the average is different, and your number is out of date. The bracket calculates anew every time.</p>
<h3>In the list too</h3>
{K.sql('inselect', """SELECT name, price,
       price - (SELECT AVG(price) FROM products) AS above_average
FROM products
ORDER BY above_average DESC
LIMIT 3;""", title='A subquery in the SELECT list', notes={2: 'The same average is subtracted from every price.'})}
<p>Wherever a single value fits, a subquery that provides a single value also fits. Here the average is subtracted from every price. The headphones are 958.80 above it. The strange number for the football, 309.79999…, comes from the way in which computers store decimal places. A <code>ROUND</code> around it makes it presentable.</p>
<p>A subquery of this kind is called scalar. The word means nothing more than: one value, neither a list nor a table.</p>
{note('If a scalar subquery returns more than one row, SQLite quietly uses the first row, while PostgreSQL and SQL Server raise an error. Make sure a scalar subquery can only return one row, for example with an aggregate or a key lookup.', 'warn')}
<h3>How to build one</h3>
<p>Never begin with the whole thing. Write the inner question by itself first and run it. Is it right? One single value? Then put brackets round it and build the outer one around it. If the result is strange, take the inner one out again and look at it on its own.</p>
<p>It is like a set of Russian dolls. Whoever paints them paints each one separately and only puts them into one another at the end.</p>
{K.lab('l-max', 'e', 'The most expensive product', 'Show the <code>name</code> of the product whose price equals the highest price, using a subquery.', 'SELECT name FROM products WHERE price = (SELECT MAX(price) FROM products);', hint='WHERE price = (SELECT MAX(price) FROM products).', why='The inner query finds the top price, the outer query finds who has it. Ties would all be returned.')}
<h3>What if nothing comes back, or too much</h3>
<p>A scalar subquery promises one value. Two things can go wrong with this.</p>
<p>It finds nothing. <code>SELECT price FROM products WHERE price &gt; 5000</code> has no row. As a subquery it then supplies <code>NULL</code>, and you know from chapter 2.2 what follows. Each comparison with it is unknown, and the outer query comes back empty. No error, simply nothing. So if a query suddenly brings nothing, run the inner one on its own first.</p>
<p>It finds several. &ldquo;Who earns more than the salary of department 2?&rdquo; Which salary? There are three. PostgreSQL, MySQL and SQL Server stop with an error message, &ldquo;more than one row returned&rdquo;. SQLite does not. It takes the first one that it happens to find and carries on calculating. This is the kind clerk once again, and here kindness is dangerous.</p>
<p>You protect yourself against it by asking for one value on purpose. <code>MAX(salary)</code>, <code>MIN(salary)</code>, <code>AVG(salary)</code> always give exactly one. Or the condition contains the primary key, then there can be at most one. If neither of the two is the case, stop for a moment. As a rule the question itself is then not clear yet.</p>
''', kw=['subquery', 'nested query', 'scalar subquery', 'inner query', 'outer query', 'above average'])
K.talk('scalar', '''A subquery is a query inside brackets inside another query. It lets you answer two step questions in one go. To find products that cost more
than the average, the inner query works out the average, and the outer query compares every product with it. When a subquery gives back exactly
one value, it is called a scalar subquery, and you can use it anywhere a single value fits, in WHERE, in the select list, or inside a sum. Be
careful that it really returns one row. SQLite quietly takes the first row if there are more, while PostgreSQL raises an error. Think of asking
a friend for the class average before deciding who scored above it.''')

K.lesson('in', 'IN and NOT IN with a list from a query', f'''
<h3>The list at the door</h3>
<p>At the entrance to a concert there is somebody with a list. Your name is on it, or it is not. Where the list comes from does not matter to them. Perhaps somebody wrote it by hand. Perhaps it was printed ten minutes ago from the bookings.</p>
<p><code>IN</code> compares with a list. Up to now you had written it yourself, <code>IN ('Sports', 'Kitchen')</code>. Now you let a query write it.</p>
{K.sql('in', """SELECT name
FROM customers
WHERE id IN (SELECT customer_id FROM orders WHERE status = 'pending');""", title='Customers with a pending order', notes={3: 'The inner query returns a list of ids. IN keeps customers whose id is in that list.'})}
<p>First the inner one: which customer numbers have an open order? Those are 2 and 1. Then the outer one: who are they? Asha and Ravi. Two simple questions, one after the other.</p>
<p>Could one do the same thing with a join? Yes. But if somebody has two open orders, a join would list them twice. With <code>IN</code> everybody appears at most once. Either you are on the list or you are not. How often you are on it does not matter.</p>
{K.sql('notin', """SELECT name
FROM customers
WHERE id NOT IN (SELECT customer_id FROM orders);""", title='Customers who never ordered', notes={3: 'Safe here only because orders.customer_id never holds NULL in this data.'})}
<p>The opposite, <code>NOT IN</code>, finds those who are missing from the list. And here the trap from chapter 2.2 is waiting. If there is only one single illegible name on the list, a NULL, then nobody gets in any more.</p>
{note('Remember the NULL trap from chapter 2.2: if the subquery list contains even one NULL, NOT IN returns no rows at all. NOT EXISTS, in the next lesson, does not have this problem.', 'warn')}
{table(['Operator', 'True when', 'Engines'], [
    ['<code>x IN (subquery)</code>', 'x equals some value in the list', 'all'],
    ['<code>x NOT IN (subquery)</code>', 'x equals no value, and the list has no NULL', 'all'],
    ['<code>x &gt; ANY (subquery)</code>', 'x is bigger than at least one value', 'PostgreSQL, MySQL, SQL Server, Oracle (not SQLite)'],
    ['<code>x &gt; ALL (subquery)</code>', 'x is bigger than every value', 'PostgreSQL, MySQL, SQL Server, Oracle (not SQLite)']])}
<h3>When is what better</h3>
<p>A rule of thumb. If you only want to check whether there is something in another table, take <code>IN</code> or <code>EXISTS</code>. If you want to see something from the other table, a name, a date, take a join. &ldquo;Which customers have ordered?&rdquo; is checking. &ldquo;Which customers have ordered, and when?&rdquo; is seeing.</p>
{K.lab('l-in', 'm', 'Products someone bought', 'Show the <code>name</code> of every product that appears in at least one order line, using IN.', 'SELECT name FROM products WHERE id IN (SELECT product_id FROM order_items);', hint='id IN (SELECT product_id FROM order_items).', why='IN checks membership in the list the subquery returns. Duplicates in the list do not repeat rows.')}
<h3>More expensive than all of them</h3>
<p>&ldquo;Which products are more expensive than every sports article?&rdquo; For this there are the words <code>ALL</code> and <code>ANY</code> in many databases: <code>price &gt; ALL (SELECT price FROM products WHERE category = 'Sports')</code>. SQLite does not have them, and one can do without them easily.</p>
<p>Whoever is taller than all the children in a class is taller than the tallest. So it is sufficient to compare with one single value: <code>price &gt; (SELECT MAX(price) FROM products WHERE category = 'Sports')</code>. The most expensive sports article is the football at 850, and two products remain, the headphones and the desk lamp.</p>
<p>With &ldquo;more expensive than at least one&rdquo; you take the <code>MIN</code> instead. Say the sentence aloud before you write. &ldquo;Than all&rdquo; means the largest, &ldquo;than any one&rdquo; means the smallest. This little translation is asked for in many examinations, and at the same time it makes the query easier to read.</p>
''', kw=['IN subquery', 'NOT IN subquery', 'ANY', 'ALL', 'membership', 'list subquery'])
K.talk('in', '''A subquery can return a whole column, a list of values, and IN checks whether a value is in that list. Customers with a pending order are customers
whose id appears in the list of customer ids from pending orders. NOT IN finds the opposite, such as customers who never ordered. Remember the trap
from the NULL chapter, if the list holds even one NULL, NOT IN returns nothing at all, so be careful when the inner column can be empty. Other engines
also offer ANY and ALL, for tests like bigger than every value in a list, but SQLite does not have them. Think of a guest list at a wedding gate,
IN means your name is on the list.''')

K.lesson('exists', 'EXISTS and correlated subqueries', f'''
<h3>Going from door to door</h3>
<p>A caretaker is to find out in which flats there is a smoke alarm. He has no list. He goes to each door, rings the bell, looks inside. As soon as he sees one, he ticks it off and goes on. He does not count how many there are. He does not want to know which make it is. One is enough.</p>
<p><code>EXISTS</code> is this caretaker. For each outer row it asks the inner question anew: is there at least one? A yes on the first hit, and on to the next.</p>
{pk('sqexists')}
<p>Watch how the number of the customer changes in the inner question. For Asha it is asked whether there is an order with customer number 1, for Ravi with number 2. Then switch to NOT EXISTS. The caretaker does the same tour. He only ticks off the others.</p>
{K.sql('exists', """SELECT c.name
FROM customers AS c
WHERE NOT EXISTS (
  SELECT 1 FROM orders AS o
  WHERE o.customer_id = c.id
);""", title='NOT EXISTS: never ordered, NULL safe', notes={5: 'c.id comes from the outer row, so the inner query is asked once per customer.'})}
<p>What is new is <code>o.customer_id = c.id</code>. The <code>c</code> comes from outside. The inner question can no longer be asked on its own. If you mark it and run it alone, there is an error, because nobody knows which customer is meant. This is called correlated, that is, tied to the outer row.</p>
<p>And why <code>SELECT 1</code>? Because it does not matter what comes back. The caretaker only looks at whether anything is there. One could also write <code>SELECT 'banana'</code>.</p>
<h3>Asking everybody about their own group</h3>
{K.sql('corr', """SELECT p.name, p.category, p.price
FROM products AS p
WHERE p.price = (
  SELECT MAX(p2.price) FROM products AS p2
  WHERE p2.category = p.category
)
ORDER BY p.category;""", title='The most expensive product in each category', notes={5: 'For each product, the inner query finds the top price of that product’s own category.'})}
<p>This is a question that comes up constantly: the most expensive in each category. For the headphones it is asked: what is the highest price in electronics? 1,499. Is that you? Yes. For the charger the same question, the same number, and the answer is no.</p>
<p>It is like asking every child in the playground: &ldquo;Are you the tallest in your class?&rdquo; Each one looks round in their own class and says yes or no. If two are equally tall, both say yes. This too is right and is often forgotten.</p>
{table(['', 'IN', 'EXISTS'], [
    ['Looks at', 'the values the subquery returns', 'only whether any row comes back'],
    ['NULL in the subquery', 'NOT IN breaks', 'NOT EXISTS works'],
    ['Stops early', 'engine dependent', 'yes, at the first matching row'],
    ['Typical use', 'short lists, readable filters', 'anti joins, correlated checks']])}
<h3>Is that not dreadfully slow</h3>
<p>If the caretaker has to go to each of 10,000 doors and search the whole flat, yes. In practice there are two things that help. With an index he knows immediately which drawer to look in. And many databases notice that the question can be rewritten into a join and do so without telling you. So first write what is clearest to read. If it is too slow, you measure.</p>
{K.lab('l-exists', 'm', 'Customers with a delivered order', 'Show the <code>name</code> of every customer who has at least one order with status delivered. Use EXISTS.', "SELECT c.name FROM customers AS c WHERE EXISTS (SELECT 1 FROM orders AS o WHERE o.customer_id = c.id AND o.status = 'delivered');", hint='Correlate on o.customer_id = c.id and add the status test inside.', why='EXISTS is true for a customer as soon as one delivered order is found.')}
<h3>One question, three ways</h3>
<p>&ldquo;Which customers have never ordered anything?&rdquo; Kabir, Arjun and Vikram are the answer. You can now get there in three ways, and it is worth writing all three down once.</p>
<ul><li>With a list: the customer number is not in the list of customer numbers from the orders. Short, but dangerous as soon as there is a gap in the list.</li><li>With the caretaker: there exists no order with this customer number. Slightly longer, and it is right in every case.</li><li>With the join and the gap: put orders next to the customers and keep those with whom there is nothing. You know it from chapter 3.2. It is practical if you want to see columns of the second table as well.</li></ul>
<p>If all three bring the same three names, you have checked your query without anybody having to help you. If one deviates, you have learned something about your data. Experienced people do this with important figures. They ask the same question in two different ways and compare. Two different ways hardly ever make the same mistake.</p>
''', kw=['EXISTS', 'NOT EXISTS', 'correlated subquery', 'SELECT 1', 'semi join', 'per row subquery', 'greatest per group'])
K.talk('exists', '''A correlated subquery mentions a column from the outer query, so it is asked again for every outer row. EXISTS is true when the inner query finds
at least one row, and it does not care what the row holds, which is why people write SELECT one inside it. Watch the animation ask the question
once per customer. NOT EXISTS finds customers who never ordered, and unlike NOT IN it is safe when NULLs appear. The second example finds the most
expensive product in each category, by comparing each product with the top price of its own category. Engines also stop EXISTS at the first match.
Think of a teacher asking each student in turn, did you bring your homework.''')

K.lesson('derived', 'Subqueries in FROM: derived tables', f'''
<h3>Interim results on a slip of paper</h3>
<p>A cook needs three litres of stock for a soup. The stock itself is a recipe. So she cooks it first, puts it in a pot and writes &ldquo;stock&rdquo; on it. From then on she does not care any more how it was made. It is an ingredient like water or salt.</p>
<p>A subquery in the <code>FROM</code> is a pot like this. It is called a derived table. The outer query reads from it as if it were a real table, and it needs a label, that is, an alias.</p>
{K.sql('derived', """SELECT t.customer_id, t.items
FROM (
  SELECT o.customer_id, SUM(oi.qty) AS items
  FROM orders AS o
  JOIN order_items AS oi ON oi.order_id = o.id
  GROUP BY o.customer_id
) AS t
WHERE t.items > (SELECT AVG(items) FROM (
  SELECT SUM(oi.qty) AS items
  FROM orders AS o JOIN order_items AS oi ON oi.order_id = o.id
  GROUP BY o.customer_id))
ORDER BY t.items DESC;""", title='Customers who bought more items than the average customer', notes={3: 'Inner step: items bought per customer.', 7: 'The derived table is named t.', 8: 'Compare each customer with the average of those totals.'})}
<p>Take it apart from the inside.</p>
<ul><li>In the pot <code>t</code> it says how many pieces each customer has bought altogether. Asha 12, Meera 14, and so on.</li><li>In the second pot is the same thing, and the average of it is calculated.</li><li>The outer query compares the two and leaves two customers.</li></ul>
<p>Why not all at once with <code>AVG(SUM(qty))</code>? Because these are two storeys. First add up per customer, then form the average over the customers. SQL does not permit two storeys in one step. Whenever you want to squeeze something together that has already been squeezed together, you need a pot in between.</p>
<h3>The pot that is cooked twice</h3>
<p>You will have noticed that the same recipe stands there twice. This is annoying to read, and if somebody only corrects one of them, both are wrong. In chapter 4.3 you will get to know <code>WITH</code>. It gives the pot a name at the very top, and after that one may use it as often as one likes. The query from above then has half the number of lines.</p>
{scene('the loyalty programme', '<p>A shop wants to send a gift to customers who spend more than the average customer. The analyst first builds "spend per customer" as a derived table, then compares each row with the average of that table. Two clear steps, one query, and the marketing team gets the list in seconds.</p>')}
{K.lab('l-derived', 'h', 'Average order size', 'Return one column <code>avg_items</code>: the average number of items (sum of qty) per order, rounded to 2 decimals.', 'SELECT ROUND(AVG(items), 2) AS avg_items FROM (SELECT order_id, SUM(qty) AS items FROM order_items GROUP BY order_id) AS t;', hint='First SUM(qty) per order in a derived table, then AVG over it.', why='You cannot nest aggregates such as AVG(SUM(qty)) directly, so the derived table computes the inner step first.')}
<h3>From the inside to the outside, step by step</h3>
<p>Let us build a longer one together: &ldquo;In which categories does a product cost more than twice the average of its category?&rdquo; Do not write it down in one go.</p>
<p>Step one, the smallest question. What is the average per category? <code>SELECT category, AVG(price) AS a FROM products GROUP BY category</code>. Four rows come out: electronics about 1149, kitchen 324.50, sports 515, stationery about 92. Look at them. Are they plausible? Yes.</p>
<p>Step two, put it into a pot. Put brackets round it, give it the name <code>t</code> and join each product to its row: <code>FROM products p JOIN (...) t ON t.category = p.category</code>. First show everything, with the price and the average next to each other. Ten rows. If there were more, something would have been multiplied.</p>
<p>Step three, only now comes the condition: <code>WHERE p.price &gt; 2 * t.a</code>. No row. This surprises you, so you go one step back and look at the ten rows once more. The football costs 850, twice 515 is 1030. The headphones cost 1499, twice 1149 is 2298. So the empty result is right. In no category is there such an outlier.</p>
<p>If you had written everything at once, you would now sit in front of an empty result and would not know whether the query is wrong or the shop. The three steps have cost two minutes, and you are certain. This is the entire art of long queries.</p>
''', kw=['derived table', 'subquery in FROM', 'inline view', 'aggregate then filter', 'nested aggregate'])
K.talk('derived', '''A subquery can also sit in the FROM clause, where it builds a temporary table for the outer query to read. This is called a derived table, and it
must have a name. It shines when you need to aggregate first and then work with the aggregate, for example items per customer, then compare each
customer with the average. You cannot write AVG of SUM directly, so the derived table does the first step. The example repeats one inner query twice,
which works but is hard to read, and that is exactly the problem the WITH clause solves in a later chapter. Think of making a rough draft on a
separate sheet of paper before writing the final answer.''')

K.lesson('levels', 'From intuition to research', f'''
<h3>From the small question to the semi join</h3>
{ladder(
    '<p>A subquery is a small question you answer first, so the big question can use the answer.</p>',
    '<p>Scalar subqueries return one value, IN subqueries one column, derived tables a whole table. Correlated subqueries are evaluated per outer row, at least logically.</p>',
    '<p>Optimizers unnest subqueries: an IN or EXISTS subquery becomes a semi join, NOT EXISTS an anti join, and a correlated scalar subquery a join with a grouped derived table. After unnesting, the join algorithms from chapter 3.2 apply.</p>',
    '<p>Decorrelation of arbitrary nested queries is an active research topic. A 2015 paper by Neumann and Kemper, Unnesting Arbitrary Queries, showed a general method that removes correlation from any subquery, and systems such as Umbra and DuckDB build on it.</p>')}
{deep('Rewriting a correlated subquery as a join', '<p>The "most expensive product per category" query can be written as a join to a derived table: <code>JOIN (SELECT category, MAX(price) AS top FROM products GROUP BY category) AS m ON m.category = p.category AND p.price = m.top</code>. Window functions in chapter 6.1 give a third way.</p>')}
<h3>A second example: the swimming races of Balatonfüred</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On Lake Balaton in Hungary there is a swimming race every summer. Dóra is responsible for the results. 1,800 swimmers, seven age groups, one table with times.</p>
<p>&ldquo;Who was faster than the average?&rdquo; asks the local newspaper. She writes the inner question, gets 2 hours and 14 minutes, puts brackets round it, and there are 903 names. Too many for a newspaper. &ldquo;Then the fastest of each age group.&rdquo; She thinks of the playground: is there nobody in your group who is faster than you? <code>WHERE NOT EXISTS (SELECT 1 FROM results AS r2 WHERE r2.age_group = r.age_group AND r2.time &lt; r.time)</code>. Seven groups, eight names. In the group from 60 onwards two women touched the board at exactly the same moment. Her father Lajos, who has been measuring with a stopwatch for thirty years, is delighted. In earlier years the second one would have been left out.</p>
<p>Then a complaint comes in. A man is missing from the results. He had started but does not appear on the list of those who gave up either. Dóra looks for all the starters who are neither here nor there. <code>WHERE number NOT IN (SELECT number FROM finished)</code>. Empty. Nobody is missing, says the computer. The man is standing in front of her in his swimming trunks.</p>
<p>She looks at the inner list on its own. Between 1,790 numbers there is one single gap, a NULL. Somebody had crossed the line, and the chip had not been readable. Because of this one unreadable number the whole list was useless. With <code>NOT EXISTS</code> three names appear, among them the man. He was the one with the broken chip.</p>
<p>His time stands in Lajos&rsquo;s exercise book. He had stopped him by hand, just in case.</p>
<h3>A wrong belief: whoever writes one large query is good</h3>
<p>There are queries with six levels of brackets in which nobody finds their way around any more, not even the person who wrote them. They are sometimes shown around like trophies. In a year&rsquo;s time somebody will rewrite them, because they do not dare to change anything.</p>
<p>Good people build with small pots. Each has a name that says what is in it. Each can be tasted separately. If the soup tastes odd, one knows which pot to look into. The database hardly minds. For the reader it is the difference between a kitchen and a rubbish dump.</p>
<h3>What you should take with you</h3>
<ul><li>A subquery is a smaller question in brackets, and it is answered first.</li><li>Scalar: one value. <code>IN</code>: a list. In <code>FROM</code>: a table with a name.</li><li>Correlated means: the inner question depends on the outer row and is asked for each one.</li><li><code>EXISTS</code> stops at the first hit and is not disturbed by NULLs.</li><li>If you only want to check, take <code>IN</code> or <code>EXISTS</code>. If you want to see something, take a join.</li><li>Squeezing together something already squeezed together needs a pot in between.</li><li>Always test from the inside outwards.</li></ul>
<p>Something for today: find all orders with more pieces than the average order. First write the inner question alone, then put it in brackets.</p>
''', kw=['unnesting', 'decorrelation', 'semi join', 'anti join', 'Neumann and Kemper'])
K.talk('levels', '''Climbing the ladder again. For a beginner, a subquery is a small question you answer first. At college level, scalar subqueries give one value, IN
subqueries give one column, and derived tables give a whole table, while correlated subqueries are asked once per outer row. At masters level,
optimizers unnest subqueries into joins, so EXISTS becomes a semi join and NOT EXISTS an anti join. At research level, a 2015 paper by Neumann and
Kemper showed how to remove correlation from any nested query, and modern engines build on that. Think of a good cook who reads a recipe with many
sub steps and reorganises the kitchen work to finish faster.''')

avg_price = value('shop', 'SELECT avg(price) FROM products')
K.quiz('e', 'Which part of a query with a subquery runs first, logically?', ['The outer query', 'The inner query in brackets', 'Both at once', 'ORDER BY'], 1, 'Inside out.', 'The inner query provides a value or list for the outer one.')
K.quiz('e', 'A subquery that returns exactly one value is', ['A derived table', 'A scalar subquery', 'A join', 'A view'], 1, 'One value.', 'Scalar means a single value.')
K.quiz('e', 'A subquery in FROM must have', ['An ORDER BY', 'An alias', 'A WHERE', 'A LIMIT'], 1, 'Name it.', 'Derived tables need a name.')
K.quiz('e', 'EXISTS is true when', ['The subquery returns at least one row', 'The subquery returns TRUE', 'A column is not NULL', 'The table exists'], 0, 'Any row.', 'EXISTS only checks for rows.')
K.quiz('m', 'A correlated subquery', ['Runs once', 'Refers to a column of the outer query', 'Must be in FROM', 'Cannot use WHERE'], 1, 'Depends on outer row.', 'It is evaluated per outer row.')
K.quiz('m', 'Why is NOT EXISTS safer than NOT IN?', ['It is faster always', 'It is not broken by NULLs in the subquery', 'It is shorter', 'It sorts'], 1, 'NULL trap.', 'NOT IN returns nothing if the list holds NULL.')
K.quiz('m', 'Why write SELECT 1 inside EXISTS?', ['It is required', 'The selected values are ignored, only rows matter', 'It returns 1', 'Speed only'], 1, 'Ignored.', 'EXISTS only checks whether rows exist.')
K.quiz('m', 'AVG(SUM(qty)) written directly', ['Works', 'Is an error, nest via a derived table', 'Returns NULL', 'Returns SUM'], 1, 'Nested aggregate.', 'Compute SUM per group first in a subquery.')
K.quiz('h', 'If a scalar subquery returns 3 rows, SQLite', ['Raises an error', 'Uses the first row', 'Uses the last row', 'Returns NULL'], 1, 'Quietly.', 'SQLite takes the first row, PostgreSQL raises an error.')
K.quiz('h', 'x &gt; ALL (subquery) is supported in', ['SQLite', 'PostgreSQL', 'Neither', 'Only SQL Server'], 1, 'Not SQLite.', 'SQLite has no ANY or ALL.')
K.quiz('x', 'An optimizer turning EXISTS into a join produces a', ['Cross join', 'Semi join', 'Full join', 'Self join'], 1, 'Keep left rows with a match.', 'Semi joins keep left rows that have a partner, without duplicates.')

K.calc('e', 'What is the average product price, to 1 decimal?', f"{round(avg_price, 1)}", 'Sum of prices over 10.',
       [f"Sum of prices = {value('shop', 'SELECT sum(price) FROM products')}.", '10 products.', eq(f"{value('shop', 'SELECT sum(price) FROM products')} / 10 = {avg_price}")], check=round(avg_price, 1))
K.calc('e', 'How many products cost more than the average price?', str(value('shop', 'SELECT count(*) FROM products WHERE price > (SELECT avg(price) FROM products)')), f'Average is {avg_price}.',
       [f'The average is {avg_price}.', 'Above it: Headphones 1499, Desk lamp 1250, Football 850, Phone charger 699.', eq('4 products')], check=value('shop', 'SELECT count(*) FROM products WHERE price > (SELECT avg(price) FROM products)'))
K.calc('m', 'How many customers have a pending order?', str(value('shop', "SELECT count(*) FROM customers WHERE id IN (SELECT customer_id FROM orders WHERE status = 'pending')")), 'Pending orders 107 and 110.',
       ['Order 107 is Ravi’s, order 110 is Asha’s.', 'Two different customers.', eq('2')], check=value('shop', "SELECT count(*) FROM customers WHERE id IN (SELECT customer_id FROM orders WHERE status = 'pending')"))
K.calc('m', 'How many rows does the "most expensive product per category" query return?', str(value('shop', 'SELECT count(*) FROM products p WHERE p.price = (SELECT max(p2.price) FROM products p2 WHERE p2.category = p.category)')), 'One per category unless there is a tie.',
       ['Four categories.', 'No ties at the top price.', eq('4 rows')], check=value('shop', 'SELECT count(*) FROM products p WHERE p.price = (SELECT max(p2.price) FROM products p2 WHERE p2.category = p.category)'))
K.calc('m', 'How many customers have at least one delivered order?', str(value('shop', "SELECT count(*) FROM customers c WHERE EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id AND o.status = 'delivered')")), 'EXISTS per customer.',
       ['Delivered orders: 101 (1), 102 (2), 104 (3), 106 (7), 109 (5).', 'Different customers: 1, 2, 3, 5, 7.', eq('5')], check=value('shop', "SELECT count(*) FROM customers c WHERE EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id AND o.status = 'delivered')"))
K.calc('h', 'Average items per order (sum of qty per order, averaged), to 2 decimals?', f"{value('shop', 'SELECT round(avg(items), 2) FROM (SELECT sum(qty) AS items FROM order_items GROUP BY order_id)'):.2f}", 'Derived table first.',
       [f"Total items = {value('shop', 'SELECT sum(qty) FROM order_items')}.", '10 orders.', eq(f"{value('shop', 'SELECT sum(qty) FROM order_items')} / 10 = {value('shop', 'SELECT round(avg(items), 2) FROM (SELECT sum(qty) AS items FROM order_items GROUP BY order_id)'):.2f}")],
       check=value('shop', 'SELECT round(avg(items), 2) FROM (SELECT sum(qty) AS items FROM order_items GROUP BY order_id)'), tol=0.005)
K.calc('h', 'How many employees earn more than the average salary of their own department? (company database, employees with a department only)', str(value('company', 'SELECT count(*) FROM employees e WHERE e.salary > (SELECT avg(salary) FROM employees x WHERE x.dept_id = e.dept_id)')), 'Correlated on dept_id.',
       ['Engineering average 146250: Priya and Rahul are above.', 'Sales average 93333: Lata above. Support average 65000: Mohan above.', eq('4 employees')], check=value('company', 'SELECT count(*) FROM employees e WHERE e.salary > (SELECT avg(salary) FROM employees x WHERE x.dept_id = e.dept_id)'))
K.calc('h', 'How many students scored above 80 in at least one course? Use EXISTS on the school database.', str(value('school', 'SELECT count(*) FROM students s WHERE EXISTS (SELECT 1 FROM marks m WHERE m.student_id = s.id AND m.score > 80)')), 'Any score above 80.',
       ['Anu 92, 85. Chitra 88, 95, 81. Esha 99, 90, 87.', 'Others have no score above 80.', eq('3 students')], check=value('school', 'SELECT count(*) FROM students s WHERE EXISTS (SELECT 1 FROM marks m WHERE m.student_id = s.id AND m.score > 80)'))

K.must('Subquery', 'A query in brackets inside another. Scalar (one value), list (one column, used with IN), or table (in FROM, needs an alias).')
K.must('IN and NOT IN', 'IN tests membership. NOT IN returns nothing if the list holds a NULL.')
K.must('EXISTS', 'True when the subquery returns any row. NOT EXISTS is the NULL safe anti join.')
K.must('Correlated', 'Refers to the outer row, so it is evaluated per outer row. Great for per group comparisons.')
K.must('Derived tables', 'Aggregate first, then filter or join. AVG(SUM(x)) needs a derived table.')

T = K.topic(
    slug='sql-subqueries', topic='sql-subqueries', step=(3, 'Many tables', 'sql-many', 'Keys and relationships, every kind of join, subqueries and set operations.', 'Intermediate'),
    title='Subqueries: questions inside questions', short='Subqueries', badge='3.3', minutes=45, added='2026-11-23',
    lead='Answer two step questions in one statement with scalar subqueries, IN and NOT IN, EXISTS and correlated subqueries, and derived tables in FROM.',
    desc='Scalar subqueries in WHERE and SELECT, IN and NOT IN with subqueries, ANY and ALL, EXISTS and NOT EXISTS, correlated subqueries, greatest per group, derived tables, nested aggregates and unnesting.',
    summary='Scalar, list and table subqueries, EXISTS and correlated subqueries, and derived tables.',
    keywords=['subquery', 'scalar subquery', 'IN', 'EXISTS', 'NOT EXISTS', 'correlated subquery', 'derived table'],
    recap='<p>Subqueries answer the small question first: one value, a list for IN, a row check for EXISTS, or a whole table in FROM.</p>')
