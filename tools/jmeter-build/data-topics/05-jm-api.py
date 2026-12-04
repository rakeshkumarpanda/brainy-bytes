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
{talk('Apps on your phone talk to servers through APIs. When a food delivery app shows your order status, it calls an address like slash api slash orders slash 42 and gets back a small JSON text. REST is the most common style: every thing has an address, and the HTTP method says what to do with it. GET reads, POST creates, PUT replaces, PATCH changes a part, and DELETE removes. The answer code says what happened. Testing an API with JMeter is simpler than testing a web page, because there is no HTML and no embedded files, only clean requests and JSON. In the animation, build one call to the cart API and decide which status your assertion expects.')}
{viz('jmapi')}
{table(['Method', 'Meaning', 'Typical answer', 'Safe to repeat'], [
    ['GET', 'Read', '200 with JSON', 'Yes'],
    ['POST', 'Create something new', '201 Created with the new id', 'No, it creates again'],
    ['PUT', 'Replace the whole thing', '200 or 204', 'Yes, same result again'],
    ['PATCH', 'Change part of it', '200 or 204', 'Depends on the API'],
    ['DELETE', 'Remove it', '204 No Content', 'Yes, it stays gone']])}
{table(['Code', 'Means'], [
    ['200 OK', 'Done, here is the answer'], ['201 Created', 'A new thing was made'], ['204 No Content', 'Done, nothing to send back'],
    ['400 Bad Request', 'Your input is wrong'], ['401 Unauthorized', 'Login missing or wrong'], ['403 Forbidden', 'Logged in, but not allowed'],
    ['404 Not Found', 'No such thing'], ['405 Method Not Allowed', 'That method does not work here'], ['429 Too Many Requests', 'Slow down, a rate limit hit'],
    ['500 and 503', 'The server failed or is overloaded']])}
{run('rest')}
''', kw=['REST', 'API', 'GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'status code', 'idempotent'])

K.lesson('build', 'Build an API request in JMeter', f'''
{talk('An API call is an HTTP Request sampler with three changes. Choose the method. Put the JSON in the Body Data tab instead of Parameters. And send the header Content-Type application slash json, from an HTTP Header Manager. Put the shared headers at the top of the plan, so every request gets them, and put the token header inside a Simple Controller around only the calls that need it. Query parameters, like q equals o for a search, can go in the Parameters tab of a GET, and JMeter adds them to the address.')}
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
{note('Have a working curl command from the developers or from the browser (right click a request in the Network tab, Copy as cURL). In JMeter choose <b>Tools, Import from cURL</b>, paste it and press Create Test Plan. JMeter builds the HTTP Request and the headers for you.', 'tip')}
''', kw=['Body Data', 'Content-Type', 'HTTP Header Manager', 'Import from cURL', 'query parameters'])

K.lesson('auth', 'Logins for APIs: bearer, Basic and API keys', f'''
{talk('APIs check who you are in three common ways. A bearer token comes from a login call: catch it with a JSON Extractor and send Authorization Bearer token in a Header Manager. Basic login sends user and password, base64 encoded, in every call: use the HTTP Authorization Manager with a base URL, and JMeter adds the header itself. Since JMeter 3.2 it sends Basic pre-emptively, without waiting for a 401 first. An API key is a fixed secret in a header like X API Key: put it in a Header Manager and read it from a property, never type it into the plan.')}
{cfg('HTTP Authorization Manager row', [
    ('Base URL', 'http://localhost:8080/api/admin', 'Every request whose URL starts with this gets the login'),
    ('Username', 'admin', 'Use ${user} for a different login per thread'),
    ('Password', 'secret', 'Stored as plain text in the jmx file'),
    ('Mechanism', 'BASIC', 'Or DIGEST, or KERBEROS')])}
{run('basic')}
{table(['Kind', 'JMeter element', 'Header sent'], [
    ['Bearer token (JWT, OAuth)', 'JSON Extractor plus HTTP Header Manager', '<code>Authorization: Bearer ${token}</code>'],
    ['Basic', 'HTTP Authorization Manager', '<code>Authorization: Basic YWRtaW46c2VjcmV0</code>'],
    ['API key', 'HTTP Header Manager', '<code>X-API-Key: ${__P(apikey)}</code>'],
    ['OAuth 2 client credentials', 'HTTP Request to the token URL, then a JSON Extractor', '<code>Authorization: Bearer ${access_token}</code>']])}
{gotcha('Never commit real passwords or keys in the jmx file. Pass them at run time with -Japikey=... and read them with ${__P(apikey)}, or from an environment variable with ${__env(API_KEY)} from the Custom Functions plugin.')}
''', kw=['bearer token', 'Basic auth', 'HTTP Authorization Manager', 'pre-emptive', 'API key', 'OAuth'])

K.lesson('real', 'A real run: a full API test', f'''
{talk('This plan tests the shop API from end to end. It checks health, searches with a query parameter, logs in, and tries a wrong password on purpose. Inside a Simple Controller with the bearer header it creates a cart, replaces the quantity with PUT, sends a bad PATCH, reads the cart, deletes it and checks it is gone. Then it calls an admin page with Basic login from the Authorization Manager, and posts to the echo page with an API key header. Three tests expect an error code: they use Ignore Status so that the right error counts as a pass.')}
{jplan('api', 'Brainy Shop API tests', API, notes=[
    ('GET search', 'Parameter q=o goes into the address. The JSON Assertion finds Notebook in the list.'),
    ('POST login wrong password', 'Negative test. Expect 401 with Ignore Status ticked.'),
    ('Cart API (bearer token)', 'The Header Manager inside this controller adds the token only to these calls.'),
    ('PATCH cart qty two', 'Negative test. qty as text gives 400.'),
    ('DELETE cart', '204 No Content. Then GET deleted cart expects 404.'),
    ('GET admin stats (Basic auth)', 'The Authorization Manager adds Basic login for every URL under /api/admin.'),
    ('POST echo with API key', 'The echo page sends back the headers it got, so the assertion can see X-API-Key.')])}
''', kw=['negative test', 'Ignore Status', 'JSON Assertion', 'end to end API test'])

K.lesson('assert', 'Checking JSON answers well', f'''
{talk('A 200 code is not enough for an API. The JSON Assertion reads a JSON path and can compare the value. Without a value it only checks that the path exists. For a list, it passes when any item matches. Since JMeter 5.5 it fails when a path like dollar star name finds an empty list and no value is set, which catches empty search results. For a negative test, tick Ignore Status in a Response Assertion, so JMeter does not mark the sample red only because the code is 400 or above, then check the exact code you expect.')}
{cfg('JSON Assertion fields', [
    ('Assert JSON Path exists', '$.qty', 'Jayway JsonPath syntax, like the JSON Extractor'),
    ('Additionally assert value', 'ticked', 'Compare the value too'),
    ('Match as regular expression', 'unticked', 'Ticked: the expected value is a regex'),
    ('Expected Value', '3', 'Numbers are compared as text'),
    ('Expect null', 'unticked', 'Ticked: the value must be null'),
    ('Invert assertion', 'unticked', 'Ticked: fail when it matches')])}
{table(['Check', 'Element', 'Setting'], [
    ['Field has a value', 'JSON Assertion', 'Path <code>$.status</code>, value <code>PLACED</code>'],
    ['Field exists', 'JSON Assertion', 'Path only, no value'],
    ['Exact error code', 'Response Assertion', 'Response Code, Equals, 400, Ignore Status ticked'],
    ['Fast enough', 'Duration Assertion', '500 ms'],
    ['Whole answer shape', 'JSR223 Assertion', 'Groovy with JsonSlurper, or a JSON schema plugin']])}
{see('jmeter', 'jm-groovy', 'Custom checks in Groovy', 'Data 2.1: JSR223 Assertion with AssertionResult.')}
''', kw=['JSON Assertion', 'expected value', 'Ignore Status', 'indefinite path', 'negative test'])

K.lesson('load', 'From one call to load: an API mix', f'''
{talk('Once every call works for one user, turn it into load. Ten shoppers log in once each with a Once Only Controller, then loop five times: create a cart with a random product, change it with PUT, and place an order, with a short random pause. Log in once per user, not every loop, because real app users stay logged in. The real run below shows the timing of each call under this small load.')}
{jplan('apiload', 'Cart API under load: 10 users, 5 loops', LOAD, notes=[
    ('Login once per user', 'Once Only Controller. user${__threadNum} gives each thread its own name.'),
    ('POST cart', 'productId from ${__Random(1,6)}.'),
    ('Uniform Random Timer', '200 ms plus up to 300 ms random pause after each loop.')])}
{deep('Rate limits and 429', '<p>Many public APIs allow only so many calls per minute per key, and answer 429 Too Many Requests above that. When you see 429 in a test, you found the limit, not a bug. Agree the limit with the team first, test with several keys if real users have their own, and treat 429 as a separate line in the report.</p>')}
''', kw=['API load', 'Once Only Controller', '__threadNum', '__Random', 'rate limit', '429'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner sends one GET and reads the JSON. A student builds POST, PUT and DELETE calls with headers, tokens and JSON assertions. A professional adds negative tests, keeps secrets out of the plan, and models logins the way real apps use them. An expert builds API tests from the API contract, runs them in pipelines, and knows the rate limits and the error budget of every endpoint.')}
{ladder(
    '<p>GET and POST with Content-Type and Body Data.</p>',
    '<p>All methods, bearer and Basic login, JSON Assertion, extractors between calls.</p>',
    '<p>Negative tests with Ignore Status, secrets from properties, login once per user, API mix under load.</p>',
    '<p>Contract based tests, rate limits, error budgets per endpoint, API tests in CI.</p>')}
{grow('Send a GET and check one JSON field.', 'Test create, update and delete of one cart.', 'Run a 10 user API mix with negative tests.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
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
