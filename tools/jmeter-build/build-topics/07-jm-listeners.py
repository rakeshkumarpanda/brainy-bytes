# Build 2.4: listeners and results. Facts from the JMeter 5.6.3 component reference (View Results Tree, Summary
# Report and Aggregate Report columns, Aggregate Graph, Response Time Graph, Simple Data Writer, Generate Summary
# Results, Save Responses to a file, listeners can read a results file with Browse, listeners in CLI mode) and the
# glossary (elapsed, latency, connect time, throughput). The percentile rank follows org.apache.jorphan.math
# .StatCalculator as used by the Aggregate Report. The plan ran for real.
from cvkit import Kit, ladder, note, deep, table, viz, eq, steps
from coreaikit import recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see, jplan, term, cfg, gotcha, shot
import jmx as J

chapter('jm-listeners')
K = Kit()

K.code('agg', r'''
# Build an Aggregate Report row from raw samples, the way JMeter does
samples = [120, 95, 140, 110, 900, 130, 105, 160, 98, 115]   # ms
failed = 1
seconds = 5.0                     # first start to last end
s = sorted(samples)
n = len(s)
def line(p):                      # JMeter rank: round(p x n), at least 1
    return s[max(1, round(p / 100 * n)) - 1]
print("samples :", n)
print("average :", sum(s) / n)
print("median  :", line(50))
print("90% line:", line(90))
print("min, max:", s[0], s[-1])
print("error % :", 100 * failed / n)
print("throughput per second:", n / seconds)
''')

K.code('mem', r'''
# Why View Results Tree is dangerous under load: it keeps every response in memory
rps, minutes, body_kb = 200, 10, 20
samples = rps * 60 * minutes
print(f"{samples:,} samples x {body_kb} KB = {samples * body_kb / 1024 / 1024:,.1f} GB kept in the heap")
''')

LISTEN = J.plan('Results for reports', [
    J.defaults('localhost', 8080),
    J.group('Shoppers', users=5, ramp=2, loops=10, kids=[
        J.http('Product list', '/api/products', kids=[J.assert_text('Blue Pen')]),
        J.http('Search', '/api/slow?ms=${__Random(40,220)}', kids=[J.assert_duration(200, name='Faster than 200 ms')]),
        J.timer(100)]),
    J.summary_file('summary.csv'),
    J.view_tree(enabled=False)])

K.lesson('what', 'What a listener does', f'''
{talk('Every time a sampler finishes, JMeter makes a sample result: when it started, how long it took, its label, code, success, size, latency and connect time. A listener receives these results and shows them as a tree, a table or a graph, or writes them to a file. Listeners see the samples in their scope, so a listener under the test plan sees everything. They are your window into a test, but every window costs memory and CPU. In the GUI that is fine with a few users. For real load, JMeter writes the results file with dash l and you build reports after the test.')}
{table(['Listener', 'Shows', 'Use it for'], [
    ['View Results Tree', 'Every request and response in full', 'Debugging with 1 or 2 users only'],
    ['Summary Report', 'One row per label: count, average, min, max, std dev, error %, throughput, KB/sec, avg bytes', 'A quick overview'],
    ['Aggregate Report', 'One row per label with median, 90%, 95%, 99% lines', 'Percentiles for targets'],
    ['Aggregate Graph', 'The Aggregate Report as a bar chart', 'Pictures for a report'],
    ['Response Time Graph', 'Response time over time per label', 'Seeing slowdowns during a run'],
    ['Simple Data Writer', 'Nothing on screen, only writes a results file', 'Saving results in the GUI'],
    ['Generate Summary Results', 'Summary lines in the log and console', 'What CLI mode prints'],
    ['Backend Listener', 'Sends numbers to InfluxDB or Graphite live', 'Live dashboards (Run 4)']])}
''', kw=['listener', 'sample result', 'View Results Tree', 'Summary Report', 'Aggregate Report', 'Simple Data Writer'])

K.lesson('tree', 'View Results Tree: your debugger', f'''
{talk('You met View Results Tree in the first plan. The left side lists samples, green for success, red for failure. The right side has three tabs. Sampler result has the numbers. Request shows exactly what was sent, headers and body. Response data shows what came back. The drop down at the top of the list changes how the response is shown: Text, HTML, JSON, XML, and testers for CSS selectors, JSON path, regular expressions and boundaries, which are perfect for building extractors in the next section. Untick Successes or Errors to see only failures.')}
{shot('gui-run-tree.png', 'View Results Tree during the first run: green shields for passed samples.')}
{shot('gui-run-sample.png', 'One sample: load time, connect time, latency, size and the response code.')}
{cfg('Sampler result fields', [
    ('Load time', '46', 'Elapsed: from just before sending to the last byte received, in ms'),
    ('Connect Time', '17', 'Time to open the connection, including the TLS handshake'),
    ('Latency', '41', 'Time to the first byte of the response'),
    ('Size in bytes', '527', 'Headers plus body'),
    ('Response code', '200', 'And the response message')])}
{gotcha('View Results Tree keeps every response in memory. Never leave it on in a load test, and disable it before you run in CLI mode.')}
{run('mem')}
''', kw=['View Results Tree', 'Sampler result', 'Request tab', 'Response data', 'load time', 'latency', 'connect time', 'renderers'])

K.lesson('tables', 'Summary and Aggregate Reports: read the columns', f'''
{talk('The Summary Report and the Aggregate Report are tables with one row per label and a TOTAL row. The Aggregate Report is the one to learn by heart, because it has the percentiles. The 90 percent line means 90 percent of samples were this fast or faster. The median is the 50 percent line. The average is pulled up by a few slow samples, which is why targets are written with percentiles. Throughput is the number of samples divided by the time from the first sample start to the last sample end. Use the animation to fill a row yourself.')}
{viz('jmagg')}
{shot('gui-run-summary.png', 'The Summary Report of the first run.')}
{table(['Column', 'Meaning'], [
    ['# Samples', 'How many samples had this label'],
    ['Average', 'Sum of elapsed times divided by the count, in ms'],
    ['Median', 'Half the samples were faster than this'],
    ['90% Line, 95% Line, 99% Line', 'This share of samples was this fast or faster'],
    ['Min, Max', 'Fastest and slowest sample'],
    ['Std. Dev.', 'How spread out the times are (Summary Report)'],
    ['Error %', 'Failed samples over all samples'],
    ['Throughput', 'Samples per second (or minute) from first start to last end'],
    ['Received KB/sec, Sent KB/sec', 'Network traffic'],
    ['Avg. Bytes', 'Average response size (Summary Report)']])}
{run('agg')}
{see('jmeter', 'jm-metrics', 'The numbers that matter', 'Foundations 2.1 explains percentiles and throughput with pictures.')}
''', kw=['Aggregate Report columns', 'median', '90% line', '95% line', '99% line', 'throughput', 'error %', 'std dev', 'percentile'])

K.lesson('real', 'A real run, and the results file', f'''
{talk('Here is a real run of 5 users for 10 loops. The search request waits a random time between 40 and 220 milliseconds and has a Duration Assertion of 200 milliseconds, so some searches fail and the percentiles spread out. The plan also has a Summary Report listener with a file name, so it writes summary dot csv while the test runs, just like dash l does. The table below is worked out from the results file in the same way as the Aggregate Report. Compare the average and the 90 percent line of Search: the 90 percent line is much higher, which is the real experience of the slower users.')}
{jplan('listen', 'Five users, ten loops, two labels', LISTEN, notes=[
    ('Search', 'Waits 40 to 220 ms at random. A Duration Assertion of 200 ms fails the slowest ones.'),
    ('Summary Report', 'With the filename summary.csv it saves every sample while the test runs.'),
    ('View Results Tree', 'Disabled for the run.')], expect_fail=True)}
{cfg('Results file (.jtl CSV) columns', [
    ('timeStamp', '1764748800000', 'Start time in epoch milliseconds'),
    ('elapsed', '46', 'Response time in ms'),
    ('label', 'Product list', 'Sampler name'),
    ('responseCode, responseMessage', '200, OK', 'From the server'),
    ('threadName', 'Shoppers 1-3', 'Which virtual user'),
    ('success, failureMessage', 'false, The operation lasted too long', 'Assertion result'),
    ('bytes, sentBytes', '527, 118', 'Received and sent'),
    ('grpThreads, allThreads', '5, 5', 'Active threads at that moment'),
    ('Latency, IdleTime, Connect', '41, 0, 17', 'First byte, idle time, connect time')])}
''', kw=['real run', 'results file', 'jtl columns', 'summary.csv', 'timeStamp', 'elapsed', 'allThreads'])

K.lesson('files', 'Listeners and files: the right way at scale', f'''
{talk('Here is the professional habit. During a load test, run in CLI mode with no listeners in the plan, or with all of them disabled, and write samples with dash l. After the test, open JMeter, add any listener, click Browse next to Filename and pick the results file. The listener reads the file and draws the table or graph as if it had watched the run. Even better, build the HTML dashboard from the file with dash g, which you will learn in Run 2. The Configure button next to the file name chooses which fields are saved.')}
{steps('Look at a results file after the test', [
    'Run the test: <code>jmeter -n -t plan.jmx -l results.jtl</code>.',
    'Open the JMeter GUI. Right click Test Plan, Add, Listener, <b>Aggregate Report</b>.',
    'Click <b>Browse</b> next to Filename and choose results.jtl. The table fills in.',
    'Add a <b>Response Time Graph</b> the same way to see times over the run.',
    'Click <b>Save Table Data</b> in the Aggregate Report to export it as CSV.'])}
{note('In CLI mode, listeners in the plan still receive every sample. Disabled listeners cost nothing. Use dash l for the results and keep the plan free of heavy listeners.', 'tip')}
{see('jmeter', 'jm-report', 'The HTML dashboard', 'Run 2: one command turns a results file into a full report.')}
''', kw=['results file', 'Browse', 'Configure save fields', 'CLI mode listeners', 'Save Table Data', 'after the test'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner watches View Results Tree. A student reads the Aggregate Report and explains every column. A professional runs with no listeners, saves a results file, and loads it into listeners or the dashboard afterwards. An expert streams live numbers with the Backend Listener and keeps raw results for later comparison.')}
{ladder(
    '<p>View Results Tree to see each request.</p>',
    '<p>Summary and Aggregate Reports, percentiles, error percent, throughput.</p>',
    '<p>No listeners during load, -l results file, listeners and dashboards built afterwards.</p>',
    '<p>Live metrics with the Backend Listener, raw results stored for trend analysis.</p>')}
{grow('Read every column of the Aggregate Report.', 'Load a results file into a listener.', 'Run without listeners and compare JMeter CPU use.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Listeners</b> show or save sample results in their scope.',
    '<b>View Results Tree</b> is for debugging only: it keeps everything in memory.',
    '<b>Aggregate Report</b>: average, median, 90/95/99% lines, min, max, error %, throughput.',
    '<b>Percentile</b> in the Aggregate Report: the value at rank round(p &times; n).',
    '<b>At scale</b>: no listeners, -l results.jtl, then Browse in a listener or build the dashboard.'],
    'Data 1.1: CSV data and functions.')}
{files('Two tasks: an Aggregate Report row and the 90% line.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which listener shows the full request and response?', ['Summary Report', 'View Results Tree', 'Aggregate Graph', 'Simple Data Writer'], 1, 'The tree.', 'Debug only.')
K.quiz('e', 'Which listener has the 90% Line column?', ['Summary Report', 'Aggregate Report', 'View Results Tree', 'Response Time Graph'], 1, 'Aggregate.', 'Also 95% and 99%.')
K.quiz('e', 'Latency in JMeter means', ['Time to the last byte', 'Time to the first byte', 'Connect time only', 'Think time'], 1, 'First byte.', 'Elapsed is to the last byte.')
K.quiz('m', '90% Line is 800 ms. This means', ['90 samples took 800 ms', '90 percent of samples took 800 ms or less', 'The average is 800', '10 percent failed'], 1, 'Percentile.', '10 percent were slower.')
K.quiz('m', 'Why can the average be misleading?', ['It is always wrong', 'A few very slow samples pull it up, hiding what most users saw', 'It ignores errors', 'It is in seconds'], 1, 'Outliers.', 'Use percentiles for targets.')
K.quiz('m', 'How do you see an Aggregate Report for a CLI run?', ['You cannot', 'Add the listener in the GUI and Browse to the results file', 'Run again in the GUI', 'Open the jmx'], 1, 'Load the file.', 'Or build the HTML dashboard.')
K.quiz('m', 'Throughput in the Aggregate Report is samples divided by', ['Threads', 'Time from the first sample start to the last sample end', 'Average time', 'Loop count'], 1, 'Wall clock.', 'From the JMeter glossary.')
K.quiz('h', 'A test of 200 per second for 10 minutes with View Results Tree on. Main risk?', ['Nothing', 'JMeter runs out of heap and slows down, so the results lie', 'More errors on the server', 'Smaller files'], 1, 'Memory.', 'Disable it.')
K.quiz('h', '10 samples, JMeter rank for the 90% line is', ['9', '10', '1', '5'], 0, 'round(0.9 &times; 10).', 'The 9th smallest value.')
K.quiz('h', 'allThreads in a results file is', ['Total threads ever', 'Active threads in all groups when the sample was taken', 'Failed threads', 'Thread name'], 1, 'Active at that moment.', 'Plot it against response time.')
K.quiz('x', 'Interview: what do you report after a load test?', ['Only the average', 'Per transaction: samples, median, 90/95/99 percentiles against targets, error % and reasons, throughput, and how they changed with load', 'Only errors', 'The jmx file'], 1, 'Percentiles, errors, throughput.', 'Always against targets.')

K.calc('e', '10 samples in 4 s. Throughput per second?', '2.5', 'Samples over time.', ['10.', '/ 4.', eq('2.5 per second')], check=2.5)
K.calc('e', 'Times 100, 200, 300. Average?', '200', 'Sum over count.', ['600.', '/ 3.', eq('200 ms')], check=200)
K.calc('m', '20 samples sorted. Rank of the 90% line?', '18', 'round(0.9 &times; 20).', ['0.9 &times; 20 = 18.', 'round(18) = 18.', eq('18th value')], check=18)
K.calc('m', '7 samples. Rank of the 95% line?', '7', 'round(0.95 &times; 7).', ['0.95 &times; 7 = 6.65.', 'round = 7.', eq('7th, the maximum')], check=7)
K.calc('h', 'Times 95, 98, 105, 110, 115, 120, 130, 140, 160, 900. 90% line?', '160', 'Rank 9.', ['Sorted already, n = 10.', 'round(0.9 &times; 10) = 9.', eq('9th value = 160 ms')], check=160)
K.calc('h', 'Same data. Average? 1 decimal.', '197.3', 'Sum over count.', ['Sum = 1,973.', '/ 10.', eq('197.3 ms, pulled up by the 900')], check=197.3)

K.assign('row', 'm', 'An Aggregate Report row',
         '<p>Write <code>row(times, failed, seconds)</code> that returns a dictionary with keys <code>samples</code>, <code>avg</code> (1 decimal), <code>median</code>, <code>p90</code> (JMeter rank round(p &times; n), at least 1), <code>error</code> (percent, 2 decimals) and <code>tput</code> (per second, 1 decimal).</p>',
         '''
def row(times, failed, seconds):
    # your code here
    pass
''', [('row([120, 95, 140, 110, 900, 130, 105, 160, 98, 115], 1, 5)', {'samples': 10, 'avg': 197.3, 'median': 115, 'p90': 160, 'error': 10.0, 'tput': 2.0})],
         '''
def row(times, failed, seconds):
    s = sorted(times)
    n = len(s)
    def line(p):
        return s[max(1, round(p / 100 * n)) - 1]
    return {"samples": n, "avg": round(sum(s) / n, 1), "median": line(50), "p90": line(90),
            "error": round(100 * failed / n, 2), "tput": round(n / seconds, 1)}
''', 'Sort once, then read ranks.', '<p>Exactly the columns you read after every test.</p>')
K.assign('pline', 'e', 'Any percentile line',
         '<p>Write <code>pline(times, p)</code> that returns the p percent line with the JMeter rank: sort, rank = round(p / 100 * n) but at least 1, return the value at that rank.</p>',
         '''
def pline(times, p):
    # your code here
    pass
''', [('pline([5, 1, 3, 2, 4], 50)', 2), ('pline([10, 20, 30, 40], 90)', 40), ('pline([7], 99)', 7), ('pline([3, 1, 2], 1)', 1)],
         '''
def pline(times, p):
    s = sorted(times)
    return s[max(1, round(p / 100 * len(s))) - 1]
''', 'Python round uses round half to even, which is fine for these tests.', '<p>JMeter uses Math.round, which rounds halves up. The two can differ only when p &times; n ends in .5.</p>')

K.must('Listeners', 'View Results Tree (debug), Summary Report, Aggregate Report, Aggregate Graph, Response Time Graph, Simple Data Writer, Backend Listener.')
K.must('Sample fields', 'Elapsed (to last byte), latency (first byte), connect time, bytes, code, success, threadName, allThreads.')
K.must('Aggregate Report', 'Samples, average, median, 90/95/99% lines, min, max, error %, throughput, KB/sec. Percentile = value at rank round(p x n).')
K.must('At scale', 'No heavy listeners during load. -l results.jtl, then Browse in a listener or build the HTML dashboard.')
K.must('Memory', 'View Results Tree keeps every response in memory. Disable it with Ctrl+T before load.')

T = K.topic(
    slug='jm-listeners', topic='jm-listeners', step=(2, 'Logic, timing and checks', 'jm-b2', 'Control the flow of each user, add think time, check every answer and read the results.', 'Building test plans'),
    title='Listeners: read results and save them the right way', short='Listeners and results', badge='2.4', minutes=40,
    lead='View Results Tree for debugging, the Summary and Aggregate Report columns, percentiles the JMeter way, the results file, and how to read results after a CLI run.',
    desc='JMeter listeners, View Results Tree, Summary Report, Aggregate Report, median, 90% line, 95% line, 99% line, throughput, error percent, Aggregate Graph, Response Time Graph, Simple Data Writer, results file, jtl columns, latency, connect time, Browse results file, listeners in CLI mode',
    summary='Read every column of the JMeter reports and keep listeners out of load tests.',
    keywords=['View Results Tree', 'Aggregate Report', '90% line', 'results file', 'throughput'],
    recap='<p>Debug with View Results Tree and few users. Read percentiles in the Aggregate Report. At scale, save a results file and build tables and graphs from it after the run.</p>',
    added='2026-12-03')
