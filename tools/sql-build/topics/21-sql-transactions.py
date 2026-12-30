# Chapter 7.3: transactions and concurrency: ACID, BEGIN, COMMIT, ROLLBACK, autocommit, SAVEPOINT, isolation levels and the
# anomalies they prevent (dirty read, non repeatable read, phantom, lost update, write skew), locking, MVCC, deadlocks,
# SQLite journal and WAL modes, and default isolation levels across engines.
# Sources: sqlite.org lang_transaction.html (DEFERRED, IMMEDIATE, EXCLUSIVE), lang_savepoint.html, isolation.html
# (SQLite transactions are serializable), wal.html, atomiccommit.html, postgresql.org transaction-iso.html (default READ
# COMMITTED, SSI for SERIALIZABLE), MySQL innodb-transaction-isolation-levels.html (default REPEATABLE READ), Microsoft
# SET TRANSACTION ISOLATION LEVEL docs (default READ COMMITTED), Haerder and Reuter 1983 (the term ACID), Berenson et al.
# 1995 "A Critique of ANSI SQL Isolation Levels".
from cvkit import fx, fxs, ladder, scene, note, deep, table, steps, eq
from sqlkit import SKit, pk, value, grid

K = SKit()

ACC = "CREATE TABLE accounts (name TEXT PRIMARY KEY, balance INTEGER NOT NULL CHECK (balance >= 0)); INSERT INTO accounts VALUES ('Asha', 500), ('Ravi', 200);"

K.lesson('acid', 'All or nothing: transactions and ACID', f'''
<h3>Two trapeze artists</h3>
<p>In the circus an artist lets go of one bar and catches the other. There is a moment in which she is holding neither. For the audience this moment is exciting. It must not be a state that lasts. Either she is over there, or she never let go.</p>
<p>With a bank transfer there is the same moment. First 300 is taken from Asha, then it is given to Ravi. In between the money is nowhere. If the electricity fails at this moment, 300 have disappeared from the world, and no one has stolen them.</p>
<p>A transaction puts a bracket around both steps. For the outside world there is only before and after. The state in between is seen by nobody, and if something goes wrong, it is as though nothing had begun.</p>
{fxs(fx('Transaction', '<code>BEGIN; ... ; COMMIT;</code>', 'COMMIT makes every change permanent at once.', key=True),
     fx('Undo', '<code>ROLLBACK;</code>', 'Throws away every change since BEGIN.'))}
<p><code>BEGIN</code> opens the bracket. <code>COMMIT</code> closes it and says: this counts. <code>ROLLBACK</code> tears it up. You can think of it as writing with a pencil. Until the <code>COMMIT</code> everything is in pencil. With the <code>COMMIT</code> it is traced over with ink.</p>
{K.sql('commit', ACC + """
BEGIN;
UPDATE accounts SET balance = balance - 300 WHERE name = 'Asha';
UPDATE accounts SET balance = balance + 300 WHERE name = 'Ravi';
COMMIT;
SELECT name, balance, (SELECT SUM(balance) FROM accounts) AS total FROM accounts;""", db='', title='A transfer that commits', notes={2: 'Start the transaction.', 5: 'Both changes become permanent together. The total stays 700.'})}
<p>At the end Asha has 200 and Ravi 500. In the last column stands the sum, 700, just as before. With transfers this is the simplest check of all: money moves, it does not become more or less. If in your own programs there is such a number that must always stay the same, look at it often. It notices mistakes that you did not think of.</p>
{K.sql('rollback', ACC + """
BEGIN;
UPDATE accounts SET balance = balance - 300 WHERE name = 'Asha';
ROLLBACK;
SELECT * FROM accounts;""", db='', title='Changed your mind: ROLLBACK', notes={4: 'Asha’s 300 comes back. Nothing since BEGIN is kept.'})}
<p>Here the pencil is rubbed out. The 300 had already been subtracted, and still Asha has 500 at the end. The database remembered what it looked like before.</p>
<h3>The four letters</h3>
{table(['Letter', 'Promise', 'In the transfer'], [
    ['A, atomicity', 'all statements happen, or none', 'never only one of the two UPDATEs'],
    ['C, consistency', 'every rule holds after the transaction', 'CHECK (balance >= 0) is never broken'],
    ['I, isolation', 'running transactions do not see each other’s half done work', 'nobody sees the money in mid air'],
    ['D, durability', 'once committed, the change survives a crash', 'after COMMIT returns, a power cut cannot undo it']])}
<p>ACID is asked about in nearly every interview. It is easier to remember if you have a picture for each letter.</p>
<p>A stands for all or nothing: the trapeze artist. C stands for the rules: whatever you do inside the bracket, at the end all constraints have to be fulfilled again. I stands for being undisturbed: as if everybody had the database to themselves. D stands for permanent: once it has said &ldquo;done&rdquo;, it is done, even if somebody pulls out the plug a second later.</p>
<p>The last one is less obvious than it sounds. When a program saves a file, it often still lies in the memory for a few seconds. A database that says <code>COMMIT</code> has waited until the data really are on the disk.</p>
{note('Without BEGIN, each statement is its own transaction (autocommit). Many small INSERTs inside one BEGIN ... COMMIT also run far faster, because the engine syncs to disk once instead of once per row.', 'tip')}
<p>The tip in the box can make an import a hundred times faster. A thousand insertions without a bracket mean waiting for the disk a thousand times. With a bracket around it one waits once. It is like the post office: a thousand letters in one bag are one trip.</p>
{K.lab('l-transfer', 'e', 'Transfer 150', 'Inside one transaction, move 150 from Asha to Ravi and commit. Then show every account ordered by name.',
"""BEGIN;
UPDATE accounts SET balance = balance - 150 WHERE name = 'Asha';
UPDATE accounts SET balance = balance + 150 WHERE name = 'Ravi';
COMMIT;
SELECT * FROM accounts ORDER BY name;""", db='', setup=ACC, hint='BEGIN, two UPDATEs, COMMIT, then SELECT.', why='Asha 350, Ravi 350, total still 700.', ordered=True)}
<h3>How long is a transaction allowed to be</h3>
<p>As short as possible, and there is a simple picture for it. Whoever stands in the only telephone box should have the number ready beforehand. They should not go in, pick up the receiver and only then begin to look for the slip of paper.</p>
<p>First collect everything outside: read the form, check the values, work out the total, ask the other server. Only then <code>BEGIN</code>, two or three commands, <code>COMMIT</code>. In between there must be no waiting for a person, no email and no question to another service. If a customer goes to get a coffee while your transaction is open, others may be standing in front of the box.</p>
<p>The other extreme is also wrong. If you import 100,000 rows and write a <code>COMMIT</code> after each one, the database waits for the disk 100,000 times. If you do everything in one, a mistake in the last row destroys two hours of work. In between lies the reasonable solution: packages of a few thousand each, with a note of how far you have got.</p>
''', kw=['transaction', 'BEGIN', 'COMMIT', 'ROLLBACK', 'ACID', 'atomicity', 'durability', 'autocommit'])
K.talk('acid', '''Moving money from Asha to Ravi takes two updates, and if the power fails in between, money vanishes. A transaction groups statements so they all
happen or none do. You write BEGIN, the statements, and COMMIT to make everything permanent at once, or ROLLBACK to throw it all away. Databases promise
four things, called ACID. Atomicity means all or nothing. Consistency means every rule still holds afterwards. Isolation means others never see your
half done work. Durability means a committed change survives a crash. Without BEGIN, each statement is its own small transaction. Think of a shop
till where the sale only counts once the receipt prints.''')

K.lesson('failure', 'Errors, savepoints and failed transfers', f'''
<h3>When the second step does not work</h3>
<p>You are baking a cake and only notice after the third egg that there is no flour. With a cake the eggs are gone. With a transaction you can say: back to the beginning, the eggs are whole again.</p>
<p>But you have to say it. The database does not do this for you in every case, and this is the most important point in this lesson.</p>
{pk('sqtx')}
<p>First choose the transfer that succeeds and then the one that fails. Look at the balance in the middle of the second story. For a moment Ravi has money that belongs to nobody. Then leave the two stories with the lost update for the next lesson, there we shall need them.</p>
{K.sql('fail', ACC + """
BEGIN;
UPDATE accounts SET balance = balance + 700 WHERE name = 'Ravi';
UPDATE accounts SET balance = balance - 700 WHERE name = 'Asha';""", db='', title='The second step breaks a rule', err=True, notes={3: 'Ravi gets 700 inside the transaction.', 4: 'Asha only has 500: the CHECK refuses. The app must now ROLLBACK, so Ravi’s extra 700 disappears too.'})}
<p>Ravi is given 700. Then 700 is to be taken from Asha, but she only has 500, and the rule <code>balance &gt;= 0</code> refuses. The error message comes after the second command. The first one was successful, and it is still there, in pencil.</p>
<p>What happens now depends on the program. If it does <code>ROLLBACK</code>, everything is fine. If it does not notice the error and simply writes <code>COMMIT</code>, Ravi has 700 for free. This is not a mistake in the database. The database asked, and somebody said &ldquo;yes, that is right&rdquo;.</p>
{steps('What an app does around a transaction', [
    'BEGIN.',
    'Run each statement and check for an error.',
    'On any error, ROLLBACK and report the problem.',
    'If every statement worked, COMMIT. Most database libraries wrap this in a "with transaction" block.'])}
<p>In most programming languages there is a form in which one cannot forget this. One writes the steps inside a block, and if anything goes wrong in the block, the <code>ROLLBACK</code> comes by itself. Always use this form. Whoever writes <code>BEGIN</code> and <code>COMMIT</code> by hand forgets the case with the error at some point.</p>
{note('In SQLite a failed statement inside a transaction undoes only that statement by default. The transaction stays open, and it is the program’s job to ROLLBACK. PostgreSQL marks the whole transaction as failed until you ROLLBACK.', 'warn')}
<h3>A bookmark in the middle</h3>
{K.sql('savepoint', ACC + """
BEGIN;
UPDATE accounts SET balance = balance - 100 WHERE name = 'Asha';
SAVEPOINT bonus;
UPDATE accounts SET balance = balance + 999 WHERE name = 'Ravi';
ROLLBACK TO bonus;
UPDATE accounts SET balance = balance + 100 WHERE name = 'Ravi';
COMMIT;
SELECT * FROM accounts;""", db='', title='SAVEPOINT undoes part of a transaction', notes={4: 'A named point inside the transaction.', 6: 'Undo only what came after the savepoint. The first UPDATE stays.'})}
<p>Sometimes one does not want to throw everything away. In a long hike one remembers the last junction. If the path ends at a fence, one does not go back to the car park but only to the junction.</p>
<p><code>SAVEPOINT bonus</code> is the junction. The 999 for Ravi were a mistake and are taken back with <code>ROLLBACK TO bonus</code>. The 100 that were taken from Asha before are still valid. Then comes the right amount, and at the end <code>COMMIT</code> for everything together.</p>
<p>This is used for example when importing a list. A savepoint is set before each row. If a row is broken, one goes back to the savepoint, notes the number of the row and carries on. At the end 4,997 of 5,000 rows are in, and there is a list with the three others.</p>
{K.lab('l-save', 'm', 'Keep the first change only', 'In one transaction: take 50 from Asha, set a savepoint <code>s1</code>, add 5000 to Ravi by mistake, roll back to s1, and commit. Show every account ordered by name.',
"""BEGIN;
UPDATE accounts SET balance = balance - 50 WHERE name = 'Asha';
SAVEPOINT s1;
UPDATE accounts SET balance = balance + 5000 WHERE name = 'Ravi';
ROLLBACK TO s1;
COMMIT;
SELECT * FROM accounts ORDER BY name;""", db='', setup=ACC, hint='BEGIN, UPDATE, SAVEPOINT s1, UPDATE, ROLLBACK TO s1, COMMIT, SELECT.', why='Only the change before the savepoint survives: Asha 450, Ravi 200.', ordered=True)}
''', kw=['SAVEPOINT', 'ROLLBACK TO', 'error handling', 'failed transaction', 'nested transaction'])
K.talk('failure', '''When a statement inside a transaction fails, the program decides what happens next. Usually it rolls everything back, so a transfer that cannot finish
leaves both accounts as they were. In the animation, pick the failing transfer and watch Ravi receive money, Asha's check fail, and the rollback put
everything back. A savepoint is a named marker inside a transaction. ROLLBACK TO that name undoes only what came after it, and the earlier work stays.
Most database libraries wrap begin, commit and rollback in one block, so you rarely forget. Think of the undo button in a drawing app that goes back to a
checkpoint.''')

K.lesson('isolation', 'Isolation levels and anomalies', f'''
<h3>Two people and one shopping list</h3>
<p>On the fridge hangs a piece of paper: &ldquo;Eggs: 6&rdquo;. Your partner reads the 6, thinks that two more are needed for the cake, and goes to get a pen. In the meantime you read the 6, think that four more are needed for breakfast, and write a 10 there. Then your partner comes back and writes an 8 over it. Your four eggs have disappeared, and nobody did anything wrong.</p>
<p>This is called a lost update. It comes about because between reading and writing there is time in which somebody else does something. With one single user it never happens. With two it happens now and then, and with two thousand it happens every day. In testing it is hardly ever noticed.</p>
{table(['Anomaly', 'What goes wrong'], [
    ['Dirty read', 'you read another transaction’s change before it commits, and it later rolls back'],
    ['Non repeatable read', 'you read a row twice and get different values, because someone committed in between'],
    ['Phantom', 'you run the same WHERE twice and new rows appear'],
    ['Lost update', 'two transactions read the same value and both write, so one change is overwritten'],
    ['Write skew', 'two transactions each check a rule, then write different rows, and together break the rule']])}
<p>There are more such cases. With a dirty read you see something that was written in pencil only and is rubbed out a moment later. With a non repeatable read you look at the same thing twice and find something different. With a phantom you count the guests twice, and the second time there is one more in the room.</p>
<h3>How well one wants to be shielded</h3>
<p>You could avoid all of this if only one person were allowed into the kitchen at a time. That is completely safe, and at the door there is a queue. In a restaurant with twenty cooks this would be the end.</p>
<p>So there are levels. Each lets a little more happen and therefore works with less waiting.</p>
{table(['Level', 'Dirty read', 'Non repeatable read', 'Phantom'], [
    ['READ UNCOMMITTED', 'possible', 'possible', 'possible'],
    ['READ COMMITTED', 'prevented', 'possible', 'possible'],
    ['REPEATABLE READ', 'prevented', 'prevented', 'possible in the standard'],
    ['SERIALIZABLE', 'prevented', 'prevented', 'prevented']])}
{table(['Engine', 'Default level'], [
    ['PostgreSQL', 'READ COMMITTED'],
    ['MySQL InnoDB', 'REPEATABLE READ'],
    ['SQL Server, Oracle', 'READ COMMITTED'],
    ['SQLite', 'SERIALIZABLE in effect: one writer at a time']])}
<p>Take a moment with the third table. You did not choose the level. It was set by the manufacturer, and with most of them it is the second one. That means: if you do nothing, you may find a different number at the second look within the same transaction. Whoever learned with MySQL and then changes to PostgreSQL has a different level without having changed a single line.</p>
<p>For everyday life the second level is usually fine. For things like bookings, stock and money one looks more closely. Either one raises the level for this one transaction, or one uses the following means.</p>
<h3>Letting the database do the sum</h3>
{K.sql('atomicupd', ACC + """
UPDATE accounts SET balance = balance + 100 WHERE name = 'Asha';
UPDATE accounts SET balance = balance + 1000 WHERE name = 'Asha';
SELECT * FROM accounts WHERE name = 'Asha';""", db='', title='Let the database do the arithmetic', notes={2: 'balance = balance + 100 reads and writes in one step, so no other update can slip in between.', 3: 'Both changes count: 1600.'})}
<p>Go back to the fridge. The mistake came about because each of you worked out the new number yourself and then wrote down a finished number. If you had written &ldquo;four more&rdquo; and your partner &ldquo;two more&rdquo;, everything would have been right, in whichever order.</p>
<p><code>SET balance = balance + 100</code> is &ldquo;a hundred more&rdquo;. The database reads and writes in one move, and nobody gets in between. Both changes count, and in the end it is 1600.</p>
{note('The lost update in the animation happens because the app read a value, computed in its own memory, and wrote a fixed number back. Writing balance = balance + 100, or locking with SELECT ... FOR UPDATE, prevents it.', 'tip')}
<p>You can now look at the two stories in the animation: &ldquo;lost update&rdquo; and &ldquo;lost update fixed&rdquo;. The two differ in a single line.</p>
''', kw=['isolation level', 'dirty read', 'non repeatable read', 'phantom read', 'lost update', 'write skew', 'READ COMMITTED', 'SERIALIZABLE'])
K.talk('isolation', '''Many people use a database at the same moment, and full isolation is expensive, so the SQL standard offers four isolation levels. Each prevents
more problems. A dirty read sees someone's change before it commits. A non repeatable read gets a different value the second time. A phantom is a new
row that appears when you repeat a search. A lost update happens when two people read the same balance and both write, so one change is overwritten.
PostgreSQL and SQL Server default to read committed, MySQL to repeatable read, and SQLite allows one writer at a time. Letting the database do the
arithmetic, as in balance equals balance plus one hundred, avoids lost updates. Think of two cashiers updating the same paper ledger.''')

K.lesson('locks', 'Locks, MVCC, deadlocks and the journal', f'''
<h3>The key to the fitting room</h3>
<p>In a small shop there is one fitting room, and the key to it hangs at the till. Whoever has the key is inside. Whoever wants to go in waits. This is a lock, and it works. The disadvantage can be seen on Saturday afternoon.</p>
<p>Now some of the people do not even want to try anything on. They only want to look at the price list that hangs inside. For them the shop hangs a copy of the list outside. It may be a minute old, but nobody has to wait for it.</p>
{table(['Tool', 'How it works', 'Used by'], [
    ['Row locks', 'a writer locks the rows it changes until commit, other writers wait', 'PostgreSQL, MySQL InnoDB, SQL Server, Oracle'],
    ['MVCC', 'each change creates a new row version, readers see the versions committed before they started', 'PostgreSQL, Oracle, InnoDB, SQL Server snapshot isolation'],
    ['Database lock', 'one writer for the whole database at a time', 'SQLite'],
    ['Write ahead log', 'changes go to a log first, so a crash can replay or undo them', 'almost every engine, SQLite in WAL mode']])}
<p>This second way is called MVCC. If someone changes a row, the old version remains for a while. Whoever began reading earlier sees the old version until the end. So readers do not disturb writers and writers do not disturb readers. Only two who want to write the same thing have to line up.</p>
<p>The old versions have to be cleared away at some point. With PostgreSQL a kind of cleaner does this, called vacuum. If somebody leaves a transaction open for hours, it cannot clear away anything, because somebody might still want to see the old versions. So open transactions late, and close them soon. Never wait for a person in between.</p>
<h3>Two cars in a narrow lane</h3>
{steps('A deadlock', [
    'Transaction 1 locks Asha’s row, then asks for Ravi’s.',
    'Transaction 2 locked Ravi’s row first, and now asks for Asha’s.',
    'Each waits for the other forever.',
    'The engine detects the cycle and aborts one of them with a deadlock error. The app should retry it.',
    'Prevention: always lock rows in the same order, for example by account id.'])}
<p>In a narrow lane two cars are facing each other. Neither can go forward, neither wants to go back. They could stand there until tomorrow. The database is the policeman who notices this and says to one of them: you reverse. This one gets an error message and has to try again.</p>
<p>The best prevention is a one way street. If all programs always lock the accounts in the same order, for example the smaller number first, then two can never meet head on. A deadlock now and then is no drama, as long as the program repeats the attempt.</p>
{K.sql('modes', """PRAGMA journal_mode;
BEGIN IMMEDIATE;
CREATE TABLE t (x INTEGER);
COMMIT;
SELECT name FROM sqlite_schema WHERE name = 't';""", db='', title='SQLite transaction modes', notes={1: 'In memory databases report memory. Files default to delete, and many apps switch to wal for better concurrency.', 2: 'IMMEDIATE takes the write lock at BEGIN. DEFERRED (the default) waits until the first write.'})}
<p>SQLite is a shop with one single key. Only one can write at a time. For an app on the telephone or a small website this is quite enough, because each writing takes only a few thousandths of a second. In the mode <code>wal</code> readers can also carry on while somebody is writing. For most apps this setting is worthwhile.</p>
{scene('booking the last train seat', '<p>Two people press Book on the last seat at the same moment. With SELECT ... FOR UPDATE on the seat row (PostgreSQL, MySQL), the second request waits until the first commits, then sees the seat is taken and gets a polite "sold out". Without a lock, both could read "free" and both get tickets for the same seat, a classic race condition.</p>')}
<p>There are three ways to sell the last seat correctly. One can lock the row while looking, as in the box. One can write <code>UPDATE seats SET taken = 1 WHERE id = 7 AND taken = 0</code> and then look at whether one row or none was changed. Whoever gets a 1 has the seat. Or one puts a <code>UNIQUE</code> rule on the seat and the train, and the second insertion fails. The second and the third are the simplest, and one can hardly make a mistake with them.</p>
{K.lab('l-fail', 'h', 'Roll back a failed transfer', 'Start a transaction, add 700 to Ravi, then roll back (the matching withdrawal from Asha would fail). Show every account ordered by name.',
"""BEGIN;
UPDATE accounts SET balance = balance + 700 WHERE name = 'Ravi';
ROLLBACK;
SELECT * FROM accounts ORDER BY name;""", db='', setup=ACC, hint='BEGIN, the UPDATE, ROLLBACK, SELECT.', why='Nothing changed: Asha 500, Ravi 200.', ordered=True)}
<h3>What happens when the plug is pulled</h3>
<p>You press <code>COMMIT</code>, the program says &ldquo;done&rdquo;, and a hundredth of a second later the electricity fails. When the computer starts again, the change is there. How does this work?</p>
<p>Before the database touches the actual table, it writes down in a separate file what it is going to do. This is a diary, and it is only ever added to at the end, which is quick. Only when this entry really is on the disk does it say &ldquo;done&rdquo;. After that it can carry over the change to the big table in peace.</p>
<p>If the power fails, it reads the diary on starting. What was finished in it is carried out once more. What was only half there is thrown away. It is like a cook who writes the order on the board before beginning to cook. If somebody calls them away, the next one can see on the board what has been ordered.</p>
<p>With SQLite this file lies next to your database and is called <code>-journal</code> or <code>-wal</code>. Never delete it by hand because you think that it is rubbish. In it there may be the last hour of work. And if you copy a database, do not just copy the one file while a program is running. Use <code>VACUUM INTO</code> or the <code>.backup</code> command, they do it properly.</p>
''', kw=['lock', 'row lock', 'MVCC', 'deadlock', 'write ahead log', 'WAL', 'BEGIN IMMEDIATE', 'SELECT FOR UPDATE', 'race condition'])
K.talk('locks', '''Engines keep their promises with two main tools. Locks make other writers wait until a transaction commits. MVCC, multi version concurrency control,
keeps old versions of rows, so readers see a consistent snapshot while a writer works, and readers never block writers. SQLite takes a simpler path,
with one writer for the whole database at a time. A deadlock happens when two transactions each hold a lock the other needs, and the engine breaks it by
cancelling one, which the app should retry. Locking rows in the same order prevents most deadlocks. A write ahead log records changes first, so a crash
can be repaired. Think of two people at a narrow door, each waiting for the other to go first.''')

K.lesson('levels', 'From intuition to research', f'''
<h3>From the trapeze to Jim Gray</h3>
{ladder(
    '<p>A transaction is all or nothing. COMMIT keeps the changes, ROLLBACK throws them away.</p>',
    '<p>ACID, isolation levels and their anomalies, autocommit, savepoints. Use atomic UPDATEs or row locks to avoid lost updates, and retry on deadlock or serialization errors.</p>',
    '<p>Serializability means the result equals some one at a time order. Two phase locking guarantees it with locks. Snapshot isolation, used by many MVCC engines, still allows write skew (Berenson et al., 1995), and PostgreSQL’s SERIALIZABLE adds Serializable Snapshot Isolation to catch it (Cahill et al., 2008).</p>',
    '<p>Distributed transactions across machines use two phase commit, and consensus protocols such as Paxos and Raft replicate the log. Systems such as Google Spanner (2012) use synchronized clocks to give global ordering, and CockroachDB and TiDB follow similar ideas.</p>')}
{deep('Where ACID came from', '<p>Jim Gray described the transaction concept in 1981, and Theo Haerder and Andreas Reuter named the four properties ACID in 1983. Gray received the Turing Award in 1998 largely for this work.</p>')}
<h3>A second example: the potters&rsquo; cooperative in Faenza</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Eight potters in Faenza share a shop and a kiln. The kiln has twelve shelves, and whoever wants to fire something books shelves for one of the days on the website. Simona wrote the website.</p>
<p>For a year everything goes well. Then, in the week before Christmas, there are thirteen bookings for twelve shelves on one day. Simona looks at the program. It first counts how many are booked, and if there are fewer than twelve, it inserts the booking. This is correct. She tries it ten times, and it is right ten times.</p>
<p>Her brother Tiziano sits down next to her with a second computer. On three they both press the button for the last shelf. Both get a confirmation. In the time between counting and inserting there are about thirty thousandths of a second, and during this time both had counted eleven.</p>
<p>A transaction around the two steps does not help by itself, as they find out. With the second level both still count eleven, because neither sees what the other has not confirmed yet. That surprises Simona. She had thought that <code>BEGIN</code> protects from everything.</p>
<p>Then they change the table instead of the program. Each shelf of each day becomes a row of its own: 14 December, shelf 1, shelf 2, up to 12. In the column <code>potter</code> nothing stands yet. Booking is now one <code>UPDATE</code> with the condition that the box is still empty. Whoever changes one row has the shelf. Whoever changes none gets the message &ldquo;just gone&rdquo;. A thirteenth shelf cannot be booked, because there is no row for it.</p>
<p>They press the button together on three once more. One gets the shelf, the other the message. The two of them do this twenty times, and it is never otherwise. At the end they have a picture of the kiln with twelve boxes, and one sees who has which one. That had been missing before anyway.</p>
<h3>A wrong belief: &ldquo;with BEGIN and COMMIT everything is safe&rdquo;</h3>
<p>The bracket makes sure that all happens or nothing. This is the A of the four letters. It does not automatically make sure that two brackets do not get in each other&rsquo;s way. That is the I, and it depends on the level.</p>
<p>As soon as a program first reads and then writes on the basis of what it has read, ask yourself: what happens if somebody else does the same between the two. If the answer frightens you, there are four remedies. Let the database do the sum. Put the condition into the <code>UPDATE</code>. Lock the row while reading. Or have a <code>UNIQUE</code> rule that makes the impossible impossible.</p>
<h3>What you should take with you</h3>
<ul><li>A transaction makes one step out of several. From outside there is only before and after.</li><li>After an error the program has to say <code>ROLLBACK</code>. Use the block form of your language, which does it by itself.</li><li>A savepoint is a junction to which one can return without losing everything.</li><li>Between reading and writing somebody else can get in. This is where the errors come from that never show up in tests.</li><li>Write &ldquo;100 more&rdquo; and not &ldquo;now 600&rdquo;.</li><li>Keep transactions short, and always lock in the same order.</li></ul>
<p>Something for today: think of a situation at home or at work in which two people looked at the same thing and both acted, for instance buying milk twice. Work out which of the four remedies would have prevented it.</p>
''', kw=['serializability', 'two phase locking', 'snapshot isolation', 'SSI', 'two phase commit', 'Spanner', 'Jim Gray'])
K.talk('levels', '''Here is the ladder. For a beginner, a transaction is all or nothing. At college level, know ACID, the isolation levels and their problems, savepoints,
and how to avoid lost updates. At masters level, serializable means the result matches some one at a time order, two phase locking guarantees it, and
snapshot isolation can still allow write skew. At research level, transactions span many machines with two phase commit and consensus, and Google
Spanner even uses synchronized clocks. Think of a relay race where the baton is never in two hands at once.''')

K.quiz('e', 'Which statement makes a transaction’s changes permanent?', ['SAVE', 'COMMIT', 'END ONLY', 'STORE'], 1, 'Commit.', 'COMMIT ends the transaction and keeps the changes.')
K.quiz('e', 'ROLLBACK', ['Repeats the transaction', 'Undoes changes since BEGIN', 'Deletes the table', 'Commits twice'], 1, 'Undo.', 'Everything since BEGIN is thrown away.')
K.quiz('e', 'The A in ACID stands for', ['Accuracy', 'Atomicity', 'Availability', 'Access'], 1, 'All or nothing.', 'Atomicity.')
K.quiz('e', 'Without BEGIN, each statement', ['Fails', 'Is its own transaction', 'Waits forever', 'Is ignored'], 1, 'Autocommit.', 'Each statement commits by itself.')
K.quiz('m', 'Reading another transaction’s uncommitted change is a', ['Phantom', 'Dirty read', 'Lost update', 'Deadlock'], 1, 'Not yet committed.', 'A dirty read.')
K.quiz('m', 'PostgreSQL’s default isolation level is', ['READ UNCOMMITTED', 'READ COMMITTED', 'REPEATABLE READ', 'SERIALIZABLE'], 1, 'Committed.', 'READ COMMITTED.')
K.quiz('m', 'MySQL InnoDB’s default isolation level is', ['READ COMMITTED', 'REPEATABLE READ', 'SERIALIZABLE', 'READ UNCOMMITTED'], 1, 'Repeatable.', 'REPEATABLE READ.')
K.quiz('m', 'ROLLBACK TO sp undoes', ['Everything', 'Only changes after savepoint sp', 'Only the last statement', 'Nothing'], 1, 'Partial.', 'Work before the savepoint stays.')
K.quiz('m', 'Which update avoids a lost update?', ['SET balance = 600', 'SET balance = balance + 100', 'DELETE then INSERT', 'SELECT then SET'], 1, 'Atomic arithmetic.', 'The read and write happen in one step.')
K.quiz('h', 'Two transactions wait for each other’s locks. This is a', ['Phantom', 'Deadlock', 'Dirty read', 'Savepoint'], 1, 'Cycle of waits.', 'The engine aborts one of them.')
K.quiz('x', 'Which anomaly can snapshot isolation still allow?', ['Dirty read', 'Write skew', 'Non repeatable read', 'Lost commit'], 1, 'Disjoint writes.', 'Write skew, caught by SSI.')

K.calc('e', 'Asha 500, Ravi 200. After a committed transfer of 300 from Asha to Ravi, what is Ravi’s balance?', '500', 'Add 300.',
       ['Asha drops to 200.', 'Ravi gains 300.', eq('200 + 300 = 500')], check=value('', "SELECT balance FROM accounts WHERE name = 'Ravi'", setup=ACC + " UPDATE accounts SET balance = balance - 300 WHERE name = 'Asha'; UPDATE accounts SET balance = balance + 300 WHERE name = 'Ravi';"))
K.calc('e', 'What is the total of both balances after that transfer?', '700', 'Money is conserved.',
       ['Asha 200 and Ravi 500.', 'Add them.', eq('200 + 500 = 700, unchanged')], check=700)
K.calc('m', 'In the lost update story, Asha has 500. A refund of 100 and a salary of 1000 both read 500 first. What balance is left at the end?', '1500', 'The second write wins.',
       ['A writes 500 + 100 = 600.', 'B writes 500 + 1000 = 1500 over it.', eq('1500, while 1600 was correct')], check=1500)
K.calc('m', 'How much money did the lost update make disappear?', '100', 'Correct minus actual.',
       ['Correct: 500 + 100 + 1000 = 1600.', 'Actual: 1500.', eq('1600 − 1500 = 100')], check=100)
K.calc('m', 'In the savepoint example, Asha pays 100, Ravi gets +999 which is rolled back to the savepoint, then Ravi gets 100. What is Ravi’s final balance?', '300', 'The 999 is undone.',
       ['ROLLBACK TO removes the +999.', 'Then Ravi gets 100.', eq('200 + 100 = 300')], check=value('', "SELECT balance FROM accounts WHERE name = 'Ravi'", setup=ACC + " BEGIN; UPDATE accounts SET balance = balance - 100 WHERE name = 'Asha'; SAVEPOINT b; UPDATE accounts SET balance = balance + 999 WHERE name = 'Ravi'; ROLLBACK TO b; UPDATE accounts SET balance = balance + 100 WHERE name = 'Ravi'; COMMIT;"))
K.calc('m', '10,000 INSERTs in autocommit mode, each needing a 5 ms disk sync. How long do the syncs take?', '50', 'Seconds.',
       ['Each INSERT is its own transaction.', '10,000 × 5 ms = 50,000 ms.', eq('50 seconds')], check=50)
K.calc('h', 'The same 10,000 INSERTs inside one BEGIN ... COMMIT need one sync. How many times fewer syncs is that?', '10000', 'Divide.',
       ['Before: 10,000 syncs.', 'After: 1 sync.', eq('10,000 ÷ 1 = 10,000 times fewer')], check=10000)
K.calc('h', 'Two transactions lock rows in opposite orders. How many locks does each one hold when the deadlock starts?', '1', 'Each holds one and waits for one.',
       ['T1 holds Asha and waits for Ravi.', 'T2 holds Ravi and waits for Asha.', eq('1 lock each')], check=1)

K.must('Transactions', 'BEGIN ... COMMIT groups statements, ROLLBACK undoes them. Autocommit makes each statement its own transaction.')
K.must('ACID', 'Atomicity, consistency, isolation, durability.')
K.must('Savepoints', 'SAVEPOINT name, ROLLBACK TO name undoes part of a transaction.')
K.must('Isolation', 'READ UNCOMMITTED, READ COMMITTED, REPEATABLE READ, SERIALIZABLE prevent more anomalies in turn. Know your engine’s default.')
K.must('Concurrency', 'Use balance = balance + x or SELECT ... FOR UPDATE against lost updates. Lock in a fixed order and retry on deadlock.')

T = K.topic(
    slug='sql-transactions', topic='sql-transactions', step=(7, 'Performance and transactions', 'sql-perf', 'How indexes and query plans make queries fast, and how transactions keep data correct when many people work at once.', 'Advanced'),
    title='Transactions and concurrency', short='Transactions', badge='7.3', minutes=45, added='2026-11-23',
    lead='Keep data correct with all or nothing transactions, undo safely with ROLLBACK and savepoints, and understand isolation levels, locks, MVCC and deadlocks when many users write at once.',
    desc='BEGIN, COMMIT, ROLLBACK, autocommit, ACID, SAVEPOINT, error handling, isolation levels, dirty reads, non repeatable reads, phantoms, lost updates, write skew, engine defaults, locks, MVCC, deadlocks, WAL, SELECT FOR UPDATE, distributed transactions.',
    summary='ACID transactions, savepoints, isolation levels, locks, MVCC and deadlocks.',
    keywords=['transaction', 'ACID', 'COMMIT', 'ROLLBACK', 'isolation level', 'MVCC', 'deadlock'],
    recap='<p>Transactions are all or nothing, isolation levels decide what concurrent users can see, and locks or MVCC keep the promises.</p>')
