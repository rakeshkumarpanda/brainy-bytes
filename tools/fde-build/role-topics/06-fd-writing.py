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
<h3>The note on the kitchen table</h3>
<p>A mother leaves a note on the kitchen table. &ldquo;Hello darling, today was such a long day, first the car wouldn&rsquo;t start, then I met Aunt Ruth, who says hello, and then I thought about what we could eat…&rdquo; At the bottom, after twenty lines: &ldquo;The dog hasn&rsquo;t been out yet.&rdquo; The child came home, read three lines, and went to play. The dog solved the matter by itself.</p>
<p>If it had said &ldquo;Please take the dog out straight away&rdquo; at the top, there would have been no puddle, and Aunt Ruth could still have said hello underneath.</p>
{scene('the cabin announcement', '<p>Compare two messages. One: Good afternoon, as some of you know the weather in Chicago has been changing all day and air traffic control has been very busy, and after a long discussion we have been given a new slot. Two: We will land 40 minutes late. Most connections are still fine. Ground staff will meet anyone with a connection under 30 minutes. Both are true. Only the second one helps.</p>')}
<h3>The most important thing first</h3>
<p>This is called &ldquo;bottom line up front&rdquo;. The bottom line is the result under the stroke, which in a calculation comes last. In a message it moves to the top.</p>
<p>At school we learned it the other way round: introduction, main part, conclusion. That is right for a story. The reader of a story wants to know how it came to that. The reader of your message is standing in a lift, sees two lines on their phone, and decides whether to read on.</p>
{wwh('BLUF puts the one thing the reader must know or do at the very top. The pyramid principle then gives the main point first, then the two or three reasons, then the detail under each.',
     'Executives and busy engineers skim. Six or more of the twelve FDE posts studied for this course name communication or writing, and Harvey\u2019s asks for clear, concise communication.',
     'Write the message, then find the ask, the decision and the risk in it. Move them to the top, cut what does not support them, and keep the story as short context at the end.')}
{viz('fdwritebluf')}
<h3>An email is turned over</h3>
<p>The animation takes an update with seven sentences and 81 words. The request, &ldquo;Could you approve the firewall change by Friday?&rdquo;, is in sentence 6. The decision is in sentence 5, the risk in sentence 4. In front of all this there are three sentences about the week.</p>
<p>Then everything is turned over. Request, decision, risk, and one line of background. 58 words, 23 fewer. Nothing important was lost. The background is still there, only at the bottom, for anyone who wants to know.</p>
<p>At &ldquo;Example&rdquo; choose &ldquo;My own update&rdquo; and paste in an email that you sent this week. With most people the request is in the second to last sentence, together with a &ldquo;by the way&rdquo;.</p>
{versus('Story order and BLUF order', ['', 'Story order', 'BLUF order'], [
    ['First line', 'What we did this week', 'What we need from you, and by when'],
    ['Reader effort', 'Must read it all to find the point', 'Can stop after two lines'],
    ['Risk', 'Buried in the middle', 'Stated near the top with options'],
    ['Length', 'Grows with every detail', 'Short, with detail in a link']],
    'Lead with what the reader decides or does. The story is context, not the opening.')}
<h3>It feels rude</h3>
<p>Many people hesitate. To begin with the request seems impolite. In truth it is the other way round. If you hide your request, the reader has to look for it, and if they do not find it, they are to blame in the end.</p>
<p>A short greeting is fine. &ldquo;Good morning Dr Lee, I need your approval for change FW-112 by Friday.&rdquo; This is friendly and clear. The two do not get in each other&rsquo;s way.</p>
''', kw=['BLUF', 'bottom line up front', 'pyramid principle', 'concise', 'executive summary'])

K.lesson('status', 'The weekly status note', f'''
<h3>The traffic light on the fridge</h3>
<p>A family has a traffic light on the fridge for the pocket money. At first everybody sets it to green, since green looks nice. Then the father writes a rule beside it: red if somebody owes money, yellow if somebody has borrowed. From now on nobody has to discuss it. One looks and knows.</p>
<p>A status note with a colour but without a rule is the fridge in the first week.</p>
{viz('fdwritestatus')}
<h3>Why this week is red</h3>
<p>There are five tasks: one done, two on schedule, one late, one blocked. Four out of five are not blocked. By feeling one would say &ldquo;yellow, going well on the whole&rdquo;. The rule says: red as soon as something is blocked or two are late. So it is red.</p>
<p>This feels unfair, and it is right. For the blocked task somebody outside the team has to act, and red is the signal for it. If you paint it yellow, Dr Lee thinks that you are managing on your own, and does nothing.</p>
<p>Set the fourth task to on schedule, and it turns amber. Then make two late and nothing blocked, and it is red again. In the last field you write the request, with a name, an action and a date.</p>
{table(['Section', 'What goes in it', 'Example'], [
    ['Headline', 'One sentence on the outcome', 'Home and travel claims on track for 12 May, motor blocked'],
    ['Colour', 'Red, amber or green by the agreed rule', 'Red: one item blocked'],
    ['Done', 'What finished this week, in outcome words', 'Claims feed connected'],
    ['Next', 'What happens next week, with dates', 'Triage evals at 90 percent by 9 May'],
    ['Asks', 'Decisions or actions you need, with a name and a date', 'Approve firewall change FW-112 by Friday']])}
{cfg('tasks.json', TASKS_JSON, {2: 'The project name in plain words, so a forwarded note still makes sense.', 7: 'Late items carry the date they were due.', 9: 'Blocked items carry the ask that unblocks them.'}, 'json')}
{run('status')}
<h3>The report writes itself</h3>
<p>The list of tasks is in a file, and the program makes the note out of it. The colour is calculated and not chosen. Red. Headline, done, next, requests. It fits on a phone.</p>
<p>Watch how &ldquo;Done&rdquo; is formulated: &ldquo;Claims feed connected&rdquo;. Not &ldquo;Worked on the connection of the feed&rdquo;. The first is a result that the customer can check. With the second you do not know whether it is finished.</p>
{ts('status.ts', STATUS_TS, {2: 'Four states only, so the colour rule stays simple.', 11: 'The rule is code, so nobody can paint a red week green.', 14: 'One blocked item or two late items make the week red.', 20: 'Asks are collected from the blocked items.'})}
{note('Never change the colour rule mid project to look better. If the rule is wrong, agree a new one with the sponsor and say so in the note.', 'warn')}
<h3>Every Friday, even if nothing happened</h3>
<p>The value of the note lies in the regularity. If it comes every Friday at three, nobody asks on Wednesday how things stand. If it fails to come once, people start to worry, and rightly so, because it usually fails to come when things are going badly.</p>
<p>After ten weeks you have ten notes, and together they are the history of the project. If somebody new joins, they read the last three. If somebody asks when it was known that the motor claims would be late, you look it up.</p>
''', kw=['weekly status', 'RAG', 'red amber green', 'headline', 'asks', 'status report'])

K.lesson('followup', 'The recap email after every meeting', f'''
<h3>Three friends and one holiday</h3>
<p>Three friends are sitting together and planning a holiday. It is a nice evening. On the way home one is thinking &ldquo;So Portugal in June&rdquo;, the second &ldquo;June or September, we&rsquo;ll see&rdquo;, and the third has already told their partner that it will be a holiday cottage. All three were in the same room.</p>
<p>It takes one message on the same evening: &ldquo;Portugal, 12 to 19 June. Lea looks for flights by Sunday. House or hotel is still open, we&rsquo;ll talk on Wednesday.&rdquo; At this point the second one says: &ldquo;Wait, had we fixed June?&rdquo; And it is good that they say it now.</p>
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
<h3>Three blocks and one last line</h3>
<p>Decisions, tasks, open questions. Nothing more is needed. The most important thing about the decisions is that they are written as decided. &ldquo;We talked about the go live&rdquo; is not a decision. &ldquo;Home and travel go live on 12 May&rdquo; is one.</p>
<p>With the tasks each line has a name and a date. &ldquo;The team takes care of it&rdquo; means that nobody does. If two people are to do something together, one of them is still the one who gets asked.</p>
<p>And then the last line: &ldquo;If I have anything wrong, reply by Wednesday.&rdquo; This is small and very effective. It gives everybody the chance to object, and it makes clear that silence means agreement.</p>
{table(['Meeting notes part', 'Rule'], [
    ['Decisions', 'Numbered, each a full sentence, written as decided, not as discussed'],
    ['Actions', 'One owner each, a named person, and a date'],
    ['Open questions', 'Who will answer, and by when'],
    ['Send time', 'Same day. A recap a week later is a new opinion'],
    ['Correction line', 'Invite corrections by a date, so silence means agreement']])}
<h3>Within the same day</h3>
<p>After a day everyone has their own version of the meeting in their head, and after a week these versions are firm. If the note arrives then, it no longer reminds anybody. It is an opinion among several.</p>
<p>So write it straight afterwards. If you take notes during the meeting in the three blocks, it is finished when the others are still packing up their things. Ten minutes. There is hardly anything in this job that brings so much for so little.</p>
{field('recap emails', [
    ['The customer remembers a different date', 'Point to the recap, and if it was wrong, correct it in writing'],
    ['An action has two owners', 'Pick one and name the other as helper'],
    ['The meeting decided nothing', 'Send the recap anyway, with the open question and who will decide'],
    ['People outside the meeting need to know', 'Forward the recap, it is written to stand on its own']])}
{see('manual-testing', 'test-plan', 'Test plans', 'The same habit of written owners and dates, applied to testing.')}
<h3>The person who writes it down</h3>
<p>There is a side effect that nobody talks about. Whoever writes the summary determines what counts. Not by distorting something. But out of forty minutes of conversation somebody has to pick out the five sentences that matter, and that is you.</p>
<p>Handle this honestly. If something was decided against your opinion, it is in there just as clearly. People notice very soon whether they can rely on your summary, and after that nobody else wants to write it.</p>
''', kw=['recap email', 'meeting notes', 'decisions', 'actions', 'owners', 'open questions'])

K.lesson('memo', 'Decision memos and design docs', f'''
<h3>The estate agent and the architect</h3>
<p>You want to buy a house. The estate agent gives you a page: three rooms, 280,000, needs a new roof, I recommend looking at it by Thursday. The architect gives you forty pages with drawings, since the builders have to work from them. You would not want to have either of them in the other&rsquo;s place.</p>
<p>For decisions there are the same two kinds of paper. One page, so that somebody can say yes or no. And a longer one, so that others can find mistakes before anything is built.</p>
{tmpl('One page decision memo', """Decision needed: which queue receives triage results          By: 21 April
Recommendation: use the customer's existing work queue (option A)

Options
  A. Existing work queue    no new review, supported today, API limit 50 writes a second
  B. New queue in our app   full control, needs a security review and an on call rota
  C. Email to handlers      fast to build, no tracking, handlers dislike it
Why A: handlers stay in their tool, support stays with the team that owns it
Risk: volume above 30 writes a second, we will watch it and revisit
Ask: sponsor approval by 21 April""")}
<h3>One page and five minutes</h3>
<p>Which question, by when. What do I recommend. What options are there, with one line for and one against. Why. What could go wrong. What do I need from you.</p>
<p>The hardest line is the recommendation. Many people leave it out so as not to be pushy, and write &ldquo;All three have advantages and disadvantages&rdquo;. Then the boss has to do your work, with less knowledge than you have. Say what you would do. If they decide differently, that is all right. That is what they are there for.</p>
<p>And option C, the email to the handlers, is in there although nobody wants it. It shows that you have thought about the cheap way, too. Otherwise somebody would ask.</p>
{table(['Design doc section', 'What it answers'], [
    ['Summary', 'What we will build and why, in three sentences'],
    ['Goals and non-goals', 'What it must do, and what it will not do'],
    ['Context', 'The customer systems, data and rules it lives among'],
    ['Design', 'Components, data flow, a diagram, the key interfaces'],
    ['Security and privacy', 'Data touched, access, retention, the review it needs'],
    ['Alternatives', 'Options considered and why they lost'],
    ['Rollout and rollback', 'How it ships safely and how it is undone'],
    ['Open questions', 'What is not decided yet, with owners']])}
<h3>What you will not do</h3>
<p>In the longer document there is a line which beginners always skip: the things that are not goals. &ldquo;We are not replacing the queue system. We are not reading handwritten letters.&rdquo; With each such sentence you save yourself a discussion.</p>
<p>The second underestimated part are the rejected ways. A reader who thinks &ldquo;But why not simply…&rdquo; finds the answer there. If it is missing, they write you a comment, and three others write the same one.</p>
{versus('Writing for an executive and for an engineer', ['', 'Executive', 'Engineer'], [
    ['Opens with', 'The decision or the outcome', 'The problem and the constraints'],
    ['Detail', 'One page, numbers in their terms', 'As deep as the design needs'],
    ['Diagrams', 'One simple picture of the flow', 'Components, interfaces and data'],
    ['Ends with', 'The ask and the date', 'Open questions and owners']],
    'Same facts, different order and depth. Decide who the reader is before the first line.')}
<h3>Write first and then build</h3>
<p>A document of three pages takes a day. Some people think that in this time they could already have programmed something. True. But while writing you come across the place where you do not know how it works. Writing &ldquo;the result then goes into the queue&rdquo; is easy. Then you ask yourself what happens if the queue is full, and you have found on paper what would otherwise have been found on a Saturday.</p>
''', kw=['decision memo', 'design doc', 'non-goals', 'alternatives', 'executive', 'engineer'])

K.lesson('adr', 'ADRs and RFCs: decisions that outlive you', f'''
<h3>The wall in the old house</h3>
<p>In an old house there is a wall in the middle of the living room that seems to serve no purpose. The new owners want it out. Fortunately the neighbour remembers: the previous owner put it in because the ceiling was sagging. If they had not asked, they would have found out in a different way.</p>
<p>If there had been a note on the wall, &ldquo;put in 1987, holds up the ceiling, see the drawing&rdquo;, there would have been no need for a neighbour with a good memory.</p>
{story('A short record per decision', '2011', '<p>Michael Nygard proposed architecture decision records in a 2011 blog post: short text files, numbered in order, kept with the code, each with a title, a context, the decision, its status and its consequences. The format spread widely because it is cheap to write and easy to find later.</p>', 'https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions')}
<h3>A note for each decision</h3>
<p>An ADR is this note. A short text file in the same place as the code, with a number. What was the situation. What did we decide. What else was there. What follows from it, the good and the bad.</p>
<p>Half a page and a quarter of an hour. You do not write one for everything, only for decisions about which somebody will wonder in a year. Good candidates are those where you argued for more than half an hour, and those where the obvious solution was not taken.</p>
{cfg('docs/adr/0007-use-existing-work-queue.md', ADR, {1: 'Numbered and never renumbered. A changed decision gets a new ADR that supersedes this one.', 3: 'Status: proposed, accepted, superseded or deprecated.', 6: 'Context: the facts that forced a decision.', 10: 'Options, so readers see what was rejected.', 18: 'Consequences, good and bad, and when to revisit.'}, 'text')}
<h3>Never change, only replace</h3>
<p>If a decision later turns out to be wrong, the old file is not altered. You write a new one, with the next number, and in the old one there is a line saying that it has been replaced by number 12.</p>
<p>In this way the thinking can be followed. &ldquo;At that time there were 30 entries a second, so this was enough. Now there are 200.&rdquo; Nobody was stupid. The world has changed. Whoever overwrites the old file makes it look as if one had always known.</p>
{table(['', 'ADR', 'RFC to product'], [
    ['Reader', 'The customer team and the next FDE', 'Your own product and research teams'],
    ['Records', 'One decision in this deployment', 'A proposed change to the product'],
    ['Lives in', 'The customer repo, docs/adr', 'Your company\u2019s RFC process'],
    ['Built from', 'The options you weighed onsite', 'Evidence across customers: requests, workarounds, failures'],
    ['Good one', 'Short, numbered, with consequences', 'The problem in customers\u2019 words, the evidence, a proposal, what it would replace']])}
{note('Some posts ask for this directly. Cekura\u2019s FDE post asks engineers to turn customer learnings into clear product feedback, RFCs and roadmap input.', 'tip')}
{see('fde', 'fd-feedback', 'The field to product feedback loop', 'How field notes and RFCs reach the product roadmap, and how to make them land.')}
<h3>The letter home</h3>
<p>An RFC is addressed to your own company. &ldquo;I would like the product to be able to do this.&rdquo; It only works with evidence. &ldquo;It would be nice if&rdquo; is read by nobody. &ldquo;Four customers built the same thing themselves in the last six months, and it cost each of them about three weeks. Here are the four places in the code&rdquo; is read by the head of the product.</p>
<p>This is how the last step of your work becomes real. Out of the workaround at one customer comes a function for all of them.</p>
''', kw=['ADR', 'architecture decision record', 'decision log', 'RFC', 'request for comments', 'product feedback'])

K.lesson('diagrams', 'Diagrams and the account README', f'''
<h3>The map of the underground</h3>
<p>The map of the underground in a big city is wrong. The distances are not right, the river makes corners, the lines are straight. That is precisely why it is good. It answers one single question, namely how to get from here to there and where to change. Whoever wants to know how far it is on foot takes a different map.</p>
{cfg('architecture.mmd (Mermaid)', MERMAID, {1: 'LR draws left to right, the way people read a data flow.', 3: 'Label every arrow with what moves and any limit on it.', 4: 'Say what does not move, such as names removed before the prompt.', 7: 'A subgraph draws the customer network boundary, which security reviewers always ask about.'}, 'text')}
<h3>One picture, one question</h3>
<p>A picture that is meant to show everything shows nothing. Decide on the question first. &ldquo;Which data goes where?&rdquo; is one picture. &ldquo;Which program runs on which computer?&rdquo; is another. If you mix the two, you get the familiar picture with 40 boxes to which everybody nods and which nobody understands.</p>
{table(['Diagram rule', 'Why'], [
    ['One diagram, one question', 'A data flow and a deployment view are different pictures'],
    ['Label every arrow', 'An arrow with no label hides the data that security will ask about'],
    ['Show the boundaries', 'Whose network, whose cloud, whose account'],
    ['Same shapes every time', 'Cylinders for data stores, boxes for services, people as people'],
    ['Keep it as code in the repo', 'Reviewed and updated with the system, never a stale slide']])}
<h3>The arrow without a word</h3>
<p>If there is an arrow between two boxes and nothing written on it, the security department will ask what travels there. Write it on it: &ldquo;text of the claim, without names&rdquo;. Now the question is answered, and the answer is a calming one.</p>
<p>And draw the border. What is in the customer&rsquo;s network, what is with you, what is with a third party. For the people who have to approve it, this line is the entire picture. They will look at each arrow that crosses it.</p>
<h3>Pictures as text</h3>
<p>In the box above there is the picture as text. A program draws it. This looks laborious, but it has one great advantage: it lies beside the code and is changed together with it. A picture from a presentation is right on the day it was made. After half a year it is a memory.</p>
{tmpl('Account README (keep from day one)', """# Made up insurer: claims triage
Sponsor: claims director        Champion: Sam (claims ops)        Account owner: (our side)
Systems: claims database (read only), work queue, model gateway. Diagram: docs/architecture.mmd
Access: who approved what, and when it expires: docs/access.md
Decisions: docs/adr/ (0001 to 0007)
Open assumptions: docs/assumptions.md (3 open, oldest 9 days)
Runbook: docs/runbook.md        Evals: evals/README.md
Weekly status notes: docs/status/
Next FDE starts here: read this page, the last three status notes and ADR 0001 to 0007""")}
<h3>The first page for the one who comes after you</h3>
<p>This readme is written on day one and not on the last day. Then it has five lines, and each week it grows a bit. Who is who, which systems, what has been decided, what is still open, where the instructions are.</p>
<p>Test it in the simplest way: give it to a colleague who does not know the customer, and ask them after ten minutes to tell you what is going on there. Where they falter, something is missing.</p>
{note('When FDEs rotate between accounts, context that lives only in one person\u2019s head is lost. A README kept from day one makes the handover a reading task, not a rescue.', 'tip')}
{see('fde', 'fd-handover', 'Handover, training and adoption', 'The Hand over and grow part covers the full handover between FDEs and to the customer team.')}
''', kw=['architecture diagram', 'Mermaid', 'diagrams as code', 'account README', 'knowledge loss', 'handover'])

K.lesson('async', 'Async first, time zones and plain language', f'''
<h3>The night shift in the bakery</h3>
<p>In a bakery the night shift bakes and the early shift sells. They see each other for a quarter of an hour. If the night shift only says &ldquo;All done, bye&rdquo;, the early shift stands there and does not know that the oven on the left is burning too hot and that the hotel wants 40 more rolls. So there is a book beside the door. Three lines are enough: what is done, what is still in the oven, what to watch out for.</p>
{run('overlap')}
<h3>How much time do you share</h3>
<p>The program compares working days from nine to five. London and Dubai have four hours in common, London and New York three. Dubai and New York none at all. And if all three are to be there, there is not a single hour either.</p>
<p>So with a team spread over three continents the meeting with everybody is not difficult. It does not exist, unless somebody sits there at night. If it is always the same person, this is not a solution but an imposition.</p>
<p>The numbers apply to the winter. In summer the clocks in London and New York are changed, in Dubai they are not, and in spring and autumn there are a few weeks in which only one side has changed. So check the calendar before each important date.</p>
{table(['Async habit', 'What it looks like'], [
    ['Protect the overlap', 'Use the shared hours for decisions and unblocking, never for status reading'],
    ['Write the handoff', 'End your day with a note: done, next, blocked, questions for the other time zone'],
    ['One place for decisions', 'The decision log, not a chat thread that scrolls away'],
    ['Record the demo', 'A short video with a written summary for the people who could not attend'],
    ['Give time to answer', 'Ask a question with the date you need it, a full working day ahead in their time zone']])}
<h3>The book beside the door</h3>
<p>Use the shared hours for what only works together: deciding, solving something difficult, getting to know each other. Everything else goes into the book. Done, next, blocked, and questions for the other side.</p>
<p>With a question write down what you will do if no answer comes. &ldquo;I need to know whether late means after eleven or after two. If I don&rsquo;t hear anything by tomorrow, I&rsquo;ll take eleven and note it as an assumption.&rdquo; Then the work does not stand still, even if the other person is ill.</p>
{run('readable')}
<h3>The checker for sentences</h3>
<p>The second program looks at sentences. 7 words, but passive: &ldquo;was requested&rdquo;. By whom? 35 words, too long. 6 words, good. On average 16 words, and the aim is below 20.</p>
<p>Passive is the most frequent way of hiding who does something. &ldquo;It is expected that the approval will be given&rdquo; sounds official and says nothing. &ldquo;The security team will approve it by Friday&rdquo; is shorter, and now it is clear whom you can ask.</p>
{table(['Writing for second language readers', 'Instead of', 'Write'], [
    ['Short sentences', 'A 40 word sentence with three ideas', 'Three sentences, one idea each'],
    ['Active voice', 'It is expected that approval will be given', 'The security team will approve it'],
    ['No idioms', 'We are in the home stretch', 'We are nearly finished'],
    ['Unambiguous dates', '05/06', '5 June 2026'],
    ['Same word for the same thing', 'Claim, case and ticket for one object', 'Claim, every time']])}
<h3>For readers in the third language</h3>
<p>Most of the people in the world who read English did not grow up with it. An expression from sport, a joke, a long sentence with two brackets cost them a minute and leave them with an uneasy feeling.</p>
<p>And 05/06 is the fifth of June for some and the sixth of May for others. This has led to missed flights and wrong deliveries. Write &ldquo;5 June&rdquo;, always.</p>
<p>Always use the same word for the same thing as well. At school one learns to vary. In a technical text the reader then wonders whether a &ldquo;case&rdquo; is something different from a &ldquo;claim&rdquo;. Boring is good here.</p>
{see('cyber-security', 'cy-incident', 'Incident response', 'How incident teams write short, timed updates that work across time zones.')}
<h3>What unclear writing costs</h3>
<p>A message goes to 12 people. It is long, and the point is in the middle. Each person needs four minutes for it. 48 minutes. Three of them ask, and you answer, together another 30 minutes. One misunderstands it and does half a day of the wrong work, 240 minutes. That makes 318 minutes, over five hours.</p>
<p>If you had taken ten minutes more, it would have been one minute per person, so 12, and no questions. 22 minutes instead of 318.</p>
<p>You will not notice the difference, because the five hours are spread over other people&rsquo;s days. This is exactly why unclear messages are so frequent.</p>
<h3>A second example: the weather station on Jan Mayen</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Ingrid Solbakken looks after software for measuring stations, and one of her customers runs the weather station on Jan Mayen, a Norwegian island in the Arctic Ocean. 18 people live there, and they change every six months. An aeroplane comes about every month if the weather permits. When Ingrid took over the project, there were 340 emails from her predecessor and no page on which it said what it was about.</p>
<p>In the second week the reporting of the wind values failed. She wrote to the station, and it was a well-meant message of three paragraphs: how the system is built, what she had noticed, which reasons there could be, and at the end the question whether somebody could restart the grey box in the container by the runway. No answer. The next day she phoned over the satellite connection. The person on duty had read the first paragraph and thought that it was information. Outside it was blowing at 30 metres a second. By now nobody could get to the runway any more.</p>
<p>The wind values were missing for three days.</p>
<p>After that Ingrid changed the way she writes to the island. The first line is always what is to be done, by whom, by when, and what it means for safety on the way there. &ldquo;Please restart the grey box in the container before 14:00, as wind over 25 m/s is forecast from 16:00. Takes 5 minutes.&rdquo; Then an empty line. Then the reason, for anyone who wants it.</p>
<p>She made a page for the station, with a picture. Four boxes, three arrows, and on each arrow what travels there and how often. On it there was also what is not important: &ldquo;If the lamp on the white box goes out, do nothing until Monday.&rdquo; The people on the island hung it up beside the coffee machine.</p>
<p>And she wrote notes for decisions. Number 3 was called &ldquo;Why we send the values every ten minutes and not every minute&rdquo;. Reason: the satellite connection costs per byte, and the forecast only uses ten minutes anyway. In spring a new team came, and an eager meteorologist wanted to change over to one minute. He found number 3, read it for two minutes, and left it as it was. He wrote her a line: &ldquo;Thank you for the note. I would have cost you 4,000 kroner a month.&rdquo;</p>
<p>In the summer Ingrid had a baby and handed the project over. Her successor read the page, the last three status notes and seven decisions. It took a morning. On the second day he answered a question from the island, and nobody there noticed that it was a different person. Only the signature was new.</p>
<h3>A wrong belief: writing well is a gift</h3>
<p>Many engineers say that they are not good at writing and mean elegant sentences. Nobody needs these here.</p>
<p>What is needed is a decision: what should the reader do afterwards. If you know that, the first line writes itself. If you do not know, it is not the writing that is lacking but the thinking, and then you notice it at the right moment.</p>
<p>Ingrid&rsquo;s second message was not better formulated than the first. It was shorter and in a different order. This can be learned in a week.</p>
''', kw=['async first', 'time zones', 'overlap hours', 'plain language', 'second language readers', 'readability', 'passive voice'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>First what you want, then why. A colour needs a rule. After each important meeting three blocks go out on the same day: decided, to do, open. For a decision one page with a recommendation. For each decision that surprises people a short note that is never changed. One picture for one question, with words on the arrows. And short sentences for people who read in their third language.</p>
<p>Something for today: open the last longer message you sent and look for the sentence with the request. Count which sentence it is. Then write the message again with this sentence at the top and delete everything that nobody would miss.</p>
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
