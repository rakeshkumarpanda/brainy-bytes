# Role and the field 1.6: writing for customers and your own team. Checked against the FDE job posts that name
# communication or writing (Anthropic, Scale, Databricks, Sierra, Harvey and OpenAI, market.md section 3), Harvey's
# post ("Clear, concise communication"), the Cekura FDE post on Y Combinator ("clear product feedback, RFCs, and
# roadmap input", December 2026) and Michael Nygard, "Documenting Architecture Decisions" (Cognitect blog, 2011).
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, cfg, lab, story, field, tmpl, script

chapter('fd-writing')
K = Kit()

K.code('status', r'''
# Turn a task list into a weekly status note in Markdown, with a red, amber or green rule anyone can check
import json

TASKS = json.loads("""[
  {"task": "Claims feed connected", "state": "done"},
  {"task": "Triage evals at 90 percent", "state": "on track", "due": "9 May"},
  {"task": "Security review fixes", "state": "late", "due": "2 May", "note": "two findings left"},
  {"task": "Motor claims access", "state": "blocked", "due": "6 May", "ask": "Approve firewall change FW-112 by Friday"}
]""")

def rag(tasks):
    blocked = sum(t["state"] == "blocked" for t in tasks)
    late = sum(t["state"] == "late" for t in tasks)
    if blocked or late >= 2:
        return "RED"
    return "AMBER" if late else "GREEN"

colour = rag(TASKS)
lines = [f"# Claims triage, week 6: {colour}", ""]
lines.append("Headline: home and travel claims on track for 12 May, motor claims blocked on a firewall change.")
lines.append("")
lines.append("Done: " + ", ".join(t["task"] for t in TASKS if t["state"] == "done"))
lines.append("Next: " + ", ".join(f"{t['task']} ({t['due']})" for t in TASKS if t["state"] in ("on track", "late")))
lines.append("Asks: " + "; ".join(t["ask"] for t in TASKS if "ask" in t))
print("\n".join(lines))
''')

K.code('readable', r'''
# A small readability check: long sentences and likely passive voice, the two things busy readers trip on
import re

TEXT = """The firewall change was requested on Monday. It is expected that approval will be given by the
security team at some point next week, after which the motor claims feed can be connected and the tests that
were planned can be run. We need your approval by Friday."""

sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", TEXT.replace("\n", " ")) if s.strip()]
PASSIVE = re.compile(r"\b(is|are|was|were|be|been|being)\s+\w+ed\b")
for s in sentences:
    words = len(s.split())
    flags = []
    if words > 20:
        flags.append(f"long ({words} words)")
    if PASSIVE.search(s):
        flags.append("passive: " + PASSIVE.search(s).group(0))
    print(f"{words:2d} words  {', '.join(flags) or 'ok'}")
avg = sum(len(s.split()) for s in sentences) / len(sentences)
print(f"Average sentence length: {avg:.1f} words. Aim for under 20.")
''')

K.code('overlap', r'''
# Overlap hours across time zones: which UTC hours are inside the 9 to 17 working day everywhere
OFFSETS = {"London": 0, "Dubai": 4, "New York": -5}    # winter offsets from UTC, no daylight saving here

def working(city, utc_hour):
    local = (utc_hour + OFFSETS[city]) % 24
    return 9 <= local < 17

def overlap(cities):
    return [h for h in range(24) if all(working(c, h) for c in cities)]

for group in (["London", "Dubai"], ["London", "New York"], ["Dubai", "New York"], ["London", "Dubai", "New York"]):
    hours = overlap(group)
    span = f"{hours[0]:02d}:00 to {hours[-1] + 1:02d}:00 UTC" if hours else "none, so work async"
    print(f"{' + '.join(group):27s} {len(hours)} shared hours: {span}")
''', long=True)

STATUS_TS = '''// Weekly status: pick the colour from a rule, then build the note top down
type Task = { task: string; state: "done" | "on track" | "late" | "blocked"; ask?: string };

const tasks: Task[] = [
  { task: "Claims feed connected", state: "done" },
  { task: "Triage evals at 90 percent", state: "on track" },
  { task: "Security review fixes", state: "late" },
  { task: "Motor claims access", state: "blocked", ask: "Approve firewall change FW-112 by Friday" },
];

function rag(ts: Task[]): string {
  const blocked = ts.filter((t) => t.state === "blocked").length;
  const late = ts.filter((t) => t.state === "late").length;
  if (blocked > 0 || late >= 2) return "RED";
  return late > 0 ? "AMBER" : "GREEN";
}

console.log(`Claims triage, week 6: ${rag(tasks)}`);
console.log("Done:", tasks.filter((t) => t.state === "done").map((t) => t.task).join(", "));
console.log("Asks:", tasks.filter((t) => t.ask).map((t) => t.ask).join(", "));'''

TASKS_JSON = '''{
  "project": "Claims triage at a made up insurer",
  "week": 6,
  "tasks": [
    {"task": "Claims feed connected", "state": "done"},
    {"task": "Triage evals at 90 percent", "state": "on track", "due": "9 May"},
    {"task": "Security review fixes", "state": "late", "due": "2 May"},
    {"task": "Motor claims access", "state": "blocked", "due": "6 May",
     "ask": "Approve firewall change FW-112 by Friday"}
  ]
}'''

MERMAID = '''flowchart LR
  user[Claims handler] -->|opens claim| app[Triage app]
  app -->|reads, read only| db[(Claims database)]
  app -->|prompt without names| gw[Model gateway]
  gw --> model[Approved model]
  app -->|writes tag| queue[Work queue]
  subgraph customer [Customer network]
    app
    db
    queue
  end'''

ADR = '''# ADR 0007: Use the customer's existing work queue for triage results

Status: accepted, 14 April 2026
Deciders: claims platform lead (customer), FDE

## Context
Triage results must reach 120 handlers. The customer already runs a work queue that every
handler uses, and its team supports it. A new queue would need a security review and a new on call rota.

## Options
1. Write results into the existing work queue
2. A new queue owned by our app
3. Email each handler

## Decision
Option 1. Handlers stay in the tool they know, and support stays with the team that owns it.

## Consequences
Good: no new system to review or support. Bad: we depend on the queue's API limits (50 writes a second).
Revisit if volume passes 30 writes a second.'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('bluf', 'Bottom line up front', f'''
{talk('When a plane is delayed, a good pilot does not start with the history of the weather. The pilot says what is happening, what it means for you, and what to do, in that order: we will be 40 minutes late, you will still make most connections, stay seated and we will update you at 3pm. That is bottom line up front, BLUF for short. Busy people read the first two lines of your message and decide whether to read more. If the ask is hidden in paragraph four, it does not get done. So an FDE writes the ask, the decision or the main news first, and the story after.')}
{scene('the cabin announcement', '<p>Compare two messages. One: Good afternoon, as some of you know the weather in Chicago has been changing all day and air traffic control has been very busy, and after a long discussion we have been given a new slot. Two: We will land 40 minutes late. Most connections are still fine. Ground staff will meet anyone with a connection under 30 minutes. Both are true. Only the second one helps.</p>')}
{wwh('BLUF puts the one thing the reader must know or do at the very top. The pyramid principle then gives the main point first, then the two or three reasons, then the detail under each.',
     'Executives and busy engineers skim. Six or more of the twelve FDE posts studied for this course name communication or writing, and Harvey\u2019s asks for clear, concise communication.',
     'Write the message, then find the ask, the decision and the risk in it. Move them to the top, cut what does not support them, and keep the story as short context at the end.')}
{viz('fdwritebluf')}
{versus('Story order and BLUF order', ['', 'Story order', 'BLUF order'], [
    ['First line', 'What we did this week', 'What we need from you, and by when'],
    ['Reader effort', 'Must read it all to find the point', 'Can stop after two lines'],
    ['Risk', 'Buried in the middle', 'Stated near the top with options'],
    ['Length', 'Grows with every detail', 'Short, with detail in a link']],
    'Lead with what the reader decides or does. The story is context, not the opening.')}
''', kw=['BLUF', 'bottom line up front', 'pyramid principle', 'concise', 'executive summary'])

K.lesson('status', 'The weekly status note', f'''
{talk('A weekly status note is like a school report for the project. Every Friday the sponsor gets one short note with the same shape: a headline, a colour, what got done, what is next, and what you need from them. The colour is red, amber or green, RAG for short. The colour must follow a rule everybody knows, otherwise people paint everything green until the day it turns red. A good rule: red if anything is blocked or two things are late, amber if one thing is late, green otherwise.')}
{viz('fdwritestatus')}
{table(['Section', 'What goes in it', 'Example'], [
    ['Headline', 'One sentence on the outcome', 'Home and travel claims on track for 12 May, motor blocked'],
    ['Colour', 'Red, amber or green by the agreed rule', 'Red: one item blocked'],
    ['Done', 'What finished this week, in outcome words', 'Claims feed connected'],
    ['Next', 'What happens next week, with dates', 'Triage evals at 90 percent by 9 May'],
    ['Asks', 'Decisions or actions you need, with a name and a date', 'Approve firewall change FW-112 by Friday']])}
{cfg('tasks.json', TASKS_JSON, {2: 'The project name in plain words, so a forwarded note still makes sense.', 7: 'Late items carry the date they were due.', 9: 'Blocked items carry the ask that unblocks them.'}, 'json')}
{run('status')}
{ts('status.ts', STATUS_TS, {2: 'Four states only, so the colour rule stays simple.', 11: 'The rule is code, so nobody can paint a red week green.', 14: 'One blocked item or two late items make the week red.', 20: 'Asks are collected from the blocked items.'})}
{note('Never change the colour rule mid project to look better. If the rule is wrong, agree a new one with the sponsor and say so in the note.', 'warn')}
''', kw=['weekly status', 'RAG', 'red amber green', 'headline', 'asks', 'status report'])

K.lesson('followup', 'The recap email after every meeting', f'''
{talk('People leave the same meeting with different memories of it. One thinks the date moved, another thinks it did not. The cheapest fix in the whole job is a short recap email sent within a few hours of every meeting that mattered: what was decided, who will do what by when, and what is still open. It takes ten minutes. It becomes the record everyone points to, and it catches a misunderstanding while it is still small. It is the most common piece of writing an FDE produces.')}
{tmpl('Meeting recap email', """Subject: Recap, claims triage review, 14 April

Decisions
  1. Home and travel claims go live on 12 May.
  2. Motor claims follow on 3 June, after the change board.
Actions (owner, date)
  - Approve firewall change FW-112 (Dr Lee, Friday 18 April)
  - Send the eval report on 300 cases (FDE, Wednesday 16 April)
  - Book 3 handlers for user testing (Sam, Monday 21 April)
Open questions
  - Who owns support after go live: platform team or claims operations? (sponsor to decide 21 April)
If I have anything wrong, reply by Wednesday and I will correct it.""")}
{table(['Meeting notes part', 'Rule'], [
    ['Decisions', 'Numbered, each a full sentence, written as decided, not as discussed'],
    ['Actions', 'One owner each, a named person, and a date'],
    ['Open questions', 'Who will answer, and by when'],
    ['Send time', 'Same day. A recap a week later is a new opinion'],
    ['Correction line', 'Invite corrections by a date, so silence means agreement']])}
{field('recap emails', [
    ['The customer remembers a different date', 'Point to the recap, and if it was wrong, correct it in writing'],
    ['An action has two owners', 'Pick one and name the other as helper'],
    ['The meeting decided nothing', 'Send the recap anyway, with the open question and who will decide'],
    ['People outside the meeting need to know', 'Forward the recap, it is written to stand on its own']])}
{see('manual-testing', 'test-plan', 'Test plans', 'The same habit of written owners and dates, applied to testing.')}
''', kw=['recap email', 'meeting notes', 'decisions', 'actions', 'owners', 'open questions'])

K.lesson('memo', 'Decision memos and design docs', f'''
{talk('Some choices are too big for an email. Should we use the customer\u2019s queue or build our own? Which model should we use? A one page decision memo lays out the question, the options, your recommendation and what you need decided, so a leader can choose in five minutes. A design doc is longer and is for engineers. It explains how the system will work before you build it, so others can find problems while they are cheap to fix. Both start with the conclusion, and both say what you chose not to do.')}
{tmpl('One page decision memo', """Decision needed: which queue receives triage results          By: 21 April
Recommendation: use the customer's existing work queue (option A)

Options
  A. Existing work queue    no new review, supported today, API limit 50 writes a second
  B. New queue in our app   full control, needs a security review and an on call rota
  C. Email to handlers      fast to build, no tracking, handlers dislike it
Why A: handlers stay in their tool, support stays with the team that owns it
Risk: volume above 30 writes a second, we will watch it and revisit
Ask: sponsor approval by 21 April""")}
{table(['Design doc section', 'What it answers'], [
    ['Summary', 'What we will build and why, in three sentences'],
    ['Goals and non-goals', 'What it must do, and what it will not do'],
    ['Context', 'The customer systems, data and rules it lives among'],
    ['Design', 'Components, data flow, a diagram, the key interfaces'],
    ['Security and privacy', 'Data touched, access, retention, the review it needs'],
    ['Alternatives', 'Options considered and why they lost'],
    ['Rollout and rollback', 'How it ships safely and how it is undone'],
    ['Open questions', 'What is not decided yet, with owners']])}
{versus('Writing for an executive and for an engineer', ['', 'Executive', 'Engineer'], [
    ['Opens with', 'The decision or the outcome', 'The problem and the constraints'],
    ['Detail', 'One page, numbers in their terms', 'As deep as the design needs'],
    ['Diagrams', 'One simple picture of the flow', 'Components, interfaces and data'],
    ['Ends with', 'The ask and the date', 'Open questions and owners']],
    'Same facts, different order and depth. Decide who the reader is before the first line.')}
''', kw=['decision memo', 'design doc', 'non-goals', 'alternatives', 'executive', 'engineer'])

K.lesson('adr', 'ADRs and RFCs: decisions that outlive you', f'''
{talk('Six months after you leave, someone at the customer will ask why the system writes to that old queue instead of a new one. If the answer lives only in your head, they will guess, maybe undo a good decision, and repeat an old mistake. An architecture decision record, ADR for short, is a short numbered file in the code repository that records one decision: the context, the options, what was chosen and the consequences. The list of ADRs becomes the memory of the project. An RFC, a request for comments, does the same job for your own product team: it proposes a change to the product, based on what you saw in the field.')}
{story('A short record per decision', '2011', '<p>Michael Nygard proposed architecture decision records in a 2011 blog post: short text files, numbered in order, kept with the code, each with a title, a context, the decision, its status and its consequences. The format spread widely because it is cheap to write and easy to find later.</p>', 'https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions')}
{cfg('docs/adr/0007-use-existing-work-queue.md', ADR, {1: 'Numbered and never renumbered. A changed decision gets a new ADR that supersedes this one.', 3: 'Status: proposed, accepted, superseded or deprecated.', 6: 'Context: the facts that forced a decision.', 10: 'Options, so readers see what was rejected.', 18: 'Consequences, good and bad, and when to revisit.'}, 'text')}
{table(['', 'ADR', 'RFC to product'], [
    ['Reader', 'The customer team and the next FDE', 'Your own product and research teams'],
    ['Records', 'One decision in this deployment', 'A proposed change to the product'],
    ['Lives in', 'The customer repo, docs/adr', 'Your company\u2019s RFC process'],
    ['Built from', 'The options you weighed onsite', 'Evidence across customers: requests, workarounds, failures'],
    ['Good one', 'Short, numbered, with consequences', 'The problem in customers\u2019 words, the evidence, a proposal, what it would replace']])}
{note('Some posts ask for this directly. Cekura\u2019s FDE post asks engineers to turn customer learnings into clear product feedback, RFCs and roadmap input.', 'tip')}
{see('fde', 'fd-feedback', 'The field to product feedback loop', 'How field notes and RFCs reach the product roadmap, and how to make them land.')}
''', kw=['ADR', 'architecture decision record', 'decision log', 'RFC', 'request for comments', 'product feedback'])

K.lesson('diagrams', 'Diagrams and the account README', f'''
{talk('A picture of how the parts connect saves pages of words, if it follows a few rules. Boxes are things, arrows are data moving, labels say what moves, and a border shows whose network each part lives in. Draw diagrams as code, using a tool such as Mermaid, so they live in the repository next to the system and get updated in the same pull request. Next to them, keep an account README, one page that a new FDE can read on their first morning: the systems, the people, the decisions, the open assumptions and where everything is.')}
{cfg('architecture.mmd (Mermaid)', MERMAID, {1: 'LR draws left to right, the way people read a data flow.', 3: 'Label every arrow with what moves and any limit on it.', 4: 'Say what does not move, such as names removed before the prompt.', 7: 'A subgraph draws the customer network boundary, which security reviewers always ask about.'}, 'text')}
{table(['Diagram rule', 'Why'], [
    ['One diagram, one question', 'A data flow and a deployment view are different pictures'],
    ['Label every arrow', 'An arrow with no label hides the data that security will ask about'],
    ['Show the boundaries', 'Whose network, whose cloud, whose account'],
    ['Same shapes every time', 'Cylinders for data stores, boxes for services, people as people'],
    ['Keep it as code in the repo', 'Reviewed and updated with the system, never a stale slide']])}
{tmpl('Account README (keep from day one)', """# Made up insurer: claims triage
Sponsor: claims director        Champion: Sam (claims ops)        Account owner: (our side)
Systems: claims database (read only), work queue, model gateway. Diagram: docs/architecture.mmd
Access: who approved what, and when it expires: docs/access.md
Decisions: docs/adr/ (0001 to 0007)
Open assumptions: docs/assumptions.md (3 open, oldest 9 days)
Runbook: docs/runbook.md        Evals: evals/README.md
Weekly status notes: docs/status/
Next FDE starts here: read this page, the last three status notes and ADR 0001 to 0007""")}
{note('When FDEs rotate between accounts, context that lives only in one person\u2019s head is lost. A README kept from day one makes the handover a reading task, not a rescue.', 'tip')}
{see('fde', 'fd-handover', 'Handover, training and adoption', 'The Hand over and grow part covers the full handover between FDEs and to the customer team.')}
''', kw=['architecture diagram', 'Mermaid', 'diagrams as code', 'account README', 'knowledge loss', 'handover'])

K.lesson('async', 'Async first, time zones and plain language', f'''
{talk('Your customer may be in Dubai, your product team in San Francisco and you in London. There may be only one or two hours a day when everyone is awake and at work. So the work must move forward in writing while people sleep. That is called async first: decisions, questions and updates go in writing, and meetings are kept for the things that truly need a conversation. Many readers will also be reading in their second or third language, so short sentences, plain words and dates written out in full help everyone.')}
{run('overlap')}
{table(['Async habit', 'What it looks like'], [
    ['Protect the overlap', 'Use the shared hours for decisions and unblocking, never for status reading'],
    ['Write the handoff', 'End your day with a note: done, next, blocked, questions for the other time zone'],
    ['One place for decisions', 'The decision log, not a chat thread that scrolls away'],
    ['Record the demo', 'A short video with a written summary for the people who could not attend'],
    ['Give time to answer', 'Ask a question with the date you need it, a full working day ahead in their time zone']])}
{run('readable')}
{table(['Writing for second language readers', 'Instead of', 'Write'], [
    ['Short sentences', 'A 40 word sentence with three ideas', 'Three sentences, one idea each'],
    ['Active voice', 'It is expected that approval will be given', 'The security team will approve it'],
    ['No idioms', 'We are in the home stretch', 'We are nearly finished'],
    ['Unambiguous dates', '05/06', '5 June 2026'],
    ['Same word for the same thing', 'Claim, case and ticket for one object', 'Claim, every time']])}
{see('cyber-security', 'cy-incident', 'Incident response', 'How incident teams write short, timed updates that work across time zones.')}
''', kw=['async first', 'time zones', 'overlap hours', 'plain language', 'second language readers', 'readability', 'passive voice'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>BLUF</b>: the ask, decision or main news first, then reasons, then detail.',
    '<b>Weekly status</b>: headline, a colour by a fixed rule, done, next and asks with names and dates.',
    '<b>Recap email</b>: same day after every meeting that mattered, with decisions, owners, dates and open questions.',
    '<b>Memos and design docs</b>: a one page decision memo for leaders, a design doc with non-goals and alternatives for engineers.',
    '<b>ADRs and RFCs</b>: a numbered record of each decision in the repo, and evidence based proposals to product.',
    '<b>Diagrams and README</b>: diagrams as code with labelled arrows and boundaries, and an account README from day one.',
    '<b>Async and language</b>: protect overlap hours, hand off in writing, short sentences and full dates.'],
    'Next part: Discovery and scoping, starting with customer discovery and shadowing.')}
{ladder(
    '<p>Put the most important line first, and keep every message short.</p>',
    '<p>Send a status note with a colour rule, and a recap email after every meeting.</p>',
    '<p>Write decision memos, design docs and ADRs that others can act on without you.</p>',
    '<p>Run an account across time zones in writing, and shape the product roadmap with evidence based RFCs.</p>')}
{grow('Rewrite one of your own messages in BLUF order.', 'Send a recap email after your next meeting and keep a decision log for a month.', 'Write an ADR and an RFC from one real decision.')}
{lab('Write your own week', 'List four things you are working on and mark each done, on track, late or blocked. Set them in the status animation, then run the status program with your own tasks. Paste one long message you sent this month into the readability checker and rewrite every flagged sentence.')}
{files('Two tasks: pick the status colour, and build a recap of decisions and actions.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does BLUF stand for?', ['Bold lines under formatting', 'Bottom line up front', 'Big list of user feedback', 'Build, launch, update, fix'], 1, 'The point first.', 'Put the ask or main news at the very top.')
K.quiz('e', 'What does RAG mean in a status note?', ['Retrieval augmented generation', 'Red, amber, green', 'Release and go', 'Risk and gaps'], 1, 'A colour.', 'In a status note it is the colour by an agreed rule.')
K.quiz('e', 'When should a recap email be sent?', ['A week later', 'The same day as the meeting', 'Only if asked', 'Never'], 1, 'While memories are fresh.', 'A recap a week later is a new opinion.')
K.quiz('m', 'By the rule in this chapter, one task is blocked and nothing is late. What colour is the week?', ['Green', 'Amber', 'Red', 'Blue'], 2, 'Blocked means red.', 'Red if anything is blocked or two things are late.')
K.quiz('m', 'What must every action in meeting notes have?', ['A long description', 'One named owner and a date', 'A colour', 'A diagram'], 1, 'Who and when.', 'An action with no owner is a wish.')
K.quiz('m', 'What is an ADR?', ['A type of firewall', 'A short numbered record of one architecture decision with context, options and consequences', 'A testing tool', 'A budget form'], 1, 'Decisions that outlive you.', 'Kept in the repo so the next person knows why.')
K.quiz('m', 'Why draw diagrams as code, for example in Mermaid?', ['They look nicer', 'They live in the repo and are updated with the system in the same pull request', 'They are required by law', 'They hide details'], 1, 'Reviewed with the code.', 'Slides go stale, files in the repo get reviewed.')
K.quiz('h', 'Which sentence is best for second language readers?', ['It is expected that approval will be given in due course', 'The security team will approve the change by 5 June 2026', 'We are in the home stretch on approvals', 'Approval ETA 05/06'], 1, 'Active, plain, full date.', 'Short, active, no idioms, unambiguous date.')
K.quiz('h', 'Your team spans London, Dubai and New York. How should you use the overlap hours?', ['For reading status aloud', 'For decisions and unblocking, with status written async', 'For nothing', 'For long demos'], 1, 'Protect the overlap.', 'Status travels in writing, decisions use the shared time.')
K.quiz('h', 'What should a good RFC to product contain?', ['Only the customer\u2019s feature request', 'The problem in customers\u2019 words, evidence across customers, a proposal and what it replaces', 'A promised release date', 'Your salary'], 1, 'Evidence, not one ask.', 'Cekura\u2019s post asks FDEs for clear product feedback and RFCs.')
K.quiz('x', 'Interview: you are leaving an account in two weeks. What do you write?', ['Nothing, the code explains itself', 'An account README with systems, people, decisions, access and open assumptions, plus the ADRs, the runbook and the last status notes', 'A goodbye email', 'A slide deck of the demo'], 1, 'Make handover a reading task.', 'Context that lives only in one head is lost when FDEs rotate.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'An update has 180 words. The BLUF version keeps the ask, decision and risk in 45 words. What percent shorter is it?', '75', 'Words saved over the original.', ['Saved: 180 &minus; 45 = 135 words.', '135 / 180 = 0.75.', eq('75 percent shorter')], check=75)
K.calc('e', 'A week with 1 late task and nothing blocked is amber. How many more late tasks turn it red?', '1', 'Red needs 2 late.', ['Amber: exactly 1 late.', 'Red: 2 or more late.', eq('2 &minus; 1 = 1 more late task')], check=1)
K.calc('m', 'London is UTC+0 and Dubai is UTC+4 in winter. Both work 9 to 17 local time. How many hours overlap?', '4', 'Convert Dubai to UTC.', ['Dubai 9 to 17 local is 5 to 13 UTC.', 'London 9 to 17 is 9 to 17 UTC.', eq('Overlap 9 to 13 UTC = 4 hours')], check=4)
K.calc('m', 'Three sentences have 12, 30 and 18 words. What is the average sentence length?', '20', 'Total over count.', ['Total: 12 + 30 + 18 = 60 words.', 'Count: 3 sentences.', eq('60 / 3 = 20 words')], check=20)
K.calc('h', 'A recap email takes 10 minutes. A misunderstanding it prevents costs 3 people 2 hours each. How many minutes does one prevented misunderstanding save, after the email time?', '350', 'Hours to minutes, then subtract.', ['Cost: 3 &times; 2 = 6 hours = 360 minutes.', 'Email: 10 minutes.', eq('360 &minus; 10 = 350 minutes')], check=350)
K.calc('h', 'An account has 7 ADRs. A new decision replaces ADR 0004. What number does the new ADR get?', '8', 'Never renumber.', ['ADRs are numbered in order and never reused.', 'The next free number after 7 is 8.', eq('ADR 0008, which supersedes 0004')], check=8)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('colour', 'e', 'Pick the status colour',
         '<p>Write <code>rag(states)</code>. <code>states</code> is a list of strings, each <code>"done"</code>, <code>"on track"</code>, <code>"late"</code> or <code>"blocked"</code>. Return <code>"RED"</code> if any state is blocked or two or more are late, <code>"AMBER"</code> if exactly one is late, otherwise <code>"GREEN"</code>.</p>',
         '''
def rag(states):
    # your code here
    pass
''', [('rag(["done", "on track"])', 'GREEN'), ('rag(["done", "late"])', 'AMBER'), ('rag(["late", "late", "done"])', 'RED'), ('rag(["on track", "blocked"])', 'RED'), ('rag([])', 'GREEN')],
         '''
def rag(states):
    if "blocked" in states or states.count("late") >= 2:
        return "RED"
    return "AMBER" if "late" in states else "GREEN"
''', 'Check for red first, then amber.', '<p>A colour that comes from a rule cannot be painted green by hope.</p>')
K.assign('recapmail', 'm', 'Build the recap',
         '<p>Write <code>recap_lines(items)</code>. Each item is <code>(kind, text, owner, date)</code> where kind is <code>"decision"</code>, <code>"action"</code> or <code>"question"</code>. Return one string with three sections in this order, each a heading line then one line per item in input order: <code>Decisions</code> with lines <code>"N. text"</code> numbered from 1, <code>Actions</code> with lines <code>"- text (owner, date)"</code>, and <code>Open questions</code> with lines <code>"- text (owner)"</code>. Join every line with a newline and leave out a section that has no items.</p>',
         '''
def recap_lines(items):
    # your code here
    pass
''', [('recap_lines([("decision", "Go live 12 May", "", ""), ("action", "Approve FW-112", "Dr Lee", "Friday")])', 'Decisions\n1. Go live 12 May\nActions\n- Approve FW-112 (Dr Lee, Friday)'),
      ('recap_lines([("question", "Who owns support", "sponsor", "")])', 'Open questions\n- Who owns support (sponsor)'),
      ('recap_lines([("decision", "A", "", ""), ("decision", "B", "", ""), ("question", "C", "Sam", "")])', 'Decisions\n1. A\n2. B\nOpen questions\n- C (Sam)'),
      ('recap_lines([])', '')],
         '''
def recap_lines(items):
    out = []
    dec = [t for k, t, o, d in items if k == "decision"]
    act = [(t, o, d) for k, t, o, d in items if k == "action"]
    que = [(t, o) for k, t, o, d in items if k == "question"]
    if dec:
        out.append("Decisions")
        out += [f"{i}. {t}" for i, t in enumerate(dec, 1)]
    if act:
        out.append("Actions")
        out += [f"- {t} ({o}, {d})" for t, o, d in act]
    if que:
        out.append("Open questions")
        out += [f"- {t} ({o})" for t, o in que]
    return "\\n".join(out)
''', 'Split the items by kind first, then add each section only if it has items.', '<p>A recap built the same way every time is quick to write and easy to scan.</p>')

K.must('BLUF', 'Put the ask, decision or main news in the first two lines. Reasons and detail come after.')
K.must('Status by a rule', 'Headline, colour, done, next and asks. Red if anything is blocked or two things are late.')
K.must('Recap the same day', 'Decisions, actions with one owner and a date, and open questions, sent after every meeting that mattered.')
K.must('ADRs and RFCs', 'Record each decision as a numbered ADR in the repo, and send product evidence based RFCs.')
K.must('Async and plain', 'Diagrams as code, an account README from day one, protected overlap hours, short sentences and full dates.')

T = K.topic(
    slug='fd-writing', topic='fd-writing', step=(2, 'People and words', 'fd-r2', 'The people around a deployment and the writing that keeps them together.', 'Beginner'),
    title='Writing for customers and your own team', short='Writing', badge='1.6', minutes=55,
    lead='The writing that holds a deployment together: bottom line up front, a weekly status with a colour rule, the recap email after every meeting, decision memos and design docs, ADRs and RFCs, diagrams as code with an account README, and async work across time zones and languages.',
    desc='BLUF, pyramid principle, weekly status, RAG, recap email, meeting notes, decision memo, design doc, ADR, architecture decision record, RFC, Mermaid, diagrams as code, account README, async, time zones, plain language',
    summary='BLUF, status notes, recap emails, memos, design docs, ADRs, RFCs, diagrams and async writing across time zones.',
    keywords=['BLUF', 'status report', 'recap email', 'ADR', 'async'],
    recap='<p>Lead with the point, write decisions down where the next person will find them, and let the work move in writing while people sleep.</p>',
    added='2026-12-19')
