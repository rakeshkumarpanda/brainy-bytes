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
{talk('Before builders make a big building, they often make a small cardboard model so everyone can point at it and say yes, that, or no, not that. A prototype is the software version of that model. At a customer you build it in days, on a small piece of their real data or on made up data shaped like it, so people can see it, click it and argue about it. The trick is to fix the time first. You say: we have three days. Then you choose what fits, instead of building until it feels finished. A small working thing on Friday beats a perfect plan in a month.')}
{wwh('A rapid prototype is a small, working piece of software built in a fixed short time, usually one to five days, that shows one real workflow on data that looks like the customer\u2019s.',
     'Customers cannot judge a slide. They can judge a screen that answers their own question. A prototype turns a vague ask into concrete feedback, early, while changing course is cheap.',
     'Fix the time box, pick the golden path (the one journey that matters most), build that for real, fake or cut the rest, show it, and decide what happens to the code next.')}
{scene('the claims team', '<p>A made up insurer\u2019s claims team says their old claims sit for weeks and nobody notices. You have until Friday. On Monday you load a sample of claims into SQLite. On Tuesday one screen lists open claims by age and a stub model writes a one line summary. On Wednesday you show three claims handlers, who say the age should count from the last customer contact, not from the opening date. On Thursday you fix it. On Friday the team lead sees her own oldest claims on screen and asks for a pilot.</p>')}
{steps('Time box a prototype', [
    '<b>Fix the date</b>: agree the demo day first. Everything else bends to it.',
    '<b>Write the one question</b>: the prototype answers one question a real user asks, in their words.',
    '<b>Golden path first</b>: build the single journey from data in to answer out before anything else.',
    '<b>Real, fake or cut</b>: each extra feature is built for real if it fits, faked if faking is cheap, or cut.',
    '<b>Show by midweek</b>: put it in front of real users before it feels ready.'])}
{viz('fdprotodays')}
''', kw=['prototype', 'time box', 'rapid prototyping', 'golden path', 'demo day', 'scope'])

K.lesson('kinds', 'Throwaway or evolutionary', f'''
{talk('There are two kinds of prototype, and the most expensive mistake is not knowing which one you are building. A throwaway prototype is like a sketch on a napkin: you make it fast to learn something, then you throw it away. An evolutionary prototype is like the first floor of a house: you build it properly because the rest of the house will stand on it. Both are fine. The trouble starts when a napkin sketch quietly becomes the house, because a happy customer asked to keep using it. So you decide before the first line of code, and you write the decision down.')}
{versus('Two kinds of prototype', ['', 'Throwaway', 'Evolutionary'], [
    ['Goal', 'Learn fast whether the idea works', 'Become the first version of the real system'],
    ['Data', 'Synthetic or a small copied sample', 'Real data through the proper access path'],
    ['Code', 'One folder, hard coded values allowed', 'Repository, tests on the golden path, config files'],
    ['Lifetime', 'Days to a few weeks', 'Months or years'],
    ['After the demo', 'Deleted on a date you set', 'Hardened, reviewed and handed over']],
    'Pick one on purpose. A throwaway that survives the demo is the most common source of hack debt.')}
{viz('fdprotokeep')}
{run('keeptoss')}
{note('Ask the five questions out loud with the customer: who will use it, what data it touches, how long it lives, who looks after it next and how sensitive it is. Their answers often surprise you, for example a demo that the customer plans to show to their regulator.', 'tip')}
{deep('Hack debt', '<p>Latent Space tells the story of a script written in one afternoon for a customer of about 100,000 people that the team then maintained for years. That is hack debt: code written as a throwaway that never got thrown away. The defence is simple. Label throwaway code clearly, put a delete date in the README, and if the customer wants to keep it, plan a rewrite as part of the next scope instead of patching the prototype forever.</p>')}
''', kw=['throwaway prototype', 'evolutionary prototype', 'hack debt', 'keep or toss', 'rewrite'])

K.lesson('golden', 'Golden path first, and the Wizard of Oz', f'''
{talk('The golden path is the one journey that matters most: the data goes in, the user asks one question, and the right answer comes out. You build that first, from one end to the other, even if every part is rough. A thin line that goes all the way through is worth more than a beautiful login page that leads nowhere. When something on the path is too slow to build in time, you can use a Wizard of Oz trick. In the film, the great wizard is really a man behind a curtain. In a prototype, the screen looks automatic, but a stub function or a person behind the scenes does the work. That lets users react to the experience before you have built the hard part.')}
{steps('Build the golden path', [
    '<b>Data in</b>: load a small sample or synthetic rows into SQLite or a CSV.',
    '<b>One query</b>: the single question the user asks, answered with plain code.',
    '<b>One model call</b>: a stub model first, the real model behind the same function later.',
    '<b>One screen</b>: a plain page or notebook that shows the answer. No styling yet.',
    '<b>One test</b>: an automatic check that the golden path still returns the right answer after every change.'])}
{field('faking it honestly', [
    ['The model is not approved yet', 'Use a stub that returns realistic canned answers, and say so on screen'],
    ['Search over their documents takes a week to build', 'A person picks the right document behind the scenes during the demo, Wizard of Oz style'],
    ['Single sign on needs IT approval', 'A demo login with a clear FAKED label, behind a feature flag'],
    ['The customer asks if it is all real', 'Answer exactly: which parts are real, which are faked, and what it takes to make them real']])}
{run('flags')}
{note('Never fake something in a way that hides a risk. A Wizard of Oz demo is for learning what users want. If anyone could leave the room believing the hard part is solved, you have crossed from prototyping into misleading.', 'warn')}
''', kw=['golden path', 'walking skeleton', 'Wizard of Oz', 'stub', 'feature flag', 'end to end'])

K.lesson('data', 'Synthetic data or a sample of real data', f'''
{talk('A prototype needs data. Real customer data is the best teacher, because it has all the strange blanks, typos and old codes you would never think of. But real data comes with rules: who may see it, where it may be copied and how long you may keep it. Synthetic data is made up data with the same shape as the real thing, the same columns, types, ranges and gaps, but no real people in it. A good habit is to start with synthetic data on day one so you are never blocked, then switch to a sample of real data, through the customer\u2019s approved access path, as soon as it is allowed. OpenAI\u2019s FDEs describe prototyping on synthetic data during their scoping phase for the same reason.')}
{table(['', 'Synthetic data', 'Sampled real data'], [
    ['Available', 'Today, you make it yourself', 'After access is approved, often days or weeks'],
    ['Risk if copied', 'None, nobody real is in it', 'Personal or secret data can leak'],
    ['Finds real bugs', 'Only the bugs you thought of', 'Blanks, odd codes and broken dates you did not expect'],
    ['Good for', 'Day one, demos to wide audiences, tests', 'Proving the prototype works on their reality'],
    ['Rule', 'Copy the shape, never the values', 'Use the approved path, keep the smallest sample, delete it on time']])}
{run('synthrows')}
{story('A blank date takes down a bank system', '2013', '<p>Vinoo Ganesh told Latent Space about a Palantir deployment at a bank. Blank timestamps in the real data defaulted to the 1970 epoch, which created about 2.3 million keyspaces. The system ran out of memory, and a restart would have needed about 14 TB of RAM. Nobody had tested on real production data. Synthetic data with no blank dates would never have found it.</p>', 'https://latent.space/p/forward-deployed-engineer-best-practices')}
{note('Getting a sample of real data is a gate of its own, with approvals and rules. The chapter on getting safe access to customer data covers it from the vendor side.', 'tip')}
{see('fde', 'fd-dataaccs', 'Getting safe access to customer data', 'How to ask for, receive, store and delete a real data sample without breaking the customer\u2019s rules.')}
''', kw=['synthetic data', 'sample data', 'test data', 'data shape', 'epoch bug', 'blank values'])

K.lesson('stack', 'A thin UI over a small API', f'''
{talk('The fastest prototype stack is boring on purpose. A small Python API, a tiny database file and a plain web page. The API is a few functions that each answer one question. The database is SQLite, a whole database in one file that needs no server. The page calls the API and shows the result. Because the model sits behind one function, you can start with a stub that returns canned answers and swap in the real model later without touching the screen. The program below shows the shape with no web framework at all, so it runs right here in your browser.')}
{run('protoapp')}
{show('app.py (the same routes in FastAPI, run it on your laptop)', FASTAPI, {1: 'FastAPI turns plain functions into web routes.', 5: 'check_same_thread=False lets the web server use one SQLite file from its worker thread.', 7: 'The stub model. Replace this one function when the real model is approved.', 10: 'A path parameter: /open/home calls open_claims with team set to home.', 17: 'One route can call another plain function, which keeps the prototype small.'})}
{cfg('run.sh', RUN_SH, {3: 'Stop at the first error, so a failed install does not start a broken app.', 7: 'Seed from synthetic rows, so the demo laptop never holds real data unless approved.', 8: 'One environment variable chooses the stub model.', 9: 'reload restarts the server when you save a file, which is handy in a live session.'}, 'bash')}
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
{see('python', 'py-fastapi', 'FastAPI in the Python subject', 'Routes, path and query parameters, models and running the server, taught from the start.')}
{see('javascript', 'js-http-node', 'HTTP from JavaScript', 'How fetch, requests and responses work when your page talks to the prototype API.')}
''', kw=['FastAPI', 'SQLite', 'stub model', 'thin UI', 'fetch', 'run script', 'prototype stack'])

K.lesson('where', 'Where it runs, the model swap and the debt register', f'''
{talk('Three quiet decisions decide whether a prototype helps or hurts later. First, where it runs. Your own company\u2019s sandbox is quick to set up, but the customer\u2019s rules may forbid their real data from going there. The customer\u2019s own cloud account, often called their tenant, is slower to get into, but real data may live there. Second, how the model is plugged in. If the screen talks to one small interface, you can run the demo on a stub with no network at all and switch to the real model later by changing one setting. Third, honesty about shortcuts. Every fake, hard coded value and missing retry goes on one list, the debt register, before anyone sees the demo. A list nobody hides is a plan. Shortcuts nobody wrote down become surprises.')}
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
{run('swap')}
{run('debtreg')}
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
{talk('A prototype is done when it has answered its question, not when it looks finished. Polishing a button colour feels like progress, but if the customer has already said yes, that is the design we want, every extra hour on the prototype is an hour not spent making the real thing safe. Stop when users can do the golden path themselves, when you have heard their main objection, and when the next step is clear: throw it away, or start building it properly. Sometimes the best prototype is not about AI at all. It is about watching one person struggle and building the small tool that removes the struggle.')}
{story('The Parquet viewer', '2025', '<p>Latent Space tells how one data quality engineer blocked a whole migration from CSV files to Parquet. She checked data by opening CSV files and reading them by eye, and Parquet files cannot be read that way. An FDE watched her work instead of arguing. The team built a small Parquet viewer overnight. She signed off, the migration went ahead, and the job\u2019s runtime fell from about 17 hours to about 2 hours.</p>', 'https://latent.space/p/forward-deployed-engineer-best-practices')}
{table(['Signal', 'What it means', 'Next move'], [
    ['Users finish the golden path alone', 'The idea works for them', 'Stop building, plan the real version'],
    ['The same objection comes up three times', 'You found the real blocker', 'Prototype only that blocker next'],
    ['You are tuning colours and fonts', 'The question is already answered', 'Write the decision note instead'],
    ['Nobody can say who will own it', 'There is no path to production yet', 'Raise it with the sponsor before more code']])}
{ladder(
    '<p>A prototype is a quick model of the software, built in a few days, so people can see it and say what they want.</p>',
    '<p>Time box it, build the golden path for real on safe data, fake or cut the rest, and say which is which.</p>',
    '<p>Decide throwaway or evolutionary up front, move from synthetic to approved real samples, and use flags to keep fakes visible.</p>',
    '<p>Use prototypes to find the true blocker, often a person or a process, and turn the winning one into a scoped, owned production plan.</p>')}
{grow('Build a one screen prototype on synthetic data in a day.', 'Run a three day prototype with real users and a written keep or toss decision.', 'Use prototypes across an account to find the use cases worth a full build.')}
{lab('Your own three day prototype', 'Pick a tiny problem at your school, club or work, such as finding the oldest unanswered message. Make 20 synthetic rows with the synthrows program, load them into SQLite with the protoapp program, and answer one question. Write down what you faked, then answer the five keep or toss questions.')}
{tmpl('prototype decision note', """Prototype: <name>     Demo date: <date>     Owner: <name>
Question it answers: <one user question, in their words>
Built for real: <list>
Faked (and how): <list, e.g. login is a demo user behind flag real_login>
Cut: <list>
Data used: synthetic / approved sample <ticket number>, delete by <date>
Keep or toss: <throwaway | evolutionary>, score <n> of 10
Next step: <delete on date | scope the real build | prototype the next blocker>""")}
{see('rag', 'rg-project', 'A full RAG project', 'When the prototype is a question answering tool over documents, this project shows the full build behind it.')}
''', kw=['stop polishing', 'Parquet viewer', 'decision note', 'done criteria', 'change management'])

K.lesson('recap', 'Chapter summary', f'''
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
