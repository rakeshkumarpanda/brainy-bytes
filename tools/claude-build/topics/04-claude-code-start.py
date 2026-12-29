# Chapter 4: Claude Code first steps. Install, first session, the agent loop, permission modes, plan mode, checkpoints, sessions, the .claude folder.
from ckit import part, test, cli, prompt, say, quiz, calc, panel

MODULE = ('🛠️', 'Claude Code and its files', 'claude-code-files', 'Claude Code step by step, and exactly what goes in CLAUDE.md, rules, skills, settings, hooks, agents and MCP files.')


CODES = {
    'install': cli('''
# macOS, Linux or WSL
curl -fsSL https://claude.ai/install.sh | bash

# Windows PowerShell
irm https://claude.ai/install.ps1 | iex

# or with a package manager
brew install --cask claude-code          # macOS
winget install Anthropic.ClaudeCode      # Windows

# check it worked
claude --version
''', 'Install Claude Code', result='The installer puts the claude command on your PATH. claude --version prints the installed version number.'),
    'first': cli('''
cd ~/projects/my-shop        # go to your project folder
claude                       # start a session here. The first time, it asks you to log in.
''', 'Start your first session', result='Claude Code opens in the terminal, shows the folder it is working in, and waits for your request. It asks before editing files or running commands.'),
    'first-asks': prompt('''
what does this project do? give me a 5 line summary
where is the code that calculates the delivery charge?
add a free delivery rule for orders above Rs 499, then run the tests
what files have I changed?
commit my changes with a descriptive message
''', 'First requests to try, one at a time', result='Claude reads files to answer the first two, edits the delivery code for the third and runs the tests, then uses git for the last two.'),
    'verify': test({
        'shop/delivery.py': '''
def delivery_charge(order_total):
    if order_total >= 499:      # free delivery rule
        return 0
    return 40
''',
        'tests/test_delivery.py': '''
import unittest
from shop.delivery import delivery_charge


class DeliveryTest(unittest.TestCase):
    def test_small_orders_pay_40(self):
        self.assertEqual(delivery_charge(200), 40)

    def test_499_and_above_ship_free(self):
        self.assertEqual(delivery_charge(499), 0)
        self.assertEqual(delivery_charge(1200), 0)
''',
        'shop/__init__.py': '',
        'tests/__init__.py': '',
    }, '$PY -m unittest -v 2>&1 | sed -E "s/ in [0-9.]+s/ in 0.00s/"', 'Give Claude a way to check its own work', shown_cmd='python -m unittest -v',
        show=['shop/delivery.py', 'tests/test_delivery.py']),
    'plan': cli('''
claude --permission-mode plan        # start a session in plan mode
# or press Shift+Tab inside a session until the status bar shows "plan mode on"
''', 'Plan mode', result='Claude reads files, runs commands to explore, then writes a plan. Edits with its file tools wait until you approve. Ctrl+G opens the plan in your editor.'),
    'epcc': prompt('''
1. (plan mode) read src/checkout and explain how coupons are applied today
2. (plan mode) I want coupons to expire. What files change? Write a plan.
3. (normal mode) implement the plan. Add tests for an expired coupon and run them.
4. commit with a message that explains why, and open a pull request
''', 'Explore, plan, code, commit', result='Each step builds on the last. Mistakes are caught in the plan, where they are cheap to fix, instead of in the code.'),
    'sessions': cli('''
claude --continue        # carry on with the most recent conversation in this folder
claude --resume          # pick an older conversation from a list (or /resume inside a session)
claude -p "summarise the last 5 commits"     # one question, print the answer, exit
''', 'Come back to earlier work', result='--continue reopens the latest session, --resume shows a picker. -p runs once without the interactive screen, which is how scripts use Claude Code (chapter 11).'),
}

PARTS = [
    part('what', '💻', 'What Claude Code is', '''
<h3>Advice on the phone and a pair of hands</h3>
<p>Your tap is dripping. You ring up a friend who knows about such things. &ldquo;Turn off the water, unscrew the cap, look at the washer.&rdquo; You run back and forth, describe what you see, hold the phone between your ear and your shoulder. After an hour it no longer drips.</p>
<p>The next time the friend comes round. You say &ldquo;the tap is dripping&rdquo;, and they open the bag, look, change the washer, turn the water back on and watch for a while whether another drop comes. In between they ask: &ldquo;I&rsquo;d have to turn off the water for the whole flat, is that all right?&rdquo;</p>
<p>The friend knows the same things in both cases. The difference is the hands.</p>
<p>The Claude in the chat is the friend on the phone. <b>Claude Code</b> is the friend who comes round. It works in a folder on your computer. It can open files, change them, run programs and look at what comes out.</p>
<p class="key">Claude Code is Claude working as an agent inside a folder on your computer: it reads, edits, runs commands and checks the result, and you set how much it may do alone.</p>
<p>An <b>agent</b> is a program that gets a goal and works out the steps by itself. You do not say &ldquo;open file A, go to line 12&rdquo;. You say &ldquo;delivery should be free from 499 rupees&rdquo;, and it finds out where that has to be entered.</p>
<p>It lives in several places: in the <b>terminal</b>, that is the window in which one types commands, in the editors VS Code and JetBrains, in the desktop app, and on the web at claude.ai/code. All of them read the same files. What you set up in one place therefore also applies in the others.</p>
<div class="tip">It is not only for programmers. People use it to tidy folders of documents, turn CSV files into reports, rename hundreds of photos and write scripts they could not write themselves.</div>
''', easy=True, kw=['Claude Code', 'agent', 'terminal', 'VS Code', 'JetBrains', 'desktop app']),
    part('install', '📥', 'Install and start, step by step', '''
<h3>The first evening with a new tool</h3>
<p>If you buy a drill, you do not begin with the living-room wall. You read which button does what, put in a bit, and drill into an old board in the cellar. Ten minutes later you know how it feels in your hand.</p>
<p>We do the same here. Take a folder in which nothing can go wrong, a copy of something, or a small practice project.</p>
<p class="key">Install with one command, check with <code>claude --version</code>, go to a project folder with <code>cd</code>, type <code>claude</code> and log in.</p>
<ol class="steps"><li>Open a terminal. On Windows use PowerShell.</li>
<li>Run the install command for your system.</li>
<li>Close and reopen the terminal, then check with <code>claude --version</code>.</li>
<li>Go to a project folder with <code>cd</code> and type <code>claude</code>.</li>
<li>Log in when asked. A Claude Pro, Max, Ultra, Team or Enterprise plan works, or a Claude Console account.</li></ol>
[[install]]
<p>Let us read the first command in peace. <code>curl</code> fetches a file from the internet. The vertical line <code>|</code> passes it on, and <code>bash</code> runs it. That means: a program from the internet is run on your computer straight away. With a command like this always look at the address first. Here it is <code>claude.ai</code>, the maker&rsquo;s own site. From a forum post you should not run a line of this kind just because it looks similar.</p>
<p>The installer shows nothing while it is loading. That is normal. If the computer says afterwards that it does not know <code>claude</code>, close the window and open a new one, because the list of the places where programs are searched for is only read when the window opens.</p>
<p>One difference that will matter later: whoever has used the command from claude.ai gets updates automatically. Whoever has used <code>brew</code> or <code>winget</code> has to ask for them.</p>
[[first]]
<p><code>cd</code> means &ldquo;change directory&rdquo;, so go into this folder. That is more important than it looks. The folder in which you start is the flat into which you let the friend. They look round there and not at the neighbours&rsquo;.</p>
[[first-asks]]
<p>The order of these five requests has been chosen on purpose. The first two only <b>look</b>. With them you can see whether Claude has understood your project before it touches anything. If the summary in the first answer is wrong, that is a cheap discovery. The third changes something. The fourth and fifth let you check and keep.</p>
''', easy=True, kw=['install', 'curl install.sh', 'winget', 'brew', 'claude --version', 'login']),
    part('loop', '🔄', 'How it works: the agent loop', '''
<h3>How somebody looks for their glasses</h3>
<p>Somebody is looking for their glasses. They do not make a plan with 20 steps. They think: where was I last? In the kitchen. They look there. Not there, but the newspaper is on the table, so they read in the living room. They look there. There they are. They put them on and see: yes, those are the right ones.</p>
<p>Look, do something, check, decide again. Each step depends on what the last one has shown. Claude Code works just like that.</p>
<p class="key">Claude gathers context, takes an action, checks the result and decides the next step, again and again until the job is done.</p>
<p>Let us take the third request from before. &ldquo;Add free delivery above 499 rupees, then run the tests.&rdquo; First Claude searches the folder for the word &ldquo;delivery&rdquo;. That is the tool <b>Grep</b>. It finds a file and opens it with <b>Read</b>. Then it adds two lines with <b>Edit</b>. And finally it starts the tests with <b>Bash</b>, the tool for commands. Four tools, and nobody has told it the name of the file.</p>
<div class="viz" data-viz="flow" data-k="loop"></div>
<p>Step through it. The arrow that matters is the one that goes back from &ldquo;check the result&rdquo; to the beginning. If the test fails, Claude is not finished. It reads the error message, and that is new context, and the next round begins.</p>
<p>But this arrow only exists if there is something that can be checked. That is the friend who waits to see whether another drop falls. Without a test Claude looks at its own work and thinks: that looks good. So does everybody who has just written something.</p>
[[verify]]
<p>Take a close look at the box. The first file contains the rule: from 499 on delivery costs 0, otherwise 40. The second one contains two <b>tests</b>, that is small programs that call the first and compare the result. The most important line is the one with <code>499</code>. Exactly at the border things go wrong most often. Somebody writes &ldquo;greater than&rdquo; instead of &ldquo;greater than or equal to&rdquo;, and with 200 and 1200 you would never notice.</p>
<p>The output says that both tests ran and that everything is <code>OK</code>. That is worth more than any sentence with &ldquo;I have fixed it&rdquo;, no matter whether it comes from a machine or a person.</p>
<p>And if you do not have any tests? Then give it something else to compare with. &ldquo;This is what the table should look like.&rdquo; &ldquo;Here is a screenshot of how it should look.&rdquo; &ldquo;The total must be 41,250.&rdquo;</p>
''', easy=True, kw=['agent loop', 'tools', 'Read', 'Edit', 'Bash', 'Grep', 'verify', 'tests']),
    part('perms', '🚦', 'Permission modes: how much Claude may do alone', '''
<h3>The key for the neighbour</h3>
<p>You are going on holiday, and the neighbour is looking after your flat. What may they do? Water the flowers, certainly, without calling you. Let in the plumber, probably, but then please ring me briefly. Paint the living room, no.</p>
<p>And if it is somebody you have known for twenty years, you just say: &ldquo;Do whatever is needed.&rdquo; You decide it according to how well you know the person and how much can get broken.</p>
<p class="key">The permission mode sets what Claude may do without asking. Press Shift+Tab to change it at any time during a session.</p>
<div class="tw"><table class="jt"><tr><th>Mode</th><th>What it means</th><th>Good for</th></tr>
<tr><td><code>default</code> (shown as Manual)</td><td>reads files in your folder freely and asks before edits and commands</td><td>learning, unfamiliar projects</td></tr>
<tr><td><code>acceptEdits</code></td><td>edits files and runs simple file commands without asking</td><td>trusted work where you review the diff later</td></tr>
<tr><td><code>plan</code></td><td>reads and explores, then proposes a plan before it edits</td><td>thinking a change through first</td></tr>
<tr><td><code>auto</code></td><td>no routine prompts, a safety check reviews risky actions</td><td>long tasks you supervise loosely</td></tr>
<tr><td><code>dontAsk</code></td><td>refuses anything that would need a prompt</td><td>locked down scripts</td></tr>
<tr><td><code>bypassPermissions</code></td><td>skips prompts</td><td>only inside a throwaway container</td></tr>
</table></div>
<p>Go through the table with the flat in mind. In <code>default</code> the neighbour may look at everything but rings before they touch anything. In <code>acceptEdits</code> they may move things around, and you look at everything afterwards. In <code>plan</code> they walk through the rooms with a notepad and tell you what they would do. In <code>auto</code> they get on with it, and a second person looks over their shoulder and stops them if something looks dangerous.</p>
<p>This second person is a model that checks each action before it runs. In recent versions new sessions in the terminal and in VS Code start in this mode. The makers say clearly that it reduces the number of questions but does <b>not guarantee</b> safety. For something you cannot afford to lose, choose <code>default</code> or <code>plan</code>.</p>
<p>If you press Shift+Tab in <code>auto</code>, you get to <code>default</code> first, then to <code>acceptEdits</code>, then to <code>plan</code>. The mode at the bottom of the screen tells you where you are. The two last ones in the table do not appear there by themselves. <code>dontAsk</code> is meant for scripts at which nobody is sitting. <code>bypassPermissions</code> skips the questions, and it belongs only in a container that you can throw away afterwards.</p>
<div class="warn">When Claude asks, read the command. "Yes, and don't ask again" saves a rule to <code>.claude/settings.local.json</code>, so think before choosing it for commands like <code>git push</code>.</div>
<p>The warning is about habit. The first question you read carefully. The twentieth you click away. That is why it is better to allow a few harmless things permanently, such as running the tests, and to keep the questions for what really matters. Then a question is something special again.</p>
''', easy=True, files=['.claude/settings.json', '.claude/settings.local.json'], kw=['permission modes', 'Shift+Tab', 'acceptEdits', 'plan mode', 'auto mode', 'bypassPermissions', 'defaultMode']),
    part('plan', '🗺️', 'Explore, plan, code, commit', '''
<h3>Measure twice, cut once</h3>
<p>A tailor lays the fabric on the table, draws with chalk, steps back, wipes out a line, draws it again. Only then do they take the scissors. A line of chalk costs nothing. A cut costs a metre of cloth.</p>
<p>A plan is the chalk. If Claude has misunderstood you, you see it in five lines of text. Without a plan you see it in 400 changed lines, and by then you have to understand them before you can throw them away.</p>
<p class="key">For anything bigger than a one line fix, explore first, then plan, then code, then commit. A mistake in a plan is the cheapest mistake there is.</p>
[[plan]]
<p>In plan mode Claude reads, looks round with commands and finally writes down what it intends to do. Then it waits. You can say yes. You can say no and explain what is missing. And with Ctrl+G you can open the plan in your editor and simply cross out a line. That is often faster than explaining it.</p>
[[epcc]]
<p>Read the four steps again, and pay attention to the first one. It asks nothing of Claude except to explain how it is <b>today</b>. Many people skip this and begin with step two. Then Claude plans on the basis of what it assumes. A person who is renovating looks first to see where the pipes run.</p>
<p>In the third step it says not only &ldquo;implement&rdquo; but also &ldquo;add tests for an expired coupon&rdquo;. This is the arrow back from the last lesson, ordered in advance. And in the fourth one the message should explain <b>why</b>. What was changed can be seen from the change. Why, nobody knows any more in half a year.</p>
<div class="scenario"><b>🏫 Real scenario: a school website</b>A volunteer wants a "notice board" page. In plan mode Claude finds that pages are built from Markdown files and proposes three changes. The volunteer edits the plan to drop a database they do not need, then approves. The result is smaller and fits the site.</div>
<p>For small things you need none of this. A typing error does not need a plan. If you can say in one sentence what the change will look like, let it just be made.</p>
''', kw=['plan mode', 'explore plan code commit', 'Ctrl+G', 'workflow']),
    part('control', '⏪', 'Stop, undo and come back later', '''
<h3>The undo key in life</h3>
<p>When you are cooking there is no way back. Whoever has put in too much salt has too much salt in it. When painting by computer there is one: Ctrl+Z. And whoever has this key paints differently. More boldly. They simply try out the red.</p>
<p>Claude Code has such a key.</p>
<p class="key">Esc stops Claude at once, and <code>/rewind</code> takes files and conversation back to an earlier message. Use git for everything that must be kept.</p>
<ul><li><b>Esc</b> stops Claude mid action. Your conversation stays, so you can redirect it.</li>
<li><b>Esc Esc</b> with an empty input line, or <code>/rewind</code>, opens the rewind menu. Claude snapshots files before each change, so you can restore the code, the conversation, or both.</li>
<li><code>/clear</code> starts fresh in the same window.</li></ul>
<p><b>Esc</b> is the most important of the three, and beginners hardly ever use it. When you see that it is going in the wrong direction, you do not have to wait politely. Press Esc and say what is wrong. The conversation stays as it is.</p>
<p>When you rewind you choose between the files, the conversation or both. An example. The change was bad, but in the conversation there is a lot of useful information about your project. Then take back only the files. Or the other way round: the files are good, but you have got lost in the conversation.</p>
[[sessions]]
<p><code>--continue</code> picks up the last conversation, as you open a book at the bookmark. <code>--resume</code> shows you the shelf. And <code>-p</code> is not a conversation at all, it is a question with one answer, and then the door closes again. This is how other programs use Claude Code.</p>
<div class="warn">Checkpoints cover edits Claude made with its file tools. They do not undo files that only a command changed, or things outside your folder, such as a database change or a message that was sent. Use git as well.</div>
<p>Here you have to understand exactly where the key stops working. The snapshot is made when Claude changes a file <b>with its own tool</b>. If it runs a command that deletes files or fills a database, the undo key knows nothing of it. An email that has been sent does not come back either. So before larger work make a commit in git. That is the second safety net, and this one belongs to you.</p>
''', easy=True, kw=['Esc', '/rewind', 'checkpoints', '--continue', '--resume', 'claude -p']),
    part('commands', '⌨️', 'The commands you will use most', '''
<h3>The five buttons on the radio</h3>
<p>A car radio has thirty functions, and everybody uses five. Which five, one finds out in the first week. The other twenty-five are there when you need them.</p>
<p class="key">Type <code>/</code> to see every command. Begin with <code>/init</code>, <code>/context</code>, <code>/clear</code>, <code>/rewind</code> and <code>/model</code>, and learn the others when a chapter needs them.</p>
<div class="tw"><table class="jt"><tr><th>Command</th><th>What it does</th><th>Chapter</th></tr>
<tr><td><code>/init</code></td><td>writes a starter <code>CLAUDE.md</code> for the project</td><td>5</td></tr>
<tr><td><code>/memory</code></td><td>opens <code>CLAUDE.md</code> files and auto memory</td><td>5</td></tr>
<tr><td><code>/skills</code></td><td>lists the skills Claude can use</td><td>7</td></tr>
<tr><td><code>/permissions</code>, <code>/hooks</code></td><td>view and edit rules and hooks</td><td>8</td></tr>
<tr><td><code>/agents</code></td><td>reminds you how to create and manage subagents</td><td>9</td></tr>
<tr><td><code>/mcp</code></td><td>manage MCP server connections</td><td>10</td></tr>
<tr><td><code>/plugin</code></td><td>browse and install plugins</td><td>11</td></tr>
<tr><td><code>/model</code>, <code>/context</code>, <code>/usage</code></td><td>switch model, see context use, see cost and limits</td><td>1, 3</td></tr>
<tr><td><code>/doctor</code></td><td>checks your installation and setup</td><td></td></tr>
</table></div>
<p>You do not have to learn this table by heart. It is a map for this subject. In the third column there is the chapter in which each of them appears.</p>
<p>Three of them are worth trying out this evening. <code>/context</code> shows what is lying on the desk at the moment. You know that from the last chapter. <code>/model</code> changes between the large, the medium and the small model. And <code>/doctor</code> looks at whether your installation is healthy. If something is behaving strangely, this is the first thing to try.</p>
<p>There are two more shortcuts that save an incredible amount of time. If you type <code>@</code> and the beginning of a file name, you can point Claude to a file, and it does not need to search. And with the arrow key up you get your earlier requests back, so that you can change a word and send it again.</p>
''', easy=True, kw=['slash commands', '/init', '/memory', '/skills', '/hooks', '/mcp', '/plugin', '/doctor', '@ mention']),
    part('folder', '📁', 'The .claude folder: where everything lives', '''
<h3>Where the things are in this house</h3>
<p>When you move into a shared house, somebody shows you round on the first evening. &ldquo;The rules hang on the fridge, they apply to everybody. In your own room you do as you like. And there&rsquo;s a cupboard in the hall for the things that belong to all of us.&rdquo;</p>
<p>Claude Code has two such places. One is the project folder, that is the kitchen that everybody shares. The other is your home folder, that is your room.</p>
<p class="key">Files in the project folder are shared with the team through git, and files in <code>~/.claude/</code> apply only to you, in every project.</p>
<pre class="tree"><b>my-shop/</b>                        <i>your project</i>
├── CLAUDE.md                   <i>project instructions, loaded every session (ch 5)</i>
├── CLAUDE.local.md             <i>your private notes for this project, add to .gitignore</i>
├── .mcp.json                   <i>MCP servers the team shares (ch 10)</i>
└── <b>.claude/</b>
    ├── settings.json           <i>permissions, hooks, env for the team (ch 8)</i>
    ├── settings.local.json     <i>your personal overrides, not committed</i>
    ├── rules/                  <i>topic rules, some only for certain paths (ch 6)</i>
    ├── skills/&lt;name&gt;/SKILL.md   <i>repeatable tasks (ch 7)</i>
    ├── agents/&lt;name&gt;.md        <i>subagents (ch 9)</i>
    ├── output-styles/          <i>custom response styles (ch 9)</i>
    └── hooks/                  <i>scripts your hooks run (ch 8)</i>

<b>~/.claude/</b>                       <i>your home folder, applies to every project</i>
├── CLAUDE.md                   <i>your personal preferences</i>
├── settings.json               <i>your personal settings</i>
├── rules/  skills/  agents/  output-styles/
└── projects/&lt;project&gt;/memory/MEMORY.md   <i>auto memory Claude writes</i>

<b>~/.claude.json</b>                   <i>app state and your personal MCP servers</i></pre>
<p>Read the tree from the top. <code>CLAUDE.md</code> is the sheet on the fridge. Everything with <code>local</code> in the name is a note that you have put in your own drawer in the shared kitchen: it applies to this project, but only to you, and it is not passed on. The sign <code>~</code> at the bottom stands for your home folder, on a Mac for example <code>/Users/asha</code>.</p>
<p>If you ever wonder where something belongs, ask yourself two questions. Should the others have it too? Then the project, without <code>local</code>. Should it apply in every project? Then the home folder.</p>
<p>You do not have to create any of this now. Most people start with a single file, the <code>CLAUDE.md</code>, and that is the subject of the next chapter.</p>
<div class="cl-name">You may hear about files like "rules.md", "agents.md" or "skills.md". Claude Code has no single file with those names. The real places are the folders <code>.claude/rules/</code>, <code>.claude/agents/</code> and <code>.claude/skills/&lt;name&gt;/SKILL.md</code>. One exception: Claude Code can read an <code>AGENTS.md</code> file, used by other coding tools, when the folder has no <code>CLAUDE.md</code>. Chapter 5 covers it.</div>
<h3>A second example: the recipe folder of the canteen in Ribe</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In the canteen of a small folk high school near Ribe in Denmark, Mette has been cooking for 60 people for eleven years. Her recipes are 214 text files, written over the years, each a bit differently. In one it says &ldquo;flour 2 kg&rdquo;, in the next &ldquo;2000 g flour&rdquo;, in a third &ldquo;enough flour&rdquo;. Now somebody else is to take over for half a year, and they need a shopping list per week.</p>
<p>Mette has never opened a terminal. Her son Jonas installs Claude Code for her and copies the folder. &ldquo;We only ever work in the copy,&rdquo; he says. &ldquo;Then nothing can happen.&rdquo;</p>
<p>She begins with a question. &ldquo;What is in this folder, and what is a mess?&rdquo; After a minute she gets a list: 214 recipes, 31 without a number of portions, 9 that exist twice under different names, and 12 in which a quantity is missing. She laughs, because she knows all twelve of them.</p>
<p>She would like to say straight away: make a shopping list from it. Jonas shakes his head and presses Shift+Tab until it says plan mode at the bottom. The plan has six steps. In the third it says that missing quantities will be <b>estimated</b>. &ldquo;No,&rdquo; says Mette. &ldquo;Not that. If somebody estimates the salt, sixty people can&rsquo;t eat it.&rdquo; She crosses out the line and writes: list them, and I will fill them in.</p>
<p>Then Claude works. Jonas has asked for one check: for the week of 3 November, which Mette worked out by hand last year, the list has to say 14 kg of potatoes. The first time it says 9. Claude notices this itself, searches, and finds that in four recipes the potatoes are called &ldquo;spuds&rdquo;. The second time it says 14.</p>
<p>On the third evening something goes wrong. She asks it to make the headings prettier, and suddenly there are little pictures everywhere. She calls Jonas. He says over the phone: &ldquo;Press Esc twice, choose the message before that, and take back the files.&rdquo; It takes ten seconds. She does it herself, and then she tries out three other headings, just because she can.</p>
<p>In the end she has 214 tidy recipes, a list for each week, and 12 sheets of paper on which she writes quantities by hand. For the salt with the fish soup she takes a day and a pot.</p>
<h3>A wrong belief: I have to be able to program for this</h3>
<p>You have to be able to say what you want and recognise whether it is right. Mette could do both, because she knows kitchens. What helps is a check that you understand yourself: a total that you know, an example that you have worked out by hand. Anyone who cannot check the result should not simply trust it, and that applies to programmers in just the same way.</p>
<h3>What you should take with you</h3>
<p>Claude Code is the friend with a pair of hands. It looks, does something, checks, and starts again. Give it something with which it can check. Decide with Shift+Tab how much it may do alone, and use plan mode for everything that is bigger than one line. Esc stops, <code>/rewind</code> goes back, git keeps. And what lies in the project belongs to everybody, what lies in your home folder belongs to you.</p>
<p>Something for today: copy a folder with files that you know well, start Claude Code in it, and ask only one question: &ldquo;What is in here, and what is a mess?&rdquo; You will see at once whether the answer is right.</p>
''', easy=True, files=['CLAUDE.md', 'CLAUDE.local.md', '.mcp.json', '.claude/', '~/.claude/', '~/.claude.json'], kw=['.claude folder', 'project settings', 'home folder', 'file map', 'rules.md', 'agents.md']),
]

DG = {
    'loop': {'t': 'One request, many small steps', 'w': 900, 'h': 260,
             'n': [['req', 20, 100, 140, 56, 'your request', {'c': 5, 'sh': 'doc'}],
                   ['g', 230, 20, 180, 56, 'gather context', {'c': 2, 'sub': 'Grep, Glob, Read', 'i': 'Search and read only the files that matter.'}],
                   ['a', 470, 100, 180, 56, 'take action', {'c': 0, 'sub': 'Edit, Write, Bash', 'i': 'Change files or run commands, asking first when the mode requires it.'}],
                   ['v', 230, 180, 180, 56, 'check the result', {'c': 4, 'sub': 'tests, output', 'i': 'Run tests or compare output, then decide the next step.'}],
                   ['done', 720, 100, 160, 56, 'answer', {'c': 1, 'sh': 'pill'}]],
             'e': [['req', 'g'], ['g', 'a'], ['a', 'v'], ['v', 'g', {'t': 'not done yet'}], ['a', 'done', {'t': 'done'}]],
             'st': [[['req', 'g', 'req>g'], 'Claude starts by finding the relevant code or files.'],
                    [['a', 'g>a'], 'It makes a change or runs a command.'],
                    [['v', 'a>v', 'v>g'], 'It checks the result and loops if something is still wrong.'],
                    [['done', 'a>done'], 'When the check passes, it reports back.']]},
}

INFO = {'title': 'Claude Code in four panels', 'panels': [
    panel([['e', '📥'], ['t', 'curl ... | bash', {'b': 1}]], 'Install', 'One command, then claude.', 'Works in the terminal, IDEs, desktop and web.'),
    panel([['e', '🔄'], ['t', 'gather, act, check', {'b': 1}]], 'The loop', 'Small steps until done.', 'Tests let it check itself.'),
    panel([['e', '🚦'], ['t', 'Shift+Tab', {'b': 1}]], 'Permission modes', 'You decide how much it does alone.', 'Plan mode first for big changes.'),
    panel([['e', '⏪'], ['t', 'Esc Esc', {'b': 1}]], 'Undo', 'Rewind code and chat.', 'Use git for everything else.')],
    'remember': 'Explore, plan, code, commit. And always give Claude a way to check its work.'}

REAL = [
    ['🧾', 'An accountant', 'Points Claude Code at a folder of 300 bank CSV files and asks for one monthly summary sheet. Claude writes and runs a small script, then shows the totals.'],
    ['📸', 'A photographer', 'Asks Claude Code to rename 1,200 photos by date and place from their metadata. Plan mode shows the new names first.'],
    ['🧑‍💻', 'A junior developer', 'Uses plan mode to understand an unfamiliar codebase on day one, then fixes a first bug with tests.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter installs Claude Code and teaches the agent loop, permission modes, plan mode, undo, sessions and the dot claude folder.',
        'यह अध्याय Claude Code install करना, agent loop, permission modes, plan mode, undo और .claude folder सिखाता है।',
        'ಈ ಅಧ್ಯಾಯ Claude Code install, agent loop, permission modes, plan mode, undo ಮತ್ತು .claude folder ಕಲಿಸುತ್ತದೆ.',
        'ଏହି ଅଧ୍ୟାୟ Claude Code install, agent loop, permission modes, plan mode, undo ଓ .claude folder ଶିଖାଏ।',
        'يثبّت هذا الفصل Claude Code ويشرح حلقة الوكيل وأوضاع الأذونات ووضع التخطيط والتراجع ومجلد .claude.',
        'Dieses Kapitel installiert Claude Code und erklärt die Agentenschleife, Berechtigungsmodi, Planmodus, Rückgängig und den .claude-Ordner.'),
    say('what', 'What it is', 'Claude Code is Claude working as an agent in a folder. It reads, edits and runs things, and asks before risky steps.',
        'Claude Code एक folder में agent की तरह काम करता है। पढ़ता, बदलता और चलाता है, जोखिम से पहले पूछता है।',
        'Claude Code folder ನಲ್ಲಿ agent ಆಗಿ ಕೆಲಸ ಮಾಡುತ್ತದೆ. ಓದುತ್ತದೆ, ಬದಲಿಸುತ್ತದೆ, ಓಡಿಸುತ್ತದೆ.',
        'Claude Code folder ରେ agent ଭାବେ କାମ କରେ। ପଢେ, ବଦଳାଏ ଓ ଚଲାଏ।',
        'Claude Code هو Claude يعمل كوكيل داخل مجلد. يقرأ ويعدّل ويشغّل ويسأل قبل الخطوات الخطرة.',
        'Claude Code ist Claude als Agent in einem Ordner. Es liest, ändert und führt aus und fragt vor riskanten Schritten.'),
    say('install', 'Install', 'Run the install command for your system, check with claude dash dash version, then type claude inside a project folder and log in.',
        'अपने system का install command चलाएं, claude --version से जांचें, फिर folder में claude लिखें।',
        'ನಿಮ್ಮ system ನ install command ಓಡಿಸಿ, claude --version ಪರಿಶೀಲಿಸಿ, folder ನಲ್ಲಿ claude ಟೈಪ್ ಮಾಡಿ.',
        'ନିଜ system ର install command ଚଲାନ୍ତୁ, claude --version ଯାଞ୍ଚ କରନ୍ତୁ, folder ରେ claude ଟାଇପ୍ କରନ୍ତୁ।',
        'شغّل أمر التثبيت لنظامك وتحقق بـ claude --version ثم اكتب claude داخل مجلد المشروع.',
        'Führe den Installationsbefehl aus, prüfe mit claude --version und tippe claude im Projektordner.'),
    say('loop', 'The loop', 'Claude gathers context, acts, checks the result and repeats. Tests or expected output let it fix its own mistakes.',
        'Claude context इकट्ठा करता है, काम करता है, नतीजा जांचता है और दोहराता है।',
        'Claude context ಸಂಗ್ರಹಿಸಿ, ಕೆಲಸ ಮಾಡಿ, ಫಲಿತಾಂಶ ಪರಿಶೀಲಿಸಿ ಪುನರಾವರ್ತಿಸುತ್ತದೆ.',
        'Claude context ସଂଗ୍ରହ କରେ, କାମ କରେ, ଫଳ ଯାଞ୍ଚ କରେ ଓ ପୁନରାବୃତ୍ତି କରେ।',
        'يجمع Claude السياق ثم يعمل ثم يتحقق من النتيجة ويكرر.',
        'Claude sammelt Kontext, handelt, prüft das Ergebnis und wiederholt.'),
    say('perms', 'Permission modes', 'Shift Tab switches modes. Default asks first, accept edits edits freely, plan only explores, auto uses a safety check.',
        'Shift+Tab से mode बदलें। Default पहले पूछता है, plan सिर्फ देखता है।',
        'Shift+Tab ನಿಂದ mode ಬದಲಿಸಿ. Default ಮೊದಲು ಕೇಳುತ್ತದೆ, plan ಕೇವಲ ನೋಡುತ್ತದೆ.',
        'Shift+Tab ରେ mode ବଦଳାନ୍ତୁ। Default ପ୍ରଥମେ ପଚାରେ, plan କେବଳ ଦେଖେ।',
        'Shift+Tab يبدّل الأوضاع. الافتراضي يسأل أولًا ووضع التخطيط يستكشف فقط.',
        'Shift+Tab wechselt den Modus. Standard fragt zuerst, Plan erkundet nur.'),
    say('plan', 'Workflow', 'Explore and plan in plan mode, then code and commit. Mistakes are cheap to fix in the plan.',
        'Plan mode में explore और plan करें, फिर code और commit।',
        'Plan mode ನಲ್ಲಿ explore ಮತ್ತು plan, ನಂತರ code ಮತ್ತು commit.',
        'Plan mode ରେ explore ଓ plan, ତାପରେ code ଓ commit.',
        'استكشف وخطط في وضع التخطيط ثم اكتب الشيفرة وثبّتها.',
        'Im Planmodus erkunden und planen, dann programmieren und committen.'),
    say('control', 'Undo', 'Escape stops Claude. Escape twice or slash rewind restores code and conversation. Continue and resume bring back old sessions.',
        'Esc रोकता है। दो बार Esc या /rewind code और बातचीत वापस लाता है।',
        'Esc ನಿಲ್ಲಿಸುತ್ತದೆ. ಎರಡು ಬಾರಿ Esc ಅಥವಾ /rewind ಹಿಂದಿನ ಸ್ಥಿತಿಗೆ ತರುತ್ತದೆ.',
        'Esc ବନ୍ଦ କରେ। ଦୁଇ ଥର Esc ବା /rewind ପୂର୍ବ ଅବସ୍ଥା ଫେରାଏ।',
        'Esc يوقف Claude. ضغطتان أو /rewind تعيد الشيفرة والمحادثة.',
        'Esc stoppt Claude. Zweimal Esc oder /rewind stellt Code und Gespräch wieder her.'),
    say('commands', 'Commands', 'Type slash to see every command. Init, memory, skills, hooks, agents, mcp and plugin are the ones this subject uses.',
        '/ लिखकर सारे commands देखें। /init, /memory, /skills, /hooks, /mcp मुख्य हैं।',
        '/ ಟೈಪ್ ಮಾಡಿ ಎಲ್ಲಾ commands ನೋಡಿ. /init, /memory, /skills, /hooks, /mcp ಮುಖ್ಯ.',
        '/ ଟାଇପ୍ କରି ସବୁ commands ଦେଖନ୍ତୁ। /init, /memory, /skills, /hooks, /mcp ମୁଖ୍ୟ।',
        'اكتب / لرؤية كل الأوامر. أهمها /init و/memory و/skills و/hooks و/mcp.',
        'Tippe / für alle Befehle. Wichtig sind /init, /memory, /skills, /hooks und /mcp.'),
    say('folder', 'The folder', 'Project files live in CLAUDE.md and the dot claude folder. Personal ones live in the home dot claude folder. There is no single rules.md or skills.md file.',
        'Project files CLAUDE.md और .claude folder में, personal files home के .claude में। कोई अकेली rules.md file नहीं है।',
        'Project files CLAUDE.md ಮತ್ತು .claude ನಲ್ಲಿ, personal files home .claude ನಲ್ಲಿ. ಒಂಟಿ rules.md ಇಲ್ಲ.',
        'Project files CLAUDE.md ଓ .claude ରେ, personal files home .claude ରେ। ଏକା rules.md ନାହିଁ।',
        'ملفات المشروع في CLAUDE.md ومجلد .claude والملفات الشخصية في .claude بالمجلد الرئيسي. لا يوجد ملف rules.md واحد.',
        'Projektdateien liegen in CLAUDE.md und .claude, persönliche in ~/.claude. Eine einzelne rules.md gibt es nicht.'),
    say('practice', 'Practice', 'Practise choosing permission modes, reading the agent loop and finding where each file lives.',
        'Permission mode चुनने और हर file की जगह पहचानने का अभ्यास करें।',
        'Permission mode ಆಯ್ಕೆ ಮತ್ತು file ಸ್ಥಳ ಗುರುತಿಸುವ ಅಭ್ಯಾಸ.',
        'Permission mode ବାଛିବା ଓ file ସ୍ଥାନ ଚିହ୍ନିବାର ଅଭ୍ୟାସ।',
        'تدرّب على اختيار وضع الأذونات ومعرفة مكان كل ملف.',
        'Übe Berechtigungsmodi zu wählen und den Ort jeder Datei zu finden.'),
]

QUIZ = [
    quiz('e', 'Which command checks that Claude Code is installed?', ['claude --version', 'claude install', 'npm claude', 'claude.ai --check'], 0, 'Prints a number.', 'It prints the installed version.'),
    quiz('e', 'Which key cycles permission modes?', ['Shift+Tab', 'Ctrl+C', 'F5', 'Alt+P'], 0, 'Shift and another key.', 'Shift+Tab switches modes during a session.'),
    quiz('e', 'You want Claude to only look and suggest, not change files. Which mode?', ['plan', 'acceptEdits', 'bypassPermissions', 'auto'], 0, 'Think first.', 'Plan mode explores and writes a plan without editing your source.'),
    quiz('m', 'What is the most useful thing to give Claude for a coding task?', ['A way to check its work, like tests', 'A longer chat', 'A bigger screen', 'More emoji'], 0, 'Verification.', 'With a check, Claude can find and fix its own mistakes.'),
    quiz('m', 'How do you undo the last few edits Claude made?', ['Esc Esc or /rewind', '/clear', 'Close the terminal', '/init'], 0, 'Checkpoints.', 'The rewind menu restores code, conversation or both.'),
    quiz('m', 'Where does "Yes, and don\'t ask again" save its rule?', ['.claude/settings.local.json', 'CLAUDE.md', '.mcp.json', '~/.claude.json'], 0, 'Your personal project settings.', 'It is a local file that is not meant to be committed.'),
    quiz('h', 'Which file do teammates share to configure permissions and hooks?', ['.claude/settings.json', '.claude/settings.local.json', 'CLAUDE.local.md', '~/.claude/settings.json'], 0, 'Committed to git.', 'settings.json in the project .claude folder is shared.'),
    quiz('h', 'Does Claude Code use a file called rules.md?', ['No, it uses the .claude/rules/ folder', 'Yes, at the project root', 'Yes, in ~/.claude', 'Only on Windows'], 0, 'Folder, not file.', 'Rules are one topic per Markdown file inside .claude/rules/.'),
    quiz('x', 'What can checkpoints not undo?', ['A database change made by a command', 'An edit to a source file', 'A new file Claude wrote', 'The conversation'], 0, 'Outside the folder.', 'They restore files Claude changed with its file tools, not remote effects.'),
    quiz('x', 'Which order does Anthropic recommend for bigger changes?', ['Explore, plan, code, commit', 'Code, commit, plan', 'Commit, explore, code', 'Plan, commit, code'], 0, 'Understand first.', 'Exploring and planning first catches mistakes when they are cheap.'),
]

CALC = [
    calc('e', 'In the free delivery story Claude searches, reads, edits and then runs the tests. How many tool steps is that before the answer?', '4', 'Count the tools.', ['Grep, Read, Edit, Bash.']),
    calc('e', 'delivery_charge(499) returns what?', '0', 'Check the rule.', ['499 is at least 499, so delivery is free.']),
    calc('m', 'Three orders of Rs 200, 450 and 600. Total delivery charges in rupees?', '80', 'Below 499 pays 40.', ['200 and 450 pay 40 each.', '<span class="eq">40 + 40 + 0 = 80</span>']),
    calc('m', 'Renaming 1,200 photos takes you 20 seconds each by hand. How many hours is that?', '6.67', 'Seconds to hours.', ['<span class="eq">1,200 × 20 = 24,000 s</span>', '<span class="eq">24,000 ÷ 3,600 ≈ 6.67 h</span>'], alt=['6.7', '6.666', '6.67 h']),
    calc('h', 'How many permission modes are in the table?', '6', 'Count the rows.', ['default, acceptEdits, plan, auto, dontAsk, bypassPermissions.']),
    calc('x', 'A plan catches a mistake that would take 3 hours to fix in code and 10 minutes in the plan. How many minutes are saved?', '170', 'Hours to minutes.', ['<span class="eq">3 × 60 = 180</span>', '<span class="eq">180 − 10 = 170</span>']),
]

EX = []

T = {
    'slug': 'claude-code-start', 'title': 'Claude Code: First Steps', 'short': 'Claude Code first steps', 'emoji': '💻', 'module': MODULE, 'minutes': 15,
    'lead': 'Install Claude Code, run your first session, see how the agent loop works, choose permission modes, follow the explore, plan, code, commit workflow, undo safely, and learn where every Claude Code file lives.',
    'plain': 'Claude Code is Claude that can open, change and test files in a folder on your computer, and it asks you before doing anything risky.',
    'desc': 'Claude Code installation, first session, the agent loop, verification with tests, permission modes, plan mode, checkpoints and /rewind, sessions, slash commands and the .claude folder.',
    'summary': 'What Claude Code is, installing it on macOS, Linux and Windows, first requests, the gather, act and verify loop with a real test run, the six permission modes, plan mode and the explore, plan, code, commit workflow, Esc, /rewind and resuming sessions, the most used slash commands, and a full map of the .claude folder and home folder, including why there is no single rules.md file.',
    'keywords': ['Claude Code', 'install', 'permission modes', 'plan mode', 'Shift+Tab', 'agent loop', '/rewind', 'checkpoints', '--continue', '--resume', 'slash commands', '.claude folder', 'settings.local.json'],
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
