# Hand over and grow 6.6: FDE interviews, round by round. The loop details come from one interview preparation
# company, Aced ("Palantir forward deployed engineer interview" and "Forward deployed engineer interview: the
# definitive 2026 guide"), so the chapter labels them as reported. Behavioural question titles are from the Exponent
# FDE behavioural course and the DesignGurus "Grokking the forward deployed engineer interview" scenario on pushing
# back on scope (9 working days left, about 7 days for a forecast and about 6 for a portal). Lesson bodies of those
# courses are paywalled, so only titles and the scenario are used. Ramp's screening signals are from The Pragmatic
# Engineer, "Forward deployed engineers" (2025). Worked answers in this chapter are made up examples.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, lab, story, field, script, tmpl, cfg

chapter('fd-interview')
K = Kit()

K.code('paginate', r'''
# The classic FDE coding screen: fetch every record from a paginated API that sometimes fails.
# The API is a stand in that lives in memory, so nothing goes over the network.
RECORDS = [{"id": i, "name": f"customer {i}"} for i in range(1, 24)]   # 23 made up records
FAIL_ONCE = {2: 429, 4: 503}   # page number -> status returned the first time that page is asked for

class FakeAPI:
    def __init__(self, page_size=5):
        self.page_size, self.calls, self.failed = page_size, 0, set()

    def get(self, cursor=0):
        self.calls += 1
        page = cursor // self.page_size + 1
        if page in FAIL_ONCE and page not in self.failed:
            self.failed.add(page)
            return FAIL_ONCE[page], {}, {"Retry-After": "2"}
        # records can shift while you page, so this API repeats the last record of each page on the next one
        start = max(0, cursor - 1) if cursor else 0
        items = RECORDS[start:cursor + self.page_size]
        nxt = cursor + self.page_size if cursor + self.page_size < len(RECORDS) else None
        return 200, {"items": items, "next": nxt}, {}

def fetch_all(api, max_pages=50, max_retries=3):
    seen, out, waits, cursor = set(), [], [], 0
    for _ in range(max_pages):                      # a hard stop, so a broken cursor cannot loop forever
        for attempt in range(max_retries + 1):
            status, body, headers = api.get(cursor)
            if status == 200:
                break
            if status == 429 or status >= 500:      # retry only what is safe to retry
                waits.append(float(headers.get("Retry-After", 2 ** attempt)))
                continue
            raise RuntimeError(f"status {status}, do not retry")
        else:
            raise RuntimeError("gave up after retries")
        for item in body["items"]:
            if item["id"] not in seen:              # de-duplicate by id, keep the order
                seen.add(item["id"])
                out.append(item)
        cursor = body["next"]
        if cursor is None:
            return out, waits
    raise RuntimeError("too many pages")

api = FakeAPI()
records, waits = fetch_all(api)
print(f"records {len(records)}, unique ids {len({r['id'] for r in records})}, calls {api.calls}")
print(f"waited {sum(waits)} seconds in total over {len(waits)} retries (simulated, no real sleep)")
print("first and last:", records[0]["name"], "|", records[-1]["name"])
''')

K.code('sqlscreen', r'''
# A timed SQL screen: revenue per region from paid orders, keeping regions with no paid orders.
# The trap: a filter in WHERE turns a LEFT JOIN back into an inner join and drops the empty region.
import sqlite3

db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT, region TEXT);
CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER, amount INTEGER, status TEXT);
INSERT INTO customers VALUES (1, 'Made up bakery', 'North'), (2, 'Made up garage', 'South'), (3, 'Made up clinic', 'West');
INSERT INTO orders VALUES (1, 1, 100, 'paid'), (2, 1, 50, 'refunded'), (3, 2, 200, 'paid'), (4, 3, 80, 'refunded');
""")
wrong = """
SELECT c.region, COALESCE(SUM(o.amount), 0) AS revenue
FROM customers c LEFT JOIN orders o ON o.customer_id = c.id
WHERE o.status = 'paid'
GROUP BY c.region ORDER BY revenue DESC"""
right = """
SELECT c.region, COALESCE(SUM(o.amount), 0) AS revenue
FROM customers c LEFT JOIN orders o ON o.customer_id = c.id AND o.status = 'paid'
GROUP BY c.region ORDER BY revenue DESC, c.region"""
print("filter in WHERE:", db.execute(wrong).fetchall())
print("filter in ON:   ", db.execute(right).fetchall())
''')

K.code('doublecount', r'''
# The re-engineering round: a daily visitors report counts too many people. Write a failing test, then fix it.
web = [("ana", "2026-03-02"), ("ben", "2026-03-02"), ("ana", "2026-03-02")]
app = [("ana", "2026-03-02"), ("cy", "2026-03-03")]

def daily_visitors_old(*sources):
    counts = {}
    for source in sources:
        seen = set()                     # the bug: a fresh set for each source
        for user, day in source:
            if (user, day) not in seen:
                seen.add((user, day))
                counts[day] = counts.get(day, 0) + 1
    return counts

def daily_visitors(*sources):
    seen, counts = set(), {}            # the fix: one set across every source
    for source in sources:
        for user, day in source:
            if (user, day) not in seen:
                seen.add((user, day))
                counts[day] = counts.get(day, 0) + 1
    return counts

def test(fn):
    want = {"2026-03-02": 2, "2026-03-03": 1}
    got = fn(web, app)
    return "pass" if got == want else f"FAIL, got {got}"

print("old version:", test(daily_visitors_old))
print("fixed version:", test(daily_visitors))
''')

K.code('installer', r'''
# The learning round: you are handed a small library you have never seen and asked to extend it.
# The library below installs packages one by one. The task: install in waves, where a wave holds every package
# whose dependencies are already installed, and stop with a clear message on a dependency loop.
PACKAGES = {  # made up packages and what each depends on
    "app": ["web", "db"], "web": ["http", "json"], "db": ["driver"],
    "http": [], "json": [], "driver": [],
}

def install(name, done):
    """Library code you were given: installs one package. Do not change it."""
    done.append(name)

def install_waves(packages):
    done, waves = [], []
    left = dict(packages)
    while left:
        wave = sorted(p for p, deps in left.items() if all(d in done for d in deps))
        if not wave:
            raise ValueError(f"dependency loop among: {', '.join(sorted(left))}")
        for p in wave:          # in the real library each wave could run in parallel
            install(p, done)
            del left[p]
        waves.append(wave)
    return waves

for i, wave in enumerate(install_waves(PACKAGES), 1):
    print(f"wave {i}: {', '.join(wave)}")
try:
    install_waves({"a": ["b"], "b": ["a"]})
except ValueError as e:
    print("loop check:", e)
''')

K.code('discgrade', r'''
# Grade the questions for a mock discovery call: past behaviour and numbers score, pitches and hypotheticals do not
GOOD = ["last time", "walk me through", "how do you", "what happened", "how many", "how long", "how often", "show me"]
BAD = ["would you", "if we", "don't you think", "our product", "would it help", "do you like"]

def grade(question):
    q = question.lower()
    score = sum(2 for g in GOOD if g in q) - sum(2 for b in BAD if b in q)
    if q.split()[0] in ("do", "is", "are", "can", "does"):
        score -= 1                      # a yes or no question closes the conversation
    return score

questions = [
    "Walk me through the last time a claim got stuck.",
    "How many claims a week wait more than five days?",
    "Would you use a tool that sorts claims for you?",
    "Don't you think our product would help here?",
    "Is the current process slow?",
]
total = 0
for q in questions:
    s = grade(q)
    total += s
    print(f"{s:+d}  {q}")
print("total", total, "| keep the questions that score above zero")
''')

PAGE_TS = '''// The paginated fetch with retries and de-duplication (twin of the Python screen), against an in memory API
type Page = { status: number; items: number[]; next: number | null };
const DATA = Array.from({ length: 23 }, (_, i) => i + 1);
const failed = new Set<number>();
let calls = 0;

function getPage(cursor: number): Page {
  calls += 1;
  const page = Math.floor(cursor / 5) + 1;
  if ((page === 2 || page === 4) && !failed.has(page)) { failed.add(page); return { status: 503, items: [], next: cursor }; }
  const items = DATA.slice(Math.max(0, cursor - 1), cursor + 5);
  return { status: 200, items, next: cursor + 5 < DATA.length ? cursor + 5 : null };
}

function fetchAll(maxPages = 50, maxRetries = 3): number[] {
  const seen = new Set<number>();
  let cursor: number | null = 0;
  for (let p = 0; p < maxPages && cursor !== null; p++) {
    let page = getPage(cursor);
    for (let a = 0; page.status !== 200; a++) {
      if (a >= maxRetries) throw new Error("gave up after retries");
      page = getPage(cursor);
    }
    page.items.forEach((id) => seen.add(id));
    cursor = page.next;
  }
  return [...seen];
}

const ids = fetchAll();
console.log(`records ${ids.length}, calls ${calls}, last id ${ids[ids.length - 1]}`);'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('loop', 'The loop, the recruiter screen and the take home', f'''
<h3>The driving test with passengers</h3>
<p>At a normal driving test somebody checks whether you can drive. Now imagine a test for bus drivers. You drive, yes. But at the third stop somebody gets on who complains about the ticket price, at the fifth the door jams, and at the seventh there is a detour that nobody told you about. You are watched the whole time, and not only your hands on the wheel.</p>
<p>An interview for this job is something like this. Programming is one of six things.</p>
{table(['Company', 'Loop as reported', 'Typical length'], [
    ['Palantir, FDSE', 'Recruiter screen of 30 minutes. A coding screen (Karat or CodePair) or a HackerRank test with coding, SQL and an API task. Three onsite rounds of 60 minutes drawn from decomposition, coding, re-engineering, learning and system design. A hiring manager round. Behavioural questions in every round. No AI tools allowed.', 'About 3 to 4 weeks'],
    ['OpenAI, FDE', 'Recruiter screen that asks why FDE and not software engineer. A take home of about 5 hours on OpenAI APIs, then a walkthrough. Onsite of 3 to 4 hours: hiring manager, technical, and a design or case study round. Core theme: how do you know your AI system is actually working.', 'About 3 weeks'],
    ['Anthropic, Applied AI', 'Recruiter screen, take home, a hiring manager deep dive on past projects, a timed coding test of about 90 minutes, technical rounds (rate limiter, streaming, job queue, LLM system design), then a mission and behavioural round.', 'About 4 to 6 weeks'],
    ['Others', 'Scale AI: messy data unification cases and PySpark. Ramp: enterprise SSO, accounting integrations, data migrations. Databricks: a customer side workshop and notebook collaboration. Sierra: agent system design and customer service evals.', 'Varies']])}
<h3>Do not learn the table by heart</h3>
<p>It has the names of companies in it, and it is tempting to swot up on just this one row. But look at the note below it: all of this comes from one single source, and not from the companies themselves. Things like this change every half year.</p>
<p>What does not change is what is behind it. Somebody wants to see whether you can ask, whether you can build, whether you can work with other people&rsquo;s things, and whether you can say what went wrong. You can practise this without knowing who will be sitting opposite you.</p>
{note('All loop details above are reported by one interview preparation company, Aced, not by the employers. Loops change, so ask your recruiter for the current format. A customer role play is not a named round in any source found. Customer skills are tested inside the case and decomposition rounds and in behavioural questions.', 'warn')}
<p>So write to the person who invited you: &ldquo;What rounds will there be, and how long is each one?&rdquo; It is a normal question. Almost everybody answers it, often in detail. Hardly anyone asks.</p>
{steps('The recruiter screen: why FDE and not software engineer', [
    '<b>One sentence of motive</b>: you want to own an outcome for a real customer by writing production code in their world.',
    '<b>One real story</b>: a time you sat with users, shipped something for them and saw a number move.',
    '<b>The product link</b>: what you learned in the field that changed a product or a team\u2019s plan.',
    '<b>Eyes open</b>: you know about travel and context switching and you have a plan for them.',
    '<b>Your questions</b>: production code shipped by FDEs, quota or none, accounts per FDE, the ladder.'])}
<h3>&ldquo;Why this and not software engineer?&rdquo;</h3>
<p>This question comes in the first ten minutes, and you can recognise a bad answer by the fact that it would fit any job. &ldquo;I like working with people and with technology.&rdquo;</p>
<p>A good one has a scene in it. &ldquo;In March I sat next to a dispatcher for a morning and saw that she copies the same number 40 times. On Friday she no longer had to. I want that again.&rdquo; This is three sentences long, and nobody else can say it.</p>
{deep('The take home playbook', '<p>A take home is a small project you build at home, often with a soft time limit. OpenAI\u2019s is reported to take about 5 hours on its own APIs, followed by a walkthrough where you explain your choices. Graders look for the same things a customer would: does it work end to end, is it honest about limits, and can someone else run it. Spend the first part reading and writing down assumptions, build one thin path that works from input to output, add tests around the logic that matters, and finish with a README that says what you left out and why.</p>')}
<h3>Five hours, and how to divide them up</h3>
<p>A task to take home is not a competition for who builds the most. Look at the division: a whole hour for reading and writing down what you assume. Most people skip this and start typing. After three hours they notice that they are building something that nobody asked for.</p>
<p>Then one thin path that goes all the way through. After three and a half hours something should work, even if it is ugly.</p>
{table(['Take home step', 'Share of a 5 hour budget (a suggestion)', 'What it produces'], [
    ['Read, ask, write assumptions', 'About 20 percent, 1 hour', 'A short list of assumptions at the top of the README'],
    ['Build one thin end to end path', 'About 50 percent, 2.5 hours', 'Input to output working on sample data'],
    ['Tests and an eval of a few cases', 'About 15 percent, 45 minutes', 'Tests on the core logic, a small table of cases that pass and fail'],
    ['README and walkthrough notes', 'About 15 percent, 45 minutes', 'How to run it, trade offs, what you left out, what you would do next']])}
{tmpl('Take home README', """# Claims email triage (take home)

## Run it
    python3 triage.py sample_emails.json      (no API key needed, a stub model is used by default)
    MODEL=real python3 triage.py ...          (uses the API key in OPENAI_API_KEY)

## What it does
Reads each email, asks the model for a category and an urgency, checks the answer against a fixed list,
and writes a CSV. Emails the model cannot place go to a "needs a person" queue.

## Assumptions
- English emails only. Attachments are ignored.
- 6 categories, given in the brief.

## Results on the 40 sample emails I labelled
- Category correct: 35 of 40 (88 percent). Urgency correct: 33 of 40.
- Failures are mostly two categories that overlap: "billing" and "refund".

## Trade offs and what I left out
- No retries with backoff beyond 3 tries, no batching. Fine for 40 emails, not for 40,000.
- I chose a fixed category list over free text so the output can be checked by code.

## Next with one more day
- Merge billing and refund or add examples for both. Add a cost per email estimate.
""")}
<h3>The sentence about the 35 out of 40</h3>
<p>Look at the part with the results. &ldquo;35 of 40.&rdquo; And right after that: which five not, and why. Billing and refunds overlap. Whoever reads this knows two things: this person has measured, and they do not hide anything.</p>
<p>Compare it with &ldquo;Works very well&rdquo;. Which of the two would you let near your customers?</p>
{field('the take home', [
    ['The brief is vague', 'Write your assumptions at the top and email one or two questions, then carry on'],
    ['You run out of time', 'Stop adding features, make the thin path work and write what is missing in the README'],
    ['The API key costs money', 'Build with a stub model first, switch to the real one for a short final run'],
    ['The walkthrough asks why not another design', 'Name the trade off you made and when the other choice would win']])}
{see('agents', 'ag-careers', 'Agent engineering careers', 'The careers chapter of the AI Agents subject has interview tips for agent engineer and FDE roles.')}
''', kw=['FDE interview', 'interview loop', 'Palantir interview', 'OpenAI interview', 'recruiter screen', 'take home', 'walkthrough', 'why FDE'])

K.lesson('decomp', 'The decomposition round', f'''
<h3>The school trip with 300 children</h3>
<p>&ldquo;Plan a trip for 300 children.&rdquo; One person takes the phone and orders buses. Six buses. To where? &ldquo;We will see.&rdquo;</p>
<p>Another asks: &ldquo;What is it for? How old are they? What may it cost? And how do we know in the evening that it was good?&rdquo; After five minutes she knows that it is about nine-year-olds, about the subject of water, and that last time two were left behind. Now she has a target: 300 leave, 300 come back. And only then does she think about buses.</p>
{table(['Stage', 'What you say', 'Time in a 60 minute round (a suggestion)'], [
    ['1. Clarify', 'Restate the goal. Ask who it is for, what better means and what is out of bounds.', 'About 5 minutes'],
    ['2. Metrics', 'Name one main metric and two guard metrics, for example average commute time, plus safety incidents and cost.', 'About 5 minutes'],
    ['3. Inputs', 'List the data and systems you would need and who owns them.', 'About 8 minutes'],
    ['4. Subproblems', 'Split the goal into parts that do not overlap and together cover it. Pick the one with most impact.', 'About 15 minutes'],
    ['5. Walking skeleton', 'Describe the smallest version that works end to end for one user, and how you would test it.', 'About 15 minutes'],
    ['6. Trade offs', 'Say what you would add next, what could go wrong and what you chose not to do.', 'About 7 minutes'],
    ['Your questions', 'Ask the interviewer about the team and the work.', 'About 5 minutes']])}
<h3>The clock</h3>
<p>60 minutes sounds like a lot. Look at how it is divided up: after ten minutes the question must be clear, and it must be clear how success is measured. After 33 you should have picked one part and said why this one. If at half time you are still drawing an overview of all the possibilities, you will not get to the end.</p>
<p>Put your watch on the table. Nobody minds. It looks as if you were used to working with time.</p>
{viz('fdintdecomp')}
<h3>Six stages in New York</h3>
<p>In the animation the traffic of a whole city lies in front of you. The strong answer gets two points at each stage, twelve all in all. Read them one after the other: who does it serve, one number and two that guard it, which data and who owns them, one part with a reason, the smallest thing that works from beginning to end, and what can go wrong.</p>
<p>Now choose another problem and set &ldquo;Clarify&rdquo; to skip. Everything after it hangs in the air. One solves something, beautifully, and it was not asked for.</p>
<p>Then type in a task of your own. The best practice is with everyday things: the queue at the canteen, the lost property office, the bicycles at the station.</p>
{deep('When to stop clarifying', '<p>Clarifying is the start, not the round. After about five minutes, or three or four answers, say your assumptions out loud and move on: I will assume the goal is shorter commutes for people who drive, measured as average door to door time, and that we cannot change the roads themselves. The interviewer can correct an assumption. Asking question after question without committing looks like avoiding the problem.</p>')}
<h3>The five-minute mark</h3>
<p>There is a kind of person who asks questions for 20 minutes, one after the other, all clever. They think that this is thorough. For the person opposite it feels as if they were afraid of beginning.</p>
<p>Say it out loud: &ldquo;I am now assuming that …, please correct me if this is wrong.&rdquo; Then you have decided, and nevertheless the door is open.</p>
{script('Pushback in the decomposition round', [
    ['Interviewer', 'Design a system to improve traffic in New York City.'],
    ['You', 'Let me restate it: reduce the time people lose in traffic. Who is the user here, the city traffic office or drivers?'],
    ['Interviewer', 'The city traffic office.'],
    ['You', 'Then I will measure average delay at the 100 busiest junctions, with accident counts and cost as guard metrics. I will assume we can change signal timings but not build roads.'],
    ['Interviewer', 'Why junctions and not the whole network?'],
    ['You', 'Because signal timing is the lever the office controls today, and delay at junctions is where we can measure the effect within weeks. Network wide routing is a later phase.'],
    ['Interviewer', 'The signal data is ten years old and half the sensors are broken.'],
    ['You', 'Then the first subproblem is data: which junctions have working sensors. I would start the skeleton with those, and send a list of broken ones to the office as a quick win.']])}
<h3>When they take something away from you</h3>
<p>Look at the last pair of lines. Half of the sensors are broken. This is not a trap and not a &ldquo;wrong&rdquo;. It is a gift: it is what your real life will look like. The answer does not defend the old plan. It bends it: then we begin with those that work, and the list of the broken ones is the first thing the office gets from us.</p>
<p>Exactly this is what somebody wants to see. What you do when the ground moves.</p>
{see('fde', 'fd-decomp', 'Problem decomposition', 'The decomposition chapter teaches logic trees, Fermi estimates, inputs and owners and the walking skeleton in full, with a bank of practice prompts.')}
''', kw=['decomposition round', 'Palantir decomposition', 'clarify', 'metrics', 'walking skeleton', 'trade offs', 'pushback', 'assumptions'])

K.lesson('coding', 'Under-specified coding: paginated APIs and the SQL screen', f'''
<h3>The photo album with pages</h3>
<p>You want to have all the photos of a holiday. The album shows 20 at a time. You click on &ldquo;next&rdquo;. Once it hangs, and you click again. Then somebody uploads three more, everything moves along, and one appears twice. At the end you have 214 photos, two of them the same, and you are not sure whether one is missing.</p>
<p>Everybody has done this at some point. In the interview you are to teach it to a computer.</p>
{table(['Question to ask before you code', 'Why it matters'], [
    ['Is paging by page number, offset or cursor', 'Offsets shift when records are added, cursors do not'],
    ['What does the last page look like', 'Your loop needs a clear stop: no next cursor, or an empty page'],
    ['Which errors can happen, and is there a rate limit', 'Retry 429 and 5xx with a wait, never retry a 400 or 403'],
    ['Can records repeat or change while I page', 'De-duplicate by id, and decide which version wins'],
    ['How many records in total', '23 or 23 million changes the design: memory, streaming, checkpoints'],
    ['Does the order matter', 'Keep the API order or sort at the end']])}
<h3>Six questions before the first line</h3>
<p>The task will be formulated vaguely: &ldquo;Get all the records.&rdquo; This is intentional. If you start straight away, you have already lost points without noticing it. Ask about the end: how do I recognise the last page? Ask about errors: which ones are there, and what does one do? Ask about the quantity: 23 or 23 million?</p>
<p>For each question there is a line of code later on. This is how you can check yourself: if a question does not change anything in the program, it was only for show.</p>
{run('paginate')}
<h3>23, 23, 7</h3>
<p>Three numbers in the output, and each says something. 23 records. 23 different ones, so none twice. 7 calls: five pages, and two of them were asked a second time since they had failed.</p>
<p>If it said 27 and 23, you would have duplicates. If it said 23 and 5, you would have been lucky. Say these numbers out loud before you run it. &ldquo;I expect seven calls.&rdquo; If this is right, then you do not have to explain to anybody that you understood it.</p>
{steps('What the graders look for in this round', [
    '<b>Questions first</b>: you asked about paging style, errors and size before typing.',
    '<b>A stop you can trust</b>: the loop ends on no next cursor and has a hard page limit.',
    '<b>Safe retries</b>: only on 429 and 5xx, with a wait from Retry-After or a growing backoff.',
    '<b>Correct output</b>: no duplicates, nothing missing, order kept.',
    '<b>Talk while you code</b>: say what you are doing and what you would add with more time.'])}
{ts('paginate.ts', PAGE_TS, {2: 'One page of the response: a status, the items and the next cursor.', 10: 'Pages 2 and 4 fail once with 503, so the retry path runs.', 11: 'Each page repeats the last item of the page before, so de-duplication matters.', 16: 'A Set keeps each id once and keeps the first order it saw.', 21: 'Retry the same cursor, but give up after maxRetries.', 31: 'Prints 23 records, 7 calls (5 pages plus 2 retries) and last id 23.'})}
<h3>Talk</h3>
<p>The most common mistake is not in the code. Somebody types for 15 minutes in silence. The person opposite sees a back and does not know whether it is concentration or despair.</p>
<p>Say what you are doing, in half sentences. &ldquo;Now the retry, but only with these two errors, otherwise we would be asking the same wrong thing again and again.&rdquo; It feels strange. Practise it at home with somebody who does not understand anything about it.</p>
{deep('The SQL screen', '<p>Palantir\u2019s HackerRank screen is reported to include SQL. FDE SQL questions are rarely clever. They test joins, grouping and the traps that bite at a real customer: a LEFT JOIN that silently becomes an inner join, NULLs in a SUM, and counting rows twice after a join to a many side table. Read the question twice, write the expected rows by hand for a tiny example, then write the query.</p>')}
{run('sqlscreen')}
<h3>The missing West</h3>
<p>The two results are almost the same. South 200, North 100. In the second there is also: West 0. In the first the West is missing, and nothing tells you so. There is no error. There is only a region about which nobody says anything any more.</p>
<p>With a real customer there would be a meeting, somebody from the West would be sitting there, and their row would be missing. One word in the wrong place, WHERE instead of ON.</p>
{cfg('revenue_by_region.sql', """SELECT c.region,
       COALESCE(SUM(o.amount), 0) AS revenue
FROM customers c
LEFT JOIN orders o
       ON o.customer_id = c.id
      AND o.status = 'paid'
GROUP BY c.region
ORDER BY revenue DESC, c.region;""", {2: 'COALESCE turns the NULL sum of a region with no paid orders into 0.', 6: 'The filter sits in ON, so customers without paid orders stay in the result.', 8: 'A second sort key makes ties come out in the same order every time.'}, 'sql')}
{see('python', 'py-api-data', 'APIs and data in Python', 'The Python subject teaches HTTP requests, JSON and paging against real APIs.')}
''', kw=['paginated API', 'cursor', 'retry', 'backoff', 'Retry-After', 'de-duplicate', 'coding round', 'SQL screen', 'LEFT JOIN'])

K.lesson('reeng', 'The re-engineering and learning rounds', f'''
<h3>A noise in somebody else&rsquo;s car</h3>
<p>Somebody brings a car to the workshop. &ldquo;It rattles.&rdquo; A bad mechanic opens the bonnet and starts to take things out. A good one says: &ldquo;Let us drive round the block.&rdquo; It rattles when turning left. Only when turning left. Then they already know that it is not the engine.</p>
{story('A double count in a few hundred lines', 'reported, 2026', '<p>Aced reports that Palantir\u2019s re-engineering round asks candidates to debug several hundred lines of code, with a bug such as a hash map that counts something twice. The learning round reportedly asks candidates to extend an unfamiliar library, for example a multithreaded package installer. These are single vendor reports, so read them as the style of the round, not the exact questions.</p>', 'https://www.aced.io/guides/palantir-forward-deployed-engineer-interview')}
{steps('Debugging code you did not write', [
    '<b>Run it</b>: see the wrong output with your own eyes before reading every line.',
    '<b>Write a failing test</b>: the smallest input that shows the bug, with the answer you expect.',
    '<b>Narrow it down</b>: print or step through the path that input takes, and find the first wrong value.',
    '<b>Smallest fix</b>: change as little as possible, then run the test and the old tests again.',
    '<b>Explain</b>: say what the bug was, why it happened and what other places might have the same bug.'])}
<h3>First drive round the block</h3>
<p>It is tempting to read through 300 lines from top to bottom. After 20 minutes you know a lot about the program and nothing about the error. Run it. Look at the wrong number. Then make the smallest case in which it is wrong: two visitors, one of them comes twice.</p>
{run('doublecount')}
<p>The old version says 3, and it should be 2. The reason was a list of &ldquo;already seen&rdquo; that was started afresh for each source. So a person who came through two doors was two persons. The correction is one line moved further up.</p>
<p>And at the end: &ldquo;pass&rdquo;. You are allowed to show this. It is your proof that it no longer rattles.</p>
{steps('Learning a library in 45 minutes', [
    '<b>Read the entry points</b>: the README, the main function and one test. Skip the rest for now.',
    '<b>Run the example</b>: make the existing code work once before changing anything.',
    '<b>Find the seam</b>: the one function where your change belongs, and what you must not change.',
    '<b>Build in small steps</b>: one working step, run, then the next.',
    '<b>Say what you would check with more time</b>: thread safety, error paths, performance.'])}
<h3>45 minutes with a new game</h3>
<p>You are given a box with a board game you do not know, and are told: &ldquo;Invent an additional rule for it.&rdquo; You could read the booklet, all 24 pages. Or you play one round quickly, badly. Then you know where the rule has to go.</p>
<p>With a library it is the same. Start the example. Change something small. Only then think about it.</p>
{run('installer')}
<h3>Three waves</h3>
<p>In the output the packages are installed in groups. First the three that need nothing. Then the two that need these. Then the last. And there is a line at the end that many people forget: what happens if a needs b and b needs a? Without this line the program would wait for ever. &ldquo;dependency loop among: a, b&rdquo;.</p>
<p>If you still have five minutes, then do not build another function. Build this line. It shows that you have thought about the day on which something is wrong.</p>
{field('the rounds that use someone else\u2019s code', [
    ['You cannot find the bug after 15 minutes', 'Say your hypothesis out loud and ask whether a hint is allowed, interviewers want to see your process'],
    ['The code style is ugly', 'Leave it. Fix the bug only, and mention a refactor you would suggest'],
    ['The library has no docs', 'Read its tests, they are the best docs it has'],
    ['You found a second bug', 'Note it, finish the first one, then mention it']])}
<h3>Do not say anything about the style</h3>
<p>The code will be ugly. Probably intentionally. Somebody who sighs in the first five minutes and says &ldquo;I would have written this quite differently&rdquo; has just shown how they will talk about the customer&rsquo;s system. Say nothing, repair it, and at the end one sentence: &ldquo;If we had more time, I would separate this part here.&rdquo;</p>
{see('python', 'py-testing', 'Testing in Python', 'The Python subject teaches unit tests, fixtures and test driven bug fixing in depth.')}
{see('dsa', 'hashing', 'Hashing and hash maps', 'The data structures subject explains how hash maps and sets work, and why a set is the right tool for counting unique items.')}
''', kw=['re-engineering round', 'debugging', 'double count', 'failing test', 'learning round', 'unfamiliar library', 'dependency order'])

K.lesson('design', 'System design and the eval answer', f'''
<h3>Frost at five in the morning</h3>
<p>A fruit grower wants to know whether there will be frost tonight. It sounds simple. But one weather station sends its values every ten minutes, one once an hour in a different format, and one is old and sometimes sends nonsense. And at the end there is a person standing in the yard at five, in the dark, with a phone in a glove. They do not want a graph. They want: &ldquo;Yes, from 4:30, in the lower field.&rdquo;</p>
<p>Whoever talks only about servers here has overlooked the glove.</p>
{table(['Design prompt (reported or common)', 'What a strong answer covers'], [
    ['Ingest JSON, CSV and XML sensor data and show predictions to a non technical user (Palantir, reported)', 'One schema at the edge, validation and a dead letter store for bad rows, a prediction job, a simple screen with confidence and a way to report a wrong prediction'],
    ['A rate limiter for an API (Anthropic, reported)', 'Token bucket or sliding window, where the counters live, what the client sees (429 with Retry-After)'],
    ['A job queue for slow LLM calls (Anthropic, reported)', 'Producers, a durable queue, workers, retries with idempotency keys, a dead letter queue, status for the user'],
    ['Streaming answers to a chat screen (Anthropic, reported)', 'Server sent events, time to first token, cancel, partial failure, logging the full answer at the end'],
    ['An LLM assistant over the customer\u2019s documents (common)', 'Retrieval with permissions, citations, evals, cost per question, what happens when the model is wrong']])}
{steps('A shape for any FDE design answer', [
    '<b>User and outcome</b>: who uses it, what decision it helps, and the one number that shows it works.',
    '<b>Data in</b>: sources, formats, owners, how often, and what happens to bad data.',
    '<b>Core flow</b>: the boxes from input to the user, drawn left to right.',
    '<b>Scale and limits</b>: a back of the envelope size, the slowest step and the rate limits.',
    '<b>Trust</b>: identity, permissions, logs, and how a wrong answer is caught.',
    '<b>Run it</b>: monitoring, the runbook, who owns it after you leave.'])}
<h3>Start with the glove</h3>
<p>Go through the six points, and hold on to the order. First the person and what they decide. Then where things come from. The boxes and arrows only come third. Most people begin with them, since they are good at that, and after 30 minutes somebody asks: &ldquo;And who uses it?&rdquo;</p>
<p>The sixth is what distinguishes you from others: who looks after it when you are gone? In an interview for an ordinary job hardly anybody asks this. Here you score points with it, as it is half of the work.</p>
{script('The eval answer, rehearsed to two minutes', [
    ['Interviewer', 'How do you know your AI system is actually working?'],
    ['You', 'I agree what working means with the customer before I build. For a claims assistant that was: the right category on 90 percent of a 300 email set the claims lead labelled, and no wrong refund advice at all.'],
    ['You', 'I run that eval set on every change of prompt, model or data, like unit tests, and I keep the failures as new cases.'],
    ['You', 'In production I watch three things: the same quality checks on a sample of real traffic, user signals such as edits and thumbs down, and drift in the inputs.'],
    ['You', 'And the business number. Time to first read fell from about 9 days to 1. If the evals pass but that number does not move, it is not working.']])}
<h3>Four sentences and a number at the end</h3>
<p>&ldquo;How do you know that it works?&rdquo; With AI systems this question always comes. Listen to how the answer is constructed. First: agreed beforehand with the customer what good means. Then: checked at each change. Then: watched in operation. And at the end the business number, with a sentence that not many dare to say: &ldquo;If the evals pass but that number does not move, it is not working.&rdquo;</p>
<p>Learn the structure, not the words. The numbers have to be yours. If you do not have any yet, take those from the little public project, and say so.</p>
{note('OpenAI\u2019s FDE loop is reported to centre on this question. The answer above is a made up example. Use a real project of your own with real numbers when you can.', 'tip')}
<h3>Do the sum out loud</h3>
<p>At some point somebody asks: &ldquo;And will it hold?&rdquo; Then calculate: 600 stations, six values an hour, that is 3,600 an hour, one a second. Every computer can do this. Now you do not have to talk about queues, and you have saved ten minutes.</p>
<p>Rough is enough. The person opposite wants to see that you check before you build something large.</p>
{see('fde', 'fd-sysdesign', 'System design for customer load', 'Sizing, latency budgets, queues, rate limits and safe retries, the building blocks of these design rounds.')}
{see('fde', 'fd-evals', 'Evals the customer signs', 'How to build the eval set with the customer, agree the bar and keep it running after launch.')}
''', kw=['system design round', 'sensor data', 'rate limiter', 'job queue', 'streaming', 'eval answer', 'how do you know it works'])

K.lesson('case', 'The customer case round and a mock discovery call', f'''
<h3>At the doctor&rsquo;s for the first time</h3>
<p>&ldquo;I have a headache.&rdquo; The first doctor writes out a prescription while you are still talking. The second asks: &ldquo;Since when? Where exactly? What were you doing before? What have you already taken?&rdquo; And then: &ldquo;So since Tuesday, always in the evening, always behind the left eye, and you have had new glasses since Monday.&rdquo; You had completely forgotten about the glasses.</p>
{note('A customer role play is not a named round in any source found for this course. Customer skills are reported inside case study rounds, the Databricks customer side workshop and behavioural questions. Practise it as a mock call because it trains all of them.', 'tip')}
{table(['Part of the call', 'What a strong candidate does', 'What loses points'], [
    ['Opening, 2 minutes', 'Thanks them, states the goal of the call and the time', 'Starts with a product pitch'],
    ['Questions, 15 minutes', 'Asks about past events and numbers: the last time it went wrong, how often, how long', 'Asks would you use, or leading questions'],
    ['Listening', 'Follows up on a surprising answer, writes their words down', 'Moves to the next prepared question regardless'],
    ['Summary, 3 minutes', 'Plays back the problem, the number and the owner, and asks if it is right', 'No summary, or a summary of the solution'],
    ['Next step, 2 minutes', 'Proposes one concrete next step with a date, such as shadowing a user', 'A vague we will follow up']])}
<h3>Two minutes before the end</h3>
<p>The row that decides most is the fourth: say it back. &ldquo;Let me play this back.&rdquo; Nearly everybody forgets it when they are nervous. And the person opposite waits for it, for they want to know whether you were listening or just thinking about your next question.</p>
<p>Set yourself a mark. When three minutes are left, you stop asking, no matter how good the next question would be.</p>
{run('discgrade')}
<h3>Plus four and minus four</h3>
<p>The program gives points to five questions. &ldquo;Walk me through the last time&rdquo;: plus four. It asks for something that really happened. &ldquo;How many a week&rdquo;: plus two, a number. &ldquo;Would you use a tool that …&rdquo;: minus two. Everybody says yes to that, out of politeness. &ldquo;Don&rsquo;t you think that our product …&rdquo;: minus four. This is not a question.</p>
<p>In the end this conversation has minus one. Two good questions, and three bad ones have used them up again. Write down ten questions of your own and see which ones survive.</p>
{script('A mock discovery call, made up company', [
    ['Customer', 'Our claims team is drowning. We need AI.'],
    ['You', 'Thank you for the time. In the next 20 minutes I would like to understand where claims get stuck, so we pick the right first step. Can you walk me through the last claim that got stuck?'],
    ['Customer', 'Last Tuesday a flood claim sat in the shared inbox for 11 days. Nobody saw it.'],
    ['You', 'How many claims come into that inbox in a week, and how many wait more than five days?'],
    ['Customer', 'About 2,000 a week. I would guess a quarter wait that long.'],
    ['You', 'What do people do today to find the urgent ones?'],
    ['Customer', 'Two handlers skim the subject lines every morning.'],
    ['You', 'Let me play that back. About 500 claims a week wait more than five days because urgent ones are hard to spot in a shared inbox, and two handlers spend their mornings skimming. Is that right?'],
    ['Customer', 'Yes, exactly.'],
    ['You', 'Could I sit with those two handlers on Thursday morning to watch how they do it? Then I will send a one page note with options by Monday.']])}
<h3>He says &ldquo;AI&rdquo;, and she does not react to it</h3>
<p>The customer says: &ldquo;We need AI.&rdquo; In the whole conversation she never comes back to it. Not once. She asks about the last case that got stuck. Eleven days. How many a week? 2,000, a quarter. What do people do today?</p>
<p>Then she plays it back, with his numbers. &ldquo;Yes, exactly.&rdquo; With this sentence she has won, and she has not yet suggested anything.</p>
{field('the case round', [
    ['The interviewer gives almost no information', 'Keep asking about past events and numbers, and say your assumptions'],
    ['The customer asks for a feature in the first minute', 'Note it, then ask what happened that made them want it'],
    ['The customer gets impatient', 'Summarise what you have, then ask the one question that matters most'],
    ['You do not know their industry', 'Say so, and ask them to teach you the words they use']])}
<h3>If you do not know the industry</h3>
<p>You sit opposite somebody who plays a hospital manager, and you know hospitals from having had your tonsils out. Say so. &ldquo;I have never worked in this area. What do you call the moment when a patient is handed over?&rdquo; You get the right word, and from then on you use it. It is what you would do in reality.</p>
{see('fde', 'fd-discover', 'Discovery and shadowing', 'The Mom Test, jobs to be done, shadowing and counting the pain, in full.')}
''', kw=['case round', 'customer role play', 'mock discovery call', 'question quality', 'Mom Test', 'listening', 'play back'])

K.lesson('behave', 'The behavioural bank, with worked answers', f'''
<h3>Grandfather and the story about the bear</h3>
<p>Grandfather tells how he met a bear. He begins with the weather, comes to the car he had at the time, to his friend Karl, to Karl&rsquo;s wife. After six minutes the bear has not appeared. Grandmother tells the same story: &ldquo;We were alone in the hut. He wanted to go and get wood. The bear was sitting on it. He threw his hat at it and ran. We never got the hat back.&rdquo;</p>
<p>Four sentences. One can remember all of them.</p>
{viz('fdintstar')}
<h3>Which of the four parts is missing</h3>
<p>In the animation somebody&rsquo;s answer is examined. The scene: 22 words. The aim: there. What you did: four times &ldquo;I&rdquo;, no &ldquo;we&rdquo;. The result: has a number. 92 words, 37 seconds.</p>
<p>Now choose the weak one. The same thing happened, but it is told as if nobody had done anything. &ldquo;We talked about it and then it worked out.&rdquo; The person opposite now does not know what your part in it was, and they cannot ask, as it would be impolite.</p>
<p>Type in one of your own. Most people have the first part too long and the last one missing.</p>
{table(['Question (from common FDE prep course titles)', 'What it tests', 'Worked answer in short (a made up example)'], [
    ['Tell me about pushing back on scope and deadlines', 'Saying no with numbers, offering options', 'S: 9 working days to go-live, the customer added a portal. T: keep the date without breaking quality. A: I estimated the forecast at about 7 days and the portal at about 6, so 13 days of work into 9. I offered three options: the forecast now and the portal 2 weeks later, a 2 day minimal portal, or move the date. R: they chose the first option, go-live held, the portal shipped 12 days later.'],
    ['A customer pushing the statement of work', 'Holding the fence kindly, change requests', 'S: a sponsor asked for 3 extra reports in week 4. T: protect the signed scope. A: I wrote a change request with effort and impact on the date, and asked which current item could move. R: one report was swapped in, two went to phase 2 as a paid change.'],
    ['Owning a failure in production', 'Ownership, calm under pressure, learning', 'S: my sync job doubled 1,200 invoices overnight. T: stop the harm and fix it. A: I paused the job within 10 minutes, told the customer\u2019s finance lead myself, removed duplicates with a script we reviewed together and added an idempotency key. R: fixed the same day, no payment went out twice, and the key became a product default.'],
    ['A difficult customer or stakeholder', 'Empathy, finding the real concern', 'S: the head of IT blocked our access for 3 weeks. T: get unblocked without going over his head. A: I asked what worried him, learned his team would be paged for our service, and offered a runbook and on call from our side for the first month. R: access in 4 days, he later sponsored the second use case.'],
    ['Conflicting priorities between two accounts', 'Judgement, raising load early', 'S: two customers had launches in the same week. T: avoid failing both. A: I listed both with their risks to my manager and proposed a colleague for one, with a handover call. R: both launched on time.'],
    ['Why FDE, not software engineer', 'Motive and self awareness', 'S: I was the engineer who kept getting pulled into customer calls. T: decide what work I wanted. A: I took a 3 month onboarding project for a hospital and loved owning the outcome. R: their discharge forms took 40 percent less time, and I asked to move to the FDE team.']])}
<h3>Six stories, not 60 answers</h3>
<p>You cannot prepare for every question. But you can know six stories well. The one about the project that was too big. The one about the mistake. The one about the difficult person. When the question comes, you choose the one that fits best and turn it a little.</p>
<p>Tell each one out loud, to somebody, three times. Not learn it by heart. After the third time it has got shorter without your doing anything, and the good places have stayed.</p>
{tmpl('A STAR story card', """Question it answers: pushing back on scope and deadlines
Situation (2 sentences): Made up insurer, 9 working days to go-live. The sponsor added a customer portal.
Task (1 sentence):      Keep the date without cutting quality.
Action (most of it):    - Estimated: forecast about 7 days, portal about 6, so 13 days into 9.
                        - Wrote three options with dates and risks on one page.
                        - Walked the sponsor through them in a 15 minute call.
Result (with a number): Forecast live on day 9, portal shipped 12 days later, no overtime.
What I learned:         Put the options in writing before the meeting, not during it.
Length:                 about 250 words, under 2 minutes spoken
""")}
<h3>The story about the mistake</h3>
<p>There will be a question about something that went wrong. The worst answer is: &ldquo;I am sometimes too much of a perfectionist.&rdquo; The second worst is a mistake that was really made by others.</p>
<p>Take a real one, in which it was you. 1,200 invoices twice. Say what you did in the first ten minutes, who you called yourself, and what is different today because of it. People who have responsibility do not listen to such a story with disapproval. They have one of their own.</p>
{deep('Making stories land', '<p>Say I, not we, for the actions you took, while giving the team credit for the rest. Put a number in the result: days, hours, percent, money, users. Keep each story under two minutes, about 250 to 300 words at a normal speaking pace, and stop so the interviewer can ask a follow up. Have a failure story ready that ends with what you changed. Never invent a story or a number. Interviewers ask follow up questions until a made up story falls apart.</p>')}
''', kw=['behavioural interview', 'STAR', 'pushback story', 'owning a failure', 'difficult stakeholder', 'conflicting priorities', 'worked answers'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What preparation is worth</h3>
<p>An example calculation. An interview process takes four to six weeks and maybe 25 hours of your time, including holidays taken for it. If you go in unprepared and drop out, then many companies ask you to wait half a year.</p>
<p>Preparation: six stories at an hour each, ten small programming tasks, four times taking a big problem apart, two conversations played with a friend. About 30 hours, spread over five weeks one hour a day. More than half of it will be useful to you in the job too, even if this one comes to nothing.</p>
<h3>A second example: the ferry ticket seller from Ancud</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Ignacio Barría lived in Ancud, at the north of the island of Chiloé in Chile. He had been selling ferry tickets, then he had written the program with which the tickets are sold, and now he was in the running for a job at a company in Santiago. First conversation in five weeks.</p>
<p>His cousin Paula was a nurse and knew nothing about programming. For this very reason he asked her. On Tuesdays and Thursdays she sat opposite him with a cup of tea and a list of questions.</p>
<p>On the first evening she asked: &ldquo;Tell me about something that went wrong.&rdquo; He talked for nine minutes. She looked at the clock and said: &ldquo;I still do not know what went wrong.&rdquo; It had been about the summer when the program had sold 80 tickets twice.</p>
<p>By the third week it was a minute and a half. &ldquo;On 4 February we had 80 people too many on the jetty. It was my error. I went out and told them myself. 50 went with the next one, 30 got their money back. Since then a seat is locked before somebody pays.&rdquo; Paula put her cup down. &ldquo;You went out yourself?&rdquo; He had always left this out.</p>
<p>For the big problem she said: &ldquo;Improve the waiting time in our emergency department.&rdquo; He started drawing screens. She let him do it for ten minutes and then said that they did not have anybody who had time to look at a screen. After that he always asked first about who would be using it.</p>
<p>The conversation came. The task was: get all the entries from an interface. He asked four questions. The woman opposite, Señora Riquelme, nodded at the third. Then he said: &ldquo;I expect nine calls.&rdquo; There were eleven. He stopped, looked, and said: &ldquo;There are two more errors than I thought, so it waits and tries again. That is right.&rdquo; She wrote something down.</p>
<p>At the end she asked about something that had gone wrong. He told the one about the jetty. She asked what the people had said. He thought about it. &ldquo;One gave me his umbrella.&rdquo;</p>
<p>He got the job. Later he saw what she had written at the time. There were only two words. &ldquo;Went out.&rdquo;</p>
<h3>A wrong belief: they want the right answer</h3>
<p>At school there was a solution, and it was at the back of the book. So one thinks that in the interview it is about guessing it.</p>
<p>With most of these questions there is none. Nobody can fix New York&rsquo;s traffic in an hour. The person opposite has asked the question 40 times and heard 40 different answers, and twelve of them were good.</p>
<p>They are looking at something else. Whether you ask before you run. Whether you notice when you are wrong, and what your face does then. Whether they would want to sit at a customer&rsquo;s with you on a bad Thursday. If you get stuck, then say where. This is not the moment in which you lose. Often it is the first one that they find interesting.</p>
<h3>What you should take with you</h3>
<p>Ask which rounds there will be. Before each solution comes a question, and before each program a number that you expect. Drive round the block before you open the bonnet. Start with the glove. Play it back before you suggest anything. Six stories, each with an &ldquo;I&rdquo; and a number. And practise with somebody who understands nothing about it.</p>
<p>Something for today: tell somebody about a mistake of yours, in under two minutes. Then ask them what they still remember. Whatever they leave out, you can leave out too.</p>
{recap([
    '<b>The loop</b>: as reported, a recruiter screen, a coding screen or take home, then rounds of decomposition, coding, re-engineering, learning, system design, case study and behavioural.',
    '<b>Take home</b>: read and write assumptions, build one thin path, add tests and a small eval, write a README with trade offs and what you left out.',
    '<b>Decomposition</b>: clarify, metrics, inputs, subproblems, walking skeleton, trade offs. Stop clarifying after about five minutes and state assumptions.',
    '<b>Coding</b>: ask about paging style, errors and size, stop on no next cursor, retry only 429 and 5xx, de-duplicate by id. In SQL, mind LEFT JOIN filters and NULLs.',
    '<b>Other people\u2019s code</b>: run it, write a failing test, make the smallest fix, explain it. Learn a library through its entry points and tests.',
    '<b>Design and evals</b>: start from the user and the outcome. Answer how you know it works with an agreed eval set, checks on live traffic and the business number.',
    '<b>Case and behavioural</b>: ask about past events and numbers, play back what you heard. Tell STAR stories with I and a number.'],
    'Hand over and grow 6.7: the capstone, a full simulated engagement.')}
{ladder(
    '<p>An FDE interview tests coding, thinking out loud and talking to customers, one round at a time.</p>',
    '<p>Solve the paginated fetch with retries, fix a double count with a failing test, and answer a case with good questions.</p>',
    '<p>Run a full decomposition with metrics and a walking skeleton, design for a non technical user and give a rehearsed eval answer.</p>',
    '<p>Interview others: write the rubric for each round, calibrate interviewers and judge signal from noise in a loop.</p>')}
{grow('Practise the paginated fetch until it works first time.', 'Run a timed decomposition and a mock discovery call with a friend.', 'Run a full mock loop and give feedback to another candidate.')}
{lab('Run your own mock loop', 'Set a timer for each round. Write the paginated fetch from memory in 30 minutes, then change the fake API so page 3 returns a 400 and check your code stops. Do one decomposition prompt from the practice bank out loud in 45 minutes. Ask a friend to play the customer in the mock discovery call and score your questions with the grader program. Write three STAR story cards and check each one with the STAR animation.')}
{files('Two tasks: collect every item from a set of linked pages without duplicates, and fix a report that counts the same visitor twice.')}
''', kw=['summary', 'recap', 'interview prep', 'mock loop'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'In the decomposition round, what do you do first?', ['Write code', 'Restate the goal and ask who it is for and what better means', 'Draw a database schema', 'Name a cloud provider'], 1, 'Before splitting.', 'Clarify the goal and success before breaking it into parts.')
K.quiz('e', 'When should a paginated fetch loop stop?', ['After 10 pages always', 'When the response has no next cursor, with a hard page limit as a safety stop', 'When the first error appears', 'Never'], 1, 'The API tells you.', 'No next cursor ends the loop, and a page limit stops a broken cursor from looping forever.')
K.quiz('e', 'What does STAR stand for?', ['Start, Talk, Ask, Repeat', 'Situation, Task, Action, Result', 'Story, Theme, Answer, Review', 'Skill, Time, Aim, Reward'], 1, 'Four parts of a story.', 'Spend most time on the Action and end with a number in the Result.')
K.quiz('m', 'Which responses should a fetch loop retry?', ['400 and 403', '429 and 5xx, with a wait', 'Every error', 'Only 200'], 1, 'Retry what may succeed later.', 'A 400 or 403 will fail again, so retrying only adds load.')
K.quiz('m', 'An API repeats one record at the start of each page. What must your code do?', ['Nothing', 'De-duplicate by id and keep the order', 'Sort by name', 'Stop at the repeat'], 1, 'Same id twice.', 'A set of seen ids removes the repeats without losing records.')
K.quiz('m', 'A LEFT JOIN query filters o.status in WHERE. What happens to customers with no paid orders?', ['They show with 0', 'They disappear, because the WHERE filter removes the NULL rows', 'The query fails', 'They show twice'], 1, 'NULL is not paid.', 'Put the filter in the ON clause to keep them.')
K.quiz('m', 'In the re-engineering round, what comes right after you see the wrong output?', ['Rewrite the program', 'Write the smallest failing test that shows the bug', 'Change the style', 'Ask for a new question'], 1, 'Prove it first.', 'A failing test pins the bug down and proves the fix later.')
K.quiz('h', 'You have asked clarifying questions for 8 minutes. What should you do?', ['Keep asking', 'State your assumptions out loud and move on to metrics and subproblems', 'End the round', 'Start coding'], 1, 'Commit.', 'The interviewer can correct an assumption, but endless questions look like avoiding the problem.')
K.quiz('h', 'Which discovery question is strongest?', ['Would you use a tool that sorts claims?', 'Walk me through the last claim that got stuck.', 'Don\u2019t you think our product would help?', 'Is the process slow?'], 1, 'Past behaviour.', 'Questions about real past events give facts, not polite opinions.')
K.quiz('h', 'Which loop details in this chapter come from the employers themselves?', ['All of them', 'None, they are reported by one interview preparation company', 'Only Palantir\u2019s', 'Only OpenAI\u2019s'], 1, 'Check the source.', 'Ask your recruiter for the current format, loops change.')
K.quiz('h', 'A take home has a 5 hour budget and you are at hour 4 with half the features. Best move?', ['Work all night', 'Make the thin path work end to end and write what is missing in the README', 'Submit nothing', 'Copy a solution'], 1, 'Working beats complete.', 'Graders value a working path and honest notes over half built features.')
K.quiz('x', 'Interview: how do you know your AI system is actually working?', ['It feels right in demos', 'An eval set agreed with the customer before the build, run on every change, checks on live traffic and the business number moving', 'The model is the newest one', 'Nobody has complained'], 1, 'Agreed, repeated, measured.', 'Evals are the gate, live checks catch drift, and the business number proves value.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'An API holds 23 records and returns 5 per page. How many pages must you fetch?', '5', 'Round up.', ['23 / 5 = 4.6.', 'A part page is still a page, so round up.', eq('5 pages')], check=5)
K.calc('e', 'Your fetch needs 5 pages and 2 of them fail once and succeed on the retry. How many calls does it make?', '7', 'Pages plus retries.', ['Pages: 5 calls.', 'Retries: 2 more calls.', eq('5 + 2 = 7 calls')], check=7)
K.calc('m', 'A retry waits 1, 2, 4 and then 8 seconds, doubling each time. How long does it wait in total over 4 retries?', '15', 'Add the waits.', ['The waits are 1, 2, 4 and 8.', '1 + 2 + 4 + 8.', eq('15 seconds')], check=15)
K.calc('m', 'A 60 minute decomposition round spends 5 minutes clarifying, 5 on metrics, 8 on inputs, 15 on subproblems, 15 on the skeleton and 7 on trade offs. How many minutes are left for your questions?', '5', 'Subtract the stages.', ['Stages: 5 + 5 + 8 + 15 + 15 + 7 = 55.', '60 &minus; 55.', eq('5 minutes')], check=5)
K.calc('m', 'You speak at about 150 words a minute and want a STAR story of 2 minutes. About how many words is that?', '300', 'Rate times time.', ['150 words a minute.', '150 &times; 2.', eq('300 words')], check=300)
K.calc('h', 'Nine working days remain. The forecast needs about 7 days and the new portal about 6. How many days over the deadline is doing both?', '4', 'Total work minus days left.', ['Total work: 7 + 6 = 13 days.', 'Days left: 9.', eq('13 &minus; 9 = 4 days over')], check=4)
K.calc('h', 'A take home has a 5 hour budget and you plan 50 percent of it for building the thin path. How many hours is that?', '2.5', 'Share of the budget.', ['50 percent is 0.50.', '5 &times; 0.50.', eq('2.5 hours')], check=2.5)
K.calc('h', 'A buggy report counts 3 visitors on a day that really had 2. By what percent does it over count?', '50', 'Extra over the true value.', ['Extra: 3 &minus; 2 = 1.', '1 / 2 = 0.5.', eq('50 percent over')], check=50)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('pages', 'e', 'Collect every item from linked pages',
         '<p>Write <code>collect(pages)</code>. <code>pages</code> is a dictionary from a cursor to a page, and each page is <code>{"items": [...], "next": cursor or None}</code>. Start at cursor <code>"0"</code>, follow <code>next</code> until it is <code>None</code>, and return every item once, in the order first seen.</p>',
         '''
def collect(pages):
    # your code here
    pass
''', [('collect({"0": {"items": [1, 2], "next": "a"}, "a": {"items": [2, 3], "next": None}})', [1, 2, 3]),
      ('collect({"0": {"items": [], "next": None}})', []),
      ('collect({"0": {"items": [5], "next": "x"}, "x": {"items": [6, 7], "next": "y"}, "y": {"items": [7, 8], "next": None}})', [5, 6, 7, 8])],
         '''
def collect(pages):
    out, seen, cursor = [], set(), "0"
    while cursor is not None:
        page = pages[cursor]
        for item in page["items"]:
            if item not in seen:
                seen.add(item)
                out.append(item)
        cursor = page["next"]
    return out
''', 'Keep a set of items already seen next to the list you return.', '<p>The same loop, with retries and a page limit added, is the classic FDE coding screen.</p>')
K.assign('visitors', 'm', 'Fix the double count',
         '<p>The starter code counts a visitor twice when the same person appears in two sources on the same day. Fix <code>unique_daily(sources)</code> so it returns a dictionary from day to the number of different users seen that day across all sources. Each source is a list of <code>(user, day)</code> pairs.</p>',
         '''
def unique_daily(sources):
    counts = {}
    for source in sources:
        seen = set()
        for user, day in source:
            if (user, day) not in seen:
                seen.add((user, day))
                counts[day] = counts.get(day, 0) + 1
    return counts
''', [('unique_daily([[("ana", "d1"), ("ben", "d1")], [("ana", "d1"), ("cy", "d2")]])', {'d1': 2, 'd2': 1}),
      ('unique_daily([])', {}),
      ('unique_daily([[("ana", "d1"), ("ana", "d1")]])', {'d1': 1}),
      ('unique_daily([[("a", "d1")], [("a", "d2")], [("a", "d1")]])', {'d1': 1, 'd2': 1})],
         '''
def unique_daily(sources):
    counts, seen = {}, set()
    for source in sources:
        for user, day in source:
            if (user, day) not in seen:
                seen.add((user, day))
                counts[day] = counts.get(day, 0) + 1
    return counts
''', 'Look at where the set of seen pairs is created.', '<p>Moving one line fixes it. That is what the re-engineering round rewards: find the one wrong line, prove it with a test, change only that.</p>')

K.must('The loop', 'As reported: a screen or take home, then decomposition, coding, re-engineering, learning, system design, case and behavioural rounds. Ask the recruiter for the current format.')
K.must('Decomposition', 'Clarify, metrics, inputs, subproblems, walking skeleton, trade offs. State assumptions after about five minutes.')
K.must('Paginated fetch', 'Ask first, stop on no next cursor with a page limit, retry only 429 and 5xx with a wait, de-duplicate by id.')
K.must('Other people\u2019s code', 'Run it, write a failing test, make the smallest fix, explain. Learn a library through its entry points and tests.')
K.must('Eval answer', 'An eval set agreed before the build, run on every change, checks on live traffic, and the business number.')
K.must('STAR', 'Situation, Task, Action, Result. Say I for your actions, end with a number, stay under two minutes, never invent.')

T = K.topic(
    slug='fd-interview', topic='fd-interview', step=(2, 'Your FDE career', 'fd-g2', 'Career paths, interviews and a full capstone engagement.', 'Expert'),
    title='FDE interviews and the decomposition round', short='FDE interviews', badge='6.6', minutes=60,
    lead='Prepare for every round of an FDE loop as reported: the recruiter screen and take home, the decomposition round, coding with paginated APIs and the SQL screen, re-engineering and learning rounds, system design with the eval answer, the customer case round with a mock discovery call, and a behavioural bank with worked answers.',
    desc='FDE interview, forward deployed engineer interview, decomposition round, paginated API, retry backoff, SQL screen, re-engineering round, learning round, system design, eval answer, mock discovery call, STAR, behavioural questions, take home',
    summary='Every round of an FDE loop: take home, decomposition, paginated coding, debugging, learning, design, case and behavioural.',
    keywords=['FDE interview', 'decomposition round', 'paginated API', 'STAR', 'take home'],
    recap='<p>Practise each round on its own: ask first, build a thin working path, prove it, and tell true stories with numbers.</p>',
    added='2026-12-19')
