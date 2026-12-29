# Results 11.1: the end of test summary. Facts from the Grafana k6 documentation (results-output/end-of-test:
# --summary-mode compact (default), full and disabled, --no-summary and the legacy mode were removed in v2.0.0;
# custom-summary: handleSummary(data) returns a map whose keys are stdout, stderr or a file path and whose values
# are strings or ArrayBuffers, it runs at the end of the lifecycle, the textSummary helper lives in the jslib
# k6-summary library; k6-options: summaryTrendStats, summaryTimeUnit, --summary-export is discouraged,
# handleSummaryTimeout default 120s and configurable since v2.2.0), checked December 2026. Real k6 v2.4.0 runs.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, challenge, conf

K = Kit()

K.lesson('modes', 'Three ways to see the summary', f'''
<h3>The scoreboard and the scorecard</h3>
<p>A cricket match is over. On the large board at the ground there are three lines: India 287 for 6, Australia 254 all out, India won by 33 runs. Most of the people look up, nod and go home. They have what they wanted.</p>
<p>But the trainer of the losing side does not go home. He asks for the scorecard. On it is every batsman with his runs, every bowler with his overs, and who was out in which over. There he sees that everything was fine until over 31, and that then four players were out within 20 balls. The board does not say this. The board only says that they lost.</p>
<p>Both are reports about the same match. Which of the two is better depends on the question. If you only want to know who won, the scorecard is a nuisance. If you want to know why, the board is useless.</p>
<h3>Three settings for the same test</h3>
<p>k6 has exactly these two reports, and a third setting in which it says nothing at all.</p>
{table(['Mode', 'Shows', 'Use it when'], [
    ['<code>compact</code> (default)', 'thresholds, checks and the key metrics by area', 'almost always'],
    ['<code>full</code>', 'everything in compact, plus all metrics and per group and per scenario results', 'you want to know which journey was slow'],
    ['<code>disabled</code>', 'nothing', 'handleSummary writes your own report']])}
<p>The compact one is the board. It is what you have seen at the end of nearly every program up to now: did the rules hold, how many checks passed, how long did it take, how many requests were there. The full one is the scorecard. It adds all the metrics that otherwise remain hidden, and it repeats the whole block for every group and every scenario. And with disabled k6 remains silent. This is useful if you write your own report, and you will do that further down on this page.</p>
<p>If you find an older article on the internet, it may say <code>--no-summary</code> or &ldquo;legacy&rdquo;. Both were removed in version 2.0. If you type them today, k6 refuses to start, and that is better than silently doing something else.</p>
{viz('k6summary')}
<h3>Build a report line by line</h3>
<p>The animation lets you build a report yourself. You set how many users there are, how long the test lasts, how quickly the server answers and how long each user pauses. Then the report appears one line at a time, and each line is explained.</p>
<p>Begin with the first suggestion: 5 users, 10 seconds, about 10 milliseconds, a pause of 1 second. Before you play it, calculate. One round lasts 0.01 + 1 = 1.01 seconds. In 10 seconds one user manages about 10 rounds, five manage about 49. Then look at the sixth line. There it says precisely this. You can work out most of what k6 reports in your head, and whenever your number and the report are far apart, there is something to discover.</p>
<p>Then slow the server down to 1,000 milliseconds. Now a round lasts 2 seconds, and only about 25 are left. Nobody has reduced the number of users. The slow server has halved the number of visits by itself. Someone who only looks at &ldquo;requests per second&rdquo; would say, &ldquo;There was less going on today.&rdquo; In truth there was a traffic jam.</p>
<p>And then take the pause away. The number of requests explodes. Five people who never pause make as much work as 500 who read what is on the page. Remember this when somebody proudly says that their system copes with &ldquo;only five users&rdquo;.</p>
{k6('sum-full', 'The full summary with groups', """
import http from 'k6/http';
import { group, check } from 'k6';

export const options = { vus: 2, iterations: 4 };

export default function () {
  group('browse', () => {                                  ## each group gets its own block in full mode
    check(http.get('http://localhost:3333/api/menu'), { 'menu 200': (r) => r.status === 200 });
  });
  group('search', () => {
    check(http.get('http://localhost:3333/api/search?q=dosa'), { 'search 200': (r) => r.status === 200 });
  });
}
""", args='--summary-mode full', cut='summary', expect='GROUP', lab=False)}
<h3>Reading the scorecard</h3>
<p>In this script each user does two things. In the group &ldquo;browse&rdquo; he fetches the menu, in the group &ldquo;search&rdquo; he looks for a dosa. Then the full report comes, and it is long. Do not be frightened. It consists of three blocks that are all built in the same way.</p>
<p>At the top is everything together: 8 requests, on average 10.69 milliseconds. Then comes the block for browse: 4 requests, 8.76 milliseconds. Then the one for search: 4 requests, 12.62 milliseconds.</p>
<p>Do you see what has happened? (8.76 + 12.62) ÷ 2 = 10.69. The number at the top is the mixture of the two. If somebody asked you, &ldquo;How quick is your cafe?&rdquo;, and you answered, &ldquo;10.7 milliseconds,&rdquo; there would not be a single visitor for whom that is right. The ones who look at the menu are quicker. The ones who search are slower. The average describes somebody who does not exist.</p>
<p>With 9 and 13 milliseconds nobody cares. But imagine that it said 80 at the top, and behind it were 10 for the start page and 1,500 for paying, because the start page is called up twenty times as often. The board says, &ldquo;All is well.&rdquo; The scorecard says, &ldquo;Nobody can pay.&rdquo; This is what the full report is for: to find out which journey is the slow one.</p>
<h3>The lines that you do not see otherwise</h3>
<p>In the full report there are a few that are missing in the compact one: blocked, connecting, sending, receiving, waiting, tls_handshaking. You know them from the first chapters. They are the individual parts of a request.</p>
<p>Look at http_req_connecting under browse: the middle value is 48.78 microseconds, the largest 222.88. Under search it is 0 throughout. Why? The first request in each user opens the line to the cafe. After that the line is open, and nobody has to dial any more. The search comes second, so it never dials. If you see large numbers for connecting in every request of a real test, then something is closing the line each time, and this costs you time for nothing.</p>
''', kw=['end of test summary', '--summary-mode', 'compact', 'full', 'disabled', 'removed --no-summary'])

K.lesson('stats', 'Choosing the numbers for Trends', f'''
<h3>What the tailor writes down</h3>
<p>A tailor takes your measurements. He writes down the chest, the waist, the length of the arms. He does not write down your shoe size, although he could measure it. It would be right, and it would be of no use to him. The shoemaker, on the other hand, only wants this one number.</p>
<p>With each time measurement k6 writes six numbers by default: the average, the smallest, the middle one, the largest, p(90) and p(95). This is a good selection for most cases. But if your company has promised its customers something about p(99), then the most important number is missing. And if nobody in your team has ever looked at the smallest, it takes up space.</p>
{k6('sum-stats', 'Show p(99) and count, all in milliseconds', """
import http from 'k6/http';

export const options = {
  vus: 2,
  iterations: 20,
  summaryTrendStats: ['avg', 'p(95)', 'p(99)', 'max', 'count'],   ## the columns for every Trend
  summaryTimeUnit: 'ms',                                         ## no mixing of s, ms and µs
};

export default function () {
  http.get('http://localhost:3333/api/slow?ms=120');
}
""", cut='summary', expect='p(99)')}
<h3>Choosing the columns</h3>
<p>In summaryTrendStats you list what you want to see, in the order in which you want to see it. Here it is the average, p(95), p(99), the largest and the number of measurements. In the output exactly these five are there, and no others.</p>
<p>And summaryTimeUnit: &rsquo;ms&rsquo; makes sure that everything is in milliseconds. This sounds like a trifle. But look back at the report above: there it says 143.26µs in one line and 10.69ms in the next, and in a slow test 1.21s as well. If you compare quickly, you see 143 and 10 and think that the first is larger. It is seventy times smaller. In a report that is read by people who do not look at such things every day, a single unit is a kindness.</p>
<h3>What the numbers say here</h3>
<p>The address /api/slow waits for 120 milliseconds before it answers. The average is 120.90, p(95) is 121.09, p(99) is 121.16, the largest 121.17. All of them are close together. This is a system without surprises. Each guest waits for the same length of time.</p>
<p>Now imagine a second system with an average of 120 too, but with p(95) 400 and p(99) 2,900. The average is the same, and it is a completely different experience. Every hundredth guest waits for three seconds. With this one glance along the line, from left to right, you recognise the character of a system: does it stay flat, or does it shoot up at the end?</p>
<h3>Why count belongs to it</h3>
<p>The last column says 20. There were 20 measurements. This is a small and honest number, and it puts p(99) in its proper light. With 20 measurements there is no &ldquo;worst one per cent&rdquo;. One per cent of 20 is a fifth of a request. k6 calculates something between the largest and the second largest, and it looks precise with two decimal places. It is not worth anything.</p>
<p>As a rule of thumb: for p(95) you want at least a few hundred measurements, for p(99) a few thousand, for p(99.9) tens of thousands. If you put count into your report, everybody can see at once how much weight the other numbers have. A doctor who says, &ldquo;In a study with three patients...&rdquo;, is listened to differently from one who says, &ldquo;with 30,000&rdquo;.</p>
''', kw=['summaryTrendStats', 'summaryTimeUnit', 'p(99) in summary', '--summary-trend-stats'])

K.lesson('handle', 'Your own report with handleSummary', f'''
<h3>The same accident, three reports</h3>
<p>There was a small accident in a factory. In the evening three people have to be told. The boss gets a text message: &ldquo;Line 3 stood still for 20 minutes, nobody hurt.&rdquo; The insurance company gets a form with 40 fields. And in the canteen there is a note on the wall for the colleagues, in large letters with a drawing.</p>
<p>It is the same event. But nobody would send the boss the form, or the insurance company the drawing. A good report is made for the one who reads it.</p>
<p>With k6 the default report is for you, for the person who carried out the test. Your boss does not want to see it. The chat of your team would be flooded. And a program that is to draw a curve over the last 30 days cannot read it. For this there is handleSummary.</p>
{k6('sum-handle', 'A one line report plus a JSON file', """
import http from 'k6/http';

export const options = { vus: 2, iterations: 10, thresholds: { http_req_duration: ['p(95)<200'] } };

export default function () {
  http.get('http://localhost:3333/api/menu');
}

export function handleSummary(data) {
  const d = data.metrics.http_req_duration.values;
  const ok = data.metrics.http_req_duration.thresholds['p(95)<200'].ok;
  const line = `menu test: p95 ${d['p(95)'].toFixed(1)} ms, ${data.metrics.http_reqs.values.count} requests, ${ok ? 'PASS' : 'FAIL'}\\n`;
  return {
    stdout: line,                                   ## printed instead of the normal summary
    'summary.json': JSON.stringify(data, null, 2),  ## the whole data object, for tools and history
  };
}
""", expect='menu test: p95')}
<h3>How it works</h3>
<p>At the very end, when all the users have gone home, k6 calls this function once and hands it a large object with everything that it knows. You make something out of it, and you return something. What you return decides where it goes.</p>
<p>This is the clever part. The names in the returned object are addresses. &rsquo;stdout&rsquo; means &ldquo;on the screen&rdquo;. &rsquo;summary.json&rsquo; means &ldquo;into a file with this name&rdquo;. You may have as many as you like. So one test writes a line for the chat, a file for the archive and a page for the boss, in a single pass.</p>
<p>In our script two are returned. On the screen appears: &ldquo;menu test: p95 8.7 ms, 10 requests, PASS&rdquo;. One line. You read it in a second. This is suitable for a chat. And into summary.json goes everything, without anything being left out.</p>
<p>Notice what is no longer there: the normal report. As soon as there is a handleSummary, k6 leaves the talking to you. If you want to have both, there is a small helper library that builds the normal text, and you put it in front of your own line.</p>
<h3>Let us take the line apart</h3>
<p><code>data.metrics.http_req_duration.values</code> is a small box with the numbers. From it &rsquo;p(95)&rsquo; is taken. Because there are brackets in the name, it has to be written as <code>d['p(95)']</code> and not as d.p(95).</p>
<p>toFixed(1) rounds to one decimal place. Without it, it would say 8.698372. That looks precise and is only noise.</p>
<p>And then <code>thresholds['p(95)&lt;200'].ok</code>. It says true or false, depending on whether the rule has held. The name has to be written exactly as it is in the options, down to the last space. If you change the rule to 300 up there and forget it down here, the function finds nothing and breaks. In a larger project you therefore do not write the name twice but go through all the rules in a loop.</p>
<h3>One mistake that costs an entire night</h3>
<p>handleSummary runs at the end. If there is a typing error in it, you only notice it when the test is over, perhaps after four hours. k6 is kind enough to print its normal report in this case. But your file is missing.</p>
<p>So always try out this function with a test of two seconds. And one more thing: only what is in data can be put in the report. You cannot find out afterwards what happened at 14:07. The object holds sums and not a history. For the history you need the next chapter.</p>
{conf('A small HTML report (save as report.html by returning it from handleSummary)', """export function handleSummary(data) {
  const rows = Object.entries(data.metrics)
    .filter(([, m]) => m.type === 'trend')
    .map(([name, m]) => `<tr><td>${name}</td><td>${m.values['p(95)'].toFixed(1)}</td></tr>`)
    .join('');
  return {
    'report.html': `<h1>k6 report</h1><table><tr><th>metric</th><th>p(95) ms</th></tr>${rows}</table>`,
  };
}""", 'javascript')}
<h3>A page for the boss</h3>
<p>The third example builds a small web page. It takes all the metrics, keeps only those of the type &ldquo;trend&rdquo;, so the time measurements, and makes one line in a table for each. The result is put into report.html. You can open it by double-clicking, attach it to an e-mail or print it out.</p>
<p>It is not beautiful. But with ten more lines you give it a heading in red or green, the date, the name of the version and one sentence: &ldquo;Paying takes 0.8 seconds for 95 out of 100 customers. We promised 1.0.&rdquo; A report that begins with such a sentence is read. One that begins with http_req_blocked is not.</p>
{note('To keep the normal text summary as well, the docs import textSummary from the jslib k6-summary library at https://jslib.k6.io/k6-summary/0.0.2/index.js and return it under stdout. handleSummary has 120 seconds to finish by default, which handleSummaryTimeout can change since k6 v2.2.', 'tip')}
''', kw=['handleSummary', 'custom report', 'summary.json', 'stdout key', 'textSummary', 'handleSummaryTimeout'])

K.lesson('data', 'What is inside the data object', f'''
<h3>The filing cabinet</h3>
<p>If you write your own report, you have to know in which drawer something is. The object data is a filing cabinet with three drawers.</p>
<p>In the first, metrics, there is a folder for each metric. In each folder is a sheet that says what kind it is, a sheet with the values, and, if there were rules, one with the results. In the second drawer, root_group, are the checks and the groups, one inside the other like boxes. In the third, state, are a few facts about the run itself: how long it lasted, and whether somebody was sitting in front of a screen.</p>
{table(['Path', 'Example', 'Meaning'], [
    ['<code>data.metrics.http_req_duration.type</code>', "'trend'", 'counter, gauge, rate or trend'],
    ['<code>data.metrics.http_req_duration.values</code>', "{ avg, min, med, max, 'p(90)', 'p(95)' }", 'the numbers, using summaryTrendStats'],
    ['<code>data.metrics.http_req_duration.thresholds</code>', "{ 'p(95)&lt;200': { ok: true } }", 'each rule and whether it passed'],
    ['<code>data.metrics.checks.values</code>', '{ rate, passes, fails }', 'check totals'],
    ['<code>data.root_group</code>', 'groups and checks as a tree', 'per group checks'],
    ['<code>data.state</code>', '{ testRunDurationMs, isStdOutTTY }', 'about the run itself']])}
<h3>Four kinds of folders</h3>
<p>You have to know which kind you have in front of you, since the values are different. With a trend, a time measurement, there are avg, max, &rsquo;p(95)&rsquo; and so on. With a counter there are count and rate: how many altogether, and how many per second. With a rate there are rate, passes and fails. With a gauge there are value, min and max.</p>
<p>Beginners often take the wrong one and get undefined. If this happens to you, do not guess. Write JSON.stringify(data, null, 2) into a file once and look inside. You then have the whole cabinet in front of you, and find the path in ten seconds. This is the single most useful trick on this page.</p>
<h3>What the third drawer is good for</h3>
<p>isStdOutTTY sounds mysterious. It says whether the output is going to a real terminal in front of which somebody is sitting, or into a file. A terminal can show colours. A file cannot, and there you would find strange characters such as [32m. So you ask first: if somebody is watching, colourful, otherwise plain.</p>
<p>And testRunDurationMs is the true duration. If you had planned 20 minutes and it says 3, then somebody stopped the test, or a rule with abortOnFail did. This belongs in every report. It belongs in the second line, since all the other numbers mean something different depending on it.</p>
{note('--summary-export file.json still exists, but the docs now discourage it. handleSummary gives the same data and full control.', 'warn')}
''', kw=['summary data object', 'data.metrics', 'root_group', 'summary-export discouraged'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Read the compact summary from top to bottom: thresholds, checks, then metrics.</p>',
    '<p>Use full mode for groups and scenarios, and set summaryTrendStats to match your SLOs.</p>',
    '<p>Write handleSummary reports for chat, CI and files, including JUnit or HTML.</p>',
    '<p>Store every summary.json with the commit id, and chart p(95) across builds to catch slow drift.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;The report says PASS, so I do not need to look at it.&rdquo; A green line says that the rules that you wrote down have held. It does not say that they were the right ones. If your only rule concerns http_req_failed, then the test is green even if each page takes 30 seconds. If you had planned 50 users, and because of a typing error 5 came, the test is green as well.</p>
<p>So look at three things in every report, even in a green one. Did as many requests come in as you had expected? Did the test last as long as it should? And are the checks at 100 per cent, and how many were there? It takes ten seconds. The most expensive mistakes in load testing are not the red ones. They are the green ones that nobody looked at.</p>
<h3>A second example: the school report</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A school gives out reports twice a year. For the parents it says &ldquo;Mathematics: good&rdquo;. For the child&rsquo;s teacher there is a sheet with all 14 test results, with the date and the topic. For the ministry it says, &ldquo;Year 7, 124 pupils, average 2.6.&rdquo;</p>
<p>Three readers, three reports, the same data. Imagine now that they were swapped. The parents get 14 numbers and call the school to ask what it means. The ministry gets 124 individual sheets and nobody reads them. And the teacher gets &ldquo;good&rdquo; and does not know that the child does not understand fractions, although everything else is excellent.</p>
<p>Now think of your own load test. Who will read it? The developer wants to know which of the 20 addresses became slow, so full, or the JSON file. The person who decides on the release wants to know yes or no, and why. The one who looks at it in half a year wants the date, the version and the number of users. Write these three down before you write a single line of handleSummary. The function is quickly written. Knowing for whom you are writing is the actual work.</p>
{challenge('sum-ch', 'Show p(99) in milliseconds', 'Change the options so the summary shows avg, p(95), p(99) and max for every Trend, all in milliseconds.', """
import http from 'k6/http';

export const options = {
  vus: 2,
  iterations: 10,
};

export default function () {
  http.get('http://localhost:3333/api/menu');
}
""", [('summaryTrendStats is set', 'Array.isArray(r.options.summaryTrendStats)'), ('p(99) is one of the stats', "(r.options.summaryTrendStats || []).includes('p(99)')"), ('avg, p(95) and max too', "['avg', 'p(95)', 'max'].every(s => (r.options.summaryTrendStats || []).includes(s))"), ('summaryTimeUnit is ms', "r.options.summaryTimeUnit === 'ms'")], """
export const options = {
  vus: 2,
  iterations: 10,
  summaryTrendStats: ['avg', 'p(95)', 'p(99)', 'max'],
  summaryTimeUnit: 'ms',
};""")}
<h3>A hint for the exercise</h3>
<p>Begin by returning something completely simple, for example <code>{{ stdout: 'hello' }}</code>. If &ldquo;hello&rdquo; appears, the way is right. Then take the first real number and put it in. Then the second. If undefined appears somewhere, write the whole object into the output once and look for the right path. At the very end add the sign for a new line, as the program above does, otherwise your next command is stuck to the back of the line.</p>
{grow('Read the summary.', 'Shape it to your SLOs.', 'Turn it into reports and history.')}
''', kw=['beginner to expert', 'challenge'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take a report from your everyday life that you get regularly: a bank statement, an electricity bill, a school report, the summary of your sports watch. For each line ask, &ldquo;Did I ever do anything because of this number?&rdquo; Cross out those for which the answer is no. Then write at the top the one sentence that you would really want to read. You will be surprised how short a good report can be.</p>
<p>Then do the same with the last k6 report that you have. Which five lines remain? And which sentence would you put above them, if your boss had exactly ten seconds?</p>
{recap([
    '<b>--summary-mode</b>: compact (default), full, disabled. --no-summary and legacy were removed in v2.0.',
    '<b>summaryTrendStats</b> picks the Trend columns. <b>summaryTimeUnit</b> fixes the unit.',
    '<b>handleSummary(data)</b> returns { stdout, stderr, &#39;file&#39;: text }. It replaces the default output.',
    '<b>data.metrics</b> holds type, values and thresholds for every metric.',
    '<b>--summary-export</b> still works but is discouraged.'],
    'Results 11.2: JSON and CSV outputs and the web dashboard.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What is the default summary mode?', ['full', 'compact', 'legacy', 'disabled'], 1, 'Short.', 'full adds groups and scenarios.')
K.quiz('e', 'How do you turn the summary off in k6 v2?', ['--no-summary', '--summary-mode=disabled', '--quiet', 'It cannot be turned off'], 1, 'Mode.', '--no-summary was removed in v2.0.')
K.quiz('e', 'Which function builds a custom report?', ['handleReport', 'handleSummary', 'teardown', 'summary'], 1, 'handle.', 'It gets the data object.')
K.quiz('m', 'In the object returned by handleSummary, what does the key stdout mean?', ['A file named stdout', 'Print the value to standard output', 'Send to the cloud', 'Nothing'], 1, 'Terminal.', 'Other keys are file paths.')
K.quiz('m', 'Which option sets the Trend columns in the summary?', ['summaryTimeUnit', 'summaryTrendStats', 'trendColumns', 'thresholds'], 1, 'Stats.', 'For example p(99).')
K.quiz('m', 'Where are the threshold results inside data?', ['data.thresholds', 'data.metrics.<name>.thresholds', 'data.root_group', 'data.state'], 1, 'Per metric.', 'Each rule has ok true or false.')
K.quiz('m', 'Which summary mode shows results per group and scenario?', ['compact', 'full', 'disabled', 'legacy'], 1, 'Full.', 'Handy to find the slow journey.')
K.quiz('h', 'You return only summary.json from handleSummary. What prints at the end?', ['The normal summary', 'Nothing from the summary, because returning a map replaces the default', 'An error', 'Only thresholds'], 1, 'Replaced.', 'Add stdout to keep printing something.')
K.quiz('h', 'How long may handleSummary run by default?', ['10 s', '60 s', '120 s', 'unlimited'], 2, 'Two minutes.', 'handleSummaryTimeout changes it since v2.2.')
K.quiz('x', 'Interview: how would you track performance across releases with k6 alone?', ['Read the terminal each time', 'Write summary.json with handleSummary for every run, tagged with the build id, store it, and chart p(95), error rate and throughput over time', 'Keep screenshots', 'Use --summary-mode legacy'], 1, 'History.', 'Or stream to Prometheus or Grafana Cloud k6.')

K.calc('e', 'A summary shows 2,400 requests in 120 s. Requests per second?', '20', 'Divide.', ['2400.', '÷ 120 s.', eq('20 per second')], check=20)
K.calc('e', 'checks passes 1,188, fails 12. Rate in percent?', '99', 'Passes ÷ total.', ['Total 1200.', '1188 ÷ 1200.', eq('99%')], check=99)
K.calc('m', 'p(95) was 180 ms last build and 207 ms now. Percent change? 1 decimal.', '15.0', 'Change ÷ old.', ['207 − 180 = 27.', '27 ÷ 180 = 0.15.', eq('+15.0%')], check=15)
K.calc('m', 'summaryTrendStats has 4 stats and the test has 5 Trend metrics. How many numbers in the Trend lines?', '20', 'Multiply.', ['4 per metric.', '5 metrics.', eq('20')], check=20)
K.calc('h', 'A threshold p(95)<200 failed at 230 ms. By how many percent did it miss? 1 decimal.', '15.0', 'Over ÷ limit.', ['230 − 200 = 30.', '30 ÷ 200.', eq('15.0%')], check=15)
K.calc('h', 'A 30 day history keeps one 40 KB summary.json per build, 12 builds a day. Size in MB? Use 1 MB = 1000 KB.', '14.4', 'Count × size.', ['30 × 12 = 360 files.', '360 × 40 KB = 14,400 KB.', eq('14.4 MB')], check=14.4)

K.must('Modes', '--summary-mode compact (default), full or disabled. --no-summary and legacy are gone since v2.0.')
K.must('Trend columns', "summaryTrendStats: ['avg', 'p(95)', 'p(99)', 'max'], summaryTimeUnit: 'ms'.")
K.must('handleSummary', "return { stdout: text, 'summary.json': JSON.stringify(data) }. Replaces the default output.")
K.must('Data', 'data.metrics[name].type, .values, .thresholds[rule].ok, data.root_group, data.state.')
K.must('Export', '--summary-export works but is discouraged. handleSummaryTimeout defaults to 120s.')

T = K.topic(
    slug='k6-summary', topic='k6-summary', step=(11, 'Reading results', 'k6-r11', 'Read and shape the summary, write reports, and stream every sample to files and dashboards.', 'Advanced'),
    title='The end of test summary and custom reports', short='Summary and reports', badge='11.1', minutes=40,
    lead='Read the k6 summary in compact and full mode, pick the Trend statistics and time unit, and write your own reports to the terminal and files with handleSummary and its data object.',
    desc='k6 end of test summary, --summary-mode compact full disabled, summaryTrendStats, summaryTimeUnit, handleSummary, custom report, summary.json, textSummary, HTML report',
    summary='Summary modes, Trend statistics and custom reports with handleSummary.',
    keywords=['summary', 'handleSummary', 'summaryTrendStats', 'report', 'summary-mode'],
    recap='<p>The summary is the scorecard of a test. Shape it with summary options, or replace it with handleSummary to write reports for people and tools.</p>',
    added='2026-12-03')
