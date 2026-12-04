# Data 1.3: correlation. Facts from the JMeter 5.6.3 user manual (component reference for the extractors, HTTP Cookie
# Manager and HTTP Header Manager), the JMeter wiki on dynamic values, and the Brainy Shop rules in app/shop.py (csrf
# used once, SESSION cookie, bearer token, cartId). Both plans ran for real against the practice shop.
from cvkit import Kit, ladder, note, deep, table, viz, eq, steps
from coreaikit import recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see, jplan, term, cfg, gotcha, show
import jmx as J

chapter('jm-correlation')
K = Kit()

K.code('spot', r'''
# Find dynamic values: compare two recordings of the same steps and list the values that changed
first  = {"csrf": "9f3a61c0e2b4d785", "username": "asha", "token": "5be1c0a4", "cartId": "C1a2b3c4d", "productId": "1"}
second = {"csrf": "07d2e9b6a1c34f50", "username": "asha", "token": "e90c7d12", "cartId": "C9f8e7d6c", "productId": "1"}
for name in first:
    same = first[name] == second[name]
    print(f"{name:10} {'same, can stay fixed' if same else 'CHANGED, correlate it'}")
''')

K.code('flow', r'''
# Correlation in plain Python: every request uses the value the previous answer gave
import json, secrets
server_csrf = secrets.token_hex(8)                      # the server makes a new csrf for every login page
page = f'<input type="hidden" name="csrf" value="{server_csrf}">'
csrf = page.split('value="')[1].split('"')[0]          # like a Boundary Extractor
print("login with csrf", csrf, "accepted:", csrf == server_csrf)
login = json.loads('{"token": "' + secrets.token_hex(16) + '", "expiresIn": 3600}')
token = login["token"]                                  # like a JSON Extractor with $.token
headers = {"Authorization": "Bearer " + token}
print("next call sends", headers["Authorization"][:15] + "...")
''')

OLD_CSRF, OLD_TOKEN, OLD_CART = '9f3a61c0e2b4d785', '5be1c0a4d3f2e1b0a9c8d7e6f5a4b3c2', 'C1a2b3c4d'
JSON = J.headers([('Content-Type', 'application/json')], name='JSON header')

RAW = J.plan('Replay without correlation', [
    J.defaults('localhost', 8080),
    J.cookies(),
    J.group('Recorded shopper', 1, loops=1, kids=[
        J.http('Login page', '/login'),
        J.http('Send login form', '/login', method='POST',
               params=[('username', 'asha'), ('password', 'secret'), ('csrf', OLD_CSRF)],
               kids=[J.assert_text('Welcome', name='Says Welcome')]),
        J.http('My account', '/account', kids=[J.assert_text('Hello', name='Says Hello')]),
        J.http('Add to cart', '/api/cart', method='POST', body='{"productId": 1, "qty": 2}', kids=[
            J.headers([('Content-Type', 'application/json'), ('Authorization', 'Bearer ' + OLD_TOKEN)], name='Recorded headers'),
            J.assert_code(201)]),
        J.http('Place order', '/api/orders', method='POST', body='{"cartId": "' + OLD_CART + '"}', kids=[
            J.headers([('Content-Type', 'application/json'), ('Authorization', 'Bearer ' + OLD_TOKEN)], name='Recorded headers'),
            J.assert_text('PLACED', name='Order placed')])])])

SHOW = '''log.info(ctx.getThreadNum() + " csrf=" + vars.get("csrf") + " token=" + vars.get("token").substring(0, 8) + "... cart=" + vars.get("cartId") + " order=" + vars.get("orderId"))'''

FIXED = J.plan('Replay with correlation', [
    J.defaults('localhost', 8080),
    J.cookies(),
    J.group('Correlated shopper', 2, ramp=1, loops=2, kids=[
        J.transaction('Web login', [
            J.http('Login page', '/login', kids=[J.regex_extract('csrf', 'name="csrf" value="([0-9a-f]+)"', name='Catch csrf')]),
            J.http('Send login form', '/login', method='POST',
                   params=[('username', 'asha'), ('password', 'secret'), ('csrf', '${csrf}')],
                   kids=[J.assert_text('Welcome', name='Says Welcome')]),
            J.http('My account', '/account', kids=[J.assert_text('Hello', name='Says Hello')])]),
        J.transaction('API checkout', [
            J.http('API login', '/api/login', method='POST', body='{"username": "asha", "password": "secret"}', kids=[
                JSON, J.json_extract('token', '$.token', name='Catch token')]),
            J.http('Add to cart', '/api/cart', method='POST', body='{"productId": 1, "qty": 2}', kids=[
                J.headers([('Content-Type', 'application/json'), ('Authorization', 'Bearer ${token}')], name='Bearer header'),
                J.assert_code(201), J.json_extract('cartId', '$.cartId', name='Catch cartId')]),
            J.http('Place order', '/api/orders', method='POST', body='{"cartId": "${cartId}"}', kids=[
                J.headers([('Content-Type', 'application/json'), ('Authorization', 'Bearer ${token}')], name='Bearer header'),
                J.assert_text('PLACED', name='Order placed'), J.json_extract('orderId', '$.orderId', name='Catch orderId')])]),
        J.jsr_sampler('Show values', SHOW)])])

K.lesson('why', 'What correlation means', f'''
{talk('Many web sites hand out a fresh value on every visit: a hidden csrf token in a form, a session cookie, a login token, a cart number, an order number. A recorded script keeps the old value it saw on the day you recorded. When you replay it, the server says it does not know that value, and the request fails with 403, 401 or 400. Correlation means catching the fresh value from one answer and sending it back in the next request, the same way a real browser does. In the animation, switch each value between correlated and old, and watch which step fails.')}
{viz('jmcorr')}
{table(['Dynamic value', 'Where it appears', 'How JMeter carries it'], [
    ['csrf token', 'Hidden input in the login form', 'Regular Expression or Boundary Extractor, then <code>${csrf}</code> in the form'],
    ['Session cookie', 'Set-Cookie header of the login answer', 'HTTP Cookie Manager, automatically'],
    ['Bearer token', 'JSON body of the login API', 'JSON Extractor <code>$.token</code>, then a Header Manager'],
    ['Cart or order id', 'JSON body of the create call', 'JSON Extractor <code>$.cartId</code>, then the next body'],
    ['ViewState, nonce, timestamps', 'Hidden fields, URLs', 'Extractor, or a function like <code>${__time()}</code>']])}
{note('Think of a cinema ticket. The ticket number printed today does not open the door tomorrow. Your script must collect a new ticket every time, the same way every visitor does.', 'tip')}
''', kw=['correlation', 'dynamic value', 'csrf', 'session', 'bearer token', 'replay'])

K.lesson('spot', 'Find what needs correlation', f'''
{talk('The trick is to find every value that changes. Record the same journey twice, or run it twice in a browser with developer tools open, and compare the requests. Anything that is different and was not typed by you is dynamic. Then search the answers that came before that request to find where the value first appears. That answer is where your extractor goes.')}
{run('spot')}
{steps('Find and fix one dynamic value', [
    'Replay the recorded script with one thread and View Results Tree. Look for the first red sample.',
    'Open its Request tab. Find the value that looks random, like a long hex string.',
    'Search earlier responses for that value. In View Results Tree choose <b>Search</b> at the top, type the start of the value, and tick Response data.',
    'Add an extractor as a child of the sampler whose response has it. Test the expression with the testers.',
    'Replace the hard coded value in the later request with <code>${name}</code>.',
    'Replay again. Repeat until every sample is green and every assertion passes.'])}
{gotcha('A green sample is not proof. A login with a wrong csrf may answer 200 with an error page. Add a Response Assertion for text only a logged in user sees, like Welcome.')}
''', kw=['find dynamic values', 'compare recordings', 'search response', 'View Results Tree search'])

K.lesson('fail', 'Real run: the recorded script fails', f'''
{talk('This is a recorded shopper replayed exactly as recorded, with the old csrf, the old token and the old cart number written into the requests. The login page itself works because it needs nothing. The form login fails with 403 because the csrf was already used. The account page redirects to login because there is no session. The cart and order calls fail with 401 because the old token is not known. Every red line here is a correlation problem, not a server problem.')}
{jplan('corr-raw', 'Replay without correlation', RAW, notes=[
    ('Send login form', f'csrf is the recorded value {OLD_CSRF}. The shop accepts each csrf once, so it answers 403.'),
    ('My account', 'No SESSION cookie, so the shop redirects to /login and the text Hello is missing.'),
    ('Add to cart', 'The recorded bearer token is unknown today, so the shop answers 401.'),
    ('Place order', 'Old token and old cartId, so 401 again.')], expect_fail=True)}
{note('The table shows My account-0 and My account-1. Those are the two halves of the redirect: -0 is the 302 answer from /account and -1 is the login page it led to. Both are green, but the parent My account fails because the text Hello is missing. This is why the error rate is 4 failed rows out of 7.', 'tip')}
''', kw=['replay failure', '403', '401', 'hard coded value'])

K.lesson('fix', 'Real run: the correlated script passes', f'''
{talk('Now the same journey with correlation. The login page goes through a regex extractor that saves the fresh csrf. The form sends dollar csrf. The HTTP Cookie Manager stores the SESSION cookie by itself, so the account page works with no extra step. On the API side, a JSON extractor saves the token, a Header Manager sends Bearer dollar token, the cart answer gives cartId, and the order call sends it. Two users ran two loops each, and every user got its own values because variables belong to one thread.')}
{jplan('corr-fixed', 'Replay with correlation', FIXED, notes=[
    ('Login page', 'Catch csrf with name="csrf" value="([0-9a-f]+)".'),
    ('Send login form', 'Sends csrf=${csrf}. Assertion checks Welcome.'),
    ('My account', 'The Cookie Manager sends SESSION. Assertion checks Hello.'),
    ('API login', 'JSON Extractor $.token.'),
    ('Add to cart', 'Header Authorization: Bearer ${token}. Saves $.cartId.'),
    ('Place order', 'Body uses ${cartId}. Assertion checks PLACED and saves $.orderId.'),
    ('Show values', 'Logs each thread and its own values.')])}
{show('Show values (JSR223 Sampler, Groovy)', SHOW, lang='groovy')}
{run('flow')}
''', kw=['regex csrf', 'JSON token', 'Bearer header', 'Cookie Manager', 'cartId', 'orderId'])

K.lesson('cfg', 'The config pieces in detail', f'''
{talk('Three elements do most of the work. The HTTP Cookie Manager keeps cookies per thread, exactly like a browser, so never correlate a session cookie by hand. The HTTP Header Manager sends the bearer token, and if you place it under one sampler it is used only by that sampler. The extractor lives under the sampler whose answer holds the value. Put one Cookie Manager at the plan or thread group level, and tick clear cookies each iteration when each loop should be a new visitor.')}
{cfg('HTTP Cookie Manager', [
    ('Clear cookies each iteration', 'ticked', 'Each loop starts as a new visitor with no cookies'),
    ('Cookie Policy', 'standard', 'The default since JMeter 3.0. Fits almost every site'),
    ('User-Defined Cookies', 'empty', 'Only for cookies the browser gets from JavaScript, not from the server')])}
{cfg('HTTP Header Manager for the API', [
    ('Content-Type', 'application/json', 'The body is JSON'),
    ('Authorization', 'Bearer ${token}', 'Built from the variable the JSON Extractor saved')])}
{cfg('Send login form parameters', [
    ('username', 'asha', 'Or ${username} from a CSV file'),
    ('password', 'secret', 'Practice shop password'),
    ('csrf', '${csrf}', 'Fresh value from the Regular Expression Extractor')])}
{note('If a token expires, for example after expiresIn seconds, log in again inside the loop, or use an If Controller that calls the login API when the token is older than its life. A run longer than one hour with a token that lives one hour will start failing in the middle.', 'warn')}
''', kw=['HTTP Cookie Manager', 'clear each iteration', 'HTTP Header Manager', 'Authorization Bearer', 'token expiry'])

K.lesson('pro', 'Harder cases', f'''
{talk('Some values are not in the answer text at all. A value may be made by JavaScript in the browser, like a hash of the time. Then you rebuild it with a JSR223 PreProcessor in Groovy. Some values sit in a redirect Location header, so set Field to check to Response Headers. Some come URL encoded, so decode them with the function __urldecode. Some sites send a different token per form on the same page, so name your extractors carefully and keep each one under its own sampler.')}
{table(['Case', 'What to do'], [
    ['Value in a header like Location', 'Regex Extractor with Field to check Response Headers'],
    ['Value is URL encoded, like %2F', '<code>${__urldecode(${val})}</code> or Body (unescaped)'],
    ['Value made by JavaScript', 'JSR223 PreProcessor in Groovy that computes it'],
    ['ASP.NET __VIEWSTATE and __EVENTVALIDATION', 'Regex or CSS Extractor on the hidden inputs of every page with a form'],
    ['OAuth access token', 'Call the token endpoint once per thread with a Once Only Controller, extract $.access_token'],
    ['Value needed by all threads', 'Save it with <code>props.put</code> in a setUp Thread Group, read it with <code>${__P(name)}</code>']])}
{deep('Why not just switch off the csrf check on the test server', '<p>It is tempting, and some teams do it. But then you no longer test the real system: the csrf code, the session store and the token checks are part of the work the server does under load. Correlate instead, and only disable checks when the team agrees and writes it down.</p>')}
{see('jmeter', 'jm-groovy', 'Groovy for the hard cases', 'Data 2.1: JSR223 scripting with vars, props, prev and ctx.')}
''', kw=['header extraction', 'urldecode', 'JSR223 PreProcessor', 'ViewState', 'OAuth', 'setUp thread group'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner replays a recording and wonders why it fails. A student spots the dynamic values and catches them with extractors. A professional adds an assertion after every correlated step and handles cookies, tokens and ids for every thread. An expert plans for expiry, rare cases like redirects and encoded values, and keeps the correlation rules in reusable modules.')}
{ladder(
    '<p>Know that recorded values go stale.</p>',
    '<p>Extract csrf, token and ids, send them back with ${name}, let the Cookie Manager handle sessions.</p>',
    '<p>An assertion after each correlated step, per thread values, Header Manager scoped to its samplers.</p>',
    '<p>Token refresh, header and encoded values, JSR223 for values built by JavaScript, shared modules.</p>')}
{grow('Fix the csrf of a recorded login.', 'Carry token, cartId and orderId through a checkout.', 'Refresh the token when it expires.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Correlation</b> catches a fresh value from one answer and sends it in the next request.',
    '<b>Find</b> dynamic values by comparing two recordings and searching earlier answers.',
    '<b>csrf</b>: regex extractor, then ${csrf}. <b>Token</b>: $.token, then Bearer ${token}. <b>Ids</b>: $.cartId.',
    '<b>Cookies</b> are handled by the HTTP Cookie Manager.',
    '<b>Assert</b> after each step, since a wrong value can still answer 200.'],
    'Data 2.1: Groovy scripting.')}
{files('Two tasks: find the changing values and build the next request.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Correlation means', ['Adding more users', 'Catching a fresh value from an answer and sending it in a later request', 'Comparing two reports', 'Using a timer'], 1, 'Carry values.', 'Like a browser does.')
K.quiz('e', 'A replayed login fails with 403 Invalid csrf token. Why?', ['The server is down', 'The recorded csrf was already used and is unknown now', 'Too many users', 'No timer'], 1, 'Stale value.', 'Extract the new csrf.')
K.quiz('e', 'Which element handles the session cookie for you?', ['HTTP Header Manager', 'HTTP Cookie Manager', 'CSV Data Set Config', 'Debug Sampler'], 1, 'Cookies.', 'One per plan or thread group.')
K.quiz('m', 'The bearer token from $.token is sent how?', ['As a cookie', 'Authorization: Bearer ${token} in an HTTP Header Manager', 'In the URL', 'In a CSV file'], 1, 'Header.', 'Under the API samplers.')
K.quiz('m', 'Best first step to find dynamic values?', ['Add 100 threads', 'Record or run the journey twice and compare the requests', 'Read the source code', 'Delete the cookies'], 1, 'Compare.', 'What changed is dynamic.')
K.quiz('m', 'Where should the csrf extractor live?', ['Under the test plan', 'As a child of the login page sampler whose answer holds the csrf', 'Under the form POST', 'In a listener'], 1, 'Under its sampler.', 'Extractors read their own sampler.')
K.quiz('m', 'Two threads run the correlated plan. Do they share csrf?', ['Yes, always', 'No, variables belong to one thread', 'Only on loop 2', 'Only with a CSV'], 1, 'Per thread.', 'Use props to share.')
K.quiz('h', 'A login with a stale csrf answers 200 with an error page. How do you notice?', ['You cannot', 'A Response Assertion for text only a logged in user sees, like Welcome', 'A longer timer', 'More threads'], 1, 'Assert.', 'Status 200 is not proof.')
K.quiz('h', 'A token lives 3600 seconds and the soak test runs 4 hours. Plan?', ['Nothing', 'Log in again in the loop or refresh the token before it expires', 'Raise the ramp up', 'Use a bigger heap'], 1, 'Expiry.', 'Otherwise errors start after one hour.')
K.quiz('h', 'The value is only in the Location header of a redirect. Extractor setting?', ['Body', 'Field to check: Response Headers', 'URL of the next page only', 'Response Code'], 1, 'Headers.', 'Or turn off follow redirects to see it.')
K.quiz('x', 'Interview: walk through correlating a recorded checkout.', ['Remove failing samplers', 'Replay with one thread, find each stale value, add an extractor under the answer that first holds it, replace the hard coded value with ${var}, add assertions, repeat until green', 'Increase timeouts', 'Disable csrf checks'], 1, 'Find, extract, replace, assert.', 'The real run did csrf, token, cartId and orderId.')

K.calc('e', 'A journey has csrf, token, cartId and orderId. Extractors needed?', '4', 'One per value.', ['csrf, token, cartId, orderId.', 'Cookies are automatic.', eq('4 extractors')], check=4)
K.calc('e', '2 users, 2 loops, 1 csrf per loop. Fresh csrf values used?', '4', 'Multiply.', ['2 &times; 2.', 'Each login gets a new one.', eq('4')], check=4)
K.calc('m', 'Correlated plan: 7 samplers and 2 Transaction Controllers per loop, 2 users, 2 loops. Rows in results.jtl?', '36', 'Transactions write a row too.', ['7 + 2 = 9 rows per loop.', '9 &times; 2 &times; 2.', eq('36 rows, as in the real run')], check=36)
K.calc('m', 'The real replay wrote 7 rows (the redirect added My account-0 and -1) and 4 failed. Error percent?', '57.14', 'Failed over total.', ['4 / 7 = 0.5714.', '&times; 100.', eq('57.14%')], check=57.14)
K.calc('h', 'Token lives 3600 s. A loop takes 45 s. Loops per token before expiry?', '80', 'Divide.', ['3600 / 45.', '= 80.', eq('refresh every 80 loops or less')], check=80)
K.calc('h', '200 users each log in once per 45 s loop. Logins per second?', '4.44', 'Users over loop time.', ['200 / 45.', '= 4.444.', eq('about 4.44 logins per second')], check=4.44)

K.assign('diff', 'e', 'Find the dynamic values',
         '<p>Write <code>dynamic(first, second)</code>. Both are dictionaries of request values from two recordings. Return a sorted list of the names whose values differ.</p>',
         '''
def dynamic(first, second):
    # your code here
    pass
''', [('dynamic({"csrf": "a1", "user": "asha"}, {"csrf": "b2", "user": "asha"})', ['csrf']), ('dynamic({"x": 1}, {"x": 1})', [])],
         '''
def dynamic(first, second):
    return sorted(k for k in first if first[k] != second.get(k))
''', 'Compare value by value.', '<p>Every name in this list needs an extractor.</p>')
K.assign('next', 'm', 'Build the next request',
         '<p>Write <code>order_request(login_json, cart_json)</code>. Both are JSON strings. Read token from the login answer and cartId from the cart answer. Return a dictionary with keys <code>header</code> set to <code>"Bearer " + token</code> and <code>body</code> set to a dictionary with the cartId.</p>',
         '''
import json

def order_request(login_json, cart_json):
    # your code here
    pass
''', [('order_request(\'{"token": "t1"}\', \'{"cartId": "C9"}\')', {'header': 'Bearer t1', 'body': {'cartId': 'C9'}})],
         '''
import json

def order_request(login_json, cart_json):
    token = json.loads(login_json)["token"]
    cart = json.loads(cart_json)["cartId"]
    return {"header": "Bearer " + token, "body": {"cartId": cart}}
''', 'Extract two values, then build.', '<p>The same work two JSON Extractors and a Header Manager do.</p>')

K.must('Idea', 'Correlation catches a fresh value from one answer and sends it back in a later request.')
K.must('Find', 'Compare two recordings, search earlier answers, extractor under the sampler that first holds the value.')
K.must('Common values', 'csrf with a regex, token with $.token and Bearer header, ids with JSON paths, cookies by the Cookie Manager.')
K.must('Proof', 'An assertion after each correlated step. A wrong value can still answer 200.')
K.must('Hard cases', 'Header values, URL encoded values, JavaScript made values with JSR223, token expiry and refresh.')

T = K.topic(
    slug='jm-correlation', topic='jm-correlation', step=(1, 'Test data and extraction', 'jm-d1', 'Feed each user its own data, catch values from responses and handle dynamic tokens.', 'Data and scripting'),
    title='Correlation: carry fresh values', short='Correlation', badge='1.3', minutes=40,
    lead='Why recorded scripts fail on replay, how to find dynamic values, and how to carry csrf tokens, session cookies, bearer tokens and ids from answer to request, with two real runs.',
    desc='JMeter correlation, dynamic values, csrf token, session cookie, HTTP Cookie Manager, bearer token, HTTP Header Manager, JSON Extractor, Regular Expression Extractor, replay failure, token expiry, ViewState, OAuth',
    summary='Catch fresh values from answers and send them back so a recorded journey works again.',
    keywords=['correlation', 'csrf', 'bearer token', 'Cookie Manager', 'dynamic value'],
    recap='<p>Every value the server makes fresh must be caught and sent back. Find them by comparing, catch them with extractors, carry cookies with the Cookie Manager, and prove each step with an assertion.</p>',
    added='2026-12-03')
