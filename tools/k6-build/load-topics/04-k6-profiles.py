# Load modelling 8.1: load profiles. Facts from the Grafana k6 documentation (testing-guides/test-types: smoke 2 to 20
# VUs, 30 s to 3 min, keep it at 2, 3, max 5 VUs; average load ramp up 5 to 15 percent of the test, plateau at least
# five times the ramp up, ramp down about as long as the ramp up; stress above average, no fixed percentage, often
# 50 to 100 percent higher, longer ramps; spike very fast ramp, no or a short plateau; soak hours, typical 3, 4, 8,
# 12, 24, 48 to 72; breakpoint ramps with no plateau and is better with ramping-arrival-rate; k6-options: the --stage
# or -s flag in duration:target form), checked December 2026. Runs are real k6 v2.4.0 runs, shortened to seconds.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, challenge, conf

K = Kit()

K.lesson('idea', 'One script, many shapes of load', f'''
<h3>One song, many volumes</h3>
<p>A band rehearses a song. In the living room they play it softly, with two people listening. In the club it is louder. At the festival there are 20,000 people, and it is so loud that one feels it in one&rsquo;s stomach. It is always the same song, the same notes, the same words. Only one knob is being turned.</p>
<p>In the first section you got to know six kinds of test: smoke, average load, stress, spike, soak and breakpoint. Now you are going to write them. The good news is the one from the band. The song remains the same. What a visitor does, opening the menu, searching, ordering, is written down once. Only the volume is described anew each time.</p>
<p>In k6 this volume is a list of stages. &ldquo;Within two minutes to 50. Stay for ten minutes. Within two minutes to 0.&rdquo; With three such lines you have described a test.</p>
{viz('k6stages')}
<h3>Drawing with numbers</h3>
<p>In the animation you type the stages in exactly the same way as on the command line: 2m:50, 10m:50, 2m:0. Duration, colon, target. It draws the line and calculates. 14 minutes in total, and at the top 50 users.</p>
<p>Go through the four suggestions, and look only at the shape. The first is a table. The second is a staircase with two steps. The third is a needle on a flat piece of land. The fourth is a slope without a top. Then type in your own. What does 1m:10, 1m:50, 1m:10, 1m:50, 1m:10 look like? A comb. This is a test for a system that has to cope with a rush every hour, for example a page that everybody opens at the beginning of each lesson.</p>
{fx('Length of a stages profile', eq('test length = sum of stage durations + graceful stop'), 'VU seconds, the area under the line, tell you how much work the profile asks for.', key=True)}
<h3>The area is the work</h3>
<p>The animation also gives you the user seconds. This is the area under the line. It looks like a number for mathematicians, but it answers a very practical question: how much will come together? If one round takes about 5 seconds and the area is 36,000, then there will be about 7,200 rounds. If each one creates an order, there will be 7,200 orders in the test database tomorrow. It is good to know this before and not after.</p>
<p>And it helps with the question of whether your own computer can manage it. The height of the line says how many users have to be alive at the same time. The area says how much data comes together. The first fills the memory, the second fills the hard disk.</p>
''', kw=['load profile', 'test types in k6', 'stages', 'same script different shape'])

K.lesson('smoke', 'Smoke test: does it work at all', f'''
<h3>Switching on the fan in April</h3>
<p>Before the summer you get the fan out of the cellar. You put in the plug, switch it on for five seconds, see that it is turning, and switch it off again. You do not let it run for a whole night. You only want to know whether it is still alive. If it is broken, there are still six weeks to buy a new one.</p>
<p>A smoke test is these five seconds. Two or three users, a few rounds, and strict rules.</p>
{k6('prof-smoke', 'A smoke test: 2 VUs, a few iterations, strict checks', """
import http from 'k6/http';
import { check } from 'k6';

export const options = {
  vus: 2,                                            ## the docs: keep it at 2, 3, max 5
  iterations: 6,
  thresholds: {
    checks: ['rate==1'],                             ## every check must pass
    http_req_failed: ['rate==0'],
  },
};

export default function () {
  const res = http.get('http://localhost:3333/api/menu');
  check(res, { 'status 200': (r) => r.status === 200, 'has dosa': (r) => r.body.includes('Dosa') });
}
""", cut='summary', expect="✓ 'rate==1'")}
<h3>Why the rules are so strict here</h3>
<p>Look at the two rules. checks: rate==1, all of them, without exception. http_req_failed: rate==0, not a single one. In a large test this would be unwise. Here it is right. With two users there is no crowd, no overload, no bad luck. If one of six requests goes wrong, something is broken.</p>
<p>Notice what is missing: a rule on time. This is on purpose. Two users say nothing about whether it is quick enough under load. And in the first requests the server is still cold. In the output the slowest took 13.35 milliseconds and the median 8.46. If you set a tight limit there, the test would go red now and then for no reason, and after a week nobody would take it seriously any more.</p>
<p>In the check there are two questions, the status and whether the word &ldquo;Dosa&rdquo; is in there. The second one is worth more than the first. It makes sure that a real menu came and not a friendly error page.</p>
<h3>How often</h3>
<p>With each change, automatically. It takes seconds. And always before every large test. Many people have started a test with 500 users for one hour, gone to lunch, and found out on their return that the address was wrong. The five seconds before it would have saved them the hour. Make a habit of it that you do not think about, like looking over your shoulder before changing lanes.</p>
''', kw=['smoke test', 'smoke test k6', 'few VUs', 'every commit'])

K.lesson('average', 'Average load: a normal busy day', f'''
<h3>An ordinary Thursday in the canteen</h3>
<p>If you want to know whether the canteen is large enough, do not go there at three in the afternoon, and not on the day of the summer party either. Go there on an ordinary Thursday at half past twelve. And stay for longer than two minutes. In the first two minutes there is no queue. It only forms at twenty to one. At one you see whether it becomes shorter again or whether it keeps growing.</p>
<p>The average load test needs three things for this: a gentle beginning, a long middle, a gentle end.</p>
{k6('prof-avg', 'Average load, shrunk to 6 seconds', """
import http from 'k6/http';
import { sleep } from 'k6';

export const options = {
  stages: [
    { duration: '1s', target: 5 },                   ## ramp up (real test: 5m to 100)
    { duration: '4s', target: 5 },                   ## plateau, at least 5 times the ramp (real: 30m)
    { duration: '1s', target: 0 },                   ## ramp down (real: 5m)
  ],
  thresholds: { http_req_duration: ['p(95)<200'], http_req_failed: ['rate<0.01'] },
};

export default function () {
  http.get('http://localhost:3333/api/menu');
  sleep(0.5);
}
""", cut='summary', expect="✓ 'p(95)<200'")}
<h3>The three rules of proportion</h3>
<p>The k6 documentation gives you numbers that you can remember. The ramp up is 5 to 15 per cent of the whole. The middle lasts at least five times as long as the ramp up. The end takes about as long as the beginning.</p>
<p>Why five times? Because many problems only show up when everything is running evenly. At the beginning the number of users is still changing. If the response time rises there, you do not know whether this comes from the additional users or from something else. Only in the flat middle is everything constant. If the time rises there, although nothing is changing, then something is filling up. This is a completely different kind of finding, and you only get it if you stay for long enough.</p>
<p>In the script the whole thing has been shrunk to six seconds, so that you can watch it. One second up, four seconds of flat ground, one second down. In a real test this would be 5 minutes, 30 minutes, 5 minutes with 100 users.</p>
<h3>Reading the result</h3>
<p>53 rounds. Calculate the area: up 2.5, middle 20, down 2.5, together 25 user seconds. One round takes 0.51 seconds. 25 ÷ 0.51 = 49, plus the last ones that are still finished. It fits.</p>
<p>p(95) is 9.33 with a limit of 200. The test is green. Now be honest: what does this limit tell you? If the cafe became ten times slower tomorrow, 93 milliseconds, the test would still be green. With a limit of 20 it would notice this. A limit that is far away is comfortable, and it does not protect you from anything. Look at your own numbers after the first three runs, and pull the limit closer.</p>
{note('You can also give stages on the command line with -s or --stage, for example k6 run -s 5m:100 -s 30m:100 -s 5m:0 script.js. Flags win over the script, so one script can be run with any shape.', 'tip')}
''', kw=['average load test', 'ramp up', 'plateau', 'ramp down', '-s flag'])

K.lesson('stress', 'Stress and spike: more than normal, and suddenly', f'''
<h3>The last day for the tax return</h3>
<p>At the tax office on an ordinary day there are 200 people. On the last day of the deadline there are 380. They come in the morning, it does not let up, and at six in the evening there is still a queue. It is a long, hard day. If the office gets through it with everybody tired but everybody served, it has passed.</p>
<p>And then there is the concert. At ten o&rsquo;clock on the dot the tickets go on sale. At 9:59 there is nobody there, at 10:00 and three seconds 50,000. At 10:20 it is over, sold out, empty again.</p>
<p>The first is a stress test, the second is a spike. You already know the difference from the first section. Now you see that in the script it is only made up of numbers.</p>
{table(['Type', 'Example stages from the docs', 'What you learn'], [
    ['Stress', '10m to 200, 30m at 200, 5m to 0', 'how the system behaves above normal load'],
    ['Spike', '2m to 2000, 1m to 0', 'whether it survives a sudden rush and recovers'],
    ['Soak', '5m to 100, 8h at 100, 5m to 0', 'memory leaks and slow drift over hours (3, 4, 8, 12, 24, 48 to 72)'],
    ['Breakpoint', '2h to 20000, no plateau', 'where it finally breaks, best with ramping-arrival-rate']])}
<h3>Reading the lines in the table</h3>
<p>Look at the second column as if they were sentences. &ldquo;10m to 200, 30m at 200, 5m to 0.&rdquo; Climb slowly for ten minutes, stay for half an hour, then down again. With stress the ramp up is longer than with an average test. You are going higher, and on the way you want to see where it begins to groan.</p>
<p>&ldquo;2m to 2000, 1m to 0.&rdquo; No staying. Whoever got a ticket leaves, and whoever did not leaves too. With a spike the most interesting moment often comes afterwards. Does the system recover? Are the response times two minutes later as they were before? Some systems survive the wave and remain broken after it, since a queue has built up inside that nobody works off any more. So always add a few minutes with a normal load at the end, and look at whether it becomes calm again.</p>
{k6('prof-spike', 'A spike in seconds: 2 users, then 30, then back', """
import http from 'k6/http';

export const options = {
  stages: [
    { duration: '1s', target: 2 },                   ## quiet
    { duration: '1s', target: 30 },                  ## a sudden jump
    { duration: '2s', target: 30 },                  ## a short peak
    { duration: '1s', target: 2 },                   ## quick drop
  ],
  thresholds: {
    'http_req_duration': ['p(95)<150'],
  },
};

export default function () {
  http.get('http://localhost:3333/api/heavy');       ## 6 cooks: the queue grows during the spike
}
""", fail=True, exit=99, cut='summary', expect='p(95)<150', why='At 2 users every dish takes about 60 ms. At 30 users the kitchen queue grows and p(95) jumps far above the limit. A spike test shows this in seconds.')}
<h3>The needle in the kitchen</h3>
<p>In the script there are two users at first, then 30 within one second, then two again. The dishes are heavy, 60 milliseconds each, and there are six cooks. You already know the arithmetic: 30 ÷ 100 = 0.3 seconds.</p>
<p>In the report: the quickest 60.05, the median 299.39, p(95) 302.15. The limit was 150. Red.</p>
<p>Notice how narrow the range is. The median and the 95th percentile are almost the same. This is the handwriting of a queue in which everyone waits for the same length of time. If instead the median were 60 and p(95) 3,000, it would be something else: most get through, and a few are stuck somewhere. The first says, &ldquo;Too few cooks.&rdquo; The second says, &ldquo;Somewhere something is locked.&rdquo; You can already see from the shape of the numbers in which direction you should go on looking.</p>
<p>And there was no error, 0 per cent. The cafe is patient. A real server has a limit for how many may stand in line. When it is reached, it sends people away with 503. This looks worse in the report and is often better for everybody. Whoever is told at once, &ldquo;Too full, please come back in five minutes,&rdquo; is less angry than someone who waits for 30 seconds and then gets nothing.</p>
''', kw=['stress test', 'spike test', 'soak test', 'breakpoint test', 'stages examples'])

K.lesson('break', 'Breakpoint: find the limit, then stop', f'''
<h3>The bridge before it is opened</h3>
<p>Before a large bridge is opened, engineers sometimes drive lorries onto it, loaded with sand, one after the other. At each step they measure how much it bends. They do not wait until it breaks. They stop when it bends more than was calculated. This is the point that they wanted to know.</p>
<p>A breakpoint test is the row of lorries. The load rises and rises, and at the first clear sign it stops.</p>
{k6('prof-break', 'Raise requests per second until p(95) passes 150 ms', """
import http from 'k6/http';

export const options = {
  scenarios: {
    breakpoint: {
      executor: 'ramping-arrival-rate',
      startRate: 10, timeUnit: '1s',
      preAllocatedVUs: 20, maxVUs: 60,
      stages: [{ duration: '10s', target: 200 }],    ## keep climbing, no plateau
    },
  },
  thresholds: {
    http_req_duration: [{ threshold: 'p(95)<150', abortOnFail: true, delayAbortEval: '2s' }],
  },
};

export default function () {
  http.get('http://localhost:3333/api/heavy');
}
""", fail=True, exit=99, cut='summary', expect='p(95)<150', why='The test was planned for 10 seconds but stops once p(95) crosses 150 ms. The iterations per second just before that point is the practical limit, close to the 100 per second the kitchen can cook.')}
<h3>Why it is built like this</h3>
<p>The plan is ramping-arrival-rate, from 10 to 200 per second. It has to be this one. With a fixed number of users the load would become smaller by itself when the server gets slower, and you would never get over the edge.</p>
<p>There is only one stage, and it has no end at the top. And in the rule it says abortOnFail with a grace period of two seconds.</p>
<p>Now to the report. The test lasted about 8 seconds instead of 10. 579 dishes were finished, 72.4 per second on average. The median is 69 milliseconds, so more than half of the guests hardly noticed anything. But p(95) is 435. This is what a curve looks like that was flat for a long time and then went up steeply.</p>
<p>When exactly did it tip over? The rate rises by 19 per second each second. It begins at 10. At 4.7 seconds it is at 100, and this is the limit of the kitchen. From then on more come than can be cooked. The rule allowed 150 milliseconds and looked at p(95) of all measurements since the beginning. The many quick ones from the first seconds hold this number down for a while. This is why the test went on for another three seconds.</p>
<p>This is an important detail for your own tests. The 95th percentile over the whole test is sluggish. It notices the end of the world with a delay. If you want to know exactly where the edge was, do not look at the summary but at the curve over time. How to get such a curve is shown in the section on results.</p>
<h3>What you do with the number</h3>
<p>You write down a sentence: &ldquo;On 12 March, with version 2.4, the ordering held up to about 100 per second. After that the queue grew.&rdquo; Then you put your busiest day next to it. If that was 40, you have two and a half times as much room. If it was 95, then you should begin to work today.</p>
<p>And repeat the test after every larger change. The number in itself is interesting. Whether it is getting larger or smaller is more interesting.</p>
''', kw=['breakpoint test', 'capacity limit', 'abortOnFail', 'ramping-arrival-rate'])

K.lesson('config', 'Keeping several profiles in one project', f'''
<h3>The drawer with the settings</h3>
<p>At home there is a heating system with a small wheel. Holiday, night, day, party. Behind each word there are ten settings. Nobody adjusts ten things when they go on holiday. You turn the wheel to &ldquo;holiday&rdquo;.</p>
<p>A team that tests regularly needs such a wheel. One journey, and next to it smoke, average, stress. If you have to change lines in the script each time, there will be mistakes. Somebody forgets to change them back, and then the smoke test runs with 200 users at every small change.</p>
{k6('prof-env', 'Pick the profile with -e PROFILE', """
import http from 'k6/http';
import { sleep } from 'k6';

const PROFILES = {
  smoke: [{ duration: '2s', target: 2 }],
  average: [{ duration: '1s', target: 5 }, { duration: '3s', target: 5 }, { duration: '1s', target: 0 }],
  stress: [{ duration: '1s', target: 10 }, { duration: '3s', target: 10 }, { duration: '1s', target: 0 }],
};

export const options = {
  stages: PROFILES[__ENV.PROFILE || 'smoke'],        ## choose the shape from outside
};

export default function () {
  http.get('http://localhost:3333/api/menu');
  sleep(0.5);
}
""", env={'PROFILE': 'average'}, expect='5 max VUs')}
<h3>The wheel in the script</h3>
<p>At the top is an object with three entries, one for each position of the wheel. In the options there is only one line: <code>PROFILES[__ENV.PROFILE || 'smoke']</code>. From outside you say -e PROFILE=average, and the right shape is taken. If you say nothing, it is smoke, the smallest. This is the right way round. Whoever forgets something should cause a small test and not a large one.</p>
<p>In the output it says &ldquo;5 max VUs&rdquo;, so the wheel was set to average. By the way, look at the line with the response time: median 8.83, and the slowest 524.6. One single request out of 41 took half a second. Such an outlier happens on a computer on which other things are running as well. If you had made a rule of max<500, the test would have been red because of it. This is why one does not make rules with max.</p>
{conf('stress.json, used with k6 run --config stress.json journey.js', """
{
  "stages": [
    { "duration": "10m", "target": 200 },
    { "duration": "30m", "target": 200 },
    { "duration": "5m", "target": 0 }
  ],
  "thresholds": { "http_req_duration": ["p(95)<500"] }
}""", 'json')}
<h3>Three ways, and when to take which</h3>
<p>The second way is a file per profile. It is started with --config stress.json. This has the advantage that somebody who does not know any JavaScript can also change the numbers. The disadvantage: if there are also stages in the script, they are stronger than the file, as you know from the chapter on options. So when using this way, the script must not contain any stages.</p>
<p>The third way is several scenarios in one file, and choosing with --scenario. This is good if the profiles differ not only in the numbers but also in the executor, for example a breakpoint test with an arrival rate.</p>
<p>For a small team the first way is best. Everything is in one file, and one sees at a glance what there is.</p>
{note('Remember the order from Getting started 4.2: a config file is weaker than the script options, so leave stages out of the script when you use a config file for them.', 'warn')}
''', kw=['profiles per environment', '__ENV PROFILE', '--config profile', 'one journey many profiles'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
<h3>A second example: testing a new lift</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A house with 20 storeys gets a new lift. Before the first residents move in, somebody has to find out whether it is any good. Let us use the five shapes from this chapter for this, one after the other, and in the right order.</p>
<p>First, one person presses the button on the ground floor, goes up to the fifth, gets out, comes back. This takes two minutes. If the door does not close now, you can save yourself everything else. This is the smoke test.</p>
<p>Then an ordinary Tuesday. Between half past seven and half past eight 90 people leave the house, in the evening they come back. In between there is somebody now and then with shopping. People wait for 25 seconds on average. The rule says 40. This is the average test, and it answers the question that the residents will ask every day.</p>
<p>Then the moving day. Three families are moving in at the same time, everybody has boxes, children are holding the door open. That is perhaps twice as much as on a Tuesday. The waiting time rises to 90 seconds. Nobody is happy, but it works, and in the evening everything is as it was before. This is the stress test. What you look at in it is above all the last sentence: is it as it was before? If it still takes 90 seconds on Wednesday, something has jammed.</p>
<p>Then the fire alarm that turns out to be a false one, and everybody wants to go back up at the same moment. 200 people in one minute in the entrance hall. This is the spike. Of course they do not all fit in. The question is whether it takes ten minutes until they are upstairs or whether the lift breaks down because of overload, with eight people inside.</p>
<p>And finally the long run: a normal load, but for a whole weekend without a break. On Sunday afternoon it begins to squeak. The motor has become hot, little by little, and in none of the short tests would anybody have noticed. This is the soak test.</p>
<p>There is a sixth one, which the manufacturer does and not the landlord: put in more and more weight until the brake grips. After this one knows where the limit is, and writes on the sign, &ldquo;8 persons, 630 kilograms.&rdquo; The number on the sign is much lower than the one that was measured. This is the safety margin.</p>
<p>Notice how different the questions are. &ldquo;Does it work? Does it work every day? Does it work on bad days, and does it recover? What if all of them come at once? Does it last? Where does it end?&rdquo; If somebody says, &ldquo;We carried out a load test,&rdquo; ask them which of the six questions it answered. It is seldom more than one.</p>
{ladder(
    '<p>Write a smoke test and an average load test with stages.</p>',
    '<p>Write stress, spike and soak shapes and follow the ramp rules from the docs.</p>',
    '<p>Run a breakpoint test with ramping-arrival-rate and abortOnFail, and switch profiles with -e, --config or --scenario.</p>',
    '<p>Build a test plan that runs smoke on every commit, average load nightly, stress before releases and soak before big events, all from one journey.</p>')}
{challenge('prof-ch', 'Write an average load profile', 'Change the stages into an average load shape: ramp to 6 VUs over 1s, hold 6 VUs for 5s (at least five times the ramp), and ramp down to 0 over 1s. Add a p(95) threshold under 200 ms.', """
import http from 'k6/http';
import { sleep } from 'k6';

export const options = {
  stages: [{ duration: '2s', target: 1 }],
};

export default function () {
  http.get('http://localhost:3333/api/menu');
  sleep(0.5);
}
""", [('Three stages', '(r.options.stages || []).length === 3'), ('Peak of 6 VUs', 'r.vusMax === 6'), ('The plateau is at least five times the ramp up', "(s => parseFloat(s[1].duration) >= 5 * parseFloat(s[0].duration))(r.options.stages)"), ('Ends at 0 VUs', 'r.options.stages[2].target === 0'), ('A p(95) threshold that passed', "!!(r.options.thresholds && r.options.thresholds.http_req_duration) && r.results.every(x => x.ok)")], """
export const options = {
  stages: [
    { duration: '1s', target: 6 },
    { duration: '5s', target: 6 },
    { duration: '1s', target: 0 },
  ],
  thresholds: { http_req_duration: ['p(95)<200'] },
};""")}
<h3>A hint for the exercise</h3>
<p>Draw the shape on paper first. Really, with a pencil. Then write a number at each corner: at what time, how many users. The stages are the lines between the corners. If you do it the other way round, first the numbers and then the picture, you will nearly always have one stage too few.</p>
{grow('Write a smoke and a load test.', 'Shape every test type.', 'Plan a full test calendar from one journey.')}
<h3>A wrong belief</h3>
<p>&ldquo;We take the profile from the documentation, 5 minutes up, 30 minutes at 100, 5 minutes down.&rdquo; These numbers are an example and not a recommendation. 100 users can be ten times as many as you will ever have, or a tenth of them. The shape is worth copying. The height has to come from your own records, and the length from how long it takes with you until everything is running evenly. If you copy the height, you have measured carefully whether your shop is suited to the visitors of somebody else.</p>
''', kw=['beginner to expert', 'challenge', 'test plan'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take four events from your surroundings, and draw their shape: a football match with 5,000 spectators, a bakery on a Sunday, a night at the emergency room, a motorway before the holidays. Give each drawing its name, average, stress, spike or soak. Then write the stages for one of them in the short form, for example 30m:200, 90m:200, 10m:0.</p>
<p>Type them into the animation, and compare its line with your drawing. If they look the same, you can from now on turn any story that somebody tells you into a load test. This is a skill that is worth more than knowing all the options by heart.</p>
{recap([
    '<b>Smoke</b>: 2 to 5 VUs, 30 s to 3 min or a few iterations. Run on every change.',
    '<b>Average load</b>: ramp 5 to 15 percent of the test, plateau at least 5 times the ramp, ramp down about as long.',
    '<b>Stress</b>: above average with longer ramps. <b>Spike</b>: very fast jump, short or no plateau.',
    '<b>Soak</b>: average load for hours. <b>Breakpoint</b>: keep climbing, ramping-arrival-rate plus abortOnFail.',
    '<b>Switch profiles</b> with -s, -e PROFILE, --config or --scenario, keeping one journey.'],
    'Load modelling 8.2: realistic workloads with think time, pacing and a user mix.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'How many VUs do the docs suggest for a smoke test?', ['2 to 5', '50', '500', 'As many as possible'], 0, 'Tiny.', 'More than 5 is almost a small load test.')
K.quiz('e', 'Which test checks the system over many hours?', ['Smoke', 'Spike', 'Soak', 'Breakpoint'], 2, 'Long.', 'It finds leaks and slow drift.')
K.quiz('e', 'Which flag adds a stage from the command line?', ['-s or --stage', '-v', '--rate', '-t'], 0, 'duration:target.', 'For example -s 5m:100.')
K.quiz('m', 'How long should the average load ramp up be?', ['50 percent of the test', 'About 5 to 15 percent of the test', 'No ramp', 'Longer than the plateau'], 1, 'Short.', 'The plateau should be at least five times longer.')
K.quiz('m', 'What makes a spike test different?', ['It lasts days', 'A very fast jump to a very high load, with a short or no plateau', 'It uses 1 VU', 'It has no thresholds'], 1, 'Sudden.', 'Like ticket sales opening.')
K.quiz('m', 'Which executor do the docs recommend for a breakpoint test?', ['constant-vus', 'per-vu-iterations', 'ramping-arrival-rate', 'shared-iterations'], 2, 'Keeps raising the rate.', 'It does not back off when the system slows.')
K.quiz('m', 'How much above average should a stress test go?', ['Exactly 50 percent', 'Exactly double', 'There is no fixed number, often 50 to 100 percent higher', '10 times'], 2, 'Depends.', 'It depends on the stressful situation you model.')
K.quiz('h', 'Why add abortOnFail to a breakpoint test?', ['To make it longer', 'To stop as soon as the limit is clear and protect shared systems', 'It is required', 'To hide failures'], 1, 'Stop early.', 'The exit code is still 99.')
K.quiz('h', 'You use --config stress.json with stages, but the script also has stages. Which wins?', ['The config file', 'The script', 'Neither', 'Whichever is longer'], 1, 'Precedence.', 'Default, config, script, env, flag.')
K.quiz('x', 'Interview: describe a performance test calendar for a shopping site before a festival sale.', ['One big test the day before', 'Smoke on every commit, average load nightly, stress and spike before release, soak a week before, a breakpoint once to know the limit, all from one journey with thresholds from SLOs', 'Only spike tests', 'No tests, just scale up'], 1, 'Layers.', 'Each type answers a different question.')

K.calc('e', 'Stages 5m, 30m, 5m. How long is the test in minutes, without graceful stop?', '40', 'Add.', ['5 + 30.', '+ 5.', eq('40 min')], check=40)
K.calc('e', 'A 60 minute average load test. Ramp up at 10 percent. How many minutes?', '6', 'Percent of total.', ['10 percent.', 'of 60.', eq('6 min')], check=6)
K.calc('m', 'Ramp up 4 minutes. What is the shortest plateau following the docs?', '20', 'Five times.', ['Plateau ≥ 5 × ramp.', '5 × 4.', eq('20 min')], check=20)
K.calc('m', 'Average load is 120 VUs. A stress test 75 percent higher uses how many?', '210', '× 1.75.', ['75 percent of 120 is 90.', '120 + 90.', eq('210 VUs')], check=210)
K.calc('h', 'Stages 0 to 100 in 5 min, 100 for 30 min, 100 to 0 in 5 min. How many VU minutes?', '3500', 'Area under the line.', ['Ramps: 2 × (100 × 5 ÷ 2) = 500.', 'Plateau: 100 × 30 = 3000.', eq('3500 VU minutes')], check=3500)
K.calc('h', 'A breakpoint ramps from 0 to 20,000 requests per second over 2 hours. Roughly what rate at 30 minutes?', '5000', 'Straight line.', ['30 min is a quarter of 2 h.', '20000 × 0.25.', eq('5000 per second')], check=5000)

K.must('Smoke', '2 to 5 VUs, short. Proves the script and system work. Run on every change.')
K.must('Average load', 'Ramp 5 to 15 percent of the test, plateau at least 5 times the ramp, ramp down about as long.')
K.must('Stress and spike', 'Stress: above average, longer ramps. Spike: very fast jump, short or no plateau.')
K.must('Soak and breakpoint', 'Soak: hours at average. Breakpoint: keep climbing with ramping-arrival-rate and abortOnFail.')
K.must('Switch profiles', '-s 5m:100, -e PROFILE=stress, --config stress.json or --scenario, one journey.')

T = K.topic(
    slug='k6-profiles', topic='k6-profiles', step=(8, 'Load profiles and workloads', 'k6-s8', 'Write every test type as a k6 profile and make the workload realistic.', 'Intermediate'),
    title='Load profiles: every test type in k6', short='Load profiles', badge='8.1', minutes=45,
    lead='Write smoke, average load, stress, spike, soak and breakpoint tests in k6, following the ramp rules from the Grafana docs, and switch between profiles without changing the user journey.',
    desc='k6 load profiles, smoke test, average load test, stress test, spike test, soak test, breakpoint test, stages, ramp up, plateau, -s flag, profiles with config',
    summary='Every test type as a k6 load profile with stages or arrival rates.',
    keywords=['smoke test', 'stress test', 'spike test', 'soak test', 'breakpoint test'],
    recap='<p>Each test type is the same journey with a different load shape. Stages or an arrival rate executor set the shape, and flags or config files switch it.</p>',
    added='2026-12-03')
