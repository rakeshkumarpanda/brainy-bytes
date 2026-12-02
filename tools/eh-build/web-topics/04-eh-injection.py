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
{talk('Injection is one of the oldest web weaknesses, and it is still in the OWASP Top 10 for 2025, at number five. The idea is simple. Programs often build commands for other systems, such as a database query, a shell command or a page template, by joining their own fixed text with text that came from a user. If that user text is glued straight in, a careful choice of characters can make the other system read part of it as instructions instead of plain data. The defence is equally simple in principle: keep code and data apart, so user input is always treated as data. Real cases show the cost of forgetting. In 2008 Heartland Payment Systems lost about 130 million card numbers after a SQL injection. In 2015 the UK telecom company TalkTalk was breached through SQL injection, and the regulator fined it 400,000 pounds. In 2023 a SQL injection flaw in the MOVEit Transfer file sharing product, CVE-2023-34362, was used to steal data from a very large number of organisations around the world.')}
{risk('If user input is glued into a database query, a command or a template, it can change what that query or command does, which can expose, change or delete data, or run programs on the server.')}
{wwh('Injection happens when untrusted input is mixed into code for another interpreter, such as SQL, a shell or a template, and changes its meaning.',
     'It can expose or change entire databases or run commands on the server, and it is easy to introduce with a single line of string joining.',
     'Use parameterised queries and safe APIs that keep data separate, validate input against allow lists, run with least privilege, and watch for error bursts.')}
{table(['Kind of injection', 'Where input is glued', 'The safe way'], [
    ['SQL injection', 'Database queries', 'Parameterised queries or a safe ORM'],
    ['OS command injection', 'Shell command lines', 'Library calls, or argument lists with no shell'],
    ['Template injection', 'Server side page templates', 'Never build templates from input, pass input as variables'],
    ['NoSQL injection', 'Query objects in document databases', 'Validate types, reject operators in user data'],
    ['LDAP injection', 'Directory search filters', 'Escape with the library’s filter encoder'],
    ['Log injection', 'Log lines', 'Encode newlines and control characters before logging']])}
''', kw=['injection', 'A05:2025', 'SQL injection', 'command injection', 'template injection', 'NoSQL injection', 'LDAP injection', 'log injection', 'Heartland', 'TalkTalk', 'MOVEit', 'CVE-2023-34362'])

K.lesson('param', 'The fix that works: parameterised queries', f'''
{talk('A parameterised query, also called a prepared statement, sends the database two things separately: the fixed query with placeholders, and the values. The database prepares the query’s structure first, so whatever the values contain, they can only ever be values. You do not need to escape anything yourself. The animation shows the difference with a perfectly ordinary name, O’Brien. Glued into the query, the apostrophe ends the text early and the query breaks, which proves that input reached the code. As a parameter, the same name simply works. Every mainstream language and database library supports parameters, and most ORMs, such as Django’s or SQLAlchemy, use them automatically unless you write raw SQL by hand.')}
{viz('ehparam')}
{run('param_sqlite')}
{show('the same fix in Java', FIX_JAVA, {2: 'The question mark is a placeholder, not text.', 4: 'setString sends the value separately as data.'}, 'java')}
{show('the same fix in JavaScript (Node.js)', FIX_JS, {2: 'PostgreSQL numbers its placeholders: $1, $2 and so on.', 3: 'The values travel in their own array.'}, 'javascript')}
{note('Escaping quotes by hand is fragile and differs per database. Treat it only as a last resort for old code you cannot change yet.', 'warn')}
''', kw=['parameterised query', 'prepared statement', 'placeholder', 'sqlite3', 'JDBC', 'PreparedStatement', 'node-postgres', 'ORM', 'SQLAlchemy', 'Django ORM', 'escaping'])

K.lesson('allow', 'Allow lists, least privilege and raw SQL traps', f'''
{talk('Placeholders hold values, but they cannot hold names of tables or columns, or keywords such as ASC and DESC. When a user chooses how to sort a list, map their choice to a fixed set of known column names, an allow list, and refuse anything else. Input validation in general is a strong second layer: a postcode should look like a postcode, a quantity should be a small positive number. The third layer is least privilege. The database account used by the web app should be able to read and write only the tables it needs, never drop tables or read system tables, so even a mistake does limited damage. Finally, watch for raw SQL inside ORM code, which is where most modern SQL injection bugs hide.')}
{run('order_by')}
{steps('Layers against SQL injection', ['Parameterised queries for every value, everywhere.',
       'Allow lists for any table names, column names or sort directions chosen by users.',
       'Validate input type, length and format at the edge.',
       'A database account with only the rights the app needs.',
       'Code review and automated scanning (SAST) that flag string building near query calls.',
       'Generic error pages, so database messages never reach users.'])}
{table(['Trap', 'Looks like', 'Safe version'], [
    ['Raw SQL in an ORM', 'db.raw("... WHERE id = " + id)', 'db.raw("... WHERE id = ?", [id])'],
    ['Formatted strings', 'f"... WHERE name = &#39;{name}&#39;"', 'Placeholder plus a values tuple'],
    ['Sort column from the user', '"ORDER BY " + request_sort', 'Map through an allow list'],
    ['LIKE searches', '"LIKE &#39;%" + term + "%&#39;"', 'Placeholder, with the % added to the value']])}
''', kw=['allow list', 'input validation', 'least privilege', 'database account', 'ORDER BY', 'raw SQL', 'ORM', 'SAST', 'code review', 'LIKE'])

K.lesson('cmd', 'Command injection defence', f'''
{talk('Sometimes apps run other programs, for example to resize an image or check a network address. If the app builds one command line by gluing in user text and hands it to a shell, the shell reads special characters in that text as instructions. Even an innocent file name with spaces gets split into several words, as the program below shows. The best defence is not to call a shell at all: use a library that does the job directly, such as an image library instead of an image command. If you must run a program, pass an argument list, which every language supports, so each piece of user text stays exactly one argument, and turn shell mode off. Add an allow list for what the input may look like, and run the app as an account with as few rights as possible. Detection is strong here, because a web server process starting a shell is rare in normal operation, and Sysmon event ID 1 records exactly that.')}
{run('shell_split')}
{versus('Running another program', ['', 'Glued command line', 'Argument list, no shell', 'Library call'], [
    ['Example', 'shell runs "convert " + name', 'run(["convert", name, "out.png"])', 'Image.open(name).save("out.png")'],
    ['Shell reads special characters', 'Yes', 'No', 'No shell at all'],
    ['Spaces in names', 'Break it', 'Work', 'Work'],
    ['Risk', 'High', 'Low', 'Lowest']],
    'Prefer a library. If you must run a program, use an argument list with the shell turned off.')}
{detect('Signals of command injection attempts', [
    ['Web server process starts a shell or a system tool', 'Sysmon event ID 1, EDR process trees', 'High priority alert, isolate the server, investigate'],
    ['Unusual outbound connection from the web server', 'Firewall and proxy logs, Sysmon event ID 3', 'Block, check what ran'],
    ['Bursts of validation errors on fields that feed commands', 'Application logs', 'Alert and review the client'],
    ['New files in the web folder', 'File integrity monitoring', 'Compare with the release, remove and investigate']])}
''', kw=['command injection', 'shell', 'argument list', 'shlex', 'subprocess', 'shell=False', 'library call', 'Sysmon event ID 1', 'process tree', 'EDR', 'least privilege'])

K.lesson('other', 'Templates, NoSQL, logs and other interpreters', f'''
{talk('The same rule applies to every interpreter. Server side template engines such as Jinja2, Twig or FreeMarker are powerful mini languages. If an app builds a template from user text, the user text can become template code. Always pass user input into templates as variables, never as part of the template itself. Document databases such as MongoDB use query objects, and if an app copies a whole request object into a query, a user can send query operators where a plain value was expected, so check that each value has the expected type. Log files are an interpreter of a kind too: if input contains a new line, it can create a fake log entry, so encode control characters before logging. Even the Log4Shell flaw of 2021 was a kind of injection, because a logging library interpreted special text inside the messages it was asked to log.')}
{table(['Interpreter', 'Unsafe habit', 'Safe habit'], [
    ['Template engine', 'Building the template text from input', 'Fixed templates, input passed as variables, auto escaping on'],
    ['MongoDB and other document stores', 'Passing request objects straight into queries', 'Check that values are strings or numbers, not objects'],
    ['Logs', 'Writing raw input with new lines', 'Encode CR and LF, use structured JSON logging'],
    ['XML parsers', 'Allowing external entities', 'Turn off DTDs and external entities'],
    ['Expression languages (OGNL, SpEL)', 'Evaluating user text', 'Never evaluate input. Patch frameworks quickly (Struts CVE-2017-5638, Equifax 2017)']])}
''', kw=['template injection', 'SSTI', 'Jinja2', 'NoSQL injection', 'MongoDB', 'log injection', 'CRLF', 'structured logging', 'XXE', 'OGNL', 'Struts', 'Equifax', 'Log4Shell'])

K.lesson('detect', 'Detecting and blocking injection attempts', f'''
{talk('Good code is the real fix, but defenders also want to see attempts. Probing for injection usually produces errors: database syntax errors, validation failures and server errors, often in bursts from one client. Normal users almost never trigger database syntax errors, so counting them per client is a strong signal with few false alarms. A web application firewall, WAF, such as ModSecurity with the OWASP Core Rule Set, can block many well known injection patterns and log the rest, which buys time when a flaw is found before the code can be fixed. Treat the WAF as a seat belt, not the brakes.')}
{run('waf_log')}
{detect('Where injection shows up', [
    ['Bursts of database syntax errors from one client', 'Application and database error logs', 'Alert, check that client’s successful requests too'],
    ['WAF rule matches for SQL or shell patterns', 'WAF logs (ModSecurity with the OWASP Core Rule Set)', 'Review, block repeat sources, find and fix the endpoint'],
    ['Unusually large query results or slow queries', 'Database monitoring', 'Check for data being pulled out'],
    ['Web server starting shells or tools', 'Sysmon, EDR', 'Treat as a likely compromise']])}
{attck([
    ['Initial Access: exploit public facing application (T1190)', 'Harden: parameters and allow lists. Detect: error bursts, WAF.'],
    ['Execution: command and scripting interpreter (T1059)', 'Detect: web server process spawning a shell. Isolate: least privilege service account.'],
    ['Collection and Exfiltration', 'Detect: unusual query volume and large responses.']])}
''', kw=['detection', 'WAF', 'ModSecurity', 'OWASP Core Rule Set', 'error bursts', 'database monitoring', 'T1190', 'T1059', 'virtual patching'])

K.lesson('teams', 'Red, Blue and Purple on injection', f'''
{teams('With written permission and on a test copy, checks every input that reaches a query, command or template, and reports each finding with the code line that builds the string.',
       'Uses parameters everywhere, adds SAST rules that flag string building near query and command calls, keeps WAF and error burst alerts tuned, and watches for web servers starting shells.',
       'Agrees a harmless probe, such as a name with an apostrophe on a test endpoint, and checks that it is handled correctly, logged and, where expected, alerted.')}
{talk('Injection is a good example of how the three teams turn one finding into a lasting fix. A Red team finding names the exact line that glues input. The Blue team fixes that line, then adds a scanning rule so the same pattern is flagged in every future pull request, and an alert so attempts are seen. The Purple team proves both work with an agreed, harmless test.')}
{lab('In your own DVWA, set the security level to low and then to impossible, and read the source code that DVWA shows for its SQL injection page at each level. Find the exact line where the impossible level uses a prepared statement. Then switch on your Suricata sensor from the home lab and watch which of DVWA’s own guided exercises raise alerts.')}
''', kw=['red team', 'blue team', 'purple team', 'SAST rule', 'DVWA', 'impossible level', 'prepared statement', 'Suricata'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner understands that input must never become code, and can spot string joining near a query. A student writes parameterised queries in several languages and uses allow lists. A professional sets up scanning rules, least privilege databases and detection. An expert designs frameworks and languages that make injection impossible by default.')}
{ladder(
    '<p>Keep code and data apart. Never glue user text into queries or commands. An apostrophe in a name should never break anything.</p>',
    '<p>Parameterised queries in Python, Java and JavaScript, allow lists for column names, argument lists without a shell, template variables, type checks for NoSQL.</p>',
    '<p>SAST rules, least privilege database accounts, WAF tuning, error burst alerts, Sysmon process alerts on web servers.</p>',
    '<p>Design safe by construction APIs and query builders, typed query languages, and research automatic detection of injection paths in large codebases.</p>')}
{grow('Spot glued input near queries and commands.', 'Write parameterised queries and safe command calls.', 'Build scanning and detection for a whole codebase.')}
''', kw=['beginner', 'expert', 'secure coding career'])

K.lesson('recap', 'Chapter summary', f'''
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
