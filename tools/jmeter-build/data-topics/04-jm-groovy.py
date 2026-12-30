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
<h3>The kitchen with the ready-made things</h3>
<p>In a well equipped kitchen there is a machine for nearly everything. One slices bread, one beats eggs, one makes coffee. You press buttons and need not know anything. But then somebody wants a birthday cake with a hedgehog on it. For this there is no button. For this you take a knife.</p>
<p>JMeter is the kitchen, and until now you have only pressed buttons. For nine out of ten tasks this is the best way. For the tenth there is a knife: small scripts of your own. The language is called Groovy.</p>
<h3>What one needs the knife for</h3>
<p>&ldquo;Take the cheapest product from the list.&rdquo; There is an extractor that fetches the first, and one that takes one at random. For the cheapest there is none.</p>
<p>&ldquo;The signature is the text, turned round, with the time behind it.&rdquo; A browser calculates this. You have to do it as well.</p>
<p>&ldquo;It is only an error if there are fewer than three results and the word was longer than two letters.&rdquo; No assertion can do this.</p>
<p>Each of these is done with three to six lines.</p>
{table(['Element', 'When it runs', 'Typical job'], [
    ['JSR223 Sampler', 'As its own step, makes a sample', 'Setup logic, logging, a call no other sampler can make'],
    ['JSR223 PreProcessor', 'Just before its parent sampler', 'Build a value the next request needs'],
    ['JSR223 PostProcessor', 'Just after its parent sampler', 'Read the answer with real logic and save variables'],
    ['JSR223 Assertion', 'After the post-processors', 'Pass or fail the sample by your own rule'],
    ['JSR223 Timer and Listener', 'As a timer or listener', 'A computed pause, custom result handling'],
    ['__groovy function', 'Inside any field', 'A short expression, like a random id']])}
<h3>Where one can put a script</h3>
<p>There are five places, and they correspond to the families that you know. As a request of its own (Sampler). Immediately before one (PreProcessor), immediately after one (PostProcessor). As an examiner (Assertion). As a pause (Timer). And for something very short there is the function __groovy, which fits into any field.</p>
<p>The question is always, &ldquo;When do I need it?&rdquo; If the value is needed in the request, then before it. If it comes out of the answer, then after it. If it is to decide between green and red, then as an assertion.</p>
{note('Old guides use BeanShell. The JMeter best practices page says to move from BeanShell to JSR223 with Groovy and from the __BeanShell function to __groovy. BeanShell is interpreted every time and is much slower under load.', 'warn')}
<h3>Why Groovy and not something else</h3>
<p>In the menu you will see several languages. BeanShell is an old one that you will often meet in instructions on the internet. It is slow, since it reads every script anew each time, line by line, like somebody who follows a recipe with their finger. Groovy translates the script once and then has it in its head. The makers of JMeter have recommended it since version 3.1. If you see BeanShell somewhere, you can usually copy the text into a JSR223 element with Groovy, and it runs.</p>
<h3>The same task in three ways</h3>
<p>It helps to see once where the border runs. The task: &ldquo;Open one of the products from the list.&rdquo;</p>
<p>The first way needs no script. A JSON Extractor with $[*].id and Match No. 0 takes one at random. One element, one line, everybody understands it.</p>
<p>The task changes: &ldquo;Open one that costs less than 100.&rdquo; No script yet. The path gets a condition, $[?(@.price < 100)].id, and the rest remains.</p>
<p>The task changes again: &ldquo;Open the cheapest one of those that are in stock, and if there are none, the cheapest of all.&rdquo; Now you would need two extractors, an If Controller and a good deal of patience. In Groovy it is four lines, and these four lines can be read. This is the moment for the knife.</p>
<p>So do not ask, &ldquo;Can I do it with a script?&rdquo; since you can nearly always. Ask, &ldquo;Would somebody else understand it faster with or without one?&rdquo;</p>
''', kw=['JSR223', 'Groovy', 'BeanShell', 'script', 'compiled'])

K.lesson('objects', 'The ready made objects in every script', f'''
<h3>What is already lying on the worktop</h3>
<p>If you come into a hired holiday kitchen, there is salt, a knife, a board. You need not bring these. In a script there are also a few things that are already there. You simply use their name.</p>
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
<h3>The four that you need every day</h3>
<p>vars is the pocket of this user. vars.get(&ldquo;token&rdquo;) takes something out, vars.put(&ldquo;id&rdquo;, &ldquo;7&rdquo;) puts something in. Everything in it is text. If you want to calculate with it, you first have to make a number out of it.</p>
<p>props is the notice board for everybody.</p>
<p>log is the diary. log.info(&ldquo;I am here&rdquo;) writes a line into jmeter.log. This is the best tool for finding mistakes. If you do not know whether your script runs at all, let it say something.</p>
<p>prev is the last slip. &ldquo;prev&rdquo; stands for previous. In a script after a request, prev.getResponseDataAsString() is the whole answer, prev.getTime() the duration, prev.getResponseCode() the number.</p>
{viz('jmgroovy')}
<h3>Pocket and board in the animation</h3>
<p>Three users, two rounds, and each one counts: &ldquo;count = count + 1&rdquo;. If the count is in the pocket, everybody has 2 at the end, since each only sees their own.</p>
<p>Now choose the board. Then user 1 writes 1, user 2 reads the 1 and writes 2, and so on up to 6.</p>
{run('share')}
<p>In the output the same thing: per user [2, 2, 2], on the board 6.</p>
<p>Look at the third suggestion as well, with only one user. There both are the same. This is the reason why so many mistakes of this kind are only noticed in the big test. Somebody tries it out with one user, it is right, and with 200 it is not.</p>
<h3>When two write on the board at the same time</h3>
<p>There is a trap that the animation does not show. User 1 reads 5. At the same instant user 2 reads 5. Both add 1, both write 6. Two people counted, and only one of them has arrived. With three users this hardly ever happens. With 300 it happens all the time.</p>
<p>This is why there is a word in the script of the next lesson: synchronized. It means, &ldquo;Only one at the board at a time, the others please wait.&rdquo; This costs time. So write on the board as seldom as possible.</p>
<h3>Text and number</h3>
<p>One thing surprises everybody in the first week. You write vars.get(&ldquo;stock&rdquo;) + 1, the stock is 5, and what comes out is 51. The reason is that everything in the pocket is text. The text &ldquo;5&rdquo; with a 1 attached is &ldquo;51&rdquo;.</p>
<p>So first make a number out of it: (vars.get(&ldquo;stock&rdquo;) as int) + 1 gives 6. And when you put it back, make text out of it again: vars.put(&ldquo;stock&rdquo;, &ldquo;&rdquo; + 6), or with .toString().</p>
<p>If the pocket is empty, then vars.get gives you nothing, which is called null, and a calculation with it breaks off with an error. This is what the odd characters ?: in the counting script are for. (vars.get(&ldquo;count&rdquo;) ?: &ldquo;0&rdquo;) reads, &ldquo;take count, and if there is nothing there, take 0&rdquo;. You will see this in nearly every script that counts something, since the first time there is never anything there.</p>
''', kw=['vars', 'props', 'log', 'ctx', 'prev', 'sampler', 'args', 'SampleResult', 'AssertionResult'])

K.lesson('real', 'A real run: Groovy in every place', f'''
<h3>A kitchen in full swing</h3>
<p>Here is a plan which has a script at every possible place. One person prepares something beforehand, three cook, two rounds each.</p>
{jplan('groovy', 'Groovy in every place', GROOVY, notes=[
    ('Save shared discount', 'props.put in a setUp Thread Group. setIgnore keeps it out of the results.'),
    ('Pick a word', 'JSR223 PreProcessor: thread 1 gets pen, thread 2 note, thread 3 bag.'),
    ('Find cheapest', 'JSR223 PostProcessor with JsonSlurper and list.min.'),
    ('Price under limit', 'JSR223 Assertion. Parameters is 100, read as args[0]. School Bag fails on purpose.'),
    ('Random product', 'Path uses ${__groovy(new Random().nextInt(6) + 1)}.'),
    ('Count', 'vars.count grows per thread. props.count grows for everyone.')], expect_fail=True)}
<h3>Going along</h3>
<p>Before anybody comes, the setUp group writes something on the board: discount = 10. It has a line in its script, SampleResult.setIgnore(). It means, &ldquo;Do not count me.&rdquo; This is why this step does not appear in the table. It is preparation and not a measurement.</p>
<p>Then three users. Before the search, a script chooses the word: number 1 gets pen, number 2 note, number 3 bag.</p>
<p>After the search a script reads the list and finds the cheapest.</p>
{show('Find cheapest (JSR223 PostProcessor, Groovy)', POST, lang='groovy')}
<p>Let us go through it line by line, since this is the most typical script there is. JsonSlurper reads JSON and turns it into a list. Then list.min {{ it.price }} means &ldquo;the smallest, measured by the price&rdquo;. &ldquo;it&rdquo; is the one that is just being looked at. And with vars.put number and name are put into the pocket.</p>
<p>Next the examiner.</p>
{show('Price under limit (JSR223 Assertion, Groovy, Parameters: 100)', ASSERT, lang='groovy')}
<p>In the field &ldquo;Parameters&rdquo; there is 100. In the script this is args[0]. If the price is not below it, then AssertionResult.setFailure(true), and in addition a sentence that a person understands. Look at what it says in the results: &ldquo;School Bag costs 899, not under 100&rdquo;. This is a much better message than &ldquo;Assertion failed&rdquo;. Get into the habit of writing such sentences. At two in the morning somebody will thank you.</p>
<p>It was red on purpose. 2 out of 24 samples, 8.33%.</p>
{show('Count (JSR223 Sampler, Groovy)', COUNT, lang='groovy')}
<p>The third script counts, in the pocket and on the board.</p>
<h3>What is in the log</h3>
<p>Read the six lines slowly. &ldquo;thread 1 vars.count=1 props.count=1&rdquo;. &ldquo;thread 2 vars.count=1 props.count=2&rdquo;. &ldquo;thread 1 vars.count=2 props.count=3&rdquo;. The first number begins anew with each user. The second goes on: 1, 2, 3, 4, 5, 6. And in each line there is discount=10, although nobody of the three wrote it. They read it on the board.</p>
{run('cheapest')}
<p>This is the search for the cheapest once more, outside JMeter. {{&rsquo;cheapId&rsquo;: &rsquo;1&rsquo;, &rsquo;cheapName&rsquo;: &rsquo;Blue Pen&rsquo;}}. If you are building something difficult, try it out in a small program first, with an answer that you have copied out of View Results Tree. When it works there, take it over.</p>
<h3>Building such a script in small steps</h3>
<p>Nobody writes the search for the cheapest in one go. Do it in four runs, each time with one user and one round.</p>
<p>First run: only one line, log.info(prev.getResponseDataAsString()). Now you see in the log what the answer looks like at all. Perhaps it is a list. Perhaps it is a drawer called &ldquo;items&rdquo;, and the list is inside.</p>
<p>Second run: read it in with JsonSlurper and write down how many there are. log.info(&ldquo;count &rdquo; + list.size()). It says 6. Good, so it was understood correctly.</p>
<p>Third run: the cheapest. log.info(&ldquo;cheapest &rdquo; + list.min {{ it.price }}). Now you see the whole entry with all its fields.</p>
<p>Fourth run: put the number and the name into the pocket, and use ${{cheapId}} in the next request.</p>
<p>After this take out the lines with log.info, apart from perhaps one. Each of the four runs takes ten seconds. If you write all eight lines at once and it does not work, you need half an hour, since you do not know in which of them the trouble is.</p>
''', kw=['JsonSlurper', 'setUp thread group', 'setIgnore', '__groovy', 'JSR223 Assertion', 'Parameters'])

K.lesson('cache', 'Fast scripts: cache and no ${} inside', f'''
<h3>The recipe in a foreign language</h3>
<p>A cook gets a recipe in Hungarian. He does not understand Hungarian, so he has it translated. This takes ten minutes. If he cooks the dish 300 times, he translates it once, hangs up the translation, and looks at it each time.</p>
<p>But now imagine that somebody has written the date into the text of the recipe. &ldquo;Today, on 4 March, take three eggs.&rdquo; On the next day it says 5 March. For the cook it is a new sheet, and he has it translated again. 300 days, 300 translations, for the same three eggs.</p>
<p>This is precisely what happens if you write ${{n}} into the text of a script. JMeter puts the value in before Groovy sees the script. So for Groovy there is a different text every time. And each time it is translated anew.</p>
{jplan('cache', 'Inline ${n} against vars.get("n"), 300 loops', CACHE, notes=[
    ('Inline variable', 'Script text with ${n} inside. The text changes every loop, so Groovy compiles 300 different scripts.'),
    ('vars.get', 'One script text, compiled once and taken from the cache 299 times.')], show_log=False)}
<h3>Reading the comparison</h3>
<p>Two scripts do the same thing, 300 times each. One with ${{n}} in the text, one with vars.get(&ldquo;n&rdquo;).</p>
<p>The average is 0 in both. This sounds as though it did not matter. But look further to the right. The slowest took 86 ms and 22. And the throughput was 1,224 per second against 1,898. So the second one is about one and a half times as quick, although the sum in it is tiny.</p>
<p>With 500 users and a longer script this is the difference between a computer that measures calmly and one that is only busy translating. And besides, each translation needs space. 300 of them are lying around in the memory.</p>
<p>The first line with 326 ms is the waking up of the language. This is why there is a setUp group here: it takes the blow, so that the comparison is fair. This is a trick that you can use as well.</p>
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
<h3>The two rules</h3>
<p>Tick &ldquo;Cache compiled script if available&rdquo;. It is ticked by default, leave it.</p>
<p>And no ${{...}} in the script. If you need a value from outside, then either vars.get(&ldquo;n&rdquo;) or by way of the field &ldquo;Parameters&rdquo;. There you may write ${{n}}, since the parameters are not part of the text that is translated. In the script it is then called args[0].</p>
{note('The cache holds 100 compiled scripts by default (jsr223.compiled_scripts_cache_size=100 in jmeter.properties). If you use Groovy without the cache tick, the manual says to start JMeter with -Dgroovy.use.classvalue=true because of a known Groovy memory leak.', 'exam')}
''', kw=['Cache compiled script', 'inline variables', 'compile cost', 'jsr223.compiled_scripts_cache_size', 'groovy.use.classvalue'])

K.lesson('recipes', 'Handy Groovy recipes', f'''
<h3>Six cards for the recipe box</h3>
<p>You will need the same small scripts again and again. Copy them and keep them.</p>
{show('Today as text, in a PreProcessor', 'vars.put("today", new Date().format("yyyy-MM-dd"))', lang='groovy')}
<p>Today&rsquo;s date as text. Belongs in a PreProcessor.</p>
{show('A random email for a sign up', 'vars.put("email", "user" + ctx.getThreadNum() + "_" + System.currentTimeMillis() + "@example.test")', lang='groovy')}
<p>An address that nobody has yet. It is put together from the number of the user and the milliseconds. Two users cannot have the same number, and one user cannot be there twice in the same millisecond. The ending example.test is chosen on purpose. It is reserved for tests, and no real person can ever get mail by mistake. Please never use real endings.</p>
{show('Build a JSON body', 'import groovy.json.JsonOutput\nvars.put("body", JsonOutput.toJson([productId: 1, qty: 2]))', lang='groovy')}
<p>A piece of JSON, built properly. You could also stick text together with quotation marks. But if there is a quotation mark in a name, it breaks. JsonOutput takes care of this.</p>
{show('Fail a slow sample, in an Assertion', 'if (prev.getTime() > 500) {\n    AssertionResult.setFailure(true)\n    AssertionResult.setFailureMessage("took " + prev.getTime() + " ms")\n}', lang='groovy')}
<p>An examiner for time, with a sentence of its own.</p>
{show('Stop this thread when login failed, in a PostProcessor', 'if (prev.getResponseCode() != "200") {\n    log.warn("login failed, stopping thread " + ctx.getThreadNum())\n    prev.setStopThread(true)\n}', lang='groovy')}
<p>&ldquo;If the sign-in did not work, this user may go home.&rdquo; setStopThread(true) ends only this one user, not the test. With this one avoids 200 errors that all have the same cause.</p>
{show('Base64 for a Basic auth header', 'vars.put("basic", ("asha:secret").bytes.encodeBase64().toString())', lang='groovy')}
<p>User name and password, packed for a certain kind of sign-in. You will see in the next chapter what it is needed for. By the way, this is not encryption. Anybody can unpack it again.</p>
{deep('Groovy in five minutes for Java people', '<p>Groovy runs Java code, and adds short forms. <code>def</code> declares a variable without a type. Strings in double quotes can hold <code>$x</code>, but inside JMeter that clashes with JMeter variables, so join with plus. <code>list.min { it.price }</code> takes a small block of code, called a closure. <code>?:</code> gives a default when the left side is empty. <code>as int</code> converts text to a number.</p>')}
<h3>Three pieces of advice for beginners</h3>
<p>Begin with a log.info at the top and one at the bottom. If the first comes and the second does not, you know in between where it stopped.</p>
<p>If something goes wrong, look in jmeter.log. There it says which line. In the window you often only see a red shield.</p>
<p>And copy scripts from the internet only if you can say what each line does. A script in JMeter can do everything that you can do on this computer: delete files, read passwords. Treat it like a program from a stranger.</p>
''', kw=['recipes', 'JsonOutput', 'Base64', 'setStopThread', 'closure', 'Elvis operator'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>log.info and vars.get in a JSR223 Sampler.</p>',
    '<p>PreProcessor, PostProcessor and Assertion with vars, props, prev and args.</p>',
    '<p>Cached Groovy only, no ${} inside scripts, own failure messages, props written rarely.</p>',
    '<p>Script files in git, measured script cost, Groovy only where a built in element cannot do the job.</p>')}
{grow('Log a variable.', 'Pick the cheapest product with JsonSlurper.', 'Fail samples by your own rule with a message.')}
<h3>A second example: the interpreter&rsquo;s slips at the hospital</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Dr Okonjo runs an outpatient department. Many patients speak a different language, and there is a machine at the entrance that can do a lot: it prints numbers, shows the way, asks for the insurance card. All with buttons.</p>
<p>But some rules have no button. &ldquo;Whoever has been waiting for more than two hours and has a child with them goes first.&rdquo; So a nurse, Kemi, stands next to the machine. She is the script. She has a small instruction sheet.</p>
<p>There are three moments at which she can act. Before somebody goes to the machine: she tells them which button. After it: she looks at the slip and writes something on it. And at the door: she says, &ldquo;You may go in,&rdquo; or, &ldquo;Not yet, and here is the reason.&rdquo; These are PreProcessor, PostProcessor and Assertion.</p>
<p>In the first week she only says &ldquo;no&rdquo; at the door, and people get angry. Dr Okonjo asks her to say a sentence each time. &ldquo;Not yet, since the X-ray is still missing. It will take about ten minutes.&rdquo; After that hardly anybody is angry. This is setFailureMessage.</p>
<p>Each patient carries their own slip, on which she notes things. On the wall there is a board on which it says how many people came today. Every nurse who sends somebody in crosses out the number and writes a new one. On a busy Monday two of them do it at the same time. Both read 41, both write 42. In the evening 60 people were there and the board says 57. From then on there is one single pen, on a string. Whoever does not have it waits. This is synchronized. They also agree to write on it only once an hour, since the queue for the pen was becoming longer than the one for the doctor.</p>
<p>And then there are the instructions in Portuguese. They come from the head office by e-mail every morning, and the first thing somebody does is have them translated. It takes 20 minutes. After three weeks Kemi puts two of them next to each other. They are the same, word for word, except for the top line: &ldquo;Good morning, today is the 14th.&rdquo; She writes to the head office: &ldquo;Please leave out the date, we have a calendar.&rdquo; From then on the translation hangs on the wall and is valid until something really changes.</p>
<p>A trainee suggests that Kemi could do everything, then one would not need the machine at all. Dr Okonjo watches this for half a day. The queue goes out into the street. What the machine does in two seconds takes Kemi 40. The rule on the staff room door now says, &ldquo;First ask whether there is a button for it.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;Whoever can write scripts is a real professional, so I will do as much as possible in Groovy.&rdquo; It is the other way round. The professional takes the ready-made element wherever there is one, since it has been tested, it is quick, and everybody can read it. A JSON Extractor with one line is better than eight lines of Groovy which do the same. If more than a quarter of your plan consists of scripts, ask yourself whether JMeter is still the right tool, or whether you should take one in which one writes from the beginning.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take the script that finds the cheapest product and change it so that it finds the most expensive one. Then one that counts how many cost less than 100, and writes the number into the log. For both, first write in your own words what each line is to do, and only then the code.</p>
<p>After that run the animation with 4 users and 3 rounds, first with vars and then with props. Say beforehand what will come out at the end. And think about which of the two you would take for: a basket number, the number of the test run, the name of the user, the address of the server.</p>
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
