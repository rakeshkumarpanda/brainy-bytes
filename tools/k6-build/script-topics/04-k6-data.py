# Metrics, data and auth 6.2: test data and parameterisation. Facts from the Grafana k6 documentation
# (javascript-api/k6-data/sharedarray, init-context/open, k6-experimental/csv with parse, Parser and the options
# asObjects and skipFirstLine, k6-experimental/fs, k6-execution for vu.idInTest and scenario.iterationInTest,
# using-k6/environment-variables, using-k6/secret-source and javascript-api/k6-secrets, where secrets print as
# ***SECRET_REDACTED***), checked December 2026. Every run on this page is a real k6 v2.4.0 run.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, challenge

K = Kit()

USERS = '''[
  { "username": "asha", "password": "pass123" },
  { "username": "ravi", "password": "pass123" },
  { "username": "meera", "password": "pass123" },
  { "username": "john", "password": "pass123" },
  { "username": "fatima", "password": "pass123" }
]'''
CSV = '''username,password,dish
asha,pass123,1
ravi,pass123,3
meera,pass123,5
john,pass123,2'''

K.lesson('why', 'Why one user is not enough', f'''
<h3>A thousand people with the same name</h3>
<p>A new hotel wants to rehearse whether the reception can cope with a crowd. The manager asks 100 employees to play guests. All of them say, &ldquo;Good evening, my name is Kumar, I have booked a single room.&rdquo; At the first one the receptionist looks into the computer, finds the booking, and gets the key out of the cupboard. That takes two minutes. At the second Mr or Ms Kumar the booking is still open on the screen, and the key is lying on the desk. Ten seconds. At the third as well. After a quarter of an hour everybody has been served, and the manager is delighted. &ldquo;We can manage 100 guests in 15 minutes!&rdquo;</p>
<p>On the opening night 100 real guests come. They have 100 different names, some have booked double rooms, three have not booked at all, and one spells his name differently. Now everyone takes two minutes. It takes more than three hours.</p>
<p>The rehearsal did not lie. It only answered a question that nobody had asked: how fast are we if everybody is the same?</p>
<h3>The computer remembers just as the receptionist does</h3>
<p>Servers do exactly what the receptionist did. If something has just been asked, they keep the answer ready. This is called a cache, a small store right at hand. In real life it is a blessing. In a load test in which everybody asks for the same thing, it is a trap. The first request goes to the database and takes 80 milliseconds. The other 9,999 come out of the store and take 2. In the report it says p(95) = 2 milliseconds. On the day of the opening it will be 80.</p>
<p>The opposite can happen too. 500 virtual users all log in as asha and all put something into the same basket. In the database there is one single line for this basket, and all 500 want to change it at once. They wait for each other. The test shows a terrible jam that could never happen in real life, since each person has a basket of their own.</p>
<p>So the same data can make a test much too good or much too bad. In both cases it is worthless.</p>
{steps('Where test data comes from', [
    '<b>JSON or text files</b> read with open() in init code.',
    '<b>SharedArray</b> from k6/data, so a big file is kept in memory once for all VUs.',
    '<b>CSV files</b> with k6/experimental/csv, parsed fast in Go.',
    '<b>setup()</b>, for data the system itself must create, such as new accounts.',
    '<b>Environment variables and secrets</b>, for settings and passwords that must not live in the script.'])}
<h3>What has to be different</h3>
<p>You do not have to vary everything. Go through your script and ask at each place, &ldquo;Would two real visitors type the same thing here?&rdquo; The address of the start page is the same for everybody. The search word is not. The user name certainly not. The dish that is ordered, no. The number of pieces, no.</p>
<p>And vary it in the way in which people do. Not every dish is ordered equally often. If one of a thousand products makes up half of the orders in your shop, then it should do so in the test too. The most popular one is in the cache, and quite rightly so. If you spread everything evenly over a thousand products, you are testing a shop that does not exist either, only a slower one.</p>
{note('Make sure the test data exists in the system under test before the run, for example the user accounts. A login test with accounts that do not exist measures error pages, not log ins.', 'warn')}
<h3>Where to get the data from</h3>
<p>For a small test you write a list by hand, five users, ten search words. For a large one you ask the people who look after the test system for a list of accounts that were created for this purpose. Please never use real customers, not even &ldquo;only the names&rdquo;. A list with real people on a laptop has already caused many a company a very expensive letter from the authorities. Invented names do the job just as well.</p>
''', kw=['parameterisation', 'test data', 'data driven testing', 'caching', 'unique users'])

K.lesson('shared', 'SharedArray: one copy for every VU', f'''
<h3>One notice board or a thousand copies</h3>
<p>A company has 1,000 employees, and there is a new telephone directory, 200 pages. You could print it out for everybody. 200,000 pages, a room full of paper, and in every copy exactly the same thing is written. Or you hang up one copy on the wall. Everybody goes there, looks up a number, and leaves again. It is there once, everyone can read it, and nobody may write in it.</p>
<p>You remember from the chapter on the life of a test that each virtual user gets their own complete copy of the script, including all the files that were read. With a list of five users this does not matter. But a list with 100,000 accounts is about 10 megabytes in size. With 1,000 virtual users that is 10 gigabytes. Your computer becomes slower and slower, and then k6 is simply gone. &ldquo;Killed,&rdquo; it says in the terminal, and nothing else.</p>
<p>SharedArray is the notice board. The list is read once, stored once, and everybody looks at it.</p>
{k6('data-shared', 'Each VU logs in as a different user from users.json', """
import http from 'k6/http';
import { check } from 'k6';
import { SharedArray } from 'k6/data';
import exec from 'k6/execution';

const users = new SharedArray('cafe users', function () {         ## runs once, the result is shared by all VUs
  return JSON.parse(open('./users.json'));                         ## must return an array
});

export const options = { vus: 3, iterations: 6 };

export default function () {
  const u = users[(exec.vu.idInTest - 1) % users.length];          ## VU 1 gets row 0, VU 2 row 1, and so on
  const res = http.post('http://localhost:3333/api/login', JSON.stringify(u), { headers: { 'Content-Type': 'application/json' } });
  check(res, { 'logged in': (r) => r.status === 200 });
  console.log(`VU ${exec.vu.idInTest} logged in as ${res.json('user')}`);
}
""", files={'users.json': USERS}, cut='log', expect='logged in as')}
<h3>How the notice board is hung up</h3>
<p>In the first line you give the board a name, &rsquo;cafe users&rsquo;. If you have several, they need different names, since this is how k6 recognises that a list already exists. Then comes a function that delivers the list. It is called only once in the whole test, no matter how many users there are.</p>
<p>In the function each user takes a line. The arithmetic for this looks strange at first, so let us take it apart: <code>(exec.vu.idInTest - 1) % users.length</code>. exec.vu.idInTest is the number on the shirt, beginning with 1. Lists begin with 0. So one is subtracted. User 1 gets line 0.</p>
<p>And the percent sign gives the rest of a division. This is the solution for the case that there are more users than lines. With 5 lines user 6 has 5 % 5 = 0, so he begins at the top again. User 7 gets line 1. It works like the days of the week: after Sunday comes Monday again and not an eighth day. Without this trick user 6 would get nothing, and the script would break off.</p>
<p>In the output you see it: user 1 is asha, user 2 ravi, user 3 meera, and in the second round each is the same person again.</p>
<h3>Four ways of handing out</h3>
{viz('k6pick')}
<p>In the animation you can try out how the lines are handed out. It begins with &ldquo;one row per VU&rdquo;. Each user has a row of their own and keeps it, as a real person keeps their name. The second possibility is &ldquo;new row every iteration&rdquo;. Then each round is a different person. With 3 users and 4 rounds you need 12 rows, and there are only 6. So each is used twice. The animation marks the repetitions. The third is drawing lots. Here there are repetitions even though there would have been enough rows, just as when throwing dice the same number may come twice in a row.</p>
{table(['Need', 'Pick the row with', 'Result'], [
    ['Each VU is one person all test long', '<code>users[(exec.vu.idInTest - 1) % users.length]</code>', 'Stable user per VU, like a real session'],
    ['Every iteration uses a new row', '<code>users[exec.scenario.iterationInTest % users.length]</code>', 'Unique rows until the file runs out, then repeats'],
    ['Any row will do', '<code>users[Math.floor(Math.random() * users.length)]</code>', 'Spread out, but repeats can happen any time'],
    ['Every row exactly once, then stop', 'shared-iterations executor with iterations equal to the number of rows', 'Covered in Load modelling']])}
<h3>Which one is right</h3>
<p>It depends on what the system allows, and on what you want to copy. If somebody who logs in twice at the same time is thrown out, then two virtual users must never have the same row at the same time. Then take &ldquo;one row per VU&rdquo;, and make sure that there are at least as many rows as users. If you want to look at products, then drawing lots is best, since people do so without agreeing on it with each other. And if every row may only be used once, for example because each voucher code is only valid once, then you need as many rounds as rows and not one more. For this there is an executor of its own in the section on load.</p>
<p>One property of the notice board surprises some people. Nobody can write on it. If you do users[0].name = &rsquo;Priya&rsquo;, then it either has no effect or gives an error. This is as it should be. If everybody could write on it, one would be constantly changing what another was just reading. If you want to change a line for yourself, make a copy: <code>const me = {{ ...users[0] }}</code>.</p>
''', kw=['SharedArray', 'k6/data', 'open()', 'users.json', 'exec.vu.idInTest', 'iterationInTest', 'memory per VU'])

K.lesson('csv', 'CSV files with k6/experimental/csv', f'''
<h3>The list from the office</h3>
<p>In the office somebody keeps a list. It is a spreadsheet, with columns for name, password and favourite dish. They are proud of it, they look after it, and they do not want to have anything to do with braces and quotation marks. You need this list for your test.</p>
<p>You could rewrite it by hand into JSON. For five lines this is fine, for 5,000 it is not. And next week there is a new version. It is better if k6 reads what the office can produce. Every spreadsheet program can save as CSV. This is the simplest format that there is: one line per row, and between the columns there is a comma. In the first line are the names of the columns.</p>
{k6('data-csv', 'Each iteration takes the next row of orders.csv', """
import http from 'k6/http';
import { open } from 'k6/experimental/fs';
import csv from 'k6/experimental/csv';
import exec from 'k6/execution';

const file = await open('orders.csv');                             ## await works in init code
const rows = await csv.parse(file, { asObjects: true });           ## a SharedArray of objects, header row as keys

export const options = { vus: 2, iterations: 4 };

export default function () {
  const row = rows[exec.scenario.iterationInTest % rows.length];   ## a new row for every iteration
  const login = http.post('http://localhost:3333/api/login', JSON.stringify(row), { headers: { 'Content-Type': 'application/json' } });
  const dish = http.get(`http://localhost:3333/api/menu/${row.dish}`);
  console.log(`iteration ${exec.scenario.iterationInTest}: ${login.json('user')} looks at ${dish.json('name')}`);
}
""", files={'orders.csv': CSV}, cut='log', expect='looks at', lab=False)}
<h3>Reading the lines</h3>
<p>The script does it in two steps. First the file is opened, then it is read. In front of both is the word await, &ldquo;wait until it is finished&rdquo;. This is possible here at the very top of the script, in the preparation.</p>
<p>With asObjects: true each row becomes an object with names, taken from the first line. So you can write row.dish. Without it each row would be a list, and you would have to write row[2] and remember what was in the third column. If the office then inserts a column in front, everything is shifted, and suddenly the password is ordered as a dish.</p>
<p>What comes out is already a notice board, a SharedArray. You do not have to do anything about it yourself.</p>
<p>The rows are handed out with exec.scenario.iterationInTest. This is a number that counts through the whole test, no matter which user is running. Each round gets the next one, like the numbers at the baker&rsquo;s. In the output it goes 1, 0, 2, 3. The order is slightly mixed up since two users are running at the same time. But every number occurs exactly once. ravi looks at the biryani, asha at the dosa, meera at the coffee, john at the wrap.</p>
{note('Values from CSV are always text. row.dish is the string "3", which works in a URL, but convert with Number(row.dish) before doing maths.', 'tip')}
<h3>Three things that go wrong with CSV</h3>
<p>The first is the comma in the content. An address such as &ldquo;12, Park Street&rdquo; has a comma in it. If it is not in quotation marks, a new column begins there, and everything behind it is shifted by one place. Spreadsheet programs usually put the quotation marks themselves. If somebody has written the file by hand, look closely.</p>
<p>The second is that in some countries the programs separate with a semicolon, since the comma is used for decimal numbers there. Then k6 finds one single, very wide column. In the options you can say which character separates.</p>
<p>And the third is numbers. In a CSV everything is text. &ldquo;007&rdquo; remains &ldquo;007&rdquo;, and that is good if it is a customer number. But if you want to calculate with a quantity, you first have to turn it into a number with Number(row.qty). Otherwise &ldquo;2&rdquo; + &ldquo;3&rdquo; suddenly makes &ldquo;23&rdquo;. Always print the first row once before you begin with the large test, and look at it. This takes ten seconds and catches all three.</p>
''', kw=['CSV', 'k6/experimental/csv', 'csv.parse', 'asObjects', 'k6/experimental/fs', 'top level await', 'papaparse'])

K.lesson('unique', 'Random and unique values', f'''
<h3>The slip from the machine</h3>
<p>In a public office there is a machine at the entrance. You press the button and get a slip with a number, 47. Nobody else in the whole world has the 47 of today. This is the point of it. If two people had 47, there would be an argument at the counter.</p>
<p>At the market it is different. &ldquo;How many apples would you like?&rdquo; One says three, the next five, and then again three. That the same number comes twice does not matter to anybody. It would even be strange if it did not.</p>
<p>In a test you need both kinds. Some things should be colourful, as people are. Others must never occur twice. They look similar in the script and are made in completely different ways.</p>
{k6('data-random', 'Random dish and quantity, unique order note', """
import http from 'k6/http';
import exec from 'k6/execution';

const words = ['dosa', 'wrap', 'thali', 'coffee', 'lassi'];

function randomInt(min, max) {                                     ## a whole number from min to max
  return Math.floor(Math.random() * (max - min + 1)) + min;
}

export const options = { vus: 2, iterations: 4 };

export default function () {
  const word = words[randomInt(0, words.length - 1)];
  const found = http.get(`http://localhost:3333/api/search?q=${word}`).json();
  const note = `vu${exec.vu.idInTest}-it${exec.vu.iterationInInstance}`;   ## unique for every iteration of the test
  console.log(`searched "${word}", found ${found.length}, qty ${randomInt(1, 3)}, note ${note}`);
}
""", cut='log', expect='searched')}
<h3>Colourful: random numbers</h3>
<p>Math.random() gives a number between 0 and 1, for example 0.7342. Never exactly 1. You turn this into a whole number between 1 and 3 in three steps. Times 3, because there are three possibilities: 2.2026. Round down: 2. Plus 1: 3. This is what randomInt does. Follow the edges as well: 0.0 becomes 1, 0.999 becomes 3. Beginners often forget the &ldquo;+ 1&rdquo; behind max - min, and then the largest number never comes. In a test for a delivery service this could mean that nobody ever orders the largest amount, and precisely there the mistake is lying.</p>
<p>In the output thali comes twice, both times with user 1. Four rounds, five words, one of them twice. This is chance, and it is what you wanted.</p>
<h3>Unique: the slip</h3>
<p>If you need an order note or an email address for a new account, chance is no good. &ldquo;It is so unlikely that the same one comes twice!&rdquo; With one million rounds the unlikely becomes everyday. There is a famous riddle about this: how many people have to be in a room for it to be likely that two have the same birthday? Not 183. 23 are enough.</p>
<p>So one does not leave it to chance but builds the slip from two parts: the number of the user and the number of the round. In the output there are vu2-it0, vu1-it0, vu2-it1, vu1-it1. User 2 only has one round 0 in his life. So this combination can never come twice. It is like a seat in the cinema: row 5 exists once, seat 12 exists in each row, and &ldquo;row 5, seat 12&rdquo; exists exactly once.</p>
<h3>And tomorrow</h3>
<p>There is a catch, and it only shows up the next morning. You start the test a second time. Once again there is a vu1-it0. If the first run created an account with the address vu1-it0@test, the second one gets the message, &ldquo;This address already exists.&rdquo; Suddenly everything fails, although nothing has changed.</p>
<p>So put something in front that is different with each run, for example the time of the start or a name that you pass from outside with -e RUN=monday. Then it says monday-vu1-it0. And with this you can also find everything that belongs to this run afterwards, in order to clear it away again.</p>
{note('Random data makes two runs differ a little. When you compare runs, use a fixed data file instead, so a change in the numbers comes from the system and not from the dice.', 'tip')}
''', kw=['random data', 'Math.random', 'unique values', 'iterationInInstance', 'search words'])

K.lesson('secrets', 'Environment variables and secrets', f'''
<h3>The key under the doormat</h3>
<p>A family puts the front door key under the doormat. It is practical, everybody knows where it is. Everybody. The neighbour knows it, the postman suspects it, and every burglar looks there first.</p>
<p>A password in a script is the key under the doormat. The script lies in a shared folder, it is sent by email, it is put into Git, and Git forgets nothing. Even if you delete the password tomorrow, it is still in the version from yesterday. There are programs that do nothing else but search through public code for keys. They often find them within minutes.</p>
<p>You already know a first solution, __ENV. The password is passed from outside when starting. In the script there is only the name. This is much better, and it has one weakness left: the password may come to light in other places. Somebody writes console.log(headers) in order to look for a mistake. The output ends up in the record of the server that runs your tests. 40 colleagues can read this record. The key is now lying on the reception desk.</p>
{k6('data-secret', 'Read an API key from a secret source', """
import http from 'k6/http';
import secrets from 'k6/secrets';

export const options = { iterations: 1 };

export default async function () {                                 ## secrets.get is async
  const key = await secrets.get('cafe_api_key');                   ## read from the file given on the command line
  const res = http.get('http://localhost:3333/api/echo', { headers: { 'X-Api-Key': key } });
  console.log(`the key is ${key}`);                                ## k6 hides it in the log
  console.log(`request sent with status ${res.status}`);
}
""", files={'secrets.txt': 'cafe_api_key=sk-cafe-12345'}, args='--secret-source=file=secrets.txt', cut='log', expect='SECRET_REDACTED', lab=False)}
<h3>A courier who keeps silent</h3>
<p>k6 has something better for this, a secret source. You say where the secrets are, here in a file, secrets.txt. The script asks for one by name: <code>secrets.get('cafe_api_key')</code>. And from then on k6 remembers this value and watches over everything that is printed.</p>
<p>Look at the third line in the function. There the key is printed on purpose, as somebody would do who is looking for a mistake. In the output it says ***SECRET_REDACTED***. k6 noticed the value and covered it up. The request itself was sent with the real key, and it worked, status 200.</p>
<p>This does not protect you from everything. If somebody turns the key round or sends it to a server of their own, k6 does not notice. It protects you from the most common accident: that somebody means well and prints too much.</p>
{table(['Source', 'How to run', 'Good for'], [
    ['File', '<code>--secret-source=file=secrets.txt</code> with lines name=value', 'Local runs, file kept out of Git'],
    ['Environment', '<code>--secret-source=env</code>, reads environment variables', 'CI systems that inject secrets as variables'],
    ['Grafana Cloud', 'Secrets stored in Grafana Cloud k6 (since k6 2.0)', 'Cloud runs'],
    ['Plain __ENV', '<code>-e API_KEY=...</code>', 'Settings, not real secrets, because they are not redacted']])}
<h3>Which of the four</h3>
<p>At home on your computer take the file. Then put its name into .gitignore straight away, so that it is never stored along with the rest. This is a list of things that Git should overlook. Do this before you write the password into the file and not afterwards.</p>
<p>On a server that runs tests automatically take the environment. These systems have a strongroom for secrets, and they hand them over at the start. The last line, plain __ENV, is for addresses, numbers, switches. For things that would not matter if they were hanging on the notice board.</p>
<p>And if it has happened after all and a key was in the script: do not only delete it. Have it exchanged. A key that somebody could have seen no longer belongs to you, even if nobody says that they have it.</p>
''', kw=['secrets', 'k6/secrets', 'secret source', 'SECRET_REDACTED', '__ENV', 'API key', 'password safety'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Read a JSON file with open() and loop over users.</p>',
    '<p>Use SharedArray, CSV with asObjects, pick rows per VU or per iteration.</p>',
    '<p>Plan data volume so rows do not repeat, create data in setup, keep secrets in secret sources.</p>',
    '<p>Generate large realistic data sets, split them across load generators, and reset the system between runs.</p>')}
{challenge('data-ch', 'One user per VU', 'Put the five cafe users in a SharedArray (the starter already has the list) and make each VU log in as its own user, chosen with exec.vu.idInTest. Use 5 VUs with 1 iteration each (iterations: 5) and check that every login returns 200.', """
import http from 'k6/http';
import { check } from 'k6';
import { SharedArray } from 'k6/data';
import exec from 'k6/execution';

const LIST = ['asha', 'ravi', 'meera', 'john', 'fatima'];

export const options = { vus: 5, iterations: 5 };

export default function () {
  // build a SharedArray in init code above and pick this VU's user
}
""", [('A SharedArray is used', "src.includes('new SharedArray')"), ('5 log ins', "r.reqLog.filter(x => x.url === '/api/login').length === 5"), ('Every check passed', 'r.checks.length > 0 && r.checks.every(c => c.fail === 0)')], """
const users = new SharedArray('users', () => LIST.map((u) => ({ username: u, password: 'pass123' })));

export default function () {
  const u = users[(exec.vu.idInTest - 1) % users.length];
  const res = http.post('http://localhost:3333/api/login', JSON.stringify(u), { headers: { 'Content-Type': 'application/json' } });
  check(res, { 'logged in': (r) => r.status === 200 });
}""")}
<h3>A hint for the exercise</h3>
<p>The list is already there, you only have to hang it on the wall: <code>new SharedArray('users', function () {{ return [...]; }})</code>. Remember to import it. Then each user takes the line with their own number minus one. And look closely at the options: 5 users and 5 rounds. Because the rounds lie in one pile, it could happen that a quick user takes two and another none. So in the output look at whether each of the five names really appears.</p>
{grow('Load data from a file.', 'Share and pick rows well.', 'Design data for huge, repeatable tests.')}
<h3>A wrong belief</h3>
<p>&ldquo;With random data the test is realistic.&rdquo; People are not random. On Monday morning they look for something different from what they look for on Saturday evening. One product out of a thousand makes up a third of the sales. Many misspell the same word in the same way. If you distribute everything evenly, you get a population of robots that are all different and none of them like a human being. The best source is not Math.random(). It is a list of the real search words of the last week, with the names removed. If you have such a list, draw from it. Then the mistakes, the favourites and the strange ones are already in there.</p>
''', kw=['beginner to expert', 'challenge', 'SharedArray'])

K.lesson('recap', 'Chapter summary', f'''
<p>Write a small list by hand for five invented visitors of your cafe: a name, a favourite dish, how many pieces they order, and one thing that is unusual about each, for example a very long name or an apostrophe such as in O&rsquo;Brien. This last column is worth more than you think. Systems very often fail because of names that nobody thought of when building them.</p>
<p>Then go to the animation. Set 5 rows, 6 users, 1 round, with one row per VU. Which user gets a row that somebody else already has? Calculate it with the percent sign before you press Play. And how many rows would you need so that this never happens?</p>
{recap([
    '<b>Why</b>: one user and one product let caches flatter the system. Vary users, words and products.',
    '<b>SharedArray</b>: new SharedArray(name, () => array) in init code, one read only copy for all VUs.',
    '<b>CSV</b>: await open() from k6/experimental/fs, then await csv.parse(file, { asObjects: true }).',
    '<b>Pick rows</b>: per VU with exec.vu.idInTest, per iteration with exec.scenario.iterationInTest, or at random.',
    '<b>Secrets</b>: --secret-source=file=... and k6/secrets, values print as ***SECRET_REDACTED***.'],
    'Metrics, data and auth 6.3: correlation, cookies, csrf tokens and log in flows.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Why use different users in a load test?', ['k6 needs it', 'One repeated user lets caches make the system look faster than it is', 'It is faster to write', 'Servers reject one user'], 1, 'Realism.', 'Real traffic is varied.')
K.quiz('e', 'Where must open() and SharedArray be used?', ['In the default function', 'In init code', 'In teardown', 'Anywhere'], 1, 'Before the load.', 'VU code cannot read files.')
K.quiz('e', 'Which module gives SharedArray?', ['k6/http', 'k6/data', 'k6/metrics', 'k6/execution'], 1, 'Data.', 'import { SharedArray } from k6/data.')
K.quiz('m', 'Why use SharedArray instead of plain open() for a big file?', ['It is faster to type', 'It keeps one copy in memory for all VUs instead of one per VU', 'It encrypts data', 'It can be changed'], 1, 'Memory.', 'It is read only.')
K.quiz('m', 'exec.vu.idInTest starts at', ['0', '1', '-1', 'random'], 1, 'Like __VU.', 'Subtract 1 for array indexes.')
K.quiz('m', 'Which picks a new row every iteration across the whole test?', ['exec.vu.idInTest', 'exec.scenario.iterationInTest', '__VU', 'Math.PI'], 1, 'Iteration counter.', 'Use % length to wrap around.')
K.quiz('m', 'A CSV value row.qty is', ['a number', 'text', 'a boolean', 'an array'], 1, 'Always text.', 'Convert with Number().')
K.quiz('h', 'What does csv.parse return?', ['A string', 'A SharedArray', 'A promise of nothing', 'A file'], 1, 'Shared and fast.', 'Parsed in Go, not JavaScript.')
K.quiz('h', 'A secret read with k6/secrets is printed with console.log. What appears?', ['The value', '***SECRET_REDACTED***', 'undefined', 'An error'], 1, 'Redacted.', 'Plain __ENV values are not redacted.')
K.quiz('h', '1,000 VUs each open() a 5 MB file. Roughly how much memory for the copies?', ['5 MB', '500 MB', '5 GB', '50 GB'], 2, 'Per VU.', 'SharedArray would keep 5 MB.')
K.quiz('x', 'Interview: how do you make sure each VU logs in with a unique account in a 500 VU test?', ['Hard code one account', 'Prepare at least 500 accounts, load them in a SharedArray and pick by exec.vu.idInTest, or create them in setup', 'Use random names', 'Use one account per test'], 1, 'Enough data, stable mapping.', 'Check rows ≥ VUs.')

K.calc('e', '5 users in the file and 3 VUs. Which row index does VU 3 get with (idInTest − 1) % 5?', '2', 'Subtract 1 then modulo.', ['3 − 1 = 2.', '2 % 5 = 2.', eq('row 2')], check=2)
K.calc('e', '4 rows, iteration number 6. Which row with iterationInTest % 4?', '2', 'Remainder.', ['6 ÷ 4 = 1 remainder 2.', 'Row 2.', eq('row 2')], check=2)
K.calc('m', '200 VUs each open() a 3 MB file. How many MB of copies? And with SharedArray?', '600', 'Multiply.', ['200 × 3 = 600 MB.', 'SharedArray keeps 3 MB.', eq('600 MB vs 3 MB')], check=600)
K.calc('m', 'A test runs 1,200 iterations with a 300 row file, one row per iteration. How many times is each row used?', '4', 'Divide.', ['1200 ÷ 300.', '= 4.', eq('4 times each')], check=4)
K.calc('h', 'You need unique rows for 50 VUs × 40 iterations. How many rows at least?', '2000', 'Multiply.', ['50 × 40.', '= 2000.', eq('2,000 rows')], check=2000)
K.calc('h', 'Random pick from 10 rows, 2 iterations. What is the chance both pick the same row? Give a percent.', '10', 'Second pick matches first.', ['First pick any row.', 'Second matches with 1 in 10.', eq('10%')], check=10)

K.must('SharedArray', "new SharedArray('name', () => JSON.parse(open('./users.json'))) in init code. One read only copy for all VUs.")
K.must('CSV', "const f = await open('data.csv') from k6/experimental/fs, then await csv.parse(f, { asObjects: true }).")
K.must('Pick rows', 'Per VU: (exec.vu.idInTest - 1) % n. Per iteration: exec.scenario.iterationInTest % n. Random: Math.floor(Math.random() * n).')
K.must('Secrets', 'k6 run --secret-source=file=secrets.txt, then await secrets.get(name). Logs show ***SECRET_REDACTED***.')
K.must('Data rules', 'Accounts must exist in the system, CSV values are text, enough rows to avoid unwanted repeats.')

T = K.topic(
    slug='k6-data', topic='k6-data', step=(6, 'Metrics, data and auth', 'k6-s6', 'Custom metrics, tags, test data, correlation and modules.', 'Intermediate'),
    title='Test data: files, CSV, SharedArray and secrets', short='Test data', badge='6.2', minutes=45,
    lead='Feed tests with realistic, varied data: JSON files in a SharedArray, CSV files parsed with k6/experimental/csv, one row per VU or per iteration, random and unique values, and secrets that k6 hides from logs.',
    desc='k6 parameterisation, test data, SharedArray, open(), CSV, k6/experimental/csv, asObjects, exec.vu.idInTest, iterationInTest, random data, k6/secrets, secret source, SECRET_REDACTED',
    summary='Data driven k6 tests with SharedArray, CSV and secrets.',
    keywords=['SharedArray', 'CSV', 'test data', 'secrets', 'parameterisation'],
    recap='<p>Realistic tests need varied data. Load it once into a SharedArray, pick rows per VU or per iteration, and keep secrets in secret sources.</p>',
    added='2026-12-03')
