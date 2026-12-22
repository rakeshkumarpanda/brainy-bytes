# Discovery and scoping 2.3: choosing the use case and the business case. Checked against Fortune on the MIT NANDA
# GenAI Divide report (18 August 2025), BigDATAwire (HPCwire) on the critics of its 95 percent figure (4 September
# 2025), Flybridge "Why 95% of startups get the forward deployed engineer role completely wrong" (fully loaded FDE
# cost), a16z "Services-led growth" (gross margins at IPO) and the Salesforce FDE blog post (strategist and FDE pods).
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, lab, story, field, tmpl

chapter('fd-usecase')
K = Kit()

K.code('rank', r'''
# Rank candidate use cases: drop those whose data is not ready, then sort by value times feasibility
cases = [
    # (name, value 0-10, feasibility now 0-10, data readiness 0-10)
    ("Read claim forms", 8, 7, 7),
    ("Sales email writer", 4, 9, 8),
    ("Fraud spotting", 9, 4, 3),
    ("Policy question bot", 6, 6, 5),
    ("Broker portal summary", 5, 5, 2),
]
GATE = 5  # lowest data readiness we accept for a first use case

ready = [c for c in cases if c[3] >= GATE]
parked = [c for c in cases if c[3] < GATE]
ready.sort(key=lambda c: c[1] * c[2], reverse=True)
for name, value, feasible, data in ready:
    print(f"{name:22s} score {value * feasible:3d}   data {data}")
for name, value, feasible, data in parked:
    print(f"{name:22s} parked: data {data} is under the gate of {GATE}")
print("First use case:", ready[0][0])
''')

K.code('roi', r'''
# A business case with payback, then a sensitivity table: move each input 30 percent and see the payback move
BASE = {"tasks": 4000, "minutes": 10, "rate": 40, "error_pct": 2, "error_cost": 50, "build": 120000, "run": 3000}

def payback(tasks, minutes, rate, error_pct, error_cost, build, run):
    saving = tasks * minutes / 60 * rate + tasks * error_pct / 100 * error_cost
    net = saving - run
    return build / net if net > 0 else float("inf")

base = payback(**BASE)
print(f"Base case pays back in {base:.1f} months")
print(f"{'input':11s} {'-30%':>7s} {'+30%':>7s}")
for key in BASE:
    low = payback(**{**BASE, key: BASE[key] * 0.7})
    high = payback(**{**BASE, key: BASE[key] * 1.3})
    print(f"{key:11s} {low:7.1f} {high:7.1f}")
''')

K.code('tco', r'''
# Total cost of ownership for two years: build, tokens, hosting, support, FDE time and the customer's own staff time
# All prices are made up round numbers. Use the provider's real price list in a real business case.
TASKS_A_MONTH = 4000
TOKENS_PER_TASK = 6000          # prompt plus answer, measured on the prototype
PRICE_PER_MILLION = 5.0         # made up blended price per million tokens

costs = {
    "build (FDE weeks)": 8 * 6000,                 # 8 FDE weeks at a made up 6,000 a week
    "customer staff time": 300 * 50,               # 300 hours of experts and IT at 50 an hour
    "tokens": TASKS_A_MONTH * TOKENS_PER_TASK / 1e6 * PRICE_PER_MILLION * 24,
    "hosting": 800 * 24,
    "support and fixes": 1500 * 24,
}
total = sum(costs.values())
for name, value in costs.items():
    print(f"{name:22s} {value:9,.0f}  {value / total:5.1%}")
print(f"{'two year total':22s} {total:9,.0f}")
print(f"Token cost per task: {TOKENS_PER_TASK / 1e6 * PRICE_PER_MILLION:.3f}")
''')

K.code('riskvalue', r'''
# Risk adjusted value: the same accuracy is fine in one flow and costly in another, because errors cost different amounts
flows = [
    # (flow, tasks a month, value of a correct answer, error rate, cost of one error)
    ("FAQ answers", 10000, 1.5, 0.05, 2),
    ("Refund decisions", 2000, 6.0, 0.05, 150),
    ("Refunds with a human check on the top 20 percent", 2000, 4.0, 0.01, 150),
]
for name, tasks, gain, err, cost in flows:
    value = tasks * (1 - err) * gain
    loss = tasks * err * cost
    print(f"{name:48s} value {value:8,.0f}  error cost {loss:7,.0f}  net {value - loss:8,.0f}")
''')

ROI_TS = '''// Payback months for a use case, with the same lines a sponsor reads in the business case
type Case = { tasks: number; minutes: number; rate: number; errorPct: number; errorCost: number; build: number; run: number };

function payback(c: Case): number {
  const timeSaving = (c.tasks * c.minutes) / 60 * c.rate;
  const errorSaving = (c.tasks * c.errorPct) / 100 * c.errorCost;
  const net = timeSaving + errorSaving - c.run;
  console.log(`time ${timeSaving.toFixed(0)}, errors ${errorSaving.toFixed(0)}, run ${c.run}, net ${net.toFixed(0)}`);
  return net > 0 ? c.build / net : Infinity;
}

const claims: Case = { tasks: 4000, minutes: 10, rate: 40, errorPct: 2, errorCost: 50, build: 120000, run: 3000 };
console.log("Claims reader pays back in", payback(claims).toFixed(1), "months");
const tiny: Case = { ...claims, tasks: 300, minutes: 5, errorPct: 0 };
console.log("Tiny report pays back in", payback(tiny), "months");'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('pick', 'Why the first use case decides the engagement', f'''
{talk('A family with a small budget does not renovate the whole house at once. They fix the leaking roof first, because it is urgent, it is cheap compared with the damage it causes, and they can do it now. Picking the first AI use case is the same. Discovery gives you a list of pains. You cannot fix them all, so you choose one that is worth a lot, can be built with the data you can reach, and can be shown working in weeks. A good first win earns trust and budget for the next one. A bad first pick can end the whole relationship.')}
{wwh('The use case is the one job your work will do first, and the business case is the short argument, in money and time, that it is worth doing.',
     'Most company AI pilots never reach real value. Picking a use case with no data, no owner or no measurable result is the most common way to join them.',
     'List candidates from discovery, score value, feasibility and data readiness, gate on data, rank the rest, write the baseline and the business case, and agree kill criteria with the sponsor before you build.')}
{story('Most pilots stall, and back office pays best', 'August 2025', '<p>MIT\u2019s NANDA project reported that only about 5 percent of company generative AI pilots reached fast revenue gains. It blamed a learning gap and poor integration, not model quality. It found the best return in back office work such as finance and operations, even though most budgets went to sales and marketing. Tools bought from or built with a partner succeeded about two thirds of the time, internal builds about a third as often.</p>', 'https://fortune.com/2025/08/18/mit-report-95-percent-generative-ai-pilots-at-companies-failing-cfo/')}
{story('Critics of the 95 percent figure', 'September 2025', '<p>BigDATAwire reported that critics found the headline number too simple, for example in how narrowly the study defined success. Treat the 95 percent as a warning sign, not a precise rate. The lesson for an FDE still holds: a pilot without a baseline and a measured result cannot show value, whatever the true rate is.</p>', 'https://www.hpcwire.com/bigdatawire/2025/09/04/mit-report-flags-95-genai-failure-rate-but-critics-say-it-oversimplifies/')}
{versus('Back office and front office use cases', ['', 'Back office', 'Front office'], [
    ['Examples', 'Invoice matching, claims intake, contract review, IT tickets', 'Sales emails, marketing copy, website chat'],
    ['Users', 'Staff inside the company', 'Customers or prospects'],
    ['Value shows as', 'Hours saved, errors avoided, faster cycle time', 'Revenue, conversion, satisfaction'],
    ['Easy to measure', 'Yes, the process already has counts', 'Harder, many things move revenue'],
    ['Cost of a wrong answer', 'Caught by a staff member', 'Seen by a customer']],
    'Back office work is often the safer first use case: the baseline is countable and a person can catch mistakes.')}
{note('At Palantir and Salesforce a deployment strategist works next to the FDEs. The strategist picks the use case, runs discovery and owns the business case. The FDE designs, builds and deploys. Salesforce describes pods of one strategist and two FDEs on one client for about three months. Where there is no strategist, the FDE does both halves.', 'tip')}
''', kw=['use case', 'business case', 'MIT NANDA', 'back office', 'front office', 'deployment strategist'])

K.lesson('matrix', 'Value, feasibility and the data gate', f'''
{talk('Put every idea on a simple chart. Across the bottom is how easy it is to build now. Up the side is how much good it does. Ideas in the top right corner are quick wins: valuable and doable. Top left ideas are big bets: valuable but hard. Bottom right are fill ins, and bottom left you skip. One more rule comes before the chart. If the data for an idea is not ready, it is not a first use case yet, however valuable it looks. That rule is called the data gate.')}
{viz('fdusematrix')}
{run('rank')}
{table(['Score', 'What to ask', 'High score looks like'], [
    ['Value', 'How many hours, errors or money a year, from the discovery numbers?', 'Thousands of hours or a cost the board tracks'],
    ['Feasibility now', 'Can we build a working version in weeks with known methods?', 'A similar task already works elsewhere'],
    ['Data readiness', 'Access, freshness, quality, sensitivity and units, from the system map', 'A source that scores a go on all five'],
    ['Owner', 'Is there one person who wants this and can say yes?', 'A named sponsor and a team lead who will use it'],
    ['Risk', 'What does a wrong answer cost, and who sees it?', 'A staff member checks before anything leaves']])}
{field('choosing the first use case', [
    ['The sponsor\u2019s favourite idea has no data access', 'Park it with a date, start the access request, and pick a ready candidate first'],
    ['Every team wants its own use case first', 'Score them all on the same sheet in front of the sponsor and let the scores decide'],
    ['The best candidate needs a model that does not exist yet', 'Treat it as a big bet for later. Start with a quick win that builds trust'],
    ['A low value idea is very easy', 'Offer a template or a self serve feature instead of FDE time']])}
{see('genai', 'ga-cases', 'Case studies: generative AI in the real world', 'Real company use cases, useful as a check on which ideas tend to work.')}
''', kw=['value vs feasibility', 'prioritisation matrix', 'quick win', 'big bet', 'data gate', 'data readiness'])

K.lesson('baseline', 'The baseline and the metric hierarchy', f'''
{talk('Before you start a diet you step on the scale, otherwise you never know if the diet worked. The baseline is that first reading. It is how the work goes today, measured in numbers: how long a claim takes, how many errors slip through, how many hours a week go on retyping. You measure it before you change anything, with the work sampling method from discovery or with the customer\u2019s own reports. Then you choose the numbers you will watch. One number is the main goal, called the north star. A few others must not get worse, called guardrails.')}
{table(['Level', 'What it is', 'Claims example'], [
    ['North star', 'The one result the sponsor bought', 'Days from claim received to claim paid'],
    ['Driver metrics', 'Numbers your tool moves directly', 'Minutes of handling per claim, claims read without retyping'],
    ['Guardrails', 'Numbers that must not get worse', 'Wrong payments, complaints, staff overtime'],
    ['Health', 'Signs the tool is used and working', 'Weekly active users, error rate of the tool, cost per claim']])}
{tmpl('metric sheet for the business case', """Use case: read claim forms (made up example)
North star: days from claim received to claim paid. Baseline 9.0 days (customer report, last 3 months).
Target: 6.0 days within 3 months of go live.

Driver metrics           Baseline              How measured
Handling minutes/claim   15 (work sampling)    sampling again in month 2
Fields retyped/claim     14                    tool log

Guardrails               Baseline              Limit
Wrong payments           2.0 percent           must stay at or below 2.0 percent
Complaints a month       40                    must not rise by more than 10 percent

Owner of the numbers: claims team lead. Reported: monthly value report.""")}
{note('Agree with the customer who owns each number and where it comes from before the build. A number that only your tool reports will not be trusted at renewal.', 'warn')}
{see('fde', 'fd-discover', 'Customer discovery and shadowing', 'Where the work sampling method for the baseline is taught.')}
''', kw=['baseline', 'north star metric', 'guardrail metrics', 'driver metrics', 'metric hierarchy'])

K.lesson('roi', 'The business case and payback', f'''
{talk('A business case answers one question a sponsor always has: if I spend this money, when do I get it back? You add up what the tool saves each month, take off what it costs to run each month, and divide the one off build cost by what is left. That gives the payback in months. Then you check how fragile the answer is. If one guess is 30 percent wrong, does the payback move from 8 months to 30? The input that moves it most is the one to measure first.')}
{viz('fduseroi')}
{run('roi')}
{ts('payback.ts', ROI_TS, {2: 'One type holds every input of the business case.', 5: 'Hours saved times the cost of an hour.', 6: 'Errors avoided times the cost to fix one.', 7: 'The run cost comes off every month.', 9: 'No net saving means it never pays back.', 15: 'A tiny team cannot carry the run cost, so this prints Infinity.'})}
{steps('Writing the business case page', [
    '<b>Problem</b>: the pain in the customer\u2019s own numbers, from discovery.',
    '<b>Baseline and target</b>: the north star today and the agreed target.',
    '<b>Savings</b>: time, errors and other lines, each with its source.',
    '<b>Costs</b>: build, run, support and the customer\u2019s staff time.',
    '<b>Payback and sensitivity</b>: the months to pay back, and the one input that moves it most.',
    '<b>Kill criteria</b>: the dated conditions under which you stop or re-scope.'])}
''', kw=['ROI', 'payback', 'sensitivity analysis', 'business case', 'net saving'])

K.lesson('cost', 'Inference cost and total cost of ownership', f'''
{talk('A car costs more than its price tag. There is fuel, insurance, repairs and your time at the garage. AI tools are the same. The build is only the first cost. Each time the tool runs it calls a model, and the model charges for every token it reads and writes. Someone hosts it, someone fixes it, and the customer\u2019s own staff spend hours testing and training. Total cost of ownership adds all of these up over one or two years, so nobody is surprised by the bill.')}
{table(['Cost line', 'How to estimate it', 'Who pays'], [
    ['Build', 'FDE weeks &times; weekly cost, plus any other engineers', 'Vendor, or the customer under the contract'],
    ['Tokens', 'tokens per task &times; price per token &times; tasks a month', 'Usually the customer'],
    ['Hosting', 'Servers, vector store, logs, per month', 'Customer or vendor'],
    ['Support', 'Hours a month to fix, update prompts and answer questions', 'Vendor support or customer IT'],
    ['Customer staff time', 'Expert hours for labels, testing and training', 'The customer, often forgotten']])}
{run('tco')}
{note('Measure tokens per task on the prototype with real inputs, not on a short demo prompt. Long documents, retries and agent loops can multiply the count. The chapter on model choice and cost shows how to cut it with caching, smaller models and routing.', 'warn')}
{see('fde', 'fd-models', 'Model choice, cost and model change', 'The full maths of tokens, price and latency, and how to pick a model for a budget.')}
{see('agents', 'ag-cost', 'Cost and latency', 'How agent loops multiply calls, and how to cap them.')}
''', kw=['inference cost', 'tokens per task', 'total cost of ownership', 'TCO', 'run cost', 'hidden costs'])

K.lesson('risk', 'Error cost, build or buy, and kill criteria', f'''
{talk('Being wrong does not always cost the same. If an FAQ bot gives a slightly odd answer, someone asks again. If a refund bot approves a refund it should not, the company loses real money, and maybe breaks a rule. So two tools with the same accuracy can be worth very different amounts. You weigh each wrong answer by what it costs. Then you ask whether to build at all, or to buy a product, or to work with a partner. Finally you write down, before you start, when you would stop.')}
{run('riskvalue')}
{note('Risk adjusted value is value of correct answers minus error rate &times; volume &times; cost of one error. A human check on the riskiest cases often turns a loss into a gain, as the third line shows.', 'tip')}
{versus('Build, buy or partner', ['', 'Build in house', 'Buy a product', 'Partner (vendor with FDEs)'], [
    ['Speed to first value', 'Slow', 'Fast if it fits', 'Medium to fast'],
    ['Fit to the workflow', 'Exact, if built well', 'Often partial', 'Close, built on a product'],
    ['Who keeps it running', 'The customer\u2019s team', 'The vendor', 'Shared, then handed over'],
    ['Reported success (MIT NANDA)', 'About a third as often as partnered', 'Counted with partnered', 'About two thirds']],
    'Pick buy when a product fits most of the job, partner when the fit needs real engineering, and build when the job is the customer\u2019s edge.')}
{tmpl('kill criteria', """Kill criteria for: read claim forms (made up example), agreed with the sponsor on day 5

We stop or re-scope if any of these is true:
1. Read access to the claims replica is not granted by the end of week 3.
2. Field accuracy on the agreed 200 form test set is below 90 percent at the end of week 5.
3. Cost per claim in the pilot is above 0.50.
4. Fewer than 5 of the 12 handlers use the tool weekly by week 8.

If we stop, we hand over the test set, the profiler report and the lessons, and we write what would have to change.""")}
{see('agents', 'ag-when', 'Workflow or agent: choosing the simplest design', 'Many use cases need a fixed workflow, not an agent. Simpler designs are cheaper and safer.')}
''', kw=['error cost', 'risk adjusted value', 'build vs buy', 'partner', 'kill criteria', 'human in the loop'])

K.lesson('econ', 'Engagement economics and the value report', f'''
{talk('An FDE is expensive. A shop would not send its best engineer to fix a till that earns a few pounds a week, and a software company should not send FDEs to small accounts either. Before you start, compare the cost of the FDE time with what the account is worth. After go live, keep proving value with a short report every month or quarter, in the customer\u2019s own numbers. At renewal time that report is the difference between a happy yes and an awkward silence.')}
{story('What an FDE really costs', '2025', '<p>Flybridge, a venture firm, puts the fully loaded cost of an FDE at about 220,000 to 400,000 US dollars a year, and argues that placing FDEs on low value accounts is a mistake. a16z warns that services heavy companies carry lower margins, citing gross margins at IPO of 63.2 percent for ServiceNow and 54.1 percent for Workday.</p>', 'https://www.flybridge.com/ideas/the-bow/why-95-of-startups-get-the-forward-deployed-engineer-role-completely-wrong')}
{table(['Account signal', 'What it suggests'], [
    ['Contract value well above the FDE time it needs', 'A good fit for a full FDE engagement'],
    ['Contract value below the FDE time it needs', 'Offer a template, self serve setup or a partner instead'],
    ['Same use case seen at many customers', 'Build it into the product so the next one needs less FDE time'],
    ['One off request no one else will want', 'Price it as custom work or say no']])}
{tmpl('monthly value report', """Value report: claims reader, month 3 (made up example)

North star: days to pay a claim        baseline 9.0   this month 6.4   target 6.0
Handling minutes per claim             baseline 15    this month 6
Wrong payments (guardrail)             baseline 2.0%  this month 1.8%
Weekly active handlers                 12 of 12

Value this month: about 400 handling hours saved (customer rate 40 an hour = 16,000)
Run cost this month: 3,100 (tokens 1,300, hosting 800, support 1,000)

Top friction fixed: forms with two pages now read as one.
Next month: add the renewal sync, measure again in week 2.""")}
{field('proving value', [
    ['Nobody measured the baseline', 'Sample the work now on a team not yet using the tool, and say so in the report'],
    ['The sponsor changed jobs', 'Send the value report to the new sponsor with a short history of the decision'],
    ['Savings are real but nobody saw them', 'Send the report every month, in the customer\u2019s numbers, to the sponsor and the team'],
    ['Run cost grew faster than use', 'Report cost per task and agree a budget cap before renewal']])}
''', kw=['engagement economics', 'FDE cost', 'contract value', 'services margin', 'value report', 'renewal'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>First use case</b>: valuable, feasible now, with data you can reach and an owner who wants it.',
    '<b>Data gate</b>: data that is not ready parks an idea, however valuable.',
    '<b>Baseline and metrics</b>: one north star, a few guardrails, measured before the build.',
    '<b>Business case</b>: monthly saving minus run cost, then build cost divided by that gives payback months.',
    '<b>Total cost</b>: build, tokens, hosting, support and the customer\u2019s staff time.',
    '<b>Risk</b>: weigh each wrong answer by its cost, choose build, buy or partner, and write kill criteria.',
    '<b>Economics</b>: match FDE time to account value, and send a value report every month.'],
    'Discovery and scoping 2.4: breaking a vague problem into parts.')}
{ladder(
    '<p>Pick the idea that is worth a lot and easy to do now.</p>',
    '<p>Score candidates on value, feasibility and data, and write a payback business case.</p>',
    '<p>Add total cost, token cost, risk adjusted value, guardrails and kill criteria.</p>',
    '<p>Run use case portfolios across an account, match FDE time to account value and prove value at every renewal.</p>')}
{grow('Place five ideas from your own work on the value and feasibility chart.', 'Write a one page business case with payback and a sensitivity table.', 'Run the use case choice with a sponsor and defend it with a total cost and a value report.')}
{lab('Choose and justify a use case', 'Take the pains you counted in discovery. Score each on value, feasibility and data readiness, run the ranking program, then build the business case for the winner with the payback program. Add one line for token cost and one for customer staff time, and write three kill criteria with dates.')}
{files('Two tasks: compute payback months, and pick the first use case with a data gate.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which use case is usually the best first pick?', ['The most exciting one', 'Valuable, doable now, with data you can reach', 'The one with the biggest model', 'The cheapest one'], 1, 'Value, feasibility, data.', 'A first win must be shown working in weeks.')
K.quiz('e', 'What does payback mean?', ['The month the vendor is paid', 'How many months of net saving it takes to cover the build cost', 'A refund', 'A discount'], 1, 'Build cost over net saving.', 'Sponsors often want payback inside a year.')
K.quiz('e', 'What is a baseline?', ['The first version of the code', 'How the work performs today, measured before any change', 'The lowest price', 'A network line'], 1, 'Before the diet.', 'Without a baseline you cannot show value later.')
K.quiz('m', 'A use case has value 9 but data readiness 2 with a gate of 5. What happens?', ['Start with it anyway', 'Park it with a date and start the access work, pick a ready candidate first', 'Delete it', 'Lower the gate to 2'], 1, 'The data gate.', 'Data that is not ready stalls the whole engagement.')
K.quiz('m', 'Which is a guardrail metric for a claims reader?', ['Days to pay a claim', 'Wrong payments must not rise', 'Number of prompts', 'Lines of code'], 1, 'Must not get worse.', 'The north star is days to pay. Guardrails protect against harm.')
K.quiz('m', 'Which cost is most often forgotten in a business case?', ['The build', 'The customer\u2019s own staff time for testing and training', 'The laptop', 'The office rent'], 1, 'Hidden cost.', 'Expert hours for labels and testing are real costs.')
K.quiz('m', 'Why do back office use cases often make a safer first pick?', ['They are more fun', 'The baseline is countable and staff can catch mistakes', 'They need no data', 'Customers see them'], 1, 'Measurable and checked.', 'MIT NANDA also found the best return there.')
K.quiz('h', 'Two tools are 95 percent accurate. One answers FAQs, one approves refunds. Why do they differ in value?', ['They do not', 'A wrong refund costs far more than a wrong FAQ answer, so risk adjusted value differs', 'Refund tools are slower', 'FAQ tools cost more'], 1, 'Error cost asymmetry.', 'Weigh each error by its cost.')
K.quiz('h', 'An account is worth less per year than the FDE time it would need. What is the best move?', ['Send two FDEs anyway', 'Offer a template, self serve setup or a partner instead', 'Raise the price without talking', 'Ignore the account'], 1, 'Engagement economics.', 'Flybridge argues FDEs on low value accounts are a mistake.')
K.quiz('h', 'How should you present the MIT NANDA 95 percent figure?', ['As an exact fact', 'As a warning sign that critics called too simple, with the integration lesson', 'As fake', 'Never mention it'], 1, 'Show the critique.', 'BigDATAwire reported that critics found the figure oversimplified.')
K.quiz('h', 'When should kill criteria be agreed?', ['After the project fails', 'Before the build, with dates, with the sponsor', 'Never', 'At renewal'], 1, 'Up front.', 'Written stop rules protect both sides from sunk cost.')
K.quiz('x', 'Interview: a sponsor has five AI ideas and money for one. Walk us through how you choose.', ['Pick the most innovative', 'Score value from discovery numbers, feasibility and data readiness, gate on data, rank, then write a baseline, payback and kill criteria and agree them with the sponsor', 'Ask the sales team', 'Build all five quickly'], 1, 'A clear method.', 'Interviewers want the scoring, the data gate and a measured business case.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', '3,000 claims a month each save 10 minutes. How many hours a month is that?', '500', 'Minutes then hours.', ['3,000 &times; 10 = 30,000 minutes.', '30,000 / 60.', eq('500 hours a month')], check=500)
K.calc('e', 'A tool costs 120,000 to build and saves a net 10,000 a month. What is the payback in months?', '12', 'Build over net.', ['Build: 120,000.', 'Net a month: 10,000.', eq('120,000 / 10,000 = 12 months')], check=12)
K.calc('m', 'Each task uses 5,000 tokens and there are 30,000 tasks a month. At a made up 4 per million tokens, what is the monthly token cost?', '600', 'Total tokens first.', ['5,000 &times; 30,000 = 150,000,000 tokens.', '150 million / 1 million = 150.', eq('150 &times; 4 = 600 a month')], check=600)
K.calc('m', 'Use case A scores value 8 and feasibility 7. Use case B scores value 9 and feasibility 4. What is the higher score?', '56', 'Value times feasibility.', ['A: 8 &times; 7 = 56.', 'B: 9 &times; 4 = 36.', eq('A wins with 56')], check=56)
K.calc('m', 'A refund bot handles 1,000 refunds a month and is wrong on 2 percent. Each wrong refund costs 200. What is the expected monthly error cost?', '4000', 'Errors times cost.', ['1,000 &times; 0.02 = 20 wrong refunds.', 'Each costs 200.', eq('20 &times; 200 = 4,000 a month')], check=4000)
K.calc('h', 'Year one costs: build 100,000, run 2,000 a month, support 1,000 a month, and 200 customer staff hours at 50. What is the total cost of ownership?', '146000', 'Add every line for 12 months.', ['Run: 2,000 &times; 12 = 24,000. Support: 1,000 &times; 12 = 12,000.', 'Staff: 200 &times; 50 = 10,000.', eq('100,000 + 24,000 + 12,000 + 10,000 = 146,000')], check=146000)
K.calc('h', 'Two FDEs at a fully loaded 300,000 a year each work 3 months on one account. What does that FDE time cost?', '150000', 'People, rate, share of a year.', ['One FDE for 3 months: 300,000 &times; 3 / 12 = 75,000.', 'Two FDEs.', eq('2 &times; 75,000 = 150,000')], check=150000)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('payback', 'e', 'Payback months',
         '<p>Write <code>payback(build, saving, run)</code>. saving and run are monthly amounts. If saving minus run is 0 or less, return <code>"never"</code>. Otherwise return build divided by the net monthly saving, rounded to one decimal place with <code>round(x, 1)</code>.</p>',
         '''
def payback(build, saving, run):
    # your code here
    pass
''', [('payback(120000, 13000, 3000)', 12.0), ('payback(90000, 1000, 1500)', 'never'), ('payback(50000, 8000, 0)', 6.2), ('payback(10, 5, 5)', 'never')],
         '''
def payback(build, saving, run):
    net = saving - run
    if net <= 0:
        return "never"
    return round(build / net, 1)
''', 'Work out the net first and check it before you divide.', '<p>A sponsor reads the payback first, so compute it the same way every time.</p>')
K.assign('first', 'm', 'Pick the first use case',
         '<p>Write <code>first(cases, gate)</code>. cases is a list of <code>(name, value, feasible, data)</code> tuples. Keep only cases whose data is at least gate. Return the name with the highest value times feasible. On a tie, keep the one that comes first in the list. If no case passes the gate, return <code>"fix data first"</code>.</p>',
         '''
def first(cases, gate):
    # your code here
    pass
''', [('first([("a", 8, 7, 7), ("b", 9, 4, 3)], 5)', 'a'), ('first([("a", 8, 7, 7), ("b", 9, 9, 3)], 3)', 'b'), ('first([("a", 8, 7, 2)], 5)', 'fix data first'), ('first([("a", 6, 6, 5), ("b", 4, 9, 9)], 5)', 'a'), ('first([("a", 4, 9, 6), ("b", 6, 6, 6)], 5)', 'a')],
         '''
def first(cases, gate):
    ready = [c for c in cases if c[3] >= gate]
    if not ready:
        return "fix data first"
    best = ready[0]
    for c in ready[1:]:
        if c[1] * c[2] > best[1] * best[2]:
            best = c
    return best[0]
''', 'Filter first, then keep the best so far with a strict greater than.', '<p>The data gate first, then the score: the same order a sponsor can follow.</p>')

K.must('Data gate', 'An idea whose data is not ready is not a first use case, however valuable. Park it with a date.')
K.must('Value times feasibility', 'Rank the ideas that pass the gate by value times feasibility. Quick wins first.')
K.must('Baseline', 'Measure the north star and guardrails before the build, with owners for each number.')
K.must('Payback', 'Build cost divided by (monthly saving minus monthly run cost). Run cost includes tokens, hosting and support.')
K.must('Prove it', 'Weigh errors by their cost, agree kill criteria up front, and send a value report every month.')

T = K.topic(
    slug='fd-usecase', topic='fd-usecase', step=(1, 'Find the real problem', 'fd-d1', 'Discovery and shadowing, mapping systems and data, and choosing a use case worth doing.', 'Beginner'),
    title='Choosing the use case and the business case', short='Use case and business case', badge='2.3', minutes=55,
    lead='Pick the first use case by value, feasibility and data readiness, and write the business case a sponsor can defend: baselines and guardrails, payback and sensitivity, token cost and total cost of ownership, error cost, build or buy, kill criteria, engagement economics and the value report at renewal.',
    desc='use case selection, value vs feasibility matrix, data readiness gate, business case, ROI, payback, sensitivity analysis, total cost of ownership, inference cost, north star metric, guardrail metrics, kill criteria, build vs buy, value report, FDE',
    summary='Pick the first use case by value, feasibility and data readiness, and write the business case a sponsor can defend.',
    keywords=['use case', 'business case', 'payback', 'TCO', 'kill criteria'],
    recap='<p>Gate on data, rank by value and feasibility, measure the baseline, show payback with all the costs and keep proving value.</p>',
    added='2026-12-19')
