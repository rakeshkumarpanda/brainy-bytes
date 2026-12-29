# Data 2.3: databases with JDBC. Facts from the JMeter 5.6.3 component reference (JDBC Connection Configuration with the
# DBCP pool, Max Number of Connections 0, validation queries and driver classes; JDBC Request query types, parameter
# values and types, Variable Names with A_# and A_1, Result Variable Name as a list of row maps, no trailing semicolon,
# latency is the time to get a connection). The H2 database 2.2.224 jar came from Maven Central (com.h2database:h2). The
# plan ran for real against an in-memory H2 database inside JMeter.
from cvkit import Kit, ladder, note, deep, table, viz, eq, steps
from coreaikit import recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see, jplan, term, cfg, gotcha, show
import jmx as J

chapter('jm-jdbc')
K = Kit()

K.code('rows', r'''
# How the JDBC Request turns a SELECT into variables with Variable Names "pid,pname"
rows = [(1, "Blue Pen"), (2, "Notebook"), (6, "Crayons")]
names = ["pid", "pname"]
vars_ = {}
for col, name in enumerate(names):
    if not name:
        continue
    vars_[f"{name}_#"] = str(len(rows))
    for r, row in enumerate(rows, 1):
        vars_[f"{name}_{r}"] = str(row[col])
for k, v in vars_.items():
    print(k, "=", v)
''')

K.code('pool', r'''
# Waiting for a pooled connection: threads ask at once, only "size" can run together
def average_ms(threads, size, query_ms):
    size = threads if size == 0 else min(size, threads)
    times = [(i // size) * query_ms + query_ms for i in range(threads)]
    return sum(times) / threads
for size in (0, 1, 2, 3, 6):
    print(f"6 threads, pool {size}: average {average_ms(6, size, 40):.0f} ms")
''')

POOL = 'shopdb'
SEED = ("INSERT INTO products VALUES (1, 'Blue Pen', 20, 500), (2, 'Notebook', 55, 300), (3, 'School Bag', 899, 40), "
        "(4, 'Water Bottle', 249, 120), (5, 'Geometry Box', 150, 75), (6, 'Crayons', 99, 210)")
SHOW = 'log.info("cheap rows=" + vars.get("pid_#") + " first=" + vars.get("pname_1") + " picked=" + vars.get("name_1") + " stock=" + vars.get("stock_1") + " rows object=" + vars.getObject("rows"))'
DB = J.plan('Database test', [
    J.jdbc_config(POOL, 'jdbc:h2:mem:shop;DB_CLOSE_DELAY=-1', 'org.h2.Driver'),
    J.jdbc_config('txdb', 'jdbc:h2:mem:shop;DB_CLOSE_DELAY=-1', 'org.h2.Driver', autocommit=False, name='JDBC Connection Configuration txdb (Auto Commit False)'),
    J.group('setUp: make the table', 1, kind='SetupThreadGroup', kids=[
        J.jdbc('Create table', POOL, 'CREATE TABLE IF NOT EXISTS products (id INTEGER PRIMARY KEY, name VARCHAR(40), price INTEGER, stock INTEGER)', qtype='Update Statement'),
        J.jdbc('Empty table', POOL, 'DELETE FROM products', qtype='Update Statement'),
        J.jdbc('Add 6 products', POOL, SEED, qtype='Update Statement', kids=[J.assert_text('6 updates')]),
        J.simple('Trap: AutoCommit(false) on an auto commit pool', [
            J.jdbc('Turn auto commit off', POOL, '', qtype='AutoCommit(false)'),
            J.jdbc('Add row 98', POOL, "INSERT INTO products VALUES (98, 'Trap row', 1, 1)", qtype='Update Statement'),
            J.jdbc('Roll back row 98', POOL, '', qtype='Rollback'),
            J.jdbc('Count after the trap', POOL, 'SELECT COUNT(*) AS n FROM products', kids=[J.assert_text('7', name='Row 98 is still there')]),
            J.jdbc('Delete row 98 by hand', POOL, 'DELETE FROM products WHERE id = 98', qtype='Update Statement')]),
        J.simple('Right way: a pool with Auto Commit False', [
            J.jdbc('Add row 99', 'txdb', "INSERT INTO products VALUES (99, 'Test only', 1, 1)", qtype='Update Statement'),
            J.jdbc('Roll back row 99', 'txdb', '', qtype='Rollback'),
            J.jdbc('Count after rollback', POOL, 'SELECT COUNT(*) AS n FROM products', kids=[J.assert_text('6', name='Still 6 rows')])])]),
    J.group('Shop users', 3, ramp=1, loops=3, kids=[
        J.jdbc('Cheap products', POOL, 'SELECT id, name FROM products WHERE price < 100 ORDER BY price', variables='pid,pname', kids=[J.assert_text('Blue Pen')]),
        J.jdbc('Product by id', POOL, 'SELECT name, stock FROM products WHERE id = ?', qtype='Prepared Select Statement',
               params='${__Random(1,6)}', types='INTEGER', variables='name,stock', result_var='rows'),
        J.jdbc('Buy one Blue Pen', POOL, 'UPDATE products SET stock = stock - 1 WHERE id = ?', qtype='Prepared Update Statement',
               params='1', types='INTEGER', kids=[J.assert_text('1 updates')]),
        J.jsr_sampler('Show values', SHOW)]),
    J.group('tearDown: check stock', 1, kind='PostThreadGroup', kids=[
        J.jdbc('Stock of Blue Pen', POOL, 'SELECT stock FROM products WHERE id = 1', kids=[J.assert_text('491', name='500 minus 9 sales')])])])

K.lesson('why', 'Why test a database directly', f'''
<h3>The cellar under the shop</h3>
<p>In a shoe shop everything looks good. Friendly staff, short distances, a quick till. And yet one waits for eight minutes. The shop assistant has gone into the cellar. There are 40,000 boxes down there, and they are not sorted. She is looking for a size 38.</p>
<p>If you only stand upstairs with a stopwatch, you know that it takes eight minutes. You do not know why. You could buy a faster till. It would not help.</p>
<p>Under nearly every website there is such a cellar. It is called a database. And when something is slow, the reason is there more often than anywhere else. JMeter can go down into the cellar directly, without the shop. The language in which one speaks to databases from Java is called JDBC.</p>
{table(['Use', 'Example'], [
    ['Load the database alone', '500 product searches per second straight to PostgreSQL'],
    ['Prepare test data', 'Insert 1,000 users in a setUp Thread Group'],
    ['Check what the app saved', 'After an order call, SELECT the order row and assert its status'],
    ['Clean up', 'Delete test orders in a tearDown Thread Group'],
    ['Compare before and after', 'Same query load with and without a new index']])}
<h3>Five reasons for going down</h3>
<p>The first is the search for the culprit. If the page takes 900 ms and the same question takes 850 ms in the cellar, then you know where the work is waiting.</p>
<p>The second is preparation. For a test you need 1,000 customers. Creating them by way of the page takes an hour. Directly it takes two seconds.</p>
<p>The third is a check for the suspicious. The page says, &ldquo;Order saved.&rdquo; Is it true? One look into the cellar.</p>
<p>The fourth is tidying up afterwards.</p>
<p>And the fifth is comparing: the same question with and without an index. An index is what the unsorted cellar lacks, a card file that says on which shelf something is. You will see that it often makes the difference between 800 ms and 2.</p>
{note('Load a database only in a test environment the team owns, never production. A heavy query run can lock tables real customers need.', 'warn')}
<p>A word of warning before you begin. Down here there is no door that asks whether you are sure. A DELETE without a condition empties the shelf. So never work on the real cellar, always on a copy, and with a user who is allowed to do no more than necessary.</p>
<h3>Two views of the same second</h3>
<p>Take a page that shows the orders of a customer. From above, with an HTTP Request, it takes 900 ms. What happens in this time? The request travels to the server, 5 ms. The program checks the pass, 10 ms. It asks the database for the customer, 2 ms. It asks for the orders, 850 ms. It builds the page, 30 ms. It travels back, 3 ms.</p>
<p>5 + 10 + 2 + 850 + 30 + 3 = 900 ms</p>
<p>From above you only see the 900. If you take the one question for the orders and ask it directly, 850 comes out. Now you know that nobody has to work on the page, on the network or on the check of the pass, even if somebody has very good ideas for it. All of these together are 50 ms.</p>
<p>This is why you should have a small plan with the five heaviest questions of your system lying ready. You do not need it every day. But if somebody says, &ldquo;The site is slow,&rdquo; you know within five minutes on which floor the search begins.</p>
''', kw=['JDBC', 'database testing', 'slow query', 'index', 'test data'])

K.lesson('setup', 'Set up the driver and the connection', f'''
<h3>The adapter for the socket</h3>
<p>You know this already: in a foreign country you need an adapter. Every database has a socket of its own. The adapter is called a driver, and it is a single file with the ending .jar. JMeter does not supply any, since there are too many and since each belongs to its manufacturer.</p>
{steps('Add a database driver, step by step', [
    'Find the driver jar of your database. For practice, download <b>h2-2.2.224.jar</b> from Maven Central (group com.h2database, artifact h2).',
    'Copy the jar into <code>apache-jmeter-5.6.3/lib</code>. On Windows that is for example <code>C:\\jmeter\\lib</code>, on macOS and Linux <code>~/apache-jmeter-5.6.3/lib</code>.',
    'Close JMeter fully and start it again. Jars are only read at start up.',
    'Right click the Test Plan, <b>Add, Config Element, JDBC Connection Configuration</b>.',
    'Variable Name for created pool: <b>shopdb</b>. Max Number of Connections: <b>0</b>.',
    'Database URL: <code>jdbc:h2:mem:shop;DB_CLOSE_DELAY=-1</code>. JDBC Driver class: <code>org.h2.Driver</code>. Username and Password empty for H2 in memory.',
    'Add a <b>JDBC Request</b> sampler, Variable Name of Pool <b>shopdb</b>, and a query. Run it with View Results Tree.'])}
{term(['$ cp ~/Downloads/h2-2.2.224.jar ~/apache-jmeter-5.6.3/lib/', '$ ls ~/apache-jmeter-5.6.3/lib | grep h2', 'h2-2.2.224.jar'], 'Linux and macOS')}
<h3>Into lib and not into lib/ext</h3>
<p>Remember this one difference. Extensions for JMeter itself go into lib/ext. Everything else, so drivers as well, goes into lib. And then start JMeter again. It only looks into the folder when it starts.</p>
{gotcha('ClassNotFoundException for the driver means the jar is not in lib, or JMeter was not restarted after you copied it.')}
<p>If it says ClassNotFoundException, then it is one of two things: the file is in the wrong place, or it was not started again. There is hardly ever a third.</p>
{table(['Database', 'Driver class', 'Database URL example'], [
    ['MySQL (Connector/J 8 and later)', '<code>com.mysql.cj.jdbc.Driver</code>', '<code>jdbc:mysql://localhost:3306/shop</code>'],
    ['PostgreSQL', '<code>org.postgresql.Driver</code>', '<code>jdbc:postgresql://localhost:5432/shop</code>'],
    ['Microsoft SQL Server', '<code>com.microsoft.sqlserver.jdbc.SQLServerDriver</code>', '<code>jdbc:sqlserver://localhost:1433;databaseName=shop</code>'],
    ['Oracle', '<code>oracle.jdbc.OracleDriver</code>', '<code>jdbc:oracle:thin:@localhost:1521/ORCLPDB1</code>'],
    ['H2 in memory', '<code>org.h2.Driver</code>', '<code>jdbc:h2:mem:shop;DB_CLOSE_DELAY=-1</code>']])}
<h3>Reading the address</h3>
<p>jdbc:postgresql://localhost:5432/shop. From left to right: &ldquo;I speak JDBC, with a PostgreSQL. It is on this computer, at door 5432, and the cellar is called shop.&rdquo; Each manufacturer has a slightly different form, which is why there is this table. Copy it from here. Hardly anybody knows it by heart.</p>
<p>In this chapter we take H2. It is a tiny database which runs inside JMeter, in the memory. You need not install any server. When the test is over, it has gone. It is like a toy shop with a real till, just right for practising.</p>
{cfg('JDBC Connection Configuration', [
    ('Variable Name for created pool', 'shopdb', 'Every JDBC Request uses this name'),
    ('Max Number of Connections', '0', 'The manual advises 0: each thread gets its own single connection'),
    ('Max Wait (ms)', '10000', 'Error when no connection comes in this time'),
    ('Auto Commit', 'True', 'Each statement is saved at once. Set False on a pool used for transactions'),
    ('Validation Query', 'empty', 'Empty uses the driver isValid(). Oracle may need select 1 from dual'),
    ('Preinit Pool', 'False', 'True opens connections at start, so the first queries are not slower'),
    ('Database URL, Driver class, Username, Password', 'see the table', 'Pass the password with ${__P(dbpass)}')])}
<h3>The name of the pool</h3>
<p>&ldquo;Variable Name for created pool&rdquo; is the word that connects everything. You give it a name, shopdb, and each single question later says, &ldquo;Please by way of shopdb.&rdquo; If you have written &ldquo;shopDB&rdquo; in one place, then JMeter says that this pool does not exist. Capital letters count.</p>
<p>&ldquo;Max Number of Connections: 0&rdquo; looks like a mistake, and you will read about it in the last lesson. Leave it at 0.</p>
<p>&ldquo;Auto Commit: True&rdquo; means that everything is valid immediately. You will also see this again, with a surprise.</p>
<h3>Trying out the connection first</h3>
<p>Before you build a large plan, build a tiny one: a connection and one single question, SELECT 1. This is the shortest question there is. It means &ldquo;say one&rdquo;. It needs no table and no rights.</p>
<p>If the 1 comes back, then the driver is in the right place, the address is right, the door is open, and the name and the password are correct. All four at once. If it does not come, the message tells you which of the four it is. &ldquo;No suitable driver&rdquo; is the adapter, or a typing mistake at the beginning of the address. &ldquo;Connection refused&rdquo; is the address or the door. &ldquo;Access denied&rdquo; or &ldquo;password authentication failed&rdquo; is the name or the password.</p>
<p>And the password does not belong in the plan. Write ${{__P(dbpass)}} into the field and give it when you start, as with the interface in the last chapter. A password to a database is worth more than one to a website.</p>
''', kw=['JDBC driver', 'lib folder', 'JDBC Connection Configuration', 'pool name', 'Max Number of Connections', 'H2', 'driver class', 'database URL'])

K.lesson('request', 'The JDBC Request in detail', f'''
<h3>The slip for the cellar</h3>
<p>In the cellar there is somebody who takes slips. On each slip there is one single sentence. &ldquo;Give me the name and the stock of product 4.&rdquo; The language for this is called SQL, and it has a subject of its own on this site.</p>
{cfg('JDBC Request fields', [
    ('Variable Name of Pool', 'shopdb', 'Same as the Connection Configuration'),
    ('Query Type', 'Prepared Select Statement', 'Select, Update, Callable, Prepared Select, Prepared Update, Commit, Rollback, AutoCommit(false), AutoCommit(true), Edit'),
    ('Query', 'SELECT name, stock FROM products WHERE id = ?', 'No semicolon at the end'),
    ('Parameter values', '${__Random(1,6)}', 'Comma separated, one per question mark. ]NULL[ means NULL'),
    ('Parameter types', 'INTEGER', 'From java.sql.Types: INTEGER, VARCHAR, DATE, DOUBLE'),
    ('Variable Names', 'name,stock', 'Gives name_#, name_1, stock_1 and so on. Leave a blank to skip a column'),
    ('Result Variable Name', 'rows', 'A list of row maps for Groovy: vars.getObject("rows")'),
    ('Query timeout (s)', 'empty', 'Fail queries that run too long'),
    ('Handle ResultSet', 'Store as String', 'For callable statements that return cursors')])}
<h3>Which kind of slip</h3>
<p>The most important field is the Query Type. There are two large kinds. &ldquo;Select&rdquo; is for questions, the shelf remains as it was. &ldquo;Update&rdquo; is for everything that changes something: insert, change, delete, create a table. If you choose the wrong one, you get an error message that does not say this clearly.</p>
<p>And of both there is a &ldquo;Prepared&rdquo; version, with question marks in the text.</p>
<h3>Why with question marks</h3>
<p>SELECT name FROM products WHERE id = ? and separately, &ldquo;the question mark is a 4&rdquo;.</p>
<p>There are two reasons for it. The first is speed. For the cellar it is always the same sentence, only with a different number. It thinks once about how it will go about it, and then remembers. If you write the number directly into the text, it is a new sentence each time, and it thinks anew each time. You know this from the scripts: the Hungarian recipe with the date in it.</p>
<p>The second is safety. What is given separately is only ever a value and never a part of the instruction. Nobody can smuggle in an order with it.</p>
<p>Real applications do it in this way. So if you want to test how the database behaves in reality, you have to do it like this too. A test with values in the text can be much slower than the real thing, and then you are looking for a problem that does not exist.</p>
{table(['Query type', 'Use it for', 'Answer in Response data'], [
    ['Select Statement', 'SELECT with fixed text', 'Column names, then one row per line, tab separated'],
    ['Prepared Select Statement', 'SELECT with ? values', 'Same as Select'],
    ['Update Statement', 'INSERT, UPDATE, DELETE, CREATE', '<code>6 updates</code>'],
    ['Prepared Update Statement', 'INSERT, UPDATE, DELETE with ? values', '<code>1 updates.</code>'],
    ['Callable Statement', 'Stored procedures', 'OUT values into Variable Names'],
    ['AutoCommit(false), Commit, Rollback, AutoCommit(true)', 'Change the state of the connection', 'The SQL text is ignored']])}
{run('rows')}
<h3>What comes back</h3>
<p>The question had three results. &ldquo;Variable Names&rdquo; said pid,pname. From this come eight variables. pid_# is 3, the number of rows. pid_1, pid_2, pid_3 are the numbers 1, 2 and 6. pname_1 to pname_3 the names.</p>
<p>This is the same pattern as with the extractor with -1. And here as well you can go through all of them with a ForEach Controller.</p>
{gotcha('For a real transaction, use a JDBC Connection Configuration with Auto Commit set to False, then end with a Commit or Rollback request. An AutoCommit(false) request on an auto commit pool does not last to the next request. The real run below shows both.')}
''', kw=['JDBC Request', 'Prepared Statement', 'Parameter values', 'Parameter types', 'Variable Names', 'Result Variable Name', 'Commit', 'Rollback'])

K.lesson('real', 'A real run: a database test in JMeter', f'''
<h3>A day in the toy shop</h3>
<p>Now a complete day. In the morning somebody fills the shelves. During the day three customers come, three times each. In the evening somebody counts.</p>
{jplan('jdbc', 'Products table in H2: setUp, load and check', DB, notes=[
    ('Add 6 products', 'Update Statement. Response is 6 updates.'),
    ('Trap: AutoCommit(false) on an auto commit pool', 'Row 98 survives the Rollback. The count is 7, so the plan deletes it by hand.'),
    ('Right way: a pool with Auto Commit False', 'The txdb pool keeps the transaction open. Rollback removes row 99. The count is 6.'),
    ('Cheap products', 'Variable Names pid,pname give pid_# = 3 and pname_1 = Blue Pen.'),
    ('Product by id', 'Prepared Select with ? = ${__Random(1,6)} of type INTEGER. Result Variable Name rows.'),
    ('Buy one Blue Pen', 'Prepared Update. 3 users &times; 3 loops = 9 sales.'),
    ('Stock of Blue Pen', 'tearDown asserts 491.')])}
<h3>In the morning: a trap and the right way</h3>
<p>The setUp group creates a table, empties it, and puts in six products. Then it shows something that is easily believed to be a mistake in the database.</p>
<p>The idea is called a transaction. &ldquo;I am going to do several things, and in the end I will say whether they are valid.&rdquo; Commit means, &ldquo;All valid.&rdquo; Rollback means, &ldquo;Forget it, as if nothing had happened.&rdquo; When you transfer money, this is vital: taken from one account and put into the other, either both or neither.</p>
<p>First attempt: &ldquo;Switch off auto commit.&rdquo; Then insert row 98. Then Rollback. Then count. Seven! Row 98 is still there, although it had been taken back.</p>
<p>Why? After each request the connection goes back into the pool, and the pool sets it back to &ldquo;valid immediately&rdquo;. So the switching off only lasted for this one request. It is like a hotel room. You set the heating to 18, go out, and when you come back, the cleaner has set it back to 21.</p>
<p>Second attempt, with a second pool which has Auto Commit set to False from the beginning. Insert row 99, Rollback, count. Six. That is right.</p>
<h3>During the day</h3>
<p>3 users × 3 rounds = 9 of each question. Look at the times: 1 ms, 1 ms, 1 ms. This is how quick a database is if it is small and in the memory. The first request, creating the table, took 181 ms, since the first connection had to be opened.</p>
<p>In the log there is something nice: &ldquo;picked=Blue Pen stock=492&rdquo;. At that moment 8 pens had been sold, 500 − 8. Somebody was looking at the shelf in the middle of the day.</p>
{note('H2 answers column names in capitals, like NAME and STOCK, so the rows object shows STOCK:500. Other databases keep the case you wrote. Variable Names do not care, because they follow the column order.', 'tip')}
<h3>In the evening</h3>
<p>The tearDown group asks for the stock of the blue pen and expects 491.</p>
<p>500 − 9 = 491</p>
<p>It is right. Three users sold at the same time, and nothing was lost. This is the most important result of the whole run, more important than any time. If two sell at the same moment and the database is used wrongly, then both read 500, both write 499, and one pen has been sold without anybody noticing. You know the picture from the notice board. This check at the end finds this.</p>
''', kw=['real run', 'H2 in memory', 'setUp data', 'rollback', 'tearDown check'])

K.lesson('pool', 'Connection pools and what the numbers mean', f'''
<h3>The wheelchairs at the airport</h3>
<p>At the airport there are wheelchairs for passengers who need one. There are not as many as there are passengers, but a few which are used again and again. Whoever has got to the gate gives it back, and the next one takes it. If all of them are in use, one waits.</p>
<p>A connection to a database is expensive to open: greet each other, check the password, reserve some memory. This is why one keeps a few open and lends them out. This store is called a pool.</p>
{viz('jmpool')}
<h3>Three waves</h3>
<p>In the animation six users have the same question at the same moment, and each takes 40 ms. There are two connections.</p>
<p>From 0 to 40 ms: numbers 1 and 2. Four are waiting. From 40 to 80: 3 and 4. From 80 to 120: 5 and 6.</p>
<p>How long did each one experience? 40, 40, 80, 80, 120, 120. On average:</p>
<p>(40 + 40 + 80 + 80 + 120 + 120) ÷ 6 = 80 ms</p>
<p>The database needed 40 for each. The other 40 were waiting for a wheelchair. And JMeter cannot tell the two apart. It says, &ldquo;80 ms.&rdquo; If you do not know this, you go to the people with the database and complain. They look in their log. &ldquo;40 ms. What do you want?&rdquo;</p>
{run('pool')}
<p>In the output the whole row: with one connection 140 on average, with two 80, with three 60, with six 40. And 0 is the same as six, because 0 means &ldquo;each gets their own&rdquo;.</p>
<h3>Why 0</h3>
<p>The manual advises 0, and now you see the reason. You want to know how fast the database is and not how long the queue at your own wheelchairs is.</p>
<p>But there is a reason to do it differently. If the real application has a pool of 10, and you want to know whether 10 are enough, then set it to 10, and let 50 users come. Now it is precisely the queue that you want to measure. So know beforehand which of the two questions you are asking.</p>
{table(['You see', 'Likely cause'], [
    ['High latency, short query time in the database logs', 'Threads waiting for a pooled connection'],
    ['Errors: Cannot get a connection, pool exhausted', 'Pool max smaller than threads and Max Wait too short'],
    ['First samples slow, then fast', 'Connections opened on first use. Tick Preinit Pool'],
    ['One query slow at every load', 'Missing index or a full table scan. Ask for the query plan'],
    ['Times grow as data grows', 'Test with production sized data, not ten rows']])}
{deep('Why not test the database only through the website', '<p>Through the website you see the total. Straight to the database you see the database part alone. When the page takes 900 ms and the same query takes 850 ms alone, you know where to look. Both views are useful, and good teams keep a small JDBC plan for the five heaviest queries next to the web test.</p>')}
<h3>A small number for thinking about</h3>
<p>Many people think that a larger pool makes everything quicker. It does so only until the database itself has its hands full. If it has 8 processors, then it can really work on about 8 to 20 questions at once. With 200 connections it runs to and fro between them and gets slower overall. More wheelchairs do not help if there are only two lifts.</p>
<h3>What a queue at the pool looks like in the results</h3>
<p>You do not see the queue directly, but it leaves traces. The first trace: the time rises evenly with the number of users, although the question is the same. With 6 users 80 ms, with 12 users 140, with 18 users 200, always about 60 more. A question that is really slow would also be slow with one single user.</p>
<p>The second trace: the shortest time stays short. Somebody always gets a connection at once and finishes after 40 ms. If Min is 40 and the average is 140, then the work takes 40, and the rest is waiting.</p>
<p>The third: in the log of the database the same question has 40 ms. This is the proof. Ask for it, since it costs the colleagues two minutes, and it saves you a day of arguing.</p>
<p>If all three are there, you have found something, and it can often be repaired in one line of a settings file.</p>
''', kw=['connection pool', 'pool exhausted', 'latency', 'Preinit Pool', 'index', 'query plan'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>A driver in lib, one JDBC Connection Configuration and one SELECT.</p>',
    '<p>Prepared statements with parameter types, Variable Names, Result Variable Name, transactions.</p>',
    '<p>setUp and tearDown data, assertions on saved rows, pool max 0, passwords from properties.</p>',
    '<p>Heaviest queries alone at production data size, query plans and index checks with the DBA.</p>')}
{grow('Run a SELECT against H2.', 'Turn results into variables and use them in the next request.', 'Prove an index helps with a before and after run.')}
<h3>A second example: the archive of the local newspaper</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A local newspaper has an archive in the basement, with every issue since 1911. Readers may ask for articles. Upstairs sits Mrs Park at the counter, downstairs Emil, who fetches the folders. The readers complain: it takes 20 minutes.</p>
<p>The publisher wants to put a second person at the counter. Mrs Park says, &ldquo;Let me go down for a day first.&rdquo;</p>
<p>She takes the same slips which come upstairs, 30 of them, and gives them to Emil directly. For most he needs one minute. For some he needs 18. She looks at these. &ldquo;All articles about the river.&rdquo; For this Emil takes every folder since 1911 off the shelf and leafs through it. There is no list of topics. For &ldquo;issue of 4 May 1968&rdquo; he goes directly to the shelf.</p>
<p>So it is not the counter. And it is not Emil either, but certain questions. In the winter two students make a card file: topic, year, page. After that &ldquo;the river&rdquo; takes two minutes. This is the index.</p>
<p>Then she looks at a second thing. There is only one lamp down there that one can carry about, and three people work in the basement. While Emil is looking, the other two are standing in the dark. When Mrs Park had measured &ldquo;18 minutes&rdquo; for the slip, 6 of them had been waiting for the lamp. She buys two lamps for 12 euros each. This is the pool.</p>
<p>She also wants to know whether the slips upstairs were right. The counter had noted, &ldquo;Returned,&rdquo; for 200 folders in the last month. She goes along the shelf and counts. 197. Three are missing, although each of them had a tick. Somebody had written &ldquo;returned&rdquo; when the reader put the folder on the counter, and then somebody else had taken it with them to read. In the evening one now counts once.</p>
<p>And one afternoon she makes a mistake that she will not forget. She wanted to throw away the test slips and told Emil, &ldquo;Everything from this box can go.&rdquo; It was the wrong box. Since then there has been a rule: nobody clears anything out without first saying aloud how many pieces it is. &ldquo;How many?&rdquo; &ldquo;Eleven.&rdquo; &ldquo;It should be thirty. Stop.&rdquo; In SQL this means: first a SELECT count with the same condition, and only then the DELETE.</p>
<p>The second person at the counter was never hired.</p>
<h3>A wrong belief</h3>
<p>&ldquo;If the database answers in 1 ms, it is fast enough.&rdquo; It says 1 ms with six products in the table. In the real shop there are two million. A question without an index takes ten times as long with ten times as many rows. In your test everything is wonderful, and in the real system it takes 40 seconds. So the first question about every database test is not, &ldquo;How fast?&rdquo; but, &ldquo;How many rows were in it?&rdquo; Fill the table with as many as there will be in two years&rsquo; time before you believe any number.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take the animation and find out by trying: 8 users, a question takes 50 ms, and nobody is to wait for longer than 100 ms altogether. What is the smallest pool that is enough? Calculate it on paper first, with the waves.</p>
<p>After that build the plan with H2. In the setUp group put in not six but 100,000 products, with a small script or with a clever INSERT. Then ask for one by its number and one by its name. Which one becomes slower? Then create an index on the name and ask again.</p>
{recap([
    '<b>Driver</b>: copy the jar into lib and restart JMeter.',
    '<b>JDBC Connection Configuration</b>: pool name, URL, driver class, Max Number of Connections 0.',
    '<b>JDBC Request</b>: Select, Update, Prepared types with ? values and types, no trailing semicolon.',
    '<b>Variables</b>: name_# rows, name_1 values, Result Variable Name for Groovy.',
    '<b>Read numbers well</b>: latency includes waiting for a connection.'],
    'Run 1: command line runs.')}
{files('Two tasks: rows into variables, and the pool wait.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Where does a database driver jar go?', ['bin', 'lib, then restart JMeter', 'The test plan', 'The home folder'], 1, 'lib.', 'Jars load at start up.')
K.quiz('e', 'Which element holds the database URL and driver class?', ['JDBC Request', 'JDBC Connection Configuration', 'HTTP Request Defaults', 'CSV Data Set'], 1, 'Config.', 'Named by its pool variable.')
K.quiz('e', 'The query type for INSERT is', ['Select Statement', 'Update Statement', 'Commit', 'Callable Statement'], 1, 'Update.', 'Also for DELETE and CREATE.')
K.quiz('m', 'Variable Names pid,pname. SELECT returns 3 rows. pid_# is', ['1', '3', '0', 'pid'], 1, 'Row count.', 'The real run logged 3.')
K.quiz('m', 'What advice does the manual give for Max Number of Connections?', ['100', '0 in most cases, one connection per thread', 'Same as loops', '1'], 1, '0.', 'Shared pools make threads wait.')
K.quiz('m', 'A query has two ? marks. Parameter values must have', ['One value', 'Two values, and two types', 'No values', 'Any number'], 1, 'One per ?.', 'Comma separated.')
K.quiz('m', 'Why prefer Prepared statements?', ['They look nicer', 'The plan is reused and values cannot break the SQL, like real apps', 'They skip the database', 'They need no driver'], 1, 'Real and safe.', 'Real applications use them.')
K.quiz('h', 'A JDBC Request AutoCommit(false), then INSERT, then Rollback, all on a pool with Auto Commit True. Result?', ['The insert is undone', 'The insert stays, because the pool turns auto commit back on when the connection is returned', 'An error', 'The table is dropped'], 1, 'Pool reset.', 'The real run counted 7. Use a pool with Auto Commit False for transactions.')
K.quiz('h', 'Latency high, the database logs show 5 ms queries. Likely?', ['Network down', 'Threads waiting for a pooled connection', 'Wrong driver', 'Too many assertions'], 1, 'Pool wait.', 'Latency is the time to get a connection.')
K.quiz('h', 'ClassNotFoundException: org.postgresql.Driver. Fix?', ['Change the URL', 'Put the PostgreSQL jar in lib and restart JMeter', 'Add a timer', 'Use more threads'], 1, 'Driver missing.', 'Then restart.')
K.quiz('x', 'Interview: how would you prove a new index helps?', ['Ask the DBA', 'Run the same JDBC load with production size data before and after, compare percentiles and throughput', 'Run one query once', 'Check the CPU only'], 1, 'Before and after.', 'Same load, same data, one change.')

K.calc('e', '3 users, 3 loops, one sale each loop. Stock 500 at start. End stock?', '491', 'Subtract sales.', ['3 &times; 3 = 9 sales.', '500 - 9.', eq('491')], check=491)
K.calc('e', 'Variable Names a,,c and 4 rows. How many row value variables?', '8', 'Two named columns.', ['a_1..a_4 and c_1..c_4.', '4 + 4.', eq('8, plus a_# and c_#')], check=8)
K.calc('m', '6 threads, pool 2, query 40 ms, all at once. Waves?', '3', 'Divide and round up.', ['6 / 2.', '= 3.', eq('3 waves')], check=3)
K.calc('m', 'Same. Average time per thread in ms?', '80', 'Waves 40, 80, 120.', ['Two threads each at 40, 80, 120.', '(40 + 80 + 120) / 3.', eq('80 ms')], check=80)
K.calc('h', 'A query takes 8 ms and the database has 16 cores free for it. Max queries per second, roughly?', '2000', 'Cores over time.', ['One core: 1000 / 8 = 125 per second.', '&times; 16.', eq('about 2,000 per second')], check=2000)
K.calc('h', 'An index cuts the query from 120 ms to 6 ms. How many times faster?', '20', 'Divide.', ['120 / 6.', '= 20.', eq('20 times')], check=20)

K.assign('vars', 'e', 'Rows into variables',
         '<p>Write <code>to_vars(names, rows)</code>. names is a list of variable names, where an empty string skips that column. rows is a list of tuples. Return a dictionary with <code>name_#</code> and <code>name_1</code>, <code>name_2</code> and so on, all as text.</p>',
         '''
def to_vars(names, rows):
    # your code here
    pass
''', [('to_vars(["a", "", "c"], [(1, 2, 3), (4, 5, 6)])', {'a_#': '2', 'a_1': '1', 'a_2': '4', 'c_#': '2', 'c_1': '3', 'c_2': '6'}), ('to_vars(["x"], [])', {'x_#': '0'})],
         '''
def to_vars(names, rows):
    out = {}
    for col, name in enumerate(names):
        if not name:
            continue
        out[f"{name}_#"] = str(len(rows))
        for r, row in enumerate(rows, 1):
            out[f"{name}_{r}"] = str(row[col])
    return out
''', 'One column per name.', '<p>Exactly the rule from the JDBC Request reference.</p>')
K.assign('wait', 'm', 'Pool wait',
         '<p>Write <code>average_ms(threads, size, query_ms)</code>. All threads ask at once. size 0 means one connection per thread. Return the average time a thread sees, waiting plus query.</p>',
         '''
def average_ms(threads, size, query_ms):
    # your code here
    pass
''', [('average_ms(6, 2, 40)', 80.0), ('average_ms(4, 0, 40)', 40.0), ('average_ms(3, 1, 10)', 20.0)],
         '''
def average_ms(threads, size, query_ms):
    size = threads if size == 0 else min(size, threads)
    times = [(i // size) * query_ms + query_ms for i in range(threads)]
    return sum(times) / threads
''', 'Waves of size threads.', '<p>Pool 0 means nobody waits.</p>')

K.must('Driver', 'Jar in lib, restart JMeter. Driver class and URL per database. ClassNotFoundException means the jar is missing.')
K.must('Connection', 'JDBC Connection Configuration: pool name, URL, class, user, password from properties, Max Number of Connections 0.')
K.must('Request', 'Select, Update, Prepared Select and Update with ? values and types, Callable, Commit, Rollback, AutoCommit. No trailing semicolon.')
K.must('Variables', 'Variable Names give name_# and name_n. Result Variable Name gives a list of row maps.')
K.must('Numbers', 'Latency includes waiting for a connection. Test with production sized data in a test environment only.')

T = K.topic(
    slug='jm-jdbc', topic='jm-jdbc', step=(2, 'Scripting and other protocols', 'jm-d2', 'Script with Groovy, test REST APIs with JSON and auth, and test a database with JDBC.', 'Data and scripting'),
    title='Database testing with JDBC', short='JDBC', badge='2.3', minutes=40,
    lead='Install a driver, set up the JDBC Connection Configuration, run Select, Update and Prepared statements, turn rows into variables, use transactions, and read pool waits correctly, with a real run on H2.',
    desc='JMeter JDBC Request, JDBC Connection Configuration, database driver jar, lib folder, MySQL, PostgreSQL, SQL Server, Oracle, H2, Prepared Statement, parameter types, Variable Names, Result Variable Name, Commit, Rollback, connection pool, Max Number of Connections',
    summary='Load and check a database directly with JDBC, from driver install to pool tuning.',
    keywords=['JDBC', 'database', 'Prepared Statement', 'connection pool', 'H2'],
    recap='<p>Put the driver in lib, give each thread its own connection, use prepared statements like the real app, and read latency as connection wait plus query time.</p>',
    added='2026-12-03')
