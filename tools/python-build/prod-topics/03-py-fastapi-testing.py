# Production web backends 1.3: testing an async FastAPI app on a real PostgreSQL 16. Checked against the FastAPI
# 0.168.4 docs (async tests, dependency overrides, lifespan), the pytest 9.2.0 and pytest-asyncio 1.5.0 docs, the
# SQLAlchemy 2.1.10 docs (joining a session into an external transaction) and real pytest runs.
# All programs run on the build machine, see tools/python-build/PROD.md.
import os

from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, setup, lab
from coreaikit import versus, recap, src
from pykit import chapter, server, local, lc, leet, files, leet_items, show, fill, lines, spread

chapter('py-fastapi-testing')
K = Kit()
HERE = os.path.dirname(os.path.abspath(__file__))


def SRC(key):
    return open(os.path.join(HERE, 'src', key + '.py'), encoding='utf-8').read()


for key in ('test_sqlite_lies', 'test_first', 'test_loops', 'test_leak', 'savepoint_trace', 'test_fakes', 'test_real_db', 'test_beyond', 'test_speed'):
    K.code(key, SRC(key), long=True)

K.lesson('real', 'Why tests need the real database', fill('''
[[src]]
<p>A pilot trains in a simulator. The simulator is good because it is strict: a wrong landing breaks the wheels there too. Now imagine a cheap simulator that forgives everything. You may land with the wheels up, and the screen says well done. Hours in that machine are worse than no training, because they teach you to trust something that will fail on the first real day.</p>
<p>A test database can be that kind of simulator. Many projects run PostgreSQL in production and SQLite in their tests. SQLite is a complete database in one small library. It needs no server and can live in memory, so the tests start at once. The models are the same, SQLAlchemy speaks to both, and all tests are green.</p>
<p>The picture fails in one point. A bad simulator is usually known to be bad. SQLite is excellent software, and for a phone app it is the right choice. The problem is only that it is a different database with different rules, and your tests check your code against the wrong rules.</p>
<h3>What a test is for</h3>
<p>A <b>test</b> is a small program that calls your code and checks the result. You run all of them before each change goes live. Their value is a promise: if they are green, the change will work in production. Each difference between the test and production makes the promise weaker. You cannot remove all differences. You do not have the traffic, and you do not want the real customers in your test. But some differences are free to remove, and the kind of database is one of them.</p>
<p>In chapter 1.2 much of the safety was in the database. A foreign key refused a book without an author. A rule refused a negative stock. A row lock stopped the double sale. If the test database ignores these things, the most important part of your service is never tested.</p>
<h3>Five checks, two databases</h3>
<p>The next program defines two tables and runs five small checks, first on SQLite in memory and then on PostgreSQL. It stores a name that is longer than the column allows. It adds a book for an author who does not exist. It puts the word many into a column for whole numbers. It searches with a pattern in small letters for a name that begins with a capital. And it asks for a row lock. Decide for each one what a careful database should do, then look.</p>
[[prog]]
[[notes]]
<p>PostgreSQL refused the first three. The name was too long for <code>String(10)</code>, the author 999 does not exist, and many is not a number. SQLite stored all three without a word. A test that says "a wrong author gives a 409" would fail on SQLite although the code is right, so somebody would change the test. A test with a name of 17 letters would pass there and the same request would be a 500 in production.</p>
<p>Line four is more dangerous, because both databases answer without an error, and the answers differ. In SQLite the pattern <code>herb%</code> finds Herbert, since LIKE ignores capital letters for plain English letters. PostgreSQL finds nothing. A search that works in every test returns an empty page for your customers. The right tool in PostgreSQL is <code>ilike</code>.</p>
<p>Line five is about the lock. SQLite has no <code>FOR UPDATE</code>. SQLAlchemy leaves the words out when it writes SQL for SQLite, and it gives no warning. All code from the lesson about lost updates would look tested, and nothing of it would be.</p>
<h3>Why SQLite behaves like this</h3>
<p>These are decisions, not mistakes. SQLite checks foreign keys only if each connection asks for it, so that old files keep working. It lets a column hold any type unless the table is declared STRICT. The length in <code>VARCHAR(10)</code> is accepted and ignored. And a SQLite file has one writer at a time, so row locks would have no purpose. You can switch on some of this strictness. You cannot switch on arrays, JSONB operators, <code>SKIP LOCKED</code> or the error codes of PostgreSQL.</p>
<h3>What a real database costs</h3>
<p>The argument for SQLite was speed and comfort. Both have become weak. A container with PostgreSQL starts with one command and keeps running while you work. The tests in this chapter take a few milliseconds each on a real server. The last lesson measures exactly which ways of cleaning up are fast and which are not.</p>
<p>There is a fair case for tests without any database. A function that works out a discount should be tested by calling it with numbers. Such <b>unit tests</b> are the fastest of all, and they need no fixture. Put your rules into plain functions where you can, and test those in great number. Then test the endpoints with the real database in smaller number. A <b>mock</b> of the session, an object that only pretends to be one, is the worst of both. It tests that your code calls the methods that you wrote down, and it knows nothing about SQL.</p>
<p>What if a team already has 800 tests on SQLite. Do not rewrite them at once. Change only the address of the database and count how many turn red. Each red one falls into one of two groups: the test was sloppy, or the code has a bug that was hidden until today. The second group is the reward for the work, and it is rarely empty.</p>
<h3>How to notice the problem in your project</h3>
<p>Look at the bug reports of the last months. For each one ask whether the tests could have caught it, and why they did not. If you often read IntegrityError, invalid input syntax or could not obtain lock in the production log while the tests were green, the tests run on the wrong simulator. A quick look also helps: search the tests for the word sqlite.</p>
<p>A common belief says that one should test against the simplest thing that works. The simplest thing that works <em>like production</em> is the useful rule. Use the same database and the same main version, 16 in both places and not 16 here and 14 there.</p>
<p>So the rest of this chapter has one goal: tests that use a real PostgreSQL, start from a clean state every time, and are still fast enough that you like to run them.</p>
''', src=src('FastAPI 0.168.4, pytest 9.2.0, pytest-asyncio 1.5.0 and SQLAlchemy 2.1.10 documentation, and real runs on PostgreSQL 16.16. The basics of pytest are in the chapter <a href="py-testing.html">Testing</a> of this subject.'),
    prog=server('test_sqlite_lies', 'It runs the same checks on SQLite in memory and on PostgreSQL.', needs=('pg',)),
    notes=lines(SRC('test_sqlite_lies'), [
        ('name: Mapped[str] = mapped_column(String(10))', 'At most 10 characters. PostgreSQL checks it, SQLite does not.'),
        ('async with engine.begin() as conn', 'A transaction for each check. If the check fails, the transaction is rolled back and the next one starts fresh.'),
        ('except DBAPIError as error', 'SQLAlchemy puts its own error around the one of the driver. orig is the inner one.'),
        ('query.compile(conn.engine)', 'Turns the query into the SQL text for this database, without sending it.'),
        ('"sqlite+aiosqlite:///:memory:"', 'A SQLite database that lives in memory and is gone afterwards.')])),
    kw=['SQLite', 'PostgreSQL', 'foreign key', 'STRICT', 'ilike', 'unit test', 'integration test', 'mock', 'FOR UPDATE', 'aiosqlite'])

K.lesson('first', 'The first async tests, and one event loop', fill('''
<p>A theatre group rehearses before the first night. They do not sell tickets or open the doors, and there is no audience. But the lights are switched on and the props are laid out, because without those the play cannot run. Rehearsal means: everything that the actors need is there, and everything that only the public needs is left out.</p>
<p>Testing an API works the same way. The network, the port and the server process are for the public. We can leave them out and hand a request directly to the app. The database pool and the settings are needed by the actors, so they must be opened as in a real start. A first test usually goes wrong exactly there: somebody left out the doors and the lights together.</p>
<h3>A client without a network</h3>
<p>A FastAPI app is a callable object. The server, uvicorn, calls it for each request with a description of the request and gets the answer in pieces. This agreement between server and app is named <b>ASGI</b>. A test can play the part of the server. <code>httpx.ASGITransport(app=app)</code> does that for the HTTP client httpx: it looks like a network to the client, and in truth it calls your app in the same process. The address <code>http://test</code> is made up, nobody looks it up.</p>
<p>You may know the <code>TestClient</code> from the FastAPI tutorial. It is meant for tests written with plain <code>def</code>, and it runs the app in an event loop of its own on another thread. That is fine for an app without a database. As soon as the test itself wants to use an async session, there would be two loops, and database connections cannot move from one to another. So in this chapter the tests are <code>async def</code> and use <code>httpx.AsyncClient</code>.</p>
<p>pytest itself does not know how to run an <code>async def</code> test. The plugin <b>pytest-asyncio</b> starts an event loop and runs the test in it. With <code>asyncio_mode = auto</code> in the settings every async test and fixture is picked up without a mark on each.</p>
<h3>The lights: running the lifespan</h3>
<p>The transport hands over requests and nothing else. It does not send the start signal, so the code before <code>yield</code> in your lifespan never runs. The documentation of FastAPI recommends the small package <code>asgi-lifespan</code>. Its <code>LifespanManager(app)</code> sends the start signal, waits until the app is ready, and sends the stop signal at the end. The next program writes a tiny app, runs one test without it, and then four tests with it. The last test is wrong on purpose.</p>
[[prog]]
[[notes]]
<p>The first run failed with <code>'State' object has no attribute 'gate'</code>. The lock should have been put there at the start, and there was no start. When you see an AttributeError on <code>app.state</code> in a test and not in the running app, think of the lifespan first.</p>
<p>In the second run three tests passed. Look at <code>test_a_bug_becomes_a_500</code>. The endpoint divides by zero. Normally the transport hands such an error straight to your test, which is what you want most of the time, because you see the real line that failed. With <code>raise_app_exceptions=False</code> the client gets the answer that a customer would get, and you can check that it is a proper 500. Choose per client which of the two you need.</p>
<p>The fourth test shows why plain <code>assert</code> is enough in pytest. It rewrites the assert so that both sides are printed: price 12 on the left, 15 on the right. You do not need special functions for comparing. Compare the whole answer in one line, as here, and an unexpected extra field is found as well.</p>
<h3>Two tests, two loops, one error</h3>
<p>Sooner or later everybody meets a message about a different loop. It is worth causing it once on purpose. By default pytest-asyncio gives every test a new event loop, so that tests cannot disturb each other. An engine keeps connections open in its pool, and an asyncpg connection belongs to the loop in which it was opened. Test one opens a connection and puts it back. Test two, in a new loop, takes it out of the pool.</p>
[[loops]]
<p>In the first half two loops were used, and the second test failed with "attached to a different loop". Nothing is wrong with that test. Run alone it passes, and if you change the order, the other one fails. With both scopes set to <code>session</code> there is a single loop for the whole run, and both pass. A <b>scope</b> says how long something lives, and session means here: from the first test to the last. It has nothing to do with a database session.</p>
[[ini]]
<p>Put these lines into <code>pyproject.toml</code> and the problem is gone. You need both loop settings. One is for fixtures and one for tests, and if they differ, the engine is made in one loop and used in the other.</p>
<p>You could also keep a loop per test and build a new engine in every test. That is the safest separation, and it costs a new connection each time, several milliseconds on a near server and more if the connection is encrypted. One loop and one engine is the better trade for a web service. The price is discipline: nothing that belongs to a single test may be stored on the engine or on the app.</p>
<h3>What this kind of test does not see</h3>
<p>Without a network there are things you do not test: the port, uvicorn, the reverse proxy, HTTPS, a client that goes away in the middle. Those are few, and one or two checks against the deployed service cover them. After each deploy, call the readiness address from chapter 1.1 and one real endpoint. This is called a smoke test.</p>
<p>One loop for all tests has a price too. A test that starts a background task and forgets it leaves the task running into the next test. If you see output or errors from a test that is over, look for a task that nobody awaited.</p>
<p>Some people start a real server in a second process for all tests, because it feels more real. It is slower, errors arrive as a bare 500 without the line that failed, and the trick of the next lesson, sharing one transaction between test and app, becomes impossible.</p>
<p>The rehearsal is set up now: a client without a network, the lifespan around all tests, one event loop. What is missing is a clean stage before each scene.</p>
''', prog=local('test_first', 'It writes a small app with its tests into a folder and starts the real pytest twice.'),
    notes=lines(SRC('test_first'), [
        ('app.state.gate = asyncio.Lock()', 'Made at the start, like a pool. Without the lifespan it does not exist.'),
        ('httpx.ASGITransport(app=app)', 'Calls the app directly. No port is opened.'),
        ('@pytest.fixture(scope="session")', 'A fixture prepares something for tests. This one lives as long as the whole test run.'),
        ('async with LifespanManager(app) as manager', 'Runs the start, and after the last test the stop.'),
        ('yield manager.app', 'Use this app, so that everything made in the lifespan reaches the requests.'),
        ('raise_app_exceptions=False', 'An error in an endpoint becomes a 500 answer instead of an error in the test.')]),
    loops=server('test_loops', 'It runs the same three tests twice, with different settings.', needs=('pg',)),
    ini=show('pyproject.toml', '''[tool.pytest.ini_options]
asyncio_mode = "auto"
asyncio_default_fixture_loop_scope = "session"
asyncio_default_test_loop_scope = "session"
testpaths = ["tests"]''', {2: 'Every async test runs without a mark on it.', 3: 'Fixtures share one loop.', 4: 'Tests run in the same loop as the fixtures.'}, lang='toml')),
    kw=['pytest-asyncio', 'httpx', 'AsyncClient', 'ASGITransport', 'LifespanManager', 'TestClient', 'event loop', 'attached to a different loop', 'asyncio_mode', 'raise_app_exceptions'])

K.lesson('rollback', 'A clean database for every test, by never committing', fill('''
<p>In a cooking school twenty students use the same kitchen one after another. If each leaves a dirty pan, the tenth cannot cook. The school could build a new kitchen for each student. It could clean everything for ten minutes in between. Or it could cover the table with a sheet, let the student cook on it, and at the end pick up the four corners and carry all of it away in one move.</p>
<p>The sheet is a transaction. Whatever happens on it is gone with one word, ROLLBACK. The comparison has a gap: some things in PostgreSQL are not on the sheet. We come to them at the end of the lesson.</p>
<h3>What dirt does</h3>
<p>A test puts rows into tables. If they stay there, the next test starts with them. The program below runs three simple tests on one real table, once with a fixture that keeps the data and once with one that rolls back. A <b>fixture</b> is a function that prepares something for a test and cleans up after it. The part before <code>yield</code> prepares, the part after it cleans up, and the test receives what was yielded.</p>
[[leak]]
<p>Without the rollback two of three tests failed. The second test failed with an IntegrityError, since the book Dune was still there from the first test and the title must be unique. The third expected an empty table and found one row. Both tests are right. They were beaten by a test that ran earlier.</p>
<p>The mean part is that the first test passed. Run the second test alone on a new database and it passes too. Change the order and other tests fail. A test whose result depends on something other than the code is called <b>flaky</b>. A team with flaky tests learns to press the button again, and after a while nobody believes a red result, even when it is true.</p>
<h3>But the app commits</h3>
<p>The idea is simple: begin a transaction before the test and roll it back after it. The difficulty is that the code we test calls <code>commit()</code>. A commit would end our transaction and make everything permanent.</p>
<p>PostgreSQL has a feature that helps. Inside a transaction you can set a <b>savepoint</b>, a mark to which you can return. <code>SAVEPOINT a</code> sets it, <code>ROLLBACK TO SAVEPOINT a</code> undoes everything since the mark, and <code>RELEASE SAVEPOINT a</code> forgets the mark and keeps the changes, still inside the outer transaction. It is a small transaction in a big one.</p>
<p>SQLAlchemy can use this for us. We give the session a connection on which a transaction is already open, and say <code>join_transaction_mode="create_savepoint"</code>. From then on a <code>commit()</code> of this session only releases a savepoint. The app believes that it has committed. The next program prints every statement.</p>
[[trace]]
<p>Follow the numbers. In step 1 the fixture sends BEGIN. In step 2 the app inserts a book and commits, and what really goes out is SAVEPOINT, INSERT, RELEASE. In step 3 the test sees one row, while a second connection sees none. That second connection is the rest of the world, and for it nothing has happened.</p>
<p>Step 4 matters as well. The app adds another book, fails, and rolls back. Only the part since the last savepoint is undone, so the first book is still there, exactly as it would be in production after one good and one failed request. In step 5 the fixture sends the real ROLLBACK, and step 6 counts zero rows.</p>
<h3>Watch it over several tests</h3>
<p>The animation runs several tests in a row and shows the committed rows on the left and the statements on the right. Switch the rollback off and watch from which test on the results become wrong. Then switch the commit of the app off too, and see that the outcome of the run stays the same.</p>
[[viz]]
<p>With the rollback on, every test began with zero committed rows. With it off, only the first test passed, no matter how many followed. The commit of the app made no difference in either case. It is the last word of the fixture that decides.</p>
<h3>The fixture to copy</h3>
[[fixture]]
<p>The connection is opened first and the session is bound to it, not to the engine. If the session took its own connection from the pool, it would be outside our transaction. The order at the end also matters: close the session, then roll back, then the connection returns to the pool.</p>
<h3>What is not on the sheet</h3>
<p>Sequences are not. A <b>sequence</b> is the counter from which PostgreSQL takes new ids, and it does not go back at a rollback. The first test creates author 1, the next one author 2. So never write <code>/books/1</code> in a test. Use the id of the object that you made.</p>
<p>The clock is also strange. <code>now()</code> in PostgreSQL returns the start time of the transaction. In your test everything runs in one transaction, so every row gets the same created_at, and a query that sorts by it has no fixed order. Give the times yourself in such a test, or use <code>clock_timestamp()</code>.</p>
<p>And everything outside the database is not covered: files, Redis, e-mails. The next lesson replaces those.</p>
<h3>Common wrong beliefs</h3>
<p>Some think that a rollback per test does not test the commit. There is some truth in it. The test and the app share one session, so a row that was only flushed is visible to the test, and an endpoint that forgot its commit looks healthy. You can close this gap with one line. Call <code>await session.rollback()</code> in the test after the request and then look at the table. What was committed is behind a released savepoint and survives. What was only flushed is gone, and the test turns red.</p>
<p>So the test owns the outer transaction, the app plays with savepoints inside it, and one ROLLBACK carries everything away.</p>
''', leak=server('test_leak', 'It runs the same three tests with and without a rollback.', needs=('pg',)),
    trace=server('savepoint_trace', 'It prints each SQL statement of the test connection.', needs=('pg',)),
    viz=viz('pytesttx'),
    fixture=show('tests/conftest.py, the central fixture', '''@pytest.fixture
async def session():
    async with engine.connect() as conn:
        outer = await conn.begin()
        s = AsyncSession(bind=conn, expire_on_commit=False,
                         join_transaction_mode="create_savepoint")
        yield s
        await s.close()
        await outer.rollback()''', {3: 'One connection for this test.', 4: 'The outer transaction, which will never be committed.', 6: 'A commit of the app now releases a savepoint.', 7: 'The test runs here.', 9: 'Everything the test did is gone, also after a failure.'})),
    kw=['fixture', 'rollback', 'SAVEPOINT', 'create_savepoint', 'join_transaction_mode', 'flaky test', 'test isolation', 'sequence', 'now()', 'IntegrityError'])

K.lesson('fakes', 'Replace what lies outside: dependency overrides', fill('''
<p>In a fire drill nobody lights a fire. The bell is real, the stairs are real, the people really walk. The fire and the fire brigade are replaced, the first because it is dangerous and the second because it has other work. If you replaced the stairs too, the drill would be easy and worthless.</p>
<p>A test has to make the same choice. The database is the stairs. The payment service, the e-mail service, the clock and the random number are the fire. They cost money, they are slow, they fail for reasons that are not yours, or they give another value each time. The art is to replace those and nothing more. One difference to the drill: a payment service has many ways to go wrong, and with a stand-in you can produce each of them on command, which no real service will do for you.</p>
<h3>The slot is already there</h3>
<p>How do you make the app use another payment client during a test. In many programs you would need to patch, which means to reach into a module from outside and exchange a name. That depends on how the module was imported and breaks when files move.</p>
<p>In FastAPI the endpoint says what it needs with <code>Depends(pay_http)</code>. FastAPI calls the function. Before it does, it looks into a dictionary on the app, <code>app.dependency_overrides</code>. If the function is a key there, the value is called instead. So a test writes one line into a dictionary, and the code of the app stays as it is. This is one of the best reasons to put things behind <code>Depends</code> at all.</p>
<p>It also works for dependencies of dependencies. If ten endpoints use <code>current_user</code>, and that uses <code>get_session</code>, you override <code>get_session</code> once and all ten work on the session of the test.</p>
<h3>A fake service with httpx.MockTransport</h3>
<p>You could write a class with a method <code>charge</code> that returns a fixed value. Then the lines that build the request, set the headers and read the answer would never run in a test, and these are the lines with the bugs. It is better to replace only the wire. <code>httpx.MockTransport(handler)</code> gives a real httpx client whose requests go to your function instead of the network. Your function receives the finished request and returns a response.</p>
[[prog]]
[[notes]]
<p>All six passed. The first test did more than look at the result. It checked what our service had <em>sent</em>: the address, the JSON body with 1200 cents, and the header Idempotency-Key. That header protects the customer from paying twice when a request is repeated. If somebody deletes the line, no answer changes and no user complains until the day of the first retry. The test finds it at once.</p>
<p>The next two tests are the ones people leave out. The card was declined, and the service gave no answer. In the third test no time was spent on waiting, because the fake raises the timeout at once. You could not test that with a real service, and it is exactly what will happen on a bad day.</p>
<p>In the fourth test the clock is a dependency, and the test sets it to half past three at night. The service has to refuse. The last line checks that no request was sent to the payment service. A test for something that must not happen is easy to forget.</p>
<h3>Logging in without a login</h3>
<p>Nearly every endpoint needs a user. Creating a user, logging in and carrying a token through each test would be slow and noisy. So the fixture <code>login</code> replaces <code>current_user</code> with a function that returns a user with the wanted role. Checking that a customer may not cancel an order takes two lines.</p>
<p>But if every test replaces the check, nobody tests the check. The last test therefore uses no stand-in. Without a token it expects 401, and with a valid token for a customer 403. Keep a few of those for each protected area. Their purpose is to prove that the door is really locked.</p>
<h3>Take the stand-ins away</h3>
<p>The dictionary belongs to the app, and the app lives as long as the test run. Step through the animation. Choose which stand-ins test A puts in place, and then see what happens in test B when nobody clears the dictionary.</p>
[[viz]]
<p>With the box switched off, test B was let in without a token. A test that should prove that strangers are refused has met a leftover user. It would be reported as a failure here. The opposite case is worse: a test that expects success passes only because of a leftover, and the real thing is broken. So set and clear always belong together, in one fixture, with the clear after <code>yield</code>, where it runs even if the test fails.</p>
<p>A word on names. People say stub for something that only returns a value, fake for something that works in a simple way, and mock for something that checks how it was called. Our FakePay does a little of each. The names matter less than the question behind them: what does this test still prove about the real code, now that this part is replaced.</p>
<h3>Where stand-ins lie</h3>
<p>A fake answers as you believe the service answers. If the service changes the field <code>id</code> to <code>charge_id</code>, your tests stay green and production breaks. No test in your repository can find that. Three things help. Copy real answers from the documentation or the test mode of the service into your fakes. Run a small set of tests against its test mode once a day, not before each merge. And let the client code check the shape of the answer with a Pydantic model, so that a change is an error with a clear message and not a strange None three functions later.</p>
<p>The common wrong belief is that more stand-ins make better isolated and therefore better tests. Each one removes a piece of reality. If you replaced your own repository classes and services as well, the tests would check only that the pieces are plugged together the way they are plugged together. Rename a method and forty tests fail, although nothing is broken.</p>
<p>Replace the things that you do not own. Keep the rest real, and test at least once what happens when the outside is slow, silent or says no.</p>
''', prog=local('test_fakes', 'It writes an app with a payment step and runs the real pytest. No request leaves the computer.'),
    notes=lines(SRC('test_fakes'), [
        ('async def pay_http():', 'The app gets its client from a dependency. This is the slot that the test uses.'),
        ('def now() -> datetime:', 'Even the clock is a dependency, so a test can set the time.'),
        ('except httpx.TimeoutException', 'No answer within two seconds becomes a 504 for our client.'),
        ('self.requests.append(request)', 'Keep what was sent, so that a test can look at it.'),
        ('if isinstance(self.answer, Exception)', 'The fake can also fail, as a real network does.'),
        ('transport=httpx.MockTransport(pay)', 'A real client with a fake wire.'),
        ('app.dependency_overrides.clear()', 'Runs after each test, passed or failed.'),
        ('assert pay.requests == []', 'Proves that nothing was sent.')]),
    viz=viz('pyoverride')),
    kw=['dependency_overrides', 'MockTransport', 'fake', 'mock', 'stand-in', 'payment', 'Idempotency-Key', 'timeout', 'clock', 'contract', 'current_user'])

K.lesson('suite', 'Factories, fixtures and a complete suite', fill('''
<p>A doctor who explains a broken arm does not begin with the patient&#39;s shoe size. She names what matters and leaves out the rest. If she listed forty facts, you would have to guess which one is important. A test is an explanation too. It says: a book with a stock of 1, somebody wants 5, the answer is 409. The title of the book, its author and its price do not matter, and the reader should see that they do not matter.</p>
<p>The database disagrees. It wants an author for each book and a title in each row. So something has to fill in the unimportant values. This helper is called a <b>factory</b>. The comparison ends where the doctor can stay silent about the shoe size: the factory must still choose a value, and it has to be one that cannot disturb.</p>
<h3>Why shared test data grows into a problem</h3>
<p>Many suites begin with a file of sample data that is loaded once: three authors, ten books, two users. At first this is practical. Then somebody needs a book without stock and changes book 4. Somebody else counts all books and writes 10 into a test. A year later nobody dares to touch the file, because every line is used by a test that you do not know. You read a test, and the reason for its result is in another file.</p>
<p>With a factory each test makes the few rows it needs and says only what is special.</p>
[[factory]]
<p>The <code>**over</code> at the end means: any value may be given by the caller, and the rest is a default. The titles are numbered, so two books never collide with a unique rule. If no author is given, the factory makes one. The <code>flush()</code> sends the INSERT and gives us the id. It is a flush and not a commit, since nothing needs to be final here.</p>
<h3>Fixtures that use each other</h3>
<p>A test names what it wants in its arguments. <code>async def test_sell(client, session, mailer)</code> asks for three fixtures. A fixture can ask for others in the same way. <code>client</code> needs <code>session</code> and <code>mailer</code>. pytest finds the order, builds each one at most once per test, and gives the same object to everybody. That is the trick that holds this suite together: the session in the test and the session in the app are the same object, so the test sees what the endpoint wrote.</p>
<p>How long a fixture lives is its scope. The default is function: new for each test. With <code>scope="session"</code> it is built once for the whole run. The animation shows both. Compare the count at the end when the tables are built once and when they are built for each test. Then let a test fail.</p>
[[viz]]
<p>With three tests and tables per run, seven things were built. With tables per test there were nine, and the tables are the expensive ones. The order of removal was always the reverse of the order of building. The failed test was cleaned up like the others. This is what makes the rollback reliable.</p>
<p>The rule for choosing is short. If a test can change it, the scope is function. If it is expensive and no test changes it, the scope is session. Tables are made once, their content is new for each test.</p>
<h3>The complete suite</h3>
<p>Here all parts come together: an app with models and two endpoints, the factories, the fixtures in <code>conftest.py</code>, and four test functions. pytest finds <code>conftest.py</code> by its name and offers its fixtures to all tests in that folder. The app also sends an e-mail after a sale. The real mailer raises an error in this program, so if a test ever reached it, you would know.</p>
[[prog]]
[[notes]]
<p>Six lines passed although there are four functions. <code>test_every_test_starts_empty</code> has a <code>parametrize</code> above it and runs three times, with 0, 1 and 3 books. The values stand in square brackets. Each run is a test of its own with its own transaction, and each one counted exactly the books that it had made. This is also a neat proof that nothing leaks from one test into the next.</p>
<p>The app really calls <code>commit()</code> after the sale. Still the last line of the output, which asks the database from a new process after the suite, says that 0 rows are left. All six took a small part of a second together, on a real server.</p>
<p>Look at the two tests about selling. The good case checks the status, the answer and the e-mail. The bad case checks the status and that <em>no</em> e-mail was sent. Asserting both the effect and the absence of the effect is what makes a test about a rule complete.</p>
<h3>What to test at an endpoint</h3>
[[table]]
<p>You do not need all rows for each endpoint. Take the first two always, the third for everything behind a login, and the others where the endpoint has such a rule. Input checks by Pydantic need no test of their own if you only use its standard types. A rule that you wrote yourself does.</p>
<h3>Costs and mistakes</h3>
<p>Factories can become too clever. If <code>make_order</code> creates a customer, an address, three books and a payment, a reader no longer sees what the test is about, and each test pays for rows it does not use. Keep them small, and let the test call two of them if it needs two things.</p>
<p>A frequent mistake is to load an object, call the endpoint and then check the old object. Because test and app share the session, <code>book.stock</code> does show the new value here. In a suite with two sessions it would not, and you would need <code>await session.refresh(book)</code>. When a value looks old, refresh before you doubt the code.</p>
<p>How do you know that a test is worth something. Break the code. Change the <code>&lt;</code> in the stock check to <code>&lt;=</code> and run the suite. If everything stays green, no test sells the last book. This takes a minute and tells you more than a coverage number, which only says that a line ran and not that anybody looked at the result.</p>
<p>The suite is now a set of small stories. Each names its special facts, gets the rest from a factory, and leaves an empty stage.</p>
''', factory=show('tests/factories.py', '''_n = itertools.count(1)

async def make_book(session, **over):
    if "author_id" not in over:
        over["author_id"] = (await make_author(session)).id
    book = Book(**{"title": f"Book {next(_n)}", "stock": 5, **over})
    session.add(book)
    await session.flush()
    return book''', {1: 'A counter, so that every title is new.', 5: 'A book needs an author. Make one if the test does not care.', 6: 'First the defaults, then what the test asked for. Later values win.', 8: 'Send the INSERT, get the id, commit nothing.'}),
    viz=viz('pyfixture'),
    prog=server('test_real_db', 'It writes the app and its tests into a folder and starts the real pytest.', needs=('pg',)),
    notes=lines(SRC('test_real_db'), [
        ('class Mailer:', 'The real one. Here it raises an error, so that no test can use it unnoticed.'),
        ('@pytest.fixture(scope="session", autouse=True)', 'Once per run, and without being named by a test.'),
        ('join_transaction_mode="create_savepoint")', 'The commit of the app stays inside the test transaction.'),
        ('async def same_session():', 'The override gives the app the session of the test.'),
        ('assert mailer.sent == [("ann@example.com"', 'The fake kept the message, so the test can read it.'),
        ('@pytest.mark.parametrize("n", [0, 1, 3])', 'One function, three tests.')]),
    table=table(['Question', 'Example'], [
        ['Does the normal case work?', 'sell 2 of 3, answer 200, 1 left, one e-mail'],
        ['Is each refusal right?', 'unknown book 404, too few books 409, and nothing changed'],
        ['Who may not do it?', 'no login 401, wrong role 403, a book of another customer 404'],
        ['What about the edge?', 'sell exactly the last book'],
        ['What if the outside fails?', 'payment is silent, answer 504, the stock is unchanged']])),
    kw=['factory', 'fixture', 'conftest.py', 'scope', 'parametrize', 'autouse', 'test data', 'coverage', 'edge case'])

K.lesson('beyond', 'What a rollback cannot test: races, migrations, queries', fill('''
<p>A swimming school can teach nearly everything in a small pool. Breathing, turning, diving for a ring. Two things it cannot teach there: waves, and what to do when many people swim at once. For those you go to the lake, with a teacher and a boat, and you go seldom, because it takes a whole day.</p>
<p>The rollback per test is the small pool. It is quick and clean, and almost all your tests belong there. This lesson is about the few that need the lake. They need real commits, several connections, or an empty database. They cost more, so you write few of them, but the errors they find are the most expensive ones. In one point software is kinder than a lake: you can clean it completely afterwards.</p>
<h3>Why a race does not fit into one transaction</h3>
<p>In chapter 1.2 ten customers bought from a stock of six and all ten succeeded. To test this you need several transactions at the same time, each with its own connection. In our fixture there is one connection and one transaction, and the whole app uses it. Two requests on one session at the same moment are not even allowed, as you saw: SQLAlchemy says that the session is already busy.</p>
<p>So such a test gets another fixture. It hands out the real session factory, lets everybody commit for real, and afterwards empties the tables with <code>TRUNCATE</code>. This statement removes all rows of a table at once, much faster than DELETE. <code>RESTART IDENTITY</code> also sets the counters for ids back to 1, and <code>CASCADE</code> includes tables that point to this one.</p>
<h3>Counting queries</h3>
<p>The second blind spot is N + 1. A page that sends 41 queries instead of 2 gives the right answer, so every ordinary test is green. The number has to be a part of the test. A fixture listens to the engine and writes down each statement, and the test checks the length of the list.</p>
<h3>Comparing models and migrations</h3>
<p>The third is quiet. Your tests make the tables with <code>create_all</code>, which reads the models. Production gets its tables from the migrations. If you add a column to the model and forget the migration, all tests pass, and the deploy fails on the first query. The cure is a test that starts with an empty database, runs all migrations, and asks Alembic whether it would still change something. If its list is empty, models and migrations agree.</p>
<p>The program has all three. The race is tested with two ways to sell, one of them wrong. The model has a column <code>isbn</code> that the migration does not know. So expect some red.</p>
[[prog]]
[[notes]]
<p>Two failed and two passed, as planned. The first failure says <code>assert (10, 2) == (3, 0)</code>. Ten buyers were told that they own the book, there were three copies, and the table says 2 are left. The same test with the single UPDATE passed with exactly 3 sold and 0 left. If a colleague later rewrites the endpoint in the simple way, this test turns red.</p>
<p>The page with 20 authors needed two queries, and the test holds it to that number. With a lazy load it would have been 21. Note <code>statements.clear()</code> after preparing the data. Without it you would count the INSERTs of the factory as well.</p>
<p>The last message is <code>['add_column book.isbn'] == []</code>. Alembic would still add the column, so the migration is missing. The message names it, and the repair takes a minute. In production the same mistake is an outage. In a real project this test calls <code>alembic upgrade head</code> on an empty database and then <code>alembic check</code>, a command that fails when autogenerate would find anything.</p>
<h3>A race test can be lucky</h3>
<p>Such a test has a weakness. A race happens only if the requests really overlap. Our naive function waits 20 ms between reading and writing, so the overlap is certain. Real code is faster, and a wrong version may pass now and then. Two things make the test sharper. Send enough requests at once, twenty and not two. And make sure that each has its own connection: with a pool of one, they run one after another, and the test is always green. That is why the engine in the program has <code>pool_size=10</code>.</p>
<p>A race test that is green proves little, and one that is red proves everything. So a red result that appears once in fifty runs must not be waved away as flaky. It is a real bug that shows itself rarely, and it will do the same in production.</p>
<p>There is also a second kind of race that no crowd of requests will show reliably: two different endpoints that lock the same two rows in opposite order. PostgreSQL notices the deadlock after one second and stops one of them. To test this, control the order yourself. Open two sessions in the test, let the first lock row 1 and the second row 2, and then let each ask for the other row. The test expects one error of the type DeadlockDetected and one success, and it shows that your code repeats the unlucky one.</p>
<h3>When to go to the lake</h3>
<p>Write a race test for each place where a limited thing is given away: stock, seats, credit, a voucher that works once, a user name. Write one migration test for the whole project. Put a query limit on the five or ten pages that are used most. More than that is seldom worth the seconds.</p>
<p>Keep these tests apart. Give them a mark, for example <code>@pytest.mark.slow</code>, and a fixture of their own. If a test with real commits runs in the middle of tests with a rollback and forgets to clean up, the others see its rows, and you are back in the dirty kitchen. In the program each one empties the tables after <code>yield</code>.</p>
<p>One more thing is out of reach for all tests in this chapter: size. With three rows every query is fast, also the one without an index. Speed under load belongs to a load test on a copy with realistic data, and to the measurements in production that a later chapter covers.</p>
<p>Many developers think that a high number of tests means safety. Three hundred tests that each send one request at a time say nothing about two at once. Ask of every important rule: what would have to happen at the same time to break it, and is there a test in which it does.</p>
''', prog=server('test_beyond', 'It writes a small shop with four tests into a folder. Two of them fail on purpose.', needs=('pg',)),
    notes=lines(SRC('test_beyond'), [
        ('isbn: Mapped[str | None]', 'The planted mistake: the model has it, the migration does not.'),
        ('TRUNCATE author, book RESTART IDENTITY CASCADE', 'These tests commit for real, so they must empty the tables themselves.'),
        ('event.remove(shop.engine.sync_engine', 'Stop listening after the test, or every later test would pay for it.'),
        ('asyncio.gather(*(buyer() for _ in range(10)))', 'Ten buyers at the same moment, each with a session and a connection of its own.'),
        ('assert (sold, left) == (3, 0)', 'Both numbers in one check, so that a failure shows both.'),
        ('SET LOCAL search_path TO fresh', 'Work in an empty corner of the database for this transaction.'),
        ('compare_metadata(context, shop.Base.metadata)', 'The comparison behind autogenerate. An empty list means that nothing is missing.')])),
    kw=['race condition', 'TRUNCATE', 'concurrency test', 'query count', 'N + 1', 'compare_metadata', 'alembic check', 'migration test', 'pytest.mark', 'load test'])

K.lesson('speed', 'Fast enough to run all day, and in CI', fill('''
<p>A smoke detector that needs ten minutes to decide would be switched off. People accept a warning if it comes at once and is usually right. A test suite is a warning system for changes. If it answers in twenty seconds, you run it after each small change, and an error is one thought old when you hear of it. If it takes half an hour, you run it in the evening, and then you search through a whole day of work.</p>
<p>The comparison limps a little: a detector must react to everything, whereas you may split your tests and run the slow ones less often. We use that at the end.</p>
<h3>Where the time goes</h3>
<p>Most people guess that the tests themselves are slow. With a database, the cleaning is usually the larger part. We know four ways to give a test clean tables. Make new tables and drop them. Copy a finished database, which PostgreSQL can do with <code>CREATE DATABASE ... TEMPLATE</code>. Empty the tables with TRUNCATE. Or roll back. The program does each of them many times with 20 tables and a small test of ten statements.</p>
[[prog]]
<p>The rollback needed under one millisecond. The other three took between 25 and 45 milliseconds here, and their order can change from one computer to another. For a thousand tests that is one second against half a minute or more. The reason is the disk. Creating, copying and truncating make or replace files, and PostgreSQL waits until they are safely stored. A rollback only notes that the transaction does not count. The rows it wrote are left as garbage for the vacuum to collect later.</p>
<p>This does not make the others useless. The race tests of the last lesson need TRUNCATE. The template is useful when each test must have a database of its own. But the ordinary test should roll back.</p>
<h3>Several workers</h3>
<p>The next step is to run tests side by side. The plugin <code>pytest-xdist</code> starts several worker processes: <code>pytest -n 4</code>. Tests with a rollback could share one database, but tests that truncate would destroy the others, and creating the tables would happen twice. So each worker gets a database of its own. The plugin has a fixture <code>worker_id</code> with the value gw0, gw1 and so on, and master when there are no workers.</p>
[[xdist]]
<p>Now find the best combination in the animation. Begin with one worker and TRUNCATE. Then compare two changes: four workers, or one worker with a rollback. At last add a slow test of ten seconds to four workers.</p>
[[viz]]
<p>Eight hundred tests with TRUNCATE took 32.4 seconds on one worker. The rollback alone brought them to 10.8 seconds, and that is about as good as four workers with TRUNCATE, which need 9.6. With both you are at 4.2 seconds, of which 2 are the databases. Then one test of ten seconds came along, and the run took 14.2, although three workers had nothing to do. A suite is never faster than its slowest test. <code>pytest --durations=10</code> lists the ten slowest. Look there first.</p>
<p>What makes a single test slow is nearly always one of three things. It sleeps, to wait for something. It calls a real service. Or it hashes passwords, which is slow on purpose. For the last one, use a cheaper setting of the hash in tests only.</p>
<p>One setting for the test server is worth knowing. A database for tests can be lost without harm, so it does not have to wait for the disk. Starting PostgreSQL with <code>fsync=off</code> makes the first three ways much cheaper. Never copy that setting to a server whose data you want to keep, because a power cut can then destroy it.</p>
<h3>On every push: CI</h3>
<p>Tests that run only on your laptop protect only you. <b>CI</b>, continuous integration, means that a server runs them for every push and that a change with red tests cannot be merged. The server is empty at the start, so it needs a PostgreSQL. In GitHub Actions a <b>service container</b> provides one next to your job.</p>
[[ci]]
<p>The four options about health are important. A container counts as started when its process runs, but PostgreSQL needs a second or two more before it accepts connections. Without the health check the first test meets a closed door, sometimes. Take the same main version as in production.</p>
<p>The last two steps are the two ways to get tables. The first proves that the migrations work from an empty database and match the models. The second runs the suite, which makes its own tables.</p>
<h3>Which test runs when</h3>
[[table]]
<p>To choose for a new test, ask how long it takes and how often its answer changes. A quick test that guards daily work runs always. A slow test that depends on another company runs at night, because its failure is often not your fault and should not block a colleague who fixes a typing mistake.</p>
<h3>Dealing with a flaky test</h3>
<p>A test that fails sometimes needs a decision on the same day. First find out whether it depends on the order. Run it alone, then run the whole suite in another order. If it fails only after certain others, search for the one that leaves something behind. You can halve the list again and again, and one of the assignments does precisely this. If it fails alone as well, look for time, random values and races.</p>
<p>Repeating failed tests automatically is a tempting button. It makes the list green and hides real races, which are bugs that fail sometimes by nature. If you must repeat one, write its name on a list with a date, and read the list every week.</p>
<h3>The wrong target</h3>
<p>Some teams demand a coverage of 100 percent. Coverage is the share of lines that ran during the tests. A line that ran is not a line that was checked. The number is good for finding files that nobody tests, and it is bad as a goal, because it is easily reached with tests that assert nothing.</p>
<p>Fast tests are run often, and tests that run often are the ones that find mistakes while they are cheap. Roll back, share the work, watch the slowest one, and let a machine refuse what is red.</p>
''', prog=server('test_speed', 'It creates and removes databases, so the user needs the right to do that.', needs=('pg',)),
    xdist=show('tests/conftest.py with pytest-xdist', '''@pytest.fixture(scope="session")
async def database_url(worker_id):
    name = f"test_{worker_id}"
    admin = await asyncpg.connect(ADMIN_DSN)
    await admin.execute(f"DROP DATABASE IF EXISTS {name}")
    await admin.execute(f"CREATE DATABASE {name}")
    await admin.close()
    return f"postgresql+asyncpg://postgres:postgres@localhost:5432/{name}"''', {2: 'gw0, gw1 and so on, or master without workers.', 3: 'The name comes from the plugin and never from a user, so it is safe to put it into the SQL.', 5: 'A crashed run may have left one behind.'}),
    viz=viz('pysuite'),
    ci=show('.github/workflows/test.yml', '''name: test
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:16
        env:
          POSTGRES_PASSWORD: postgres
          POSTGRES_DB: bookshop
        ports: ["5432:5432"]
        options: >-
          --health-cmd pg_isready
          --health-interval 2s
          --health-timeout 5s
          --health-retries 10
    env:
      DATABASE_URL: postgresql+asyncpg://postgres:postgres@localhost:5432/bookshop
    steps:
      - uses: actions/checkout@v7
      - uses: astral-sh/setup-uv@36300bab3f61b84e19f32b6bd26b7897f3c7e951  # v10.4.2
      - run: uv sync --locked
      - run: uv run alembic upgrade head && uv run alembic check
      - run: uv run pytest --durations=10''', {8: 'The same main version as in production.', 14: 'Ask PostgreSQL whether it accepts connections. The steps start only after a yes.', 19: 'The settings read the address from the environment, as on every other machine.', 22: 'Pinned to an exact commit, which the project itself recommends.', 23: 'Fails if the lock file does not fit to pyproject.toml.', 24: 'Migrations from an empty database, then the comparison with the models.'}, lang='yaml'),
    table=table(['When', 'What', 'How long at most'], [
        ['While you type', 'the tests of the file you work on', 'a few seconds'],
        ['Before a push, and on every push', 'everything with a rollback, the race tests, the migration test', 'a few minutes'],
        ['Every night', 'tests against the test mode of other services', 'does not matter'],
        ['After each deploy', 'readiness and one real request', 'seconds']])),
    kw=['CI', 'GitHub Actions', 'service container', 'pytest-xdist', 'worker_id', 'template database', 'durations', 'flaky', 'coverage', 'TRUNCATE', 'rollback'])

lc(895, 'Maximum Frequency Stack', 'maximum-frequency-stack', 'h', 'One stack for each frequency', 'Clean up in the reverse order, as pytest does with fixtures: the newest of the most frequent leaves first. Keep a list for each count and pop from the highest.', r'''
class FreqStack:
    def __init__(self):
        self.count = {}
        self.group = {}
        self.most = 0

    def push(self, val):
        c = self.count.get(val, 0) + 1
        self.count[val] = c
        self.most = max(self.most, c)
        self.group.setdefault(c, []).append(val)

    def pop(self):
        val = self.group[self.most].pop()
        self.count[val] -= 1
        if not self.group[self.most]:
            self.most -= 1
        return val


def run(pushes, pops):
    s = FreqStack()
    for x in pushes:
        s.push(x)
    return [s.pop() for _ in range(pops)]
''', [('run([5, 7, 5, 7, 4, 5], 4)', [5, 7, 5, 4]), ('run([1], 1)', [1])])
lc(1894, 'Find the Student that Will Replace the Chalk', 'find-the-student-that-will-replace-the-chalk', 'm', 'Remainder first, then one round', 'Full rounds change nothing, so take the remainder and simulate only the last round. The same thought tells you how many whole rounds of tests a worker gets.', r'''
def chalkReplacer(chalk, k):
    k %= sum(chalk)
    for i, need in enumerate(chalk):
        if k < need:
            return i
        k -= need
''', [('chalkReplacer([5, 1, 5], 22)', 0), ('chalkReplacer([3, 4, 1, 2], 25)', 1)])

K.lesson('practice', 'Lab, project files and LeetCode', fill('''
<p>You have PostgreSQL from chapter 1.1. Tests should not touch the database that you use while developing, so give them their own. The packages for testing go into the group dev, which is not installed in production.</p>
[[setup]]
<p>A folder <code>tests</code> next to <code>app</code> holds everything: <code>conftest.py</code> for the fixtures, <code>factories.py</code> for the factories, and one file with tests for each router. Run <code>uv run pytest</code> for all, <code>uv run pytest -k sell</code> for those with sell in the name, and <code>uv run pytest --lf</code> for those that failed last time.</p>
[[lab]]
[[leet]]
''', setup=setup('pytest with a test database', [
        ('Every system', 'uv add --dev pytest pytest-asyncio httpx asgi-lifespan pytest-xdist'),
        ('Windows', 'Inside WSL or psql: createdb -h 127.0.0.1 -U postgres bookshop_test'),
        ('macOS and Linux', 'createdb -h localhost -U postgres bookshop_test'),
        ('Then', 'Set BOOKSHOP_DATABASE_URL to the test database at the top of tests/conftest.py, before the app is imported.')]),
    lab=lab('test your bookshop', '<p>1. Write the session fixture with the outer transaction and one test that adds a book. Check with psql that the table is empty afterwards. 2. Add the client fixture with an override of get_session. Test POST /books with 201 and with a double ISBN. 3. Write make_author and make_book. Rewrite the tests so that each names only what matters. 4. Test selling: normal, too many, unknown, and the last book. 5. Change the comparison in the endpoint on purpose and see which test notices. 6. Write the race test with twenty buyers and real commits. 7. Add the workflow file, push, and break a migration on purpose to see it turn red.</p>'),
    leet=leet('<h3>LeetCode practice</h3><p>One problem about leaving in the reverse order, and one about whole rounds and a remainder.</p>')),
    kw=['setup', 'pytest', 'lab', 'LeetCode', 'stack', 'conftest.py'])

K.lesson('recap', 'Chapter summary', fill('''
[[recap]]
[[ladder]]
[[files]]
''', recap=recap([
    'Test on the same database as in production. SQLite accepts values, ignores foreign keys and drops row locks that PostgreSQL insists on.',
    'Use httpx.AsyncClient with ASGITransport, run the lifespan with LifespanManager, and keep all tests in one event loop.',
    'Each test runs in a transaction that is rolled back. A commit of the app only releases a savepoint.',
    'Replace what you do not own through dependency_overrides, and clear the overrides after each test. Check what was sent, and test the silent and the refusing partner.',
    'Factories fill in what does not matter. Expensive things live for the whole run, changeable things for one test.',
    'Races, migrations and the number of queries need tests of their own with real commits.',
    'Make single tests cheap, then add workers, and let CI refuse a red change.'],
    'Next: chapter 1.4, work that continues after the answer.'),
    ladder=ladder('<p>Write an async test that calls an endpoint and checks status and body, and run it with pytest.</p>',
        '<p>Build fixtures for the session and the client with a rollback per test, and replace an outside service with MockTransport.</p>',
        '<p>Test a race with real commits, hold a page to a number of queries, and prove in CI that models and migrations agree.</p>',
        '<p>Take over a slow and flaky suite of 3,000 tests. Measure where the time goes, isolate the workers, find the tests that leak, and bring it under two minutes without losing a check.</p>', title='What to be able to do at each level'),
    files=files('Three tasks: put fixtures in order, build savepoints for a small database, and find the test that breaks another one.')),
    kw=['summary', 'recap'])

K.quiz('e', 'Production runs on PostgreSQL and the tests on SQLite. A test inserts a book for author 999, who does not exist. What happens in the test?', ['It is stored, because SQLite does not check foreign keys by default', 'It is refused, as in PostgreSQL', 'SQLite creates author 999', 'SQLAlchemy refuses it before it is sent'], 0, 'Look at the table of the first program.', 'SQLite checks foreign keys only when a connection asks for it. PostgreSQL refuses, so the test and production disagree.')
K.quiz('e', 'What does httpx.ASGITransport(app=app) do?', ['It hands requests directly to the app, without a network', 'It starts uvicorn on a free port', 'It sends requests to the production server', 'It replaces the database'], 0, 'Think of the rehearsal without doors.', 'The transport plays the part of the server and calls the app in the same process. No port is opened.')
K.quiz('e', 'A fixture has code after yield. When does it run if the test fails?', ['It runs all the same', 'It is skipped', 'Only when the test is repeated', 'Before the test'], 0, 'Would the kitchen be clean otherwise?', 'The clean up always runs. This is why a rollback in a fixture is reliable.')
K.quiz('m', 'A test fails with: State object has no attribute pool. In the running app all is well. What is missing in the test?', ['The lifespan was not run', 'The table does not exist', 'The app has no pool', 'The test needs def instead of async def'], 0, 'Who sends the start signal?', 'ASGITransport only hands over requests. LifespanManager runs the start code that creates the pool.')
K.quiz('m', 'The session of the test uses join_transaction_mode="create_savepoint". The endpoint calls commit(). What is sent to PostgreSQL?', ['RELEASE SAVEPOINT', 'COMMIT', 'ROLLBACK', 'Nothing at all'], 0, 'The outer transaction stays open.', 'The commit ends only the inner savepoint. The outer transaction belongs to the fixture and is rolled back at the end.')
K.quiz('m', 'Test two fails with "attached to a different loop", and passes when it is run alone. What is the usual reason?', ['The pool gives it a connection that was opened in the loop of another test', 'Two tests have the same name', 'The database is too slow', 'pytest is too old'], 0, 'Each test has a new loop by default.', 'A connection belongs to one loop. Set both loop scopes of pytest-asyncio to session.')
K.quiz('m', 'Where should dependency_overrides be cleared?', ['After yield in the fixture that set them', 'At the end of the test function', 'In the lifespan of the app', 'Nowhere, pytest does it'], 0, 'What if the test fails half way?', 'A line at the end of the test is skipped when an assert fails. The code after yield runs in every case.')
K.quiz('m', 'Why is httpx.MockTransport better than a fake class with a method charge()?', ['The code that builds the request and reads the answer really runs', 'It is faster', 'It checks the fake against the real service', 'It needs no dependency'], 0, 'Which lines contain the bugs?', 'Only the wire is replaced. URL, body, headers and the reading of the answer are all tested.')
K.quiz('h', 'Why can the fixture with one transaction not test ten buyers at the same moment?', ['All would share one connection and one transaction', 'PostgreSQL allows only nine', 'A rollback is too slow', 'asyncio.gather does not work in pytest'], 0, 'A race needs several transactions.', 'Lost updates happen between transactions. Give each buyer a session of its own, commit for real, and truncate afterwards.')
K.quiz('h', 'All tests are green and the deploy fails with: column book.isbn does not exist. Which test would have caught it?', ['Run all migrations on an empty database and compare the result with the models', 'A test of the endpoint with create_all', 'A unit test of the model', 'A higher coverage'], 0, 'How do the tests make their tables?', 'create_all reads the models, so the column was there in every test. Only the migrations show what production will get.')
K.quiz('h', 'A race test fails once in about fifty runs. What is the right reaction?', ['Treat it as a real bug that shows itself rarely', 'Repeat it automatically until it is green', 'Delete it, because it is flaky', 'Run it with one connection'], 0, 'What does a red race test prove?', 'A failure shows that the wrong order is possible. With one connection the requests no longer overlap and the test proves nothing.')
K.quiz('x', '4 workers finish their tests after 5 s, and one of them still has a single test of 12 s. What makes the run shorter?', ['Making or splitting the slow test', 'Eight workers', 'TRUNCATE instead of rollback', 'A faster database for the others'], 0, 'Who is everybody waiting for?', 'A run is never shorter than its slowest test. More workers would only wait longer.')

K.calc('e', '1,200 tests need 28 ms of TRUNCATE each. How many seconds are spent on cleaning?', '33.6', 'Multiply, then divide by 1,000.', ['1,200 &times; 28 = 33,600 ms.', '33,600 / 1,000.', eq('33.6 s')], check=1200 * 28 / 1000, tol=0.001)
K.calc('e', 'With a rollback of 0.8 ms the same 1,200 tests need how many seconds for cleaning?', '0.96', 'The same way.', ['1,200 &times; 0.8 = 960 ms.', '960 / 1,000.', eq('0.96 s')], check=1200 * 0.8 / 1000, tol=0.001)
K.calc('e', 'A function has two parametrize lines above it, one with 3 values and one with 4. How many tests does pytest run?', '12', 'Every value with every value.', ['The first value of one line meets all 4 of the other.', 'That happens 3 times: 3 &times; 4.', eq('12')], check=12)
K.calc('m', '5 tests run. The fixture tables has scope session, the fixtures session and client have scope function. How many times is a fixture built in total?', '11', 'One plus two per test.', ['tables: 1.', '2 fixtures &times; 5 tests = 10.', eq('11')], check=1 + 2 * 5)
K.calc('m', 'Tables are now built for each test as well. How many times is a fixture built with 5 tests?', '15', 'Three per test.', ['Each test builds tables, session and client.', '3 &times; 5.', eq('15')], check=15)
K.calc('m', '900 tests of 12 ms each are shared by 3 workers. Each worker first needs 2 s for its database. How many seconds does the run take?', '5.6', 'Tests per worker first.', ['900 / 3 = 300 tests each.', '300 &times; 12 ms = 3.6 s.', '3.6 + 2.', eq('5.6 s')], check=2 + 300 * 0.012, tol=0.001)
K.calc('m', 'How many seconds would the same 900 tests take on 1 worker?', '12.8', 'All tests, one database.', ['900 &times; 12 ms = 10.8 s.', '10.8 + 2.', eq('12.8 s')], check=2 + 900 * 0.012, tol=0.001)
K.calc('h', '10 buyers want one book each and 3 are in stock. The naive way tells all 10 yes. How many customers must be disappointed later?', '7', 'Yes answers minus real books.', ['10 yes.', '3 real books.', eq('7')], check=7)
K.calc('h', 'Each of 200 tests is flaky and fails by chance in 1 of 1,000 runs. In how many percent of all runs is at least one red? Give one decimal.', '18.1', 'Work out the chance that all are green.', ['One test is green with 0.999.', 'All 200: 0.999<sup>200</sup> = 0.8186.', '1 &minus; 0.8186 = 0.1814.', eq('18.1 percent')], check=(1 - 0.999 ** 200) * 100, tol=0.05)
K.calc('h', 'One of 64 earlier tests leaves dirt that breaks the last one. You halve the list with each run. How many runs find the culprit?', '6', 'How often can you halve 64 until 1 is left?', ['Each run cuts the list in half.', '64, 32, 16, 8, 4, 2, 1.', eq('6 runs')], check=6)

K.assign('fixture_order', 'e', 'Put fixtures in order',
         'Write <code>setup_order(needs, test)</code>. <code>needs</code> maps the name of a fixture to the list of fixtures that it asks for. <code>test</code> is the list of fixtures that the test names. Return the order in which they are built: each fixture after everything it needs, each only once, and otherwise in the order in which they are named.',
         '''def setup_order(needs, test):
    return []
''',
         [('setup_order({"client": ["session", "mailer"], "session": ["tables"], "tables": [], "mailer": []}, ["client"])', ['tables', 'session', 'mailer', 'client']),
          ('setup_order({"client": ["session", "mailer"], "session": ["tables"], "tables": [], "mailer": []}, ["mailer", "client", "session"])', ['mailer', 'tables', 'session', 'client']),
          ('setup_order({"a": []}, ["a", "a"])', ['a']),
          ('setup_order({}, [])', [])],
         '''def setup_order(needs, test):
    order = []

    def build(name):
        if name in order:
            return
        for other in needs[name]:
            build(other)
        order.append(name)

    for name in test:
        build(name)
    return order
''',
         'Before you add a fixture to the list, build everything it needs, in the same way.',
         'This is a walk in depth over the graph of needs. The clean up simply goes through the list backwards.')
K.assign('mini_savepoint', 'm', 'A database with savepoints',
         'Write the class <code>MiniDB</code> with <code>insert(x)</code>, <code>savepoint()</code>, <code>release()</code>, <code>rollback_to()</code> and <code>rollback()</code>. <code>rollback_to()</code> undoes everything since the newest savepoint and keeps that savepoint. <code>release()</code> forgets the newest savepoint and keeps the rows. <code>rollback()</code> removes all rows and all savepoints. <code>demo_db()</code> must return <code>[1, 1, 2, 0]</code>.',
         '''class MiniDB:
    def __init__(self):
        self.rows = []

    def insert(self, x):
        self.rows.append(x)

    def savepoint(self):
        pass

    def release(self):
        pass

    def rollback_to(self):
        pass

    def rollback(self):
        pass


def demo_db():
    db = MiniDB()
    db.savepoint()
    db.insert("Dune")
    db.release()                 # the app commits
    a = len(db.rows)
    db.savepoint()
    db.insert("Emma")
    db.insert("Ulysses")
    db.rollback_to()             # the app rolls back
    b = len(db.rows)
    db.insert("Persuasion")      # the savepoint is still there
    c = len(db.rows)
    db.rollback_to()
    if len(db.rows) != 1:
        return "the savepoint was lost"
    db.rollback()                # the fixture ends the test
    return [a, b, c, len(db.rows)]
''',
         [('demo_db()', [1, 1, 2, 0])],
         '''class MiniDB:
    def __init__(self):
        self.rows = []
        self.marks = []

    def insert(self, x):
        self.rows.append(x)

    def savepoint(self):
        self.marks.append(len(self.rows))

    def release(self):
        self.marks.pop()

    def rollback_to(self):
        del self.rows[self.marks[-1]:]

    def rollback(self):
        self.rows.clear()
        self.marks.clear()


def demo_db():
    db = MiniDB()
    db.savepoint()
    db.insert("Dune")
    db.release()                 # the app commits
    a = len(db.rows)
    db.savepoint()
    db.insert("Emma")
    db.insert("Ulysses")
    db.rollback_to()             # the app rolls back
    b = len(db.rows)
    db.insert("Persuasion")      # the savepoint is still there
    c = len(db.rows)
    db.rollback_to()
    if len(db.rows) != 1:
        return "the savepoint was lost"
    db.rollback()                # the fixture ends the test
    return [a, b, c, len(db.rows)]
''',
         'Rows are only ever added at the end. So a savepoint can be a single number: how many rows there were.',
         'A release throws away the number and touches no row. That is why the commit of an app inside a test costs nothing and changes nothing for the outer transaction.')
K.assign('find_polluter', 'h', 'Find the test that breaks another one',
         'The test <code>victim</code> passes alone and fails after all the others. Exactly one earlier test is guilty. Write <code>find_polluter(tests, passes)</code>. <code>passes(some)</code> runs the tests in the list <code>some</code> and then the victim, and returns True if the victim passed. Return the guilty test. For n tests you may call <code>passes</code> at most as often as you can halve n, rounded up.',
         '''def find_polluter(tests, passes):
    return tests[0]


def hunt(n, guilty):
    tests = [f"test_{i}" for i in range(n)]
    calls = []

    def passes(some):
        calls.append(len(some))
        return f"test_{guilty}" not in some

    found = find_polluter(tests, passes)
    limit = 0
    while 2 ** limit < n:
        limit += 1
    return [found, len(calls) <= limit]
''',
         [('hunt(8, 5)', ['test_5', True]), ('hunt(1, 0)', ['test_0', True]), ('hunt(100, 99)', ['test_99', True]), ('hunt(37, 0)', ['test_0', True])],
         '''def find_polluter(tests, passes):
    while len(tests) > 1:
        half = tests[:len(tests) // 2]
        if passes(half):
            tests = tests[len(tests) // 2:]
        else:
            tests = half
    return tests[0]


def hunt(n, guilty):
    tests = [f"test_{i}" for i in range(n)]
    calls = []

    def passes(some):
        calls.append(len(some))
        return f"test_{guilty}" not in some

    found = find_polluter(tests, passes)
    limit = 0
    while 2 ** limit < n:
        limit += 1
    return [found, len(calls) <= limit]
''',
         'Run the first half. If the victim passes, the guilty test is in the other half.',
         'With 100 tests you need at most 7 runs instead of 100. The same search finds the commit that broke something, and git calls it bisect.')

spread(K, 13)

K.must('Same database', 'Tests run on the same PostgreSQL version as production. SQLite stores wrong types and missing foreign keys, compares text differently, and drops FOR UPDATE without a warning.')
K.must('Client', 'httpx.AsyncClient with ASGITransport, LifespanManager around the app, asyncio_mode auto, and both loop scopes set to session. "Attached to a different loop" means a connection from the loop of another test.')
K.must('Rollback per test', 'connection, begin, AsyncSession with join_transaction_mode="create_savepoint", yield, close, rollback. Ids still count up, and now() stands still inside the transaction.')
K.must('Stand-ins', 'app.dependency_overrides[real] = fake, cleared after yield. MockTransport replaces only the wire. Test the refusal, the timeout and the sent request. Keep some tests with the real login check.')
K.must('Beyond the rollback', 'Races need real commits and many connections. alembic upgrade head and alembic check on an empty database prove that models and migrations agree. Count statements to catch N + 1.')
K.must('Speed', 'Rollback is far cheaper than TRUNCATE or new tables. One database per worker. The slowest test sets the lower limit: pytest --durations=10.')

T = K.topic(
    slug='py-fastapi-testing', topic='py-fastapi-testing',
    step=(1, 'A FastAPI service with a real database', 'py-p1', 'Turn FastAPI into a service that a team can run: a project layout with settings, lifespan, one error shape and a login wired once, then SQLAlchemy 2.1 and Alembic on PostgreSQL, tests on a real database, and background work.', 'Advanced'),
    title='Testing a FastAPI service on a real database', short='Testing with a real database', badge='1.3', minutes=130,
    lead='Write tests that you can trust. You learn why SQLite hides errors, how to call the app without a network, how one transaction per test keeps PostgreSQL clean, how to replace a payment service, how to test races and migrations, and how to keep the suite fast.',
    desc='Testing FastAPI with pytest 9 and pytest-asyncio on PostgreSQL 16: why SQLite in tests hides errors, httpx AsyncClient with ASGITransport and LifespanManager, one event loop, a rollback per test with savepoints, dependency_overrides, fake services with httpx MockTransport, factories and fixture scopes, race tests with real commits, a test that compares models and migrations, query counts, speed of four clean up methods, pytest-xdist and GitHub Actions. All tests were really run.',
    summary='A real test database, async client and lifespan, rollback per test, overrides and fakes, factories, race and migration tests, speed and CI.',
    keywords=['pytest', 'pytest-asyncio', 'httpx', 'FastAPI testing', 'dependency_overrides', 'fixture', 'rollback', 'SAVEPOINT', 'factory', 'CI'],
    recap='<p>Test on the real database, one rolled back transaction per test, with stand-ins only for what you do not own. Races and migrations get their own tests, and the suite stays fast enough to run after every change.</p>',
    added='2026-12-25', leet=leet_items())
