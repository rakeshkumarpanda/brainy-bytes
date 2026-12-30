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
<h3>Yesterday&rsquo;s number</h3>
<p>You go to the baker&rsquo;s on a Saturday morning. At the entrance there is a machine. You take a slip, number 47. After five minutes the display shows 47, you hold up the slip, and you are served.</p>
<p>On Sunday you want to save time. You still have the slip from yesterday in your pocket. You go straight to the counter and hold it up. The baker looks at it, looks at the display, which is showing 12, and shakes his head. You did everything exactly as you did yesterday. The same shop, the same words, the same slip. And that was the mistake. Of all the things from yesterday exactly one is only valid for one day.</p>
<p>Websites hand out such slips all the time. When you log in, you get one. When you open a form, there is one hidden inside. When you order, you get a number. And with the next step the server wants to see it. If you show it an old one, it shakes its head.</p>
<h3>Catching and giving back</h3>
<p>For a test this means that you cannot simply write down once what is being sent and then repeat it a thousand times. In between there are values which the server has only just made up. The script must catch them and give them back. This is called correlation. The word sounds like statistics, but it only means that one thing belongs to another.</p>
{viz('k6corr')}
<p>In the animation a login form is opened. In it is a hidden value, the csrf token. In the first setting the script reads it out and sends it back with name and password. The server recognises its own slip and lets you in. Now take the second suggestion. The script sends a token that was recorded yesterday. The name is right. The password is right. And the server refuses. Then also try the wrong password with the right token, and see at which step it fails now. There are two different doors, and you need to be able to tell which one is closed.</p>
<h3>Why there is this hidden value</h3>
<p>It would be easy to say, &ldquo;A complication for testers.&rdquo; But it protects you. Imagine that you are logged in at your bank. In another tab you open a strange page. This page could secretly send a form to your bank, &ldquo;Transfer 500 dollars.&rdquo; Your browser would send your login along with it by itself. The bank would believe that it was you.</p>
<p>But the strange page does not know the hidden value, since it was only in the form that the bank sent to you. So the bank sees: this slip is missing, this is not from my form. And it refuses. Your test script without correlation looks just like this strange page to the bank. It is right to refuse it.</p>
{table(['Dynamic value', 'Where it appears', 'How k6 gets it'], [
    ['Token in a JSON API', 'Response body, for example {"token": "..."}', '<code>res.json(&#39;token&#39;)</code>'],
    ['csrf token in a form', 'A hidden input in the HTML', '<code>res.html().find(&#39;input[name=csrf]&#39;).attr(&#39;value&#39;)</code> or <code>res.submitForm()</code>'],
    ['Session cookie', 'Set-Cookie header', 'Nothing to do: k6 keeps cookies per VU automatically'],
    ['New order id', 'Body or Location header', '<code>res.json(&#39;id&#39;)</code> or <code>res.headers.Location</code>'],
    ['Anything else in text', 'Body', 'A regular expression, <code>res.body.match(/id=(\\w+)/)[1]</code>']])}
<h3>The five kinds of slip</h3>
<p>Read the table as a list of hiding places. A token in JSON is lying on the table, you only have to pick it up. In a form it is hidden in the page. A cookie you do not have to do anything about at all. k6 puts it into its pocket and shows it by itself. The number of a new order is in the answer or in a header. And if nothing else helps, you look for it in the text with a search pattern.</p>
<p>How do you find out in your own application which values these are? There is a simple trick. Do the same thing twice in the browser, and write down everything that is sent both times. Put the two side by side. What is the same can stay in the script. What is different is a slip from the machine. Then look in the answers before it to see where it came from.</p>
''', kw=['correlation', 'dynamic data', 'csrf token', 'session id', 'recorded scripts fail', 'extract values'])

K.lesson('fail', 'What goes wrong without correlation', f'''
<h3>The recorded guided tour</h3>
<p>A museum has a guided tour on tape. &ldquo;Now go through the door on the left.&rdquo; The tape was recorded in March. In May the door was bricked up. The tape does not notice. In a calm voice it says, &ldquo;Now go through the door on the left,&rdquo; and the visitors walk into the wall one after the other. The tape does not report an error. From the point of view of the tape everything is going wonderfully.</p>
<p>Many load tests come from a recording. A tool looks over your shoulder while you click through the page, and makes a script from it. This is convenient and a good beginning. But it contains the slip from yesterday.</p>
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
<h3>Look at what happens and at what does not happen</h3>
<p>In the script there is a csrf value that somebody recorded at some time. The server answers, &ldquo;The form token is missing or old. Load the form again.&rdquo; Status 403, forbidden.</p>
<p>It is a friendly server, by the way. It tells you what is wrong. Many only say &ldquo;403&rdquo;, and some say &ldquo;200&rdquo; and show the login form once again. This last one is especially nasty. Everything looks all right. The status is 200, the time is good, and nobody has been logged in.</p>
<p>And now to what does not happen: k6 does not complain. The script runs to the end, and there is no red message. If there were no check in it, and nobody printed the status, you would never find out. You would have carried out a load test with 500 users in which 500 people were standing in front of a closed door for an hour. The report would say how quickly the door can say no.</p>
<h3>How to recognise that this has happened to you</h3>
<p>There are three signs. The first is that all the answers are suspiciously equal and suspiciously quick. Refusing is easy. The second is that something should have changed and has not. You placed 10,000 orders in the test, and in the database there are none. So after every test count what has really arrived. This is the most honest check that there is. The third is that the test works on the day of the recording and no longer on the next day. If somebody says, &ldquo;It worked yesterday,&rdquo; then think of the baker.</p>
<p>The remedy against all three is the same: a question about the content after every important step. After the login do not ask only whether the status is 200. Ask whether the name of the person is on the page.</p>
''', kw=['403 Forbidden', 'hard coded token', 'recorded script', 'form post'])

K.lesson('csrf', 'Log in through a real form', f'''
<h3>Filling in the form that is lying in front of you</h3>
<p>At the town hall you are given a form. At the top right there is a number printed on it, which is different on each form. You fill in your name, sign it and hand it back. You did not have to do anything special about the number. It was on the paper, and it goes back with the paper. The only thing you must not do is to bring your own form from home.</p>
<p>For the script this is three steps. Get the form. Look at the number. Hand it back with everything else.</p>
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
<h3>The three steps in detail</h3>
<p>First step, http.get for the login page. What comes back is a web page, so text with lots of angle brackets. Somewhere in it there is a line like <code>&lt;input type="hidden" name="csrf" value="518c..."&gt;</code>. Hidden means that the browser does not show it to you.</p>
<p>Second step: form.html() turns this text into something in which you can search. find(&rsquo;input[name=csrf]&rsquo;) means, &ldquo;Look for the input field whose name is csrf.&rdquo; attr(&rsquo;value&rsquo;) means, &ldquo;And tell me what its value is.&rdquo; If you have ever worked with jQuery, you know this way of writing. In the output it says 518c6f03b13f601b. If you ran the script again, there would be something different there.</p>
<p>Third step: http.post with the value, the name and the password. k6 sends this in the same way as a browser would send a form.</p>
<p>Then two things happen that you do not see in the script. The server answers with 303, &ldquo;Go to /account.&rdquo; k6 goes there by itself. And the server gives out a cookie, sid, the wristband. k6 takes it and shows it at the next door. That is why the check does not ask about the status. It asks whether you have landed on the right page, and whether it says there, &ldquo;Signed in as asha&rdquo;. These are two questions that could never be answered with yes by mistake.</p>
<h3>The short way</h3>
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
<p>If there is a real form on the page, there is an even shorter way. page.submitForm says, &ldquo;Take the form that is there, fill in these two fields, and hand it in.&rdquo; All the hidden fields are taken along by themselves. This is the way in which a person does it. They do not even know that there is a number on it.</p>
<p>Which way is better? The short one, if it works. It keeps working even if somebody adds a second hidden field tomorrow. But many modern pages no longer have a real form. They are built by JavaScript in the browser, and in the text that k6 receives there is only an empty shell. Then there is nothing to submit. In this case look into the network view of the browser to see which request is really made when logging in, usually a POST with JSON, and send that one. The interface behind it is often simpler than the page in front of it.</p>
<h3>If the token is null</h3>
<p>If find does not find anything, null comes out, and then &ldquo;null&rdquo; is sent as a token. The server says 403, and you look for the mistake in the password. So print the token once while you are building the script. If it says &ldquo;undefined&rdquo; or &ldquo;null&rdquo; there, you know immediately that the search was wrong and not the login. Perhaps the field has a different name, csrf_token or authenticity_token. Every framework has its own.</p>
''', kw=['csrf', 'res.html()', 'find', 'attr', 'submitForm', 'form login', 'redirect 303', 'cookie jar'])

K.lesson('cookies', 'Cookies: kept per VU, cleared per iteration', f'''
<h3>The cloakroom ticket</h3>
<p>At the theatre you hand in your coat and get a small ticket with a number. During the performance you do not have to say who you are. After it you show the ticket and get your coat. The woman at the cloakroom does not know you. She only knows the ticket.</p>
<p>A server does not know you either. Each request comes to it as if from a stranger. It has a bad memory on purpose, since with a million visitors it would not work otherwise. So at your first visit it gives you a ticket, &ldquo;sid=ab12&rdquo;, and your browser shows it with every further request. This is a cookie. On your side there is only the number. The coat, that is your basket and your name, hangs with the server.</p>
<p>k6 behaves just like a browser here. Each virtual user has a pocket of their own for such tickets, called a cookie jar. What the server gives goes in. What belongs to a page is shown there again. You do not have to do anything.</p>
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
<h3>And in the evening the pocket is emptied</h3>
<p>The script shows something that surprises many. The user opens the account page in round 0. He is not logged in, so he is sent to /login. He logs in. At the end he has the cookie, &ldquo;sid=set&rdquo;. Then round 1 begins. It is the same user, he was logged in a second ago. And he lands on /login again.</p>
<p>Between the two rounds k6 has emptied the pocket. The intention behind this is that each round is to be a new visitor. One virtual user plays many people one after another, and each new one comes in with empty pockets.</p>
<p>Whether this is right depends on whom you want to play. For a shop on the internet it is usually right. For a program in which employees log in in the morning and then work for eight hours it is wrong. Nobody logs in there 200 times a day. Then switch it off with noCookiesReset, and log in only in the first round. If you forget this, half of your test consists of logging in.</p>
{table(['Task', 'Code'], [
    ['Read cookies for a site', '<code>http.cookieJar().cookiesForURL(url)</code>'],
    ['Set a cookie', '<code>http.cookieJar().set(url, &#39;theme&#39;, &#39;dark&#39;)</code>'],
    ['Send a cookie on one request only', '<code>http.get(url, { cookies: { theme: &#39;dark&#39; } })</code>'],
    ['Read cookies a response set', '<code>res.cookies.sid[0].value</code>'],
    ['Keep cookies between iterations', '<code>options.noCookiesReset = true</code>']])}
<h3>Two tickets for one coat</h3>
<p>Notice that each virtual user has their own pocket. User 1 cannot see what user 2 has. This is right, since otherwise everybody would be the same visitor. But it also means that a cookie which you get in setup() does not arrive at the users by itself. setup runs with a helper of its own, who has a pocket of his own. If you log in there and want to pass it on, you have to take out the value, return it, and put it into each pocket with cookieJar().set(). With a token this is easier, as you will see in the next lesson.</p>
<p>One more thing about the word &ldquo;secure&rdquo;. Some cookies are only sent over https. If you test on your own computer over http and wonder why the login does not hold, look at whether it says Secure there. The ticket is in the pocket, but it is not shown, since the door is not considered safe.</p>
''', kw=['cookies', 'cookie jar', 'cookiesForURL', 'noCookiesReset', 'session cookie', 'per iteration reset'])

K.lesson('tokens', 'Bearer tokens and other log in types', f'''
<h3>The wristband at the festival</h3>
<p>At a festival you queue at the entrance once. Somebody checks your ticket and your identity card and puts a wristband on you. After that nobody asks for your identity card any more. At each stage you lift your arm briefly, and you are in. The wristband is valid until Sunday evening. If you gave it to somebody else, they would get in as well, since the people at the stage only look at the band.</p>
<p>In interfaces for apps this wristband is called a bearer token. &ldquo;Bearer&rdquo; means whoever carries it. You log in once, get it, and put it into the header Authorization with each request. The difference from a cookie: nobody shows it by itself. You have to lift your arm yourself.</p>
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
<h3>Three places at which you can log in</h3>
<p>Now there is a question that decides about the quality of your test. Where should the login be?</p>
<p>In every round: then your test consists mainly of logging in. Usually wrong. In setup, once for all: then 500 people are wearing the same wristband. Quick and simple, but the server sees only one single person. All the caches fit, all the limits &ldquo;per user&rdquo; are wrong. And there is a third way, which the script shows. Each user logs in once himself, in his first round, and keeps the band.</p>
<p>It works with a very simple trick. <code>let token;</code> is at the very top, outside the function. You know that each user has their own copy of it, and that it keeps its value between the rounds. In the function it says <code>if (!token)</code>, &ldquo;if I do not have a band yet&rdquo;. Only then is the login carried out.</p>
<p>In the output there are exactly two logins, fatima and ravi, although there were 6 rounds. And the check said &ldquo;token works&rdquo; every time. This is the pattern that you will use most often.</p>
{table(['Log in type', 'How in k6'], [
    ['Bearer token (JWT, OAuth access token)', '<code>headers: { Authorization: `Bearer ${token}` }</code>'],
    ['Basic auth', '<code>http.get(&#39;https://user:pass@host/path&#39;)</code>'],
    ['Digest or NTLM', '<code>{ auth: &#39;digest&#39; }</code> or <code>{ auth: &#39;ntlm&#39; }</code> in params, with user:pass in the URL'],
    ['API key', 'A header such as <code>X-Api-Key</code>, value from k6/secrets'],
    ['Client certificate (mTLS)', '<code>options.tlsAuth</code> with the certificate and key'],
    ['OAuth with a browser login page', 'Get a token in setup from the token endpoint, or use the browser module']])}
<h3>When the band runs out</h3>
<p>Many tokens are only valid for 15 minutes or an hour. In a short test you do not notice it. In a soak test over eight hours suddenly everything fails after exactly 60 minutes, with 401. The beginner says, &ldquo;The server breaks down after an hour!&rdquo; The curve really does look like it. In truth all the wristbands ran out at the same moment.</p>
<p>So remember when you got the token, and renew it a little before it expires. Or you react to 401: throw away the token and log in again in the next round. If you do the second, think of a pause, since otherwise 500 users will all run to the login in the same second.</p>
<p>And please do not do them all at the same time either. If everybody gets their band at the start, they all run out at the same time too. In real life people come at different times. A slow ramp up at the beginning takes care of this by itself.</p>
{note('Tokens expire. In a long soak test, check the expiry time and log in again before it runs out, or the second half of the test will be all 401 errors.', 'warn')}
<h3>Login pages of others</h3>
<p>Many applications say, &ldquo;Log in with Google.&rdquo; Then the login does not belong to you but to somebody else. You may not load test it, and it would block you very quickly. In such cases ask the developers for a way for tests: an address at which the test system hands out a token directly without a page in between. Nearly every team has something like this, or can build it in an afternoon. This is better than any trick with a browser.</p>
''', kw=['bearer token', 'Authorization header', 'JWT', 'OAuth', 'basic auth', 'NTLM', 'mTLS', 'token per VU', 'token expiry'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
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
<h3>A hint for the exercise</h3>
<p>There are two logins in this exercise, and they have nothing to do with each other. The first goes through the form and gives you a cookie. You do not have to do anything with it, only check whether the name is there. The second goes through the interface and gives you a token. This one you have to put into the header yourself. If the order answers with 401, you have forgotten the word Bearer or the space behind it. This happens to everybody.</p>
{grow('Pass a token along.', 'Log in through forms and cookies.', 'Build auth helpers for any login type.')}
<h3>A wrong belief</h3>
<p>&ldquo;It works with one user, so it works with a hundred.&rdquo; With logins this is often not true. Many systems notice when somebody logs in very often, and block the account or the address for a few minutes. With one user everything is fine. With a hundred, who all come from your one computer, the server sees an attack and closes the door. In the report you then see 429 or 403, starting at a certain second. This is not a weakness of the system. It is a good lock. Speak to the people who look after it beforehand, so that they let your test computer through.</p>
''', kw=['beginner to expert', 'challenge', 'form login'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take a day in your own life and look for the slips that somebody gives to you and wants back later: the parking ticket, the number at the doctor&rsquo;s, the code on the telephone when paying, the key card at a hotel. For each one say how long it is valid, whether somebody else could use it, and what happens if you show an old one. You will find that all the kinds from the table occur in everyday life.</p>
<p>Then set the animation to the wrong password and the hard-coded token at the same time. Which mistake does the server report first? Now correct only this one. This is just how it feels to repair a login in a real test: one door after the other.</p>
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
