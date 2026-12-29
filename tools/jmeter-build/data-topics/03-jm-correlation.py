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
<h3>A letter that goes to and fro</h3>
<p>You are renting a flat. The agency writes, &ldquo;Please quote reference R-5512 in your reply.&rdquo; You answer with R-5512. Then comes, &ldquo;Thank you. For the viewing please quote appointment code V-88.&rdquo; You write V-88. At the viewing you get a form with a number that you have to enter in the contract.</p>
<p>If a friend of yours wants to rent a flat as well and simply copies your letters, he will not get far. The agency says, &ldquo;R-5512? That is somebody else.&rdquo; The words of your letters were right. The numbers were yours.</p>
<p>This is correlation. The word means that one thing belongs to another: the number in my answer to the number in your letter. In a load test it means catching what the server has just given to this one user and sending it back at the right place.</p>
<p>You know the tool for this already. It is the extractor from the last chapter. This chapter is about something else: how to find out what has to be caught, and how a complete journey becomes one that works for a thousand people at the same time.</p>
{viz('jmcorr')}
<h3>One user goes shopping</h3>
<p>In the animation a user goes through six stations. The sign-in page gives a csrf number. The sign-in gives a cookie. The sign-in to the interface gives a pass, the token. The basket gives a basket number. The order gives an order number.</p>
<p>If everything is set to &ldquo;extracted&rdquo;, each value is taken along, and at the end there is ORD-00042.</p>
<p>Now set the csrf to &ldquo;recorded&rdquo;. The second step fails with 403. Then set it back and take the old basket number. This time everything goes well for a long time, and only the last step fails, with 400. This is important: the error does not appear where the value was fetched but where it is used. So if step 6 is red, you often have to look at step 5.</p>
{table(['Dynamic value', 'Where it appears', 'How JMeter carries it'], [
    ['csrf token', 'Hidden input in the login form', 'Regular Expression or Boundary Extractor, then <code>${csrf}</code> in the form'],
    ['Session cookie', 'Set-Cookie header of the login answer', 'HTTP Cookie Manager, automatically'],
    ['Bearer token', 'JSON body of the login API', 'JSON Extractor <code>$.token</code>, then a Header Manager'],
    ['Cart or order id', 'JSON body of the create call', 'JSON Extractor <code>$.cartId</code>, then the next body'],
    ['ViewState, nonce, timestamps', 'Hidden fields, URLs', 'Extractor, or a function like <code>${__time()}</code>']])}
<h3>Who looks after what</h3>
<p>Look at the column on the right. One line in it says &ldquo;automatically&rdquo;. The session cookie is looked after by the cookie manager, without any work on your part. Many beginners fetch it by hand with a complicated pattern, and then there are two that contradict each other. Everything that comes as a cookie belongs to the cookie manager.</p>
<p>For the rest you need an extractor each time.</p>
{note('Think of a cinema ticket. The ticket number printed today does not open the door tomorrow. Your script must collect a new ticket every time, the same way every visitor does.', 'tip')}
''', kw=['correlation', 'dynamic value', 'csrf', 'session', 'bearer token', 'replay'])

K.lesson('spot', 'Find what needs correlation', f'''
<h3>Two photographs of the same room</h3>
<p>In children&rsquo;s magazines there is a puzzle: &ldquo;Find the seven differences.&rdquo; Two pictures, nearly the same. You look from one to the other. The lamp. The cat. The number on the clock.</p>
<p>This is precisely how one finds dynamic values. One does not need to know anything about the system. One only needs two pictures. So carry out the same journey twice, with the same clicks and the same inputs, and put the two recordings next to each other.</p>
{run('spot')}
<h3>Reading the comparison</h3>
<p>The program has done this. csrf: changed. token: changed. cartId: changed. username and productId: the same.</p>
<p>Three values have to be caught. Two can remain as they are, or come from a list.</p>
<p>If you have two .jmx files, you can compare them with any program that shows differences between texts. In most cases ten lines or so are marked, and three or four of them are real. The rest are time stamps, which often nobody checks.</p>
{steps('Find and fix one dynamic value', [
    'Replay the recorded script with one thread and View Results Tree. Look for the first red sample.',
    'Open its Request tab. Find the value that looks random, like a long hex string.',
    'Search earlier responses for that value. In View Results Tree choose <b>Search</b> at the top, type the start of the value, and tick Response data.',
    'Add an extractor as a child of the sampler whose response has it. Test the expression with the testers.',
    'Replace the hard coded value in the later request with <code>${name}</code>.',
    'Replay again. Repeat until every sample is green and every assertion passes.'])}
<h3>From the red shield to the source</h3>
<p>The steps describe detective work. Something is red. Which value in this request looks as if nobody had made it up? &ldquo;a82f579c2f93b905&rdquo;: no human being types this. So that is the suspect.</p>
<p>Where did it come from? It must have been in an earlier answer, since you never typed it. Take the first eight characters and search all the earlier answers for it. The first place in which it occurs is the birthplace. Below this request belongs the extractor.</p>
<p>And note the last step: &ldquo;Repeat until everything is green.&rdquo; After the first repair the next red one comes, further back. This does not mean that you have made something worse. You have got further. It is like in a chain of locked rooms. Behind the first door is the second.</p>
{gotcha('A green sample is not proof. A login with a wrong csrf may answer 200 with an error page. Add a Response Assertion for text only a logged in user sees, like Welcome.')}
<p>If you do not have an assertion, then you cannot trust the green ones. Some servers answer a wrong number politely with 200 and the sign-in page.</p>
<h3>An inventory before the repair</h3>
<p>Before you build in the first extractor, make a small table on paper with four columns: name of the value, where it is born, where it is needed, who carries it. For the visit to the shop it looks like this.</p>
<p>csrf: born on the sign-in page, needed when the form is sent, carried by a regular expression extractor. Session: born in the answer to the form, needed on every page afterwards, carried by the cookie manager. token: born in the sign-in to the interface, needed for the basket and the order, carried by a JSON extractor. cartId: born when the basket is created, needed in the order, carried by a JSON extractor. orderId: born in the order, needed by nobody. You only fetch it in order to write it into the log.</p>
<p>Five lines, and the plan is as good as finished. The table has one more advantage. If something turns red in half a year, you do not have to understand the whole plan. You look up in the table where the value of this step is born, and check this one place.</p>
''', kw=['find dynamic values', 'compare recordings', 'search response', 'View Results Tree search'])

K.lesson('fail', 'Real run: the recorded script fails', f'''
<h3>The friend who copied the letters</h3>
<p>Here is the friend. He has your complete correspondence and sends it off again, word for word. This run shows precisely what comes back.</p>
{jplan('corr-raw', 'Replay without correlation', RAW, notes=[
    ('Send login form', f'csrf is the recorded value {OLD_CSRF}. The shop accepts each csrf once, so it answers 403.'),
    ('My account', 'No SESSION cookie, so the shop redirects to /login and the text Hello is missing.'),
    ('Add to cart', 'The recorded bearer token is unknown today, so the shop answers 401.'),
    ('Place order', 'Old token and old cartId, so 401 again.')], expect_fail=True)}
<h3>Four times red, one single reason</h3>
<p>5 steps, 4 errors, 80%. Go through them slowly, because every one of these messages will be in front of you sometime.</p>
<p>&ldquo;Login page&rdquo;: green, 44 ms. For this one needs no number. Anybody may look at the door.</p>
<p>&ldquo;Send login form&rdquo;: 403. The number had already been used. The message of the assertion says that the text Welcome was missing.</p>
<p>&ldquo;My account&rdquo;: 86 ms and red, but look at the code: 200! The server sent the friend to the sign-in page, politely. Only the assertion noticed, &ldquo;Hello&rdquo; was missing. Without it this line would have been green.</p>
<p>&ldquo;Add to cart&rdquo;: 401. The pass is from last week.</p>
<p>&ldquo;Place order&rdquo;: 401 as well.</p>
<p>A beginner writes four tickets for the developers. Somebody who understands correlation sees one thing: two values are missing, csrf and token. Everything else follows from these. So always repair the first red one, and only this one. Then let it run again. Usually half of the others disappear by themselves.</p>
{note('The table shows My account-0 and My account-1. Those are the two halves of the redirect: -0 is the 302 answer from /account and -1 is the login page it led to. Both are green, but the parent My account fails because the text Hello is missing. This is why the error rate is 4 failed rows out of 7.', 'tip')}
<h3>How to tell such an error from a real one</h3>
<p>If you report 80% errors to the developers and it was your own plan, they will believe you a little less the next time. So check three things before you send a message to anybody.</p>
<p>Does it also happen with one single user? If a request already fails when nobody else is there, then it has nothing to do with load.</p>
<p>Does it happen from the very first round on? A server that is overloaded is all right in the beginning and becomes bad later. An old number is wrong from the first second.</p>
<p>And does the same thing work in the browser? If you can sign in by hand without any trouble while the test is getting 403, then the server is healthy.</p>
<p>Three times yes means: the plan. The numbers 400, 401 and 403 nearly always belong to this group. 500, 502, 503 and timeouts belong to the other.</p>
''', kw=['replay failure', '403', '401', 'hard coded value'])

K.lesson('fix', 'Real run: the correlated script passes', f'''
<h3>The friend learns to read</h3>
<p>Now he does not copy any more. He reads each letter, underlines the number, and writes it into his reply. The text is the same as before.</p>
{jplan('corr-fixed', 'Replay with correlation', FIXED, notes=[
    ('Login page', 'Catch csrf with name="csrf" value="([0-9a-f]+)".'),
    ('Send login form', 'Sends csrf=${csrf}. Assertion checks Welcome.'),
    ('My account', 'The Cookie Manager sends SESSION. Assertion checks Hello.'),
    ('API login', 'JSON Extractor $.token.'),
    ('Add to cart', 'Header Authorization: Bearer ${token}. Saves $.cartId.'),
    ('Place order', 'Body uses ${cartId}. Assertion checks PLACED and saves $.orderId.'),
    ('Show values', 'Logs each thread and its own values.')])}
<h3>Reading the good run</h3>
<p>Two users, two rounds each. In the last line it says 28 samples and 0 errors.</p>
<p>Every row has 4. This is 2 × 2, so everybody got through to the end every time. Before, nobody had got past the second step.</p>
<p>&ldquo;Web login&rdquo; and &ldquo;API checkout&rdquo; are stopwatches over several requests, you know them. 165 ms for signing in on the website, 192 for the purchase. These are the numbers that a customer feels.</p>
<p>Have a look at the times of the individual steps. 38, 64, 63, 64, 64, 63. In the first run they were similar: 44, 65, 63. A refusal takes just as long as an acceptance. So nobody could have seen from the times that the first run was worthless. If you only show the boss a curve with response times, then both look the same.</p>
{show('Show values (JSR223 Sampler, Groovy)', SHOW, lang='groovy')}
{run('flow')}
<h3>Everybody has their own</h3>
<p>The small script writes the values of each user into the log. They are all different, although the plan is the same for everybody. This works because variables are pockets and not a notice board. User 1 does not know anything about the csrf of user 2.</p>
<p>Try to imagine what would happen if the token were a property, so on the board. User 1 signs in and writes theirs on it. User 2 signs in and writes over it. Now both go shopping with the pass of user 2, and both put something into the same basket. In the results everything might even be green. But you would have tested one customer and not two.</p>
<h3>The repair in slow motion</h3>
<p>From the bad plan to the good one there were only a few steps, and they are always the same.</p>
<p>First step: an extractor below &ldquo;Login page&rdquo;, with the name csrf. In the form, the fixed row of characters is replaced by ${{csrf}}. Run. &ldquo;Send login form&rdquo; is green. And &ldquo;My account&rdquo; is green too, without anybody having done anything about it, since the cookie manager now had a cookie to carry. Two of the four have gone with one change.</p>
<p>Second step: an extractor below &ldquo;API login&rdquo;, with the name token. In the header, ${{token}} in place of the old pass. Run. &ldquo;Add to cart&rdquo; is green. &ldquo;Place order&rdquo; now no longer fails with 401 but with 400. This is progress! The door is open, only the basket number is wrong.</p>
<p>Third step: an extractor below &ldquo;Add to cart&rdquo; with the name cartId, and ${{cartId}} in the order. Run. Everything is green.</p>
<p>Three changes, three runs, and after each one you could see exactly what it had achieved. Whoever makes all three at once and has a typing mistake in one of them has to search in all three.</p>
''', kw=['regex csrf', 'JSON token', 'Bearer header', 'Cookie Manager', 'cartId', 'orderId'])

K.lesson('cfg', 'The config pieces in detail', f'''
<h3>Three tools on the bench</h3>
<p>For nearly every case of correlation there are the same three things on the bench. It is worth knowing the exact settings.</p>
{cfg('HTTP Cookie Manager', [
    ('Clear cookies each iteration', 'ticked', 'Each loop starts as a new visitor with no cookies'),
    ('Cookie Policy', 'standard', 'The default since JMeter 3.0. Fits almost every site'),
    ('User-Defined Cookies', 'empty', 'Only for cookies the browser gets from JavaScript, not from the server')])}
<h3>The one for the cookies</h3>
<p>Precisely one. At the top, on the thread group or on the test plan. &ldquo;Clear cookies each iteration&rdquo; ticked means: in each round somebody new comes in. Then the plan has to contain the sign-in in each round as well. Not ticked means: the same person comes again. Then the sign-in belongs in a Once Only Controller.</p>
<p>The two settings belong together. If you tick the box and sign in only once, then from the second round on nobody is signed in any more. This is a popular mistake, because in the first round, and usually one only watches this one, everything is right.</p>
<p>&ldquo;User-Defined Cookies&rdquo; is nearly always empty. It is only for cookies that a script in the browser sets by itself. The consent to cookies is such a case.</p>
{cfg('HTTP Header Manager for the API', [
    ('Content-Type', 'application/json', 'The body is JSON'),
    ('Authorization', 'Bearer ${token}', 'Built from the variable the JSON Extractor saved')])}
<h3>The one for the pass</h3>
<p>Authorization: Bearer ${{token}}. There is one space between Bearer and the pass. Without it you get a 401 and stare at it for an hour.</p>
<p>Where do you hang it? Below a Simple Controller, together with the requests that need it, and not at the very top. Otherwise the pass is also sent with the sign-in, at a time when it does not exist yet, and the server gets &ldquo;Bearer ${{token}}&rdquo; as a text.</p>
{cfg('Send login form parameters', [
    ('username', 'asha', 'Or ${username} from a CSV file'),
    ('password', 'secret', 'Practice shop password'),
    ('csrf', '${csrf}', 'Fresh value from the Regular Expression Extractor')])}
<h3>The form</h3>
<p>Three fields, and only the third has a variable. In a real test the first two would come from the CSV file. If you see a long row of characters in such a list that nobody has typed, then it is a candidate.</p>
{note('If a token expires, for example after expiresIn seconds, log in again inside the loop, or use an If Controller that calls the login API when the token is older than its life. A run longer than one hour with a token that lives one hour will start failing in the middle.', 'warn')}
''', kw=['HTTP Cookie Manager', 'clear each iteration', 'HTTP Header Manager', 'Authorization Bearer', 'token expiry'])

K.lesson('pro', 'Harder cases', f'''
<h3>When the number is not in the letter</h3>
<p>Sometimes you turn over every page and do not find it. The agency writes, &ldquo;Please quote the number that results from your date of birth and the reference.&rdquo; There is a rule for it, and you have to calculate it yourself.</p>
<p>In the browser this is done by a script. The page brings along a small program, and it calculates something: a check value from the time and the text, for example. JMeter does not run such programs. So you have to rebuild the calculation, with a few lines of Groovy before the request.</p>
{table(['Case', 'What to do'], [
    ['Value in a header like Location', 'Regex Extractor with Field to check Response Headers'],
    ['Value is URL encoded, like %2F', '<code>${__urldecode(${val})}</code> or Body (unescaped)'],
    ['Value made by JavaScript', 'JSR223 PreProcessor in Groovy that computes it'],
    ['ASP.NET __VIEWSTATE and __EVENTVALIDATION', 'Regex or CSS Extractor on the hidden inputs of every page with a form'],
    ['OAuth access token', 'Call the token endpoint once per thread with a Once Only Controller, extract $.access_token'],
    ['Value needed by all threads', 'Save it with <code>props.put</code> in a setUp Thread Group, read it with <code>${__P(name)}</code>']])}
<h3>The six cases</h3>
<p>A value in the header. When you are sent on, the new address is in the line &ldquo;Location&rdquo;, and often there is a number in it. In the extractor you set the field to &ldquo;Response Headers&rdquo;.</p>
<p>A value that is written differently. In an address, %2F stands for a slash. If you fetch something like this and send it on, it is wrapped up a second time. So unwrap it first, with ${{__urldecode(...)}}.</p>
<p>A calculated value. A script before the request.</p>
<p>Pages with ASP.NET. They have two enormous hidden fields, sometimes 50,000 characters long, and new ones on every page. You need an extractor below each page with a form.</p>
<p>A pass from a different server. Many companies have one place at which everybody signs in, and it gives out passes for all the systems. Fetch it once per user.</p>
<p>And a value that everybody needs. Fetch it in the setUp group and pin it on the board, with a property.</p>
{deep('Why not just switch off the csrf check on the test server', '<p>It is tempting, and some teams do it. But then you no longer test the real system: the csrf code, the session store and the token checks are part of the work the server does under load. Correlate instead, and only disable checks when the team agrees and writes it down.</p>')}
<h3>Switching it off</h3>
<p>The question in this box comes up in every project. &ldquo;Can we not simply switch off the protection on the test system?&rdquo; It would be convenient. But checking the number is work that the real server has to do as well. Without it you are testing a somewhat different system, and a slightly faster one. And there is the danger that somebody forgets to switch it on again. If your team decides on it all the same, then write it at the top of the report.</p>
{see('jmeter', 'jm-groovy', 'Groovy for the hard cases', 'Data 2.1: JSR223 scripting with vars, props, prev and ctx.')}
''', kw=['header extraction', 'urldecode', 'JSR223 PreProcessor', 'ViewState', 'OAuth', 'setUp thread group'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Know that recorded values go stale.</p>',
    '<p>Extract csrf, token and ids, send them back with ${name}, let the Cookie Manager handle sessions.</p>',
    '<p>An assertion after each correlated step, per thread values, Header Manager scoped to its samplers.</p>',
    '<p>Token refresh, header and encoded values, JSR223 for values built by JavaScript, shared modules.</p>')}
{grow('Fix the csrf of a recorded login.', 'Carry token, cartId and orderId through a checkout.', 'Refresh the token when it expires.')}
<h3>A second example: the relay with the sealed envelopes</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A scout group plays a night game. Five stations in the wood. At each one there is a leader who gives you an envelope if you say the right word, and in the envelope is the word for the next station.</p>
<p>Last year Jonah&rsquo;s group won. This year he does not take part any more, but he has kept his notes: &ldquo;Station 1: nothing. Station 2: say &rsquo;heron&rsquo;. Station 3: say &rsquo;lantern&rsquo;. Station 4: &rsquo;plum&rsquo;. Station 5: &rsquo;seven&rsquo;.&rdquo; He gives them to his little sister Mina. &ldquo;With this you will be through in ten minutes.&rdquo;</p>
<p>Mina runs to station 1, gets her envelope and puts it in her rucksack without opening it. She does not need it, she has the notes. At station 2 she says &ldquo;heron&rdquo;. The leader shakes his head. She thinks that he is in a bad mood, and runs on to station 3. &ldquo;Lantern.&rdquo; No. Station 4, &ldquo;plum&rdquo;. No. She comes back in tears. &ldquo;All four are against me!&rdquo;</p>
<p>Her friend Ayo asks, &ldquo;And what is in the envelope?&rdquo; They open it with the torch. &ldquo;Otter.&rdquo; It had been in the rucksack the whole time.</p>
<p>They go to station 2. &ldquo;Otter.&rdquo; The leader smiles and gives them an envelope. This time they open it at once. &ldquo;Bridge.&rdquo; With this they get through station 3, and so on. In the end they have not found four mistakes but one: Mina had not read what she had been given.</p>
<p>On the way back they compare Jonah&rsquo;s notes with their own. The stations are the same, the order is the same, the questions are the same. The words are all different. Except for one thing: at station 1 both had been asked, &ldquo;What is your group called?&rdquo; This is something you know yourself. It is in no envelope.</p>
<p>&ldquo;Next year I will write it differently,&rdquo; says Mina. She writes a new sheet. &ldquo;Station 1: say the name of your group. Open the envelope. Take the word to station 2. Say it. Open the envelope.&rdquo; There is not a single word from this year on it. With this sheet anybody can play, in any year, and even three groups at the same time, because each reads its own envelopes.</p>
<p>The leader at station 3 had one more trick. The word in the envelope was written backwards. Nobody had told them. Only when &ldquo;egdirb&rdquo; did not work did Ayo turn it round. This was the hard case, for which one has to calculate something oneself.</p>
<h3>A wrong belief</h3>
<p>&ldquo;When I have repaired all the red ones, the correlation is finished.&rdquo; It is finished when it also works with two users who start at the same moment, and with ten rounds, and tomorrow. Some values only show themselves then: the number that is valid for five minutes, the basket that two people share, the pass that expires after an hour. So let the plan run for an hour with five users before you begin with the big test. It costs you nothing but patience.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Do the puzzle with the two pictures. Record a visit to Brainy Shop twice, with sign-in, basket and order, and compare the two files. Write a list: what is different, where does it come from, where is it needed. Only then open the finished plan from this chapter, and compare your list with the extractors in it.</p>
<p>After that break one of them on purpose: change the pattern for cartId so that it finds nothing. Which row turns red first, and with which number? Think about it beforehand.</p>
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
