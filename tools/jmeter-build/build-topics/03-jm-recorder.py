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
<h3>The interpreter who takes notes</h3>
<p>A minister who speaks only Spanish is negotiating with a guest who speaks only Norwegian. An interpreter is sitting between them. Each sentence goes through her. In the evening somebody asks, &ldquo;What was said exactly?&rdquo; The two only remember roughly. The interpreter has everything in her pad, word for word, in the right order.</p>
<p>If you want to know what your browser and the server are saying to each other, you put somebody like this between them. In JMeter it is the HTTP(S) Test Script Recorder. In technical language somebody who sits in the middle is called a proxy.</p>
<h3>What it is good for</h3>
<p>You click on &ldquo;Sign in&rdquo;. One click. But behind it the browser perhaps sends seven requests, with 30 fields, three of which are hidden. You could look all of this up in the documentation. Or you do it once in a real browser and let somebody take notes.</p>
{viz('jmproxy')}
<h3>Watching the notes being taken</h3>
<p>In the animation there are six requests. The browser asks for the start page. The interpreter passes it on, takes the answer back, and notes it down: sampler &ldquo;/-1&rdquo;. Then the browser asks for a style sheet. It is passed on as well. The page would look ugly without it. But it is not noted down, since the pattern says, &ldquo;Leave out style sheets and pictures.&rdquo;</p>
<p>At the end: 4 samplers from 6 requests.</p>
<p>Now use the second suggestion, which deletes the pattern. All six are noted down. With a real page there are 80. Then tick &ldquo;The site uses https&rdquo; and look at the first step. Something new comes with it: a certificate. You will find out why in the next lesson.</p>
{table(['Way to create samplers', 'Best for'], [
    ['Type them by hand', 'APIs with few calls, when you know every request'],
    ['HTTP(S) Test Script Recorder', 'Web pages with many calls, forms and redirects'],
    ['Tools, Import from cURL', 'One request copied from the browser developer tools as cURL'],
    ['Write them in code (JMeter DSL)', 'Teams that keep tests in Java or Groovy code, see Pro 4']])}
<h3>When it is worth it</h3>
<p>With three calls to an interface whose names you know, typing is quicker. With a shop that has forms and hidden fields, recording is quicker. And one more thing: even if you want to write everything yourself, a recording is an excellent way of learning what is really being sent.</p>
<p>But remember the sentence with which this chapter ends. The interpreter&rsquo;s pad is not a contract. It is a draft.</p>
''', kw=['recorder', 'proxy', 'record script', 'port 8888', 'import from cURL'])

K.lesson('setup', 'Set up recording, step by step', f'''
<h3>Redirecting the post</h3>
<p>You are going on a journey and want your neighbour to look through your letters. You have to do two things. The neighbour has to know that something is coming. And the post office has to know that everything should first go to her. If you forget the second one, she sits by an empty letter box and wonders.</p>
<p>With recording it is the same. One half you set up in JMeter, the other half in the browser. If nothing appears in the recording, then it is nearly always the second half that is missing.</p>
{steps('Prepare the recorder', [
    'Start Brainy Shop with <code>python3 shop.py</code>.',
    'In JMeter choose <b>File, Templates</b>, pick <b>Recording</b>, click Create. Type <code>localhost</code> as the host to record and <code>http</code> as the scheme.',
    'Click <b>HTTP Request Defaults</b> and type Port Number 8080.',
    'Click <b>HTTP(S) Test Script Recorder</b>. Check Port is 8888. On Requests Filtering, click <b>Add suggested Excludes</b> to skip images, CSS and scripts.',
    'Press <b>Start</b>. Read the certificate message and press OK.'])}
{shot('gui-recorder.png', 'The HTTP(S) Test Script Recorder from the Recording template, before Start.')}
<h3>What the five steps do</h3>
<p>In the second step you take a template. It contains everything already, and above all a Recording Controller. This is the pad in which the notes land.</p>
<p>In the third you enter the port in the defaults. This is useful, since JMeter compares: if an address is the same as in the defaults, it leaves it out of the individual request. Then you later have 40 requests with empty fields, and change the server in one place.</p>
<p>In the fourth you see the number 8888. This is the door at which the neighbour is waiting. &ldquo;Add suggested Excludes&rdquo; enters a long pattern for pictures and the like.</p>
{shot('gui-recorder-cert.png', 'The message after the first Start: the root certificate is created in the bin folder and is valid for 7 days.')}
<h3>The message about the certificate</h3>
<p>When you start for the first time, a message appears, and most people click it away. Read it once, since it explains something important.</p>
<p>With https the letters are sealed. The interpreter would hold a sealed envelope in her hand and could not read anything. So she does something daring. She opens the browser&rsquo;s envelope, reads, puts everything into a new one, and seals it with a seal of her own. To the browser she says, &ldquo;I am the bank.&rdquo;</p>
<p>A good browser does not believe this. It says, &ldquo;I do not know your seal.&rdquo; This is precisely what it is there for, since a criminal would do the same thing. So you have to tell the browser yourself, &ldquo;This one seal, from my own JMeter, is all right.&rdquo;</p>
<p>The file is called ApacheJMeterTemporaryRootCA.crt, and it is only valid for 7 days. The short time is a protection. And you should take it out of the browser again when you have finished. As long as it is in there, anybody who has the matching key from your bin folder could pretend to be any website at all to this browser. So never give this folder to somebody else, and never import the certificate on somebody else&rsquo;s computer.</p>
{steps('Point Firefox at the recorder', [
    'Open Firefox Settings, scroll to <b>Network Settings</b>, click Settings.',
    'Choose <b>Manual proxy configuration</b>. HTTP Proxy <code>localhost</code>, Port <code>8888</code>. Tick <b>Also use this proxy for HTTPS</b>.',
    'Firefox never sends localhost through a proxy by default. For the practice shop only, open <code>about:config</code> and set <code>network.proxy.allow_hijacking_localhost</code> to true. Real sites do not need this.',
    'For https sites: Settings, Privacy and Security, Certificates, <b>View Certificates</b>, Authorities, <b>Import</b> the file <code>bin/ApacheJMeterTemporaryRootCA.crt</code> and tick Trust this CA to identify websites.',
    'Browse the journey slowly, like a real user: home page, login page, log in, account page.'])}
<h3>Why Firefox</h3>
<p>Chrome and Edge use the settings of the whole computer. If you redirect the post there, then everything goes through the neighbour: your e-mail program, the updates, the cloud. The recording is full of things that do not belong to it. Firefox has a letter box of its own. Only this browser is redirected, and everything else goes on as usual.</p>
<p>Even better is a profile of its own in Firefox, only for recording. Then the certificate stays in there as well. When you have finished, you delete the profile, and all the traces are gone.</p>
<p>The step with about:config is only needed for the practice shop. Firefox is so careful that it never sends &ldquo;localhost&rdquo; through a proxy. With a real test server you do not need this.</p>
{note('The certificate is valid for 7 days (property proxy.cert.validity). When JMeter makes a new one, remove the old one from the browser and import the new one. Remove it for good when you finish, and never install it on a computer you do not control.', 'warn')}
''', kw=['Recording template', 'Templates', 'Start recorder', 'Firefox proxy', 'ApacheJMeterTemporaryRootCA', 'certificate', 'Add suggested Excludes'])

K.lesson('result', 'What a real recording looks like', f'''
<h3>Reading the pad</h3>
<p>You have clicked for two minutes: start page, products, sign-in page, sign-in, account. Now look at what the interpreter has written.</p>
{shot('gui-recorder-float.png', 'The floating recorder window: Stop, transaction name and naming scheme.')}
<p>While you are clicking, this small window floats above everything. In it you can enter a name before each step, &ldquo;Search&rdquo;, &ldquo;Pay&rdquo;. Do this. It takes two seconds per step, and you save yourself an hour of guessing later on, when you have 40 entries that are all called /api/something.</p>
{shot('gui-recorded-tree.png', 'The Recording Controller after a real recording of five requests.')}
<p>Five entries, each with its path as a name and a number. The fields for server and port are empty. This is right, as you know.</p>
{shot('gui-recorded-post.png', 'The recorded login POST: csrf, username and password saved as fixed values.')}
<h3>The hidden field</h3>
<p>This picture is the most important one in the chapter. It shows the sign-in as it was recorded. Three fields. username: asha. password: secret. You typed these two. And a third one: csrf, with a long meaningless row of characters. You have never seen this, and you did not type it.</p>
<p>It was hidden in the sign-in page. The server put it in when it sent the page, like a cloakroom number. &ldquo;Whoever signs in has to give me back this number. Then I know that they really came from my own page and not from somewhere else.&rdquo; It is a protection against forged requests.</p>
<p>The interpreter wrote the number down faithfully. In doing so, she made a mistake that is not her fault. You will see it in the next lesson.</p>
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
<h3>The filter in the output</h3>
<p>Four samplers are left, three were skipped. The pattern .*[.](css|js|png) reads as follows: &ldquo;anything, then a dot, then css or js or png&rdquo;. Whatever matches is not noted down.</p>
<p>Leaving out pictures does not mean that they are not tested. In the previous chapter you learned that JMeter can fetch the embedded files by itself. So one request for the page is enough, and it brings the rest along. If you had recorded 60 pictures singly, you would have 60 rows in the report which nobody will read.</p>
<h3>Reading the headers that came along</h3>
<p>Below each recorded request there is a header manager with everything that the browser said about itself. Look at one of them once. There is the User-Agent with the exact version of Firefox. There is the language. There is a line &ldquo;Accept&rdquo;, which says what kind of content the browser understands. And perhaps &ldquo;Referer&rdquo;, the page from which you came.</p>
<p>Most of this is the same everywhere, and later it goes into one shared element at the top. But it tells you something about your site. If you see a line there that begins with X- or that contains the name of your company, then somebody has built in something of their own. Ask what it means before you delete it. Often it is exactly the line without which the server answers with 401.</p>
''', kw=['Recording Controller', 'recorded samplers', 'Header Manager', 'grouping', 'naming scheme', 'exclude patterns'])

rec = run_plan('recorded', REC)
K.lesson('replay', 'Replay it: why recordings break', f'''
<h3>Yesterday&rsquo;s cinema ticket</h3>
<p>Yesterday you were at the cinema. You recorded everything with a camera: how you go in, show your ticket with the number 7731, sit down. Today you want to do exactly the same again. You take the same ticket, 7731, and hold it out. The attendant looks at it. &ldquo;That one has been used.&rdquo;</p>
<p>You did everything right, precisely as yesterday. This is the mistake. The ticket was only valid once.</p>
{_result_html(rec, False, True)}
<h3>What the run really says</h3>
<p>The file was started again, just as it had been recorded. Five steps. Four are green. Number four, the sign-in, is red: 403, Forbidden. The csrf number had been used already during the recording.</p>
<p>Now look at step five, the account page. It is green! How can it be green if the sign-in failed? Look at the two sub-lines. /account-5-0: 21 ms, &ldquo;You are not signed in, go to the sign-in page.&rdquo; /account-5-1: 65 ms, the sign-in page. It came properly, with the number 200. JMeter says success.</p>
<p>So this is what a beginner reads: &ldquo;Four out of five all right, one small error.&rdquo; The truth is: nobody got to where they wanted to go. If this were a test with 1,000 users, you would have tested the sign-in page 2,000 times and the account page not once.</p>
{run('stale')}
<p>The program shows it in two lines. While recording: 200. On replaying with the old value: 403.</p>
<h3>Which values are cinema tickets</h3>
<p>Everything that the server makes fresh for each visit. The csrf number. The session. The number of the basket. The number of an order. A pass that expires after an hour. A time stamp.</p>
<p>How do you find them? There is a simple trick. Record the same journey twice, one directly after the other, and put the two files side by side. What is the same in both is fixed. What is different is a ticket. You need no knowledge of the system for this, only two eyes.</p>
<p>What one does then is called correlation. You do not take the old ticket. You take the new one that the server gives you, and show it at the next door. This is a chapter of its own, since it is the skill that separates people who record from people who test.</p>
{see('jmeter', 'jm-correlation', 'Correlation: fix the csrf token', 'Data 3: catch the token with an extractor and send it back.')}
<h3>Going through one visit step by step</h3>
<p>It is worth slowing down once and following the number on its way. You ask for the sign-in page. The server makes up a number, say 5f2a, writes it down on its side as &ldquo;given out, not yet used&rdquo;, and hides it in the page. You type name and password and press the button. The browser sends three things: name, password, 5f2a. The server looks at its list. &ldquo;5f2a, given out, not yet used, all right.&rdquo; It crosses it out and lets you in.</p>
<p>Now the recording is replayed. JMeter asks for the sign-in page. The server makes up a new number, 88c1, and hides it in the page. JMeter does not look inside. It has its notes, and in them it says 5f2a. So it sends 5f2a. The server looks at its list: &ldquo;crossed out&rdquo;. 403.</p>
<p>The right number had been in JMeter&rsquo;s hands one second earlier. It was in the answer to the previous request. Nobody told JMeter to look for it. This is all that has to be repaired, and in the chapter on correlation you need two elements for it: one that fetches the number out of the page, and a small change in the request that uses it.</p>
''', kw=['replay', 'csrf', '403 Forbidden', 'dynamic values', 'correlation', 'session id'])

K.lesson('clean', 'Clean up a recording', f'''
<h3>From the notes to the minutes</h3>
<p>Nobody sends the interpreter&rsquo;s pad to the ministry. First it is tidied up. Coughs, the waiter&rsquo;s question about the coffee and the telephone call in between are crossed out. Headings are added. Out of eleven pages come two.</p>
{steps('Clean-up checklist', [
    'Rename samplers and transaction controllers to business steps: Home, Search, Login page, Login submit, Account.',
    'Delete third party requests (analytics, ads, maps, fonts). Only test what you own or have permission for.',
    'Move common headers to one HTTP Header Manager under the Test Plan. Delete the per sampler copies you do not need.',
    'Replace recorded values: csrf and session tokens with extractors, user names with a CSV Data Set Config.',
    'Add a Response Assertion to each page and a timer for think time.',
    'Right click the Thread Group, <b>Validate</b>, and check View Results Tree.'])}
<h3>Going through the six points</h3>
<p>Names first. &ldquo;/api/v2/cart/items-17&rdquo; says nothing to anybody. &ldquo;Put into basket&rdquo; says something to everybody. The names will be in every report for years.</p>
<p>Then throw out what does not belong to you. In a real recording there are always strangers: statistics, advertising, maps, fonts. Whoever leaves them in sends 500 users per second to a company that never agreed to it. This is not a small matter. It is the point at which a test becomes an attack.</p>
<p>Then the headers. The recorder hangs a small header manager on each single request. With 40 requests there are 40, and all say nearly the same. Take one at the top, and delete the rest. But look carefully first: with a few there is something special, for example Content-Type for JSON. These stay.</p>
<p>Then the values. Replace each cinema ticket with a new one, and each &ldquo;asha&rdquo; with a name from a list. Otherwise 500 virtual users will sign in as the same person.</p>
<p>Then the checks. After each important page ask, &ldquo;Am I really there?&rdquo; With this the account page from the last lesson would have turned red.</p>
<p>Then the pauses. The recorder does not normally record how long you were reading.</p>
{gotcha('A recorded plan that passes once with one user proves little. Run it with two users at the same time: shared accounts, used tokens and cart ids show up as errors only then.')}
<p>Take this last box seriously. With one user nearly everything works. With two at the same time, the first basket is suddenly empty because the second one has paid for it. So after &ldquo;one user, one round&rdquo; comes &ldquo;two users, two rounds&rdquo;. Only then the large numbers.</p>
<h3>How long this takes</h3>
<p>Count on recording for ten minutes and tidying up for two hours. If somebody says, &ldquo;We will just quickly record it,&rdquo; then tell them these two numbers.</p>
''', kw=['clean recording', 'rename samplers', 'third party', 'variables', 'validate'])

K.lesson('curl', 'Import one request from cURL', f'''
<h3>A single sentence from the conversation</h3>
<p>Sometimes you do not need the whole pad. You only want to know, &ldquo;What exactly did he say about the price?&rdquo;</p>
<p>The browser can already tell you. Open the developer tools with F12, go to Network, right-click on a request, Copy as cURL. In the clipboard you now have a complete sentence: address, headers, body, everything. In JMeter you choose Tools, Import from cURL, paste it, and have a finished request.</p>
{term(["$ curl 'http://localhost:8080/api/login' -H 'Content-Type: application/json' --data-raw '{\"username\":\"asha\",\"password\":\"secret\"}'",
       '{"token": "...", "expiresIn": 3600, "user": "asha"}'], 'A curl command you can paste into Tools, Import from cURL')}
<h3>Reading the command</h3>
<p>curl is a small program with which one can send requests from the terminal. After it comes the address. -H is a header, here &ldquo;the enclosed sheet is JSON&rdquo;. --data-raw is the sheet itself. The method POST is not written there, but it follows from the fact that there is something enclosed.</p>
<p>The answer comes back immediately: a pass, how long it is valid, and whose it is.</p>
<p>This way is also good when a developer sends you a request in the chat. &ldquo;Look, with this it crashes.&rdquo; You paste it in and have it in your test within ten seconds.</p>
{note('Copied curl commands often contain your own cookies and tokens. Remove them before you share the plan or commit it to Git.', 'warn')}
<p>Take care with one thing. In such a copied command there are your own cookies and your own pass. Whoever has it can act in your name until it expires. So never post it in a public forum without first crossing out the secret parts.</p>
''', kw=['Import from cURL', 'Copy as cURL', 'developer tools', 'Network tab'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Record a journey with the Recording template.</p>',
    '<p>Proxy and certificate set up, excludes, naming, the floating window.</p>',
    '<p>Clean, correlate, parameterise and validate every recording.</p>',
    '<p>Use recordings and HAR files only to study traffic, then keep plans small and readable in Git.</p>')}
{grow('Record the Brainy Shop login.', 'Replay it and find the 403.', 'Clean it up after the correlation chapter.')}
<h3>A second example: learning grandmother&rsquo;s bread</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Farah wants to bake bread as her grandmother does. Her grandmother has no recipe. &ldquo;I just do it,&rdquo; she says. So Farah puts herself next to her in the kitchen with a notebook and writes down everything. This is the recording.</p>
<p>In the evening there are four pages. &ldquo;Takes flour from the blue tin. Telephone rings, talks to Aunt Salma for ten minutes. 3 handfuls. Water, lukewarm. Looks out of the window. The dough is left standing until the news. Oven at the third mark. Shoos the cat off the chair.&rdquo;</p>
<p>The next day Farah does precisely what is written there. She takes flour from the blue tin. It has rice in it. Her grandmother had refilled it in the morning. The dough stands until the news. But today is Sunday, and the news comes an hour later. The bread is as flat as a plate.</p>
<p>She did not make any mistake. She copied values that only applied on that day. &ldquo;The blue tin&rdquo; and &ldquo;until the news&rdquo; were yesterday&rsquo;s cinema tickets. What her grandmother really did was, &ldquo;Take the tin with the flour, look inside first,&rdquo; and, &ldquo;Until the dough is twice as large.&rdquo;</p>
<p>So Farah goes a second time and takes notes again. Then she lays the two sheets side by side. &ldquo;3 handfuls&rdquo; is on both. &ldquo;Lukewarm water&rdquo; on both. &ldquo;Blue tin&rdquo; on one, &ldquo;glass jar&rdquo; on the other. &ldquo;Until the news&rdquo; on one, &ldquo;until I have done the ironing&rdquo; on the other. Wherever they differ, she asks, and gets the rule behind it.</p>
<p>Then she tidies up. Aunt Salma and the cat are crossed out. Each step gets a name: &ldquo;Mix&rdquo;, &ldquo;Let rise&rdquo;, &ldquo;Shape&rdquo;, &ldquo;Bake&rdquo;. After &ldquo;Let rise&rdquo; she writes a check: &ldquo;Press with a finger. If the dent slowly comes back, it is ready.&rdquo; Without this check she would have put the flat dough into the oven again.</p>
<p>In the end it is half a page. She gives it to her brother, who has never baked. He bakes two loaves at the same time, for a party. And there it goes wrong once more: there is only one bowl. Nobody had noticed that, since one loaf had always been enough. She adds a line.</p>
<p>&ldquo;And you need so many days for this?&rdquo; asks her grandmother. &ldquo;I do it in an hour.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;We will record it, then we have the test.&rdquo; After recording you have the words of a conversation which took place once. A test is a conversation that can take place a thousand times, with different people, and that notices when it goes wrong. In between there are names, throwing out strangers, fresh tickets, a list of users, checks and pauses. If somebody tells you that their tool does this by itself, ask them to replay the recording with two users at the same time, tomorrow.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Record a visit to Brainy Shop: start page, products, sign-in, account. Do it twice, one after the other, and save both. Then open both files in a text editor, look for the word csrf, and compare. After that go through the six points for tidying up and tick them off. At the end count how many lines the file had before and how many it has afterwards.</p>
<p>When you have finished, remove the certificate from Firefox, or delete the profile. Get used to this from the very first time.</p>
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
