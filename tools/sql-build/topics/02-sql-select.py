# Chapter 1.2: SELECT in depth: columns, expressions, aliases, concatenation, DISTINCT, LIMIT and OFFSET, comments,
# quoting. Sources: sqlite.org lang_select.html and lang_expr.html (|| concatenation, string literals in single quotes,
# identifiers in double quotes, DISTINCT treats NULLs as equal), PostgreSQL docs for LIMIT/OFFSET and FETCH FIRST.
from cvkit import fx, fxs, ladder, scene, note, deep, table, steps, eq
from sqlkit import SKit, pk, value, grid

K = SKit()

K.lesson('columns', 'Choosing columns and doing sums', f'''
<h3>The photocopier with a cover sheet</h3>
<p>In an office somebody needs a copy of a list, but without the salaries. A clever secretary lays a sheet of paper over the column with the salaries and presses the button. The original remains as it was. The copy shows only what is to be shown.</p>
<p><code>SELECT</code> is this cover sheet. You say which columns you would like to see, and you get a new, smaller table. The original is not touched. You can write a thousand <code>SELECT</code>s, and afterwards not a single row has changed. This is a reassuring thought for a beginner.</p>
{pk('sqselect', c='name, price, stock, price * stock')}
<p>The animation begins with three real columns and one that does not exist: <code>price * stock</code>. Watch what happens with the fourth one. The first three are found in the table and lit up. The fourth is worked out for each row. Then type <code>*</code> into the field, and after that a column that does not exist, and read what SQLite says to it.</p>
<h3>Reading a query aloud</h3>
<p><code>SELECT name, price FROM products</code>. Say it as a sentence: &ldquo;Show me the name and the price from the products.&rdquo; It is nearly English, and that was the intention. The two people who thought it up in the seventies wanted office workers to be able to ask questions without having to learn how to program.</p>
<p>Capital letters for the words of the language are only a custom. The database understands <code>select</code> just as well. But for the eye it helps, because one sees immediately what belongs to the language and what you have named yourself. Line breaks do not matter either. With three columns one line is enough. With ten columns write one below the other, and nobody has to scroll to the right.</p>
<p>The semicolon at the end is the full stop of the sentence. With one single query many programs forgive you if you leave it out. With two in a row it is necessary, because otherwise the database takes both for one long sentence and does not understand it.</p>
<h3>A small pocket calculator in every row</h3>
<p>Everything that stands after <code>SELECT</code> is an expression. That can be a column, a fixed value, or a calculation. The calculation is carried out separately for each row, as if somebody with a pocket calculator were going down the list.</p>
{K.sql('calc', """SELECT name,
       price,
       stock,
       price * stock AS stock_value
FROM products;""", title='A calculated column', notes={4: 'price * stock is worked out for every row. AS gives the new column a name.'})}
<p>Look at the lunch box. It costs 399, and the value of the stock is 0, because there are none left. The headphones bring only 12 pieces with them but make up 17,988, almost as much as all 30 chargers together. The shopkeeper sees at a glance in which shelf his money is lying. This number stands nowhere in the database. It is created at the moment you ask.</p>
<p>And this is how it should be. If one stored it, somebody would have to remember to correct it with every sale. What can be calculated from other things one calculates.</p>
{table(['Operator', 'Meaning', 'Example', 'Result'], [
    ['<code>+ - * /</code>', 'add, subtract, multiply, divide', '<code>price * 2</code>', 'double the price'],
    ['<code>%</code>', 'remainder after division', '<code>stock % 10</code>', '40 gives 0, 25 gives 5'],
    ['<code>||</code>', 'join two pieces of text', "<code>name || ' (' || category || ')'</code>", 'Notebook (Stationery)'],
    ['<code>/</code> on whole numbers', 'integer division drops the fraction', '<code>7 / 2</code>', '3, but <code>7 / 2.0</code> gives 3.5']])}
<h3>The trap with the half apples</h3>
<p>Two children share seven apples fairly. Each gets three, and one is left over. SQL calculates like this if both numbers are whole: <code>7 / 2</code> gives 3. The half disappears without any message.</p>
{note('In SQLite and PostgreSQL, dividing two whole numbers gives a whole number. 7 / 2 is 3. Write 7 / 2.0 or CAST(7 AS REAL) / 2 when you want 3.5. MySQL is different: its / always gives a decimal.', 'warn')}
<p>This has consequences in reality. Somebody calculates a success rate, <code>passed / total</code>, with 45 out of 50, and gets 0. Not 0.9, but 0. The remedy is one small point: <code>passed * 1.0 / total</code>. As soon as one of the two numbers has a decimal point, SQL counts with decimals.</p>
<h3>One row in, one row out</h3>
<p>There is a rule in this lesson that is so simple that one easily reads over it. For every row that goes in, exactly one row comes out. If the table has ten products, the result has ten rows, no matter how much you calculate. <code>SELECT 'hello' FROM products</code> gives &ldquo;hello&rdquo; ten times. This looks silly, but it is a good test of whether you have understood it.</p>
<p>Up to here nothing can make rows disappear and nothing can put rows together. For disappearing there is <code>WHERE</code> in the next chapter. For putting together there is <code>GROUP BY</code> in chapter 2.3. If a result has more or fewer rows than you expect, you now already know that it is not because of the columns.</p>
<h3>The order of the columns is yours</h3>
<p>In the table the name stands in front of the category. In your result it can be the other way round. You may also show the same column twice, once as it is and once rounded. This makes sense when comparing: <code>price, price * 1.18 AS with_tax</code>. The eye moves from left to right and sees straight away whether the calculation is plausible.</p>
<p>Think of the person who is going to read it. What are they looking for? That goes to the left. With what do they compare it? That goes next to it. The number of the row, which only interests the computer, can go to the very end or can be left out completely. A result with four well chosen columns is read. One with nineteen is scrolled past.</p>
''', kw=['SELECT list', 'expression', 'calculated column', 'arithmetic', 'integer division', 'concatenation', '||'])
K.talk('columns', '''A SELECT list is a list of expressions, and each one is worked out again for every row. It can be a plain column, a fixed value
or a small calculation. A shopkeeper who wants to know how much money is sitting on each shelf multiplies price by stock, and SQL does
that in one line with price times stock. You can add, subtract, multiply, divide and take the remainder, and two vertical bars join pieces
of text together. Watch out for division. In SQLite and PostgreSQL, seven divided by two gives three, because both numbers are whole.
Write two point zero to get three and a half. Think of each row passing a calculator that applies the same formula.''')

K.lesson('alias', 'Aliases, text and quoting', f'''
<h3>The name tag at the conference</h3>
<p>At a conference everybody gets a name tag. &ldquo;Dr. Maria Magdalena Oberhuber-Santos&rdquo; becomes &ldquo;Maria, Speaker&rdquo;. The person has not changed. For today and in this room they are simply called this.</p>
<p>An alias is such a tag. With <code>AS</code> you give a column a different name in the result. Without it, the heading of a calculated column is the calculation itself, <code>price * 0.9</code>, and nobody likes to read that in a report.</p>
{K.sql('alias', """SELECT name AS product,
       'Rs ' || price AS label,
       price * 0.9 AS sale_price
FROM products
LIMIT 4;""", title='Aliases and text', notes={1: 'The column comes back named product instead of name.', 2: "Text in single quotes is a fixed value. || glues it in front of the price.", 3: 'A 10 percent discount, worked out for every row.'})}
<p>Three things happen here at once. <code>name</code> appears as <code>product</code>. In front of the price stands the text <code>Rs</code>, glued on with <code>||</code>. And the sale price is worked out. The table itself knows nothing of any of this. If you ask for <code>product</code> tomorrow without the alias, SQLite will say that there is no such column. The name tag was only valid for this one evening.</p>
<h3>Single and double are not the same</h3>
{table(['You write', 'It means', 'Example'], [
    ["<code>'Pune'</code>", 'single quotes: a piece of text (a string literal)', "<code>WHERE city = 'Pune'</code>"],
    ['<code>"order"</code>', 'double quotes: a name (an identifier), useful when it clashes with a keyword', '<code>SELECT "order" FROM t</code>'],
    ["<code>'Kabir''s'</code>", 'two single quotes inside text stand for one', "Kabir's"],
    ['<code>-- note</code>', 'a comment to the end of the line', '<code>-- why this query exists</code>'],
    ['<code>/* note */</code>', 'a comment that can span lines', '<code>/* draft */</code>']])}
<p>This table looks harmless and is the cause of many an unnecessary half hour. Remember it like this. Single quotation marks are around something that somebody says, that is, a text: <code>'Pune'</code>. Double ones are around a name of something in the database: <code>"order"</code>. You need the second only rarely, when a column has an unfortunate name that is also a word of the language.</p>
<p>And what about names such as O&rsquo;Brien, which contain an apostrophe themselves? In the text it is simply written twice: <code>'O''Brien'</code>. It looks like a mistake in typing and is correct.</p>
{note("Use single quotes for text. MySQL also accepts double quotes for text, but in standard SQL, SQLite and PostgreSQL double quotes mean a name. Single quotes work everywhere.", 'tip')}
<h3>Asking without a table</h3>
{K.sql('nofrom', """SELECT 2 + 3 AS answer,
       10 / 4 AS whole_division,
       10 / 4.0 AS real_division,
       'Hello' || ' ' || 'SQL' AS greeting;""", db='', title='SELECT works without a table too', notes={2: 'Both numbers are whole, so the answer is 2.', 3: 'One number has a decimal point, so the answer is 2.5.'})}
<p>SQL also works as a pocket calculator. Without <code>FROM</code> you get exactly one row. This is practical for trying something out quickly before you build it into a large query. Look at the two divisions once more: 2 and 2.5. The only difference is a point and a zero.</p>
{K.lab('l-label', 'e', 'Price labels', 'Show each product <code>name</code> and a column named <code>with_tax</code> holding the price plus 18 percent GST (price times 1.18).', 'SELECT name, price * 1.18 AS with_tax FROM products;', hint='Multiply price by 1.18 and name the column with AS.', why='An expression in the SELECT list is worked out once for each row, and AS names the result column.')}
<h3>Good headings are written for other people</h3>
<p>A list is printed out and left lying in the meeting room. Somebody finds it who was not there. On it stands <code>price * stock</code>. They can guess. Or <code>value_in_stock</code>, then they know. Or <code>v2</code>, then they throw it away.</p>
<p>When you give a name with <code>AS</code>, ask yourself whether the heading would still be understood without you. A good heading contains the unit, if there is one: <code>weight_kg</code>, <code>duration_minutes</code>, <code>price_with_tax</code>. A number without a unit has already led to a great many misunderstandings, and in 1999 even a space probe on its way to Mars was lost because two teams had calculated in different units.</p>
<p>If you want a blank in the heading, you may write it in double quotation marks, <code>AS "price with tax"</code>. For a report that a person reads this is nice. For a result with which a program continues to work stick to underscores, because otherwise the program has to write these quotation marks everywhere too.</p>
''', kw=['alias', 'AS', 'string literal', 'single quotes', 'double quotes', 'identifier', 'comment', 'SELECT without FROM'])
K.talk('alias', '''An alias is a nickname. Writing AS after a column gives the result column a friendlier name, and later we will give whole tables short
nicknames too. Text values always go in single quotes, such as the word Pune. Double quotes mean a name, like a column or table name,
and they let you use a name that clashes with a keyword. If your text contains an apostrophe, write two single quotes in a row. Two
dashes start a comment that runs to the end of the line. SELECT even works with no table at all, which makes it a handy calculator.
Think of an alias as the name card on a lunch box, it does not change the food, only how you find it.''')

K.lesson('distinct', 'DISTINCT, LIMIT and OFFSET', f'''
<h3>The guest book and the list of towns</h3>
<p>A small hotel has a guest book. The owner would like to stick pins into a map, one for each town from which guests have come. She goes through the book: Pune, Delhi, Chennai, Pune. The second Pune does not get a second pin.</p>
<p><code>DISTINCT</code> does the same thing. It goes through the result and leaves out every row that has already been there.</p>
{K.sql('distinct', """SELECT DISTINCT city
FROM customers;""", title='Every city once', notes={1: 'DISTINCT looks at the whole result row. Two NULL cities count as the same value here.'})}
<p>Eight customers, five rows. The fifth is NULL, which stands for &ldquo;town unknown&rdquo;. Two people with an unknown town would only give one such row, although we do not know whether they come from the same one. That is a convention, and one simply has to know it.</p>
<p>Note that <code>DISTINCT</code> looks at the whole row. <code>SELECT DISTINCT city, name</code> would bring back all eight, because no pair occurs twice. Many people expect that it refers only to the first column. It does not.</p>
<h3>The first three, and which three those are</h3>
<p>A competition has a podium with three steps. To know who stands on it, one first has to sort and then cut off. In the other order it would be nonsense: the first three who come through the door are not the fastest.</p>
{K.sql('limit', """SELECT name, price
FROM products
ORDER BY price DESC
LIMIT 3 OFFSET 0;""", title='The three most expensive products', notes={3: 'Sort first, or "the first three" means nothing.', 4: 'OFFSET 3 would give the next page of three.'})}
<p><code>ORDER BY price DESC</code> sorts, the most expensive at the top. <code>LIMIT 3</code> cuts off after three rows. <code>OFFSET 0</code> means: skip none. With <code>OFFSET 3</code> you would get places four to six.</p>
{fxs(
    fx('Remove repeats', '<code>SELECT DISTINCT col, col FROM t;</code>', 'Repeats are judged on the whole row of chosen columns, not on the first column alone.', key=True),
    fx('Page of results', '<code>... ORDER BY col LIMIT n OFFSET k;</code>', 'Skip k rows, then return n. Page p of size n uses OFFSET (p − 1) × n.', key=True),
    fx('Standard spelling', '<code>OFFSET k ROWS FETCH FIRST n ROWS ONLY</code>', 'The SQL standard form, used by PostgreSQL, Oracle 12c and later, and SQL Server (with ORDER BY). SQL Server also has SELECT TOP n.'))}
{scene('page 2 of a shopping site', '<p>You search "school bag" and see 20 results. You click page 2. The site runs the same query with <code>ORDER BY</code> on relevance, <code>LIMIT 20 OFFSET 20</code>. If the query had no ORDER BY, the database could return rows in any order, and the same bag might appear on both pages while another never shows up.</p>')}
{note('LIMIT without ORDER BY gives "some" rows, not "the first" rows. Always sort before you limit.', 'warn')}
<h3>Why page 500 is slow</h3>
<p>There is a hidden price for <code>OFFSET</code>. If somebody asks for page 500 with 20 per page, the database has to go through the first 9,980 rows and throw them away before it can begin. It is as if you wanted to read the last chapter of a novel and had to turn over every single page to get there.</p>
<p>For the first few pages nobody notices. With endless scrolling in an app one does it differently. One remembers the last row shown and asks: &ldquo;The next 20 that come after this one.&rdquo; <code>WHERE id &gt; 9980 ORDER BY id LIMIT 20</code>. This is a bookmark, and it is just as fast on page 500 as on page 1.</p>
{K.lab('l-cities', 'e', 'Cities without repeats', 'List each <code>category</code> of product once.', 'SELECT DISTINCT category FROM products;', hint='DISTINCT goes right after SELECT.', why='DISTINCT removes duplicate result rows.')}
{K.lab('l-cheap', 'm', 'Two cheapest products', 'Show the <code>name</code> and <code>price</code> of the two cheapest products, cheapest first.', 'SELECT name, price FROM products ORDER BY price LIMIT 2;', hint='Sort by price ascending, then LIMIT 2.', why='ORDER BY price puts the cheapest first, and LIMIT keeps two.', ordered=True)}
<h3>Getting to know a strange table in five minutes</h3>
<p>You get access to a database that you have never seen, and somebody would like to have an answer by noon. There is an order in which it works well, and it consists only of things that you already know.</p>
<p>First look at five rows: <code>SELECT * FROM products LIMIT 5</code>. This is the one place at which the star is right. You see what the columns are called and what kind of thing stands in them. Then ask how large it is: <code>SELECT COUNT(*) FROM products</code>. Ten rows or ten million, this decides how careful you have to be.</p>
<p>Then take each column that looks like a category and ask for the different values: <code>SELECT DISTINCT category FROM products</code>. If four come back, it is a proper category. If 3,000 come back, somebody typed freely. Then look at the edges: the cheapest and the most expensive with <code>ORDER BY price LIMIT 3</code> and <code>ORDER BY price DESC LIMIT 3</code>. At the edges stand the mistakes. The price of 0, the price of 999999, the date in the year 2205.</p>
<p>And right at the end ask a person: what does one row stand for here? One product or one product per warehouse? The computer cannot tell you this. But after these five minutes you ask better questions than somebody who has read the documentation for an hour.</p>
''', kw=['DISTINCT', 'LIMIT', 'OFFSET', 'pagination', 'FETCH FIRST', 'TOP', 'duplicates'])
K.talk('distinct', '''Sometimes the same value appears many times, like Pune for several customers. DISTINCT removes repeated rows so each one appears once,
and it judges the whole row of chosen columns. LIMIT keeps only the first few rows, and OFFSET skips some rows before that. This is
exactly how page two of a shopping site works, with limit twenty and offset twenty. One rule matters a lot here. Without ORDER BY, the
database gives rows in any order it likes, so the first three means nothing. Sort first, then limit. Other engines spell it differently,
such as FETCH FIRST in the standard and TOP in SQL Server. Think of a queue, you must line people up before you can say who is first.''')

K.lesson('levels', 'From intuition to research', f'''
<h3>From the copier to the bag of rows</h3>
{ladder(
    '<p>SELECT is like telling a photocopier which columns of a page to copy, with a little calculator for each line.</p>',
    '<p>The SELECT list is evaluated per row after FROM and WHERE. DISTINCT then removes duplicate result rows, ORDER BY sorts, and LIMIT and OFFSET cut the sorted list.</p>',
    '<p>In relational algebra the SELECT list is projection (π). Pure projection removes duplicates, but SQL keeps them unless you write DISTINCT, because SQL works on multisets. DISTINCT costs a sort or a hash table over the result.</p>',
    '<p>Large OFFSET values are slow because the engine still produces and throws away the skipped rows. Production systems use keyset pagination instead: remember the last key seen and ask for <code>WHERE id &gt; last_id ORDER BY id LIMIT 20</code>, which an index answers directly.</p>')}
{deep('Why SELECT * is risky in real programs', '<p>If someone adds a column to the table later, SELECT * suddenly returns more data, which can break code that reads columns by position and sends more data over the network. Naming columns keeps the result stable and lets the engine use a covering index.</p>')}
<h3>A second example: the cheese counter in Bra</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Bra, in Piedmont, Ornella runs a cheese shop. Her daughter Giulia has entered everything into a table: name, milk, price per kilogram, weight in stock in grams. Ornella is suspicious of computers. &ldquo;What can it do that I cannot?&rdquo;</p>
<p>&ldquo;Ask it something,&rdquo; says Giulia.</p>
<p>&ldquo;What is lying there in the cold room? In money.&rdquo;</p>
<p>Giulia types <code>SELECT name, price * grams / 1000 AS value FROM cheese</code>. Ornella reads, nods, and stops. &ldquo;The Castelmagno is wrong. That is more than 200 euros. It says 199.&rdquo; Giulia looks. The price is 38, there are 5,250 grams. 38 times 5,250 is 199,500, divided by 1,000 gives 199.5. The half has disappeared, because all the numbers are whole. She writes <code>1000.0</code>, and there it is. &ldquo;You see,&rdquo; says Ornella, &ldquo;I calculated it in my head.&rdquo;</p>
<p>For the letter to the regular customers they need the towns. <code>SELECT DISTINCT town FROM customers</code>. Bra appears three times: <code>Bra</code>, <code>bra</code> and <code>Bra</code> with a blank after it. For Ornella this is one town. For the computer they are three. <code>DISTINCT</code> compares exactly, and it shows them mercilessly what had crept in while typing. They tidy up.</p>
<p>Then Ornella wants the three most expensive ones for the window. Giulia writes <code>LIMIT 3</code> and forgets to sort. Three cheeses appear, and one of them is the cheapest in the shop. Ornella laughs until she has to sit down. &ldquo;The first three on the shelf,&rdquo; she says. &ldquo;Not the best three.&rdquo; She has just explained <code>ORDER BY</code> to her daughter.</p>
<p>In the evening Ornella asks whether one can also see how much of it is goat&rsquo;s cheese. &ldquo;Tomorrow,&rdquo; says Giulia. &ldquo;That is the next chapter.&rdquo;</p>
<h3>Building a query in small steps</h3>
<p>Nobody writes a long query from the top to the bottom and is finished. It grows, and with each step you press Run.</p>
<p>Say you want the three products in which the most money is tied up, with a nice heading. First step: <code>SELECT * FROM products</code>. You see what there is. Second step: leave only the columns that you need, <code>name, price, stock</code>. Third step: add the calculation, <code>price * stock</code>, and check one row in your head. The headphones cost 1499, there are 12 of them, that makes 17,988. Fourth step: the name tag, <code>AS value</code>. Fifth step: <code>ORDER BY value DESC</code>. Sixth step: <code>LIMIT 3</code>.</p>
<p>Six small steps, and after each of them you see a table. If something breaks, it was the last step. This sounds slow. It is much quicker than writing six lines at once and then looking for the mistake in all of them. Keep this habit, even when your queries later have forty lines. People who have been doing this for twenty years work in exactly this way.</p>
<h3>A wrong belief: SELECT star is harmless</h3>
<p><code>SELECT *</code> is wonderful for looking around. In a program that runs every day, it is a small debt. If somebody adds a column with a photograph next year, each query suddenly drags megabytes with it. If somebody changes the order, a program that relies on &ldquo;the third column&rdquo; reads something else. And whoever reads your query cannot see what you really need.</p>
<p>Take the star to the playground. In everything that stays, write down the columns. It is a line more, and it says what you mean.</p>
<h3>What you should take with you</h3>
<ul><li><code>SELECT</code> makes a new table out of an old one and changes nothing in it.</li><li>After <code>SELECT</code> you may calculate. Each row is worked out separately.</li><li>Whole numbers divided by whole numbers give whole numbers. A <code>.0</code> helps.</li><li><code>AS</code> is a name tag for this one result.</li><li>Text in single quotation marks, names in double ones.</li><li><code>DISTINCT</code> compares the whole row.</li><li>Sort first, then <code>LIMIT</code>. Without sorting, &ldquo;the first&rdquo; means nothing.</li></ul>
<p>Something for today: calculate for each product what the price would be with a discount of 15 percent, give the column a good name, and show only the three most expensive ones. All in one query.</p>
''', kw=['projection', 'multiset', 'keyset pagination', 'SELECT *'])
K.talk('levels', '''Here is the same idea at four depths. For a child, SELECT is a photocopier that copies only the columns you point at, with a tiny calculator
for each line. At college level, the select list is worked out for each row, then DISTINCT, ORDER BY and LIMIT shape the final list. At
masters level, the select list is projection in relational algebra, and SQL keeps duplicates unless you ask for DISTINCT. At research
and production level, big offsets are slow because skipped rows are still built and thrown away, so real systems remember the last key
they showed. Think of reading a long book by remembering your page number instead of counting pages from the start every time.''')

np_ = value('shop', 'SELECT count(*) FROM products')
ncity = value('shop', 'SELECT count(*) FROM (SELECT DISTINCT city FROM customers)')
ncat = value('shop', 'SELECT count(DISTINCT category) FROM products')
K.quiz('e', 'What does AS do in SELECT price * 2 AS double_price?', ['Filters rows', 'Names the result column', 'Sorts the result', 'Creates a table'], 1, 'Nickname.', 'AS gives an alias.')
K.quiz('e', 'Which quotes mark a piece of text in standard SQL?', ['Double quotes', 'Single quotes', 'Back ticks', 'Square brackets'], 1, 'Pune.', "Text literals use single quotes, such as 'Pune'.")
K.quiz('e', 'What does DISTINCT do?', ['Sorts rows', 'Removes repeated result rows', 'Removes NULL rows', 'Counts rows'], 1, 'Once each.', 'It drops duplicate rows from the result.')
K.quiz('e', 'What does LIMIT 5 do?', ['Returns at most 5 rows', 'Returns rows with id up to 5', 'Skips 5 rows', 'Returns 5 columns'], 0, 'Cap.', 'LIMIT caps the number of rows.')
K.quiz('m', 'In SQLite, what is 7 / 2?', ['3.5', '3', '4', 'An error'], 1, 'Whole numbers.', 'Integer division drops the fraction.')
K.quiz('m', 'How do you join the text a and b in SQLite?', ["'a' + 'b'", "'a' || 'b'", "'a' & 'b'", "'a'.'b'"], 1, 'Two bars.', '|| is the standard concatenation operator.')
K.quiz('m', 'Why add ORDER BY before LIMIT?', ['It is required syntax', 'Without it the rows come in no promised order', 'It makes LIMIT faster', 'LIMIT needs a number'], 1, 'Which first?', 'Only a sort defines which rows are first.')
K.quiz('m', 'Which OFFSET shows page 3 when each page has 10 rows?', ['10', '20', '30', '3'], 1, '(p − 1) × n.', 'Skip pages 1 and 2: 20 rows.')
K.quiz('h', 'SELECT DISTINCT city, name FROM customers removes rows where', ['The city repeats', 'Both city and name repeat together', 'The name repeats', 'Either repeats'], 1, 'Whole row.', 'DISTINCT compares the whole result row.')
K.quiz('h', 'How do you write the text Kabir\'s as a literal?', ["'Kabir's'", "'Kabir''s'", '"Kabir\'s"', "Kabir s"], 1, 'Double it.', 'Two single quotes stand for one inside a literal.')
K.quiz('x', 'Why is keyset pagination faster than a large OFFSET?', ['It caches pages', 'An index jumps straight to rows after the last key', 'It skips ORDER BY', 'It uses DISTINCT'], 1, 'No throwing away.', 'OFFSET still builds and discards the skipped rows.')

K.calc('e', 'What does SELECT 10 / 4 return in SQLite?', '2', 'Both numbers are whole.',
       ['10 and 4 are integers.', 'Integer division drops the fraction.', eq('10 / 4 = 2')], check=value('', 'SELECT 10 / 4'))
K.calc('e', 'What does SELECT 10 / 4.0 return?', '2.5', 'One number has a decimal point.',
       ['4.0 is a real number.', 'So the division keeps the fraction.', eq('10 / 4.0 = 2.5')], check=value('', 'SELECT 10 / 4.0'))
K.calc('e', 'What does SELECT 17 % 5 return?', '2', 'Remainder.',
       ['5 goes into 17 three times.', '3 × 5 = 15.', eq('17 − 15 = 2')], check=value('', 'SELECT 17 % 5'))
K.calc('m', 'How many rows does SELECT DISTINCT city FROM customers return? Remember NULL counts as one value.', str(ncity), 'Pune, Delhi, Chennai, Bhubaneswar and NULL.',
       ['List the cities: Pune, Delhi, Chennai, Pune, Bhubaneswar, NULL, Delhi, Chennai.', 'Keep each once: Pune, Delhi, Chennai, Bhubaneswar, NULL.', eq(f'{ncity} rows')], check=ncity)
K.calc('m', 'How many rows does SELECT DISTINCT category FROM products return?', str(ncat), 'Count the different categories.',
       ['Stationery, Kitchen, Electronics and Sports.', 'Each appears once in the result.', eq(f'{ncat} rows')], check=ncat)
K.calc('m', 'What is the stock_value (price × stock) of the Headphones?', str(value('shop', "SELECT price * stock FROM products WHERE name = 'Headphones'")), 'Price 1499, stock 12.',
       ['Headphones cost 1499.', 'There are 12 in stock.', eq(f'1499 × 12 = {1499 * 12}')], check=value('shop', "SELECT price * stock FROM products WHERE name = 'Headphones'"))
K.calc('h', 'A site shows 25 rows per page. Which OFFSET gives page 4?', '75', '(p − 1) × n.',
       ['Pages 1 to 3 come before page 4.', '3 pages × 25 rows.', eq('OFFSET 75')], check=3 * 25)
K.calc('h', f'products has {np_} rows. How many rows does SELECT name FROM products LIMIT 4 OFFSET 8 return?', str(value('shop', 'SELECT count(*) FROM (SELECT name FROM products LIMIT 4 OFFSET 8)')), 'Only what is left after skipping.',
       [f'Skip 8 of the {np_} rows.', f'{np_ - 8} rows are left.', eq(f'LIMIT 4 can only return {np_ - 8}')], check=value('shop', 'SELECT count(*) FROM (SELECT name FROM products LIMIT 4 OFFSET 8)'))

K.must('Expressions', 'Every SELECT item is an expression worked out per row: columns, literals, arithmetic and || for text.')
K.must('Integer division', 'In SQLite and PostgreSQL 7 / 2 is 3. Use 7 / 2.0 for 3.5.')
K.must('Aliases', 'AS names a result column or a table. Single quotes mean text, double quotes mean a name.')
K.must('DISTINCT', 'Removes duplicate result rows, comparing the whole row. NULLs count as equal here.')
K.must('LIMIT and OFFSET', 'Sort first, then LIMIT n OFFSET k. Page p uses OFFSET (p − 1) × n. Standard form: FETCH FIRST n ROWS ONLY.')

T = K.topic(
    slug='sql-select', topic='sql-select', step=(1, 'Start here', 'sql-start', 'What a database is, tables and keys, what SQL is, and your first queries, filters and sorting.', 'Beginner'),
    title='SELECT in depth: columns, sums, aliases and paging', short='SELECT in depth', badge='1.2', minutes=35, added='2026-11-23',
    lead='Turn SELECT into a calculator, rename columns with aliases, glue text together, remove repeats with DISTINCT and show results one page at a time.',
    desc='The SELECT list as expressions, arithmetic and integer division, concatenation, aliases, quoting rules, comments, SELECT without FROM, DISTINCT, LIMIT, OFFSET and FETCH FIRST.',
    summary='Calculated columns, aliases, text and quoting, DISTINCT, LIMIT and OFFSET paging.',
    keywords=['SELECT', 'alias', 'AS', 'DISTINCT', 'LIMIT', 'OFFSET', 'concatenation', 'integer division'],
    recap='<p>SELECT works out an expression per row, AS names it, DISTINCT removes repeats, and LIMIT with OFFSET pages through sorted results.</p>')
