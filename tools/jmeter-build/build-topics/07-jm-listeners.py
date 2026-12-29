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
<h3>The people at the finish</h3>
<p>At a school race several people are standing at the finish. One shouts each time out loud. One writes everything in a table. One draws a curve for the wall newspaper. One films each runner from all sides. All four are watching the same race. But the one with the camera is standing in the way with her tripod, and since then the runners have been slower.</p>
<p>In JMeter these people are called listeners. Each time a request is finished, there is a slip with the result: start, duration, name, number, right or wrong, size. The slip is passed on to every listener, and each makes something of it.</p>
{table(['Listener', 'Shows', 'Use it for'], [
    ['View Results Tree', 'Every request and response in full', 'Debugging with 1 or 2 users only'],
    ['Summary Report', 'One row per label: count, average, min, max, std dev, error %, throughput, KB/sec, avg bytes', 'A quick overview'],
    ['Aggregate Report', 'One row per label with median, 90%, 95%, 99% lines', 'Percentiles for targets'],
    ['Aggregate Graph', 'The Aggregate Report as a bar chart', 'Pictures for a report'],
    ['Response Time Graph', 'Response time over time per label', 'Seeing slowdowns during a run'],
    ['Simple Data Writer', 'Nothing on screen, only writes a results file', 'Saving results in the GUI'],
    ['Generate Summary Results', 'Summary lines in the log and console', 'What CLI mode prints'],
    ['Backend Listener', 'Sends numbers to InfluxDB or Graphite live', 'Live dashboards (Run 4)']])}
<h3>Which one for what</h3>
<p>Do not learn the list by heart. Remember three questions.</p>
<p>&ldquo;What exactly happened with this one request?&rdquo; View Results Tree, the camera.</p>
<p>&ldquo;How was it on the whole?&rdquo; Summary Report or Aggregate Report, the table.</p>
<p>&ldquo;How did it develop?&rdquo; Response Time Graph, the curve.</p>
<p>And then there are two that you do not see on the screen. The Simple Data Writer only writes into a file. The Backend Listener passes the numbers on during the run to a different program that draws nice pictures. It has a chapter of its own.</p>
<h3>Why they stand in the way</h3>
<p>Each listener needs time and space, and it is the time and space of your measuring computer. With five users you will not notice anything. With 500, the drawing takes more than the measuring. Then you see times rising, and the server is quite innocent.</p>
<p>So the sentence that is most important in this chapter is: listeners are for building and for reading afterwards. While the big race is running, only one person is standing at the finish, who writes the times into a file without a word. This is the option -l on the command line.</p>
<h3>A slip and what is on it</h3>
<p>It is worth looking at one single slip before one looks at a hundred thousand. Request &ldquo;Product list&rdquo;. Started at 14:03:22 and 118 thousandths. Took 22 ms. First letter after 21. Number 200. Right: yes. 520 bytes came, 118 were sent. User: Shoppers 1-3. Users active at this moment: 5.</p>
<p>This is everything. A listener never knows more than this. If you wish to know something that is not on the slip, for example how busy the processor of the server was, then no listener in the world can tell you. Somebody else has to write that down, on the other side, and you compare the times afterwards.</p>
<p>So whenever somebody asks you a question about a test, think first, &ldquo;Is this on the slip?&rdquo; How slow was the search at ten past two? Yes, name and time are on it. Why was it slow? No. The slip can tell you when and what, and hardly ever why.</p>
''', kw=['listener', 'sample result', 'View Results Tree', 'Summary Report', 'Aggregate Report', 'Simple Data Writer'])

K.lesson('tree', 'View Results Tree: your debugger', f'''
<h3>The recording from the shop</h3>
<p>In a small shop something has disappeared. The owner has three possibilities. She looks at the till: 412 euros. She looks at the list: 37 sales. Or she looks at the recording from the camera, minute by minute. Only the third tells her what happened at 15:42.</p>
<p>View Results Tree is this recording. For every single request you can see everything.</p>
{shot('gui-run-tree.png', 'View Results Tree during the first run: green shields for passed samples.')}
{shot('gui-run-sample.png', 'One sample: load time, connect time, latency, size and the response code.')}
{cfg('Sampler result fields', [
    ('Load time', '46', 'Elapsed: from just before sending to the last byte received, in ms'),
    ('Connect Time', '17', 'Time to open the connection, including the TLS handshake'),
    ('Latency', '41', 'Time to the first byte of the response'),
    ('Size in bytes', '527', 'Headers plus body'),
    ('Response code', '200', 'And the response message')])}
<h3>Reading a slip with numbers</h3>
<p>Connect Time 17: it took 17 ms until the door was open. Latency 41: after 41 ms the first letter was there. And the load time a little above it, until the last one. You can see from this where the time went. Out of the 41, 17 were for the door. So the server itself only thought for about 24.</p>
<p>If latency is large and load time hardly larger, the server took a long time to think. If latency is small and load time large, then the thinking was quick, but the answer is a fat parcel, or the line is thin. This single glance often tells you whom you have to ask.</p>
<h3>The menu that hardly anybody finds</h3>
<p>Above the list on the left there is a small menu, and it says &ldquo;Text&rdquo;. Click on it. There is much more. &ldquo;JSON&rdquo; makes the answer readable with indentation. &ldquo;HTML&rdquo; draws the page roughly. And then come the testers: RegExp Tester, JSON Path Tester, CSS Selector Tester, Boundary Extractor Tester.</p>
<p>These are little workshops. You type in an expression, press Test, and it is tried out at once on the real answer. In the next section you will fetch values out of answers. If you know these testers, you will save yourself hours. Without them you change something in the plan, start it, look, change it again. With them you try out ten variants in a minute.</p>
{gotcha('View Results Tree keeps every response in memory. Never leave it on in a load test, and disable it before you run in CLI mode.')}
{run('mem')}
<h3>How much the camera needs</h3>
<p>120,000 requests, 20 KB each:</p>
<p>120,000 × 20 KB = 2,400,000 KB, so about 2.3 GB</p>
<p>It keeps all of this in the memory, so that you could click on it. JMeter has 1 GB if nobody has changed anything. So it falls over before half of the test is done, with the message OutOfMemoryError. And it had already become slower and slower before that, because it was desperately tidying up.</p>
<p>Switch it off with Ctrl and T before every larger run. Do not delete it. You will need it again tomorrow.</p>
<h3>Looking for the one among many</h3>
<p>If you have 200 entries in the tree and only one is red, you do not have to scroll. At the top there are two boxes, &ldquo;Errors&rdquo; and &ldquo;Successes&rdquo;. Leave only the tick for the errors, and the list becomes short.</p>
<p>And there is a search field. Type in a word, and the entries in which it occurs are marked in colour. This is the way in which you find out later in which answer a certain number appeared for the first time. You take the number, for example the first eight characters of a token, and let it look through all the answers. The first one that is marked is the place at which the server gave it to you.</p>
<p>Take the red one and go through the three tabs from left to right. What are the numbers? What did I ask? What did I get? Whoever keeps to this order seldom needs longer than two minutes.</p>
''', kw=['View Results Tree', 'Sampler result', 'Request tab', 'Response data', 'load time', 'latency', 'connect time', 'renderers'])

K.lesson('tables', 'Summary and Aggregate Reports: read the columns', f'''
<h3>The school report</h3>
<p>At the end of the year nobody gets 800 individual marks. You get one line per subject. A report like this is the Aggregate Report: one line per name, and at the bottom the total.</p>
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
<h3>Filling in a row by hand</h3>
<p>The best way to understand a table is to fill in a row yourself. The animation does this with ten times: 120, 95, 140, 110, 900, 130, 105, 160, 98, 115. The 900 was an error.</p>
{viz('jmagg')}
<p>The number: 10.</p>
<p>The average: add all of them up, 1,973, divide by 10, so 197.</p>
<p>The median: sort them. 95, 98, 105, 110, 115, 120, 130, 140, 160, 900. The fifth is 115.</p>
<p>The 90% line: the ninth is 160. Nine out of ten were at most this slow.</p>
<p>The smallest 95, the largest 900.</p>
<p>The errors: 1 out of 10, 10%.</p>
<p>And the throughput: 10 requests in 5 seconds, 2 per second.</p>
{run('agg')}
<p>The program gets the same numbers. 197.3, 115, 160.</p>
<h3>What one learns from it</h3>
<p>Look at the average and the median side by side. 197 and 115. Nobody waited for 197 ms. Nine waited between 95 and 160, and one waited for 900. The average describes a visitor who does not exist.</p>
<p>Now take the second suggestion in the animation, without the 900. The average falls to 119. The median hardly changes. So: if the average is far above the median, there are a few very slow ones among them. This is worth more than any individual number. You look at two columns and know in what direction to go on asking.</p>
<p>And one thing that is often read wrongly. &ldquo;90% line: 160&rdquo; does not mean that the slowest 10% took 160. They took longer. How much longer, this number does not say. For this you have the 95% and the 99% line and the maximum.</p>
{see('jmeter', 'jm-metrics', 'The numbers that matter', 'Foundations 2.1 explains percentiles and throughput with pictures.')}
<h3>A second row, for practice</h3>
<p>Take five times: 20, 20, 20, 20, 520. No errors, 2 seconds. Before you read on, fill in the row yourself.</p>
<p>Number 5. Sum 600, so the average is 120. Sorted, the third is 20, so the median is 20. Smallest 20, largest 520. Throughput 5 ÷ 2 = 2.5 per second.</p>
<p>Average 120, median 20. Six times as much! If somebody shows you only the 120, you think of a somewhat slow page. In reality it is a very quick page that got stuck once. These are two different illnesses, and they need two different doctors. For the first one would make the page itself faster. For the second one would look for what happened at that one moment: a backup, a lock, a new connection.</p>
<p>Type the five numbers into the animation and check it.</p>
''', kw=['Aggregate Report columns', 'median', '90% line', '95% line', '99% line', 'throughput', 'error %', 'std dev', 'percentile'])

K.lesson('real', 'A real run, and the results file', f'''
<h3>100 slips from one run</h3>
<p>Here five users make ten rounds each. Two requests per round, so 5 × 10 × 2 = 100. One is quick, the product list. The other, the search, takes a random time between 40 and 220 ms. And there is a rule: more than 200 is too long.</p>
{jplan('listen', 'Five users, ten loops, two labels', LISTEN, notes=[
    ('Search', 'Waits 40 to 220 ms at random. A Duration Assertion of 200 ms fails the slowest ones.'),
    ('Summary Report', 'With the filename summary.csv it saves every sample while the test runs.'),
    ('View Results Tree', 'Disabled for the run.')], expect_fail=True)}
<h3>Reading the table with your new eyes</h3>
<p>Product list: average 22, median 22, 90% 22, 95% 23, 99% 55. A boring row, in the best sense. Everybody gets the same. Only the very last one took 55, probably the first request of a user, for whom the door had to be opened.</p>
<p>Search: average 134, median 131, 90% 198, 95% 214, maximum 241. The average and the median are close to each other. So there are no wild outliers. But the times are spread widely. One in ten waits for nearly 200 ms or longer.</p>
<p>If you say to the boss, &ldquo;The search takes 134 ms,&rdquo; this is right, and yet it hides something. Better: &ldquo;Half are finished after 131 ms, nine out of ten after 198.&rdquo;</p>
<p>Errors in the search: 8%. This is 4 out of 50. Below the table stand the four, with 210, 214, 219 and 241 ms. All of them only just above the limit. This is no fault of the server but a very tight rule. In the total row it says 4%, since the 4 are now set against 100.</p>
<p>And look at the total row: average 78, median 55. There was not one request that took about 55 on a typical day. It is the middle between two completely different things, like the average of the height of parents and children. The total row is only good for the number and the errors.</p>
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
<h3>What is in the file</h3>
<p>Each line in results.jtl is one slip. The columns have names. Three of them are worth knowing.</p>
<p>timeStamp is the moment of the start, as the number of milliseconds since 1 January 1970. This looks unreadable, but for computers it is practical. If you divide it by 1,000 and give it to a converter, you have the time. You need it if you want to compare your results with the log of the server: &ldquo;What happened there at 14:03:22?&rdquo;</p>
<p>threadName is the number of the user. If all the errors come from &ldquo;Shoppers 1-3&rdquo;, then it is this one user, and the reason is probably in their data.</p>
<p>allThreads says how many users were active at this moment. With this you can see from which number of users on the times went up.</p>
<h3>Asking the file a question</h3>
<p>Because every slip has a user on it and a time, you can ask the file things that are in no report. Open results.jtl from this run in a spreadsheet and sort by &ldquo;elapsed&rdquo;, the largest at the top. The first four rows are the four errors, all from the search.</p>
<p>Now look at the times at which they started. Are they close together, or spread over the five seconds? If all four were in the same second, then something happened in this second, and you would ask the server&rsquo;s log about it. If they are spread, it is simply the luck of the draw, as it is here, where the waiting time is drawn by lot.</p>
<p>Then sort by user. Did all four happen to the same person? Then it would have to do with their data. Such questions cost you two minutes each, and after three of them you usually know more than after an hour of looking at curves.</p>
''', kw=['real run', 'results file', 'jtl columns', 'summary.csv', 'timeStamp', 'elapsed', 'allThreads'])

K.lesson('files', 'Listeners and files: the right way at scale', f'''
<h3>Fetching the film from the camera in the evening</h3>
<p>A wildlife photographer does not lie in the snow for a night in order to look at the picture. He leaves a small camera there which does nothing except save. In the morning he fetches the card and looks at everything calmly at home, on a large screen, with tea.</p>
<p>This is the way in which professionals work with JMeter. During the test there is only the card, the option -l. Afterwards everything else.</p>
{steps('Look at a results file after the test', [
    'Run the test: <code>jmeter -n -t plan.jmx -l results.jtl</code>.',
    'Open the JMeter GUI. Right click Test Plan, Add, Listener, <b>Aggregate Report</b>.',
    'Click <b>Browse</b> next to Filename and choose results.jtl. The table fills in.',
    'Add a <b>Response Time Graph</b> the same way to see times over the run.',
    'Click <b>Save Table Data</b> in the Aggregate Report to export it as CSV.'])}
<h3>What surprises people</h3>
<p>You can open a listener, any one, and give it a file from yesterday. It reads the slips and behaves as if it had been there. The table fills up. The curve appears. You can even open the same file in five different listeners.</p>
<p>From this follows something practical. You do not have to know before the test what you will want to see afterwards. Save all the slips, and decide later. If the boss says on Friday, &ldquo;I would like to see it as a curve,&rdquo; then you do not have to run it again.</p>
<p>One thing does not work: what was not saved cannot be shown. The normal file has no answers in it, only the numbers. If you open it in View Results Tree, you see the shields, but the tab with the answer is empty. If you want the content of the errors as well, there is a setting for this: save the response only for failed requests. This is a good compromise. There are few of them, and it is precisely these that you want to read.</p>
<h3>A name and a place</h3>
<p>After three weeks you have 40 files in the folder: results.jtl, results2.jtl, results-new.jtl. Get into the habit of a fixed form from the first day: date, what, how many. &ldquo;2026-12-29_search_200users.jtl&rdquo;. And beside it a text file with three lines: what was tested, which version of the server, what was special. In half a year this is the only thing that can still tell you what you are looking at.</p>
{note('In CLI mode, listeners in the plan still receive every sample. Disabled listeners cost nothing. Use dash l for the results and keep the plan free of heavy listeners.', 'tip')}
{see('jmeter', 'jm-report', 'The HTML dashboard', 'Run 2: one command turns a results file into a full report.')}
''', kw=['results file', 'Browse', 'Configure save fields', 'CLI mode listeners', 'Save Table Data', 'after the test'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>View Results Tree to see each request.</p>',
    '<p>Summary and Aggregate Reports, percentiles, error percent, throughput.</p>',
    '<p>No listeners during load, -l results file, listeners and dashboards built afterwards.</p>',
    '<p>Live metrics with the Backend Listener, raw results stored for trend analysis.</p>')}
{grow('Read every column of the Aggregate Report.', 'Load a results file into a listener.', 'Run without listeners and compare JMeter CPU use.')}
<h3>A second example: the counting of the birds</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Once a year, on a Sunday in January, people all over the country count birds in their gardens for one hour. Samir organises it for his town. 300 gardens take part.</p>
<p>In the first year everybody sent him what they liked. Some sent films. Some sent a sentence: &ldquo;There was a lot going on.&rdquo; One sent 400 photographs, and Samir&rsquo;s mailbox was full before noon. The other 200 reports did not arrive any more. This was the View Results Tree under load.</p>
<p>In the second year there is one slip for each bird. Time, kind, garden, how many, seen or only heard. Nothing else. 300 gardens, and in the evening he has a table with 9,000 rows. It is tiny, 400 KB. This is the results file.</p>
<p>While they are counting he does nothing at all. In the first year he had telephoned round after half an hour in order to know how it was going, and at every garden the birds had flown away because of the ringing.</p>
<p>On Monday he sits down and asks the table. How many kinds? How many per garden? His first sentence for the newspaper is, &ldquo;On average there were 30 birds in each garden.&rdquo; His daughter looks at the rows. &ldquo;We had eleven.&rdquo; The neighbour had nine. She sorts them. The one in the middle has 14. And then she finds it: one garden by the lake with 2,100 geese. Without the lake the average would have been 23, and even then two gardens with a flock of starlings are pulling it upwards. He writes, &ldquo;In half of the gardens there were 14 or fewer.&rdquo;</p>
<p>A week later somebody from the university calls. &ldquo;At what time do the tits come?&rdquo; In the first year he would have had to say, &ldquo;We did not ask about that.&rdquo; But on each slip there is a time. He sorts by it and has an answer in five minutes. Another one asks what the birds sounded like. That was not on the slip. Samir has to say, &ldquo;Next year.&rdquo;</p>
<p>In one garden everything was &ldquo;heard&rdquo; and nothing &ldquo;seen&rdquo;. 80 birds. He looks at the number of the garden. It belongs to a man who is blind and knows every call. The numbers were right. But in the first moment they had looked like an error, and only the column with the garden had made it possible to find out.</p>
<p>He saves the file under &ldquo;2026-01-18_birds_300gardens&rdquo; and puts a note next to it: &ldquo;Snow, minus 4 degrees, lake partly frozen.&rdquo; In the next year there are only half as many geese. He opens the note and knows why.</p>
<h3>A wrong belief</h3>
<p>&ldquo;The more listeners in the plan, the more I find out.&rdquo; You find out exactly the same, since all of them get the same slips. You only pay for it several times over. One file contains everything that all the listeners together can show. The number of listeners in a plan for a load test is zero, and beginners recognise a professional&rsquo;s plan by this.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Write down ten times of your own, for example how long the kettle takes, how long you waited for the lift, for the traffic light. Fill in a row by hand: number, average, median, 90% line, smallest, largest. Then type them into the animation and compare.</p>
<p>After that run the plan from this chapter from the command line, with the listeners switched off. Then open an Aggregate Report and a Response Time Graph, and give both of them the file. Which of the two shows you first that something is different about the search?</p>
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
