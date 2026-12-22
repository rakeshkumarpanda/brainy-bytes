# Discovery and scoping 2.1: customer discovery and shadowing. Checked against The Pragmatic Engineer, "Forward
# deployed engineers" (the OpenAI section: scoping days onsite, John Deere), NBC News and Fortune on the end of the
# McDonald's and IBM drive-thru test (June 2024), Latent Space "Forward deployed engineer best practices" (the Parquet
# viewer story), Rob Fitzpatrick's The Mom Test and the five whys method from the Toyota Production System.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, lab, story, field, script, tmpl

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
{talk('When you feel ill, a good doctor does not hand you the medicine you ask for. The doctor asks where it hurts, since when, and what you did yesterday, and only then decides. Discovery is the doctor\u2019s questions for a software project. A customer often asks for a thing, such as a faster screen or a chatbot. Your job is to find out what is really going wrong, for whom, how often and what it costs, before you write a line of code. Most failed projects built the thing that was asked for, and it did not fix the real problem.')}
{wwh('Discovery is the first part of an engagement, where you interview and watch the people who do the work, map how the work really happens, and find the pain that is worth fixing.',
     'Customers describe solutions, not problems. Demos run in quiet rooms with clean data, real work does not. If you skip discovery you build the wrong thing, or the right thing that breaks on day one.',
     'Interview users about what they did, not what they would do. Sit with them for a day. Draw the current process. Ask why until you reach a root cause. Count the pain in hours, money and errors. Write it up and agree it with the customer.')}
{story('A drive through test that met real lanes', 'June 2024', '<p>McDonald\u2019s tested IBM\u2019s AI voice ordering in more than 100 US drive through restaurants. In June 2024 it said the test would end. Videos of wrong orders had spread online. Real lanes have engine noise, wind, accents and people who change their minds. A test in a quiet room does not show that. Field discovery does.</p>', 'https://www.nbcnews.com/business/business-news/mcdonalds-end-ai-drive-test-ibm-rcna157603')}
{story('Visiting the farms first', '2025', '<p>The Pragmatic Engineer describes how OpenAI\u2019s FDE team worked with John Deere to replace manual calls to farmers with personalised weed control advice. The team visited farms before building, and the growing season set a deadline nobody could move. OpenAI\u2019s first phase, scoping, is days onsite mapping processes, then a prototype on synthetic data.</p>', 'https://newsletter.pragmaticengineer.com/i/170794709/3-the-fde-role-at-openai')}
{scene('the faster screen', '<p>A made up insurer asks for a faster claims screen because claims take 9 days to pay. An FDE spends two days with the claims team. The screen loads in two seconds. The days are lost because claims wait in a shared inbox that nobody owns on Mondays, and new PDF forms must be retyped by hand. A faster screen would have saved seconds. Fixing the inbox and the forms saves days.</p>')}
''', kw=['discovery', 'customer discovery', 'requested feature', 'real problem', 'scoping phase'])

K.lesson('mom', 'Asking questions people cannot be polite about', f'''
{talk('If you show your mum a drawing and ask if she likes it, she will say yes. She loves you. Customers are the same. If you ask, would you use a tool that does this, most people say yes to be kind, and then never use it. Rob Fitzpatrick wrote a short book about this called The Mom Test. The rule is simple. Ask about things that already happened in their life, not about your idea and not about the future. When did this last go wrong? What did you do? How long did it take? Facts about last week are hard to fake. Promises about next year are easy.')}
{table(['Weak question', 'Why it misleads', 'Better question'], [
    ['Would you use a tool that reads claim forms?', 'A future guess. Saying yes is free.', 'Tell me about the last claim form you typed in.'],
    ['Do you like this idea?', 'An opinion. People are polite.', 'What did you try last time this went wrong?'],
    ['How much would you pay for this?', 'A future guess about money.', 'What does this problem cost you today? Have you paid to fix it before?'],
    ['Is it a problem for you?', 'Leads the person to say yes.', 'Walk me through yesterday. Where did the time go?'],
    ['Would a dashboard help?', 'Names your solution for them.', 'How do you find out today that something is late?']])}
{viz('fddiscmom')}
{run('momq')}
{steps('Running a 30 minute discovery interview', [
    '<b>Open</b>: say who you are, that you are here to learn how the work is done, and that there are no wrong answers.',
    '<b>Anchor</b>: ask them to walk you through the last time they did the task, step by step.',
    '<b>Dig</b>: at each step ask how long it took, what went wrong, and what they did about it.',
    '<b>Count</b>: ask how often it happens and who else does it.',
    '<b>Close</b>: ask what you should have asked, and who else you should talk to. Ask for an example file or screen you may look at.'])}
{note('Ask for permission before you record or take screenshots, and never copy real customer data to your own laptop. Discovery notes should hold descriptions and counts, not personal records.', 'warn')}
''', kw=['Mom Test', 'interview questions', 'past behaviour', 'opinion', 'leading question', 'future guess'])

K.lesson('jtbd', 'Asks, needs and the job to be done', f'''
{talk('People do not want a drill, they want a hole in the wall, and really they want a shelf so their books stop sitting on the floor. This is the idea of the job to be done. A customer hires a product to make progress on some job in their life. When a customer asks for a feature, write it down, then ask what job it would do for them and what they do today instead. The ask is their guess at a solution. The need is the job. Often the best answer is not the feature they asked for.')}
{versus('The ask and the need', ['', 'What they ask for', 'What they need'], [
    ['Claims manager', 'A faster claims screen', 'Claims paid in 3 days instead of 9'],
    ['Sales director', 'An AI chatbot on the website', 'Fewer hours spent answering the same 20 questions'],
    ['Plant engineer', 'A dashboard of every sensor', 'An alert before a pump fails'],
    ['Lawyer', 'Search across every contract', 'Find the one change of control clause before a deal closes']],
    'Write down the ask word for word, then keep asking until you can say the need as a result the customer can measure.')}
{table(['Job story part', 'Question to ask', 'Example answer'], [
    ['When', 'What situation starts the job?', 'When a claim arrives as a scanned PDF'],
    ['I want to', 'What are you trying to get done?', 'Get the claim checked and paid'],
    ['So I can', 'Why does that matter to you?', 'Keep the customer and meet the 5 day promise'],
    ['Today I', 'What do you do right now?', 'Retype it into the old system by hand']])}
{field('asks and needs', [
    ['The sponsor asks for a chatbot because a competitor has one', 'Ask what result the board wants, then find the task the chatbot would take off people'],
    ['Two teams ask for opposite features', 'Find the job both teams share, then agree one success measure with the owner'],
    ['A user asks for an export to Excel', 'Ask what they do in Excel next. That next step is often the real job'],
    ['Everyone agrees with the first idea in the room', 'Write it down as a guess and test it in the next three interviews']])}
{see('genai', 'ga-cases', 'Generative AI use cases', 'Real company use cases of generative AI, useful for spotting the job behind a request.')}
''', kw=['jobs to be done', 'job story', 'ask vs need', 'feature request', 'outcome'])

K.lesson('shadow', 'Shadowing a user for a day', f'''
{talk('Interviews tell you what people remember. Shadowing shows you what they really do. You sit next to one person for a morning or a whole day and watch them work, with their permission. You notice the sticky note on the screen with a password reminder, the second spreadsheet they keep because the system is wrong, and the three times they walk to the printer. Nobody mentions these in an interview because they stopped seeing them years ago. Those small workarounds are where software can help most.')}
{steps('A day of shadowing', [
    '<b>Before</b>: agree the day with their manager, explain that you are watching the work, not judging the person.',
    '<b>Watch</b>: sit beside them, ask them to work as normal and to think aloud when they can.',
    '<b>Note</b>: write the time, the step, the tool and any workaround. Count the clicks and the copies between screens.',
    '<b>Ask</b>: in quiet moments ask why they did a step that way. Do not suggest fixes yet.',
    '<b>After</b>: read your notes back to them the same day and correct anything you got wrong.'])}
{story('The Parquet viewer built overnight', 'Palantir, told on Latent Space', '<p>Vinoo Ganesh tells Latent Space about a data migration to the Parquet file format that one data quality engineer kept blocking. She checked files by opening CSVs and reading them by eye, and Parquet files could not be opened that way. An FDE sat and watched her work. The team built a simple Parquet viewer overnight, she approved the move, and a job dropped from about 17 hours to about 2.</p>', 'https://latent.space/p/forward-deployed-engineer-best-practices')}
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
{script('A shadowing moment', [
    ['FDE', 'I saw you paste that number from a list on your desk. Can you tell me about that list?'],
    ['Handler', 'The system shows old policy numbers after a renewal, so I keep my own.'],
    ['FDE', 'When did you last get one wrong?'],
    ['Handler', 'Last Tuesday. The claim bounced and I lost about half an hour fixing it.'],
    ['FDE', 'Thanks. Who else keeps a list like this?'],
    ['Handler', 'All of us, I think.']])}
''', kw=['shadowing', 'contextual inquiry', 'workaround', 'observation', 'think aloud'])

K.lesson('whys', 'From symptom to root cause', f'''
{talk('A symptom is what hurts. A root cause is why it hurts. The five whys is a simple tool from Toyota\u2019s factories. You take the symptom and ask why it happens. Then you ask why again about that answer, and keep going, usually three to five times, until you reach something a team can change. A good root cause is a step, a rule or a system, never a person to blame. If your chain ends with staff are careless, you stopped too early. Ask why careful people still make that mistake.')}
{viz('fddiscwhys')}
{table(['Current state step', 'Who', 'Tool', 'Time', 'Pain'], [
    ['Claim arrives by email as a PDF', 'Customer', 'Email', 'Day 0', 'New form layout since March'],
    ['Claim waits in the shared inbox', 'Nobody', 'Email', 'Up to 3 days', 'No owner on Mondays'],
    ['Handler retypes 14 fields', 'Handler', 'Claims system', '15 minutes', 'Typos in policy numbers'],
    ['Policy check in a second system', 'Handler', 'Policy system', '5 minutes', 'Stale data after renewals'],
    ['Payment approved', 'Team lead', 'Claims system', 'Up to 4 days', 'Batch run twice a week']])}
{note('This is a current state process map written as a table. Draw it with the people who do the work, then mark the waits. In this made up example, the waits cost far more days than any screen.', 'tip')}
{deep('Where the five whys goes wrong', '<p>It finds one chain, but many problems have several causes. Run it from more than one symptom, and from more than one person, then look for causes that appear in several chains. It also depends on honest answers, so run it in a blame free way, about the process and never about a named person. When a chain splits, write both branches down and follow the one with the most cost first.</p>')}
''', kw=['five whys', 'root cause', 'symptom', 'process map', 'current state', 'blameless'])

K.lesson('pain', 'Counting the pain', f'''
{talk('A pain you cannot count is hard to fund. Turn every pain you hear into numbers. How many people feel it, how many minutes each time, how many times a week, and what an hour of their time costs. Multiply and you get hours and money a year. You also count errors, such as claims paid wrong, and delays, such as days a customer waits. These numbers let the customer choose which problem to fix first, and later they become the baseline you measure your work against.')}
{run('painsum')}
{table(['Kind of pain', 'How to count it', 'Example'], [
    ['Time', 'people &times; minutes &times; times a week &times; weeks', '12 people, 15 minutes, 20 times a week'],
    ['Errors', 'error rate &times; volume &times; cost to fix one', '2 percent of 1,000 claims at 50 each'],
    ['Delay', 'days waiting &times; cost per day of delay', 'Late fees, lost customers'],
    ['Risk', 'chance of a bad event &times; its cost', 'A fine for a missed deadline'],
    ['Morale', 'staff turnover, overtime hours', 'Two people left the team this year']])}
{note('Ask the customer for their own cost per hour and their own volumes. Use your guesses only to start the talk, and label them as guesses in your notes.', 'tip')}
{see('manual-testing', 'sdlc', 'The software development life cycle', 'Where requirements gathering sits in the life cycle and why errors found there are the cheapest to fix.')}
''', kw=['quantify pain', 'baseline', 'hours lost', 'cost of delay', 'error cost'])

K.lesson('synth', 'From notes to a discovery readout', f'''
{talk('After five interviews and a day of shadowing you have pages of notes. Synthesis is turning those notes into a few clear findings. You tag every line: is it a pain, a workaround, a number or a quote? You group the tags into themes. You keep the themes that many people mentioned and that cost the most. Then you write a short readout for the customer: what we heard, what it costs, what we think the root causes are, and which problem we suggest fixing first. You read it back to them so they can correct you before anyone builds anything.')}
{run('tagger')}
{ts('tag_notes.ts', TAGGER_TS, {2: 'Words that signal a pain in the notes.', 11: 'Look at the notes one line at a time.', 16: 'Find every number of hours a week on the line.', 21: 'A double quote means the line holds a direct quote.', 24: 'Prints 5: two lines carry a number of hours a week.'})}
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
{recap([
    '<b>Discovery first</b>: find the real problem and its cost before writing code.',
    '<b>The Mom Test</b>: ask about past behaviour, never about the future or your idea.',
    '<b>Ask vs need</b>: write down the ask, then find the job to be done behind it.',
    '<b>Shadowing</b>: watch real work for a day to find the workarounds nobody mentions.',
    '<b>Five whys</b>: keep asking until the root cause is a step, rule or system, never a person.',
    '<b>Count it</b>: people, minutes, times a week and cost per hour give hours and money a year.'],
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
K.quiz('x', 'Interview: a customer says they want a chatbot. How do you start?', ['Pick a model and build a demo', 'Ask about the last times people needed answers, what it cost and what they did, then find the job before choosing any solution', 'Send a price quote', 'Ask if they like chatbots'], 1, 'Discovery before solution.', 'Interviewers look for a clear method: past behaviour, the job, and the cost.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', '6 handlers each retype forms for 2 hours a week. How many hours a week is lost?', '12', 'People times hours.', ['People: 6.', 'Hours each: 2.', eq('6 &times; 2 = 12 hours a week')], check=12)
K.calc('e', 'Of 5 interview questions, 2 ask about the past. What percent pass the Mom Test?', '40', 'Part over whole.', ['2 out of 5.', '2 / 5 = 0.4.', eq('40 percent')], check=40)
K.calc('m', '12 people lose 15 minutes, 20 times a week, for 46 weeks. How many hours a year?', '2760', 'Multiply, then divide by 60.', ['12 &times; 15 = 180 minutes per round.', '180 &times; 20 &times; 46 = 165,600 minutes.', eq('165,600 / 60 = 2,760 hours')], check=2760)
K.calc('m', 'Those 2,760 hours cost 40 an hour. What is the yearly cost?', '110400', 'Hours times rate.', ['Hours: 2,760.', 'Rate: 40.', eq('2,760 &times; 40 = 110,400 a year')], check=110400)
K.calc('h', '1,000 claims a month, 2 percent are paid wrong and each costs 50 to fix. What is the yearly error cost?', '12000', 'Errors a month first.', ['1,000 &times; 0.02 = 20 wrong claims a month.', '20 &times; 50 = 1,000 a month.', eq('1,000 &times; 12 = 12,000 a year')], check=12000)
K.calc('h', 'A claim takes 9 days now. Waiting in the inbox is 3 days and the payment batch 4 days. If both waits are removed, how many days remain?', '2', 'Subtract the waits.', ['Waits: 3 + 4 = 7 days.', '9 &minus; 7.', eq('2 days')], check=2)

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
    desc='customer discovery, Mom Test, jobs to be done, shadowing, contextual inquiry, five whys, root cause, process map, quantify pain, interview synthesis, FDE',
    summary='Interviews and shadowing that uncover the real workflow and pain, not the requested feature.',
    keywords=['discovery', 'Mom Test', 'shadowing', 'five whys', 'jobs to be done'],
    recap='<p>Ask about what already happened, watch the real work, find the root cause and count what it costs.</p>',
    added='2026-12-19')
