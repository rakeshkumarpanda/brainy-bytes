# Chapter 7: skills. SKILL.md step by step, where skills live, frontmatter, arguments, supporting files and scripts, dynamic context, who invokes, real skills, claude.ai uploads.
from ckit import part, test, show, md, cli, say, quiz, calc, panel, shots
import qadev

MODULE = ('🛠️', 'Claude Code and its files', 'claude-code-files', 'Claude Code step by step, and exactly what goes in CLAUDE.md, rules, skills, settings, hooks, agents and MCP files.')


TOTALS = '''
"""Add up an invoice CSV and check it against the total line. Prints a short report."""
import csv
import sys

rows = list(csv.DictReader(open(sys.argv[1], encoding="utf-8")))
items = [r for r in rows if r["item"] != "TOTAL"]
stated = next(float(r["amount"]) for r in rows if r["item"] == "TOTAL")
computed = round(sum(float(r["qty"]) * float(r["rate"]) for r in items), 2)

for r in items:
    line = round(float(r["qty"]) * float(r["rate"]), 2)
    flag = "" if abs(line - float(r["amount"])) < 0.01 else "   <-- line amount does not match qty x rate"
    print(f'{r["item"]:<18} {r["qty"]:>3} x {float(r["rate"]):>8.2f} = {float(r["amount"]):>9.2f}{flag}')
print(f"{'stated total':<34} {stated:>9.2f}")
print(f"{'computed total':<34} {computed:>9.2f}")
print("RESULT:", "OK" if abs(stated - computed) < 0.01 else f"MISMATCH of {round(stated - computed, 2)}")
'''

INVOICE_SKILL = '''
---
name: invoice-checker
description: Checks supplier invoices for arithmetic errors and missing details. Use when the user shares an invoice CSV or PDF, or asks to verify, audit or check an invoice.
allowed-tools: Bash(python ${CLAUDE_SKILL_DIR}/scripts/totals.py *)
---

# Invoice checker

1. If the invoice is a CSV, run:
   `python ${CLAUDE_SKILL_DIR}/scripts/totals.py <file>`
   Trust the script's arithmetic. Do not redo the sums yourself.
2. Check the invoice against [checklist.md](checklist.md).
3. Reply with:
   - RESULT line from the script
   - each problem as one bullet with the line item and the amount
   - a two sentence email to the supplier if anything is wrong
'''


CODES = {
    'first': md('''
---
description: Summarizes uncommitted changes and flags anything risky. Use when the user asks what changed, wants a commit message, or asks to review their diff.
---

## Current changes

!`git diff HEAD`

## Instructions

Summarize the changes above in two or three bullet points, then list any risks
you notice such as missing error handling, hardcoded values, or tests that need
updating. If the diff is empty, say there are no uncommitted changes.
''', '~/.claude/skills/summarize-changes/SKILL.md'),
    'first-steps': cli('''
mkdir -p ~/.claude/skills/summarize-changes
# save the file above as ~/.claude/skills/summarize-changes/SKILL.md
claude
> what did I change?              # Claude picks the skill because the description matches
> /summarize-changes              # or run it yourself by name
''', 'Create and try it', result='Claude answers with two or three bullets about your real diff and a list of risks. The git diff was pasted into the skill before Claude read it.'),
    'name-tree': show('''
.claude/skills/
├── weekly-report/
│   └── SKILL.md                 ->  /weekly-report
├── invoice-checker/
│   ├── SKILL.md                 ->  /invoice-checker
│   ├── checklist.md             (read only when SKILL.md points to it)
│   └── scripts/totals.py        (run, never loaded into context)
└── brand-voice/
    └── SKILL.md                 ->  name: brand-voice, user-invocable: false

.claude/commands/deploy.md       ->  /deploy   (older format, still works)
''', 'Folder names become commands', lang='text', note='📂 Folder layout'),
    'standup': md('''
---
name: standup
description: Writes my daily stand-up update from yesterday's git commits. Use when I ask for a standup, daily update or what I did yesterday.
argument-hint: "[name] [date]"
arguments: [person, day]
---

Write a stand-up update for $person for $day.

## Commits since yesterday
!`git log --since=yesterday --pretty=format:"- %s"`

## Open tasks
!`cat TODO.md`

## Format
Three headings: Done, Doing, Blocked. At most 3 bullets each. Plain English, no commit hashes.
''', '.claude/skills/standup/SKILL.md'),
    'render': show('''
Write a stand-up update for Asha for 2026-10-19.

## Commits since yesterday
- Add tests for free delivery rule
- Fix coupon rounding on checkout

## Open tasks
- Add GST to the invoice PDF
- Waiting on design for the new cart page

## Format
Three headings: Done, Doing, Blocked. At most 3 bullets each. Plain English, no commit hashes.
''', 'What Claude receives after /standup Asha 2026-10-19', lang='text', note='📨 After the placeholders and commands are filled in'),
    'invoice-skill': md(INVOICE_SKILL, '.claude/skills/invoice-checker/SKILL.md'),
    'checklist': md('''
# Invoice checklist
- Supplier GSTIN present and 15 characters long
- Invoice number and date present
- Our PO number quoted (format PO-2026-xxxx)
- Payment terms are 30 days or more
''', '.claude/skills/invoice-checker/checklist.md'),
    'totals': test({
        '.claude/skills/invoice-checker/scripts/totals.py': TOTALS,
        'invoices/inv-001.csv': '''
item,qty,rate,amount
A4 paper ream,10,245.00,2450.00
Stapler,4,180.00,720.00
Whiteboard markers,12,35.50,462.00
TOTAL,,,3632.00
''',
    }, '$PY .claude/skills/invoice-checker/scripts/totals.py invoices/inv-001.csv', 'The skill\'s script, run on a real invoice',
        shown_cmd='python .claude/skills/invoice-checker/scripts/totals.py invoices/inv-001.csv', badge='🐍 Python script run for real'),
    'deploy': md('''
---
name: deploy
description: Deploy the application to production
disable-model-invocation: true
allowed-tools: Bash(python -m build) Bash(pytest *)
---

Deploy $ARGUMENTS to production:

1. Run the test suite. Stop if anything fails.
2. Build the application.
3. Push to the deployment target.
4. Check the health URL and report the result.
''', 'A skill only you can start'),
    'voice': md('''
---
name: brand-voice
description: GreenLeaf brand voice for any customer facing text such as emails, product pages and social posts.
user-invocable: false
---

- Warm and simple. Write for someone reading on a phone.
- Say "plants" and "plant parents", never "SKUs" or "users".
- One exclamation mark per message at most.
- Sign off as "Team GreenLeaf".
''', 'A background knowledge skill only Claude uses'),
    'research': md('''
---
name: deep-research
description: Research a topic thoroughly in the codebase
context: fork
agent: Explore
---

Research $ARGUMENTS thoroughly:

1. Find relevant files using Glob and Grep
2. Read and analyse the code
3. Summarise findings with specific file references
''', 'A skill that runs in its own subagent'),
    'meeting': md('''
---
name: meeting-actions
description: Turns raw meeting notes or a transcript into a clean action list with owners and dates. Use when the user pastes meeting notes, a transcript or asks for action items.
---

From the notes the user gave:

1. List decisions made, one line each.
2. List action items as a table: Owner, Task, Due date.
   If no owner is named, write "Owner needed". If no date, write "No date".
3. List open questions.
4. Write a 3 line summary email the organiser can send.

Use the names exactly as written in the notes.
''', 'Daily work: meeting notes to actions'),
    'commit': md('''
---
name: commit
description: Stage and commit the current changes with a clear message
disable-model-invocation: true
allowed-tools: Bash(git add *) Bash(git commit *) Bash(git status *) Bash(git diff *)
---

1. Run `git status` and `git diff` to see what changed.
2. Write a commit message: a summary line under 60 characters in the imperative
   ("Add", "Fix", "Remove"), a blank line, then why the change was needed.
3. Stage only files related to this change and commit.
''', 'Daily work: commit messages'),
    'zip': cli('''
cd ~/.claude/skills
zip -r invoice-checker.zip invoice-checker      # the ZIP holds the folder, SKILL.md inside it
# then in claude.ai: Plugins in the sidebar, Add, Upload plugin
# older layout:      Customize, Skills, +, Create skill, Upload a skill
''', 'Package a skill for claude.ai', result='The upload checks the front matter. A skill that passes can be turned on for your account and used in chats.'),
    'qa-cases': md(qadev.TEST_CASES_SKILL, '.claude/skills/test-cases/SKILL.md'),
    'qa-bug': md(qadev.BUG_REPORT_SKILL, '.claude/skills/bug-report/SKILL.md'),
    'qa-pick': md(qadev.PICK_TESTS_SKILL, '.claude/skills/pick-regression/SKILL.md'),
    'qa-map': test({
        '.claude/skills/pick-regression/scripts/map_tests.py': qadev.MAP_TESTS,
        'app/cart/pricing.py': 'def total(items):\n    return sum(items)\n',
        'app/cart/shipping.py': 'FREE_FROM = 499\n',
        **qadev.SHOP_FILES,
    }, '$PY .claude/skills/pick-regression/scripts/map_tests.py app/cart/pricing.py app/cart/shipping.py', 'The skill\'s script, run on a branch that changed two files',
        show=['.claude/skills/pick-regression/scripts/map_tests.py'],
        shown_cmd='python .claude/skills/pick-regression/scripts/map_tests.py app/cart/pricing.py app/cart/shipping.py', badge='🐍 Python script run for real'),
    'dev-fix': md(qadev.FIX_ISSUE_SKILL, '.claude/skills/fix-issue/SKILL.md'),
    'dev-review': md(qadev.PR_REVIEW_SKILL, '.claude/skills/pr-review/SKILL.md'),
    'dev-release': md(qadev.RELEASE_NOTES_SKILL, '.claude/skills/release-notes/SKILL.md'),
}

PARTS = [
    part('what', '🧰', 'What a skill is', '''
<h3>The recipe card</h3>
<p>For forty years a grandmother has been baking the same cake. When she is asked for the recipe, she says: &ldquo;Oh, a bit of flour, butter, and then you can feel it.&rdquo; Every Christmas she stands in the kitchen for half a day because nobody else can do it.</p>
<p>One year somebody sits down next to her with a pen. 350 grams of flour. Butter at room temperature. Put it in the oven <b>before</b> the dough is completely smooth. In the evening there is a card in a box, and at the top of it: &ldquo;Grandma&rsquo;s lemon cake. For birthdays and when visitors come.&rdquo;</p>
<p>From this day on anybody can bake it. And nobody has to know all the cards in the box by heart. You flick through the headings, take one out and put it back again afterwards.</p>
<p>A <b>skill</b> is such a card for Claude. It is a folder with a file <code>SKILL.md</code>. At the top it says what it is and <b>when</b> to take it out. Beneath are the steps.</p>
<p class="key">A skill is a recipe card for Claude: a folder with a <code>SKILL.md</code> that says when to use it and which steps to follow.</p>
<p>The clever thing about it is the box. Claude does not carry all the cards around open. It reads in three layers, and each one only when it is needed.</p>
<div class="viz" data-viz="lanes" data-k="levels"></div>
<p>Step through it. At the start there are only the headings in the window, about one hundred tokens each. Then you say &ldquo;check this invoice&rdquo;. That fits the heading of the invoice card, so now <b>this</b> one is opened. The other two stay closed. After that a program runs, and only its few lines of output come in, not its code. And the checklist is fetched because the card says so.</p>
<div class="tw"><table class="jt"><tr><th>Level</th><th>When it loads</th><th>Size</th></tr>
<tr><td>1. name and description</td><td>always, at start</td><td>about 100 tokens per skill</td></tr>
<tr><td>2. the body of <code>SKILL.md</code></td><td>when the skill is used</td><td>keep it under 5,000 tokens</td></tr>
<tr><td>3. other files and scripts</td><td>only if the steps point to them</td><td>scripts run, only their output is read</td></tr>
</table></div>
<p>This is called <b>progressive disclosure</b>, that is, showing something bit by bit. This is why you can have thirty skills without the desk becoming full. In a <code>CLAUDE.md</code> with thirty recipes you would have to carry them all in each request.</p>
<div class="tip">Use a skill when you notice you are pasting the same instructions for the third time.</div>
''', easy=True, files=['SKILL.md'], kw=['skill', 'SKILL.md', 'progressive disclosure', 'levels']),
    part('first', '🚀', 'Build your first skill in three steps', '''
<h3>The first card</h3>
<p>The first card in the box should be an easy one. Not the wedding cake. Pancakes.</p>
<p>Here is a skill that tells you what you have changed in your project. It is twelve lines long.</p>
<p class="key">Make a folder, put a <code>SKILL.md</code> with a description and steps in it, and then ask naturally or type <code>/</code> and the folder name.</p>
<ol class="steps"><li>Make a folder named after the skill in <code>~/.claude/skills/</code> (just for you) or <code>.claude/skills/</code> (for the team).</li>
<li>Create <code>SKILL.md</code> inside it with a <code>description</code> at the top and the steps below.</li>
<li>Start Claude Code and either ask naturally or type <code>/</code> and the folder name.</li></ol>
[[first]]
<p>Look at the file from the top. Between the two lines with <code>---</code> there is the heading: what it does, and then &ldquo;Use when…&rdquo; with three things that a person would really say. Under this there are the changes, then two sentences with instructions. The last one takes care of the case that there is nothing: &ldquo;say there are no uncommitted changes&rdquo;. A good card also says what to do when the eggs have run out.</p>
<p>And now the line with the exclamation mark. It is something special. <code>git diff HEAD</code> is a command that shows everything that has changed. Because of the <code>!</code> in front of it, Claude Code runs it <b>before</b> Claude sees the card. In its place there is then the real output. This is as if somebody had already put the ingredients beside the recipe.</p>
[[first-steps]]
<p>Try both ways. The first time you just ask, &ldquo;what did I change?&rdquo;, and see whether Claude finds the card by itself. The second time you call it by name. If the first does not work, the heading is not good enough yet, and in a moment we will get to that.</p>
''', easy=True, files=['~/.claude/skills/<name>/SKILL.md'], kw=['first skill', 'create skill', 'step by step', 'summarize-changes']),
    part('setup-shots', '📸', 'Set up a skill in Claude Code, with screenshots', '''
<h3>Four pictures of a kitchen</h3>
<p>A recipe with pictures is easier than one without. Here is a complete skill, from the empty folder to the first use, just as it looks on the screen.</p>
<p>The skill is called <code>pick-regression</code>. It belongs to a tester and answers the question which tests should be run after a change. What it does exactly comes further down. Here it is only about the hand movements.</p>
<p class="key">Check the version, make the folder and the files, try the script by hand, and only then call the skill in Claude Code.</p>
''' + shots('Set up the pick-regression skill in Claude Code', [
        ('term-version', 'Check Claude Code is installed', 'Open a terminal in your project folder and run <code>claude --version</code>. Any recent version works. Chapter 4 shows how to install it.'),
        ('term-skill-make', 'Make the folder and add the files', 'Create <code>.claude/skills/pick-regression/</code> with a <code>scripts</code> folder inside. Save <code>SKILL.md</code> and <code>scripts/map_tests.py</code> from the QA part of this chapter. <code>head</code> shows the front matter is at the very top.'),
        ('term-skill-run', 'Try the script on its own first', 'Run the script by hand on the files your branch changed. If it works here, it will work when Claude runs it. Notice it flags <code>shipping.py</code> because no test covers it.'),
        ('ui-cc-slash', 'Start Claude Code and call the skill', 'Run <code>claude</code>, type <code>/</code> and choose <code>/pick-regression</code> from the list. Or just ask "which tests should I run for this branch?" and Claude picks the skill from its description.'),
    ]) + '''
<p>The third picture is the one that most people would leave out. The script is started <b>by hand</b>, without Claude. If it does not run there, it does not run inside the skill either, and then you are looking for the mistake in the wrong place. A cook tastes the sauce before it goes on the plate.</p>
<div class="tip">If the skill does not show up, check three things: the file is named <code>SKILL.md</code> in capitals, the front matter starts on line 1 with <code>---</code>, and the folder is inside <code>.claude/skills/</code>. Run <code>/skills</code> to see every skill Claude Code found.</div>
<p>Of these three causes the first is the most common one. <code>skill.md</code> in small letters or <code>SKILLS.md</code> with an S looks right at a glance. And on some computers it even works, because they do not distinguish between capital and small letters, and then it fails with a colleague.</p>
''', easy=True, files=['.claude/skills/pick-regression/SKILL.md', 'scripts/map_tests.py'], kw=['setup skill', 'screenshots', 'step by step', 'install skill', '/skills']),
    part('where', '📍', 'Where skills live and how they get their name', '''
<h3>Whose box is it?</h3>
<p>There are recipe boxes that belong to one person. There are those that stand in the shared kitchen of a company. And there are recipe books that you buy.</p>
<p>With skills there are the same three, and one more for large organisations.</p>
<p class="key">Personal skills live in <code>~/.claude/skills/</code>, project skills in <code>.claude/skills/</code>, and the name of the folder becomes the command.</p>
<div class="tw"><table class="jt"><tr><th>Where</th><th>Path</th><th>Who gets it</th></tr>
<tr><td>Personal</td><td><code>~/.claude/skills/&lt;name&gt;/SKILL.md</code></td><td>you, in every project</td></tr>
<tr><td>Project</td><td><code>.claude/skills/&lt;name&gt;/SKILL.md</code></td><td>everyone who clones the repo</td></tr>
<tr><td>Plugin</td><td><code>&lt;plugin&gt;/skills/&lt;name&gt;/SKILL.md</code></td><td>anyone who installs it, as <code>/plugin:name</code></td></tr>
<tr><td>Organisation</td><td>the managed settings folder</td><td>everyone on managed machines</td></tr>
</table></div>
<p>Decide it with one question: who else should be able to do this? &ldquo;Write a diary entry in my style&rdquo; belongs to you. &ldquo;Make a release&rdquo; belongs to the team, so into the project, and with git it reaches everybody.</p>
<p>And if there are two with the same name, one from you and one from the project? Then yours is used. That is handy for trying something out, but it can also confuse you if you have long forgotten that you have one of your own.</p>
[[name-tree]]
<p>See how the folder <code>weekly-report</code> becomes the command <code>/weekly-report</code>. So give the folder the name you would like to type. Short, with hyphens, and with a verb if possible.</p>
<p>In the tree there is also an old acquaintance at the bottom, the folder <code>commands</code>. That is how it used to be done. It still works, but a single file cannot have a checklist and a script beside it.</p>
<div class="cl-name">There is no <code>skills.md</code> or <code>Skills.md</code> file. Each skill is its own folder, and the file inside is always named <code>SKILL.md</code> in capitals. The older <code>.claude/commands/&lt;name&gt;.md</code> files still work as simple slash commands, but new work should use skills because they can hold extra files.</div>
''', easy=True, files=['~/.claude/skills/', '.claude/skills/', '.claude/commands/'], kw=['skill locations', 'personal skills', 'project skills', 'command name', 'skills.md', '.claude/commands']),
    part('front', '🏷️', 'The front matter: what goes at the top', '''
<h3>The label on the jar</h3>
<p>In a cellar there are thirty jars. On one it says &ldquo;Jam&rdquo;. On another it says &ldquo;Quince jelly 2025, not very sweet, good with cheese&rdquo;. You are having visitors, there is cheese. Which jar do you take?</p>
<p>Claude is standing in front of the shelf in just the same way. It sees only the labels. If on yours it says &ldquo;Helps with invoices&rdquo;, it will probably reach past it when somebody writes &ldquo;can you look at whether this bill is right?&rdquo;.</p>
<p class="key">The <code>description</code> decides whether Claude finds the skill. Say what it does and when to use it, in the words people really type.</p>
<div class="vs"><div><b>😕 Weak description</b><code>Helps with invoices</code></div><div><b>😀 Strong description</b><code>Checks supplier invoices for arithmetic errors and missing details. Use when the user shares an invoice CSV or PDF, or asks to verify, audit or check an invoice.</code></div></div>
<p>Compare the two. The strong one has two sentences. The first says <b>what</b>: checks invoices for arithmetic errors and missing details. The second says <b>when</b>: &ldquo;Use when…&rdquo;, and then come the words that people use. Verify, audit, check. And the file types, because somebody perhaps just drops in a CSV and says &ldquo;please&rdquo;.</p>
<p>A good way to get there: write down how three different people would ask you for this work. Then take their words.</p>
<div class="tw"><table class="jt"><tr><th>Field</th><th>What it does</th></tr>
<tr><td><code>name</code></td><td>the command name. Defaults to the folder name.</td></tr>
<tr><td><code>description</code></td><td>what it does and when to use it. With <code>when_to_use</code>, cut at 1,536 characters in the listing.</td></tr>
<tr><td><code>when_to_use</code></td><td>extra trigger phrases or example requests</td></tr>
<tr><td><code>argument-hint</code>, <code>arguments</code></td><td>hint shown while typing, and names for each argument</td></tr>
<tr><td><code>disable-model-invocation</code></td><td><code>true</code>: only you can start it</td></tr>
<tr><td><code>user-invocable</code></td><td><code>false</code>: only Claude can use it, hidden from the menu</td></tr>
<tr><td><code>allowed-tools</code></td><td>tools Claude may use without asking while the skill runs</td></tr>
<tr><td><code>disallowed-tools</code></td><td>tools removed while the skill is active</td></tr>
<tr><td><code>model</code>, <code>effort</code></td><td>model and effort level while the skill is active</td></tr>
<tr><td><code>context</code>, <code>agent</code></td><td><code>context: fork</code> runs it in a subagent of the given type, in the background unless <code>background: false</code></td></tr>
<tr><td><code>paths</code></td><td>only use it automatically for matching files</td></tr>
<tr><td><code>hooks</code>, <code>shell</code></td><td>hooks while it runs, and <code>bash</code> or <code>powershell</code> for its commands</td></tr>
</table></div>
<p>You do not have to know this table by heart. For the first ten skills <code>name</code> and <code>description</code> are enough. But remember two of the others. <code>disable-model-invocation</code> means: only you may start this. And <code>allowed-tools</code> means: these tools may be used without asking. The two come in a moment.</p>
<p>The description has a limit. From 1,536 characters on it is cut off in the list. So put the most important thing at the beginning.</p>
''', files=['SKILL.md'], kw=['frontmatter', 'description', 'disable-model-invocation', 'user-invocable', 'allowed-tools', 'context fork', 'when_to_use']),
    part('args', '🔣', 'Arguments and live data', '''
<h3>The blanks on the card</h3>
<p>On some recipe cards it says: &ldquo;For ___ people.&rdquo; You fill in the number, and everything else follows from that.</p>
<p>A skill can have such blanks too. What you type after its name is put in there.</p>
<p class="key">Text after the skill name fills <code>$ARGUMENTS</code> or named blanks, and a line with an exclamation mark and a command is replaced by its live output.</p>
[[standup]]
<p>This card writes the daily report for a team meeting. There are two named blanks at the top, <code>person</code> and <code>day</code>. In the text they appear as <code>$person</code> and <code>$day</code>. And there are two commands that fetch something live: the changes since yesterday and the list of open tasks.</p>
<p>What does Claude get of it? Not the card, but the <b>filled-in</b> card:</p>
[[render]]
<p>Compare the two boxes line by line. <code>$person</code> has become &ldquo;Asha&rdquo;. The two commands have disappeared, and in their place there is what they found: two changes and two tasks. Claude does not have to go looking for anything. Everything is on the table, and it only has to write.</p>
<p>This also shows you where to look if a skill does something strange. Do not ask only whether the steps are right. Ask what has landed in the blanks. If the file <code>TODO.md</code> is empty, there will be nothing under &ldquo;Doing&rdquo;, and that is not Claude&rsquo;s fault.</p>
<div class="tw"><table class="jt"><tr><th>Placeholder</th><th>Becomes</th></tr>
<tr><td><code>$ARGUMENTS</code></td><td>everything typed after the name</td></tr>
<tr><td><code>$0</code>, <code>$ARGUMENTS[0]</code></td><td>the first word (use quotes for several words)</td></tr>
<tr><td><code>$person</code></td><td>a named argument from <code>arguments: [person, day]</code></td></tr>
<tr><td><code>${CLAUDE_SKILL_DIR}</code></td><td>the skill's own folder, for scripts</td></tr>
<tr><td><code>${CLAUDE_PROJECT_DIR}</code></td><td>the project root</td></tr>
</table></div>
<p>Note that counting begins at zero: <code>$0</code> is the first word, <code>$1</code> the second. If an argument consists of several words, put it in quotation marks, otherwise &ldquo;Asha Rao&rdquo; becomes two people.</p>
''', files=['SKILL.md'], kw=['$ARGUMENTS', '$0', 'arguments', 'dynamic context', '!command', 'CLAUDE_SKILL_DIR']),
    part('files', '📎', 'Supporting files and scripts', '''
<h3>The pocket calculator beside the recipe</h3>
<p>An experienced bookkeeper can add up a column of numbers in their head. They still use the calculator. Not because they cannot do it, but because on the hundredth invoice at half past five one mistake is enough.</p>
<p>Claude can do arithmetic too. But a small program does it <b>the same way every time</b>, and it costs almost nothing in the window, because only the result is read.</p>
<p class="key">Keep <code>SKILL.md</code> short, put details in files beside it, and let a script do the work that has to be exact.</p>
[[invoice-skill]]
<p>The card has three steps. The first runs the program and says something important in addition: &ldquo;Trust the script&rsquo;s arithmetic. Do not redo the sums yourself.&rdquo; The second opens a checklist. The third says what the answer should look like.</p>
[[checklist]]
<p>The checklist is in a file of its own. Why? Because it changes. When the payment terms change, somebody in accounting edits this one file and does not need to understand anything about the rest.</p>
[[totals]]
<p>Let us check the output with a pencil. Paper: 10 times 245 is 2,450. Staplers: 4 times 180 is 720. Markers: 12 times 35.50 is 426, but on the invoice it says 462. Two digits have been swapped. The correct total is 2,450 plus 720 plus 426, that is 3,596. The invoice says 3,632. The difference is 36, and precisely that is what the last line reports.</p>
<p>Swapped digits are the classic mistake when typing. People overlook them, because 462 looks just as sensible as 426. The program does not look at whether it is sensible. It multiplies.</p>
<p>And then Claude does what the program cannot do: it writes a friendly email to the supplier that says which line is wrong and by how much. Each does what they are good at.</p>
''', files=['SKILL.md', 'checklist.md', 'scripts/totals.py'], kw=['supporting files', 'scripts', 'reference files', '500 lines', 'invoice']),
    part('who', '🎛️', 'Who can start a skill', '''
<h3>Who is allowed to ring the bell?</h3>
<p>On a ship there is a bell for the alarm. Anybody may ring the one for dinner. The one for abandoning ship only the captain may ring, and for a good reason.</p>
<p>With skills it is the same. Some of them only read and answer. It does no harm if Claude reaches for one of those by itself. Others change something in the world: they send, delete, deploy.</p>
<p class="key">Set <code>disable-model-invocation: true</code> on every skill that has effects outside, so that only you can start it.</p>
<div class="tw"><table class="jt"><tr><th>Front matter</th><th>You can start it</th><th>Claude can start it</th><th>In context before use</th></tr>
<tr><td>(default)</td><td>yes</td><td>yes</td><td>the description</td></tr>
<tr><td><code>disable-model-invocation: true</code></td><td>yes</td><td>no</td><td>nothing</td></tr>
<tr><td><code>user-invocable: false</code></td><td>no</td><td>yes</td><td>the description</td></tr>
</table></div>
[[deploy]]
<p>This one brings a program to the customers. Imagine Claude decides by itself that now is a good moment, since the tests have just turned green. It would be logical, and it would be Friday evening at six. With the line in the heading that cannot happen. It does not even see the card.</p>
[[voice]]
<p>Here it is the other way round. This card is not something that you start. It is background knowledge: how the shop talks to its customers. <code>user-invocable: false</code> takes it out of your menu, and Claude fetches it whenever it writes something for customers.</p>
[[research]]
<p>And the third one sends somebody out. <code>context: fork</code> means that a helper with its own empty desk does the work. It normally runs in the background, so you can carry on in the meantime, and the result arrives when it is finished. The helper does not know your conversation. So everything it has to know must be on the card.</p>
<div class="warn"><code>allowed-tools</code> skips permission prompts while the skill runs. Read the <code>allowed-tools</code> of skills in a repository before you trust it.</div>
''', files=['SKILL.md'], kw=['disable-model-invocation', 'user-invocable', 'context fork', 'agent', 'side effects']),
    part('daily', '📅', 'Skills for daily work', '''
<h3>What you do every Friday</h3>
<p>If you are looking for a good first skill of your own, do not think of the difficult things. Think of what you do <b>every week</b> and find a little tiresome.</p>
<p class="key">The best skills are the boring jobs you repeat every week, because the steps are always the same and only the input changes.</p>
[[meeting]]
<p>After every meeting somebody has two pages of notes, and three days later nobody knows who wanted to do what. This card makes a table out of them. Look at two small sentences: &ldquo;If no owner is named, write Owner needed.&rdquo; And &ldquo;Use the names exactly as written.&rdquo; The first prevents Claude from guessing. The second prevents &ldquo;Jo&rdquo; from turning into &ldquo;John&rdquo;.</p>
[[commit]]
<p>The second is for people who work with git. It allows itself four commands and nothing else. In step two it says how a message is built: a short line, a blank line, then <b>why</b>. You have read this advice a hundred times, and on a tired evening you still write &ldquo;fix stuff&rdquo;. The card is never tired.</p>
<div class="scenario"><b>👩‍💼 Real scenario: an HR team</b>The team makes three skills: <code>offer-letter</code> (fills the template from a candidate sheet), <code>policy-answer</code> (answers staff questions using the policy files in the folder), and <code>exit-checklist</code>. New joiners get the same quality as the senior staff on day one.</div>
''', easy=True, files=['.claude/skills/meeting-actions/SKILL.md', '.claude/skills/commit/SKILL.md'], kw=['daily automation', 'meeting notes', 'commit message', 'skill examples']),
    part('qa-skills', '🧪', 'Skills for a QA engineer\'s day', '''
<h3>A tester&rsquo;s Tuesday</h3>
<p>Let us accompany Priya for a day. She tests the software of a small online shop. At ten there is a meeting, and a new wish of a customer lands on her desk. At half past twelve something breaks. At four a developer says that they are finished and asks what needs to be tested.</p>
<p>Three times a day she does something that she has done a hundred times before.</p>
<p class="key">Test cases, bug reports and choosing the tests to repeat are the same steps every time, so each of them becomes a skill.</p>
<div class="tw"><table class="jt"><tr><th>Time</th><th>Daily task</th><th>Skill</th><th>You type</th></tr>
<tr><td>10:00</td><td>Grooming: a new story arrives</td><td><code>test-cases</code></td><td><code>/test-cases SHOP-142</code> and paste the story</td></tr>
<tr><td>12:30</td><td>Testing: something breaks</td><td><code>bug-report</code></td><td>"I found a bug" and paste your notes or the log</td></tr>
<tr><td>16:00</td><td>A developer's branch is ready</td><td><code>pick-regression</code></td><td>"which tests should I run for this branch?"</td></tr>
</table></div>
<p>First, the test cases. Take the rule &ldquo;1 to 10 items per order&rdquo;. A beginner tests with 5. An experienced tester tests <b>at the edges</b>: 0, 1, 2 and 9, 10, 11. Mistakes live at the edges, as you have seen with the 499 rupees. The card asks for that each time.</p>
[[qa-cases]]
<p>Second, the bug report. A developer can do nothing with &ldquo;the basket doesn&rsquo;t work&rdquo;. This template has eight headings, and one sentence matters most: do not invent anything. If the browser is not known, it says &ldquo;Not given&rdquo;, and Priya is asked.</p>
[[qa-bug]]
<p>Third, the question at four o&rsquo;clock. All tests take 40 minutes, so which ones are really necessary? The first line with the exclamation mark fetches the list of the changed files. Then a script compares them with the tests.</p>
[[qa-pick]]
[[qa-map]]
<p>Two files have been changed. The script picks three tests, and for each of them it says why: because it has the same name, because it uses the changed file, or because it always runs. And at the end comes the sentence that is worth more than all the rest: <code>NO TESTS FOUND for app/cart/shipping.py</code>. Something that is not there is difficult for people to notice. The script notices it every time.</p>
<div class="scenario"><b>🛒 Real scenario: a sale weekend</b>Before a festival sale, Priya's team changes delivery charges. The script picks three test files to run and also prints <code>NO TESTS FOUND for app/cart/shipping.py</code>. Priya writes a test for the new free delivery rule before the code goes live, not after a customer complains.</div>
<div class="tip">Pair these skills with the QA rules from Chapter 6. The skill says <b>what to do</b>. The rule in <code>.claude/rules/qa/</code> says <b>how your team does it</b>, such as the test case ID format, and loads only when Claude touches test files.</div>
''', easy=True, files=['.claude/skills/test-cases/SKILL.md', '.claude/skills/bug-report/SKILL.md', '.claude/skills/pick-regression/SKILL.md'], kw=['QA skills', 'test cases', 'bug report', 'regression', 'tester', 'boundary values', 'daily QA']),
    part('dev-skills', '👩‍💻', 'Skills for a developer\'s day', '''
<h3>A developer&rsquo;s week</h3>
<p>On the other side of the desk sits Sam. In the morning he fetches a ticket. In the afternoon he wants to know whether his change is any good. On Friday somebody asks what is actually new in this version.</p>
<p class="key">Fix an issue, review a branch, write the release notes: three cards cover the loop that a developer goes through every week.</p>
<div class="tw"><table class="jt"><tr><th>Time</th><th>Daily task</th><th>Skill</th><th>Who can start it</th></tr>
<tr><td>09:30</td><td>Pick up a bug ticket</td><td><code>fix-issue</code></td><td>only you, with <code>/fix-issue 214</code></td></tr>
<tr><td>15:00</td><td>Check your branch before opening a PR</td><td><code>pr-review</code></td><td>you or Claude</td></tr>
<tr><td>Friday</td><td>Write the notes for a release</td><td><code>release-notes</code></td><td>you or Claude</td></tr>
</table></div>
[[dev-fix]]
<p>Look at the order. First a test that <b>fails</b>, only then the repair. That sounds the wrong way round. But if the test fails first and then turns green, you know that it really tests this mistake. If you write it afterwards, it is green from the beginning, and you will never know whether it would have found anything. And only Sam can start this card, because it changes code.</p>
[[dev-review]]
<p>The review runs with a helper that has not seen the conversation. That is no accident. Whoever has written a text reads over their own mistakes, because they know what they meant. The helper reads only the change. It is the colleague from the next room who has no idea and therefore asks the right questions.</p>
[[dev-release]]
<p>And the third turns forty short technical notes into three lists that a customer understands. The call reads almost like a sentence: <code>/release-notes v1.4.0 v1.5.0</code>.</p>
<div class="tw"><table class="jt"><tr><th>Skill</th><th>Front matter that matters</th><th>Why</th></tr>
<tr><td><code>fix-issue</code></td><td><code>disable-model-invocation: true</code></td><td>it edits code, so only you start it</td></tr>
<tr><td><code>pr-review</code></td><td><code>context: fork</code>, <code>agent: Explore</code></td><td>a fresh, read only reviewer</td></tr>
<tr><td><code>release-notes</code></td><td><code>arguments: [from, to]</code></td><td>clear names instead of <code>$0</code> and <code>$1</code></td></tr></table></div>
''', files=['.claude/skills/fix-issue/SKILL.md', '.claude/skills/pr-review/SKILL.md', '.claude/skills/release-notes/SKILL.md'], kw=['developer skills', 'fix issue', 'PR review', 'release notes', 'daily developer', 'code review']),
    part('upload', '☁️', 'Skills in claude.ai and the API', '''
<h3>The card goes on a journey</h3>
<p>So far your cards have been in a folder on your computer. But the format does not belong to Claude Code alone. In claude.ai, where one chats in the browser, you can use the same card.</p>
<p>For the journey there are stricter rules, as at an airport.</p>
<p class="key">Zip the folder, upload it in claude.ai, and use only the six fields that the open Agent Skills format knows.</p>
<ul><li>Only six front matter fields: <code>name</code>, <code>description</code>, <code>license</code>, <code>compatibility</code>, <code>metadata</code>, <code>allowed-tools</code>.</li>
<li><code>name</code>: up to 64 characters, lowercase letters, numbers and hyphens, and it may not contain "anthropic" or "claude".</li>
<li><code>description</code>: not empty, up to 1,024 characters, no XML tags.</li>
<li>Claude Code only features such as <code>!`command`</code> do not work in claude.ai or the API.</li></ul>
<p>So a card with <code>argument-hint</code> in it is rejected. That is a pity but easy to solve: take out the field for the upload. And a line with the exclamation mark does nothing there, because there is no project on whose files a command could run.</p>
[[zip]]
<p>Pack the <b>folder</b> and not only the file. That is mistake number one. In the ZIP you first have to see <code>pick-regression/</code>, and in it the file.</p>
''' + shots('Upload a skill to claude.ai', [
        ('term-skill-zip', 'Zip the skill folder', 'Zip the <b>folder</b>, not just the file inside it. <code>unzip -l</code> shows <code>pick-regression/SKILL.md</code> at the top of the ZIP, which is what claude.ai expects.'),
        ('ui-capabilities', 'Turn on code execution', 'Skills need it. On Free, Pro, Max and Ultra open <b>Settings</b>, then <b>Capabilities</b>, and turn on <b>Code execution and file creation</b>, called <b>Create and edit files</b> in the newer layout. On Team and Enterprise an owner turns on skills for the organisation first.'),
        ('ui-skills-upload', 'Upload the ZIP file', 'In the newer layout click <b>Plugins</b> in the sidebar, then <b>Add</b>, then <b>Upload plugin</b>. The picture shows the older layout: <b>Customize</b>, <b>Skills</b>, <b>+</b>, <b>+ Create skill</b>, <b>Upload a skill</b>.'),
        ('ui-skills-list', 'Check it is switched on', 'The skill appears in your list with a toggle. It stays private to you until you share it. Now ask for the task in any chat.'),
    ]) + '''
<p>The names of the menus are changing at the moment. In the newer layout there is <b>Plugins</b> at the side, then <b>Add</b>, then <b>Upload plugin</b>. If you still see <b>Customize</b> there, take the way shown in the pictures. Nothing else is different.</p>
<p>With a Team or Enterprise plan you can share a card with colleagues. They can use it but not change it, and if you improve it, they get the new version by themselves. And if you sign in to Claude Code with the same account, it finds the skills from claude.ai as well.</p>
''', files=['SKILL.md', 'skill.zip'], kw=['claude.ai upload', 'Skills API', 'Agent Skills spec', 'zip', 'name rules']),
    part('tips', '💡', 'Make skills that work every time', '''
<h3>Which cards get dog-eared</h3>
<p>In every recipe box there are three cards with grease stains, and forty that nobody has touched for years. The three with the stains have something in common. They are short, they say what they are for, and somebody has scribbled on them: &ldquo;less sugar!&rdquo;</p>
<p class="key">A good skill is found by its description, puts the key steps first, uses a script for exact work and is improved after every real use.</p>
<ul><li><b>Description first.</b> If a skill does not trigger, add the words people really use to its description.</li>
<li><b>Key steps at the top.</b> After compaction a skill keeps only its first 5,000 tokens.</li>
<li><b>Say what to do</b>, not long reasons. The body stays in context once loaded, so every line has a cost.</li>
<li><b>Scripts for exact work</b> like sums, dates and file conversions.</li>
<li><b>Test it</b> with three real requests, then fix the description or steps. The <code>skill-creator</code> plugin can run tests on a skill for you.</li>
<li><code>/skills</code> lists every skill, and you can sort by token cost to find heavy ones.</li></ul>
<p>The point with the test is the one that is skipped most often. Take three real requests, not invented ones. Try them. One of the three will go wrong, and it will show you exactly the sentence that is missing.</p>
<h3>A second example: the lost property desk in Girona</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>At the bus station of a town near Girona there is a small office for lost property. Núria works there with two colleagues. Every day about thirty things come in and twenty emails: &ldquo;I&rsquo;ve lost a blue umbrella, on Tuesday, I think.&rdquo; The answers take two hours a day.</p>
<p>Núria writes a card, <code>lost-item-reply</code>. On the first try she writes everything into it that she knows: opening hours, fees, the history of the office, what to do with keys, with telephones, with animals. 700 lines. Claude finds it and answers, but slowly, and in one answer to a lost umbrella it explains what happens with guinea pigs.</p>
<p>Her colleague Pau has an idea from the shelf behind them. &ldquo;We&rsquo;ve got a drawer for keys and one for phones,&rdquo; he says. &ldquo;Why don&rsquo;t you do the same?&rdquo; So the card shrinks to 40 lines. In it are the steps: search the list, answer in the language of the email, never confirm that something is there but <b>ask for a detail</b> which only the owner knows. For keys, telephones and animals there are three files beside it.</p>
<p>The rule about the detail is important to Núria. In the past somebody wrote &ldquo;a black wallet?&rdquo;, the office wrote back &ldquo;yes, with 60 euros in it&rdquo;, and three people came to fetch it.</p>
<p>The searching is done by a small script. It goes through the list by date and by kind and prints at most five hits. Before that Claude had read the whole list, 2,400 rows, and once it had simply overlooked a scarf.</p>
<p>After a week she notices something else. The emails say &ldquo;anorak&rdquo;, &ldquo;raincoat&rdquo;, &ldquo;jacket&rdquo;, and the card says only &ldquo;clothing&rdquo;. It is not always found. So she adds the words that people really write to the description. She takes them from the last hundred emails.</p>
<p>She does not let it send anything. The card writes a draft, a human being reads it and presses the button. &ldquo;Two hours have turned into twenty-five minutes,&rdquo; she tells her boss. He wants to know how many she would like to have now. She thinks about it. &ldquo;Two more,&rdquo; she says. &ldquo;The rest we do too rarely.&rdquo;</p>
<h3>A wrong belief: a longer card makes for better work</h3>
<p>A card that is opened lies on the desk until the end of the conversation. Every line costs with each further message, and in 700 lines the five important ones get lost. If you need more, put it beside the card and refer to it. Under 500 lines is the upper limit. Under 50 is a good start.</p>
<h3>What you should take with you</h3>
<p>A skill is a recipe card: a heading that says when, and steps that say how. Claude reads only the headings and opens a card if it fits. So the heading is the most important sentence. What has to be exact is done by a script. What has effects outside is started only by you. And what you find boring every week is the best candidate.</p>
<p>Something for today: when you copy a long instruction into the chat for the third time, stop. Save exactly this text as <code>SKILL.md</code> in a folder with a good name, and write one sentence above it that begins with &ldquo;Use when&rdquo;.</p>
''', easy=True, files=['SKILL.md'], kw=['skill tips', 'testing skills', '/skills', 'skill-creator', 'troubleshooting']),
]

LANES = {
    'levels': {'t': 'How Claude reads a skill, layer by layer', 's': 'Step through a request that needs the invoice skill.', 'code': 'session starts\nuser: "check this invoice"\nClaude opens SKILL.md\nClaude runs scripts/totals.py\nClaude opens checklist.md',
               'lanes': ['In the context window', 'Still on disk'], 'tone': [2, 4],
               'steps': [{'l': 1, 'v': [['invoice-checker: description', 'weekly-report: description', 'brand-voice: description'], ['SKILL.md bodies', 'checklist.md', 'scripts/']], 'm': 'At start, only names and descriptions load: about 100 tokens each.'},
                         {'l': 2, 'v': [['invoice-checker: description', 'weekly-report: description', 'brand-voice: description', 'user: check this invoice'], ['SKILL.md bodies', 'checklist.md', 'scripts/']], 'm': 'The request matches the invoice description.'},
                         {'l': 3, 'v': [['descriptions', 'user request', 'invoice-checker SKILL.md'], ['other SKILL.md bodies', 'checklist.md', 'scripts/']], 'm': 'Only that skill\'s body is loaded.'},
                         {'l': 4, 'v': [['descriptions', 'user request', 'invoice-checker SKILL.md', 'output of totals.py'], ['other SKILL.md bodies', 'checklist.md', 'script code']], 'm': 'The script runs. Only its short output enters the context, never its code.'},
                         {'l': 5, 'v': [['descriptions', 'user request', 'invoice-checker SKILL.md', 'output of totals.py', 'checklist.md'], ['other SKILL.md bodies', 'script code']], 'm': 'The checklist is read because SKILL.md pointed to it.'}]},
}

INFO = {'title': 'Skills: teach a task once, use it forever', 'panels': [
    panel([['e', '📁'], ['t', '<name>/SKILL.md', {'b': 1}]], 'A folder', 'SKILL.md plus any helper files.', 'The folder name becomes /name.'),
    panel([['e', '🏷️'], ['t', 'description: ... Use when ...', {'b': 1, 'size': 11}]], 'The description', 'Decides when Claude uses it.', 'Use the words people really type.'),
    panel([['e', '🔣'], ['t', '$ARGUMENTS  !`cmd`', {'b': 1}]], 'Arguments and live data', 'Fill in what you typed and real command output.', 'Claude reads facts, not guesses.'),
    panel([['e', '🎛️'], ['t', 'disable-model-invocation', {'b': 1, 'size': 11}]], 'Control', 'Choose who can start it.', 'Side effects: only you.')],
    'remember': 'Description says when, body says how, scripts do exact work.'}

REAL = [
    ['🧾', 'A finance team', 'An invoice-checker skill with a Python script catches a Rs 4,000 overbilling in its first week, because the script never miscounts.'],
    ['🧑‍💻', 'A developer team', 'A commit skill with allowed-tools for git means every commit message follows the same format without anyone reminding anyone.'],
    ['📣', 'A marketing team', 'A brand-voice skill that only Claude can use keeps every email, post and product page in one voice.'],
    ['🧪', 'A QA team', 'A test-cases skill gives every tester the same table with boundary values, so a new joiner writes test cases as complete as a senior tester on day one.'],
    ['🚀', 'A product team', 'A pick-regression skill tells them which tests to run for each branch and flags changed files with no tests, before the release, not after.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter builds skills step by step: the SKILL dot md file, where it lives, its front matter, arguments, scripts, who can start it and uploading it to claude dot ai.',
        'यह अध्याय skills कदम दर कदम बनाता है: SKILL.md, उसकी जगह, front matter, arguments, scripts और upload।',
        'ಈ ಅಧ್ಯಾಯ skills ಹಂತ ಹಂತವಾಗಿ ಕಟ್ಟುತ್ತದೆ: SKILL.md, ಸ್ಥಳ, front matter, arguments, scripts, upload.',
        'ଏହି ଅଧ୍ୟାୟ skills ପାଦେ ପାଦେ ତିଆରି କରେ: SKILL.md, ସ୍ଥାନ, front matter, arguments, scripts, upload.',
        'يبني هذا الفصل المهارات خطوة بخطوة: ملف SKILL.md ومكانه والترويسة والوسائط والسكربتات والرفع.',
        'Dieses Kapitel baut Skills Schritt für Schritt: SKILL.md, Speicherort, Frontmatter, Argumente, Skripte und Upload.'),
    say('what', 'What a skill is', 'A skill is a folder with SKILL dot md. Claude reads only the description at first, the body when needed, and other files only if pointed to.',
        'Skill एक folder है जिसमें SKILL.md है। पहले सिर्फ description, फिर ज़रूरत पर बाकी।',
        'Skill ಎಂದರೆ SKILL.md ಇರುವ folder. ಮೊದಲು description ಮಾತ್ರ, ನಂತರ ಉಳಿದವು.',
        'Skill ହେଉଛି SKILL.md ଥିବା folder. ପ୍ରଥମେ description, ପରେ ବାକି।',
        'المهارة مجلد فيه SKILL.md. يُقرأ الوصف أولًا ثم المحتوى عند الحاجة.',
        'Ein Skill ist ein Ordner mit SKILL.md. Erst die Beschreibung, der Rest bei Bedarf.'),
    say('first', 'First skill', 'Make a folder in the skills directory, write SKILL dot md with a description and steps, then ask naturally or type slash and its name.',
        'Skills directory में folder बनाएं, SKILL.md लिखें, फिर /name से चलाएं।',
        'Skills directory ನಲ್ಲಿ folder ಮಾಡಿ, SKILL.md ಬರೆಯಿರಿ, /name ಬಳಸಿ.',
        'Skills directory ରେ folder କରନ୍ତୁ, SKILL.md ଲେଖନ୍ତୁ, /name ଚଲାନ୍ତୁ।',
        'أنشئ مجلدًا واكتب SKILL.md ثم اطلبه أو اكتب / واسمه.',
        'Ordner anlegen, SKILL.md schreiben, dann normal fragen oder /Name tippen.'),
    say('where', 'Locations', 'Personal skills go in the home dot claude skills folder, team skills in the project. There is no single skills dot md file.',
        'Personal skills ~/.claude/skills में, team skills project में। कोई skills.md file नहीं।',
        'Personal skills ~/.claude/skills ನಲ್ಲಿ, team skills project ನಲ್ಲಿ. skills.md ಇಲ್ಲ.',
        'Personal skills ~/.claude/skills ରେ, team skills project ରେ। skills.md ନାହିଁ।',
        'المهارات الشخصية في ~/.claude/skills ومهارات الفريق في المشروع. لا يوجد ملف skills.md.',
        'Persönliche Skills in ~/.claude/skills, Team-Skills im Projekt. Eine skills.md gibt es nicht.'),
    say('front', 'Front matter', 'The description decides when Claude uses a skill. Other fields control the name, arguments, tools, model and who can start it.',
        'Description तय करता है कि skill कब चले। बाकी fields नाम, tools और model तय करते हैं।',
        'Description skill ಯಾವಾಗ ಬಳಕೆ ಎಂದು ನಿರ್ಧರಿಸುತ್ತದೆ.',
        'Description ସ୍ଥିର କରେ skill କେବେ ଚାଲିବ।',
        'الوصف يحدد متى تُستخدم المهارة، وبقية الحقول تضبط الاسم والأدوات والنموذج.',
        'Die Beschreibung entscheidet, wann der Skill genutzt wird.'),
    say('args', 'Arguments', 'Dollar ARGUMENTS holds what you typed. Lines with an exclamation mark command are replaced by real command output before Claude reads them.',
        '$ARGUMENTS में आपका लिखा होता है। ! command की जगह असली output आता है।',
        '$ARGUMENTS ನಲ್ಲಿ ನೀವು ಟೈಪ್ ಮಾಡಿದ್ದು. ! command ಬದಲು ನಿಜ output.',
        '$ARGUMENTS ରେ ଆପଣ ଲେଖିଥିବା। ! command ବଦଳରେ ପ୍ରକୃତ output.',
        '$ARGUMENTS تحمل ما كتبته، وأسطر الأوامر تُستبدل بمخرجاتها الحقيقية.',
        '$ARGUMENTS enthält deine Eingabe. Befehlszeilen werden durch echte Ausgabe ersetzt.'),
    say('files', 'Supporting files', 'Keep SKILL dot md short. Put details in other files and exact work in scripts. Scripts run, only their output is read.',
        'SKILL.md छोटा रखें। विवरण दूसरी files में और सटीक काम scripts में।',
        'SKILL.md ಚಿಕ್ಕದು. ವಿವರ ಇತರ files ನಲ್ಲಿ, ನಿಖರ ಕೆಲಸ scripts ನಲ್ಲಿ.',
        'SKILL.md ଛୋଟ ରଖନ୍ତୁ। ବିବରଣୀ ଅନ୍ୟ files ରେ, ସଠିକ୍ କାମ scripts ରେ।',
        'اجعل SKILL.md قصيرًا وضع التفاصيل في ملفات أخرى والعمل الدقيق في سكربتات.',
        'SKILL.md kurz halten, Details in andere Dateien, exakte Arbeit in Skripte.'),
    say('who', 'Who starts it', 'Disable model invocation means only you can start it. User invocable false means only Claude can use it.',
        'disable-model-invocation से सिर्फ आप, user-invocable false से सिर्फ Claude।',
        'disable-model-invocation ಆದರೆ ನೀವು ಮಾತ್ರ, user-invocable false ಆದರೆ Claude ಮಾತ್ರ.',
        'disable-model-invocation ହେଲେ କେବଳ ଆପଣ, user-invocable false ହେଲେ କେବଳ Claude.',
        'disable-model-invocation يعني أنت فقط، وuser-invocable false يعني Claude فقط.',
        'disable-model-invocation: nur du. user-invocable false: nur Claude.'),
    say('setup-shots', 'Setup with screenshots', 'Check Claude Code is installed, make the skill folder, try the script by hand, then call the skill with slash and its name.',
        'Claude Code जांचें, skill folder बनाएं, script खुद चलाकर देखें, फिर /name से skill चलाएं।',
        'Claude Code ಪರಿಶೀಲಿಸಿ, skill folder ಮಾಡಿ, script ಪ್ರಯತ್ನಿಸಿ, ನಂತರ /name ಬಳಸಿ.',
        'Claude Code ଯାଞ୍ଚ କରନ୍ତୁ, skill folder କରନ୍ତୁ, script ଚଳାଇ ଦେଖନ୍ତୁ, ପରେ /name ବ୍ୟବହାର କରନ୍ତୁ।',
        'تحقق من Claude Code وأنشئ مجلد المهارة وجرّب السكربت ثم استدعِ المهارة باسمها.',
        'Claude Code prüfen, Skill-Ordner anlegen, Skript von Hand testen, dann den Skill mit /Name starten.'),
    say('daily', 'Daily skills', 'Start with jobs you already do every week, like meeting notes to actions and commit messages.',
        'हर हफ्ते के कामों से शुरू करें, जैसे meeting notes और commit messages।',
        'ಪ್ರತಿ ವಾರದ ಕೆಲಸಗಳಿಂದ ಆರಂಭಿಸಿ.',
        'ପ୍ରତି ସପ୍ତାହର କାମରୁ ଆରମ୍ଭ କରନ୍ତୁ।',
        'ابدأ بمهام أسبوعية مثل محاضر الاجتماعات ورسائل الإيداع.',
        'Beginne mit wöchentlichen Aufgaben wie Meeting-Notizen und Commit-Nachrichten.'),
    say('qa-skills', 'QA skills', 'A tester can keep three skills: test cases from a story with boundary values, bug reports anyone can repeat, and picking regression tests for a branch with a script.',
        'Tester के तीन skills: story से test cases, साफ bug report, और branch के लिए regression tests चुनना।',
        'Tester ಗೆ ಮೂರು skills: story ಇಂದ test cases, ಸ್ಪಷ್ಟ bug report, regression tests ಆಯ್ಕೆ.',
        'Tester ପାଇଁ ତିନି skills: story ରୁ test cases, ସ୍ପଷ୍ଟ bug report, regression tests ବାଛିବା।',
        'للمختبر ثلاث مهارات: حالات اختبار من القصة وتقارير أخطاء واضحة واختيار اختبارات الانحدار.',
        'Drei Skills für Tester: Testfälle aus einer Story, klare Fehlerberichte und die Auswahl der Regressionstests.'),
    say('dev-skills', 'Developer skills', 'A developer can keep three skills: fix an issue with a failing test first, review a branch in a fresh helper, and write release notes from git history.',
        'Developer के तीन skills: पहले failing test से issue ठीक करना, branch review, और release notes।',
        'Developer ಗೆ ಮೂರು skills: issue ಸರಿಪಡಿಸುವುದು, branch review, release notes.',
        'Developer ପାଇଁ ତିନି skills: issue ଠିକ୍ କରିବା, branch review, release notes.',
        'للمطور ثلاث مهارات: إصلاح المشكلة باختبار فاشل أولًا ومراجعة الفرع وملاحظات الإصدار.',
        'Drei Skills für Entwickler: Issue mit fehlschlagendem Test zuerst beheben, Branch prüfen, Release Notes schreiben.'),
    say('upload', 'Uploading', 'Zip the skill folder, turn on code execution, then in claude dot ai open Plugins, Add, and upload it. Only six front matter fields are allowed and the name must be lowercase.',
        'claude.ai और API सिर्फ छह fields मानते हैं, नाम lowercase हो।',
        'claude.ai ಮತ್ತು API ಆರು fields ಮಾತ್ರ, ಹೆಸರು lowercase.',
        'claude.ai ଓ API କେବଳ ଛଅଟି fields, ନାମ lowercase.',
        'claude.ai والواجهة البرمجية تقبلان ستة حقول فقط، والاسم بحروف صغيرة.',
        'claude.ai und die API akzeptieren nur sechs Felder, der Name klein geschrieben.'),
    say('tips', 'Tips', 'Write a strong description, put key steps first, use scripts for exact work, and test with real requests.',
        'मज़बूत description, ज़रूरी कदम ऊपर, scripts और असली परीक्षण।',
        'ಬಲವಾದ description, ಮುಖ್ಯ ಹಂತ ಮೇಲೆ, scripts, ನಿಜ ಪರೀಕ್ಷೆ.',
        'ଶକ୍ତ description, ମୁଖ୍ୟ ପାଦ ଉପରେ, scripts, ପ୍ରକୃତ ପରୀକ୍ଷା।',
        'وصف قوي وخطوات مهمة أولًا وسكربتات واختبار حقيقي.',
        'Starke Beschreibung, wichtige Schritte zuerst, Skripte und echte Tests.'),
    say('practice', 'Practice', 'Practise reading front matter, filling arguments and checking skill names in code.',
        'Front matter पढ़ने, arguments भरने और नाम जांचने का अभ्यास।',
        'Front matter, arguments ಮತ್ತು ಹೆಸರು ಪರಿಶೀಲನೆಯ ಅಭ್ಯಾಸ.',
        'Front matter, arguments ଓ ନାମ ଯାଞ୍ଚର ଅଭ୍ୟାସ।',
        'تدرّب على قراءة الترويسة وملء الوسائط وفحص الأسماء.',
        'Übe Frontmatter lesen, Argumente füllen und Namen prüfen.'),
]

QUIZ = [
    quiz('e', 'What is the file inside every skill folder called?', ['SKILL.md', 'skills.md', 'skill.json', 'README.md'], 0, 'Capital letters.', 'Each skill is a folder containing SKILL.md.'),
    quiz('e', 'Where do personal skills for all your projects go?', ['~/.claude/skills/<name>/', '.claude/skills/<name>/', 'CLAUDE.md', '.mcp.json'], 0, 'Home folder.', 'Personal skills load in every project on your machine.'),
    quiz('e', 'Which field helps Claude decide when to use a skill?', ['description', 'license', 'shell', 'metadata'], 0, 'It says when.', 'Write the main use first, with words people really type.'),
    quiz('m', 'Before a skill is used, what is in Claude\'s context?', ['Its name and description', 'The whole folder', 'Only its scripts', 'Nothing at all'], 0, 'Level 1.', 'Bodies and files load only when needed.'),
    quiz('m', 'You run /fix-issue 123. What does $ARGUMENTS become?', ['123', 'fix-issue', 'The whole skill', 'Nothing'], 0, 'What follows the name.', 'Everything typed after the skill name.'),
    quiz('m', 'Which setting stops Claude from starting a deploy skill by itself?', ['disable-model-invocation: true', 'user-invocable: false', 'context: fork', 'model: haiku'], 0, 'Model invocation.', 'Only you can start it with /deploy.'),
    quiz('h', 'What does !`git diff HEAD` do inside a skill?', ['Runs the command first and pastes its output in', 'Shows the command to Claude', 'Deletes the diff', 'Asks Claude to run it later'], 0, 'Dynamic context.', 'Claude receives the real output, not the command.'),
    quiz('h', 'Why put sums in a script instead of asking Claude to add up numbers?', ['Scripts give the same exact result every time and cost little context', 'Claude cannot add', 'Scripts are required', 'It is faster to type'], 0, 'Deterministic.', 'Only the script output is read, and the arithmetic never varies.'),
    quiz('x', 'A skill with argument-hint fails to upload to claude.ai. Why?', ['argument-hint is not one of the six allowed upload fields', 'The ZIP is too small', 'Skills cannot be uploaded', 'The description is too short'], 0, 'Stricter format.', 'Uploads allow name, description, license, compatibility, metadata and allowed-tools.'),
    quiz('m', 'A QA skill must work out which tests to run for changed files. Where should the matching logic go?', ['In a script the skill runs', 'In the description', 'In CLAUDE.md', 'Nowhere, Claude will guess'], 0, 'Exact work.', 'A script gives the same exact answer every time and only its output enters the context.'),
    quiz('h', 'Why does the fix-issue skill set disable-model-invocation: true?', ['It changes code, so only you should start it', 'It makes the skill faster', 'It hides the skill from /skills', 'It is required for arguments'], 0, 'Side effects.', 'Claude will not start it by itself just because an issue number came up in chat.'),
    quiz('h', 'Why does pr-review use context: fork?', ['The review runs in a fresh helper that sees only the diff', 'It forks the git repository', 'It makes a copy of the skill', 'It lets two people use it'], 0, 'A fresh context.', 'The reviewer is not biased by the chat where the code was written.'),
    quiz('e', 'In claude.ai, where do you upload a skill ZIP?', ['Plugins, Add, Upload plugin (older layout: Customize, Skills)', 'Settings, Billing', 'Projects, Files', 'It cannot be uploaded'], 0, 'In the sidebar.', 'Turn on code execution first, then upload the ZIP under Plugins, or under Customize and Skills in the older layout.'),
    quiz('x', 'Which name is valid for a claude.ai upload?', ['invoice-checker', 'Invoice Checker', 'claude-helper', 'my_skill!'], 0, 'Lowercase, hyphens, no reserved words.', 'Spaces, capitals, symbols and the word claude are not allowed.'),
]

CALC = [
    calc('e', 'You have 12 skills with descriptions of about 100 tokens each. How many tokens before any is used?', '1200', 'Multiply.', ['<span class="eq">12 × 100 = 1,200</span>'], alt=['1,200']),
    calc('e', 'In /migrate SearchBar JavaScript TypeScript, what is $2?', 'TypeScript', 'Count from zero.', ['$0 is SearchBar, $1 is JavaScript, $2 is TypeScript.']),
    calc('m', 'What computed total did totals.py print for inv-001.csv?', '3596', 'Read the output.', ['<span class="eq">2,450 + 720 + 426 = 3,596</span>'], alt=['3596.00', '3,596']),
    calc('m', 'Whiteboard markers: 12 at 35.50. What should the line amount be?', '426', 'qty times rate.', ['<span class="eq">12 × 35.50 = 426.00</span>'], alt=['426.00']),
    calc('h', 'The invoice stated 462.00 for the markers. By how much is that line overbilled?', '36', 'Stated minus correct.', ['<span class="eq">462 − 426 = 36</span>'], alt=['36.00']),
    calc('m', 'A story says "1 to 10 items per order". Boundary testing checks just below, on and just above each edge. How many values is that?', '6', 'Two edges, three values each.', ['Lower edge: 0, 1, 2. Upper edge: 9, 10, 11.', '<span class="eq">2 × 3 = 6</span>']),
    calc('h', 'map_tests.py picked how many test files for the branch above?', '3', 'Read the run output.', ['test_checkout_api.py, test_health.py and test_pricing.py.']),
    calc('x', 'What is the longest description, in characters, that a claude.ai skill upload accepts?', '1024', 'From the spec.', ['Up to 1,024 characters, not empty, no XML tags.'], alt=['1,024']),
]

EX = []

T = {
    'slug': 'claude-skills', 'title': 'Skills: Build SKILL.md Step by Step', 'short': 'Skills', 'emoji': '🧰', 'module': MODULE, 'minutes': 28,
    'lead': 'Build a skill from an empty folder with a screenshot for every step, learn where skills live and how they are named, every front matter field, arguments and live command output, supporting files and scripts, who can start a skill, ready to copy skills for a QA engineer\'s day and a developer\'s day, and how to upload a skill to claude.ai.',
    'plain': 'A skill is a recipe card for Claude. You write the steps once in a file called SKILL.md, and Claude follows the card whenever that job comes up.',
    'desc': 'Claude skills explained: SKILL.md, progressive disclosure, skill locations, frontmatter fields, $ARGUMENTS, dynamic context, scripts, disable-model-invocation, claude.ai upload rules.',
    'summary': 'What a skill is and its three loading levels, a first skill in three steps, personal, project and plugin locations and command names, every front matter field with good and weak descriptions, arguments and dynamic context with what Claude receives, supporting files and a Python script checking a real invoice, invocation control, daily work skills, QA skills for test cases, bug reports and picking regression tests with a real Python script, developer skills to fix issues, review a branch and write release notes, a screenshot guide for Claude Code and for claude.ai uploads, the claude.ai upload rules, and tips for reliable skills.',
    'keywords': ['skills', 'SKILL.md', 'Skills.md', 'frontmatter', 'description', '$ARGUMENTS', 'dynamic context', 'allowed-tools', 'disable-model-invocation', 'user-invocable', 'context fork', 'claude.ai upload', 'Agent Skills', 'progressive disclosure', 'QA skills', 'developer skills', 'test cases', 'bug report', 'regression', 'screenshots'],
    'parts': PARTS, 'codes': CODES, 'lanes': LANES, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
