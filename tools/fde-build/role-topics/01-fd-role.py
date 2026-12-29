# Role and the field 1.1: what a forward deployed engineer is. Checked against The Pragmatic Engineer, "Forward
# deployed engineers" (Palantir's Delta and Dev, and Colin Jarvis on the FDE role at OpenAI, 2025), "Is the FDE role
# becoming less desirable" (March 2026), PostHog's FDE handbook post, the Salesforce FDE blog post, the OpenAI and
# Anthropic FDE job posts (December 2026), Fortune on the MIT NANDA GenAI Divide report (18 August 2025), the
# AssemblyAI FDE job board (Onboarding, Triage, Partnerships), Nabeel Qureshi, "Reflections on Palantir" (his section
# on morality), and the EU AI Act, Regulation (EU) 2024/1689 (Article 5 and Annex III) on EUR-Lex.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, lab, story, field, script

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

K.code('revenue', r'''
# Revenue literacy on made up accounts: subscription ARR, consumption run rate and net revenue retention
PRICE_PER_MILLION = 10.0   # a made up blended price per million tokens, not a real price list

accounts = {
    # name: (yearly subscription, tokens used last month in millions, total ARR one year ago)
    "Made up bank": (100_000, 3_000, 300_000),
    "Made up hospital": (50_000, 500, 80_000),
    "Made up retailer": (0, 1_200, 200_000),
}

total_now = total_then = 0
for name, (subscription, tokens_m, arr_then) in accounts.items():
    run_rate = tokens_m * PRICE_PER_MILLION * 12      # last month of usage, times 12
    arr_now = subscription + run_rate
    total_now += arr_now
    total_then += arr_then
    print(f"{name:17s} subscription {subscription:>8,} + usage {run_rate:>9,.0f} = ARR {arr_now:>9,.0f}"
          f"  (a year ago {arr_then:,})")
print(f"Net revenue retention: {total_now:,.0f} / {total_then:,} = {total_now / total_then:.1%}")
''')

K.code('usecheck', r'''
# Review requested uses against a made up acceptable use policy and write a decision record for each
from datetime import date

POLICY = [  # (words that mark the use, verdict, why)
    ("emotion", "out of bounds", "reading staff emotions at work is a banned practice under the EU AI Act"),
    ("social score", "out of bounds", "social scoring of people is a banned practice under the EU AI Act"),
    ("hiring", "needs review", "employment decisions are a high risk area in Annex III of the EU AI Act"),
    ("loan", "needs review", "credit decisions about people are a high risk area in Annex III"),
]

def review(request):
    text = request.lower()
    for words, verdict, why in POLICY:
        if words in text:
            return verdict, why
    return "allowed", "no policy line matched, normal engineering review"

requests = [
    "Summarise support tickets for the weekly report",
    "Rank hiring applicants by CV for the recruiters",
    "Score staff emotion from webcam video during calls",
]
for r in requests:
    verdict, why = review(r)
    owner = {"allowed": "FDE", "needs review": "legal and trust team", "out of bounds": "decline in writing"}[verdict]
    print(f"{date(2026, 3, 2)} | {verdict:13s} | {owner:20s} | {r}")
    print(f"{'':10s}   why: {why}")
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
# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'What a forward deployed engineer does', f'''
<h3>The boiler in the old school</h3>
<p>An old school buys a new heating boiler. It is a good one, with a five star label. It is delivered on a pallet and left in the yard with a thick manual. Three weeks later the classrooms are still cold. The pipes in the cellar are from 1962 and have a size nobody makes any more, the caretaker does not know which valve belongs to which wing, and the electricity in the boiler room is not strong enough.</p>
<p>Nothing is wrong with the boiler. What is missing is somebody who goes down into the cellar with a torch, looks at what is really there, makes the adapters, finds the right valve together with the caretaker, and stays until the last classroom is warm.</p>
<p>Software has the same problem. A company buys a clever product, and between the product and the daily work there is a cellar full of old pipes. The engineer who goes down there is called a forward deployed engineer, FDE for short.</p>
{wwh('An FDE is a software engineer embedded with one customer, who writes production code inside that customer\u2019s systems, owns an outcome there, and feeds what they learn back into the product.',
     'Great software often fails inside real companies. The data is messy, the systems are old, the rules are strict, and nobody has time to wire things together. Someone has to close that last mile, and that someone must be able to code.',
     'Go to the customer, find the real problem, get access to the data, build a small working version fast, prove it works with tests the customer agrees to, put it into production safely, hand it over, and report what the product should learn.')}
<h3>Taking the name apart</h3>
<p>&ldquo;Deployed&rdquo; comes from the army and means sent out to where things happen. &ldquo;Forward&rdquo; means right at the front, and not at headquarters. And &ldquo;engineer&rdquo; is meant seriously. An FDE does not write a report about what should be done. They write the code themselves, and they write it on the customer&rsquo;s machines.</p>
<p>Three things have to be there at the same time, and this is the best way to remember the job. Real code that runs in daily use. One single customer whose work you get to know well. And responsibility for a result there, so not &ldquo;I have delivered the interface&rdquo; but &ldquo;the claims are now read on the same day&rdquo;.</p>
<p>If one of these is missing, it is a different job. Without the code it is advice. Without the one customer it is ordinary product development. Without the result it is support.</p>
{scene('the school canteen app', '<p>A company sells a canteen ordering app to 500 schools. One big school says it is useless to them, because their fees come from an old accounts program and half the parents pay in cash. A product engineer would add this to a long list. An FDE travels to that school, sits with the accountant for two days, writes a small bridge from the old program to the app, and adds a cash option for the front desk. Lunch orders double. Then the FDE tells the product team: twenty other schools have the same old program, please build this bridge into the product.</p>')}
<h3>What the canteen story shows</h3>
<p>Look at what happened in this story, one step after another. The engineer did not begin with the app. They sat beside the accountant for two days. Only there did they see that the fees came out of an old program and that half of the parents paid in cash. In the wish list the school had sent, it only said &ldquo;app does not fit&rdquo;.</p>
<p>Then they built something small, a bridge and a button for cash. And at the end they told their own company that twenty other schools have the same old program. This last step is easily forgotten, and it is worth the most. The first school paid for finding out. The twenty others get it as part of the product.</p>
{viz('fdcompass')}
<h3>Placing a task on the map</h3>
<p>The animation asks two questions about a task and puts it on a map. How deep is the code, from 0 to 10. And how much of the work takes place with the customer, also from 0 to 10.</p>
<p>A mistake in the login of a bank that locks out 4,000 employees gets 8 and 8. It lands at the top right, in the field of the FDE: deep code inside the world of a single customer. Now choose the reusable export function. The code is just as deep, 9, but the customer only gets 2. That is a task for the product team. With the presentation before the contract it is the other way round: a lot of customer and hardly any code, so it belongs to a sales engineer.</p>
<p>Choose &ldquo;My own task&rdquo; and use the sliders for something from your own week. Many people find that a good part of their work lies in a different field than the title on their contract.</p>
''', kw=['forward deployed engineer', 'FDE', 'embedded engineer', 'customer infrastructure', 'last mile', 'outcome'])

K.lesson('delta', 'Where the role came from, and why it is everywhere now', f'''
<h3>Two kinds of cook</h3>
<p>There is a cook who develops a recipe for a chain of 300 restaurants. It has to work everywhere, with every stove and every helper. And there is one who is hired by a family for a wedding. They ask who is coming, who cannot eat nuts, what the kitchen is like, and cook for these 80 people.</p>
<p>Both are good cooks. The first cooks one dish for many. The second cooks many dishes for one.</p>
{versus('Two kinds of engineer at Palantir', ['', 'Dev (product engineer)', 'Delta (forward deployed engineer)'], [
    ['Works for', 'Many customers at once', 'One customer at a time'],
    ['Builds', 'One capability, made general', 'Many capabilities, made to fit'],
    ['Success means', 'A feature that scales', 'An outcome at that customer'],
    ['Code quality bar', 'Long lived product code', 'Fast, working code, hardened if it lasts'],
    ['Learns from', 'Usage data and requests', 'Sitting next to real users']],
    'Both are engineers. The difference is who they serve and what counts as done.')}
<h3>How the names came about</h3>
<p>Palantir made precisely this distinction in its early years. Whoever built the product was called Dev, whoever went to the customers was called Delta. The company sold to authorities and factories in which each place was different, and a program from the box would never have worked there. So the Deltas flew out, built on the spot what was missing, and brought back what was needed more than once.</p>
<p>For years this was considered a peculiarity of this one company. Investors even counted it as a weakness, because people who fly out are expensive and do not grow by themselves as software does.</p>
{story('Palantir names the role', 'early 2010s', '<p>Palantir split its engineers into Devs and Deltas. The Pragmatic Engineer quotes the company\u2019s framing: a Dev works on one capability for many customers, a Delta on one customer for many capabilities. Former Palantir staff later founded many companies, and AI companies copied the model from 2024 onward.</p>', 'https://newsletter.pragmaticengineer.com/p/forward-deployed-engineers')}
<h3>Then came the language models</h3>
<p>From 2023 onwards every company could rent a model that writes, reads and reasons. The first demonstration took an afternoon and impressed everybody. After that nothing happened for a long time. The model did not know the company&rsquo;s documents. It was not allowed into the systems. Nobody could say how often it was wrong. And the employees went on working as before.</p>
{story('Most AI pilots stall', 'August 2025', '<p>MIT\u2019s NANDA project studied 150 interviews, 350 surveys and 300 public deployments. About 5 percent of pilots reached fast revenue gains. The main problem was a learning and integration gap, not model quality. Solutions bought from or built with an outside partner succeeded about two thirds of the time, internal builds about a third as often. That gap between a clever model and a working system is exactly the job of an FDE. Critics have questioned how the 5 percent was counted, so read it as a warning sign.</p>', 'https://fortune.com/2025/08/18/mit-report-95-percent-generative-ai-pilots-at-companies-failing-cfo/')}
<p>Read the numbers from this report with some care, as the box says. But the direction is confirmed by nearly everyone who works in this field: it hardly ever fails because of the model. It fails in the cellar, with the pipes.</p>
{deep('Why the idea spread to AI companies', '<p>Large language models are powerful but general. A bank, a hospital or a law firm only gets value when the model is connected to its own documents, tools and rules, and when someone proves the answers are good enough. That work does not fit in a product release. So OpenAI, Anthropic, Databricks, Cohere, Salesforce and many startups now hire FDEs to sit with their biggest customers and make AI work there. Salesforce describes pods of one deployment strategist and two FDEs working with one client for about three months.</p>')}
<h3>What it pays</h3>
<p>That the job is in demand can be seen from the salaries in the job posts. They are on the level of experienced product engineers, and at some AI companies above it.</p>
{table(['Company', 'Posted pay range for FDEs (base, US dollars)', 'Source'], [
    ['OpenAI', '185,000 to 300,000 plus equity', 'OpenAI careers page, December 2026'],
    ['Anthropic', 'about 200,000 to 320,000', 'Anthropic job posts, December 2026'],
    ['Databricks', '152,900 to 210,200', 'Databricks careers page'],
    ['Harvey', '165,000 to 200,000', 'Job post, removed February 2026']])}
<p>These are ranges from the United States for the basic salary. In other countries they are clearly different, and a higher salary usually comes with travel, so with evenings that you do not spend at home.</p>
{note('Job post counts for FDE roles grew by more than 800 percent between January and September 2025 according to Indeed figures quoted by Salesforce. Counts like this are noisy, because many companies relabel other roles as FDE.', 'tip')}
{see('genai', 'ga-careers', 'Careers in generative AI', 'Where the FDE sits among AI engineer, ML engineer and applied scientist roles.')}
''', kw=['Palantir', 'Delta', 'Dev', 'one customer many capabilities', 'MIT NANDA', 'pilot failure', 'salary', 'demand'])

K.lesson('compare', 'FDE, software engineer, sales engineer, architect or consultant', f'''
<h3>Four people at a kitchen</h3>
<p>Somebody wants a new kitchen. In the showroom a friendly person opens drawers and shows how quietly they close. An architect draws a plan. An adviser says for a fee which of three offers is the best. And then somebody comes with tools, finds out that the wall is crooked, saws the worktop to fit and leaves only when the tap runs.</p>
<p>All of them &ldquo;do kitchens&rdquo;. If you want to know who is who, watch who has sawdust on their trousers, and who is still there on the last day.</p>
{table(['Role', 'Main goal', 'Code depth', 'Customer time', 'Feeds the product'], [
    ['Product software engineer', 'Features that scale to every customer', 'Deep', 'About 10 to 20 percent', 'Builds it'],
    ['Forward deployed engineer', 'An outcome at one customer', 'Deep, production code', 'About 60 to 80 percent', 'Yes, by design'],
    ['Sales or solutions engineer', 'Win the deal', 'Demos and prototypes', 'High, before the sale', 'Sometimes'],
    ['Solutions architect', 'A sound design', 'Some, mostly advice', 'Medium to high', 'Sometimes'],
    ['Consultant', 'A delivered project, billed by time', 'Little', 'High', 'Rarely']])}
<h3>The two questions</h3>
<p>With job titles the same two questions help as on the map. How deep is the code this person writes, and how much of their time do they spend in the world of one customer.</p>
{note('The customer time figures are the ranges PostHog publishes for its own FDE and engineering roles. Other companies differ, so treat them as a rough guide.', 'tip')}
{run('hours')}
<p>The little program turns the percentages into hours. With a week of 40 hours a product engineer spends 4 to 8 with customers, an FDE 24 to 32. So of five days, three to four belong to the customer. This is not a small difference in emphasis. It is a different life.</p>
<h3>Not all FDEs do the same</h3>
<p>At larger companies the job has split up. One brings new customers from the contract to the first use. One searches for mistakes and has to be quick. One builds the tools that all the others use.</p>
{table(['FDE variant', 'What it focuses on', 'Seen as a job title at'], [
    ['Onboarding', 'Get a new customer from contract to first production use', 'AssemblyAI'],
    ['Triage', 'Debug customer issues fast and route the hard ones to engineering', 'AssemblyAI'],
    ['Partnerships', 'Make the product work inside a partner\u2019s platform', 'AssemblyAI'],
    ['Platform', 'Build the shared tools and templates other FDEs deploy with', 'OpenAI'],
    ['Vertical, for example healthcare', 'Deep work in one industry and its rules', 'OpenAI']])}
{note('These titles were seen on job boards in December 2026. Titles change often, so read what the post asks you to own.', 'tip')}
<h3>The line at the signature</h3>
<p>Between the time before the contract and the time after it there is a line, and much trouble comes from the fact that nobody draws it.</p>
{versus('Before the signature and after it', ['', 'Pre-sales (before the contract)', 'Post-sales (after the contract)'], [
    ['Who leads', 'Account executive and sales or solutions engineer', 'FDE, with the account team in support'],
    ['FDE role', 'Sometimes joins late for a technical check on real data', 'Owns delivery of the outcome'],
    ['Output', 'A demo, a proof of concept, answers for the security team', 'Production code, evals, a runbook, a handover'],
    ['Measured by', 'Deal signed', 'Time to first value, real usage, renewal'],
    ['Hand off', 'Account team writes what was promised, to whom, and the success measure', 'FDE reads it on day one and flags any promise it cannot keep']],
    'Ask for the hand off note before you start. A promise made in the sale becomes your scope.')}
<p>Before the signature everybody wants to hear yes. Things are promised in a friendly conversation that later turn out to be three weeks of work. Afterwards you stand there, and the customer says: &ldquo;But we were told.&rdquo; So ask for a page on which it says what was promised, to whom, and how success will be measured. Do it on the first day, when a correction is still a friendly talk.</p>
{run('classify')}
<h3>Reading a job post</h3>
<p>The program goes through a job post and counts words that give the role away. &ldquo;Production code&rdquo;, &ldquo;embedded&rdquo;, &ldquo;deploy&rdquo;, &ldquo;own the outcome&rdquo; speak for an FDE, &ldquo;quota&rdquo; and &ldquo;win the deal&rdquo; for sales, &ldquo;billable&rdquo; and &ldquo;workshop&rdquo; for a consultant. In the example there are six words for the FDE, one for sales, since &ldquo;demo&rdquo; occurs, and none for the consultant.</p>
<p>You can use this by hand with each post. Do not read the title. Underline the verbs. What will you be doing on a Tuesday at eleven o&rsquo;clock. If all the verbs are &ldquo;present&rdquo;, &ldquo;support&rdquo; and &ldquo;accompany&rdquo;, then hardly any code will come of it, no matter what it says at the top.</p>
{see('agents', 'ag-careers', 'Agent engineering careers', 'The careers chapter of the AI Agents subject compares AI engineer, agent engineer and FDE roles side by side.')}
''', kw=['software engineer', 'sales engineer', 'solutions architect', 'consultant', 'FDE variants', 'onboarding', 'triage', 'pre-sales', 'post-sales'])

K.lesson('money', 'How the vendor earns and how your impact is counted', f'''
<h3>Season ticket and single trip</h3>
<p>A swimming pool sells two things. The season ticket costs the same whether you come every day or never. The single ticket is paid each time. For the pool the season ticket is pleasant, because the money is safe. But whoever has bought one and never comes will not buy one next year.</p>
<p>AI companies earn in both ways. A fixed amount per year, or a price for what is used, mostly by the number of tokens. A token is a piece of a word, and in English three quarters of a word on average.</p>
{table(['Term', 'Plain meaning', 'Why an FDE cares'], [
    ['ARR, annual recurring revenue', 'What the customer pays per year on repeat contracts', 'The size of the account, often the reason you are there'],
    ['Consumption or usage revenue', 'Money that grows with use, for example price per million tokens', 'Revenue only arrives when your system is used in production'],
    ['Run rate', 'Last month of usage revenue times 12', 'A quick way to turn usage into a yearly number'],
    ['Renewal', 'The customer signs again at the end of the term', 'The value you proved is what gets them to sign'],
    ['Expansion', 'The customer buys more: new teams, new use cases', 'A second use case often starts from your first win'],
    ['Net revenue retention, NRR', 'This year\u2019s revenue from last year\u2019s customers, divided by last year\u2019s', 'Above 100 percent means existing customers grow']])}
<h3>Why this concerns an engineer</h3>
<p>With payment by use, a contract that has been signed is worth nothing yet. Only when people work with your system every day does money flow. This explains many things that otherwise seem strange: why your company is not satisfied with a successful demonstration, why it asks about daily users, and why it sends you to one customer for three months and answers another with a link to the documentation.</p>
{run('revenue')}
<h3>Reading the table</h3>
<p>There are three invented customers. The bank pays 100,000 a year as a fixed amount and used 3,000 million tokens last month. At 10 dollars per million that is 30,000 a month, times 12 is 360,000. Together 460,000, after 300,000 a year ago.</p>
<p>The hospital grew from 80,000 to 110,000. The shop has no fixed part, and its use has gone down, from 200,000 to 144,000.</p>
<p>At the bottom is the number that investors look at first. All existing customers together now bring in 714,000, and a year ago it was 580,000. 714 divided by 580 is 1.231, so 123.1 percent. Even without a single new customer the company would have grown by almost a quarter. And if you look more closely, you see that this comes from the bank alone, and that somebody should call the shop.</p>
{table(['How an FDE\u2019s impact is measured', 'What it looks like'], [
    ['Time to first value', 'Days from contract to the first real user getting a real result'],
    ['Production usage', 'Daily active users, tasks done, tokens used in production rather than in tests'],
    ['Business outcome', 'The customer\u2019s own number moved: hours saved, errors cut, claims paid faster'],
    ['Expansion', 'New use cases and teams that follow the first one'],
    ['Product learning', 'Field notes that became product features']])}
<h3>What your own work is measured by</h3>
<p>The first line is the time until the first real benefit. Not until the first demonstration, but until a real person gets a real result out of it. Whoever is asked after half a year what they have done should be able to answer with a number that belongs to the customer: &ldquo;Reading a claim used to take nine days and now takes one.&rdquo;</p>
<p>So write down on the first day how things are now. Without a number from before there is no improvement afterwards, only a feeling. This is forgotten surprisingly often, and later it cannot be made up for.</p>
{deep('Why FDEs go to some accounts and not others', '<p>An FDE is expensive, so vendors place them where the work can pay back: accounts with large possible usage, a strategic name other buyers will follow, or a problem that will teach the product something new. a16z suggests a vendor focus on 3 to 5 customers at a time. Small accounts are usually served with self serve docs and templates instead. When you understand this, a request to spend two weeks on a tiny custom report reads differently.</p>')}
{note('All prices and accounts in the program are made up. Real token prices change often and differ by model, so never quote them from memory to a customer.', 'warn')}
''', kw=['ARR', 'consumption revenue', 'usage based pricing', 'run rate', 'renewal', 'expansion', 'net revenue retention', 'time to first value'])

K.lesson('day', 'A week in the life', f'''
<h3>The vet in the country</h3>
<p>A vet in the country has a plan in the morning with six farms on it. At the second one a calf is coming the wrong way round, and the plan is worth nothing. In the evening they have been to four farms, everything important was done, and one farmer has been phoned. Whoever judges the day by the plan would call it a bad one.</p>
<p>This is what the week of an FDE looks like. There is a plan, it is useful, and by Tuesday it is wrong.</p>
{steps('The shape of a typical engagement week', [
    '<b>Listen</b>: sit with users, watch the real work, write down the pain in their words.',
    '<b>Unblock</b>: chase data access, accounts, network rules and approvals.',
    '<b>Build</b>: write code on the customer\u2019s systems, small and working first.',
    '<b>Prove</b>: show it to users, run tests the customer agrees with, measure.',
    '<b>Report</b>: a short written update to the customer and a field note to your own product team.'])}
<h3>A week in detail</h3>
<p>On Monday you sit beside three people while they work, and you say little. In the afternoon you know that the most annoying step is not in any document: for each case they type a number from one program into another.</p>
<p>On Tuesday it turns out that the access you were promised does not exist. Instead of waiting you write a short message to the person who can approve it, with everything they need to say yes. And in the meantime you build with invented data that has the same form.</p>
<p>On Wednesday the first version runs. Three users try it. One of them does not find the button, and you do not explain to them where it is, but write down that it is in the wrong place.</p>
<p>On Thursday you move it, write tests, and plan with the IT department when it may go live. On Friday you write two short texts. One to the customer: this was done, this is open, this I need from you. And one home to the product team: this broke for the third time, and it was with the third customer.</p>
{field('the first week', [
    ['The data you were promised is not ready', 'Build against a small sample, write down the exact access you need and who can approve it'],
    ['Two managers want different things', 'Write both asks down, ask who owns the decision, and agree one success measure'],
    ['Your laptop cannot reach their systems', 'Ask for a customer laptop or a jump host early, it can take weeks'],
    ['Users are polite but not using the tool', 'Sit with them during real work and watch where they give up']])}
<h3>How much of it is code</h3>
<p>People who come from product development are surprised at how little of the week is typing. On a good week it is half. The other half is listening, writing, waiting in a clever way, and convincing.</p>
<p>This other half is not a disturbance of the real work. If the approval arrives two weeks earlier because you wrote a clear message, this has brought the project further than any code you could have written in those two weeks.</p>
{see('fde', 'fd-onsite', 'Onsite, travel and ambiguity', 'The rest of this part covers the first week, travel and acting when nobody has the answer.')}
''', kw=['day in the life', 'onsite', 'unblock', 'status update', 'field note', 'travel'])

K.lesson('mindset', 'The FDE mindset', f'''
<h3>Shoes and tattoos</h3>
<p>You can take shoes back to the shop. If they pinch, you exchange them, and that costs you half an hour. A tattoo stays. Nobody thinks about buying shoes for three weeks, and nobody should decide on a tattoo at the cash desk.</p>
<p>A great deal of time is lost in companies because shoes are discussed like tattoos. And now and then something terrible happens because somebody got a tattoo as if it were shoes.</p>
{viz('fddoor')}
<h3>Counting points for a decision</h3>
<p>The animation makes a small calculation out of this. How hard is it to undo: easy gives 0, hard 2, never 4. How many hours would it take, divided by ten. And whom does it affect: only me 0, the team 1, the company 2, everybody 3.</p>
<p>Renaming columns in the customer&rsquo;s shared database is hard to undo, that is 2. It would take 30 hours to turn it back, 3 more. And it affects the whole company, 2 more. That makes 7. From 4 on it counts as a door through which you only go in one direction. So write it down, ask the one it belongs to, take your time.</p>
<p>Now choose the charting library. Easy to undo, two hours, only you: 0.2 points. Choose one and go on. If it was the wrong one, you will have lost two hours. A meeting about it with four people for an hour would have cost four.</p>
{run('doors')}
<p>The program does the same for three decisions and writes them down in a form that can be opened in a spreadsheet. Deleting last year&rsquo;s logs gets 14 points, by far the most. The &ldquo;free disk space&rdquo; that is given as a reason sounds harmless. This is precisely why the list is useful. It asks about the consequences and not about how harmless something sounds.</p>
{table(['Habit', 'What it looks like', 'What it is not'], [
    ['Outcome over output', 'Measure the business result the customer cares about', 'Counting features or commits'],
    ['Bias for action', 'Ship a small working thing this week', 'Rushing one way door decisions'],
    ['Extreme ownership', 'Chase the blocker yourself', 'Blaming the customer\u2019s IT team'],
    ['Humility', 'Users know their work better than you do', 'Telling users they are wrong'],
    ['Write it down', 'Notes, decisions and runbooks others can follow', 'Knowledge that lives only in your head']])}
<h3>The five habits in daily life</h3>
<p>&ldquo;Outcome over output&rdquo; means that you ask yourself in the evening what is different for the customer now, and not how many lines you have written. Sometimes the best day is the one on which you deleted a function because a changed form made it unnecessary.</p>
<p>&ldquo;Extreme ownership&rdquo; is easily misunderstood. It does not mean that you do everything yourself. It means that no problem ends at you with the sentence &ldquo;that is not my area&rdquo;. If the network department is slow, it is not your fault, but it is your problem.</p>
<p>And &ldquo;write it down&rdquo; is what makes you replaceable, in the good sense. You will leave at some point. What is only in your head leaves with you.</p>
{note('The FDE role is also copied badly. In March 2026 The Pragmatic Engineer reported engineers hired as FDEs who were really doing sales work, and one quit after four weeks. Before you join, ask three things: how much production code FDEs shipped last quarter, who owns the outcome at the customer, and whether the role carries a sales quota.', 'warn')}
''', kw=['outcome over output', 'two way door', 'one way door', 'ownership', 'bias for action', 'relabelled roles'])

K.lesson('ethics', 'Acceptable use, ethics and honest limits', f'''
<h3>The locksmith and the wrong door</h3>
<p>A locksmith is asked to open a door. The customer is friendly, pays well, and the lock is simple. But it is not their flat. It is the flat of somebody who has moved out and does not want to be found.</p>
<p>The locksmith can do it. This is not the question. The question is whether they ask beforehand whose door it is.</p>
<p>You will be asked for things that can be built and should not be built. Mostly without bad intentions. A manager is worried about their people and wants to &ldquo;see who is not doing well&rdquo;. This turns into a camera that judges faces.</p>
{wwh('An acceptable use policy is the vendor\u2019s written list of uses its AI may not be put to, and uses that need extra care. Laws such as the EU AI Act add banned practices and high risk areas with strict duties.',
     'The FDE is often the first person to hear what a customer really wants to do. A harmful use caught in a scoping call costs nothing. The same use found after launch can hurt people and end the account.',
     'Check every new use case against the policy and the law, sort it as allowed, needs review or out of bounds, escalate the middle group inside your company, and record the decision with the reasons.')}
{table(['Kind of request', 'Example (made up)', 'What the FDE does'], [
    ['Allowed', 'Summarise support tickets for a weekly report', 'Normal engineering review and build'],
    ['Needs review: a high risk area', 'Rank job applicants, decide on loans, triage patients', 'Escalate to your legal and trust team, plan human review, logging and evals before any build'],
    ['Out of bounds: banned by policy or law', 'Read staff emotions from webcams at work, score citizens\u2019 social behaviour', 'Decline in writing, explain the rule, offer a lawful alternative if one exists'],
    ['Grey: lawful but you are unsure', 'A use that could harm a vulnerable group', 'Do not decide alone. Ask your manager and policy team, and write down what was decided']])}
<h3>Three drawers</h3>
<p>Most requests belong in the first drawer, and there is nothing to talk about. Summarising support tickets harms nobody.</p>
<p>In the second are the things that decide about people: who gets a job, a loan, a place in a course. These can be built, but with care. A person has the last word, it is recorded why, and it is checked whether certain groups come off worse. This is not something you decide at the customer&rsquo;s table. You take it with you to the people in your company who are responsible for it.</p>
<p>In the third are things that are not done. In the European Union reading the feelings of employees at work is forbidden, apart from medical and safety reasons, and so is judging people with points for their social behaviour.</p>
{note('Under the EU AI Act, Article 5 bans some practices outright, such as social scoring and emotion recognition in the workplace or in schools. Annex III lists high risk areas such as employment, access to credit and essential services, education, and law enforcement, which carry duties like risk management, human oversight and logging. This is a summary for orientation, not legal advice. Your company\u2019s legal team decides.', 'warn')}
{run('usecheck')}
<h3>What the program can do and what it cannot</h3>
<p>It goes through three requests, looks for words, and puts each into a drawer with a date, the person responsible and the reason. The last column is the important one. If someone asks in a year why this was turned down, it says so there.</p>
<p>The searching for words itself is far too simple for real life. &ldquo;Find out who is about to resign&rdquo; contains none of the words and still belongs in the second drawer at least. So the program does not replace thinking. It makes sure that the thinking gets written down.</p>
{story('Grey areas at Palantir', 'about 2013 to 2021', '<p>Nabeel Qureshi writes that Palantir\u2019s customers fell into three groups: morally neutral, clearly good, and grey areas such as the military, police, immigration enforcement and health insurers. He argues such institutions need to exist, but warns that this can become an argument for doing whatever those in power want, so each case has to be judged on its own. He also notes that Palantir stopped working with one part of US immigration enforcement while it kept working with another.</p>', 'https://nabeelqu.substack.com/p/reflections-on-palantir')}
<h3>When your own company has an interest</h3>
<p>The more difficult cases are the quiet ones. Nobody wants to do anything forbidden, but what is good for the customer is less good for your company.</p>
{versus('When the customer\u2019s interest and your company\u2019s differ', ['', 'Short term pull', 'What a trusted FDE does'], [
    ['A cheaper or smaller model would do the job', 'Keep the bigger model, it earns more usage', 'Recommend what fits, with the eval numbers'],
    ['The model is not good enough for the task yet', 'Ship it and hope', 'Say so, show the failing cases, propose a safer rung or a narrower task'],
    ['The customer does not need AI for this step', 'Add AI anyway', 'Use plain code or a rule, and put AI where it adds value'],
    ['Sales promised a feature that does not exist', 'Stay quiet in the meeting', 'Correct it with your account team first, then reset the plan with the customer']],
    'Honesty about limits costs a little this quarter and earns trust for years. Customers renew with engineers they believe.')}
<p>A cheaper model would do. Your company earns less from it. Say it anyway, with the test results beside it. The customer will find out sooner or later, and then they will either remember that you told them or that you did not. An FDE lives on being believed when they say &ldquo;this will work&rdquo;. You can only spend this belief once.</p>
{script('Saying no in a scoping call', [
    ['Customer', 'We want the assistant to flag which staff seem unhappy on video calls, so managers can act.'],
    ['FDE', 'I cannot build that one. Reading staff emotions at work is outside our usage policy, and in the EU it is a banned practice. I will note it in our call summary.'],
    ['Customer', 'Then what can we do about burnout?'],
    ['FDE', 'We could summarise anonymous survey comments by theme, with your HR team reviewing every report. Shall I write that up as an option?']])}
<h3>How to say no</h3>
<p>Look at how the conversation in the box is built. First a clear no without &ldquo;actually&rdquo; or &ldquo;it would be difficult&rdquo;. Then the reason, in one sentence. Then that it will be recorded. And then the question that lies behind the request is taken seriously: what can we do about exhaustion.</p>
<p>Behind nearly each request that you have to turn down there is a real worry. Whoever only says no leaves the customer alone with it, and next week they will ask somebody else. Whoever offers a different way remains the one they talk to.</p>
{see('ai-security', 'as-euact', 'The EU AI Act', 'The AI Security subject explains the risk tiers, the banned practices and the duties for high risk systems in depth.')}
<h3>What an FDE costs and brings</h3>
<p>A calculation for the size of it. An FDE with salary, additional costs, travel and equipment costs a company in the United States around 350,000 dollars a year. If they look after three customers a year, that is about 117,000 per customer.</p>
<p>For this to be worth it, a customer has to bring in clearly more over the years. The bank from the program above went from 300,000 to 460,000 within a year, so 160,000 more. There it has paid for itself. The hospital with 30,000 more would not have.</p>
<p>This also explains why the last step, reporting back, is not a favour. If out of three customers one finding becomes a part of the product that helps 200 others, the calculation looks quite different. The FDEs who understand this are the ones who are listened to in their own company.</p>
<h3>A second example: the fish auction in Vigo</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Uxía Lorenzo works as an FDE for a company that makes software for predicting prices. Her customer is a cooperative in Vigo in the north-west of Spain, where fish is auctioned from five in the morning. The software was to suggest to the fishermen which harbour they should head for in order to get a good price. It had been bought in spring. In September three of 90 boats were using it.</p>
<p>Uxía flew there. On the first morning she stood in the hall at half past four and asked nothing. She saw that the fishermen decide at about two in the morning, out at sea, with wet gloves and a bad connection. The software sent an email with a table at six.</p>
<p>In the company they had thought that the predictions were not good enough. They were quite good. They came four hours too late and on the wrong device.</p>
<p>She built a small bridge. At half past one the system calculated with the catches that had been reported by then and sent one line by radio text to the ship&rsquo;s system: &ldquo;Vigo 6.10, Marín 5.80, hake&rdquo;. For this she had to get into the auction hall&rsquo;s program from 2004. The access took eleven days. In the meantime she worked with an invented day.</p>
<p>Then the chairman asked for something else. He wanted a list of which boats sell elsewhere. &ldquo;So that we can talk to them.&rdquo; Uxía asked what would happen to those on the list. It turned out that they were to get worse places in the hall. She said that she would not build this, that the data had been given for the prices, and wrote it down. He was annoyed for two days. Then they agreed on a number without names: how many tonnes go elsewhere and why. The most common reason was the waiting time when unloading, and something could be done about that.</p>
<p>In December 61 boats were using it. Uxía wrote home: the time of the message is more important than its accuracy, and the third customer in a row has people without email at work. In the following year the product had a function &ldquo;deliver by text message at a chosen hour&rdquo;. It was used by 40 customers, and most of them have nothing to do with fish.</p>
<h3>A wrong belief: an FDE is a developer who also has to talk</h3>
<p>Many developers think of the job like this: the real work is the code, and in addition there are, unfortunately, the meetings. Whoever goes into it with this attitude will be unhappy, and the customer will notice.</p>
<p>In Vigo the code was a few hundred lines. Any good developer could have written it in three days. What nobody else had found out was that it had to arrive at half past one and by radio. This finding was the work. The code was its result.</p>
<p>The reverse is just as wrong, though. Somebody who only talks would have written a report in which it says that the time of delivery should be optimised. And in December there would still have been three boats.</p>
''', kw=['acceptable use policy', 'usage policy', 'ethics', 'EU AI Act', 'high risk', 'banned practices', 'divided loyalty', 'honesty', 'escalate'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>An FDE writes real code inside the world of one customer and answers for a result there. They bring back what others need too. They decide quickly about things that can be undone and slowly about the others. They know what the money depends on, and they know what they will not build, before somebody asks them.</p>
<p>Something for today: take a task from your own work and give it the two numbers from the map, code depth and customer time. Then find the last decision that was discussed for longer than an hour in your team, and count its points. See whether it was shoes or a tattoo.</p>
{recap([
    '<b>FDE</b>: a software engineer embedded with one customer, writing production code on their systems and owning an outcome.',
    '<b>Origin</b>: Palantir\u2019s Deltas, one customer and many capabilities, against Devs, one capability and many customers.',
    '<b>Different from</b>: product engineers (little customer time), sales engineers (win the deal), consultants (advice, billed by time), architects (mostly design). FDE variants include onboarding, triage, partnerships, platform and vertical.',
    '<b>Money</b>: ARR, usage revenue, renewal and expansion. Your impact shows as time to first value, production usage and the customer\u2019s own number.',
    '<b>Mindset</b>: outcome over output, decide two way doors fast and one way doors slowly, own the blockers, write it down.',
    '<b>Ethics</b>: check each use against the usage policy and the law, escalate high risk uses, decline banned ones in writing, be honest about limits.'],
    'Role and the field 1.2: the engagement life cycle from kickoff to handover.')}
{ladder(
    '<p>An FDE is an engineer who goes to one customer and makes the software really work there.</p>',
    '<p>Run discovery, write a scope, build a prototype on real data, demo it and pass a security review.</p>',
    '<p>Design for load, wire into identity and legacy systems, prove quality with evals, ship and run it safely.</p>',
    '<p>Lead a whole account, read its revenue, turn field lessons into product, and judge what to build, what to productise and what to decline.</p>')}
{grow('Explain the role with the plumber story.', 'Run a small engagement from first call to demo.', 'Lead deployments across a whole industry and shape the product.')}
{lab('Read three real job posts', 'Find three FDE job posts from different companies. For each, write down the code languages, the travel percentage, whether there is a sales quota, and one sentence on what the engineer will own. Paste each post into the classifier program in this chapter and see what it says. Then find the usage policy of one AI vendor and list two uses it does not allow.')}
{ts('classify_post.ts', CLASSIFY_TS, {2: 'Signal phrases for each role, all lower case.', 9: 'Lower case the post once so every check is case blind.', 13: 'Count how many signal phrases appear in the post.', 15: 'Keep the role with the most signals.', 21: 'This sample post is a sales role, so it prints Sales engineer.'})}
{files('Two tasks: score a decision as a one way or two way door, and pick the role that owns a task.')}
''', kw=['summary', 'recap', 'roadmap', 'learning path'])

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
K.quiz('e', 'What does ARR stand for?', ['Average response rate', 'Annual recurring revenue', 'Automated release review', 'Account risk rating'], 1, 'Money per year.', 'What a customer pays each year on repeat contracts.')
K.quiz('m', 'Why does consumption revenue make production usage matter so much to the vendor?', ['It does not matter', 'Usage revenue only arrives when the system is used for real work, not in a demo', 'Tokens are free', 'It is paid up front'], 1, 'Paid per use.', 'A pilot nobody uses earns almost nothing on a usage contract.')
K.quiz('m', 'A customer asks for a tool that reads staff emotions from webcams at work. What does the FDE do?', ['Build it quietly', 'Decline in writing, explain the policy and the law, and offer a lawful alternative', 'Build it but only for managers', 'Ask the customer to sign a waiver'], 1, 'Banned practice.', 'Emotion recognition at work is banned under Article 5 of the EU AI Act and is outside typical usage policies.')
K.quiz('h', 'A request to rank job applicants with AI falls in which group?', ['Allowed with no review', 'Needs review: a high risk area under Annex III of the EU AI Act', 'Always banned', 'Not an AI use'], 1, 'Employment.', 'Escalate it, then plan human oversight, logging and evals before any build.')
K.quiz('h', 'Who usually leads before the contract is signed?', ['The FDE alone', 'The account executive with a sales or solutions engineer', 'The customer’s IT team', 'Nobody'], 1, 'Pre-sales.', 'The FDE owns delivery after the signature and should read the hand off note on day one.')
K.quiz('x', 'Interview: tell us how an FDE differs from a solutions architect.', ['They are the same', 'An FDE writes and ships production code on the customer\u2019s infrastructure and owns an outcome, while an architect mostly designs and advises', 'An architect writes more code', 'An FDE only sells'], 1, 'Who writes the code.', 'OpenAI describes its architects as mostly advisory and its FDEs as writing code on the customer\u2019s systems.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'An FDE works 40 hours a week and spends 70 percent of it with the customer. How many hours is that?', '28', 'Multiply.', ['70 percent is 0.70.', '40 &times; 0.70.', eq('28 hours')], check=28)
K.calc('e', 'A decision is hard to undo (2 points), takes 30 hours to reverse and reaches the whole customer company (2 points). Using points = undo + hours / 10 + reach, how many points?', '7', 'Add the three parts.', ['2 + 30 / 10 + 2.', '2 + 3 + 2.', eq('7 points')], check=7)
K.calc('m', 'Is a decision with undo 0, 15 hours to reverse and reach 1 a one way door if the line is 4 points? Give its points.', '2.5', 'Compare with 4.', ['0 + 15 / 10 + 1.', '= 2.5.', eq('2.5 &lt; 4, a two way door')], check=2.5)
K.calc('m', 'A pod has 1 strategist and 2 FDEs for 3 months. How many FDE months is that?', '6', 'People times months.', ['Count only the FDEs: 2.', '2 FDEs &times; 3 months.', eq('6 FDE months')], check=6)
K.calc('h', 'Out of 300 AI pilots, about 5 percent reach fast revenue gains. About how many is that?', '15', 'Percent of a number.', ['5 percent is 0.05.', '300 &times; 0.05.', eq('15 pilots')], check=15)
K.calc('h', 'A product engineer spends 15 percent and an FDE 70 percent of a 40 hour week with customers. How many more hours does the FDE spend?', '22', 'Work out both, then subtract.', ['FDE: 40 &times; 0.70 = 28.', 'Engineer: 40 &times; 0.15 = 6.', eq('28 &minus; 6 = 22 hours')], check=22)

K.calc('m', 'A customer used 2,000 million tokens last month at a made up 5 dollars per million. What is the usage run rate for a year, in dollars?', '120000', 'Month times 12.', ['One month: 2,000 &times; 5 = 10,000 dollars.', 'Run rate: 10,000 &times; 12.', eq('120,000 dollars a year')], check=120000)
K.calc('h', 'Last year’s customers paid 500,000 dollars. This year the same customers pay 600,000. What is the net revenue retention in percent?', '120', 'Now divided by then.', ['600,000 / 500,000 = 1.2.', '1.2 &times; 100.', eq('120 percent, existing customers grew')], check=120)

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
K.must('Money map', 'ARR, usage revenue, renewal and expansion. FDE impact shows as time to first value, production usage and the customer’s own number.')
K.must('Acceptable use', 'Check every use case against the usage policy and the law. Escalate high risk uses, decline banned ones in writing, and record the decision.')

T = K.topic(
    slug='fd-role', topic='fd-role', step=(1, 'The role', 'fd-r1', 'What an FDE is, how an engagement runs and what life onsite is like.', 'Beginner'),
    title='What a forward deployed engineer is', short='What an FDE is', badge='1.1', minutes=55,
    lead='The engineer who goes to one customer and makes the software really work there: where the role came from, how it differs from nearby jobs, how the vendor earns, a week in the life, the mindset, and the ethical lines an FDE must hold.',
    desc='forward deployed engineer, FDE, Palantir Delta, solutions architect, sales engineer, consultant, ARR, consumption revenue, net revenue retention, two way door, acceptable use policy, EU AI Act, MIT NANDA, FDE salary',
    summary='What an FDE does, where the role came from, how it differs from nearby jobs, how the vendor earns, the mindset and the ethical lines.',
    keywords=['FDE', 'forward deployed engineer', 'Palantir Delta', 'two way door', 'outcome'],
    recap='<p>Go to one customer, solve the real problem with real code, and carry the lesson back to the product.</p>',
    added='2026-12-19')
