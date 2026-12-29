# Chapter 1.3: filtering and sorting: WHERE, comparisons, AND OR NOT and precedence, BETWEEN, IN, LIKE and GLOB,
# IS NULL, ORDER BY with several columns and NULLS FIRST/LAST. Sources: sqlite.org lang_expr.html (LIKE case
# insensitive for ASCII by default, GLOB case sensitive, operator precedence), datatype3.html (NULL sorts first),
# lang_select.html (NULLS FIRST and NULLS LAST, added in SQLite 3.30.0).
from cvkit import fx, fxs, ladder, scene, note, deep, table, steps, eq
from sqlkit import SKit, pk, value, grid

K = SKit()

K.lesson('where', 'WHERE keeps only the rows you want', f'''
<h3>The doorman with a list of conditions</h3>
<p>In front of a children&rsquo;s swimming pool stands a sign: &ldquo;Only for children under 10.&rdquo; The attendant looks at each child who comes and asks one question. Under ten? In you go. Not under ten? Over there to the big pool. He does not remember anybody and does not compare anybody with anybody else. One child, one question, one answer. Then the next one.</p>
<p><code>WHERE</code> works exactly like this. For each row it asks the condition that you have written. If the answer is true, the row goes through. In all other cases it stays outside.</p>
{pk('sqwhere')}
<p>Go through it with <code>price &lt; 300</code> row by row and say aloud beforehand whether the row will turn green or red. Then switch to <code>customers</code> and type <code>city = 'Pune'</code>. Watch Arjun, whose town is unknown. The answer for him is neither yes nor no, and nevertheless he stays outside. The attendant only lets in those of whom he knows that they may.</p>
{table(['Operator', 'Meaning', 'Example'], [
    ['<code>=</code>', 'equal to', "<code>city = 'Pune'</code>"],
    ['<code>&lt;&gt;</code> or <code>!=</code>', 'not equal to', "<code>status &lt;&gt; 'cancelled'</code>"],
    ['<code>&lt; &lt;= &gt; &gt;=</code>', 'smaller, bigger', '<code>price &gt;= 500</code>'],
    ['<code>BETWEEN a AND b</code>', 'from a to b, both ends included', '<code>price BETWEEN 100 AND 300</code>'],
    ['<code>IN (...)</code>', 'equal to any value in the list', "<code>category IN ('Sports', 'Kitchen')</code>"],
    ['<code>IS NULL</code>', 'the value is missing', '<code>email IS NULL</code>']])}
<h3>From here to there, with both ends</h3>
{K.sql('w1', """SELECT name, price, stock
FROM products
WHERE price BETWEEN 100 AND 300;""", title='Products from Rs 100 to Rs 300', notes={3: 'BETWEEN includes both ends, so a price of exactly 100 or 300 would count.'})}
<p><code>BETWEEN 100 AND 300</code> includes both ends. If a product cost exactly 100, it would be there. In everyday speech this is not so clear. &ldquo;Between Monday and Friday&rdquo; with or without Friday? In SQL it is laid down.</p>
<p>With dates that also have a time there is a trap. <code>BETWEEN '2025-06-01' AND '2025-06-30'</code> does not find an order from 30 June at 3 in the afternoon, because <code>2025-06-30 15:00</code> comes after <code>2025-06-30</code>. Therefore experienced people write: from the first inclusive up to the first of the next month exclusive, <code>&gt;= '2025-06-01' AND &lt; '2025-07-01'</code>. This is always right, also in February.</p>
{note("Text comparisons are exact in SQLite with = : 'pune' is not equal to 'Pune'. Dates stored as text in the ISO form YYYY-MM-DD sort and compare correctly as text.", 'tip')}
<h3>Why the way of writing the date is so important</h3>
<p>In our table dates are written as <code>2025-06-01</code>, year first. This has a good reason. When texts are compared, it is done from left to right, letter by letter. With the year at the front, then the month, then the day, the alphabetical order is at the same time the temporal one. With <code>01.06.2025</code> it would not be. There the first of December would come before the second of January. Sort your holiday photographs by a file name of this kind once and you will never forget it.</p>
{K.lab('l-pune', 'e', 'Customers from Pune', 'Show the <code>name</code> of every customer who lives in Pune.', "SELECT name FROM customers WHERE city = 'Pune';", hint="city = 'Pune' with single quotes.", why='WHERE keeps the rows where the test is true.')}
<h3>Testing at the edges</h3>
<p>When a carpenter has built a door, she does not open it in the middle. She checks whether it closes at the top and at the bottom. With conditions the mistakes also sit at the edges.</p>
<p>&ldquo;From 300 rupees there is free delivery.&rdquo; Is a product at exactly 300 included? In the language of the shop yes, &ldquo;from&rdquo; includes it. So <code>&gt;= 300</code>. &ldquo;Under 18&rdquo; does not include the 18, so <code>&lt; 18</code>. &ldquo;Up to 5 pieces&rdquo; includes the 5. &ldquo;More than 5&rdquo; does not. Read the sentence and imagine somebody who stands exactly on the border. This one person decides about the equals sign.</p>
<p>Get used to trying out three values for each limit: one just below, one exactly on it, one just above. For 300 that is 299, 300 and 301. If you have no such product, simply calculate without a table: <code>SELECT 299 &gt;= 300, 300 &gt;= 300, 301 &gt;= 300</code>. Three answers in one second, 0, 1 and 1, and the question is settled.</p>
''', kw=['WHERE', 'filter', 'comparison', 'BETWEEN', 'IN', 'not equal', 'condition'])
K.talk('where', '''WHERE is the filter of SQL. The database takes each row, tests it with your condition, keeps it when the answer is true, and drops it
otherwise. You can compare with equals, not equals, smaller and bigger. BETWEEN checks a range and includes both ends, so between one
hundred and three hundred includes three hundred. IN checks against a short list of values, which is shorter than writing many equals
signs joined by OR. Text must match exactly, including capital letters. Dates written as year, month, day compare correctly as text,
which is why the sample shop stores them that way. Think of a security guard at a gate checking every person against one rule.''')

K.lesson('logic', 'AND, OR, NOT and brackets', f'''
<h3>Grandmother&rsquo;s instructions</h3>
<p>&ldquo;Bring milk and bread or cake.&rdquo; Three grandchildren hear the same sentence. One brings milk and bread. One brings milk and cake. The third brings only a cake and says that grandmother had said so. They are all right, because the sentence is ambiguous. If grandmother could draw brackets in the air, it would be clear: milk and (bread or cake).</p>
<p>Real questions have several conditions. With AND both have to be right. With OR one is enough. NOT turns the answer round.</p>
{table(['A', 'B', 'A AND B', 'A OR B', 'NOT A'], [
    ['true', 'true', 'true', 'true', 'false'],
    ['true', 'false', 'false', 'true', 'false'],
    ['false', 'true', 'false', 'true', 'true'],
    ['false', 'false', 'false', 'false', 'true']])}
<p>The table is the entire theory. Pay attention to the second row under OR: one true is sufficient. In everyday language &ldquo;or&rdquo; often means &ldquo;either, or&rdquo;. &ldquo;Tea or coffee?&rdquo; Nobody expects both. In SQL both at the same time is also all right.</p>
<h3>Who goes first</h3>
<p>SQL has a rule for grandmother&rsquo;s sentence: <code>AND</code> is stronger than <code>OR</code> and is bound together first, just as times comes before plus.</p>
{K.sql('prec', """-- Without brackets: AND binds first
SELECT name, category, price
FROM products
WHERE category = 'Sports' OR category = 'Kitchen' AND price < 300;

-- With brackets: what we usually mean
SELECT name, category, price
FROM products
WHERE (category = 'Sports' OR category = 'Kitchen') AND price < 300;""", title='Brackets change the answer', notes={4: 'Read as Sports OR (Kitchen AND under 300). The Football at 850 sneaks in.', 9: 'Now the price test applies to both categories.'})}
<p>Compare the two results. In the first the football has got in, although it costs 850. In the second it is not there. The query was not broken. It answered precisely the question which stood there, and it was a different one from the one that was meant.</p>
{steps('Read the first query the way SQLite does', [
    'AND binds tighter than OR, so the condition is Sports OR (Kitchen AND price &lt; 300).',
    'Every Sports product passes, whatever its price: Cricket ball and Football.',
    'Kitchen products pass only under 300: Water bottle at 250 passes, Lunch box at 399 fails.',
    eq('With brackets the price rule covers both, so only Cricket ball and Water bottle remain')])}
<p>These are the most unpleasant mistakes of all. There is no red message. There is a neat table, and it looks plausible. Only somebody who knows the shop notices that a football has no business there.</p>
{note('When AND and OR appear together, add brackets even if you know the rule. The next reader may not.', 'warn')}
<h3>Three times OR becomes IN</h3>
<p>If you write <code>category = 'Sports' OR category = 'Kitchen' OR category = 'Stationery'</code>, there is a shorter form: <code>category IN ('Sports', 'Kitchen', 'Stationery')</code>. It is like a guest list at the door. In addition the problem with the brackets disappears, because there is only one condition left.</p>
<p>A frequent mistake by beginners is <code>category = 'Sports' OR 'Kitchen'</code>. This sounds right in English. But SQL sees two conditions there, and the second is only the word <code>'Kitchen'</code>, which is neither true nor false. In SQLite the query then silently brings back only the sports items, and in PostgreSQL there is an error message. Each part of an <code>OR</code> must be a complete question.</p>
{K.lab('l-andor', 'm', 'Cheap stationery or any sports item', 'Show the <code>name</code> of products that are either Stationery costing under 100, or in the Sports category.', "SELECT name FROM products WHERE (category = 'Stationery' AND price < 100) OR category = 'Sports';", hint='Group the two Stationery tests in brackets, then OR the Sports test.', why='Brackets make the meaning clear: (Stationery and cheap) or Sports.')}
<h3>Turning a sentence round</h3>
<p>&ldquo;I do not want anything that costs more than 300 and is in stock.&rdquo; What remains? Many people now write: at most 300 and not in stock. That is wrong, and one can see why with a sentence from daily life.</p>
<p>The opposite of &ldquo;it is raining and it is cold&rdquo; is not &ldquo;it is not raining and it is not cold&rdquo;. It is enough if one of the two is not true. On a cold but dry day the sentence &ldquo;it is raining and it is cold&rdquo; is already wrong. So the opposite is: it is not raining or it is not cold.</p>
<p>When turning round, each part turns, and <code>AND</code> becomes <code>OR</code>. The other way round <code>OR</code> becomes <code>AND</code>. This was written down by Augustus De Morgan in the 19th century, and the rule bears his name. In our shop there are three products that cost more than 300 and are in stock. <code>NOT (price &gt; 300 AND stock &gt; 0)</code> brings back the other seven, and <code>price &lt;= 300 OR stock = 0</code> brings back the same seven. The lunch box for 399 is among them, because none are left.</p>
<p>If you are not sure, write <code>NOT</code> with brackets around the whole thing. This is always right and needs no turning round. Only make it prettier when the two results match.</p>
''', kw=['AND', 'OR', 'NOT', 'precedence', 'brackets', 'truth table', 'operator precedence'])
K.talk('logic', '''Real questions often need more than one test. AND means both tests must be true, OR means at least one must be true, and NOT flips true
into false. Here is the trap. SQL does AND before OR, the same way maths does multiplication before addition. So category equals sports
OR category equals kitchen AND price below three hundred really means sports items of any price, plus cheap kitchen items. That is why
the football at eight hundred and fifty sneaks into the first answer. Brackets fix it. Whenever AND and OR meet in one condition, add
brackets so every reader sees the same meaning. Think of brackets in maths, two plus three times four is fourteen, not twenty.''')

K.lesson('patterns', 'LIKE, GLOB and IS NULL', f'''
<h3>&ldquo;Something with box at the end&rdquo;</h3>
<p>You are standing in a shop, and the word will not come to you. &ldquo;I need that thing. It ends with box. For sandwiches.&rdquo; The assistant understands you anyway, because she searches with a pattern: anything at all in front, &ldquo;box&rdquo; at the end.</p>
<p><code>LIKE</code> can do this. There are two signs. <code>%</code> stands for anything, no matter how long, even for nothing at all. <code>_</code> stands for exactly one character. This is all there is to learn.</p>
{pk('sqlike')}
<p>Begin with <code>%box%</code> and go through the names. Then try <code>box%</code>, without the first percent sign. Suddenly nothing is found any more, because no product begins with box. Then press the button for random patterns a few times and guess before the animation shows it.</p>
{table(['Pattern', 'Matches', 'Does not match'], [
    ["<code>'P%'</code>", 'Pencil box, Phone charger', 'Notebook'],
    ["<code>'%box'</code>", 'Pencil box, Lunch box', 'Boxing gloves (box is not at the end)'],
    ["<code>'_o%'</code>", 'Notebook, Football (o is the second letter)', 'Pencil box'],
    ["<code>'%a_e%'</code>", 'Water bottle (a, any letter, e)', 'Cricket ball']])}
{note('In SQLite, LIKE ignores the difference between capital and small letters for plain English letters. GLOB is the case sensitive cousin and uses * and ? instead of % and _. PostgreSQL LIKE is case sensitive, and it has ILIKE for case insensitive matching.', 'exam')}
<h3>Searching for a percent sign</h3>
<p>What if somebody is really looking for &ldquo;50% off&rdquo;? The percent sign then has to be marked as an ordinary character. For this one agrees on a sign for it, <code>LIKE '%50!% off%' ESCAPE '!'</code>. Everything after the exclamation mark is meant literally. One needs this seldom, but whoever builds a search field for others should think of it. Otherwise a search for <code>%</code> will find the whole shop.</p>
<h3>Asking for what is missing</h3>
<p>Suppose somebody asks you: &ldquo;Is the unknown number of marbles in this bag equal to the unknown number in that one?&rdquo; The only honest answer is &ldquo;I do not know&rdquo;. Not yes, and not no.</p>
<p>SQL is honest in the same way. <code>email = NULL</code> asks: &ldquo;Is this equal to something unknown?&rdquo; The answer is always unknown, and the attendant only lets &ldquo;true&rdquo; through. Therefore this query never finds anything, not even the rows in which the email is really missing.</p>
{K.sql('isnull', """SELECT name, email
FROM customers
WHERE email IS NULL;

SELECT name, email
FROM customers
WHERE email = NULL;""", title='IS NULL works, = NULL finds nothing', notes={3: 'IS NULL is true when the value is missing.', 7: 'This compares with unknown, the answer is unknown, so no row passes.'})}
<p>The first finds Kabir and Vikram. The second finds nobody, and there is no error message. For missing things there is a question of its own, <code>IS NULL</code>, and its counterpart, <code>IS NOT NULL</code>. This mistake is made by absolutely everybody once. You have now read it before making it.</p>
{K.lab('l-like', 'm', 'Products with a two word name', "Show the <code>name</code> of products whose name contains a space.", "SELECT name FROM products WHERE name LIKE '% %';", hint="A space between two % signs.", why="'% %' means anything, a space, anything.")}
<h3>Capital letters and invisible blanks</h3>
<p><code>city = 'pune'</code> finds nobody in our shop. <code>city LIKE 'pune'</code> finds two. In SQLite <code>=</code> compares each letter exactly, and <code>LIKE</code> does not distinguish between capital and small letters in English. In other systems it is different again, and chapter 8.4 shows how.</p>
<p>The nastier brother is the blank. <code>'Pune'</code> and <code>'Pune '</code> look the same on the screen. Somebody pressed the space bar when typing, and now this customer is missing from every evaluation for Pune. If a row that must be there is missing, look at the length: <code>length(city)</code>. If it says 5 for Pune, you have found the culprit. How one cuts it off is shown in the next chapter.</p>
<p>In a search field for people it is a good idea to be generous. A person who types &ldquo;headphone&rdquo; wants to see &ldquo;Headphones&rdquo;. So make both sides small and put a percent sign on both ends. In an evaluation for the tax office on the other hand be strict. The same tool, two purposes, and it is worth thinking about which one you have in front of you.</p>
''', kw=['LIKE', 'wildcard', '%', '_', 'GLOB', 'ILIKE', 'case sensitive', 'IS NULL', 'IS NOT NULL'])
K.talk('patterns', '''LIKE finds values that match a pattern. The percent sign stands for any number of characters, even zero, and the underscore stands
for exactly one character. So P percent finds every name starting with P, and percent box finds every name ending with box. In SQLite,
LIKE ignores upper and lower case for plain English letters, while GLOB is case sensitive and uses star and question mark instead.
PostgreSQL is the other way round, its LIKE is case sensitive and ILIKE ignores case. Missing values need IS NULL. Writing equals NULL
finds nothing at all, because comparing with an unknown gives unknown. Think of LIKE as a crossword clue with blank squares.''')

K.lesson('order', 'ORDER BY: sorting the result', f'''
<h3>The class photograph</h3>
<p>&ldquo;Please line up by height.&rdquo; Everybody looks to the left and to the right, and after a minute the row is right. Two children are exactly the same height. Who stands in front? Nobody has said, so it happens by chance, and in next year&rsquo;s photograph it may be the other way round.</p>
<p><code>ORDER BY</code> lines up the rows. <code>ASC</code> means small to large and is the default. <code>DESC</code> means large to small. And for the two who are equally tall you give a second rule: &ldquo;if equal, by name&rdquo;.</p>
{pk('sqorder')}
<p>Sort by <code>category</code> and look at what happens inside a category. The order there comes from the table and was not promised to you. The animation says it itself: ties keep no promised order unless you add a second column.</p>
{K.sql('order2', """SELECT name, category, price
FROM products
ORDER BY category ASC, price DESC;""", title='Sort by category, then by price inside each category', notes={3: 'Rows are grouped A to Z by category. Inside one category the most expensive comes first.'})}
<p>First the categories from A to Z. Within a category the most expensive at the top. Note that each column has its own direction. <code>ORDER BY category, price DESC</code> sorts only the price downwards and not both.</p>
{table(['Rule', 'In SQLite'], [
    ['Where do NULLs go in ASC order', 'First, because SQLite treats NULL as smaller than every other value'],
    ['Choose yourself', '<code>ORDER BY city NULLS LAST</code> (supported since SQLite 3.30.0, also in PostgreSQL and Oracle)'],
    ['Sort by an alias', '<code>SELECT price * stock AS v ... ORDER BY v DESC</code> works'],
    ['Sort by position', '<code>ORDER BY 2</code> means the 2nd column of the SELECT list, allowed but hard to read'],
    ['Text order', 'By character codes (BINARY collation): capital letters come before small ones. <code>COLLATE NOCASE</code> ignores case for English letters']])}
<h3>Where do the unknown ones stand</h3>
{K.sql('nulls', """SELECT name, city
FROM customers
ORDER BY city NULLS LAST, name;""", title='Missing cities at the end', notes={3: 'Without NULLS LAST, Arjun (no city) would be first.'})}
<p>A child was ill on the day of the photograph. Nobody knows how tall it is. SQLite puts such rows at the front, PostgreSQL at the end. If it matters to you, say it: <code>NULLS LAST</code>. Then Arjun stands at the back, no matter which engine is working.</p>
{scene('the cricket points table', '<p>A league table sorts teams by points, highest first. Two teams on equal points are split by net run rate. In SQL that is <code>ORDER BY points DESC, net_run_rate DESC</code>. The second column only matters when the first one ties.</p>')}
<h3>Without ORDER BY there is no order</h3>
<p>This is the sentence from this chapter that is most often forgotten. If you do not write <code>ORDER BY</code>, the database may return the rows however it likes. Usually it is the order in which they were entered, and precisely for this reason one gets used to it. Then somebody adds an index, or the table becomes larger, and one morning everything is mixed up. The database has not broken anything. It had never promised it.</p>
{K.lab('l-sort', 'm', 'Newest customers first', 'Show <code>name</code> and <code>joined</code> for every customer, newest join date first.', 'SELECT name, joined FROM customers ORDER BY joined DESC;', hint='Dates in YYYY-MM-DD form sort correctly as text. Use DESC.', why='DESC puts the biggest date, the newest, first.', ordered=True)}
''', kw=['ORDER BY', 'ASC', 'DESC', 'NULLS FIRST', 'NULLS LAST', 'collation', 'NOCASE', 'multiple sort keys'])
K.talk('order', '''ORDER BY sorts your result. ASC, which is the default, puts small values first, and DESC puts big values first. You can list several
columns, and each later column only breaks ties in the earlier ones, just like a cricket points table that sorts by points and then by
net run rate. In SQLite, NULL counts as smaller than everything, so missing values come first in ascending order. Since SQLite version
three point thirty you can write NULLS LAST to move them to the end. Text sorts by character codes, so capital letters come before small
letters unless you ask for COLLATE NOCASE. Think of lining up children by height and then by name when two are the same height.''')

K.lesson('levels', 'From intuition to research', f'''
<h3>From the sieve to three-valued logic</h3>
{ladder(
    '<p>WHERE is a sieve that keeps the rows you want, and ORDER BY lines them up neatly.</p>',
    '<p>WHERE runs before SELECT and ORDER BY runs after it. That is why WHERE cannot use a column alias from the SELECT list but ORDER BY can.</p>',
    '<p>A WHERE condition is selection (σ) in relational algebra. The planner can use an index when a condition compares a column directly with a value, such as <code>price &lt; 300</code>. Wrapping the column in a function, such as <code>lower(name) = ...</code>, usually stops a plain index from being used.</p>',
    '<p>Optimizers estimate how many rows each condition keeps (its selectivity) from statistics such as histograms, then order the work so the most selective, cheapest tests run first. Bad estimates are a top cause of slow queries in real systems.</p>')}
{deep('LIKE and indexes', "<p>A pattern that starts with a fixed prefix, such as 'Pen%', can use an index in many engines, because the matching values sit together in sorted order. A pattern that starts with %, such as '%box', must check every row. Full text search features exist for searching words inside long text.</p>")}
<h3>A second example: the lost property office of Turku</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Turku in Finland there is a lost property office for buses and boats. Every day about thirty things come in. Pirkko and Aki enter them: what, colour, line, date, where it is lying.</p>
<p>On a Monday a man rings up. He has lost his umbrella, last week, on line 1 or line 18, and it is black. Aki writes: colour black and line 1 or line 18. He gets 214 hits. Among them there are mittens, a drum and a pair of crutches. Pirkko looks over his shoulder. &ldquo;You have found all the black things on line 1, and everything from line 18.&rdquo; He puts brackets round the two lines, adds the umbrella and the week, and there are three left.</p>
<p>None of the three is the right one. &ldquo;What did you write for &rsquo;umbrella&rsquo;?&rdquo; asks Pirkko. In the table there are <code>umbrella</code>, <code>Umbrella, small</code>, <code>folding umbrella</code> and once <code>umbrela</code>. With <code>LIKE '%umbrel%'</code> there are nine. In the seventh stands in the column for notes: &ldquo;wooden handle, initials&rdquo;. The man almost shouts for joy.</p>
<p>In the afternoon they want to clear out. Everything that has been lying there for longer than three months goes to charity. Aki writes <code>WHERE found &lt; '2026-06-01'</code>. Pirkko asks him to sort before anything is taken away. At the top stand eleven things without a date, among them a wedding ring. They would not have been found by the condition, because an unknown date is not smaller than anything. &ldquo;Then they will lie here for ever,&rdquo; says Aki. They now have a query of their own for them: <code>WHERE found IS NULL</code>, every Friday.</p>
<p>The ring belongs to a woman from Naantali. She had taken it off while knitting on the boat.</p>
<h3>Writing down conditions so that others can read them</h3>
<p>A <code>WHERE</code> with six conditions in one line is a wall. The same six one below the other, each with its <code>AND</code> at the beginning of the line, are a list. You can go down with your finger and tick them off.</p>
<p>There is a practical advantage as well. When trying things out you want to switch off one condition for a moment. If each stands in its own line, you put two hyphens in front of it. <code>--</code> means that the rest of the line is a remark and does not count. This way you find out within a minute which of the six is responsible for the missing row: switch off one after the other and see when it comes back.</p>
<p>Remarks are also there for explaining. <code>-- test customers have ids below 100</code> next to the condition <code>id &gt;= 100</code> saves the next person half a day. Without this remark the 100 looks like a mistake, and one day somebody will remove it with the best intentions.</p>
<h3>A wrong belief: if no error comes, the query is right</h3>
<p>SQL only checks whether your sentence is grammatically correct. Whether it asks what you mean it cannot know. A missing bracket, an <code>= NULL</code>, a wrong end of the month: all of these give clean tables with wrong contents.</p>
<p>So get used to a small check. Count beforehand by hand for a tiny part what must come out. Look at whether something is there that has no business there. And turn the condition round once: if the query finds 6 out of 10 and its opposite finds only 3, then there is one of which you know nothing, and it is almost always a NULL.</p>
<h3>What you should take with you</h3>
<ul><li><code>WHERE</code> asks each row the same question and only lets &ldquo;true&rdquo; through.</li><li><code>BETWEEN</code> includes both ends. With times it is better to use &ldquo;from&rdquo; and &ldquo;before&rdquo;.</li><li><code>AND</code> comes before <code>OR</code>. Always put brackets.</li><li><code>IN</code> is a guest list and shorter than many <code>OR</code>s.</li><li><code>%</code> stands for anything, <code>_</code> for exactly one character.</li><li>What is missing one finds only with <code>IS NULL</code>.</li><li>Without <code>ORDER BY</code> no order is promised.</li></ul>
<p>Something for today: find all products between 100 and 900 rupees that are not in the category Sports, the most expensive at the top. Then write the opposite and check whether the two together give ten.</p>
''', kw=['logical order', 'selection', 'sargable', 'selectivity', 'histogram', 'index'])
K.talk('levels', '''Let us climb the ladder once more. At the bottom, WHERE is a sieve and ORDER BY lines rows up. At college level, WHERE runs before the
select list and ORDER BY runs after it, which is why ORDER BY can use an alias but WHERE cannot. At masters level, WHERE is selection
in relational algebra, and a plain comparison on a column lets the planner use an index, while wrapping the column in a function often
stops that. At research level, optimizers guess how many rows each test keeps, using statistics, and a bad guess makes a query slow.
Think of a cook who checks the cheapest test first, like looking at the colour of a mango before cutting it open.''')

K.quiz('e', 'Which rows does WHERE keep?', ['Rows where the condition is true', 'Rows where it is false', 'Rows where it is NULL', 'All rows'], 0, 'True only.', 'False and unknown rows are dropped.')
K.quiz('e', 'Does BETWEEN 100 AND 300 include 300?', ['Yes', 'No', 'Only for whole numbers', 'Only in MySQL'], 0, 'Both ends.', 'BETWEEN includes both end values.')
K.quiz('e', 'Which finds customers with no email?', ['email = NULL', 'email IS NULL', "email = ''", 'email == NULL'], 1, 'IS.', 'Only IS NULL tests for a missing value.')
K.quiz('e', 'Which keyword sorts biggest first?', ['ASC', 'DESC', 'UP', 'DOWN'], 1, 'Descending.', 'DESC means descending.')
K.quiz('m', 'Which is evaluated first without brackets?', ['OR', 'AND', 'Left to right always', 'NOT never'], 1, 'Like × before +.', 'AND binds tighter than OR.')
K.quiz('m', "What does '_a%' match?", ['Names starting with a', 'Names whose second letter is a', 'Names ending with a', 'Names with exactly 2 letters'], 1, 'One character, then a.', '_ is one character, then a, then anything.')
K.quiz('m', 'In SQLite ascending order, where do NULLs go?', ['First', 'Last', 'They are removed', 'Random'], 0, 'Smallest.', 'SQLite treats NULL as smaller than any value.')
K.quiz('m', "category IN ('Sports', 'Kitchen') is the same as", ["category = 'Sports' AND category = 'Kitchen'", "category = 'Sports' OR category = 'Kitchen'", "category LIKE 'Sports%Kitchen'", 'NOT category'], 1, 'Any of.', 'IN is a short form of several ORs.')
K.quiz('h', 'ORDER BY category, price DESC sorts price descending', ['For the whole table', 'Inside each category', 'Only for NULLs', 'Never, DESC applies to category'], 1, 'Tie breaker.', 'DESC applies only to price, which breaks ties within a category.')
K.quiz('h', 'Which pattern matching is case sensitive in SQLite by default?', ['LIKE', 'GLOB', 'Both', 'Neither'], 1, 'Unix style.', 'GLOB is case sensitive, LIKE is not for ASCII letters.')
K.quiz('x', 'Why can ORDER BY use a SELECT alias while WHERE cannot?', ['A rule of SQLite only', 'WHERE runs before SELECT, ORDER BY after it', 'Aliases need quotes', 'WHERE is faster'], 1, 'Logical order.', 'The alias does not exist yet when WHERE runs.')

c_between = value('shop', 'SELECT count(*) FROM products WHERE price BETWEEN 100 AND 300')
c_noprec = value('shop', "SELECT count(*) FROM products WHERE category = 'Sports' OR category = 'Kitchen' AND price < 300")
c_prec = value('shop', "SELECT count(*) FROM products WHERE (category = 'Sports' OR category = 'Kitchen') AND price < 300")
K.calc('e', 'How many products cost from 100 to 300, both included?', str(c_between), 'BETWEEN includes both ends.',
       ['Prices: 120, 60, 250, 399, 1499, 699, 180, 850, 1250, 95.', 'In range: 120, 250, 180.', eq(f'{c_between} products')], check=c_between)
K.calc('e', 'How many customers live in Delhi?', str(value('shop', "SELECT count(*) FROM customers WHERE city = 'Delhi'")), "city = 'Delhi'.",
       ['Read the city column.', 'Ravi and Nisha live in Delhi.', eq('2 customers')], check=value('shop', "SELECT count(*) FROM customers WHERE city = 'Delhi'"))
K.calc('m', "How many rows does WHERE category = 'Sports' OR category = 'Kitchen' AND price < 300 keep?", str(c_noprec), 'AND first.',
       ['It means Sports OR (Kitchen AND price &lt; 300).', 'Sports: Cricket ball, Football. Cheap Kitchen: Water bottle.', eq(f'{c_noprec} rows')], check=c_noprec)
K.calc('m', 'And with brackets, (Sports OR Kitchen) AND price &lt; 300?', str(c_prec), 'Price applies to both.',
       ['Sports under 300: Cricket ball.', 'Kitchen under 300: Water bottle.', eq(f'{c_prec} rows')], check=c_prec)
K.calc('m', "How many product names match LIKE '%o%'? (LIKE ignores case)", str(value('shop', "SELECT count(*) FROM products WHERE name LIKE '%o%'")), 'Any o anywhere.',
       ['Check each name for the letter o.', 'Pencil box, Notebook, Water bottle, Lunch box, Headphones, Phone charger, Football, Geometry set.', eq(f'{value("shop", "SELECT count(*) FROM products WHERE name LIKE %s" % repr("%o%"))} names')], check=value('shop', "SELECT count(*) FROM products WHERE name LIKE '%o%'"))
K.calc('m', 'How many orders are not delivered? Use status &lt;&gt; delivered.', str(value('shop', "SELECT count(*) FROM orders WHERE status <> 'delivered'")), 'Count the rest.',
       ['There are 10 orders.', f'{value("shop", "SELECT count(*) FROM orders WHERE status = %s" % repr("delivered"))} are delivered.', eq(f'10 − {value("shop", "SELECT count(*) FROM orders WHERE status = %s" % repr("delivered"))} = {value("shop", "SELECT count(*) FROM orders WHERE status <> %s" % repr("delivered"))}')], check=value('shop', "SELECT count(*) FROM orders WHERE status <> 'delivered'"))
K.calc('h', 'How many rows does WHERE email = NULL return?', '0', 'Comparing with unknown.',
       ['email = NULL gives NULL for every row.', 'WHERE keeps only true rows.', eq('0 rows')], check=value('shop', 'SELECT count(*) FROM customers WHERE email = NULL'))
K.calc('h', 'Products with stock 0 or price over 1000: how many rows?', str(value('shop', 'SELECT count(*) FROM products WHERE stock = 0 OR price > 1000')), 'Either test.',
       ['Stock 0: Lunch box, Desk lamp.', 'Price over 1000: Headphones, Desk lamp.', eq('Desk lamp counts once: 3 rows')], check=value('shop', 'SELECT count(*) FROM products WHERE stock = 0 OR price > 1000'))

K.must('WHERE', 'Tests every row and keeps only rows where the condition is true. False and unknown rows are dropped.')
K.must('Precedence', 'NOT, then AND, then OR. Add brackets whenever AND and OR are mixed.')
K.must('Ranges and lists', 'BETWEEN a AND b includes both ends. IN (...) is a short form of several ORs.')
K.must('Patterns', 'LIKE: % any run, _ one character, case insensitive for ASCII in SQLite. GLOB is case sensitive.')
K.must('NULL tests', 'Use IS NULL and IS NOT NULL. = NULL never matches.')
K.must('ORDER BY', 'ASC default, DESC for big first, later columns break ties. NULLs sort first in SQLite, NULLS LAST moves them.')

T = K.topic(
    slug='sql-where', topic='sql-where', step=(1, 'Start here', 'sql-start', 'What a database is, tables and keys, what SQL is, and your first queries, filters and sorting.', 'Beginner'),
    title='Filtering and sorting: WHERE and ORDER BY', short='WHERE and ORDER BY', badge='1.3', minutes=40, added='2026-11-23',
    lead='Keep only the rows you need with WHERE, combine tests with AND, OR and brackets, match patterns with LIKE, find missing values, and sort results the way a scoreboard does.',
    desc='WHERE and comparison operators, BETWEEN and IN, AND, OR, NOT and precedence, LIKE, GLOB, IS NULL, ORDER BY with several columns, NULLS FIRST and LAST and collations.',
    summary='WHERE and comparisons, AND OR NOT with brackets, LIKE patterns, IS NULL and ORDER BY.',
    keywords=['WHERE', 'AND', 'OR', 'BETWEEN', 'IN', 'LIKE', 'IS NULL', 'ORDER BY', 'NULLS LAST'],
    recap='<p>WHERE keeps the rows where a test is true, brackets make AND and OR mean what you want, LIKE matches patterns, IS NULL finds gaps, and ORDER BY sorts.</p>')
