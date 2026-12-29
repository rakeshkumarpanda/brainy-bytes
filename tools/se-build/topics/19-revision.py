# Chapter 7.1: revision. One place to revise the whole Selenium path, organised by the kind of question rather than by
# chapter: predict the output, find the bug, design and sizing questions, and a cheat sheet in three languages.
# Every question is an original practice question written for this course. Every output quoted here was printed by a
# real run in an earlier chapter (Selenium 4.51.0, Chrome 153), and every number was checked with Python.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from sekit import src, flow

K = Kit()

K.lesson('map', 'How Selenium skills are tested', f'''
<h3>The rucksack on the evening before the hike</h3>
<p>On the evening before a long hike you lay everything out on the floor. The map, the water bottle, the knife, the rain jacket. You own all these things already, you don&rsquo;t buy anything new. You pick up each one, ask yourself what it is for, and put it in the rucksack in such a way that you can find it when it rains. With one or two you notice that the zip sticks. Better today than up on the ridge.</p>
<p>This chapter is that evening. There is nothing new in it. It is for the week before an interview, before an examination, or before you look through your own test suite for the first time in a long while. You take each thing in your hand and check whether you still know what it is for.</p>
<p>Questions about Selenium come in four shapes, and each checks something different. If you recognise the shape, you know what is being looked for.</p>
{table(['Question shape', 'What it looks like', 'What earns the marks', 'Lesson'], [
    ['Predict the output', 'A short program and the question: what does it print, or which error comes back', 'Knowing what the driver really does, not what the code seems to say', '2'],
    ['Find the bug', 'A test that is slow, flaky or fails, and the question: why, and how do you fix it', 'Naming the cause first, then a fix that removes it', '3'],
    ['Design and sizing', 'Plan a framework, size a Grid, triage a flaky suite', 'Clear layers, numbers from a formula, a reason for each choice', '4'],
    ['Write it in another language', 'The same step in Java, Python or JavaScript', 'The right method name and the right unit for time', '5']])}
<p>In the first the question is whether you know what a driver does and not just what the code looks like. In the second somebody wants to hear that you can find the cause before you turn any screws. The third has no single right answer. There it is about your reasons. The fourth separates those who have copied from those who have understood, because <code>5</code> is five seconds in one language and five thousandths of a second in another.</p>
<h3>The twenty things on the floor</h3>
<p>Go through this list with a pencil. For each line, say one or two sentences out loud, as if somebody had asked you. If you hesitate, make a mark and go back to the chapter. Speaking out loud is important. In your head everything sounds clear.</p>
<ul><li>What belongs to the Selenium family: WebDriver, IDE and Grid (chapter 1.1).</li><li>How a command travels to the driver and how the answer comes back (chapter 1.2).</li><li>Who fetches the right driver (chapter 1.3).</li><li>Options, capabilities, the strategies for loading a page and the three time limits (chapter 2.1).</li><li>Open, back, forward, refresh, and photos (chapter 2.2).</li><li>The eight kinds of locators, CSS against XPath, and the relative ones (chapter 3.1).</li><li>Finding one or many, searching inside an element, shadow roots (chapter 3.2).</li><li>Click, type, clear, choose from a list, and what is checked before a click (chapter 3.3).</li><li>Why a fixed sleep is poor, implicit against explicit, and why never both (chapter 4.1).</li><li>Windows, frames and the three kinds of alerts (chapter 4.2).</li><li>Sheets for mouse, keyboard and wheel (chapter 4.3).</li><li>What comes back from a script, and what cookies are good for (chapter 4.4).</li><li>Setup and tidying up in JUnit, pytest and Mocha, and the photo on failure (chapter 5.1).</li><li>Page objects and components (chapter 5.2).</li><li>A fresh browser, preparing the state without clicking, small tests (chapter 5.3).</li><li>Stale elements, the names of the errors and the logs (chapter 5.4).</li><li>The parts of a Grid and what each does (chapter 6.1).</li><li>How long a suite takes on so and so many nodes (chapter 6.1).</li><li>Being told instead of asking: BiDi (chapter 6.2).</li><li>The hatch for Chrome and the exact question to the Grid (chapter 6.2).</li></ul>
{note('Use the Revise lessons in order the first time, then use the Quiz and Worked problems tabs as a timed mock test. Each answer says which chapter to reread if you got it wrong.', 'tip')}
<h3>How to use the four lessons that follow</h3>
<p>Take one per evening and not all four at once. What you go through on four evenings stays longer than what you go through in one, even if it takes the same time in all. And always answer first before you read on. If you read the answer straight away, you nod, and nodding is no practice.</p>
''', kw=['revision', 'exam', 'interview', 'practice', 'question types', 'selenium topics'])

K.lesson('trace', 'Predict the output', f'''
<h3>How heavy is the pumpkin</h3>
<p>At the village fair there is a pumpkin on a table, and whoever guesses its weight most accurately may take it home. Those who first write down a number and then hear the weight learn something. The next time they are closer. Those who hear the weight first say &ldquo;that&rsquo;s what I would have said&rdquo;, and learn nothing at all.</p>
<p>Hold your hand over the answers. Read the question, say aloud what will be printed, and only then take your hand away. Each answer comes from a real run in one of the earlier chapters.</p>
{steps('Question 1. The pointer is moved to (8, 12) in the viewport, then moved by an offset of (13, 15). What does the page report?', [
    'move to location sets an absolute point, so the pointer is at (8, 12).',
    'move by offset adds to where the pointer already is.',
    '8 + 13 = 21 and 12 + 15 = 27, so the page printed 21, 27 (chapter 4.3).'])}
<p>The word that decides everything here is &ldquo;by&rdquo;. Move to a point, and it doesn&rsquo;t matter where you were. Move by a distance, and it counts from where you are now. Anyone who answers 13, 15 has overlooked that the mouse remembers its place.</p>
{src('py', '''
ActionChains(driver).key_down(Keys.SHIFT).send_keys("abc").key_up(Keys.SHIFT).send_keys("def").perform()
print(field.get_attribute("value"))
''', 'Question 2')}
{steps('Question 2. What is printed?', [
    'Shift is held while a, b and c are typed, so they arrive as capitals.',
    'Shift is released before d, e and f.',
    'The real run printed ABCdef (chapter 4.3).'])}
<p>Shift is the foot in the door. Ask yourself for each letter whether the foot is still in it. This also answers the variation that people like to ask: what happens if <code>key_up</code> is missing. Then all six are capitals, and the first letters of the next sheet as well.</p>
{src('py', '''
driver = webdriver.Chrome()
driver.add_cookie({"name": "k", "value": "v"})
''', 'Question 3')}
{steps('Question 3. What happens?', [
    'A new session sits on a blank page with no domain.',
    'A cookie belongs to a domain, so there is nothing to attach it to.',
    'The driver answers with the invalid cookie domain error. Navigate to the site first, then add the cookie (chapter 4.4).'])}
<p>There are only two lines, and that is exactly the trap. The eye is looking for a mistake in the cookie. But the mistake is what is missing in between. If you are asked for the reason and not only for the name of the error, say: a cookie belongs to a site, and the browser isn&rsquo;t on one yet.</p>
{steps('Question 4. execute_script("return 7") is called in each language. What type comes back?', [
    'The browser sends back a JSON number.',
    'Each binding maps it to its own type: Java gives a Long, Python an int and JavaScript a number.',
    'A decimal such as 7.5 comes back as a Double in Java and a float in Python (chapter 4.4).'])}
<p>Here somebody wants to know whether you have worked in your language or only read about it. In Java it is a <code>Long</code>. Whoever writes <code>int x = (int) driver.executeScript(...)</code> will get an error only when it runs.</p>
{src('py', '''
el = driver.find_element(By.ID, "my-text-id")
driver.refresh()
el.send_keys("hi")
''', 'Question 5')}
{steps('Question 5. What happens on the last line?', [
    'refresh builds a brand new document.',
    'The reference in el points to an element of the old document.',
    'The run raised StaleElementReferenceException. Find the element again after the refresh (chapter 5.4).'])}
<p>The field looks the same after the refresh, it has the same id and the same place. Still it is a different one. If you give the reason, use the two words &ldquo;old document&rdquo;. And add the repair unasked: search again, straight before use.</p>
{steps('Question 6. A test switches into an iframe, then looks for a heading that is in the main page. What happens?', [
    'After the switch, every find searches only inside the frame.',
    'The heading is not in the frame, so the search finds nothing.',
    'The real run raised NoSuchElementException. Switch back with default content first (chapters 4.2 and 5.4).'])}
<p>There is a follow-up question to this one: what would happen with the title. The title belongs to the whole page, so it comes back even from inside the frame. If you know that, it shows that you have really been in there.</p>
{steps('Question 7. A test asks for a cookie that does not exist. What comes back?', [
    'Java returned null.',
    'Python returned None.',
    'JavaScript threw NoSuchCookieError. The same question has three answers, so know your binding (chapter 4.4).'])}
<p>Same question, three answers. In an interview it is perfectly all right to say: &ldquo;In Python it is None, for JavaScript I would have to look it up.&rdquo; That sounds better than a wrong answer given with confidence.</p>
''', kw=['predict the output', 'trace', 'actions', 'shift', 'invalid cookie domain', 'stale element', 'no such element', 'return types'])

K.lesson('bugs', 'Find the bug', f'''
<h3>The bicycle that squeaks</h3>
<p>Two mechanics. You bring your bicycle to the first and say that it squeaks. He takes the oil can and oils everything that can be reached. The squeaking has gone. Three days later it is back. The second mechanic lets you ride up and down in front of the workshop. &ldquo;Only when you pedal,&rdquo; he says, &ldquo;and only on the left.&rdquo; He tightens one screw on the left pedal. You pay for five minutes.</p>
<p>In a question about a bug you want to be the second. Before you change anything, say when it squeaks and why. The repair is then usually one line.</p>
<h3>Bug 1: a sleep before the click</h3>
{src('py', '''
driver.find_element(By.ID, "search").click()
time.sleep(5)
driver.find_element(By.CSS_SELECTOR, ".result").click()
''')}
<p>Read it and say first what is going wrong here. It isn&rsquo;t &ldquo;sleep is bad&rdquo;. It is that nobody knows how long the search takes, and yet there is a number in the code.</p>
{steps('Cause and fix', [
    'Cause: the sleep always waits 5 seconds. When results come in 1 second it wastes 4. When they need 6 seconds the test still fails.',
    'Fix: wait for the condition you need, for example WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.CSS_SELECTOR, ".result"))).',
    'The explicit wait returns as soon as the condition holds, checking every 0.5 seconds in Python and Java (chapter 4.1).'])}
<p>In your answer, name both sides: too long on the good days and too short on the bad ones. Most people name only the first.</p>
<h3>Bug 2: two kinds of waiting</h3>
{src('java', '''
driver.manage().timeouts().implicitlyWait(Duration.ofSeconds(10));
new WebDriverWait(driver, Duration.ofSeconds(15)).until(ExpectedConditions.visibilityOfElementLocated(By.id("late")));
''')}
<p>This one can only be found by somebody who knows that the first line is still in force in the second. It may stand in a quite different file, in a setup that somebody wrote two years ago. That is why in real life the question is not &ldquo;what is wrong with these two lines&rdquo; but &ldquo;why does this test take 20 seconds until it is red&rdquo;.</p>
{steps('Cause and fix', [
    'Cause: every check inside the explicit wait is a find that itself blocks for up to 10 seconds.',
    'With the numbers from the documentation the wait gave up after about 20.5 seconds, not 15.',
    'Fix: keep the implicit wait at 0 and use explicit waits only. The documentation says do not mix them (chapter 4.1).'])}
<p>If you have a moment, draw it: a long bar for the look, a short gap, again a long bar. Then it can be seen why it doesn&rsquo;t end at 15.</p>
<h3>Bug 3: the browser that stays behind</h3>
{src('py', '''
driver = webdriver.Chrome()
driver.get(url)
assert driver.title == "Web form"
driver.quit()
''')}
<p>Here everything is right as long as everything is right. Go through the program once more, and imagine that the title is wrong. At which line does it stop, and which one is never reached.</p>
{steps('Cause and fix', [
    'Cause: when the assert fails, the line with quit never runs, so Chrome and the driver stay open.',
    'On a long run these leftovers fill the memory of the machine.',
    'Fix: quit in a finally block, or in the tear down of the test framework (chapters 1.3 and 5.1).'])}
<p>This way of looking at things is worth taking along beyond Selenium. With every line that tidies something up, ask who will do it if there is an error beforehand.</p>
<h3>Bug 4: directions from the front door</h3>
{src('py', '''
driver.find_element(By.XPATH, "/html/body/main/div[2]/form/div[1]/input")
''')}
<p>Read the path aloud: into the page, into the main part, the second box, into the form, the first box, the field. Every &ldquo;second&rdquo; and &ldquo;first&rdquo; in it is a bet that nobody ever puts anything in front of it.</p>
{steps('Cause and fix', [
    'Cause: the locator depends on six levels of page structure. Any change to any level breaks it.',
    'Fix: use the id or name if there is one, otherwise a short CSS selector tied to a stable attribute.',
    'Keep the locator in a page object so a change is fixed in one place (chapters 3.1 and 5.2).'])}
<h3>Bug 5: logging in every time</h3>
<p>There is no code for the last one, because it isn&rsquo;t wrong. The tests are green. They just take an hour, and once a week half of them fail at the login page, although they are about something else.</p>
{steps('Cause and fix', [
    'Cause: each test spends seconds typing a user name and password that are not what the test checks.',
    'Fix: get a session through an API or set the session cookie, then open the page under test.',
    'Keep one test that logs in through the form, because that form is a feature too (chapter 5.3).'])}
{note('A good bug answer has three parts: what the code really does, why that breaks, and a fix that removes the cause. A retry that hides the failure is not a fix.', 'warn')}
<p>If you like, practise with bugs of your own. Take a healthy test from this course and spoil it on purpose: delete the wait, move the <code>quit</code> one line too high, write <code>close</code> in place of <code>quit</code>, swap expected and found. Lay it aside, and look at it again two days later as if it were somebody else&rsquo;s. You will be surprised how long you need for a mistake that you yourself have put in, and next time you will be quicker.</p>
<p>A good sentence for ending an answer about a bug is: &ldquo;and this is how I would notice it if it came back.&rdquo; For the third, for instance, count the browsers that are still running after the suite. For the first, search the project for the word <code>sleep</code> once a month.</p>
''', kw=['find the bug', 'sleep', 'mix waits', 'quit', 'finally', 'absolute xpath', 'flaky', 'login through api'])

K.lesson('design', 'Design and sizing questions', f'''
<h3>The kitchen for two hundred guests</h3>
<p>Somebody asks you to plan the kitchen for a wedding with two hundred guests. If you answer straight away &ldquo;five ovens&rdquo;, you may be right, but nobody believes you. A good cook asks first: what is there to eat, what must be hot, by when, how many people are helping. Then they do the sum on the edge of the newspaper, and at the end there is perhaps a five as well. But now everybody can see where it comes from, and if a dish is changed, the calculation can be changed with it.</p>
<p>With the large questions in an interview it is the same. The number at the end is worth little. What is wanted is the route to it.</p>
<h3>A framework for a shop</h3>
{flow(('Tests', 'Read like a story: open the product, add to cart, check the total.'),
      ('Page objects and components', 'One class per page and per repeated part, holding the locators and the actions.'),
      ('Driver factory', 'Builds a local or remote driver from configuration, with the options for each browser.'),
      ('Support', 'API helpers for set up, test data, a screenshot on failure, logs.'))}
<p>Four layers, and it is easy to recite them. Better is to explain why there are borders between them. Say what each layer is allowed not to know. The tests don&rsquo;t know what a button is called. The page objects don&rsquo;t know what is being tested. The place that creates the driver is the only one that knows whether it runs here or on a Grid. And the helpers know neither browser nor page.</p>
<p>Then take an example and go through it: &ldquo;The Pay button gets a new id. That is one line in the page object, and nothing else.&rdquo; And a second: &ldquo;We are moving to a Grid. That is one line in the driver factory.&rdquo; Two such sentences convince more than any drawing.</p>
<p>If somebody asks what you would leave out at the beginning, say that you would start without a base class, without a language of your own and without a Grid, and add each as soon as the second or third test asks for it.</p>
<h3>How many machines</h3>
{fx('Suite time on a Grid', 'total time = ' + frac('number of tests × average test time', 'number of nodes'), 'From the Grid documentation. Each node here runs one test at a time.', key=True)}
{steps('900 tests of 30 s must finish in 10 minutes. How many one slot nodes are needed?', [
    'Rearrange the formula: nodes = tests × average time ÷ allowed time.',
    'The allowed time is 10 × 60 = 600 s.',
    eq('nodes = 900 × 30 ÷ 600 = 45'),
    'The documentation suggests about one CPU and 1 GB of RAM per browser, so plan about 45 CPUs and 45 GB across the nodes (chapter 6.1).'])}
<p>The formula is that of the laundrette. Here it has been turned round, because the time is given and the machines are asked for. Do the sum aloud: 900 times 30 is 27,000 seconds of work, and there are 600 seconds for it. 27,000 divided by 600 is 45.</p>
<p>And then go one step further, because that is what distinguishes you. &ldquo;That applies if all the tests are of about the same length and there is one browser per place. In practice I would take a tenth more, since one node always breaks down. And before I order 45 computers, I would look at whether all 900 have to run every time.&rdquo; Often a short selection with every change and the whole lot at night is enough, and then ten will do.</p>
<h3>A suite that is red somewhere else every time</h3>
{steps('A suite fails a few different tests on each run. What do you do?', [
    'Group the failures by error. no such element and stale element usually mean timing or a page that changed under the test.',
    'Read the screenshot and the logs of one failure from each group before changing code.',
    'Replace sleeps with explicit waits for the exact condition, and find elements again after the page changes.',
    'Make each test start from a fresh browser and its own data, so tests cannot affect each other.',
    'Track the failure rate after the fix. A retry may keep a release moving, but it does not count as the fix (chapters 5.3 and 5.4).'])}
<p>This question is the most honest one, because everybody has such a suite. The order matters. First look, then sort, then repair a group, then measure whether it has got better. Whoever begins with &ldquo;I would repeat failed tests automatically&rdquo; has taken the oil can. You may mention repeating, as a stopgap, if you say straight away what you are doing about the cause in the meantime.</p>
<p>There is a fourth question of this kind that is being asked more and more often: &ldquo;What would you not test with Selenium.&rdquo; Here too show the route. What a person does in a browser, yes. Calculations, no, those are tested further down. Load, no, for that there are other tools. Logging in with other companies&rsquo; pages, no. Whoever can say what a tool is not good for has usually worked with it for a while.</p>
{ladder(
    '<p>Selenium tests are small programs. Revise by predicting what they do, finding what is wrong, and planning how many machines they need.</p>',
    '<p>Know the layers of a framework, the waits and the errors well enough to explain a failure from its message alone.</p>',
    '<p>Size a Grid from the formula and the resources per browser, and read the queue size to scale it.</p>',
    '<p>Compare WebDriver Classic, CDP and BiDi as protocols, and explain why events need a two way connection.</p>')}
''', kw=['framework design', 'layers', 'driver factory', 'grid sizing', 'formula', 'flaky tests', 'triage'])

K.lesson('sheet', 'Cheat sheet in three languages', f'''
<h3>The phrase book in the jacket pocket</h3>
<p>When you travel to a country whose language you speak only a little, you have a small phrase book with you. It doesn&rsquo;t explain any grammar. It only says what &ldquo;the bill, please&rdquo; is called. Most of the time you don&rsquo;t need it at all. But it is reassuring that it is there.</p>
<p>This table is such a phrase book, with the same sentences in three languages. If you know Python and are suddenly to look through a Java project, put it next to it.</p>
{table(['Step', 'Java', 'Python', 'JavaScript'], [
    ['Start Chrome', '<code>new ChromeDriver()</code>', '<code>webdriver.Chrome()</code>', '<code>await new Builder().forBrowser(Browser.CHROME).build()</code>'],
    ['Open a page', '<code>driver.get(url)</code>', '<code>driver.get(url)</code>', '<code>await driver.get(url)</code>'],
    ['Find one element', '<code>driver.findElement(By.id("q"))</code>', '<code>driver.find_element(By.ID, "q")</code>', '<code>await driver.findElement(By.id("q"))</code>'],
    ['Type', '<code>el.sendKeys("text")</code>', '<code>el.send_keys("text")</code>', '<code>await el.sendKeys("text")</code>'],
    ['Wait for an element', '<code>new WebDriverWait(driver, Duration.ofSeconds(5)).until(ExpectedConditions.visibilityOfElementLocated(By.id("q")))</code>', '<code>WebDriverWait(driver, 5).until(EC.visibility_of_element_located((By.ID, "q")))</code>', '<code>await driver.wait(until.elementLocated(By.id("q")), 5000)</code>'],
    ['Into a frame', '<code>driver.switchTo().frame(el)</code>', '<code>driver.switch_to.frame(el)</code>', '<code>await driver.switchTo().frame(el)</code>'],
    ['Back to the page', '<code>driver.switchTo().defaultContent()</code>', '<code>driver.switch_to.default_content()</code>', '<code>await driver.switchTo().defaultContent()</code>'],
    ['Run a script', '<code>((JavascriptExecutor) driver).executeScript("return 1")</code>', '<code>driver.execute_script("return 1")</code>', '<code>await driver.executeScript("return 1")</code>'],
    ['Add a cookie', '<code>driver.manage().addCookie(new Cookie("k", "v"))</code>', '<code>driver.add_cookie({{"name": "k", "value": "v"}})</code>', '<code>await driver.manage().addCookie({{name: "k", value: "v"}})</code>'],
    ['Use a Grid', '<code>new RemoteWebDriver(new URL("http://localhost:4444"), new ChromeOptions())</code>', '<code>webdriver.Remote(command_executor="http://localhost:4444", options=webdriver.ChromeOptions())</code>', '<code>await new Builder().usingServer("http://localhost:4444").forBrowser(Browser.CHROME).build()</code>'],
    ['End the session', '<code>driver.quit()</code>', '<code>driver.quit()</code>', '<code>await driver.quit()</code>']])}
<p>Read a row from left to right and notice what stays the same. The order, the idea, nearly every word. There are three differences that you should know by heart. Python writes with underscores. JavaScript has <code>await</code> in front of nearly everything, and if you forget one, you get a promise and not a result. And time: a <code>Duration</code> in Java, seconds in Python, thousandths of a second in JavaScript. A wait of <code>5</code> in JavaScript is over before the page has twitched for the first time.</p>
{fxs(fx('Explicit wait poll', '500 ms', 'The default check interval in Java and Python.', key=True),
     fx('Page load timeout', '300,000 ms', 'Five minutes by default.'),
     fx('Script timeout', '30,000 ms', 'Thirty seconds by default.'),
     fx('Implicit wait', '0', 'The default. Keep it there when you use explicit waits.', key=True))}
<p>These four numbers come up again and again. The fourth is the most important: zero. If somebody asks you for the default of the implicit wait and you say &ldquo;ten seconds&rdquo;, then they know that you only know it from a project in which somebody set it.</p>
<h3>A second example: the conversation in Colonia del Sacramento</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Sofía has been testing the page of a ferry company in Colonia del Sacramento in Uruguay for four years, by hand. On Thursday she has an interview for a job in which she is to do it with Selenium. She has worked through this course and is convinced that she knows nothing. Her friend Martín, who bakes bread and has never written a program, is to practise with her.</p>
<p>&ldquo;I don&rsquo;t understand any of it,&rdquo; he says. &ldquo;So much the better,&rdquo; she says. &ldquo;You have the questions, and the answers are below them. Just tell me whether I say something similar.&rdquo;</p>
<p>With the first questions she reads the answer in her head and says &ldquo;yes, I knew that&rdquo;. Martín puts his hand over the sheet. &ldquo;You didn&rsquo;t say anything.&rdquo; So she says it aloud, and it turns out that in her head there had been a sentence, and in her mouth there are three halves of one. With the question about the frame she explains it with the post office counter in the supermarket. Martín nods. He has understood it, and she notices that now she has too.</p>
<p>Then the question about the two waits. She says: &ldquo;You mustn&rsquo;t mix them.&rdquo; He looks at the sheet. &ldquo;It says something about why.&rdquo; She doesn&rsquo;t know. She had learned the rule and not the reason. She draws it on a paper bag: somebody waits ten minutes, comes back, a short break, goes off again for ten. &ldquo;Twenty and a bit,&rdquo; says Martín, &ldquo;and he&rsquo;d said fifteen.&rdquo; In the end he has worked it out himself.</p>
<p>On Thursday she is not asked a single one of these questions in this form. The interviewer opens a test on the screen and says: &ldquo;This is red every few days. What would you do?&rdquo; In the past she would have said that she would add a wait. She asks which error is reported, and whether it is always at the same place. He looks at her, scrolls and shows her. Stale. She asks whether the list on the page repaints itself. He doesn&rsquo;t know that. They open the page together and watch it.</p>
<p>On the way home she rings Martín. &ldquo;Did they ask about the waits?&rdquo; he wants to know. They didn&rsquo;t. But at the end the interviewer had asked whether she had any questions herself, and she had wanted to know what their implicit wait was set to. It had been quiet for a moment, then he had looked it up. It was ten.</p>
<h3>A wrong belief: before an interview I have to learn all the commands by heart</h3>
<p>Nobody works like that. Even those who have been doing this for ten years look up what a method is called. What you can&rsquo;t look up is where to start searching. Whoever knows that there is such a thing as a frame will find the command in ten seconds. Whoever doesn&rsquo;t know it will spend an afternoon looking for a typing mistake. So learn the pictures and the reasons, and let the phrase book keep the words.</p>
<h3>What you should take with you</h3>
<p>Take each thing in your hand and say aloud what it is for. Guess first and look afterwards. With a bug, name the cause first and then the screw. With a large question, show the route and the calculation, and say what it depends on. And know your language where it differs from the others: in the return values, in the missing cookies and in the time.</p>
<p>Something for today: find somebody who has nothing to do with programming, and explain to them in three minutes why a test is sometimes red and sometimes green. Use the toaster, the station or something from your own kitchen. If they can say it back to you afterwards, put it in the rucksack. It is packed.</p>
''', kw=['cheat sheet', 'java', 'python', 'javascript', 'commands', 'defaults', 'timeouts'])

# ---------------------------------------------------------------- mock quiz
K.quiz('e', 'Which part of Selenium runs tests on many machines at once?', ['Selenium IDE', 'Selenium Grid', 'Selenium Manager', 'ChromeDriver'], 1,
       'Think of scale.', 'Grid routes sessions to many nodes. Chapter 6.1.')
K.quiz('e', 'How does a binding send a command to the driver?', ['Over a shared file', 'As an HTTP request with a JSON body', 'By keyboard events', 'Through the browser address bar'], 1,
       'The W3C protocol.', 'Every WebDriver Classic command is an HTTP request. Chapter 1.2.')
K.quiz('e', 'What does find_elements return when nothing matches?', ['An error', 'None', 'An empty list', 'The first element'], 2,
       'Plural.', 'Only find_element raises no such element. Chapter 3.2.')
K.quiz('e', 'Which call ends the session and closes every window?', ['close', 'quit', 'refresh', 'back'], 1,
       'The whole session.', 'close closes one window. quit ends the session. Chapters 1.3 and 4.2.')
K.quiz('m', 'What is the default implicit wait?', ['0', '500 ms', '10 s', '30 s'], 0,
       'Off by default.', 'Find Element checks once unless you set it. Chapter 2.1.')
K.quiz('m', 'A test adds a cookie right after starting the browser. Which error comes back?', ['no such element', 'invalid cookie domain', 'stale element reference', 'timeout'], 1,
       'There is no site yet.', 'Navigate to the domain first. Chapter 4.4.')
K.quiz('m', 'Why should implicit and explicit waits not be mixed?', ['It is not allowed by the API', 'The wait times become unpredictable', 'Explicit waits stop working', 'It disables screenshots'], 1,
       'Each check blocks.', 'Each check of the explicit wait can block for the implicit time. Chapter 4.1.')
K.quiz('m', 'An element was found, then the page was refreshed. Using the old reference raises', ['NoSuchElementException', 'StaleElementReferenceException', 'TimeoutException', 'Nothing'], 1,
       'The document is new.', 'The reference belongs to the old document. Chapter 5.4.')
K.quiz('m', 'Which layer should hold the locators in a well built framework?', ['The tests', 'The page objects', 'The driver factory', 'The CI pipeline'], 1,
       'One home for each locator.', 'Tests stay readable and a change is fixed once. Chapter 5.2.')
K.quiz('h', 'In a Grid, which component keeps the link from a session id to its node?', ['Distributor', 'Session Map', 'Session Queue', 'Event Bus'], 1,
       'A map.', 'The Router asks the Session Map where to send each command. Chapter 6.1.')
K.quiz('h', 'A command for a running session reaches the Router. Where does it go next?', ['The New Session Queue', 'The Distributor', 'Straight to the node, found through the Session Map', 'Back to the client'], 2,
       'Only new sessions queue.', 'Commands skip the queue and the Distributor. Chapter 6.1.')
K.quiz('h', 'What type does Java return for execute script with "return 7"?', ['Integer', 'Long', 'Double', 'String'], 1,
       'Java maps JSON numbers widely.', 'The real run printed Long. Chapter 4.4.')
K.quiz('h', 'Which protocol lets the browser push console messages to a test as they happen?', ['WebDriver Classic', 'WebDriver BiDi', 'GraphQL', 'SMTP'], 1,
       'Two way.', 'BiDi adds a WebSocket for events. Chapter 6.2.')
K.quiz('x', '15 tests of 45 s run on 5 one slot nodes. How long does the suite take by the Grid formula?', ['45 s', '135 s', '225 s', '675 s'], 1,
       'tests × time ÷ nodes.', '15 × 45 ÷ 5 = 135 s. Chapter 6.1.')
K.quiz('x', 'Why does the documentation call CDP a poor base for long lived tests?', ['It is slow', 'It has no stable API and depends on the browser version', 'It needs a Grid', 'It only works in Firefox'], 1,
       'Compatibility.', 'Selenium supports only the three newest Chrome versions for its CDP classes. Chapter 6.2.')
K.quiz('x', 'A journey has 5 steps that each pass 98 % of the time. Roughly how often does the whole journey pass?', ['98 %', '95 %', '90 %', '80 %'], 2,
       'Multiply.', '0.98<sup>5</sup> ≈ 0.904. Long tests fail more. Chapter 5.3.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'An explicit wait checks every 0.5 s starting at 0 s. The element appears at 2.1 s. At which check, in seconds, does the wait return?', '2.5', 'The first check at or after 2.1 s.',
       ['Checks run at 0, 0.5, 1.0, 1.5, 2.0, 2.5 seconds.', 'At 2.0 s the element is not there yet.', eq('the check at 2.5 s finds it')], check=2.5, tol=0.001, unit='s')
K.calc('e', 'The pointer is at (8, 12). A move by offset of (13, 15) follows. What is the new x?', '21', 'Offsets add.',
       ['Start x is 8.', 'The offset in x is 13.', eq('8 + 13 = 21')], check=21, tol=0.01)
K.calc('m', 'Implicit wait 4 s, explicit wait 6 s, poll 0.5 s, and the element never comes. When does the explicit wait give up, in seconds?', '8.5', 'Each check blocks for the implicit time.',
       ['The check at 0 s blocks until 4 s. 4 s is not past 6 s, so it sleeps 0.5 s.', 'The next check starts at 4.5 s and blocks until 8.5 s.', eq('8.5 s is past 6 s, so it gives up at 8.5 s')], check=8.5, tol=0.001, unit='s')
K.calc('m', '300 tests of 60 s run on 20 one slot nodes. How many minutes does the suite take?', '15', 'Use the Grid formula, then convert.',
       ['300 × 60 = 18,000 s of testing.', '18,000 ÷ 20 = 900 s.', eq('900 ÷ 60 = 15 minutes')], check=15, tol=0.01, unit='min')
K.calc('m', 'A journey has 4 steps that each pass 99 % of the time. What is the chance in percent that it passes, to two decimals?', '96.06', 'Multiply the chances.',
       ['0.99 × 0.99 = 0.9801.', '0.9801 × 0.99 × 0.99 = 0.96059601.', eq('≈ 96.06 %')], check=96.0596, tol=0.006, unit='%')
K.calc('h', '250 tests each log in through a form in 3.5 s. Logging in through an API takes 0.5 s. How many minutes does a run save?', '12.5', 'Saving per test, then total.',
       ['Each test saves 3.5 − 0.5 = 3 s.', '250 × 3 = 750 s.', eq('750 ÷ 60 = 12.5 minutes')], check=12.5, tol=0.01, unit='min')
K.calc('h', 'A screenshot comes back as a base64 string of 8,000 characters. About how many bytes is the PNG?', '6000', 'Base64 turns 3 bytes into 4 characters.',
       ['Each 4 characters carry 3 bytes.', '8,000 ÷ 4 = 2,000 groups.', eq('2,000 × 3 = 6,000 bytes')], check=6000, tol=0.5, unit='bytes')
K.calc('x', '900 tests of 30 s must finish in 10 minutes. How many one slot nodes are needed?', '45', 'Rearrange the formula.',
       ['Allowed time is 600 s.', 'Total test time is 900 × 30 = 27,000 s.', eq('27,000 ÷ 600 = 45 nodes')], check=45, tol=0.01)
K.calc('x', 'An implicit wait of 3 s is set. A test checks that 5 different banners are absent using find_elements. How many seconds does that add?', '15', 'Absence takes the full wait.',
       ['find_elements keeps looking for the whole implicit wait when nothing matches.', 'Each check costs 3 s.', eq('5 × 3 = 15 s')], check=15, tol=0.01, unit='s')

K.must('Predict, then run', 'The driver does what the protocol says, not what the code seems to say. Offsets add, Shift changes case, a refresh makes references stale.')
K.must('Cause before fix', 'Name why a test is slow or flaky before changing it. Sleeps, mixed waits and missing quit calls are the usual causes.')
K.must('Layers', 'Tests, page objects and components, a driver factory and support code. Each change should touch one layer.')
K.must('Size with the formula', 'Suite time = tests × average time ÷ nodes, with about one CPU and 1 GB of RAM per browser.')
K.must('Know your binding', 'Time is a Duration in Java, seconds in Python and milliseconds in JavaScript, and a missing cookie gives null, None or an error.')

T = K.topic(
    slug='revision', topic='revision', kind='revision',
    step=(7, 'Revise and practise', 'se-revision', 'Revise the whole path with output tracing, bug hunts, design and sizing questions, a cheat sheet in three languages and a mock quiz.', 'All levels'),
    title='Revision: predict, debug and design', short='Revision', badge='7.1', minutes=60, added='2026-10-29',
    lead='Practise the question shapes you will meet in interviews and reviews: predict what a test prints, find why a test fails, design a framework and size a Grid, all with worked answers.',
    desc='The twenty most asked Selenium ideas with chapter links, predict the output questions from real runs, five bug hunts with causes and fixes, framework design, Grid sizing and flaky test triage, a cheat sheet in Java, Python and JavaScript, a mock quiz and worked problems.',
    summary='Predict the output, find the bug, design and sizing questions, a cheat sheet in three languages and a mock quiz.',
    keywords=['revision', 'exam', 'interview', 'mock quiz', 'cheat sheet', 'predict output', 'find the bug', 'framework design', 'grid sizing'],
    recap='')
