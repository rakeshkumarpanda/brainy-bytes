# Production web backends 3.1: a fast Django and an async Django. Checked against the Django 6.1 release notes and docs
# (fetch modes, cache framework, asynchronous support, databases, all read in the stable/6.1.x branch), asgiref 3.14.0,
# psycopg-pool 3.3.4, the reports of Valve (December 2015) and Facebook (September 2010), and real runs on
# PostgreSQL 16 and Redis. All programs run on the build machine, see tools/python-build/PROD.md.
import os

from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, setup, lab
from coreaikit import versus, recap, src
from pykit import chapter, server, local, run, lc, leet, files, leet_items, show, fill, lines, spread

chapter('py-django-async-perf')
K = Kit()
HERE = os.path.dirname(os.path.abspath(__file__))


def SRC(key):
    return open(os.path.join(HERE, 'src', key + '.py'), encoding='utf-8').read()


for key in ('dj_budget', 'dj_fetch', 'dj_less', 'dj_cache', 'dj_stampede', 'dj_async', 'dj_async_orm', 'dj_pool'):
    K.code(key, SRC(key), long=True)

K.lesson('budget', 'Count the queries before you change anything', fill('''
[[src]]
<p>A family wants to spend less. The father sells the second car, the mother cancels the newspaper, and at the end of the month nothing has changed. Then somebody writes down every single payment for a week. It turns out that forty small orders of food were the problem, and nobody had thought of them, because each one was only a few coins.</p>
<p>A slow web page is like that. People buy a larger server, change the template engine, or read about caching. The list of payments of a Django page is the list of its <b>queries</b>, the questions that it sends to the database. In most slow Django pages this list is long, and each entry on it is quick. So nobody finds it in the log of slow queries.</p>
<p>The family can decide to eat at home. You cannot decide to ask nothing. The aim is not zero queries. It is a number that you know, and that does not grow with the number of rows on the page.</p>
<h3>Why the queries are hidden</h3>
<p>Django reads from the database when you touch something, and that is comfortable. <code>book.author</code> looks like reading an attribute. If the author is in memory, it is one. If he is not, Django sends a query, waits for the answer, and gives you the object, all behind this dot. In a template you do not even see the parentheses of a function call. The person who writes <code>{{ b.author.name }}</code> into the HTML may never have seen the model.</p>
<p>You know the name of this from the chapter about the ORM and again from chapter 1.2: <b>N + 1</b>. One query for the list, and one more for each of its N rows. Here the topic is how to see it before your users feel it.</p>
<h3>What a query costs</h3>
<p>Say that the database needs 0.2 ms to find one author, and the way there and back through the network takes 0.8 ms. That is 1 ms. Ten books with an author each cost 10 ms, and nobody complains. The shop grows, the page shows 100 books, and it is 100 ms. Then a colleague adds a second detail for each row, and it is 200 ms. No line of the code is slow. The page is.</p>
<p>And the database pays as well. With 50 visitors per second the page sends 10,000 queries per second in place of 50. The time that hurts first is often not the one on your page, but the one of all the others who stand in the same queue.</p>
<h3>A counter in the middle</h3>
<p>Django has a hook for exactly this, <code>connection.execute_wrapper</code>. It puts your function around every query that is sent inside a <code>with</code> block. A <b>middleware</b>, a function that every request passes on its way in and out, can open this block, count, and write the result into a header of the answer. If the number is above a <b>budget</b> that you have chosen, it complains and names the query that was repeated most.</p>
<p>The program is a whole Django site in one file, which is allowed and handy for experiments. It has two views that make the same HTML. In the first, the template asks for the author of each book and calls a harmless looking method of the model. Before you read the output, work out how many queries the slow view needs for 10 books and for 100.</p>
[[prog]]
[[notes]]
<p>For 10 books there were 21 queries. One for the list, ten for the authors, ten for the method <code>other_books</code>. For 100 books there were 201. The formula is 1 + 2 &times; n, and the page has two hidden queries per row and not one. The budget of 5 was exceeded, and the message names the culprit: the same SELECT on the table of authors, 100 times.</p>
<p>The quick view needed 1 query, for 10 books and for 100. <code>select_related</code> joined the author to the book, and <code>annotate</code> let the database count the other books of this author. The last lines show that both views send exactly the same HTML. The user sees no difference except the time.</p>
<p>Look at the last line too. In a test, <code>assertNumQueries(1)</code> failed with "21 queries executed, 1 expected". This is the cheapest protection there is. The test costs one line, and it fails on the day on which somebody adds a detail to the template, and not three months later in production.</p>
<h3>Write the test so that it can fail</h3>
<p>A test with one book in the database proves nothing, because 1 + 2 &times; 1 is 3, and that looks fine. Create at least three rows with different relations. Better still, count once with 3 rows and once with 6 and demand that both numbers are equal. Then the test does not care whether the page needs 4 or 7 queries. It only forbids growth, and that is the real rule.</p>
<p>Users who are logged in cost queries of their own, one for the session and one for the user. Include them in the budget, or your number will never fit.</p>
<h3>Where to look while you work</h3>
<p>On your own computer the package django-debug-toolbar shows all queries of a page with their time and marks the repeated ones. In production you use what chapter 2.2 taught: the number of queries as a histogram with the route as label, and a trace in which N + 1 looks like a staircase. The header <code>X-Queries</code> from the program is useful in both places. Show it only to your own people, since a stranger learns something about your code from it.</p>
<p>There is one counter that many beginners use and that is a trap. <code>connection.queries</code> is only filled when <code>DEBUG</code> is on. In production it is empty, and if DEBUG is on there, the list grows, which is only one of several reasons against that. The wrapper works in both cases and keeps nothing.</p>
<h3>What a good budget is</h3>
<p>A page with a list and a user needs about four to eight queries. Do not fight for the last one. Going from 200 to 6 changes the life of the page. Going from 6 to 3 often costs an hour and a view that nobody can read, and it saves 3 ms. A budget is an agreement for the team, and it may be different for each page. If a report needs 30, write 30 down.</p>
<p>A common belief is that Django is slow because it is Python. Building the HTML for 100 rows takes a few milliseconds. In almost every slow page that you will meet, Python was waiting. Count first, and you know for what.</p>
<p>Know the number of queries of your important pages, and make sure with a test that it does not grow with the rows.</p>
''', src=src('The documentation of Django 6.1 (fetch modes, database access optimization, the cache framework, asynchronous support, databases) and its release notes, asgiref 3.14.0 and psycopg-pool 3.3.4. The basics of the ORM are in the chapter about Django models of this subject, and N + 1 in general is in chapter 1.2. The System Design subject has a chapter about caching. You can read it, but you do not need it here.'),
    prog=server('dj_budget', 'It is a complete Django site in one file, called through the test client.', needs=('pg',)),
    notes=lines(SRC('dj_budget'), [
        ('class Shop(AppConfig):', 'Django wants to know to which app a model belongs. In a normal project the folder says so.'),
        ('def other_books(self):', 'A method like this is where queries hide. The template calls it without parentheses.'),
        ('with connection.execute_wrapper(watch):', 'From here to the end of the block every query goes through watch.'),
        ('sql, times = seen.most_common(1)[0]', 'The text of the SQL has %s in the place of values, so equal queries count as one.'),
        ('Book.objects.select_related("author")', 'One JOIN in place of one query per book.'),
        ('models.Count("author__books")', 'The database counts, over the relation from book to author and back to all his books.'),
        ('with Budget().assertNumQueries(1):', 'In a real test you write self.assertNumQueries.')])),
    kw=['query budget', 'N+1', 'execute_wrapper', 'middleware', 'assertNumQueries', 'CaptureQueriesContext', 'django-debug-toolbar', 'connection.queries', 'select_related', 'annotate', 'template'])

K.lesson('fetch', 'Fetch modes: a new answer to an old problem', fill('''
<p>You stand in the supermarket with a list for your grandmother. The first entry is "the milk I like". You call her, and she tells you. The next one is "the bread I like", so you call again. After the tenth call she asks why you did not read the whole list to her at the start. A more clever shopper says at the first call: while I have you on the line, tell me about all of them.</p>
<p>For twenty years Django was the first shopper. When a relation was missing, it fetched that one relation for that one object. The remedy was to say in advance what will be needed, with <code>select_related</code> or <code>prefetch_related</code>. It works well, and it has a weakness: the view must know what the template will touch. Somebody changes the template, nobody thinks of the view, and N + 1 is back.</p>
<p>Django 6.1, released on 5 August 2026, lets you choose what happens in that moment. The setting is called the <b>fetch mode</b>, and there are three. The comparison with the shopper has a limit, however. Grandmother needs longer for ten answers than for one. For the database, fetching a hundred authors by their numbers takes hardly longer than fetching one, and that is what makes the second shopper so good.</p>
<h3>The three modes</h3>
<p><code>FETCH_ONE</code> is the old behaviour and still the default. <code>FETCH_PEERS</code> is the clever shopper. All objects that came out of the same QuerySet remember each other as <b>peers</b>, equals from the same group. When the first one misses its author, one query fetches the authors of all of them. <code>FETCH_RAISE</code> fetches nothing. It raises the exception <code>FieldFetchBlocked</code>, so a forgotten relation is an error and not a slow page.</p>
<p>You choose the mode for a QuerySet with <code>.fetch_mode(models.FETCH_PEERS)</code>. Step through the loop in each mode and watch the middle column.</p>
[[viz]]
<p>In the default mode the list of queries grew with every book, even when the same author came a second time, because each object looks only at itself. With peers the second query filled in everybody. In the strict mode the loop did not get past the first book.</p>
<h3>The same with a real database</h3>
<p>The program has 50 books by 10 authors in 3 cities. It counts the queries for the author, then goes one step further to the city of the author, then leaves out a long text field with <code>defer</code>. At the end come two cases in which the new mode does not help or helps less than you hope.</p>
[[prog]]
[[notes]]
<p>For the authors the numbers are 51, 2 and an error after 1. The second query of the peers mode is printed. It says WHERE id IN with the list of all needed authors, the same query that <code>prefetch_related</code> would send.</p>
<p>The step to the city shows how the mode travels. With the default there were 101 queries: 1 for the books, 50 for the authors and 50 for their cities. With peers there were 3, one for each level. The authors that were fetched got the mode from the books, and they are peers of each other again. A <code>select_related('author__city')</code> did it in 1.</p>
<p>A deferred field behaves like a relation. 51 queries by default, 2 with peers. Before Django 6.1 a <code>defer</code> that was meant to save memory could make a page fifty times slower, only because someone used the field after all.</p>
<h3>Where it does nothing</h3>
<p>Look at the line with <code>author.books.all()</code>. 10 authors, 11 queries, although the mode was FETCH_PEERS. A fetch mode is for a single thing that belongs to an object: a foreign key, a one to one relation, a deferred field, a generic relation. A list behind an object, such as all books of an author, is a new QuerySet, and Django cannot know what you will do with it. For lists you still need <code>prefetch_related</code>, and it did the job with 2.</p>
<p>In the last case only one book of 50 is used. The peers mode still fetched the authors for all 50. Two queries are no disaster, but if you load 5,000 rows and look at the relation of one, you load a great deal for nothing.</p>
<h3>Which one to choose</h3>
<p>If you know what the page needs, say it with <code>select_related</code>. One query is better than two, and the line documents what the view uses. Use FETCH_PEERS as the net below: in the admin, in templates that others edit, in code where the need is decided late. You can make it the rule for a whole model with a manager, as in the box.</p>
[[manager]]
<p>Use FETCH_RAISE where a hidden query would be really expensive, for example in a serializer for 1,000 rows or in the view behind your busiest page. It also is a good mode for tests. Switch it on in the test settings through the manager, and every forgotten relation shows itself. In production an error is a harder punishment than 50 ms, so most teams use the peers mode there.</p>
<h3>What it costs</h3>
<p>The objects keep a list of each other. The list has weak references, which means that it does not keep an object alive that nobody needs any more. So the memory does not grow. What you pay is a little surprise: a query appears at the first access and not where the QuerySet is written. In a trace you see it in the middle of the rendering. That is normal with this mode.</p>
<p>One old habit is on its way out. <code>select_related()</code> without a name, which followed every relation it could find, is deprecated since 6.1. The documentation recommends naming the relations or using FETCH_PEERS.</p>
<p>It would be wrong to think that N + 1 is solved now and that you can forget it. The default has not changed, lists are not covered, and a loop that sends a query of its own, such as <code>Book.objects.filter(author=a).count()</code>, is not a missing field at all. The counter from the last lesson stays.</p>
<p>Name what you know, let the peers mode catch the rest, and use the strict mode where a hidden query must not happen.</p>
''', viz=viz('pyfetchmodes'), prog=server('dj_fetch', 'It needs Django 6.1 or newer.', needs=('pg',)),
    notes=lines(SRC('dj_fetch'), [
        ('except FieldFetchBlocked as error:', 'The error of the strict mode. It names the model and the field.'),
        ('return lambda: [b.author.name for b in books]', 'The innocent loop. Which queries it sends depends only on how the books were loaded.'),
        ('peers.captured_queries[1]["sql"]', 'The second query of the peers mode.'),
        ("select_related(\"author__city\")", 'Two underscores go one relation further. One query with two JOINs.'),
        ('books.defer("blurb")', 'Do not load this column. Touching it later is a missing field.'),
        ('rows.prefetch_related("books")', 'For lists behind each row this is still the right tool.')]),
    manager=show('shop/models.py', '''class PeersManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().fetch_mode(models.FETCH_PEERS)


class Book(models.Model):
    author = models.ForeignKey("Author", on_delete=models.CASCADE)
    objects = PeersManager()''', {3: 'Every QuerySet that begins with Book.objects has this mode from now on.', 8: 'The name objects replaces the normal manager. The admin uses it too, because it is the first one of the model.'})),
    kw=['fetch mode', 'FETCH_ONE', 'FETCH_PEERS', 'FETCH_RAISE', 'FieldFetchBlocked', 'Django 6.1', 'peers', 'select_related', 'prefetch_related', 'defer', 'manager', 'weak reference'])

K.lesson('less', 'Let the database do the work', fill('''
<p>You want to know how many people live in a town. One way is to ask everyone to come to the market place and then count heads. The other is to call the town hall, where somebody looks into a book and says a number. The answer is the same. In the first case five thousand people left their homes.</p>
<p>A database is the town hall. It has the data, it has indexes, which are sorted lists for finding things quickly, and it was built to count and to add. Your Python process has none of this. Still, a lot of code brings all rows to Python and counts there, since it reads so naturally: <code>if len(orders) > 0</code>.</p>
<p>The people of the town would complain. Rows do not. The first notice you get is a process that is killed because its memory has run out.</p>
<h3>What a row costs in Python</h3>
<p>A row of an order takes a few hundred bytes on the disk. When it arrives, the driver makes Python values out of the bytes, and Django makes an object with a dictionary, a state and the values. For 50,000 rows that is 50,000 objects, all in memory at the same time, because a QuerySet keeps its result for the case that you loop over it again.</p>
<p>So there are three separate savings, and you will see all of them in the output. Fewer <b>rows</b> with a filter, a limit or <code>exists()</code>. Fewer <b>columns</b> with <code>only()</code> or <code>values_list()</code>. And no large <b>result</b> at all, by asking for the answer and not for the data.</p>
<h3>Six jobs, done twice</h3>
<p>The table has 50,000 orders with a note of 400 characters. For each job the program counts the queries and measures the highest point of memory. Watch both columns. In the first three jobs the number of queries is the same, and the difference is only in the other one.</p>
[[prog]]
[[notes]]
<p>To learn whether there is an unpaid order, the first way loaded all 50,000 and needed more than 30 MB. <code>exists()</code> let the database stop at the first one it found. The sum showed the same picture. Both answers are equal, and one of them needed almost nothing.</p>
<p>In the third job you really need all rows, for a file. Here <code>values_list</code> helps, because it gives plain tuples with two values and no objects. The long note is never sent. With <code>iterator()</code> the program holds only 2,000 rows at a time and forgets them afterwards, so the memory stays below 1 MB, for 50,000 rows and for 50 million. This is what the streams from chapter 2.1 need as their source.</p>
<h3>Writing: a thousand walks or one</h3>
<p>The loop with <code>save()</code> sent 1,001 queries. One read the orders, and each order was written alone. At 1 ms each that is a second. <code>bulk_update</code> needed 4: one BEGIN, two UPDATE with 500 rows each, one COMMIT. The orders had been read already.</p>
<p><code>update(cents=F("cents") - 10)</code> needed 1. The <code>F</code> stands for the value of the column in the database, so no order travels to Python at all. It is also the only correct one of the three when others write at the same time. The loop writes back what it read some time ago, and if a customer changed the order in between, his change is lost. Chapter 1.2 calls this a lost update.</p>
<p>There is a price. <code>update()</code> and <code>bulk_create()</code> do not call your <code>save()</code> method and send no signals. If your cache is cleaned by a signal, it will not be. You will meet this again in the next lesson.</p>
<h3>Finding: with and without an index</h3>
<p>The last job looks for the ten orders of one customer. <code>explain(analyze=True)</code> shows how PostgreSQL does it and how long it took. Without an index it says Seq Scan, a walk through the whole table, row by row. With an index on <code>customer</code> it says Bitmap Heap Scan: it looked up the places in the index and then read only those pages. It was more than ten times as fast here, and the distance grows with the table. A walk through ten million rows takes seconds. The index needs about as long as before.</p>
<p>Django creates an index for each foreign key and for each unique field by itself. For all other fields you have to think. Which fields stand in your <code>filter</code> and <code>order_by</code> on busy pages is the question. For a filter on one column and sorting by another, one index with both in this order serves both: <code>models.Index(fields=["customer", "-created"])</code>.</p>
<p>Each index has to be updated with every write, and it takes room in memory. A table with twelve of them is slow to write. PostgreSQL counts in <code>pg_stat_user_indexes</code> how often each one was used. Those with 0 after some weeks can go.</p>
<h3>Deep pages</h3>
<p>One more thing looks harmless. <code>orders[100000:100020]</code> becomes OFFSET 100000, and the database has to walk past a hundred thousand rows to throw them away. Page 5,000 of a list is therefore slow, and robots love page 5,000. Remember the last id you have shown and ask for <code>filter(id__gt=last)[:20]</code>. It is equally quick everywhere. The admin and the normal Paginator also send a <code>count()</code> of the whole table for each page, which hurts from some millions of rows on.</p>
<h3>When objects are right</h3>
<p>If you load 20 books for a page, load them as objects. The code is pleasant, methods of the model work, and the cost does not matter. <code>values_list</code> everywhere makes a program that nobody likes to read. Save where many rows are, and leave the rest in peace.</p>
<p>Many people believe that the database is the bottleneck and must be spared. So they bring the data to Python and calculate there. This makes the database work harder, because reading and sending 50,000 rows is far more work for it than adding them up.</p>
<p>Ask for the answer and not for the data. If you need the data, ask only for the columns, and take it in bites.</p>
''', prog=server('dj_less', 'It fills a table with 50,000 rows first. Memory is measured with tracemalloc, so only the size class is printed.', needs=('pg',)),
    notes=lines(SRC('dj_less'), [
        ('bulk_create([Order(', 'Groups of 5,000 rows in one INSERT each.'),
        ('peak = tracemalloc.get_traced_memory()[1]', 'The highest amount of memory that Python objects needed at the same time.'),
        ('.filter(paid=False).exists()', 'SELECT 1 ... LIMIT 1. The database stops at the first hit.'),
        ('aggregate(Sum(\'cents\'))', 'One row comes back, with one number.'),
        ('.iterator(chunk_size=2000)', 'Uses a cursor on the server and does not keep what was read.'),
        ('few.update(cents=F("cents") - 10)', 'The calculation happens inside the database, for all rows at once.'),
        ('.explain(analyze=True)', 'Really runs the query and reports the plan and the time.')])),
    kw=['exists', 'count', 'aggregate', 'values_list', 'only', 'iterator', 'server-side cursor', 'bulk_update', 'bulk_create', 'F expression', 'explain', 'index', 'Seq Scan', 'OFFSET', 'pagination', 'memory'])

K.lesson('cache', 'The cache framework, and three ways to be wrong', fill('''
<p>A receptionist is asked forty times a day when breakfast is served. The first time she calls the kitchen. Then she writes the answer on a note and puts it next to the telephone. From now on the answer takes a second and the cook is left alone. One day the kitchen changes the time, and nobody tells her. For the rest of the day she gives a friendly, quick and wrong answer.</p>
<p>A <b>cache</b> is this note: a copy of an answer, kept in a place that is quick to read. The kitchen is the database. In Django the note usually lies in Redis, which keeps everything in memory and serves all processes. System Design teaches caching in general. Here you learn how Django does it and where it surprises people.</p>
<p>The receptionist will notice when guests stand in front of a closed door. Your cache will not. Every value in it is a small promise that it is still true, and you have to decide for how long.</p>
<h3>Setting it up</h3>
<p>The setting <code>CACHES</code> names the backend. If you set nothing, Django uses the memory of the process. That is fine on a laptop, and wrong with several workers, as you know from chapter 2.3: each has a cache of its own, and they contradict each other. For production Django has a backend for Redis built in, <code>django.core.cache.backends.redis.RedisCache</code>. It only needs the package <code>redis</code>.</p>
<p>The most useful call is <code>cache.get_or_set(key, function, timeout)</code>. If the key exists, you get its value. If not, the function runs, and its result is stored and returned. The timeout is in seconds. If you give none, it is 300. After that time the value disappears by itself, and this is your insurance: whatever else goes wrong, the wrong answer lives no longer than this.</p>
<h3>Five scenes from the life of a cache</h3>
<p>The program plays five short scenes with a real Redis and a real PostgreSQL. For the first three it counts how many SELECT were sent. The second and the third contain mistakes that you find in many projects.</p>
[[prog]]
[[notes]]
<p>Scene 1 is the good case. The first call needed one query, the next two needed none. The real key in Redis is <code>bookshop:1:price:1</code>. In front of your name stands a prefix, so that two sites can share one Redis, and a version number. If you change the shape of the value in a new release, raise <code>VERSION</code> in the settings, and the new code will never read what the old one wrote. Otherwise a rolling deploy mixes both.</p>
<h3>Wrong number one: nobody told the cache</h3>
<p>In scene 2 the price was changed to 1 with <code>update()</code>, and the cache still says 1001. The function that cleans the cache is connected to the signal <code>post_save</code>, and you know from the last lesson that <code>update()</code> sends no signal. After a normal <code>save()</code> the cache was right, with 1500.</p>
<p>Look at how it is cleaned. The key is deleted, and it is deleted in <code>transaction.on_commit</code>. If you delete it before the commit, another request can come in between, find nothing, read the old price from the database, since yours is not visible yet, and put it back. Then the old price stays for the full timeout, although you have cleaned.</p>
<p>A small gap remains even so. A request may have read the old price just before your commit and write it into the cache just after your delete. It is rare, and it is the reason why a value without a timeout is a bad idea.</p>
<h3>Wrong number two: None means two things</h3>
<p>In scene 3 most books have no discount, so the right answer is None. The first version asked the database in all three calls. <code>cache.get</code> returns None when nothing is stored, and here None was stored. The code could not tell the difference and asked again and again. Pass an object of your own as the default, as the second version does, and the row becomes 1, 0, 0. <code>get_or_set</code> does this correctly by itself.</p>
<p>It is worth a thought which questions have an empty answer. Somebody can ask for a thousand books that do not exist. If "there is none" is not stored, each of these requests reaches the database.</p>
<h3>Wrong number three: the page of somebody else</h3>
<p>Django can cache a whole answer with <code>@cache_page(60)</code>. In scene 5 the view greets the visitor by the name in his cookie. Ann came first. Bob came second and was greeted as Ann. The cache had stored one page for one address, and nobody had told it that the page depends on the visitor.</p>
<p>The header <code>Vary</code> says on what an answer depends. With <code>@vary_on_cookie</code> Django stores one copy for each cookie, and Bob was Bob again. If you use <code>request.session</code> or <code>request.user</code>, Django sets this header for you. If you read the cookie or another header by hand, as here, it does not. And every cache on the way, also the one of a CDN in front of your site, has to respect it.</p>
<p>This happened to a very large shop. On 25 December 2015 some users of Steam saw pages that had been made for others, for about an hour and a half. <a href="https://store.steampowered.com/oldnews/19852" target="_blank" rel="noopener">Valve explained</a> that during an attack a caching rule had been rolled out which wrongly stored answers for people who were logged in. About 34,000 users were affected. Some pages showed an address for bills, a list of purchases or an email address. No line of the shop itself was broken. The cache in front of it had been told to keep too much.</p>
<p>So the safest rule is short. Cache whole pages only for people who are not logged in. For all others cache pieces of data under a key that contains everything on which they depend, for example the number of the user and the language.</p>
<h3>Many at once</h3>
<p>Scene 4 is about the way to Redis. 300 single calls are 300 walks, and one <code>get_many</code> with 300 keys is one. It was more than five times as fast on the same machine, and over a network the distance is larger. N + 1 exists for caches too.</p>
<h3>What it costs</h3>
<p>You have a second place that can fail. If Redis is away, the backend of Django raises an exception, and the page that only wanted to be quick shows error 500. Decide what should happen. For many pages the right answer is to catch the error and ask the database, as long as the database can bear it.</p>
<p>You also have a new class of errors that nobody can repeat, because they are gone after five minutes. Therefore the cache comes last. First count the queries, then add the index, then look whether the page is still slow. A page with 4 quick queries needs no cache, and it is always right.</p>
<p>The belief to give up is that a cache makes a slow thing quick. It makes it quick for the second visitor. The first one still waits, and each time the note is thrown away there is a new first one.</p>
<p>Give every value a timeout, delete after the commit, put everything it depends on into the key, and never store the page of one user for all.</p>
''', prog=server('dj_cache', 'It uses the same one file trick as before, with Redis as the cache.', needs=('pg', 'redis')),
    notes=lines(SRC('dj_cache'), [
        ('"KEY_PREFIX": "bookshop", "TIMEOUT": 300', 'The prefix keeps two sites apart. 300 seconds is the default, written down so that everybody sees it.'),
        ('return cache.get_or_set(f"price:{book_id}"', 'The lambda only runs when the key is missing.'),
        ('Book.objects.filter(id=1).update(cents=1)', 'Goes straight to the database. No save(), no signal.'),
        ('transaction.on_commit(lambda: cache.delete', 'Waits until the new price is visible to everybody.'),
        ('value = cache.get(f"discount:{book_id}", missing)', 'What comes back when nothing is stored must be something that can never be a real value.'),
        ('together = cache.get_many(keys)', 'One question with 300 keys.'),
        ('cache_page(60)(greet)', 'Without Vary there is one copy for everybody.')])),
    kw=['cache', 'Redis', 'CACHES', 'get_or_set', 'timeout', 'invalidation', 'post_save', 'on_commit', 'None', 'sentinel', 'KEY_PREFIX', 'VERSION', 'cache_page', 'Vary', 'vary_on_cookie', 'get_many', 'Steam'])

K.lesson('stampede', 'When everybody wants the value that just ran out', fill('''
<p>A bakery sells one kind of bread that everybody loves. The last loaf goes over the counter, and at this moment fifty people are in the shop. If each of them ran into the bakehouse to bake a loaf for himself, they would stand in each other's way, the oven would be full fifty times, and nobody would have bread for hours. Of course one baker bakes, and the others wait. A shop has walls and eyes. Fifty requests in different processes know nothing of each other.</p>
<p>You have a report that takes 0.3 seconds in the database. It is shown on the start page and stored in the cache for 60 seconds. For 60 seconds everything is wonderful. Then the value disappears, and all requests of this moment find nothing. Each does what your code says: if it is not there, build it. This is called a <b>cache stampede</b>, as with a herd of cattle that starts running all at once.</p>
<h3>Why it is worse than it looks</h3>
<p>Take 200 requests per second and a value that takes 0.3 seconds to build. Until the first one is finished, 60 others have started the same work. Now the database runs the heavy query 60 times at once. It cannot do that in 0.3 seconds, so it takes 3. In these 3 seconds another 600 requests arrive, and they find nothing either. The more it has to do, the longer it takes, and the longer it takes, the more it has to do.</p>
<p>That is how a site can fall at a quiet hour with a cache that has worked for a year. The load did not change. The query became a little slower over the months, and one day it crossed the line.</p>
<h3>A famous example</h3>
<p>On 23 September 2010 Facebook was down for about two and a half hours. It was <a href="https://engineering.fb.com/2010/09/23/uncategorized/more-details-on-today-s-outage/" target="_blank" rel="noopener">described by its engineers</a> on the same day. A value of the configuration was changed to something that the clients regarded as invalid. Every client that saw it in the cache tried to repair it and asked the database. Hundreds of thousands of queries per second arrived. When a query failed, the clients took that as an invalid value again and deleted the key in the cache, so that even more had to ask. The engineers wrote that they had entered a loop that did not allow the databases to recover. In the end they had to take the site down, let the database come to rest, and let people back in slowly.</p>
<p>Two lessons from it fit into any project. An error of the database must never delete a value from the cache. And something has to make sure that only a few can rebuild at the same time.</p>
<h3>Solution one: a lock</h3>
<p>Redis can do something in one step that nobody can interrupt: create a key only if it does not exist. In Django this is <code>cache.add</code>, and it returns True for exactly one caller. Whoever gets True builds the value. The others wait a little and look again.</p>
<p>The lock needs a timeout. If the process that holds it is killed, nobody would delete the lock, and all would wait for ever. With 10 seconds, another one takes over after 10 seconds.</p>
<h3>Solution two: serve the old one</h3>
<p>The better idea for most pages comes from the question why anybody should wait at all. The old report is one minute and one second old. That is no worse than it was a second ago. So do not let it disappear. Store it for an hour, and store beside it until when it counts as fresh. If it is no longer fresh, one request builds a new one, and all others take the old one at once. This is called <b>stale while revalidate</b>, which means: use the old one while the new one is being made.</p>
<h3>Watch the herd</h3>
[[viz]]
<p>Without protection the bars lay on top of each other, and each of them was the same work. With the lock there was one bar, and everybody waited for its end. With the old value there was one bar and nobody waited except the one who built it.</p>
<p>The program does it with 50 threads and a real Redis. All of them start at the same moment.</p>
[[prog]]
[[notes]]
<p>In the first way the report was built 50 times. In the second it was built once, and all 50 had to wait, since there was no old value. In the third it was built once, and 49 of 50 had their answer without waiting.</p>
<h3>The line that is easy to forget</h3>
<p>In our first version of the lock the report was sometimes built twice. It happened like this. Request A looks into the cache and finds nothing. At this moment B finishes, stores the value and removes the lock. Now A asks for the lock, gets it, because it is free, and builds the report again. The remedy is to <b>look again</b> after you have the lock. It is one line, and it is marked in the program. You need it wherever a lock follows a check. In our test it went wrong in one of two runs. With two users it may take a year.</p>
<h3>Different ends</h3>
<p>There is a relative of this problem. A job fills the cache with 10,000 values at night, all with a timeout of one hour. After one hour all of them disappear together. Add a random part to the timeout, for example <code>timeout=3600 + random.randint(0, 600)</code>, and the ends are spread over ten minutes.</p>
<p>And there is the empty cache after a restart of Redis or after an upgrade. The release notes of Django 6.1 mention that pages stored with a Vary header get new keys, so each of them is missing once after the upgrade. If your site can only live with a full cache, a cold one is a risk that you have to plan. Test once, at night, what happens if you empty it.</p>
<h3>Which way to choose</h3>
<p>If an old answer is acceptable for some seconds, take the second solution. If it is not, for example for the number of free seats, take the lock. If the value is needed all the time and takes very long to build, do not build it in a request at all. A job as in chapter 1.4 renews it every minute, and requests only read. For a value that costs one quick query, do nothing. 50 quick queries are no stampede.</p>
<p>You notice the problem as a comb in the graph of the database: a sharp peak exactly every 60 seconds or every hour. When the distance of the peaks equals one of your timeouts, you have found it.</p>
<p>A widespread wrong idea is that a longer timeout solves this. It makes the peaks rarer and not smaller. The one at noon will then be the first that you see.</p>
<p>Let one build and the others live with the old value, look again after you have the lock, and do not let everything end at the same moment.</p>
''', viz=viz('pycacheherd'), prog=server('dj_stampede', 'The 50 threads stand for 50 requests in different processes. They only meet in Redis.', needs=('redis',)),
    notes=lines(SRC('dj_stampede'), [
        ('time.sleep(0.3)', 'The heavy query.'),
        ('if cache.add(key + ":lock", 1, timeout=10):', 'True for exactly one caller. After 10 seconds the lock vanishes even if its owner has died.'),
        ('if (value := cache.get(key)) is None:      # look again', 'The line that was missing in our first version.'),
        ('cache.delete(key + ":lock")', 'In finally, so that an error in the report does not leave the lock behind.'),
        ('cache.set(key, (value, time.time() + fresh_for), keep_for)', 'Fresh for a minute, kept for an hour. The difference is the time in which the old one may help out.'),
        ('start = [], threading.Barrier(50)', 'Lets all threads start together.')])),
    kw=['cache stampede', 'thundering herd', 'lock', 'cache.add', 'stale while revalidate', 'double check', 'jitter', 'timeout', 'Facebook', 'cold cache'])

K.lesson('asgi', 'Async views: what they give and what they do not', fill('''
<p>You need three offers for a new kitchen. You can write to the first shop, wait a week for the answer, then write to the second. Or you write three letters on the same evening. In the second case you wait as long as the slowest shop needs. You did not become quicker, and neither did the shops. You only stopped doing nothing between the letters.</p>
<p>A view that calls three other services is in this position. An ordinary Django view writes one letter at a time, because an ordinary function can wait for only one thing. An <b>async view</b>, written with <code>async def</code>, can start all three and wait for them together with <code>asyncio.gather</code>. You know the event loop from chapter 2.3, and Django can use it.</p>
<p>The picture with the letters hides one thing. If the second letter depends on the answer to the first, there is nothing to gain. A lot of code is of that kind, and first of all most code that uses a database.</p>
<h3>Try the three ways</h3>
[[viz]]
<p>With three times <code>await</code> in a row the times added up, although the view was async. Only <code>gather</code> made them overlap. In the last example the page did not wait for the slow rating and was complete without it. That is often worth more than any speed: a partner who is only nice to have must never decide how long your page takes. In code it is <code>asyncio.timeout(2)</code> around that one call.</p>
<h3>Two kinds of server</h3>
<p>Django can be started in two ways. <b>WSGI</b> is the old standard: one thread serves one request from beginning to end. gunicorn is the usual server for it. <b>ASGI</b> is the async standard, with one event loop for many requests, for example under uvicorn. Every project has a file for each, <code>wsgi.py</code> and <code>asgi.py</code>.</p>
<p>Both can run both kinds of view. Django translates. Under WSGI an async view gets an event loop of its own for the time of the request. Under ASGI an ordinary view runs in a thread. What follows from that is easier to measure than to guess. The program starts a real gunicorn with 4 threads and then a real uvicorn, and calls the same three views.</p>
[[prog]]
[[notes]]
<p>Look at the first two lines. Under plain WSGI, with no change of the server, the view with <code>gather</code> took 0.2 seconds and the other one 0.6. If your only wish is that one page asks three partners together, you need no new server. Write this one view as <code>async def</code> and stop reading here.</p>
<p>The next two lines show the limit. 40 visitors at once needed 2.0 seconds, with the old view and with the async one. There are 4 threads, so 4 visitors are served at a time, ten rounds of 0.2 seconds. The async view could wait cleverly, but it still occupied a thread while it did.</p>
<p>Under ASGI all 40 were done after 0.2 seconds. And now look at the last line, which surprises most people. The old view with <code>time.sleep</code> was just as quick. It did not block the loop, because Django runs it in a thread for this request. 40 requests got 40 threads.</p>
<h3>The missing limit</h3>
<p>So ASGI makes everything better, one could think. Look at the word behind it: one thread for each visitor. With gunicorn, four threads were also a protection. They were the door from chapter 2.3 that lets only so many in. Under ASGI this door is gone. If 500 requests arrive, 500 of them begin, 500 threads run ordinary views, and each opens a connection to the database. The next lesson measures that.</p>
<p>The async view had a thread for each visitor as well. The source of Django 6.1 shows why. At the start and the end of a request Django runs some ordinary functions, for example to close old database connections, and it keeps one thread for each request to run such things. This thread sleeps and costs little. It means that thousands of open connections are possible with Django, and that they are not quite as light as in FastAPI.</p>
<h3>What Django's async is good for</h3>
<p>Three cases. A view that asks several outside services at once. Answers that stay open for long, such as the token streams and Server-Sent Events of chapter 2.1, because a WSGI thread would be occupied for minutes. And a site where most of the time goes into waiting for partners.</p>
<p>It is not good for a normal page that reads five things from the database and shows them. Such a page does not become quicker by a millisecond, and the next lesson shows why. If your whole project is of this kind, stay with WSGI. It is simpler, every package works with it, and its limit is built in.</p>
<h3>A sync middleware in between</h3>
<p>Django's own middleware can do both. An old package from outside may only know the ordinary way. Then Django has to change from the loop into a thread for the middleware and back for the view. The documentation speaks of tens of microseconds for each change, so you will not feel it in time. Switch on debug messages for the logger <code>django.request</code>, and it tells you which middleware was adapted.</p>
<p>The mistake that really hurts is the one of chapter 2.3. An <code>async def</code> view that calls <code>requests.get</code> or <code>time.sleep</code> stops the loop, and with it everybody. For ordinary <code>def</code> views Django protects you. As soon as you write <code>async</code>, you have promised to be careful.</p>
<p>"Django is now async, so we no longer need FastAPI" and "Django is sync, so we need FastAPI" are both wrong. Take Django for what it brings along: admin, users, forms, migrations. A few async views in it can call partners and stream. If a service consists of nothing but thousands of open connections, chapter 2.1 has the better tool.</p>
<p>Use async where several waits can overlap or a connection stays open, and leave the rest of your views as they are.</p>
''', viz=viz('pygather'), prog=server('dj_async', 'It starts gunicorn and uvicorn, so on Windows run it inside WSL. The partners are played by asyncio.sleep.', needs=('http',)),
    notes=lines(SRC('dj_async'), [
        ('return HttpResponse(text, headers={"X-Threads"', 'The server tells how many threads its process has at this moment.'),
        ('return answer(await partner("stock ")', 'Async, and still one after the other.'),
        ('await asyncio.gather(partner("stock")', 'Starts all three and waits for all.'),
        ('wsgi, asgi = get_wsgi_application(), get_asgi_application()', 'The same site for both kinds of server.'),
        ('"--threads", "4"', 'One process with four threads, so at most four requests at a time.'),
        ('"--lifespan", "off"', 'Django does not know the lifespan events of ASGI, so uvicorn need not ask.')])),
    kw=['async view', 'ASGI', 'WSGI', 'gunicorn', 'uvicorn', 'asyncio.gather', 'asyncio.timeout', 'thread', 'middleware', 'streaming', 'django.request'])

K.lesson('orm', 'The ORM in async code, and its connections', fill('''
<p>In a small library there is one reading card per visitor. With the card you can ask for as many books as you like, one after the other. You cannot stand at two counters at the same time, because there is only one card. It would not help you to be a very quick walker.</p>
<p>A <b>connection</b> to the database is such a card. PostgreSQL answers one question at a time on it. The next one has to wait until the answer to the first is complete. Everything in this lesson follows from this rule and from the way in which Django hands out the cards.</p>
<h3>What is forbidden, and why</h3>
<p>If you call <code>Book.objects.get()</code> inside an <code>async def</code>, Django refuses with <code>SynchronousOnlyOperation</code>. It is a protection. The call would block the loop, and its connection belongs to one thread and must not be shared by tasks that change places at every <code>await</code>.</p>
<p>The way out is a second set of methods with an <code>a</code> in front: <code>aget</code>, <code>acreate</code>, <code>acount</code>, <code>asave</code>. For loops there is <code>async for</code>. They look like real async. The program below lets you look behind them. It moves money between two accounts, once with success and once against a rule of the table, and at the end it sends five slow queries with <code>gather</code>.</p>
[[prog]]
[[notes]]
<p>The first line is the refusal, then come the a-methods. In the fourth case <code>async with transaction.atomic()</code> failed, because transactions do not work in async code. So the function <code>move</code> is an ordinary one with an ordinary transaction, and <code>sync_to_async</code> runs it as a whole in a thread. 30 euros were moved. The 500 were refused by the rule that no balance may be negative, and Bob, who had already received them inside the transaction, did not keep them. Nothing was half done.</p>
<p>Remember this as the pattern for every write that has more than one step. Write it as a normal function and call it once. Never put <code>await</code> between two steps that belong together.</p>
<h3>Five queries, one card</h3>
<p>The last line is the most important of the lesson. Five queries of 0.2 seconds in one <code>gather</code> took 1.0 seconds, on 1 connection. They did not overlap at all. The a-methods run the normal code in a thread, and by default <code>sync_to_async</code> uses the same thread for everything that belongs together, since a transaction needs its own connection. So <code>gather</code> with ORM calls gives you more complicated code and no time.</p>
<p>You could switch it off with <code>thread_sensitive=False</code>. Then each call gets a new thread with a new connection, outside of any transaction, and nobody closes it at the end of the request. Do not do that with the ORM. Ask the database less often, as in the first three lessons. That helps in every kind of view.</p>
<h3>What a connection costs</h3>
<p>To get a card you have to show your passport. Opening a connection means a TCP handshake, usually TLS, a login, and a new process on the side of PostgreSQL. That takes some milliseconds, often more than the query itself. By default Django opens one when a request sends its first query and closes it at the end of the request.</p>
<p>There are two ways to keep them. <code>CONN_MAX_AGE = 60</code> lets each thread of the server keep its own for up to 60 seconds. A <b>pool</b> is a box with some open connections, and each request borrows one. Django 5.1 brought it for PostgreSQL, and it needs <code>psycopg[pool]</code>. Try all three.</p>
[[viz]]
<p>With nothing set, each group started from zero. With <code>CONN_MAX_AGE</code> the first group opened one per thread, and nobody after it had to. The pool had fewer connections than requests, and some requests waited a moment for one. That is the point of it.</p>
<h3>The same 120 requests, four servers</h3>
<p>Now with real servers. 120 requests come in, 24 at a time. Each view asks PostgreSQL for the number of the process that serves it, so the program can count how many different connections there were. The second number is how many existed at the same time. It is rounded, because PostgreSQL still counts a closed one for a moment.</p>
[[prog2]]
[[notes2]]
<p>Under WSGI with nothing set, 120 requests opened 120 connections, about 4 at once. With <code>CONN_MAX_AGE</code> it was 4 in total. One line in the settings removed 116 logins.</p>
<p>Then the server was changed to ASGI, without another change. Again 120 were opened, and now more than 20 existed at the same time, one for each request that was running. With 24 visitors that is harmless. With 150 it is more than PostgreSQL allows by default, and the site answers with "too many clients". This is the typical accident when a Django project moves to ASGI. The code is the same, the tests are green, and the limit of the threads is gone.</p>
<p>In the last line the pool brought it down to 4 again. Requests that find no free connection wait. If they wait longer than the option <code>timeout</code>, which is 30 seconds in this pool, they get an error. Set it lower, to 5 or so. Nobody waits half a minute for a page.</p>
<h3>Which setting where</h3>
[[table]]
<p>Do not combine the two. The documentation asks for <code>CONN_MAX_AGE = 0</code> with a pool, and it says that persistent connections should be off under ASGI. The reason is in the numbers above. A thread that lives only for one request cannot keep anything for the next.</p>
<p>Count as in chapter 2.3: every process has a pool of its own. 4 containers with 2 workers and a pool of 10 can open 80. During a deploy it is more. If that is too much, a separate program such as PgBouncer can stand in between and share few real connections among all processes. In its most useful mode it changes the connection after each transaction. Then server-side cursors, which <code>iterator()</code> uses, no longer work, and you set <code>DISABLE_SERVER_SIDE_CURSORS = True</code>.</p>
<h3>How you notice it</h3>
<p>Ask PostgreSQL now and then with <code>SELECT state, count(*) FROM pg_stat_activity GROUP BY state</code>. Many that are <code>idle</code> are fine up to your limit. Any that are <code>idle in transaction</code> for long are not. Somebody began a transaction and is now waiting for something else, for example for a partner. Never call another service inside <code>atomic()</code>.</p>
<p>"Async makes the database faster" is the belief to leave behind. The database does not know how your view is written. It sees connections and queries, and both become fewer only if you make them fewer.</p>
<p>Write transactions as normal functions, expect nothing from gather with the ORM, and give every process a known number of connections before you move to ASGI.</p>
''', prog=server('dj_async_orm', '', needs=('pg',)), prog2=server('dj_pool', 'It starts gunicorn and uvicorn, so on Windows run it inside WSL.', needs=('pg', 'http')), viz=viz('pyconnuse'),
    notes=lines(SRC('dj_async_orm'), [
        ('models.CheckConstraint(condition=', 'The database itself refuses a negative balance. This also holds when somebody forgets the check in Python.'),
        ('@sync_to_async', 'Turns the whole function into something that can be awaited. It runs in a thread.'),
        ('with transaction.atomic():', 'Inside an ordinary function. Both updates or none.'),
        ('async for a in Account.objects.order_by("name")', 'The loop in async code.'),
        ('sync_to_async(who_am_i)() for _ in range(5)', 'Five calls that want to run together and may not.')]),
    notes2=lines(SRC('dj_pool'), [
        ('**json.loads(os.environ["HOW"])', 'The only thing that differs between the four servers.'),
        ('SELECT pg_backend_pid(), pg_sleep(0.02)', 'Each connection has a process of its own in PostgreSQL, so its number counts connections.'),
        ('gate = asyncio.Semaphore(at_once)', 'At most 24 requests are on their way.'),
        ('"CONN_MAX_AGE": 60', 'Each thread keeps its connection for up to a minute.'),
        ('"pool": {"min_size": 2, "max_size": 4}', 'Two are opened in advance, more than four never.')]),
    table=table(['Your server', 'Setting', 'Upper limit per process'], [
        ['gunicorn with threads (WSGI)', 'CONN_MAX_AGE = 60 and CONN_HEALTH_CHECKS = True', 'the number of threads'],
        ['uvicorn (ASGI)', 'OPTIONS: pool with min_size and max_size', 'max_size'],
        ['many processes, small database', 'one of the above, plus PgBouncer', 'what PgBouncer is set to'],
        ['a management command', 'nothing', 'one']])),
    kw=['SynchronousOnlyOperation', 'aget', 'async for', 'sync_to_async', 'thread_sensitive', 'transaction.atomic', 'connection', 'CONN_MAX_AGE', 'CONN_HEALTH_CHECKS', 'connection pool', 'psycopg_pool', 'PgBouncer', 'pg_stat_activity', 'too many clients'])

lc(1282, 'Group the People Given the Group Size They Belong To', 'group-the-people-given-the-group-size-they-belong-to', 'm', 'Collecting rows into groups in one pass', 'A prefetch does the same in memory: one pass over the rows, and a dict from the key to the list that is being filled. When a list has reached its size, put it away and start a new one.', r"""
def groupThePeople(groupSizes):
    open_groups, done = {}, []
    for person, size in enumerate(groupSizes):
        group = open_groups.setdefault(size, [])
        group.append(person)
        if len(group) == size:
            done.append(open_groups.pop(size))
    return done
""", [('groupThePeople([3, 3, 3, 3, 3, 1, 3])', [[0, 1, 2], [5], [3, 4, 6]]), ('groupThePeople([2, 1, 3, 3, 3, 2])', [[1], [2, 3, 4], [0, 5]])])
lc(2187, 'Minimum Time to Complete Trips', 'minimum-time-to-complete-trips', 'm', 'How long several workers need together', 'Guess a time. In this time bus b makes time // b trips. More time never means fewer trips, so halve the range until you have the smallest time that is enough.', r"""
def minimumTime(time, totalTrips):
    low, high = 1, min(time) * totalTrips
    while low < high:
        t = (low + high) // 2
        if sum(t // b for b in time) >= totalTrips:
            high = t
        else:
            low = t + 1
    return low
""", [('minimumTime([1, 2, 3], 5)', 3), ('minimumTime([2], 1)', 2)])

K.lesson('practice', 'Lab, project files and LeetCode', fill('''
<p>You need PostgreSQL and Redis, as in chapters 1.2 and 1.4. Then add the packages of this chapter. gunicorn does not run on Windows, so work inside WSL there.</p>
[[setup]]
[[lab]]
[[leet]]
''', setup=setup('Django with PostgreSQL and Redis', [
        ('Windows', 'wsl --install, restart, then inside Ubuntu: sudo apt install postgresql redis-server, and go on there'),
        ('macOS', 'brew install postgresql@16 redis, then brew services start postgresql@16 and brew services start redis'),
        ('Linux', 'sudo apt install postgresql redis-server'),
        ('Packages', 'uv add "django>=6.1,<6.2" "psycopg[binary,pool]" redis gunicorn uvicorn'),
        ('Only for development', 'uv add --dev django-debug-toolbar httpx'),
        ('Start it the WSGI way', 'gunicorn mysite.wsgi --threads 4'),
        ('Start it the ASGI way', 'uvicorn mysite.asgi:application --lifespan off')]),
    lab=lab('make one page of your project fast', '<p>1. Put the middleware from the first lesson into a project of yours and write down the number of queries of your five most used pages. 2. Take the worst one. Repair it with select_related, prefetch_related or annotate, and write a test that counts with 3 and with 6 rows. 3. Set the default manager of one model to FETCH_RAISE, run your tests, and look at what appears. 4. Call explain(analyze=True) on the slowest query and add an index if it says Seq Scan on a large table. 5. Cache one value with get_or_set. Change it in the admin and with update(), and find out when the cache is wrong. 6. Stop Redis and open the page. Decide what should happen, and build it. 7. Start the project with uvicorn, send 50 requests at once and count the connections in pg_stat_activity. Then add a pool and count again.</p>'),
    leet=leet('<h3>LeetCode practice</h3><p>One problem about grouping rows in a single pass, and one about work that several do at the same time.</p>')),
    kw=['setup', 'PostgreSQL', 'Redis', 'WSL', 'psycopg pool', 'django-debug-toolbar', 'lab', 'LeetCode'])

K.lesson('recap', 'Chapter summary', fill('''
[[recap]]
[[ladder]]
[[files]]
''', recap=recap([
    'Count the queries of a page and forbid with a test that the number grows with the rows.',
    'FETCH_PEERS fetches a missing relation for the whole list with one query. FETCH_RAISE makes it an error. Lists behind each row still need prefetch_related.',
    'Ask the database for the answer and not for the data: exists, aggregate, update with F, values_list with iterator, and an index for the filter.',
    'A cached value needs a timeout, a delete after the commit, and a key that names everything it depends on. Never cache the page of a logged in user for all.',
    'When a popular value runs out, one request rebuilds it and the others take the old one. Look again after you have the lock.',
    'Async views help when several waits overlap. The ORM still does one query at a time on one connection, and transactions belong in normal functions.',
    'WSGI threads limit the connections by themselves. Under ASGI you need a pool with a maximum.'],
    'Next: chapter 3.2, where this Django project goes to production.'),
    ladder=ladder('<p>Say what a query, a cache and an async view are, and count the queries of a page.</p>',
        '<p>Repair N + 1 in the right way, cache a value with a timeout, and write a view that asks three partners together.</p>',
        '<p>Choose the fetch mode for a project, plan how cached values are deleted, protect the database against a stampede, and size the pools.</p>',
        '<p>Take over a slow site. Show with numbers where the time goes, choose the three changes with the largest effect, prove that they worked, and leave tests behind so that it stays quick.</p>', title='What to be able to do at each level'),
    files=files('Three tasks: count the queries of a loop, build a cache with a fresh and an old age, and size the pools of a deployment.')),
    kw=['summary', 'recap'])

K.quiz('e', 'A page shows 30 books, and the template prints b.author.name. The view loads Book.objects.all()[:30]. How many queries are sent with the default settings?', ['31', '1', '2', '30'], 0, 'One for the list, and then one for each row.', 'The default is FETCH_ONE, so every book fetches its own author. 1 + 30 = 31. The answer 2 would be right for FETCH_PEERS or prefetch_related.')
K.quiz('e', 'What does FETCH_RAISE do when a relation was not loaded?', ['It raises FieldFetchBlocked', 'It returns None', 'It fetches it and writes a warning', 'It fetches it for all rows'], 0, 'The name says it.', 'Nothing is fetched. The forgotten relation becomes an error that you see in a test. A None would be dangerous, because it looks like a real answer.')
K.quiz('e', 'You only want to know whether a customer has any order. Which call is best?', ['orders.exists()', 'len(orders) > 0', 'orders.count() > 0', 'bool(list(orders))'], 0, 'When may the database stop?', 'exists() stops at the first row. count() has to look at all of them, and the other two load every row into Python.')
K.quiz('m', 'A view uses FETCH_PEERS and calls author.books.all() for 10 authors. How many queries are sent?', ['11, because lists are not covered by fetch modes', '2', '1', '10'], 0, 'Look at the program of the second lesson.', 'A fetch mode is for one missing thing of an object. The list behind it is a new QuerySet each time. prefetch_related("books") brings it down to 2.')
K.quiz('m', 'A signal on post_save deletes the cached price. A job changes prices with Book.objects.filter(...).update(...). What happens?', ['The cache keeps the old prices until the timeout', 'The signal is sent once for all rows', 'The signal is sent for each row', 'update() refuses to run'], 0, 'Which method calls save()?', 'update() goes straight to the database. No save(), no signal. Delete the keys in the job, or accept the timeout.')
K.quiz('m', 'Why is the key deleted in transaction.on_commit and not directly in the signal?', ['Another request could read the old value from the database before the commit and store it again', 'Redis does not allow it inside a transaction', 'It is quicker', 'Because signals run in another thread'], 0, 'What do others see before your commit?', 'Until the commit all others still see the old price. If one of them fills the cache in this gap, the old price stays for the whole timeout.')
K.quiz('m', 'A view reads request.COOKIES["name"] and is wrapped with cache_page(60) only. What can go wrong?', ['A visitor sees the page of somebody else', 'The page is never cached', 'Django raises an error', 'The cookie is deleted'], 0, 'What did Bob see?', 'Without a Vary header there is one stored copy for the address. Django sets the header for you when the session is used, and not when you read the cookie yourself.')
K.quiz('m', 'An async view awaits three partners one after the other, 0.2 s each. How long does it take?', ['0.6 s', '0.2 s', '0.3 s', 'It depends on the number of threads'], 0, 'await means: go on when it is finished.', 'async alone makes nothing overlap. Only gather or a TaskGroup starts all three before waiting, and then it is 0.2 s.')
K.quiz('h', 'Five ORM queries of 0.2 s each are sent with asyncio.gather inside one request. How long do they take?', ['About 1.0 s, because they share one thread and one connection', '0.2 s', '0.4 s', 'They raise an error'], 0, 'How many cards does a visitor have?', 'By default sync_to_async uses the same thread for everything in the request, so the calls stand in line. That is needed for transactions.')
K.quiz('h', 'A Django site moves from gunicorn with 8 threads to uvicorn. Under load PostgreSQL reports too many clients. Why?', ['Under ASGI each running request has its own thread and connection, and nothing limits them', 'uvicorn opens connections in advance', 'Async queries need two connections', 'gunicorn had a built-in connection pool'], 0, 'What was the upper limit before?', 'The 8 threads were the limit. Under ASGI there is none until you set a pool with max_size.')
K.quiz('h', 'After getting the lock with cache.add, why does the code read the cache once more?', ['Another request may have stored the value between the first look and the lock', 'cache.add deletes the value', 'To extend the timeout', 'Because Redis answers late'], 0, 'What happened in our first version?', 'The first look and the lock are two steps. In between, the owner of the lock may have finished. Without the second look the value is built twice.')
K.quiz('x', 'A value is built in 2 s and requested 300 times per second. It expires, and the code has no protection. About how many requests start to build it before the first one is finished?', ['600', '300', '2', '1'], 0, 'All who come before it is ready.', '300 each second for 2 seconds. In reality it is worse, because 600 heavy queries together do not finish in 2 seconds.')

K.calc('e', 'A page shows 40 orders. For each one the template needs the customer and the city of the customer. FETCH_ONE is active. How many queries are sent?', '81', 'One for the list and two for each row.', ['1 for the list.', '40 customers and 40 cities.', '1 + 80.', eq('81')], check=1 + 2 * 40)
K.calc('e', 'The same page with FETCH_PEERS. How many queries?', '3', 'One for each level.', ['The orders.', 'All customers at once.', 'All cities at once.', eq('3')], check=3)
K.calc('e', 'Each query costs 1.2 ms with its way through the network. How many ms does the page save when it goes from 81 to 3 queries?', '93.6', 'How many queries are gone?', ['81 &minus; 3 = 78.', '78 &times; 1.2.', eq('93.6 ms')], check=78 * 1.2, tol=0.01)
K.calc('m', 'A value is cached for 60 s and read 50 times per second. It is rebuilt once after each expiry. How many percent of the reads are answered by the cache? Give two decimals.', '99.97', 'How many reads are there in 60 s?', ['60 &times; 50 = 3,000 reads.', '1 of them builds.', '2,999 / 3,000.', eq('99.97 %')], check=2999 / 3000 * 100, tol=0.005)
K.calc('m', 'The page needs 4 ms with the value from the cache and 304 ms without. The cache answers 98 percent of the reads. What is the average in ms?', '10', 'Weigh both cases.', ['0.98 &times; 4 = 3.92.', '0.02 &times; 304 = 6.08.', '3.92 + 6.08.', eq('10 ms')], check=0.98 * 4 + 0.02 * 304, tol=0.01)
K.calc('m', 'Three partners answer after 120, 80 and 300 ms. The view asks them together and gives up on each after 200 ms. After how many ms is the page ready?', '200', 'Which one is the slowest, and is it allowed to be?', ['120 and 80 are done in time.', 'The third is cut off at 200.', 'The largest of 120, 80 and 200.', eq('200 ms')], check=max(120, 80, 200))
K.calc('m', 'gunicorn has 2 processes with 4 threads each. Every request takes 0.25 s. How many requests per second are possible?', '32', 'How many run at once?', ['2 &times; 4 = 8 at once.', 'Each place does 1 / 0.25 = 4 per second.', '8 &times; 4.', eq('32 per second')], check=8 / 0.25)
K.calc('m', 'Opening a connection takes 6 ms, and the page sends 5 queries of 1 ms. How many percent of the time goes away with CONN_MAX_AGE? One decimal.', '54.5', 'Before and after.', ['Before: 6 + 5 = 11 ms.', 'After: 5 ms.', '6 / 11.', eq('54.5 %')], check=6 / 11 * 100, tol=0.06)
K.calc('h', '3 containers run 2 uvicorn workers each, with a Django pool of max_size 12. During a deploy one more container runs. How many of the 100 connections are left?', '4', 'Count the four containers.', ['4 &times; 2 = 8 processes.', '8 &times; 12 = 96.', '100 &minus; 96.', eq('4')], check=100 - 4 * 2 * 12)
K.calc('h', 'A value takes 0.4 s to build and is asked for 150 times per second. Without protection every request builds it until the first one is ready. How many builds does a lock save at each expiry?', '59', 'How many start before the first is ready?', ['0.4 &times; 150 = 60 requests.', 'With a lock 1 of them builds.', '60 &minus; 1.', eq('59')], check=0.4 * 150 - 1)

K.assign('count_queries', 'e', 'Count the queries of a loop',
         'Write <code>count_queries(rows, levels, mode)</code>. A loop goes over <code>rows</code> objects and follows a chain of <code>levels</code> foreign keys for each one, for example book, author, city is 2 levels. <code>mode</code> is <code>"one"</code>, <code>"peers"</code> or <code>"join"</code> (select_related for the whole chain). Return the number of queries, including the first one. With 0 rows only the first query is sent.',
         '''def count_queries(rows, levels, mode):
    return 1
''',
         [('count_queries(50, 1, "one")', 51), ('count_queries(50, 2, "one")', 101), ('count_queries(50, 2, "peers")', 3), ('count_queries(50, 2, "join")', 1), ('count_queries(0, 2, "peers")', 1), ('count_queries(0, 3, "one")', 1)],
         '''def count_queries(rows, levels, mode):
    if mode == "join" or rows == 0:
        return 1
    if mode == "peers":
        return 1 + levels
    return 1 + rows * levels
''',
         'Think of what is sent for the first object, and whether the second one needs it again.',
         'The first three numbers are those of the program in the second lesson. The empty list is easy to forget: without an object nobody touches a relation.')
K.assign('two_ages', 'm', 'A cache with a fresh and an old age',
         'Write the class <code>TwoAges(fresh, keep)</code> with <code>get(key, now, build)</code>. If a value is younger than <code>fresh</code> seconds, return it. If it is younger than <code>keep</code>, return it as well, and note that the key should be renewed in <code>self.renew</code>, a set. If there is none or it is too old, call <code>build()</code>, store the result with the time <code>now</code>, remove the key from <code>renew</code> and return it. The function <code>play</code> with the tests is given.',
         '''class TwoAges:
    def __init__(self, fresh, keep):
        self.fresh, self.keep = fresh, keep
        self.data, self.renew = {}, set()

    def get(self, key, now, build):
        return build()


def play(times, fresh=10, keep=60):
    cache, built = TwoAges(fresh, keep), []

    def build():
        built.append(1)
        return len(built)
    return [(cache.get("k", t, build), sorted(cache.renew)) for t in times]
''',
         [('play([0, 5])', [[1, []], [1, []]]), ('play([0, 10])', [[1, []], [1, ['k']]]), ('play([0, 59, 60])', [[1, []], [1, ['k']], [2, []]]), ('play([0, 100, 105])', [[1, []], [2, []], [2, []]])],
         '''class TwoAges:
    def __init__(self, fresh, keep):
        self.fresh, self.keep = fresh, keep
        self.data, self.renew = {}, set()

    def get(self, key, now, build):
        if key in self.data:
            value, made = self.data[key]
            if now - made < self.fresh:
                return value
            if now - made < self.keep:
                self.renew.add(key)
                return value
        value = build()
        self.data[key] = (value, now)
        self.renew.discard(key)
        return value


def play(times, fresh=10, keep=60):
    cache, built = TwoAges(fresh, keep), []

    def build():
        built.append(1)
        return len(built)
    return [(cache.get("k", t, build), sorted(cache.renew)) for t in times]
''',
         'Store the time of birth together with the value.',
         'Exactly at the limit a value counts as too old, so the comparison is "smaller than". In a real site a job looks into renew and builds the new values, and no visitor ever waits.')
K.assign('pool_plan', 'h', 'Size the pools of a deployment',
         'Write <code>pool_plan(limit, reserved, services)</code>. PostgreSQL allows <code>limit</code> connections, and <code>reserved</code> of them stay free. <code>services</code> is a dict from a name to <code>(containers, extra, workers)</code>, where extra is the number of additional containers during a deploy. All pools have the same size. Return the largest size that fits when all services deploy at the same moment, or 0 if not even 1 fits.',
         '''def pool_plan(limit, reserved, services):
    return 10
''',
         [('pool_plan(100, 10, {"web": (4, 1, 2)})', 9), ('pool_plan(100, 10, {"web": (4, 1, 2), "jobs": (2, 1, 1)})', 6), ('pool_plan(100, 10, {"web": (30, 10, 4)})', 0), ('pool_plan(20, 0, {"web": (1, 1, 2)})', 5)],
         '''def pool_plan(limit, reserved, services):
    processes = sum((containers + extra) * workers for containers, extra, workers in services.values())
    return max(0, (limit - reserved) // processes)
''',
         'First count all processes that can exist at the same time.',
         'The first plan has 10 processes for 90 connections. The third has 160 processes and no size that fits. There you need PgBouncer or fewer workers.')

spread(K, 53)

K.must('Queries', 'connection.execute_wrapper counts, assertNumQueries protects. Test with several rows. The number may not grow with the rows.')
K.must('Fetch modes (6.1)', 'QuerySet.fetch_mode(models.FETCH_ONE | FETCH_PEERS | FETCH_RAISE). For foreign keys, one to one and deferred fields. Lists need prefetch_related.')
K.must('Less work', 'exists(), aggregate(), update(F), values_list().iterator(), bulk_create, explain(analyze=True), Index(fields=[...]). update() sends no signals.')
K.must('Cache', 'get_or_set(key, f, timeout). Delete in transaction.on_commit. Own default for None. cache_page only with Vary, and not for logged in users. get_many for many keys.')
K.must('Stampede', 'cache.add as a lock with a timeout, look again after the lock, or serve the old value while one rebuilds. Add a random part to timeouts.')
K.must('Async', 'gather helps with outside calls. ORM calls in one request run one after the other. Transactions in a normal function with sync_to_async.')
K.must('Connections', 'WSGI: CONN_MAX_AGE = 60. ASGI: OPTIONS pool with max_size, CONN_MAX_AGE = 0. Processes &times; max_size, counted during a deploy, must stay below the limit.')

T = K.topic(
    slug='py-django-async-perf', topic='py-django-async-perf',
    step=(3, 'Django in production', 'py-p3', 'Make a Django project fast with query budgets, fetch modes, indexes and a cache that stays right, use async views where they help, then bring it to production with safe settings, static files, a Content Security Policy and migrations that do not stop the site.', 'Advanced'),
    title='Fast and async Django: queries, fetch modes, cache, ASGI', short='Fast and async Django', badge='3.1', minutes=135,
    lead='Find out where the time of a Django page goes and take it away. You count queries, use the fetch modes of Django 6.1, let the database do the work, build a cache that does not lie, survive the moment when it runs out, and learn what async views and connection pools really change.',
    desc='Performance in Django 6.1 on PostgreSQL 16 and Redis: a query budget with execute_wrapper and assertNumQueries, FETCH_PEERS and FETCH_RAISE, exists, aggregate, iterator and bulk updates measured on 50,000 rows, indexes with explain, the cache framework with invalidation, None values and Vary, cache stampedes with a lock and stale values, async views under WSGI and ASGI measured with gunicorn and uvicorn, the async ORM, CONN_MAX_AGE and connection pools. All programs were really run.',
    summary='Query budgets, Django 6.1 fetch modes, less work for Python, a cache that stays right, stampedes, async views, the async ORM and connection pools.',
    keywords=['Django', 'Django 6.1', 'fetch modes', 'N+1', 'cache', 'Redis', 'async views', 'ASGI', 'connection pool', 'performance'],
    recap='<p>Count queries, name relations or use FETCH_PEERS, let the database calculate, cache with a timeout and a complete key, let only one rebuild, use async for overlapping waits, and limit the connections.</p>',
    added='2026-12-26', leet=leet_items())
