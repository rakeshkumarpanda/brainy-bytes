# Chapter 8.4: SQL standards and dialects: the ISO SQL standard and its versions, how SQLite, PostgreSQL, MySQL, SQL Server
# and Oracle differ (quoting, strings, booleans, dates, limits, ids, upserts, LIKE case), choosing an engine, and writing
# portable SQL.
# Sources: ISO/IEC 9075 history (SQL-86, SQL-92, SQL:1999, SQL:2003, SQL:2011, SQL:2016, SQL:2023), sqlite.org
# lang_keywords.html (identifier quoting), quirks.html, postgresql.org features.html (standard conformance), MySQL
# sql-mode.html (ANSI_QUOTES, PIPES_AS_CONCAT), learn.microsoft.com T-SQL docs, Oracle SQL Language Reference.
from cvkit import fx, fxs, ladder, scene, note, deep, table, steps, eq
from sqlkit import SKit, pk, value, grid

K = SKit()

K.lesson('standard', 'One language, one standard, many dialects', f'''
<h3>The same language from Hamburg to Vienna</h3>
<p>Somebody from Hamburg goes to a bakery in Vienna and wants a bread roll. They say the word from home, and the saleswoman smiles and says hers. After a moment they understand each other. The grammar is the same, the numbers are the same, and a newspaper from one city can be read in the other without a dictionary. Only with rolls, potatoes and tomatoes do they stumble.</p>
<p>With SQL it is the same. There is one common language, described in an international standard. And there are the manufacturers, who have each had their own words for some things since the beginning. These local forms are called dialects.</p>
<p>For you this is good news. What you learned in the past 24 chapters works nearly everywhere. Whoever changes from SQLite to PostgreSQL does not learn a new language. They learn how to order rolls there.</p>
{table(['Version', 'Notable additions'], [
    ['SQL-86 and SQL-89', 'the first standard: SELECT, INSERT, UPDATE, DELETE, basic constraints'],
    ['SQL-92', 'explicit JOIN syntax, CASE, CAST, more data types, schema changes'],
    ['SQL:1999', 'recursive CTEs (WITH RECURSIVE), triggers, roles, boolean type'],
    ['SQL:2003', 'window functions, MERGE, sequences and identity columns'],
    ['SQL:2008 and SQL:2011', 'FETCH FIRST, TRUNCATE, temporal (system versioned) tables'],
    ['SQL:2016', 'JSON functions, row pattern recognition (MATCH_RECOGNIZE)'],
    ['SQL:2023', 'property graph queries (SQL/PGQ), a JSON data type']])}
<p>Read the table like the rings of a tree. In 1992 the <code>JOIN</code> was added in the form you know. In 1999 came <code>WITH RECURSIVE</code>, in 2003 the window functions. The standard often only wrote down what one of the manufacturers had already invented. Then it took five to fifteen years until the others had it too. So if you read in an old tutorial that MySQL has no window functions, then that was true, and it has not been true since version 8.</p>
{K.sql('portable', """SELECT c.name,
       COALESCE(c.city, 'unknown') AS city,
       CASE WHEN COUNT(o.id) >= 2 THEN 'regular' ELSE 'new' END AS kind,
       CAST(COUNT(o.id) AS REAL) / 2 AS half
FROM customers c LEFT JOIN orders o ON o.customer_id = c.id
GROUP BY c.id, c.name, c.city
ORDER BY c.name;""", title='A query that runs unchanged in all five big engines', notes={2: 'COALESCE, CASE and CAST are standard.', 6: 'Listing every selected column in GROUP BY keeps strict engines happy.'})}
<p>This query runs unchanged in all five big systems. It is worth looking at why. For the missing city stands <code>COALESCE</code> and not one of the local abbreviations. In the <code>GROUP BY</code> stand all the columns that are shown without being calculated, although SQLite would not insist on it. And for the division a <code>CAST</code> says clearly that decimal places are wanted.</p>
<p>Nothing of this makes the query slower or longer worth mentioning. These are habits, like speaking clearly when somebody comes from elsewhere.</p>
{note('Each engine documents how closely it follows the standard. PostgreSQL publishes a feature by feature list, and SQLite lists its quirks on one page. When in doubt, read the engine’s own documentation.', 'tip')}
<h3>Who writes the standard</h3>
<p>A committee, and anyone who wants to read the document has to buy it. This is why hardly any programmer has ever seen it. In everyday life the documentation of your system is the authority. It is free, it is good with all five, and it often says with each command whether it belongs to the standard or is an addition of its own.</p>
''', kw=['SQL standard', 'ISO 9075', 'dialect', 'SQL-92', 'SQL:1999', 'SQL:2003', 'SQL:2016', 'SQL:2023', 'portable SQL'])
K.talk('standard', '''SQL is an international standard, numbered ISO nine zero seven five, first published in nineteen eighty six. Every engine follows its core and then adds
its own extras and spellings, which are called dialects. Each new version of the standard added features you have met in this course. Nineteen ninety two
brought the JOIN keyword and CASE, nineteen ninety nine brought recursive queries and triggers, two thousand three brought window functions and MERGE, and
twenty sixteen brought JSON. The query on this page uses only standard pieces and runs unchanged in all five big engines. Think of English spoken in
different countries, with the same grammar and a few different words.''')

K.lesson('diffs', 'Everyday differences between engines', f'''
<h3>The adapter in the suitcase</h3>
<p>Whoever travels knows it. The electricity is the same everywhere, but the socket has a different shape. It is not dangerous and not difficult. You only need to know it before you stand in the hotel room at night with an empty telephone.</p>
<p>There are perhaps ten places in SQL where the socket has a different shape. Whoever knows them is finished with moving house in one day rather than in two weeks.</p>
{pk('sqdialect')}
<p>Choose the task &ldquo;first 3 rows&rdquo; in the animation and look at the five ways of writing it. After that &ldquo;join text&rdquo; and &ldquo;today&rsquo;s date&rdquo;. The lines at the bottom show that the SQLite version is really carried out. You do not have to learn anything by heart here. It is enough to know: with this task I must look it up.</p>
{table(['Task', 'SQLite', 'PostgreSQL', 'MySQL', 'SQL Server', 'Oracle'], [
    ['Quote a name', '"order"', '"order"', '`order`', '[order]', '"ORDER"'],
    ['First 3 rows', 'LIMIT 3', 'LIMIT 3', 'LIMIT 3', 'TOP 3', 'FETCH FIRST 3 ROWS ONLY'],
    ['Join text', "a || b", "a || b", 'CONCAT(a, b)', 'a + b', "a || b"],
    ['True or false', '1 and 0', 'true and false', 'TRUE (= 1)', 'bit 1 and 0', 'BOOLEAN in 23ai, else 1 and 0'],
    ['Today', "date('now')", 'CURRENT_DATE', 'CURDATE()', 'CAST(GETDATE() AS date)', 'TRUNC(SYSDATE)'],
    ['Auto id', 'INTEGER PRIMARY KEY', 'GENERATED AS IDENTITY', 'AUTO_INCREMENT', 'IDENTITY(1,1)', 'GENERATED AS IDENTITY'],
    ['Upsert', 'ON CONFLICT', 'ON CONFLICT, MERGE', 'ON DUPLICATE KEY UPDATE', 'MERGE', 'MERGE'],
    ['LIKE and case', 'ignores case for ASCII', 'case sensitive, ILIKE ignores', 'depends on collation, often ignores', 'depends on collation', 'case sensitive']])}
<p>Three of the rows cause most of the trouble.</p>
<p>Quoting names. The standard uses double quotation marks for names and single ones for texts. MySQL uses the backtick for names, and in its normal setting it treats double quotation marks as text. So the same line means something different, and there is not even an error message.</p>
<p>Joining texts. The two vertical strokes <code>||</code> are standard. In MySQL they mean &ldquo;or&rdquo; in the normal setting. The result is then a 1 or 0 instead of a full name.</p>
<p>Dates. Each manufacturer has its own functions for &ldquo;plus one day&rdquo;, and here there is no trick with which all are satisfied. It helps to put all calculations with dates in as few places as possible.</p>
{K.sql('quote', """CREATE TABLE "order" ("group" TEXT, "select" INTEGER);
INSERT INTO "order" VALUES ('a', 1);
SELECT "group", "select" FROM "order";""", db='', title='Reserved words as names need quoting', notes={1: 'order, group and select are keywords. Double quotes are the standard way to use them as names, but it is simpler to avoid them.'})}
<p>The table here is called <code>order</code>, and <code>order</code> is a word that SQL needs itself. With quotation marks it works. But from now on you have to write them each time, and each new colleague will forget them once. It is simpler to call the table <code>orders</code>.</p>
<h3>Quiet differences</h3>
{K.sql('likecase', """SELECT name FROM products WHERE name LIKE 'pen%';
SELECT 'Pen' = 'pen' AS equal_text;""", title='A SQLite quirk: LIKE ignores case, = does not', notes={1: 'Finds Pencil box, even though the pattern starts with a small p.', 2: '0: plain comparison is case sensitive.'})}
<p>A difference that produces an error is a friendly one. You notice it and repair it. The nasty ones are those with which both systems give an answer, but not the same one.</p>
<p><code>LIKE 'pen%'</code> finds &ldquo;Pencil box&rdquo; in SQLite, although it begins with a capital letter. In PostgreSQL the same query finds nothing. The program works, the tests were run on SQLite, and on the real server the search suddenly finds less. Nobody gets an error message, only customers who do not find their product.</p>
<p>Similar cases are the sorting of <code>NULL</code>, which stands at the front in some systems and at the back in others, and whether a comparison with <code>=</code> pays attention to capital letters. MySQL and SQL Server do not in their normal setting, the three others do.</p>
{note('Moving a database between engines usually breaks on dates, booleans, auto ids and string concatenation, not on SELECT or JOIN. Test those first.', 'warn')}
<p>So when moving, test with real data and compare the results, not only whether it runs through. Run the same twenty most important queries on both systems and lay the answers next to each other. That is one afternoon, and it finds most of it.</p>
{K.lab('l-coalesce', 'e', 'The portable way to fill NULLs', 'Show every customer <code>name</code> and <code>email</code>, using the standard COALESCE to show <code>no email</code> when it is missing.',
"""SELECT name, COALESCE(email, 'no email') AS email FROM customers;""", hint="COALESCE(email, 'no email') AS email", why='COALESCE works in every engine, while IFNULL, ISNULL and NVL are each local spellings.')}
<h3>True, false and the empty text</h3>
<p>Three small things that do not stand in most comparisons and that cost beginners an afternoon each.</p>
<p>Truth values. PostgreSQL has a real type for it with <code>true</code> and <code>false</code>. SQLite stores a 1 or a 0, and MySQL does so too, even if the column is called <code>BOOLEAN</code>. If a program expects &ldquo;true&rdquo; and gets a 1, it depends on the programming language whether this goes well.</p>
<p>The empty text. In nearly all databases <code>''</code> is a text with zero letters and something different from <code>NULL</code>. In Oracle the two are the same. An empty box in a form therefore becomes a gap there, and a comparison with <code>''</code> never finds anything. Whoever comes from Oracle or goes there has to remember this one sentence.</p>
<p>Automatic numbers. Nearly every system has its own word for &ldquo;give me the next number&rdquo;. What is important when moving: carry over the old numbers along with the data, and then tell the new system from where it should go on counting. If you forget the second part, everything works at first. The first new customer then gets the number 1, and this already exists.</p>
''', kw=['dialect differences', 'identifier quoting', 'LIMIT vs TOP', 'string concatenation', 'boolean', 'ILIKE', 'collation'])
K.talk('diffs', '''The same small task is often spelled differently. SQLite and PostgreSQL quote names with double quotes, MySQL uses backticks, and SQL Server uses square
brackets. LIMIT gives the first few rows in SQLite, PostgreSQL and MySQL, while SQL Server writes TOP and the standard says FETCH FIRST. Joining text uses
two bars in most engines, but CONCAT in MySQL and a plus sign in SQL Server. In the animation, pick a task and see five spellings side by side, then the
SQLite one runs for real. One SQLite quirk stands out, LIKE ignores letter case for plain English letters, while equals does not. Think of the word for
lift in British English and elevator in American English.''')

K.lesson('choose', 'Choosing an engine', f'''
<h3>Bicycle, van or lorry</h3>
<p>Nobody asks which is the best vehicle. One asks what is to be transported and how far. The bicycle is unbeatable for the way to the baker, and for moving house it is useless. The lorry can carry everything, and with it one does not find a parking space in front of the baker&rsquo;s.</p>
{table(['Engine', 'Strengths', 'Typical home'], [
    ['SQLite', 'a single file, no server, zero setup, extremely widely deployed', 'phones, browsers, desktop apps, small sites, tests'],
    ['PostgreSQL', 'rich features, strict standards, extensions (PostGIS, pgvector), open source', 'web apps, analytics, geospatial'],
    ['MySQL and MariaDB', 'simple to run, fast reads, huge hosting support', 'web apps, content management systems'],
    ['SQL Server', 'deep Windows and .NET integration, strong tools', 'enterprise apps, reporting'],
    ['Oracle', 'very large enterprise workloads, many advanced features', 'banks, telecom, large enterprises'],
    ['DuckDB', 'in process analytics on files such as CSV and Parquet', 'data science notebooks, local analytics']])}
<p>SQLite is the bicycle, and that is a compliment. It is one single file and does not need any administrator. It is in practically every smartphone and every browser. If one program on one device stores its data, there is hardly anything better.</p>
<p>PostgreSQL and MySQL are the vans. They run as a separate program, many people can write at the same time, and there are accounts with rights. Most websites in the world run on one of the two.</p>
<p>SQL Server and Oracle are lorries with a driver and a service contract. You meet them in banks, authorities and large companies. They can do a great deal and cost accordingly.</p>
{steps('Questions that decide', [
    'Is there one user on one device, or many users over a network. One device points to SQLite.',
    'How much data, and is it mostly small transactions or big reports. Reports point to a column store.',
    'Which features are needed: JSON, full text search, geospatial, vectors.',
    'What does the team already know, and what can it run and back up reliably.'])}
<p>The fourth question in this list carries more weight than people like to admit. A system that three colleagues know really well is better than one that is ten per cent faster and which nobody can repair at three in the morning.</p>
{K.sql('version', """SELECT sqlite_version() AS engine_version;""", db='', title='Which engine is this page running', notes={1: 'Every query on this site runs on SQLite compiled to WebAssembly, inside your browser.'})}
<p>You can always ask the database for its name and version. This is the first thing one does when something does not work as described in the documentation. The function may simply be younger than the server on which you are running it. With PostgreSQL and MySQL you write <code>SELECT version()</code>.</p>
{scene('one app, three databases', '<p>A food delivery startup keeps orders and payments in PostgreSQL, caches menus in Redis, and copies everything nightly into BigQuery for reports. Each phone app also keeps a small SQLite database for offline use. Using the right engine for each job is normal in real systems.</p>')}
<p>Notice that no decision for all time was made here. Each task got what suits it. And the main thing remained boring: the orders lie in one ordinary relational database. Only where there was a reason did something else come in.</p>
<h3>If you really do not know</h3>
<p>Then take PostgreSQL. It is free, it follows the standard more closely than most, and there is an extension for nearly everything that comes later, from maps to vectors for AI. If you ever outgrow it, you will know exactly why, and then the choice will be easy. For something that runs on one single device take SQLite.</p>
''', kw=['SQLite', 'PostgreSQL', 'MySQL', 'MariaDB', 'SQL Server', 'Oracle', 'DuckDB', 'choose a database'])
K.talk('choose', '''There is no best database, only the best fit for a job. SQLite is a single file with no server, perfect inside phones, browsers and desktop apps.
PostgreSQL is rich in features and extensions, and strict about the standard. MySQL and MariaDB are simple to run and supported by almost every web host.
SQL Server fits companies built on Microsoft tools, Oracle serves very large enterprises, and DuckDB runs fast analytics on files right inside a notebook.
Choose by asking how many users there are, how much data, which features you need, and what your team can run and back up safely. Real systems often use
several engines at once. Think of choosing a bicycle, a car or a lorry depending on the load.''')

K.lesson('portable', 'Writing SQL that travels', f'''
<h3>Writing letters that everybody can read</h3>
<p>When you write to someone who speaks a different dialect, you leave out the local words. You do not have to give up your own voice for this. You just say &ldquo;potatoes&rdquo; and not the word that is only known in your valley.</p>
{table(['Prefer', 'Instead of'], [
    ['COALESCE(x, d)', 'IFNULL, ISNULL, NVL'],
    ['CASE WHEN ... END', 'IIF, IF(), DECODE'],
    ['CAST(x AS INTEGER)', 'implicit conversions and engine specific functions'],
    ['explicit JOIN ... ON', 'commas in FROM with join conditions in WHERE'],
    ['ISO dates as text: \'2025-07-15\'', 'local formats such as 15/07/25'],
    ['every non aggregated column in GROUP BY', 'relying on MySQL or SQLite letting you skip them'],
    ['names without spaces or keywords', 'quoted names that each engine quotes differently']])}
<p>The left column is not worse than the right one. It is only longer now and then. <code>COALESCE</code> can even do more than <code>IFNULL</code>, since it accepts as many values as you like. <code>CASE</code> is easier to read than nested <code>IIF</code>. If you get used to the left column from the beginning, you need not change your habits later.</p>
<h3>What your kind clerk lets through</h3>
{K.sql('groupby', """SELECT category, name, MAX(price)
FROM products GROUP BY category;""", title='A query SQLite accepts but strict engines refuse', notes={1: 'name is neither grouped nor aggregated. SQLite returns the name from the row holding the MAX, PostgreSQL and SQL Server report an error.'})}
<p>In this query <code>name</code> stands in the <code>SELECT</code> but not in the <code>GROUP BY</code>. For each category there are two or three names, and only one row is to come out. Which name is it to be?</p>
<p>SQLite has a special rule for this: if there is one single <code>MAX</code> or <code>MIN</code> in the query, it takes the name from the row with the largest or smallest value. That is practical, and it is what one wants here. PostgreSQL says: I do not know which one you mean, and refuses. SQL Server does the same.</p>
<p>If you write <code>AVG</code> in place of <code>MAX</code>, SQLite gives you a name as well, but now it is any one of the group. There is no error message. This is a real reason to write the strict version even in SQLite. You can practise it in the exercise at the end of the lesson.</p>
{K.sql('cast', """SELECT '10' + 5 AS sqlite_adds, CAST('10' AS INTEGER) + 5 AS portable,
       10 / 4 AS integer_division, 10 / 4.0 AS real_division;""", db='', title='Conversions and division behave differently', notes={1: 'SQLite quietly turns text into a number. Write CAST so the intent is clear everywhere.', 2: 'Integer division gives 2 in SQLite, PostgreSQL and SQL Server, but 2.5000 in MySQL.'})}
<p>Ten divided by four makes 2 here, because both are whole numbers. In MySQL the same query gives 2.5. Imagine that you are calculating a discount with it. <code>10 / 4.0</code> or a <code>CAST</code> gives the same everywhere.</p>
<p>And <code>'10' + 5</code> works in SQLite and MySQL. PostgreSQL happens to accept it too, because it looks at the unadorned text and turns it into a number. But as soon as the value comes from a text column, it refuses. With <code>CAST</code> you say what you mean, and then nobody has to guess.</p>
<h3>How far one should go</h3>
<p>Do not take it too far either. Whoever only uses what works in all five systems gives up the best features of their own. If you know that your project will stay with PostgreSQL, then use its strengths and be glad of them. Most projects never change their database.</p>
<p>A good middle way is this. Write everyday things in such a way that they work everywhere, since it does not cost anything. Use the specialities where they are worth it, and collect them in one place. If you do move one day, you know which twenty lines you have to touch.</p>
{K.lab('l-case', 'm', 'CASE instead of IIF', 'Show every product <code>name</code> and <code>level</code>: <code>high</code> when price is at least 1000, otherwise <code>normal</code>, using standard CASE.',
"""SELECT name, CASE WHEN price >= 1000 THEN 'high' ELSE 'normal' END AS level FROM products;""", hint="CASE WHEN price >= 1000 THEN 'high' ELSE 'normal' END", why='CASE is standard SQL and works in every engine.')}
{K.lab('l-strict', 'h', 'A GROUP BY strict engines accept', 'Show each <code>category</code> and the <code>name</code> of its most expensive product, written so that PostgreSQL would accept it (no ungrouped columns).',
"""SELECT p.category, p.name FROM products p JOIN (SELECT category, MAX(price) AS mx FROM products GROUP BY category) m ON m.category = p.category AND m.mx = p.price;""", hint='Find MAX(price) per category in a derived table, then join back to products.', why='Every selected column is either grouped inside the subquery or comes from a real row through the join.')}
{K.lab('l-cast', 'm', 'Sum numbers stored as text', 'A table <code>raw (amount TEXT)</code> holds <code>\'10\'</code>, <code>\'25\'</code> and <code>\'5\'</code>. Return <code>total</code>, their sum, using CAST.',
"""SELECT SUM(CAST(amount AS INTEGER)) AS total FROM raw;""", db='', setup="CREATE TABLE raw (amount TEXT); INSERT INTO raw VALUES ('10'), ('25'), ('5');", hint='SUM(CAST(amount AS INTEGER))', why='CAST makes the conversion explicit, so every engine gives 40.')}
<h3>Letting a program do the translating</h3>
<p>You do not have to do everything by hand. Many programming languages have libraries that write the SQL for you. You say &ldquo;the first ten, sorted by date&rdquo;, and the library writes <code>LIMIT</code> for one database and <code>TOP</code> for the other. There are also tools that translate finished SQL from one dialect into another, such as the open source library <code>sqlglot</code>. And today people like to ask an AI.</p>
<p>All three help a lot with the sockets. None of them relieves you of checking. A tool can turn <code>IFNULL</code> into <code>COALESCE</code>. It cannot know that your old system found &ldquo;kovács&rdquo; and &ldquo;Kovács&rdquo; and that your customers rely on this. For this you need the comparison of the answers from this chapter.</p>
<p>And even if a library writes the SQL, you should be able to read it. On the day on which the page becomes slow, you will look at the query that it has produced, and then you will be glad about every chapter in this course.</p>
''', kw=['portable SQL', 'CAST', 'COALESCE', 'CASE', 'GROUP BY strict', 'integer division', 'ISO date'])
K.talk('portable', '''If your SQL may run on more than one engine, a few habits help. Use COALESCE instead of local names such as IFNULL or NVL, CASE instead of IIF, and
CAST instead of hidden conversions. Write joins with JOIN and ON, keep dates in the ISO year month day form, and list every non aggregated column in GROUP
BY, because SQLite and older MySQL let you skip them while PostgreSQL refuses. Watch division too, ten divided by four gives two in most engines but two
point five in MySQL. Think of writing a letter in plain words so readers from any region understand it.''')

K.lesson('levels', 'From intuition to research', f'''
<h3>From the bread roll to the ISO committee</h3>
{ladder(
    '<p>SQL is one language with local accents. The core you learned works everywhere, and small things such as dates and quoting differ.</p>',
    '<p>Know the standard versions and the common differences, prefer standard functions, and test on the engine you deploy to.</p>',
    '<p>Dialect gaps are handled by ORMs, query builders and transpilers such as SQLGlot, which parse one dialect and print another. Conformance is measured feature by feature against ISO/IEC 9075 parts, such as Foundation (part 2) and SQL/JSON.</p>',
    '<p>Research looks at automatically translating and verifying SQL across engines, at formal semantics of SQL (proving two queries always return the same rows), and at natural language to SQL with large language models, measured on benchmarks such as Spider and BIRD.</p>')}
{deep('Why SQL has lasted', '<p>SQL started as SEQUEL at IBM in 1974 (Chamberlin and Boyce), built on Codd’s relational model. Many languages tried to replace it, yet it remains the common language of data, because it describes what to find and leaves the how to the engine, so each new engine can be faster without changing your queries.</p>')}
<h3>A second example: the travel agency in Győr</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Zsófia works for a travel agency in Győr. The booking program has been running on MySQL for nine years. Now the agency is being taken over by a larger one, and there everything runs on PostgreSQL. The move is planned for one weekend.</p>
<p>She begins three weeks before and makes a list. In the program there are 340 places with SQL. She does not read them all. She searches for the ten sockets. Backticks: 212 places, that can be done by search and replace. <code>IFNULL</code>: 41, becomes <code>COALESCE</code>. <code>CONCAT</code> works in both. Functions for dates: 38, and they have to be looked at one by one.</p>
<p>After that she loads a copy of the data into PostgreSQL and lets both systems answer the same thirty questions. Twenty four answers agree. Six do not.</p>
<p>With two of them the order is different, because <code>NULL</code> is sorted to the other end. With one a query with <code>GROUP BY</code> breaks off, because an old setting in MySQL had allowed it to be imprecise. For nine years it had shown some telephone number for each family, and nobody knew by what rule.</p>
<p>With the fifth fewer customers are found. MySQL had not distinguished between &ldquo;kovács&rdquo; and &ldquo;Kovács&rdquo;. And the sixth is the strangest. In MySQL there are eleven bookings with the date 0000-00-00. This day does not exist, and PostgreSQL does not accept it. Zsófia calls the branches and finds out that this was used for &ldquo;date not yet known&rdquo;. It becomes <code>NULL</code>, as it should have been from the beginning.</p>
<p>Her colleague Bence asks on the Friday whether she is nervous. She shows him the thirty questions with thirty ticks. At one o&rsquo;clock on Saturday night they are finished, and on Monday nobody in the shop notices anything. She regards this as the highest praise there is for a move.</p>
<h3>A wrong belief: &ldquo;I have to learn each database anew&rdquo;</h3>
<p>Whoever looks at job advertisements sees &ldquo;MySQL experience&rdquo;, &ldquo;Oracle knowledge&rdquo;, &ldquo;T-SQL&rdquo; and thinks these are four professions. They are not. Whoever has understood joins, grouping, windows and transactions has understood them for all of them. What is new takes a few days and an open browser window with the documentation.</p>
<p>In an interview you can say this calmly: "I have worked with SQLite and know where the differences to PostgreSQL lie, for example with dates, with <code>LIKE</code> and with <code>GROUP BY</code>." This sentence shows more than a list of names. It shows that you know where one stumbles.</p>
<h3>What you should take with you</h3>
<ul><li>SQL is one language with accents. The basis is the same everywhere.</li><li>The differences are nearly always in the same ten places: names, texts, dates, truth values, automatic numbers, the first N rows.</li><li>The dangerous differences are those without an error message.</li><li>One device: SQLite. Many users and no other reason: PostgreSQL.</li><li>Write everyday things according to the standard. Use specialities on purpose and collected in one place.</li><li>When moving, compare answers and not only error messages.</li></ul>
<p>Something for today: open the documentation of a database that you have never used and look for how one takes the first five rows and how one adds a day to a date. Stop the time. It will be under three minutes, and this is how long learning a new dialect takes for each socket.</p>
''', kw=['SQLGlot', 'transpiler', 'ISO conformance', 'SQL semantics', 'text to SQL', 'SEQUEL', 'Chamberlin Boyce'])
K.talk('levels', '''Here is the last ladder of this step. For a beginner, SQL is one language with local accents. At college level, know the standard versions and the common
differences, and test on the engine you will really use. At masters level, tools such as SQLGlot translate queries between dialects. At research level,
people prove when two queries always give the same rows, and build systems that turn plain questions into SQL. SQL began as SEQUEL at IBM in nineteen
seventy four, and it has lasted because it says what you want and lets each engine find the fastest way. Think of a recipe that any kitchen can cook.''')

K.quiz('e', 'The SQL standard is published by', ['Google', 'ISO and IEC', 'Microsoft only', 'Oracle only'], 1, 'International.', 'ISO/IEC 9075.')
K.quiz('e', 'A dialect is', ['A bug', 'An engine’s own version of SQL', 'A table', 'A backup format'], 1, 'Local version.', 'Standard core plus local extras.')
K.quiz('e', 'SQL Server writes the first 3 rows as', ['LIMIT 3', 'TOP 3', 'FIRST 3', 'ROWNUM 3'], 1, 'Top.', 'SELECT TOP 3 ...')
K.quiz('e', 'Which function works in every big engine?', ['IFNULL', 'NVL', 'COALESCE', 'ISNULL'], 2, 'Standard.', 'COALESCE is standard SQL.')
K.quiz('m', 'MySQL quotes a column name with', ['Double quotes by default', 'Backticks', 'Square brackets', 'Braces'], 1, 'Backtick.', 'Unless ANSI_QUOTES mode is on.')
K.quiz('m', 'Window functions entered the standard in', ['SQL-92', 'SQL:1999', 'SQL:2003', 'SQL:2016'], 2, '2003.', 'SQL:2003.')
K.quiz('m', 'In SQLite, \'Pen\' LIKE \'pen\' is', ['False', 'True', 'An error', 'NULL'], 1, 'Case insensitive for ASCII.', 'LIKE ignores ASCII case by default.')
K.quiz('m', 'PostgreSQL’s case insensitive LIKE is', ['ILIKE', 'NLIKE', 'LIKE CASE', 'SIMILAR'], 0, 'I for insensitive.', 'ILIKE.')
K.quiz('m', 'SELECT 10 / 4 in MySQL gives', ['2', '2.5000', 'An error', '3'], 1, 'Decimal division.', 'MySQL / always returns a decimal.')
K.quiz('h', 'SELECT category, name, MAX(price) ... GROUP BY category is refused by', ['SQLite', 'PostgreSQL', 'Neither', 'Both'], 1, 'Strict grouping.', 'PostgreSQL requires name to be grouped or aggregated.')
K.quiz('x', 'Which standard added property graph queries to SQL?', ['SQL:2011', 'SQL:2016', 'SQL:2023', 'SQL-92'], 2, 'Newest.', 'SQL:2023 part 16, SQL/PGQ.')

K.calc('e', 'How many years passed between SQL-86 and SQL:2023?', '37', 'Subtract.',
       ['The first standard was 1986.', 'The latest here is 2023.', eq('2023 − 1986 = 37 years')], check=37)
K.calc('e', 'What does SQLite return for 10 / 4?', str(value('', 'SELECT 10 / 4')), 'Integer division.',
       ['Both numbers are integers.', 'The fraction is dropped.', eq('10 / 4 = 2')], check=value('', 'SELECT 10 / 4'))
K.calc('m', 'And for 10 / 4.0?', str(value('', 'SELECT 10 / 4.0')), 'One real operand.',
       ['4.0 is a real number.', 'So the division keeps the fraction.', eq('2.5')], check=value('', 'SELECT 10 / 4.0'))
K.calc('m', "What does SQLite return for '10' + 5?", str(value('', "SELECT '10' + 5")), 'Text becomes a number.',
       ["SQLite converts '10' to 10.", 'Then adds.', eq('10 + 5 = 15')], check=value('', "SELECT '10' + 5"))
nl = value('shop', "SELECT count(*) FROM products WHERE name LIKE 'pen%'")
K.calc('m', "How many products does WHERE name LIKE 'pen%' find in SQLite?", str(nl), 'Case is ignored.',
       ['Pencil box starts with Pen.', 'LIKE ignores ASCII case in SQLite.', eq(f'{nl} product')], check=nl)
K.calc('m', 'In PostgreSQL, the same LIKE \'pen%\' would find how many?', '0', 'Case sensitive.',
       ['PostgreSQL LIKE is case sensitive.', 'No name starts with a small p.', eq('0, use ILIKE to get 1')], check=0)
K.calc('h', 'In the portable query, how many customers are labelled regular (2 or more orders)?', str(value('shop', 'SELECT count(*) FROM (SELECT customer_id FROM orders GROUP BY customer_id HAVING COUNT(*) >= 2)')), 'Count customers with 2+ orders.',
       ['Asha has 3 orders, Ravi 2, Meera 2, Sara 2.', 'Nisha has 1.', eq(f"{value('shop', 'SELECT count(*) FROM (SELECT customer_id FROM orders GROUP BY customer_id HAVING COUNT(*) >= 2)')} customers")], check=value('shop', 'SELECT count(*) FROM (SELECT customer_id FROM orders GROUP BY customer_id HAVING COUNT(*) >= 2)'))
K.calc('h', 'In the raw table, what is SUM(CAST(amount AS INTEGER)) for \'10\', \'25\', \'5\'?', '40', 'Add.',
       ['CAST turns each text into a number.', '10 + 25 + 5.', eq('40')], check=value('', 'SELECT SUM(CAST(amount AS INTEGER)) FROM raw', setup="CREATE TABLE raw (amount TEXT); INSERT INTO raw VALUES ('10'), ('25'), ('5');"))

K.must('Standard', 'ISO/IEC 9075. Key versions: SQL-92 joins and CASE, 1999 recursion and triggers, 2003 window functions, 2016 JSON, 2023 graphs.')
K.must('Differences', 'Quoting, LIMIT or TOP, text joining, booleans, dates, auto ids, upserts and LIKE case differ between engines.')
K.must('Choosing', 'SQLite for one device, PostgreSQL or MySQL for web apps, SQL Server and Oracle in enterprises, column stores for analytics.')
K.must('Portable habits', 'COALESCE, CASE, CAST, explicit JOIN, ISO dates, full GROUP BY lists, plain names.')
K.must('Test where you deploy', 'Run your SQL on the engine you will use. Dates, division and conversions differ most.')

T = K.topic(
    slug='sql-dialects', topic='sql-dialects', step=(8, 'Professional SQL', 'sql-pro', 'Logic inside the database, security, scaling to many machines, and the differences between engines.', 'Advanced'),
    title='SQL standards and dialects', short='Standards and dialects', badge='8.4', minutes=30, added='2026-11-23',
    lead='See how the ISO SQL standard grew, how SQLite, PostgreSQL, MySQL, SQL Server and Oracle differ in everyday tasks, how to choose an engine, and how to write SQL that travels.',
    desc='ISO/IEC 9075 and its versions, quoting, LIMIT, TOP and FETCH FIRST, string concatenation, booleans, dates, identity columns, upserts, LIKE and case, choosing between SQLite, PostgreSQL, MySQL, SQL Server, Oracle and DuckDB, portable SQL habits, SQLGlot.',
    summary='The SQL standard, dialect differences, choosing an engine and portable SQL.',
    keywords=['SQL standard', 'dialect', 'PostgreSQL', 'MySQL', 'SQL Server', 'Oracle', 'portable SQL'],
    recap='<p>One standard, many accents: learn the core, know the common differences, and test on the engine you deploy.</p>')
