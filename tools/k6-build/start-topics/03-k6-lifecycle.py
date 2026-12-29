# Getting started 3.3: the test lifecycle. Facts from the Grafana k6 documentation (using-k6/test-lifecycle,
# k6-options/reference for setupTimeout and teardownTimeout, default 60s), checked December 2026. The number of times
# init code runs, exit code 107 for a request in the init context, and how setup data behaves were observed by running
# the scripts on this page with k6 v2.4.0.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, challenge

K = Kit()

K.lesson('four', 'The four stages of every test', f'''
<h3>Sports day</h3>
<p>A school has a sports day once a year. If you only come at ten in the morning, you see children running and nothing else. But whoever helps knows that the day has four parts.</p>
<p>A week before, everything is prepared. The running order is printed, and each class gets a copy. The stopwatches get new batteries. Nobody is running yet. Then comes the morning. One teacher, one single teacher, unlocks the shed, sets up the finishing line, and writes the password for the loudspeaker on a slip of paper that everybody will need. Then the races begin. One child after another runs, comes back, runs again, all day long. And in the evening one teacher collects everything and locks up again.</p>
<p>Pay attention to who does what how often. The preparation is done for each class. Unlocking happens once. Running happens hundreds of times. Locking up happens once. If somebody unlocked the shed anew before each race, the day would never come to an end.</p>
<h3>The same four parts in k6</h3>
<p>A k6 test has the same four parts, and they always come in the same order. They are called init, setup, VU code and teardown.</p>
<p>Init is everything that stands freely in the script, outside any function: the imports, the options, the reading of files. This is the preparation. Setup is a function in which something is unlocked once, for example logging in once and getting a token. The VU code is the default function, the running. And teardown is the tidying up at the end.</p>
<p>You have used two of the four already without noticing. Every script needs init and VU code. Setup and teardown are optional, and you only write them if you need them.</p>
{viz('k6life')}
<h3>Count along</h3>
<p>In the animation you see 3 users and 12 rounds. Count how often each part takes place. Setup once. Teardown once. The rounds twelve times, about four per user. And init? Most people say once. The animation says at least four times. This is the surprise of this chapter, and the next lesson but two proves it with a real program.</p>
<p>Set the users to 20 and leave the rounds at 12. Now there are more users than rounds, and some of them do not get to run at all. But init has nevertheless been carried out for every single one. Preparing costs something, even if nobody runs afterwards. With large tests you notice this: before the first request goes out, k6 may be busy for ten or twenty seconds with nothing but preparation.</p>
{table(['Stage', 'How you write it', 'Runs', 'Use it for'], [
    ['1. init', 'Code outside any function', 'Once to read options, once per VU, and again for the helper that runs setup and teardown', 'Imports, options, open() files, SharedArray, custom metrics'],
    ['2. setup', '<code>export function setup()</code>', 'Once, before the load', 'Log in, create test data, check the system is up'],
    ['3. VU code', '<code>export default function (data)</code>', 'Once per iteration, again and again', 'Requests, checks, sleep'],
    ['4. teardown', '<code>export function teardown(data)</code>', 'Once, after the load', 'Delete test data, send a message that the test ended']])}
<h3>Why this order is worth learning</h3>
<p>Most of the puzzling errors in the first weeks have to do with the fact that something is standing in the wrong part. A file is opened in the middle of a race. A login takes place in every round. A counter is created too late. If something strange happens, ask first, &ldquo;In which of the four parts does this line stand, and how often is it carried out?&rdquo; In half of all cases you have the solution with this.</p>
{note('Only init and the default function are required. setup and teardown are optional.', 'tip')}
''', kw=['test lifecycle', 'init', 'setup', 'teardown', 'default function', 'stages of a k6 test'])

K.lesson('init', 'Init code: getting ready', f'''
<h3>Every actor gets their own script</h3>
<p>A theatre rehearses a play with 30 actors. Before the first rehearsal the text is copied 30 times. Everybody gets their own copy, and everybody writes their own notes in it. If somebody scribbles a moustache on the king in their copy, the others do not see it.</p>
<p>With k6 it is the same. Each virtual user gets a complete copy of your script and reads it once from the top to the bottom. Everything that stands freely is carried out in doing so. With 1,000 users this happens 1,000 times.</p>
<p>Think about what this means. What do you want to happen 1,000 times before the test has even begun? Reading a list with dishes, yes. That is preparation. But making a request to the server? Then 1,000 requests would hit the server before the starting whistle has been blown, and nobody would have planned them or measured them. That is why k6 does not allow it.</p>
{k6('life-init-req', 'A request at the top level: not allowed', """
import http from 'k6/http';

const menu = http.get('http://localhost:3333/api/menu');       ## init context: requests are not allowed here

export default function () {
  console.log(menu.status);
}
""", exit=107, expect='not supported')}
<h3>What the ban looks like</h3>
<p>The script tries it all the same. The second line stands freely and wants to fetch the menu. k6 answers, &ldquo;Making http requests in the init context is not supported.&rdquo; In plain words, &ldquo;Not here.&rdquo; And at the end the exit code is 107, which means that the script itself is wrong. Not one single user has started to run.</p>
<p>So if you ever see the words &ldquo;init context&rdquo;, do not look at the server. Look at your script. A line is standing outside the function that belongs inside. Usually a brace has slipped, or somebody has moved a line to the top because it looked tidier there.</p>
<h3>What belongs there</h3>
{k6('life-open', 'Reading a file in init is the right way', """
const dishes = JSON.parse(open('./dishes.json'));               ## open() only works in init, the path is relative to the script

export const options = { iterations: 1 };

export default function () {
  console.log(`${dishes.length} dishes to test, first is ${dishes[0]}`);   ## the data is ready for VU code
}
""", files={'dishes.json': '["Masala Dosa", "Paneer Wrap", "Filter Coffee"]'}, cut='log', expect='3 dishes')}
<p>This is the right way. open() reads a file with three dishes. JSON.parse turns the text into a real list. Then the function counts how many there are, and it prints &ldquo;3 dishes to test, first is Masala Dosa&rdquo;.</p>
<p>Here the opposite is true: open() only works at the top. In the default function it is forbidden. The reason is a good one. Imagine that 1,000 users each opened the file from the hard disk in every round. Then you would be measuring how fast your own hard disk is.</p>
<p>Before the list there is a dot and a slash, &rsquo;./dishes.json&rsquo;. This means &ldquo;in the same folder as the script&rdquo;. It is not the folder in which your terminal is standing at the moment. This is a frequent trap, and k6 has solved it in a pleasant way: you can start the test from anywhere, and it finds its files.</p>
<h3>The price of the copies</h3>
<p>There is a side to it that you should know. If the file is not three lines but 50 megabytes, and there are 1,000 users, then there are 1,000 copies of it in the memory, 50 gigabytes. Your computer will not survive this. For this case there is a shared list which exists only once, called SharedArray. It has a place of its own in the chapter on test data. For small files you do not need to think about it.</p>
{note('Because init runs once per VU, a big file opened with open() is copied into every VU. For large data use SharedArray, which keeps one copy for all VUs. The Scripting section shows how.', 'warn')}
''', kw=['init context', 'init code', 'open()', 'exit code 107', 'requests in init not supported', 'load files'])

K.lesson('setup', 'setup() and teardown(): once before, once after', f'''
<h3>One key for the whole tour group</h3>
<p>A group of 40 people arrives at a hotel. If every one of them went to the reception and got registered individually, the queue would be out in the street. So the tour guide goes alone. He shows one paper, gets the Wi-Fi password and the time for breakfast, and passes both on to everybody. One person at the desk, 40 people who know it.</p>
<p>Now imagine that you wanted to test how quickly the hotel serves breakfast. If you sent each guest to the reception first, you would be measuring the reception.</p>
<p>This is exactly what happens in many load tests. The goal is to test ordering. For ordering one has to be logged in. So the login is put into the default function, and each user logs in anew in each round. In the end the server has spent half of its time checking passwords. That is expensive work, on purpose, so that thieves cannot try millions of them. And the report says that ordering is slow.</p>
<p>setup() is the tour guide. It runs once, before the first user starts. What it returns is given to everybody.</p>
{k6('life-setup', 'Log in once in setup, use the token in every iteration', """
import http from 'k6/http';
import { check } from 'k6';

export const options = { vus: 2, iterations: 4 };
const BASE = 'http://localhost:3333';
const JSON_HEADERS = { 'Content-Type': 'application/json' };

export function setup() {                                       ## runs once, before any VU starts
  const res = http.post(`${BASE}/api/login`, JSON.stringify({ username: 'asha', password: 'pass123' }), { headers: JSON_HEADERS });
  check(res, { 'logged in': (r) => r.status === 200 });
  return { token: res.json('token') };                          ## this object is given to every VU and to teardown
}

export default function (data) {                                ## data is what setup returned
  const res = http.post(`${BASE}/api/orders`, JSON.stringify({ itemId: 5, qty: 1 }),
    { headers: { ...JSON_HEADERS, Authorization: `Bearer ${data.token}` } });   ## use the shared token
  check(res, { 'order placed': (r) => r.status === 201 });
  console.log(`VU ${__VU} ordered ${res.json('item')}, order ${res.json('id')}`);
}

export function teardown(data) {                                ## runs once, after all iterations
  const res = http.get(`${BASE}/api/health`);
  console.log(`teardown: kitchen now ${res.body}`);
}
""", cut='log', expect='teardown')}
<h3>Follow the token on its way</h3>
<p>Let us follow it through the script. In setup() somebody logs in as asha. The server answers with a token, a long string of characters that works like the wristband at a festival. Whoever has it is allowed in. The last line of setup is <code>return {{ token: ... }}</code>. The return is the handing over.</p>
<p>And look at the default function: in its brackets it says &ldquo;data&rdquo;. Into this k6 puts what setup returned. So data.token is the wristband. It is attached to each order, in the header Authorization. Teardown gets the same data.</p>
<p>In the output you see four orders, 1001 to 1004, from two users. Nobody had to log in on their own. The numbers are not quite in order: 1004 stands before 1003. This is normal when two people do something at the same time. At the very end is the line from teardown. The kitchen says busy 0 and queued 0. So everything has been cooked, and nothing has been left lying around.</p>
{steps('Rules that catch people out', [
    'setup() must finish within <b>setupTimeout</b>, 60 seconds by default, or the test fails before any VU starts. teardown() has <b>teardownTimeout</b>, also 60 seconds.',
    'What setup returns is copied as JSON. Numbers, strings, arrays and plain objects work. Functions and class objects do not survive the trip.',
    'Each VU gets its own copy. If one VU changes data.token, only that VU sees the change.',
    'If setup() throws an error, teardown() is not called. Clean up carefully inside setup.',
    'Skip them with <code>k6 run --no-setup --no-teardown</code>, useful when you rerun against data that already exists.'])}
<h3>Three of the rules in everyday words</h3>
<p>The rule with the 60 seconds: setup is not allowed to take for ever. If you want to create 10,000 test orders beforehand, one minute is not enough. Then you have to raise setupTimeout in the options.</p>
<p>The rule with the copy: what you return is written down, handed over and read out again. A list or a number survives this. A function does not. It is like dictating a recipe over the telephone. The words arrive. The cake does not.</p>
<p>And the rule with the mistake: if setup breaks off, nobody tidies up. Suppose that setup creates 100 test customers and then fails when logging in. teardown is not called, and the 100 customers remain in the database. After a month there are 3,000. So check in setup whether things worked, and if not, clean up right there.</p>
<h3>When you should not use it</h3>
<p>If all users order with one and the same account, this is not realistic. 500 people with one account share one basket. Some systems even lock an account if too much happens on it at the same time. Then setup should not get one token but a whole list of them, one for each user. How this is done is shown in the chapter on logging in.</p>
''', kw=['setup function', 'teardown function', 'setup data', 'token', 'setupTimeout', 'no-setup', 'login once'])

K.lesson('order', 'Watching the order of the stages', f'''
<h3>Trust is good, looking is better</h3>
<p>There is a drawing of the four stages, and you could simply believe it. But there is a way of learning that lasts much longer: put a small bell in every room, and listen to the order in which they ring.</p>
<p>This is what the next script does. In each of the four parts there is one line that prints something. No requests, no server. Only bells.</p>
{k6('life-order', 'Print a line from every stage', """
console.log(`init code (__VU=${__VU})`);                        ## top level: runs several times

export const options = { vus: 2, iterations: 4 };

export function setup() {
  console.log('setup, once');
  return { started: Date.now() };
}

export default function (data) {
  console.log(`VU ${__VU}, iteration ${__ITER}`);               ## the VU code loop
}

export function teardown(data) {
  console.log(`teardown, once, ${Date.now() - data.started} ms after setup`);
}
""", cut='log', expect='teardown, once')}
<h3>Reading the bells</h3>
<p>Before you read on, look at the output and count how often the line &ldquo;init code&rdquo; appears. Six times. And the number behind it is not always the same.</p>
<p>The first comes with number 0. k6 is reading your script for the very first time in order to find out what you want at all: how many users, how long. For this it has to read it from the top to the bottom. Then come two with the numbers 2 and 1. These are the two users who are each reading their own copy. Then 0 again: this is the helper who will carry out setup. After that setup rings, once.</p>
<p>Now come the rounds, user 1 and user 2, two each. Then the helper for teardown reads the script, with number 0 again. Teardown rings, once. And finally somebody reads it for the last time in order to write the summary.</p>
<p>So 2 users and 6 times init. If you had put a line at the top which writes &ldquo;test started&rdquo; into a file, it would be in there six times. This has already given many people a headache.</p>
<h3>Where __VU is 0</h3>
<p>Remember this small detail: outside the real rounds __VU is 0. The real users begin with 1. If you calculate something at the top such as users[__VU - 1], then it will be users[-1] in the first reading, so nothing. And the script breaks off before it has begun, although it would have been right for each real user. So such calculations belong in the default function.</p>
<p>The last number is also worth a look: 1 millisecond passed between setup and teardown. Four rounds that only print something are finished as quickly as this. This gives you an idea of how little k6 itself needs. Nearly all the time in a real test is waiting.</p>
{note('Which VU runs which iteration is up to k6. With shared iterations a fast VU can take more than its half. Never write a script that depends on a fixed order between VUs.', 'tip')}
''', kw=['lifecycle order', '__VU 0', 'init runs many times', 'setup once', 'teardown once'])

K.lesson('loop', 'The VU loop: what resets between iterations', f'''
<h3>The hotel room between two guests</h3>
<p>A guest leaves the hotel. The chambermaid comes. She changes the towels, empties the bin, makes the bed. The next guest should have the feeling of being the first. But she does not rebuild the bathroom. The pipes, the walls and the lamp stay. It would be madness to tear them out between two guests.</p>
<p>After each round k6 sends the chambermaid through. A virtual user has reached the end of the default function, and before he begins again from the top, some things are cleared away and others stay.</p>
<p>Cleared away are the cookies. These are small notes with which a website recognises you, for example, &ldquo;This is the one with three things in the basket.&rdquo; If they are gone, the next round is like a new visitor. This is usually what you want: 10 users in 100 rounds then look to the server like 1,000 different visitors, each with an empty basket.</p>
<p>What stays is the connection. The line to the server has been opened, and in the next round it is used again. This saves time, and a real browser does the same.</p>
{table(['Thing', 'Between iterations of one VU', 'Between different VUs'], [
    ['Cookies', 'Cleared (keep them with noCookiesReset: true)', 'Never shared'],
    ['TCP connections', 'Reused (drop with noVUConnectionReuse: true)', 'Never shared'],
    ['Top level variables', 'Keep their value', 'Each VU has its own copy'],
    ['Data from setup()', 'Same copy, any change stays in that VU', 'Each VU has its own copy']])}
<h3>Where this can deceive you</h3>
<p>Look at the second line and think about it. In the real world 1,000 different visitors open 1,000 lines. In your test 10 users open 10 lines and keep them. So the server saves itself 990 times opening a line. With https this is no small thing, since each time a secret key has to be agreed on. So if you want to know how your server copes with a crowd of new visitors, you have to switch this off with noVUConnectionReuse. The numbers will get worse, and they will be more honest.</p>
<p>And the third line is the other trap. A list that you created at the top is not emptied. If you add something in every round, then it gets longer and longer. After an hour with 500 users your memory is full, and k6 becomes slow. The report then shows long response times, and everybody looks for the mistake on the server. But it was the tool itself that was out of breath.</p>
{deep('async functions and the event loop', '<p>The default function, setup and teardown may be async functions. k6 waits until every promise they start has finished. If a promise can never finish, k6 v2 reports that the function did not finish because it is still awaiting an operation that never completed. Use async for the browser module, WebSockets and http.asyncRequest. Plain synchronous http.get is still the simplest choice for most protocol tests.</p>')}
<h3>A small rule of thumb</h3>
<p>If you are not sure whether something stays or not, print it. One line with console.log and three rounds with a single user. This takes ten seconds and is better than any memory. You can even keep a small file with such bells and use it whenever a new version of k6 comes out.</p>
''', kw=['VU loop', 'iteration reset', 'cookies cleared', 'noCookiesReset', 'connection reuse', 'async default function'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
<h3>A second example: a day at the swimming pool</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Let us go through the four parts once more with a completely different picture, since whoever knows the order by heart never again wonders why a variable is empty.</p>
<p>An outdoor pool opens at nine. At half past eight, long before the first guest, the caretaker arrives. He fills the pool, measures the chlorine and writes the value on a board at the entrance: 0.6. He does this once, for everybody. This is setup, and the board is what setup returns.</p>
<p>But before he even begins, every guest has already done something at home. They have packed their bag: towel, goggles, sun cream. Each packs their own, and nobody can use the bag of somebody else. If somebody marks a hundred towels with their name, then this costs a hundred times the effort, even if all of them say the same. This is the init code. It runs once for each guest and before the pool opens.</p>
<p>Then the guests come. Each reads the board as they go in. If one of them takes a pen and changes the 0.6 to a 6, only their own copy of the board changes. In k6 every user gets a copy of the data. The others never learn anything about it. The guests swim a lane, rest, swim another. Each lane is a round of the default function. The bag stays with them the whole day, so somebody who counts their lanes in their head knows in the tenth lane that it is the tenth. But they do not know how many lanes the others have swum. If you want to know that, you have to ask the lifeguard at the end, and with k6 the lifeguard is a metric.</p>
<p>At seven in the evening the pool closes, and the caretaker comes back. He empties the pool and takes the board down. This is teardown. He knows what is on the board, since he wrote it himself. He does not know what the guests thought during the day.</p>
<p>Now three questions, and try to answer each before you read on. Can the caretaker use a towel from a guest&rsquo;s bag in the morning? No, he has a bag of his own. Can a guest tell the caretaker in the evening how many lanes they swam? Not directly. The data only travels in one direction, from setup outwards. And what happens if the caretaker finds a dead rat in the pool in the morning? Then he does not open at all. If setup throws an error, no user ever starts, and this is exactly what you want. A pool with a closed door is annoying. A pool that opens with bad water is worse.</p>
<p>If you ever stand in front of a script with an undefined and do not know what is going on, ask yourself, &ldquo;Who packed this, the caretaker or the guest, and is the person who needs it now allowed to reach it?&rdquo; In nine cases out of ten the answer is there straight away.</p>
{ladder(
    '<p>Know the four stages: init, setup, VU code, teardown.</p>',
    '<p>Read files in init, log in once in setup, pass the token through data, clean up in teardown.</p>',
    '<p>Avoid measuring the wrong thing, for example logging in every iteration by mistake, and know the timeouts.</p>',
    '<p>Design setup for huge tests: pre created users, tokens per VU from a SharedArray, and teardown that is safe to rerun.</p>')}
{challenge('life-setup-ch', 'Move the login to setup', 'This script logs in on every iteration, so most of the load hits the login page. Move the login into setup() and pass the token to the default function, so that only one login request is made in the whole test.', """
import http from 'k6/http';
import { check } from 'k6';

export const options = { vus: 3, iterations: 9 };
const H = { 'Content-Type': 'application/json' };

export default function () {
  const login = http.post('http://localhost:3333/api/login', JSON.stringify({ username: 'ravi', password: 'pass123' }), { headers: H });
  const token = login.json('token');
  const res = http.post('http://localhost:3333/api/orders', JSON.stringify({ itemId: 1, qty: 2 }), { headers: { ...H, Authorization: `Bearer ${token}` } });
  check(res, { 'order placed': (r) => r.status === 201 });
}
""", [('Only one login request in the whole test', "r.reqLog.filter(x => x.url.includes('/api/login')).length === 1"), ('9 orders placed', "r.reqLog.filter(x => x.url.includes('/api/orders') && x.status === 201).length === 9"), ('A setup function is used', "src.includes('export function setup')")], """
export function setup() {
  const login = http.post('http://localhost:3333/api/login', JSON.stringify({ username: 'ravi', password: 'pass123' }), { headers: H });
  return { token: login.json('token') };
}

export default function (data) {
  const res = http.post('http://localhost:3333/api/orders', JSON.stringify({ itemId: 1, qty: 2 }), { headers: { ...H, Authorization: `Bearer ${data.token}` } });
  check(res, { 'order placed': (r) => r.status === 201 });
}""")}
<h3>A hint for the exercise</h3>
<p>You are the tour guide. In the script each guest goes to the reception by themselves. Take the lines with the login out of the default function and put them into a new function, <code>export function setup()</code>. At its end you have to hand something over, otherwise nobody gets anything. And do not forget to write &ldquo;data&rdquo; in the brackets of the default function. If this word is missing, k6 does hand the key over, only nobody holds out their hand.</p>
{grow('Name the four stages.', 'Use setup and teardown well.', 'Design data flow for very large tests.')}
<h3>A wrong belief</h3>
<p>&ldquo;setup runs once per user.&rdquo; No. It runs once per test. For what is to happen once per user there is no separate part. If you need this, you do it in the default function in the first round, with the question whether __ITER is 0. This difference is worth writing on a small note next to your screen: once per user is init, once per test is setup, once per round is the default function.</p>
''', kw=['beginner to expert', 'challenge', 'login once'])

K.lesson('recap', 'Chapter summary', f'''
<p>Describe a day at your school, in your office or at home with the four parts. What is prepared for each person? What does one person do once for everybody? What is repeated all day? What does one person do at the end? In a kitchen this could be: everyone puts on an apron, one person switches on the oven, everyone cooks one dish after another, one person cleans the stove.</p>
<p>Then set the animation to 1 user and 1 round. Before you play it, write down how often each part will take place. You will notice that even the smallest test in the world has to read your script at least twice.</p>
{recap([
    '<b>init</b>: top level code, runs once per VU and a few extra times, no requests (exit code 107), open() files here.',
    '<b>setup()</b>: once before the load, can make requests, returns data for every VU. 60 second setupTimeout.',
    '<b>default(data)</b>: the VU loop, cookies cleared each iteration, connections kept.',
    '<b>teardown(data)</b>: once after the load, not called if setup threw.',
    '<b>Flags</b>: --no-setup and --no-teardown skip them.'],
    'Requests and options 4.1: every kind of HTTP request and what the response gives you.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which stage runs once before the load starts and may make requests?', ['init', 'setup', 'default', 'teardown'], 1, 'Before the load.', 'Its return value goes to every VU.')
K.quiz('e', 'Which two stages are required?', ['setup and teardown', 'init and the default function', 'only teardown', 'all four'], 1, 'The minimum script.', 'setup and teardown are optional.')
K.quiz('e', 'Where should open() be called?', ['In the default function', 'In init code', 'In teardown', 'Anywhere'], 1, 'Files load before the test.', 'open() fails in VU code.')
K.quiz('m', 'What happens if init code calls http.get?', ['It works', 'k6 stops with exit code 107: requests are not supported in the init context', 'It is retried', 'Only VU 1 runs it'], 1, 'Not allowed.', 'Use setup for requests before the load.')
K.quiz('m', 'What does default(data) receive?', ['The options', 'A copy of what setup returned', 'The response', 'Nothing'], 1, 'From setup.', 'Copied as JSON.')
K.quiz('m', 'Between two iterations of the same VU, cookies are', ['kept', 'cleared, unless noCookiesReset is true', 'shared with other VUs', 'sent to teardown'], 1, 'New visitor each time.', 'Connections are kept.')
K.quiz('m', 'Why log in once in setup instead of every iteration?', ['It is required', 'Otherwise most of the load hits the login page and you measure the wrong thing', 'Tokens expire', 'setup is faster'], 1, 'Measure what you mean.', 'Unless login itself is what you test.')
K.quiz('h', 'setup() takes 90 seconds with default options. What happens?', ['Nothing', 'The test fails before any VU starts, setupTimeout is 60s', 'Teardown runs', 'VUs start anyway'], 1, '60 seconds.', 'Raise setupTimeout if needed.')
K.quiz('h', 'setup returns { fn: () => 1 }. What does the VU get?', ['The function', 'No working function, data is copied as JSON', 'An error at init', 'A promise'], 1, 'JSON copy.', 'Only plain data survives.')
K.quiz('h', 'setup() throws an error. Is teardown() called?', ['Yes', 'No', 'Only in the cloud', 'Twice'], 1, 'Docs warning.', 'Clean up inside setup.')
K.quiz('x', 'Interview: why does k6 run init code once per VU?', ['A bug', 'Each VU is its own JavaScript runtime, so each one needs its own copy of the script, imports and options', 'To warm the cache', 'To count VUs'], 1, 'Separate runtimes.', 'That is also why large data needs SharedArray.')

K.calc('e', 'A test has 50 VUs. At least how many times does init code run (once per VU plus once to read options)?', '51', 'Add one.', ['50 VUs.', 'Plus 1 for the options.', eq('50 + 1 = 51')], check=51)
K.calc('e', 'With login in every iteration, 3 VUs run 9 iterations. How many login requests?', '9', 'One per iteration.', ['9 iterations.', '1 login each.', eq('9 logins')], check=9)
K.calc('m', 'Moving login to setup leaves 1 login request instead of 9. By what percent did logins drop? Give 1 decimal.', '88.9', '(old − new) ÷ old.', ['9 − 1 = 8.', '8 ÷ 9 = 0.889.', eq('88.9%')], check=800 / 9, tol=0.05)
K.calc('m', 'A 2 MB JSON file is opened with open() in init and the test has 200 VUs. About how many MB of copies is that?', '400', 'One copy per VU.', ['2 MB per VU.', '200 VUs.', eq('2 × 200 = 400 MB')], check=400)
K.calc('h', 'setup creates 500 users, each in 120 ms, one after another. Is it within the 60 s setupTimeout? Give the seconds.', '60', '500 × 0.12.', ['500 × 120 ms = 60,000 ms.', '= 60 s, right at the limit.', eq('60 s, raise setupTimeout to be safe')], check=60)
K.calc('h', 'The same 2 MB file in a SharedArray is kept once. How many MB are saved compared with 200 copies?', '398', 'Copies minus one.', ['200 copies = 400 MB.', 'Shared = 2 MB.', eq('400 − 2 = 398 MB')], check=398)

K.must('Four stages', 'init (top level), setup() once, default(data) per iteration, teardown(data) once.')
K.must('Init rules', 'Runs once per VU and a few extra times. Imports, options and open() go here. No requests (exit code 107).')
K.must('setup data', 'Returned value is copied as JSON to every VU and to teardown. Each VU has its own copy.')
K.must('Timeouts', 'setupTimeout and teardownTimeout are 60s by default.')
K.must('Iteration reset', 'Cookies cleared each iteration, keep alive connections kept, top level variables stay per VU.')

T = K.topic(
    slug='k6-lifecycle', topic='k6-lifecycle', step=(3, 'Install and first run', 'k6-s3', 'Install k6, run your first test and learn the test lifecycle.', 'Beginner'),
    title='The test lifecycle: init, setup, VU code and teardown', short='Test lifecycle', badge='3.3', minutes=40,
    lead='The four stages every k6 test goes through, what belongs in each one, why init cannot make requests, how setup passes data such as a login token to every VU, and what resets between iterations.',
    desc='k6 test lifecycle, init context, setup function, teardown function, setup data, setupTimeout, open(), exit code 107, VU loop, cookies reset',
    summary='init, setup, VU code and teardown, with real runs that prove the order.',
    keywords=['test lifecycle', 'setup', 'teardown', 'init context', 'setup data'],
    recap='<p>Init prepares, setup runs once before the load, the default function is the loop every VU repeats, and teardown runs once at the end.</p>',
    added='2026-12-03')
