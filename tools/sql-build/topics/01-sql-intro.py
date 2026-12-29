# Chapter 1.1: data, databases, the relational model, what SQL is, database engines and how a query travels.
# Sources: E. F. Codd, "A Relational Model of Data for Large Shared Data Banks", CACM 13(6), June 1970.
# D. Chamberlin and R. Boyce, "SEQUEL: A Structured English Query Language", 1974. ISO/IEC 9075 (SQL:2023).
# sqlite.org (most widely deployed database engine, serverless, in every phone), see tools/sql-build/SOURCES.md.
from cvkit import fx, fxs, ladder, scene, note, deep, table, steps, eq
from sqlkit import SKit, pk, value, grid

K = SKit()

K.lesson('data', 'Data is everywhere, and it needs a home', f'''
<h3>The kitchen drawer full of receipts</h3>
<p>Almost every household has a drawer into which everything goes: receipts, guarantee cards, the plumber&rsquo;s telephone number, the vaccination card of a cat that is no longer alive. For years it works well. Then the washing machine breaks down, and somebody asks when it was bought. Now the whole drawer is tipped out onto the table.</p>
<p>The papers were all there. What was missing was order. Nobody could ask the drawer a question.</p>
<p>Data are small facts of exactly this kind. Who ordered something. What it was. When. What it cost. Every app writes down thousands of them each day. Storing them is easy. The difficult thing is finding the right one among millions, in a hundredth of a second, while a thousand other people are putting something in at the same time.</p>
<p>A database is an organised store for facts. The program that looks after it is called a database management system, DBMS for short. You could say that the database is the archive and the DBMS is the archivist. Nobody walks between the shelves themselves. Everybody goes to the counter, and the archivist fetches, files and makes sure that nobody puts anything in the wrong place.</p>
{table(['What you need', 'Notebook or spreadsheet', 'Database'], [
    ['Many people changing data at the same time', 'Copies clash, last save wins', 'Built in, each change is safe'],
    ['Rules such as "price must be above zero"', 'Easy to break by accident', 'The database refuses bad data'],
    ['Millions of rows', 'Slow or crashes', 'Indexes find one row in a blink'],
    ['A power cut in the middle of a change', 'File may be half written', 'Changes are all or nothing'],
    ['Asking questions of the data', 'Formulas and filters by hand', 'One SQL query']])}
<h3>Why a spreadsheet stops being enough</h3>
<p>Go through the table with a club in mind. In the first year Rosa keeps the members in a spreadsheet, and it is perfect. In the third year four people have a copy, each a slightly different one. Somebody has written &ldquo;Yes&rdquo; in the column for the fee, somebody else &ldquo;paid&rdquo;, a third person a date. Somebody has sorted one column without the others, and since then all the telephone numbers belong to the wrong people.</p>
<p>None of these people was careless. The spreadsheet simply had nobody at the counter who would have said &ldquo;stop, there must be a date here&rdquo;.</p>
{pk('sqanatomy')}
<p>Start with the table <code>customers</code> and go through it step by step. The animation points at the headings, at a column, at a row, and at a single cell where the two cross. Then switch to <code>products</code> and say yourself what each row stands for before the animation tells you.</p>
{note('A database is not one file or one table. It is the whole collection of tables plus the rules that tie them together, kept by a DBMS.', 'tip')}
<h3>Three words that people mix up</h3>
<ul><li>The database is everything together: all the tables and all the rules.</li><li>A table is one list in it, for one kind of thing: customers, products, orders.</li><li>The DBMS is the program, such as PostgreSQL or SQLite.</li></ul>
<p>In everyday speech people say &ldquo;we have a Postgres database&rdquo; and mean all three at once. That is all right as long as one knows it. In an exam it is worth keeping them apart.</p>
<h3>What a database does all day long</h3>
<p>When you hear the word database, you may think of a big cupboard in which things lie. This is only half of it. A database is more like a cupboard with a very conscientious archivist standing in front of it.</p>
<p>You never reach into the cupboard yourself. You hand the archivist a slip of paper with a question. She looks for the right folders, checks whether you are allowed to see them, puts together the answer and hands you a copy. If you want to file something, she checks whether it is filled in properly, and sends you back if the date is missing. If two people come at the same time, she makes sure that they do not write over each other. And in the evening she makes sure that nothing is lost even if the light goes out.</p>
<p>The archivist has a proper name, database management system. SQLite, PostgreSQL and MySQL are such archivists. The cupboard is the file on the disk. In everyday life everybody just says &ldquo;database&rdquo; and means both. If you keep the two apart in your mind, many later chapters become easier: indexes are about how she finds things, transactions about what she does when it gets busy, rights about whom she serves.</p>
''', kw=['data', 'database', 'DBMS', 'spreadsheet vs database', 'table', 'row', 'column'])
K.talk('data', '''Look around you and you will find data almost everywhere. A food order, a bus ticket, a hospital visit and a school mark all
become a few small facts saved by a computer. A notebook is fine for ten facts, and a spreadsheet is fine for a few thousand. But a train
booking site handles millions of seats while thousands of people press Book at the same second, and it must never sell one seat twice.
That is the job of a database, looked after by a program called a database management system. It keeps the data safe, checks the rules,
and answers questions quickly. Think of a database as a very careful librarian who never loses a page.''')

K.lesson('relational', 'Tables, rows, columns and keys', f'''
<h3>The register in the school secretary&rsquo;s office</h3>
<p>In a school office lies a register. Each pupil has one line. Each column has a heading: number, name, class, town. If you want to know something about a pupil, you look for the line and then go across to the column. Even a child can do this without having it explained.</p>
<p>In 1970 Edgar F. Codd, who worked at IBM, had the idea that this is sufficient for everything. Until then one had to know how the data lay on the disk in order to get at them. If somebody rearranged the disk, all the programs broke. Codd said: put everything into simple tables, and let people say what they want to know. Where it lies is the machine&rsquo;s concern.</p>
<p>This is called the relational model. More than fifty years later nearly every bank, every airline and every shop works in this way.</p>
{table(['Everyday word', 'Database word', "Codd’s maths word", 'Example in the shop'], [
    ['Table', 'table', 'relation', 'customers'],
    ['Line or record', 'row', 'tuple', 'Asha from Pune'],
    ['Heading', 'column', 'attribute', 'city'],
    ['Allowed values', 'data type', 'domain', 'whole numbers for stock'],
    ['Name tag', 'primary key', 'key', 'id 1 means Asha and nobody else']])}
<p>The three columns with words say the same thing three times: how people speak at home, how programmers speak, and how Codd wrote as a mathematician. You will meet all three. &ldquo;Tuple&rdquo; in a lecture is simply a row.</p>
<p>Here is the table that will accompany you through the whole subject. The shop is called Bytes Bazaar. It is small enough for you to be able to check every answer by hand, and that is intentional.</p>
{grid('shop', 'SELECT * FROM customers', 'customers (Bytes Bazaar)')}
{steps('Read the table like a database does', [
    'The table has a name, customers. Names let SQL find it.',
    'There are 5 columns: id, name, city, email and joined.',
    'Each row is one customer. Row order has no meaning in the relational model, so SQL never promises an order unless you ask for one.',
    'id is the primary key. It is unique and never empty, so it picks out exactly one row.',
    eq('Kabir has no email. The cell holds NULL, which means unknown or missing')])}
<h3>The number that nobody shares</h3>
<p>Look at the column <code>id</code>. It looks superfluous, because every customer already has a name. But as soon as a second Asha registers, &ldquo;send the parcel to Asha&rdquo; no longer works. Hospitals learned this long ago. There every patient gets a wristband with a number, and before every injection somebody looks at the wristband and not at the face.</p>
<p>This number is the primary key. It has to be unique, and it must never be missing. It should also never change. A telephone number would be unique, but people change it. This is why one usually takes a number which has no other meaning at all.</p>
{note('A primary key must be unique and must never be missing. Names are bad keys because two customers can both be called Asha.', 'warn')}
<h3>The empty cell is an answer too</h3>
<p>Kabir has no email. In the cell stands <code>NULL</code>. This does not mean &ldquo;he has none&rdquo;, and it does not mean an empty text either. It means we do not know. Perhaps he did not want to say, perhaps somebody forgot to ask.</p>
<p>The difference sounds pedantic. But imagine a hospital form with the question &ldquo;allergies&rdquo;. An empty field and the word &ldquo;none&rdquo; are two very different answers, and one of them can be dangerous. Chapter 2.2 is about nothing else.</p>
<h3>What does not belong in a table</h3>
<p>A table is good at things that are all of the same kind. Each customer has a name, a town, a date. If you have a thousand of the same kind, a table is unbeatable.</p>
<p>Some things do not fit well. A film does not belong in it, nor does a photograph. One puts them in a folder and notes in the table where they are. A long text can be stored, but looking for the meaning in it is a different matter. And if every object has completely different properties, one with a voltage, the next with a shoe size, the third with an alcohol content, the table has many empty boxes. For this there is a solution in chapter 6.3 with JSON.</p>
<p>It is good to know this at the beginning, because beginners sometimes try to put everything into the database. Think of the cupboard again. In it are folders with forms. The piano stands next to it.</p>
''', kw=['relational model', 'Codd', '1970', 'relation', 'tuple', 'attribute', 'primary key', 'NULL'])
K.talk('relational', '''In 1970 a researcher at IBM called Edgar Codd wrote a paper that changed computing. He said that all data can live in simple
tables, and that people should ask for what they want without worrying how the computer stores it. A table has a name, columns
across the top, and rows going down. Each row is one thing, such as one customer. Each column is one kind of fact, such as the city.
One special column, the primary key, gives every row its own number so it can never be mixed up with another row. A missing
value is written as NULL. Think of a table as a class register where every child has a roll number nobody else shares.''')

K.lesson('sql-lang', 'What SQL is and your first query', f'''
<h3>Ordering in a restaurant</h3>
<p>You sit down and say: &ldquo;One mushroom soup, please.&rdquo; You do not say: &ldquo;Go into the kitchen, open the second fridge from the left, take out 200 grams of mushrooms and cut them.&rdquo; You name the result. How it comes about is decided by the kitchen. Perhaps there is a pot already on the stove. Perhaps the cook has found a faster way since last week. You do not have to know any of this.</p>
<p>SQL works in the same way. You say what you would like to have, and the database works out the way. This is called declarative. In most other programming languages you describe the way: open the file, go through line by line, compare, remember. In SQL you write one sentence.</p>
<p>The language was created at IBM in 1974. Donald Chamberlin and Raymond Boyce called it SEQUEL, and later it became SQL. Since 1986 there has been an American standard and since 1987 an international one. The current edition is SQL:2023. Hardly any other language in computing has stayed so useful for so long.</p>
{K.sql('first', """SELECT name, city
FROM customers;""", title='Your first query: names and cities of all customers', notes={1: 'SELECT lists the columns you want back, separated by commas.', 2: 'FROM names the table to read. The semicolon ends the statement.'})}
<p>Read the query aloud: &ldquo;Give me the name and the town from the customers.&rdquo; It is almost ordinary English. In the result there are eight rows, just as many as there are customers, but only two columns. Arjun&rsquo;s town is NULL, because nobody knows it.</p>
<p>Change something. Swap the two columns and press Run. Write <code>nam</code> instead of <code>name</code> and read the message. It tells you precisely which word it did not understand. Whoever makes mistakes on purpose at the beginning is not frightened later on.</p>
{fxs(
    fx('The smallest query', '<code>SELECT column, column FROM table;</code>', 'SELECT says which columns, FROM says which table. Keywords are not case sensitive, so select works too, but capitals make queries easier to read.', key=True),
    fx('Every column', '<code>SELECT * FROM table;</code>', 'The star means all columns. Handy for a quick look, but real programs should name the columns they need.'))}
<h3>Five families in one language</h3>
{table(['Family', 'Stands for', 'Commands', 'Used to'], [
    ['DQL', 'Data Query Language', '<code>SELECT</code>', 'ask questions and read data'],
    ['DML', 'Data Manipulation Language', '<code>INSERT</code>, <code>UPDATE</code>, <code>DELETE</code>', 'add, change and remove rows'],
    ['DDL', 'Data Definition Language', '<code>CREATE</code>, <code>ALTER</code>, <code>DROP</code>', 'build and change tables'],
    ['DCL', 'Data Control Language', '<code>GRANT</code>, <code>REVOKE</code>', 'give and take away permissions'],
    ['TCL', 'Transaction Control Language', '<code>BEGIN</code>, <code>COMMIT</code>, <code>ROLLBACK</code>', 'group changes so they happen all or nothing']])}
<p>You do not need to learn the five abbreviations by heart today. Remember the picture of a library. Reading and asking is what visitors do. Putting in new books and taking out old ones is what the staff do. Building shelves is done by the joiner. Deciding who gets a key is done by the management. And &ldquo;all of this together or not at all&rdquo; is what you need when an entire shelf is moved. In the first ten chapters you will be a visitor. After that you will take on the other jobs one after another.</p>
<p>Now it is your turn. Write the two queries yourself and do not copy them. The fingers learn too.</p>
{K.lab('l-products', 'e', 'Look at every product', 'Show <b>every column</b> of the <code>products</code> table.', 'SELECT * FROM products;', hint='The star means every column.', why='SELECT * returns every column, and with no WHERE clause every row comes back too.')}
{K.lab('l-names', 'e', 'Just the names and prices', 'Show only the <code>name</code> and <code>price</code> of every product, in that column order.', 'SELECT name, price FROM products;', hint='List two columns after SELECT with a comma between them.', why='The result has the columns in the order you list them after SELECT.')}
''', kw=['SQL', 'SEQUEL', 'Chamberlin', 'Boyce', 'declarative', 'SELECT', 'FROM', 'DDL', 'DML', 'DCL', 'TCL', 'SQL:2023'])
K.talk('sql-lang', '''SQL means Structured Query Language, and it was born at IBM in 1974 when Donald Chamberlin and Raymond Boyce designed a language
called SEQUEL to talk to tables. The name was later shortened to SQL. It became an American standard in 1986 and a world ISO standard in 1987,
and the latest edition is SQL 2023. The most important thing about SQL is that it is declarative. You say what you want, not how to
get it. Your first query uses two words: SELECT lists the columns, and FROM names the table. Press Run on the block and the real
SQLite answers you. Think of SQL as ordering at a restaurant: you name the dish, and the kitchen decides how to cook it.''')

K.lesson('engines', 'Database engines and the journey of a query', f'''
<h3>One language, many dialects</h3>
<p>Somebody from Vienna and somebody from Hamburg speak the same language, and nevertheless a bread roll is called something different in each city. With databases it is similar. SQL is the language. A database engine is a program that understands it, and each one has some words of its own.</p>
{table(['Engine', 'Kind', 'Where you meet it'], [
    ['SQLite', 'Embedded, a library inside the app, no server', 'Every Android and iPhone, browsers, and this page'],
    ['PostgreSQL', 'Client and server, open source', 'Web apps, maps, banking and analytics'],
    ['MySQL and MariaDB', 'Client and server, open source', 'Many websites and online shops'],
    ['Microsoft SQL Server', 'Client and server, commercial', 'Company systems on Windows and Azure'],
    ['Oracle Database', 'Client and server, commercial', 'Large banks, telecom and governments']])}
<p>There are two large kinds. Embedded means that the database is a part of the app itself, like a notebook in your pocket. Nobody else needs to be there. SQLite is of this kind, and it is on every smartphone, usually many times over. Client and server means that the database runs on a computer of its own, and many programs talk to it at the same time, like an archive with a counter. PostgreSQL, MySQL, SQL Server and Oracle are of this kind.</p>
<p>One is not better than the other. For the photographs in a telephone, a server would be absurd. For a bank with ten thousand counters, a notebook in the pocket would be.</p>
<p>The real SQLite is running on this page, translated for the browser. When you press Run, it really calculates, on your own computer. You cannot break anything. If you mess something up, load the page again.</p>
<h3>What happens after you press Run</h3>
{pk('sqtrip')}
<p>Leave the query as it is the first time and follow it through the three stations. Then change <code>price</code> into <code>prise</code> and start again. The journey ends at the parser. And then write a query that finds nothing, <code>WHERE price &lt; 1</code>. It goes through everything and brings back an empty table. An empty result is not an error. It is the answer &ldquo;there is none&rdquo;.</p>
{steps('What happens after you press Run', [
    'The <b>parser</b> checks the grammar and that every table and column exists. A spelling mistake stops here with a syntax error.',
    'The <b>planner</b>, also called the optimizer, chooses a plan: read the whole table, or jump in using an index.',
    'The <b>executor</b> follows the plan and reads the rows.',
    eq('The result goes back to you as a new table, even if it has one row or none')])}
<p>In the restaurant the parser is the waiter who asks when you order something that is not on the menu. The planner is the head cook who decides in which order things are done. The executor is the one who stands at the stove. When a query is slow later on, it is almost always because of the plan. An entire section, from chapter 7.1 onwards, is about this.</p>
{scene('two people book the last seat', '<p>Two friends in different cities press Book on the last train seat at the same moment. A client and server engine such as PostgreSQL receives both requests. It lets the first booking finish, then the second one sees the seat is gone and gets a friendly "sold out". Without the database keeping order, both might get a ticket for one seat.</p>')}
<h3>Who goes first</h3>
<p>The story with the last seat shows what is really being paid for in a database. It is not the storing. A file can do that. It is that somebody keeps order when two people want the same thing at the same moment. If two people reach for the last loaf on the shelf in a shop, one of them has it in their hand, and it is settled. In a computer both can believe for a moment that they have it. The database makes sure that this moment does not exist.</p>
{K.lab('l-orders', 'e', 'The order list', 'Show the <code>id</code>, <code>order_date</code> and <code>status</code> of every order.', 'SELECT id, order_date, status FROM orders;', hint='Three column names after SELECT, the table orders after FROM.', why='Naming columns makes the result smaller and clearer than SELECT *.')}
''', kw=['SQLite', 'PostgreSQL', 'MySQL', 'SQL Server', 'Oracle', 'dialect', 'parser', 'planner', 'optimizer', 'executor', 'WebAssembly', 'sql.js'])
K.talk('engines', '''SQL is a language, and a database engine is the program that speaks it. SQLite is a small library that lives inside an app,
with no separate server, which is why it sits in every smartphone and in this very page. PostgreSQL, MySQL, SQL Server and Oracle
are servers. Many apps connect to one server over the network. Each engine adds small extras to standard SQL, which we call a dialect.
When you press Run, your query passes three helpers. The parser checks the grammar. The planner picks the fastest way to find the rows.
The executor does the work and hands back a result table. Think of a parcel going from the counter to sorting to delivery.''')

K.lesson('levels', 'From intuition to research', f'''
<h3>The same cupboard, four times</h3>
{ladder(
    '<p>A database is a big, careful cupboard of tables. SQL is the polite way to ask the cupboard keeper for exactly what you need.</p>',
    '<p>A DBMS gives you a data model (tables), a language (SQL), integrity rules (keys and constraints), safe sharing (transactions) and fast access (indexes). The relational model treats a table as a set of rows, which is why row order is not part of the data.</p>',
    "<p>Codd’s model rests on relational algebra: selection (WHERE), projection (the SELECT list), join, union, difference and rename. SQL is close to it but not identical. SQL tables can hold duplicate rows (a multiset or bag) and use NULL with three valued logic, two points Codd himself debated.</p>",
    '<p>Research engines explore learned query optimizers, column stores for analytics, and distributed SQL that keeps one logical database across many machines. The core idea of saying what you want and letting the system choose how is still the centre of all of them.</p>')}
{deep('Why SQL is called declarative', '<p>In a language such as Python you write a loop: open the file, read each line, check the city, keep matching lines. In SQL you write one sentence, and the planner may pick a different method each day as the data grows, for example an index instead of a full scan, without you changing the query.</p>')}
<h3>A second example: the instrument library of Ptuj</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Ptuj, a small town in Slovenia, there is a music school that lends out instruments. Jerneja has been looking after them for six years, with an exercise book and a good memory. There are 140 instruments, from the piccolo to the double bass.</p>
<p>In September three families come in one afternoon and all want a half-size cello. Jerneja knows that there are four. In the exercise book two have been lent out. In the cupboard there is one. So one is missing, and nobody knows since when.</p>
<p>Her nephew Gal sits down with her. He does not begin with the computer. He takes a sheet of paper and asks: &ldquo;What kinds of things are there in your exercise book?&rdquo; She thinks. There are instruments. There are children. And there is lending out, that is, a child has an instrument from one day until another. Three things, so three tables.</p>
<p>&ldquo;What does a cello have?&rdquo; A type, a size, a serial number, a value. &ldquo;And if two have the same type and size?&rdquo; Jerneja laughs. They stick a small label with a number on every instrument, from 1 to 140. This is the primary key, and one can touch it.</p>
<p>In the third table there are only numbers and dates: instrument 57, child 23, out on 4 September, back on NULL. The NULL means &ldquo;we do not know yet&rdquo;. When a child returns something, the date is entered. So one simple question is enough for the entire school: all the rows in which the return date is missing.</p>
<p>It takes two evenings to type everything in. In doing so they find the missing cello. It was lent out four years ago to a boy who has since become a student in Graz. His mother brings it round the next day, with a cake. She had thought it belonged to them.</p>
<p>What has changed is not the amount of data. It had all been in the exercise book. What is new is that one can ask the question.</p>
<h3>A wrong belief: databases are only for large companies</h3>
<p>Think of what you have used today. The messenger on your phone keeps your chats in a database. The browser keeps the addresses that you have visited in one. The camera notes in one when and where a picture was taken. Most databases in the world are small, belong to a single person, and nobody notices them. As soon as you ask a collection of things more than one question, it is worth it, even with a hundred rows.</p>
<h3>What you should take with you</h3>
<ul><li>A database keeps facts in order and answers questions about them.</li><li>Data lie in tables: a row is one thing, a column is one kind of fact.</li><li>The primary key is a number that belongs to one row only and never changes.</li><li>NULL means &ldquo;we do not know&rdquo; and is neither zero nor empty.</li><li>In SQL you say what you would like. How is decided by the engine.</li><li>Parser, planner, executor: check, plan, do.</li><li>SQLite lives in the app, PostgreSQL and others on a server.</li></ul>
<p>Something for today: think of a drawer, an exercise book or a list in your own home. Write down on a sheet of paper which kinds of things are in it and what you would write in the columns. If you need more than one table, you have already understood the next chapters.</p>
''', kw=['relational algebra', 'selection', 'projection', 'multiset', 'declarative', 'optimizer'])
K.talk('levels', '''This lesson shows the same idea at four depths. At school level, a database is a careful cupboard and SQL is the polite way to ask for
things. At college level, a database system gives you tables, a language, rules, safe sharing and speed. At masters level, SQL rests on
relational algebra, with selection, projection and joins, though SQL allows duplicate rows and uses NULL, which pure theory does not.
At research level, people build optimizers that learn, column stores for analytics and databases spread over many machines. Think of
it as one tree seen from the ground, from a window, from a hill and from a plane.''')

nc = value('shop', 'SELECT count(*) FROM customers')
np_ = value('shop', 'SELECT count(*) FROM products')
K.quiz('e', 'What is one row of a table?', ['One kind of fact for every record', 'One record, everything about one thing', 'The name of the table', 'A rule on the data'], 1, 'Left to right.', 'A row is one record, for example one customer.')
K.quiz('e', 'Which keyword names the table a query reads from?', ['SELECT', 'WHERE', 'FROM', 'TABLE'], 2, 'Read from.', 'FROM names the table.')
K.quiz('e', 'What does SELECT * mean?', ['Select the first row', 'Select every column', 'Select nothing', 'Select a random row'], 1, 'The star.', 'The star means every column of the table.')
K.quiz('e', 'Who proposed the relational model in 1970?', ['Edgar F. Codd', 'Alan Turing', 'Tim Berners-Lee', 'Linus Torvalds'], 0, 'An IBM researcher.', 'Codd published the relational model in 1970.')
K.quiz('m', 'SQL is called declarative because', ['It declares variables', 'You say what you want, the engine decides how', 'It only reads data', 'It is written in capitals'], 1, 'What, not how.', 'The planner chooses the steps.')
K.quiz('m', 'Which family do CREATE and DROP belong to?', ['DML', 'DQL', 'DDL', 'TCL'], 2, 'Definition.', 'Data Definition Language builds and removes structures.')
K.quiz('m', 'What does NULL in a cell mean?', ['Zero', 'An empty word', 'The value is missing or unknown', 'An error'], 2, 'Not zero.', 'NULL marks a missing or unknown value.')
K.quiz('m', 'Which engine runs inside the app with no separate server?', ['PostgreSQL', 'SQLite', 'SQL Server', 'Oracle'], 1, 'Embedded.', 'SQLite is a library linked into the app.')
K.quiz('h', 'Why is a name a poor primary key?', ['Names are too long', 'Two people can share a name', 'Names cannot be stored', 'Keys must be numbers'], 1, 'Unique.', 'A key must be unique, names repeat.')
K.quiz('h', 'Which part of the engine chooses between a full scan and an index?', ['Parser', 'Planner (optimizer)', 'Executor', 'Client'], 1, 'Plans.', 'The planner picks the plan, the executor runs it.')
K.quiz('x', 'In what way do SQL tables differ from relations in pure relational theory?', ['SQL tables cannot have keys', 'SQL tables may hold duplicate rows and NULLs', 'SQL tables must be sorted', 'There is no difference'], 1, 'Bags and NULL.', 'A relation is a set with no duplicates and no NULL, SQL allows both.')

K.calc('e', 'How many rows does the customers table of the shop have? Run SELECT * FROM customers in the playground and count.', str(nc), 'One row per customer.',
       ['Open the playground or look at the table in lesson 2.', 'Count the rows from id 1 down.', eq(f'{nc} rows')], check=nc)
K.calc('e', 'How many columns does the customers table have?', '5', 'Count the headings.',
       ['The headings are id, name, city, email and joined.', 'Count them.', eq('5 columns')], check=len(['id', 'name', 'city', 'email', 'joined']))
K.calc('e', 'How many cells does the customers table hold in total?', str(nc * 5), 'Rows times columns.',
       [f'There are {nc} rows.', 'There are 5 columns.', eq(f'{nc} × 5 = {nc * 5} cells')], check=nc * 5)
K.calc('m', 'How many customers have a NULL email?', str(value('shop', 'SELECT count(*) FROM customers WHERE email IS NULL')), 'Look for NULL in the email column.',
       ['Read the email column top to bottom.', 'Kabir and Vikram have no email.', eq('2 customers')], check=value('shop', 'SELECT count(*) FROM customers WHERE email IS NULL'))
K.calc('m', 'How many rows does SELECT name, price FROM products return?', str(np_), 'No WHERE means every row.',
       ['SELECT with no WHERE keeps every row.', f'products has {np_} rows.', eq(f'{np_} rows, each with 2 columns')], check=np_)
K.calc('m', 'SQL became an ANSI standard in 1986. How many years after Codd\'s 1970 paper was that?', '16', 'Subtract.',
       ['Codd published in 1970.', 'ANSI standardised SQL in 1986.', eq('1986 − 1970 = 16 years')], check=1986 - 1970)
K.calc('h', 'A query returns 3 columns and 10 rows. How many values does it send back?', '30', 'Each row has every column.',
       ['Each row holds 3 values.', 'There are 10 rows.', eq('3 × 10 = 30 values')], check=30)
K.calc('h', 'The orders table has 10 rows. You run SELECT id, status FROM orders. How many cells are in the result?', str(2 * value('shop', 'SELECT count(*) FROM orders')), 'Two columns.',
       ['No WHERE, so every order comes back.', 'Each row has 2 columns.', eq(f'{value("shop", "SELECT count(*) FROM orders")} × 2 = {2 * value("shop", "SELECT count(*) FROM orders")} cells')], check=2 * value('shop', 'SELECT count(*) FROM orders'))

K.must('Database and DBMS', 'A database is an organised collection of data. A DBMS is the program that stores it, checks rules, shares it safely and answers queries.')
K.must('Tables', 'Data lives in tables of rows (records) and columns (kinds of fact). A primary key is unique and never missing, so it names one row.')
K.must('NULL', 'NULL means missing or unknown. It is not zero and not an empty string.')
K.must('SQL', 'Structured Query Language, from IBM SEQUEL (1974), ANSI 1986, ISO 1987, current edition SQL:2023. Declarative: say what, not how.')
K.must('First query', 'SELECT columns FROM table. SELECT * means every column. Statements end with a semicolon.')
K.must('Engines', 'SQLite is embedded. PostgreSQL, MySQL, SQL Server and Oracle are servers. Each has its own dialect of SQL.')

T = K.topic(
    slug='sql-intro', topic='sql-intro', step=(1, 'Start here', 'sql-start', 'What a database is, tables and keys, what SQL is, and your first queries, filters and sorting.', 'Beginner'),
    title='Databases and SQL: where data lives', short='What SQL is', badge='1.1', minutes=35, added='2026-11-23',
    lead='Learn why apps keep data in databases, read a real table cell by cell, run your first SQL query in the browser, and follow a query through the parser, planner and executor.',
    desc='Data and databases, the relational model of Codd, tables, rows, columns, primary keys and NULL, the history and families of SQL, database engines and the journey of a query.',
    summary='Data, databases and the DBMS, the relational model, tables, keys and NULL, what SQL is, engines and how a query runs.',
    keywords=['database', 'DBMS', 'relational model', 'table', 'primary key', 'SQL', 'SELECT', 'SQLite', 'PostgreSQL'],
    recap='<p>Data lives in tables of rows and columns, a primary key names each row, and SQL lets you ask for what you want while the engine decides how.</p>')
