# Chapter 4.1: building tables: CREATE TABLE, column types in common engines, SQLite type affinity, STRICT tables,
# constraints (NOT NULL, UNIQUE, CHECK, DEFAULT, PRIMARY KEY, FOREIGN KEY), ALTER TABLE and DROP TABLE.
# Sources: sqlite.org lang_createtable.html (constraints, CHECK passes when NULL, INTEGER PRIMARY KEY), datatype3.html
# (five affinities and the rules that pick them), stricttables.html (INT, INTEGER, REAL, TEXT, BLOB, ANY),
# lang_altertable.html (RENAME, ADD COLUMN, DROP COLUMN), postgresql.org datatype.html, MySQL data-types.html.
from cvkit import fx, fxs, ladder, scene, note, deep, table, steps, eq
from sqlkit import SKit, pk, value, grid

K = SKit()

K.lesson('create', 'CREATE TABLE: drawing the empty form', f'''
<h3>The form for a new allotment garden</h3>
<p>Allotment number 14 has a new holder. On the association&rsquo;s table lies a pad of forms, and the chairman tears off the top sheet. There are lines on it: name, telephone, number of the plot, date of joining. Nobody has written anything yet. And still quite a lot has been decided. It has been decided what is asked, in which order, and what kind of answer belongs on each line. On the line for the date nobody writes &ldquo;blue&rdquo;.</p>
<p>Somebody designed this form at some point. They sat down, thought about what the association has to know about a member, and then had the pad printed. From this day on each new member filled in the same lines. This is exactly what you do with <code>CREATE TABLE</code>. You are not writing any data. You are designing the form.</p>
<p>Up to now all the tables in this course were already there. Somebody had thought about them. From now on you are this somebody, and that is a new role. A mistake in a query costs you a second attempt. A mistake in the form is on every sheet that is ever filled in.</p>
{fxs(fx('Create a table', '<code>CREATE TABLE name (column type constraints, ...);</code>', 'One line per column. Constraints can follow each column, or come at the end for rules that cover several columns.', key=True),
     fx('Only if missing', '<code>CREATE TABLE IF NOT EXISTS name (...);</code>', 'Does nothing, without an error, when the table is already there. Handy in setup scripts that run more than once.'))}
<p>Read the first line of the box like a sentence. Create a table, this is what it is called, and in the brackets come the columns. Each column has a name and a type. After them can stand rules. Between two columns there is a comma, after the last there is none. This last comma is the most frequent typing mistake of all, and the error message that you get because of it usually points to the bracket and not to the comma.</p>
<h3>The first own table, line by line</h3>
{K.sql('first', """CREATE TABLE books (
  id      INTEGER PRIMARY KEY,
  title   TEXT NOT NULL,
  author  TEXT,
  pages   INTEGER,
  price   REAL
);
INSERT INTO books (title, author, pages, price)
VALUES ('Malgudi Days', 'R. K. Narayan', 256, 199.0),
       ('Wings of Fire', 'A. P. J. Abdul Kalam', 180, 250.0);
SELECT * FROM books;""", db='', title='Your first table, from nothing', notes={2: 'INTEGER PRIMARY KEY in SQLite numbers rows by itself: 1, 2, 3.', 3: 'NOT NULL: every book must have a title.', 8: 'We leave out id, and SQLite fills it in.'})}
<p>Go through the five lines.</p>
<p><code>id INTEGER PRIMARY KEY</code> is the number of the book. You remember it from the chapter about keys: it has no meaning, it is only there so that each row can be addressed. In SQLite this particular wording has a special effect. If you leave the number out when inserting, the database itself gives the next free one.</p>
<p><code>title TEXT NOT NULL</code> is a text that must not be missing. A book without a title is not a book that anyone could find on the shelf.</p>
<p><code>author TEXT</code> is a text that may be missing. There are fairy tale collections and old church books for which nobody knows the name. The rule is missing here on purpose, and this too is a decision.</p>
<p><code>pages INTEGER</code> is a whole number. Half pages do not exist.</p>
<p><code>price REAL</code> is a number with a decimal point. Remember this line, because in a moment we shall criticize it.</p>
<p>Then come two books, and in the <code>INSERT</code> the column <code>id</code> is not mentioned. In the output there are nevertheless a 1 and a 2. The database counted by itself.</p>
<p>The first two results say &ldquo;no rows&rdquo;. This is not an error. <code>CREATE TABLE</code> and <code>INSERT</code> do something, but they do not answer anything. Only <code>SELECT</code> answers.</p>
<h3>What belongs into which kind of box</h3>
{table(['Kind of data', 'SQLite', 'PostgreSQL', 'MySQL', 'SQL Server'], [
    ['Whole numbers', 'INTEGER', 'integer, bigint', 'INT, BIGINT', 'int, bigint'],
    ['Exact money', 'INTEGER (store paise)', 'numeric(10,2)', 'DECIMAL(10,2)', 'decimal(10,2)'],
    ['Decimals, approximate', 'REAL', 'double precision', 'DOUBLE', 'float'],
    ['Text', 'TEXT', 'text, varchar(n)', 'VARCHAR(n)', 'nvarchar(n)'],
    ['Dates and times', 'TEXT in ISO 8601 form', 'date, timestamp', 'DATE, DATETIME', 'date, datetime2'],
    ['True or false', 'INTEGER 0 or 1', 'boolean', 'BOOLEAN (TINYINT(1))', 'bit'],
    ['Raw bytes', 'BLOB', 'bytea', 'BLOB', 'varbinary']])}
<p>The type of a column answers the question what one will do with the value later on. This is a better guide than the look of the value.</p>
<p>A telephone number looks like a number. But nobody adds up telephone numbers, nobody works out the average. And the zero at the beginning is important. If you save <code>0171</code> as a number, <code>171</code> remains, and the call goes nowhere. Telephone numbers, postcodes, house numbers such as 12a and article codes are therefore text, even though they consist of digits.</p>
<p>It is the other way round with age. Age is a number, but it is better not to save it at all. It becomes wrong by itself, once a year, without anybody touching the table. Save the date of birth. The age can be worked out from it at any time.</p>
<p>With money you have to be careful. You learned in an earlier chapter that a computer cannot represent most decimal fractions exactly. Ten times ten cents then is not quite one euro.</p>
{note('Never store money in a floating point column. 0.1 + 0.2 is not exactly 0.3 in binary. Use a DECIMAL type, or store whole paise or cents as an integer, as our products table does with prices in rupees.', 'warn')}
<p>So the <code>price REAL</code> from our first example is fine for practising and wrong for a shop. In the shop of this course the price stands as a whole number. That is no coincidence.</p>
<h3>Names that still help in five years</h3>
<p>A column called <code>d1</code> is quickly typed. In five years a stranger sits in front of it, and perhaps this stranger is you. They open the table and guess. Date? Discount? Distance?</p>
<p><code>order_date</code> costs eight letters more and saves each reader the guessing. Small letters and an underscore instead of a space have become common, because then nobody has to put quotation marks around the name. And stay with one language. A table in which <code>name</code>, <code>prenom</code> and <code>Strasse</code> stand side by side was written by three people who did not talk to each other.</p>
{K.lab('l-pets', 'e', 'A table for pets', 'Create a table <code>pets</code> with <code>id INTEGER PRIMARY KEY</code>, <code>name TEXT NOT NULL</code> and <code>kind TEXT</code>. Add Bruno the dog and Mitthu the parrot, then show <code>name</code> and <code>kind</code> of every pet.',
"""CREATE TABLE pets (id INTEGER PRIMARY KEY, name TEXT NOT NULL, kind TEXT);
INSERT INTO pets (name, kind) VALUES ('Bruno', 'dog'), ('Mitthu', 'parrot');
SELECT name, kind FROM pets;""", db='', hint='Three statements: CREATE TABLE, INSERT with two rows, then SELECT.', why='The final SELECT returns the two rows you stored.')}
''', kw=['CREATE TABLE', 'data types', 'IF NOT EXISTS', 'INTEGER PRIMARY KEY', 'VARCHAR', 'DECIMAL', 'money type'])
K.talk('create', '''Until now every table already existed, and now you learn to build your own. CREATE TABLE describes an empty table, with a name, the columns,
the kind of data each column holds, and the rules each row must follow. It is like printing a blank admission form before any student fills it in.
Each engine has its own type names, integer, text, decimal, date and boolean, and the table on this page lines them up side by side. One rule matters
everywhere. Never keep money in a floating point column, because one tenth cannot be stored exactly in binary. Use a decimal type, or store whole
paise as an integer. Think of a shopkeeper who counts coins rather than guessing the weight of a coin bag.''')

K.lesson('constraints', 'Constraints: rules every row must obey', f'''
<h3>The baggage gauge in front of the gate</h3>
<p>At the airport there is a metal frame in front of the gate. The case either fits in or it does not. The frame does not discuss anything, it does not get tired and it does not make an exception for the nice gentleman with the hat. It stands at the only place that everybody has to walk past.</p>
<p>There are also employees who can judge a case by eye. They are good at it. But on Friday evening there are three of them, one is new, and each of them judges a little differently.</p>
<p>A rule in the program is the employee. A rule in the table is the frame. In the technical language such a rule is called a constraint, and the word means exactly this: a restriction.</p>
<p>Most systems today have several entrances. There is the website, the app, the program in the office and the script that imports a list once a month. If the rule stands in the website only, the monthly script goes past it. If it stands in the table, there is no way past, because all roads end there.</p>
{table(['Constraint', 'Rule', 'Example'], [
    ['NOT NULL', 'the column must have a value', 'name TEXT NOT NULL'],
    ['UNIQUE', 'no two rows share this value (NULLs are allowed, and do not clash)', 'email TEXT UNIQUE'],
    ['PRIMARY KEY', 'unique and identifies the row', 'id INTEGER PRIMARY KEY'],
    ['CHECK (test)', 'the test must not be false', 'CHECK (price > 0)'],
    ['DEFAULT value', 'used when the INSERT leaves the column out', "status TEXT DEFAULT 'new'"],
    ['REFERENCES t(c)', 'the value must exist in another table', 'customer_id INTEGER REFERENCES customers(id)']])}
<p>Read the list as answers to five different worries. The value could be missing: <code>NOT NULL</code>. The value could exist twice: <code>UNIQUE</code>. Nobody could know which row is meant: <code>PRIMARY KEY</code>. The value could be nonsense: <code>CHECK</code>. The value could point to something that does not exist: <code>REFERENCES</code>.</p>
<p><code>DEFAULT</code> is the odd one in the list. It forbids nothing. It fills in what you have left out, like the pre printed &ldquo;Germany&rdquo; on a form that you may cross out.</p>
<h3>Watching a new row being examined</h3>
{pk('sqcheck')}
<p>Type in a new member and go through it step by step. Each rule is asked individually. If one says no, the row does not come in, and that means the whole row. There is no half member.</p>
<p>Try three things. First leave the name empty. Then enter an email that is already there. Then take an age under 18. Each time a different rule stops you, and each time the message names the rule. This is worth a lot. &ldquo;Something went wrong&rdquo; helps nobody. &ldquo;The email already exists&rdquo; can be passed on to the person in front of the screen.</p>
{K.sql('checkfail', """CREATE TABLE members (
  id    INTEGER PRIMARY KEY,
  name  TEXT NOT NULL,
  email TEXT UNIQUE,
  age   INTEGER CHECK (age >= 18)
);
INSERT INTO members (name, email, age) VALUES ('Asha', 'asha@mail.in', 30);
INSERT INTO members (name, email, age) VALUES ('Tara', 'tara@mail.in', 15);""", db='', title='A CHECK rule stops a bad row', err=True, notes={5: 'The rule written once, inside the table.', 8: 'Age 15 makes the CHECK false, so SQLite refuses the row.'})}
<p>Asha is 30 and comes in. Tara is 15 and does not. The error message repeats your own rule word for word: <code>CHECK constraint failed: age &gt;= 18</code>. Notice what has not happened. The table is not damaged, Asha is still there, and nothing of Tara has remained.</p>
<h3>The rule that lets something through</h3>
{steps('A CHECK rule and NULL', [
    'CHECK refuses a row only when its test is <b>false</b>.',
    'With age NULL, <code>age >= 18</code> is unknown, not false.',
    'So the row is accepted. Add NOT NULL as well if the age must be known.',
    eq('CHECK passes on TRUE and on UNKNOWN, it fails only on FALSE')])}
<p>This surprises nearly everybody. The rule says that the age has to be at least 18, and a member without an age comes in all the same.</p>
<p>Think of the chapter about NULL. <code>NULL</code> means &ldquo;I do not know&rdquo;. The question &ldquo;is something I do not know at least 18&rdquo; has the answer &ldquo;I do not know&rdquo;. And <code>CHECK</code> is a polite rule: it sends away only those who are proven to break it. In the case of doubt it opens the door.</p>
<p>This is the opposite of <code>WHERE</code>. There the row stays out in the case of doubt. You only have to remember it once. <code>WHERE</code> wants a clear yes. <code>CHECK</code> is only bothered by a clear no. If the age must be known, write <code>NOT NULL</code> next to it. Then two rules work together and the gap is closed.</p>
<h3>What stands there when nobody has written anything</h3>
{K.sql('default', """CREATE TABLE tickets (
  id      INTEGER PRIMARY KEY,
  title   TEXT NOT NULL,
  status  TEXT NOT NULL DEFAULT 'open',
  made_on TEXT DEFAULT (date('2025-07-01'))
);
INSERT INTO tickets (title) VALUES ('Printer jam');
SELECT * FROM tickets;""", db='', title='DEFAULT fills in what you leave out', notes={4: 'A plain value as the default.', 5: 'An expression in brackets can be a default too. Real systems often use CURRENT_TIMESTAMP.'})}
<p>A new ticket was created with one single value, the title. In the output there are four. The number came from the primary key, the status and the date from the defaults.</p>
<p>Think about what would happen otherwise. Without the default the program would have to supply &ldquo;open&rdquo; each time. One program writes <code>open</code>, another one <code>Open</code>, a third one <code>new</code>. Two months later somebody counts the open tickets and gets a number that is wrong. A default is a small thing that prevents this.</p>
<p>The date here is fixed so that the page shows the same result every day. In a real table <code>CURRENT_TIMESTAMP</code> would stand there, and the database would look at its clock.</p>
<h3>How strict one should be</h3>
<p>There is also the opposite mistake. Somebody demands a middle name, a telephone number with exactly ten digits and a surname with at least three letters. Then comes Mr Li, and Mr Li cannot register.</p>
<p>A good rule describes what is impossible, not what is unusual. A negative price is impossible. A surname with two letters is only rare to the person who wrote the rule. When you are unsure, ask yourself whether there is a real person who would fail because of this rule although they have done nothing wrong.</p>
{K.lab('l-check', 'm', 'Prices must be positive', 'Create <code>items</code> with <code>name TEXT NOT NULL</code> and <code>price INTEGER CHECK (price > 0)</code>. Insert Pen at 10 and Eraser at 5, then show every row ordered by name.',
"""CREATE TABLE items (name TEXT NOT NULL, price INTEGER CHECK (price > 0));
INSERT INTO items VALUES ('Pen', 10), ('Eraser', 5);
SELECT * FROM items ORDER BY name;""", db='', hint='Put the CHECK right after the price type.', why='Both prices pass the CHECK, so both rows are stored.', ordered=True)}
''', kw=['constraint', 'NOT NULL', 'UNIQUE', 'CHECK', 'DEFAULT', 'data integrity', 'CHECK and NULL'])
K.talk('constraints', '''A constraint is a rule stored with the table itself, so the database checks it on every insert and update, no matter which program sends the
data. NOT NULL means a value must be present. UNIQUE means no two rows may share the value. CHECK runs a test and refuses the row only when the test
is false. DEFAULT fills in a value when the insert leaves the column out. In the animation, type a new member and watch each rule test the row in turn.
Try an empty name, the email asha at mail dot in, or an age of fifteen, and see which rule stops it. One surprise is that a CHECK passes when the
value is NULL, because unknown is not false. Think of a security guard at a gate who checks every visitor against the same list.''')

K.lesson('affinity', 'How SQLite treats types, and STRICT tables', f'''
<h3>The kind clerk and the strict clerk</h3>
<p>At the counter one hands in a form. On the line &ldquo;number of children&rdquo; somebody has written &ldquo;two&rdquo; as a word. The strict clerk hands the sheet back. The kind clerk nods, writes a 2 over it and puts it on the pile. And if on this line stands &ldquo;none of your business&rdquo;, the kind clerk also puts it on the pile, exactly as it is.</p>
<p>SQLite is the kind clerk. Nearly all other databases are the strict one.</p>
<p>The declared type of a column in SQLite is a wish. In the documentation this wish is called affinity, which can be translated as inclination. The database tries to convert the value into the desired type. If this is possible without a loss, it does so. If not, it keeps the value as it came.</p>
{table(['Declared type contains', 'Affinity', 'Example'], [
    ['INT', 'INTEGER', 'INT, INTEGER, BIGINT'],
    ['CHAR, CLOB or TEXT', 'TEXT', 'VARCHAR(20), TEXT'],
    ['BLOB, or no type at all', 'BLOB', 'BLOB'],
    ['REAL, FLOA or DOUB', 'REAL', 'REAL, DOUBLE, FLOAT'],
    ['anything else', 'NUMERIC', 'DECIMAL(10,2), BOOLEAN, DATE']])}
<p>The table looks odd because SQLite does not know a fixed list of types. It looks for parts of words. If <code>INT</code> occurs anywhere in the name, the column prefers whole numbers. This is why <code>BIGINT</code> works. By the same rule a column of the type <code>POINT</code> would prefer whole numbers too, because the letters INT are hidden in it. This is a real curiosity from the documentation, and one you should have heard about before it happens to you.</p>
{K.sql('affinity', """CREATE TABLE loose (n INTEGER, t TEXT);
INSERT INTO loose VALUES ('42', 42), ('hello', 7);
SELECT n, typeof(n), t, typeof(t) FROM loose;""", db='', title='Affinity converts when it can', notes={2: "'42' becomes the integer 42. 'hello' cannot become a number, so it stays text even in an INTEGER column.", 3: 'typeof shows what was really stored.'})}
<p>Two rows, four values, and it is worth looking at each of them. <code>'42'</code> came as a text into the number column and became a real 42. The number <code>42</code> came into the text column and became a text. In the second row stands <code>'hello'</code> in the number column. That cannot be turned into a number, so it remains a text, in the middle of a column called INTEGER.</p>
<p><code>typeof</code> is your magnifying glass for this. It does not show what the column wanted, but what really lies in the drawer.</p>
<h3>Why this can hurt months later</h3>
<p>At first nothing happens at all. The word lies quietly in the number column. One day somebody adds up the column. SQLite counts the word as 0, the sum is too low, and there is no error message. Or somebody sorts, and all texts stand behind all numbers.</p>
<p>The error was made in March and noticed in November. In between lie eight months and perhaps a tax return. An error message in March would have been the friendlier solution.</p>
{K.sql('strict', """CREATE TABLE tight (n INTEGER, t TEXT) STRICT;
INSERT INTO tight VALUES ('42', 42);
SELECT n, typeof(n), t, typeof(t) FROM tight;
INSERT INTO tight VALUES ('hello', 7);""", db='', title='STRICT refuses what does not fit', err=True, notes={2: "'42' still converts cleanly to 42, so it is accepted.", 4: "'hello' cannot be an integer, and a STRICT table says no."})}
<p>This is what the word <code>STRICT</code> at the end of the definition is for. The first row comes in, because <code>'42'</code> can become a 42 without anything being lost. The second one is refused, with a clear message that names the table and the column.</p>
<p>STRICT does not mean that you may no longer be careless with quotation marks. It means that the database does not store anything that does not fit. Only six type names are allowed there: <code>INT</code>, <code>INTEGER</code>, <code>REAL</code>, <code>TEXT</code>, <code>BLOB</code> and <code>ANY</code>. With <code>ANY</code> you say for one single column that everything is welcome.</p>
{note('When you move a design from SQLite to PostgreSQL or MySQL, a STRICT table behaves much closer to what you will meet there.', 'tip')}
<h3>When kind is the better choice</h3>
<p>The kind clerk has a purpose. You receive a file from somewhere else, five thousand rows, and you do not know what is in it. If you load it into a strict table, the loading stops at row 212 and you know only of this one mistake. If you load it into a loose table, everything is there. Then you ask with <code>typeof</code> which rows are not numbers, repair them and copy the clean rows over into a strict table.</p>
<p>So one table is the delivery entrance and the other is the shelf. Many teams that take over data work with exactly these two stages.</p>
{K.lab('l-typeof', 'm', 'What really got stored', 'Create <code>t (a INTEGER, b TEXT)</code>, insert the row <code>(\'7\', 7)</code>, then show <code>typeof(a)</code> and <code>typeof(b)</code>.',
"""CREATE TABLE t (a INTEGER, b TEXT);
INSERT INTO t VALUES ('7', 7);
SELECT typeof(a), typeof(b) FROM t;""", db='', hint='typeof(column) names the storage class of each value.', why="The text '7' becomes integer 7 in a, and the number 7 becomes text '7' in b.")}
''', kw=['type affinity', 'STRICT', 'typeof', 'storage class', 'NUMERIC affinity', 'dynamic typing'])
K.talk('affinity', '''Most engines refuse text in an integer column, but SQLite is more relaxed. A column type gives it an affinity, which is a preference, and SQLite
converts values to that preference when it can. The text forty two becomes the number forty two in an integer column, but the word hello stays text
because it cannot become a number. The affinity comes from the type name, anything containing INT is integer, anything with CHAR or TEXT is text,
and so on. Since version three point thirty seven, a STRICT table refuses values that do not fit, the way PostgreSQL and MySQL do. Use typeof to see
what was really stored. Think of a sorting tray that gently moves each coin to the right slot, and a strict tray that rejects foreign coins.''')

K.lesson('alter', 'ALTER TABLE and DROP TABLE', f'''
<h3>Building work in an inhabited house</h3>
<p>An empty house is easily rebuilt. One draws a new wall on the plan and that is that. In an inhabited house there are cupboards in front of the wall. People sleep there.</p>
<p>A table with data is an inhabited house. <code>ALTER TABLE</code> is the building work during which the people stay in. <code>DROP TABLE</code> is the wrecking ball, and with it the furniture goes too.</p>
{fxs(fx('Add a column', '<code>ALTER TABLE t ADD COLUMN c type DEFAULT v;</code>', 'Existing rows get the default, or NULL when there is none.', key=True),
     fx('Rename', '<code>ALTER TABLE t RENAME TO t2;</code> and <code>ALTER TABLE t RENAME COLUMN a TO b;</code>', 'Names change, data stays.'),
     fx('Drop a column', '<code>ALTER TABLE t DROP COLUMN c;</code>', 'SQLite 3.35 and later. It refuses a column used by an index, a key or a CHECK.'),
     fx('Remove a table', '<code>DROP TABLE IF EXISTS t;</code>', 'Gone with all its rows. There is no undo outside a transaction.'))}
{K.sql('alter', """ALTER TABLE products ADD COLUMN rating INTEGER DEFAULT 3;
ALTER TABLE products RENAME COLUMN stock TO in_stock;
SELECT name, in_stock, rating FROM products LIMIT 3;""", title='Grow a table that already has data', notes={1: 'All ten existing products get rating 3 at once.', 2: 'The column is renamed, its values stay.'})}
<p>Ten products were in the table, and at once each of them has a rating of 3. Nobody touched the rows one by one. The default was set for all the existing ones. If there were no default, <code>NULL</code> would stand there, which means honestly &ldquo;nobody has rated this yet&rdquo;. Think about which of the two is true for you. A 3 that nobody has given is a claim.</p>
<p>In addition <code>stock</code> became <code>in_stock</code>. The values are the same. But each query that still says <code>stock</code> now breaks. The column is quickly renamed, finding all the places that use it is the real work.</p>
<h3>Demolishing, and why nobody asks you</h3>
{K.sql('drop', """CREATE TABLE scratch (x INTEGER);
DROP TABLE scratch;
DROP TABLE IF EXISTS scratch;
SELECT count(*) AS tables_named_scratch FROM sqlite_schema WHERE name = 'scratch';""", db='', title='DROP, and the safe IF EXISTS form', notes={3: 'The table is already gone. IF EXISTS turns the error into a quiet no operation.', 4: 'sqlite_schema is SQLite’s own list of tables.'})}
<p>There is no waste paper basket and no question &ldquo;are you sure&rdquo;. The table is gone the moment the command has run, and with it all rows. <code>IF EXISTS</code> does not make this any safer. It only makes sure that a script does not stop with an error when the table has already gone.</p>
<p>The last query asks the database about itself. In <code>sqlite_schema</code> stands the list of all its tables, and this list is a table itself. You can query it like any other.</p>
{table(['Engine', 'Where to see the tables'], [
    ['SQLite', 'SELECT name FROM sqlite_schema WHERE type = \'table\''],
    ['PostgreSQL, MySQL, SQL Server', 'SELECT table_name FROM information_schema.tables'],
    ['Oracle', 'SELECT table_name FROM user_tables']])}
<h3>Rebuilding while the shop is open</h3>
{scene('a migration on a live app', '<p>A food delivery app wants to show a rating for each restaurant. The team writes a <b>migration</b>: a small script with <code>ALTER TABLE restaurants ADD COLUMN rating REAL</code>. Tools such as Flyway, Liquibase, Alembic or Rails migrations number these scripts and record which ones ran, so every copy of the database, on every laptop and server, ends up with the same shape.</p>')}
<p>The idea of a migration is simple and comes from daily life. On a building site there is a book. In it stands on which day which wall was pulled down. Whoever joins later reads it from the front to the back and knows how the house got its shape.</p>
<p>Without this book the following happens. A developer adds a column to the database on their own computer. The program works for them. On the real server the column does not exist, and on the evening of the release nothing works any more. With migrations the change lies as a small file next to the program, has a number and is carried out everywhere in the same order.</p>
<h3>Changing in small steps</h3>
<p>Suppose the column <code>phone</code> is to become <code>mobile</code>, and the old program is still running while the new one is being rolled out. If you rename it, one of the two breaks in each case.</p>
<p>So one moves in four steps. First the new column is added next to the old one. Then the program writes into both, and the old values are copied over. Then all the readers change to the new column. Only when nobody has used the old one for a few weeks does it go. This takes longer and no customer notices anything. It is the same as with a bridge: first the new one is built next to it, then the traffic is moved over, then the old one is pulled down.</p>
{K.lab('l-alter', 'm', 'Rate the sports products', 'Add a column <code>rating INTEGER DEFAULT 4</code> to <code>products</code>, then show <code>name</code> and <code>rating</code> of the Sports products.',
"""ALTER TABLE products ADD COLUMN rating INTEGER DEFAULT 4;
SELECT name, rating FROM products WHERE category = 'Sports';""", hint='ALTER TABLE ... ADD COLUMN ... DEFAULT 4, then a SELECT with WHERE.', why='Existing rows take the default value 4.')}
''', kw=['ALTER TABLE', 'ADD COLUMN', 'RENAME COLUMN', 'DROP COLUMN', 'DROP TABLE', 'migration', 'information_schema', 'sqlite_schema'])
K.talk('alter', '''Designs change as an app grows. ALTER TABLE changes a table that already holds data. You can add a column, and every existing row gets its default
value or NULL. You can rename a table or a column, and the data stays. Newer SQLite versions can drop a column too. DROP TABLE removes a table and
every row in it, with no undo, so write IF EXISTS in scripts that might run twice. Real teams keep these changes in numbered migration scripts, so
every laptop and every server ends up with the same table shapes. Think of adding a new column to a printed register by ruling one more line down
every page.''')

K.lesson('levels', 'From intuition to research', f'''
<h3>A form, seen by a child and by a researcher</h3>
{ladder(
    '<p>CREATE TABLE draws a blank form with labelled boxes, and constraints are the rules printed on the form, such as "this box must not be empty".</p>',
    '<p>A schema is the set of table definitions. Types and constraints together keep the data valid. DDL (data definition language) is the part of SQL that creates and changes structure: CREATE, ALTER, DROP.</p>',
    '<p>Constraints are declarative integrity rules: domain constraints (types, CHECK), entity integrity (primary keys) and referential integrity (foreign keys). The engine enforces them, which is stronger than checking in every application.</p>',
    '<p>Schema change on huge live tables is a research and engineering topic of its own. Some ALTERs rewrite every row. Tools such as gh-ost and pt-online-schema-change for MySQL copy the table in the background and swap it in, and PostgreSQL can add a column with a constant default without rewriting the table (since version 11).</p>')}
{deep('Why SQLite chose flexible typing', '<p>SQLite’s author describes flexible typing as a feature: a value has a type, and a column only prefers one. This matches scripting languages and lets old files keep working. STRICT tables were added later for people who want rigid columns. Both are documented on sqlite.org under datatype3 and stricttables.</p>')}
<h3>A second example: the tool shed in Utrecht</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Marloes looks after a shed in a residential street in Utrecht. In it there are drills, ladders, a tile cutter and a carpet cleaner, and each household in the street may borrow them. Up to now there was a notebook on a string.</p>
<p>The notebook had gaps. &ldquo;Drill, Joost&rdquo; stood there, without a date. &ldquo;Ladder, the family from number 8&rdquo; stood there, and at number 8 two families live. And once somebody had written &ldquo;next Tuesday&rdquo; as the date of return, and no one could say which week this had been written in.</p>
<p>Marloes designs a table. She does not begin with the types but with the three gaps. The missing date becomes <code>borrowed_on TEXT NOT NULL</code>. The vague family becomes a separate table of households with a number, and the loan points to it with <code>REFERENCES</code>. The &ldquo;next Tuesday&rdquo; becomes a column <code>due_on</code> with the rule <code>CHECK (due_on &gt; borrowed_on)</code>.</p>
<p>Then she thinks about what may stay open. <code>returned_on</code> gets no <code>NOT NULL</code>, because as long as the drill is out, nobody knows this date. The empty box is the information here. At the end she writes <code>DEFAULT 'good'</code> for the state of the tool, since nearly everything comes back in good order.</p>
<p>In the first week a neighbour, Joost, tries to enter a loan that ends before it begins. He has mixed up the day and the month. The table refuses. Joost looks at it, turns the two numbers round and laughs. In the notebook it would have been noticed in summer.</p>
<p>After two months it turns out that something is missing. For the carpet cleaner a deposit is needed. Marloes adds a column with <code>ALTER TABLE</code>, and the forty loans that are already there get a deposit of 0. That is true, because at that time nobody had paid one. She did not have to throw anything away and did not have to begin again.</p>
<p>Every rule in her table has a story from the notebook. This is a good way to find rules. Do not ask &ldquo;which constraints are there&rdquo;. Ask &ldquo;what has gone wrong so far&rdquo;.</p>
<h3>A wrong belief: &ldquo;the program checks it, so the table does not have to&rdquo;</h3>
<p>The program does check it. It is a good program. But the data live longer than the program. In ten years there will be a new app, and it will be written by people who have never heard of the old rules. In between there will be an evening on which someone repairs something by hand directly in the database, tired and in a hurry.</p>
<p>The check in the program has its place all the same. It can explain nicely and at once, next to the box, what is missing. The check in the table does not explain nicely. It is there for the case that everything else has failed. One needs both, as with a car that has brakes and a belt.</p>
<h3>What you should take with you</h3>
<ul><li><code>CREATE TABLE</code> designs a form. It does not contain any data yet, but it decides which data are possible.</li><li>Choose the type according to what you will do with the value. What nobody calculates with is text.</li><li>Rules belong in the table, because all roads go past it.</li><li><code>CHECK</code> stops only what is proven wrong. An unknown value passes. Add <code>NOT NULL</code> if it must be known.</li><li>In SQLite the type is a wish. With <code>STRICT</code> it becomes a rule.</li><li><code>ALTER TABLE</code> rebuilds, <code>DROP TABLE</code> demolishes. Neither of them asks you again.</li></ul>
<p>Something for today: take a paper form that you have at home, from the doctor, the sports club or the insurance company. Write down for five of its lines the name of the column, the type and one rule. At one of the lines you will notice that the form itself did not think it through.</p>
''', kw=['schema', 'DDL', 'domain constraint', 'entity integrity', 'online schema change', 'flexible typing'])
K.talk('levels', '''Time to climb the ladder. For a beginner, a table is a blank form and constraints are the rules printed on it. At college level, the set of table
definitions is the schema, and the statements that build it, CREATE, ALTER and DROP, are called data definition language. At masters level,
constraints are integrity rules enforced by the engine, which is safer than trusting every program to check. At research level, changing the shape
of a huge live table is hard, and special tools copy the table quietly in the background and swap it in. Think of renovating a busy railway station
while trains keep running.''')

K.quiz('e', 'Which statement makes a new table?', ['NEW TABLE', 'CREATE TABLE', 'MAKE TABLE', 'ADD TABLE'], 1, 'Create.', 'CREATE TABLE defines a table.')
K.quiz('e', 'NOT NULL means', ['The value must be zero', 'A value must be present', 'The value is unique', 'The column is hidden'], 1, 'Present.', 'NULL is not allowed.')
K.quiz('e', 'Which constraint stops two members sharing an email?', ['CHECK', 'DEFAULT', 'UNIQUE', 'NOT NULL'], 2, 'No repeats.', 'UNIQUE forbids duplicate values.')
K.quiz('e', 'What happens to a column left out of an INSERT when it has a DEFAULT?', ['Error', 'It gets the default', 'It gets 0', 'The row is skipped'], 1, 'Fill in.', 'The default value is used.')
K.quiz('m', 'A CHECK (age >= 18) meets age NULL. The row is', ['Refused', 'Accepted', 'Changed to 18', 'Deleted'], 1, 'Unknown is not false.', 'CHECK fails only on false.')
K.quiz('m', 'Best type for money in PostgreSQL', ['real', 'double precision', 'numeric(10,2)', 'text'], 2, 'Exact.', 'numeric is exact decimal arithmetic.')
K.quiz('m', 'In SQLite, a column declared VARCHAR(30) has which affinity?', ['INTEGER', 'TEXT', 'REAL', 'BLOB'], 1, 'Contains CHAR.', 'Any type name containing CHAR gets TEXT affinity.')
K.quiz('m', 'In SQLite, inserting \'hello\' into a plain INTEGER column', ['Fails', 'Stores the text hello', 'Stores 0', 'Stores NULL'], 1, 'Affinity, not a rule.', 'It cannot convert, so it stores the text.')
K.quiz('m', 'What does ADD COLUMN give existing rows?', ['Nothing, they are deleted', 'The default, or NULL', 'An error', 'Random values'], 1, 'Default.', 'Existing rows take the default value.')
K.quiz('h', 'Which types does a STRICT table allow?', ['Any name at all', 'INT, INTEGER, REAL, TEXT, BLOB, ANY', 'Only TEXT', 'VARCHAR and DECIMAL'], 1, 'Six names.', 'Those six are the only ones allowed.')
K.quiz('x', 'In SQLite, DECIMAL(10,2) gets which affinity?', ['TEXT', 'REAL', 'NUMERIC', 'INTEGER'], 2, 'Anything else.', 'It matches none of the earlier rules, so it is NUMERIC.')

K.calc('e', 'Two books are inserted into a new table with id INTEGER PRIMARY KEY and no id given. What id does the second book get?', '2', 'Counts from 1.',
       ['An empty table starts at 1.', 'The next row gets the largest id plus one.', eq('2')], check=value('', 'SELECT max(id) FROM books', setup="CREATE TABLE books (id INTEGER PRIMARY KEY, title TEXT); INSERT INTO books (title) VALUES ('a'), ('b');"))
K.calc('e', 'How many columns does CREATE TABLE books (id, title, author, pages, price) define?', '5', 'Count the names.',
       ['Each column is a name followed by its type.', 'The names are id, title, author, pages and price.', eq('5 columns')], check=value('', "SELECT count(*) FROM pragma_table_info('books')", setup='CREATE TABLE books (id INTEGER PRIMARY KEY, title TEXT, author TEXT, pages INTEGER, price REAL);'))
K.calc('m', 'Three members are inserted with ages 30, 15 and NULL into a table with CHECK (age >= 18), one INSERT each. How many are stored?', '2', '15 fails, NULL passes.',
       ['30 >= 18 is true: stored.', '15 >= 18 is false: refused.', 'NULL >= 18 is unknown: stored.', eq('2 rows')], check=2)
K.calc('m', 'A price of 1499 rupees is stored as whole paise. What integer is stored?', '149900', '100 paise in a rupee.',
       ['One rupee is 100 paise.', 'Multiply the rupees by 100.', eq('1499 × 100 = 149900')], check=1499 * 100)
K.calc('m', 'After ALTER TABLE products ADD COLUMN rating INTEGER DEFAULT 3, what is the sum of rating over all products?', str(value('shop', 'SELECT sum(rating) FROM products', setup='ALTER TABLE products ADD COLUMN rating INTEGER DEFAULT 3;')), 'Every row gets 3.',
       ['There are 10 products.', 'ADD COLUMN gives every existing row the default 3.', eq('10 × 3 = 30')], check=value('shop', 'SELECT sum(rating) FROM products', setup='ALTER TABLE products ADD COLUMN rating INTEGER DEFAULT 3;'))
K.calc('m', 'A UNIQUE email column holds asha@mail.in, NULL, NULL and ravi@mail.in. How many rows can it hold without error?', '4', 'NULLs do not clash.',
       ['The two real emails differ.', 'In SQLite, PostgreSQL and MySQL two NULLs do not break UNIQUE.', eq('4 rows')], check=value('', 'SELECT count(*) FROM u', setup="CREATE TABLE u (e TEXT UNIQUE); INSERT INTO u VALUES ('asha@mail.in'), (NULL), (NULL), ('ravi@mail.in');"))
K.calc('h', 'How many of the declared types INT, VARCHAR(9), DOUBLE, DATE, BLOB get NUMERIC affinity in SQLite?', '1', 'Only the one that matches no rule.',
       ['INT: INTEGER. VARCHAR: TEXT. DOUBLE: REAL. BLOB: BLOB.', 'DATE matches none, so NUMERIC.', eq('1')], check=1)
K.calc('h', 'In a plain table with a TEXT column t, you insert the number 7 and then compute length(t). What is the length?', '1', 'Stored as the text 7.',
       ['The column has TEXT affinity.', 'So the number 7 is stored as the text 7, one character.', eq('length = 1')], check=value('', 'SELECT length(t) FROM x', setup='CREATE TABLE x (t TEXT); INSERT INTO x VALUES (7);'))

K.must('CREATE TABLE', 'Names the table, its columns, their types and the rules. IF NOT EXISTS makes it safe to run twice.')
K.must('Constraints', 'NOT NULL, UNIQUE, PRIMARY KEY, CHECK, DEFAULT and REFERENCES are checked by the engine on every write.')
K.must('CHECK and NULL', 'CHECK refuses a row only when its test is false. NULL makes it unknown, which passes.')
K.must('Types', 'Use exact types for money. SQLite uses affinity, a preference, unless the table is STRICT.')
K.must('ALTER and DROP', 'ADD COLUMN, RENAME and DROP COLUMN change a live table. DROP TABLE deletes the table and its rows.')

T = K.topic(
    slug='sql-create', topic='sql-create', step=(4, 'Building and changing data', 'sql-make', 'Create your own tables with types and rules, change rows safely, and name steps with views and CTEs.', 'Intermediate'),
    title='Building tables: CREATE, types and constraints', short='Building tables', badge='4.1', minutes=40, added='2026-11-23',
    lead='Design your own tables with CREATE TABLE, choose the right data types, protect the data with constraints, and change tables later with ALTER and DROP.',
    desc='CREATE TABLE, data types across SQLite, PostgreSQL, MySQL and SQL Server, money types, NOT NULL, UNIQUE, CHECK, DEFAULT, type affinity, STRICT tables, ALTER TABLE, DROP TABLE, migrations.',
    summary='CREATE TABLE, types, constraints, SQLite affinity and STRICT, ALTER and DROP.',
    keywords=['CREATE TABLE', 'data types', 'constraints', 'CHECK', 'STRICT', 'ALTER TABLE', 'DROP TABLE'],
    recap='<p>CREATE TABLE draws the form, constraints are its rules, affinity or STRICT decides how types are kept, and ALTER or DROP change it later.</p>')
