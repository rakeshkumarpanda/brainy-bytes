# Data 2.2: REST API testing. Facts from the JMeter 5.6.3 component reference (HTTP Request methods and Body Data, HTTP
# Header Manager scope, HTTP Authorization Manager with BASIC, DIGEST and KERBEROS and pre-emptive Basic since 3.2,
# JSON Assertion with Jayway JsonPath and the 5.5 change for indefinite paths), the Import from cURL page, RFC 9110 for
# method meanings and status codes, and the practice shop rules in app/shop.py. The plan ran for real.
from cvkit import Kit, ladder, note, deep, table, viz, eq, steps
from coreaikit import recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see, jplan, term, cfg, gotcha, show
import jmx as J

chapter('jm-api')
K = Kit()

K.code('rest', r'''
# The REST shape in plain Python: one address, many methods, each with its own answer code
cart = {"cartId": "C77f0e1a", "productId": 1, "qty": 2}
def call(method, body=None):
    if method == "GET":
        return 200, dict(cart)
    if method in ("PUT", "PATCH"):
        if not isinstance(body.get("qty"), int) or body["qty"] < 1:
            return 400, {"error": "qty must be a whole number from 1"}
        cart["qty"] = body["qty"]
        return 200, dict(cart)
    if method == "DELETE":
        return 204, None
    return 405, {"error": "method not allowed"}
for m, b in [("GET", None), ("PUT", {"qty": 3}), ("PATCH", {"qty": "two"}), ("DELETE", None), ("POST", None)]:
    print(m.ljust(6), *call(m, b))
''')

K.code('basic', r'''
# What the HTTP Authorization Manager sends for Basic login: base64 of user:password
import base64
user, password = "admin", "secret"
value = base64.b64encode(f"{user}:{password}".encode()).decode()
print("Authorization: Basic " + value)
print("decodes back to:", base64.b64decode(value).decode())
''')

JSONH = J.headers([('Content-Type', 'application/json')], name='JSON header')
API = J.plan('Brainy Shop API tests', [
    J.defaults('localhost', 8080),
    J.headers([('Content-Type', 'application/json'), ('Accept', 'application/json')], name='JSON headers for every call'),
    J.auth([('http://localhost:8080/api/admin', 'admin', 'secret', 'BASIC')]),
    J.group('API tester', 1, loops=1, kids=[
        J.http('GET health', '/health', kids=[J.assert_json('$.status', 'UP')]),
        J.http('GET search', '/api/products', params=[('q', 'o')], kids=[J.assert_json('$[*].name', 'Notebook', name='JSON list holds Notebook')]),
        J.http('POST login', '/api/login', method='POST', body='{"username": "asha", "password": "secret"}', kids=[
            J.assert_json('$.expiresIn', '3600'), J.json_extract('token', '$.token', name='Catch token')]),
        J.http('POST login wrong password', '/api/login', method='POST', body='{"username": "asha", "password": "nope"}', kids=[
            J.assert_code(401, name='Expect 401', ignore_status=True)]),
        J.simple('Cart API (bearer token)', [
            J.headers([('Authorization', 'Bearer ${token}')], name='Bearer header for the cart calls'),
            J.http('POST cart', '/api/cart', method='POST', body='{"productId": 1, "qty": 2}', kids=[
                J.assert_code(201), J.json_extract('cartId', '$.cartId', name='Catch cartId')]),
            J.http('PUT cart qty 3', '/api/cart/${cartId}', method='PUT', body='{"qty": 3}', kids=[J.assert_json('$.qty', '3')]),
            J.http('PATCH cart qty two', '/api/cart/${cartId}', method='PATCH', body='{"qty": "two"}', kids=[
                J.assert_code(400, name='Expect 400', ignore_status=True)]),
            J.http('GET cart', '/api/cart/${cartId}', kids=[J.assert_json('$.qty', '3')]),
            J.http('DELETE cart', '/api/cart/${cartId}', method='DELETE', kids=[J.assert_code(204)]),
            J.http('GET deleted cart', '/api/cart/${cartId}', kids=[J.assert_code(404, name='Expect 404', ignore_status=True)])]),
        J.http('GET admin stats (Basic auth)', '/api/admin/stats', kids=[J.assert_json('$.requests')]),
        J.http('POST echo with API key', '/echo', method='POST', body='{"ping": 1}', kids=[
            J.headers([('X-API-Key', 'demo-key-123')], name='API key header'),
            J.assert_json("$.headers['X-API-Key']", 'demo-key-123', name='Shop got the API key'),
            J.assert_json('$.method', 'POST')])])])

LOAD = J.plan('Cart API under load', [
    J.defaults('localhost', 8080),
    J.headers([('Content-Type', 'application/json')], name='JSON header'),
    J.group('Shoppers', 10, ramp=2, loops=5, kids=[
        J.once('Login once per user', [J.http('POST login', '/api/login', method='POST', body='{"username": "user${__threadNum}", "password": "secret"}', kids=[
            J.json_extract('token', '$.token', name='Catch token')])]),
        J.simple('Cart', [
            J.headers([('Authorization', 'Bearer ${token}')], name='Bearer header'),
            J.http('POST cart', '/api/cart', method='POST', body='{"productId": ${__Random(1,6)}, "qty": 1}', kids=[
                J.assert_code(201), J.json_extract('cartId', '$.cartId', name='Catch cartId')]),
            J.http('PUT cart', '/api/cart/${cartId}', method='PUT', body='{"qty": 2}', kids=[J.assert_json('$.qty', '2')]),
            J.http('POST order', '/api/orders', method='POST', body='{"cartId": "${cartId}"}', kids=[J.assert_json('$.status', 'PLACED')])]),
        J.uniform_timer(200, 300)])])

K.lesson('why', 'What a REST API is', f'''
<h3>The hatch between kitchen and dining room</h3>
<p>In a restaurant there is a hatch in the wall. The waiter does not go into the kitchen. He puts a slip into the hatch: &ldquo;Table 7, one soup.&rdquo; A plate comes back. He does not know who cooks, or on which stove. The cook does not know what the guest looks like. Both of them only know the hatch and the rules about how a slip has to look.</p>
<p>Such a hatch between two programs is called an API. If the app on your telephone shows when your pizza is coming, it puts a slip into a hatch, &ldquo;What about order 42?&rdquo;, and gets back a few words. No picture, no design, only the information.</p>
<h3>The most widespread rules</h3>
<p>For the slips there are rules on which nearly all the world has agreed. They are called REST. The idea is simple: every thing has an address, and there are a few words for what one wants to do with it.</p>
<p>/api/cart/C77 is the address of a basket. And then: GET, &ldquo;show it to me&rdquo;. PUT, &ldquo;make it exactly like this&rdquo;. PATCH, &ldquo;change this one thing about it&rdquo;. DELETE, &ldquo;throw it away&rdquo;. And POST to /api/cart, &ldquo;make a new one&rdquo;.</p>
<p>It is always the same address, only the word changes. As with a drawer: open, refill, tidy, empty.</p>
{viz('jmapi')}
<h3>Putting one slip together</h3>
<p>In the animation you build a single call. Method PUT, with a pass, quantity 3, and you expect 200. Five steps, and at the end it is green.</p>
<p>Take the second suggestion: the quantity is &ldquo;two&rdquo; as a word and not as a number. The hatch says 400, &ldquo;What is this supposed to mean?&rdquo; And since you expected 400, the shield is green! This feels odd at first. You wanted to know whether the kitchen refuses nonsense. It does. The test has been passed.</p>
<p>The third: you leave the pass out. 401, &ldquo;Who are you?&rdquo; Expected and received.</p>
<p>The fourth: throw away. 204, &ldquo;Done, and there is nothing more to say about it.&rdquo;</p>
<p>Now make up a mistake: expect 200 and leave out the pass. Red. The kitchen behaved correctly, but not in the way you expected.</p>
{table(['Method', 'Meaning', 'Typical answer', 'Safe to repeat'], [
    ['GET', 'Read', '200 with JSON', 'Yes'],
    ['POST', 'Create something new', '201 Created with the new id', 'No, it creates again'],
    ['PUT', 'Replace the whole thing', '200 or 204', 'Yes, same result again'],
    ['PATCH', 'Change part of it', '200 or 204', 'Depends on the API'],
    ['DELETE', 'Remove it', '204 No Content', 'Yes, it stays gone']])}
<h3>The last column</h3>
<p>&ldquo;Safe to repeat&rdquo; is a question with consequences. Imagine that the connection breaks off after you have sent the slip. Did it arrive? You do not know. May you send it again?</p>
<p>With GET, yes. With PUT, &ldquo;make it 3&rdquo;, as well: twice 3 remains 3. With DELETE too, gone is gone. With POST, no. &ldquo;One more soup, please,&rdquo; and then once more, and there are two soups on the table. This is how double orders come about. If you have a test in which requests are repeated after an error, count the orders afterwards.</p>
{table(['Code', 'Means'], [
    ['200 OK', 'Done, here is the answer'], ['201 Created', 'A new thing was made'], ['204 No Content', 'Done, nothing to send back'],
    ['400 Bad Request', 'Your input is wrong'], ['401 Unauthorized', 'Login missing or wrong'], ['403 Forbidden', 'Logged in, but not allowed'],
    ['404 Not Found', 'No such thing'], ['405 Method Not Allowed', 'That method does not work here'], ['429 Too Many Requests', 'Slow down, a rate limit hit'],
    ['500 and 503', 'The server failed or is overloaded']])}
{run('rest')}
<h3>The five lines of the output</h3>
<p>GET 200, two pieces are in the basket. PUT 200, now there are three. PATCH 400, with a sentence as to why. DELETE 204, and None after it, so nothing. POST 405: this address exists, but not with this word.</p>
<p>Note how good the 400 is. &ldquo;qty must be a whole number from 1&rdquo;. A person who reads this knows what to do. An API which only says &ldquo;Error&rdquo; costs everybody who uses it an hour.</p>
''', kw=['REST', 'API', 'GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'status code', 'idempotent'])

K.lesson('build', 'Build an API request in JMeter', f'''
<h3>The registered parcel at the post office</h3>
<p>For a normal letter you need an envelope and an address. For a parcel to a foreign country you need three more things: a form with the kind of dispatch, a note about the contents, and an identity card. It is not difficult. One only has to know that all three are needed.</p>
<p>An API call in JMeter is an HTTP Request with precisely three additional things. The method. The contents. And a header that says in what language the contents are written.</p>
{steps('An API call, click by click', [
    'Right click the Thread Group, <b>Add, Sampler, HTTP Request</b>. Name it <b>PUT cart qty 3</b>.',
    'Leave Server and Port empty when an <b>HTTP Request Defaults</b> has localhost and 8080.',
    'Method: <b>PUT</b>. Path: <code>/api/cart/${cartId}</code>.',
    'Open the <b>Body Data</b> tab and type <code>{"qty": 3}</code>.',
    'Right click the Test Plan, <b>Add, Config Element, HTTP Header Manager</b>. Add <code>Content-Type</code> with <code>application/json</code>.',
    'Right click the request, <b>Add, Assertions, JSON Assertion</b>. Path <code>$.qty</code>, tick Additionally assert value, Expected Value <code>3</code>.',
    'Run with View Results Tree. In the Response data tab choose <b>JSON</b> to see it pretty printed.'])}
{cfg('HTTP Request for an API call', [
    ('Method', 'PUT', 'GET, POST, PUT, PATCH, DELETE, HEAD, OPTIONS and more'),
    ('Path', '/api/cart/${cartId}', 'Variables work in the path'),
    ('Body Data', '{"qty": 3}', 'Raw JSON. Parameters and Body Data cannot be used together'),
    ('Content encoding', 'UTF-8', 'Set it when the body has non English letters'),
    ('Use KeepAlive', 'ticked', 'Reuse the connection like a real client')])}
<h3>Where most people get stuck</h3>
<p>The tab. Beginners type the JSON into &ldquo;Parameters&rdquo;, and the server gets something quite different. JSON belongs into &ldquo;Body Data&rdquo;. If the tab is locked, then there is still a line in Parameters. Delete it first.</p>
<p>The Content-Type. Without it many servers say 415, &ldquo;I do not know this language&rdquo;, or 400. It belongs in an HTTP Header Manager, right at the top, since it is needed everywhere.</p>
<p>The quotation marks. {{&ldquo;qty&rdquo;: 3}} is right. {{&rsquo;qty&rsquo;: 3}} is not JSON. And if you copy it from a text document, the quotation marks may be the curly kind that a word processor makes. They look nice, and no server understands them.</p>
<p>A variable in it. {{&ldquo;name&rdquo;: &ldquo;${{username}}&rdquo;}} works, JMeter replaces it before sending. Only if a quotation mark occurs in the name itself does the JSON break. For such cases there is the small script from the previous chapter.</p>
{note('Have a working curl command from the developers or from the browser (right click a request in the Network tab, Copy as cURL). In JMeter choose <b>Tools, Import from cURL</b>, paste it and press Create Test Plan. JMeter builds the HTTP Request and the headers for you.', 'tip')}
<h3>Reading the answer</h3>
<p>In View Results Tree choose JSON in the small menu on the left. Then the answer is broken up into lines with indentation, and you can see the drawers. This is the moment at which you decide which path you need for the check.</p>
''', kw=['Body Data', 'Content-Type', 'HTTP Header Manager', 'Import from cURL', 'query parameters'])

K.lesson('auth', 'Logins for APIs: bearer, Basic and API keys', f'''
<h3>Three ways of getting into a building</h3>
<p>There are buildings with a day pass. You show your identity card once at the entrance, get a sticker, and from then on everybody only looks at the sticker. In the evening it is no longer valid.</p>
<p>There are buildings in which you have to show your identity card at every single door.</p>
<p>And there are buildings with a code for the door, which everybody in the company knows and which has not been changed for three years.</p>
<p>These are the three ways in which APIs find out who you are.</p>
{table(['Kind', 'JMeter element', 'Header sent'], [
    ['Bearer token (JWT, OAuth)', 'JSON Extractor plus HTTP Header Manager', '<code>Authorization: Bearer ${token}</code>'],
    ['Basic', 'HTTP Authorization Manager', '<code>Authorization: Basic YWRtaW46c2VjcmV0</code>'],
    ['API key', 'HTTP Header Manager', '<code>X-API-Key: ${__P(apikey)}</code>'],
    ['OAuth 2 client credentials', 'HTTP Request to the token URL, then a JSON Extractor', '<code>Authorization: Bearer ${access_token}</code>']])}
<h3>The day pass</h3>
<p>This is the bearer token. &ldquo;Bearer&rdquo; means &ldquo;whoever carries this&rdquo;. You sign in once, get a long row of characters, and show it with every request. You know this from the last two chapters. In JMeter: a JSON extractor and a header manager.</p>
<h3>The identity card at every door</h3>
<p>This is Basic. With every request the name and the password are sent along, packed up.</p>
{cfg('HTTP Authorization Manager row', [
    ('Base URL', 'http://localhost:8080/api/admin', 'Every request whose URL starts with this gets the login'),
    ('Username', 'admin', 'Use ${user} for a different login per thread'),
    ('Password', 'secret', 'Stored as plain text in the jmx file'),
    ('Mechanism', 'BASIC', 'Or DIGEST, or KERBEROS')])}
{run('basic')}
<p>&ldquo;admin:secret&rdquo; becomes &ldquo;YWRtaW46c2VjcmV0&rdquo;. This looks like encryption. It is not. In the next line it is unpacked again, and one does not need any secret for it. It is as if somebody had written the password backwards. This is only acceptable if the whole connection is encrypted with https.</p>
<p>In JMeter you do not have to pack anything up yourself. The HTTP Authorization Manager does it. You enter the beginning of the address, the name and the password, and it adds the header for everything that begins like this.</p>
<h3>The code for the door</h3>
<p>An API key is one fixed secret, usually in a header with the name X-API-Key. A header manager is enough.</p>
{gotcha('Never commit real passwords or keys in the jmx file. Pass them at run time with -Japikey=... and read them with ${__P(apikey)}, or from an environment variable with ${__env(API_KEY)} from the Custom Functions plugin.')}
<h3>Where the secret may not stand</h3>
<p>A .jmx file is a text. If the password is in it and the file is in Git, then everybody who can see the project has the password, also in ten years, also after it has been deleted, since Git remembers everything. So write ${{__P(apikey)}} into the plan, and hand it over when you start: -Japikey=... And on a build server it comes from the safe for secrets that every one of them has.</p>
''', kw=['bearer token', 'Basic auth', 'HTTP Authorization Manager', 'pre-emptive', 'API key', 'OAuth'])

K.lesson('real', 'A real run: a full API test', f'''
<h3>A test drive with twelve stations</h3>
<p>Before a car goes on the road, somebody drives a fixed route: brake, reverse, hill, wet surface, and once deliberately over the kerb. Twelve stations, always the same ones. The aim is not to be fast. The aim is to have done everything once.</p>
<p>This plan is such a test drive through the whole API.</p>
{jplan('api', 'Brainy Shop API tests', API, notes=[
    ('GET search', 'Parameter q=o goes into the address. The JSON Assertion finds Notebook in the list.'),
    ('POST login wrong password', 'Negative test. Expect 401 with Ignore Status ticked.'),
    ('Cart API (bearer token)', 'The Header Manager inside this controller adds the token only to these calls.'),
    ('PATCH cart qty two', 'Negative test. qty as text gives 400.'),
    ('DELETE cart', '204 No Content. Then GET deleted cart expects 404.'),
    ('GET admin stats (Basic auth)', 'The Authorization Manager adds Basic login for every URL under /api/admin.'),
    ('POST echo with API key', 'The echo page sends back the headers it got, so the assertion can see X-API-Key.')])}
<h3>Going through the twelve</h3>
<p>Health: are you there? Search with the letter o: is the notebook found? Sign in: do I get a pass?</p>
<p>Then sign in with a wrong password. It has to go wrong. If it did not, this would be the worst error of all, and a test that only tries out what is right would never find it.</p>
<p>Then the life of a basket: create, set to 3, change with nonsense (400 expected), look at, throw away, and look again. This last one expects 404. &ldquo;Is it really gone?&rdquo; There are systems that say &ldquo;deleted&rdquo; and only hide it.</p>
<p>Then the statistics for the administrator with Basic. And at the end an echo: a page which sends back what it has received. With it you can see with your own eyes whether your header was really sent along. Such an echo is a wonderful tool. If you are not sure what JMeter is sending, send it there.</p>
<p>12 samples, 0.00% errors. In truth, three of them were 4xx, and all three were expected.</p>
<h3>The times</h3>
<p>Here they are between 62 and 67 ms, only the first and the DELETE are different. The last but one, with Basic, took 87. One single value says nothing. This plan runs with one user and one round. It answers the question, &ldquo;Does everything work?&rdquo; The question, &ldquo;How quick is it?&rdquo; needs many repetitions, and this comes in the last lesson.</p>
<p>Many teams have precisely this plan running after every change to the program. It takes three seconds.</p>
<h3>Why the basket is thrown away</h3>
<p>At first sight it looks like a waste. Why does the plan create a basket and delete it a second later? Because a test has to leave the room as it found it. If it runs after every change, thirty times a day, then after a month there would be 900 baskets with nobody belonging to them. At some point somebody counts the open baskets and is pleased about the good business.</p>
<p>So each test that creates something should remove it again. If this is not possible, then at least mark it: a name that begins with &ldquo;loadtest_&rdquo; can be found and removed at any time.</p>
<p>There is a second advantage. The deletion is a test in itself, and one that is often forgotten. Many programs can create things perfectly. Nobody ever tries out whether they can also be got rid of, until the first customer wants to close their account.</p>
''', kw=['negative test', 'Ignore Status', 'JSON Assertion', 'end to end API test'])

K.lesson('assert', 'Checking JSON answers well', f'''
<h3>The delivery note and the goods</h3>
<p>When goods come, a good warehouse worker does not only look at whether a lorry was there. They take the delivery note and go through it: three boxes of screws, is it three? M6, is it M6? And if a box is supposed to be there that was not ordered, they say so as well.</p>
<p>With an API the lorry is the number 200. The goods are the fields in the JSON.</p>
{cfg('JSON Assertion fields', [
    ('Assert JSON Path exists', '$.qty', 'Jayway JsonPath syntax, like the JSON Extractor'),
    ('Additionally assert value', 'ticked', 'Compare the value too'),
    ('Match as regular expression', 'unticked', 'Ticked: the expected value is a regex'),
    ('Expected Value', '3', 'Numbers are compared as text'),
    ('Expect null', 'unticked', 'Ticked: the value must be null'),
    ('Invert assertion', 'unticked', 'Ticked: fail when it matches')])}
<h3>Three levels of strictness</h3>
<p>&ldquo;The path exists.&rdquo; $.token, without a value. You do not know what the pass looks like, only that there has to be one.</p>
<p>&ldquo;The path has this value.&rdquo; $.qty is 3.</p>
<p>&ldquo;The path has a value that looks like this.&rdquo; With the tick for a regular expression. $.orderId has to match ORD-[0-9]+. You do not know the number, but you know its form.</p>
<p>Take the strictest that still remains right tomorrow. If you check that the order number is ORD-00042, the test is red tomorrow. If you only check that something is there, you do not notice when it says &ldquo;null&rdquo;.</p>
{table(['Check', 'Element', 'Setting'], [
    ['Field has a value', 'JSON Assertion', 'Path <code>$.status</code>, value <code>PLACED</code>'],
    ['Field exists', 'JSON Assertion', 'Path only, no value'],
    ['Exact error code', 'Response Assertion', 'Response Code, Equals, 400, Ignore Status ticked'],
    ['Fast enough', 'Duration Assertion', '500 ms'],
    ['Whole answer shape', 'JSR223 Assertion', 'Groovy with JsonSlurper, or a JSON schema plugin']])}
<h3>Lists</h3>
<p>With a list, the check passes if one of the entries fits. &ldquo;Is there a notebook among the results?&rdquo; This is what you want in a search. For &ldquo;Are all of them cheaper than 100?&rdquo; it is not enough, one fitting would do. For this you take a small script.</p>
<p>And an empty list: since version 5.5 a path like $[*].name counts as failed if nothing is found. This is good. Precisely this used to slip through.</p>
<h3>The negative test</h3>
<p>If you expect an error, you need two things: the tick &ldquo;Ignore Status&rdquo; and the exact number. Not only &ldquo;some error or other&rdquo;. If you expect 401 and get 500, then the server has fallen over because of a wrong password, and this is something that you want to know.</p>
{see('jmeter', 'jm-groovy', 'Custom checks in Groovy', 'Data 2.1: JSR223 Assertion with AssertionResult.')}
''', kw=['JSON Assertion', 'expected value', 'Ignore Status', 'indefinite path', 'negative test'])

K.lesson('load', 'From one call to load: an API mix', f'''
<h3>From the test drive to the rush hour</h3>
<p>The car has got through all twelve stations. Now you want to know what happens if there are 50 of them on the road. For this you do not drive the same route with 50 cars. Nobody drives over the kerb on purpose in the rush hour. You take what really happens on a working day.</p>
<p>So the load plan is a different one from the test drive. The negative tests go out. Health and the echo go out. What remains is what customers do: sign in, basket, change, order.</p>
{jplan('apiload', 'Cart API under load: 10 users, 5 loops', LOAD, notes=[
    ('Login once per user', 'Once Only Controller. user${__threadNum} gives each thread its own name.'),
    ('POST cart', 'productId from ${__Random(1,6)}.'),
    ('Uniform Random Timer', '200 ms plus up to 300 ms random pause after each loop.')])}
<h3>Reading the result</h3>
<p>10 users, 5 rounds. Sign-in once each: 10. Basket, change and order each 50.</p>
<p>10 + 50 + 50 + 50 = 160</p>
<p>160 are there. Then the times: 21, 21, 21 ms, and 95% at 22. The sign-in with 25 and a maximum of 49. The shop is not impressed at all.</p>
<p>20.4 per second. Could it have been more? The pause is on average 350 ms per round, and the three requests take 63. So one round takes 413 ms, and one user makes 3 ÷ 0.413 = 7.3 requests per second. Ten users could make 73. But the ten came in slowly one after another, and each only had five rounds, so some had finished before the others had begun. If you want to know what ten users can do at the same time, you need longer than five rounds. You know this from the chapter on thread groups.</p>
<h3>Why sign in only once</h3>
<p>If the sign-in were in every round, there would be 50 and not 10. In many systems the sign-in is by far the most expensive request, since checking a password is slow on purpose, to make life difficult for burglars. People stay signed in on their telephone for weeks. So with 50 sign-ins you would have tested an app which nobody has.</p>
{deep('Rate limits and 429', '<p>Many public APIs allow only so many calls per minute per key, and answer 429 Too Many Requests above that. When you see 429 in a test, you found the limit, not a bug. Agree the limit with the team first, test with several keys if real users have their own, and treat 429 as a separate line in the report.</p>')}
<p>This box is about a number that you will meet with foreign interfaces: 429, &ldquo;too many requests&rdquo;. It is not an error but a speed limit. Talk to those who run it before you test, and count it separately in your report.</p>
''', kw=['API load', 'Once Only Controller', '__threadNum', '__Random', 'rate limit', '429'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>GET and POST with Content-Type and Body Data.</p>',
    '<p>All methods, bearer and Basic login, JSON Assertion, extractors between calls.</p>',
    '<p>Negative tests with Ignore Status, secrets from properties, login once per user, API mix under load.</p>',
    '<p>Contract based tests, rate limits, error budgets per endpoint, API tests in CI.</p>')}
{grow('Send a GET and check one JSON field.', 'Test create, update and delete of one cart.', 'Run a 10 user API mix with negative tests.')}
<h3>A second example: the night counter at the pharmacy</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>At night a pharmacy is locked. There is a small window with a drawer. You put in a prescription, the drawer goes in, the drawer comes out. The pharmacist, Mr Baptiste, has worked at this window for 20 years, and his successor, Leonie, is supposed to learn the job in one night.</p>
<p>&ldquo;There are only five things that people want here,&rdquo; he says. &ldquo;They ask what we have. They hand in a prescription. They change it. They say, actually twice as many. Or they take it back.&rdquo; Those are GET, POST, PUT, PATCH, DELETE.</p>
<p>&ldquo;And there are only a few answers. Here it is. I have made a note of it. That is not legible. I do not know you. You are not allowed to have that. We do not have that. And: come back later, there are too many of you.&rdquo;</p>
<p>On the first evening he practises with her. He is the customer, and he is horrible. He pushes in a shopping list. She has to say, &ldquo;This is not a prescription.&rdquo; He pushes in a prescription with the quantity &ldquo;a few&rdquo;. &ldquo;How many exactly?&rdquo; He takes the prescription of somebody else. He asks for something back that he already took back an hour ago. Leonie sweats. &ldquo;Why do you do only nonsense?&rdquo; &ldquo;The normal ones you can already do. At three in the morning it is the others who come.&rdquo; These were the negative tests.</p>
<p>Once she makes a serious mistake. He pushes in the slip with the name of a stranger, and she simply hands out the medicine. She had looked at whether the slip was filled in correctly. She had not looked at whether he was the person. &ldquo;200,&rdquo; he says drily. &ldquo;And yet wrong.&rdquo;</p>
<p>A man rings twice within a minute with the same prescription. The first time the drawer had jammed, and he did not know whether it had arrived. Leonie begins to pack it a second time. Mr Baptiste holds her arm. &ldquo;With a question you can answer twice. With an order you first look at whether it is already there.&rdquo; This is the last column of the table.</p>
<p>After a week she knows all the cases. Now he wants to know whether she can cope with the first night of the flu season. For this he does not send her shopping lists any more. He asks five friends to come with perfectly normal prescriptions, one after another, for an hour. It is not about nonsense but about pace. She manages 40. At the end she notices where the time goes: not with the medicines, but because each of them shows their health card anew with every single packet. &ldquo;Once per customer is enough,&rdquo; says Mr Baptiste.</p>
<h3>A wrong belief</h3>
<p>&ldquo;An API test is a small web test, only without pictures.&rdquo; It is more than that. With a web page the browser stops people from doing nonsense: the field only accepts digits, the button is grey. With an API nobody does. Anybody can put any slip whatever into the hatch. So half of a good API test consists of things that no page would ever send: a word in place of a number, a minus, somebody else&rsquo;s basket, no pass at all. If only the good cases are in your plan, you have tested the page once more and not the hatch.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take one thing from your life, for example a booking for a table in a restaurant. Write down its address and what the five words GET, POST, PUT, PATCH and DELETE would mean for it. Then think of five slips that should be refused, with the number that you expect for each.</p>
<p>After that take the plan from this chapter and add a test of your own: change the basket of somebody else. Sign in as asha, create a basket, sign in as ravi, and try to change it. Which number should come? Which one does come?</p>
{recap([
    '<b>REST</b>: one address per thing, GET reads, POST creates, PUT replaces, PATCH changes, DELETE removes.',
    '<b>JMeter</b>: HTTP Request with the method, Body Data with JSON, Content-Type from a Header Manager.',
    '<b>Login</b>: bearer token by extractor and header, Basic by the Authorization Manager, API keys from properties.',
    '<b>Check</b>: JSON Assertion on fields, Ignore Status plus exact code for negative tests.',
    '<b>Load</b>: log in once per user, then loop the API mix with pauses.'],
    'Data 2.3: databases with JDBC.')}
{files('Two tasks: pick the right status code, and build a Basic header.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which method creates a new thing?', ['GET', 'POST', 'DELETE', 'HEAD'], 1, 'POST.', 'It answers 201 Created.')
K.quiz('e', 'Where does the JSON go for a POST in JMeter?', ['Parameters tab', 'Body Data tab', 'The path', 'A CSV file'], 1, 'Body Data.', 'Raw JSON text.')
K.quiz('e', 'Which header tells the server the body is JSON?', ['Accept-Language', 'Content-Type: application/json', 'Cache-Control', 'Server'], 1, 'Content-Type.', 'Put it in an HTTP Header Manager.')
K.quiz('m', 'DELETE worked and has nothing to send back. Code?', ['200 always', '204 No Content', '404', '500'], 1, '204.', 'The real run checked it.')
K.quiz('m', 'Which element sends Basic login for every URL under a base address?', ['HTTP Header Manager', 'HTTP Authorization Manager', 'HTTP Cookie Manager', 'CSV Data Set'], 1, 'Authorization Manager.', 'Pre-emptive since 3.2 with HttpClient4.')
K.quiz('m', 'A negative test expects 400. What else must you tick so it passes?', ['Nothing', 'Ignore Status in the Response Assertion', 'Invert assertion', 'Follow redirects'], 1, 'Ignore Status.', 'Otherwise any 4xx is a failure.')
K.quiz('m', 'A JSON Assertion with path $.qty and no expected value checks', ['The value is 0', 'The path exists', 'Nothing', 'The code'], 1, 'Exists.', 'Tick Additionally assert value to compare.')
K.quiz('h', 'Put the bearer Header Manager under a Simple Controller. Effect?', ['All samplers get it', 'Only samplers inside that controller get it', 'None get it', 'It breaks the plan'], 1, 'Scope.', 'Like the Cart API controller in the real run.')
K.quiz('h', 'Fastest way to turn a browser request into a JMeter sampler?', ['Type it by hand', 'Copy as cURL, then Tools, Import from cURL', 'Record a video', 'Read the logs'], 1, 'cURL import.', 'Headers come along.')
K.quiz('h', 'An API answers 429 under load. Means?', ['A bug', 'A rate limit was reached', 'The token expired', 'Wrong JSON'], 1, 'Too many requests.', 'Agree limits before the test.')
K.quiz('x', 'Interview: how do you keep an API key out of a shared test plan?', ['Type it in the Header Manager', 'Pass it with -Japikey at run time and use ${__P(apikey)} in the header', 'Email it', 'Hard code it in Groovy'], 1, 'Properties.', 'The CI tool keeps the secret.')

K.calc('e', 'The API plan has 12 samplers, 1 user, 1 loop. Samples?', '12', 'One each.', ['12 samplers.', '&times; 1.', eq('12')], check=12)
K.calc('e', 'Three of them are negative tests. Positive tests?', '9', 'Subtract.', ['12 - 3.', '= 9.', eq('9')], check=9)
K.calc('m', 'Load plan: 10 users, 5 loops, 3 cart calls per loop plus 1 login per user. Samples?', '160', 'Loops plus logins.', ['10 &times; 5 &times; 3 = 150.', '+ 10 logins.', eq('160')], check=160)
K.calc('m', 'A rate limit of 600 calls per minute. Calls per second allowed?', '10', 'Divide.', ['600 / 60.', '= 10.', eq('10 per second')], check=10)
K.calc('h', '10 users, each loop takes 0.2 s of calls plus 0.35 s average pause. Loops per second?', '18.18', 'Users over loop time.', ['Loop time 0.55 s.', '10 / 0.55.', eq('about 18.18 loops per second')], check=18.18)
K.calc('h', 'Same, 3 calls per loop. Calls per second?', '54.55', 'Times 3.', ['18.18 &times; 3.', '= 54.55.', eq('about 54.55 calls per second')], check=54.55)

K.assign('code', 'e', 'The right status code',
         '<p>Write <code>expected_code(method, ok)</code>. For a successful call (ok is True) return 200 for GET, PUT and PATCH, 201 for POST and 204 for DELETE. When ok is False return 400.</p>',
         '''
def expected_code(method, ok):
    # your code here
    pass
''', [('expected_code("POST", True)', 201), ('expected_code("DELETE", True)', 204), ('expected_code("PUT", False)', 400)],
         '''
def expected_code(method, ok):
    if not ok:
        return 400
    return {"POST": 201, "DELETE": 204}.get(method, 200)
''', 'A small table.', '<p>The same table your assertions use.</p>')
K.assign('basic', 'm', 'A Basic header',
         '<p>Write <code>basic_header(user, password)</code>. Return the text <code>Basic </code> followed by the base64 of <code>user:password</code>.</p>',
         '''
import base64

def basic_header(user, password):
    # your code here
    pass
''', [('basic_header("admin", "secret")', 'Basic YWRtaW46c2VjcmV0'), ('basic_header("a", "b")', 'Basic YTpi')],
         '''
import base64

def basic_header(user, password):
    return "Basic " + base64.b64encode(f"{user}:{password}".encode()).decode()
''', 'Join, encode, prefix.', '<p>Base64 is not encryption. Basic login is safe only over HTTPS.</p>')

K.must('REST', 'GET read, POST create (201), PUT replace, PATCH change, DELETE remove (204). Codes 400, 401, 403, 404, 405, 429, 5xx.')
K.must('Build', 'HTTP Request with method, Body Data JSON, Content-Type from a Header Manager, Import from cURL.')
K.must('Login', 'Bearer by extractor and header, Basic by Authorization Manager (pre-emptive), API key from properties.')
K.must('Check', 'JSON Assertion path and value, Ignore Status for negative tests, Header Manager scope by controller.')
K.must('Load', 'Login once per user, API mix in a loop with pauses, watch for 429 rate limits.')

T = K.topic(
    slug='jm-api', topic='jm-api', step=(2, 'Scripting and other protocols', 'jm-d2', 'Script with Groovy, test REST APIs with JSON and auth, and test a database with JDBC.', 'Data and scripting'),
    title='REST API testing with JSON', short='REST APIs', badge='2.2', minutes=45,
    lead='REST methods and status codes, Body Data and headers, bearer, Basic and API key logins, JSON Assertions and negative tests, Import from cURL, and an API mix under load, with real runs.',
    desc='JMeter REST API testing, GET POST PUT PATCH DELETE, status codes, Body Data, Content-Type, HTTP Header Manager, HTTP Authorization Manager, Basic auth, bearer token, API key, JSON Assertion, Ignore Status, negative test, Import from cURL, rate limit 429',
    summary='Test REST APIs with every method, login type and JSON check, then put them under load.',
    keywords=['REST API', 'JSON Assertion', 'bearer token', 'Basic auth', 'negative test'],
    recap='<p>Build each call with the right method, body and headers, prove it with JSON and status checks including negative tests, then load it the way real apps use it.</p>',
    added='2026-12-03')
