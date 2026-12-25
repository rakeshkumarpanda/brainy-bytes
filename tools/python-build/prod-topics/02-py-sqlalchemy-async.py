# Production web backends 1.2: SQLAlchemy 2.1 with asyncio and Alembic on PostgreSQL 16. Checked against the
# SQLAlchemy 2.1.10 docs and source (asyncio extension, session basics, pooling, what is new in 2.1), the Alembic
# 1.20.1 docs (what autogenerate detects), the FastAPI 0.168.4 docs (dependency scopes) and real runs on
# PostgreSQL 16.16. All programs run on the build machine, see tools/python-build/PROD.md.
import os

from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, setup, lab
from coreaikit import versus, recap, src
from pykit import chapter, server, lc, leet, files, leet_items, show, fill, lines, spread

chapter('py-sqlalchemy-async')
K = Kit()
HERE = os.path.dirname(os.path.abspath(__file__))


def SRC(key):
    return open(os.path.join(HERE, 'src', key + '.py'), encoding='utf-8').read()


for key in ('sa_models', 'sa_fastapi', 'sa_late_commit', 'sa_nplus1', 'sa_race', 'sa_pool', 'alembic_real', 'alembic_live'):
    K.code(key, SRC(key), long=True)

K.lesson('session', 'The session: a shopping basket for changes', fill('''
[[src]]
<p>You walk through a supermarket with a basket. You put in bread, take out one of two milks, swap the apples. None of this matters to the shop. The shelf labels do not change, no money moves. Only at the till does everything count at once, and if your card is refused, you leave with nothing and the shop is as before. It would be a strange shop in which you paid for each item at the shelf and had to walk back for a refund whenever you changed your mind.</p>
<p>SQLAlchemy is the most used library for databases in Python, and its central object works like that basket. It is called the <b>session</b>. You add objects to it, change them and remove them, and it keeps notes. When you call <code>commit()</code>, it works out which SQL statements are needed, sends them, and asks the database to make them permanent together. If anything fails, <code>rollback()</code> throws the notes and the half done work away.</p>
<p>Two things are different from the shop. First, the session also remembers what you looked at, and not only what you put in. Second, other people are changing the shelves while you walk. That second difference causes the hardest bugs of this chapter, and the fourth lesson is about it.</p>
<h3>Why not simply send SQL</h3>
<p>You can write SQL by hand, and for reports you often should. For an application that loads a thing, changes it and saves it, hand written SQL has a cost. Each table needs an INSERT, an UPDATE and a SELECT with the columns listed in the right order, plus code that turns rows into objects and back. Add a column and you edit all of them. Forget one, and the value is silently not saved.</p>
<p>So we describe each table once, as a Python class, and let a library write the routine statements. This is an <b>ORM</b>, an object relational mapper: a row in a table becomes an object in Python. A class of this kind is a <b>model</b>. In SQLAlchemy 2 a column is written as a typed attribute. <code>title: Mapped[str]</code> is a text that may not be empty, and <code>year: Mapped[int | None]</code> is a number that may be missing, which the database calls NULL. The types do double work, because the database column and your editor both learn from them.</p>
<h3>Three objects with three lifetimes</h3>
<p>The <b>engine</b> knows the address of the database and owns the connection pool. You create one for each process, as the previous chapter did in the lifespan. The <b>session factory</b>, made by <code>async_sessionmaker</code>, is a small helper that creates sessions with your options. The <b>session</b> is the basket, and you take a new one for each piece of work. In a web app a piece of work is one request.</p>
<p>The names in this chapter begin with Async. In the FastAPI chapter you learned that an <code>async def</code> function must not block, because one event loop serves all requests. A normal database call blocks while it waits. <code>AsyncSession</code> gives the control back during the wait, so you write <code>await</code> in front of everything that talks to the database. Under it works a <b>driver</b>, the library that speaks the language of PostgreSQL. Ours is asyncpg, and it is named in the address: <code>postgresql+asyncpg://</code>.</p>
<h3>What is sent, and when</h3>
<p>The next program watches every statement on its way to PostgreSQL. It saves an author with two books, asks for the author three times, changes a name and takes the change back, and finally counts with a query. Before you read the output, make a guess: how many statements go out when the session is told about the author and the books, before the commit.</p>
[[prog]]
[[notes]]
<p>The answer is none. The line "before commit" shows 0 statements, and the id is None, because the database hands out ids and has not been asked yet. After the commit there were two statements, one for the author and one for both books. The session sorted them itself. Books point to their author, so the author must exist first. The id is now 1, because the statement ended with <code>RETURNING author.id</code> and the session copied the number into our object.</p>
<p>Next, three ways to ask for the same author gave the same Python object, and only two SELECT statements were sent. The session keeps an <b>identity map</b>, a dictionary from table and id to the object it already built. The first <code>get()</code> filled it. The second <code>get()</code> found it there and sent nothing. The <code>select()</code> did send a query, since the session cannot know which rows match a condition, but the row that came back was turned into the object that existed already. Within one session, one row is one object. If two functions of your code load author 1, they hold the same object and see each other&#39;s changes.</p>
<p>Then the name was changed. No save method was called. The session noticed the assignment, and the object is listed as dirty, which means changed and not yet sent. <code>flush()</code> sent an UPDATE with only the name in it, not all columns. <b>Flush</b> and commit are easy to confuse. A flush sends the statements, but the transaction is still open and can be undone. A commit flushes first and then makes everything final. After the rollback the old name was back.</p>
<p>The last line is a query in the 2.x style. <code>select()</code> describes a question, <code>.join()</code> follows the relationship, and <code>group_by</code> with <code>func.count</code> counts. The result says Frank Herbert, 2 books, first year 1965. For such questions you get plain rows and no model objects, which is faster and just as right.</p>
<h3>Inside the unit of work</h3>
<p>The pattern behind this is called a <b>unit of work</b>. For each object the session remembers which attributes changed and what they were before. At a flush it sorts the objects by the direction of their foreign keys, groups inserts into one statement where it can, and sends them. A flush also happens by itself before a query, so that the query can see what you added. In SQLAlchemy 2.0 that was only true for queries through the ORM. Since 2.1.0, of 24 September 2026, it happens before every statement, also before plain text SQL.</p>
<p>One option in the program looks odd: <code>expire_on_commit=False</code>. Normally the session forgets all values after a commit, because somebody else may change them from then on, and reads them again at the next access. In async code that hidden read is not possible without <code>await</code>, and you would get an error when you return the object from your endpoint. With the option off, the values stay as they were at the commit.</p>
<h3>What it costs and when to leave it</h3>
<p>Building objects takes time. If you load 100,000 rows to add up one column, most of the time goes into objects that you throw away. Let the database add, or select only the columns you need. The same holds for changing many rows. <code>update(Book).where(...).values(...)</code> is one statement, while a loop over objects loads each of them first.</p>
<p>Some people say that an ORM means you need not know SQL. The opposite is closer to the truth. The ORM writes the simple statements, and you must be able to read them to see when it sends too many. Switch on <code>echo=True</code> in <code>create_async_engine</code> while you develop, and look.</p>
<p>So a session collects changes, gives you one object for one row, and turns everything into SQL at the flush. The commit decides whether it counts.</p>
''', src=src('SQLAlchemy 2.1.10 documentation and source, Alembic 1.20.1 documentation, FastAPI 0.168.4 documentation, PostgreSQL 16.16. SQL itself is taught in the <a href="../sql/sql-intro.html">SQL subject</a> and is not needed in depth here.'),
    prog=server('sa_models', 'It creates two tables and watches every statement.', needs=('pg',)),
    notes=lines(SRC('sa_models'), [
        ('class Base(AsyncAttrs', 'The common parent of all models. AsyncAttrs adds awaitable_attrs, which the third lesson uses.'),
        ('year: Mapped[int | None]', 'None in Python is NULL in the table, so this column may be empty.'),
        ('mapped_column(ForeignKey("author.id"))', 'A foreign key: the value must be the id of an existing author.'),
        ('back_populates="books"', 'The two directions of one relation. Setting one side also changes the other.'),
        ('event.listen(engine.sync_engine', 'Only for this demo: note every statement before it is sent.'),
        ('conn.run_sync(Base.metadata.create_all)', 'Creates the tables. A real project lets Alembic do it.'),
        ('session.add(herbert)', 'The author goes in, and the two books come with it.')])),
    kw=['SQLAlchemy 2.1', 'AsyncSession', 'async_sessionmaker', 'engine', 'ORM', 'unit of work', 'identity map', 'flush', 'commit', 'expire_on_commit', 'asyncpg', 'Mapped'])

K.lesson('request', 'One session for each request, and a commit in time', fill('''
<p>At a bank counter you fill in a slip, hand over the money, and the clerk counts it. Then the clerk stamps your receipt. The order matters. If the clerk stamped first and counted afterwards, some customers would walk home with a receipt for money that turned out to be false. Everybody involved acted in good faith, and still the receipt lies.</p>
<p>The receipt of a web service is the status code. 201 says that your book was saved. This lesson is about making sure that nothing can still go wrong after the receipt has been handed out. It turns out that a very common way of writing FastAPI code stamps first.</p>
<h3>Why each request gets its own session</h3>
<p>Could the whole app share one session. The documentation of SQLAlchemy is firm about it: a session stands for one transaction and may be used by one task at a time. Imagine two customers whose requests run at the same moment on a shared session. Ann adds a book. Ben&#39;s request fails, and his error handling calls <code>rollback()</code>. The rollback throws away Ann&#39;s book too, because it lies in the same basket. Her request reports success.</p>
<p>So a request takes a new session, uses it and closes it. Creating one is cheap, since a session is only a Python object. It asks the pool for a connection when the first statement is sent. A dependency with <code>yield</code> fits exactly: create the session, lend it to the endpoint, commit if all went well, roll back if not.</p>
<h3>The commit that came too late</h3>
<p>Since FastAPI 0.118.0 the part of a dependency after <code>yield</code> runs after the answer was sent. This has a good reason. An answer that is streamed, piece by piece, may still need the database. But if the commit stands after <code>yield</code>, the client has its 201 before the database was asked to keep the data. Nearly always the commit succeeds and nobody notices. A commit can fail, though. The connection may break. A rule that is checked only at the end may be violated.</p>
<p>We can produce that second case. The next program has a table where a book needs an existing author, and the database checks this at the commit. Two endpoints insert a book for author 999, who does not exist. They are the same except for one word in the dependency. The program prints when the answer leaves and when the commit happens.</p>
[[late]]
[[latenotes]]
<p>Read the first block slowly. The answer with status 201 was sent, then came the commit, and the commit failed. The client reads <code>saved: True</code>. The last line of the output counts the books in the table, and there are none. No error reached the client, no retry will happen, and the customer has a receipt for nothing.</p>
<p>In the second block the order is reversed. The commit came first, it failed, the exception handler turned the failure into a 409, and that is what the client reads. The only difference is <code>scope="function"</code>, which exists since FastAPI 0.121.0. It tells FastAPI to run the part after <code>yield</code> as soon as your endpoint function has returned, before the answer is sent. Use it for every dependency that commits. You will find thousands of examples without it, many of them older than the change.</p>
<p>The alternative is to call <code>await session.commit()</code> yourself at the end of each endpoint that writes. That is also right, and some teams prefer it because the commit is visible. The danger is forgetting it. Without the commit, closing the session undoes the work, and again the client is told that all is well.</p>
<h3>A small service, complete</h3>
<p>Now the pieces go together: an engine that lives as long as the app, a session for each request, a commit in time, and one class that contains all statements about books. Such a class is called a <b>repository</b>. Its value is that endpoints say what they want in words of the business, and the SQL lives in one place. The program sells books and tries four things that should not work.</p>
[[app]]
[[appnotes]]
<p>The first request saves Dune with three copies. The second sends the same ISBN, the number that identifies a book, and gets 409. The program did not look first whether the number exists. It sent the INSERT and let the unique rule in the table refuse it. This is better than looking first. Between the look and the insert another request could add the same number, and only the database sees both.</p>
<p>The flush matters here. <code>flush()</code> sends the INSERT immediately, so the id is known and the error appears inside the function that can explain it. Without the flush the statement would go out at the commit, far away from this code.</p>
<p>Then two copies are sold and one is left. The request for five gets 409, because the table has a rule that the stock may not be below zero. In the last line we look with a separate connection: one copy is left. The failed sale changed nothing. The session had already subtracted five in memory, but the rollback threw that away.</p>
<p>Look at <code>BookOut</code> as well. It has <code>from_attributes=True</code>, which allows Pydantic to read its fields from an object with attributes, such as our model. The model itself never goes to the client. That is the separation from the previous chapter at work.</p>
<h3>Where a transaction should end</h3>
<p>One transaction for each request is a good default, because it makes a request all or nothing. It has a price. The connection is taken from the pool at the first statement and stays with the request until the end. If the endpoint then calls a payment service that needs two seconds, the connection is held for two seconds and does nothing. With a pool of five, five such requests block everybody else. Finish the database work, commit, and call the slow service afterwards, or before the first statement. The fifth lesson shows this with numbers.</p>
<p>A second price concerns background work. A job that starts during the request may run before your commit and will not find the row. Chapter 1.4 returns to this.</p>
<p>A widespread belief is that a <code>try</code> around the database code is enough to be safe. It protects only against errors that happen inside the <code>try</code>. As we saw, an error at the commit may come later, and what the client was told cannot be taken back. Ask of every write where its commit is and what can fail after it.</p>
<p>One request, one session, one commit, and the answer goes out only after the commit has succeeded.</p>
''', late=server('sa_late_commit', 'It creates a rule that is checked at the commit.', needs=('pg',)),
    latenotes=lines(SRC('sa_late_commit'), [
        ('yield session', 'The endpoint works here.'),
        ('await session.commit()', 'With the default scope this runs when the client already has its answer.'),
        ('scope="function"', 'The one word that moves the commit in front of the answer.'),
        ('DEFERRABLE INITIALLY DEFERRED', 'PostgreSQL checks this foreign key at the commit and not at the INSERT. It makes a late failure easy to show.'),
        ('async def logged', 'A thin layer around the app that prints the moment when the answer leaves.')]),
    app=server('sa_fastapi', 'It runs a small FastAPI app against real tables.', needs=('pg',)),
    appnotes=lines(SRC('sa_fastapi'), [
        ('CheckConstraint("stock >= 0"', 'A rule in the table itself. It holds for every program that writes, not only for this one.'),
        ('ConfigDict(from_attributes=True)', 'Lets Pydantic read the fields from a model object.'),
        ('Depends(open_sessions, scope="lifespan")', 'Engine and session factory exist once per app.'),
        ('scope="function")]', 'The session exists once per request, and its commit comes before the answer.'),
        ('await session.rollback()', 'Any error in the endpoint lands here, and nothing is half saved.'),
        ('class BookRepo', 'All statements about books live in this class.'),
        ('await self.s.flush()', 'Send the INSERT now, so that an error appears here.')])),
    kw=['get_session', 'dependency scope', 'scope function', 'commit', 'rollback', 'transaction', 'repository', 'IntegrityError', 'from_attributes', 'CheckConstraint', 'deferred constraint'])

K.lesson('loading', 'Loading related rows without a hundred queries', fill('''
<p>A teacher wants to phone the parents of twenty pupils. She walks to the office, asks for the class list and walks back. Then she looks at the first name, walks to the office for that phone number, walks back, calls. Then the second name. Each trip takes two minutes, and the secretary needs five seconds to find a number. After twenty pupils she has walked for forty minutes, and the office has worked for two.</p>
<p>The obvious cure is to ask for all twenty numbers on one trip. In a program the trips are messages over the network, and the same mistake is easy to make without noticing, because an ORM hides the walking. The mapping is direct: the class list is the first query, each phone number is another, and the distance to the office is the time a message needs to the database and back. In one point the story is too kind. The teacher feels her tired feet. A program that sends 101 queries feels nothing, and neither do you on your own laptop, where the database is one step away.</p>
<h3>How the problem hides</h3>
<p>An <code>Author</code> has a list of books. When you load twenty authors, SQLAlchemy does not load their books, because it does not know whether you need them. The attribute <code>author.books</code> is a promise. When you touch it, the session sends a query for the books of this one author. This is <b>lazy loading</b>. It is polite and very convenient, and in a loop it becomes the walking teacher: one query for the authors plus one for each author. With N authors you send N + 1 queries, and the problem has the name <b>N + 1</b>.</p>
<p>A little arithmetic shows why it matters in production and not at home. Say a query takes 0.2 ms in the database. On your laptop the way there and back takes 0.1 ms, so 101 queries need about 30 ms, and you do not notice. In the cloud the database is another machine and the way takes 1 ms or more. Now the same page needs 101 times 1.2 ms, which is 121 ms, and nearly all of it is walking.</p>
<h3>Async code refuses to walk secretly</h3>
<p>In async code the lazy load has another problem. Touching an attribute is not a function call, so there is no place for an <code>await</code>. The session would have to wait for the network inside an ordinary attribute access, which would block the event loop. SQLAlchemy refuses and raises <code>MissingGreenlet</code>. The name comes from the helper library with which it bridges its older code to asyncio, and it tells a newcomer nothing. Read it as: you touched something that is not loaded, and here I cannot fetch it.</p>
<p>This error annoys people, and it is one of the best things about the async session. It turns a slow page into a visible bug on the first day.</p>
<h3>Say in advance what you need</h3>
<p>The cure is to tell the query which related rows to bring. There are two main ways. <code>selectinload(Author.books)</code> sends a second query with all author ids at once: <code>WHERE author_id IN (1, 2, 3, ...)</code>. <code>joinedload(Author.books)</code> changes the first query into a join, so authors and books come back together. Both need a fixed number of trips, however many authors there are.</p>
<p>The animation lets you choose the number of authors and the way of loading. Watch the counter of statements. First use awaitable_attrs, which is lazy loading with an explicit <code>await</code>, and raise the number of authors. Then switch to selectinload and do the same.</p>
[[viz]]
<p>With the lazy way the counter grew with every author. With selectinload it stopped at two, and with joinedload at one. You also saw the session answer <code>session.get(Author, 1)</code> without any query, because the author was in the identity map. And you may have tried the plain attribute, which stopped the trace with the error.</p>
<h3>The same with real statements</h3>
<p>The program stores twenty authors with three books each, reads them in five ways, and counts the statements that really went out.</p>
[[prog]]
[[notes]]
<p>All ways that work found 60 books. Line 1 is the refused lazy load. Line 2 needed 21 statements, one for the list and twenty for the books. Line 3 needed 2, and line 4 needed 1. The times on the right come from one machine where the database is as close as it can be, and still the lazy way is the slowest by a clear distance. Put a network in between and the distance grows with every author.</p>
<p>Line 5 is a tool for tests. <code>raiseload("*")</code> forbids every lazy load for this query and raises an error with the name of the attribute. In synchronous code, where a lazy load would succeed quietly, this is how you find N + 1 before your users do.</p>
<h3>Which one to choose</h3>
<p>For a list on the other side, such as the books of an author, take <code>selectinload</code>. A join would repeat the columns of the author for each of the books, and with two lists joined at once the rows multiply. An author with 50 books and 20 awards would come back as 1,000 rows. That is also why the program calls <code>.unique()</code>: after a join the same author appears once for each book, and SQLAlchemy asks you to say that you know it.</p>
<p>For a single object on the other side, such as the author of a book, <code>joinedload</code> is a good choice, because each book has exactly one author and nothing is repeated. If you only need a number, load no objects at all and let the database count, as in the first lesson.</p>
<h3>Under the surface, and the limits</h3>
<p>selectinload sends the ids in groups of 500. With 2,000 authors it sends four extra queries, not one, and that is fine. The real limit is memory. A page that shows 2,000 authors with all their books is too long for any reader, so ask for one page at a time with <code>.limit()</code>. selectinload works well together with a limit. A joined list does not, because the limit counts rows and not authors, and SQLAlchemy has to wrap the query in a subquery to make it right.</p>
<p>The opposite mistake is loading everything always. It is possible to write the loading option into the model, so that every query brings the books. Then a page that needs only names pays for all books. Keep the model lazy and decide at each query.</p>
<p>How would you notice in a running system. The database is busy with a very fast query that runs thousands of times a second, and no single query is slow. A list of slow queries does not show it. Count the statements for each request, with the same event the program uses, and write the number into the log line of the request. Set a limit in your tests, for example that the author page may send at most 4.</p>
<p>A wrong belief says that joins are slow and many small queries are light. PostgreSQL is built for joins. What costs time is the number of trips.</p>
[[table]]
<p>Use the table as a reminder and not as a rule. The question behind it is always the same: how many trips does this page need when there are a thousand rows.</p>
''', viz=viz('pysaload'), prog=server('sa_nplus1', 'It counts the statements that the engine sends.', needs=('pg',)),
    notes=lines(SRC('sa_nplus1'), [
        ('index=True', 'An index on the foreign key. PostgreSQL does not create one by itself, and without it each search for the books of an author reads the whole table.'),
        ('SENT = []', 'Every statement is noted here, so the count is a fact and not an estimate.'),
        ('.unique().all()', 'Needed for the joined version, harmless for the others.'),
        ('a.awaitable_attrs.books', 'A lazy load with a visible await. Fine for one object, wrong in a loop.'),
        ('except (MissingGreenlet', 'The two errors that say: this was not loaded.')]),
    table=table(['You need', 'Use', 'Statements'], [
        ['A list on the other side (books of authors)', 'selectinload', '2, one more for each 500 parents'],
        ['One object on the other side (author of books)', 'joinedload', '1'],
        ['Only a number', 'func.count with group_by', '1'],
        ['One object, sometimes its list', 'await obj.awaitable_attrs.books', '1 more, when needed'],
        ['A guard in tests', 'raiseload("*")', 'an error instead of a hidden query']])),
    kw=['N + 1', 'lazy loading', 'selectinload', 'joinedload', 'raiseload', 'MissingGreenlet', 'awaitable_attrs', 'eager loading', 'unique', 'index'])

K.lesson('race', 'Two customers, one last book', fill('''
<p>A couple keeps a shopping list on the fridge. It says six eggs. She sees it, thinks about breakfast, and goes to change it to five. At the same moment he has read six as well, thought about a cake, and writes five. They used two eggs. The list says five. Neither made a mistake that they could have noticed, and no one will find out until an egg is missing.</p>
<p>Both read a number, thought, and wrote back a number that was based on the old one. The second writer destroyed the change of the first. In databases this is called a <b>lost update</b>. The list is a row in a table, the two people are two requests, and the thinking is your Python code between the SELECT and the UPDATE. The difference is scale. A couple meets at the fridge once a week. A shop with a popular offer has a hundred people at the same row in the same second.</p>
<h3>Transactions do not solve it by themselves</h3>
<p>You may expect that a transaction protects you. It guarantees that all statements in it count or none, and that others do not see your unfinished changes. It does not promise that a value you read is still true when you write. PostgreSQL uses a level called <b>read committed</b> unless you ask for another: each statement sees what was committed before the statement began. Your SELECT saw six. That was true then.</p>
<p>In the previous program the line <code>book.stock -= qty</code> has exactly this weakness. The rule in the table stops a negative number, but it does not notice that two sales were counted as one.</p>
<p>In the animation, choose how the code sells and step through. Take the naive way first, with one book and three buyers. Look at what each buyer holds in memory at the moment of writing.</p>
[[viz]]
<p>With the naive way each buyer had a private copy of the number, and each wrote its own copy minus one. The table looked healthy at every step. With the lock, buyers formed a queue inside the database, and each read the newest value. With the single statement no copy existed at all. With the version number the second write found nothing to change and the code noticed.</p>
<h3>Three cures</h3>
<p><b>Lock the row.</b> <code>session.get(Book, 1, with_for_update=True)</code> sends <code>SELECT ... FOR UPDATE</code>. PostgreSQL gives the row to one transaction, and everybody else who asks for it in the same way waits until that transaction ends. This is called a pessimistic lock, because it expects trouble. Ordinary readers are not disturbed.</p>
<p><b>Do it in one statement.</b> <code>UPDATE book SET stock = stock - 1 WHERE id = 1 AND stock &gt;= 1</code>. The subtraction happens in the database, on the current value. If the condition is false, no row changes, and <code>RETURNING</code> gives nothing back. That is how you learn that the book is sold out.</p>
<p><b>Check a version.</b> Each row has a version number that grows with each change. The update says: change it, if the version is still the one I read. If somebody was faster, no row matches. SQLAlchemy does this for you when you name the column in <code>version_id_col</code>, and raises <code>StaleDataError</code>. Your code reads again and retries. This is an optimistic lock. It expects peace and pays only when there is trouble.</p>
<h3>Ten buyers at PostgreSQL</h3>
<p>The program puts 6 books on the shelf and lets 10 customers buy at the same moment, once with each way. Between reading and writing it waits 20 ms, as a real endpoint would when it calculates a price.</p>
[[prog]]
[[notes]]
<p>The naive way sold 10 books, and the table still says that 5 are left. Six books became fifteen. All ten read 6 before anyone had written, and all ten wrote 5. Every request ended with success. The three other ways sold 6 and turned 4 customers away, and 0 are left. The last line says that the version numbers forced some retries, which is the price of that way.</p>
<p>Work it through by hand with the lock. The first of the ten gets the row, reads 6, waits 20 ms, writes 5, commits. Only then does the second one get the row, and it reads 5. The six sales happen one after another and take about 6 times 20 ms, which is 120 ms. The naive way needed only 20 ms for all of them, because it did them at the same time, and that is also why it was wrong. Correctness costs a queue, and the length of the queue is decided by how long you hold the lock.</p>
<h3>Choosing, and the price of each</h3>
<p>If the change fits into one statement, use one statement. Nothing is held longer than the statement takes, and there is nothing to retry. Counters, stock and balances usually fit.</p>
<p>If you must think in Python between reading and writing, lock the row and keep the thinking short. Never call another service while you hold the lock. And if one transaction locks several rows, always lock them in the same order, for example by id. Suppose one request locks book 1 and wants book 2, while another holds book 2 and wants book 1. Both wait for ever. This is a <b>deadlock</b>. PostgreSQL notices after one second by default and ends one of the two with an error, which your code should catch and retry.</p>
<p>If a person thinks between reading and writing, use a version. Someone opens a form, drinks a coffee and presses Save after ten minutes. You cannot hold a lock that long. Send the version with the form, and answer 409 when it no longer fits. For such cases show the person both texts instead of retrying silently.</p>
[[deep]]
<h3>How it shows itself</h3>
<p>Lost updates leave no error in the log. You find them when numbers disagree: the stock says 5, and the orders table has ten orders for six books. That suggests a check. Once a night, add up the orders, compare with the stock, and raise an alarm when they differ. And write one test that fires twenty requests at once at every endpoint that changes a number. Chapter 1.3 shows how.</p>
<p>Many believe that such races are too rare to matter. The window here is 20 ms. With one sale a minute, two sales meet about once in fifty hours, if they come at random. On the day of the big offer they meet all the time, and that is the day when it is expensive.</p>
<p>Never write back a number that you worked out from an old copy. Change it in one statement, lock it first, or prove with a version that it is still the same.</p>
''', viz=viz('pyrace'), prog=server('sa_race', 'Ten sessions write to one row at the same time.', needs=('pg',)),
    notes=lines(SRC('sa_race'), [
        ('"version_id_col": version', 'SQLAlchemy adds the version to the WHERE of every UPDATE of this class and raises it by one.'),
        ('await asyncio.sleep(0.02)', 'Stands for the thinking between reading and writing.'),
        ('with_for_update=True', 'SELECT ... FOR UPDATE. The row belongs to this transaction until it ends.'),
        ('Book.stock >= 1)', 'The condition is checked by the database at the moment of the change.'),
        ('populate_existing=True', 'Read the row again, and do not take the old object from the identity map.'),
        ('except StaleDataError', 'No row had the version we read. Roll back and start again.')]),
    deep=deep('stricter isolation levels', '<p>PostgreSQL can also do the checking for you. On the level repeatable read, an UPDATE of a row that somebody changed after your transaction began fails with the error code 40001. On the level serializable, the database also notices conflicts between rows that you only read. You set it with <code>create_async_engine(url, isolation_level="REPEATABLE READ")</code>. The database then finds the conflict, but your code must still retry the whole transaction. For a rule that spans several rows, such as at least one doctor on duty, serializable is often the simplest right answer.</p>')),
    kw=['lost update', 'race condition', 'FOR UPDATE', 'with_for_update', 'optimistic lock', 'version_id_col', 'StaleDataError', 'read committed', 'deadlock', 'isolation level', 'RETURNING'])

K.lesson('pool', 'The connection pool under load', fill('''
<p>A small library owns three copies of a popular book. The first three readers take them home. The fourth stands at the desk and waits. If the readers bring the book back the same evening, three copies serve a whole village. If one of them goes on holiday with the book in the suitcase, the queue grows, and buying a fourth copy helps for about a day.</p>
<p>The books are the open connections of the pool. The readers are requests. The holiday is a request that takes a connection and then does something else for a long time. The library can buy as many copies as it can pay for. A pool cannot grow freely, because every connection costs memory on the database server, and PostgreSQL refuses new ones above a fixed number.</p>
<h3>Four numbers</h3>
<p>A SQLAlchemy engine has four settings that matter. <code>pool_size</code> is how many connections it keeps open, 5 by default. <code>max_overflow</code> is how many extra ones it may open when all of those are lent out, 10 by default. The extra ones are closed again when they come back. <code>pool_timeout</code> is how long a request waits for a connection before it gives up, 30 seconds by default. <code>pool_pre_ping</code> tests a connection before lending it, so that a request does not get one that died in the night.</p>
<p>So a default engine works with up to 15 connections. The animation shows requests as rows on a time line. All arrive at second 0. Try the first suggestion below it, where each request keeps its connection for 5 seconds, and then the second, with the same pool and 1 second.</p>
[[viz]]
<p>The pool had two connections in both cases. When each was held for 5 seconds, only two requests worked at a time, and the last ones ran out of patience and failed. With 1 second all six finished after 3 seconds. The database was hardly busy in either case. The connections were lent out and idle.</p>
<h3>Measured with PostgreSQL</h3>
<p>The program sends 8 requests at once. Each borrows a connection for 0.3 seconds, and three differently sized pools have to cope. Then it asks PostgreSQL how many connections it sees, and at last it does something forbidden with one session.</p>
[[prog]]
[[notes]]
<p>With 8 connections everybody finished after 0.3 s. With 2 plus 2 extra, four worked at a time, so there were two rounds and the last finished after 0.6 s. The third pool has 2 connections and a patience of half a second. At 0.3 s the second pair got its turn. The other four had to wait until 0.6 s, but their patience ended at 0.5 s. So 4 of 8 failed. The error is called TimeoutError and mentions the QueuePool limit. When you see it in a log, the first question is not how to make the pool bigger. Ask who is holding the connections.</p>
<p>The next lines look from the other side. Three open connections were seen by PostgreSQL, and the pool reports 3 checked out. After the blocks ended, 3 are in the pool and none are lent out. They are still open. That is the whole point of a pool. The line after it shows that this server allows 100.</p>
<p>The last two lines are about sessions. Two tasks used one session at the same time, and SQLAlchemy raised an error. This happens when somebody writes <code>asyncio.gather</code> over two queries with the same session to save time. Give each task its own session, as the last line does, and remember that each then takes its own connection. A request that uses three at once needs three times the pool.</p>
<h3>How many do you need</h3>
<p>There is a simple formula, known as Little&#39;s law. The number of busy connections is the number of requests per second times the seconds that each request holds one. With 200 requests a second and 20 ms each, that is 200 times 0.02, which is 4. A pool of 5 with some overflow is enough, on average. If one slow call inside the transaction makes it 500 ms, the same traffic needs 100 connections, and no pool will save you.</p>
[[cards]]
<p>System Design explains Little&#39;s law in its chapter on numbers, if you want to see where it comes from. Here the practical lesson is that the time you hold a connection is the factor you control best.</p>
<p>More connections do not mean more speed. A database server with 8 processor cores can calculate about 8 things at once. If 200 connections are active, they take turns and slow each other down. Large pools move the queue from your app into the database, where it does more harm. A total of a few dozen active connections is enough for many services.</p>
<h3>Many processes, one database</h3>
<p>Each process has its own pool. Ten copies of the app with four processes each and the default of 15 make 600 possible connections against a limit of 100. The app then works in quiet hours, and at the busiest moment new connections fail with too many clients already. Two cures exist. Make the pools small, for example 3 with 2 extra. Or place a <b>connection pooler</b> such as PgBouncer between the app and the database. It accepts thousands of cheap connections from the apps and shares a few real ones among them.</p>
<p>FastAPI offers a third tool since version 0.163.0. <code>Depends(get_session, max_concurrency=5)</code> lets at most five requests hold a session, and the others wait before they get one. It keeps the queue in one visible place.</p>
<h3>What to watch</h3>
<p>Write <code>engine.pool.status()</code> into your metrics, above all the number of connections that are lent out. If it stays at the maximum, you are near the edge. On the database, the view <code>pg_stat_activity</code> lists every connection and its state. The state idle in transaction means that a transaction is open while the app does something else. That is the reader on holiday. Set <code>idle_in_transaction_session_timeout</code> in PostgreSQL to end such connections after a while.</p>
<p>A pool is a small number of expensive things that many share. Give them back quickly, count them across all processes, and treat a timeout as a question about who is holding on.</p>
''', viz=viz('pypool'), prog=server('sa_pool', 'It uses pg_sleep to hold connections for a fixed time.', needs=('pg',)),
    notes=lines(SRC('sa_pool'), [
        ('async with engine.connect() as conn', 'Borrow. At the end of the block the connection goes back.'),
        ('SELECT pg_sleep(0.3)', 'The database waits 0.3 s, so the connection is held for a known time.'),
        ('except PoolTimeout', 'Nobody returned a connection within pool_timeout.'),
        ('FROM pg_stat_activity', 'The list of connections as the server sees it.'),
        ('# WRONG: one session', 'Two tasks, one session. This is the mistake that asyncio.gather invites.')]),
    cards=fxs(fx("Busy connections (Little's law)", 'requests per second &times; seconds each one is held', '200 &times; 0.02 = 4.', key=True),
              fx('Connections the database may see', 'processes &times; (pool_size + max_overflow)', 'Must stay below max_connections minus the reserved ones.', key=True),
              fx('Time until the last of n requests is done', 'rounds &times; hold, with rounds = n / (pool_size + max_overflow), rounded up', '8 requests, 4 connections, 0.3 s each: 2 rounds, 0.6 s.'))),
    kw=['connection pool', 'pool_size', 'max_overflow', 'pool_timeout', 'pool_pre_ping', "Little's law", 'QueuePool', 'PgBouncer', 'pg_stat_activity', 'idle in transaction', 'max_concurrency'])

K.lesson('alembic', 'Alembic: a diary of changes to the tables', fill('''
<p>A choir sings from printed sheets. In spring the conductor changes two bars. If she only tells the people who are in the room, the others sing the old version in the concert. So she sends a numbered note: change 14, page 3, these two bars. Every singer keeps the notes in order. Someone who was away for a month takes notes 11 to 14 and arrives at the same music as everybody else.</p>
<p>The tables of your database need the same notes. Your laptop has a database, and so do your colleague, the test server and production. When you add a column to a model, all of them need that column. The code travels through version control, but tables live outside it. A <b>migration</b> is a numbered note that changes the tables from one state to the next, and <b>Alembic</b> is the tool from the authors of SQLAlchemy that writes and applies these notes. The comparison fails in one respect. A singer can cross out a change. A migration that deleted a column cannot bring the data back.</p>
<h3>Why create_all is not enough</h3>
<p>The programs so far called <code>Base.metadata.create_all</code>. It creates tables that do not exist, and it ignores those that do. Add an attribute to a model and call it again, and nothing happens. The first query then fails, because the column is not there. On your laptop you delete the database and start again. In production you cannot.</p>
<p>The next idea is to write the SQL by hand and send it to a colleague who runs it. After a few months nobody knows which statements ran on which server. So we need three things. Each change must be a file, kept with the code. The files must have an order. And each database must remember how far it has come.</p>
<h3>How Alembic keeps track</h3>
<p>Each migration file has an identifier, its <b>revision</b>, and names the one before it in <code>down_revision</code>. The files form a chain. In the database Alembic keeps a tiny table, <code>alembic_version</code>, with one row that holds the revision of the last applied file. The command <code>alembic upgrade head</code> reads that row, follows the chain to its end, which is called the <b>head</b>, and runs what is missing. A new database starts at the beginning, and one that is two behind gets two.</p>
<p>A file contains two functions. <code>upgrade()</code> makes the change, <code>downgrade()</code> reverses it. You rarely write them from nothing. <code>alembic revision --autogenerate</code> compares your models with the actual tables and writes the difference.</p>
<h3>A complete run</h3>
<p>The program creates a project, writes the first migration from two models, applies it, changes a model, writes the second migration, shows its SQL and takes one step back. It calls Alembic from Python so that everything is in one file. In daily work you type the commands that follow the output.</p>
[[prog]]
[[notes]]
<p>The first line lists what <code>alembic init</code> created. <code>env.py</code> connects Alembic to your models and your database. It is the file you edit once. <code>versions</code> will hold the notes. Then autogenerate compared two models with an empty database and wrote both <code>create_table</code> calls, the author first, because books point to authors.</p>
<p>After the upgrade the current revision is 0001. Then the model got a column for the ISBN and an index on the author. The second file contains only these two differences, and in <code>downgrade()</code> the reverse in reverse order. Then comes the SQL, printed and not executed. Read this before each release, or give it to the person who looks after the database. The third statement of the three is Alembic moving its own marker. At the end the program went one step back, and the current revision is 0001 again.</p>
<p>These are the same steps in the terminal.</p>
[[shell]]
<h3>What autogenerate cannot see</h3>
<p>The Alembic documentation says that autogenerate is not intended to be perfect, and that you must always review what it writes. It sees new and missing tables and columns, changed types, and most indexes. It cannot see a rename, because all it has is the state before and after. A column that is called mail in the table and email in the model looks like one column too many and one too few. It writes a new column and a <code>drop_column</code>. Run that, and all addresses are gone. The next lesson shows it.</p>
<p>It also does not know your data. If a new column is computed from old ones, you have to write the UPDATE yourself with <code>op.execute()</code>. In such a file, do not import your models. The model will change later, and then the old migration, which must run on every new database for years, breaks. Write plain SQL there.</p>
<h3>Two people, two heads</h3>
<p>Ann and Ben both create a migration on Monday. Both name 0002 as the one before. After the merge the chain has two ends, and <code>alembic upgrade head</code> stops with the message that there are multiple heads. This is a good error. Either change <code>down_revision</code> in the file that is not applied anywhere yet, or let <code>alembic merge heads</code> write an empty file that joins both. Run <code>alembic heads</code> in your automatic build and let the build fail when it prints more than one line.</p>
<p>A second useful check is <code>alembic check</code>. It fails if the models and the migrations differ, which means that somebody changed a model and forgot the migration.</p>
<h3>Who runs it, and when</h3>
<p>It is tempting to run the upgrade at the start of the app. With four processes, four start it at the same time and get in each other&#39;s way. Run it once as its own step of the deploy, before the new code starts. This order has a consequence that people overlook. For a while the new tables are used by the old code. What that means is the subject of the next lesson.</p>
<p>Many see <code>downgrade()</code> as their safety net. For development it is handy. In production it is seldom used, because going back would drop the new column together with what customers have written into it since. The usual way out of a bad migration is another migration forward, or a backup.</p>
<p>Migrations are numbered notes that every database applies in the same order. Let the tool write the first draft, and read every line before it runs.</p>
''', prog=server('alembic_real', 'It creates a full Alembic project in a temporary folder.', needs=('pg',)),
    notes=lines(SRC('alembic_real'), [
        ('command.init(cfg, "migrations", template="async")', 'The template for async engines. In the terminal: alembic init -t async migrations.'),
        ('target_metadata = Base.metadata', 'The one edit in env.py that everybody needs: tell Alembic where the models are.'),
        ('autogenerate=True, rev_id="0001"', 'Compare and write a file. Normally Alembic picks a random id, here it is fixed so that the output stays the same.'),
        ('index=True)', 'Version 2 of the models: an index and a column that may be empty.'),
        ('sql=True', 'Print the statements, run nothing.'),
        ('command.downgrade(cfg, "-1")', 'One step back.')]),
    shell=show('The daily commands', '''uv run alembic init -t async migrations
uv run alembic revision --autogenerate -m "add isbn and index"
uv run alembic upgrade head --sql
uv run alembic upgrade head
uv run alembic current
uv run alembic heads
uv run alembic check''', {1: 'Once per project. Then edit env.py.', 2: 'Write a migration from the difference. Read it.', 3: 'Print the SQL without running it.', 4: 'Apply everything that is missing.', 5: 'Where is this database now.', 6: 'More than one line means that two branches must be joined.', 7: 'Fails when a model changed without a migration.'}, lang='shell')),
    kw=['Alembic', 'migration', 'revision', 'autogenerate', 'upgrade head', 'downgrade', 'alembic_version', 'multiple heads', 'alembic check', 'env.py', 'create_all'])

K.lesson('live', 'Changing tables while people use them', fill('''
<p>A town wants to replace a bridge. It could close the old one on Monday and open the new one on Friday. Instead it builds the new bridge beside the old, opens it, leads the traffic over, and tears the old one down when it is empty. This takes longer and costs more, and on no day is the town cut in two.</p>
<p>Your tables carry traffic all day. During a deploy the old and the new version of your code run at the same time, because the copies are replaced one after another. So every change to a table meets both versions. The new bridge is a new column, leading the traffic over is a deploy, and tearing down is a later migration. Unlike a town, you can do all of it within a day. The order is what counts.</p>
<h3>Three ways to hurt yourself</h3>
<p>The first is the rename from the previous lesson. The second is a rule that old rows break. The third is hardly known and has caused many outages: a tiny change that waits for a lock and blocks everyone behind it. The program shows all three on a table with 200,000 customers.</p>
[[prog]]
[[notes]]
<p>Part 1 is the proof of the rename trap. The model says email, the table says mail, and autogenerate suggests a new empty column and a <code>drop_column</code> for the old one. It is a faithful answer to the wrong question. If you mean a rename, write <code>op.alter_column("customer", "mail", new_column_name="email")</code> by hand. Even that is only safe when no running code uses the old name.</p>
<p>In part 2 a required column was added in one step. PostgreSQL refused, because the 200,000 existing rows would have no value. A default would help, and since version 11 PostgreSQL adds a column with a constant default without touching the rows. But often the right value differs from row to row, and then we need part 3.</p>
<p>Part 3 does it in six small steps. Add the column and allow it to be empty. Fill the old rows in groups of 50,000, each in its own short transaction, so that no row is locked for long. Then add a rule with <code>NOT VALID</code>, which PostgreSQL applies to new rows only and which therefore takes a moment. <code>VALIDATE CONSTRAINT</code> then checks the old rows while others keep reading and writing. After that, <code>SET NOT NULL</code> needs no scan of the table, because a checked rule already proves it. The helper rule goes away. Only one of the six steps touched rows at all.</p>
<h3>The queue behind a waiting lock</h3>
<p>Part 4 needs a closer look. Someone runs a report. It read the customer table, and its transaction stays open for a second. Readers do not disturb each other. Then comes a migration that adds a column. This needs a lock that excludes everybody, for only a moment, but it has to wait until the report ends. Now a web request wants to read one customer. The report would not mind. But PostgreSQL serves locks in order, and the migration stands in front. So the web request waits too. The output says 0.9 s for a query that takes a fraction of a millisecond. If the report had run for ten minutes, the site would have been down for ten minutes, because of a statement that itself needs no time.</p>
<p>In the second attempt the migration says <code>SET lock_timeout = &#39;200ms&#39;</code> first. It waits for a fifth of a second, gives up, and the web request goes through after 0.1 s. The migration failed, and that is fine. Run it again a little later, automatically if you like. Put a lock timeout into <code>env.py</code>, so that every migration has it.</p>
<h3>Add, switch, remove</h3>
<p>Now we can rename the column properly. The general recipe is called <b>expand and contract</b>. First expand: add the new thing without disturbing the old. Then move the code over, version by version. Then contract: remove the old thing when nobody uses it. The rule at every moment is that the version that runs and the one before it must both work with the tables as they are.</p>
<p>Step through the short way first and count how long customers see errors. Then take the careful way. After that, choose a step at which the new code turns out to be broken and is rolled back.</p>
[[viz]]
<p>The short way broke the running code in its first step and kept it broken until the last server was replaced. The careful way had five steps and no failure. More interesting is the rollback. In the careful way you could go back after every step except the last, since only the last one destroys something. That is why the drop should wait. Give it a week. Dropping a column is not urgent.</p>
<h3>Which changes need care</h3>
[[table]]
<p>In words: adding is safe, removing needs a deploy before it, and everything that rewrites or scans a big table needs a plan. The size matters as well. On a table with a thousand rows you may do anything in one step. The recipe is for tables that are large or busy.</p>
<p>An index is a special case. <code>CREATE INDEX</code> blocks all writes until it is finished, which can take minutes. <code>CREATE INDEX CONCURRENTLY</code> does not, but it cannot run inside a transaction. In Alembic you write <code>op.create_index(..., postgresql_concurrently=True)</code> inside a <code>with op.get_context().autocommit_block():</code>. If it is interrupted, an invalid index stays behind that you have to drop.</p>
<h3>What it costs</h3>
<p>Three deploys for one rename is a lot. Often the best answer is not to rename. A column with an ugly name can have a good name in Python: <code>email: Mapped[str] = mapped_column("mail")</code>. The table stays, the code reads well, and there is no migration.</p>
<p>A common wrong belief is that a maintenance window at night makes all of this unnecessary. The window helps with locks. It does not help with the rollback. If the new version turns out to be wrong at nine in the morning, the old one has to run on the new tables, and it only can if you kept the old column.</p>
<p>Every change to a live table should leave both the old and the new code working, should hold locks only for moments, and should give up instead of waiting in the way.</p>
''', prog=server('alembic_live', 'It fills a table with 200,000 rows and lets a report, a migration and a web request meet.', needs=('pg',)),
    notes=lines(SRC('alembic_live'), [
        ('produce_migrations(', 'The part of Alembic that autogenerate uses: compare the tables with the model and list the differences.'),
        ('WHERE id > %s AND id <= %s', 'One group of rows per statement, and each statement is its own transaction.'),
        ('NOT VALID', 'The rule holds for new and changed rows from now on. Old rows are not looked at yet.'),
        ('VALIDATE CONSTRAINT', 'Looks at the old rows with a weak lock, so others may read and write.'),
        ("SET lock_timeout", 'How long a statement may wait for a lock. 0 means without an end, and that is the default.'),
        ('except psycopg.errors.LockNotAvailable', 'The migration gave up. Nothing was changed.')]),
    viz=viz('pyexpand'),
    table=table(['Change', 'Safe in one step', 'If not, do this'], [
        ['Add a column that may be empty, or with a constant default', 'yes', ''],
        ['Add a table', 'yes', ''],
        ['Add a required column', 'no', 'add, fill in groups, NOT VALID rule, validate, SET NOT NULL'],
        ['Drop a column', 'no', 'first deploy code that no longer uses it, then drop'],
        ['Rename a column', 'no', 'expand and contract, or map the old name in the model'],
        ['Add an index on a big table', 'no', 'CREATE INDEX CONCURRENTLY'],
        ['Change the type of a column', 'mostly no', 'a new column with the new type, then as for a rename']])),
    kw=['zero downtime', 'expand and contract', 'lock_timeout', 'NOT VALID', 'VALIDATE CONSTRAINT', 'backfill', 'CREATE INDEX CONCURRENTLY', 'rename column', 'rolling deploy', 'rollback'])

lc(3169, 'Count Days Without Meetings', 'count-days-without-meetings', 'm', 'Sort the intervals and sweep once', 'Like asking when no connection of the pool was in use: sort the busy spans by their start, remember how far the busy time reaches, and add up the gaps.', r'''
def countDays(days, meetings):
    free = 0
    busy_until = 0
    for start, end in sorted(meetings):
        if start > busy_until + 1:
            free += start - busy_until - 1
        busy_until = max(busy_until, end)
    return free + days - busy_until
''', [('countDays(10, [[5, 7], [1, 3], [9, 10]])', 2), ('countDays(5, [[2, 4], [1, 3]])', 1), ('countDays(6, [[1, 6]])', 0)])
lc(2530, 'Maximal Score After Applying K Operations', 'maximal-score-after-applying-k-operations', 'm', 'A heap that always gives the largest', 'Read, change and write back the largest value, k times. A heap plays the part of the locked row: one operation at a time, each on the newest value.', r'''
import heapq


def maxKelements(nums, k):
    heap = [-x for x in nums]
    heapq.heapify(heap)
    score = 0
    for _ in range(k):
        x = -heap[0]
        score += x
        heapq.heapreplace(heap, -((x + 2) // 3))
    return score
''', [('maxKelements([10, 10, 10, 10, 10], 5)', 50), ('maxKelements([1, 10, 3, 3, 3], 3)', 17)])

K.lesson('practice', 'Lab, project files and LeetCode', fill('''
<p>You installed PostgreSQL in chapter 1.1. Add the packages of this chapter to your project. SQLAlchemy 2.1 no longer installs greenlet by itself, the helper that async sessions need, so the square brackets matter.</p>
[[setup]]
[[lab]]
[[leet]]
''', setup=setup('SQLAlchemy and Alembic', [
        ('Every system', 'uv add "sqlalchemy[asyncio]" asyncpg alembic'),
        ('Windows', 'If the connection to localhost is slow, write 127.0.0.1 in the address. Windows may try IPv6 first.'),
        ('macOS and Linux', 'psql -h localhost -U postgres -d bookshop must answer before you go on.'),
        ('Then', 'uv run alembic init -t async migrations, set sqlalchemy.url from your settings in env.py, and set target_metadata.')]),
    lab=lab('give your project a database', '<p>1. Write the models Author and Book in app/db/models.py, with a rule that the stock is never negative. 2. Create the first migration, read it, apply it. 3. Write get_session with scope="function" and a BookRepo. 4. Add GET /authors with the titles of their books. Turn on echo=True and count the statements, first with awaitable_attrs, then with selectinload. 5. Add POST /books/{id}/sell with one UPDATE and RETURNING. Send 20 requests at once with a small script and compare the stock. 6. Add a column isbn, first optional. Look at the SQL with --sql before you apply it. 7. Open psql, type BEGIN and SELECT * FROM book, and leave it open. Run a migration in another window and watch it wait. Then add a lock timeout.</p>'),
    leet=leet('<h3>LeetCode practice</h3><p>One problem about busy time on a line, and one about changing the newest value again and again.</p>')),
    kw=['setup', 'greenlet', 'lab', 'LeetCode', 'intervals', 'heap'])

K.lesson('recap', 'Chapter summary', fill('''
[[recap]]
[[ladder]]
[[files]]
''', recap=recap([
    'The engine lives as long as the process, a session as long as one request. A session collects changes, keeps one object for each row, and sends SQL at the flush.',
    'Put scope="function" on a dependency that commits. By default FastAPI runs the code after yield when the client already has its answer.',
    'Lazy loading in a loop sends N + 1 queries. Name what you need: selectinload for lists, joinedload for single objects.',
    'Read, think, write loses updates. Use one UPDATE with a condition, a row lock, or a version number.',
    'A pool is shared time. Hold connections briefly, and count them over all processes.',
    'Alembic applies numbered changes in order. Autogenerate writes a draft, and it turns a rename into a loss of data.',
    'On live tables: expand, switch, contract. Fill in groups, set a lock timeout, and drop last.'],
    'Next: chapter 1.3, tests on a real database.'),
    ladder=ladder('<p>Write two models, save and load objects with an AsyncSession, and create a table with a migration.</p>',
        '<p>Give each request a session that commits before the answer, load relations in advance, and read the SQL that is sent.</p>',
        '<p>Choose between a single statement, a lock and a version. Size a pool with Little&#39;s law. Fill a new column in groups with a lock timeout.</p>',
        '<p>Plan a type change on a table with a billion rows, with a way back at every step, and show from pg_stat_activity and pg_locks that nobody waited.</p>', title='What to be able to do at each level'),
    files=files('Three tasks: simulate a pool, write a small identity map with change tracking, and put migrations in order.')),
    kw=['summary', 'recap'])

K.quiz('e', 'You call session.add(book) and then print(book.id). What do you see?', ['None, because nothing was sent to the database yet', 'The new id', 'An error', '0'], 0, 'Who hands out the id?', 'add() only notes the object. The database chooses the id when the INSERT is sent, at the flush or the commit.')
K.quiz('e', 'What is the difference between flush and commit?', ['A flush sends the SQL but can still be rolled back, a commit makes it final', 'A flush is the async version of commit', 'A flush writes to disk, a commit does not', 'There is none'], 0, 'One of them can be undone.', 'A flush sends statements inside the open transaction. A commit flushes first and then ends the transaction for good.')
K.quiz('e', 'How long should a session live in a web app?', ['For one request', 'For the whole process', 'For one SQL statement', 'For one user, from login to logout'], 0, 'It stands for one transaction.', 'A shared session mixes the work of several requests, and one rollback would undo all of it. One session per statement would lose the all or nothing of a request.')
K.quiz('m', 'A dependency has yield session, then await session.commit(), and is used with a plain Depends(get_session). The commit fails. What did the client get?', ['A success, because the answer was already sent', 'A 500 error', 'A 409 error', 'Nothing, the connection hangs'], 0, 'When does the code after yield run by default?', 'The default scope runs it after the answer. With scope="function" it runs before, and the failure can become a proper error answer.')
K.quiz('m', 'A page shows 40 authors with their books, and the books are loaded lazily one author at a time. How many queries are sent?', ['41', '2', '40', '1'], 0, 'Do not forget the list itself.', 'One query for the authors and one for each author. selectinload would need 2, a joined load 1.')
K.quiz('m', 'What does MissingGreenlet usually mean in async SQLAlchemy code?', ['An attribute was used that was not loaded, and it cannot be fetched without await', 'The package greenlet has a bug', 'The database is down', 'The pool is empty'], 0, 'Think of author.books.', 'A lazy load would need the network inside an attribute access. Load it in advance with selectinload, or await awaitable_attrs.')
K.quiz('m', 'Autogenerate compares a model with column email to a table with column mail. What does it write?', ['Add email, drop mail', 'Rename mail to email', 'Nothing', 'An error'], 0, 'It sees only before and after.', 'It cannot know that both are the same thing. Applied as written, all addresses are lost. Edit it to a rename, or better, expand and contract.')
K.quiz('h', '10 requests read stock = 6 at the same time and each writes 5. The table has a rule stock >= 0. What does the rule catch?', ['Nothing, because 5 is allowed', 'Nine of the ten writes', 'The last four sales', 'All ten'], 0, 'Is any written value wrong by itself?', 'Each value is fine alone. A rule on a row cannot see that ten sales were counted as one. The program sold 10 books and had 5 left.')
K.quiz('h', 'Which way to sell one book holds a lock for the shortest time?', ['UPDATE ... SET stock = stock - 1 WHERE stock >= 1', 'SELECT ... FOR UPDATE, then an UPDATE from Python', 'LOCK TABLE book', 'All the same'], 0, 'How many messages travel while the lock is held?', 'The single statement needs one trip. With FOR UPDATE the lock lasts over the thinking in Python and a second trip. A table lock stops everybody.')
K.quiz('h', 'The log says QueuePool limit reached, connection timed out, while the database is almost idle. What do you check first?', ['Who holds a connection while doing something else', 'Whether the pool can be made ten times bigger', 'The version of asyncpg', 'The indexes'], 0, 'Lent out, and not working.', 'An idle database with an empty pool means that connections are held without being used, for example during a call to another service. A bigger pool only delays the same failure.')
K.quiz('h', 'A migration ALTER TABLE customer ADD COLUMN note waits behind a long report. What happens to new SELECTs on customer?', ['They wait behind the ALTER', 'They run normally, because reads never block', 'They fail at once', 'They see the new column'], 0, 'Locks are served in order.', 'The ALTER needs an exclusive lock and stands in the queue, and later requests queue behind it. A lock_timeout makes the migration give up instead.')
K.quiz('x', 'You rename a column with expand and contract. After which step can the code no longer be rolled back?', ['After the old column is dropped', 'After the new column is added', 'After the code writes to both', 'After the old rows are copied'], 0, 'Which step destroys something?', 'All others leave the old column in place, and version 2 keeps it filled. This is why the drop waits until the new version has proved itself.')

K.calc('e', 'A page lists 50 authors and loads the books of each one lazily. How many queries?', '51', 'N + 1.', ['1 query for the list.', '50 for the books.', eq('51')], check=51)
K.calc('e', 'Each of those 51 queries needs 1.2 ms including the way. How many ms in total?', '61.2', 'Multiply.', ['51 queries.', '1.2 ms each.', eq('61.2 ms')], check=51 * 1.2, tol=0.001)
K.calc('e', 'With selectinload the page needs 2 queries of 1.5 ms each. How many times faster than 61.2 ms is it?', '20.4', 'Divide the times.', ['2 &times; 1.5 = 3 ms.', '61.2 / 3.', eq('20.4 times')], check=61.2 / 3, tol=0.001)
K.calc('m', '300 requests a second hold a connection for 15 ms each. How many connections are busy on average?', '4.5', "Little's law.", ['15 ms = 0.015 s.', '300 &times; 0.015.', eq('4.5')], check=300 * 0.015, tol=0.001)
K.calc('m', 'A developer adds a call of 400 ms to another service inside the transaction. How many connections are busy now, with the same 300 requests a second?', '124.5', 'Add the times first.', ['15 + 400 = 415 ms = 0.415 s.', '300 &times; 0.415.', eq('124.5, far above any sensible pool')], check=300 * 0.415, tol=0.001)
K.calc('m', '10 requests arrive together. pool_size is 2, max_overflow 2, each request holds its connection 0.5 s. After how many seconds is the last one done?', '1.5', 'Count the rounds.', ['4 connections at most.', '10 / 4 = 2.5, so 3 rounds.', '3 &times; 0.5.', eq('1.5 s')], check=3 * 0.5)
K.calc('m', 'In that case pool_timeout is 0.8 s. How many of the 10 requests fail?', '2', 'Who is still waiting at 0.8 s?', ['Round 1 starts at 0 with 4 requests.', 'Round 2 starts at 0.5 with 4 more.', 'Round 3 would start at 1.0, after the timeout.', eq('2 requests fail')], check=2)
K.calc('h', '5 machines, 4 processes each. PostgreSQL allows 100 connections, 3 are reserved and you keep 7 free for tools. What is the largest whole number for pool_size + max_overflow?', '4', 'Share the rest between the processes.', ['100 &minus; 3 &minus; 7 = 90.', '5 &times; 4 = 20 processes.', '90 / 20 = 4.5, round down.', eq('4')], check=90 // 20)
K.calc('h', '6 sales are made one after another under a row lock, and each holds the lock for 25 ms. How many sales a second can this row handle at most?', '40', 'One at a time.', ['Each sale takes 25 ms = 0.025 s.', '1 / 0.025.', eq('40 a second')], check=1 / 0.025, tol=0.001)
K.calc('x', 'A table has 12,000,000 rows. You fill a new column in groups of 10,000. Each group takes 80 ms, and you pause 20 ms after each. How many minutes does it take?', '2', 'Groups first, then time.', ['12,000,000 / 10,000 = 1,200 groups.', '80 + 20 = 100 ms per group.', '1,200 &times; 0.1 s = 120 s.', eq('2 minutes')], check=12_000_000 / 10_000 * 0.1 / 60, tol=0.001)

K.assign('pool_sim', 'm', 'Simulate a connection pool',
         'Write <code>pool_times(n, size, overflow, hold, timeout)</code>. n requests arrive at time 0. At most size + overflow work at once, and each keeps its connection for hold seconds. The others wait in order. A request that would have to wait timeout seconds or longer fails. Return a list with the finish time of each request, or the text "timeout".',
         '''def pool_times(n, size, overflow, hold, timeout):
    # remember for each connection when it becomes free
    return []
''',
         [('pool_times(8, 8, 0, 3, 50)', [3] * 8), ('pool_times(8, 2, 2, 3, 50)', [3, 3, 3, 3, 6, 6, 6, 6]),
          ('pool_times(8, 2, 0, 3, 5)', [3, 3, 6, 6, 'timeout', 'timeout', 'timeout', 'timeout']), ('pool_times(0, 5, 10, 1, 30)', [])],
         '''import heapq


def pool_times(n, size, overflow, hold, timeout):
    free_at = [0] * (size + overflow)
    out = []
    for _ in range(n):
        start = free_at[0]
        if start >= timeout:
            out.append("timeout")
            continue
        heapq.heapreplace(free_at, start + hold)
        out.append(start + hold)
    return out
''',
         'Keep a list with the time at which each connection becomes free. The next request takes the smallest one. A heap gives you the smallest quickly.',
         'A failed request never takes a connection, so it must not change the list. These are the three pools of the program, with 3 in place of 0.3 s.')
K.assign('mini_session', 'h', 'A small session with an identity map',
         'Write a class <code>MiniSession(table)</code>, where table is a dict from id to a dict of values. <code>get(id)</code> returns an object for the row, always the same one for the same id, or None. The object is a plain dict that the caller may change. <code>flush()</code> compares each loaded object with what was read, writes only changed keys into the table, and returns a sorted list of (id, changed keys sorted). <code>sent</code> counts reads and writes: a first get of a row counts 1, a changed row in flush counts 1.',
         '''class MiniSession:
    def __init__(self, table):
        self.table = table
        self.sent = 0

    def get(self, id):
        return None

    def flush(self):
        return []


def demo_session():
    table = {1: {"name": "Frank", "year": 1920}, 2: {"name": "Ursula", "year": 1929}}
    s = MiniSession(table)
    a, b, c = s.get(1), s.get(1), s.get(2)
    a["name"] = "F. Herbert"
    first = s.flush()
    return [a is b, s.get(9), first, s.flush(), s.sent, table[1]["name"], c["name"]]
''',
         [('demo_session()', [True, None, [[1, ['name']]], [], 4, 'F. Herbert', 'Ursula']),
          ('MiniSession({}).flush()', [])],
         '''class MiniSession:
    def __init__(self, table):
        self.table = table
        self.sent = 0
        self.objects = {}
        self.before = {}

    def get(self, id):
        if id in self.objects:
            return self.objects[id]
        self.sent += 1
        if id not in self.table:
            return None
        self.objects[id] = dict(self.table[id])
        self.before[id] = dict(self.table[id])
        return self.objects[id]

    def flush(self):
        out = []
        for id in sorted(self.objects):
            now, old = self.objects[id], self.before[id]
            changed = sorted(k for k in now if now[k] != old.get(k))
            if changed:
                self.sent += 1
                for k in changed:
                    self.table[id][k] = now[k]
                self.before[id] = dict(now)
                out.append([id, changed])
        return out


def demo_session():
    table = {1: {"name": "Frank", "year": 1920}, 2: {"name": "Ursula", "year": 1929}}
    s = MiniSession(table)
    a, b, c = s.get(1), s.get(1), s.get(2)
    a["name"] = "F. Herbert"
    first = s.flush()
    return [a is b, s.get(9), first, s.flush(), s.sent, table[1]["name"], c["name"]]
''',
         'Keep two dicts: the objects you handed out, and copies of the values as they were read. The difference between them is the UPDATE.',
         'This is the core of a real session. After a flush the remembered copy must be renewed, or the same change would be sent twice. A row that does not exist is asked for each time, so it counts as sent.')
K.assign('migration_chain', 'm', 'Put migrations in order',
         'Each migration is a pair (revision, down_revision), and the first one has down_revision None. Write <code>upgrade_path(migrations, current)</code>. current is the revision the database is at, or None for a new one. Return the list of revisions to run, in order. If the chain has more than one end, return the text "multiple heads: " followed by the ends, sorted and joined with ", ".',
         '''def upgrade_path(migrations, current):
    return []
''',
         [('upgrade_path([("0002", "0001"), ("0001", None), ("0003", "0002")], None)', ['0001', '0002', '0003']),
          ('upgrade_path([("0002", "0001"), ("0001", None), ("0003", "0002")], "0002")', ['0003']),
          ('upgrade_path([("0001", None)], "0001")', []),
          ('upgrade_path([("0001", None), ("b7", "0001"), ("a4", "0001")], "0001")', 'multiple heads: a4, b7')],
         '''def upgrade_path(migrations, current):
    parents = {down for _, down in migrations}
    heads = sorted(rev for rev, _ in migrations if rev not in parents)
    if len(heads) > 1:
        return "multiple heads: " + ", ".join(heads)
    after = {down: rev for rev, down in migrations}
    path = []
    while current in after:
        current = after[current]
        path.append(current)
    return path
''',
         'A head is a revision that no other migration names as its down_revision. Then follow the chain from current to the end.',
         'This is what alembic upgrade head does. The order of the files in the folder does not matter, only the links between them.')

spread(K, 12)

K.must('Session', 'One engine per process, one AsyncSession per request. add and attribute changes are notes. flush sends SQL, commit makes it final. One row is one object within a session. expire_on_commit=False in async code.')
K.must('Commit in time', 'Depends(get_session, scope="function") commits before the answer. With the default scope a failed commit happens after the client was told that all went well.')
K.must('Loading', 'N + 1: one query for the list and one for each row. selectinload for lists, joinedload for single objects, raiseload("*") in tests. MissingGreenlet means that something was not loaded.')
K.must('Races', 'Read, think, write loses updates under read committed. One UPDATE with WHERE and RETURNING, or with_for_update, or version_id_col with a retry. Lock several rows in a fixed order.')
K.must('Pool', 'Defaults: pool_size 5, max_overflow 10, pool_timeout 30 s. Busy connections = requests per second times seconds held. Processes times (size + overflow) must fit into max_connections.')
K.must('Migrations', 'alembic revision --autogenerate, read it, alembic upgrade head. Renames appear as drop and add. On live tables: expand, switch, contract, fill in groups, NOT VALID then VALIDATE, lock_timeout, indexes CONCURRENTLY.')

T = K.topic(
    slug='py-sqlalchemy-async', topic='py-sqlalchemy-async',
    step=(1, 'A FastAPI service with a real database', 'py-p1', 'Turn FastAPI into a service that a team can run: a project layout with settings, lifespan, one error shape and a login wired once, then SQLAlchemy 2.1 and Alembic on PostgreSQL, tests on a real database, and background work.', 'Advanced'),
    title='SQLAlchemy 2.1 and Alembic: a real database behind the API', short='SQLAlchemy 2.1 and Alembic', badge='1.2', minutes=140,
    lead='Give your API a real PostgreSQL database. You learn what a session does and when it sends SQL, how to commit before the answer leaves, how to load related rows in two queries, how to sell the last book only once, and how to change tables while people use them.',
    desc='SQLAlchemy 2.1 with asyncio on PostgreSQL 16: models with Mapped, the session, identity map and unit of work, one session per FastAPI request with scope function, N + 1 and selectinload, joinedload and raiseload, lost updates with FOR UPDATE, atomic UPDATE and version numbers, the connection pool with real timeouts, Alembic autogenerate, multiple heads, and migrations without downtime with NOT VALID, batches and lock_timeout. Every program ran on a real PostgreSQL server.',
    summary='Async sessions, commit before the answer, N + 1, lost updates and locks, the connection pool, Alembic, migrations without downtime.',
    keywords=['SQLAlchemy', 'AsyncSession', 'Alembic', 'PostgreSQL', 'N + 1', 'selectinload', 'lost update', 'connection pool', 'migration', 'zero downtime'],
    recap='<p>A session collects changes for one request and commits before the answer. Load related rows in advance, change numbers in one statement or under a lock, hold connections briefly, and change live tables in small steps that the old code survives.</p>',
    added='2026-12-25', leet=leet_items())
