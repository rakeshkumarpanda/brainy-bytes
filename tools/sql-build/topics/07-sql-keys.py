# Chapter 3.1: keys and relationships: primary, candidate, natural and surrogate keys, composite keys, foreign keys,
# one to one, one to many and many to many with a junction table, ER diagrams and crow's foot notation.
# Sources: sqlite.org foreignkeys.html (off by default, PRAGMA foreign_keys, actions), lang_createtable.html
# (INTEGER PRIMARY KEY is the rowid alias), Codd 1970 (primary and foreign keys), Chen 1976 (entity relationship model).
from cvkit import fx, fxs, ladder, scene, note, deep, table, steps, eq
from sqlkit import SKit, pk, value, grid

K = SKit()

K.lesson('why', 'Why one table is not enough', f'''
<h3>The address written on forty envelopes</h3>
<p>Before Christmas grandmother writes forty envelopes. On each stands the address of the person, written by hand, and in her address book as well. In January her sister moves house. Now the address stands in the address book, on last year&rsquo;s list for presents, on the calendar by the telephone, on a slip in the handbag. Grandmother corrects two of them. In March the birthday parcel goes to the old flat.</p>
<p>The mistake was not carelessness. The mistake was that the same fact was written down in four places. As soon as something stands in two places, there comes a day on which the two contradict each other. And then nobody can say which one is right.</p>
{table(['Problem', 'What goes wrong in one big table'], [
    ['Repeated data', 'Asha’s city and email are stored again in every order she makes'],
    ['Update problem', 'Change the email in one row but not the others, and the data disagrees with itself'],
    ['Insert problem', 'A new customer who has not ordered yet has nowhere to live'],
    ['Delete problem', 'Delete a customer’s only order and you lose the customer too']])}
<p>The table shows what this looks like in a shop that writes everything into one single large list. Go through the rows with your own imagination. For the insert problem: a new customer registers and wants to order later. Where to put her, if every row is an order? For the delete problem: somebody deletes the only order of a customer, and with it the last trace of her address disappears.</p>
<h3>One place for each fact</h3>
<p>The remedy sounds simple. Each kind of thing gets a table of its own. The address stands once, with the customer. The order does not write down the address. It only writes down who ordered: number 1. Whoever wants to know the address looks it up under number 1.</p>
<p>It is like in a library. In the catalogue it does not say in every entry who the author was, when they were born and where they lived. There is a card for the author, and the books refer to it.</p>
{pk('sqlink')}
<p>Choose an order and follow the arrow. Order 103 says 1, and in the table of customers row 1 lights up: Asha. Then choose 110. The same row lights up again. Three orders point to the same Asha. If she moves house, one changes one single cell, and all three are right.</p>
{note('A relational database is a set of small, focused tables plus the keys that connect them. Joins put the pieces back together when you ask a question.', 'tip')}
<h3>Is that not a nuisance</h3>
<p>At first one has the feeling of having torn something apart that belongs together. For a report one now needs two tables instead of one. That is true. In return, putting together is easy for a database, and the next chapter is about nothing else. Taking apart contradictory data again, on the other hand, is something nobody can do. One would have to ring up every single customer.</p>
<h3>A test with three questions</h3>
<p>You have a table in front of you and want to know whether it holds one thing or several. There are three questions with which one can find this out in a minute.</p>
<p>What does one row stand for? Answer in one sentence without the word &ldquo;and&rdquo;. &ldquo;One row is one customer&rdquo; is good. &ldquo;One row is a customer and their last order&rdquo; is two things.</p>
<p>What would I have to change if this one fact changed? If somebody moves house and you have to touch forty rows, the address does not belong here.</p>
<p>What would be lost if I deleted this row? If with the last order of a customer their telephone number disappears as well, the two were chained together although they have nothing to do with each other.</p>
<p>In chapter 5.1 these three questions turn into a proper method with names and rules. But the names are not what is important. Whoever has asked the three questions often enough sees with half an eye where a table is too full, just as you see that a suitcase will not close before you have tried.</p>
''', kw=['redundancy', 'update anomaly', 'insert anomaly', 'delete anomaly', 'separate tables', 'link with keys'])
K.talk('why', '''Picture one giant table with every order, and the customer details typed again in each row. Asha orders three times, so her email
appears three times. If she changes it, someone must fix all three rows, and if one is missed, the database disagrees with itself. A
new customer with no orders has nowhere to live, and deleting someone's only order deletes the customer too. The cure is to give each
kind of thing its own table, customers, products and orders, and connect them with keys, so each fact lives in exactly one place. In
the animation, an order stores only a customer number, and following it leads to one customer. Think of a school register and a fee book that share roll numbers.''')

K.lesson('keys', 'Primary keys, natural and surrogate', f'''
<h3>The number on the runner&rsquo;s chest</h3>
<p>At a marathon there are three people with the name Anna Schmidt. At the finish somebody notes: &ldquo;Schmidt, 3 hours 51.&rdquo; Which one? This is why each runner wears a number on their chest. Numbers are given out once, nobody has two, and nobody runs without one.</p>
<p>A primary key is this number. It makes three promises: it is unique, it is never missing, and it does not change.</p>
{table(['Kind of key', 'Meaning', 'Example'], [
    ['Candidate key', 'any column set that could be the primary key', 'customers.id, also customers.email if every customer had one'],
    ['Primary key', 'the candidate chosen to identify rows', 'customers.id'],
    ['Natural key', 'a real world value', 'Aadhaar number, ISBN, vehicle number plate'],
    ['Surrogate key', 'a made up number with no outside meaning', 'id 1, 2, 3 assigned by the database'],
    ['Composite key', 'two or more columns together', 'order_items (order_id, product_id)'],
    ['Alternate key', 'a candidate key not chosen, usually given a UNIQUE rule', 'customers.email UNIQUE']])}
<h3>Natural or invented</h3>
<p>Some things already have a number from the world outside. A book has its ISBN, a car its number plate. This is called a natural key, and it is tempting, because it is already there. Experience makes one cautious. A number plate changes when somebody moves house. Old books have no ISBN at all. An identity card number should not lie around in twenty tables, for reasons of data protection.</p>
<p>Most people therefore take an invented one, a number without any meaning. It cannot become wrong, because it says nothing. If something from outside is unique as well, one adds <code>UNIQUE</code> to it. Then the database pays attention to it, without everything else hanging on it.</p>
<h3>A key made of two parts</h3>
<p>In a cinema &ldquo;seat 7&rdquo; is not sufficient. There are many seats with a 7. &ldquo;Row F&rdquo; is not sufficient either. Only both together find exactly one seat. A key of this kind, consisting of several columns, is called a composite key.</p>
{K.sql('pk', """SELECT order_id, product_id, qty
FROM order_items
WHERE order_id = 101;""", title='A composite primary key', notes={1: 'Neither order_id nor product_id is unique alone. The pair is: one line per product in each order.'})}
<p>Order 101 appears twice, because Asha ordered two different things. Product 1 also appears in several orders. But the pair 101 and 1 exists only once. If somebody tried to enter the pencil box a second time in the same order, the database would refuse. Instead one increases the quantity. A sensible rule from everyday life has thus been cast into the structure.</p>
{note('In SQLite, a column declared exactly INTEGER PRIMARY KEY becomes the rowid, the table’s hidden row number. Insert NULL into it and SQLite picks the next number for you. In PostgreSQL use GENERATED ALWAYS AS IDENTITY, in MySQL AUTO_INCREMENT, in SQL Server IDENTITY(1,1).', 'exam')}
{scene('why banks do not key on your name', '<p>A bank has thousands of customers called Rahul Sharma. Even phone numbers change and get reused. So the bank gives each customer a customer id that never changes, a surrogate key, and stores the PAN or phone number as ordinary columns with UNIQUE rules where needed.</p>')}
<h3>Never tell a story with the number</h3>
<p>Some companies build information into the number: <code>2025-MUC-0043</code>, that is, the year, the branch, a running number. That looks practical. Then the branch moves from Munich to Augsburg, or there are more than 9,999 in one year. Now all the numbers are lying. A key should be like a cloakroom ticket. It says nothing about the coat. It only leads to it.</p>
{K.lab('l-pk', 'e', 'One line of an order', 'Show the <code>qty</code> for the line of order 104 that is for product 2.', 'SELECT qty FROM order_items WHERE order_id = 104 AND product_id = 2;', hint='Both key columns are needed to pick one row.', why='The composite key (order_id, product_id) identifies exactly one line.')}
<h3>What makes a bad key</h3>
<p>The best way to understand good keys is to look at bad ones. Each of these has really been used.</p>
<p>The name. There are two people called Lars Nielsen, and somebody marries. The telephone number. It is passed on to a new owner after half a year, and then two people are mixed up. The email address. It changes with the job. The number plate. It changes when moving to another district. The position in the list. If the third is deleted, the fourth is suddenly the third.</p>
<p>What do they have in common? They all mean something, and what means something can change. A key has to be three things: unique, never missing and never changing. The third is the one that people forget.</p>
<p>There are natural keys that hold. The number of a book, the ISBN, was invented for precisely this purpose. The code of a country with two letters as well. With those you can work. But as soon as you have the slightest doubt, take an invented number, and put the natural one next to it with a <code>UNIQUE</code>. This costs one column. Changing a key on which twelve tables hang costs a weekend.</p>
''', kw=['primary key', 'candidate key', 'natural key', 'surrogate key', 'composite key', 'alternate key', 'rowid', 'IDENTITY', 'AUTO_INCREMENT'])
K.talk('keys', '''A primary key is the column, or group of columns, that picks out exactly one row. It must be unique and must never be NULL, and a table
has only one. Any column that could do the job is a candidate key. A natural key comes from the real world, like an ISBN. A surrogate key is a
plain number the database makes up, like id one, two, three, and most designers prefer it because real world values change. A composite key uses
two columns together, like order id and product id in the order items table. In SQLite, a column declared exactly INTEGER PRIMARY KEY becomes the
hidden row number. Think of a roll number that stays the same even if a student changes their name.''')

K.lesson('fk', 'Foreign keys keep links honest', f'''
<h3>The label without a suitcase</h3>
<p>At the airport a label is hanging on a trolley: &ldquo;belongs to suitcase 4711&rdquo;. There is no suitcase 4711. Somebody entered it wrongly, or it has long since been thrown away. A label that points into nothing is worse than none at all, because one goes looking.</p>
<p>A foreign key is a column that points to the primary key of another table. <code>orders.customer_id</code> points to <code>customers.id</code>. And the database watches over the arrows. It does not allow one that points into nothing.</p>
{K.sql('fkfail', """-- Customer 99 does not exist
INSERT INTO orders (id, customer_id, order_date, status)
VALUES (200, 99, '2025-07-10', 'pending');""", title='The database refuses an orphan', err=True, notes={3: 'customer_id 99 has no parent row, so the FOREIGN KEY rule stops the insert.'})}
<p>Customer 99 does not exist, so there cannot be an order from them. The message is short: <code>FOREIGN KEY constraint failed</code>. For a beginner it is annoying. For the shop it is a blessing, because otherwise the order would lie around, and nobody would know whom to send the parcel to.</p>
<p>Now the other direction. The arrow exists, and somebody wants to take away what it points to.</p>
{K.sql('fkdel', """-- Asha (id 1) still has orders
DELETE FROM customers WHERE id = 1;""", title='You cannot delete a parent with children', err=True, notes={2: 'The default action is NO ACTION: the delete fails while orders still point at Asha.'})}
<p>Asha still has three orders. If one deleted her, three arrows would hang in the air. So the database refuses. It behaves like a good librarian who says: &ldquo;I cannot delete this person. They still have three books at home.&rdquo;</p>
<h3>What is to happen with the children</h3>
{table(['ON DELETE action', 'When the parent row is deleted'], [
    ['NO ACTION (default)', 'the delete fails if children exist (checked at the end of the statement)'],
    ['RESTRICT', 'the delete fails at once if children exist'],
    ['CASCADE', 'the children are deleted too'],
    ['SET NULL', 'the children’s foreign key becomes NULL'],
    ['SET DEFAULT', 'the children’s foreign key gets its default value']])}
<p>These are not technical settings but questions about the real world, and one should discuss them with somebody who knows the business.</p>
<ul><li>If a shopping basket is deleted, its contents may go too. <code>CASCADE</code> is right.</li><li>If a teacher leaves, the course remains, only without a teacher for the time being. <code>SET NULL</code> is right.</li><li>If a customer wants to be deleted who has invoices from this year, the law says that the invoices have to be kept. Then neither of the two is right, and one makes the name unrecognisable but leaves the row.</li></ul>
<p><code>CASCADE</code> in particular is a sharp knife. One deletes a single row, and a thousand others in five tables go with it. Only use it where the children really make no sense without the parent.</p>
{note('SQLite has foreign keys switched off by default for backwards compatibility. Each connection must run PRAGMA foreign_keys = ON. Every SQL block and the playground on these pages do that for you. PostgreSQL, SQL Server and MySQL (InnoDB) always enforce them.', 'warn')}
{K.lab('l-fk', 'm', 'Orders that point at real customers', 'Count the orders whose <code>customer_id</code> matches a customer living in Delhi. Return one column named <code>n</code>.', "SELECT COUNT(*) AS n FROM orders WHERE customer_id IN (SELECT id FROM customers WHERE city = 'Delhi');", hint='Find Delhi customer ids first, then count orders with those ids.', why='The foreign key customer_id is what lets us connect an order to a city.')}
<h3>Is a reference the same as a join</h3>
<p>These two are often mixed up. The reference, that is, the foreign key, is a rule about writing. It says: nobody may enter an order for a customer who does not exist. The join is a question when reading. It says: put the order next to its customer.</p>
<p>You can join without a foreign key. The database does not ask whether there is a rule. And you can have a foreign key and never join. But where one of them is, the other one is usually nearby, because the same connection is meant.</p>
<p>What happens if one leaves out the rule? At first nothing. The joins work. After a year there are 340 orders that point to customers who no longer exist. With an ordinary join they silently disappear from each evaluation. The takings are too low, and no one knows why. The rule would have refused the first of these 340 rows, with a clear message on the day on which it happened.</p>
<p>In SQLite by the way you have to switch this check on yourself, with <code>PRAGMA foreign_keys = ON</code>, for each connection. On this site that has been done for you. In your own program forgetting this one line is one of the most frequent mistakes of all.</p>
''', kw=['foreign key', 'parent', 'child', 'referential integrity', 'ON DELETE', 'CASCADE', 'SET NULL', 'RESTRICT', 'PRAGMA foreign_keys'])
K.talk('fk', '''A foreign key is a promise that a value in one table matches a real row in another. Every order's customer id must be the id of an existing
customer. The database checks this promise on every change. Try the first block, inserting an order for customer ninety nine fails, because that
customer does not exist. Try the second, deleting Asha fails, because her orders still point at her. You choose what happens on delete: refuse,
cascade the delete to the children, or set their link to NULL. One SQLite detail, foreign keys are off by default, and every connection must
switch them on with a pragma, which these pages already do. Think of a library that will not lend a book to a card number nobody owns.''')

K.lesson('rel', 'One to one, one to many, many to many', f'''
<h3>Three shapes of relationship</h3>
<p>In every town there are the same three patterns.</p>
<p>One to many. A mother has several children. Each child has one birth mother. The note about who belongs to whom is worn by the child, because it only needs one. In a table: the foreign key stands on the side of the many.</p>
<p>Many to many. A pupil attends several courses. In each course there are several pupils. Neither of the two could carry the note, because neither knows how many it will become. For this one needs a third thing, a list of participants. One line on it means: this pupil, this course.</p>
<p>One to one. A person and their passport. Rare, and one usually asks oneself whether it should not simply be a single table.</p>
{table(['Shape', 'Real life', 'How to build it'], [
    ['One to many', 'one customer, many orders', 'foreign key on the many side: orders.customer_id'],
    ['Many to many', 'an order has many products, a product is in many orders', 'a junction table with two foreign keys: order_items(order_id, product_id)'],
    ['One to one', 'one person, one passport', 'foreign key that is also UNIQUE, or share the same primary key']])}
{K.sql('m2m', """SELECT order_id, product_id, qty
FROM order_items
WHERE product_id = 2;""", title='Many to many through a junction table', notes={3: 'Notebook (product 2) appears in several orders, and each of those orders has other products too.'})}
<p>The list of participants is called <code>order_items</code> in our shop. Each line says: this order, this product, this many. Here you can see why the third table is no crutch. It has a fact of its own, the quantity. It belongs neither to the notebook nor to the order. It belongs to the fact that the two have met. With pupils and courses it would be the mark.</p>
<h3>Reading a drawing</h3>
<p>Before somebody builds a house, there is a drawing. For tables there is one as well, the ER diagram. Peter Chen invented it in 1976. Boxes are kinds of things, lines are relationships. At the ends of the lines there are small signs which say how many.</p>
{table(['Line end', 'Means'], [['|| (two bars)', 'exactly one'], ['o| (circle, bar)', 'zero or one'], ['|< (bar, crow’s foot)', 'one or many'], ['o< (circle, crow’s foot)', 'zero or many']])}
<p>The crow&rsquo;s foot with its three toes means &ldquo;many&rdquo;. It looks like a rake with which one gathers up several things. The bar is a one, the circle a zero. Always read a line in both directions and form two sentences.</p>
{steps('The shop as an ER diagram', [
    'customers (|| to o&lt;) orders: a customer has zero or many orders, each order belongs to exactly one customer.',
    'orders (|| to |&lt;) order_items: an order has one or many lines.',
    'products (|| to o&lt;) order_items: a product appears in zero or many lines.',
    eq('orders and products are many to many, through order_items')])}
<h3>How to find the shape</h3>
<p>Ask two questions aloud, once from each side. &ldquo;Can one customer have several orders?&rdquo; Yes. &ldquo;Can one order have several customers?&rdquo; No. One yes and one no: one to many, and the key goes to the side of the many. If you get two yeses, you need a third table. With two noes it is one to one.</p>
<p>These two questions take ten seconds. They prevent the most frequent mistake of all, namely a column with the name <code>product1</code>, next to it <code>product2</code> and <code>product3</code>. As soon as somebody buys a fourth thing, everything has to be rebuilt.</p>
{K.lab('l-m2m', 'm', 'Which orders bought a notebook', 'Show the <code>order_id</code> of every order that contains product 2 (Notebook), smallest id first.', 'SELECT order_id FROM order_items WHERE product_id = 2 ORDER BY order_id;', hint='The junction table holds the pairs.', why='Each row of order_items is one product in one order.', ordered=True)}
<h3>Reading a schema that somebody else drew</h3>
<p>One day you will open a database with 80 tables, and nobody has time to explain them. There is a good way in, and it goes by the keys.</p>
<p>First look for the tables to which many others point. In our shop that would be the products and the customers. These are the main characters. With 80 tables there are usually five or six of them. Then look for the tables that consist mainly of references. These are the links, such as the order lines. Then come those with a date and a status, these are the events: orders, payments, visits.</p>
<p>If you have these three kinds, you can tell the story: &ldquo;Customers place orders, orders consist of products.&rdquo; Everything else is decoration, such as lists of countries, settings and logs. You need them only when a question leads you there.</p>
<p>Draw this on a sheet of paper, five boxes and the lines between them. Show it to somebody who has been there for a long time. They will say &ldquo;nearly, but that is different here&rdquo;. In this one sentence there is more than in the whole documentation.</p>
''', kw=['one to many', 'many to many', 'one to one', 'junction table', 'bridge table', 'ER diagram', 'crow’s foot', 'Chen 1976', 'cardinality'])
K.talk('rel', '''Tables relate in three shapes. One to many is the most common, one customer has many orders, and the foreign key goes on the many side.
Many to many, like orders and products, needs a junction table in the middle that holds pairs, here order items with an order id and a product
id. One to one, like a person and a passport, uses a foreign key that is also unique. Designers draw all this as an entity relationship
diagram, an idea Peter Chen introduced in 1976. In crow's foot notation, a three pronged foot means many and a bar means one. Think of a school
where one class has many students, and students and clubs meet through a club membership list.''')

K.lesson('levels', 'From intuition to research', f'''
<h3>From the name tag to referential integrity</h3>
{ladder(
    '<p>Each table is one kind of thing. Keys are the name tags and the arrows that point from one table to another.</p>',
    '<p>Referential integrity means every foreign key value matches a parent key or is NULL. Actions such as CASCADE decide what happens to children when a parent changes.</p>',
    '<p>Foreign keys can be deferred: DEFERRABLE INITIALLY DEFERRED checks them at COMMIT instead of after each statement, which lets you insert two rows that point at each other inside one transaction. Child key columns should be indexed, or every parent delete scans the whole child table.</p>',
    '<p>Distributed and sharded databases often drop foreign key enforcement across machines because checking a parent on another server is slow. They move the check into application code or background jobs, trading safety for speed.</p>')}
{deep('UUIDs as keys', '<p>Some systems use UUIDs (128 bit random identifiers) instead of 1, 2, 3, so that many servers can create ids without talking to each other. The cost is bigger keys and indexes. Time ordered UUIDs (version 7, RFC 9562, 2024) keep new ids near each other in the index.</p>')}
<h3>A second example: the climbing club of Arco</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Arco on Lake Garda there is a climbing club with 260 members. Everything is in one single table: member, telephone number, course, trainer, telephone number of the trainer, equipment borrowed. Whoever attends two courses is in there twice.</p>
<p>In April the trainer Silvano gets a new telephone number. Chiara, who looks after the table, corrects it. In May twelve people stand in front of a locked hall, because the message about the cancellation had gone to the old number. He was in there 47 times. She had found 35 of them.</p>
<p>Chiara sits down with a pencil. Which things are there? Members. Courses. Trainers. Ropes and harnesses. Then the two questions. Can a member have several courses? Yes. A course several members? Yes. So a list of participants. Can a trainer have several courses? Yes. A course several trainers? &ldquo;No,&rdquo; she says. &ldquo;Yes,&rdquo; says Silvano. &ldquo;In summer, on the rock, there are always two of us.&rdquo; She rubs it out and draws a second list.</p>
<p>It becomes six small tables instead of one large one. When transferring she switches on the foreign keys, and at once there are messages. Nine people attend a course with the number 14. There is no course 14. It had been deleted two years ago, and since then nine people had been paying for something that did not exist. Two of them had wondered about it.</p>
<p>She asks what is to happen if a member leaves. Their equipment loans must not simply disappear, otherwise nobody knows any more where the rope is. So <code>RESTRICT</code>: first the rope, then the goodbye. When the first one wants to leave in autumn, the program says no. He laughs and brings back a harness that he had forgotten in the car.</p>
<p>Since then Silvano&rsquo;s number stands in one place. He has changed it once more, and nobody noticed.</p>
<h3>A wrong belief: the program will make sure of that</h3>
<p>&ldquo;We do not need foreign keys, our app checks it.&rdquo; At first that is right. Then a second app is added. Then somebody writes a script that quickly corrects a hundred rows in the night. Then somebody types something in directly by hand. None of the three knows the checks in the first app.</p>
<p>Everything goes past the database. It is the only place where a rule is valid for everybody. The app may check as well, so that people get a friendly message. But the last door should have a lock.</p>
<h3>What you should take with you</h3>
<ul><li>Each fact stands in one place. Everything else points to it.</li><li>A primary key is unique, never missing and never changes.</li><li>An invented number is usually better than one from the real world.</li><li>A foreign key is an arrow, and the database watches that it does not point into nothing.</li><li>One to many: the key goes to the many. Many to many: a third table.</li><li>With <code>ON DELETE</code> think of the real world and not of convenience.</li><li>Two questions, one from each side, and you know the shape.</li></ul>
<p>Something for today: draw the tables for something from your own life, a recipe book, a football league or your record collection. Write next to each line the two sentences that belong to it.</p>
''', kw=['referential integrity', 'deferred constraint', 'index foreign keys', 'UUID', 'sharding'])
K.talk('levels', '''Up the ladder. For a child, tables are boxes of one kind of thing, and keys are name tags and arrows. At college level, referential integrity
means every foreign key points at a real parent or is NULL, and actions like cascade decide what happens to children. At masters level, a foreign
key can be deferred, so it is checked only at commit, and you should index the child column so deleting a parent stays fast. At research level,
huge databases spread over many servers sometimes skip foreign key checks across machines, because asking another server is slow. Think of a postal
address, it only works if the house really exists at the end of it.''')

K.quiz('e', 'A primary key must be', ['Unique and not NULL', 'A number', 'The first column', 'Text'], 0, 'Names one row.', 'Uniqueness and no NULLs.')
K.quiz('e', 'orders.customer_id is a', ['Primary key', 'Foreign key', 'Index', 'View'], 1, 'Points elsewhere.', 'It references customers.id.')
K.quiz('e', 'Which relationship needs a junction table?', ['One to one', 'One to many', 'Many to many', 'None'], 2, 'Pairs.', 'Many to many is split into two one to many links.')
K.quiz('e', 'A surrogate key is', ['A real world code', 'A made up id with no outside meaning', 'A foreign key', 'A NULL key'], 1, 'Invented.', 'For example an auto increment id.')
K.quiz('m', 'In one to many, where does the foreign key go?', ['The one side', 'The many side', 'Both', 'A new table'], 1, 'Each order names its customer.', 'The many side stores the parent id.')
K.quiz('m', 'ON DELETE CASCADE means', ['Deleting a parent fails', 'Deleting a parent deletes its children', 'Children get NULL', 'Nothing'], 1, 'Waterfall.', 'Child rows are removed with the parent.')
K.quiz('m', 'SQLite enforces foreign keys', ['Always', 'Only after PRAGMA foreign_keys = ON', 'Never', 'Only for INTEGER keys'], 1, 'Off by default.', 'It is a per connection setting.')
K.quiz('m', 'order_items has primary key (order_id, product_id). This is a', ['Surrogate key', 'Composite key', 'Foreign key only', 'Candidate key that is NULL'], 1, 'Two columns.', 'A key made of two columns.')
K.quiz('h', 'Which anomaly: a new customer cannot be stored until they order?', ['Update', 'Insert', 'Delete', 'None'], 1, 'Nowhere to live.', 'Insert anomaly.')
K.quiz('h', 'A crow’s foot at the end of a line means', ['One', 'Many', 'Zero', 'Optional'], 1, 'Three prongs.', 'It marks the many side.')
K.quiz('x', 'Why index a foreign key column?', ['It is required', 'Parent deletes and joins would scan the child table', 'To make it unique', 'To allow NULL'], 1, 'Lookups by parent id.', 'Checking children of a parent needs a fast lookup.')

K.calc('e', 'How many orders has Asha (customer 1) placed?', str(value('shop', 'SELECT count(*) FROM orders WHERE customer_id = 1')), 'Count rows with customer_id 1.',
       ['Look at orders.customer_id.', 'Orders 101, 103 and 110 have customer_id 1.', eq('3 orders')], check=value('shop', 'SELECT count(*) FROM orders WHERE customer_id = 1'))
K.calc('e', 'How many lines (rows) does order 104 have in order_items?', str(value('shop', 'SELECT count(*) FROM order_items WHERE order_id = 104')), 'Rows with order_id 104.',
       ['Order 104 bought product 6 and product 2.', 'Each product is one line.', eq('2 lines')], check=value('shop', 'SELECT count(*) FROM order_items WHERE order_id = 104'))
K.calc('m', 'In how many different orders does the Notebook (product 2) appear?', str(value('shop', 'SELECT count(*) FROM order_items WHERE product_id = 2')), 'Junction rows for product 2.',
       ['Find product_id 2 in order_items.', 'Orders 101, 104 and 109.', eq('3 orders')], check=value('shop', 'SELECT count(*) FROM order_items WHERE product_id = 2'))
K.calc('m', 'How many customers have never placed an order?', str(value('shop', 'SELECT count(*) FROM customers WHERE id NOT IN (SELECT customer_id FROM orders)')), 'Customers missing from orders.customer_id.',
       ['Customers who ordered: 1, 2, 3, 5, 7.', 'All customers: 1 to 8.', eq('4, 6 and 8 never ordered: 3')], check=value('shop', 'SELECT count(*) FROM customers WHERE id NOT IN (SELECT customer_id FROM orders)'))
K.calc('m', 'How many products have never been ordered?', str(value('shop', 'SELECT count(*) FROM products WHERE id NOT IN (SELECT product_id FROM order_items)')), 'Products missing from order_items.',
       ['Products in order_items: 1, 2, 3, 5, 6, 7, 8, 10.', 'Missing: 4 (Lunch box) and 9 (Desk lamp).', eq('2 products')], check=value('shop', 'SELECT count(*) FROM products WHERE id NOT IN (SELECT product_id FROM order_items)'))
K.calc('h', 'A one big table design repeats the customer city on every order row. With 10 orders, how many city values are stored? (Count the NULL as stored.)', '10', 'One per order row.',
       ['Each order row carries its customer’s city.', 'There are 10 orders.', eq('10 values instead of 8 in a customers table')], check=10)
K.calc('h', 'How many customers does a many to many junction need to link 3 students to 4 clubs if every student joins every club? Answer the number of junction rows.', '12', 'Every pair.',
       ['Each pair is one row.', '3 students × 4 clubs.', eq('12 rows')], check=12)
K.calc('h', 'If Asha (id 1) were deleted with ON DELETE CASCADE on orders, how many orders would also go?', str(value('shop', 'SELECT count(*) FROM orders WHERE customer_id = 1')), 'Her children.',
       ['CASCADE deletes every child row.', 'Asha has 3 orders.', eq('3 orders (and their order_items would need their own rule)')], check=value('shop', 'SELECT count(*) FROM orders WHERE customer_id = 1'))

K.must('Why many tables', 'One big table repeats data and causes update, insert and delete anomalies. Store each fact once and link with keys.')
K.must('Primary key', 'Unique, never NULL, one per table. Surrogate (made up id) or natural (real world). Composite keys use several columns.')
K.must('Foreign key', 'Must match a parent key or be NULL. Actions: NO ACTION, RESTRICT, CASCADE, SET NULL, SET DEFAULT. SQLite needs PRAGMA foreign_keys = ON.')
K.must('Relationship shapes', 'One to many: FK on the many side. Many to many: junction table. One to one: FK plus UNIQUE.')
K.must('ER diagrams', 'Boxes for tables, lines for relationships. Crow’s foot means many, bar means one, circle means zero allowed.')

T = K.topic(
    slug='sql-keys', topic='sql-keys', step=(3, 'Many tables', 'sql-many', 'Keys and relationships, every kind of join, subqueries and set operations.', 'Intermediate'),
    title='Keys and relationships between tables', short='Keys and relations', badge='3.1', minutes=40, added='2026-11-23',
    lead='See why one big table goes wrong, choose good primary keys, let foreign keys guard every link, and recognise one to one, one to many and many to many in an ER diagram.',
    desc='Anomalies of one big table, candidate, primary, natural, surrogate and composite keys, foreign keys and ON DELETE actions, PRAGMA foreign_keys, relationship shapes, junction tables, ER diagrams and crow’s foot notation.',
    summary='Why tables are split, primary and foreign keys, delete actions, and one to many and many to many relationships.',
    keywords=['primary key', 'foreign key', 'surrogate key', 'composite key', 'one to many', 'many to many', 'ER diagram', 'CASCADE'],
    recap='<p>Each fact lives in one table, a primary key names each row, a foreign key points at a parent, and junction tables carry many to many links.</p>')
