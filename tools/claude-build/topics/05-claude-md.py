# Chapter 5: CLAUDE.md and memory. Locations, load order, what to put in, imports, CLAUDE.local.md, AGENTS.md, auto memory, /init and /memory.
from ckit import part, show, md, cli, say, quiz, calc, panel

MODULE = ('🛠️', 'Claude Code and its files', 'claude-code-files', 'Claude Code step by step, and exactly what goes in CLAUDE.md, rules, skills, settings, hooks, agents and MCP files.')


CODES = {
    'shop': md('''
# GreenLeaf shop website

Online plant shop. FastAPI back end with Jinja templates, PostgreSQL.

## Commands
- Install: `uv sync`
- Run locally: `uv run fastapi dev app/main.py` (http://localhost:8000)
- Test one file: `uv run pytest tests/test_cart.py -q`
- Before every commit: `uv run ruff check . && uv run mypy app`

## Code style
- Type hints on every function. `mypy --strict` must pass.
- Prices are stored in paise as integers. Format only in templates with `format_inr()`.
- API routes live in `app/api/routes/`, one file per resource.

## Workflow
- Branch names: `feat/short-name` or `fix/short-name`.
- Write or update a test for every bug fix.
- IMPORTANT: never edit files in `app/generated/`. Run `make codegen` instead.

## Gotchas
- The payment sandbox needs `RAZORPAY_KEY_ID` in `.env.local`. Ask the user if it is missing.
- Product images must use the `cdn_url()` helper, the CDN rejects direct file paths.
''', 'CLAUDE.md for a web shop'),
    'data': md('''
# Sales analytics notebooks

Python 3.12 with pandas. Data comes from the `sales` schema in BigQuery.

## Commands
- Set up: `uv sync`
- Run a report: `uv run python reports/monthly.py --month 2026-09`

## Rules for numbers
- Revenue is always net of returns and GST. Use `clean.net_revenue()`.
- Months follow the financial year starting 1 April.
- Round money to 2 decimals only when printing, never in calculations.

## Output
- Charts go in `out/charts/` as PNG, 1200x700.
- Every report starts with a 3 line summary a manager can read on a phone.
''', 'CLAUDE.md for a data team'),
    'writer': md('''
# My blog: "Weekend Treks Near Pune"

This folder holds my blog posts as Markdown files in `posts/`.

## Voice
- Friendly, first person, short paragraphs. Readers are beginners.
- Distances in km, heights in metres, times as "about 2 hours".

## Every new post
1. Start from `templates/post.md`.
2. File name: `posts/YYYY-MM-DD-trek-name.md`.
3. Include a "What to carry" list and a "Getting there" section.
4. Check facts against my notes in `notes/` and ask me if something is missing.
''', 'CLAUDE.md for someone who does not code'),
    'user': md('''
# About me
- I am Asha, a QA engineer. I prefer short answers with the command first.
- My machine is Windows 11 with PowerShell. Give PowerShell commands, not bash.

# Habits
- Explain any git command that rewrites history before running it.
- When you finish a task, list the files you changed.
''', '~/.claude/CLAUDE.md: your personal file for every project'),
    'local': md('''
# My local setup (not committed)
- My test store runs at http://localhost:4100, not 3000.
- Use the test customer asha.test@greenleaf.example for checkout flows.
''', 'CLAUDE.local.md: private notes for this project'),
    'imports': md('''
<!-- Maintainers: keep this file under 200 lines. Claude never sees this comment. -->
# GreenLeaf

See @README.md for what the project does.

## Git workflow
- @docs/git.md

## Note
Mention a file without loading it by using backticks: `@docs/old-notes.md`
''', 'CLAUDE.md with two imports', result='Claude loads CLAUDE.md, README.md and docs/git.md. If docs/git.md itself imports @../RELEASE.md, that loads too (two hops). docs/old-notes.md is not loaded because it sits in backticks, and the HTML comment is removed.'),
    'order': show('''
Started in: /home/asha/work/shop

1  ~/.claude/CLAUDE.md                     user: short answers
2  /home/asha/work/CLAUDE.md               work: company rules
3  /home/asha/work/shop/CLAUDE.md          shop: install, test commands
4  /home/asha/work/shop/CLAUDE.local.md    local: my port is 4100

Later, only when Claude touches a file in api/:
5  /home/asha/work/shop/api/CLAUDE.md      api: rules for the API folder
''', 'Which files load, and in what order', lang='text', note='📂 Load order'),
    'init': cli('''
cd ~/projects/greenleaf
claude
/init            # Claude studies the project and writes a starter CLAUDE.md
/memory          # open CLAUDE.md files and the auto memory folder to edit them
/context all     # check that the file loaded, under "Memory files"
''', 'Create and check a CLAUDE.md', result='/init writes build commands, test instructions and conventions it finds. If a CLAUDE.md exists, it suggests improvements instead of overwriting it.'),
    'agents-md': md('''
@AGENTS.md

## Claude Code only
- Use plan mode before changing anything in `src/billing/`.
''', 'CLAUDE.md that reuses an existing AGENTS.md'),
    'memory-dir': show('''
~/.claude/projects/<project>/memory/
├── MEMORY.md            # index, one line per memory, first 200 lines or 25KB load every session
├── user_role.md         # type: user       "Asha is a QA engineer, prefers PowerShell"
├── feedback_testing.md  # type: feedback   "Run only the changed test file, not the whole suite"
└── project_launch.md    # type: project    "Diwali sale launch freeze from 15 Oct 2026"
''', 'What auto memory looks like on disk', lang='text', note='📂 Written by Claude, yours to edit'),
    'audit': cli('''
/doctor prompt-audit                    # check every instruction file for conflicts and stale lines
/doctor prompt-audit .claude/rules      # or just one folder
''', 'Audit your instruction files', result='Claude reports outdated or conflicting instructions with proposed edits. Nothing changes until you ask it to apply them.'),
}

PARTS = [
    part('what', '📘', 'What CLAUDE.md is for', '''
<h3>The note for the holiday flat</h3>
<p>Whoever rents out a holiday flat has the same telephone conversations again and again. &ldquo;How does the hot water work?&rdquo; &ldquo;Where do I put the rubbish?&rdquo; &ldquo;What&rsquo;s the password for the internet?&rdquo; After the tenth guest they write a sheet and put it on the kitchen table. From then on the phone is quiet.</p>
<p>What is on such a sheet? Not that a door is opened with the handle. Everybody knows that. It says that the left tap takes three minutes, that the rubbish is collected on Tuesday, and that the window in the bathroom jams. In other words, exactly what one cannot know and cannot see.</p>
<p><code>CLAUDE.md</code> is this sheet. It is an ordinary text file in your project folder, and Claude Code reads it at the start of every session.</p>
<p class="key"><code>CLAUDE.md</code> is a note that Claude reads at the start of every session. Write down what you would otherwise have to explain again and again.</p>
<p>You need it because every session begins from zero. Yesterday you told Claude that the tests are run with <code>uv run pytest</code>. Today it no longer knows. It is a new guest in the flat every morning.</p>
<p>So when should a line be added? There are four good occasions:</p>
<ul><li>Claude made the same mistake a second time.</li>
<li>A review caught something Claude should have known.</li>
<li>You typed the same correction you typed last session.</li>
<li>A new teammate would need the same context.</li></ul>
<p>All four have something in common. Something has <b>already happened</b>. Nobody has to sit down and think about what a guest might ask one day. You wait until somebody asks the second time, and then you write it down.</p>
<div class="warn">Claude treats <code>CLAUDE.md</code> as <b>guidance, not enforcement</b>. It usually follows it, but it can slip. For "must never happen" rules, use a hook (chapter 8).</div>
<p>The warning is important, and it is easily forgotten. On the sheet it says &ldquo;please do not smoke&rdquo;. Most people keep to it. But the sheet does not hold anybody&rsquo;s hand. If something must really <b>never</b> happen, you need a lock and not a note. In Claude Code such a lock is called a hook, and it comes in chapter 8.</p>
''', easy=True, files=['CLAUDE.md'], kw=['CLAUDE.md', 'project instructions', 'memory', 'persistent context']),
    part('where', '📍', 'Where CLAUDE.md files live', '''
<h3>From the law of the land to the note on the fridge</h3>
<p>In a household there are rules from very different places. The state says that you have to pay your taxes. You yourself have the habit of taking your shoes off. The shared flat has agreed on a cleaning rota. And on your own shelf in the fridge there is a note: &ldquo;The yoghurt is mine.&rdquo;</p>
<p>None of these cancels the others. They all apply at the same time, from the most general to the most specific.</p>
<p class="key">There are four places: the organisation, you in all projects, the team in this project, and you in this project. All of them are read and joined together.</p>
<div class="tw"><table class="jt"><tr><th>Scope</th><th>File</th><th>Shared with</th><th>Put here</th></tr>
<tr><td>Organisation</td><td>macOS <code>/Library/Application Support/ClaudeCode/CLAUDE.md</code>, Linux <code>/etc/claude-code/CLAUDE.md</code>, Windows <code>C:\\Program Files\\ClaudeCode\\CLAUDE.md</code></td><td>everyone on managed machines</td><td>company standards, security policy</td></tr>
<tr><td>You</td><td><code>~/.claude/CLAUDE.md</code></td><td>only you, all projects</td><td>your preferences and habits</td></tr>
<tr><td>Project</td><td><code>./CLAUDE.md</code> or <code>./.claude/CLAUDE.md</code></td><td>the team, through git</td><td>commands, conventions, architecture</td></tr>
<tr><td>You in this project</td><td><code>./CLAUDE.local.md</code> (add to <code>.gitignore</code>)</td><td>only you</td><td>your local URLs, test accounts</td></tr>
</table></div>
<p>Look at the third column first, the one with &ldquo;Shared with&rdquo;. It decides almost everything. What is in <code>./CLAUDE.md</code> gets into git and thereby to all of your colleagues. So nothing personal belongs there, and certainly no password. What is in <code>~/.claude/CLAUDE.md</code> never leaves your computer.</p>
<p>But where does Claude look? It begins in the folder in which you have started it, and walks up from there, folder by folder. Everything that it finds on the way is read. The files are put together from the top to the bottom, so that the nearest comes last.</p>
<div class="viz" data-viz="flow" data-k="levels"></div>
<p>In the picture the four boxes on the left are the four places. They all lead into the same context. Step further, and you see the fifth file, on the right: a <code>CLAUDE.md</code> in a <b>subfolder</b>. It is not there at the start. It only comes along once Claude reads or changes a file in this subfolder.</p>
[[order]]
<p>This example shows it with real paths. Asha starts in <code>shop</code>. Four files are read at once: her own, then the one from the folder <code>work</code> above it, then that of the project, then her private note. If two of them contradict each other, there is no referee. Claude may follow either one. That is why it is worth keeping them free of contradictions, instead of hoping that the lowest wins.</p>
<p>The fifth, in <code>api/</code>, would only be ballast if she is working on the front page today. It waits.</p>
''', easy=True, files=['~/.claude/CLAUDE.md', './CLAUDE.md', './.claude/CLAUDE.md', './CLAUDE.local.md'], kw=['locations', 'load order', 'managed policy', 'user CLAUDE.md', 'CLAUDE.local.md', 'subdirectory']),
    part('put', '📥', 'What to put in, and what to leave out', '''
<h3>Packing the rucksack</h3>
<p>Before a long hike the rucksack is on the scales. Everybody who has walked with 18 kilos once lays everything out on the floor the next time and asks of each thing: will I miss this if it stays here? The second jumper, yes. The third book, no.</p>
<p>With a <code>CLAUDE.md</code> it is just the same. It is carried along with <b>every</b> request. Each line costs a little space and a little attention, all day long.</p>
<p class="key">Ask of every line: would Claude make a mistake if this were missing? If not, cut it, and stay under 200 lines.</p>
<div class="tw"><table class="jt"><tr><th>✅ Include</th><th>❌ Leave out</th></tr>
<tr><td>commands Claude cannot guess</td><td>anything Claude can work out by reading the code</td></tr>
<tr><td>style rules that differ from the usual</td><td>standard conventions Claude already knows</td></tr>
<tr><td>how to run tests, which runner you prefer</td><td>long API documentation (link to it instead)</td></tr>
<tr><td>branch names and pull request habits</td><td>information that changes every week</td></tr>
<tr><td>architecture decisions specific to you</td><td>tutorials and long explanations</td></tr>
<tr><td>environment quirks, required variables</td><td>a description of every file</td></tr>
<tr><td>gotchas that are not obvious</td><td>"write clean code" and other things that go without saying</td></tr>
</table></div>
<p>Read the table in pairs. On the left &ldquo;commands Claude cannot guess&rdquo;, on the right &ldquo;anything Claude can work out by reading the code&rdquo;. That your project is written in Python is something Claude sees at the first glance. That the tests here have to be started with <code>uv run</code> and not simply with <code>pytest</code> it cannot see, and it would get it wrong the first time.</p>
<p>The line about things that change every week is a trap that many fall into. &ldquo;We are currently working on the new checkout&rdquo; is true in October. In December it still says so, and now Claude believes something false. An outdated note is worse than none.</p>
<p>And the last one, &ldquo;write clean code&rdquo;, harms nobody. It simply does nothing. It is the third book in the rucksack.</p>
<div class="cl-put"><ul><li>Concrete and checkable lines: "Run <code>pytest</code> before committing", not "test your changes".</li>
<li>Headings and bullets, not long paragraphs.</li>
<li>Under <b>200 lines</b>. Longer files cost context on every request and are followed less well.</li>
<li>One line with <b>IMPORTANT</b> when Claude keeps skipping it. If everything is important, nothing stands out.</li></ul></div>
<p>Of these four points the first is the most useful one. Try it with your own sentences: could somebody check afterwards whether it was done? "Run <code>pytest</code> before committing&ldquo; can be checked. &rdquo;Be careful with the prices&ldquo; cannot. Write instead: &rdquo;Prices are whole numbers in paise."</p>
''', easy=True, files=['CLAUDE.md'], kw=['what to include', 'what to exclude', '200 lines', 'IMPORTANT', 'best practices']),
    part('examples', '🧾', 'Three real CLAUDE.md files', '''
<h3>Three sheets from three flats</h3>
<p>If you have never written such a sheet, it helps to look at other people&rsquo;s. Here are three. They are for a web shop, for a data team, and for somebody who does not program at all.</p>
<p class="key">A good file has four short sections: what this is, the commands, the rules that differ from the usual, and the traps.</p>
[[shop]]
<p>Begin with the last section, &ldquo;Gotchas&rdquo;. The word means small traps. "Product images must use <code>cdn_url()</code>, the CDN rejects direct file paths." You notice that somebody has lost an afternoon over this. Lines like this are pure gold, because each of them has already cost somebody something.</p>
<p>Then look at the line with <b>IMPORTANT</b>. It occurs exactly once in the whole file. That is why it works. And notice that it says not only what is forbidden but also what should be done instead: run <code>make codegen</code>.</p>
[[data]]
<p>The data team&rsquo;s file is about something quite different, namely about <b>what words mean</b>. &ldquo;Revenue is always net of returns and GST.&rdquo; &ldquo;Months follow the financial year starting 1 April.&rdquo; With these two lines you avoid the most unpleasant kind of mistake: a number that looks right, has been worked out cleanly, and means something else than the reader thinks.</p>
[[writer]]
<p>And the third belongs to somebody with a hiking blog. There is no command in it. There is a voice, there are units, and there is a small procedure with four steps. The fourth is the best: check the facts against my notes and <b>ask me</b> if something is missing. This one line stops an invented bus connection from ending up in a blog.</p>
<div class="tip">Notice what is missing: no explanation of how FastAPI or pandas work, no list of every file. Claude already knows those or can look.</div>
''', easy=True, files=['CLAUDE.md'], kw=['CLAUDE.md example', 'web app', 'data team', 'writer', 'template']),
    part('personal', '🙋', 'Your personal files: ~/.claude/CLAUDE.md and CLAUDE.local.md', '''
<h3>Your own shelf</h3>
<p>In a shared kitchen one person likes their coffee strong, and another is allergic to nuts. This does not belong on the cleaning rota. It belongs on your own shelf.</p>
<p>There are two such shelves, and they are easily confused. One goes with you everywhere. The other stands in only one kitchen.</p>
<p class="key"><code>~/.claude/CLAUDE.md</code> holds your habits for all projects, and <code>CLAUDE.local.md</code> holds your private notes for one project.</p>
[[user]]
<p>Asha works on Windows. If this were in the project file, her colleague on a Mac would get PowerShell commands from tomorrow on. In her own file it is right, and it applies in every project that she opens. The line about git also says something about her: she wants to <b>understand</b> before something is rewritten. Somebody else may not need this.</p>
[[local]]
<p>The second file is only for this one project. Her test shop runs at port 4100, because something else is already running on 3000. That is of interest to nobody but her, and only here.</p>
<p>Add <code>CLAUDE.local.md</code> to the <code>.gitignore</code>. This is a list of files that git should ignore. Otherwise you will at some point send your private notes to everybody, and that usually happens on a Friday.</p>
<p>A tip for people who are new to a team: write down your questions there. What you have to look up twice in the first week often belongs in the team file after a month, because the next newcomer will have the same question.</p>
''', easy=True, files=['~/.claude/CLAUDE.md', 'CLAUDE.local.md', '.gitignore'], kw=['user CLAUDE.md', 'CLAUDE.local.md', 'personal preferences', 'gitignore']),
    part('imports', '🔗', 'Split a long file with @ imports', '''
<h3>&ldquo;See the enclosed sheet&rdquo;</h3>
<p>A letter from an insurance company sometimes says: &ldquo;Please note the enclosed sheet.&rdquo; The sheet itself is not in the letter, but it is in the envelope, and you are supposed to read it.</p>
<p>In a <code>CLAUDE.md</code> an <code>@</code> before a file name does precisely that. The other file is fetched and inserted at the start.</p>
<p class="key"><code>@path/to/file</code> pulls another file in at launch. It helps you to keep order, but it does not save any space.</p>
[[imports]]
<p>There are three little things to learn in this example. In the first line there is a note for people, between <code>&lt;!--</code> and <code>--&gt;</code>. Claude does not get to see it, so it costs nothing. In the middle two files are fetched. And in the last line there is a path in <b>backticks</b>, those small slanted strokes. Because of them it is only mentioned and not fetched.</p>
<p>An imported file may import others itself, but only up to four steps deep. This is a safeguard, because otherwise two files that refer to each other would go round in circles for ever.</p>
<div class="warn">Imports help you organise, but they do not save context: imported files load at launch too. To load something only for certain files, use a path rule (chapter 6). To load it only for a task, use a skill (chapter 7).</div>
<p>This is the misunderstanding that you see most often. Somebody has a file with 900 lines, splits it up into six files with an <code>@</code> each and believes that it is now lighter. It is not. All six are in the envelope. It has merely become tidier. Things become lighter only if something <b>stays at home</b> until it is needed, and for that there are rules with paths and skills, the next two chapters.</p>
<p>If a project wants to fetch a file from <b>outside</b> its own folder, Claude Code asks you once. That makes sense, because you may have got the project from somebody else, and nobody should be able to read your private files with a line in a text.</p>
''', files=['CLAUDE.md'], kw=['@ imports', 'import', 'four hops', 'HTML comments', 'backticks']),
    part('agentsmd', '🤝', 'AGENTS.md and other tools', '''
<h3>A sign in two languages</h3>
<p>At some holiday resorts the sign on the beach is in English only. That is enough for most people. If a second one were put up in German, somebody would have to change both of them each time, and in the third year they would no longer match.</p>
<p>There are other coding tools besides Claude Code, and many have agreed on a file by the name of <code>AGENTS.md</code>. Perhaps your project already has one. Then you do not need to write everything again.</p>
<p class="key">Claude Code reads <code>AGENTS.md</code> when there is no <code>CLAUDE.md</code> in your folder or above it. If you need both, import one from the other.</p>
<p>The order is important here. As soon as there is a <code>CLAUDE.md</code> or a <code>CLAUDE.local.md</code>, only this one counts, and the <code>AGENTS.md</code> is passed over. This surprises people. They create a tiny private note, and suddenly Claude no longer knows the rules of the team.</p>
<p>The solution is one line:</p>
[[agents-md]]
<p>First everything is taken over that applies to all tools. Then comes what applies only to Claude Code, here the wish for plan mode with the billing code. There is still only <b>one</b> place where the shared rules are maintained.</p>
<p>You can also change the behaviour: type <code>/config</code> and look for <b>Project instructions</b>. There you can say that both files should always be read.</p>
<div class="cl-name">If someone tells you to write an "agents.md" to create Claude Code helpers, that is a different thing. Subagents live in <code>.claude/agents/&lt;name&gt;.md</code> (chapter 9). <code>AGENTS.md</code> at the project root is only shared project instructions.</div>
''', files=['AGENTS.md', 'CLAUDE.md'], kw=['AGENTS.md', 'other tools', 'project instructions setting']),
    part('auto', '🧠', 'Auto memory: notes Claude writes for itself', '''
<h3>The regular guest in the café</h3>
<p>In the first week you order: &ldquo;A coffee, with oat milk, please, and no sugar.&rdquo; In the third week the person behind the counter says: &ldquo;The usual?&rdquo; Nobody has given them a sheet. They noticed it, because you said the same thing several times.</p>
<p>Claude Code can do that as well. When you correct it or tell it something about yourself, it sometimes writes a note. The next time it knows.</p>
<p class="key">You write <code>CLAUDE.md</code>, and Claude writes auto memory. Read it with <code>/memory</code> now and then, and correct or delete what is wrong.</p>
<div class="vs"><div><b>📘 CLAUDE.md</b>Written by you. Instructions and rules. Shared with the team if committed.</div><div><b>🧠 Auto memory</b>Written by Claude. Your preferences, corrections, project facts it cannot read from code. Stays on your machine.</div></div>
<p>Both are only text files. But they have different authors, and therefore you should treat them differently. What <b>you</b> have written you have thought about. What Claude has noted is its interpretation of something that you have said. Mostly it is right. Sometimes it has made a general rule out of an exception.</p>
[[memory-dir]]
<p>You see an index and beneath it one small file per fact. The index is read at each start, but only its first 200 lines or 25 KB. The small files are opened when they matter. That is the noticeboard from chapter 3 again: a table of contents on the wall and the folders in the cupboard.</p>
<ul><li>Memories have four types: <code>user</code>, <code>feedback</code>, <code>project</code> and <code>reference</code>.</li>
<li>Only the first 200 lines or 25KB of <code>MEMORY.md</code> load each session. Topic files are read when needed.</li>
<li>Turn it off with the toggle in <code>/memory</code>, with <code>"autoMemoryEnabled": false</code> in settings, or with <code>CLAUDE_CODE_DISABLE_AUTO_MEMORY=1</code>.</li></ul>
<p>Have a look at the four types. <code>user</code> is about you, <code>feedback</code> about how you want something done, <code>project</code> about things that you cannot read in the code, for example a date. <code>reference</code> says where something can be found.</p>
<p>If you want something to be remembered, just say so: &ldquo;Remember that I use PowerShell.&rdquo; If it should apply to the whole team, say: &ldquo;Add this to CLAUDE.md.&rdquo; The first goes into the notebook, the second onto the noticeboard.</p>
''', easy=True, files=['~/.claude/projects/<project>/memory/MEMORY.md'], kw=['auto memory', 'MEMORY.md', 'autoMemoryEnabled', 'memory types']),
    part('workflow', '🔁', 'Create, check and improve it', '''
<h3>The garden and the calendar</h3>
<p>Nobody lays out a garden and is then finished. In spring one plants, in summer one waters, and in autumn one pulls out what has not done well. The pulling out is the part that people like to forget.</p>
<p>With a <code>CLAUDE.md</code> most teams are good at planting.</p>
<p class="key">Let <code>/init</code> write the first draft, cut half of it, add your own traps, and prune it regularly.</p>
[[init]]
<ol class="steps"><li>Run <code>/init</code> for a first draft.</li>
<li>Delete lines Claude could work out by itself.</li>
<li>Add the commands, rules and gotchas only your team knows.</li>
<li>Run <code>/context all</code> to confirm it loaded.</li>
<li>When Claude gets something wrong twice, add one line. When a line stops mattering, remove it.</li></ol>
<p>The second step feels wrong, because Claude has just written the draft. But a good part of it can be found by anybody in the files themselves. Cut it. What remains is little, and then you add what only you know. In the end the file should contain more of you than of the machine.</p>
[[audit]]
<p>This command is the autumn gardener. It looks for lines that contradict each other, for files that no longer exist, and for instructions that were written for older models. It only makes suggestions. You decide.</p>
<div class="scenario"><b>🏢 Real scenario: a growing file</b>A team's <code>CLAUDE.md</code> grew to 600 lines and Claude started ignoring rules. They kept the 120 lines everyone needs, moved database rules to <code>.claude/rules/database.md</code> with a path filter, and turned the release checklist into a skill. Claude followed the rules again.</div>
<p>The team in this story has not thrown anything away. It has asked of each line <b>when</b> it is needed. Always, then it stays. Only with the database, then into a rule with a path. Only at a release, then into a skill. From 600 lines 120 remained, and nothing is missing.</p>
<h3>A second example: the choir library of Ystad</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A choir near Ystad in Sweden has 1,300 pieces of sheet music as files. Karin, who looks after them, uses Claude Code to sort them, to make programmes for concerts and to write to the 45 singers.</p>
<p>In September she starts without a sheet. On Monday she explains that &ldquo;SATB&rdquo; means the four voices soprano, alto, tenor and bass. On Thursday she explains it again. In the second week Claude names a file <code>Ave_Maria_2.pdf</code>, and she explains that the composer always comes first here. The next day she explains it again. &ldquo;I&rsquo;m like a cuckoo clock,&rdquo; she says to her husband Nils.</p>
<p>&ldquo;Write it on a sheet,&rdquo; he says. &ldquo;Everything that you have said twice.&rdquo;</p>
<p>It turns out to be nine lines. File names begin with the composer. SATB means so and so. Pieces that are not free of rights are in the folder <code>licensed</code> and must never be sent out. Rehearsal is on Tuesday. The concert programme has to fit on one page.</p>
<p>It works so well that in October she becomes keen. She adds the history of the choir, the names of all the singers and their voices, tips on breathing, a list of the last twenty concerts. In November the file has 480 lines. And then Claude sends her a programme with two pages.</p>
<p>&ldquo;But it says one page,&rdquo; she says. Nils scrolls. &ldquo;It does. In line 311, between the breathing and the summer party in 2017.&rdquo;</p>
<p>They sit down with a pencil. The history goes out, Claude can read it in the old programmes. The list of singers becomes a file of its own, <code>singers.csv</code>, and in the sheet there is only where it lies. The procedure for a concert programme, eight steps, becomes a skill. The breathing goes out altogether. &ldquo;I don&rsquo;t know why that was in there,&rdquo; says Karin.</p>
<p>22 lines are left. At one point she considers for a long time. The sentence about the licensed pieces is only a request, and a mistake would be expensive. She asks in chapter 8 how one makes a lock.</p>
<p>At the Christmas concert the programme fits on one page.</p>
<h3>A wrong belief: the more I write in it, the better it knows my project</h3>
<p>It is the other way round. Each additional line makes all the other lines a little fainter. A file with 40 good lines is followed better than one with 400, in which these 40 are hidden. If a rule is ignored, the first thought should not be to write it in capital letters. It should be to ask what can go.</p>
<h3>What you should take with you</h3>
<p><code>CLAUDE.md</code> is the sheet on the kitchen table for a guest who comes anew every morning. Put on it what one cannot know and cannot see: commands, meanings of words, traps. The team file is shared, your own is not. An <code>@</code> fetches other files but does not make anything lighter. Claude keeps a notebook of its own that you should look at from time to time. And it is guidance, not a lock.</p>
<p>Something for today: think back to your last three conversations with Claude. What did you have to say twice? Write exactly this in a file, one line each, and begin with that.</p>
''', easy=True, files=['CLAUDE.md'], kw=['/init', '/memory', '/context', '/doctor prompt-audit', 'maintain']),
]

DG = {
    'levels': {'t': 'Four levels, joined into one set of instructions', 'w': 900, 'h': 300,
               'n': [['org', 20, 20, 250, 52, 'managed CLAUDE.md', {'c': 3, 'sub': 'set by IT', 'i': 'Company wide policy. Cannot be excluded by users.'}],
                     ['usr', 20, 88, 250, 52, '~/.claude/CLAUDE.md', {'c': 2, 'sub': 'you, every project', 'i': 'Your personal preferences.'}],
                     ['prj', 20, 156, 250, 52, './CLAUDE.md', {'c': 0, 'sub': 'the team, via git', 'i': 'Commands, conventions and gotchas for this project.'}],
                     ['loc', 20, 224, 250, 52, './CLAUDE.local.md', {'c': 5, 'sub': 'you, this project', 'i': 'Private notes. Read after CLAUDE.md in the same folder.'}],
                     ['ctx', 400, 110, 200, 70, 'context at launch', {'c': 1, 'sh': 'pill'}],
                     ['sub', 680, 40, 200, 56, 'src/api/CLAUDE.md', {'c': 4, 'sub': 'loads on demand', 'i': 'Joins the context when Claude reads or edits a file in src/api/.'}],
                     ['cl', 680, 160, 200, 56, 'Claude', {'c': 1, 'sh': 'pill'}]],
               'e': [['org', 'ctx'], ['usr', 'ctx'], ['prj', 'ctx'], ['loc', 'ctx'], ['ctx', 'cl'], ['sub', 'cl', {'t': 'later'}]],
               'st': [[['org', 'usr', 'org>ctx', 'usr>ctx'], 'Broad files come first: your organisation, then you.'],
                      [['prj', 'loc', 'prj>ctx', 'loc>ctx'], 'Then the project file and your private local notes.'],
                      [['ctx', 'cl', 'ctx>cl'], 'All of them are joined, not overridden. The closest instructions are read last.'],
                      [['sub', 'sub>cl'], 'Subfolder files arrive only when Claude works in that folder.']]},
}

INFO = {'title': 'CLAUDE.md: the note Claude reads first', 'panels': [
    panel([['e', '📘'], ['t', 'commands, rules, gotchas', {'b': 1}]], 'What goes in', 'What you would explain again and again.', 'Not what Claude can read from the code.'),
    panel([['e', '📍'], ['t', '~/.claude, project, local', {'b': 1}]], 'Where it lives', 'Personal, team or private.', 'Folders above load at launch, subfolders on demand.'),
    panel([['e', '✂️'], ['t', '< 200 lines', {'b': 1}]], 'Keep it short', 'Long files are followed less.', 'Move topics to rules and tasks to skills.'),
    panel([['e', '🧠'], ['t', 'MEMORY.md', {'b': 1}]], 'Auto memory', 'Claude keeps its own notes.', 'You can read, edit or turn it off.')],
    'remember': 'Would removing this line cause a mistake? If not, cut it.'}

REAL = [
    ['🛒', 'An e-commerce team', 'Adds "prices are paise integers, format only in the UI" to CLAUDE.md after Claude rounded prices twice. The bug never returns.'],
    ['📈', 'A data analyst', 'Keeps the financial year rule in CLAUDE.md, so every report counts April as month one without being told.'],
    ['✍️', 'A blogger', 'Uses a CLAUDE.md in a folder of posts so Claude always writes in the same voice and file format.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter shows exactly what goes in CLAUDE.md, where each file lives, how imports work, and how auto memory helps.',
        'यह अध्याय बताता है CLAUDE.md में क्या लिखें, files कहाँ रहती हैं, imports और auto memory कैसे काम करते हैं।',
        'ಈ ಅಧ್ಯಾಯ CLAUDE.md ನಲ್ಲಿ ಏನು ಬರೆಯಬೇಕು, files ಎಲ್ಲಿವೆ, imports ಮತ್ತು auto memory ತೋರಿಸುತ್ತದೆ.',
        'ଏହି ଅଧ୍ୟାୟ CLAUDE.md ରେ କଣ ଲେଖିବେ, files କେଉଁଠି, imports ଓ auto memory ଦେଖାଏ।',
        'يوضح هذا الفصل ما يوضع في CLAUDE.md وأين تعيش الملفات وكيف تعمل الاستيرادات والذاكرة التلقائية.',
        'Dieses Kapitel zeigt, was in CLAUDE.md gehört, wo die Dateien liegen und wie Importe und Auto-Memory funktionieren.'),
    say('what', 'Purpose', 'CLAUDE.md holds instructions Claude reads every session. It is guidance, not enforcement.',
        'CLAUDE.md में वे निर्देश हैं जो Claude हर session में पढ़ता है। यह मार्गदर्शन है, लागू नियम नहीं।',
        'CLAUDE.md ಪ್ರತಿ session ನಲ್ಲಿ ಓದುವ ಸೂಚನೆಗಳು. ಇದು ಮಾರ್ಗದರ್ಶನ, ಕಡ್ಡಾಯ ಅಲ್ಲ.',
        'CLAUDE.md ପ୍ରତି session ରେ ପଢାଯାଉଥିବା ନିର୍ଦ୍ଦେଶ। ଏହା ମାର୍ଗଦର୍ଶନ, ବାଧ୍ୟତାମୂଳକ ନୁହେଁ।',
        'CLAUDE.md يحمل تعليمات يقرأها Claude في كل جلسة. إنها إرشاد وليست فرضًا.',
        'CLAUDE.md enthält Anweisungen für jede Sitzung. Es ist Anleitung, kein Zwang.'),
    say('where', 'Locations', 'Use the home dot claude file for you, the project file for the team, and CLAUDE dot local for private notes. Folders above load at start.',
        'अपने लिए ~/.claude, टीम के लिए project file, निजी नोट्स के लिए CLAUDE.local.md।',
        'ನಿಮಗೆ ~/.claude, ತಂಡಕ್ಕೆ project file, ಖಾಸಗಿ ಟಿಪ್ಪಣಿಗೆ CLAUDE.local.md.',
        'ନିଜ ପାଇଁ ~/.claude, ଦଳ ପାଇଁ project file, ବ୍ୟକ୍ତିଗତ ପାଇଁ CLAUDE.local.md.',
        'ملف ~/.claude لك وملف المشروع للفريق وCLAUDE.local.md لملاحظاتك الخاصة.',
        '~/.claude für dich, die Projektdatei fürs Team und CLAUDE.local.md für private Notizen.'),
    say('put', 'What to include', 'Include commands, unusual style rules, test steps and gotchas. Leave out what Claude can read from code. Stay under 200 lines.',
        'Commands, खास नियम, test steps और gotchas रखें। 200 lines से कम रखें।',
        'Commands, ವಿಶೇಷ ನಿಯಮ, test steps ಮತ್ತು gotchas ಸೇರಿಸಿ. 200 lines ಒಳಗೆ.',
        'Commands, ବିଶେଷ ନିୟମ, test steps ଓ gotchas ରଖନ୍ତୁ। 200 lines ତଳେ।',
        'ضمّن الأوامر وقواعد الأسلوب الخاصة وخطوات الاختبار والمزالق. أقل من 200 سطر.',
        'Befehle, besondere Stilregeln, Testschritte und Fallstricke. Unter 200 Zeilen bleiben.'),
    say('examples', 'Examples', 'Three short files: a web shop, a data team and a blogger. Each says only what its reader needs.',
        'तीन छोटी files: web shop, data team और blogger।',
        'ಮೂರು ಚಿಕ್ಕ files: web shop, data team ಮತ್ತು blogger.',
        'ତିନୋଟି ଛୋଟ files: web shop, data team ଓ blogger.',
        'ثلاثة ملفات قصيرة لمتجر وفريق بيانات ومدوّن.',
        'Drei kurze Dateien: ein Webshop, ein Datenteam und ein Blogger.'),
    say('personal', 'Personal files', 'Put your own habits in the home file and your local setup in CLAUDE dot local dot md, which you keep out of git.',
        'अपनी आदतें home file में और local setup CLAUDE.local.md में रखें।',
        'ನಿಮ್ಮ ಅಭ್ಯಾಸ home file ನಲ್ಲಿ, local setup CLAUDE.local.md ನಲ್ಲಿ.',
        'ନିଜ ଅଭ୍ୟାସ home file ରେ, local setup CLAUDE.local.md ରେ।',
        'ضع عاداتك في الملف الرئيسي وإعدادك المحلي في CLAUDE.local.md خارج git.',
        'Eigene Gewohnheiten in die Home-Datei, lokales Setup in CLAUDE.local.md außerhalb von git.'),
    say('imports', 'Imports', 'At sign path imports another file, relative to the importing file, up to four hops. Imports organise but do not save context.',
        '@path दूसरी file जोड़ता है, चार स्तर तक। यह context नहीं बचाता।',
        '@path ಇನ್ನೊಂದು file ಸೇರಿಸುತ್ತದೆ, ನಾಲ್ಕು ಹಂತಗಳವರೆಗೆ.',
        '@path ଅନ୍ୟ file ଯୋଡେ, ଚାରି ସ୍ତର ପର୍ଯ୍ୟନ୍ତ।',
        '@path يستورد ملفًا آخر حتى أربع قفزات، لكنه لا يوفّر السياق.',
        '@Pfad importiert eine Datei, bis zu vier Ebenen tief, spart aber keinen Kontext.'),
    say('agentsmd', 'AGENTS.md', 'Claude Code reads AGENTS.md only when there is no CLAUDE.md. To use both, import AGENTS.md from CLAUDE.md.',
        'CLAUDE.md न होने पर ही Claude Code AGENTS.md पढ़ता है।',
        'CLAUDE.md ಇಲ್ಲದಿದ್ದಾಗ ಮಾತ್ರ AGENTS.md ಓದುತ್ತದೆ.',
        'CLAUDE.md ନଥିଲେ ହିଁ AGENTS.md ପଢେ।',
        'يقرأ Claude Code ملف AGENTS.md فقط عند غياب CLAUDE.md.',
        'Claude Code liest AGENTS.md nur, wenn es keine CLAUDE.md gibt.'),
    say('auto', 'Auto memory', 'Claude writes its own notes in a memory folder. The first 200 lines of MEMORY dot md load each session. You can edit or turn it off.',
        'Claude अपनी notes memory folder में लिखता है। MEMORY.md की पहली 200 lines हर session में लोड होती हैं।',
        'Claude ತನ್ನ notes memory folder ನಲ್ಲಿ ಬರೆಯುತ್ತದೆ. MEMORY.md ಮೊದಲ 200 lines ಲೋಡ್.',
        'Claude ନିଜ notes memory folder ରେ ଲେଖେ। MEMORY.md ର ପ୍ରଥମ 200 lines ଲୋଡ୍।',
        'يكتب Claude ملاحظاته في مجلد الذاكرة. تُحمّل أول 200 سطر من MEMORY.md.',
        'Claude schreibt eigene Notizen. Die ersten 200 Zeilen von MEMORY.md werden geladen.'),
    say('workflow', 'Workflow', 'Run slash init, prune it, add what only your team knows, check with slash context, and audit with doctor prompt audit.',
        '/init चलाएं, छांटें, टीम की जानकारी जोड़ें, /context से जांचें।',
        '/init ಓಡಿಸಿ, ಕತ್ತರಿಸಿ, ತಂಡದ ಮಾಹಿತಿ ಸೇರಿಸಿ, /context ನಿಂದ ಪರಿಶೀಲಿಸಿ.',
        '/init ଚଲାନ୍ତୁ, କାଟନ୍ତୁ, ଦଳର ତଥ୍ୟ ଯୋଡନ୍ତୁ, /context ରେ ଯାଞ୍ଚ କରନ୍ତୁ।',
        'شغّل /init ثم شذّبه وأضف ما يعرفه فريقك وتحقق بـ /context.',
        '/init ausführen, kürzen, Teamwissen ergänzen, mit /context prüfen.'),
    say('practice', 'Practice', 'Practise sorting lines into include or leave out, checking file length and finding imports.',
        'Lines छांटने, लंबाई जांचने और imports ढूंढने का अभ्यास।',
        'Lines ವಿಂಗಡಿಸುವ, ಉದ್ದ ಪರಿಶೀಲಿಸುವ ಮತ್ತು imports ಹುಡುಕುವ ಅಭ್ಯಾಸ.',
        'Lines ବାଛିବା, ଲମ୍ବ ଯାଞ୍ଚ ଓ imports ଖୋଜିବାର ଅଭ୍ୟାସ।',
        'تدرّب على فرز الأسطر وفحص الطول وإيجاد الاستيرادات.',
        'Übe Zeilen zu sortieren, Länge zu prüfen und Importe zu finden.'),
]

QUIZ = [
    quiz('e', 'When does Claude Code read the project CLAUDE.md?', ['At the start of every session', 'Only when you type /init', 'Once a week', 'Never'], 0, 'Every time.', 'It is loaded at launch into every session in that folder.'),
    quiz('e', 'Where do personal preferences for all your projects go?', ['~/.claude/CLAUDE.md', './CLAUDE.md', '.mcp.json', 'README.md'], 0, 'Your home folder.', 'The user file applies to every project and is only yours.'),
    quiz('e', 'Which file should be in .gitignore?', ['CLAUDE.local.md', 'CLAUDE.md', '.claude/settings.json', 'AGENTS.md'], 0, 'Private.', 'CLAUDE.local.md holds your personal notes for one project.'),
    quiz('m', 'Which line belongs in CLAUDE.md?', ['Run mypy app before committing', 'Write clean code', 'Python has lists', 'app/ has many files'], 0, 'Concrete and project specific.', 'The others are obvious or can be read from the code.'),
    quiz('m', 'What is the target length for a CLAUDE.md file?', ['Under 200 lines', 'Over 1,000 lines', 'Exactly 50 lines', 'No limit, longer is better'], 0, 'Short is followed better.', 'Longer files cost more context and reduce adherence.'),
    quiz('m', 'A CLAUDE.md sits in src/api/. When does it load?', ['When Claude reads or edits a file in src/api/', 'At launch', 'Never', 'Only with /memory'], 0, 'Subfolder.', 'Subfolder files load on demand.'),
    quiz('h', 'How deep can @ imports nest?', ['Four hops', 'One hop', 'Ten hops', 'Unlimited'], 0, 'A small number.', 'Imported files can import others up to four hops.'),
    quiz('h', 'The repo has AGENTS.md and CLAUDE.md. What does Claude read by default?', ['Only the CLAUDE.md files', 'Only AGENTS.md', 'Both', 'Neither'], 0, 'CLAUDE.md wins.', 'AGENTS.md is read only when no CLAUDE.md is present, unless you import it or change the setting.'),
    quiz('x', 'Claude keeps ignoring a rule in a 700 line CLAUDE.md. Best fix?', ['Shorten the file and move topics to rules and skills', 'Add IMPORTANT to every line', 'Repeat the rule ten times', 'Switch to a smaller model'], 0, 'The rule is getting lost.', 'Shorter files are followed better. Emphasis on everything stands out nowhere.'),
    quiz('x', 'Which must be enforced every time, with no exceptions?', ['Use a PreToolUse hook', 'Write it in CLAUDE.md in capitals', 'Put it in auto memory', 'Add it to README'], 0, 'Guidance versus enforcement.', 'CLAUDE.md is context. Hooks run code that can block an action.'),
]

CALC = [
    calc('e', 'A CLAUDE.md has 150 lines and imports a 70 line file. How many lines load at launch?', '220', 'Imports load too.', ['<span class="eq">150 + 70 = 220</span>']),
    calc('e', 'How many lines of MEMORY.md load at most?', '200', 'Or 25KB.', ['The first 200 lines or 25KB, whichever comes first.']),
    calc('m', 'In the imports example, docs/git.md also imports RELEASE.md. How many files load in total?', '4', 'Count each file once.', ['CLAUDE.md, README.md, docs/git.md and RELEASE.md. The old notes in backticks are skipped.']),
    calc('m', 'Running Claude in /home/asha/work/shop, how many files load at launch in the load order example?', '4', 'Count the rows before "Later".', ['user file, work, shop and shop local.']),
    calc('h', 'A 600 line CLAUDE.md costs 9,000 tokens. You cut it to 120 lines. About how many tokens now, assuming the same tokens per line?', '1800', 'Tokens per line first.', ['<span class="eq">9,000 ÷ 600 = 15 per line</span>', '<span class="eq">120 × 15 = 1,800</span>'], alt=['1,800']),
    calc('x', 'That saving applies to each of 50 requests a day. How many tokens saved per day?', '360000', 'Saving per request times requests.', ['<span class="eq">9,000 − 1,800 = 7,200</span>', '<span class="eq">7,200 × 50 = 360,000</span>'], alt=['360,000']),
]

EX = []

T = {
    'slug': 'claude-md', 'title': 'CLAUDE.md and Memory: What Goes Where', 'short': 'CLAUDE.md and memory', 'emoji': '📘', 'module': MODULE, 'minutes': 17,
    'lead': 'Exactly what to put in CLAUDE.md and what to leave out, the four places it can live and the order they load in, @ imports, CLAUDE.local.md, AGENTS.md, auto memory, and how to create and maintain it with /init, /memory and a prompt audit.',
    'plain': 'CLAUDE.md is a note you leave for Claude in your project folder. Claude reads it every time it starts, so it already knows your rules and shortcuts.',
    'desc': 'CLAUDE.md explained: locations, load order, what to include and exclude, real examples, imports, CLAUDE.local.md, AGENTS.md, auto memory and MEMORY.md, /init and /memory.',
    'summary': 'What CLAUDE.md is for and why it is guidance not enforcement, managed, user, project and local locations with the real load order, Anthropic\'s include and exclude table, three ready to copy CLAUDE.md files, personal files, @ imports run through a model of the loader, AGENTS.md rules, auto memory with MEMORY.md and memory types, and a workflow with /init, /context and /doctor prompt-audit.',
    'keywords': ['CLAUDE.md', 'CLAUDE.local.md', '~/.claude/CLAUDE.md', 'memory', 'auto memory', 'MEMORY.md', '@ import', 'AGENTS.md', '/init', '/memory', 'load order', 'what to include'],
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
