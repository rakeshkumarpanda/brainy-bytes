# Chapter 8.2: database security: SQL injection and parameterized queries, users, roles, GRANT and REVOKE, least privilege,
# views as a security layer, row level security, masking personal data, password storage, encryption, backups and audits.
# Sources: OWASP SQL Injection Prevention Cheat Sheet (parameterized queries first, allow lists for identifiers),
# OWASP Password Storage Cheat Sheet (Argon2id, bcrypt), sqlite.org c3ref/bind_blob.html (bound parameters ?, ?NNN, :name),
# postgresql.org sql-grant.html, ddl-rowsecurity.html (CREATE POLICY, since 9.5), MySQL account management docs,
# learn.microsoft.com row-level-security.
from cvkit import fx, fxs, ladder, scene, note, deep, table, steps, eq
from sqlkit import SKit, pk, value, grid

K = SKit()

USERS = "CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, pin TEXT, role TEXT); INSERT INTO users (name, pin, role) VALUES ('asha', '4821', 'admin'), ('ravi', '1937', 'staff'), ('meera', '5560', 'staff');"

K.lesson('injection', 'SQL injection: when input becomes code', f'''
<h3>The form with the note in brackets</h3>
<p>A secretary receives slips of paper and reads them out through a loudspeaker. On the slip it says: &ldquo;Please call ____ to the office.&rdquo; People write a name in the gap. For years all goes well.</p>
<p>Then somebody writes not a name in the gap but a whole sentence. The secretary reads out what is on the paper, word for word, and suddenly the loudspeaker gives an instruction that nobody in the office ever intended. The secretary has made no mistake. The mistake lies in the slip. On it one cannot see any more what comes from the office and what was written by a stranger.</p>
<p>This is the whole problem of this chapter. A program builds a piece of SQL by sticking text together: its own words and between them what a stranger typed in. When it arrives, the database only sees one text. It cannot know where the gap began and where it ended.</p>
<h3>It begins with an honest name</h3>
<p>Most people discover the problem not through an attack but through a customer called O&rsquo;Brien. The program puts the name between two quotation marks. The apostrophe in the name looks to the database just like the end of the text. What comes after it, <code>Brien</code>, is suddenly no longer a name but is read as a command, and there is an error message.</p>
<p>So a form that produces an error with O&rsquo;Brien is a warning light. If an apostrophe can end the text by accident, then somebody can also do it on purpose. In old programs one finds the places to be repaired in this way: one looks for all the spots where text and SQL are stuck together with a plus sign.</p>
{pk('sqinject')}
<p>First type a normal name with the right number into the animation. Then type O&rsquo;Brien and go on step by step. First you see the text as it arrives at the database, with a quotation mark in the wrong place. In the later steps you see the same input with parameters. Compare the two. This is the picture that you should remember.</p>
{K.sql('glued', USERS + """
SELECT name, role FROM users WHERE name = 'x' OR '1'='1' --' AND pin = '0000';""", db='', title='What the database receives after gluing the attack text', notes={2: "The typed quote closed the string. OR '1'='1' is always true, and -- turns the PIN check into a comment. Every user comes back."})}
<p>You see here what is left after sticking together. The condition no longer asks what the programmer wanted to ask. All three rows come back, although nobody typed in a correct number.</p>
{table(['Typed into the name box', 'Effect when glued into SQL'], [
    ["x' OR '1'='1' --", 'every row matches, the login check is skipped'],
    ["x' followed by a second statement such as DROP TABLE users", 'a second statement, on engines and drivers that allow several statements per call'],
    ["x' UNION SELECT pin, role FROM users --", 'other data is pulled into the page']])}
<p>The table is there so that you understand how large the damage can be. It ranges from &ldquo;sees too much&rdquo; to &ldquo;everything is gone&rdquo;. It does not matter how clever your check of the number was, because the check itself has been rewritten.</p>
{note('This page shows attacks only so you can recognise and prevent them, on a throwaway table in your own browser. Testing systems you do not own or have no permission to test is illegal in most countries.', 'warn')}
<h3>Why cleaning up is not enough</h3>
<p>The first idea of nearly everyone is: then I shall simply remove the apostrophes. With this O&rsquo;Brien becomes OBrien, and he complains. In the next step somebody doubles the apostrophes, and that helps with texts but not with numbers, where there are no quotation marks. Then there are other alphabets, other spellings, comments.</p>
<p>Whoever tries to filter out bad text is playing a game in which the other side has endless time. The solution is not to filter better. The solution is not to stick together at all.</p>
''', kw=['SQL injection', 'injection attack', 'string concatenation', 'login bypass', 'OWASP', 'UNION injection'])
K.talk('injection', '''SQL injection is one of the oldest and most damaging security flaws on the web. It happens when a program builds SQL by gluing the user's typed text
into the query. If someone types a quote, they can close the string early and add their own SQL. The classic example types a quote, then OR one equals
one, then two dashes. The OR makes every row match, and the dashes turn the PIN check into a comment, so the login lets them in as anyone. In the animation,
type normal names and the attack text, and watch what the database really receives. We show this only so you can recognise and prevent it. Think of a form
where someone writes extra instructions in the name box.''')

K.lesson('params', 'The fix: parameterized queries', f'''
<h3>Slip and envelope</h3>
<p>Let us go back to the secretary. This time there are two things: a printed form with the words &ldquo;Please call the person from the envelope&rdquo;, and an envelope. Whatever is in the envelope is a name. If there is a whole sentence in it, the secretary calls out for a person with a very strange name, nobody comes, and that is all.</p>
<p>This is how a query with parameters works. The SQL is sent with a placeholder at the point where the value belongs, a question mark or <code>$1</code>. The value travels separately. The database first reads the form and understands it completely. Only then does it open the envelope. At this point the meaning of the command can no longer change.</p>
{K.sql('param', USERS + """
SELECT name, role FROM users WHERE name = 'x'' OR ''1''=''1'' --' AND pin = '0000';""", db='', title='What a bound parameter amounts to: the whole input is one plain value', notes={2: "Every quote in the input is treated as part of the name. No user is called that, so 0 rows."})}
<p>The strange text is now simply a name that nobody has. No rows. And as a gift O&rsquo;Brien works too, without anyone having to think about apostrophes.</p>
<p>Look at the examples in the box. In each language the pattern is the same: the text of the SQL is one fixed string, the values stand behind it in a list. A good test for each piece of code: does the SQL text always look the same, no matter who types in what? If yes, you are safe. If it changes with the input, look closely.</p>
<p>A trap that looks good: in Python <code>f"... WHERE name = '{{name}}'"</code> is sticking together, only in a pretty way. With other languages it is the same with <code>${{name}}</code> in a string. The placeholder has to be the one of the database library and not that of the programming language.</p>
{table(['Defence', 'Notes'], [
    ['Parameterized queries', 'the main defence, use them for every value'],
    ['ORMs and query builders', 'parameterize for you, but raw SQL inside them still needs care'],
    ['Allow lists for names', 'table and column names cannot be parameters, so pick them from a fixed list in code'],
    ['Least privilege', 'the app account cannot DROP tables, so a mistake does less damage'],
    ['Escaping by hand', 'a last resort, easy to get wrong']])}
<h3>What does not fit into the envelope</h3>
<p>Only values can be parameters. The name of a table or a column cannot, because without it the database cannot understand the form at all. But now a user wants to choose which column is to be sorted by.</p>
{steps('Sorting by a column the user picks, safely', [
    'The user picks "price" from a menu.',
    'The code checks it against a fixed list: name, price, stock.',
    'Only then is the column name written into the SQL text.',
    'Values, such as a search word, still go in as parameters.'])}
<p>The user&rsquo;s text is never used in the SQL. It is only used to look up something in a list that you have written yourself. If &ldquo;price&rdquo; is chosen, your own word <code>price</code> is taken from the list. If something is chosen that is not on the list, the standard sorting is used. In this way no foreign letter ever gets into the command.</p>
<h3>Where it is overlooked</h3>
<p>Three places are often forgotten. The first is the <code>LIMIT</code> and other numbers, because &ldquo;it is only a number&rdquo;. Someone sends text in place of the number, and it is no longer one. The second is data from your own database. A name that was stored cleanly yesterday is still text from a stranger when it is put into a new query today. The third are the internal tools: &ldquo;only our colleagues use this&rdquo;. Colleagues too are called O&rsquo;Brien.</p>
<h3>The error message that tells too much</h3>
<p>When something goes wrong, a program likes to explain it. &ldquo;Column pin_code in table users_2019 does not exist, server db-03, line 212.&rdquo; For the developer that is wonderful. For a stranger it is a map of the house.</p>
<p>So there should be two messages. The visitor sees a friendly sentence and a number: &ldquo;Something went wrong, please write to us and mention 7F3A.&rdquo; In a file that only your team can read stands under the same number everything else: time, query, error text. If somebody writes to you, you find the case in ten seconds.</p>
<p>But be careful with what goes into this file too. If each query is recorded with its values, then the log contains names, addresses and perhaps numbers that have no business there. Record the text of the query with the placeholders. The values only if you really need them, and never passwords or card numbers. More than one company has protected its database well and then left its logs lying around.</p>
''', kw=['parameterized query', 'prepared statement', 'bind parameter', 'placeholder', 'allow list', 'ORM'])
K.talk('params', '''The reliable fix is a parameterized query, also called a prepared statement. You write the SQL with question marks or numbered placeholders where
the values go, and the values are sent separately. The database reads the SQL first and only then plugs in the values, so a value can never turn into code.
The attack text becomes a strange name that matches nobody. Every language has this, Python, JavaScript, Java and the rest. Table and column names cannot
be parameters, so choose them from a fixed list in your code. Think of a bank form with separate boxes, where writing in the amount box can never change
the account number.''')

K.lesson('access', 'Users, roles and GRANT', f'''
<h3>The key ring of the caretaker</h3>
<p>In a school the caretaker has a big ring with all the keys. The cleaning firm has one key for the main entrance and one for the classrooms. The teacher has the one for her own room. Nobody finds this insulting. If the teacher loses her key, one lock has to be changed. If the caretaker loses the ring, it is all of them.</p>
<p>With databases many people work differently. The website logs in as the administrator, because that was the first account that worked. So the website has the whole ring in its pocket, although it only needs one room.</p>
<p>The rule is called least privilege. Everyone gets exactly what they need for their work. It is not a sign of mistrust. It limits the damage on the day on which something goes wrong, and it does not matter whether that is through an attack or a typing error.</p>
{table(['Account', 'Needs', 'Should not have'], [
    ['Web app', 'SELECT, INSERT, UPDATE on its tables', 'DROP, ALTER, access to other databases'],
    ['Reporting', 'SELECT on a few tables or views', 'any write'],
    ['Migrations tool', 'CREATE, ALTER, DROP', 'to be used by the running app'],
    ['Administrator', 'everything', 'to be used for daily work']])}
<p>Go through the table with the question &ldquo;what is the worst thing that can happen with this account&rdquo;. For a web app without the right to <code>DROP</code> the tables remain, even if somebody finds a gap. For a reporting account that is only allowed to read, not a single row can be changed.</p>
<p>The commands in the box read almost like English. <code>GRANT</code> gives, <code>REVOKE</code> takes away. It is worth granting rights not to people but to roles. If Ivana changes from accounting to sales, you take away one role and give her another. If you have granted forty single rights, you will forget one.</p>
<h3>Showing less instead of forbidding everything</h3>
{K.sql('viewsec', """CREATE VIEW customers_public AS
SELECT id, name, city FROM customers;
SELECT * FROM customers_public LIMIT 4;""", title='A view that leaves out personal columns', notes={2: 'No email, no join date. In a server engine you GRANT SELECT on this view and not on the table.'})}
<p>The support team has to know in which town a customer lives. The email address they do not need. The view leaves it out, and on a server one grants the right to this view only and not to the table.</p>
<p>This is the second task of the window from chapter 4.3. It is much simpler to build a window with four columns than to explain to thirty people what they are please not to look at.</p>
<p>With SQLite none of this exists, since there are no accounts. Whoever has the file has everything. So with an app on a telephone the protection of the file is the matter of the operating system, and with a laptop it is that of the encrypted disk.</p>
{K.lab('l-public', 'e', 'A safe view for the support team', 'Create a view <code>orders_public</code> with only <code>id</code>, <code>order_date</code> and <code>status</code> of orders. Then select the rows of the view whose status is pending.',
"""CREATE VIEW orders_public AS SELECT id, order_date, status FROM orders;
SELECT * FROM orders_public WHERE status = 'pending';""", hint='CREATE VIEW orders_public AS SELECT id, order_date, status FROM orders', why='The view hides customer_id, so the support team cannot link orders to people.')}
''', kw=['least privilege', 'GRANT', 'REVOKE', 'role', 'user account', 'permissions', 'security view'])
K.talk('access', '''Server databases have accounts, and each account should get only the rights it needs, which is called the principle of least privilege. GRANT gives
a right, such as SELECT on a table, and REVOKE takes it away. Roles group rights so you grant them once to many people. The web app can read and write its
own tables but never drop them, and the reporting account can only read. A view that leaves out personal columns, granted instead of the table, is a simple
privacy shield. SQLite has no accounts, so it relies on file permissions. Think of an office where each key card opens only the rooms that person needs.''')

K.lesson('rls', 'Row level security and personal data', f'''
<h3>Each guest sees only their own bill</h3>
<p>In a restaurant there is one book with all the orders. The waiter opens it and shows you your page. He would never put the whole book on your table and say: &ldquo;Please only look at your page.&rdquo;</p>
<p>Many programs do precisely this. They fetch the orders and add <code>WHERE customer_id = 7</code> to it. In ninety nine places this condition is there. In the hundredth, a new page for repeat orders, somebody has forgotten it. Now a customer sees the orders of all the others.</p>
<p>Row level security moves the condition from the program into the table. The database adds it by itself to each query. It can no longer be forgotten, because nobody has to think of it. In the technical language such a rule is called a policy.</p>
{K.sql('rlsview', """CREATE TABLE session (customer_id INTEGER);
INSERT INTO session VALUES (1);
CREATE VIEW my_orders AS
SELECT id, order_date, status FROM orders
WHERE customer_id = (SELECT customer_id FROM session);
SELECT * FROM my_orders;""", title='The same idea with a view in SQLite', notes={2: 'The app records who is logged in.', 5: 'The view filters every query by that customer.'})}
<p>With SQLite this can be imitated with a view. In the table <code>session</code> it says who is logged in, and the view asks for it each time. Customer 1 sees three orders. The query itself reads <code>SELECT * FROM my_orders</code> and does not contain any filter at all.</p>
<p>For a real web server one would rather use the real thing in PostgreSQL. The program tells the database at the start of each request which customer it is about, and then the policy takes effect in all tables.</p>
<h3>What one should not have cannot be stolen</h3>
{table(['Protect', 'How'], [
    ['Passwords', 'never store them. Store a slow salted hash (Argon2id or bcrypt) computed in the app'],
    ['Personal data on screens', 'mask it: a***@mail.in, last 4 digits of a card'],
    ['Data on disk', 'encryption at rest: TDE in SQL Server and Oracle, disk encryption, SQLCipher for SQLite'],
    ['Data on the network', 'TLS between app and database'],
    ['Mistakes and attacks', 'backups you have tested restoring, and audit logs of who changed what']])}
<p>With passwords one line is important: never store them. What is stored is a fingerprint that is calculated slowly on purpose. When logging in, the fingerprint is calculated again and compared. If the table gets lost, the thief has fingerprints, and guessing takes years for a good password. Never invent such a method yourself. Take Argon2id or bcrypt from a well known library.</p>
<p>The same question can be asked about each column. Do we need the date of birth, or is &ldquo;over 18&rdquo; enough. Do we have to keep the address for ten years. The safest data are those that one never collected.</p>
{K.sql('mask', """SELECT name,
       substr(email, 1, 1) || '***' || substr(email, instr(email, '@')) AS masked
FROM customers WHERE email IS NOT NULL LIMIT 4;""", title='Masking emails for display', notes={2: 'First letter, three stars, then everything from the @.'})}
<p>Masking helps against looks over the shoulder. The employee on the telephone can ask &ldquo;does your address begin with an a and end in mail.in&rdquo;, and the customer nods. The complete address does not have to be on the screen for this.</p>
<p>Do remember that a mask is only a cover for display. Behind it the whole address is still in the table. Whoever has the right to the table sees it.</p>
{K.lab('l-mask', 'm', 'Mask the emails', 'Show each customer <code>name</code> and <code>masked</code>, the email with only its first letter kept, then <code>***</code>, then the part from <code>@</code>. Leave out customers without an email.',
"""SELECT name, substr(email, 1, 1) || '***' || substr(email, instr(email, '@')) AS masked FROM customers WHERE email IS NOT NULL;""", hint="substr(email, 1, 1) || '***' || substr(email, instr(email, '@'))", why='instr finds the @, and substr from there keeps the domain.')}
{K.lab('l-rls', 'h', 'Only my orders', 'A table <code>session (customer_id)</code> holds 2. Create a view <code>my_orders</code> that shows <code>id</code> and <code>status</code> of the logged in customer’s orders, then select from it.',
"""CREATE VIEW my_orders AS SELECT id, status FROM orders WHERE customer_id = (SELECT customer_id FROM session);
SELECT * FROM my_orders;""", setup='CREATE TABLE session (customer_id INTEGER); INSERT INTO session VALUES (2);', hint='WHERE customer_id = (SELECT customer_id FROM session)', why='Customer 2 is Ravi, with orders 102 and 107.')}
<h3>Watching the door</h3>
<p>Locks are one half, noticing something is the other. On a normal day the website asks for one customer at a time. If at night the same account suddenly fetches 40,000 customers, something is wrong, even if every single query was permitted.</p>
<p>You do not need expensive software for the beginning. A few simple numbers are enough: how many rows does each account read per hour, how many logins failed, did somebody change the rights. If one of these numbers is ten times as high as usual, somebody gets a message.</p>
<p>And write down beforehand what is to happen then. Who is called. How one switches off an account. How one replaces a password that was leaked. Whom one has to inform, since in many countries there is a deadline of a few days for this by law. Such a sheet of paper is written in one hour on a quiet afternoon. In the middle of the night with a trembling hand it takes longer, and half of it is forgotten.</p>
''', kw=['row level security', 'CREATE POLICY', 'data masking', 'password hashing', 'Argon2', 'bcrypt', 'encryption at rest', 'TLS', 'backup', 'PII'])
K.talk('rls', '''Sometimes many users share one table but each may see only their own rows, like customers and their orders. Row level security makes the database
add that filter to every query automatically. PostgreSQL does this with a policy, and in SQLite a view that reads the logged in customer from a session
table gives the same effect. Personal data needs more care. Never store passwords, store a slow salted hash made in the app. Mask emails and card numbers
on screens. Encrypt data on disk and on the network, keep backups you have actually restored, and log who changed what. Think of a hotel where every key
opens only its own room.''')

K.lesson('levels', 'From intuition to research', f'''
<h3>From the loudspeaker to mathematics</h3>
{ladder(
    '<p>Never glue typed text into SQL. Give every account only the rights it needs. Protect personal data.</p>',
    '<p>Parameterized queries everywhere, allow lists for identifiers, roles with GRANT and REVOKE, views and row level security, hashing for passwords, TLS and backups.</p>',
    '<p>Defence in depth: assume one layer fails. Second order injection stores harmful text that is later glued into SQL by another part of the system. Audit logging, separation of duties and key management complete the picture.</p>',
    '<p>Research covers differential privacy (adding calibrated noise so aggregate queries reveal little about any one person), encrypted query processing such as CryptDB (2011), and automatic detection of injection with static analysis and taint tracking.</p>')}
{deep('Differential privacy in one paragraph', '<p>A query is differentially private when its answer barely changes whether or not any single person is in the data. Systems add random noise sized to the query, for example to a COUNT. The US Census Bureau used differential privacy for its 2020 census results.</p>')}
<h3>A second example: the sports club in Drogheda</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Aoife volunteers as treasurer at a sports club in Drogheda. The website for the members was built years ago by somebody who has since moved away. One evening a new member writes that he cannot register. His name is Seán O&rsquo;Dowd, and as soon as he presses the button, an error page appears with a lot of technical text.</p>
<p>Aoife shows the page to her friend Colm, who programs for a living. He reads the message, and his face becomes serious. In the error text stands the complete SQL command, and one can see that the name was put in the middle of it. &ldquo;It is not only that Seán cannot register,&rdquo; he says. &ldquo;It means that anyone can write into your commands.&rdquo;</p>
<p>They do not try it out on the live website. Colm asks for a copy of the program on his own laptop, with invented members. There they search for all the places in which SQL is put together with a plus sign. There are 23.</p>
<p>It takes two evenings. Each of the 23 places gets a placeholder and a list with the values. With one page a member can choose how the list is sorted. Here they create a small list of three allowed columns.</p>
<p>Then Colm looks at the account with which the website logs in. It is the administrator. They create a new one that may read, insert and change in four tables, and nothing else. The error page now says &ldquo;Something went wrong, please write to us&rdquo;, and the details go into a log file.</p>
<p>In the end they do one more thing that Aoife would not have thought of. They look at when the last backup was made. It is from 2023, and nobody has ever tried to restore it. They do so on the laptop, it works, and from now on it runs every night.</p>
<p>Seán registers on the following day. His name stands in the table with its apostrophe, as it should be. He never found out that his name closed 23 gaps.</p>
<h3>A wrong belief: &ldquo;our site is too small, nobody attacks us&rdquo;</h3>
<p>Hardly anybody sits down and chooses a sports club as a target. Programs do this. They go from address to address and rattle at every door, day and night, without knowing whose it is. It does not matter to them whether a bank or a sports club is behind it.</p>
<p>The good news is that these programs go on when the door is locked. With parameters in all places and an account with few rights you are out of the way of most of them. This costs two evenings and no money.</p>
<h3>What you should take with you</h3>
<ul><li>Never stick input into the text of the SQL. The database cannot see where the gap was.</li><li>Placeholders keep command and value apart. With them O&rsquo;Brien works as well.</li><li>A program that shows an error with an apostrophe has to be repaired, not filtered.</li><li>Names of columns cannot be parameters. Choose them from a fixed list of your own.</li><li>Each account gets only the rights it needs. The website is not the administrator.</li><li>Store no passwords, only slow fingerprints. And do not collect what you do not need.</li><li>Only ever test systems that belong to you or for which you have permission in writing.</li></ul>
<p>Something for today: if you have a program of your own with a database, search in it for <code>SELECT</code> and look at each place to see whether the text is always the same. If you do not have one, look at which apps on your telephone are allowed to see your contacts, and take this right away from one that does not need it. That is least privilege.</p>
''', kw=['defence in depth', 'second order injection', 'differential privacy', 'encrypted database', 'taint tracking'])
K.talk('levels', '''Here is the ladder. For a beginner, never glue typed text into SQL, give accounts only what they need, and protect personal data. At college level, use
parameters everywhere, roles and grants, views and row level security, hashed passwords and backups. At masters level, plan defence in depth, and watch for
second order injection, where stored text is later glued into SQL. At research level, differential privacy adds careful noise so totals reveal little about
any one person. Think of a castle with a moat, walls and guards, so one broken defence is not the end.''')

K.quiz('e', 'SQL injection happens when', ['A query is slow', 'User input is glued into SQL text', 'An index is missing', 'A table is empty'], 1, 'Input becomes code.', 'Typed text changes the SQL.')
K.quiz('e', 'The main defence against SQL injection is', ['Longer passwords', 'Parameterized queries', 'More indexes', 'Views'], 1, 'Placeholders.', 'Values are sent separately from the SQL.')
K.quiz('e', 'Least privilege means', ['Everyone is admin', 'Each account gets only what it needs', 'No passwords', 'Read only databases'], 1, 'Minimum rights.', 'Limit the damage of mistakes and attacks.')
K.quiz('e', 'Passwords should be stored as', ['Plain text', 'A slow salted hash', 'An encrypted column anyone can decrypt', 'A view'], 1, 'Hash.', 'Argon2id or bcrypt.')
K.quiz('m', "In x' OR '1'='1' --, what does -- do?", ['Subtracts', 'Starts a comment, hiding the rest', 'Ends the database', 'Nothing'], 1, 'Comment.', 'The PIN check is commented out.')
K.quiz('m', 'Which can NOT be a bound parameter?', ['A name value', 'A number value', 'A table name', 'A date value'], 2, 'Identifiers.', 'Use an allow list for table and column names.')
K.quiz('m', 'GRANT SELECT ON orders TO reporting', ['Deletes orders', 'Lets reporting read orders', 'Creates a table', 'Revokes access'], 1, 'Give a right.', 'reporting may now SELECT from orders.')
K.quiz('m', 'Row level security', ['Hides columns', 'Filters rows per user automatically', 'Encrypts rows', 'Sorts rows'], 1, 'Per user rows.', 'A policy adds a WHERE for each user.')
K.quiz('m', 'How does SQLite control who can read a database?', ['GRANT', 'Roles', 'Operating system file permissions', 'Passwords in SQL'], 2, 'A file.', 'Anyone who can open the file can read it.')
K.quiz('h', 'Second order injection is', ['Injection twice in a row', 'Stored text later glued into SQL elsewhere', 'Injection in ORDER BY only', 'A typo'], 1, 'Delayed.', 'The harmful text is stored first and used later.')
K.quiz('x', 'Adding calibrated noise to aggregate answers to protect individuals is', ['Hashing', 'Differential privacy', 'Sharding', 'Masking'], 1, 'Noise.', 'Differential privacy.')

n_all = value('', "SELECT count(*) FROM users WHERE name = 'x' OR '1'='1'", setup=USERS)
K.calc('e', 'How many users does the glued attack query return from the 3 user table?', str(n_all), 'The OR is always true.',
       ["'1'='1' is true for every row.", 'So every row matches.', eq(f'{n_all} users')], check=n_all)
K.calc('e', 'And with a parameterized query using the same text as the name?', '0', 'Nobody has that name.',
       ['The whole text is one value.', 'No user is called that.', eq('0 users')], check=value('', "SELECT count(*) FROM users WHERE name = ? AND pin = ?".replace('?', "'x'' OR ''1''=''1'' --'", 1).replace('?', "'0000'"), setup=USERS))
K.calc('m', 'A 4 digit PIN has how many possible values?', '10000', '10 choices per digit.',
       ['Each digit is 0 to 9.', 'Four digits.', eq('10⁴ = 10,000')], check=10 ** 4)
K.calc('m', 'If a login allows 5 tries per hour, how many hours to try every 4 digit PIN?', '2000', 'Values ÷ tries per hour.',
       ['10,000 PINs.', '5 tries per hour.', eq('10,000 ÷ 5 = 2,000 hours')], check=2000)
mk = value('shop', "SELECT substr(email, 1, 1) || '***' || substr(email, instr(email, '@')) FROM customers WHERE id = 1")
K.calc('m', f'What does the masking expression give for asha@mail.in? Count its characters.', str(len(mk)), f'It gives {mk}.',
       ['First letter a, then ***.', 'Then @mail.in, 8 characters.', eq(f'1 + 3 + 8 = {len(mk)}')], check=len(mk))
mine = value('shop', 'SELECT count(*) FROM orders WHERE customer_id = 1')
K.calc('m', 'With session customer_id = 1, how many rows does my_orders show?', str(mine), 'Asha’s orders.',
       ['Asha placed orders 101, 103 and 110.', 'The view keeps only those.', eq(f'{mine} rows')], check=mine)
K.calc('h', 'A bcrypt hash with cost 12 does 2¹² rounds of work. How many rounds is that?', '4096', 'Powers of two.',
       ['Cost 12 means 2 to the power 12.', '2¹⁰ = 1024, times 4.', eq('2¹² = 4,096')], check=2 ** 12)
K.calc('h', 'Raising the bcrypt cost from 12 to 13 multiplies the work by what factor?', '2', 'One more power of two.',
       ['2¹³ ÷ 2¹².', 'Each step doubles the work.', eq('2')], check=2)

K.must('Injection', 'Gluing user text into SQL lets input become code. It bypasses logins and leaks data.')
K.must('Parameters', 'Use placeholders (?, $1, :name) for every value. Pick table and column names from an allow list.')
K.must('Least privilege', 'Accounts and roles get only the rights they need. GRANT gives, REVOKE takes away.')
K.must('Rows and columns', 'Views hide columns, row level security hides rows. SQLite relies on file permissions.')
K.must('Personal data', 'Hash passwords with Argon2id or bcrypt, mask on screen, encrypt at rest and in transit, test your backups.')

T = K.topic(
    slug='sql-security', topic='sql-security', step=(8, 'Professional SQL', 'sql-pro', 'Logic inside the database, security, scaling to many machines, and the differences between engines.', 'Advanced'),
    title='Database security', short='Security', badge='8.2', minutes=40, added='2026-11-23',
    lead='See how SQL injection works and stop it with parameterized queries, give accounts only the rights they need, and protect personal data with views, row level security, hashing and encryption.',
    desc='SQL injection and login bypass, parameterized queries in Python, JavaScript and Java, allow lists, least privilege, users, roles, GRANT and REVOKE, security views, row level security, masking, password hashing, encryption, backups, differential privacy.',
    summary='SQL injection, parameterized queries, least privilege, row level security and protecting personal data.',
    keywords=['SQL injection', 'parameterized query', 'GRANT', 'least privilege', 'row level security', 'password hashing'],
    recap='<p>Parameters stop injection, least privilege limits damage, views and policies hide what users should not see, and personal data is hashed, masked and encrypted.</p>')
