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
<h3>200 people with the same name</h3>
<p>A new library is trying out its lending system. The director asks 200 volunteers. For the sake of simplicity each one gets the same card, number 0001, and all are to fetch the same book, &ldquo;The Little Prince&rdquo;.</p>
<p>It works wonderfully. After the first time the librarian leaves the book lying on the counter, since it will be asked for again immediately. No walking to the shelf, no searching. Each loan takes four seconds. The director writes, &ldquo;900 loans per hour.&rdquo;</p>
<p>On the opening day 200 people with 200 names come, and they want 200 different books. The librarian runs up and down the stairs. Each loan takes four minutes.</p>
<p>In a computer the book on the counter is called a cache. What was just asked for remains close at hand. If all your virtual users ask for the same thing, only the very first one really makes work.</p>
{table(['Same data for everyone', 'Different data per user'], [
    ['Caches make the server look fast', 'Caches behave like on a real day'],
    ['One account locked or shared by many threads', 'Each thread has its own account'],
    ['One database row updated by everybody, causing lock waits', 'Load spread over many rows'],
    ['Bugs with special names or long values never show', 'Edge cases appear in the data']])}
<h3>What else goes wrong with only one name</h3>
<p>The second row in the table is a different story. Card 0001 is used by 200 people at the same time. A careful system thinks, &ldquo;Stolen!&rdquo; and blocks it. From then on all of them get an error, and it is not the fault of the load.</p>
<p>The third row: they all change the same entry. 200 people want to write in the same line of the same book. Each has to wait until the one before has put down the pen. This is called a lock. In real life everybody writes on their own page. So you find a traffic jam that does not exist.</p>
<p>And the fourth: with one name you never find out what happens with &ldquo;O&rsquo;Brien&rdquo;, with &ldquo;Müller&rdquo; or with somebody who has six first names. Real lists contain such people.</p>
{run('make')}
<h3>Making a list yourself</h3>
<p>The program writes five lines: user001 to user005, each with a search word at random. In reality you would let it write 5,000. This is the moment at which many people ask for a copy of the real customer data. Do not do it. In a test nobody needs to know what real people are called. Invented names work just as well, and if the file gets lost, nobody is harmed.</p>
<h3>How different is different enough</h3>
<p>Different data does not mean that everybody has to do something unique. In a real shop there are favourites. Of 10,000 products perhaps 200 are looked at all day long, and the others now and then. So a part of the requests really does come from the cache, and this is as it should be.</p>
<p>If you take a different product for each request, all 10,000 of them equally often, then you are being unfair to the server in the other direction. You are testing a shop without favourites. It has to fetch everything from the cellar each time.</p>
<p>The best list is one that looks like yesterday. Ask the people who look after the system for the search words of a day, without names, only the words and how often each came. &ldquo;pen&rdquo; 4,000 times, &ldquo;bag&rdquo; 2,500 times, &ldquo;left-handed scissors&rdquo; twice. Write the words into the file as often as they came, and shuffle it. With this you have favourites, rarities and everything in between, in the right mixture, and you did not have to invent anything.</p>
''', kw=['test data', 'data driven', 'parameterisation', 'cache', 'unique users'])

K.lesson('fields', 'CSV Data Set Config, field by field', f'''
<h3>The roll of numbered tickets</h3>
<p>At the butcher&rsquo;s there is a red box with a roll of numbered tickets. Whoever comes in pulls one. 47. The next one gets 48. Nobody gets the same number, even if two people pull at almost the same time. And when the roll is used up, one puts in a new one and it begins at 1 again.</p>
<p>The CSV Data Set Config is this box. The roll is a text file with one line per person. At the beginning of each round, every virtual user pulls a line.</p>
{viz('jmcsv')}
<h3>Pulling tickets in the animation</h3>
<p>Three lines, two users, three rounds. So six lines are needed, and there are only three. Watch it.</p>
<p>User 1 pulls asha. User 2 pulls ravi. User 1 begins the second round and pulls meera. Now the roll is empty. User 2 pulls, and it begins again at the front: asha.</p>
<p>Remember this: user 1 was first asha and then meera. It is not one person with one name. In each round they are somebody different. If the plan says, &ldquo;sign in once and then go on for ten rounds,&rdquo; then this does not fit. We will come to that.</p>
<p>Second suggestion: no recycling, and stop at the end. Now user 2 finds an empty box in the second round and goes home.</p>
<p>Third: each has a roll of their own. Now both begin with asha. This is sometimes what you want, for example when each is supposed to look at the same ten products. For names it is wrong.</p>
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
<h3>The fields that bring trouble</h3>
<p>The file name is best written without a path if the file is next to the plan. Then it works on every computer. An address such as &ldquo;C: Users Asha Desktop&rdquo; only works on Asha&rsquo;s.</p>
<p>Encoding: write UTF-8. If you leave it empty, then the setting of the computer is taken, and on the server &ldquo;Müller&rdquo; becomes something with question marks. Nobody finds this mistake quickly.</p>
<p>Variable names: username,word. With a comma and without a space after it. If you leave the field empty, the first line of the file is taken as the names. This is elegant, but then the first line really has to be there. Otherwise &ldquo;asha&rdquo; is suddenly the name of a variable.</p>
<p>&ldquo;Allow quoted data&rdquo;: needed if a comma occurs in a value, for example &ldquo;Bag, red&rdquo;. Then the value stands in quotation marks.</p>
{gotcha('In a distributed test, each load machine reads its own copy of the file at the same relative path. Give each machine a different file, or every machine will use the same users.')}
<p>With several computers, each has a roll of its own, and all begin with 1. So divide the file beforehand: the first gets lines 1 to 1,000, the second 1,001 to 2,000. Give each part the same file name, in the same folder, and the plan does not have to be changed.</p>
<h3>Who gets which line</h3>
<p>People often ask how one can make sure that user 1 always gets line 1. The honest answer is: with a shared roll, you cannot. Whoever comes first pulls first. If the test starts today with user 2 being a few thousandths of a second quicker, user 2 gets asha. This is like at the butcher&rsquo;s, and in most cases it does not matter at all.</p>
<p>Sometimes it does matter. Perhaps each user is supposed to keep the same account for the whole day. Then there are three ways. The first: take &ldquo;Current thread&rdquo; and give each their own file, for example users_${{__threadNum}}.csv. The second: do without the file and build the name from the number of the user: user${{__threadNum}} makes user1, user2 and so on. The third: let each pull one line in the first round, keep it in a variable with a different name, and use only this one from then on.</p>
<p>The second is the simplest, and it is enough for most cases. For this the accounts only have to be created with matching names, and this is what you do with the script from the first lesson.</p>
''', kw=['CSV Data Set Config', 'Variable Names', 'delimiter', 'Recycle on EOF', 'Stop thread on EOF', 'Sharing mode', 'EOF', 'quoted data'])

K.lesson('real', 'Real runs: data driven users and running out of data', f'''
<h3>Two rolls in real use</h3>
<p>Five names, and with each a word that they are looking for.</p>
{show('users.csv', USERS, lang='csv')}
{jplan('csv', 'Three users, two loops, data from users.csv', CSVPLAN, notes=[
    ('CSV Data Set Config users.csv', 'Variables username and word, shared by all threads, recycle on.'),
    ('Login ${username}', 'POST with the user from the file. The assertion checks the shop answered for that user.'),
    ('Search ${word}', 'Searches for the word from the same line.')], extra_files={'users.csv': USERS})}
<h3>The first run</h3>
<p>Three users, two rounds. So six lines are needed, and five are there. One is used twice. Which one? The first, since it starts from the front. Look at the table: &ldquo;Login asha: 2&rdquo;, all the others 1.</p>
<p>This is a nice proof, and it is only possible because the name of the variable is written in the name of the request. &ldquo;Login ${{username}}&rdquo; turned into five rows. For a small run this is instructive. For a large one it would be a disaster, since you would get 5,000 rows in the report. So for the real test call it &ldquo;Login&rdquo;.</p>
{jplan('eof', 'Four users, two loops, five lines, no recycle', EOFPLAN, notes=[
    ('CSV no recycle, stop thread on EOF', 'When the five lines are used up, the next thread that reads stops.')], extra_files={'users.csv': USERS})}
<h3>The second run</h3>
<p>Four users, two rounds, so eight lines are wanted. There are five, no recycling, and whoever finds nothing goes home. The result: precisely five sign-ins. Each name once, nobody twice.</p>
<p>This is what you need when something can only be used once. A voucher. An invitation. A seat in the theatre. If the roll began from the front again, the server would say, &ldquo;Voucher has already been redeemed,&rdquo; and you would have errors that you made yourself.</p>
<p>But note: the test ended after five. If you had planned for an hour and the file is empty after ten minutes, then the test is over after ten minutes. JMeter does not complain. It simply becomes quiet.</p>
{run('need')}
<h3>How long the list has to be</h3>
<p>The program calculates two cases. 200 users, 15 rounds. If a new person comes in each round:</p>
<p>200 × 15 = 3,000 lines</p>
<p>If each user signs in once and remains the same person all the time: 200.</p>
<p>The difference is a question of what you want to imitate. A shop with walk-in customers, or an office in which people work all day. For the second case you put the sign-in into a Once Only Controller. But take care. The CSV element still pulls a new line in every round! Your user has signed in as Asha, and in the second round the variable says &ldquo;Ravi&rdquo;, while the cookie is still Asha&rsquo;s. If you need the name later on, save it at the sign-in under a different name, or give each their own fixed line with the thread number.</p>
<h3>Following one line through the test</h3>
<p>Let us follow the third line, &ldquo;meera,box&rdquo;. JMeter opens the file at the beginning and has a finger on line 1. User 1 begins their first round, takes line 1, the finger moves on. User 2 takes line 2. User 3 begins and takes line 3. In this user there are now two variables: username is meera, and word is box.</p>
<p>The first request is the sign-in. In its body it says ${{username}}, and JMeter replaces it by meera just before sending. The assertion below it says that the answer has to contain ${{username}} as well, so meera. This is clever, since with this it is checked whether the shop really let in this person and not somebody else.</p>
<p>The second request searches for ${{word}}, so for box. Both belong together, since they come from the same line. This is the reason why one writes the two into one file next to each other and not into two files. If you took two files, meera would sometimes look for a box and sometimes for a pen, depending on who pulled first.</p>
<p>Then the round is over, and with the next round the user forgets meera and pulls a new line.</p>
''', kw=['real run', 'users.csv', 'data driven login', 'EOF stop thread', 'variable in label'])

K.lesson('funcs', 'Functions: data made during the test', f'''
<h3>Things that one makes up on the spot</h3>
<p>For some things you do not need a list. &ldquo;Think of a number between 1 and 6.&rdquo; &ldquo;Today&rsquo;s date, please.&rdquo; &ldquo;Some word or other that nobody has used yet.&rdquo; A person makes up such things on the spot, and JMeter can do this as well. The little helpers are called functions.</p>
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
<h3>How to read a function</h3>
<p>They all look alike: dollar, bracket, two underscores, the name, and in round brackets what it needs. ${{__Random(1,6)}} reads, &ldquo;Give me a random number from 1 to 6.&rdquo; You can write this in nearly every field: in the path, in the text, in the name of the file.</p>
<p>/api/products/${{__Random(1,6)}} opens a different product each time. With this you have beaten the cache without needing a file.</p>
<p>${{__UUID()}} is good for things that may only exist once, such as an order number. The chance of getting the same one twice is so small that one can forget it.</p>
<p>${{__time()}} without anything in it gives the milliseconds. With yyyy-MM-dd it gives a date. ${{__timeShift(yyyy-MM-dd,,P7D,,)}} gives the date in seven days. P7D means &ldquo;period of seven days&rdquo;. If you test a hotel, you need this, because a booking for yesterday is refused. And a fixed date in the plan works until that day has passed. Then one morning all of your tests are red, and nobody has changed anything.</p>
{jplan('funcs', 'Five functions printed by two threads', FUNCS, notes=[
    ('Print functions', 'A JSR223 Sampler. Its Parameters field holds the functions, the script reads them as args[0] to args[4] and logs them.')])}
<h3>What the run shows</h3>
<p>Two users, two rounds, four samples. In the log there are four lines with five values each. The average says 225 ms, but the median 1. Do you recognise the pattern? Two were slow, with about 449, and two fast. The first time the script language had to be woken up. You know this by now.</p>
{note('Functions are worked out each time the field is used. In a JSR223 script, do not write functions or ${} inside the script text: pass them in the Parameters field like this, or use vars.get, because the script is compiled and cached once.', 'warn')}
<h3>Where not to use a function</h3>
<p>At a value which has to stay the same over several requests. If you write ${{__UUID()}} in the order and again in the question about the order, you get two different ones. Every call makes a new one. In such a case save it once in a variable and use that.</p>
<h3>Dates, the quiet trap</h3>
<p>Dates deserve a paragraph of their own, since they break more tests than anything else. Suppose you test a hotel. Arrival must be in the future, departure after arrival, and at the most 30 days. You write into the plan: 2027-01-10 to 2027-01-12. On that day everything is green. On 11 January everything is red, and it takes somebody half a morning to find out why.</p>
<p>With the function it is ${{__timeShift(yyyy-MM-dd,,P7D,,)}} for the arrival and P9D for the departure. In a week, for two nights, no matter what day it is today.</p>
<p>And if all your users ask for the same week, then you are testing the cache once more. Combine it with a random number: between 7 and 60 days from now. The Function Helper shows you how to put one function inside the other. Try it out there first, look at the result three or four times, and only then copy it into the plan.</p>
''', kw=['functions', '__Random', '__UUID', '__time', '__timeShift', '__threadNum', '__counter', '__RandomString', '__CSVRead', 'function helper'])

K.lesson('more', 'Counter, Random Variable and other data tools', f'''
<h3>The number stamp and the bag of lots</h3>
<p>In old offices there was a stamp with small wheels. With each push the number went up by one: 001, 002, 003. Nobody had to think about it. In JMeter this is the Counter.</p>
{cfg('Counter fields', [
    ('Starting value', '1', 'First number'),
    ('Increment', '1', 'Step'),
    ('Maximum value', '(empty)', 'Wraps back to the start after this'),
    ('Number format', '000', 'Gives 001, 002 and so on'),
    ('Exported Variable Name', 'n', 'Read it as ${n}'),
    ('Track counter independently for each user', 'unticked', 'Ticked: each thread counts on its own')])}
<p>With &ldquo;Track counter independently&rdquo; each user has a stamp of their own. All of them begin with 1. Without the tick there is one stamp for everybody, and no number comes twice. For order numbers you want the second.</p>
<p>The number format 000 makes sure that it is 007 and not 7. This is good if your test customers are called user001 and not user1.</p>
<p>The Random Variable is a bag of lots: a number between two limits, for each user from a bag of their own or for all from the same.</p>
{steps('Test a function before you use it', [
    'Open <b>Tools, Function Helper Dialog</b>.',
    'Pick a function, for example __timeShift, and fill its arguments.',
    'Click <b>Generate</b>. The result box shows the value it gives right now, and the function call is copied for you to paste.'])}
<h3>The workshop for functions</h3>
<p>This window under Tools is one of the best kept secrets. You choose a function, fill in the fields, press Generate, and see immediately what comes out. The finished text is already in the clipboard.</p>
<p>Use it above all with dates. Whether it has to be MM or mm nobody knows by heart. MM is the month, mm the minute. With the wrong one you get &ldquo;2026-47-29&rdquo;, and in the workshop you see this after one second. In the plan you only see it when the server answers with 400.</p>
<h3>Make it beforehand or on the spot</h3>
<p>If you need 100,000 complicated values, for example an encrypted signature, then make them beforehand with a script and write them into a file. Reading a line costs next to nothing. Calculating one costs time, and on the very computer that is supposed to be measuring. A cook cuts the onions in the afternoon as well and not when the guests are sitting there.</p>
''', kw=['Counter', 'Random Variable', 'Function Helper Dialog', 'prepare data in advance'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>CSV Data Set Config with user names and passwords.</p>',
    '<p>Header lines, recycle and stop, sharing modes, functions like __Random and __UUID.</p>',
    '<p>Data sized for threads &times; loops, made in advance, one file per load machine.</p>',
    '<p>Production shaped data with edge cases and a data reset before each run.</p>')}
{grow('Drive a login from users.csv.', 'Use __UUID for order references.', 'Generate 1,000 users with a script.')}
<h3>A second example: the fire drill at the town hall</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Every two years the town hall practises evacuation. Ms Brandvold organises it. In the old plan it said, &ldquo;120 persons leave the building by the main staircase.&rdquo; The employees knew it by heart. Everybody was outside after four minutes, and there was coffee.</p>
<p>This year she wants to know how it is really. She writes 120 cards. On each there is a person. &ldquo;Marriage guests, third floor, you do not know your way about.&rdquo; &ldquo;You are in a wheelchair, second floor.&rdquo; &ldquo;You speak only Arabic.&rdquo; &ldquo;You are looking for your child, who has gone to the toilet.&rdquo; &ldquo;You are deaf.&rdquo; &ldquo;You are the caretaker and know every door.&rdquo; This is the CSV file, one line per person.</p>
<p>At the entrance everybody draws a card from a box. No card comes twice. One of them asks, &ldquo;What do I do when the cards have run out?&rdquo; There were 126 people and 120 cards. Ms Brandvold had thought about it. &ldquo;Then please take a coffee and watch.&rdquo; This is &ldquo;stop at the end&rdquo;. If she had put the cards back into the box, there would have been two people in a wheelchair in the lift, and there is only one.</p>
<p>On some cards there is a gap: &ldquo;You are in room ___.&rdquo; For this there is a dice at the door. It would not have been worth writing a list for it. This is __Random.</p>
<p>The drill takes eleven minutes. The lift is out of order, as it must be, and nobody had thought about how the wheelchair gets down the stairs. The deaf woman was still sitting in the waiting room, since the alarm only makes a noise. The marriage guests had all gone the way they had come, past two emergency exits.</p>
<p>With 120 identical persons they had measured for ten years how quickly people go down the stairs who already know where the stairs are.</p>
<p>The next morning the mayor asks whether they could not have used the real visitors&rsquo; list, that would have been even more realistic. Ms Brandvold shakes her head. On it there are names, and reasons why somebody was at the social welfare office. &ldquo;A made-up deaf woman finds the same mistake as a real one.&rdquo;</p>
<p>There is one more thing that she notices when she is tidying up. Three cards had been lying at the bottom of the box, stuck together. &ldquo;Blind.&rdquo; &ldquo;Two small children.&rdquo; &ldquo;Asleep on the bench.&rdquo; Nobody had drawn them. She counts next time: how many cards were there, how many came back.</p>
<h3>A wrong belief</h3>
<p>&ldquo;If the numbers are the same, it does not matter which data I use.&rdquo; It matters so much that the same plan can be ten times faster or slower with different data. With one product, everything comes from the cache. With a million, nothing does. With a customer who has bought three things, the page of orders is quick. With one who has bought 8,000, it takes 12 seconds. So for your list do not only ask, &ldquo;How many?&rdquo; but, &ldquo;What do my customers look like? How many of them are the ones with the 8,000?&rdquo;</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Write a list with ten people who might come to your shop, not ten times the same one. One with an apostrophe in the name. One with an umlaut. One with a very long address. One who has never bought anything, one who has been buying for ten years. Save it as people.csv in UTF-8.</p>
<p>Then build a plan with 4 users and 5 rounds, which signs them in. Write down beforehand how often each name will come. Then change the settings one after another: no recycling, stop, each their own roll. Write it down each time beforehand. If you are right three times in a row, you have understood this element better than most people who use it.</p>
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
