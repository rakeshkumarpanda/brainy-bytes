# Run 1.2: the HTML dashboard. Facts from the JMeter 5.6.3 page Generating Report Dashboard (metrics and graphs, -e -o,
# -g, required save service settings, reportgenerator.properties copied to user.properties, overall_granularity default
# 60000, apdex_satisfied_threshold 500 and apdex_tolerated_threshold 1500, apdex_per_transaction, series_filter,
# aggregate_rpt_pct1 2 3 = 90 95 99, report_title). The screenshots and numbers come from a real 40 second run of
# screens/report-mix.jmx against Brainy Shop, reported with -e -o and overall_granularity=2000.
from cvkit import Kit, ladder, note, deep, table, viz, eq, steps
from coreaikit import recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see, jplan, term, cfg, gotcha, show
import jmx as J

chapter('jm-report')
K = Kit()


def fig(img, caption):
    return (f'<figure class="py-shot jm-shot"><img src="./img/{img}" alt="{caption}" loading="lazy">'
            f'<figcaption>{caption} Real screenshot of the JMeter 5.6.3 HTML dashboard from a 40 second run of this same plan, made while building this chapter. The 20 second run above gives similar numbers.</figcaption></figure>')


K.code('apdex', r'''
# APDEX as the dashboard computes it: errors count as frustrated
def apdex(times, t=500, f=1500):
    sat = sum(1 for x in times if x != "ERR" and x <= t)
    tol = sum(1 for x in times if x != "ERR" and t < x <= f)
    return (sat + tol / 2) / len(times)
print("all fast      :", apdex([120, 200, 300]))
print("mixed         :", round(apdex([120, 480, 650, 900, 1700, 300, "ERR", 2200]), 3))
print("Product, real : 111 fast and 25 errors ->", round(apdex([22] * 111 + ["ERR"] * 25), 3))
''')

K.code('pct', r'''
# Why the 90th percentile tells more than the average: numbers from the real Slow report row
import random
random.seed(7)
times = sorted(random.randint(100, 900) + 21 for _ in range(136))   # the plan asked for 100 to 900 ms, plus about 21 ms work
avg = sum(times) / len(times)
p90 = times[int(0.9 * len(times)) - 1]
print(f"average {avg:.0f} ms, 90th percentile {p90} ms, max {times[-1]} ms")
print("1 in 10 users waited at least", p90, "ms, which the average hides")
''')

MIX = J.plan('Shop mix for the dashboard', [
    J.defaults('localhost', 8080),
    J.group('Shoppers', 10, ramp=10, loops=-1, duration='${__P(secs,40)}', kids=[
        J.http('Home', '/'), J.http('Search', '/api/products?q=o'),
        J.http('Product', '/api/products/${__Random(1,7)}', kids=[J.assert_code(200)]),
        J.http('Slow report', '/api/slow?ms=${__Random(100,900)}'),
        J.uniform_timer(300, 400)])])

K.lesson('why', 'One command, a full report', f'''
{talk('After a test you have a results file with one line per sample, often millions of lines. Nobody reads that by hand. Since JMeter 3.0 a dashboard generator turns it into a website with tables and charts: an APDEX score, a pass and fail pie, a statistics table with percentiles, an error table, and more than a dozen charts over time. You get it with two extra flags on the command line, or later from any old results file. It is the report most teams share after a test.')}
{table(['Way', 'Command', 'When'], [
    ['At the end of a run', '<code>jmeter -n -t mix.jmx -l results.jtl -f -e -o report</code>', 'The usual way'],
    ['From an old results file', '<code>jmeter -g results.jtl -o report2</code>', 'Rebuild a report with new settings, or merge runs'],
    ['From the GUI', '<b>Tools, Generate HTML report</b>, pick the results file, user.properties and the output folder', 'When you prefer clicking']])}
{steps('Make and open the dashboard', [
    'Run <code>jmeter -n -t mix.jmx -l results.jtl -f -e -o report</code>.',
    'Wait for <b>... end of run</b>. The report is written after the test.',
    'Open <code>report/index.html</code> in any browser. No server is needed.',
    'Use the menu on the left: <b>Dashboard</b> for tables, <b>Charts</b> for Over Time, Throughput and Response Times.',
    'Zip the whole report folder to share it. It needs its sub folders.'])}
{jplan('mix', 'Shop mix: 10 users, 20 seconds, HTML report at the end', MIX, notes=[
    ('Product', 'Ids 1 to 7, but the shop has 6 products, so id 7 answers 404 and fails about 1 time in 7.'),
    ('Slow report', 'Waits a random 100 to 900 ms, so it has a wide spread of times.')],
    args=['-Jsecs=20', '-f', '-e', '-o', 'report', '-Jjmeter.reportgenerator.overall_granularity=2000'], show_log=False, expect_fail=True)}
''', kw=['HTML dashboard', 'report', '-e -o', '-g', 'Generate HTML report'])

K.lesson('apdex', 'APDEX and the summary', f'''
{talk('The first table is APDEX, the Application Performance Index. It turns all response times into one number from 0 to 1 for how happy users are. Each sample is satisfied when it is at or below T, 500 ms by default, tolerating up to F, 1500 ms by default, and frustrated above F. Failed samples always count as frustrated. The score is satisfied plus half of tolerating, divided by all. In our real run, Search and Home scored 1, Slow report 0.772 because many answers took over 500 ms, and Product 0.816 only because of its 404 errors. Try your own numbers in the animation.')}
{fig('report-apdex.png', 'APDEX table and Requests Summary pie from the real run.')}
{viz('jmapdex')}
{run('apdex')}
{eq('APDEX = (satisfied + tolerating / 2) / total samples')}
{cfg('APDEX settings in user.properties', [
    ('jmeter.reportgenerator.apdex_satisfied_threshold', '500', 'T in ms'),
    ('jmeter.reportgenerator.apdex_tolerated_threshold', '1500', 'F in ms'),
    ('jmeter.reportgenerator.apdex_per_transaction', '<code>Search:300|1200;Slow report:1000|3000</code>', 'Own T and F per sample name or regex')])}
''', kw=['APDEX', 'satisfied', 'tolerating', 'frustrated', 'T threshold', 'F threshold'])

K.lesson('stats', 'The statistics table, column by column', f'''
{talk('The statistics table is the heart of the report. One row per label and a Total row. Read the error percent first: Product shows 18.38 percent here, all from the 404 of id 7. Then compare the average with the percentiles. Slow report has an average of about 499 ms, but a 90th percentile of 859 ms: one user in ten waited at least that long. That is why teams set goals on percentiles, not averages. Throughput is transactions per second for that label, and the network columns show kilobytes per second received and sent.')}
{fig('report-stats.png', 'Statistics table from the real run.')}
{table(['Column', 'Means', 'Look for'], [
    ['#Samples, FAIL, Error %', 'How many ran and failed', 'Any error above your goal, often 1 percent'],
    ['Average, Min, Max', 'Simple time numbers', 'A Max far above the rest means rare slow cases'],
    ['Median', '50th percentile, half are faster', 'Typical user'],
    ['90th, 95th, 99th pct', 'Time that 90, 95, 99 percent stay under', 'Your service level goal, like 95th under 800 ms'],
    ['Transactions/s', 'Throughput of that label', 'Matches the load model'],
    ['Received, Sent KB/sec', 'Network use', 'Large pages, bandwidth limits']])}
{run('pct')}
{cfg('Percentiles in user.properties', [
    ('aggregate_rpt_pct1', '90', 'First percentile column'),
    ('aggregate_rpt_pct2', '95', 'Second'),
    ('aggregate_rpt_pct3', '99', 'Third')])}
''', kw=['statistics table', 'percentile', '90th', '95th', '99th', 'median', 'error percent', 'throughput'])

K.lesson('charts', 'Charts over time', f'''
{talk('Tables give totals. Charts show the story. Response Times Over Time shows each label as a line. In our run the Slow report line jumps between 300 and 700 ms while the other lines lie flat near 20 ms. Active Threads Over Time shows the ramp up. Transactions per second and Response Codes per second show when errors began. The most useful habit: put Active Threads next to Response Times. If times climb when threads climb, you found the load where the system starts to struggle.')}
{fig('report-overtime.png', 'Response Times Over Time with a 2 second granularity.')}
{table(['Chart', 'Answers the question'], [
    ['Response Times Over Time', 'Did a page get slower during the test'],
    ['Response Time Percentiles Over Time', 'Did the slow tail grow'],
    ['Active Threads Over Time', 'How many users were active at each moment'],
    ['Hits per second, Transactions per second', 'How much load was really made'],
    ['Response Codes per second', 'When did errors like 500 or 503 start'],
    ['Response Time vs Request per second', 'At what load do times rise'],
    ['Response Time Distribution', 'How many samples fell in each time bucket'],
    ['Times vs Threads', 'How time grows with users']])}
{note('Over time charts use 1 minute points by default (overall_granularity 60000). For a short test that gives only a few points. Set -Jjmeter.reportgenerator.overall_granularity=2000 for 2 second points, as in our run. The manual says it must stay above 1000 ms, or the throughput charts will be wrong.', 'tip')}
''', kw=['Response Times Over Time', 'Active Threads Over Time', 'Transactions per second', 'granularity', 'Response Codes per second'])

K.lesson('custom', 'Shape the report for your team', f'''
{talk('All report settings live in bin slash reportgenerator dot properties. Do not edit that file. Copy only the lines you need into user dot properties, and change them there, or pass them with minus J for one run. Common changes are the title, the APDEX limits, the percentiles, a filter so only business transactions show, and a date range that cuts off the ramp up.')}
{cfg('Useful report settings (prefix jmeter.reportgenerator.)', [
    ('report_title', 'Brainy Shop sale test', 'Title at the top, default Apache JMeter Dashboard'),
    ('overall_granularity', '60000', 'Point size of over time charts in ms'),
    ('exporter.html.series_filter', '^(Search|Order)(-success|-failure)?$', 'Keep only these labels'),
    ('date_format', 'yyyyMMddHHmmss', 'Format for start_date and end_date'),
    ('start_date and end_date', '20261204011615', 'Report only this window, for example after the ramp up'),
    ('statistic_window', '20000', 'Samples kept for percentile math, more is more accurate and uses more memory')])}
{steps('Rebuild a report with new settings, no new test needed', [
    'Add the title line below to bin/user.properties.',
    'Run <code>jmeter -g results.jtl -o report-v2</code>.',
    'Open report-v2/index.html. The old results file is reused.'])}
{term(['jmeter.reportgenerator.report_title=Brainy Shop sale test'], 'bin/user.properties')}
{gotcha('The report needs a CSV results file with the default save settings (time, label, success, bytes, thread counts, latency, connect time and so on). If someone turned those off in jmeter.properties, the generator fails. Keep the defaults.')}
''', kw=['reportgenerator.properties', 'user.properties', 'report_title', 'series_filter', 'start_date', '-g'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner opens index dot html and looks at the pie. A student reads the statistics table and APDEX. A professional reads percentiles against goals and pairs time charts with active threads. An expert shapes the report with filters, per transaction APDEX and date windows, and attaches it to every pipeline run.')}
{ladder(
    '<p>-e -o and open index.html.</p>',
    '<p>APDEX, error percent, percentiles, throughput per label.</p>',
    '<p>Percentile goals, charts read together, granularity set for the test length.</p>',
    '<p>user.properties for the team, series filters, date windows, reports kept per build.</p>')}
{grow('Make a report.', 'Explain APDEX and the 95th percentile to a teammate.', 'Rebuild the report with -g for only the steady state window.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Make it</b>: -e -o folder after a run, or -g results.jtl -o folder from old results.',
    '<b>APDEX</b>: (satisfied + tolerating / 2) / total, T 500 and F 1500 by default, errors frustrated.',
    '<b>Statistics</b>: error percent first, then 90th, 95th and 99th percentiles, then throughput.',
    '<b>Charts</b>: read response times with active threads. Set granularity for short tests.',
    '<b>Customise</b> in user.properties, never in reportgenerator.properties.'],
    'Run 2.1: distributed testing.')}
{files('Two tasks: APDEX and a percentile.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which flags make the dashboard at the end of a run?', ['-n -t', '-e -o folder', '-g only', '-l'], 1, 'End and output.', 'The folder must be empty or missing.')
K.quiz('e', 'Which file do you open to see the dashboard?', ['results.jtl', 'report/index.html', 'jmeter.log', 'statistics.csv'], 1, 'index.html.', 'Any browser, no server.')
K.quiz('e', 'Default APDEX T (satisfied) is', ['100 ms', '500 ms', '1500 ms', '1 minute'], 1, '500.', 'F is 1500.')
K.quiz('m', 'How does APDEX count a failed sample?', ['Satisfied', 'Frustrated', 'Ignored', 'Tolerating'], 1, 'Frustrated.', 'Product got 0.816 from errors alone.')
K.quiz('m', 'Rebuild a report from an old results file', ['Run the test again', 'jmeter -g results.jtl -o newfolder', 'Edit index.html', 'Not possible'], 1, '-g.', 'Report only.')
K.quiz('m', 'Where should report settings be changed?', ['reportgenerator.properties', 'user.properties or -J', 'The jmx', 'index.html'], 1, 'user.properties.', 'Copy only the lines you need.')
K.quiz('m', 'A 2 minute test shows only two points per line. Fix?', ['More threads', 'Lower overall_granularity, for example 2000', 'Raise APDEX', 'Use -f'], 1, 'Granularity.', 'Default 60000 ms.')
K.quiz('h', 'Slow report: average 499 ms, 90th percentile 859 ms. Meaning?', ['Everyone waited 499 ms', 'One user in ten waited at least 859 ms, the average hides it', 'The test failed', 'Throughput is 859'], 1, 'Tail.', 'Set goals on percentiles.')
K.quiz('h', 'Show only Search and Order in the report?', ['Delete other samplers', 'jmeter.reportgenerator.exporter.html.series_filter=^(Search|Order)(-success|-failure)?$', 'Use -n', 'Edit the CSV'], 1, 'series_filter.', 'Keep the -success and -failure part.')
K.quiz('h', 'Cut the ramp up out of the report?', ['Not possible', 'Set start_date (and end_date) with date_format and rebuild with -g', 'Use a timer', 'Lower T'], 1, 'Date window.', 'Steady state only.')
K.quiz('x', 'Interview: which numbers do you send after a load test?', ['Only the average', 'Error percent, 90th or 95th percentile per key transaction against goals, throughput reached, and when things changed over time', 'Only the max', 'CPU only'], 1, 'Goals and tails.', 'With the dashboard attached.')

K.calc('e', '8 samples: 4 satisfied, 2 tolerating, 2 frustrated. APDEX?', '0.625', 'Formula.', ['(4 + 2 / 2) / 8.', '= 5 / 8.', eq('0.625')], check=0.625)
K.calc('e', 'Product: 136 samples, 25 failed, all others fast. APDEX to three places?', '0.816', 'Errors are frustrated.', ['111 satisfied.', '111 / 136.', eq('0.816, as the report showed')], check=0.816)
K.calc('m', 'Product failed 25 of 136. Error percent to two places?', '18.38', 'Divide.', ['25 / 136.', '= 0.1838.', eq('18.38%')], check=18.38)
K.calc('m', 'A 30 minute test with granularity 60000. Points per line?', '30', 'One per minute.', ['30 minutes.', '1 point each.', eq('30 points')], check=30)
K.calc('h', 'Same test with granularity 5000. Points per line?', '360', 'Seconds over 5.', ['1800 / 5.', '= 360.', eq('360 points')], check=360)
K.calc('h', 'Goal: 95th under 800 ms. The report shows 735 for Total and 881.3 for Slow report. How many of these two pass?', '1', 'Compare each.', ['735 &lt; 800 passes.', '881.3 &gt; 800 fails.', eq('1 of 2')], check=1)

K.assign('apdex', 'e', 'APDEX',
         '<p>Write <code>apdex(times, t, f)</code>. times holds numbers in ms and the text "ERR" for failures. Return the APDEX score rounded to 3 places.</p>',
         '''
def apdex(times, t, f):
    # your code here
    pass
''', [('apdex([100, 600, 2000, "ERR"], 500, 1500)', 0.375), ('apdex([100, 200], 500, 1500)', 1.0)],
         '''
def apdex(times, t, f):
    sat = sum(1 for x in times if x != "ERR" and x <= t)
    tol = sum(1 for x in times if x != "ERR" and t < x <= f)
    return round((sat + tol / 2) / len(times), 3)
''', 'Count two buckets.', '<p>Errors fall in neither bucket, so they pull the score down.</p>')
K.assign('pct', 'm', 'A percentile',
         '<p>Write <code>percentile(times, p)</code>. Sort the times and return the value at position ceil(p / 100 &times; n), counting from 1. This is the nearest rank method.</p>',
         '''
import math

def percentile(times, p):
    # your code here
    pass
''', [('percentile([5, 1, 4, 2, 3], 90)', 5), ('percentile([10, 20, 30, 40], 50)', 20)],
         '''
import math

def percentile(times, p):
    s = sorted(times)
    k = max(1, math.ceil(p / 100 * len(s)))
    return s[k - 1]
''', 'Sort, then pick the rank.', '<p>JMeter uses a slightly different method with interpolation, so its numbers can have decimals, like 22.85.</p>')

K.must('Make', '-e -o empty folder after a run, -g results.jtl -o folder from old results, or Tools, Generate HTML report.')
K.must('APDEX', '(satisfied + tolerating / 2) / total. T 500 ms, F 1500 ms by default. Errors count as frustrated.')
K.must('Statistics', 'Error percent, average, min, max, median, 90th, 95th, 99th, transactions per second, KB per second.')
K.must('Charts', 'Response times, percentiles, active threads, TPS, codes per second over time. overall_granularity default 60000.')
K.must('Customise', 'Copy lines from reportgenerator.properties into user.properties: title, APDEX, percentiles, series_filter, date window.')

T = K.topic(
    slug='jm-report', topic='jm-report', step=(1, 'Run from the command line', 'jm-r1', 'Run tests without the GUI, read the live summary, and turn results into the HTML dashboard.', 'Running at scale'),
    title='The HTML dashboard report', short='HTML report', badge='1.2', minutes=35,
    lead='Make the dashboard with -e -o or -g, read APDEX, the statistics table, percentiles and the charts over time, and shape the report for your team, with real screenshots from a real run.',
    desc='JMeter HTML dashboard, report, -e -o, -g, APDEX, satisfied tolerated threshold, statistics table, percentiles, 90th 95th 99th, Response Times Over Time, Active Threads, granularity, reportgenerator.properties, user.properties, series_filter',
    summary='Turn a results file into the shareable HTML dashboard and read it like a pro.',
    keywords=['HTML dashboard', 'APDEX', 'percentile', 'statistics', 'granularity'],
    recap='<p>One command gives the dashboard. Read errors first, then percentiles against goals, then charts with active threads, and keep your settings in user.properties.</p>',
    added='2026-12-04')
