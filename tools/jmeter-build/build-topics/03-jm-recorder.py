# Build 1.3: record a script. Facts from the JMeter 5.6.3 "HTTP(S) Test Script Recorder" step by step tutorial
# (Templates, Recording template, port 8888, ApacheJMeterTemporaryRootCA.crt in bin, browser manual proxy) and the
# component reference (proxy.cert.validity default 7 days, dynamic certificates per host, keytool), and the curl page
# (Tools, Import from cURL). The screenshots and screens/recorded.jmx come from a real recording made under Xvfb:
# the recorder was started in the JMeter GUI and real requests were sent through it to Brainy Shop. The replay below
# is a real CLI run of that saved file.
import os
from cvkit import Kit, ladder, note, deep, table, viz, eq, steps
from coreaikit import recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see, term, cfg, gotcha, shot, run_plan, _result_html, write_file

chapter('jm-recorder')
K = Kit()

REC = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'screens', 'recorded.jmx'), encoding='utf-8').read()
write_file('recorded.jmx', REC)

K.code('filter', r'''
# The recorder skips requests whose URL matches an exclude pattern (a regular expression)
import re
exclude = [r".*\.(css|js|png|svg|ico|woff2?)", r".*google-analytics.*"]
seen = ["/", "/static/shop.css", "/static/logo.svg", "/login", "/login",
        "https://www.google-analytics.com/collect", "/account"]
kept = [u for u in seen if not any(re.fullmatch(p, u) for p in exclude)]
for i, u in enumerate(kept, 1):
    print(f"sampler {u}-{i}")
print(len(seen) - len(kept), "requests filtered out")
''')

K.code('stale', r'''
# Why a recorded login fails on replay: the csrf token is used once, then the server forgets it
server_tokens = set()
def get_login_page(token):
    server_tokens.add(token)
def post_login(token):
    if token in server_tokens:
        server_tokens.discard(token)
        return 200
    return 403

recorded = "a82f579c2f93b905"           # the value saved in the recorded sampler
get_login_page(recorded)                  # during recording
print("while recording:", post_login(recorded))
get_login_page("5d0e9b7c1a2f4e88")        # replay: the server sends a NEW token
print("replay with the old value:", post_login(recorded))
''')

K.lesson('why', 'Why record a script', f'''
{talk('Writing every request by hand is slow when a page makes many calls. The HTTP S Test Script Recorder watches you click through the site in a real browser and writes the samplers for you. It works as a proxy. A proxy is a middle man: the browser sends every request to JMeter on port 8888, JMeter passes it to the site, sends the answer back to the browser, and saves a copy as an HTTP Request sampler. It is a starting point, not a finished test. A recording always needs cleaning, as you will see at the end of this chapter.')}
{viz('jmproxy')}
{table(['Way to create samplers', 'Best for'], [
    ['Type them by hand', 'APIs with few calls, when you know every request'],
    ['HTTP(S) Test Script Recorder', 'Web pages with many calls, forms and redirects'],
    ['Tools, Import from cURL', 'One request copied from the browser developer tools as cURL'],
    ['Write them in code (JMeter DSL)', 'Teams that keep tests in Java or Groovy code, see Pro 4']])}
''', kw=['recorder', 'proxy', 'record script', 'port 8888', 'import from cURL'])

K.lesson('setup', 'Set up recording, step by step', f'''
{talk('First create the plan from the Recording template. It already has User Defined Variables, HTTP Request Defaults, a Cookie Manager, a Thread Group with a Recording Controller, and the recorder itself. Fill in the host you want to record, here localhost. Then click the recorder and press Start. The first time, JMeter creates a root certificate called Apache JMeter Temporary Root C A in the bin folder and shows a message. That certificate is only needed for https sites. Next, tell the browser to use the proxy. Firefox is the easiest because it has its own proxy setting and its own certificate store, so the rest of your computer is not affected.')}
{steps('Prepare the recorder', [
    'Start Brainy Shop with <code>python3 shop.py</code>.',
    'In JMeter choose <b>File, Templates</b>, pick <b>Recording</b>, click Create. Type <code>localhost</code> as the host to record and <code>http</code> as the scheme.',
    'Click <b>HTTP Request Defaults</b> and type Port Number 8080.',
    'Click <b>HTTP(S) Test Script Recorder</b>. Check Port is 8888. On Requests Filtering, click <b>Add suggested Excludes</b> to skip images, CSS and scripts.',
    'Press <b>Start</b>. Read the certificate message and press OK.'])}
{shot('gui-recorder.png', 'The HTTP(S) Test Script Recorder from the Recording template, before Start.')}
{shot('gui-recorder-cert.png', 'The message after the first Start: the root certificate is created in the bin folder and is valid for 7 days.')}
{steps('Point Firefox at the recorder', [
    'Open Firefox Settings, scroll to <b>Network Settings</b>, click Settings.',
    'Choose <b>Manual proxy configuration</b>. HTTP Proxy <code>localhost</code>, Port <code>8888</code>. Tick <b>Also use this proxy for HTTPS</b>.',
    'Firefox never sends localhost through a proxy by default. For the practice shop only, open <code>about:config</code> and set <code>network.proxy.allow_hijacking_localhost</code> to true. Real sites do not need this.',
    'For https sites: Settings, Privacy and Security, Certificates, <b>View Certificates</b>, Authorities, <b>Import</b> the file <code>bin/ApacheJMeterTemporaryRootCA.crt</code> and tick Trust this CA to identify websites.',
    'Browse the journey slowly, like a real user: home page, login page, log in, account page.'])}
{note('The certificate is valid for 7 days (property proxy.cert.validity). When JMeter makes a new one, remove the old one from the browser and import the new one. Remove it for good when you finish, and never install it on a computer you do not control.', 'warn')}
''', kw=['Recording template', 'Templates', 'Start recorder', 'Firefox proxy', 'ApacheJMeterTemporaryRootCA', 'certificate', 'Add suggested Excludes'])

K.lesson('result', 'What a real recording looks like', f'''
{talk('While recording, JMeter shows a small floating window with a Stop button and the sampler naming settings, so you can name steps as you go. When you stop, look in the Recording Controller. The recording below was made with real requests to Brainy Shop through the recorder: the home page, the product list, the login page, the login form post and the account page. Each sampler is named after its path and a number. Server name and port are empty, because they match the HTTP Request Defaults. Each sampler has its own Header Manager with the headers the browser sent. Open the login post and look at the parameters: the csrf token was saved as a fixed value.')}
{shot('gui-recorder-float.png', 'The floating recorder window: Stop, transaction name and naming scheme.')}
{shot('gui-recorded-tree.png', 'The Recording Controller after a real recording of five requests.')}
{shot('gui-recorded-post.png', 'The recorded login POST: csrf, username and password saved as fixed values.')}
{cfg('Recorder settings worth knowing', [
    ('Port', '8888', 'Where the browser sends its requests'),
    ('HTTPS Domains', '(empty)', 'Optional list of hosts to make certificates for'),
    ('Target Controller', 'Use Recording Controller', 'Where new samplers go'),
    ('Grouping', 'Put each group in a new transaction controller', 'Requests close in time become one page'),
    ('Capture HTTP Headers', 'ticked', 'Adds a Header Manager to each sampler'),
    ('Naming scheme', 'Transaction name or Prefix', 'How samplers are named'),
    ('Create new transaction after request (ms)', '(empty)', 'Gap that starts a new group'),
    ('URL Patterns to Exclude', '.*[.](css|js|png)', 'Requests to skip')])}
{run('filter')}
''', kw=['Recording Controller', 'recorded samplers', 'Header Manager', 'grouping', 'naming scheme', 'exclude patterns'])

rec = run_plan('recorded', REC)
K.lesson('replay', 'Replay it: why recordings break', f'''
{talk('Now the most important lesson about recording. The saved file was replayed in CLI mode against the same shop. Four requests passed, but the login post failed with 403 Forbidden. Why? The login page gives a new csrf token every time, and the server accepts each token only once. The recording saved the token from the recording session, which the server had already used. Any value that the server makes fresh for every visit, like csrf tokens, session ids, cart ids or order numbers, must be caught from a response and sent back. That is called correlation, and it is the next big skill in this subject. Notice also that the account page still passed with 200: after the failed login it redirected to the login page, which answered 200 OK. Only an assertion would have caught that.')}
<div class="py-dlrow"><a class="py-dl" href="./files/jm-recorder/recorded.jmx" download>Download recorded.jmx</a><span>The real file saved by the recorder. Run it with <code>jmeter -n -t recorded.jmx -l results.jtl</code> while Brainy Shop is running.</span></div>
{_result_html(rec, False, True)}
{run('stale')}
{see('jmeter', 'jm-correlation', 'Correlation: fix the csrf token', 'Data 3: catch the token with an extractor and send it back.')}
''', kw=['replay', 'csrf', '403 Forbidden', 'dynamic values', 'correlation', 'session id'])

K.lesson('clean', 'Clean up a recording', f'''
{talk('Treat a recording like a rough draft. Give every sampler a clear name like Login submit, because names become the rows of every report. Delete requests to other sites such as analytics, ads and fonts, because you must not load test servers you do not own. Remove most of the recorded Header Managers and keep one shared Header Manager at the top. Replace fixed values with variables: user names from a CSV file, tokens from extractors. Add assertions to every important page. Add think time between pages. Finally validate with one thread and View Results Tree.')}
{steps('Clean-up checklist', [
    'Rename samplers and transaction controllers to business steps: Home, Search, Login page, Login submit, Account.',
    'Delete third party requests (analytics, ads, maps, fonts). Only test what you own or have permission for.',
    'Move common headers to one HTTP Header Manager under the Test Plan. Delete the per sampler copies you do not need.',
    'Replace recorded values: csrf and session tokens with extractors, user names with a CSV Data Set Config.',
    'Add a Response Assertion to each page and a timer for think time.',
    'Right click the Thread Group, <b>Validate</b>, and check View Results Tree.'])}
{gotcha('A recorded plan that passes once with one user proves little. Run it with two users at the same time: shared accounts, used tokens and cart ids show up as errors only then.')}
''', kw=['clean recording', 'rename samplers', 'third party', 'variables', 'validate'])

K.lesson('curl', 'Import one request from cURL', f'''
{talk('Sometimes you only need one or two API calls. Open the developer tools of your browser, go to the Network tab, right click a request and choose Copy as cURL. In JMeter open Tools, Import from cURL, paste it, and click Create Test Plan. JMeter makes an HTTP Request with the same method, URL, headers and body. You can paste several curl commands at once, or load them from a file.')}
{term(["$ curl 'http://localhost:8080/api/login' -H 'Content-Type: application/json' --data-raw '{\"username\":\"asha\",\"password\":\"secret\"}'",
       '{"token": "...", "expiresIn": 3600, "user": "asha"}'], 'A curl command you can paste into Tools, Import from cURL')}
{note('Copied curl commands often contain your own cookies and tokens. Remove them before you share the plan or commit it to Git.', 'warn')}
''', kw=['Import from cURL', 'Copy as cURL', 'developer tools', 'Network tab'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner records and replays. A student sets up Firefox and the certificate and filters static files. A professional cleans every recording, correlates dynamic values and adds assertions. An expert records only to learn the traffic, then writes a short, clean plan by hand or in code.')}
{ladder(
    '<p>Record a journey with the Recording template.</p>',
    '<p>Proxy and certificate set up, excludes, naming, the floating window.</p>',
    '<p>Clean, correlate, parameterise and validate every recording.</p>',
    '<p>Use recordings and HAR files only to study traffic, then keep plans small and readable in Git.</p>')}
{grow('Record the Brainy Shop login.', 'Replay it and find the 403.', 'Clean it up after the correlation chapter.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Recorder</b> = a proxy on port 8888 that saves each browser request as a sampler.',
    '<b>Recording template</b> gives Defaults, Cookie Manager, Recording Controller and the recorder.',
    '<b>https</b> needs ApacheJMeterTemporaryRootCA.crt imported in the browser. Valid 7 days.',
    '<b>Replay breaks</b> on values the server makes fresh, like csrf tokens. Fix with correlation.',
    '<b>Clean up</b>: names, third party calls, headers, variables, assertions, timers.'],
    'Build 2.1: logic controllers.')}
{files('Two tasks: filter recorded URLs and find recorded values that need correlation.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'The recorder works as a', ['Database', 'Proxy between browser and site', 'Load balancer', 'Listener'], 1, 'Middle man.', 'Port 8888 by default.')
K.quiz('e', 'Which template creates a plan ready for recording?', ['Recording', 'JDBC', 'Think Time', 'FTP'], 0, 'File, Templates.', 'It includes a Recording Controller.')
K.quiz('e', 'Default recorder port?', ['8080', '8888', '443', '4445'], 1, '8888.', 'The browser proxy must use the same port.')
K.quiz('m', 'Why import ApacheJMeterTemporaryRootCA.crt in the browser?', ['To speed up', 'So the browser trusts the certificates JMeter makes for https sites', 'For http sites', 'To save results'], 1, 'https only.', 'Valid 7 days by default.')
K.quiz('m', 'Recorded samplers have empty Server Name. Why?', ['A bug', 'The values match HTTP Request Defaults, so they were left out', 'The server was down', 'They are disabled'], 1, 'Defaults fill them.', 'Change the server once in Defaults.')
K.quiz('m', 'What does Add suggested Excludes do?', ['Removes samplers', 'Adds patterns that skip images, CSS, scripts and similar files', 'Deletes headers', 'Stops recording'], 1, 'Filtering.', 'Fewer, cleaner samplers.')
K.quiz('m', 'You need one API call from the browser. Fastest way?', ['Record everything', 'Copy as cURL in developer tools, then Tools, Import from cURL', 'Write Java', 'Use a CSV file'], 1, 'cURL import.', 'It keeps method, headers and body.')
K.quiz('h', 'The replay of a recorded login gets 403. Most likely reason?', ['Wrong port', 'A one-time csrf token was saved as a fixed value', 'Too many users', 'Missing timer'], 1, 'Dynamic value.', 'Correlate it.')
K.quiz('h', 'After the failed login, the account page still passed with 200. Why?', ['The login worked', 'It redirected to the login page, which answered 200, and there was no assertion', 'Caching', 'Retries'], 1, 'No assertion.', 'Check page content, not only codes.')
K.quiz('h', 'Why delete analytics requests from a recording?', ['They are slow', 'You must not load test third party servers, and they distort results', 'JMeter cannot send them', 'They need https'], 1, 'Not yours.', 'Only test what you own.')
K.quiz('x', 'Interview: how do you turn a recording into a reliable load test?', ['Run it as it is', 'Rename steps, remove third party calls, share headers, correlate dynamic values, parameterise users, add assertions and think time, validate with one then two users', 'Increase threads', 'Record again'], 1, 'Clean and correlate.', 'A recording is a draft.')

K.calc('e', 'Browser made 30 requests, 22 were images, CSS and scripts and excluded. Samplers?', '8', 'Subtract.', ['30.', '- 22.', eq('8 samplers')], check=8)
K.calc('e', 'Certificate validity 7 days. Made on day 1. Last valid day?', '7', 'Seven days.', ['Day 1 plus 6 more.', 'Valid through day 7.', eq('day 7')], check=7)
K.calc('m', '5 samplers recorded, 1 fails on replay. Error percent?', '20', 'Fail over total.', ['1 / 5.', '&times; 100.', eq('20%')], check=20)
K.calc('m', 'Recorded plan of 12 samplers, 4 with dynamic values. Share needing correlation in percent?', '33.3', 'Part over whole.', ['4 / 12.', '= 0.333.', eq('33.3%')], check=33.3)
K.calc('h', 'Grouping with a 2,000 ms gap. Requests at 0, 300, 2,800, 3,000, 6,000 ms. How many groups?', '3', 'New group after a gap over 2 s.', ['0 and 300 together.', '2,800 and 3,000 together (gap 2,500).', eq('6,000 alone: 3 groups')], check=3)
K.calc('h', 'A page loads 40 files in recording, but only 6 are your own API calls. Requests JMeter should send per page?', '6', 'Only yours.', ['Drop 34 static or third party files.', 'Keep 6 API calls (plus embedded resources if you choose to).', eq('6')], check=6)

K.assign('filt', 'e', 'Filter recorded URLs',
         '<p>Write <code>kept(urls, patterns)</code>. Return the URLs that match none of the regular expressions (use <code>re.fullmatch</code>).</p>',
         '''
import re

def kept(urls, patterns):
    # your code here
    pass
''', [('kept(["/", "/a.css", "/login"], [r".*\\.css"])', ['/', '/login']), ('kept(["/x.png"], [r".*\\.(png|svg)"])', []), ('kept(["/"], [])', ['/'])],
         '''
import re

def kept(urls, patterns):
    return [u for u in urls if not any(re.fullmatch(p, u) for p in patterns)]
''', 'A URL stays if no pattern matches it fully.', '<p>This is what URL Patterns to Exclude does.</p>')
K.assign('dyn', 'm', 'Find values to correlate',
         '<p>Write <code>dynamic(run1, run2)</code>. Each is a dictionary of parameter name to value from two recordings of the same journey. Return a sorted list of names whose value changed. Those need correlation.</p>',
         '''
def dynamic(run1, run2):
    # your code here
    pass
''', [('dynamic({"csrf": "a1", "username": "asha"}, {"csrf": "b7", "username": "asha"})', ['csrf']),
      ('dynamic({"q": "pen"}, {"q": "pen"})', []), ('dynamic({"sid": "1", "cart": "C1"}, {"sid": "2", "cart": "C9"})', ['cart', 'sid'])],
         '''
def dynamic(run1, run2):
    return sorted(k for k in run1 if run1[k] != run2.get(k))
''', 'Compare value by value.', '<p>Recording twice and comparing is a classic way to find dynamic values.</p>')

K.must('Recorder', 'HTTP(S) Test Script Recorder is a proxy on port 8888. File, Templates, Recording creates the plan.')
K.must('Browser', 'Firefox manual proxy localhost 8888, also for HTTPS. Import bin/ApacheJMeterTemporaryRootCA.crt for https. Valid 7 days.')
K.must('Settings', 'Target controller, grouping, capture headers, naming scheme, Add suggested Excludes.')
K.must('Replay', 'Recorded one-time values like csrf tokens fail on replay (403). Correlate them.')
K.must('Clean up', 'Rename, drop third party calls, share headers, variables, assertions, think time, validate. Tools, Import from cURL for single calls.')

T = K.topic(
    slug='jm-recorder', topic='jm-recorder', step=(1, 'Users and requests', 'jm-b1', 'Shape the crowd of virtual users, send real HTTP requests and record a browser session.', 'Building test plans'),
    title='Record a script with the HTTP(S) Test Script Recorder', short='Record a script', badge='1.3', minutes=40,
    lead='Set up the recorder and Firefox step by step, see a real recording of Brainy Shop, watch its replay fail on a csrf token, and learn how to clean any recording.',
    desc='JMeter HTTP(S) Test Script Recorder, Recording template, proxy port 8888, Firefox proxy, ApacheJMeterTemporaryRootCA, certificate, Recording Controller, grouping, naming scheme, exclude patterns, replay, csrf, correlation, clean recording, Import from cURL',
    summary='Record a browser journey, replay it and clean it into a reliable test.',
    keywords=['recorder', 'proxy 8888', 'certificate', 'replay', 'Import from cURL'],
    recap='<p>Record through the proxy, replay to find dynamic values, then clean and correlate before any load test.</p>',
    added='2026-12-03')
