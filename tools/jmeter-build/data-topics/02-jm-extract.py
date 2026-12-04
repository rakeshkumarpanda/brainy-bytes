# Data 1.2: extractors (post-processors). Facts from the JMeter 5.6.3 component reference (Regular Expression
# Extractor: field to check, template $1$, Match No. 0 random, -1 all with _matchNr, default value; Boundary Extractor;
# CSS Selector Extractor with attribute and JSoup or Jodd; XPath2 Extractor; JSON Extractor with JSON path, match
# numbers and defaults; JSON JMESPath Extractor; Debug Sampler and Debug PostProcessor; ForEach Controller over
# var_1, var_2) and the regular expressions page. The plan ran for real and its variables were logged.
from cvkit import Kit, ladder, note, deep, table, viz, eq, steps
from coreaikit import recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see, jplan, term, cfg, gotcha, show
import jmx as J

chapter('jm-extract')
K = Kit()

K.code('regex', r'''
# A Regular Expression Extractor in Python: the group in brackets is what JMeter keeps with template $1$
import re
page = '<form><input type="hidden" name="csrf" value="9f3a61c0e2b4d785"><input name="username"></form>'
m = re.search(r'name="csrf" value="([0-9a-f]+)"', page)
print("csrf =", m.group(1) if m else "NOT_FOUND")
''')

K.code('jsonpath', r'''
# JSON Extractor ideas in Python: $[*].id with Match No. -1, $[0].name, and a filter on price
import json
products = json.loads('[{"id": 1, "name": "Blue Pen", "price": 20}, {"id": 2, "name": "Notebook", "price": 55}, {"id": 3, "name": "School Bag", "price": 899}]')
ids = [p["id"] for p in products]                       # $[*].id
for i, v in enumerate(ids, 1):
    print(f"id_{i} = {v}")
print("id_matchNr =", len(ids))
print("first =", products[0]["name"])                   # $[0].name
print("cheap =", [p["name"] for p in products if p["price"] < 100])   # $[?(@.price < 100)].name
''')

SHOW = '''log.info("csrf by regex    = " + vars.get("csrf_re"))
log.info("csrf by CSS      = " + vars.get("csrf_css"))
log.info("csrf by boundary = " + vars.get("csrf_b"))
log.info("server header    = " + vars.get("server"))
log.info("ids found        = " + vars.get("id_matchNr") + ", first name = " + vars.get("first_name"))
log.info("cheap products   = " + vars.get("cheap_1") + ", " + vars.get("cheap_2"))
log.info("missing          = " + vars.get("missing"))'''

EXTRACT = J.plan('Extract values', [
    J.defaults('localhost', 8080),
    J.group('Extractor demo', 1, loops=1, kids=[
        J.http('Login page', '/login', kids=[
            J.regex_extract('csrf_re', 'name="csrf" value="([0-9a-f]+)"', name='Regex csrf'),
            J.css_extract('csrf_css', 'input[name=csrf]', attribute='value', name='CSS csrf'),
            J.boundary_extract('csrf_b', 'name="csrf" value="', '"', name='Boundary csrf'),
            J.regex_extract('server', 'Server: (\\S+)', name='Regex on headers: Server', field='true'),
            J.regex_extract('missing', 'id="nothing-here" value="(\\w+)"', name='Regex that finds nothing')]),
        J.http('Product list', '/api/products', kids=[
            J.json_extract('id', '$[*].id', match=-1, name='JSON all ids'),
            J.json_extract('first_name', '$[0].name', name='JSON first name'),
            J.json_extract('cheap', '$[?(@.price < 100)].name', match=-1, name='JSON cheap names')]),
        J.foreach('ForEach id', 'id', 'pid', [J.http('Product ${pid}', '/api/products/${pid}', kids=[J.assert_text('"id": ${pid}')])]),
        J.jsr_sampler('Show variables', SHOW)])])

K.lesson('why', 'Why catch values from responses', f'''
{talk('Many answers contain something you need in the next request. A login page has a hidden security token. A login API returns a token for every later call. A product list returns ids you want to open. A new order returns its order number. An extractor reads the response of its sampler, finds the value with an expression, and saves it in a variable for later samplers of the same thread. Extractors are post-processors: they run right after their sampler, before the assertions. Try it in the animation with a regular expression, a boundary pair or a JSON path.')}
{viz('jmextract')}
{table(['Extractor', 'Best for', 'Expression example'], [
    ['Regular Expression Extractor', 'Any text: HTML, headers, anything', '<code>name="csrf" value="([0-9a-f]+)"</code>'],
    ['Boundary Extractor', 'Text between a left and right string, no regex', 'Left <code>value="</code> Right <code>"</code>'],
    ['CSS Selector Extractor', 'HTML elements and attributes', '<code>input[name=csrf]</code>, attribute value'],
    ['XPath2 Extractor', 'XML and well formed HTML', '<code>//input[@name="csrf"]/@value</code>'],
    ['JSON Extractor', 'JSON with JSON path', '<code>$.token</code>, <code>$[*].id</code>'],
    ['JSON JMESPath Extractor', 'JSON with JMESPath', '<code>[0].name</code>']])}
''', kw=['extractor', 'post-processor', 'variable', 'dynamic value', 'token'])

K.lesson('regex', 'Regular Expression Extractor, field by field', f'''
{talk('The regular expression extractor is the oldest and most flexible. You write a pattern with round brackets around the part you want. The template dollar one dollar means keep group one. Match No. 1 takes the first match, 0 takes a random one, and minus 1 takes all of them, saved as name underscore 1, name underscore 2 and so on, plus name underscore matchNr with the count. Field to check lets you search the body, the headers, the URL or the response code. Always give a default value, like NOT FOUND, so a failed extraction is easy to spot.')}
{cfg('Regular Expression Extractor fields', [
    ('Field to check', 'Body', 'Or Body (unescaped), Body as a Document, Response Headers, Request Headers, URL, Response Code, Response Message'),
    ('Name of created variable', 'csrf', 'Read it later as ${csrf}'),
    ('Regular Expression', 'name="csrf" value="([0-9a-f]+)"', 'Brackets mark the group to keep'),
    ('Template', '$1$', 'Group 1. $0$ is the whole match, $1$-$2$ joins two groups'),
    ('Match No.', '1', '0 random, -1 all with csrf_1, csrf_2 and csrf_matchNr'),
    ('Default Value', 'NOT_FOUND', 'Used when nothing matches'),
    ('Use empty default value', 'unticked', 'Ticked: the default is an empty string')])}
{run('regex')}
{table(['Regex piece', 'Means'], [
    ['<code>(...)</code>', 'A group to keep'],
    ['<code>.+?</code>', 'Any text, as little as possible (lazy)'],
    ['<code>[0-9a-f]+</code>', 'One or more hex characters'],
    ['<code>\\S+</code>', 'One or more characters that are not spaces'],
    ['<code>\\d+</code>', 'One or more digits']])}
{gotcha('Greedy .+ runs to the last possible match on the page and can swallow half of it. Use the lazy .+? or a character class like [^"]+ instead.')}
''', kw=['Regular Expression Extractor', 'template $1$', 'Match No.', 'matchNr', 'default value', 'field to check', 'lazy regex'])

K.lesson('json', 'JSON, CSS and Boundary extractors', f'''
{talk('For APIs, the JSON Extractor is clearer than a regex. Dollar dot token reads the field token. Dollar bracket star bracket dot id reads the id of every item in a list. A filter like question mark at price less than 100 keeps only matching items. The CSS Selector Extractor reads HTML the way a web page styles it: input with name csrf, then the attribute value. The Boundary Extractor is the simplest of all: give the text on the left and the text on the right, and it keeps what is between, with no regular expression to get wrong, and it is usually the fastest.')}
{cfg('JSON Extractor fields', [
    ('Names of created variables', 'token', 'Several names separated by semicolons'),
    ('JSON Path expressions', '$.token', 'One per name, separated by semicolons'),
    ('Match No.', '1', '0 random, -1 all, as for regex'),
    ('Compute concatenation var', 'unticked', 'Ticked: also saves all matches joined by commas as name_ALL'),
    ('Default Values', 'NOT_FOUND', 'One per name')])}
{run('jsonpath')}
{table(['JSON path', 'Reads'], [
    ['<code>$.token</code>', 'The field token at the top'],
    ['<code>$.user.name</code>', 'A nested field'],
    ['<code>$[0].name</code>', 'name of the first item'],
    ['<code>$[*].id</code>', 'id of every item'],
    ['<code>$[?(@.price &lt; 100)].name</code>', 'names of items cheaper than 100'],
    ['<code>$..id</code>', 'every id at any depth']])}
''', kw=['JSON Extractor', 'JSON path', 'CSS Selector Extractor', 'Boundary Extractor', 'filter expression', 'concatenation'])

K.lesson('real', 'A real run: six extractors and a ForEach', f'''
{talk('Here is a real run. The login page goes through three extractors that all catch the same csrf token in three different ways, one regex that reads the Server response header, and one regex that finds nothing on purpose. The product list goes through JSON extractors: all ids with Match No. minus 1, the first name, and the names of cheap products. A ForEach Controller then opens every product by id. Last, a JSR223 Sampler writes the variables to the log, which is printed under the table. Look how all three csrf values are equal, and how the missing one became NOT FOUND.')}
{jplan('extract', 'Extractors on HTML, headers and JSON', EXTRACT, notes=[
    ('Login page', 'Regex, CSS and Boundary extractors catch csrf. One regex reads the Server header. One finds nothing.'),
    ('Product list', 'JSON Extractors: $[*].id with Match No. -1, $[0].name, and a filter on price.'),
    ('ForEach id', 'Input prefix id, output variable pid. Runs once for each id_1 to id_6.'),
    ('Show variables', 'A JSR223 Sampler logs every variable so you can see the values.')])}
{show('Show variables (JSR223 Sampler, Groovy)', SHOW, lang='groovy')}
''', kw=['real run', 'ForEach Controller', 'JSR223 log variables', 'csrf', 'NOT_FOUND'])

K.lesson('debug', 'See your variables while you build', f'''
{talk('When an extractor does not work, look before you guess. In View Results Tree, choose the RegExp Tester, CSS Selector Tester, JSON Path Tester or Boundary Extractor Tester from the drop down, paste your expression and press Test: it runs against the real response. To see every variable of a thread, add a Debug Sampler or a Debug PostProcessor and look at its response data in View Results Tree. Remove them before the load test.')}
{steps('Debug an extractor', [
    'Run the plan with one thread and View Results Tree on.',
    'Click the sampler whose response you want. In the drop down at the top left choose <b>JSON Path Tester</b> (or RegExp Tester, CSS Selector Tester, Boundary Extractor Tester).',
    'Type the expression and click <b>Test</b>. The result box shows what matches.',
    'Add <b>Sampler, Debug Sampler</b> after the extractor. Its Response data lists every variable of the thread.',
    'When it works, disable the Debug Sampler and View Results Tree.'])}
{note('An extractor only sees the sampler it is attached to, plus sub samples if Apply to says so. A JSON Extractor placed at the thread group level runs after every sampler, and it overwrites the variable with the default value whenever the path is missing. Put extractors as children of the one sampler they read.', 'warn')}
''', kw=['RegExp Tester', 'JSON Path Tester', 'Debug Sampler', 'Debug PostProcessor', 'extractor scope', 'overwrite default'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner extracts a token with a regex. A student picks the right extractor for HTML, JSON or plain text and sets defaults. A professional checks every extraction with an assertion and keeps extractors under the right sampler. An expert prefers the cheap extractors, Boundary and JSON, on large responses and tests every expression with the testers first.')}
{ladder(
    '<p>One Regular Expression Extractor with $1$.</p>',
    '<p>JSON, CSS and Boundary extractors, Match No. -1 with ForEach, defaults.</p>',
    '<p>Extractors scoped to their sampler, assertions that the value was found, testers in View Results Tree.</p>',
    '<p>Cheap extractors at scale, shared patterns kept in modules, no Debug elements in load runs.</p>')}
{grow('Extract the csrf token three ways.', 'Loop over all ids with ForEach.', 'Assert that no extracted value equals NOT_FOUND.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Extractors</b> are post-processors that save values from a response into variables.',
    '<b>Regex</b>: brackets, template $1$, Match No. 1, 0 random, -1 all with _matchNr, a default.',
    '<b>JSON Extractor</b>: $.token, $[*].id, filters. <b>CSS</b>: selector plus attribute. <b>Boundary</b>: left and right text.',
    '<b>ForEach Controller</b> loops over name_1, name_2 from Match No. -1.',
    '<b>Debug</b> with the testers in View Results Tree and the Debug Sampler.'],
    'Data 1.3: correlation.')}
{files('Two tasks: a regex extractor and a Match No. -1 extractor.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Extractors are which kind of element?', ['Timers', 'Post-processors', 'Listeners', 'Config elements'], 1, 'After the sampler.', 'They run before assertions.')
K.quiz('e', 'Template $1$ in a Regular Expression Extractor keeps', ['The whole page', 'Group 1, the part in the first brackets', 'The first line', 'Nothing'], 1, 'Group 1.', '$0$ is the whole match.')
K.quiz('e', 'Best extractor for an API answer {"token": "abc"}', ['CSS Selector', 'JSON Extractor with $.token', 'XPath2', 'Boundary on HTML'], 1, 'JSON.', 'Clear and safe.')
K.quiz('m', 'Match No. -1 creates', ['One random value', 'var_1, var_2 and var_matchNr', 'Nothing', 'An error'], 1, 'All matches.', 'Use with ForEach.')
K.quiz('m', 'Nothing matches. The variable gets', ['Empty always', 'The default value, like NOT_FOUND', 'The last value', 'null'], 1, 'Default.', 'Tick Use empty default value for an empty string.')
K.quiz('m', 'Which extractor needs no regular expression?', ['Regular Expression Extractor', 'Boundary Extractor', 'XPath2', 'JSR223'], 1, 'Left and right.', 'Simple and fast.')
K.quiz('m', 'To read a response header like Server, set Field to check to', ['Body', 'Response Headers', 'URL', 'Response Code'], 1, 'Headers.', 'The real run read BrainyShop/1.0 this way.')
K.quiz('h', 'A JSON Extractor under the thread group, not under one sampler. Problem?', ['None', 'It runs after every sampler and overwrites the variable with the default when the path is missing', 'It never runs', 'It doubles threads'], 1, 'Scope.', 'Attach it to its sampler.')
K.quiz('h', 'Greedy .+ in value="(.+)" on a big page may', ['Match nothing', 'Run to the last quote on the page and catch far too much', 'Be faster', 'Fail the sample'], 1, 'Greedy.', 'Use .+? or [^"]+.')
K.quiz('h', 'Fastest way to check a JSON path against the real response?', ['Run 100 threads', 'JSON Path Tester in View Results Tree', 'Read the jmx', 'Ask the developers'], 1, 'Testers.', 'Also RegExp and CSS Selector testers.')
K.quiz('x', 'Interview: how do you open every product returned by a list API?', ['Hard code the ids', 'JSON Extractor $[*].id with Match No. -1, then a ForEach Controller over id_1..id_n with a sampler using ${pid}', 'Use a Random Controller', 'CSV file'], 1, 'Extract all, then ForEach.', 'id_matchNr gives the count.')

K.calc('e', 'Match No. -1 finds 6 ids. How many variables are created including matchNr?', '7', 'Six plus one.', ['id_1 to id_6.', '+ id_matchNr.', eq('7 variables')], check=7)
K.calc('e', 'ForEach over 6 ids, 1 sampler inside. Samples?', '6', 'One per value.', ['6 values.', '&times; 1.', eq('6 samples')], check=6)
K.calc('m', '50 threads, 4 loops, a ForEach over 6 ids each loop. Product samples?', '1200', 'Multiply.', ['50 &times; 4 = 200 iterations.', '&times; 6.', eq('1,200')], check=1200)
K.calc('m', 'Products with price under 100 among 20, 55, 899, 249, 150, 99. Count?', '3', 'Filter.', ['20, 55 and 99 are under 100.', '899, 249, 150 are not.', eq('3')], check=3)
K.calc('h', 'An extractor costs 0.5 ms on a 200 KB page. 1,000 samples per second use it. CPU ms per second?', '500', 'Multiply.', ['1,000 &times; 0.5.', '= 500 ms.', eq('half a CPU core')], check=500)
K.calc('h', 'Same with a Boundary Extractor at 0.1 ms. CPU ms saved per second?', '400', 'Difference.', ['500 - 100.', '= 400.', eq('400 ms per second saved')], check=400)

K.assign('rx', 'e', 'A regex extractor',
         '<p>Write <code>extract(body, pattern, default)</code>. Use <code>re.search</code>, return group 1 of the first match, or the default when nothing matches.</p>',
         '''
import re

def extract(body, pattern, default):
    # your code here
    pass
''', [('extract(\'<input name="csrf" value="ab12">\', r\'value="(\\w+)"\', "NOT_FOUND")', 'ab12'), ('extract("nothing", r"id=(\\d+)", "NOT_FOUND")', 'NOT_FOUND')],
         '''
import re

def extract(body, pattern, default):
    m = re.search(pattern, body)
    return m.group(1) if m else default
''', 'One search, one group.', '<p>Exactly what template $1$ with Match No. 1 does.</p>')
K.assign('all', 'm', 'Match No. -1',
         '<p>Write <code>extract_all(name, values)</code>. values is the list of matches. Return a dictionary with name_1, name_2 and so on, plus name_matchNr as a string count. Values are kept as strings.</p>',
         '''
def extract_all(name, values):
    # your code here
    pass
''', [('extract_all("id", [1, 2])', {'id_1': '1', 'id_2': '2', 'id_matchNr': '2'}), ('extract_all("x", [])', {'x_matchNr': '0'})],
         '''
def extract_all(name, values):
    out = {f"{name}_{i}": str(v) for i, v in enumerate(values, 1)}
    out[f"{name}_matchNr"] = str(len(values))
    return out
''', 'Number from 1, then add the count.', '<p>JMeter variables are always text.</p>')

K.must('Extractors', 'Post-processors that save values into variables. Run after their sampler, before assertions.')
K.must('Regex', 'Brackets for the group, template $1$, Match No. 1 first, 0 random, -1 all (name_n, name_matchNr), default NOT_FOUND, field to check.')
K.must('Others', 'JSON Extractor ($.token, $[*].id, filters), CSS Selector (selector + attribute), Boundary (left, right), XPath2, JMESPath.')
K.must('ForEach', 'ForEach Controller with input prefix and output variable loops over name_1..name_n.')
K.must('Debug', 'Testers in View Results Tree, Debug Sampler or Debug PostProcessor. Scope extractors to their own sampler.')

T = K.topic(
    slug='jm-extract', topic='jm-extract', step=(1, 'Test data and extraction', 'jm-d1', 'Feed each user its own data, catch values from responses and handle dynamic tokens.', 'Data and scripting'),
    title='Extractors: catch values from responses', short='Extractors', badge='1.2', minutes=40,
    lead='Regular Expression, Boundary, CSS Selector, XPath2 and JSON extractors, Match No. and defaults, ForEach over many matches, and how to debug an extraction, with a real run.',
    desc='JMeter extractors, post-processor, Regular Expression Extractor, template, Match No., matchNr, default value, Boundary Extractor, CSS Selector Extractor, XPath2 Extractor, JSON Extractor, JSON path, JMESPath, ForEach Controller, RegExp Tester, JSON Path Tester, Debug Sampler',
    summary='Save values from responses into variables with the right extractor.',
    keywords=['Regular Expression Extractor', 'JSON Extractor', 'Boundary Extractor', 'Match No.', 'ForEach'],
    recap='<p>Pick the extractor that fits the response, keep it under its sampler, give it a default, and test the expression with the testers before running load.</p>',
    added='2026-12-03')
