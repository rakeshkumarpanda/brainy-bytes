# Discovery and scoping 2.1: customer discovery and shadowing. Checked against The Pragmatic Engineer, "Forward
# deployed engineers" (the OpenAI section: scoping days onsite, John Deere), NBC News and Fortune on the end of the
# McDonald's and IBM drive-thru test (June 2024), Latent Space "Forward deployed engineer best practices" (the Parquet
# viewer story), Rob Fitzpatrick's The Mom Test and the five whys method from the Toyota Production System.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, cfg, lab, story, field, script, tmpl

chapter('fd-discover')
K = Kit()

K.code('tagger', r'''
# Tag interview notes: find pains, workarounds, numbers and direct quotes, then total the hours lost each week
import re

PAIN = ["late", "slow", "error", "wrong", "lost", "chase", "manual", "retype", "wait"]
WORKAROUND = ["spreadsheet", "copy", "paste", "email", "print", "sticky note", "by hand"]

notes = """Anna, claims team: "Every Monday I retype 40 claim forms by hand."
That takes her about 3 hours a week.
Ben keeps his own spreadsheet to chase late claims, about 2 hours a week.
Carla likes the new logo.
The scanner is slow, maybe 1 hour a week of waiting."""

total = 0.0
for line in notes.splitlines():
    low = line.lower()
    tags = []
    if any(w in low for w in PAIN):
        tags.append("PAIN")
    if any(w in low for w in WORKAROUND):
        tags.append("WORKAROUND")
    hours = re.findall(r"(\d+(?:\.\d+)?) hours? a week", low)
    if hours:
        tags.append("NUMBER")
        total += sum(float(h) for h in hours)
    if '"' in line:
        tags.append("QUOTE")
    print(f"{'+'.join(tags) or 'NOISE':24s} {line[:52]}")
print(f"Hours lost each week, from the notes: {total:g}")
''')

K.code('momq', r'''
# Grade interview questions with the Mom Test: past behaviour is evidence, future guesses and opinions are not
OPINION = ["do you like", "do you think", "is it a good", "would you like", "how do you feel"]
FUTURE = ["would you", "will you", "could you", "if we", "how much would"]
PAST = ["last time", "tell me about", "walk me through", "when did", "how do you", "what did"]

def grade(question):
    q = question.lower()
    if any(k in q for k in OPINION):
        return "opinion"
    if any(k in q for k in FUTURE):
        return "future guess"
    if any(k in q for k in PAST):
        return "past behaviour"
    return "unclear"

questions = [
    "Would you use a tool that reads claim forms for you?",
    "Do you like the idea of an AI assistant?",
    "Walk me through the last claim you processed.",
    "How much would you pay for this?",
    "What did you do when the scanner broke last month?",
]
good = 0
for q in questions:
    g = grade(q)
    good += g == "past behaviour"
    print(f"{g:15s} {q}")
print(f"{good} of {len(questions)} questions will give you facts")
''')

K.code('painsum', r'''
# Turn the pains heard in discovery into hours and money a year, biggest first
pains = [
    # (pain, people affected, minutes lost each time, times a week, cost per hour)
    ("Retype claim forms by hand", 12, 15, 20, 40),
    ("Chase late claims by email", 12, 10, 8, 40),
    ("Fix wrong policy numbers", 4, 30, 5, 55),
    ("Wait for the slow scanner", 12, 2, 20, 40),
]
WEEKS = 46  # working weeks in a year, a made up planning number

rows = []
for name, people, minutes, per_week, rate in pains:
    hours = people * minutes * per_week * WEEKS / 60
    rows.append((hours * rate, hours, name))
rows.sort(reverse=True)
for money, hours, name in rows:
    print(f"{name:28s} {hours:7.0f} hours  {money:9,.0f} a year")
print(f"{'Total':28s} {sum(r[1] for r in rows):7.0f} hours  {sum(r[0] for r in rows):9,.0f} a year")
''')

K.code('worksample', r'''
# Work sampling: glance at the team at random moments and count what each person is doing.
# The share of glances spent on a task estimates the share of time spent on it, with a margin of error.
import math
import random

rng = random.Random(7)  # seeded so the made up observations are the same every run
TASKS = ["retype forms", "chase claims", "check policy", "other work"]
TRUE_SHARE = [0.30, 0.10, 0.15, 0.45]  # hidden truth for this made up team

glances = [rng.choices(TASKS, weights=TRUE_SHARE)[0] for _ in range(400)]
n = len(glances)
for task in TASKS:
    p = glances.count(task) / n
    margin = 1.96 * math.sqrt(p * (1 - p) / n)  # 95 percent margin for a share
    print(f"{task:13s} {p:6.1%}  plus or minus {margin:5.1%}")

p = glances.count("retype forms") / n
hours = p * 12 * 37.5
print(f"Baseline: about {hours:.0f} of the team's 450 hours a week go on retyping forms")
''')

PREFLIGHT = '''# preflight.yaml: technical questions sent to the customer in week one (made up example)
identity:
  provider: "Which identity provider? (for example Entra ID, Okta, Google)"
  sso_protocol: "SAML or OpenID Connect?"
  provisioning: "Do you provision users with SCIM?"
network:
  egress: "Can servers reach the internet, or only through a proxy?"
  tls_inspection: "Does a proxy inspect TLS? Which CA bundle must we trust?"
  allowed_hosts: "How do we request a new allowed host, and how long does it take?"
data:
  residency: "Which countries or regions must the data stay in?"
  classification: "What is the highest sensitivity level of the data we need?"
models:
  approved: "Which model providers or hosted models are approved?"
  training_opt_out: "Do you require that no data is used for model training?"
reviews:
  security: "Is there a security questionnaire, and who owns it?"
  privacy: "Is a data processing agreement or privacy assessment needed?"
  change_board: "When does the change board meet, and how far ahead must we book?"
'''

TAGGER_TS = '''// Tag interview notes and total the hours lost each week (the TypeScript twin of the Python tagger)
const PAIN = ["late", "slow", "error", "wrong", "lost", "chase", "manual", "retype", "wait"];
const WORKAROUND = ["spreadsheet", "copy", "paste", "email", "print", "sticky note", "by hand"];

const notes = `Anna, claims team: "Every Monday I retype 40 claim forms by hand."
That takes her about 3 hours a week.
Ben keeps his own spreadsheet to chase late claims, about 2 hours a week.
Carla likes the new logo.`;

let total = 0;
for (const line of notes.split("\\n")) {
  const low = line.toLowerCase();
  const tags: string[] = [];
  if (PAIN.some((w) => low.includes(w))) tags.push("PAIN");
  if (WORKAROUND.some((w) => low.includes(w))) tags.push("WORKAROUND");
  const hours = [...low.matchAll(/(\\d+(?:\\.\\d+)?) hours? a week/g)].map((m) => Number(m[1]));
  if (hours.length) {
    tags.push("NUMBER");
    total += hours.reduce((a, b) => a + b, 0);
  }
  if (line.includes('"')) tags.push("QUOTE");
  console.log((tags.join("+") || "NOISE").padEnd(24), line.slice(0, 52));
}
console.log("Hours lost each week, from the notes:", total);'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('first', 'Why discovery comes before code', f'''
<h3>The headache at the optician</h3>
<p>Somebody goes to the doctor and says: &ldquo;I need stronger headache tablets.&rdquo; A tired doctor writes the prescription. A good one asks: Since when? At what time of day? What do you do beforehand? It turns out that the headache comes at four in the afternoon, only on working days, and since the new screen was put up. The person needs glasses.</p>
<p>The tablets would have helped, for three hours each time. And everybody would have been satisfied, the doctor, the patient and the pharmacy, only not the eyes.</p>
<p>With software one has the same conversation. The customer says what they would like to have. Discovery is the time in which you find out what they need.</p>
{wwh('Discovery is the first part of an engagement, where you interview and watch the people who do the work, map how the work really happens, and find the pain that is worth fixing.',
     'Customers describe solutions, not problems. Demos run in quiet rooms with clean data, real work does not. If you skip discovery you build the wrong thing, or the right thing that breaks on day one.',
     'Interview users about what they did, not what they would do. Sit with them for a day. Draw the current process. Ask why until you reach a root cause. Count the pain in hours, money and errors. Write it up and agree it with the customer.')}
{scene('the faster screen', '<p>A made up insurer asks for a faster claims screen because claims take 9 days to pay. An FDE spends two days with the claims team. The screen loads in two seconds. The days are lost because claims wait in a shared inbox that nobody owns on Mondays, and new PDF forms must be retyped by hand. A faster screen would have saved seconds. Fixing the inbox and the forms saves days.</p>')}
<h3>Two seconds against nine days</h3>
<p>Think this story through to the end. If the FDE had delivered what was ordered, the screen would have loaded in half a second and not in two. A clean piece of work, on schedule. With 60 claims a day this saves 90 seconds. And a claim would still have taken nine days.</p>
<p>The person who ordered it did not want to mislead anybody. They see the screen every day, and it annoys them. They hardly see the inbox, because it belongs to nobody. What belongs to nobody is not in any wish list.</p>
{story('A drive through test that met real lanes', 'June 2024', '<p>McDonald\u2019s tested IBM\u2019s AI voice ordering in more than 100 US drive through restaurants. In June 2024 it said the test would end. Videos of wrong orders had spread online. Real lanes have engine noise, wind, accents and people who change their minds. A test in a quiet room does not show that. Field discovery does.</p>', 'https://www.nbcnews.com/business/business-news/mcdonalds-end-ai-drive-test-ibm-rcna157603')}
{story('Visiting the farms first', '2025', '<p>The Pragmatic Engineer describes how OpenAI\u2019s FDE team worked with John Deere to replace manual calls to farmers with personalised weed control advice. The team visited farms before building, and the growing season set a deadline nobody could move. OpenAI\u2019s first phase, scoping, is days onsite mapping processes, then a prototype on synthetic data.</p>', 'https://newsletter.pragmaticengineer.com/i/170794709/3-the-fde-role-at-openai')}
<h3>What the two stories have in common</h3>
<p>In the drive through everything had worked in the quiet room. Outside there are engines, wind, children in the back seat, and people who say &ldquo;no, wait, the large one after all&rdquo;. None of this is a surprise for anybody who has ever stood at such a window for an hour.</p>
<p>On the farms it was the other way round. Somebody went there first. And they did not only learn how the work is done. They learned that the weeds do not wait. The deadline was set by nature.</p>
{steps('A discovery call that people come back to', [
    '<b>A day before</b>: send a short agenda with the goal of the call, the three or four topics and who should attend.',
    '<b>Timebox</b>: 30 to 45 minutes. Spend the first 5 on the goal and the last 5 on next steps, owners and dates.',
    '<b>During</b>: one person asks, one person takes notes word for word. Ask about past events, not opinions.',
    '<b>Within 24 hours</b>: send a recap: what we heard, what we agreed, who does what by when, and open questions.',
    '<b>Before the next call</b>: correct anything the customer says you got wrong, and keep the recap in the account notes.'])}
<h3>The call before the visit</h3>
<p>Usually it begins with a call. 45 minutes in which it is decided whether people will like talking to you. For this three things are more important than your questions. That everybody knows beforehand what it is about. That it ends on time. And that within a day a page comes on which it says what you heard.</p>
<p>This page is where trust begins. People are used to telling things that nobody writes down. If they read their own words, and correctly, they tell you more the next time.</p>
{tmpl('discovery call agenda', """Subject: Discovery call, claims team, Tuesday 10:00 to 10:45 (made up example)

Goal: understand how a claim moves from arrival to payment today, and where time is lost.

Agenda
10:00  Goal of the call and who is who (5 minutes)
10:05  Walk us through the last claim you handled, step by step (20 minutes)
10:25  Systems and data the claim touches, and who owns them (10 minutes)
10:35  Next steps: who we should shadow, which files we may look at, dates (10 minutes)

Who: claims team lead, two claims handlers, someone from claims IT.
We will send a written recap within 24 hours.""")}
{cfg('preflight.yaml', PREFLIGHT, {1: 'Sent in week one, before any build, so slow answers start early.', 3: 'The identity provider decides how users will sign in.', 7: 'Default deny egress blocks model APIs and package installs.', 11: 'Residency rules decide which cloud regions and model hosts are allowed.', 14: 'Some customers allow only an approved list of model providers.', 17: 'The review paths that can take weeks, so they are named now.'})}
{note('The pre-flight list front loads the gates covered later in the course: the network, sign in, the security review and the privacy rules. A question asked in week one is an answer by week three. The same question asked in week five is a slipped date.', 'tip')}
<h3>Questions that need a long time</h3>
<p>The file in the box collects questions to which the answer takes weeks. May data leave the building. Which way out into the internet is open. Who has to agree. You can ask these questions on the first day, although you do not know yet what you will build. The answers are the same for nearly any solution, and nobody can hurry them up later.</p>
''', kw=['discovery', 'customer discovery', 'requested feature', 'real problem', 'scoping phase', 'discovery call', 'agenda', 'recap email', 'pre-flight questionnaire'])

K.lesson('mom', 'Asking questions people cannot be polite about', f'''
<h3>The drawing on the fridge</h3>
<p>A child shows their grandmother a drawing. &ldquo;Do you like it?&rdquo; Of course she does. She would say so even if she did not know what it was meant to be. If the child wanted to find out whether it is good, they would have to look in a week to see whether it is still hanging on the fridge.</p>
<p>What people say about your idea is politeness. What they do is information.</p>
{table(['Weak question', 'Why it misleads', 'Better question'], [
    ['Would you use a tool that reads claim forms?', 'A future guess. Saying yes is free.', 'Tell me about the last claim form you typed in.'],
    ['Do you like this idea?', 'An opinion. People are polite.', 'What did you try last time this went wrong?'],
    ['How much would you pay for this?', 'A future guess about money.', 'What does this problem cost you today? Have you paid to fix it before?'],
    ['Is it a problem for you?', 'Leads the person to say yes.', 'Walk me through yesterday. Where did the time go?'],
    ['Would a dashboard help?', 'Names your solution for them.', 'How do you find out today that something is late?']])}
<h3>Why the past is better than the future</h3>
<p>&ldquo;Would you use a tool that reads the forms for you?&rdquo; Nearly everyone says yes. It costs nothing, it is friendly, and in this moment they even mean it. Many people also say in December that they would go to the gym in January.</p>
<p>&ldquo;Tell me about the last form you typed in.&rdquo; Now something real comes. It was yesterday, it had two pages, the second one was upside down, and it took twenty minutes because a number was missing. You did not mention your idea at all, and still you now know more about it than after ten yeses.</p>
{viz('fddiscmom')}
<h3>Four questions are graded</h3>
<p>The animation goes through a first draft of four questions. The first is a guess about the future, the second asks for an opinion, the third for something that has happened, the fourth again for the future. One of four is usable. And for each of the weak ones there is a suggestion for how to ask it better.</p>
<p>Now choose &ldquo;My own questions&rdquo; and write down four that you would like to ask somebody. Do not be alarmed. With most people, on the first try it is one of four.</p>
{run('momq')}
<p>The program does the same with five questions and only looks at the words: &ldquo;would you&rdquo; points to a guess, &ldquo;do you like&rdquo; to an opinion, &ldquo;the last&rdquo; and &ldquo;what did you do&rdquo; to the past. Two out of five deliver facts.</p>
{table(['Area', 'Question that gets facts', 'What the answer tells you'], [
    ['Business outcome', 'Which number did the leadership team review last quarter that this work should move?', 'The result the sponsor will judge you on'],
    ['Users', 'Who touched the last ten cases, and what is each person’s role?', 'Who to interview and shadow'],
    ['Current process', 'Walk me through the last case from start to finish.', 'The steps, waits and workarounds'],
    ['Data', 'Where did the facts for that case come from, and who fixed them when they were wrong?', 'Sources and owners for the system map'],
    ['Systems', 'Which screens did you open, and which ones do you copy between?', 'Integration points and manual flows'],
    ['Security and compliance', 'What happened the last time a new tool needed access to this data?', 'Which review paths exist and how long they took'],
    ['Success metric', 'How did you know last month whether the team was doing well?', 'The baseline metric and who reports it'],
    ['Timeline', 'What date did a past project in this area have to meet, and why?', 'Real deadlines such as a season, an audit or a renewal'],
    ['Budget', 'How was the last tool for this team paid for, and from which budget?', 'Who holds money and how much is normal'],
    ['Decision process', 'Who signed off the last tool this team bought, and how long did it take?', 'The buyer, the approvers and the paper path']])}
{note('This is a question bank, not a script. Pick the four or five areas that matter for this call and keep each question anchored in a past event.', 'tip')}
<h3>Silence is a tool</h3>
<p>The most difficult thing about such a conversation is to say nothing. Somebody tells you something and pauses. You would like to help and ask the next question. Wait three seconds. Very often the sentence that matters comes then. &ldquo;Well, and actually we do it quite differently.&rdquo;</p>
<p>And if somebody praises your idea, lead the conversation back. &ldquo;Thank you. How did you solve it the last time?&rdquo; A compliment is pleasant and leads to nothing.</p>
{steps('Running a 30 minute discovery interview', [
    '<b>Open</b>: say who you are, that you are here to learn how the work is done, and that there are no wrong answers.',
    '<b>Anchor</b>: ask them to walk you through the last time they did the task, step by step.',
    '<b>Dig</b>: at each step ask how long it took, what went wrong, and what they did about it.',
    '<b>Count</b>: ask how often it happens and who else does it.',
    '<b>Close</b>: ask what you should have asked, and who else you should talk to. Ask for an example file or screen you may look at.'])}
{note('Ask for permission before you record or take screenshots, and never copy real customer data to your own laptop. Discovery notes should hold descriptions and counts, not personal records.', 'warn')}
''', kw=['Mom Test', 'interview questions', 'past behaviour', 'opinion', 'leading question', 'future guess', 'question bank', 'decision process'])

K.lesson('jtbd', 'Asks, needs and the job to be done', f'''
<h3>The hole in the wall</h3>
<p>Somebody buys a drill. They do not want a drill. They want a hole. Actually not a hole either, but a shelf. And actually they want to be able to walk through the living room without stumbling over books.</p>
<p>If you know this, there are suddenly other ways. A shelf that stands on the floor. Or giving away half of the books.</p>
{versus('The ask and the need', ['', 'What they ask for', 'What they need'], [
    ['Claims manager', 'A faster claims screen', 'Claims paid in 3 days instead of 9'],
    ['Sales director', 'An AI chatbot on the website', 'Fewer hours spent answering the same 20 questions'],
    ['Plant engineer', 'A dashboard of every sensor', 'An alert before a pump fails'],
    ['Lawyer', 'Search across every contract', 'Find the one change of control clause before a deal closes']],
    'Write down the ask word for word, then keep asking until you can say the need as a result the customer can measure.')}
<h3>From the wish to the result</h3>
<p>Write down the wish word for word. It is not wrong, it is just the first guess at a solution, by somebody who knows the problem well and the possibilities less well.</p>
<p>Then ask on: &ldquo;What would you be able to do if you had this?&rdquo; Until you arrive at something that can be counted. &ldquo;A faster screen&rdquo; cannot be counted in terms of whether it helped. &ldquo;Paid in three days and not in nine&rdquo; can.</p>
<p>You notice that you have gone far enough when the sentence no longer contains any technology. &ldquo;An alarm before a pump fails&rdquo; is close to it. &ldquo;The plant does not stand still on a Sunday&rdquo; is there.</p>
{table(['Job story part', 'Question to ask', 'Example answer'], [
    ['When', 'What situation starts the job?', 'When a claim arrives as a scanned PDF'],
    ['I want to', 'What are you trying to get done?', 'Get the claim checked and paid'],
    ['So I can', 'Why does that matter to you?', 'Keep the customer and meet the 5 day promise'],
    ['Today I', 'What do you do right now?', 'Retype it into the old system by hand']])}
<h3>The rival is called Excel</h3>
<p>Pay particular attention to the last line, &ldquo;Today I&rdquo;. What do people do now, without you? This is what your solution will have to compete with. It is hardly ever another product. It is a spreadsheet, a slip of paper, a phone call to Sabine.</p>
<p>And these are strong opponents. They cost nothing, everybody knows them, and they never crash. If yours is only a bit better, people will go back to Sabine. So ask what is annoying about the present way. If nothing occurs to them, you have not found the right problem yet.</p>
{field('asks and needs', [
    ['The sponsor asks for a chatbot because a competitor has one', 'Ask what result the board wants, then find the task the chatbot would take off people'],
    ['Two teams ask for opposite features', 'Find the job both teams share, then agree one success measure with the owner'],
    ['A user asks for an export to Excel', 'Ask what they do in Excel next. That next step is often the real job'],
    ['Everyone agrees with the first idea in the room', 'Write it down as a guess and test it in the next three interviews']])}
{see('genai', 'ga-cases', 'Generative AI use cases', 'Real company use cases of generative AI, useful for spotting the job behind a request.')}
''', kw=['jobs to be done', 'job story', 'ask vs need', 'feature request', 'outcome'])

K.lesson('shadow', 'Shadowing a user for a day', f'''
<h3>The path across the lawn</h3>
<p>In a park there are neatly laid paths, and across the lawn there is a trodden one. The planners thought about where people should walk. The trodden path shows where they walk.</p>
<p>If you ask visitors about it, they say that they use the paths. They are not lying. They have never noticed.</p>
{steps('A day of shadowing', [
    '<b>Before</b>: agree the day with their manager, explain that you are watching the work, not judging the person.',
    '<b>Watch</b>: sit beside them, ask them to work as normal and to think aloud when they can.',
    '<b>Note</b>: write the time, the step, the tool and any workaround. Count the clicks and the copies between screens.',
    '<b>Ask</b>: in quiet moments ask why they did a step that way. Do not suggest fixes yet.',
    '<b>After</b>: read your notes back to them the same day and correct anything you got wrong.'])}
<h3>What you see from the chair beside them</h3>
<p>You sit beside somebody for a morning. After an hour they forget that you are there, and it becomes interesting. They open two windows and look back and forth. They print something out, tick something off, and throw it away. They sigh.</p>
<p>Write down the time, the step, the tool, and what is strange about it. Do not suggest anything. If you say at nine o&rsquo;clock &ldquo;Oh, but you could do that with a shortcut&rdquo;, then from now on they will show you how it ought to be done and no longer how they do it.</p>
{tmpl('shadowing notes', """Shadowing notes: claims team, Monday 9:00 to 13:00 (made up example)
Person: claims handler, 6 years in role. Consent to observe: yes. No screenshots.

Time  | Step                         | Tool             | Workaround or pain
09:05 | Open shared inbox            | Email            | 41 new claims, no owner on Mondays
09:20 | Open scanned PDF form        | PDF viewer       | New layout, fields in a different place
09:22 | Retype 14 fields             | Claims system    | Copies policy number from a sticky note list
09:40 | Check policy is active       | Second system    | Keeps a personal spreadsheet of lapsed policies
...
Counts: 23 claims handled, about 15 minutes each, 9 printouts.
Quotes: "Mondays are lost." "I don't trust the status field."
Questions for the owner: who owns the inbox, why the new form layout, where the lapsed list comes from.""")}
<h3>Reading the notes</h3>
<p>In the example one handles 23 claims in four hours. Fourteen fields are typed in, from a sheet that one could also read by machine. A number comes from a slip of paper on the desk. And there is a private list of policies that have run out, because the system has the old state.</p>
<p>In half a morning two causes have turned up that no one had mentioned in the interview. They were not concealed. They belong to the furniture.</p>
{script('A shadowing moment', [
    ['FDE', 'I saw you paste that number from a list on your desk. Can you tell me about that list?'],
    ['Handler', 'The system shows old policy numbers after a renewal, so I keep my own.'],
    ['FDE', 'When did you last get one wrong?'],
    ['Handler', 'Last Tuesday. The claim bounced and I lost about half an hour fixing it.'],
    ['FDE', 'Thanks. Who else keeps a list like this?'],
    ['Handler', 'All of us, I think.']])}
<p>Look at how short the questions in the conversation are. &ldquo;Can you tell me about that list?&rdquo; &ldquo;When did you last get one wrong?&rdquo; &ldquo;Who else keeps a list like this?&rdquo; The third one is the best. It turns one person&rsquo;s quirk into a problem that the whole department has.</p>
{story('The Parquet viewer built overnight', 'Palantir, told on Latent Space', '<p>Vinoo Ganesh tells Latent Space about a data migration to the Parquet file format that one data quality engineer kept blocking. She checked files by opening CSVs and reading them by eye, and Parquet files could not be opened that way. An FDE sat and watched her work. The team built a simple Parquet viewer overnight, she approved the move, and a job dropped from about 17 hours to about 2.</p>', 'https://latent.space/p/forward-deployed-engineer-best-practices')}
<h3>One night&rsquo;s work</h3>
<p>In this story a whole project was stuck because of one person who was supposedly difficult. She was not difficult. She did her job, and the new thing took away the only means she had for it. Nobody had asked her what she needed. Somebody had to sit beside her in order to see it, and then it took one night.</p>
<p>If somebody is &ldquo;against it&rdquo;, go and sit beside them. In most cases they know something.</p>
''', kw=['shadowing', 'contextual inquiry', 'workaround', 'observation', 'think aloud'])

K.lesson('whys', 'From symptom to root cause', f'''
<h3>The wet floor</h3>
<p>There is a puddle in the hallway. You wipe it up. The next day there is one again. You could buy a better mop.</p>
<p>Or you ask. Why is it wet there? Because it drips from above. Why does it drip? Because the pipe is loose. Why is it loose? Because it vibrates. Why does it vibrate? Because the pump is not standing level. You put a wedge under the pump, and the mop can stay in the cupboard.</p>
{viz('fddiscwhys')}
<h3>Five questions down</h3>
<p>The animation goes down from the symptom. Paying a claim takes nine days. Because it waits in a shared inbox. Because on Mondays nobody is responsible for it. Because sorting is done by hand from scanned pages. Because the system cannot read them. Because nobody has written a program for the new layout.</p>
<p>At the end it is checked whether the last answer is something that a team can change. A step, a rule, a system. Now choose the example &ldquo;Lost orders&rdquo;. The chain ends with &ldquo;The staff are careless&rdquo;, and this is where the check fails. You cannot change a person, and you do not have to. Ask one more time: why do careful people make this mistake? Then you will find a form on which two fields look the same.</p>
{table(['Current state step', 'Who', 'Tool', 'Time', 'Pain'], [
    ['Claim arrives by email as a PDF', 'Customer', 'Email', 'Day 0', 'New form layout since March'],
    ['Claim waits in the shared inbox', 'Nobody', 'Email', 'Up to 3 days', 'No owner on Mondays'],
    ['Handler retypes 14 fields', 'Handler', 'Claims system', '15 minutes', 'Typos in policy numbers'],
    ['Policy check in a second system', 'Handler', 'Policy system', '5 minutes', 'Stale data after renewals'],
    ['Payment approved', 'Team lead', 'Claims system', 'Up to 4 days', 'Batch run twice a week']])}
{note('This is a current state process map written as a table. Draw it with the people who do the work, then mark the waits. In this made up example, the waits cost far more days than any screen.', 'tip')}
<h3>Where the nine days are</h3>
<p>Add up the table. Inbox up to three days. Typing 15 minutes. Checking 5 minutes. Approval up to four days, because it only runs twice a week. The work itself is 20 minutes. All the rest is waiting.</p>
<p>It is like this almost everywhere. If you want to make something faster, do not look for the slow work but for the places where something is lying around. In this example a daily approval run would save more than any artificial intelligence. Say this too, even if it is not your product. Nobody forgets who told them.</p>
{deep('Where the five whys goes wrong', '<p>It finds one chain, but many problems have several causes. Run it from more than one symptom, and from more than one person, then look for causes that appear in several chains. It also depends on honest answers, so run it in a blame free way, about the process and never about a named person. When a chain splits, write both branches down and follow the one with the most cost first.</p>')}
''', kw=['five whys', 'root cause', 'symptom', 'process map', 'current state', 'blameless'])

K.lesson('pain', 'Counting the pain', f'''
<h3>How much does the tap drip</h3>
<p>A tap drips. It is annoying, but a plumber costs 90 euros. You put a measuring jug under it: a litre in an hour. This is 24 a day, almost 9,000 a year, about 40 euros with waste water. Now you can decide. Without the jug you would have gone on being annoyed.</p>
{run('painsum')}
<h3>The calculation line by line</h3>
<p>Retyping: 12 people, 15 minutes, 20 times a week. That is 3,600 minutes, so 60 hours a week, and with 46 working weeks 2,760 hours a year. At 40 an hour it is 110,400.</p>
<p>The slow scanner, about which everybody complained, comes to 368 hours. It was mentioned first in every interview. It is in last place.</p>
<p>This is the reason why one calculates. The loudness of a complaint and its size have little to do with each other. People complain about what is annoying, like the scanner. They hardly complain about what they have got used to, like the typing.</p>
{table(['Kind of pain', 'How to count it', 'Example'], [
    ['Time', 'people &times; minutes &times; times a week &times; weeks', '12 people, 15 minutes, 20 times a week'],
    ['Errors', 'error rate &times; volume &times; cost to fix one', '2 percent of 1,000 claims at 50 each'],
    ['Delay', 'days waiting &times; cost per day of delay', 'Late fees, lost customers'],
    ['Risk', 'chance of a bad event &times; its cost', 'A fine for a missed deadline'],
    ['Morale', 'staff turnover, overtime hours', 'Two people left the team this year']])}
<h3>Guessing, timing, glancing</h3>
<p>But where do the 15 minutes come from? If you ask, you get a guess, and it is usually too high for unpleasant things. If you stand beside somebody with a stopwatch, they work differently.</p>
{deep('Measuring the baseline with work sampling', '<p>Asking people how long a task takes gives a guess. Timing every task with a stopwatch, called a time and motion study, is accurate but slow and makes people nervous. Work sampling sits in between. With the team’s agreement, you glance at the work at random moments over a week or two and write down what each person is doing at that moment. If 120 of 400 glances show someone retyping forms, about 30 percent of the team’s time goes on retyping. The margin of error for a share p from n glances is about 1.96 &times; the square root of p(1 &minus; p) / n, so 400 glances give a share within about 4.5 points either way. Count tasks, never named people, and share the method before you start.</p>')}
{run('worksample')}
<h3>Looking at 400 moments</h3>
<p>The program glances at the team 400 times at random moments. In 33.5 percent of cases somebody was typing something in. The error is plus or minus 4.6 points, so the true share is somewhere between 29 and 38 percent. In the program the truth is known, it was 30, so it fits.</p>
<p>33.5 percent of 450 working hours a week are 151 hours. You can check the error as well: 0.335 times 0.665 is 0.223, divided by 400 is 0.000557, the square root is 0.0236, times 1.96 is 0.046.</p>
<p>If you want to halve the error, you need four times as many glances, not twice as many. So 400 are a good compromise.</p>
{note('This baseline is the before number. The business case in the next chapter and the value report after go live both compare against it. Without it, nobody can show at renewal what the work changed.', 'warn')}
{note('Ask the customer for their own cost per hour and their own volumes. Use your guesses only to start the talk, and label them as guesses in your notes.', 'tip')}
{see('manual-testing', 'sdlc', 'The software development life cycle', 'Where requirements gathering sits in the life cycle and why errors found there are the cheapest to fix.')}
''', kw=['quantify pain', 'baseline', 'hours lost', 'cost of delay', 'error cost', 'work sampling', 'time and motion'])

K.lesson('synth', 'From notes to a discovery readout', f'''
<h3>Sorting the box of photographs</h3>
<p>After a holiday there are 900 photos. They are not a story. You go through them, make heaps, take the best three from each, and then there is an album that somebody would like to look at.</p>
<p>After five interviews and a day of watching you have 30 pages of notes. They are the 900 photos.</p>
{run('tagger')}
<h3>Labels on every line</h3>
<p>The program goes through the notes line by line and attaches labels: pain, workaround, number, quotation. &ldquo;Carla likes the new logo&rdquo; gets none, it is noise. The hours are added up, 3 from Anna, 2 from Ben, 1 for the scanner, 6 a week.</p>
<p>You can do this with a highlighter too. The point is that you go through each line and are not guided by what has stayed in your memory. What stays is what was said last and what was told in an amusing way.</p>
{ts('tag_notes.ts', TAGGER_TS, {2: 'Words that signal a pain in the notes.', 11: 'Look at the notes one line at a time.', 16: 'Find every number of hours a week on the line.', 21: 'A double quote means the line holds a direct quote.', 24: 'Prints 5: two lines carry a number of hours a week.'})}
<p>The second version has one line fewer and arrives at 5. It leaves out the scanner&rsquo;s line. So check with each such total which lines are in it.</p>
<h3>How many people said it</h3>
<p>Beside each finding write how many of how many. &ldquo;5 of 6&rdquo; is something different from &ldquo;somebody said&rdquo;. If only one person mentioned something, it can still be important, but then it is a question and not a finding.</p>
{tmpl('discovery readout', """Discovery readout: claims team (made up example)
Date: week 1. Interviews: 5 handlers, 1 team lead. Shadowing: 1 day.

What we heard
1. Claims wait up to 3 days in a shared inbox with no Monday owner. (5 of 6 people)
2. New PDF forms are retyped by hand, about 15 minutes each. (6 of 6)
3. Policy numbers go stale after renewals, handlers keep private lists. (4 of 6)

What it costs (customer's own numbers)
About 2,760 hours a year of retyping and about 6 days of waiting per claim.

Likely root causes
No inbox owner. No parser for the new form layout. Renewals not synced to the claims system.

Suggested first problem
Read the new PDF form and fill the claim fields, with a human check.

Not yet known
Who owns the policy system data. Whether forms may leave the network.""")}
<h3>Reading it back</h3>
<p>The report has one page, and the last part is the most honest: what we do not know yet. Many people leave it out so as not to look badly prepared. In fact it is what builds trust, because everybody in the room knows anyway that you have only been there for a week.</p>
<p>Read it out, and then ask: &ldquo;What is wrong here?&rdquo; Not &ldquo;Do you agree?&rdquo;. To the first question people answer.</p>
<h3>What two weeks of asking are worth</h3>
<p>Suppose the development of a solution costs four people three months, 240,000 euros. Out of ten projects that begin at once with what was ordered, let us say four build the wrong thing. That is 96,000 euros lost on average.</p>
<p>Two weeks of discovery with two people cost about 20,000. If afterwards only one in ten builds the wrong thing, the loss falls to 24,000. Together 44,000 against 96,000. And this does not yet include that the right solution comes three months earlier in three of the cases.</p>
<p>The numbers are only estimates. But they would have to be wildly wrong for asking not to be worthwhile.</p>
<h3>A second example: the lost property of the ferries in Tromsø</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Aleksander Nilsen, an FDE at a company for image recognition, was sent to a shipping company in Tromsø in the north of Norway. The order: a system that recognises lost property in photos. Passengers forget 11,000 things a year on 14 ships, and only 2,900 get back to their owners.</p>
<p>The head of customer service already knew what she wanted. &ldquo;You take a picture of the glove, and it finds the glove in the list.&rdquo; Aleksander asked when somebody had last called about a glove. She looked it up. The day before, at ten past nine. And what had happened then? She did not know. &ldquo;That&rsquo;s done by Solveig.&rdquo;</p>
<p>Solveig sat in a room behind the ticket office with 600 things on shelves. Aleksander asked whether he could sit there for a day. By noon he had written down: 31 calls, 4 of them successful. With 19 of the other 27 the thing was simply not there yet. It was still on the ship.</p>
<p>He asked why. The crew collects things in a crate and hands it over when the ship is in the home port. Why only there? Because there is no space at the other piers. Why is that a problem? Because some ships only come home after eleven days. By then the people had phoned twice, been told no both times, and given up.</p>
<p>He counted it. On average 6.5 days from finding to the shelf. Most people call within two days. Recognising the glove was not the difficulty. Solveig recognised it by looking.</p>
<p>In the readout there were three sentences. The things are found, but nobody knows it before they are here. If the crew takes a photo when finding something, Solveig knows on the same evening. For this one needs a phone and a list, and the recognition of images only later, if at all.</p>
<p>The head of customer service was disappointed at first. Then she asked whether this was really all. They tried it on two ships. The crew took a photo and typed a word. When somebody called, Solveig could say: &ldquo;Yes, a grey glove, it is on the Lyngen, on Thursday you can pick it up in Skjervøy.&rdquo; Out of 100 calls 71 were successful after that, not 13.</p>
<p>A year later they did use the image recognition as well. It writes the word below the photo by itself, &ldquo;glove, grey, left&rdquo;. It saves the crew eight seconds for each find. This was worth it by then, because everybody was using the list.</p>
<h3>A wrong belief: the customer knows what they need</h3>
<p>&ldquo;We only build what is ordered.&rdquo; It sounds modest and respectful. The customer is paying after all, so they will know.</p>
<p>They do know, but they know something else. They know better than you where it hurts, since when, and what has already been tried. They do not know what is possible, and usually they have not looked at the next room for a long time, because one gets used to it.</p>
<p>The reverse is just as wrong: &ldquo;The customer has no idea.&rdquo; They have one, and it is in the everyday work of the people, and not in the order. You get at it by sitting beside them and asking about yesterday.</p>
{ladder(
    '<p>Ask people what happened last time, not what they would like.</p>',
    '<p>Run interviews and a shadowing day, then map the current process and count the pain.</p>',
    '<p>Find root causes across several chains and write a readout the customer agrees with.</p>',
    '<p>Lead discovery across a whole company, pick the problem with the best value and data, and set the baseline for the business case.</p>')}
{grow('Rewrite three weak questions with the Mom Test.', 'Run one interview and one shadowing session, then tag and count your notes.', 'Run discovery for a team you do not know and present the readout to their manager.')}
{lab('Discover a process near you', 'Pick a process you see every week, such as booking a room at school or claiming expenses at work. Interview two people with past behaviour questions only. Shadow one of them once. Tag your notes with the tagger program, run the five whys on the biggest pain, and write a one page readout using the template above.')}
{see('manual-testing', 'agile-devops', 'Agile and DevOps', 'How discovery findings feed the first backlog and short build cycles.')}
{see('fde', 'fd-sysmap', 'Mapping the customer\u2019s systems and data', 'The next chapter: after the people and the process, map the systems and the data behind them.')}
''', kw=['synthesis', 'affinity map', 'themes', 'discovery readout', 'tagging notes'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>Ask before you build. Ask about what was, and not about what would be. Write down the wish and keep asking until you get to the result. Sit beside somebody for a day. Go down from the symptom until you find something that can be changed. Count, since the loudest is rarely the biggest. And read it back, with what you do not know.</p>
<p>Something for today: ask somebody about a thing that annoys them regularly. Use only questions about the past, and count how often you nearly make a suggestion.</p>
{recap([
    '<b>Discovery first</b>: find the real problem and its cost before writing code.',
    '<b>The Mom Test</b>: ask about past behaviour, never about the future or your idea.',
    '<b>Ask vs need</b>: write down the ask, then find the job to be done behind it.',
    '<b>Shadowing</b>: watch real work for a day to find the workarounds nobody mentions.',
    '<b>Five whys</b>: keep asking until the root cause is a step, rule or system, never a person.',
    '<b>Count it</b>: people, minutes, times a week and cost per hour give hours and money a year.',
    '<b>Call hygiene</b>: agenda a day ahead, a timebox, a recap within 24 hours and a pre-flight list in week one.',
    '<b>Baseline</b>: measure the before number with work sampling so the value can be shown later.'],
    'Discovery and scoping 2.2: mapping the customer\u2019s systems and data.')}
{files('Two tasks: grade an interview question, and turn one pain into hours a year.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is the main goal of discovery?', ['Write code fast', 'Find the real problem and what it costs before building', 'Sell more licences', 'Choose a cloud'], 1, 'Before the build.', 'Discovery finds the pain worth fixing.')
K.quiz('e', 'Which question passes the Mom Test?', ['Would you use this app?', 'Do you like my idea?', 'Tell me about the last time a claim was late.', 'How much would you pay?'], 2, 'Something that already happened.', 'Past behaviour is evidence.')
K.quiz('e', 'What does shadowing mean?', ['Following a user\u2019s social media', 'Sitting with a user and watching real work, with their permission', 'Copying their files', 'Running a survey'], 1, 'Watch the work.', 'Shadowing shows what people do, not what they remember.')
K.quiz('m', 'A manager asks for a faster screen. What should you write down?', ['Nothing, just build it', 'The ask word for word, then the need behind it', 'Only the need', 'The price'], 1, 'Keep both.', 'The ask is a guess at a solution, the need is the job.')
K.quiz('m', 'Your five whys chain ends with: staff are careless. What next?', ['Train the staff harder', 'Ask why careful people still make that mistake', 'Stop there', 'Blame the manager'], 1, 'A person is not a root cause.', 'Look for the step or rule that lets the mistake happen.')
K.quiz('m', '12 people lose 10 minutes, 6 times a week, for 50 weeks. How many hours a year?', ['600', '720', '6,000', '60'], 0, 'Multiply, then divide by 60.', '12 &times; 10 &times; 6 &times; 50 = 36,000 minutes, which is 600 hours.')
K.quiz('m', 'Why did the McDonald\u2019s drive through voice test matter for discovery?', ['It shows real world noise and edge cases beat a quiet demo', 'It proves AI cannot take orders', 'It was a security breach', 'It was about pricing'], 0, 'Real lanes.', 'Field conditions differ from the demo room.')
K.quiz('h', 'Which note is the strongest evidence?', ['"This would be great."', '"I spent 3 hours last Monday retyping forms."', '"We should build AI."', '"I might use it."'], 1, 'Specific and past.', 'A number about a real event can be checked and counted.')
K.quiz('h', 'In the Parquet story, what unblocked the migration?', ['A memo from the CEO', 'Watching the engineer\u2019s real work and building a viewer for her check', 'Dropping Parquet', 'A training course'], 1, 'Observe first.', 'Her blocker was a real workflow need, so a small tool removed it.')
K.quiz('h', 'Which item should NOT go in your discovery notes?', ['Counts of claims per day', 'A direct quote with consent', 'A copy of a real customer\u2019s claim with their name', 'The tools used at each step'], 2, 'Personal data.', 'Describe the data, never copy real personal records into notes.')
K.quiz('e', 'When should the written recap of a discovery call reach the customer?', ['Within 24 hours', 'At the end of the project', 'Only if they ask', 'Never, the call is enough'], 0, 'While memories are fresh.', 'A recap within a day lets the customer correct you early and fixes owners and dates.')
K.quiz('m', 'Why send a technical pre-flight questionnaire in week one?', ['To look busy', 'Identity, network, residency and review answers take weeks, so asking early keeps them off the critical path', 'To replace interviews', 'To choose the model'], 1, 'Slow answers.', 'Each gate later in the course starts with a question you can ask on day one.')
K.quiz('h', 'Work sampling counts 90 of 300 glances on retyping. What share of time is that, and what is the main limit?', ['30 percent, with a margin of error that shrinks as glances grow', '90 percent, exact', '3 percent', '30 percent, exact'], 0, 'A sample estimate.', 'The share is 0.3. The margin is about 1.96 &times; the square root of 0.3 &times; 0.7 / 300, about 5 points.')
K.quiz('x', 'Interview: a customer says they want a chatbot. How do you start?', ['Pick a model and build a demo', 'Ask about the last times people needed answers, what it cost and what they did, then find the job before choosing any solution', 'Send a price quote', 'Ask if they like chatbots'], 1, 'Discovery before solution.', 'Interviewers look for a clear method: past behaviour, the job, and the cost.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', '6 handlers each retype forms for 2 hours a week. How many hours a week is lost?', '12', 'People times hours.', ['People: 6.', 'Hours each: 2.', eq('6 &times; 2 = 12 hours a week')], check=12)
K.calc('e', 'Of 5 interview questions, 2 ask about the past. What percent pass the Mom Test?', '40', 'Part over whole.', ['2 out of 5.', '2 / 5 = 0.4.', eq('40 percent')], check=40)
K.calc('m', '12 people lose 15 minutes, 20 times a week, for 46 weeks. How many hours a year?', '2760', 'Multiply, then divide by 60.', ['12 &times; 15 = 180 minutes per round.', '180 &times; 20 &times; 46 = 165,600 minutes.', eq('165,600 / 60 = 2,760 hours')], check=2760)
K.calc('m', 'Those 2,760 hours cost 40 an hour. What is the yearly cost?', '110400', 'Hours times rate.', ['Hours: 2,760.', 'Rate: 40.', eq('2,760 &times; 40 = 110,400 a year')], check=110400)
K.calc('h', '1,000 claims a month, 2 percent are paid wrong and each costs 50 to fix. What is the yearly error cost?', '12000', 'Errors a month first.', ['1,000 &times; 0.02 = 20 wrong claims a month.', '20 &times; 50 = 1,000 a month.', eq('1,000 &times; 12 = 12,000 a year')], check=12000)
K.calc('h', 'A claim takes 9 days now. Waiting in the inbox is 3 days and the payment batch 4 days. If both waits are removed, how many days remain?', '2', 'Subtract the waits.', ['Waits: 3 + 4 = 7 days.', '9 &minus; 7.', eq('2 days')], check=2)

K.calc('h', 'Work sampling finds 120 of 400 glances on retyping forms. The team works 450 hours a week. About how many hours a week go on retyping?', '135', 'Share first, then hours.', ['Share = 120 / 400 = 0.30.', 'Hours = 0.30 &times; 450.', eq('135 hours a week')], check=135)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('grade', 'e', 'Grade an interview question',
         '<p>Write <code>grade(question)</code>. Lower case the question. Return <code>"opinion"</code> if it contains <code>"do you like"</code> or <code>"do you think"</code>. Else return <code>"future"</code> if it contains <code>"would you"</code> or <code>"will you"</code>. Else return <code>"past"</code> if it contains <code>"last time"</code> or <code>"walk me through"</code>. Otherwise return <code>"unclear"</code>.</p>',
         '''
def grade(question):
    # your code here
    pass
''', [('grade("Do you like it?")', 'opinion'), ('grade("Would you use this?")', 'future'), ('grade("Tell me about the last time it broke.")', 'past'), ('grade("Walk me through Monday.")', 'past'), ('grade("Is it blue?")', 'unclear'), ('grade("Do you think you would use it?")', 'opinion')],
         '''
def grade(question):
    q = question.lower()
    if "do you like" in q or "do you think" in q:
        return "opinion"
    if "would you" in q or "will you" in q:
        return "future"
    if "last time" in q or "walk me through" in q:
        return "past"
    return "unclear"
''', 'Check opinion first, because an opinion question may also contain would you.', '<p>A team that grades its own questions before an interview gets facts instead of compliments.</p>')
K.assign('yearly', 'm', 'Hours lost a year',
         '<p>Write <code>yearly(people, minutes, per_week, weeks)</code> that returns the hours lost in a year, rounded to a whole number with <code>round()</code>. Then write <code>top(pains)</code>, where pains is a list of <code>(name, people, minutes, per_week)</code> tuples, that returns the name with the most hours in a 46 week year.</p>',
         '''
def yearly(people, minutes, per_week, weeks):
    # your code here
    pass

def top(pains):
    # your code here
    pass
''', [('yearly(12, 15, 20, 46)', 2760), ('yearly(1, 60, 1, 50)', 50), ('yearly(3, 10, 4, 46)', 92), ('top([("retype", 12, 15, 20), ("chase", 12, 10, 8)])', 'retype'), ('top([("a", 1, 5, 5), ("b", 2, 30, 10)])', 'b')],
         '''
def yearly(people, minutes, per_week, weeks):
    return round(people * minutes * per_week * weeks / 60)

def top(pains):
    best = max(pains, key=lambda p: yearly(p[1], p[2], p[3], 46))
    return best[0]
''', 'Multiply everything, then divide by 60 for hours.', '<p>Ranking pains by hours lost tells the customer where to start.</p>')

K.must('Discovery first', 'Find the real problem, the people who feel it and its cost before any code.')
K.must('The Mom Test', 'Ask about past behaviour. Future guesses and opinions about your idea are not evidence.')
K.must('Ask vs need', 'Write the ask word for word, then find the job to be done and a result you can measure.')
K.must('Five whys', 'Ask why until the answer is a step, rule or system the team can change, never a person.')
K.must('Count the pain', 'People times minutes times frequency times weeks, divided by 60, gives hours a year. That is the baseline.')

T = K.topic(
    slug='fd-discover', topic='fd-discover', step=(1, 'Find the real problem', 'fd-d1', 'Discovery and shadowing, mapping systems and data, and choosing a use case worth doing.', 'Beginner'),
    title='Customer discovery and shadowing', short='Discovery and shadowing', badge='2.1', minutes=50,
    lead='Interviews and shadowing that uncover the real workflow and the real pain, not just the requested feature: the Mom Test, jobs to be done, a day beside a user, the five whys, counting the cost and a readout the customer agrees with.',
    desc='customer discovery, Mom Test, discovery question bank, discovery call agenda, recap email, technical pre-flight questionnaire, jobs to be done, shadowing, five whys, root cause, process map, work sampling, baseline, FDE',
    summary='Interviews and shadowing that uncover the real workflow and pain, not the requested feature.',
    keywords=['discovery', 'Mom Test', 'shadowing', 'five whys', 'jobs to be done'],
    recap='<p>Ask about what already happened, watch the real work, find the root cause and count what it costs.</p>',
    added='2026-12-19')
