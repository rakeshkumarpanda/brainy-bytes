# Scripting 5.1: checks and assertions. Facts from the Grafana k6 documentation (using-k6/checks: checks do not stop
# the test, the checks metric is a Rate, check returns a boolean and takes tags, use thresholds on checks to fail a
# run; using-k6/assertions and javascript-api/jslib/testing: expect() from k6-testing 0.6.1 on jslib.k6.io, failed
# assertions stop the iteration by default, expect.soft marks the test failed and k6 exits with code 110), checked
# December 2026. The check runs are real k6 v2.4.0 runs against Bytes Cafe.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, conf, challenge

K = Kit()

K.lesson('what', 'What a check is', f'''
<h3>The parcel at the door</h3>
<p>The bell rings, and a courier gives you a parcel. What do you do? You have a quick look. Is my name on it? Is the corner dented? Is it as heavy as it ought to be? This takes three seconds. Perhaps the corner is dented. You then say, &ldquo;The corner is dented,&rdquo; the courier types something into his device, and drives on to the next house. He does not turn round and drive back to the warehouse. He still has 80 parcels to deliver.</p>
<p>In the evening the boss looks at the list. 80 parcels, 4 dented corners. That is 5 per cent. Yesterday it was 1. Now he asks himself what has happened.</p>
<p>Look at how two things are separated here. At the door something is only noted. Whether it is bad is decided in the evening, by somebody who sees the whole. If every driver stopped the whole company because of one dented corner, no parcel would ever arrive.</p>
<h3>The same at the door of your test</h3>
<p>A check in k6 is this quick look. An answer comes back from the server, and you ask a question that can only be answered with yes or no. Is the status 200? Is there a dish with the name Paneer Wrap in it? k6 notes a tick or a cross and goes on. Nothing is stopped. At the end there is the list: how many ticks, how many crosses, how many per cent.</p>
<p>Beginners who know other testing tools stumble here. There the first mistake ends the test. This makes sense if you want to know whether a program is right. But a load test asks something else. It asks, &ldquo;Out of 10,000 answers, how many were wrong?&rdquo; For this you have to let all 10,000 come. If you break off at the first wrong one, you know that there is at least one. You do not know whether there is one or whether there are nine thousand.</p>
{wwh('check(value, { name: function }) runs each function on the value and records true or false under that name.',
     'Fast is not enough. A server that answers quickly with an error page looks great on response time alone. Checks prove the answers are also correct.',
     'Import check from k6, pass the response and an object of named questions. Every answer adds a sample to the built in checks metric, a Rate.')}
<h3>Counting along in the animation</h3>
{viz('k6check')}
<p>40 answers come in, one after the other. Two of them are bad. Watch what happens at the first cross: nothing. The next one comes as if nothing had been the matter. At the end the calculation is made: 38 ÷ 40 = 95 per cent.</p>
<p>And now comes the second half of the animation, and this is the actual point. Is 95 per cent good? That depends on what you had agreed. The rule says, &ldquo;more than 99&rdquo;. 95 is less, so the test has not been passed. With the second suggestion you lower the rule to 90, and the very same 38 ticks are suddenly good enough. The answers of the server have not changed. Only your demand has.</p>
<p>So keep the two apart in your head. The check asks, &ldquo;What was this one answer like?&rdquo; The threshold asks, &ldquo;Are we satisfied with all of them together?&rdquo; The first is the courier at the door, the second is the boss in the evening. This chapter is about the courier, the next one about the boss.</p>
<h3>What questions are worth asking</h3>
<p>You can ask about everything that is in the answer: the number, the content, the headers, the time. Choose questions to which the answer could really be no. &ldquo;Is there an answer?&rdquo; is a weak one. &ldquo;Does the answer contain the dish that I asked for?&rdquo; is a strong one. Think about how the server could deceive you. It could send an empty list. It could send an error page with a friendly face. It could send the basket of somebody else. For each of these cases there is a question that would expose it.</p>
''', kw=['check', 'checks', 'validation', 'k6 check function', 'checks rate', 'functional correctness under load'])

K.lesson('many', 'Several questions about one response', f'''
<h3>The check of a rented car</h3>
<p>When you rent a car, a man walks round it with you, with a list in his hand. Scratches on the left? Scratches on the right? Tank full? Spare wheel there? He does not stop after the first item. If the tank is only half full, he still looks for the spare wheel. In the end there is a sheet of paper with ten ticks or crosses, and everybody sees at one glance what is wrong and what is right.</p>
<p>With an answer from a server there are several questions as well. You do not have to write a separate check for each. One check with a list is enough.</p>
{k6('chk-many', 'Four checks on every menu response', """
import http from 'k6/http';
import { check } from 'k6';

export const options = { vus: 2, duration: '3s' };

export default function () {
  const res = http.get('http://localhost:3333/api/menu');
  check(res, {
    'status is 200': (r) => r.status === 200,                              ## the most common check
    'is JSON': (r) => r.headers['Content-Type'] === 'application/json',      ## the right kind of answer
    'six dishes': (r) => r.json().length === 6,                            ## the content is complete
    'under 200 ms': (r) => r.timings.duration < 200,                       ## a time check per response
  });
}
""", cut='summary', expect='six dishes')}
<h3>Four questions about one menu</h3>
<p>Read the four names in the script: status is 200, is JSON, six dishes, under 200 ms. These are short sentences, and they are written so that somebody who has never seen the script understands the report. Compare this with names such as &ldquo;check1&rdquo; or &ldquo;test menu&rdquo;. At two o&rsquo;clock in the morning, when something is wrong, you will be grateful for every clear name.</p>
<p>Each of the four catches something different. The first notices when the server reports an error. The second notices when an ordinary web page comes instead of data, for example, &ldquo;We are doing maintenance.&rdquo; This sometimes has the status 200! The third notices when something is missing. Imagine that the database is overloaded and only delivers half. The status is 200, the form is right, and three dishes are missing. Only the third question sees this. The fourth looks at the time for this one answer.</p>
<p>In the output there are 2,736 questions. How does this number come about? 684 answers came, each was asked four questions, 684 × 4 = 2,736. If you see in some report that checks is much larger than http_reqs, this is the reason.</p>
<h3>Should the time be a check</h3>
<p>The fourth question deserves a second thought. &ldquo;Under 200 ms&rdquo; is asked here of each individual answer. In the end you know what share was under 200. This can be useful. But usually one leaves the time to the thresholds, since they can say something better: &ldquo;95 out of 100 have to be under 200.&rdquo; If you put it into a check with a strict rule, a single slow answer makes the whole list look bad, and your eye is drawn to it, although everything was right as far as the content is concerned.</p>
<p>A good habit is this. Questions about right or wrong go into checks. Questions about fast or slow go into thresholds.</p>
<h3>A word about what questions cost</h3>
<p>Each question costs a little of your own computer. To count the dishes, k6 has to unpack the whole answer from text into a list. With six dishes this is nothing. With an answer of 2 megabytes and 500 requests per second your own computer is suddenly busier than the server. Then ask fewer questions, or ask cheap ones. A search for one word in the text costs much less than unpacking it completely.</p>
{note('A check on timings.duration judges one response at a time. To judge the whole test, such as 95 percent under 200 ms, use a threshold on http_req_duration instead. The next chapter does exactly that.', 'tip')}
''', kw=['multiple checks', 'check names', 'status is 200', 'content type check', 'body check', 'json length'])

K.lesson('flaky', 'Failed checks do not fail the test', f'''
<h3>The smoke alarm without a bell</h3>
<p>A family has a smoke alarm. It works perfectly. If there is smoke, a small red light goes on. There is no sound. One night there is smoke, the light goes on, everybody is asleep. In the morning the father says, &ldquo;But we do have a smoke alarm!&rdquo;</p>
<p>It did its job. It noticed the smoke. But nobody had connected it to anything that wakes people up.</p>
<p>A failed check is this red light. It is there, in the report, if you look. If nobody looks, nothing happens. The next test shows this with an address in the cafe that is deliberately unreliable: each tenth call fails.</p>
{k6('chk-flaky', 'One call in ten fails, and the run still exits 0', """
import http from 'k6/http';
import { check } from 'k6';

export const options = { vus: 1, iterations: 30 };

export default function () {
  const res = http.get('http://localhost:3333/api/flaky');
  check(res, { 'status is 200': (r) => r.status === 200 });   ## fails for every tenth call
}
""", cut='summary', expect='✗ status is 200')}
<h3>Every tenth guest goes away hungry</h3>
<p>Read the result slowly. The line begins with a cross, and below it is written 90%, 27 ticks and 3 crosses. So 3 out of 30 visitors got an error. In a shop with 10,000 orders a day that would be 1,000 angry people. Every day.</p>
<p>And yet the test ends with the exit code 0. For a machine this means, &ldquo;All good.&rdquo; If this test runs every night on a server, a green tick appears each morning. For weeks. And one day a customer says, &ldquo;It has not worked properly for a month,&rdquo; and somebody answers, &ldquo;That cannot be, our tests are green.&rdquo;</p>
<p>This has really happened in many companies, and it was not carelessness. The people had written checks. They believed that a check was an alarm. It is only the light.</p>
{steps('How to make failures count', [
    'Add a threshold on the checks metric, for example <code>checks: [&#39;rate&gt;0.99&#39;]</code>, so k6 exits with 99 when too many checks fail.',
    'Or add a threshold on <code>http_req_failed</code>, which counts HTTP errors without any check.',
    'For one check that must never fail, tag it and put a threshold on that tag only, shown in the next chapter.'])}
<h3>Connecting the bell</h3>
{k6('chk-gate', 'The same test with a threshold on checks', """
import http from 'k6/http';
import { check } from 'k6';

export const options = {
  vus: 1,
  iterations: 30,
  thresholds: { checks: ['rate>0.99'] },                      ## at least 99 percent of checks must pass
};

export default function () {
  const res = http.get('http://localhost:3333/api/flaky');
  check(res, { 'status is 200': (r) => r.status === 200 });
}
""", fail=True, exit=99, cut='summary', expect='rate>0.99')}
<p>The second script is exactly the same, with one additional line: <code>thresholds: {{ checks: ['rate&gt;0.99'] }}</code>. In words, &ldquo;More than 99 per cent of all questions have to be answered with yes.&rdquo; This is the wire from the light to the bell.</p>
<p>In the output it now says at the very top, before anything else, a cross at &rsquo;rate>0.99&rsquo;, and behind it what it really was, 90 per cent. At the bottom there is a line with &ldquo;level=error&rdquo;. And the exit code is 99. Now the machine knows that something is wrong. It stops, it goes red, it writes a message to somebody.</p>
<p>The answers of the server were the same in both runs. Twice 27 ticks and 3 crosses. The only difference is whether anybody finds out.</p>
<h3>Which number should you take</h3>
<p>Why 0.99 and not 1? With a small test, with three users and 30 requests, take 1. There is no excuse there. In a large test with a million requests somewhere a cable is always loose, and if you demand 100 per cent, the test is red every day. What happens then is worse than having no test at all. People get used to red. They say, &ldquo;Oh, that one is always red.&rdquo; And on the day on which something is really wrong, nobody looks.</p>
<p>So choose the number in such a way that red means something. If it goes red, somebody has to get up. If nobody gets up, the number was wrong.</p>
''', kw=['failed checks', 'exit code 0', 'checks threshold', 'rate>0.99', 'flaky endpoint', '503'])

K.lesson('result', 'Using the answer of a check', f'''
<h3>The shop without shopping trolleys</h3>
<p>You go to the supermarket to do your weekly shopping. In front of the door you notice that there are no trolleys. What do you do? You go home again, or you take a basket. What you certainly do not do is walk through the entire shop with your arms full, drop the milk at the third shelf, and complain at the cash desk that everything was terrible. There was one problem, the missing trolley. The broken milk was only a consequence.</p>
<p>A virtual user is not as clever as you. If the login fails, he goes on all the same. He orders without a wristband and gets an error. He looks at his order, which does not exist, and gets an error. He tries to pay for it, error. In the report there are now four kinds of errors. Somebody is looking for the mistake in the payment for hours. In truth only the login was broken.</p>
<h3>The answer to the check is itself an answer</h3>
<p>This is why the check gives something back to you: true if all the questions were answered with yes, otherwise false. You can catch it and make a decision from it.</p>
{k6('chk-return', 'Stop the journey when the login fails', """
import http from 'k6/http';
import { check } from 'k6';

export const options = { iterations: 2 };
const H = { headers: { 'Content-Type': 'application/json' } };

export default function () {
  const pass = __ITER === 0 ? 'pass123' : 'oops';                          ## the second iteration uses a wrong password
  const login = http.post('http://localhost:3333/api/login', JSON.stringify({ username: 'ravi', password: pass }), H);
  const ok = check(login, { 'logged in': (r) => r.status === 200 }, { step: 'login' });   ## third argument: tags
  if (!ok) {
    console.warn(`iteration ${__ITER}: login failed with ${login.status}, skipping the order`);
    return;                                                                ## leave this iteration early
  }
  console.log(`iteration ${__ITER}: logged in, ordering now`);
}
""", cut='log', expect='skipping the order')}
<p>In the script the first round uses the right password and the second a wrong one, on purpose. The result of the check is stored in ok. Then it says <code>if (!ok)</code>. The exclamation mark means &ldquo;not&rdquo;. So: if it was not all right, print a warning and <code>return</code>. This word means, &ldquo;Go home.&rdquo; The rest of the function is skipped, and the user begins the next round.</p>
<p>In the output there are two lines. The first says &ldquo;logged in, ordering now&rdquo;. The second is a warning, &ldquo;login failed with 401, skipping the order&rdquo;. 401 means that the server does not know this person or does not accept the password. So the report contains one clear message and not four confusing ones.</p>
<h3>A little pause before going home</h3>
<p>There is a trap in this. If a user goes home at once because of an error, he is back at the door again at once as well. A normal round takes perhaps 20 seconds with all its pauses. A round with an error takes 10 milliseconds. So if the login breaks down under load, all users begin to hammer on the door, a hundred times as quickly as before. The server that was only having a little trouble is now completely finished.</p>
<p>Real people do not do this. They wait a moment and try again. So before the return put a pause, sleep(5) for example. It is one line, and it decides whether your test describes a problem or makes it worse.</p>
<h3>The third thing in the brackets</h3>
<p>At the end of the check there is <code>{{ step: 'login' }}</code>. This is a tag, a small label. It sticks to this question in the records. Later you can set a rule for this question alone: &ldquo;With the login more than 99.9 per cent has to work, and with the pictures 95 is enough.&rdquo; This is like in a hospital: a missing pillow and a missing operating theatre are both &ldquo;something is missing&rdquo;, and nobody would put them in the same list.</p>
''', kw=['check return value', 'skip on failure', 'check tags', 'console.warn', 'early return'])

K.lesson('expect', 'Assertions with expect()', f'''
<h3>Two kinds of teacher</h3>
<p>There are two teachers. The first is taking a dictation. He reads it out to the end, collects the papers, counts the mistakes, and says, &ldquo;Class average 2.4 mistakes.&rdquo; The second is a driving instructor. You drive through a red light. He does not say, &ldquo;I am making a note of that, please drive on.&rdquo; He brakes. The lesson is over.</p>
<p>Both are right. With a dictation it does not matter if you go on writing after a mistake. With a red light it does.</p>
<p>check() is the dictation. Everything is counted, and at the end there is a percentage. Since version 2.0 of k6 there is also the driving instructor. It is called expect().</p>
{conf('assert.js (run on your own computer, it downloads the library from jslib.k6.io)', """import http from 'k6/http';
import { expect } from 'https://jslib.k6.io/k6-testing/0.6.1/index.js';

export const options = { iterations: 3 };

export default function () {
  const res = http.get('http://localhost:3333/api/menu/2');
  expect(res.status).toBe(200);                       // stops this iteration if it fails
  expect(res.json()).toHaveProperty('name');
  expect(res.json('name')).toEqual('Paneer Wrap');
  expect.soft(res.timings.duration).toBeLessThan(100); // notes a failure, carries on, exit code 110 at the end
}""", 'js')}
<h3>Reading an expectation like a sentence</h3>
<p>Notice how nice this is to read: expect the status to be 200. Expect the JSON to have the property name. Expect the name to equal Paneer Wrap. If one of these is not true, the round is over immediately. There is no point in looking at the name of a dish that was not delivered.</p>
<p>The fourth line is different: expect.soft. This is the instructor who says, &ldquo;That was too fast, we will talk about it later,&rdquo; and lets you drive on. The mistake is noted, the round goes on, and in the end k6 says with the exit code 110 that the test was not passed.</p>
<p>If you know the tools Playwright or Jest, this will look familiar to you, and that is intended. Many teams already have hundreds of such sentences from other tests.</p>
{versus('check() or expect()?', ['Question', 'check()', 'expect()'], [
    ['Where from', 'Built in: import { check } from k6', 'k6-testing library: https://jslib.k6.io/k6-testing/0.6.1/index.js'],
    ['On failure', 'Records false, the iteration continues', 'Stops the iteration (expect.soft continues)'],
    ['In the summary', 'checks metric with a tick or cross per name', 'Errors in the log, and soft failures mark the run failed'],
    ['Exit code', '0, unless a threshold fails (99)', '110 after soft failures'],
    ['Best for', 'Load tests, where you want rates', 'Functional and browser tests, where one wrong answer matters']],
    'In load tests use check plus thresholds. In browser and functional tests expect() reads well and its auto retrying matchers wait for pages.')}
<h3>Which one should you take</h3>
<p>There is a simple question that decides it: are you interested in a share or in a single case? In a load test you want to know, &ldquo;How many out of a hundred?&rdquo; So check() with a threshold. If you want to know whether a page works at all, with one user, before the big test starts, then a single wrong answer is enough to stop. So expect().</p>
<p>Look at the first row in the table too. check() is built in. expect() is fetched from the internet when the test starts. If the computer on which your test runs is not allowed to go outside, this fails before the first request has been made. Then you have to download the file beforehand and put it next to the script.</p>
<p>And please do not mix the two at random in the same script. If one question counts and the next one breaks off, then nobody understands the percentages at the end any more, since after a break-off the other questions were never asked.</p>
''', kw=['expect', 'assertions', 'k6-testing', 'jslib', 'expect.soft', 'exit code 110', 'check vs expect'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Add a status is 200 check to every request.</p>',
    '<p>Check content and headers too, read ticks and crosses in the summary, gate the run with a checks threshold.</p>',
    '<p>Use the return value to skip broken journeys, tag important checks, choose check or expect for the job.</p>',
    '<p>Design check names and tags so dashboards show which business step fails, and alert on check rates in Grafana.</p>')}
{challenge('chk-ch', 'Catch the wrong dish', 'The script fetches dish 3 but checks nothing. Add checks so that the status is 200, the name is Chicken Biryani and veg is false. Then add a threshold so the run fails if fewer than 100 percent of checks pass.', """
import http from 'k6/http';
import { check } from 'k6';

export const options = { vus: 2, iterations: 10 };

export default function () {
  const res = http.get('http://localhost:3333/api/menu/3');
  // add your checks here
}
""", [('At least 3 checks named', 'r.checks.length >= 3'), ('Every check passed', 'r.checks.every(c => c.fail === 0)'), ('A threshold on checks exists', "!!(r.options.thresholds && r.options.thresholds.checks)"), ('Exit code 0', 'r.exitCode === 0')], """
export const options = { vus: 2, iterations: 10, thresholds: { checks: ['rate==1'] } };

export default function () {
  const res = http.get('http://localhost:3333/api/menu/3');
  check(res, {
    'status is 200': (r) => r.status === 200,
    'is biryani': (r) => r.json('name') === 'Chicken Biryani',
    'not veg': (r) => r.json('veg') === false,
  });
}""")}
<h3>A hint for the exercise</h3>
<p>Look at what the task wants to have checked, and for each point write one question with a name that you would understand yourself in half a year. Then try to break it: change the address or the expected value on purpose and see whether your check really shows a cross. A check that you have never seen red is a smoke alarm that you have never tested.</p>
{grow('Check status codes.', 'Gate runs on check rates.', 'Design checks for dashboards and alerts.')}
<h3>A wrong belief</h3>
<p>&ldquo;The more checks, the better the test.&rdquo; Imagine a customs officer who asks each traveller 50 questions. He is thorough. Behind him is a queue of three hours, and in the end he no longer listens to the answers. In a report with 50 lines nobody sees the one that matters. Three or four good questions per important step are enough: did it work, is it the right thing, is it complete. Everything else belongs in the ordinary tests of the program, which run without load.</p>
''', kw=['beginner to expert', 'challenge', 'checks'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take one thing that you regularly check in your own life: whether the front door is locked, whether the children have everything for school, whether the shopping is complete. Write it as a list of yes-or-no questions with clear names. Then decide for each: is it a red light that you only note, or is it a reason to stop at once? You have now separated check() from expect().</p>
<p>Then play with the animation. Set 80 answers and look for the number of bad ones at which 99 per cent is just missed. Calculate it first: 1 per cent of 80 is 0.8. So how many crosses are allowed? The answer will surprise you a little, and it shows why strict rules need many answers.</p>
{recap([
    '<b>check(res, { name: fn })</b> records true or false per name in the checks Rate metric. It never stops the test.',
    '<b>Failed checks alone</b> still give exit code 0. Add <code>thresholds: { checks: [&#39;rate&gt;0.99&#39;] }</code> to fail the run with 99.',
    '<b>Return value</b>: true only if all questions passed, use it to skip the rest of a journey. Third argument adds tags.',
    '<b>expect()</b> from k6-testing 0.6.1 stops the iteration on failure. expect.soft continues and leads to exit code 110.',
    '<b>Use</b> check plus thresholds in load tests, expect in functional and browser tests.'],
    'Scripting 5.2: thresholds, the pass or fail rules of a test.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What does a failed check do to the test?', ['Stops it', 'Nothing except recording a failure in the checks metric', 'Restarts the VU', 'Retries the request'], 1, 'Just a note.', 'Thresholds turn notes into pass or fail.')
K.quiz('e', 'Where do you import check from?', ['k6/http', 'k6', 'k6/checks', 'k6/metrics'], 1, 'The main module.', 'import { check, sleep } from k6.')
K.quiz('e', 'The checks metric is which type?', ['Counter', 'Gauge', 'Rate', 'Trend'], 2, 'A share of true answers.', 'Shown as checks_succeeded percent.')
K.quiz('m', '30 calls, 3 checks fail, no thresholds. Exit code?', ['99', '0', '107', '110'], 1, 'No rule broken.', 'Add a checks threshold to fail it.')
K.quiz('m', 'What does check() return?', ['The response', 'true if every question passed, else false', 'A number', 'Nothing'], 1, 'A boolean.', 'Use it to skip the rest of a journey.')
K.quiz('m', 'How do you add tags to a check?', ['In the name', 'As the third argument: check(res, {...}, { step: &#39;login&#39; })', 'With options.tags only', 'You cannot'], 1, 'Third argument.', 'Thresholds can filter on tags.')
K.quiz('m', 'Which threshold fails the run if more than 1 percent of checks fail?', ["checks: ['rate>0.99']", "checks: ['count<1']", "http_reqs: ['rate>0.99']", "checks: ['p(99)>1']"], 0, 'Rate of passes.', 'checks is a Rate metric.')
K.quiz('h', 'What happens when expect(res.status).toBe(200) fails?', ['Only a log line', 'The iteration stops at that line', 'The whole test stops at once', 'k6 retries'], 1, 'Strict by default.', 'expect.soft continues instead.')
K.quiz('h', 'Which exit code follows soft assertion failures?', ['0', '99', '108', '110'], 3, 'Marked as failed.', '110 is exec.test.fail territory.')
K.quiz('h', 'Why check the body and not only the status?', ['Status is always wrong', 'Some servers return 200 with an error page or empty data', 'Bodies are faster', 'k6 requires it'], 1, 'Fast but wrong.', 'Check what the user would see.')
K.quiz('x', 'Interview: your load test is green but users saw errors during it. What would you change?', ['Run longer', 'Add checks on status and content, and thresholds on checks and http_req_failed so errors fail the run', 'Add more VUs', 'Remove sleep'], 1, 'Make correctness count.', 'Speed without correctness is a false pass.')

K.calc('e', '30 calls to /api/flaky, one in ten fails. How many checks fail?', '3', 'Divide by ten.', ['30 calls.', '1 in 10 fail.', eq('3 failures')], check=3)
K.calc('e', '27 of 30 checks passed. What is the checks rate in percent?', '90', 'Pass ÷ all × 100.', ['27 ÷ 30 = 0.9.', '× 100.', eq('90%')], check=90)
K.calc('m', 'Each iteration runs 4 checks, the test does 250 iterations. How many check samples?', '1000', 'Multiply.', ['4 per iteration.', '250 iterations.', eq('1,000 samples')], check=1000)
K.calc('m', 'With threshold rate>0.99 and 1,000 samples, how many failures make the run fail? Give the smallest number.', '10', 'Rate must be above 0.99.', ['990 of 1000 = 0.99, not above 0.99.', 'So 10 failures already fail.', eq('10 failures')], check=10)
K.calc('h', '5,000 checks, 0.4 percent failed. How many failed?', '20', 'Percent of total.', ['0.4 ÷ 100 = 0.004.', '× 5000.', eq('20')], check=20)
K.calc('h', 'An iteration stops at the first failed expect. Of 200 iterations, 6 fail at step 1 of 3. How many step 3 requests are made?', '194', 'Only passing iterations go on.', ['200 − 6 = 194 pass step 1.', 'They reach step 3.', eq('194 requests')], check=194)

K.must('check()', 'check(res, { name: fn }, tags) adds true or false to the checks Rate and returns true only if all passed.')
K.must('Checks never stop a test', 'Failed checks alone give exit 0. Add thresholds: { checks: [rate>0.99] } to fail with 99.')
K.must('Good checks', 'Check status, content type and body content, not only the status code.')
K.must('expect()', "import { expect } from 'https://jslib.k6.io/k6-testing/0.6.1/index.js'. Failure stops the iteration. expect.soft leads to exit 110.")
K.must('Which to use', 'Load tests: check plus thresholds. Functional and browser tests: expect.')

T = K.topic(
    slug='k6-checks', topic='k6-checks', step=(5, 'Checks and thresholds', 'k6-s5', 'Prove answers are correct and turn numbers into pass or fail.', 'Intermediate'),
    title='Checks and assertions', short='Checks and assertions', badge='5.1', minutes=40,
    lead='Use check() to ask yes or no questions about every response, see why failed checks alone never fail a run, gate the run with a threshold on checks, use the return value and tags, and meet the expect() assertions of the k6-testing library.',
    desc='k6 check, checks metric, checks rate, failed checks exit code, checks threshold, check return value, check tags, expect, k6-testing, expect.soft, exit code 110',
    summary='check() for load tests, expect() for functional tests, and how failures are counted.',
    keywords=['check', 'checks', 'expect', 'assertions', 'k6-testing'],
    recap='<p>Checks record whether responses are correct without stopping the test. A threshold on checks makes failures fail the run. expect() is the strict assertion style.</p>',
    added='2026-12-03')
