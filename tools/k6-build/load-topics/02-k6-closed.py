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
{talk('Picture a board game club with exactly ten chairs. A new player can sit only when someone stands up. The number of players at the table never grows, however long the queue outside. That is a closed model. In k6, a closed model executor controls the number of VUs, and each VU starts its next iteration only when the last one has finished. If the server slows down, every VU waits longer, so fewer iterations happen. Four executors work this way: shared-iterations, per-vu-iterations, constant-vus and ramping-vus.')}
{fx('Throughput in a closed model', eq('iterations per second = VUs ÷ iteration time'), 'Iteration time is the requests plus any sleep. Ten VUs with a 2 second iteration make about 5 iterations per second.', key=True)}
{viz('k6exec')}
{note('Try the slider "One iteration takes" with constant-vus. Make it slower and watch the bars shrink. The test quietly sends less load, which is the main weakness of a closed model.', 'tip')}
''', kw=['closed model', 'VU based executors', 'iterations per second', 'throughput formula'])

K.lesson('shared', 'shared-iterations: a pile of work shared by all', f'''
{talk('A teacher puts 30 worksheets on the desk and says: five of you, finish them all. The fast students take more sheets. That is shared-iterations. You give a total number of iterations and a number of VUs. Any free VU takes the next iteration. The test ends when all are done or when maxDuration, 10 minutes by default, runs out. Use it when you need a fixed amount of work done, for example to load 1,000 records, and do not care which VU does each one.')}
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
''', kw=['shared-iterations', 'maxDuration', 'fixed amount of work', 'uneven distribution'])

K.lesson('pervu', 'per-vu-iterations: each user does the same amount', f'''
{talk('Now each student gets their own stack of 4 worksheets. Everyone does exactly 4, and the class waits for the slowest. That is per-vu-iterations. It is useful when every VU has its own slice of test data, for example VU 3 logs in as the third user and places exactly 4 orders. The total is VUs times iterations.')}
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
{note('The docs warn that you cannot pin a given iteration number to a given VU. You can pin data to a VU with exec.vu.idInTest, as here, or to an iteration with exec.scenario.iterationInTest. Pick one of the two.', 'warn')}
''', kw=['per-vu-iterations', 'data per VU', 'exec.vu.idInTest', 'SharedArray partition'])

K.lesson('const', 'constant-vus: the same crowd for a set time', f'''
{talk('constant-vus is the executor you have already been using. When you write vus: 10 and duration: 30s at the top of options, k6 quietly makes a constant-vus scenario called default. Each VU loops as fast as its iterations allow until the time is up. It is the simplest way to say: hold this many users for this long.')}
{table(['Shortcut in options', 'Becomes this executor'], [
    ['<code>vus</code> and <code>duration</code>', 'constant-vus'],
    ['<code>vus</code> and <code>iterations</code>', 'shared-iterations'],
    ['<code>stages</code>', 'ramping-vus'],
    ['nothing at all', 'shared-iterations with 1 VU and 1 iteration']])}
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
<p>Check the formula with this real run. 5 VUs with an iteration of about 0.51 s give about 9.8 iterations per second, and over 3 seconds that is about 30 iterations, which is what the summary shows.</p>
''', kw=['constant-vus', 'vus and duration shortcut', 'default scenario', 'think time'])

K.lesson('ramp', 'ramping-vus: users arrive and leave in stages', f'''
{talk('Real traffic rises in the morning and falls at night. ramping-vus changes the number of VUs over time through a list of stages. Each stage says: move to this many VUs over this much time. It starts from startVUs, which is 1 by default. When VUs are taken away, gracefulRampDown, 30 seconds by default, lets their current iteration finish first. Writing stages at the top of options is the shortcut for this executor.')}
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
{deep('why the summary says vus min and max', '<p>The vus line in the summary is a Gauge sampled about once a second, so it shows the lowest and highest VU counts seen. vus_max is the number of VUs k6 created at the start. For ramping-vus that is the highest target in any stage, because k6 creates every VU it may need before the test begins. VU creation can take memory and time, which is why a test with a huge peak uses a lot of memory even in its quiet minutes.</p>')}
''', kw=['ramping-vus', 'stages', 'startVUs', 'gracefulRampDown', 'vus_max'])

K.lesson('pick', 'Which closed model executor to choose', f'''
{versus('The four closed model executors', ['Executor', 'You set', 'Ends when', 'Best for'], [
    ['shared-iterations', 'vus, iterations', 'all iterations are done (or maxDuration)', 'a fixed amount of work as fast as possible, data seeding'],
    ['per-vu-iterations', 'vus, iterations per VU', 'every VU has done its count', 'each VU with its own data slice'],
    ['constant-vus', 'vus, duration', 'the time is up', 'a steady number of users, smoke and soak tests'],
    ['ramping-vus', 'stages', 'the last stage ends', 'average load, stress, spike shapes based on users']],
    'If what you know about production is a number of users, a closed model fits. If you know requests per second, read the next chapter.')}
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
{grow('Use vus and duration.', 'Pick the right closed executor.', 'Know when closed results mislead.')}
''', kw=['choose executor', 'closed executors compared', 'challenge', 'beginner to expert'])

K.lesson('recap', 'Chapter summary', f'''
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
