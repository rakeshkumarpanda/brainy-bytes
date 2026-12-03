# Data 1.1: test data. Facts from the JMeter 5.6.3 component reference (CSV Data Set Config: lines read at the start
# of each iteration, file opened once and shared by default, header line when Variable Names is empty, quoted data,
# Recycle on EOF, Stop thread on EOF, <EOF> value and csvdataset.eofstring, sharing modes, relative paths resolved
# from the test plan, distributed tests need the file on each server, the advice to make data in advance; Counter,
# Random Variable) and functions.html (__Random, __RandomString, __UUID, __time, __timeShift, __threadNum, __counter,
# __CSVRead, __StringFromFile, __intSum, __jexl3, __groovy, __P). All three plans ran for real.
from cvkit import Kit, ladder, note, deep, table, viz, eq, steps
from coreaikit import recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see, jplan, term, cfg, gotcha, show
import jmx as J

chapter('jm-csv')
K = Kit()

USERS = 'asha,pen\nravi,bag\nmeera,box\njohn,crayons\npriya,bottle\n'

K.code('make', r'''
# Make test data in advance with Python: cheaper than making it inside JMeter during the test
import csv, io, random
random.seed(3)
words = ["pen", "bag", "box", "crayons", "bottle", "notebook"]
out = io.StringIO()
w = csv.writer(out)
w.writerow(["username", "word"])          # a header line: leave Variable Names empty in JMeter
for i in range(1, 6):
    w.writerow([f"user{i:03d}", random.choice(words)])
print(out.getvalue())
''')

K.code('need', r'''
# How many lines do you need so no two users share a login during the test?
threads, loops = 200, 15
unique_per_iteration = threads * loops
print("lines needed when every iteration logs in as a new user:", unique_per_iteration)
print("lines needed when each thread keeps one user (Once Only login):", threads)
''')

CSVPLAN = J.plan('Data driven shoppers', [
    J.defaults('localhost', 8080),
    J.csv('users.csv', 'username,word', name='CSV Data Set Config users.csv'),
    J.group('Shoppers', users=3, ramp=1, loops=2, kids=[
        J.http('Login ${username}', '/api/login', method='POST', body='{"username":"${username}","password":"secret"}', kids=[
            J.headers([('Content-Type', 'application/json')], name='JSON header'), J.assert_text('"user": "${username}"', name='Logged in as ${username}')]),
        J.http('Search ${word}', '/api/products?q=${word}', kids=[J.assert_text('"name"', name='At least one product')]),
        J.timer(200)])])

EOFPLAN = J.plan('Run out of data', [
    J.defaults('localhost', 8080),
    J.csv('users.csv', 'username,word', recycle=False, stop=True, name='CSV no recycle, stop thread on EOF'),
    J.group('Shoppers', users=4, ramp=1, loops=2, kids=[
        J.http('Login ${username}', '/api/login', method='POST', body='{"username":"${username}","password":"secret"}', kids=[
            J.headers([('Content-Type', 'application/json')], name='JSON header')])])])

FUNCS = J.plan('Functions in action', [
    J.group('Show functions', users=2, ramp=0, loops=2, kids=[
        J.jsr_sampler('Print functions',
                      'log.info("thread=" + args[0] + " random=" + args[1] + " counter=" + args[2] + " uuid length=" + args[3].length() + " time format ok=" + (args[4] ==~ /\\d{4}-\\d{2}-\\d{2}/))',
                      params='${__threadNum} ${__Random(1,6)} ${__counter(FALSE,)} ${__UUID()} ${__time(yyyy-MM-dd)}')])])

K.lesson('why', 'Why every user needs different data', f'''
{talk('If all your virtual users log in as the same person and search for the same word, the test lies. The server keeps the answer in a cache after the first request, so every later request is very fast, much faster than on a real day when thousands of different people search for different things. Some systems also block one account that logs in from many places at once. So each virtual user needs its own data: a user name, a password, a search word, a product id. The CSV Data Set Config reads them from a simple text file, one line per user.')}
{table(['Same data for everyone', 'Different data per user'], [
    ['Caches make the server look fast', 'Caches behave like on a real day'],
    ['One account locked or shared by many threads', 'Each thread has its own account'],
    ['One database row updated by everybody, causing lock waits', 'Load spread over many rows'],
    ['Bugs with special names or long values never show', 'Edge cases appear in the data']])}
{run('make')}
''', kw=['test data', 'data driven', 'parameterisation', 'cache', 'unique users'])

K.lesson('fields', 'CSV Data Set Config, field by field', f'''
{talk('Add it with right click, Add, Config Element, CSV Data Set Config. Give the file name, the variable names separated by commas, and the delimiter. Every iteration, each thread reads the next line and the values land in variables like dollar brace username. Lines are read at the start of each iteration. By default the file is opened once and shared by all threads, so no two threads get the same line at the same time. When the file ends, Recycle on EOF starts again from the top. If you turn recycle off, the values become the text EOF in angle brackets, or, with Stop thread on EOF, the thread stops. Use the animation to try every option.')}
{viz('jmcsv')}
{cfg('CSV Data Set Config fields', [
    ('Filename', 'users.csv', 'Relative paths are resolved from the folder of the test plan'),
    ('File encoding', 'UTF-8', 'Set it, so names with accents read correctly'),
    ('Variable Names', 'username,word', 'Empty means the first line of the file holds the names'),
    ('Ignore first line', 'False', 'True skips a header when you also typed the names'),
    ('Delimiter', ',', 'Type a backslash and t for a tab'),
    ('Allow quoted data?', 'False', 'True lets a value in double quotes contain the delimiter'),
    ('Recycle on EOF?', 'True', 'Start again at the top when the file ends'),
    ('Stop thread on EOF?', 'False', 'True stops the thread when the file ends and recycle is off'),
    ('Sharing mode', 'All threads', 'Or Current thread group, Current thread, or a name you choose')])}
{gotcha('In a distributed test, each load machine reads its own copy of the file at the same relative path. Give each machine a different file, or every machine will use the same users.')}
''', kw=['CSV Data Set Config', 'Variable Names', 'delimiter', 'Recycle on EOF', 'Stop thread on EOF', 'Sharing mode', 'EOF', 'quoted data'])

K.lesson('real', 'Real runs: data driven users and running out of data', f'''
{talk('The first run reads users dot csv with five lines. Three threads run two loops, so six iterations read six lines and the file recycles once. The sampler names contain the variables, for example Login dollar brace username, so each user gets its own row in the table and you can see which data was used. The second run turns recycle off and stops threads at the end of the file: four threads with two loops want eight lines, there are five, so only five logins happen and the threads stop.')}
{show('users.csv', USERS, lang='csv')}
{jplan('csv', 'Three users, two loops, data from users.csv', CSVPLAN, notes=[
    ('CSV Data Set Config users.csv', 'Variables username and word, shared by all threads, recycle on.'),
    ('Login ${username}', 'POST with the user from the file. The assertion checks the shop answered for that user.'),
    ('Search ${word}', 'Searches for the word from the same line.')], extra_files={'users.csv': USERS})}
{jplan('eof', 'Four users, two loops, five lines, no recycle', EOFPLAN, notes=[
    ('CSV no recycle, stop thread on EOF', 'When the five lines are used up, the next thread that reads stops.')], extra_files={'users.csv': USERS})}
{run('need')}
''', kw=['real run', 'users.csv', 'data driven login', 'EOF stop thread', 'variable in label'])

K.lesson('funcs', 'Functions: data made during the test', f'''
{talk('Functions are small helpers written as dollar brace, two underscores, a name and arguments in brackets. JMeter replaces them with a value when the sampler runs. Underscore underscore Random gives a random number in a range. UUID gives a unique id, handy for order references. Time gives the current time in any format, and timeShift a date in the future or past. threadNum gives the number of the thread, and counter a number that goes up. In the real run below, a JSR223 Sampler received five functions as parameters and wrote their values to the log, so you see what each one returned in each thread.')}
{table(['Function', 'Returns', 'Example'], [
    ['<code>${__Random(1,6)}</code>', 'A random whole number from 1 to 6', '4'],
    ['<code>${__RandomString(8,abcdef0123456789)}</code>', 'A random string from those characters', '3fa09c1e'],
    ['<code>${__UUID()}</code>', 'A unique id', '9b1f0a2c-...'],
    ['<code>${__time(yyyy-MM-dd)}</code>', 'Current time in a format', '2026-12-03'],
    ['<code>${__timeShift(yyyy-MM-dd,,P7D,,)}</code>', 'Date 7 days from now', 'a week later'],
    ['<code>${__threadNum}</code>', 'Number of this thread in its group', '2'],
    ['<code>${__counter(FALSE,)}</code>', 'A counter shared by all threads (TRUE: one per thread)', '1, 2, 3'],
    ['<code>${__intSum(2,3)}</code>', 'Sum of whole numbers', '5'],
    ['<code>${__CSVRead(file.csv,0)}</code>', 'A column of the current line of a file', 'asha'],
    ['<code>${__P(users,1)}</code>', 'A property with a default', '1'],
    ['<code>${__jexl3(...)}</code>, <code>${__groovy(...)}</code>', 'The result of an expression', 'true']])}
{jplan('funcs', 'Five functions printed by two threads', FUNCS, notes=[
    ('Print functions', 'A JSR223 Sampler. Its Parameters field holds the functions, the script reads them as args[0] to args[4] and logs them.')])}
{note('Functions are worked out each time the field is used. In a JSR223 script, do not write functions or ${{}} inside the script text: pass them in the Parameters field like this, or use vars.get, because the script is compiled and cached once.', 'warn')}
''', kw=['functions', '__Random', '__UUID', '__time', '__timeShift', '__threadNum', '__counter', '__RandomString', '__CSVRead', 'function helper'])

K.lesson('more', 'Counter, Random Variable and other data tools', f'''
{talk('Two config elements make simple data without a file. The Counter gives a number that goes up by a step, shared by all threads or one per user, with an optional format like 000 for 001, 002. The Random Variable gives a random number in a range, per thread or shared. The Function Helper dialog under Tools builds a function call for you and lets you test it before you paste it. For big tests, make the data in advance with a script, because making unique random values during a run costs CPU on the load machine.')}
{cfg('Counter fields', [
    ('Starting value', '1', 'First number'),
    ('Increment', '1', 'Step'),
    ('Maximum value', '(empty)', 'Wraps back to the start after this'),
    ('Number format', '000', 'Gives 001, 002 and so on'),
    ('Exported Variable Name', 'n', 'Read it as ${{n}}'),
    ('Track counter independently for each user', 'unticked', 'Ticked: each thread counts on its own')])}
{steps('Test a function before you use it', [
    'Open <b>Tools, Function Helper Dialog</b>.',
    'Pick a function, for example __timeShift, and fill its arguments.',
    'Click <b>Generate</b>. The result box shows the value it gives right now, and the function call is copied for you to paste.'])}
''', kw=['Counter', 'Random Variable', 'Function Helper Dialog', 'prepare data in advance'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner reads users from a CSV file. A student knows every option, uses header lines and picks recycle and sharing on purpose. A professional sizes the data for the whole test, generates it in advance and keeps different files per load machine. An expert builds data from production shapes, with long names, special characters and realistic hot and cold items, and resets the system data between runs.')}
{ladder(
    '<p>CSV Data Set Config with user names and passwords.</p>',
    '<p>Header lines, recycle and stop, sharing modes, functions like __Random and __UUID.</p>',
    '<p>Data sized for threads &times; loops, made in advance, one file per load machine.</p>',
    '<p>Production shaped data with edge cases and a data reset before each run.</p>')}
{grow('Drive a login from users.csv.', 'Use __UUID for order references.', 'Generate 1,000 users with a script.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Different data per user</b> keeps caches and locks realistic.',
    '<b>CSV Data Set Config</b>: one line per thread per iteration, shared file by default.',
    '<b>EOF</b>: recycle, or &lt;EOF&gt; values, or stop the thread.',
    '<b>Functions</b>: __Random, __UUID, __time, __timeShift, __threadNum, __counter, __P.',
    '<b>Big tests</b>: make data in advance, size it as threads &times; loops when every iteration needs a new user.'],
    'Data 1.2: extractors.')}
{files('Two tasks: assign CSV lines to threads and size the data.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Why give each virtual user different data?', ['It looks nice', 'Same data makes caches and locks behave unlike a real day', 'JMeter needs it', 'It saves memory'], 1, 'Realism.', 'Different users, words and ids.')
K.quiz('e', 'Which element reads users from a file?', ['HTTP Header Manager', 'CSV Data Set Config', 'Counter', 'Debug Sampler'], 1, 'CSV.', 'One line per iteration.')
K.quiz('e', 'When is a new CSV line read?', ['Every request', 'At the start of each iteration of a thread', 'Once per test', 'Only in setUp'], 1, 'Per iteration.', 'All samplers in the loop share that line.')
K.quiz('m', 'Variable Names left empty means', ['No variables', 'The first line of the file is used as the names', 'An error', 'Random names'], 1, 'Header line.', 'Then do not tick Ignore first line.')
K.quiz('m', 'Recycle off, Stop thread off, the file ends. The variables become', ['Empty', '<EOF>', 'The first line', 'null'], 1, '<EOF>.', 'Change it with csvdataset.eofstring.')
K.quiz('m', 'Which function gives a unique id for an order reference?', ['__Random', '__UUID', '__threadNum', '__P'], 1, 'UUID.', 'Random can repeat.')
K.quiz('m', 'Sharing mode Current thread means', ['All threads share one pointer', 'Each thread reads the file from its own start', 'Only one thread reads', 'The file is skipped'], 1, 'Per thread.', 'Often used with a file per thread.')
K.quiz('h', 'Distributed test with 3 load machines and the same users.csv on each. Problem?', ['None', 'Every machine uses the same users at the same time', 'Files cannot be read', 'Only one machine runs'], 1, 'Copies.', 'Split the file per machine.')
K.quiz('h', 'Why pass functions to a JSR223 script through Parameters instead of writing them inside the script?', ['Style only', 'The script is compiled and cached once, so values written into the text would be frozen or break caching', 'Parameters are faster to type', 'It is required for CSV'], 1, 'Caching.', 'Use args or vars.get.')
K.quiz('h', '__counter(FALSE,) with 2 threads, 2 loops each gives', ['The same numbers in each thread', 'Four different numbers from one shared sequence', 'Always 1', 'An error'], 1, 'FALSE means shared.', 'In the real run the four calls printed 2, 3, 4 and 5. TRUE gives one counter per thread.')
K.quiz('x', 'Interview: 500 users run for 30 minutes and each login must be a different account. How do you plan the data?', ['Use one account', 'Count logins (threads &times; iterations or once per thread), generate that many accounts in advance, put them in a CSV with stop on EOF so reuse is impossible, and split files per load machine', 'Use __Random for names', 'Record more'], 1, 'Size it.', 'Make data before the test.')

K.calc('e', '3 threads, 2 loops. Lines read from the CSV?', '6', 'One per iteration.', ['3 &times; 2.', '= 6.', eq('6 lines')], check=6)
K.calc('e', '5 lines, 6 lines read with recycle on. Which line does the 6th read get?', '1', 'Back to the top.', ['Lines 1 to 5 used.', 'Recycle starts again.', eq('line 1')], check=1)
K.calc('m', '4 threads, 2 loops, 5 lines, no recycle, stop on EOF. Logins done?', '5', 'Lines run out.', ['8 reads wanted.', 'Only 5 lines.', eq('5 logins, then threads stop')], check=5)
K.calc('m', '200 threads, 15 loops, new user every iteration. Lines needed?', '3000', 'Multiply.', ['200 &times; 15.', '= 3,000.', eq('3,000 lines')], check=3000)
K.calc('h', 'Same test split over 3 load machines. Lines per machine file, rounded up?', '1000', 'Divide.', ['3,000 / 3.', '= 1,000.', eq('1,000 lines each')], check=1000)
K.calc('h', '__Random(1,6) for a product id. Chance two given requests pick the same product, in percent? 1 decimal.', '16.7', 'One in six.', ['Second must equal first.', '1 / 6.', eq('16.7%')], check=16.7)

K.assign('lines', 'm', 'Which line does each thread read?',
         '<p>Write <code>assign(n_lines, threads, loops, recycle)</code> for sharing mode All threads, where reads happen loop by loop and thread by thread in order. Return a list of line numbers (from 1) in reading order. When the file ends and recycle is False, use 0 for <code>&lt;EOF&gt;</code>.</p>',
         '''
def assign(n_lines, threads, loops, recycle):
    # your code here
    pass
''', [('assign(5, 3, 2, True)', [1, 2, 3, 4, 5, 1]), ('assign(3, 2, 2, False)', [1, 2, 3, 0]), ('assign(2, 1, 3, True)', [1, 2, 1])],
         '''
def assign(n_lines, threads, loops, recycle):
    out, ptr = [], 0
    for _ in range(loops * threads):
        if ptr >= n_lines:
            if recycle:
                ptr = 0
            else:
                out.append(0)
                continue
        ptr += 1
        out.append(ptr)
    return out
''', 'Keep one pointer for the whole file.', '<p>In a real run the order of threads can vary, but the count of lines read is the same.</p>')
K.assign('size', 'e', 'Size the data file',
         '<p>Write <code>lines_needed(threads, loops, per_iteration)</code>. If per_iteration is True every iteration needs a new line, else each thread needs one line. Return the number of lines.</p>',
         '''
def lines_needed(threads, loops, per_iteration):
    # your code here
    pass
''', [('lines_needed(200, 15, True)', 3000), ('lines_needed(200, 15, False)', 200), ('lines_needed(1, 1, True)', 1)],
         '''
def lines_needed(threads, loops, per_iteration):
    return threads * loops if per_iteration else threads
''', 'Two cases.', '<p>Plan the data before the test, not during it.</p>')

K.must('Why', 'Different data per user keeps caches, sessions and database locks realistic.')
K.must('CSV Data Set Config', 'Filename, encoding, Variable Names (empty = header line), delimiter, quoted data, recycle, stop thread, sharing mode. A line per thread per iteration.')
K.must('EOF', 'Recycle on: start again. Off: <EOF> values, or stop the thread if Stop thread on EOF is ticked.')
K.must('Functions', '__Random, __RandomString, __UUID, __time, __timeShift, __threadNum, __counter, __intSum, __CSVRead, __P, __jexl3, __groovy. Tools, Function Helper Dialog.')
K.must('At scale', 'Make data in advance, size it, one file per load machine in distributed tests.')

T = K.topic(
    slug='jm-csv', topic='jm-csv', step=(1, 'Test data and extraction', 'jm-d1', 'Feed each user its own data, catch values from responses and handle dynamic tokens.', 'Data and scripting'),
    title='Test data: CSV files, functions and counters', short='CSV data and functions', badge='1.1', minutes=40,
    lead='Why every virtual user needs its own data, every field of the CSV Data Set Config, real data driven runs, what happens at the end of the file, and the functions that make data during a test.',
    desc='JMeter test data, CSV Data Set Config, variable names, delimiter, recycle on EOF, stop thread on EOF, sharing mode, data driven testing, functions, __Random, __UUID, __time, __timeShift, __threadNum, __counter, __RandomString, __CSVRead, Counter, Random Variable, Function Helper Dialog',
    summary='Feed every virtual user its own data from CSV files and functions.',
    keywords=['CSV Data Set Config', 'recycle on EOF', '__Random', '__UUID', 'data driven'],
    recap='<p>Give each user its own line from a CSV file, choose recycle and stop on purpose, use functions for unique values, and make big data sets before the test.</p>',
    added='2026-12-03')
