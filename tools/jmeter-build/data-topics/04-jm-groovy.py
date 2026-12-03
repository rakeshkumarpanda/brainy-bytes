# Data 2.1: Groovy and JSR223. Facts from the JMeter 5.6.3 component reference (JSR223 Sampler, PreProcessor,
# PostProcessor, Assertion: bindings log, Label, FileName, Parameters, args, ctx, vars, props, prev, sampler, OUT,
# SampleResult, AssertionResult, Cache compiled script, SampleResult.setIgnore since 5.4), the best practices page (JSR223
# with Groovy since JMeter 3.1, __groovy instead of __BeanShell), jmeter.properties (jsr223.compiled_scripts_cache_size=100)
# and lib/groovy-3.0.20.jar in the 5.6.3 download. Both plans ran for real.
from cvkit import Kit, ladder, note, deep, table, viz, eq, steps
from coreaikit import recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see, jplan, term, cfg, gotcha, show
import jmx as J

chapter('jm-groovy')
K = Kit()

K.code('cheapest', r'''
# What the JSR223 PostProcessor below does, written in Python: read the JSON answer and keep the cheapest product
import json
answer = '[{"id": 1, "name": "Blue Pen", "price": 20}, {"id": 6, "name": "Crayons", "price": 99}]'
products = json.loads(answer)                         # Groovy: new JsonSlurper().parseText(prev.getResponseDataAsString())
cheap = min(products, key=lambda p: p["price"])       # Groovy: list.min { it.price }
saved = {"cheapId": str(cheap["id"]), "cheapName": cheap["name"]}   # Groovy: vars.put("cheapId", ...)
print(saved)
''')

K.code('share', r'''
# vars against props: each thread has its own vars, all threads share one props
threads, loops = 3, 2
vars_of = [dict() for _ in range(threads)]
props = {}
for loop in range(loops):
    for t in range(threads):
        vars_of[t]["count"] = vars_of[t].get("count", 0) + 1
        props["count"] = props.get("count", 0) + 1
print("vars.count per thread:", [v["count"] for v in vars_of])
print("props.count shared   :", props["count"])
''')

PRE = '''def words = ["pen", "note", "bag"]
vars.put("word", words[ctx.getThreadNum() % words.size()])'''
POST = '''import groovy.json.JsonSlurper
def list = new JsonSlurper().parseText(prev.getResponseDataAsString())
if (list) {
    def cheap = list.min { it.price }
    vars.put("cheapId", cheap.id as String)
    vars.put("cheapName", cheap.name)
} else {
    vars.put("cheapId", "1")
    vars.put("cheapName", "none")
}'''
ASSERT = '''import groovy.json.JsonSlurper
def limit = args[0] as int
def p = new JsonSlurper().parseText(prev.getResponseDataAsString())
if (p.price >= limit) {
    AssertionResult.setFailure(true)
    AssertionResult.setFailureMessage(p.name + " costs " + p.price + ", not under " + limit)
}'''
COUNT = '''vars.put("count", ((vars.get("count") ?: "0") as int) + 1 + "")
synchronized (props) {
    props.put("count", ((props.get("count") ?: "0") as int) + 1 + "")
}
log.info("thread " + (ctx.getThreadNum() + 1) + " word=" + vars.get("word") + " cheapest=" + vars.get("cheapName")
         + " vars.count=" + vars.get("count") + " props.count=" + props.get("count") + " discount=" + props.get("discount"))'''
SETUP = '''props.put("discount", "10")
log.info("setUp saved discount=10 for every thread")
SampleResult.setIgnore()'''

GROOVY = J.plan('Groovy in every place', [
    J.defaults('localhost', 8080),
    J.group('setUp: shared values', 1, kind='SetupThreadGroup', kids=[J.jsr_sampler('Save shared discount', SETUP)]),
    J.group('Shoppers', 3, ramp=1, loops=2, kids=[
        J.http('Search ${word}', '/api/products?q=${word}', kids=[J.jsr_pre('Pick a word', PRE), J.jsr_post('Find cheapest', POST)]),
        J.http('Open ${cheapName}', '/api/products/${cheapId}', kids=[J.jsr_assert('Price under limit', ASSERT, params='100')]),
        J.http('Random product', '/api/products/${__groovy(new Random().nextInt(6) + 1)}'),
        J.jsr_sampler('Count', COUNT)])])

CACHE = J.plan('Inline variables against vars.get', [
    J.group('Warm up', 1, kind='SetupThreadGroup', kids=[J.jsr_sampler('Start the Groovy engine', 'return "ready"')]),
    J.group('One thread', 1, ramp=0, loops=300, kids=[
        J.counter('n'),
        J.jsr_sampler('Inline variable', 'def x = "${n}" as int\nreturn (x * 2) + ""'),
        J.jsr_sampler('vars.get', 'def x = vars.get("n") as int\nreturn (x * 2) + ""')])])

K.lesson('why', 'Why JMeter needs a little code', f'''
{talk('Most of a test plan is built by clicking. But sometimes you need logic: pick the cheapest product from a list, build a value the browser makes with JavaScript, fail a sample with your own rule, or save something once for every thread. For this JMeter has the JSR223 elements. JSR223 is the Java standard for running script languages inside Java. JMeter ships Groovy with it, version 3.0.20 in JMeter 5.6.3, and the JMeter team advises Groovy for every script since JMeter 3.1, because Groovy can be compiled once and cached, so it runs almost as fast as Java.')}
{table(['Element', 'When it runs', 'Typical job'], [
    ['JSR223 Sampler', 'As its own step, makes a sample', 'Setup logic, logging, a call no other sampler can make'],
    ['JSR223 PreProcessor', 'Just before its parent sampler', 'Build a value the next request needs'],
    ['JSR223 PostProcessor', 'Just after its parent sampler', 'Read the answer with real logic and save variables'],
    ['JSR223 Assertion', 'After the post-processors', 'Pass or fail the sample by your own rule'],
    ['JSR223 Timer and Listener', 'As a timer or listener', 'A computed pause, custom result handling'],
    ['__groovy function', 'Inside any field', 'A short expression, like a random id']])}
{note('Old guides use BeanShell. The JMeter best practices page says to move from BeanShell to JSR223 with Groovy and from the __BeanShell function to __groovy. BeanShell is interpreted every time and is much slower under load.', 'warn')}
''', kw=['JSR223', 'Groovy', 'BeanShell', 'script', 'compiled'])

K.lesson('objects', 'The ready made objects in every script', f'''
{talk('Before your script runs, JMeter puts some objects in it for free. vars holds the variables of this thread. props holds the JMeter properties, shared by every thread. log writes to jmeter dot log. ctx is the context, for example the thread number. prev is the previous sample result, so a post-processor can read the answer. sampler is the current sampler. Parameters and args hold what you typed in the Parameters box. In a sampler, SampleResult is the result you are making. In an assertion, AssertionResult lets you fail the sample with a message.')}
{table(['Name', 'What it is', 'Example'], [
    ['<code>vars</code>', 'Variables of this thread only', '<code>vars.get("token")</code>, <code>vars.put("id", "7")</code>'],
    ['<code>props</code>', 'Properties shared by all threads', '<code>props.get("env")</code>, <code>props.put("runId", "R1")</code>'],
    ['<code>log</code>', 'Writes to jmeter.log', '<code>log.info("cart " + vars.get("cartId"))</code>'],
    ['<code>ctx</code>', 'JMeterContext', '<code>ctx.getThreadNum()</code> starts at 0'],
    ['<code>prev</code>', 'The previous SampleResult', '<code>prev.getResponseDataAsString()</code>, <code>prev.getResponseCode()</code>, <code>prev.getTime()</code>'],
    ['<code>sampler</code>', 'The current sampler', '<code>sampler.getUrl()</code> in an HTTP pre-processor'],
    ['<code>Parameters</code>, <code>args</code>', 'Text of the Parameters box, and the same split on spaces', '<code>args[0]</code>'],
    ['<code>SampleResult</code>', 'The result a JSR223 Sampler makes', '<code>SampleResult.setSuccessful(false)</code>, <code>SampleResult.setIgnore()</code>'],
    ['<code>AssertionResult</code>', 'In a JSR223 Assertion', '<code>AssertionResult.setFailure(true)</code>'],
    ['<code>OUT</code>', 'System.out, the console', '<code>OUT.println("hi")</code>']])}
{viz('jmgroovy')}
{run('share')}
''', kw=['vars', 'props', 'log', 'ctx', 'prev', 'sampler', 'args', 'SampleResult', 'AssertionResult'])

K.lesson('real', 'A real run: Groovy in every place', f'''
{talk('Here is a real plan with Groovy everywhere. A setUp Thread Group saves a shared discount in props and calls setIgnore so its sample does not show in the results. Three shoppers run two loops. A PreProcessor picks a search word from the thread number. A PostProcessor reads the JSON list with JsonSlurper and keeps the cheapest product. An Assertion gets the limit 100 from the Parameters box and fails when the price is not under it. The School Bag costs 899, so it fails on purpose, with our own message. A __groovy function picks a random product id. The last sampler counts in vars and in props, and the log under the table shows the difference.')}
{jplan('groovy', 'Groovy in every place', GROOVY, notes=[
    ('Save shared discount', 'props.put in a setUp Thread Group. setIgnore keeps it out of the results.'),
    ('Pick a word', 'JSR223 PreProcessor: thread 1 gets pen, thread 2 note, thread 3 bag.'),
    ('Find cheapest', 'JSR223 PostProcessor with JsonSlurper and list.min.'),
    ('Price under limit', 'JSR223 Assertion. Parameters is 100, read as args[0]. School Bag fails on purpose.'),
    ('Random product', 'Path uses ${__groovy(new Random().nextInt(6) + 1)}.'),
    ('Count', 'vars.count grows per thread. props.count grows for everyone.')], expect_fail=True)}
{show('Find cheapest (JSR223 PostProcessor, Groovy)', POST, lang='groovy')}
{show('Price under limit (JSR223 Assertion, Groovy, Parameters: 100)', ASSERT, lang='groovy')}
{show('Count (JSR223 Sampler, Groovy)', COUNT, lang='groovy')}
{run('cheapest')}
''', kw=['JsonSlurper', 'setUp thread group', 'setIgnore', '__groovy', 'JSR223 Assertion', 'Parameters'])

K.lesson('cache', 'Fast scripts: cache and no ${} inside', f'''
{talk('Groovy is fast only when JMeter can compile a script once and reuse it. Keep Cache compiled script if available ticked, which is the default. Then never write dollar curly variable inside the script text. JMeter replaces it before Groovy sees the script, so every new value makes a brand new script to compile. The real run below repeats the same small sum 300 times. The first sampler puts the counter inside the script with dollar n. The second reads it with vars dot get. A setUp group starts the Groovy engine first so that start up time is not counted. Both averages round to 0 milliseconds, because the sum is tiny, so look at Max and Throughput: the inline one has a higher Max and a lower Throughput, because it compiles a new script for every new value. With a bigger script and 500 threads, that extra compiling becomes real CPU load on the load generator.')}
{jplan('cache', 'Inline ${n} against vars.get("n"), 300 loops', CACHE, notes=[
    ('Inline variable', 'Script text with ${n} inside. The text changes every loop, so Groovy compiles 300 different scripts.'),
    ('vars.get', 'One script text, compiled once and taken from the cache 299 times.')], show_log=False)}
{cfg('JSR223 element fields', [
    ('Language', 'groovy', 'Choose groovy (Groovy 3.0.20 in JMeter 5.6.3)'),
    ('Parameters', '100 pen', 'Read as Parameters (whole text) or args[0], args[1]'),
    ('Script file', 'empty, or scripts/cheap.groovy', 'A file is compiled and cached too. Relative paths start at the user.dir folder'),
    ('Cache compiled script if available', 'ticked', 'Advised. The cache key is the script hash'),
    ('Script', 'your Groovy code', 'Use vars.get, never ${...} inside')])}
{table(['Do', 'Do not'], [
    ['<code>vars.get("token")</code>', '<code>"${token}"</code> inside the script'],
    ['Pass values through Parameters and read <code>args[0]</code>', 'Build script text with functions'],
    ['Use JsonSlurper or the JSON Extractor', 'Parse JSON with your own string code'],
    ['Write props rarely, guard shared writes', 'Have every thread write props every loop'],
    ['<code>log.info</code> while debugging, then remove', 'Log every sample in a load run']])}
{note('The cache holds 100 compiled scripts by default (jsr223.compiled_scripts_cache_size=100 in jmeter.properties). If you use Groovy without the cache tick, the manual says to start JMeter with -Dgroovy.use.classvalue=true because of a known Groovy memory leak.', 'exam')}
''', kw=['Cache compiled script', 'inline variables', 'compile cost', 'jsr223.compiled_scripts_cache_size', 'groovy.use.classvalue'])

K.lesson('recipes', 'Handy Groovy recipes', f'''
{talk('Here are small scripts testers write again and again. Each one is a few lines. Put them in the right element: a PreProcessor when the value is needed by the request, a PostProcessor when it comes from the answer, an Assertion when it decides pass or fail.')}
{show('Today as text, in a PreProcessor', 'vars.put("today", new Date().format("yyyy-MM-dd"))', lang='groovy')}
{show('A random email for a sign up', 'vars.put("email", "user" + ctx.getThreadNum() + "_" + System.currentTimeMillis() + "@example.test")', lang='groovy')}
{show('Build a JSON body', 'import groovy.json.JsonOutput\nvars.put("body", JsonOutput.toJson([productId: 1, qty: 2]))', lang='groovy')}
{show('Fail a slow sample, in an Assertion', 'if (prev.getTime() > 500) {\n    AssertionResult.setFailure(true)\n    AssertionResult.setFailureMessage("took " + prev.getTime() + " ms")\n}', lang='groovy')}
{show('Stop this thread when login failed, in a PostProcessor', 'if (prev.getResponseCode() != "200") {\n    log.warn("login failed, stopping thread " + ctx.getThreadNum())\n    prev.setStopThread(true)\n}', lang='groovy')}
{show('Base64 for a Basic auth header', 'vars.put("basic", ("asha:secret").bytes.encodeBase64().toString())', lang='groovy')}
{deep('Groovy in five minutes for Java people', '<p>Groovy runs Java code, and adds short forms. <code>def</code> declares a variable without a type. Strings in double quotes can hold <code>$x</code>, but inside JMeter that clashes with JMeter variables, so join with plus. <code>list.min { it.price }</code> takes a small block of code, called a closure. <code>?:</code> gives a default when the left side is empty. <code>as int</code> converts text to a number.</p>')}
''', kw=['recipes', 'JsonOutput', 'Base64', 'setStopThread', 'closure', 'Elvis operator'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner logs a variable with log dot info. A student reads and writes vars and props and parses JSON with JsonSlurper. A professional keeps scripts small and cached, passes values through Parameters, and fails samples with clear messages. An expert keeps shared scripts in files under version control and checks their cost in a real run.')}
{ladder(
    '<p>log.info and vars.get in a JSR223 Sampler.</p>',
    '<p>PreProcessor, PostProcessor and Assertion with vars, props, prev and args.</p>',
    '<p>Cached Groovy only, no ${} inside scripts, own failure messages, props written rarely.</p>',
    '<p>Script files in git, measured script cost, Groovy only where a built in element cannot do the job.</p>')}
{grow('Log a variable.', 'Pick the cheapest product with JsonSlurper.', 'Fail samples by your own rule with a message.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>JSR223 with Groovy</b> is the advised way to script JMeter. BeanShell is the slow old way.',
    '<b>Objects</b>: vars (one thread), props (all threads), log, ctx, prev, sampler, args, SampleResult, AssertionResult.',
    '<b>Where</b>: PreProcessor before, PostProcessor after, Assertion to pass or fail, Sampler for its own step.',
    '<b>Speed</b>: keep the cache ticked and read values with vars.get, never ${} inside the script.',
    '<b>__groovy</b> runs a short expression inside any field.'],
    'Data 2.2: REST APIs and JSON.')}
{files('Two tasks: the cheapest product, and a vars or props counter.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which scripting the JMeter team advises since JMeter 3.1?', ['BeanShell', 'JSR223 elements with Groovy', 'JavaScript', 'No scripting at all'], 1, 'Groovy.', 'It compiles and caches.')
K.quiz('e', 'vars in a script holds', ['Properties of all threads', 'Variables of this thread only', 'System settings', 'The log'], 1, 'One thread.', 'props is shared.')
K.quiz('e', 'To read the answer of the sampler in a JSR223 PostProcessor use', ['sampler', 'prev.getResponseDataAsString()', 'props', 'OUT'], 1, 'prev.', 'The previous SampleResult.')
K.quiz('m', 'A setUp Thread Group saves a value every thread needs. Use', ['vars.put', 'props.put', 'log.info', 'OUT.println'], 1, 'Shared.', 'Read it with props.get or ${__P(name)}.')
K.quiz('m', 'In a JSR223 Assertion, how do you fail the sample?', ['return false', 'AssertionResult.setFailure(true) with setFailureMessage', 'throw nothing', 'log.error only'], 1, 'AssertionResult.', 'The message shows in the results.')
K.quiz('m', 'Parameters box holds 100 pen. args[1] is', ['100', 'pen', '100 pen', 'empty'], 1, 'Split on spaces.', 'args[0] is 100.')
K.quiz('m', 'What does SampleResult.setIgnore() do in a JSR223 Sampler?', ['Fails the sample', 'Keeps the sample out of listeners, assertions and post-processors', 'Stops the test', 'Nothing'], 1, 'Hidden sample.', 'Added in JMeter 5.4.')
K.quiz('h', 'Why avoid ${token} inside a cached Groovy script?', ['It is a syntax error always', 'JMeter replaces it first, so each new value makes a new script to compile and cache', 'Groovy cannot read text', 'It disables the log'], 1, 'Compile cost.', 'Use vars.get("token").')
K.quiz('h', 'Three threads, two loops, each adds 1 to props.count. Final value?', ['2', '6', '3', '1'], 1, 'Shared.', 'The real run logged props.count=6.')
K.quiz('h', 'ctx.getThreadNum() for the first thread returns', ['1', '0', '-1', 'The thread name'], 1, 'From 0.', 'The real run added 1 before logging.')
K.quiz('x', 'Interview: when do you reach for Groovy instead of a built in element?', ['Always', 'Only when built in extractors, assertions and functions cannot express the logic, and then in a cached JSR223 element', 'Never', 'For every request'], 1, 'Last resort, done well.', 'Built in elements are faster and simpler to read.')

K.calc('e', '3 threads, 2 loops. Final vars.count of one thread?', '2', 'Own loops only.', ['Each thread counts its own loops.', '2 loops.', eq('2')], check=2)
K.calc('e', 'Same plan. Final props.count?', '6', 'All threads.', ['3 &times; 2.', '= 6.', eq('6')], check=6)
K.calc('m', 'The groovy run: 3 threads, 2 loops, 4 samplers each loop, setUp ignored. Samples?', '24', 'Multiply.', ['4 &times; 3 &times; 2.', 'setIgnore adds none.', eq('24')], check=24)
K.calc('m', 'Two of the 24 failed (School Bag twice). Error percent, to two places?', '8.33', 'Failed over total.', ['2 / 24.', '= 0.0833.', eq('8.33%')], check=8.33)
K.calc('h', 'A script that is not cached costs 2 ms to compile. 500 samples per second use it. CPU ms per second on compiling?', '1000', 'Multiply.', ['500 &times; 2.', '= 1000 ms.', eq('one full CPU core only for compiling')], check=1000)
K.calc('h', 'Cache size 100. A script with ${n} sees 300 different values. How many compiles at least?', '300', 'One per distinct text.', ['Each value is new text.', 'Each new text compiles.', eq('300 compiles')], check=300)

K.assign('cheap', 'e', 'Pick the cheapest',
         '<p>Write <code>cheapest(json_text)</code>. The text is a JSON list of products with id, name and price. Return a dictionary with <code>cheapId</code> (id as text) and <code>cheapName</code>. For an empty list return <code>{"cheapId": "1", "cheapName": "none"}</code>, like the PostProcessor.</p>',
         '''
import json

def cheapest(json_text):
    # your code here
    pass
''', [('cheapest(\'[{"id": 3, "name": "Bag", "price": 899}, {"id": 1, "name": "Pen", "price": 20}]\')', {'cheapId': '1', 'cheapName': 'Pen'}), ('cheapest("[]")', {'cheapId': '1', 'cheapName': 'none'})],
         '''
import json

def cheapest(json_text):
    items = json.loads(json_text)
    if not items:
        return {"cheapId": "1", "cheapName": "none"}
    c = min(items, key=lambda p: p["price"])
    return {"cheapId": str(c["id"]), "cheapName": c["name"]}
''', 'Parse, then min by price.', '<p>JMeter variables are text, so the id becomes a string.</p>')
K.assign('count', 'm', 'vars or props',
         '<p>Write <code>counts(threads, loops)</code>. Return a pair: the list of each thread vars.count at the end, and the final props.count.</p>',
         '''
def counts(threads, loops):
    # your code here
    pass
''', [('counts(3, 2)', ([2, 2, 2], 6)), ('counts(1, 4)', ([4], 4))],
         '''
def counts(threads, loops):
    return [loops] * threads, threads * loops
''', 'Own loops against everyone.', '<p>The same numbers the real run logged.</p>')

K.must('JSR223 and Groovy', 'Advised since JMeter 3.1. Groovy 3.0.20 ships with 5.6.3. BeanShell is slower and old.')
K.must('Objects', 'vars (thread), props (all), log, ctx, prev, sampler, Parameters and args, SampleResult, AssertionResult, OUT.')
K.must('Placement', 'PreProcessor builds request values, PostProcessor reads answers, Assertion fails with a message, Sampler for its own step.')
K.must('Speed', 'Cache compiled script ticked, vars.get instead of ${} inside, cache size 100 by default.')
K.must('Sharing', 'props.put in setUp for values all threads need, guard shared writes, setIgnore for silent setup samples.')

T = K.topic(
    slug='jm-groovy', topic='jm-groovy', step=(2, 'Scripting and other protocols', 'jm-d2', 'Script with Groovy, test REST APIs with JSON and auth, and test a database with JDBC.', 'Data and scripting'),
    title='Groovy scripting with JSR223', short='Groovy', badge='2.1', minutes=45,
    lead='JSR223 Sampler, PreProcessor, PostProcessor and Assertion in Groovy, the objects vars, props, ctx, prev and args, caching and why ${} does not belong inside a script, with real runs.',
    desc='JMeter Groovy, JSR223 Sampler, JSR223 PreProcessor, JSR223 PostProcessor, JSR223 Assertion, vars, props, ctx, prev, args, SampleResult, AssertionResult, JsonSlurper, __groovy, BeanShell, Cache compiled script, setIgnore',
    summary='Add small, fast Groovy scripts where built in elements are not enough.',
    keywords=['Groovy', 'JSR223', 'vars', 'props', 'JsonSlurper'],
    recap='<p>Use Groovy in cached JSR223 elements, read values with vars.get, share with props only when needed, and keep scripts small.</p>',
    added='2026-12-03')
