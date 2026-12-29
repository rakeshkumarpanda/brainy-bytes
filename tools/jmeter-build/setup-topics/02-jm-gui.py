# Setup 1.2: a tour of the JMeter GUI and how a test plan runs. Checked against the JMeter 5.6.3 user manual: "Elements
# of a Test Plan" (thread groups, controllers, samplers, logic controllers, listeners, timers, assertions, configuration
# elements, pre and post processors), "Execution order" (configuration elements, pre processors, timers, sampler, post
# processors, assertions, listeners) and "Scoping rules", the HTTP Header Manager note that multiple header managers are
# merged, "Hints and tips" (Ctrl+0 to Ctrl+9 add elements, gui.quick_* properties) and bin/templates/templates.xml.
# Screenshots are real, taken with screens/gui.py.
from cvkit import Kit, ladder, note, deep, table, viz, eq
from coreaikit import recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see, shot, gotcha

chapter('jm-gui')
K = Kit()

K.code('order', r'''
# JMeter's fixed order for one sampler, whatever order the elements sit in the tree
ORDER = ["config", "pre processor", "timer", "SAMPLER", "post processor", "assertion", "listener"]
in_scope = {  # elements that apply to the sampler "Login"
    "assertion": ["Status is 200"], "timer": ["Think 1 s", "Random 0 to 500 ms"],
    "post processor": ["Extract token"], "pre processor": ["Set timestamp"],
}
step = 1
for kind in ORDER:
    for name in (["Login"] if kind == "SAMPLER" else in_scope.get(kind, [])):
        print(step, kind, "->", name)
        step += 1
''')

K.code('timers', r'''
# Timers are cumulative: every timer in scope adds its delay before the sampler
timers_ms = {"Constant Timer": 1000, "Uniform Random Timer (this time)": 230}
total = sum(timers_ms.values())
print("delay before the request:", total, "ms")
''')

K.code('names', r'''
# JMeter's thread name format: group name + " " + group number + "-" + thread number
groups = [("Shoppers", 3), ("Admins", 2)]
for g, (name, threads) in enumerate(groups, start=1):
    for t in range(1, threads + 1):
        print(f"{name} {g}-{t}")
''')

K.lesson('window', 'The JMeter window', f'''
<h3>In the driver&rsquo;s cab</h3>
<p>Anybody who gets into the cab of a crane for the first time sees 40 levers and thinks, &ldquo;I will never learn this.&rdquo; The instructor says, &ldquo;For the first week you need three. Leave the rest alone.&rdquo;</p>
<p>The window of JMeter has the same effect. There are many small pictures at the top, a tree on the left, fields on the right. But it consists of only two parts. On the left it says what there is. On the right it says how the thing is set that you have just clicked on the left. Everything else is accessories.</p>
{shot('gui-testplan.png', 'The Test Plan selected: the tree on the left and its settings on the right.')}
<h3>Find these five things</h3>
<p>Look at the picture and find them, one after another.</p>
<p>The tree on the left with the uppermost entry &ldquo;Test Plan&rdquo;. Each test begins there, and everything that you add hangs below it like a branch.</p>
<p>The panel on the right. It changes with each click on the left.</p>
<p>The green arrow at the top. It starts the test.</p>
<p>The counter at the top right, for example 0/5. In front there is the number of virtual users who are working at the moment, behind it how many there are in all.</p>
<p>And the yellow triangle next to it. If there is a number other than 0 beside it, something is written in the log. Click on it, and you see what. Beginners overlook this triangle and wonder for an hour.</p>
{table(['Part', 'What it does'], [
    ['Menu bar', 'File (open, save, templates), Edit, Search, Run (start, stop, remote), Options (look and feel, log viewer, plugins), Tools, Help'],
    ['Toolbar', 'New, templates, open, save, cut, copy, paste, add, remove, start, start no pauses, stop, shutdown, clear, clear all, search, functions helper, help'],
    ['Tree (left)', 'The test plan. Elements nest under each other'],
    ['Panel (right)', 'The settings of the selected element'],
    ['Top right', 'Elapsed time, log errors (warning triangle), active threads out of total']])}
{gotcha('The toolbar has two stop buttons. Stop (the red octagon) kills threads at once. Shutdown (the grey one) lets each thread finish its current sample first, which gives cleaner results.')}
<h3>Two ways of stopping</h3>
<p>The difference between the two stop buttons is like the end of a school lesson. You can switch off the light, and everybody has to leave their sentence unfinished. Or you say, &ldquo;Finish what you are writing, then you may go.&rdquo;</p>
<p>The red octagon switches off the light. Requests that were on their way are cut off, and in the results they show up as errors which are none. The other, Shutdown, waits until everybody has finished. Get used to the second one. You take the first when something is running wild.</p>
<h3>How to add something</h3>
<p>Everything in this window is done with a single movement: click with the right button on the place in the tree under which the new thing is to hang, choose Add, choose the family, choose the element. The place matters. If you right-click on the thread group, the new element hangs on the thread group. If you right-click on the request, it hangs below the request.</p>
<p>If something has landed in the wrong place, you need not delete it. Take it with the mouse and pull it to where it belongs. When you let go, a small menu asks whether it should go before, after, or inside the element on which you have dropped it. &ldquo;Add as Child&rdquo; means inside. This is the choice that beginners overlook, and afterwards they wonder why the timer applies to everybody.</p>
<p>Practise it for two minutes with a plan that nobody needs. Add a group, three requests and a timer, and then move the timer from one wall to another. It is like practising how to change gears while the car is standing still.</p>
''', kw=['JMeter GUI', 'test plan tree', 'toolbar', 'menu', 'start', 'stop', 'shutdown', 'active threads'])

K.lesson('elements', 'The families of elements', f'''
<h3>The toolbox with nine drawers</h3>
<p>In a good workshop the tools are not lying in a heap. There is a drawer for what cuts, one for what holds, one for what measures. If you need something, you do not think of its name first but of what it is supposed to do. Then you open the right drawer.</p>
<p>JMeter has nine drawers. They are called families, and if you right-click on something in the tree and choose Add, you see them as a list.</p>
{shot('gui-addmenu.png', 'Right click a Thread Group, Add, Sampler: every family has its own submenu.')}
{table(['Family', 'Job', 'Examples'], [
    ['Thread Group', 'The virtual users and how they start', 'Thread Group, setUp and tearDown Thread Group, Open Model Thread Group'],
    ['Sampler', 'Sends one request and records the result', 'HTTP Request, JDBC Request, JSR223 Sampler, TCP Sampler'],
    ['Logic Controller', 'Decides order and repetition', 'Transaction, If, Loop, While, ForEach, Throughput'],
    ['Config Element', 'Settings and data', 'HTTP Request Defaults, Header Manager, Cookie Manager, CSV Data Set Config'],
    ['Pre Processor', 'Runs before a sampler', 'JSR223 PreProcessor, User Parameters'],
    ['Post Processor', 'Runs after a sampler', 'JSON Extractor, Regular Expression Extractor, Boundary Extractor'],
    ['Timer', 'Waits before a sampler', 'Constant Timer, Uniform Random Timer, Constant Throughput Timer'],
    ['Assertion', 'Checks the response', 'Response Assertion, JSON Assertion, Duration Assertion'],
    ['Listener', 'Shows or saves results', 'View Results Tree, Summary Report, Aggregate Report, Backend Listener']])}
<h3>Nine families in one restaurant visit</h3>
<p>It is easiest to remember them by means of a story. A test for a restaurant.</p>
<p>The thread group: &ldquo;20 guests come within ten minutes.&rdquo; So who, how many, when.</p>
<p>The sampler is what a guest really does: &ldquo;Order a soup.&rdquo; This is the only family that sends something. All the others only prepare, check or write down. If there is no sampler in your plan, then nothing happens at all.</p>
<p>The logic controller decides on the sequence: &ldquo;Three rounds of drinks,&rdquo; or, &ldquo;Only if the soup was good, order dessert.&rdquo;</p>
<p>The config element settles things that apply to everybody: &ldquo;We are in the restaurant at the station.&rdquo; So nobody has to repeat it with every order.</p>
<p>The pre processor does something immediately before: &ldquo;Look at the clock and write down the time.&rdquo;</p>
<p>The post processor something immediately after: &ldquo;Read the table number from the receipt,&rdquo; so that one can use it later.</p>
<p>The timer is a pause. &ldquo;Look at the menu for two minutes.&rdquo;</p>
<p>The assertion checks: &ldquo;Was it really soup, or did they bring salad?&rdquo;</p>
<p>And the listener is the friend who sits next to you and writes everything down.</p>
<p>If you want to build something in future and do not know what it is called, ask yourself which of these nine sentences it belongs to. Then you know the drawer, and in it there are seldom more than ten things.</p>
<h3>Four are enough for the beginning</h3>
<p>For a sensible first test you need a thread group, a sampler, a timer and an assertion. Add a listener in order to see something. This is the three levers in the crane. In the next chapter you will build precisely this.</p>
''', kw=['elements', 'sampler', 'logic controller', 'config element', 'pre processor', 'post processor', 'timer', 'assertion', 'listener', 'test fragment'])

K.lesson('order', 'Execution order and scope', f'''
<h3>The rules at the gate and on the classroom door</h3>
<p>At a school there is a sign at the main gate: &ldquo;No running in the building.&rdquo; It applies to everybody. On the door of the chemistry room there is another one: &ldquo;Wear goggles.&rdquo; It only applies inside. And on one particular bottle there is a label: &ldquo;Use only with gloves.&rdquo; It only applies to this bottle.</p>
<p>What applies to somebody who is standing in the chemistry room and picks up this bottle? All three. What applies to somebody in the music room? Only the one at the gate.</p>
<p>And there is one more thing. It does not matter whether the sign at the gate hangs above or below another sign. It is not read &ldquo;first&rdquo;. It applies.</p>
<p>This is the whole secret of the order in JMeter, and it is the most important lesson in this chapter. Whoever has understood it saves themselves half of all the riddles that are asked in forums.</p>
<h3>Two kinds of elements</h3>
<p>Samplers and logic controllers are actions. They are carried out one after another, from the top to the bottom, as they stand in the tree.</p>
<p>Everything else is a sign on the wall. Timers, assertions, config elements, pre and post processors, listeners. It does not matter whether they are above or below the sampler. What matters is on which wall they hang. If they hang on the thread group, they apply to every sampler in it. If they hang below a single sampler, then only to this one. This area is called the scope.</p>
{viz('jmorder')}
<h3>Watching it with your own eyes</h3>
<p>The animation shows the example from the JMeter manual. In the tree a post processor stands first, then two samplers, then a timer, an assertion, a pre processor and so on, all mixed up. Whoever reads from the top to the bottom would think that the post processor runs first.</p>
<p>Play it. For sampler 1: pre processor, timer 1, timer 2, then the sampler, then the two post processors, then the assertion. And then for sampler 2 all of it once more, in the same order.</p>
<p>15 steps for a plan with two samplers. The two really important ones are number 4 and number 11. Everything else is about them, like the people who get an actor ready for the stage and take off his make-up afterwards.</p>
<p>Now take the second suggestion. There an assertion hangs below only one of the samplers. Watch how it is missing with the other.</p>
<h3>The fixed order</h3>
<p>For each individual sampler the sequence is always: settings, pre processors, timers, the sampler itself, post processors, assertions, listeners. You can remember it as a visit to the dentist. The file is fetched. The bib is put on. One waits. The treatment. The bib is taken off. The dentist checks whether everything is all right. The assistant writes it down.</p>
{run('order')}
<p>The program puts mixed-up elements into this order. Six lines, and in the middle the sampler in capital letters. Before it, three things that happened in the meantime. After it, two.</p>
{run('timers')}
<h3>The trap with two pauses</h3>
<p>Here two timers hang on the same wall, one with 1,000 ms and one with a random value, which was 230. The result: 1,230 ms. They are added up.</p>
<p>This surprises people because they expect that the second one will replace the first. No. Two signs, both apply. And now the case that happens most often. Somebody puts one single timer of one second at the level of the thread group and thinks, &ldquo;One second between the rounds.&rdquo; In the group there are five samplers. The sign applies to each of them. So it is five seconds per round and not one. The test has only a fifth of the load that was planned, and nobody understands why.</p>
{note('Put an assertion or extractor as a child of the one sampler it is meant for. Placed at thread group level it runs after every sampler, which is slower and often fails on the wrong responses.', 'warn')}
<p>If you want a pause in only one place, hang the timer below the one sampler before which it should happen. Before and not after, since timers always run before their sampler, no matter where they stand in the tree.</p>
<h3>Finding the scope without guessing</h3>
<p>There is a simple method for finding out what applies to a sampler. Put your finger on it in the tree. Then go up, step by step, to the element in which it is contained, then to the one in which this one is contained, up to the test plan. On each of these levels look at which signs are hanging directly there. All of them apply. What hangs in a side branch does not apply.</p>
<p>Take a plan with a thread group in which there are two folders, &ldquo;Search&rdquo; and &ldquo;Pay&rdquo;. In &ldquo;Search&rdquo; there is an assertion with the text &ldquo;results&rdquo;. Two requests are in &ldquo;Search&rdquo;, three in &ldquo;Pay&rdquo;. On which requests is it checked whether &ldquo;results&rdquo; is on the page? Put your finger on the first request in &ldquo;Pay&rdquo;. You go up to &ldquo;Pay&rdquo;, there is nothing there. You go up to the thread group, nothing there either. The assertion hangs in the side branch, so it does not apply. It is checked on two requests and not on five.</p>
<p>Now drag the assertion one level higher with the mouse, by mistake, since this happens easily. Suddenly it hangs on the thread group. All five are checked for &ldquo;results&rdquo;. The three pages for paying do not have this word, and all three turn red. The server is perfectly healthy. You have only hung a sign on the wrong wall. If several requests turn red all at once although you have changed nothing on the server, then look at whether a sign has moved.</p>
''', kw=['execution order', 'scoping rules', 'scope', 'hierarchy', 'timers cumulative', 'order of elements'])

K.lesson('managers', 'Defaults merge, managers do not', f'''
<h3>Three kinds of family rules</h3>
<p>When it comes to the same thing being said twice, there are different customs in a family.</p>
<p>With the holiday packing list one adds things together. Grandmother writes &ldquo;sun cream&rdquo;, mother writes &ldquo;swimming things&rdquo;, and both are packed. If both have written &ldquo;towels&rdquo;, the note of the one who knows the child better counts.</p>
<p>With the front door key it is different. There is one. If two people each have a key to a different house and somebody asks, &ldquo;Which one do we take?&rdquo; nobody can say.</p>
{shot('gui-http.png', 'An HTTP Request with an empty server name: it inherits localhost and port 8080 from HTTP Request Defaults.')}
<h3>Merging and not merging</h3>
<p>HTTP Request Defaults are like the packing list. In the picture the request itself has no server name. The field is empty. JMeter looks for what is missing at the outer signs, and finds localhost and 8080 there. If the request had a server of its own, this would count. The gaps are filled from the outside in.</p>
<p>This is extremely practical. If you have 40 requests and the server moves, you change one line and not 40.</p>
{table(['Config element', 'Several in scope?'], [
    ['HTTP Request Defaults', 'Merged: the sampler\'s own value wins, gaps are filled'],
    ['HTTP Header Manager', 'Merged: closer header with the same name replaces the other'],
    ['HTTP Cookie Manager', 'Not merged: only one is used, so keep exactly one'],
    ['HTTP Authorization Manager', 'Not merged: only one is used'],
    ['CSV Data Set Config', 'Each one reads its own file into its own variables']])}
<p>With the header manager it is also like this: all are put together, and if two say the same thing, the closer one wins.</p>
<p>But the cookie manager is the front door key. If there are two in the scope, then only one is taken, and the manual says expressly that you cannot determine which one. A test with two cookie managers may work today and lose the sign-in tomorrow. So: precisely one per thread group. If you load a plan of somebody else&rsquo;s and the sign-in is lost now and then, count the cookie managers first.</p>
<p>The same applies to the one for passwords.</p>
''', kw=['HTTP Request Defaults', 'Header Manager', 'Cookie Manager', 'merged', 'config scope'])

K.lesson('tips', 'Templates, shortcuts and saving', f'''
<h3>The little tricks of the neighbours</h3>
<p>If you move into a new flat, the neighbour tells you a few things that are in no contract. &ldquo;The left-hand light switch is for the cellar. The post comes at eleven.&rdquo; These are small things, but you use them every day.</p>
{table(['Shortcut', 'Adds or does'], [
    ['Ctrl + R', 'Start the test'],
    ['Ctrl + S', 'Save the plan'],
    ['Ctrl + T', 'Enable or disable the selected element'],
    ['Ctrl + 0', 'Thread Group'],
    ['Ctrl + 1', 'HTTP Request'],
    ['Ctrl + 2', 'Regular Expression Extractor'],
    ['Ctrl + 3', 'Response Assertion'],
    ['Ctrl + 4', 'Constant Timer'],
    ['Ctrl + 8', 'Debug Sampler'],
    ['Ctrl + 9', 'View Results Tree']])}
<h3>Which three you should learn at once</h3>
<p>Ctrl and R starts the test. Ctrl and S saves. And Ctrl and T switches the selected element on or off without deleting it.</p>
<p>This last one is the most useful of the three. If something goes wrong and you do not know what is to blame, switch off half of the elements. If it is still wrong, then the culprit is in the other half. Switch off half of that. With 32 elements you have found it after five attempts, since 32, 16, 8, 4, 2, 1. An electrician does the same thing with the fuses.</p>
<p>The digits are practical once you are building a lot. Ctrl and 0 for a group, 1 for a request, 9 for the tree with the results. You will learn them by themselves.</p>
<h3>Names are for people</h3>
{run('names')}
<p>The program shows how JMeter names its virtual users: the name of the group, then the number of the group, then the number of the user. &ldquo;Shoppers 1-3&rdquo; is the third user of the first group.</p>
<p>If you have not given any names, it says &ldquo;Thread Group 1-3&rdquo; and &ldquo;Thread Group 2-1&rdquo; there, and with the requests &ldquo;HTTP Request&rdquo;, 15 times. In the evening you look at a report with 15 rows which all have the same name. JMeter adds up everything that has the same name in one row. So you do not only have an ugly report but a useless one.</p>
<p>So give each one a name that a person from another department understands: &ldquo;Search for product&rdquo;, &ldquo;Put into basket&rdquo;, &ldquo;Pay&rdquo;. Write it in the way in which somebody would tell it. The extra effort is five seconds per request.</p>
{note('Shortcut keys are set by the gui.quick_0 to gui.quick_9 properties in jmeter.properties. On a Mac use the Command key where Windows uses Control for menu shortcuts.', 'tip')}
<h3>A plan is a text</h3>
<p>The file with the ending .jmx is an ordinary text file, written in XML. This has a pleasant consequence. You can put it under version control with Git, like every program. Then you see who changed what and when, and can go back.</p>
<p>And there is a small collection of finished plans in the menu under File, Templates. Do not take them as a solution. Take them as an example that one can look at. Open &ldquo;Building a Web Test Plan&rdquo;, go through it from the top to the bottom, and for each element ask yourself which drawer it is from and on which wall it hangs. If you can do this, you have understood this chapter.</p>
''', kw=['templates', 'keyboard shortcuts', 'Ctrl R', 'save jmx', 'thread names', 'gui.quick'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>The tree on the left, settings on the right, green button to start.</p>',
    '<p>Nine families of elements and the right click Add menu.</p>',
    '<p>Execution order, scope, merged defaults and single managers.</p>',
    '<p>Readable, reusable plans with fragments, naming rules and reviews in Git.</p>')}
{grow('Find every part of the window.', 'Predict the run order of any tree.', 'Design clean, reusable plans.')}
{deep('why order by type', '<p>Ordering by type makes plans predictable: a timer always waits before its sampler and an extractor always runs before the assertions, whatever order someone dragged them into. The price is that the tree does not read top to bottom like a script, which is why scope mistakes are the most common JMeter bug.</p>')}
<h3>A second example: the running order of a school fete</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Mr Adeyemi organises the summer fete of a primary school. There are 12 stalls, and each class goes round all of them. Last year he wrote a sheet with everything on it, from the top to the bottom. &ldquo;Stall 1: throwing tins. Put on sun hats. Stall 2: sack race. Drink something. Stall 3...&rdquo; The children put on their hats after stall 1, and class 2b only drank something once in three hours, since it said so only once.</p>
<p>This year he divides it differently. He takes two kinds of paper.</p>
<p>On white paper there is what is done one after another. Throwing tins. Sack race. Face painting. These are the samplers. The order is the order on the sheet.</p>
<p>On yellow paper there is what applies. On the door of the school hangs the first yellow sheet: &ldquo;Before each stall: drink something. After each stall: count the children.&rdquo; It hangs outside, so it applies to all 12. At the sack race there is a yellow sheet of its own: &ldquo;Take off your shoes.&rdquo; It only applies there.</p>
<p>A new teacher asks, &ldquo;Do I have to count before or after drinking?&rdquo; Mr Adeyemi has thought about this as well. There is a fixed order for everybody: drink, then play, then count, then enter it in the list. It does not matter in which order the yellow sheets hang on the door.</p>
<p>In the rehearsal something funny happens. At the face painting stall somebody has hung up a yellow sheet, &ldquo;Before this: drink something,&rdquo; with the best of intentions. Now everybody drinks twice there. At this stall it takes ten minutes longer. This is the double timer. The sheet is taken down.</p>
<p>Another problem is the megaphone. There is one on the stage and one with the head teacher. When both make an announcement, nobody knows what applies. One of the two is locked away. This is the second cookie manager.</p>
<p>And each stall gets a real name on its sign. Last year there were &ldquo;Game A&rdquo; to &ldquo;Game L&rdquo;. In the evening they wanted to know which stall had been the most popular. &ldquo;Game F.&rdquo; Nobody remembered what this had been. This year it says &ldquo;Sack race&rdquo; there.</p>
<p>At the end a colleague asks how he managed to explain the whole fete on so little paper. 12 white sheets and 5 yellow ones. &ldquo;I only wrote down once what always applies,&rdquo; he says.</p>
<h3>A wrong belief</h3>
<p>&ldquo;The elements run from the top to the bottom, just as they are in the tree.&rdquo; This applies to two of the nine families, the samplers and the logic controllers. With all the others it depends on where they hang and not on how high up they are. Nearly every beginner loses an afternoon because of this, usually with a timer that pauses in the wrong place or an assertion that suddenly checks everything. If something does not run as expected, do not ask first, &ldquo;What is above it?&rdquo; but, &ldquo;On which wall does it hang?&rdquo;</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Draw the tree of a small plan on a sheet of paper: a group with three requests, a timer at the level of the group, a second timer below request 2, and an assertion below request 3. Then write down for each of the three requests, in the right order, everything that happens. How long is the pause before each one? Then build it, let it run with one user, and compare it with your sheet.</p>
<p>After that try out the second tree in the animation, and before each step say aloud what will come next.</p>
{recap([
    '<b>Window</b>: tree on the left, settings on the right, toolbar with start, stop and shutdown.',
    '<b>Families</b>: thread groups, samplers, logic controllers, config, pre and post processors, timers, assertions, listeners.',
    '<b>Order</b>: config, pre, timers, sampler, post, assertions, listeners. Samplers and controllers in tree order.',
    '<b>Scope</b>: an element applies to samplers at its level and below. Timers add up.',
    '<b>Merging</b>: defaults and header managers merge, cookie and auth managers do not.'],
    'Setup 2.1: your first test plan.')}
{files('Two tasks: predict the run order and the delay from timers.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which element sends a request?', ['Listener', 'Sampler', 'Timer', 'Assertion'], 1, 'It samples the server.', 'HTTP Request is the most common sampler.')
K.quiz('e', 'Which element shows or saves results?', ['Listener', 'Config Element', 'Pre Processor', 'Thread Group'], 0, 'It listens.', 'Summary Report and View Results Tree are listeners.')
K.quiz('e', 'Which shortcut starts the test?', ['Ctrl + R', 'Ctrl + Q', 'Ctrl + P', 'Ctrl + B'], 0, 'R for run.', 'Run, Start in the menu.')
K.quiz('m', 'For one sampler, which runs first?', ['Assertion', 'Timer', 'Post processor', 'Listener'], 1, 'Before the sampler.', 'Order: config, pre, timers, sampler, post, assertions, listeners.')
K.quiz('m', 'An assertion placed as a child of one HTTP Request applies to', ['Every sampler', 'Only that request', 'The next request', 'None'], 1, 'Scope.', 'Children apply to their parent sampler.')
K.quiz('m', 'Two Constant Timers of 500 ms are in scope of a sampler. The wait is', ['500 ms', '1000 ms', '0 ms', '250 ms'], 1, 'They add up.', 'Timers are cumulative.')
K.quiz('m', 'What is the difference between Stop and Shutdown?', ['None', 'Stop kills threads now, Shutdown lets them finish the current sample', 'Shutdown deletes the plan', 'Stop saves the plan'], 1, 'Gentle or hard.', 'Shutdown gives cleaner results.')
K.quiz('h', 'Two Cookie Managers are in scope. What happens?', ['Both are used', 'Only one is used and you cannot choose which', 'JMeter merges them', 'The test fails'], 1, 'Managers are not merged.', 'Keep exactly one per thread group.')
K.quiz('h', 'Two Header Managers set Content-Type differently. What happens?', ['Both headers are sent', 'They are merged, and the closer one replaces the earlier value', 'The first wins always', 'Error'], 1, 'Header Manager is the exception.', 'The component reference says the entries are merged.')
K.quiz('h', 'The second thread of the first group named "Shoppers" is called', ['Shoppers-2', 'Shoppers 1-2', 'Thread 2', '1-2 Shoppers'], 1, 'name group-thread.', 'Format: group name, space, group number, dash, thread number.')
K.quiz('x', 'Interview: an extractor at thread group level breaks a test with NOT_FOUND values. Why?', ['JMeter bug', 'It runs after every sampler, so later responses without the value overwrite the variable with the default', 'Too many threads', 'The timer is wrong'], 1, 'Scope.', 'Move it under the one sampler whose response holds the value.')

K.calc('e', 'Timers of 1,000 ms and 300 ms are in scope. Delay before the sampler in ms?', '1300', 'Add them.', ['1,000.', '+ 300.', eq('1,300 ms')], check=1300)
K.calc('e', 'A tree has 3 samplers and one assertion at thread group level. How many times does the assertion run per loop?', '3', 'Once per sampler in scope.', ['3 samplers.', 'Each gets the assertion.', eq('3 times')], check=3)
K.calc('m', '5 threads, 2 loops, 3 samplers each with its own child assertion. How many assertion runs in total?', '30', 'Threads times loops times samplers.', ['5 &times; 2 = 10 iterations.', '&times; 3 samplers.', eq('30 runs')], check=30)
K.calc('m', 'Two groups of 3 and 2 threads. How many thread names exist?', '5', 'Add.', ['3 in group 1.', '+ 2 in group 2.', eq('5 names')], check=5)
K.calc('h', 'A plan has a 500 ms timer at group level and a 200 ms timer under one of 4 samplers. Total timer delay per iteration in ms?', '2200', 'Group timer applies to all 4.', ['4 &times; 500 = 2,000.', '+ 200 for one sampler.', eq('2,200 ms')], check=2200)
K.calc('h', 'With 2,200 ms of timers and 4 samplers of 100 ms each, how long is one iteration in ms?', '2600', 'Timers plus sampler times.', ['Samplers: 4 &times; 100 = 400.', '2,200 + 400.', eq('2,600 ms')], check=2600)

K.assign('runorder', 'm', 'Predict the run order',
         '<p>Write <code>run_order(elements)</code>. elements is a list of (name, kind) pairs in scope of one sampler, in tree order. kind is one of "config", "pre", "timer", "sampler", "post", "assert", "listener". Return the names in the order JMeter runs them. Within a kind keep tree order.</p>',
         '''
def run_order(elements):
    # your code here
    pass
''', [('run_order([("A", "assert"), ("S", "sampler"), ("T", "timer")])', ['T', 'S', 'A']), ('run_order([("L", "listener"), ("P2", "post"), ("P1", "pre"), ("S", "sampler"), ("P3", "post")])', ['P1', 'S', 'P2', 'P3', 'L']), ('run_order([])', [])],
         '''
def run_order(elements):
    order = ["config", "pre", "timer", "sampler", "post", "assert", "listener"]
    out = []
    for kind in order:
        for name, k in elements:
            if k == kind:
                out.append(name)
    return out
''', 'Loop over the kinds in JMeter order, then over the elements.', '<p>This is exactly the rule from the JMeter manual, written as code.</p>')
K.assign('delay', 'e', 'Total timer delay',
         '<p>Write <code>delay(timers)</code> that returns the total wait in ms. timers is a list of delays in ms of every timer in scope.</p>',
         '''
def delay(timers):
    # your code here
    pass
''', [('delay([1000, 300])', 1300), ('delay([])', 0), ('delay([5])', 5)],
         '''
def delay(timers):
    return sum(timers)
''', 'Timers add up.', '<p>Forgetting a timer at group level is a common reason a test runs slower than planned.</p>')

K.must('Window', 'Tree on the left, settings on the right. Start Ctrl+R. Stop kills threads, Shutdown lets them finish the current sample.')
K.must('Families', 'Thread groups, samplers, logic controllers, config elements, pre processors, post processors, timers, assertions, listeners, test fragments.')
K.must('Order', 'Config, pre processors, timers, sampler, post processors, assertions, listeners. Samplers and controllers run in tree order.')
K.must('Scope', 'Elements apply to samplers at their level and below. Children apply only to their parent sampler. Timers add up.')
K.must('Merging', 'HTTP Request Defaults and Header Managers merge. Cookie and Authorization managers do not, keep one.')

T = K.topic(
    slug='jm-gui', topic='jm-gui', step=(1, 'Install and meet JMeter', 'jm-s1', 'Install Java and JMeter on your computer and learn your way around the window.', 'Setup and first plan'),
    title='A tour of the JMeter GUI: elements, order and scope', short='The GUI, order and scope', badge='1.2', minutes=40,
    lead='Every part of the JMeter window with real screenshots, the nine families of test plan elements, the fixed execution order, scoping rules, which config elements merge, templates and keyboard shortcuts.',
    desc='JMeter GUI, test plan tree, toolbar, elements, thread group, sampler, logic controller, config element, pre processor, post processor, timer, assertion, listener, execution order, scoping rules, HTTP Request Defaults, Header Manager merge, Cookie Manager, templates, keyboard shortcuts',
    summary='Find your way around JMeter and predict the order elements run in.',
    keywords=['GUI', 'elements', 'execution order', 'scope', 'templates'],
    recap='<p>Samplers and controllers run in tree order. Every other element runs by type around each sampler in its scope: config, pre processors, timers, sampler, post processors, assertions, listeners.</p>',
    added='2026-12-03')
