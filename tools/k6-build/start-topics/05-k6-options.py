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
<h3>Who decides when we eat</h3>
<p>In a family dinner is at seven. It has always been like this, and nobody ever decided it. On the fridge hangs a note, &ldquo;This week at half past seven, because of the training.&rdquo; On the recipe for today it says, &ldquo;Takes long, eat at eight.&rdquo; In the afternoon the mother sends a message, &ldquo;I will be late, let us say half past eight.&rdquo; And at the door the father calls, &ldquo;We are eating at nine, the oven is broken!&rdquo;</p>
<p>When does the family eat? At nine. Everybody knows this without thinking about it. The later something was said, and the closer it is to the moment itself, the more it counts. But notice something else too. If the father does not call anything, the message from the mother counts. If that does not come, the recipe counts. If there is nothing at all, it is seven.</p>
<p>With the options of a test it is the same. There are five places in which you can say how many users should come. If several contradict each other, the strongest wins. If a place says nothing, the next weaker one counts.</p>
{viz('k6opts')}
<h3>Go through the five places</h3>
<p>At the bottom is the default of k6, one user. It is the habit. Above it a file with settings that you have to name with --config. It is the note on the fridge. Then the options in the script, the recipe. Then an environment variable, K6_VUS. This is a value that is set outside in the terminal, the message. And at the very top the flag on the command line, the shout at the door.</p>
<p>In the animation there is a 10 in the script and a 25 in the flag. 25 wins. Now take the second suggestion: the flag is empty, and 10 wins. Then put a 7 into the field for the environment variable. Now it is 7. Whoever sees a list like this for the first time thinks that it has to be learned by heart. You only need one sentence: the closer to the start, the stronger.</p>
{table(['Place', 'Example', 'Good for'], [
    ['1. Default', 'vus is 1, timeout 60s, user agent Grafana k6/2.4.0', 'Nothing to do'],
    ['2. Config file', '<code>k6 run --config options.json script.js</code>', 'Shared settings for a team, for example hosts or user agent'],
    ['3. Script options', '<code>export const options = { vus: 10 }</code>', 'The main place, kept in Git with the script'],
    ['4. Environment variable', '<code>K6_VUS=4 k6 run script.js</code>', 'CI pipelines, Docker, secrets kept out of code'],
    ['5. Command line flag', '<code>k6 run --vus 2 script.js</code>', 'Quick one off changes']])}
<h3>Why there are so many places</h3>
<p>One place would be simpler, that is true. But each has its own purpose. In the script is what belongs to the test itself. It is stored together with the script, and everybody sees it. In the file is what holds for all the tests of a team, so that it does not have to be repeated in 40 scripts. The environment variable is for machines. A server that starts tests automatically can set values without touching the script. And the flag is for you, now, for this one time.</p>
<p>The problem comes when somebody forgets a place. You write 100 users into the script, start it, and k6 runs with 4. You check the script ten times. It is right. Three weeks ago you typed K6_VUS=4 into this terminal, and it is still there. This happens to everybody once. If the number is not right, go through the places from top to bottom.</p>
''', kw=['k6 options', 'order of precedence', 'config file', 'environment variables', 'command line flags', 'which option wins'])

K.lesson('proof', 'Proving the order with real runs', f'''
<h3>Four runs, one script</h3>
<p>You may believe such an order, or you can try it out. We take a script in which there are 10 users and do not change it any more. Four times it is started, each time with something additional on the outside. It prints with how many users it is really running. And it prints how it introduced itself to the server, the so-called user agent. That is a kind of name badge which every browser and every program wears.</p>
{k6('opt-script', 'Run 1: only the script', SHOW, cut='log', expect='vus=10')}
<p>The first run is without anything else. It says vus=10, just as in the script. The name badge says Grafana k6/2.4.0. This is the default, nobody changed it.</p>
{k6('opt-env', 'Run 2: the environment variable K6_VUS=4 beats the script', SHOW.replace('## what the script asks for', '## still says 10'), env={'K6_VUS': '4'}, cut='log', expect='vus=4')}
<p>In the second run there is K6_VUS=4 on the outside. In the script it still says 10. The result says vus=4. The message from the mother beats the recipe.</p>
{k6('opt-cli', 'Run 3: the flag --vus 2 beats the environment variable', SHOW.replace('## what the script asks for', '## still says 10 '), env={'K6_VUS': '4'}, args='--vus 2', cut='log', expect='vus=2')}
<p>In the third the environment variable stays at 4, and --vus 2 is added. Result: 2. The shout at the door beats everything. And iterations=20 was there in all three runs, since nobody except the script said anything about it. Each option is decided for itself. It is not the case that the strongest place takes over everything.</p>
{k6('opt-config', 'Run 4: a config file loses to the script for vus, but fills in what the script leaves out', SHOW.replace('## what the script asks for', '## vus here beats vus in the file'), files={'options.json': '{ "vus": 3, "userAgent": "BytesCafeTester/1.0" }'}, args='--config options.json', cut='log', expect='BytesCafeTester')}
<h3>The fourth run shows the most</h3>
<p>Now there is a file. In it there are two things: 3 users and a name badge, BytesCafeTester/1.0. In the script there are 10 users and nothing about a name badge. Look at the result: vus=10, so the script was stronger than the file. But the name badge is from the file. In this matter the script had said nothing, and so the file could have its say.</p>
<p>So a stronger place does not wipe out a weaker one. It only covers it where it has something to say itself. Like several transparent sheets on top of each other: you see the topmost writing, and where there is none, you see through to the next sheet.</p>
{note('Run 4 shows the subtle part. The file said vus 3, but the script said 10, so 10 won. The file also set userAgent, which the script never mentions, so the file value was used. Each option is decided on its own.', 'tip')}
<h3>Why the name badge is worth something</h3>
<p>The user agent may seem like a small thing. It is useful all the same. If your test has its own name, the people who look after the server can recognise your requests in their records at once. &ldquo;Ah, this is not an attack, this is Priya&rsquo;s load test.&rdquo; Before a large test tell them the name. It saves an excited telephone call at two in the morning.</p>
''', kw=['K6_VUS', '--vus', '--config', 'options.json', 'userAgent', 'k6/execution', 'exec.test.options'])

K.lesson('env', 'Your own variables with __ENV and -e', f'''
<h3>The same key for two houses</h3>
<p>A postman has a route. The way he works is always the same: ring the bell, hand over, get a signature. Only the address changes. Nobody would write a separate instruction for each house.</p>
<p>Your script is such an instruction. Today it is to run against your own computer, tomorrow against the test server, next week against a different one. If the address is written firmly in 20 places in the script, you have to change it 20 times, and once you forget one. Then half of the test runs against the wrong server.</p>
<p>So the address is put in from outside. k6 collects everything that comes from outside in a box called __ENV.</p>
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
<h3>Two small things with a large effect</h3>
<p>In the first line it says <code>__ENV.BASE_URL || 'http://localhost:3333'</code>. The two vertical lines mean &ldquo;or, if there is nothing there&rdquo;. If somebody passes an address, it is taken. If not, your own computer is. This is not only convenient. It is a safety catch. If you forget to say something, the test hits your own computer and not a real server.</p>
<p>In the second line there is <code>=== 'true'</code>, with quotation marks around true. Everything that comes from outside is text. Not a number, not yes or no. If somebody passes VEG_ONLY=false, then the word &ldquo;false&rdquo; arrives, five letters. And for JavaScript any text that is not empty counts as yes. So without the comparison &ldquo;false&rdquo; would mean &ldquo;yes&rdquo;. The same with numbers: from &ldquo;10&rdquo; + 5 you get &ldquo;105&rdquo;. If you need a number, write Number(__ENV.USERS).</p>
<p>In the output you see that both arrived, and there are 5 dishes, so the filter worked as well.</p>
{table(['How you set it', 'Example'], [
    ['Flag (any system)', '<code>k6 run -e BASE_URL=https://staging.example.com script.js</code>'],
    ['Linux or macOS shell', '<code>BASE_URL=https://staging.example.com k6 run script.js</code>'],
    ['Windows PowerShell', '<code>$env:BASE_URL="https://staging.example.com"</code>, then <code>k6 run script.js</code>'],
    ['Windows cmd', '<code>set "BASE_URL=https://staging.example.com" &amp;&amp; k6 run script.js</code>'],
    ['Docker', '<code>docker run --rm -i -e BASE_URL=... grafana/k6 run - &lt;script.js</code>']])}
<h3>Which way suits whom</h3>
<p>Take -e when you are typing yourself. It works the same way on every computer, and it is only valid for this one start. That is an advantage, since nothing is left behind. With the other ways on Windows the value stays for as long as the window is open. For machines that start tests by themselves, the others are more usual, because they have a list of values anyway.</p>
{note('Never write passwords or API keys in the script. Read them from __ENV, or from the secrets source feature (--secret-source), so they stay out of Git. The Scripting section covers secrets.', 'warn')}
<h3>Passwords</h3>
<p>What never belongs in the script is a password. The script is stored, passed on, shown to others. Pass it from outside, just like the address. If somebody then looks at the script, they see <code>__ENV.PASSWORD</code> and nothing more. This sounds like a rule from a brochure. But every year thousands of passwords are found in public code, and there are programs that do nothing all day but look for them. Between publishing and misuse there are often only a few minutes.</p>
<h3>A second example: three branches of one bakery</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A bakery has three branches: a tiny one in which new recipes are tried out, a medium one for the weekdays, and a large one at the station. The baker has one recipe for rolls. At the top it says, &ldquo;Oven: see note at the door. Quantity: see note at the door.&rdquo; Everything else is fixed, the flour, the salt, the time for the dough to rise.</p>
<p>On the note in the tiny branch it says: small oven, 10 rolls. In the medium one: 200. At the station: 2,000. If the baker improves the recipe, he does so once, and all three branches bake better rolls on the next day.</p>
<p>Before that, every branch had a recipe of its own. They were copied from each other once. Then somebody reduced the salt in the first one. In the second somebody corrected the baking time. After a year customers said that the rolls at the station tasted different, and nobody could say since when or why.</p>
<p>Now translate it. The recipe is your script. The note is what you pass with -e: the address and the number of visitors. The tiny branch is your laptop, the medium one is the test server, and the station is the environment before the release. So your start commands look like this in words: &ldquo;this script, address of my laptop, 1 user&rdquo;, &ldquo;this script, address of the test server, 20 users&rdquo;, &ldquo;this script, address of the release environment, 500 users&rdquo;.</p>
<p>There is a fourth thing on the note that many forget: which rules apply. A tiny oven is slower than a large one. If you demand from the test server, which has two processors, the same 300 milliseconds as from the real one with sixteen, the test is always red, and people stop looking. So you may pass the limit from outside as well. But write down for each environment why it is the number that it is. Otherwise somebody raises it at some point because the test is red, and then the note no longer says what is good. It only says what is.</p>
<p>And one last observation about the baker. He has one sentence in his recipe for the case that the note at the door has been blown away: &ldquo;If there is no note: ten rolls.&rdquo; This is the part after the two vertical lines. The harmless quantity is the default. Nobody has ever been annoyed that there were too few rolls by mistake. 2,000 in the tiny branch, on the other hand, would be remembered for years.</p>
''', kw=['__ENV', '-e flag', 'environment variables', 'BASE_URL', 'staging', 'default value', 'secrets'])

K.lesson('common', 'The options you will use most', f'''
<h3>The spice rack</h3>
<p>In a well-stocked kitchen there are 60 spices. If you look at who uses what, it is always the same: salt, pepper, and perhaps five more. The others are for special occasions. Nobody learns to cook by first tasting all 60.</p>
<p>k6 has dozens of options. Do not be impressed by this. In the table are the ones that you really meet.</p>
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
<h3>How to find your way in it</h3>
<p>Look at how regular the names are. In the script it says userAgent. Outside it says K6_USER_AGENT: K6_ in front, everything in capital letters, an underscore between the words. As a flag it is --user-agent: small letters with hyphens. If you know one name, you can work out the other two.</p>
<p>Then divide them into three groups in your head. The first five say how much load comes. thresholds and summaryTrendStats say what you want to know at the end. The others say how the requests are made.</p>
<p>Three of them have side effects that you should know. insecureSkipTLSVerify says, &ldquo;Do not check whether the certificate is genuine.&rdquo; On a test server with a home-made certificate this is all right. Otherwise it is like opening the door to somebody without looking at their identity card. noConnectionReuse makes each request dial anew. This makes the test much harder for the server, and it is realistic only in rare cases. And discardResponseBodies throws away every content. This saves a lot of memory, but then a check that looks for a word in the content no longer finds anything.</p>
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
<h3>Choosing your own columns</h3>
<p>This script chooses for itself what the report shows: avg, p(50), p(95), p(99) and max. Compare p(99) with max: 10.36 and 14.27. So of 1,024 requests, about ten were slower than 10.36, and the slowest needed 14.27. A small tail, quite normal.</p>
<p>And because there is no pause, 3 users made 340 requests per second. You know from the section before that this has nothing to do with real people. Here we only needed many measurements in a short time, so that p(99) rests on something. For this purpose it is allowed.</p>
<p>Good advice for your own tests is to take p(50), p(95), p(99) and max, and to leave avg away. What you do not see cannot lead you astray.</p>
''', kw=['common options', 'summaryTrendStats', 'userAgent', 'insecureSkipTLSVerify', 'discardResponseBodies', 'hosts option', 'K6_ variables'])

K.lesson('inspect', 'See the final options before you run', f'''
<h3>Read the plan aloud before you go</h3>
<p>Before a pilot takes off, he goes through a list with his colleague. &ldquo;Flaps?&rdquo; &ldquo;Set.&rdquo; &ldquo;Fuel?&rdquo; &ldquo;Full.&rdquo; They have done this 5,000 times and could do it in their sleep. This is exactly why they do it aloud. A mistake on the ground costs nothing.</p>
<p>A large load test takes an hour and costs money, and 20 people are waiting for the result. If you notice after 40 minutes that it is running with 10 users instead of 1,000, it is embarrassing. For this there is a command which only reads the plan aloud and does nothing.</p>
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
<h3>What the plan says</h3>
<p>In the script there were 3 users and 10 seconds. On the outside K6_VUS=5 was set. The plan says vus: 5. So you see the result after all five places have had their say. This is what makes the command so valuable. You do not have to work out anything yourself. You are asking the one who knows.</p>
<p>Then it says totalDuration: 40s. But the test only takes 10 seconds! The other 30 are the grace period at the end, in which k6 waits for users who are still in the middle of a round. Usually it does not need them. But the machine that starts the test should know that it could take up to 40 seconds.</p>
<p>And here is the most common mistake that you find in this way. Somebody writes duration: 30 and means 30 seconds. Without a letter behind it k6 reads it as milliseconds. The test is over before it has begun. In the plan it says &ldquo;30ms&rdquo;, and you notice it in one second. So always write a unit: &rsquo;30s&rsquo;, &rsquo;5m&rsquo;, &rsquo;1h&rsquo;.</p>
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
<h3>A file for the whole team</h3>
<p>At the end is an example of the note on the fridge. The name badge, an invented address that leads to your own computer, the columns that you want to see in every report. Each of these things is unimportant in itself. Together they make sure that all the reports of a team look the same, and only then can they be compared with each other.</p>
<p>What does not belong in there is the number of users. That belongs to the individual test. If you put it into the file, you will be looking for where the number comes from some day, and nobody looks at the fridge.</p>
<h3>What a pilot does before every flight</h3>
<p>A pilot has flown the same type of aircraft 3,000 times. All the same, before each flight she takes out a list and reads it aloud, and the colleague next to her answers. &ldquo;Flaps?&rdquo; &ldquo;Fifteen.&rdquo; &ldquo;Fuel?&rdquo; &ldquo;Eight tonnes.&rdquo; She does not do this because she might have forgotten how to fly. She does it because in 3,000 flights there is one on which somebody has set the wrong number, and on that one she wants to be still standing on the ground.</p>
<p>k6 inspect is this reading aloud. Make yourself a short list with four questions, and answer each from the output. How many users are there at most? How long does it take altogether? Which rules apply? And which address is it going to? The last one is not in the output, since it is only used in the function. So let the script print it once in setup, &ldquo;Testing https://...&rdquo;, and look at it.</p>
<p>Imagine an afternoon on which this list saves you. You want to test for five minutes with 50 users. You start k6 inspect and read: maxVUs 500. Where does this come from? In the file with the team&rsquo;s settings there has been a different scenario since yesterday, from a colleague who is preparing the stress test. Without looking you would have sent ten times the load against a server on which 30 people were working at that moment. With the look it costs you a second and a short message to the colleague.</p>
''', kw=['k6 inspect', 'execution requirements', 'k6 archive', 'config.json', '--scenario', '--once'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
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
<h3>A hint for the exercise</h3>
<p>You need two sets of options and one decision. Write an object with two entries, smoke and load, each with its users and its time. Then take the right one out: profiles[__ENV.PROFILE || &rsquo;smoke&rsquo;]. The part behind the two vertical lines makes sure that something small happens if nobody says anything. This is a good habit. If in doubt, a test should be too small and not too large.</p>
{grow('Set options.', 'Know which one wins.', 'Design configurable test suites.')}
<h3>A wrong belief</h3>
<p>&ldquo;What is written in the script is what happens.&rdquo; You have just seen three runs in which this was not so. The script is the middle one of five voices. If a colleague sends you a result and writes, &ldquo;With the script that is in the repository,&rdquo; then ask, &ldquo;And with which command did you start it?&rdquo; Only the two together describe a test. That is why many teams write the complete command into the first line of the script as a comment.</p>
''', kw=['beginner to expert', 'challenge', 'profiles'])

K.lesson('recap', 'Chapter summary', f'''
<p>Write down five places in your own life in which it is laid down when you get up: the habit, a note, the calendar, a message, somebody who shakes you by the shoulder. Which one wins? And what happens if one of them says nothing?</p>
<p>Then try out the animation with four different numbers in all four fields, for example 1, 2, 3 and 4. Say beforehand which one wins. Then empty the strongest one, say again, and so on until none is left. In the last step, when all are empty, a number comes out all the same. Where does it come from?</p>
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
