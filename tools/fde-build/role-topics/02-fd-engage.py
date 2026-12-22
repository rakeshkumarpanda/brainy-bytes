# Role and the field 1.2: the engagement life cycle. Checked against The Pragmatic Engineer on the FDE role at OpenAI
# (Colin Jarvis, 2025: scoping, validation and delivery), PostHog's FDE post, the Salesforce FDE blog post, Fortune
# on the MIT NANDA GenAI Divide report (18 August 2025), the HPCwire BigDATAwire critique of that report (4 September
# 2025), a16z, "The Palantirization of everything" (January 2026), The Pragmatic Engineer on honest demos at OpenAI
# and SC World on why procurement breaks down for AI (2025).
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, cfg, lab, story, field, tmpl, script

chapter('fd-engage')
K = Kit()

K.code('gates', r'''
# A phase gate checker: read the gate lists as JSON, compare them with what is done, report the blocking items
import json

GATES = json.loads("""{
  "scope":    ["owner and success measure agreed", "users shadowed onsite", "prototype on synthetic data"],
  "validate": ["eval set labelled by users", "pass rate meets target", "real data access approved"],
  "deliver":  ["smallest end to end unit live", "demo to users and sponsor", "rollback plan tested"],
  "handover": ["runbook written", "customer team trained", "support owner named"]
}""")

done = {
    "owner and success measure agreed", "users shadowed onsite", "prototype on synthetic data",
    "eval set labelled by users", "pass rate meets target", "real data access approved",
    "smallest end to end unit live", "demo to users and sponsor",
}

def check_gates(gates, done):
    for phase, items in gates.items():
        missing = [i for i in items if i not in done]
        if missing:
            return phase, missing
        print(f"{phase:9s} gate passed ({len(items)} of {len(items)})")
    return None, []

phase, missing = check_gates(GATES, done)
if phase:
    print(f"{phase:9s} gate BLOCKED by:")
    for item in missing:
        print("   -", item)
else:
    print("Every gate passed")
''')

K.code('climb', r'''
# Validation in miniature: users label 6 cases, we score three prompt versions of a stand in model and keep the best
CASES = [  # (customer email, the label a claims handler gave it)
    ("my car was hit in the car park", "motor"),
    ("water came through the kitchen ceiling", "home"),
    ("i broke my wrist skiing", "travel"),
    ("someone reversed into my van", "motor"),
    ("my luggage never arrived", "travel"),
    ("a storm blew tiles off our roof", "home"),
]
PROMPTS = {  # each prompt version teaches the stand in model a few more clue words
    "v1": {"car": "motor", "roof": "home"},
    "v2": {"car": "motor", "van": "motor", "luggage": "travel", "roof": "home"},
    "v3": {"car": "motor", "van": "motor", "luggage": "travel", "skiing": "travel", "ceiling": "home", "roof": "home"},
}

def fake_llm(version, text):
    found = [PROMPTS[version][w] for w in text.split() if w in PROMPTS[version]]
    return found[0] if found else "home"

best = ("", 0.0)
for version in PROMPTS:
    rate = sum(fake_llm(version, t) == label for t, label in CASES) / len(CASES)
    print(f"{version}: {rate:.0%} of the labelled cases correct")
    if rate > best[1]:
        best = (version, rate)
print(f"Keep {best[0]} at {best[1]:.0%}. Target 90%:", "met" if best[1] >= 0.9 else "not met")
''')

K.code('plan90', r'''
# Does the plan fit a 90 day sprint to production? Add up the phases in working weeks and calendar days
phases = [("Scope", 2), ("Validate", 4), ("Deliver", 5), ("Hand over", 1)]
total_weeks = 0
for name, weeks in phases:
    total_weeks += weeks
    print(f"{name:10s} {weeks} weeks, running total {total_weeks} weeks = {total_weeks * 7} days")
days = total_weeks * 7
print("Fits in 90 days" if days <= 90 else f"Over by {days - 90} days, cut scope or merge phases")
''')

K.code('accounts', r'''
# Running several accounts: split a 40 hour week by stage, and print the account plan line for each
STAGE_HOURS = {"scope": 16, "validate": 12, "deliver": 14, "value review": 4}   # a made up planning guide

accounts = [  # (account, stage, next use case candidate, renewal month)
    ("Made up insurer", "deliver", "fraud triage", "2026-09"),
    ("Made up hospital", "scope", "discharge letters", "2027-01"),
    ("Made up retailer", "value review", "stock forecasts", "2026-06"),
]

want = {name: STAGE_HOURS[stage] for name, stage, _, _ in accounts}
total = sum(want.values())
scale = min(1.0, 40 / total)     # never plan more than 40 hours
for name, stage, nxt, renew in accounts:
    hours = round(want[name] * scale, 1)
    print(f"{name:17s} {stage:12s} {hours:5.1f} h  next: {nxt:17s} renewal {renew}")
print(f"Asked for {total} hours, planned {min(total, 40)}" + ("" if total <= 40 else ", so every account was scaled down"))
''')

GATES_TS = '''// A phase gate checker: the first phase with a missing item blocks the engagement
const gates: Record<string, string[]> = {
  scope: ["owner agreed", "users shadowed", "prototype on synthetic data"],
  validate: ["eval set labelled", "pass rate meets target", "data access approved"],
  deliver: ["smallest unit live", "demo given", "rollback tested"],
};
const done = new Set(["owner agreed", "users shadowed", "prototype on synthetic data", "eval set labelled", "data access approved"]);

function blocking(): string[] {
  for (const [phase, items] of Object.entries(gates)) {
    const missing = items.filter((i) => !done.has(i));
    if (missing.length > 0) {
      return [phase, ...missing];
    }
    console.log(`${phase}: gate passed`);
  }
  return [];
}

const result = blocking();
console.log(result.length ? `Blocked in ${result[0]} by: ${result.slice(1).join(", ")}` : "Every gate passed");'''

GATES_JSON = '''{
  "engagement": "Claims triage at a made up insurer",
  "success_measure": "Median time to first read falls from 9 days to 1 day",
  "gates": {
    "scope": ["owner and success measure agreed", "users shadowed onsite", "prototype on synthetic data"],
    "validate": ["eval set labelled by users", "pass rate meets target", "real data access approved"],
    "deliver": ["smallest end to end unit live", "demo to users and sponsor", "rollback plan tested"],
    "handover": ["runbook written", "customer team trained", "support owner named"],
    "generalise": ["field note sent to product", "reusable part named", "throwaway code marked"]
  },
  "target_pass_rate": 0.9
}'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('shape', 'The shape of an engagement', f'''
{talk('When you build a house, you do not pour the roof before the walls. You agree the plan, lay the base, build the walls, check them, then put on the roof and hand over the keys. A customer engagement works the same way. An FDE moves a customer problem through a few phases in order: scope it, prove it can work, deliver it, hand it over, and teach the product team what was learned. Between every two phases there is a gate. A gate is a short list of things that must be true before you move on. If one item is false, you go back and fix it, which is much cheaper than finding out after the customer depends on your work.')}
{wwh('An engagement is the whole piece of work an FDE does with one customer, from the first meeting to the moment the customer runs the system alone. It moves through phases, and each phase ends at a gate with written exit criteria.',
     'Without gates, teams skip the boring checks. A demo looks great, so it goes live without evals, a rollback plan or a support owner, and it fails in front of real users.',
     'Write each gate as a few yes or no items. Check them at the end of each phase. Move on only when all are true, and when one fails, go back with the reason.')}
{table(['Phase', 'Question it answers', 'Typical length', 'Gate items (examples)'], [
    ['Scope', 'Which problem, for whom, and how will we know it worked', 'Days to 2 weeks', 'Owner and success measure agreed, users shadowed, prototype on synthetic data'],
    ['Validate', 'Does it work well enough on real cases', '2 to 6 weeks', 'Eval set labelled by users, pass rate meets target, real data access approved'],
    ['Deliver', 'Can real users rely on it', '4 to 8 weeks', 'Smallest end to end unit live, demo to sponsor, rollback plan tested'],
    ['Hand over', 'Can the customer run it without us', '1 to 2 weeks', 'Runbook written, team trained, support owner named'],
    ['Generalise', 'What should the product learn', 'Ongoing', 'Field note sent, reusable part named, throwaway code marked']])}
{note('The lengths are a made up guide for a mid sized engagement. Real engagements vary a lot, and the gates matter more than the weeks.', 'tip')}
{viz('fdengphase')}
''', kw=['engagement', 'phase', 'gate', 'exit criteria', 'life cycle', 'pilot'])

K.lesson('scoping', 'Scoping: days onsite and a prototype on synthetic data', f'''
{talk('Scoping is the first phase. The goal is to choose one problem small enough to solve and important enough to matter. At OpenAI, the FDE team starts by spending days onsite with the customer, mapping how the work is really done, and building a first prototype on synthetic data, which means made up data shaped like the real thing. You use synthetic data because real data access often takes weeks to approve, and you do not want to wait to learn whether the idea even makes sense. By the end of scoping you can say who owns the problem, how success will be measured, and what the smallest useful version looks like.')}
{story('OpenAI\u2019s three phase FDE playbook', '2025', '<p>Colin Jarvis, who leads OpenAI\u2019s FDE team, described three phases. Scoping means days onsite, mapping processes and a prototype on synthetic data. Validation means building evals from labels that users give, hill climbing on them, and reporting against the customer\u2019s objectives. Delivery means shipping the smallest end to end unit and showing demos.</p>', 'https://newsletter.pragmaticengineer.com/i/170794709/3-the-fde-role-at-openai')}
{steps('A scoping week, day by day', [
    '<b>Day 1</b>: kickoff with the sponsor. Write down the problem in their words and the number they want to move.',
    '<b>Day 2</b>: sit with three users doing the real work. Time each step and note where they wait.',
    '<b>Day 3</b>: list the systems and data involved, and file every access request today.',
    '<b>Day 4</b>: build a rough prototype on synthetic data that shows the end to end flow.',
    '<b>Day 5</b>: show it to users and the sponsor, agree the success measure and the gate for validation.'])}
{tmpl('Scoping one pager', """Problem (in the customer\u2019s words):
Owner at the customer:            Sponsor:
Users we shadowed (names, roles):
Success measure (number, today, target, date):
Smallest end to end unit:
Data needed and access status:
Out of scope:
Gate to enter validation (all must be true):
  [ ] owner and success measure agreed
  [ ] users shadowed onsite
  [ ] prototype runs on synthetic data""")}
{versus('Free proof of concept or paid pilot', ['', 'Free proof of concept', 'Paid pilot'], [
    ['Customer commitment', 'Low, nothing to lose by walking away', 'Budget, an owner and staff time are on the line'],
    ['Data and access', 'Often synthetic or a small copy', 'Real data access is part of the deal'],
    ['Ends with', 'A nice demo and a vague maybe', 'A yes or no against conversion criteria written up front'],
    ['Conversion criteria', 'Rarely written', 'Written before the pilot starts: metric, threshold, date and who signs'],
    ['Risk for the vendor', 'Many free pilots that never convert', 'Fewer pilots, each with a real buyer']],
    'Prefer a paid pilot with written conversion criteria. If it must be free, still write the criteria and the date.')}
{tmpl('Pilot conversion criteria (agreed before kickoff)', """Pilot: claims triage, made up insurer          Dates: 3 March to 25 April
Converts to a production contract when ALL are true by 25 April:
  1. Median time to first read under 1 day on live claims for 2 weeks
  2. Eval pass rate of at least 90 percent on 300 cases labelled by claims handlers
  3. Security review passed and data processing agreement signed
  4. Claims director (signer) confirms in writing
If not met: a review call on 28 April to decide stop, extend once, or change scope""")}
{field('the paper path while you scope', [
    ['Legal is still redlining the master agreement and the data processing agreement', 'Send legal a one page data flow diagram early, and build on synthetic data meanwhile'],
    ['Procurement runs on a quarterly cycle and the order form slips', 'Ask on day one who signs, by when, and what review comes next, then plan work that needs no signed paper'],
    ['A new AI vendor triggers an extra risk review', 'Ask for the questionnaire in week one and route it to your security team, never improvise an answer'],
    ['The sponsor wants to start before anything is signed', 'Do discovery and a synthetic prototype only, no customer data until the paper allows it']])}
{see('fde', 'fd-scope', 'Scope, estimates and the statement of work', 'The Discovery and scoping part turns this one pager into a signed scope with acceptance tests.')}
''', kw=['scoping', 'synthetic data', 'kickoff', 'success measure', 'sponsor', 'one pager'])

K.lesson('validate', 'Validation: evals from user labels', f'''
{talk('A demo that works on five hand picked examples proves very little. Validation is the phase where you find out whether your system works on the real mix of cases. You ask the people who do the job today to label a set of real examples with the right answer. That labelled set becomes your eval set, a test the system takes again and again. Then you hill climb: change one thing, such as the prompt or the retrieval, run the evals, and keep the change only if the score goes up. When the score reaches the target the customer agreed, the validation gate can pass.')}
{run('climb')}
{versus('A demo and a validation', ['', 'Demo', 'Validation'], [
    ['Examples', 'A few, chosen by the builder', 'Many, labelled by real users'],
    ['Question it answers', 'Can it work at all', 'How often does it work, and where does it fail'],
    ['Result', 'Excitement', 'A pass rate against an agreed target'],
    ['Who signs it off', 'Nobody formally', 'The customer owner, against the gate']],
    'Show demos often, but move to delivery only on a validation result.')}
{story('A voice model that was not good enough yet', '2025', '<p>An OpenAI customer wanted voice AI for its call centre. The FDE team\u2019s evals showed the voice model was not good enough for the job. The FDEs took the data back to OpenAI\u2019s research team, the model improved, and the customer became the first to deploy it. The fix also improved the Realtime API for every other customer.</p>', 'https://newsletter.pragmaticengineer.com/i/170794709/3-the-fde-role-at-openai')}
{see('genai', 'ga-llmops', 'LLMOps', 'How eval sets, prompt versions and regression runs are managed in production.')}
{see('fde', 'fd-evals', 'Evals as acceptance tests', 'The Build and prove part shows how to turn this eval set into a suite the customer signs off.')}
''', kw=['validation', 'evals', 'labels', 'hill climbing', 'pass rate', 'target'])

K.lesson('deliver', 'Delivery: the smallest end to end unit', f'''
{talk('Delivery means real users rely on your system for real work. The trick is to start with the smallest end to end unit. End to end means it goes all the way from the input to the result a user sees, through every real system on the way. Smallest means it handles one slice, such as one type of claim or one team, not everything at once. A thin slice that really runs teaches you about logins, data quirks and support in a week. A wide system that is half built teaches you nothing until the very end.')}
{versus('Pilot and production', ['', 'Pilot', 'Production'], [
    ['Users', 'A friendly few', 'Everyone in scope'],
    ['Data', 'Often a copy or a sample', 'Live data, with access rules'],
    ['Failure', 'An email to the FDE', 'An on call owner, a runbook and a rollback'],
    ['Measured by', 'Feedback', 'The agreed success measure'],
    ['Who runs it', 'The FDE', 'The customer team, with support']])}
{run('gates')}
{cfg('engagement-gates.json', GATES_JSON, {2: 'A plain name so anyone can find the file.', 3: 'The number the sponsor cares about, with today and the target.', 5: 'Each phase lists its gate items as short yes or no checks.', 11: 'The validation gate compares the eval pass rate with this target.'}, 'json')}
{ts('gate_check.ts', GATES_TS, {2: 'Gate items per phase, in order.', 7: 'What is true today. Rollback is not tested and the pass rate is short.', 10: 'Walk the phases in order and stop at the first gap.', 13: 'Return the phase and every missing item, so the report is useful.', 21: 'This run prints Blocked in validate by: pass rate meets target.'})}
''', kw=['delivery', 'smallest end to end unit', 'thin slice', 'pilot', 'production', 'rollback'])

K.lesson('autonomy', 'Graduated autonomy: advise, propose, act', f'''
{talk('Think of a new driver. First they sit beside an instructor who does the driving. Then they drive with the instructor ready to brake. Only after passing a test do they drive alone. An AI system at a customer should climb the same way. First it advises: it shows a suggestion and a person does the work. Then it proposes: it drafts the change, and a person approves each one. Then it acts in a sandbox on a copy of the data. Only when the evals are strong and the harm of a mistake is low does it act live. Two things decide the rung: how well it scores on the evals, and how bad a wrong action would be.')}
{viz('fdengladder')}
{table(['Rung', 'What the system does', 'What a person does', 'Example'], [
    ['Advise', 'Suggests an answer or a next step', 'Does the work, may ignore the advice', 'Suggest a reply to a customer email'],
    ['Propose', 'Drafts the change', 'Approves or rejects each draft', 'Open a pull request, draft a refund'],
    ['Act in a sandbox', 'Acts on a copy or a test system', 'Reviews the batch before it is copied over', 'Clean 10,000 records in a staging table'],
    ['Act live', 'Acts on real systems', 'Watches logs and alerts, can switch it off', 'Tag every new ticket as it arrives']])}
{note('The pass rate thresholds in the animation (70, 85, 95 and 99 percent) are an example policy for this course. Agree real thresholds with the customer for each task, and write them into the scope.', 'warn')}
{see('agents', 'ag-hitl', 'Human in the loop', 'Approval steps, interrupts and review queues for agents, in depth.')}
''', kw=['graduated autonomy', 'advise', 'propose', 'act', 'human in the loop', 'harm', 'sandbox'])

K.lesson('stall', 'Why pilots stall', f'''
{talk('Many AI pilots never reach production. They impress people in a meeting, then sit unused. The usual reasons are plain ones. Nobody owned the result at the customer. The success measure was never written down. The pilot ran on a copy of the data and never got access to the live systems. Or the tool did not fit into the way people actually work, so they went back to the old way. Phase gates exist to catch each of these early, while they are still cheap to fix.')}
{story('The GenAI Divide report', 'August 2025', '<p>MIT\u2019s NANDA project drew on 150 interviews, 350 surveys and 300 public deployments. It reported that about 5 percent of generative AI pilots reached fast revenue gains. The main problem was a learning and integration gap, not model quality. Solutions bought from or built with partners succeeded about 67 percent of the time, internal builds about a third as often.</p>', 'https://fortune.com/2025/08/18/mit-report-95-percent-generative-ai-pilots-at-companies-failing-cfo/')}
{note('The report is contested. HPCwire\u2019s BigDATAwire noted in September 2025 that the 95 percent figure came with little explanation of how it was calculated, and that pilots with real but modest benefits were counted as failures. Use it as a warning sign, not a precise number.', 'warn')}
{table(['Why the pilot stalls', 'The gate item that catches it'], [
    ['No owner at the customer', 'Scope: owner and success measure agreed'],
    ['Nobody knows if it worked', 'Scope: a number, today\u2019s value, a target and a date'],
    ['It only ever ran on a copy', 'Validate: real data access approved'],
    ['Good demo, unknown accuracy', 'Validate: eval set labelled by users, pass rate meets target'],
    ['Users drift back to the old way', 'Deliver: smallest end to end unit live in their real workflow'],
    ['It breaks after the FDE leaves', 'Hand over: runbook, training and a named support owner']])}
{deep('Expectation inflation after the demo', '<p>Executives who saw a slick demo, or read about AI in the news, often expect full automation within weeks. The gap between that hope and a careful rollout can sink a pilot that is working. Three habits help. Demo the limits as well as the wins, including two or three cases the system gets wrong. Agree graduated autonomy up front, so starting at advise or propose is the plan and not a disappointment. And report the eval numbers every week, so the sponsor’s picture follows the data instead of the demo. The Pragmatic Engineer describes OpenAI’s FDEs showing customers honest results, including where the model was not yet good enough.</p>')}
{run('plan90')}
{deep('Ninety day sprints and a few customers', '<p>a16z\u2019s January 2026 essay on companies copying Palantir\u2019s model suggests guardrails for the vendor: sprints of about 90 days to production, and focus on 3 to 5 customers at a time. A fixed horizon forces a thin first slice, and a short customer list stops FDEs from being spread across too many accounts.</p>')}
''', kw=['pilot purgatory', 'MIT NANDA', 'stalled pilot', '90 day sprint', 'integration gap', 'success measure'])

K.lesson('expand', 'Close, review value, land and expand', f'''
{talk('An engagement is not finished when the system goes live. It is finished when the customer can run it without you, and when your product team has learned something for the next customer. Handing over means a runbook, training and a named person who owns support. Generalising means writing a short field note: what broke, what you built by hand, and which part should become a product feature. Done well, this also grows the account. A customer who sees one problem solved properly usually asks for the next one. People call this land and expand: land one small win, then expand to more teams and more problems.')}
{story('A second agent after a week of fixes', '2025', '<p>Salesforce describes a reservation platform whose first AI agent struggled because of data problems. The FDE pod fixed the data issues within a week, and the customer went on to launch a second agent. Feedback from FDEs like these also led Salesforce to build Agentforce Observability into the product.</p>', 'https://www.salesforce.com/blog/forward-deployed-engineer/')}
{field('the last two weeks', [
    ['The customer team has never run the system alone', 'Spend a week where they drive and you only watch, then fix the runbook gaps you saw'],
    ['Support is assumed to be the vendor forever', 'Name a customer owner and agree what reaches the vendor and how'],
    ['Three scripts you wrote by hand keep the system alive', 'Mark which to productise and which to delete, in the field note'],
    ['The sponsor asks for a second use case', 'Write it down and scope it as a new engagement with its own gates']])}
{script('Closing call with the sponsor', [
    ['FDE', 'Claims now get a first read in under a day, against nine days in March. Your team ran it alone for the last five days.'],
    ['Sponsor', 'Good. Who do my people call when something looks wrong?'],
    ['FDE', 'Priya on your platform team owns it. The runbook covers the six cases we saw. Anything else comes to our support queue.'],
    ['Sponsor', 'The fraud team wants something like this.'],
    ['FDE', 'Then we start with a scoping week for fraud, with its own owner and success measure.']])}
{table(['Exit criterion for the engagement (not the code)', 'Who confirms it'], [
    ['The success measure met its target for an agreed period', 'Customer owner, in writing'],
    ['The customer team ran the system alone for at least a week', 'Customer platform lead'],
    ['Open issues are listed, each with an owner on the customer side', 'FDE and customer owner'],
    ['Support path agreed: what reaches the vendor and how', 'Account team'],
    ['Close-out note sent: results, decisions, what is left, next candidates', 'FDE, copied to the sponsor']])}
{steps('Value reviews after launch', [
    '<b>Day 30</b>: usage and the success measure against the baseline. Fix the top friction users report.',
    '<b>Day 60</b>: the same numbers, plus cost per task and any drift in quality. Agree what to widen next.',
    '<b>Day 90</b>: a short value report in the sponsor’s own numbers, usually at a quarterly business review or steering committee. This is what the renewal will rest on.'])}
{tmpl('Account plan on one page', """Account: made up insurer              Sponsor: claims director        Renewal: September
Live use case:       claims triage, 120 handlers, first read under 1 day
Value so far:        9 days to 1 day median, about 400 handler hours a month saved
Next candidates:     1. fraud triage (owner: fraud lead)  2. broker email replies  3. policy search
Risks:               champion moves to a new role in June, model version retires in Q3
People:              champion, economic buyer, IT security lead, procurement contact
Next 30 days:        day 60 review, scoping week for fraud, second champion in operations""")}
{run('accounts')}
{note('Many FDEs run 2 to 4 accounts at once. Give each a fixed block of the week by its stage, keep one running note per account, and say early when the total asks for more than 40 hours.', 'tip')}
{see('genai', 'ga-cases', 'Generative AI case studies', 'Real deployments told end to end, useful for seeing how engagements grow.')}
{see('fde', 'fd-handover', 'Handover, training and adoption', 'The Hand over and grow part covers runbooks, training and adoption in depth.')}
''', kw=['handover', 'generalise', 'field note', 'land and expand', 'runbook', 'support owner'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Phases</b>: scope, validate, deliver, hand over, generalise. Each ends at a gate of yes or no items.',
    '<b>Scoping</b>: days onsite, a success measure with a number, a prototype on synthetic data.',
    '<b>Validation</b>: an eval set labelled by users, hill climbing, a pass rate against an agreed target.',
    '<b>Delivery</b>: the smallest end to end unit first, with a rollback plan and a demo.',
    '<b>Autonomy</b>: advise, propose, sandbox, live. The safe rung is the lower of what evals earn and what harm allows.',
    '<b>Stalls</b>: no owner, no measure, no real data, no fit with work, inflated expectations. Gates and honest demos catch them early.',
    '<b>Close</b>: paid pilots with conversion criteria, a formal close, value reviews at 30, 60 and 90 days, and an account plan for what comes next.'],
    'Role and the field 1.3: onsite work, travel and acting under ambiguity.')}
{ladder(
    '<p>Do the work in order and check a short list before each next step.</p>',
    '<p>Run a scoping week, write the gates, and build an eval set from user labels.</p>',
    '<p>Choose the smallest end to end unit, set autonomy by evals and harm, and hand over with a named owner.</p>',
    '<p>Run several engagements on 90 day horizons and turn their field notes into product features.</p>')}
{grow('Name the five phases and one gate item for each.', 'Run a validation with a labelled eval set and a target.', 'Lead an engagement from scoping to land and expand.')}
{lab('Write the gates for a real problem', 'Pick a slow process you know, at school, at work or at home. Write one success measure with today\u2019s value and a target. Then write three gate items for each of the five phases and run them through the gate checker program in this chapter.')}
{files('Two tasks: report the gate that blocks an engagement, and find the highest safe autonomy rung.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is a phase gate?', ['A firewall rule', 'A short list of items that must all be true before the next phase', 'A meeting with sales', 'A type of eval model'], 1, 'Yes or no items.', 'Move on only when every item is true.')
K.quiz('e', 'Which phase comes first?', ['Delivery', 'Hand over', 'Scoping', 'Generalise'], 2, 'Choose the problem first.', 'Scope, validate, deliver, hand over, generalise.')
K.quiz('e', 'Why prototype on synthetic data during scoping?', ['It is more accurate', 'Real data access can take weeks, and you can test the idea meanwhile', 'Customers forbid prototypes', 'It is required by law'], 1, 'Waiting is expensive.', 'Learn early, then switch to real data when access is approved.')
K.quiz('m', 'What makes an eval set useful for validation?', ['Examples the builder picked', 'Real cases labelled with the right answer by the people who do the job', 'Only easy cases', 'Random internet text'], 1, 'Who labels it.', 'User labels make the score mean something to the customer.')
K.quiz('m', 'What does hill climbing mean here?', ['Change one thing, rerun the evals, keep it only if the score rises', 'Add every feature at once', 'Ask for more budget', 'Travel to a new site'], 0, 'One change at a time.', 'Each kept change must improve the pass rate.')
K.quiz('m', 'What is the smallest end to end unit?', ['A full system for every team', 'A thin slice that runs from input to result through every real system', 'A slide deck', 'A unit test'], 1, 'Thin but complete.', 'It finds real integration problems early.')
K.quiz('m', 'Evals earn the sandbox rung, but harm is high and caps the system at propose. Which rung is safe?', ['Act live', 'Act in a sandbox', 'Propose', 'None'], 2, 'Take the lower one.', 'The safe rung is the lower of what evals earn and what harm allows.')
K.quiz('h', 'Which gate item would have caught a pilot that only ever ran on a copy of the data?', ['Runbook written', 'Real data access approved', 'Demo given', 'Field note sent'], 1, 'Validation.', 'Copies hide the access and data quality problems of live systems.')
K.quiz('h', 'How should you present the MIT NANDA 5 percent figure?', ['As settled fact', 'As a contested study with a warning sign, noting critics of its method', 'As a lie', 'Never mention it'], 1, 'Be honest about method.', 'Critics said the calculation was unclear and modest gains counted as failures.')
K.quiz('h', 'The sponsor asks for a second use case during handover. What is the best move?', ['Add it to the current scope quietly', 'Write it down and scope it as a new engagement with its own gates', 'Refuse', 'Promise it by Friday'], 1, 'Land and expand.', 'New work gets its own owner, measure and gates.')
K.quiz('e', 'What makes a paid pilot easier to convert than a free proof of concept?', ['It has a longer demo', 'Conversion criteria, an owner and a budget are agreed before it starts', 'It uses more tokens', 'It needs no security review'], 1, 'Commitment up front.', 'Write the metric, threshold, date and signer before kickoff.')
K.quiz('m', 'When does an engagement formally close?', ['When the code compiles', 'When exit criteria are met: the measure held its target, the customer ran it alone and a close-out note was sent', 'When the FDE flies home', 'When the invoice is paid'], 1, 'Done means the engagement, not the code.', 'Exit criteria are agreed and confirmed in writing.')
K.quiz('m', 'An executive expects full automation in four weeks after a slick demo. Best move?', ['Agree to keep them happy', 'Show the failing cases and eval numbers, and agree graduated autonomy as the plan', 'Avoid the executive', 'Cancel the pilot'], 1, 'Reset with data.', 'Honest demos and weekly eval numbers keep expectations tied to reality.')
K.quiz('h', 'Legal is still redlining the data processing agreement. What can the FDE do meanwhile?', ['Use real data anyway', 'Scope, shadow users and prototype on synthetic data, and send legal a data flow diagram', 'Stop all work', 'Sign it yourself'], 1, 'Work that needs no paper.', 'Real data waits for the signed paper.')
K.quiz('x', 'Interview: how do you know an AI system you deployed is actually working?', ['Users said the demo looked good', 'An eval set labelled by users, a pass rate against an agreed target, and the business measure tracked in production', 'The model is the newest one', 'No errors in the logs'], 1, 'Evals plus the business number.', 'This is the core theme reported for OpenAI\u2019s FDE loop.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Users labelled 200 cases and the system got 170 right. What is the pass rate in percent?', '85', 'Right divided by total.', ['170 / 200 = 0.85.', '0.85 &times; 100.', eq('85 percent')], check=85)
K.calc('e', 'A plan has scoping 2 weeks, validation 4, delivery 5 and handover 1. How many days is that?', '84', 'Add the weeks, then multiply by 7.', ['2 + 4 + 5 + 1 = 12 weeks.', '12 &times; 7.', eq('84 days, inside a 90 day sprint')], check=84)
K.calc('m', 'A prompt change lifts correct answers from 120 to 150 out of 200. By how many percentage points did the pass rate rise?', '15', 'Work out both rates.', ['Before: 120 / 200 = 60 percent.', 'After: 150 / 200 = 75 percent.', eq('75 &minus; 60 = 15 points')], check=15)
K.calc('m', 'A system passes 92 percent of 250 eval cases. How many cases fail?', '20', 'Failures are the rest.', ['Fail rate: 100 &minus; 92 = 8 percent.', '250 &times; 0.08.', eq('20 cases')], check=20)
K.calc('h', 'Partnered builds succeeded about 67 percent of the time, internal builds about a third as often. About what percent is that, to one decimal place?', '22.3', 'Divide by 3.', ['A third as often means divide by 3.', '67 / 3 = 22.33.', eq('about 22.3 percent')], check=22.3, tol=0.05)
K.calc('h', 'Five gates have 3 items each. 13 items are true. What percent of gate items are done, to one decimal place?', '86.7', 'Count all items first.', ['5 &times; 3 = 15 items.', '13 / 15 = 0.8667.', eq('86.7 percent, and the engagement is still blocked')], check=86.7, tol=0.05)

K.calc('m', 'You run 3 accounts that ask for 16, 14 and 20 hours in a 40 hour week. Scale every account by the same factor. How many hours does the 20 hour account get?', '16', 'Factor is 40 over the total.', ['Total asked: 16 + 14 + 20 = 50 hours.', 'Factor: 40 / 50 = 0.8.', eq('20 &times; 0.8 = 16 hours')], check=16)
K.calc('h', 'A pilot must hit a 90 percent pass rate on 300 labelled cases to convert. It passes 263. How many more passes does it need?', '7', 'Target count minus passes.', ['Target: 300 &times; 0.90 = 270 passes.', 'Now: 263 passes.', eq('270 &minus; 263 = 7 more')], check=7)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('blocker', 'e', 'Find the blocking gate',
         '<p>Write <code>blocker(gates, done)</code>. <code>gates</code> is a list of <code>(phase, items)</code> pairs in order, and <code>done</code> is a set of finished items. Return <code>"all gates passed"</code> when every item is done. Otherwise return the first phase with a missing item, a colon, a space and its missing items joined by <code>", "</code> in their original order, for example <code>"validate: eval set, data access"</code>.</p>',
         '''
def blocker(gates, done):
    # your code here
    pass
''', [('blocker([("scope", ["owner", "measure"])], {"owner", "measure"})', 'all gates passed'),
      ('blocker([("scope", ["owner", "measure"]), ("validate", ["eval set", "data access"])], {"owner", "measure"})', 'validate: eval set, data access'),
      ('blocker([("scope", ["owner", "measure"]), ("validate", ["eval set"])], {"measure"})', 'scope: owner'),
      ('blocker([("a", ["x"]), ("b", ["y", "z"])], {"x", "z"})', 'b: y')],
         '''
def blocker(gates, done):
    for phase, items in gates:
        missing = [i for i in items if i not in done]
        if missing:
            return phase + ": " + ", ".join(missing)
    return "all gates passed"
''', 'Loop over the phases in order and stop at the first one with a gap.', '<p>A gate report that names the exact missing item turns a vague delay into a task someone can do today.</p>')
K.assign('rung', 'm', 'The highest safe rung',
         '<p>Write <code>safe_rung(pass_rate, harm)</code>. The rungs in order are <code>"advise"</code> (needs 70), <code>"propose"</code> (85), <code>"sandbox"</code> (95) and <code>"live"</code> (99). The evals earn the highest rung whose need is at most <code>pass_rate</code>. harm is <code>"low"</code>, <code>"medium"</code>, <code>"high"</code> or <code>"critical"</code>, which caps the rung at live, sandbox, propose or advise. Return the lower of the two rungs, or <code>"not ready"</code> when the pass rate is under 70.</p>',
         '''
def safe_rung(pass_rate, harm):
    # your code here
    pass
''', [('safe_rung(96, "medium")', 'sandbox'), ('safe_rung(97, "low")', 'sandbox'), ('safe_rung(99.5, "low")', 'live'),
      ('safe_rung(99.5, "critical")', 'advise'), ('safe_rung(88, "high")', 'propose'), ('safe_rung(60, "low")', 'not ready')],
         '''
def safe_rung(pass_rate, harm):
    rungs = [("advise", 70), ("propose", 85), ("sandbox", 95), ("live", 99)]
    earned = -1
    for i, (name, need) in enumerate(rungs):
        if pass_rate >= need:
            earned = i
    top = min(earned, {"low": 3, "medium": 2, "high": 1, "critical": 0}[harm])
    return rungs[top][0] if top >= 0 else "not ready"
''', 'Find the index the evals earn, find the cap index, take the minimum.', '<p>Writing the autonomy policy as code lets the customer review it and makes every rollout decision the same.</p>')

K.must('Phases', 'Scope, validate, deliver, hand over, generalise. Each phase ends at a gate of short yes or no items.')
K.must('Scoping', 'Days onsite, an owner, a success measure with a number and a date, and a prototype on synthetic data.')
K.must('Validation', 'Users label real cases, you hill climb on the eval set, and the pass rate must meet the agreed target.')
K.must('Smallest end to end unit', 'Ship a thin slice that runs through every real system before widening it.')
K.must('Paid pilot', 'Write conversion criteria before the pilot starts: metric, threshold, date and who signs.')
K.must('Close and review', 'Close against exit criteria, then review value at 30, 60 and 90 days in the sponsor’s own numbers.')
K.must('Graduated autonomy', 'Advise, propose, sandbox, live. The safe rung is the lower of what the evals earn and what the harm allows.')

T = K.topic(
    slug='fd-engage', topic='fd-engage', step=(1, 'The role', 'fd-r1', 'What an FDE is, how an engagement runs and what life onsite is like.', 'Beginner'),
    title='The engagement life cycle', short='Engagement life cycle', badge='1.2', minutes=55,
    lead='How an FDE moves one customer problem from a first meeting to a product lesson: scoping, validation with user labelled evals, delivery of the smallest end to end unit, graduated autonomy for AI systems, why pilots stall, and how to close, review value and plan the account.',
    desc='engagement life cycle, phase gates, exit criteria, scoping, validation, evals, smallest end to end unit, graduated autonomy, pilot to production, land and expand, paid pilot, proof of concept, conversion criteria, procurement, value review, QBR, account plan, MIT NANDA',
    summary='The phases of an FDE engagement, the gates between them, graduated autonomy and why pilots stall.',
    keywords=['engagement', 'phase gate', 'validation', 'graduated autonomy', 'pilot to production'],
    recap='<p>Move the problem through gates in order, prove it with user labelled evals, ship the thinnest real slice and leave the customer able to run it.</p>',
    added='2026-12-19')
