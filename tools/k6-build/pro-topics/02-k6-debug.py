# Automation 13.2: debugging k6 scripts. Facts from the Grafana k6 documentation (using-k6/http-debugging: --http-debug
# logs requests and responses without the body, --http-debug=full adds the body, --http-debug-redact masks
# Authorization, Cookie, Set-Cookie and API key headers but not URLs or bodies; javascript-api/error-codes and the shared
# k6-errors-list: 1050 request timeout, 1101 no IP for host, 1211 dial timeout, 1212 connection refused, 1220 reset by
# peer, 1310 unknown certificate authority, 1400 to 1599 HTTP status; testing-guides/running-large-tests: context deadline
# exceeded, i/o timeout, socket: too many open files), the k6 v2.4.0 command help (k6 inspect, k6 archive, -v,
# --console-output, -w/--throw, --log-format) and real runs, checked December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, conf, term, ostabs, challenge

K = Kit()

K.lesson('why', 'A calm way to find what went wrong', f'''
<h3>The lamp that does not light up</h3>
<p>In the evening you press the switch, and the lamp stays dark. There are people who now call an electrician, buy a new lamp and unscrew the switch, all at the same time. And there are people who do one thing after another. Is there light in the next room? Yes, so there is electricity. They screw in a bulb that works for certain. Still dark. They plug the lamp into a different socket. It is lit. So it is the socket.</p>
<p>It took three minutes. Each step halved the number of possible causes. This is all there is to looking for faults. It is not a talent. It is patience and an order.</p>
<h3>A red test has four possible fathers</h3>
<p>If a k6 test goes wrong, there are four places at which it can be stuck. The path to the server: the address is wrong, a firewall is in between. Your script: a typing error, a token that is missing. The system itself: it is too slow, or it breaks. And the computer on which k6 is running: it is exhausted.</p>
<p>People have a favourite suspect. Testers think of the system first. Developers think of the test first. Both are often wrong, and because each is so sure, two hours pass in which nobody looks. So do not begin with a suspicion. Begin with the question, &ldquo;Which of the four is it?&rdquo;</p>
{viz('k6debug')}
<h3>Look for clues</h3>
<p>In the animation you choose a message that you have really seen, and step through how to go about it. The first is &ldquo;connection refused&rdquo;. First the run is made small: one user, one round. Then all four places are still possible. And then comes the clue: the status is 0. No server ever answers with 0. So nobody answered. With this three of the four are out of the running, and what remains is the path.</p>
<p>Now choose &ldquo;too many open files&rdquo;. It sounds as if something is wrong with the server. The clue says that the computer that makes the load has run out of handles. The server may be sleeping peacefully. If you had called the developer now, he would have searched for an hour in the wrong house.</p>
<p>Play through all seven. Before you click further, say aloud which of the four places you suspect. After the seventh you will notice that certain words lead you to the right door straight away.</p>
{steps('The debugging routine', [
    '<b>Shrink the run.</b> Use 1 VU and 1 iteration: <code>k6 run --vus 1 --iterations 1 script.js</code>. Problems are much easier to read without noise.',
    '<b>Read the first error, not the last.</b> One early failure, such as a failed login, often causes all the errors after it.',
    '<b>See the real traffic.</b> Add <code>--http-debug</code>, or <code>--http-debug=full</code> to include bodies.',
    '<b>Print what the script sees.</b> Use <code>console.log</code> on status, headers and the parts of the body you use.',
    '<b>Fix one thing and run again.</b> Then grow the load back step by step.'])}
<h3>Why making it small comes first</h3>
<p>With 200 users you get 200 error messages in one second, all mixed up. It is as if 200 people were shouting at you at the same time that something is wrong with the lift. With one user and one round you get a single message, in a single line, and you can read it.</p>
<p>And there is something else. If the error is gone with one user, you have learned something important: it has to do with the load, or with several users doing something at the same time. Perhaps all of them use the same account. If it is still there with one user, it has nothing to do with the load. With one single command you have halved the world.</p>
<p>The second step is just as important and is ignored even more often: read the first message and not the last. If the login fails, everything after it fails as well. The last message then says, &ldquo;Cannot read token of null&rdquo;, in line 87. You stare at line 87 for half an hour. The mistake is in line 12.</p>
''', kw=['debugging', 'troubleshooting', '1 VU 1 iteration', 'debug routine'])

K.lesson('httpdebug', 'See every request and response', f'''
<h3>Reading the letter before you post it</h3>
<p>You write to an authority, and an answer comes back: &ldquo;Your application is incomplete.&rdquo; You are certain that you put everything in. So on the second attempt you make a photocopy of everything before you seal the envelope. And there you see it: the signature is missing. You had thought about it, and you had not done it.</p>
<p>With requests it is the same. You are convinced that you are sending the token. The server says, &ldquo;I do not know you.&rdquo; One of the two is wrong. Instead of arguing, look into the envelope.</p>
{k6('dbg-http', 'Headers in and out, with secrets masked', """
import http from 'k6/http';

export const options = { vus: 1, iterations: 1 };

export default function () {
  http.get('http://localhost:3333/api/me', {
    headers: { Authorization: 'Bearer abc123secret' },   ## a made up token, so the cafe says 401
  });
}
""", args='--summary-mode disabled --http-debug --http-debug-redact', lab=False, expect='REDACTED', why='Read the Request block: the Authorization header went out, but its value shows as Bearer ***REDACTED***. Read the Response block: 401 Unauthorized. So the request was sent fine and the token itself is wrong.')}
<h3>What is in the envelope</h3>
<p>--http-debug prints every letter, the outgoing and the incoming one. Let us read it.</p>
<p>&ldquo;Request: GET /api/me HTTP/1.1&rdquo;. So the address is right. &ldquo;Host: localhost:3333&rdquo;, the right server. &ldquo;Authorization: Bearer ***REDACTED***&rdquo;. So the header is there, it is spelled correctly, and the word Bearer is there as well.</p>
<p>&ldquo;Response: HTTP/1.1 401 Unauthorized&rdquo;. The server got the letter, read it, and says no.</p>
<p>With this the case is nearly solved. It was sent, it has the right form, and it was refused. So the content is wrong, the token itself. In this example it was invented. You have not guessed anything. You have looked, and three out of four suspicions have resolved themselves.</p>
<h3>Why it says REDACTED there</h3>
<p>The second flag, --http-debug-redact, puts a black bar over everything that is secret. Always use it. The reason is not that you do not trust yourself. The reason is that such outputs travel. You copy them into a chat because you need help. They are saved in the log of the build machine, which 40 people can read, for a year. A valid token in there is a key under the doormat.</p>
<p>The bar does not take anything away from you that you need. You want to know whether the header is there and what form it has. The value itself hardly ever helps.</p>
<p>But note the limit: it covers certain headers. If you use =full and there is a password in the body, then it is there in plain text. With the body you have to look after it yourself.</p>
{table(['Flag', 'Shows', 'Use it when'], [
    ['<code>--http-debug</code>', 'method, URL, status and all headers', 'checking auth headers, cookies, redirects'],
    ['<code>--http-debug=full</code>', 'the same plus request and response bodies', 'checking the JSON you post and get back'],
    ['<code>--http-debug-redact</code>', 'masks Authorization, Cookie, Set-Cookie, X-Api-Key and similar headers', 'any log you will share or keep']])}
<h3>How much of it do you want</h3>
<p>Without an addition you see the head of the letter: address, headers, status. This is enough for everything to do with logging in, cookies and redirects. With =full you also see what is inside. You need this if the server says, &ldquo;Your data is wrong,&rdquo; status 400 or 422. Then compare what you sent with what it expects, field by field. Quite often there is a number in quotation marks, or a field is called userName and not username.</p>
<p>Use this only with one user and one round. With 100 users your terminal turns into a waterfall, and the test is no longer a test, since the computer is only busy with printing.</p>
{note('--http-debug-redact only masks headers. A token in the URL or in a body is still printed with =full. With k6 cloud run, debug output also goes to the cloud logs.', 'warn')}
''', kw=['--http-debug', '--http-debug=full', '--http-debug-redact', 'request log', 'response log'])

K.lesson('console', 'Print what the script sees', f'''
<h3>&ldquo;What do you see?&rdquo;</h3>
<p>You are helping somebody on the telephone to put a cupboard together. &ldquo;Now take the long board.&rdquo; &ldquo;I have it.&rdquo; &ldquo;And screw it to the left.&rdquo; &ldquo;It does not fit.&rdquo; You could go on giving instructions now. Or you ask, &ldquo;What exactly do you have in your hand?&rdquo; &ldquo;The one with the three holes.&rdquo; &ldquo;It should have four.&rdquo; There it is.</p>
<p>console.log is this question. You no longer ask what the script should have in its hand but what it has.</p>
{k6('dbg-console', 'Look inside a response before you trust it', """
import http from 'k6/http';

export const options = { vus: 1, iterations: 1 };

export default function () {
  const res = http.post('http://localhost:3333/api/login',
    JSON.stringify({ username: 'asha', password: 'pass123' }),
    { headers: { 'Content-Type': 'application/json' } });
  console.log('status', res.status);                          ## first: did it work at all
  console.log('content type', res.headers['Content-Type']);   ## is it really JSON
  console.log('keys', Object.keys(res.json()));               ## which fields can I use
}
""", args='--summary-mode disabled', expect='status 200', why='Three short lines tell you the login worked, the answer is JSON, and the field you need is called token. Now you can write res.json().token with confidence.')}
<h3>Three questions in the right order</h3>
<p>The script asks three questions after logging in, and the order is not random.</p>
<p>First: did it work at all? Status 200. Only if this is right is it worth looking further.</p>
<p>Second: what kind of thing is it? application/json. This sounds superfluous. But if it says text/html here, then you have not got the data but a page, usually the one with the login or an error page. An attempt to read it as JSON breaks with a message that sounds terribly complicated. This one line saves you from it.</p>
<p>Third: what is inside? Not the whole content, only the names: token and user. Now you know that it is called token and not access_token or jwt. You can write res.json().token without guessing.</p>
<p>Print small things. If you print the whole body, with a page of 200 kilobytes you will have to scroll through 3,000 lines. If you need a piece of it, take the first 200 characters: res.body.slice(0, 200).</p>
{k6('dbg-refused', 'A request that never reached the server', """
import http from 'k6/http';

export const options = { vus: 1, iterations: 1 };

export default function () {
  const res = http.get('http://localhost:3999/api/menu');   ## wrong port on purpose
  console.log(res.status, res.error_code, res.error);       ## status 0 means no response at all
}
""", args='--summary-mode disabled', lab=False, expect='connection refused', why='Status 0 is the key. The server never answered, so look at the URL, port, DNS or firewall, not at the application. Error code 1212 means the connection was refused.')}
<h3>When nobody answers</h3>
<p>This one is wrong on purpose. The port is 3999, and nobody lives there. Look at the output. First there is a warning by k6 itself: &ldquo;Request Failed&rdquo;. Then comes our own line: 0, 1212, connection refused.</p>
<p>0 is not a status that a server sends. It is k6&rsquo;s way of saying, &ldquo;I never got an answer.&rdquo; You should learn this by heart. A status of 500 means, &ldquo;There is somebody there, and they are not well.&rdquo; A status of 0 means, &ldquo;There is nobody there.&rdquo; In the first case call the developer. In the second, first look at your own address.</p>
<p>And notice that the script did not break. After a failed request it calmly went on to the next line. This is on purpose, since a visitor whose page does not load does not make the world stand still either. But it also means that a mistake at the beginning trickles through to the end, unless you check.</p>
{ostabs([
    ('Save console to a file', term('Terminal: keep console lines apart from k6 logs', """k6 run --console-output=console.log script.js""")),
    ('JSON logs', term('Terminal: logs as JSON lines, easy to search in CI', """k6 run --log-format=json script.js""")),
    ('Verbose', term('Terminal: extra detail about what k6 itself is doing', """k6 run -v script.js""")),
])}
<h3>Keeping things apart</h3>
<p>The three tabs are for when it becomes more. The first writes your own messages into a separate file, so that they do not get in the way of the report. The second makes one line of JSON out of each message. This is for machines: on a build server you can then search for all the lines with level error. And -v makes k6 talkative about itself: which files it is reading, which settings it has found. You only need this if k6 itself behaves strangely.</p>
<p>And when you have finished, take the lines out again. A console.log in a function that runs 1,000 times per second is a brake that you have built in yourself. If you want to leave one in, let only the first user speak: if (exec.vu.idInTest === 1).</p>
''', kw=['console.log', 'res.status 0', 'error_code', '--console-output', '--log-format json', 'verbose'])

K.lesson('codes', 'Read the error codes', f'''
<h3>The letters on the washing machine</h3>
<p>The washing machine stops, and E18 appears in the display. You could now shake it. Or you look in the booklet: &ldquo;E18: water does not drain, clean the filter.&rdquo; After five minutes it is running.</p>
<p>Somebody at the manufacturer thought in advance about what could go wrong, and gave each case a number. k6 has done the same. If a request fails before an answer comes, there is a number in res.error_code.</p>
{table(['error_code', 'Meaning', 'Look at'], [
    ['1050', 'the HTTP request timed out', 'a slow server, or a timeout that is too short'],
    ['1101', 'no IP found for the host name', 'DNS and spelling of the host'],
    ['1211', 'dial timeout', 'network path or firewall'],
    ['1212', 'connection refused', 'wrong port, or the service is down'],
    ['1220', 'connection reset by the other side', 'the server or a load balancer closing connections'],
    ['1310', 'unknown certificate authority', 'TLS setup, test certificates'],
    ['1400 to 1599', 'the HTTP status, for example 1404 for 404', 'the application itself']])}
<h3>The first digits tell you the storey</h3>
<p>You do not have to learn the numbers by heart. Look at how they are arranged. 11.. is about the name: the computer could not find out where it has to go. 12.. is about the connection: it knows where, but could not get in. 13.. is about encryption: it got to the door, and they could not agree on a secret language. 14.. and 15.. are ordinary answers: 1404 is a 404 and 1503 is a 503.</p>
<p>So the larger the number, the further the request has got. This is like a parcel. Address does not exist. Address exists, nobody opens the door. Somebody opens, but does not accept identification. Somebody accepts it and says, &ldquo;That is not for us.&rdquo; For each of these four a different person is responsible.</p>
<p>1211 and 1212 are often confused. 1212, refused: somebody said &ldquo;no&rdquo; at once. The computer is there, but no program is listening at this door. 1211, timeout: nobody said anything at all. Usually a firewall is swallowing the request without a word. Refused comes after a millisecond, timeout after 30 seconds. You recognise it from the waiting alone.</p>
{table(['Message in the log', 'Usual cause', 'First thing to try'], [
    ['<code>connect: connection refused</code>', 'nothing listens on that host and port', 'check BASE_URL and that the app is up'],
    ['<code>context deadline exceeded</code> or <code>i/o timeout</code>', 'the server is too slow or the network drops packets', 'look at server metrics, set the timeout param on purpose'],
    ['<code>socket: too many open files</code>', 'the load generator hit its file limit', 'raise ulimit, see the OS tuning in 12.2'],
    ['<code>Insufficient VUs, reached N active VUs</code>', 'an arrival rate executor ran out of VUs', 'raise preAllocatedVUs or maxVUs'],
    ['<code>the body is null so we can&#39;t transform it to JSON</code>', 'res.json() on a failed request', 'check res.status before reading the body'],
    ['<code>SyntaxError</code> with hint script exception', 'broken code, exit code 107', 'read the file and line number in the message']])}
<h3>From the message to the first move</h3>
<p>The second table is meant for hanging on the wall. On the left is what you see, on the right is what you do first. Let us go through three.</p>
<p>&ldquo;context deadline exceeded&rdquo; sounds like lawyers. It means, &ldquo;I stopped waiting.&rdquo; The server did not answer within the time. This is often a real finding: it is overloaded. Do not simply raise the waiting time so that the message disappears. A customer does not wait for 60 seconds either.</p>
<p>&ldquo;Insufficient VUs&rdquo; is a warning and not an error. You had asked for 200 orders per second, and k6 had nobody free any more to carry out the next one. Either you gave it too few people, or, and this is more frequent, the server became so slow that all of them are standing in the queue. So before you raise maxVUs, look at the response time.</p>
<p>&ldquo;the body is null&rdquo;: you tried to read a letter that never came. The mistake is not here. It is one line higher up, with the request that failed.</p>
{deep('Make failed requests stop the iteration', '<p>By default a failed request only prints a warning and the script carries on. With <code>-w</code> or <code>--throw</code>, warnings such as a failed request become errors that end that iteration. This is handy while writing a script, because the first problem stops the flow right where it happened.</p>')}
''', kw=['error codes', '1212', '1050', 'connection refused', 'context deadline exceeded', 'too many open files', '--throw'])

K.lesson('tools', 'k6 inspect and k6 archive', f'''
<h3>The dress rehearsal and the suitcase</h3>
<p>Before the premiere there is a dress rehearsal in the theatre. The light, the costumes, the order. Nobody is in the audience, and nothing depends on it. And when the theatre goes on tour, everything is packed into boxes, and there is a list on each. In the next town they unpack them, and it is the same play.</p>
<p>k6 has a command for each of the two.</p>
{term('Terminal: check the plan before a long test', """k6 inspect --execution-requirements ramp.js""", """{
  "vus": null,
  "scenarios": { "shop": { "executor": "ramping-vus", ... } },
  ...
  "totalDuration": "5m30s",
  "maxVUs": 50
}""")}
<h3>k6 inspect: what would you do if I let you</h3>
<p>You have a script with stages, you pass on two variables, and in the start command there is also a flag. What now applies? The one from the script or the one from the command? You could think about it. You could start it and find out after 40 minutes that the ramp was wrong.</p>
<p>k6 inspect reads everything, puts it together and tells you what would happen, without sending a single request. With --execution-requirements it adds two lines that are worth their weight in gold: totalDuration, how long it will take altogether, and maxVUs, how many users there will be at most. &ldquo;5m30s&rdquo; and &ldquo;50&rdquo;. If you had expected 30 minutes and 500 users, you have just saved yourself half an hour and an embarrassing conversation.</p>
<p>Make this a habit before each long test. It takes one second.</p>
{note('The script ramps for 1m, holds for 3m and ramps down for 1m, which is 5 minutes. k6 inspect says 5m30s because it adds the default gracefulStop of 30 seconds. Knowing the real maximum length helps you set a CI job timeout.', 'tip')}
{ostabs([
    ('Make an archive', term('Terminal: pack the test and everything it needs', """k6 archive script.js -O test.tar""")),
    ('Run an archive', term('Terminal: run it anywhere, the same way', """k6 run test.tar""")),
    ('Look inside', term('Terminal: list what was packed', """tar tf test.tar""", """metadata.json
data
file
file/home/asha/perf/script.js""")),
])}
<h3>k6 archive: everything into one suitcase</h3>
<p>&ldquo;It works on my computer.&rdquo; You know this sentence. Your script imports two helpers, reads a file with customers and needs a certain folder structure. You send your colleague the script, and he gets, &ldquo;File not found.&rdquo; You send the file. &ldquo;Module not found.&rdquo;</p>
<p>k6 archive packs everything into one single file: the script, the helpers, the data, and the options that applied. Your colleague types k6 run test.tar, and it is exactly the same test. This is not only useful for colleagues. If you archive the test with which you gave the green light for a release, you can repeat precisely this one in a year&rsquo;s time, even if the script in the repository has been changed fifty times since.</p>
<p>Look into it once with tar tf. In metadata.json are the options. And there you will notice something important: everything is really in there. If there was a password in one of your files, it is in the suitcase too. So do not hand it on without having looked inside.</p>
{note('An archive can contain data files and the values of environment variables used when it was made. Check it before you share it outside the team.', 'warn')}
''', kw=['k6 inspect', 'execution-requirements', 'k6 archive', 'tar', 'totalDuration'])

K.lesson('ch', 'Hands on: find the bug', f'''
<h3>Your first case</h3>
<p>In the lab a script is waiting that does not work. It logs in, that succeeds, and then /api/me says 401. There are two mistakes in it, not one.</p>
{challenge('debug-ch', 'Fix the login flow', 'This script logs in and then reads /api/me, but /api/me keeps answering 401. Use what you learned to find out why and fix it, so that both checks pass. Hint: print the login answer and look at how the token must be sent.', """
import http from 'k6/http';
import { check } from 'k6';

export const options = { vus: 1, iterations: 1 };

export default function () {
  const login = http.post('http://localhost:3333/api/login',
    JSON.stringify({ username: 'asha', password: 'pass123' }),
    { headers: { 'Content-Type': 'application/json' } });
  check(login, { 'logged in': (r) => r.status === 200 });
  const me = http.get('http://localhost:3333/api/me', {
    headers: { Authorization: login.json().tokn },
  });
  check(me, { 'me is 200': (r) => r.status === 200 });
}
""", [('Login check passes', "r.checks.some(c => c.name === 'logged in' && c.fail === 0 && c.pass > 0)"), ('/api/me answers 200', "r.checks.some(c => c.name === 'me is 200' && c.fail === 0 && c.pass > 0)"), ('The token is sent as a Bearer header', "/Bearer/.test(src)")], """
  const me = http.get('http://localhost:3333/api/me', {
    headers: { Authorization: `Bearer ${login.json().token}` },
  });""")}
<h3>A hint for the exercise</h3>
<p>Do not look for the mistake by staring at the code. Go about it as you have learned. The login works, so the path and the server are fine. The answer to the second request is 401 and not 0, so somebody answered. What remains is the token. Ask the script what it has in its hand: print Object.keys(login.json()). Compare the name with the one in the script, letter by letter. Then ask yourself how the token has to be handed over, and which word belongs in front of it. After the first repair it will still be red. This is normal, and it is the most important lesson of the exercise: a repair that changes nothing visible was not necessarily wrong. Perhaps there was a second mistake behind the first.</p>
<h3>Where you stand</h3>
{ladder(
    '<p>Run with 1 VU and 1 iteration and read the first error.</p>',
    '<p>Use --http-debug, console.log and res.status to see what really happened.</p>',
    '<p>Read error codes, use k6 inspect to check options and k6 archive to share a test.</p>',
    '<p>Separate script bugs, load generator limits and real server problems quickly, and teach the routine to the team.</p>')}
{grow('Shrink the run.', 'Look at the real traffic.', 'Name the broken layer.')}
<h3>A wrong belief</h3>
<p>&ldquo;I changed four things, and now it works.&rdquo; This feels good, and you have learned nothing. Which of the four was it? Perhaps three were superfluous, and one of them does damage that you will only notice in March. Change one thing, start it, look. If it did not help, undo it. This sounds slower. It is quicker, since after an hour you know what was going on, and you do not have to begin again next week.</p>
<h3>A second example: the child with a stomach ache</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A child has a stomach ache every Tuesday. The parents take away the milk, then the bread, then everything at once. On Wednesday it is better. They are relieved: it was the food.</p>
<p>The next Tuesday it comes back, although it hardly ate anything. The grandmother asks different questions. &ldquo;Since when? Only on Tuesdays? What is on Tuesdays?&rdquo; Swimming lessons. &ldquo;Is it there in the holidays as well?&rdquo; No. &ldquo;And on the Tuesday on which the teacher was ill?&rdquo; Not on that one either.</p>
<p>She did not know anything about medicine. She did three things: she looked for when it occurs and when it does not, she compared two cases that differ in only one point, and she did not let herself be satisfied with the first explanation that seemed to work. With this you find mistakes in scripts, in servers and in cars. The commands in this chapter are only the torch. This is the way to search.</p>
''', kw=['challenge', 'fix the script', 'beginner to expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>The next time something in your household does not work, a remote control, a tap, a printer, stop for a moment. Write down the four places at which it could be stuck. Then think of a single test that rules out half of them. Carry it out. Then the next one. Notice how much calmer you are than usual.</p>
<p>Then choose the message in the animation that you have already seen in real life, or that you fear the most. Write the clue and the first move on a slip of paper and stick it next to your screen. In half a year you will need it, on a Friday, at ten to five.</p>
{recap([
    '<b>Shrink first</b>: 1 VU, 1 iteration, read the first error.',
    '<b>--http-debug</b> shows headers, <b>=full</b> adds bodies, <b>--http-debug-redact</b> hides secrets in headers.',
    '<b>console.log</b> small pieces: status, content type, the keys you need. Status 0 means no response at all.',
    '<b>error_code</b> names the layer: 1212 refused, 1050 timeout, 1101 DNS, 14xx and 15xx are HTTP statuses.',
    '<b>k6 inspect</b> shows final options and total duration, <b>k6 archive</b> packs a test to run anywhere.'],
    'Pro 14.1: finding the real bottleneck in a system under load.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What is the first step when a script fails?', ['Add more VUs', 'Run it with 1 VU and 1 iteration', 'Delete the checks', 'Restart the server'], 1, 'Shrink.', 'Small runs are easy to read.')
K.quiz('e', 'Which flag prints requests and responses?', ['--verbose-http', '--http-debug', '--trace', '--log'], 1, 'HTTP debug.', 'Add =full for bodies.')
K.quiz('e', 'What does res.status 0 mean?', ['Success', 'No response came back at all', '404', 'A redirect'], 1, 'No response.', 'Look at network, DNS or port.')
K.quiz('m', 'What does --http-debug-redact hide?', ['Everything', 'Secret parts of credential headers such as Authorization and cookies', 'URLs and bodies', 'Status codes'], 1, 'Headers only.', 'Tokens in URLs or bodies still show.')
K.quiz('m', 'error_code 1212 means?', ['Timeout', 'Connection refused', 'DNS failure', 'HTTP 404'], 1, 'Refused.', 'Wrong port or service down.')
K.quiz('m', 'What does k6 inspect --execution-requirements add?', ['Runs the test', 'Total duration and max VUs', 'A report', 'A Docker image'], 1, 'Requirements.', 'It includes gracefulStop.')
K.quiz('m', 'Why use k6 archive?', ['To compress results', 'To pack the script, modules and files so the same test runs anywhere', 'To speed up k6', 'To delete old runs'], 1, 'Same test anywhere.', 'Run it with k6 run test.tar.')
K.quiz('h', 'res.json() throws the body is null. Most likely cause?', ['A bug in k6', 'The request failed, so there is no body', 'Wrong JSON library', 'Too many VUs'], 1, 'Failed request.', 'Check res.status first.')
K.quiz('h', 'At high load you see socket: too many open files. Where is the problem?', ['The server', 'The load generator hit its file descriptor limit', 'The script', 'DNS'], 1, 'Load generator.', 'Raise ulimit.')
K.quiz('x', 'Interview: checks fail only above 200 VUs. How do you tell a script bug from a real server limit?', ['Lower the VUs and ship', 'Prove the script works at 1 VU, then watch error codes and load generator CPU and file limits as load grows, and line up failures with server metrics. Script bugs fail at any load, limits appear at a load level', 'Rewrite the test', 'Use more machines'], 1, 'Separate the layers.', 'Same failure at low load means the script.')

K.calc('e', 'error_code 1404 maps to which HTTP status?', '404', 'Subtract 1000.', ['1404.', '− 1000.', eq('404')], check=404)
K.calc('e', 'Debug logs are 2 lines per request. 1 VU makes 5 requests per iteration for 4 iterations. Lines?', '40', 'Multiply.', ['5 × 4 = 20 requests.', '× 2.', eq('40 lines')], check=40)
K.calc('m', 'Ramp 1m, hold 3m, ramp down 1m, gracefulStop 30s. Total duration in seconds?', '330', 'Add.', ['60 + 180 + 60 = 300.', '+ 30.', eq('330 s')], check=330)
K.calc('m', 'The same debug run at 50 VUs makes how many times more log lines than at 1 VU?', '50', 'Lines grow with VUs.', ['1 VU makes L lines.', '50 VUs make 50 L.', eq('50 times')], check=50)
K.calc('h', '50 million requests with 100 failures. Error rate in percent?', '0.0002', '100 ÷ 50,000,000 × 100.', ['100 ÷ 50,000,000 = 0.000002.', '× 100.', eq('0.0002 percent')], check=0.0002)
K.calc('h', 'A load generator allows 1024 open files. Each VU keeps 3 connections. Max VUs before the limit?', '341', 'Divide and round down.', ['1024 ÷ 3 = 341.3.', 'Round down.', eq('341 VUs')], check=341)

K.must('Routine', 'Run with 1 VU and 1 iteration, read the first error, fix one thing, then grow the load again.')
K.must('See traffic', '--http-debug for headers, --http-debug=full for bodies, --http-debug-redact to hide credential headers.')
K.must('Print', 'console.log res.status, content type and keys. Status 0 means no response, look at network not app.')
K.must('Error codes', '1050 timeout, 1101 DNS, 1211 dial timeout, 1212 refused, 1220 reset, 1310 TLS, 14xx and 15xx HTTP.')
K.must('Helpers', 'k6 inspect --execution-requirements for options and duration. k6 archive -O test.tar to share a test.')

T = K.topic(
    slug='k6-debug', topic='k6-debug', step=(13, 'Automation', 'k6-a13', 'Run k6 by itself in CI pipelines, read exit codes, and debug scripts when they misbehave.', 'Advanced'),
    title='Debugging k6 scripts', short='Debugging', badge='13.2', minutes=40,
    lead='A calm routine for broken scripts: shrink the run, read real traffic with --http-debug, print what the script sees, read error codes, and use k6 inspect and k6 archive.',
    desc='k6 debugging, --http-debug, --http-debug=full, --http-debug-redact, console.log, error codes 1212 1050, connection refused, k6 inspect, k6 archive, --throw',
    summary='Find what went wrong with --http-debug, console.log, error codes, k6 inspect and k6 archive.',
    keywords=['--http-debug', 'debugging', 'error codes', 'k6 inspect', 'k6 archive'],
    recap='<p>Make the run tiny, look at the real requests and responses, print only what you need, and let the error code tell you which layer broke.</p>',
    added='2026-12-04')
