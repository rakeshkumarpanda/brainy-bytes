# Data 1.2: extractors (post-processors). Facts from the JMeter 5.6.3 component reference (Regular Expression
# Extractor: field to check, template $1$, Match No. 0 random, -1 all with _matchNr, default value; Boundary Extractor;
# CSS Selector Extractor with attribute and JSoup or Jodd; XPath2 Extractor; JSON Extractor with JSON path, match
# numbers and defaults; JSON JMESPath Extractor; Debug Sampler and Debug PostProcessor; ForEach Controller over
# var_1, var_2) and the regular expressions page. The plan ran for real and its variables were logged.
from cvkit import Kit, ladder, note, deep, table, viz, eq, steps
from coreaikit import recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see, jplan, term, cfg, gotcha, show
import jmx as J

chapter('jm-extract')
K = Kit()

K.code('regex', r'''
# A Regular Expression Extractor in Python: the group in brackets is what JMeter keeps with template $1$
import re
page = '<form><input type="hidden" name="csrf" value="9f3a61c0e2b4d785"><input name="username"></form>'
m = re.search(r'name="csrf" value="([0-9a-f]+)"', page)
print("csrf =", m.group(1) if m else "NOT_FOUND")
''')

K.code('jsonpath', r'''
# JSON Extractor ideas in Python: $[*].id with Match No. -1, $[0].name, and a filter on price
import json
products = json.loads('[{"id": 1, "name": "Blue Pen", "price": 20}, {"id": 2, "name": "Notebook", "price": 55}, {"id": 3, "name": "School Bag", "price": 899}]')
ids = [p["id"] for p in products]                       # $[*].id
for i, v in enumerate(ids, 1):
    print(f"id_{i} = {v}")
print("id_matchNr =", len(ids))
print("first =", products[0]["name"])                   # $[0].name
print("cheap =", [p["name"] for p in products if p["price"] < 100])   # $[?(@.price < 100)].name
''')

SHOW = '''log.info("csrf by regex    = " + vars.get("csrf_re"))
log.info("csrf by CSS      = " + vars.get("csrf_css"))
log.info("csrf by boundary = " + vars.get("csrf_b"))
log.info("server header    = " + vars.get("server"))
log.info("ids found        = " + vars.get("id_matchNr") + ", first name = " + vars.get("first_name"))
log.info("cheap products   = " + vars.get("cheap_1") + ", " + vars.get("cheap_2"))
log.info("missing          = " + vars.get("missing"))'''

EXTRACT = J.plan('Extract values', [
    J.defaults('localhost', 8080),
    J.group('Extractor demo', 1, loops=1, kids=[
        J.http('Login page', '/login', kids=[
            J.regex_extract('csrf_re', 'name="csrf" value="([0-9a-f]+)"', name='Regex csrf'),
            J.css_extract('csrf_css', 'input[name=csrf]', attribute='value', name='CSS csrf'),
            J.boundary_extract('csrf_b', 'name="csrf" value="', '"', name='Boundary csrf'),
            J.regex_extract('server', 'Server: (\\S+)', name='Regex on headers: Server', field='true'),
            J.regex_extract('missing', 'id="nothing-here" value="(\\w+)"', name='Regex that finds nothing')]),
        J.http('Product list', '/api/products', kids=[
            J.json_extract('id', '$[*].id', match=-1, name='JSON all ids'),
            J.json_extract('first_name', '$[0].name', name='JSON first name'),
            J.json_extract('cheap', '$[?(@.price < 100)].name', match=-1, name='JSON cheap names')]),
        J.foreach('ForEach id', 'id', 'pid', [J.http('Product ${pid}', '/api/products/${pid}', kids=[J.assert_text('"id": ${pid}')])]),
        J.jsr_sampler('Show variables', SHOW)])])

K.lesson('why', 'Why catch values from responses', f'''
<h3>The cloakroom number</h3>
<p>You hand in your coat at the theatre and get a small metal disc with a number. 83. If you want your coat back after the play, you need precisely this number. Not 82, not the one from last week. You did not know it beforehand. The woman at the counter gave it to you. So you have to look at it, keep it, and show it again later.</p>
<p>A person does this without thinking. JMeter does not. It gets the disc in its hand, writes down, &ldquo;Answer received, 200,&rdquo; and lets it drop. If it is supposed to keep the number, somebody has to tell it to: &ldquo;In this answer there is a number. It is behind the word &rsquo;number&rsquo;. Remember it under the name coat.&rdquo;</p>
<p>An element which does this is called an extractor. It hangs below the request whose answer contains the value. It runs immediately after the answer has come and before the assertions.</p>
<h3>What one gets given everywhere</h3>
<p>Nearly every step on a website gives you something for the next one. The sign-in page gives you a hidden number. The sign-in gives you a pass. The search gives you a list of article numbers. The order gives you an order number. If you only send fixed values, you never get past the first door.</p>
{viz('jmextract')}
<h3>Fetching a value in the animation</h3>
<p>At the beginning there is the sign-in page as text, and a pattern: name=&ldquo;csrf&rdquo; value=&ldquo;([0-9a-f]+)&rdquo;. Step 2: one match, 9f3a61c0e2b4d785. Step 3: the variable csrf now contains it. From then on you can write ${{csrf}} everywhere, and the number is put in there.</p>
<p>The second suggestion does the same without a pattern. Left of it is value=&ldquo;, right of it is &rdquo;. Everything in between is taken.</p>
<p>The third fetches not one but all the article numbers from a list of products. Because Match No. is -1, there are now several variables: id_1, id_2, and so on, and one that says how many there are.</p>
<p>Now break something. Write &ldquo;crsf&rdquo; in place of &ldquo;csrf&rdquo; into the pattern. Step 2 finds nothing, and the variable gets the emergency value. This one letter costs somebody somewhere in the world an hour every day.</p>
{table(['Extractor', 'Best for', 'Expression example'], [
    ['Regular Expression Extractor', 'Any text: HTML, headers, anything', '<code>name="csrf" value="([0-9a-f]+)"</code>'],
    ['Boundary Extractor', 'Text between a left and right string, no regex', 'Left <code>value="</code> Right <code>"</code>'],
    ['CSS Selector Extractor', 'HTML elements and attributes', '<code>input[name=csrf]</code>, attribute value'],
    ['XPath2 Extractor', 'XML and well formed HTML', '<code>//input[@name="csrf"]/@value</code>'],
    ['JSON Extractor', 'JSON with JSON path', '<code>$.token</code>, <code>$[*].id</code>'],
    ['JSON JMESPath Extractor', 'JSON with JMESPath', '<code>[0].name</code>']])}
<h3>Which one you take</h3>
<p>A simple rule. If the answer is JSON, take the JSON Extractor. If it is a web page, take the CSS Selector or the Boundary Extractor. Take the regular expression when none of these fits. Many old instructions only show the regular expression, since there was nothing else then.</p>
<h3>The way of a value through a plan</h3>
<p>There are always three stations, and it helps to say them aloud. Where does it come from? Where is it kept? Where is it needed?</p>
<p>For the coat: it comes from the woman at the counter. It is kept in the trouser pocket. It is needed at the same counter after the play.</p>
<p>For the hidden number: it comes from the answer to &ldquo;Open the sign-in page&rdquo;. It is kept in the variable csrf. It is needed in the request &ldquo;Send the sign-in&rdquo;.</p>
<p>If you write these three words into a small table for each value before you build anything, then the plan is nearly finished. The first column tells you below which request the extractor has to hang. The second is the name. The third tells you where you have to write ${{...}} in place of the fixed text. People who begin by building usually forget the third. They fetch the value correctly, and then the old one is still in the request.</p>
''', kw=['extractor', 'post-processor', 'variable', 'dynamic value', 'token'])

K.lesson('regex', 'Regular Expression Extractor, field by field', f'''
<h3>The wanted poster</h3>
<p>A wanted poster does not describe a certain person. It describes a pattern: &ldquo;Man, about 1.80, red cap, carrying a bag. We want what is in the bag.&rdquo; Whoever fits this is meant, whatever his name is.</p>
<p>A regular expression is such a poster for text. It consists of fixed parts, which have to be there exactly, and of parts that describe a kind of character. And the round brackets are the bag: &ldquo;We want what is in here.&rdquo;</p>
<h3>Reading it piece by piece</h3>
<p>name=&ldquo;csrf&rdquo; value=&ldquo;([0-9a-f]+)&rdquo;</p>
<p>name=&ldquo;csrf&rdquo; value=" is fixed. This is precisely how it is written on the page.</p>
<p>[0-9a-f] means one single character that is a digit or a letter from a to f.</p>
<p>+ means &ldquo;one or more of these&rdquo;.</p>
<p>( ) around it means &ldquo;this is what I want to have&rdquo;.</p>
<p>" at the end is fixed again. Here it stops.</p>
<p>So: &ldquo;Find the place at which name=&rdquo;csrf&ldquo; value=&rdquo; is written, and give me all the digits and letters that follow, up to the next quotation mark."</p>
{cfg('Regular Expression Extractor fields', [
    ('Field to check', 'Body', 'Or Body (unescaped), Body as a Document, Response Headers, Request Headers, URL, Response Code, Response Message'),
    ('Name of created variable', 'csrf', 'Read it later as ${csrf}'),
    ('Regular Expression', 'name="csrf" value="([0-9a-f]+)"', 'Brackets mark the group to keep'),
    ('Template', '$1$', 'Group 1. $0$ is the whole match, $1$-$2$ joins two groups'),
    ('Match No.', '1', '0 random, -1 all with csrf_1, csrf_2 and csrf_matchNr'),
    ('Default Value', 'NOT_FOUND', 'Used when nothing matches'),
    ('Use empty default value', 'unticked', 'Ticked: the default is an empty string')])}
{run('regex')}
<h3>The remaining fields</h3>
<p>&ldquo;Template: $1$&rdquo; means &ldquo;the contents of the first pair of brackets&rdquo;. If you have two pairs, then $2$ is the second. Nearly always it stays at $1$.</p>
<p>&ldquo;Match No.&rdquo;: if the pattern fits in several places, which one do you want? 1 is the first. 0 is one at random, and this is useful: &ldquo;Click on any product.&rdquo; -1 is all of them.</p>
<p>&ldquo;Default Value&rdquo;: what the variable gets if nothing is found. Always write NOT_FOUND here. If you leave it empty, the variable keeps the old value or is simply missing, and the next request sends the text ${{csrf}} to the server, literally. In the log of the server it then says, &ldquo;csrf = ${{csrf}}&rdquo;, and a developer calls you and asks what on earth you are doing.</p>
<p>&ldquo;Field to check&rdquo;: usually the text. But some things are in the headers, for example the address to which one is sent on.</p>
{table(['Regex piece', 'Means'], [
    ['<code>(...)</code>', 'A group to keep'],
    ['<code>.+?</code>', 'Any text, as little as possible (lazy)'],
    ['<code>[0-9a-f]+</code>', 'One or more hex characters'],
    ['<code>\\S+</code>', 'One or more characters that are not spaces'],
    ['<code>\\d+</code>', 'One or more digits']])}
{gotcha('Greedy .+ runs to the last possible match on the page and can swallow half of it. Use the lazy .+? or a character class like [^"]+ instead.')}
<h3>The greedy one</h3>
<p>This trap needs an example. On the page it says: &ldquo;a&rdquo; and then &ldquo;b&rdquo;. You are looking for everything between quotation marks and write &ldquo;(.+)&rdquo;. You expect a. You get: a&ldquo; and then &rdquo;b. The plus takes as much as it can get, up to the very last quotation mark on the page. It is greedy.</p>
<p>With a question mark after it, &ldquo;(.+?)&rdquo;, it takes as little as possible. Or you say what is not allowed: &ldquo;([^&rdquo;]+)&ldquo; means &rdquo;everything except a quotation mark". The last one is the safest, and the fastest too.</p>
<h3>Building a pattern in four steps</h3>
<p>Nobody writes such a pattern in one go. Here is how to do it without guessing. The place on the page is: input type=&ldquo;hidden&rdquo; name=&ldquo;csrf&rdquo; value=&ldquo;9f3a61c0e2b4d785&rdquo;.</p>
<p>Step one: copy the piece with something on the left and on the right of what you want. name=&ldquo;csrf&rdquo; value=&ldquo;9f3a61c0e2b4d785&rdquo;</p>
<p>Step two: put brackets around what you want. name=&ldquo;csrf&rdquo; value=&ldquo;(9f3a61c0e2b4d785)&rdquo;</p>
<p>Step three: replace the content by a description. Digits and small letters, any number of them. name=&ldquo;csrf&rdquo; value=&ldquo;([0-9a-f]+)&rdquo;</p>
<p>Step four: try it out in the tester. One match is good. No match means that you copied something wrongly. Several matches mean that your piece on the left is too short, so take in a little more of the surroundings.</p>
<p>Only one thing has to be remembered. Characters that have a meaning of their own, such as the dot, the question mark and the round bracket, need a backslash in front of them if they are meant literally. If you have many of these, take the Boundary Extractor. It does not know any special characters.</p>
''', kw=['Regular Expression Extractor', 'template $1$', 'Match No.', 'matchNr', 'default value', 'field to check', 'lazy regex'])

K.lesson('json', 'JSON, CSS and Boundary extractors', f'''
<h3>The shelf with labels</h3>
<p>In a pharmacy nobody searches through all the packets. There is a system: cabinet C, drawer 4, box 2. If you know the way, you put your hand directly on it.</p>
<p>JSON is such a cabinet. The information is in named drawers, and in the drawers there may be further ones. A JSON path is the description of the way.</p>
<p>$ is the cabinet itself. $.token is &ldquo;in the cabinet, the drawer token&rdquo;. $.user.name is &ldquo;drawer user, in it the box name&rdquo;. $[0].name is &ldquo;in the list the first one, of this the name&rdquo;. The counting begins at 0, as so often with computers. $[*].id is &ldquo;from each one in the list the id&rdquo;.</p>
{cfg('JSON Extractor fields', [
    ('Names of created variables', 'token', 'Several names separated by semicolons'),
    ('JSON Path expressions', '$.token', 'One per name, separated by semicolons'),
    ('Match No.', '1', '0 random, -1 all, as for regex'),
    ('Compute concatenation var', 'unticked', 'Ticked: also saves all matches joined by commas as name_ALL'),
    ('Default Values', 'NOT_FOUND', 'One per name')])}
{run('jsonpath')}
<h3>The output line by line</h3>
<p>A list with three products. The path $[*].id with Match No. -1 makes four variables out of it: id_1 = 1, id_2 = 2, id_3 = 3, and id_matchNr = 3. The last one says how many there are. You need it if you want to go through all of them.</p>
<p>&ldquo;first = Blue Pen&rdquo; comes from $[0].name.</p>
<p>&ldquo;cheap&rdquo; comes from the most beautiful of the paths: $[?(@.price < 100)].name. The question mark introduces a condition, and @ means &ldquo;the one that I am just looking at&rdquo;. So: &ldquo;From all those with a price under 100, the name.&rdquo; Two of the three are cheap enough.</p>
<p>With this one you can do something that a real person does: look at the list and choose something that they can afford.</p>
{table(['JSON path', 'Reads'], [
    ['<code>$.token</code>', 'The field token at the top'],
    ['<code>$.user.name</code>', 'A nested field'],
    ['<code>$[0].name</code>', 'name of the first item'],
    ['<code>$[*].id</code>', 'id of every item'],
    ['<code>$[?(@.price &lt; 100)].name</code>', 'names of items cheaper than 100'],
    ['<code>$..id</code>', 'every id at any depth']])}
<h3>The two for web pages</h3>
<p>The CSS Selector looks for an element in the way in which the designers of the page do it: input[name=csrf] is &ldquo;the input field with the name csrf&rdquo;. In addition you say which attribute you want, here value. This is stable. If somebody puts a line break in between or changes the order, it still finds it. The regular expression would stumble over it.</p>
<p>The Boundary Extractor is the simplest of all. Left, right, done. It has no secret characters, so you cannot get anything wrong with them. For beginners it is the best start, and it is quick as well.</p>
<h3>Finding the way in a large cabinet</h3>
<p>With real answers the cabinet is often confusing: 300 lines, drawers inside drawers. Go from the inside to the outside. Look for the value that you need, for example 4711. Write down what stands in front of it: &ldquo;id&rdquo;. Then look at which bracket this belongs to, and what this drawer is called: &ldquo;address&rdquo;. Then the next one: &ldquo;customer&rdquo;. Read the other way round, this gives the way: $.customer.address.id.</p>
<p>If there is a square bracket on the way, then it is a list, and you have to say which one of them you mean: [0] for the first, [*] for all, or a condition.</p>
<p>Then into the tester. If nothing comes, take away the last part, so $.customer.address, and look at whether something comes now. If so, the mistake is in the last part. If not, take away another. This is like following a cable from the socket to the lamp: with every step you know a little more precisely up to where it is still all right.</p>
''', kw=['JSON Extractor', 'JSON path', 'CSS Selector Extractor', 'Boundary Extractor', 'filter expression', 'concatenation'])

K.lesson('real', 'A real run: six extractors and a ForEach', f'''
<h3>A walk with six pockets</h3>
<p>Now all of them in one plan. One user opens the sign-in page and fetches the same number out of it in three ways. Then they fetch the list of products and from it all the numbers, the first name and the names of the cheap ones. After this they open each product.</p>
{jplan('extract', 'Extractors on HTML, headers and JSON', EXTRACT, notes=[
    ('Login page', 'Regex, CSS and Boundary extractors catch csrf. One regex reads the Server header. One finds nothing.'),
    ('Product list', 'JSON Extractors: $[*].id with Match No. -1, $[0].name, and a filter on price.'),
    ('ForEach id', 'Input prefix id, output variable pid. Runs once for each id_1 to id_6.'),
    ('Show variables', 'A JSR223 Sampler logs every variable so you can see the values.')])}
<h3>What can be seen in the log</h3>
<p>Three lines below one another: csrf by regex, by CSS, by boundary. All three have the same value, dbcbddacc897ef70. Three ways to the same coat. It is a comforting picture: it does not matter which one you take, as long as it is easy for you to read.</p>
<p>And then the one that was not supposed to find anything: NOT_FOUND. No error message, nothing red. Look at the table: 0.00% errors, although an extractor failed. This is important. An extractor that finds nothing does not complain. It puts the emergency value in, and the next request runs with it. This is why you should check it with an assertion or an If Controller.</p>
<h3>The ForEach at work</h3>
<p>&ldquo;Product 1&rdquo; to &ldquo;Product 6&rdquo;, one row each. In the plan there is only one single request for this, below a ForEach Controller. It takes id_1, id_2 and so on, one after another, puts each into pid, and runs the request. If the shop has 9 products tomorrow, there will be 9 requests, and you do not have to change anything.</p>
<p>And as always: &ldquo;Show variables&rdquo; took 483 ms, since the script language had to wake up. Without this row the average would be 55 and not 102. You now see this at once.</p>
{show('Show variables (JSR223 Sampler, Groovy)', SHOW, lang='groovy')}
<p>This is the small script that wrote the lines into the log. vars.get(&ldquo;csrf&rdquo;) means &ldquo;give me the variable csrf&rdquo;. You will see it in the chapter on Groovy.</p>
''', kw=['real run', 'ForEach Controller', 'JSR223 log variables', 'csrf', 'NOT_FOUND'])

K.lesson('debug', 'See your variables while you build', f'''
<h3>The glass door of the oven</h3>
<p>If a cake does not rise, it is no use to open the oven every two minutes. But it does help to have a window in it. With extractors most of the trouble comes from the fact that you cannot see what is in the variable. So put in a window.</p>
{steps('Debug an extractor', [
    'Run the plan with one thread and View Results Tree on.',
    'Click the sampler whose response you want. In the drop down at the top left choose <b>JSON Path Tester</b> (or RegExp Tester, CSS Selector Tester, Boundary Extractor Tester).',
    'Type the expression and click <b>Test</b>. The result box shows what matches.',
    'Add <b>Sampler, Debug Sampler</b> after the extractor. Its Response data lists every variable of the thread.',
    'When it works, disable the Debug Sampler and View Results Tree.'])}
<h3>Two windows</h3>
<p>The first are the testers in View Results Tree. You see the real answer, type in the pattern, press Test, and see what is found. You do not have to start the plan again. Always begin here.</p>
<p>The second is the Debug Sampler. It sends nothing. It only lists all the variables which this user has at the moment, one per line. Put it directly after the place where something is going wrong. If csrf is not in the list, it was never set. If it says NOT_FOUND, the pattern did not fit. If there is an old value in it, the extractor is hanging in the wrong place.</p>
{note('An extractor only sees the sampler it is attached to, plus sub samples if Apply to says so. A JSON Extractor placed at the thread group level runs after every sampler, and it overwrites the variable with the default value whenever the path is missing. Put extractors as children of the one sampler they read.', 'warn')}
<h3>The four usual reasons</h3>
<p>If the tester finds it and the plan does not, go through this list.</p>
<p>The extractor hangs on the wrong wall. Below the request it only applies to this one. If it hangs on the thread group, it runs after each request, and after the third one, in which the value does not occur, the variable is set to NOT_FOUND again. It had been found, and then it was overwritten. This is the most frequent one of all.</p>
<p>The page is different from the one that you see in the browser. The browser runs scripts, which add things. JMeter only gets what the server sent. So always test on the answer in View Results Tree and never on the page in the browser.</p>
<p>A space or a quotation mark is different. On the page it says value=&rsquo;...&rsquo; with single quotation marks.</p>
<p>And the answer was not the page you expected but the error page. Then the extractor is innocent. Look at the request before it.</p>
<h3>An example of the wrong wall</h3>
<p>Let us calculate this most frequent mistake through once. The plan has three requests: 1 sign-in page, 2 sign-in, 3 account. The extractor for csrf is at the level of the thread group, so it runs after each of the three.</p>
<p>After request 1 it finds 9f3a, and csrf is 9f3a. Request 2 sends 9f3a. The sign-in works. After request 2 it runs again. On the welcome page there is no hidden number. So csrf is NOT_FOUND. Nobody notices, since the number is not needed any more.</p>
<p>Months later somebody inserts a fourth request, &ldquo;change address&rdquo;, which also needs a hidden number from the account page. On this page the field is called token and not csrf. The request sends NOT_FOUND and is refused. The new colleague looks for the mistake in the new request, since everything worked before. It was in the plan from the very first day.</p>
<p>So the rule is: an extractor belongs as a child below exactly the one request whose answer it is supposed to read.</p>
''', kw=['RegExp Tester', 'JSON Path Tester', 'Debug Sampler', 'Debug PostProcessor', 'extractor scope', 'overwrite default'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>One Regular Expression Extractor with $1$.</p>',
    '<p>JSON, CSS and Boundary extractors, Match No. -1 with ForEach, defaults.</p>',
    '<p>Extractors scoped to their sampler, assertions that the value was found, testers in View Results Tree.</p>',
    '<p>Cheap extractors at scale, shared patterns kept in modules, no Debug elements in load runs.</p>')}
{grow('Extract the csrf token three ways.', 'Loop over all ids with ForEach.', 'Assert that no extracted value equals NOT_FOUND.')}
<h3>A second example: Mateo goes to the authorities</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Mateo needs a residence permit for his grandmother. He takes a day off and a folder with everything that is written on the website: form, photograph, passport.</p>
<p>At counter 1 he gets a slip. &ldquo;Waiting number 4-117.&rdquo; He puts it in his pocket without looking. In the waiting room numbers are shown. After an hour he looks at his slip for the first time. 4-117 was called 20 minutes ago. He has to go back. The value was there, but he had not saved it.</p>
<p>The second time he writes everything down in a small notebook, with a heading. &ldquo;Waiting number: 4-131.&rdquo; At room 12 a woman gives him a sheet with a lot of text. Somewhere in it there is a file number. &ldquo;You need this downstairs at the till.&rdquo; Downstairs he reads out the first number that he finds on the sheet. It is the telephone number of the office. The man at the till looks at him. So he makes a rule for himself: &ldquo;The number after the words &rsquo;File ref.&rsquo;, up to the end of the line.&rdquo; This is the boundary extractor. Left &ldquo;File ref.&rdquo;, right the end of the line.</p>
<p>On another form the file number stands in a box at the top right with a label. &ldquo;Box 3b.&rdquo; For this he needs no rule about words. This is the JSON path.</p>
<p>In room 20 they give him a list with five doctors who are allowed to write the certificate. He is to choose one. He takes the first. She is on holiday until March. The second only speaks French. He should have read the list with a condition: &ldquo;one who is there this week and speaks Spanish&rdquo;. This is $[?(...)].</p>
<p>Then something strange happens. In his notebook under &ldquo;File ref.&rdquo; it suddenly says, &ldquo;none&rdquo;. What has happened? In every room he had obediently looked for a file number and written down the result. In the canteen there was none on the slip. So he had crossed out the old one and written &ldquo;none&rdquo;. From then on he only looks for it in room 12. This is the extractor on the wrong wall.</p>
<p>At four o&rsquo;clock everything is done. His notebook contains seven lines, each with a heading and a value. On the way home he shows it to a neighbour who has to go there tomorrow. &ldquo;The numbers are no use to you,&rdquo; he says. &ldquo;You will get your own. But look, here it says where you get them, and which counter needs them.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;Extractors are only for complicated systems with logins.&rdquo; Take the simplest test there is: open the list of products, click on one. If you write product 1 into the plan, all your users click on the same one, and it comes from the cache. If you fetch the list and choose one at random from it, with Match No. 0, then you have a realistic visitor with a single extractor. And there is a second advantage. If product 1 is deleted next month, the first plan is broken. The second one does not even notice.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take any page in your browser and look at its source text, with Ctrl and U. Search for value=". Choose one of these places and write down three descriptions with which it can be found: left and right, a regular expression, a CSS selector. Which of the three would still work if somebody changed the order of the attributes?</p>
<p>Then build the plan from this chapter, and in place of all the products let it open only one at random. After that hang the extractor on the thread group on purpose and look at the variables with the Debug Sampler. You should have seen this mistake once before you make it.</p>
{recap([
    '<b>Extractors</b> are post-processors that save values from a response into variables.',
    '<b>Regex</b>: brackets, template $1$, Match No. 1, 0 random, -1 all with _matchNr, a default.',
    '<b>JSON Extractor</b>: $.token, $[*].id, filters. <b>CSS</b>: selector plus attribute. <b>Boundary</b>: left and right text.',
    '<b>ForEach Controller</b> loops over name_1, name_2 from Match No. -1.',
    '<b>Debug</b> with the testers in View Results Tree and the Debug Sampler.'],
    'Data 1.3: correlation.')}
{files('Two tasks: a regex extractor and a Match No. -1 extractor.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Extractors are which kind of element?', ['Timers', 'Post-processors', 'Listeners', 'Config elements'], 1, 'After the sampler.', 'They run before assertions.')
K.quiz('e', 'Template $1$ in a Regular Expression Extractor keeps', ['The whole page', 'Group 1, the part in the first brackets', 'The first line', 'Nothing'], 1, 'Group 1.', '$0$ is the whole match.')
K.quiz('e', 'Best extractor for an API answer {"token": "abc"}', ['CSS Selector', 'JSON Extractor with $.token', 'XPath2', 'Boundary on HTML'], 1, 'JSON.', 'Clear and safe.')
K.quiz('m', 'Match No. -1 creates', ['One random value', 'var_1, var_2 and var_matchNr', 'Nothing', 'An error'], 1, 'All matches.', 'Use with ForEach.')
K.quiz('m', 'Nothing matches. The variable gets', ['Empty always', 'The default value, like NOT_FOUND', 'The last value', 'null'], 1, 'Default.', 'Tick Use empty default value for an empty string.')
K.quiz('m', 'Which extractor needs no regular expression?', ['Regular Expression Extractor', 'Boundary Extractor', 'XPath2', 'JSR223'], 1, 'Left and right.', 'Simple and fast.')
K.quiz('m', 'To read a response header like Server, set Field to check to', ['Body', 'Response Headers', 'URL', 'Response Code'], 1, 'Headers.', 'The real run read BrainyShop/1.0 this way.')
K.quiz('h', 'A JSON Extractor under the thread group, not under one sampler. Problem?', ['None', 'It runs after every sampler and overwrites the variable with the default when the path is missing', 'It never runs', 'It doubles threads'], 1, 'Scope.', 'Attach it to its sampler.')
K.quiz('h', 'Greedy .+ in value="(.+)" on a big page may', ['Match nothing', 'Run to the last quote on the page and catch far too much', 'Be faster', 'Fail the sample'], 1, 'Greedy.', 'Use .+? or [^"]+.')
K.quiz('h', 'Fastest way to check a JSON path against the real response?', ['Run 100 threads', 'JSON Path Tester in View Results Tree', 'Read the jmx', 'Ask the developers'], 1, 'Testers.', 'Also RegExp and CSS Selector testers.')
K.quiz('x', 'Interview: how do you open every product returned by a list API?', ['Hard code the ids', 'JSON Extractor $[*].id with Match No. -1, then a ForEach Controller over id_1..id_n with a sampler using ${pid}', 'Use a Random Controller', 'CSV file'], 1, 'Extract all, then ForEach.', 'id_matchNr gives the count.')

K.calc('e', 'Match No. -1 finds 6 ids. How many variables are created including matchNr?', '7', 'Six plus one.', ['id_1 to id_6.', '+ id_matchNr.', eq('7 variables')], check=7)
K.calc('e', 'ForEach over 6 ids, 1 sampler inside. Samples?', '6', 'One per value.', ['6 values.', '&times; 1.', eq('6 samples')], check=6)
K.calc('m', '50 threads, 4 loops, a ForEach over 6 ids each loop. Product samples?', '1200', 'Multiply.', ['50 &times; 4 = 200 iterations.', '&times; 6.', eq('1,200')], check=1200)
K.calc('m', 'Products with price under 100 among 20, 55, 899, 249, 150, 99. Count?', '3', 'Filter.', ['20, 55 and 99 are under 100.', '899, 249, 150 are not.', eq('3')], check=3)
K.calc('h', 'An extractor costs 0.5 ms on a 200 KB page. 1,000 samples per second use it. CPU ms per second?', '500', 'Multiply.', ['1,000 &times; 0.5.', '= 500 ms.', eq('half a CPU core')], check=500)
K.calc('h', 'Same with a Boundary Extractor at 0.1 ms. CPU ms saved per second?', '400', 'Difference.', ['500 - 100.', '= 400.', eq('400 ms per second saved')], check=400)

K.assign('rx', 'e', 'A regex extractor',
         '<p>Write <code>extract(body, pattern, default)</code>. Use <code>re.search</code>, return group 1 of the first match, or the default when nothing matches.</p>',
         '''
import re

def extract(body, pattern, default):
    # your code here
    pass
''', [('extract(\'<input name="csrf" value="ab12">\', r\'value="(\\w+)"\', "NOT_FOUND")', 'ab12'), ('extract("nothing", r"id=(\\d+)", "NOT_FOUND")', 'NOT_FOUND')],
         '''
import re

def extract(body, pattern, default):
    m = re.search(pattern, body)
    return m.group(1) if m else default
''', 'One search, one group.', '<p>Exactly what template $1$ with Match No. 1 does.</p>')
K.assign('all', 'm', 'Match No. -1',
         '<p>Write <code>extract_all(name, values)</code>. values is the list of matches. Return a dictionary with name_1, name_2 and so on, plus name_matchNr as a string count. Values are kept as strings.</p>',
         '''
def extract_all(name, values):
    # your code here
    pass
''', [('extract_all("id", [1, 2])', {'id_1': '1', 'id_2': '2', 'id_matchNr': '2'}), ('extract_all("x", [])', {'x_matchNr': '0'})],
         '''
def extract_all(name, values):
    out = {f"{name}_{i}": str(v) for i, v in enumerate(values, 1)}
    out[f"{name}_matchNr"] = str(len(values))
    return out
''', 'Number from 1, then add the count.', '<p>JMeter variables are always text.</p>')

K.must('Extractors', 'Post-processors that save values into variables. Run after their sampler, before assertions.')
K.must('Regex', 'Brackets for the group, template $1$, Match No. 1 first, 0 random, -1 all (name_n, name_matchNr), default NOT_FOUND, field to check.')
K.must('Others', 'JSON Extractor ($.token, $[*].id, filters), CSS Selector (selector + attribute), Boundary (left, right), XPath2, JMESPath.')
K.must('ForEach', 'ForEach Controller with input prefix and output variable loops over name_1..name_n.')
K.must('Debug', 'Testers in View Results Tree, Debug Sampler or Debug PostProcessor. Scope extractors to their own sampler.')

T = K.topic(
    slug='jm-extract', topic='jm-extract', step=(1, 'Test data and extraction', 'jm-d1', 'Feed each user its own data, catch values from responses and handle dynamic tokens.', 'Data and scripting'),
    title='Extractors: catch values from responses', short='Extractors', badge='1.2', minutes=40,
    lead='Regular Expression, Boundary, CSS Selector, XPath2 and JSON extractors, Match No. and defaults, ForEach over many matches, and how to debug an extraction, with a real run.',
    desc='JMeter extractors, post-processor, Regular Expression Extractor, template, Match No., matchNr, default value, Boundary Extractor, CSS Selector Extractor, XPath2 Extractor, JSON Extractor, JSON path, JMESPath, ForEach Controller, RegExp Tester, JSON Path Tester, Debug Sampler',
    summary='Save values from responses into variables with the right extractor.',
    keywords=['Regular Expression Extractor', 'JSON Extractor', 'Boundary Extractor', 'Match No.', 'ForEach'],
    recap='<p>Pick the extractor that fits the response, keep it under its sampler, give it a default, and test the expression with the testers before running load.</p>',
    added='2026-12-03')
