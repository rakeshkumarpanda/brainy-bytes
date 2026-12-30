# Discovery and scoping 2.5: scope, estimates and the statement of work. Checked against PostHog's handbook page
# "Forward deployed engineering: how we work" (milestone pricing, scope that doubles needs a new quote), Slaughter
# and May's independent review of TSB's 2018 migration (planning and readiness), and the standard PERT and Wilson
# interval formulas. Commercial terms (pricing models, deemed acceptance, IP clauses, procurement steps) are taught
# as common practice, never as legal advice.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, cfg, lab, story, field, script, tmpl

chapter('fd-scope')
K = Kit()

K.code('sowgen', r'''
# Generate the skeleton of a statement of work in Markdown from structured data (kept in sow.yaml in the repo;
# the standard library has no YAML reader, so the same data is written here as a Python dict)
sow = {
    "title": "Claims form reader, phase 1",
    "outcome": "Claims paid in 6 days instead of 9 within 3 months of go live",
    "in_scope": ["Read scanned claim forms (14 fields)", "Policy status lookup", "Review screen for handlers"],
    "out_of_scope": ["Fraud scoring", "Motor policies", "Changes to the payment batch"],
    "milestones": [("M1 working skeleton on test data", 3, 20), ("M2 accuracy on the agreed test set", 6, 40),
                   ("M3 live for 12 handlers", 9, 40)],
    "customer": ["Read replica access by week 1", "4 hours a week of a senior handler", "Test set of 400 forms by week 3"],
}

lines = [f"# Statement of work: {sow['title']}", "", f"**Outcome:** {sow['outcome']}", "", "## In scope"]
lines += [f"- {x}" for x in sow["in_scope"]]
lines += ["", "## Out of scope"] + [f"- {x}" for x in sow["out_of_scope"]]
lines += ["", "## Milestones", "| Milestone | Week | Share of fee |", "|---|---|---|"]
lines += [f"| {m} | {w} | {pct}% |" for m, w, pct in sow["milestones"]]
lines += ["", "## Customer obligations"] + [f"- {x}" for x in sow["customer"]]
lines += ["", "A late customer obligation moves every later date by the same number of days."]
assert sum(m[2] for m in sow["milestones"]) == 100, "milestone shares must add up to 100"
print("\n".join(lines))
''')

K.code('pertsim', r'''
# PERT for each task, the critical path, then a seeded Monte Carlo run for P50 and P90 finish days
import random

tasks = [  # (name, best, likely, worst, comes after)
    ("Access and setup", 3, 5, 15, []),
    ("Form reader", 4, 6, 12, ["Access and setup"]),
    ("Policy lookup", 2, 3, 8, ["Access and setup"]),
    ("Review screen", 3, 4, 7, ["Form reader", "Policy lookup"]),
    ("Acceptance tests", 2, 3, 6, ["Review screen"]),
]

def finish(duration):
    end = {}
    for name, best, likely, worst, after in tasks:
        end[name] = max((end[a] for a in after), default=0) + duration(best, likely, worst)
    return max(end.values())

for name, b, m, w, _ in tasks:
    print(f"{name:17s} E = {(b + 4 * m + w) / 6:4.1f}  sd = {(w - b) / 6:3.1f}")
print(f"Critical path, expected days: {finish(lambda b, m, w: (b + 4 * m + w) / 6):.1f}")
print(f"Sum of likely on that path:   {finish(lambda b, m, w: m)}")

rng = random.Random(7)
ends = sorted(finish(lambda b, m, w: rng.triangular(b, w, m)) for _ in range(1000))
print(f"P50 = day {ends[500]:.0f}, P90 = day {ends[900]:.0f}")
''', long=True)

K.code('acceptci', r'''
# Probabilistic acceptance for an AI feature: state the threshold, the sample size and the confidence level.
# The Wilson interval gives a range for the true accuracy from a sample of graded cases.
import math

def wilson(correct, n, z=1.96):
    p = correct / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return centre - half, centre + half

TARGET = 0.88  # agreed in the SOW: the lower bound of the 95 percent interval must reach 88 percent
for correct, n in [(46, 50), (184, 200), (368, 400)]:
    low, high = wilson(correct, n)
    verdict = "accept" if low >= TARGET else "not proven yet"
    print(f"{correct}/{n} = {correct / n:.0%}  95% interval {low:.1%} to {high:.1%}  {verdict}")
''')

K.code('pricing', r'''
# The same 10 days of scope creep under four commercial models: who carries the cost
DAY_COST = 1200      # made up cost of one FDE day to the vendor
PLAN_DAYS = 40
CREEP = 10

models = {
    "Time and materials": lambda days: days * 1500,                 # customer pays a day rate for every day
    "Fixed fee": lambda days: 60000,                                 # price fixed whatever the days
    "Milestones (fixed per milestone)": lambda days: 60000,          # paid on each signed milestone
    "Outcome based": lambda days: 75000 if days <= 45 else 30000,    # bonus only if live by day 45 (made up)
}
for name, price in models.items():
    for days in (PLAN_DAYS, PLAN_DAYS + CREEP):
        margin = price(days) - days * DAY_COST
        print(f"{name:34s} {days} days  price {price(days):6,}  vendor margin {margin:7,}")
''')

PERT_TS = '''// PERT expected days per task and a seeded Monte Carlo for P50 and P90 (twin of the Python program)
type Task = { name: string; best: number; likely: number; worst: number; after: string[] };
const tasks: Task[] = [
  { name: "Access and setup", best: 3, likely: 5, worst: 15, after: [] },
  { name: "Form reader", best: 4, likely: 6, worst: 12, after: ["Access and setup"] },
  { name: "Policy lookup", best: 2, likely: 3, worst: 8, after: ["Access and setup"] },
  { name: "Review screen", best: 3, likely: 4, worst: 7, after: ["Form reader", "Policy lookup"] },
];

let seed = 7;
const rand = () => ((seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296);
function tri(t: Task): number {
  const u = rand(), c = (t.likely - t.best) / (t.worst - t.best);
  return u < c ? t.best + Math.sqrt(u * (t.worst - t.best) * (t.likely - t.best))
               : t.worst - Math.sqrt((1 - u) * (t.worst - t.best) * (t.worst - t.likely));
}
function finish(dur: (t: Task) => number): number {
  const end: Record<string, number> = {};
  for (const t of tasks) end[t.name] = Math.max(0, ...t.after.map((a) => end[a])) + dur(t);
  return Math.max(...Object.values(end));
}

console.log("Expected (PERT):", finish((t) => (t.best + 4 * t.likely + t.worst) / 6).toFixed(1));
const ends = Array.from({ length: 1000 }, () => finish(tri)).sort((a, b) => a - b);
console.log(`P50 = day ${Math.round(ends[500])}, P90 = day ${Math.round(ends[900])}`);'''

SOW_YAML = '''# sow.yaml: the scope as data, reviewed like code (made up example)
title: Claims form reader, phase 1
outcome: Claims paid in 6 days instead of 9 within 3 months of go live
pricing: milestones
in_scope:
  - Read scanned claim forms (14 fields)
  - Policy status lookup
  - Review screen for handlers
out_of_scope:
  - Fraud scoring
  - Motor policies
milestones:
  - name: M2 accuracy on the agreed test set
    week: 6
    fee_share: 40
    acceptance: lower bound of the 95 percent interval of field accuracy at least 0.88 on 400 forms
acceptance_process:
  signer: Head of claims
  review_days: 10
  deemed_accepted_after_days: 10
change_control: written change request with days, cost, risk and what moves out
ip:
  vendor_keeps: platform, reusable connectors, tooling
  customer_owns: their data, prompts and configs written only for them, the test set'''

RAID_YAML = '''# raid.yaml: risks, assumptions, issues and dependencies, reviewed every week (made up example)
risks:
  - id: R1
    text: Handwritten forms read badly
    chance: medium
    impact: high
    action: measure on 50 handwritten forms in week 2
assumptions:
  - id: A1
    text: The 400 form test set is representative of live forms
    check_by: week 3
issues:
  - id: I1
    text: Policy API returns stale status after renewals
    owner: Platform team
dependencies:
  - id: D1
    text: Read replica access granted
    owner: Head of claims IT
    due: week 1
    if_late: every later milestone moves by the same number of days'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('sow', 'From discovery to a signed statement of work', f'''
<h3>The painter and the ceiling</h3>
<p>&ldquo;Could you paint the living room for me?&rdquo; &ldquo;Of course, 600.&rdquo; On the third day you come home, the walls are beautiful, and the ceiling is still grey. &ldquo;I thought the ceiling was included.&rdquo; &ldquo;Nobody said anything about the ceiling.&rdquo; Both are telling the truth. And both are annoyed.</p>
<p>One sentence on a piece of paper would have been enough. &ldquo;Walls twice in white, without the ceiling, without the door frames.&rdquo; Then you would have said straight away: &ldquo;Oh, what would it cost with the ceiling?&rdquo;</p>
{wwh('A statement of work is the signed document that says what an engagement will deliver, how success is tested, what each side must do, the plan and price, and how changes are agreed.',
     'Without it every new idea lands on the FDE, dates slip with no record of why, and nobody can say when the work is done or paid for.',
     'Write the outcome in the customer\u2019s numbers, list in and out of scope, set outcome based milestones with acceptance tests, estimate with ranges, list customer obligations and risks, choose the commercial model, and agree change control, sign off and IP before work starts.')}
{table(['SOW section', 'What it holds', 'Why it matters'], [
    ['Outcome', 'The business result, with the baseline and target', 'Every later decision is checked against it'],
    ['In and out of scope', 'Named items on both lists', 'Out of scope lines end arguments early'],
    ['Milestones', 'Outcomes by week, each with a share of the fee', 'Payment follows working results'],
    ['Acceptance criteria', 'Tests with numbers, who signs, how long they have', 'Defines done'],
    ['Customer obligations', 'Access, people\u2019s time, test data, by date', 'A late dependency moves the date, in writing'],
    ['Estimates and plan', 'Ranges with P50 and P90, the critical path', 'Honest dates'],
    ['Commercial model', 'Time and materials, fixed fee, milestones, outcome or credits', 'Decides who pays for surprises'],
    ['Change control', 'The change request form and who approves', 'Keeps scope creep visible'],
    ['IP and ownership', 'Who owns code, connectors, prompts and test sets', 'Avoids disputes later'],
    ['RAID log', 'Risks, assumptions, issues, dependencies', 'Shared view of what could go wrong']])}
<h3>The most important list is the second one</h3>
<p>A statement of work says what will be built. Most people write this part, and it is not the one that people argue about. They argue about what everybody considered so obvious that no one mentioned it.</p>
<p>So write &ldquo;out of scope&rdquo;, with names. &ldquo;Fraud scoring. Motor policies. Changes to the payment batch.&rdquo; When you read this out, somebody says: &ldquo;Oh, motor policies are not included?&rdquo; This is the best moment for this question. In week seven it would have been the worst.</p>
{run('sowgen')}
<h3>Reading the generated page</h3>
<p>The program turns a list of facts into a page. At the top the result, &ldquo;6 days instead of 9 within three months&rdquo;. Then in, then out. Then three milestones with weeks and shares: after three weeks a thin path on test data for 20 percent, after six weeks the accuracy for 40, after nine weeks live with 12 people for 40.</p>
<p>You see from the shares what is important to both. Only a fifth of the money is due for something that merely runs. Two fifths depend on it being in the hands of people.</p>
<p>And the last line is short: &ldquo;A late customer obligation moves every later date by the same number of days.&rdquo; If the access comes two weeks late, week 9 becomes week 11. Without this sentence it is your fault.</p>
{story('Milestones and a new quote', 'PostHog handbook', '<p>PostHog\u2019s handbook for its forward deployed engineers describes pricing the work per milestone, and says that when the scope doubles, the customer gets a new quote. The scope is a living agreement, and changes to it are priced, not absorbed in silence.</p>', 'https://posthog.com/handbook/forward-deployed-engineering/how-we-work')}
{story('A big bang that went wrong', 'April 2018', '<p>TSB, a UK bank, moved its customers to a new IT platform in one go in 2018, and many customers were locked out of their accounts. The independent review by the law firm Slaughter and May criticised the planning and the judgement of readiness before the switch. A scope with staged milestones, clear acceptance tests and honest dates is the small scale version of the same lesson.</p>', 'https://slaughterandmay.com/news/slaughter-and-may-s-independent-review-of-tsb-s-2018-migration-to-a-new-it-platform')}
<h3>What you learn from the bank</h3>
<p>At the bank too there had been a plan and a date. The plan was to move everybody at once on one weekend. If something goes wrong with it, it goes wrong for everybody.</p>
<p>A scope with stages is the opposite of this. First 12 people. If it goes wrong, it goes wrong for 12 people, and on the next day they work in the old way again. So write into the scope not only what gets finished, but how many people it reaches at each stage.</p>
''', kw=['statement of work', 'SOW', 'scope', 'milestones', 'outcome', 'TSB migration'])

K.lesson('fence', 'In scope, out of scope and change requests', f'''
<h3>The handyman in the stairwell</h3>
<p>A handyman comes to repair the front door. On the first floor somebody asks if he could take a quick look at the tap. On the second it is a lamp. On the third a cupboard. Each takes only ten minutes, and he is a friendly person. In the evening the front door does not close, and it is raining in.</p>
<p>Nobody in the building did anything bad. Everybody only saw their own ten minutes.</p>
{viz('fdscopefence')}
<h3>Five requests and a fence</h3>
<p>In the animation the fence consists of three things that have been signed, and in the middle there is the outcome. Then the requests come. &ldquo;Read two page claim forms&rdquo; is inside, since reading forms was agreed. &ldquo;Pay claims faster for motor policies too&rdquo; serves the outcome, but was never agreed: a change request, 8 days. The printer on floor 3 does not serve the outcome. Nor does the holiday tracker of HR.</p>
<p>At the end it says: 30 days plus 8 are 38, in writing. Untick &ldquo;Sponsor approves the change requests&rdquo; and play it again. It stays at 30, and that is just as good. The only bad result would be if the 8 days were done without the 38 being written down anywhere.</p>
<p>Drag &ldquo;Days in the signed plan&rdquo; to 15. Now 8 more days are half of the whole project again. The same small request.</p>
{tmpl('change request', """Change request CR-04 (made up example)
Raised by: claims team lead. Date: week 4.
Request: also read motor policy claim forms.
Why: motor claims are 30 percent of volume and wait the longest.

Impact
Days: +8 FDE days (form reader 5, tests 2, review 1)
Cost: 8 days at the agreed day rate, or a new milestone of the same value
Risk: motor forms have a second page, accuracy unknown until measured
Dates: M3 moves from week 9 to week 11, unless something below drops out
What could drop out instead: the policy lookup for lapsed policies (5 days)

Decision: approve / approve with swap / decline. Signed by the sponsor, date.""")}
<h3>Always offer a swap</h3>
<p>Look at the line &ldquo;What could drop out instead&rdquo;. This is what makes a change request friendly. You are not saying no and not saying more money. You put three doors in front of the sponsor. It takes two weeks longer. Or the lookup for lapsed policies is dropped. Or it stays as it is.</p>
<p>This way the sponsor decides something, and you are not the person who refuses. And in a surprising number of cases they say after a while: &ldquo;Then it isn&rsquo;t that important after all.&rdquo;</p>
{script('Saying no without losing the room', [
    ['HR manager', 'While you are here, could you build us a holiday tracker? It is only a small thing.'],
    ['FDE', 'I can see why it would help. It is outside what we signed, which is getting claims paid faster, so I cannot take it on in this engagement.'],
    ['HR manager', 'Not even a quick version?'],
    ['FDE', 'Here is what I can do. I will note it in the log for the account lead, and I can point you to two tools that do this out of the box. If it becomes a real need, it can be scoped on its own.']])}
<h3>How to say no nicely</h3>
<p>The FDE in the conversation does not say &ldquo;That is not my job&rdquo;. They say three things: I understand why it would help. It is outside what we have signed, and that is why. And here is what I can do. The holiday tracker is not built, and the person from HR still leaves with something: two names of finished programs.</p>
{field('scope creep and free consulting', [
    ['Every team brings its backlog', 'Log each ask, sort it inside, change request or outside, and let the sponsor decide in writing'],
    ['The customer treats you as extra headcount', 'Tie each task to the outcome, and decline work their own team should own'],
    ['Small asks keep arriving by chat', 'Collect them weekly, total the days, and show the sponsor the effect on the date'],
    ['Your own sales team promised extra work', 'Raise it with the account lead the same day, and agree one version with the customer'],
    ['You do a favour once', 'Write it down as a one off with its hours, so it does not become an expectation']])}
{see('fde', 'fd-pushback', 'Saying no, negotiation and expectations', 'The full chapter on wording a no, trading scope for time and resetting expectations.')}
''', kw=['scope creep', 'change request', 'impact analysis', 'out of scope', 'saying no', 'staff augmentation'])

K.lesson('accept', 'Acceptance criteria and sign off', f'''
<h3>Is the cake done</h3>
<p>&ldquo;When is it done?&rdquo; &ldquo;When it is good.&rdquo; A beginner stands in front of the oven with this and is unhappy. &ldquo;When you stick a wooden skewer into the middle and no dough sticks to it.&rdquo; With this anybody can do it, and two people would arrive at the same answer.</p>
<p>An acceptance test is the skewer. It is agreed on before the cake goes into the oven.</p>
{table(['Part', 'Weak', 'Strong'], [
    ['Given', 'Some claim forms', 'The agreed test set of 400 scanned forms from March, frozen in week 3'],
    ['When', 'The tool reads them', 'The form reader runs once on each form with the release candidate'],
    ['Then', 'The results are good', 'The lower bound of the 95 percent interval of field accuracy is at least 88 percent'],
    ['Plus', 'Fast enough', 'P95 time per form under 10 seconds, and no personal data in logs']])}
<h3>Counting is not enough</h3>
<p>With ordinary software a test is simple. Click, and the thing opens or does not open. With a model that reads forms it is different. It will never get all of them right. So one agrees on a share. &ldquo;88 percent.&rdquo;</p>
<p>But now you try it out on 50 forms, and 46 are right. 92 percent. Passed? If you toss a coin ten times and get seven heads, it is not a coin with 70 percent heads. It was ten tosses.</p>
{run('acceptci')}
<h3>Three times 92 percent</h3>
<p>The program calculates how far the truth could be from the result. With 46 out of 50 it could be between 81.2 and 96.8 percent. The agreed 88 are in the middle of it. So nobody can say if it is good enough.</p>
<p>184 of 200 is also 92 percent. The range is now 87.4 to 95.0. Almost. And with 368 of 400 it starts at 88.9. Now even the worst plausible case is above 88. Accept.</p>
<p>Three times the same percentage, and only one of them is proof. This is why the number of cases belongs in the contract. Otherwise the customer says &ldquo;But that&rsquo;s only 50 forms&rdquo; and you say &ldquo;But it&rsquo;s 92 percent&rdquo;, and both of you are right.</p>
{note('A sample of 50 cases at 92 percent cannot prove an 88 percent target, because the interval is too wide. With 400 cases the same 92 percent can. Write the sample size and confidence level into the SOW, not only the percentage, and freeze the test set before the build.', 'tip')}
{note('Name the interval method in the SOW too. For 184 of 200 the simple normal approximation gives a lower bound of 88.2 percent, while the Wilson interval above gives 87.4 percent, so the same result passes under one method and fails under the other.', 'warn')}
<h3>Who says yes, and until when</h3>
<p>And then there is the question that nobody thinks of. The test has been passed. You have sent the report. And nothing comes. The head of claims is on holiday, afterwards there is a lot to do, and then somebody asks if the logo could still be a bit bigger.</p>
{steps('The sign off procedure in the SOW', [
    '<b>Who signs</b>: one named role at the customer, such as the head of claims.',
    '<b>What they get</b>: the test report, the test set version and a short demo.',
    '<b>How long</b>: a review window, such as 10 working days.',
    '<b>Deemed acceptance</b>: if no written rejection with a reason arrives in the window, the milestone counts as accepted.',
    '<b>Rejection</b>: must name the failed criterion, and the fix is retested only against that criterion.'])}
<p>A name, a pack of documents, ten working days, and if nothing comes by then, it counts as accepted. And whoever rejects it has to name the point that was not met. &ldquo;I don&rsquo;t quite like it yet&rdquo; is not on the list.</p>
{note('Deemed acceptance protects both sides. Without it a milestone can sit unsigned for months while the team waits to be paid and the customer keeps asking for small extras. Agree the window and the words with both legal teams. This chapter describes common practice, not legal advice.', 'warn')}
{see('ai-security', 'as-eval', 'Evaluating AI systems: test sets, metrics and confidence', 'Confidence intervals, sample sizes and test set design in full.')}
{see('fde', 'fd-evals', 'Evals as acceptance tests', 'How the acceptance suite is built, run and signed off later in the engagement.')}
{see('manual-testing', 'agile-devops', 'Agile, DevOps and shift left testing', 'Its stories section covers acceptance criteria for user stories.')}
''', kw=['acceptance criteria', 'Given When Then', 'sign off', 'deemed acceptance', 'probabilistic acceptance', 'confidence interval', 'sample size'])

K.lesson('estimate', 'Estimates with ranges: PERT and Monte Carlo', f'''
<h3>The drive to the airport</h3>
<p>&ldquo;How long is it to the airport?&rdquo; &ldquo;Forty minutes.&rdquo; Would you set off 40 minutes before check-in closes? Nobody would. Everybody knows that 40 minutes is the time when everything goes well, and that there are roadworks.</p>
<p>With software people do set off 40 minutes before. They add up all the good cases and call it a date.</p>
{viz('fdscopepert')}
<h3>Adding up the good cases</h3>
<p>Five tasks, for each three numbers: best, likely, worst. If one adds up the likely ones along the longest chain, 18 days come out. It is the number that one would say if somebody asked in the corridor.</p>
<p>Then it is calculated for each task: the best, plus four times the likely one, plus the worst, divided by six. With access it is 3 plus 20 plus 15, so 38, divided by 6 is 6.3. Not 5. Because the bad case is so much further away than the good one. It can only be two days faster, but ten days slower. This is the case nearly everywhere, and therefore projects are late and hardly ever early.</p>
<h3>A thousand plans</h3>
<p>Now comes the part that most people have never seen. A thousand times the computer rolls the dice for each task and looks when everything is finished. Half of the plans end by day 24. Nine out of ten by day 28. And the 18 days are kept in only 3 percent of the plans.</p>
<p>So if you say &ldquo;18 days&rdquo;, you are promising something that goes wrong 97 times out of 100. You did not even mean to, you only added up.</p>
<p>Set the worst case for access from 15 to 6 days, as in the second tip. The end moves forward clearly, although the programming has not become one hour faster. This is the most useful sentence in a planning meeting: &ldquo;If you give us the access by Friday, you gain a week.&rdquo;</p>
{run('pertsim')}
<p>The Python program says day 23 and 28, the animation 24 and 28. They roll different dice. A difference of a day is noise, and so nobody should argue about a day.</p>
{ts('pert_sim.ts', PERT_TS, {2: 'Each task has three estimates and the tasks it must come after.', 11: 'A tiny seeded random number generator, so every run gives the same answer.', 12: 'Draw a duration from a triangle between best and worst, peaking at likely.', 19: 'A task ends when its slowest predecessor ends plus its own duration.', 24: 'Sort 1,000 simulated finish days and read the 50th and 90th percentiles.'})}
{table(['Term', 'Meaning'], [
    ['Three point estimate', 'Best, most likely and worst case for one task'],
    ['PERT expected value', '(best + 4 &times; likely + worst) / 6, a common convention'],
    ['Spread', '(worst &minus; best) / 6, a rough standard deviation'],
    ['Critical path', 'The longest chain of dependent tasks. It sets the end date'],
    ['P50 and P90', 'Days by which 50 and 90 percent of simulated plans finish']])}
<h3>Which number for whom</h3>
<p>To the customer you say day 28. Nine times out of ten this is right. Within the team you work towards 23. And if somebody asks for 18, do not get into an argument, but show the longest chain. &ldquo;This is what stands in the way. Which of these can we shorten?&rdquo;</p>
{note('Commit externally to the P90 date and run the team toward the P50 date. If the sponsor needs an earlier date, show which task on the critical path would need to shrink, and what that costs.', 'tip')}
{see('k6', 'k6-numbers', 'The numbers that matter: percentiles, SLOs and the knee', 'The same percentile thinking applied to response times.')}
''', kw=['three point estimate', 'PERT', 'critical path', 'Monte Carlo', 'P50', 'P90', 'estimation'])

K.lesson('money', 'Commercial models and who pays for surprises', f'''
<h3>The taxi and the fixed price</h3>
<p>If you are in a traffic jam in a taxi with a meter, you look at the numbers and the driver looks out of the window. If you have agreed on a fixed price, it is the other way round. The jam is the same. Only the person who sweats is a different one.</p>
{table(['Model', 'How it works', 'Who carries the risk of extra days', 'How scope creep hurts'], [
    ['Time and materials', 'A day rate for every day worked', 'The customer', 'The bill grows, and trust drops if nobody warned them'],
    ['Fixed fee', 'One price for the agreed scope', 'The vendor', 'Every extra day comes out of the vendor\u2019s margin'],
    ['Milestones', 'A fixed amount paid on each accepted milestone', 'Shared', 'A slipping milestone delays payment'],
    ['Outcome based', 'Fees tied to a measured business result', 'Mostly the vendor', 'Work that does not move the metric earns nothing'],
    ['Credits draw down', 'FDE days use up credits from a platform contract', 'The customer\u2019s credit balance', 'Credits run out early and the renewal talk starts badly']])}
{run('pricing')}
<h3>Ten days too many</h3>
<p>The program plays through the same project four times: planned were 40 days, 50 were needed. One day costs the company 1,200.</p>
<p>By the hour the customer pays 75,000 instead of 60,000, and the company even earns 3,000 more. With the fixed price it stays at 60,000, and of the 12,000 profit nothing is left. With payment by result it is the most extreme: in time it is 27,000 profit, too late it is 30,000 loss.</p>
<p>Now you understand why people behave differently. With a fixed price your boss will ask about each extra favour. By the hour nobody asks, until the customer sees the bill. Neither is dishonest. The model pulls people in one direction, and you should know in which.</p>
{note('Outcome based pricing needs a baseline both sides trust and a metric the vendor can influence. Without the baseline from discovery, it turns into an argument. With it, it aligns everyone on the result.', 'tip')}
<h3>Nobody likes surprises</h3>
<p>By far the most frequent quarrel about money is not about the amount. It is about when somebody found out. So send three numbers every Friday, no matter which model: used so far, still planned, probably finished on day so and so. If it rises slowly in front of everyone&rsquo;s eyes, it is a topic. If it is on the bill at the end, it is a breach of trust.</p>
{field('commercial boundaries', [
    ['A fixed fee engagement keeps growing', 'Show the change request log and its days. Every approved change gets a price or a swap'],
    ['Time and materials, the customer is surprised by the bill', 'Send burn against the estimate every week, with the P50 and P90 forecast'],
    ['Credits are being used for work that will not generalise', 'Track those hours separately and raise them with the account lead'],
    ['The sponsor wants outcome pricing with no baseline', 'Measure the baseline first, then agree the outcome fee']])}
''', kw=['time and materials', 'fixed fee', 'milestone pricing', 'outcome based pricing', 'credits', 'commercial model'])

K.lesson('deps', 'Customer obligations, RAID and procurement', f'''
<h3>The bathroom without tiles</h3>
<p>The bathroom fitter has come, and the tiles have not been chosen yet. They stand around for a day, charge for it, and go to the next building site. They come back in three weeks. It was one day, and it became three weeks.</p>
<p>What you need from the customer belongs in the paper in just the same way as what they get from you.</p>
{cfg('raid.yaml', RAID_YAML, {2: 'Risks: things that might happen, with a planned action.', 8: 'Assumptions: things we believe and will check by a date.', 12: 'Issues: things that are already wrong, each with an owner.', 16: 'Dependencies: what the customer must provide and by when.', 21: 'The rule that protects the plan when a dependency is late.'})}
<h3>Four lists on one page</h3>
<p>Risks could happen. Assumptions are believed and will be checked by a date. Issues have already happened. Dependencies are things somebody else has to deliver.</p>
<p>The difference between the first and the third is only time. &ldquo;The access could come late&rdquo; is a risk in week one. In week three it is an issue, with a name and a date next to it. Every week you go through it in ten minutes and move lines from one list to the other. Most disasters were in the first list for weeks, and nobody had moved them.</p>
{table(['Procurement step', 'What it is', 'Usually runs'], [
    ['MSA', 'Master services agreement: the legal frame for all work', 'Once per customer, often the longest'],
    ['SOW or order form', 'This engagement\u2019s scope, price and plan', 'After or with the MSA'],
    ['DPA', 'Data processing agreement for any personal data', 'In parallel with the MSA'],
    ['Security review', 'Questionnaire, architecture and data flow review', 'In parallel, often slow'],
    ['Purchase order', 'The customer\u2019s finance approval to pay', 'Last, sometimes needs a budget cycle']])}
<h3>The paperwork has its own clock</h3>
<p>A framework agreement, a data agreement, a security review, an order number. Each of these takes weeks, and they do not run while you are sitting there waiting. Ask for the slowest one on the first day. And find out in which month the budgets are decided, because an order number that is missing in December often does not come before February.</p>
{steps('What to build while the paper moves', [
    '<b>Scoping</b>: finish discovery, the system map and the business case. None of it needs signed paper.',
    '<b>Data flow diagram</b>: send legal and security a clear picture of where data goes, early. It speeds up the DPA and the review.',
    '<b>Synthetic prototype</b>: build the walking skeleton on made up data that looks like theirs.',
    '<b>Test set design</b>: agree the acceptance criteria and how the test set will be built.',
    '<b>Access requests</b>: prepare them so they can be filed the day the paper is signed.'])}
<p>Everything on this list can be done without a signature, with invented data. When the paper comes, you are not at the beginning but in week four.</p>
{cfg('sow.yaml', SOW_YAML, {4: 'The commercial model is part of the scope.', 16: 'Acceptance written as a number with a sample size and a confidence level.', 17: 'Who signs, the review window and deemed acceptance.', 21: 'Change control in one line, detailed in the change request form.', 22: 'Ownership agreed before anyone writes reusable code.'})}
''', kw=['customer obligations', 'RAID log', 'dependencies', 'procurement', 'MSA', 'DPA', 'purchase order'])

K.lesson('ip', 'Who owns the code written onsite', f'''
<h3>The baker&rsquo;s sourdough</h3>
<p>You order a wedding cake. The cake belongs to you. The recipe does not, and neither does the sourdough that the baker has been keeping alive since 1987. That is obvious to everybody. But if the baker had developed a new filling for you, for three days and at your expense, may it be in the shop window the week after?</p>
<p>That is the question that comes up with software almost always, and nearly always too late.</p>
{table(['Thing built during the engagement', 'Common default', 'Watch out for'], [
    ['The vendor\u2019s platform and its improvements', 'Vendor keeps it', 'Customer asking for exclusive features'],
    ['A connector to a common system, such as a well known CRM', 'Vendor keeps it, customer gets a licence to use it', 'Built only on paid time with no clause'],
    ['Configuration and code written only for this customer', 'Customer owns it or gets a full licence', 'It mixes vendor code inside'],
    ['Prompts and agent instructions written for this customer', 'Decide explicitly, often the customer', 'They may hold the customer\u2019s know how'],
    ['Evaluation and test sets built from the customer\u2019s data', 'Customer owns them', 'Reusing them elsewhere breaks confidentiality'],
    ['The customer\u2019s data and outputs', 'Customer owns them', 'Any use for model training needs explicit permission']])}
<h3>The parts people forget</h3>
<p>With code people think of it. With prompts hardly ever. Yet they often contain the customer&rsquo;s knowledge: which cases go to a specialist, from which sum somebody has to look twice. The same goes for the test cases, for which somebody at the customer spent four days marking what is right.</p>
<p>And a connector to a well known program that you wrote at this customer would be useful for the next ten. If nobody has agreed anything, you may not take it with you, or you do it and have a problem.</p>
{tmpl('ownership clause, plain words for discussion with legal', """Ownership (plain words, for legal to turn into contract language)
1. Vendor background IP: the platform, tools and reusable connectors the vendor had or builds for its product
   stay with the vendor. The customer gets a licence to use them for this deployment.
2. Customer deliverables: configuration, code and prompts written only for the customer belong to the customer.
3. Test sets and data: the customer's data, outputs and evaluation sets belong to the customer and are not used
   by the vendor elsewhere without written permission.
4. Feedback: the vendor may use general lessons, without customer data, to improve its product.""")}
{note('This chapter describes common practice so you can ask the right questions. It is not legal advice. Contract words come from the two legal teams. Raise ownership before writing anything reusable, because changing it later is hard.', 'warn')}
<h3>Talk about it when it does not hurt yet</h3>
<p>On the first day this is a conversation of twenty minutes between two friendly people. In the ninth month, when the thing is successful, it is a matter for lawyers. Nothing about the question has changed, only what it is worth.</p>
{see('fde', 'fd-reuse', 'Build vs custom: what to productise and what to throw away', 'The ownership split decides what can become product later.')}
{see('manual-testing', 'test-plan', 'Writing a test plan', 'Acceptance tests in the SOW grow into a full test plan.')}
<h3>What the paper costs and what it saves</h3>
<p>A careful scope takes two people a week, so about 8,000 euros. Suppose a project costs 120,000, and without a written fence it grows by a third, as many do. That is 40,000, and nobody approved it. If the paper prevents only half of that, it has paid for itself two and a half times.</p>
<p>And in the other half of cases it brings something that does not appear in any table: people who are still talking to each other at the end.</p>
<h3>A second example: the organ of Olomouc</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a church in Olomouc in Moravia there is an old organ with 2,311 pipes. The parish wanted to have it restored, and for this the condition of each pipe had to be recorded: photo, length, material, damage. A company from Brno offered software with which a camera would recognise the damage. Radka Vymazalová wrote the scope.</p>
<p>The first draft had one sentence. &ldquo;The system records the condition of the organ.&rdquo; The parish priest was happy to sign. Radka did not let him. She sat with him and the organ builder for an evening and asked what was not included. It took a while until somebody said something. Then it came: the wooden pipes? The bellows? The case with the angels? The sound? The list &ldquo;out of scope&rdquo; had nine lines at the end, and with the angels the priest had to swallow.</p>
<p>For the acceptance the organ builder wanted &ldquo;correct&rdquo;. She asked how often he himself would recognise a crack in a photo. He thought about it honestly and said nine times out of ten. They agreed: for 400 pipes that he judges by hand beforehand, the lower limit must be at least 85 percent.</p>
<p>For the time they each wrote down three numbers. Building the scaffold: best 3 days, likely 5, worst 20. Why 20? Because in the church a wedding could come in between, said the priest, and in May there is one every Saturday. Expected were then 7.2 days, and the whole chain went from 31 days added up to 44 in nine out of ten cases. They wrote 44 into the paper. The priest had promised the bishop 30. He called him that evening.</p>
<p>Then the wishes came. In the second week the choir asked if the software could also scan the old sheet music. In the third a man from the town asked whether the photos could go on the internet. In the fourth the organ builder himself wanted the bellows to be included after all.</p>
<p>The music was outside the fence. Radka gave the choir the name of a library in Prague that does such things for free. For the internet she wrote a change request, 4 days. The parish council decided against it. For the bellows also 6 days, and in exchange the list of wooden parts was dropped. The organ builder signed it on the lid of the organ bench.</p>
<p>It was finished on day 41. There had been two weddings. 363 of the 400 pipes had been judged correctly, 90.8 percent, with a lower limit of 87.5. The priest signed on the same day. And the photos belonged to the parish, as it said in point 3. The part of the program that finds cracks in tin belonged to the company, which has used it in eleven more churches since then.</p>
<p>The angels were restored a year later. This had its own paper.</p>
<h3>A wrong belief: with a good relationship you don&rsquo;t need all this</h3>
<p>&ldquo;We trust each other, we don&rsquo;t need to write everything down.&rdquo; It sounds nice. And at the beginning it is always true.</p>
<p>But you do not write it down because you distrust the other person. You write it down because in week seven neither of you will remember what you said in week one, and since each of you will remember it in the way that suits them best. Not out of malice, that is just what memories are like. Besides, in week seven a different person may be sitting there who was not there at all.</p>
<p>Good relationships do not break because of a paper. They break on &ldquo;But I thought that was included&rdquo;.</p>
''', kw=['IP ownership', 'background IP', 'licence', 'prompts ownership', 'connectors', 'evaluation sets'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>Write down what is included, and with just as much care what is not. New wishes are allowed, but with days next to them and a suggestion for what could drop out instead. &ldquo;Finished&rdquo; is a number, with the number of cases and a name of somebody who signs. Give a range and promise the cautious end. Know who pays for surprises. What you need from the customer has a date. And clarify who owns what as long as it is not worth anything yet.</p>
<p>Something for today: estimate three things that you will do tomorrow, with the best, the likely and the worst time. Work out the expected value with the rule, and in the evening write beside it how long they really took.</p>
{recap([
    '<b>SOW</b>: outcome, in and out of scope, milestones, acceptance, obligations, estimates, pricing, change control, IP and RAID.',
    '<b>Fence</b>: inside you do, serves the outcome becomes a change request with days and cost, outside you decline kindly.',
    '<b>Acceptance</b>: Given, When, Then with numbers. For AI, a threshold with a sample size and confidence level.',
    '<b>Sign off</b>: one signer, a review window and deemed acceptance after it.',
    '<b>Estimates</b>: PERT per task, the critical path, then P50 and P90 from a Monte Carlo run.',
    '<b>Money</b>: time and materials, fixed fee, milestones, outcome based or credits decide who pays for surprises.',
    '<b>Paper</b>: obligations with dates, procurement in parallel, and ownership agreed before reusable code.'],
    'Prototype, build and prove 3.1: rapid prototyping on customer data.')}
{ladder(
    '<p>Write down what you will build, by when, and how you will both know it is done.</p>',
    '<p>Write a SOW with in and out of scope, milestones and Given When Then acceptance tests.</p>',
    '<p>Estimate with PERT and Monte Carlo, run change control and set probabilistic acceptance for AI.</p>',
    '<p>Shape commercial models, IP terms and procurement plans across accounts, and protect margin without losing trust.</p>')}
{grow('Write in and out of scope lists for a school project.', 'Write a SOW skeleton and a change request with impact analysis.', 'Negotiate a SOW with pricing, acceptance thresholds, deemed acceptance and IP terms.')}
{lab('Write the SOW for your use case', 'Take the use case from the previous chapters. Fill sow.yaml with the outcome, scope lists, three milestones with acceptance tests, customer obligations and an ownership split. Estimate five tasks with three points and run the PERT program for P50 and P90. Then invent three new requests and sort them with the scope fence animation.')}
{files('Two tasks: compute a PERT expected value, and decide if an AI feature has passed its acceptance threshold.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is a statement of work?', ['A job advert', 'The signed document of what will be delivered, how it is tested, the plan, price and change rules', 'A status email', 'A code review'], 1, 'The agreed paper.', 'It turns discovery into a signed scope.')
K.quiz('e', 'A request serves the outcome but was never in scope. What is it?', ['Free work', 'A change request with days, cost and what moves', 'Ignored', 'Out of scope forever'], 1, 'Write it down.', 'Change requests keep the date honest.')
K.quiz('e', 'What is the PERT expected value for best 2, likely 4 and worst 12?', ['4', '5', '6', '12'], 1, '(2 + 16 + 12) / 6.', '30 / 6 = 5 days.')
K.quiz('m', 'What does deemed acceptance mean?', ['The vendor signs for the customer', 'If no written rejection arrives in the review window, the milestone counts as accepted', 'Acceptance is optional', 'The customer can reject forever'], 1, 'Silence after a window.', 'It stops milestones sitting unsigned for months.')
K.quiz('m', 'Under a fixed fee, who pays for 10 extra days of unapproved scope?', ['The customer', 'The vendor, out of its margin', 'Nobody', 'The FDE personally'], 1, 'Price is fixed.', 'That is why change control matters most in fixed fee work.')
K.quiz('m', 'Why give P50 and P90 instead of one date?', ['It sounds clever', 'One date hides the risk. Ranges show how likely each date is', 'Sponsors prefer it', 'P90 is always shorter'], 1, 'Confidence levels.', 'Commit to P90, aim the team at P50.')
K.quiz('m', 'An HR manager asks you for a holiday tracker during a claims engagement. Best answer?', ['Build it quietly', 'Decline kindly, note it for the account lead and point to other options', 'Refuse rudely', 'Ask the sponsor to fire them'], 1, 'Outside the fence.', 'Say no to the task, yes to the person.')
K.quiz('h', 'An AI feature is 92 percent right on 50 cases. The SOW target is a 95 percent lower bound of at least 88 percent. Passed?', ['Yes, 92 is above 88', 'Not proven: with 50 cases the interval is too wide', 'Yes, always', 'No, it failed'], 1, 'Sample size.', 'The Wilson lower bound for 46 of 50 is about 81 percent.')
K.quiz('h', 'The customer grants data access two weeks late. What does a good SOW say happens?', ['The vendor absorbs it', 'Every later date moves by two weeks, recorded in writing', 'The project is cancelled', 'Nothing'], 1, 'Customer obligations.', 'A dependency clause protects the plan.')
K.quiz('h', 'Who should own a connector to a common CRM built during an engagement, by common practice?', ['Always the customer', 'Usually the vendor, with a licence for the customer, agreed in the SOW', 'Nobody', 'The FDE'], 1, 'Background IP.', 'Agree it before writing reusable parts.')
K.quiz('h', 'Legal review of the MSA will take weeks. What do you do meanwhile?', ['Wait', 'Finish scoping, send a data flow diagram, build on synthetic data and design the test set', 'Start on production data', 'Go home'], 1, 'Work that needs no paper.', 'Plan the paper path and fill it with useful work.')
K.quiz('x', 'Interview: the customer keeps adding small requests and the date is slipping. What do you do?', ['Work weekends', 'Log each request, sort it against the signed outcome, turn real ones into change requests with days and cost, show the sponsor the effect on the P90 date and let them choose', 'Say yes to keep them happy', 'Stop talking to them'], 1, 'Visible trade offs.', 'Interviewers want change control and a sponsor decision, not heroics.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A task is best 2, likely 4 and worst 12 days. What is the PERT expected value?', '5', 'Best plus four times likely plus worst, over six.', ['4 &times; 4 = 16.', '2 + 16 + 12 = 30.', eq('30 / 6 = 5 days')], check=5)
K.calc('e', 'A task is best 4 and worst 16 days. What is its PERT spread?', '2', 'Worst minus best, over six.', ['16 &minus; 4 = 12.', '12 / 6.', eq('2 days')], check=2)
K.calc('m', 'A change request needs 8 FDE days at a day rate of 1,200. What does it cost?', '9600', 'Days times rate.', ['Days: 8.', 'Rate: 1,200.', eq('8 &times; 1,200 = 9,600')], check=9600)
K.calc('m', 'A milestone is delivered on day 40. The review window is 10 days with deemed acceptance after it. If no rejection arrives, on which day is it accepted?', '50', 'Add the window.', ['Delivered: day 40.', 'Window: 10 days.', eq('40 + 10 = day 50')], check=50)
K.calc('m', 'Path A to B to C has expected days 5, 7 and 4. Path A to D to C has 5, 3 and 4. How long is the critical path?', '16', 'Take the longer chain.', ['A, B, C: 5 + 7 + 4 = 16.', 'A, D, C: 5 + 3 + 4 = 12.', eq('16 days')], check=16)
K.calc('h', 'An AI feature gets 184 of 200 test cases right. Using the normal approximation, what is the lower bound of the 95 percent interval, in percent to one decimal?', '88.2', 'p minus 1.96 times the standard error.', ['p = 184 / 200 = 0.92.', 'Standard error = square root of 0.92 &times; 0.08 / 200 = 0.0192.', eq('0.92 &minus; 1.96 &times; 0.0192 = 0.882, so 88.2 percent')], check=88.2, tol=0.1)
K.calc('h', 'A fixed fee of 60,000 covers a plan of 40 days. Each day costs the vendor 1,200. After 5 days of unpriced scope creep, what margin is left?', '6000', 'Fee minus cost of all days.', ['Days worked: 40 + 5 = 45.', 'Cost: 45 &times; 1,200 = 54,000.', eq('60,000 &minus; 54,000 = 6,000')], check=6000)
K.calc('h', 'The MSA takes 6 weeks. After it, the DPA takes 4 weeks and the security review 5 weeks, run at the same time. When can work on real data start?', '11', 'Serial, then the longer of the parallel steps.', ['MSA: 6 weeks.', 'Parallel steps: the longer is 5 weeks.', eq('6 + 5 = week 11')], check=11)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('pert', 'e', 'PERT expected days',
         '<p>Write <code>pert(best, likely, worst)</code> that returns the PERT expected value (best + 4 &times; likely + worst) / 6, rounded to one decimal place with <code>round(x, 1)</code>.</p>',
         '''
def pert(best, likely, worst):
    # your code here
    pass
''', [('pert(2, 4, 12)', 5.0), ('pert(3, 5, 15)', 6.3), ('pert(1, 1, 1)', 1.0), ('pert(4, 6, 12)', 6.7)],
         '''
def pert(best, likely, worst):
    return round((best + 4 * likely + worst) / 6, 1)
''', 'Weight the likely value four times, then divide by six.', '<p>One formula used the same way by every person on the team keeps estimates comparable.</p>')
K.assign('meets', 'm', 'Has the AI feature passed?',
         '<p>Write <code>meets(correct, n, target)</code>. Let p = correct / n and lower = p &minus; 1.96 &times; the square root of p &times; (1 &minus; p) / n. Return <code>"accept"</code> if lower is at least target. Otherwise return <code>"more data"</code> if p is at least target, else <code>"reject"</code>. Use <code>math.sqrt</code>.</p>',
         '''
import math

def meets(correct, n, target):
    # your code here
    pass
''', [('meets(184, 200, 0.88)', 'accept'), ('meets(180, 200, 0.88)', 'more data'), ('meets(170, 200, 0.88)', 'reject'), ('meets(920, 1000, 0.9)', 'accept'), ('meets(46, 50, 0.9)', 'more data')],
         '''
import math

def meets(correct, n, target):
    p = correct / n
    lower = p - 1.96 * math.sqrt(p * (1 - p) / n)
    if lower >= target:
        return "accept"
    if p >= target:
        return "more data"
    return "reject"
''', 'Compute p and the lower bound first, then test the three cases in order.', '<p>Writing the sample size into the rule stops a lucky small test from being signed off.</p>')

K.must('SOW', 'Outcome, in and out of scope, milestones, acceptance, customer obligations, estimates, pricing, change control, IP and RAID.')
K.must('Change requests', 'A request that serves the outcome but is not in scope gets days, cost, risk and what drops out, then a sponsor decision.')
K.must('AI acceptance', 'State the threshold with a sample size and a confidence level, freeze the test set, and agree deemed acceptance.')
K.must('Estimates', 'PERT expected = (best + 4 &times; likely + worst) / 6. Quote P50 and P90 from a Monte Carlo run.')
K.must('Commercial edge', 'The pricing model decides who pays for creep. Agree ownership of code, connectors, prompts and test sets before building.')

T = K.topic(
    slug='fd-scope', topic='fd-scope', step=(2, 'Break it down and agree it', 'fd-d2', 'Decompose a vague ask and turn it into a signed scope with acceptance tests.', 'Intermediate'),
    title='Scope, estimates and the statement of work', short='Scope and SOW', badge='2.5', minutes=60,
    lead='Turn discovery into a signed scope: SOW sections, the scope fence and change requests, Given When Then acceptance with probabilistic thresholds for AI, sign off and deemed acceptance, PERT and Monte Carlo estimates, pricing models, customer obligations and the RAID log, procurement timelines and IP ownership of code written onsite.',
    desc='statement of work, SOW, scope creep, change request, acceptance criteria, Given When Then, deemed acceptance, probabilistic acceptance, Wilson interval, PERT, Monte Carlo, P50 P90, critical path, time and materials, fixed fee, outcome based pricing, RAID log, procurement, MSA, DPA, IP ownership, FDE',
    summary='Turn discovery into a signed scope with outcome milestones, acceptance criteria, estimates, a RAID log and change control.',
    keywords=['SOW', 'change request', 'acceptance criteria', 'PERT', 'pricing models'],
    recap='<p>Fence the scope, price every change, test with numbers and sample sizes, estimate in ranges and agree money and ownership up front.</p>',
    added='2026-12-19')
