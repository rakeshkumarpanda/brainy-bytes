# Requests and options 4.2: options and configuration. Facts from the Grafana k6 documentation (using-k6/k6-options/
# how-to for the order of precedence: defaults, --config file, script options, environment variables, command line
# flags, and k6-options/reference for names, environment variables and defaults), using-k6/environment-variables for
# __ENV and -e, and k6 v2.4.0 itself (k6 run --help: default config path ~/.config/k6/config.json and user agent
# Grafana k6/2.4.0, k6 inspect --execution-requirements). The precedence results on this page are real runs.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, term, conf, challenge

K = Kit()

SHOW = """import http from 'k6/http';
import exec from 'k6/execution';

export const options = { vus: 10, iterations: 20 };              ## what the script asks for

export default function () {
  const res = http.get('http://localhost:3333/api/health');
  if (exec.scenario.iterationInTest === 0) {                        ## print once, from the very first iteration
    const s = exec.test.options.scenarios.default;                  ## the options k6 really used
    console.log(`vus=${s.vus} iterations=${s.iterations} user agent=${res.request.headers['User-Agent']}`);
  }
}
"""

K.lesson('where', 'Five places to set an option', f'''
{talk('Options are the settings of a test: how many VUs, for how long, which thresholds, which user agent. You can write them in five places, the way a family dinner plan can come from the usual habit, a note on the fridge, the recipe, a phone call from mum, or what dad says at the door. When two places disagree, the stronger one wins. From weakest to strongest: the k6 default, a config file given with --config, the options in the script, an environment variable such as K6_VUS, and a flag on the command line.')}
{viz('k6opts')}
{table(['Place', 'Example', 'Good for'], [
    ['1. Default', 'vus is 1, timeout 60s, user agent Grafana k6/2.4.0', 'Nothing to do'],
    ['2. Config file', '<code>k6 run --config options.json script.js</code>', 'Shared settings for a team, for example hosts or user agent'],
    ['3. Script options', '<code>export const options = {{ vus: 10 }}</code>', 'The main place, kept in Git with the script'],
    ['4. Environment variable', '<code>K6_VUS=4 k6 run script.js</code>', 'CI pipelines, Docker, secrets kept out of code'],
    ['5. Command line flag', '<code>k6 run --vus 2 script.js</code>', 'Quick one off changes']])}
''', kw=['k6 options', 'order of precedence', 'config file', 'environment variables', 'command line flags', 'which option wins'])

K.lesson('proof', 'Proving the order with real runs', f'''
{talk('Here is one script, run four times. The script asks for 10 VUs. Then we add an environment variable, then also a flag, then a config file. The script prints the options k6 really used, which it reads from the k6/execution module, and the user agent header the request carried.')}
{k6('opt-script', 'Run 1: only the script', SHOW, cut='log', expect='vus=10')}
{k6('opt-env', 'Run 2: the environment variable K6_VUS=4 beats the script', SHOW.replace('## what the script asks for', '## still says 10'), env={'K6_VUS': '4'}, cut='log', expect='vus=4')}
{k6('opt-cli', 'Run 3: the flag --vus 2 beats the environment variable', SHOW.replace('## what the script asks for', '## still says 10 '), env={'K6_VUS': '4'}, args='--vus 2', cut='log', expect='vus=2')}
{k6('opt-config', 'Run 4: a config file loses to the script for vus, but fills in what the script leaves out', SHOW.replace('## what the script asks for', '## vus here beats vus in the file'), files={'options.json': '{ "vus": 3, "userAgent": "BytesCafeTester/1.0" }'}, args='--config options.json', cut='log', expect='BytesCafeTester')}
{note('Run 4 shows the subtle part. The file said vus 3, but the script said 10, so 10 won. The file also set userAgent, which the script never mentions, so the file value was used. Each option is decided on its own.', 'tip')}
''', kw=['K6_VUS', '--vus', '--config', 'options.json', 'userAgent', 'k6/execution', 'exec.test.options'])

K.lesson('env', 'Your own variables with __ENV and -e', f'''
{talk('Besides k6 options, you often want your own settings, such as which server to test. The same script should hit the test server today and the staging server tomorrow without editing the code. k6 puts environment variables into the __ENV object. Pass them with -e NAME=value on the command line, or set them in the shell. Always give a sensible default with ||, so the script still runs when the variable is missing.')}
{k6('opt-base', 'One script, any server', """
import http from 'k6/http';

const BASE = __ENV.BASE_URL || 'http://localhost:3333';             ## the value from -e, or a default
const VEG = __ENV.VEG_ONLY === 'true';                              ## environment values are always text

export const options = { iterations: 1 };

export default function () {
  const res = http.get(`${BASE}/api/menu${VEG ? '?veg=true' : ''}`);
  console.log(`testing ${BASE}, veg only ${VEG}, ${res.json('#')} dishes`);
}
""", env={'BASE_URL': 'http://localhost:3333', 'VEG_ONLY': 'true'}, cut='log', expect='veg only true')}
{table(['How you set it', 'Example'], [
    ['Flag (any system)', '<code>k6 run -e BASE_URL=https://staging.example.com script.js</code>'],
    ['Linux or macOS shell', '<code>BASE_URL=https://staging.example.com k6 run script.js</code>'],
    ['Windows PowerShell', '<code>$env:BASE_URL="https://staging.example.com"</code>, then <code>k6 run script.js</code>'],
    ['Windows cmd', '<code>set "BASE_URL=https://staging.example.com" &amp;&amp; k6 run script.js</code>'],
    ['Docker', '<code>docker run --rm -i -e BASE_URL=... grafana/k6 run - &lt;script.js</code>']])}
{note('Never write passwords or API keys in the script. Read them from __ENV, or from the secrets source feature (--secret-source), so they stay out of Git. The Scripting section covers secrets.', 'warn')}
''', kw=['__ENV', '-e flag', 'environment variables', 'BASE_URL', 'staging', 'default value', 'secrets'])

K.lesson('common', 'The options you will use most', f'''
{talk('k6 has dozens of options, but a small set covers most tests. Each one has the same name in the script, an environment variable that starts with K6_, and usually a flag. Here are the ones worth knowing by heart.')}
{table(['Script option', 'Environment variable', 'Flag', 'Default', 'What it does'], [
    ['<code>vus</code>', 'K6_VUS', '<code>-u</code>', '1', 'Number of VUs'],
    ['<code>duration</code>', 'K6_DURATION', '<code>-d</code>', 'none', 'Length of the test'],
    ['<code>iterations</code>', 'K6_ITERATIONS', '<code>-i</code>', '1 when nothing else is set', 'Total iterations shared by the VUs'],
    ['<code>stages</code>', 'K6_STAGES', '<code>-s</code>', 'none', 'Ramp VUs up and down'],
    ['<code>scenarios</code>', 'none', '<code>--scenario</code> picks some by name', 'none', 'Several workloads with executors'],
    ['<code>thresholds</code>', 'none', '<code>--no-thresholds</code> turns them off', 'none', 'Pass or fail rules'],
    ['<code>userAgent</code>', 'K6_USER_AGENT', '<code>--user-agent</code>', 'Grafana k6/2.4.0', 'The User-Agent header'],
    ['<code>insecureSkipTLSVerify</code>', 'K6_INSECURE_SKIP_TLS_VERIFY', '<code>--insecure-skip-tls-verify</code>', 'false', 'Accept self signed certificates, test systems only'],
    ['<code>noConnectionReuse</code>', 'K6_NO_CONNECTION_REUSE', '<code>--no-connection-reuse</code>', 'false', 'New connection for every request'],
    ['<code>discardResponseBodies</code>', 'K6_DISCARD_RESPONSE_BODIES', '<code>--discard-response-bodies</code>', 'false', 'Do not keep bodies, saves memory'],
    ['<code>summaryTrendStats</code>', 'K6_SUMMARY_TREND_STATS', '<code>--summary-trend-stats</code>', 'avg, min, med, max, p(90), p(95)', 'Which numbers the summary shows'],
    ['<code>hosts</code>', 'none', 'none', 'none', 'Point a host name at another IP, like a hosts file'],
    ['<code>setupTimeout</code>', 'K6_SETUP_TIMEOUT', 'none', '60s', 'Time allowed for setup()']])}
{k6('opt-stats', 'Show p(99) in the summary with summaryTrendStats', """
import http from 'k6/http';

export const options = {
  vus: 3,
  duration: '3s',
  summaryTrendStats: ['avg', 'p(50)', 'p(95)', 'p(99)', 'max'],   ## choose the columns of trend lines
};

export default function () {
  http.get('http://localhost:3333/api/menu');
}
""", cut='summary', expect='p(99)')}
''', kw=['common options', 'summaryTrendStats', 'userAgent', 'insecureSkipTLSVerify', 'discardResponseBodies', 'hosts option', 'K6_ variables'])

K.lesson('inspect', 'See the final options before you run', f'''
{talk('Before a big test, it is wise to check what k6 will actually do. k6 inspect reads the script without running it and prints the options as JSON. With --execution-requirements it also works out the scenarios, the maximum number of VUs and the total time, after applying environment variables. This is a cheap way to catch a typo such as duration: 30 (thirty milliseconds, not seconds) before it wastes an hour.')}
{term('Terminal: the script has vus 3 and duration 10s, K6_VUS is set to 5 (real k6 v2.4.0 output, shortened)', '''K6_VUS=5 k6 inspect --execution-requirements script.js''', '''{
  "vus": 5,
  "duration": "10s",
  "scenarios": {
    "default": {
      "executor": "constant-vus",
      "vus": 5,
      ...
  "totalDuration": "40s",
  "maxVUs": 5
}''')}
{steps('More helpers', [
    '<code>k6 archive script.js</code> packs the script, its imports and its data files into archive.tar, so the exact same test can run on another machine with <code>k6 run archive.tar</code>.',
    '<code>k6 run --once script.js</code> runs one VU for one iteration, the quickest check that the script works.',
    'The default config file lives at <code>~/.config/k6/config.json</code> on Linux. k6 v2.1 and newer save it readable only by you, because it can hold a cloud token.',
    '<code>k6 run --scenario checkout script.js</code> (v2.3 and newer) runs only the scenario called checkout.'])}
{conf('options.json for a team (used with --config)', """{
  "userAgent": "BytesCafeTester/1.0",
  "hosts": { "cafe.test": "127.0.0.1" },
  "summaryTrendStats": ["avg", "p(90)", "p(95)", "p(99)", "max"],
  "noConnectionReuse": false
}""", 'json')}
''', kw=['k6 inspect', 'execution requirements', 'k6 archive', 'config.json', '--scenario', '--once'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Good teams keep options in the script, environment specific values in variables, and one off changes on the command line.')}
{ladder(
    '<p>Set vus and duration in the script and change them with flags.</p>',
    '<p>Know the five places and their order, use __ENV with defaults, read the options back with k6 inspect.</p>',
    '<p>Keep secrets out of scripts, use summaryTrendStats and discardResponseBodies, share a config file.</p>',
    '<p>Build one script that runs smoke, load and stress profiles chosen by an environment variable, archived for repeatable runs.</p>')}
{challenge('opt-ch', 'Pick the profile with an environment variable', 'Make the script choose its options from __ENV.PROFILE. When PROFILE is smoke (the default), use 2 VUs for 3 seconds. When it is load, use 8 VUs for 5 seconds. Then type -e PROFILE=load in the flags box and run it.', """
import http from 'k6/http';
import { sleep } from 'k6';

// build the two profiles here and pick one with __ENV.PROFILE

export const options = { vus: 1, duration: '1s' };

export default function () {
  http.get('http://localhost:3333/api/menu');
  sleep(0.5);
}
""", [('Run with -e PROFILE=load', "/PROFILE=load/.test(args || '')"), ('8 VUs were used', 'r.vusMax === 8'), ('About 5 seconds long', 'r.end >= 4.5 && r.end <= 6'), ('The script reads __ENV.PROFILE', "src.includes('__ENV.PROFILE')")], """
const PROFILES = {
  smoke: { vus: 2, duration: '3s' },
  load: { vus: 8, duration: '5s' },
};

export const options = PROFILES[__ENV.PROFILE || 'smoke'];

// run it with:  k6 run -e PROFILE=load script.js""")}
{grow('Set options.', 'Know which one wins.', 'Design configurable test suites.')}
''', kw=['beginner to expert', 'challenge', 'profiles'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Order</b>: default, then --config file, then script options, then K6_ environment variables, then command line flags. The flag wins.',
    '<b>Per option</b>: each option is decided on its own, so a config file can fill gaps the script leaves.',
    '<b>Your own values</b>: __ENV.NAME, set with -e NAME=value or the shell, always with a default.',
    '<b>Must know</b>: vus, duration, iterations, stages, scenarios, thresholds, userAgent, summaryTrendStats, discardResponseBodies.',
    '<b>Check first</b>: k6 inspect --execution-requirements, k6 run --once, and k6 archive for repeatable runs.'],
    'Scripting 5.1: checks and assertions, the yes or no questions of a test.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which place has the highest priority for an option?', ['The script', 'A config file', 'A command line flag', 'The default'], 2, 'Typed last.', 'Flags beat everything else.')
K.quiz('e', 'Where is the best everyday place for options?', ['Only flags', 'The options object in the script, kept in Git', 'A sticky note', 'The default'], 1, 'Version control.', 'Flags are for quick changes.')
K.quiz('e', 'How does a script read -e BASE_URL=...?', ['process.env.BASE_URL', '__ENV.BASE_URL', 'env(BASE_URL)', 'options.BASE_URL'], 1, 'Two underscores.', 'k6 is not Node.js, so there is no process.env.')
K.quiz('m', 'The script says vus 10 and you run K6_VUS=4 k6 run script.js. How many VUs?', ['10', '4', '14', '1'], 1, 'Environment beats script.', 'A --vus flag would beat both.')
K.quiz('m', 'A config file sets vus 3 and userAgent X. The script sets vus 10 only. What runs?', ['3 VUs, agent X', '10 VUs, agent X', '10 VUs, default agent', '3 VUs, default agent'], 1, 'Each option alone.', 'The file fills the gap.')
K.quiz('m', 'What is the default user agent of k6 v2.4.0?', ['Mozilla/5.0', 'Grafana k6/2.4.0', 'k6-runner', 'curl/8.0'], 1, 'Says k6.', 'Change it with userAgent.')
K.quiz('m', 'Environment variable values in __ENV are always', ['numbers', 'text (strings)', 'booleans', 'JSON'], 1, 'Text.', "Compare with === 'true' or convert with Number().")
K.quiz('h', 'Which command shows maxVUs and totalDuration without running the test?', ['k6 run --dry', 'k6 inspect --execution-requirements', 'k6 plan', 'k6 status'], 1, 'Inspect.', 'It applies environment variables too.')
K.quiz('h', 'What does k6 archive create?', ['A zip of results', 'archive.tar with the script, imports and files, runnable elsewhere', 'A Docker image', 'A report'], 1, 'Pack the test.', 'Run it with k6 run archive.tar.')
K.quiz('h', 'Why is duration: 30 (a number) risky?', ['It is 30 minutes', 'A bare number is read as milliseconds, so 30 ms', 'It is not allowed', 'It means 30 VUs'], 1, 'Units.', "Write '30s'.")
K.quiz('x', 'Interview: how do you run one k6 script against dev, staging and pre production safely?', ['Copy the script three times', 'Read the base URL and credentials from __ENV with safe defaults, pass them per environment from CI, keep secrets out of Git', 'Edit the script each time', 'Use only production'], 1, 'Configuration, not copies.', 'Profiles can come from __ENV too.')

K.calc('e', 'Five places can set an option. The flag is the strongest. How many places are weaker than the flag?', '4', 'All but one.', ['5 places.', 'Minus the flag.', eq('4')], check=4)
K.calc('e', 'A script sets vus 10, K6_VUS=4 is set and the flag --vus 2 is given. How many VUs run?', '2', 'Strongest wins.', ['Script 10.', 'Env 4, beats script.', eq('Flag 2 wins')], check=2)
K.calc('m', 'With vus 3, duration 10s and the default gracefulStop of 30s, what totalDuration does k6 inspect print (seconds)?', '40', 'Add gracefulStop.', ['10 s of test.', '30 s gracefulStop.', eq('40 s')], check=40)
K.calc('m', 'discardResponseBodies saves a 24 KB body per request. How many MB are saved over 50,000 requests? Use 1 MB = 1000 KB.', '1200', 'Multiply then divide.', ['24 × 50,000 = 1,200,000 KB.', '÷ 1000.', eq('1,200 MB')], check=1200)
K.calc('h', 'A test is 8 VUs for 5 s, each iteration 0.5 s. How many iterations (profile load in the challenge)?', '80', 'VUs × seconds ÷ iteration time.', ['5 ÷ 0.5 = 10 per VU.', '8 VUs.', eq('80 iterations')], check=80)
K.calc('h', 'Someone writes duration: 30 meaning seconds. k6 reads 30 ms. How many times shorter than intended?', '1000', 'Seconds to milliseconds.', ['30 s = 30,000 ms.', '30,000 ÷ 30.', eq('1,000 times shorter')], check=1000)

K.must('Order of precedence', 'default, --config file, script options, K6_ environment variables, command line flags (strongest).')
K.must('Per option', 'Each option is resolved separately. A config file fills options the script does not set.')
K.must('__ENV', 'k6 run -e BASE_URL=... script.js, read with __ENV.BASE_URL || default. Values are text.')
K.must('Common options', 'vus, duration, iterations, stages, scenarios, thresholds, userAgent, summaryTrendStats, discardResponseBodies, setupTimeout.')
K.must('Check before running', 'k6 inspect --execution-requirements, k6 run --once, k6 archive.')

T = K.topic(
    slug='k6-options', topic='k6-options', step=(4, 'Requests and options', 'k6-s4', 'HTTP requests and every way to configure a test.', 'Beginner'),
    title='Options and configuration: which setting wins', short='Options and config', badge='4.2', minutes=40,
    lead='The five places to set k6 options and the order in which they win, proved with real runs, your own settings with __ENV and -e, the options you will use most, and k6 inspect and k6 archive for checking and sharing a test.',
    desc='k6 options, order of precedence, --config, K6_VUS, command line flags, __ENV, -e, summaryTrendStats, userAgent, k6 inspect, k6 archive',
    summary='Where options can be set, which place wins, environment variables and the most used options.',
    keywords=['k6 options', 'precedence', '__ENV', 'k6 inspect', 'config file'],
    recap='<p>Options can come from defaults, a config file, the script, environment variables or flags, and the later one in that list wins. Use __ENV for values that change between environments.</p>',
    added='2026-12-03')
