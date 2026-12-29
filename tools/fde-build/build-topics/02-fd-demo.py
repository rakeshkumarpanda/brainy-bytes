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
<h3>The story of the tooth</h3>
<p>A child has lost a tooth. When it comes to telling grandma about it, they do not begin with the tooth. They begin with the apple. &ldquo;I was eating an apple, and then suddenly something crunched. And I looked and there was blood.&rdquo; Grandma is holding her breath. &ldquo;And then the tooth was in the apple!&rdquo;</p>
<p>Four-year-olds can do this. First everything is normal, then there is a problem, then something happens, and then it is different. Grown-ups forget it as soon as they have a projector. They begin with: &ldquo;On the top left you can see the menu.&rdquo;</p>
{wwh('A demo is a short, rehearsed story that shows one real task getting better, live, on the customer\u2019s own data, and ends with a clear next step.',
     'Decision makers rarely read design documents. They decide from what they see in a room. A demo that lands turns a prototype into a pilot, a budget or a signature.',
     'Write four beats (pain, before, after, value and ask), seed a golden path on their data, prepare a fallback for every likely failure, rehearse on the real machine, and close with one specific ask.')}
{steps('The four beats', [
    '<b>Pain</b>: one sentence with a number the customer gave you, such as old claims sit 9 days before anyone reads them.',
    '<b>Before</b>: show or describe how the work is done today. Keep it short and fair. The people doing it today are in the room.',
    '<b>After</b>: the same task with your tool, live, on their data. This is most of the time.',
    '<b>Value and ask</b>: what it saves or earns, and the one thing you want agreed, such as a four week pilot with the motor team.'])}
<h3>Four parts on one evening</h3>
<p>The pain is one sentence, and the number in it comes from the customer. &ldquo;Old claims lie around for nine days before anybody reads them.&rdquo; You do not have to prove it. They told you.</p>
<p>Then how it works today. Careful here. The spreadsheet that you are showing was built by somebody who is sitting in the second row. So say: &ldquo;This list has kept things running for six years.&rdquo; And not: &ldquo;Look at this mess.&rdquo;</p>
<p>Then with the tool. Live, their task, their data. This is the longest part.</p>
<p>And at the end what it is worth, and what you would like from them. Most demos do not have a fourth part. They stop at &ldquo;Any questions?&rdquo;.</p>
{tmpl('demo script', """Audience: <names and roles>          Time: <20 minutes>        Data: <approved sample, name>
1 PAIN (2 min):   "<their words and their number>"
2 BEFORE (3 min): <how it works today, one screen or one sentence>
3 AFTER (10 min): golden path, click by click
                  a. <click>  -> they see <result>
                  b. <click>  -> they see <result>
4 VALUE AND ASK (5 min): saves <hours a week> for <team>.  Ask: <one specific next step>
Known limits to say out loud: <faked parts, accuracy so far>
Fallbacks: wifi -> offline mode | slow model -> cached answer | wrong answer -> say it, log it""")}
<h3>Write down what they will see</h3>
<p>In the script there is an arrow next to each click: what appears then. This sounds excessive. But if something different appears, you notice it half a second sooner than the audience, and in this half second you decide whether you say it or get a red face.</p>
{note('Demos and proofs of concept are named in 3 of the 12 FDE job posts studied for this course, at Palantir, Salesforce and in OpenAI\u2019s process. OpenAI describes its delivery phase as building the smallest end to end unit and then demoing it.', 'tip')}
''', kw=['demo', 'demo story', 'pain', 'before and after', 'value', 'the ask', 'storytelling'])

K.lesson('golden', 'A seeded golden path on their data', f'''
<h3>The magician&rsquo;s pack of cards</h3>
<p>A magician does not borrow a pack from the audience. They have one of their own, know every card, and before each performance put it into the same order. This is not cheating. It is so that they can look at the people and not at the cards.</p>
<p>Your pack of cards is the data of the demo.</p>
{run('demoseed')}
<h3>A fingerprint of the initial state</h3>
<p>The program fills a database and calculates a fingerprint from the entire content: 767f09c75d96. Then a rehearsal is played, in which somebody closes a claim. The fingerprint is a completely different one. Then it is reset, and 767f09c75d96 is there again.</p>
<p>You do not have to compare the claims one by one. One look at twelve characters is enough. If they are right, everything is as it was the last time. If they are not, you find it out at the hotel and not in the room.</p>
{table(['Choice', 'Why it helps', 'Watch out'], [
    ['Their data, approved slice', 'People recognise their own world', 'Get written agreement for what appears on screen'],
    ['Synthetic data shaped like theirs', 'Safe for a wide audience or a recording', 'Say that it is synthetic'],
    ['A golden path of 3 to 5 clicks', 'Easy to rehearse and to recover', 'Know the path by heart, with no clicks off it'],
    ['A reset script and a fingerprint', 'Every run starts the same', 'Run it right before the meeting, not the night before']])}
<h3>Why their own data</h3>
<p>If somebody sees &ldquo;Customer A, product 1&rdquo; on the screen, they think: aha, like that. If they see claim number HL-4471 which they had on their desk on Tuesday, they sit up. &ldquo;Oh, that one! With the burst pipe!&rdquo; Now they are no longer looking at software. They are looking at their work.</p>
<p>This is also why it needs permission. The claim about the burst pipe belongs to somebody, and in the third row a person may be sitting who should not know that.</p>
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
<h3>Handing over the mouse</h3>
<p>Look at the last line of the first table with situations. If somebody wants to try it, push the mouse over to them. Everybody who sells something is afraid of this. But one colleague who clicks for themselves and says &ldquo;Oh, that&rsquo;s quick&rdquo; convinces the others more than twenty minutes of you.</p>
{see('rag', 'rg-project', 'A full RAG project', 'If your demo is a question answering tool over documents, this project shows the full system behind the golden path.')}
''', kw=['golden path', 'seed data', 'reset script', 'fingerprint', 'customer data', 'repeatable demo'])

K.lesson('failure', 'When it breaks live', f'''
<h3>The waiter with the tray</h3>
<p>A waiter stumbles, and three glasses fall. If they turn red, run away and do not come back for ten minutes, it is an evening that people talk about. If they say &ldquo;I&rsquo;ll bring you new ones, and the first round is on us&rdquo;, it is as well, but in a different way.</p>
<p>People do not judge the falling glass. That happens. They judge the next ten seconds.</p>
{viz('fddemorun')}
<h3>Thirty seconds of silence</h3>
<p>In the animation there are four parts, each worth two points of trust. The first two go well: four points. In the third the model hangs. The wheel turns.</p>
<p>What you say now has been decided at home. &ldquo;This is taking too long at the moment. Here is the answer from this morning, and I am writing down that it was slow.&rdquo; Two points. Then the ending works too. 8 out of 8, as if nothing had happened. Or actually better.</p>
<p>Now choose a wrong answer under &ldquo;Failure&rdquo; and ignoring it under &ldquo;Your fallback&rdquo;. The points go below zero. In the room there is somebody who knows that the answer is wrong. They will not say anything. They tell the others over coffee.</p>
{table(['Failure', 'Best fallback', 'Worst move'], [
    ['Wi-Fi drops', 'Offline mode with the stub model and cached answers', 'Waiting for the network while people check their phones'],
    ['The model is slow', 'Say it, show the cached answer, log the latency', 'Retrying again and again'],
    ['A wrong answer', 'Say it is wrong, explain the cause, add it as an eval case', 'Carrying on as if nobody noticed'],
    ['The laptop dies', 'The backup recording on a second device', 'Borrowing a laptop with nothing installed'],
    ['A question you cannot answer', 'Write it down and promise an answer by a date', 'Guessing']])}
<h3>The moment with the wrong answer</h3>
<p>This is the worst case, and it can be the best one. &ldquo;That is wrong. It says 14 days, right is 30. It has read the old rule here. I am going to put this question into our collection of tests, and next week I will show you that it is right.&rdquo;</p>
<p>Whoever says this shows three things at once. They know the subject. They do not hide anything. And there is a procedure by which mistakes disappear. No faultless demo can show this.</p>
{cfg('demo-offline.sh', OFFLINE_SH, {4: 'The app checks this variable and calls the stub model instead of the network.', 6: 'Answers saved during a warm up run on a good network.', 7: 'Refuse to start without a cache, so you find out now and not in the room.', 8: 'Reset the data to the known good state.'}, 'bash')}
{note('Offline mode is not cheating if you say what it is. Saying these answers were cached this morning, because the room network is down, keeps trust. Pretending cached answers are live does not.', 'warn')}
''', kw=['live failure', 'fallback', 'offline mode', 'cached answers', 'backup recording', 'demo recovery'])

K.lesson('preflight', 'The preflight checklist', f'''
<h3>Phone, keys, purse</h3>
<p>Most people pat their pockets at the front door. Phone, keys, purse. It takes two seconds, and nobody feels silly doing it. They do it because at some time they once stood outside in their socks.</p>
<p>Each point on a checklist is a time when somebody stood outside in their socks.</p>
{viz('fddemopreflight')}
<h3>Six checks, two finds</h3>
<p>In the animation it is morning at the hotel, and you go through your list. Data reset, good. Answers for offline: missing, the warm up has not been run. The page fits, good. The recording: it is only in the cloud, so without a network it is worthless. Two things that you put right in ten minutes.</p>
<p>And then comes the last line. Something was broken that was not on your list: the notifications are on. The animation knows it because it knows the laptop. You would find it out when &ldquo;Are you still sitting with those idiots?&rdquo; appears on a screen three metres wide.</p>
<p>Now take the PC in the meeting room and tick everything. Then untick all but one. Each time count what you would have walked into.</p>
{run('preflight')}
<h3>Every check has a remedy</h3>
<p>The useful part of the program&rsquo;s output is the second half of the line. It does not only say &ldquo;FIX&rdquo;. It says what to do: zoom to 80 percent, switch on do not disturb. Twenty minutes before the start you are not at your cleverest. The list should think for you.</p>
{ts('clickpath.ts', CLICKPATH_TS, {2: 'A page model: each page has elements, each with its text and the page a click leads to.', 11: 'Walk the script one click at a time from the start page.', 15: 'An element that is missing, for example a renamed button, stops the walk with a clear message.', 16: 'Each step also checks the text the audience should see.'})}
<h3>Walking the path automatically</h3>
<p>And the second program clicks through the path itself. Search, results, details, and with each it checks if the text that the people are to see is there. If somebody renamed a button yesterday, it stops with a clear message. Let it run in the morning while you are brushing your teeth.</p>
{field('the meeting room', [
    ['The projector is 1024 pixels wide', 'Test the page at that size and zoom out in advance'],
    ['A chat message pops up with a colleague\u2019s private note', 'Do not disturb on, chat and mail closed, always'],
    ['Guest Wi-Fi blocks the model API', 'Offline switch ready, cache warmed on a good network'],
    ['You must use the customer\u2019s PC', 'Bring the backup recording on a USB stick if their policy allows it, and ask first']])}
''', kw=['preflight', 'checklist', 'projector', 'notifications', 'click path test', 'rehearsal'])

K.lesson('honest', 'Honest limits build trust', f'''
<h3>The flat with the damp corner</h3>
<p>An estate agent shows a flat. Beautiful light, high ceilings. &ldquo;And here in the corner it was damp two years ago. It has been repaired, here is the bill. If I were you I would look at it again after the winter.&rdquo; From this sentence on you believe everything else as well.</p>
<p>If they had put a plant in front of the corner, you would have found it at some point. And then you would have started looking behind all the plants.</p>
{story('The call centre voice customer', '2025', '<p>The Pragmatic Engineer describes an OpenAI customer that wanted to use a voice model in its call centre. The FDEs built evals on the customer\u2019s real calls, and the evals showed the model was not good enough yet. They said so honestly, took the data back to OpenAI\u2019s research team, and the model improved. The customer became the first to deploy, and the fix improved the Realtime API for everyone.</p>', 'https://newsletter.pragmaticengineer.com/i/170794709/3-the-fde-role-at-openai')}
<h3>The model was not good enough</h3>
<p>This is an expensive sentence for somebody whose company sells the model. It was said, with numbers, on real calls. And from it came not the end of the project but its beginning. The failing calls were the best thing that a research team can get: real cases that do not work, with the right answer next to them.</p>
{versus('Two ways to handle a weak spot', ['', 'Oversell', 'Honest limits'], [
    ['In the room', 'Only the best examples, hard questions dodged', 'Good examples, plus one known failure and the plan for it'],
    ['A month later', 'Users find the failures and stop trusting it', 'Users expected them and report them'],
    ['Product team learns', 'Nothing, the problem stays hidden', 'Exact cases to fix, often as eval data'],
    ['Long term', 'A lost renewal', 'A partner who believes your numbers']],
    'Show one known limit on purpose. It is the cheapest trust you will ever buy.')}
<h3>Choose one weakness beforehand</h3>
<p>Do not wait until somebody finds one. Choose one yourself, a real one, not &ldquo;sometimes it is almost too thorough&rdquo;. Show it with an example, say how often it happens and what you are doing about it. &ldquo;With claims without notes the summary is wrong in about one of ten cases. We are measuring that on 50 cases.&rdquo;</p>
<p>This takes one minute. Afterwards the questions become better, because nobody has to prove any more that it is not perfect.</p>
{deep('Demo debt', '<p>Every shortcut taken to make a demo work is a debt. A hard coded answer, a filter that hides the hard cases, a faked login. Write each one in the demo script under known limits, and turn each one into a task before the pilot starts. If the list is long, the pilot plan must include the time to pay it back.</p>')}
''', kw=['honest limits', 'trust', 'oversell', 'demo debt', 'evals', 'voice model'])

K.lesson('cuts', 'Two cuts, live questions and expectations', f'''
<h3>The holiday in two versions</h3>
<p>To the neighbour over the fence you say: &ldquo;Two weeks in Portugal, wonderful, only the last day was wet.&rdquo; To your best friend you talk for an hour, with photos, with the story of the lost key. It is the same holiday. You do not lie to either of them. You know how much time they have and what they want to know.</p>
{versus('Two cuts of one demo', ['', 'Executive cut', 'Practitioner cut'], [
    ['Length', 'About 5 minutes', 'About 20 minutes'],
    ['Opens with', 'The pain as a business number', 'The task as they do it today'],
    ['Shows', 'One before and after, the result only', 'The full workflow, clicks, edge cases and a known limit'],
    ['Questions you expect', 'Cost, risk, time to value, who else uses it', 'Can it handle this case, where does the data come from, what if it is wrong'],
    ['The ask', 'A decision: fund a pilot, name an owner', 'A commitment: ten users for four weeks, feedback every Friday']],
    'Same data, same golden path, different length and a different ask.')}
{run('cutplan')}
<h3>Five minutes and twenty</h3>
<p>The program puts together two versions from seven parts. The short one has five, together exactly five minutes. What is missing is everything for people who work with it: opening a single claim, the case with missing notes. In the long one that takes seven minutes.</p>
<p>Look at what is in both: the known limit. In the short one it has half a minute. Many people leave it out with bosses in order not to spoil the mood. But these are the very people who will tell others about it afterwards.</p>
<h3>Three honest answers</h3>
{table(['The question', 'Honest yes', 'Honest no', 'Let me test it'], [
    ['Can it read our scanned forms?', 'Show one scanned form now', 'Not yet, it reads typed text only today', 'Send me ten scans and I will report the accuracy by Friday'],
    ['Can it answer in Spanish?', 'Ask one question in Spanish live', 'We have not tested Spanish, so I will not claim it', 'I will run your 50 Spanish questions through the eval set'],
    ['Can it update the claim for me?', 'Show the draft and the approval step', 'It drafts, a person approves. That is on purpose', 'I will check what your claims system allows us to write']])}
<p>There are only yes, no and &ldquo;I&rsquo;ll test it by Friday&rdquo;. Practise the third one, since it is the most useful. &ldquo;Send me ten scans, and on Friday I will tell you how many were right.&rdquo; With this a question that would have embarrassed you has turned into an appointment. And the ten scans are often the first real data that you get.</p>
{deep('Expectation inflation after a great demo', '<p>A smooth demo can make leaders believe the work is nearly done and that the tool will run on its own next month. That gap between what they saw and what is true is the most common way a good demo turns into a bad pilot. Three habits keep it honest. Show the eval numbers next to the demo, for example 41 of 50 test questions answered correctly, so people see a rate and not a single lucky answer. Agree graduated autonomy: the tool drafts and a person approves first, then it acts alone on low risk cases once the numbers hold, then more. Say the date for each stage out loud, and write it in the follow up note.</p>')}
<h3>When it went too well</h3>
<p>There is a danger that nobody expects. The demo was brilliant, everybody applauds, and the board member says: &ldquo;Wonderful, then we won&rsquo;t need the team from the summer on.&rdquo; The people from the team are sitting next to them.</p>
<p>Now you need a number. &ldquo;It was right in 41 of 50 test cases. With the other nine a person noticed it. That is what they are there for.&rdquo; This is not modesty. If you leave the sentence standing, you have a pilot in which nobody wants to help.</p>
{field('live questions', [
    ['The sponsor asks for a feature you have not built', 'Say no or let me test it, and write it on a visible list during the meeting'],
    ['A sales colleague answers yes to a question you know is a no', 'Correct it kindly in the room, then talk to them after. A wrong yes costs more later'],
    ['An executive says this will replace the team by summer', 'Show the autonomy stages and the eval numbers, and say what the people still decide'],
    ['A user asks about a case the golden path does not cover', 'Try it live only if the practitioner cut planned for it, otherwise test it on their data and report back']])}
{see('fde', 'fd-pushback', 'Saying no, negotiation and expectations', 'How to say no with options, and reset expectations that have drifted after a demo.')}
''', kw=['executive demo', 'practitioner demo', 'demo cut', 'can it do X', 'expectation inflation', 'graduated autonomy'])

K.lesson('ask', 'Closing with a clear ask', f'''
<h3>&ldquo;We must have dinner some time&rdquo;</h3>
<p>&ldquo;We really must have dinner some time.&rdquo; &ldquo;Yes, definitely!&rdquo; The two will not have dinner. &ldquo;Thursday, half past seven, at the Italian on the square?&rdquo; They might.</p>
<p>At the end of a demo it is just the same. &ldquo;Let us know what you think&rdquo; is the first sentence. Everybody is friendly, everybody goes home, and in three weeks you write an email that nobody answers.</p>
{script('Closing the demo', [
    ('FDE', 'That is the oldest claims list working on last month\u2019s motor claims. One known limit: summaries are wrong on about one in ten claims with missing notes, and we are measuring that.'),
    ('Claims director', 'It looks useful. What do you need from us?'),
    ('FDE', 'A four week pilot with the motor team from the 3rd, ten handlers, and Asha as owner on your side. We will report time saved each Friday.'),
    ('Claims director', 'Ten handlers is fine. Asha, can you own it?'),
    ('Asha', 'Yes, if the summaries stay read only for now.'),
    ('FDE', 'Agreed, read only. I will send the pilot plan and the limits today.')])}
<h3>What the director did</h3>
<p>Four sentences decided it. How long, with whom, from when, who is responsible. The director only had to say &ldquo;Asha, can you?&rdquo;. And Asha immediately had a condition: read only. This is a good sign. Whoever sets conditions is already thinking about how it will be on Monday.</p>
<p>Have the question ready before you begin. In fact, write it down first, and only then the rest of the demo. Then you know for each part whether it is needed for it.</p>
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
<h3>Within a day</h3>
<p>After a meeting everybody has a different version of it in their head, and after three days they are quite sure of it. So on the same day write down what was agreed. Five lines would do. The limits again. The questions you still owe an answer to, each with a date. And three next steps with names.</p>
<h3>What an hour of preparation is worth</h3>
<p>An hour of rehearsal, twenty minutes of preflight, half an hour for the mail afterwards. About two hours, let us say 200 euros.</p>
<p>Eight people in the room for one hour, some of them with high salaries, cost the customer about 1,000. A second appointment with the same eight takes three weeks to find on average. If the project saves 27,000 a month, three weeks later is almost 20,000. The recording on the desktop was a good investment.</p>
<h3>A second example: the ferry timetable in Gothenburg&rsquo;s southern islands</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On the islands south of Gothenburg there are hardly any cars. What comes, comes by boat: people, bread, washing machines. Goods were booked by telephone with Gunilla Sjöberg, who had been doing this for 22 years. The shipping company was to get a program with which people could book for themselves. Emre Aydın was to show it.</p>
<p>The week before he asked Gunilla if he could watch. She had 60 calls on a Tuesday. A third of them were people who only wanted to know if their parcel was already on the island. He wrote down her sentence: &ldquo;I am not a booking office, I am an information desk.&rdquo;</p>
<p>He began the demo with it. &ldquo;On Tuesday there were 60 calls. 21 of them were the question: is it there yet?&rdquo; Then he showed how it works today, and he said that the notebook on Gunilla&rsquo;s table had not lost a washing machine in 22 years. There was some applause, and Gunilla looked at the ceiling.</p>
<p>Then came the tool, with the real list of last week, for which she had given permission. The names of the customers had been replaced. In the third minute the wall screen went black. The caretaker came, pressed on something, and left again.</p>
<p>Emre had practised this. He picked up the laptop, walked to the middle of the table and said: &ldquo;Then please come closer.&rdquo; Fourteen people stood around a small screen. In the end someone from the board typed in a delivery themselves, a sofa to Vrångö, and the program answered that there was no space until Thursday.</p>
<p>&ldquo;That&rsquo;s wrong&rdquo;, said Gunilla. &ldquo;On Wednesday the postal boat goes, it always takes a sofa.&rdquo; It went quiet. Emre said: &ldquo;You are right, and the program does not know that. How often does it happen?&rdquo; &ldquo;Every week.&rdquo; He wrote it on the board. &ldquo;Then this is the first thing that we will put in. And until it is in, you decide about sofas.&rdquo;</p>
<p>A member of the board asked if this meant that in summer the telephone could be switched off. Emre said that out of 60 calls 21 would probably go away, and that he would know by the end of June. For the others Gunilla was needed. He asked for four weeks, two islands, and for Gunilla as the person in charge. She said yes, if her notebook could stay on the table for as long.</p>
<p>On the same evening he wrote the mail. In it was also the sofa.</p>
<p>After four weeks 19 calls a day had gone away. The notebook stayed on the table until Christmas. Then she took it home with her.</p>
<h3>A wrong belief: a good demo is one in which nothing goes wrong</h3>
<p>One would like it to run smoothly. And of course one practises in order for it to do so.</p>
<p>But ask people after a year what they remember. Nobody says: &ldquo;Everything worked.&rdquo; They remember that the screen went black and somebody said &ldquo;Come closer&rdquo;. They remember that somebody said &ldquo;You are right, the program does not know that&rdquo;.</p>
<p>A demo is not an examination for the software. The people in the room are asking themselves if they want to work with you. For this it is quite useful for something to go wrong once, provided you know what you will do then.</p>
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
<h3>What you should take with you</h3>
<p>Four parts: the pain in their words, how it is today, how it is with the tool, and one clear question. Their data, with permission, and before every run reset. For each failure a sentence that you have already said out loud. A list, on the machine you will use, twenty minutes beforehand. Show a weakness yourself. Two lengths of the same story. And on the same day a mail with names and dates.</p>
<p>Something for today: tell somebody about a thing you built or did, in one minute and with the four parts. Ask them an hour later what they still remember.</p>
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
