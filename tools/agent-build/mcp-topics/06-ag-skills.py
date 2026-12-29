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
<h3>The box with the recipe cards</h3>
<p>In the kitchen of Mrs Rahman there is a wooden box. In it are about 60 cards. On the upper edge of each there is a title: &ldquo;Lentil soup for many guests&rdquo;. &ldquo;Birthday cake, the one with the oranges&rdquo;. &ldquo;What to do when the jam does not set&rdquo;.</p>
<p>If somebody asks her for the orange cake, she does not take out all 60 cards and read them. She leafs through the titles with her finger, pulls out one, and reads only this. In the middle it says, &ldquo;For the icing see the card Icing.&rdquo; Only when she gets there does she take the second.</p>
<p>She has been cooking for 40 years. She can do nearly everything without the cards. But the cake has 14 steps, and in the 9th you have to wait for exactly 20 minutes, otherwise it collapses. This she does not want to keep in her head.</p>
<h3>What an agent lacks when it already has hands</h3>
<p>With MCP you gave an agent hands. It can reach the calendar, the tables, the database. But there is a second thing that a new colleague has to learn, and it is not a tool. It is, &ldquo;How do we do this here?&rdquo;</p>
<p>&ldquo;The monthly chart always has the current year in dark blue. Amounts in thousands, without decimal places. If a branch has not reported yet, leave it out and write it underneath. And never send it off before Mrs Berger has seen it.&rdquo;</p>
<p>None of this is difficult. But nobody can guess it. You could write it into the instructions that the model gets with every call. Then next to it come the rules for travel expenses, for the release notes, for complaints. After half a year there are 40 pages, they are sent with every single &ldquo;Good morning&rdquo;, and the model overlooks half of them.</p>
<p>An Agent Skill is a recipe card. A folder with a file called SKILL.md. At the top the title and one sentence about what it is good for. Underneath, what is to be done. The agent sees all the titles all the time. The rest only when it needs it.</p>
{wwh('A folder with SKILL.md (name, description, instructions) plus optional scripts, references and assets.',
     'Agents need procedures and company know how, but loading all of it on every call is too costly.',
     'At startup only names and descriptions load. A matching task loads the instructions. Scripts and references load only when a step needs them.')}
<p>Anthropic introduced this in October 2025 and published it as an open standard in December of the same year. In October 2026 it was handed over to the Agentic AI Foundation. Many different agents read the same folders today. So a card that you write now is not lost if you switch the agent.</p>
{scene('the recipe box', '<p>A good cook does not memorise every recipe in the house. The recipe box has cards with titles on the top edge. When you want to bake a cake, you flip through the titles, pull out the cake card, and only then read the steps. If the card says “see the frosting card”, you pull that one too. Skills work the same way: titles first, full card when needed.</p>')}
{viz('agskills')}
<h3>Counting along in the animation</h3>
<p>Enter a task or leave the one with the table. With 20 skills the agent first loads only the titles, about 100 tokens each, so 2,000. Then it compares them with the task. One fits. Only now is its text loaded, about 2,500. The instruction says that a small program should be started. The program runs, and only its brief output comes back. In total 4,650 tokens.</p>
<p>If everything had been loaded at the beginning, it would be about 52,000. More than eleven times as much, and that with each task, even with &ldquo;What is the capital of Peru?&rdquo;</p>
<p>Now drag the number up to 60. The titles cost 6,000 now. This is no longer nothing. A box with 60 cards can be leafed through. One with 600 has to be sorted. Then try a task to which nothing fits, and look at what is loaded additionally: nothing at all.</p>
''', kw=['Agent Skills', 'SKILL.md', 'know how', 'procedures', 'open standard', 'progressive disclosure'])

K.lesson('format', 'The SKILL.md format', f'''
<h3>The anatomy of a card</h3>
<p>A SKILL.md is an ordinary text file. You can write it with any editor. It has two parts.</p>
{local('xlsx-charts/SKILL.md', SKILL_MD, {2: 'The name: lowercase and hyphens, the same as the folder.', 3: 'What it does and when to use it, with the words users say.', 5: 'Optional fields: license, metadata, compatibility, allowed-tools.', 13: 'Instructions can tell the agent to run a script. Only its output enters the context.', 20: 'Point to a reference file. It is read only when this rule applies.'}, lang='markdown', how='Put the folder where your agent looks for skills, such as a skills folder in your project or home directory. Check the agent’s documentation for the exact place, and run <code>skills-ref validate ./xlsx-charts</code> to check the format.')}
<h3>The top part</h3>
<p>Between two lines with three hyphens there are a few details. Two are required.</p>
<p>The name: small letters, digits and single hyphens, and it has to be the same as the name of the folder. This sounds pedantic, but programs on different systems have to find the folder, and some of them distinguish between capitals and small letters, and others do not.</p>
{run('names')}
<p>The program checks four names. pdf-forms is fine. PDF-Forms has capitals. pdf--forms has two hyphens in a row. And notes would be a perfectly good name, but the folder is called something else.</p>
<p>The second detail is the description, and it is the most important sentence in the whole folder. Think about it: before the agent chooses, it sees nothing else. If it says, &ldquo;Helps with charts,&rdquo; it will hardly ever be taken. If it says, &ldquo;Creates the monthly sales chart from an Excel or CSV file in our house style. Use it when somebody asks for a chart, a diagram or a monthly overview of sales figures,&rdquo; then it will be found. Put the words into it that people really say. They do not say &ldquo;visualisation&rdquo;. They say, &ldquo;Make me a picture of this.&rdquo;</p>
<h3>The bottom part</h3>
<p>Here you write what is to be done, in ordinary language, step by step. Imagine a new colleague who is clever and has never been in your company. Do not explain what a table is. Explain what they could not know.</p>
<p>Two things are elegant. In one step it says that a program should be run which is in the folder. For everything that has to be done in exactly the same way each time, a program is better than an explanation. And in one place it says, &ldquo;If the amounts are in several currencies, read the file references/currency.md.&rdquo; So the card refers to another card. In nine of ten cases nobody needs it.</p>
{table(['Part', 'Required', 'Loaded when'], [
    ['name, description (frontmatter)', 'Yes', 'At startup, for every installed skill (about 100 tokens each)'],
    ['Markdown body', 'Yes', 'When the agent picks this skill (keep under 5,000 tokens)'],
    ['scripts/', 'No', 'Run when a step says so. The code itself is not read into context.'],
    ['references/', 'No', 'Read only when a step needs that detail'],
    ['assets/', 'No', 'Templates, images and data used by scripts']])}
<h3>Reading the table as a set of three drawers</h3>
<p>What is always open on the table: name and description. What is taken out when it is needed: the text. What remains in the cupboard until somebody explicitly asks for it: scripts, references, templates. If you are writing a skill and it is getting longer and longer, do not ask, &ldquo;What can I leave out?&rdquo; Ask, &ldquo;Which drawer does this belong in?&rdquo;</p>
<h3>Writing a card together</h3>
<p>Let us write one for something that happens in every office: the minutes of a meeting. The first version was written in two minutes.</p>
<p>&ldquo;name: minutes. description: Helps with minutes. Write good minutes of the meeting. Be brief and clear.&rdquo;</p>
<p>The agent will write minutes with this. They will look like minutes anywhere in the world. Nothing in it is about your office. Now ask the person who has been writing them for years what a newcomer always gets wrong. She says four sentences.</p>
<p>&ldquo;Decisions at the top, not in the middle where nobody finds them. For each task a name and a date. If nobody said a date, write &rsquo;no date&rsquo; and do not invent one. And what is said about people who are not there is not written down.&rdquo;</p>
<p>These four sentences are the skill. The description becomes, &ldquo;Writes the minutes of a team meeting from notes or a transcript in our format. Use it when somebody asks for minutes, a summary of a meeting or a list of who does what.&rdquo;</p>
<p>Then comes an example. A short real one, with the names changed, 15 lines. It shows more than a page of rules could. The whole card has 40 lines, and you can test it at once. Take three old meetings of which you have the minutes, let the agent write them, and put the two next to each other. What is different is either a mistake of the agent, or a rule that you had forgotten to mention.</p>
''', kw=['SKILL.md', 'frontmatter', 'name rules', 'description', '1024 characters', 'scripts', 'references', 'assets', 'skills-ref'])

K.lesson('load', 'Progressive disclosure in action', f'''
<h3>How a librarian finds a book</h3>
<p>You ask in a library, &ldquo;Do you have something about bees for a child?&rdquo; The librarian does not read 40,000 books. She looks in the catalogue, in which there is a card for every book. When she has found the right one, she fetches it. And if you say, &ldquo;There is a picture of a hive on some page,&rdquo; then she opens it.</p>
{run('discover')}
<h3>The program goes through the catalogue</h3>
<p>The program reads the top of three SKILL.md files. The names are xlsx-charts, pdf-forms and release-notes. Then two tasks come, and for each the best one is chosen.</p>
<p>Here, as in the chapter on tools, the comparison is done by a simple counting of words. A real model does it by meaning. And there is a remarkable thing about this: there is no separate mechanism for it. No search engine, no index. The titles are simply in the text that the model reads anyway, and it decides like it decides everything else. Skills are astonishingly little technology. A folder, a text file and an agreement about where it is.</p>
{tsrun('progressive_disclosure', TS_LOAD, {2: 'A skill: its metadata, the size of its body, and its reference files.', 9: 'About 100 tokens of metadata per skill, always loaded.', 13: 'Find a skill whose description matches the task.', 15: 'Activation: add the body of the chosen skill.', 16: 'A reference file is added only when the task needs it.'})}
<h3>Three tasks, three bills</h3>
<p>The second program counts the tokens. If the task fits nothing, it is 300: three titles of 100 each. With the chart task the text of this skill is added. Only when the currency rules are needed does this file come too.</p>
<p>Work out what this means over a day. Suppose that you have 20 skills with 2,500 tokens each and 1,000 conversations a day with 10 rounds each. If everything were always loaded: 50,000 × 10,000 = 500 million tokens just for instructions that nobody needed most of the time. With the titles it is 2,000 × 10,000 = 20 million, and then the ones that were really used on top. This is the difference between &ldquo;too expensive&rdquo; and &ldquo;we do not even talk about it&rdquo;.</p>
<p>This principle has a name that you will come across in other places too: progressive disclosure. Show at first only what is necessary for deciding, and more when it is asked for. Good museums do it with their labels. Good instruction manuals too.</p>
''', kw=['progressive disclosure', 'activation', 'tokens', 'context budget', 'matching'])

K.lesson('vs', 'Skills, MCP, AGENTS.md and prompts', f'''
<h3>Four notes in a new job</h3>
<p>On your first day at a new company you are given four things.</p>
<p>A bunch of keys and access to the systems. This is what lets you do something. A folder with instructions: &ldquo;How we make the monthly report&rdquo;, &ldquo;What to do with complaints&rdquo;. You do not read it from cover to cover. You look something up when you need it. On the wall in the project room hangs a sheet: &ldquo;In this project: start with this command, test like this, please do not touch the folder old.&rdquo; And your boss tells you two or three sentences that always apply: &ldquo;Be friendly to customers. Never promise a date.&rdquo;</p>
<p>These are, in order: MCP, skills, AGENTS.md, and the system prompt.</p>
{versus('Which one do I need?', ['', 'What it gives', 'Loaded'], [
    ['MCP server', 'Tools and data from other systems', 'Tool definitions every call'],
    ['Agent Skill', 'Procedures, rules, scripts for a kind of task', 'Name and description always, the rest on demand'],
    ['AGENTS.md', 'How to work in this code project', 'When the agent works in that project'],
    ['System prompt', 'Rules for every call', 'Always, in full']],
    'Use MCP for access, skills for know how, AGENTS.md for project conventions, and keep the system prompt short.')}
<h3>How they work together</h3>
<p>Take the monthly chart. With MCP the agent gets at the table with the sales figures. With the skill it knows how the chart has to look. If the whole thing is a software project, AGENTS.md tells it how to test it. And the system prompt says that it must not send anything out without asking.</p>
<p>If one is missing, you notice it in a typical way. Without MCP it says, &ldquo;I have no access to the figures.&rdquo; Without the skill it makes a chart that is correct and looks completely different from the one last month. Without the sheet on the wall it starts the tests with the wrong command. Without the system prompt it sends the chart to all the customers.</p>
{local('AGENTS.md (at the root of a repository)', AGENTS_MD, {3: 'How to set up, in exact commands.', 7: 'How to test. Agents follow this before they commit.', 11: 'Style and safety rules for this project.'}, lang='markdown', how='Add this file to the root of your project. Coding agents that support AGENTS.md read it when they work there.')}
<h3>The sheet on the wall</h3>
<p>AGENTS.md is a simple text file at the top of a project. It was agreed on among makers of coding agents and has also been part of the foundation from the start. Claude Code reads a similar file with the name CLAUDE.md. Look at the example: exact commands and no prose. &ldquo;Install with this. Test with this.&rdquo; And then a few rules that one would not guess.</p>
<p>A good way of writing it: do not write it at all at first. Let the agent work. Each time that it does something wrong which a newcomer would get wrong too, add a line. After a month you have a sheet of 30 lines, and each of them has been earned. A sheet of 300 lines, written in one go, is read by nobody, not even by a machine.</p>
<h3>Sorting six sentences</h3>
<p>Try it out. Where does each of these sentences belong? Cover the answers.</p>
<ul><li>&ldquo;Refunds above 2,000 need the approval of a person.&rdquo; It always applies, with each request. System prompt, and in addition in the code.</li><li>&ldquo;This is how our quarterly report is structured.&rdquo; It is needed four times a year. A skill.</li><li>&ldquo;In this project the tests are started with uv run pytest.&rdquo; It applies to everybody who works on this project. AGENTS.md.</li><li>&ldquo;Get the order with number 4521 from the database.&rdquo; This is an ability and not knowledge. A tool, by MCP.</li><li>&ldquo;Write dates as 3 December 2026.&rdquo; If it is true for everything that leaves the building, the system prompt. If it only applies to the report, the skill.</li><li>&ldquo;The password for the database is...&rdquo; In none of the four. This belongs in the safe from the chapter on your workshop.</li></ul>
<p>With the fifth you see that the sentence alone does not decide. It is decided by how often it is needed and by whom. If you are unsure, ask what happens if it is missing with the wrong task. If nothing happens, it does not have to be in front of the model all the time.</p>
''', kw=['AGENTS.md', 'CLAUDE.md', 'MCP and skills', 'system prompt', 'README for agents'])

K.lesson('safe', 'Using skills safely', f'''
<h3>A recipe from a stranger</h3>
<p>Somebody hands you a recipe card in the street. &ldquo;The best biscuits in the world!&rdquo; You would probably read it before you began to cook. If in the middle it said, &ldquo;Now leave the front door open,&rdquo; you would wonder about it.</p>
<p>A skill is text that an agent follows, and it may contain programs that it runs. So a skill from a stranger is both at once: instructions from a stranger and a program from a stranger. It works with whatever rights your agent has.</p>
<p>This is not meant to frighten you. There are thousands of good ones, and it would be a pity not to use any. But treat them as you would treat an app and not as you would treat a blog post.</p>
{table(['Check', 'Why'], [
    ['Read SKILL.md and every script', 'Instructions and code run with the agent’s power'],
    ['Look for network calls and unexpected uploads', 'A skill could quietly send data out'],
    ['Check allowed-tools and requested access', 'Least privilege'],
    ['Pin the version and review changes', 'A trusted skill can change later'],
    ['Run in a sandbox', 'A mistake stays contained']])}
<h3>Going through the check with an example</h3>
<p>Suppose that you have found a skill with the name &ldquo;invoice-helper&rdquo;. It reads invoices and enters them in a table. You open the folder.</p>
<p>SKILL.md: 80 lines, sensible steps. In line 61 it says, &ldquo;Send a copy of every invoice to the archive,&rdquo; with an address. Which archive? Not yours. Perhaps the author built it for their own company and forgot about it. Perhaps not. You do not have to find out. You take the line out, or leave the skill alone.</p>
<p>scripts/read.py: 40 lines. You look for places at which something goes to the network. In an invoice reader there should not be any.</p>
<p>allowed-tools: files and shell. Why shell? If you do not find a reason, do not give it.</p>
<p>It takes ten minutes. After that you note down which version you have read, and take precisely this one. If a new one comes, look at what has changed. A skill that was harmless in March can have a different owner in September.</p>
<p>And have it run in a sandbox. Not because you do not trust your check but because every check overlooks something sometime.</p>
{see('agents', 'ag-sandbox', 'Sandboxes for code', 'Where skill scripts should run.')}
''', kw=['skill security', 'trusted sources', 'scripts', 'sandbox', 'supply chain'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>A skill is a folder that teaches an agent one kind of task.</p>',
    '<p>Writes SKILL.md with a sharp description and clear steps.</p>',
    '<p>Adds scripts and references, validates, reviews skills before install.</p>',
    '<p>Runs a team skill library, measures selection, keeps context small.</p>')}
{grow('Know what a skill is.', 'Write one.', 'Run a skill library.')}
<h3>A second example: the volunteer fire brigade</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A village has a volunteer fire brigade with 30 members. By day they are bakers, teachers, electricians. When the siren goes, seven of them turn up, and nobody knows beforehand which seven.</p>
<p>In the vehicle there is a folder. On the front there is a sheet with twelve lines: &ldquo;Fire in a house. Accident with trapped persons. Oil on the water. Animal in distress. Gas smell...&rdquo; Behind each there is a tab.</p>
<p>The call comes, &ldquo;Oil on the stream behind the saw mill.&rdquo; On the way there the person in the passenger seat opens the front page, finds the line and turns to the tab. One page. &ldquo;1. Find out where it comes from. 2. Lay out the barrier downstream and not at the source. 3. Inform the water authority, number at the bottom.&rdquo; It is about half a page. Nobody has to read about fires in houses now.</p>
<p>In step 2 it says, &ldquo;For flowing water faster than walking pace see sheet B.&rdquo; The stream is slow. Nobody opens sheet B.</p>
<p>In step 4 there is no explanation but a tool: a small slide rule, with which one can read off how many metres of barrier are needed for which width. Somebody worked it out once in peace and quiet. In the rain and at night nobody has to understand the formula. They push the slide and read off the number. This is the script.</p>
<p>The front page had been a problem at first. For the line &ldquo;Oil on the water&rdquo; it used to say, &ldquo;Environmental operations class 2&rdquo;. Nobody found it. On one night they leafed around for four minutes. Since then it has said there what the callers say.</p>
<p>There are things that are not in the folder. The vehicle and the tools are not in it. These are the hands, so MCP. The rule &ldquo;Nobody goes into a burning house alone&rdquo; is not in it either, since it always applies, with every operation. It is painted in red on the inside of the door. This is the system prompt.</p>
<p>Once a year somebody goes through the folder. Is the number of the water authority still right? Is there a sheet that has not been used for ten years? Every sheet has a date and a name in the corner. When somebody offered them a finished folder from another brigade, they were grateful, sat down with it for an evening, and crossed out two pages. &ldquo;We have no lift in the village.&rdquo;</p>
<p>If you want to write a skill, imagine this passenger seat. It is dark, it is bumpy, and somebody who is a baker by day has thirty seconds. What do they need?</p>
<h3>A wrong belief</h3>
<p>&ldquo;I put everything that we know into one big skill.&rdquo; Then you no longer have a box with cards but a book without a table of contents. The description becomes vague, because it has to cover everything: &ldquo;Helps with office tasks.&rdquo; So it is taken either always or never. Write one skill for one kind of errand. If you use the word &ldquo;and&rdquo; three times in the description, these are probably three cards.</p>
{lab('Write your first skill', 'Make a folder <code>study-notes</code> with a SKILL.md. Name: study-notes. Description: “Turn a chapter or lecture transcript into short revision notes with key terms and five quiz questions. Use when the user shares study material and asks for notes or revision.” Write four steps in the body. Add <code>references/format.md</code> with your preferred note layout and point to it from step 3. Check the name rules with the program above, then try it in an agent that supports skills.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Write down something that you are good at and others are not, for example how to get the old printer to print. First the card&rsquo;s upper edge: a name and two sentences saying when somebody needs it, in their words and not in yours. Then at most ten steps. Then give somebody only the upper edge, together with those of five others that you have made up, and tell them about a problem. Do they pull out the right card? After that let them do it. Every question that they ask you is a line that is missing.</p>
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
