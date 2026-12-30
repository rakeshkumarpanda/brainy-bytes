# Load modelling 7.1: scenarios. Facts from the Grafana k6 documentation (using-k6/scenarios: the scenarios object,
# common options executor, startTime 0s, gracefulStop 30s, exec default, env, tags, options; scenarios run in
# parallel unless startTime separates them; --scenario selects scenarios by name and cannot be combined with --vus,
# --duration, --iterations or --stage; --scenario with --once runs one iteration of each; concepts/graceful-stop),
# checked December 2026. All runs are real k6 v2.4.0 runs against Bytes Cafe.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, challenge

K = Kit()

K.lesson('why', 'One test, many kinds of users', f'''
<h3>The station on a festival morning</h3>
<p>Stand in a large railway station on the morning before a festival, and do nothing but watch. In front of the big board a few hundred people are looking up. They stay for a minute, then they go. At the ticket machines there are queues. Each person there needs three or four minutes, and he presses many buttons. A man in a blue uniform comes every half hour, opens a machine and fills in paper. And at 9:14 a train arrives with 800 people who all want to go through the same door at once.</p>
<p>If somebody asked you, &ldquo;How full is the station?&rdquo;, you could name a number. 1,200. But this number says hardly anything. 1,200 people looking at the board are no problem. 1,200 people at the machines are a disaster. It depends on who does what, how many of them there are, and when they come.</p>
<p>Until now all our tests had only one kind of person. Ten users who all do exactly the same thing. This is enough for learning and for simple cases. A real shop is a station. Many are looking, a few are buying, somebody from the office is checking the stock, and at eight o&rsquo;clock the email with the offer goes out.</p>
<h3>A plan with several lines</h3>
<p>In k6 there are scenarios for this. A scenario is one line in the plan of the station: this kind of person, so many of them, from then to then, doing this. You can write as many lines as you like into one test, and they all run at the same time.</p>
{wwh('A scenario is a named block inside options.scenarios. It says which executor plans the work, how much work there is, and which exported function runs it.',
     'Real traffic is a mix. Browsing, ordering and admin work load the system differently, and a test with only one kind of user can miss the slow path.',
     'Write options.scenarios with one key per group. Give each an executor and settings, point exec at a function, and add tags so you can read each group on its own.')}
<h3>What this gives you that one group cannot</h3>
<p>You could object, &ldquo;I can do that with a random number as well: 70 per cent look, 30 per cent buy.&rdquo; This is true, you did so in the chapter on workload models. But three things do not work in this way.</p>
<p>First, the pace. With a random number all of them are in the same group. If buying becomes slow, then the users are stuck there and fewer of them look around. In the station the queue at the machine has no influence on how many people look at the board. With scenarios each group has its own people.</p>
<p>Second, the time. The 800 from the train only come at 9:14. With a scenario you can say, &ldquo;This group begins after ten minutes.&rdquo;</p>
<p>And third, the judgement. Each scenario is given its own label in the results. You can say, &ldquo;For those who are buying it has to be quick, for the others it may take a little longer.&rdquo; With one mixed group you would have to stick these labels on by hand.</p>
{scene('the cafe at lunch time', '<p>At Bytes Cafe, many people read the menu, fewer place orders, and one manager checks the health page. We will build exactly that mix in this chapter, then run it for real.</p>')}
<h3>A first look at the plan</h3>
<p>At the cafe we need three lines. Four people reading the menu and pausing for half a second. Two people who place three orders each. And a manager, who has a look now and then at whether everything is running. In the following lessons we build this piece by piece. Before you go on, take a sheet of paper and write three such lines for a place that you know. Who comes, how many, how often, from when to when? If you cannot fill in one of the columns, you have found out which question you have to ask the owner.</p>
''', kw=['scenarios', 'workload mix', 'options.scenarios', 'several user types'])

K.lesson('shape', 'The parts of a scenario', f'''
<h3>The form for one group</h3>
<p>If a travel agency registers a group at a museum, it fills in a form. Who is in charge? How many people? When do you come? Which tour would you like? What colour are your badges? Every group fills in the same form, a school class as well as a club of pensioners. Only the answers are different.</p>
<p>A scenario is such a form. A few fields are the same for every one, and one of them decides what else is asked. This one is called executor. The word means &ldquo;the one who carries it out&rdquo;. It says according to which plan the group moves: always the same number of people, or a fixed number of rounds, or so and so many new ones per second. The next two chapters are only about this field. For now it is enough that you know that it exists and that it is compulsory.</p>
{table(['Option', 'What it does', 'Default'], [
    ['<code>executor</code>', 'Which planner runs the work, for example constant-vus or constant-arrival-rate. Required.', 'none'],
    ['<code>startTime</code>', 'How long after the test starts this scenario begins.', '<code>0s</code>'],
    ['<code>gracefulStop</code>', 'How long running iterations may finish after the scenario ends, before k6 stops them.', '<code>30s</code>'],
    ['<code>exec</code>', 'Name of the exported function this scenario runs.', '<code>default</code>'],
    ['<code>env</code>', 'Environment variables only this scenario sees in __ENV.', '<code>{}</code>'],
    ['<code>tags</code>', 'Tags added to every metric this scenario makes.', '<code>{}</code>'],
    ['<code>options</code>', 'Extra options, used for browser settings.', '<code>{}</code>']])}
<p>Two of the other fields you will need almost every time. exec says which function in the script this group runs. Without it everybody would run the default function. And tags are the badges. You know them from the chapter on metrics. Everything that this group does carries this badge, and later you can sort by it.</p>
{k6('scn-two', 'Two scenarios in one test, each with its own function', """
import http from 'k6/http';
import { sleep } from 'k6';

export const options = {
  scenarios: {
    browsers: {                                     ## first group: people reading the menu
      executor: 'constant-vus',
      vus: 4,
      duration: '4s',
      exec: 'browse',                               ## runs the browse() function below
      tags: { journey: 'browse' },
    },
    buyers: {                                       ## second group: people placing orders
      executor: 'per-vu-iterations',
      vus: 2,
      iterations: 3,
      exec: 'buy',
      tags: { journey: 'buy' },
    },
  },
  thresholds: {
    'http_req_duration{journey:buy}': ['p(95)<300'],   ## a separate pass mark per group
    'http_req_duration{journey:browse}': ['p(95)<100'],
    'http_req_failed{journey:buy}': ['rate<0.01'],    ## and an error budget for buyers only
  },
};

export function browse() {
  http.get('http://localhost:3333/api/menu');
  sleep(0.5);
}

export function buy() {
  http.post('http://localhost:3333/api/orders', JSON.stringify({ item: 3, qty: 1 }),
    { headers: { 'Content-Type': 'application/json' } });
  sleep(1);
}
""", fail=True, exit=99, cut='summary', expect='journey:buy', why='The buy requests fail with 401 because we did not log in. That is on purpose: both time rules pass, but the error rule for the buy journey fails, while browse stays clean.')}
<h3>Reading the form together</h3>
<p>The first group is called browsers. Four users, four seconds, function browse, badge journey: browse. The second is called buyers. Two users with three rounds each, function buy, badge journey: buy. Below the plan there are the rules, one for each badge. Buying may take 300 milliseconds, looking only 100. And of the buyers fewer than one per cent may fail.</p>
<p>Then come two functions. They have an <code>export</code> in front of them, so that k6 can find them. If you forget it, k6 says that it cannot find the function &ldquo;buy&rdquo;, although it is standing right there. There is no default function in this script at all. It is not needed if every group names its own.</p>
<h3>A result with a surprise</h3>
<p>Now read the report from the top. Two ticks, one cross. Looking was quick, 9.51 milliseconds. Buying was quick as well, 33.65. And of the purchases 100 per cent failed.</p>
<p>The reason was built in on purpose. Nobody logged in. The server says 401 with each order, &ldquo;I do not know who you are.&rdquo;</p>
<p>Now imagine that there were no badges. All together 38 requests were made, 6 of them failed, so 15.78 per cent. Somebody would say, &ldquo;Every sixth request goes wrong, the server is unstable.&rdquo; This would be a completely wrong picture. Nothing is unstable. Looking works in one hundred per cent of all cases and buying in none. These are two different worlds, and only the badges make them visible.</p>
<p>And notice the trap with the time once more. The orders were quick, 32 milliseconds, and the time rule was happy. A refusal is quick too. Without the third rule this test would have been green.</p>
{note('The header printed when the test starts lists every scenario with its plan, for example "browsers: 4 looping VUs for 4s". Read it before the results. It tells you whether k6 understood your options the way you meant.', 'tip')}
''', kw=['executor', 'exec', 'startTime', 'gracefulStop', 'scenario tags', 'scenario env', 'common options'])

K.lesson('time', 'Running scenarios one after another', f'''
<h3>The film and the advertising</h3>
<p>In the cinema not everything begins at the same time. At eight the doors open. At a quarter past comes the advertising. At half past comes the film. And ten minutes before the end somebody in the foyer already begins to clear up, while the film is still running. Some things come one after the other, others overlap, and there is one plan in which it is all written down.</p>
<p>With scenarios everything begins at once if you do not say anything. With startTime you tell one of them, &ldquo;Wait this long first.&rdquo; The time is always counted from the beginning of the test, not from the end of another scenario. This is important. If you want B to begin when A has finished, you have to calculate how long A takes yourself.</p>
{viz('k6scn')}
<h3>Laying two bars on top of each other</h3>
<p>In the animation there are two groups. One is steady, 10 users for 40 seconds. The other comes after 15 seconds, 25 users for 10 seconds. Look at where they lie on top of each other. From second 15 to 25 there are 35 users there. This number is the one that counts. Your own computer has to manage 35, and the server gets the load of 35.</p>
<p>Take the second suggestion. The rush now only begins at second 40, when the others have gone. The peak drops to 25. The amount of work has remained the same, and the maximum is a third lower. Railway companies do just this when they move a special train by ten minutes.</p>
<p>This is the pattern for a flash sale: a normal evening, and into the middle of it comes a wave. It is a much better test than the wave alone. The interesting question is not, &ldquo;Does the wave get through?&rdquo; It is, &ldquo;What happens to the normal customers while the wave is there?&rdquo; Often the wave survives, and the regular customers, who have nothing to do with the sale, cannot pay any more for ten minutes.</p>
{k6('scn-start', 'A steady crowd, then a rush that starts after 2 seconds', """
import http from 'k6/http';
import exec from 'k6/execution';

export const options = {
  scenarios: {
    steady: { executor: 'constant-vus', vus: 2, duration: '5s' },
    rush: {
      executor: 'constant-arrival-rate',
      rate: 20, timeUnit: '1s', duration: '2s',
      preAllocatedVUs: 5,
      startTime: '2s',                              ## begins 2 seconds after the test starts
      exec: 'rush',
    },
  },
};

export default function () {
  http.get('http://localhost:3333/api/menu');
}

export function rush() {
  const res = http.get('http://localhost:3333/api/heavy');
  if (exec.scenario.iterationInTest === 0) {        ## k6/execution says which scenario is running
    console.log(`first rush iteration in scenario ${exec.scenario.name}`);
  }
}
""", expect='startTime: 2s')}
<h3>Reading the wave</h3>
<p>In the script two users look at the menu all the time without a pause. After two seconds the rush comes: 20 orders for heavy dishes per second, for two seconds. In the first lines of the output you see &ldquo;waiting 1.0s&rdquo;, then &ldquo;waiting 0.0s&rdquo;. k6 is counting down until the second group is let in.</p>
<p>The report says: 1,202 requests, on average 10.3 milliseconds, the slowest 61.54. Can we recognise the two groups in this? A heavy dish keeps a cook busy for 60 milliseconds. 20 per second for 2 seconds are 40 dishes. So 40 of the 1,202 belong to the rush and take about 60. That is 3.3 per cent. And therefore they do not appear in p(95) at all, it is at 9.97! Only the maximum shows them.</p>
<p>This is an excellent example of how a small group vanishes in a large one. If the heavy dishes had failed, all of them, you would have seen 3 per cent errors and perhaps shrugged your shoulders. So give every scenario its own rules, just as in the lesson before.</p>
<p>The line with <code>exec.scenario.iterationInTest === 0</code> is a small aid. It says, &ldquo;Only in the very first round of this group.&rdquo; In this way you print something once and not 40 times.</p>
{deep('graceful stop and graceful ramp down', '<p>When a scenario’s time is up, some iterations are still half way through. k6 gives them gracefulStop, 30 seconds by default, to finish. Iterations still running after that are cut off and counted as interrupted. The ramping-vus executor also has gracefulRampDown for VUs that are removed while the target goes down. Set these short in a smoke test so it ends fast, and long enough in a real test that slow requests are not cut off and hidden from the results.</p>')}
<h3>When the bell rings at the end</h3>
<p>What does a museum do at closing time with the people who are still inside? It does not throw them out at six on the dot. It says, &ldquo;Please make your way to the exit,&rdquo; and gives them a few minutes. k6 does the same for 30 seconds. In a short test this is sometimes annoying, since it seems to go on for ever. In a long one it is important. The requests that are still running at the end are often precisely the slow ones. If you cut them off, the report looks better than reality was.</p>
''', kw=['startTime', 'sequential scenarios', 'k6/execution', 'exec.scenario.name', 'gracefulStop', 'interrupted iterations'])

K.lesson('env', 'Different data per scenario', f'''
<h3>The same recipe with two notes</h3>
<p>In a large kitchen two people cook the same dish at the same time. On one recipe there is a yellow note, &ldquo;for the vegetarian table&rdquo;. On the other a blue one, &ldquo;for the others&rdquo;. The recipe itself is identical. In one place it says, &ldquo;If the note is yellow, leave out the meat.&rdquo; Nobody had to write a second recipe.</p>
<p>A function in a script is such a recipe. If two groups do almost the same thing, you do not copy the function. You give each group a note. In k6 the note is called env.</p>
{k6('scn-env', 'One function, two menus, chosen by scenario env', """
import http from 'k6/http';
import { check } from 'k6';

export const options = {
  scenarios: {
    veg: { executor: 'shared-iterations', vus: 1, iterations: 2, env: { VEG: 'true' } },
    all: { executor: 'shared-iterations', vus: 1, iterations: 2, env: { VEG: 'false' } },
  },
};

export default function () {
  const url = __ENV.VEG === 'true'                  ## each scenario sees only its own env
    ? 'http://localhost:3333/api/menu?veg=true'
    : 'http://localhost:3333/api/menu';
  const res = http.get(url);
  check(res, { 'menu has items': (r) => r.json().length > 0 });
  console.log(`${__ENV.VEG === 'true' ? 'veg' : 'all'} menu: ${res.json().length} items`);
}
""", expect='menu has items')}
<h3>One function for two groups</h3>
<p>Both scenarios run the default function. The first has env: {{ VEG: &rsquo;true&rsquo; }}, the second &rsquo;false&rsquo;. In the function __ENV.VEG is read, and depending on it the address is a different one. In the output there are four lines: 6 dishes twice, 5 dishes twice. So each group had its own note, although both were running at the same time.</p>
<p>You know __ENV already. Until now it came from outside, from the start command, and was the same for everybody. Here each group gets its own. If both exist, a value from outside and one from the scenario with the same name, then the one from the scenario is valid for this group. The closer one wins.</p>
<h3>What this is good for in real life</h3>
<p>A company has shops in India, Germany and Brazil. The page is the same everywhere, only the addresses, the currency and the number of visitors are different. So three scenarios with the same function and three notes. India with 500 users, Germany with 80, Brazil with 120. At the end you can see with the labels in which country it is slow.</p>
<p>Or a new version of an interface is to be tested against the old one. Two groups, the same function, one with version v1 and the other with v2. Both run at the same time, on the same day, under the same conditions. This is much fairer than testing one today and the other tomorrow. In between somebody may have changed something on the server.</p>
<p>Remember that everything in a note is text. VEG: &rsquo;true&rsquo; is the word &ldquo;true&rdquo;. Write the comparison with quotation marks, exactly as in the script.</p>
''', kw=['scenario env', '__ENV', 'same function different data'])

K.lesson('pick', 'Run only some scenarios with --scenario', f'''
<h3>The remote control</h3>
<p>At home you have a hundred channels. In the evening you want to watch one. You do not call the technician to have the other 99 removed. You press a button.</p>
<p>A grown-up test file often has eight or ten scenarios. When you are working on the checkout, you do not want to start them all each time. That would take ten minutes, and you would have to search through the report for your own lines. In the past people put comment marks in front of the others. Then they forgot to take them away again, and for three weeks the nightly test only tested the checkout.</p>
<p>With --scenario you press a button. The file remains untouched.</p>
{k6('scn-pick', 'Pick one scenario by name', """
import http from 'k6/http';

export const options = {
  scenarios: {
    api: { executor: 'shared-iterations', vus: 1, iterations: 2, exec: 'api' },
    checkout: { executor: 'shared-iterations', vus: 1, iterations: 3, exec: 'checkout' },
  },
};

export function api() { http.get('http://localhost:3333/api/menu'); }          ## skipped this time
export function checkout() { http.get('http://localhost:3333/api/health'); }   ## the only one that runs
""", args='--scenario checkout', lab=False, expect='checkout')}
<h3>Only one of the two runs</h3>
<p>In the script there are two scenarios, api and checkout. The start says --scenario checkout. In the result there are 3 requests, and that is precisely the number of rounds of the checkout. The other two never took place.</p>
<p>The picked group keeps its complete plan: as many users, as many rounds as written there. If you only want to know quickly whether it runs at all, add --once. Then each picked scenario makes a single round. &ldquo;--scenario checkout --once&rdquo; is therefore the command that you will use most often while building a script. It gives you an answer within a second.</p>
{steps('Rules to remember', [
    'Names must exist in options.scenarios. A typo or an empty list is an error.',
    '--scenario cannot be used together with --vus, --duration, --iterations or --stage.',
    'Thresholds that name a skipped scenario with a scenario tag are removed, with a warning.',
    '--scenario api,checkout --once runs one iteration of each picked scenario.',
    'The same flag works with k6 cloud run and k6 archive.'])}
<h3>Two of the rules in plain words</h3>
<p>You may not combine --scenario with --vus. At first this looks petty. But think about what it should mean. In the plan it says, &ldquo;Two groups with different numbers.&rdquo; If you now shout, &ldquo;Ten users!&rdquo;, which group do you mean? k6 could guess. It prefers to ask you to be clear.</p>
<p>And the rule about thresholds that disappear. If there is a rule for the group api and the group does not run, there is nothing to judge. k6 takes this rule away and tells you so. Read this message. If you mistyped the name of the group and therefore none of your rules is being checked, then this is the only place where you find out.</p>
''', kw=['--scenario flag', 'select scenarios', '--once', 'run part of a test'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
<h3>A second example: a wedding with four groups</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Take a sheet of paper and plan a wedding with us. There are four groups of people, and each comes in a different way.</p>
<p>The family is there from the beginning to the end. 20 people, from two in the afternoon until midnight. Always the same number, always the same people. This is a group with a constant number of users.</p>
<p>The guests for the reception come between four and five, little by little, stay for a while and leave little by little. This is a number that rises, stays and falls, so stages.</p>
<p>The kitchen sends out a plate every ten seconds from six o&rsquo;clock on, for half an hour, whether somebody has finished their soup or not. This is not a number of people. It is a pace. So it is an arrival rate.</p>
<p>And the photographer has a list: 30 pictures. He begins at three and goes when he has finished, whether that is after one hour or after two. This is a fixed number of rounds.</p>
<p>If you were to put these four into one group, &ldquo;80 people from two to midnight&rdquo;, the plan would be wrong at every hour of the day. At three in the afternoon there would be far too many, at half past six far too few in the right place.</p>
<p>Now write next to each group when it begins. Family 14:00, photographer 15:00, reception 16:00, kitchen 18:00. In k6 this is startTime, and it is calculated from the start of the whole test: 0, 1 hour, 2 hours, 4 hours. Then lay the bars on top of each other. When are the most people there? At half past four, since the family, the photographer and the reception are all there. This is when the toilets are full. In your test this is the moment at which you should look at the memory of the server.</p>
<p>And write a rule next to each group. For the family: nobody goes home hungry. For the kitchen: no plate stands for longer than two minutes. For the photographer: all 30 pictures. You would never use the rule for the kitchen for the photographer. In exactly the same way, in k6 you give each scenario its own threshold with its name in the curly brackets. &ldquo;All in all it was quite nice&rdquo; is not a result for a wedding, and it is not one for a load test either.</p>
<p>If tomorrow somebody asks you for a load test for a shop, begin in just this way. Do not begin with the code. Who comes? In which way: a fixed number, a rising number, a pace, or a list to be worked off? When does each group begin? And what does &ldquo;good&rdquo; mean for each of them? When these four columns are full, the options are only a matter of typing.</p>
{ladder(
    '<p>Write options.scenarios with one scenario and an executor, and read the plan line k6 prints.</p>',
    '<p>Run two groups with exec and tags, and give each its own threshold.</p>',
    '<p>Use startTime for phases, env per scenario, gracefulStop on purpose, and --scenario to run a part.</p>',
    '<p>Build the scenario mix from production analytics, keep it in version control, and run subsets on every commit and the full mix nightly.</p>')}
{challenge('scn-ch', 'Browse and order together', 'Make two scenarios. browsers uses constant-vus with 3 VUs for 3s and runs browse(). orders starts at 1s, uses shared-iterations with 1 VU and 4 iterations, and runs order(). Tag each with journey.', """
import http from 'k6/http';

export const options = {
  scenarios: {
    // your two scenarios here
  },
};

export function browse() { http.get('http://localhost:3333/api/menu'); }
export function order() { http.get('http://localhost:3333/api/health'); }
""", [('Two scenarios', "Object.keys(r.options.scenarios || {}).length === 2"), ('browsers is constant-vus with 3 VUs', "(r.options.scenarios.browsers || {}).executor === 'constant-vus' && r.options.scenarios.browsers.vus === 3"), ('orders starts at 1s', "(r.options.scenarios.orders || {}).startTime === '1s'"), ('Both have a journey tag', "Object.values(r.options.scenarios).every(s => s.tags && s.tags.journey)"), ('Exactly 4 health requests ran', "r.reqLog.filter(x => x.url === '/api/health').length === 4")], """
export const options = {
  scenarios: {
    browsers: { executor: 'constant-vus', vus: 3, duration: '3s', exec: 'browse', tags: { journey: 'browse' } },
    orders: { executor: 'shared-iterations', vus: 1, iterations: 4, startTime: '1s', exec: 'order', tags: { journey: 'order' } },
  },
};""")}
<h3>A hint for the exercise</h3>
<p>Fill in the form for each group from top to bottom: executor, number of users, how long or how many rounds, function, badge. Then write the functions and do not forget the word export in front of them. Start each group on its own first, with --scenario and its name. Only when each one works alone let them all run together. If you start with everything at once and something is red, you have to look in three places.</p>
{grow('One scenario with an executor.', 'Several groups with tags and phases.', 'A traffic model built from real data.')}
<h3>A wrong belief</h3>
<p>&ldquo;Several scenarios are several tests one after another.&rdquo; No, by default they all begin in the same second. That is the whole point. If you wanted to know how the checkout behaves when nobody else is there, you would not need scenarios. In real life there is always somebody else there. The most interesting mistakes are not in one group. They come about because two groups get in each other&rsquo;s way: a large report that somebody is having calculated, and because of which the payment suddenly has to wait. You only find this if both are running at the same time.</p>
''', kw=['beginner to expert', 'challenge', 'scenario mix'])

K.lesson('recap', 'Chapter summary', f'''
<p>Look at a place that you know well for a quarter of an hour, a supermarket, a library, a school yard, and write down the groups. For each one: what do they do, how many are there, when do they come, how long do they stay? Three to five groups are enough. Then ask yourself which two of them get in each other&rsquo;s way. That is the scenario pair that you should test first.</p>
<p>Then go to the animation and set your two groups. Move the start of the second one until the peak is as low as possible. Then until it is as high as possible. For a good test you want the second position, since this is where you learn something.</p>
{recap([
    '<b>Scenarios</b> live in options.scenarios, one named block per group of users, and run in parallel.',
    '<b>Common options</b>: executor (required), startTime 0s, gracefulStop 30s, exec default, env, tags, options.',
    '<b>exec</b> picks the exported function. <b>tags</b> let you read and threshold each group.',
    '<b>startTime</b> builds phases. <b>k6/execution</b> tells code which scenario it is in.',
    '<b>--scenario a,b</b> runs only those scenarios. Add <b>--once</b> for one iteration of each.'],
    'Load modelling 7.2: the closed model executors and how each one hands out work.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Where do you define scenarios?', ['In a separate file only', 'In options.scenarios', 'In the default function', 'With the --scenarios flag only'], 1, 'Options.', 'One key per scenario.')
K.quiz('e', 'Which option is required in every scenario?', ['exec', 'tags', 'executor', 'startTime'], 2, 'The planner.', 'Without it k6 cannot know how to plan the work.')
K.quiz('e', 'What is the default exec?', ['main', 'default', 'run', 'setup'], 1, 'The default function.', 'Set exec to run another exported function.')
K.quiz('m', 'Two scenarios have no startTime. When do they run?', ['One after another', 'At the same time', 'Randomly', 'Only the first runs'], 1, 'Parallel.', 'startTime defaults to 0s.')
K.quiz('m', 'What is the default gracefulStop?', ['0s', '10s', '30s', '1m'], 2, 'Half a minute.', 'Running iterations get this long to finish.')
K.quiz('m', 'Why add tags to each scenario?', ['They make the test faster', 'So metrics and thresholds can be read for each group separately', 'They are required', 'To skip a scenario'], 1, 'Filtering.', 'For example http_req_duration{journey:buy}.')
K.quiz('m', 'How does a function learn which scenario runs it?', ['It cannot', 'exec.scenario.name from k6/execution', '__VU', 'options.name'], 1, 'k6/execution.', 'It also gives iteration counters.')
K.quiz('h', 'Which flag can NOT be combined with --scenario?', ['--once', '--out', '--vus', '--summary-mode'], 2, 'Load flags.', 'Also --duration, --iterations and --stage.')
K.quiz('h', 'An iteration is still running when the scenario ends and gracefulStop runs out. What happens?', ['It runs forever', 'It is stopped and counted as interrupted', 'It is retried', 'The test fails with exit 99'], 1, 'Cut off.', 'The summary shows interrupted iterations.')
K.quiz('x', 'Interview: how would you model a shop with browsers, buyers and an admin job in k6?', ['One loop with if statements', 'Three scenarios with their own executors, exec functions and tags, sized from production analytics, each with its own thresholds', 'Three separate tests run on different days', 'Only buyers matter'], 1, 'Mix in one test.', 'They share the system, so they must run together.')

K.calc('e', 'Scenario A runs 4 VUs, scenario B runs 2 VUs, both from 0s. How many VUs at most?', '6', 'They run together.', ['Both start at 0s.', '4 + 2.', eq('6 VUs')], check=6)
K.calc('e', 'B has startTime 3s and duration 4s. When does B end, in seconds from the test start?', '7', 'Start plus length.', ['Starts at 3 s.', 'Runs 4 s.', eq('3 + 4 = 7 s')], check=7)
K.calc('m', 'A starts at 0s for 5s. B starts at 5s for 5s. A has 10 VUs, B has 20. What is the highest VU count at any moment?', '20', 'They do not overlap.', ['A ends when B starts.', 'Never both at once.', eq('max(10, 20) = 20')], check=20)
K.calc('m', 'per-vu-iterations, 2 VUs, 3 iterations each. How many iterations in total?', '6', 'Each VU does its own.', ['3 per VU.', '2 VUs.', eq('2 × 3 = 6')], check=6)
K.calc('h', 'Production has 80 percent browsers and 20 percent buyers. You want 50 VUs in total. How many VUs for buyers?', '10', 'Share of total.', ['20 percent of 50.', '0.2 × 50.', eq('10 VUs')], check=10)
K.calc('h', 'A 30 s scenario has gracefulStop 30s and a startTime of 10s. What is the latest moment, in seconds, it can still be running?', '70', 'Start, length, grace.', ['Starts at 10 s.', 'Ends at 40 s.', eq('40 + 30 = 70 s')], check=70)

K.must('Scenarios', 'options.scenarios: { name: { executor, ...settings } }. All run in parallel unless startTime delays one.')
K.must('Common options', 'executor (required), startTime 0s, gracefulStop 30s, exec default, env {}, tags {}, options {}.')
K.must('exec and tags', 'exec runs another exported function. Tags make per group metrics and thresholds possible.')
K.must('k6/execution', 'exec.scenario.name and iteration counters tell code where it is.')
K.must('--scenario', 'k6 run --scenario a,b script.js runs only those. Not with --vus, --duration, --iterations or --stage.')

T = K.topic(
    slug='k6-scenarios', topic='k6-scenarios', step=(7, 'Scenarios and executors', 'k6-s7', 'Model real traffic with scenarios and pick the right executor for closed and open workloads.', 'Intermediate'),
    title='Scenarios: several workloads in one test', short='Scenarios', badge='7.1', minutes=45,
    lead='Model a real mix of users in one test with scenarios: the scenario options, exec and tags per group, phases with startTime, env per scenario, graceful stop, and running only some scenarios with --scenario.',
    desc='k6 scenarios, options.scenarios, executor, exec, startTime, gracefulStop, scenario tags, scenario env, k6/execution, --scenario flag, workload mix',
    summary='Several workloads in one test with scenarios, exec, tags and startTime.',
    keywords=['scenarios', 'exec', 'startTime', 'gracefulStop', '--scenario'],
    recap='<p>A scenario is a named group of users with its own executor, function, schedule and tags. Several scenarios run together in one test and model a real mix of traffic.</p>',
    added='2026-12-03')
