# Build 2.2: timers. Facts from the JMeter 5.6.3 component reference (timers run before each sampler in their scope,
# several timers in scope add up, Constant, Uniform Random, Gaussian Random, Poisson Random, Constant Throughput Timer
# with its calculation modes, Precise Throughput Timer and its note that the Open Model Thread Group is often better,
# Synchronizing Timer with its timeout warning, Flow Control Action). Both throughput plans ran for real.
from cvkit import Kit, ladder, note, deep, table, viz, eq, steps
from coreaikit import recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see, jplan, term, cfg, gotcha
import jmx as J

chapter('jm-timers')
K = Kit()

K.code('rate', r'''
# A closed workload: rate = users x 1000 / (think time + response time)
users = 50
for think in [0, 1000, 3000, 5000]:
    for resp in [200, 1000]:
        rate = users * 1000 / (think + resp)
        print(f"think {think:4d} ms, response {resp:4d} ms -> {rate:6.1f} requests per second")
''')

K.code('users', r'''
# How many users do you need for a target rate with realistic think time? (Little's law)
target_rps = 20          # requests per second you must reach
think_s, resp_s = 3.0, 0.5
users = target_rps * (think_s + resp_s)
print("users needed:", users)
''')

K.code('kinds', r'''
# What the random timers give, 50 draws each (offset 1000 ms)
import random, statistics as st
random.seed(1)
uniform = [1000 + random.random() * 1000 for _ in range(50)]   # Uniform: offset + random 0..range
gauss = [max(0, 1000 + random.gauss(0, 300)) for _ in range(50)]  # Gaussian: offset + N(0,1) x deviation
for name, d in [("uniform", uniform), ("gaussian", gauss)]:
    print(f"{name:8s} mean {st.mean(d):6.0f}  min {min(d):6.0f}  max {max(d):6.0f}")
''')

CTT = J.plan('Constant Throughput Timer', [
    J.defaults('localhost', 8080),
    J.group('10 users aiming at 300 per minute', users=10, ramp=1, loops=-1, duration=12, kids=[
        J.throughput_timer(300, mode=2, name='Constant Throughput Timer 300 per minute'),
        J.http('Product list', '/api/products', kids=[J.assert_text('Blue Pen')])])])

PRECISE = J.plan('Precise Throughput Timer', [
    J.defaults('localhost', 8080),
    J.group('Shoppers', users=6, ramp=1, loops=-1, duration=12, kids=[
        J.precise_timer(120, period=60, duration=12, name='Precise Throughput Timer 120 per minute'),
        J.http('Home page', '/', kids=[J.assert_text('Brainy Shop')])])])

K.lesson('why', 'Why real users need think time', f'''
<h3>50 people in the library</h3>
<p>In a library there are 50 people. It is quiet. Now and then somebody gets up, goes to the counter, asks something, gets a book, and sits down again. Then they read for half an hour. The librarian has time to drink tea.</p>
<p>Now imagine the same 50 people without reading. Each one gets a book, does not open it, puts it back at once, and is standing at the counter again after two seconds. The same 50. After ten minutes the librarian is close to tears.</p>
<p>The number of people has not changed. What has changed is how long they are busy with something else in between. This is called think time. And a JMeter user has none, unless you give it to them. It does not read. It does not hesitate. It does not look for its glasses.</p>
{viz('jmtimer')}
<h3>The timeline of one user</h3>
<p>In the animation you see one single user and six requests. The long pieces are pauses, the short ones answers. With the setting at the beginning the pauses are between 1,049 and 1,927 ms, and an answer takes 300.</p>
<p>On average one round takes 1,899 ms. With 50 users:</p>
<p>50 × 1,000 ÷ 1,899 = 26.3 per second</p>
<p>Now take the second suggestion, &ldquo;No think time&rdquo;. The long pieces disappear. The very same 50 users now send</p>
<p>50 × 1,000 ÷ 300 = 167 per second</p>
<p>Over six times as many. If somebody says, &ldquo;We tested with 50 users,&rdquo; then this sentence means nothing without the second one, &ldquo;with this and that pause&rdquo;.</p>
{run('rate')}
<h3>Reading the table in the output</h3>
<p>50 users, eight combinations. Let us take two. Without a pause: if the answer takes 200 ms, then 250 per second. If it takes 1,000, then 50. So a server that becomes five times slower gets five times less work. The test is considerate, as you know from the chapter on thread groups.</p>
<p>With a pause of 5 seconds: 9.6 at 200 ms, 8.3 at 1,000. Hardly any difference. The more people read, the less it matters to their pace how quick the server is. This is closer to life.</p>
{eq('rate = users &times; 1000 / (think time + response time)')}
<h3>The formula turned round</h3>
<p>Usually you do not want to know how many requests 50 users make. You want to know how many users you need. The boss says, &ldquo;20 per second.&rdquo; You know that people read for three seconds and the server answers in half a second.</p>
<p>users = 20 × (3 + 0.5) = 70</p>
{run('users')}
<p>70 it says in the output. Remember this small sum. With it you can come up with a well-founded number in any meeting within half a minute, while the others are guessing.</p>
<p>And where does the &ldquo;three seconds&rdquo; come from? From the statistics of your website. There it says how long people stay on a page. If you have nothing, watch five people who do not know that it is about the time. It is always longer than you think.</p>
<h3>Where the number of a pause comes from</h3>
<p>&ldquo;About three seconds&rdquo; is quickly said. Here is how one gets something better in half an hour. Ask for the statistics of the website and look for the time that people spend on each page. Perhaps it says there: start page 8 seconds, list 20, product 45, basket 15.</p>
<p>These are four different pauses, and they make a difference. Before the click away from a product people read for 45 seconds, and from the start page they are gone after 8. If you take 22 everywhere, which is the average, then the total is right, but the load is spread wrongly over the pages.</p>
<p>If there are no statistics, sit down beside three people and let them buy something. Say nothing about the time. Write down when they click. People who know that they are being timed click faster. Three people are not many, but it is three more than most tests are based on.</p>
''', kw=['think time', 'pacing', 'request rate', 'Little\'s law', 'realistic load'])

K.lesson('scope', 'Where a timer acts: scope rules', f'''
<h3>The sign with &ldquo;Please wait&rdquo;</h3>
<p>At a doctor&rsquo;s there is a sign at the entrance: &ldquo;Please take a seat for five minutes before each examination.&rdquo; The doctor wrote it, thinking of one examination per patient. Now somebody comes who has blood taken, is weighed, has their pressure measured and an X-ray done. Each time they sit down for five minutes. 20 minutes. The sign applies to every examination.</p>
<p>You know this from the chapter on the window: a timer is a sign on the wall. It applies to all requests that hang on this wall or below it, and it always acts before the request.</p>
{table(['Where the timer is', 'It pauses before'], [
    ['Child of the Test Plan', 'Every sampler in the plan'],
    ['Child of a Thread Group', 'Every sampler in that group'],
    ['Child of a controller', 'Every sampler inside that controller'],
    ['Child of one sampler', 'Only that sampler'],
    ['Two timers in the same scope', 'Every sampler, with both delays added']])}
{gotcha('A timer added under the thread group of a 10 sampler journey pauses 10 times per loop, not once. For one pause per page, put the timer as a child of the first sampler of each page, or use a Flow Control Action sampler with a pause.')}
<h3>The mistake with ten pauses</h3>
<p>This box describes what must be the most frequent mistake in JMeter plans. Ten requests, one timer of 3 seconds at the level of the group. What one meant: &ldquo;Three seconds between two pages.&rdquo; What happens: 30 seconds per round.</p>
<p>Let us calculate what that means. 100 users, each request 0.2 seconds. Planned was, &ldquo;Ten requests belong to one page view, then three seconds of reading&rdquo;: a round of 2 + 3 = 5 seconds, so 100 × 10 ÷ 5 = 200 per second. What comes is a round of 10 × 3.2 = 32 seconds, so 100 × 10 ÷ 32 = 31 per second. A sixth of it. The server is bored, and everybody is pleased with the good times.</p>
<p>How do you notice? By calculating beforehand and comparing. There is no error message for it.</p>
<h3>Where it is best to put it</h3>
<p>The neatest solution is to hang the timer below the first request of each page. &ldquo;Before this page is opened, the user reads the previous one.&rdquo; Then you see in the tree where the pause is, and it does not act anywhere else.</p>
<p>A second possibility is the Flow Control Action. It is a sampler that sends nothing and only waits. Since it is a sampler, it stands in the order from the top to the bottom, where you put it. For people who are new to JMeter, this is the easiest to read: &ldquo;Search. Pause of 3 seconds. Product.&rdquo;</p>
''', kw=['timer scope', 'before each sampler', 'timers add up', 'Flow Control Action'])

K.lesson('kinds', 'The timers you can choose', f'''
<h3>How long people really wait</h3>
<p>Stand at a pedestrian light and measure how long it takes after it turns green until somebody goes. One second, one and a half, one, two, eight because of the telephone, one. Never the same, but mostly around one.</p>
<p>A Constant Timer says, &ldquo;Always exactly one second.&rdquo; This is simple, but it has a side effect. If 100 users start at the same time and all wait for exactly the same time, then they arrive at the same time again. And again. They march in step. On the server you see a wave each second and nothing in between. Nobody does this in real life.</p>
{table(['Timer', 'Delay', 'Example fields'], [
    ['Constant Timer', 'Always the same', 'Thread Delay 1000'],
    ['Uniform Random Timer', 'Offset + random between 0 and range', 'Random Delay Maximum 2000, Constant Delay Offset 1000'],
    ['Gaussian Random Timer', 'Offset + bell curve value &times; deviation', 'Deviation 300, Constant Delay Offset 2000'],
    ['Poisson Random Timer', 'Offset + Poisson value with mean lambda', 'Lambda 2000, Constant Delay Offset 0'],
    ['JSR223 Timer', 'Whatever the script returns, in ms', '<code>return 1000 + new Random().nextInt(2000)</code>']])}
<h3>Three kinds of chance</h3>
<p>Uniform: each value between two limits is equally likely. &ldquo;Between one and three seconds, no matter what.&rdquo; Like the number on a dice. It is easy to explain and good enough for nearly everything.</p>
<p>Gaussian: most are close to the middle, few far away. Like the height of people. &ldquo;About two seconds, sometimes one and a half, seldom three.&rdquo;</p>
<p>Poisson: a curve for events that happen by chance. With large numbers it looks similar to the Gaussian one.</p>
{run('kinds')}
<h3>Checking it in the output</h3>
<p>Uniform with an offset of 1,000 and a range of 1,000: the smallest value 1,002, the largest 1,993, the average 1,476. This is what one expects, since the middle between 1,000 and 2,000 is 1,500.</p>
<p>Gaussian: average 935, smallest 149, largest 1,450. You see something here which one has to know. The bell curve has long ends. 149 ms are very few for a person. If you set the deviation large, you can even get below 0. JMeter then takes 0, so no pause at all. Keep the deviation at a third of the middle value at the most, and this will hardly ever happen.</p>
<p>A practical tip: put the two numbers into properties, with __P. Then you can set the pause to 0 for a quick trial without touching the plan.</p>
''', kw=['Constant Timer', 'Uniform Random Timer', 'Gaussian Random Timer', 'Poisson Random Timer', 'JSR223 Timer'])

K.lesson('ctt', 'Constant Throughput Timer: aim for a rate', f'''
<h3>The tap at the drip</h3>
<p>At the hospital a drip is hanging next to the bed. &ldquo;60 drops per minute,&rdquo; the doctor has said. The nurse turns the small wheel until it is right. She does not decide how large the bag is. She only slows down.</p>
<p>The Constant Throughput Timer is this small wheel. You say how many requests per minute you want. It makes each user wait for just as long as is necessary for it to come out right.</p>
{cfg('Constant Throughput Timer fields', [
    ('Target throughput (in samples per minute)', '300', 'Per MINUTE. 300 per minute is 5 per second'),
    ('Calculate Throughput based on', 'all active threads in current thread group', 'Share the target in this group'),
    ('', 'this thread only', 'Each thread aims at the target, total = target &times; threads'),
    ('', 'all active threads', 'Share the target across every thread group'),
    ('', '(shared) variants', 'Same targets, but each thread waits based on when any thread last ran')])}
<h3>Per minute!</h3>
<p>In the field you enter samples per MINUTE. The maker of the manual knew why it is written in capital letters. The boss says 5 per second, you enter 5, and it is one every twelve seconds. Test after test looks wonderful. Remember: 5 per second are 5 × 60 = 300.</p>
<p>The second field is just as treacherous. &ldquo;This thread only&rdquo; means that each one aims at 300 on their own. With ten users this is 3,000. &ldquo;All active threads in current thread group&rdquo; shares it out. This is what you usually want.</p>
{jplan('ctt', 'Ten users held at 300 per minute', CTT, notes=[
    ('10 users aiming at 300 per minute', 'Infinite loops for 12 seconds.'),
    ('Constant Throughput Timer', '300 per minute shared by all active threads in this group.')])}
<h3>What happened in the first second</h3>
<p>69 samples in 12 seconds. 300 per minute are 5 per second, in 12 seconds that would be 60. There are nine too many. Who made a mistake?</p>
<p>Nobody. Look at the first second: 13 samples. Ten new users came, and each fired off their first request straight away. The timer can only slow somebody down who has already been there. From the second second on there were 4 to 6 in each, on average 5.</p>
<p>So 13 in the first and about 56 in the eleven after it, together 69. If you want to know whether the wheel is set correctly, leave out the beginning. This applies to nearly all measurements, and in a later chapter it gets a name of its own: warm up.</p>
{note('A timer can only slow threads down. If the server is slow or there are not enough threads, the rate stays below the target. Check that you have enough users: users needed = rate &times; (response time + other waits).', 'warn')}
<h3>What it cannot do</h3>
<p>It can only turn off, not turn up. If you have ten users and each request takes 4 seconds, then they manage 10 ÷ 4 = 2.5 per second at the most. You can enter 300 per minute or 3,000. It stays at 2.5. The bag is empty.</p>
<p>So you always have to have enough users. As a rule: work out how many are needed with the formula from the first lesson, using the slowest answer that you expect, and take a third more.</p>
<h3>Checking whether the wheel is set right</h3>
<p>After the first run, do this sum. Take the number of samples without the first second and divide by the seconds that are left. In our run: 56 ÷ 11 = 5.1 per second. The target was 5. Good.</p>
<p>If something quite different comes out, there are only three usual reasons. Sixty times too few: you entered the number per second in a field that is per minute. Ten times too many with ten users: &ldquo;this thread only&rdquo; is set, and each one is aiming at the whole target alone. A little too few, no matter how high you set it: there are not enough users, and the wheel is fully open already.</p>
<p>With these three sentences you have solved nearly all the questions that are asked about this timer in forums.</p>
''', kw=['Constant Throughput Timer', 'samples per minute', 'calculation mode', 'target rate'])

K.lesson('precise', 'Precise Throughput Timer and better choices', f'''
<h3>A timetable and not a brake</h3>
<p>The drip slows down. A railway timetable is something else. In the morning it is already certain when each train will leave: 8:03, 8:11, 8:12, 8:20. The conductor looks at the timetable, not at how quickly the last train went.</p>
<p>The Precise Throughput Timer draws up such a timetable at the beginning. It works out how many arrivals are needed and spreads them at random over the time. Then each user waits for the next entry.</p>
{cfg('Precise Throughput Timer fields', [
    ('Target throughput', '120', 'Samples per period'),
    ('Throughput period (seconds)', '60', 'So 120 per minute, 2 per second'),
    ('Test duration (seconds)', '12', 'Used to plan the schedule'),
    ('Number of threads in the batch', '1', 'More to send requests in small bursts'),
    ('Random seed', '0', 'A fixed seed gives the same schedule every run')])}
<h3>What the fields say</h3>
<p>120 per 60 seconds. You can choose the period yourself, so there is no more confusion about minutes. If you say 120 per 60, then this number is right quite precisely, even over a short time.</p>
<p>The test duration is needed so that the timetable can be written. &ldquo;Number of threads in the batch&rdquo; makes small groups: three come at once, then a while nobody. This is like a bus that stops in front of a shop.</p>
<p>And the random seed is like the number on a pack of cards. With the same number the cards are always shuffled in the same way. If you test twice with the same seed, the arrivals are at the same moments. The two runs can be compared more fairly.</p>
{jplan('precise', 'Six users held at 120 per minute', PRECISE, notes=[
    ('Shoppers', '6 threads, infinite loops for 12 seconds.'),
    ('Precise Throughput Timer', '120 per 60 seconds, so about 24 samples in 12 seconds.')])}
<h3>The result</h3>
<p>24 samples in 12 seconds. 120 per minute are 2 per second, in 12 seconds 24. Exactly right, with no bulge at the beginning. Compare this with the 69 in place of 60 in the previous lesson. This is the difference between a brake and a timetable.</p>
{table(['Need', 'Best tool'], [
    ['Natural pauses between pages', 'Uniform or Gaussian Random Timer'],
    ['A target rate with a fixed set of users', 'Constant or Precise Throughput Timer'],
    ['A target arrival rate, users created as needed', 'Open Model Thread Group (Build 1.1)'],
    ['Many users hitting at the same instant', 'Synchronizing Timer']])}
<h3>Which one when</h3>
<p>If you want people to behave naturally: a random timer, and the rate follows from it.</p>
<p>If you need a certain rate with a fixed number of users: the precise one.</p>
<p>If what matters is that new people keep coming, even when the server is slow: the Open Model Thread Group. The manual of JMeter says so itself. A timer can only let those people wait who are there. If all of them are stuck at the counter, the timetable is of no use.</p>
''', kw=['Precise Throughput Timer', 'throughput period', 'schedule', 'Open Model'])

K.lesson('sync', 'Synchronizing Timer: everybody at once', f'''
<h3>Twelve o&rsquo;clock at the ticket office</h3>
<p>The tickets for the concert go on sale at 12:00. At 11:59 there are 5,000 people sitting in front of their screens with their finger on the button. For a second hardly anything happens. Then they all press.</p>
<p>This is a kind of load of its own. It is not about many people per hour. It is about many people in the same instant. The Synchronizing Timer imitates this. It is a gate. Whoever arrives waits. When enough of them are there, the gate opens for all at once.</p>
{cfg('Synchronizing Timer fields', [
    ('Number of Simultaneous Users to Group by', '50', '0 means all threads of the group'),
    ('Timeout in milliseconds', '5000', 'Release whoever is waiting after 5 s. 0 waits forever')])}
<h3>The two fields</h3>
<p>The number says how many must be there before the gate opens. 0 means all users of the group.</p>
<p>The timeout says how long people wait at the most. This is the more important field. Imagine that you have 48 users and the gate is waiting for 50. Two are missing, and they will never come. Everybody waits. No error, no message, simply silence. The test is standing still, and you are sitting in front of it and thinking that the server is hanging.</p>
{gotcha('A group size bigger than the threads that can reach the timer, with timeout 0, freezes the test. Always set a timeout.')}
<p>With a timeout of 5,000 ms the gate opens after five seconds for the 48 as well.</p>
<h3>When to use it and when not to</h3>
<p>For ticket sales, for the moment when the school puts the results of the examination online, for a sale beginning at midnight: yes. Also in order to find a mistake that only happens if two people do the same thing at the same moment, for example buy the last ticket. For this a gate for two is enough.</p>
<p>For normal visitors: no. A website on an ordinary Tuesday is not a starting line. If you use the gate all the time, you will find problems which nobody will ever have, and spend money on them.</p>
<p>And &ldquo;at the same time&rdquo; is not to be taken quite literally. Your computer sends them one after another, within a few milliseconds. If the load is spread over three computers, each has a gate of its own. So 50 are then three times 50.</p>
''', kw=['Synchronizing Timer', 'spike', 'simultaneous users', 'timeout'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>A Constant Timer of a second between requests.</p>',
    '<p>Random timers, scope rules, one pause per page.</p>',
    '<p>Users sized with rate &times; (think + response). Throughput timers or open model for target rates.</p>',
    '<p>Think times taken from analytics, achieved rate checked against the target after every run.</p>')}
{grow('Add a Uniform Random Timer to your plan.', 'Hit 300 per minute with a Constant Throughput Timer.', 'Compare with the Open Model Thread Group.')}
<h3>A second example: the new coffee machine</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>An office with 80 people is to get a new coffee machine. The salesman says, &ldquo;It can do 120 cups per hour.&rdquo; Is this enough? The caretaker, Mr Osei, is supposed to try it out.</p>
<p>He asks four colleagues to help. &ldquo;Each one fetches coffee, again and again.&rdquo; After five minutes the machine is overheated. They had fetched a cup, poured it into the plant, and got in line again. In five minutes 14 cups. &ldquo;Useless,&rdquo; says one of them.</p>
<p>Mr Osei thinks about it. Who drinks a coffee in 20 seconds? He watches one floor for a morning. Everybody drinks about three cups per day, and they come around every two and a half hours. So he does the sum: 80 people, 150 minutes between two cups.</p>
<p>80 ÷ 150 = 0.53 cups per minute, so 32 per hour</p>
<p>The machine can do 120. So it is enough, by far. His four colleagues had not been four office people. They had been like 400.</p>
<p>He is about to order it when Ivana from accounts asks, &ldquo;And at nine?&rdquo; At nine o&rsquo;clock the meeting starts, and everybody wants a cup beforehand. He watches this too. Between 8:50 and 9:00 there are 26 people. With 120 per hour the machine manages 20 in ten minutes. Six people go into the meeting without coffee or come late.</p>
<p>This is the Synchronizing Timer. The average over the day was right, and it said nothing about nine o&rsquo;clock.</p>
<p>They do another trial. This time Mr Osei gives out slips with times, &ldquo;8:51&rdquo;, &ldquo;8:51&rdquo;, &ldquo;8:54&rdquo;, &ldquo;8:58&rdquo;, not evenly but as he had observed it. This is the timetable. The queue is at its longest at 8:58, with nine people.</p>
<p>In the end they buy the machine and a thermos jug. The jug is filled at 8:40. It costs 25.</p>
<p>And one more small thing. On the first day of the trial somebody had hung up a sign, &ldquo;Please wait for one minute before each step, so that it can cool down.&rdquo; The steps were: put the cup under it, choose, take, milk. Whoever kept to it needed four minutes per cup. The sign had only been meant for the choosing.</p>
<h3>A wrong belief</h3>
<p>&ldquo;Pauses are lost time in a test, I will leave them out, then I will have more load with fewer users.&rdquo; The first part of the sentence is wrong and the second is dangerous. 50 robots without a pause produce as many requests as 800 people, but it is not the same. 800 people have 800 open connections, 800 sessions, 800 baskets in the memory. The 50 robots only have 50. Precisely these things are what often fails first. So you have the same number of requests, and a completely different test.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take the time on yourself while you are looking at an online shop. Lay a sheet beside you and note each click with the second. Do this for five minutes. Then calculate your average pause, the shortest and the longest. Which of the timers fits you best, and with which numbers?</p>
<p>After that use the formula. Your shop is supposed to manage 40 page views per second, the pause is your own average, the answer 0.4 seconds. How many users do you need? Then set these numbers in the animation, as far as the controls go, and check whether the last step says something similar.</p>
{recap([
    '<b>Think time</b> makes threads behave like people. No timer means robots.',
    '<b>Scope</b>: a timer runs before each sampler in its scope. Timers in the same scope add up.',
    '<b>Random timers</b>: Uniform (offset + range), Gaussian (offset + deviation), Poisson.',
    '<b>Constant Throughput Timer</b> target is per minute. It can only slow threads down.',
    '<b>Rate</b> = users &times; 1000 / (think + response).',
    '<b>Synchronizing Timer</b> for spikes, always with a timeout.'],
    'Build 2.3: assertions.')}
{files('Two tasks: request rate and users needed.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Why add think time?', ['To slow JMeter down for fun', 'Real users pause to read, so the load is realistic', 'It is required', 'To save memory'], 1, 'People pause.', 'Without it, threads act like robots.')
K.quiz('e', 'A timer runs', ['After each sampler', 'Before each sampler in its scope', 'Only once per test', 'Only at the end'], 1, 'Before.', 'Scope decides which samplers.')
K.quiz('e', 'Constant Throughput Timer target is given per', ['Second', 'Minute', 'Hour', 'Thread'], 1, 'Per minute.', '300 per minute is 5 per second.')
K.quiz('m', 'Two Constant Timers of 500 ms in the same scope. Pause before each sampler?', ['500 ms', '1,000 ms', '250 ms', '0 ms'], 1, 'They add up.', 'Both are processed.')
K.quiz('m', 'Uniform Random Timer: range 2000, offset 1000. Pause between', ['0 and 2000', '1000 and 3000', '1000 and 2000', '2000 and 3000'], 1, 'Offset + 0..range.', 'Mean 2000.')
K.quiz('m', 'A timer as a child of one sampler pauses', ['Every sampler', 'Only that sampler', 'Nothing', 'After the sampler'], 1, 'Its own scope.', 'Good for one pause per page.')
K.quiz('m', 'The Constant Throughput Timer cannot reach the target. A likely reason', ['Too many threads', 'Too few threads or a slow server, since a timer can only slow threads down', 'Wrong color', 'CSV file'], 1, 'Only slows down.', 'Add users or use the open model.')
K.quiz('h', 'Synchronizing Timer with group size 100, only 60 threads, timeout 0. What happens?', ['It releases 60', 'The test waits forever', 'It fails at once', 'It doubles threads'], 1, 'Never reaches 100.', 'Always set a timeout.')
K.quiz('h', 'According to the JMeter manual, what is often better than the Precise Throughput Timer for a target load?', ['Constant Timer', 'Open Model Thread Group', 'Gaussian Timer', 'Debug Sampler'], 1, 'Arrivals.', 'It creates users as needed.')
K.quiz('h', 'Constant Throughput Timer mode "this thread only" with 10 threads and target 60 gives', ['60 per minute total', 'About 600 per minute total', '6 per minute', '1 per second per thread exactly always'], 1, 'Each thread aims at 60.', 'Total = target &times; threads.')
K.quiz('x', 'Interview: you must reach 20 requests per second with 3 s think time and 0.5 s response. How many users?', ['20', '70', '3', '200'], 1, 'Little\'s law.', '20 &times; (3 + 0.5) = 70.')

K.calc('e', '300 samples per minute. Per second?', '5', 'Divide by 60.', ['300.', '/ 60.', eq('5 per second')], check=5)
K.calc('e', 'Uniform Random Timer: offset 1000, range 2000. Average pause in ms?', '2000', 'Offset + half the range.', ['1000.', '+ 2000 / 2.', eq('2,000 ms')], check=2000)
K.calc('m', '100 users, think 4,500 ms, response 500 ms. Requests per second?', '20', 'Users &times; 1000 / cycle.', ['Cycle 5,000 ms.', '100 &times; 1000 / 5000.', eq('20 per second')], check=20)
K.calc('m', 'Target 50 per second, think 2 s, response 0.4 s. Users needed?', '120', 'Rate &times; cycle.', ['Cycle 2.4 s.', '50 &times; 2.4.', eq('120 users')], check=120)
K.calc('h', 'Journey of 8 samplers, timer of 1,500 ms under the thread group. Think time per loop in s?', '12', 'Before every sampler.', ['8 timers per loop.', '&times; 1.5 s.', eq('12 s')], check=12)
K.calc('h', 'Precise Throughput Timer 120 per 60 s for a 12 s test. Expected samples?', '24', 'Rate &times; time.', ['2 per second.', '&times; 12 s.', eq('24 samples')], check=24)

K.assign('rate', 'e', 'Request rate of a closed workload',
         '<p>Write <code>rate(users, think_ms, resp_ms)</code> that returns requests per second, rounded to 1 decimal.</p>',
         '''
def rate(users, think_ms, resp_ms):
    # your code here
    pass
''', [('rate(50, 0, 200)', 250.0), ('rate(100, 4500, 500)', 20.0), ('rate(10, 1000, 1000)', 5.0)],
         '''
def rate(users, think_ms, resp_ms):
    return round(users * 1000 / (think_ms + resp_ms), 1)
''', 'One cycle is think plus response.', '<p>This is why think time changes the load so much.</p>')
K.assign('need', 'm', 'Users needed',
         '<p>Write <code>users_needed(rps, think_s, resp_s)</code> that returns the whole number of users needed, rounding up.</p>',
         '''
import math

def users_needed(rps, think_s, resp_s):
    # your code here
    pass
''', [('users_needed(20, 3, 0.5)', 70), ('users_needed(10, 1, 0.25)', 13), ('users_needed(1, 0, 0.1)', 1)],
         '''
import math

def users_needed(rps, think_s, resp_s):
    return math.ceil(rps * (think_s + resp_s) - 1e-9)
''', 'Little\'s law, then round up.', '<p>Add a margin for slow responses during the test.</p>')

K.must('Think time', 'Timers make threads behave like people. rate = users x 1000 / (think + response).')
K.must('Scope', 'A timer runs before each sampler in its scope. Several timers in scope add up.')
K.must('Random timers', 'Uniform: offset + random 0..range. Gaussian: offset + N(0,1) x deviation. Poisson: offset + Poisson(lambda).')
K.must('Throughput timers', 'Constant Throughput Timer per minute with calculation modes. Precise Throughput Timer per period. Both only slow threads down.')
K.must('Spikes', 'Synchronizing Timer releases a group at once. Always set a timeout. Works within one JMeter process.')

T = K.topic(
    slug='jm-timers', topic='jm-timers', step=(2, 'Logic, timing and checks', 'jm-b2', 'Control the flow of each user, add think time, check every answer and read the results.', 'Building test plans'),
    title='Timers: think time, pacing and target rates', short='Timers and think time', badge='2.2', minutes=35,
    lead='Why think time matters, the scope rules, the random timers, the Constant and Precise Throughput Timers with real runs, and the Synchronizing Timer for spikes.',
    desc='JMeter timers, think time, Constant Timer, Uniform Random Timer, Gaussian Random Timer, Poisson Random Timer, JSR223 Timer, Constant Throughput Timer, samples per minute, calculation mode, Precise Throughput Timer, Synchronizing Timer, timer scope, pacing, Little\'s law',
    summary='Add realistic think time and hold a target request rate with timers.',
    keywords=['think time', 'Constant Throughput Timer', 'Uniform Random Timer', 'timer scope', 'Synchronizing Timer'],
    recap='<p>Timers run before samplers in scope and add up. Use random timers for think time, throughput timers or the open model for target rates, and size users with Little\'s law.</p>',
    added='2026-12-03')
