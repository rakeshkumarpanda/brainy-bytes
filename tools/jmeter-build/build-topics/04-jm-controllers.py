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
<h3>The stage directions</h3>
<p>A play consists of more than sentences. In between there is, &ldquo;Three times, louder each time.&rdquo; &ldquo;Only if the door is open.&rdquo; &ldquo;Either the first or the second servant enters.&rdquo; &ldquo;All of this in one breath.&rdquo; The actors do not speak these words. But without them it would be a list of sentences and not a play.</p>
<p>Samplers are the sentences. Logic controllers are the stage directions. They do not send anything themselves. They decide which of the requests is sent, how often, and in what order.</p>
<h3>Why this is needed</h3>
<p>Without them your virtual user goes through the whole list from the top to the bottom, in every round. Sign in, look, search, put into the basket, pay. And then from the front: sign in once more. Nobody behaves like this. A person signs in once, looks at eight things, searches for something now and then, and buys on every tenth visit.</p>
<p>If you test the wrong behaviour, the numbers are wrong too. A sign-in is expensive for a server, since passwords are checked on purpose with a slow method. With a sign-in in every round you would have eight times as many of them as in reality. The server would groan, and you would look for the reason in the wrong place.</p>
{viz('jmctrl')}
<h3>Following one user through four rounds</h3>
<p>In the animation one single user makes four rounds through a plan with six stage directions. Let us look at each round.</p>
<p>Round 1: seven requests. Sign-in, since it is the first round. Start page and list. Two products. The search is left out. Into the basket. And one of the two at random, Health.</p>
<p>Round 2: seven again, but different ones. No sign-in any more. In its place the search is there this time.</p>
<p>Round 3: six. No sign-in, no search.</p>
<p>Round 4: seven, with search.</p>
<p>7 + 7 + 6 + 7 = 27</p>
<p>Now play with the controls. Set the search to 25%, and it only comes in every fourth round. Set the number of products to 0, and this part is left out completely. And take away the tick for the pass. Then nobody puts anything into the basket. This is right, since without a pass one would only get a 401.</p>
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
<h3>Which ones you need first</h3>
<p>15 is a lot. For nine plans out of ten five of them are enough: Once Only, Loop, Transaction, If, Throughput. Look at the others when you have a sentence with exactly the word from the right-hand column. &ldquo;One of several&rdquo; leads to Random. &ldquo;One after another, a different one each time&rdquo; leads to Interleave. &ldquo;For each one that was found&rdquo; leads to ForEach.</p>
<h3>Reading the tree aloud</h3>
<p>There is a simple method for understanding a plan with controllers that somebody else has built. Start at the top and turn each line into half a sentence. &ldquo;Once only: sign in. Then, as one step: start page and list. Then twice: look at a product. In every second round: search. If there is a pass: put it into the basket. And at the end one of the two: health or statistics.&rdquo;</p>
<p>If the sentences make sense, the plan is good. If you hear yourself saying, &ldquo;If there is a pass, then in every third round, as long as there is something, one of the four,&rdquo; then nobody will understand it in half a year, and you will not either. Do it with your own plans before you show them to somebody. It takes a minute.</p>
''', kw=['logic controllers', 'Loop Controller', 'Once Only', 'If Controller', 'Throughput Controller', 'Random Controller', 'Switch', 'ForEach', 'While', 'Interleave'])

K.lesson('journey', 'A real journey built with controllers', f'''
<h3>A Saturday at the market</h3>
<p>Four friends go to the market. At the entrance each of them gets a stamp on the hand, once. Then they make three rounds. In every round they walk past the flower stand and the vegetable stand, look at two stalls more closely, and buy something if they have a stamp. In every second round they ask the man at the information desk. And at the end of every round they either look at the clock or at the weather.</p>
<p>The plan in this lesson is precisely this Saturday.</p>
{jplan('journey', 'Shopper journey: 4 users, 3 loops', JOURNEY, notes=[
    ('Once Only: log in', 'Runs only in the first iteration of each thread. A JSON Extractor saves the token.'),
    ('Browse', 'Transaction Controller: one extra sample with the total time of Home page and Product list.'),
    ('Loop 2 times', 'Opens two products with a random id from 1 to 6.'),
    ('Throughput 50 percent', 'Percent Executions mode: Search runs in every second iteration, so half of the time.'),
    ('If logged in', 'The condition ${__groovy(vars.get("token") != "NOT_FOUND")} must return true.'),
    ('Random pick', 'Runs one child, Health or Stats, each time.')])}
<h3>Calculating before you look</h3>
<p>Before you read the table, work it out. Four people, three rounds, so 12 rounds.</p>
<p>Sign-in: once per person, 4. Start page and list: 12 each. Products: two per round, 24. Search: every second round, 6. Basket: in each round, 12. Health or statistics: together 12.</p>
<p>4 + 12 + 12 + 24 + 6 + 12 + 12 = 82</p>
{run('count')}
<p>The program says 82, and the last line of the run says 82 as well. Now look at the table: every row is right, and the last two are 7 and 5. These two were drawn by lot. Only their sum is fixed.</p>
<p>Below it there is a total of 94. It is 12 more. These are the 12 lines with the name &ldquo;Browse&rdquo;. This is not a request but a stopwatch over two requests. You will get to know it in the next lesson.</p>
<h3>The habit behind it</h3>
<p>This little sum is worth more than it seems. If 82 are expected and 82 come, you know that every stage direction does what you think it does. If 91 come, you have made a mistake, and it is much cheaper to find it with four users than with 400.</p>
<p>Professionals write this sum into their plan as a comment. &ldquo;At 4 users and 3 rounds: 82.&rdquo; Whoever changes something in it a year later can check within ten seconds whether it is still right.</p>
''', kw=['journey', 'Transaction Controller', 'Once Only', 'token', 'real run'])

K.lesson('trans', 'Transaction Controller: measure a whole step', f'''
<h3>How long does breakfast take</h3>
<p>If somebody asks you how long breakfast takes, you do not say, &ldquo;The egg six minutes, the coffee four, the toast two.&rdquo; You say, &ldquo;A quarter of an hour.&rdquo; The person who asks is not interested in the individual parts.</p>
<p>A customer is just like this. They press &ldquo;Pay&rdquo;. Behind it five requests run. They do not care which of them took how long. They look at the turning circle and count.</p>
<p>A Transaction Controller is a stopwatch over several requests. It adds a line to the results with the time of everything inside it.</p>
{cfg('Transaction Controller fields', [
    ('Generate parent sample', 'unticked', 'Ticked: children become sub samples of one parent sample'),
    ('Include duration of timer and pre-post processors in generated sample', 'unticked', 'Ticked: think time is added to the time')])}
<h3>The line &ldquo;Browse&rdquo;</h3>
<p>In the run of the previous lesson the start page took 21 ms on average, the product list 21. And &ldquo;Browse&rdquo; took 43. This is the sum plus a tiny bit for the change between the two. The customer experiences the 43.</p>
<p>There are two ways of writing it down. Without the first tick you get the parts and in addition the sum, each in a row of its own. With the tick, the parts are tucked away under the sum, and in the report only the sum is visible. The first is good for looking for the culprit, the second for a report to the management.</p>
<p>Take care with the total if you use the first one. It counts the parts and the sum as well. In our run there were 94 rows, although only 82 requests were sent. Whoever reads off &ldquo;requests per second&rdquo; from the total row gets a number that is 15% too high.</p>
{gotcha('The transaction fails when any child fails. A Transaction Controller with a timer inside and the include box ticked will look slow even when the server is fast. Keep think time outside, or leave the box unticked.')}
<h3>The question of the pauses</h3>
<p>The second tick decides whether the reading time counts. Imagine that there are three pages in the transaction, and on each the customer reads for five seconds. With the tick the transaction takes 15 seconds, and in the meeting somebody turns pale. The server had needed 0.2 seconds of it.</p>
<p>Leave the tick away. And if you want to do something good for the person who comes after you, do not put any pauses into a transaction at all. Then the question never arises.</p>
<h3>A worked example with a payment</h3>
<p>Behind the button &ldquo;Pay&rdquo; there are five requests: check the basket 40 ms, calculate the postage 120, ask the bank 900, save the order 60, show the confirmation 80. One after another:</p>
<p>40 + 120 + 900 + 60 + 80 = 1,200 ms</p>
<p>The customer waits for 1.2 seconds. This is the row of the transaction. If the target says, &ldquo;Payment in under one second,&rdquo; then it has been missed, although four of the five requests are very fast.</p>
<p>Now you can see from the five rows below it where it makes sense to work. If somebody makes the saving twice as quick, 30 ms are gained, and nobody notices anything. If the bank answers in 600, everything takes 900, and the target is reached. Without the parts you would only know that it is too slow. Without the sum you would not even know that. So keep both, at least while you are looking for the reason.</p>
''', kw=['Transaction Controller', 'Generate parent sample', 'include timers', 'page time'])

K.lesson('if', 'If, While and Switch: decisions', f'''
<h3>The rules of a household</h3>
<p>&ldquo;If it is raining, take the umbrella.&rdquo; &ldquo;Stir until it is thick.&rdquo; &ldquo;On Mondays paper, on Tuesdays glass, otherwise the general waste.&rdquo; Every household has such sentences, and there are three kinds.</p>
<p>If: one checks once and does it or does not do it. While: one goes on doing it until something is reached. Switch: one looks at a value and chooses from several possibilities.</p>
{table(['Condition', 'Meaning'], [
    ['<code>${__jexl3("${status}" == "PLACED")}</code>', 'True when the variable status is PLACED'],
    ['<code>${__groovy(vars.get("token") != "NOT_FOUND")}</code>', 'True when the extractor found a token'],
    ['<code>${JMeterThread.last_sample_ok}</code>', 'True when the previous sample passed'],
    ['<code>${__jexl3(${counter} &lt; 5)}</code>', 'While Controller: loop until counter reaches 5']])}
<h3>The If Controller and its condition</h3>
<p>The condition has to produce the word true or the word false. This is where most mistakes happen. ${{token}} != &ldquo;NOT_FOUND&rdquo; looks right, but it is only a piece of text and is not calculated. It needs a function around it which does the calculating: ${{__groovy(...)}} or ${{__jexl3(...)}}.</p>
<p>Read the second line in the table aloud: &ldquo;Ask Groovy whether the variable token is something other than NOT_FOUND.&rdquo; If the sign-in went well, there is a pass in it. If not, there is the word NOT_FOUND, because this was agreed with the extractor in this way. You will build it in the chapter on extractors.</p>
<p>Why should you do this at all? Because of the cleanness of your errors. One failed sign-in, and after it five requests which all fail with 401: in the report it says six errors. With the If Controller it says one. So the number of errors is the number of problems.</p>
<p>The third line is short and useful. &ldquo;Was the previous request all right?&rdquo;</p>
<h3>The While Controller and the way out</h3>
<p>You order something and want to wait until it is ready. &ldquo;Ask every second whether it is finished, and stop when it is.&rdquo; This is a While.</p>
<p>And now imagine that it never gets finished. The kitchen has lost the slip. Your user goes on asking for all eternity. During a test of 30 minutes this one user makes 1,800 requests that say nothing. So always give two ways out: &ldquo;until it is ready, or at most 20 times.&rdquo; The last line in the table shows the second half of this.</p>
{note('Old plans use JavaScript conditions without the expression box ticked. They still work but are slow because each check starts a script engine. Use __jexl3 or __groovy with the box ticked.', 'tip')}
<h3>The Switch Controller</h3>
<p>In a list there is a word for each user: &ldquo;card&rdquo;, &ldquo;invoice&rdquo;, &ldquo;voucher&rdquo;. The Switch Controller has three children with precisely these names, and runs the one that fits. If a word comes that does not exist, it takes the child called &ldquo;default&rdquo;, if there is one. If not, nothing happens at all, silently. So always add a &ldquo;default&rdquo; with a request that catches your eye.</p>
{deep('ForEach Controller with an extractor', '<p>A JSON Extractor with Match No. -1 saves every match as <code>id_1</code>, <code>id_2</code> and so on, plus <code>id_matchNr</code>. A ForEach Controller with input prefix <code>id</code> and output variable <code>pid</code> then runs its children once for each value, so <code>/api/products/${pid}</code> opens every product the list returned. You will build this in Data 2.</p>')}
''', kw=['If Controller', '__jexl3', '__groovy', 'While Controller', 'Switch Controller', 'ForEach Controller', 'last_sample_ok'])

K.lesson('mix', 'Throughput, Random and Interleave: the traffic mix', f'''
<h3>The recipe for muesli</h3>
<p>&ldquo;70 grams of oats, 20 of nuts, 10 of raisins.&rdquo; If you throw in equal amounts of each, it is a different breakfast. With the visitors of a website it is just the same. 70 only look, 20 search, 10 buy. This is called the mix, and it decides more about the result than the number of users does. Paying costs a server perhaps fifty times as much as looking. If you have 30% buyers in place of 10, you are testing a different world.</p>
{run('tp')}
<h3>How the Throughput Controller counts</h3>
<p>Look at the output. Round 1: skipped, since 1 of 1 would be 100% and only 50 are wanted. Round 2: runs, now it is 1 of 2, exactly half. Round 3: skipped. Round 4: runs.</p>
<p>So it does not throw dice. It counts and compares, like somebody who hands out a sweet to every second child. The advantage is that you can calculate the number beforehand. The disadvantage is that it is very regular. For a large number of users this does not matter.</p>
{cfg('Throughput Controller fields', [
    ('Based on', 'Percent Executions', 'Or Total Executions'),
    ('Throughput', '50', 'Percent, or the total number of runs'),
    ('Per User', 'unticked', 'Ticked: each thread keeps its own count')])}
<p>A word about &ldquo;Per User&rdquo;. Without the tick all of them count together: every second request overall. With the tick each one counts for themselves. If you have 100 users who only make one round each, and &ldquo;10%&rdquo;, then with the tick nobody will ever do it, since for each single one of them 1 of 1 would be too much. Without the tick it is 10 of 100. This is what one usually wants.</p>
<p>The name is misleading, by the way. It has nothing to do with throughput per second. It is about shares.</p>
{run('pick')}
<h3>At random or in turn</h3>
<p>Above, random: twice Stats, twice Health, once Products and so on, without any order, and there may well be two of the same in a row. Below, in turn: Health, Stats, Products, and again from the front.</p>
<p>At random is more like people. In turn is easier to check.</p>
<h3>Or several groups after all</h3>
<p>There is a second way of making the mix: three thread groups with 70, 20 and 10 users. Many professionals prefer this. In the report you see immediately who did what, and you can change one number without touching the others. The controllers are good when it is the same person who sometimes does this and sometimes that. The groups are good when there are different kinds of people.</p>
{see('jmeter', 'jm-workload', 'Build the mix from real traffic', 'Pro 2: workload models from production logs.')}
''', kw=['traffic mix', 'Throughput Controller', 'Percent Executions', 'Total Executions', 'Random Controller', 'Interleave Controller'])

K.lesson('reuse', 'Reuse: Module, Include and Test Fragments', f'''
<h3>The sheet with the way to school</h3>
<p>A school goes on ten excursions a year. For each one there is a sheet with the plan. On each sheet it says at the top how to get to the station: &ldquo;Out of the back gate, across at the lights, left at the baker&rsquo;s.&rdquo; Then the back gate is closed for building work. Now ten sheets have to be changed. Seven are changed, three are forgotten.</p>
<p>If there had been one single sheet, &ldquo;Way to the station&rdquo;, and on each of the ten only, &ldquo;see the sheet&rdquo;, then one change would have been enough.</p>
{steps('Make a reusable login', [
    'Right click Test Plan, Add, <b>Test Fragment</b>, name it Login module, and put the login samplers inside.',
    'In a thread group, Add, Logic Controller, <b>Module Controller</b>, and pick Login module from the tree in its list.',
    'To share across plans, right click the fragment, Save Selection As, login.jmx, then use an <b>Include Controller</b> with Filename login.jmx.'])}
<h3>Two ways</h3>
<p>A Test Fragment is a piece of a plan that never runs by itself. It is only there to be called. In the same file you call it with a Module Controller. From another file with an Include Controller.</p>
<p>What belongs in it? The sign-in is the classic case. Every plan needs it, it is complicated, and it changes when somebody works on security. Next, the signing out, and perhaps the &ldquo;search for a product&rdquo;.</p>
<h3>Where to stop</h3>
<p>You can also overdo it. If every single step is in a file of its own, then whoever wants to read the plan has to open 14 files. Take out what is used in at least three places. For everything else a copy is all right.</p>
<p>And one practical detail: an Include Controller looks for the file at a relative path from where the plan is, or in a folder that is given in the property includecontroller.prefix. If your plan runs on your computer and not on the server, then this is the first place to look.</p>
''', kw=['Test Fragment', 'Module Controller', 'Include Controller', 'reuse', 'login module'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Samplers in a row, then a Loop Controller.</p>',
    '<p>Once Only login, Transaction Controllers for pages, If for decisions.</p>',
    '<p>Throughput, Random, Switch and ForEach for a realistic mix, conditions with __jexl3 or __groovy.</p>',
    '<p>Test Fragments and modules shared across plans, mix taken from real traffic.</p>')}
{grow('Wrap each page in a Transaction Controller.', 'Add Once Only login and an If Controller.', 'Build a 70, 20, 10 mix.')}
<h3>A second example: the guided tour through the castle</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Mr Lindqvist trains new guides at a castle. For ten years there was one sheet with everything that is to be said, room after room. The guides learned it by heart. And yet the tours were bad, and it took him a while to understand why.</p>
<p>The sheet said what, but not when. A new guide welcomed the visitors in every room, since &ldquo;Welcome to our castle&rdquo; was on the sheet for each. The visitors giggled in the third room. Mr Lindqvist wrote next to it, &ldquo;Once, at the beginning.&rdquo; This is the Once Only Controller.</p>
<p>In the gallery there are 40 pictures. &ldquo;Explain picture 1. Explain picture 2...&rdquo; It took two hours. Now it says, &ldquo;Choose three pictures.&rdquo; This is a loop with a random choice.</p>
<p>&ldquo;Show the tower.&rdquo; On some days the tower is closed, and one guide had stood in front of the locked door with 25 people for ten minutes. Now it says, &ldquo;Only if there is a green ribbon on the door.&rdquo; This is the If Controller.</p>
<p>&ldquo;Wait until everybody is there.&rdquo; Once a man had gone home without saying anything. The group waited for 20 minutes. Now it says, &ldquo;Wait until everybody is there, but for five minutes at the most.&rdquo; This is the While with two ways out.</p>
<p>&ldquo;In every second group tell the story of the ghost.&rdquo; He did it because children who come twice like to hear something new. The guides count. This is the Throughput Controller.</p>
<p>And then the director asked how long a tour takes. Mr Lindqvist had a list: hall 4 minutes, gallery 11, kitchen 6. The director shook his head. &ldquo;The people at the ticket office want one number.&rdquo; So he started his watch at the entrance and stopped it at the exit. 52 minutes. It was more than the sum of the rooms, which was 45. Seven minutes were spent on the stairs. Nobody had ever seen them, since there was no room called &ldquo;stairs&rdquo;. This is the Transaction Controller. Without it, one would have said 45 for years.</p>
<p>For the safety instructions there is one card for all six tours of the castle. When the assembly point was moved, he changed one card. The six sheets only say, &ldquo;Read out the red card.&rdquo;</p>
<p>The sheet has become shorter. What is said has hardly changed. Only the small words in between are new: once, three times, only if, until, every second.</p>
<h3>A wrong belief</h3>
<p>&ldquo;The more controllers, the more realistic.&rdquo; There are plans with If inside While inside Switch, five levels deep. Nobody can calculate any more how many requests should come out. And what one cannot calculate, one cannot check. A plan with three thread groups and one Once Only in each is nearly always better than one with a single group and eleven controllers. If you can no longer explain it to somebody on half a page, then divide it.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Watch somebody at the self-service till for five minutes, or yourself while you are shopping online. Write it down as stage directions: once, for each article, only if, until, sometimes. For every line write which controller it would be.</p>
<p>Then take the plan from this chapter with 10 users and 6 rounds and set the search to 25%. Calculate all the rows of the table beforehand, on paper. Only then let it run. If a row is not right, find out why before you go on.</p>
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
