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
{talk('In Foundations 1.2 you met the test types: smoke, average load, stress, spike, soak and breakpoint. Now you write them. The good news is that the script does not change. Only the shape of the load changes, and in k6 that shape is a list of stages or an executor. Keep the user journey in one file and put each profile in its own scenario or config, so the same journey runs as a smoke test on every commit and as a stress test before a big sale.')}
{viz('k6stages')}
{fx('Length of a stages profile', eq('test length = sum of stage durations + graceful stop'), 'VU seconds, the area under the line, tell you how much work the profile asks for.', key=True)}
''', kw=['load profile', 'test types in k6', 'stages', 'same script different shape'])

K.lesson('smoke', 'Smoke test: does it work at all', f'''
{talk('A smoke test is a tiny run, like switching on a new fan before summer to check it spins. The docs suggest 2 to 5 VUs for 30 seconds to 3 minutes, or just a few iterations. It checks that the script is right and the system answers correctly before you spend time on a bigger test. Run it on every change.')}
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
''', kw=['smoke test', 'smoke test k6', 'few VUs', 'every commit'])

K.lesson('average', 'Average load: a normal busy day', f'''
{talk('An average load test copies a normal day at its usual busy level. The docs give three rules. Ramp up over about 5 to 15 percent of the test. Hold the plateau at least five times longer than the ramp up. Ramp down in about the same time as the ramp up. A real run would be minutes long, for example 5 minutes up, 30 minutes at 100 users, 5 minutes down. Below, the same shape runs in seconds so you can see it.')}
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
{note('You can also give stages on the command line with -s or --stage, for example k6 run -s 5m:100 -s 30m:100 -s 5m:0 script.js. Flags win over the script, so one script can be run with any shape.', 'tip')}
''', kw=['average load test', 'ramp up', 'plateau', 'ramp down', '-s flag'])

K.lesson('stress', 'Stress and spike: more than normal, and suddenly', f'''
{talk('A stress test asks what happens on the busiest day of the year, like the last day to file income tax. The load goes above average, often 50 to 100 percent higher, though the docs say there is no fixed number, and the ramps are longer. A spike test asks what happens when a famous singer’s concert tickets open. The load jumps very fast to a very high level, stays a short time or not at all, and drops. Both are only a change of stages.')}
{table(['Type', 'Example stages from the docs', 'What you learn'], [
    ['Stress', '10m to 200, 30m at 200, 5m to 0', 'how the system behaves above normal load'],
    ['Spike', '2m to 2000, 1m to 0', 'whether it survives a sudden rush and recovers'],
    ['Soak', '5m to 100, 8h at 100, 5m to 0', 'memory leaks and slow drift over hours (3, 4, 8, 12, 24, 48 to 72)'],
    ['Breakpoint', '2h to 20000, no plateau', 'where it finally breaks, best with ramping-arrival-rate']])}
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
''', kw=['stress test', 'spike test', 'soak test', 'breakpoint test', 'stages examples'])

K.lesson('break', 'Breakpoint: find the limit, then stop', f'''
{talk('A breakpoint test keeps raising the load until something gives way. The docs recommend ramping-arrival-rate because it keeps raising requests per second even as the system slows. Add abortOnFail so the test stops as soon as the limit is clear, which protects shared environments and saves time. Never run this against production without a plan agreed by the team.')}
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
''', kw=['breakpoint test', 'capacity limit', 'abortOnFail', 'ramping-arrival-rate'])

K.lesson('config', 'Keeping several profiles in one project', f'''
{talk('Teams usually keep one journey and switch the profile from outside. One easy way is an environment variable that picks the stages. Another is several scenarios with --scenario. A third is one JSON config file per profile used with --config. All three keep the journey in one place.')}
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
{conf('stress.json, used with k6 run --config stress.json journey.js', """
{
  "stages": [
    { "duration": "10m", "target": 200 },
    { "duration": "30m", "target": 200 },
    { "duration": "5m", "target": 0 }
  ],
  "thresholds": { "http_req_duration": ["p(95)<500"] }
}""", 'json')}
{note('Remember the order from Getting started 4.2: a config file is weaker than the script options, so leave stages out of the script when you use a config file for them.', 'warn')}
''', kw=['profiles per environment', '__ENV PROFILE', '--config profile', 'one journey many profiles'])

K.lesson('levels', 'From beginner to expert', f'''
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
{grow('Write a smoke and a load test.', 'Shape every test type.', 'Plan a full test calendar from one journey.')}
''', kw=['beginner to expert', 'challenge', 'test plan'])

K.lesson('recap', 'Chapter summary', f'''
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
