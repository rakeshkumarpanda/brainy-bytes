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
<h3>The first dish in the new restaurant</h3>
<p>A cook opens a restaurant in a small town. On the first evening half of the town council is sitting there. The cook has a recipe that needs two days and in which eleven things can go wrong. It would be magnificent. And they have a roast that succeeds every time, that everyone likes and for which the ingredients are already in the fridge.</p>
<p>They make the roast. The magnificent dish comes in the third month, when people already trust them. If it goes wrong then, people say: &ldquo;Interesting.&rdquo; On the first evening they would have said: &ldquo;Well then.&rdquo;</p>
<p>The first use case is this first evening.</p>
{wwh('The use case is the one job your work will do first, and the business case is the short argument, in money and time, that it is worth doing.',
     'Most company AI pilots never reach real value. Picking a use case with no data, no owner or no measurable result is the most common way to join them.',
     'List candidates from discovery, score value, feasibility and data readiness, gate on data, rank the rest, write the baseline and the business case, and agree kill criteria with the sponsor before you build.')}
{story('Most pilots stall, and back office pays best', 'August 2025', '<p>MIT\u2019s NANDA project reported that only about 5 percent of company generative AI pilots reached fast revenue gains. It blamed a learning gap and poor integration, not model quality. It found the best return in back office work such as finance and operations, even though most budgets went to sales and marketing. Tools bought from or built with a partner succeeded about two thirds of the time, internal builds about a third as often.</p>', 'https://fortune.com/2025/08/18/mit-report-95-percent-generative-ai-pilots-at-companies-failing-cfo/')}
{story('Critics of the 95 percent figure', 'September 2025', '<p>BigDATAwire reported that critics found the headline number too simple, for example in how narrowly the study defined success. Treat the 95 percent as a warning sign, not a precise rate. The lesson for an FDE still holds: a pilot without a baseline and a measured result cannot show value, whatever the true rate is.</p>', 'https://www.hpcwire.com/bigdatawire/2025/09/04/mit-report-flags-95-genai-failure-rate-but-critics-say-it-oversimplifies/')}
<h3>The unglamorous corner</h3>
<p>What is noticeable about the study is where it was worth it. Not with the advertising texts, for which there was the most money. It was with the invoices, the claims, the forms, so in the rooms at the back into which no visitor is ever taken.</p>
<p>There are simple reasons for this. In the back rooms one has always counted: so many invoices per day, so many minutes. An improvement can be seen at once. And if the machine makes a mistake, a colleague sees it and not a customer.</p>
{versus('Back office and front office use cases', ['', 'Back office', 'Front office'], [
    ['Examples', 'Invoice matching, claims intake, contract review, IT tickets', 'Sales emails, marketing copy, website chat'],
    ['Users', 'Staff inside the company', 'Customers or prospects'],
    ['Value shows as', 'Hours saved, errors avoided, faster cycle time', 'Revenue, conversion, satisfaction'],
    ['Easy to measure', 'Yes, the process already has counts', 'Harder, many things move revenue'],
    ['Cost of a wrong answer', 'Caught by a staff member', 'Seen by a customer']],
    'Back office work is often the safer first use case: the baseline is countable and a person can catch mistakes.')}
{note('At Palantir and Salesforce a deployment strategist works next to the FDEs. The strategist picks the use case, runs discovery and owns the business case. The FDE designs, builds and deploys. Salesforce describes pods of one strategist and two FDEs on one client for about three months. Where there is no strategist, the FDE does both halves.', 'tip')}
<h3>The use case that nobody wants to give up</h3>
<p>In many companies there is a favourite idea before you arrive. Somebody at the top has seen a demonstration. You do not have to talk them out of it. Put it into the same table as the others and let it be judged by the same questions. If it is good, it will come out on top. If not, they see for themselves why it is in third place, and you have not had to contradict anybody.</p>
''', kw=['use case', 'business case', 'MIT NANDA', 'back office', 'front office', 'deployment strategist'])

K.lesson('matrix', 'Value, feasibility and the data gate', f'''
<h3>Which fruit first</h3>
<p>You are standing under an apple tree with a basket. The reddest apples hang right at the top. Further down there are good ones that you can reach by hand. And some hang low and are small and sour. Nobody begins at the top without a ladder. Nobody fills the basket with the sour ones just because they are easy to get at.</p>
<p>And then there are apples that are not ripe yet. No matter how large they are and how low they hang, these are not picked today.</p>
{viz('fdusematrix')}
<h3>Five ideas on one field</h3>
<p>In the animation five ideas of an insurer are placed on a field. To the right how feasible they are now, upwards how much they bring. Fraud detection is right at the top with a value of 9, but only 4 for feasibility and 3 for the data. The claim forms have 8, 7 and 7.</p>
<p>Then the data gate at 5 closes. Fraud detection and the portal of the brokers drop out, since their data is not ripe. The remaining three are multiplied: forms 8 times 7 is 56, sales emails 4 times 9 is 36, the question bot 6 times 6 is also 36.</p>
<p>Lower &ldquo;Data gate&rdquo; to 3. Now fraud detection is back in, with 9 times 4, so 36. Even without the gate it would not be first. After that try the hospital with a gate of 7. Nothing gets through. This is an honest result as well: here the first project is putting the data in order.</p>
{run('rank')}
{table(['Score', 'What to ask', 'High score looks like'], [
    ['Value', 'How many hours, errors or money a year, from the discovery numbers?', 'Thousands of hours or a cost the board tracks'],
    ['Feasibility now', 'Can we build a working version in weeks with known methods?', 'A similar task already works elsewhere'],
    ['Data readiness', 'Access, freshness, quality, sensitivity and units, from the system map', 'A source that scores a go on all five'],
    ['Owner', 'Is there one person who wants this and can say yes?', 'A named sponsor and a team lead who will use it'],
    ['Risk', 'What does a wrong answer cost, and who sees it?', 'A staff member checks before anything leaves']])}
<h3>Multiply and do not add</h3>
<p>Why times and not plus? With plus an idea with a value of 10 and a feasibility of 1 would get 11 points, the same as one with 5 and 6. But something that cannot be done brings nothing at all, however valuable it would be. When you multiply, a small number pulls everything down. 10 times 1 is 10, 5 times 6 is 30.</p>
<p>And do not take the numbers more seriously than they are. 56 against 36 is a clear difference. 38 against 36 is none. Then choose by asking where there is a person who wants it.</p>
{field('choosing the first use case', [
    ['The sponsor\u2019s favourite idea has no data access', 'Park it with a date, start the access request, and pick a ready candidate first'],
    ['Every team wants its own use case first', 'Score them all on the same sheet in front of the sponsor and let the scores decide'],
    ['The best candidate needs a model that does not exist yet', 'Treat it as a big bet for later. Start with a quick win that builds trust'],
    ['A low value idea is very easy', 'Offer a template or a self serve feature instead of FDE time']])}
{see('genai', 'ga-cases', 'Case studies: generative AI in the real world', 'Real company use cases, useful as a check on which ideas tend to work.')}
''', kw=['value vs feasibility', 'prioritisation matrix', 'quick win', 'big bet', 'data gate', 'data readiness'])

K.lesson('baseline', 'The baseline and the metric hierarchy', f'''
<h3>The pencil mark on the door frame</h3>
<p>In many families there are pencil marks on a door frame. Height, name, date. In spring everybody sees that the child has grown four centimetres. Without the mark from autumn one could only say: &ldquo;You have got big.&rdquo; That is what aunts always say.</p>
<p>Make the mark before you begin. Afterwards it cannot be made up for. In half a year nobody will still know how it was before, and everybody will have a different memory of it.</p>
{table(['Level', 'What it is', 'Claims example'], [
    ['North star', 'The one result the sponsor bought', 'Days from claim received to claim paid'],
    ['Driver metrics', 'Numbers your tool moves directly', 'Minutes of handling per claim, claims read without retyping'],
    ['Guardrails', 'Numbers that must not get worse', 'Wrong payments, complaints, staff overtime'],
    ['Health', 'Signs the tool is used and working', 'Weekly active users, error rate of the tool, cost per claim']])}
<h3>One star and some fences</h3>
<p>Choose one single number for the result. If there are three, in the end somebody always talks about the one that looks good.</p>
<p>Then come a few that must not get worse. This is important, because every number can be improved in a stupid way. If only the days until payment count, somebody could simply pay everything without checking. The days fall, wonderful. That is why &ldquo;wrong payments, at most 2.0 percent&rdquo; is beside it. It is the fence next to the path.</p>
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
<h3>Where does the number come from</h3>
<p>In the sheet there is a place of origin beside each number: a report of the customer, a sample, the log of the tool. And a name of somebody at the customer who is responsible for it.</p>
<p>If the improvement can only be seen in your own tool, it will be doubted, and rightly so. &ldquo;Our own software says that our software is great.&rdquo; If it is in the report that the claims team has been sending to the board for years, nobody asks.</p>
{note('Agree with the customer who owns each number and where it comes from before the build. A number that only your tool reports will not be trusted at renewal.', 'warn')}
{see('fde', 'fd-discover', 'Customer discovery and shadowing', 'Where the work sampling method for the baseline is taught.')}
''', kw=['baseline', 'north star metric', 'guardrail metrics', 'driver metrics', 'metric hierarchy'])

K.lesson('roi', 'The business case and payback', f'''
<h3>The solar panels on the roof</h3>
<p>Solar panels cost 9,000. Each month they save 85 in electricity, and 10 go into insurance and cleaning. 75 remain. 9,000 divided by 75 is 120 months, so ten years. Now one can decide. Whoever wants to move in three years leaves it.</p>
<p>The calculation for a project is the same: what it costs once, divided by what is left over each month.</p>
{viz('fduseroi')}
<h3>Line by line</h3>
<p>4,000 claims a month, 10 minutes saved for each. That is 40,000 minutes or 667 hours, at 40 each it is 26,667. With 2 percent a mistake is avoided that would cost 50 to correct: 80 times 50, so 4,000. Together 30,667. Running it costs 3,000. 27,667 are left.</p>
<p>Building costs 120,000. Divided by 27,667 it is 4.3 months.</p>
<p>Pull the minutes saved down to 3. The time then only brings 8,000, 9,000 remain, and out of 4.3 months it becomes 13.3. Then choose the tiny team. 1,000 is saved, and running it costs 3,000. Here the line never comes back up, no matter how cheap the building was.</p>
{run('roi')}
<h3>Which guess matters</h3>
<p>All these numbers are guesses, and some are bad ones. So the program takes each one 30 percent down and up and looks at what happens.</p>
<p>For the number of claims it swings between 3.3 and 6.5 months. With the avoided mistakes between 4.2 and 4.5. So it is worth asking exactly how many claims there really are, and with the mistakes a rough estimate will do.</p>
<p>Most people do it the other way round. They discuss for an hour what a mistake costs, because it is interesting, and take the number of claims from an old presentation.</p>
{ts('payback.ts', ROI_TS, {2: 'One type holds every input of the business case.', 5: 'Hours saved times the cost of an hour.', 6: 'Errors avoided times the cost to fix one.', 7: 'The run cost comes off every month.', 9: 'No net saving means it never pays back.', 15: 'A tiny team cannot carry the run cost, so this prints Infinity.'})}
{steps('Writing the business case page', [
    '<b>Problem</b>: the pain in the customer\u2019s own numbers, from discovery.',
    '<b>Baseline and target</b>: the north star today and the agreed target.',
    '<b>Savings</b>: time, errors and other lines, each with its source.',
    '<b>Costs</b>: build, run, support and the customer\u2019s staff time.',
    '<b>Payback and sensitivity</b>: the months to pay back, and the one input that moves it most.',
    '<b>Kill criteria</b>: the dated conditions under which you stop or re-scope.'])}
<h3>Saved minutes are not saved money</h3>
<p>One thing must be said honestly. If 12 people each save an hour a day, nobody is dismissed, one hopes, and so the salary bill does not go down. The hours are free for something else. What for?</p>
<p>If the answer is &ldquo;For the 600 claims that have been lying around since March&rdquo;, it is a real benefit. If nobody has an answer, the 26,667 are only on paper. So ask the head of department on the first day what they would do with the hours. Write the answer into the business case. It convinces more than the number.</p>
''', kw=['ROI', 'payback', 'sensitivity analysis', 'business case', 'net saving'])

K.lesson('cost', 'Inference cost and total cost of ownership', f'''
<h3>The free kitten</h3>
<p>A neighbour gives you a kitten. It costs nothing. Then come the vaccinations, the litter tray, the food, the scratching post, the broken vase, somebody who feeds it in the summer. After two years it is 1,600 euros. You would not give it back. But &ldquo;it was free&rdquo; was not the whole truth.</p>
{table(['Cost line', 'How to estimate it', 'Who pays'], [
    ['Build', 'FDE weeks &times; weekly cost, plus any other engineers', 'Vendor, or the customer under the contract'],
    ['Tokens', 'tokens per task &times; price per token &times; tasks a month', 'Usually the customer'],
    ['Hosting', 'Servers, vector store, logs, per month', 'Customer or vendor'],
    ['Support', 'Hours a month to fix, update prompts and answer questions', 'Vendor support or customer IT'],
    ['Customer staff time', 'Expert hours for labels, testing and training', 'The customer, often forgotten']])}
{run('tco')}
<h3>Two years on one page</h3>
<p>The program adds up the whole of it for two years: 121,080. Building was 48,000, so 40 percent. The largest item after that is support, 36,000. The customer&rsquo;s own people cost 15,000 in time, and this is an item that hardly ever appears in an offer. When it comes up later, the mood is bad.</p>
<p>And the tokens, about which people worry most, are 2,880, a bit more than two percent. 6,000 tokens per task at 5 per million is 0.03 each. With other tasks this can be quite different, for instance when a helper with many steps thinks about it for a quarter of an hour. So measure it on real cases, and do not trust your feeling in either direction.</p>
{note('Measure tokens per task on the prototype with real inputs, not on a short demo prompt. Long documents, retries and agent loops can multiply the count. The chapter on model choice and cost shows how to cut it with caching, smaller models and routing.', 'warn')}
<h3>Who pays which line</h3>
<p>Write this beside it too. If the tokens are on the customer&rsquo;s bill and the customer finds out about it in the third month, it is a quarrel over 120 euros that costs more than 120 euros.</p>
{see('fde', 'fd-models', 'Model choice, cost and model change', 'The full maths of tokens, price and latency, and how to pick a model for a budget.')}
{see('agents', 'ag-cost', 'Cost and latency', 'How agent loops multiply calls, and how to cap them.')}
''', kw=['inference cost', 'tokens per task', 'total cost of ownership', 'TCO', 'run cost', 'hidden costs'])

K.lesson('risk', 'Error cost, build or buy, and kill criteria', f'''
<h3>Two referees</h3>
<p>One referee whistles at a children&rsquo;s tournament and is wrong twice in ten decisions. The children go on playing. The other whistles a final and is also wrong twice in ten. It is in the newspapers for weeks.</p>
<p>The same rate of mistakes, but a different price.</p>
{run('riskvalue')}
<h3>A good system that loses money</h3>
<p>The program compares. Answering common questions: correct answers bring 14,250, mistakes cost 1,000, and 13,250 remain. Deciding on refunds: correct ones bring 11,400, but each mistake is expensive, together 15,000. Minus 3,600. The same accuracy, and one of the two burns money.</p>
<p>The third line shows the way out. A person looks at the riskiest 20 percent. That costs something, so the benefit falls to 7,920. But the costs of mistakes fall from 15,000 to 3,000. 4,920 remain.</p>
<p>So the question is not &ldquo;machine or person&rdquo;. It is where the person is worth most. With one fifth of the cases they took away four fifths of the damage.</p>
{note('Risk adjusted value is value of correct answers minus error rate &times; volume &times; cost of one error. A human check on the riskiest cases often turns a loss into a gain, as the third line shows.', 'tip')}
{versus('Build, buy or partner', ['', 'Build in house', 'Buy a product', 'Partner (vendor with FDEs)'], [
    ['Speed to first value', 'Slow', 'Fast if it fits', 'Medium to fast'],
    ['Fit to the workflow', 'Exact, if built well', 'Often partial', 'Close, built on a product'],
    ['Who keeps it running', 'The customer\u2019s team', 'The vendor', 'Shared, then handed over'],
    ['Reported success (MIT NANDA)', 'About a third as often as partnered', 'Counted with partnered', 'About two thirds']],
    'Pick buy when a product fits most of the job, partner when the fit needs real engineering, and build when the job is the customer\u2019s edge.')}
<h3>Build, buy or together</h3>
<p>You are not neutral in this question, because you work for one of the three answers. All the more reason to say honestly when a finished product is enough. If somebody only wants to have meetings transcribed, nobody has to build anything for it.</p>
<p>A rule of thumb: buy what everybody needs in the same way. Do together what has to be fitted into strange old systems. Build yourself what makes the company special. An insurer should not build its own email program. The way in which it judges risks it should not leave to anybody.</p>
{tmpl('kill criteria', """Kill criteria for: read claim forms (made up example), agreed with the sponsor on day 5

We stop or re-scope if any of these is true:
1. Read access to the claims replica is not granted by the end of week 3.
2. Field accuracy on the agreed 200 form test set is below 90 percent at the end of week 5.
3. Cost per claim in the pilot is above 0.50.
4. Fewer than 5 of the 12 handlers use the tool weekly by week 8.

If we stop, we hand over the test set, the profiler report and the lessons, and we write what would have to change.""")}
<h3>Writing down the end at the beginning</h3>
<p>Mountaineers agree on a time for turning back. &ldquo;At two o&rsquo;clock we turn round, wherever we are.&rdquo; It is agreed on at the bottom, with a cup of tea, since at the top, two hundred metres below the summit, nobody thinks clearly.</p>
<p>Such a list belongs in the first week. Access by week three. 90 percent by week five. Five of twelve people by week eight. If one of them is not true, there is a conversation, and nobody has to feel guilty about beginning it. It was agreed.</p>
{see('agents', 'ag-when', 'Workflow or agent: choosing the simplest design', 'Many use cases need a fixed workflow, not an agent. Simpler designs are cheaper and safer.')}
''', kw=['error cost', 'risk adjusted value', 'build vs buy', 'partner', 'kill criteria', 'human in the loop'])

K.lesson('econ', 'Engagement economics and the value report', f'''
<h3>The plumber and the bathroom tap</h3>
<p>A master plumber with a van does not drive 80 kilometres for a washer. Not out of arrogance. The journey costs more than the repair, and in the meantime somebody has a burst pipe. They explain over the phone how to do it, and everybody is better off.</p>
{story('What an FDE really costs', '2025', '<p>Flybridge, a venture firm, puts the fully loaded cost of an FDE at about 220,000 to 400,000 US dollars a year, and argues that placing FDEs on low value accounts is a mistake. a16z warns that services heavy companies carry lower margins, citing gross margins at IPO of 63.2 percent for ServiceNow and 54.1 percent for Workday.</p>', 'https://www.flybridge.com/ideas/the-bow/why-95-of-startups-get-the-forward-deployed-engineer-role-completely-wrong')}
{table(['Account signal', 'What it suggests'], [
    ['Contract value well above the FDE time it needs', 'A good fit for a full FDE engagement'],
    ['Contract value below the FDE time it needs', 'Offer a template, self serve setup or a partner instead'],
    ['Same use case seen at many customers', 'Build it into the product so the next one needs less FDE time'],
    ['One off request no one else will want', 'Price it as custom work or say no']])}
<h3>Is it worth sending somebody</h3>
<p>One FDE costs between 220,000 and 400,000 dollars a year, let us say 300,000. Over 46 weeks that is about 6,500 a week. A project of twelve weeks costs 78,000.</p>
<p>If the customer pays 60,000 a year, this is not worth it, not even if everything goes well. If they pay 400,000, it is. And if the third customer in a row needs the same thing, it is worth it even with a small one, because then a part of the product comes out of it.</p>
<p>It is not your job alone to decide this. But you should know the calculation. Otherwise you will be surprised that somebody calls you back when you are doing good work.</p>
{tmpl('monthly value report', """Value report: claims reader, month 3 (made up example)

North star: days to pay a claim        baseline 9.0   this month 6.4   target 6.0
Handling minutes per claim             baseline 15    this month 6
Wrong payments (guardrail)             baseline 2.0%  this month 1.8%
Weekly active handlers                 12 of 12

Value this month: about 400 handling hours saved (customer rate 40 an hour = 16,000)
Run cost this month: 3,100 (tokens 1,300, hosting 800, support 1,000)

Top friction fixed: forms with two pages now read as one.
Next month: add the renewal sync, measure again in week 2.""")}
<h3>A page each month</h3>
<p>The report has 13 lines. At the top the star: 9.0 days before, 6.4 now, target 6.0. Not quite there. This is in it, and it does no harm. A report in which every target has been met is read by nobody in the third month.</p>
<p>Then the fence: wrong payments 1.8 percent, below the limit of 2.0. Then the hours, the costs, what was improved, what comes next.</p>
<p>400 hours at 40 are 16,000, against 3,100 in costs. If the contract is up for renewal in September, there are eight of these pages, and the conversation takes ten minutes.</p>
{field('proving value', [
    ['Nobody measured the baseline', 'Sample the work now on a team not yet using the tool, and say so in the report'],
    ['The sponsor changed jobs', 'Send the value report to the new sponsor with a short history of the decision'],
    ['Savings are real but nobody saw them', 'Send the report every month, in the customer\u2019s numbers, to the sponsor and the team'],
    ['Run cost grew faster than use', 'Report cost per task and agree a budget cap before renewal']])}
<h3>A second example: the archive of Dubrovnik</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Nikola Kesovija was an FDE at a company that makes software for reading old documents. The customer was the state archive in Dubrovnik on the coast of Croatia, and the director had one great wish. In the vaults there are trade records from the 14th century, in a difficult handwriting. The software should read them, all seven thousand volumes. She had shown it to the minister in a presentation.</p>
<p>Nikola asked for a morning with everybody who worked there, nine people. They collected ideas and gave them numbers. Reading the old records: value 9. Feasible now: 3, because there were no samples with solutions for this handwriting. Data: 2, as only 200 of the volumes had been photographed.</p>
<p>Then the woman from the reading room said something. Every day about 40 emails come in from people who are looking for a birth certificate of their great-grandparents. It is about emigrants, mostly from Chile and the United States. To answer one takes 50 minutes, and three people do nothing else. The registers from 1870 to 1920 had long been photographed, in a tidy official handwriting. Value 6. Feasible 8. Data 9.</p>
<p>48 points against 27, and the 27 did not even get through the gate. The director saw the table and said nothing for a while. &ldquo;And what do I tell the minister?&rdquo; Nikola suggested saying that the second step had been moved to the second place.</p>
<p>First they measured. In two weeks 60 emails, 52 minutes each, 11 days until the answer. The star was the number of days. The fence was wrong certificates, because if you send somebody the wrong great-grandfather, they put him on the family tree.</p>
<p>The machine looked for three suggestions in the registers for each request, and a person chose the right one. Building it cost 70,000 euros. It saved 38 minutes for each of about 800 requests a month, 507 hours, at 22 euros that is 11,150 a month. Running it was 1,150. It would have paid for itself after seven months.</p>
<p>Before they started they agreed on when to stop. If after six weeks the right one was not among the three suggestions in at least 85 of 100 cases, they would stop. In the fifth week it was 79. They were tense. Then somebody noticed that the first names were in Italian in the older registers, Giovanni and not Ivan. With a list of 300 pairs of names it was 91.</p>
<p>After four months the answer took two days. A woman from Punta Arenas sent a photo of her family in front of a cake with a certificate printed on it. The photo hung in the reading room.</p>
<p>And with the hours that had become free the three people began to transcribe pages from the old trade records by hand, a hundred of them, then five hundred. These were the samples with solutions that had been missing at the beginning. In the following year the feasibility was no longer 3 but 6.</p>
<h3>A wrong belief: the biggest idea is the best first one</h3>
<p>The biggest idea has the greatest pull. It is in the presentation, people have been talking about it, and with it one could really make a difference.</p>
<p>But at the beginning you do not know the customer, the customer does not know you, and nobody has the data. With the biggest idea you start on the day on which you can do the least. Nikola did not talk the director out of the old records. He took a path that led there.</p>
<p>A first small win does not only bring in its own benefit. It brings access, trust, people who take part, and often the very data that was missing for the large one.</p>
''', kw=['engagement economics', 'FDE cost', 'contract value', 'services margin', 'value report', 'renewal'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>Begin with something that is worth a lot, that can be done now, and whose data is ripe. Make the pencil mark before you start. One number for the result and some fences beside it. Calculate what is left over each month and check which guess matters most. Count all the costs, the customer&rsquo;s hours too. Ask what a mistake costs. And write down at the bottom when you will turn round.</p>
<p>Something for today: take three things you would like to improve in your work or at home. Give each a mark from 0 to 10 for value, feasibility and whether you have what is needed for it. Multiply the first two. See whether the winner is the one you have been talking about all along.</p>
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
