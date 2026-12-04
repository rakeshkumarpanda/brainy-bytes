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
{talk('When JMeter opens you see two main parts. On the left is the test plan tree. Every item in it is called an element, and every test starts at the Test Plan at the top. On the right is the settings panel of whichever element you selected. Above them are the menu bar and a toolbar with buttons for new, open, save, start, start with no pauses, stop, shut down, clear and search. At the top right a small timer shows how long the test has been running, a warning triangle counts errors in the log, and a counter such as 0 slash 5 shows active threads out of total threads.')}
{shot('gui-testplan.png', 'The Test Plan selected: the tree on the left and its settings on the right.')}
{table(['Part', 'What it does'], [
    ['Menu bar', 'File (open, save, templates), Edit, Search, Run (start, stop, remote), Options (look and feel, log viewer, plugins), Tools, Help'],
    ['Toolbar', 'New, templates, open, save, cut, copy, paste, add, remove, start, start no pauses, stop, shutdown, clear, clear all, search, functions helper, help'],
    ['Tree (left)', 'The test plan. Elements nest under each other'],
    ['Panel (right)', 'The settings of the selected element'],
    ['Top right', 'Elapsed time, log errors (warning triangle), active threads out of total']])}
{gotcha('The toolbar has two stop buttons. Stop (the red octagon) kills threads at once. Shutdown (the grey one) lets each thread finish its current sample first, which gives cleaner results.')}
''', kw=['JMeter GUI', 'test plan tree', 'toolbar', 'menu', 'start', 'stop', 'shutdown', 'active threads'])

K.lesson('elements', 'The families of elements', f'''
{talk('Every element belongs to a family, and you add it by right clicking a node and choosing Add. A Thread Group holds the virtual users. Samplers send requests, for example HTTP Request or JDBC Request. Logic controllers decide the order and how many times samplers run. Config elements hold settings and data, like HTTP Request Defaults, cookie managers or a CSV file. Pre processors run just before a sampler and post processors just after, often to pull values out of a response. Timers add waits. Assertions check that a response is correct. Listeners show or save results. A Test Fragment is a reusable piece that only runs when a Module Controller or Include Controller calls it.')}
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
''', kw=['elements', 'sampler', 'logic controller', 'config element', 'pre processor', 'post processor', 'timer', 'assertion', 'listener', 'test fragment'])

K.lesson('order', 'Execution order and scope', f'''
{talk('This is the most important idea in JMeter. Samplers and logic controllers run in the order they appear in the tree, top to bottom. Every other element runs by type, not by position. For each sampler, JMeter first collects the elements in its scope: elements at the same level and in all its parents, plus its own children. Then it runs them in a fixed order: config elements, pre processors, timers, the sampler, post processors, assertions, and finally listeners. An element placed under a sampler applies only to that sampler. An element placed at the thread group level applies to every sampler in it. Timers add up: two timers in scope means two waits.')}
{viz('jmorder')}
{run('order')}
{run('timers')}
{note('Put an assertion or extractor as a child of the one sampler it is meant for. Placed at thread group level it runs after every sampler, which is slower and often fails on the wrong responses.', 'warn')}
''', kw=['execution order', 'scoping rules', 'scope', 'hierarchy', 'timers cumulative', 'order of elements'])

K.lesson('managers', 'Defaults merge, managers do not', f'''
{talk('Config elements also follow scope, with one twist. Default elements, like HTTP Request Defaults, are merged: a sampler takes its own values first and fills the gaps from every Defaults element in scope. Cookie Manager and Authorization Manager are not merged: if two are in scope, only one is used and you cannot choose which, so keep one per thread group. The HTTP Header Manager is the exception: several header managers are merged, and a header with the same name in a closer manager replaces the earlier one.')}
{shot('gui-http.png', 'An HTTP Request with an empty server name: it inherits localhost and port 8080 from HTTP Request Defaults.')}
{table(['Config element', 'Several in scope?'], [
    ['HTTP Request Defaults', 'Merged: the sampler\'s own value wins, gaps are filled'],
    ['HTTP Header Manager', 'Merged: closer header with the same name replaces the other'],
    ['HTTP Cookie Manager', 'Not merged: only one is used, so keep exactly one'],
    ['HTTP Authorization Manager', 'Not merged: only one is used'],
    ['CSV Data Set Config', 'Each one reads its own file into its own variables']])}
''', kw=['HTTP Request Defaults', 'Header Manager', 'Cookie Manager', 'merged', 'config scope'])

K.lesson('tips', 'Templates, shortcuts and saving', f'''
{talk('File, Templates gives ready made plans. JMeter 5.6.3 ships templates such as Recording, Recording with Think Time, Building a Web Test Plan, Building an Advanced Web Test Plan, JDBC Load Test, Functional Testing Test Plan, Think Time at a point and Simple HTTP request. Keyboard shortcuts save time: Control and R starts the test, and Control with a digit adds a common element under the selected node, for example Control 0 a Thread Group, Control 1 an HTTP Request and Control 9 a View Results Tree. Save often with Control and S. The plan is saved as a .jmx file, which is plain XML, so keep it in Git with your code.')}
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
{run('names')}
{note('Shortcut keys are set by the gui.quick_0 to gui.quick_9 properties in jmeter.properties. On a Mac use the Command key where Windows uses Control for menu shortcuts.', 'tip')}
''', kw=['templates', 'keyboard shortcuts', 'Ctrl R', 'save jmx', 'thread names', 'gui.quick'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner can find the tree, add elements and press start. A student knows every family and the execution order. A professional places every element at the narrowest scope that works. An expert designs plans that are easy for others to read, with test fragments, clear names and no hidden scope surprises.')}
{ladder(
    '<p>The tree on the left, settings on the right, green button to start.</p>',
    '<p>Nine families of elements and the right click Add menu.</p>',
    '<p>Execution order, scope, merged defaults and single managers.</p>',
    '<p>Readable, reusable plans with fragments, naming rules and reviews in Git.</p>')}
{grow('Find every part of the window.', 'Predict the run order of any tree.', 'Design clean, reusable plans.')}
{deep('why order by type', '<p>Ordering by type makes plans predictable: a timer always waits before its sampler and an extractor always runs before the assertions, whatever order someone dragged them into. The price is that the tree does not read top to bottom like a script, which is why scope mistakes are the most common JMeter bug.</p>')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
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
