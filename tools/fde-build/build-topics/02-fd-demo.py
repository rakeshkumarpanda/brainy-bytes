# Build and prove 3.2: demos that land. Checked against The Pragmatic Engineer on the FDE role at OpenAI (the
# scoping, validation and delivery phases, and the call centre voice customer, 2025), and the job post count in the
# course market notes (demos and POCs named in 3 of 12 FDE postings: Palantir deployment strategist, Salesforce and
# OpenAI\u2019s process, December 2026).
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, cfg, lab, story, field, script, tmpl

chapter('fd-demo')
K = Kit()

K.code('demoseed', r'''
# Seed and reset a demo database, and prove it is back in the known good state before every run
import sqlite3, hashlib

GOLDEN = [(1, "motor", 12, "open"), (2, "home", 40, "open"), (3, "motor", 3, "closed"), (4, "travel", 25, "open")]

def reset(db):
    db.execute("DROP TABLE IF EXISTS claims")
    db.execute("CREATE TABLE claims (id INTEGER PRIMARY KEY, team TEXT, days_open INTEGER, status TEXT)")
    db.executemany("INSERT INTO claims VALUES (?, ?, ?, ?)", GOLDEN)
    db.commit()

def fingerprint(db):
    rows = db.execute("SELECT * FROM claims ORDER BY id").fetchall()
    return hashlib.sha256(repr(rows).encode()).hexdigest()[:12]

db = sqlite3.connect(":memory:")
reset(db)
known = fingerprint(db)
print("known good state:", known)

# a rehearsal closes a claim, which changes the data the next run will show
db.execute("UPDATE claims SET status = 'closed' WHERE id = 2")
print("after rehearsal: ", fingerprint(db), "-> differs:", fingerprint(db) != known)

reset(db)
print("after reset:     ", fingerprint(db), "-> ready:", fingerprint(db) == known)
''')

K.code('preflight', r'''
# A demo preflight checker. Each check looks at the laptop and returns pass or the fix to make.
laptop = {"seed": True, "cache": False, "screen_width": 1024, "video": True,
          "notifications": True, "model_ok": True, "data_ok": True}

CHECKS = [
    ("Demo data seeded", lambda l: l["seed"], "run reset_demo.py"),
    ("Offline answers cached", lambda l: l["cache"], "run the warm up script on a good network"),
    ("Page fits the projector", lambda l: l["screen_width"] >= 1280, "zoom to 80 percent, test at 1024 wide"),
    ("Backup recording ready", lambda l: l["video"], "copy the recording to the desktop"),
    ("Notifications off", lambda l: not l["notifications"], "turn on do not disturb"),
    ("Model or stub answers", lambda l: l["model_ok"], "switch to the stub with DEMO_OFFLINE=1"),
    ("Customer agreed the data shown", lambda l: l["data_ok"], "email the sponsor the screen list"),
]

fixes = []
for name, test, fix in CHECKS:
    if test(laptop):
        print(f"PASS  {name}")
    else:
        print(f"FIX   {name}: {fix}")
        fixes.append(name)
print(f"{len(fixes)} fixes before the room fills")
''')

K.code('cutplan', r'''
# Two cuts of the same demo: the executive cut fits in 5 minutes, the practitioner cut in 20.
# Each beat has a length per cut. A zero means the beat is left out of that cut.
BEATS = [
    ("Pain in their numbers", 1.0, 2),
    ("Before: today's spreadsheet", 0.5, 3),
    ("After: oldest claims list", 1.5, 5),
    ("After: open one claim and read the summary", 0, 4),
    ("After: edge case with missing notes", 0, 3),
    ("Known limit and how we measure it", 0.5, 1),
    ("Value and the ask", 1.5, 2),
]

def cut(which):
    col = 1 if which == "exec" else 2
    shown = [(b[0], b[col]) for b in BEATS if b[col] > 0]
    return shown, sum(m for _, m in shown)

for which, limit in [("exec", 5), ("practitioner", 20)]:
    shown, total = cut(which)
    print(f"{which} cut: {len(shown)} beats, {total} of {limit} minutes")
    for name, minutes in shown:
        print(f"   {minutes:>4} min  {name}")
''')

OFFLINE_SH = '''#!/usr/bin/env bash
# demo-offline.sh: switch the demo to the stub model and cached answers in one command
set -euo pipefail
export DEMO_OFFLINE=1                 # the app reads this and uses fake_llm, no network
export MODEL_PROVIDER=stub
export CACHE_DIR="$HOME/demo-cache"   # answers saved during the warm up run
test -d "$CACHE_DIR" || { echo "No cache. Run warm-up.sh on a good network first."; exit 1; }
python3 reset_demo.py                 # back to the known good data
echo "Offline mode on. Model: $MODEL_PROVIDER. Cache: $CACHE_DIR"
python3 -m app'''

CLICKPATH_TS = '''// Check a scripted click path against a page model before the demo, so a renamed button is caught early
type Page = Record<string, { text: string; next?: string }>;
type Step = { click: string; expect: string };

const PAGES: Record<string, Page> = {
  home: { search: { text: "Search claims", next: "results" } },
  results: { oldest: { text: "Claim 2, 40 days", next: "detail" } },
  detail: { summary: { text: "Call the customer today" } },
};

function walk(start: string, path: Step[]): string[] {
  const log: string[] = [];
  let page = start;
  for (const step of path) {
    const el = PAGES[page]?.[step.click];
    if (!el) { log.push(`FAIL on ${page}: no element ${step.click}`); break; }
    const ok = el.text.includes(step.expect);
    log.push(`${ok ? "PASS" : "FAIL"} ${page}.${step.click} shows "${el.text}"`);
    if (!ok) break;
    if (el.next) page = el.next;
  }
  return log;
}

const script: Step[] = [
  { click: "search", expect: "Search" },
  { click: "oldest", expect: "40 days" },
  { click: "summary", expect: "Call the customer" },
];
walk("home", script).forEach((line) => console.log(line));'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('story', 'A demo is a story in four beats', f'''
{talk('Think of a good bedtime story. There is a problem, things are hard, something changes, and everyone is better off at the end. A good demo has the same shape. First the pain, said in the customer\u2019s own words and numbers. Then before: how the work is done today, the slow and annoying way. Then after: the same task with your tool, live, on their data. Then the value and the ask: what it is worth to them and what you want them to agree to next. If you jump straight to features, people watch a tour of buttons and forget it by lunch. If you tell the story, they remember it and repeat it to their boss.')}
{wwh('A demo is a short, rehearsed story that shows one real task getting better, live, on the customer\u2019s own data, and ends with a clear next step.',
     'Decision makers rarely read design documents. They decide from what they see in a room. A demo that lands turns a prototype into a pilot, a budget or a signature.',
     'Write four beats (pain, before, after, value and ask), seed a golden path on their data, prepare a fallback for every likely failure, rehearse on the real machine, and close with one specific ask.')}
{steps('The four beats', [
    '<b>Pain</b>: one sentence with a number the customer gave you, such as old claims sit 9 days before anyone reads them.',
    '<b>Before</b>: show or describe how the work is done today. Keep it short and fair. The people doing it today are in the room.',
    '<b>After</b>: the same task with your tool, live, on their data. This is most of the time.',
    '<b>Value and ask</b>: what it saves or earns, and the one thing you want agreed, such as a four week pilot with the motor team.'])}
{tmpl('demo script', """Audience: <names and roles>          Time: <20 minutes>        Data: <approved sample, name>
1 PAIN (2 min):   "<their words and their number>"
2 BEFORE (3 min): <how it works today, one screen or one sentence>
3 AFTER (10 min): golden path, click by click
                  a. <click>  -> they see <result>
                  b. <click>  -> they see <result>
4 VALUE AND ASK (5 min): saves <hours a week> for <team>.  Ask: <one specific next step>
Known limits to say out loud: <faked parts, accuracy so far>
Fallbacks: wifi -> offline mode | slow model -> cached answer | wrong answer -> say it, log it""")}
{note('Demos and proofs of concept are named in 3 of the 12 FDE job posts studied for this course, at Palantir, Salesforce and in OpenAI\u2019s process. OpenAI describes its delivery phase as building the smallest end to end unit and then demoing it.', 'tip')}
''', kw=['demo', 'demo story', 'pain', 'before and after', 'value', 'the ask', 'storytelling'])

K.lesson('golden', 'A seeded golden path on their data', f'''
{talk('A demo on toy data, like a list of made up fruit, asks the audience to imagine. A demo on their own data, their claim numbers, their product names, makes them lean forward, because they recognise it. So you seed the demo with a small, approved slice of their data, or synthetic data shaped exactly like it. Then you make it repeatable. Every rehearsal changes the data a little, a claim gets closed, a record gets edited. So you keep a reset script that puts everything back to the known good state, and you check it with a fingerprint before every run.')}
{run('demoseed')}
{table(['Choice', 'Why it helps', 'Watch out'], [
    ['Their data, approved slice', 'People recognise their own world', 'Get written agreement for what appears on screen'],
    ['Synthetic data shaped like theirs', 'Safe for a wide audience or a recording', 'Say that it is synthetic'],
    ['A golden path of 3 to 5 clicks', 'Easy to rehearse and to recover', 'Know the path by heart, with no clicks off it'],
    ['A reset script and a fingerprint', 'Every run starts the same', 'Run it right before the meeting, not the night before']])}
{field('choosing what to show', [
    ['The sponsor wants to see every feature', 'Show the golden path, then offer a second session for the rest'],
    ['The best example contains a real customer name', 'Ask first, or mask it, even in a closed room'],
    ['Yesterday\u2019s rehearsal closed the claim you planned to show', 'Run the reset script and check the fingerprint'],
    ['A user asks to try it themselves', 'Hand over the mouse on the golden path. It builds more trust than any slide']])}
{table(['Demo environment hygiene', 'Why'], [
    ['A separate demo tenant or account, never the production one', 'A click in the demo cannot change real records or send real emails'],
    ['A reset script run right before each demo', 'Every audience sees the same known good state'],
    ['No real personal data on screen, masked or synthetic instead', 'Screens get photographed, recorded and shared after the meeting'],
    ['Demo users with demo names and the least access', 'A recording never shows a real login or an admin menu'],
    ['A written list of what data appears, agreed with the sponsor', 'Nobody is surprised to see their own team\u2019s numbers in a room of strangers']])}
{see('rag', 'rg-project', 'A full RAG project', 'If your demo is a question answering tool over documents, this project shows the full system behind the golden path.')}
''', kw=['golden path', 'seed data', 'reset script', 'fingerprint', 'customer data', 'repeatable demo'])

K.lesson('failure', 'When it breaks live', f'''
{talk('Something will go wrong in a live demo at some point. The Wi-Fi drops, the model is slow, or it gives a wrong answer in front of the one person who knows the right one. What the room remembers is not the failure, it is how you handled it. So you decide the fallback for each failure before the meeting, the way a pilot learns the emergency checklist before take off. A dropped network gets offline mode with cached answers. A slow model gets a cached result and an honest word. A wrong answer gets the truth: that is wrong, here is why, and it becomes a test case.')}
{viz('fddemorun')}
{table(['Failure', 'Best fallback', 'Worst move'], [
    ['Wi-Fi drops', 'Offline mode with the stub model and cached answers', 'Waiting for the network while people check their phones'],
    ['The model is slow', 'Say it, show the cached answer, log the latency', 'Retrying again and again'],
    ['A wrong answer', 'Say it is wrong, explain the cause, add it as an eval case', 'Carrying on as if nobody noticed'],
    ['The laptop dies', 'The backup recording on a second device', 'Borrowing a laptop with nothing installed'],
    ['A question you cannot answer', 'Write it down and promise an answer by a date', 'Guessing']])}
{cfg('demo-offline.sh', OFFLINE_SH, {4: 'The app checks this variable and calls the stub model instead of the network.', 6: 'Answers saved during a warm up run on a good network.', 7: 'Refuse to start without a cache, so you find out now and not in the room.', 8: 'Reset the data to the known good state.'}, 'bash')}
{note('Offline mode is not cheating if you say what it is. Saying these answers were cached this morning, because the room network is down, keeps trust. Pretending cached answers are live does not.', 'warn')}
''', kw=['live failure', 'fallback', 'offline mode', 'cached answers', 'backup recording', 'demo recovery'])

K.lesson('preflight', 'The preflight checklist', f'''
{talk('Pilots run a checklist before every flight, even after thousands of flights, because the checklist catches the small things a tired brain skips. A demo preflight is the same. Twenty minutes before the meeting, on the machine you will present from, you run the same list: data seeded, offline cache warm, page fits the projector, backup recording on the desktop, notifications off, model or stub answering, and the customer has agreed what data appears on screen. The list grows each time something surprises you.')}
{viz('fddemopreflight')}
{run('preflight')}
{ts('clickpath.ts', CLICKPATH_TS, {2: 'A page model: each page has elements, each with its text and the page a click leads to.', 11: 'Walk the script one click at a time from the start page.', 15: 'An element that is missing, for example a renamed button, stops the walk with a clear message.', 16: 'Each step also checks the text the audience should see.'})}
{field('the meeting room', [
    ['The projector is 1024 pixels wide', 'Test the page at that size and zoom out in advance'],
    ['A chat message pops up with a colleague\u2019s private note', 'Do not disturb on, chat and mail closed, always'],
    ['Guest Wi-Fi blocks the model API', 'Offline switch ready, cache warmed on a good network'],
    ['You must use the customer\u2019s PC', 'Bring the backup recording on a USB stick if their policy allows it, and ask first']])}
''', kw=['preflight', 'checklist', 'projector', 'notifications', 'click path test', 'rehearsal'])

K.lesson('honest', 'Honest limits build trust', f'''
{talk('It is tempting to show only the good answers. But the people in the room will use the tool next month, and they will find the bad answers then. If you showed them first, you keep their trust. If you hid them, you lose it. Good FDEs say clearly what works, what does not work yet, and how they will measure the gap. Sometimes the honest answer is that the model is not good enough yet. Saying so can still be the start of a win.')}
{story('The call centre voice customer', '2025', '<p>The Pragmatic Engineer describes an OpenAI customer that wanted to use a voice model in its call centre. The FDEs built evals on the customer\u2019s real calls, and the evals showed the model was not good enough yet. They said so honestly, took the data back to OpenAI\u2019s research team, and the model improved. The customer became the first to deploy, and the fix improved the Realtime API for everyone.</p>', 'https://newsletter.pragmaticengineer.com/i/170794709/3-the-fde-role-at-openai')}
{versus('Two ways to handle a weak spot', ['', 'Oversell', 'Honest limits'], [
    ['In the room', 'Only the best examples, hard questions dodged', 'Good examples, plus one known failure and the plan for it'],
    ['A month later', 'Users find the failures and stop trusting it', 'Users expected them and report them'],
    ['Product team learns', 'Nothing, the problem stays hidden', 'Exact cases to fix, often as eval data'],
    ['Long term', 'A lost renewal', 'A partner who believes your numbers']],
    'Show one known limit on purpose. It is the cheapest trust you will ever buy.')}
{deep('Demo debt', '<p>Every shortcut taken to make a demo work is a debt. A hard coded answer, a filter that hides the hard cases, a faked login. Write each one in the demo script under known limits, and turn each one into a task before the pilot starts. If the list is long, the pilot plan must include the time to pay it back.</p>')}
''', kw=['honest limits', 'trust', 'oversell', 'demo debt', 'evals', 'voice model'])

K.lesson('cuts', 'Two cuts, live questions and expectations', f'''
{talk('The same demo is told differently to different people. A chief executive has five minutes and wants to know what changes for the business. The people who will use the tool every day want twenty minutes of their real workflow, including the awkward cases. So you prepare two cuts of the same story: an executive cut and a practitioner cut. During either one, someone will ask, can it do this other thing. There are only three honest answers: yes, and you show it, no, and you say why, or let me test that on your data and tell you by Friday. Guessing yes is how demos create promises nobody can keep.')}
{versus('Two cuts of one demo', ['', 'Executive cut', 'Practitioner cut'], [
    ['Length', 'About 5 minutes', 'About 20 minutes'],
    ['Opens with', 'The pain as a business number', 'The task as they do it today'],
    ['Shows', 'One before and after, the result only', 'The full workflow, clicks, edge cases and a known limit'],
    ['Questions you expect', 'Cost, risk, time to value, who else uses it', 'Can it handle this case, where does the data come from, what if it is wrong'],
    ['The ask', 'A decision: fund a pilot, name an owner', 'A commitment: ten users for four weeks, feedback every Friday']],
    'Same data, same golden path, different length and a different ask.')}
{run('cutplan')}
{table(['The question', 'Honest yes', 'Honest no', 'Let me test it'], [
    ['Can it read our scanned forms?', 'Show one scanned form now', 'Not yet, it reads typed text only today', 'Send me ten scans and I will report the accuracy by Friday'],
    ['Can it answer in Spanish?', 'Ask one question in Spanish live', 'We have not tested Spanish, so I will not claim it', 'I will run your 50 Spanish questions through the eval set'],
    ['Can it update the claim for me?', 'Show the draft and the approval step', 'It drafts, a person approves. That is on purpose', 'I will check what your claims system allows us to write']])}
{deep('Expectation inflation after a great demo', '<p>A smooth demo can make leaders believe the work is nearly done and that the tool will run on its own next month. That gap between what they saw and what is true is the most common way a good demo turns into a bad pilot. Three habits keep it honest. Show the eval numbers next to the demo, for example 41 of 50 test questions answered correctly, so people see a rate and not a single lucky answer. Agree graduated autonomy: the tool drafts and a person approves first, then it acts alone on low risk cases once the numbers hold, then more. Say the date for each stage out loud, and write it in the follow up note.</p>')}
{field('live questions', [
    ['The sponsor asks for a feature you have not built', 'Say no or let me test it, and write it on a visible list during the meeting'],
    ['A sales colleague answers yes to a question you know is a no', 'Correct it kindly in the room, then talk to them after. A wrong yes costs more later'],
    ['An executive says this will replace the team by summer', 'Show the autonomy stages and the eval numbers, and say what the people still decide'],
    ['A user asks about a case the golden path does not cover', 'Try it live only if the practitioner cut planned for it, otherwise test it on their data and report back']])}
{see('fde', 'fd-pushback', 'Saying no, negotiation and expectations', 'How to say no with options, and reset expectations that have drifted after a demo.')}
''', kw=['executive demo', 'practitioner demo', 'demo cut', 'can it do X', 'expectation inflation', 'graduated autonomy'])

K.lesson('ask', 'Closing with a clear ask', f'''
{talk('A demo without an ask is a show. A demo with an ask moves the work forward. The ask is one specific thing, with a who, a what and a when, that the people in the room can say yes to today. Not, let us know what you think. Instead: can we run a four week pilot with the motor team starting on the 3rd, with Asha as the owner on your side? After the meeting you send a short note within 24 hours with the recording, the questions you still owe, the ask restated and the next steps with names and dates, so nobody remembers it differently.')}
{script('Closing the demo', [
    ('FDE', 'That is the oldest claims list working on last month\u2019s motor claims. One known limit: summaries are wrong on about one in ten claims with missing notes, and we are measuring that.'),
    ('Claims director', 'It looks useful. What do you need from us?'),
    ('FDE', 'A four week pilot with the motor team from the 3rd, ten handlers, and Asha as owner on your side. We will report time saved each Friday.'),
    ('Claims director', 'Ten handlers is fine. Asha, can you own it?'),
    ('Asha', 'Yes, if the summaries stay read only for now.'),
    ('FDE', 'Agreed, read only. I will send the pilot plan and the limits today.')])}
{tmpl('follow up email, within 24 hours', """Subject: Claims prototype demo, recording and next step

Hi <sponsor>,
Thank you for the time today. The recording is here: <link, shared with the attendees only>.

What you saw: the oldest open motor claims with a one line summary, on last month's approved sample.
Known limits: summaries are wrong on about 1 in 10 claims with missing notes. We are measuring this on 50 test claims.
Questions we owe you: scanned forms (answer by Friday 14th), Spanish questions (answer by Friday 14th).

The ask, as agreed: a four week pilot with 10 motor handlers from Monday 3rd, Asha as your owner, read only summaries.
Next steps:
  1. <you> confirm the 10 handlers by Wednesday
  2. <me> send the pilot plan and the eval method by Thursday
  3. Weekly results every Friday at 10:00

Thanks, <name>""")}
{ladder(
    '<p>A demo is a short story: the problem, how it is today, how it is with the tool, and what you ask for next.</p>',
    '<p>Seed a golden path on their data, rehearse it, run a preflight list and prepare a fallback for each likely failure.</p>',
    '<p>Show honest limits on purpose, measure the gap with evals, track demo debt and close with a specific ask in writing.</p>',
    '<p>Use demos as decision meetings: plan the audience, the one decision you need, and the follow up that turns it into a funded pilot.</p>')}
{grow('Write a four beat demo script for a tool you know.', 'Run a rehearsed demo with a preflight list and a planned failure.', 'Design demos around one decision and turn them into pilots.')}
{lab('Rehearse a failure', 'Take any small app you have built. Write the four beats, seed the data, and ask a friend to unplug the network or pick a moment to say that answer is wrong. Practise the fallback until it takes under ten seconds. Write the follow up note afterwards.')}
{see('genai', 'ga-cases', 'Generative AI case studies', 'Real deployments to borrow pain, before and after numbers from when you write your demo story.')}
''', kw=['the ask', 'next step', 'follow up note', 'pilot', 'decision meeting', 'closing'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Four beats</b>: pain, before, after, value and ask. Most of the time goes on after, live, on their data.',
    '<b>Golden path</b>: seeded, rehearsed, 3 to 5 clicks, with a reset script and a fingerprint check.',
    '<b>Fallbacks</b>: offline mode for the network, a cached answer for a slow model, the truth for a wrong answer.',
    '<b>Preflight</b>: the same checklist, on the presenting machine, on the day. It grows after every surprise.',
    '<b>Two cuts</b>: an executive cut of about 5 minutes and a practitioner cut of about 20, and only yes, no or let me test for live questions.',
    '<b>Honest limits and a clear ask</b>: show one known limit, then ask for one specific next step with a who and a when.'],
    'Next: System design for FDEs, sizing and designing the app for the load real departments put on it.')}
{files('Two tasks: score a demo run with one failure, and run a preflight checklist on a laptop.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What are the four beats of a demo story?', ['Login, menu, settings, logout', 'Pain, before, after, value and ask', 'Intro, slides, questions, lunch', 'Code, test, deploy, monitor'], 1, 'A story shape.', 'Pain, how it is today, how it is with the tool, and what you ask for.')
K.quiz('e', 'Why demo on the customer\u2019s own data?', ['It is faster to load', 'People recognise their own world and lean in', 'It is required by law', 'Toy data is illegal'], 1, 'Recognition.', 'Their own claim numbers make the value concrete.')
K.quiz('e', 'What is a demo preflight?', ['A flight to the customer', 'A checklist run on the presenting machine before the demo', 'A sales contract', 'A code review'], 1, 'Like pilots.', 'Seed, cache, screen, backup, notifications, model and data agreement.')
K.quiz('m', 'The Wi-Fi drops during the demo. The best fallback is', ['Wait for it to return', 'Offline mode with the stub model and cached answers, said out loud', 'End the meeting', 'Use your phone hotspot to call production systems'], 1, 'Prepared in advance.', 'Offline mode was built for exactly this.')
K.quiz('m', 'The model gives a wrong answer in front of the claims lead. You should', ['Ignore it', 'Say it is wrong, explain why and log it as an eval case', 'Switch quickly to the video', 'Retry until it is right'], 1, 'Honesty.', 'Handled openly, a mistake can raise trust.')
K.quiz('m', 'Why keep a reset script with a fingerprint check?', ['To encrypt data', 'So every run starts from the same known good data', 'To speed up the model', 'To track users'], 1, 'Rehearsals change the data.', 'The fingerprint proves the reset worked.')
K.quiz('m', 'Which is a clear ask?', ['Let us know what you think', 'A four week pilot with the motor team from the 3rd, with Asha as owner', 'We hope you like it', 'Any feedback is welcome'], 1, 'Who, what, when.', 'One specific thing the room can say yes to today.')
K.quiz('h', 'What did OpenAI\u2019s FDEs do when evals showed the voice model was not good enough?', ['Hid the results', 'Said so, took the data to research, and the customer later became the first to deploy', 'Cancelled the project', 'Switched vendors'], 1, 'Honest and feedback.', 'The fix also improved the Realtime API for everyone.')
K.quiz('h', 'What is demo debt?', ['Money owed for a demo', 'Shortcuts taken to make the demo work, which must be paid back before the pilot', 'A loan for hardware', 'Unpaid overtime'], 1, 'Like hack debt.', 'Hard coded answers, hidden hard cases and faked parts.')
K.quiz('h', 'You must present on the customer\u2019s meeting room PC. Which preflight item matters most that you may skip on your own laptop?', ['Font choice', 'Screen width, installed software and a backup plan that their policy allows', 'Desktop wallpaper', 'Battery colour'], 1, 'Unknown machine.', 'Test at their resolution and ask before plugging in a USB stick.')
K.quiz('e', 'How long is a typical executive cut of a demo?', ['About 5 minutes', 'About 2 hours', 'A full day', 'About 45 minutes'], 0, 'Short and about the business.', 'The practitioner cut is about 20 minutes and shows the full workflow.')
K.quiz('m', 'Someone asks live: can it read our scanned forms? You have never tested that. Best answer?', ['Yes, of course', 'Let me test it on ten of your scans and report the accuracy by Friday', 'No, never', 'Change the subject'], 1, 'Yes, no or let me test.', 'A guessed yes becomes a promise nobody can keep.')
K.quiz('m', 'Which belongs in demo environment hygiene?', ['Demo in the production tenant to look real', 'A separate demo tenant, a reset script and no real personal data on screen', 'Admin logins so every menu shows', 'Real customer names for realism'], 1, 'Separate, reset, masked.', 'Screens get recorded and shared, and clicks must not touch real records.')
K.quiz('h', 'After a great demo the executive says the tool will run alone next month. What do you do?', ['Agree, it keeps them happy', 'Show the eval numbers and agree graduated autonomy stages with dates', 'Say nothing', 'Promise full automation'], 1, 'Expectation inflation.', 'A person approves first, autonomy grows as the numbers hold.')
K.quiz('x', 'Interview: tell us about a demo that went wrong and what you did.', ['Say it never happens', 'Describe the failure, the prepared fallback, how you were honest with the room and what you changed afterwards', 'Blame the network team', 'Talk about slides'], 1, 'Story with a lesson.', 'Interviewers look for preparation, honesty and a lasting fix such as a new preflight check.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A demo has 4 beats worth 2 points each. One beat fails and your fallback scores 1 instead of 2. What is the trust score?', '7', 'Three clean beats plus the fallback.', ['3 clean beats &times; 2 = 6.', 'Fallback adds 1.', eq('6 + 1 = 7 of 8')], check=7)
K.calc('e', 'A 20 minute demo gives 2 minutes to pain, 3 to before and 10 to after. How many minutes are left for value and the ask?', '5', 'Subtract from 20.', ['2 + 3 + 10 = 15.', '20 &minus; 15.', eq('5 minutes')], check=5)
K.calc('m', 'A preflight has 7 checks at about 2 minutes each. You start 20 minutes before the meeting. How many minutes are spare?', '6', 'Total check time first.', ['7 &times; 2 = 14 minutes.', '20 &minus; 14.', eq('6 minutes spare')], check=6)
K.calc('m', 'Each rehearsal changes 3 rows of the demo data. After 4 rehearsals without a reset, how many rows may differ?', '12', 'Rows per rehearsal times rehearsals.', ['3 rows each time.', '4 rehearsals.', eq('3 &times; 4 = 12 rows')], check=12)
K.calc('h', 'Demos and POCs are named in 3 of 12 FDE job posts. What percentage is that?', '25', 'Fraction to percent.', ['3 / 12 = 0.25.', '0.25 &times; 100.', eq('25 percent')], check=25)
K.calc('h', 'Normal model calls take 2 seconds, but 1 in 10 times out at 30 seconds. What is the average wait per call in seconds?', '4.8', 'Weighted average over 10 calls.', ['9 normal calls: 9 &times; 2 = 18 seconds.', '1 timeout: 30 seconds.', eq('(18 + 30) / 10 = 4.8 seconds')], check=4.8)

K.calc('m', 'The executive cut has beats of 1, 0.5, 1.5, 0.5 and 1.5 minutes. How many minutes are left in a 5 minute slot?', '0', 'Add the beats, subtract from 5.', ['1 + 0.5 + 1.5 = 3.', '3 + 0.5 + 1.5 = 5.', eq('5 &minus; 5 = 0 minutes left')], check=0)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('trust', 'e', 'Score a demo run',
         '<p>Write <code>trust(beats, hit, fallback_points)</code>. Each beat that runs cleanly scores 2. hit is the number of the beat where a failure happened, or 0 for none. The failed beat scores fallback_points instead of 2. Return the total.</p>',
         '''
def trust(beats, hit, fallback_points):
    # your code here
    return 0
''', [('trust(4, 0, 0)', 8), ('trust(4, 3, 1)', 7), ('trust(4, 2, -2)', 4), ('trust(5, 5, 2)', 10)],
         '''
def trust(beats, hit, fallback_points):
    if hit == 0:
        return 2 * beats
    return 2 * (beats - 1) + fallback_points
''', 'Count the clean beats first.', '<p>Scoring a rehearsal makes the cost of a bad fallback visible before the real meeting.</p>')
K.assign('preflight', 'm', 'Run a preflight',
         '<p>Write <code>preflight(laptop, checks)</code>. laptop is a dictionary with keys <code>seed</code>, <code>cache</code>, <code>video</code>, <code>notifications</code> (True or False) and <code>width</code> (a number). checks is a list of names among <code>"seed"</code>, <code>"cache"</code>, <code>"video"</code>, <code>"quiet"</code> and <code>"screen"</code>. seed, cache and video pass when the key is True. quiet passes when notifications is False. screen passes when width is 1280 or more. Return the list of failing check names in the order given.</p>',
         '''
def preflight(laptop, checks):
    # your code here
    return None
''', [('preflight({"seed": True, "cache": False, "video": True, "notifications": True, "width": 1920}, ["seed", "cache", "quiet"])', ['cache', 'quiet']),
      ('preflight({"seed": True, "cache": True, "video": True, "notifications": False, "width": 1920}, ["seed", "cache", "video", "quiet", "screen"])', []),
      ('preflight({"seed": False, "cache": True, "video": False, "notifications": False, "width": 1024}, ["screen", "video", "seed"])', ['screen', 'video', 'seed'])],
         '''
def preflight(laptop, checks):
    rules = {
        "seed": lambda l: l["seed"],
        "cache": lambda l: l["cache"],
        "video": lambda l: l["video"],
        "quiet": lambda l: not l["notifications"],
        "screen": lambda l: l["width"] >= 1280,
    }
    return [name for name in checks if not rules[name](laptop)]
''', 'A dictionary from check name to a small test function.', '<p>A checklist in code runs the same way every time, even when you are nervous.</p>')

K.must('Four beats', 'Pain, before, after, value and ask. Most of the time goes to after, live, on their data.')
K.must('Golden path', 'Seed it, rehearse it, and reset it to a fingerprinted known good state before every run.')
K.must('Fallbacks', 'Decide them before the meeting: offline mode, a cached answer, a backup recording, and the truth for a wrong answer.')
K.must('Preflight', 'The same checklist on the presenting machine on the day. Add a check after every surprise.')
K.must('Honest limits and the ask', 'Show one known limit and the eval numbers, ask for one specific next step with a who and a when, and send the follow up within 24 hours.')

T = K.topic(
    slug='fd-demo', topic='fd-demo', step=(1, 'Prototype and show', 'fd-b1', 'Prototype on customer data in days, demo it well and design it for real load.', 'Intermediate'),
    title='Demos that land', short='Demos that land', badge='3.2', minutes=45,
    lead='Script, rehearse and run demos on the customer\u2019s data: the four beat story, a seeded golden path in a clean demo tenant, a fallback for every failure, a preflight checklist, executive and practitioner cuts, honest answers to live questions, honest limits, a clear ask and the follow up.',
    desc='demo script, live demo, golden path, preflight checklist, offline mode, demo fallback, executive demo, demo tenant, honest limits, demo debt, graduated autonomy, closing ask, follow up email',
    summary='Script, rehearse and run demos on the customer\u2019s data, with a fallback ready for every failure.',
    keywords=['demo', 'preflight', 'fallback', 'golden path', 'honest limits', 'the ask'],
    recap='<p>Tell a four beat story on their data, have a fallback for every failure, show a known limit and ask for one clear next step.</p>',
    added='2026-12-19')
