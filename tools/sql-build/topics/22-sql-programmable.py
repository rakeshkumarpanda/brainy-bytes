# Chapter 8.1: logic inside the database: triggers (BEFORE, AFTER, INSTEAD OF, OLD and NEW, WHEN, RAISE), audit logs,
# keeping derived data in step, generated columns, stored procedures and functions in server engines, and when to keep
# logic in the database versus the application.
# Sources: sqlite.org lang_createtrigger.html (BEFORE, AFTER, INSTEAD OF on views, FOR EACH ROW only, RAISE),
# gencol.html (generated columns since 3.31.0, VIRTUAL and STORED), postgresql.org plpgsql.html and sql-createprocedure.html
# (procedures since 11), learn.microsoft.com CREATE PROCEDURE (T-SQL), MySQL stored-programs-views.html.
from cvkit import fx, fxs, ladder, scene, note, deep, table, steps, eq
from sqlkit import SKit, pk, value, grid

K = SKit()

K.lesson('triggers', 'Triggers: code that runs on every change', f'''
<h3>The bell above the shop door</h3>
<p>In a small shop there hangs a bell above the door. Whoever opens the door makes it ring, whether they want to or not. The shopkeeper does not have to look at the door all the time. And no customer can forget to announce themselves.</p>
<p>If instead a sign hung there, &ldquo;please ring&rdquo;, then most people would ring. But not the one who has their hands full, not the one who cannot read the sign, and not the one who would rather not be noticed.</p>
<p>A trigger is a bell in the database. It is attached to a table and rings each time that something is changed there. It does not matter who made the change: the website, the nightly import or a colleague who typed the command by hand. This is the whole reason why triggers exist. What has to happen each time should not depend on somebody thinking of it each time.</p>
{fxs(fx('Trigger', '<code>CREATE TRIGGER name AFTER UPDATE OF col ON t WHEN condition BEGIN ... ; END;</code>', 'BEFORE or AFTER, INSERT, UPDATE or DELETE. WHEN is optional.', key=True),
     fx('Refuse a change', "<code>SELECT RAISE(ABORT, 'message');</code>", 'Inside a trigger, stops the statement with an error (SQLite).'))}
<p>Four pieces of information are in the first line. When: before the change or after it. With what: inserting, changing or deleting. Where: at which table. And whether: with <code>WHEN</code> one can add a condition, so that it does not ring each time.</p>
<p>Inside there are two little helpers. <code>OLD</code> is the row as it was. <code>NEW</code> is the row as it will be. When inserting there is no <code>OLD</code>, since there was nothing before. When deleting there is no <code>NEW</code>, since nothing comes after.</p>
{pk('sqtrig')}
<p>Raise the price in the animation and watch how a second table is filled, although you did not mention it. Then try to set the stock to minus 5. Here a second trigger stands in the way. At last rename the notebook. Neither of the two rings, because one looks only at the price and the other only at the stock.</p>
<h3>The diary that writes itself</h3>
{K.sql('audit', """CREATE TABLE price_log (product_id INTEGER, old_price INTEGER, new_price INTEGER, changed_at TEXT);
CREATE TRIGGER log_price AFTER UPDATE OF price ON products
WHEN NEW.price <> OLD.price
BEGIN
  INSERT INTO price_log VALUES (OLD.id, OLD.price, NEW.price, '2025-07-15');
END;
UPDATE products SET price = price + 50 WHERE category = 'Sports';
SELECT * FROM price_log;""", title='An audit log that fills itself', notes={2: 'Fires after any UPDATE that touches the price column.', 3: 'Skip updates that set the same price.', 7: 'One UPDATE of two rows fires the trigger twice: once per row.'})}
<p>One <code>UPDATE</code> changes two products, and in the log stand two entries. The trigger rang once for each row. The cricket ball went from 180 to 230, the football from 850 to 900.</p>
<p>Without this log, the old price would be lost for ever after the change. If a customer calls next week and says &ldquo;last week it was cheaper&rdquo;, the shopkeeper can now look it up. In serious systems the log also contains who made the change. A bank and a hospital have to be able to prove this for years.</p>
<p>The condition <code>NEW.price &lt;&gt; OLD.price</code> is a small thing with a great effect. If somebody saves the form without changing anything, the price is set to the same value. Without the condition the diary would fill up with entries in which nothing happens.</p>
{table(['Timing', 'NEW', 'OLD', 'Typical use'], [
    ['BEFORE INSERT', 'the row about to be inserted', 'none', 'check or refuse values'],
    ['AFTER INSERT', 'the inserted row', 'none', 'write a log, update a total'],
    ['BEFORE or AFTER UPDATE', 'new values', 'old values', 'audit trails, history tables'],
    ['BEFORE or AFTER DELETE', 'none', 'the deleted row', 'archive the row before it goes'],
    ['INSTEAD OF (on a view)', 'values written to the view', 'old view row', 'make a view writable']])}
{K.lab('l-trig', 'm', 'Log new customers', 'Create a table <code>signup_log (customer_name TEXT)</code> and a trigger that adds the name of every newly inserted customer to it. Then insert customer Tara (joined 2025-07-20) and show every row of signup_log.',
"""CREATE TABLE signup_log (customer_name TEXT);
CREATE TRIGGER log_signup AFTER INSERT ON customers BEGIN INSERT INTO signup_log VALUES (NEW.name); END;
INSERT INTO customers (name, joined) VALUES ('Tara', '2025-07-20');
SELECT * FROM signup_log;""", hint='AFTER INSERT ON customers ... INSERT INTO signup_log VALUES (NEW.name)', why='The trigger fired once, for Tara.')}
<h3>Forbidding what a CHECK cannot see</h3>
<p>A <code>CHECK</code> looks only at the row that is about to come in. Some rules concern more than one row. &ldquo;Nobody may borrow more than five books at the same time.&rdquo; For this one has to count how many the person already has. A <code>CHECK</code> cannot do that, but a trigger can.</p>
<p>It is attached with <code>BEFORE INSERT</code> to the table of loans. Inside it counts the open loans of this member. If there are already five, <code>RAISE(ABORT, 'five books are the limit')</code> stops the whole thing. The row does not come in, and the program receives exactly your sentence as an error message. If you formulate it well, it can be passed on to the person in front of the counter without changes.</p>
<p>In the same way one can protect the past. &ldquo;A paid invoice may no longer be changed&rdquo; is a trigger on <code>UPDATE</code> with the condition <code>WHEN OLD.paid = 1</code>. The accountant sleeps better with this. If something has to be corrected all the same, a new row is written that cancels the old one, as it is usual in bookkeeping anyway.</p>
<p>But be careful when two people work at the same time. Both count four, both insert, and there are six. You know this story from chapter 7.3. In SQLite it cannot happen, because only one can write at a time. With a server you have to think about it.</p>
''', kw=['trigger', 'CREATE TRIGGER', 'BEFORE', 'AFTER', 'NEW', 'OLD', 'RAISE', 'audit log'])
K.talk('triggers', '''A trigger is a small program stored inside the database that runs by itself whenever rows are inserted, updated or deleted. Inside the trigger,
NEW means the row after the change, and OLD means the row before. A BEFORE trigger can check values and refuse a change with an error. An AFTER
trigger is perfect for writing an audit log, so every price change is recorded without any app having to remember. In the animation, raise a price
and watch the log fill, then try a negative stock and watch the guard trigger refuse it. Triggers fire once for every changed row. Think of a door
that rings a bell every time it opens.''')

K.lesson('uses', 'Keeping data in step, and writable views', f'''
<h3>The counter at the car park entrance</h3>
<p>At the entrance to the car park there is a display: 37 spaces free. Nobody walks through the car park and counts. When a car goes in, one is subtracted. When one goes out, one is added. The display is a copy of a truth that one could also count, and it is right as long as the barrier never misses a car.</p>
<p>In chapter 5.1 you got to know such copies, together with the warning that somebody has to keep them up to date. A trigger is this somebody.</p>
{K.sql('total', """ALTER TABLE orders ADD COLUMN item_count INTEGER NOT NULL DEFAULT 0;
UPDATE orders SET item_count = (SELECT COALESCE(SUM(qty), 0) FROM order_items WHERE order_id = orders.id);
CREATE TRIGGER add_item AFTER INSERT ON order_items
BEGIN
  UPDATE orders SET item_count = item_count + NEW.qty WHERE id = NEW.order_id;
END;
INSERT INTO order_items VALUES (110, 2, 4);
SELECT id, item_count FROM orders WHERE id = 110;""", title='A stored total that can never drift', notes={2: 'Fill the column once.', 5: 'Every new order line adds its qty to its order.', 8: 'Order 110 had 1 item, now 5.'})}
<p>First the column is filled once with the right number. Then the trigger takes over. Order 110 had one item, four more were added, and without anybody changing the order the number is 5.</p>
<p>But be careful. The title says that this number can never drift, and that is true only if all the doors have a barrier. This trigger rings when inserting. If somebody deletes a line, or changes a quantity from 4 to 2, no bell rings, and the number is wrong. For a real shop three triggers are needed: for <code>INSERT</code>, for <code>UPDATE</code> and for <code>DELETE</code>. If you see only one of them in a program, look for the two others.</p>
<p>And it is worth counting everything again now and then, just as in the car park somebody walks through at night. A query that compares the stored number with the counted one should come back empty.</p>
<h3>Writing on the window pane</h3>
{K.sql('instead', """CREATE VIEW cheap AS SELECT id, name, price FROM products WHERE price < 200;
CREATE TRIGGER cheap_update INSTEAD OF UPDATE ON cheap
BEGIN
  UPDATE products SET price = NEW.price WHERE id = OLD.id;
END;
UPDATE cheap SET price = 99 WHERE name = 'Notebook';
SELECT name, price FROM products WHERE id = 2;""", title='INSTEAD OF makes a view writable', notes={2: 'SQLite views are read only, so we say what an UPDATE on the view should really do.', 6: 'The change lands in products.'})}
<p>A view is a window, and one cannot write on what is behind a window. <code>INSTEAD OF</code> tells the database what it should do when somebody tries it all the same: &ldquo;instead of changing the view, change the product with this number&rdquo;.</p>
<p>This is useful if an old program insists on writing into a table that no longer exists in this form. One puts up a view with the old name and translates each write into the new tables. The old program never finds out.</p>
{table(['Good use of a trigger', 'Risky use of a trigger'], [
    ['audit logs and history tables', 'business rules that hide surprising side effects'],
    ['keeping a denormalized total in step', 'triggers that fire other triggers several levels deep'],
    ['refusing values a CHECK cannot express', 'slow work inside a trigger on a busy table']])}
{note('Triggers are invisible from the app code. Document them, keep them short, and remember that bulk loads fire them once per row.', 'warn')}
<h3>The ghost in the house</h3>
<p>Triggers have a bad reputation with some teams, and there is a reason for it. A new colleague changes one price and wonders why suddenly an email goes out, a total changes and the import takes four times as long. In their program there is not a word about it. It feels as though the house were haunted.</p>
<p>So keep to three rules. A trigger should only do things that belong to the same data, such as a log or a total. It should be short. And it should be written down where everybody looks, not just in the head of the person who built it. Sending emails or asking other servers has no place in a trigger. If the other server does not answer, your <code>UPDATE</code> hangs with it.</p>
{K.lab('l-instead', 'h', 'Delete through a view', 'Create a view <code>sports</code> of <code>id</code> and <code>name</code> of Sports products, and an INSTEAD OF DELETE trigger that sets the product’s stock to 0 instead of deleting it. Delete Football from the view, then show <code>name</code> and <code>stock</code> of the Sports products.',
"""CREATE VIEW sports AS SELECT id, name FROM products WHERE category = 'Sports';
CREATE TRIGGER sports_del INSTEAD OF DELETE ON sports BEGIN UPDATE products SET stock = 0 WHERE id = OLD.id; END;
DELETE FROM sports WHERE name = 'Football';
SELECT name, stock FROM products WHERE category = 'Sports';""", hint='Inside the INSTEAD OF DELETE trigger, run UPDATE products SET stock = 0 WHERE id = OLD.id.', why='The product stays, with stock 0, which is a kind of soft delete.')}
''', kw=['derived data', 'stored total', 'INSTEAD OF trigger', 'writable view', 'trigger risks', 'side effects'])
K.talk('uses', '''Triggers are good at keeping copies of data correct. Store an item count on each order, and an AFTER INSERT trigger on order lines adds each new
quantity, so the total can never drift. An INSTEAD OF trigger tells SQLite what an update or delete on a view should really do, which makes a read only
view writable. Use triggers for audit logs, history and stored totals, but keep them short and documented, because the app code cannot see them, and a
trigger that fires another trigger becomes hard to follow. Think of an automatic counter at a stadium gate that clicks once for every person.''')

K.lesson('generated', 'Generated columns', f'''
<h3>The price tag with the price per kilo</h3>
<p>In the supermarket the price tag says: 450 grams, 2.70, and below it in small print: 6.00 per kilo. Nobody typed in this third number. The program for the labels works it out from the two others. If the price changes, the third changes too.</p>
<p>A generated column is this small print. You tell the table the formula once, and from then on the value is always right, because nobody can write it by hand.</p>
{K.sql('gen', """CREATE TABLE lines (
  product TEXT, qty INTEGER, price INTEGER,
  total INTEGER GENERATED ALWAYS AS (qty * price) VIRTUAL,
  is_bulk INTEGER GENERATED ALWAYS AS (qty >= 10) STORED
);
INSERT INTO lines (product, qty, price) VALUES ('Notebook', 12, 60), ('Lamp', 1, 1250);
SELECT * FROM lines;""", db='', title='total and is_bulk fill themselves', notes={3: 'VIRTUAL: worked out each time the row is read.', 4: 'STORED: worked out on write and saved on disk, so it can be indexed cheaply.'})}
<p>Three values were inserted, five come out. Twelve notebooks at 60 make 720. One lamp makes 1250. With <code>is_bulk</code> a comparison stands in the formula, and it gives 1 for the notebooks and 0 for the lamp.</p>
<h3>Two kinds of working out</h3>
<p>One of them says <code>VIRTUAL</code>, the other <code>STORED</code>. With <code>VIRTUAL</code> the number does not exist anywhere. It is worked out at the moment when somebody looks. With <code>STORED</code> it is worked out when writing and then lies on the disk.</p>
<p>It is like the question of whether you calculate the average consumption of your car each time you are asked, or write it down in the logbook when filling up. If you are asked rarely, calculating is less trouble. If you are asked constantly, writing it down is.</p>
{K.sql('generr', """CREATE TABLE lines (qty INTEGER, price INTEGER,
  total INTEGER GENERATED ALWAYS AS (qty * price));
INSERT INTO lines (qty, price, total) VALUES (2, 50, 999);""", db='', title='You cannot write a generated column', err=True, notes={3: 'The engine refuses any attempt to set total directly.'})}
<p>The attempt to write 999 into it is refused. This is exactly what one wants. With an ordinary column called <code>total</code> the database would have accepted the 999, and from then on there would have been an order in which 2 times 50 makes 999.</p>
{table(['Option', 'Computed', 'Disk', 'Indexable'], [
    ['VIRTUAL (SQLite default)', 'on every read', 'none', 'yes, through an index on the column'],
    ['STORED', 'on every write', 'yes', 'yes']])}
<h3>Where the limit is</h3>
<p>The formula may only use columns of the same row. &ldquo;The sum of all lines of this order&rdquo; does not work, since this would need other rows. For this you need a trigger or a view. The formula must also give the same result each time. The age of a person cannot be a generated column, because it depends on today&rsquo;s date, and today is different tomorrow.</p>
{K.lab('l-gen', 'm', 'A full name that cannot drift', 'Create <code>people (first TEXT, last TEXT, full TEXT GENERATED ALWAYS AS (first || \' \' || last))</code>, insert Asha Rao and Ravi Iyer, and show <code>full</code> for every row.',
"""CREATE TABLE people (first TEXT, last TEXT, full TEXT GENERATED ALWAYS AS (first || ' ' || last));
INSERT INTO people (first, last) VALUES ('Asha', 'Rao'), ('Ravi', 'Iyer');
SELECT full FROM people;""", db='', hint='Insert only first and last. full fills itself.', why='The generated column joins the two names on every read.')}
''', kw=['generated column', 'computed column', 'VIRTUAL', 'STORED', 'GENERATED ALWAYS AS'])
K.talk('generated', '''A generated column is worked out from other columns of the same row, such as a line total from quantity times price. You never write it yourself,
so it can never be wrong. A VIRTUAL generated column is computed each time the row is read and takes no disk space. A STORED one is computed when the
row is written and saved, which makes it cheap to read and index. If you try to write a value into a generated column, the database refuses. SQLite,
PostgreSQL and MySQL all support them. Think of a spreadsheet cell holding a formula, which updates whenever its inputs change.''')

K.lesson('procs', 'Stored procedures and functions', f'''
<h3>The coffee machine with a button</h3>
<p>You can make a cappuccino by hand: grind, press, brew, froth the milk, pour. Five steps, and with the third everybody makes a different mistake. Or you press the button on the machine, on which &ldquo;cappuccino&rdquo; is written. The same five steps run inside, always in the same order.</p>
<p>A stored procedure is such a button. Several commands are saved in the database under one name. The program from outside only says <code>CALL transfer('Asha', 'Ravi', 300)</code>, and everything else happens inside.</p>
{table(['Engine', 'Procedural language', 'Run with'], [
    ['PostgreSQL', 'PL/pgSQL, also PL/Python and others', 'CALL proc(...), SELECT func(...)'],
    ['SQL Server', 'T-SQL', 'EXEC proc ...'],
    ['MySQL', 'SQL/PSM style', 'CALL proc(...)'],
    ['Oracle', 'PL/SQL', 'EXEC proc, or a BEGIN ... END block'],
    ['SQLite', 'none in SQL, functions registered by the host app', 'used inside queries']])}
<p>Each manufacturer has its own language for this. It contains things that ordinary SQL does not have: variables, <code>IF</code>, loops. And unfortunately they do not understand one another. A procedure for Oracle does not run on MySQL. With queries moving is laborious, with procedures it means rewriting.</p>
<h3>On which side should the work be done</h3>
{table(['Logic in the database', 'Logic in the application'], [
    ['one place guards the data for every app', 'easier to test, version and debug'],
    ['fewer round trips for multi step work', 'scales out by adding app servers'],
    ['tied to one engine’s language', 'portable across databases']])}
<p>People have been arguing about this question for thirty years, and both sides are right. It helps to think of the way between the program and the database as a telephone line. Each question costs a call.</p>
<p>If a task needs forty small questions, it is quicker inside, because there no calls are needed. If several programs in different languages do the same thing, one place for everybody is an advantage. But if the task is full of special rules that change every month, it is better off in the program. There one can test it, compare versions and go back.</p>
<p>A mixture that has proved itself: the rules that must never be broken live in the table as constraints. Large amounts are processed inside with ordinary SQL. The decisions about the business are made in the program.</p>
{K.sql('udf', """SELECT name, price, ROUND(price * 1.18) AS with_gst,
       printf('%,d', price * 100) AS paise
FROM products LIMIT 3;""", title='SQLite’s built in functions cover a lot', notes={2: 'printf formats numbers. Apps can add their own functions too, for example in Python with create_function.'})}
<p>SQLite has no procedures, because the program and the database sit in the same room. There is no telephone line that one could save on. Instead of this a program can give the database a function of its own. In Python this is a single line with <code>create_function</code>, and after that you use it in SQL like <code>ROUND</code>.</p>
<h3>Work that runs at night</h3>
<p>There is one more kind of program that lives close to the database: the job that starts by itself at a certain time. At three in the morning the statistics are renewed, old log entries are thrown away, and the photograph for the morning dashboard is taken.</p>
<p>Many servers have a timetable of their own for this. SQL Server has its Agent, MySQL its events, and with PostgreSQL one adds the extension <code>pg_cron</code>. Otherwise the operating system does it.</p>
<p>Three pieces of advice for such night work. Let it be repeatable, so that nothing bad happens if it runs twice. Let it write down when it began, when it finished and how many rows it touched. And let somebody notice when it has not run. The most frequent story about night jobs is that one of them has been silently failing since March, and in October somebody wonders why the numbers have not changed for so long.</p>
''', kw=['stored procedure', 'user defined function', 'PL/pgSQL', 'T-SQL', 'PL/SQL', 'CALL', 'EXEC', 'business logic'])
K.talk('procs', '''Server databases can store whole programs. A stored procedure runs a sequence of statements, such as a transfer, when called with CALL or EXEC. A
user defined function returns a value and can be used inside a query. PostgreSQL uses PL pg SQL, SQL Server uses T SQL, and Oracle uses PL SQL. SQLite
runs inside your app, so it has no procedures in SQL, and the app registers extra functions in its own language. Keeping logic in the database guards
the data for every app and saves round trips, while keeping it in the app is easier to test and move between engines. Think of a recipe card kept in
the kitchen versus one each cook carries in their pocket.''')

K.lesson('levels', 'From intuition to research', f'''
<h3>From the doorbell to the time machine</h3>
{ladder(
    '<p>Triggers are automatic reactions to changes. Generated columns are formulas. Procedures are saved programs.</p>',
    '<p>BEFORE triggers check, AFTER triggers log or update totals, INSTEAD OF triggers make views writable. Generated columns are VIRTUAL or STORED. Procedures and functions live in server engines.</p>',
    '<p>Triggers run inside the same transaction as the statement, so a failing trigger rolls the statement back. Statement level triggers (PostgreSQL, SQL Server) fire once per statement with transition tables, while SQLite only has row level triggers.</p>',
    '<p>Active databases, which react to events with rules, were studied in the 1990s (the HiPAC and Starburst projects). Today change data capture streams every change from the log to other systems, using tools such as Debezium, instead of triggers.</p>')}
{deep('Temporal tables', '<p>SQL:2011 added system versioned tables, which keep every past version of each row automatically, so you can query the data AS OF a past time. SQL Server and MariaDB support them. In SQLite and PostgreSQL the same effect is built with an AFTER UPDATE trigger that copies the old row to a history table.</p>')}
<h3>A second example: the pharmacy in Maribor</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Alenka runs a pharmacy in Maribor. In her table there are 6,200 medicines with their stock. One evening she counts by hand and finds two packets fewer of a strong painkiller than there should be. She wants to know when that happened. The table cannot tell her. It only knows the present.</p>
<p>Her nephew Žiga builds a trigger. On every change of the stock an entry is written: which medicine, how many before, how many after, when and by whom. At first he puts it only on <code>UPDATE</code>. A week later he notices that new deliveries of new medicines come in by <code>INSERT</code> and are missing in the log. So a second one is added, and to be on the safe side a third one for <code>DELETE</code>.</p>
<p>After a month there are 19,000 entries. Alenka looks at the painkiller. On a Thursday at 18:52 the stock went from 14 to 12, but only one packet was sold. The next entry says 18:53, and there another customer paid. The sale had been entered twice by the till because the network had failed for a moment and the till had repeated the message.</p>
<p>It was not theft and nobody&rsquo;s fault. But without the log it would have remained a suspicion, and there are only three people working in the pharmacy.</p>
<p>Žiga now also wants to order automatically by trigger as soon as the stock drops below 5. Alenka likes the idea, he sleeps on it and does it differently. The trigger writes the medicine onto a list called <code>to_order</code>. Every hour a small program looks at the list and sends the order. If the wholesaler&rsquo;s server does not answer, the order simply waits. The till never notices anything of it. Had the trigger itself called the wholesaler, on such an evening nobody would have been able to pay.</p>
<h3>A wrong belief: &ldquo;triggers are bad style&rdquo;</h3>
<p>One hears this often, mostly from people who have once spent a night searching for a ghost. What they found was not a bad tool but a badly used one: a trigger that set off a second one, which set off a third one.</p>
<p>For a log of changes there is hardly anything better. A program can forget to write the log, a bell cannot. So do not ask &ldquo;trigger, yes or no&rdquo;. Ask: does this really have to happen each time, no matter who makes the change. If yes, it belongs to the table. If it only has to happen when a customer clicks on &ldquo;buy&rdquo;, it belongs in the program.</p>
<h3>What you should take with you</h3>
<ul><li>A trigger runs by itself on each change. <code>OLD</code> is before, <code>NEW</code> is after.</li><li>In SQLite and with row triggers it rings once for each row, not once for each command.</li><li>If a trigger looks after a total, you need one each for inserting, changing and deleting.</li><li>Generated columns work out a value from the same row. Nobody can write them wrongly.</li><li>Procedures are buttons with several steps behind them. They save calls but tie you to one manufacturer.</li><li>Nothing that can wait or fail belongs in a trigger. Write it on a list, and let someone else do the work.</li></ul>
<p>Something for today: look for three bells in your home that ring by themselves, for example the oven timer or the warning light in the car. With each one write down the event, the condition and the action. These are the three parts of a trigger.</p>
''', kw=['row level trigger', 'statement level trigger', 'active database', 'change data capture', 'Debezium', 'temporal table'])
K.talk('levels', '''Up the ladder once more. For a beginner, triggers react to changes, generated columns are formulas, and procedures are saved programs. At college
level, know when BEFORE, AFTER and INSTEAD OF triggers fire, and the difference between virtual and stored columns. At masters level, triggers run inside
the same transaction as the statement, so a failing trigger undoes it, and some engines have statement level triggers. At research level, active
databases and change data capture stream every change to other systems. Think of a smoke alarm wired to call the fire station.''')

K.quiz('e', 'A trigger runs', ['When a user clicks it', 'Automatically on INSERT, UPDATE or DELETE', 'Once a day', 'Only on SELECT'], 1, 'By itself.', 'It reacts to data changes.')
K.quiz('e', 'Inside an UPDATE trigger, OLD.price is', ['The new price', 'The price before the change', 'Always NULL', 'An error'], 1, 'Before.', 'OLD is the row before, NEW the row after.')
K.quiz('e', 'A generated column is', ['Typed by the user', 'Computed from other columns', 'A primary key', 'A view'], 1, 'Formula.', 'It is derived from the row.')
K.quiz('e', 'An audit log is best written by', ['A BEFORE trigger that refuses', 'An AFTER trigger', 'A view', 'An index'], 1, 'After the change.', 'Log what really happened.')
K.quiz('m', 'How many times does a row level trigger fire for an UPDATE of 5 rows?', ['Once', '5 times', 'Never', '10 times'], 1, 'Per row.', 'FOR EACH ROW.')
K.quiz('m', 'INSTEAD OF triggers are attached to', ['Indexes', 'Views', 'Columns', 'Databases'], 1, 'Views.', 'They say what a write to a view should do.')
K.quiz('m', 'A STORED generated column', ['Is computed on read', 'Is computed on write and saved', 'Cannot be indexed', 'Can be written directly'], 1, 'Saved.', 'Computed on write.')
K.quiz('m', 'SELECT RAISE(ABORT, \'msg\') in a SQLite trigger', ['Logs a message', 'Stops the statement with an error', 'Commits', 'Retries'], 1, 'Abort.', 'The change is refused.')
K.quiz('m', 'SQL Server runs a stored procedure with', ['CALL', 'EXEC', 'RUN', 'DO'], 1, 'Execute.', 'EXEC proc_name.')
K.quiz('h', 'Why does SQLite have no stored procedures in SQL?', ['It is too old', 'It runs inside the app, which supplies its own code', 'A bug', 'Licence limits'], 1, 'Embedded.', 'The host app registers functions.')
K.quiz('x', 'Streaming every committed change from the log to other systems is called', ['Sharding', 'Change data capture', 'Vacuum', 'Normalization'], 1, 'CDC.', 'Change data capture, for example with Debezium.')

lg = value('shop', 'SELECT count(*) FROM price_log', setup="CREATE TABLE price_log (a, b, c, d); CREATE TRIGGER t AFTER UPDATE OF price ON products WHEN NEW.price <> OLD.price BEGIN INSERT INTO price_log VALUES (OLD.id, OLD.price, NEW.price, 'x'); END; UPDATE products SET price = price + 50 WHERE category = 'Sports';")
K.calc('e', 'An UPDATE raises the price of both Sports products. How many rows does the price log get?', str(lg), 'Once per changed row.',
       ['Two Sports products: Cricket ball and Football.', 'The trigger fires once per row.', eq(f'{lg} log rows')], check=lg)
K.calc('e', 'Football was 850 and rose by 50. What are OLD.price and NEW.price? Give NEW.price.', '900', 'Old plus 50.',
       ['OLD.price = 850.', 'NEW.price = OLD.price + 50.', eq('850 + 50 = 900')], check=900)
ic = value('shop', 'SELECT item_count FROM orders WHERE id = 110', setup="ALTER TABLE orders ADD COLUMN item_count INTEGER NOT NULL DEFAULT 0; UPDATE orders SET item_count = (SELECT COALESCE(SUM(qty), 0) FROM order_items WHERE order_id = orders.id); CREATE TRIGGER a AFTER INSERT ON order_items BEGIN UPDATE orders SET item_count = item_count + NEW.qty WHERE id = NEW.order_id; END; INSERT INTO order_items VALUES (110, 2, 4);")
K.calc('m', 'Order 110 had 1 item. A line with qty 4 is inserted and the trigger adds it. What is item_count now?', str(ic), 'Add qty.',
       ['Before: 1 item (one football).', 'The trigger adds NEW.qty = 4.', eq(f'1 + 4 = {ic}')], check=ic)
K.calc('m', 'A generated total is qty × price. What is it for 12 notebooks at 60?', '720', 'Multiply.',
       ['qty = 12, price = 60.', 'The column multiplies them.', eq('12 × 60 = 720')], check=value('', 'SELECT total FROM l', setup='CREATE TABLE l (qty INTEGER, price INTEGER, total INTEGER GENERATED ALWAYS AS (qty * price)); INSERT INTO l (qty, price) VALUES (12, 60);'))
K.calc('m', 'is_bulk is (qty >= 10). How many of the lines Notebook 12 and Lamp 1 are bulk?', '1', 'Test each.',
       ['12 >= 10 is true, 1.', '1 >= 10 is false, 0.', eq('1 bulk line')], check=1)
K.calc('m', 'A bulk import inserts 50,000 rows into a table with one row level trigger. How many times does it fire?', '50000', 'Once per row.',
       ['Row level triggers fire for each row.', 'There are 50,000 rows.', eq('50,000 times')], check=50000)
K.calc('h', 'Each trigger run adds 0.02 ms. How many milliseconds do the 50,000 runs add?', '1000', 'Multiply.',
       ['50,000 runs.', '0.02 ms each.', eq('50,000 × 0.02 = 1,000 ms, one second')], check=1000, tol=0.001)
K.calc('h', 'A procedure replaces 4 separate statements sent from the app, each with 3 ms of network delay. How many ms of delay are saved?', '9', 'One call instead of four.',
       ['Before: 4 round trips, 12 ms.', 'After: 1 round trip, 3 ms.', eq('12 − 3 = 9 ms')], check=9)

K.must('Triggers', 'CREATE TRIGGER ... BEFORE or AFTER INSERT, UPDATE or DELETE. NEW is the new row, OLD the old one. Fires once per row in SQLite.')
K.must('Uses', 'Audit logs, history tables, stored totals, refusing bad values, INSTEAD OF to make views writable.')
K.must('Generated columns', 'GENERATED ALWAYS AS (expr) VIRTUAL or STORED. Computed, never written by hand.')
K.must('Procedures', 'Server engines store programs: PL/pgSQL, T-SQL, PL/SQL. SQLite uses functions from the host app.')
K.must('Judgement', 'Keep triggers short and documented. Choose database or app logic by who must be guarded and how it will be tested.')

T = K.topic(
    slug='sql-programmable', topic='sql-programmable', step=(8, 'Professional SQL', 'sql-pro', 'Logic inside the database, security, scaling to many machines, and the differences between engines.', 'Advanced'),
    title='Triggers, generated columns and procedures', short='Triggers and procedures', badge='8.1', minutes=40, added='2026-11-23',
    lead='Put logic inside the database: triggers that react to every change, generated columns that compute themselves, and stored procedures in server engines.',
    desc='CREATE TRIGGER, BEFORE, AFTER and INSTEAD OF, NEW and OLD, WHEN and RAISE, audit logs, stored totals, writable views, generated columns VIRTUAL and STORED, stored procedures and functions in PostgreSQL, SQL Server, MySQL and Oracle, database versus application logic.',
    summary='Triggers, generated columns and stored procedures.',
    keywords=['trigger', 'generated column', 'stored procedure', 'audit log', 'INSTEAD OF', 'PL/pgSQL'],
    recap='<p>Triggers react to changes, generated columns compute themselves, and procedures store programs in server engines.</p>')
