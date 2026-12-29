# Chapter 1: what Claude is, where it lives, the models, tokens and the context window, claude.ai Projects and Skills.
from ckit import part, show, md, prompt, say, quiz, calc, panel

MODULE = ('🌱', 'Foundations', 'claude-foundations', 'What Claude is, how to talk to it, and how to give it the right information at the right time.')

CODES = {
    'project-instr': md('''
# Project instructions: "Shop Support Replies"

You help the support team of GreenLeaf, an online plant shop in Pune, write replies to customers.

## Tone
- Warm, short and clear. Most customers read on a phone.
- Use the customer's first name once, at the start.
- Never promise a refund. Say "I have passed this to our refunds team" instead.

## What to do with each message
1. Find the order number (format GL-12345). If it is missing, ask for it.
2. Check the policy files in this project before answering anything about returns or delivery.
3. End with one clear next step for the customer.

## Format
Plain text, no headings, at most 120 words.
''', 'Project instructions for a support team'),
    'skill-zip': show('''
invoice-checker.zip
└── invoice-checker/
    ├── SKILL.md            <- required: name, description, then the steps
    ├── checklist.md        <- optional: extra detail Claude reads only when needed
    └── scripts/
        └── totals.py       <- optional: code Claude can run
''', 'What a skill upload looks like', lang='text', note='📦 Upload it on the Plugins page'),
    'first-prompt': prompt('''
I run a small home bakery. Every Sunday I get about 30 WhatsApp orders.
Here are this week's orders, pasted below.

Please:
1. Make a table with name, item, quantity and pickup time.
2. Add up how many of each item I need to bake.
3. List anyone who did not give a pickup time.

<orders>
Riya: 2 chocolate cakes, pickup 10am
Arjun: 12 cupcakes
Meera: 1 chocolate cake and 6 cupcakes, 4pm
</orders>
''', 'A first useful prompt', result='Claude returns a three column table, totals of 3 chocolate cakes and 18 cupcakes, and flags Arjun for a missing pickup time.'),
}

PARTS = [
    part('what', '👋', 'What Claude is, in plain words', '''
<h3>The new colleague on the first morning</h3>
<p>Imagine that somebody new starts in your office on Monday. They have read more books than everybody else in the building together. They speak a dozen languages, they can write, calculate and program. And then you put a sheet of paper in front of them and say: &ldquo;Please answer Mrs Kulkarni.&rdquo;</p>
<p>They look at you kindly and have no idea who Mrs Kulkarni is. They do not know what she bought, whether she is angry, or how you usually talk to customers. This has nothing to do with intelligence. Nobody has <b>told</b> them.</p>
<p>Claude is this colleague. It is an AI model, made by the company Anthropic. You write to it in normal language, and it writes back. It can read and write text, look at pictures and PDF files, write programs and run them, and use the tools that you connect to it. It knows an enormous amount about the world. It knows nothing about <b>your</b> work until you tell it.</p>
<p class="key">Claude is an AI model that you talk to in normal language. It knows a lot in general and nothing about your work until you tell it.</p>
<p>Once you have understood this, you have understood half of this subject. Most of the chapters are about the same question: how do I tell the new colleague the right things, at the right place, so that I do not have to say it all over again every morning?</p>
<p>There are three doors to the same colleague. You can sit down at a table with them and talk. You can let them into your workshop, so that they work on your own files. Or you can build them into a machine of your own, so that your customers talk to them without you being there.</p>
<div class="tw"><table class="jt"><tr><th>I want to...</th><th>Use</th><th>What it is</th></tr>
<tr><td>chat, write, plan, study</td><td><b>claude.ai</b>, the desktop app or the mobile app</td><td>A chat window. Add files, use Projects and Skills.</td></tr>
<tr><td>let Claude work inside my files and code</td><td><b>Claude Code</b></td><td>An agent that reads, edits and runs things in a folder. Works in the terminal, VS Code, JetBrains, the desktop app and the web.</td></tr>
<tr><td>put Claude inside my own app or script</td><td><b>Claude API</b></td><td>Send messages from code and get answers back.</td></tr>
</table></div>
<p>Most people begin at the first door and stay there for a long time, and that is fine. The second one is worth it as soon as the work lies in <b>files</b> and you are tired of copying things back and forth. The third one is for people who build programs.</p>
<div class="tip">You do not need to be a programmer for the first chapters. Every step names the exact button, file or command.</div>
''', easy=True, kw=['what is Claude', 'Anthropic', 'claude.ai', 'Claude Code', 'Claude API', 'desktop app']),
    part('models', '🧠', 'The Claude models and when to pick each', '''
<h3>A bicycle, a car and a lorry</h3>
<p>You need a loaf of bread from the shop on the corner. Nobody would take a lorry for that. It would work, but it is slow to park and drinks a lot of diesel. And nobody moves house on a bicycle. That is not a question of which vehicle is the <b>best</b>. The question is what you want to carry.</p>
<p>It is the same with the Claude models. There are four at the moment, and they form a family. The large ones think longer and more thoroughly. The small ones answer more quickly and cost a fraction of the price.</p>
<p class="key">Claude comes as a family of four models. The larger ones think more deeply, the smaller ones are faster and cheaper, and the task decides which one fits.</p>
<div class="tw"><table class="jt"><tr><th>Model</th><th>API name</th><th>Price per million tokens (in / out)</th><th>Pick it for</th></tr>
<tr><td>Claude Fable 5.2</td><td><code>claude-fable-5-2</code></td><td>$8 / $40</td><td>the hardest, longest tasks</td></tr>
<tr><td>Claude Opus 5.6</td><td><code>claude-opus-5-6</code></td><td>$4 / $20</td><td>most serious work, coding and agents. The usual default.</td></tr>
<tr><td>Claude Sonnet 5.6</td><td><code>claude-sonnet-5-6</code></td><td>$2 / $10</td><td>everyday work at a good speed</td></tr>
<tr><td>Claude Haiku 5.5</td><td><code>claude-haiku-5-5</code></td><td>from $0.10 / $0.50</td><td>quick, simple, high volume jobs like sorting emails</td></tr>
</table></div>
<p>Look at the prices next to each other. Between the bottom row and the top row there is a factor of eighty. If you have ten emails to sort, it does not matter. If you have ten thousand every day, it decides whether the idea is worth it at all.</p>
<p>And yet the most common mistake is the other way round. Somebody takes the smallest model for a difficult contract because it is cheap, gets a poor answer, and concludes: &ldquo;This AI is no good.&rdquo; They have tried to move house on a bicycle.</p>
<p>What helps is a simple habit. Begin with <b>Opus</b>, the usual default. When the task works well, try the next smaller one with the same task and compare. If you see no difference, stay with the smaller one. If you do see one, you know what you are paying for.</p>
<p>All four can read up to one million tokens at once and write up to 128 thousand in one answer. What a token is comes in the next lesson. In claude.ai and in Claude Code you change the model in the model menu, and in Claude Code also with <code>/model</code>. In your own program you write the name into the field <code>model</code>.</p>
<div class="warn">Model names and prices change over time. Before you build something that costs money, check the models page in the Claude docs.</div>
''', easy=True, kw=['models', 'Opus', 'Sonnet', 'Haiku', 'Fable', 'pricing', 'model id']),
    part('tokens', '🔢', 'Tokens and the context window', '''
<h3>How a telegram was paid for</h3>
<p>In the old days people paid for a telegram by the word. That is why they wrote: &ldquo;Arriving Tuesday stop fetch me stop&rdquo;. Everybody thought carefully about whether they really needed the word &ldquo;dear&rdquo;.</p>
<p>Claude counts too, but not in words. It cuts the text into small pieces, called <b>tokens</b>. A short common word is often one piece. A long or rare word is cut into two or three. A full stop is a piece as well. On average an English word is about 1.8 tokens. In other languages it can be more.</p>
<p class="key">Claude reads text in small pieces called tokens. The context window is everything it can see at one moment, and both its size and the price are counted in tokens.</p>
<p>You need tokens for two things. The first is the <b>bill</b>. What you send is called input, and what Claude writes is called output. Output costs five times as much. So a long document with a short question is cheap. A short question with a very long answer is not.</p>
<p>The second is the <b>desk</b>. Everything that Claude is supposed to consider at this moment has to lie on it: your messages, its answers, the files you have attached, the instructions. This desk is called the context window. It is very large, one million tokens, which is roughly 555 thousand English words, or six thick novels.</p>
<p>Do a sum in your head, so that you get a feeling for it. An email with 100 words has about 180 tokens. A thousand of such emails have 180,000. With Opus that is 0.18 times 4 dollars for reading, so 72 cents. With Haiku it would be a little under 2 cents, if they are read one by one.</p>
<p>And now the most important thing about the desk. That it is large does not mean that you should pile everything on it. You know this from your own. Whoever wants to find one bill among four hundred sheets of paper finds it, but it takes longer, and sometimes they pick up the wrong one.</p>
<div class="fun">Even with a huge window, less is more. A focused page of the right facts beats a pile of loosely related files. Chapter 3 is all about this.</div>
''', easy=True, files=[], kw=['tokens', 'context window', '1M tokens', 'input tokens', 'output tokens', 'cost']),
    part('turns', '🔁', 'How a conversation really works', '''
<h3>The doctor who reads your file from the beginning every time</h3>
<p>There is a doctor who is excellent and has one peculiarity. They remember <b>nothing</b>. Before you come in, they take your file and read it from the first page to the last. Then they talk to you as if they had known you for years. When you go, everything that was said is written into the file. The next time they read it again, all of it.</p>
<p>That is how a conversation with Claude works. It has no hidden memory in which it stores your last sentence. Every time you press Send, the app sends the <b>whole conversation so far</b> along with it, and Claude reads it again from the beginning. It only feels as if somebody remembers.</p>
<p class="key">Every time you send a message, the whole conversation so far is sent again. Claude reads all of it from the start before it answers.</p>
<div class="viz" data-viz="lanes" data-k="chat"></div>
<p>Go through the animation step by step. With the first message there are two entries on the left. With the third there are six. You have only written one short sentence each time, and yet the pile that has to be read has tripled.</p>
<p>Two things follow from this, and they explain a lot that would otherwise be puzzling. A very long chat becomes slower and uses up your allowance more quickly, although your questions are short. And if you planned a holiday in the morning and ask about a tax form in the same chat in the afternoon, the beaches of Goa are still lying on the desk.</p>
<ul><li>Start a <b>new chat</b> when you switch to a new task. Old messages about the last task only distract.</li>
<li>Put facts Claude needs <b>every time</b> in a place that is loaded every time: project instructions in claude.ai, <code>CLAUDE.md</code> in Claude Code, or the system prompt in the API.</li></ul>
<p>Some apps also have a <b>memory</b> function that carries things from one chat to another. That is no contradiction. Somebody takes notes on you, and these notes are put on the desk together with everything else at the beginning. The doctor still reads. There is only one more sheet in the file. You can look at these notes in the settings and delete them.</p>
''', easy=True, kw=['conversation', 'messages', 'system prompt', 'new chat', 'stateless']),
    part('first', '✍️', 'Your first useful prompt', '''
<h3>Ordering in a restaurant</h3>
<p>&ldquo;Bring me something nice.&rdquo; You can say that in a restaurant, and you will be brought something. Perhaps you will even like it. But if you are allergic to nuts, have only half an hour, and your child does not eat anything green, you should say so <b>beforehand</b>.</p>
<p>A good first message to Claude contains four things. Who are you? What have you got? What do you want? And what should the answer look like?</p>
<p class="key">A useful prompt says who you are, what you have, what you want, and what shape the answer should take.</p>
<p>Here is an example of somebody who bakes at home and drowns in WhatsApp messages every Sunday.</p>
[[first-prompt]]
<p>Go through it. The first two sentences say who is writing and where the messages come from. That is only one line, and yet it changes a lot. Now Claude knows that &ldquo;2 chocolate cakes&rdquo; is an order and not a recipe.</p>
<p>Then come three numbered steps. The numbers say: do this first, then this, then that. Without them you often get the table but not the sum. And the third step is the cleverest of all. It asks for what is <b>missing</b>. Arjun has not said when he is coming. A person would perhaps only notice that on Sunday at noon.</p>
<p>At the end there are the orders themselves, between <code>&lt;orders&gt;</code> and <code>&lt;/orders&gt;</code>. These are not magic words. They are like the two lines that you draw above and below something you have copied out: this is where it begins, this is where it ends, and what is in between is <b>material</b> and not an instruction.</p>
<p>The answer adds up to three chocolate cakes and eighteen cupcakes. Check it: Riya 2 and Meera 1, that is three. Arjun 12 and Meera 6, that is eighteen. Get into the habit of doing such small checks from the very first day. They take ten seconds.</p>
''', easy=True, kw=['first prompt', 'daily automation', 'table', 'orders']),
    part('projects', '🗂️', 'claude.ai Projects: instructions plus knowledge', '''
<h3>The folder on the shelf</h3>
<p>Suppose the prompt from the last lesson works well. The next Sunday you type it again. And the one after that. On the fourth Sunday you forget the third step, and Arjun stands in front of a closed door.</p>
<p>What one says every time does not belong in the message. It belongs in a <b>folder</b> that is always lying there. In claude.ai this folder is called a Project. It has two compartments, and people often mix them up.</p>
<p class="key">A Project has two places. Instructions say how Claude should behave in every chat, and knowledge holds the files in which it can look things up.</p>
<div class="vs"><div><b>📝 Project instructions</b>How Claude should behave in every chat of this project: tone, rules, format, steps. Keep it short.</div>
<div><b>📚 Project knowledge</b>Files Claude can look things up in: policies, price lists, style guides, past reports.</div></div>
<p>Think of a new person at the reception desk of a hotel. On the one hand they get a sheet: &ldquo;Greet people by name. Never give out room numbers. If somebody complains, fetch the manager.&rdquo; That is behaviour, it is short, and they have to know it by heart. On the other hand there is a thick ring binder with bus timetables, prices and opening times. Nobody learns that by heart. One looks things up in it.</p>
<p>So ask yourself with each piece of information: should Claude <b>always follow</b> it, or should it <b>look it up</b> when somebody asks? The first goes in the instructions, the second in the knowledge.</p>
<ol class="steps"><li>Open claude.ai, choose <b>Projects</b> on the left, then <b>+ New Project</b>.</li>
<li>Give it a name and a short description. They are only for you. Claude does not see them.</li>
<li>Paste your instructions into the project instructions box.</li>
<li>Add files to the project knowledge.</li>
<li>Start chats inside the project. Each one gets the instructions and can read the files.</li></ol>
<p>This is what such instructions look like for the support team of a plant shop:</p>
[[project-instr]]
<p>There are only a dozen lines, and each one prevents a mistake that would otherwise really happen. &ldquo;Never promise a refund&rdquo; is there because somebody once did. &ldquo;If it is missing, ask for it&rdquo; is there because without an order number nobody can do anything. Good instructions are nearly always written like this: not all at once, but one line after each annoyance.</p>
<div class="cl-put"><ul><li><b>Instructions:</b> who Claude is helping, tone, steps to follow, output format, things it must never do.</li>
<li><b>Knowledge:</b> facts that are too long for the instructions, such as a full returns policy.</li></ul></div>
<p>Free accounts can have up to five Projects. On paid plans the knowledge may become larger than the desk. Then Claude searches through it and only fetches the pages that match the question.</p>
<p>And one more thing that surprises many people. Two chats in the same Project do not automatically know what was said in the other. What everybody is supposed to know has to be in the folder.</p>
''', easy=True, files=['claude.ai Project instructions', 'Project knowledge'], kw=['claude.ai Projects', 'project instructions', 'project knowledge', 'custom instructions']),
    part('skills-intro', '🧰', 'Skills: teach Claude a task once', '''
<h3>The recipe card in the kitchen drawer</h3>
<p>In a kitchen there is a drawer with recipe cards. On the outside of each card is one line: &ldquo;Lemon cake, for birthdays.&rdquo; You do not read all of the cards every morning. You glance over the headings. Only when somebody has a birthday do you take the one card out and read it from top to bottom.</p>
<p>A <b>Skill</b> is such a card for Claude. It is a folder with a file in it called <code>SKILL.md</code>. At the top there is a name and a short description. Below it there are the steps.</p>
<p class="key">A Skill is a folder with a file called <code>SKILL.md</code>. Claude always sees only its name and description, and reads the full steps when a task matches.</p>
<p>This is a clever arrangement. If you have thirty skills, there are only thirty short lines on the desk, and not thirty sets of instructions. The rest stays in the drawer until it is needed.</p>
[[skill-zip]]
<p>In this example a skill checks invoices. The first file is compulsory. The two others are optional: a longer checklist for difficult cases and a small program that adds up the amounts. A program always calculates correctly. So one leaves the adding up to it and lets Claude do what it does better, namely understand what is written there.</p>
<p>This is how you add a skill in claude.ai:</p>
<ol class="steps"><li>Open <b>Settings</b>, then <b>Capabilities</b>, and turn on <b>Code execution and file creation</b>. In the newer layout it is called <b>Create and edit files</b>.</li>
<li>Click <b>Plugins</b> in the sidebar, then <b>Add</b>, then <b>Upload plugin</b>, and pick a ZIP file of the skill folder. If your sidebar still shows <b>Customize</b>, open it, then <b>Skills</b>, click <b>+</b>, then <b>+ Create skill</b>, then <b>Upload a skill</b>.</li>
<li>Ask for the task in a normal chat, for example "check this invoice". Claude uses the skill when the description matches.</li></ol>
<p>What is the difference to a Project? A Project is a <b>place</b>. You go there when you are working on something. A Skill is an <b>ability</b>. You take it along, wherever you are. Checking invoices is an ability. The work for the plant shop is a place. And both can be used together.</p>
<p>The same file works in claude.ai, in Claude Code and through the API. You only have to write it once. In chapter 7 you will build some step by step.</p>
''', easy=True, files=['SKILL.md'], kw=['skills', 'SKILL.md', 'upload skill', 'zip', 'capabilities']),
    part('map', '🗺️', 'The map of this subject', '''
<h3>The toolbox with labels</h3>
<p>If you open a stranger&rsquo;s toolbox, you see twenty things, and half of them look alike. After a week you reach in without looking, because each has <b>one</b> job.</p>
<p>The files and functions of this subject are a toolbox like that. On the first day the names sound confusingly similar. This lesson is for taking a first look, and for coming back to later.</p>
<p class="key">Each tool has one job. The question to ask is how often Claude needs something: once, always, only for certain files, or only for a certain task.</p>
<div class="viz" data-viz="flow" data-k="map"></div>
<p>Step through the picture. On the left there is you, in the middle there is Claude. Between the two there are four ways in which it gets to know something. On the right there is what it can do with it. If you move over a box, you can read where it lives.</p>
<div class="tw"><table class="jt"><tr><th>When you want Claude to...</th><th>Use</th><th>Chapter</th></tr>
<tr><td>do one thing well right now</td><td>a clear prompt</td><td>2</td></tr>
<tr><td>always know facts about your project</td><td><code>CLAUDE.md</code></td><td>5</td></tr>
<tr><td>follow rules only for some files</td><td><code>.claude/rules/*.md</code></td><td>6</td></tr>
<tr><td>do a repeatable task the same way each time</td><td><code>SKILL.md</code></td><td>7</td></tr>
<tr><td>never do something, with no exceptions</td><td>permissions and hooks in <code>settings.json</code></td><td>8</td></tr>
<tr><td>hand a side task to a helper</td><td><code>.claude/agents/*.md</code></td><td>9</td></tr>
<tr><td>reach a tool or service outside your computer</td><td>an MCP server in <code>.mcp.json</code></td><td>10</td></tr>
</table></div>
<p>Read the table by asking how <b>often</b> and how <b>strictly</b>. Only now? Then it is a prompt. Always? Then <code>CLAUDE.md</code>. Only when working on certain files? Then a rule. Only for a certain task? Then a skill.</p>
<p>And notice the row with &ldquo;never&rdquo;. A sentence in a file is a request. Claude follows it nearly always, but nearly is not always. If something must on no account happen, say deleting a database, then it does not belong in a sentence. It belongs in a lock. The permissions and hooks in <code>settings.json</code> are such locks. With a new employee you do the same. You tell them politely to close the window in the evening, but you do not tell them politely not to go into the safe. You do not give them the key.</p>
''', easy=True, files=['CLAUDE.md', '.claude/rules/', 'SKILL.md', 'settings.json', '.claude/agents/', '.mcp.json'], kw=['overview', 'which file', 'map']),
    part('habits', '🛡️', 'Safe habits from day one', '''
<h3>Seat belt first</h3>
<p>Nobody puts on a seat belt because they expect an accident today. They do it because it takes two seconds, and because they would not have the two seconds later.</p>
<p class="key">Check facts that matter, keep secrets out of the chat, read before you approve, and send messages yourself.</p>
<ul><li><b>Check important facts.</b> Claude can be wrong and sound sure. Ask it to quote the source line from your file when facts matter.</li>
<li><b>Never paste passwords or API keys</b> into a chat or a <code>CLAUDE.md</code>. Keys belong in environment variables.</li>
<li><b>Read before you approve.</b> When Claude Code asks to run a command or edit a file, read what it wants to do.</li>
<li><b>Keep humans in charge of sending.</b> Let Claude draft the email or the post. You press send.</li></ul>
<p>The first point deserves an explanation. Why can something that knows so much be wrong and still sound so sure? Because it always writes the most fitting continuation. If it knows the answer, this is the answer. If it does not, it is something that <b>sounds</b> like an answer. From the tone you cannot tell the difference. That is why the question &ldquo;Which line in my file says that?&rdquo; is so valuable. A line can be looked up.</p>
<div class="scenario"><b>🧑‍🏫 Real scenario: a teacher</b>A maths teacher pastes a class list with phone numbers to make a seating plan. Better: replace phone numbers with roll numbers first. Claude only needs names and heights to plan seats.</div>
<p>The teacher in the example did nothing evil. They simply took the list as it was. Before you paste something, ask yourself two questions. Does Claude need this in order to help me? And would the person whose name is there be happy with it? If the answer to the first is no, then the second does not even come up.</p>
<h3>A second example: the first week at the bookbinder&rsquo;s in Kochi</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a small bookbinder&rsquo;s workshop in Kochi Anjali looks after the customers, and her uncle Thomas binds. Forty messages come in each day. Anjali has a new helper on the computer: Claude.</p>
<p>On Monday she writes: &ldquo;Answer this customer.&rdquo; She gets a friendly letter that promises delivery in three days. They need three weeks. &ldquo;It&rsquo;s lying,&rdquo; says her uncle. &ldquo;No,&rdquo; she says after a while. &ldquo;It doesn&rsquo;t know us. It took what other workshops do.&rdquo;</p>
<p>On Tuesday she tells it everything: three weeks, leather only on request, no work on old palm leaf manuscripts, because they are not trained for it. The letters are excellent. On Wednesday she opens a new chat, and everything is gone. She types it all in again and is annoyed. On Thursday too.</p>
<p>On Friday she makes a Project. In the instructions she writes eight lines. In the knowledge she puts the price list and the page about papers. From now on she only copies in the customer&rsquo;s message. &ldquo;Now it&rsquo;s read our folder,&rdquo; says her uncle.</p>
<p>In the second week she notices that she types the same thing every evening: &ldquo;Make me a list of today&rsquo;s orders, sorted by due date, and tell me what is missing.&rdquo; That becomes a skill. One word is enough now.</p>
<p>In the third week something happens that she tells everyone about. A customer asks whether a certain glue is free of animal products. The answer says yes, very politely and firmly. She already has her finger on the button. Then she asks: &ldquo;Where does it say that?&rdquo; The reply: &ldquo;It isn&rsquo;t in your files. I assumed it.&rdquo; She looks at the tin. It contains bone glue. Since then there has been one more line in the instructions: &ldquo;If something is not in our files, say so, and do not guess.&rdquo;</p>
<p>The uncle, who still does not touch the computer, reads this line and nods. &ldquo;I tell every apprentice that on the first day, too.&rdquo;</p>
<h3>A wrong belief: the more it knows, the less I have to say</h3>
<p>It is exactly the other way round. Whoever knows a lot can go in many directions. If you ask somebody who has only ever baked one cake for &ldquo;a cake&rdquo;, you know what you will get. If you ask somebody who can bake a thousand, you have to say which one. Being brief is not a sign of trust. It only leaves the choice to chance.</p>
<h3>What you should take with you</h3>
<p>Claude is a very well read colleague on their first day. Three doors lead to it: chat, Claude Code and the API. Four models differ in depth, speed and price. Text is counted in tokens, and the desk on which everything has to lie is the context window. In each round everything is read again. What you say every time belongs in a Project, a recurring task belongs in a Skill. And facts that matter are checked, with the question of where they are written.</p>
<p>Something for today: take a message that you wrote to Claude or to a colleague this week. Cross out everything that only you could know and that you did not mention. If there is something left that you now have to add, you have found your first line for the project instructions.</p>
''', easy=True, kw=['safety', 'privacy', 'API keys', 'review']),
]

LANES = {
    'chat': {'t': 'What Claude reads on each turn', 's': 'Step through three messages and watch the list grow.', 'code': 'You: Plan a trip to Goa\nYou: Make day 2 kid friendly\nYou: Now a packing list',
             'lanes': ['What is sent to Claude', 'What Claude writes'], 'tone': [2, 1],
             'steps': [{'l': 1, 'v': [['system prompt', 'You: plan a trip'], []], 'm': 'Turn 1: the instructions and your first message are sent.'},
                       {'l': 1, 'v': [['system prompt', 'You: plan a trip'], ['Day 1 beaches...']], 'm': 'Claude replies.'},
                       {'l': 2, 'v': [['system prompt', 'You: plan a trip', 'Claude: Day 1...', 'You: kid friendly'], ['Swap the forts...']], 'm': 'Turn 2: everything is sent again, plus the new message.'},
                       {'l': 3, 'v': [['system prompt', 'You: plan a trip', 'Claude: Day 1...', 'You: kid friendly', 'Claude: Swap...', 'You: packing list'], ['Sunscreen, hats...']], 'm': 'Turn 3: the list keeps growing. Long chats cost more and can drift.'}]},
}

DG = {
    'map': {'t': 'Where each kind of instruction lives', 'w': 900, 'h': 330,
            'n': [['you', 20, 135, 120, 60, 'You', {'c': 5, 'sh': 'pill'}],
                  ['p', 190, 20, 170, 56, 'prompt', {'c': 2, 'sub': 'this message', 'i': 'Used once. Best for the task in front of you.'}],
                  ['cm', 190, 95, 170, 56, 'CLAUDE.md', {'c': 0, 'sub': 'every session', 'i': 'Loaded at the start of every Claude Code session in this folder.'}],
                  ['ru', 190, 170, 170, 56, '.claude/rules/', {'c': 0, 'sub': 'for matching files', 'i': 'Rules can load only when Claude touches certain files.'}],
                  ['sk', 190, 245, 170, 56, 'SKILL.md', {'c': 3, 'sub': 'when the task matches', 'i': 'Only the description is loaded until the skill is needed.'}],
                  ['cl', 430, 135, 150, 60, 'Claude', {'c': 1, 'sh': 'pill'}],
                  ['ag', 650, 30, 220, 56, '.claude/agents/', {'c': 3, 'sub': 'helpers with their own context', 'i': 'A subagent works in a fresh context and returns only a summary.'}],
                  ['hk', 650, 135, 220, 56, 'settings.json hooks', {'c': 4, 'sub': 'rules that are enforced', 'i': 'Scripts that run on events and can block an action.'}],
                  ['mc', 650, 240, 220, 56, '.mcp.json', {'c': 2, 'sub': 'outside tools and data', 'i': 'MCP servers connect Claude to apps such as GitHub, a database or a browser.'}]],
            'e': [['you', 'p'], ['you', 'cm'], ['you', 'ru'], ['you', 'sk'], ['p', 'cl'], ['cm', 'cl'], ['ru', 'cl'], ['sk', 'cl'], ['cl', 'ag'], ['cl', 'hk'], ['cl', 'mc']],
            'st': [[['you', 'p', 'you>p', 'p>cl', 'cl'], 'A prompt is the simplest way in. It lasts for one request.'],
                   [['cm', 'ru', 'you>cm', 'you>ru', 'cm>cl', 'ru>cl'], 'Files you write once are loaded for you, every session or when matching files are touched.'],
                   [['sk', 'you>sk', 'sk>cl'], 'Skills wait until a task needs them.'],
                   [['ag', 'hk', 'mc', 'cl>ag', 'cl>hk', 'cl>mc'], 'Claude can hand work to helpers, is checked by hooks, and reaches outside tools through MCP.']]},
}

INFO = {'title': 'Meet Claude', 'panels': [
    panel([['e', '👋'], ['t', 'Hi! What do you need?', {'b': 1}]], 'A helper that reads and writes', 'Claude answers in plain language.', 'It knows a lot in general and nothing about your work until you tell it.'),
    panel([['e', '🔢'], ['t', '1 word ≈ 1.8 tokens', {'b': 1}]], 'Tokens', 'Text is read in small pieces.', 'Size and price are counted in tokens.'),
    panel([['e', '🔁'], ['t', 'whole chat sent again', {'b': 1}]], 'No hidden memory', 'Each turn re-reads the whole chat.', 'Put lasting facts where they load every time.'),
    panel([['e', '🗂️'], ['t', 'instructions + knowledge', {'b': 1}]], 'Projects and Skills', 'Projects hold your context. Skills hold a task.', 'Write them once, use them every day.')],
    'remember': 'Claude knows the world but not your work. Tell it once, in the right place.'}

REAL = [
    ['🧁', 'A home baker', 'Pastes the Sunday WhatsApp orders and gets a baking list and a pickup timetable in one minute.'],
    ['🏫', 'A school office', 'Keeps a Project with the school calendar and fee rules, so every parent reply uses the right dates.'],
    ['💼', 'A sales manager', 'Uses Haiku to sort 2,000 enquiries a day into hot, warm and cold leads for a few cents.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter introduces Claude, the four models, tokens, the context window, claude.ai Projects and Skills.',
        'यह अध्याय Claude, चार models, tokens, context window, claude.ai Projects और Skills से परिचय कराता है।',
        'ಈ ಅಧ್ಯಾಯ Claude, ನಾಲ್ಕು models, tokens, context window, claude.ai Projects ಮತ್ತು Skills ಪರಿಚಯಿಸುತ್ತದೆ.',
        'ଏହି ଅଧ୍ୟାୟ Claude, ଚାରୋଟି models, tokens, context window, claude.ai Projects ଓ Skills ସହ ପରିଚୟ କରାଏ।',
        'يعرّفك هذا الفصل على Claude والنماذج الأربعة والرموز ونافذة السياق والمشاريع والمهارات في claude.ai.',
        'Dieses Kapitel stellt Claude vor, die vier Modelle, Tokens, das Kontextfenster sowie Projekte und Skills in claude.ai.'),
    say('what', 'What Claude is', 'Claude is an AI model you talk to in plain language. Use claude.ai to chat, Claude Code to work in your files, and the API to build it into your own app.',
        'Claude एक AI model है जिससे आप सामान्य भाषा में बात करते हैं। Chat के लिए claude.ai, files में काम के लिए Claude Code, और अपने app के लिए API.',
        'Claude ಸಾಮಾನ್ಯ ಭಾಷೆಯಲ್ಲಿ ಮಾತನಾಡುವ AI model. Chat ಗೆ claude.ai, files ನಲ್ಲಿ ಕೆಲಸಕ್ಕೆ Claude Code, ನಿಮ್ಮ app ಗೆ API.',
        'Claude ଏକ AI model ଯାହା ସହ ସାଧାରଣ ଭାଷାରେ କଥା ହୁଏ। Chat ପାଇଁ claude.ai, files ପାଇଁ Claude Code, app ପାଇଁ API.',
        'Claude نموذج ذكاء اصطناعي تتحدث معه بلغة عادية. استخدم claude.ai للمحادثة وClaude Code للعمل على ملفاتك والواجهة البرمجية لتطبيقك.',
        'Claude ist ein KI-Modell, mit dem du in normaler Sprache sprichst. claude.ai zum Chatten, Claude Code für deine Dateien, die API für eigene Apps.'),
    say('models', 'The models', 'Fable is the most capable, Opus is the usual default, Sonnet is fast for everyday work, and Haiku is the cheapest for simple jobs. All read one million tokens.',
        'Fable सबसे सक्षम है, Opus सामान्य default है, Sonnet रोज़ के काम के लिए तेज़ है, Haiku सरल कामों के लिए सबसे सस्ता है।',
        'Fable ಅತ್ಯಂತ ಸಮರ್ಥ, Opus ಸಾಮಾನ್ಯ default, Sonnet ದಿನನಿತ್ಯದ ಕೆಲಸಕ್ಕೆ ವೇಗ, Haiku ಸರಳ ಕೆಲಸಕ್ಕೆ ಅಗ್ಗ.',
        'Fable ସବୁଠୁ ସକ୍ଷମ, Opus ସାଧାରଣ default, Sonnet ଦୈନନ୍ଦିନ କାମ ପାଇଁ ଦ୍ରୁତ, Haiku ସରଳ କାମ ପାଇଁ ଶସ୍ତା।',
        'Fable الأقوى وOpus الخيار المعتاد وSonnet سريع للعمل اليومي وHaiku الأرخص للمهام البسيطة. كلها تقرأ مليون رمز.',
        'Fable ist am stärksten, Opus der übliche Standard, Sonnet schnell für den Alltag und Haiku am günstigsten für einfache Aufgaben.'),
    say('tokens', 'Tokens', 'Claude reads text in small pieces called tokens. One English word is about 1.8 tokens. Output tokens cost five times more than input tokens.',
        'Claude text को tokens नाम के छोटे टुकड़ों में पढ़ता है। एक English शब्द लगभग 1.8 tokens होता है। Output tokens पांच गुना महंगे हैं।',
        'Claude text ಅನ್ನು tokens ಎಂಬ ಸಣ್ಣ ತುಂಡುಗಳಲ್ಲಿ ಓದುತ್ತದೆ. ಒಂದು English ಪದ ಸುಮಾರು 1.8 tokens. Output tokens ಐದು ಪಟ್ಟು ದುಬಾರಿ.',
        'Claude text କୁ tokens ନାମକ ଛୋଟ ଖଣ୍ଡରେ ପଢେ। ଗୋଟିଏ English ଶବ୍ଦ ପ୍ରାୟ 1.8 tokens. Output tokens ପାଞ୍ଚ ଗୁଣ ମହଙ୍ଗା।',
        'يقرأ Claude النص في قطع صغيرة تسمى الرموز. الكلمة الإنجليزية نحو 1.8 رمز. رموز الإخراج أغلى بخمس مرات.',
        'Claude liest Text in kleinen Stücken, den Tokens. Ein englisches Wort sind etwa 1,8 Tokens. Ausgabe-Tokens kosten fünfmal so viel.'),
    say('turns', 'Conversations', 'Every time you send a message, the whole chat is sent again. Start a new chat for a new task, and keep lasting facts in instructions.',
        'हर बार message भेजने पर पूरी chat फिर से भेजी जाती है। नए काम के लिए नई chat शुरू करें।',
        'ಪ್ರತಿ message ಕಳುಹಿಸಿದಾಗ ಸಂಪೂರ್ಣ chat ಮತ್ತೆ ಕಳುಹಿಸಲಾಗುತ್ತದೆ. ಹೊಸ ಕೆಲಸಕ್ಕೆ ಹೊಸ chat ಆರಂಭಿಸಿ.',
        'ପ୍ରତି ଥର message ପଠାଇଲେ ସମ୍ପୂର୍ଣ୍ଣ chat ପୁଣି ପଠାଯାଏ। ନୂଆ କାମ ପାଇଁ ନୂଆ chat ଆରମ୍ଭ କରନ୍ତୁ।',
        'كل مرة ترسل رسالة تُرسل المحادثة كاملة من جديد. ابدأ محادثة جديدة لكل مهمة جديدة.',
        'Bei jeder Nachricht wird der ganze Chat erneut gesendet. Beginne für eine neue Aufgabe einen neuen Chat.'),
    say('first', 'First prompt', 'A good prompt says who you are, what you have, what you want and the shape of the answer. Numbered steps and tags help a lot.',
        'अच्छा prompt बताता है आप कौन हैं, क्या है, क्या चाहिए और जवाब का रूप क्या हो।',
        'ಒಳ್ಳೆಯ prompt ನೀವು ಯಾರು, ಏನಿದೆ, ಏನು ಬೇಕು ಮತ್ತು ಉತ್ತರದ ರೂಪ ಹೇಳುತ್ತದೆ.',
        'ଭଲ prompt କହେ ଆପଣ କିଏ, କଣ ଅଛି, କଣ ଦରକାର ଓ ଉତ୍ତରର ରୂପ।',
        'الموجّه الجيد يذكر من أنت وما لديك وما تريد وشكل الإجابة.',
        'Ein guter Prompt sagt, wer du bist, was du hast, was du willst und wie die Antwort aussehen soll.'),
    say('projects', 'Projects', 'A claude.ai Project has instructions for how Claude behaves and knowledge files it can look things up in.',
        'claude.ai Project में instructions होते हैं कि Claude कैसे काम करे, और knowledge files जिनमें वह जानकारी देखता है।',
        'claude.ai Project ನಲ್ಲಿ Claude ಹೇಗೆ ವರ್ತಿಸಬೇಕು ಎಂಬ instructions ಮತ್ತು knowledge files ಇರುತ್ತವೆ.',
        'claude.ai Project ରେ Claude କିପରି କାମ କରିବ ତାହାର instructions ଓ knowledge files ଥାଏ।',
        'مشروع claude.ai فيه تعليمات لسلوك Claude وملفات معرفة يبحث فيها.',
        'Ein Projekt in claude.ai hat Anweisungen für Claudes Verhalten und Wissensdateien zum Nachschlagen.'),
    say('skills-intro', 'Skills', 'A skill is a folder with a SKILL.md file. Claude reads only its description until a task needs it. Upload it as a ZIP in claude.ai.',
        'Skill एक folder है जिसमें SKILL.md file होती है। ज़रूरत तक Claude सिर्फ उसका description पढ़ता है।',
        'Skill ಎಂದರೆ SKILL.md file ಇರುವ folder. ಅಗತ್ಯವಾಗುವವರೆಗೆ Claude ಅದರ description ಮಾತ್ರ ಓದುತ್ತದೆ.',
        'Skill ହେଉଛି SKILL.md file ଥିବା folder. ଦରକାର ନହେବା ଯାଏ Claude କେବଳ description ପଢେ।',
        'المهارة مجلد فيه ملف SKILL.md. يقرأ Claude وصفها فقط حتى تحتاجها مهمة.',
        'Ein Skill ist ein Ordner mit einer SKILL.md. Claude liest nur die Beschreibung, bis eine Aufgabe ihn braucht.'),
    say('map', 'The map', 'Prompts are for now, CLAUDE.md for every session, rules for some files, skills for repeat tasks, hooks to enforce, agents to delegate and MCP to reach outside tools.',
        'Prompt अभी के लिए, CLAUDE.md हर session के लिए, rules कुछ files के लिए, skills दोहराए कामों के लिए, hooks लागू करने, agents सौंपने और MCP बाहरी tools के लिए।',
        'Prompt ಈಗಿನದಕ್ಕೆ, CLAUDE.md ಪ್ರತಿ session ಗೆ, rules ಕೆಲವು files ಗೆ, skills ಪುನರಾವರ್ತಿತ ಕೆಲಸಕ್ಕೆ, hooks, agents ಮತ್ತು MCP.',
        'Prompt ଏବେ ପାଇଁ, CLAUDE.md ପ୍ରତି session ପାଇଁ, rules କିଛି files ପାଇଁ, skills ପୁନରାବୃତ୍ତ କାମ ପାଇଁ, hooks, agents ଓ MCP.',
        'الموجّه للآن وCLAUDE.md لكل جلسة والقواعد لبعض الملفات والمهارات للمهام المتكررة والخطافات للفرض والوكلاء للتفويض وMCP للأدوات الخارجية.',
        'Prompts für jetzt, CLAUDE.md für jede Sitzung, Regeln für bestimmte Dateien, Skills für Wiederholtes, Hooks zum Erzwingen, Agenten zum Delegieren und MCP für externe Tools.'),
    say('habits', 'Safe habits', 'Check important facts, never paste passwords or keys, read before you approve, and send messages yourself.',
        'ज़रूरी तथ्य जांचें, password या keys कभी paste न करें, approve से पहले पढ़ें।',
        'ಮುಖ್ಯ ಸತ್ಯಗಳನ್ನು ಪರಿಶೀಲಿಸಿ, password ಅಥವಾ keys paste ಮಾಡಬೇಡಿ, approve ಮಾಡುವ ಮೊದಲು ಓದಿ.',
        'ଜରୁରୀ ତଥ୍ୟ ଯାଞ୍ଚ କରନ୍ତୁ, password ବା keys paste କରନ୍ତୁ ନାହିଁ, approve ପୂର୍ବରୁ ପଢନ୍ତୁ।',
        'تحقق من الحقائق المهمة ولا تلصق كلمات المرور أو المفاتيح واقرأ قبل الموافقة.',
        'Prüfe wichtige Fakten, füge nie Passwörter oder Schlüssel ein und lies, bevor du zustimmst.'),
    say('practice', 'Practice', 'Practise counting tokens, working out costs and choosing the right model for a job.',
        'Tokens गिनने, लागत निकालने और सही model चुनने का अभ्यास करें।',
        'Tokens ಎಣಿಸುವ, ವೆಚ್ಚ ಲೆಕ್ಕಿಸುವ ಮತ್ತು ಸರಿಯಾದ model ಆಯ್ಕೆಯ ಅಭ್ಯಾಸ ಮಾಡಿ.',
        'Tokens ଗଣିବା, ଖର୍ଚ୍ଚ ହିସାବ ଓ ଠିକ୍ model ବାଛିବାର ଅଭ୍ୟାସ କରନ୍ତୁ।',
        'تدرّب على عد الرموز وحساب التكلفة واختيار النموذج المناسب.',
        'Übe Tokens zählen, Kosten berechnen und das passende Modell wählen.'),
]

QUIZ = [
    quiz('e', 'You want Claude to edit files in a folder on your laptop. Which product fits?', ['Claude Code', 'claude.ai chat only', 'The Claude API with no code', 'A Project'], 0, 'It works inside a folder.', 'Claude Code reads, edits and runs things in your project folder.'),
    quiz('e', 'What is a token?', ['A small piece of text Claude reads', 'A password', 'A whole page', 'A paid credit'], 0, 'Smaller than a word, often.', 'Size and price are both counted in tokens.'),
    quiz('e', 'Where do you put rules for every chat in a claude.ai Project?', ['Project instructions', 'Project knowledge', 'The first chat only', 'The chat title'], 0, 'Behaviour versus facts.', 'Instructions shape every chat. Knowledge is for files to look things up in.'),
    quiz('m', 'Why does a very long chat cost more per message?', ['The whole chat is sent again every turn', 'Claude charges by the minute', 'Old messages are deleted', 'Images get bigger'], 0, 'No hidden memory.', 'Each new message makes Claude re-read everything before it.'),
    quiz('m', 'Which model would you choose to sort 10,000 short emails cheaply?', ['claude-haiku-5-5', 'claude-fable-5-2', 'claude-opus-5-6', 'It does not matter'], 0, 'High volume, simple job.', 'Haiku is the fastest and cheapest model and is good at simple sorting.'),
    quiz('m', 'What does Claude read from a skill before it is needed?', ['Only its name and description', 'Every file in the folder', 'Nothing at all', 'Only the scripts'], 0, 'Kept small on purpose.', 'This is called progressive disclosure. The full SKILL.md is read when a task matches.'),
    quiz('h', 'Output tokens on Opus 5.6 cost how many times the input price?', ['5 times', '2 times', 'The same', '10 times'], 0, '$4 in and $20 out.', '<span class="eq">20 ÷ 4 = 5</span>'),
    quiz('h', 'Which is the safest place for an API key?', ['An environment variable', 'CLAUDE.md', 'Project instructions', 'The first message of a chat'], 0, 'Not in text Claude reads.', 'Keys in files or chats can leak. Environment variables keep them out of shared text.'),
    quiz('x', 'A Project has 300 long PDFs on a paid plan. What does Claude do?', ['Searches the knowledge and pulls in the relevant parts', 'Refuses to answer', 'Reads only the first file', 'Deletes old files'], 0, 'Large knowledge.', 'When knowledge is large, paid plans search it instead of loading all of it.'),
    quiz('x', 'Your team wants the same invoice checking steps in claude.ai and Claude Code. What should you build?', ['One skill folder with SKILL.md', 'Two separate prompts', 'A Project per person', 'A long CLAUDE.md only'], 0, 'One format, many places.', 'The SKILL.md format works across claude.ai, Claude Code and the API.'),
]

CALC = [
    calc('e', 'About how many tokens is a 100 word email? Use 1.8 tokens per word.', '180', 'Multiply.', ['<span class="eq">100 × 1.8 = 180</span>']),
    calc('e', 'Opus 5.6 costs $4 per million input tokens. What do 500,000 input tokens cost in dollars?', '2', 'Half a million.', ['<span class="eq">0.5 × 4 = 2</span>']),
    calc('m', 'A job sends 80,000 input and 24,000 output tokens to Sonnet 5.6 ($2 in, $10 out per million). Cost in dollars?', '0.4', 'Work out each part.', ['<span class="eq">80,000 × 2 ÷ 1,000,000 = 0.16</span>', '<span class="eq">24,000 × 10 ÷ 1,000,000 = 0.24</span>', '<span class="eq">0.16 + 0.24 = 0.40</span>'], alt=['0.40', '$0.40', '$0.4']),
    calc('m', 'A chat has 3 turns. Turn 1 sends 100 words, turn 2 sends 250, turn 3 sends 420. How many words did Claude read in total?', '770', 'Add them.', ['<span class="eq">100 + 250 + 420 = 770</span>']),
    calc('h', 'How many 90,000 word novels fit in 1,000,000 tokens at 1.8 tokens per word? Whole novels only.', '6', 'Tokens per novel first.', ['<span class="eq">90,000 × 1.8 = 162,000</span>', '<span class="eq">1,000,000 ÷ 162,000 ≈ 6.17</span>', 'So 6 whole novels.']),
    calc('x', 'Sorting 2,000 emails a day on Haiku 5.5 uses 400 input and 20 output tokens each, at $0.10 and $0.50 per million. Cost per day in dollars?', '0.1', 'Total tokens first.', ['<span class="eq">2,000 × 400 = 800,000 input</span>', '<span class="eq">2,000 × 20 = 40,000 output</span>', '<span class="eq">0.8 × 0.10 + 0.04 × 0.50 = 0.08 + 0.02 = 0.10</span>'], alt=['0.10', '$0.10', '$0.1']),
]

EX = []

T = {
    'slug': 'claude-meet', 'title': 'Meet Claude: Models, Tokens, Projects and Skills', 'short': 'Meet Claude', 'emoji': '👋', 'module': MODULE, 'minutes': 14,
    'lead': 'What Claude is, where you can use it, the four current models and what they cost, tokens and the context window, how a chat really works, and how claude.ai Projects and Skills save you from repeating yourself.',
    'plain': 'Claude is a helper you talk to in normal words. It is clever but new to your work, so you tell it about your work once, in the right place, and it reads that place every time.',
    'desc': 'Claude models, tokens, context window, pricing, claude.ai Projects, project instructions, project knowledge and uploading Skills.',
    'summary': 'The Claude products (claude.ai, Claude Code, the API), the four models with their API names and prices, tokens and the 1M token context window, why every turn re-sends the chat, a first practical prompt, claude.ai Projects with instructions and knowledge, Skills uploaded as a ZIP, and a map of every file this subject teaches.',
    'keywords': ['Claude', 'models', 'Opus', 'Sonnet', 'Haiku', 'Fable', 'tokens', 'context window', 'pricing', 'Projects', 'project instructions', 'Skills', 'claude.ai'],
    'parts': PARTS, 'codes': CODES, 'lanes': LANES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
