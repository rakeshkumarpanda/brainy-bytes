# Chapter 6.3: query patterns that solve real problems: top N per group, gaps and islands, pivoting with conditional
# aggregation and FILTER, finding and removing duplicates, percent of total, and working with JSON columns.
# Sources: sqlite.org windowfunctions.html, lang_aggfunc.html (FILTER clause on aggregates since 3.30.0), json1.html
# (json_extract, -> and ->> operators since 3.38.0, json_each, json_group_array, json_object), lang_corefunc.html,
# postgresql.org functions-json.html, Itzik Ben-Gan's writing on gaps and islands (the row number difference method).
from cvkit import fx, fxs, ladder, scene, note, deep, table, steps, eq
from sqlkit import SKit, pk, value, grid

K = SKit()

K.lesson('topn', 'Top N per group', f'''
<h3>The best two of each class go to the final</h3>
<p>At the school reading competition there are four classes, and from each class the two best go to the final. The headmaster has a list with all the points. He could sort it and take the first eight. But then perhaps six come from class 4b, and class 4c is not represented at all.</p>
<p>&ldquo;The first N of all&rdquo; and &ldquo;the first N of each group&rdquo; are two different questions. The first is solved by <code>LIMIT</code>. For the second the list has to be cut into four, and one starts counting from the beginning in each part.</p>
<p>Experienced people recognize such questions at once, just as a mechanic recognizes a noise. This chapter is a collection of such noises. For each there is a solution that one has seen once and then uses for the rest of one&rsquo;s life.</p>
{K.sql('top2', """WITH ranked AS (
  SELECT name, category, price,
         ROW_NUMBER() OVER (PARTITION BY category ORDER BY price DESC, id) AS rn
  FROM products
)
SELECT category, name, price FROM ranked
WHERE rn <= 2
ORDER BY category, rn;""", title='The two dearest products in each category', notes={3: 'Number the rows inside each category, dearest first. id breaks ties.', 7: 'Keep the first two of every category.'})}
<p>In the step <code>ranked</code> each product gets a number, starting from 1 in each category, the dearest first. In the outer query only the numbers 1 and 2 remain. Four categories, two each, eight rows.</p>
<p>This has to be done in two steps, as you know from the previous chapter. First everyone needs a number, only then can one filter by it. Look at the end of the sorting: <code>price DESC, id</code>. If two products had the same price, the <code>id</code> would decide. So the result is the same each time that it is run.</p>
<h3>Without a window</h3>
{K.sql('latest', """SELECT c.name, o.id, o.order_date
FROM customers c
JOIN orders o ON o.customer_id = c.id
WHERE o.order_date = (SELECT MAX(o2.order_date) FROM orders o2
                      WHERE o2.customer_id = c.id);""", title='The same idea with a correlated subquery', notes={4: 'Works in every engine, even without window functions. Ties on the date would return both rows.'})}
<p>&ldquo;The latest order of each customer&rdquo; is the same question with N equal to one. Here it is solved in the old way. For each order the inner query asks what the latest date of this customer is, and only the orders with exactly this date remain.</p>
<p>It reads almost like a sentence, and it works in each database, even in very old ones. But there is a difference that matters. If Asha had ordered twice on her last day, both orders would come out. With <code>ROW_NUMBER</code> it would be one. Neither is wrong. You only have to know which one you want.</p>
{table(['Want', 'Use'], [
    ['exactly N rows per group', 'ROW_NUMBER() ... WHERE rn <= N'],
    ['N, plus anyone tied with the Nth', 'RANK() ... WHERE rnk <= N'],
    ['the top N distinct values', 'DENSE_RANK() ... WHERE dr <= N'],
    ['one row per group, PostgreSQL only', 'SELECT DISTINCT ON (group) ... ORDER BY group, value DESC']])}
<p>The question about ties should always be asked aloud, and not of the computer, but of the person who wants the list. &ldquo;If two children have the same number of points and there is only one place left, do both go?&rdquo; The headmaster has an opinion about it. The database does not.</p>
{K.lab('l-top1', 'm', 'Top earner per department', 'From the company database, show the <code>dept_id</code>, <code>name</code> and <code>salary</code> of the highest paid employee in each department. Leave out Zoya, who has no department.',
"""WITH r AS (SELECT dept_id, name, salary, ROW_NUMBER() OVER (PARTITION BY dept_id ORDER BY salary DESC) AS rn FROM employees WHERE dept_id IS NOT NULL)
SELECT dept_id, name, salary FROM r WHERE rn = 1;""", db='company', hint='ROW_NUMBER() OVER (PARTITION BY dept_id ORDER BY salary DESC), then WHERE rn = 1 outside.', why='Each department has a single top earner here, so ROW_NUMBER and RANK agree.')}
''', kw=['top N per group', 'greatest per group', 'ROW_NUMBER filter', 'latest row per group', 'DISTINCT ON'])
K.talk('topn', '''A classic interview question is to find the top few rows in each group, such as the two most expensive products in every category. LIMIT works on
the whole result, not per group, so it cannot do this alone. The standard pattern ranks rows inside each group with ROW_NUMBER and PARTITION BY, in a
CTE, then keeps rows numbered two or less in the outer query. Use RANK instead if anyone tied with the last place should also appear. A correlated
subquery with MAX does the same job in engines without window functions. Think of picking the two tallest children from each class for the front row
of a school photo.''')

K.lesson('islands', 'Gaps and islands: finding streaks', f'''
<h3>The row of seats in the cinema</h3>
<p>You look at the seating plan. Occupied, occupied, occupied, free, free, occupied, occupied. You see at once: there are two free seats next to each other in the middle. Your eye forms groups out of the neighbouring seats without you doing anything for it.</p>
<p>A table cannot do this. It knows seat 4 and seat 5, but it does not know that they lie next to each other. This has to be calculated. The groups of neighbouring values are called islands, and the holes in between are called gaps.</p>
<p>The trick for it is one of the prettiest in the whole subject. Think of a queue in which everybody holds a slip with their seat number, and besides one counts them through: one, two, three. As long as no seat is missing, both numbers grow by one each time. Their difference remains the same. As soon as a gap comes, the seat number jumps and the counting does not. The difference changes.</p>
{pk('sqisland')}
<p>Go through it in the animation with the given days. Days 1, 2, 3 get the numbers 1, 2, 3, difference 0. Day 6 is the fourth, difference 2. Day 7 is the fifth, difference 2 again. Then enter your own days, for example those on which you did sport last month.</p>
{K.sql('streak', """CREATE TABLE logins (day INTEGER);
INSERT INTO logins VALUES (1), (2), (3), (6), (7), (9), (10), (11), (12);
SELECT MIN(day) AS first_day, MAX(day) AS last_day, COUNT(*) AS streak
FROM (SELECT day, day - ROW_NUMBER() OVER (ORDER BY day) AS grp FROM logins)
GROUP BY grp ORDER BY first_day;""", db='', title='Three streaks of logins', notes={4: 'Same grp value means same streak.', 5: 'One row per island.'})}
<p>Three islands come out: day 1 to 3, day 6 to 7, day 9 to 12. The difference itself, so the 0, the 2 and the 3, has no meaning. You only use it as a label that the days of an island have in common. After that a quite normal <code>GROUP BY</code> does the rest: first day, last day, number.</p>
{steps('The row number trick with dates', [
    'Convert each date to a day number with julianday(d).',
    'Subtract ROW_NUMBER() OVER (ORDER BY d).',
    'GROUP BY the difference. Each group is one unbroken run of dates.',
    eq('day − row number is constant inside an island')])}
<p>With a date there is a small extra step, because one cannot subtract 3 from &ldquo;2025-06-07&rdquo; just like that. <code>julianday</code> makes a running day number out of the date, and then it works as before.</p>
<p>One condition has to be fulfilled for this: each day may occur only once. If somebody logs in twice on day 2, the counting goes on although the day does not, and the island breaks apart. So first <code>SELECT DISTINCT day</code>, then the trick.</p>
<h3>Asking for the holes</h3>
{K.sql('gaps', """CREATE TABLE seats (no INTEGER);
INSERT INTO seats VALUES (1), (2), (3), (6), (7), (9), (10), (11), (12);
SELECT no + 1 AS gap_from, next_no - 1 AS gap_to
FROM (SELECT no, LEAD(no) OVER (ORDER BY no) AS next_no FROM seats)
WHERE next_no - no > 1;""", db='', title='The gaps: missing seat numbers', notes={4: 'LEAD looks at the next booked seat.', 5: 'A jump of more than 1 means seats are missing in between.'})}
<p>This is the opposite question: which seats are missing. For this one looks at the next occupied seat for each occupied one. From 3 the next is 6. The jump is larger than one, so 4 and 5 are missing. From 7 the next is 9, so 8 is missing.</p>
<p>In the office this is used for invoice numbers. The tax office wants the numbers to run without a gap. If 2041 is missing, somebody asks where it is. A query with five lines finds all the gaps in a whole year, and one can look for the reason before the letter comes.</p>
{K.lab('l-island', 'h', 'Longest streak', 'The table <code>logins (day INTEGER)</code> holds days 1, 2, 3, 6, 7, 9, 10, 11, 12. Return one value <code>best</code>: the length of the longest streak.',
"""SELECT MAX(n) AS best FROM (SELECT COUNT(*) AS n FROM (SELECT day - ROW_NUMBER() OVER (ORDER BY day) AS g FROM logins) GROUP BY g);""", db='', setup="CREATE TABLE logins (day INTEGER); INSERT INTO logins VALUES (1), (2), (3), (6), (7), (9), (10), (11), (12);", hint='Count the rows of each island, then take MAX of those counts.', why='Days 9 to 12 make the longest streak, 4 days.')}
''', kw=['gaps and islands', 'streak', 'consecutive days', 'row number difference', 'LEAD gap', 'missing numbers'])
K.talk('islands', '''Streaks of consecutive days and runs of the same value are called islands, and the holes between them are gaps. Here is a neat trick. Number the
rows in order with ROW_NUMBER, then subtract that number from the day. Inside a streak, both go up by one each row, so the difference stays the same.
After a gap, the day jumps but the row number does not, so the difference changes. Group by the difference and each group is one streak. In the
animation, type your own login days and watch the colours split into islands. LEAD finds the gaps by comparing each value with the next. Think of a
fitness app counting your longest run of workout days.''')

K.lesson('pivot', 'Pivoting rows into columns', f'''
<h3>Turning the timetable round</h3>
<p>There are two ways to write down a timetable. One is a list: Monday, first lesson, maths. Monday, second lesson, German. Tuesday, first lesson, sport. The other is the grid that hangs on the fridge, with the days along the top.</p>
<p>The computer likes the list. A new lesson is a new row, nothing else changes. The human being likes the grid. You see at a glance that there is a free lesson on Wednesday. Both contain the same, and turning the one into the other is called pivoting.</p>
{K.sql('pivot', """SELECT c.name,
       COUNT(CASE WHEN o.status = 'delivered' THEN 1 END) AS delivered,
       COUNT(CASE WHEN o.status = 'pending'   THEN 1 END) AS pending,
       COUNT(*) FILTER (WHERE o.status = 'shipped')      AS shipped
FROM customers c JOIN orders o ON o.customer_id = c.id
GROUP BY c.id ORDER BY c.name;""", title='Orders per customer, one column per status', notes={2: 'CASE gives 1 for matching rows and NULL otherwise, and COUNT skips NULLs.', 4: 'FILTER is the tidier standard form, in SQLite 3.30+ and PostgreSQL.'})}
<p>Look at the first column and read it like an instruction for a person with a tally sheet: &ldquo;for each order of this customer, look at whether it was delivered. If yes, write a 1, otherwise write nothing. Then count the ones.&rdquo;</p>
<p><code>CASE</code> without <code>ELSE</code> gives <code>NULL</code>, and <code>COUNT</code> skips <code>NULL</code>. If you wrote <code>ELSE 0</code>, the zeros would be counted too, and in each column there would be the number of all orders. This mistake is popular, because the query runs through without complaint. With <code>SUM</code> on the other hand <code>ELSE 0</code> would be right.</p>
<p>The third column does the same in a more modern spelling. <code>COUNT(*) FILTER (WHERE ...)</code> says it almost in words.</p>
{K.sql('report', """SELECT s.name,
       MAX(CASE WHEN m.course_id = 1 THEN m.score END) AS algebra,
       MAX(CASE WHEN m.course_id = 2 THEN m.score END) AS physics,
       MAX(CASE WHEN m.course_id = 3 THEN m.score END) AS poetry
FROM students s LEFT JOIN marks m ON m.student_id = s.id
GROUP BY s.id ORDER BY s.id;""", db='school', title='A report card: one row per student', notes={2: 'MAX picks the single score, or NULL when the student has none.'})}
<p>Here a report card is created. For each student there are several rows with marks, and out of them comes one row with several columns. <code>MAX</code> looks strange at this place, since nobody is looking for the largest value. But <code>GROUP BY</code> demands that one value is made out of the group, and if there is only one, then the largest is exactly this one.</p>
<p>Hari has no mark at all and still stands in the list, thanks to the <code>LEFT JOIN</code>. Three empty boxes also tell you something.</p>
{table(['Engine', 'Pivot syntax'], [
    ['Every engine', 'conditional aggregation with CASE, as above'],
    ['SQL Server, Oracle', 'PIVOT ( aggregate FOR column IN (values) )'],
    ['PostgreSQL', 'FILTER, or crosstab() from the tablefunc extension'],
    ['DuckDB, Snowflake', 'PIVOT and UNPIVOT statements']])}
{note('The columns of a pivot must be known when you write the query. A pivot with columns decided by the data needs dynamic SQL built by a program.', 'tip')}
<h3>Where the pivot belongs</h3>
<p>Do not save the grid. If the report card were a table, a new subject would mean a new column, and all programs would have to be changed. Store the list and turn it only at the last moment, when a human being wants to look at it.</p>
<p>If you receive a spreadsheet with twelve columns for the twelve months, do it the other way round at once: turn the columns into rows and save the list. The box at the end of this chapter shows how. Then &ldquo;the best month&rdquo; is again a simple question.</p>
{K.lab('l-pivot', 'm', 'Stock by category', 'Return one row with three columns: <code>stationery</code>, <code>kitchen</code> and <code>sports</code>, each the total stock of that category.',
"""SELECT SUM(CASE WHEN category = 'Stationery' THEN stock END) AS stationery,
       SUM(CASE WHEN category = 'Kitchen' THEN stock END) AS kitchen,
       SUM(CASE WHEN category = 'Sports' THEN stock END) AS sports
FROM products;""", hint='One SUM(CASE WHEN category = ... THEN stock END) per column, no GROUP BY.', why='Without GROUP BY the whole table is one group, and each SUM picks its own category.')}
''', kw=['pivot', 'conditional aggregation', 'CASE WHEN', 'FILTER', 'crosstab', 'PIVOT', 'report card'])
K.talk('pivot', '''A pivot turns values in rows into columns, such as one row per customer with a column for each order status. The portable way is conditional
aggregation. For each column, write COUNT or SUM around a CASE that keeps only the rows for that column, and group by the customer. COUNT skips the
NULLs that CASE gives for other rows. Newer engines accept a FILTER clause, which reads more cleanly, and SQL Server and Oracle have a PIVOT keyword.
The column names must be known when you write the query. Think of a teacher copying marks from a long list into a grid with one column per subject.''')

K.lesson('dupes', 'Duplicates and percent of total', f'''
<h3>The same person on the list three times</h3>
<p>The village festival needs helpers. There is a list in the bakery, one in the school and one on the web. In the evening someone copies all three together. Hanna is on it three times: as &ldquo;Hanna Berg&rdquo;, as &ldquo;H. Berg&rdquo; and once more with a new telephone number.</p>
<p>Duplicates are normal as soon as data come from people. They come about through double clicks, through two lists, through spelling mistakes. The first question is therefore not how one gets rid of them. It is: by what do I recognize that it is the same.</p>
{K.sql('finddup', """CREATE TABLE signups (email TEXT, name TEXT, signed_on TEXT);
INSERT INTO signups VALUES ('asha@mail.in', 'Asha', '2025-06-01'), ('ravi@mail.in', 'Ravi', '2025-06-02'),
  ('asha@mail.in', 'Asha P', '2025-06-03'), ('meera@mail.in', 'Meera', '2025-06-03'), ('ravi@mail.in', 'Ravi', '2025-06-05');
SELECT email, COUNT(*) AS copies FROM signups
GROUP BY email HAVING COUNT(*) > 1;""", db='', title='Find emails that appear more than once', notes={5: 'GROUP BY the column that should be unique, HAVING COUNT > 1.'})}
<p>Here the email is what decides. One groups by it and shows only those groups that have more than one row. Asha is in there twice, though once as &ldquo;Asha&rdquo; and once as &ldquo;Asha P&rdquo;. If one had grouped by name and email together, this case would have been missed. The choice of the column decides what is regarded as the same.</p>
<p>Before that it is worth ironing the values smooth. <code>lower(trim(email))</code> turns &ldquo; Asha@Mail.in&rdquo; and &ldquo;asha@mail.in&rdquo; into the same thing. Without this step you find only the duplicates that somebody typed in exactly the same way, and that is the smaller part.</p>
<h3>Keeping one of them</h3>
{K.sql('dedupe', """CREATE TABLE signups (email TEXT, name TEXT, signed_on TEXT);
INSERT INTO signups VALUES ('asha@mail.in', 'Asha', '2025-06-01'), ('ravi@mail.in', 'Ravi', '2025-06-02'),
  ('asha@mail.in', 'Asha P', '2025-06-03'), ('meera@mail.in', 'Meera', '2025-06-03'), ('ravi@mail.in', 'Ravi', '2025-06-05');
DELETE FROM signups WHERE rowid IN (
  SELECT rowid FROM (
    SELECT rowid, ROW_NUMBER() OVER (PARTITION BY email ORDER BY signed_on) AS rn FROM signups)
  WHERE rn > 1);
SELECT * FROM signups ORDER BY email;""", db='', title='Keep the earliest signup of each email', notes={6: 'Number the copies of each email, oldest first.', 7: 'Delete every copy after the first.', 8: 'Then add UNIQUE on email so it cannot happen again.'})}
<p>This is again the pattern with the number. Within each email the rows are numbered, the oldest first. Number 1 stays, all others go. Three rows remain.</p>
<p>Whether one keeps the oldest or the newest is a decision about the content. For the date of joining the oldest is the right one. For the telephone number the newest would be better. In a careful clean up one therefore does not simply delete, but first builds the best row out of both. And before the <code>DELETE</code> you run the same condition as a <code>SELECT</code>. You know this rule from chapter 4.2.</p>
<p>After that comes the step which many forget: a <code>UNIQUE</code> rule on the email. Without it you tidy up the same mess again next month.</p>
<h3>What share of the whole</h3>
{K.sql('pct', """SELECT category, SUM(stock) AS stock,
       ROUND(100.0 * SUM(stock) / SUM(SUM(stock)) OVER (), 1) AS pct
FROM products GROUP BY category ORDER BY pct DESC;""", title='Percent of total: a window over a GROUP BY', notes={2: 'SUM(SUM(stock)) OVER (): the inner SUM is per group, the outer window adds all groups. 100.0 avoids integer division.'})}
<p>&ldquo;Stationery has 260 pieces&rdquo; is a number. &ldquo;Two thirds of our stock is stationery&rdquo; is a statement. For this one needs the sum of the group and the sum of everything in the same row.</p>
<p><code>SUM(SUM(stock)) OVER ()</code> looks like a typing error and is none. Read it from the inside to the outside. The inner <code>SUM</code> makes 260 out of the category. The outer one with <code>OVER ()</code> looks at all the groups and adds them up: 395. The division gives 65.8 per cent. At the end you can check it yourself: 65.8 and 17.2 and 10.6 and 6.3 make 99.9. The missing tenth is lost in rounding, and one should know this before somebody asks about it in the meeting.</p>
{note('rowid is SQLite’s hidden row number. PostgreSQL has ctid, and elsewhere you use the primary key. The pattern is the same: number the copies, delete all but number 1.', 'tip')}
{K.lab('l-dupes', 'm', 'Count the duplicate copies', 'In <code>signups</code>, return one value <code>extra</code>: how many rows would be deleted if you kept only one row per email.',
"""SELECT COUNT(*) - COUNT(DISTINCT email) AS extra FROM signups;""", db='', setup="""CREATE TABLE signups (email TEXT, name TEXT, signed_on TEXT);
INSERT INTO signups VALUES ('asha@mail.in', 'Asha', '2025-06-01'), ('ravi@mail.in', 'Ravi', '2025-06-02'), ('asha@mail.in', 'Asha P', '2025-06-03'), ('meera@mail.in', 'Meera', '2025-06-03'), ('ravi@mail.in', 'Ravi', '2025-06-05');""", hint='All rows minus the number of distinct emails.', why='5 rows, 3 distinct emails, so 2 extra copies.')}
''', kw=['duplicates', 'dedupe', 'remove duplicates', 'rowid', 'percent of total', 'ratio to total', 'HAVING COUNT > 1'])
K.talk('dupes', '''Real data often arrives with duplicates, like the same person signing up twice. To find them, group by the column that should be unique and keep groups
with a count above one. To remove them, number the copies of each email with ROW_NUMBER, oldest first, and delete every row numbered two or more. Then
add a unique rule so it cannot happen again. Another everyday pattern is percent of total. A window SUM over a grouped SUM gives the grand total on
every row, and multiplying by one hundred point zero avoids integer division. Think of a teacher who finds two copies of the same admission form and
keeps the first.''')

K.lesson('json', 'JSON inside a database', f'''
<h3>The drawer labelled &ldquo;various&rdquo;</h3>
<p>In each household there is one. In it lie batteries, a tape measure, the key for something. For things that do not fit anywhere else it is wonderful. If one puts everything in it, one never finds anything again.</p>
<p>A JSON column is the drawer &ldquo;various&rdquo; of the database. For each row something different may be in it. With one event there is an amount, with the other there is none. If one wanted a separate column for each possible detail, one would have two hundred columns, and most of them would be empty.</p>
{K.sql('jsonread', """CREATE TABLE events (id INTEGER PRIMARY KEY, data TEXT);
INSERT INTO events (data) VALUES
 ('{"user": "asha", "action": "buy", "items": ["pen", "book"], "amount": 180}'),
 ('{"user": "ravi", "action": "view", "items": ["lamp"]}'),
 ('{"user": "asha", "action": "buy", "items": ["lamp"], "amount": 1250}');
SELECT id, data ->> '$.user' AS user, json_extract(data, '$.amount') AS amount,
       json_array_length(data, '$.items') AS n_items
FROM events;""", db='', title='Read fields out of JSON text', notes={6: "->> returns a plain SQL value. json_extract does the same with a function call.", 7: 'Length of the items array.'})}
<p>In the column <code>data</code> there is a text. For the database it is at first simply a long word. The operator <code>-&gt;&gt;</code> reaches into it and fetches the value for a name. <code>'$.user'</code> is the way there: the dollar sign is the whole, and after the dot comes the name.</p>
<p>In the second event there is no amount. There is no error, there stands <code>NULL</code>. This is the kind clerk from chapter 4.1 again. If somebody has once written <code>amout</code> by mistake, you do not notice it either, you only get one <code>NULL</code> too many. With a real column the database would have complained.</p>
<h3>Making rows out of a list</h3>
{K.sql('jsoneach', """CREATE TABLE events (id INTEGER PRIMARY KEY, data TEXT);
INSERT INTO events (data) VALUES
 ('{"user": "asha", "items": ["pen", "book"]}'), ('{"user": "ravi", "items": ["lamp"]}'),
 ('{"user": "asha", "items": ["lamp"]}');
SELECT j.value AS item, COUNT(*) AS times
FROM events, json_each(events.data, '$.items') AS j
GROUP BY j.value ORDER BY times DESC;""", db='', title='json_each turns an array into rows', notes={6: 'One output row per array element, joined to its event.'})}
<p>In one event there can be several items, in a list inside square brackets. <code>json_each</code> unpacks this list and makes one row out of each entry. Then everything goes as usual: group, count, sort. The lamp was there twice, in two different events.</p>
{K.sql('jsonbuild', """SELECT category, json_group_array(name) AS names,
       json_object('count', COUNT(*), 'max_price', MAX(price)) AS info
FROM products GROUP BY category;""", title='Build JSON from rows', notes={1: 'Aggregate names into a JSON array.', 2: 'Make a JSON object from values.'})}
<p>And here is the way back. Out of rows one package is made that a program can use directly. For a website this is comfortable. It gets the category with the list of its products in one piece and does not have to put anything together itself.</p>
{table(['Engine', 'Read a field', 'Notes'], [
    ['SQLite', "data ->> '$.user'", 'JSON stored as text, functions json_extract, json_each'],
    ['PostgreSQL', "data ->> 'user'", 'jsonb type is binary and can be indexed with GIN'],
    ['MySQL', "data ->> '$.user'", 'JSON type, generated columns for indexing'],
    ['SQL Server', "JSON_VALUE(data, '$.user')", 'OPENJSON turns arrays into rows']])}
{note('JSON is handy for data whose shape varies. Fields you filter or join on every day usually deserve real columns, which get types, constraints and simple indexes.', 'tip')}
<h3>When something should move out of the drawer</h3>
<p>There is a simple sign. If you reach into the same place in the JSON for the third time in order to filter by it, it belongs in a column of its own. There it gets a type, a rule and, if needed, an index.</p>
<p>A good compromise that you will meet often: the fixed facts are columns, the rest is JSON. So the table of events has <code>user_id</code>, <code>happened_at</code> and <code>kind</code> as columns, and only the details that differ from one kind to the other lie in the drawer.</p>
{K.lab('l-json', 'h', 'Total spend from events', 'The table <code>events (data TEXT)</code> holds JSON like <code>{{"user": "asha", "amount": 180}}</code>. Show each <code>user</code> and their total <code>amount</code> as <code>spent</code>, counting only events that have an amount.',
"""SELECT data ->> '$.user' AS user, SUM(data ->> '$.amount') AS spent FROM events WHERE data ->> '$.amount' IS NOT NULL GROUP BY user;""", db='', setup="""CREATE TABLE events (data TEXT);
INSERT INTO events VALUES ('{"user": "asha", "amount": 180}'), ('{"user": "ravi"}'), ('{"user": "asha", "amount": 1250}'), ('{"user": "ravi", "amount": 60}');""", hint="data ->> '$.user' and data ->> '$.amount', with WHERE ... IS NOT NULL and GROUP BY.", why='asha spent 180 + 1250 = 1430, ravi 60.')}
''', kw=['JSON', 'json_extract', '->>', 'json_each', 'json_group_array', 'json_object', 'jsonb', 'semi structured data'])
K.talk('json', '''Many apps store flexible data as JSON text in a column, such as settings, tags or the details of an event. Modern engines can look inside it with SQL.
In SQLite the arrow arrow operator, or json extract, pulls out a field as a normal value. json each turns an array into rows, so you can count how often
each item appears. json group array and json object go the other way and build JSON from rows, which is handy for sending data to a web page. JSON is
great for data whose shape varies, but fields you filter on every day usually deserve real columns. Think of a parcel with a packing list inside, which
you can read without unpacking everything.''')

K.lesson('levels', 'From intuition to research', f'''
<h3>From recognizing noises to relational algebra</h3>
{ladder(
    '<p>Many hard looking questions are known patterns: rank and filter for top N, row number tricks for streaks, CASE inside SUM for pivots.</p>',
    '<p>Learn to recognise the pattern behind a question. Window functions, CTEs and conditional aggregation solve most reporting tasks in a single statement.</p>',
    '<p>Each pattern has trade offs: correlated subqueries versus window functions, JSON versus columns, deleting duplicates versus preventing them with constraints. Read the query plan (chapter 7.2) to choose.</p>',
    '<p>Semi structured data in relational engines is an active field: binary JSON formats, JSON path standards (SQL:2016 added SQL/JSON), and automatic shredding of JSON into hidden columns for speed in systems such as Snowflake and SingleStore.</p>')}
{deep('Unpivot', '<p>The reverse of a pivot turns columns back into rows. Portable SQL uses UNION ALL: <code>SELECT name, \'algebra\' AS subject, algebra AS score FROM report UNION ALL SELECT name, \'physics\', physics FROM report</code>. SQL Server, Oracle and DuckDB also have an UNPIVOT keyword.</p>')}
<h3>A second example: the public library in Kaunas</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Rasa works in a public library in Kaunas. At the end of the year the town council wants a report, and it has five questions. She writes them one below the other and puts next to each the name of a pattern.</p>
<p>&ldquo;The three most borrowed books of each branch&rdquo; is the first N of each group. &ldquo;How many readers came for at least four weeks in a row&rdquo; is islands. &ldquo;Loans per branch and month as a table&rdquo; is a pivot. &ldquo;How many readers do we really have&rdquo; is duplicates. &ldquo;What share do the children&rsquo;s books have&rdquo; is per cent of the whole.</p>
<p>For the first one she asks back at once what is to happen with ties. The council had not thought about it. They agree on <code>RANK</code>, so that no author can complain.</p>
<p>The fourth has a surprise. There are 18,400 library cards. After ironing smooth the names and the dates of birth 16,950 people are left. The rest are people who lost their card and got a new one without the old one being cancelled. Rasa does not delete anything. She makes a list and lets the branches decide, because two of them look like the same person and are twins with similar first names.</p>
<p>With the islands she makes a mistake at first. She counts days in a row, and nobody comes to the library every day. What the council means are weeks. So she makes the week number out of each visit, removes the repetitions within the week, and only then applies the trick. Now there are 2,100 readers with a streak of four weeks or longer.</p>
<p>Her colleague Tomas wants to know how she thought of all this. She did not think of anything, she says. She recognized five old acquaintances.</p>
<h3>A wrong belief: &ldquo;one has to be able to invent such queries&rdquo;</h3>
<p>If one sees the trick with the row number for the first time, one thinks: I would never have come up with this. That is right, and it does not matter. Hardly anybody comes up with it. One has seen it somewhere, understood it, and now one owns it.</p>
<p>What can be practised is the recognition. In interviews and at work the question never says &ldquo;please use islands&rdquo;. It says &ldquo;who was ill for more than three days in a row&rdquo;. Translating this sentence into the name of a pattern is the skill. The typing afterwards can be looked up.</p>
<h3>What you should take with you</h3>
<ul><li>The first N of each group: number them with <code>PARTITION BY</code>, then cut off outside.</li><li>Always ask what happens with ties before you choose the function.</li><li>Streaks: value minus row number is the same within a streak. Remove repetitions beforehand.</li><li>Pivot: a <code>CASE</code> in the counting function for each column. Turn only when showing, not when saving.</li><li>Duplicates: first decide what counts as the same, then number, then delete, then add <code>UNIQUE</code>.</li><li>JSON is the drawer for various things. What you reach for all the time gets its own column.</li></ul>
<p>Something for today: write down three questions that somebody in your surroundings has recently asked about a list, and put the name of a pattern from this chapter next to each. If one fits none of them, it is probably a perfectly normal <code>GROUP BY</code>.</p>
''', kw=['SQL patterns', 'SQL/JSON', 'unpivot', 'semi structured', 'pattern recognition'])
K.talk('levels', '''Here is the ladder for patterns. For a beginner, many hard looking questions are known patterns with known answers. At college level, learn to spot
the pattern behind a question, such as top N per group, streaks or pivots. At masters level, every pattern has trade offs, and the query plan helps you
choose between a subquery and a window function. At research level, people study how to store and search JSON quickly inside relational engines. Think
of a chess player who recognises an opening and already knows good replies.''')

K.quiz('e', 'Why can LIMIT 2 not give the top 2 per category?', ['It is slow', 'It limits the whole result, not each group', 'It needs ORDER BY', 'It removes NULLs'], 1, 'Whole result.', 'Rank per group, then filter.')
K.quiz('e', 'A pivot turns', ['Columns into tables', 'Row values into columns', 'Tables into views', 'NULLs into zeros'], 1, 'Rows to columns.', 'One column per value.')
K.quiz('e', 'Which finds duplicate emails?', ['GROUP BY email HAVING COUNT(*) > 1', 'WHERE email = email', 'DISTINCT email', 'ORDER BY email'], 0, 'Count per value.', 'Groups with more than one row are duplicates.')
K.quiz('e', 'In SQLite, data ->> \'$.user\' returns', ['JSON text', 'A plain SQL value', 'An error', 'The whole row'], 1, 'Double arrow.', '->> gives an SQL value, -> gives JSON.')
K.quiz('m', 'In the islands trick, inside one streak day − row_number is', ['Increasing', 'Constant', 'Zero', 'NULL'], 1, 'Same.', 'Both go up by 1 together.')
K.quiz('m', 'COUNT(CASE WHEN status = \'pending\' THEN 1 END) counts', ['All rows', 'Pending rows', 'NULL rows', 'Nothing'], 1, 'CASE gives NULL otherwise.', 'COUNT skips the NULLs.')
K.quiz('m', 'Top N with anyone tied for Nth place uses', ['ROW_NUMBER', 'RANK', 'COUNT', 'LAG'], 1, 'Ties included.', 'RANK keeps ties.')
K.quiz('m', 'json_each is used to', ['Validate JSON', 'Turn a JSON array into rows', 'Index JSON', 'Delete JSON'], 1, 'Array to rows.', 'One row per element.')
K.quiz('m', 'Why 100.0 instead of 100 in a percentage?', ['Style', 'To avoid integer division', 'Required by SQLite', 'Rounding'], 1, 'Real numbers.', 'Integer division would drop the fraction.')
K.quiz('h', 'After removing duplicates, what stops them coming back?', ['An index only', 'A UNIQUE constraint', 'A view', 'A trigger only'], 1, 'Prevention.', 'UNIQUE refuses future duplicates.')
K.quiz('x', 'Which standard added SQL/JSON functions?', ['SQL:1999', 'SQL:2003', 'SQL:2016', 'SQL:2023'], 2, '2016.', 'SQL:2016 added SQL/JSON.')

isl = value('', 'SELECT count(DISTINCT g) FROM (SELECT day - ROW_NUMBER() OVER (ORDER BY day) AS g FROM logins)', setup='CREATE TABLE logins (day INTEGER); INSERT INTO logins VALUES (1), (2), (3), (6), (7), (9), (10), (11), (12);')
K.calc('e', 'Login days 1, 2, 3, 6, 7, 9, 10, 11, 12. How many streaks are there?', str(isl), 'Count the runs.',
       ['1 to 3 is one run.', '6 to 7 is another, 9 to 12 a third.', eq(f'{isl} streaks')], check=isl)
K.calc('e', 'For day 6 (the 4th row), what is day − row_number?', '2', 'Subtract.',
       ['Day 6 is row 4.', 'Subtract the row number from the day.', eq('6 − 4 = 2')], check=2)
gaps = value('', 'SELECT SUM(nx - no - 1) FROM (SELECT no, LEAD(no) OVER (ORDER BY no) AS nx FROM seats) WHERE nx - no > 1', setup='CREATE TABLE seats (no INTEGER); INSERT INTO seats VALUES (1), (2), (3), (6), (7), (9), (10), (11), (12);')
K.calc('m', 'With seats 1, 2, 3, 6, 7, 9, 10, 11, 12 booked, how many seat numbers are missing between 1 and 12?', str(gaps), 'Count the holes.',
       ['Seats 4 and 5 are missing.', 'Seat 8 is missing.', eq(f'2 + 1 = {gaps}')], check=gaps)
dl = value('shop', "SELECT COUNT(*) FILTER (WHERE status = 'delivered') FROM orders WHERE customer_id = 1")
K.calc('m', 'In the pivot, how many delivered orders does Asha (customer 1) have?', str(dl), 'Her orders are 101, 103, 110.',
       ['101 is delivered.', '103 is shipped and 110 pending.', eq(f'{dl}')], check=dl)
st = value('shop', "SELECT SUM(CASE WHEN category = 'Stationery' THEN stock END) FROM products")
K.calc('m', 'What is the total stock of Stationery?', str(st), 'Three products.',
       ['Pencil box 40, Notebook 150.', 'Geometry set 70.', eq(f'40 + 150 + 70 = {st}')], check=st)
pct = value('shop', "SELECT ROUND(100.0 * SUM(stock) / (SELECT SUM(stock) FROM products), 1) FROM products WHERE category = 'Stationery'")
K.calc('m', 'What percent of all stock is Stationery, to one decimal place?', f'{pct}', 'Part over whole.',
       ['Stationery stock is 260.', 'All stock: 40 + 150 + 25 + 0 + 12 + 30 + 60 + 8 + 0 + 70 = 395.', eq(f'100 × 260 ÷ 395 ≈ {pct}')], check=pct, tol=0.05)
K.calc('h', 'Five signups with three distinct emails. How many rows does the dedupe DELETE remove?', '2', 'Rows minus distinct.',
       ['Keep one row per email.', 'Delete the rest.', eq('5 − 3 = 2')], check=2)
sp = value('', "SELECT SUM(data ->> '$.amount') FROM events WHERE data ->> '$.user' = 'asha'", setup="""CREATE TABLE events (data TEXT); INSERT INTO events VALUES ('{"user": "asha", "amount": 180}'), ('{"user": "ravi"}'), ('{"user": "asha", "amount": 1250}'), ('{"user": "ravi", "amount": 60}');""")
K.calc('h', 'In the JSON events lab, what is asha’s total amount?', str(sp), 'Add her amounts.',
       ['Her events have amounts 180 and 1250.', 'Add them.', eq(f'180 + 1250 = {sp}')], check=sp)

K.must('Top N per group', 'ROW_NUMBER or RANK with PARTITION BY in a CTE, then WHERE rn <= N outside.')
K.must('Gaps and islands', 'value − ROW_NUMBER is constant within a run. LEAD finds the gaps.')
K.must('Pivot', 'SUM or COUNT around CASE, or FILTER, one column per value. Columns must be known in advance.')
K.must('Duplicates', 'Find with GROUP BY ... HAVING COUNT(*) > 1, remove with ROW_NUMBER > 1, prevent with UNIQUE.')
K.must('JSON', '->> and json_extract read fields, json_each makes rows, json_group_array and json_object build JSON.')

T = K.topic(
    slug='sql-patterns', topic='sql-patterns', step=(6, 'Advanced queries', 'sql-advanced', 'Window functions, recursive queries and the patterns that solve real reporting problems.', 'Advanced'),
    title='Query patterns: top N, streaks, pivots and JSON', short='Query patterns', badge='6.3', minutes=45, added='2026-11-23',
    lead='Solve the questions that come up in every job and interview: top N per group, gaps and islands, pivots, duplicates, percent of total, and reading JSON with SQL.',
    desc='Top N per group with ROW_NUMBER, RANK and DISTINCT ON, gaps and islands with the row number difference and LEAD, pivoting with CASE and FILTER, finding and deleting duplicates, percent of total, JSON with ->>, json_each and json_group_array, unpivot.',
    summary='Top N per group, gaps and islands, pivots, duplicates, percent of total and JSON.',
    keywords=['top N per group', 'gaps and islands', 'pivot', 'duplicates', 'JSON', 'percent of total'],
    recap='<p>Rank and filter for top N, subtract row numbers for streaks, CASE inside aggregates for pivots, ROW_NUMBER for duplicates, and JSON functions for flexible data.</p>')
