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
<h3>The bridge that was never closed</h3>
<p>When a road bridge is renewed there are fixed moments at which somebody signs. The ground has been tested, signature. The foundation has hardened, signature. Only then does the next team begin. This looks slow. But nobody would think of putting the roadway onto a foundation that might still be soft, only because the lorry with the asphalt happens to be there.</p>
<p>With software one does not see the soft foundation. The demonstration shines, everybody is pleased, and work goes on. Four months later the whole thing sinks, and it comes out that nobody had ever asked who is going to look after it.</p>
{wwh('An engagement is the whole piece of work an FDE does with one customer, from the first meeting to the moment the customer runs the system alone. It moves through phases, and each phase ends at a gate with written exit criteria.',
     'Without gates, teams skip the boring checks. A demo looks great, so it goes live without evals, a rollback plan or a support owner, and it fails in front of real users.',
     'Write each gate as a few yes or no items. Check them at the end of each phase. Move on only when all are true, and when one fails, go back with the reason.')}
<h3>Five sections and four signatures</h3>
<p>An engagement goes through five phases. First find out which problem is to be solved. Then prove that it works. Then get it into daily use. Then hand it over. And finally tell your own company what was learned.</p>
<p>Between two phases there is a gate. The word sounds like bureaucracy. What is meant is a short list with three or four sentences that are either true or not. &ldquo;The success measure has been agreed.&rdquo; Yes or no. &ldquo;Almost&rdquo; is no.</p>
{table(['Phase', 'Question it answers', 'Typical length', 'Gate items (examples)'], [
    ['Scope', 'Which problem, for whom, and how will we know it worked', 'Days to 2 weeks', 'Owner and success measure agreed, users shadowed, prototype on synthetic data'],
    ['Validate', 'Does it work well enough on real cases', '2 to 6 weeks', 'Eval set labelled by users, pass rate meets target, real data access approved'],
    ['Deliver', 'Can real users rely on it', '4 to 8 weeks', 'Smallest end to end unit live, demo to sponsor, rollback plan tested'],
    ['Hand over', 'Can the customer run it without us', '1 to 2 weeks', 'Runbook written, team trained, support owner named'],
    ['Generalise', 'What should the product learn', 'Ongoing', 'Field note sent, reusable part named, throwaway code marked']])}
{note('The lengths are a made up guide for a mid sized engagement. Real engagements vary a lot, and the gates matter more than the weeks.', 'tip')}
<h3>Why at the beginning of all places</h3>
<p>Finding a mistake costs a different amount depending on when you find it. In the first week a wrong success measure costs one conversation. In the fourth month it costs the four months. So the gates at the front are the cheapest ones, and unfortunately they are also the ones that people most like to skip, because everyone wants to start building.</p>
{viz('fdengphase')}
<h3>Following an example through the gates</h3>
<p>In the animation insurance claims lie around for nine days before anyone reads them. It passes through the first three gates without trouble, each time three of three. At the handover it stops: &ldquo;Support owner named&rdquo; is missing. Two of three.</p>
<p>What happens next is the important part. The work does not go on &ldquo;for the time being&rdquo;. It stays in this phase, the missing item is done, and the gate is checked once more. Only then does it go on.</p>
<p>With &ldquo;Leave this gate item unticked&rdquo; you choose which item is missing. Take the one with the eval set that has not been labelled, and see how early it stops. Or tick everything and watch a clean run. You can also put in a problem of your own under &ldquo;The customer problem&rdquo;.</p>
''', kw=['engagement', 'phase', 'gate', 'exit criteria', 'life cycle', 'pilot'])

K.lesson('scoping', 'Scoping: days onsite and a prototype on synthetic data', f'''
<h3>The tailor measures before cutting</h3>
<p>A tailor does not begin with the scissors. They ask what the suit is for, measure at eleven places, and put it together with pins once out of cheap cloth. The customer tries it on. Now it can still be changed, for the price of a few pins. Only after that is the good cloth cut.</p>
<p>Scoping is exactly this. A few days with the measuring tape and a model out of cheap cloth.</p>
{story('OpenAI\u2019s three phase FDE playbook', '2025', '<p>Colin Jarvis, who leads OpenAI\u2019s FDE team, described three phases. Scoping means days onsite, mapping processes and a prototype on synthetic data. Validation means building evals from labels that users give, hill climbing on them, and reporting against the customer\u2019s objectives. Delivery means shipping the smallest end to end unit and showing demos.</p>', 'https://newsletter.pragmaticengineer.com/i/170794709/3-the-fde-role-at-openai')}
<h3>Why invented data</h3>
<p>The cheap cloth is invented data. It looks like the real data: the same columns, similar lengths, the same oddities, but no real person in it.</p>
<p>There is a practical reason for this. The approval for real data often takes weeks. During this time you could wait. Or you find out whether the idea makes sense at all. Often the customer sees the model and says: &ldquo;Ah, that is not what we meant at all.&rdquo; It is wonderful to hear this on day five.</p>
{steps('A scoping week, day by day', [
    '<b>Day 1</b>: kickoff with the sponsor. Write down the problem in their words and the number they want to move.',
    '<b>Day 2</b>: sit with three users doing the real work. Time each step and note where they wait.',
    '<b>Day 3</b>: list the systems and data involved, and file every access request today.',
    '<b>Day 4</b>: build a rough prototype on synthetic data that shows the end to end flow.',
    '<b>Day 5</b>: show it to users and the sponsor, agree the success measure and the gate for validation.'])}
<h3>What happens on the five days</h3>
<p>Day one belongs to the person who pays. Write down the problem in their words, not in yours. If they say &ldquo;It takes forever until somebody looks at it&rdquo;, then this is what is on the paper, and not &ldquo;latency in the intake process&rdquo;. And ask for the number they would like to change.</p>
<p>Day two belongs to the people who do the work. This is where it is decided whether the project will succeed. Bring a clock along and write down how long each step takes and where somebody waits. Usually the time is lost somewhere else than the boss thinks.</p>
<p>Day three belongs to the systems. All the applications go out on this day, including those for things you will only need in a month.</p>
<p>Day four is for building, day five for showing. At the end there is an agreement on one page.</p>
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
<h3>One page is enough</h3>
<p>The template has few lines, and each one hurts if it stays empty. The most important one is &ldquo;Out of scope&rdquo;. Write there what you will not do, even if nobody asked. &ldquo;Letters by post are not included.&rdquo; This saves the conversation in week seven that begins with &ldquo;We had assumed&rdquo;.</p>
<p>With the measure, four things are necessary: which number, how high it is today, how high it should be, and by when. &ldquo;Get faster&rdquo; is not a measure. &ldquo;From 9 days to 1 day by 25 April&rdquo; is one.</p>
{versus('Free proof of concept or paid pilot', ['', 'Free proof of concept', 'Paid pilot'], [
    ['Customer commitment', 'Low, nothing to lose by walking away', 'Budget, an owner and staff time are on the line'],
    ['Data and access', 'Often synthetic or a small copy', 'Real data access is part of the deal'],
    ['Ends with', 'A nice demo and a vague maybe', 'A yes or no against conversion criteria written up front'],
    ['Conversion criteria', 'Rarely written', 'Written before the pilot starts: metric, threshold, date and who signs'],
    ['Risk for the vendor', 'Many free pilots that never convert', 'Fewer pilots, each with a real buyer']],
    'Prefer a paid pilot with written conversion criteria. If it must be free, still write the criteria and the date.')}
<h3>Why free is expensive</h3>
<p>Many companies offer the trial for free so that it is easier to say yes. The customer does say yes. After that they have no reason to do anything for it. The data does not come, the person responsible has no time, because there are projects for which money was spent.</p>
<p>Whoever has paid wants to know what came out of it. This is not about the income. A small sum is enough. It turns a &ldquo;let&rsquo;s have a look&rdquo; into a project with an owner.</p>
{tmpl('Pilot conversion criteria (agreed before kickoff)', """Pilot: claims triage, made up insurer          Dates: 3 March to 25 April
Converts to a production contract when ALL are true by 25 April:
  1. Median time to first read under 1 day on live claims for 2 weeks
  2. Eval pass rate of at least 90 percent on 300 cases labelled by claims handlers
  3. Security review passed and data processing agreement signed
  4. Claims director (signer) confirms in writing
If not met: a review call on 28 April to decide stop, extend once, or change scope""")}
<h3>The sentence with the date</h3>
<p>In this template, too, look at how checkable each line is. &ldquo;Median time to first read under 1 day on live claims for 2 weeks.&rdquo; There is no room for discussion here. On 25 April somebody looks it up, and then it is true or it is not.</p>
<p>At the bottom it says what will happen if not. This is missing in nearly all such papers. And then a trial that was not successful goes on for another half a year because nobody dares to end it.</p>
{field('the paper path while you scope', [
    ['Legal is still redlining the master agreement and the data processing agreement', 'Send legal a one page data flow diagram early, and build on synthetic data meanwhile'],
    ['Procurement runs on a quarterly cycle and the order form slips', 'Ask on day one who signs, by when, and what review comes next, then plan work that needs no signed paper'],
    ['A new AI vendor triggers an extra risk review', 'Ask for the questionnaire in week one and route it to your security team, never improvise an answer'],
    ['The sponsor wants to start before anything is signed', 'Do discovery and a synthetic prototype only, no customer data until the paper allows it']])}
{see('fde', 'fd-scope', 'Scope, estimates and the statement of work', 'The Discovery and scoping part turns this one pager into a signed scope with acceptance tests.')}
''', kw=['scoping', 'synthetic data', 'kickoff', 'success measure', 'sponsor', 'one pager'])

K.lesson('validate', 'Validation: evals from user labels', f'''
<h3>The soup that tastes good to the cook</h3>
<p>A cook tries their own soup and finds it good. This is no surprise. They seasoned it the way they like it. If you want to know whether the guests like it, you have to give it to the guests, and to more than two, and not only to friends.</p>
<p>A demonstration is the soup that the cook has tried. The examples were chosen by the person who built it, usually without any bad intention. One simply takes those that work.</p>
{versus('A demo and a validation', ['', 'Demo', 'Validation'], [
    ['Examples', 'A few, chosen by the builder', 'Many, labelled by real users'],
    ['Question it answers', 'Can it work at all', 'How often does it work, and where does it fail'],
    ['Result', 'Excitement', 'A pass rate against an agreed target'],
    ['Who signs it off', 'Nobody formally', 'The customer owner, against the gate']],
    'Show demos often, but move to delivery only on a validation result.')}
<h3>The people who know label the cases</h3>
<p>You go to those who do the work today and ask them to look at 300 real cases and write down what would be right. This is laborious, and they have no time. Still, there is no way round it. Only they know that a letter with &ldquo;water in the cellar&rdquo; is a pipe damage in summer and a flood in November.</p>
<p>These 300 cases are now the examination. Your system takes it, and out comes a number. Then you change one thing, the instructions for the model for instance, and it takes the examination again. If the number goes up, you keep the change, and otherwise you throw it away. This is called hill climbing, because with each step you go only upwards.</p>
{run('climb')}
<h3>Three versions and one target</h3>
<p>In the program there are six labelled cases and three versions of an instruction. The first gets three right, 50 percent. The second five, 83. The third all six, 100. The target was 90, so the third is taken.</p>
<p>Do not let the 100 percent impress you. With six cases a single one is worth almost 17 percent. In reality you need at least a hundred, better several hundred, and some that you never look at while improving. Otherwise you are practising with the examination questions. The system then knows these six cases by heart and fails on the seventh.</p>
<h3>Ask for the mistakes too</h3>
<p>A pass rate alone says little. &ldquo;92 percent&rdquo; may mean that it is a bit off now and then. It may also mean that every letter from Austria is read wrongly. So always look at the wrong ones and sort them into heaps. Often half of them have the same cause, and with a small change it is 96.</p>
<p>And ask what a mistake costs. A claim that ends up in the wrong department costs a day. A claim that is turned down wrongly costs a family their kitchen. The two do not belong in the same percentage.</p>
{story('A voice model that was not good enough yet', '2025', '<p>An OpenAI customer wanted voice AI for its call centre. The FDE team\u2019s evals showed the voice model was not good enough for the job. The FDEs took the data back to OpenAI\u2019s research team, the model improved, and the customer became the first to deploy it. The fix also improved the Realtime API for every other customer.</p>', 'https://newsletter.pragmaticengineer.com/i/170794709/3-the-fde-role-at-openai')}
{see('genai', 'ga-llmops', 'LLMOps', 'How eval sets, prompt versions and regression runs are managed in production.')}
{see('fde', 'fd-evals', 'Evals as acceptance tests', 'The Build and prove part shows how to turn this eval set into a suite the customer signs off.')}
''', kw=['validation', 'evals', 'labels', 'hill climbing', 'pass rate', 'target'])

K.lesson('deliver', 'Delivery: the smallest end to end unit', f'''
<h3>One lamp that really lights up</h3>
<p>An old house gets new wiring. One electrician first lays all the cables in every room, then all the sockets, then the fuse box. After three weeks nothing lights up yet, and then it turns out that the main line is too weak.</p>
<p>Another first makes a single lamp work: from the main line through the fuse box, through the wall, to the switch and to the lamp. This takes a day. In the evening it lights up. And on this day they learned that the main line is too weak.</p>
{versus('Pilot and production', ['', 'Pilot', 'Production'], [
    ['Users', 'A friendly few', 'Everyone in scope'],
    ['Data', 'Often a copy or a sample', 'Live data, with access rules'],
    ['Failure', 'An email to the FDE', 'An on call owner, a runbook and a rollback'],
    ['Measured by', 'Feedback', 'The agreed success measure'],
    ['Who runs it', 'The FDE', 'The customer team, with support']])}
<h3>Thin, but all the way through</h3>
<p>&ldquo;The smallest end to end unit&rdquo; is the one lamp. All the way through means: a real letter comes in, passes the real login, the real network, the real database, and a real person sees the result on their real screen. Small means: only one kind of claim, only one team of four people.</p>
<p>The temptation goes in the other direction. One would like to make the reading perfect first, for all 14 kinds. And then in week nine it turns out that the letter box server does not let anyone in from outside.</p>
{run('gates')}
<h3>The gate as a file</h3>
<p>The program reads the lists from a file and compares them with what is done. The first two phases are through. In the third &ldquo;rollback plan tested&rdquo; is missing, and it says BLOCKED.</p>
<p>&ldquo;Tested&rdquo; is the important word here. Almost everyone has a plan for going back. If you have never tried it, it is a hope. Try it out on a quiet Tuesday: switch it off, everybody works in the old way for ten minutes, switch it on again. After that you know how long it takes and who has forgotten their password for the old system.</p>
{cfg('engagement-gates.json', GATES_JSON, {2: 'A plain name so anyone can find the file.', 3: 'The number the sponsor cares about, with today and the target.', 5: 'Each phase lists its gate items as short yes or no checks.', 11: 'The validation gate compares the eval pass rate with this target.'}, 'json')}
{ts('gate_check.ts', GATES_TS, {2: 'Gate items per phase, in order.', 7: 'What is true today. Rollback is not tested and the pass rate is short.', 10: 'Walk the phases in order and stop at the first gap.', 13: 'Return the phase and every missing item, so the report is useful.', 21: 'This run prints Blocked in validate by: pass rate meets target.'})}
<p>The second version finds something else. Here the pass rate has fallen below the agreed target, and so it stops at the phase before. The same rules, other facts, a different result. This is why it is worth keeping such a list in a file and not in somebody&rsquo;s memory.</p>
''', kw=['delivery', 'smallest end to end unit', 'thin slice', 'pilot', 'production', 'rollback'])

K.lesson('autonomy', 'Graduated autonomy: advise, propose, act', f'''
<h3>The new colleague in accounts</h3>
<p>Somebody starts in the accounts department. In the first week they sit beside a colleague and say what they would do. In the second they prepare the payments, and someone looks through them and releases them. After three months they may release up to 500 euros themselves. For 50,000 there are always two signatures, even after 20 years.</p>
<p>Nobody finds this insulting. Trust grows with what one has seen, and for some things it is not a question of trust but of what would happen.</p>
{viz('fdengladder')}
<h3>Two limits, and the lower one counts</h3>
<p>The animation has four rungs: advise, propose, act on a copy, act for real. Two things decide how high it goes.</p>
<p>What the tests have earned. The task &ldquo;small refunds&rdquo; passes 96 of 100. This is enough for the first three rungs, which need 70, 85 and 95. For the fourth 99 would be necessary.</p>
<p>And how bad a mistake would be. Money can be fetched back, so medium, and this allows the third rung at most. The lower of the two counts. Here both say three.</p>
<p>Now choose the medicine doses. The pass rate is 99.5 percent, higher than with everything else. And still it stays on the first rung, because one mistake in 200 can cost a life. With this example you see best that better tests do not solve everything.</p>
{table(['Rung', 'What the system does', 'What a person does', 'Example'], [
    ['Advise', 'Suggests an answer or a next step', 'Does the work, may ignore the advice', 'Suggest a reply to a customer email'],
    ['Propose', 'Drafts the change', 'Approves or rejects each draft', 'Open a pull request, draft a refund'],
    ['Act in a sandbox', 'Acts on a copy or a test system', 'Reviews the batch before it is copied over', 'Clean 10,000 records in a staging table'],
    ['Act live', 'Acts on real systems', 'Watches logs and alerts, can switch it off', 'Tag every new ticket as it arrives']])}
<h3>Do not forget the way down</h3>
<p>Climbing up is discussed. Climbing down is rarely discussed. What happens if the pass rate falls because the customer has a new form. Agree beforehand: if it is below the limit for a week, it goes down one rung, without a meeting and without anybody being to blame.</p>
<p>And everybody who works with it should know where the switch is. A system that anybody may stop is trusted more quickly than one for which you first have to phone somebody.</p>
{note('The pass rate thresholds in the animation (70, 85, 95 and 99 percent) are an example policy for this course. Agree real thresholds with the customer for each task, and write them into the scope.', 'warn')}
{see('agents', 'ag-hitl', 'Human in the loop', 'Approval steps, interrupts and review queues for agents, in depth.')}
''', kw=['graduated autonomy', 'advise', 'propose', 'act', 'human in the loop', 'harm', 'sandbox'])

K.lesson('stall', 'Why pilots stall', f'''
<h3>The exercise bike in the cellar</h3>
<p>In January somebody buys an exercise bike. The first evening they are enthusiastic. In March there are jackets hanging on it. The bike is not broken. It is in the cellar, and nobody goes down there by chance. No one had agreed on when it would be used, and nobody asks about it.</p>
<p>Most trials end like this. They are not stopped. Jackets get hung on them.</p>
{story('The GenAI Divide report', 'August 2025', '<p>MIT\u2019s NANDA project drew on 150 interviews, 350 surveys and 300 public deployments. It reported that about 5 percent of generative AI pilots reached fast revenue gains. The main problem was a learning and integration gap, not model quality. Solutions bought from or built with partners succeeded about 67 percent of the time, internal builds about a third as often.</p>', 'https://fortune.com/2025/08/18/mit-report-95-percent-generative-ai-pilots-at-companies-failing-cfo/')}
{note('The report is contested. HPCwire\u2019s BigDATAwire noted in September 2025 that the 95 percent figure came with little explanation of how it was calculated, and that pilots with real but modest benefits were counted as failures. Use it as a warning sign, not a precise number.', 'warn')}
<h3>Six ways of falling asleep</h3>
{table(['Why the pilot stalls', 'The gate item that catches it'], [
    ['No owner at the customer', 'Scope: owner and success measure agreed'],
    ['Nobody knows if it worked', 'Scope: a number, today\u2019s value, a target and a date'],
    ['It only ever ran on a copy', 'Validate: real data access approved'],
    ['Good demo, unknown accuracy', 'Validate: eval set labelled by users, pass rate meets target'],
    ['Users drift back to the old way', 'Deliver: smallest end to end unit live in their real workflow'],
    ['It breaks after the FDE leaves', 'Hand over: runbook, training and a named support owner']])}
<p>Go through the table with a trial you know. In most cases it is two or three of these reasons at the same time, and they are connected. If nobody at the customer is responsible, nobody fights for access to the real data. Without the real data nobody knows how good it is. And without a number nobody can decide whether it should go on.</p>
<p>The first line is the root. If you can only ask one question at the beginning, take this one: &ldquo;Who here will be asked in half a year whether it worked?&rdquo; If there is an embarrassed silence, do not begin yet.</p>
{deep('Expectation inflation after the demo', '<p>Executives who saw a slick demo, or read about AI in the news, often expect full automation within weeks. The gap between that hope and a careful rollout can sink a pilot that is working. Three habits help. Demo the limits as well as the wins, including two or three cases the system gets wrong. Agree graduated autonomy up front, so starting at advise or propose is the plan and not a disappointment. And report the eval numbers every week, so the sponsor’s picture follows the data instead of the demo. The Pragmatic Engineer describes OpenAI’s FDEs showing customers honest results, including where the model was not yet good enough.</p>')}
<h3>The honest demonstration</h3>
<p>When somebody sees a perfect demonstration, they imagine the rest of the way: if it can do this today, in four weeks it will do everything. After that every normal step is a disappointment.</p>
<p>So show the mistakes too. &ldquo;Here are 40 letters. It read 36 of them correctly. Let us look at the four.&rdquo; The faces are less radiant at this moment. But from now on they know what is being worked on, and in four weeks they will be pleased about 38.</p>
{run('plan90')}
<h3>Does it fit into 90 days</h3>
<p>The program adds up 2, 4, 5 and 1 weeks. That is 12 weeks, 84 days. It fits into 90, with six days left over.</p>
<p>Six days are not a reserve but a public holiday and an illness. So if it turns out in week three that the real data is coming later, something has to become smaller. The date must not move, as otherwise it will go on moving. One kind of claim and not two, one team and not three. A fixed end forces you to have this conversation early.</p>
{deep('Ninety day sprints and a few customers', '<p>a16z\u2019s January 2026 essay on companies copying Palantir\u2019s model suggests guardrails for the vendor: sprints of about 90 days to production, and focus on 3 to 5 customers at a time. A fixed horizon forces a thin first slice, and a short customer list stops FDEs from being spread across too many accounts.</p>')}
''', kw=['pilot purgatory', 'MIT NANDA', 'stalled pilot', '90 day sprint', 'integration gap', 'success measure'])

K.lesson('expand', 'Close, review value, land and expand', f'''
<h3>The guest who washes up</h3>
<p>There are guests who leave after dinner, and the kitchen looks like a battlefield. And there are some who help to clear away, show where the lid of the pot is, and write down the recipe. These are the ones who get invited again.</p>
<p>The last two weeks of an engagement are the washing up. It is not exciting, and it decides whether there will be another one.</p>
{field('the last two weeks', [
    ['The customer team has never run the system alone', 'Spend a week where they drive and you only watch, then fix the runbook gaps you saw'],
    ['Support is assumed to be the vendor forever', 'Name a customer owner and agree what reaches the vendor and how'],
    ['Three scripts you wrote by hand keep the system alive', 'Mark which to productise and which to delete, in the field note'],
    ['The sponsor asks for a second use case', 'Write it down and scope it as a new engagement with its own gates']])}
<h3>Letting go</h3>
<p>In the week before the end their team should drive, and you only watch. This is hard. You see how someone looks in the wrong place, and you could solve it in ten seconds. Do not say anything. Write down where they were looking. There the runbook, the instructions for operating it, has a gap.</p>
<p>If you help each time, the runbook will seem to be complete. On the Monday after your departure it will not be.</p>
{script('Closing call with the sponsor', [
    ['FDE', 'Claims now get a first read in under a day, against nine days in March. Your team ran it alone for the last five days.'],
    ['Sponsor', 'Good. Who do my people call when something looks wrong?'],
    ['FDE', 'Priya on your platform team owns it. The runbook covers the six cases we saw. Anything else comes to our support queue.'],
    ['Sponsor', 'The fraud team wants something like this.'],
    ['FDE', 'Then we start with a scoping week for fraud, with its own owner and success measure.']])}
<p>Notice in the conversation what the FDE says about the support. A name, a department, six cases described, and what happens with the seventh. The client did not have to ask further. And the question about the fraud team is answered with a new week of scoping. &ldquo;We&rsquo;ll do that on the side&rdquo; would have been the friendlier answer, and in autumn it would have been the reason for a quarrel.</p>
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
<h3>After 30, 60 and 90 days</h3>
<p>Many people report once at the end and then never again. But the value shows only afterwards. After 30 days you see whether it is being used at all. After 60 whether the numbers hold and what a case costs. After 90 there is a page in the customer&rsquo;s own words, and this page will be on the table when it is decided whether the contract will be extended.</p>
{story('A second agent after a week of fixes', '2025', '<p>Salesforce describes a reservation platform whose first AI agent struggled because of data problems. The FDE pod fixed the data issues within a week, and the customer went on to launch a second agent. Feedback from FDEs like these also led Salesforce to build Agentforce Observability into the product.</p>', 'https://www.salesforce.com/blog/forward-deployed-engineer/')}
{tmpl('Account plan on one page', """Account: made up insurer              Sponsor: claims director        Renewal: September
Live use case:       claims triage, 120 handlers, first read under 1 day
Value so far:        9 days to 1 day median, about 400 handler hours a month saved
Next candidates:     1. fraud triage (owner: fraud lead)  2. broker email replies  3. policy search
Risks:               champion moves to a new role in June, model version retires in Q3
People:              champion, economic buyer, IT security lead, procurement contact
Next 30 days:        day 60 review, scoping week for fraud, second champion in operations""")}
{run('accounts')}
<h3>Several customers at the same time</h3>
<p>Three customers in different phases, and the program distributes the week. The insurer is in delivery, 14 hours. The hospital in scoping, 16. The shop only gets its report, 4. Together 34 of 40 hours.</p>
<p>The six hours left over are intended. Something always happens. Whoever plans 40 hours has already promised 46. And if the sum goes above 40, this is the moment to say so, on the same day and not only when two customers want something on the same Thursday.</p>
{note('Many FDEs run 2 to 4 accounts at once. Give each a fixed block of the week by its stage, keep one running note per account, and say early when the total asks for more than 40 hours.', 'tip')}
{see('genai', 'ga-cases', 'Generative AI case studies', 'Real deployments told end to end, useful for seeing how engagements grow.')}
{see('fde', 'fd-handover', 'Handover, training and adoption', 'The Hand over and grow part covers runbooks, training and adoption in depth.')}
<h3>What a skipped gate costs</h3>
<p>Let us work it out for the claims. Three people work on it for 12 weeks, 40 hours each. At 120 euros an hour that is 172,800 euros.</p>
<p>Suppose the gate at the front is skipped, because the client is in a hurry. In week 11 it turns out that &ldquo;read&rdquo; means something else to the department than to the client: not opened, but checked for completeness. Half of the work has to be done again. That is 86,400 euros and six weeks.</p>
<p>The gate would have needed one conversation of two hours with three people from the department and two from the project. Ten hours, 1,200 euros. So it is worthwhile even if only one in seventy engagements goes wrong in this way. And it is a good deal more than one in seventy.</p>
<h3>A second example: the laundry in Graz</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Benedikt Pichler is an FDE at a company for route planning, and his customer is a large laundry in Graz in the south of Austria. It washes the linen for 140 hotels and three hospitals. 22 vans set out each morning, and the routes come from the head of a dispatcher called Hermine, who was going to retire in a year.</p>
<p>The management wanted &ldquo;automatic route planning by Easter&rdquo;. Benedikt asked for a week. On the second day he rode with a driver at five in the morning. At the fourth hotel the driver did not take the front entrance but a yard two streets further on. &ldquo;The front gate is closed until eight because of the noise. Hermine knows that.&rdquo; By midday Benedikt had 19 such sentences in his notebook. Not one of them was in the data.</p>
<p>On Friday he did not show a route planner. He showed a list: 19 rules that are only in Hermine&rsquo;s head, presumably 200 in all. The managing director was silent for a while. Then the project became a different one. First the rules had to come out of the head and into the system, and Hermine became the most important person in the project, who until then had thought that she was being got rid of.</p>
<p>The success measure was agreed: the kilometres per week, today 11,400, and the deliveries that arrived too late, today 6 percent. Lower on the first, no worse on the second.</p>
<p>For the examination Hermine labelled 60 past days with &ldquo;I would have driven this&rdquo; or &ldquo;nonsense, because&rdquo;. The first version passed 31. The second, with the opening times of the yards, 48. The third took into account that hospital linen must not be in the same van as hotel linen, and reached 56, so 93 percent.</p>
<p>Then they climbed the rungs. For three weeks the plan lay beside Hermine&rsquo;s own one. For another four she released it each morning and changed two or three things, and each change became a new rule. From May onwards eight vans drove by the plan without anybody looking at it, and the three for the hospitals still needed her signature. &ldquo;That stays like this&rdquo;, Benedikt had said at the very beginning, &ldquo;even at 99 percent.&rdquo;</p>
<p>At the handover he sat in the corner for a week. On the Wednesday a van broke down, and the young colleague who was to take over from Hermine did not know how to distribute its load. It was not in the runbook. That evening it was.</p>
<p>It was 10,100 kilometres in the end and 5 percent late. The hotels had noticed nothing at all, and that was the best thing that could be said about it. When the management asked in September whether the same could be done for the shift plans, Benedikt answered that he would be happy to ride along again for a week.</p>
<h3>A wrong belief: gates slow you down</h3>
<p>Whoever is in a hurry sees each gate as a barrier. &ldquo;We will do the paperwork afterwards.&rdquo;</p>
<p>But a gate does not take time. The items on it would have to be done anyway. The owner will have to be named at some point, the data has to be approved, going back has to work. The gate only makes sure that you do it as long as it is cheap.</p>
<p>What really does slow you down is a gate with 25 items that somebody copied from another project. Then ticks are made without anyone looking. Three or four sentences, each of which would hurt if it were not true, are enough. If you cannot say about an item what would go wrong without it, delete it.</p>
''', kw=['handover', 'generalise', 'field note', 'land and expand', 'runbook', 'support owner'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>Five phases, and between them short lists that are true or not true. Measure before you cut, with invented data and one page of agreement. Let the people who know the work set the examination. Make one lamp light up all the way through. Let the system climb by what it has earned and by what a mistake would cost. And wash up before you go.</p>
<p>Something for today: think of a project you know that fell asleep at some point. Go through the table with the six reasons and mark those that apply. Then formulate the one sentence that would have had to be true at the beginning, so that you would have noticed it in the first week.</p>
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
