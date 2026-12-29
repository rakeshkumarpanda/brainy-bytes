# Chapter 6.1: window functions: OVER, PARTITION BY, ORDER BY inside OVER, ranking (ROW_NUMBER, RANK, DENSE_RANK, NTILE,
# PERCENT_RANK, CUME_DIST), offset functions (LAG, LEAD, FIRST_VALUE, LAST_VALUE, NTH_VALUE), aggregates as windows,
# frames (ROWS, RANGE, GROUPS, default frame), named WINDOW clause, and why they cannot go in WHERE.
# Sources: sqlite.org windowfunctions.html (added in 3.25.0, 2018, default frame RANGE BETWEEN UNBOUNDED PRECEDING AND
# CURRENT ROW, GROUPS and EXCLUDE), postgresql.org tutorial-window.html and functions-window.html, MySQL 8.0 window functions.
from cvkit import fx, fxs, ladder, scene, note, deep, table, steps, eq
from sqlkit import SKit, pk, value, grid

K = SKit()

K.lesson('over', 'OVER: an answer for every row', f'''
<h3>The school report with the class average in brackets</h3>
<p>On some school reports, behind each mark there is a small number in brackets: the average of the class. Maths 2 (2.8). For the parents this is worth a lot. The mark alone says little. Next to the average one sees at once whether the test was difficult.</p>
<p>Think about what <code>GROUP BY</code> would make out of this. It would give a sheet with one line for the class: average 2.8. All the children have disappeared, melted into one number. That is an answer to a different question.</p>
<p>What one wants here is both at the same time: each child stays, and next to each one stands something that was worked out from the whole group. Exactly this is what a window function does. The name comes from the thought that each row looks through a window at some other rows, works something out and writes it down next to itself.</p>
{fxs(fx('Window function', '<code>function(...) OVER (PARTITION BY a ORDER BY b)</code>', 'PARTITION BY makes groups, ORDER BY sorts inside each group. Both are optional.', key=True),
     fx('Whole table', '<code>AVG(salary) OVER ()</code>', 'Empty brackets: the window is every row of the result.'))}
<p>The word that does everything is <code>OVER</code>. <code>AVG(salary)</code> alone melts the rows together. <code>AVG(salary) OVER (...)</code> lets them stand and writes the result next to them. In the brackets stands what the row sees through its window. Empty brackets mean: everything. <code>PARTITION BY dept_id</code> means: only the rows of my own department.</p>
{K.sql('avg', """SELECT name, dept_id, salary,
       AVG(salary) OVER (PARTITION BY dept_id) AS dept_avg,
       salary - AVG(salary) OVER (PARTITION BY dept_id) AS diff
FROM employees
WHERE dept_id IS NOT NULL
ORDER BY dept_id, salary DESC;""", db='company', title='Each employee beside their department’s average', notes={2: 'One average per department, repeated on every row of that department.', 3: 'Compare each person with their own group, impossible with plain GROUP BY.'})}
<p>Nine rows go in and nine come out. In the first four stands the same 146250, the average of department 1. In the fifth a new department begins, and with it a new average, 93333 and a third.</p>
<p>The last column is the actual gain. Priya is 103750 above the average of her own department, Sneha 56250 below. This subtraction needs two numbers in one row that come from two different levels: one from the person, one from the group. Without a window you would have to work out the averages first and then join them back on, as you did with <code>WITH</code> in chapter 4.3. It works, but it takes twice as many lines.</p>
{table(['', 'GROUP BY', 'Window function'], [
    ['Rows in the result', 'one per group', 'one per input row'],
    ['Can show row details', 'only grouped columns', 'yes, every column'],
    ['Written', 'GROUP BY dept_id', 'OVER (PARTITION BY dept_id)']])}
<h3>When it becomes a question of fairness</h3>
<p>Is 90000 a lot? The question cannot be answered. In department 1 it is the lowest salary, in department 3 it would be the highest.</p>
<p>This is why windows are so popular in evaluations. They hardly ever show a number alone. They show it next to that of the neighbours, the group, the day before. Whoever only sees &ldquo;Shop 12: sales 8000&rdquo; nods. Whoever sees &ldquo;Shop 12: sales 8000, average of the shops in this town 14000&rdquo; picks up the telephone.</p>
{K.lab('l-share', 'e', 'Share of the company payroll', 'From the company database, show each employee’s <code>name</code>, <code>salary</code> and <code>total</code>, the sum of all salaries, on every row.',
"""SELECT name, salary, SUM(salary) OVER () AS total FROM employees;""", db='company', hint='SUM(salary) OVER () with empty brackets.', why='Empty OVER () makes the whole table one window.')}
''', kw=['window function', 'OVER', 'PARTITION BY', 'analytic function', 'group answer per row'])
K.talk('over', '''GROUP BY folds many rows into one answer per group. Sometimes you want the group answer next to every row instead, such as each employee beside
the average salary of their department. That is what a window function does. You write an ordinary function, like AVG, and add the word OVER with
brackets. Inside the brackets, PARTITION BY says how to split the rows into groups, and every row keeps its own line. With empty brackets the window
is the whole table. Now you can compare each person with their own group in a single query, which plain GROUP BY cannot do. Think of a class photo
where each child's height is written next to the class average.''')

K.lesson('rank', 'Ranking: ROW_NUMBER, RANK and DENSE_RANK', f'''
<h3>Two silver medals</h3>
<p>At a school sports day two girls jump exactly 4.20 metres, and only one jumped further. What do they get? At most competitions both get silver, there is no bronze, and the next one is fourth. In a different school they say: both get silver, and the next one gets bronze, because otherwise it would be a pity. And if there is only one single cup for second place left, one has to draw lots.</p>
<p>These are three sensible answers, and SQL has a function for each one.</p>
{pk('sqwin')}
<p>Start in the animation with <code>RANK</code>, and go through it step by step. Then switch to <code>DENSE_RANK</code> and to <code>ROW_NUMBER</code> and pay attention only to the rows with the same salary. Everywhere else the three are the same.</p>
{K.sql('ranks', """SELECT name, salary,
       ROW_NUMBER() OVER (ORDER BY salary DESC) AS row_num,
       RANK()       OVER (ORDER BY salary DESC) AS rnk,
       DENSE_RANK() OVER (ORDER BY salary DESC) AS dense
FROM employees
WHERE dept_id = 2;""", db='company', title='Joseph and Kiran earn the same', notes={2: 'Ties get different numbers, in no promised order.', 3: 'Ties share 2, and the next rank is 4: a gap.', 4: 'Ties share 2, and the next rank is 3: no gap.'})}
<p>Joseph and Kiran both earn 70000. <code>ROW_NUMBER</code> gives them 2 and 3, because it simply counts through. Who gets the 2 is an accident. <code>RANK</code> gives both the 2, and <code>DENSE_RANK</code> does the same. The difference would be seen only with a fourth person: with <code>RANK</code> they would be fourth, with <code>DENSE_RANK</code> third.</p>
{table(['Function', 'Salaries 140, 70, 70, 60', 'Use it for'], [
    ['ROW_NUMBER()', '1, 2, 3, 4', 'picking exactly one row per group, paging'],
    ['RANK()', '1, 2, 2, 4', 'sports style positions'],
    ['DENSE_RANK()', '1, 2, 2, 3', 'the second highest distinct value'],
    ['NTILE(4)', 'splits rows into 4 nearly equal buckets', 'quartiles'],
    ['PERCENT_RANK(), CUME_DIST()', 'relative position from 0 to 1', 'percentiles']])}
<p>You can remember it by means of a queue. <code>RANK</code> counts how many people stand in front of you and adds one. If three are in front, you are fourth. <code>DENSE_RANK</code> counts how many different steps of the podium are above you. <code>ROW_NUMBER</code> is the number on the slip from the machine at the counter: everyone gets their own, no matter what.</p>
<h3>A fresh start for each group</h3>
{K.sql('perdept', """SELECT name, dept_id, salary,
       RANK() OVER (PARTITION BY dept_id ORDER BY salary DESC) AS rank_in_dept
FROM employees
WHERE dept_id IS NOT NULL
ORDER BY dept_id, rank_in_dept;""", db='company', title='Rank inside each department', notes={2: 'Ranking restarts at 1 in every partition.'})}
<p>With <code>PARTITION BY</code> the counting begins again at 1 in each department. There are now three people in first place, one for each department. The salary of Mohan, 85000, would only be somewhere in the middle of the whole company. In his department he is at the top.</p>
<p>This is the foundation of the question that is probably asked most often in interviews: the best two of each group. You will find the solution in chapter 6.3. You already have the most difficult part of it here.</p>
{note('ROW_NUMBER breaks ties in no guaranteed order. Add a tie breaker such as id to the ORDER BY when the result must be the same every time.', 'warn')}
<p>The warning is not theoretical. Imagine a website that shows ten products per page, sorted by price, with <code>ROW_NUMBER</code>. Three products cost the same. On page 1 the database puts one of them in tenth place, and on the next call another one. The customer then sees the same product on two pages and never sees the third. As soon as you add the <code>id</code> to the sorting, the order is the same each time.</p>
{K.lab('l-rank', 'm', 'Rank the marks', 'From the school database, show <code>student_id</code>, <code>score</code> and <code>pos</code>, the DENSE_RANK of the score from highest to lowest, for course 1.',
"""SELECT student_id, score, DENSE_RANK() OVER (ORDER BY score DESC) AS pos FROM marks WHERE course_id = 1;""", db='school', hint='DENSE_RANK() OVER (ORDER BY score DESC), with WHERE course_id = 1.', why='WHERE runs first, then the ranking runs over the four Algebra marks.')}
<h3>Dividing into quarters</h3>
<p><code>NTILE(4)</code> answers a question that is asked in every sales department: who are our best quarter of customers. All are lined up by turnover and then divided into four groups of nearly equal size. Number 1 is the best quarter.</p>
<p>It is like dividing children into four teams for a treasure hunt after lining them up by height. With 22 children two teams get six and two get five. The database gives the additional ones to the first groups.</p>
<p>Be careful with ties here too. If the sixth and the seventh are exactly the same height, one of them still goes into team 1 and the other into team 2. The border runs right through between two equal ones, because the size of the groups is what counts and not the value. If it is about discounts or grades, this is unfair, and somebody will complain. Then rather lay down a fixed limit, for example everybody above 5,000, and use the quarters only for looking at.</p>
''', kw=['ROW_NUMBER', 'RANK', 'DENSE_RANK', 'NTILE', 'PERCENT_RANK', 'CUME_DIST', 'ties', 'ranking'])
K.talk('rank', '''Put ORDER BY inside the OVER brackets and the function can number or rank rows. ROW_NUMBER gives one, two, three, four, even when two salaries
tie. RANK gives tied rows the same rank and then skips, so you get one, two, two, four, like positions in a race. DENSE_RANK also shares the rank but
does not skip, giving one, two, two, three. Add PARTITION BY and the numbering restarts in each department. In the animation, pick each function and
watch Pip light up the rows it compares for every employee. Joseph and Kiran earn the same, so watch what happens to them. Think of a sports day where
two runners cross the line together.''')

K.lesson('offset', 'Running totals, LAG and LEAD', f'''
<h3>The bank statement</h3>
<p>Take a look at a bank statement. Each row has an amount, and next to it stands a second number: the balance after this booking. This second number is not a property of the booking. It comes about because everything from the top down to here was added together.</p>
<p>That is a running total, and with a window it is one line. The window here is not the whole group, but the part from the beginning up to the current row. It grows by one with each row. The sorting makes the difference. Without <code>ORDER BY</code> there is no &ldquo;up to here&rdquo;, because there is no order.</p>
{K.sql('running', """WITH daily AS (
  SELECT o.order_date, SUM(oi.qty * p.price) AS sales
  FROM orders o JOIN order_items oi ON oi.order_id = o.id
  JOIN products p ON p.id = oi.product_id
  WHERE o.status <> 'cancelled'
  GROUP BY o.order_date
)
SELECT order_date, sales,
       SUM(sales) OVER (ORDER BY order_date) AS running_total,
       sales - LAG(sales) OVER (ORDER BY order_date) AS change
FROM daily;""", title='Sales per day with a running total and the change from the day before', notes={9: 'Adds every day up to this one.', 10: 'LAG gives the previous day’s sales, NULL on the first day.'})}
<p>The query first makes one row out of each day. This happens in the step <code>daily</code>. Then two windows look at these nine rows.</p>
<p>The running total begins with 540. On the second day 1499 is added, which makes 2039. At the bottom stands 9415, the sum of everything. You can check it: the last running total has to be the same as the total sum. If it is not, something went wrong in between.</p>
<p>The column <code>change</code> looks one row up. On 3 June 1499 was taken and before that 540, so 959 more. On 10 June it was 790, so 709 less. On the first day there is no day before, and there stands <code>NULL</code>. That is honest. A 0 would claim that nothing had changed.</p>
{table(['Function', 'Returns'], [
    ['LAG(x) and LAG(x, n, default)', 'x from the row n places before, default when there is none'],
    ['LEAD(x)', 'x from the next row'],
    ['FIRST_VALUE(x), LAST_VALUE(x)', 'x from the first or last row of the frame'],
    ['NTH_VALUE(x, n)', 'x from row n of the frame']])}
<h3>Careful with the word &ldquo;day before&rdquo;</h3>
<p>Look at the dates. After 3 June comes 10 June. <code>LAG</code> gives the previous row, not the previous day. In between lie six days on which nobody bought anything, and these days do not exist in the table.</p>
<p>For the question &ldquo;how much more than at the last sale&rdquo; that is right. For the question &ldquo;how much more than yesterday&rdquo; it is wrong. If you need yesterday, there has to be a row for each day, even for those with zero. In the next chapter you will see how one creates a calendar for this out of nothing.</p>
<h3>Who came after me</h3>
{K.sql('lead', """SELECT name, hired,
       LEAD(name) OVER (ORDER BY hired) AS next_hire,
       FIRST_VALUE(name) OVER (ORDER BY hired) AS first_hire
FROM employees ORDER BY hired;""", db='company', title='Who joined next, and who was first', notes={2: 'The next person by hire date, NULL for the newest.', 3: 'The first row of the frame is always the earliest hire.'})}
<p><code>LEAD</code> is the counterpart and looks downwards. For each person stands there who was hired next. With Zoya it is empty, she is the newest. <code>FIRST_VALUE</code> fetches the first of the window each time, always Priya.</p>
<p>With <code>LEAD</code> one can solve a problem that comes up constantly: durations. There is a table with &ldquo;machine switched to red at 9:12&rdquo;, &ldquo;to green at 9:40&rdquo;. How long was it red? With <code>LEAD</code> the time of the next change stands next to each change, and one only has to subtract.</p>
{K.lab('l-running', 'm', 'Running count of customers', 'Show each customer’s <code>name</code>, <code>joined</code> date and <code>so_far</code>, the number of customers who had joined up to that date, ordered by joined.',
"""SELECT name, joined, COUNT(*) OVER (ORDER BY joined) AS so_far FROM customers ORDER BY joined;""", hint='COUNT(*) OVER (ORDER BY joined).', why='With ORDER BY, COUNT counts from the first row up to the current one.', ordered=True)}
{K.lab('l-lag', 'h', 'Days between orders', 'For customer 1, show each order <code>id</code>, <code>order_date</code> and <code>gap</code>, the number of days since that customer’s previous order (NULL for the first). Use julianday.',
"""SELECT id, order_date, julianday(order_date) - julianday(LAG(order_date) OVER (ORDER BY order_date)) AS gap FROM orders WHERE customer_id = 1;""", hint='julianday(order_date) - julianday(LAG(order_date) OVER (ORDER BY order_date))', why='LAG fetches the previous date, julianday turns both dates into day numbers.')}
<h3>Filling up with the last known value</h3>
<p>Imagine a thermometer that sends a message only when the temperature changes. At 8:00 there is 21, at 8:40 there is 22, in between nothing. Now somebody asks what the temperature was at 8:20. The answer is 21, because nothing has changed since then.</p>
<p>In a table with a row for every ten minutes there are gaps at 8:10, 8:20 and 8:30. <code>LAG</code> helps only with the first gap, because the row before the second one is itself a gap. One needs &ldquo;the last value that is not missing&rdquo;. Some databases have the addition <code>IGNORE NULLS</code> for this. In SQLite one helps oneself with a trick: count with a running <code>COUNT(value)</code> how many real values there have been so far. This number stays the same during the gap. So all rows with the same number belong together, and within this group one takes the <code>MAX(value)</code>.</p>
<p>You need not remember this by heart. Remember that a running count can make groups out of a sequence. This idea is behind many of the clever solutions that you will come across, also behind the islands in the next chapter but one.</p>
''', kw=['running total', 'cumulative sum', 'LAG', 'LEAD', 'FIRST_VALUE', 'LAST_VALUE', 'NTH_VALUE', 'previous row'])
K.talk('offset', '''With ORDER BY inside OVER, SUM turns into a running total. For each row it adds everything from the start of the group up to that row, which is how
bank statements show a balance after every transaction. LAG reaches back to the row before, and LEAD looks ahead to the row after, so you can work out
the change from yesterday or the time until the next order. The first row has nothing before it, so LAG gives NULL there unless you pass a default.
FIRST VALUE and LAST VALUE pick values from the ends of the window. Think of a cricket scoreboard that shows the runs of each over and the total so far.''')

K.lesson('frames', 'Frames, named windows and the WHERE trap', f'''
<h3>How wide the window is</h3>
<p>Up to now you have used two sizes. Without <code>ORDER BY</code> the window is the whole group. With <code>ORDER BY</code> it goes from the beginning up to here. But one can also set the width oneself. This setting is called the frame.</p>
<p>Everyone knows it from the weather. A single hot day says little about the summer. That is why one takes the average of the last seven days, and tomorrow again that of the last seven, which means that one day drops out at the back and a new one comes in at the front. The window has a fixed width and moves along.</p>
{table(['Frame', 'Meaning'], [
    ['no ORDER BY', 'the whole partition'],
    ['ORDER BY only (default)', 'RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW: start to here, tied rows included'],
    ['ROWS BETWEEN 2 PRECEDING AND CURRENT ROW', 'this row and the 2 before it: a 3 row moving window'],
    ['ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING', 'the whole partition, needed for LAST_VALUE to mean the true last row'],
    ['GROUPS BETWEEN 1 PRECEDING AND CURRENT ROW', 'this group of tied rows and the group before (SQLite, PostgreSQL)']])}
{K.sql('moving', """SELECT student_id, score,
       ROUND(AVG(score) OVER (ORDER BY student_id
             ROWS BETWEEN 1 PRECEDING AND 1 FOLLOWING), 1) AS smooth
FROM marks WHERE course_id = 1;""", db='school', title='A moving average over three rows', notes={3: 'The row before, this row and the row after.'})}
<p>Here the window is three rows wide: the one before, the current one and the one after. For student 2 this is 92, 64 and 88, which makes 81.3 on average. At the edges something is missing. Student 1 has nobody before them, so only two values are counted, 92 and 64, and this makes 78. The database does not complain about this. It takes what is there. So with a seven day average the first six values are not real seven day averages, and one should say so or leave them out.</p>
<h3>The trap with equal values</h3>
<p>Read the second row of the table once more. If you write only <code>ORDER BY</code>, the frame ends with the current row &ldquo;tied rows included&rdquo;. This means that rows with an equal value are treated as one block.</p>
<p>Suppose on 5 June there are two sales with 100 and 200, and before that the total is 1000. You expect 1100 and then 1300. You get 1300 twice, because both have the same date and so count as arriving at the same time. If you really want to go row by row, write <code>ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW</code> or make the sorting unique by adding the <code>id</code>.</p>
<p>It is the same trap with <code>LAST_VALUE</code>. Everyone expects the last row of the group from it, and gets the current row, because by default the window ends here.</p>
<h3>Giving a window a name</h3>
{K.sql('named', """SELECT name, salary,
       RANK() OVER w AS rnk,
       SUM(salary) OVER w AS running
FROM employees
WHERE dept_id = 1
WINDOW w AS (ORDER BY salary DESC);""", db='company', title='WINDOW names a window once', notes={6: 'Both functions reuse w.'})}
<p>If the same window is needed several times, it can be given a name at the end with <code>WINDOW w AS (...)</code>. This is shorter and safer. If someone changes the sorting later on, they do it in one place, and both columns continue to fit together.</p>
<h3>Why one cannot filter directly</h3>
{K.sql('trap', """SELECT name, RANK() OVER (ORDER BY salary DESC) AS rnk
FROM employees
WHERE RANK() OVER (ORDER BY salary DESC) <= 3;""", db='company', title='Window functions are not allowed in WHERE', err=True, notes={3: 'WHERE runs before window functions are computed, so SQLite refuses.'})}
<p>&ldquo;Show me those in the first three places&rdquo; sounds like <code>WHERE rnk &lt;= 3</code>. The database refuses. It is not being stubborn, it is about the order. At a race one has to let everybody run before one knows who was third. <code>WHERE</code> stands at the start and decides who may run at all. At that time there are no places yet.</p>
{K.sql('fix', """SELECT name, salary FROM (
  SELECT name, salary, RANK() OVER (ORDER BY salary DESC) AS rnk
  FROM employees
) WHERE rnk <= 3;""", db='company', title='The fix: rank in a subquery, filter outside', notes={4: 'The outer WHERE can read the finished ranks.'})}
<p>So one takes two steps. Inside everybody runs and gets a place. Outside one looks at the finished result list and cuts it off after the third. Whether you write this as a subquery or with <code>WITH</code> does not matter.</p>
{note('In the logical order of a query, window functions run after WHERE, GROUP BY and HAVING, and before ORDER BY and LIMIT. That is why they can use aggregates but cannot be filtered by WHERE in the same SELECT.', 'tip')}
<p>If you keep this order in mind, many error messages explain themselves. First <code>WHERE</code>, then the groups, then <code>HAVING</code>, then the windows, then sorting. Each step only knows what those before it have done.</p>
''', kw=['window frame', 'ROWS BETWEEN', 'RANGE', 'GROUPS', 'moving average', 'WINDOW clause', 'window in WHERE', 'QUALIFY'])
K.talk('frames', '''The frame is the exact set of rows an aggregate looks at for the current row. With no ORDER BY, it is the whole group. With ORDER BY, the default
frame runs from the start of the group to the current row, including any rows tied with it. You can set your own, such as ROWS BETWEEN one preceding
and one following, which gives a three row moving average that smooths out jumps. The WINDOW clause lets you name a window once and reuse it. One trap
catches everyone. Window functions are computed after WHERE, so you cannot filter on them there. Rank inside a subquery or CTE, then filter outside.
Think of a magnifying glass that slides along a line of numbers.''')

K.lesson('levels', 'From intuition to research', f'''
<h3>From the class average to the theory of frames</h3>
{ladder(
    '<p>A window function writes a group answer, such as a rank or an average, next to every row without hiding any rows.</p>',
    '<p>OVER (PARTITION BY ... ORDER BY ... frame) defines the window. Ranking, offset and aggregate functions all work over it. They run after GROUP BY and HAVING.</p>',
    '<p>Frames come in ROWS, RANGE and GROUPS units with EXCLUDE options. Engines sort once per distinct window and sweep the rows, keeping running state, so a running SUM costs about one pass after sorting.</p>',
    '<p>Efficient evaluation of arbitrary frames uses segment trees and similar structures (Leis et al., VLDB 2015, "Efficient Processing of Window Functions in Analytical SQL Queries"). Some engines add QUALIFY, a WHERE for window results, found in Snowflake, BigQuery, Teradata and DuckDB.</p>')}
{deep('Where window functions came from', '<p>They entered the SQL standard in SQL:2003 (first as OLAP functions in an amendment to SQL:1999). PostgreSQL added them in 8.4 (2009), SQL Server in 2005 with fuller frame support in 2012, MySQL in 8.0 (2018), and SQLite in 3.25.0 (2018).</p>')}
<h3>A second example: the swimming club in Halmstad</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Elin trains twelve teenagers at a swimming club in Halmstad. Once a week everybody swims 100 metres, and she writes down the time. After one season there are 380 rows: name, date, seconds.</p>
<p>At the end of the season she is supposed to nominate two for the regional competition. The first thought is to take the two with the best time. That is quickly done, with <code>ORDER BY seconds LIMIT 2</code>. The names are Wilma and Hugo.</p>
<p>But something about it bothers her. Hugo swam his best time in October. So she builds three columns next to each row. The first is the rank on that day, with <code>PARTITION BY</code> on the date. The second is the change compared with the week before, with <code>LAG</code> and <code>PARTITION BY</code> on the name. The third is the average of the last four times, with a frame of three rows before and the current one.</p>
<p>Now the list tells a story. In autumn Hugo was in first or second place nearly every week. Since January his four week average has become slower and slower. And Nils, who never stood out, has been a little faster each week since November. His average is now better than that of Hugo by almost a second.</p>
<p>Elin talks to Hugo. He grew nine centimetres in winter and is just learning to swim with longer arms. This is not a reason to worry, but it is a reason not to send him this spring. Nils goes, and he can hardly believe it.</p>
<p>Her first version had a mistake by the way. She had forgotten the <code>PARTITION BY</code> with the <code>LAG</code>. So for the first row of each child the last time of the previous child was subtracted, and Wilma had supposedly become 14 seconds slower in one week. Such an impossible number is a gift, because it is noticed. With similar times nobody would have seen it. So always look at the first row of each group. There it has to say <code>NULL</code>.</p>
<h3>A wrong belief: &ldquo;with window functions one saves the GROUP BY&rdquo;</h3>
<p>The two do different things, and often one needs both one after the other. <code>GROUP BY</code> makes one row out of many sales of a day. Only then does the window look at the days and calculate the running total. If you leave out the first step, the total runs over single sales, and the day before is suddenly the previous customer.</p>
<p>A simple test helps: say aloud what one row of the result is supposed to stand for. If it is &ldquo;one day&rdquo; and in the table one row is one sale, you need <code>GROUP BY</code>. If it remains the same thing and only something is to stand next to it, you need the window.</p>
<h3>What you should take with you</h3>
<ul><li>A window function writes something from the group next to each row, and no row disappears.</li><li><code>PARTITION BY</code> says with whom one is compared. <code>ORDER BY</code> says in which order.</li><li>With equal values: <code>ROW_NUMBER</code> always gives different numbers, <code>RANK</code> leaves a gap, <code>DENSE_RANK</code> does not.</li><li><code>LAG</code> looks one row back, not one day. In the first row of each group it has to say <code>NULL</code>.</li><li>The running total with equal dates jumps in blocks unless you write <code>ROWS</code>.</li><li>One cannot filter by a window in the same <code>WHERE</code>. First calculate inside, then cut off outside.</li></ul>
<p>Something for today: take your last five bank bookings or receipts. Write next to each one the running total and the difference to the one before. That is <code>SUM(...) OVER</code> and <code>LAG</code> with a pencil, and you will notice that you need the order for both.</p>
''', kw=['SQL:2003', 'segment tree', 'QUALIFY', 'window evaluation', 'OLAP functions'])
K.talk('levels', '''Here is the ladder for window functions. For a beginner, a window function writes a group answer next to every row without hiding any rows. At
college level, the OVER clause defines the window with partition, order and frame, and these functions run after grouping. At masters level, frames
come in rows, range and groups, and an engine sorts once and sweeps through the rows keeping a running state. At research level, clever structures
such as segment trees compute any frame quickly, and some engines add a QUALIFY clause to filter window results directly. Think of a teacher who
writes each student's rank on their own report card.''')

K.quiz('e', 'What turns SUM into a window function?', ['GROUP BY', 'OVER', 'WINDOW only', 'HAVING'], 1, 'Over.', 'SUM(...) OVER (...) is a window function.')
K.quiz('e', 'A window function returns', ['One row per group', 'One value per input row', 'One row total', 'Nothing'], 1, 'Every row stays.', 'Rows are not folded.')
K.quiz('e', 'Salaries 90, 80, 80, 70. RANK gives', ['1, 2, 3, 4', '1, 2, 2, 4', '1, 2, 2, 3', '1, 1, 2, 3'], 1, 'Gap after a tie.', 'Ties share 2, then 4.')
K.quiz('e', 'Same salaries. DENSE_RANK gives', ['1, 2, 3, 4', '1, 2, 2, 4', '1, 2, 2, 3', '2, 2, 3, 4'], 2, 'No gap.', 'Ties share 2, then 3.')
K.quiz('m', 'PARTITION BY dept_id makes ranking', ['Global', 'Restart in each department', 'Skip NULLs', 'Fail'], 1, 'Restart.', 'Each partition is ranked separately.')
K.quiz('m', 'LAG(x) on the first row of a partition returns', ['0', 'x', 'NULL', 'An error'], 2, 'Nothing before.', 'NULL unless a default is given.')
K.quiz('m', 'SUM(x) OVER (ORDER BY d) computes', ['The grand total', 'A running total', 'An average', 'A count'], 1, 'Up to here.', 'The default frame runs from the start to the current row.')
K.quiz('m', 'Why does WHERE RANK() OVER (...) <= 3 fail?', ['RANK is not real', 'WHERE runs before window functions', 'Needs GROUP BY', 'Too many brackets'], 1, 'Order of steps.', 'Filter in an outer query instead.')
K.quiz('m', 'ROWS BETWEEN 2 PRECEDING AND CURRENT ROW covers', ['2 rows', '3 rows', 'All rows', '1 row'], 1, 'Two plus this.', 'The current row and the two before.')
K.quiz('h', 'LAST_VALUE(x) OVER (ORDER BY d) often returns the current row’s x because', ['A bug', 'The default frame ends at the current row', 'NULLs', 'Sorting is random'], 1, 'Frame.', 'Use ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING.')
K.quiz('x', 'Which clause filters window results directly in Snowflake and DuckDB?', ['HAVING', 'QUALIFY', 'FILTER', 'LIMIT'], 1, 'Qualify.', 'QUALIFY is a WHERE for window functions.')

avg1 = value('company', 'SELECT AVG(salary) FROM employees WHERE dept_id = 1')
K.calc('e', 'What is the average salary in Engineering (dept 1)?', f'{avg1:g}', 'Four salaries.',
       ['250000 + 150000 + 90000 + 95000 = 585000.', 'There are 4 engineers.', eq(f'585000 ÷ 4 = {avg1:g}')], check=avg1)
r4 = value('company', "SELECT r FROM (SELECT name, RANK() OVER (ORDER BY salary DESC) AS r FROM employees) WHERE name = 'Joseph'")
K.calc('e', 'Across the whole company, what is Joseph’s RANK by salary, highest first?', str(r4), 'Count higher salaries.',
       ['Higher salaries: 250000, 150000, 140000, 95000, 90000, 85000.', 'That is 6 people above him.', eq(f'6 + 1 = {r4}')], check=r4)
d4 = value('company', "SELECT r FROM (SELECT name, DENSE_RANK() OVER (ORDER BY salary DESC) AS r FROM employees) WHERE name = 'Zoya'")
K.calc('m', 'What is Zoya’s DENSE_RANK by salary across the company?', str(d4), 'Distinct higher salaries plus 1.',
       ['Distinct salaries above 60000: 250000, 150000, 140000, 95000, 90000, 85000, 70000.', 'That is 7 distinct values.', eq(f'7 + 1 = {d4}')], check=d4)
rt = value('shop', "WITH daily AS (SELECT o.order_date, SUM(oi.qty * p.price) AS sales FROM orders o JOIN order_items oi ON oi.order_id = o.id JOIN products p ON p.id = oi.product_id WHERE o.status <> 'cancelled' GROUP BY o.order_date) SELECT rt FROM (SELECT order_date, SUM(sales) OVER (ORDER BY order_date) AS rt FROM daily) WHERE order_date = '2025-06-03'")
K.calc('m', 'In the running sales total, what is the value on 2025-06-03?', str(rt), 'Two days so far.',
       ['2025-06-01: order 101 = 2 × 120 + 5 × 60 = 540.', '2025-06-03: order 102 = 1 × 1499.', eq(f'540 + 1499 = {rt}')], check=rt)
K.calc('m', 'Ten rows are split by NTILE(4). How many rows does the first bucket get?', str(value('', 'SELECT count(*) FROM (SELECT NTILE(4) OVER (ORDER BY x) AS b FROM (WITH RECURSIVE n(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM n WHERE x < 10) SELECT x FROM n)) WHERE b = 1')), 'Larger buckets come first.',
       ['10 ÷ 4 = 2 remainder 2.', 'The first 2 buckets get one extra row.', eq('2 + 1 = 3 rows')], check=value('', 'SELECT count(*) FROM (SELECT NTILE(4) OVER (ORDER BY x) AS b FROM (WITH RECURSIVE n(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM n WHERE x < 10) SELECT x FROM n)) WHERE b = 1'))
gap = value('shop', "SELECT g FROM (SELECT id, julianday(order_date) - julianday(LAG(order_date) OVER (ORDER BY order_date)) AS g FROM orders WHERE customer_id = 1) WHERE id = 103")
K.calc('m', 'Customer 1 ordered on 2025-06-01 and 2025-06-10. What does the LAG gap give for order 103?', f'{gap:g}', 'Day numbers.',
       ['LAG gives 2025-06-01 for order 103.', 'Subtract the day numbers.', eq(f'10 − 1 = {gap:g} days')], check=gap)
mv = value('school', 'SELECT s FROM (SELECT student_id, AVG(score) OVER (ORDER BY student_id ROWS BETWEEN 1 PRECEDING AND 1 FOLLOWING) AS s FROM marks WHERE course_id = 1) WHERE student_id = 2')
K.calc('h', 'Algebra scores by student id are 92, 64, 88, 99. What is the 3 row moving average for student 2?', f'{mv:.2f}', 'One before, this, one after.',
       ['Student 2 sits between students 1 and 3.', 'Average of 92, 64 and 88.', eq(f'(92 + 64 + 88) ÷ 3 = 244 ÷ 3 ≈ {mv:.2f}')], check=mv, tol=0.01)
K.calc('h', 'Salaries in Sales sorted high to low are 140000, 70000, 70000. With the default RANGE frame, what is the running SUM on the first 70000 row?', '280000', 'Tied rows are in the frame.',
       ['RANGE includes all peers of the current row.', 'Both 70000 rows are peers.', eq('140000 + 70000 + 70000 = 280000')], check=value('company', "SELECT max(s) FROM (SELECT SUM(salary) OVER (ORDER BY salary DESC) AS s, salary FROM employees WHERE dept_id = 2) WHERE salary = 70000"))

K.must('OVER', 'function(...) OVER (PARTITION BY ... ORDER BY ...) gives a group answer on every row. Rows are not folded.')
K.must('Ranking', 'ROW_NUMBER never ties, RANK ties with gaps, DENSE_RANK ties without gaps. Add a tie breaker for stable results.')
K.must('Running and neighbours', 'An aggregate with ORDER BY is a running aggregate. LAG and LEAD read the previous and next rows.')
K.must('Frames', 'No ORDER BY means the whole partition. ORDER BY means start to current row with peers. ROWS BETWEEN sets your own.')
K.must('Filtering', 'Window functions run after WHERE, GROUP BY and HAVING. Filter on them in an outer query or CTE.')

T = K.topic(
    slug='sql-window', topic='sql-window', step=(6, 'Advanced queries', 'sql-advanced', 'Window functions, recursive queries and the patterns that solve real reporting problems.', 'Advanced'),
    title='Window functions: ranks, running totals and more', short='Window functions', badge='6.1', minutes=45, added='2026-11-23',
    lead='Put a group answer beside every row with OVER, rank with ROW_NUMBER, RANK and DENSE_RANK, build running totals, look at neighbouring rows with LAG and LEAD, and control frames.',
    desc='OVER and PARTITION BY, ROW_NUMBER, RANK, DENSE_RANK, NTILE, PERCENT_RANK, CUME_DIST, running totals, LAG, LEAD, FIRST_VALUE, LAST_VALUE, frames with ROWS, RANGE and GROUPS, named WINDOW, filtering in an outer query.',
    summary='OVER, ranking, running totals, LAG and LEAD, frames.',
    keywords=['window functions', 'OVER', 'PARTITION BY', 'ROW_NUMBER', 'RANK', 'LAG', 'running total'],
    recap='<p>Window functions keep every row and add a group answer: ranks, running totals, neighbours, all over a frame you control.</p>')
