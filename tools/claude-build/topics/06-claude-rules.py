# Chapter 6: rules. The .claude/rules/ folder, the paths field, glob patterns, real rule files, user rules, symlinks, and choosing rules versus CLAUDE.md and skills.
from ckit import part, show, md, cli, say, quiz, calc, panel, shots
import qadev

MODULE = ('🛠️', 'Claude Code and its files', 'claude-code-files', 'Claude Code step by step, and exactly what goes in CLAUDE.md, rules, skills, settings, hooks, agents and MCP files.')


RULES = {
    '.claude/rules/code-style.md': '''
# Code style
- Type hints on every function. `mypy --strict` must pass.
- Name files in snake_case: `order_summary.py`.
- Prefer small pure functions. Keep side effects at the edges.
''',
    '.claude/rules/security.md': '''
# Security
- Never log full card numbers, OTPs or passwords.
- Read secrets from environment variables, never from source files.
''',
    '.claude/rules/backend/api.md': '''
---
paths:
  - "app/api/**/*.py"
---

# API rules
- Validate every request body with the Pydantic models in `app/api/schemas/`.
- Errors use the shape `{ error: { code, message } }` with a 4xx or 5xx status.
- Every new endpoint gets an entry in `docs/openapi.yaml`.
''',
    '.claude/rules/testing.md': '''
---
paths:
  - "tests/**/test_*.py"
  - "app/**/test_*.py"
---

# Testing rules
- Use pytest. One test file per module, plain English test names.
- No real network calls. Use the fakes in `tests/fakes/`.
- Run only the changed file: `pytest <file> -q`.
''',
    '.claude/rules/content/blog.md': '''
---
paths:
  - "content/**/*.md"
---

# Blog writing rules
- Title under 60 characters. One H1 only.
- Every post ends with a call to action linking to /shop.
- Prices in rupees as "Rs 499", never "INR 499".
''',
}

CODES = {
    'tree': show('''
your-project/
├── CLAUDE.md                    <- short: commands and the big picture
└── .claude/
    └── rules/
        ├── code-style.md        <- no paths: loads every session
        ├── security.md          <- no paths: loads every session
        ├── testing.md           <- paths: tests only
        ├── backend/
        │   └── api.md           <- paths: app/api only
        └── content/
            └── blog.md          <- paths: blog posts only
''', 'A project with rules', lang='text', note='📂 Folder layout'),
    'style': md(RULES['.claude/rules/code-style.md'], '.claude/rules/code-style.md (no paths, always loaded)'),
    'api': md(RULES['.claude/rules/backend/api.md'], '.claude/rules/backend/api.md (loaded for API files)'),
    'testing': md(RULES['.claude/rules/testing.md'], '.claude/rules/testing.md (loaded for test files)'),
    'blog': md(RULES['.claude/rules/content/blog.md'], '.claude/rules/content/blog.md (for a content team)'),
    'contracts': md('''
---
paths: "contracts/**/*.docx, contracts/**/*.pdf"
---

# Contract review rules
- Flag any clause with unlimited liability or auto renewal longer than 12 months.
- Quote the exact clause number for every point you raise.
- Our standard payment term is 30 days. Flag anything longer.
''', '.claude/rules/contracts.md (comma separated paths, for a legal team)'),
    'user-rules': show('''
~/.claude/rules/
├── preferences.md     # "Answer with the command first, then one line of explanation"
└── git.md             # "Never force push. Explain any rebase before running it."
''', 'Personal rules for every project', lang='text', note='📂 Your home folder'),
    'symlink': cli('''
# keep company rules in one folder and link them into each project
ln -s ~/company-standards/security.md .claude/rules/security.md
ln -s ~/shared-claude-rules .claude/rules/shared
''', 'Share rules between projects with symlinks', result='The first session asks you once to approve rules linked from outside the project. After approval, linked rules without paths load. Rules in ~/.claude/rules/ need no approval.'),
    'debug': cli('''
/context all      # rules that loaded appear in the memory files list
/memory           # open and edit rule files
claude --debug    # shows a YAML parse error if a rule's frontmatter is broken
''', 'Check that your rules load', result='A rule whose frontmatter does not parse is loaded as if it had no paths, so it loads every session. --debug shows why.'),
    'qa-tree': show('''
shop-app/
├── CLAUDE.md
├── .claude/rules/
│   ├── qa/
│   │   ├── test-design.md     <- paths: tests/**/*.py, testcases/**/*.md
│   │   ├── api-tests.md       <- paths: tests/api/**/*.py
│   │   ├── ui-tests.md        <- paths: tests/ui/**/*.py
│   │   └── bug-reports.md     <- paths: bugs/**/*.md
│   └── dev/
│       ├── python.md          <- no paths: every session
│       ├── db-migrations.md   <- paths: migrations/**, app/models/**
│       └── pull-requests.md   <- no paths: every session
├── app/  migrations/  bugs/  testcases/
└── tests/  api/  ui/  smoke/
''', 'One repo, rules for testers and developers', lang='text', note='📂 Folder layout'),
    'qa-design': md(qadev.QA_RULES['.claude/rules/qa/test-design.md'], '.claude/rules/qa/test-design.md'),
    'qa-api': md(qadev.QA_RULES['.claude/rules/qa/api-tests.md'], '.claude/rules/qa/api-tests.md'),
    'qa-ui': md(qadev.QA_RULES['.claude/rules/qa/ui-tests.md'], '.claude/rules/qa/ui-tests.md'),
    'qa-bugs': md(qadev.QA_RULES['.claude/rules/qa/bug-reports.md'], '.claude/rules/qa/bug-reports.md'),
    'dev-python': md(qadev.DEV_RULES['.claude/rules/dev/python.md'], '.claude/rules/dev/python.md (no paths, always loaded)'),
    'dev-db': md(qadev.DEV_RULES['.claude/rules/dev/db-migrations.md'], '.claude/rules/dev/db-migrations.md'),
    'dev-pr': md(qadev.DEV_RULES['.claude/rules/dev/pull-requests.md'], '.claude/rules/dev/pull-requests.md (no paths, always loaded)'),
}

PARTS = [
    part('name', '🔎', 'First, the name: there is no rules.md', '''
<h3>The street that does not exist</h3>
<p>Somebody gives you directions: &ldquo;Then you turn into Station Road.&rdquo; You walk up and down three times. There is no Station Road. There is a <b>Station Square</b> and an <b>Old Station Lane</b>, and the person has mixed them up. They meant well. You have still lost half an hour.</p>
<p>On the internet there are many instructions that say: "Write your rules in the file <code>rules.md</code>." So people create this file, write good sentences in it, and Claude keeps to none of them. They conclude that Claude does not listen. In truth it has never seen the file.</p>
<p class="key">There is no file called <code>rules.md</code>. Claude Code reads a folder of small files, <code>.claude/rules/</code>, with one topic in each.</p>
<div class="vs"><div><b>❌ Not a Claude Code file</b><code>rules.md</code> at the project root does nothing on its own.</div>
<div><b>✅ What really exists</b><code>.claude/rules/*.md</code> in the project and <code>~/.claude/rules/*.md</code> for you. Any number of Markdown files, one topic each.</div></div>
<p>Note the asterisk in <code>.claude/rules/*.md</code>. It stands for &ldquo;any name&rdquo;. You can call your files what you like, as long as they are in this folder and end in <code>.md</code>. So a file <code>rules.md</code> <b>inside</b> the folder would even work. But then you would have one large file again, and the good idea would be gone.</p>
<p>What is this good idea? In the last chapter the subject was the sheet on the kitchen table. It becomes worse as it gets longer. The rules folder is the answer to that: instead of one long sheet, many short ones, and each hangs where it is needed.</p>
<div class="cl-name">Other tools have their own rule files, such as a <code>.cursorrules</code> file. Those are not read by Claude Code either. To reuse one, copy its contents into a file in <code>.claude/rules/</code> or import it from <code>CLAUDE.md</code> with <code>@</code>.</div>
''', easy=True, files=['.claude/rules/', '~/.claude/rules/'], kw=['rules.md', 'name check', '.claude/rules', 'cursorrules']),
    part('setup', '🧱', 'Create your first rules, step by step', '''
<h3>The signs in a swimming pool</h3>
<p>In a swimming pool there is no poster with all the rules at the entrance. At the edge it says &ldquo;Do not run&rdquo;. At the diving board it says &ldquo;One person at a time&rdquo;. In the sauna it says &ldquo;Please use a towel&rdquo;. Nobody reads about the sauna when they want to jump.</p>
<p>Each sign is short, is about one thing, and hangs in the right place. This is how you set up the folder.</p>
<p class="key">One topic per file, a clear file name, short points that can be checked. Without a <code>paths</code> list the file is read in every session.</p>
<ol class="steps"><li>In your project, create the folder <code>.claude/rules/</code>.</li>
<li>Add one Markdown file per topic, with a clear name like <code>testing.md</code> or <code>security.md</code>.</li>
<li>Write short, checkable bullet points, just like in <code>CLAUDE.md</code>.</li>
<li>Optional: add a <code>paths</code> list at the top so the rule loads only for matching files.</li>
<li>Start a new session and run <code>/context all</code> to see which rules loaded.</li></ol>
<p>For the third step what you learned about <code>CLAUDE.md</code> applies again. &ldquo;Write tidy code&rdquo; is not a rule but a wish. &ldquo;Name files in snake_case&rdquo; is a rule, because anybody can check it.</p>
[[tree]]
<p>Look at the arrows on the right. Two files are always read: style and security. The other three wait until they have something to do. The subfolders <code>backend</code> and <code>content</code> are only for order. Claude finds everything in them by itself.</p>
[[style]]
<p>This is a complete rule file. Three lines. It feels almost too small, and that is exactly right. If you find that a file has more than one heading with quite different contents, make two of them.</p>
<p>And how do you name them? Like the drawers in a workshop. <code>testing.md</code> is good. <code>misc.md</code> is the drawer into which everything goes that nobody wants to think about, and in which nobody ever finds anything again.</p>
''', easy=True, files=['.claude/rules/code-style.md', '.claude/rules/security.md'], kw=['create rules', 'one topic per file', 'subfolders', 'setup']),
    part('paths', '🎯', 'Path rules: load only for matching files', '''
<h3>The sign that appears when you need it</h3>
<p>Imagine a sign that is invisible until you are standing in front of the diving board. At the edge of the pool you see nothing of it. As soon as you climb up the ladder, it is there.</p>
<p>This is what a rule with a <b>path</b> can do. At the very top of the file, between two lines with three dashes, you write for which files it applies. This part is called <b>front matter</b>.</p>
<p class="key">A rule with <code>paths</code> joins the context only when Claude reads, writes or edits a file that matches one of the patterns.</p>
[[api]]
<p>Three rules about the interface of the shop. Somebody who is writing a blog post has nothing to do with this, and does not get to see it. But as soon as Claude opens a Python file under <code>app/api</code>, they are there, without anybody having to think of it.</p>
<p>Now for the patterns. They look like swear words in a comic but consist of only a few signs. A star stands for any name. Two stars stand for any number of folders. And curly brackets are a choice.</p>
<div class="tw"><table class="jt"><tr><th>Pattern</th><th>Matches</th></tr>
<tr><td><code>**/*.py</code></td><td>every Python file, in any folder</td></tr>
<tr><td><code>app/**/*</code></td><td>everything under <code>app/</code></td></tr>
<tr><td><code>*.md</code></td><td>Markdown files in any folder, the same as <code>**/*.md</code></td></tr>
<tr><td><code>/*.md</code></td><td>Markdown files directly in the project root only</td></tr>
<tr><td><code>app/**/*.{py,pyi}</code></td><td>both <code>.py</code> and <code>.pyi</code> under <code>app/</code></td></tr>
</table></div>
<p>Compare the rows with <code>*.md</code> and <code>/*.md</code>. A pattern without a slash matches in <b>every</b> folder. Only the slash at the beginning nails it to the root of the project. In other programs this is different, so many people get it wrong here.</p>
<div class="viz" data-viz="flow" data-k="load"></div>
<p>Step through the picture. At the start two rules come along. Then nothing happens for a while. Only when Claude edits <code>orders.py</code> does the third join them. And the testing rule waits the whole time, because nobody has touched a test.</p>
<div class="tw"><table class="jt"><tr><th>What Claude is doing</th><th>Rules loaded</th></tr>
<tr><td>Session starts</td><td><code>code-style.md</code>, <code>security.md</code> (no <code>paths</code>)</td></tr>
<tr><td>Edits <code>app/api/orders.py</code></td><td>also <code>backend/api.md</code></td></tr>
<tr><td>Edits <code>tests/test_cart.py</code></td><td>also <code>testing.md</code></td></tr>
<tr><td>Edits <code>README.md</code></td><td>nothing new</td></tr>
<tr><td>Edits <code>content/blog/diwali-sale.md</code></td><td>also <code>content/blog.md</code></td></tr></table></div>
<p>In this second table there are five moments. The fourth is particularly nice: <code>README.md</code> is edited, and nothing happens. No rule matches, nothing is loaded, nothing costs anything.</p>
<p>There is one more thing to know. The rule comes along when Claude uses its own tools for reading and writing, or views a single file with a command such as <code>cat</code>. If it changes a file with a shell command like <code>sed -i</code>, the rule is <b>not</b> loaded. If something must also hold then, put it into a rule without a path.</p>
''', files=['.claude/rules/backend/api.md'], kw=['paths', 'frontmatter', 'glob', 'path-specific rules', 'brace expansion']),
    part('examples', '🧾', 'Ready to copy rule files', '''
<h3>Not only for programmers</h3>
<p>A florist, a law firm and a sports club all have things that apply &ldquo;only to this&rdquo;. Funeral flowers are delivered without a price tag. A contract with a term of more than twelve months goes to the boss. The programme for the summer party is checked by two people.</p>
<p>Whoever keeps files in folders can use path rules. The files do not have to contain code.</p>
<p class="key">Path rules work for any kind of file. A content team, a law office or a teacher can use them just like a developer.</p>
[[testing]]
<p>This one has two paths, because the tests in this project are in two places. One match is enough. And the third point spares everybody waiting time: only the changed test file is run, not the whole collection.</p>
[[blog]]
<p>This one belongs to somebody who writes. Look at how exact it is: 60 characters for the title, a call to action at the end, prices as &ldquo;Rs 499&rdquo;. A new colleague would have to ask all of this or would get it back with red marks.</p>
[[contracts]]
<p>In the third the paths are written on one line, separated by a comma. Both spellings are allowed. As for the content, notice the second point: &ldquo;Quote the exact clause number.&rdquo; With it every statement can be checked. A person with the contract next to them can look it up in ten seconds.</p>
<div class="cl-put"><ul><li>One topic per file, with a name that says what it covers.</li>
<li>Rules that apply everywhere: no <code>paths</code>.</li>
<li>Rules for one area: <code>paths</code> that match that area.</li>
<li>Short, concrete bullets that can be checked.</li></ul></div>
''', easy=True, files=['.claude/rules/testing.md', '.claude/rules/content/blog.md', '.claude/rules/contracts.md'], kw=['rule examples', 'testing rules', 'content rules', 'legal rules']),
    part('setup-shots', '📸', 'Set up QA and developer rules, with screenshots', '''
<h3>Watching once before doing it yourself</h3>
<p>Some things you understand sooner if you look over somebody&rsquo;s shoulder. How a bow tie is tied. How to change a bicycle tube. After that the written instructions suddenly make sense.</p>
<p>Here you look over somebody&rsquo;s shoulder. You see how the folder of a small shop comes into being, and how one checks whether it works.</p>
<p class="key">Create the folders, save the files, start a fresh session and check with <code>/context</code> which rules are there from the beginning.</p>
''' + shots('Add the rules folder to a project', [
        ('term-rules-make', 'Make the folders and add the files', 'Create <code>.claude/rules/qa/</code> and <code>.claude/rules/dev/</code>, then save each rule file from the next two parts. <code>find</code> lists all seven. <code>head</code> shows the <code>paths</code> block at the very top of a path rule.'),
        ('ui-cc-context', 'Start a fresh session and check', 'Run <code>claude</code> in the project, then <code>/context</code>. Rules without <code>paths</code> show in the memory files list right away. A path rule appears once Claude touches a matching file.'),
    ]) + '''
<p>Look at the first picture for the output of <code>head</code>. This command shows the first lines of a file. The three dashes have to be on <b>line one</b>. An empty line above them, and the front matter is no longer recognised. It is the most frequent mistake of all, and you cannot see it in the file if you are not looking for it.</p>
<p>Then try whether the rule really comes along:</p>
<ol class="steps"><li>Ask Claude to "add a test for free delivery at Rs 499". It edits <code>tests/test_pricing.py</code>.</li>
<li>That file matches <code>tests/**/*.py</code>, so <code>qa/test-design.md</code> joins the context.</li>
<li>The new test follows your naming rule: <code>test_free_delivery_starts_at_499</code>.</li></ol>
<p>The name of the test at the end is the proof. Nobody has told Claude in this conversation how tests are named here. It knew it from the rule, and the rule came by itself.</p>
<p>When you make your own rule, test it the same way. Give Claude a task for which the rule matters, and see whether it keeps to it <b>without</b> your mentioning it.</p>
''', easy=True, files=['.claude/rules/qa/', '.claude/rules/dev/'], kw=['setup rules', 'screenshots', 'step by step', '/context']),
    part('qa-rules', '🧪', 'Rule files for a QA engineer', '''
<h3>The recipe on the wall of the laboratory</h3>
<p>In a laboratory a sheet hangs above each device. Above the scales: &ldquo;Wait two minutes after switching on.&rdquo; Above the centrifuge: &ldquo;Always put in two tubes opposite each other.&rdquo; These sheets have been written by people to whom it has happened.</p>
<p>Somebody who tests software has such experiences too. After years they know that a test with a fixed waiting time will sooner or later fail for no reason, that you check the status first and then the content, and that a bug report without steps is worthless. Usually this knowledge is in one head.</p>
<p class="key">Write each team standard as a rule for its kind of file, and it appears at the moment when Claude works on that kind of file.</p>
[[qa-tree]]
<p>You see two groups in one folder: <code>qa</code> for the testers and <code>dev</code> for the developers. They work in the same project, so they share the folder.</p>
[[qa-design]]
<p>The most valuable line is the one with the limit. &ldquo;1 to 10 items: test 0, 1, 2, 9, 10 and 11.&rdquo; Six numbers instead of a vague &ldquo;please also test the limits&rdquo;. Whoever reads this does it right with 1 to 100 as well.</p>
[[qa-api]]
[[qa-ui]]
<p>In the rule for the interface there is a prohibition with a replacement: never <code>time.sleep</code>, instead <code>expect</code>. The first waits three seconds, no matter what. The second waits <b>until</b> it is ready, and then carries on immediately. If the page is slow today, it waits longer. If it is fast, it saves time.</p>
[[qa-bugs]]
<p>And the last sentence in the rule for bug reports is about honesty: never guess the cause. &ldquo;It is probably the database&rdquo; has already sent many a developer on the wrong track for a day.</p>
<div class="tw"><table class="jt"><tr><th>QA task today</th><th>File Claude touches</th><th>Rules that load</th></tr>
<tr><td>Write test cases for a story</td><td><code>testcases/SHOP-142.md</code></td><td><code>test-design.md</code></td></tr>
<tr><td>Automate a checkout API test</td><td><code>tests/api/test_checkout_api.py</code></td><td><code>test-design.md</code>, <code>api-tests.md</code></td></tr>
<tr><td>Fix a flaky login UI test</td><td><code>tests/ui/test_login.py</code></td><td><code>test-design.md</code>, <code>ui-tests.md</code></td></tr>
<tr><td>Log a bug</td><td><code>bugs/coupon-not-applied.md</code></td><td><code>bug-reports.md</code></td></tr></table></div>
<p>Follow the second row in the table. The file is under <code>tests/api/</code>, so two patterns match at once: the general one for tests and the special one for interfaces. Both are loaded. Rules do not replace each other, they add up.</p>
<div class="scenario"><b>⏱️ Real scenario: a flaky test</b>A UI test fails one run in five. Ravi asks Claude to fix it. Because <code>ui-tests.md</code> loads for <code>tests/ui/</code>, Claude replaces <code>time.sleep(3)</code> with <code>expect(page.get_by_role("button", name="Pay")).to_be_enabled()</code>, which waits only as long as needed, and the test stops flaking.</div>
''', easy=True, files=['.claude/rules/qa/test-design.md', '.claude/rules/qa/api-tests.md', '.claude/rules/qa/ui-tests.md', '.claude/rules/qa/bug-reports.md'], kw=['QA rules', 'test rules', 'API test rules', 'UI test rules', 'Playwright', 'bug report rules', 'tester']),
    part('dev-rules', '👩‍💻', 'Rule files for a developer', '''
<h3>The high-voltage door</h3>
<p>In a factory hall most of the doors are ordinary. One has a yellow triangle with a flash of lightning on it. In front of this one people stop and read, precisely because the other doors have none.</p>
<p>In a software project there is such a door too. Usually it is the database. Whoever changes a column in a table with ten million rows can bring a shop to a standstill for an hour.</p>
<p class="key">Keep two or three rules for all code, and give the risky places their own rule with a path, so that the warning stands exactly where the danger is.</p>
[[dev-python]]
<p>No path, so always there. Four lines on which everybody in the team agrees.</p>
[[dev-db]]
<p>This is the yellow triangle. A <b>migration</b> is a small program that rebuilds the table. &ldquo;Every upgrade() has a working downgrade()&rdquo; means: for every step forward there is a tested one back. And the last line describes a trick that you otherwise only learn after a bad night. A new column that must not be empty is added in three steps: first with empty allowed, then filled, and only then does it become compulsory.</p>
[[dev-pr]]
<div class="tw"><table class="jt"><tr><th>Developer task today</th><th>File Claude touches</th><th>Rules that load</th></tr>
<tr><td>Any task</td><td>(session start)</td><td><code>python.md</code>, <code>pull-requests.md</code></td></tr>
<tr><td>Add a <code>gst_number</code> column to orders</td><td><code>app/models/order.py</code></td><td>also <code>db-migrations.md</code></td></tr>
<tr><td>Fix a pricing bug</td><td><code>app/cart/pricing.py</code></td><td>nothing new</td></tr>
<tr><td>Add a test for it</td><td><code>tests/test_pricing.py</code></td><td>also <code>qa/test-design.md</code></td></tr></table></div>
<p>The third row shows again what the whole thing is good for. A pricing bug is fixed, and nothing new is loaded. The rule about the database stays away, because it would only be in the way.</p>
<div class="tip">Developers and testers share one repo, so they share one rules folder. A developer adding a test gets the QA naming rules too, and a tester never pays the token cost of the migration rule.</div>
''', files=['.claude/rules/dev/python.md', '.claude/rules/dev/db-migrations.md', '.claude/rules/dev/pull-requests.md'], kw=['developer rules', 'python rules', 'migration rules', 'pull request rules', 'Alembic']),
    part('user', '🙋', 'Personal rules in ~/.claude/rules/', '''
<h3>What you carry with you</h3>
<p>Some people always take off their watch before they start to work. Nobody has told them to, and it does not depend on where they are working. It is their habit.</p>
<p>You have such habits as well: answers with the command first, no surprises with git, explanations in short sentences. They do not belong to a project. They belong to you.</p>
<p class="key">Rules in <code>~/.claude/rules/</code> apply to every project on your computer and are seen by nobody else.</p>
[[user-rules]]
<p>They are loaded before those of the project. But that does not mean that one of them wins. If yours says &ldquo;commit messages in English&rdquo; and the project says &ldquo;in Hindi&rdquo;, then Claude has two instructions and no referee. So in your personal rules write only things in which nobody contradicts you.</p>
<p>How do you decide between <code>~/.claude/CLAUDE.md</code> and this folder? As long as it is ten lines, take the one file. If it grows, divide it up by topic. That is the same step as in a project, only at home.</p>
''', easy=True, files=['~/.claude/rules/'], kw=['user rules', 'personal rules', 'home folder']),
    part('share', '🔗', 'Share one set of rules across many projects', '''
<h3>One master key instead of ten copies</h3>
<p>A company with twelve shops prints the hygiene rules and hangs them up in each. In March a line changes. Eleven shops change their sheet. In the twelfth the old one is still hanging in the summer, and nobody notices.</p>
<p>With files there is something better than copies. A <b>symlink</b> is a signpost: it looks like a file, but it points to one that lies elsewhere. If this one is changed, it is changed everywhere at once.</p>
<p class="key">Keep shared rules in one place and link them into each project, so that a change arrives everywhere.</p>
[[symlink]]
<p>The first line links one single file, the second a whole folder. In your project they look like all the other rules.</p>
<p>Because the content comes from outside the project, Claude Code asks once whether that is all right. That is a good question. Somebody could put a signpost into a project that points to something you do not want to have read. And even after your yes, only the linked rules <b>without</b> a path are loaded. If you want to share rules without this question, put them into your own folder <code>~/.claude/rules/</code>.</p>
<p>One disadvantage: the signpost points to a place on <b>your</b> computer. If a colleague does not have the folder <code>~/company-standards</code>, their signpost points into nothing. For a team it is often simpler to put the rules into the project, or to pack them into a plugin, which comes in chapter 11.</p>
''', files=['.claude/rules/'], kw=['symlink', 'shared rules', 'company standards']),
    part('choose', '⚖️', 'Rules, CLAUDE.md, skills or hooks?', '''
<h3>Notice, recipe, lock</h3>
<p>In every kitchen there are three quite different things. There is the notice: &ldquo;Knives go in the drawer.&rdquo; There is the recipe that you take out when there is lasagne. And there is the child lock on the cupboard with the cleaning agents.</p>
<p>Nobody would write the recipe for lasagne on the wall. And nobody would rely on a notice for the cleaning agents.</p>
<p class="key">Facts go in <code>CLAUDE.md</code> or a rule, procedures go in a skill, and anything that must never happen goes in a hook or a permission rule.</p>
<div class="tw"><table class="jt"><tr><th>You want...</th><th>Use</th><th>Loads</th></tr>
<tr><td>a few facts for every session</td><td><code>CLAUDE.md</code></td><td>every session</td></tr>
<tr><td>a topic kept in its own file, for everyone</td><td>rule without <code>paths</code></td><td>every session</td></tr>
<tr><td>guidance only for certain files</td><td>rule with <code>paths</code></td><td>when a matching file is touched</td></tr>
<tr><td>a multi step procedure, run sometimes</td><td>skill</td><td>description always, steps when used</td></tr>
<tr><td>something that must never happen</td><td>hook or permission rule</td><td>runs as code, outside Claude</td></tr>
</table></div>
<p>If you are unsure, two questions help. First: is it something that one <b>knows</b> or something that one <b>does</b>? Knowledge is a rule, a sequence of steps is a skill. Second: what happens if it is forgotten once? If the answer is &ldquo;annoying&rdquo;, a rule is enough. If it is &ldquo;terrible&rdquo;, you need a lock.</p>
<div class="warn">A path rule joins the conversation when its file is touched, so <code>/compact</code> summarises it away with everything else. It loads again the next time Claude touches a matching file. If a rule must survive compaction, remove its <code>paths</code> or move it to the root <code>CLAUDE.md</code>.</div>
<p>This happens to people who work in the same conversation for a long time. In the morning Claude keeps to the rule for the interfaces. After a compaction in the afternoon it seems to have forgotten it. In fact it is only waiting for the next matching file. As soon as Claude touches one, the rule is back.</p>
''', easy=True, files=['CLAUDE.md', '.claude/rules/', 'SKILL.md', 'settings.json'], kw=['rules vs CLAUDE.md', 'rules vs skills', 'compaction', 'when to use']),
    part('debug', '🩺', 'When a rule does not seem to work', '''
<h3>The doorbell that does not ring</h3>
<p>If a doorbell does not ring, nobody replaces the whole house. You check in order. Is there power? Is the wire on? Does the bell itself work? Nearly always it is the simplest thing.</p>
<p>With a rule that seems to have no effect, there are also only three possibilities: it does not arrive, it arrives always, or it arrives and is contradicted.</p>
<p class="key">First check whether the rule was loaded at all. Only then think about how it is worded.</p>
[[debug]]
<p>Begin with the first line. If the rule is not in the list although it has no path, then it is in the wrong folder or does not end in <code>.md</code>. If it has a path, open a matching file first and then look again.</p>
<ul><li><b>Never loads?</b> Check the path pattern. A pattern that begins with a slash, such as <code>/*.md</code>, matches only the root folder. Changes made with a shell command such as <code>sed -i</code> do not load a path rule either.</li>
<li><b>Always loads?</b> The front matter may not parse, for example a missing closing <code>---</code>. Then the rule loads as if it had no paths.</li>
<li><b>Loads but is ignored?</b> Look for a rule elsewhere that says the opposite. Run <code>/doctor prompt-audit</code>.</li></ul>
<p>The second case is sneaky, because nothing seems to be broken. The rule even works, only it is loaded all the time and costs something with every request. A missing <code>---</code> is enough for this. <code>claude --debug</code> shows you what could not be read.</p>
<h3>A second example: the archive of the local newspaper in Passau</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A small weekly paper near Passau in Bavaria has three people and a folder with everything: <code>articles</code>, <code>obituaries</code>, <code>sport</code> and <code>adverts</code>. Helga runs it, Emre looks after the technical side, and Lina is in her first month.</p>
<p>For a while they had one long sheet with 26 rules. No nicknames in obituaries. Results in sport with a colon. Adverts always with the word &ldquo;Advertisement&rdquo; above them. Numbers up to twelve are written out as words. Then one Thursday Claude helps Lina with a report on a football match, and it says: &ldquo;The home side won three to one.&rdquo; Helga puts her hands over her face.</p>
<p>&ldquo;It kept to a rule,&rdquo; says Emre. &ldquo;Numbers up to twelve as words. It just doesn&rsquo;t know that this isn&rsquo;t meant for sport.&rdquo;</p>
<p>They divide it up. The rule about spelling stays without a path. For sport there is a file with the path <code>sport/**/*.md</code>, and the first line in it is: &ldquo;Results as digits with a colon, 3:1. This is an exception to the general rule on numbers.&rdquo; For obituaries there is one with four lines. The third is: &ldquo;If a date is missing, do not add one. Ask.&rdquo;</p>
<p>On Friday Lina tests it. She has a match report written and a notice about a choir rehearsal. In one it says 3:1, in the other &ldquo;three&rdquo;. She is satisfied. Then she opens an obituary and looks at the list of the rules. The one for obituaries is not there.</p>
<p>Emre looks at the file. At the top it says <code>path:</code> instead of <code>paths:</code>. &ldquo;One letter,&rdquo; he says. &ldquo;And because it doesn&rsquo;t know this field, it takes it as a rule without a path, and it should be loaded always.&rdquo; They look again, and yes, it is there, only higher up, among those that are always there. So it had even been in force with the football.</p>
<p>They correct the letter. Helga writes the new list on one page and pins it above the coffee machine: which folder, which rule, who is responsible for it. There are six files with 31 lines altogether. That is more than before. But for each article Claude only gets to see nine of them.</p>
<h3>A wrong belief: the more precise rule wins</h3>
<p>Many people assume that a project rule beats a personal one, or one with a path beats one without. It is not so. All loaded rules lie side by side, and if two contradict each other, Claude may follow either. If one is meant to be an <b>exception</b>, then write it in the rule, as they did with the football result. Then there is no longer a contradiction.</p>
<h3>What you should take with you</h3>
<p>The rules folder is the answer to a sheet that has become too long. One topic per file. Without a path it always applies, with <code>paths</code> only for matching files. Rules add up and do not override each other. Your own ones are in your home folder, shared ones can be linked. What is done step by step becomes a skill, and what must never happen becomes a lock.</p>
<p>Something for today: look for the one line in your <code>CLAUDE.md</code> that applies only to a certain kind of file. Move it into its own file in <code>.claude/rules/</code>, give it a path, and check with a matching file whether it appears.</p>
''', files=['.claude/rules/'], kw=['debug rules', '/context', 'claude --debug', 'troubleshooting']),
]

DG = {
    'load': {'t': 'When each rule joins the context', 'w': 900, 'h': 280,
             'n': [['start', 20, 110, 150, 56, 'session starts', {'c': 5, 'sh': 'pill'}],
                   ['always', 230, 20, 220, 56, 'code-style.md, security.md', {'c': 0, 'sub': 'no paths', 'i': 'Loaded at launch, like CLAUDE.md.'}],
                   ['edit', 230, 200, 220, 56, 'Claude edits app/api/orders.py', {'c': 2, 'i': 'Read, Write or Edit on a file.'}],
                   ['api', 520, 200, 180, 56, 'backend/api.md', {'c': 3, 'sub': 'paths match', 'i': 'paths: app/api/**/*.py matches the edited file.'}],
                   ['tst', 520, 110, 180, 56, 'testing.md', {'c': 4, 'sub': 'waits', 'i': 'Not loaded until a test file is touched.'}],
                   ['ctx', 760, 20, 120, 56, 'context', {'c': 1, 'sh': 'pill'}]],
             'e': [['start', 'always'], ['always', 'ctx'], ['start', 'edit', {'t': 'later'}], ['edit', 'api'], ['api', 'ctx']],
             'st': [[['start', 'always', 'start>always', 'always>ctx', 'ctx'], 'Rules without paths load as soon as the session starts.'],
                    [['edit', 'start>edit'], 'Later, Claude edits an API file.'],
                    [['api', 'edit>api', 'api>ctx'], 'The API rule matches that file, so it joins the context now.'],
                    [['tst'], 'The testing rule still waits. Its files have not been touched.']]},
}

INFO = {'title': 'Rules: the right advice for the right files', 'panels': [
    panel([['e', '🔎'], ['t', 'rules.md ✗  .claude/rules/ ✓', {'b': 1, 'size': 11}]], 'Name check', 'A folder, not one file.', 'One topic per Markdown file.'),
    panel([['e', '🎯'], ['t', 'paths: app/api/**', {'b': 1}]], 'Path rules', 'Load only for matching files.', 'paths is the only field.'),
    panel([['e', '🙋'], ['t', '~/.claude/rules/', {'b': 1}]], 'Personal rules', 'Apply to all your projects.', 'Loaded before project rules.'),
    panel([['e', '⚖️'], ['t', 'rule vs skill vs hook', {'b': 1}]], 'Pick the right tool', 'Rules guide, hooks enforce.', 'Procedures go in skills.')],
    'remember': 'No paths: every session. With paths: only when a matching file is touched.'}

REAL = [
    ['🏦', 'A bank\'s app team', 'Keeps security rules without paths so they load in every session, and API rules with paths so the front end team never sees them.'],
    ['📰', 'A news website', 'Has a content rule for content/**/*.md with headline length and style. Writers using Claude Code get it only when editing articles.'],
    ['🧪', 'A QA team', 'Keeps a ui-tests rule that bans time.sleep for tests/ui/. Flaky tests drop because every test Claude writes waits with expect instead.'],
    ['⚖️', 'A legal team', 'Adds a contracts rule so any time Claude opens a contract it checks liability and renewal clauses the same way.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter explains rules: the dot claude rules folder, path rules that load only for matching files, and when to choose rules over other files.',
        'यह अध्याय rules समझाता है: .claude/rules folder, path rules, और कब कौन सी file चुनें।',
        'ಈ ಅಧ್ಯಾಯ rules ವಿವರಿಸುತ್ತದೆ: .claude/rules folder, path rules ಮತ್ತು ಯಾವಾಗ ಯಾವುದು.',
        'ଏହି ଅଧ୍ୟାୟ rules ବୁଝାଏ: .claude/rules folder, path rules ଓ କେବେ କଣ।',
        'يشرح هذا الفصل القواعد: مجلد .claude/rules وقواعد المسارات ومتى تختارها.',
        'Dieses Kapitel erklärt Regeln: den Ordner .claude/rules, Pfadregeln und wann man sie wählt.'),
    say('name', 'Name check', 'Claude Code has no rules dot md file. It reads Markdown files in the dot claude rules folder.',
        'Claude Code में rules.md file नहीं है। यह .claude/rules folder की files पढ़ता है।',
        'Claude Code ನಲ್ಲಿ rules.md ಇಲ್ಲ. .claude/rules folder ನ files ಓದುತ್ತದೆ.',
        'Claude Code ରେ rules.md ନାହିଁ। .claude/rules folder ର files ପଢେ।',
        'لا يوجد ملف rules.md في Claude Code. إنه يقرأ ملفات مجلد .claude/rules.',
        'Claude Code hat keine rules.md. Es liest Markdown-Dateien im Ordner .claude/rules.'),
    say('setup', 'Setup', 'Create the rules folder, add one file per topic, and check with slash context. Rules without paths load every session.',
        'Rules folder बनाएं, हर विषय की एक file जोड़ें, /context से जांचें।',
        'Rules folder ಮಾಡಿ, ಪ್ರತಿ ವಿಷಯಕ್ಕೆ ಒಂದು file, /context ಪರಿಶೀಲಿಸಿ.',
        'Rules folder ତିଆରି କରନ୍ତୁ, ପ୍ରତି ବିଷୟ ପାଇଁ ଗୋଟିଏ file, /context ଯାଞ୍ଚ।',
        'أنشئ مجلد القواعد وأضف ملفًا لكل موضوع وتحقق بـ /context.',
        'Lege den Ordner an, eine Datei pro Thema, und prüfe mit /context.'),
    say('paths', 'Path rules', 'A paths list in the front matter makes a rule load only when Claude reads, writes or edits a matching file.',
        'Front matter में paths सूची हो तो rule सिर्फ मिलती file पर लोड होता है।',
        'Front matter ನಲ್ಲಿ paths ಇದ್ದರೆ ಹೊಂದುವ file ಗೆ ಮಾತ್ರ ಲೋಡ್.',
        'Front matter ରେ paths ଥିଲେ ମେଳ ଖାଉଥିବା file ପାଇଁ ହିଁ ଲୋଡ୍।',
        'قائمة paths في الترويسة تجعل القاعدة تُحمّل فقط عند لمس ملف مطابق.',
        'Eine paths-Liste lädt die Regel nur, wenn Claude eine passende Datei bearbeitet.'),
    say('examples', 'Examples', 'Rules work for tests, blog posts and contracts alike. Keep one topic per file with short, checkable bullets.',
        'Rules tests, blog और contracts सबके लिए काम करते हैं।',
        'Rules tests, blog ಮತ್ತು contracts ಎಲ್ಲಕ್ಕೂ ಕೆಲಸ ಮಾಡುತ್ತವೆ.',
        'Rules tests, blog ଓ contracts ସବୁ ପାଇଁ କାମ କରେ।',
        'القواعد تصلح للاختبارات والمدونات والعقود.',
        'Regeln passen für Tests, Blogposts und Verträge.'),
    say('setup-shots', 'Setup with screenshots', 'Make the qa and dev folders inside dot claude rules, add the files, then start a fresh session and check with slash context.',
        '.claude/rules में qa और dev folders बनाएं, files जोड़ें, फिर /context से जांचें।',
        '.claude/rules ನಲ್ಲಿ qa ಮತ್ತು dev folders ಮಾಡಿ, files ಸೇರಿಸಿ, /context ಪರಿಶೀಲಿಸಿ.',
        '.claude/rules ରେ qa ଓ dev folders କରନ୍ତୁ, files ଯୋଡନ୍ତୁ, /context ଯାଞ୍ଚ।',
        'أنشئ مجلدي qa وdev داخل .claude/rules وأضف الملفات ثم تحقق بـ /context.',
        'Lege die Ordner qa und dev in .claude/rules an, füge die Dateien hinzu und prüfe mit /context.'),
    say('qa-rules', 'QA rules', 'Testers keep path rules for test design, API tests, UI tests and bug reports. Each loads only when Claude touches that kind of file.',
        'Testers के path rules: test design, API tests, UI tests और bug reports।',
        'Testers ಗೆ path rules: test design, API, UI tests, bug reports.',
        'Testers ପାଇଁ path rules: test design, API, UI tests, bug reports.',
        'للمختبرين قواعد مسارات لتصميم الاختبارات واختبارات API والواجهة وتقارير الأخطاء.',
        'Tester haben Pfadregeln für Testdesign, API-Tests, UI-Tests und Fehlerberichte.'),
    say('dev-rules', 'Developer rules', 'Developers keep a few rules for all code, and path rules for risky places such as database migrations.',
        'Developers के सब code के लिए कुछ rules, और migrations जैसी जगह के लिए path rules।',
        'Developers ಗೆ ಎಲ್ಲ code ಗೆ ಕೆಲವು rules, migrations ಗೆ path rules.',
        'Developers ପାଇଁ ସବୁ code ର rules, migrations ପାଇଁ path rules.',
        'للمطورين قواعد عامة لكل الشيفرة وقواعد مسارات لأماكن حساسة مثل ترحيل قاعدة البيانات.',
        'Entwickler haben Regeln für allen Code und Pfadregeln für heikle Stellen wie Migrationen.'),
    say('user', 'Personal rules', 'Rules in your home dot claude rules folder apply to every project and load before project rules.',
        '~/.claude/rules हर project पर लागू होते हैं।',
        '~/.claude/rules ಎಲ್ಲಾ projects ಗೆ ಅನ್ವಯ.',
        '~/.claude/rules ସବୁ projects ରେ ଲାଗୁ।',
        'قواعد ~/.claude/rules تنطبق على كل المشاريع.',
        'Regeln in ~/.claude/rules gelten für alle Projekte.'),
    say('share', 'Sharing', 'Symlink a shared folder of rules into each project. The first session asks you to approve outside rules.',
        'Shared rules को symlink से हर project में जोड़ें।',
        'Shared rules ಅನ್ನು symlink ಮೂಲಕ ಸೇರಿಸಿ.',
        'Shared rules କୁ symlink ଦ୍ୱାରା ଯୋଡନ୍ତୁ।',
        'اربط مجلد قواعد مشتركًا في كل مشروع برابط رمزي.',
        'Verlinke einen gemeinsamen Regelordner per Symlink in jedes Projekt.'),
    say('choose', 'Choosing', 'CLAUDE.md for every session, path rules for some files, skills for procedures, and hooks for things that must never happen.',
        'हर session के लिए CLAUDE.md, कुछ files के लिए path rules, प्रक्रियाओं के लिए skills, और hooks।',
        'ಪ್ರತಿ session ಗೆ CLAUDE.md, ಕೆಲವು files ಗೆ path rules, ಪ್ರಕ್ರಿಯೆಗಳಿಗೆ skills, hooks.',
        'ପ୍ରତି session ପାଇଁ CLAUDE.md, କିଛି files ପାଇଁ path rules, ପ୍ରକ୍ରିୟା ପାଇଁ skills, hooks.',
        'CLAUDE.md لكل جلسة وقواعد المسارات لبعض الملفات والمهارات للإجراءات والخطافات للممنوعات.',
        'CLAUDE.md für jede Sitzung, Pfadregeln für bestimmte Dateien, Skills für Abläufe, Hooks für Verbote.'),
    say('debug', 'Debugging', 'Check slash context, fix the path pattern, and use claude dash dash debug to find broken front matter.',
        '/context देखें, pattern ठीक करें, claude --debug से गलती खोजें।',
        '/context ನೋಡಿ, pattern ಸರಿಪಡಿಸಿ, claude --debug ಬಳಸಿ.',
        '/context ଦେଖନ୍ତୁ, pattern ଠିକ୍ କରନ୍ତୁ, claude --debug ବ୍ୟବହାର କରନ୍ତୁ।',
        'راجع /context وصحّح النمط واستخدم claude --debug.',
        'Prüfe /context, korrigiere das Muster und nutze claude --debug.'),
    say('practice', 'Practice', 'Practise matching paths, splitting front matter and deciding where an instruction belongs.',
        'Paths मिलाने और सही जगह चुनने का अभ्यास।',
        'Paths ಹೊಂದಿಸುವ ಮತ್ತು ಸರಿಯಾದ ಸ್ಥಳ ಆಯ್ಕೆಯ ಅಭ್ಯಾಸ.',
        'Paths ମେଳ ଓ ଠିକ୍ ସ୍ଥାନ ବାଛିବାର ଅଭ୍ୟାସ।',
        'تدرّب على مطابقة المسارات واختيار المكان الصحيح.',
        'Übe Pfade abzugleichen und den richtigen Ort zu wählen.'),
]

QUIZ = [
    quiz('e', 'Does Claude Code read a file named rules.md at the project root?', ['No', 'Yes, always', 'Only on Mac', 'Only with /init'], 0, 'Folder, not file.', 'Rules live in .claude/rules/ as separate Markdown files.'),
    quiz('e', 'A rule has no paths field. When does it load?', ['At the start of every session', 'Never', 'Only when you type its name', 'Once a day'], 0, 'Unconditional.', 'It loads at launch like .claude/CLAUDE.md.'),
    quiz('e', 'Where do personal rules for all your projects go?', ['~/.claude/rules/', '.claude/rules/', 'CLAUDE.local.md', '.mcp.json'], 0, 'Home folder.', 'User rules apply to every project on your machine.'),
    quiz('m', 'Which pattern matches only the Markdown files directly in the project root?', ['/*.md', '*.md', '**/*.md', 'root/*.md'], 0, 'It begins with a slash.', '*.md and **/*.md both match Markdown files in every folder.'),
    quiz('m', 'Which front matter field do rules read?', ['paths', 'name', 'description', 'model'], 0, 'Only one.', 'Any other field is ignored without an error.'),
    quiz('m', 'When does a path rule load?', ['When Claude reads, writes or edits a matching file', 'At launch', 'When you open the folder in your editor', 'After /compact'], 0, 'A file is touched.', 'Matching happens on Read, Write and Edit, and on single file reads like cat.'),
    quiz('h', 'A rule\'s YAML does not parse. What happens?', ['It loads as if it had no paths', 'Claude Code crashes', 'The rule is deleted', 'It never loads'], 0, 'Front matter ignored.', 'Run claude --debug to see the parse error.'),
    quiz('h', 'After /compact, what happens to a path rule that had loaded?', ['It is summarised away until a matching file is touched again', 'It stays word for word', 'It is deleted from disk', 'It turns into CLAUDE.md'], 0, 'It joined as a message.', 'Root CLAUDE.md and rules without paths are reloaded, path rules return on demand.'),
    quiz('m', 'A tester asks Claude to fix tests/ui/test_login.py. Which QA rules load?', ['test-design.md and ui-tests.md', 'Only api-tests.md', 'All four QA rules', 'None until /compact'], 0, 'Match the paths.', 'tests/**/*.py and tests/ui/**/*.py both match that file.'),
    quiz('h', 'Where should "Every upgrade() has a working downgrade()" go?', ['A rule with paths for migrations/**', 'A rule without paths', 'The skill description', 'A hook'], 0, 'Only for migration files.', 'It matters only when Claude edits migrations, so a path rule keeps it out of every other session.'),
    quiz('x', 'A user rule and a project rule disagree. What happens?', ['Claude may follow either, so keep them consistent', 'The project rule always wins', 'The user rule always wins', 'Both are dropped'], 0, 'Neither overrides.', 'Both load, user rules first, so contradictions are risky.'),
    quiz('x', 'Your team has a 9 step release checklist used once a week. Where should it go?', ['A skill', 'A rule without paths', 'CLAUDE.md', 'A path rule for every file'], 0, 'Procedure, used sometimes.', 'Skills load their steps only when used.'),
]

CALC = [
    calc('e', 'In the example project, how many rules load at launch?', '2', 'Rules without paths.', ['code-style.md and security.md.']),
    calc('e', 'How many expanded patterns does app/*.{py,pyi} become?', '2', 'One per option in the braces.', ['app/*.py and app/*.pyi.']),
    calc('m', 'How many patterns does {a,b}/{c,d}/*.{py,pyi} expand to?', '8', 'Multiply the options.', ['<span class="eq">2 × 2 × 2 = 8</span>']),
    calc('m', 'Claude edits tests/test_cart.py. How many rules are loaded in total now?', '3', 'Launch rules plus matches.', ['2 at launch plus testing.md.', '<span class="eq">2 + 1 = 3</span>']),
    calc('h', 'An API rule is 600 tokens. Front end developers make 80 requests a day and never touch API files. How many tokens a day does the paths field save them?', '48000', 'It never loads for them.', ['<span class="eq">600 × 80 = 48,000</span>'], alt=['48,000']),
    calc('m', 'In the shop app, how many of the seven rule files load at the start of a session?', '2', 'Rules without paths.', ['python.md and pull-requests.md have no paths.']),
    calc('h', 'Claude edits tests/api/test_checkout_api.py in the shop app. How many rules are loaded now?', '4', 'Start rules plus matches.', ['2 at start: python.md and pull-requests.md.', '2 match: test-design.md and api-tests.md.', '<span class="eq">2 + 2 = 4</span>']),
    calc('x', 'What is the expanded pattern budget for one rule\'s paths list?', '1000', 'From the docs.', ['1,000 expanded patterns and 4 MiB per rule.'], alt=['1,000']),
]

EX = []

T = {
    'slug': 'claude-rules', 'title': 'Rules: The .claude/rules Folder and Path Rules', 'short': 'Rules', 'emoji': '📏', 'module': MODULE, 'minutes': 19,
    'lead': 'Why there is no rules.md, how to build a .claude/rules/ folder step by step, path rules that load only for matching files, ready to copy rules for code, content and contracts, a screenshot guide, rule files for a QA engineer and for a developer, personal and shared rules, and how to choose between rules, CLAUDE.md, skills and hooks.',
    'plain': 'Rules are small notes for Claude, one topic per note, kept in a folder. Some notes are always read. Others are read only when Claude opens certain files.',
    'desc': 'Claude Code rules explained: the .claude/rules folder, the paths frontmatter field, glob patterns, user rules, symlinks, and rules versus CLAUDE.md, skills and hooks.',
    'summary': 'The name check (no rules.md, the real .claude/rules/ folder), creating rule files step by step, path rules with the paths field and glob patterns, a table of which rules load for which file, ready to copy rules for APIs, tests, blog posts and contracts, a screenshot guide, QA rules for test design, API tests, UI tests and bug reports, developer rules for Python, migrations and pull requests, personal rules in ~/.claude/rules/, sharing rules with symlinks, choosing between rules, CLAUDE.md, skills and hooks, and debugging rules.',
    'keywords': ['rules', 'rules.md', '.claude/rules', 'paths', 'path rules', 'glob', 'frontmatter', 'user rules', 'symlink', 'CLAUDE.md vs rules', 'QA rules', 'developer rules', 'test rules'],
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
