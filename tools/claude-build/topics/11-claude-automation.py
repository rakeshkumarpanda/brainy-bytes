# Chapter 11: daily automation. Plugins that bundle everything, claude -p in scripts, structured output,
# GitHub Actions, schedules and a set of ready to use daily recipes.
from ckit import part, test, show, md, cli, prompt, js_, say, quiz, calc, panel

MODULE = ('🛠️', 'Claude Code and its files', 'claude-code-files', 'Claude Code step by step, and exactly what goes in CLAUDE.md, rules, skills, settings, hooks, agents and MCP files.')

MANIFEST = '''
{
  "name": "team-toolkit",
  "description": "Our review agent, release notes skill, format hook and docs MCP server",
  "version": "1.0.0",
  "author": { "name": "Platform team" }
}
'''

SKILL = '''
---
name: release-notes
description: Write release notes from the git log since the last tag. Use when asked for release notes or a changelog.
disable-model-invocation: true
---

1. Run `git describe --tags --abbrev=0` to find the last tag.
2. Run `git log <tag>..HEAD --oneline`.
3. Group commits into Added, Changed and Fixed. Skip merge commits.
4. Write each line for a customer, not a developer.
'''

HOOKS = '''
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Edit|Write",
        "hooks": [{ "type": "command", "command": "ruff format \\"$CLAUDE_PROJECT_DIR\\"/src" }]
      }
    ]
  }
}
'''

READ_JSON = r'''
# read_result.py: a script reading the JSON that claude -p --output-format json prints.
# result.json below is a hand written example of that shape, so the script can run here without a login.
import json
import sys

r = json.load(open("result.json"))
if r["is_error"] or "structured_output" not in r:
    sys.exit("Claude did not return the data: " + r["result"])

invoices = r["structured_output"]["invoices"]
overdue = [i for i in invoices if i["days_late"] > 30]
print(f"{len(invoices)} invoices, {len(overdue)} more than 30 days late:")
for i in overdue:
    print(f" - {i['customer']}: ₹{i['amount']:,} ({i['days_late']} days)")
print(f"cost of this run: ${r['total_cost_usd']:.4f}")
'''

RESULT = '''
{
  "type": "result",
  "subtype": "success",
  "is_error": false,
  "result": "Found 4 invoices.",
  "session_id": "9f1c2e7a-0000-4000-8000-000000000000",
  "total_cost_usd": 0.0213,
  "structured_output": {
    "invoices": [
      { "customer": "Sharma Traders", "amount": 48000, "days_late": 45 },
      { "customer": "Green Leaf Cafe", "amount": 7200, "days_late": 12 },
      { "customer": "Patel Hardware", "amount": 125000, "days_late": 61 },
      { "customer": "City Clinic", "amount": 15500, "days_late": 0 }
    ]
  }
}
'''

CODES = {
    'tree': show('''
team-toolkit/
├── .claude-plugin/
│   └── plugin.json          the manifest: name, description, version, author
├── skills/
│   └── release-notes/
│       └── SKILL.md         becomes /team-toolkit:release-notes
├── agents/
│   └── reviewer.md          a subagent
├── hooks/
│   └── hooks.json           { "hooks": { ... } } same shape as in settings.json
└── .mcp.json                MCP servers the plugin brings
''', 'A complete plugin', lang='text', note='📂 Folder layout'),
    'manifest': js_(MANIFEST, 'team-toolkit/.claude-plugin/plugin.json'),
    'plugin-cmds': cli('''
claude plugin validate ./team-toolkit        # check the manifest and frontmatter
claude --plugin-dir ./team-toolkit           # try it in one session
/team-toolkit:release-notes                  # run its skill

/plugin marketplace add anthropics/claude-plugins-official
/plugin install plugin-dev@claude-plugins-official
/plugin-dev:create-plugin a plugin with our review agent and release notes skill
''', 'Build, test and install plugins', result='validate prints ✔ Validation passed or names each field to fix. --plugin-dir loads the plugin for that session only.'),
    'plugin-skill': md(SKILL, 'team-toolkit/skills/release-notes/SKILL.md'),
    'plugin-hooks': js_(HOOKS, 'team-toolkit/hooks/hooks.json'),
    'headless': cli('''
# Ask once and print the answer
claude -p "What does the auth module do?"

# Pipe data in, write the answer out
cat build-error.txt | claude -p "explain the root cause in 3 lines" > why.txt

# Let it use only some tools, without prompts
claude -p "Run the tests and fix failures" --allowedTools "Bash,Read,Edit"

# Same result on every machine: skip local CLAUDE.md, hooks, plugins and MCP
claude --bare -p "Summarize README.md" --allowedTools "Read"

# Carry on the same conversation
claude -p "Review this codebase for performance issues"
claude -p "Now focus on the database queries" --continue
''', 'claude -p: Claude Code inside any script', result='Exit code 0 means success, so scripts can check it. --bare needs ANTHROPIC_API_KEY because it skips your login.'),
    'schema': cli('''
claude -p "Read invoices/*.pdf and list each customer, amount and days late" \\
  --allowedTools "Read" \\
  --output-format json \\
  --json-schema '{"type":"object","properties":{"invoices":{"type":"array","items":{"type":"object","properties":{"customer":{"type":"string"},"amount":{"type":"number"},"days_late":{"type":"integer"}},"required":["customer","amount","days_late"]}}},"required":["invoices"]}' \\
  > result.json
''', 'Ask for data in a fixed shape'),
    'read-json': test({'result.json': RESULT, 'read_result.py': READ_JSON}, '$PY read_result.py', 'Use the structured output in a script',
                      show=['result.json', 'read_result.py'], shown_cmd='python read_result.py', badge='▶ Runs on an example of the JSON shape'),
    'gha-setup': cli('''
gh auth login            # once, so Claude Code can talk to GitHub
claude
/install-github-app      # installs the app, saves the secret, opens a pull request with the workflow
''', 'Set up GitHub Actions the quick way'),
    'gha-mention': show('''
name: Claude Code
on:
  issue_comment:
    types: [created]
  pull_request_review_comment:
    types: [created]
jobs:
  claude:
    if: contains(github.event.comment.body, '@claude')
    runs-on: ubuntu-latest
    permissions:
      contents: write
      pull-requests: write
      issues: write
      id-token: write
      actions: read
    steps:
      - uses: actions/checkout@v6
        with:
          fetch-depth: 1
      - uses: anthropics/claude-code-action@v1
        with:
          anthropic_api_key: ${{ secrets.ANTHROPIC_API_KEY }}
''', '.github/workflows/claude.yml: answer @claude in issues and pull requests', lang='yaml', note='📄 Ready to copy'),
    'gha-daily': show('''
name: Daily Report
on:
  schedule:
    - cron: "30 3 * * 1-5"      # 09:00 in India on weekdays
jobs:
  report:
    runs-on: ubuntu-latest
    permissions:
      contents: read
      issues: read
      id-token: write
    steps:
      - uses: anthropics/claude-code-action@v1
        with:
          anthropic_api_key: ${{ secrets.ANTHROPIC_API_KEY }}
          prompt: "Summarize yesterday's commits and open issues for the stand-up"
          claude_args: |
            --model claude-sonnet-5-6
            --max-turns 10
            --allowedTools "mcp__github__list_commits,mcp__github__list_issues"
''', '.github/workflows/daily-report.yml: a weekday morning report', lang='yaml', note='📄 Ready to copy'),
    'loop': prompt('''
/loop 10m check whether the staging deploy finished and tell me when it does
/loop 1h /release-notes
''', 'Repeat something during a session', result='/loop runs a prompt or a slash command again on an interval while the session is open. Leave out the interval and Claude picks the pace.'),
    'recipes': cli('''
# 1. Commit message from staged changes
claude -p "Write a commit message for my staged changes and commit" \\
  --allowedTools "Bash(git diff *),Bash(git status *),Bash(git commit *)"

# 2. Typo check on a pull request diff
git diff main | claude -p "list each typo as file:line then the fix. nothing else."

# 3. Meeting notes to action items
claude -p "Turn notes/standup.md into a table of owner, task and due date" > actions.md

# 4. Clean a messy spreadsheet export
claude -p "Read sales.csv, fix the date formats to YYYY-MM-DD, remove duplicate rows, save clean.csv" \\
  --allowedTools "Read,Write"

# 5. Explain a failing build in CI
python -m pytest 2>&1 | tail -80 | claude -p "explain why this failed and the smallest fix"
''', 'Five daily recipes'),
}

PARTS = [
    part('plugins', '📦', 'Plugins: share your whole setup in one folder', '''
<h3>The fondue box</h3>
<p>In a circle of friends there is one box that goes from house to house. In it are the pot, the burner, eight long forks and a sheet of paper with the recipe. If you want to have a fondue evening, you do not write a list and you do not go shopping for forks. You ring up and say: &ldquo;Bring the box.&rdquo;</p>
<p>Up to now you have collected quite a lot for Claude Code. A skill here, a helper there, a hook, a server. Each of them lies in a different folder. If your colleague wants the same, you have to explain to her where each piece goes, and next month, when you have improved something, you explain it all over again.</p>
<p class="key">A plugin is one folder that holds skills, agents, hooks and MCP servers together, so that a whole team can install and update them with one command.</p>
<p>For one single project you do not need it. There the files in <code>.claude/</code> are enough, since everybody gets them with the project anyway. The box is worth it as soon as several projects or people need the same thing.</p>
[[tree]]
<p>At the very top is the folder <code>.claude-plugin</code>, and in it lies just one file. That is the label on the box. Everything else stands next to it, sorted in folders whose names you already know.</p>
[[manifest]]
<p>A name, one sentence on what is inside, a version and who looks after it. The version matters more than you might think. If somebody says &ldquo;it doesn&rsquo;t work for me&rdquo;, the first question is: &ldquo;Which one have you got?&rdquo;</p>
<div class="cl-put"><b>What goes where:</b> only <code>plugin.json</code> goes inside <code>.claude-plugin/</code>. Skills, agents, <code>hooks/hooks.json</code> and <code>.mcp.json</code> sit next to that folder at the plugin root. Plugin skills are called with the plugin name in front, such as <code>/team-toolkit:release-notes</code>.</div>
<p>The name in front is there for the same reason as with the MCP tools. If two boxes both contain a skill called <code>release-notes</code>, then you can still say which one you mean.</p>
[[plugin-skill]]
[[plugin-hooks]]
<p>You have already met the two in their chapters. Nothing about them changes. The hook tidies up the code after each change, and the skill turns the list of changes into a text for customers. New is only that they now travel together.</p>
<div class="tw"><table class="jt"><tr><th>Common mistake</th><th>What happens</th><th>Fix</th></tr>
<tr><td><code>"name": "broken kit"</code></td><td>a plugin name may not contain spaces</td><td><code>"name": "broken-kit"</code></td></tr>
<tr><td><code>.claude-plugin/skills.md</code></td><td>never loads, only <code>plugin.json</code> goes in that folder</td><td>move skills to <code>skills/&lt;name&gt;/SKILL.md</code></td></tr>
<tr><td><code>skills/notes/README.md</code></td><td>the skill folder has no <code>SKILL.md</code>, so there is no skill</td><td>rename it to <code>SKILL.md</code> with front matter</td></tr></table></div>
<p>The three mistakes in the table have one thing in common: nothing breaks and nothing beeps. The piece is simply not there. If something from your box is missing, first look at where it lies and what it is called.</p>
[[plugin-cmds]]
<p>Do it in this order. <code>validate</code> checks the label. With <code>--plugin-dir</code> you try the box out for one session, without installing it. Only then do you pass it on. The place where others find boxes is called a marketplace. That sounds like money, but it is just a list, usually in a git repository.</p>
<p>One piece of advice: before you install a stranger&rsquo;s box, look inside. There may be hooks in it, and hooks run on your computer without asking.</p>
''', easy=True, files=['.claude-plugin/plugin.json', 'skills/', 'agents/', 'hooks/hooks.json', '.mcp.json'], kw=['plugin', 'plugin.json', 'manifest', 'marketplace', '--plugin-dir', 'claude plugin validate']),
    part('headless', '🧾', 'claude -p: use Claude in scripts', '''
<h3>The note for the milkman</h3>
<p>In former times people put a note under the empty bottle in the evening. &ldquo;Two litres today, and one cream.&rdquo; In the morning it was there. Nobody had spoken to anybody. That only worked because the note contained everything. The milkman could not ring the bell at five in the morning to ask whether the cream was for whipping.</p>
<p>Up to now you have been sitting next to Claude and talking to it. With <code>-p</code> you put a note out.</p>
<p class="key"><code>claude -p "…"</code> runs one request without a conversation, prints the answer and ends, so it can be used like any other command.</p>
<p>The <code>p</code> stands for print. No window opens, no question comes back. The answer appears in the terminal, and after that everything is finished.</p>
[[headless]]
<p>Let us go through them in turn.</p>
<p>The first one asks something and gives the answer.</p>
<p>In the second there are two signs that belong to the terminal. The upright line <code>|</code> passes on what the left-hand side delivers to the right-hand side. The <code>&gt;</code> writes the result into a file. So: take the error message, have it explained, put the explanation into <code>why.txt</code>.</p>
<p>In the third it says what Claude is allowed to use. That is the most important line for you. Nobody is sitting there who could click on &ldquo;yes&rdquo;. What is not allowed is refused, and Claude has to get by without it.</p>
<p>The fourth begins with <code>--bare</code>, bare as in a bare room. Claude then leaves out everything that is particular to your computer: your notes, your skills, your servers. That is what you want if the same thing should come out on a different computer. In exchange you need an API key, because your normal login is left out too.</p>
<p>And the fifth shows that you can put out a second note which refers to the first.</p>
<div class="tw"><table class="jt"><tr><th>Flag</th><th>What it does</th></tr>
<tr><td><code>--allowedTools</code></td><td>tools it may use without asking, in permission rule syntax</td></tr>
<tr><td><code>--permission-mode</code></td><td>a baseline such as <code>acceptEdits</code> or <code>dontAsk</code></td></tr>
<tr><td><code>--output-format</code></td><td><code>text</code>, <code>json</code> or <code>stream-json</code></td></tr>
<tr><td><code>--json-schema</code></td><td>the exact shape of data you want back</td></tr>
<tr><td><code>--append-system-prompt</code></td><td>extra instructions on top of the default</td></tr>
<tr><td><code>--bare</code></td><td>skip local hooks, skills, plugins, MCP and CLAUDE.md for repeatable runs</td></tr></table></div>
<p>There is a detail that you should know before you do this in someone else&rsquo;s folder. In a normal session Claude Code asks you whether you trust a new folder. With <code>-p</code> nobody asks. Hooks and servers that are in the project start right away. So for a project that you have just downloaded from the internet, use <code>--bare</code>.</p>
<p>There is one more thing that a note under the milk bottle teaches us. Whoever writes it already has to think of everything that could be missing. &ldquo;Summarise the file&rdquo; is short, but which file, how long, and for whom? In a conversation Claude would show you a first version, and you would say &ldquo;shorter&rdquo;. Here there is no second round. So the note may be longer than your sentence in a chat, and that is fine.</p>
<p>Every command leaves behind a small number when it finishes, the exit code. Zero means: all went well. Every other number means: something went wrong. You do not see it, but a script can ask for it and stop, instead of carrying on with an empty answer.</p>
''', easy=True, kw=['claude -p', 'headless', '--allowedTools', '--bare', '--continue', 'scripts']),
    part('json', '🧮', 'Get data back, not just text', '''
<h3>The letter and the form</h3>
<p>An aunt writes to you: &ldquo;By the way, we&rsquo;ve moved, it&rsquo;s lovely here, number 14 now, the street with the lime trees, you know, near the old post office.&rdquo; It is a charming letter. But if you wanted to enter her address in a list, you would have to search for it.</p>
<p>A parcel form is less charming. There is a box for the street, one for the number, one for the town. Nobody has to search.</p>
<p>For a person a letter is good. For a program you need the form.</p>
<p class="key">With <code>--json-schema</code> you hand over an empty form, and Claude&rsquo;s answer comes back filled in under <code>structured_output</code>.</p>
[[schema]]
<p>The long line in the middle is the form. It looks terrible, because everything stands in one row. If you say it slowly, it goes like this: &ldquo;I would like a list called invoices. Each entry has a customer, that is text. An amount, that is a number. And days_late, that is a whole number. All three have to be there.&rdquo;</p>
<p>You do not have to write such a form yourself, by the way. Tell Claude what you need, and have it write the schema.</p>
[[read-json]]
<p>At the top is an example of what comes back. The program below it does three things.</p>
<p>First it looks to see whether anything went wrong at all: is there an error, or is the filled-in form missing. If so, it stops. Then it takes only the invoices that are more than 30 days late. And then it prints them.</p>
<p>Check it by hand. The days are 45, 12, 61 and 0. Over 30 are the 45 and the 61, that is Sharma Traders and Patel Hardware. The program says the same. And in the last line it says what the whole thing cost, a little over two cents.</p>
<p>The first step looks like a trifle, and people like to leave it out. It is the reason why, on some mornings, a list says &ldquo;0 overdue invoices&rdquo;, everybody is happy, and in truth nothing was read at all. An empty form and a form with nothing on it are not the same.</p>
''', kw=['--output-format json', '--json-schema', 'structured_output', 'total_cost_usd', 'jq']),
    part('gha', '🐙', 'Claude in GitHub Actions', '''
<h3>The book in the stairwell</h3>
<p>In many blocks of flats there is a book next to the letter boxes. &ldquo;Light on the 3rd floor is broken, Novak.&rdquo; The caretaker looks into it in the morning, repairs the light and writes underneath: &ldquo;Done, new bulb.&rdquo; Everybody can read what was reported and what was done.</p>
<p>On GitHub this book consists of issues and pull requests. And Claude can be a caretaker there who comes when somebody calls.</p>
<p class="key">With the GitHub Action, Claude answers when somebody writes <code>@claude</code> in an issue or a pull request, and it works on a rented computer at GitHub and not on yours.</p>
<ol class="steps"><li>Run <code>/install-github-app</code> in Claude Code inside your repository.</li>
<li>It installs the Claude GitHub App and saves a secret named <code>ANTHROPIC_API_KEY</code> (or <code>CLAUDE_CODE_OAUTH_TOKEN</code> for a subscription).</li>
<li>Merge the pull request it opens with the workflow file.</li>
<li>Write <code>@claude</code> in an issue or pull request comment.</li></ol>
[[gha-setup]]
<p>The third command does nearly all the work for you. It opens the browser, has you install the app, puts your key into the safe of the repository and prepares a pull request with the file that you see here:</p>
[[gha-mention]]
<p>Read it from top to bottom, like a set of instructions for the caretaker.</p>
<p><code>on</code> says when he should look: when there is a new comment. <code>if</code> says which ones concern him: only those with <code>@claude</code> in them. <code>permissions</code> is his bunch of keys. He may write into the code, into pull requests and into issues. <code>steps</code> are his movements: first fetch the project, then start work.</p>
<p>And at the bottom is the key, or rather it is not there. There is only the name of the drawer in the safe.</p>
<div class="cl-put"><b>Never</b> paste a key into a workflow file. Always use <code>${{ secrets.ANTHROPIC_API_KEY }}</code>. Put your review standards in <code>CLAUDE.md</code>, because the action reads it too.</div>
<p>A question that comes up at once: can any stranger call him? No. The person who calls must have write access to the repository. Otherwise somebody could keep your caretaker busy all day, at your expense.</p>
<p>And what he does is a suggestion. He puts it into a pull request, and somebody from your team looks at it before it is accepted. It stays that way, however good he is.</p>
''', easy=True, files=['.github/workflows/claude.yml'], kw=['GitHub Actions', 'claude-code-action', '@claude', '/install-github-app', 'secrets']),
    part('schedule', '⏰', 'Run it on a schedule', '''
<h3>The aunt in another country</h3>
<p>The bakery starts its oven at three in the morning, by a timer. The street lamps come on without anybody pressing a switch. Many things in a town happen because somebody once set a clock.</p>
<p>If you telephone an aunt who lives far away, there is one more question: whose clock. Nine in the morning at your place is half past three in the morning at hers, and that phone call will not make you popular.</p>
<p class="key">A schedule is one line with five fields, and on GitHub this line is read in UTC, the world&rsquo;s common time, unless you name a time zone.</p>
[[gha-daily]]
<p><code>30 3 * * 1-5</code> is the line. From left to right it says: minute 30, hour 3, any day, any month, Monday to Friday. In India it is five and a half hours later than in UTC. Half past three plus five and a half is nine o&rsquo;clock. So the report is there when the team sits down.</p>
<div class="tw"><table class="jt"><tr><th>Cron line (minute hour day month weekday)</th><th>When it runs</th></tr>
<tr><td><code>0 9 * * *</code></td><td>every day at 09:00 UTC</td></tr>
<tr><td><code>30 3 * * 1-5</code></td><td>every weekday at 03:30 UTC, which is 09:00 in India</td></tr>
<tr><td><code>0 17 * * 5</code></td><td>every Friday at 17:00 UTC</td></tr>
<tr><td><code>0 6 1 * *</code></td><td>on day 1 of every month at 06:00 UTC</td></tr></table></div>
<p>The lines in the table are worth reading aloud as well, because then the pattern sticks. A star means &ldquo;every&rdquo;. So <code>0 9 * * *</code> is minute 0, hour 9, every day, every month, every weekday. In <code>0 17 * * 5</code> there is a 5 at the end, and the 5 is Friday. In <code>0 6 1 * *</code> there is a 1 in the third place, that is the first day of the month. If you are not sure, tell Claude in a sentence when you want it, and have the line written for you. But check it by reading it aloud once.</p>
<p>If you do not like calculating, you can write <code>timezone: "Asia/Kolkata"</code> underneath the cron line and then simply use nine o&rsquo;clock. In countries with summer time that saves a lot of trouble, because there the difference changes twice a year.</p>
<p>Look at the last lines of the file too. There is a model, a limit of ten steps, and two tools for reading. It cannot write anything and cannot delete anything. For a report that is exactly right.</p>
<p>Two peculiarities of GitHub: the clock runs only for the file on the main branch. And in public projects in which nothing has happened for 60 days it is switched off. If your report suddenly fails to appear, look there first.</p>
[[loop]]
<p>That is the little egg timer. <code>/loop</code> works only as long as your session is open. For ten minutes of waiting for something it is perfect. For every Monday of the year you take the schedule. If you do not want to deal with files on GitHub at all, there is also <code>/schedule</code>, which sets up a task that runs in the cloud.</p>
''', files=['.github/workflows/daily-report.yml'], kw=['schedule', 'cron', 'UTC', 'claude_args', '--max-turns', '/loop']),
    part('recipes', '🍳', 'Daily automation recipes', '''
<h3>Five boxes in the freezer</h3>
<p>On Sunday somebody cooks a big pot of soup and freezes it in five boxes. On Wednesday evening, tired and with wet shoes, they are glad of it. The work was done once, calmly, with everything to hand. On Wednesday they only need to take off the lid.</p>
<p>These are five such boxes. Take the one you need, and change the seasoning.</p>
<p class="key">A good automation has a clear request, as few tools as possible, a result that you can check, and an end.</p>
[[recipes]]
<p>The first writes the text for a commit. Look at the brackets: only three git commands are allowed. Neither <code>push</code> nor anything that deletes.</p>
<p>The second gets the changes sent through the <code>|</code> and looks for typing errors. &ldquo;Nothing else&rdquo; at the end is worth its weight in gold, because otherwise three polite sentences appear above the list.</p>
<p>The third makes a table from a scribbled record: who, what, by when.</p>
<p>The fourth tidies up a table of sales. Notice that it writes into a new file, <code>clean.csv</code>. The original remains. If something has gone wrong, you have lost nothing.</p>
<p>The fifth takes the last 80 lines of a test that has failed and has them explained. Why only 80? Because the reason is nearly always at the end, and because nobody wants to pay for the 4,000 lines above it.</p>
<div class="scenario"><b>🏢 Real scenario: an accounts team</b>Every Monday a scheduled job runs the invoice script from this chapter. It reads the PDFs, returns JSON, and the script posts the list of invoices more than 30 days late to the team channel. Nobody opens a spreadsheet.</div>
<div class="cl-put"><b>A safe recipe has four parts:</b> a clear prompt, the smallest <code>--allowedTools</code> list, an output you can check (a file, JSON or an exit code), and <code>--max-turns</code> so it cannot run for ever.</div>
<h3>A second example: the water meters of Erfurt</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>An allotment garden club in Erfurt has 84 gardens, and each has a water meter. On the first of October all the members send in their reading. Some write &ldquo;0412&rdquo;. Some write &ldquo;four hundred and twelve, I think, my glasses are at home&rdquo;. Some send three messages, of which the second one is right.</p>
<p>Every year Herr Lenz, the treasurer, spends two evenings on that. This year his neighbour Jana helps him. She exports all the messages into one text file and writes a note to Claude: read the messages, and give me for each garden the number and the reading. As a form, with <code>--json-schema</code>. On the first attempt 84 entries come back. Herr Lenz is delighted.</p>
<p>Jana takes ten of them and compares them by hand. Nine are right. In garden 31 it says 1,874. In the message it says &ldquo;1784 or 1874, there&rsquo;s moss on it&rdquo;. Claude had chosen one and said nothing about it. That is not even its fault. In the form there was no box for &ldquo;I&rsquo;m not sure&rdquo;.</p>
<p>So she adds one, <code>unsure</code>, yes or no, and a second one for the reason. On the next run six gardens are marked. Herr Lenz rings up these six. That takes twenty minutes.</p>
<p>Then the little script gets one more line: if a reading is lower than last year&rsquo;s, sound the alarm. Water meters do not run backwards. Two are found. One is a typing error. With the other the meter was replaced in spring, and nobody had told the club.</p>
<p>&ldquo;We could let it run by itself now,&rdquo; says Jana. She sets the clock to the second of October, <code>0 6 2 10 *</code>, six o&rsquo;clock UTC. In Erfurt that is eight in the morning, as summer time still applies at the beginning of October. Tools: only reading. Steps: ten at the most. The result does not go straight onto the bills. It goes to Herr Lenz as a list.</p>
<p>&ldquo;Why not straight onto the bills?&rdquo; he asks. Jana points at garden 31. He nods.</p>
<p>In December Jana looks at the bill for the whole thing. The run in October had cost a few cents. What had taken time was something else: the ten entries that she compared by hand, and the two hours in which she thought about what could go wrong. &ldquo;That was the actual work,&rdquo; she says. The rest was typing.</p>
<p>What he does with the evening that he has gained is not recorded in the minutes. In the summer house of garden 12 the light was on for a long time.</p>
<h3>A wrong belief: once it runs by itself, nobody has to look any more</h3>
<p>It is the other way round. As long as you do something by hand, you notice at once when something is odd. A machine that runs at six in the morning makes the same mistake every day, punctually. So build in the places where it speaks up: a stop when the data is missing, a box for &ldquo;unsure&rdquo;, and a person who looks at the list before something becomes final.</p>
<h3>What you should take with you</h3>
<p>With a plugin you pass on your whole setup as one box. With <code>claude -p</code> you put a note out instead of having a conversation, so the note must contain everything. If a program is to go on working with the answer, hand over a form with <code>--json-schema</code> and check that it has been filled in. On GitHub, Claude comes when it is called, or when the clock strikes, and the clock usually goes by UTC. Each automation gets few tools, a limit and a place where a person looks.</p>
<p>Something for today: take a task that you do every week and write the note for it. Do not run it on a timer yet. First put it out by hand three times, and see what is missing on it.</p>
''', easy=True, kw=['automation recipes', 'commit message', 'meeting notes', 'CSV cleaning', 'CI failure']),
]

INFO = {'title': 'Automate daily work with Claude', 'panels': [
    panel([['e', '📦'], ['t', 'plugin.json', {'b': 1}]], 'Plugins', 'Skills, agents, hooks and MCP in one folder.', 'Install with /plugin install.'),
    panel([['e', '🧾'], ['t', 'claude -p', {'b': 1}]], 'Scripts', 'Run once, print, exit.', 'Check the exit code.'),
    panel([['e', '🧮'], ['t', '--json-schema', {'b': 1}]], 'Data', 'Get structured_output back.', 'Feed it to the next step.'),
    panel([['e', '🐙'], ['t', '@claude', {'b': 1}]], 'GitHub', 'Mentions, reviews and schedules.', 'Keys only in secrets.')],
    'remember': 'Small prompt, few tools, checkable output, turn limit.'}

REAL = [
    ['🛒', 'An online shop', 'A nightly job asks Claude for any product page with a missing price or image and opens one issue listing them.'],
    ['🏦', 'A finance team', 'Uses claude -p with a JSON schema to read vendor invoices and load them straight into their accounts sheet.'],
    ['👩‍💻', 'An open source project', 'Answers @claude in issues and reviews every pull request with the code-review plugin.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter turns Claude into everyday automation: plugins, scripts, structured data, GitHub Actions and schedules.',
        'यह अध्याय Claude से रोज़ का automation बनाता है: plugins, scripts, GitHub Actions।',
        'ಈ ಅಧ್ಯಾಯ Claude ಮೂಲಕ ದಿನನಿತ್ಯದ automation ಕಲಿಸುತ್ತದೆ.',
        'ଏହି ଅଧ୍ୟାୟ Claude ଦ୍ୱାରା ଦୈନିକ automation ଶିଖାଏ।',
        'يحوّل هذا الفصل Claude إلى أتمتة يومية: إضافات وسكربتات وGitHub Actions.',
        'Dieses Kapitel macht Claude zur Alltagsautomatisierung: Plugins, Skripte, GitHub Actions.'),
    say('plugins', 'Plugins', 'A plugin bundles skills, agents, hooks and MCP servers. Only plugin dot json goes in the dot claude plugin folder.',
        'Plugin skills, agents, hooks और MCP को एक folder में रखता है।',
        'Plugin skills, agents, hooks, MCP ಅನ್ನು ಒಂದೇ folder ನಲ್ಲಿ ಇಡುತ್ತದೆ.',
        'Plugin skills, agents, hooks ଓ MCP କୁ ଗୋଟିଏ folder ରେ ରଖେ।',
        'الإضافة تجمع المهارات والوكلاء والخطافات وخوادم MCP في مجلد واحد.',
        'Ein Plugin bündelt Skills, Agenten, Hooks und MCP-Server in einem Ordner.'),
    say('headless', 'Scripts', 'Dash p runs Claude once and exits, so it works inside scripts. Limit tools with allowed tools.',
        '-p Claude को एक बार चलाकर बंद करता है, scripts में काम आता है।',
        '-p Claude ಅನ್ನು ಒಮ್ಮೆ ಚಲಾಯಿಸಿ ನಿಲ್ಲಿಸುತ್ತದೆ.',
        '-p Claude କୁ ଥରେ ଚଲାଇ ବନ୍ଦ କରେ।',
        'الخيار -p يشغّل Claude مرة واحدة ثم يخرج، فيعمل داخل السكربتات.',
        '-p startet Claude einmal und beendet sich, ideal für Skripte.'),
    say('json', 'Data', 'Ask for a JSON schema and read the structured output field in your script.',
        'JSON schema माँगें और structured_output पढ़ें।',
        'JSON schema ಕೇಳಿ, structured_output ಓದಿ.',
        'JSON schema ମାଗି structured_output ପଢନ୍ତୁ।',
        'اطلب مخطط JSON واقرأ الحقل structured_output.',
        'Fordere ein JSON-Schema an und lies structured_output.'),
    say('gha', 'GitHub', 'Install the GitHub app from Claude Code, keep the key in secrets, and mention at Claude in a comment.',
        'GitHub app लगाएँ, key secrets में रखें, comment में @claude लिखें।',
        'GitHub app ಹಾಕಿ, key secrets ನಲ್ಲಿ ಇಡಿ, @claude ಬರೆಯಿರಿ.',
        'GitHub app ଲଗାନ୍ତୁ, key secrets ରେ ରଖନ୍ତୁ, @claude ଲେଖନ୍ତୁ।',
        'ثبّت تطبيق GitHub واحفظ المفتاح في الأسرار واكتب @claude في تعليق.',
        'Installiere die GitHub-App, lege den Schlüssel in Secrets ab und erwähne @claude.'),
    say('schedule', 'Schedules', 'A cron line runs the action on a timer in UTC. Allow only the tools the prompt needs.',
        'Cron line UTC में समय पर action चलाती है।',
        'Cron line UTC ನಲ್ಲಿ action ಚಲಾಯಿಸುತ್ತದೆ.',
        'Cron line UTC ରେ action ଚଲାଏ।',
        'سطر cron يشغّل الإجراء في موعد بتوقيت UTC.',
        'Eine Cron-Zeile startet die Action nach Zeitplan in UTC.'),
    say('recipes', 'Recipes', 'Commit messages, typo checks, action items, clean spreadsheets and failed builds, each a one line command.',
        'Commit message, typo check, action items, साफ़ spreadsheet, हर एक एक line में।',
        'Commit message, typo, action items, spreadsheet, ಒಂದೇ line.',
        'Commit message, typo, action items, spreadsheet, ଗୋଟିଏ line ରେ।',
        'رسائل الإيداع والأخطاء الإملائية والمهام والجداول، كل منها بسطر واحد.',
        'Commit-Nachrichten, Tippfehler, Aufgaben und Tabellen, jeweils eine Zeile.'),
    say('practice', 'Practice', 'Test yourself on plugin layout, flags and cron times.',
        'Plugin layout, flags और cron का अभ्यास।',
        'Plugin layout, flags, cron ಅಭ್ಯಾಸ.',
        'Plugin layout, flags ଓ cron ଅଭ୍ୟାସ।',
        'تدرّب على بنية الإضافة والخيارات وأوقات cron.',
        'Übe Plugin-Aufbau, Flags und Cron-Zeiten.'),
]

QUIZ = [
    quiz('e', 'What is the only file inside .claude-plugin/?', ['plugin.json', 'SKILL.md', 'hooks.json', '.mcp.json'], 0, 'The manifest.', 'Everything else sits at the plugin root.'),
    quiz('e', 'What does claude -p do?', ['Runs once, prints the answer and exits', 'Opens plan mode', 'Prints the price', 'Pauses Claude'], 0, 'Print mode.', 'It makes Claude usable in scripts.'),
    quiz('e', 'Where should the API key for GitHub Actions be?', ['In repository secrets', 'In the workflow file', 'In CLAUDE.md', 'In the README'], 0, 'Never in a file.', 'Use ${{ secrets.ANTHROPIC_API_KEY }}.'),
    quiz('m', 'How is the release-notes skill in the team-toolkit plugin called?', ['/team-toolkit:release-notes', '/release-notes', '/plugin release-notes', '@release-notes'], 0, 'Plugin name first.', 'Plugin skills are namespaced.'),
    quiz('m', 'Which flag makes a script run the same on every machine?', ['--bare', '--verbose', '--continue', '--debug'], 0, 'Skips local setup.', 'It skips hooks, plugins, MCP, memory and CLAUDE.md.'),
    quiz('m', 'Where does --json-schema data appear?', ['structured_output', 'result', 'session_id', 'stdout only as text'], 0, 'Structured.', 'Check it is present before use.'),
    quiz('h', 'What does "0 9 * * *" mean in a GitHub schedule?', ['Every day at 09:00 UTC', 'Every 9 minutes', 'At 09:00 local time', 'On the 9th'], 0, 'UTC.', 'GitHub cron lines are in UTC.'),
    quiz('h', 'Why add --max-turns to an unattended run?', ['So it cannot run for ever', 'To make it smarter', 'To save the key', 'It is required'], 0, 'A safety limit.', 'It caps the number of turns.'),
    quiz('x', 'Bash(git diff *) allows which command?', ['git diff --staged', 'git diff-index', 'git push', 'rm -rf'], 0, 'The space before * matters.', 'Without the space it would also match git diff-index.'),
    quiz('x', 'A broken plugin has skills.md inside .claude-plugin/. What happens?', ['It does not load', 'It loads as a skill', 'It replaces plugin.json', 'Claude asks'], 0, 'Wrong place.', 'Components saved there do not load.'),
]

CALC = [
    calc('e', 'In the invoice example, how many invoices are more than 30 days late?', '2', 'Read the output.', ['Sharma Traders (45) and Patel Hardware (61).']),
    calc('e', 'What is their total in rupees?', '173000', 'Add them.', ['<span class="eq">48,000 + 1,25,000 = 1,73,000</span>'], alt=['1,73,000', '173,000']),
    calc('m', 'You want 09:00 in India (UTC + 5:30). What UTC hour and minute is that? Answer as HH:MM.', '03:30', 'Subtract 5:30.', ['<span class="eq">09:00 − 05:30 = 03:30</span>'], alt=['3:30']),
    calc('m', 'A daily job costs $0.02 a run on weekdays only. About how many dollars in a 22 working day month?', '0.44', 'Multiply.', ['<span class="eq">22 × 0.02 = 0.44</span>'], alt=['$0.44']),
    calc('h', 'How many mistakes does the table list for the broken plugin?', '3', 'Count the rows.', ['A space in the name, a file inside .claude-plugin and a skill folder with no SKILL.md.']),
    calc('x', 'A team of 12 each saves 15 minutes a day with recipes. Hours saved in 22 working days?', '66', 'People × minutes × days ÷ 60.', ['<span class="eq">12 × 15 × 22 ÷ 60 = 66</span>']),
]

EX = []

T = {
    'slug': 'claude-automation', 'title': 'Daily Automation: Plugins, Scripts and GitHub', 'short': 'Daily automation', 'emoji': '⚙️', 'module': MODULE, 'minutes': 18,
    'lead': 'Bundle skills, agents, hooks and MCP into a plugin, run Claude inside scripts with claude -p, get JSON back with a schema, answer @claude in GitHub, run reports on a schedule, and five copy and paste recipes for daily work.',
    'plain': 'Instead of opening Claude and typing every morning, you write the request once and let the computer run it for you every day.',
    'desc': 'Automate daily work with Claude Code: plugins and plugin.json, claude -p in scripts, --json-schema structured output, GitHub Actions with claude-code-action, cron schedules and ready to use recipes.',
    'summary': 'A full plugin layout with its skill and hooks files and three common mistakes, plugin commands and marketplaces, claude -p flags, --bare, structured JSON output used by a real script, GitHub Actions set up for @claude and a weekday report, a table of cron lines, /loop, and five daily recipes.',
    'keywords': ['automation', 'plugin', 'plugin.json', 'claude -p', 'headless', '--json-schema', 'structured_output', 'GitHub Actions', 'claude-code-action', 'cron', 'schedule', '/loop', 'recipes'],
    'parts': PARTS, 'codes': CODES, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
