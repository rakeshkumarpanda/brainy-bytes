# Chapter 8: settings.json, permission rules and hooks. Scopes and precedence, allow, ask and deny, ready to copy settings, hook events, real hooks run with real JSON.
from ckit import part, cli, js_, say, quiz, calc, panel, hook

MODULE = ('🛠️', 'Claude Code and its files', 'claude-code-files', 'Claude Code step by step, and exactly what goes in CLAUDE.md, rules, skills, settings, hooks, agents and MCP files.')

BLOCK = r'''
# PreToolUse hook for Bash: block a few commands that should never run.
# Claude Code sends the tool call as JSON on stdin.
import json
import re
import sys

cmd = json.load(sys.stdin)["tool_input"].get("command", "")

BANNED = [
    (r"\brm\s+-rf\s+(/|~|\*)", "deleting whole folders is not allowed"),
    (r"git\s+push\b.*--force", "force pushing is not allowed, open a pull request instead"),
    (r"(?i)drop\s+table", "dropping tables is not allowed"),
]

for pattern, reason in BANNED:
    if re.search(pattern, cmd):
        print(f"Blocked: {reason}. Command was: {cmd}", file=sys.stderr)  # stderr goes back to Claude
        sys.exit(2)                                                       # exit 2 = block this tool call

sys.exit(0)                                                               # exit 0 = no objection
'''

PROTECT = r'''
# PreToolUse hook for Edit and Write: refuse to touch secret or generated files.
# It answers with JSON instead of an exit code, so it can give a clear reason.
import json
import sys

path = json.load(sys.stdin)["tool_input"].get("file_path", "").replace("\\", "/")

PROTECTED = [".env", "uv.lock", ".git/", "app/generated/"]
hit = next((p for p in PROTECTED if p in path), None)

if hit:
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": f"{path} is protected ({hit}). Ask the user to change it by hand.",
        }
    }))
'''

CONTEXT = r'''
# UserPromptSubmit hook: add today's release status to every prompt about releases.
import json
import re
import sys
from pathlib import Path

prompt = json.load(sys.stdin)["prompt"]
freeze_file = Path("release-freeze.txt")
freeze = freeze_file.read_text().strip() if freeze_file.exists() else ""

if freeze and re.search(r"(?i)deploy|release|merge", prompt):
    print(json.dumps({
        "hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": "Release status: " + freeze}
    }))
'''

AUDIT = r'''
# PostToolUse hook for Edit and Write: keep a simple audit log of every file Claude changed.
import json
import sys
from pathlib import Path

event = json.load(sys.stdin)
log = Path(".claude/edits.log")
with log.open("a") as f:
    f.write(f"{event['session_id']} {event['tool_name']} {event['tool_input']['file_path']}\n")

print("log now has", len(log.read_text().splitlines()), "line(s)", file=sys.stderr)
'''

def ev(name, tool=None, **inp):
    d = {'session_id': 'abc123', 'cwd': '/home/asha/shop', 'hook_event_name': name}
    if tool:
        d['tool_name'] = tool
        d['tool_input'] = inp
    else:
        d.update(inp)
    return d


CODES = {
    'team': js_('''
{
  "$schema": "https://json.schemastore.org/claude-code-settings.json",
  "permissions": {
    "allow": [
      "Bash(ruff check *)",
      "Bash(pytest *)",
      "Bash(git status)",
      "Bash(git diff *)"
    ],
    "ask": [
      "Bash(git push *)"
    ],
    "deny": [
      "Read(./.env)",
      "Read(./.env.*)",
      "Read(./secrets/**)",
      "WebFetch(domain:pastebin.com)"
    ]
  },
  "env": {
    "NODE_ENV": "development"
  }
}
''', '.claude/settings.json (shared with the team)'),
    'personal': js_('''
{
  "$schema": "https://json.schemastore.org/claude-code-settings.json",
  "model": "claude-opus-5-6",
  "permissions": {
    "defaultMode": "acceptEdits"
  },
  "autoMemoryEnabled": true
}
''', '~/.claude/settings.json (just you, every project)'),
    'local': js_('''
{
  "permissions": {
    "allow": ["Bash(docker compose up *)"]
  },
  "env": {
    "SHOP_API_URL": "http://localhost:4100"
  }
}
''', '.claude/settings.local.json (just you, this project, not committed)'),
    'block': hook(BLOCK, [ev('PreToolUse', 'Bash', command='pytest -q'), ev('PreToolUse', 'Bash', command='rm -rf ~'), ev('PreToolUse', 'Bash', command='git push origin main --force')],
                  'Block dangerous commands', name='.claude/hooks/block_dangerous.py',
                  settings={'hooks': {'PreToolUse': [{'matcher': 'Bash', 'hooks': [{'type': 'command', 'command': 'python3 "$CLAUDE_PROJECT_DIR"/.claude/hooks/block_dangerous.py'}]}]}}),
    'protect': hook(PROTECT, [ev('PreToolUse', 'Edit', file_path='/home/asha/shop/app/cart.py'), ev('PreToolUse', 'Write', file_path='/home/asha/shop/.env')],
                    'Protect secret and generated files', name='.claude/hooks/protect_files.py',
                    settings={'hooks': {'PreToolUse': [{'matcher': 'Edit|Write', 'hooks': [{'type': 'command', 'command': 'python3 "$CLAUDE_PROJECT_DIR"/.claude/hooks/protect_files.py'}]}]}}),
    'context': hook(CONTEXT, [ev('UserPromptSubmit', prompt='fix the typo on the about page'), ev('UserPromptSubmit', prompt='deploy the new cart to production')],
                    'Add live facts to every prompt', name='.claude/hooks/release_status.py',
                    settings={'hooks': {'UserPromptSubmit': [{'hooks': [{'type': 'command', 'command': 'python3 "$CLAUDE_PROJECT_DIR"/.claude/hooks/release_status.py'}]}]}},
                    more={'release-freeze.txt': 'FROZEN until Friday 6 Nov for the Diwali sale. Only hotfixes with a ticket.'}),
    'audit': hook(AUDIT, [ev('PostToolUse', 'Edit', file_path='app/cart.py'), ev('PostToolUse', 'Write', file_path='tests/test_cart.py')],
                  'Log every file Claude changes', name='.claude/hooks/audit_log.py',
                  settings={'hooks': {'PostToolUse': [{'matcher': 'Edit|Write', 'hooks': [{'type': 'command', 'command': 'python3 "$CLAUDE_PROJECT_DIR"/.claude/hooks/audit_log.py'}]}]}}),
    'notify': js_('''
{
  "hooks": {
    "Notification": [
      {
        "matcher": "",
        "hooks": [
          {
            "type": "command",
            "command": "osascript -e 'display notification \\"Claude Code needs your attention\\" with title \\"Claude Code\\"'"
          }
        ]
      }
    ]
  }
}
''', '~/.claude/settings.json: a desktop alert when Claude is waiting (macOS)'),
    'formatter': js_('''
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Edit|Write",
        "hooks": [
          { "type": "command", "command": "jq -r '.tool_input.file_path' | xargs ruff format" }
        ]
      }
    ]
  }
}
''', '.claude/settings.json: format every file Claude edits'),
    'hook-cmds': cli('''
/hooks              # browse every hook that is configured, by event
/permissions        # view and edit allow, ask and deny rules by scope
/status             # check which settings files loaded
chmod +x .claude/hooks/*.sh      # shell script hooks must be executable on macOS and Linux
claude --debug      # see full hook output and errors
''', 'Check your settings and hooks', result='/hooks lists each hook under its event. If a hook does not fire, check the event name, the matcher and that the script runs on its own.'),
}

PARTS = [
    part('files', '⚙️', 'The settings files and which one wins', '''
<h3>Who decides how warm it is in here</h3>
<p>In an office block the caretaker sets the heating to at most 22 degrees. The company on the third floor has agreed on 21. In your room you have a dial of your own. And at home you always like it at 20.</p>
<p>So how warm is it at your desk? You need to know who may overrule whom. The caretaker above everybody. Then the dial in the room, because it is closest to you. Then the company. And your habit from home only counts if nobody else has said anything.</p>
<p>Claude Code has settings, and they are in files. Each file belongs to somebody else.</p>
<p class="key">Five levels set the same keys: organisation, command line, your local file, the team file and your own user file. For a single value the highest level wins, and lists are joined.</p>
<div class="tw"><table class="jt"><tr><th>Priority</th><th>File</th><th>Reaches</th></tr>
<tr><td>1 (highest)</td><td>managed settings from your organisation</td><td>everyone on managed machines, cannot be overridden</td></tr>
<tr><td>2</td><td><code>--settings</code> on the command line</td><td>this one session</td></tr>
<tr><td>3</td><td><code>.claude/settings.local.json</code></td><td>you, in this project (not committed)</td></tr>
<tr><td>4</td><td><code>.claude/settings.json</code></td><td>the whole team, through git</td></tr>
<tr><td>5</td><td><code>~/.claude/settings.json</code></td><td>you, in every project</td></tr>
</table></div>
<p>Go through the table from the bottom. In <code>~/.claude/settings.json</code> you say what you <b>always</b> like. The team writes its agreement in <code>.claude/settings.json</code>, and that goes above it. If you want to do something differently in this project all the same, there is the local file, and it is above that of the team. The command line counts for one single session. And at the very top is the caretaker.</p>
<div class="viz" data-viz="flow" data-k="stack"></div>
<p>In the last step the path divides, and this is the important part. A <b>single</b> value, for example the model, can only be one thing. There the highest wins. A <b>list</b>, for example the allowed commands, is added together: the four of the team plus yours. So you cannot remove a rule of the team by leaving it out in your own file.</p>
<div class="warn">Settings files are strict JSON. A comment or a trailing comma breaks the file. Add the <code>$schema</code> line to get autocomplete and checks in your editor, and run <code>/status</code> to confirm what loaded.</div>
<p>JSON is a notation for data, with curly brackets, quotation marks and commas. It forgives nothing. One comma too many, and the file is not read. Claude Code reports this at the next start, so do not click the message away. If a setting does not seem to work, <code>/status</code> is the first place to go: it says which files have been read at all.</p>
''', easy=True, files=['~/.claude/settings.json', '.claude/settings.json', '.claude/settings.local.json'], kw=['settings.json', 'settings precedence', 'managed settings', 'settings.local.json', '$schema']),
    part('perms', '🚦', 'Permission rules: allow, ask and deny', '''
<h3>The guest list at the door</h3>
<p>At the door of a wedding party somebody is standing with three lists. On the first are the people who should on <b>no account</b> come in. On the second there are some about whom they should briefly ask the bride and groom. On the third are the guests.</p>
<p>They always check in this order. If an uncle is on the guest list <b>and</b> on the first list, he stays outside. Otherwise the first list would be good for nothing.</p>
<p class="key">Rules are checked deny first, then ask, then allow. The first match decides, and no allow rule can undo a deny rule.</p>
<ul><li><b>allow</b>: run without asking.</li><li><b>ask</b>: always ask, even in a relaxed mode.</li><li><b>deny</b>: never run.</li></ul>
<p>A rule consists of a tool and, in brackets, what it is about. <code>Bash(pytest *)</code> means: every command that begins with <code>pytest</code>. The star stands for anything. Without a star only exactly this one command is meant.</p>
<div class="tw"><table class="jt"><tr><th>Command</th><th>Rules: deny <code>Bash(rm *)</code>, ask <code>Bash(git push *)</code>, allow <code>Bash(pytest *)</code> and <code>Bash(git *)</code></th></tr>
<tr><td><code>pytest tests/</code></td><td>allow</td></tr>
<tr><td><code>git status</code></td><td>allow</td></tr>
<tr><td><code>git push origin main</code></td><td>ask (ask is checked before allow)</td></tr>
<tr><td><code>rm -rf build</code></td><td>deny</td></tr>
<tr><td><code>/bin/rm -rf build</code></td><td>no rule matches, so the permission mode decides</td></tr>
<tr><td><code>python manage.py migrate</code></td><td>no rule matches, so the permission mode decides</td></tr></table></div>
<p>Work out the third line yourself. <code>git push origin main</code> fits <code>Bash(git *)</code>, so it would be allowed. But it also fits <code>Bash(git push *)</code> in the ask list, and that one is checked first. So Claude asks. That is a good pattern: allow broadly, and take out the few things that go outside.</p>
<p>Now the last two. No list knows anything about <code>python manage.py migrate</code>. Then the permission mode from chapter 4 decides.</p>
<div class="warn">Look at the <code>/bin/rm</code> line. Pattern rules match the command as written, so <code>Bash(rm *)</code> does not catch <code>/bin/rm</code> or <code>bash -c 'rm ...'</code>. Use deny rules for clear cases and a <b>hook</b> for anything that truly must be stopped.</div>
<p>The person at the door has a list with <b>names</b>. If the unwelcome uncle introduces himself under his second name, he comes in. This is precisely the weakness of these rules. They compare text. They do not understand what a command does. For most things that is enough. For what must really never happen you need somebody who looks more closely, and that person is called a hook.</p>
''', easy=True, files=['.claude/settings.json'], kw=['permissions', 'allow', 'ask', 'deny', 'rule syntax', 'Bash()', 'Read()', 'WebFetch domain']),
    part('copy', '📄', 'Ready to copy settings files', '''
<h3>Three drawers to copy</h3>
<p>It is easier to change something that exists than to begin with an empty page. Here are three files, one for each of the lower levels. Read them once and take what fits.</p>
<p class="key">Safe commands go in the team file, your habits go in your user file, and your machine&rsquo;s quirks go in the local file.</p>
[[team]]
<p>Four commands that only check or look are allowed. <code>git push</code> is asked about, because it goes outside. And four things are forbidden. The first three keep secrets out of the conversation: the file <code>.env</code>, its relatives, and the folder <code>secrets</code>. Passwords and keys are usually kept there, and what Claude does not read cannot turn up in an answer by accident.</p>
<p>The path <code>./.env</code> begins with a dot and a slash. That means &ldquo;here in the project&rdquo;. Be careful with a single slash at the beginning: <code>/data</code> does <b>not</b> mean the root of your computer but the place of the settings file. For the real root two slashes are written, <code>//data</code>.</p>
[[personal]]
<p>In your own file there is what you like: which model, which mode, whether Claude may take notes.</p>
[[local]]
<p>And the third is about this one computer: an address with port 4100 and a command that only you need.</p>
<div class="cl-put"><ul><li><code>.claude/settings.json</code>: safe commands to allow, risky ones to ask about, secrets to deny, team hooks.</li>
<li><code>~/.claude/settings.json</code>: your model, your default mode, your personal hooks such as notifications.</li>
<li><code>.claude/settings.local.json</code>: your local URLs and extra allows. "Yes, and don't ask again" writes here.</li></ul></div>
<p>There is a safety device in this that you should know. If you download somebody else&rsquo;s project, there may be a <code>.claude/settings.json</code> in it. Could this simply switch off all the questions? No. The modes <code>auto</code> and <code>bypassPermissions</code> are ignored in project files, and allow rules only count once you have said that you trust this folder. What is forbidden, however, applies immediately. A stranger may make your door tighter but not open it.</p>
''', easy=True, files=['.claude/settings.json', '~/.claude/settings.json', '.claude/settings.local.json'], kw=['settings example', 'env', 'model', 'defaultMode', 'workspace trust']),
    part('hooks', '🪝', 'Hooks: code that runs on events', '''
<h3>The barrier at the car park</h3>
<p>In front of a car park there is a sign: &ldquo;Residents only&rdquo;. Most people keep to it. In front of another there is a barrier. There everybody keeps to it.</p>
<p><code>CLAUDE.md</code> is the sign. A <b>hook</b> is the barrier: a small program of yours that Claude Code starts by itself at a certain moment. Claude does not decide whether it runs. It always runs.</p>
<p class="key">A hook is your own small program that runs at a fixed moment, every time. Before a tool runs it can say stop.</p>
<div class="viz" data-viz="lanes" data-k="events"></div>
<p>Step through the request. You say &ldquo;deploy the cart&rdquo;, and even before Claude gets to read this, a hook adds something. Then Claude wants to do a <code>git push --force</code>. The barrier stays down. Then it changes a file, and a hook writes it in a book. When it has finished, one last hook can look over everything.</p>
<div class="tw"><table class="jt"><tr><th>Event</th><th>Fires</th><th>Typical use</th></tr>
<tr><td><code>SessionStart</code></td><td>a session begins or resumes</td><td>load fresh facts</td></tr>
<tr><td><code>UserPromptSubmit</code></td><td>you send a prompt</td><td>add context, block secrets in prompts</td></tr>
<tr><td><code>PreToolUse</code></td><td>before a tool runs, can block it</td><td>stop dangerous commands, protect files</td></tr>
<tr><td><code>PostToolUse</code></td><td>after a tool succeeds</td><td>format, lint, log</td></tr>
<tr><td><code>Notification</code></td><td>Claude needs your attention</td><td>desktop alert</td></tr>
<tr><td><code>Stop</code></td><td>Claude finishes its answer</td><td>run checks before it stops</td></tr>
<tr><td><code>PreCompact</code>, <code>SessionEnd</code></td><td>before compaction, at the end</td><td>save notes, clean up</td></tr>
</table></div>
<p>There are around thirty such moments by now, and you need four of them at the beginning: <code>PreToolUse</code> before something happens, <code>PostToolUse</code> afterwards, <code>UserPromptSubmit</code> when you say something, and <code>Notification</code> when Claude is waiting for you.</p>
<p>How do the two talk to each other? Quite simply. Claude Code slips a piece of paper under the door: in JSON it says what is about to happen. Your program reads it and closes with a number, the <b>exit code</b>. <b>0</b> means: I have nothing against it. <b>2</b> means: stop. And what it writes to the error output, Claude gets to read as the reason.</p>
<p>Remember the 2. A program that crashes usually ends with a <b>1</b>, and with most events that does <b>not</b> stop anything. A barrier with a broken motor is open. So test your hook before you rely on it.</p>
''', easy=True, files=['settings.json', '.claude/hooks/'], kw=['hooks', 'events', 'PreToolUse', 'PostToolUse', 'UserPromptSubmit', 'Notification', 'exit code 2', 'stdin JSON']),
    part('block', '⛔', 'Hook 1: block dangerous commands', '''
<h3>The guard with four sentences</h3>
<p>The guard in front of a building site has a short list. Nobody without a helmet. No children. Nothing with a naked flame. They do not have to understand what is being built. They only have to know these three cases for certain.</p>
<p>Our first hook is a guard of this kind. It looks at each command before it runs, and knows three patterns.</p>
<p class="key">A <code>PreToolUse</code> hook with the matcher <code>Bash</code> sees every command before it runs, and exit code 2 stops it.</p>
<ol class="steps"><li>Save the script in <code>.claude/hooks/</code>.</li>
<li>Register it under <code>PreToolUse</code> with the matcher <code>Bash</code> in <code>.claude/settings.json</code>.</li>
<li>Use <code>"$CLAUDE_PROJECT_DIR"</code> in the command so it works from any folder.</li>
<li>Test it by piping a sample event into it, exactly as below.</li></ol>
[[block]]
<p>Let us read the script. In the first line of the work it gets the note from under the door and takes the command from it. Then come three patterns, each with a reason: delete whole folders, force a push, drop a table. The loop compares. If something fits, it writes the reason and ends with <b>2</b>. If nothing fits, it ends with <b>0</b>.</p>
<p>The three events were really sent into it. <code>pytest -q</code> gets a 0. <code>rm -rf ~</code>, which would delete everything in the home folder, gets a 2. And the forced push too, together with advice on what to do instead: open a pull request.</p>
<p>This advice is worth a lot. &ldquo;Forbidden&rdquo; makes Claude try something else, perhaps something that is just as bad. &ldquo;Forbidden, do this instead&rdquo; leads it onto the right path. It is the same with people.</p>
<p>One honest word: three patterns do not catch everything either. Somebody can write a command in such a way that none fits. A guard is better than a sign, but the really important things should also be secured where they are. If the main branch cannot be overwritten on the server at all, the guard may even fall asleep once.</p>
''', easy=True, files=['.claude/hooks/block_dangerous.py', '.claude/settings.json'], kw=['PreToolUse', 'block command', 'exit 2', 'rm -rf', 'force push']),
    part('protect', '🔒', 'Hook 2: protect secret files, with a JSON answer', '''
<h3>&ldquo;Not this one, but ask over there&rdquo;</h3>
<p>A librarian says &ldquo;no&rdquo; in two ways. One only shakes their head. The other says: &ldquo;This volume may not leave the building. But you can look at it in the reading room, and the key is with my colleague.&rdquo; After the second no you know what to do.</p>
<p>With a hook there are these two ways as well. The exit code is the shake of the head. An answer in JSON is the sentence with the colleague.</p>
<p class="key">A hook can answer with JSON instead of an exit code: <code>deny</code>, <code>ask</code> or <code>allow</code>, together with a reason that Claude reads.</p>
[[protect]]
<p>This hook sits in front of the tools <code>Edit</code> and <code>Write</code> and does not look at the command but at the <b>path</b>. Four places are protected: the file with the passwords, the file with the exact versions, the inside of git, and generated code that would be overwritten the next time anyway.</p>
<p>Two events have been sent into it. For <code>cart.py</code> it says nothing at all, and nothing means: go ahead. For <code>.env</code> it prints an answer with <code>deny</code> and the sentence &ldquo;Ask the user to change it by hand.&rdquo;</p>
<p>Look at the structure. The decision is not at the top but in a box called <code>hookSpecificOutput</code>. If you put it outside, <b>nothing happens and nobody complains</b>. It is one of the most annoying mistakes, because everything looks right.</p>
<div class="tip">A hook that says <code>allow</code> still cannot override a deny rule in settings. Deny always wins.</div>
<p><code>ask</code> is the most polite of the three. Then Claude is not stopped, but you are asked. For files that are changed rarely but legitimately, this is often the best choice.</p>
''', files=['.claude/hooks/protect_files.py'], kw=['protect files', 'permissionDecision', 'deny', 'JSON output', '.env']),
    part('context', '📣', 'Hook 3: add live facts to prompts', '''
<h3>The note on the lift</h3>
<p>&ldquo;Out of order until Thursday.&rdquo; Such a note on the lift is worth more than any house rules, because it is <b>true today</b>. Nobody would write it into the house rules. On Friday it would be wrong.</p>
<p><code>CLAUDE.md</code> is the house rules. For what applies only today you need the note, and a hook can stick it on.</p>
<p class="key">A <code>UserPromptSubmit</code> hook can add today&rsquo;s facts to your request before Claude reads it, and only when they matter.</p>
[[context]]
<p>The hook looks at your request. If the word deploy, release or merge occurs in it, it reads the file <code>release-freeze.txt</code> and adds its content. Otherwise it stays silent.</p>
<p>Look at the two events. With the typing mistake on the About page there is no output. With &ldquo;deploy the new cart to production&rdquo; Claude also learns that everything is frozen until Friday 6 November, because of the Diwali sale. Then it will not simply begin but ask you for the ticket.</p>
<p>And how is the freeze ended? Somebody empties the file. No setting has to be changed and nobody has to be informed. If the note is gone, the lift is running again.</p>
<p>Other things that fit here: which branch you are on, what day of the week it is, who is on call. Keep it short. The text is added to <b>every</b> request that fits, and you pay for it each time.</p>
''', files=['.claude/hooks/release_status.py'], kw=['UserPromptSubmit', 'additionalContext', 'release freeze', 'inject context']),
    part('after', '🧹', 'Hook 4: after every edit, log, format or notify', '''
<h3>The visitors&rsquo; book, the brush and the bell</h3>
<p>After a visit, three things can happen. In the visitors&rsquo; book it says who was there. Somebody sweeps up behind them. And if the guest is standing at the door and nobody is coming, the bell rings.</p>
<p>These are the three hooks for <b>afterwards</b>. They do not stop anything. What has happened has happened.</p>
<p class="key"><code>PostToolUse</code> runs after a tool has succeeded and is right for logging and tidying up, and <code>Notification</code> calls you when Claude is waiting.</p>
[[audit]]
<p>The visitors&rsquo; book. For each changed file one line: which session, which tool, which file. After two events there are two lines. If you ask yourself three weeks later when <code>cart.py</code> was changed, you know where to look.</p>
<p>But the book has a gap. It only records what goes through <code>Edit</code> and <code>Write</code>. If Claude changes a file with a shell command, nobody writes it down. If you need <b>every</b> change, let a <code>Stop</code> hook look at the end of each turn at what git regards as changed.</p>
[[formatter]]
<p>The brush. After each change the file is formatted. The command takes the path from the note and hands it to <code>ruff format</code>. From then on nobody in the team argues about spaces, and it is not in <code>CLAUDE.md</code> either, because it happens by itself.</p>
[[notify]]
<p>And the bell. You give Claude a longer task and go and make some tea. After a while it needs a yes from you, and you are standing in the kitchen. With this hook a message appears on the screen. It is the smallest of all, and many people would not give it up again.</p>
''', files=['.claude/hooks/audit_log.py', '.claude/settings.json', '~/.claude/settings.json'], kw=['PostToolUse', 'audit log', 'ruff format', 'Notification hook', 'osascript']),
    part('check', '🩺', 'Check and debug', '''
<h3>The fire alarm on the first Saturday</h3>
<p>In many towns the sirens are tested on the first Saturday of the month. Not because there is a fire. But because nobody wants to find out during a fire that the siren has been broken since March.</p>
<p>A guard who is asleep is worse than none, because you rely on them.</p>
<p class="key">Test every hook by hand with a sample event before you trust it, and look in <code>/hooks</code> whether it is registered at all.</p>
[[hook-cmds]]
<p>Do it like this. Write a small event in a file, as you have seen above. Feed it to your script in the terminal. Then ask for the exit code. If it says 2 where it should say 2, and 0 where it should say 0, the script is all right. Only then do you look at whether it is <b>called</b>.</p>
<ul><li><b>Hook not firing?</b> Event names are case sensitive (<code>PreToolUse</code>, not <code>preToolUse</code>). The matcher must match the tool name.</li>
<li><b>Hook seems ignored?</b> Test the script on its own by piping JSON into it, as on this page.</li>
<li><b>JSON has no effect?</b> Make sure nothing else is printed before it, and that fields like <code>additionalContext</code> sit inside <code>hookSpecificOutput</code>.</li></ul>
<div class="warn">Hooks run with your user's permissions. Read every hook in a repository you clone before you trust the folder.</div>
<p>This sentence deserves to be read twice. A hook is a program, and it runs with <b>your</b> rights. If you copy somebody else&rsquo;s project, you copy their hooks too. Read them before you say that you trust this folder. It takes three minutes.</p>
<h3>A second example: the ferry timetable in the bay</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A small shipping company on a bay in the Basque Country runs three boats. The timetable is in a file from which the website, the app and the display boards at the quays are fed. Ane looks after it, together with Iker, who is in his second year of training. They use Claude Code for the changes, and there are many of those, because the tide has a say too.</p>
<p>In the first month two things go wrong. Once Claude also changes the file <code>prices.csv</code>, because it says something about &ldquo;timetable and prices&rdquo; in the request. Nobody notices until a passenger pays two euros too little. And once Iker lets it change the timetable for the <b>current</b> day at half past three, although the captain has long since printed his out.</p>
<p>Ane writes two lines in <code>CLAUDE.md</code>. Never change prices. Never change today&rsquo;s timetable. That helps for three weeks. Then, in a long conversation, it happens again.</p>
<p>&ldquo;It is a sign,&rdquo; she says to Iker. &ldquo;We need a barrier.&rdquo; They write the first hook together. It sits in front of <code>Edit</code> and <code>Write</code>, and if the path ends in <code>prices.csv</code>, it answers with <code>ask</code>. Not with <code>deny</code>, because twice a year the prices do change, and then Ane should be able to say yes.</p>
<p>The second one is more difficult. It has to look at the date in the file. Iker writes it, and it does not work: today&rsquo;s timetable can still be changed. He sits in front of it for an hour. Then he feeds it an event by hand and sees that it crashes, because the date is missing in one line. Exit code 1. &ldquo;And with 1 the barrier opens,&rdquo; says Ane. He rebuilds it so that it says 2 whenever it cannot read something. If in doubt, closed.</p>
<p>The third hook they do not plan at all. It is the bell. Iker had asked for it because he always fetches coffee while Claude is working.</p>
<p>In spring somebody from the port authority asks how they make sure that nobody changes the prices by mistake. Ane shows them eleven lines of Python. &ldquo;And what if somebody goes round it?&rdquo; &ldquo;Then the board at the quay still compares with yesterday every night,&rdquo; she says. &ldquo;One barrier is never enough. But it catches the tired people, and we are all tired sometimes.&rdquo;</p>
<h3>A wrong belief: a rule in capital letters is as good as a hook</h3>
<p>&ldquo;NEVER, UNDER ANY CIRCUMSTANCES&rdquo; remains a request. It works better than one in small letters, until there are five of them in the file. The difference between a rule and a hook is not how loud it is. It is who decides: with the rule Claude does, with the hook your program does.</p>
<h3>What you should take with you</h3>
<p>Settings lie on five levels, single values come from the highest and lists are joined. With permissions deny beats everything, then comes ask, then allow. They compare text, so they are a guest list and not a bodyguard. A hook always runs, 0 lets through, 2 stops, and a crash with 1 usually stops nothing. Test it by hand. And whatever is really dangerous should also be secured in the place where it lies.</p>
<p>Something for today: add one single line to your settings, <code>"deny": ["Read(./.env)"]</code>. Then ask Claude to read you the file <code>.env</code>, and watch what happens.</p>
''', files=['settings.json'], kw=['/hooks', '/permissions', '/status', 'debug hooks', 'claude --debug']),
]

DG = {
    'stack': {'t': 'Which settings file wins', 'w': 900, 'h': 300,
              'n': [['m', 20, 20, 260, 46, 'managed settings', {'c': 3, 'sub': 'organisation', 'i': 'Nothing below can override these keys.'}],
                    ['c', 20, 76, 260, 46, '--settings flag', {'c': 2, 'sub': 'one session'}],
                    ['l', 20, 132, 260, 46, '.claude/settings.local.json', {'c': 5, 'sub': 'you, this project'}],
                    ['p', 20, 188, 260, 46, '.claude/settings.json', {'c': 0, 'sub': 'team'}],
                    ['u', 20, 244, 260, 46, '~/.claude/settings.json', {'c': 4, 'sub': 'you, everywhere'}],
                    ['r', 420, 110, 200, 70, 'final settings', {'c': 1, 'sh': 'pill'}],
                    ['k', 680, 60, 200, 56, 'single keys', {'c': 2, 'sub': 'highest wins', 'i': 'model, defaultMode and so on come from the highest file that sets them.'}],
                    ['ls', 680, 170, 200, 56, 'lists', {'c': 0, 'sub': 'combined', 'i': 'allow, ask and deny rules from every file are merged.'}]],
              'e': [['m', 'r'], ['c', 'r'], ['l', 'r'], ['p', 'r'], ['u', 'r'], ['r', 'k'], ['r', 'ls']],
              'st': [[['u', 'p', 'u>r', 'p>r'], 'Your user file and the team file are read.'],
                     [['l', 'c', 'l>r', 'c>r'], 'Your local file and any command line settings sit above them.'],
                     [['m', 'm>r', 'r'], 'Managed settings sit on top of everything.'],
                     [['k', 'ls', 'r>k', 'r>ls'], 'Single values come from the highest file. Rule lists are joined together.']]},
}

LANES = {
    'events': {'t': 'Hooks along one request', 's': 'Step through a request and see which events fire.', 'code': 'session starts\nyou: "deploy the cart"\nClaude runs: git push --force\nClaude edits app/cart.py\nClaude finishes',
               'lanes': ['What happens', 'Hook that fires'], 'tone': [2, 3],
               'steps': [{'l': 1, 'v': [['session starts'], ['SessionStart']], 'm': 'A SessionStart hook can load fresh facts.'},
                         {'l': 2, 'v': [['session starts', 'you send a prompt'], ['SessionStart', 'UserPromptSubmit: adds freeze notice']], 'm': 'Your prompt mentions deploy, so the release status is added.'},
                         {'l': 3, 'v': [['session starts', 'you send a prompt', 'Bash: git push --force'], ['SessionStart', 'UserPromptSubmit', 'PreToolUse: exit 2, blocked']], 'm': 'PreToolUse blocks the force push. Claude reads the reason.'},
                         {'l': 4, 'v': [['session starts', 'you send a prompt', 'Bash: blocked', 'Edit app/cart.py'], ['SessionStart', 'UserPromptSubmit', 'PreToolUse', 'PostToolUse: logged']], 'm': 'After the edit, PostToolUse logs or formats the file.'},
                         {'l': 5, 'v': [['session starts', 'you send a prompt', 'Bash: blocked', 'Edit app/cart.py', 'answer'], ['SessionStart', 'UserPromptSubmit', 'PreToolUse', 'PostToolUse', 'Stop']], 'm': 'When Claude finishes, a Stop hook can run final checks.'}]},
}

INFO = {'title': 'Settings guide Claude, hooks guard it', 'panels': [
    panel([['e', '⚙️'], ['t', 'managed > local > project > user', {'b': 1, 'size': 11}]], 'Five levels', 'Higher files win for single keys.', 'Rule lists are merged.'),
    panel([['e', '🚦'], ['t', 'deny → ask → allow', {'b': 1}]], 'Permission rules', 'Deny always wins.', 'Patterns match the command as written.'),
    panel([['e', '🪝'], ['t', 'PreToolUse, exit 2', {'b': 1}]], 'Hooks', 'Code that always runs.', 'Exit 2 blocks and tells Claude why.'),
    panel([['e', '📣'], ['t', 'additionalContext', {'b': 1}]], 'Add facts', 'Hooks can inform, not only block.', 'Freeze notices, branch names, dates.')],
    'remember': 'CLAUDE.md asks nicely. Permission rules and hooks make sure.'}

REAL = [
    ['🏥', 'A hospital IT team', 'Denies Read on every folder with patient exports and adds a PreToolUse hook that blocks any command containing their database host.'],
    ['🛍️', 'An online shop', 'Uses a UserPromptSubmit hook during the festival sale freeze, so anyone asking Claude to deploy is reminded of the rules first.'],
    ['🏗️', 'A platform team', 'Formats every edited file with a PostToolUse hook, so reviews never argue about spacing again.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter covers settings files, permission rules, and hooks that run real code on events, with every hook run for real.',
        'यह अध्याय settings files, permission rules और hooks सिखाता है, हर hook असल में चलाकर।',
        'ಈ ಅಧ್ಯಾಯ settings files, permission rules ಮತ್ತು hooks ಕಲಿಸುತ್ತದೆ.',
        'ଏହି ଅଧ୍ୟାୟ settings files, permission rules ଓ hooks ଶିଖାଏ।',
        'يغطي هذا الفصل ملفات الإعدادات وقواعد الأذونات والخطافات مع تشغيل كل خطاف فعليًا.',
        'Dieses Kapitel behandelt Einstellungsdateien, Berechtigungsregeln und Hooks, jeder Hook echt ausgeführt.'),
    say('files', 'Settings files', 'Managed settings win, then the command line, local, project and user files. Single keys come from the highest file, rule lists are merged.',
        'Managed settings सबसे ऊपर, फिर command line, local, project और user।',
        'Managed settings ಮೇಲೆ, ನಂತರ command line, local, project, user.',
        'Managed settings ଉପରେ, ତାପରେ command line, local, project, user.',
        'الإعدادات المُدارة أعلى، ثم سطر الأوامر والمحلي والمشروع والمستخدم.',
        'Verwaltete Einstellungen gewinnen, dann Kommandozeile, lokal, Projekt und Benutzer.'),
    say('perms', 'Permission rules', 'Rules are checked deny first, then ask, then allow. Patterns match the command as written, so use hooks for must never rules.',
        'पहले deny, फिर ask, फिर allow। ज़रूरी रोक के लिए hooks।',
        'ಮೊದಲು deny, ನಂತರ ask, ನಂತರ allow. ಕಡ್ಡಾಯಕ್ಕೆ hooks.',
        'ପ୍ରଥମେ deny, ତାପରେ ask, ତାପରେ allow. ବାଧ୍ୟତାମୂଳକ ପାଇଁ hooks.',
        'الرفض أولًا ثم السؤال ثم السماح. استخدم الخطافات لما يجب منعه دائمًا.',
        'Erst verweigern, dann fragen, dann erlauben. Für absolute Verbote Hooks nutzen.'),
    say('copy', 'Settings to copy', 'The team file holds safe allows and secret denies, your user file holds your model and mode, and the local file holds your machine details.',
        'Team file में allow और deny, user file में model, local file में मशीन की जानकारी।',
        'Team file ನಲ್ಲಿ allow ಮತ್ತು deny, user file ನಲ್ಲಿ model, local file ನಲ್ಲಿ ಯಂತ್ರ ವಿವರ.',
        'Team file ରେ allow ଓ deny, user file ରେ model, local file ରେ ଯନ୍ତ୍ର ବିବରଣୀ।',
        'ملف الفريق للسماح والرفض وملفك للنموذج والملف المحلي لتفاصيل جهازك.',
        'Teamdatei für Erlauben und Verbieten, Benutzerdatei für Modell, lokale Datei für deinen Rechner.'),
    say('hooks', 'Hooks', 'A hook is a command that always runs on an event. It reads JSON on standard input and answers with exit code zero, exit code two to block, or JSON.',
        'Hook एक command है जो event पर हमेशा चलता है। Exit 2 रोकता है।',
        'Hook ಎಂದರೆ event ನಲ್ಲಿ ಯಾವಾಗಲೂ ಓಡುವ command. Exit 2 ತಡೆಯುತ್ತದೆ.',
        'Hook ହେଉଛି event ରେ ସବୁବେଳେ ଚାଲୁଥିବା command. Exit 2 ଅଟକାଏ।',
        'الخطاف أمر يعمل دائمًا عند حدث. رمز الخروج 2 يمنع.',
        'Ein Hook ist ein Befehl, der bei einem Ereignis immer läuft. Exit 2 blockiert.'),
    say('block', 'Block commands', 'A PreToolUse hook on Bash blocks force pushes and deleting whole folders, and tells Claude why.',
        'PreToolUse hook force push और folder मिटाने को रोकता है।',
        'PreToolUse hook force push ಮತ್ತು folder ಅಳಿಸುವಿಕೆ ತಡೆಯುತ್ತದೆ.',
        'PreToolUse hook force push ଓ folder ବିଲୋପ ଅଟକାଏ।',
        'خطاف PreToolUse يمنع الدفع القسري وحذف المجلدات.',
        'Ein PreToolUse-Hook blockiert Force-Push und das Löschen ganzer Ordner.'),
    say('protect', 'Protect files', 'A hook can answer with JSON to deny an edit to secret files with a clear reason.',
        'Hook JSON से secret files की edit मना कर सकता है।',
        'Hook JSON ಮೂಲಕ secret files edit ನಿರಾಕರಿಸಬಹುದು.',
        'Hook JSON ଦ୍ୱାରା secret files edit ମନା କରିପାରେ।',
        'يمكن للخطاف أن يرد بـ JSON ليرفض تعديل الملفات السرية.',
        'Ein Hook kann mit JSON Änderungen an geheimen Dateien verweigern.'),
    say('context', 'Add facts', 'A UserPromptSubmit hook adds live facts, like a release freeze, to the prompts that need them.',
        'UserPromptSubmit hook ज़रूरी prompts में ताज़ा जानकारी जोड़ता है।',
        'UserPromptSubmit hook ಅಗತ್ಯ prompts ಗೆ ಹೊಸ ಮಾಹಿತಿ ಸೇರಿಸುತ್ತದೆ.',
        'UserPromptSubmit hook ଦରକାରୀ prompts ରେ ନୂଆ ତଥ୍ୟ ଯୋଡେ।',
        'خطاف UserPromptSubmit يضيف معلومات حية للموجّهات.',
        'Ein UserPromptSubmit-Hook fügt aktuelle Fakten zu passenden Prompts hinzu.'),
    say('after', 'After edits', 'PostToolUse hooks log, format or check every file Claude changes, and Notification hooks alert you when Claude is waiting.',
        'PostToolUse hooks हर बदली file को log या format करते हैं।',
        'PostToolUse hooks ಪ್ರತಿ file log ಅಥವಾ format ಮಾಡುತ್ತವೆ.',
        'PostToolUse hooks ପ୍ରତି file log ବା format କରେ।',
        'خطافات PostToolUse تسجّل أو تنسّق كل ملف يغيره Claude.',
        'PostToolUse-Hooks protokollieren oder formatieren jede geänderte Datei.'),
    say('check', 'Debugging', 'Use slash hooks, slash permissions and slash status to check, and test each hook by piping JSON into it.',
        '/hooks, /permissions और /status से जांचें।',
        '/hooks, /permissions, /status ಬಳಸಿ ಪರಿಶೀಲಿಸಿ.',
        '/hooks, /permissions, /status ରେ ଯାଞ୍ଚ କରନ୍ତୁ।',
        'استخدم /hooks و/permissions و/status للتحقق.',
        'Prüfe mit /hooks, /permissions und /status.'),
    say('practice', 'Practice', 'Practise matching rules, reading hook input and writing a tiny blocking hook.',
        'Rules मिलाने और hook लिखने का अभ्यास।',
        'Rules ಹೊಂದಿಸುವ ಮತ್ತು hook ಬರೆಯುವ ಅಭ್ಯಾಸ.',
        'Rules ମେଳ ଓ hook ଲେଖିବାର ଅଭ୍ୟାସ।',
        'تدرّب على مطابقة القواعد وكتابة خطاف.',
        'Übe Regeln abzugleichen und einen Hook zu schreiben.'),
]

QUIZ = [
    quiz('e', 'Which settings file is shared with your team through git?', ['.claude/settings.json', '.claude/settings.local.json', '~/.claude/settings.json', '~/.claude.json'], 0, 'In the project, not local.', 'The local file is personal and not committed.'),
    quiz('e', 'Which hook event can block a tool before it runs?', ['PreToolUse', 'PostToolUse', 'SessionEnd', 'Notification'], 0, 'Before.', 'PreToolUse runs before the tool and can stop it.'),
    quiz('e', 'What exit code from a hook blocks the action?', ['2', '0', '1', '200'], 0, 'Not zero.', 'Exit 2 blocks, and stderr goes to Claude as the reason.'),
    quiz('m', 'A command matches an allow rule and a deny rule. What happens?', ['It is denied', 'It is allowed', 'Claude picks one', 'The newer rule wins'], 0, 'Order of checking.', 'Deny is checked first and an allow cannot override it.'),
    quiz('m', 'Which rule stops Claude reading your .env file?', ['"deny": ["Read(./.env)"]', '"allow": ["Read(./.env)"]', '"ask": ["Edit(.env)"]', '"env": {".env": false}'], 0, 'Deny a read.', 'Read(./.env) in the deny list blocks reading it.'),
    quiz('m', 'Where must additionalContext go in a UserPromptSubmit hook\'s JSON?', ['Inside hookSpecificOutput', 'At the top level', 'In stderr', 'In the settings file'], 0, 'Nested.', 'At the top level it is silently ignored.'),
    quiz('h', 'Why can Bash(rm *) fail to stop /bin/rm -rf build?', ['Rules match the command as written', 'rm is always allowed', 'Deny rules only work on Windows', 'Hooks override it'], 0, 'Spelling of the command.', 'Use a hook when a rule must hold for every way of writing a command.'),
    quiz('h', 'A project file sets defaultMode to bypassPermissions. What happens?', ['It is ignored, it must be set in user or managed settings', 'Every teammate loses prompts', 'Claude Code refuses to start', 'Only deny rules are skipped'], 0, 'Safety.', 'A repository cannot switch your safety checks off.'),
    quiz('x', 'A PreToolUse hook returns "allow" but a deny rule matches. Result?', ['Denied', 'Allowed', 'Asked', 'The hook crashes'], 0, 'Deny first.', 'Hook decisions never override deny rules.'),
    quiz('x', 'Your hook must see every file Claude changes, even through Bash. What is the safest addition?', ['A Stop hook that scans the working tree each turn', 'A longer CLAUDE.md', 'A PostToolUse hook on Edit only', 'An output style'], 0, 'Bash can write files too.', 'The docs suggest a Stop hook or matching Bash and checking git status.'),
]

CALC = [
    calc('e', 'How many levels are in the settings precedence list?', '5', 'Count them.', ['Managed, command line, local, project, user.']),
    calc('e', 'In the hook run, which exit code did pytest -q get?', '0', 'Read the output.', ['pytest is not banned, so the hook exits 0.']),
    calc('m', 'In the rule matching table, how many of the 6 commands were denied?', '1', 'Read the table.', ['Only rm -rf build matched a deny rule. /bin/rm was not matched.']),
    calc('m', 'The team file allows 4 commands and your local file allows 1 more. How many allow rules apply?', '5', 'Lists are merged.', ['<span class="eq">4 + 1 = 5</span>']),
    calc('h', 'A hook takes 40 ms and runs on 300 tool calls a day. How many seconds a day does it add?', '12', 'Milliseconds to seconds.', ['<span class="eq">40 × 300 = 12,000 ms</span>', '<span class="eq">12,000 ÷ 1,000 = 12 s</span>']),
    calc('x', 'The audit log ran on 2 events. How many lines does .claude/edits.log hold at the end?', '2', 'One line per event.', ['Each PostToolUse event appends one line.']),
]

EX = []

T = {
    'slug': 'claude-settings-hooks', 'title': 'settings.json, Permissions and Hooks', 'short': 'Settings and hooks', 'emoji': '🪝', 'module': MODULE, 'minutes': 18,
    'lead': 'The five settings levels and which one wins, allow, ask and deny rules and how they are matched, ready to copy settings files for the team, for you and for your machine, and four real hooks that block commands, protect files, add live facts and log edits, each run with the JSON Claude Code sends.',
    'plain': 'Settings are the house rules for Claude Code. Hooks are guards at the door: small programs that run every time something happens and can say "stop".',
    'desc': 'Claude Code settings.json and hooks: settings precedence, permission rules, allow ask deny, settings examples, hook events, PreToolUse, PostToolUse, UserPromptSubmit and Notification hooks.',
    'summary': 'Settings files and precedence, permission rules with a run of deny, ask and allow matching, ready to copy team, personal and local settings, hook events and how hooks talk through stdin and exit codes, four hooks run for real (block dangerous commands, protect files with a JSON answer, add a release freeze notice, log every edit), the official format and notification hooks, and debugging with /hooks, /permissions and /status.',
    'keywords': ['settings.json', 'settings.local.json', 'permissions', 'allow', 'deny', 'ask', 'hooks', 'PreToolUse', 'PostToolUse', 'UserPromptSubmit', 'Notification', 'exit code 2', '/hooks', 'defaultMode'],
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'lanes': LANES, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
