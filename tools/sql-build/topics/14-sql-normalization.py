# Chapter 5.1: normalization: anomalies, functional dependencies, 1NF, 2NF, 3NF, BCNF, a look at 4NF and 5NF,
# lossless decomposition, denormalization and when it is worth it.
# Sources: Codd 1970 (relational model, first normal form), Codd 1971 "Further Normalization of the Data Base Relational
# Model" (2NF, 3NF), Codd 1974 (Boyce Codd normal form), Fagin 1977 (4NF, multivalued dependencies), Fagin 1979 (5NF,
# join dependencies). Standard textbook definitions as in Silberschatz, Korth and Sudarshan, Database System Concepts.
from cvkit import fx, fxs, ladder, scene, note, deep, table, steps, eq
from sqlkit import SKit, pk, value, grid

K = SKit()

SHEET = """CREATE TABLE sheet (student_id INTEGER, student_name TEXT, course TEXT, title TEXT, teacher TEXT, room TEXT, grade TEXT);
INSERT INTO sheet VALUES
 (1, 'Asha', 'C1', 'Databases', 'Rao', 'R12', 'A'),
 (1, 'Asha', 'C2', 'Networks', 'Iyer', 'R7', 'B'),
 (2, 'Ravi', 'C1', 'Databases', 'Rao', 'R12', 'B'),
 (3, 'Meera', 'C3', 'Security', 'Rao', 'R12', 'A');"""

K.lesson('anomaly', 'Why repeated data hurts', f'''
<h3>The address that stands in eleven places</h3>
<p>You move house. You inform the bank, the insurance company, the doctor, the library, the sports club, the electricity company and four online shops. Three months later a parcel arrives at the old flat. There was one more place that you forgot.</p>
<p>Nothing here was entered wrongly. Each of the eleven places had written down the address correctly at the time. The mistake lies in the fact that there are eleven. A fact that stands in eleven places has to be changed eleven times, and people forget.</p>
<p>Inside a database one can avoid this, because there one decides oneself how often something is written down. The aim of this chapter can be said in one sentence: each fact stands in exactly one place, and everywhere else there is only a reference to it. The way to get there is called normalization. Behind this heavy word there is a kind of tidying up with fixed rules.</p>
{K.sql('sheet', SHEET + """
SELECT * FROM sheet;""", db='', title='The teacher’s enrolment sheet', notes={3: 'Asha’s name is stored in two rows.', 5: 'Rao’s room R12 is stored in three rows.'})}
<p>A teacher keeps this list. It is quite a normal list, as thousands of them exist. For each student and each course there is one row, and in it stands everything one would like to know. That is practical to read.</p>
<p>Now read it with a pencil in your hand and cross out everything that you have already read further up. In the second row the name Asha. In the third row &ldquo;Databases, Rao, R12&rdquo;, the whole description of the course C1. In the fourth row once again Rao and R12. About a fifth of the sheet is repetition, and that with only four rows.</p>
<h3>What the repetition does</h3>
{K.sql('drift', SHEET + """
UPDATE sheet SET room = 'R15' WHERE course = 'C1' AND student_id = 1;
SELECT DISTINCT teacher, room FROM sheet WHERE teacher = 'Rao';""", db='', title='An update anomaly in action', notes={7: 'Someone fixes Rao’s room in only one row.', 8: 'Now the sheet claims Rao sits in two rooms at once.'})}
<p>Rao gets a new room. Somebody corrects it in the row in which they have just noticed it, and the database carries it out. After that the question &ldquo;where is Rao&rdquo; has two answers: R15 and R12. Both stand in the table, both look equally right.</p>
<p>This is worse than a missing value. If there is a gap, one asks. If there is a wrong value next to a right one, half of the people go to the wrong room and wonder.</p>
{table(['Anomaly', 'In the sheet'], [
    ['Update', 'Rao moves room, and every row with Rao must change, or the data contradicts itself'],
    ['Insert', 'A new course with no students yet cannot be recorded, because every row needs a student'],
    ['Delete', 'If Meera drops Security, the only row saying Security exists disappears too']])}
<p>There are three kinds of damage, and they have a common name: anomalies. The first you have just seen. The second is that something cannot be entered. A new course that nobody has signed up for yet has no place, because each row needs a student. The third is the nastiest. Meera leaves the course Security, her row is deleted, and with it disappears the information that this course exists, who teaches it and in which room. Nobody wanted to delete that. It was simply in the same row.</p>
<p>You can recognize a table that is too full by this third question. Delete a row in your mind and ask what would be lost besides. If the answer is &ldquo;nothing else&rdquo;, all is well.</p>
{note('Normalization is about the meaning of the data, not about saving disk space. The space saving is a side effect.', 'tip')}
{K.lab('l-drift', 'e', 'Find the contradiction', 'The <code>sheet</code> table has been edited badly. Show each <code>teacher</code> that appears with more than one room.',
"""SELECT teacher FROM sheet GROUP BY teacher HAVING COUNT(DISTINCT room) > 1;""", db='', setup=SHEET + "\nUPDATE sheet SET room = 'R15' WHERE course = 'C1' AND student_id = 1;", hint='GROUP BY teacher, then HAVING COUNT(DISTINCT room) > 1.', why='A teacher with two different rooms is exactly the drift that normalization prevents.')}
''', kw=['normalization', 'update anomaly', 'insert anomaly', 'delete anomaly', 'redundancy', 'Codd'])
K.talk('anomaly', '''Normalization is the method for splitting tables so that every fact is stored once. Look at the teacher's enrolment sheet. Asha's name is stored
twice, and teacher Rao's room is stored three times. If Rao moves and someone fixes only one row, the sheet now says Rao sits in two rooms at once.
That is an update anomaly. There are two more. A new course with no students cannot be recorded at all, and if the only student of a course leaves,
the course disappears with her row. Normalization fixes all three by giving each kind of fact its own table. Think of a school that keeps one
master list of teachers, instead of writing the staff room on every class register.''')

K.lesson('fd', 'Functional dependencies: what decides what', f'''
<h3>What follows from what</h3>
<p>If you know somebody&rsquo;s tax number, you know their date of birth. There is only one. If you know their date of birth, you do not know their tax number. Many people have a birthday on the same day.</p>
<p>This one sided &ldquo;if you know this, then you know that&rdquo; is the tool with which one tidies up. It is called functional dependency, and one writes it with an arrow. On the left stands what you know. On the right stands what is thereby fixed. The arrow says nothing about why this is so. It only says that there cannot be two different answers.</p>
{table(['Dependency in the sheet', 'Read it as'], [
    ['student_id → student_name', 'a roll number decides the name'],
    ['course → title, teacher', 'a course code decides its title and teacher'],
    ['teacher → room', 'a teacher decides the room'],
    ['(student_id, course) → grade', 'a student and a course together decide the grade']])}
<p>Read the four arrows aloud. The student number decides the name. The course decides the title and the teacher. The teacher decides the room. And for the grade one needs both, the student and the course. If you only know that it is about Asha, you do not know which grade is meant, since she has two. If you only know that it is about C1, you do not know either.</p>
<p>Now comes the thought on which everything else rests. The grade depends on the two together, so on the whole key. The name depends only on a part of the key. The room does not depend on the key at all, but on the teacher, and the teacher is not a key here. Everything that hangs on something other than the whole key is standing in the wrong table. It is as simple as that.</p>
<h3>Asking the data</h3>
{K.sql('fdcheck', SHEET + """
SELECT teacher, COUNT(DISTINCT room) AS rooms
FROM sheet GROUP BY teacher;""", db='', title='Testing teacher → room on the data', notes={7: 'If any teacher had 2 or more rooms, the dependency would not hold in this data.'})}
<p>For each teacher it is counted how many different rooms occur. Both times it is one. So the rule &ldquo;a teacher decides the room&rdquo; holds in these four rows.</p>
{steps('How to spot a dependency', [
    'Ask the business, not only the data: can one teacher ever have two rooms.',
    'Check the data: GROUP BY the left side and count distinct values of the right side.',
    'A count above 1 means the dependency does not hold, or the data is already broken.',
    eq('X → Y holds when COUNT(DISTINCT Y) = 1 for every X')])}
<p>The first step is there for a reason. The data can only show that a rule is broken. They can never prove that it always holds. In these four rows by chance each student name also decides the student number. Tomorrow a second Asha comes into the class, and then this is over.</p>
<p>So one has to ask people. &ldquo;Can a teacher have two rooms?&rdquo; Perhaps the headmistress says: of course, Iyer teaches in the laboratory on Fridays. Then the arrow from teacher to room is wrong, although the query found nothing, and the room belongs to the lesson in the timetable. An arrow is a statement about the world. The table can only confirm or contradict it.</p>
{K.lab('l-fd', 'm', 'Does course decide title', 'Show each <code>course</code> with the number of distinct titles it has, as <code>titles</code>.',
"""SELECT course, COUNT(DISTINCT title) AS titles FROM sheet GROUP BY course;""", db='', setup=SHEET, hint='GROUP BY course and count distinct title.', why='Every course has exactly one title, so course → title holds here.')}
''', kw=['functional dependency', 'determinant', 'candidate key', 'partial dependency', 'transitive dependency'])
K.talk('fd', '''A functional dependency says that once you know one thing, another thing is decided. Knowing a roll number tells you the student's name, and knowing
a teacher tells you their room. We write this with an arrow, roll number arrow name. The key of the enrolment sheet is the pair of student and course,
because together they decide every other column. Problems appear when a column depends on only part of the key, like the name depending on the student
alone, or on a column that is not a key at all, like the room depending on the teacher. You can test a dependency by grouping on the left side and
counting distinct values on the right side. Think of how a pin code decides the post office.''')

K.lesson('forms', '1NF, 2NF, 3NF and BCNF', f'''
<h3>Tidying the hall cupboard in three rounds</h3>
<p>In the hall cupboard there is a box, and in it lies everything. Three rounds are needed until order is restored.</p>
<p>In the first round one takes apart what is stuck together. The bag with &ldquo;various&rdquo; is emptied, each item lies on its own. In the second round one takes out what does not belong to the hall at all, but only came along with something else. In the third round one notices that some things belong to each other and not to the cupboard: the batteries belong to the torch, so they go to where the torch lives.</p>
<p>The three normal forms are these three rounds. Each requires that the one before has been done.</p>
{pk('sqnorm')}
<p>Choose 1NF in the animation, then 2NF, then 3NF, and count the tables each time. At the beginning the telephone numbers of a student stand in one single cell with a comma. This is the bag with &ldquo;various&rdquo;. Then the student data and the course data move out. In the end the room moves to the teacher.</p>
{table(['Form', 'Rule', 'Fix in the sheet'], [
    ['1NF', 'every cell holds one value, no lists or repeating groups', 'phones "98111, 98222" become one row per phone'],
    ['2NF', 'no column depends on only part of the key', 'student_name moves to students, course details to courses'],
    ['3NF', 'no column depends on another non key column', 'room moves to teachers, because teacher → room'],
    ['BCNF', 'every determinant is a candidate key', 'stricter 3NF, rarely different in practice']])}
<p>First normal form: one value in each cell. Why is &ldquo;98111, 98222&rdquo; in one cell so bad? Because no question works any more. Who has the number 98222? A comparison with <code>=</code> finds nothing. Making a number unique is impossible. And with the third number the field is too short. The moment a comma stands in a cell, there is a small table hidden inside it that wants to come out.</p>
<p>Second normal form: nothing that depends only on a part of the key. This one can only be broken if the key consists of several columns. If your table has a simple number as its key, you can skip this round.</p>
<p>Third normal form: nothing that depends on a column which is not a key itself. The room hangs on the teacher, and the teacher hangs on the course. It is a chain, and one cuts it at the second link.</p>
<p>BCNF, named after Boyce and Codd, is the strict version of the third. It says without any exception: on the left side of every arrow stands a key. In most tables that you will design, the two are the same.</p>
<h3>Splitting the list</h3>
{K.sql('split', SHEET + """
CREATE TABLE students AS SELECT DISTINCT student_id, student_name FROM sheet;
CREATE TABLE courses AS SELECT DISTINCT course, title, teacher FROM sheet;
CREATE TABLE teachers AS SELECT DISTINCT teacher, room FROM sheet;
CREATE TABLE enrolments AS SELECT student_id, course, grade FROM sheet;
SELECT * FROM teachers;""", db='', title='Splitting the sheet into 3NF tables', notes={7: 'One row per student.', 9: 'Rao’s room is now stored once.', 10: 'What remains depends on the whole key.'})}
<p>One list becomes four tables. <code>SELECT DISTINCT</code> makes sure that the repetitions disappear. In the output there are two teachers and two rooms, and the room of Rao stands there exactly once. If he moves now, one single row is changed. There is no second place that one could forget.</p>
<p>In the last table, <code>enrolments</code>, the student and course number remain and the grade. This is what is left when one has taken away everything that does not depend on both together.</p>
<h3>Has anything been lost on the way</h3>
{K.sql('rejoin', SHEET + """
CREATE TABLE students AS SELECT DISTINCT student_id, student_name FROM sheet;
CREATE TABLE courses AS SELECT DISTINCT course, title, teacher FROM sheet;
CREATE TABLE teachers AS SELECT DISTINCT teacher, room FROM sheet;
CREATE TABLE enrolments AS SELECT student_id, course, grade FROM sheet;
SELECT COUNT(*) AS rows_back FROM enrolments
JOIN students USING (student_id) JOIN courses USING (course) JOIN teachers USING (teacher);""", db='', title='Lossless: the join gives back every row', notes={11: 'The original sheet had 4 rows, and the join rebuilds all 4.'})}
<p>When splitting, there is one fear, and it is justified. One can also cut a list so badly that afterwards one can no longer put it together. For this reason there is a test: put the pieces together again and compare. Four rows went in, four rows come out. This is called lossless.</p>
<p>If you get more rows than before, you have cut in the wrong place. This sounds strange, since &ldquo;more&rdquo; does not look like a loss. But rows that never existed are a loss of truth. The cut is safe if the column on which you join again is a key in one of the two pieces. The student number is the key of the students. The course is the key of the courses. The teacher is the key of the teachers. So each row finds exactly one partner.</p>
{note('A memory line used by students: every non key column must depend on the key (1NF), the whole key (2NF), and nothing but the key (3NF).', 'tip')}
<p>You can learn this memory line by heart and say it aloud whenever you look at a new table. The key, the whole key, and nothing but the key.</p>
{K.lab('l-split', 'm', 'Pull out the students', 'From <code>sheet</code>, create a table <code>students</code> with one row per <code>student_id</code> and <code>student_name</code>. Then show every row of it.',
"""CREATE TABLE students AS SELECT DISTINCT student_id, student_name FROM sheet;
SELECT * FROM students;""", db='', setup=SHEET, hint='CREATE TABLE students AS SELECT DISTINCT ...', why='DISTINCT keeps one row for Asha even though she appears twice in the sheet.')}
''', kw=['1NF', '2NF', '3NF', 'BCNF', 'normal forms', 'atomic values', 'lossless decomposition'])
K.talk('forms', '''Each normal form removes one kind of bad dependency. First normal form says every cell holds one value, so a list of phone numbers becomes one row
per phone. Second normal form says no column may depend on only part of the key, so the student's name moves to a students table. Third normal form
says no column may depend on another column that is not a key, so the room moves to a teachers table. Boyce Codd normal form is a slightly stricter
third form. In the animation, choose how far to go and watch the sheet split, and at the end a join rebuilds the original rows, so nothing is lost.
A popular memory line says every column depends on the key, the whole key, and nothing but the key.''')

K.lesson('denorm', 'Higher forms and denormalization', f'''
<h3>When one goes too far, and when one goes back</h3>
<p>For most tables you can stop now. Two further rounds exist, and you should have heard of them, because they are asked in examinations and because they do happen now and then.</p>
{table(['Form', 'Problem it removes', 'Example'], [
    ['4NF (Fagin 1977)', 'two independent lists stored in one table', 'a teacher’s subjects and languages in one table make every combination appear'],
    ['5NF (Fagin 1979)', 'a table that can only be rebuilt from three or more pieces', 'supplier, part and project rules that hold only in combination']])}
<p>The fourth form is about two lists that have nothing to do with each other and that somebody has put into one table. A teacher can teach maths and physics, and she speaks Polish and French. If one wants to put this in one table, one needs four rows, every subject with every language, although nobody has claimed that she teaches physics in French. The solution is two small tables. The fifth form is rarer still.</p>
<h3>The copy on purpose</h3>
<p>Now comes the way back. There are situations in which one knows the rule and breaks it all the same.</p>
<p>Your grandmother&rsquo;s telephone number stands in the address book. But it also stands on a slip of paper next to the telephone, in large figures. That is a copy, and if the number changes, one has to think of two places. Still the slip is right, because one needs it each day and because grandmother hardly ever changes her number.</p>
<p>Such a copy on purpose is called denormalization. The two reasons are always the same: it is read very often, and it changes rarely.</p>
{K.sql('denorm', """ALTER TABLE orders ADD COLUMN item_count INTEGER DEFAULT 0;
UPDATE orders SET item_count = (SELECT SUM(qty) FROM order_items WHERE order_id = orders.id);
SELECT id, status, item_count FROM orders LIMIT 4;""", title='A stored total: faster to read, more to maintain', notes={1: 'A copy of information that already lives in order_items.', 2: 'Every later change to order_items must also update this column, often with a trigger.'})}
<p>The number of items of an order can be worked out from the order lines at any time. Here it is written down once more. Order 101 has 7 items. Whoever wants to show a list with thousands of orders no longer needs to add anything up.</p>
<p>But from now on there is a duty. Each time that somebody adds a line to an order, this number has to change as well. If one forgets it in a single place in the program, the table says 7 and the lines say 8. Then you are back with Rao and his two rooms, this time by your own decision.</p>
{table(['Normalize when', 'Denormalize when'], [
    ['data is written and changed often (OLTP apps)', 'data is mostly read, such as reports (OLAP)'],
    ['correctness matters most', 'a measured query is too slow even with good indexes'],
    ['you are not sure yet', 'you can keep copies in step with triggers or batch jobs']])}
{scene('the star schema of a sales warehouse', '<p>A supermarket’s reporting database keeps one big fact table of sales and small dimension tables for date, store and product. The product table repeats the category and brand names in every row, which breaks 3NF on purpose. Reports become simple joins of one fact table to a few dimensions, and nobody updates these rows during the day, so the copies cannot drift.</p>')}
<p>With the warehouse for reports the calculation is a different one. There nobody corrects single rows. Once a night everything comes in fresh from the tidy database. The copies cannot drift apart, because they are all made anew at the same time. For this reason there one may repeat without a bad conscience.</p>
<h3>The order matters</h3>
<p>First tidy up, then measure, then perhaps make a copy. Whoever begins with the copy because &ldquo;it will surely be too slow otherwise&rdquo; pays the duty and does not know whether it was ever necessary. Often an index is enough, and an index is a copy that the database keeps up to date by itself.</p>
<p>If you do decide on a copy, write down two things next to it: which place is the true one, and who keeps the copy up to date. A copy for which nobody is responsible will be wrong one day. The only question is when.</p>
{K.lab('l-count', 'h', 'Store the item count', 'Add a column <code>item_count INTEGER</code> to <code>orders</code>, fill it with the total <code>qty</code> of each order’s lines, and show <code>id</code> and <code>item_count</code> of orders with more than 5 items.',
"""ALTER TABLE orders ADD COLUMN item_count INTEGER;
UPDATE orders SET item_count = (SELECT SUM(qty) FROM order_items WHERE order_id = orders.id);
SELECT id, item_count FROM orders WHERE item_count > 5;""", hint='ALTER TABLE, then UPDATE with a correlated subquery, then SELECT.', why='Orders 101 (7 items) and 104 (12 items) have more than 5.')}
''', kw=['4NF', '5NF', 'multivalued dependency', 'denormalization', 'star schema', 'OLTP', 'OLAP'])
K.talk('denorm', '''Most business databases stop at third normal form. Fourth and fifth normal forms exist for rarer cases, such as two independent lists squeezed
into one table. Denormalization is the opposite move, made on purpose. You store a copy of some data, such as an item count on each order, so that
reading is faster, and you accept the extra work of keeping the copy correct. Do it only after normalizing, and only when a measured query is too
slow even with good indexes. Reporting databases use it a lot, because their data is loaded in batches and rarely edited. Think of a shop that keeps
a running total on the till instead of adding every receipt again.''')

K.lesson('levels', 'From intuition to research', f'''
<h3>Tidying up, from the kitchen drawer to the lecture hall</h3>
{ladder(
    '<p>Store each fact once. If you would have to fix the same thing in two places, split the table.</p>',
    '<p>Find the key and the functional dependencies, then remove partial dependencies (2NF) and transitive dependencies (3NF). Check that a join rebuilds the original rows.</p>',
    '<p>A decomposition is lossless when the common columns form a key of at least one part. Armstrong’s axioms (reflexivity, augmentation, transitivity) derive every dependency that follows from a given set. 3NF can always be reached while keeping all dependencies checkable, BCNF sometimes cannot.</p>',
    '<p>Research looks at discovering dependencies automatically from data (algorithms such as TANE), at normal forms for nested and JSON data, and at schema design for distributed systems, where joins across machines are expensive and some redundancy is often the right trade.</p>')}
{deep('Armstrong’s axioms', '<p>From a set of dependencies you can derive others: reflexivity (if Y is part of X, then X → Y), augmentation (if X → Y, then XZ → YZ) and transitivity (if X → Y and Y → Z, then X → Z). From course → teacher and teacher → room, transitivity gives course → room, the chain that 3NF removes.</p>')}
<h3>A second example: the ferry company in Split</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Katarina works in the office of a small ferry company in Split. She takes over a spreadsheet with 2,300 rows. One row stands for one booking, and in it there are the name of the passenger, their telephone number, the name of the ship, the number of seats on the ship, the name of the captain, the date, the harbour of departure and the price paid.</p>
<p>At first she does not change anything. She writes down arrows. The ship decides the number of seats. The trip, that is ship and date together, decides the captain and the harbour. The passenger decides the telephone number. The booking decides the price.</p>
<p>At the third arrow she stops. Does the passenger decide the telephone number? In the list there are two people called Ivan Marić with different numbers. Are these two people, or one with a new number? The list cannot say. She asks at the ticket counter, and Mate, who has worked there for twenty years, says: father and son. So the name is not suitable as a key, and she gives each passenger a number.</p>
<p>Then she checks the first arrow with a query and finds one ship with 120 and with 112 seats. Here Mate laughs. The ship was rebuilt in winter. This is an important discovery: the arrow holds today, but not for bookings of last year. Katarina notes the number of seats with the ship, and because for old trips the old number counts, she writes it with the trip too. This looks like a copy, but it is not one. &ldquo;Seats of the ship now&rdquo; and &ldquo;seats on this trip&rdquo; are two different facts.</p>
<p>It is the same with the price. The price stands in the price list, and the price paid stands with the booking. If one stored only a reference to the price list, every increase would change the past, and the accounts of last year would no longer add up.</p>
<p>In the end there are five tables: passengers, ships, trips, bookings and harbours. As a check she joins them again and counts 2,300 rows. Then she compares with <code>EXCEPT</code>, as you learned in chapter 3.4, and nothing is left over on either side.</p>
<p>In spring a captain falls ill. In the spreadsheet somebody would have had to change 87 rows. Now it is one, in the table of trips.</p>
<h3>A wrong belief: &ldquo;the more tables, the better&rdquo;</h3>
<p>Some people get into a frenzy of tidying up after this chapter. The postcode decides the town, so there has to be a table for postcodes. First names are repeated, so there has to be a table for first names.</p>
<p>The second is simply wrong. That two people are called Anna is not a repetition of a fact. They are two facts that happen to have the same letters. If one Anna changes her name, the other keeps hers. You can use this as a test at any time: if this value changes here, does it have to change there too. If yes, it is one fact and belongs in one place. If no, they are two.</p>
<p>The first is right according to the rule book and is still often not done. Postcodes change rarely, one always needs them together with the town, and hardly any program would profit from it. It is allowed to leave it, as long as you know that you have done so.</p>
<h3>What you should take with you</h3>
<ul><li>Each fact in one place. Elsewhere there is only a reference to it.</li><li>Too full tables do three kinds of damage: when changing, when entering and when deleting.</li><li>The arrow X → Y means: if you know X, there is only one possible Y. The data can contradict it but never prove it.</li><li>One value per cell, then nothing that hangs on a part of the key, then nothing that hangs on a column which is not a key.</li><li>After cutting, join together again and count. More rows than before is also a mistake.</li><li>A copy on purpose is allowed if you have measured, and if somebody is responsible for it.</li></ul>
<p>Something for today: open any list that you keep yourself, perhaps birthdays, a budget or addresses. Look for a value that stands in several rows. Ask with it the test question from above: if it changes here, does it have to change there too.</p>
''', kw=['Armstrong axioms', 'lossless join', 'dependency preservation', 'closure', 'dependency discovery'])
K.talk('levels', '''Let us climb the ladder. For a beginner, store each fact once, and if you would have to fix something in two places, split the table. At college level,
find the key and the dependencies, remove partial ones for second normal form and transitive ones for third, and check that a join rebuilds the rows.
At masters level, a split is lossless when the shared columns form a key of one part, and Armstrong's axioms derive every dependency that follows
from the ones you know. At research level, algorithms discover dependencies from data automatically. Think of a detective who works out who is related
to whom from a family album.''')

K.quiz('e', 'Normalization mainly aims to', ['Make queries longer', 'Store each fact once', 'Remove all NULLs', 'Add indexes'], 1, 'Once.', 'It removes harmful repetition.')
K.quiz('e', '1NF requires', ['One table only', 'One value per cell', 'No NULLs', 'A surrogate key'], 1, 'Atomic.', 'No lists or repeating groups in a cell.')
K.quiz('e', 'Changing a fact in one row but not its copies is', ['An insert anomaly', 'An update anomaly', 'A delete anomaly', 'A join'], 1, 'Update.', 'The copies now disagree.')
K.quiz('e', 'student_id → student_name means', ['The name decides the id', 'The id decides the name', 'They are equal', 'Both are keys'], 1, 'Left decides right.', 'Knowing the id gives exactly one name.')
K.quiz('m', '2NF removes dependencies on', ['The whole key', 'Part of a composite key', 'NULL', 'Foreign keys'], 1, 'Partial.', 'A partial dependency breaks 2NF.')
K.quiz('m', 'course → teacher → room breaks', ['1NF', '2NF', '3NF only', 'Nothing'], 2, 'Transitive.', 'A non key column deciding another non key column breaks 3NF.')
K.quiz('m', 'A decomposition is lossless when', ['It has fewer rows', 'A join rebuilds exactly the original rows', 'It uses views', 'It has no keys'], 1, 'Nothing lost.', 'No missing and no extra rows after the join.')
K.quiz('m', 'Denormalization is chosen to', ['Fix anomalies', 'Make reading faster', 'Save disk', 'Remove keys'], 1, 'Reads.', 'Copies trade write effort for faster reads.')
K.quiz('m', 'Who introduced 2NF and 3NF?', ['Chen', 'Codd', 'Fagin', 'Gray'], 1, '1971.', 'Codd, in 1971.')
K.quiz('h', 'BCNF requires every determinant to be', ['A foreign key', 'A candidate key', 'NULL', 'Indexed'], 1, 'Determinant.', 'Anything that decides another column must be a candidate key.')
K.quiz('x', 'From A → B and B → C, which axiom gives A → C?', ['Reflexivity', 'Augmentation', 'Transitivity', 'Union'], 2, 'Chain.', 'Transitivity.')

K.calc('e', 'In the sheet, how many times is Rao’s room stored before normalizing?', str(value('', "SELECT count(*) FROM sheet WHERE teacher = 'Rao'", setup=SHEET)), 'Count Rao rows.',
       ['Rao teaches C1 and C3.', 'C1 has 2 enrolments and C3 has 1.', eq('3 copies')], check=value('', "SELECT count(*) FROM sheet WHERE teacher = 'Rao'", setup=SHEET))
K.calc('e', 'And after moving rooms to a teachers table?', '1', 'One row per teacher.',
       ['teachers has one row per teacher.', 'Rao has one row there.', eq('1 copy')], check=value('', "SELECT count(*) FROM (SELECT DISTINCT teacher, room FROM sheet) WHERE teacher = 'Rao'", setup=SHEET))
nst = value('', 'SELECT count(*) FROM (SELECT DISTINCT student_id, student_name FROM sheet)', setup=SHEET)
K.calc('m', 'How many rows does the students table get from the sheet?', str(nst), 'Distinct students.',
       ['The sheet has 4 rows.', 'Asha appears twice.', eq(f'4 − 1 = {nst}')], check=nst)
ncells = 4 * 7
n3 = value('', 'SELECT (SELECT count(*) FROM (SELECT DISTINCT student_id, student_name FROM sheet)) * 2 + (SELECT count(*) FROM (SELECT DISTINCT course, title, teacher FROM sheet)) * 3 + (SELECT count(*) FROM (SELECT DISTINCT teacher, room FROM sheet)) * 2 + (SELECT count(*) FROM sheet) * 3', setup=SHEET)
K.calc('m', 'The sheet has 4 rows of 7 columns. How many cells do the four 3NF tables hold in total?', str(n3), 'Rows × columns for each table.',
       ['students 3 × 2 = 6, courses 3 × 3 = 9.', 'teachers 2 × 2 = 4, enrolments 4 × 3 = 12.', eq(f'6 + 9 + 4 + 12 = {n3}, compared with {ncells}')], check=n3)
K.calc('m', 'A composite key (student_id, course) has 3 students and 3 courses. At most how many enrolment rows can exist?', '9', 'Every pair once.',
       ['Each pair is unique.', 'Pairs = students × courses.', eq('3 × 3 = 9')], check=9)
K.calc('m', 'A teacher teaches 3 subjects and speaks 2 languages, stored in one table (teacher, subject, language). How many rows must it hold to avoid false gaps?', '6', 'Every combination, the 4NF problem.',
       ['The two lists are independent.', 'Each subject is paired with each language.', eq('3 × 2 = 6 rows, against 3 + 2 = 5 in two separate tables')], check=6)
ic = value('shop', 'SELECT SUM(qty) FROM order_items WHERE order_id = 104')
K.calc('h', 'What is the stored item_count of order 104?', str(ic), 'Sum of its quantities.',
       ['Order 104 has lines with qty 2 and 10.', 'item_count is their sum.', eq(f'2 + 10 = {ic}')], check=ic)
K.calc('h', 'After the 3NF split, how many rows does the rebuilding join return?', str(value('', 'SELECT count(*) FROM sheet', setup=SHEET)), 'Lossless.',
       ['Each enrolment matches one student, one course and one teacher.', 'There are 4 enrolments.', eq('4 rows, the same as the sheet')], check=value('', 'SELECT count(*) FROM sheet', setup=SHEET))

K.must('Anomalies', 'Repeated facts cause update, insert and delete anomalies. Normalization stores each fact once.')
K.must('Dependencies', 'X → Y means X decides Y. The key decides every column.')
K.must('1NF, 2NF, 3NF', 'One value per cell, no dependency on part of the key, no dependency on a non key column.')
K.must('Lossless', 'A good split can be joined back into exactly the original rows.')
K.must('Denormalize on purpose', 'Store copies only for measured read speed, and keep them in step.')

T = K.topic(
    slug='sql-normalization', topic='sql-normalization', step=(5, 'Designing databases', 'sql-design', 'Normalize tables and design a schema from real requirements.', 'Intermediate'),
    title='Normalization: storing each fact once', short='Normalization', badge='5.1', minutes=40, added='2026-11-23',
    lead='Find the anomalies in a messy table, read functional dependencies, split tables through 1NF, 2NF, 3NF and BCNF, and know when to denormalize on purpose.',
    desc='Update, insert and delete anomalies, functional dependencies, keys, 1NF, 2NF, 3NF, BCNF, 4NF and 5NF, lossless decomposition, denormalization, star schema, Armstrong axioms.',
    summary='Anomalies, functional dependencies, normal forms and denormalization.',
    keywords=['normalization', '1NF', '2NF', '3NF', 'BCNF', 'functional dependency', 'denormalization'],
    recap='<p>Each fact lives in one place: 1NF for atomic cells, 2NF for the whole key, 3NF for nothing but the key, and denormalize only on purpose.</p>')
