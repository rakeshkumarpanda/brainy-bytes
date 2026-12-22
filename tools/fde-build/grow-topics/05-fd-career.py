# Hand over and grow 6.5: the FDE career. Checked against the market notes of this course (December 2026): the
# OpenAI, Anthropic (FDE and Staff FDE), Databricks, Harvey, Scale AI and Sierra job posts with their posted pay,
# travel and experience lines, Fortune (3 September 2026) on Lightcast posting growth and median advertised pay,
# Entrepreneur citing the WSJ and Christian and Timbers on supply and top tier pay, The Pragmatic Engineer,
# "Forward deployed engineers" (2025) and "Is the FDE role becoming less desirable" (March 2026), KDnuggets on the
# downsides, Flybridge on the cost of an FDE, Salesforce on its FDE pods and Nabeel Qureshi, "Reflections on
# Palantir", on founders. Pay ranges are posted ranges at the time of writing, and several posts have since closed.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, lab, story, field, script, tmpl

chapter('fd-career')
K = Kit()

K.code('gapmap', r'''
# A skills gap report: rate yourself from 0 to 5 on eight FDE skills, compare with a target profile and map each
# gap to the chapters of this course that close it. The target profile is a made up course example.
SKILLS = ["code", "data", "cloud", "ai apps", "evals", "discovery", "writing", "stakeholders"]
TARGET = {"code": 4, "data": 3, "cloud": 3, "ai apps": 5, "evals": 5, "discovery": 4, "writing": 4, "stakeholders": 4}
CHAPTERS = {
    "code": ["fd-proto", "fd-integrate"], "data": ["fd-sysmap", "fd-pipeline"], "cloud": ["fd-containers", "fd-cloud"],
    "ai apps": ["fd-llmapp", "fd-ragfield"], "evals": ["fd-evals"], "discovery": ["fd-discover", "fd-decomp"],
    "writing": ["fd-writing"], "stakeholders": ["fd-stakehold", "fd-pushback"],
}

def gaps(me, target):
    out = []
    for skill in SKILLS:
        gap = target[skill] - me.get(skill, 0)
        if gap > 0:
            out.append((gap, skill))
    return sorted(out, reverse=True)

me = {"code": 5, "data": 4, "cloud": 4, "ai apps": 2, "evals": 1, "discovery": 2, "writing": 3, "stakeholders": 2}
report = gaps(me, TARGET)
for gap, skill in report:
    print(f"{skill:13s} you {me[skill]}  target {TARGET[skill]}  gap {gap}  read: {', '.join(CHAPTERS[skill])}")
plan = [CHAPTERS[s][0] for _, s in report[:3]]
print("Next three chapters:", " -> ".join(plan))
''')

K.code('postcheck', r'''
# Is this job post a real FDE role or a relabelled sales role? Count signals, pull out the travel figure, decide.
import re

REAL = ["production code", "customer's infrastructure", "deploy", "own the outcome", "product team", "roadmap"]
SALES = ["quota", "commission", "pipeline", "win the deal", "pre-sales", "upsell"]

def check_post(post):
    text = post.lower()
    real = [w for w in REAL if w in text]
    sales = [w for w in SALES if w in text]
    travel = re.search(r"(\d+)\s*(?:-|to)?\s*(\d+)?\s*(?:%|percent) travel", text)
    if "quota" in sales or len(sales) >= 2:
        verdict = "relabelled sales role"
    elif len(real) >= 3:
        verdict = "real FDE role"
    else:
        verdict = "unclear, ask in the interview"
    return verdict, real, sales, travel.group(0) if travel else "not stated"

posts = {
    "Post A": "Write production code on the customer's infrastructure, deploy agents and own the outcome. "
              "Feed lessons to the product team. 25 to 50 percent travel.",
    "Post B": "Forward deployed engineer. Carry a quota, build the pipeline and run demos to win the deal. "
              "Commission paid quarterly.",
    "Post C": "Forward deployed engineer working with customers on AI. Deploy our tools.",
}
for name, post in posts.items():
    verdict, real, sales, travel = check_post(post)
    print(f"{name}: {verdict}")
    print(f"   real signals {len(real)}: {', '.join(real) or 'none'}")
    print(f"   sales signals {len(sales)}: {', '.join(sales) or 'none'}   travel: {travel}")
''')

K.code('offers', r'''
# Compare two made up offers on yearly pay and on what the travel costs you, not on base pay alone
WORK_DAYS = 200   # working days in a year after holidays, a round example figure

offers = {
    # name: (base, equity grant, vesting years, bonus share of base, travel share of working days)
    "Offer A, AI lab": (200_000, 400_000, 4, 0.00, 0.50),
    "Offer B, data platform": (180_000, 160_000, 4, 0.10, 0.25),
}
rows = []
for name, (base, grant, years, bonus, travel) in offers.items():
    yearly = base + grant / years + base * bonus
    away = travel * WORK_DAYS
    rows.append((name, yearly, away))
    print(f"{name:24s} pay {yearly:>9,.0f} a year, about {away:.0f} working days away from home")
(a, pay_a, away_a), (b, pay_b, away_b) = rows
extra_days = away_a - away_b
print(f"{a} pays {pay_a - pay_b:,.0f} more for {extra_days:.0f} more days away,"
      f" about {(pay_a - pay_b) / extra_days:,.0f} per extra day on the road")
''')

K.code('weekload', r'''
# A burnout early warning: add up one month of load and flag the habits that protect you before it is too late
month = {
    "accounts": 3,          # active customer accounts at once
    "travel_days": 9,       # working days away from home this month
    "late_calls": 7,        # calls outside your own working hours
    "on_call_weeks": 2,     # weeks on the support rota
    "recovery_days": 0,     # days off taken after a trip
}
LIMITS = {"accounts": 2, "travel_days": 10, "late_calls": 4, "on_call_weeks": 1}

flags = [k for k, v in LIMITS.items() if month[k] > v]
if month["travel_days"] >= 5 and month["recovery_days"] == 0:
    flags.append("recovery_days")
ADVICE = {
    "accounts": "agree a limit on active accounts with your manager, or hand one to a colleague",
    "travel_days": "ask for a fixed travel cadence, for example one week onsite in four",
    "late_calls": "set overlap hours with the customer and move the rest to written updates",
    "on_call_weeks": "ask for a rota with more people, or no on call in a travel week",
    "recovery_days": "take a day back after a long trip, and put it in the calendar before you fly",
}
print(f"{len(flags)} warning signs this month")
for f in flags:
    print(f"- {f}: {ADVICE[f]}")
print("Raise it now" if len(flags) >= 3 else "Watch it" if flags else "Healthy month")
''')

POST_TS = '''// Is this job post a real FDE role or a relabelled sales role? (twin of the Python checker)
const REAL = ["production code", "customer's infrastructure", "deploy", "own the outcome", "product team", "roadmap"];
const SALES = ["quota", "commission", "pipeline", "win the deal", "pre-sales", "upsell"];

function checkPost(post: string): string {
  const text = post.toLowerCase();
  const real = REAL.filter((w) => text.includes(w));
  const sales = SALES.filter((w) => text.includes(w));
  console.log(`real ${real.length}: ${real.join(", ") || "none"} | sales ${sales.length}: ${sales.join(", ") || "none"}`);
  if (sales.includes("quota") || sales.length >= 2) return "relabelled sales role";
  if (real.length >= 3) return "real FDE role";
  return "unclear, ask in the interview";
}

const posts = [
  "Write production code on the customer's infrastructure, deploy agents and own the outcome.",
  "Carry a quota, grow the pipeline and run demos to win the deal.",
];
for (const p of posts) console.log(checkPost(p));'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('market', 'Who hires FDEs and how big the market is', f'''
{talk('Imagine a new kind of job appears in your town, say fixing electric bikes. At first only one shop does it. Then every bike shop wants a person who can do it, and the signs in the windows multiply very fast. That is what happened to the forward deployed engineer title. Palantir used it for years, then AI companies copied it, and now banks, shops and cloud giants post FDE jobs too. Before you plan a career in it, look at who is hiring, how many of these jobs there really are, and how many people actually want them.')}
{wwh('An FDE career is a path through jobs where you sit with customers and write production code for them, from your first FDE role to staff, lead or head of an FDE team, or out into product engineering, product management or your own company.',
     'The title is hot, the pay is high and the growth numbers are huge, so it is easy to jump in for the wrong reasons or into the wrong team. A clear picture of the market helps you pick well.',
     'Know the kinds of employer, read the growth figures with their caveats, check the pay ranges in posts, and judge each team by what the job really asks you to own.')}
{table(['Kind of employer', 'Examples named in posts or press', 'What the FDE work looks like'], [
    ['AI labs', 'OpenAI, Anthropic, Cohere', 'Make a frontier model work inside a big customer: agents, retrieval, evals, model choice'],
    ['AI application startups', 'Harvey, Sierra, Ramp', 'Fit one product to each large customer, often with founder style ownership'],
    ['Data and AI platforms', 'Databricks, Palantir, Scale AI, Snowflake', 'Data pipelines, retrieval, Text2SQL and fine tuning on the customer\u2019s data'],
    ['Enterprise software and cloud', 'Salesforce, Microsoft, Google, Nvidia', 'Large pods placed with strategic clients of an existing product'],
    ['Defence and government', 'Palantir and public sector teams at AI vendors', 'Secure, often disconnected sites, clearances and strict reviews'],
    ['Companies outside tech', 'Target, Barclays, American Express', 'An internal FDE team that takes AI to the company\u2019s own business units']])}
{note('Employer names come from job posts and from press reports by Fortune (September 2026) and Entrepreneur citing the Wall Street Journal (November 2026). Hiring changes month by month.', 'tip')}
{table(['Demand figure', 'What it says', 'Source'], [
    ['Indeed, January to September 2025', 'FDE postings rose by more than 800 percent', 'Quoted by Salesforce'],
    ['Lightcast, January to August 2026', 'Postings over 1,000 percent higher than the same months of 2025, over 4,600 percent higher than 2023', 'Fortune, September 2026'],
    ['Christian and Timbers, a recruiting firm', 'About 17,000 FDEs in the US, about 2,000 of them top tier', 'Entrepreneur citing the WSJ'],
    ['Betts Recruiting', 'Only maybe 10 percent of the market wants the role', 'The Pragmatic Engineer, March 2026'],
    ['Salesforce', 'Committed to build a team of 1,000 FDEs', 'Salesforce FDE blog'],
    ['OpenAI', 'The FDE team grew from 2 people in early 2025 to more than 10 by August 2025', 'The Pragmatic Engineer']])}
{deep('How to read a growth figure', '<p>A rise of 1,000 percent means eleven times as many postings. That sounds enormous, but it starts from a small base, so a few thousand new posts can produce it. KDnuggets points out that different sources give figures from 350 to 1,165 percent for similar periods. Many posts are also other roles renamed FDE. Read growth figures as a sign of strong interest from employers, then judge each job on its own text.</p>')}
{story('Palantir alumni start companies', 'about 2013 to 2021', '<p>Nabeel Qureshi, who spent years at Palantir including a year in an Airbus factory, writes that former Palantir staff are over represented among founders, with more ex-Palantir founders than ex-Googlers in each Y Combinator batch by his count. Distyl AI is one company founded by former Palantir staff. Sitting with customers, owning outcomes and shipping fast is close to what a founder does every day.</p>', 'https://nabeelqu.substack.com/p/reflections-on-palantir')}
{see('genai', 'ga-careers', 'Careers in generative AI', 'Where the FDE sits next to AI engineer, ML engineer and applied scientist roles.')}
''', kw=['FDE career', 'FDE jobs', 'AI labs', 'Lightcast', 'job growth', 'demand', 'employer types', 'Palantir founders'])

K.lesson('into', 'Paths into the role, and what each background must add', f'''
{talk('People arrive at an FDE job from many places, like players joining a football team from different positions. A strong defender still has to learn to pass forward. A product engineer already writes good code, but may never have run a meeting with a worried customer. A sales engineer is great with customers, but may never have carried a pager for a system in production. Each starting point brings a strength and a gap. Knowing your gap tells you what to practise first.')}
{table(['You come from', 'What you already bring', 'The usual gap', 'How to close it'], [
    ['Product software engineer', 'Production code, tests, code review, on call', 'Discovery, writing for business readers, saying no to a customer', 'Run discovery interviews, write a one page readout, take a customer facing project'],
    ['Sales or solutions engineer', 'Customer calls, demos, reading a buyer', 'Production code depth, testing, owning a system after launch', 'Ship a service with tests and on call, contribute to a real code base'],
    ['Consultant', 'Workshops, structured thinking, stakeholder maps', 'Shipping code yourself, running it in production', 'Build and deploy a small product end to end, with monitoring'],
    ['Data scientist or ML engineer', 'Models, data, evaluation', 'Integration with old systems, identity, security reviews', 'Wire a model into a real app with sign in, logs and a security review'],
    ['New graduate', 'Fresh skills, energy, time to learn', 'Experience with real customers and production', 'Internships, open source, support rotations, a public project on real public data']])}
{table(['Experience asked for in posts', 'Employer and role'], [
    ['6 or more months after college', 'Palantir, Forward Deployed Software Engineer, London'],
    ['About 2 or more years', 'Scale AI and Harvey'],
    ['3 or more years of software engineering', 'Ramp'],
    ['4 or more years customer facing technical work, or software engineering plus consulting', 'Anthropic, FDE Applied AI'],
    ['5 or more years of engineering or technical deployment with customer facing work', 'OpenAI, FDE San Francisco']])}
{viz('fdcareerradar')}
{run('gapmap')}
{field('the move in', [
    ['You are a product engineer and want to try the work first', 'Ask to join a customer escalation or an onboarding project for a quarter'],
    ['You are a sales engineer and the FDE team says your code is too thin', 'Own one internal tool in production for six months, with tests and on call'],
    ['You are a new graduate and every post asks for experience', 'Start where the bar is lower, such as a post asking for months, not years, and build public projects'],
    ['You are not sure the job suits you', 'Spend a day shadowing an FDE, with permission, and watch the calls and the context switching']])}
{note('What Ramp screens for, as reported by The Pragmatic Engineer: drive, engineering fundamentals, customer empathy and communication, plus signs such as teaching experience, a service mindset, founder background and early stage startup experience.', 'tip')}
''', kw=['career change', 'from SWE to FDE', 'sales engineer to FDE', 'consultant', 'new graduate', 'skills gap', 'years of experience'])

K.lesson('ladder', 'Levels from FDE to head of FDE, and the ways out', f'''
{talk('A climbing wall has many routes to the top, and you can also climb across to another wall. The FDE ladder works like that. At first you own one piece of work at one customer. Then a whole engagement. Then the technical plan for a big account or a whole industry, while you review other FDEs\u2019 designs. At the top someone runs the whole FDE team and decides which customers get FDEs at all. And many people step across: into product engineering, product management, or their own startup. Each level is about a bigger scope, not more hours.')}
{table(['Level (generic)', 'Scope', 'Judged on', 'Evidence you bring to a promotion'], [
    ['FDE', 'One workstream inside one account', 'Shipping working code on the customer\u2019s systems, clear updates', 'Features live in production, a clean runbook, a happy user'],
    ['Senior FDE', 'A whole engagement, from scoping to handover', 'The customer\u2019s outcome, scope held, risks raised early', 'A signed scope met, an eval suite the customer accepted, a clean handover'],
    ['Staff FDE', 'Technical strategy for an account or an industry', 'Design quality across several teams, executive trust', 'Designs you reviewed, patterns reused at other customers, field reports that changed the product'],
    ['Lead FDE or deployment lead', 'Several pods and their people', 'Staffing, hiring, delivery across accounts', 'Teams that delivered, people you grew, a playbook others use'],
    ['Head or director of FDE', 'The whole FDE practice', 'Which accounts get FDEs, the economics, the link to product', 'Revenue retained and expanded, reuse across customers, a team that stays']])}
{note('This ladder is a generic picture for the course. Real titles seen in posts include Staff FDE and Head of FDE at Anthropic, Director of FDE at Harvey, Deployment Lead at OpenAI and Distinguished FDE at Salesforce. Only the Anthropic Staff post was read in full for this chapter, the others are titles from search results.', 'tip')}
{deep('What changes at staff level', '<p>The Anthropic Staff FDE post lists the work: own the technical strategy for an account or a vertical, lead discovery and advisory work, review other FDEs\u2019 designs, present to VP and C level, and build agent components that the customer then runs. It also asks for deep system design and problem decomposition and secure design in enterprise settings. Travel is about 25 percent, lower than the 25 to 50 percent of the FDE post. At this level your leverage comes from other people using your designs and patterns.</p>')}
{versus('Two ways up', ['', 'Individual contributor track', 'Manager track'], [
    ['Top titles', 'Staff, principal or distinguished FDE', 'Lead, head or director of FDE'],
    ['Your output', 'Designs, reusable components, the hardest accounts', 'Hiring, staffing, coaching, the FDE playbook'],
    ['Time with customers', 'Still high, at senior executives and on hard technical calls', 'Lower, mostly escalations and executive reviews'],
    ['Good fit if', 'You want to stay hands on and go deep', 'You get energy from growing people and running a team']],
    'Both tracks reward bigger scope. Pick the one whose daily work you enjoy.')}
{table(['Way out', 'What the FDE years give you', 'What to add'], [
    ['Product software engineer', 'Knowing how real customers use the product', 'Long term code ownership and depth in one area'],
    ['Product manager', 'Field evidence, customer empathy, writing', 'Roadmap trade offs across many customers'],
    ['Solutions architect or consulting lead', 'Hands on credibility', 'Commercial skills and broader advisory work'],
    ['Founder', 'Customer discovery, shipping fast, selling by solving', 'Fundraising, hiring and running a company'],
    ['Another FDE role', 'A track record of shipped outcomes', 'A new industry or a more senior scope']])}
{note('You may see a claim that FDEs stay in the role for a median of 34 months. It comes from one proprietary analysis that could not be checked, so this course does not rely on it.', 'warn')}
{see('agents', 'ag-careers', 'Agent engineering careers', 'The careers chapter of the AI Agents subject compares agent engineer, AI engineer and FDE roles and their ladders.')}
''', kw=['FDE ladder', 'staff FDE', 'head of FDE', 'deployment lead', 'promotion', 'IC track', 'manager track', 'exits', 'founder'])

K.lesson('pay', 'Pay, offers and how to compare them', f'''
{talk('Two lemonade stands offer you a summer job. One pays a bit more, but you must cycle across town every morning. The other pays a bit less, and it is next door. The bigger number is not always the better job. FDE offers are the same. Look at the base salary, the shares in the company that vest over years, any bonus, and the part people forget: how many nights a year you will sleep in a hotel. Then compare like with like.')}
{table(['Employer and role', 'Posted base pay range', 'Note'], [
    ['OpenAI, FDE, San Francisco', '185,000 to 300,000 US dollars plus equity', 'Travel up to 50 percent'],
    ['Anthropic, FDE Applied AI', '200,000 to 300,000 US dollars', 'Travel 25 to 50 percent'],
    ['Anthropic, Staff FDE', '280,000 to 320,000 US dollars', 'Travel about 25 percent'],
    ['Scale AI, FDE GenAI', '179,400 to 224,250 US dollars', 'Post removed September 2026'],
    ['Databricks, AI Engineer FDE', '152,900 to 210,200 US dollars', 'Travel about once every 4 to 8 weeks'],
    ['Harvey, Founding FDE, New York', '165,000 to 200,000 US dollars', 'Post removed February 2026'],
    ['Sierra, Software Engineer Agent, Sydney', '235,000 to 425,000 Australian dollars plus equity', 'Sierra\u2019s FDE equivalent per The Pragmatic Engineer']])}
{note('These are ranges posted in job ads at the time of writing. Posts close and ranges change, so check the live post before you rely on a number.', 'warn')}
{table(['Wider pay figure', 'What it says', 'Source'], [
    ['Median advertised FDE salary', 'Over 188,000 dollars, against about 145,000 for software engineers', 'Fortune, September 2026'],
    ['Pragmatic Engineer view', 'FDE pay is probably the same as or slightly lower than software engineer pay at the same company', 'The Pragmatic Engineer'],
    ['Top tier total pay', '586,000 to 1.45 million dollars, with 52 to 66 percent of it equity and bonus', 'Christian and Timbers via Entrepreneur, a recruiter\u2019s figure'],
    ['Self reported medians', 'Palantir about 213,000 dollars (82 reports), Google about 362,000 (15 reports)', 'levels.fyi data quoted by FourWeekMBA, self reported']])}
{run('offers')}
{steps('Compare two offers fairly', [
    '<b>Same unit</b>: turn each offer into pay per year: base, plus equity grant divided by the vesting years, plus the expected bonus.',
    '<b>Read the equity</b>: vesting schedule, the cliff (often one year), and whether the shares can be sold. Private company shares are a bet, not cash.',
    '<b>Count the travel</b>: travel share times working days gives days away. Ask for the expected cadence in writing.',
    '<b>Level first</b>: the level you join at sets your pay band and your scope for years. Negotiating the level is worth more than a few thousand on base.',
    '<b>Ask the hard questions</b>: quota or commission, accounts per FDE, on call, and how FDEs are reviewed and promoted.'])}
{script('Negotiating an FDE offer', [
    ['Recruiter', 'We are excited to offer you the Senior FDE role at 210,000 base with the standard equity grant.'],
    ['You', 'Thank you, I am excited too. Before I decide, can you tell me the expected travel cadence and how many accounts a senior FDE carries at once?'],
    ['Recruiter', 'Usually one week onsite in three, and two accounts.'],
    ['You', 'That is useful. The role scope you described, owning engagements end to end and reviewing others\u2019 designs, sounds like your staff level. Could we discuss levelling, or else a higher equity grant to reflect that scope?'],
    ['Recruiter', 'I will take that to the hiring manager and come back by Thursday.']])}
''', kw=['FDE salary', 'pay range', 'total compensation', 'equity', 'vesting', 'cliff', 'offer negotiation', 'levelling'])

K.lesson('load', 'Travel, context switching and burnout', f'''
{talk('Think of a juggler. Two balls are easy. Three are fine with practice. Now add a ball every time a customer calls late at night, and another every time you fly to a new city. Sooner or later something drops. FDE work mixes travel, several customers with their own urgent problems, and calls in other time zones. None of that is bad on its own. Burnout comes when it all stacks up and nobody says so. Good FDEs count their load and raise it early, the same way they would raise a risk on a project.')}
{table(['Travel stated in posts', 'Employer and role'], [
    ['25 to 50 percent', 'Palantir FDSE, Anthropic FDE'],
    ['25 to 75 percent', 'Palantir Deployment Strategist'],
    ['Up to 50 percent', 'OpenAI FDE'],
    ['20 to 40 percent', 'Cohere FDE'],
    ['About 25 percent', 'Anthropic Staff FDE'],
    ['About once every 4 to 8 weeks', 'Databricks AI FDE']])}
{note('KDnuggets found that 68 percent of the FDE postings it analysed require some travel, and it lists travel and context switching burnout as main downsides of the role.', 'tip')}
{table(['Load source', 'Why it builds up', 'The habit that protects you'], [
    ['Several accounts at once', 'Each has its own stack, people and urgent issue, and switching costs focus', 'One running log per account, focus days, a limit on active accounts'],
    ['Travel', 'Early flights, hotel nights, missed family time', 'A fixed cadence agreed in writing, a recovery day after long trips'],
    ['Customer hours', 'Their working day sets your meetings, across time zones', 'Overlap hours, written updates for the rest'],
    ['On call', 'A support rota on top of the project work', 'No on call in a travel week, a rota with enough people'],
    ['Isolation', 'Away from your own team, your work is hard to see', 'Weekly notes to your manager, field reports, time at the home office']])}
{run('weekload')}
{field('a hard month', [
    ['Three accounts are all on fire the same week', 'List them to your manager with the risk of each, and ask which one waits'],
    ['A customer books calls at 7 in the evening your time every day', 'Offer two fixed overlap slots and a written daily update instead'],
    ['You flew four weeks in a row', 'Take the recovery day now and block the next travel week before it is booked'],
    ['You feel your work is invisible to your own company', 'Send a short monthly outcome note and a field report on what the product should learn']])}
{see('fde', 'fd-onsite', 'Onsite, travel and ambiguity', 'The onsite chapter covers the first week at a customer, the travel kit and how to work with two or three accounts.')}
''', kw=['burnout', 'travel', 'context switching', 'on call', 'time zones', 'isolation', 'work life balance', 'recovery'])

K.lesson('team', 'How to choose a good FDE team', f'''
{talk('Two restaurants can both have chef on the door. In one, the chef cooks. In the other, the chef mostly hands out flyers in the street. The FDE title is like that sign. Some teams really write and ship code inside customers. Others are sales teams with a new name. In March 2026 The Pragmatic Engineer reported engineers in FDE jobs that were really sales work, and one of them quit after four weeks. You can find out which kind of team it is before you join, by reading the post closely and asking a few direct questions.')}
{viz('fdcareercheck')}
{run('postcheck')}
{table(['Question to ask the team', 'A good answer sounds like', 'A warning sign'], [
    ['How much production code did FDEs ship last quarter', 'Named systems running at customers, with their code in a real repository', 'Mostly demos, slides and proofs of concept'],
    ['Who owns the outcome at the customer', 'The FDE or the pod, measured on the customer\u2019s result', 'Nobody, or only the account executive'],
    ['Is there a quota or commission', 'No, FDEs are measured on outcomes and adoption', 'Yes, or a share of the deal'],
    ['How many accounts does an FDE carry', 'One to three, with a strategist or lead to share the load', 'As many as sales signs'],
    ['How does field feedback reach product', 'A regular review where field reports change the roadmap', 'There is no path, or it depends on who you know'],
    ['What is the travel cadence', 'A clear pattern, written down, with time at home', 'Whatever the customer asks'],
    ['Is there an FDE ladder', 'Levels to staff or head of FDE and a manager who has done the job', 'No ladder, or FDEs are reviewed by sales']])}
{deep('Why the pod shape matters', '<p>Salesforce describes pods of one deployment strategist and two FDEs working with one client for about three months. At Palantir the deployment strategist runs discovery and owns the business case, and the FDE designs, builds and deploys. A team with this pairing protects engineering time. A team where one FDE does discovery, sales support, building and support for many accounts at once is where burnout and relabelled roles show up.</p>')}
{deep('The economics behind a team', '<p>Flybridge estimates that a fully loaded FDE costs a company about 220,000 to 400,000 dollars a year, so FDEs placed on small accounts are a mistake. a16z warns of the services margin trap and suggests a focus on 3 to 5 customers and 90 day sprints to production. A team that knows why it places FDEs where it does is more likely to be a stable, well run team.</p>')}
''', kw=['choose a team', 'relabelled role', 'quota', 'red flags', 'questions to ask', 'deployment strategist', 'pod', 'FDE economics'])

K.lesson('portfolio', 'A portfolio when your work is under NDA', f'''
{talk('Most of what an FDE builds lives inside a customer\u2019s private systems, behind a confidentiality agreement called an NDA. You cannot show the code or name the customer. To prove what you did when you look for your next role or a promotion, you keep a careful record of outcomes, you write case studies with the identifying details removed and with permission, and you build things in public that show the same skills on public data.')}
{table(['Portfolio piece', 'What it shows', 'Rule to follow'], [
    ['Outcome log', 'Each engagement: problem, what you built, the number that moved', 'Write it the week it happens, while the numbers are fresh'],
    ['Anonymised case study', 'How you think, from discovery to handover', 'Remove names and any detail that identifies the customer, and get written permission'],
    ['Public demo on public data', 'Building end to end, the same way you would at a customer', 'Use open data and your own accounts, never customer data or code'],
    ['Open source connector or tool', 'Code quality others can read', 'Check your employment contract and get approval first'],
    ['Talks and posts', 'Communication and judgement', 'Clear it with your company\u2019s communications rules'],
    ['Internal field reports and upstream changes', 'Product impact inside your company', 'These count most for a promotion, keep links to them']])}
{note('Advice for people entering the field, quoted by Fortune from Dice: learn APIs, data pipelines, cloud and getting AI into production, and document the impact you deliver in revenue, time saved or errors cut.', 'tip')}
{tmpl('Anonymised case study', """Title: Cutting claim triage time at a mid sized insurer (anonymised, approved by the customer on 2026-03-02)

The problem
  Claims sat in a shared inbox for about 9 days before a handler read them. Handlers spent about
  2 hours a day sorting email.

What I did
  - Shadowed 4 handlers for 2 days and mapped the intake flow.
  - Built an intake classifier with a human review step, on the customer's own cloud account.
  - Wrote an eval set of 300 labelled emails with the claims lead and agreed a 90 percent pass bar.

Result
  - Time to first read fell from about 9 days to 1 day after 8 weeks in production.
  - The customer's team runs it now. My field report led to a product connector for shared inboxes.

What I would do differently
  - Ask for the security review on day one, not week three.
""")}
{field('visibility from far away', [
    ['Your manager never sees your customer', 'A monthly outcome note of five lines: shipped, moved, blocked, learned, next'],
    ['A promotion panel does not know the account', 'Link each claim in your case to an artefact: a design, a field report, a merged change'],
    ['A recruiter asks for code samples', 'Share a public project, never customer code'],
    ['You want to write about your work', 'Ask the customer and your company first, and anonymise even then']])}
{see('rag', 'rg-careers', 'Careers in retrieval and RAG', 'The careers chapter of the RAG subject shows public portfolio projects that prove retrieval skills.')}
''', kw=['portfolio', 'NDA', 'anonymised case study', 'outcome log', 'public demo', 'promotion case', 'visibility'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Market</b>: AI labs, AI startups, data platforms, enterprise software, defence and companies outside tech hire FDEs. Growth figures are huge but start from a small base.',
    '<b>Paths in</b>: product engineers add discovery and writing, sales engineers add production depth, consultants add shipping, data scientists add integration and security.',
    '<b>Ladder</b>: FDE, senior, staff, lead and head of FDE, each a bigger scope. Ways out include product engineering, product management and founding a company.',
    '<b>Pay</b>: posted base ranges run from about 150,000 to 320,000 US dollars. Compare offers per year, read the equity, count travel days and negotiate the level.',
    '<b>Load</b>: travel, several accounts, customer hours and on call stack up. Count them and raise them early.',
    '<b>Team</b>: ask about production code, outcome ownership, quota, accounts per FDE, the product feedback path, travel cadence and the ladder.',
    '<b>Portfolio</b>: an outcome log, anonymised case studies with permission, public demos, and links to field reports.'],
    'Hand over and grow 6.6: FDE interviews, round by round.')}
{ladder(
    '<p>An FDE job can lead to bigger jobs, and it is worth choosing the team carefully.</p>',
    '<p>Read job posts for real signals, compare offers on pay per year and travel, and keep an outcome log.</p>',
    '<p>Plan the step to senior or staff with evidence: engagements delivered, designs reviewed, patterns reused.</p>',
    '<p>Judge the economics of an FDE practice, decide which accounts deserve FDEs and grow a team that stays.</p>')}
{grow('Read three FDE posts and mark the real and sales signals.', 'Build your skills gap report and plan the next three chapters.', 'Write a promotion case with linked evidence for the next level.')}
{lab('Plan your next FDE step', 'Rate yourself on the eight skills in the radar animation and run the gap report program with your own numbers. Find two live FDE posts and run each through the post checker. Write down the travel figure, the experience asked for and any quota. Then write the seven team questions from this chapter into a note you will take to your next interview, and start an outcome log with one entry from your own work.')}
{ts('check_post.ts', POST_TS, {2: 'Phrases that point to real FDE work, all lower case.', 3: 'Phrases that point to a sales role.', 9: 'Print what was found, so the verdict can be checked by a person.', 10: 'A quota alone, or two sales signals, means the title hides a sales job.', 11: 'Three real signals and no quota point to a real FDE role.', 19: 'The second sample post carries a quota, so it prints relabelled sales role.'})}
{files('Two tasks: turn a travel share into days away, and label a job post as a real FDE role or a relabelled one.')}
''', kw=['summary', 'recap', 'career plan', 'learning path'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which of these is an FDE career move up the ladder?', ['From FDE to staff FDE', 'From FDE to intern', 'From staff FDE to new graduate', 'None, there is no ladder'], 0, 'Bigger scope.', 'Staff FDEs own the technical strategy for an account or an industry.')
K.quiz('e', 'A job post says the role carries a quota. What does that usually mean?', ['It is a real FDE role', 'It is a sales role with an FDE title', 'It is a research role', 'It is unpaid'], 1, 'Quota means sales.', 'Real FDEs are measured on customer outcomes, not on deals.')
K.quiz('e', 'Which piece belongs in a portfolio when your work is under NDA?', ['The customer\u2019s source code', 'An anonymised case study approved by the customer', 'Screenshots of customer data', 'The customer\u2019s passwords'], 1, 'Remove what identifies them.', 'Anonymise, get permission, and never share customer code or data.')
K.quiz('m', 'A posting count grew by 1,000 percent. How many times as many postings is that?', ['10 times', '11 times', '100 times', '1,000 times'], 1, 'The original plus ten more.', '100 plus 1,000 percent of 100 is 1,100, eleven times the start.')
K.quiz('m', 'A product software engineer moving into an FDE role most often needs to add', ['Writing production code', 'Discovery, business writing and saying no to customers', 'Using version control', 'Testing'], 1, 'They already code.', 'Customer facing skills are the usual gap for product engineers.')
K.quiz('m', 'Which is the fairest way to compare two offers?', ['Base pay only', 'Yearly pay including equity per vesting year and bonus, plus days away from home', 'The bigger equity grant number', 'The company logo'], 1, 'Same unit.', 'Turn both offers into a year of pay and count the travel cost.')
K.quiz('m', 'What does the Anthropic Staff FDE post add on top of the FDE role?', ['Selling licences', 'Owning technical strategy for an account or vertical and reviewing other FDEs\u2019 designs', 'Only internal tools', 'No customer contact'], 1, 'Leverage through others.', 'Staff scope is bigger: strategy, design review and executive trust.')
K.quiz('h', 'Fortune reports a median advertised FDE salary over 188,000 dollars. What does The Pragmatic Engineer add?', ['FDEs are paid double', 'FDE pay is probably the same as or slightly lower than software engineer pay at the same company', 'FDEs are unpaid', 'FDE pay is secret'], 1, 'Same company comparison.', 'Advertised medians mix companies. Inside one company the bands are close.')
K.quiz('h', 'You carry three accounts, flew nine days this month and had seven late calls. The best move is', ['Say nothing and push through', 'List the load and the risk of each account to your manager and agree what waits', 'Stop answering the customer', 'Quit at once'], 1, 'Raise it like a project risk.', 'Burnout is prevented by counting load and raising it early.')
K.quiz('h', 'Why does a pod with one deployment strategist and two FDEs protect engineering time?', ['Strategists write the code', 'The strategist owns discovery and the business case, so the FDEs can design, build and deploy', 'It does not', 'FDEs do the sales'], 1, 'Split of work.', 'Salesforce and Palantir both pair strategists with FDEs.')
K.quiz('h', 'Why does this course not rely on the claim that FDEs stay a median of 34 months?', ['It is too short', 'It comes from one proprietary analysis that could not be checked', 'It is illegal', 'It is from 1990'], 1, 'Check sources.', 'Never build advice on a figure you cannot verify.')
K.quiz('x', 'Interview: why do you want to be an FDE and not a product software engineer?', ['The title is popular', 'I want to own a customer\u2019s outcome by writing production code in their world, and bring what I learn back to the product, as I did when ...', 'I do not like writing code', 'The pay is always higher'], 1, 'Outcome, code and a real example.', 'A strong answer names the outcome you owned, the code you shipped and the product lesson, with one real story.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A post says 40 percent travel. You have 230 working days a year. How many working days are you away?', '92', 'Share times days.', ['40 percent is 0.40.', '230 &times; 0.40.', eq('92 days away')], check=92)
K.calc('e', 'An offer has a base of 200,000 dollars, an equity grant of 400,000 vesting over 4 years and a 10 percent bonus. What is the pay for one year?', '320000', 'Add the three parts.', ['Equity per year: 400,000 / 4 = 100,000.', 'Bonus: 200,000 &times; 0.10 = 20,000.', eq('200,000 + 100,000 + 20,000 = 320,000 dollars')], check=320000)
K.calc('m', 'The median advertised FDE salary is 188,000 dollars and the software engineer median is 145,000. How many percent higher is the FDE figure, to one decimal place?', '29.7', 'Difference over the base.', ['Difference: 188,000 &minus; 145,000 = 43,000.', '43,000 / 145,000 = 0.2966.', eq('about 29.7 percent higher')], check=29.7)
K.calc('m', 'The OpenAI FDE post lists base pay from 185,000 to 300,000 dollars. What is the middle of the range?', '242500', 'Average the two ends.', ['Add the ends: 185,000 + 300,000 = 485,000.', 'Divide by 2.', eq('242,500 dollars')], check=242500)
K.calc('m', 'Offer A pays 20,000 dollars a year more than offer B, but with 50 percent travel instead of 25 percent, over 200 working days. How much extra do you earn per extra day away?', '400', 'Extra pay over extra days.', ['Days away: A 0.50 &times; 200 = 100, B 0.25 &times; 200 = 50.', 'Extra days: 100 &minus; 50 = 50.', eq('20,000 / 50 = 400 dollars per extra day')], check=400)
K.calc('h', 'You have 40 working hours, lose 20 percent of them to switching between accounts, and carry 4 accounts. How many focused hours does each account get?', '8', 'Remove the switching cost, then share.', ['Lost to switching: 40 &times; 0.20 = 8 hours.', 'Focused hours: 40 &minus; 8 = 32.', eq('32 / 4 = 8 hours per account')], check=8)
K.calc('h', 'A grant of 120,000 dollars vests monthly over 48 months after a 1 year cliff. You leave after 18 months. How much has vested?', '45000', 'Months vested over all months.', ['After the cliff, vesting counts from month one: 18 months have passed.', '18 / 48 = 0.375.', eq('0.375 &times; 120,000 = 45,000 dollars')], check=45000)
K.calc('h', 'A job board had 100 FDE postings. Postings grew by 1,000 percent. How many postings are there now?', '1100', 'Growth adds to the start.', ['1,000 percent of 100 is 1,000.', 'Add the original 100.', eq('1,100 postings, eleven times the start')], check=1100)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('travel', 'e', 'Days away from home',
         '<p>Write <code>travel_days(percent, work_days)</code>. It returns how many working days you travel: percent of work_days, rounded to the nearest whole day with <code>round()</code>.</p>',
         '''
def travel_days(percent, work_days):
    # your code here
    pass
''', [('travel_days(25, 200)', 50), ('travel_days(40, 230)', 92), ('travel_days(0, 200)', 0), ('travel_days(50, 226)', 113)],
         '''
def travel_days(percent, work_days):
    return round(percent / 100 * work_days)
''', 'Divide the percent by 100 first.', '<p>A travel share in a post becomes real once you count the days and nights it means.</p>')
K.assign('label', 'm', 'Real FDE or relabelled',
         '<p>Write <code>label_post(post)</code>. Lower case the text. Count real signals from <code>["production code", "deploy", "own the outcome", "product team"]</code> and sales signals from <code>["quota", "commission", "pipeline", "win the deal"]</code>. Return <code>"relabelled"</code> if "quota" appears or there are 2 or more sales signals. Otherwise return <code>"real FDE"</code> if there are 2 or more real signals. Otherwise return <code>"unclear"</code>.</p>',
         '''
def label_post(post):
    # your code here
    pass
''', [('label_post("Write production code and deploy it. Own the outcome.")', 'real FDE'), ('label_post("Carry a QUOTA and deploy demos.")', 'relabelled'), ('label_post("Grow the pipeline and win the deal, deploy production code.")', 'relabelled'), ('label_post("Work with customers on AI and deploy tools.")', 'unclear')],
         '''
def label_post(post):
    text = post.lower()
    real = sum(w in text for w in ["production code", "deploy", "own the outcome", "product team"])
    sales = sum(w in text for w in ["quota", "commission", "pipeline", "win the deal"])
    if "quota" in text or sales >= 2:
        return "relabelled"
    if real >= 2:
        return "real FDE"
    return "unclear"
''', 'Check the sales signals first, because a quota decides on its own.', '<p>The order of the checks is the judgement: a quota outweighs any number of nice words.</p>')

K.must('Market', 'AI labs, AI startups, data platforms, enterprise software, defence and companies outside tech hire FDEs. Growth figures are large and start from a small base.')
K.must('Paths in', 'Every background brings a strength and a gap. Product engineers add customer skills, sales engineers add production depth.')
K.must('Ladder', 'FDE, senior, staff, lead and head of FDE. Each level is a bigger scope. Ways out include product engineering, product management and founding.')
K.must('Offers', 'Compare yearly pay with equity per vesting year and bonus, count travel days, and negotiate the level before the base.')
K.must('Load', 'Travel, several accounts, customer hours and on call stack up. Count the load and raise it early.')
K.must('Team check', 'Ask about production code shipped, outcome ownership, quota, accounts per FDE, the product feedback path and the ladder.')

T = K.topic(
    slug='fd-career', topic='fd-career', step=(2, 'Your FDE career', 'fd-g2', 'Career paths, interviews and a full capstone engagement.', 'Expert'),
    title='The FDE career path', short='FDE career', badge='6.5', minutes=50,
    lead='Who hires forward deployed engineers, the paths into the role from each background, the ladder from FDE to staff and head of FDE, posted pay and how to compare offers, travel and burnout, how to pick a real FDE team, and a portfolio that survives an NDA.',
    desc='FDE career, forward deployed engineer salary, FDE pay range, staff FDE, head of FDE, FDE ladder, relabelled sales role, quota, travel, burnout, offer negotiation, equity vesting, portfolio under NDA',
    summary='Who hires FDEs, paths in and out, the ladder to head of FDE, pay and offers, burnout and travel, and choosing a real FDE team.',
    keywords=['FDE career', 'FDE salary', 'staff FDE', 'burnout', 'relabelled role'],
    recap='<p>Pick a team that ships real code, count the load, and keep a record of the outcomes you move.</p>',
    added='2026-12-19')
