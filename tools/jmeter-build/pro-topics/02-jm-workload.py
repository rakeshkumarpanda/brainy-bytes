# Pro 2: workload models. Facts: the Open Model Thread Group (JMeter 5.5 and later, schedule language rate, random_arrivals,
# pause), the Throughput Controller (percent executions), the Constant Throughput Timer modes (this thread only gives
# pacing per user), the JMeter best practices page on the number of threads and Coordinated Omission. Little's Law
# N = X (R + Z). The closed, open and mix numbers come from real runs made while building this chapter, against Brainy
# Shop started with --workers 2 --work-ms 50 (capacity 40 requests per second).
from cvkit import Kit, ladder, note, deep, table, viz, eq, steps
from coreaikit import recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see, jplan, term, cfg, gotcha, show
import jmx as J

chapter('jm-workload')
K = Kit()

K.code('logs', r'''
# Build a workload model from an access log: the mix of pages and the busiest minute
from collections import Counter
log = """10:00:01 GET /
10:00:01 GET /api/products?q=bag
10:00:02 GET /api/products/3
10:00:02 GET /
10:00:03 POST /api/cart
10:00:40 GET /api/products?q=pen
10:00:59 GET /
10:01:05 GET /api/products/1
10:01:20 POST /api/orders
10:01:30 GET /""".split("\n")
pages = Counter()
per_minute = Counter()
for line in log:
    time, method, path = line.split()
    name = path.split("?")[0]
    pages[f"{method} {name}"] += 1
    per_minute[time[:5]] += 1
total = sum(pages.values())
for page, n in pages.most_common():
    print(f"{page:<24} {n:>2}  {100 * n / total:5.1f}%")
busiest, count = per_minute.most_common(1)[0]
print("busiest minute:", busiest, "with", count, "requests =", round(count / 60, 2), "per second")
''')

K.code('model', r'''
# From business numbers to a JMeter workload with Little's Law
peak_orders_per_hour = 1800          # from analytics: the busiest hour of the year
pages_per_order = 6                  # home, search, product, cart, login, order
response_s = 0.4                     # expected response time per page
think_s = 5.0                        # time a person reads before the next click

requests_per_s = peak_orders_per_hour * pages_per_order / 3600
users = requests_per_s * (response_s + think_s)
pacing_s = pages_per_order * (response_s + think_s)
print("requests per second :", requests_per_s)
print("users (threads)     :", round(users, 1))
print("one journey takes   :", pacing_s, "seconds")
print("journeys per user/h :", round(3600 / pacing_s, 1))
''')

SLOW = {'workers': 2, 'work_ms': 50}

CLOSED = J.plan('Closed model, 10 users', [
    J.defaults('localhost', 8080),
    J.group('Ten users, no think time', 10, ramp=0, loops=-1, duration=10, kids=[J.http('Product', '/api/products/1')])])

OPEN = J.plan('Open model, 60 arrivals per second', [
    J.defaults('localhost', 8080),
    J.open_model('Arrivals 60 per second', 'rate(60/sec) random_arrivals(10 sec) pause(15 sec)', kids=[J.http('Product', '/api/products/1')])])

MIX = J.plan('Shop mix 60 30 10', [
    J.defaults('localhost', 8080),
    J.group('Shoppers', 5, ramp=1, loops=-1, duration=10, kids=[
        J.throughput_ctrl('60 percent browse', 60, [J.http('Browse', '/')]),
        J.throughput_ctrl('30 percent search', 30, [J.http('Search', '/api/products?q=o')]),
        J.throughput_ctrl('10 percent product', 10, [J.http('Product', '/api/products/2')]),
        J.uniform_timer(100, 100)])])

K.lesson('why', 'A test is only as good as its workload', f'''
<h3>The rehearsal with the wrong guests</h3>
<p>A young couple opens a small restaurant. The week before, they hold a rehearsal and invite 30 friends. All of them order pizza, since it is the cheapest. The kitchen manages easily. Everybody claps.</p>
<p>On the first real evening 30 guests come as well. Twelve of them want fish, eight a steak, five have a child who only eats pasta without sauce, and one asks for something without nuts. The grill is full after ten minutes, and the oven for the pizza is empty. The number of guests was right. But they were the wrong guests.</p>
<p>A load test may fail in the same way. 200 users who all open the start page are not 200 customers. The start page probably comes out of a cache and costs nothing. The real customers search, and it is precisely the search that is expensive.</p>
<p>What one writes down before the test is called the workload model. Who comes, what do they do, how often, and how quickly one after another.</p>
{table(['Question', 'Where the answer comes from'], [
    ['Which pages and APIs, in what mix', 'Web analytics, access logs, APM, the product team'],
    ['How many per hour at the busiest time', 'Logs of the peak hour, sales calendars, marketing plans'],
    ['How long people think between clicks', 'Analytics session data, or a careful guess of 3 to 10 seconds'],
    ['How many users at once', 'Little’s Law from the numbers above'],
    ['How the load changes over the day', 'Hourly graphs of requests from logs']])}
<h3>The answers are already lying there</h3>
<p>You need not make anything up. Each web server keeps a diary, the access log. For each request there is one line: when, which page, what came of it. In it there is what your customers really did last Tuesday. Not what the product team believes, and not what you would do yourself.</p>
{run('logs')}
<h3>Reading a small diary</h3>
<p>In the example there are ten lines. The program counts. Four times the start page, 40%. Twice the list of products, 20%. Two single products, 10% each. Once something was put into the basket, once something was ordered.</p>
<p>And, &ldquo;busiest minute: 10:00 with 7 requests&rdquo;. Seven in one minute are 0.12 per second. In a real diary there are millions of lines, but the counting is the same.</p>
<p>Notice what you can read from it: from ten requests, one order. So people look at far more than they buy. If somebody builds a test in which each user orders in every round, then the ordering is loaded ten times as heavily as in reality, and the looking far too little.</p>
<h3>Which day should you take</h3>
<p>Not the average one. A bakery that plans its rolls according to the average of the week has too few on Sunday and too many on Tuesday. Take the busiest hour of the last few months, and ask those from sales what is planned. &ldquo;On 1 March there is an advertisement on television&rdquo; is a sentence that is in no log. It has to be asked for.</p>
''', kw=['workload model', 'access log', 'analytics', 'transaction mix', 'peak hour'])

K.lesson('calc', 'From business numbers to threads', f'''
<h3>Two languages</h3>
<p>The boss says, &ldquo;We expect 1,800 orders in the busiest hour.&rdquo; JMeter asks, &ldquo;How many threads?&rdquo; These are two languages, and somebody has to translate. It is not difficult, but you have to go step by step.</p>
{viz('jmmix')}
<h3>Following the animation</h3>
<p>1,800 orders. How many pages does somebody look at for one order? You know this from the diary, let us say six. So 10,800 pages in this hour.</p>
<p>An hour has 3,600 seconds: 3 pages per second. This is the throughput that the test has to reach. Remember this number, you will need it at the end again.</p>
<p>How long does one page keep a user busy? The answer takes 0.4 seconds, then they read for 5 seconds. 5.4 altogether.</p>
<p>And now the law of the bathtub: 3 × 5.4 = 16.2. So 17 users.</p>
<p>Only 17! This surprises everybody the first time. 1,800 orders per hour sound enormous, and it is 17 people at the same time, because each of them stays for only 32 seconds.</p>
{eq('users = (requests per second) × (response time + think time)')}
<h3>What happens if you turn the controls</h3>
<p>&ldquo;Sale day&rdquo;: 18,000 orders. Everything ten times as much, 162 users. Up to here it is simple.</p>
<p>&ldquo;No think time&rdquo;: the 5 seconds disappear. Suddenly 1.2 is enough, so 2 threads. Two threads make just as much load as 17 thinking people. This is correct, and yet it is not the same thing. The 17 have 17 open connections, 17 baskets, 17 sessions in the memory. The two only have two. If the memory is what is too small, you will never find it with two.</p>
<p>And now make the response time larger, 3,000 ms. The number of users needed goes up to 24. Here you can see something important: if the server gets slower, you need more people for the same number of orders. In a test with a fixed number of 17, on the other hand, fewer orders would simply come in. This will be the subject of the next two lessons.</p>
{run('model')}
<h3>The numbers from the program</h3>
<p>3.0 per second, 16.2 users, 32.4 seconds for one journey, and 111.1 journeys per user and hour.</p>
<p>The last one is good for checking. 111.1 × 16.2 = 1,800. The circle closes. If you get something different, there is a mistake in it somewhere.</p>
<p>(The long row of zeros with a 6 at the end behind the 32.4 comes from the way in which computers calculate with decimal places. It has no meaning.)</p>
{note('Pacing is the time from the start of one journey to the start of the next for the same user. In JMeter you can make it with a Constant Throughput Timer in the mode this thread only, or with a Flow Control Action and a timer at the end of the loop. Pacing keeps the rate steady even when responses get faster.', 'tip')}
<h3>Where do the five seconds come from</h3>
<p>From people. A stopwatch and three colleagues are enough. Let them buy something, and look over their shoulder with their permission. A page with a long text: 20 seconds. The list of results: 8. The page for paying: 40, since they first have to look for their card. If you know nothing, take something between 3 and 10, and let it vary. Nobody thinks for precisely five seconds each time.</p>
''', kw=["Little's Law", 'pacing', 'think time', 'threads', 'orders per hour'])

K.lesson('closed', 'Closed model: users wait for answers', f'''
<h3>The ride with ten carriages</h3>
<p>At the ghost train there are ten carriages. A carriage goes in, comes out, takes on somebody new, and goes in again. If the ride takes longer today since a door is stuck, then the carriages come back later, and fewer people go in. But there are never more than ten inside. The train sets the pace itself.</p>
<p>This is called a closed model. A fixed number of users, and each one waits for the answer before asking for the next thing. This is precisely what an ordinary thread group does.</p>
{jplan('closed', 'Closed model: 10 users with no think time for 10 seconds', CLOSED, notes=[
    ('Ten users, no think time', 'Number of Threads 10, loop forever, Duration 10 seconds.')], server=SLOW)}
<h3>What came out</h3>
<p>Ten users, no pauses, ten seconds, and the shop that can do at most 40 per second. 400 samples, 39.4 per second, on average 251 ms. The 95% line is 256.</p>
<p>This looks tidy. 251 ms, nearly the same for everybody. In a report it would say, &ldquo;The shop copes with ten users, all of them get their answer in a quarter of a second.&rdquo;</p>
<p>Check it with the law: 39.4 × 0.251 = 9.9. All ten are accounted for.</p>
<h3>What it does not tell you</h3>
<p>The shop was at its limit the whole time. But the test did not press any harder. When the shop became slower, the ten also became slower. It is a polite test. It asks, waits, and asks again.</p>
<p>Now imagine a real sale. At 10:00 sharp the tickets are on sale. Does the person in Hamburg wait with their click until the one in Munich has been served? They do not even know each other.</p>
<p>This politeness has a name, coordinated omission. The test leaves out, in step with the server, precisely those requests which would have had to wait longest. They are missing from the statistics, because they were never sent. It is like asking people at the exit of a restaurant how long they waited, and not noticing the 50 who had turned round at the door.</p>
{note('Look at the throughput. Ten users cannot push more than the server lets them. The real run made 39.4 requests per second with an average of 251 ms, and Little’s Law agrees: 39.4 × 0.251 is about 10 users. If the real world sends 60 per second, this test never shows what happens then.', 'warn')}
''', kw=['closed model', 'coordinated omission', 'thread group', 'fixed users'])

K.lesson('open', 'Open model: arrivals do not wait', f'''
<h3>The entrance to the underground</h3>
<p>At eight in the morning people come out of the street into the underground station. 60 per minute. If two of the three barriers are broken today, 60 per minute still come. Nobody out there knows about it. The queue grows, down the stairs, out on to the pavement.</p>
<p>This is an open model. You do not say how many people are there but how many arrive per second. How many of them are then inside at the same time is decided by the speed of the barriers.</p>
{jplan('open', 'Open model: 60 arrivals per second for 10 seconds', OPEN, notes=[
    ('Arrivals 60 per second', 'Schedule <code>rate(60/sec) random_arrivals(10 sec) pause(15 sec)</code>. Every arrival runs the children once. The pause gives waiting requests time to finish before the test ends.')], server=SLOW)}
<h3>The same shop, a different test</h3>
<p>This time 60 arrive per second. The shop can do 40. So each second 20 are left over. After one second 20 are waiting, after five 100, after ten 200.</p>
<p>Those who come last find 200 people in front of them. At 40 per second this takes 5 seconds. And this is what the table shows: 95% line 5,399 ms.</p>
{table(['Real run on the same shop', 'Closed, 10 users', 'Open, 60 per second'], [
    ['Samples', '400', '600'],
    ['Throughput', '39.4 per second', '39.6 per second'],
    ['Average response', '251 ms', '2906 ms'],
    ['95% line', '256 ms', '5399 ms'],
    ['Max', '1232 ms', '5729 ms']])}
<h3>Put the two next to each other</h3>
<p>Throughput: 39.4 and 39.6. The same. The shop worked equally hard in both cases.</p>
<p>Average: 251 ms and 2,906 ms. More than eleven times as long.</p>
<p>The same shop. The same page. The same computer. In one report it says &ldquo;a quarter of a second&rdquo;, in the other &ldquo;three seconds, and at the end more than five&rdquo;. Which one is true? Both. They answer different questions. The first: &ldquo;What does it feel like if ten people are in there, and nobody else is allowed in?&rdquo; The second: &ldquo;What does it feel like if 60 per second come and do not care?&rdquo;</p>
<p>For a public shop on the day of a sale the second is the right question. Whoever only does the first gets a pleasant surprise in the test and an unpleasant one on the day.</p>
{table(['', 'Closed model', 'Open model'], [
    ['You set', 'Number of users', 'Arrival rate'],
    ['When the server slows', 'Users wait, fewer requests', 'Requests keep coming, queues grow'],
    ['Good for', 'Apps with a known number of users, like call centre staff', 'Public websites and APIs'],
    ['JMeter element', 'Thread Group, Concurrency Thread Group', 'Open Model Thread Group, Arrivals Thread Group plugin, Precise Throughput Timer']])}
<h3>When is which one right</h3>
<p>Closed: a call centre with 80 employees. There are 80, never 81, and each of them finishes one thing before starting the next. An internal program for the warehouse. A till system.</p>
<p>Open: everything that is on the internet and that anybody can call up. A shop, a news page, an interface for other companies.</p>
{note('An open model can start a lot of threads when the server slows down, because each waiting arrival is a live thread. Set a sensible test length and watch the memory of the load generator.', 'warn')}
<h3>A practical difficulty</h3>
<p>In the open model JMeter needs a thread for each person waiting. If the shop gets slow, your own computer gets full. With 200 people waiting this is no problem, with 20,000 it is. So start with a short duration, and look at your own memory.</p>
<p>The schedule in the example ends with pause(15 sec). This is so that those who are still in the queue may finish. Without it the test would end after ten seconds and throw out the last 200, precisely those who had waited longest. They would then be missing from the report, and we would be back at the beginning.</p>
{see('jmeter', 'jm-threads', 'Every kind of thread group', 'Build 1.1: Thread Group, Open Model, Concurrency and Arrivals.')}
''', kw=['open model', 'Open Model Thread Group', 'arrival rate', 'rate()', 'random_arrivals'])

K.lesson('mix', 'Make the mix: who does what', f'''
<h3>Three kinds of visitors in a museum</h3>
<p>At the entrance of a museum the attendant knows her people. Most of them stroll through and look at a bit of everything. Some are looking for one particular picture and go straight there. And a few sit down in front of one painting for half an hour. If you want to know how many chairs are needed, you must know how many there are of each kind.</p>
{jplan('mix', 'A 60, 30, 10 mix with Throughput Controllers', MIX, notes=[
    ('60 percent browse', 'Throughput Controller, Percent Executions, 60.'),
    ('30 percent search', 'Throughput Controller, Percent Executions, 30.'),
    ('10 percent product', 'Throughput Controller, Percent Executions, 10.'),
    ('Uniform Random Timer', '100 ms plus up to 100 ms before each sampler.')], server=SLOW)}
<h3>Three boxes with percentages</h3>
<p>In the plan there are three Throughput Controllers. In spite of the name they do not control any speed. They let through a share. 60% browse, 30% search, 10% look at a product.</p>
<h3>Counted afterwards</h3>
<p>231 samples. 140 browsing, 69 searching, 22 products.</p>
<p>140 ÷ 231 = 60.6% 69 ÷ 231 = 29.9% 22 ÷ 231 = 9.5%</p>
<p>Nearly exactly what was wanted. Why not exactly 10%? Since 231 cannot be divided evenly. The longer the test, the closer it gets.</p>
<p>Always do this check. It is quick, and it uncovers a mistake that otherwise nobody sees. If one of the three boxes accidentally sits inside another one, then 10% turn into 10% of 30%, so 3. The plan runs, no errors, everything green, and the product page got only a third of the load.</p>
{deep('Why a percent controller is exact over time', '<p>With Per User unchecked, the Throughput Controller counts all loops of all threads together and runs its children whenever its share would otherwise fall behind. So after 100 loops, the 60 percent controller ran 60 times, not a random number near 60. That makes runs easy to compare.</p>')}
<h3>Shares of what</h3>
<p>Be careful with one thing. 60% of the clicks is not the same as 60% of the people. If in the diary 60% of the requests go to the start page, then this is a share of the clicks, and this is what the controllers here do.</p>
<p>But if you build whole journeys, so &ldquo;login, search, basket, pay&rdquo; as one piece, then you need the share of the people. &ldquo;Of 100 visitors, 3 buy something.&rdquo; In this case use a thread group for each kind of visitor, with a number of its own. For journeys this is usually clearer: 90 strollers, 27 searchers, 3 buyers. Everybody who reads the plan understands it straight away.</p>
''', kw=['Throughput Controller', 'percent executions', 'mix', 'journey'])

K.lesson('shapes', 'Shapes of load over time', f'''
<h3>The beach during a day</h3>
<p>At seven in the morning there are three people with dogs on the beach. By eleven it is filling up. At two it is packed. At six it empties. On the day of the fireworks 5,000 come within half an hour. And in August it is full every day for four weeks, and at the end the showers are blocked with sand.</p>
<p>The same beach, four different burdens. Load has a shape.</p>
{table(['Shape', 'Open Model schedule example', 'Closed model way'], [
    ['Load', '<code>rate(0) random_arrivals(5 min) rate(50/sec) random_arrivals(30 min)</code>', 'Thread Group with ramp-up and duration'],
    ['Stress', '<code>rate(10/sec) random_arrivals(30 min) rate(200/sec)</code>', 'Concurrency Thread Group with steps'],
    ['Spike', '<code>rate(10/sec) random_arrivals(5 min) rate(300/sec) random_arrivals(1 min)</code>', 'Ultimate Thread Group plugin'],
    ['Soak', '<code>rate(30/sec) random_arrivals(4 hour)</code>', 'Thread Group with a long duration']])}
<h3>Reading the four lines</h3>
<p>Load: five minutes going up to 50 per second, then half an hour of holding it. &ldquo;Does it cope with an ordinary good day?&rdquo;</p>
<p>Stress: up from 10 to 200 in the course of half an hour. &ldquo;Where does it break, and in what way?&rdquo; You want it to break. If it does not, it was too little.</p>
<p>Spike: calm, then suddenly 300. &ldquo;What happens when the advertisement comes on?&rdquo; And look at the time afterwards as well: does it recover by itself, or does it stay down?</p>
<p>Soak: 30 per second for four hours or longer. &ldquo;What fills up slowly?&rdquo;</p>
<h3>A question that comes before the shape</h3>
<p>What are you afraid of? If last year on the day of the sale everything collapsed within a minute, then you need a spike. If somebody has to restart the server every Monday, a soak. If nobody knows how much it can take, stress. If you only want to be sure that nothing has got worse, load.</p>
<p>If you have no answer to this, you will do all four and not look closely at any of them.</p>
<p>The nice thing is that you need only one plan. The people do the same thing in all four. Only the schedule is different. So make it into a setting from outside, and you can start all four shapes with one file.</p>
{see('jmeter', 'jm-types', 'Types of performance tests', 'Foundations 1.3: load, stress, spike, soak and more.')}
''', kw=['load test', 'stress test', 'spike test', 'soak test', 'schedule'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>A number of threads and a loop.</p>',
    '<p>A realistic mix with Throughput Controllers and think time.</p>',
    '<p>Users and pacing from analytics with Little’s Law.</p>',
    '<p>Open or closed models chosen on purpose, shapes driven by properties, a signed off workload document.</p>')}
{grow('Read a mix from a log.', 'Turn orders per hour into threads.', 'Run the same peak in a closed and an open model and explain the difference.')}
<h3>A second example: the ferry terminal of Captain Ilves</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A town on an island gets a new ferry terminal. Before the opening they are supposed to test it. The planner, a nice person from the mainland, has 500 volunteers come on a Wednesday. They get a ticket, walk through, board. It takes 22 minutes. &ldquo;Excellent,&rdquo; he says.</p>
<p>Captain Ilves has been going across for 31 years. She has been standing at the rail the whole time. &ldquo;Who were they?&rdquo; she asks. &ldquo;Volunteers.&rdquo; &ldquo;Without luggage. Without children. All with a ticket in their hand. All came on the same bus.&rdquo; The planner looks at his list. &ldquo;On a Friday in July,&rdquo; says Ilves, &ldquo;every third one has a pushchair, a dog or a bicycle. Half of them buy their ticket here. And one always wants to pay with coins.&rdquo;</p>
<p>So they sit down over the old books. The harbour master has written everything down for years. On the busiest Friday 480 people, 95 cars, 60 bicycles. 52% bought their ticket on the spot. The planner writes a new list: so and so many with a pushchair, so and so many without a ticket.</p>
<p>Then he says, &ldquo;Good. We let in 50 at a time. When they are through, the next 50.&rdquo; Ilves shakes her head. &ldquo;Do you believe that they wait at home until your 50 are through?&rdquo; They come when the bus comes. Every ten minutes a bus, 70 people, whether there is still a queue or not. In the first test there could never have been a crowd. When it got slow inside, simply nobody was let in any more. On his sheet it had said, &ldquo;Nobody waited longer than four minutes.&rdquo; Of course. The others had been standing outside in front of the door and had not been counted.</p>
<p>The second test, on a Friday, with pushchairs, dogs, coins, and a bus every ten minutes. After half an hour the queue goes round the building. The ticket machine is the reason. One machine, 40 seconds per ticket, so 90 per hour. 250 were needed. The planner does the sum on the back of an envelope and goes red. He could have calculated this at home.</p>
<p>&ldquo;And in the winter?&rdquo; he asks quietly. He is learning. In the winter there are 40 people, and it does not matter. But there is the day of the island festival, when 900 come within an hour. And there is August, when for four weeks in a row it is full, and the toilets.</p>
<p>They tested each of them. The festival with the school and the fire brigade. For August the captain laughed. &ldquo;You cannot test August on a Wednesday.&rdquo; So they let the rubbish bins fill up for a week without emptying them, and counted the days.</p>
<p>Three more ticket machines came. On the opening day there was sunshine and wind. Somebody paid with coins.</p>
<h3>A wrong belief</h3>
<p>&ldquo;We will just take a lot of users, then we are on the safe side.&rdquo; 5,000 threads without pauses, all on the start page. The system collapses, everybody gets a fright, and for three weeks people repair something that never happens in real life. Or it does not collapse, everybody is happy, and the search goes down on the first day. Too much of the wrong thing is not a safe side. A test with 17 users that behave like people tells you more than one with 5,000 that behave like a hammer.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Look at something in your surroundings for half an hour: a bakery, a playground, the entrance of a library. Write down who comes, in shares: 40% do this, 25% that. How long does each one stay? Is it an open or a closed place, so do people come regardless of how full it is?</p>
<p>Then make a workload model out of it with four numbers: arrivals per hour, seconds per visit, people at the same time, shares. Calculate the number of people with the formula, and count whether it is right.</p>
{recap([
    '<b>Workload model</b>: which pages, what mix, how many per hour, think time. Taken from logs and analytics.',
    '<b>Little’s Law</b>: users = requests per second × (response + think).',
    '<b>Closed model</b> slows down with the server. <b>Open model</b> keeps arriving. Mind coordinated omission.',
    '<b>Mix</b> with Throughput Controllers in percent mode.',
    '<b>Shapes</b>: load, stress, spike, soak, driven by schedules and properties.'],
    'Pro 3: tune JMeter itself.')}
{files('Two tasks: count a mix from log lines, and turn orders into users.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'A workload model says', ['Which server to buy', 'Who does what, how often and how fast', 'The JMeter version', 'The colour of the report'], 1, 'Who, what, how often.', 'Taken from real usage.')
K.quiz('e', 'Best source for the transaction mix', ['A guess', 'Access logs and analytics', 'The JMeter manual', 'The test name'], 1, 'Real data.', 'Then agree it with the team.')
K.quiz('e', 'In a closed model, when the server slows down', ['More requests arrive', 'Users wait, so fewer requests arrive', 'JMeter stops', 'Nothing changes'], 1, 'Users wait.', 'That hides real pain.')
K.quiz('m', 'Which element arrives at a set rate no matter how slow the server is?', ['Thread Group', 'Open Model Thread Group', 'Loop Controller', 'Once Only Controller'], 1, 'Open model.', 'JMeter 5.5 and later.')
K.quiz('m', 'Coordinated omission means', ['Two timers clash', 'A closed test sends fewer requests while the server is slow, so the worst moments are missed', 'Missing CSV rows', 'Lost cookies'], 1, 'Load backs off.', 'Named in the best practices.')
K.quiz('m', 'A Throughput Controller at 30 percent, Per User unchecked, after 200 loops ran', ['About 30', 'Exactly 60', 'Random', '200'], 1, '30 percent of 200.', 'It counts across all threads.')
K.quiz('m', 'Pacing is', ['Think time inside a page', 'Time from the start of one journey to the start of the next for one user', 'Ramp-up', 'Timeout'], 1, 'Journey start to start.', 'Keeps the rate steady.')
K.quiz('h', '120 requests per second, 0.5 s response, 2.5 s think time. Users?', ['60', '360', '240', '48'], 1, '120 × 3.', 'Little’s Law.')
K.quiz('h', 'A public API gets bursts from many clients. Best model?', ['Closed with 5 users', 'Open, arrivals at the measured rate', 'No model', 'Only a soak'], 1, 'Open.', 'Clients do not wait for each other.')
K.quiz('h', 'Spike test shape is', ['Flat for hours', 'Low, then a sudden jump, then back', 'Slow climb only', 'Zero'], 1, 'Sudden jump.', 'Like a sale opening.')
K.quiz('x', 'Interview: how do you decide the number of users for a load test?', ['Pick 1000', 'From the peak business volume in logs, the mix, response and think time, with Little’s Law, then agree it with the business', 'Ask JMeter', 'As many as the machine allows'], 1, 'From data.', 'Write it down as the workload model.')

K.calc('e', '1800 orders per hour, 6 pages each. Requests per second?', '3', 'Orders × pages ÷ 3600.', ['1800 × 6 = 10800 pages per hour.', '10800 ÷ 3600.', eq('3 per second')], check=3)
K.calc('e', '3 requests per second, 0.4 s response, 5 s think. Users?', '16.2', 'X × (R + Z).', ['R + Z = 5.4 s.', '3 × 5.4.', eq('16.2 users')], check=16.2)
K.calc('m', '6 pages, each 0.4 s plus 5 s think. Pacing of one journey in seconds?', '32.4', 'Pages × (R + Z).', ['0.4 + 5 = 5.4.', '6 × 5.4.', eq('32.4 s')], check=32.4)
K.calc('m', 'Peak minute had 3000 requests. Per second?', '50', 'Divide by 60.', ['A minute has 60 seconds.', '3000 ÷ 60.', eq('50 per second')], check=50)
K.calc('h', 'Server capacity 40 per second. Open model at 60 per second for 10 s. Requests left waiting at the end, roughly?', '200', 'Arrivals minus served.', ['Arrived 60 × 10 = 600.', 'Served at most 40 × 10 = 400.', eq('about 200 waiting')], check=200)
K.calc('h', 'Mix 60, 30, 10 percent over 450 loops. Runs of the 30 percent part?', '135', 'Multiply.', ['30 percent is 0.3.', '450 × 0.3.', eq('135')], check=135)

K.assign('mix', 'e', 'Count the mix',
         '<p>Write <code>mix(paths)</code>. Each item is a path like <code>/api/products?q=bag</code>. Drop the part after <code>?</code>, count each path, and return a dictionary of path to percent of the total, rounded to 1 decimal.</p>',
         '''
def mix(paths):
    # your code here
    pass
''', [('mix(["/", "/", "/api/products?q=a", "/api/products?q=b"])', {'/': 50.0, '/api/products': 50.0}), ('mix(["/a", "/b", "/b", "/b"])', {'/a': 25.0, '/b': 75.0})],
         '''
def mix(paths):
    counts = {}
    for p in paths:
        k = p.split("?")[0]
        counts[k] = counts.get(k, 0) + 1
    total = len(paths)
    return {k: round(100 * n / total, 1) for k, n in counts.items()}
''', 'Split on ?, count, divide.', '<p>The first step of every workload model.</p>')
K.assign('users', 'm', 'Orders to threads',
         '<p>Write <code>threads(orders_per_hour, pages, response_s, think_s)</code>. Return the number of threads needed, rounded up to a whole number.</p>',
         '''
import math

def threads(orders_per_hour, pages, response_s, think_s):
    # your code here
    pass
''', [('threads(1800, 6, 0.4, 5)', 17), ('threads(3600, 1, 1, 0)', 1), ('threads(36000, 5, 0.5, 4.5)', 250)],
         '''
import math

def threads(orders_per_hour, pages, response_s, think_s):
    x = orders_per_hour * pages / 3600
    return math.ceil(round(x * (response_s + think_s), 6))
''', 'Little’s Law, then round up.', '<p>The heart of every capacity plan.</p>')

K.must('Model first', 'Mix, peak volume, think time and shape come from logs and analytics, agreed with the business, before any sampler.')
K.must('Little', 'users = requests per second × (response + think). Pacing = pages × (response + think).')
K.must('Closed and open', 'Closed users wait and back off (coordinated omission). Open Model Thread Group keeps arrivals at the set rate.')
K.must('Mix', 'Throughput Controller, Percent Executions, Per User unchecked: exact shares across all threads.')
K.must('Shapes', 'Load, stress, spike, soak from one plan with schedules and properties.')

T = K.topic(
    slug='jm-workload', topic='jm-workload', step=(2, 'Model a realistic workload', 'jm-p2', 'Turn business numbers and logs into users, pacing, mix and load shape, in closed and open models.', 'Analysis and pro skills'),
    title='Workload models: users, mix, pacing and arrivals', short='Workload', badge='2.1', minutes=40,
    lead='Where workload numbers come from, Little’s Law from orders to threads, closed against open models with real runs, coordinated omission, the transaction mix, and load shapes.',
    desc='JMeter workload model, transaction mix, Little’s Law, pacing, think time, closed model, open model, Open Model Thread Group, coordinated omission, Throughput Controller, load shapes',
    summary='Build a workload model from real usage and drive it with the right kind of thread group.',
    keywords=['workload model', 'pacing', 'open model', 'coordinated omission', 'mix'],
    recap='<p>Learn the real mix and peak from logs, convert it with Little’s Law, choose an open or closed model on purpose, and shape the load with properties.</p>',
    added='2026-12-04')
