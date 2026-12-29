# Chapter 9.1: exam and interview revision for the whole SQL course: a map of the chapters, school board style questions,
# the classic interview queries (second highest salary, employees earning more than their manager, customers with no
# orders, department top earners, duplicates, running totals), a university style design question, and a mock paper of
# hands on tasks checked by the real SQLite engine.
# Sources: the earlier chapters of this course and their sources (sqlite.org, postgresql.org, MySQL and SQL Server docs).
from cvkit import fx, fxs, ladder, scene, note, deep, table, steps, eq
from sqlkit import SKit, pk, value, grid

K = SKit()

K.lesson('map', 'The whole course on one page', f'''
<h3>Emptying the rucksack before the next tour</h3>
<p>After a long hike you empty your rucksack onto the floor. You look at what you have with you, put the things back in order, and notice what is missing. This takes an hour, and on the next tour you reach for the right thing without searching.</p>
<p>This is what this chapter does. It contains hardly anything new. You lay out what you have learned and practise reaching for the right tool at once. For in an examination and in an interview the difficulty is rarely the syntax. It is recognizing within half a minute which chapter the question comes from.</p>
{table(['Question asks you to', 'Key idea', 'Chapter'], [
    ['pick columns, filter, sort', 'SELECT, WHERE, ORDER BY, LIMIT', '1.2, 1.3'],
    ['handle missing values', 'IS NULL, COALESCE, three valued logic', '2.2'],
    ['count, total, average per group', 'GROUP BY, HAVING', '2.3'],
    ['combine tables', 'INNER, LEFT, self and anti joins', '3.1, 3.2'],
    ['answer a question inside a question', 'subqueries, EXISTS, IN', '3.3'],
    ['create and change tables and rows', 'CREATE, ALTER, INSERT, UPDATE, DELETE, UPSERT', '4.1, 4.2'],
    ['simplify long queries', 'views and CTEs', '4.3'],
    ['design or normalize a schema', 'keys, functional dependencies, 1NF to BCNF, ER diagrams', '5.1, 5.2'],
    ['rank, running totals, previous row', 'window functions', '6.1'],
    ['hierarchies and series', 'recursive CTEs', '6.2'],
    ['top N per group, streaks, pivots', 'query patterns', '6.3'],
    ['make it faster', 'indexes, plans, sargable conditions', '7.1, 7.2'],
    ['keep data correct with many users', 'ACID, isolation, locks', '7.3'],
    ['triggers, security, scale, engines', 'triggers, injection, sharding, dialects', '8.1 to 8.4']])}
<p>Use this table the wrong way round. Cover the two right columns with your hand, read only the question on the left and say aloud which tool you would take. Then check. The rows at which you hesitate are your revision plan. The others you can leave out with a good conscience.</p>
{pk('sqpipe')}
<p>If you only revise one single thing the evening before, take this animation. Go through it with the given values and at each stage say in advance how many rows remain. Then change the <code>HAVING</code> to <code>COUNT(*) &gt;= 1</code> and work out what changes before you click on. Whoever has this order in their head can answer half of all trick questions.</p>
{note('In almost every written exam, first say the logical order: FROM, WHERE, GROUP BY, HAVING, SELECT, ORDER BY, LIMIT. It explains half of the tricky questions on aliases, WHERE versus HAVING and window functions.', 'tip')}
<h3>Planning three days instead of one night</h3>
<p>Many people read through the whole script the night before. The next morning everything looks familiar and nothing can be recalled. Recognizing and being able to do something are two different things.</p>
<p>It works better like this. On the first day solve five exercises from the labs without looking, and note where you get stuck. On the second day read only these places and solve the same five once more. On the third day do the mock paper at the bottom with a clock next to it. Three times one hour brings more than one time six, because each time you have to fetch the knowledge out of your memory again. Exactly this fetching out is what is asked for in the exam.</p>
''', kw=['revision map', 'syllabus', 'exam topics', 'logical order', 'course summary'])
K.talk('map', '''This last chapter is for revision before an exam or an interview. The table maps each kind of question to the chapter that teaches it, from simple
filters and sorting, through grouping, joins and subqueries, to design, window functions, performance, transactions and security. The animation replays
the logical order of a query, FROM, WHERE, GROUP BY, HAVING, SELECT, ORDER BY and LIMIT, because that single idea explains so many tricky questions.
Revise one row of the table at a time, and use the Summary tab of each chapter as your quick notes. Think of a train map that shows every station on one
page before a long journey.''')

K.lesson('school', 'School and first year questions', f'''
<h3>How to read a question so that it answers itself</h3>
<p>&ldquo;Display the average score of each course, rounded to 1 decimal, only where it is above 80.&rdquo; Do not begin to write immediately. Take a pencil and put a word under each part of the sentence.</p>
<p>&ldquo;Of each course&rdquo; is always a <code>GROUP BY</code>. &ldquo;Average&rdquo; is <code>AVG</code>. &ldquo;Rounded&rdquo; is <code>ROUND</code>. &ldquo;Only where it is above 80&rdquo; is a condition, and because it is about the average and not about a single mark, it belongs in the <code>HAVING</code>. Now the query stands there, and you only have to write it down in the right order.</p>
<p>There are a few words that nearly always mean the same. &ldquo;Each&rdquo; or &ldquo;per&rdquo; means grouping. &ldquo;Alphabetical&rdquo; and &ldquo;highest first&rdquo; mean sorting. &ldquo;At least&rdquo; means <code>&gt;=</code>, &ldquo;more than&rdquo; means <code>&gt;</code>. &ldquo;Different&rdquo; means <code>DISTINCT</code>. &ldquo;Never&rdquo; or &ldquo;none&rdquo; means that something is missing, so a <code>LEFT JOIN</code> with <code>IS NULL</code> or <code>NOT EXISTS</code>.</p>
{K.sql('q1', """-- Q1. Display the names of students of class 9, in alphabetical order.
SELECT name FROM students WHERE class = 9 ORDER BY name;""", db='school', title='Filter and sort', notes={2: 'WHERE for the condition, ORDER BY for alphabetical order.'})}
<p>The simplest form: one condition, one sorting. Pay attention to what is asked for. &ldquo;The names&rdquo; means one column, and whoever shows all columns with a star loses a point although all the names are there.</p>
{K.sql('q2', """-- Q2. Display each class and the number of students in it.
SELECT class, COUNT(*) AS students FROM students GROUP BY class;""", db='school', title='Count per group', notes={2: 'One row per class.'})}
<p>&ldquo;Each class and the number&rdquo; gives two columns and one row for each class. In the output you can check it yourself: 3 and 3 and 2 make 8, and there are eight students. Such a check takes three seconds and saves you from the most embarrassing mistakes.</p>
{K.sql('q3', """-- Q3. Display the average score of each course, rounded to 1 decimal, only where it is above 80.
SELECT course_id, ROUND(AVG(score), 1) AS avg_score
FROM marks GROUP BY course_id HAVING AVG(score) > 80;""", db='school', title='HAVING filters groups', notes={3: 'The NULL score is ignored by AVG.'})}
<p>Here three courses remain. In course 4 there is a student without a score, and this gap is not counted as a zero. The average is formed from the two that exist, 81 and 87, and that makes 84. If somebody asks you what would come out if it counted as a zero, you calculate 81 plus 87 divided by 3, that is 56. The course would then not be in the list any more.</p>
{K.sql('q4', """-- Q4. Display the names of students who live in a city starting with P.
SELECT name, city FROM students WHERE city LIKE 'P%';""", db='school', title='Patterns with LIKE', notes={2: '% matches any run of characters.'})}
<p>The question about the pattern. A city that begins with P is <code>'P%'</code>. One that ends with it would be <code>'%P'</code>, and one that contains it <code>'%P%'</code>. Learn the three together, then you do not mix them up.</p>
<h3>Explaining in words</h3>
{table(['Short answer question', 'Model answer'], [
    ['Difference between WHERE and HAVING', 'WHERE filters rows before grouping, HAVING filters groups after grouping, and only HAVING can use aggregates'],
    ['Difference between DELETE, DROP and TRUNCATE', 'DELETE removes chosen rows, DROP removes the table itself, TRUNCATE removes all rows quickly (SQLite uses DELETE without WHERE)'],
    ['Primary key versus unique key', 'both refuse duplicates, a table has one primary key and it cannot be NULL, it may have many unique keys'],
    ['What is a foreign key', 'a column whose values must exist in the primary key of another table'],
    ['DDL versus DML', 'DDL defines structure (CREATE, ALTER, DROP), DML changes data (INSERT, UPDATE, DELETE)'],
    ['What does COUNT(column) skip', 'NULL values, while COUNT(*) counts every row']])}
<p>With such questions the examiner does not want to hear a definition by heart. They want to see that you know the difference. The best answer has three short sentences: what the one does, what the other does, and one example in which it matters. "With <code>WHERE</code> I throw out cancelled orders before adding up. With <code>HAVING</code> I throw out customers whose total is too small." This is easy to write and hard to misunderstand.</p>
{K.lab('l-s1', 'e', 'Students without a city', 'From the school database, display the <code>name</code> of every student whose city is not recorded.',
"""SELECT name FROM students WHERE city IS NULL;""", db='school', hint='IS NULL, never = NULL.', why='Farhan is the only student with no city.')}
<h3>The most frequent mistakes on paper</h3>
<p>Whoever has corrected many examinations sees the same things again and again. Go through this list before you hand in your paper.</p>
<ul><li>A text without quotation marks, <code>WHERE city = Pune</code>. The database looks for a column called Pune.</li><li><code>= NULL</code> instead of <code>IS NULL</code>.</li><li>A column in the <code>SELECT</code> that stands neither in the <code>GROUP BY</code> nor in a function.</li><li><code>HAVING</code> without need, where a <code>WHERE</code> would have been right.</li><li>The join condition is forgotten, and suddenly everything is combined with everything.</li><li>A comma after the last column in front of <code>FROM</code>.</li><li>An order of the parts that does not exist, for example <code>ORDER BY</code> in front of <code>WHERE</code>.</li></ul>
<p>Seven points, one minute. It is best to read your own query aloud with this list next to it, and to touch every word with the pencil. What you only skim, the brain corrects by itself, and you read what you meant and not what stands there.</p>
''', kw=['school SQL questions', 'CBSE', 'board exam', 'WHERE vs HAVING', 'DELETE vs DROP', 'DDL vs DML', 'short answers'])
K.talk('school', '''School boards and first year courses ask short, exact questions. Show the names of class nine students in alphabetical order. Count the students in
each class. Show courses whose average is above eighty, which needs HAVING because the condition uses an aggregate. Find students whose city starts with P
using LIKE. Short answer questions come up every year too, such as the difference between WHERE and HAVING, between DELETE, DROP and TRUNCATE, and between
a primary key and a unique key. The table on this page gives a model answer for each. Think of practising the past papers your teachers hand out before
the board exam.''')

K.lesson('interview', 'Classic interview queries', f'''
<h3>Thinking aloud at the whiteboard</h3>
<p>In a job interview you stand in front of a board, and somebody says: &ldquo;Show me the second highest salary.&rdquo; It becomes quiet. Now most people make the same mistake. They begin to write in silence.</p>
<p>The person opposite is not looking for a living textbook. They want to know what it is like to work with you. So ask first: &ldquo;If two people have the highest salary, is the second highest then the same amount or the next lower one?&rdquo; With this question you have already shown the most important thing, namely that you have seen the trap. Then say what you are going to do, and then write.</p>
{K.sql('second', """-- Second highest salary
SELECT MAX(salary) AS second_highest FROM employees
WHERE salary < (SELECT MAX(salary) FROM employees);""", db='company', title='Second highest salary', notes={3: 'The highest salary below the overall highest. DENSE_RANK = 2 also works, and generalises to N.'})}
<p>The version for a beginner&rsquo;s question, and it is completely all right. The highest salary of all those that are below the highest. Because of the <code>&lt;</code> it is the next lower amount, no matter how many share first place. If there is only one single salary, <code>NULL</code> comes out, and it is good to mention this without being asked.</p>
{K.sql('nth', """-- Nth highest distinct salary, here N = 3
SELECT DISTINCT salary FROM (
  SELECT salary, DENSE_RANK() OVER (ORDER BY salary DESC) AS r FROM employees
) WHERE r = 3;""", db='company', title='Nth highest with DENSE_RANK', notes={3: 'DENSE_RANK gives ties the same number without gaps, which is what "Nth highest distinct" means.'})}
<p>Then as a rule comes: &ldquo;And the third highest? And the tenth?&rdquo; With the first version you would now have to nest ten queries. With <code>DENSE_RANK</code> you only change a number. If you add why not <code>RANK</code> (&ldquo;because there would be gaps and perhaps no row with a 3 at all&rdquo;), you are through with this topic.</p>
{K.sql('mgr', """-- Employees who earn more than their manager
SELECT e.name, e.salary, m.name AS manager, m.salary AS manager_salary
FROM employees e JOIN employees m ON m.id = e.manager_id
WHERE e.salary > m.salary;""", db='company', title='Self join: earning more than the manager', notes={3: 'The same table twice: e for the employee, m for the manager.'})}
<p>The empty result is no mistake. In this company nobody earns more than their boss. For a moment one gets nervous, and in an interview too. Then check it in your head: change the sign, and everybody should come except Priya, who has no boss. An empty answer is an answer.</p>
{K.sql('nodept', """-- Departments with no employees
SELECT d.name FROM departments d
WHERE NOT EXISTS (SELECT 1 FROM employees e WHERE e.dept_id = d.id);""", db='company', title='Anti join with NOT EXISTS', notes={3: 'Research has nobody yet. NOT EXISTS is safe even when dept_id has NULLs, unlike NOT IN.'})}
<p>&ldquo;Departments with no employees&rdquo;. The keyword is &ldquo;no&rdquo;. If you know the trap with <code>NOT IN</code> and <code>NULL</code> from chapter 2.2, mention it here in one sentence. Many interviewers ask this question only because of it.</p>
{K.sql('deptmax', """-- Highest paid employee in each department, ties included
SELECT dept_id, name, salary FROM (
  SELECT dept_id, name, salary, RANK() OVER (PARTITION BY dept_id ORDER BY salary DESC) AS r
  FROM employees WHERE dept_id IS NOT NULL
) WHERE r = 1;""", db='company', title='Top earner per department', notes={3: 'RANK keeps ties. ROW_NUMBER would pick exactly one.'})}
<p>&ldquo;The best paid of each department&rdquo; is your old friend from chapter 6.3. Ask what is to happen with a tie, and choose <code>RANK</code> or <code>ROW_NUMBER</code> accordingly.</p>
{table(['Question', 'Pattern', 'Trap to mention'], [
    ['Second or Nth highest', 'MAX below MAX, or DENSE_RANK', 'ties and NULLs'],
    ['Earn more than manager', 'self join', 'the top boss has no manager'],
    ['Customers with no orders', 'LEFT JOIN ... IS NULL or NOT EXISTS', 'NOT IN with a NULL returns nothing'],
    ['Duplicate emails', 'GROUP BY ... HAVING COUNT(*) > 1', 'case and spaces in emails'],
    ['Running total', 'SUM() OVER (ORDER BY ...)', 'ties under the default RANGE frame'],
    ['Top N per group', 'ROW_NUMBER or RANK in a CTE', 'which one when ties exist']])}
<h3>If you do not know the answer</h3>
<p>This will happen, and it is not the end. Say what you do know. "I would need the previous row for this. I know there is <code>LAG</code> for it, but I am not sure of the exact spelling." With this you have named the idea, and the spelling can be looked up by anybody. Silence or a wild guess is worse.</p>
<p>Solve a small version first. Instead of &ldquo;for each department&rdquo;, solve it for one single department. That nearly always works, and from there it is one step.</p>
{K.lab('l-i1', 'm', 'Second highest salary', 'From the company database, return one value <code>second_highest</code>: the second highest distinct salary.',
"""SELECT MAX(salary) AS second_highest FROM employees WHERE salary < (SELECT MAX(salary) FROM employees);""", db='company', hint='The MAX of salaries below the overall MAX.', why='250000 is the highest, so the answer is 150000.')}
{K.lab('l-i2', 'm', 'Earns more than their manager', 'Imran has just been promoted to a salary of 160000. Show the <code>name</code> of every employee who now earns more than their manager.',
"""SELECT e.name FROM employees e JOIN employees m ON m.id = e.manager_id WHERE e.salary > m.salary;""", db='company', setup="UPDATE employees SET salary = 160000 WHERE name = 'Imran';", hint='Join employees to itself on m.id = e.manager_id, then compare salaries.', why='Imran (160000) now earns more than his manager Rahul (150000).')}
{K.lab('l-i3', 'h', 'Department payroll share', 'Show each department <code>name</code> and <code>pct</code>, its share of total salaries (employees with a department only), as a percentage rounded to 1 decimal.',
"""SELECT d.name, ROUND(100.0 * SUM(e.salary) / SUM(SUM(e.salary)) OVER (), 1) AS pct FROM employees e JOIN departments d ON d.id = e.dept_id GROUP BY d.id;""", db='company', hint='SUM per department divided by SUM(SUM(salary)) OVER ().', why='A window over a GROUP BY gives the grand total on every row.')}
''', kw=['SQL interview questions', 'second highest salary', 'Nth highest', 'self join', 'anti join', 'top per group', 'interview traps'])
K.talk('interview', '''These questions come up in interview after interview. Find the second highest salary, which is the largest salary below the largest, or the row
with dense rank two. Find employees who earn more than their manager, which needs a self join of employees to employees. Find departments or customers
with nothing linked, which needs NOT EXISTS or a LEFT JOIN with IS NULL, never NOT IN when NULLs are possible. Find the top earner in each department
with RANK in a subquery. Interviewers love to hear you mention the traps, such as ties, NULLs and the boss with no manager. Think of a driving test where
the examiner checks the same few manoeuvres every time.''')

K.lesson('design', 'A design question, answered', f'''
<h3>The long question with the story</h3>
<p>In every university paper there is one question which begins with half a page of text. A college, clubs, advisers, students. Many people panic and begin with <code>CREATE TABLE</code>. Take five minutes and a pencil, as Nadja did with the riding stable in chapter 5.2.</p>
{scene('the question', '<p>"A college runs clubs. Each club has a name and a faculty adviser. Students can join many clubs, and each membership records the joining date and the student’s role (member, secretary, president). Each club has at most one president. Design the tables, state the keys, show the schema is in 3NF, and write a query listing each club with its president."</p>')}
<p>Underline: club, adviser, student, membership. The word membership is the gift in this question. &ldquo;Students can join many clubs&rdquo; and a club has many students, so it is many to many, and the table in between already has a name. The joining date and the role belong to the link and not to the student.</p>
<p>Then look for the small half sentence with the trap. Here it is &ldquo;at most one president&rdquo;. It cannot be expressed by a normal <code>UNIQUE</code>, because there may be many members. It needs a unique index that applies only to rows with the role president.</p>
{K.sql('clubs', """CREATE TABLE advisers (id INTEGER PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE clubs (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, adviser_id INTEGER NOT NULL REFERENCES advisers(id));
CREATE TABLE students (id INTEGER PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE memberships (
  student_id INTEGER REFERENCES students(id),
  club_id INTEGER REFERENCES clubs(id),
  joined_on TEXT NOT NULL,
  role TEXT NOT NULL CHECK (role IN ('member', 'secretary', 'president')),
  PRIMARY KEY (student_id, club_id));
CREATE UNIQUE INDEX one_president ON memberships(club_id) WHERE role = 'president';
INSERT INTO advisers VALUES (1, 'Dr Rao'), (2, 'Dr Iyer');
INSERT INTO clubs VALUES (1, 'Chess', 1), (2, 'Music', 2);
INSERT INTO students VALUES (1, 'Anu'), (2, 'Bala'), (3, 'Chitra');
INSERT INTO memberships VALUES (1, 1, '2025-07-01', 'president'), (2, 1, '2025-07-03', 'member'), (2, 2, '2025-07-05', 'president'), (3, 2, '2025-07-06', 'secretary');
SELECT c.name AS club, a.name AS adviser, s.name AS president
FROM clubs c JOIN advisers a ON a.id = c.adviser_id
LEFT JOIN memberships m ON m.club_id = c.id AND m.role = 'president'
LEFT JOIN students s ON s.id = m.student_id;""", db='', title='The model answer, runnable', notes={4: 'Many to many between students and clubs, with its own facts.', 10: 'A partial unique index enforces "at most one president per club".', 16: 'LEFT JOIN keeps a club even if it has no president yet.'})}
<p>Go through the answer in the order in which one should also write it down in the examination. First the tables without references, then those with them. Then a few rows by way of example. Then one query that shows that everything works together. The <code>LEFT JOIN</code> at the end is worth an additional point: a club without a president still appears.</p>
{steps('Why the schema is in 3NF', [
    'Every cell holds one value, so it is in 1NF.',
    'memberships has key (student_id, club_id), and joined_on and role depend on the whole pair, so it is in 2NF.',
    'The adviser’s name depends on the adviser, so it lives in advisers, not in clubs. No non key column depends on another non key column, so it is in 3NF.',
    'Business rules are constraints: role is checked, one president per club is a partial unique index.'])}
<p>These four steps you can use for any schema. They always follow the same pattern: one value per cell, nothing that depends on half the key, nothing that depends on a column which is not a key. If you write them down as sentences about your own tables and not as a definition from the book, you get full marks.</p>
<h3>Writing down assumptions</h3>
<p>The text never answers everything. May a student hold two offices in one club. Can an adviser look after several clubs. In the examination you cannot ask anyone. Write one line: &ldquo;I assume that an adviser can look after several clubs.&rdquo; With this the examiner sees that you have noticed the gap, and your solution is right under this assumption. An unspoken assumption looks like a mistake.</p>
<h3>Three small variations on the club story</h3>
<p>Examiners like to add a sub question. It is practical to have thought about the usual ones beforehand.</p>
<p>&ldquo;Now a student may join the same club again after having left it.&rdquo; Then student and club are no longer enough as a key, because the pair may occur twice. The joining date has to go into the key, or the membership gets a number of its own, and a column <code>left_on</code> is added.</p>
<p>&ldquo;Now a club can have several advisers.&rdquo; One to many has become many to many. The column <code>adviser_id</code> disappears from the clubs, and a table in between is added, with club and adviser as the key.</p>
<p>&ldquo;Now the membership fee is to be stored, and it changes each year.&rdquo; The fee depends on club and year. So it gets its own small table with precisely these two as the key. If it were a column with the club, last year&rsquo;s fee would be lost at the first change.</p>
<p>Notice the pattern. Each time one sentence in the story changes, and each time one looks at what one row stands for now. If you ask this question, the rest follows by itself.</p>
''', kw=['schema design question', 'model answer', 'partial unique index', '3NF proof', 'university exam'])
K.talk('design', '''University papers often give a story and ask for a schema. Here the college has clubs, advisers and students, and students join many clubs with a
date and a role. So there are four tables, and memberships links students to clubs with a composite primary key. A check limits the role to three words,
and a partial unique index makes sure each club has at most one president. To show third normal form, say that every cell holds one value, every column
depends on the whole key, and nothing depends on a column that is not a key. Then write the query, with LEFT JOIN so clubs without a president still
appear. Think of an architect presenting a plan and explaining every room.''')

K.lesson('mock', 'Mock paper: hands on tasks', f'''
<h3>Under real conditions</h3>
<p>Put away the telephone, set the clock to fifty minutes and take a sheet of paper. First write each solution on the paper and only then type it in. In many examinations there is no computer, and writing by hand shows mercilessly which comma you have been leaving to the program up to now.</p>
<p>If you get stuck for more than three minutes with one, go on to the next and come back later. Points are awarded for each part. Also write down half an idea.</p>
{K.lab('l-m1', 'e', 'Task 1: products to reorder', 'Show the <code>name</code> and <code>stock</code> of products with fewer than 20 in stock, lowest stock first, then by name.',
"""SELECT name, stock FROM products WHERE stock < 20 ORDER BY stock, name;""", hint='WHERE stock < 20 ORDER BY stock, name', why='Two products have 0 stock, so name breaks the tie.', ordered=True)}
<p>A gentle beginning, with two columns for sorting. Read the task to the end: &ldquo;lowest first, then by name&rdquo;.</p>
{K.lab('l-m2', 'm', 'Task 2: revenue per order', 'Show each order <code>id</code> and <code>revenue</code> (sum of qty × price), for orders that are not cancelled, highest revenue first.',
"""SELECT o.id, SUM(oi.qty * p.price) AS revenue FROM orders o JOIN order_items oi ON oi.order_id = o.id JOIN products p ON p.id = oi.product_id WHERE o.status <> 'cancelled' GROUP BY o.id ORDER BY revenue DESC, o.id;""", hint='Join three tables, filter, GROUP BY o.id, ORDER BY revenue DESC.', why='A three table join and a group by, the backbone of most reports.', ordered=True)}
<p>Three tables and one grouping. First write down the way through the tables: orders, order lines, products. Then the calculation. Do not forget the cancelled ones.</p>
{K.lab('l-m3', 'm', 'Task 3: customers who never ordered', 'Show the <code>name</code> of every customer with no orders.',
"""SELECT name FROM customers c WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id);""", hint='NOT EXISTS, or LEFT JOIN with IS NULL.', why='Kabir, Arjun and Vikram have never ordered.')}
<p>The word &ldquo;never&rdquo;. You know two ways. Take the one that you can write down without thinking.</p>
{K.lab('l-m4', 'h', 'Task 4: each customer’s latest order', 'Show each customer’s <code>name</code> with the <code>id</code> and <code>order_date</code> of their most recent order. Leave out customers without orders.',
"""WITH r AS (SELECT customer_id, id, order_date, ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date DESC) AS rn FROM orders)
SELECT c.name, r.id, r.order_date FROM r JOIN customers c ON c.id = r.customer_id WHERE r.rn = 1;""", hint='ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date DESC), keep rn = 1.', why='Top 1 per group with a window function.')}
<p>The most difficult one of the five for most people. &ldquo;Each customer&rsquo;s latest&rdquo; is the first N of each group with N equal to one.</p>
{K.lab('l-m5', 'h', 'Task 5: the whole reporting chain', 'From the company database, show every employee’s <code>name</code> and <code>level</code> in the org chart, where Priya (no manager) is level 0.',
"""WITH RECURSIVE c(id, name, level) AS (SELECT id, name, 0 FROM employees WHERE manager_id IS NULL UNION ALL SELECT e.id, e.name, c.level + 1 FROM employees e JOIN c ON e.manager_id = c.id)
SELECT name, level FROM c;""", db='company', hint='A recursive CTE starting from manager_id IS NULL.', why='Each round goes one level down the chart.')}
<p>&ldquo;The whole chain&rdquo; means that you do not know how many levels there are. So start with the one who has no boss, and then go down round by round.</p>
<h3>Looking at the result properly</h3>
<p>Do not simply count how many you got right. With each mistake note which of three kinds it was. Did you not know which tool to use. Then go back to the table at the top of this chapter. Did you know the tool but not the spelling. Then type the example from the chapter three times. Or did you read the question wrongly. Then practise the underlining. The three need quite different medicine, and most people always take the second.</p>
''', kw=['mock test', 'practice paper', 'hands on SQL', 'timed tasks', 'exam practice'])
K.talk('mock', '''Here is a mock paper of hands on tasks, each checked by the real SQLite engine. They climb from easy to hard. Find products to reorder and sort them.
Work out revenue per order with a three table join. List customers who never ordered with NOT EXISTS. Find each customer's latest order with a window
function, and finally list the whole org chart with a recursive query. Give yourself about ten minutes per task, try without looking back, and only then
press Show answer. If a task beats you, the hint names the chapter idea to revise. Think of a sports practice match played under real match rules.''')

K.lesson('levels', 'Where to go next', f'''
<h3>The way from here</h3>
{ladder(
    '<p>You can ask a database clear questions: filter, sort, group and join. Keep practising on real data you care about, such as your expenses or a sports table.</p>',
    '<p>You can design schemas, write window functions and recursive queries, read plans and use transactions. Build a small app with PostgreSQL or SQLite and write its queries by hand.</p>',
    '<p>Go deeper into internals: read the SQLite architecture pages, PostgreSQL’s planner and MVCC documentation, and Database System Concepts or the CMU database course lectures by Andy Pavlo.</p>',
    '<p>Research directions: query optimization, transaction processing at scale, learned database components, and natural language to SQL. Read papers from SIGMOD, VLDB and CIDR, starting with the classics cited in each chapter here.</p>')}
{deep('Practice sites and datasets', '<p>Practise with public datasets such as the Chinook music store or Northwind sample databases, government open data portals, and interview practice sites that offer SQL problems. Run everything in a local SQLite or PostgreSQL, so you also learn to load data and create indexes.</p>')}
<h3>A second example: Kasia and the interview in Gdynia</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Kasia worked in a hotel for eight years and learned SQL in the evenings. In Gdynia she has an interview for a position in which reports are made for a chain of hotels. She is nervous, since the other applicants have studied.</p>
<p>The first question is simple, and she answers it quickly. The second: &ldquo;We would like to know which guests came back within a year.&rdquo; Kasia does not begin to write. She asks: &ldquo;Within a year of the first stay, or within a year of any earlier one?&rdquo; The two people opposite look at each other. They had not discussed it.</p>
<p>She decides on &ldquo;any earlier one&rdquo;, says this aloud and writes <code>LAG</code> over the date of arrival, for each guest. Then she stops. "I am not sure how one calculates the difference between two dates in your system. In SQLite I would use <code>julianday</code>. Which one do you use?&ldquo; &rdquo;PostgreSQL.&ldquo; &rdquo;Then I would look it up."</p>
<p>In the third question she makes a mistake. She puts a condition for the average into the <code>WHERE</code>. When she reads it aloud, she notices it herself: &ldquo;That cannot work, at this point the groups do not exist yet.&rdquo; She crosses it out and writes <code>HAVING</code>.</p>
<p>At the end the woman asks what Kasia noticed about their hotel table. She had received it at the beginning. Kasia says: &ldquo;The guest&rsquo;s telephone number stands with each booking. If someone changes their number, you have two.&rdquo; From her time at the reception she knows how often this happens.</p>
<p>She got the position. Later she asked why. It was not the queries, they said. The others had been able to write those too. It was the first question back, and the fact that she had read her own mistake aloud.</p>
<h3>A wrong belief: &ldquo;first I have to know everything, then I apply&rdquo;</h3>
<p>Nobody knows everything about databases. People who have been working with them for twenty years look up the spelling of <code>ALTER TABLE</code>. What you need for the beginning are the first three parts of this course, really practised, and a feeling for the rest. That you know what a transaction is for and where you would look it up is enough.</p>
<p>The best preparation is a small project of your own. Take something that interests you: your running times, the recipes of your family, the matches of your club. Design three tables, put in real data, and ask ten questions. After that you have something to talk about in each interview, and it is yours.</p>
<h3>What you should take with you</h3>
<ul><li>Read the question to the end and put a word from SQL under each part.</li><li>&ldquo;Each&rdquo; means grouping, &ldquo;never&rdquo; means that something is missing, &ldquo;latest of each&rdquo; means numbering.</li><li>Say the logical order to yourself: from the table over the condition and the groups to the sorting.</li><li>Ask about ties and gaps before you write.</li><li>Write assumptions down. Check results with a small sum.</li><li>Practise by solving and not by reading.</li></ul>
<p>Something for today: choose three labs from quite different chapters and solve them without looking anything up. Then think of ten questions about something that interests you, and note next to each one which chapter it belongs to. This list is your first project.</p>
''', kw=['next steps', 'practice', 'Chinook', 'Northwind', 'CMU database course', 'SIGMOD', 'VLDB'])
K.talk('levels', '''You have reached the end of the course. If you are a beginner, keep asking real questions of data you care about, like your expenses or a cricket
table. If you are at college level, build a small app and write its queries by hand. To go deeper, read how SQLite and PostgreSQL work inside, and follow
a university database course. For research, read the classic papers cited in each chapter, then new ones from the big database conferences. Keep the
playground open and practise a little every day. Think of learning to swim, where a few lengths each day beat one long swim a month.''')

for q in [
    ('e', 'Which clause filters groups after GROUP BY?', ['WHERE', 'HAVING', 'ORDER BY', 'LIMIT'], 1, 'Groups.', 'HAVING filters groups.'),
    ('e', 'COUNT(*) versus COUNT(email)', ['Same always', 'COUNT(email) skips NULL emails', 'COUNT(*) skips NULLs', 'Both skip duplicates'], 1, 'NULLs.', 'COUNT(column) ignores NULL.'),
    ('e', 'Which join keeps every row of the left table?', ['INNER', 'LEFT', 'CROSS', 'NATURAL'], 1, 'Left.', 'Unmatched left rows get NULLs.'),
    ('e', 'DROP TABLE removes', ['Some rows', 'The table and all its rows', 'Only the index', 'Nothing'], 1, 'Gone.', 'The whole table.'),
    ('m', 'Which runs first in the logical order?', ['SELECT', 'WHERE', 'ORDER BY', 'HAVING'], 1, 'Before grouping.', 'FROM, then WHERE.'),
    ('m', 'NOT IN (subquery) returns no rows when the subquery', ['Is empty', 'Contains a NULL', 'Has duplicates', 'Is sorted'], 1, 'Unknown.', 'Use NOT EXISTS.'),
    ('m', 'Salaries 9, 8, 8, 7. The 2nd highest distinct salary is', ['9', '8', '7', '8 and 8'], 1, 'Distinct.', 'DENSE_RANK = 2 gives 8.'),
    ('m', 'A covering index helps because', ['It is unique', 'The table is not read', 'It sorts randomly', 'It locks rows'], 1, 'Index only.', 'All needed columns are in the index.'),
    ('m', '3NF removes', ['Repeating groups', 'Partial dependencies', 'Transitive dependencies', 'Foreign keys'], 2, 'Non key to non key.', 'Transitive dependencies.'),
    ('m', 'A lost update is prevented by', ['SET balance = 600', 'SET balance = balance + 100', 'A view', 'An index'], 1, 'Atomic.', 'Let the database do the arithmetic.'),
    ('h', 'Which keeps ties for top N per group?', ['ROW_NUMBER', 'RANK', 'NTILE', 'LAG'], 1, 'Ties.', 'RANK shares ranks.'),
    ('h', 'The main defence against SQL injection', ['Escaping by hand', 'Parameterized queries', 'Long table names', 'Views'], 1, 'Parameters.', 'Values never become code.'),
    ('x', 'Snapshot isolation can still allow', ['Dirty reads', 'Write skew', 'Lost commits', 'Syntax errors'], 1, 'Disjoint writes.', 'Write skew.')]:
    K.quiz(*q)

sec = value('company', 'SELECT MAX(salary) FROM employees WHERE salary < (SELECT MAX(salary) FROM employees)')
K.calc('e', 'What is the second highest salary at Orbit Tech?', str(sec), 'Below the maximum.',
       ['The highest is 250000 (Priya).', 'The next is 150000 (Rahul).', eq(f'{sec}')], check=sec)
c9 = value('school', 'SELECT count(*) FROM students WHERE class = 9')
K.calc('e', 'How many students are in class 9?', str(c9), 'Count the rows.',
       ['Chitra, Dev and Hari are in class 9.', 'Count them.', eq(f'{c9} students')], check=c9)
th = value('company', 'SELECT DISTINCT salary FROM (SELECT salary, DENSE_RANK() OVER (ORDER BY salary DESC) AS r FROM employees) WHERE r = 3')
K.calc('m', 'What is the 3rd highest distinct salary?', str(th), 'DENSE_RANK = 3.',
       ['Distinct salaries from the top: 250000, 150000, 140000.', 'The third is 140000.', eq(f'{th}')], check=th)
nm = value('company', 'SELECT count(*) FROM employees e JOIN employees m ON m.id = e.manager_id WHERE e.salary > m.salary')
K.calc('m', 'How many employees earn more than their manager?', str(nm), 'Self join and compare.',
       ['Compare each salary with the manager’s salary.', 'Every manager here earns more than each of their reports.', eq(f'{nm}')], check=nm)
nod = value('shop', 'SELECT count(*) FROM customers c WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id)')
K.calc('m', 'How many customers have never ordered?', str(nod), 'Anti join.',
       ['Customers 4, 6 and 8 have no orders.', 'Count them.', eq(f'{nod} customers')], check=nod)
rv = value('shop', "SELECT MAX(r) FROM (SELECT SUM(oi.qty * p.price) AS r FROM orders o JOIN order_items oi ON oi.order_id = o.id JOIN products p ON p.id = oi.product_id WHERE o.status <> 'cancelled' GROUP BY o.id)")
K.calc('m', 'What is the highest revenue of a single order (cancelled left out)?', str(rv), 'Compute per order.',
       ['Order 107: 1499 + 699 = 2198.', 'Order 104: 2 × 699 + 10 × 60 = 1998, order 102: 1499.', eq(f'highest = {rv}')], check=rv)
av = value('school', 'SELECT ROUND(AVG(score), 1) FROM marks WHERE course_id = 4')
K.calc('h', 'What is the average Chemistry (course 4) score, rounded to 1 decimal?', str(av), 'NULL is skipped.',
       ['Scores 81, NULL and 87.', 'AVG skips NULL: (81 + 87) ÷ 2.', eq(f'{av}')], check=av)
K.calc('h', 'A 3 table schema has tables of 10, 1,000 and 1,000,000 rows, joined by indexed keys starting from the 10 row table. About how many index lookups does a nested loop need if each row matches one row in the next table?', '20', 'One lookup per row per step.',
       ['10 rows look up 10 rows in the second table.', 'Those 10 rows look up 10 rows in the third.', eq('10 + 10 = 20 lookups')], check=20)

K.must('Logical order', 'FROM, WHERE, GROUP BY, HAVING, SELECT, ORDER BY, LIMIT explains aliases, HAVING and window function rules.')
K.must('Interview patterns', 'Second highest, self join, anti join, top N per group, duplicates, running totals, recursive chains.')
K.must('Traps', 'NULLs in NOT IN, ties in ranking, COUNT(column) skipping NULLs, missing WHERE in UPDATE and DELETE.')
K.must('Design answers', 'Entities, keys, relationships, constraints for rules, then argue 1NF, 2NF and 3NF.')
K.must('Keep practising', 'Use the playground daily and real datasets. Revise each chapter’s Summary tab before an exam.')

T = K.topic(
    slug='sql-exam', topic='sql-exam', kind='revision',
    step=(9, 'Exam and interview revision', 'sql-revision', 'Revise the whole course with school questions, classic interview queries, a design answer and a mock paper.', 'All levels'),
    title='Exam and interview revision', short='Exam revision', badge='9.1', minutes=60, added='2026-11-23',
    lead='Revise the whole course: a chapter map, school board questions with model answers, the classic interview queries and their traps, a full design answer, and a mock paper checked by SQLite.',
    desc='Course map, logical order, school and first year SQL questions, WHERE versus HAVING, DELETE versus DROP, second and Nth highest salary, self join, anti join, top per group, schema design model answer, mock paper with hands on tasks.',
    summary='A chapter map, school questions, interview queries, a design answer and a mock paper.',
    keywords=['SQL exam', 'SQL interview', 'second highest salary', 'mock test', 'revision', 'model answers'],
    recap='<p>Map each question to its pattern, mention the traps, and practise with the engine until the patterns feel natural.</p>')
