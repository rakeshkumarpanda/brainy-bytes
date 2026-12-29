# Build 1.2: the HTTP Request sampler and the HTTP config elements. Facts from the JMeter 5.6.3 component reference
# (HTTP Request: implementations Java and HttpClient4, methods, Redirect Automatically and Follow Redirects, embedded
# resources and the pool of concurrent connections, retry count 0 by default and httpclient4.retrycount, HTTP Header
# Manager, HTTP Cookie Manager: standard policy and HC4CookieHandler default since 3.0, HTTP Cache Manager: 5000 items
# per thread by default, conditional headers and Cache-Control/Expires). The plan ran for real against Brainy Shop.
from cvkit import Kit, ladder, note, deep, table, viz, eq, steps
from coreaikit import recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see, jplan, term, cfg, gotcha, shot
import jmx as J

chapter('jm-http')
K = Kit()

K.code('url', r'''
# How JMeter fills an HTTP Request: empty fields come from HTTP Request Defaults
defaults = {"protocol": "http", "server": "localhost", "port": "8080", "path": ""}
sampler = {"protocol": "", "server": "", "port": "", "path": "/api/products"}

final = {k: sampler[k] or defaults[k] for k in defaults}
print(final)
print(f"{final['protocol']}://{final['server']}:{final['port']}{final['path']}")
''')

K.code('cache', r'''
# A browser keeps files it already has. So does the HTTP Cache Manager (one cache per thread).
cache = {}
def get(url, loop):
    if url in cache:
        return f"loop {loop}: {url} from cache, no request"
    cache[url] = "file"
    return f"loop {loop}: {url} downloaded"

for loop in [1, 2, 3]:
    for url in ["/", "/static/shop.css", "/static/logo.svg"]:
        if url == "/":
            print(f"loop {loop}: / downloaded (the page itself is not cached here)")
        else:
            print(get(url, loop))
''')

K.code('parallel', r'''
# Embedded resources: one after another, or with a pool of parallel connections (default 6)
files_ms = [40, 35, 60, 25, 50, 45, 30, 55]
pool = 6
serial = sum(files_ms)
lanes = [0] * pool
for ms in sorted(files_ms, reverse=True):
    lanes[lanes.index(min(lanes))] += ms
print("one by one :", serial, "ms")
print("pool of", pool, ":", max(lanes), "ms")
''')

BROWSER = J.plan('Act like a browser', [
    J.defaults('localhost', 8080),
    J.headers([('User-Agent', 'Mozilla/5.0 (JMeter practice)'), ('Accept-Language', 'en-IN')]),
    J.cookies(),
    J.cache(clear_each=False),
    J.group('Browser', 1, loops=3, kids=[
        J.http('Home page', '/', embedded=True, kids=[J.assert_text('Brainy Shop')]),
        J.http('Echo headers', '/echo', kids=[J.assert_text('en-IN')]),
        J.http('Account without login', '/account'),
        J.http('API login', '/api/login', method='POST', body='{"username":"asha","password":"secret"}', kids=[
            J.headers([('Content-Type', 'application/json')], name='JSON header'), J.assert_text('token')])])])

K.lesson('anatomy', 'What an HTTP request is made of', f'''
<h3>The order form of a mail order company</h3>
<p>Earlier, when you wanted to order something, you filled in a card. At the top there was what you wanted: &ldquo;Please send&rdquo; or &ldquo;I am returning&rdquo;. Under it the article. Then small boxes to tick: language, size, customer number. And if you had something to say, there was a sheet enclosed.</p>
<p>A few days later an answer came. At the top a word: &ldquo;Delivered&rdquo;, &ldquo;Moved to another address&rdquo;, &ldquo;Article does not exist&rdquo;, &ldquo;We have a fire in the warehouse&rdquo;. Under it a delivery note, and in the parcel the thing itself.</p>
<p>Every web page that you open is such an exchange. It is only quicker. Your browser writes a short text, the server answers with a text. There is nothing more to it.</p>
{table(['Part', 'Example', 'JMeter field'], [
    ['Method', 'GET, POST, PUT, PATCH, DELETE', 'Method'],
    ['Protocol, server, port', 'http, localhost, 8080', 'Protocol, Server Name or IP, Port Number'],
    ['Path and query', '<code>/api/products?q=pen</code>', 'Path, and Parameters for the query'],
    ['Headers', 'User-Agent, Accept-Language, Content-Type', 'HTTP Header Manager'],
    ['Cookies', 'SESSION=4f1c...', 'HTTP Cookie Manager'],
    ['Body', '<code>{"username":"asha"}</code>', 'Body Data tab, or Parameters for a form']])}
<h3>The six parts of the card</h3>
<p>The method is the first word. GET means, &ldquo;Give me something,&rdquo; and nothing should change on the other side. POST means, &ldquo;I am giving you something, do something with it,&rdquo; for example an order or a sign-in. PUT and PATCH change something that exists, DELETE removes it.</p>
<p>Protocol, server and port are the address on the envelope.</p>
<p>The path is the article. What comes after the question mark are additional wishes: /api/products?q=pen means &ldquo;the products, but only those with pen&rdquo;.</p>
<p>The headers are the small boxes to tick. &ldquo;I speak English.&rdquo; &ldquo;I am a Firefox.&rdquo; &ldquo;The enclosed sheet is written in JSON.&rdquo;</p>
<p>Cookies are the customer number that the company gave you the first time.</p>
<p>And the body is the enclosed sheet. GET does not normally have one.</p>
<h3>What the answer is called</h3>
{table(['Status', 'Meaning', 'JMeter counts it as'], [
    ['2xx', 'Success, like 200 OK or 201 Created', 'Success'],
    ['3xx', 'Redirect, like 302 Found', 'Success, and followed if Follow Redirects is ticked'],
    ['4xx', 'Your request is wrong, like 401 or 404', 'Failure'],
    ['5xx', 'The server broke, like 500 or 503', 'Failure']])}
<p>Learn the first digits. 2: all right. 3: look elsewhere. 4: you made a mistake. 5: we made a mistake.</p>
<p>With 4 and 5 there is a difference that saves many arguments. If a 404 comes in your test, look at your plan first, since you asked for something that does not exist. If a 500 comes, call the developers. A test in which 30% of the errors are 401 does not say that the server is weak. It says that your virtual users do not have a valid pass.</p>
<p>And look at the column on the right for the 3. JMeter counts a redirect as a success. The company wrote, &ldquo;We have moved,&rdquo; and JMeter went there. This is polite, but it has a trap that you will see in the real run: somebody who asks for their account and is sent to the sign-in page has a &ldquo;success&rdquo; as well.</p>
<h3>A real exchange from the first to the last line</h3>
<p>It looks like this when you open the product list of the practice shop. Your side: &ldquo;GET /api/products&rdquo;, then &ldquo;Host: localhost:8080&rdquo;, then &ldquo;Accept-Language: en&rdquo;, then an empty line. The empty line means, &ldquo;That is all.&rdquo; There is no enclosed sheet.</p>
<p>The other side: &ldquo;200 OK&rdquo;, then &ldquo;Content-Type: application/json&rdquo;, then &ldquo;Content-Length: 402&rdquo;, an empty line, and then the list itself, 402 characters long.</p>
<p>You can see all of this in View Results Tree, in the tab for the request and in the one for the answer. Look at it once with your own eyes, line by line. Most people who work with websites have never done this in all their lives, and it takes three minutes. After that no message of any tool will frighten you any more, since all of them only talk about these few lines.</p>
''', kw=['HTTP', 'request', 'response', 'method', 'header', 'status code', 'body'])

K.lesson('fields', 'The HTTP Request sampler, field by field', f'''
<h3>The travel agency that fills in the rest</h3>
<p>You tell the travel agency, &ldquo;To Rome, on the 3rd.&rdquo; You did not say from where. The lady knows that you live in Leeds, and enters it. If you had said, &ldquo;From Manchester,&rdquo; she would have taken that. She only fills in what you leave out.</p>
<p>This is how the fields of a request work together with the defaults.</p>
{shot('gui-http.png', 'The HTTP Request sampler in JMeter 5.6.3.')}
{viz('jmhttp')}
<h3>Watching the card fill up</h3>
<p>In the animation the sampler has a path and a method, and the field for the server is empty. Step 2 fetches &ldquo;localhost&rdquo; from the defaults. Step 3 adds the headers, so the boxes that are ticked for everybody. Then the cookie, if there is one. In step 5 the card is sent.</p>
<p>Now use the second suggestion. It writes shop.test into the field of the sampler. The defaults say something else, but nobody asks them any more. What is written on the card wins.</p>
<p>Then take the tick away from the cookie and look at what is missing from the finished request. This is a user whom the shop has never seen.</p>
{run('url')}
<p>The program does the same in a few lines. Two small lists, one with what the request says, and one with the defaults. Whatever is empty in the first is filled from the second. At the end there is a complete address: http://localhost:8080/api/products.</p>
<h3>The first page of the form</h3>
{cfg('Basic tab', [
    ('Protocol', 'http', 'http or https. Empty uses the Defaults, then http'),
    ('Server Name or IP', '(empty)', 'Taken from HTTP Request Defaults. No http:// here'),
    ('Port Number', '(empty)', 'Taken from Defaults. Empty everywhere means 80 or 443'),
    ('Method', 'GET', 'GET, POST, PUT, PATCH, DELETE, HEAD, OPTIONS, TRACE'),
    ('Path', '/api/products', 'Starts with a slash'),
    ('Follow Redirects', 'ticked', 'JMeter follows 3xx itself and shows each hop as a sub sample'),
    ('Redirect Automatically', 'unticked', 'The client follows silently. Only for GET and HEAD'),
    ('Use KeepAlive', 'ticked', 'Reuse the connection, like a browser'),
    ('Parameters or Body Data', 'q = pen', 'Parameters for forms and queries, Body Data for JSON or XML')])}
<p>A few of these fields cause most of the difficulties.</p>
<p>&ldquo;Server Name or IP&rdquo; wants only the name. Not http:// in front of it, not a slash behind it. Whoever copies the whole address from the browser gets a strange error saying that the server cannot be found. It is as if you had written &ldquo;Mr Leeds Street 4&rdquo; in the field for the surname.</p>
<p>&ldquo;Follow Redirects&rdquo; and &ldquo;Redirect Automatically&rdquo; sound alike. The first follows and tells you about it: you see each stop on the way as a line of its own. The second follows and says nothing. Take the first. You want to know when somebody was sent round three corners.</p>
<p>&ldquo;Parameters or Body Data&rdquo;: two tabs, and only one of them is used at a time. Parameters are for forms with name and value. Body Data is for a text such as JSON that you write yourself. If you send JSON, you also have to say so, with a header Content-Type. Otherwise the server opens the envelope and does not know in what language the sheet is written. Many answer with 400 or 415.</p>
<h3>The second page of the form</h3>
{cfg('Advanced tab', [
    ('Implementation', 'HttpClient4', 'The default. Java is the other choice and has limits'),
    ('Connect timeout (ms)', '5000', 'Give up if the connection does not open in time'),
    ('Response timeout (ms)', '10000', 'Give up if the answer does not come in time'),
    ('Retrieve All Embedded Resources', 'ticked', 'Also download images, CSS and scripts the HTML points to'),
    ('Parallel downloads, Number', '6', 'Pool of connections for embedded resources'),
    ('URLs must match', '.*brainyshop.*', 'A regular expression to keep only your own files'),
    ('Source address', '(empty)', 'Send from a chosen local IP address')])}
<p>The two timeouts are the most important thing here, and they are empty at first. Empty means, &ldquo;wait for ever&rdquo;. Imagine that the server hangs. All your 200 users are standing at the counter, nobody ever answers, and nobody ever leaves. In the results there is nothing at all, since a request that has not been finished is not written down. Your report is empty, and you believe that there was no problem.</p>
<p>With 5 seconds for the connection and 10 for the answer, each of them says at some point, &ldquo;That is enough,&rdquo; writes down an error, and goes on. So you see the misery in numbers.</p>
<p>And how long do you have to wait? Longer than your slowest normal page. If a report takes 12 seconds and this is known, then 10 is too short.</p>
<p>&ldquo;Retrieve All Embedded Resources&rdquo; fetches the pictures and style sheets that belong to a page. &ldquo;URLs must match&rdquo; makes sure that only your own are fetched. This is not only practical but necessary. Many pages load fonts, maps and advertising from other companies. If you do not exclude these, your load test is also a load test of a company that never gave you permission.</p>
{gotcha('Retries are off by default (retry count 0). A request that fails is reported as a failure, which is what you want in a load test. Set httpclient4.retrycount only if you know why.')}
''', kw=['HTTP Request sampler', 'Basic tab', 'Advanced tab', 'HttpClient4', 'timeouts', 'follow redirects', 'keepalive', 'parameters', 'body data'])

K.lesson('managers', 'Defaults, headers, cookies and cache', f'''
<h3>What a regular customer has with them</h3>
<p>Two people go into the same library. One is there for the first time. They have no card, do not know where anything is, and take every leaflet. The other comes every week. The librarian knows him, he shows his card, and he already has the opening times at home on the fridge.</p>
<p>For the library the second one is much less work. If your test consists only of first-time visitors, you are testing a library that does not exist.</p>
{table(['Element', 'What it does', 'Key settings'], [
    ['HTTP Request Defaults', 'Fills empty fields of every HTTP Request in scope', 'Protocol, server, port, timeouts, embedded resources'],
    ['HTTP Header Manager', 'Adds headers. Several in scope are merged, the closer one wins for the same name', 'Name and value rows'],
    ['HTTP Cookie Manager', 'Keeps cookies per thread', 'Clear cookies each iteration, Cookie Policy standard (default since 3.0)'],
    ['HTTP Cache Manager', 'Browser cache per thread, up to 5000 items by default', 'Clear cache each iteration, Use Cache-Control/Expires header'],
    ['DNS Cache Manager', 'Looks up host names per thread, or uses a fixed table', 'Use custom DNS resolver, static host table'],
    ['HTTP Authorization Manager', 'Basic, Digest or Kerberos login for a URL', 'Base URL, user name, password, mechanism']])}
<h3>Four companions</h3>
<p>The defaults you already know.</p>
<p>The header manager says who one is and which language one speaks. This is not decoration. Some servers send a small page to a telephone and a large one to a computer. If you do not say anything, JMeter introduces itself with a name of its own, and some firewalls turn it away.</p>
<p>The cookie manager is the library card. Each virtual user has one of their own. Without it, the server forgets you after every click. You sign in, it says &ldquo;Welcome&rdquo;, and on the next page it asks, &ldquo;Who are you?&rdquo;</p>
<p>The cache manager is the leaflet on the fridge. What one has at home, one does not fetch again. A real browser keeps logos and style sheets. Without this manager, each of your users fetches the logo on every page. Then you report, &ldquo;The server had to send 40 GB,&rdquo; and in reality it would be 3.</p>
<p>The two others in the table are for special cases. DNS is the telephone directory: normally the whole of JMeter looks up a name once and remembers it. If there are several servers behind one name, then all your users go to the same one, and three others are bored. With the DNS manager each user looks it up for themselves.</p>
{steps('Add the managers', [
    'Right click Test Plan, Add, Config Element, <b>HTTP Request Defaults</b>. Server Name localhost, Port 8080.',
    'Right click Test Plan, Add, Config Element, <b>HTTP Header Manager</b>. Click Add and type User-Agent and a value.',
    'Right click Test Plan, Add, Config Element, <b>HTTP Cookie Manager</b>. Tick Clear cookies each iteration if every loop is a new visitor.',
    'Right click Test Plan, Add, Config Element, <b>HTTP Cache Manager</b>. Leave Use Cache-Control/Expires header ticked.'])}
<h3>New person or old acquaintance</h3>
<p>With cookies and cache there is a box to tick, &ldquo;Clear each iteration&rdquo;. It answers the question of whether in the next round the same person comes again or a stranger. For a news page on which most people look in briefly, strangers are right. For a program with which people work all day long, acquaintances.</p>
<p>You can also mix them, with two thread groups: 70% regulars, 30% strangers. If you do not know how it is with you, ask the people who look after the website. They have a statistic on it, &ldquo;new and returning visitors&rdquo;.</p>
{note('Unlike headers, Cookie Managers and Cache Managers are not merged. Use only one of each in a scope.', 'warn')}
''', kw=['HTTP Request Defaults', 'HTTP Header Manager', 'HTTP Cookie Manager', 'HTTP Cache Manager', 'DNS Cache Manager', 'Authorization Manager', 'cookie policy'])

K.lesson('real', 'A real run: acting like a browser', f'''
<h3>A visitor with a notebook</h3>
<p>Let us watch one single user who does everything a browser does. They come three times. Next to them stands somebody who writes down each parcel that is handed over.</p>
{jplan('browser', 'Headers, cookies, cache, redirects and a JSON POST', BROWSER, notes=[
    ('HTTP Header Manager', 'User-Agent and Accept-Language for every request.'),
    ('HTTP Cache Manager', 'Keeps the CSS and logo between loops (Clear each iteration unticked).'),
    ('Home page', 'Retrieve All Embedded Resources ticked, 6 parallel downloads. Sub sample -0 is the page, -1 and -2 the files.'),
    ('Account without login', 'Answers 302 to /login. Follow Redirects shows both hops.'),
    ('API login', 'POST with a JSON body. Its own Header Manager adds Content-Type: application/json.')])}
<h3>Reading the table line by line</h3>
<p>&ldquo;Home page: 3 samples, on average 74 ms.&rdquo; This is the whole visit to the start page, with everything that belongs to it.</p>
<p>Under it &ldquo;Home page-0: 3&rdquo;. This is the page itself. It was fetched every time.</p>
<p>&ldquo;Home page-1: 1&rdquo; and &ldquo;Home page-2: 1&rdquo;. These are the style sheet and the logo. Only once each! On the second and third visit they were lying on the fridge at home. This is the cache manager at work.</p>
<p>The slowest visit was 95 ms, the median 63. Which one was the 95? The first, of course. The page itself had to be fetched, and then the two extras.</p>
<p>&ldquo;Account without login: 3 samples, 86 ms&rdquo;, and under it -0 with 21 ms and -1 with 64. The first stop was, &ldquo;You are not signed in, go to the sign-in page.&rdquo; The second was the sign-in page. 21 + 64 = 85, plus a little for the change. So the visitor waited for 86 ms and did not get what they wanted. In the column of errors it says 0.00%. JMeter is satisfied. Would you be?</p>
<p>This is the trap that was mentioned above, and from this line on you know why each important request needs an assertion.</p>
{note('The summary line counts top level samples only (12 here). The results file and the table also list sub samples such as Home page-0, which is why they show more rows.', 'tip')}
<h3>Why there are 12 at one time and 23 at another</h3>
<p>In the line of the run it says 12. In the table there are 23 rows. The first only counts what is at the top: four requests in three rounds, 4 × 3 = 12. The table also counts the parts: 3 pages, 2 extras, 6 stops of the redirects.</p>
<p>12 + 3 + 2 + 6 = 23</p>
<p>If somebody asks, &ldquo;How many requests did you send?&rdquo;, say which of the two you mean. Two colleagues have argued about this for an afternoon more than once.</p>
{run('cache')}
<p>In this output you see the same thing without JMeter. First round, three times &ldquo;downloaded&rdquo;. From the second round on &ldquo;from cache, no request&rdquo; for the two files. &ldquo;The page itself is not cached here&rdquo;, because the shop says so. On the start page there may be a new offer.</p>
{run('parallel')}
<h3>Six hands in place of one</h3>
<p>A page has pictures. If you fetch them one after another, it takes 340 ms in the example. If you have six hands, you fetch all at the same time, and it takes as long as the slowest: 65 ms.</p>
<p>Browsers have six hands per server. If you leave the tick for parallel downloads away, JMeter only has one, and you report that the page takes 340 ms. The developers open it in their browser and see 65. Both are measuring correctly, but only one of them is measuring what people experience.</p>
''', kw=['embedded resources', 'sub samples', 'cache', 'redirect 302', 'JSON POST', 'Content-Type'])

K.lesson('https', 'HTTPS, timeouts and slow networks', f'''
<h3>The registered letter</h3>
<p>An ordinary postcard can be read by everybody who gets their hands on it. A registered letter in a sealed envelope cannot. But it costs something. One has to go to the counter, show an identity card, sign.</p>
<p>https is the sealed envelope. Before the first letter both sides greet each other, show a certificate, and agree on a secret with which they will write. This is called a TLS handshake. It costs time once, at the beginning of each connection.</p>
{cfg('Settings for real sites', [
    ('Protocol', 'https', 'Port 443 is used when the port is empty'),
    ('Connect timeout', '5000', 'In HTTP Request Defaults'),
    ('Response timeout', '30000', 'Longer than your slowest normal page'),
    ('httpclient.socket.https.cps', '12800', 'In user.properties. About 100 kbit per second'),
    ('https.default.protocol', 'TLSv1.3', 'Change only if the server needs it')])}
<h3>Where the time goes</h3>
<p>In the results this time is in &ldquo;connect time&rdquo;. With http inside your own computer it is less than a millisecond. With https to a server 1,000 kilometres away it can be 100 ms. If you see that connect is large with every request, then something is not right. The connection is being opened anew each time, although one could have kept it.</p>
<p>This is like somebody who goes to the counter for each single postcard, shows their identity card, signs, goes home, and comes back with the next one.</p>
{deep('why keep-alive and the same user matter for numbers', '<p>Opening a connection takes a round trip, and https adds the TLS handshake. Browsers keep connections open and reuse them. With Use KeepAlive ticked and Same user on each iteration ticked, JMeter does the same, so connect time appears on the first request only. If you untick them, every request pays the handshake again and response times look worse than real users see.</p>')}
<p>By the way, JMeter accepts every certificate, even an expired one or one that somebody made themselves. For a person this would be dangerous. For a test tool it is practical, since test systems nearly always have certificates like this. But remember that you will therefore not notice if the real certificate is going to expire next week.</p>
<h3>Pretending to be on the train</h3>
<p>Your test runs on a fast line in the office. Your customers are sitting on a train with two bars. With the setting cps you can slow down JMeter. 12,800 characters per second are about 100 kilobits, since one character has 8 bits:</p>
<p>12,800 × 8 = 102,400 bits per second</p>
<p>This is slow. A page of 500 KB takes about 40 seconds with it.</p>
<p>Why should you do this in a load test? Not because of the time that the user sees. It is because of the server. If a customer needs 40 seconds to fetch the page, then the server has to hold the parcel out for 40 seconds. With 500 such customers 500 hands are occupied. A server which managed everything easily with quick visitors can fail because of slow ones, although they do not ask for more.</p>
''', kw=['https', 'TLS', 'timeouts', 'slow network', 'cps', 'keep-alive'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>GET and POST requests with a path and a body.</p>',
    '<p>Defaults, Header, Cookie and Cache managers at the top of the plan.</p>',
    '<p>Timeouts, embedded resources with URLs must match, redirects understood, https.</p>',
    '<p>Request mix, connection reuse and caching matched to real traffic.</p>')}
{grow('Send a POST with JSON.', 'Add the four managers.', 'Compare a run with and without the cache.')}
<h3>A second example: ordering medicines</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Mrs Nkemelu runs a pharmacy in a village. Three times a day she orders from the wholesaler. The wholesaler wants to know whether its new ordering department is good enough, and asks her to help with a test.</p>
<p>At first the wholesaler lets a computer send orders, one after another. &ldquo;Article 4471, one packet.&rdquo; Again and again. The department is very quick. Everybody is satisfied. Then the real pharmacies are connected, and on the first day nothing works.</p>
<p>Mrs Nkemelu looks at the test cards. &ldquo;None of us would order like this,&rdquo; she says, and explains.</p>
<p>First: there was no customer number on the test cards. The department treated each one as a guest order, and guest orders are waved through without a check. For a real customer they look at how much credit there is and whether she is allowed to order this medicine at all. This takes ten times as long. This was the missing cookie.</p>
<p>Second: on every test card there was a request, &ldquo;Please enclose the catalogue.&rdquo; The catalogue weighs a kilo. The test computer had fetched it 5,000 times. The whole transport department was busy with catalogues. Mrs Nkemelu has had one since January. This was the missing cache.</p>
<p>Third: some answers said, &ldquo;This department has moved, please ask at counter 6.&rdquo; The computer went to counter 6. There it was told, &ldquo;Please register first.&rdquo; The computer wrote down, &ldquo;Answer received. Success.&rdquo; 1,200 times. Not one packet had been ordered. This was the redirect without a check.</p>
<p>Fourth: once nobody answered. The computer waited. It waited all night. In the morning the report said, &ldquo;No errors after 22:14.&rdquo; It was true. There was nothing at all after 22:14. This was the missing timeout.</p>
<p>They build new test cards. With customer number, without catalogue except for the first order of a new pharmacy, with the question, &ldquo;Was the packet confirmed?&rdquo; and with the rule, &ldquo;If nobody answers within 30 seconds, write that down and go on.&rdquo;</p>
<p>And then there is something that nobody had thought of. Mrs Nkemelu orders by telephone in the evening, and the line in the village is bad. Every order takes four minutes, since everything has to be said twice. The person at the other end cannot do anything else in the meantime. There are 60 villages like hers. In the second test they let 60 people talk slowly on purpose. The department has 50 telephones.</p>
<h3>A wrong belief</h3>
<p>&ldquo;A request is a request. If I have the right address, the test is realistic.&rdquo; The address is the smallest part of it. Two requests to the same address can mean 1 ms or 300 ms of work for the server, depending on whether somebody is signed in, what is already in the cache, how large the basket is, and how fast the line is. So do not ask only, &ldquo;Which pages?&rdquo; but, &ldquo;Who is coming, and what do they have with them?&rdquo;</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Open any page in your browser, press F12, and go to the tab &ldquo;Network&rdquo;. Load the page once. Count: how many requests, how many of them go to other companies. Then load it a second time and look at how many now come from the cache. Then click on the very first one and find the six parts of the card: method, address, path, headers, cookies, body.</p>
<p>Then take the plan from this chapter and switch off one manager after another with Ctrl and T. Before each run say which line in the table will change.</p>
{recap([
    '<b>Request</b> = method, URL, headers, cookies, body. <b>Response</b> = status, headers, body.',
    '<b>Defaults</b> fill empty sampler fields. A value in the sampler wins.',
    '<b>Header Managers</b> merge. Cookie and Cache Managers do not.',
    '<b>Embedded resources</b> appear as sub samples like Home page-0.',
    '<b>Follow Redirects</b> shows each hop. Set connect and response timeouts.'],
    'Build 1.3: record a browser session with the HTTP(S) Test Script Recorder.')}
{files('Two tasks: fill a request from defaults and merge header lists.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which status code means success?', ['200', '404', '500', '503'], 0, '2xx.', '4xx and 5xx are failures.')
K.quiz('e', 'Where do you set the server once for all requests?', ['Thread Group', 'HTTP Request Defaults', 'View Results Tree', 'Constant Timer'], 1, 'Defaults.', 'Leave the sampler field empty.')
K.quiz('e', 'Which element keeps a login cookie for each user?', ['HTTP Cache Manager', 'HTTP Cookie Manager', 'HTTP Header Manager', 'DNS Cache Manager'], 1, 'Cookies.', 'Each thread has its own.')
K.quiz('m', 'The sampler says server shop.test, Defaults say localhost. Which is used?', ['localhost', 'shop.test', 'Both', 'Neither'], 1, 'Sampler wins.', 'Defaults only fill empty fields.')
K.quiz('m', 'Two Header Managers in scope set different headers. JMeter', ['Uses only the first', 'Merges them', 'Fails', 'Uses only the last'], 1, 'Headers merge.', 'Cookie and Cache Managers do not.')
K.quiz('m', 'You see Home page-0 and Home page-1 in results. They are', ['Errors', 'Sub samples: embedded resources or redirect hops', 'Other threads', 'Timers'], 1, 'Sub samples.', 'Named after the parent.')
K.quiz('m', 'How do you send a JSON body?', ['Parameters tab with Content-Type nothing', 'Body Data tab plus a Content-Type: application/json header', 'URL only', 'A cookie'], 1, 'Body Data.', 'Add the header in a Header Manager.')
K.quiz('h', 'By default how many times does JMeter retry a failed HTTP request?', ['3', '0', '1', 'Forever'], 1, 'No retry.', 'httpclient4.retrycount changes it.')
K.quiz('h', 'The HTTP Cache Manager by default keeps how many items per thread?', ['50', '500', '5000', 'Unlimited'], 2, 'maxSize.', 'Bigger needs more heap.')
K.quiz('h', 'Redirect Automatically differs from Follow Redirects because', ['It is faster', 'The client follows silently, no hop samples, and only for GET and HEAD', 'It is the same', 'It disables cookies'], 1, 'Silent.', 'Follow Redirects shows each hop.')
K.quiz('x', 'Interview: how do you make JMeter traffic look like real browsers?', ['Use more threads', 'Header, Cookie and Cache managers, keep-alive, embedded resources with a URL filter, realistic think times, and same user on each iteration where it fits', 'Use the GUI', 'Use only GET'], 1, 'Act like a browser.', 'Then compare with real traffic.')

K.calc('e', 'Defaults: http, localhost, 8080. Sampler path /health. Port in the URL?', '8080', 'From Defaults.', ['Sampler port is empty.', 'Defaults give 8080.', eq('8080')], check=8080)
K.calc('e', 'A page embeds 4 files. First visit, no cache. How many downloads?', '5', 'Page plus files.', ['1 page.', '+ 4 files.', eq('5 downloads')], check=5)
K.calc('m', '3 visits, page embeds 2 files, cache kept. Total downloads?', '5', 'Files only once.', ['Visit 1: 1 + 2 = 3.', 'Visits 2 and 3: 1 each.', eq('5 downloads')], check=5)
K.calc('m', '8 files of 50 ms each, pool of 4 parallel downloads. Time in ms?', '100', 'Two rounds.', ['8 / 4 = 2 rounds.', '2 &times; 50.', eq('100 ms')], check=100)
K.calc('h', 'A slow network of 12,800 characters per second. A 64,000 byte page takes how many seconds?', '5', 'Size over speed.', ['64,000 / 12,800.', '= 5.', eq('5 s')], check=5)
K.calc('h', 'A handshake costs 60 ms. 100 requests without keep-alive. Extra ms compared with reusing one connection?', '5940', '99 extra handshakes.', ['With keep-alive: 1 handshake.', 'Without: 100.', eq('99 &times; 60 = 5,940 ms')], check=5940)

K.assign('fill', 'e', 'Fill from defaults',
         '<p>Write <code>fill(sampler, defaults)</code>. Both are dictionaries with the same keys. Return a new dictionary that uses the sampler value when it is not empty, else the default.</p>',
         '''
def fill(sampler, defaults):
    # your code here
    pass
''', [('fill({"server": "", "port": ""}, {"server": "localhost", "port": "8080"})', {'server': 'localhost', 'port': '8080'}),
      ('fill({"server": "shop.test", "port": ""}, {"server": "localhost", "port": "8080"})', {'server': 'shop.test', 'port': '8080'})],
         '''
def fill(sampler, defaults):
    return {k: sampler.get(k) or defaults[k] for k in defaults}
''', 'or picks the first value that is not empty.', '<p>This is how HTTP Request Defaults work.</p>')
K.assign('merge', 'm', 'Merge header managers',
         '<p>Write <code>merge(outer, inner)</code>. Each is a list of (name, value) pairs. Return a dictionary with all headers. When both have the same name (ignore upper and lower case), the inner value wins. Keep the name as written in the list it comes from, lower case is fine to return.</p>',
         '''
def merge(outer, inner):
    # your code here
    pass
''', [('merge([("User-Agent", "A")], [("Content-Type", "json")])', {'user-agent': 'A', 'content-type': 'json'}),
      ('merge([("Accept", "x")], [("accept", "y")])', {'accept': 'y'}), ('merge([], [])', {})],
         '''
def merge(outer, inner):
    out = {}
    for name, value in outer + inner:
        out[name.lower()] = value
    return out
''', 'Add the outer list first, then the inner one, using lower case names.', '<p>Header names are not case sensitive in HTTP.</p>')

K.must('Sampler', 'Protocol, server, port, method, path, parameters or body data. Advanced: implementation, timeouts, embedded resources, parallel downloads.')
K.must('Defaults', 'HTTP Request Defaults fill empty fields. A sampler value wins.')
K.must('Managers', 'Header Managers merge. Cookie Manager (per thread, standard policy) and Cache Manager (per thread, 5000 items) are not merged.')
K.must('Redirects', 'Follow Redirects shows each hop as a sub sample. Redirect Automatically is silent and only for GET and HEAD.')
K.must('Real sites', 'https, connect and response timeouts, keep-alive, no retries by default, URLs must match for third party files.')

T = K.topic(
    slug='jm-http', topic='jm-http', step=(1, 'Users and requests', 'jm-b1', 'Shape the crowd of virtual users, send real HTTP requests and record a browser session.', 'Building test plans'),
    title='HTTP requests and the managers that make JMeter act like a browser', short='HTTP requests and managers', badge='1.2', minutes=45,
    lead='Every field of the HTTP Request sampler, HTTP Request Defaults, the Header, Cookie and Cache managers, embedded resources, redirects, JSON bodies and https, with a real run.',
    desc='JMeter HTTP Request sampler, method, path, parameters, body data, HTTP Request Defaults, HTTP Header Manager, HTTP Cookie Manager, HTTP Cache Manager, DNS Cache Manager, Authorization Manager, embedded resources, parallel downloads, follow redirects, keep-alive, timeouts, https, HttpClient4',
    summary='Send realistic HTTP traffic with the sampler and the HTTP config elements.',
    keywords=['HTTP Request', 'HTTP Request Defaults', 'Cookie Manager', 'Cache Manager', 'embedded resources'],
    recap='<p>Put Defaults, Header, Cookie and Cache managers at the top, leave sampler fields empty where Defaults fill them, set timeouts, and read sub samples for redirects and embedded files.</p>',
    added='2026-12-03')
