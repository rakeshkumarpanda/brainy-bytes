# Chapter 3.4: set operations: UNION, UNION ALL, INTERSECT, EXCEPT (MINUS in Oracle), rules for column counts and
# types, ORDER BY on a compound select, NULLs treated as equal. Sources: sqlite.org lang_select.html (compound select
# operators, ORDER BY and LIMIT apply to the whole compound), nulls.html (NULLs indistinct for UNION).
from cvkit import fx, fxs, ladder, scene, note, deep, table, steps, eq
from sqlkit import SKit, pk, value, grid

K = SKit()

K.lesson('union', 'UNION and UNION ALL: stacking results', f'''
<h3>Two guest lists for one party</h3>
<p>Two friends are giving a party together. Each has a list. To know how many chairs they need, they do not lay the lists side by side. They put them one below the other and cross out whoever is on both, so that Tom does not get two chairs.</p>
<p>With a join a table becomes wider: next to each order there now stands a name. With a set operation a table becomes longer: below the one list comes the other. This is the whole difference, and if you remember the two directions, you will never mix them up.</p>
{pk('sqset')}
<p>In the animation one list is put under the other. With UNION each town that has already been there disappears. Then switch to UNION ALL and count: now all of them remain. The two others, INTERSECT and EXCEPT, are the topic of the next lesson, but have a look already.</p>
{K.sql('union', """SELECT city FROM customers WHERE city IS NOT NULL
UNION
SELECT city FROM warehouses
ORDER BY city;""", title='All cities we deal with, each once', notes={2: 'UNION removes duplicate rows, so Pune appears once.', 4: 'ORDER BY at the end sorts the whole combined result.'})}
<p>Pune is in both lists and appears once. Note where the <code>ORDER BY</code> stands: at the very end, once, for everything together. One cannot sort one half, stack and then hope that the order remains.</p>
<h3>When duplicates are wanted</h3>
{K.sql('unionall', """SELECT 'customer' AS kind, name FROM customers
UNION ALL
SELECT 'employee', name FROM employees
LIMIT 5;""", db='', setup="""CREATE TABLE customers (name TEXT); INSERT INTO customers VALUES ('Asha'), ('Ravi');
CREATE TABLE employees (name TEXT); INSERT INTO employees VALUES ('Asha'), ('Priya'), ('Rahul');""", title='UNION ALL keeps every row, and is faster', notes={2: 'No duplicate removal: two different Ashas both stay, which is right here.'})}
<p>There is an Asha who is a customer, and an Asha who works here. Are they the same person? We do not know, and for a list of all the people to whom Christmas cards are sent both should stay. <code>UNION ALL</code> simply stacks and does not cross out anything.</p>
<p>Look at the first column. <code>'customer' AS kind</code> is a fixed text. This way one still knows later on which list a row came from. This small trick is used nearly every time that one puts lists from different sources together.</p>
{table(['Rule', 'Why'], [
    ['Both queries must return the same number of columns', 'rows are stacked column by column'],
    ['Matching columns should hold the same kind of data', 'a name on top of a price makes no sense, and strict engines refuse it'],
    ['Column names come from the first query', 'so put aliases there'],
    ['ORDER BY and LIMIT go once, at the very end', 'they apply to the whole combined result']])}
<h3>Which of the two should be your first choice</h3>
<p>Most people write <code>UNION</code> because it is shorter. Experienced ones begin with <code>UNION ALL</code> and ask themselves whether duplicates can occur at all. If you stack the sales from January, February and March, there are none. Then crossing out is pure waste: the database has to compare every row with every other.</p>
<p>And it can even be wrong. If two customers bought the same thing for the same price on the same day, <code>UNION</code> makes one sale out of two. The takings are now too low, and nobody notices.</p>
{note('UNION has to find and remove duplicates, which costs a sort or hash. When you know there are no duplicates, or you want them, use UNION ALL.', 'tip')}
{K.lab('l-union', 'e', 'Every place we know', 'List every city that appears either as a customer city or a warehouse city, each once, and leave out NULL.', 'SELECT city FROM customers WHERE city IS NOT NULL UNION SELECT city FROM warehouses;', hint='Two SELECTs joined by UNION.', why='UNION stacks the results and removes duplicates.')}
<h3>A total at the bottom of the list</h3>
<p>There is one everyday use of <code>UNION ALL</code> that hardly any textbook mentions. On a bill the single items stand at the top, and at the very bottom stands the total. In SQL these are two different questions. The first gives one row for each category, the second one single row for everything. Put one below the other and you have the bill.</p>
<p><code>SELECT category, COUNT(*) AS n FROM products GROUP BY category UNION ALL SELECT 'Total', COUNT(*) FROM products</code> brings back five rows: electronics 3, kitchen 2, sports 2, stationery 3, and at the end Total 10. The fixed text <code>'Total'</code> stands in the place where the other rows have the name of their category.</p>
<p>If you now sort by name, &ldquo;Total&rdquo; ends up somewhere in the alphabet, in this case luckily at the bottom, because T comes after S. Do not rely on luck. Add a small column in front, a 1 for the normal rows and a 2 for the total, and sort by this first. In a year somebody will add the category &ldquo;Toys&rdquo;, and then it will still be right.</p>
<h3>Three lists from three branches</h3>
<p>In many companies each branch or each month has its own table, all with the same form. <code>UNION ALL</code> puts them together for one question. There are two things to look out for here.</p>
<p>The columns are matched by their place and not by their name. If in branch A the order is name and town, and in branch B town and name, then the database does not notice anything. So write the columns out one by one in each part and never <code>SELECT *</code>. The star takes whatever happens to be there, and as soon as one branch adds a column, the query breaks or, worse, everything slips.</p>
<p>And the headings come from the first part. What the columns are called in the second and third is ignored. If you want to give a column a name, do it at the top.</p>
''', kw=['UNION', 'UNION ALL', 'set operation', 'compound select', 'stack results', 'duplicates'])
K.talk('union', '''Joins put tables side by side, but set operations stack results on top of each other. UNION takes the rows of two queries and removes duplicates,
so every city where we have a customer or a warehouse appears once. UNION ALL keeps every row, duplicates included, and is faster because it does
not need to search for repeats. Both queries must return the same number of columns, and the column names come from the first query. ORDER BY and
LIMIT are written once at the very end, and they apply to the whole stacked result. Watch the animation light up which cities survive each operator.
Think of pouring two bags of marbles into one jar.''')

K.lesson('intersect', 'INTERSECT and EXCEPT', f'''
<h3>The circles from primary school</h3>
<p>At school one draws two circles that overlap. In the left one are the children with a dog, in the right one those with a cat. In the middle are those who have both.</p>
<p>INTERSECT is the middle. EXCEPT is the left circle without the middle.</p>
{K.sql('inter', """-- Cities with both customers and a warehouse
SELECT city FROM customers
INTERSECT
SELECT city FROM warehouses;

-- Customer cities with no warehouse yet
SELECT city FROM customers WHERE city IS NOT NULL
EXCEPT
SELECT city FROM warehouses;""", title='Both, and only the first', notes={3: 'Only Pune and Chennai are in both lists.', 8: 'Delhi and Bhubaneswar have customers but no warehouse: a planning question.'})}
<p>Pune and Chennai are in both. There are customers and a warehouse there. Delhi and Bhubaneswar are in the left circle but not in the right one. There are customers there, but each parcel has a long way to go. For the shopkeeper this small query is a piece of advice: this is where the next warehouse would be worthwhile.</p>
{table(['Operator', 'Venn diagram idea', 'Duplicates', 'Also written'], [
    ['UNION', 'everything in A or B', 'removed', ''],
    ['UNION ALL', 'everything, counted twice if in both', 'kept', ''],
    ['INTERSECT', 'the overlap of A and B', 'removed', 'INTERSECT ALL in PostgreSQL'],
    ['EXCEPT', 'A without B', 'removed', 'MINUS in Oracle, EXCEPT ALL in PostgreSQL']])}
<h3>Which one stands first</h3>
{steps('Order matters for EXCEPT', [
    'A EXCEPT B keeps what is in A and missing from B.',
    'B EXCEPT A keeps what is in B and missing from A.',
    'Warehouse cities EXCEPT customer cities gives Mumbai and Kolkata: warehouses with no local customers.',
    eq('UNION and INTERSECT give the same rows either way round, EXCEPT does not')])}
<p>&ldquo;Children with a dog but no cat&rdquo; is something different from &ldquo;children with a cat but no dog&rdquo;. With EXCEPT the order is part of the question. If you get a strange result, swap the two and look at whether that was what you meant.</p>
<p>The other way round, Mumbai and Kolkata, is an interesting piece of information too. There are warehouses there in towns without any customers. Perhaps they supply others. Perhaps nobody has asked for years why the rent is still being paid.</p>
<h3>Comparing two lists that ought to be the same</h3>
<p>You have copied a table and want to know whether everything has arrived. Counting is not enough. The number can be right although a value is wrong. With <code>A EXCEPT B</code> you find everything that is in the original and not exactly the same in the copy. With <code>B EXCEPT A</code> you find the opposite. If both come back empty, the two are identical, right down to the last cell. This is one of the shortest and strictest tests that there are.</p>
{K.lab('l-except', 'm', 'Warehouses without local customers', 'List warehouse cities where no customer lives.', 'SELECT city FROM warehouses EXCEPT SELECT city FROM customers;', hint='Warehouses first, then EXCEPT the customer cities.', why='EXCEPT keeps rows of the first query that the second query does not return.')}
<h3>What has changed since yesterday</h3>
<p>Imagine you photograph a noticeboard each evening. On the following day you lay the two pictures next to each other. What is on today&rsquo;s picture and not on yesterday&rsquo;s is new. What was on yesterday&rsquo;s and is not on today&rsquo;s has been taken down. And if a note has been changed, it appears in both lists: once in its old form and once in its new one.</p>
<p>With tables this works exactly the same. Keep a copy of the price list from yesterday. <code>SELECT id, name, price FROM today EXCEPT SELECT id, name, price FROM yesterday</code> shows everything that is new or different. Turned round it shows everything that has gone or was different. If a product stands in both answers with the same number, its price was changed, and you see the old and the new value.</p>
<p>Many programs that keep two systems in step work in this way. They do not send the whole list each night with 200,000 products. They send the 140 rows that came out of these two short queries.</p>
<h3>Who has all of them</h3>
<p>The most difficult question that can be asked with sets sounds quite harmless: which child has collected all the stickers. Not many, not most, all.</p>
<p>One gets at it from behind. Take the list of all the stickers that exist. Take away those that the child has. If nothing remains, the child has all of them. So one does not look for what is there but for what is missing, and is pleased about an empty result.</p>
<p>With the shop: which customers have bought something from every category? For each customer one takes all four categories <code>EXCEPT</code> those from which they have bought. With Asha and Meera one category remains each time, with Ravi and Nisha even three. So nobody has all four. In SQL this is a <code>WHERE NOT EXISTS</code> with an <code>EXCEPT</code> inside. In university this is called division, and it comes up in examinations with great regularity: &ldquo;students who have passed all compulsory courses&rdquo;, &ldquo;suppliers who supply all parts&rdquo;. If you have the sticker album in your head, you no longer need to be afraid of it.</p>
''', kw=['INTERSECT', 'EXCEPT', 'MINUS', 'Venn diagram', 'set difference', 'intersection'])
K.talk('intersect', '''INTERSECT keeps only rows that appear in both results, like the overlap in the middle of a Venn diagram. EXCEPT keeps rows from the first result that
do not appear in the second, and Oracle calls it MINUS. The order matters for EXCEPT, warehouse cities except customer cities gives warehouses with
no local customers, while the other way round gives customer cities with no warehouse. UNION and INTERSECT give the same rows whichever way round
you write them. These operators answer planning questions quickly, such as where should the next warehouse go. Think of two friends comparing
sticker albums to see which stickers both have, and which only one has.''')

K.lesson('rules', 'Set operations versus joins and NULLs', f'''
<h3>When two unknown ones are suddenly equal</h3>
<p>In chapter 2.2 you learned that NULL is not equal to NULL. With set operations it is different.</p>
{K.sql('nullset', """SELECT NULL AS city
INTERSECT
SELECT NULL;

SELECT CASE WHEN NULL = NULL THEN 'equal' ELSE 'not known' END;""", db='', title='NULL meets NULL in a set operation', notes={1: 'INTERSECT returns one row holding NULL: the two NULLs were treated as the same row.', 5: 'But = still says unknown.'})}
<p>INTERSECT says: both lists contain a row with an unknown town, so that is the same row. The comparison with <code>=</code> still says: I do not know. It is a matter of purpose. When comparing lists, one wants to know whether two rows look the same, including the gaps. If every gap counted as different, one could never find two identical tables as soon as a single telephone number is missing anywhere.</p>
{table(['Question', 'Set operation', 'Join or subquery form'], [
    ['In A or B', 'A UNION B', 'FULL OUTER JOIN (with COALESCE)'],
    ['In both', 'A INTERSECT B', 'JOIN, or WHERE EXISTS'],
    ['In A, not in B', 'A EXCEPT B', 'LEFT JOIN ... WHERE b.key IS NULL, or NOT EXISTS']])}
<h3>Side by side or one below the other</h3>
<p>Many questions can be answered in two ways. Decide by what you want to have at the end.</p>
<ul><li>Do you want further information about the same thing, such as the name next to the order? Side by side. A join.</li><li>Do you want more of the same thing, such as the customers from two branches? One below the other. A set operation.</li><li>Do you only want to know which ones are here and not there, and you need further columns as well? Then <code>NOT EXISTS</code> is usually handier, because EXCEPT always compares the whole row.</li></ul>
{scene('checking a data migration', '<p>A company copies its customers table from an old system to a new one. To prove nothing was lost or changed, an engineer runs <code>SELECT * FROM old_customers EXCEPT SELECT * FROM new_customers</code> and then the same the other way round. Two empty results mean the tables hold exactly the same rows, including rows with NULLs.</p>')}
<h3>What fits together and what does not</h3>
<p>The number of columns must be the same. Beyond that SQLite is generous and will also stack a price under a name. It makes no sense, but there is no complaint. PostgreSQL is stricter. So pay attention yourself to whether the second column above and the second column below mean the same thing. If somebody has swapped the columns <code>city</code> and <code>name</code> in one of the two, half of your customers will afterwards be called &ldquo;Pune&rdquo;.</p>
{K.lab('l-both', 'm', 'Cities with customers and a warehouse', 'List the cities that appear in both <code>customers</code> and <code>warehouses</code>.', 'SELECT city FROM customers INTERSECT SELECT city FROM warehouses;', hint='INTERSECT keeps the overlap.', why='Only rows present in both results survive INTERSECT.')}
<h3>Several operations in a row</h3>
<p>You can chain them: A <code>UNION</code> B <code>EXCEPT</code> C. Then the question arises who goes first, just as with plus and times. The standard says that <code>INTERSECT</code> binds more strongly than the two others. PostgreSQL keeps to this. SQLite does not. It simply works from the top to the bottom.</p>
<p><code>SELECT 1 UNION ALL SELECT 2 INTERSECT SELECT 2</code> therefore gives only the 2 in SQLite, because first the 1 and the 2 are put together and then everything is compared with the 2. According to the standard it would be the 1 and the 2.</p>
<p>The remedy is simple. Never write a chain of which somebody has to know the order of precedence. Put the first two into a step with <code>WITH</code> or into brackets as a derived table, give it a name, and then do the next operation. Whoever reads it later will thank you, and it means the same in every database.</p>
<h3>Why the answer sometimes comes out sorted</h3>
<p>If you try out <code>UNION</code> a few times, you will notice that the result is often sorted from small to large, although nobody asked for it. This is because of the way in which the duplicates are found. SQLite puts the rows into a sorted list, because equal ones then stand next to each other.</p>
<p>Do not rely on that. A different system finds duplicates with drawers instead of with sorting, and then the order is mixed. Even in the same system it can change with the next version. If the order is important to you, say so with <code>ORDER BY</code>.</p>
''', kw=['NULL in set operations', 'compare tables', 'data migration check', 'EXCEPT vs NOT EXISTS'])
K.talk('rules', '''Set operations compare whole rows, and in this one place NULLs count as equal. So INTERSECT of NULL and NULL gives back one NULL row, even though
NULL equals NULL is still unknown in a WHERE test. That makes EXCEPT a neat tool for checking that two tables hold exactly the same rows. Engineers
moving data to a new system run old except new, and new except old, and two empty answers prove the copy is perfect. Every set operation also has
a join or subquery twin, for example EXCEPT behaves like NOT EXISTS. Think of comparing two class lists side by side, line by line, to make sure
no child was left out.''')

K.lesson('levels', 'From intuition to research', f'''
<h3>From the guest list to set theory</h3>
{ladder(
    '<p>UNION pours two lists together, INTERSECT keeps what both share, EXCEPT takes one list away from the other.</p>',
    '<p>Set operations need union compatible inputs: the same number of columns with compatible types. Duplicates are removed unless you write ALL.</p>',
    '<p>In relational algebra these are union (∪), intersection (∩) and difference (−). SQL’s bag versions with ALL follow multiset rules: UNION ALL adds counts, INTERSECT ALL takes the smaller count, EXCEPT ALL subtracts counts.</p>',
    '<p>Engines implement duplicate removing set operations with sorting or hashing, much like GROUP BY. In SQLite, EXPLAIN QUERY PLAN shows a line such as COMPOUND QUERY with a temporary B-tree for UNION.</p>')}
{deep('UNION ALL as a view over partitions', '<p>Before native partitioning existed, people split a big table by year into sales_2024, sales_2025 and so on, then made one view: <code>SELECT * FROM sales_2024 UNION ALL SELECT * FROM sales_2025</code>. Queries on the view read every part, and some engines can skip parts whose CHECK rules exclude the requested dates.</p>')}
<h3>A second example: two choirs in Aarhus</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Aarhus in Denmark two choirs want to give a concert together. Each has an address list. Freja is to make one out of the two, for the shared bus and for the shared soup.</p>
<p>She writes a <code>UNION</code>. 71 people. The bus has 72 seats, and everybody is relieved. On the day itself 64 people are standing there, and nobody has been forgotten. Where did the seven go? Her friend Mikkel looks at the list. &ldquo;Anne Holm&rdquo; and &ldquo;Anne Holm&rdquo; with a different telephone number. For <code>UNION</code> these are two different rows, because it compares everything and not only the name. Seven people sing in both choirs and had given their mobile number in one and the landline in the other.</p>
<p>For the soup she takes only the names, <code>SELECT name FROM a UNION SELECT name FROM b</code>. 63. Now it is one too few. There are really two people called Lars Nielsen, a tenor and a bass, and they do not know one another. Now they do.</p>
<p>&ldquo;So neither is right,&rdquo; says Freja. Mikkel shakes his head. &ldquo;Both are right. You asked twice which rows are the same. But you wanted to know which people are the same.&rdquo; They add the date of birth, and there are 64.</p>
<p>Then they want to know who sings in both. <code>INTERSECT</code> with name and date of birth, seven rows. These seven are asked to stand in the middle, because they know all the songs. And with <code>EXCEPT</code> Freja finds out which songs only one of the choirs has in its repertoire. There are twelve, and they become the encore.</p>
<h3>Choosing in half a minute</h3>
<p>When you have a question with two lists, ask yourself three small things one after the other.</p>
<p>Do both lists contain the same kind of thing? Customers and employees are both people, so one can put them under each other. Customers and orders are different kinds. These are joined.</p>
<p>Do I want everything, what both have in common, or the difference? Everything is <code>UNION ALL</code>. Common is <code>INTERSECT</code>. The difference is <code>EXCEPT</code>, and here you also have to say from whose point of view.</p>
<p>And by what do I recognize that two things are the same? If the whole row is to be the same, set operations are right. If it is only a part of it, such as the number of the customer, then first cut both lists down to this part. Freja in the example above forgot the third question twice in a row, once in one direction and once in the other. It is the one that costs the most time, and it is the only one that the database cannot answer for you.</p>
<h3>A wrong belief: UNION tidies up my data</h3>
<p><code>UNION</code> crosses out rows that are exactly the same. It does not tidy up. A blank too many, a different way of spelling, another telephone number, and two rows remain. Conversely it crosses out real things if they happen to look the same. Whoever uses it as a cleaning cloth removes the wrong things and leaves the dirt.</p>
<p>If duplicates appear and should not be there, first ask where they come from. Usually a join has multiplied rows further up. Then <code>UNION</code> or <code>DISTINCT</code> is a plaster on a pipe that is leaking.</p>
<h3>What you should take with you</h3>
<ul><li>Joins make a table wider, set operations make it longer.</li><li><code>UNION</code> crosses out what is the same, <code>UNION ALL</code> keeps everything and is faster.</li><li><code>INTERSECT</code> is the middle of the two circles, <code>EXCEPT</code> the left without the middle.</li><li>With <code>EXCEPT</code> the order counts.</li><li>The whole row is compared, and here two NULLs count as equal.</li><li><code>ORDER BY</code> stands once at the very end.</li><li><code>A EXCEPT B</code> and <code>B EXCEPT A</code> both empty: the two are identical.</li></ul>
<p>Something for today: write two small lists with <code>SELECT ... UNION ALL SELECT ...</code>, your favourite dishes and those of a friend. Then find out with one query each what you have in common and what only you like.</p>
''', kw=['union compatible', 'multiset', 'bag semantics', 'INTERSECT ALL', 'EXCEPT ALL', 'partition view'])
K.talk('levels', '''One more climb. For a beginner, UNION pours lists together, INTERSECT keeps what both share, and EXCEPT takes one list away from another. At college
level, the inputs must be union compatible, with the same number of columns and similar types. At masters level, these are union, intersection and
difference from relational algebra, and the ALL versions follow multiset rules, adding, taking the smaller count, or subtracting counts. At research
level, engines remove duplicates with sorting or hashing, just like GROUP BY. Think of a shop that merges stock lists from two branches at the end
of the day.''')

K.quiz('e', 'UNION removes', ['Nothing', 'Duplicate rows', 'NULL rows', 'The second query'], 1, 'Each once.', 'UNION removes duplicates, UNION ALL keeps them.')
K.quiz('e', 'Which keeps rows in both results?', ['UNION', 'INTERSECT', 'EXCEPT', 'UNION ALL'], 1, 'Overlap.', 'INTERSECT is the overlap.')
K.quiz('e', 'Oracle’s name for EXCEPT is', ['DIFF', 'MINUS', 'REMOVE', 'WITHOUT'], 1, 'Subtract.', 'Oracle uses MINUS.')
K.quiz('e', 'Two queries in a UNION must have the same', ['Table', 'Number of columns', 'WHERE', 'Row count'], 1, 'Stacked.', 'Rows are stacked column by column.')
K.quiz('m', 'Where does ORDER BY go in a UNION?', ['After each SELECT', 'Once at the end', 'Before UNION', 'It is not allowed'], 1, 'Whole result.', 'It sorts the combined result.')
K.quiz('m', 'Which is faster when duplicates do not matter?', ['UNION', 'UNION ALL', 'Same speed', 'INTERSECT'], 1, 'No dedupe.', 'UNION ALL skips the duplicate removal.')
K.quiz('m', 'A EXCEPT B equals B EXCEPT A', ['Always', 'Never in general', 'Only with ALL', 'Only for numbers'], 1, 'Order matters.', 'Difference is not symmetric.')
K.quiz('m', 'The result column names of a UNION come from', ['The second query', 'The first query', 'Both', 'They are numbered'], 1, 'First.', 'Put aliases in the first query.')
K.quiz('h', 'In a set operation, two NULLs are treated as', ['Different', 'Equal', 'An error', 'Removed'], 1, 'Indistinct.', 'Set operations treat NULLs as the same value.')
K.quiz('h', 'Which join form matches A EXCEPT B on a key?', ['INNER JOIN', 'LEFT JOIN ... WHERE b.key IS NULL', 'CROSS JOIN', 'RIGHT JOIN'], 1, 'Anti join.', 'Keep A rows with no B partner.')
K.quiz('x', 'Under bag semantics, a row appears 3 times in A and 1 time in B. How many times in A EXCEPT ALL B?', ['0', '1', '2', '3'], 2, 'Subtract counts.', '3 − 1 = 2.')

n_union = value('shop', 'SELECT count(*) FROM (SELECT city FROM customers WHERE city IS NOT NULL UNION SELECT city FROM warehouses)')
n_all = value('shop', 'SELECT count(*) FROM (SELECT city FROM customers WHERE city IS NOT NULL UNION ALL SELECT city FROM warehouses)')
n_int = value('shop', 'SELECT count(*) FROM (SELECT city FROM customers INTERSECT SELECT city FROM warehouses)')
n_exc = value('shop', 'SELECT count(*) FROM (SELECT city FROM customers WHERE city IS NOT NULL EXCEPT SELECT city FROM warehouses)')
K.calc('e', 'How many rows does the customer cities UNION warehouse cities query return (NULL left out)?', str(n_union), 'Each city once.',
       ['Customer cities: Pune, Delhi, Chennai, Bhubaneswar.', 'Warehouses add Mumbai and Kolkata.', eq(f'{n_union} cities')], check=n_union)
K.calc('e', 'And with UNION ALL?', str(n_all), 'Every row kept.',
       ['7 customers have a city.', '4 warehouses.', eq(f'7 + 4 = {n_all}')], check=n_all)
K.calc('m', 'How many cities are in both lists (INTERSECT)?', str(n_int), 'The overlap.',
       ['Customer cities: Pune, Delhi, Chennai, Bhubaneswar.', 'Warehouse cities: Pune, Mumbai, Chennai, Kolkata.', eq('Pune and Chennai: 2')], check=n_int)
K.calc('m', 'How many customer cities have no warehouse (EXCEPT)?', str(n_exc), 'First minus second.',
       ['Customer cities: Pune, Delhi, Chennai, Bhubaneswar.', 'Remove Pune and Chennai.', eq('Delhi and Bhubaneswar: 2')], check=n_exc)
K.calc('m', 'Check: |A ∪ B| = |A| + |B| − |A ∩ B| for the distinct city sets. What is |A| + |B| − |A ∩ B|?', str(4 + 4 - n_int), '4 distinct customer cities, 4 warehouse cities.',
       ['|A| = 4, |B| = 4.', f'|A ∩ B| = {n_int}.', eq(f'4 + 4 − {n_int} = {8 - n_int}, the same as the UNION count')], check=8 - n_int)
K.calc('h', 'Total warehouse capacity in cities where we also have customers?', str(value('shop', 'SELECT sum(capacity) FROM warehouses WHERE city IN (SELECT city FROM customers)')), 'Pune and Chennai.',
       ['Pune 5000.', 'Chennai 4000.', eq('9000')], check=value('shop', 'SELECT sum(capacity) FROM warehouses WHERE city IN (SELECT city FROM customers)'))
K.calc('h', 'A row is in A 3 times and in B 1 time. How many times is it in A UNION ALL B?', '4', 'Add counts.',
       ['UNION ALL keeps every row.', '3 from A and 1 from B.', eq('3 + 1 = 4')], check=4)
K.calc('h', 'How many rows does SELECT NULL INTERSECT SELECT NULL return?', '1', 'NULLs are equal here.',
       ['Set operations treat NULLs as the same value.', 'So the NULL row is in both inputs.', eq('1 row')], check=value('', 'SELECT count(*) FROM (SELECT NULL INTERSECT SELECT NULL)'))

K.must('Stacking', 'UNION, UNION ALL, INTERSECT and EXCEPT stack results. Same number of columns, names from the first query, ORDER BY once at the end.')
K.must('Duplicates', 'UNION, INTERSECT and EXCEPT remove duplicates. UNION ALL keeps them and is faster.')
K.must('EXCEPT', 'Rows of the first query missing from the second. Order matters. MINUS in Oracle.')
K.must('NULLs', 'Set operations treat NULLs as equal, so EXCEPT compares tables safely.')
K.must('Twins', 'INTERSECT is like EXISTS, EXCEPT like NOT EXISTS or an anti join.')

T = K.topic(
    slug='sql-setops', topic='sql-setops', step=(3, 'Many tables', 'sql-many', 'Keys and relationships, every kind of join, subqueries and set operations.', 'Intermediate'),
    title='Set operations: UNION, INTERSECT and EXCEPT', short='Set operations', badge='3.4', minutes=30, added='2026-11-23',
    lead='Stack query results with UNION and UNION ALL, find overlaps with INTERSECT and differences with EXCEPT, and use them to compare whole tables safely.',
    desc='UNION and UNION ALL, INTERSECT, EXCEPT and MINUS, column count and naming rules, ORDER BY on a compound select, NULLs in set operations, comparing tables, bag semantics.',
    summary='UNION, UNION ALL, INTERSECT and EXCEPT, their rules, and comparing tables.',
    keywords=['UNION', 'UNION ALL', 'INTERSECT', 'EXCEPT', 'MINUS', 'set operations'],
    recap='<p>Set operations stack whole rows: UNION for either, INTERSECT for both, EXCEPT for first only, with NULLs treated as equal.</p>')
