# Getting started 3.2: write and run the first load test, read the live progress and the end of test summary, the
# k6 run flags and the exit codes. Facts from the Grafana k6 documentation (get-started/running-k6, results-output,
# javascript-api/k6-execution for exit codes 108 and 110) and from k6 v2.4.0 itself: k6 new --help (templates minimal,
# protocol, browser), k6 run --help (flags, --once and --scenario added in v2.3), and exit codes 104, 107 and 108
# observed by running small scripts with k6 v2.4.0 in December 2026.
import html as _h
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, term, challenge, playground

K = Kit()

NEW = """import http from 'k6/http';
import { sleep, check } from 'k6';

export const options = {
  vus: 10,
  duration: '30s',
};

export default function() {
  let res = http.get('https://quickpizza.grafana.com');
  check(res, { "status is 200": (res) => res.status === 200 });
  sleep(1);
}"""

K.lesson('new', 'k6 new: a script in one command', f'''
<h3>The form that is already filled in</h3>
<p>At the town hall there are two ways to apply for something. Either you get a blank sheet of paper and are to write a letter. Then you sit there and do not know how to begin. Or you get a form on which most things have already been filled in, and an example is written in light grey in the fields. You cross out what does not suit you and write your own things over it. This takes three minutes.</p>
<p>An empty file is the blank sheet. k6 has the form. You type <code>k6 new</code>, and a small, complete script is lying in your folder which works at once.</p>
{term('Terminal', 'k6 new', 'New script created: script.js (minimal template).')}
<h3>What else the command can do</h3>
<p>In its simplest form it creates script.js. You can give a different name, and you can choose a different form: one for ordinary requests with a few more parts, one for tests in a real browser. And if there is already a file with this name, k6 refuses. This is kind, because otherwise your work from yesterday would be gone. If you really want to overwrite it, you have to say so with -f.</p>
{term('Other ways to call it', '''k6 new menu-test.js            # choose the file name
k6 new --template protocol      # the protocol template
k6 new --template browser       # a browser test
k6 new -f script.js             # overwrite an existing file''')}
<p>This is exactly what k6 v2.4.0 wrote into script.js.</p>
{'<pre class="cc-src se-hl" data-hl="js">' + _h.escape(NEW) + '</pre>'}
<h3>Read the form like a letter</h3>
<p>Take your time over this page. There are not many lines, and nearly every script that you will ever write has this shape. It has three parts.</p>
<p>At the top the tools are fetched. A carpenter goes to the wall and takes down a saw and a hammer before he starts. The word import does the same. k6 has many tools, and you only take what you need.</p>
<p>In the middle are the options. This is the note for the organiser: how many people are to come and for how long. Here it says ten people for 30 seconds.</p>
<p>At the bottom is the journey. &ldquo;export default function&rdquo; is a strange expression for a simple thing: this is what each visitor does. They open a page, check whether it has arrived, wait for a second. And as soon as they are finished, they begin again.</p>
{table(['Part', 'What it means'], [
    ['<code>import http from &#39;k6/http&#39;</code>', 'Bring in the HTTP module, the part of k6 that sends web requests'],
    ['<code>export const options</code>', 'Settings for the test: 10 VUs for 30 seconds'],
    ['<code>export default function</code>', 'The journey each VU repeats again and again'],
    ['<code>check(res, ...)</code>', 'A yes or no question about the response, counted in the summary'],
    ['<code>sleep(1)</code>', 'Wait one second, like a real person reading the page']])}
<h3>The one thing that you have to change</h3>
<p>In the form there is the address of a pizza shop that Grafana runs for learners. It is a real shop on the internet that was set up for this. Even so, we replace it with our own cafe. It is quicker, it works without the internet, and you share it with nobody. You may also write notes into the script. Everything after two slashes is meant for people, and k6 skips it. Get used to writing one short note for each step. In three months you will be a stranger to your own script, and you will be grateful.</p>
''', kw=['k6 new', 'templates', 'minimal template', 'protocol template', 'browser template', 'quickpizza'])

K.lesson('run', 'Your first load test against Bytes Cafe', f'''
<h3>Five friends in a cafe</h3>
<p>You want to know whether a new cafe near you is any good. You call four friends. All five of you go in, and each looks at the menu, checks whether it is the right one, reads for a second, puts it down and picks it up again. After ten seconds you say, &ldquo;Finished!&rdquo; and everybody comes to you and reports what it was like.</p>
<p>Admittedly nobody would do this in real life. But it is precisely what the following script does, and it is your first real load test.</p>
{k6('first-test', 'My first load test: five customers open the menu', """
import http from 'k6/http';                                    ## the HTTP module
import { check, sleep } from 'k6';                             ## check and sleep come from the main k6 module

export const options = {
  vus: 5,                                                      ## five virtual users at the same time
  duration: '10s',                                             ## keep going for ten seconds
};

export default function () {
  const res = http.get('http://localhost:3333/api/menu');      ## open the menu
  check(res, { 'menu loaded': (r) => r.status === 200 });      ## did it work? counted, never stops the test
  sleep(1);                                                    ## think for one second like a person
}
""", expect='menu loaded')}
<h3>Reading it line by line</h3>
<p>Press the button for the explanation, and go through it while thinking of the friends. vus: 5, that is the five friends. duration: &rsquo;10s&rsquo;, that is your watch. The http.get is reaching for the menu. The answer is put into a small box called res, short for response. In it is everything that came back: the number, the text, the times.</p>
<p>The check asks a question about it. Its first half, &rsquo;menu loaded&rsquo;, is only a name for the report, so that you know afterwards which question it was. You can write what you like here, in any language. The second half is the question: is the status equal to 200? The part with r and the arrow means &ldquo;take the answer, call it r, and tell me whether this is true&rdquo;.</p>
<p>One word about ===. In many programming languages one equals sign means &ldquo;put in&rdquo;, and two or three mean &ldquo;is it equal&rdquo;. If you write only one here by mistake, the check does not ask anything any more. This small typing error has ruined many reports.</p>
{steps('What the top of the output says', [
    '<b>execution: local</b>: the test runs on this computer, not in Grafana Cloud.',
    '<b>script: script.js</b> and <b>output: -</b>: which file ran, and that results go nowhere else but the screen.',
    '<b>scenarios: 1 scenario, 5 max VUs, 40s max duration (incl. graceful stop)</b>: the plan. 10 seconds of test plus up to 30 seconds to let running iterations finish.',
    '<b>default: 5 looping VUs for 10s (gracefulStop: 30s)</b>: vus with duration quietly becomes the constant-vus executor, called default.'])}
<h3>Now to the numbers</h3>
<p>Take a sheet of paper and calculate what has to come out before you read on. Each friend needs about one second per round, since reading takes one second and the menu only 9 milliseconds. In ten seconds each manages ten rounds. Five friends, so 50.</p>
<p>In the result it says http_reqs 50, checks 50 out of 50, iterations 50. All three are the same, since in each round there is one request and one check. The throughput is 4.95 per second. Why not exactly 5? Because a round takes 1.01 seconds and not 1.00. These 9 milliseconds of waiting for the menu add up.</p>
<p>The lines are always the same in every report, so it is worth learning to read them once in peace. If tomorrow it says http_reqs 100 and iterations 50, then you know: there are two requests in each round. If it says checks 80 out of 100, then two out of ten answers were not what you expected. You are already reading a report like somebody who does this for a living.</p>
<h3>Do not celebrate too early</h3>
<p>9 milliseconds are fantastically quick. No real website is so quick. This is because the shop is running on your own computer. The request only goes from one end of the table to the other. In real life there is a cable between them, perhaps an ocean. A request from India to a server in the United States needs about 200 milliseconds just for the way there and back, before anybody has done anything. So never compare numbers from home with those from a real system.</p>
''', kw=['first load test', 'k6 run', 'vus', 'duration', 'check', 'sleep', 'execution local', 'gracefulStop'])

K.lesson('live', 'Watching the test while it runs', f'''
<h3>The window in the washing machine</h3>
<p>Most people know this: you switch on the washing machine and stay standing in front of it for a moment. You look through the round window. It is turning, there is water, no smoke. The display says 58 minutes. Good. Only then do you go away.</p>
<p>With a long load test you do the same. k6 prints a few lines while it is working, and they change every second. They are the window and the display.</p>
{term('What you see in the terminal during the run (real lines)', '''running (06.0s), 5/5 VUs, 25 complete and 0 interrupted iterations
default   [  60% ] 5 VUs  06.0s/10s''')}
<h3>What each number tells you</h3>
{table(['Piece', 'Meaning'], [
    ['<code>running (06.0s)</code>', 'Six seconds since the test started'],
    ['<code>5/5 VUs</code>', 'Five VUs busy out of five created'],
    ['<code>25 complete</code>', 'Iterations finished so far, about 5 VUs × 5 seconds ÷ 1 second each'],
    ['<code>0 interrupted</code>', 'Iterations cut off at the end because time ran out'],
    ['<code>[ 60% ]</code>', 'How much of the planned time is done']])}
<p>Let us calculate one of them, since many stumble over it. Six seconds have passed, five friends, one round per second. Should it not be 30? It says 25. The reason is that the sixth round of each friend has begun, but it is not finished. k6 only counts what has been completed. It is like in a restaurant: a guest who is still eating is not yet on the list of paid bills.</p>
<p>&ldquo;Interrupted&rdquo; becomes interesting at the end. When the time is up, k6 is polite. It lets everybody finish their round, for up to 30 seconds. Only then does it break off. If there is a number there at the end that is not 0, some visitors had to be thrown out in the middle of eating. Then a round takes longer than you thought, and you should find out why.</p>
<h3>When you should intervene</h3>
<p>What should you look for in the first minute? Whether rounds are being completed at all. If after 30 seconds it still says &ldquo;0 complete&rdquo;, something is wrong. Perhaps the address is wrong, and everybody is waiting for an answer that never comes. Then break off with Ctrl+C. k6 does not simply disappear. It stops and prints the report for the time up to then. If you press it twice, it stops at once and without a report.</p>
<p>A test that you break off after one minute because it makes no sense has not failed. It has saved you 59 minutes.</p>
{note('Press Ctrl+C once to stop a test early. k6 still prints the summary for what has run so far. Add -q (quiet) to hide the progress lines, which keeps CI logs short.', 'tip')}
''', kw=['progress bar', 'running', 'interrupted iterations', 'Ctrl+C', 'quiet mode'])

K.lesson('report', 'Reading the end of test summary', f'''
<h3>The school report</h3>
<p>At the end of the year there is a report. Mathematics good, sport very good, drawing satisfactory, absent for three days. Nobody reads it from the top to the bottom like a novel. One looks at first for what is worrying. Is there anything red? Then one looks at what matters most.</p>
<p>The summary of k6 is such a report. It has four groups: the checks, HTTP, the execution and the network. And there is a good order in which to read it, which is not the order in which it is printed.</p>
<h3>In which order you should read</h3>
<p>First: http_req_failed. How many requests failed? If a lot failed, you can stop reading. All the other numbers are worthless then. An error page is often sent very quickly, since the server does not have to do anything for it. A test with 50 per cent errors can therefore have a wonderful response time. It is like a restaurant in which half of the guests are sent away at the door. The rest are served quickly.</p>
<p>Second: the checks. Did the right content arrive? Third: the number of requests per second. Did you put on as much load as you wanted at all? If you had planned 100 and it was 40, then the test says nothing about 100. And only fourth: the response time, first the median, then p(95).</p>
{viz('k6summary')}
<h3>Build a report yourself</h3>
<p>In the animation you set how many users there are, for how long, how quickly the server answers and how long each one pauses. It then builds the report line by line and says where each number comes from. Look at the sixth step above all. 5 users times 10 seconds divided by 1.01 seconds gives about 49. This is Little&rsquo;s law, and with it you can calculate the most important line of every report in advance.</p>
<p>Try this: leave everything as it is, and set the pause to 0. The number of rounds shoots up from about 49 to about 5,000. Then set the pause back to 1 second and let the server need 1,000 milliseconds. Now a round takes 2 seconds and only half as many come. You see that the number of requests depends on three things at the same time, and it is no use complaining about one of them if you do not look at the others.</p>
{table(['Line', 'Plain meaning', 'Healthy value'], [
    ['<code>checks_succeeded</code>', 'Percent of check() questions answered yes', 'Close to 100%'],
    ['<code>http_req_duration</code>', 'Time for one request, from sending to the last byte received', 'Low, judged by p(95) and p(99)'],
    ['<code>{ expected_response:true }</code>', 'The same, counting only successful responses', 'Close to the line above'],
    ['<code>http_req_failed</code>', 'Percent of requests that failed (status 400 and above, or no answer)', '0.00% or very low'],
    ['<code>http_reqs</code>', 'Total requests and requests per second (throughput)', 'Matches your plan'],
    ['<code>iteration_duration</code>', 'Time for one full run of the default function, sleep included', 'Response times plus sleep'],
    ['<code>iterations</code>', 'How many journeys were completed', 'Matches your plan'],
    ['<code>vus</code>, <code>vus_max</code>', 'Active VUs and VUs created', 'As configured'],
    ['<code>data_received</code>, <code>data_sent</code>', 'Bytes downloaded and uploaded', 'No surprise jumps']])}
<h3>The long form of the report</h3>
<p>Normally k6 prints the short version. If you want to know more, add --summary-mode=full. This is like the difference between &ldquo;He was ill&rdquo; and the letter from the hospital.</p>
{k6('first-full', 'The same test with the full summary', """
import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = { vus: 3, duration: '5s' };

export default function () {
  const res = http.get('http://localhost:3333/api/menu');
  check(res, { 'menu loaded': (r) => r.status === 200 });     ## the same check as before
  sleep(1);
}
""", args='--summary-mode=full', cut='summary', expect='http_req_waiting')}
<p>In the long form the response time is taken apart. http_req_sending is how long it took to send the question off: 0.026 milliseconds. http_req_waiting is how long we waited until the first character came back: 10.03. http_req_receiving is how long the content took to arrive: 0.07. Add them up: 10.12. This is http_req_duration, exactly.</p>
<p>So 99 per cent of the time the server was thinking. This is the most valuable piece of information in the long report. If waiting is large, the server is slow. If receiving is large, the answer is too big or the line is too thin. These are two entirely different repairs, and without the long form you would be guessing.</p>
<p>Then there are http_req_connecting and http_req_blocked. Here the median is 0, and the maximum is about 2 milliseconds. The reason is simple. Each user has to open the line only once, on the first request, and then keeps it open. As when you are on the telephone: you only dial once and then talk for a long time. With 15 requests and 3 users that is 3 times dialling and 12 times nothing.</p>
{note('Look first at http_req_failed and checks, then at p(95) of http_req_duration. An average alone can hide a slow tail, as the Foundations section showed.', 'tip')}
''', kw=['end of test summary', 'summary mode full', 'compact summary', 'http_req_duration', 'http_req_failed', 'http_reqs', 'iteration_duration', 'data_received'])

K.lesson('flags', 'Changing the test from the command line', f'''
<h3>The note on the recipe</h3>
<p>You have a recipe for a cake for 12 people. Today only four are coming. Do you write the recipe out again? No. You stick a small yellow note on it, &ldquo;Today a third.&rdquo; The recipe stays as it is, and tomorrow the note comes off again.</p>
<p>Flags are these yellow notes. In the script it says how many users come. When you start it, you can put something behind it which is only valid for this one time.</p>
{table(['Flag', 'Short', 'Example', 'What it does'], [
    ['<code>--vus</code>', '<code>-u</code>', '<code>-u 20</code>', 'Number of VUs'],
    ['<code>--duration</code>', '<code>-d</code>', '<code>-d 1m</code>', 'How long the test runs'],
    ['<code>--iterations</code>', '<code>-i</code>', '<code>-i 100</code>', 'Total iterations shared by all VUs'],
    ['<code>--stage</code>', '<code>-s</code>', '<code>-s 30s:10 -s 1m:10</code>', 'Add a ramping stage, duration:target'],
    ['<code>--once</code>', '', '<code>--once</code>', 'One VU, one iteration (new in v2.3), great for a quick check'],
    ['<code>--env</code>', '<code>-e</code>', '<code>-e BASE=http://localhost:3333</code>', 'A variable the script reads from __ENV'],
    ['<code>--quiet</code>', '<code>-q</code>', '<code>-q</code>', 'Hide the progress lines'],
    ['<code>--summary-mode</code>', '', '<code>--summary-mode=full</code>', 'compact (default), full or disabled'],
    ['<code>--out</code>', '<code>-o</code>', '<code>-o json=results.json</code>', 'Also send results somewhere'],
    ['<code>--http-debug</code>', '', '<code>--http-debug=full</code>', 'Print every request and response'],
    ['<code>--verbose</code>', '<code>-v</code>', '<code>-v</code>', 'More detailed k6 logs']])}
<h3>Who is right if they contradict each other</h3>
<p>If the script says five and the note says two, the note wins. This is sensible, since you wrote the note last and it is closest to your intention. The next script proves it.</p>
{k6('first-flags', 'The script says 5 VUs for 10 s, the flags say 2 VUs for 4 iterations', """
import http from 'k6/http';
import { sleep } from 'k6';

export const options = { vus: 5, duration: '10s' };            ## what the script asks for

export default function () {
  http.get('http://localhost:3333/api/menu');
  console.log(`VU ${__VU} finished iteration ${__ITER}`);      ## which VU did which iteration
  sleep(0.5);
}
""", args='--vus 2 --iterations 4', cut='log', expect='VU 2')}
<p>In the script it says 5 users for 10 seconds. The start says --vus 2 --iterations 4. In the output there are four lines, and only the numbers 1 and 2 appear on the shirts. So the note has won, and even in a thorough way: the 10 seconds are not mentioned any more at all, since &ldquo;four rounds&rdquo; is a different kind of plan from &ldquo;ten seconds&rdquo;.</p>
<h3>Three that you will use every day</h3>
<p>Out of the long table three are enough for the beginning.</p>
<p>--once lets one single visitor walk through once. Get used to doing this after each change to the script, before you do anything else. It takes a second and finds every typing error. Before version 2.3 one wrote -u 1 -i 1 for this, and you will still see it often.</p>
<p>-e lets you pass something in, for example the address. Then the same script can run against your own computer today and against the test server tomorrow, without a line being changed. And --http-debug=full prints everything that goes back and forth. This is the lamp for the cellar. You do not need it on normal days. If an answer is not what you expect, it is the first thing that you switch on. But only with --once. With 500 users you would be buried in text.</p>
<h3>When a note becomes a trap</h3>
<p>Yellow notes fall off. If an important test only makes sense with &ldquo;-u 300 -d 20m&rdquo;, then this does not belong on a note in somebody&rsquo;s head but in the script. Otherwise your colleague starts it next month without the note, gets five users, and says, &ldquo;Everything is fine.&rdquo; So use flags for trying things out. What is to hold for ever is written into the recipe.</p>
''', kw=['k6 run flags', '--vus', '--duration', '--iterations', '--stage', '--once', '--env', '--quiet', 'command line'])

K.lesson('errors', 'When things go wrong: errors and exit codes', f'''
<h3>The singer who forgets a line</h3>
<p>A choir is singing. In the second verse somebody in the third row forgets the words. Does the conductor stop? No. The singer hums for a line and joins in again at the next one. The concert goes on. This is good, since otherwise there would never be a complete concert.</p>
<p>But if the conductor has brought the wrong music, it is different. Then nobody begins at all.</p>
<p>k6 knows both kinds of mistakes too, and it treats them in exactly this way. If something goes wrong within a round, in the default function, k6 writes an error message, ends this one round, and the visitor begins the next. If something goes wrong at the very top of the script, before the start, then nothing begins.</p>
{k6('first-oops', 'A typo inside the default function: the test keeps going', """
import http from 'k6/http';

export const options = { iterations: 2 };

export default function () {
  const res = http.get('http://localhost:3333/api/menu');
  const dishes = res.json();
  console.log(dishes[0].nmae.toUpperCase());                   ## typo: nmae instead of name
}
""", cut='log', expect='TypeError')}
<h3>Reading an error message without fear</h3>
<p>In the script there is a typing error, &ldquo;nmae&rdquo; instead of &ldquo;name&rdquo;. Look at the message, for it is friendlier than it looks. &ldquo;TypeError&rdquo; means that something was of the wrong kind. &ldquo;Cannot read property &rsquo;toUpperCase&rsquo; of undefined or null&rdquo; means that you wanted to turn something into capital letters which does not exist. And then the most important part: script.js:8:25. That is the file, line 8, character 25. So do not look for the mistake in the whole script. It tells you where it is.</p>
<p>Read every error message in this order: where, then what, and the rest perhaps never.</p>
<p>The message comes twice since there were two rounds. With 500 users in 10 minutes it would come perhaps a hundred thousand times. This is one more reason to walk through with --once first.</p>
<h3>The dangerous silence</h3>
<p>And now something that has embarrassed many people. This test, in which each round failed, ends with the exit code 0. Every program leaves a number behind when it ends, and 0 means, &ldquo;Everything all right.&rdquo; A machine that starts your test every night only looks at this number. It would show a green tick every morning for a test that has not tested anything for weeks.</p>
<p>Why does k6 do this? Because it does not know what you consider bad. Perhaps you wanted to see how the system behaves with errors. You have to tell it, &ldquo;If more than 1 per cent goes wrong, this is a failure.&rdquo; This is what thresholds are for. They turn the 0 into a 99.</p>
{table(['Exit code', 'When it happens'], [
    ['<code>0</code>', 'The test finished and every threshold passed (or there were none)'],
    ['<code>99</code>', 'One or more thresholds failed'],
    ['<code>104</code>', 'An option has a wrong value, for example vus: &#39;ten&#39;'],
    ['<code>107</code>', 'The script threw an error outside the default function, for example at the top'],
    ['<code>108</code>', 'The script called exec.test.abort()'],
    ['<code>110</code>', 'The script called exec.test.fail(), the run continues but is marked as failed'],
    ['<code>97</code>', 'A k6 cloud run was stopped for a reason other than thresholds (since k6 2.0)']])}
<h3>The numbers as a language between machines</h3>
<p>You do not have to know this table by heart. But remember three. 0 means passed. 99 means that a goal was not reached: the test did its work, and the system was not good enough. 107 means that the script itself is broken. The difference between 99 and 107 decides whom you have to wake up: with 99 the person who builds the system, with 107 the person who wrote the test, and that is probably you.</p>
{note('CI tools such as GitHub Actions and Jenkins treat any exit code other than 0 as a failed step. That one number is how a load test can stop a bad release.', 'tip')}
''', kw=['exit codes', 'exit code 99', 'exit code 107', 'exit code 108', 'script error', 'TypeError', 'CI'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Create a script with k6 new, run it with k6 run and find the p(95) in the summary.</p>',
    '<p>Change size with flags, read every summary line, use --summary-mode=full, know what exit code 99 means.</p>',
    '<p>Start every new script with --once, then a smoke test, and add checks so broken iterations show up.</p>',
    '<p>Wire exit codes into CI gates, export the summary as JSON and send results to Grafana for history.</p>')}
{challenge('first-small', 'Your own first test', 'Write a test where 3 VUs open http://localhost:3333/api/menu/2 for 5 seconds, check that the status is 200, and sleep 1 second between iterations.', """
import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = {
  // set VUs and duration here
};

export default function () {
  // open dish 2, check it, then sleep
}
""", [('3 VUs', 'r.vusMax === 3'), ('About 5 seconds long', 'r.end >= 4.5 && r.end <= 6'), ('Requests went to /api/menu/2', "src.includes('/api/menu/2')"), ('Every check passed', 'r.checks.length > 0 && r.checks.every(c => c.fail === 0)')], """
export const options = { vus: 3, duration: '5s' };

export default function () {
  const res = http.get('http://localhost:3333/api/menu/2');
  check(res, { 'status is 200': (r) => r.status === 200 });
  sleep(1);
}""")}
<h3>A hint for the exercise</h3>
<p>The task names four things: three users, five seconds, a check and a pause. Put them in one after another and run the script after each one. Whoever changes three things at once and gets a red result does not know which of the three it was. This patience is the actual exercise. Everything you need is in the script of the lesson on the first load test.</p>
{playground()}
{grow('Run a first test.', 'Read the whole summary.', 'Use the result to pass or fail a build.')}
<h3>A wrong belief</h3>
<p>&ldquo;The test ended without an error, so the system is good.&rdquo; The only thing you know is that k6 reached the end. You saw it in the last lesson: a script in which every round failed also ends calmly. A test only means something if there is a question in it to which the answer could have been no. So before you believe a green result, ask, &ldquo;What would have had to happen for this to be red?&rdquo; If you cannot think of anything, it was not a test. It was a walk.</p>
''', kw=['beginner to expert', 'challenge', 'first test'])

K.lesson('recap', 'Chapter summary', f'''
<p>Write your own first test now, without copying. Make a form with k6 new, replace the address with /api/menu/5 in your cafe, and add a second question to the check: whether the answer contains the word &ldquo;price&rdquo;. Run it with --once. Then with five users for ten seconds. Calculate beforehand how many requests there will be, and write the number on a sheet of paper.</p>
<p>Then build in a mistake on purpose, for example a misspelled address such as /api/menuu. Before you start, say which lines in the report will change and which will not. The response time will hardly become worse. The failed requests will jump to 100 per cent. If you predicted this, you can read a report.</p>
{recap([
    '<b>k6 new</b> writes script.js from the minimal, protocol or browser template.',
    '<b>k6 run script.js</b> runs it. vus and duration become the constant-vus executor called default.',
    '<b>Summary</b>: checks, http_req_duration (read p(95)), http_req_failed, http_reqs, iteration_duration, iterations, vus, data.',
    '<b>Flags</b> such as -u, -d, -i, -s, --once and -e change a run without editing the script.',
    '<b>Exit codes</b>: 0 pass, 99 thresholds failed, 104 bad option, 107 script error, 108 aborted, 110 failed by the script.'],
    'Getting started 3.3: the test lifecycle, init, setup, VU code and teardown.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which command creates a starter script?', ['k6 init', 'k6 new', 'k6 start', 'k6 create'], 1, 'New file.', 'It writes script.js by default.')
K.quiz('e', 'What does sleep(1) do in a k6 script?', ['Stops the test', 'Waits one second, like a person thinking', 'Sleeps the server', 'Slows k6 down by half'], 1, 'Think time.', 'Without it, VUs fire requests back to back.')
K.quiz('e', 'Which summary line shows the share of failed requests?', ['http_reqs', 'http_req_failed', 'vus_max', 'data_sent'], 1, 'Failed.', 'Status 400 and above or no answer counts as failed.')
K.quiz('m', 'vus: 5 with duration: &#39;10s&#39; runs which executor?', ['shared-iterations', 'constant-vus', 'ramping-vus', 'constant-arrival-rate'], 1, 'Constant number of VUs.', 'Shown as default: 5 looping VUs for 10s.')
K.quiz('m', 'The script has vus: 5, you run k6 run --vus 2 script.js. How many VUs?', ['5', '2', '7', '10'], 1, 'Flags win.', 'Command line flags have the highest priority.')
K.quiz('m', 'What does the summary mode full add?', ['Colours', 'Every timing metric, such as http_req_waiting and http_req_blocked', 'A web page', 'Nothing'], 1, 'More detail.', 'Compact is the default since 2.0.')
K.quiz('m', 'A TypeError happens inside the default function. What does k6 do?', ['Stops with exit code 107', 'Logs the error, ends that iteration and keeps testing', 'Retries the request', 'Ignores it silently'], 1, 'One bad iteration.', 'Checks and thresholds are needed to catch it.')
K.quiz('h', 'Which exit code means thresholds failed?', ['1', '99', '107', '108'], 1, 'Two nines.', 'CI marks the step as failed.')
K.quiz('h', 'What does --once do (k6 v2.3 and newer)?', ['Runs only one scenario', 'Runs one VU for one iteration', 'Runs without summary', 'Runs once a day'], 1, 'Quick check.', 'Handy before a bigger run.')
K.quiz('h', 'gracefulStop: 30s in the header means', ['The test lasts 30 s', 'Running iterations get up to 30 s to finish after the planned time', 'k6 waits 30 s before starting', 'VUs sleep 30 s'], 1, 'Polite ending.', 'Iterations still running after that are interrupted.')
K.quiz('x', 'Interview: a load test finished with exit code 0, but half the responses were errors. How can that happen and how do you prevent it?', ['k6 is broken', 'There were no thresholds, so nothing failed the run. Add thresholds such as http_req_failed rate&lt;0.01 and checks.', 'Exit code 0 always means success', 'Use --verbose'], 1, 'Nothing told k6 what failure means.', 'Thresholds turn numbers into pass or fail.')

K.calc('e', '5 VUs each run iterations of about 1 second for 10 seconds. About how many iterations?', '50', 'VUs × seconds ÷ iteration time.', ['5 VUs.', '10 s ÷ 1 s = 10 each.', eq('5 × 10 = 50')], check=50)
K.calc('e', '50 requests in 10 seconds. What is the throughput in requests per second?', '5', 'Divide.', ['50 requests.', '10 seconds.', eq('50 ÷ 10 = 5 req/s')], check=5)
K.calc('m', 'An iteration takes 10 ms for the request plus sleep(1). What is iteration_duration in seconds?', '1.01', 'Add.', ['10 ms = 0.01 s.', 'Plus 1 s.', eq('1.01 s')], check=1.01)
K.calc('m', 'In 400 requests, 6 failed. What percentage does http_req_failed show?', '1.5', 'Fail ÷ all × 100.', ['6 ÷ 400 = 0.015.', '× 100.', eq('1.5%')], check=1.5)
K.calc('h', 'A test runs 3 VUs for 20 s. Each iteration is 250 ms of requests and sleep(0.75). How many iterations?', '60', 'Iteration time first.', ['0.25 + 0.75 = 1 s.', 'Each VU: 20 iterations.', eq('3 × 20 = 60')], check=60)
K.calc('h', 'With --iterations 4 and --vus 2, how many iterations does each VU run on average?', '2', 'Shared iterations.', ['4 total.', '2 VUs share them.', eq('4 ÷ 2 = 2')], check=2)

K.must('First script', 'k6 new creates script.js. Edit the URL, then k6 run script.js.')
K.must('Read the summary', 'Look at http_req_failed and checks first, then p(95) of http_req_duration, then http_reqs per second.')
K.must('Flags win', 'Command line flags override options in the script, for example k6 run -u 2 -i 4 script.js.')
K.must('Errors', 'An error inside the default function only ends that iteration. Checks and thresholds make failures visible.')
K.must('Exit codes', '0 pass, 99 thresholds failed, 104 bad option, 107 script error, 108 aborted, 110 failed by script, 97 cloud abort.')

T = K.topic(
    slug='k6-first', topic='k6-first', step=(3, 'Install and first run', 'k6-s3', 'Install k6, run your first test and learn the test lifecycle.', 'Beginner'),
    title='Your first test and reading the summary', short='First test and summary', badge='3.2', minutes=45,
    lead='Create a script with k6 new, run a real load test against Bytes Cafe, follow the live progress, read every line of the end of test summary, change runs with flags and understand the exit codes.',
    desc='k6 new, first load test, k6 run, end of test summary, summary mode full, http_req_duration, http_req_failed, k6 flags, --once, exit codes 99 107 108',
    summary='The first real load test, how to read its summary, run flags and exit codes.',
    keywords=['k6 new', 'k6 run', 'end of test summary', 'exit codes', 'flags'],
    recap='<p>k6 new gives you a script, k6 run runs it, and the summary tells you how fast and how reliable the system was. Exit codes let tools act on the result.</p>',
    added='2026-12-03')
