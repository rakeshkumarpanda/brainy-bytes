# Role and the field 1.1: what a forward deployed engineer is. Checked against The Pragmatic Engineer, "Forward
# deployed engineers" (Palantir's Delta and Dev, and Colin Jarvis on the FDE role at OpenAI, 2025), "Is the FDE role
# becoming less desirable" (March 2026), PostHog's FDE handbook post, the Salesforce FDE blog post, the OpenAI and
# Anthropic FDE job posts (December 2026) and Fortune on the MIT NANDA GenAI Divide report (18 August 2025).
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, lab, story, field

chapter('fd-role')
K = Kit()

K.code('classify', r'''
# Read a job post and guess which role it really describes, with the reasons
SIGNALS = {
    "FDE": ["customer's infrastructure", "production code", "embedded", "deploy", "own the outcome", "onsite"],
    "Sales engineer": ["quota", "pre-sales", "win the deal", "demo", "pipeline"],
    "Consultant": ["billable", "advisory", "workshop", "recommendations", "slides"],
}

def classify(post):
    text = post.lower()
    scores = {}
    for role, words in SIGNALS.items():
        hits = [w for w in words if w in text]
        scores[role] = hits
    best = max(scores, key=lambda r: len(scores[r]))
    return best, scores

post = """Join our team and write production code on the customer's infrastructure.
You will be embedded with one client, deploy our platform and own the outcome.
Some demo work, travel 30 percent, onsite most weeks."""
best, scores = classify(post)
for role, hits in scores.items():
    print(f"{role:15s} {len(hits)} signals: {', '.join(hits) or 'none'}")
print("This post describes:", best)
''')

K.code('doors', r'''
# A tiny decision log: score each decision as a one way or two way door, then print the log
import csv, io

UNDO = {"easy": 0, "hard": 2, "never": 4}
REACH = {"me": 0, "team": 1, "org": 2, "all": 3}

def door(undo, hours, reach):
    points = UNDO[undo] + hours / 10 + REACH[reach]
    return ("one way" if points >= 4 else "two way"), points

decisions = [
    ("Use a small charting library in the prototype", "easy", 2, "me"),
    ("Rename columns in the customer's shared database", "hard", 30, "org"),
    ("Delete last year's raw logs to free disk space", "never", 80, "org"),
]
log = io.StringIO()
writer = csv.writer(log)
writer.writerow(["decision", "door", "points"])
for text, undo, hours, reach in decisions:
    kind, points = door(undo, hours, reach)
    writer.writerow([text, kind, round(points, 1)])
print(log.getvalue().strip())
''')

K.code('hours', r'''
# Where the week goes: a software engineer and an FDE, using the ranges PostHog publishes
week_hours = 40
roles = {"Software engineer": (0.10, 0.20), "Forward deployed engineer": (0.60, 0.80)}
for role, (low, high) in roles.items():
    print(f"{role:26s} {low * week_hours:4.0f} to {high * week_hours:4.0f} hours a week with customers")
''')

CLASSIFY_TS = '''// Guess which role a job post really describes, by counting signal phrases
const SIGNALS: Record<string, string[]> = {
  FDE: ["customer's infrastructure", "production code", "embedded", "deploy", "own the outcome", "onsite"],
  "Sales engineer": ["quota", "pre-sales", "win the deal", "demo", "pipeline"],
  Consultant: ["billable", "advisory", "workshop", "recommendations", "slides"],
};

function classify(post: string): string {
  const text = post.toLowerCase();
  let best = "";
  let bestHits = -1;
  for (const [role, words] of Object.entries(SIGNALS)) {
    const hits = words.filter((w) => text.includes(w)).length;
    console.log(`${role}: ${hits} signals`);
    if (hits > bestHits) { best = role; bestHits = hits; }
  }
  return best;
}

const post = "Hit your quota by running every demo and helping win the deal. Pre-sales role.";
console.log("This post describes:", classify(post));'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'What a forward deployed engineer does', f'''
{talk('Picture a plumber who does not just sell you a tap, but comes to your house, looks at your old pipes, fixes the leak behind the wall and stays until the water runs clean. A forward deployed engineer, FDE for short, is that kind of software engineer. A product engineer builds one feature that thousands of customers will use. An FDE goes to one customer, sits with their team, learns how their work really happens, and writes real code on their own systems and data until a real problem is solved. Then the FDE carries what they learned back to the product team, so the next customer gets it for free. OpenAI\u2019s FDE lead Colin Jarvis put it simply: we write the code on the customer\u2019s infrastructure and use their tooling to deliver a working solution.')}
{wwh('An FDE is a software engineer embedded with one customer, who writes production code inside that customer\u2019s systems, owns an outcome there, and feeds what they learn back into the product.',
     'Great software often fails inside real companies. The data is messy, the systems are old, the rules are strict, and nobody has time to wire things together. Someone has to close that last mile, and that someone must be able to code.',
     'Go to the customer, find the real problem, get access to the data, build a small working version fast, prove it works with tests the customer agrees to, put it into production safely, hand it over, and report what the product should learn.')}
{scene('the school canteen app', '<p>A company sells a canteen ordering app to 500 schools. One big school says it is useless to them, because their fees come from an old accounts program and half the parents pay in cash. A product engineer would add this to a long list. An FDE travels to that school, sits with the accountant for two days, writes a small bridge from the old program to the app, and adds a cash option for the front desk. Lunch orders double. Then the FDE tells the product team: twenty other schools have the same old program, please build this bridge into the product.</p>')}
{viz('fdcompass')}
''', kw=['forward deployed engineer', 'FDE', 'embedded engineer', 'customer infrastructure', 'last mile', 'outcome'])

K.lesson('delta', 'Where the role came from: Palantir\u2019s Delta', f'''
{talk('The role was born at Palantir in the early 2010s. Inside the company the engineers who went to customers were called Deltas, and the engineers who built the core product were called Devs. Palantir described the difference in one line. A Dev builds one capability for many customers. A Delta builds many capabilities for one customer. Deltas worked inside government agencies, banks and factories, often far from the office, and they had to make the software work on whatever data and systems they found there. The good ideas they built in the field were then turned into product features by the Devs.')}
{versus('Two kinds of engineer at Palantir', ['', 'Dev (product engineer)', 'Delta (forward deployed engineer)'], [
    ['Works for', 'Many customers at once', 'One customer at a time'],
    ['Builds', 'One capability, made general', 'Many capabilities, made to fit'],
    ['Success means', 'A feature that scales', 'An outcome at that customer'],
    ['Code quality bar', 'Long lived product code', 'Fast, working code, hardened if it lasts'],
    ['Learns from', 'Usage data and requests', 'Sitting next to real users']],
    'Both are engineers. The difference is who they serve and what counts as done.')}
{story('Palantir names the role', 'early 2010s', '<p>Palantir split its engineers into Devs and Deltas. The Pragmatic Engineer quotes the company\u2019s framing: a Dev works on one capability for many customers, a Delta on one customer for many capabilities. Former Palantir staff later founded many companies, and AI companies copied the model from 2024 onward.</p>', 'https://newsletter.pragmaticengineer.com/p/forward-deployed-engineers')}
{deep('Why the idea spread to AI companies', '<p>Large language models are powerful but general. A bank, a hospital or a law firm only gets value when the model is connected to its own documents, tools and rules, and when someone proves the answers are good enough. That work does not fit in a product release. So OpenAI, Anthropic, Databricks, Cohere, Salesforce and many startups now hire FDEs to sit with their biggest customers and make AI work there. Salesforce describes pods of one deployment strategist and two FDEs working with one client for about three months.</p>')}
''', kw=['Palantir', 'Delta', 'Dev', 'one customer many capabilities', 'deployment strategist', 'pod'])

K.lesson('compare', 'FDE, software engineer, sales engineer, architect or consultant', f'''
{talk('Many jobs touch customers, so the names get mixed up. The easiest test has two questions. How deep is the code you write? And how much of your time is spent inside one customer\u2019s world? A product software engineer writes deep code but rarely meets customers. A sales engineer meets customers a lot but mostly builds demos to win a deal. A consultant gives paid advice and usually leaves the building of software to others. A solutions architect designs and advises, with some code. The FDE is the one who scores high on both questions at the same time.')}
{table(['Role', 'Main goal', 'Code depth', 'Customer time', 'Feeds the product'], [
    ['Product software engineer', 'Features that scale to every customer', 'Deep', 'About 10 to 20 percent', 'Builds it'],
    ['Forward deployed engineer', 'An outcome at one customer', 'Deep, production code', 'About 60 to 80 percent', 'Yes, by design'],
    ['Sales or solutions engineer', 'Win the deal', 'Demos and prototypes', 'High, before the sale', 'Sometimes'],
    ['Solutions architect', 'A sound design', 'Some, mostly advice', 'Medium to high', 'Sometimes'],
    ['Consultant', 'A delivered project, billed by time', 'Little', 'High', 'Rarely']])}
{note('The customer time figures are the ranges PostHog publishes for its own FDE and engineering roles. Other companies differ, so treat them as a rough guide.', 'tip')}
{run('hours')}
{run('classify')}
{see('agents', 'ag-careers', 'Agent engineering careers', 'The careers chapter of the AI Agents subject compares AI engineer, agent engineer and FDE roles side by side.')}
''', kw=['software engineer', 'sales engineer', 'solutions engineer', 'solutions architect', 'consultant', 'customer time', 'code depth'])

K.lesson('day', 'A week in the life', f'''
{talk('No two weeks look the same, and that is the point of the job. On Monday you might fly to a customer\u2019s office and sit with the people who will use your tool. On Tuesday you are stuck because the security team has not opened a firewall port, so you write a status note, chase the right person and build against sample data meanwhile. On Wednesday a first version runs on real data and you show it to three users, who tell you the screen is wrong. On Thursday you fix it, write tests and plan the release with the customer\u2019s IT team. On Friday you write a short note to your own product team about what kept breaking, so they can fix it for everyone.')}
{steps('The shape of a typical engagement week', [
    '<b>Listen</b>: sit with users, watch the real work, write down the pain in their words.',
    '<b>Unblock</b>: chase data access, accounts, network rules and approvals.',
    '<b>Build</b>: write code on the customer\u2019s systems, small and working first.',
    '<b>Prove</b>: show it to users, run tests the customer agrees with, measure.',
    '<b>Report</b>: a short written update to the customer and a field note to your own product team.'])}
{field('the first week', [
    ['The data you were promised is not ready', 'Build against a small sample, write down the exact access you need and who can approve it'],
    ['Two managers want different things', 'Write both asks down, ask who owns the decision, and agree one success measure'],
    ['Your laptop cannot reach their systems', 'Ask for a customer laptop or a jump host early, it can take weeks'],
    ['Users are polite but not using the tool', 'Sit with them during real work and watch where they give up']])}
{viz('fddoor')}
''', kw=['day in the life', 'onsite', 'unblock', 'status update', 'field note', 'travel'])

K.lesson('mindset', 'The FDE mindset', f'''
{talk('A few habits make good FDEs. First, outcome over output. Nobody at the customer cares how many lines you wrote. They care that claims get paid faster or that nurses spend less time on forms. Second, decide fast when you safely can. Amazon talks about two way doors, decisions you can walk back, and one way doors, decisions you cannot. Most choices in a prototype are two way doors, so make them quickly. Deleting data, changing a shared database or promising a feature to every user are one way doors, so slow down, write it down and ask the owner. Third, own the problem even when it is not your fault, such as a slow firewall ticket. Fourth, write things down, because you will not be in the room forever.')}
{run('doors')}
{table(['Habit', 'What it looks like', 'What it is not'], [
    ['Outcome over output', 'Measure the business result the customer cares about', 'Counting features or commits'],
    ['Bias for action', 'Ship a small working thing this week', 'Rushing one way door decisions'],
    ['Extreme ownership', 'Chase the blocker yourself', 'Blaming the customer\u2019s IT team'],
    ['Humility', 'Users know their work better than you do', 'Telling users they are wrong'],
    ['Write it down', 'Notes, decisions and runbooks others can follow', 'Knowledge that lives only in your head']])}
{note('The FDE role is also copied badly. In March 2026 The Pragmatic Engineer reported engineers hired as FDEs who were really doing sales work, and one quit after four weeks. Before you join, ask how much production code FDEs ship and who owns the quota.', 'warn')}
''', kw=['outcome over output', 'two way door', 'one way door', 'ownership', 'bias for action', 'relabelled roles'])

K.lesson('why', 'Why companies need FDEs now', f'''
{talk('Buying AI is easy. Making it work inside a real company is hard. In August 2025 a report from MIT\u2019s NANDA project said that only about five percent of company generative AI pilots were producing fast revenue gains. The reason was not that the models were weak. The tools did not learn the company\u2019s way of working and were not wired into its systems. The same report found that solutions bought from or built with an outside partner succeeded about two thirds of the time, while purely internal builds succeeded about a third as often. That gap, between a clever model and a working system inside a company, is exactly the job of an FDE.')}
{story('Most AI pilots stall', 'August 2025', '<p>MIT\u2019s NANDA project studied 150 interviews, 350 surveys and 300 public deployments. About 5 percent of pilots reached fast revenue gains. The main problem was a learning and integration gap, not model quality. Partnered solutions did much better than internal builds.</p>', 'https://fortune.com/2025/08/18/mit-report-95-percent-generative-ai-pilots-at-companies-failing-cfo/')}
{table(['Company', 'Posted pay range for FDEs (base, US dollars)', 'Source'], [
    ['OpenAI', '185,000 to 300,000 plus equity', 'OpenAI careers page, December 2026'],
    ['Anthropic', 'about 200,000 to 320,000', 'Anthropic job posts, December 2026'],
    ['Databricks', '152,900 to 210,200', 'Databricks careers page'],
    ['Harvey', '165,000 to 200,000', 'Job post, removed February 2026']])}
{note('Job post counts for FDE roles grew by more than 800 percent between January and September 2025 according to Indeed figures quoted by Salesforce. Counts like this are noisy, because many companies relabel other roles as FDE.', 'tip')}
{see('genai', 'ga-careers', 'Careers in generative AI', 'Where the FDE sits among AI engineer, ML engineer and applied scientist roles.')}
''', kw=['MIT NANDA', 'GenAI divide', 'pilot failure', 'integration gap', 'salary', 'demand'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('You do not need ten years of experience to start, but you do need to be a solid engineer who likes people. This course climbs from the role itself, through discovery and scoping, building and proving AI systems, getting through the customer\u2019s networks and security, shipping and running the system, and finally handing it over and growing your career. Each chapter links to the full subjects on this site, such as Python, SQL, RAG and AI agents, instead of teaching them again.')}
{ladder(
    '<p>An FDE is an engineer who goes to one customer and makes the software really work there.</p>',
    '<p>Run discovery, write a scope, build a prototype on real data, demo it and pass a security review.</p>',
    '<p>Design for load, wire into identity and legacy systems, prove quality with evals, ship and run it safely.</p>',
    '<p>Lead a whole account, turn field lessons into product, and judge what to build custom and what to productise.</p>')}
{grow('Explain the role with the plumber story.', 'Run a small engagement from first call to demo.', 'Lead deployments across a whole industry and shape the product.')}
{lab('Read three real job posts', 'Find three FDE job posts from different companies. For each, write down the code languages, the travel percentage, whether there is a sales quota, and one sentence on what the engineer will own. Paste each post into the classifier program in this chapter and see what it says.')}
{ts('classify_post.ts', CLASSIFY_TS, {2: 'Signal phrases for each role, all lower case.', 9: 'Lower case the post once so every check is case blind.', 13: 'Count how many signal phrases appear in the post.', 15: 'Keep the role with the most signals.', 21: 'This sample post is a sales role, so it prints Sales engineer.'})}
''', kw=['beginner', 'expert', 'roadmap', 'learning path'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>FDE</b>: a software engineer embedded with one customer, writing production code on their systems and owning an outcome.',
    '<b>Origin</b>: Palantir\u2019s Deltas, one customer and many capabilities, against Devs, one capability and many customers.',
    '<b>Different from</b>: product engineers (little customer time), sales engineers (win the deal), consultants (advice, billed by time), architects (mostly design).',
    '<b>Mindset</b>: outcome over output, decide two way doors fast and one way doors slowly, own the blockers, write it down.',
    '<b>Why now</b>: most AI pilots stall on integration, not on model quality.'],
    'Role and the field 1.2: the engagement life cycle from kickoff to handover.')}
{files('Two tasks: score a decision as a one way or two way door, and pick the role that owns a task.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does FDE stand for?', ['Full development engineer', 'Forward deployed engineer', 'Front desk engineer', 'Field data expert'], 1, 'Forward.', 'Forward deployed engineer.')
K.quiz('e', 'An FDE mostly writes code', ['For every customer at once', 'Inside one customer\u2019s systems and data', 'Only for demos', 'Never'], 1, 'Embedded.', 'Production code on the customer\u2019s infrastructure.')
K.quiz('e', 'Which story best matches an FDE?', ['A plumber who fixes the leak behind your wall', 'A shop that only sells taps', 'A designer who draws a tap', 'A delivery driver'], 0, 'Comes to you and fixes it.', 'The FDE closes the last mile inside the customer.')
K.quiz('m', 'At Palantir, what did a Delta build?', ['One capability for many customers', 'Many capabilities for one customer', 'Only slides', 'Only hardware'], 1, 'One customer.', 'A Dev builds one capability for many customers.')
K.quiz('m', 'Which role usually carries a sales quota?', ['FDE', 'Sales or solutions engineer', 'Product engineer', 'Site reliability engineer'], 1, 'Winning the deal.', 'FDEs normally have no quota.')
K.quiz('m', 'Which decision is a one way door?', ['Choosing a chart library in a prototype', 'Renaming a variable in your branch', 'Deleting the only copy of last year\u2019s logs', 'Changing a button colour'], 2, 'Can it be undone?', 'Once data is gone you cannot walk it back.')
K.quiz('m', 'According to the MIT NANDA report, why did most AI pilots stall?', ['The models were too weak', 'A learning and integration gap inside the company', 'Too much funding', 'Laws banned them'], 1, 'Not the model.', 'Tools were not wired into how the company works.')
K.quiz('h', 'A job post says: carry a quota, run demos, help win deals. What is it most likely?', ['A true FDE role', 'A sales engineering role with an FDE title', 'A research role', 'A data science role'], 1, 'Follow the quota.', 'The Pragmatic Engineer found many such relabelled roles in 2026.')
K.quiz('h', 'Which pairing does Salesforce describe for its FDE pods?', ['One deployment strategist and two FDEs on one client for about three months', 'Ten FDEs per client for a year', 'One FDE for all clients', 'FDEs only in sales'], 0, 'A small pod.', 'Strategist owns the business case, FDEs build.')
K.quiz('h', 'Your customer\u2019s firewall ticket has waited two weeks. The best FDE move is', ['Wait quietly', 'Build against sample data, write down the exact access needed and chase the owner', 'Copy production data to your laptop', 'Give up'], 1, 'Ownership without shortcuts.', 'Never move real data around a security control.')
K.quiz('x', 'Interview: tell us how an FDE differs from a solutions architect.', ['They are the same', 'An FDE writes and ships production code on the customer\u2019s infrastructure and owns an outcome, while an architect mostly designs and advises', 'An architect writes more code', 'An FDE only sells'], 1, 'Who writes the code.', 'OpenAI describes its architects as mostly advisory and its FDEs as writing code on the customer\u2019s systems.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'An FDE works 40 hours a week and spends 70 percent of it with the customer. How many hours is that?', '28', 'Multiply.', ['70 percent is 0.70.', '40 &times; 0.70.', eq('28 hours')], check=28)
K.calc('e', 'A decision is hard to undo (2 points), takes 30 hours to reverse and reaches the whole customer company (2 points). Using points = undo + hours / 10 + reach, how many points?', '7', 'Add the three parts.', ['2 + 30 / 10 + 2.', '2 + 3 + 2.', eq('7 points')], check=7)
K.calc('m', 'Is a decision with undo 0, 15 hours to reverse and reach 1 a one way door if the line is 4 points? Give its points.', '2.5', 'Compare with 4.', ['0 + 15 / 10 + 1.', '= 2.5.', eq('2.5 &lt; 4, a two way door')], check=2.5)
K.calc('m', 'A pod has 1 strategist and 2 FDEs for 3 months. How many FDE months is that?', '6', 'People times months.', ['Count only the FDEs: 2.', '2 FDEs &times; 3 months.', eq('6 FDE months')], check=6)
K.calc('h', 'Out of 300 AI pilots, about 5 percent reach fast revenue gains. About how many is that?', '15', 'Percent of a number.', ['5 percent is 0.05.', '300 &times; 0.05.', eq('15 pilots')], check=15)
K.calc('h', 'A product engineer spends 15 percent and an FDE 70 percent of a 40 hour week with customers. How many more hours does the FDE spend?', '22', 'Work out both, then subtract.', ['FDE: 40 &times; 0.70 = 28.', 'Engineer: 40 &times; 0.15 = 6.', eq('28 &minus; 6 = 22 hours')], check=22)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('door', 'e', 'Score a decision',
         '<p>Write <code>door(undo, hours, reach)</code>. undo is one of <code>"easy"</code>, <code>"hard"</code> or <code>"never"</code> worth 0, 2 and 4 points. reach is one of <code>"me"</code>, <code>"team"</code>, <code>"org"</code> or <code>"all"</code> worth 0, 1, 2 and 3. Add hours divided by 10. Return <code>"one way"</code> when the total is 4 or more, otherwise <code>"two way"</code>.</p>',
         '''
def door(undo, hours, reach):
    # your code here
    pass
''', [('door("easy", 2, "me")', 'two way'), ('door("never", 0, "me")', 'one way'), ('door("hard", 10, "team")', 'one way'), ('door("hard", 9, "me")', 'two way')],
         '''
def door(undo, hours, reach):
    points = {"easy": 0, "hard": 2, "never": 4}[undo]
    points += hours / 10
    points += {"me": 0, "team": 1, "org": 2, "all": 3}[reach]
    return "one way" if points >= 4 else "two way"
''', 'Use two small dictionaries for the points.', '<p>Writing the rule down as code makes your team decide the same way every time.</p>')
K.assign('owner', 'm', 'Who owns the task',
         '<p>Write <code>owner(code, customer, presale)</code>. code and customer are scores from 0 to 10, presale is True or False. If code is 6 or more, return <code>"FDE"</code> when customer is 4 or more, else <code>"SWE"</code>. Else if code is 3 or more, return <code>"Solutions architect"</code>. Else if customer is 4 or more, return <code>"Sales engineer"</code> when presale is True, else <code>"Consultant"</code>. Otherwise return <code>"Not an engineering task"</code>.</p>',
         '''
def owner(code, customer, presale):
    # your code here
    pass
''', [('owner(8, 8, False)', 'FDE'), ('owner(9, 2, False)', 'SWE'), ('owner(4, 6, False)', 'Solutions architect'), ('owner(2, 7, True)', 'Sales engineer'), ('owner(1, 8, False)', 'Consultant'), ('owner(1, 1, False)', 'Not an engineering task')],
         '''
def owner(code, customer, presale):
    if code >= 6:
        return "FDE" if customer >= 4 else "SWE"
    if code >= 3:
        return "Solutions architect"
    if customer >= 4:
        return "Sales engineer" if presale else "Consultant"
    return "Not an engineering task"
''', 'Check code depth first, then customer time.', '<p>The same two questions sort almost every customer facing job.</p>')

K.must('FDE', 'A software engineer embedded with one customer, writing production code on their infrastructure and owning an outcome there.')
K.must('Delta and Dev', 'Palantir: a Delta builds many capabilities for one customer, a Dev one capability for many customers.')
K.must('Two questions', 'How deep is the code, and how much time is spent inside one customer. FDEs score high on both.')
K.must('Doors', 'Two way doors can be undone, decide them fast. One way doors cannot, write them down and ask the owner.')
K.must('Why now', 'About 5 percent of AI pilots reached fast revenue gains in the 2025 MIT NANDA study. The gap is integration, which is FDE work.')

T = K.topic(
    slug='fd-role', topic='fd-role', step=(1, 'The role', 'fd-r1', 'What an FDE is, how an engagement runs and what life onsite is like.', 'Beginner'),
    title='What a forward deployed engineer is', short='What an FDE is', badge='1.1', minutes=45,
    lead='The engineer who goes to one customer and makes the software really work there: where the role came from, how it differs from nearby jobs, a week in the life, the mindset and why AI companies hire so many now.',
    desc='forward deployed engineer, FDE, Palantir Delta, solutions architect, sales engineer, consultant, two way door, MIT NANDA, FDE salary',
    summary='What an FDE does, where the role came from, how it differs from nearby jobs and the mindset it needs.',
    keywords=['FDE', 'forward deployed engineer', 'Palantir Delta', 'two way door', 'outcome'],
    recap='<p>Go to one customer, solve the real problem with real code, and carry the lesson back to the product.</p>',
    added='2026-12-19')
