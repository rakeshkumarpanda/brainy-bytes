# Web 2.1: injection defence (OWASP A05:2025). Checked against the OWASP Top 10:2025 list, the OWASP SQL Injection
# Prevention Cheat Sheet, the OWASP OS Command Injection Defense Cheat Sheet, the OWASP Query Parameterization Cheat
# Sheet, Python's sqlite3 and shlex documentation, the UK ICO penalty notice against TalkTalk (October 2016, 400,000
# pounds, about 157,000 customers affected in October 2015), the Heartland Payment Systems case (US Department of
# Justice, August 2009, about 130 million card numbers), Progress Software's MOVEit Transfer advisory for
# CVE-2023-34362 (31 May 2023, a SQL injection used in a mass data theft campaign), and the Apache Struts advisory
# CVE-2017-5638 behind the Equifax breach of 2017.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-injection')
K = Kit()

K.code('param_sqlite', r'''
# Parameterised queries with Python's built in sqlite3 (an in memory database with made up rows)
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT, city TEXT)")
db.executemany("INSERT INTO customers (name, city) VALUES (?, ?)",
               [("Asha", "Pune"), ("O'Brien", "Dublin"), ("Ravi", "Chennai")])

def find_glued(name):                      # DO NOT do this: text glued into the query
    return db.execute("SELECT name, city FROM customers WHERE name = '" + name + "'").fetchall()

def find_safe(name):                       # placeholder, value sent separately
    return db.execute("SELECT name, city FROM customers WHERE name = ?", (name,)).fetchall()

for who in ["Asha", "O'Brien"]:
    try:
        print("glued", who, "->", find_glued(who))
    except sqlite3.Error as e:
        print("glued", who, "-> database error:", e)
    print("safe ", who, "->", find_safe(who))
''')

K.code('order_by', r'''
# Placeholders cannot hold column names, so sort columns need an allow list
ALLOWED_SORT = {"name": "name", "city": "city", "newest": "id DESC"}

def build_query(sort_key):
    column = ALLOWED_SORT.get(sort_key)
    if column is None:
        raise ValueError(f"unknown sort option: {sort_key!r}")
    return "SELECT name, city FROM customers ORDER BY " + column    # only fixed, known text is added

for s in ["city", "newest", "price"]:
    try:
        print(f"{s:7s} -> {build_query(s)}")
    except ValueError as e:
        print(f"{s:7s} -> refused: {e}")
''')

K.code('shell_split', r'''
# Why programs should not hand a glued command line to a shell: even a harmless file name is misread
import shlex

filename = "my report 2026.pdf"
glued = "convert " + filename + " out.png"        # one string, split by the shell's rules
print("glued string is split into:", shlex.split(glued))
print("the program would look for files: my, report, 2026.pdf")

safe_args = ["convert", filename, "out.png"]      # a list: each item is exactly one argument
print("argument list keeps it whole:", safe_args)
print("In real code: subprocess.run(safe_args) with no shell, or better, a library call instead of a command.")
''')

K.code('waf_log', r'''
# Detect injection probing from the application's own error counts per client (made up log)
from collections import Counter

log = [  # (minute, client, status, error_type)
    (1, "10.1.1.5", 200, ""), (1, "10.1.1.9", 500, "db_syntax"), (1, "10.1.1.9", 500, "db_syntax"),
    (2, "10.1.1.9", 500, "db_syntax"), (2, "10.1.1.9", 400, "validation"), (2, "10.1.1.7", 200, ""),
    (3, "10.1.1.9", 500, "db_syntax"), (3, "10.1.1.9", 500, "db_syntax"), (4, "10.1.1.5", 500, "timeout"),
]
db_errors = Counter(client for _, client, status, err in log if err == "db_syntax")
for client, n in db_errors.items():
    print(f"{client}: {n} database syntax errors in 3 minutes", "-> ALERT" if n >= 3 else "")
print("Normal users almost never cause database syntax errors, so a burst from one client is a strong signal.")
''')

FIX_JAVA = '''// Java (JDBC): the value never touches the SQL text
String sql = "SELECT name, city FROM customers WHERE name = ?";
try (PreparedStatement ps = conn.prepareStatement(sql)) {
    ps.setString(1, name);
    try (ResultSet rs = ps.executeQuery()) { /* read rows */ }
}'''
FIX_JS = '''// Node.js with the pg library
const { rows } = await pool.query(
  "SELECT name, city FROM customers WHERE name = $1",
  [name]
);'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'A05: when input turns into code', f'''
<h3>The dictation</h3>
<p>A boss dictates a letter to his new secretary on the telephone. &ldquo;Dear Mrs Weber, the delivery will arrive on Friday. New paragraph.&rdquo; She types, &ldquo;The delivery will arrive on Friday. New paragraph.&rdquo; He had meant that she should begin a new paragraph. She wrote down the words. From the voice alone she could not tell which words belonged in the letter and which ones were an instruction to her.</p>
<p>In this story the mistake goes the harmless way round. An instruction was taken for text. In computers the dangerous one happens. Text is taken for an instruction.</p>
<p>A program writes a sentence for the database: &ldquo;Find all the customers whose name is ...&rdquo; and in the gap it puts what somebody has typed into a field. The database gets one long sentence. It does not know that the first part was written by the programmer and the last by a stranger. It reads it from left to right, and whatever looks like an instruction is carried out. This is called injection.</p>
{risk('If user input is glued into a database query, a command or a template, it can change what that query or command does, which can expose, change or delete data, or run programs on the server.')}
{wwh('Injection happens when untrusted input is mixed into code for another interpreter, such as SQL, a shell or a template, and changes its meaning.',
     'It can expose or change entire databases or run commands on the server, and it is easy to introduce with a single line of string joining.',
     'Use parameterised queries and safe APIs that keep data separate, validate input against allow lists, run with least privilege, and watch for error bursts.')}
<h3>Three companies that did not separate the two</h3>
<p>In 2008 a payment company in America, Heartland, lost about 130 million card numbers. In 2015 the British telephone company TalkTalk was hit, and the authority imposed a fine of 400,000 pounds. In 2023 it was MOVEit, a program with which companies send each other large files. This last case was particularly bad, because a single hole in a single product opened the door to a great many organisations at the same time.</p>
<p>All three were injections into a database, and the remedy for it had already been known for decades. It is not a difficult remedy. It only has to be applied at every single place.</p>
{table(['Kind of injection', 'Where input is glued', 'The safe way'], [
    ['SQL injection', 'Database queries', 'Parameterised queries or a safe ORM'],
    ['OS command injection', 'Shell command lines', 'Library calls, or argument lists with no shell'],
    ['Template injection', 'Server side page templates', 'Never build templates from input, pass input as variables'],
    ['NoSQL injection', 'Query objects in document databases', 'Validate types, reject operators in user data'],
    ['LDAP injection', 'Directory search filters', 'Escape with the library’s filter encoder'],
    ['Log injection', 'Log lines', 'Encode newlines and control characters before logging']])}
<h3>The same mistake in six places</h3>
<p>Read the table as six times the same telephone call. The database, the command line, the page template, the search in a staff directory, the logbook. In each case there is somebody at the other end who obeys. And in each case somebody has mixed up &ldquo;please write this down&rdquo; with &ldquo;please do this&rdquo;.</p>
<p>The right column always says the same thing in different words. Do not dictate everything in one breath. Hand over the instruction and the text separately, so that nobody has to guess.</p>
''', kw=['injection', 'A05:2025', 'SQL injection', 'command injection', 'template injection', 'NoSQL injection', 'LDAP injection', 'log injection', 'Heartland', 'TalkTalk', 'MOVEit', 'CVE-2023-34362'])

K.lesson('param', 'The fix that works: parameterised queries', f'''
<h3>The form with a box</h3>
<p>At the bank there is a form for a transfer. &ldquo;Pay to&rdquo;, and then an empty box. You may write into the box what you like. If you write, &ldquo;Mrs Weber and please also close my account&rdquo;, then nobody closes your account. The clerk looks for a person with a very odd name and does not find one. The box is for a name, and whatever is in it is a name.</p>
<p>This is the parameterised query. The sentence is fixed beforehand, with an empty box in it. The content of the box is sent separately. The database has already understood the sentence before it sees what somebody has written in. After that nothing can change the meaning.</p>
{viz('ehparam')}
<h3>O&rsquo;Brien wants to be a customer</h3>
<p>In the animation there is a name in the search field, O&rsquo;Brien. A perfectly ordinary Irish name, thousands of people are called this. In the language of databases, however, the little stroke is a sign for &ldquo;here the text ends&rdquo;. So for the database the name is O, and then comes <code>Brien'</code>, with which it cannot do anything. It breaks off with an error.</p>
<p>Nobody has attacked anything here. And precisely this is what makes the example so good. If an honest name can break the sentence, then what somebody types in has reached the place where instructions are read. More does not have to be shown.</p>
<p>Now switch to the parameterised query and play it again. The same name, the same stroke, and Mr O&rsquo;Brien from Dublin is found. Then try Asha with the glued version. It works. This is the treacherous thing. In the test there were an Asha, a Ravi and a Meena, and everything was green.</p>
{run('param_sqlite')}
<h3>Four lines to read</h3>
<p>Glued, Asha: found, from Pune. Safe, Asha: found. No difference. Glued, O&rsquo;Brien: <code>syntax error near "Brien"</code>. Safe, O&rsquo;Brien: found.</p>
<p>If you see an error message such as the third line in the logbook of an app, then do not think, &ldquo;Ah, a strange customer.&rdquo; Think, &ldquo;Here somebody is gluing.&rdquo; It is a free hint, and it is lying in many logbooks unread.</p>
{show('the same fix in Java', FIX_JAVA, {2: 'The question mark is a placeholder, not text.', 4: 'setString sends the value separately as data.'}, 'java')}
{show('the same fix in JavaScript (Node.js)', FIX_JS, {2: 'PostgreSQL numbers its placeholders: $1, $2 and so on.', 3: 'The values travel in their own array.'}, 'javascript')}
<h3>In every language the same</h3>
<p>In Java the box is a question mark, in the Node example <code>$1</code>. The value stands apart from it, in its own line or in its own list. The spelling is different, the idea is the same.</p>
<p>People often ask whether one could not simply remove the dangerous characters. Then Mr O&rsquo;Brien would no longer be allowed to be called O&rsquo;Brien. And for each character that one thinks of there is another spelling of which one has not thought. With the box one does not have to know any character at all. This is the better kind of safety: not the one in which somebody has to be clever each day.</p>
{note('Escaping quotes by hand is fragile and differs per database. Treat it only as a last resort for old code you cannot change yet.', 'warn')}
''', kw=['parameterised query', 'prepared statement', 'placeholder', 'sqlite3', 'JDBC', 'PreparedStatement', 'node-postgres', 'ORM', 'SQLAlchemy', 'Django ORM', 'escaping'])

K.lesson('allow', 'Allow lists, least privilege and raw SQL traps', f'''
<h3>The jukebox</h3>
<p>In an old café there is a jukebox. You press B7 and it plays a particular song. You cannot call out a song to it, and you certainly cannot tell it to turn itself off. There are 120 buttons, and behind each one is something that the owner has put in.</p>
<p>There are places where the box from the last lesson does not help. A list is to be sorted, by town or by newest. The name of a column is not a value but part of the sentence itself, and no box is possible there. So one builds a jukebox. The user presses &ldquo;newest&rdquo;. The program looks it up in its own little table, and there it says what is to go into the sentence. What the user has typed never gets in.</p>
{run('order_by')}
<h3>Three buttons pressed</h3>
<p><code>city</code> and <code>newest</code> are both on the machine. Look at the second line: the user said &ldquo;newest&rdquo;, and in the sentence there is <code>id DESC</code>. The two words have nothing to do with each other. Only the table connects them.</p>
<p><code>price</code> is not a button. Refused, with a clear message. Perhaps this was a customer with an old bookmark, or a colleague who had forgotten to add the button. In both cases a refusal is better than guessing.</p>
{steps('Layers against SQL injection', ['Parameterised queries for every value, everywhere.',
       'Allow lists for any table names, column names or sort directions chosen by users.',
       'Validate input type, length and format at the edge.',
       'A database account with only the rights the app needs.',
       'Code review and automated scanning (SAST) that flag string building near query calls.',
       'Generic error pages, so database messages never reach users.'])}
<h3>If it goes wrong all the same</h3>
<p>The fourth point is worth a second look. Imagine that in one of 400 places somebody glued after all. What can happen then depends on what the app is allowed to do in the database. If it logs in as the owner of everything, then everything is open. If its account may only read three tables and write one, then the damage ends there.</p>
<p>This is like the cleaning company in the office building. They have a key for the offices, not for the safe. Not because one mistrusts them. But if the key gets lost one day, then the safe is still closed.</p>
{table(['Trap', 'Looks like', 'Safe version'], [
    ['Raw SQL in an ORM', 'db.raw("... WHERE id = " + id)', 'db.raw("... WHERE id = ?", [id])'],
    ['Formatted strings', 'f"... WHERE name = &#39;{name}&#39;"', 'Placeholder plus a values tuple'],
    ['Sort column from the user', '"ORDER BY " + request_sort', 'Map through an allow list'],
    ['LIKE searches', '"LIKE &#39;%" + term + "%&#39;"', 'Placeholder, with the % added to the value']])}
<h3>Four traps with a friendly face</h3>
<p>In the first line there is a helper that writes the database sentences for you, a so-called ORM. As long as you use it normally, it does everything correctly. But each of them has a back door called <code>raw</code> for difficult cases. Whoever goes through it is on their own again. If you want to find mistakes in an existing program quickly, then search for this word first.</p>
<p>The last trap gets many people. In a search with &ldquo;contains&rdquo;, the percent sign belongs to the value, not to the sentence. So one adds it before the value goes into the box.</p>
''', kw=['allow list', 'input validation', 'least privilege', 'database account', 'ORDER BY', 'raw SQL', 'ORM', 'SAST', 'code review', 'LIKE'])

K.lesson('cmd', 'Command injection defence', f'''
<h3>The note for the errand boy</h3>
<p>A shopkeeper writes a note for his errand boy, &ldquo;Fetch parcel for Mr&rdquo; and then the name that the customer has given. The boy reads the note and does what it says. He is very obedient. If the name consists of several words, then he is already confused: is this one parcel or three?</p>
<p>Sometimes a program calls another one, for instance to make a picture smaller. If it does this through the command line, then it writes such a note. The command line reads the note word by word, and it knows a whole lot of special characters with a meaning.</p>
{run('shell_split')}
<h3>A file name with spaces</h3>
<p>Somebody uploads a file called <code>my report 2026.pdf</code>. Everybody has files with names like this. On the note this becomes three words, and the program looks for three files, <code>my</code>, <code>report</code> and <code>2026.pdf</code>. None of them exists.</p>
<p>Again there is no bad intention. Again an ordinary input has changed the meaning, and this is proof enough. In the last line but one the name is handed over as one single thing, in a list. There nothing is separated, and nothing has a special meaning. <code>my report 2026.pdf</code> stays one file.</p>
{versus('Running another program', ['', 'Glued command line', 'Argument list, no shell', 'Library call'], [
    ['Example', 'shell runs "convert " + name', 'run(["convert", name, "out.png"])', 'Image.open(name).save("out.png")'],
    ['Shell reads special characters', 'Yes', 'No', 'No shell at all'],
    ['Spaces in names', 'Break it', 'Work', 'Work'],
    ['Risk', 'High', 'Low', 'Lowest']],
    'Prefer a library. If you must run a program, use an argument list with the shell turned off.')}
<h3>Do not write the note at all</h3>
<p>The last column is the best one. For almost everything there is a ready made library that does the job directly. Then no other program is started, there is no note and no errand boy. Only if there really is no library does one take the list. The left column has no place in a new program.</p>
{detect('Signals of command injection attempts', [
    ['Web server process starts a shell or a system tool', 'Sysmon event ID 1, EDR process trees', 'High priority alert, isolate the server, investigate'],
    ['Unusual outbound connection from the web server', 'Firewall and proxy logs, Sysmon event ID 3', 'Block, check what ran'],
    ['Bursts of validation errors on fields that feed commands', 'Application logs', 'Alert and review the client'],
    ['New files in the web folder', 'File integrity monitoring', 'Compare with the release, remove and investigate']])}
<h3>What a web server never does</h3>
<p>The first line of the table is one of the most reliable signs that there are in this subject. A web server hands out pages. It does this ten thousand times a day, and in between it never opens a command line in order to look around. It is like a cash register that suddenly rings up somebody on the telephone. If this happens, then one does not wait until tomorrow.</p>
<p>There are exceptions. Some old apps really do call a program in this way. So before switching on the alert, look at what is normal for one week, write these two or three cases on a list, and report everything else.</p>
''', kw=['command injection', 'shell', 'argument list', 'shlex', 'subprocess', 'shell=False', 'library call', 'Sysmon event ID 1', 'process tree', 'EDR', 'least privilege'])

K.lesson('other', 'Templates, NoSQL, logs and other interpreters', f'''
<h3>Five more obedient listeners</h3>
<p>Whoever has understood the principle finds it again in places that have nothing to do with databases.</p>
{table(['Interpreter', 'Unsafe habit', 'Safe habit'], [
    ['Template engine', 'Building the template text from input', 'Fixed templates, input passed as variables, auto escaping on'],
    ['MongoDB and other document stores', 'Passing request objects straight into queries', 'Check that values are strings or numbers, not objects'],
    ['Logs', 'Writing raw input with new lines', 'Encode CR and LF, use structured JSON logging'],
    ['XML parsers', 'Allowing external entities', 'Turn off DTDs and external entities'],
    ['Expression languages (OGNL, SpEL)', 'Evaluating user text', 'Never evaluate input. Patch frameworks quickly (Struts CVE-2017-5638, Equifax 2017)']])}
<h3>The template</h3>
<p>A shop writes emails, &ldquo;Dear {{name}}, your parcel is on its way.&rdquo; The template is fixed, the name is put in. So far everything is fine. Now the shop wants to offer its customers something nice. They may write the greeting themselves. And somebody builds this in such a way that the customer&rsquo;s text becomes part of the template. From then on the customer is no longer filling in the form but writing it.</p>
<p>The difference is one single line in the program. It is right if the text from outside is only ever the content of a gap, and never the paper on which the gaps are printed.</p>
<h3>The logbook</h3>
<p>In a ship&rsquo;s log each entry is one line, with a time in front. Suppose somebody is called &ldquo;Meier&rdquo;, then a line break, and then &ldquo;14:30 Captain has ordered the course to be changed&rdquo;. If the officer copies this out faithfully, then afterwards there are two entries. The second one never happened.</p>
<p>This is why line breaks are made visible before something is written into a log. It costs nothing. If one uses a structured format, in which each entry is a small table, then it happens by itself.</p>
<h3>Log4Shell seen from this side</h3>
<p>In the chapter on suppliers there was Log4Shell, as an example of a mistake in a small part. Now you see what kind of mistake it was. The part was meant to write text into a logbook. But it had a helpful extra: if there was something in curly brackets in the text, then it looked it up. So a listener that was supposed only to write things down also obeyed. Everything that is in this chapter was in this one line.</p>
''', kw=['template injection', 'SSTI', 'Jinja2', 'NoSQL injection', 'MongoDB', 'log injection', 'CRLF', 'structured logging', 'XXE', 'OGNL', 'Struts', 'Equifax', 'Log4Shell'])

K.lesson('detect', 'Detecting and blocking injection attempts', f'''
<h3>Knocking on the wall</h3>
<p>Somebody who wants to hang up a heavy picture knocks on the wall, once here, once there. They are listening for where it sounds hollow. One can hear this from the next room. An ordinary visitor does not knock on walls.</p>
<p>Whoever is looking for an injection knocks too. They type odd characters into a field and see whether something creaks. What one hears in the next room are the error messages of the database.</p>
{run('waf_log')}
<h3>Five in three minutes</h3>
<p><code>10.1.1.9: 5 database syntax errors in 3 minutes</code>. An ordinary customer does not manage this in their whole life. Mr O&rsquo;Brien might cause one, or two if he tries again. After that he telephones.</p>
<p>So this alert is well suited as the first one that a small team sets up. It needs no expensive tool, just the logbook and a count per address. And even if nobody is knocking, it finds the places at which somebody has been gluing.</p>
{detect('Where injection shows up', [
    ['Bursts of database syntax errors from one client', 'Application and database error logs', 'Alert, check that client’s successful requests too'],
    ['WAF rule matches for SQL or shell patterns', 'WAF logs (ModSecurity with the OWASP Core Rule Set)', 'Review, block repeat sources, find and fix the endpoint'],
    ['Unusually large query results or slow queries', 'Database monitoring', 'Check for data being pulled out'],
    ['Web server starting shells or tools', 'Sysmon, EDR', 'Treat as a likely compromise']])}
<h3>The seat belt</h3>
<p>In front of many apps there is a firewall that recognises typical patterns. The last chapter of this part is about it. It holds back a lot and gains you time when a hole has become known. But it works with patterns, and patterns can be written differently. Whoever says, &ldquo;We have a firewall, so we do not have to repair this,&rdquo; is taking off the brakes because there is a seat belt.</p>
<p>And the third line, large answers. A customer page delivers 20 lines. If the database suddenly delivers 200,000 for one single request, then this is worth a look no matter what the reason is. Sometimes it is simply a badly written report. That should be looked at as well.</p>
{attck([
    ['Initial Access: exploit public facing application (T1190)', 'Harden: parameters and allow lists. Detect: error bursts, WAF.'],
    ['Execution: command and scripting interpreter (T1059)', 'Detect: web server process spawning a shell. Isolate: least privilege service account.'],
    ['Collection and Exfiltration', 'Detect: unusual query volume and large responses.']])}
''', kw=['detection', 'WAF', 'ModSecurity', 'OWASP Core Rule Set', 'error bursts', 'database monitoring', 'T1190', 'T1059', 'virtual patching'])

K.lesson('teams', 'Red, Blue and Purple on injection', f'''
<h3>One finding, three repairs</h3>
{teams('With written permission and on a test copy, checks every input that reaches a query, command or template, and reports each finding with the code line that builds the string.',
       'Uses parameters everywhere, adds SAST rules that flag string building near query and command calls, keeps WAF and error burst alerts tuned, and watches for web servers starting shells.',
       'Agrees a harmless probe, such as a name with an apostrophe on a test endpoint, and checks that it is handled correctly, logged and, where expected, alerted.')}
<p>Here is how a good week looks. On Monday Red reports, "In the customer search, file <code>search.py</code>, line 212, a name is glued into the sentence. With O&rsquo;Brien there is an error." They have not taken any data out in order to impress somebody. The apostrophe was enough.</p>
<p>On Tuesday the line has been repaired. Many teams stop here. Blue goes on asking, &ldquo;Where else do we do this?&rdquo; They write a rule for the scanner that looks at each change to the program and stops when a sentence for the database is glued together. It finds 11 old places on its first run. On Thursday these are clean as well.</p>
<p>On Friday Purple types O&rsquo;Brien into 20 different fields. No error. And they look at whether the alert comes when they intentionally cause five errors in the test system. It comes. From one finding came one repair, one rule that will find all the next ones, and one alert that has been tested.</p>
{lab('In your own DVWA, set the security level to low and then to impossible, and read the source code that DVWA shows for its SQL injection page at each level. Find the exact line where the impossible level uses a prepared statement. Then switch on your Suricata sensor from the home lab and watch which of DVWA’s own guided exercises raise alerts.')}
''', kw=['red team', 'blue team', 'purple team', 'SAST rule', 'DVWA', 'impossible level', 'prepared statement', 'Suricata'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Keep code and data apart. Never glue user text into queries or commands. An apostrophe in a name should never break anything.</p>',
    '<p>Parameterised queries in Python, Java and JavaScript, allow lists for column names, argument lists without a shell, template variables, type checks for NoSQL.</p>',
    '<p>SAST rules, least privilege database accounts, WAF tuning, error burst alerts, Sysmon process alerts on web servers.</p>',
    '<p>Design safe by construction APIs and query builders, typed query languages, and research automatic detection of injection paths in large codebases.</p>')}
{grow('Spot glued input near queries and commands.', 'Write parameterised queries and safe command calls.', 'Build scanning and detection for a whole codebase.')}
<h3>What does it cost to repair 400 places</h3>
<p>An older app has 400 places at which something is asked of the database. A search for the usual suspects, <code>raw</code>, <code>+</code> next to <code>SELECT</code>, <code>f"SELECT</code>, takes a morning and produces 60 hits. In 45 of them there is nothing from outside, only fixed values. 15 are real. Repairing one takes about 20 minutes, with a test 40. This is 10 hours. One person, two days, including the search.</p>
<p>Against this put the 400,000 pounds of TalkTalk. Or, for a smaller company, simply the week in which nobody does anything else but answer worried letters. There is hardly any other mistake in security with such a clear balance.</p>
<p>And afterwards the rule in the scanner prevents number 16. It costs a few seconds per change. Without it you will be back at 15 in three years, since every new colleague has learned somewhere how to glue sentences together.</p>
<h3>A second example: the harbour radio of Nuuk</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In the harbour of Nuuk in Greenland Pipaluk Olsen sits at the radio. Boats report, she writes down what they say and passes on instructions to the crane, the pilots and the ice service. For many years all of this ran over one channel and one notepad.</p>
<p>One foggy morning a trawler reported. The captain was dictating a message for his shipping company, and Pipaluk was to pass it on. &ldquo;Cargo complete. Crane to berth four. Regards to Malik.&rdquo; The man at the crane was listening on the same channel. He heard, &ldquo;Crane to berth four,&rdquo; and started to move. At berth four there were people who were just tying up a small boat. Nobody was hurt. The captain had only wanted to tell his company where the crane had been standing.</p>
<p>&ldquo;Nobody did anything wrong,&rdquo; says Pipaluk. &ldquo;He was reading out a letter. The crane driver was listening for orders. Both of them were doing their job.&rdquo;</p>
<p>The first idea was that captains should no longer be allowed to say the word crane. That lasted for two days. Then someone said &ldquo;hoist&rdquo;, and someone else said it in Danish, and a third had a boat that was called Crane. &ldquo;One cannot forbid people words,&rdquo; she says. &ldquo;There are too many of them.&rdquo;</p>
<p>The second idea has lasted until today. There are two channels. On channel 12 there are messages. Whatever is said there is written down and passed on, and nobody moves because of it, no matter what it says. On channel 8 there are orders, and only four people may speak there. At the crane there is a radio that can only receive channel 8. The driver could not hear a message even if he wanted to.</p>
<p>For the orders themselves there is a card with 16 sentences. &ldquo;Crane to berth&rdquo;, and then a number from 1 to 9. If somebody says, &ldquo;Crane to where it was yesterday,&rdquo; then the driver answers, &ldquo;Not on the card.&rdquo; In the beginning the pilots were annoyed. Then came the winter in which one of the four had a cold and no voice and somebody stood in for him who had never done it before. With the card it went without a hitch.</p>
<p>In the evening Pipaluk reads through the notepad. Not the messages, but the things that did not fit. &ldquo;Three times somebody on channel 8 who does not belong there,&rdquo; she once noted. It was a holidaymaker with a new radio set. She called him up and explained it to him. But if it had been ten times in one hour, then she would have called the harbour police first.</p>
<h3>A wrong belief</h3>
<p>&ldquo;We check the input, so nothing can happen.&rdquo; Checking input is good and useful. A postcode should look like a postcode. But a name may be called O&rsquo;Brien, and a comment may contain anything at all. If the check were the only protection, then it would have to forbid honest people things. It is the second layer. The first is that text and instruction never travel in the same sentence. If this is the case, then a strange input is merely a strange input.</p>
''', kw=['beginner', 'expert', 'secure coding career'])

K.lesson('recap', 'Chapter summary', f'''
<p>Listen to a conversation in which somebody dictates something to somebody else, or read a message aloud to a voice assistant. How does the other side recognise where the text ends and the instruction begins? Often through a pause, a change of tone, a word such as &ldquo;full stop&rdquo;. All of these are guesses.</p>
<p>Then take a form on paper and see how much better it solves this. The printed words are the instruction, the boxes are for the content. Whatever you write into a box, the form remains the same form. You have just seen the most important repair in this chapter, and it has been lying in every post office for a hundred years.</p>
{recap([
    '<b>A05:2025</b>: injection. Input glued into code for another interpreter changes its meaning. Heartland 2008, TalkTalk 2015, MOVEit 2023.',
    '<b>SQL</b>: parameterised queries (?, $1, setString). ORMs are safe unless you write raw SQL with glued text.',
    '<b>Allow lists</b>: for column names and sort options. Validate type, length and format. Least privilege database accounts.',
    '<b>Commands</b>: prefer a library, else an argument list with no shell. Alert when a web server starts a shell.',
    '<b>Others</b>: templates get variables, NoSQL values get type checks, logs get encoded, XML parsers lose external entities.',
    '<b>Detect</b>: database error bursts per client, WAF (ModSecurity and the OWASP Core Rule Set), Sysmon event ID 1.'],
    'Web 2.2: XSS defence with output encoding and Content Security Policy.')}
{files('Two tasks: a safe sort column mapper and a database error burst detector.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is the core idea behind injection?', ['A slow server', 'User input mixed into code for another system changes its meaning', 'A weak password', 'A broken cable'], 1, 'Data becomes code.', 'Keep code and data apart.')
K.quiz('e', 'What is the main fix for SQL injection?', ['Longer passwords', 'Parameterised queries', 'A faster database', 'Hiding the login page'], 1, 'Placeholders.', 'Values travel separately and stay data.')
K.quiz('e', 'Why might the name O’Brien break a badly written query?', ['It is too long', 'The apostrophe ends the quoted text early when glued in', 'Databases dislike Irish names', 'It has a capital letter'], 1, 'Quotes.', 'It shows input reaching the code.')
K.quiz('e', 'Where is injection on the OWASP Top 10:2025?', ['A01', 'A03', 'A05', 'A10'], 2, 'Fell from third.', 'Injection is A05 in 2025.')
K.quiz('m', 'Placeholders cannot hold column names. How do you let users choose a sort column safely?', ['Glue it in', 'Map their choice through an allow list of known columns', 'Escape it', 'Ignore sorting'], 1, 'Known names only.', 'Unknown choices are refused.')
K.quiz('m', 'What is the safest way for an app to resize an image?', ['Build a shell command with the file name', 'Use an image library directly', 'Ask the user to type the command', 'Use eval'], 1, 'No shell at all.', 'A library call never involves shell parsing.')
K.quiz('m', 'Which signal strongly suggests command injection on a web server?', ['A new user signs up', 'The web server process starts a shell', 'A page loads quickly', 'A CSS file changes'], 1, 'Process tree.', 'Sysmon event ID 1 and EDR show it.')
K.quiz('m', 'What should the web app’s database account be allowed to do?', ['Everything', 'Only read and write the tables it needs', 'Drop tables', 'Read system tables'], 1, 'Least privilege.', 'Limits the damage of any mistake.')
K.quiz('m', 'How should user input reach a server side template?', ['As part of the template text', 'As a variable passed to a fixed template', 'Through eval', 'It should not be shown'], 1, 'Variables, not templates.', 'Building templates from input invites template injection.')
K.quiz('h', 'Why is a burst of database syntax errors from one client a good alert?', ['Errors are rare for normal users, so the signal has few false alarms', 'It is always a bug', 'It slows the server', 'It is required by PCI'], 0, 'Base rate.', 'Ordinary use almost never produces syntax errors.')
K.quiz('h', 'What role should a WAF play against injection?', ['The only fix', 'An extra layer that blocks known patterns and buys time while code is fixed', 'A replacement for parameters', 'Nothing'], 1, 'Seat belt.', 'The code fix is still needed.')
K.quiz('h', 'Which 2023 product flaw, a SQL injection, was used in a mass data theft campaign?', ['Heartbleed', 'MOVEit Transfer CVE-2023-34362', 'Log4Shell', 'Shellshock'], 1, 'File transfer.', 'Progress Software published the advisory on 31 May 2023.')
K.quiz('x', 'In the style of a secure coding exam: an ORM call is written db.raw("SELECT * FROM t WHERE id = " + id). Best fix?', ['Add quotes', 'Use db.raw with a placeholder and pass id as a parameter', 'Convert id to upper case', 'Wrap it in try'], 1, 'Raw does not mean unsafe.', 'Raw queries accept parameters too.')
K.quiz('x', 'Why was Log4Shell described as a kind of injection?', ['It used SQL', 'The logging library interpreted special text inside logged messages', 'It needed a password', 'It was a network flood'], 1, 'Data treated as instructions.', 'Logged data triggered a lookup feature.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'An app has 30 queries, 24 already parameterised. What percent still need fixing?', '20', '6 / 30.', ['Remaining: 6.', '6 / 30 = 0.2.', eq('20%')], check=20)
K.calc('e', 'Heartland lost about 130 million card numbers. Written in full?', '130000000', '130 &times; 1,000,000.', ['One million = 1,000,000.', '&times; 130.', eq('130,000,000')], check=130_000_000)
K.calc('e', 'TalkTalk was fined 400,000 pounds for about 157,000 affected customers. Fine per customer? Round to 2 decimals.', '2.55', '400,000 / 157,000.', ['Divide fine by people.', '400,000 / 157,000 = 2.548.', eq('&asymp; 2.55 pounds')], check=round(400000 / 157000, 2))
K.calc('m', 'A sort option allow list has 4 entries. A user sends 10 different values, 3 of them valid. How many are refused?', '7', '10 &minus; 3.', ['Valid: 3.', 'Refused: the rest.', eq('7')], check=7)
K.calc('m', 'An alert fires at 3 or more database syntax errors per client in 5 minutes. Client A has 2, B has 5, C has 3. How many alerts?', '2', 'Count clients with at least 3.', ['A: 2, below.', 'B and C reach 3 or more.', eq('2 alerts')], check=2)
K.calc('m', 'A WAF blocks 92% of known injection probes. Out of 250 probes, how many get through?', '20', '250 &times; 0.08.', ['Pass rate 8%.', '250 &times; 0.08.', eq('20 probes')], check=20)
K.calc('h', 'A detector flags 99% of injection probing clients and 0.1% of normal clients. 1 in 2,000 clients probes. P(probing | flagged)? Round to 3 decimals.', '0.331', 'Bayes.', ['P(flag) = 0.0005 &times; 0.99 + 0.9995 &times; 0.001 = 0.0014945.', '0.000495 / 0.0014945.', eq('&asymp; 0.331')], check=round(0.0005 * 0.99 / (0.0005 * 0.99 + 0.9995 * 0.001), 3))
K.calc('h', 'A least privilege account can touch 4 of 60 tables. What fraction of tables is out of reach if the app is misused? Give a percent, 2 decimals.', '93.33', '56 / 60.', ['Out of reach: 56.', '56 / 60 = 0.9333.', eq('93.33%')], check=round(56 / 60 * 100, 2))

# ------------------------------------------------------------------------------------------------ assignments
K.assign('sort_map', 'e', 'A safe sort mapper',
         '<p>Write <code>order_clause(choice)</code>. Map "name" to <code>"ORDER BY name"</code>, "city" to <code>"ORDER BY city"</code> and "newest" to <code>"ORDER BY id DESC"</code>. For anything else return None. Never put the choice itself into the result.</p>',
         '''
def order_clause(choice):
    # your code here
    pass
''', [('order_clause("name")', 'ORDER BY name'), ('order_clause("newest")', 'ORDER BY id DESC'), ('order_clause("price")', None), ('order_clause("")', None)],
         '''
ALLOWED = {"name": "name", "city": "city", "newest": "id DESC"}

def order_clause(choice):
    col = ALLOWED.get(choice)
    return None if col is None else "ORDER BY " + col
''', 'A dict from choice to fixed text, and .get to refuse the rest.', '<p>Only text you wrote yourself ever reaches the query, which is the whole point of an allow list.</p>')
K.assign('bursts', 'm', 'Database error burst detector',
         '<p>Write <code>bursty(events, limit)</code>. events is a list of <code>(client, error_type)</code>. Return the sorted list of clients with at least limit events whose error_type is "db_syntax".</p>',
         '''
def bursty(events, limit):
    # your code here
    pass
''', [('bursty([("a", "db_syntax"), ("a", "db_syntax"), ("b", "timeout")], 2)', ['a']),
      ('bursty([("a", "db_syntax"), ("b", "db_syntax")], 2)', []), ('bursty([], 1)', [])],
         '''
def bursty(events, limit):
    count = {}
    for client, err in events:
        if err == "db_syntax":
            count[client] = count.get(client, 0) + 1
    return sorted(c for c, n in count.items() if n >= limit)
''', 'Count only db_syntax events per client, then filter by the limit.', '<p>In a SIEM this is one short rule, and it catches most automated injection probing.</p>')

K.must('A05:2025', 'Injection: input glued into code for another interpreter (SQL, shell, template, NoSQL, LDAP, logs). Heartland 2008, TalkTalk 2015 (400,000 pounds), MOVEit CVE-2023-34362.')
K.must('SQL fix', 'Parameterised queries everywhere (? in sqlite3, setString in JDBC, $1 in node-postgres). ORMs are safe unless raw SQL glues text. No hand escaping.')
K.must('Allow lists and privilege', 'Column names and sort options through allow lists. Validate type, length, format. Least privilege database accounts. Generic errors.')
K.must('Commands', 'Prefer libraries. Else argument lists with no shell. Alert when a web server starts a shell (Sysmon event ID 1, EDR).')
K.must('Detect', 'Bursts of database syntax errors per client, WAF with OWASP Core Rule Set as an extra layer, large query results, new files in web folders.')

T = K.topic(
    slug='eh-injection', topic='eh-injection', step=(2, 'Keeping input as data', 'eh-w2', 'Injection, XSS, CSRF and file uploads: making sure what users send can never act as code.', 'Defending web applications'),
    title='Injection defence: parameterised queries, safe commands and detection (OWASP A05:2025)', short='Injection defence', badge='2.1', minutes=75,
    lead='How defenders keep user input as data: parameterised queries in Python, Java and JavaScript, allow lists and least privilege, safe ways to run programs, templates, NoSQL and logs, and detecting probing with error bursts, a WAF and Sysmon.',
    desc='injection, A05:2025, SQL injection, parameterised query, prepared statement, placeholder, ORM, raw SQL, allow list, least privilege, command injection, argument list, shell, template injection, NoSQL injection, log injection, WAF, ModSecurity, OWASP Core Rule Set, Sysmon, Heartland, TalkTalk, MOVEit, Equifax, Struts',
    summary='Why injection happens, parameterised queries, allow lists and least privilege, command injection defence, other interpreters, detection and team roles.',
    keywords=['injection', 'SQL injection', 'parameterised query', 'command injection', 'WAF', 'A05:2025'],
    recap='<p>Keep code and data apart with parameters and argument lists, allow list anything that must be code, run with least privilege, and watch for error bursts and web servers starting shells.</p>',
    added='2026-12-02')
