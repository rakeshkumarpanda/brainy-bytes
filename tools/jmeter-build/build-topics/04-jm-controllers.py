# Build 2.1: logic controllers. Facts from the JMeter 5.6.3 component reference (Simple, Loop, Once Only, Interleave,
# Random, Random Order, Throughput in Percent Executions mode, Runtime, If with "Interpret Condition as Variable
# Expression" and the advice to use __jexl3 or __groovy, While, Switch, ForEach, Module, Include, Transaction with
# Generate parent sample, Critical Section). The journey plan ran for real against Brainy Shop.
from cvkit import Kit, ladder, note, deep, table, viz, eq, steps
from coreaikit import recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see, jplan, term, cfg, gotcha
import jmx as J

chapter('jm-controllers')
K = Kit()

K.code('tp', r'''
# Throughput Controller in "Percent Executions" mode. This is the rule in JMeter 5.6.3
# (ThroughputController.decide): run when (100 * runs_so_far + 50) / iteration < percent
percent, done = 50, 0
for i in range(1, 7):
    run = (100 * done + 50) / i < percent
    done += run
    print(f"iteration {i}: {'run ' if run else 'skip'}  ({done} of {i})")
''')

K.code('pick', r'''
# Random Controller picks ONE child each time. Interleave takes them in turn.
import random
random.seed(7)
kids = ["Health", "Stats", "Products"]
print("random    :", [random.choice(kids) for _ in range(6)])
print("interleave:", [kids[i % len(kids)] for i in range(6)])
''')

K.code('count', r'''
# Count samples of the journey for 4 users and 3 loops
users, loops = 4, 3
login = users                       # Once Only: once per user
browse = users * loops * 2          # Home and Product list
detail = users * loops * 2          # Loop Controller of 2
search = users * loops * 50 // 100  # Throughput Controller 50 % (shared by all threads)
cart = users * loops                # If Controller true every time
random_pick = users * loops         # one of two
print("samplers:", login + browse + detail + search + cart + random_pick)
print("plus one Transaction Controller sample per Browse:", users * loops)
''')

BEARER = J.headers([('Content-Type', 'application/json'), ('Authorization', 'Bearer ${token}')], name='JSON and bearer token')
JOURNEY = J.plan('Shopper journey with controllers', [
    J.defaults('localhost', 8080),
    J.cookies(),
    J.group('Shoppers', users=4, ramp=2, loops=3, kids=[
        J.once('Once Only: log in', [
            J.http('API login', '/api/login', method='POST', body='{"username":"asha","password":"secret"}', kids=[
                J.headers([('Content-Type', 'application/json')], name='JSON header'), J.json_extract('token', '$.token')])]),
        J.transaction('Browse', [
            J.http('Home page', '/', kids=[J.assert_text('Brainy Shop')]),
            J.http('Product list', '/api/products', kids=[J.assert_text('Blue Pen')])]),
        J.loop('Loop 2 times', 2, [
            J.http('Product detail', '/api/products/${__Random(1,6)}', kids=[J.assert_code(200)])]),
        J.throughput_ctrl('Throughput 50 percent', 50, [
            J.http('Search pens', '/api/products?q=pen', kids=[J.assert_text('Blue Pen')])]),
        J.if_('If logged in', '${__groovy(vars.get("token") != "NOT_FOUND")}', [
            J.http('Add to cart', '/api/cart', method='POST', body='{"productId": 1, "qty": 2}', kids=[BEARER, J.assert_code(201)])]),
        J.random_ctrl('Random pick', [
            J.http('Health', '/health'),
            J.http('Stats', '/api/stats')]),
        J.timer(200)])])

K.lesson('what', 'Controllers decide the order and the choices', f'''
{talk('Samplers send requests. Logic controllers decide which samplers run, how often and in what order, so one thread can behave like a real person. A real shopper logs in once, looks at a few products, sometimes searches, and only adds to the cart when logged in. Controllers model exactly that: Once Only for the login, a Loop Controller for looking at several products, a Throughput Controller for doing something only some of the time, an If Controller for decisions, and a Transaction Controller to measure a whole page or step as one number. Play with the animation to see one thread go round several times.')}
{viz('jmctrl')}
{table(['Controller', 'What it does', 'Real life'], [
    ['Simple Controller', 'Just groups children, no logic', 'A folder'],
    ['Loop Controller', 'Runs its children N times', 'Look at 3 products'],
    ['Once Only Controller', 'Runs children only in the first iteration of each thread', 'Log in once'],
    ['Transaction Controller', 'Measures all children as one sample', 'Time for the whole checkout page'],
    ['If Controller', 'Runs children only when a condition is true', 'Add to cart only if logged in'],
    ['While Controller', 'Repeats while a condition is true', 'Poll until an order is ready'],
    ['Throughput Controller', 'Runs children a percent of the time or a fixed number of times', '20 percent of shoppers search'],
    ['Random Controller', 'Runs one child picked at random', 'Open one of several pages'],
    ['Interleave Controller', 'Runs one child per iteration, in turn', 'Rotate through categories'],
    ['Random Order Controller', 'Runs all children in a random order', 'Click links in any order'],
    ['Switch Controller', 'Runs the child with a given name or number', 'Choose a payment method'],
    ['ForEach Controller', 'Runs children once for each value of a variable list', 'Open every product id found'],
    ['Runtime Controller', 'Repeats children for a number of seconds', 'Browse for 30 seconds'],
    ['Critical Section Controller', 'Lets only one thread at a time run the children', 'Use a single shared coupon'],
    ['Module and Include Controller', 'Reuse a fragment from this plan or another file', 'A shared login module']])}
''', kw=['logic controllers', 'Loop Controller', 'Once Only', 'If Controller', 'Throughput Controller', 'Random Controller', 'Switch', 'ForEach', 'While', 'Interleave'])

K.lesson('journey', 'A real journey built with controllers', f'''
{talk('Here is a real plan that uses six controllers together. Each of four users logs in once and keeps the token. Then, in every loop, the user browses the home page and the product list inside a Transaction Controller called Browse, opens two random products, searches in half of all iterations, adds to the cart only if the login gave a token, and checks either the health page or the stats page. In the table, look at the Browse row: it is the Transaction Controller, one sample per loop, measuring the two pages together. Login appears 4 times, once per user. Search appears 6 times, half of 12.')}
{jplan('journey', 'Shopper journey: 4 users, 3 loops', JOURNEY, notes=[
    ('Once Only: log in', 'Runs only in the first iteration of each thread. A JSON Extractor saves the token.'),
    ('Browse', 'Transaction Controller: one extra sample with the total time of Home page and Product list.'),
    ('Loop 2 times', 'Opens two products with a random id from 1 to 6.'),
    ('Throughput 50 percent', 'Percent Executions mode: Search runs in every second iteration, so half of the time.'),
    ('If logged in', 'The condition ${__groovy(vars.get("token") != "NOT_FOUND")} must return true.'),
    ('Random pick', 'Runs one child, Health or Stats, each time.')])}
{run('count')}
''', kw=['journey', 'Transaction Controller', 'Once Only', 'token', 'real run'])

K.lesson('trans', 'Transaction Controller: measure a whole step', f'''
{talk('Users do not care how long one request takes. They care how long the whole page or the whole checkout takes. A Transaction Controller adds one more sample with the total time of everything inside it. By default it adds a separate sample next to its children. If you tick Generate parent sample, the children become sub samples of one parent, and reports show only the parent. A second box decides whether timers and pre or post processors count in the time. Leave it unticked, so think time is not counted as waiting for the server.')}
{cfg('Transaction Controller fields', [
    ('Generate parent sample', 'unticked', 'Ticked: children become sub samples of one parent sample'),
    ('Include duration of timer and pre-post processors in generated sample', 'unticked', 'Ticked: think time is added to the time')])}
{gotcha('The transaction fails when any child fails. A Transaction Controller with a timer inside and the include box ticked will look slow even when the server is fast. Keep think time outside, or leave the box unticked.')}
''', kw=['Transaction Controller', 'Generate parent sample', 'include timers', 'page time'])

K.lesson('if', 'If, While and Switch: decisions', f'''
{talk('The If Controller runs its children only when the condition is true. Since JMeter 4 the box Interpret Condition as Variable Expression is ticked by default, and the manual recommends a function that returns true or false, like dollar brace underscore underscore jexl3 or underscore underscore groovy. The While Controller repeats its children while the condition stays true, which is good for waiting until an order is ready. Always give it a way out, or a thread can loop forever. The Switch Controller runs the child whose number or name matches a value, which is handy when a CSV file says which path each user takes.')}
{table(['Condition', 'Meaning'], [
    ['<code>${__jexl3("${status}" == "PLACED")}</code>', 'True when the variable status is PLACED'],
    ['<code>${__groovy(vars.get("token") != "NOT_FOUND")}</code>', 'True when the extractor found a token'],
    ['<code>${JMeterThread.last_sample_ok}</code>', 'True when the previous sample passed'],
    ['<code>${__jexl3(${counter} &lt; 5)}</code>', 'While Controller: loop until counter reaches 5']])}
{note('Old plans use JavaScript conditions without the expression box ticked. They still work but are slow because each check starts a script engine. Use __jexl3 or __groovy with the box ticked.', 'tip')}
{deep('ForEach Controller with an extractor', '<p>A JSON Extractor with Match No. -1 saves every match as <code>id_1</code>, <code>id_2</code> and so on, plus <code>id_matchNr</code>. A ForEach Controller with input prefix <code>id</code> and output variable <code>pid</code> then runs its children once for each value, so <code>/api/products/${{pid}}</code> opens every product the list returned. You will build this in Data 2.</p>')}
''', kw=['If Controller', '__jexl3', '__groovy', 'While Controller', 'Switch Controller', 'ForEach Controller', 'last_sample_ok'])

K.lesson('mix', 'Throughput, Random and Interleave: the traffic mix', f'''
{talk('Real traffic is a mix. Out of a hundred visitors, maybe seventy browse, twenty search and ten buy. The Throughput Controller is one way to build that mix inside one thread group. In Percent Executions mode it does not roll dice. It counts its runs and keeps the share as close to the percent as it can. In Total Executions mode it runs its children a fixed number of times. The Random Controller picks one child each time, and the Interleave Controller takes them in turn. Many teams prefer separate thread groups for each kind of visitor instead, because the numbers are easier to read and to change.')}
{run('tp')}
{run('pick')}
{cfg('Throughput Controller fields', [
    ('Based on', 'Percent Executions', 'Or Total Executions'),
    ('Throughput', '50', 'Percent, or the total number of runs'),
    ('Per User', 'unticked', 'Ticked: each thread keeps its own count')])}
{see('jmeter', 'jm-workload', 'Build the mix from real traffic', 'Pro 2: workload models from production logs.')}
''', kw=['traffic mix', 'Throughput Controller', 'Percent Executions', 'Total Executions', 'Random Controller', 'Interleave Controller'])

K.lesson('reuse', 'Reuse: Module, Include and Test Fragments', f'''
{talk('When many plans log in the same way, do not copy the login everywhere. Put it in a Test Fragment, which never runs on its own, and call it with a Module Controller from any thread group. To share across files, save the fragment as its own jmx file and use an Include Controller with that file name. One change to the login then fixes every plan.')}
{steps('Make a reusable login', [
    'Right click Test Plan, Add, <b>Test Fragment</b>, name it Login module, and put the login samplers inside.',
    'In a thread group, Add, Logic Controller, <b>Module Controller</b>, and pick Login module from the tree in its list.',
    'To share across plans, right click the fragment, Save Selection As, login.jmx, then use an <b>Include Controller</b> with Filename login.jmx.'])}
''', kw=['Test Fragment', 'Module Controller', 'Include Controller', 'reuse', 'login module'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner puts samplers in a row. A student uses Loop, Once Only and Transaction Controllers. A professional builds the mix with controllers or thread groups on purpose and keeps conditions in fast functions. An expert shares modules between plans and keeps each plan simple enough to read in a minute.')}
{ladder(
    '<p>Samplers in a row, then a Loop Controller.</p>',
    '<p>Once Only login, Transaction Controllers for pages, If for decisions.</p>',
    '<p>Throughput, Random, Switch and ForEach for a realistic mix, conditions with __jexl3 or __groovy.</p>',
    '<p>Test Fragments and modules shared across plans, mix taken from real traffic.</p>')}
{grow('Wrap each page in a Transaction Controller.', 'Add Once Only login and an If Controller.', 'Build a 70, 20, 10 mix.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Controllers</b> decide which samplers run, how often and in what order.',
    '<b>Once Only</b> = first iteration of each thread. <b>Loop</b> = N times.',
    '<b>Transaction Controller</b> measures a page or step as one sample.',
    '<b>If and While</b> with __jexl3 or __groovy and the expression box ticked.',
    '<b>Throughput, Random, Interleave, Switch</b> build the traffic mix.',
    '<b>Test Fragment plus Module or Include Controller</b> for reuse.'],
    'Build 2.2: timers and think time.')}
{files('Two tasks: Throughput Controller decisions and counting samples.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which controller runs its children only in the first iteration of each thread?', ['Loop', 'Once Only', 'Random', 'Simple'], 1, 'Once.', 'Good for login.')
K.quiz('e', 'Which controller measures several requests as one page time?', ['Transaction Controller', 'Interleave', 'Switch', 'ForEach'], 0, 'Transaction.', 'It adds a sample with the total.')
K.quiz('e', 'A Loop Controller with count 3 runs its children', ['Once', '3 times each time it is reached', 'Forever', 'Randomly'], 1, 'Count.', 'Inside the thread loop.')
K.quiz('m', 'Which controller picks one child at random?', ['Random Controller', 'Random Order Controller', 'Interleave', 'Simple'], 0, 'One child.', 'Random Order runs all in random order.')
K.quiz('m', 'If Controller condition that is fast and recommended', ['JavaScript without the expression box', '${__jexl3(...)} or ${__groovy(...)} with Interpret Condition as Variable Expression ticked', 'A CSV file', 'A timer'], 1, 'Functions.', 'Avoid starting a script engine each time.')
K.quiz('m', 'Throughput Controller 50 percent, Percent Executions, 12 iterations. Runs?', ['About 6, could be anything', '6, it counts instead of rolling dice', '12', '0'], 1, 'Counted.', 'It runs every second iteration.')
K.quiz('m', 'Generate parent sample in a Transaction Controller makes', ['No sample', 'The children sub samples of one parent sample', 'Twice as many threads', 'A timer'], 1, 'Parent.', 'Reports show only the parent.')
K.quiz('h', 'Why keep think time out of a Transaction Controller time?', ['It is not allowed', 'Timer time is not server time, so the transaction would look slow', 'Timers stop working', 'It saves memory'], 1, 'Server time only.', 'Leave the include box unticked.')
K.quiz('h', 'A While Controller with a condition that never becomes false', ['Stops after 10 loops', 'Loops forever and the thread never moves on', 'Fails at once', 'Runs once'], 1, 'Needs an exit.', 'Add a counter or a time limit.')
K.quiz('h', 'Best way to share one login across ten plans?', ['Copy and paste it', 'Save it as a Test Fragment file and use Include Controllers', 'Use a Random Controller', 'Use the recorder each time'], 1, 'One source.', 'Module Controller for the same plan.')
K.quiz('x', 'Interview: 70 percent browse, 20 percent search, 10 percent buy. How do you model it?', ['One sampler', 'Either separate thread groups sized 70, 20, 10, or one group with Throughput or Switch controllers driven by data, then check the real mix in the results', 'Three timers', 'Random Order Controller'], 1, 'Mix.', 'Verify the counts after the run.')

K.calc('e', '5 users, 4 loops, Once Only login. Logins?', '5', 'Once per user.', ['Each thread logs in once.', '5 threads.', eq('5 logins')], check=5)
K.calc('e', 'Loop Controller 3 inside 10 thread loops. Runs of its sampler per user?', '30', 'Multiply.', ['3 per loop.', '&times; 10.', eq('30')], check=30)
K.calc('m', 'Throughput Controller 20 percent, 50 iterations in total. Runs?', '10', 'Percent of total.', ['50 &times; 0.2.', '= 10.', eq('10 runs')], check=10)
K.calc('m', 'Transaction of Home 120 ms and List 80 ms, timer 1,000 ms not included. Transaction time?', '200', 'Add the children.', ['120 + 80.', 'Timer not counted.', eq('200 ms')], check=200)
K.calc('h', 'Same with the include timers box ticked. Transaction time?', '1200', 'Add the timer.', ['200 ms of requests.', '+ 1,000 ms timer.', eq('1,200 ms')], check=1200)
K.calc('h', 'Journey: 4 users, 3 loops, 2 page Browse, Loop 2 detail, 50 percent search, cart always, 1 random, Once login. Samplers in total?', '82', 'Add all parts.', ['Login 4, Browse 24, detail 24.', 'Search 6, cart 12, random 12.', eq('4 + 24 + 24 + 6 + 12 + 12 = 82')], check=82)

K.assign('tp', 'm', 'Throughput Controller decisions',
         '<p>Write <code>runs(iterations, percent)</code>. Return a list of True or False, one per iteration, using the JMeter rule: in iteration i (from 1) run when (100 * runs_so_far + 50) / i is less than percent.</p>',
         '''
def runs(iterations, percent):
    # your code here
    pass
''', [('runs(4, 50)', [False, True, False, True]), ('runs(3, 100)', [True, True, True]), ('runs(3, 0)', [False, False, False]), ('runs(5, 20)', [False, False, True, False, False])],
         '''
def runs(iterations, percent):
    out, done = [], 0
    for i in range(1, iterations + 1):
        go = (100 * done + 50) / i < percent
        done += go
        out.append(go)
    return out
''', 'Keep a running count of runs.', '<p>Adding 50 makes the controller wait half a step before its first run, so the share stays centred on the percent.</p>')
K.assign('count', 'e', 'Count journey samples',
         '<p>Write <code>samples(users, loops, inner)</code> for a plan with a Once Only login, two Browse samplers and a Loop Controller of <code>inner</code> product detail samplers per iteration. Return the total samplers (no transaction samples).</p>',
         '''
def samples(users, loops, inner):
    # your code here
    pass
''', [('samples(4, 3, 2)', 52), ('samples(1, 1, 0)', 3), ('samples(10, 5, 1)', 160)],
         '''
def samples(users, loops, inner):
    return users + users * loops * (2 + inner)
''', 'Login once per user, the rest every loop.', '<p>Check this number against the results after a run.</p>')

K.must('Controllers', 'Simple, Loop, Once Only, Transaction, If, While, Switch, ForEach, Throughput, Random, Interleave, Random Order, Runtime, Critical Section, Module, Include.')
K.must('Once Only', 'Runs in the first iteration of each thread (and of each looping parent). Use it for login.')
K.must('Transaction', 'Adds one sample per step. Generate parent sample makes children sub samples. Keep timers out.')
K.must('Conditions', 'Interpret Condition as Variable Expression with ${__jexl3()} or ${__groovy()}. Give While a way out.')
K.must('Mix', 'Throughput Controller Percent Executions counts runs to keep the share (no dice). Or use one thread group per visitor type.')

T = K.topic(
    slug='jm-controllers', topic='jm-controllers', step=(2, 'Logic, timing and checks', 'jm-b2', 'Control the flow of each user, add think time, check every answer and read the results.', 'Building test plans'),
    title='Logic controllers: model what real users do', short='Logic controllers', badge='2.1', minutes=40,
    lead='Loop, Once Only, Transaction, If, While, Switch, ForEach, Throughput, Random and the reuse controllers, with a real shopper journey that uses six of them.',
    desc='JMeter logic controllers, Simple Controller, Loop Controller, Once Only Controller, Transaction Controller, Generate parent sample, If Controller, __jexl3, __groovy, While Controller, Switch Controller, ForEach Controller, Throughput Controller, Random Controller, Interleave Controller, Random Order, Runtime Controller, Critical Section, Module Controller, Include Controller, Test Fragment',
    summary='Use logic controllers to shape each virtual user like a real visitor.',
    keywords=['Loop Controller', 'Once Only', 'Transaction Controller', 'If Controller', 'Throughput Controller'],
    recap='<p>Controllers shape each iteration: login once, measure steps with transactions, decide with If, and mix traffic with Throughput or Random controllers.</p>',
    added='2026-12-03')
