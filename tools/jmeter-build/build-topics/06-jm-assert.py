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
<h3>The parcel with the brick inside</h3>
<p>You order a camera. The parcel comes on time, on the right day, in an undamaged box. The delivery company writes &ldquo;delivered&rdquo; in its system. You open it, and there is a brick inside.</p>
<p>For the company everything went well. For you nothing did. The company only looks at the outside of the box. If you want to know what is inside, somebody has to open it.</p>
<p>JMeter is this delivery company. The server says &ldquo;200, everything all right&rdquo;, and JMeter puts a green shield next to it. What is in the answer, it does not look at. It may be an error message in a friendly font. It may be the sign-in page, because the pass has expired. It may be a list without a single entry.</p>
<p>An assertion is the person who opens the parcel and looks. It hangs below a request, reads the answer, and says &ldquo;right&rdquo; or &ldquo;wrong&rdquo;.</p>
<h3>Why this happens precisely under load</h3>
<p>When a system is overloaded, it does not always fall over with a loud bang. Often it was built to remain polite. The page is shown, but where the recommendations should be, there is nothing. The search says, &ldquo;No results,&rdquo; because the search server did not answer in time. The payment page says, &ldquo;Please try again later.&rdquo; All of this comes with the number 200.</p>
<p>A test without assertions therefore gets better and better results the worse the server is doing. An error page is short and quick. The average time goes down. In the report there is a wonderful curve, and at the bottom, &ldquo;Errors: 0%&rdquo;.</p>
{viz('jmassert')}
<h3>Being the examiner yourself</h3>
<p>In the animation you make up an answer from the server and look at how four examiners judge it. With the values at the beginning all four are satisfied: the number is 200, the text &ldquo;Blue Pen&rdquo; is there, 180 ms is under 500, and the price is 20.</p>
<p>Take the second suggestion. Now the answer takes 900 ms. Three are satisfied, one is not. And one is enough: the sample is marked as failed.</p>
<p>The third suggestion is the brick. The body is &ldquo;Service unavailable&rdquo;, but the number is 200. The first examiner, who only looks at the outside, says &ldquo;pass&rdquo;. The one with the text and the one with the price say no. If you only had the first, you would never have found out.</p>
<p>Now make up a case of your own. Which answer would get past all four and would still be wrong? For example: the pen is there, it costs 20, but the name of a different customer is on the page. No examiner finds what nobody asked about.</p>
{table(['Silent failure', 'Assertion that catches it'], [
    ['Error page with status 200', 'Response Assertion: text contains a word that only the real page has'],
    ['Logged out, redirected to the login page', 'Response Assertion on the title or a welcome text'],
    ['Empty list or wrong data', 'JSON Assertion or JSR223 Assertion on the content'],
    ['Too slow for the business', 'Duration Assertion'],
    ['Cut off or tiny response', 'Size Assertion']])}
''', kw=['assertion', 'silent failure', 'status 200 error', 'check response'])

K.lesson('response', 'The Response Assertion, field by field', f'''
<h3>The form for the inspector</h3>
<p>An inspector goes through a kitchen with a form. On it there is: where do I look (refrigerator, floor, hands)? What am I looking for (temperature, dirt)? And how strictly (exactly 4 degrees, or less than 7)? The Response Assertion asks for the same three things.</p>
{shot('gui-assertion.png', 'A Response Assertion under the Home page sampler.')}
{cfg('Response Assertion fields', [
    ('Apply to', 'Main sample and sub-samples', 'Or main sample only, sub-samples only, or a JMeter variable'),
    ('Field to Test', 'Text Response', 'Or Response Code, Response Message, Response Headers, Request Headers, URL Sampled, Document (text), Request Data'),
    ('Ignore Status', 'unticked', 'Ticked: the status code no longer decides success'),
    ('Pattern Matching Rules', 'Substring', 'Contains, Matches, Equals, Substring, plus Not and Or'),
    ('Patterns to Test', 'Brainy Shop', 'One per row. All must pass unless Or is ticked'),
    ('Custom failure message', '(empty)', 'Your own text in the report when it fails')])}
<h3>Where, how, what</h3>
<p>&ldquo;Field to Test&rdquo; is the where. Usually it is the text of the answer. But it can also be the number, the headers, or the address at which one ended up. This last one is useful: if you want to know whether somebody was sent to the sign-in page, check that the address does not contain /login.</p>
<p>&ldquo;Pattern Matching Rules&rdquo; is the how. There are four, and beginners take the wrong one again and again.</p>
<p>Substring: this text occurs somewhere. It is plain text, without any secret meaning. Take this one unless you have a reason not to.</p>
<p>Contains: the same, but the text is a pattern, a regular expression. A dot then means &ldquo;any character&rdquo;, a bracket has a meaning, a question mark too. If you look for &ldquo;Price: 20 (incl. VAT)?&rdquo; with this, you will not find it, although it is there.</p>
<p>Matches: the pattern has to describe the whole answer from the first to the last character. With a whole page this is hardly ever what you want.</p>
<p>Equals: letter for letter the same.</p>
{run('rules')}
<h3>Going through the output</h3>
<p>The answer is a small piece of JSON with &ldquo;Blue Pen&rdquo; in it. Substring &ldquo;Blue Pen&rdquo;: true. Contains &ldquo;Blue P.n&rdquo;: true as well, since the dot stands for the e. Matches &ldquo;.*Pen.*&rdquo;: true, because of the .* at both ends, which stand for &ldquo;anything&rdquo;. Without them it would be false. Equals &ldquo;Blue Pen&rdquo;: false, since the answer consists of more than that. And &ldquo;Not Substring error&rdquo;: true, since the word error does not occur.</p>
<p>If your assertion fails although you can see the text with your own eyes, then compare it with this list. It is nearly always a &ldquo;Matches&rdquo; or &ldquo;Equals&rdquo; where &ldquo;Substring&rdquo; should have been.</p>
<h3>What makes a good text to look for</h3>
<p>A text that only occurs if everything has gone well. &ldquo;Brainy Shop&rdquo; stands in the heading of every page, even on the error page, since it uses the same heading. &ldquo;Hello, Asha&rdquo; only occurs for somebody who is signed in. &ldquo;Order number&rdquo; only occurs after a purchase. So look first at the page that comes when something goes wrong, and then choose a text that is not on it.</p>
<p>And avoid what changes: prices, dates, the name of the special offer. Otherwise your test turns red on Monday because the marketing department has changed a word.</p>
<h3>The tick with the strange name</h3>
<p>&ldquo;Ignore Status&rdquo; is needed if you want an error. Sounds odd, but it is quite normal. You want to check that a page that does not exist really answers with 404 and not with a white page. JMeter sees the 404 and paints it red at once. With this tick you say, &ldquo;Do not judge by the number. I will judge myself.&rdquo; Then you check that the number is 404, and the shield is green.</p>
<h3>Building one step by step</h3>
<p>Let us build the check for a sign-in, from the very beginning, since the same five steps fit everywhere.</p>
<p>First: do it once in the browser and look at the page that comes. It says &ldquo;Hello, Asha&rdquo; at the top.</p>
<p>Second: do it wrong once on purpose, with a wrong password. Look at this page as well. It says &ldquo;Name or password is not right&rdquo;, and at the top there is no greeting. So &ldquo;Hello&rdquo; is a good text to look for. The word &ldquo;Asha&rdquo; would be good as well, but in the test each user will have a different name.</p>
<p>Third: right-click on the request, Add, Assertions, Response Assertion. Field to Test: Text Response. Rule: Substring. In the list, press Add and type Hello.</p>
<p>Fourth: let it run once with the right password. Green.</p>
<p>Fifth, and this is the step that hardly anybody does: let it run once with the wrong password. It has to turn red. If it stays green, then your check does not check anything, and you would have trusted it for the next two years.</p>
<p>An alarm at home is tested in the same way. One does not only look at whether the small lamp is on. One opens the window and listens.</p>
''', kw=['Response Assertion', 'field to test', 'Substring', 'Contains', 'Matches', 'Equals', 'Not', 'Or', 'Ignore Status', 'custom failure message'])

K.lesson('others', 'JSON, Duration, Size and script assertions', f'''
<h3>The specialists</h3>
<p>In a hospital there is the family doctor who looks at everything, and there are specialists. If it is about the heart, one goes to the one for hearts. The Response Assertion is the family doctor. For some questions there is somebody better.</p>
{table(['Assertion', 'Checks', 'Example'], [
    ['JSON Assertion', 'A value at a JSON path', '<code>$.price</code> equals 899'],
    ['JSON JMESPath Assertion', 'A value with JMESPath syntax', '<code>items[0].id</code>'],
    ['Duration Assertion', 'Time is not over a limit', 'Duration 250 ms'],
    ['Size Assertion', 'Response size in bytes, headers included by default', 'Less than 300'],
    ['XPath2 Assertion', 'An XPath in XML or HTML', '<code>//title</code>'],
    ['HTML Assertion', 'HTML syntax with JTidy', 'Error threshold'],
    ['JSR223 Assertion', 'Anything you can code in Groovy', 'Count of products is 6']])}
<h3>Four that you will need</h3>
<p>The JSON Assertion. An interface answers with a structure, and you want to know whether the price is 899. With a text search for &ldquo;899&rdquo; you would also find the article number 48995. The JSON Assertion goes directly to the field: $.price. The dollar sign means &ldquo;the whole answer&rdquo;, the dot &ldquo;in it&rdquo;, price is the name of the field. So: &ldquo;in the answer, the field price&rdquo;.</p>
<p>The Duration Assertion. &ldquo;Not longer than 250 ms.&rdquo; With this a slow answer becomes a wrong one. Use it carefully. If you hang it on everything with the average as the limit, half of your requests will be red, and nobody will look at the real errors any more. Take the limit at which a person would really give up, for example two seconds. For the finer view there are the percentiles in the report.</p>
<p>The Size Assertion. &ldquo;At least 5,000 bytes.&rdquo; An error page is nearly always much smaller than the real one. This is a quick and cheap check for large pages about which you know nothing else.</p>
<p>And the JSR223 Assertion, for everything that has no element of its own.</p>
{show_six}
<h3>Reading the small script</h3>
<p>This is Groovy, a script language. You do not have to be able to write it yet. A chapter of its own comes later. But read it: it takes the answer, turns it into a list, and counts. If there are not six, it says &ldquo;failed&rdquo; and writes a sentence about how many there were.</p>
<p>This is the question that no other element could have answered: not whether something is in it, but how much. An empty product list is a perfectly valid answer. It has the number 200 and correct JSON. Only somebody who counts notices that the shop is empty.</p>
''', kw=['JSON Assertion', 'JMESPath', 'Duration Assertion', 'Size Assertion', 'XPath2', 'JSR223 Assertion', 'AssertionResult'])

K.lesson('real', 'A real run with passing and failing checks', f'''
<h3>A day of the inspector</h3>
<p>Now all of them together. Seven requests, seven examiners, two rounds. And two of the checks were set wrongly on purpose, since you should see once what a real complaint looks like.</p>
{jplan('checks', 'Seven kinds of assertions, run twice', CHECKS, notes=[
    ('Home page', 'Text check and status code 200.'),
    ('Product list', 'JSR223 Assertion: the JSON list must have 6 items.'),
    ('Product 3', 'JSON Assertion $.price equals 899. Passes.'),
    ('Product 2', 'JSON Assertion $.name equals Blue Pen. Fails on purpose: it is a Notebook.'),
    ('Missing product', 'Expects 404 with Ignore Status ticked. Passes.'),
    ('Slow page', 'Duration Assertion 250 ms on a page that waits 300 ms. Fails on purpose.'),
    ('Health', 'Not Substring error, and a Size Assertion under 300 bytes. The size counts headers too: the 15 byte body arrives as about 180 bytes.')], expect_fail=True)}
<h3>Reading the results</h3>
<p>14 samples, 4 errors, 28.57%. This is 4 ÷ 14.</p>
<p>Look for the red ones. &ldquo;Product 2&rdquo;: 100%. &ldquo;Slow page&rdquo;: 100%. All the others 0.</p>
<p>Now go to the list below the table. &ldquo;Value in json path &rsquo;$.name&rsquo; expected to be &rsquo;Blue Pen&rsquo;, but found &rsquo;Notebook&rsquo;&rdquo;. This is a good message. It says what was looked for, where, and what was found in its place. You can see immediately that not the server is wrong but the expectation. Product 2 is a notebook, and always was.</p>
<p>&ldquo;The operation lasted too long: It took 363 milliseconds, but should not have lasted longer than 250 milliseconds.&rdquo; This one says that the server was slow. Here you would have to talk to somebody.</p>
<p>Two kinds of red with completely different consequences. A percentage would not have told you this. So never stop at the number of the errors. Read the sentences.</p>
<h3>The green one that is really a 404</h3>
<p>&ldquo;Missing product&rdquo;: 0% errors, 63 ms. Behind this there is a 404. The page really does not exist, and the plan expected precisely that. This is a test of good manners: a server should say &ldquo;does not exist&rdquo; clearly, and not invent anything.</p>
<h3>The size with the surprise</h3>
<p>In the notes on the plan it says about Health: the content is 15 bytes long, but the check sees about 180. The headers are counted as well. Whoever enters &ldquo;less than 100&rdquo; there gets an error and searches for a long time. If you check sizes, then first look at what the real answer has in View Results Tree.</p>
{run('err')}
<h3>The error rate</h3>
<p>The program divides five samples of which three have failed. 60%. And below it, sorted by name: the slow page twice, product 2 once. Always make this second step. 60% sounds as if everything was collapsing. &ldquo;Two times the slow page&rdquo; is a task for one single person.</p>
<h3>What you do with such a list on Monday morning</h3>
<p>Suppose that this was a real test, and you have to say something about it at nine. Do not begin with the percentage. Sort the errors into three piles.</p>
<p>First pile: my own test is wrong. Product 2 belongs here. You correct the expectation, and nobody needs to know about it.</p>
<p>Second pile: the system does something wrong. A 500, a wrong price, an empty list. This goes to the developers, with the name of the request, the time and the message.</p>
<p>Third pile: the system is right but slow. The slow page belongs here. This is not an error in the usual sense. It is a question to the people who set the target: is 363 ms too long for this page or not?</p>
<p>If you go into the meeting with three piles, it takes ten minutes. If you go in with &ldquo;28.57% errors&rdquo;, it takes an hour, and at the end nobody knows who has to do something.</p>
''', kw=['real run', 'failure message', 'error percent', 'Ignore Status 404', 'expected failures'])

K.lesson('cost', 'Scope, order and cost', f'''
<h3>The customs officers at the airport</h3>
<p>If every traveller has to open every suitcase, no smuggler gets through, and no aeroplane leaves on time. If nobody looks, it is quick, and anything can come in. Airports solve this with something in between: everybody goes through the scanner, which takes two seconds, and a few suitcases are opened.</p>
<p>Each check costs computing time on your own computer, and this is the computer that is supposed to be keeping the stopwatch. With ten users you do not notice it. With 2,000 requests per second it counts.</p>
{table(['Cheaper', 'More expensive'], [
    ['Substring and Equals', 'Regular expressions on large bodies'],
    ['Response code', 'XPath2 on big HTML, HTML Assertion'],
    ['JSON Assertion on one value', 'Parsing whole documents in scripts'],
    ['Groovy (compiled and cached)', 'BeanShell or JavaScript']])}
<h3>What is cheap and what is expensive</h3>
<p>Looking for a short text in a page is cheap. The computer runs over it once.</p>
<p>A complicated pattern on a page of 500 KB can be expensive, above all if it begins with .* and does not find anything, since then it tries out every possibility.</p>
<p>XPath and the HTML check first have to build up the whole page as a tree. This can take longer than the request itself.</p>
<p>So the rule is: one small, meaningful check on each important request. Not five on every one.</p>
<h3>The scope once more</h3>
<p>You know the signs on the wall. An assertion below a request applies to this one. On the thread group it applies to all of them. This can be used on purpose. A single &ldquo;Not Substring: Service unavailable&rdquo; on the thread group watches over all the pages at once.</p>
<p>And the order: the assertion comes after the extractors. This means that a value which was just fetched out of the page can already be checked. &ldquo;The variable token must not be NOT_FOUND.&rdquo;</p>
{gotcha('A Duration Assertion under a Transaction Controller does not check the transaction itself. Put it where the sample you want to time is in its scope, and remember that a failed child already fails the transaction.')}
<p>This box is about a surprise. A Duration Assertion below a Transaction Controller applies to the requests in it, each on its own, but not to the sum. If you want to know whether the whole payment took less than three seconds, then you look at the row of the transaction in the report.</p>
''', kw=['assertion scope', 'execution order', 'post-processors', 'assertion cost', 'performance of assertions'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>One Response Assertion per request.</p>',
    '<p>Text, code, JSON and Ignore Status used correctly. Understand Contains against Matches.</p>',
    '<p>Duration and Size Assertions for targets, custom messages, JSR223 for complex rules.</p>',
    '<p>Cheap checks at scale, failure messages grouped and reported automatically in CI.</p>')}
{grow('Add a text check to every request.', 'Check an API with a JSON Assertion.', 'Turn your response time target into Duration Assertions.')}
<h3>A second example: Mrs Achterberg checks the care home kitchen</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Mrs Achterberg&rsquo;s mother lives in a care home. The home has a contract with a kitchen that delivers 90 lunches a day. In the contract it says, &ldquo;Delivery by 12:15.&rdquo; For a year there is a tick in the list every day. The management is satisfied.</p>
<p>Her mother is getting thinner. Mrs Achterberg asks whether she may be there when lunch is delivered. The driver comes at 12:09, puts down the boxes, gets his signature. She lifts a lid. Soup. It is lukewarm. In the second box there is a portion with nuts, and on the lid is the name of a man who is allergic to nuts. In the third there is nothing at all, only the cutlery.</p>
<p>&ldquo;But it was delivered,&rdquo; says the head of the home, and shows the list.</p>
<p>They draw up a new list together. It must not take too long, since there are 90 boxes and lunch is supposed to be eaten while it is hot. So they think about what is quick and says a lot.</p>
<p>For every box: does the name on the lid match the name on the door? This takes one second. Weight in the hand: is there something in it? This is the Size Assertion, and it finds empty boxes at once.</p>
<p>For those with an allergy, eleven people: open it and look. This is the JSON Assertion. It goes to one certain field and compares it.</p>
<p>For one box out of ten: put a thermometer in. At least 65 degrees. More would be too much, the food would get cold because of the measuring. This is the consideration about the costs.</p>
<p>And one question for the whole delivery: is there a slip on it saying, &ldquo;Substitute kitchen today&rdquo;? They had once had a day on which everything was punctual and correct, and all 90 got plain rice, since the real kitchen had a burst pipe. The company had attached a very friendly slip. Nobody had read it. This is &ldquo;Not Substring: Service unavailable&rdquo;.</p>
<p>In the first week the list turns red on four days. The kitchen is offended. &ldquo;It was never as bad as it is now!&rdquo; It had always been like this. It had only never been written down.</p>
<p>After three weeks the head of the home notices something. On one line it says nearly every day, &ldquo;Name does not match: room 14.&rdquo; It is not the kitchen. In room 14 somebody else has been living since the summer, and nobody had changed the list. The expectation was wrong and not the parcel. She corrects it.</p>
<p>Mrs Achterberg&rsquo;s mother has put on two kilos by Christmas.</p>
<h3>A wrong belief</h3>
<p>&ldquo;The test is green, so everything works.&rdquo; A green test says: whatever was checked was all right. If nothing was checked, it says nothing. Before you believe a green result, ask the other way round: &ldquo;What would have to go wrong for this to turn red?&rdquo; If you cannot think of an answer, then you have a delivery company and not an inspector. A good exercise is to break something on purpose, and to look at whether the test notices.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take the plan from the chapter on the first test and break the shop in three ways, one after another: change the text in the assertion, call an address that does not exist, stop the shop. Before each run write down which message will come. Then compare word for word.</p>
<p>After that choose a page that you use every day, and write down three things: a text that is only there if everything has gone well, a text that must never be there, and a time at which you would close the page. These are three assertions.</p>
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
