# Chapter 2.1: built in functions: text, numbers, CASE, COALESCE, NULLIF, IIF, CAST, typeof, dates and times.
# Sources: sqlite.org lang_corefunc.html, lang_datefunc.html (date, time, datetime, julianday, unixepoch, strftime
# and modifiers), lang_expr.html (CASE, CAST), lang_mathfunc.html, datatype3.html (no date storage class).
from cvkit import fx, fxs, ladder, scene, note, deep, table, steps, eq
from sqlkit import SKit, pk, value, grid

K = SKit()

K.lesson('text', 'Text functions', f'''
<h3>The juicer on the worktop</h3>
<p>You put in an orange, and juice comes out. You put in the next one, and again juice comes out. The juicer does not remember the first orange, and it does not care who is holding it. One thing in, one thing out.</p>
<p>A function in SQL is such a machine. <code>upper('pune')</code> gives <code>PUNE</code>. If you write it in a query, it is applied to each row separately, once for Asha, once for Ravi, and so on. The original in the table remains as it is. You are looking at the juice, and the orange is still lying in the bowl.</p>
{table(['Function', 'What it gives', 'Example', 'Result'], [
    ['<code>upper(x)</code>, <code>lower(x)</code>', 'capitals or small letters', "<code>upper('pune')</code>", 'PUNE'],
    ['<code>length(x)</code>', 'number of characters', "<code>length('Notebook')</code>", '8'],
    ['<code>substr(x, start, n)</code>', 'n characters from position start (first is 1)', "<code>substr('Bhubaneswar', 1, 4)</code>", 'Bhub'],
    ['<code>trim(x)</code>', 'removes spaces at both ends', "<code>trim('  hi  ')</code>", 'hi'],
    ['<code>replace(x, a, b)</code>', 'swaps every a for b', "<code>replace('a-b-c', '-', '/')</code>", 'a/b/c'],
    ['<code>instr(x, y)</code>', 'position of y inside x, 0 if absent', "<code>instr('asha@mail.in', '@')</code>", '5']])}
<h3>Why anybody needs this at all</h3>
<p>Because people type. Whoever has ever read a list that was filled in by thirty volunteers knows the towns &ldquo;Pune&rdquo;, &ldquo;pune&rdquo;, &ldquo; Pune&rdquo; and &ldquo;PUNE &rdquo;. For a person this is one town. For a computer these are four different texts. With <code>trim(lower(city))</code> all four become the same one, and one can count sensibly.</p>
<p>A good habit is to clean things when they come in and not each time they go out. But the lists that one gets from others are as they are, and then these small machines are your cloth and bucket.</p>
{K.sql('txt', """SELECT name,
       upper(name) AS shout,
       length(name) AS letters,
       substr(email, instr(email, '@') + 1) AS domain
FROM customers
WHERE email IS NOT NULL;""", title='Cleaning and cutting text', notes={4: "instr finds the @, substr takes everything after it. With no length given, substr runs to the end."})}
<p>The last column is the most interesting one. The domain of an email address is everything after the <code>@</code>. <code>instr</code> tells us at which place the <code>@</code> is. With <code>asha@mail.in</code> this is place 5. Then <code>substr</code> begins one place further on, at 6, and goes to the end. Two small machines have been put one behind the other, and the juice from the first is the fruit for the second.</p>
<p>You read nested functions from the inside outwards. In <code>substr(email, instr(email, '@') + 1)</code> first look at the innermost bracket, work it out, put the result in its place, and then go one step outwards. In this way even five nested functions lose their terror.</p>
{note('Function names differ between engines. SQLite and PostgreSQL use substr and length. SQL Server uses SUBSTRING and LEN. MySQL has both SUBSTR and SUBSTRING. The idea is the same everywhere.', 'tip')}
<h3>Counting begins at one</h3>
<p>In most programming languages the first letter has the number 0. In SQL it has the number 1. <code>substr('Bhubaneswar', 1, 4)</code> gives <code>Bhub</code>. Whoever switches between Python and SQL gets this wrong again and again. Remember: SQL counts like a person who is counting apples, and nobody begins that with zero.</p>
{K.lab('l-initial', 'e', 'Initials', 'Show each customer <code>name</code> and a column <code>initial</code> holding the first letter of the name.', 'SELECT name, substr(name, 1, 1) AS initial FROM customers;', hint='substr(name, 1, 1) takes one character from position 1.', why='Positions in SQL strings start at 1, not 0.')}
<h3>Cutting out a piece from the middle</h3>
<p>Many texts have an inner structure. In an email there is an <code>@</code>, in a date there are hyphens, in an article number such as <code>KIT-0042-BLUE</code> three parts with a stroke in between. To get at a part you need two things: where it begins and how long it is.</p>
<p>If the place is always the same, it is easy. The month in <code>2025-06-01</code> begins with the sixth character and is two long, so <code>substr(order_date, 6, 2)</code>, and out comes <code>06</code>. If the place varies, look for it first. <code>instr(email, '@')</code> says where the <code>@</code> stands. The part behind it begins one further on: <code>substr(email, instr(email, '@') + 1)</code>. With <code>asha@mail.in</code> this makes <code>mail.in</code>.</p>
<p>Read such expressions from the inside. First the inner function gives a number, 5. Then the outer one cuts from the sixth character onwards. If you cannot see through it, show both in a column of their own next to each other. After you have looked at it once, you may put them into one another.</p>
<p>And if you need this part all the time, it should not be inside the text at all. An article number from which one constantly cuts out the colour is really three columns that somebody has glued together.</p>
''', kw=['function', 'upper', 'lower', 'length', 'substr', 'trim', 'replace', 'instr', 'text functions'])
K.talk('text', '''A function takes some values in and gives one value back, a bit like a juicer that takes fruit and gives juice. Text functions are
the ones you will use to clean messy data. Upper and lower change capital letters, length counts characters, trim removes spaces at the
ends, replace swaps one piece of text for another, and substr cuts out a piece. In SQL, positions start at one, not zero, so substr of
name from one for one character gives the first letter. In the example, instr finds the at sign in an email and substr keeps the part
after it, which is the domain. Think of these functions as the scissors, glue and eraser in your pencil box.''')

K.lesson('numbers', 'Numbers and CASE', f'''
<h3>The price tags in the market</h3>
<p>A stallholder at the market has written her prices on slate: 1.99, 2.49. When a customer buys 340 grams, she does not say &ldquo;eighty-four point six six cents&rdquo;. She rounds. How one rounds, up, down or to the nearest one, is a decision and not a natural law. SQL has a machine for each of these decisions.</p>
{table(['Function', 'What it gives', 'Example', 'Result'], [
    ['<code>round(x, d)</code>', 'x rounded to d decimal places', '<code>round(1499 * 0.9, 1)</code>', '1349.1'],
    ['<code>abs(x)</code>', 'distance from zero', '<code>abs(-7)</code>', '7'],
    ['<code>max(a, b)</code>, <code>min(a, b)</code>', 'with two or more arguments, the biggest or smallest of them', '<code>max(3, 9, 4)</code>', '9'],
    ['<code>ceil(x)</code>, <code>floor(x)</code>', 'round up or down to a whole number (SQLite math functions)', '<code>ceil(2.1)</code>', '3.0'],
    ['<code>x % y</code>', 'remainder', '<code>17 % 5</code>', '2']])}
<p>With money there is one rule on which nearly all people who work with accounts agree: calculate exactly and round once, at the end. If you round each line and then add up, there will be a few cents missing in the total or a few too many, and somebody will spend an afternoon looking for them.</p>
<h3>Sorting letters at the post office</h3>
<p>An employee stands in front of a set of pigeonholes. She takes a letter and goes through her questions from top to bottom. Does it have no stamp? Into this one. Is it larger than a sheet of paper? Into that one. Is it going abroad? Into the third. Everything else goes into the last one. As soon as one question fits, the letter is in, and she takes the next.</p>
<p><code>CASE</code> is this employee. The first question that fits wins. All those that come after it are not asked any more.</p>
{pk('sqcase')}
<p>In the animation set two price limits. Watch a product that is below the lower limit. The second question is not even looked at. Then set the lower limit to 100 and see which products move from one compartment to the other.</p>
{K.sql('case', """SELECT name, stock,
  CASE
    WHEN stock = 0 THEN 'Sold out'
    WHEN stock < 20 THEN 'Hurry, few left'
    ELSE 'In stock'
  END AS badge
FROM products
ORDER BY stock;""", title='Shop badges with CASE', notes={3: 'Checked first. A stock of 0 stops here.', 4: 'Only reached when stock is not 0.', 5: 'Used when no WHEN is true.'})}
<p>Look at the order of the questions. The lunch box has a stock of 0. This is also smaller than 20. If the question &ldquo;smaller than 20&rdquo; stood at the top, it would say &ldquo;Hurry, few left&rdquo; about something that is no longer there at all. The special cases have to come before the general ones. This is the only thing that one can really get wrong with <code>CASE</code>, and it happens constantly.</p>
{fxs(fx('Searched CASE', "<code>CASE WHEN cond THEN a WHEN cond2 THEN b ELSE c END</code>", 'The first true WHEN wins. A NULL test counts as not true.', key=True),
     fx('Simple CASE', "<code>CASE status WHEN 'pending' THEN 1 WHEN 'shipped' THEN 2 ELSE 3 END</code>", 'Compares one value with each WHEN using =.'),
     fx('IIF', "<code>iif(cond, a, b)</code>", 'A short CASE with one test. In SQLite since 3.32.0 and in SQL Server.'))}
<h3>What happens to letters without a pigeonhole</h3>
<p>If you leave out the <code>ELSE</code>, everything that has not fitted gets a NULL. Sometimes that is what one wants. Usually it is an oversight. So always write an <code>ELSE</code>, even if you believe that it will never be needed. Write <code>ELSE 'unknown'</code>. On the day on which &ldquo;unknown&rdquo; appears in the report, you will know at once that there is a kind of letter of which nobody had thought.</p>
{K.lab('l-case', 'm', 'Pass or fail', 'From the school database, show <code>student_id</code>, <code>course_id</code>, <code>score</code> and a column <code>result</code> that says <code>pass</code> when score is 50 or more and <code>fail</code> otherwise. Only include rows where score is not NULL.', "SELECT student_id, course_id, score, CASE WHEN score >= 50 THEN 'pass' ELSE 'fail' END AS result FROM marks WHERE score IS NOT NULL;", db='school', hint='CASE WHEN score &gt;= 50 THEN ... ELSE ... END AS result.', why='CASE turns a number into a label, one row at a time.')}
<h3>Rounding, and who gets the half cent</h3>
<p><code>ROUND(2.5)</code> makes 3. <code>ROUND(3.5)</code> makes 4. In SQLite halves are rounded away from zero, as most people learned at school. Other systems and some programming languages do it differently and always round halves to the next even number, so that 2.5 becomes 2. Neither is a mistake. But if the report and the bill come from two different systems, there is one cent of difference, and somebody will look for it for an afternoon.</p>
<p>The more important question is when you round. Three friends share a bill of 100. Each pays 33.33, that makes 99.99. Where is the cent? If you round each part and then add up, the errors add up too. If you add up first and round once at the end, there is only one rounding.</p>
<p>Therefore the rule is: calculate as exactly as possible, and round only for display. With money in whole cents there is an additional step. You have to decide who gets the remaining cent. Shops give it to the first or the last item, and it stands in their rules. It is not a question of mathematics but of agreement.</p>
''', kw=['round', 'abs', 'ceil', 'floor', 'CASE', 'WHEN', 'THEN', 'ELSE', 'IIF', 'searched case', 'simple case'])
K.talk('numbers', '''Number functions round, take absolute values and find the bigger or smaller of a few values. Round of x with one decimal place keeps
one digit after the point. Then comes CASE, which is the if and else of SQL. It checks its WHEN tests from top to bottom and returns
the answer of the first one that is true. If none is true, it returns the ELSE value, and with no ELSE it returns NULL. The order of the
tests matters. In the badge example, a stock of zero is caught by the first test, so it never reaches the hurry test below it. IIF is a
short form with one test. Think of CASE as a school grading chart, check the top band first and stop at the first band that fits.''')

K.lesson('nulls', 'COALESCE, NULLIF, CAST and typeof', f'''
<h3>The emergency contact</h3>
<p>On the form for the school trip it says: &ldquo;Whom should we ring? If nobody answers there, whom then? And if nobody answers there either?&rdquo; The teacher goes through the list from the front and takes the first one who can be reached.</p>
<p><code>COALESCE</code> does the same with values. You give it a list, and it takes the first one that is not missing. <code>COALESCE(mobile, landline, 'no number')</code>. The last one is best a fixed value, so that in any case something comes out.</p>
{K.sql('coal', """SELECT name,
       COALESCE(email, 'no email') AS contact,
       COALESCE(city, 'unknown city') AS place
FROM customers;""", title='Fallback values with COALESCE', notes={2: 'If email is NULL, the text no email is used instead.'})}
<p>Kabir and Vikram have no email, and instead of an empty cell the report says &ldquo;no email&rdquo;. Whoever reads the list knows that it is not a mistake in printing. But be careful: this is something for the display. If you wrote &ldquo;no email&rdquo; into the table itself, then some day a program would really try to send a message there.</p>
<h3>The opposite trick</h3>
<p><code>NULLIF(a, b)</code> makes a NULL out of a value that you do not want. It sounds pointless, and there is a very practical use for it. Some old systems write <code>-1</code> or <code>9999</code> for &ldquo;unknown&rdquo;. If one calculates an average temperature with this, it was 9999 degrees on Tuesday. <code>NULLIF(temperature, 9999)</code> turns it into what is meant, and averages leave it out by themselves.</p>
{K.sql('cast', """SELECT typeof(42), typeof(4.2), typeof('42'), typeof(NULL),
       CAST('42' AS INTEGER) + 1 AS from_text,
       100 / NULLIF(0, 0) AS safe_divide;""", db='', title='Types, CAST and a safe division', notes={1: 'typeof shows the storage class SQLite chose for a value.', 3: 'NULLIF(0, 0) is NULL, and dividing by NULL gives NULL instead of a failure.'})}
<p>And the famous division by zero. How many percent of the parcels have arrived, if no parcel was sent? In many engines the whole query breaks off with an error, because of a single row. With <code>NULLIF(count, 0)</code> the divisor becomes NULL and the result too. &ldquo;We do not know&rdquo; is exactly the honest answer here. SQLite itself is lenient and already gives NULL for a division by zero, but whoever writes it out is protected everywhere.</p>
<h3>A number that is dressed up as a text</h3>
<p><code>'42'</code> in quotation marks looks like a number and is a text. One notices it when sorting. As texts, <code>'9'</code> comes after <code>'10'</code>, because the 9 is larger than the 1. <code>CAST</code> turns one into the other. It is like the difference between a banknote and a photograph of a banknote. On a picture both look the same. Only with one of them can one pay.</p>
{table(['Storage class in SQLite', 'Holds', 'Example'], [
    ['NULL', 'a missing value', '<code>NULL</code>'],
    ['INTEGER', 'a whole number, stored in 0 to 8 bytes', '<code>42</code>'],
    ['REAL', 'an 8 byte floating point number', '<code>4.2</code>'],
    ['TEXT', 'a string', "<code>'Pune'</code>"],
    ['BLOB', 'raw bytes, stored exactly as given', "<code>x'CAFE'</code>"]])}
{note('SQLite is flexible about types: a column declared INTEGER can still hold text unless the table is STRICT. PostgreSQL, MySQL and SQL Server are strict and will reject or convert the value. Chapter 4.1 covers this in depth.', 'exam')}
{K.lab('l-coal', 'e', 'Fill the gaps', 'Show every customer <code>name</code> and their <code>city</code>, but show the text <code>Online</code> when the city is missing. Call the second column <code>city</code>.', "SELECT name, COALESCE(city, 'Online') AS city FROM customers;", hint="COALESCE(city, 'Online').", why='COALESCE returns the first value that is not NULL.')}
<h3>Two safety nets that work together</h3>
<p><code>COALESCE</code> and <code>NULLIF</code> are often used together, and there is one pattern that you should know by heart: dividing without an accident.</p>
<p>You want to know the average price per piece, that is, takings divided by the number of pieces. For an article that nobody has bought the number is 0. Dividing by zero is not possible. PostgreSQL stops the whole query with an error message because of this one article. SQLite gives <code>NULL</code>.</p>
<p><code>takings / NULLIF(pieces, 0)</code> works everywhere. If there are 0 pieces, <code>NULLIF</code> turns them into a gap, and dividing by a gap gives a gap. No accident, and the result says honestly: this cannot be said. If you want a text for the report, put <code>COALESCE(..., 'no sales')</code> around it. Read from the inside to the outside: make the dangerous value disappear, calculate, and give the gap a name.</p>
''', kw=['COALESCE', 'NULLIF', 'IFNULL', 'CAST', 'typeof', 'storage class', 'divide by zero'])
K.talk('nulls', '''Missing values are everywhere in real data, so SQL gives you tools for them. COALESCE takes a list and returns the first value that is
not NULL, which makes it perfect for fallbacks, like showing the words no email when the email is missing. NULLIF does the opposite. It
returns NULL when its two values are equal, and a famous use is dividing by NULLIF of a count and zero, so a zero becomes NULL and the
query does not fail. CAST changes a value from one type to another, and typeof tells you how SQLite stored a value. SQLite has five
storage classes: NULL, integer, real, text and blob. Think of COALESCE as a spare tyre, used only when the main one is missing.''')

K.lesson('dates', 'Dates and times', f'''
<h3>The calendar on the kitchen wall</h3>
<p>&ldquo;In five days&rdquo;, &ldquo;at the end of the month&rdquo;, &ldquo;how many more sleeps until the birthday&rdquo;. We calculate with days all the time, and we use a calendar for it, because it is surprisingly awkward. Months have 28, 29, 30 or 31 days. Nobody would work out &ldquo;45 days after 20 January&rdquo; in their head and bet money on it.</p>
<p>SQL has the calendar built in. SQLite keeps dates as ordinary text in the form <code>2025-06-01</code> and understands when you say: five days further on.</p>
{table(['Function', 'Gives', 'Example', 'Result'], [
    ['<code>date(x, modifiers)</code>', 'YYYY-MM-DD', "<code>date('2025-06-01', '+7 days')</code>", '2025-06-08'],
    ['<code>datetime(x)</code>', 'YYYY-MM-DD HH:MM:SS', "<code>datetime('2025-06-01 10:00', '+90 minutes')</code>", '2025-06-01 11:30:00'],
    ['<code>strftime(format, x)</code>', 'any format', "<code>strftime('%m', '2025-06-01')</code>", '06'],
    ['<code>julianday(x)</code>', 'days as a real number', "<code>julianday('2025-06-10') - julianday('2025-06-01')</code>", '9.0'],
    ['<code>unixepoch(x)</code>', 'seconds since 1970-01-01', "<code>unixepoch('1970-01-02')</code>", '86400']])}
{K.sql('dates', """SELECT id, order_date,
       strftime('%Y-%m', order_date) AS month,
       date(order_date, '+5 days') AS deliver_by,
       julianday('2025-07-10') - julianday(order_date) AS days_ago
FROM orders
ORDER BY order_date;""", title='Months, deadlines and day counts', notes={3: "%Y is the 4 digit year, %m the 2 digit month.", 4: "A modifier such as '+5 days' moves the date.", 5: 'Subtracting Julian day numbers gives the gap in days.'})}
<p>Follow order 109. Ordered on 2 July, month <code>2025-07</code>, delivery by 7 July, and on 10 July it is 8 days old. For the last number a trick is used that sounds old-fashioned. <code>julianday</code> numbers all the days one after another. Today&rsquo;s number minus the number then is the distance. It is as if one counted the pages of a tear-off calendar instead of worrying about months.</p>
<h3>Grouping by month</h3>
<p><code>strftime('%Y-%m', order_date)</code> cuts the date down to year and month. This small line is in nearly every report in the world. As soon as each order has its month as a label, one can count them per month, and that is what the next but one chapter is about. Why year and month? Because otherwise June 2024 and June 2025 land in the same pile. This too has already happened in more than one annual report.</p>
{table(['Task', 'SQLite', 'PostgreSQL', 'MySQL', 'SQL Server'], [
    ['Today', "<code>date('now')</code>", '<code>CURRENT_DATE</code>', '<code>CURDATE()</code>', '<code>CAST(GETDATE() AS date)</code>'],
    ['Add 7 days', "<code>date(d, '+7 days')</code>", "<code>d + INTERVAL '7 days'</code>", '<code>DATE_ADD(d, INTERVAL 7 DAY)</code>', '<code>DATEADD(day, 7, d)</code>'],
    ['Year of a date', "<code>strftime('%Y', d)</code>", '<code>EXTRACT(YEAR FROM d)</code>', '<code>YEAR(d)</code>', '<code>YEAR(d)</code>']])}
<p>The table shows that every engine has its own words here. With dates the dialects differ more than anywhere else. Do not learn them by heart. Remember that all of them can do it, and look it up when you need it.</p>
{scene('the delivery promise', "<p>An app promises delivery within 5 days. Each night a report runs <code>WHERE status &lt;&gt; 'delivered' AND date(order_date, '+5 days') &lt; date('now')</code> to list late orders, so the support team can call those customers before they complain.</p>")}
<h3>Which day is it now</h3>
<p><code>date('now')</code> gives the day in Greenwich and not the one in your kitchen. In India it is already tomorrow at half past six in the evening, Greenwich time. A shop in Pune that looks for &ldquo;orders of today&rdquo; with it gets those of yesterday until half past five in the morning. With <code>date('now', 'localtime')</code> one gets the local one. For stored times it is best to use Greenwich everywhere, and to convert only when showing them.</p>
{K.lab('l-june', 'm', 'Orders in June 2025', "Show the <code>id</code> and <code>order_date</code> of every order placed in June 2025.", "SELECT id, order_date FROM orders WHERE strftime('%Y-%m', order_date) = '2025-06';", hint="strftime('%Y-%m', order_date) gives text such as 2025-06. A BETWEEN on the dates works too.", why="Either strftime or order_date BETWEEN '2025-06-01' AND '2025-06-30' works, because ISO dates compare correctly as text.")}
<h3>Months are not all the same length</h3>
<p>What date is it one month after 31 January? There is no 31 February. Ask ten people, and some say 28 February, others 1 March, others 3 March. SQLite says <code>2025-03-03</code>. It counts the month up by one, gets the 31st of February, sees that this month has only 28 days, and moves the three that are too many into March. PostgreSQL says 28 February.</p>
<p>For a subscription that is paid &ldquo;on the same day each month&rdquo; this is not a detail. Somebody who signed up on the 31st would pay on 3 March in one system and on 28 February in the other. Such rules must be laid down by a person, and then tested with precisely these days: the 29th, 30th and 31st of January, the end of February, the change of the year.</p>
<p>A trick that always works gives you the last day of a month: go to the first, one month further, one day back. <code>date('2025-06-15', 'start of month', '+1 month', '-1 day')</code> gives <code>2025-06-30</code>. Nobody has to know how many days June has. The calendar knows it.</p>
''', kw=['date', 'datetime', 'strftime', 'julianday', 'unixepoch', 'ISO 8601', 'modifiers', 'date arithmetic'])
K.talk('dates', '''SQLite has no separate date type. It stores dates as text in the ISO form, year then month then day, or as numbers, and its date
functions understand all of them. The ISO text form has a lovely side effect, sorting the text sorts the dates correctly, because the
biggest unit comes first. The date function can move a date with modifiers such as plus five days. strftime formats a date any way you
like, for example percent Y for the year. julianday turns a date into a count of days, so subtracting two of them gives the gap. Each
engine spells these differently, so check the table for PostgreSQL, MySQL and SQL Server. Think of a calendar where every page has a number.''')

K.lesson('levels', 'From intuition to research', f'''
<h3>From the juicer to the planner</h3>
{ladder(
    '<p>Functions are little machines: put a value in, get a changed value out. CASE is a decision box.</p>',
    '<p>Scalar functions work on one row at a time and return one value. Aggregate functions such as COUNT and SUM, in the next chapters, work on many rows and return one value.</p>',
    '<p>Functions on a column inside WHERE can stop an index from being used. Many engines let you index an expression, for example <code>CREATE INDEX ON customers(lower(email))</code>, so the same expression in WHERE can use it.</p>',
    '<p>Time zones and calendars are hard: daylight saving changes, leap seconds and historical calendar reforms. Systems store times in UTC and convert only for display. PostgreSQL offers timestamp with time zone, which stores an absolute instant and shows it in the session time zone.</p>')}
{deep('Deterministic functions', "<p>A function is deterministic when the same input always gives the same output, such as upper(). random() and date('now') are not. Engines only allow deterministic functions in places such as expression indexes and generated columns, because the stored value must stay correct.</p>")}
<h3>A second example: the bird ringers on the Baltic</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On a narrow strip of sand on the Baltic, birds are caught in spring, given a ring and released again. In a small station Milda is typing up old notebooks. Each line is one bird: ring, kind, weight, date, who wrote it down.</p>
<p>After two weeks she has 6,000 rows, and she would like to know which kinds there are. <code>SELECT DISTINCT kind</code> brings back 212. In truth there are 61. She looks at them. <code>Robin</code>, <code>robin</code>, <code>Robin </code> with a blank, <code>ROBIN</code>, <code>Robin (young)</code>. Her colleague Jonas shows her <code>lower(trim(kind))</code>, and there are 74 left. With the brackets they cut off everything from <code>(</code> onwards using <code>substr</code> and <code>instr</code>. 63. The last two are spelling mistakes from 1983. Those they correct by hand.</p>
<p>Then the weights. The average of the robins is 74 grams. Jonas laughs. A robin weighs about 16 grams. In the old notebooks 999 was written if the scales were frozen. <code>NULLIF(weight, 999)</code>, and the average is 16.3.</p>
<p>Now comes the question for which they are doing all of this. Do the birds come earlier in spring than they used to? Milda needs the day of the year, and there is a sign for it, <code>strftime('%j', caught)</code>. 1 January is 001. For 1983 the first robin has the number 098, for last year 089. Nine days earlier. She does not say anything for a while.</p>
<p>&ldquo;Is that a lot?&rdquo; asks a visitor who has been looking over her shoulder. &ldquo;It is two birds,&rdquo; says Jonas. &ldquo;Wait until we have typed in the other forty years. Then I will tell you.&rdquo;</p>
<h3>A wrong belief: functions in WHERE cost nothing</h3>
<p><code>WHERE lower(name) = 'asha'</code> finds the right thing. But imagine a telephone directory sorted by names, and somebody asks you for everybody whose name backwards begins with an A. The sorting is of no use to you any more. You have to look at every single one.</p>
<p>It is similar for the database. If you put a column through a function first, an ordinary index on it is no longer of any help. With a thousand rows you do not notice. With ten million you do. Therefore it is better to write <code>order_date &gt;= '2025-06-01' AND order_date &lt; '2025-07-01'</code> than <code>strftime('%Y-%m', order_date) = '2025-06'</code>. Both find the same thing. The first leaves the column untouched. In chapter 7.1 you will see how large the difference is.</p>
<h3>What you should take with you</h3>
<ul><li>A function takes something for each row and gives something back. The table remains as it is.</li><li>Read nested functions from the inside outwards.</li><li>In SQL the first letter has the number 1.</li><li>With <code>CASE</code> the first question that fits wins. Special cases to the top, and always an <code>ELSE</code>.</li><li><code>COALESCE</code> takes the first value that is not missing. <code>NULLIF</code> makes one missing.</li><li>Calculate first, round once at the end.</li><li>Dates as <code>YYYY-MM-DD</code>. The engine knows the calendar.</li><li>In <code>WHERE</code> leave the column untouched if you can.</li></ul>
<p>Something for today: show each product with a column that says &ldquo;under 100&rdquo;, &ldquo;100 to 499&rdquo; or &ldquo;500 and more&rdquo;. Then put the first two questions the other way round and look at what becomes wrong.</p>
''', kw=['scalar function', 'aggregate function', 'expression index', 'UTC', 'time zone', 'deterministic'])
K.talk('levels', '''One last climb. For a beginner, functions are small machines and CASE is a decision box. At college level, scalar functions work on one
row and give one value, while aggregate functions, coming next, squeeze many rows into one value. At masters level, wrapping a column in
a function inside WHERE can stop an index from helping, unless you build an index on that exact expression. At research level, time is
truly hard, with time zones, daylight saving and calendar changes, so real systems store times in UTC and convert only when showing them.
Think of a railway clock in Delhi and one in London, both right, each showing its own local time.''')

K.quiz('e', "What does upper('pune') return?", ['pune', 'Pune', 'PUNE', 'NULL'], 2, 'Capitals.', 'upper turns letters into capitals.')
K.quiz('e', 'COALESCE(NULL, NULL, 5, 7) returns', ['NULL', '5', '7', '12'], 1, 'First not NULL.', 'It returns the first argument that is not NULL.')
K.quiz('e', "What does length('SQL') return?", ['2', '3', '4', 'NULL'], 1, 'Count letters.', 'Three characters.')
K.quiz('e', 'Which keyword ends a CASE expression?', ['STOP', 'END', 'DONE', 'ELSE'], 1, 'End.', 'CASE ... END.')
K.quiz('m', 'A CASE has no ELSE and no WHEN is true. It returns', ['0', 'An error', 'NULL', 'The first THEN'], 2, 'Missing ELSE.', 'Without ELSE the result is NULL.')
K.quiz('m', 'NULLIF(10, 10) returns', ['10', '0', 'NULL', '20'], 2, 'Equal means NULL.', 'NULLIF returns NULL when both arguments are equal.')
K.quiz('m', "substr('Bhubaneswar', 1, 4) returns", ['Bhub', 'hube', 'Bhu', 'swar'], 0, 'Start at 1.', 'Positions start at 1.')
K.quiz('m', 'Why do ISO dates (YYYY-MM-DD) sort correctly as text?', ['SQLite converts them', 'The biggest unit comes first', 'Dates are numbers', 'They do not'], 1, 'Year, month, day.', 'Comparing left to right compares year, then month, then day.')
K.quiz('h', "typeof('42') in SQLite is", ['integer', 'text', 'real', 'numeric'], 1, 'Quotes.', 'A quoted value is text.')
K.quiz('h', 'Which avoids a division by zero in a ratio a / b?', ['a / COALESCE(b, 0)', 'a / NULLIF(b, 0)', 'a / abs(b)', 'a / (b + 0)'], 1, 'Zero becomes NULL.', 'Dividing by NULL gives NULL instead of a failure.')
K.quiz('x', 'Why should times be stored in UTC?', ['UTC is shorter', 'It avoids time zone and daylight saving confusion', 'SQL requires it', 'Indexes need it'], 1, 'One clock.', 'A single absolute clock makes comparisons correct, local time is only for display.')

K.calc('e', "What does length('Geometry set') return? Spaces count.", str(value('', "SELECT length('Geometry set')")), 'Count every character.',
       ['Geometry has 8 letters.', 'A space is 1, set is 3.', eq('8 + 1 + 3 = 12')], check=value('', "SELECT length('Geometry set')"))
K.calc('e', 'What does round(1499 * 0.9, 1) return?', str(value('', 'SELECT round(1499 * 0.9, 1)')), 'Work out, then round.',
       ['1499 × 0.9 = 1349.1.', 'Rounding to 1 decimal keeps 1349.1.', eq('1349.1')], check=value('', 'SELECT round(1499 * 0.9, 1)'))
K.calc('m', "What does instr('asha@mail.in', '@') return?", '5', 'Position of the @.',
       ['a is 1, s is 2, h is 3, a is 4.', 'The @ is next.', eq('5')], check=value('', "SELECT instr('asha@mail.in', '@')"))
K.calc('m', "How many days lie between 2025-06-01 and 2025-07-05? Use julianday.", str(int(value('', "SELECT julianday('2025-07-05') - julianday('2025-06-01')"))), 'June has 30 days.',
       ['From 1 June to 1 July is 30 days.', 'Then 4 more days to 5 July.', eq('30 + 4 = 34 days')], check=value('', "SELECT julianday('2025-07-05') - julianday('2025-06-01')"))
K.calc('m', "What does date('2025-06-28', '+5 days') return? Type it as YYYYMMDD with no dashes.", '20250703', 'June has 30 days.',
       ['28 June + 2 days = 30 June.', '3 more days = 3 July.', eq('2025-07-03, typed 20250703')], check=int(value('', "SELECT replace(date('2025-06-28', '+5 days'), '-', '')")))
K.calc('m', 'How many products get the badge Hurry, few left (stock above 0 and below 20)?', str(value('shop', 'SELECT count(*) FROM products WHERE stock > 0 AND stock < 20')), 'Zero goes to Sold out first.',
       ['Stocks: 40, 150, 25, 0, 12, 30, 60, 8, 0, 70.', 'Above 0 and below 20: 12 and 8.', eq('2 products')], check=value('shop', 'SELECT count(*) FROM products WHERE stock > 0 AND stock < 20'))
K.calc('h', 'How many marks rows give result pass (score 50 or more)? NULL scores are not passes.', str(value('school', 'SELECT count(*) FROM marks WHERE score >= 50')), 'NULL is not 50 or more.',
       ['There are 15 marks rows.', 'One is NULL, and scores below 50: 47.', eq(f'{value("school", "SELECT count(*) FROM marks WHERE score >= 50")} passes')], check=value('school', 'SELECT count(*) FROM marks WHERE score >= 50'))
K.calc('h', "What is unixepoch('1970-01-01 01:00:00')?", '3600', 'Seconds since midnight 1 January 1970.',
       ['One hour after the start of Unix time.', '1 hour = 60 × 60 seconds.', eq('3600')], check=value('', "SELECT unixepoch('1970-01-01 01:00:00')"))

K.must('Text', 'upper, lower, length, substr (positions start at 1), trim, replace, instr and || for joining.')
K.must('CASE', 'CASE WHEN ... THEN ... ELSE ... END. The first true WHEN wins, no ELSE gives NULL.')
K.must('NULL helpers', 'COALESCE returns the first non NULL value. NULLIF(a, b) gives NULL when a = b, handy for safe division.')
K.must('Types', 'SQLite storage classes: NULL, INTEGER, REAL, TEXT, BLOB. typeof shows them, CAST converts.')
K.must('Dates', 'SQLite stores dates as ISO text, Julian day or Unix time. date, datetime, strftime, julianday, unixepoch and modifiers such as +7 days.')

T = K.topic(
    slug='sql-functions', topic='sql-functions', step=(2, 'Shaping results', 'sql-shape', 'Functions and CASE, the truth about NULL, and squeezing many rows into answers with GROUP BY.', 'Beginner'),
    title='Functions, CASE and dates', short='Functions and CASE', badge='2.1', minutes=40, added='2026-11-23',
    lead='Clean text, round numbers, label rows with CASE, give missing values a fallback, check types and work with dates the way an online shop does.',
    desc='Text functions, number functions, searched and simple CASE, IIF, COALESCE, NULLIF, CAST and typeof, SQLite storage classes, and date and time functions with modifiers across engines.',
    summary='Text and number functions, CASE, COALESCE and NULLIF, CAST and types, dates and times.',
    keywords=['functions', 'CASE', 'COALESCE', 'NULLIF', 'CAST', 'typeof', 'date', 'strftime', 'substr'],
    recap='<p>Functions reshape one value at a time, CASE chooses a label, COALESCE fills gaps, and date functions turn ISO text into deadlines and day counts.</p>')
