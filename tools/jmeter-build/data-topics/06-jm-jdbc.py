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
{talk('Behind most slow pages sits a slow database query. When the checkout of a shopping site gets slow on a sale day, the cause is often one query that reads too many rows, or a table that is locked by many writers. JMeter can talk to a database directly with JDBC, the standard Java way to connect to databases. That lets you load the database alone, without the web layer, to find out how many queries per second it can take, whether an index helps, and how many connections the application really needs.')}
{table(['Use', 'Example'], [
    ['Load the database alone', '500 product searches per second straight to PostgreSQL'],
    ['Prepare test data', 'Insert 1,000 users in a setUp Thread Group'],
    ['Check what the app saved', 'After an order call, SELECT the order row and assert its status'],
    ['Clean up', 'Delete test orders in a tearDown Thread Group'],
    ['Compare before and after', 'Same query load with and without a new index']])}
{note('Load a database only in a test environment the team owns, never production. A heavy query run can lock tables real customers need.', 'warn')}
''', kw=['JDBC', 'database testing', 'slow query', 'index', 'test data'])

K.lesson('setup', 'Set up the driver and the connection', f'''
{talk('JMeter does not ship database drivers. Each database has its own driver jar. Download it, copy it into the lib folder of JMeter, and restart JMeter so it can see the new jar. Then add one JDBC Connection Configuration. Give the pool a variable name, like shopdb, and every JDBC Request names the same pool. This chapter uses H2, a small database written in Java that can run in memory inside JMeter itself, so you can practise with no database server at all.')}
{steps('Add a database driver, step by step', [
    'Find the driver jar of your database. For practice, download <b>h2-2.2.224.jar</b> from Maven Central (group com.h2database, artifact h2).',
    'Copy the jar into <code>apache-jmeter-5.6.3/lib</code>. On Windows that is for example <code>C:\\jmeter\\lib</code>, on macOS and Linux <code>~/apache-jmeter-5.6.3/lib</code>.',
    'Close JMeter fully and start it again. Jars are only read at start up.',
    'Right click the Test Plan, <b>Add, Config Element, JDBC Connection Configuration</b>.',
    'Variable Name for created pool: <b>shopdb</b>. Max Number of Connections: <b>0</b>.',
    'Database URL: <code>jdbc:h2:mem:shop;DB_CLOSE_DELAY=-1</code>. JDBC Driver class: <code>org.h2.Driver</code>. Username and Password empty for H2 in memory.',
    'Add a <b>JDBC Request</b> sampler, Variable Name of Pool <b>shopdb</b>, and a query. Run it with View Results Tree.'])}
{term(['$ cp ~/Downloads/h2-2.2.224.jar ~/apache-jmeter-5.6.3/lib/', '$ ls ~/apache-jmeter-5.6.3/lib | grep h2', 'h2-2.2.224.jar'], 'Linux and macOS')}
{table(['Database', 'Driver class', 'Database URL example'], [
    ['MySQL (Connector/J 8 and later)', '<code>com.mysql.cj.jdbc.Driver</code>', '<code>jdbc:mysql://localhost:3306/shop</code>'],
    ['PostgreSQL', '<code>org.postgresql.Driver</code>', '<code>jdbc:postgresql://localhost:5432/shop</code>'],
    ['Microsoft SQL Server', '<code>com.microsoft.sqlserver.jdbc.SQLServerDriver</code>', '<code>jdbc:sqlserver://localhost:1433;databaseName=shop</code>'],
    ['Oracle', '<code>oracle.jdbc.OracleDriver</code>', '<code>jdbc:oracle:thin:@localhost:1521/ORCLPDB1</code>'],
    ['H2 in memory', '<code>org.h2.Driver</code>', '<code>jdbc:h2:mem:shop;DB_CLOSE_DELAY=-1</code>']])}
{cfg('JDBC Connection Configuration', [
    ('Variable Name for created pool', 'shopdb', 'Every JDBC Request uses this name'),
    ('Max Number of Connections', '0', 'The manual advises 0: each thread gets its own single connection'),
    ('Max Wait (ms)', '10000', 'Error when no connection comes in this time'),
    ('Auto Commit', 'True', 'Each statement is saved at once. Set False on a pool used for transactions'),
    ('Validation Query', 'empty', 'Empty uses the driver isValid(). Oracle may need select 1 from dual'),
    ('Preinit Pool', 'False', 'True opens connections at start, so the first queries are not slower'),
    ('Database URL, Driver class, Username, Password', 'see the table', 'Pass the password with ${__P(dbpass)}')])}
{gotcha('ClassNotFoundException for the driver means the jar is not in lib, or JMeter was not restarted after you copied it.')}
''', kw=['JDBC driver', 'lib folder', 'JDBC Connection Configuration', 'pool name', 'Max Number of Connections', 'H2', 'driver class', 'database URL'])

K.lesson('request', 'The JDBC Request in detail', f'''
{talk('The JDBC Request runs one SQL statement. Pick the query type: Select for reading, Update for insert, update, delete and table changes, and the Prepared types when the query has question marks for values. Prepared statements are what real applications use: the database plans the query once and reuses it, and values can never break the SQL. Variable Names turn the result into JMeter variables: for each name you get name underscore hash with the number of rows, and name underscore 1, name underscore 2 for each row. Result Variable Name stores all rows as one object for Groovy.')}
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
{run('rows')}
{table(['Query type', 'Use it for', 'Answer in Response data'], [
    ['Select Statement', 'SELECT with fixed text', 'Column names, then one row per line, tab separated'],
    ['Prepared Select Statement', 'SELECT with ? values', 'Same as Select'],
    ['Update Statement', 'INSERT, UPDATE, DELETE, CREATE', '<code>6 updates</code>'],
    ['Prepared Update Statement', 'INSERT, UPDATE, DELETE with ? values', '<code>1 updates.</code>'],
    ['Callable Statement', 'Stored procedures', 'OUT values into Variable Names'],
    ['AutoCommit(false), Commit, Rollback, AutoCommit(true)', 'Change the state of the connection', 'The SQL text is ignored']])}
{gotcha('For a real transaction, use a JDBC Connection Configuration with Auto Commit set to False, then end with a Commit or Rollback request. An AutoCommit(false) request on an auto commit pool does not last to the next request. The real run below shows both.')}
''', kw=['JDBC Request', 'Prepared Statement', 'Parameter values', 'Parameter types', 'Variable Names', 'Result Variable Name', 'Commit', 'Rollback'])

K.lesson('real', 'A real run: a database test in JMeter', f'''
{talk('This plan runs inside JMeter against an in memory H2 database. The setUp group creates a products table and adds six rows. Then it shows a trap we found while building this chapter: a JDBC Request of type AutoCommit false on a pool whose Auto Commit is True does not last, because the connection goes back to the pool after each request and the pool turns auto commit on again. So the Rollback undoes nothing and row 98 stays, and the count is seven. The right way is a second pool with Auto Commit set to False: there the Rollback really removes row 99 and the count is six again. Three users run three loops: a Select for cheap products into variables, a Prepared Select for a random product, and a Prepared Update that sells one Blue Pen. The tearDown group checks the stock: 500 minus 9 sales must be 491. The log under the table shows the variables each JDBC Request made.')}
{jplan('jdbc', 'Products table in H2: setUp, load and check', DB, notes=[
    ('Add 6 products', 'Update Statement. Response is 6 updates.'),
    ('Trap: AutoCommit(false) on an auto commit pool', 'Row 98 survives the Rollback. The count is 7, so the plan deletes it by hand.'),
    ('Right way: a pool with Auto Commit False', 'The txdb pool keeps the transaction open. Rollback removes row 99. The count is 6.'),
    ('Cheap products', 'Variable Names pid,pname give pid_# = 3 and pname_1 = Blue Pen.'),
    ('Product by id', 'Prepared Select with ? = ${__Random(1,6)} of type INTEGER. Result Variable Name rows.'),
    ('Buy one Blue Pen', 'Prepared Update. 3 users &times; 3 loops = 9 sales.'),
    ('Stock of Blue Pen', 'tearDown asserts 491.')])}
{note('H2 answers column names in capitals, like NAME and STOCK, so the rows object shows STOCK:500. Other databases keep the case you wrote. Variable Names do not care, because they follow the column order.', 'tip')}
''', kw=['real run', 'H2 in memory', 'setUp data', 'rollback', 'tearDown check'])

K.lesson('pool', 'Connection pools and what the numbers mean', f'''
{talk('The JMeter manual gives one clear tip: set Max Number of Connections to 0 in most cases. Then each thread has its own connection, like each real application server process would. If you set a shared pool smaller than the number of threads, threads queue for a free connection, and JMeter counts that wait in the latency, so the database looks slow when only the pool is small. Try it in the animation: six threads and a pool of two make three waves, and the average time doubles.')}
{viz('jmpool')}
{run('pool')}
{table(['You see', 'Likely cause'], [
    ['High latency, short query time in the database logs', 'Threads waiting for a pooled connection'],
    ['Errors: Cannot get a connection, pool exhausted', 'Pool max smaller than threads and Max Wait too short'],
    ['First samples slow, then fast', 'Connections opened on first use. Tick Preinit Pool'],
    ['One query slow at every load', 'Missing index or a full table scan. Ask for the query plan'],
    ['Times grow as data grows', 'Test with production sized data, not ten rows']])}
{deep('Why not test the database only through the website', '<p>Through the website you see the total. Straight to the database you see the database part alone. When the page takes 900 ms and the same query takes 850 ms alone, you know where to look. Both views are useful, and good teams keep a small JDBC plan for the five heaviest queries next to the web test.</p>')}
''', kw=['connection pool', 'pool exhausted', 'latency', 'Preinit Pool', 'index', 'query plan'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner runs one SELECT through JMeter. A student sets up drivers and pools, uses prepared statements, and reads results into variables. A professional prepares and cleans data in setUp and tearDown, checks what the application saved, and reads pool and latency numbers correctly. An expert loads the heaviest queries alone with real data sizes and works with the database team on indexes and plans.')}
{ladder(
    '<p>A driver in lib, one JDBC Connection Configuration and one SELECT.</p>',
    '<p>Prepared statements with parameter types, Variable Names, Result Variable Name, transactions.</p>',
    '<p>setUp and tearDown data, assertions on saved rows, pool max 0, passwords from properties.</p>',
    '<p>Heaviest queries alone at production data size, query plans and index checks with the DBA.</p>')}
{grow('Run a SELECT against H2.', 'Turn results into variables and use them in the next request.', 'Prove an index helps with a before and after run.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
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
