# Build and prove 3.1: rapid prototyping on customer data. Checked against Latent Space, "Forward deployed engineer
# best practices" with Vinoo Ganesh (the Parquet viewer story and the Phoenix epoch bug, 2025), The Pragmatic
# Engineer on the FDE role at OpenAI (scoping, validation and delivery phases, 2025), the FastAPI tutorial and the
# Python sqlite3 documentation (December 2026).
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from fdkit import see, ts, cfg, lab, story, field, tmpl, stack

chapter('fd-proto')
K = Kit()

K.code('protoapp', r'''
# A prototype backend with no web framework: a SQLite seed, a stub model and two routes,
# called the way a web server would call them. Swap the stub for the real model later.
import sqlite3

def seed(db):
    db.execute("CREATE TABLE claims (id INTEGER PRIMARY KEY, team TEXT, days_open INTEGER, status TEXT)")
    rows = [(1, "motor", 12, "open"), (2, "home", 40, "open"), (3, "motor", 3, "closed"),
            (4, "travel", 25, "open"), (5, "home", 61, "open")]
    db.executemany("INSERT INTO claims VALUES (?, ?, ?, ?)", rows)

def fake_llm(prompt):
    # a stand in for the model: it reads the numbers in the prompt and writes one sentence
    if "oldest" in prompt:
        claim = prompt.split("oldest:")[1].strip()
        return f"The oldest open claim is {claim}. Call the customer today."
    return "I can only answer questions about open claims in this prototype."

def route_open(db, team):
    rows = db.execute("SELECT id, days_open FROM claims WHERE status = 'open' AND team = ? ORDER BY days_open DESC", (team,)).fetchall()
    return {"team": team, "open": [{"id": i, "days": d} for i, d in rows]}

def route_ask(db, team):
    data = route_open(db, team)
    if not data["open"]:
        return {"answer": "No open claims for this team."}
    top = data["open"][0]
    return {"answer": fake_llm(f"Summarise. oldest: claim {top['id']}, {top['days']} days")}

ROUTES = {"/open": route_open, "/ask": route_ask}

db = sqlite3.connect(":memory:")
seed(db)
for path in ["/open", "/ask"]:
    print(path, ROUTES[path](db, "home"))
print("/ask", ROUTES["/ask"](db, "pets"))
''')

K.code('keeptoss', r'''
# Throwaway or evolutionary? Score five answers about the prototype before writing code
USERS = {"demo": 0, "pilot": 1, "dept": 2}
DATA = {"synth": 0, "sample": 1, "live": 2}
OWNER = {"none": 0, "us": 1, "cust": 2}
SENS = {"none": 0, "internal": 1, "reg": 2}

def keep_or_toss(users, data, weeks, owner, sens):
    score = USERS[users] + DATA[data] + OWNER[owner] + SENS[sens]
    score += 2 if weeks > 12 else 1 if weeks > 4 else 0
    return ("evolve" if score >= 5 else "throwaway"), score

cases = [
    ("Steering group demo", "demo", "synth", 2, "none", "none"),
    ("Pilot for one claims team", "pilot", "sample", 10, "us", "internal"),
    ("Department tool on patient data", "dept", "live", 52, "cust", "reg"),
]
for name, *answers in cases:
    kind, score = keep_or_toss(*answers)
    print(f"{name:32s} score {score:2d} -> {kind}")
''')

K.code('synthrows', r'''
# Synthetic rows that look like the customer's data, with no real person in them.
# Match the shape (columns, types, ranges, blanks) you saw in a sample, not the values.
import random

random.seed(7)
TEAMS = ["motor", "home", "travel"]

def fake_claim(i):
    opened = random.randint(1, 90)
    row = {"id": 1000 + i, "team": random.choice(TEAMS), "days_open": opened,
           "amount": round(random.uniform(200, 9000), 2)}
    if random.random() < 0.2:
        row["amount"] = None   # the real sample had blanks, so the fake data has them too
    return row

rows = [fake_claim(i) for i in range(6)]
for r in rows:
    print(r)
blank = sum(1 for r in rows if r["amount"] is None)
print(f"{blank} of {len(rows)} rows have a blank amount, so the prototype must handle it")
''')

K.code('flags', r'''
# Feature flags keep half built or faked features out of the demo path, and make the fake visible in code
FLAGS = {"real_search": True, "real_login": False, "export": False}

def login(user):
    if FLAGS["real_login"]:
        return f"{user} signed in with the customer's single sign on"
    return f"{user} signed in as a demo user (FAKED: no single sign on yet)"

def menu():
    items = ["Search claims"]
    if FLAGS["export"]:
        items.append("Export to Excel")
    return items

print(login("asha"))
print("Menu:", menu())
faked = [name for name, on in FLAGS.items() if not on]
print("Say in the demo that these are not real yet:", ", ".join(faked))
''')

K.code('swap', r'''
# One interface for the model. The demo can run on the stub with no network,
# and the real client drops in later without touching the screen code.
class StubModel:
    name = "stub"
    def answer(self, question, rows):
        if not rows:
            return "No open claims for this team."
        top = max(rows, key=lambda r: r[1])
        return f"Claim {top[0]} has been open {top[1]} days. Call the customer today."

class RealModel:
    name = "provider-x"   # in the real build this calls the customer approved model
    def __init__(self, online):
        self.online = online
    def answer(self, question, rows):
        if not self.online:
            raise ConnectionError("model endpoint not reachable")
        return "(real model answer here)"

def pick_model(mode, online):
    return StubModel() if mode == "stub" else RealModel(online)

def ask(model, question, rows):
    try:
        return model.name, model.answer(question, rows)
    except ConnectionError:
        return "stub (fallback)", StubModel().answer(question, rows)

rows = [(2, 40), (5, 61), (7, 9)]
for mode, online in [("stub", False), ("real", True), ("real", False)]:
    used, text = ask(pick_model(mode, online), "Which claim first?", rows)
    print(f"mode={mode:4s} online={str(online):5s} -> {used}: {text}")
''')

K.code('debtreg', r'''
# The prototype debt register: every fake, shortcut and hard coded value, listed before the demo
DEBT = [
    ("fake", "Login is a demo user, no single sign on", "high", "before pilot"),
    ("hardcode", "Team list typed into the code", "low", "before pilot"),
    ("shortcut", "No retry when the model times out", "medium", "before pilot"),
    ("fake", "Summaries come from the stub model", "high", "say in demo"),
    ("shortcut", "Synthetic data only, 200 rows", "medium", "say in demo"),
]
WEIGHT = {"low": 1, "medium": 2, "high": 3}

total = 0
for kind, what, risk, when in DEBT:
    total += WEIGHT[risk]
    print(f"{kind:9s} {risk:6s} {when:12s} {what}")
say = [what for kind, what, risk, when in DEBT if when == "say in demo"]
print("debt points:", total)
print("say out loud in the demo:", " | ".join(say))
''')

FASTAPI = '''from fastapi import FastAPI
import sqlite3

app = FastAPI(title="Claims prototype")
db = sqlite3.connect("seed.db", check_same_thread=False)

def fake_llm(prompt: str) -> str:
    return "The oldest open claim is " + prompt.split("oldest:")[1].strip()

@app.get("/open/{team}")
def open_claims(team: str):
    rows = db.execute("SELECT id, days_open FROM claims WHERE status='open' AND team=? "
                      "ORDER BY days_open DESC", (team,)).fetchall()
    return {"team": team, "open": [{"id": i, "days": d} for i, d in rows]}

@app.get("/ask/{team}")
def ask(team: str):
    data = open_claims(team)
    if not data["open"]:
        return {"answer": "No open claims for this team."}
    top = data["open"][0]
    return {"answer": fake_llm(f"oldest: claim {top['id']}, {top['days']} days")}'''

STREAMLIT = '''import sqlite3
import streamlit as st
from models import pick_model

model = pick_model("stub", online=False)
st.title("Oldest open claims (prototype, synthetic data)")
db = sqlite3.connect("seed.db")
team = st.selectbox("Team", ["motor", "home", "travel"])
rows = db.execute("SELECT id, days_open FROM claims WHERE status='open' AND team=? "
                  "ORDER BY days_open DESC", (team,)).fetchall()
st.table([{"claim": i, "days open": d} for i, d in rows])
if st.button("Summarise"):
    st.write(model.answer("Which claim first?", rows))   # one interface, stub or real'''

RUN_SH = '''#!/usr/bin/env bash
# run.sh: start the claims prototype on your laptop with one command
set -euo pipefail
python3 -m venv .venv
. .venv/bin/activate
pip install --quiet fastapi uvicorn
python3 seed.py            # builds seed.db from synthetic rows
export MODEL=stub          # use fake_llm, no key and no network
uvicorn app:app --port 8000 --reload'''

CLIENT_TS = '''// A tiny client for the prototype. fakeFetch stands in for the network so it runs anywhere.
type Claim = { id: number; days: number };
type OpenReply = { team: string; open: Claim[] };

const SEED: Record<string, Claim[]> = { home: [{ id: 5, days: 61 }, { id: 2, days: 40 }], pets: [] };

async function fakeFetch(url: string): Promise<{ ok: boolean; json: () => Promise<OpenReply> }> {
  const team = url.split("/").pop() ?? "";
  return { ok: true, json: async () => ({ team, open: SEED[team] ?? [] }) };
}

async function openClaims(team: string): Promise<string> {
  const res = await fakeFetch(`http://localhost:8000/open/${team}`);
  if (!res.ok) return "The prototype is not running";
  const data = await res.json();
  if (data.open.length === 0) return `${team}: nothing open`;
  const rows = data.open.map((c) => `claim ${c.id} (${c.days} days)`);
  return `${team}: ${rows.join(", ")}`;
}

for (const team of ["home", "pets"]) {
  openClaims(team).then((line) => console.log(line));
}'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('timebox', 'A prototype in days, not months', f'''
<h3>The cardboard kitchen</h3>
<p>A couple is planning a kitchen. For weeks they look at drawings, and everything looks fine. Then on a Saturday morning the kitchen fitter puts a few removal boxes in the empty room. This is the worktop. This is the fridge. &ldquo;Now cook.&rdquo; After two minutes they are standing in each other&rsquo;s way at the sink, and one of them bangs their hip on the box that is meant to be the oven.</p>
<p>The boxes cost nothing, and it took a quarter of an hour. No drawing would have shown it to them.</p>
<p>A prototype is the removal boxes.</p>
{wwh('A rapid prototype is a small, working piece of software built in a fixed short time, usually one to five days, that shows one real workflow on data that looks like the customer\u2019s.',
     'Customers cannot judge a slide. They can judge a screen that answers their own question. A prototype turns a vague ask into concrete feedback, early, while changing course is cheap.',
     'Fix the time box, pick the golden path (the one journey that matters most), build that for real, fake or cut the rest, show it, and decide what happens to the code next.')}
{scene('the claims team', '<p>A made up insurer\u2019s claims team says their old claims sit for weeks and nobody notices. You have until Friday. On Monday you load a sample of claims into SQLite. On Tuesday one screen lists open claims by age and a stub model writes a one line summary. On Wednesday you show three claims handlers, who say the age should count from the last customer contact, not from the opening date. On Thursday you fix it. On Friday the team lead sees her own oldest claims on screen and asks for a pilot.</p>')}
<h3>What happened on Wednesday</h3>
<p>The most valuable moment in this week is not on Friday. It is on Wednesday, when three people say that one has to count from the last contact with the customer. Nobody had written that down. Nobody had kept it quiet either. They only noticed it when they saw a list in which the wrong claims were at the top.</p>
<p>If you had waited until everything was ready, you would have found it out in the third month, with an entire system behind it that counts in the wrong way.</p>
{steps('Time box a prototype', [
    '<b>Fix the date</b>: agree the demo day first. Everything else bends to it.',
    '<b>Write the one question</b>: the prototype answers one question a real user asks, in their words.',
    '<b>Golden path first</b>: build the single journey from data in to answer out before anything else.',
    '<b>Real, fake or cut</b>: each extra feature is built for real if it fits, faked if faking is cheap, or cut.',
    '<b>Show by midweek</b>: put it in front of real users before it feels ready.'])}
{viz('fdprotodays')}
<h3>Eight half days</h3>
<p>In the animation you have four days, so eight half days. The two things on the golden path come first: loading data and answering one real question. After that there are three left. The trend chart just fits in for real. The login does not. It is faked: there is a page with a button, but behind it nobody checks anything.</p>
<p>At the end it says what this means. One risk for the demo, to be written on the first page of your notes. Something that has been faked is not a lie as long as you say so.</p>
<p>Turn off &ldquo;Allow faking&rdquo;. Now the login is missing completely. Then give yourself five days and tick all of it. Not even then does everything fit. This is the normal case, and it is a good thing to have found it out on Monday.</p>
''', kw=['prototype', 'time box', 'rapid prototyping', 'golden path', 'demo day', 'scope'])

K.lesson('kinds', 'Throwaway or evolutionary', f'''
<h3>The napkin and the ground floor</h3>
<p>An architect draws a house on a napkin over dinner. It is a good drawing, everybody at the table sees what is meant. Nobody would come up with the idea of pouring concrete along these lines.</p>
<p>With software somebody does come up with it. The sketch has buttons that one can press. For the customer it already looks like the house.</p>
{versus('Two kinds of prototype', ['', 'Throwaway', 'Evolutionary'], [
    ['Goal', 'Learn fast whether the idea works', 'Become the first version of the real system'],
    ['Data', 'Synthetic or a small copied sample', 'Real data through the proper access path'],
    ['Code', 'One folder, hard coded values allowed', 'Repository, tests on the golden path, config files'],
    ['Lifetime', 'Days to a few weeks', 'Months or years'],
    ['After the demo', 'Deleted on a date you set', 'Hardened, reviewed and handed over']],
    'Pick one on purpose. A throwaway that survives the demo is the most common source of hack debt.')}
<h3>Five questions beforehand</h3>
{viz('fdprotokeep')}
<p>The animation asks five questions, and each gives points. Who will use it. Which data. How long. Who looks after it. How sensitive it is. The pilot for one team gets one point each time, five in all, and this is the line: build it properly.</p>
<p>Look at how harmless every single answer was. &ldquo;Only a team.&rdquo; &ldquo;Only a sample.&rdquo; &ldquo;Only ten weeks.&rdquo; And still taken together it is something that people rely on every day.</p>
<p>Now choose the one off demo. Synthetic data, two weeks, nobody takes it over: throw it away. Then the department. From there try to get below five by only changing one answer. You will not manage it.</p>
{run('keeptoss')}
<p>The program does the same for three cases and says 0, 5 and 10.</p>
{note('Ask the five questions out loud with the customer: who will use it, what data it touches, how long it lives, who looks after it next and how sensitive it is. Their answers often surprise you, for example a demo that the customer plans to show to their regulator.', 'tip')}
<h3>The afternoon that lasted for years</h3>
{deep('Hack debt', '<p>Latent Space tells the story of a script written in one afternoon for a customer of about 100,000 people that the team then maintained for years. That is hack debt: code written as a throwaway that never got thrown away. The defence is simple. Label throwaway code clearly, put a delete date in the README, and if the customer wants to keep it, plan a rewrite as part of the next scope instead of patching the prototype forever.</p>')}
<p>How does something like this happen? Nobody decided it. After the demo somebody said: &ldquo;Could we use it until the proper one is there?&rdquo; That is a reasonable question. And then the proper one did not come, because after all something was there already.</p>
<p>A date helps against this. In the first line of the project it says: &ldquo;Will be deleted on 30 June.&rdquo; If somebody wants to keep it on that day, there is a conversation about it. Without the date there is none.</p>
''', kw=['throwaway prototype', 'evolutionary prototype', 'hack debt', 'keep or toss', 'rewrite'])

K.lesson('golden', 'Golden path first, and the Wizard of Oz', f'''
<h3>The rope across the gorge</h3>
<p>If you want to build a bridge over a gorge, you first shoot a thin rope across. It carries nobody. But then you can pull a thicker one across with it, and with that one an even thicker one. Nobody first builds half of a bridge with beautiful railings.</p>
<p>The golden path is this first rope. From the data to the screen, one question, one answer.</p>
{steps('Build the golden path', [
    '<b>Data in</b>: load a small sample or synthetic rows into SQLite or a CSV.',
    '<b>One query</b>: the single question the user asks, answered with plain code.',
    '<b>One model call</b>: a stub model first, the real model behind the same function later.',
    '<b>One screen</b>: a plain page or notebook that shows the answer. No styling yet.',
    '<b>One test</b>: an automatic check that the golden path still returns the right answer after every change.'])}
<h3>The thin line through everything</h3>
<p>Look at the five steps again and count what is missing. No login. No design. No settings. No second question. What there is goes all the way through.</p>
<p>The fifth step is easily forgotten, a test. It sounds like something for later. But over the next few days you will change a lot in a hurry, and on Thursday night at eleven you want to know whether the one path still works. A single check that is run after each change is worth more here than fifty that nobody starts.</p>
<h3>A person behind the curtain</h3>
<p>Sometimes a part of it does not get finished in time. Then somebody may sit behind the curtain. The user asks a question, and in the next room a colleague looks for the right document and sends it off. For the user it feels like a slow computer.</p>
<p>You learn from this whether anybody asks such questions at all. If in a whole morning there were only four of them, you have just saved three weeks of work on a search.</p>
{field('faking it honestly', [
    ['The model is not approved yet', 'Use a stub that returns realistic canned answers, and say so on screen'],
    ['Search over their documents takes a week to build', 'A person picks the right document behind the scenes during the demo, Wizard of Oz style'],
    ['Single sign on needs IT approval', 'A demo login with a clear FAKED label, behind a feature flag'],
    ['The customer asks if it is all real', 'Answer exactly: which parts are real, which are faked, and what it takes to make them real']])}
{run('flags')}
<h3>Switches instead of memory</h3>
<p>In the program each unfinished thing has a switch. &ldquo;real_login&rdquo; is off, so the demo user is signed in, and it says FAKED next to it. &ldquo;export&rdquo; is off, so it does not even appear in the menu. At the end the program itself says which things you have to mention.</p>
<p>You could also remember this. On Friday, after three short nights, in front of eleven people. It is better if it is written in the code.</p>
{note('Never fake something in a way that hides a risk. A Wizard of Oz demo is for learning what users want. If anyone could leave the room believing the hard part is solved, you have crossed from prototyping into misleading.', 'warn')}
''', kw=['golden path', 'walking skeleton', 'Wizard of Oz', 'stub', 'feature flag', 'end to end'])

K.lesson('data', 'Synthetic data or a sample of real data', f'''
<h3>The crash test dummy</h3>
<p>In a car factory a car is driven into a wall with a doll in it. The doll weighs as much as a person, bends in the same places, has a head of the right weight. It is nobody. This is the reason why you may drive it into the wall forty times a day.</p>
<p>Synthetic data is such a doll. It has the shape of the real data, and nobody can be harmed.</p>
{table(['', 'Synthetic data', 'Sampled real data'], [
    ['Available', 'Today, you make it yourself', 'After access is approved, often days or weeks'],
    ['Risk if copied', 'None, nobody real is in it', 'Personal or secret data can leak'],
    ['Finds real bugs', 'Only the bugs you thought of', 'Blanks, odd codes and broken dates you did not expect'],
    ['Good for', 'Day one, demos to wide audiences, tests', 'Proving the prototype works on their reality'],
    ['Rule', 'Copy the shape, never the values', 'Use the approved path, keep the smallest sample, delete it on time']])}
{run('synthrows')}
<h3>Build in the holes</h3>
<p>Six made up claims with a number, a team, days and an amount. And with two of them there is nothing in the amount. The author of the program did this on purpose. In the real sample there were blanks, so the doll needs them as well.</p>
<p>Most people forget this. They make up tidy rows, since nobody likes to make up mess. Then the prototype runs for a week without a mistake and falls over on the first real row.</p>
{story('A blank date takes down a bank system', '2013', '<p>Vinoo Ganesh told Latent Space about a Palantir deployment at a bank. Blank timestamps in the real data defaulted to the 1970 epoch, which created about 2.3 million keyspaces. The system ran out of memory, and a restart would have needed about 14 TB of RAM. Nobody had tested on real production data. Synthetic data with no blank dates would never have found it.</p>', 'https://latent.space/p/forward-deployed-engineer-best-practices')}
<h3>Where the doll stops helping</h3>
<p>And this is the limit. You can only build in holes that you know of. Nobody at the bank would have thought of making up 2.3 million rows without a time. For things that nobody thought of you need the real world, and so on the first day you submit the request for a real sample, and until it comes you work with dolls.</p>
{note('Getting a sample of real data is a gate of its own, with approvals and rules. The chapter on getting safe access to customer data covers it from the vendor side.', 'tip')}
{see('fde', 'fd-dataaccs', 'Getting safe access to customer data', 'How to ask for, receive, store and delete a real data sample without breaking the customer\u2019s rules.')}
''', kw=['synthetic data', 'sample data', 'test data', 'data shape', 'epoch bug', 'blank values'])

K.lesson('stack', 'A thin UI over a small API', f'''
<h3>The camping stove</h3>
<p>For cooking outdoors one flame is enough. It has one knob, weighs 200 grams and is lit in ten seconds. Nobody carries a kitchen up a mountain in order to make tea.</p>
<p>Choose tools for the prototype like this. One file as a database. A few functions. One page.</p>
{run('protoapp')}
<h3>What the program does</h3>
<p>It creates a database in memory and puts five claims into it. Then there are two ways to ask. &ldquo;/open&rdquo; gives the open claims of a team, sorted by age: claim 5 with 61 days, claim 2 with 40. &ldquo;/ask&rdquo; answers in a sentence. The sentence does not come from a model but from a small function that reads the numbers and puts them into a template.</p>
<p>The third call asks for a team that has nothing. &ldquo;No open claims for this team.&rdquo; It looks unimportant. But in every second demo somebody types in something for which there is nothing, and then there is either a kind sentence or a white screen.</p>
{show('app.py (the same routes in FastAPI, run it on your laptop)', FASTAPI, {1: 'FastAPI turns plain functions into web routes.', 5: 'check_same_thread=False lets the web server use one SQLite file from its worker thread.', 7: 'The stub model. Replace this one function when the real model is approved.', 10: 'A path parameter: /open/home calls open_claims with team set to home.', 17: 'One route can call another plain function, which keeps the prototype small.'})}
{cfg('run.sh', RUN_SH, {3: 'Stop at the first error, so a failed install does not start a broken app.', 7: 'Seed from synthetic rows, so the demo laptop never holds real data unless approved.', 8: 'One environment variable chooses the stub model.', 9: 'reload restarts the server when you save a file, which is handy in a live session.'}, 'bash')}
<h3>The same thing with a real tool</h3>
<p>In the version for your laptop there is hardly anything new. The functions are the same, only now they can be reached from a browser. Look at &ldquo;stub_model&rdquo;. It is one single function, and nothing else in the program knows whether there is a model behind it or not. When the real one is approved, you change five lines, and the page does not notice anything.</p>
{ts('client.ts', CLIENT_TS, {1: 'The browser would call the real fetch. This stand in keeps the example offline.', 2: 'Types describe exactly what the API returns, so the page breaks loudly if the shape changes.', 13: 'Check res.ok before reading the body, so a stopped server gives a clear message.', 16: 'Handle the empty case on purpose. Empty lists are where demos break.'})}
{stack([
    ['FastAPI or Flask', 'Small Python web APIs in a few lines', 'Your team writes Python and needs routes today'],
    ['SQLite or DuckDB', 'A database in a single file, no server', 'Prototype data up to a few gigabytes'],
    ['Streamlit or a notebook', 'A screen from a Python script', 'Internal users who only need to read results'],
    ['Plain HTML with fetch', 'A page that calls your API', 'The screen will grow into the real front end']])}
{deep('From a notebook to a clickable app in an hour', '<p>Many prototypes start as a notebook: a few cells that load the sample, run the query and print the answer. Users cannot click a notebook. Tools such as Streamlit and Gradio turn the same Python into a web page with a drop down, a button and a table, in a few dozen lines, with no front end code. A static HTML page that reads a JSON file is even simpler, and it can be emailed. Pick by who will use it and how long it lives. A notebook app is perfect for three internal users this week. When the screen will grow into the real product, or must sit behind the customer\u2019s single sign on, move to an API with a proper page.</p>')}
{show('app_streamlit.py (the notebook turned into a page, run it on your laptop)', STREAMLIT, {5: 'The model comes from one function, so the page never knows if it is the stub or the real one.', 6: 'Say on the screen that this is a prototype on synthetic data.', 8: 'A drop down in one line. Streamlit reruns the script top to bottom on every click.', 11: 'A table from a list of dictionaries.', 12: 'Buttons are plain if statements, which keeps the code readable for the customer\u2019s team.'})}
{table(['Option', 'Time to first click', 'Good for', 'Grows into production'], [
    ['Notebook only', 'Minutes', 'You and one analyst', 'No'],
    ['Streamlit or Gradio page', 'About an hour', 'A few internal users this week', 'Rarely, it is usually rewritten'],
    ['Static HTML over a JSON file', 'About an hour', 'A read only view you can email or host anywhere', 'No, but it travels well'],
    ['Small API plus a plain page', 'Half a day to a day', 'A screen that will become the real front end', 'Yes, with hardening']])}
<h3>Which one should you take</h3>
<p>Ask how many people will use it and until when. Three colleagues, this week: a Streamlit page, one hour. Somebody would like to have it by email: a static page. It will become a real screen: a small interface with a page on top of it, one day.</p>
<p>And if you hesitate, take the one you already know. This week is not for learning a new tool.</p>
{see('python', 'py-fastapi', 'FastAPI in the Python subject', 'Routes, path and query parameters, models and running the server, taught from the start.')}
{see('javascript', 'js-http-node', 'HTTP from JavaScript', 'How fetch, requests and responses work when your page talks to the prototype API.')}
''', kw=['FastAPI', 'SQLite', 'stub model', 'thin UI', 'fetch', 'run script', 'prototype stack'])

K.lesson('where', 'Where it runs, the model swap and the debt register', f'''
<h3>In your kitchen or in theirs</h3>
<p>A caterer can cook in their own kitchen and bring the food along. Or they cook at the customer&rsquo;s. In their own it goes faster, everything is where it belongs. At the customer&rsquo;s they first have to find the fuse box. But if the customer says &ldquo;My mother&rsquo;s silver does not leave the house&rdquo;, they have to cook there.</p>
<p>With data it is the silver.</p>
{versus('Where the prototype runs', ['', 'Vendor sandbox (your account)', 'Customer tenant (their account)'], [
    ['Setup time', 'Hours, you control it', 'Days to weeks, their IT controls it'],
    ['Data allowed', 'Synthetic data, or a sample only if the contract and the customer allow it', 'Real data under their own controls'],
    ['Who can see it', 'Your team, and guests you invite', 'Their staff, through their sign in'],
    ['Risk', 'Real data leaving their walls', 'Slow access and changes need tickets'],
    ['Typical use', 'Day one to the first demo', 'Pilot and anything with real data']],
    'Ask on day one where real data may live. The answer often decides the whole prototype plan.')}
{field('where it runs', [
    ['The sponsor emails you a real spreadsheet for the sandbox', 'Thank them, do not load it, and ask the data owner which place is approved. Delete the email copy once that is settled'],
    ['The customer tenant needs two weeks for an account', 'Build on synthetic data in the sandbox now, and file the tenant request on the same day'],
    ['The model provider is not approved for their data yet', 'Run on the stub model through the same interface, and say so on screen'],
    ['The demo room has no network', 'Switch the interface to the stub with one setting, which the swap program below shows']])}
<h3>The spreadsheet in the email</h3>
<p>The first line in the table is the one that will happen to you in your first month. Somebody means well and sends you a file with 4,000 real people. &ldquo;So that you can start.&rdquo;</p>
<p>Say thank you, do not open it, do not load it. Ask who is responsible for the data where it may lie, and delete the mail when that is settled. It feels unfriendly for a moment. But the person who sent it can lose their job over it, and you are the only one who can still prevent it.</p>
{run('swap')}
<h3>A switch for the model</h3>
<p>Three lines of output, three situations. First the stub. Then the real model with a network. Then the real model without a network, and the program falls back to the stub by itself and says so: &ldquo;stub (fallback)&rdquo;.</p>
<p>This is not a technical refinement. It is the difference between a demo in a cellar without reception that goes on, and one in which twelve people are looking at a rotating wheel.</p>
{run('debtreg')}
<h3>Writing down the debts</h3>
<p>Whoever borrows ten from a friend and writes it down is an honest person. Whoever does not write it down is one as well, in their own opinion, and after a month they have forgotten.</p>
<p>The program lists five shortcuts with weights and adds up 11 points. More important than the number is the split: three things that have to be put right before the pilot, two that are said out loud in the demo. &ldquo;Summaries come from the stub model.&rdquo; &ldquo;Synthetic data only, 200 rows.&rdquo; Two sentences, eight seconds. After this nobody can say that they did not know.</p>
{table(['Debt kind', 'Example', 'What happens to it'], [
    ['Fake', 'Login is a demo user, the summaries come from a stub', 'Said out loud in the demo, made real before the pilot'],
    ['Hard code', 'Team names or thresholds typed into the code', 'Moved into a config file before the pilot'],
    ['Shortcut', 'No retries, no tests beyond the golden path, no logging', 'Fixed or accepted in writing, with an owner'],
    ['Data', 'Synthetic rows only, or a small sample', 'Re-tested on a real sample before anyone relies on the numbers']])}
{tmpl('prototype debt register', """Prototype: <name>        Demo: <date>        Owner: <name>
| # | Kind (fake, hard code, shortcut, data) | What exactly | Risk (low, med, high) | Say in demo or fix before pilot | Owner |
| 1 | fake      | Login is a demo user behind flag real_login | high | fix before pilot | <name> |
| 2 | shortcut  | No retry on model timeout                    | med  | fix before pilot | <name> |
| 3 | data      | 200 synthetic rows only                      | med  | say in demo      | <name> |
Total open items: <n>      Reviewed with the customer on: <date>""")}
{see('fde', 'fd-llmapp', 'The customer AI app skeleton', 'The model interface grows into a gateway with approved models, schema checks, redaction and tracing.')}
''', kw=['vendor sandbox', 'customer tenant', 'model interface', 'stub model', 'offline demo', 'debt register', 'prototype debt'])

K.lesson('stop', 'When to stop polishing', f'''
<h3>The birthday cake at one in the morning</h3>
<p>The cake is finished. It tastes good, it is standing, there is a candle on it. And now somebody is sitting in the kitchen at one in the morning modelling a seventh marzipan bee. Tomorrow they will be tired, and the child will not count the bees.</p>
{story('The Parquet viewer', '2025', '<p>Latent Space tells how one data quality engineer blocked a whole migration from CSV files to Parquet. She checked data by opening CSV files and reading them by eye, and Parquet files cannot be read that way. An FDE watched her work instead of arguing. The team built a small Parquet viewer overnight. She signed off, the migration went ahead, and the job\u2019s runtime fell from about 17 hours to about 2 hours.</p>', 'https://latent.space/p/forward-deployed-engineer-best-practices')}
<h3>A tool that nobody had ordered</h3>
<p>Nobody had asked for a viewer. The order was a migration, and it was stuck. One person looked for half an hour at how somebody works, and one night later there was a small tool that opens files. It has no artificial intelligence in it, and it saved 15 hours each night.</p>
<p>So with a prototype the question is not &ldquo;Does it look finished?&rdquo;. It is &ldquo;Do we know now what we wanted to know?&rdquo;</p>
{table(['Signal', 'What it means', 'Next move'], [
    ['Users finish the golden path alone', 'The idea works for them', 'Stop building, plan the real version'],
    ['The same objection comes up three times', 'You found the real blocker', 'Prototype only that blocker next'],
    ['You are tuning colours and fonts', 'The question is already answered', 'Write the decision note instead'],
    ['Nobody can say who will own it', 'There is no path to production yet', 'Raise it with the sponsor before more code']])}
<h3>Three signs that you may stop</h3>
<p>Users get to the end of the path without your help. The same objection has come for the third time. And the next step can be said in one sentence.</p>
<p>If you catch yourself comparing two shades of blue, one of the three has probably happened already, and you have not noticed it because the blue was more pleasant.</p>
<h3>What it costs and what it saves</h3>
<p>A prototype in a week with two people is about 8,000 euros. Suppose that out of five ideas three do not work, and without a prototype one finds this out after two months with four people, so after 110,000 each.</p>
<p>Five prototypes are 40,000. Three wrong large projects are 330,000. Even if the prototype only uncovers every second one of them, it is a good deal. And the two ideas that work have already been changed twice by the time the actual building starts.</p>
{tmpl('prototype decision note', """Prototype: <name>     Demo date: <date>     Owner: <name>
Question it answers: <one user question, in their words>
Built for real: <list>
Faked (and how): <list, e.g. login is a demo user behind flag real_login>
Cut: <list>
Data used: synthetic / approved sample <ticket number>, delete by <date>
Keep or toss: <throwaway | evolutionary>, score <n> of 10
Next step: <delete on date | scope the real build | prototype the next blocker>""")}
<h3>A second example: the glasshouses of Almería</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Around Almería in the south of Spain there is a sea of plastic film, under which grow tomatoes and peppers. A cooperative with 340 growers wanted to know every morning how much would be harvested on that day, because the lorries have to be ordered at eight. So far 340 people were phoned, and at the end the number was wrong by a fifth.</p>
<p>Inés Góngora came from a software company with a week&rsquo;s time. The idea of the board was a camera in every glasshouse that counts ripe peppers. She said: &ldquo;On Friday I will show you something. It will not be the camera.&rdquo;</p>
<p>On Monday she wrote down one question: how many crates will come today, per village, by half past seven. She made up 40 glasshouses with quantities, and in five of them she left the field empty.</p>
<p>On Tuesday there was a page with a table and one with three large buttons for the phone: less than yesterday, about the same, more. The forecast was not a model. It was yesterday&rsquo;s number, plus or minus 15 percent.</p>
<p>On Wednesday she drove to three growers. The first one, Don Paco, was 71 and looked at the phone from some distance. He said: &ldquo;I know that at six, when I go in. At half past seven I have wet hands.&rdquo; So she moved it to six. The second wanted a fourth button, &ldquo;today nothing&rdquo;. In her made up data this had been the empty field. For her it had meant &ldquo;unknown&rdquo;. For him it meant that he was at a wedding.</p>
<p>On Thursday she built in the button. Whoever did not answer was phoned, by a real person who was sitting in the office. The page said: &ldquo;Being checked.&rdquo; Behind it was Marisa with a telephone.</p>
<p>On Friday there were eleven people from the board. Inés showed the page and said straight away: &ldquo;The forecast is not artificial intelligence, it is yesterday&rsquo;s number. And &rsquo;being checked&rsquo; is Marisa. Wave to them, Marisa.&rdquo; There was laughter. Then somebody pulled out the real number from that morning, since 26 growers had already been pressing the buttons since Thursday. It was four percent off.</p>
<p>Nobody talked about the camera any more. The board wanted to go on using the page on Monday. Inés took out a sheet of paper on which it said since Monday: throwaway, will be deleted in three weeks. She offered to build it properly within these three weeks, with a login, a backup and a real calculation. They grumbled and agreed.</p>
<p>The camera came two years later, for the large glasshouses, as a fourth source of the same number.</p>
<h3>A wrong belief: a good prototype is nearly the finished product</h3>
<p>&ldquo;That already looks great, so it just needs the finishing touches.&rdquo; After a good demo you will hear this sentence for certain. And it is flattering, so one likes to believe it.</p>
<p>What can be seen is perhaps a tenth. What is missing is everything that happens when something does not go to plan. Two people at the same time. A field with nothing in it. Someone who should not see it. The night in which the server restarts. In a prototype all of this is not half finished. It is not there at all.</p>
<p>Say so with a number: &ldquo;What you are seeing took four days. To make it safe will take six weeks.&rdquo; On the day of the demo this is a small disappointment. Four weeks later it would be a large one.</p>
{ladder(
    '<p>A prototype is a quick model of the software, built in a few days, so people can see it and say what they want.</p>',
    '<p>Time box it, build the golden path for real on safe data, fake or cut the rest, and say which is which.</p>',
    '<p>Decide throwaway or evolutionary up front, move from synthetic to approved real samples, and use flags to keep fakes visible.</p>',
    '<p>Use prototypes to find the true blocker, often a person or a process, and turn the winning one into a scoped, owned production plan.</p>')}
{grow('Build a one screen prototype on synthetic data in a day.', 'Run a three day prototype with real users and a written keep or toss decision.', 'Use prototypes across an account to find the use cases worth a full build.')}
{lab('Your own three day prototype', 'Pick a tiny problem at your school, club or work, such as finding the oldest unanswered message. Make 20 synthetic rows with the synthrows program, load them into SQLite with the protoapp program, and answer one question. Write down what you faked, then answer the five keep or toss questions.')}
{see('rag', 'rg-project', 'A full RAG project', 'When the prototype is a question answering tool over documents, this project shows the full build behind it.')}
''', kw=['stop polishing', 'Parquet viewer', 'decision note', 'done criteria', 'change management'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>First the date, then the content. The thin path from one end to the other, and everything else real, faked or left out, and said openly. Decide beforehand if it is a napkin or a ground floor. Start with invented data that has holes, and ask for the real sample on the same day. Hide the model behind one function. Write down your debts. And stop when the question has been answered.</p>
<p>Something for today: build something out of paper that you are planning, a shelf, a page, a timetable, in twenty minutes. Let somebody use it, and do not say anything while they do. Write down the first thing that surprises you.</p>
{recap([
    '<b>Time box</b>: fix the demo date first, then choose what fits, golden path first.',
    '<b>Real, faked or cut</b>: build for real if it fits, fake it honestly if that is cheap, otherwise cut it and say so.',
    '<b>Throwaway or evolutionary</b>: decide before the first line, using users, data, lifetime, owner and sensitivity.',
    '<b>Data</b>: synthetic on day one, an approved real sample as soon as allowed. Real data finds the bugs you did not imagine.',
    '<b>Where and how</b>: real data only where the customer allows it, the model behind one swappable interface, and every shortcut on the debt register.',
    '<b>Stop</b>: when the question is answered. The best prototype may be a small tool that removes one person\u2019s struggle.'],
    'Next: Demos that land, scripting and running a demo on the customer\u2019s data with a fallback for every failure.')}
{files('Two tasks: score a prototype as throwaway or evolutionary, and plan which features are real, faked or cut.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is a rapid prototype?', ['A finished product', 'A small working piece of software built in a fixed short time', 'A slide deck', 'A contract'], 1, 'Small and fast.', 'It shows one real workflow in days so people can react.')
K.quiz('e', 'What should you fix first when you plan a prototype?', ['The colour scheme', 'The demo date', 'The database vendor', 'The logo'], 1, 'Time box.', 'Fix the time, then choose what fits.')
K.quiz('e', 'What is the golden path?', ['The most expensive feature', 'The one journey from data in to answer out that matters most', 'A login page', 'A backup plan'], 1, 'The one journey.', 'Build it end to end first, even if rough.')
K.quiz('m', 'What is synthetic data?', ['Real data with names removed', 'Made up data with the same shape as the real data', 'Data from a competitor', 'Encrypted data'], 1, 'Shape, not values.', 'Same columns, types, ranges and gaps, no real people.')
K.quiz('m', 'In a Wizard of Oz prototype', ['The screen looks automatic but a stub or a person does the work behind it', 'The code is written in a foreign language', 'Every part is real', 'There is no screen'], 0, 'The man behind the curtain.', 'It lets users react before the hard part is built.')
K.quiz('m', 'Why use a feature flag for a faked login?', ['It makes login faster', 'It keeps the fake visible in code and easy to switch to the real one', 'It encrypts passwords', 'Flags are required by law'], 1, 'Visible and switchable.', 'One setting moves from demo user to real single sign on.')
K.quiz('m', 'Which answer pushes most strongly toward an evolutionary prototype?', ['Only the demo audience will use it', 'It uses synthetic data', 'It will run on regulated live data for a year', 'It ends at the demo'], 2, 'Long life, sensitive data.', 'That code must be built to grow and pass review.')
K.quiz('h', 'In the Phoenix story told on Latent Space, what caused the out of memory failure?', ['A DDoS attack', 'Blank timestamps defaulting to the 1970 epoch', 'A bad network cable', 'Too many users'], 1, 'Blank values in real data.', 'About 2.3 million keyspaces were created, and nobody had tested on real data.')
K.quiz('h', 'How did the team in the Parquet viewer story unblock the migration?', ['Argued with the engineer', 'Watched how she worked and built a small viewer overnight', 'Escalated to her manager', 'Cancelled the migration'], 1, 'Observe the user.', 'Runtime fell from about 17 hours to about 2.')
K.quiz('h', 'A customer loved your throwaway demo and wants to use it with 40 users next week. Best move?', ['Let them use it as is', 'Explain it is a throwaway, and scope a hardened version or a short rewrite as the next step', 'Refuse to talk about it', 'Delete it immediately without telling them'], 1, 'Avoid hack debt.', 'Plan the rewrite in the next scope instead of patching the prototype.')
K.quiz('m', 'Why put the model behind one small interface in a prototype?', ['It makes the model smarter', 'So the demo can run on a stub offline and the real model can be swapped in by one setting', 'It is required by FastAPI', 'To hide the code from the customer'], 1, 'Swap without touching the screen.', 'The screen calls one function, the setting decides stub or real.')
K.quiz('h', 'The sponsor emails a real customer spreadsheet so you can load it into your vendor sandbox. What do you do?', ['Load it, the sponsor said yes', 'Do not load it, ask the data owner where real data may live, and delete the copy once that is settled', 'Post it in the team chat', 'Load half of it'], 1, 'Where may real data live.', 'A sponsor is not always the data owner, and a sandbox may not be an approved place.')
K.quiz('m', 'What belongs in the prototype debt register?', ['Only bugs users found', 'Every fake, hard coded value, shortcut and data limit, listed before the demo', 'The team\u2019s travel costs', 'Nothing until production'], 1, 'Listed before the demo.', 'A visible list of shortcuts becomes the pilot plan.')
K.quiz('x', 'Interview: you have three days to prototype on customer data you do not have yet. What do you do?', ['Wait for access', 'Build the golden path on synthetic data shaped like a sample schema, request approved access in parallel, and switch when it arrives', 'Copy production data to your laptop', 'Only write a design document'], 1, 'Never blocked, never unsafe.', 'Synthetic first, approved real sample next, and say which one the demo uses.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'You have 3 days. Counting in half days, what is your capacity?', '6', 'Two half days per day.', ['One day has 2 half days.', '3 &times; 2.', eq('6 half days')], check=6)
K.calc('e', 'Loading data takes 2 half days and the one real question takes 3. With 6 half days, how many are left after the golden path?', '1', 'Subtract the golden path.', ['Golden path = 2 + 3 = 5.', '6 &minus; 5.', eq('1 half day left')], check=1)
K.calc('m', 'Answers: pilot (1), sample data (1), 10 weeks (1), our team owns it (1), internal data (1). What is the keep or toss score?', '5', 'Add the five parts.', ['1 + 1 + 1 + 1 + 1.', '= 5.', eq('5 &ge; 5, so evolve')], check=5)
K.calc('m', 'A job ran about 17 hours before and about 2 hours after the Parquet change. How many hours were saved per run?', '15', 'Before minus after.', ['Before: 17 hours.', 'After: 2 hours.', eq('17 &minus; 2 = 15 hours')], check=15)
K.calc('h', 'Out of 20 synthetic rows, 20 percent should have a blank amount to match the sample. How many rows is that?', '4', 'Percent of a count.', ['20 percent is 0.20.', '20 &times; 0.20.', eq('4 rows')], check=4)
K.calc('h', 'With 4 days, the golden path takes 5 half days, a chart 2, and login 4 real or 1 faked. If login is faked, how many half days are left?', '0', 'Capacity minus every cost.', ['Capacity = 4 &times; 2 = 8.', 'Login real needs 4 but only 1 is left after 5 + 2, so fake it for 1.', eq('8 &minus; 5 &minus; 2 &minus; 1 = 0')], check=0)

K.calc('m', 'A debt register has 2 high items (3 points each), 2 medium (2 each) and 1 low (1). What is the debt score?', '11', 'Weight each item, then add.', ['High: 2 &times; 3 = 6.', 'Medium: 2 &times; 2 = 4.', 'Low: 1 &times; 1 = 1.', eq('6 + 4 + 1 = 11 points')], check=11)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('keep', 'e', 'Keep or toss',
         '<p>Write <code>keep_or_toss(users, data, weeks, owner, sens)</code>. users is <code>"demo"</code>, <code>"pilot"</code> or <code>"dept"</code> (0, 1, 2 points). data is <code>"synth"</code>, <code>"sample"</code> or <code>"live"</code> (0, 1, 2). owner is <code>"none"</code>, <code>"us"</code> or <code>"cust"</code> (0, 1, 2). sens is <code>"none"</code>, <code>"internal"</code> or <code>"reg"</code> (0, 1, 2). weeks adds 2 when over 12, 1 when over 4, else 0. Return <code>"evolve"</code> when the total is 5 or more, otherwise <code>"throwaway"</code>.</p>',
         '''
def keep_or_toss(users, data, weeks, owner, sens):
    # your code here
    pass
''', [('keep_or_toss("demo", "synth", 2, "none", "none")', 'throwaway'), ('keep_or_toss("pilot", "sample", 10, "us", "internal")', 'evolve'),
      ('keep_or_toss("dept", "live", 52, "cust", "reg")', 'evolve'), ('keep_or_toss("pilot", "synth", 4, "us", "internal")', 'throwaway')],
         '''
def keep_or_toss(users, data, weeks, owner, sens):
    pts = {"demo": 0, "pilot": 1, "dept": 2}[users]
    pts += {"synth": 0, "sample": 1, "live": 2}[data]
    pts += {"none": 0, "us": 1, "cust": 2}[owner]
    pts += {"none": 0, "internal": 1, "reg": 2}[sens]
    pts += 2 if weeks > 12 else 1 if weeks > 4 else 0
    return "evolve" if pts >= 5 else "throwaway"
''', 'One small dictionary per question, then add.', '<p>Writing the rule down stops a demo from quietly becoming production.</p>')
K.assign('plan', 'm', 'Real, faked or cut',
         '<p>Write <code>plan(days, features, allow_fake)</code>. features is a list of <code>(name, real, fake)</code> where real and fake are costs in half days. Capacity is days times 2. Go through the features in order. If real fits in what is left, mark it <code>"real"</code> and subtract it. Else if allow_fake is True and fake fits, mark it <code>"faked"</code> and subtract that. Else mark it <code>"cut"</code>. Return a dictionary from name to mark.</p>',
         '''
def plan(days, features, allow_fake):
    # your code here
    return {}
''', [('plan(3, [("load", 2, 1), ("ask", 3, 1), ("login", 4, 1)], True)', {'load': 'real', 'ask': 'real', 'login': 'faked'}),
      ('plan(3, [("load", 2, 1), ("ask", 3, 1), ("login", 4, 1)], False)', {'load': 'real', 'ask': 'real', 'login': 'cut'}),
      ('plan(1, [("load", 2, 1), ("ask", 3, 1)], True)', {'load': 'real', 'ask': 'cut'}),
      ('plan(5, [("a", 4, 1), ("b", 4, 1), ("c", 4, 2)], True)', {'a': 'real', 'b': 'real', 'c': 'faked'})],
         '''
def plan(days, features, allow_fake):
    left = days * 2
    marks = {}
    for name, real, fake in features:
        if real <= left:
            marks[name] = "real"
            left -= real
        elif allow_fake and fake <= left:
            marks[name] = "faked"
            left -= fake
        else:
            marks[name] = "cut"
    return marks
''', 'Keep one running number for the half days left.', '<p>The list of faked and cut features is your list of demo risks.</p>')

K.must('Time box', 'Fix the demo date first, then choose what fits. Show real users by midweek.')
K.must('Golden path', 'Build the one journey from data in to answer out end to end before anything else.')
K.must('Real, faked or cut', 'Every extra feature is one of the three, and every fake is named out loud in the demo.')
K.must('Keep or toss', 'Decide throwaway or evolutionary before coding, from users, data, lifetime, owner and sensitivity.')
K.must('Data', 'Synthetic data on day one, an approved real sample in an approved place as soon as allowed. Real data finds the blanks and odd codes.')

T = K.topic(
    slug='fd-proto', topic='fd-proto', step=(1, 'Prototype and show', 'fd-b1', 'Prototype on customer data in days, demo it well and design it for real load.', 'Intermediate'),
    title='Rapid prototyping on customer data', short='Rapid prototyping', badge='3.1', minutes=50,
    lead='A working prototype on data that looks like the customer\u2019s, in days: time boxing, the golden path, honest faking, synthetic and sampled data, a thin stack from notebook to page, where it may run, a swappable model, the debt register and the throwaway or evolve decision made up front.',
    desc='rapid prototyping, time box, golden path, Wizard of Oz, synthetic data, throwaway prototype, evolutionary prototype, FastAPI, SQLite, Streamlit, feature flags, vendor sandbox, customer tenant, debt register',
    summary='A data-backed prototype in days, with the throwaway or evolve decision made up front.',
    keywords=['prototype', 'time box', 'golden path', 'synthetic data', 'Wizard of Oz', 'feature flag'],
    recap='<p>Fix the date, build the golden path for real, name every fake, and decide early whether the code lives on.</p>',
    added='2026-12-19')
