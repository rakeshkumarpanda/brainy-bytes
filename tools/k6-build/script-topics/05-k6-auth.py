# Metrics, data and auth 6.3: correlation and authentication. Facts from the Grafana k6 documentation
# (examples/correlation-and-dynamic-data: extracting from JSON, from HTML forms with res.html().find() and
# res.submitForm(), and with regular expressions; using-k6/cookies: k6 keeps cookies per VU automatically, clears them
# between iterations, http.cookieJar(); javascript-api/k6-http/params auth for basic, digest and NTLM; HTTP redirects
# followed up to maxRedirects 10), checked December 2026. Every run is a real k6 v2.4.0 run against Bytes Cafe.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, challenge

K = Kit()

K.lesson('what', 'What correlation means', f'''
{talk('At a busy bakery you take a number from the machine, say 47, and when 47 is called you show it to get served. The number is different for every visit. If you came back tomorrow with yesterday’s ticket, nobody would serve you. Web apps work the same way. The server hands out values such as session ids, csrf tokens and order ids, and expects them back on the next request. Correlation means catching such a value from one response and sending it in the next request. Scripts recorded in a browser contain yesterday’s ticket, and fail until you correlate them.')}
{viz('k6corr')}
{table(['Dynamic value', 'Where it appears', 'How k6 gets it'], [
    ['Token in a JSON API', 'Response body, for example {"token": "..."}', '<code>res.json(&#39;token&#39;)</code>'],
    ['csrf token in a form', 'A hidden input in the HTML', '<code>res.html().find(&#39;input[name=csrf]&#39;).attr(&#39;value&#39;)</code> or <code>res.submitForm()</code>'],
    ['Session cookie', 'Set-Cookie header', 'Nothing to do: k6 keeps cookies per VU automatically'],
    ['New order id', 'Body or Location header', '<code>res.json(&#39;id&#39;)</code> or <code>res.headers.Location</code>'],
    ['Anything else in text', 'Body', 'A regular expression, <code>res.body.match(/id=(\\w+)/)[1]</code>']])}
''', kw=['correlation', 'dynamic data', 'csrf token', 'session id', 'recorded scripts fail', 'extract values'])

K.lesson('fail', 'What goes wrong without correlation', f'''
{talk('Here is a script written the way a recorder would write it. It posts the login form with the csrf token that was on the page when someone recorded it. The server has never heard of that token today, so it refuses with 403 Forbidden. Notice that k6 itself does not complain. Without a check, this test would happily measure a thousand refused logins.')}
{k6('auth-hard', 'A recorded token: the server says 403', """
import http from 'k6/http';
import { check } from 'k6';

export const options = { iterations: 1 };

export default function () {
  const res = http.post('http://localhost:3333/login', {
    csrf: '4b1c9d2e7f001122',                                ## copied from a recording, long expired
    username: 'asha',
    password: 'pass123',
  });                                                        ## an object body is sent as an HTML form
  check(res, { 'logged in': (r) => r.status === 200 });
  console.log(`status ${res.status}: ${res.html().find('p').text()}`);
}
""", cut='log', expect='status 403')}
''', kw=['403 Forbidden', 'hard coded token', 'recorded script', 'form post'])

K.lesson('csrf', 'Log in through a real form', f'''
{talk('The fix has three steps. Load the form, read the hidden csrf value out of the HTML, and send it back with the username and password. k6 parses HTML with res.html(), which works like jQuery: find an element with a CSS selector and read an attribute. When the server answers 303 and sets a session cookie, k6 follows the redirect to the account page and sends the cookie for you, because every VU has its own cookie jar.')}
{k6('auth-csrf', 'Load the form, copy the token, post it back', """
import http from 'k6/http';
import { check } from 'k6';

export const options = { iterations: 1 };
const B = 'http://localhost:3333';

export default function () {
  const form = http.get(`${B}/login`);                                         ## step 1: load the form
  const csrf = form.html().find('input[name=csrf]').attr('value');            ## step 2: read today's token
  console.log(`token from the page: ${csrf}`);

  const res = http.post(`${B}/login`, { csrf, username: 'asha', password: 'pass123' });   ## step 3: send it back
  check(res, {
    'landed on account': (r) => r.url.endsWith('/account'),                     ## k6 followed the 303 redirect
    'signed in': (r) => r.html().find('#who').text() === 'Signed in as asha',
  });
  console.log(`${res.status} ${res.url}: ${res.html().find('#who').text()}`);
  console.log(`cookies now: ${Object.keys(http.cookieJar().cookiesForURL(B)).join(', ')}`);   ## the session cookie is kept
}
""", cut='log', expect='Signed in as asha')}
{k6('auth-submit', 'The short way: res.submitForm fills the form for you', """
import http from 'k6/http';

export const options = { iterations: 1 };

export default function () {
  const page = http.get('http://localhost:3333/login');
  const res = page.submitForm({                                                ## finds the form, keeps hidden fields like csrf
    formSelector: 'form',
    fields: { username: 'meera', password: 'pass123' },
  });
  console.log(`${res.status}: ${res.html().find('#who').text()}`);
}
""", cut='log', expect='Signed in as meera')}
''', kw=['csrf', 'res.html()', 'find', 'attr', 'submitForm', 'form login', 'redirect 303', 'cookie jar'])

K.lesson('cookies', 'Cookies: kept per VU, cleared per iteration', f'''
{talk('Cookies are small notes the server asks the browser to keep and send back, such as your session id. k6 behaves like a browser here. Each VU has its own cookie jar, cookies from responses go in automatically and are sent on matching requests. At the end of every iteration the jar is emptied, so each iteration starts like a fresh visitor. You can read the jar, set a cookie yourself, or keep cookies between iterations with the option noCookiesReset.')}
{k6('auth-cookies', 'The session cookie disappears between iterations', """
import http from 'k6/http';

export const options = { vus: 1, iterations: 2 };
const B = 'http://localhost:3333';

export default function () {
  const before = http.get(`${B}/account`);                                     ## logged in already?
  console.log(`iteration ${__ITER} starts on ${before.url.replace(B, '')}`);    ## redirected to /login when not
  before.submitForm({ formSelector: 'form', fields: { username: 'john', password: 'pass123' } });
  const jar = http.cookieJar();                                                ## this VU's cookie jar
  console.log(`iteration ${__ITER} ends with sid=${jar.cookiesForURL(B).sid ? 'set' : 'missing'}`);
}
""", cut='log', expect='iteration 1 starts on /login')}
{table(['Task', 'Code'], [
    ['Read cookies for a site', '<code>http.cookieJar().cookiesForURL(url)</code>'],
    ['Set a cookie', '<code>http.cookieJar().set(url, &#39;theme&#39;, &#39;dark&#39;)</code>'],
    ['Send a cookie on one request only', '<code>http.get(url, { cookies: { theme: &#39;dark&#39; } })</code>'],
    ['Read cookies a response set', '<code>res.cookies.sid[0].value</code>'],
    ['Keep cookies between iterations', '<code>options.noCookiesReset = true</code>']])}
''', kw=['cookies', 'cookie jar', 'cookiesForURL', 'noCookiesReset', 'session cookie', 'per iteration reset'])

K.lesson('tokens', 'Bearer tokens and other log in types', f'''
{talk('Most APIs use a bearer token: log in once, then send Authorization: Bearer and the token on every request. Where to log in depends on what you want to copy. Logging in once in setup shares one account across all VUs. Logging in on the first iteration of each VU, and keeping the token in a variable, gives every VU its own session, which is closer to real users and still avoids logging in on every iteration.')}
{k6('auth-token', 'Each VU logs in once and reuses its token', """
import http from 'k6/http';
import { check } from 'k6';

export const options = { vus: 2, iterations: 6 };
const B = 'http://localhost:3333';
const users = ['ravi', 'fatima'];
let token;                                                                       ## top level: one per VU, kept between iterations

export default function () {
  if (!token) {                                                                  ## only on this VU's first iteration
    const u = users[(__VU - 1) % users.length];
    token = http.post(`${B}/api/login`, JSON.stringify({ username: u, password: 'pass123' }),
      { headers: { 'Content-Type': 'application/json' } }).json('token');
    console.log(`VU ${__VU} logged in as ${u}`);
  }
  const me = http.get(`${B}/api/me`, { headers: { Authorization: `Bearer ${token}` } });
  check(me, { 'token works': (r) => r.status === 200 });
}
""", cut='log', expect='logged in as')}
{table(['Log in type', 'How in k6'], [
    ['Bearer token (JWT, OAuth access token)', '<code>headers: { Authorization: `Bearer ${token}` }</code>'],
    ['Basic auth', '<code>http.get(&#39;https://user:pass@host/path&#39;)</code>'],
    ['Digest or NTLM', '<code>{ auth: &#39;digest&#39; }</code> or <code>{ auth: &#39;ntlm&#39; }</code> in params, with user:pass in the URL'],
    ['API key', 'A header such as <code>X-Api-Key</code>, value from k6/secrets'],
    ['Client certificate (mTLS)', '<code>options.tlsAuth</code> with the certificate and key'],
    ['OAuth with a browser login page', 'Get a token in setup from the token endpoint, or use the browser module']])}
{note('Tokens expire. In a long soak test, check the expiry time and log in again before it runs out, or the second half of the test will be all 401 errors.', 'warn')}
''', kw=['bearer token', 'Authorization header', 'JWT', 'OAuth', 'basic auth', 'NTLM', 'mTLS', 'token per VU', 'token expiry'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Correlation is the skill that turns a recording into a working test.')}
{ladder(
    '<p>Copy a token from a JSON response into the next request.</p>',
    '<p>Extract from HTML with res.html(), use submitForm, understand cookie jars and redirects.</p>',
    '<p>Find every dynamic value in a recorded flow, log in once per VU, handle token expiry.</p>',
    '<p>Build reusable auth helpers for OAuth, mTLS and single sign on, shared across a team.</p>')}
{challenge('auth-ch', 'Log in by form, then order by API', 'Log in through the HTML form as ravi (load /login, copy the csrf token, post the form), and check the account page says Signed in as ravi. Then log in through /api/login to get a token and place one order for itemId 5 with a 201 check.', """
import http from 'k6/http';
import { check } from 'k6';

export const options = { iterations: 1 };
const B = 'http://localhost:3333';

export default function () {
  // 1. the form log in with the csrf token
  // 2. the API log in and one order
}
""", [('The form was posted with a token', "r.reqLog.some(x => x.method === 'POST' && x.url === '/login')"), ('An order was placed', "r.reqLog.some(x => x.url === '/api/orders' && x.status === 201)"), ('Every check passed', 'r.checks.length >= 2 && r.checks.every(c => c.fail === 0)')], """
export default function () {
  const form = http.get(`${B}/login`);
  const csrf = form.html().find('input[name=csrf]').attr('value');
  const acc = http.post(`${B}/login`, { csrf, username: 'ravi', password: 'pass123' });
  check(acc, { 'signed in': (r) => r.html().find('#who').text() === 'Signed in as ravi' });

  const H = { 'Content-Type': 'application/json' };
  const token = http.post(`${B}/api/login`, JSON.stringify({ username: 'ravi', password: 'pass123' }), { headers: H }).json('token');
  const order = http.post(`${B}/api/orders`, JSON.stringify({ itemId: 5, qty: 1 }), { headers: { ...H, Authorization: `Bearer ${token}` } });
  check(order, { 'order 201': (r) => r.status === 201 });
}""")}
{grow('Pass a token along.', 'Log in through forms and cookies.', 'Build auth helpers for any login type.')}
''', kw=['beginner to expert', 'challenge', 'form login'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Correlation</b>: catch a dynamic value from one response and send it in the next. Recorded scripts need it.',
    '<b>Extract</b>: res.json(path), res.html().find(selector).attr(name), regular expressions, headers, res.cookies.',
    '<b>Forms</b>: an object body is form encoded, res.submitForm keeps hidden fields, redirects are followed.',
    '<b>Cookies</b>: one jar per VU, emptied each iteration unless noCookiesReset, http.cookieJar() to read or set.',
    '<b>Tokens</b>: log in once per VU or in setup, Authorization: Bearer, watch expiry in long tests.'],
    'Metrics, data and auth 6.4: modules, TypeScript and extensions.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What is correlation in load testing?', ['Comparing two tests', 'Catching a dynamic value from a response and sending it in a later request', 'A statistic', 'Running tests together'], 1, 'Pass it along.', 'Tokens, ids, session values.')
K.quiz('e', 'A recorded script fails with 403 on the login form. Most likely cause?', ['The server is down', 'An old csrf token copied from the recording', 'Too many VUs', 'Wrong k6 version'], 1, 'Yesterday’s ticket.', 'Extract today’s token.')
K.quiz('e', 'How do you read a value out of a JSON response?', ['res.find()', 'res.json(&#39;token&#39;)', 'res.cookie()', 'res.text()'], 1, 'JSON path.', 'res.json() alone gives the whole body.')
K.quiz('m', 'What does res.html().find(&#39;input[name=csrf]&#39;).attr(&#39;value&#39;) return?', ['The whole page', 'The value of the hidden csrf input', 'The cookie', 'The status'], 1, 'jQuery style.', 'CSS selector, then attribute.')
K.quiz('m', 'If you pass a plain object as the POST body, k6 sends', ['JSON', 'an HTML form (x-www-form-urlencoded)', 'XML', 'nothing'], 1, 'Like a browser form.', 'Use JSON.stringify for JSON.')
K.quiz('m', 'What happens to a VU’s cookies at the end of an iteration?', ['Kept forever', 'Cleared, unless noCookiesReset is true', 'Shared with other VUs', 'Sent to teardown'], 1, 'Fresh visitor.', 'Each VU has its own jar.')
K.quiz('m', 'What does res.submitForm() do?', ['Clears cookies', 'Finds a form, keeps its hidden fields, fills your fields and submits it', 'Takes a screenshot', 'Retries a request'], 1, 'Form helper.', 'Great for csrf protected forms.')
K.quiz('h', 'Why keep a token in a top level variable and log in only when it is empty?', ['It is required', 'Each VU logs in once and reuses its own session, like a real user, without logging in every iteration', 'Tokens cannot be in setup', 'To share it with all VUs'], 1, 'Once per VU.', 'Top level variables are per VU.')
K.quiz('h', 'A 4 hour soak test shows 401 errors starting after 1 hour. Likely cause?', ['k6 memory', 'Tokens expired and were not refreshed', 'Too few VUs', 'DNS'], 1, 'Expiry.', 'Refresh before the expiry time.')
K.quiz('h', 'How many redirects does k6 follow by default?', ['0', '5', '10', '100'], 2, 'maxRedirects.', 'Change with maxRedirects or params.redirects.')
K.quiz('x', 'Interview: how do you correlate a recorded HAR based script?', ['Delete dynamic values', 'Run it once, find values that change between runs (tokens, ids), find which response first returns each, extract it there and replace the recorded value with the variable', 'Increase VUs', 'Use only GET requests'], 1, 'Find the source of each value.', 'Then add checks to prove it works.')

K.calc('e', 'A journey has 3 dynamic values and each needs 1 extraction. How many extractions?', '3', 'One each.', ['3 values.', '1 extraction each.', eq('3')], check=3)
K.calc('e', '100 VUs log in once each, then run 20 iterations. How many log ins?', '100', 'Once per VU.', ['100 VUs.', '1 log in each.', eq('100')], check=100)
K.calc('m', 'Same test, but logging in every iteration. How many log ins?', '2000', 'VUs × iterations.', ['100 × 20.', '= 2000.', eq('2,000 log ins')], check=2000)
K.calc('m', 'Tokens last 60 minutes. A soak test runs 4 hours. At least how many log ins per VU?', '4', 'Hours ÷ token life.', ['240 min ÷ 60 min.', '= 4.', eq('4 log ins')], check=4)
K.calc('h', 'A recorded flow has 12 requests. 3 of them carry an old token and fail with 403. What percent fail?', '25', 'Part ÷ whole.', ['3 ÷ 12 = 0.25.', '× 100.', eq('25%')], check=25)
K.calc('h', 'Without correlation each login fails in 5 ms, with it each takes 25 ms. The broken test looked how many times faster?', '5', 'Divide.', ['25 ÷ 5.', '= 5.', eq('5 times faster, a false result')], check=5)

K.must('Correlation', 'Extract a dynamic value from a response and send it in the next request: tokens, csrf values, ids.')
K.must('Extracting', "res.json('token'), res.html().find('input[name=csrf]').attr('value'), regex on res.body, res.headers, res.cookies.")
K.must('Forms', 'Object body = form post. res.submitForm({ formSelector, fields }) keeps hidden fields. Redirects followed up to 10.')
K.must('Cookies', 'One jar per VU, cleared each iteration unless noCookiesReset. http.cookieJar() to read or set.')
K.must('Tokens', 'Authorization: Bearer token. Log in once per VU or in setup. Refresh before expiry in long tests.')

T = K.topic(
    slug='k6-auth', topic='k6-auth', step=(6, 'Metrics, data and auth', 'k6-s6', 'Custom metrics, tags, test data, correlation and modules.', 'Intermediate'),
    title='Correlation, cookies and authentication', short='Correlation and auth', badge='6.3', minutes=50,
    lead='Catch dynamic values such as csrf tokens and session ids and send them back, log in through a real HTML form with res.html() and submitForm, see how k6 keeps cookies per VU, and choose where to log in with bearer tokens and other login types.',
    desc='k6 correlation, dynamic data, csrf token, res.html, submitForm, cookies, cookie jar, noCookiesReset, bearer token, basic auth, NTLM, mTLS, token expiry',
    summary='Correlation of dynamic values, form logins, cookies and tokens.',
    keywords=['correlation', 'csrf', 'cookies', 'bearer token', 'submitForm'],
    recap='<p>Correlation copies values the server gives you into the next request. k6 keeps cookies per VU, parses HTML for form tokens and sends bearer tokens in headers.</p>',
    added='2026-12-03')
