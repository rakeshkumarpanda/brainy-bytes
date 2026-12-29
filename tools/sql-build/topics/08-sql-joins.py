# Chapter 3.2: joins: INNER, LEFT, RIGHT, FULL OUTER, CROSS, self joins, joining three tables, ON versus WHERE with
# outer joins, USING and NATURAL. Sources: sqlite.org lang_select.html (join operators, RIGHT and FULL OUTER JOIN
# supported since 3.39.0, 2022-07-21), PostgreSQL docs 7.2.1 (joined tables), sql.js 1.16.0 run checks.
from cvkit import fx, fxs, ladder, scene, note, deep, table, steps, eq
from sqlkit import SKit, pk, value, grid

K = SKit()

K.lesson('inner', 'INNER JOIN: rows that match', f'''
<h3>Two piles of cards</h3>
<p>After a wedding there are two piles on the table. On one are the presents, and on each is a number. On the other are cards with a number and a name. Whoever wants to write the thank-you letters takes a present, looks for the card with the same number, puts the two next to each other and writes: &ldquo;Dear Aunt Lena, thank you for the toaster.&rdquo;</p>
<p>This is a join. In the last chapter we took the facts apart so that each stands in only one place. Now we put them together again for a moment, for just this one question. After that the piles are lying separately again.</p>
<p>The question by which one recognises what belongs together stands after <code>ON</code>. Here it is: is the number the same?</p>
{pk('sqjoin')}
<p>Begin with INNER and go through it slowly. A customer is taken, then her number is looked for in the orders. Asha finds two and therefore appears twice in the result. Kabir finds none and disappears. And there is an order from a customer number 9 that nobody knows. It disappears too. With INNER only those get through who have found a partner. Then switch to LEFT and see who comes back.</p>
{K.sql('inner', """SELECT o.id AS order_id, o.order_date, c.name, c.city
FROM orders AS o
INNER JOIN customers AS c ON c.id = o.customer_id
ORDER BY o.id;""", title='Every order with its customer', notes={2: 'o is a short alias for orders.', 3: 'Pair each order with the customer whose id equals the order’s customer_id. INNER keeps only matching pairs.'})}
<p>Look at the result. Ten orders, ten rows. The name Asha appears three times, although she stands only once in the table. It is not a duplicate. The join has put the same card next to three presents.</p>
{fxs(fx('Inner join', '<code>SELECT ... FROM a JOIN b ON b.a_id = a.id;</code>', 'JOIN alone means INNER JOIN. Only pairs that satisfy ON are kept.', key=True),
     fx('Qualify columns', '<code>o.id</code>, <code>c.id</code>', 'When both tables have a column called id, write the table or alias in front, or the engine reports an ambiguous column.'))}
<h3>First names for tables</h3>
<p>Both tables have a column <code>id</code>. If you simply write <code>id</code>, the database asks: which one? It is as if somebody shouted &ldquo;Mama&rdquo; on a playground. So one writes the table in front, <code>o.id</code> and <code>c.id</code>. The short names <code>o</code> and <code>c</code> are aliases that you give out in the <code>FROM</code>. Use letters by which one can recognise the table. <code>a</code>, <code>b</code> and <code>c</code> for orders, products and customers have confused many people.</p>
{note('An inner join loses rows that have no partner. Kabir, Arjun and Vikram never ordered, so they do not appear in the result above.', 'warn')}
<h3>When rows multiply</h3>
<p>Suppose you join customers with orders and with the order lines and then add up the shipping costs per order. An order with three lines has its shipping costs in there three times. The total is wrong, and it does not look wrong.</p>
<p>This is the most expensive mistake with joins. Before you add anything up, ask yourself: what does one row stand for now? At first it was one order. After joining the lines it is one line. Everything that belongs to the order has now been repeated. Count the rows before and after each join. If the number goes up, you know what has happened.</p>
{K.lab('l-inner', 'e', 'Who bought what', 'Show each <code>order_id</code> from order_items with the product <code>name</code>, for every line of every order.', 'SELECT oi.order_id, p.name FROM order_items AS oi JOIN products AS p ON p.id = oi.product_id;', hint='Join order_items to products on product_id.', why='Each line points at one product, so the join adds the product name.')}
<h3>Counting before you trust it</h3>
<p>Here is a habit that protects you from most of the accidents. Write down three numbers with each join: how many rows on the left, how many on the right, how many afterwards.</p>
<p>In our shop there are 10 orders and 16 order lines. If you join orders with lines, you expect 16, because each line has exactly one order. If 16 come out, all is well. If you now count the orders with <code>COUNT(*)</code>, you get 16 and not 10, because each order stands there as often as it has lines. <code>COUNT(DISTINCT o.id)</code> gives 10 again.</p>
<p>If 160 came out, a condition would be missing, and everything would have been combined with everything. If 15 came out, a line would point to an order that does not exist. Each of the wrong numbers tells you a different story. Whoever looks only at the first ten rows of the result will not see any of them, because the first ten look perfect in all cases.</p>
''', kw=['JOIN', 'INNER JOIN', 'ON', 'table alias', 'ambiguous column', 'matching rows'])
K.talk('inner', '''A join puts rows from two tables side by side. An order stores only a customer number, so to show the customer's name we pair each order with
the customer whose id matches. The pairing rule goes after the word ON. An inner join, which is what plain JOIN means, keeps only the pairs where
the rule is true, so customers who never ordered simply disappear from the result. Watch the animation pair each customer with their orders. Short
aliases like o and c save typing, and when both tables have a column called id, you must say which one you mean. Think of matching left shoes with
right shoes, only complete pairs go into the box.''')

K.lesson('outer', 'LEFT, RIGHT and FULL joins: keeping the unmatched', f'''
<h3>The class list and the money for the trip</h3>
<p>The teacher has a list with all 24 children and a pile of envelopes with money. She puts each envelope next to the name. At the end there are three names without an envelope. These three are exactly the ones that she needs, because she has to ring their parents.</p>
<p>With an INNER JOIN she would only have those who have paid. For the question &ldquo;who has not paid&rdquo; this is useless. She needs a list on which all the children stand, and next to them an envelope or a gap.</p>
<p>This is a LEFT JOIN. Everything on the left remains. If there is no partner on the right, there are NULLs there.</p>
{K.sql('left', """SELECT c.name, COUNT(o.id) AS orders
FROM customers AS c
LEFT JOIN orders AS o ON o.customer_id = c.id
GROUP BY c.id
ORDER BY orders DESC, c.name;""", title='Every customer, even with zero orders', notes={1: 'COUNT(o.id) counts only real orders. For a customer with none, o.id is NULL, so the count is 0. COUNT(*) would wrongly give 1.', 3: 'LEFT keeps every customer.'})}
<p>Now Kabir, Arjun and Vikram are there, each with a zero. And notice a detail on which many come to grief. It says <code>COUNT(o.id)</code> and not <code>COUNT(*)</code>. For Kabir there is one row in the joined table, his name with gaps next to it. <code>COUNT(*)</code> counts rows and would say 1. <code>COUNT(o.id)</code> counts known order numbers and says 0. You know the difference from the last chapter but one, and here it is suddenly worth money.</p>
{table(['Join', 'Keeps', 'Unmatched side gets'], [
    ['INNER', 'only matching pairs', 'nothing, rows dropped'],
    ['LEFT (OUTER)', 'every left row', 'NULLs in the right columns'],
    ['RIGHT (OUTER)', 'every right row', 'NULLs in the left columns'],
    ['FULL (OUTER)', 'every row from both sides', 'NULLs on whichever side is missing'],
    ['CROSS', 'every possible pair, no ON', 'not applicable']])}
<p>LEFT and RIGHT are the same thing in a mirror. If you swap the tables, one becomes the other. Most people always write LEFT and put the table of which they want to keep everything at the front. This way one does not have to think in two directions.</p>
<h3>Looking for the gaps</h3>
{K.sql('anti', """SELECT c.name
FROM customers AS c
LEFT JOIN orders AS o ON o.customer_id = c.id
WHERE o.id IS NULL;""", title='The anti join: customers who never ordered', notes={4: 'After a LEFT JOIN, a NULL order id means no partner was found.'})}
<p>This is the teacher&rsquo;s trick. First put everything next to each other, then keep only those with a gap. In words: &ldquo;Give me all the customers, put their orders next to them, and then show me those with whom there is nothing.&rdquo;</p>
<p>One calls this an anti join, and it is one of the most useful patterns that there are. Products that nobody buys. Bills without a payment. Employees without a computer. Every time somebody says &ldquo;without&rdquo; or &ldquo;never&rdquo;, think of it.</p>
{note('SQLite supports RIGHT JOIN and FULL OUTER JOIN since version 3.39.0 (July 2022). MySQL still has no FULL OUTER JOIN: people write a LEFT JOIN UNION a RIGHT JOIN instead.', 'exam')}
<h3>FULL, when both sides may have gaps</h3>
<p>You are comparing two lists, for example the bookings according to your own records and those according to the bank. Some stand only in yours, some only in the bank&rsquo;s. With FULL you keep everything from both sides and see the gaps on the left and on the right. Bookkeepers do this every month and call it reconciliation.</p>
{K.lab('l-noorder', 'm', 'Products nobody ordered', 'Show the <code>name</code> of every product that appears in no order line.', 'SELECT p.name FROM products AS p LEFT JOIN order_items AS oi ON oi.product_id = p.id WHERE oi.order_id IS NULL;', hint='LEFT JOIN products to order_items, then keep rows where the order_items side is NULL.', why='This anti join pattern finds rows with no partner. NOT EXISTS works too.')}
<h3>Several tables with gaps in a row</h3>
<p>If you have started with a <code>LEFT JOIN</code>, you usually have to go on with it. Suppose you join customers with a <code>LEFT JOIN</code> to the orders, so that Kabir remains, and then with an ordinary <code>JOIN</code> to the order lines. The second join looks for a line with the order number of Kabir&rsquo;s row. This number is a gap. No line fits, and Kabir disappears again.</p>
<p>It is like a chain in which the first link is made of rubber and the second of glass. The chain breaks at the glass. So the rule of thumb is: from the first <code>LEFT JOIN</code> on, all that hang on it are <code>LEFT</code> too.</p>
<p>You can find this mistake quickly by means of the numbers from the previous lesson. At the front there were eight customers. If at the end not all eight are there with <code>COUNT(DISTINCT c.id)</code>, somebody was lost on the way. Take out the joins one after the other from the bottom, and count each time. At the point where the eight come back, you have found the glass link.</p>
''', kw=['LEFT JOIN', 'RIGHT JOIN', 'FULL OUTER JOIN', 'outer join', 'anti join', 'COUNT with LEFT JOIN', 'NULL padding'])
K.talk('outer', '''An inner join drops rows with no partner, but often you want them. LEFT JOIN keeps every row of the left table, and fills the right side with NULL when
there is no match. That is how you list every customer with their order count, including zero. Use COUNT of the order id, not COUNT star, because COUNT
star would count the padded row as one. RIGHT JOIN keeps every row of the right table, and FULL JOIN keeps everything from both sides. A neat trick
called the anti join keeps only the NULL padded rows, which finds customers who never ordered. SQLite added RIGHT and FULL joins in 2022, while MySQL
still lacks FULL. Think of a class photo where absent students still get an empty chair with their name on it.''')

K.lesson('more', 'Three tables, self joins and CROSS JOIN', f'''
<h3>The chain of four links</h3>
<p>&ldquo;Which products did Asha buy?&rdquo; The customer knows nothing about products. She knows her orders. The orders know their lines. The lines know the products. To get from one end to the other one has to go through every link.</p>
{K.sql('three', """SELECT c.name AS customer, p.name AS product, oi.qty
FROM customers AS c
JOIN orders      AS o  ON o.customer_id = c.id
JOIN order_items AS oi ON oi.order_id   = o.id
JOIN products    AS p  ON p.id          = oi.product_id
WHERE c.name = 'Asha'
ORDER BY o.id, p.name;""", title='Four tables in one query', notes={3: 'Customer to order.', 4: 'Order to its lines.', 5: 'Line to product.'})}
<p>Read the query like directions. From the customer to the order, from there to the line, from there to the product. Each <code>JOIN</code> adds a table, and each <code>ON</code> says by what one recognises the connection. Three joins for four tables. If you ever have four tables and only two <code>ON</code>, one is missing, and you will notice it because the result is suddenly enormous.</p>
<p>It helps to look at the drawing with the boxes and lines. Lay your finger on the first table and go along the lines to the last. Every line that your finger goes along is a <code>JOIN</code>.</p>
<h3>A table that looks at itself</h3>
<p>In a company every person has a superior. But a superior is also a person and stands in the same table. So number 3 points to number 2, and that one stands two rows further up.</p>
<p>To put the two next to each other one takes the same table twice, under two names. Imagine two photocopies of the telephone list lying side by side. On the left you look for the employee, on the right for the boss.</p>
{K.sql('self', """SELECT e.name AS employee, m.name AS manager
FROM employees AS e
LEFT JOIN employees AS m ON m.id = e.manager_id
ORDER BY e.id;""", db='company', title='Who reports to whom', notes={3: 'm is a second copy of employees, used for the manager. LEFT keeps Priya, who has no manager.'})}
<p><code>e</code> is the left copy, <code>m</code> the right one. Priya has no superior, because she is the head. Why <code>LEFT JOIN</code>? Because otherwise she would disappear, and a list of all employees on which the boss is missing looks odd in a meeting.</p>
<h3>Everything with everything</h3>
<p>An ice cream parlour has 12 flavours and 3 sizes. How many entries are there on the price board? 36. Each flavour with each size. This is a CROSS JOIN, and it has no <code>ON</code>, because there is no condition.</p>
{K.sql('cross', """SELECT s.size, c.colour
FROM (SELECT 'S' AS size UNION ALL SELECT 'M' UNION ALL SELECT 'L') AS s
CROSS JOIN (SELECT 'red' AS colour UNION ALL SELECT 'blue') AS c;""", db='', title='CROSS JOIN makes every pair', notes={3: '3 sizes × 2 colours = 6 rows, every combination of T shirt.'})}
<p>One needs it seldom, but then it is just right: all the pairings of a tournament, all the days of a month with all the branches, so that even days without a sale get a row. In the overwhelming majority of cases, however, a cross join is an accident.</p>
{note('A join with a missing or wrong ON condition can turn into an accidental cross join: 10 000 rows times 10 000 rows is 100 million rows. If a result is suddenly huge, check the ON clauses first.', 'warn')}
{K.lab('l-self', 'm', 'Managers and their teams', 'From the company database, show each manager’s <code>name</code> as <code>manager</code> and the number of people reporting to them as <code>team</code>.', 'SELECT m.name AS manager, COUNT(*) AS team FROM employees AS e JOIN employees AS m ON m.id = e.manager_id GROUP BY m.id;', db='company', hint='Self join employees e to employees m on m.id = e.manager_id, then group by the manager.', why='Each employee row joins to its manager, and grouping by manager counts the reports.')}
<h3>Finding pairs in one and the same table</h3>
<p>The table that looks at itself can do more than bosses and employees. &ldquo;Which customers live in the same town and could share a delivery?&rdquo; For this one puts the customers next to themselves and compares the town: <code>FROM customers a JOIN customers b ON a.city = b.city</code>.</p>
<p>The first attempt brings nonsense. Asha is paired with Asha, since she lives in the same town as herself. So one adds <code>a.id &lt;&gt; b.id</code>. Now Asha and Kabir come, and also Kabir and Asha. The same pair twice, once in each direction. The small trick for it is <code>a.id &lt; b.id</code>. Only the one with the smaller number may stand on the left. Three pairs remain: Asha with Kabir in Pune, Ravi with Nisha in Delhi, Meera with Vikram in Chennai.</p>
<p>This trick with the smaller number is worth remembering. One needs it for finding duplicates, for the matches of a tournament in which everybody plays against everybody once, and for &ldquo;customers who bought the same thing&rdquo;. Arjun by the way is in no pair, because his town is unknown, and you know what a gap answers when it is compared.</p>
''', kw=['multiple joins', 'self join', 'manager hierarchy', 'CROSS JOIN', 'Cartesian product', 'accidental cross join'])
K.talk('more', '''Real questions cross several tables, and each extra JOIN adds one table and one ON rule. To see which product each customer bought, you walk from
customers to orders, then to order items, then to products. A self join joins a table to itself, which sounds odd but is very useful. Every
employee has a manager id pointing at another employee, so two aliases of the same table show each person next to their boss. A cross join pairs
every row with every row, which is handy for making every size and colour of a T shirt. But a forgotten ON rule can create a cross join by mistake,
and the result explodes. Think of a family tree, where each person points at a parent in the same tree.''')

K.lesson('onwhere', 'ON versus WHERE, USING and NATURAL', f'''
<h3>Searching first or sorting out afterwards</h3>
<p>Back to the teacher. She says to her assistant: &ldquo;Put next to each child the envelope, but only if there is enough money in it.&rdquo; So for a child with too little money the place remains empty, and the child still stands on the list.</p>
<p>Or she says: &ldquo;Put all the envelopes next to them, and then cross out everybody who does not have enough next to their name.&rdquo; Now the children with too little money are gone, and so are those without an envelope. Exactly the ones she wanted to ring.</p>
<p>The first is a condition in <code>ON</code>. The second is a condition in <code>WHERE</code>.</p>
{K.sql('onwhere', """-- Filter in ON: every customer stays, only delivered orders are counted
SELECT c.name, COUNT(o.id) AS delivered
FROM customers AS c
LEFT JOIN orders AS o ON o.customer_id = c.id AND o.status = 'delivered'
GROUP BY c.id ORDER BY c.id;

-- Filter in WHERE: customers without a delivered order vanish
SELECT c.name, COUNT(o.id) AS delivered
FROM customers AS c
LEFT JOIN orders AS o ON o.customer_id = c.id
WHERE o.status = 'delivered'
GROUP BY c.id ORDER BY c.id;""", title='Same words, different place, different answer', notes={4: 'The status test is part of matching. Unmatched customers still appear with 0.', 11: 'NULL status is not delivered, so the padded rows are removed and the LEFT JOIN acts like an INNER JOIN.'})}
<p>Compare the two results. In the first all eight customers are there, some with a 0. In the second there are only five. The only difference is where the words <code>o.status = 'delivered'</code> stand. In the second one the gap was compared, NULL with &ldquo;delivered&rdquo;, the answer is unknown, and <code>WHERE</code> throws out unknown ones. In this way a LEFT JOIN has secretly become an INNER JOIN.</p>
<h3>A rule that one can remember</h3>
<p>With a LEFT JOIN, conditions about the right table belong in <code>ON</code>, and conditions about the left one in <code>WHERE</code>. The only exception is the check <code>IS NULL</code> when looking for gaps, because there one wants precisely to look at the finished result.</p>
<p>If you see a <code>LEFT JOIN</code> in somebody else&rsquo;s code and a <code>WHERE</code> below it with a column from the right-hand table, look closely. In half of all cases it is a mistake that nobody has noticed.</p>
{table(['Shortcut', 'Means', 'Advice'], [
    ['<code>JOIN t USING (id)</code>', 'ON a.id = t.id, and the id column appears once', 'fine when both columns share a name'],
    ['<code>NATURAL JOIN t</code>', 'join on every column with the same name', 'avoid: adding a column later can silently change the join'],
    ['<code>FROM a, b WHERE a.x = b.x</code>', 'old comma style inner join', 'works, but explicit JOIN ... ON is clearer']])}
<h3>Why not the short ones</h3>
<p><code>NATURAL JOIN</code> sounds wonderful. It connects everything that has the same name. Then somebody adds a column <code>updated_at</code> to both tables, and suddenly only those rows match which were changed in the same second. The report is empty, and nobody had touched the query. Write down what you mean. The extra line pays for itself.</p>
{K.lab('l-onwhere', 'h', 'Customers and their pending orders', 'Show every customer’s <code>name</code> and the number of their orders with status pending as <code>pending</code>, including customers with 0.', "SELECT c.name, COUNT(o.id) AS pending FROM customers AS c LEFT JOIN orders AS o ON o.customer_id = c.id AND o.status = 'pending' GROUP BY c.id;", hint='Put the status test in ON, not in WHERE.', why='A filter in ON keeps unmatched customers. In WHERE it would drop them.')}
''', kw=['ON vs WHERE', 'outer join filter', 'USING', 'NATURAL JOIN', 'comma join', 'implicit join'])
K.talk('onwhere', '''Here is a subtle rule that catches many people. With an inner join, a filter can sit in ON or in WHERE with the same result. With an outer join,
the place matters. A test in ON is part of the matching, so unmatched rows still survive with NULLs. A test in WHERE runs after the join, and since
NULL never equals delivered, the padded rows are thrown away and your left join quietly becomes an inner join. Compare the two queries in the block.
USING is a tidy shortcut when the join columns share a name. NATURAL JOIN guesses the columns for you, which is risky when tables change later.
Think of choosing team members first by sport, then removing everyone without a jersey.''')

K.lesson('levels', 'From intuition to research', f'''
<h3>From the wedding presents to the join algorithm</h3>
{ladder(
    '<p>A join is matching cards from two piles. Inner keeps pairs, left keeps every card from the left pile.</p>',
    '<p>Logically a join is a cross product followed by a filter on the ON condition. Outer joins then add back unmatched rows padded with NULL.</p>',
    '<p>Engines run joins with three main algorithms: nested loop (for each left row look up the right side, fast with an index), hash join (build a hash table of the smaller side, best for big equality joins) and merge join (walk two sorted inputs together). SQLite uses nested loops, often with an automatic temporary index.</p>',
    '<p>Choosing the order of many joins is hard: the number of possible orders grows faster than exponentially. Optimizers use dynamic programming for a handful of tables and heuristics or genetic search beyond that (PostgreSQL switches to its genetic optimizer at 12 tables by default).</p>')}
{deep('Semi join and anti join', '<p>A semi join keeps left rows that have at least one match, without repeating them: that is what EXISTS and IN do. An anti join keeps left rows with no match: NOT EXISTS or LEFT JOIN ... WHERE right.key IS NULL. Optimizers often turn subqueries into these joins.</p>')}
<h3>A second example: the community kitchen of Ghent</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a community kitchen in Ghent forty volunteers cook in turns. Ines has three tables: people, shifts, and who comes to which shift. She wants to write a letter to everybody with the number of their shifts this year.</p>
<p>Her first query brings back 33 people. There ought to be 40. &ldquo;Seven are too lazy,&rdquo; says her colleague Wout. Ines is not so sure and takes a <code>LEFT JOIN</code>. Now there are 40, seven with a zero. She rings them up. Two have moved away. One was in hospital. Four had never been told how one enters oneself for a shift. They had been waiting to be called since January.</p>
<p>Then the board wants to know how many hours were worked. Every shift has a length, usually four hours. Ines joins the shifts with the people and adds up. 5,120 hours. Wout does the sum on a napkin: 160 shifts of four hours, that is 640. &ldquo;Where does your number come from?&rdquo; They look at a single shift. Eight people were there, so it appears eight times. Both numbers are right. 640 hours is how long the kitchen was open. 5,120 hours is how long people were working. In the application for funding the larger one belongs, and in the electricity bill the smaller.</p>
<p>At the end they want to know who has never worked on a Sunday. Ines writes a <code>LEFT JOIN</code> and below it <code>WHERE weekday = 'Sunday' AND shift IS NULL</code>. The result is empty. She stares at it. Then she moves the Sunday up into the <code>ON</code>, and eleven names appear. Among them is Wout.</p>
<p>He took over the next one.</p>
<h3>A wrong belief: many joins are slow, so it is better to put everything into one table</h3>
<p>This sentence can be heard in every company. It comes from times and from cases in which an index was missing. A database that has been built decently connects five tables with a few thousand hits in milliseconds. It was built for this and does nothing else all day long.</p>
<p>What is slow is a join in which one side has to be searched through from front to back each time. The remedy is an index on the foreign key, one line. Whoever instead throws everything into one table exchanges a small problem with speed for a large one with truth. How to measure it properly you will learn in chapter 7.2.</p>
<h3>What you should take with you</h3>
<ul><li>A join puts rows from two tables next to each other if the condition after <code>ON</code> is right.</li><li>INNER keeps only pairs. LEFT keeps everything on the left and fills gaps with NULL.</li><li>LEFT JOIN and then <code>IS NULL</code> finds what is missing.</li><li>With LEFT JOIN count <code>COUNT(right.id)</code> and not <code>COUNT(*)</code>.</li><li>One <code>ON</code> for each <code>JOIN</code>. If the result is enormous, one is missing.</li><li>After each join ask: what does one row stand for now?</li><li>With LEFT JOIN conditions about the right-hand side go into <code>ON</code>.</li></ul>
<p>Something for today: list all products with the number of pieces that have been ordered altogether, also those with zero. Then find the ones that nobody has ever ordered in two different ways.</p>
''', kw=['nested loop join', 'hash join', 'merge join', 'join order', 'genetic optimizer', 'semi join', 'anti join'])
K.talk('levels', '''One more climb. For a child, a join matches cards from two piles. At college level, a join is every possible pair filtered by the ON rule, and outer
joins add back the lonely rows with NULLs. At masters level, engines use three main methods. A nested loop looks up partners for each row, a hash
join builds a lookup table from the smaller side, and a merge join walks two sorted lists together. At research level, choosing the order of many
joins is a hard puzzle, and PostgreSQL switches to a genetic search when a query joins twelve or more tables. Think of a wedding planner deciding
which families to seat first.''')

K.quiz('e', 'JOIN with no other word means', ['LEFT JOIN', 'INNER JOIN', 'CROSS JOIN', 'FULL JOIN'], 1, 'Default.', 'JOIN is INNER JOIN.')
K.quiz('e', 'Which join keeps every row of the left table?', ['INNER', 'LEFT', 'RIGHT', 'CROSS'], 1, 'Left.', 'LEFT JOIN keeps all left rows.')
K.quiz('e', 'Unmatched rows in an outer join get', ['0', 'NULL', 'Empty text', 'They are removed'], 1, 'Padding.', 'Missing side columns are NULL.')
K.quiz('e', 'A table joined to itself is a', ['Cross join', 'Self join', 'Natural join', 'Union'], 1, 'Itself.', 'Self join with two aliases.')
K.quiz('m', 'CROSS JOIN of 4 rows and 5 rows gives', ['9 rows', '20 rows', '5 rows', '4 rows'], 1, 'Every pair.', '4 × 5 = 20.')
K.quiz('m', 'To list customers with zero orders counted as 0, use', ['INNER JOIN and COUNT(*)', 'LEFT JOIN and COUNT(o.id)', 'LEFT JOIN and COUNT(*)', 'CROSS JOIN'], 1, 'Count the right side.', 'COUNT(o.id) ignores the NULL padding.')
K.quiz('m', 'Which finds customers with no orders?', ['INNER JOIN ... WHERE o.id IS NULL', 'LEFT JOIN ... WHERE o.id IS NULL', 'RIGHT JOIN ... WHERE c.id IS NULL', 'CROSS JOIN ... WHERE o.id = 0'], 1, 'Anti join.', 'NULL after a LEFT JOIN means no partner.')
K.quiz('m', 'Why write o.id instead of id?', ['Speed', 'Both tables have id, so it is ambiguous', 'Style only', 'It is required in WHERE only'], 1, 'Which id?', 'The alias says which table.')
K.quiz('h', 'A LEFT JOIN with WHERE right.col = … on the right table usually behaves like', ['A FULL JOIN', 'An INNER JOIN', 'A CROSS JOIN', 'A RIGHT JOIN'], 1, 'Padding removed.', 'The WHERE test drops NULL padded rows.')
K.quiz('h', 'Why avoid NATURAL JOIN?', ['It is slow', 'It joins on every same named column, which can change when tables change', 'It is not supported', 'It returns NULLs'], 1, 'Hidden columns.', 'A new same named column silently changes the join.')
K.quiz('x', 'Which join algorithm builds a lookup table from the smaller input?', ['Nested loop', 'Hash join', 'Merge join', 'Cross join'], 1, 'Hash table.', 'Hash join builds on the smaller side and probes with the other.')

n_inner = value('shop', 'SELECT count(*) FROM orders o JOIN customers c ON c.id = o.customer_id')
n_left = value('shop', 'SELECT count(*) FROM customers c LEFT JOIN orders o ON o.customer_id = c.id')
K.calc('e', 'How many rows does orders INNER JOIN customers return?', str(n_inner), 'Every order has a customer.',
       ['Each of the 10 orders has a valid customer_id.', 'Each order matches exactly one customer.', eq(f'{n_inner} rows')], check=n_inner)
K.calc('m', 'How many rows does customers LEFT JOIN orders return?', str(n_left), 'Matched pairs plus unmatched customers.',
       ['10 matched pairs (one per order).', '3 customers with no orders add one padded row each.', eq(f'10 + 3 = {n_left}')], check=n_left)
K.calc('e', 'A CROSS JOIN of customers and products returns how many rows?', str(value('shop', 'SELECT count(*) FROM customers CROSS JOIN products')), 'Rows times rows.',
       ['8 customers.', '10 products.', eq('8 × 10 = 80')], check=value('shop', 'SELECT count(*) FROM customers CROSS JOIN products'))
K.calc('m', 'How many order lines did Asha buy in total? (rows of order_items in her orders)', str(value('shop', "SELECT count(*) FROM customers c JOIN orders o ON o.customer_id = c.id JOIN order_items oi ON oi.order_id = o.id WHERE c.name = 'Asha'")), 'Three joins.',
       ['Asha’s orders: 101, 103, 110.', 'Lines: 101 has 2, 103 has 2, 110 has 1.', eq('2 + 2 + 1 = 5')], check=value('shop', "SELECT count(*) FROM customers c JOIN orders o ON o.customer_id = c.id JOIN order_items oi ON oi.order_id = o.id WHERE c.name = 'Asha'"))
K.calc('m', 'How many employees in the company database report directly to Priya (id 1)?', str(value('company', 'SELECT count(*) FROM employees WHERE manager_id = 1')), 'manager_id = 1.',
       ['Rahul, Lata, Mohan and Zoya have manager_id 1.', 'Count them.', eq('4')], check=value('company', 'SELECT count(*) FROM employees WHERE manager_id = 1'))
K.calc('h', 'In the ON versus WHERE example, how many rows does the WHERE version return?', str(value('shop', "SELECT count(*) FROM (SELECT c.id FROM customers c LEFT JOIN orders o ON o.customer_id = c.id WHERE o.status = 'delivered' GROUP BY c.id)")), 'Only customers with a delivered order.',
       ['Delivered orders belong to customers 1, 2, 3, 7 and 5.', 'Others are removed by WHERE.', eq('5 rows')], check=value('shop', "SELECT count(*) FROM (SELECT c.id FROM customers c LEFT JOIN orders o ON o.customer_id = c.id WHERE o.status = 'delivered' GROUP BY c.id)"))
K.calc('h', 'And the ON version?', str(value('shop', "SELECT count(*) FROM (SELECT c.id FROM customers c LEFT JOIN orders o ON o.customer_id = c.id AND o.status = 'delivered' GROUP BY c.id)")), 'Every customer stays.',
       ['A LEFT JOIN keeps every customer.', 'The status test only affects matching.', eq('8 rows')], check=value('shop', "SELECT count(*) FROM (SELECT c.id FROM customers c LEFT JOIN orders o ON o.customer_id = c.id AND o.status = 'delivered' GROUP BY c.id)"))
K.calc('h', 'How many total items (sum of qty) were bought in the Stationery category?', str(value('shop', "SELECT sum(oi.qty) FROM order_items oi JOIN products p ON p.id = oi.product_id WHERE p.category = 'Stationery'")), 'Join lines to products.',
       ['Stationery products are 1, 2 and 10.', 'Their quantities: 2, 5, 10, 4, 1, 3.', eq('2 + 5 + 10 + 4 + 1 + 3 = 25')], check=value('shop', "SELECT sum(oi.qty) FROM order_items oi JOIN products p ON p.id = oi.product_id WHERE p.category = 'Stationery'"))

K.must('Inner join', 'JOIN ... ON pairs rows where the condition is true. Unmatched rows are dropped.')
K.must('Outer joins', 'LEFT keeps all left rows, RIGHT all right rows, FULL both. Missing side becomes NULL. Count with COUNT(right.col).')
K.must('Anti join', 'LEFT JOIN ... WHERE right.key IS NULL finds rows with no partner.')
K.must('Self and cross', 'A self join uses two aliases of one table. CROSS JOIN makes every pair. A missing ON can cause a huge accidental cross join.')
K.must('ON vs WHERE', 'In outer joins, filters on the optional side belong in ON. In WHERE they remove the NULL rows.')
K.must('Algorithms', 'Nested loop, hash join, merge join. SQLite uses nested loops with indexes.')

T = K.topic(
    slug='sql-joins', topic='sql-joins', step=(3, 'Many tables', 'sql-many', 'Keys and relationships, every kind of join, subqueries and set operations.', 'Intermediate'),
    title='Joins: putting tables back together', short='Joins', badge='3.2', minutes=50, added='2026-11-23',
    lead='Pair rows from two or more tables with INNER, LEFT, RIGHT, FULL and CROSS joins, join a table to itself, find rows with no partner, and avoid the ON versus WHERE trap.',
    desc='INNER JOIN, LEFT, RIGHT and FULL OUTER JOIN, NULL padding, COUNT with outer joins, anti joins, joining four tables, self joins on a manager hierarchy, CROSS JOIN, ON versus WHERE, USING and NATURAL, join algorithms.',
    summary='Inner and outer joins, anti joins, self and cross joins, ON versus WHERE, and how engines run joins.',
    keywords=['JOIN', 'INNER JOIN', 'LEFT JOIN', 'FULL OUTER JOIN', 'self join', 'CROSS JOIN', 'anti join', 'hash join'],
    recap='<p>Joins pair rows by a condition, outer joins keep the unmatched with NULLs, self joins read hierarchies, and filters on the optional side belong in ON.</p>')
