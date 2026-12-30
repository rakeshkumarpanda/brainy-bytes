# Chapter 7.1: indexes: full scans, B-trees and B+trees, CREATE INDEX, unique, composite (leftmost prefix), covering,
# partial and expression indexes, what stops an index being used, the cost of indexes on writes, clustered tables, other
# index types (hash, GIN, GiST, BRIN, full text).
# Sources: sqlite.org queryplanner.html (how SQLite uses indexes, covering indexes), optoverview.html, partialindex.html
# (since 3.8.0), expridx.html, withoutrowid.html, fileformat2.html (tables and indexes are B-trees), Bayer and McCreight 1972
# "Organization and Maintenance of Large Ordered Indexes", postgresql.org indexes-types.html, MySQL InnoDB clustered index docs.
from cvkit import fx, fxs, ladder, scene, note, deep, table, steps, eq
from sqlkit import SKit, pk, value, grid

K = SKit()

K.lesson('why', 'Why queries slow down, and what an index is', f'''
<h3>Finding a book in a library without a catalogue</h3>
<p>Imagine a library in which the books stand in the order in which they were bought. No signs, no catalogue. You are looking for a certain novel. All you can do is begin at the first shelf and read each spine. If you are lucky it is on the third shelf. If you are unlucky, it does not exist, and you find this out only after the very last one.</p>
<p>With forty books this is no problem. With four hundred thousand it takes weeks. And the library has made no mistake at all. All the books are there. It is only that nobody can jump to the right place.</p>
<p>This is exactly how a table looks inside. The rows lie one behind the other as they came in. If you ask for <code>price = 850</code>, the database has to look at each row. In the technical language this is called a full table scan.</p>
<p>In a real library there is a catalogue, sorted by author. In it there is not the book itself, but only the name and the shelf mark. One finds the name quickly, since it is sorted, and then goes straight to the shelf. An index is this catalogue. It is a second, sorted list next to the table, and in each entry stands where the row lies.</p>
{pk('sqindex')}
<p>In the animation look for a price first without and then with an index, and compare the number of rows looked at. Then look for 999, a price that nobody has. This is the most instructive case. Without an index one has to go through everything in order to be able to say &ldquo;does not exist&rdquo;. With an index one stands at the place where it would have to be and sees that it is not there.</p>
<h3>Asking the database how it does it</h3>
{K.sql('plan', """EXPLAIN QUERY PLAN
SELECT name FROM products WHERE price = 850;

CREATE INDEX idx_products_price ON products(price);

EXPLAIN QUERY PLAN
SELECT name FROM products WHERE price = 850;""", title='The same query before and after an index', notes={2: 'SCAN products: read every row.', 4: 'Build the index once. SQLite keeps it up to date from then on.', 7: 'SEARCH products USING INDEX: jump to matching rows.'})}
<p>If you write <code>EXPLAIN QUERY PLAN</code> in front of a query, it is not carried out. Instead the database tells you what it intends to do. You need to read only the last column.</p>
<p>Before that it says <code>SCAN products</code>. That means: from the first to the last. After creating the index it says <code>SEARCH products USING INDEX</code>. That means: open the catalogue, jump. The question remained the same, letter by letter. Only the way has changed. You will never write &ldquo;please use the index&rdquo; in a query. The database decides that by itself.</p>
{table(['Rows', 'Full scan reads', 'Index search reads about'], [
    ['1,000', '1,000 rows', '10 comparisons'],
    ['1,000,000', '1,000,000 rows', '20 comparisons'],
    ['1,000,000,000', '1,000,000,000 rows', '30 comparisons']])}
<p>Look at the last line. A thousand million rows and only thirty comparisons. This is because at each step half falls away. Think of a number between 1 and 1000, and somebody guesses it in ten questions, if you say &ldquo;higher&rdquo; or &ldquo;lower&rdquo; each time. With 2000 they need eleven. Twice as much data costs a single step more.</p>
{note('The numbers in the right column are log₂ of the row count, the steps of a binary search. Real B-tree indexes need even fewer disk reads, because each page holds hundreds of keys.', 'tip')}
<h3>What stands in an index and what does not</h3>
<p>It helps to imagine a single entry. In the index on the price there stands for the football: 850, row 8. For the desk lamp: 1250, row 9. No name, no category. Two small numbers for each product, and they are sorted by the first.</p>
<p>If you now ask for the name of the product at 850, two trips are necessary. The first into the index, there the row 8 is found. The second into the table, there row 8 is opened and the name is read. For one single row that is wonderful. For half of the table it means going back and forth half a million times, and this is slower than reading everything through in one go. The planner knows this, and so it sometimes leaves your index lying there. It is not being stupid. It has calculated.</p>
<p>An index also takes up room. For each row of the table there is one entry. With ten million rows and a text column this is quickly several hundred megabytes. So the question for each new index is not only &ldquo;does it help&rdquo;, but also &ldquo;is it worth its place&rdquo;.</p>
''', kw=['index', 'full table scan', 'CREATE INDEX', 'binary search', 'log n', 'EXPLAIN QUERY PLAN', 'slow query'])
K.talk('why', '''With ten products every query is instant, but with ten million, a query that reads every row can take seconds. Reading every row is called a full
table scan. An index fixes this. It is a separate, sorted copy of one or more columns, where each entry points at its row, just like the index at the
back of a textbook. In the animation, watch SQLite scan every product to find a price, then build an index on price and find it again by halving the
search each step. A million rows need only about twenty steps. The EXPLAIN QUERY PLAN lines show SQLite switching from SCAN to SEARCH. Think of
finding a name in a phone book by opening it in the middle, not reading from page one.''')

K.lesson('btree', 'Inside an index: the B-tree', f'''
<h3>The signs in the department store</h3>
<p>You want a pair of gloves in a big department store. At the entrance hangs a board: ground floor perfume, first floor ladies, second floor gentlemen. On the first floor there is a second board: left coats, right accessories. With the accessories stands a small sign: hats, scarves, gloves. Three boards, and you stand in front of the right drawer. You did not see most of the shop at all.</p>
<p>An index is built like this. The technical word is B-tree, and the boards are called pages. On each page there are many entries, a few hundred at a time. At the very top is one single page, the root. At the very bottom are the leaves with the real entries, all neatly sorted.</p>
{steps('How a B+tree finds price 850', [
    'The <b>root page</b> holds a few separator keys, for example 200 and 700, splitting prices into three ranges.',
    '850 is above 700, so follow the third pointer to an <b>internal page</b> for that range.',
    'Repeat until a <b>leaf page</b>, which holds the actual keys in order, each with the rowid of its row.',
    'Read the row by rowid. Leaves are linked in order, so a range such as price BETWEEN 800 AND 1500 walks along the leaves.',
    eq('depth ≈ log_fanout(rows): with 300 keys per page, 3 levels cover 27 million rows')])}
<p>Calculate it once. If there are 300 entries on each page, then the root distinguishes 300 areas. With the second level there are 90,000. With the third level 27 million. So with three looks one finds one row out of 27 million, and the top page nearly always lies in the memory anyway.</p>
{table(['Property', 'Why it matters'], [
    ['Always balanced', 'every leaf is at the same depth, so every lookup costs the same'],
    ['Wide pages (thousands of bytes)', 'few levels, so few disk reads'],
    ['Sorted leaves linked together', 'fast ranges, ORDER BY and MIN or MAX without sorting'],
    ['Updated on every write', 'inserts may split pages, which costs time']])}
<p>The first property is worth a second thought. All the leaves are at the same depth. There are no unlucky ones that take longer to find. When a page becomes full, it is divided into two halves, and a new entry goes to the level above. If the uppermost one becomes full too, the whole tree grows by one level, and it does so at the top. So it always stays level.</p>
<h3>Sorted means more than found</h3>
{K.sql('range', """CREATE INDEX idx_products_price ON products(price);
EXPLAIN QUERY PLAN
SELECT name, price FROM products WHERE price BETWEEN 200 AND 900 ORDER BY price;""", title='One index serves a range and the sort', notes={3: 'SEARCH with price>? AND price<?, and no temporary B-tree for ORDER BY, because the leaves are already in price order.'})}
<p>The range from 200 to 900 is an easy task for a sorted list. One jumps to the 200 and then goes along the leaves to the right until something larger than 900 comes. This works because the leaves are linked to one another.</p>
<p>And there is a gift with it. The query demands <code>ORDER BY price</code>. In the plan there is no word about sorting. It is not needed, because the rows already come out in the right order. The smallest price and the largest one can be found in the same way: the first leaf on the left, the last leaf on the right. No matter how large the table is.</p>
{deep('Why not a binary tree', '<p>A binary tree node holds one key, so a million keys need about 20 levels, each possibly a separate disk read. A B-tree page holds hundreds of keys, so the same million fit in 3 levels. Disks and SSDs read whole pages at a time, so wide nodes waste nothing.</p>')}
''', kw=['B-tree', 'B+tree', 'root page', 'leaf page', 'fanout', 'balanced tree', 'range scan', 'Bayer McCreight'])
K.talk('btree', '''Almost every database stores its indexes as B trees, invented by Rudolf Bayer and Edward McCreight in nineteen seventy two. A B tree is a wide,
balanced tree. The top page holds a few separator keys that split the values into ranges. You follow the right range down, page by page, until you reach
a leaf, which holds the keys in order with a pointer to each row. Because each page holds hundreds of keys, three levels can cover millions of rows. The
leaves are linked in order, so a range or an ORDER BY simply walks along them. Think of a library with signs for floors, then aisles, then shelves.''')

K.lesson('kinds', 'Unique, composite, covering, partial and expression indexes', f'''
<h3>The telephone book and the first name</h3>
<p>In an old telephone book the entries are sorted by surname, and with the same surname by first name. &ldquo;Berg, Anna&rdquo; can be found immediately. &ldquo;All the Bergs&rdquo; too, they stand next to each other. But try to find &ldquo;all the Annas&rdquo;. They are scattered throughout the whole book, and you have to read everything.</p>
<p>The book is the same each time. Whether it helps depends on whether your question fits the way it is sorted. This is the most important thing one has to understand about indexes over several columns.</p>
{table(['Kind', 'Example', 'Helps'], [
    ['Unique', 'CREATE UNIQUE INDEX ... ON customers(email)', 'lookups, and refuses duplicates. UNIQUE and PRIMARY KEY create one for you'],
    ['Composite', 'ON orders(customer_id, order_date)', 'filters on customer_id, or on customer_id and order_date, in that order'],
    ['Covering', 'ON products(category, price, name)', 'queries that need only these columns never touch the table'],
    ['Partial', 'ON products(name) WHERE stock = 0', 'a small index for one common filter'],
    ['Expression', 'ON customers(lower(email))', 'WHERE lower(email) = ...']])}
{K.sql('composite', """CREATE INDEX idx_orders_cust_date ON orders(customer_id, order_date);
EXPLAIN QUERY PLAN SELECT * FROM orders WHERE customer_id = 1 AND order_date > '2025-06-05';
EXPLAIN QUERY PLAN SELECT * FROM orders WHERE customer_id = 1;
EXPLAIN QUERY PLAN SELECT * FROM orders WHERE order_date > '2025-06-05';""", title='The leftmost prefix rule', notes={2: 'Both columns, in index order: SEARCH using both.', 3: 'The first column alone: still a SEARCH.', 4: 'Only the second column: the index is sorted by customer first, so SQLite scans.'})}
<p>The index is sorted by customer first and then by date. Three questions are put to it.</p>
<p>The first asks for customer 1 and a date from 5 June. This is &ldquo;Berg, from Anna onwards&rdquo;. The plan says <code>SEARCH</code> and names both columns. The second asks only for the customer. This is &ldquo;all the Bergs&rdquo; and also works. The third asks only for the date. These are &ldquo;all the Annas&rdquo;. The plan says <code>SCAN</code>, the index is lying next to it and does not help.</p>
<p>From this follows a rule for building. First come the columns that you compare with <code>=</code>, then the one with a range. Whoever turns this round gets an index that sounds the same and is of much less use.</p>
<h3>When the catalogue already contains the answer</h3>
{K.sql('covering', """CREATE INDEX idx_cat_price ON products(category, price);
EXPLAIN QUERY PLAN
SELECT category, MAX(price) FROM products GROUP BY category;""", title='A covering index answers from the index alone', notes={3: 'USING COVERING INDEX: every column needed is in the index, so the table is never read.'})}
<p>Sometimes one does not have to go to the shelf at all. If you only want to know from the catalogue how many books an author has written, you count the cards and go home. Such an index is called covering, because it covers the whole question.</p>
<p>Here the query asks for the category and the highest price. Both stand in the index. So the table is not opened, and in the plan it says <code>USING COVERING INDEX</code>. With large tables this is one of the strongest improvements there are, because fetching the individual rows usually costs the most.</p>
<p>This is another reason not to write <code>SELECT *</code> out of laziness. With the star everything is demanded, so the way to the shelf is needed each time.</p>
<h3>Small catalogues for special questions</h3>
{K.sql('partial', """CREATE INDEX idx_out ON products(name) WHERE stock = 0;
CREATE INDEX idx_email_lower ON customers(lower(email));
EXPLAIN QUERY PLAN SELECT name FROM products WHERE stock = 0;
EXPLAIN QUERY PLAN SELECT name FROM customers WHERE lower(email) = 'asha@mail.in';""", title='Partial and expression indexes', notes={1: 'Holds only out of stock products: tiny, and still useful.', 4: 'The query must use the same expression, lower(email), to match.'})}
<p>The first index contains only products with a stock of 0. In a shop with half a million products that might be three hundred. It is tiny, it needs hardly any care, and it answers exactly the question that is asked each morning.</p>
<p>The second one does not store the email but the email in small letters. So one finds Asha no matter how she typed her address when she signed up. The query has to use the same expression. With <code>upper(email)</code> this index would be useless, because it is sorted by something else.</p>
{note('Think of a composite index like a phone book sorted by surname, then first name. You can find every Sharma, or Priya Sharma, but not every Priya.', 'tip')}
{K.lab('l-idx', 'e', 'Index the categories', 'Create an index named <code>idx_cat</code> on <code>products(category)</code>. Then list the <code>name</code> of every index on products using <code>pragma_index_list(\'products\')</code>, ordered by name.',
"""CREATE INDEX idx_cat ON products(category);
SELECT name FROM pragma_index_list('products') ORDER BY name;""", hint="CREATE INDEX idx_cat ON products(category), then SELECT name FROM pragma_index_list('products').", why='Your index is listed. products has no UNIQUE column, so it is the only one.', ordered=True)}
{K.lab('l-comp', 'm', 'Columns of a composite index', 'Create <code>idx_oc</code> on <code>orders(customer_id, order_date)</code>, then show <code>seqno</code> and <code>name</code> from <code>pragma_index_info(\'idx_oc\')</code>.',
"""CREATE INDEX idx_oc ON orders(customer_id, order_date);
SELECT seqno, name FROM pragma_index_info('idx_oc');""", hint="SELECT seqno, name FROM pragma_index_info('idx_oc')", why='seqno 0 is customer_id, the leftmost column, and seqno 1 is order_date.', ordered=True)}
''', kw=['unique index', 'composite index', 'leftmost prefix', 'covering index', 'partial index', 'expression index', 'functional index'])
K.talk('kinds', '''The shape of an index decides which queries it can help. A unique index also refuses duplicates, and SQLite builds one for every UNIQUE and primary
key column. A composite index covers several columns in a fixed order, like a phone book sorted by surname and then first name. It can find all the
Sharmas, or Priya Sharma, but not every Priya, and this is called the leftmost prefix rule. A covering index holds every column a query needs, so the
table is never read. A partial index stores only rows matching a condition, and an expression index stores something like the lower case email. Think
of different indexes at the back of a cookbook, one by dish and one by ingredient.''')

K.lesson('costs', 'When indexes do not help, and what they cost', f'''
<h3>Why not simply an index on everything</h3>
<p>If a catalogue is so good, one could make twenty. By author, by title, by year, by colour of the cover. Now a new book comes in. The librarian puts it on the shelf in half a minute, and then she writes twenty cards and sorts each one into the right place.</p>
<p>An index makes reading faster and writing slower. This is the whole bargain. Each <code>INSERT</code> has to look after all the indexes of the table. Each <code>DELETE</code> too. In addition they take up space. It is not rare for all the indexes together to be larger than the table itself.</p>
{table(['Situation', 'Why the index is skipped'], [
    ['A function on the column: WHERE upper(name) = ...', 'the index is sorted by name, not upper(name). Use an expression index'],
    ['Leading wildcard: LIKE \'%box\'', 'sorted order cannot find words by their ending'],
    ['Only a later column of a composite index', 'leftmost prefix rule'],
    ['A tiny table, or a filter matching most rows', 'reading everything is cheaper than jumping around'],
    ['Different types: comparing a TEXT column with a number', 'conversions can stop the index matching']])}
<p>The second reason not to have too many is that they often are not used. The table shows when. Two of these cases you should know by heart, because they are the most frequent ones.</p>
{K.sql('func', """CREATE INDEX idx_name ON products(name);
EXPLAIN QUERY PLAN SELECT * FROM products WHERE name = 'Football';
EXPLAIN QUERY PLAN SELECT * FROM products WHERE upper(name) = 'FOOTBALL';""", title='Wrapping the column in a function hides the index', notes={2: 'SEARCH using idx_name.', 3: 'SCAN: the planner cannot use an index sorted by name for upper(name).'})}
<p>The index is sorted by name. The first query looks for a name and finds it. The second looks for a name in capital letters. That does not stand in the index. The database would have to change each name into capitals first and then compare, so it reads everything.</p>
<p>For a human being both questions are nearly the same. For the database there is a world between them. A column in the <code>WHERE</code> should stand there naked, without a function around it and without arithmetic. Then an index can help. If a function is necessary, create an index on exactly this expression.</p>
<p>The other frequent case is the search with <code>LIKE '%box'</code>. In the telephone book try to find everybody whose name ends in &ldquo;mann&rdquo;. Sorting does not help, since it begins at the front.</p>
<h3>When reading everything is the better way</h3>
<p>Suppose you want to read ninety out of a hundred books in a library. Nobody would look up each one in the catalogue and walk ninety times to a shelf. One simply goes along the shelves.</p>
<p>The database thinks in the same way. If a condition hits a large part of the rows, it ignores the index, and it is right to do so. An index on a column with only two values, for example yes and no with half each, is therefore usually wasted. It only becomes interesting if one of the values is rare. For open orders among millions of finished ones a small partial index is ideal.</p>
{table(['Cost', 'Details'], [
    ['Slower writes', 'every INSERT, UPDATE of an indexed column and DELETE must update every index too'],
    ['Disk and memory', 'each index is another B-tree, often a big share of the database size'],
    ['Planner work', 'more choices to consider, and occasionally a wrong one'],
    ['Maintenance', 'statistics go stale. ANALYZE refreshes them, PostgreSQL also needs VACUUM']])}
{steps('A sensible indexing routine', [
    'Find the slow or frequent queries from logs or monitoring.',
    'Read their plans with EXPLAIN QUERY PLAN or EXPLAIN ANALYZE.',
    'Index the columns in WHERE, JOIN ... ON and ORDER BY, equality columns first in a composite index.',
    'Check the plan again, then measure. Drop indexes that no query uses.'])}
<p>The last step in the routine is the one that is most often left out. In many old databases there are indexes that somebody created five years ago for a report that no longer exists. They are maintained faithfully with every insertion. Most servers count how often each index is used. A look at it once a year is worthwhile.</p>
{K.lab('l-expr', 'h', 'Case insensitive lookups', 'Create an expression index <code>idx_lname</code> on <code>products(lower(name))</code>, then find the <code>id</code> and <code>name</code> of the product whose lower case name is <code>desk lamp</code>.',
"""CREATE INDEX idx_lname ON products(lower(name));
SELECT id, name FROM products WHERE lower(name) = 'desk lamp';""", hint="CREATE INDEX idx_lname ON products(lower(name)), then WHERE lower(name) = 'desk lamp'.", why='The WHERE uses exactly the indexed expression, so SQLite can use idx_lname.')}
<h3>Which ones exist already</h3>
<p>Before you create one, look at what is there. In SQLite you see it with <code>PRAGMA index_list('products')</code>, with PostgreSQL with <code>\\d products</code>. Two kinds have come by themselves: one for the primary key and one for each <code>UNIQUE</code> rule. A second one on the same column is superfluous.</p>
<p>Superfluous too is an index on <code>customer_id</code> if there is already one on <code>customer_id, order_date</code>. The longer one can do everything that the shorter one can, since it is sorted by customer first. You find such pairs in nearly every database that several people have worked on.</p>
<p>What is missing just as often are indexes on the foreign keys. Go through your tables and look at each column that ends in <code>_id</code>. If you join by it or delete the parent, an index on it is nearly always worthwhile. With this one walk through the schema you often achieve more than with an entire day of measuring.</p>
''', kw=['index not used', 'sargable', 'leading wildcard', 'write amplification', 'ANALYZE', 'index maintenance', 'selectivity'])
K.talk('costs', '''An index is not free, and it is not always used. Wrap the column in a function, such as upper of name, and the index sorted by name no longer matches.
A search for words ending in box cannot use sorted order either. For a tiny table, or a filter that matches most rows, reading everything is cheaper
than jumping around. On the cost side, every insert, update and delete must also update every index, and each index takes disk space. So index the
columns your important queries filter, join and sort on, check the plan, measure, and drop indexes nobody uses. Think of a shop that labels every shelf
but must relabel them each time stock moves.''')

K.lesson('levels', 'From intuition to research', f'''
<h3>From the card box to the B-tree</h3>
{ladder(
    '<p>An index is a sorted list with page numbers, so the database can jump instead of reading everything.</p>',
    '<p>B+tree indexes give O(log n) lookups and ordered ranges. Composite indexes follow the leftmost prefix rule, covering indexes avoid table reads, and every index slows writes.</p>',
    '<p>Clustered storage keeps rows in key order: InnoDB and SQL Server clustered indexes, SQLite WITHOUT ROWID tables. Other structures suit other data: hash indexes for equality, GIN for arrays and JSON, GiST and R-trees for geometry, BRIN for huge naturally ordered tables.</p>',
    '<p>Write heavy systems use log structured merge trees (O’Neil et al., 1996) in RocksDB and Cassandra, trading read cost for fast writes. Learned indexes (Kraska et al., SIGMOD 2018) replace B-tree search with a model that predicts a key’s position.</p>')}
{deep('Clustered versus secondary', '<p>In MySQL InnoDB the table is stored inside its primary key B-tree, and every secondary index stores the primary key instead of a row address. A lookup through a secondary index therefore does two B-tree searches. That is one reason short primary keys are preferred there. SQLite ordinary tables are clustered by rowid in the same way.</p>')}
<h3>A second example: the spare parts dealer in Bielefeld</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Heike sells spare parts for old tractors in Bielefeld. In her table there are 1.8 million parts, and her customers call on the telephone. While she is searching, they wait on the line.</p>
<p>The search by part number is quick. The number is the primary key, and for this the database has created an index by itself. But most of them do not know the number. They say: &ldquo;Something for a Hanomag from 1958, for the brake.&rdquo;</p>
<p>This query takes eleven seconds. Heike has learned to talk about the weather during this time.</p>
<p>Her nephew Jannik looks at the plan. It says <code>SCAN parts</code>. In the condition three columns stand: make, year of construction and group. He creates an index on the group first, since that is what he sees first in the query. Now it takes four seconds. It is better, but not good.</p>
<p>Then he counts. There are 14 groups, but 210 makes. With &ldquo;brake&rdquo; one still has 130,000 parts. With &ldquo;Hanomag&rdquo; there are only 6,000. He also notices that the year is not compared with <code>=</code> but as a range, &ldquo;from before 1958 to after 1958&rdquo;. So he builds a single index in the order make, group, year. The two with the equals sign in front, the range at the end.</p>
<p>After that it takes three hundredths of a second. Heike asks a customer about the weather out of habit, and he is surprised that she already has the part on the screen.</p>
<p>Two weeks later the wholesaler&rsquo;s nightly import takes twice as long as before. Jannik finds that there are now nine indexes on the table. Seven of them come from his attempts. He throws out those that nobody uses, keeps two, and the import is back to its old speed. Trying out is all right. One only has to clean up afterwards.</p>
<h3>A wrong belief: &ldquo;the query is slow, so I need an index&rdquo;</h3>
<p>Often this is right. But an index only helps with finding few rows among many. If a report adds up all the sales of ten years, all the sales have to be read, with or without a catalogue. For this there are other means, such as a photograph of the result, which you got to know in chapter 4.3.</p>
<p>So first look at the plan and ask yourself two questions. Does it read much and need only little? Then an index helps. Does it read much because it really needs much? Then it does not. The next chapter shows how one reads such plans in detail.</p>
<h3>What you should take with you</h3>
<ul><li>Without an index the database reads each row. With one it jumps to the right place in a sorted list.</li><li>Twice as much data costs a single additional step.</li><li>An index is sorted. So it also helps with ranges, with sorting and with the smallest and largest value.</li><li>With several columns the order counts, as in the telephone book. First those with <code>=</code>, then the range.</li><li>A function around the column makes the index useless, except for an index on just this expression.</li><li>Each index makes writing slower. Create few, and clean up afterwards.</li></ul>
<p>Something for today: take the contacts in your telephone. They are sorted by name. Think of three questions, one that can be answered by jumping, one for which you would have to scroll through everything, and one for which a different sorting would help.</p>
''', kw=['clustered index', 'WITHOUT ROWID', 'hash index', 'GIN', 'GiST', 'BRIN', 'LSM tree', 'learned index'])
K.talk('levels', '''Here is the ladder. For a beginner, an index is a sorted list with page numbers. At college level, B plus tree indexes give fast lookups that grow
with the logarithm of the row count, follow the leftmost prefix rule, and slow down writes. At masters level, some engines store the whole table in key
order as a clustered index, and other index types suit equality, arrays, JSON, maps and huge logs. At research level, write heavy systems use log
structured merge trees, and learned indexes use a model to predict where a key lives. Think of a librarian who remembers roughly where each book sits.''')

K.quiz('e', 'An index is like', ['A backup', 'The index at the back of a book', 'A view', 'A trigger'], 1, 'Look up, jump.', 'A sorted list pointing at rows.')
K.quiz('e', 'Reading every row of a table is a', ['Seek', 'Full table scan', 'Join', 'Commit'], 1, 'Every row.', 'SCAN in the SQLite plan.')
K.quiz('e', 'Which statement builds an index?', ['MAKE INDEX', 'CREATE INDEX', 'ADD INDEX ONLY', 'INDEX TABLE'], 1, 'Create.', 'CREATE INDEX name ON table(columns).')
K.quiz('e', 'Indexes make writes', ['Faster', 'Slower', 'No different', 'Impossible'], 1, 'More to update.', 'Every index must be updated too.')
K.quiz('m', 'An index on (customer_id, order_date) helps WHERE order_date = ... alone', ['Fully', 'Usually not, leftmost prefix', 'Always better than a scan', 'Only for NULLs'], 1, 'Leftmost.', 'The index is sorted by customer_id first.')
K.quiz('m', 'A covering index means', ['It covers all tables', 'It holds every column the query needs', 'It is unique', 'It is partial'], 1, 'No table read.', 'The query is answered from the index.')
K.quiz('m', 'WHERE upper(name) = \'X\' with an index on name', ['Uses the index', 'Usually scans', 'Fails', 'Uses a hash'], 1, 'Function hides it.', 'Use an expression index on upper(name).')
K.quiz('m', 'Which LIKE can use a normal sorted index?', ["LIKE '%box'", "LIKE 'Pen%' (with suitable collation)", "LIKE '%en%'", 'None'], 1, 'Prefix.', 'A fixed prefix matches sorted order.')
K.quiz('m', 'B-trees keep every leaf', ['At random depth', 'At the same depth', 'In memory only', 'Unsorted'], 1, 'Balanced.', 'Every lookup costs the same.')
K.quiz('h', 'A partial index is built with', ['CREATE INDEX ... WHERE condition', 'CREATE PART INDEX', 'PARTITION BY', 'LIMIT'], 0, 'Where.', 'Only rows matching the WHERE are indexed.')
K.quiz('x', 'Which structure trades read speed for very fast writes?', ['B-tree', 'LSM tree', 'Hash index', 'Bitmap'], 1, 'Log structured.', 'LSM trees batch writes into sorted runs.')

import math
K.calc('e', 'About how many binary search steps find a key among 1,000,000 sorted values?', '20', 'log₂.',
       ['Each step halves the range.', '2²⁰ = 1,048,576, just over a million.', eq('about 20 steps')], check=math.ceil(math.log2(1_000_000)))
K.calc('e', 'A full scan of 1,000,000 rows compared with 20 index steps. How many times more comparisons does the scan make?', '50000', 'Divide.',
       ['The scan reads every row.', 'The index needs about 20 steps.', eq('1,000,000 ÷ 20 = 50,000')], check=50000)
K.calc('m', 'A B+tree page holds 300 keys. How many keys can 3 levels address?', '27000000', 'Fanout cubed.',
       ['Each level multiplies by 300.', 'Three levels give 300³.', eq('300 × 300 × 300 = 27,000,000')], check=300 ** 3)
K.calc('m', 'How many binary search steps does the animation need to find 850 among the 10 sorted prices?', '2', 'Halve each time.',
       ['Sorted: 60, 95, 120, 180, 250, 399, 699, 850, 1250, 1499 at positions 0 to 9.', 'Step 1: middle position 4 holds 250, too small, so keep positions 5 to 9.', eq('Step 2: middle position 7 holds 850. Found in 2 steps')], check=2)
nidx = value('shop', "SELECT count(*) FROM pragma_index_list('customers')")
K.calc('m', 'How many indexes does SQLite create by itself on customers (id INTEGER PRIMARY KEY, email UNIQUE)?', str(nidx), 'UNIQUE makes one.',
       ['INTEGER PRIMARY KEY is the rowid itself, no extra index.', 'email UNIQUE gets an automatic index.', eq(f'{nidx} index')], check=nidx)
K.calc('m', 'A table has 4 indexes. One INSERT changes how many B-trees in SQLite?', '5', 'Table plus indexes.',
       ['The table itself is a B-tree.', 'Each of the 4 indexes is another B-tree.', eq('1 + 4 = 5')], check=5)
K.calc('h', 'A query filters 1,000,000 rows down to 900,000. Is an index likely to help? Answer 1 for yes, 0 for no.', '0', 'Selectivity.',
       ['90 percent of rows match.', 'Jumping through an index for most rows costs more than one sequential scan.', eq('0, a scan is better')], check=0)
K.calc('h', 'With 300 keys per page, how many levels does a B+tree need for 50,000 rows?', '2', 'Smallest k with 300^k ≥ rows.',
       ['300¹ = 300, too few.', '300² = 90,000, enough.', eq('2 levels')], check=math.ceil(math.log(50000, 300)))

K.must('Scan versus search', 'Without an index a filter reads every row (SCAN). An index lets the engine jump (SEARCH). Check with EXPLAIN QUERY PLAN.')
K.must('B-trees', 'Balanced, wide, sorted. About log n steps, ranges and ORDER BY come almost free.')
K.must('Index shapes', 'Composite indexes follow the leftmost prefix rule. Covering indexes avoid the table. Partial and expression indexes exist.')
K.must('When not used', 'Functions on the column, leading wildcards, later composite columns only, tiny tables, filters matching most rows.')
K.must('Costs', 'Every index slows writes and takes space. Index what important queries filter, join and sort on, then measure.')

T = K.topic(
    slug='sql-indexes', topic='sql-indexes', step=(7, 'Performance and transactions', 'sql-perf', 'How indexes and query plans make queries fast, and how transactions keep data correct when many people work at once.', 'Advanced'),
    title='Indexes: making queries fast', short='Indexes', badge='7.1', minutes=45, added='2026-11-23',
    lead='See why big tables get slow, how a B-tree index turns a full scan into a quick search, which index shapes help which queries, and what every index costs.',
    desc='Full table scans, CREATE INDEX, B-trees and B+trees, EXPLAIN QUERY PLAN, unique, composite, covering, partial and expression indexes, the leftmost prefix rule, why indexes are skipped, write costs, clustered tables, LSM trees, learned indexes.',
    summary='Full scans, B-tree indexes, index shapes, when they are skipped and what they cost.',
    keywords=['index', 'B-tree', 'composite index', 'covering index', 'EXPLAIN QUERY PLAN', 'performance'],
    recap='<p>An index is a sorted B-tree that turns a scan into a search. Shape it to the query, check the plan, and remember every index slows writes.</p>')
