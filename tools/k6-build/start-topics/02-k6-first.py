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
{talk('You do not have to start from an empty page. The command k6 new writes a small, working script for you, the way a recipe card gives you a starting point. By default it creates script.js with the minimal template. There are also a protocol template and a browser template. The minimal template points at quickpizza.grafana.com, a demo pizza shop that Grafana runs for learners. In this subject we change that address to our own Bytes Cafe.')}
{term('Terminal', 'k6 new', 'New script created: script.js (minimal template).')}
{term('Other ways to call it', '''k6 new menu-test.js            # choose the file name
k6 new --template protocol      # the protocol template
k6 new --template browser       # a browser test
k6 new -f script.js             # overwrite an existing file''')}
<p>This is exactly what k6 v2.4.0 wrote into script.js:</p>
<pre class="cc-src se-hl" data-hl="js">{_h.escape(NEW)}</pre>
{table(['Part', 'What it means'], [
    ['<code>import http from &#39;k6/http&#39;</code>', 'Bring in the HTTP module, the part of k6 that sends web requests'],
    ['<code>export const options</code>', 'Settings for the test: 10 VUs for 30 seconds'],
    ['<code>export default function</code>', 'The journey each VU repeats again and again'],
    ['<code>check(res, ...)</code>', 'A yes or no question about the response, counted in the summary'],
    ['<code>sleep(1)</code>', 'Wait one second, like a real person reading the page']])}
''', kw=['k6 new', 'templates', 'minimal template', 'protocol template', 'browser template', 'quickpizza'])

K.lesson('run', 'Your first load test against Bytes Cafe', f'''
{talk('Here is the same idea pointed at the menu of Bytes Cafe. Five pretend customers open the menu, check that it loaded, wait one second, and do it again, for ten seconds. Press Explain line by line to walk through it, then read what k6 printed below the script. This is a real run.')}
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
{steps('What the top of the output says', [
    '<b>execution: local</b>: the test runs on this computer, not in Grafana Cloud.',
    '<b>script: script.js</b> and <b>output: -</b>: which file ran, and that results go nowhere else but the screen.',
    '<b>scenarios: 1 scenario, 5 max VUs, 40s max duration (incl. graceful stop)</b>: the plan. 10 seconds of test plus up to 30 seconds to let running iterations finish.',
    '<b>default: 5 looping VUs for 10s (gracefulStop: 30s)</b>: vus with duration quietly becomes the constant-vus executor, called default.'])}
''', kw=['first load test', 'k6 run', 'vus', 'duration', 'check', 'sleep', 'execution local', 'gracefulStop'])

K.lesson('live', 'Watching the test while it runs', f'''
{talk('While the test runs, k6 prints a progress line every second, like the timer and progress bar on a washing machine. It tells you how long the test has run, how many VUs are busy, how many iterations are done and how much of the plan is complete. The pages here hide those lines to keep the output short, but you will see them in your terminal.')}
{term('What you see in the terminal during the run (real lines)', '''running (06.0s), 5/5 VUs, 25 complete and 0 interrupted iterations
default   [  60% ] 5 VUs  06.0s/10s''')}
{table(['Piece', 'Meaning'], [
    ['<code>running (06.0s)</code>', 'Six seconds since the test started'],
    ['<code>5/5 VUs</code>', 'Five VUs busy out of five created'],
    ['<code>25 complete</code>', 'Iterations finished so far, about 5 VUs × 5 seconds ÷ 1 second each'],
    ['<code>0 interrupted</code>', 'Iterations cut off at the end because time ran out'],
    ['<code>[ 60% ]</code>', 'How much of the planned time is done']])}
{note('Press Ctrl+C once to stop a test early. k6 still prints the summary for what has run so far. Add -q (quiet) to hide the progress lines, which keeps CI logs short.', 'tip')}
''', kw=['progress bar', 'running', 'interrupted iterations', 'Ctrl+C', 'quiet mode'])

K.lesson('report', 'Reading the end of test summary', f'''
{talk('When the test ends, k6 prints a summary. Think of it as the report card for the test. It is grouped into checks, HTTP, execution and network. Since k6 2.0 the default is the compact summary. Add --summary-mode=full to see every timing metric. The trace below builds a summary from your own numbers, so you can see where each figure comes from.')}
{viz('k6summary')}
{table(['Line', 'Plain meaning', 'Healthy value'], [
    ['<code>checks_succeeded</code>', 'Percent of check() questions answered yes', 'Close to 100%'],
    ['<code>http_req_duration</code>', 'Time for one request, from sending to the last byte received', 'Low, judged by p(95) and p(99)'],
    ['<code>{{ expected_response:true }}</code>', 'The same, counting only successful responses', 'Close to the line above'],
    ['<code>http_req_failed</code>', 'Percent of requests that failed (status 400 and above, or no answer)', '0.00% or very low'],
    ['<code>http_reqs</code>', 'Total requests and requests per second (throughput)', 'Matches your plan'],
    ['<code>iteration_duration</code>', 'Time for one full run of the default function, sleep included', 'Response times plus sleep'],
    ['<code>iterations</code>', 'How many journeys were completed', 'Matches your plan'],
    ['<code>vus</code>, <code>vus_max</code>', 'Active VUs and VUs created', 'As configured'],
    ['<code>data_received</code>, <code>data_sent</code>', 'Bytes downloaded and uploaded', 'No surprise jumps']])}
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
{note('Look first at http_req_failed and checks, then at p(95) of http_req_duration. An average alone can hide a slow tail, as the Foundations section showed.', 'tip')}
''', kw=['end of test summary', 'summary mode full', 'compact summary', 'http_req_duration', 'http_req_failed', 'http_reqs', 'iteration_duration', 'data_received'])

K.lesson('flags', 'Changing the test from the command line', f'''
{talk('You can change the size of a test without touching the script. Flags typed after k6 run win over the options inside the script. This is handy for a quick try: run the same file with one VU first, then with more.')}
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
''', kw=['k6 run flags', '--vus', '--duration', '--iterations', '--stage', '--once', '--env', '--quiet', 'command line'])

K.lesson('errors', 'When things go wrong: errors and exit codes', f'''
{talk('A mistake inside the default function does not stop the test. k6 prints the error, ends that one iteration, and the VU starts the next one. That is good, because one bad response should not end a long test, but it means a broken script can run for an hour and still finish with exit code 0. That is why checks and thresholds, which come in the Scripting section, matter so much. Mistakes at the top of the script are different. They stop the test before it starts.')}
{k6('first-oops', 'A typo inside the default function: the test keeps going', """
import http from 'k6/http';

export const options = { iterations: 2 };

export default function () {
  const res = http.get('http://localhost:3333/api/menu');
  const dishes = res.json();
  console.log(dishes[0].nmae.toUpperCase());                   ## typo: nmae instead of name
}
""", cut='log', expect='TypeError')}
{table(['Exit code', 'When it happens'], [
    ['<code>0</code>', 'The test finished and every threshold passed (or there were none)'],
    ['<code>99</code>', 'One or more thresholds failed'],
    ['<code>104</code>', 'An option has a wrong value, for example vus: &#39;ten&#39;'],
    ['<code>107</code>', 'The script threw an error outside the default function, for example at the top'],
    ['<code>108</code>', 'The script called exec.test.abort()'],
    ['<code>110</code>', 'The script called exec.test.fail(), the run continues but is marked as failed'],
    ['<code>97</code>', 'A k6 cloud run was stopped for a reason other than thresholds (since k6 2.0)']])}
{note('CI tools such as GitHub Actions and Jenkins treat any exit code other than 0 as a failed step. That one number is how a load test can stop a bad release.', 'tip')}
''', kw=['exit codes', 'exit code 99', 'exit code 107', 'exit code 108', 'script error', 'TypeError', 'CI'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('The first test is small, but the habits you build here stay with you.')}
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
{playground()}
{grow('Run a first test.', 'Read the whole summary.', 'Use the result to pass or fail a build.')}
''', kw=['beginner to expert', 'challenge', 'first test'])

K.lesson('recap', 'Chapter summary', f'''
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
