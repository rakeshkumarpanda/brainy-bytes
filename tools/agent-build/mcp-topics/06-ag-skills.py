# MCP 2.3: Agent Skills and AGENTS.md. Checked against the Agent Skills specification at agentskills.io (a skill is a
# folder with SKILL.md: YAML frontmatter with name, 1 to 64 lowercase letters, digits and single hyphens, matching the
# folder name, and description, 1 to 1024 characters, saying what it does and when to use it; optional license,
# compatibility (up to 500 characters), metadata and experimental allowed-tools; optional scripts/, references/ and
# assets/ folders; progressive disclosure: metadata about 100 tokens loaded at startup, the body under 5,000 tokens
# recommended and loaded on activation, resources loaded as needed, SKILL.md kept under 500 lines; validation with
# skills-ref validate), Anthropic's launch of Agent Skills (October 2025) and the open standard (December 2025), the
# donation of Agent Skills to the Agentic AI Foundation (22 October 2026), and the AGENTS.md format (agents.md, a
# founding AAIF project contributed by OpenAI on 9 December 2025).
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, local, lab

chapter('ag-skills')
K = Kit()

K.code('discover', r'''
# Level 1 of progressive disclosure: read only the frontmatter of each SKILL.md, then pick a skill for the task.
SKILLS = {
    "xlsx-charts": "---\nname: xlsx-charts\ndescription: Make charts and summaries from spreadsheets. Use for Excel, CSV or chart requests.\n---\n# Steps ...",
    "pdf-forms": "---\nname: pdf-forms\ndescription: Fill in and read PDF forms. Use when the user mentions a PDF or a form.\n---\n# Steps ...",
    "release-notes": "---\nname: release-notes\ndescription: Turn merged pull requests into release notes. Use for changelogs.\n---\n# Steps ...",
}

def frontmatter(text):
    head = text.split("---")[1]
    meta = {}
    for line in head.strip().splitlines():
        key, value = line.split(":", 1)
        meta[key.strip()] = value.strip()
    return meta

catalog = [frontmatter(t) for t in SKILLS.values()]

def pick(task):
    words = set(task.lower().replace(",", " ").split())
    best, score = None, 0
    for m in catalog:
        hits = len(words & set(m["description"].lower().replace(",", " ").replace(".", " ").split()))
        if hits > score:
            best, score = m["name"], hits
    return best

print([m["name"] for m in catalog])
print(pick("make a chart from this csv file"))
print(pick("fill in the visa form pdf"))
''')

K.code('names', r'''
# The naming rules from the Agent Skills specification.
import re

def check_name(name, folder):
    problems = []
    if not 1 <= len(name) <= 64:
        problems.append("must be 1 to 64 characters")
    if not re.fullmatch(r"[a-z0-9-]+", name):
        problems.append("only lowercase letters, digits and hyphens")
    if name.startswith("-") or name.endswith("-"):
        problems.append("no hyphen at the start or end")
    if "--" in name:
        problems.append("no double hyphens")
    if name != folder:
        problems.append("must match the folder name")
    return problems or ["ok"]

for name, folder in [("pdf-forms", "pdf-forms"), ("PDF-Forms", "PDF-Forms"), ("pdf--forms", "pdf--forms"), ("notes", "release-notes")]:
    print(name.ljust(12), check_name(name, folder))
''')

SKILL_MD = '''---
name: xlsx-charts
description: Make charts and monthly summaries from spreadsheets. Use when the user shares an Excel, CSV or
  Google Sheets export and asks for a chart, a trend, totals by month or a quick summary.
license: Apache-2.0
metadata:
  author: finance-team
  version: "1.2"
---

# Spreadsheet charts

## Steps
1. Run `python scripts/inspect.py <file>` to list sheets, columns and row counts.
2. Ask which column holds dates and which holds amounts, unless it is obvious.
3. Run `python scripts/monthly_chart.py <file> --date <col> --value <col>`.
4. Show the chart and a three line summary: best month, worst month, overall trend.

## Rules
- Never change the original file. Write outputs to a new file.
- For currency formats, read references/currency.md first.'''

AGENTS_MD = '''# AGENTS.md

## Setup
- Install: `uv sync`
- Run the app: `uv run python -m library`

## Tests
- Run all tests with `uv run pytest -q` before every commit.
- Add a test for every bug fix.

## Style
- Python 3.12, type hints on every function, ruff for linting.
- Never commit secrets. Settings come from environment variables.'''

TS_LOAD = r'''
// Progressive disclosure: count how many tokens each level puts into the context.
type Skill = { name: string; description: string; bodyTokens: number; refs: Record<string, number> };

const skills: Skill[] = [
  { name: "xlsx-charts", description: "Charts and summaries from spreadsheets", bodyTokens: 1800, refs: { "currency.md": 900 } },
  { name: "pdf-forms", description: "Fill in and read PDF forms", bodyTokens: 2200, refs: { "fields.md": 1500 } },
  { name: "release-notes", description: "Release notes from merged pull requests", bodyTokens: 1200, refs: {} },
];
const META = 100;

function contextFor(task: string, needRef?: string): number {
  let tokens = skills.length * META;
  const hit = skills.find((s) => s.description.toLowerCase().split(" ").some((w) => w.length > 3 && task.toLowerCase().includes(w)));
  if (!hit) return tokens;
  tokens += hit.bodyTokens;
  if (needRef && hit.refs[needRef]) tokens += hit.refs[needRef];
  return tokens;
}

console.log("no match:", contextFor("what is the capital of Peru"));
console.log("chart task:", contextFor("make charts from this spreadsheet"));
console.log("chart task with currency rules:", contextFor("make charts from this spreadsheet", "currency.md"));
console.log("everything up front:", skills.reduce((t, s) => t + META + s.bodyTokens + Object.values(s.refs).reduce((a, b) => a + b, 0), 0));
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'Teaching an agent a skill', f'''
{talk('MCP gives an agent new tools, like hands. But many tasks also need know how: the steps your finance team follows to make a monthly chart, or your company’s rules for release notes. Writing all of that into the system prompt wastes context on every call, even when it is not needed. Agent Skills solve this. A skill is a folder with a file called SKILL dot md: a short name and description at the top, then the instructions, and optional scripts and reference files. Anthropic launched Agent Skills in October 2025, published the format as an open standard in December 2025, and donated it to the Agentic AI Foundation in October 2026. Many agents now read the same skill folders.')}
{wwh('A folder with SKILL.md (name, description, instructions) plus optional scripts, references and assets.',
     'Agents need procedures and company know how, but loading all of it on every call is too costly.',
     'At startup only names and descriptions load. A matching task loads the instructions. Scripts and references load only when a step needs them.')}
{scene('the recipe box', '<p>A good cook does not memorise every recipe in the house. The recipe box has cards with titles on the top edge. When you want to bake a cake, you flip through the titles, pull out the cake card, and only then read the steps. If the card says “see the frosting card”, you pull that one too. Skills work the same way: titles first, full card when needed.</p>')}
{viz('agskills')}
''', kw=['Agent Skills', 'SKILL.md', 'know how', 'procedures', 'open standard', 'progressive disclosure'])

K.lesson('format', 'The SKILL.md format', f'''
{talk('The file starts with YAML frontmatter between two lines of three dashes. Two fields are required. The name must be 1 to 64 characters of lowercase letters, digits and single hyphens, and must match the folder name. The description can be up to 1,024 characters and must say what the skill does and when to use it, with the words a user is likely to say. That description is the only thing the agent sees until it decides to use the skill, so it matters most. After the frontmatter comes ordinary Markdown with the steps. Keep it under about 500 lines, and move long details into separate reference files.')}
{local('xlsx-charts/SKILL.md', SKILL_MD, {2: 'The name: lowercase and hyphens, the same as the folder.', 3: 'What it does and when to use it, with the words users say.', 5: 'Optional fields: license, metadata, compatibility, allowed-tools.', 13: 'Instructions can tell the agent to run a script. Only its output enters the context.', 20: 'Point to a reference file. It is read only when this rule applies.'}, lang='markdown', how='Put the folder where your agent looks for skills, such as a skills folder in your project or home directory. Check the agent’s documentation for the exact place, and run <code>skills-ref validate ./xlsx-charts</code> to check the format.')}
{run('names')}
{table(['Part', 'Required', 'Loaded when'], [
    ['name, description (frontmatter)', 'Yes', 'At startup, for every installed skill (about 100 tokens each)'],
    ['Markdown body', 'Yes', 'When the agent picks this skill (keep under 5,000 tokens)'],
    ['scripts/', 'No', 'Run when a step says so. The code itself is not read into context.'],
    ['references/', 'No', 'Read only when a step needs that detail'],
    ['assets/', 'No', 'Templates, images and data used by scripts']])}
''', kw=['SKILL.md', 'frontmatter', 'name rules', 'description', '1024 characters', 'scripts', 'references', 'assets', 'skills-ref'])

K.lesson('load', 'Progressive disclosure in action', f'''
{talk('Here is how an agent chooses a skill. It reads only the frontmatter of every SKILL dot md, keeps the names and descriptions, and compares them with the task. The TypeScript program then counts tokens. With three skills installed, a task that matches none adds only three hundred tokens. A chart task adds the chart instructions. Only a task that needs the currency rules adds that reference file. Loading everything up front would cost several times more, on every single call.')}
{run('discover')}
{tsrun('progressive_disclosure', TS_LOAD, {2: 'A skill: its metadata, the size of its body, and its reference files.', 9: 'About 100 tokens of metadata per skill, always loaded.', 13: 'Find a skill whose description matches the task.', 15: 'Activation: add the body of the chosen skill.', 16: 'A reference file is added only when the task needs it.'})}
''', kw=['progressive disclosure', 'activation', 'tokens', 'context budget', 'matching'])

K.lesson('vs', 'Skills, MCP, AGENTS.md and prompts', f'''
{talk('These ideas fit together. MCP connects an agent to tools and data, such as your spreadsheet store. A skill teaches the agent how to do a job well with those tools, such as your team’s chart rules. AGENTS dot md is a plain Markdown file at the root of a code project that tells coding agents how to build, test and follow the project’s style. It is often called a README for agents, and it is also a founding project of the Agentic AI Foundation. Claude Code reads a similar file called CLAUDE dot md. And the system prompt still holds the few rules that apply to every single call.')}
{versus('Which one do I need?', ['', 'What it gives', 'Loaded'], [
    ['MCP server', 'Tools and data from other systems', 'Tool definitions every call'],
    ['Agent Skill', 'Procedures, rules, scripts for a kind of task', 'Name and description always, the rest on demand'],
    ['AGENTS.md', 'How to work in this code project', 'When the agent works in that project'],
    ['System prompt', 'Rules for every call', 'Always, in full']],
    'Use MCP for access, skills for know how, AGENTS.md for project conventions, and keep the system prompt short.')}
{local('AGENTS.md (at the root of a repository)', AGENTS_MD, {3: 'How to set up, in exact commands.', 7: 'How to test. Agents follow this before they commit.', 11: 'Style and safety rules for this project.'}, lang='markdown', how='Add this file to the root of your project. Coding agents that support AGENTS.md read it when they work there.')}
''', kw=['AGENTS.md', 'CLAUDE.md', 'MCP and skills', 'system prompt', 'README for agents'])

K.lesson('safe', 'Using skills safely', f'''
{talk('A skill can contain scripts, and the agent may run them. So a skill from a stranger is like a program from a stranger. Install skills only from sources you trust, read SKILL dot md and every script before you add it, and watch for instructions that send data somewhere or ask for more permissions than the job needs. Run skills in a sandbox with only the access the task needs. Inside a company, keep skills in a reviewed repository with owners and versions, just like code.')}
{table(['Check', 'Why'], [
    ['Read SKILL.md and every script', 'Instructions and code run with the agent’s power'],
    ['Look for network calls and unexpected uploads', 'A skill could quietly send data out'],
    ['Check allowed-tools and requested access', 'Least privilege'],
    ['Pin the version and review changes', 'A trusted skill can change later'],
    ['Run in a sandbox', 'A mistake stays contained']])}
{see('agents', 'ag-sandbox', 'Sandboxes for code', 'Where skill scripts should run.')}
''', kw=['skill security', 'trusted sources', 'scripts', 'sandbox', 'supply chain'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows a skill is a folder that teaches an agent a task. A student writes a SKILL dot md with a clear description and steps. A professional adds scripts and reference files, validates them, and reviews third party skills before installing. An expert builds a library of skills for a team, measures when each one is picked correctly, and keeps instructions short so context stays small.')}
{ladder(
    '<p>A skill is a folder that teaches an agent one kind of task.</p>',
    '<p>Writes SKILL.md with a sharp description and clear steps.</p>',
    '<p>Adds scripts and references, validates, reviews skills before install.</p>',
    '<p>Runs a team skill library, measures selection, keeps context small.</p>')}
{grow('Know what a skill is.', 'Write one.', 'Run a skill library.')}
{lab('Write your first skill', 'Make a folder <code>study-notes</code> with a SKILL.md. Name: study-notes. Description: “Turn a chapter or lecture transcript into short revision notes with key terms and five quiz questions. Use when the user shares study material and asks for notes or revision.” Write four steps in the body. Add <code>references/format.md</code> with your preferred note layout and point to it from step 3. Check the name rules with the program above, then try it in an agent that supports skills.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Agent Skills</b>: a folder with SKILL.md plus optional scripts/, references/, assets/. Open standard, now under the Agentic AI Foundation.',
    '<b>Frontmatter</b>: name (1 to 64 lowercase letters, digits, hyphens, same as the folder) and description (up to 1,024 characters, what and when).',
    '<b>Progressive disclosure</b>: metadata at startup (about 100 tokens each), body on activation (under 5,000 tokens), resources when needed.',
    '<b>Fit</b>: MCP for access, skills for know how, AGENTS.md for project conventions, a short system prompt.',
    '<b>Safety</b>: skills can run scripts. Trusted sources, review, pin versions, sandbox.'],
    'Agent design 1.1: context engineering, deciding what the model sees.')}
{files('Two tasks: check a skill name, and read SKILL.md frontmatter.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which file must every skill folder contain?', ['README.txt', 'SKILL.md', 'index.html', 'main.py'], 1, 'The skill file.', 'SKILL.md.')
K.quiz('e', 'Which two frontmatter fields are required?', ['title and author', 'name and description', 'version and license', 'tools and model'], 1, 'Two only.', 'name and description.')
K.quiz('e', 'What does MCP give an agent that a skill usually does not?', ['Know how', 'Connections to tools and data in other systems', 'A name', 'A description'], 1, 'Hands.', 'Skills give procedures.')
K.quiz('e', 'AGENTS.md is best described as', ['A database', 'A README for coding agents in a project', 'A model', 'A tool'], 1, 'Project guide.', 'Setup, tests, style.')
K.quiz('m', 'Which name is valid?', ['PDF-Forms', 'pdf--forms', 'pdf-forms', '-pdf'], 2, 'Rules.', 'Lowercase, single hyphens, not at the ends.')
K.quiz('m', 'At startup, how much of each skill is loaded?', ['Everything', 'Only the name and description', 'Only scripts', 'Nothing'], 1, 'Level 1.', 'About 100 tokens each.')
K.quiz('m', 'A skill tells the agent to run scripts/build.py. What enters the context?', ['The whole script', 'Only the script’s output', 'Nothing', 'The model weights'], 1, 'Execution.', 'Code runs, output is read.')
K.quiz('m', 'What is the longest description allowed?', ['64 characters', '1,024 characters', '500 lines', 'No limit'], 1, 'Spec limit.', '64 is the name limit.')
K.quiz('h', 'Why does the description matter so much?', ['It is printed', 'It is the only part the agent sees when deciding to use the skill', 'It sets the price', 'It names the folder'], 1, 'Selection.', 'Say what and when, with users’ words.')
K.quiz('h', 'You found a useful skill on a public site. Before installing, you should', ['Install at once', 'Read SKILL.md and every script, check for data leaving, pin the version, run in a sandbox', 'Rename it', 'Delete the scripts folder'], 1, 'Supply chain.', 'Skills run with your agent’s power.')
K.quiz('x', 'Interview: a team’s system prompt is 9,000 tokens of procedures for 12 kinds of task. Improve it.', ['Make it longer', 'Move each procedure into its own skill with a sharp description, keep only universal rules in the system prompt, and measure that the right skill is picked', 'Delete all procedures', 'Use a bigger model only'], 1, 'Progressive disclosure.', 'Each call then carries about 1,200 tokens of metadata plus one body.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', '20 skills are installed. At about 100 tokens of metadata each, how many tokens at startup?', '2000', 'Multiply.', ['20 &times; 100.', 'Names and descriptions.', eq('2,000 tokens')], check=2000)
K.calc('e', 'A skill name can be at most 64 characters. A name is 23. How many more could it have?', '41', 'Subtract.', ['64 &minus; 23.', 'Spare.', eq('41')], check=41)
K.calc('m', 'Each of 20 skills has a 2,500 token body. Loading every body up front costs how many tokens?', '50000', 'Multiply.', ['20 &times; 2,500.', 'All bodies.', eq('50,000 tokens')], check=50000)
K.calc('m', 'With progressive disclosure, one task loads all metadata plus one body. Tokens?', '4500', 'Add.', ['2,000 metadata.', '+ 2,500 body.', eq('4,500 tokens')], check=4500)
K.calc('h', 'What fraction of the up front cost (50,000 plus 2,000 metadata) is that? Give a percent, one decimal.', '8.7', 'Divide.', ['4,500 / 52,000.', '= 0.0865.', eq('&asymp; 8.7%')], check=8.65, tol=0.06)
K.calc('h', 'A 9,000 token system prompt is split into 12 skills with 100 tokens of metadata each, plus 600 tokens of universal rules. Tokens per call before any skill is picked?', '1800', 'Add.', ['12 &times; 100 = 1,200.', '+ 600.', eq('1,800 tokens')], check=1800)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('valid', 'e', 'Check a skill name',
         '<p>Write <code>valid_name(name, folder)</code> that returns True only if the name is 1 to 64 characters, uses only lowercase letters, digits and hyphens, does not start or end with a hyphen, has no double hyphen, and equals folder.</p>',
         '''
import re

def valid_name(name, folder):
    # your code here
    pass
''', [('valid_name("pdf-forms", "pdf-forms")', True), ('valid_name("PDF-forms", "PDF-forms")', False), ('valid_name("pdf--forms", "pdf--forms")', False),
      ('valid_name("-pdf", "-pdf")', False), ('valid_name("notes", "release-notes")', False), ('valid_name("a" * 65, "a" * 65)', False)],
         '''
import re

def valid_name(name, folder):
    return (1 <= len(name) <= 64 and re.fullmatch(r"[a-z0-9-]+", name) is not None
            and not name.startswith("-") and not name.endswith("-")
            and "--" not in name and name == folder)
''', 'Combine the five rules with and.', '<p>The skills-ref validate tool checks these same rules.</p>')
K.assign('front', 'm', 'Read SKILL.md frontmatter',
         '<p>Write <code>read_front(text)</code>. text starts with a line "---", then lines "key: value", then a line "---", then the body. Return a dict of the keys and values (spaces trimmed) plus "body" with the text after the second "---" line, trimmed. Values may contain colons.</p>',
         '''
def read_front(text):
    # your code here
    pass
''', [('read_front("---\\nname: pdf-forms\\ndescription: Fill PDF forms. Use for: visas\\n---\\n# Steps\\n")', {'name': 'pdf-forms', 'description': 'Fill PDF forms. Use for: visas', 'body': '# Steps'}),
      ('read_front("---\\nname: x\\n---\\n")["body"]', '')],
         '''
def read_front(text):
    lines = text.split("\\n")
    end = lines.index("---", 1)
    meta = {}
    for line in lines[1:end]:
        key, value = line.split(":", 1)
        meta[key.strip()] = value.strip()
    meta["body"] = "\\n".join(lines[end + 1:]).strip()
    return meta
''', 'Find the second --- line with list.index, and split each line on the first colon only.', '<p>This is level 1 of progressive disclosure: agents read just this part at startup.</p>')

K.must('Agent Skill', 'A folder with SKILL.md and optional scripts/, references/, assets/. Launched Oct 2025, open standard Dec 2025, donated to AAIF Oct 2026.')
K.must('Frontmatter', 'name: 1 to 64 lowercase letters, digits, single hyphens, same as the folder. description: up to 1,024 characters, what and when.')
K.must('Progressive disclosure', 'Metadata at startup (about 100 tokens each), body on activation (under 5,000 tokens, under 500 lines), resources only when needed.')
K.must('Where it fits', 'MCP for access to tools and data, skills for know how, AGENTS.md for project conventions, a short system prompt for universal rules.')
K.must('Skill safety', 'Skills can run scripts. Trusted sources, read everything, pin versions, least privilege, sandbox.')

T = K.topic(
    slug='ag-skills', topic='ag-skills', step=(2, 'Security, the new spec and skills', 'ag-m2', 'Signing in to remote servers safely, the stateless 2026-07-28 revision, and Agent Skills.', 'Model Context Protocol'),
    title='Agent Skills and AGENTS.md', short='Agent Skills', badge='2.3', minutes=40,
    lead='Package know how as Agent Skills: the SKILL.md format and its naming rules, progressive disclosure that keeps context small, scripts and reference files, how skills fit with MCP, AGENTS.md and system prompts, and how to use skills safely.',
    desc='Agent Skills, SKILL.md, frontmatter, name, description, scripts, references, assets, progressive disclosure, activation, skills-ref validate, AGENTS.md, CLAUDE.md, system prompt, MCP and skills, skill security, Agentic AI Foundation, TypeScript',
    summary='Agent Skills, their format and loading, AGENTS.md, and safe use.',
    keywords=['Agent Skills', 'SKILL.md', 'progressive disclosure', 'AGENTS.md'],
    recap='<p>Put procedures into skills with sharp descriptions, let agents load them only when a task needs them, keep project conventions in AGENTS.md, and review every skill like code.</p>',
    added='2026-12-07')
