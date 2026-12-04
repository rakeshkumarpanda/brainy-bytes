# Build 2.3: assertions. Facts from the JMeter 5.6.3 component reference (Response Assertion fields to test, pattern
# matching rules Contains, Matches, Equals, Substring, Not, Or, Ignore Status, custom failure message, Apply to main
# sample and sub-samples, Duration Assertion, Size Assertion, JSON Assertion, JSON JMESPath Assertion, XPath2
# Assertion, HTML Assertion, JSR223 Assertion with the AssertionResult object) and the user manual execution order
# (assertions run after post-processors). The checks plan ran for real, with the failures it was built to show.
from cvkit import Kit, ladder, note, deep, table, viz, eq, steps
from coreaikit import recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see, jplan, term, cfg, gotcha, shot, show
import jmx as J

chapter('jm-assert')
K = Kit()

K.code('rules', r'''
# The pattern matching rules of the Response Assertion, written with Python
import re
body = '{"name": "Blue Pen", "price": 20}'
print("Substring 'Blue Pen'        :", "Blue Pen" in body)
print("Contains  'Blue P.n' (regex):", re.search("Blue P.n", body) is not None)
print("Matches   '.*Pen.*' (whole) :", re.fullmatch(".*Pen.*", body) is not None)
print("Equals    'Blue Pen'        :", body == "Blue Pen")
print("Not Substring 'error'       :", "error" not in body)
''')

K.code('err', r'''
# Error percent of a run, and which assertion failed most
# These messages are copied from the real run on this page
results = [("Home page", True, ""),
           ("Product 2", False, "Value in json path '$.name' expected to be 'Blue Pen', but found 'Notebook'"),
           ("Slow page", False, "The operation lasted too long: It took 363 milliseconds, but should not have lasted longer than 250 milliseconds."),
           ("Home page", True, ""),
           ("Slow page", False, "The operation lasted too long: It took 366 milliseconds, but should not have lasted longer than 250 milliseconds.")]
failed = [r for r in results if not r[1]]
print(f"error rate: {len(failed) / len(results):.0%}")
from collections import Counter
print(Counter(label for label, ok, msg in failed).most_common())
''')

SIX = '''import groovy.json.JsonSlurper
def list = new JsonSlurper().parseText(prev.getResponseDataAsString())
if (list.size() != 6) {
    AssertionResult.setFailure(true)
    AssertionResult.setFailureMessage("expected 6 products but got " + list.size())
}'''

show_six = show('Exactly 6 products (JSR223 Assertion in Groovy)', SIX, lang='groovy')

CHECKS = J.plan('Assertions in action', [
    J.defaults('localhost', 8080),
    J.group('Checker', 1, loops=2, kids=[
        J.http('Home page', '/', kids=[J.assert_text('Brainy Shop', name='Text has Brainy Shop'), J.assert_code(200)]),
        J.http('Product list', '/api/products', kids=[J.jsr_assert('Exactly 6 products (JSR223)', SIX)]),
        J.http('Product 3', '/api/products/3', kids=[J.assert_json('$.price', '899', name='JSON price is 899')]),
        J.http('Product 2', '/api/products/2', kids=[J.assert_json('$.name', 'Blue Pen', name='JSON name is Blue Pen')]),
        J.http('Missing product', '/api/products/99', kids=[J.assert_code(404, name='Expect 404 (Ignore Status)', ignore_status=True)]),
        J.http('Slow page', '/api/slow?ms=300', kids=[J.assert_duration(250, name='Faster than 250 ms')]),
        J.http('Health', '/health', kids=[J.assert_text('error', mode=16 + 4, name='Body does NOT contain error'), J.assert_size(300, op=4, name='Smaller than 300 bytes')])])])

K.lesson('why', 'Why every request needs a check', f'''
{talk('JMeter only knows what the server tells it. If the server answers 200 OK, JMeter counts a success, even when the page says Sorry, something went wrong, or shows a login form because the session expired, or returns an empty list. Under load, systems often fail in exactly these quiet ways. An assertion is a check you attach to a sampler. It reads the response and marks the sample as failed when the check does not hold. Try the animation: a fast 200 response with an error message passes the status check but fails the text check.')}
{viz('jmassert')}
{table(['Silent failure', 'Assertion that catches it'], [
    ['Error page with status 200', 'Response Assertion: text contains a word that only the real page has'],
    ['Logged out, redirected to the login page', 'Response Assertion on the title or a welcome text'],
    ['Empty list or wrong data', 'JSON Assertion or JSR223 Assertion on the content'],
    ['Too slow for the business', 'Duration Assertion'],
    ['Cut off or tiny response', 'Size Assertion']])}
''', kw=['assertion', 'silent failure', 'status 200 error', 'check response'])

K.lesson('response', 'The Response Assertion, field by field', f'''
{talk('The Response Assertion is the one you will use most. First choose what to test: the text of the response, the status code, the message, the headers, the URL, or even the request you sent. Then choose how to match. Substring is plain text and the easiest. Contains and Matches use regular expressions, where Matches must match the whole text. Equals must be identical. Not turns the check around, so you can say the body must not contain error. Or passes when any one pattern matches. Ignore Status tells JMeter to forget the status code and judge only by this assertion, which is how you test that a missing page correctly answers 404.')}
{shot('gui-assertion.png', 'A Response Assertion under the Home page sampler.')}
{cfg('Response Assertion fields', [
    ('Apply to', 'Main sample and sub-samples', 'Or main sample only, sub-samples only, or a JMeter variable'),
    ('Field to Test', 'Text Response', 'Or Response Code, Response Message, Response Headers, Request Headers, URL Sampled, Document (text), Request Data'),
    ('Ignore Status', 'unticked', 'Ticked: the status code no longer decides success'),
    ('Pattern Matching Rules', 'Substring', 'Contains, Matches, Equals, Substring, plus Not and Or'),
    ('Patterns to Test', 'Brainy Shop', 'One per row. All must pass unless Or is ticked'),
    ('Custom failure message', '(empty)', 'Your own text in the report when it fails')])}
{run('rules')}
''', kw=['Response Assertion', 'field to test', 'Substring', 'Contains', 'Matches', 'Equals', 'Not', 'Or', 'Ignore Status', 'custom failure message'])

K.lesson('others', 'JSON, Duration, Size and script assertions', f'''
{talk('For APIs, the JSON Assertion reads one value with a JSON path, like dollar dot price, and compares it with what you expect. The Duration Assertion fails a sample that took longer than a limit, which turns a service level target into a pass or fail. The Size Assertion checks the response size in bytes. When nothing else fits, a JSR223 Assertion runs a small Groovy script. The script can read the response through prev and fails the sample by calling AssertionResult dot setFailure true with a message.')}
{table(['Assertion', 'Checks', 'Example'], [
    ['JSON Assertion', 'A value at a JSON path', '<code>$.price</code> equals 899'],
    ['JSON JMESPath Assertion', 'A value with JMESPath syntax', '<code>items[0].id</code>'],
    ['Duration Assertion', 'Time is not over a limit', 'Duration 250 ms'],
    ['Size Assertion', 'Response size in bytes, headers included by default', 'Less than 300'],
    ['XPath2 Assertion', 'An XPath in XML or HTML', '<code>//title</code>'],
    ['HTML Assertion', 'HTML syntax with JTidy', 'Error threshold'],
    ['JSR223 Assertion', 'Anything you can code in Groovy', 'Count of products is 6']])}
{show_six}
''', kw=['JSON Assertion', 'JMESPath', 'Duration Assertion', 'Size Assertion', 'XPath2', 'JSR223 Assertion', 'AssertionResult'])

K.lesson('real', 'A real run with passing and failing checks', f'''
{talk('Here is a real run against Brainy Shop with seven kinds of checks, run twice. Some were made to fail on purpose so you can read real failure messages. Product 2 is a Notebook, so the check for Blue Pen fails with a clear message. The slow page waits 300 milliseconds plus the work of the shop, about 360 milliseconds in this run, so the 250 millisecond duration check fails. The missing product answers 404, and because Ignore Status is ticked and the assertion expects 404, it passes. Read the failure list under the table: this is exactly what you look at after a real test.')}
{jplan('checks', 'Seven kinds of assertions, run twice', CHECKS, notes=[
    ('Home page', 'Text check and status code 200.'),
    ('Product list', 'JSR223 Assertion: the JSON list must have 6 items.'),
    ('Product 3', 'JSON Assertion $.price equals 899. Passes.'),
    ('Product 2', 'JSON Assertion $.name equals Blue Pen. Fails on purpose: it is a Notebook.'),
    ('Missing product', 'Expects 404 with Ignore Status ticked. Passes.'),
    ('Slow page', 'Duration Assertion 250 ms on a page that waits 300 ms. Fails on purpose.'),
    ('Health', 'Not Substring error, and a Size Assertion under 300 bytes. The size counts headers too: the 15 byte body arrives as about 180 bytes.')], expect_fail=True)}
{run('err')}
''', kw=['real run', 'failure message', 'error percent', 'Ignore Status 404', 'expected failures'])

K.lesson('cost', 'Scope, order and cost', f'''
{talk('Assertions follow the same scope rules as other elements: one under a sampler checks only that sampler, one under a thread group checks every sampler in it. They run after the post-processors, so an extractor has already run when the assertion checks. Each assertion costs a little CPU on the load machine. Simple text and code checks are cheap. Regular expressions on big pages, XPath on large HTML and the HTML Assertion are expensive. Under heavy load, keep checks small and fast, and read failures from the results file, not from View Results Tree.')}
{table(['Cheaper', 'More expensive'], [
    ['Substring and Equals', 'Regular expressions on large bodies'],
    ['Response code', 'XPath2 on big HTML, HTML Assertion'],
    ['JSON Assertion on one value', 'Parsing whole documents in scripts'],
    ['Groovy (compiled and cached)', 'BeanShell or JavaScript']])}
{gotcha('A Duration Assertion under a Transaction Controller does not check the transaction itself. Put it where the sample you want to time is in its scope, and remember that a failed child already fails the transaction.')}
''', kw=['assertion scope', 'execution order', 'post-processors', 'assertion cost', 'performance of assertions'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner checks the status code. A student adds a text check to every page and a JSON check to every API call. A professional uses Duration Assertions for service levels and custom failure messages. An expert keeps checks cheap at high load and reads the failure list first after every run.')}
{ladder(
    '<p>One Response Assertion per request.</p>',
    '<p>Text, code, JSON and Ignore Status used correctly. Understand Contains against Matches.</p>',
    '<p>Duration and Size Assertions for targets, custom messages, JSR223 for complex rules.</p>',
    '<p>Cheap checks at scale, failure messages grouped and reported automatically in CI.</p>')}
{grow('Add a text check to every request.', 'Check an API with a JSON Assertion.', 'Turn your response time target into Duration Assertions.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Without assertions</b> a 200 error page counts as a success.',
    '<b>Response Assertion</b>: field, rule (Substring, Contains, Matches, Equals, Not, Or), Ignore Status.',
    '<b>JSON, Duration, Size, XPath2, JSR223</b> assertions for other checks.',
    '<b>One failed assertion</b> fails the sample, with its message in the results.',
    '<b>Order</b>: assertions run after post-processors. Keep them cheap under load.'],
    'Build 2.4: listeners and results.')}
{files('Two tasks: apply matching rules and compute the error rate.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'A page returns 200 with the text "Something went wrong". Without assertions JMeter counts', ['A failure', 'A success', 'A timeout', 'Nothing'], 1, 'Only the code counts.', 'Add a text check.')
K.quiz('e', 'Which assertion fails a sample that took too long?', ['Size Assertion', 'Duration Assertion', 'JSON Assertion', 'HTML Assertion'], 1, 'Duration.', 'Limit in ms.')
K.quiz('e', 'Which rule checks plain text anywhere in the response, without regex?', ['Matches', 'Substring', 'Equals', 'Contains'], 1, 'Substring.', 'Contains uses a regex.')
K.quiz('m', 'Matches differs from Contains because', ['It is faster', 'The regex must match the whole text', 'It ignores case', 'It is the same'], 1, 'Whole text.', 'Contains finds it anywhere.')
K.quiz('m', 'You expect a 404 for a missing product. What do you tick?', ['Not', 'Ignore Status, with a Response Code assertion for 404', 'Or', 'Nothing, 404 always passes'], 1, 'Ignore Status.', 'Otherwise 404 fails the sample.')
K.quiz('m', 'In a JSR223 Assertion, how do you fail the sample?', ['return false', 'AssertionResult.setFailure(true)', 'throw nothing', 'vars.put("fail")'], 1, 'AssertionResult.', 'Add setFailureMessage for a reason.')
K.quiz('m', 'Assertions run', ['Before timers', 'After post-processors', 'Before the sampler', 'Only at the end'], 1, 'After extractors.', 'Listeners come last.')
K.quiz('h', 'Two patterns in one Response Assertion without Or. The sample passes when', ['Any matches', 'All match', 'None match', 'The first matches'], 1, 'All by default.', 'Tick Or for any.')
K.quiz('h', 'Which check is most expensive at high load?', ['Response code equals 200', 'Substring on a short JSON', 'XPath2 on a large HTML page', 'Duration'], 2, 'Parsing.', 'Keep checks cheap.')
K.quiz('h', 'Not plus Substring "error" means', ['Must contain error', 'Must not contain error', 'Ignore errors', 'Count errors'], 1, 'Negated.', 'Useful for error banners.')
K.quiz('x', 'Interview: how do you make sure a load test does not report false success?', ['More threads', 'Add content assertions to every important request (text, JSON, codes), Duration Assertions for targets, read failure messages, and spot check responses with a few users', 'Turn off assertions', 'Use the GUI'], 1, 'Check content.', 'Codes alone are not enough.')

K.calc('e', '200 samples, 5 failed. Error percent?', '2.5', 'Failed over total.', ['5 / 200.', '&times; 100.', eq('2.5%')], check=2.5)
K.calc('e', 'Duration limit 250 ms, response 312 ms. Over by how many ms?', '62', 'Subtract.', ['312.', '- 250.', eq('62 ms')], check=62)
K.calc('m', '14 samples, 4 failures (2 slow, 2 wrong data). Error percent? 1 decimal.', '28.6', 'Failed over total.', ['4 / 14 = 0.2857.', '&times; 100.', eq('28.6%')], check=28.6)
K.calc('m', 'Target error rate under 1 percent. 30,000 samples. Most failures allowed?', '299', 'Under 1 percent.', ['1 percent of 30,000 is 300.', 'Under means fewer than 300.', eq('299')], check=299)
K.calc('h', 'An assertion costs 0.2 ms CPU. 2,000 samples per second, 3 assertions each. CPU ms per second spent on assertions?', '1200', 'Multiply.', ['2,000 &times; 3 = 6,000 checks.', '&times; 0.2 ms.', eq('1,200 ms of CPU per second')], check=1200)
K.calc('h', 'That is how many CPU cores fully busy?', '1.2', 'CPU ms per 1,000 ms.', ['1,200 ms per second.', '/ 1,000.', eq('1.2 cores')], check=1.2)

K.assign('rule', 'm', 'Response Assertion rules',
         '<p>Write <code>passes(body, pattern, rule)</code> where rule is <code>"substring"</code>, <code>"contains"</code> (regex anywhere), <code>"matches"</code> (regex whole text) or <code>"equals"</code>. Return True or False.</p>',
         '''
import re

def passes(body, pattern, rule):
    # your code here
    pass
''', [('passes("Blue Pen", "Pen", "substring")', True), ('passes("Blue Pen", "P.n", "contains")', True), ('passes("Blue Pen", "Pen", "matches")', False),
      ('passes("Blue Pen", ".*Pen", "matches")', True), ('passes("Blue Pen", "Blue Pen", "equals")', True)],
         '''
import re

def passes(body, pattern, rule):
    if rule == "substring":
        return pattern in body
    if rule == "contains":
        return re.search(pattern, body) is not None
    if rule == "matches":
        return re.fullmatch(pattern, body) is not None
    return body == pattern
''', 'One branch per rule.', '<p>Matches must cover the whole text, Contains anywhere.</p>')
K.assign('rate', 'e', 'Error rate',
         '<p>Write <code>error_pct(results)</code>. results is a list of True (pass) or False (fail). Return the error percent rounded to 2 decimals, and 0.0 for an empty list.</p>',
         '''
def error_pct(results):
    # your code here
    pass
''', [('error_pct([True, False, True, True])', 25.0), ('error_pct([])', 0.0), ('error_pct([False, False, True])', 66.67)],
         '''
def error_pct(results):
    if not results:
        return 0.0
    return round(100 * results.count(False) / len(results), 2)
''', 'Count the False values.', '<p>The Error % column of every JMeter report.</p>')

K.must('Why', 'A 200 with an error page counts as success unless an assertion checks the content.')
K.must('Response Assertion', 'Field to test, Substring, Contains (regex), Matches (whole), Equals, Not, Or, Ignore Status, custom message, Apply to.')
K.must('Other assertions', 'JSON (JSON path), JMESPath, Duration (ms), Size (bytes), XPath2, HTML, JSR223 with AssertionResult.setFailure(true).')
K.must('Order and scope', 'Assertions run after post-processors on samplers in their scope. One failure fails the sample.')
K.must('Cost', 'Keep checks cheap at high load: substring and codes, Groovy over BeanShell, avoid XPath on huge pages.')

T = K.topic(
    slug='jm-assert', topic='jm-assert', step=(2, 'Logic, timing and checks', 'jm-b2', 'Control the flow of each user, add think time, check every answer and read the results.', 'Building test plans'),
    title='Assertions: check every response, not just the status code', short='Assertions', badge='2.3', minutes=40,
    lead='Why a 200 can still be a failure, every field of the Response Assertion, JSON, Duration, Size and JSR223 assertions, and a real run with real failure messages.',
    desc='JMeter assertions, Response Assertion, field to test, Substring, Contains, Matches, Equals, Not, Or, Ignore Status, custom failure message, JSON Assertion, JSON path, JMESPath, Duration Assertion, Size Assertion, XPath2 Assertion, HTML Assertion, JSR223 Assertion, AssertionResult, assertion scope, error rate',
    summary='Catch silent failures with the right assertion on every request.',
    keywords=['Response Assertion', 'JSON Assertion', 'Duration Assertion', 'Ignore Status', 'JSR223 Assertion'],
    recap='<p>Check content, not just codes. Use the Response Assertion for text and codes, JSON for APIs, Duration for targets, and read the failure messages after every run.</p>',
    added='2026-12-03')
