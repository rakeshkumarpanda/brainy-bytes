# Chapter 6.2: recursive queries: WITH RECURSIVE, anchor and recursive member, stop conditions, generating series and
# calendars, walking hierarchies (org charts, category trees), paths and depth, graphs and cycles, UNION versus UNION ALL.
# Sources: sqlite.org lang_with.html (recursive CTE rules, queue processing, UNION discards duplicates, LIMIT stops runaway
# queries, no aggregates or window functions in the recursive select), postgresql.org queries-with.html (SEARCH and CYCLE
# since 14), learn.microsoft.com MAXRECURSION (default 100), Oracle CONNECT BY documentation.
from cvkit import fx, fxs, ladder, scene, note, deep, table, steps, eq
from sqlkit import SKit, pk, value, grid

K = SKit()

K.lesson('basics', 'A query that calls itself', f'''
<h3>The telephone chain of the parents&rsquo; council</h3>
<p>School is cancelled tomorrow because the heating has failed. The teacher calls two parents. Each of the two calls two others. Each of these again calls two. Nobody has the whole list, nobody knows how many rounds it will take, and still in the end everybody knows.</p>
<p>Everybody follows the same little instruction: when you are called, call those who come after you on your slip. And the chain comes to an end by itself, namely when those who were called last have nobody left on their slip.</p>
<p>With all the queries so far you had to know in advance how many steps there are. Two joins for two levels, three joins for three. With the telephone chain nobody can say this. For such questions there is the recursive query. It carries out the same step again and again, each time with those who were newly added in the previous round, until a round brings nobody new.</p>
{fxs(fx('Recursive CTE', '<code>WITH RECURSIVE name(cols) AS ( anchor UNION ALL recursive_part ) SELECT ... FROM name;</code>', 'The anchor runs once. The recursive part reads name, but only sees the rows from the round before.', key=True))}
<p>It always has two parts, with a <code>UNION ALL</code> in between. The first part is the teacher who begins. In the technical language it is called the anchor. The second part is the instruction for everybody else. It is called recursive because it mentions its own name in the <code>FROM</code>: whoever comes in there comes from the round before.</p>
{pk('sqrec')}
<p>Begin with &ldquo;count to N&rdquo; in the animation. The anchor supplies a 1. The next round makes a 2 out of it. Look at the fact that in each round only the newest row goes in, not all of those collected so far. After that choose the example with the reports. There a round can bring several rows at once, just like the telephone chain.</p>
{K.sql('count', """WITH RECURSIVE n(x) AS (
  SELECT 1
  UNION ALL
  SELECT x + 1 FROM n WHERE x < 10
)
SELECT x FROM n;""", db='', title='Counting from 1 to 10 with no table at all', notes={2: 'The anchor: the first row, 1.', 4: 'Each round adds 1 to the last row. The WHERE is the stop rule.'})}
<p>Ten rows without a single table. <code>SELECT 1</code> is the beginning. <code>SELECT x + 1 FROM n WHERE x &lt; 10</code> takes the last number and adds one. With 10 the condition is no longer fulfilled, the round supplies nothing, and that is the end.</p>
<p>The condition compares the old number, not the new one. This is why the 9 may still go in and makes a 10 out of it. If <code>x &lt;= 10</code> stood there, the 11 would also come out. With such boundaries nearly everyone makes a mistake now and then, and it helps to go through the last round with a pencil.</p>
<h3>What happens inside</h3>
{steps('How the engine runs it', [
    'Run the anchor and put its rows in the result and in a queue.',
    'Take rows from the queue and run the recursive part on them.',
    'Add any new rows to the result and to the queue.',
    'Stop when the queue is empty. No stop rule means it never empties.'])}
<p>The picture of the queue is worth remembering. New rows are placed at the back, and the database fetches at the front. As long as there is something in it, the work goes on. This explains at once why a query without a stop never finishes: each row that is fetched places a new one at the back.</p>
{note('Always write a stop rule, such as WHERE x < 10, a depth limit, or a LIMIT on the outer query. SQL Server stops after 100 rounds by default (MAXRECURSION), SQLite has no such limit.', 'warn')}
<p>With SQLite this is particularly important because it does not stop by itself. Other servers say after a hundred rounds that something is probably wrong here. With SQLite the page in your browser would simply hang. While trying things out, it is a good habit to write <code>LIMIT 50</code> at the end. It does no harm, and it saves you once a week.</p>
{K.lab('l-sum', 'e', 'Add up 1 to 100', 'Use a recursive CTE to produce the numbers 1 to 100 and return their sum as <code>total</code>.',
"""WITH RECURSIVE n(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM n WHERE x < 100)
SELECT SUM(x) AS total FROM n;""", db='', hint='Count to 100 as in the example, then SELECT SUM(x) FROM n.', why='The CTE makes 100 rows, and SUM adds them: 5050.')}
''', kw=['WITH RECURSIVE', 'recursive CTE', 'anchor member', 'recursive member', 'stop condition', 'MAXRECURSION'])
K.talk('basics', '''Some questions have no fixed number of steps, like everyone who reports to Priya, directly or through others. A recursive CTE answers them. You write
WITH RECURSIVE, a name, and two queries joined by UNION ALL. The first is the anchor, which runs once and makes the starting rows. The second is the
recursive part, which reads the CTE's own name and sees only the rows found in the round before. Round after round, new rows appear, until a round
finds nothing. In the animation, count to a number of your choice, or walk down the org chart, and watch each round add its rows. Always include a stop
rule. Think of a chain of phone calls where each person rings the next.''')

K.lesson('series', 'Generating series and calendars', f'''
<h3>The tear off calendar with the empty sheets</h3>
<p>A tear off calendar has a sheet for each day, whether something happens on it or not. On the 4th there is nothing, and still there is a sheet with a 4. This is why you see at a glance that it was a quiet day.</p>
<p>A table with orders is different. It contains only days on which something happened. If nobody ordered anything on 4 June, there is no 4 June. In a chart the line then runs straight from the 3rd to the 10th, as if there had been something in between. The boss sees a gentle decline. In truth the shop had stood empty for a week.</p>
{K.sql('calendar', """WITH RECURSIVE days(d) AS (
  SELECT '2025-06-01'
  UNION ALL
  SELECT date(d, '+1 day') FROM days WHERE d < '2025-06-10'
)
SELECT d, COUNT(o.id) AS orders
FROM days LEFT JOIN orders o ON o.order_date = d
GROUP BY d;""", title='Every day from 1 to 10 June, with zero for quiet days', notes={4: "date(d, '+1 day') moves to the next date.", 7: 'LEFT JOIN keeps days that have no orders, so they show 0.'})}
<p>The recursive part prints the calendar: beginning with 1 June, one day more in each round, up to the 10th. Then the orders are attached with a <code>LEFT JOIN</code>. The <code>LEFT</code> is the reason why the empty sheets remain. And <code>COUNT(o.id)</code> counts only real orders, so that a 0 stands there and not a 1.</p>
<p>Now one sees it. One order on the 1st, one on the 3rd, one on the 10th, and in between seven zeros altogether. These zeros are an important piece of information that does not stand in any table.</p>
<h3>Not only one more</h3>
{K.sql('powers', """WITH RECURSIVE p(n, val) AS (
  SELECT 0, 1
  UNION ALL
  SELECT n + 1, val * 2 FROM p WHERE n < 10
)
SELECT n, val FROM p;""", db='', title='Powers of two, carrying two columns along', notes={4: 'Every column can change from round to round.'})}
<p>Each round can change several columns at the same time. Here <code>n</code> counts the steps and <code>val</code> doubles. After ten steps the 1 has become 1024.</p>
<p>With the same pattern one can calculate a savings plan. In the first column the month, in the second the balance, and in each round the interest and the monthly amount are added. Or a repayment: the debt becomes smaller, and the stop rule is <code>WHERE debt &gt; 0</code>. You do not have to know in advance how many months it takes. This is precisely the answer that you wanted to have.</p>
{table(['Engine', 'Built in series'], [
    ['PostgreSQL', 'generate_series(1, 10) and generate_series(date, date, interval)'],
    ['SQL Server 2022+', 'GENERATE_SERIES(1, 10)'],
    ['SQLite', 'a generate_series table valued function exists as an extension, otherwise a recursive CTE'],
    ['MySQL 8', 'recursive CTE']])}
<p>If your database has a ready made function for series, use it. It is shorter and faster. The way with <code>WITH RECURSIVE</code> is the one that works nearly everywhere, and it can do things which the ready made function cannot, such as jumping over weekends or growing by a tenth each time.</p>
<h3>A calendar as a real table</h3>
<p>If a company makes many reports, it is worth printing the calendar once and keeping it. That means a table with one row for each day for ten years, which is about 3,650 rows, so practically nothing. In further columns stand the weekday, the calendar week, whether it is a public holiday and whether the shop was open.</p>
<p>After that many difficult questions become simple. &ldquo;Sales per working day&rdquo; is then a join and a condition. Without this table each report would have to work out anew when Easter is.</p>
{K.lab('l-cal', 'm', 'Orders per day in early July', 'Make a calendar from <code>2025-07-01</code> to <code>2025-07-07</code> and show each day <code>d</code> with its number of orders as <code>orders</code>, zero included.',
"""WITH RECURSIVE days(d) AS (SELECT '2025-07-01' UNION ALL SELECT date(d, '+1 day') FROM days WHERE d < '2025-07-07')
SELECT d, COUNT(o.id) AS orders FROM days LEFT JOIN orders o ON o.order_date = d GROUP BY d;""", hint="Change the dates of the June example. COUNT(o.id) gives 0 when nothing matches.", why='Only 2 and 5 July have orders, the other five days show 0.')}
<h3>Checking the stop rule by hand</h3>
<p>Before you run a recursive query for the first time, go through the first round, the second and the last one on paper. The first two show whether the step is right. The last one shows whether it stops.</p>
<p>For the calendar this looks as follows. Beginning: 1 June. First round: is 1 June smaller than 10 June, yes, so 2 June. Last round: is 9 June smaller than 10 June, yes, so 10 June. Next: is 10 June smaller than 10 June, no. Nothing comes, the end. Ten days, exactly as wanted.</p>
<p>If you do the same with <code>d &lt;= '2025-06-10'</code>, the 10th is let through too, and the 11th comes out. One day too many. In a report it would be at the very bottom, with a zero, and at first sight it would look like a quiet day. Such mistakes by one are so common that they have a name of their own, and the only reliable remedy is to look at the last round with your own eyes.</p>
''', kw=['generate series', 'calendar table', 'date series', 'missing dates', 'zero rows', 'generate_series'])
K.talk('series', '''A recursive CTE is also a factory for numbers and dates. Start with the first of June, and each round add one day, until you reach the tenth. Then
left join the orders, and every day appears in the report, even quiet days with zero orders, which a plain GROUP BY would leave out. A CTE can carry
several columns from round to round, such as a counter and a running power of two. PostgreSQL and newer SQL Server have a built in generate series
function, and elsewhere the recursive CTE does the job. Think of a desk calendar where every page is there, even for days with no appointments.''')

K.lesson('tree', 'Walking hierarchies', f'''
<h3>Russian dolls and the question of who belongs to whom</h3>
<p>In the big doll there is a smaller one, and in this there is a still smaller one. If you want to know how many there are altogether, you have to open one after the other. From the outside you cannot see it.</p>
<p>In many tables there is such a row of dolls. In the table of employees each one has a <code>manager_id</code>, and it points to a different row in the same table. For one person you see at once who their boss is. For the question of who is in the whole department, one has to open up, look, open up again.</p>
{K.sql('org', """WITH RECURSIVE chain(id, name, level, path) AS (
  SELECT id, name, 0, name FROM employees WHERE manager_id IS NULL
  UNION ALL
  SELECT e.id, e.name, c.level + 1, c.path || ' > ' || e.name
  FROM employees e JOIN chain c ON e.manager_id = c.id
)
SELECT substr('            ', 1, level * 3) || name AS org_chart, level, path
FROM chain ORDER BY path;""", db='company', title='The whole org chart with depth and path', notes={2: 'Start at the top: the person with no manager.', 4: 'Each round goes one level down and extends the path text.', 7: 'Indent by level to draw the tree.'})}
<p>The anchor finds the only person without a boss, Priya. The first round finds everybody whose boss is Priya: Lata, Mohan, Rahul and Zoya. The second round finds those whose boss is one of these four. The third finds nobody any more.</p>
<p>Two columns grow along with it. <code>level</code> says at which depth a person stands. It begins at 0 and becomes one larger with each round. <code>path</code> collects the names on the way down. <code>Priya &gt; Lata &gt; Joseph</code> is the whole route from the top to Joseph.</p>
<p>The path does something useful besides. The result is sorted by it, and because of this everyone stands directly below their boss. With sorting by level first all the bosses would come and then all the others, and the tree could no longer be recognized. The indentation by three spaces per level then makes the picture perfect.</p>
<h3>Upwards instead of downwards</h3>
{K.sql('up', """WITH RECURSIVE up(id, name, manager_id) AS (
  SELECT id, name, manager_id FROM employees WHERE name = 'Tara'
  UNION ALL
  SELECT e.id, e.name, e.manager_id FROM employees e JOIN up ON e.id = up.manager_id
)
SELECT name FROM up;""", db='company', title='Walking up: Tara’s chain of managers', notes={4: 'Follow manager_id upwards instead of downwards.'})}
<p>To whom does Tara have to go if Mohan is ill? For this one goes in the other direction. The anchor is Tara. In each round one fetches the row to which the last <code>manager_id</code> points. Only the condition in the join has been turned round. When Priya is reached, her <code>manager_id</code> is empty, no row fits, and it is finished.</p>
<p>Upwards there is always at most one new row per round, since everyone has only one boss. Downwards there can be many. If upwards you suddenly get two, somebody has two bosses, and then it is not a tree.</p>
{table(['Real tree', 'Self reference'], [
    ['Org chart', 'employee.manager_id → employee.id'],
    ['Category menu in a shop', 'category.parent_id → category.id'],
    ['Comment threads', 'comment.reply_to → comment.id'],
    ['Folders on a disk', 'folder.parent_id → folder.id'],
    ['Bill of materials', 'part made of other parts, with quantities']])}
<h3>Where you use such trees without noticing</h3>
<p>In an online shop you click on &ldquo;Garden&rdquo;, then on &ldquo;Tools&rdquo;, then on &ldquo;Spades&rdquo;. At the top of the page stands &ldquo;Garden > Tools > Spades&rdquo;. This is the path upwards. On the page &ldquo;Garden&rdquo; all the spades should also appear, even though they are two levels further down. This is the way downwards.</p>
<p>With a cooking recipe for an industrial kitchen it is the same. The menu consists of dishes, a dish of components, a component of ingredients, and the sauce is itself made from four things. How much flour is needed for 400 menus? One goes down and multiplies the quantity in each round. The question sounds difficult and is a query with six lines.</p>
{K.lab('l-team', 'm', 'Rahul’s whole team', 'From the company database, list the <code>name</code> of everyone who reports to Rahul (id 2), directly or indirectly. Do not include Rahul.',
"""WITH RECURSIVE t(id, name) AS (SELECT id, name FROM employees WHERE manager_id = 2 UNION ALL SELECT e.id, e.name FROM employees e JOIN t ON e.manager_id = t.id)
SELECT name FROM t;""", db='company', hint='Start the anchor with the people whose manager_id = 2.', why='Sneha and Imran report to Rahul, and nobody reports to them.')}
''', kw=['hierarchy', 'tree', 'org chart', 'self reference', 'path', 'depth', 'bill of materials', 'parent child'])
K.talk('tree', '''When a table points at itself, such as an employee's manager id pointing at another employee, it stores a tree. A recursive CTE walks that tree one
level per round. The anchor starts at the top, the person with no manager, and each round joins the employees whose manager was found in the last
round. Carry a level number and a path of names along, and you can draw the whole org chart with indents. Walk the other way, following the manager id
upwards, and you get anyone's chain of bosses. The same pattern serves shop category menus, comment threads and folders. Think of a family tree traced
down from the grandparents.''')

K.lesson('graph', 'Graphs, cycles and UNION', f'''
<h3>The walker who goes round in circles</h3>
<p>In fog people without a compass walk in circles. They pass the same tree and do not notice it, because one tree looks like another. If they had made a chalk mark on each tree, they would see after an hour: I have been here before.</p>
<p>With a tree in the sense of the previous lesson this cannot happen. Everything goes downwards, and at some point it is over. But with roads, friendships or links between web pages one can get back to the start. A recursive query without a chalk mark then runs for ever.</p>
{K.sql('routes', """CREATE TABLE routes (src TEXT, dst TEXT, km INTEGER);
INSERT INTO routes VALUES ('Pune', 'Mumbai', 150), ('Mumbai', 'Surat', 280),
  ('Pune', 'Hyderabad', 560), ('Hyderabad', 'Chennai', 630), ('Surat', 'Pune', 420);
WITH RECURSIVE trip(city, path, km) AS (
  SELECT 'Pune', 'Pune', 0
  UNION ALL
  SELECT r.dst, t.path || ' > ' || r.dst, t.km + r.km
  FROM trip t JOIN routes r ON r.src = t.city
  WHERE instr(t.path, r.dst) = 0
)
SELECT path, km FROM trip WHERE city <> 'Pune' ORDER BY km;""", db='', title='Every trip from Pune that never revisits a city', notes={3: 'Surat to Pune closes a loop.', 9: 'Skip a city already in the path. This is the cycle guard.'})}
<p>From Pune one gets to Mumbai, from there to Surat, and from Surat back to Pune. This is the circle. The chalk mark is the column <code>path</code>. Before one goes to a new city, <code>instr(t.path, r.dst) = 0</code> checks whether its name already stands in the path. If it does, this way is not pursued any further.</p>
<p>The result has four trips. The distances are added up on the way: 150, then 150 plus 280, that is 430. This makes it clear why one carries along columns. At the end it is no longer possible to say how one got there, unless one has written it down.</p>
<p>One small thing about <code>instr</code>: it looks for letters and not for cities. If there were a place called &ldquo;Pun&rdquo;, it would be found in &ldquo;Pune&rdquo; and wrongly skipped. In serious use one puts a separator in front of and behind each name and looks for the name including the separators.</p>
{table(['Way to stop a cycle', 'How'], [
    ['Path check', 'keep the path as text or JSON and skip nodes already in it'],
    ['UNION instead of UNION ALL', 'drops rows that are exact repeats, which ends simple loops where the whole row repeats'],
    ['Depth limit', 'carry a level column and add WHERE level < 10'],
    ['LIMIT', 'a LIMIT on the outer query stops the recursion early in SQLite'],
    ['CYCLE clause', 'PostgreSQL 14+: CYCLE id SET is_cycle USING path']])}
<h3>Throwing out what is already there</h3>
{K.sql('unionstop', """CREATE TABLE edge (a INTEGER, b INTEGER);
INSERT INTO edge VALUES (1, 2), (2, 3), (3, 1);
WITH RECURSIVE reach(n) AS (
  SELECT 1
  UNION
  SELECT b FROM edge JOIN reach ON a = n
)
SELECT n FROM reach;""", db='', title='UNION ends a simple loop', notes={2: '1 > 2 > 3 > 1 is a loop.', 5: 'UNION ALL would run forever here. UNION refuses the repeated row 1 and stops.'})}
<p>Here there is no <code>ALL</code> behind the <code>UNION</code>. So the database compares each new row with everything that it has already found and throws out repetitions. When the 1 comes up for the second time, it is not placed in the queue. The queue is empty, the end.</p>
<p>This works only if the whole row is the same. As soon as you carry along a distance or a counter, the second 1 has a different distance and counts as new. Then you need the path or a maximum depth.</p>
{scene('friend suggestions', '<p>A social app suggests "people you may know": friends of your friends who are not already your friends. That is a two step walk on the friendship graph. Graph databases such as Neo4j are built for long walks, but for a few hops a recursive CTE with a depth limit works in any SQL engine.</p>')}
<h3>How quickly it gets big</h3>
<p>If each person has a hundred friends, then after one step there are 100, after two up to 10,000 and after three up to a million. The friends of friends of friends are half a town. So with networks the depth limit is not only protection against circles. It is also the brake that makes sure that the answer arrives before the evening.</p>
<p>For two or three steps a normal database is quite sufficient. If your whole product consists of such walks with six or eight steps, one looks at specialised graph databases. Most projects never reach this point.</p>
{K.lab('l-path', 'h', 'Shortest trip to Chennai', 'Using the <code>routes</code> table from the example, find the trip from Pune to Chennai with the fewest kilometres. Show its <code>path</code> and <code>km</code>.',
"""WITH RECURSIVE trip(city, path, km) AS (SELECT 'Pune', 'Pune', 0 UNION ALL SELECT r.dst, t.path || ' > ' || r.dst, t.km + r.km FROM trip t JOIN routes r ON r.src = t.city WHERE instr(t.path, r.dst) = 0)
SELECT path, km FROM trip WHERE city = 'Chennai' ORDER BY km LIMIT 1;""", db='', setup="""CREATE TABLE routes (src TEXT, dst TEXT, km INTEGER);
INSERT INTO routes VALUES ('Pune', 'Mumbai', 150), ('Mumbai', 'Surat', 280), ('Pune', 'Hyderabad', 560), ('Hyderabad', 'Chennai', 630), ('Surat', 'Pune', 420);""", hint='Reuse the trip CTE, then keep rows where city = Chennai, ORDER BY km and LIMIT 1.', why='The only route is through Hyderabad: 560 + 630 = 1190 km.')}
''', kw=['graph', 'cycle', 'cycle detection', 'UNION vs UNION ALL', 'path', 'shortest path', 'CYCLE clause'])
K.talk('graph', '''A tree has one parent per node, but a graph can have many links and even loops, like train routes that come back to where they started. A naive
recursive walk around a loop never ends, so you must guard against it. The common trick is to carry the path as text and skip any city that is already
in it. UNION instead of UNION ALL also ends simple loops, because it refuses a row it has already produced. A depth limit or an outer LIMIT are extra
safety nets, and PostgreSQL has a CYCLE clause that does the bookkeeping for you. Think of a traveller who ticks off each city on a map so they never go
round in circles.''')

K.lesson('levels', 'From intuition to research', f'''
<h3>From the telephone chain to the fixed point</h3>
{ladder(
    '<p>A recursive query starts with some rows and keeps finding more rows from the ones it just found, until no new ones appear.</p>',
    '<p>Anchor UNION ALL recursive part, with a stop rule. Use it for series, hierarchies and graph walks. Guard against cycles with a path, UNION or a depth limit.</p>',
    '<p>Semantically it computes a least fixed point. Engines run it as semi naive evaluation: each round joins only the new rows (the delta) from the previous round, which is why the recursive part sees only last round’s rows. Linear recursion, where the CTE appears once, is what the SQL standard allows.</p>',
    '<p>Recursive SQL comes from Datalog research on deductive databases. Modern work studies graph query languages, including the ISO GQL standard (2024) and SQL/PGQ (SQL:2023 part 16), which adds property graph queries to SQL itself.</p>')}
{deep('Other ways to store trees', '<p>Besides parent pointers (the adjacency list used here) there are nested sets (left and right numbers per node), materialized paths (a column such as /1/2/4/), and closure tables (one row per ancestor and descendant pair). They make some reads faster and writes slower. PostgreSQL’s ltree extension stores materialized paths.</p>')}
<h3>A second example: the hiking club in Žilina</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Zdenka looks after the paths of a hiking club in Žilina. There are 64 huts, viewpoints and car parks and 97 marked stretches between them. In the table <code>stretches</code> stand the beginning, the end and the walking time in minutes.</p>
<p>A teacher calls. She has a class of eleven year olds, and they come by bus to the car park in the valley. Where can they get to in two hours, and how do they get back?</p>
<p>Zdenka writes the anchor: the car park, 0 minutes. The recursive part adds one stretch each time. The stop rule is not a number of rounds but the time: <code>WHERE minutes + stretch &lt;= 120</code>. This is a nice property of these queries. The end may come from the matter itself.</p>
<p>The first attempt does not come back. Half a minute goes by, then she stops it. Actually it should have come to an end, since the time increases with each stretch. But then she finds a row with 0 minutes in the table. Somebody had split a hut into &ldquo;hut&rdquo; and &ldquo;hut terrace&rdquo; and entered 0 minutes for the way in between, in both directions. The query had been walking back and forth between the table and the terrace.</p>
<p>She adds the path as a chalk mark. Now there are 212 possible routes. That is too many for a teacher. So she keeps the shortest time for each destination, with <code>MIN</code> and <code>GROUP BY</code>, and 14 destinations remain. Her colleague Matúš looks at the list and crosses out two of them, because there the path goes along the edge of a cliff. This stands in no column.</p>
<p>So Zdenka adds a column <code>for_children</code> to the stretches. With this the next question will answer itself, she thinks. On Saturday the class sits on the terrace and eats bread, at a distance of 0 minutes from the hut.</p>
<h3>A wrong belief: &ldquo;recursive queries are only for programmers with a diploma&rdquo;</h3>
<p>The word recursion sounds as though it had to be difficult. In school books it is explained with functions that call themselves, and one becomes dizzy.</p>
<p>In SQL it is simpler. Nothing calls itself. A list is being extended. You say how the list begins and how one gets from the newest entries to further ones. The rest is patience, and the database has that. If you can explain to a child how the telephone chain works, you have written the query already and only have to translate it.</p>
<p>When you write one, always do it in this order. First the anchor alone, and look at whether the right rows come out. Then the recursive part once, by hand, with the result of the anchor. Then the stop rule. Only at the end do you put the three together.</p>
<h3>What you should take with you</h3>
<ul><li>A recursive query consists of a beginning and an instruction that makes new rows out of the newest ones.</li><li>It ends when a round brings nothing new. Always think about the stop rule first.</li><li>With it one can create numbers and calendars, so that days without anything appear with a zero.</li><li>In a table that points to itself you go down for &ldquo;everything below&rdquo; and up for &ldquo;everything above&rdquo;.</li><li>Level and path are columns that grow along on the way.</li><li>Where there can be circles, you need a chalk mark: the path, <code>UNION</code> without <code>ALL</code>, or a maximum depth.</li></ul>
<p>Something for today: draw your family over three generations with an arrow from each child to its mother. Write down the anchor for the question &ldquo;all descendants of my grandmother&rdquo;, and carry out two rounds by hand with your finger. Note down who is newly added in each round.</p>
''', kw=['fixed point', 'semi naive evaluation', 'Datalog', 'GQL', 'SQL/PGQ', 'nested sets', 'closure table', 'materialized path'])
K.talk('levels', '''Up the ladder we go. For a beginner, a recursive query keeps finding new rows from the rows it just found. At college level, it is an anchor joined to
a recursive part by UNION ALL, with a stop rule, used for series, trees and graphs. At masters level, the engine runs semi naive evaluation, joining
only the newest rows each round, and the answer is a least fixed point. At research level, these ideas come from Datalog, and new standards such as
GQL and SQL property graph queries bring graph matching into databases. Think of ripples spreading from a stone dropped in a pond.''')

K.quiz('e', 'A recursive CTE starts with the words', ['WITH LOOP', 'WITH RECURSIVE', 'REPEAT', 'RECURSE'], 1, 'Recursive.', 'WITH RECURSIVE name AS (...).')
K.quiz('e', 'The part that runs once is the', ['Anchor', 'Loop', 'Frame', 'Index'], 0, 'Start.', 'The anchor makes the starting rows.')
K.quiz('e', 'Without a stop rule the query', ['Returns nothing', 'May run forever', 'Fails at once', 'Returns one row'], 1, 'No end.', 'Always add a stop rule.')
K.quiz('e', 'Which table design stores a tree?', ['A table pointing at itself', 'Two unrelated tables', 'A view', 'An index'], 0, 'Self reference.', 'employees.manager_id points at employees.id.')
K.quiz('m', 'In each round, the recursive part sees', ['All rows so far', 'Only the rows from the previous round', 'Only the anchor', 'The whole table'], 1, 'Delta.', 'It works on the newest rows.')
K.quiz('m', 'Why LEFT JOIN a calendar to orders?', ['Speed', 'To keep days with zero orders', 'To remove NULLs', 'To sort'], 1, 'Quiet days.', 'Days without orders still appear.')
K.quiz('m', 'UNION instead of UNION ALL in a recursive CTE', ['Is not allowed', 'Drops repeated rows, which can end loops', 'Doubles rows', 'Sorts rows'], 1, 'No repeats.', 'A repeated row is not queued again.')
K.quiz('m', 'SQL Server’s default recursion limit is', ['10', '100', '1000', 'none'], 1, 'MAXRECURSION.', 'The default is 100 rounds.')
K.quiz('m', 'Oracle’s older syntax for hierarchies is', ['CONNECT BY', 'TREE BY', 'LINK BY', 'WALK'], 0, 'Connect.', 'START WITH ... CONNECT BY PRIOR.')
K.quiz('h', 'A path column like Pune > Mumbai is used to', ['Sort only', 'Detect and skip cycles', 'Make indexes', 'Group rows'], 1, 'Visited set.', 'Skip nodes already in the path.')
K.quiz('x', 'Evaluating only the new rows each round is called', ['Naive evaluation', 'Semi naive evaluation', 'Lazy loading', 'Sharding'], 1, 'Delta rounds.', 'Semi naive evaluation.')

K.calc('e', 'How many rows does the counting CTE from 1 while x < 10 produce?', '10', 'Stops after 10.',
       ['The anchor gives 1.', 'Each round adds one until x = 10 fails the rule x < 10.', eq('10 rows')], check=value('', 'WITH RECURSIVE n(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM n WHERE x < 10) SELECT count(*) FROM n'))
K.calc('e', 'What is the sum of 1 to 100?', '5050', 'Gauss.',
       ['Pair 1 with 100, 2 with 99, and so on.', 'There are 50 pairs of 101.', eq('50 × 101 = 5050')], check=value('', 'WITH RECURSIVE n(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM n WHERE x < 100) SELECT SUM(x) FROM n'))
pw = value('', 'WITH RECURSIVE p(n, v) AS (SELECT 0, 1 UNION ALL SELECT n + 1, v * 2 FROM p WHERE n < 10) SELECT max(v) FROM p')
K.calc('m', 'In the powers of two CTE, what is the last value?', str(pw), '2 to the 10.',
       ['The rounds go n = 0 to 10.', 'val doubles each round.', eq(f'2¹⁰ = {pw}')], check=pw)
deep_ = value('company', 'WITH RECURSIVE c(id, lv) AS (SELECT id, 0 FROM employees WHERE manager_id IS NULL UNION ALL SELECT e.id, c.lv + 1 FROM employees e JOIN c ON e.manager_id = c.id) SELECT max(lv) FROM c')
K.calc('m', 'How deep is the Orbit Tech org chart (Priya is level 0)?', str(deep_), 'Longest chain.',
       ['Priya > Rahul > Sneha.', 'Priya is 0, Rahul 1, Sneha 2.', eq(f'deepest level = {deep_}')], check=deep_)
under = value('company', 'WITH RECURSIVE c(id) AS (SELECT id FROM employees WHERE manager_id = 1 UNION ALL SELECT e.id FROM employees e JOIN c ON e.manager_id = c.id) SELECT count(*) FROM c')
K.calc('m', 'How many people report to Priya, directly or indirectly?', str(under), 'Everyone else.',
       ['Priya is at the top.', 'All other employees are below her.', eq(f'10 − 1 = {under}')], check=under)
quiet = value('shop', "WITH RECURSIVE d(x) AS (SELECT '2025-06-01' UNION ALL SELECT date(x, '+1 day') FROM d WHERE x < '2025-06-10') SELECT count(*) FROM d WHERE x NOT IN (SELECT order_date FROM orders)")
K.calc('m', 'In the 1 to 10 June calendar, how many days have zero orders?', str(quiet), 'Ten days minus busy days.',
       ['Orders fell on 1, 3 and 10 June.', 'That is 3 busy days out of 10.', eq(f'10 − 3 = {quiet}')], check=quiet)
up = value('company', "WITH RECURSIVE u(id, m) AS (SELECT id, manager_id FROM employees WHERE name = 'Tara' UNION ALL SELECT e.id, e.manager_id FROM employees e JOIN u ON e.id = u.m) SELECT count(*) FROM u")
K.calc('h', 'How many rows does the walk up from Tara return, Tara included?', str(up), 'Tara, Mohan, Priya.',
       ['Tara’s manager is Mohan.', 'Mohan’s manager is Priya, who has none.', eq(f'{up} rows')], check=up)
trips = value('', "WITH RECURSIVE trip(city, path, km) AS (SELECT 'Pune', 'Pune', 0 UNION ALL SELECT r.dst, t.path || ' > ' || r.dst, t.km + r.km FROM trip t JOIN routes r ON r.src = t.city WHERE instr(t.path, r.dst) = 0) SELECT count(*) FROM trip WHERE city <> 'Pune'",
              setup="CREATE TABLE routes (src TEXT, dst TEXT, km INTEGER); INSERT INTO routes VALUES ('Pune', 'Mumbai', 150), ('Mumbai', 'Surat', 280), ('Pune', 'Hyderabad', 560), ('Hyderabad', 'Chennai', 630), ('Surat', 'Pune', 420);")
K.calc('h', 'How many trips from Pune that never revisit a city does the routes example find?', str(trips), 'List them.',
       ['Pune > Mumbai, then Pune > Mumbai > Surat.', 'Pune > Hyderabad, then Pune > Hyderabad > Chennai.', eq(f'{trips} trips')], check=trips)

K.must('Shape', 'WITH RECURSIVE name AS (anchor UNION ALL recursive part). The recursive part reads name and sees last round’s rows.')
K.must('Stop rule', 'Always stop: a WHERE condition, a depth limit, a cycle guard or an outer LIMIT.')
K.must('Series', 'Generate numbers and dates, then LEFT JOIN to show zero rows.')
K.must('Trees', 'Self referencing tables are walked one level per round. Carry level and path along.')
K.must('Graphs', 'Loops need a path check, UNION, or a depth limit. PostgreSQL has CYCLE.')

T = K.topic(
    slug='sql-recursive', topic='sql-recursive', step=(6, 'Advanced queries', 'sql-advanced', 'Window functions, recursive queries and the patterns that solve real reporting problems.', 'Advanced'),
    title='Recursive queries: trees, graphs and series', short='Recursive queries', badge='6.2', minutes=40, added='2026-11-23',
    lead='Write queries that call themselves with WITH RECURSIVE to generate number and date series, walk org charts and category trees, and explore graphs without getting stuck in loops.',
    desc='WITH RECURSIVE, anchor and recursive parts, stop rules, number and date series, calendar tables, hierarchies with level and path, walking up and down, graphs, cycle guards, UNION versus UNION ALL, CYCLE, other tree models.',
    summary='WITH RECURSIVE for series, hierarchies and graphs.',
    keywords=['WITH RECURSIVE', 'recursive CTE', 'hierarchy', 'org chart', 'graph', 'cycle'],
    recap='<p>A recursive CTE grows round by round from an anchor until no new rows appear, which walks trees, graphs and series.</p>')
