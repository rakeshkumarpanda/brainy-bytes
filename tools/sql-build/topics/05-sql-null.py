# Chapter 2.2: NULL and three valued logic. Sources: sqlite.org nulls.html and lang_expr.html (operators give NULL
# when an operand is NULL, AND false wins, OR true wins, IS and IS NOT never give NULL, IS DISTINCT FROM, IN with
# NULL, CASE treats NULL as untrue), lang_aggfunc.html (aggregates skip NULL, count(*) counts rows),
# datatype3.html (NULL sorts first). ISO SQL three valued logic.
from cvkit import fx, fxs, ladder, scene, note, deep, table, steps, eq
from sqlkit import SKit, pk, value, grid

K = SKit()

K.lesson('unknown', 'NULL means unknown', f'''
<h3>The sealed envelope</h3>
<p>On the table lies a sealed envelope. In it is a slip with a number. Somebody asks you: &ldquo;What do you get if you add five to it?&rdquo; You cannot say. &ldquo;What do you get if you double it?&rdquo; You cannot say. &ldquo;Is it the same number as in the other envelope over there?&rdquo; You cannot say that either, even though both look exactly alike.</p>
<p>This envelope is <code>NULL</code>. It does not mean zero. It does not mean empty. It means: there is something to know here, and we do not know it. Whoever has understood the envelope has understood this chapter. All the strange things that now follow are only the consequences of honestly saying &ldquo;I do not know&rdquo;.</p>
{K.sql('arith', """SELECT 5 + NULL      AS plus,
       NULL * 0      AS times_zero,
       'Hi ' || NULL AS joined,
       NULL = NULL   AS equal,
       NULL IS NULL  AS is_null;""", db='', title='Almost everything with NULL becomes NULL', notes={2: 'Even zero times unknown is unknown in SQL.', 4: 'Two unknowns are not known to be equal.', 5: 'IS NULL is the one test that answers yes or no.'})}
<p>Go through the five columns.</p>
<ul><li>Five plus an unknown number is unknown.</li><li>An unknown number times zero. In mathematics you would say zero. SQL is stubborn and says: unknown remains unknown.</li><li>&ldquo;Hi &rdquo; with an unknown name after it. Unknown. This is why an entire letter can disappear because a single middle name is missing.</li><li>Is one unknown number equal to another one? Unknown.</li><li>Is it an unknown one? Yes. This is the only question to which there is a clear answer.</li></ul>
{table(['Value', 'Means', 'length() of it'], [
    ['<code>NULL</code>', 'unknown or missing', 'NULL'],
    ["<code>''</code>", 'a known, empty piece of text', '0'],
    ['<code>0</code>', 'the known number zero', '1 (the text 0)']])}
<h3>Three things that look alike</h3>
<p>Imagine that a doctor&rsquo;s assistant fills in the column &ldquo;number of cigarettes per day&rdquo;. A 0 means: I asked, and the person does not smoke. An empty text means: somebody has gone over it with the space bar. NULL means: I forgot to ask. For the doctor these are three completely different pieces of information. If the program turns all of them into a 0, the statistics will say that the patients are remarkably healthy.</p>
<p>So when you design a table, think about it for each column: can it be unknown? If not, forbid it with <code>NOT NULL</code>. If it can, then allow it, and do not invent a substitute such as 0 or &ldquo;n/a&rdquo;.</p>
{K.lab('l-noemail', 'e', 'Who has no email', 'Show the <code>name</code> of every customer whose <code>email</code> is missing.', 'SELECT name FROM customers WHERE email IS NULL;', hint='IS NULL, not = NULL.', why='Only IS NULL can find a missing value.')}
{note("Oracle treats an empty string '' as NULL. SQLite, PostgreSQL, MySQL and SQL Server keep them different. This is a common surprise when moving data between engines.", 'exam')}
<h3>Where the gaps come from</h3>
<p>Before you decide what to do with a gap, ask where it comes from. There are only a handful of reasons, and each wants to be treated differently.</p>
<ul><li>Nobody asked. The date of birth was not on the old form. One can ask later.</li><li>Not yet. The date of return is missing because the book is still out. This gap is a piece of information, and it closes by itself.</li><li>Does not apply. The name of the spouse with somebody who is not married. There will never be anything there.</li><li>Not wanted. Somebody did not want to state their income. One should respect that and not guess.</li><li>Lost. When copying from another system a column was not taken along. This is a mistake that has to be repaired.</li></ul>
<p>And there is a sixth reason that has nothing to do with the data at all. With a <code>LEFT JOIN</code>, which you will get to know in chapter 3.2, gaps arise by themselves wherever there is no partner. They do not stand in any table. If you see a <code>NULL</code> in a result, first find out whether it is stored there or whether your query has produced it.</p>
<p>If a column contains gaps for two different reasons, add a second column that says which. &ldquo;Telephone: NULL, reason: not wanted&rdquo; prevents somebody from asking for the fifth time.</p>
''', kw=['NULL', 'unknown', 'missing value', 'empty string', 'NULL arithmetic'])
K.talk('unknown', '''NULL is the way SQL says I do not know. If you leave your phone number blank on a form, the database stores NULL, which is not zero and
not an empty piece of text. Because it is unknown, nearly every operation with NULL also gives NULL. Five plus unknown is unknown, and
even zero times unknown is unknown in SQL. Most surprising of all, NULL equals NULL is not true, it is NULL, because two unknown things
are not known to be the same. The only test that gives a clear yes or no is IS NULL. Oracle is special, it treats empty text as NULL,
while other engines keep them apart. Think of two sealed gift boxes, you cannot say they hold the same thing.''')

K.lesson('three', 'Three valued logic: TRUE, FALSE and UNKNOWN', f'''
<h3>The witness who really does not know</h3>
<p>In court there are three answers, and not two. &ldquo;Did you see the man?&rdquo; Yes. No. &ldquo;I do not know.&rdquo; The third one is not a weaker no. Whoever writes it down as a no does the witness an injustice.</p>
<p>SQL has the same three answers: TRUE, FALSE and UNKNOWN. How does one calculate with them? With common sense. Take a party for which you need two people, one who brings the music and one who brings the cake. The cake has been cancelled. Whether the music is coming nobody knows. Will the party take place as planned? Certainly not. One false is enough for an <code>AND</code>, no matter what the rest says.</p>
<p>And now an <code>OR</code>. You get in with a ticket or a pass. You have a ticket in your hand. Whether the pass is still valid you do not know. You get in anyway. One true is enough.</p>
{pk('sqnull')}
<p>Put A to NULL and B to FALSE and look at both tables. With AND a false comes out, with OR a NULL. Then switch B to TRUE. The result turns round. Say before each click what will happen. After five clicks you no longer need the table.</p>
{table(['A', 'B', 'A AND B', 'A OR B'], [
    ['TRUE', 'NULL', 'NULL', 'TRUE'],
    ['FALSE', 'NULL', 'FALSE', 'NULL'],
    ['NULL', 'NULL', 'NULL', 'NULL']])}
<h3>Where the rows disappear</h3>
<p>The attendant from the chapter on <code>WHERE</code> only lets in those of whom he knows that they may. UNKNOWN is not enough for him.</p>
{K.sql('lost', """-- Customers not in Pune?
SELECT name, city FROM customers WHERE city <> 'Pune';

-- Arjun (city NULL) is missing above. Add him back explicitly:
SELECT name, city FROM customers WHERE city <> 'Pune' OR city IS NULL;""", title='The row that vanishes', notes={2: "For Arjun, NULL <> 'Pune' is UNKNOWN, so WHERE drops him.", 5: 'IS NULL catches the unknown city.'})}
<p>The question is &ldquo;who does not live in Pune&rdquo;. Arjun&rsquo;s town is unknown. Does he perhaps live in Pune? It is possible. So SQL cannot say &ldquo;true, he does not live there&rdquo;, and he disappears from the list. No error, no hint. A row is simply missing.</p>
{steps('Why the count does not add up', [
    f"8 customers in total.",
    f"city = 'Pune' keeps {value('shop', "SELECT count(*) FROM customers WHERE city = 'Pune'")} rows (Asha, Kabir).",
    f"city &lt;&gt; 'Pune' keeps {value('shop', "SELECT count(*) FROM customers WHERE city <> 'Pune'")} rows.",
    eq(f"2 + 5 = 7, not 8. Arjun, with a NULL city, is in neither answer")])}
<p>This check from the steps is worth gold. Take a condition and its opposite and add the two up. If the total is smaller than the number of rows, you have found unknown ones. It takes thirty seconds, and it has already saved many reports.</p>
<h3>Whether that is right depends on the question</h3>
<p>The second query fetches Arjun back. Is this better now? It depends on what for. If you are inviting everybody from outside Pune to a video meeting because they have such a long way to come, then you should ask Arjun. If you are paying travel expenses to everybody who does not live in Pune, you should perhaps ring him first. SQL cannot take this decision from you. But it is your job to notice that there is one.</p>
{K.lab('l-notpune', 'm', 'Everyone outside Pune, really', 'Show the <code>name</code> of every customer who does not live in Pune, including customers whose city is unknown.', "SELECT name FROM customers WHERE city <> 'Pune' OR city IS NULL;", hint='Add OR city IS NULL.', why='A NULL city makes the not equal test UNKNOWN, so it needs its own test.')}
<h3>Why NOT does not help</h3>
<p>With a yes, <code>NOT</code> turns the answer into a no. With a no it turns it into a yes. And with &ldquo;I do not know&rdquo;? If you ask the witness &ldquo;Is it true that you did not see the man?&rdquo;, he still does not know. The opposite of not knowing is not knowing.</p>
<p>This is why <code>WHERE NOT (city = 'Pune')</code> does not bring Arjun back either. Five customers come: Ravi, Meera, Sara, Nisha and Vikram. Two live in Pune, that makes seven. The eighth is Arjun, and he is missing in both answers. Many people expect that <code>NOT</code> around a condition gives them &ldquo;all the others&rdquo;. It gives them all those for whom the condition is demonstrably false.</p>
<p>If you really want &ldquo;all the others&rdquo;, there are two ways. Either you name the gap yourself: <code>WHERE city &lt;&gt; 'Pune' OR city IS NULL</code>. Or you ask in such a way that no gap can arise: <code>WHERE (city = 'Pune') IS NOT TRUE</code>. The second reads strangely at first, but it says exactly what is meant: everything for which it is not certain that it is Pune.</p>
''', kw=['three valued logic', 'UNKNOWN', 'truth table', 'AND', 'OR', 'NOT', 'WHERE drops unknown'])
K.talk('three', '''Because of NULL, SQL logic has three answers, true, false and unknown. The rules follow common sense. For AND, if you already know one side
is false, the whole thing is false, no matter what the unknown side is. For OR, if you know one side is true, the whole thing is true.
Everything else with an unknown stays unknown. The rule that bites people is this. WHERE keeps a row only when the test is true. Unknown
is thrown away just like false. So asking for customers not in Pune quietly leaves out Arjun, whose city is unknown, and the two counts add
up to seven instead of eight. Think of a teacher who only lets in students with a yes on their permission slip, a blank slip stays outside.''')

K.lesson('traps', 'NULL traps: NOT IN, aggregates and DISTINCT', f'''
<h3>The guest list with the illegible name</h3>
<p>A bouncer has a list of people who are not allowed in. Three names are on it. Two of them he can read. The third is smudged. Now you come and say your name. &ldquo;You are not number one,&rdquo; he says. &ldquo;You are not number two. Whether you are number three I cannot say.&rdquo; So he does not let you in. Neither you nor anybody else. All evening long the club remains empty.</p>
{K.sql('notin', """SELECT name FROM products WHERE id NOT IN (1, 2);
SELECT name FROM products WHERE id NOT IN (1, 2, NULL);""", title='One NULL empties the whole answer', notes={2: 'id NOT IN (1, 2, NULL) means id &lt;&gt; 1 AND id &lt;&gt; 2 AND id &lt;&gt; NULL. The last part is UNKNOWN, so no row is ever TRUE.'})}
<p>This is exactly what happens with <code>NOT IN</code> as soon as a single NULL is in the list. The first query brings back eight products. In the second there is one more word, and there is nothing left. In the example the NULL is easy to see. In real life the list comes from another table, <code>NOT IN (SELECT customer_id FROM orders)</code>, and somebody made an order without a customer yesterday. Today the report is empty.</p>
<p>The way out is called <code>NOT EXISTS</code>. It asks for each row &ldquo;is there one that fits?&rdquo;, and for an unknown one the answer is simply no. You will get to know it in chapter 3.3.</p>
<h3>The average of what one knows</h3>
<p>A teacher works out the class average. One child was ill and has no mark. Does she count it as a zero? Of course not. She adds up the marks that exist and divides by their number.</p>
{K.sql('agg', """SELECT COUNT(*)      AS all_rows,
       COUNT(score)  AS scores_known,
       AVG(score)    AS average,
       SUM(score) * 1.0 / COUNT(*) AS average_if_null_were_zero
FROM marks;""", db='school', title='COUNT(*) counts rows, COUNT(column) counts known values', notes={1: 'Counts every row, NULL or not.', 2: 'Counts only rows where score is not NULL.', 3: 'AVG divides by the count of known scores, not by every row.'})}
<p>SQL does just that. There are 15 rows but only 14 marks. The average is 79.1. If the missing one were counted as a zero, it would be 73.9. More than five points of difference, because of a single child who had flu.</p>
<p>But the opposite can also be right. If you want to know how many pieces were sold per day and there is no entry for the days without a sale, then the days without an entry are real zeros. <code>AVG(COALESCE(sold, 0))</code> counts them in. Again it is a question of what the missing value means, and again only you know that.</p>
<h3>All unknown ones in one drawer</h3>
<p>When sorting into piles, SQL is suddenly pragmatic. <code>GROUP BY city</code> puts all the unknown ones into one pile, although it had just claimed that one cannot know whether two of them are the same. One could call that inconsistent. The alternative would be a separate pile for each unknown one, and nobody wants to read such a report.</p>
{fxs(fx('Safe NULL comparison', '<code>a IS b</code>, <code>a IS NOT b</code>', 'Like = and &lt;&gt;, but NULL IS NULL is TRUE. Never returns NULL. Standard SQL spells it IS NOT DISTINCT FROM.', key=True),
     fx('Fallback', '<code>COALESCE(x, default)</code>', 'Replace NULL with a value before comparing or adding.'),
     fx('Safe NOT IN', '<code>WHERE NOT EXISTS (...)</code>', 'NOT EXISTS is not fooled by NULLs in the subquery. Chapter 3.3 explains it.'))}
<p>Remember <code>IS NOT DISTINCT FROM</code>, or in SQLite simply <code>IS</code>. It is the comparison that also gives a clear answer for NULL. If you want to know whether something has changed in a row, compare old and new with it. With <code>&lt;&gt;</code> you would overlook precisely those cases in which a telephone number has been added or deleted.</p>
{K.lab('l-countnull', 'm', 'Known and unknown scores', 'From the school database, return one row with two columns: <code>total</code>, the number of rows in <code>marks</code>, and <code>missing</code>, the number of rows whose score is NULL.', 'SELECT COUNT(*) AS total, COUNT(*) - COUNT(score) AS missing FROM marks;', db='school', hint='COUNT(*) minus COUNT(score) counts the NULLs.', why='COUNT(column) skips NULLs, so the difference is the number of NULL scores. SUM(score IS NULL) works too.')}
<h3>Showing gaps to people</h3>
<p>At some point a person sees the result, and <code>NULL</code> is not a word for people. Now you may fill in something, but only for display. <code>COALESCE(city, 'not stated')</code> is honest. <code>COALESCE(price, 0)</code> is a lie, because it claims that something costs nothing.</p>
<p>A good rule is: fill in words, not numbers. A word such as &ldquo;unknown&rdquo; cannot be mistaken for a value, nobody will calculate with it. With a zero somebody will, and the average is then wrong without anyone noticing.</p>
<p>And say how many gaps there are. &ldquo;Average age 41&rdquo; sounds certain. &ldquo;Average age 41, stated by 60 out of 200&rdquo; is a completely different statement. The second line costs you one additional column with <code>COUNT(*)</code> and one with <code>COUNT(age)</code>. It has saved many a meeting from a wrong conclusion.</p>
<h3>Two gaps in a unique column</h3>
<p>If a column is <code>UNIQUE</code>, may two people have no email? In SQLite, PostgreSQL, MySQL and Oracle yes, and the reason is the envelope. Two sealed envelopes are not regarded as the same, so there is no clash. In our shop Kabir and Vikram both have no email, and the <code>UNIQUE</code> on the column is not bothered by it. In SQL Server it is different, there only one gap is allowed as a rule.</p>
<p>This is mostly what one wants. Several people may have no email, but nobody may have the same one as somebody else. If the email must exist, then you need <code>NOT NULL</code> in addition. <code>UNIQUE</code> alone does not demand that anything stands there.</p>
''', kw=['NOT IN', 'NULL in subquery', 'COUNT(*)', 'COUNT(column)', 'AVG ignores NULL', 'IS NOT DISTINCT FROM', 'UNIQUE and NULL'])
K.talk('traps', '''Here are three NULL traps worth remembering. First, NOT IN with a NULL anywhere in the list returns nothing at all, because one of its hidden
not equal tests becomes unknown for every row. Second, aggregate functions skip NULLs. COUNT star counts rows, but COUNT of a column counts
only known values, and AVG divides by the number of known values, which can make an average look higher than you expect. Third, GROUP BY
and DISTINCT put all NULLs into one group, while a UNIQUE column still allows many NULLs. The IS operator compares safely and never gives
unknown. Think of a class attendance sheet where blank boxes are ignored, not counted as absent.''')

K.lesson('levels', 'From intuition to research', f'''
<h3>From the question mark to the debate</h3>
{ladder(
    '<p>NULL is a question mark. Sums with a question mark are question marks, and a question mark never passes a strict test.</p>',
    '<p>SQL uses three valued logic. WHERE, HAVING and ON keep only TRUE. CHECK constraints are the opposite: they reject only FALSE, so a NULL passes a CHECK.</p>',
    '<p>NULL breaks some algebra rules people rely on. x = x is not always TRUE, and NOT (a = b) is not the same as a &lt;&gt; b plus the NULL rows. Query rewrites in optimizers must respect this, which is why NOT IN and NOT EXISTS are not always interchangeable.</p>',
    '<p>Codd later proposed two different kinds of missing value: applicable but unknown, and not applicable. Researchers such as Date and Darwen argued against NULL entirely and for designs that avoid it. Modern database theory studies certain answers: results that are true for every possible value the NULLs might take.</p>')}
{deep('CHECK and NULL', "<p>The shop table has <code>CHECK (price &gt; 0)</code>. Inserting a price of NULL would pass that check, because NULL &gt; 0 is UNKNOWN, not FALSE. That is why the column also says NOT NULL. Use both together when a value must exist and follow a rule.</p>")}
<h3>A second example: the blood donors of Tampere</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Outside the town hall of Tampere stands a bus twice a year in which one can donate blood. Aino looks after the list of donors. 2,300 people, with blood group, date of the last donation and telephone number.</p>
<p>On a Thursday the hospital rings. They need O negative, today if possible. Aino asks the database for everybody with O negative whose last donation was more than three months ago. 31 names. She begins to ring them.</p>
<p>After an hour her colleague Eero asks: &ldquo;And what about Matti?&rdquo; Matti is his neighbour, O negative, and he has never missed an appointment. Matti is not on the list. Aino looks him up. In the column &ldquo;last donation&rdquo; stands NULL. He has only just moved here, and in his old town nobody passed the date on.</p>
<p>&ldquo;Unknown is not older than three months,&rdquo; says Aino slowly. &ldquo;It is not younger either. It is nothing.&rdquo; She changes the condition and adds <code>OR last_donation IS NULL</code>. Fourteen more names. With these she proceeds differently. She does not simply invite them but first asks when it was the last time. Because if she assumed that it was a long time ago, she could harm somebody.</p>
<p>In the evening they go through the other columns. In 90 rows the blood group is missing. In the annual report these had been counted as &ldquo;not O negative&rdquo;. Now it says &ldquo;unknown&rdquo; there, as a line of its own. The head of the centre asks whether it looks bad if one admits that one does not know something. &ldquo;It would look worse,&rdquo; says Eero, &ldquo;if we were ringing the wrong people.&rdquo;</p>
<p>Matti came at five. He had already bought the biscuits.</p>
<h3>Sorting and searching with gaps</h3>
<p>Where do the envelopes go when you sort? One cannot say whether an unknown price is greater or smaller than 100. But they have to go somewhere. SQLite and MySQL put them at the front with ascending order, PostgreSQL and Oracle at the end. If it matters, write <code>NULLS LAST</code> or <code>NULLS FIRST</code> in SQLite and PostgreSQL. Otherwise the list with the cheapest products may begin with those whose price nobody knows, and the page looks broken.</p>
<p>Also think of the search field on your website. A visitor filters by &ldquo;town: Pune&rdquo;, then by &ldquo;town: all&rdquo;. With &ldquo;all&rdquo; the program must leave the condition out completely. If it writes <code>city LIKE '%'</code> instead, this looks clever, and it loses all customers without a town. A gap does not match any pattern, not even one that matches everything. This mistake is found in a surprising number of programs, and nobody notices it, because people do not miss what they do not see.</p>
<h3>A wrong belief: one should avoid NULL altogether</h3>
<p>After such stories some people decide to forbid NULL everywhere. Instead they write <code>'-'</code>, <code>0</code> or <code>1900-01-01</code>. The problem is then not gone. It has only put on a disguise. The average age is suddenly too high by three years, because forty people were born in 1900. A sum contains zeros that never existed. And nobody can find it any more with <code>IS NULL</code>.</p>
<p>An honest gap is better than an invented value. Forbid NULL where a value must exist, and permit it where one may not know something. Codd himself, by the way, later wanted two kinds of NULL, &ldquo;unknown&rdquo; and &ldquo;does not apply&rdquo;. Nobody has built that. But you can think of the difference when you invent your columns.</p>
<h3>What you should take with you</h3>
<ul><li>NULL is a sealed envelope: there is something there, but we do not know what.</li><li>Calculating with NULL gives NULL. Comparing with NULL gives unknown.</li><li><code>IS NULL</code> is the only question with a clear answer.</li><li><code>WHERE</code> only lets TRUE through. FALSE and UNKNOWN both stay outside.</li><li><code>NOT IN</code> with a NULL in the list always gives nothing.</li><li><code>COUNT(*)</code> counts rows, <code>COUNT(column)</code> counts known values, <code>AVG</code> divides by the known ones.</li><li>Condition and opposite have to give the total together. If not, there are NULLs.</li></ul>
<p>Something for today: write a query for all products that do not cost more than 500, and one for all that do. Do the numbers add up to ten? Then do the same for the customers with <code>city = 'Delhi'</code> and <code>city &lt;&gt; 'Delhi'</code>.</p>
''', kw=['CHECK and NULL', 'certain answers', 'Codd', 'Date and Darwen', 'three valued logic'])
K.talk('levels', '''Up the ladder again. For a child, NULL is a question mark, and a question mark never passes a strict test. At college level, WHERE, HAVING
and join conditions keep only true, while a CHECK rule rejects only false, so NULL slips through a CHECK unless the column is also NOT NULL.
At masters level, NULL breaks familiar algebra, x equals x is not always true, so optimizers must be careful when they rewrite queries. At
research level, Codd suggested two kinds of missing value, and other experts argued for designs with no NULL at all. Think of a jury that
can say guilty, not guilty, or we cannot decide.''')

K.quiz('e', 'What is 5 + NULL?', ['5', '0', 'NULL', 'An error'], 2, 'Unknown.', 'Arithmetic with NULL gives NULL.')
K.quiz('e', 'Which test finds missing emails?', ['email = NULL', 'email IS NULL', "email = ''", 'email = 0'], 1, 'IS.', 'Only IS NULL works.')
K.quiz('e', 'What is NULL = NULL?', ['TRUE', 'FALSE', 'NULL', 'An error'], 2, 'Unknown.', 'Two unknowns are not known to be equal.')
K.quiz('e', 'WHERE keeps rows where the condition is', ['TRUE', 'TRUE or NULL', 'not FALSE', 'anything'], 0, 'Strict.', 'Only TRUE passes.')
K.quiz('m', 'FALSE AND NULL is', ['TRUE', 'FALSE', 'NULL', 'An error'], 1, 'False wins in AND.', 'One false side makes AND false.')
K.quiz('m', 'TRUE OR NULL is', ['TRUE', 'FALSE', 'NULL', 'An error'], 0, 'True wins in OR.', 'One true side makes OR true.')
K.quiz('m', 'COUNT(score) counts', ['Every row', 'Rows where score is not NULL', 'Distinct scores', 'NULL scores'], 1, 'Known values.', 'COUNT(column) skips NULLs.')
K.quiz('m', 'A CHECK (price &gt; 0) constraint and a NULL price', ['Rejects it', 'Accepts it', 'Turns it into 0', 'Depends on the engine'], 1, 'CHECK rejects only FALSE.', 'NULL &gt; 0 is UNKNOWN, so the CHECK passes.')
K.quiz('h', 'id NOT IN (1, 2, NULL) returns', ['All rows except 1 and 2', 'No rows', 'Only NULL ids', 'An error'], 1, 'One unknown spoils it.', 'The AND chain always contains an UNKNOWN.')
K.quiz('h', 'Which is TRUE in SQLite?', ['NULL = NULL', 'NULL IS NULL', 'NULL &lt;&gt; NULL', 'NOT NULL'], 1, 'IS never gives NULL.', 'IS treats two NULLs as the same.')
K.quiz('x', 'GROUP BY city with three NULL cities makes', ['Three groups of NULL', 'One NULL group', 'No NULL group', 'An error'], 1, 'Grouping treats NULLs as equal.', 'GROUP BY puts all NULLs in one group.')

total_m = value('school', 'SELECT count(*) FROM marks')
known_m = value('school', 'SELECT count(score) FROM marks')
K.calc('e', 'How many rows are in the marks table?', str(total_m), 'COUNT(*).',
       ['COUNT(*) counts every row.', 'Including the row with a NULL score.', eq(f'{total_m} rows')], check=total_m)
K.calc('e', 'How many marks rows have a known score?', str(known_m), 'COUNT(score).',
       [f'{total_m} rows in total.', '1 score is NULL.', eq(f'{total_m} − 1 = {known_m}')], check=known_m)
K.calc('m', 'What is AVG(score) over marks, to 2 decimal places?', f"{value('school', 'SELECT round(avg(score), 2) FROM marks'):.2f}", 'Divide by known scores only.',
       [f"SUM(score) = {value('school', 'SELECT sum(score) FROM marks')}.", f'Known scores: {known_m}.', eq(f"{value('school', 'SELECT sum(score) FROM marks')} / {known_m} ≈ {value('school', 'SELECT round(avg(score), 2) FROM marks'):.2f}")],
       check=value('school', 'SELECT round(avg(score), 2) FROM marks'), tol=0.005)
K.calc('m', 'If the NULL score counted as 0, what would the average be, to 2 decimals?', f"{value('school', 'SELECT round(sum(score) * 1.0 / count(*), 2) FROM marks'):.2f}", 'Divide by all rows.',
       [f"SUM(score) = {value('school', 'SELECT sum(score) FROM marks')}.", f'All rows: {total_m}.', eq(f"{value('school', 'SELECT sum(score) FROM marks')} / {total_m} ≈ {value('school', 'SELECT round(sum(score) * 1.0 / count(*), 2) FROM marks'):.2f}")],
       check=value('school', 'SELECT round(sum(score) * 1.0 / count(*), 2) FROM marks'), tol=0.005)
K.calc('m', "How many customers does WHERE city &lt;&gt; 'Pune' return?", str(value('shop', "SELECT count(*) FROM customers WHERE city <> 'Pune'")), 'NULL city is dropped.',
       ['8 customers, 2 in Pune.', 'Arjun has a NULL city, which gives UNKNOWN.', eq('8 − 2 − 1 = 5')], check=value('shop', "SELECT count(*) FROM customers WHERE city <> 'Pune'"))
K.calc('h', 'How many rows does SELECT name FROM products WHERE id NOT IN (1, 2, NULL) return?', '0', 'The NULL spoils every row.',
       ['For each row the test includes id &lt;&gt; NULL.', 'That part is UNKNOWN, so the AND is never TRUE.', eq('0 rows')], check=value('shop', 'SELECT count(*) FROM products WHERE id NOT IN (1, 2, NULL)'))
K.calc('h', 'How many groups does SELECT house FROM students GROUP BY house give? (One student has no house.)', str(value('school', 'SELECT count(*) FROM (SELECT house FROM students GROUP BY house)')), 'NULLs form one group.',
       ['Houses: Red, Blue, Green.', 'Plus one NULL group for Gauri.', eq('3 + 1 = 4 groups')], check=value('school', 'SELECT count(*) FROM (SELECT house FROM students GROUP BY house)'))
K.calc('h', 'What does SELECT (NULL IS NULL) + (NULL = NULL IS NULL) return?', '2', 'Both parts are TRUE, which is 1.',
       ['NULL IS NULL is TRUE, stored as 1.', 'NULL = NULL is NULL, and NULL IS NULL is TRUE, so 1.', eq('1 + 1 = 2')], check=value('', 'SELECT (NULL IS NULL) + (NULL = NULL IS NULL)'))

K.must('NULL is unknown', 'Not zero, not empty text. Arithmetic and comparisons with NULL give NULL. NULL = NULL is NULL.')
K.must('Three values', 'TRUE, FALSE, UNKNOWN. FALSE wins in AND, TRUE wins in OR.')
K.must('Filters keep TRUE', 'WHERE, HAVING and ON drop FALSE and UNKNOWN. CHECK rejects only FALSE, so NULL passes a CHECK.')
K.must('Tests', 'IS NULL, IS NOT NULL, a IS b (never NULL). COALESCE gives a fallback.')
K.must('Traps', 'NOT IN with a NULL returns nothing. COUNT(col), SUM, AVG skip NULLs. GROUP BY and DISTINCT treat NULLs as one value.')

T = K.topic(
    slug='sql-null', topic='sql-null', step=(2, 'Shaping results', 'sql-shape', 'Functions and CASE, the truth about NULL, and squeezing many rows into answers with GROUP BY.', 'Beginner'),
    title='NULL and three valued logic', short='NULL explained', badge='2.2', minutes=35, added='2026-11-23',
    lead='Understand the value that means "I do not know", why NULL = NULL is not true, how rows quietly vanish from filters, and the NOT IN and AVG traps that catch professionals.',
    desc='NULL as unknown, NULL arithmetic, three valued logic with truth tables, WHERE keeping only TRUE, IS NULL and IS DISTINCT FROM, NOT IN with NULL, aggregates skipping NULL, grouping NULLs, CHECK and NULL.',
    summary='NULL as unknown, three valued logic, vanishing rows, NOT IN and aggregate traps.',
    keywords=['NULL', 'three valued logic', 'IS NULL', 'NOT IN', 'COUNT(*)', 'unknown'],
    recap='<p>NULL means unknown, logic gains a third value, filters keep only TRUE, and NOT IN, COUNT and AVG each treat NULL in their own way.</p>')
