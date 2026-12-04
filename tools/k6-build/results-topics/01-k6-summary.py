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
{talk('When a cricket match ends, the scoreboard shows the totals, but the full scorecard has every over. k6 works the same way. By default it prints a compact summary with the most useful numbers. --summary-mode full adds every k6 metric and a separate block for each group and scenario. --summary-mode disabled prints nothing, which is handy when a script writes its own report. The old --no-summary flag and the legacy mode were removed in k6 v2.0.')}
{table(['Mode', 'Shows', 'Use it when'], [
    ['<code>compact</code> (default)', 'thresholds, checks and the key metrics by area', 'almost always'],
    ['<code>full</code>', 'everything in compact, plus all metrics and per group and per scenario results', 'you want to know which journey was slow'],
    ['<code>disabled</code>', 'nothing', 'handleSummary writes your own report']])}
{viz('k6summary')}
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
''', kw=['end of test summary', '--summary-mode', 'compact', 'full', 'disabled', 'removed --no-summary'])

K.lesson('stats', 'Choosing the numbers for Trends', f'''
{talk('By default each Trend line shows avg, min, med, max, p(90) and p(95). Your SLO may talk about p(99), or your team may not care about min. summaryTrendStats picks the columns, and summaryTimeUnit prints every time in one unit so numbers are easy to compare.')}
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
''', kw=['summaryTrendStats', 'summaryTimeUnit', 'p(99) in summary', '--summary-trend-stats'])

K.lesson('handle', 'Your own report with handleSummary', f'''
{talk('handleSummary(data) is called once at the very end. data holds every metric with its values, the thresholds and the checks, as a plain object. Whatever object you return decides where reports go: the key stdout prints to the terminal, stderr to the error stream, and any other key is a file path. Return several keys to write several reports at once, for example a short line for the chat channel and a full JSON file for later.')}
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
{conf('A small HTML report (save as report.html by returning it from handleSummary)', """export function handleSummary(data) {
  const rows = Object.entries(data.metrics)
    .filter(([, m]) => m.type === 'trend')
    .map(([name, m]) => `<tr><td>${name}</td><td>${m.values['p(95)'].toFixed(1)}</td></tr>`)
    .join('');
  return {
    'report.html': `<h1>k6 report</h1><table><tr><th>metric</th><th>p(95) ms</th></tr>${rows}</table>`,
  };
}""", 'javascript')}
{note('To keep the normal text summary as well, the docs import textSummary from the jslib k6-summary library at https://jslib.k6.io/k6-summary/0.0.2/index.js and return it under stdout. handleSummary has 120 seconds to finish by default, which handleSummaryTimeout can change since k6 v2.2.', 'tip')}
''', kw=['handleSummary', 'custom report', 'summary.json', 'stdout key', 'textSummary', 'handleSummaryTimeout'])

K.lesson('data', 'What is inside the data object', f'''
{table(['Path', 'Example', 'Meaning'], [
    ['<code>data.metrics.http_req_duration.type</code>', "'trend'", 'counter, gauge, rate or trend'],
    ['<code>data.metrics.http_req_duration.values</code>', "{ avg, min, med, max, 'p(90)', 'p(95)' }", 'the numbers, using summaryTrendStats'],
    ['<code>data.metrics.http_req_duration.thresholds</code>', "{ 'p(95)&lt;200': { ok: true } }", 'each rule and whether it passed'],
    ['<code>data.metrics.checks.values</code>', '{ rate, passes, fails }', 'check totals'],
    ['<code>data.root_group</code>', 'groups and checks as a tree', 'per group checks'],
    ['<code>data.state</code>', '{ testRunDurationMs, isStdOutTTY }', 'about the run itself']])}
{note('--summary-export file.json still exists, but the docs now discourage it. handleSummary gives the same data and full control.', 'warn')}
''', kw=['summary data object', 'data.metrics', 'root_group', 'summary-export discouraged'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder(
    '<p>Read the compact summary from top to bottom: thresholds, checks, then metrics.</p>',
    '<p>Use full mode for groups and scenarios, and set summaryTrendStats to match your SLOs.</p>',
    '<p>Write handleSummary reports for chat, CI and files, including JUnit or HTML.</p>',
    '<p>Store every summary.json with the commit id, and chart p(95) across builds to catch slow drift.</p>')}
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
{grow('Read the summary.', 'Shape it to your SLOs.', 'Turn it into reports and history.')}
''', kw=['beginner to expert', 'challenge'])

K.lesson('recap', 'Chapter summary', f'''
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
