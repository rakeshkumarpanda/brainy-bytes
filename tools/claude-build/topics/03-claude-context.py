# Chapter 3: context engineering. What fills the window, context rot, the right altitude, just in time retrieval, compaction, notes and subagents.
from ckit import part, md, cli, prompt, say, quiz, calc, panel

MODULE = ('🌱', 'Foundations', 'claude-foundations', 'What Claude is, how to talk to it, and how to give it the right information at the right time.')

CODES = {
    'notes-file': md('''
# NOTES.md: invoice clean-up, started 2026-10-19

## Done
- Fixed date formats in invoices 001 to 140
- Removed 12 duplicate rows (list in duplicates.csv)

## Next
- Invoices 141 to 300
- Check the 3 invoices with a missing GST number (ids in todo.csv)

## Decisions
- Amounts stay in paise as whole numbers. Format only in the final report.
''', 'A progress file Claude keeps and a fresh session reads first'),
    'altitude': md('''
<!-- Too low: brittle if-else rules -->
If the customer says "refund" reply with template R1.
If the customer says "return" reply with template R2.
If the customer says "money back" reply with template R1.

<!-- Too high: vague, assumes shared context -->
Be helpful to customers.

<!-- Right altitude: clear goal, principles and the few rules that matter -->
## Goal
Resolve the customer's issue in one reply when possible.

## How to decide
- Money back requests of any wording follow the refund policy in policies/refunds.md.
- If the order is older than 30 days, explain the policy kindly and offer store credit.
- If you are not sure which policy applies, ask one clarifying question.
''', 'Three system prompts at different altitudes'),
    'cc-cmds': cli('''
/context                        # see what is using the window right now
/clear                          # start fresh when you switch to unrelated work
/compact keep the API changes and the failing test names
/btw what was the port number again?     # quick side question, not saved to history
''', 'Context commands in Claude Code', result='/context prints a breakdown by category, including which CLAUDE.md and memory files loaded. /compact replaces the history with a summary that keeps what you asked for.'),
    'sub-prompt': prompt('''
Use a subagent to read every file in src/payments/ and find where refunds are calculated.
Report back only: the file names, the function names, and one line on what each does.
''', 'Send a big investigation to a subagent', result='The subagent reads dozens of files in its own context. Your main conversation receives a short list, not thousands of lines of code.'),
}

PARTS = [
    part('what', '🧠', 'Context engineering in one sentence', '''
<h3>The desk before the exam</h3>
<p>Two students are writing the same open book exam. Everything is allowed. One of them has brought a suitcase: all the books of the term, three folders, the copies of two friends. The other has five pages, written by herself, with a coloured tab at each.</p>
<p>You already know who will be finished sooner. The one with the suitcase has everything and finds nothing. He leafs. He comes across interesting things that have nothing to do with the question. After an hour he is tired.</p>
<p>In the last chapter the question was how you <b>ask</b>. This one is about what lies on the desk while Claude is answering. Everything belongs to that: your instructions, the files, the list of the tools, everything that has been said in the conversation so far, and the results of every search.</p>
<p class="key">Context engineering means choosing the smallest set of useful tokens for the job: what Claude sees, when it sees it, and what is left out.</p>
<p>A <b>token</b> is a small piece of text, roughly three quarters of an English word. The <b>context window</b> is the desk: everything that Claude can have in front of it at one time. What is not on it does not exist for Claude at that moment.</p>
<div class="vs"><div><b>✍️ Prompt engineering</b>Writing one good request.</div><div><b>🧠 Context engineering</b>Deciding what goes into the window, when it is loaded, and what is left out, across many turns.</div></div>
<p>The difference is one of time. A good question is written once. But a desk fills up while one works. After twenty questions there are things lying on it that nobody remembers putting there. That is why it says &ldquo;across many turns&rdquo; on the right-hand side: context is not something you set up, it is something you keep tidy.</p>
<div class="fun">A student with a huge pile of photocopies does worse in an open book exam than one with five well chosen pages. Claude is the same.</div>
''', easy=True, kw=['context engineering', 'context', 'tokens', 'what Claude sees']),
    part('rot', '🫧', 'Why more is not always better', '''
<h3>The full noticeboard</h3>
<p>In the hallway of a block of flats hangs a noticeboard. In January there is one sheet on it: &ldquo;Water off on Thursday, 8 to 12.&rdquo; Everybody has a full bucket on Thursday.</p>
<p>In June there are forty sheets on it. A lost cat, a piano teacher, three pizza menus, the bulky waste, a wedding. In the middle: &ldquo;Water off on Thursday.&rdquo; Nobody has taken the sheet down. It hangs just as visibly as in January. And on Thursday half the building stands in the shower and nothing comes out.</p>
<p>With a language model something similar happens. It does not forget any of it, everything is still there. But its attention spreads over everything that is on the board, and the more there is, the less each single sheet gets.</p>
<p class="key">Attention is a limited budget. The fuller the window, the weaker the recall of any one fact, and this effect is called context rot.</p>
<p>You should not picture it as a cliff, with everything fine up to a certain point and nothing afterwards. It is a gentle slope. At first you do not notice anything. Then Claude forgets a rule from the beginning once. Then it asks something that you have already answered. When you notice this, it is time to tidy up.</p>
<p>&ldquo;But the window has a million tokens,&rdquo; some people say. That is true, and it is a blessing when a large thing really has to be on the desk. But a big desk is no reason to empty the suitcase onto it. A million tokens also cost money and time, each time you send something.</p>
<div class="tip">In Claude Code, run <code>/context</code> to see the real numbers for your session. The biggest item is usually files read and old conversation, not your instructions.</div>
<p>When you look for the first time, you will probably be surprised. You think that your long instructions are the problem. Then you see that they make up two per cent, and that a single log file which Claude read an hour ago takes up a third. It is the same with a flat: the things that take up the space are rarely those you think of first.</p>
''', easy=True, kw=['context rot', 'attention budget', 'window size', '/context']),
    part('altitude', '🎚️', 'Write instructions at the right altitude', '''
<h3>Three ways to explain a route</h3>
<p>&ldquo;Go 40 metres, turn 90 degrees to the right, 112 metres, turn 90 degrees to the left.&rdquo; With this you arrive, provided that there is no building site. If there is one, you stand in front of it and do not know what to do.</p>
<p>&ldquo;Just go towards the centre, you&rsquo;ll manage.&rdquo; With this you do not even set off properly.</p>
<p>&ldquo;You want to get to the market square. Keep the river on your left. If you come to the railway, you have gone too far.&rdquo; With this you arrive, even if a street is closed. You know the goal, you have something to hold on to, and you know the one mistake that everybody makes.</p>
<p>With instructions for Claude there are the same three heights.</p>
<p class="key">Good instructions give a clear goal, a few principles to decide with, and only the hard rules that really matter.</p>
[[altitude]]
<p>Take a customer who writes: &ldquo;I would like my cash returned, please.&rdquo; In the first version there are three words with three rules, and none of the three fits. Claude has to guess. In the second it knows only that it is supposed to be nice. In the third it says &ldquo;money back requests of any wording&rdquo;, and thus the sentence is covered, and a hundred others that nobody has thought of as well.</p>
<p>But notice that even the third one contains hard facts. <b>30 days</b> is a number, and Claude cannot know it. <b>Which file</b> the policy is in as well. Principles do not replace facts. They replace the attempt to foresee every case.</p>
<p>How do you find the right height? From below. Begin with little, give it five real tasks and look at where it goes wrong. For each <b>real</b> mistake there is one line. Anyone who writes fifty rules in advance against mistakes which nobody has ever made fills the noticeboard with pizza menus.</p>
''', files=['CLAUDE.md', 'SKILL.md', 'system prompt'], kw=['system prompt', 'altitude', 'principles', 'instructions']),
    part('tools', '🔧', 'Tools and examples are context too', '''
<h3>The drawer with eleven spatulas</h3>
<p>Anyone who moves into a shared flat opens the kitchen drawer and finds eleven things that all look a bit like a spatula. One of them is for fish, one belongs to a flatmate, two are broken. You only want to turn an egg. After a while you take any one.</p>
<p>For Claude every tool is a thing in this drawer. It does not see the tool itself. It sees a <b>name</b> and a <b>description</b>, and from these it has to decide what to reach for. If there are three that all &ldquo;get order data&rdquo;, then it will sometimes take the wrong one, and it is not its fault.</p>
<p class="key">Tools and examples are context too. Keep tools few, clearly named and without overlap, and let them return short results.</p>
<div class="cl-put"><ul><li>One tool per clear job: <code>search_orders</code>, <code>refund_order</code>, not three tools that all "get order data".</li>
<li>Tools that return short, useful results, not a whole database table.</li></ul></div>
<p>The second point is often forgotten. Not only the description of the tool costs space, but above all what <b>comes back</b>. Suppose you ask for one order and the tool returns the whole table with 5,000 rows. Now it is lying on the desk. Claude finds the row, answers correctly, and the other 4,999 rows are still lying there for the next question. And for the one after that.</p>
<p>A good tool is like a good librarian. You ask for something, and they put one book on the desk, opened at the right page. They do not bring the shelf.</p>
<p>There is a simple test: read out the names of your tools to somebody and describe a task. If this person hesitates between two of them, one is too many or one is badly named.</p>
<p>With examples it is the same as in the last chapter. Three to five typical ones that are different from each other are better than a list with every special case. A list of special cases is a noticeboard again.</p>
''', kw=['tools', 'tool descriptions', 'MCP tools', 'examples']),
    part('jit', '🎯', 'Just in time retrieval', '''
<h3>The phone number in the address book</h3>
<p>Nobody knows all their telephone numbers by heart. You know that there is an address book. When you want to call the plumber, you look under P. The other two hundred numbers do not bother you.</p>
<p>This is precisely how Claude can work with a large collection. It does not get the content but the <b>way</b> to the content: a list of file names, a table of contents, a search tool. When a question needs something, it fetches this one thing.</p>
<p class="key">Give pointers first and let Claude load the details when a question needs them. This is called just in time retrieval.</p>
<p>Claude Code does it like that. If you open it in a project with 8,000 files, it does not read 8,000 files. It looks at the folder, searches for a word, opens two files. If they are the wrong ones, it searches again. A new colleague would do nothing else.</p>
<p>Even the names help it. A file <code>tests/test_delivery.py</code> says a lot before it has been opened. A file <code>new_final_2.py</code> says nothing. If you name your things well, you have done context engineering without knowing the word.</p>
<p>Of course, looking things up costs time. That is why the mix is best. A little lies on the desk from the start, because one <b>always</b> needs it: how the tests are run, which language is written here. The rest is in the shelf. A cook has salt next to the stove as well, and the saffron in the cupboard.</p>
<p>One thing more: something found at the right moment is also <b>up to date</b>. If you paste a price list into the conversation in the morning and it changes at noon, Claude keeps working with the old one. If it looks it up when it needs it, it sees the new one.</p>
''', easy=True, kw=['just in time', 'retrieval', 'search', 'progressive disclosure', 'RAG']),
    part('long', '⏳', 'Long tasks: compaction, notes and subagents', '''
<h3>The night shift hands over</h3>
<p>In a hospital the work never ends, but the shift does. At six in the morning a new nurse comes who has slept and knows nothing. Nobody would think of telling her the whole night, minute by minute. There is a sheet: who has got what, what is still open, what has been decided and by whom. Ten minutes, and she carries on.</p>
<p>Some tasks for Claude also last longer than one desk can take. Then there are three ways, and all three can be found in the hospital.</p>
<p class="key">Long tasks stay on track in three ways: compaction shortens the history, a notes file survives every restart, and a subagent does noisy work in its own window.</p>
<div class="viz" data-viz="lanes" data-k="window"></div>
<p>Step through it slowly and watch the upper lane. Twelve files are read, and the window is already well filled. The discussion comes on top, then the output of the tests. After the fourth step it is nearly full. Then comes <b>compaction</b>: the long conversation becomes a summary. <code>CLAUDE.md</code> is loaded again. And of the files Claude keeps only the <b>paths</b>, up to five of them, so that it knows where to look if it needs one again.</p>
<p>In a summary something always gets lost. You know that from the children&rsquo;s game in which a sentence is whispered from ear to ear. Therefore the lower lane is so important. What is in <code>progress.json</code> is not summarised by anybody. It stays word for word.</p>
[[notes-file]]
<p>Look at the three headings. &ldquo;Done&rdquo; prevents work from being done twice. &ldquo;Next&rdquo; says where to start, precisely to the invoice number. And &ldquo;Decisions&rdquo; is the most valuable. Without this line a fresh session would perhaps think that it would be nicer to write amounts in rupees with a decimal point, and it would undo something that had been thought through long ago.</p>
<p>The third way is to send somebody out.</p>
[[sub-prompt]]
<p>A <b>subagent</b> is a second Claude with its own empty desk. It reads forty files. It gets tired, so to speak, and not your conversation. What comes back is half a page. Note the word &ldquo;only&rdquo; in the order: it does not say merely what is to be looked for but also how little should come back.</p>
''', kw=['compaction', 'structured notes', 'progress file', 'subagents', 'long running tasks']),
    part('cc', '💻', 'Context tools in Claude Code', '''
<h3>Tidying up the desk</h3>
<p>There are people who tidy up in the evening, and people who begin a new desk when the old one is full. In Claude Code there is a command for each of them.</p>
<p class="key"><code>/context</code> shows what fills the window, <code>/clear</code> empties it for a new topic, and <code>/compact</code> shortens it with the focus you name.</p>
[[cc-cmds]]
<p><code>/clear</code> is the most underrated of them. Suppose you have been looking for a bug all morning, and now you want to write an invitation to the summer party. The bug has no business there. But if you carry on in the same conversation, it sits at the table the whole time, and you pay for it with every message.</p>
<p>With <code>/compact</code> you can say what is important to you. If you write nothing, Claude decides by itself. That usually goes well. But it cannot know that you will need the names of the three failing tests in a moment.</p>
<p>And <code>/btw</code> is for the question in between. You ask something, get an answer, and the question does not stay in the history. That is like asking a colleague something in passing without them having to get up.</p>
<p>Now the table. It shows what each thing costs <b>before</b> you have done anything with it at all:</p>
<div class="tw"><table class="jt"><tr><th>Feature</th><th>When it loads</th><th>Context cost</th></tr>
<tr><td><code>CLAUDE.md</code></td><td>session start</td><td>every request, full text</td></tr>
<tr><td>Skills</td><td>description at start, body when used</td><td>low until used</td></tr>
<tr><td>MCP servers</td><td>tool names at start, full details on demand</td><td>low until a tool is used</td></tr>
<tr><td>Subagents</td><td>when started</td><td>separate window, only the summary comes back</td></tr>
<tr><td>Hooks</td><td>on events, run outside Claude</td><td>zero unless the hook returns text</td></tr>
</table></div>
<p>Read the right-hand column from top to bottom. <code>CLAUDE.md</code> always costs, with its full text. That is why it should be short. A skill costs one line until it is needed. A subagent costs nothing here except its report. A hook, a little program that runs by itself, costs nothing at all, unless it has something to say.</p>
<p>And after compaction not everything comes back by itself. The <code>CLAUDE.md</code> at the root of the project and rules without a path are there again at once. Rules that only apply to certain files, and <code>CLAUDE.md</code> files in subfolders, come back only when Claude touches such a file again. The bodies of skills that have been used come back, but if they are very long, only the beginning of them up to a limit of about 5,000 tokens. So write the important things in a <code>SKILL.md</code> at the <b>top</b>.</p>
''', easy=True, files=['CLAUDE.md', 'SKILL.md', '.mcp.json'], kw=['/context', '/clear', '/compact', '/btw', 'compaction', 'context cost']),
    part('checklist', '✅', 'A context checklist for any task', '''
<h3>Where does this belong?</h3>
<p>When tidying up a kitchen, there is actually only one question, asked again and again: how often do I need this? Every day, then it stands on the worktop. Once a week, then in the drawer. At Christmas, then in the cellar.</p>
<p class="key">Ask how often a piece of information is needed. Always goes in <code>CLAUDE.md</code>, sometimes goes in a skill or a file, and noisy work goes to a subagent.</p>
<ol class="steps"><li><b>Always needed?</b> Put it in <code>CLAUDE.md</code> or project instructions. Keep it short.</li>
<li><b>Needed for one kind of task?</b> Put it in a skill.</li>
<li><b>Needed only for some files?</b> Put it in a path rule in <code>.claude/rules/</code>.</li>
<li><b>Big and only sometimes needed?</b> Leave it in files and let Claude search.</li>
<li><b>Noisy investigation?</b> Send it to a subagent.</li>
<li><b>Long job?</b> Keep a progress file and use <code>/compact</code> with a focus.</li>
<li><b>New topic?</b> <code>/clear</code> or a new chat.</li></ol>
<p>Go through it once with something of your own. &ldquo;We write dates with the day first.&rdquo; Always needed, one line, <code>CLAUDE.md</code>. &ldquo;This is how we make a release, eleven steps.&rdquo; Once a month, so a skill. &ldquo;All of the customer letters since 2019.&rdquo; Leave them in the folder, Claude can search. &ldquo;Find out in which of these letters somebody complained about the packaging.&rdquo; Noisy, so a subagent.</p>
<h3>A second example: the parish chronicle of Guimarães</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Near Guimarães in Portugal a small association wants to publish a chronicle of its valley. There are 1,900 scanned pages, a list of names, and a volunteer by the name of Teresa who has offered to do it with Claude over the winter.</p>
<p>On the first evening she loads everything she has into one conversation. It even fits. She asks when the bridge was built, and gets a year. The next day she asks again, slightly differently, and gets another one. Both years are in the documents. One is that of the wooden bridge and one that of the stone bridge, and in the large heap the two have got mixed up.</p>
<p>Her nephew Rui looks at it. &ldquo;You&rsquo;ve put the whole archive on the kitchen table,&rdquo; he says. &ldquo;Put it back on the shelf.&rdquo;</p>
<p>They make a folder for every decade. In each there is a file with one line per document: the date, what kind of paper it is, what it is about. That takes a whole weekend. Then they write a short <code>CLAUDE.md</code>: what the chronicle is supposed to become, that every year needs a source with a page number, and that there have been <b>two</b> bridges.</p>
<p>From now on Teresa asks, and Claude first looks in the list, opens three documents and answers with a page number. For the question of which families had left the valley, it sends out a subagent for each decade. Seven short reports come back. She can read those over a coffee.</p>
<p>In February she is ill for two weeks. When she opens the computer again, she has forgotten where she had been. But there is a <code>NOTES.md</code>. &ldquo;Done: 1840 to 1889. Next: the mill, there are two different owners in 1892, please clarify with Father Miguel. Decided: names in today&rsquo;s spelling, the old ones in brackets.&rdquo;</p>
<p>&ldquo;Who wrote that?&rdquo; she asks. It was Claude, on the last evening, because it says so in the instructions. She rings Father Miguel.</p>
<p>Rui asks her later what the trick had been. She considers. &ldquo;That I no longer show it everything,&rdquo; she says. &ldquo;I only show it where everything is.&rdquo;</p>
<h3>A wrong belief: the bigger the window, the less I have to think</h3>
<p>A larger window postpones the problem, it does not solve it. Everything that is in there is sent again with each message, costs money and takes a bit of attention away from what matters. The size of the desk tells you how much <b>can</b> lie on it. How much <b>should</b> lie on it depends on the task.</p>
<h3>What you should take with you</h3>
<p>Claude knows what is on the desk at the moment, and nothing else. A full desk makes every single fact a little fainter. Write instructions at the height of a good description of a route: goal, something to hold on to, the few hard rules. Few tools, short results. Pointers instead of contents. On long tasks a summary, a notes file and helpers with a desk of their own. And for a new topic an empty desk.</p>
<p>Something for today: open a long conversation with Claude that you have had for days, and ask yourself which half of it still matters for the next question. If the answer is &ldquo;hardly any&rdquo;, begin a new one and take three sentences with you.</p>
''', easy=True, files=['CLAUDE.md', '.claude/rules/', 'SKILL.md', '.claude/agents/'], kw=['checklist', 'where to put context']),
]

LANES = {
    'window': {'t': 'A long task inside one context window', 's': 'Step through to see the window fill, compact and continue.', 'code': 'read 12 files\nfix bug\nwrite tests\n(window nearly full)\n/compact\ncontinue',
               'lanes': ['Context window', 'Saved outside'], 'tone': [2, 4],
               'steps': [{'l': 1, 'v': [['CLAUDE.md', 'task', '12 files read'], []], 'm': 'Reading files fills the window quickly.'},
                         {'l': 2, 'v': [['CLAUDE.md', 'task', '12 files read', 'fix discussion'], ['progress.json']], 'm': 'Claude writes progress notes to a file as it works.'},
                         {'l': 3, 'v': [['CLAUDE.md', 'task', '12 files read', 'fix discussion', 'test output'], ['progress.json']], 'm': 'Test output adds more.'},
                         {'l': 4, 'v': [['CLAUDE.md', 'task', '12 files read', 'fix discussion', 'test output', 'nearly full'], ['progress.json']], 'm': 'The window is nearly full. Recall gets weaker.'},
                         {'l': 5, 'v': [['CLAUDE.md', 'summary of work', 'paths of recent files'], ['progress.json']], 'm': 'Compaction keeps a summary, reloads CLAUDE.md and lists the paths of up to five recent files. Claude opens them again if it needs them.'},
                         {'l': 6, 'v': [['CLAUDE.md', 'summary of work', 'paths of recent files', 'next step'], ['progress.json']], 'm': 'Work continues with plenty of room, guided by the notes file.'}]},
}

INFO = {'title': 'Give Claude the right pages, not the whole library', 'panels': [
    panel([['e', '🫧'], ['t', 'more tokens, weaker recall', {'b': 1}]], 'Context rot', 'Attention is a budget.', 'Every token you add spends a little.'),
    panel([['e', '🎚️'], ['t', 'goal + principles + few rules', {'b': 1}]], 'Right altitude', 'Not brittle, not vague.', 'Start small and add when it fails.'),
    panel([['e', '🎯'], ['t', 'index now, details later', {'b': 1}]], 'Just in time', 'Pointers first, content on demand.', 'Search beats pasting everything.'),
    panel([['e', '⏳'], ['t', 'compact, notes, subagents', {'b': 1}]], 'Long tasks', 'Three ways to keep going.', 'Notes files survive any reset.')],
    'remember': 'Smallest set of high value tokens. Load late, summarise often, delegate noise.'}

REAL = [
    ['📚', 'A law firm', 'Keeps 3,000 contracts in a folder and gives Claude a search tool, instead of uploading them all. Answers cite the two contracts that matter.'],
    ['🛠️', 'A developer', 'Runs /compact with "keep the API changes and failing tests" before lunch. After lunch the session picks up with a clean window.'],
    ['🔬', 'A research team', 'Sends three subagents to read papers on three topics. Each returns a one page summary, so the main chat stays small.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter teaches context engineering: choosing what Claude sees, when it sees it, and what to leave out.',
        'यह अध्याय context engineering सिखाता है: Claude क्या देखे, कब देखे और क्या छोड़ा जाए।',
        'ಈ ಅಧ್ಯಾಯ context engineering ಕಲಿಸುತ್ತದೆ: Claude ಏನು ನೋಡಬೇಕು, ಯಾವಾಗ ಮತ್ತು ಏನು ಬಿಡಬೇಕು.',
        'ଏହି ଅଧ୍ୟାୟ context engineering ଶିଖାଏ: Claude କଣ ଦେଖିବ, କେବେ ଓ କଣ ଛାଡିବ।',
        'يعلّمك هذا الفصل هندسة السياق: ماذا يرى Claude ومتى وما الذي يُترك.',
        'Dieses Kapitel lehrt Context Engineering: was Claude sieht, wann und was weggelassen wird.'),
    say('what', 'What it is', 'Context engineering is choosing the smallest set of useful tokens: instructions, files, tools, history and notes.',
        'Context engineering का मतलब है सबसे छोटा उपयोगी tokens का सेट चुनना।',
        'Context engineering ಎಂದರೆ ಅತಿ ಚಿಕ್ಕ ಉಪಯುಕ್ತ tokens ಸೆಟ್ ಆಯ್ಕೆ.',
        'Context engineering ମାନେ ସବୁଠୁ ଛୋଟ ଉପଯୋଗୀ tokens ସେଟ୍ ବାଛିବା।',
        'هندسة السياق هي اختيار أصغر مجموعة مفيدة من الرموز.',
        'Context Engineering heißt, die kleinste nützliche Menge an Tokens zu wählen.'),
    say('rot', 'Context rot', 'Attention is limited. The fuller the window, the weaker the recall of any one fact, so keep context focused.',
        'ध्यान सीमित है। Window जितनी भरी, किसी एक तथ्य की याद उतनी कमज़ोर।',
        'ಗಮನ ಸೀಮಿತ. Window ತುಂಬಿದಷ್ಟು ಒಂದು ಸತ್ಯದ ನೆನಪು ದುರ್ಬಲ.',
        'ଧ୍ୟାନ ସୀମିତ। Window ଯେତେ ଭରା, ଗୋଟିଏ ତଥ୍ୟର ସ୍ମୃତି ସେତେ ଦୁର୍ବଳ।',
        'الانتباه محدود. كلما امتلأت النافذة ضعف تذكر أي معلومة.',
        'Aufmerksamkeit ist begrenzt. Je voller das Fenster, desto schwächer die Erinnerung an einzelne Fakten.'),
    say('altitude', 'Altitude', 'Good instructions give a goal, principles and a few hard rules. Not a long list of brittle rules, and not vague advice.',
        'अच्छे निर्देश लक्ष्य, सिद्धांत और कुछ सख्त नियम देते हैं।',
        'ಒಳ್ಳೆಯ ಸೂಚನೆಗಳು ಗುರಿ, ತತ್ವಗಳು ಮತ್ತು ಕೆಲವು ಕಠಿಣ ನಿಯಮಗಳನ್ನು ನೀಡುತ್ತವೆ.',
        'ଭଲ ନିର୍ଦ୍ଦେଶ ଲକ୍ଷ୍ୟ, ନୀତି ଓ କିଛି କଠୋର ନିୟମ ଦିଏ।',
        'التعليمات الجيدة تعطي هدفًا ومبادئ وقواعد صارمة قليلة.',
        'Gute Anweisungen geben ein Ziel, Prinzipien und wenige feste Regeln.'),
    say('tools', 'Tools', 'Tool descriptions take up context too. Keep tools few, clear and not overlapping.',
        'Tool descriptions भी context लेते हैं। Tools कम, साफ़ और अलग रखें।',
        'Tool descriptions ಕೂಡ context ಬಳಸುತ್ತವೆ. Tools ಕಡಿಮೆ, ಸ್ಪಷ್ಟ ಇರಲಿ.',
        'Tool descriptions ବି context ନିଏ। Tools କମ୍ ଓ ସ୍ପଷ୍ଟ ରଖନ୍ତୁ।',
        'أوصاف الأدوات تشغل السياق أيضًا. اجعلها قليلة وواضحة.',
        'Tool-Beschreibungen belegen auch Kontext. Halte Tools wenige, klar und überschneidungsfrei.'),
    say('jit', 'Just in time', 'Give Claude pointers like file paths or a search tool, and load the details only when a question needs them.',
        'Claude को file paths या search tool जैसे संकेत दें और ज़रूरत पर ही विवरण लोड करें।',
        'Claude ಗೆ file paths ಅಥವಾ search tool ನೀಡಿ, ಅಗತ್ಯವಾದಾಗ ಮಾತ್ರ ವಿವರ ಲೋಡ್ ಮಾಡಿ.',
        'Claude କୁ file paths ବା search tool ଦିଅନ୍ତୁ, ଦରକାର ହେଲେ ହିଁ ବିବରଣୀ ଲୋଡ୍ କରନ୍ତୁ।',
        'أعطِ Claude مؤشرات مثل مسارات الملفات وحمّل التفاصيل عند الحاجة فقط.',
        'Gib Claude Verweise wie Dateipfade und lade Details erst bei Bedarf.'),
    say('long', 'Long tasks', 'For long jobs, compact old turns into a summary, keep progress notes in a file, and send noisy work to subagents.',
        'लंबे काम में पुराने turns का सार बनाएं, progress file रखें और subagents का उपयोग करें।',
        'ದೀರ್ಘ ಕೆಲಸದಲ್ಲಿ ಹಳೆಯ turns ಸಾರಾಂಶ, progress file ಮತ್ತು subagents ಬಳಸಿ.',
        'ଲମ୍ବା କାମରେ ପୁରୁଣା turns ର ସାରାଂଶ, progress file ଓ subagents ବ୍ୟବହାର କରନ୍ତୁ।',
        'في المهام الطويلة لخّص الأدوار القديمة واحفظ الملاحظات في ملف واستخدم الوكلاء الفرعيين.',
        'Bei langen Aufgaben: alte Runden zusammenfassen, Fortschritt in einer Datei notieren, Subagenten nutzen.'),
    say('cc', 'Claude Code', 'Use slash context to see usage, slash clear between tasks, and slash compact with a focus before a long new task.',
        'Usage देखने के लिए /context, काम बदलने पर /clear और लंबे काम से पहले /compact।',
        'ಬಳಕೆ ನೋಡಲು /context, ಕೆಲಸ ಬದಲಿಸಿದಾಗ /clear, ದೀರ್ಘ ಕೆಲಸಕ್ಕೆ ಮೊದಲು /compact.',
        'ବ୍ୟବହାର ଦେଖିବାକୁ /context, କାମ ବଦଳିଲେ /clear, ଲମ୍ବା କାମ ପୂର୍ବରୁ /compact.',
        'استخدم /context لرؤية الاستهلاك و/clear بين المهام و/compact قبل مهمة طويلة.',
        'Nutze /context für die Übersicht, /clear zwischen Aufgaben und /compact vor einer langen Aufgabe.'),
    say('checklist', 'Checklist', 'Always needed goes in CLAUDE.md, one task goes in a skill, some files go in a path rule, big data stays searchable.',
        'हमेशा ज़रूरी CLAUDE.md में, एक काम skill में, कुछ files के लिए path rule।',
        'ಯಾವಾಗಲೂ ಬೇಕಾದದ್ದು CLAUDE.md, ಒಂದು ಕೆಲಸ skill, ಕೆಲವು files ಗೆ path rule.',
        'ସବୁବେଳେ ଦରକାରୀ CLAUDE.md ରେ, ଗୋଟିଏ କାମ skill ରେ, କିଛି files ପାଇଁ path rule.',
        'ما يلزم دائمًا في CLAUDE.md والمهمة الواحدة في مهارة وبعض الملفات في قاعدة مسار.',
        'Immer Nötiges in CLAUDE.md, eine Aufgabe in einen Skill, bestimmte Dateien in eine Pfadregel.'),
    say('practice', 'Practice', 'Practise budgeting tokens, picking relevant files and compacting a conversation in code.',
        'Tokens का बजट, सही files चुनना और बातचीत compact करने का अभ्यास करें।',
        'Tokens ಬಜೆಟ್, ಸರಿಯಾದ files ಆಯ್ಕೆ ಮತ್ತು compact ಅಭ್ಯಾಸ.',
        'Tokens ବଜେଟ୍, ଠିକ୍ files ବାଛିବା ଓ compact ର ଅଭ୍ୟାସ।',
        'تدرّب على ميزانية الرموز واختيار الملفات وضغط المحادثة.',
        'Übe Token-Budgets, passende Dateien wählen und Gespräche verdichten.'),
]

QUIZ = [
    quiz('e', 'What is context engineering about?', ['Choosing everything Claude can see and when', 'Writing longer prompts', 'Buying a bigger plan', 'Typing faster'], 0, 'More than one prompt.', 'It covers instructions, files, tools, history and notes across many turns.'),
    quiz('e', 'Which command shows what fills your Claude Code context?', ['/context', '/clear', '/model', '/init'], 0, 'It shows usage.', '/context gives a live breakdown by category.'),
    quiz('e', 'You finish a bug fix and start writing a blog post. What should you do?', ['/clear or start a new chat', 'Keep going in the same chat', 'Paste the bug again', 'Switch model'], 0, 'Unrelated work.', 'Old turns about the bug only add noise and cost.'),
    quiz('m', 'What is context rot?', ['Recall gets weaker as the window fills', 'Files get deleted', 'Claude forgets after one day', 'Tokens expire'], 0, 'Attention budget.', 'More tokens means less attention for each one.'),
    quiz('m', 'Which instruction is at the right altitude?', ['Money back requests follow refunds.md, ask one question if unsure', 'If they say refund use R1, if they say return use R2...', 'Be helpful', 'Do your best'], 0, 'Goal plus principle.', 'It is clear and general enough to handle new wordings.'),
    quiz('m', 'What does a subagent send back to the main conversation?', ['A short summary of its findings', 'Every file it read', 'Nothing', 'Its whole context'], 0, 'Isolation.', 'Its exploration stays in its own window.'),
    quiz('h', 'After /compact, which loads again from disk automatically?', ['The project root CLAUDE.md', 'Rules with paths frontmatter', 'Every file ever read', 'All old messages'], 0, 'Session start content.', 'Path rules and nested CLAUDE.md files return only when matching files are touched.'),
    quiz('h', 'Skill bodies after compaction are capped at how many tokens per skill?', ['5,000', '500', '50,000', 'No cap'], 0, 'Keep key steps at the top.', 'Truncation keeps the start of the file.'),
    quiz('x', 'Why give Claude a search tool instead of pasting 400 policy pages?', ['It loads only the relevant pages, keeping context focused', 'Search is free', 'Claude cannot read pages', 'Pasting is not allowed'], 0, 'Just in time.', 'Pointers up front and content on demand.'),
    quiz('x', 'How does a long task survive a brand new session?', ['A progress notes file Claude reads first', 'Claude remembers automatically', 'By using a bigger model', 'It cannot'], 0, 'Write it down.', 'Structured notes outside the chat carry state across resets.'),
]

CALC = [
    calc('e', 'A session uses 181,600 tokens of a 1,000,000 window. Roughly what percent is that, to the nearest whole number?', '18', 'Divide and times 100.', ['<span class="eq">181,600 ÷ 1,000,000 = 0.1816</span>', 'About 18%.'], alt=['18%']),
    calc('e', 'CLAUDE.md is 2,500 tokens and is sent with every request. How many tokens over 40 requests?', '100000', 'Multiply.', ['<span class="eq">2,500 × 40 = 100,000</span>'], alt=['100,000']),
    calc('m', 'Twelve skills each have an 80 token description. How many tokens do they cost per request?', '960', 'Only descriptions load.', ['<span class="eq">12 × 80 = 960</span>']),
    calc('m', 'A subagent reads 120,000 tokens and returns a 600 token summary. How many tokens did the main window avoid?', '119400', 'Read minus returned.', ['<span class="eq">120,000 − 600 = 119,400</span>'], alt=['119,400']),
    calc('h', 'Compaction keeps the last 2 turns of 6 and adds 1 summary. How many items remain?', '3', 'Summary plus kept turns.', ['<span class="eq">1 + 2 = 3</span>']),
    calc('x', 'Moving a 9,000 token style guide from CLAUDE.md into a skill (90 token description) saves how many tokens per request when the skill is not used?', '8910', 'Old cost minus new cost.', ['<span class="eq">9,000 − 90 = 8,910</span>'], alt=['8,910']),
]

EX = []

T = {
    'slug': 'claude-context', 'title': 'Context Engineering: The Right Information at the Right Time', 'short': 'Context engineering', 'emoji': '🧠', 'module': MODULE, 'minutes': 15,
    'lead': 'Why a focused context beats a full one, how to write instructions at the right altitude, just in time retrieval, compaction, progress notes and subagents, and the context commands in Claude Code.',
    'plain': 'Claude can only pay attention to so much at once. Context engineering means giving it the few pages it needs right now, and keeping the rest on the shelf until it asks.',
    'desc': 'Context engineering for Claude: context rot, attention budget, system prompt altitude, tools, just in time retrieval, compaction, structured notes, subagents, /context and /compact.',
    'summary': 'Context engineering versus prompt engineering, context rot and the attention budget, instructions at the right altitude, tools and examples as context, just in time retrieval, compaction, progress files and subagents for long tasks, what Claude Code loads when and what survives /compact, and a checklist for where each piece of context belongs.',
    'keywords': ['context engineering', 'context window', 'context rot', 'attention budget', 'just in time', 'retrieval', 'compaction', '/compact', '/context', '/clear', 'progress notes', 'subagents'],
    'parts': PARTS, 'codes': CODES, 'lanes': LANES, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
