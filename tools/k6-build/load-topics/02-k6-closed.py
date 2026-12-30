# Load modelling 7.2: closed model executors. Facts from the Grafana k6 documentation (using-k6/scenarios/executors:
# shared-iterations vus 1, iterations 1, maxDuration 10m; per-vu-iterations the same defaults; constant-vus vus 1 and
# a required duration; ramping-vus startVUs 1, stages required, gracefulRampDown 30s; the note that a specific VU
# cannot be mapped to a specific iteration; concepts/open-vs-closed; k6-options: vus and duration map to constant-vus,
# vus and iterations to shared-iterations, stages to ramping-vus), checked December 2026. Real k6 v2.4.0 runs.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, challenge

K = Kit()

K.lesson('idea', 'Closed model: a fixed group of users', f'''
<h3>The club with ten chairs</h3>
<p>There is a club for board games. In the room there are exactly ten chairs. When all are taken, nobody else gets in. Only when somebody gets up can the next one sit down. Outside there may be a queue of three people or three hundred, inside there are always ten.</p>
<p>On a good evening a game takes half an hour. Then in one hour 20 people have played. On another evening everybody is playing a complicated game that takes two hours. Then it is only 5 per hour. Nobody has changed the number of chairs. The number of players per hour has become smaller by itself, because each one takes longer.</p>
<p>In load testing this is called a closed model. &ldquo;Closed&rdquo; because the group is closed. A fixed number of virtual users, and nobody new comes. Each one begins his next round only when he has finished the last one.</p>
<h3>The consequence that you have to know</h3>
<p>Now think about what happens when the server becomes slower. Each user waits longer for his answer. While he is waiting he does nothing else. So he makes fewer requests. All of them together make fewer requests. So the server gets less work, precisely when it is in trouble.</p>
<p>This is as if a doctor had a patient who says, &ldquo;It hurts,&rdquo; and then stops pressing. In real life nobody stops. In real life the people outside in the queue do not know that it is slow inside. They keep coming.</p>
<p>This does not mean that this model is wrong. It is right if the group in reality is a closed one too. In a call centre there are 200 people with 200 headsets. If the system is slow, they wait, and nobody else comes through the door. A test with 200 fixed users is an exact picture of this. For a public website it is not, and for this there is the next chapter.</p>
{fx('Throughput in a closed model', eq('iterations per second = VUs ÷ iteration time'), 'Iteration time is the requests plus any sleep. Ten VUs with a 2 second iteration make about 5 iterations per second.', key=True)}
<h3>Calculating with chairs</h3>
<p>The formula is Little&rsquo;s law, only turned round. How many rounds per second are finished? The number of users divided by the time for one round. Ten users, two seconds per round, so five per second. The time for one round includes everything: the requests and the pauses.</p>
<p>Do it backwards too, since you will need this more often. &ldquo;I need 50 rounds per second, and one round takes 3 seconds. How many users?&rdquo; 50 × 3 = 150.</p>
{viz('k6exec')}
<h3>Playing with the plan</h3>
<p>The animation can do more than you need now. Stay with constant-vus and look at the first setting: 10 users, 30 seconds, one round takes one second. This gives 300 rounds, 10 per second. Now set the time for one round to 2 seconds. How many are there now? First calculate, then press Play. 150. The line with the busy users has not moved at all. The bars with the rounds have become half as high. This is the board game club on the evening with the complicated game.</p>
<p>There are four ways to run a closed group. They only differ in when it is over and in whether the number of chairs changes. We will go through them one after the other.</p>
{note('Try the slider "One iteration takes" with constant-vus. Make it slower and watch the bars shrink. The test quietly sends less load, which is the main weakness of a closed model.', 'tip')}
''', kw=['closed model', 'VU based executors', 'iterations per second', 'throughput formula'])

K.lesson('shared', 'shared-iterations: a pile of work shared by all', f'''
<h3>30 worksheets on the desk</h3>
<p>A teacher puts a pile of 30 worksheets on the desk in front. &ldquo;The five of you, please work until the pile is empty. When you are finished with one, fetch the next.&rdquo; Nobody says who has to do how many. Meera is quick and fetches a new one every two minutes. Jonas thinks about each one for a long time. In the end Meera has done nine and Jonas three. This does not matter to the teacher. He wanted the pile to be empty.</p>
<p>This is shared-iterations. You say how many rounds there are altogether, and how many users are working on it. Whoever is free takes the next one.</p>
{k6('ex-shared', 'Eight iterations shared by two VUs with different speeds', """
import http from 'k6/http';
import { sleep } from 'k6';
import exec from 'k6/execution';

export const options = {
  scenarios: {
    worksheets: {
      executor: 'shared-iterations',
      vus: 2,
      iterations: 8,                                 ## 8 in total, not per VU
      maxDuration: '30s',                            ## give up after 30 s (default 10m)
    },
  },
};

export default function () {
  http.get('http://localhost:3333/api/menu');
  sleep(exec.vu.idInTest === 1 ? 0.2 : 0.6);         ## VU 1 is fast, VU 2 is slow
  console.log(`VU ${exec.vu.idInTest} did iteration ${exec.scenario.iterationInTest}`);
}
""", expect='8/8 shared iters', why='Count the lines: the fast VU 1 finishes about three times as many iterations as VU 2. The total is still exactly 8.')}
<h3>Who did how many</h3>
<p>In the script there are eight sheets and two users. User 1 pauses for 0.2 seconds, user 2 for 0.6. Count the lines in the output. User 1 did numbers 0, 2, 3, 5, 6 and 7, so six. User 2 did numbers 1 and 4, two. Six to two, exactly three to one, just as with the pauses. And together exactly eight.</p>
<p>Look at the numbers as well. Each is there once and none is missing. exec.scenario.iterationInTest is the number on the sheet. If you have a list with 8 rows and each is to be used exactly once, this is the right way: 8 rounds, and each takes the row with its number.</p>
<h3>When this is the right plan</h3>
<p>If there is a fixed amount of work and you want it to be over. For example, you need 1,000 customers in the test database before the real test begins. Or you want to look at each of the 500 pages of your website once to see which ones are broken. You do not want to do this for ten minutes, you want to do it until you are finished.</p>
<p>For measuring performance it is less suitable. You cannot say in advance how long it will take. And towards the end some have already finished while others are still working on the last sheet, so the load tails off.</p>
<p>maxDuration is the safety net. If a worksheet cannot be solved, the class would sit there until the evening. After 10 minutes, if you do not say otherwise, the bell rings, no matter how many are left. If it says in the report &ldquo;6/8&rdquo;, it was the bell and not the end of the pile.</p>
''', kw=['shared-iterations', 'maxDuration', 'fixed amount of work', 'uneven distribution'])

K.lesson('pervu', 'per-vu-iterations: each user does the same amount', f'''
<h3>Everybody has their own pile</h3>
<p>The next day the teacher does it differently. Each child gets their own pile with four sheets, with their name on it. Meera is finished after eight minutes and looks out of the window. Jonas needs 25. The lesson is over when the last one has finished. Nobody may help anybody else, since the sheets are personal.</p>
<p>This is per-vu-iterations. The number is not for everybody together, it is for each one. With 5 users and 4 rounds that is 20.</p>
{k6('ex-pervu', 'Each VU logs in as its own user and orders twice', """
import http from 'k6/http';
import exec from 'k6/execution';
import { SharedArray } from 'k6/data';

const users = new SharedArray('users', () => ['asha', 'ravi', 'meera']);

export const options = {
  scenarios: {
    regulars: {
      executor: 'per-vu-iterations',
      vus: 3,
      iterations: 2,                                 ## 2 for EACH VU, 6 in total
    },
  },
};

export default function () {
  const name = users[exec.vu.idInTest - 1];          ## VU 1 is asha, VU 2 ravi, VU 3 meera
  const res = http.post('http://localhost:3333/api/login', JSON.stringify({ username: name, password: 'pass123' }),
    { headers: { 'Content-Type': 'application/json' } });
  console.log(`${name} login ${res.status}, iteration ${exec.vu.iterationInScenario + 1} of 2`);
}
""", expect='6/6 iters, 2 per VU')}
<h3>Why this can be important</h3>
<p>In the script there are three users with three names. User 1 is asha, user 2 ravi, user 3 meera. Each does two rounds. In the output each name occurs exactly twice.</p>
<p>Now think about what would have happened with a shared pile. The quickest might have taken four, and one of the three perhaps none. With log-ins for three different people this would be bad: you would believe that you had tested all three, and one never got a turn.</p>
<p>So take this plan if each user has something of their own: an account, a row in a list, a basket. &ldquo;Each of the 50 test customers is to place exactly four orders.&rdquo; Afterwards you can count: there have to be 200 orders in the database, four for each customer. If one has three, you know exactly for whom something went wrong. This is a kind of test in which one can check the result down to the last item, and there are not many of those.</p>
{note('The docs warn that you cannot pin a given iteration number to a given VU. You can pin data to a VU with exec.vu.idInTest, as here, or to an iteration with exec.scenario.iterationInTest. Pick one of the two.', 'warn')}
<h3>The price</h3>
<p>At the end you wait for the slowest. If 49 users have finished after two minutes and one is stuck because its account is broken, then the whole test hangs on this one. The safety net, maxDuration, applies here as well. And while the last one is working, there is hardly any load any more. So here too, do not use it to say something about performance. Use it to say something about completeness.</p>
''', kw=['per-vu-iterations', 'data per VU', 'exec.vu.idInTest', 'SharedArray partition'])

K.lesson('const', 'constant-vus: the same crowd for a set time', f'''
<h3>The restaurant is full until eleven</h3>
<p>A restaurant is full every Friday, 40 seats. As soon as one gets up, the next one sits down. This goes on until eleven o&rsquo;clock. Then nobody else is let in. The question that interests the owner is, &ldquo;How many meals can we manage on such an evening?&rdquo;</p>
<p>This is constant-vus. A fixed number of users, a fixed time, and each does one round after another until the time is up. You have been using this plan since the first script, without knowing its name. If you write only vus and duration, k6 makes exactly this out of it.</p>
{table(['Shortcut in options', 'Becomes this executor'], [
    ['<code>vus</code> and <code>duration</code>', 'constant-vus'],
    ['<code>vus</code> and <code>iterations</code>', 'shared-iterations'],
    ['<code>stages</code>', 'ramping-vus'],
    ['nothing at all', 'shared-iterations with 1 VU and 1 iteration']])}
<h3>The short form and the long form</h3>
<p>The table shows that the short words from the first chapters are abbreviations. They are like nicknames. It is worth knowing the real names, since error messages and reports use them. If it says &ldquo;executor=shared-iterations&rdquo; in a log and you had only written iterations: 10, you now know where that comes from.</p>
<p>As soon as you need two groups, the short form no longer works. Then you write it out in full.</p>
{k6('ex-const', 'The scenario form of vus: 5, duration: 3s', """
import http from 'k6/http';
import { sleep } from 'k6';

export const options = {
  scenarios: {
    lunch_crowd: {
      executor: 'constant-vus',
      vus: 5,
      duration: '3s',                                ## each VU loops until 3 s are over
    },
  },
};

export default function () {
  http.get('http://localhost:3333/api/menu');
  sleep(0.5);                                        ## think time, so one iteration is about 0.5 s
}
""", cut='summary', expect='iterations')}
<h3>Checking the result by hand</h3>
<p>Five users, three seconds, a pause of half a second. One round therefore takes 0.5 seconds plus 9 milliseconds, 0.51. 5 ÷ 0.51 = 9.8 rounds per second. In the report it says 9.808. In three seconds 29.4, and since rounds that have been begun are still finished, 30. In the report it says 30.</p>
<p>Do this small calculation every time. If it does not come out, something is different from what you think. Perhaps an answer took much longer than expected. Perhaps the function ends early because of an error. The report does not say this in so many words. The calculation gives it away.</p>
<h3>For what it is good</h3>
<p>For smoke tests, with 3 users for one minute. For soak tests, with a normal number over eight hours. For a first comparison: today and tomorrow the same number for the same time. It is the simplest plan that says something about performance. Its weakness is the abrupt beginning. All of them start in the same second. For the first few seconds the server gets a wave that would not exist in real life. So leave out the first minute when you look at the curves, or use the next plan.</p>
''', kw=['constant-vus', 'vus and duration shortcut', 'default scenario', 'think time'])

K.lesson('ramp', 'ramping-vus: users arrive and leave in stages', f'''
<h3>How a school yard fills up</h3>
<p>At half past seven there is one child in the school yard. At twenty to eight there are thirty. Shortly before eight 400. Then the bell rings, and within three minutes it is empty. If you draw this as a line, it goes up slowly, stays at the top for a moment and falls steeply.</p>
<p>Hardly anything in the world jumps from 0 to 400. ramping-vus copies this. You describe the line in stages: &ldquo;Within two minutes to 100. Stay there for ten minutes. Within one minute to 0.&rdquo;</p>
{k6('ex-ramp', 'Up to 6 VUs, hold, then down to 0', """
import http from 'k6/http';
import { sleep } from 'k6';

export const options = {
  scenarios: {
    morning: {
      executor: 'ramping-vus',
      startVUs: 0,                                   ## start from nobody (default is 1)
      stages: [
        { duration: '2s', target: 6 },               ## ramp up to 6 VUs over 2 s
        { duration: '2s', target: 6 },               ## hold at 6
        { duration: '1s', target: 0 },               ## ramp down to 0
      ],
      gracefulRampDown: '1s',                        ## leaving VUs may finish for up to 1 s
    },
  },
};

export default function () {
  http.get('http://localhost:3333/api/menu');
  sleep(0.3);
}
""", cut='summary', expect='vus_max')}
<h3>Reading the stages</h3>
<p>In each stage there are two things, a duration and a target. The target is the number at the end of this stage. k6 walks there evenly from the number before it. The second stage has the same target as the first, 6 and again 6. This means &ldquo;stay&rdquo;. Beginners often forget this stage and wonder why the line goes straight down again after it has reached the top.</p>
<p>startVUs: 0 says that it begins with nobody. If you leave this out, it begins with one.</p>
<p>Now calculate how many rounds there will be. This is the area under the line, and you did it once before in the chapter on the types of test. Up: 2 seconds, on average 3 users, makes 6. Top: 2 seconds with 6, makes 12. Down: 1 second, on average 3, makes 3. Together 21 &ldquo;user seconds&rdquo;. One round takes 0.309 seconds. 21 ÷ 0.309 = 68. In the report it says 69. This works with every shape, no matter how strange, and you can use it to work out beforehand how many orders will be in the database at the end.</p>
{deep('why the summary says vus min and max', '<p>The vus line in the summary is a Gauge sampled about once a second, so it shows the lowest and highest VU counts seen. vus_max is the number of VUs k6 created at the start. For ramping-vus that is the highest target in any stage, because k6 creates every VU it may need before the test begins. VU creation can take memory and time, which is why a test with a huge peak uses a lot of memory even in its quiet minutes.</p>')}
<h3>Why the slow rise tells you more</h3>
<p>Suppose that the test goes from 0 to 500 users within ten minutes, and the response time stays at 80 milliseconds for a long time. In the seventh minute it begins to climb. At this moment there were 350 users. So you do not only know, &ldquo;500 is too many.&rdquo; You know, &ldquo;At about 350 it begins.&rdquo; One single test has given you the entire curve. If you had started with 500, you would have had to repeat it with 400, 300 and 350.</p>
<p>But the rise must not be too quick. If it goes up by 50 users per second, then the server has not yet reacted to the last ones when the next ones come. When it begins to groan, you are already 200 further on. As a rule of thumb, give every step of about ten per cent of the load at least 30 seconds.</p>
''', kw=['ramping-vus', 'stages', 'startVUs', 'gracefulRampDown', 'vus_max'])

K.lesson('pick', 'Which closed model executor to choose', f'''
<h3>Four questions, four plans</h3>
<p>Before you look at the table, try to choose for yourself. Which plan fits these four sentences? &ldquo;I have 5,000 rows that have to be put into the system before tomorrow.&rdquo; &ldquo;Each of my 20 test customers is to go through the whole process three times.&rdquo; &ldquo;In our office 80 people work with the program from nine to five.&rdquo; &ldquo;I want to know from how many users on it becomes slow.&rdquo;</p>
{versus('The four closed model executors', ['Executor', 'You set', 'Ends when', 'Best for'], [
    ['shared-iterations', 'vus, iterations', 'all iterations are done (or maxDuration)', 'a fixed amount of work as fast as possible, data seeding'],
    ['per-vu-iterations', 'vus, iterations per VU', 'every VU has done its count', 'each VU with its own data slice'],
    ['constant-vus', 'vus, duration', 'the time is up', 'a steady number of users, smoke and soak tests'],
    ['ramping-vus', 'stages', 'the last stage ends', 'average load, stress, spike shapes based on users']],
    'If what you know about production is a number of users, a closed model fits. If you know requests per second, read the next chapter.')}
<p>The first is the pile on the desk, shared-iterations. The second is everybody&rsquo;s own pile, per-vu-iterations. The third is the full restaurant, constant-vus, perhaps with a slow beginning. The fourth is the school yard, ramping-vus. If you had three of them right, you have understood the chapter.</p>
<h3>Where you stand</h3>
<h3>A second example: four ways to have a fence painted</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A fence has 100 slats, and five friends come to help. How do you divide up the work? There are four ways, and each of them is right for a different day.</p>
<p>The first: &ldquo;There are 100 slats. Whoever has finished one takes the next.&rdquo; Fatima is quick and paints 28. Tom talks a lot and paints 13. After two hours the fence is finished. The total is certain, and the time is as short as possible. Who has done how much is not certain. This is shared-iterations. You take it when only one thing matters: that the work gets done.</p>
<p>The second: &ldquo;Each of you paints 20.&rdquo; Fatima has finished after an hour and lies in the grass. Tom needs three hours, and all the others watch him. It took longer, and everybody did the same. This is per-vu-iterations. You take it when each person has something that belongs to them, for example when each user has their own account, and this account has to go through the same number of steps.</p>
<p>The third: &ldquo;We paint until five o&rsquo;clock.&rdquo; At five the brushes are put down. Perhaps it is 90 slats, perhaps 130. Now the time is certain and the amount is not. This is constant-vus. You take it when you want to know how much is possible in a certain time with a fixed number of people. And when you repeat this next year with better brushes, you can compare: 90 with the old ones, 130 with the new.</p>
<p>The fourth: &ldquo;Two of you begin at two. At three the other three join you. From half past four people gradually go home.&rdquo; This is ramping-vus. You take it when you want to see what happens when there are more and more people. Up to three there is room for everybody at the fence. With five they get in each other&rsquo;s way, and somebody puts their hand on wet paint. You would never have found this out with a constant number.</p>
<p>Now calculate one of them. One slat takes six minutes. With five people for two hours: 5 × 120 ÷ 6 = 100. So with the third way it would also be about 100. And if a slat suddenly takes twelve minutes because the paint has become thick, it is only 50 in the same time. Do you notice what happened? The paint became bad, and the friends did less because of it. They adapted without anybody having told them to. This is what all four of these plans have in common. The slow server slows down its own visitors. If you want people to come who do not take the paint into account, you need the plans of the next chapter.</p>
{ladder(
    '<p>Know that vus plus duration means constant-vus, and read its iterations per second.</p>',
    '<p>Choose between shared-iterations and per-vu-iterations, and write stages for ramping-vus.</p>',
    '<p>Explain why a closed model sends less load when the server slows, and size VUs with VUs = rate × iteration time.</p>',
    '<p>Combine closed and open scenarios in one test, set gracefulStop and gracefulRampDown on purpose, and know when the results lie.</p>')}
{challenge('closed-ch', 'Ramp the cafe', 'Write one ramping-vus scenario named day that starts at 0 VUs, ramps to 4 VUs over 1s, holds 4 for 2s, then ramps to 0 over 1s. Each iteration gets the menu.', """
import http from 'k6/http';

export const options = {
  scenarios: {
    // day: ...
  },
};

export default function () {
  http.get('http://localhost:3333/api/menu');
}
""", [('A scenario named day uses ramping-vus', "(r.options.scenarios.day || {}).executor === 'ramping-vus'"), ('It starts at 0 VUs', "r.options.scenarios.day.startVUs === 0"), ('Three stages', "(r.options.scenarios.day.stages || []).length === 3"), ('Peak of 4 VUs', "r.vusMax === 4"), ('The menu was requested', "r.reqLog.some(x => x.url === '/api/menu')")], """
export const options = {
  scenarios: {
    day: {
      executor: 'ramping-vus',
      startVUs: 0,
      stages: [
        { duration: '1s', target: 4 },
        { duration: '2s', target: 4 },
        { duration: '1s', target: 0 },
      ],
    },
  },
};""")}
<h3>A hint for the exercise</h3>
<p>Three stages: up, stay, down. The most common mistake is to leave out the one in the middle. The second most common is to forget startVUs: 0. Then it begins with one user, and one of the checks notices this. And pay attention to the brackets: the stages are in square brackets, since they are a list, and each one is in braces.</p>
{grow('Use vus and duration.', 'Pick the right closed executor.', 'Know when closed results mislead.')}
<h3>A wrong belief</h3>
<p>&ldquo;With 100 users the server withstood the test, so it can cope with our 100 visitors.&rdquo; Go back to the club with the ten chairs. If it becomes slow, the 100 users in the test make fewer requests. They are considerate without wanting to be. 100 fixed users can therefore look perfectly calm on a server that would long since have collapsed with real, ever new visitors. The report will say, &ldquo;No errors, response time 4 seconds.&rdquo; And real people would have pressed the button again after two seconds, and with that there would have been twice as many. If your visitors come from outside and do not know each other, you need the plan from the next chapter.</p>
''', kw=['choose executor', 'closed executors compared', 'challenge', 'beginner to expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Find a closed group for each of the four plans in your own surroundings. A pile of dirty dishes that three people wash together. A family in which everybody has to tidy up their own room. A car park that is full all day. A cinema that fills up and empties again. Then ask of each what happens if everything suddenly takes twice as long. With the dishes it takes longer until it is over. With the car park fewer cars per hour get in. This is the difference between &ldquo;a fixed amount&rdquo; and &ldquo;a fixed time&rdquo;.</p>
<p>Then set the animation to shared-iterations with 60 rounds and 10 users, and a round takes one second. How long will it take? And how long with 7 users? The second one does not divide evenly, and that is just why it is a good question.</p>
{recap([
    '<b>Closed model</b>: you set VUs, each starts a new iteration after the last ends. Throughput = VUs ÷ iteration time.',
    '<b>shared-iterations</b>: a total shared by all VUs. Defaults vus 1, iterations 1, maxDuration 10m.',
    '<b>per-vu-iterations</b>: the same count for every VU. Total = VUs × iterations.',
    '<b>constant-vus</b>: VUs loop for a duration. vus plus duration in options is this executor.',
    '<b>ramping-vus</b>: stages of targets, startVUs 1, gracefulRampDown 30s. stages in options is this executor.'],
    'Load modelling 7.3: open model executors that start iterations at a rate.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'In a closed model, what do you control directly?', ['Requests per second', 'The number of VUs', 'Response time', 'Bandwidth'], 1, 'Users.', 'Throughput follows from the VUs and iteration time.')
K.quiz('e', 'Which executor does vus: 10, duration: &#39;30s&#39; create?', ['shared-iterations', 'constant-vus', 'ramping-vus', 'constant-arrival-rate'], 1, 'Same users, set time.', 'k6 calls the scenario default.')
K.quiz('e', 'shared-iterations with vus 4 and iterations 20. How many iterations in total?', ['4', '20', '80', '24'], 1, 'Shared.', 'The 20 are split among the 4 VUs.')
K.quiz('m', 'per-vu-iterations with vus 4 and iterations 20. How many in total?', ['20', '24', '80', '5'], 2, 'Each VU.', '4 × 20.')
K.quiz('m', 'What is the default maxDuration of shared-iterations?', ['30s', '1m', '10m', 'none'], 2, 'Ten.', 'The scenario is stopped after it.')
K.quiz('m', 'Which executor do stages in options create?', ['ramping-vus', 'ramping-arrival-rate', 'constant-vus', 'per-vu-iterations'], 0, 'VUs ramp.', 'startVUs defaults to 1.')
K.quiz('m', 'What does gracefulRampDown do?', ['Ramps up slowly', 'Lets an iteration finish when its VU is removed during a ramp down', 'Stops the test', 'Retries requests'], 1, 'Leaving VUs.', 'Default 30s.')
K.quiz('h', 'The server becomes twice as slow during a constant-vus test. What happens to requests per second?', ['They double', 'They stay the same', 'They fall, because each VU waits longer', 'k6 adds VUs'], 2, 'Closed model.', 'This hides the real impact on new users.')
K.quiz('h', 'Why can a ramping-vus test with a peak of 5,000 VUs use a lot of memory at the start?', ['It cannot', 'k6 creates all VUs up to the highest target before the test starts', 'Stages are stored on disk', 'Because of thresholds'], 1, 'vus_max.', 'Each VU is a separate JavaScript runtime.')
K.quiz('x', 'Interview: you need every one of 500 test accounts to place exactly 3 orders. Which executor?', ['constant-vus', 'per-vu-iterations with 500 VUs and 3 iterations, mapping accounts by exec.vu.idInTest', 'shared-iterations with 1500 iterations', 'ramping-arrival-rate'], 1, 'Per VU work.', 'shared-iterations would let fast VUs take more.')

K.calc('e', '10 VUs, each iteration takes 2 s. About how many iterations per second?', '5', 'VUs ÷ iteration time.', ['10 VUs.', '2 s each.', eq('10 ÷ 2 = 5 per second')], check=5)
K.calc('e', 'constant-vus with 5 VUs for 60 s, iteration 0.5 s. About how many iterations?', '600', 'Rate × time.', ['5 ÷ 0.5 = 10 per second.', '60 s.', eq('10 × 60 = 600')], check=600)
K.calc('m', 'per-vu-iterations, 8 VUs, 25 iterations each. Total iterations?', '200', 'Multiply.', ['25 per VU.', '8 VUs.', eq('8 × 25 = 200')], check=200)
K.calc('m', 'shared-iterations, 100 iterations, 4 VUs, each iteration 1 s. About how long does it take?', '25', 'Iterations ÷ (VUs ÷ time).', ['4 VUs finish 4 per second.', '100 ÷ 4.', eq('25 s')], check=25)
K.calc('h', 'You need 50 iterations per second and an iteration takes 1.6 s. How many VUs in a closed model?', '80', 'VUs = rate × time.', ['50 per second.', '× 1.6 s.', eq('80 VUs')], check=80)
K.calc('h', 'With 80 VUs the server slows so an iteration takes 4 s. What is the new rate?', '20', 'VUs ÷ time.', ['80 VUs.', '4 s each.', eq('80 ÷ 4 = 20 per second, down from 50')], check=20)

K.must('Closed model', 'You set VUs. Throughput = VUs ÷ iteration time, so it falls when the server slows down.')
K.must('shared-iterations', 'Total iterations shared by all VUs. Defaults vus 1, iterations 1, maxDuration 10m.')
K.must('per-vu-iterations', 'Each VU does the same count. Total = VUs × iterations. Good for data per VU.')
K.must('constant-vus', 'VUs loop for a duration. vus plus duration in options creates it.')
K.must('ramping-vus', 'stages of targets, startVUs 1, gracefulRampDown 30s. stages in options creates it.')

T = K.topic(
    slug='k6-closed', topic='k6-closed', step=(7, 'Scenarios and executors', 'k6-s7', 'Model real traffic with scenarios and pick the right executor for closed and open workloads.', 'Intermediate'),
    title='Closed model executors: VU based load', short='Closed executors', badge='7.2', minutes=45,
    lead='The four executors that control the number of virtual users: shared-iterations, per-vu-iterations, constant-vus and ramping-vus, how each hands out work, their defaults, and why a closed model sends less load when the server slows down.',
    desc='k6 executors, closed model, shared-iterations, per-vu-iterations, constant-vus, ramping-vus, stages, startVUs, gracefulRampDown, maxDuration, VU based load',
    summary='Closed model executors that control VUs, with their defaults and use cases.',
    keywords=['shared-iterations', 'per-vu-iterations', 'constant-vus', 'ramping-vus', 'closed model'],
    recap='<p>Closed model executors fix the number of VUs. Each VU starts a new iteration only after the last one, so throughput depends on how fast the server answers.</p>',
    added='2026-12-03')
