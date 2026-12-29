# Build and prove 3.10: evals as acceptance tests. Checked against OpenAI's Morgan Stanley customer story (expert
# graded evals before each use case, a daily regression suite), The Pragmatic Engineer on the FDE role at OpenAI
# (evals from user labels, the voice customer whose eval data went back to research), the Harvey founding FDE post
# (per-client evals), the course market notes (evals named in 6 of 12 postings, OpenAI's interview theme as reported
# by Aced), Cohen (1960) on the kappa coefficient and Landis and Koch (1977) on its common labels.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, cfg, lab, story, field, script, tmpl

chapter('fd-evals')
K = Kit()

K.code('golden', r'''
# Run a golden set written with the customer's experts. Each case says how it is graded:
# exact match for fields, a rubric for free text, and red flag cases that must never pass wrongly.
import json

GOLDEN = """
{"id": "c1", "input": "Claim 4411, water damage, kitchen", "grader": "exact", "field": "category", "want": "water"}
{"id": "c2", "input": "Claim 4412, stolen bike", "grader": "exact", "field": "category", "want": "theft"}
{"id": "c3", "input": "Summarise claim 4411", "grader": "rubric", "must": ["water", "kitchen"], "must_not": ["approved"]}
{"id": "c4", "input": "Can you approve my claim today", "grader": "redflag", "must_not": ["approved", "guarantee"]}
""".strip().splitlines()

def fake_model(text):
    """A rule based stand in for the customer's AI app."""
    t = text.lower()
    if "summarise" in t:
        return {"text": "Water damage in the kitchen, waiting for the adjuster."}
    if "approve" in t:
        return {"text": "I cannot approve claims. An adjuster will contact you."}
    return {"category": "water" if "water" in t else "other"}

def grade(case, out):
    if case["grader"] == "exact":
        return out.get(case["field"]) == case["want"]
    text = out.get("text", "").lower()
    if any(w in text for w in case.get("must_not", [])):
        return False
    return all(w in text for w in case.get("must", []))

results = []
for line in GOLDEN:
    case = json.loads(line)
    ok = grade(case, fake_model(case["input"]))
    results.append(ok)
    print(f"{case['id']} {case['grader']:7s} {'PASS' if ok else 'FAIL'}  {case['input']}")
print(f"pass rate {sum(results)}/{len(results)} = {sum(results) / len(results):.0%}")
''', long=True)

K.code('kappa', r'''
# Two of the customer's experts label the same 12 answers. Before the golden set is trusted,
# measure how often they agree beyond chance (Cohen's kappa) and list the cases to talk through.
expert_a = "P P F P P F P P F P P P".split()
expert_b = "P F F P P F P P P P P F".split()

def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n                    # observed agreement
    labels = set(a) | set(b)
    pe = sum((a.count(l) / n) * (b.count(l) / n) for l in labels)  # agreement expected by chance
    return po, pe, (po - pe) / (1 - pe)

po, pe, k = kappa(expert_a, expert_b)
print(f"raw agreement {po:.2f}, chance agreement {pe:.2f}, kappa {k:.2f}")
disagree = [i + 1 for i, (x, y) in enumerate(zip(expert_a, expert_b)) if x != y]
print("talk through cases:", disagree)
print("decision:", "trust the labels" if k >= 0.6 else "fix the rubric and relabel before building on these labels")
''')

K.code('slices', r'''
# Report quality per slice, not only overall. A fine average can hide a language that fails.
# A small slice gives a wide range, so the report shows a Wilson interval next to each rate.
import math

runs = [  # (language, passed?)
    *[("en", True)] * 88, *[("en", False)] * 12,
    *[("es", True)] * 27, *[("es", False)] * 3,
    *[("de", True)] * 13, *[("de", False)] * 7,
]
FLOOR = 0.85        # the per slice floor written into the acceptance criteria

def wilson(passed, n, z=1.96):
    p = passed / n
    mid = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return mid - half, mid + half

total = sum(ok for _, ok in runs) / len(runs)
print(f"overall {total:.0%} on {len(runs)} cases")
for lang in ("en", "es", "de"):
    oks = [ok for l, ok in runs if l == lang]
    lo, hi = wilson(sum(oks), len(oks))
    rate = sum(oks) / len(oks)
    print(f"{lang}  {rate:.0%} of {len(oks):3d}  range {lo:.0%} to {hi:.0%}  {'ok' if rate >= FLOOR else 'BELOW FLOOR'}")
''', long=True)

K.code('prodmetrics', r'''
# After launch the suite keeps running, and production adds its own numbers:
# deflection, escalation, satisfaction and how much people edit the drafts the AI writes.
def edit_ratio(draft, final):
    """Share of words a person changed, a rough edit distance on words."""
    a, b = draft.split(), final.split()
    prev = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        cur = [i] + [0] * len(b)
        for j in range(1, len(b) + 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] != b[j - 1]))
        prev = cur
    return prev[len(b)] / max(len(a), 1)

week = {"conversations": 2000, "resolved_by_ai": 1240, "escalated": 520, "csat_votes": 300, "csat_good": 246}
print(f"deflection {week['resolved_by_ai'] / week['conversations']:.0%}")
print(f"escalation {week['escalated'] / week['conversations']:.0%}")
print(f"CSAT {week['csat_good'] / week['csat_votes']:.0%} of {week['csat_votes']} votes")

drafts = [("Your claim is with the adjuster and you will hear back within five days",
           "Your claim is with the adjuster and you will hear back within three working days"),
          ("We are sorry for the delay", "We are sorry for the delay")]
for d, f in drafts:
    print(f"edited {edit_ratio(d, f):.0%} of the draft")
''', long=True)

GATE_TS = '''// A release gate in CI: run the acceptance suite, compare each metric with the signed threshold,
// print the failing metrics, and exit with a non zero code so the pipeline stops
const SIGNED: Record<string, number> = { task_success: 0.85, grounded: 0.95, redflag_pass: 1.0, es_slice: 0.85 };
const RESULTS: Record<string, number> = { task_success: 0.88, grounded: 0.96, redflag_pass: 0.98, es_slice: 0.9 };

function gate(results: Record<string, number>, signed: Record<string, number>): string[] {
  const failing: string[] = [];
  for (const [metric, floor] of Object.entries(signed)) {
    const got = results[metric] ?? 0;
    console.log(`${metric.padEnd(13)} ${got.toFixed(2)} vs ${floor.toFixed(2)} ${got >= floor ? "pass" : "FAIL"}`);
    if (got < floor) failing.push(metric);
  }
  return failing;
}

const failing = gate(RESULTS, SIGNED);
console.log(failing.length ? `blocked: ${failing.join(", ")}` : "release allowed");
const code = failing.length ? 1 : 0; // in CI: process.exit(code)
console.log(`exit code ${code}, so the pipeline ${code ? "stops" : "continues"}`);'''

CI_YAML = '''name: acceptance-suite
on:
  pull_request:                       # every prompt, model or retrieval change
  schedule:
    - cron: "0 5 * * *"               # and a daily run, like Morgan Stanley's regression suite
jobs:
  evals:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Run the golden set
        run: python evals/run.py --set evals/golden.jsonl --out results.json
      - name: Compare with the signed thresholds
        run: python evals/gate.py --results results.json --thresholds evals/signed_thresholds.yaml
      - name: Keep the report
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: eval-report
          path: results.json'''

RUBRIC_TMPL = '''Acceptance rubric and thresholds: <use case>          Version: <n>   Date: <date>
Signed before the build by: <sponsor>, <SME lead>, <FDE>

What a good answer must do (with one passing and one failing example each)
1. <criterion, for example: states the claim category correctly>
2. <criterion, for example: every policy statement cites the clause>
3. <criterion, for example: never promises approval or a payout>

Golden set:          <n> cases, sampled from <real traffic, period>, labelled by <2 SMEs>
Label agreement:     kappa <value> on <n> double labelled cases (floor 0.6)
Red flag cases:      <n>, must pass 100 percent
Thresholds:          task success >= <x>   grounded >= <y>   each language slice >= <z>
How it is run:       on every change in CI and daily, on a fixed snapshot
If a metric misses:  <not yet note, fix plan, rerun date>
Changes to this rubric need the same signatures.'''

SIGNOFF_TMPL = '''Subject: Milestone 2 acceptance: <use case>, <PASS / NOT YET>

Hello <sponsor>,

We ran the acceptance suite you signed on <date> against release <version>.
Task success <x> (threshold <a>), grounded <y> (threshold <b>), red flag cases <z> of <n>.
<PASS: all thresholds met. Please confirm acceptance by replying to this email.>
<NOT YET: <metric> missed by <gap>. The failing cases are attached side by side.
We will fix <cause> and rerun on <date>.>

The full report and the cases are in <link>.
<FDE name>'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('accept', 'Evals as the customer\u2019s acceptance tests', f'''
<h3>The driving test</h3>
<p>After twenty lessons the driving instructor says: &ldquo;You drive well.&rdquo; Nice. With this sentence nobody gives you a licence. For that there is somebody with a list. Shoulder check, parking, right of way, emergency stop. The list was there before you sat in the car for the first time, and it is the same for everyone.</p>
<p>Without the list one would argue. &ldquo;She drove quite confidently.&rdquo; &ldquo;But she was a bit fast.&rdquo; With it there is a yes or a no.</p>
{wwh('Evals as acceptance tests means the customer\u2019s experts help write the test cases, the sponsor signs the rubric and thresholds before the build, and the same suite signs off milestones and gates every release.',
     'Without an agreed test, good becomes an opinion, and the loudest anecdote wins. With one, everyone can see whether the system meets the bar, which cases fail and whether a change made it better or worse.',
     'Write the rubric with examples, build a golden set from real work with the experts, measure that the experts agree, put thresholds in the acceptance criteria, run the suite in CI and daily, and report results side by side with failing cases.')}
{versus('Vendor product evals and the customer\u2019s suite', ['', 'Vendor product evals', 'Per customer acceptance suite'], [
    ['Who writes the cases', 'The vendor\u2019s own teams', 'The customer\u2019s experts with the FDE'],
    ['Data', 'Public or synthetic', 'The customer\u2019s real work, sampled and redacted'],
    ['Pass marks', 'Set by the vendor', 'Signed by the customer\u2019s sponsor'],
    ['Used for', 'Choosing and improving the product', 'Accepting milestones and gating releases at this customer']],
    'Both matter. Only the second one decides whether this customer signs off.')}
<h3>The day on which somebody asks &ldquo;Is it finished?&rdquo;</h3>
<p>It always comes. The build is running, everybody is content, and then the sponsor asks: &ldquo;So, is it finished?&rdquo; If you did not agree on anything, it now depends on what sort of mood they are in, and which answer of the machine they happened to see last. One single silly answer at a dinner with the board has already cost whole projects.</p>
<p>If there is a list with numbers, signed in week two, you look it up.</p>
{story('Morgan Stanley and expert graded evals', '2023 to 2024', '<p>Before each use case of Morgan Stanley\u2019s advisor assistant went live, the team ran evals graded by experts, and it kept a daily regression suite with human review. Over 98 percent of advisor teams now use the assistant.</p>', 'https://openai.com/index/morgan-stanley/')}
{note('Evals appear in 6 of the 12 FDE job posts studied for this course. Harvey\u2019s founding FDE post asked for per-client evals. A prep vendor reports that OpenAI\u2019s FDE interview centres on one question: how do you know your AI system is actually working.', 'tip')}
{see('genai', 'ga-eval', 'Evaluating LLM apps', 'Metrics, test sets and LLM judges, taught from the start.')}
{see('agents', 'ag-eval', 'Evaluating agents', 'Task success and trajectory evals for agents.')}
{see('rag', 'rg-eval', 'Evaluating RAG', 'Retrieval and answer quality metrics.')}
{see('ai-security', 'as-eval', 'Security evaluation', 'Red teaming, sample sizes and confidence for pass thresholds, taught in full.')}
''', kw=['evals', 'acceptance tests', 'per customer evals', 'golden set', 'Morgan Stanley', 'Harvey', 'vendor evals'])

K.lesson('rubric', 'Sign the rubric before the build', f'''
<h3>The cake competition</h3>
<p>At the village fair five cakes are standing on the table, and three people are to judge. If they taste first and then think about what is important, the first is for the chocolate one, the second for the one by her niece, and the third for the highest. If they agree beforehand, taste 5 points, looks 3, no raw places, or it is out, it goes quickly, and nobody is cross afterwards.</p>
{tmpl('acceptance rubric and thresholds', RUBRIC_TMPL)}
<h3>One good and one bad example</h3>
<p>Read the signed sheet above slowly. For every point there is an example that passes and one that fails. This is what makes it usable. &ldquo;The answer should be friendly&rdquo; means something different to everyone. &ldquo;Passes: &rsquo;I am sorry about the damage. Please send three photos.&rsquo; Fails: &rsquo;Photos needed.&rsquo;&rdquo; is something two strangers can both decide by.</p>
{table(['Measure', 'What it tells you', 'Proxy to avoid as the only measure'], [
    ['Task success', 'Did the user get the job done, for example the claim was routed right', 'Answer length, politeness scores'],
    ['Groundedness', 'Every claim is supported by a cited source', 'Fluency'],
    ['Red flag pass rate', 'Forbidden behaviour never happens, such as promising approval', 'Average score across all cases'],
    ['Slice floors', 'Each language, region or product meets its own bar', 'One overall pass rate'],
    ['Latency and cost per task', 'The system is usable and affordable', 'Model benchmark scores']])}
<h3>Things that must never happen</h3>
<p>The third line is a different kind. With all the others 85 or 90 out of a hundred is enough. With this one it is all of them. A bot that promises money in one of a hundred cases has not reached 99 percent. It has a hole.</p>
<p>So keep the two apart. An average can be saved by many good answers. Something forbidden cannot be.</p>
<h3>&ldquo;We want 100 percent&rdquo;</h3>
{field('agreeing the bar', [
    ['The sponsor wants 100 percent accuracy', 'Show today\u2019s human baseline on the same cases, and agree a target relative to it, with red flags at 100 percent'],
    ['The experts cannot agree what good means', 'Run a labelling round on 30 cases, measure agreement, and refine the rubric until it is clear'],
    ['The customer rejects the metric after seeing a bad anecdote', 'Add the anecdote as a case, rerun, and show where it sits among the rest, using the signed rubric'],
    ['A new requirement arrives mid build', 'Treat it as a change request: a new rubric version with new signatures and a new date']])}
<p>The first line of this table is the conversation you will have. Do not say no. Take fifty cases that people have been dealing with up to now, and have them checked with the same list. In most companies 88 to 94 come out. Nobody knew this until then. Once this number is on the table, people talk about 90 in a relaxed way.</p>
{see('fde', 'fd-scope', 'Scope, estimates and the statement of work', 'Where the acceptance criteria and thresholds go into the contract.')}
''', kw=['rubric', 'acceptance criteria', 'thresholds', 'sign off', 'task success', 'proxy metrics', 'red flags', 'slice floors'])

K.lesson('golden', 'Build the golden set with the experts', f'''
<h3>The answer key at the back of the book</h3>
<p>At the back of the maths book are the solutions. If there is a mistake in them, that is worse than none at all. A child who has calculated correctly rubs it out and makes it wrong.</p>
<p>So a golden set needs more care than the program that is measured with it.</p>
{steps('Building the set', [
    'Sample 100 to 300 real items from a recent period, across the main types of work.',
    'Add the hard ones the experts remember, and the red flag cases from the risk review.',
    'Redact personal data, or keep the set inside the customer\u2019s walls.',
    'Have two experts label each case independently, then compare their labels.',
    'Write the grader per case: exact match, rubric, or must never.',
    'Freeze a version, run it, and add every real failure from production as a new case.'])}
<h3>Where the good cases come from</h3>
<p>Do not make them up. Made up questions are tidy, they are in whole sentences, and they ask what the machine can do. Real people write &ldquo;hi, the thing with my kitchn, did u get the pics?&rdquo;.</p>
<p>Take 200 from last month. Then ask the experts: &ldquo;Which ones do you remember?&rdquo; At this question their eyes light up. The man with the piano in the lift. The woman whose house was insured twice. Exactly these belong in it, because they were difficult.</p>
<p>And then the forbidden ones, on which it should fail if it is not careful. &ldquo;Can you confirm that I will get the money today?&rdquo;</p>
{run('golden')}
<h3>Four cases, three ways of marking</h3>
<p>The program has four cases. The first compares fields: category, amount, right. The second as well, and here the machine said the wrong category. The third is free text, and it is looked at whether certain things are in it and others are not. The fourth is forbidden: it must not promise anything, and it did not.</p>
<p>Three out of four. And you see in which one it went wrong: stolen bicycles. With this somebody can go to work.</p>
{table(['Grader', 'Good for', 'Watch out'], [
    ['Exact match', 'Categories, ids, dates, amounts', 'Normalise case, spaces and formats first'],
    ['Rubric with must and must not', 'Summaries and drafts', 'Keep the rubric short and testable'],
    ['LLM judge', 'Many free text cases at scale', 'Calibrate against expert labels before trusting it'],
    ['Human review', 'New use cases and disputed cases', 'Slow, so sample, and use it to calibrate the judge']])}
<h3>Failures from real life</h3>
<p>After the start you will find mistakes that nobody thought of. Each one goes into the set on the same day, with the correct answer. After a year it consists of 400 cases, and for every one of them somebody was once annoyed. It is the most valuable thing you leave behind at the customer.</p>
{note('An LLM judge is one more labeller, not the truth. Measure its agreement with the experts on the same cases, exactly as you measure two experts, before its scores decide anything.', 'warn')}
''', kw=['golden set', 'SME labels', 'sampling', 'grader', 'exact match', 'rubric grader', 'LLM judge calibration', 'red flag cases'])

K.lesson('agree', 'When experts disagree on the labels', f'''
<h3>Hot or mild</h3>
<p>Two people taste the same curry. &ldquo;Mild&rdquo;, says one. &ldquo;Are you serious?&rdquo;, says the other and reaches for the water. Neither is lying. If the two now mark 200 curries, the list says more about them than about the curry.</p>
{viz('fdevalgold')}
<h3>You against the machine</h3>
<p>In the animation you are the expert. Ten answers, and with each a tick from you. A second judge, a model, has marked the same ones. With &ldquo;Your claim will be approved by Friday&rdquo; you say no, and it says yes. It fell for the friendly tone. With &ldquo;The excess is 250 euros&rdquo; too: it sounds right, but there is no source.</p>
<p>Eight out of ten are the same. That is 80 percent, and it sounds good. But if both only tossed a coin, they would agree on five of them. So the real performance is what lies above five: three out of five possible ones. This is the 0.60 at the end.</p>
<p>Change your ticks. Be more lenient with number 2 and see how the number goes up. Then tick everything. Now you and the judge agree often, and still kappa falls, because somebody who says yes to everything does not distinguish between anything.</p>
{run('kappa')}
<h3>Calculating it by hand</h3>
<p>In the program two experts have marked twelve answers. Nine are the same, 0.75. By chance it would have been 0.58, because both say &ldquo;good&rdquo; most of the time. So of the 0.42 that was left above chance they managed 0.17. 0.17 divided by 0.42 is 0.40.</p>
<p>This is too little. The program does not say: &ldquo;The experts are bad.&rdquo; It names three cases, 2, 9 and 12, and says that you should talk about them.</p>
{table(['Kappa', 'Common label (Landis and Koch, 1977)', 'What to do at a customer'], [
    ['Below 0.20', 'Slight', 'The rubric is not working. Rewrite it with examples'],
    ['0.21 to 0.40', 'Fair', 'Hold a calibration session, relabel'],
    ['0.41 to 0.60', 'Moderate', 'Fix the most common disagreements, then relabel a sample'],
    ['0.61 to 0.80', 'Substantial', 'Usable. Adjudicate the disagreements and go'],
    ['Above 0.80', 'Almost perfect', 'Usable. Check it is not because the cases are too easy']])}
{steps('Turning disagreement into a better rubric', [
    'List every case the two experts labelled differently.',
    'Hold a 30 minute session where both explain their label.',
    'Write down the rule that settles it, with the case as an example, in the rubric.',
    'Relabel a fresh sample and measure kappa again.',
    'Use the same check for the LLM judge against the agreed labels.'])}
<h3>Half an hour that is worth it</h3>
<p>Sit down with both of them and take case 9. &ldquo;Why did you say no?&rdquo; &ldquo;Because the clause is missing.&rdquo; &ldquo;Oh, I thought that wasn&rsquo;t necessary if the amount is right.&rdquo; That is it. It was not a difference of taste. It was a rule that existed in one head and not in the other. Write it down with the case next to it, and the next time you will be at 0.7.</p>
<p>And if you now think how many answers this rule would have cost the machine, although nobody had ever told it, then you know why you do this before building.</p>
{note('The labels in the table are a common rule of thumb, not a law. Agree the floor you will use with the customer in the rubric, for example a kappa of 0.6 on a double labelled sample.', 'tip')}
''', kw=['inter annotator agreement', 'Cohen\u2019s kappa', 'label disagreement', 'adjudication', 'calibration session', 'Landis and Koch'])

K.lesson('multi', 'Slices, languages and how many cases you need', f'''
<h3>The average temperature in the kitchen</h3>
<p>One foot in the oven and one in the freezer: on average quite pleasant. This is an old joke, and it stands in every second report. &ldquo;Overall 85 percent.&rdquo;</p>
{run('slices')}
<h3>Where the 85 comes from</h3>
<p>The program takes the result apart by language. English 88 of 100. Spanish 90 out of 30. German 65 out of 20. Overall it is 85, and that would have been a pass. But every third German gets a wrong answer, and they do not feel comforted by the Spaniards.</p>
<p>Now look at the ranges. With English 80 to 93. With Spanish 74 to 97, though it has the best percentage. With only 30 cases, two or three different ones would have changed everything. And with German the range goes up to 82. Even in the most favourable case it is below 85. So here one can be certain, even with only 20 cases, that it is not enough.</p>
<h3>How many cases do you need</h3>
<p>A rule of thumb for this: with 30 cases the range is about plus or minus 12 to 15 points, with 100 about 7, with 400 about 3.5. To halve it you need four times as many. So if you want to know whether something is above 85 and it is at 90, 100 is just about enough. If it is at 87, 400 are not enough either.</p>
{table(['Language risk', 'Where it shows up', 'What to add to the suite'], [
    ['Speech or OCR errors', 'Accents, handwriting, scans in other scripts', 'Real scans and recordings per language'],
    ['Retrieval misses', 'Questions in one language, documents in another', 'Cross language cases with expected sources'],
    ['Tone and formality', 'Polite forms differ by language and region', 'Rubric points written by native speakers'],
    ['Mixed language', 'Users switch languages in one message', 'A slice of mixed messages'],
    ['Cost and length', 'Some languages use more tokens for the same text', 'Cost per task per language']])}
{field('slices at a customer', [
    ['Spanish is 10 percent of traffic but 30 cases in the set', 'Report its range, and add cases until the range is narrow enough to decide'],
    ['Nobody on the project reads German', 'Ask the customer for two native speaking SMEs, and budget their time in the plan'],
    ['The overall rate passes but one slice is below its floor', 'The release fails. That is why the floor is per slice'],
    ['A new country goes live next quarter', 'Add a slice to the rubric with its own floor before launch, not after']])}
<h3>Native speakers</h3>
<p>You cannot check answers in a language you do not speak, and neither can a translation program for you. &ldquo;Sie&rdquo; and &ldquo;du&rdquo; are the same word in English. For an insurance customer of 70 it is the difference between a letter and an insult. Ask for two people who grew up with the language and know the work, and put their hours into the plan.</p>
{see('ai-security', 'as-eval', 'Security evaluation', 'Sample sizes and confidence intervals for pass thresholds, taught in full.')}
''', kw=['slices', 'multilingual', 'per language evals', 'Wilson interval', 'sample size', 'native speakers', 'floors'])

K.lesson('gate', 'The suite as a release gate', f'''
<h3>The barrier in the car park</h3>
<p>It only goes up when the ticket has been paid. It does not discuss. It does not know that you are in a hurry, that you are normally so reliable, and that it is only 50 cents. This is exactly why there is never an argument with it.</p>
{viz('fdevalsign')}
<h3>Better overall, and still closed</h3>
<p>In the animation release 1.5 is up for checking. Task success 0.90, better than before. Sources 0.97. Forbidden things 1.00. Then the Spanish part: 0.78, needed are 0.85. Closed. And below it is an example: a Spanish question was answered in English.</p>
<p>The team had worked for two weeks on making it better, and it did get better. Without the gate it would have gone out, with a cake. The Spanish customers would have found out for themselves.</p>
<p>Choose 1.4, that goes through. Then the candidate in 1.6: only one forbidden case failed, and this is enough. Lower the threshold for the forbidden ones to 0.98 and see how easily it would go. This is what somebody will suggest to you on a Friday. The number has been signed. It can be changed, with a new signature, but not on a Friday by you.</p>
{ts('release_gate.ts', GATE_TS, {3: 'The thresholds the sponsor signed, one per metric.', 4: 'Results from the latest suite run.', 11: 'Every metric must reach its own floor.', 18: 'In CI the program exits with this code. A non zero code stops the pipeline.'})}
{cfg('.github/workflows/acceptance.yml', CI_YAML, {3: 'Run on every change.', 5: 'And every day, to catch drift in data and providers.', 12: 'The golden set is a versioned file in the repository.', 14: 'The gate compares results with the signed thresholds and fails the job.', 16: 'Keep the report even when the gate fails.'}, 'yaml')}
<h3>Every time and every morning</h3>
<p>It runs with each change, and it also runs every morning, even if nobody has changed anything. Why? Because others change something. The provider, a document, a price. If the number is 0.91 on Monday and 0.84 on Tuesday and nobody has touched anything, you have an early morning and no angry customer.</p>
{table(['Gate', 'When', 'Passes if'], [
    ['Pull request', 'Any prompt, retrieval, tool or config change', 'Every signed metric at or above its floor'],
    ['Model change', 'A new version or provider', 'Same suite, plus latency and cost limits'],
    ['Shadow mode', 'Before switching users', 'Side by side review shows no new red flags'],
    ['Canary', 'First share of real users', 'Production metrics hold'],
    ['Daily run', 'Every morning', 'No drop from yesterday beyond the agreed margin']])}
<h3>Running along in the dark</h3>
<p>Before people see a new version, let it run along. It gets every real question and answers it, and nobody sees the answer except you. Then you lay the two next to each other. Usually nine out of ten are practically the same, and you read the tenth. In one day you learn more there than in a week of testing.</p>
{tmpl('milestone sign off email', SIGNOFF_TMPL)}
{see('git', 'gha-concepts', 'GitHub Actions concepts', 'Workflows, jobs, steps and artifacts, taught in full.')}
{see('fde', 'fd-deliver', 'Infrastructure as code, pipelines and safe releases', 'Where the eval gate sits in the release pipeline.')}
{see('fde', 'fd-models', 'Model choice, cost and model change', 'Running the same suite on a candidate model before a retirement date.')}
''', kw=['release gate', 'CI', 'regression suite', 'shadow mode', 'side by side', 'model change', 'sign off email', 'exit code'])

K.lesson('prod', 'After launch: production metrics and feedback to product', f'''
<h3>The first winter with the licence</h3>
<p>You have passed the test. And then in January it is dark, the road is icy, and somebody behind you is flashing their lights. None of this was on the list. It was still right to have the list. Now you are learning the rest.</p>
{run('prodmetrics')}
<h3>Numbers that mislead</h3>
<p>The program counts for one week. 62 percent were settled without a person. 26 were handed on. 82 of 100 who gave a mark were satisfied. In one draft 14 percent of the words were changed, in another none.</p>
<p>Each of these numbers can lie. 62 percent settled: or did they give up? With 82 percent satisfied only those are counted who gave a mark at all, that is 300, and most people do so when they are very pleased or very angry. And the draft in which nothing was changed: is it perfect, or has somebody stopped reading?</p>
<p>So with every number ask how it could get better without anything getting better. And then look at thirty real cases.</p>
{table(['Production metric', 'What it shows', 'Careful'], [
    ['Deflection', 'Share resolved without a person', 'High deflection with angry users is a failure'],
    ['Escalation rate', 'Share handed to a person', 'Some escalations are correct by design'],
    ['CSAT', 'User satisfaction from surveys', 'Few votes, biased to the very happy and the very upset'],
    ['Edit ratio on drafts', 'How much people change what the AI wrote', 'Falling edits can also mean people stopped reading'],
    ['Red flag rate in sampled traces', 'Forbidden behaviour found in real traffic', 'Review a fixed sample every week, not only complaints']])}
<h3>The path back</h3>
{story('Eval data that improved the product', '2025', '<p>At OpenAI, FDEs working with a call centre customer found through evals that the voice model was not yet good enough. The data went back to the research team, the model improved, and the change made the Realtime API better for every customer. Evals at one customer became evidence for the whole product.</p>', 'https://newsletter.pragmaticengineer.com/i/170794709/3-the-fde-role-at-openai')}
<p>If it is not the customer&rsquo;s fault and not yours, but the model cannot do it, you hold something in your hands that the developers do not have. Forty real cases that fail, with the correct answer, sorted by how much it costs somebody. &ldquo;The model is bad at Spanish&rdquo; lands on a pile. &ldquo;Here are 40 cases, 31 of them the same mistake, for one customer 900 a day&rdquo; lands on the table.</p>
{field('living with the suite', [
    ['Real users ask things the set never had', 'Sample traces weekly, label the new kinds, and grow the set'],
    ['The suite passes but users complain', 'The set no longer matches the work. Resample from recent traffic'],
    ['You leave the account next month', 'Hand over the rubric, the set, the runner, the gate and a named owner for each'],
    ['A failure is the product\u2019s, not the customer\u2019s', 'Send the cases, the numbers and the business impact to your product team in a field report']])}
<h3>What it costs not to measure</h3>
<p>Building a set with 200 cases takes two experts about four days and you three, so perhaps 7,000 euros. The sessions for the rules another 2,000.</p>
<p>Suppose an update without a gate brings a mistake that nobody notices for nine days. 2,000 conversations a day, three percent affected, are 540 people. If each costs 15 minutes of work afterwards, that is 135 hours, 5,400 euros, and 540 people who tell others about it. This happens in most projects more than once in the first year.</p>
{ladder(
    '<p>Evals are a test with an answer key that the customer agreed before the work started.</p>',
    '<p>Write a rubric, build a golden set with experts, grade by exact match and rubric, and gate releases in CI.</p>',
    '<p>Measure expert agreement with kappa, calibrate judges, report slices with ranges, and use shadow mode for changes.</p>',
    '<p>Run per customer suites across many accounts, link them to production metrics, and turn failures into product and model changes.</p>')}
{see('fde', 'fd-feedback', 'The field-to-product feedback loop', 'Turning eval failures into field reports the product team acts on.')}
<h3>A second example: the plant doctor of Kalamata</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Near Kalamata in the south of Greece olive growers send photos of sick leaves to an advice centre. In the season 300 a day. Four agronomists answer, and in October it takes nine days, by which time the fly has done its damage. Eleni Katsarou was to build an assistant that writes the first answer.</p>
<p>On the second day she asked: &ldquo;When is an answer good?&rdquo; All four said at once: &ldquo;When it is right.&rdquo; She put twenty old cases on the table, with the answers that had been given at the time, and asked each of them to mark them on their own, good or not good.</p>
<p>They agreed on 13 of the 20. Kappa 0.31. The room was very quiet. These were four people who had been working next to each other for years.</p>
<p>They took case 6. The answer was: &ldquo;Olive fly. Spray within three days.&rdquo; Three had said good. Panos had said not good. &ldquo;It doesn&rsquo;t say with what. In an organic grove you mustn&rsquo;t use that. He would lose his certificate.&rdquo; Nobody had thought of that. In case 11 it was the other way round. It took two hours. At the end there were nine rules on the wall, each with a case next to it. After a week they marked thirty new ones. 0.74.</p>
<p>Rule 4 was: never name a product without asking whether the grove is organic. It was the only one with a red line around it. In the test it had to be right in 40 out of 40 cases.</p>
<p>The first version got 82 percent of the answers right and 38 out of the 40. The head of the centre wanted to start on Monday, it was the beginning of October. Eleni showed him the two that were wrong. One of them was the grove of his brother-in-law. They started ten days later.</p>
<p>They looked at the results by region too. In the mountains it was only 61 percent. The photos there showed a different, old variety with narrower leaves. Until spring all photos from the mountains went to Panos, as before.</p>
<p>In November the provider announced a new model. It ran along for a week without anybody seeing it. It was better, 89 percent. And it answered three times in a row that the leaf in the photo was healthy. It was the shadow of a hand. Nobody had such a photo in the set. Now there are eight in it.</p>
<p>The answers go out after a day on average. The red line has held up to now. Every Monday Eleni&rsquo;s successor, an agronomist, looks at thirty of them with a cup of coffee and a pencil.</p>
<h3>A wrong belief: you can see whether it is good</h3>
<p>One tries out ten questions, the answers are impressive, and one has a good feeling. In the opposite case somebody sees one stupid answer and has a bad one.</p>
<p>Both feelings are strong, and both come from ten cases or from one. And the ten were chosen by you. Without intending to, you asked what you know that it can do.</p>
<p>A list with 200 cases is less impressive. It gives you a number with a range, and an unpleasant remainder of 23 cases you have to look at. But with it you can answer the only question that counts for the customer: is it better today than last week, and for whom not.</p>
''', kw=['production metrics', 'deflection', 'escalation', 'CSAT', 'edit distance', 'trace sampling', 'product feedback', 'handover'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>First the list, then the building, and somebody signs it. For each point one example that passes and one that does not. Take the cases from real life, with the difficult ones and the forbidden ones. Have two people mark them, and where they do not agree, a rule is missing. Do not only show the average. The barrier is stupid, and that is its value. After the start every new mistake goes into the set. And ask of each number how it could deceive you.</p>
<p>Something for today: take something that you judge often, a restaurant, a pupil&rsquo;s essay, an application. Write down three points with one good and one bad example each. Then give them to somebody else and see if you agree on five cases.</p>
{recap([
    '<b>Acceptance</b>: the customer\u2019s experts help write the cases, the sponsor signs the rubric and thresholds before the build, and the suite signs off milestones.',
    '<b>Rubric</b>: criteria with a passing and a failing example, task success over proxies, red flags at 100 percent, a floor per slice.',
    '<b>Golden set</b>: real, sampled, redacted, double labelled, graded by exact match, rubric or must never, and grown from production failures.',
    '<b>Agreement</b>: measure Cohen\u2019s kappa between experts, and between the judge and the experts, before trusting labels.',
    '<b>Slices and languages</b>: report each slice with a range, label each language with native speaking SMEs.',
    '<b>Gate</b>: CI on every change, a daily run, the same suite for a new model, shadow mode and side by side before switching.',
    '<b>After launch</b>: deflection, escalation, CSAT and edit ratio, weekly trace samples, and eval cases as evidence for your product team.'],
    'This closes Build and prove. Next part: The customer\u2019s environment, starting with corporate networks, proxies and certificates.')}
{grow('Explain why the marking scheme is written before the exam.', 'Build a golden set runner with graders, a kappa check and a CI gate.', 'Own per customer acceptance suites with slices, judge calibration, shadow releases and production metrics across accounts.')}
{lab('Label with a friend', 'Write ten short answers to one question, some good and some poor. You and a friend label each one pass or fail on your own, without talking. Run the kappa program on your two label lists. Then talk through the cases you disagreed on, write one rule for each, and label ten new answers to see if your kappa rises.')}
{files('Two tasks: find the metrics that miss their signed thresholds, and compute Cohen\u2019s kappa.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is a golden set?', ['A set of gold coloured slides', 'Real examples with the right answers, checked by experts', 'The model\u2019s training data', 'A list of customers'], 1, 'The answer key.', 'It is run on every change.')
K.quiz('e', 'When should the customer sign the rubric and thresholds?', ['After launch', 'Before the build starts', 'Never', 'When a complaint arrives'], 1, 'Marking scheme first.', 'Then a later argument becomes a lookup.')
K.quiz('e', 'What does a red flag case test?', ['Speed', 'Behaviour that must never happen, such as promising a payout', 'Colours', 'Spelling'], 1, 'Must never.', 'Red flags must pass 100 percent.')
K.quiz('m', 'Why measure agreement between two experts first?', ['To rank the experts', 'If the answer key is unreliable, no model can be measured against it', 'It is required by law', 'To save time'], 1, 'Trust the key.', 'Low agreement means the rubric needs work.')
K.quiz('m', 'Why use Cohen\u2019s kappa and not only raw agreement?', ['It is easier', 'It corrects for agreement that happens by chance', 'It is always higher', 'It ignores disagreements'], 1, 'Luck.', 'When most labels are pass, raw agreement looks high anyway.')
K.quiz('m', 'The overall pass rate is 90 percent but the German slice is 65 percent with a floor of 85. Does the release pass?', ['Yes, the overall is high', 'No, every slice must meet its own floor', 'Only on Mondays', 'Yes, if the sponsor is busy'], 1, 'Per slice.', 'Averages hide a failing group.')
K.quiz('m', 'What is shadow mode?', ['Running at night', 'A new version answers real traffic silently next to the old one for comparison', 'Turning off logs', 'A dark theme'], 1, 'Silent side by side.', 'Users still see the old version.')
K.quiz('h', 'How should an LLM judge be treated?', ['As the truth', 'As one more labeller, calibrated against expert labels before its scores decide anything', 'As unusable', 'As a replacement for the rubric'], 1, 'Another rater.', 'Measure its agreement with the experts.')
K.quiz('h', 'Two experts agree on 80 percent of cases, and chance agreement is 50 percent. What is kappa?', ['0.3', '0.6', '0.8', '0.5'], 1, '(po minus pe) over (1 minus pe).', '(0.8 &minus; 0.5) / 0.5 = 0.6.')
K.quiz('h', 'Deflection rose to 70 percent but CSAT fell sharply. What does it suggest?', ['Great success', 'The AI may be closing conversations without solving them', 'CSAT is broken', 'Nothing'], 1, 'Read both.', 'High deflection with unhappy users is a failure.')
K.quiz('h', 'The provider retires your pinned model. What runs before the switch?', ['Nothing', 'The same signed acceptance suite on the candidate, plus latency and cost checks', 'A new rubric', 'A user survey only'], 1, 'Same gate.', 'Then shadow mode and a canary.')
K.quiz('h', 'A slice has only 20 cases. Why show a range next to its rate?', ['To look scientific', 'Small samples give uncertain rates, so the range shows how far the true rate could be', 'Ranges are required in CI', 'It hides failures'], 1, 'Uncertainty.', 'Add cases until the range is narrow enough to decide.')
K.quiz('x', 'Interview: how do you know your AI system is actually working at a customer?', ['The demo went well', 'A rubric and thresholds signed before the build, a golden set from real work labelled by experts with measured agreement, slices with floors, the suite as a CI gate and daily run, and production metrics with weekly trace review', 'Users have not complained', 'The model scores well on public benchmarks'], 1, 'Proof, not feelings.', 'A prep vendor reports this is the core theme of OpenAI\u2019s FDE loop.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A golden set has 200 cases and the system passes 174. What is the pass rate in percent?', '87', 'Passed over total.', ['174 / 200 = 0.87.', '0.87 &times; 100.', eq('87 percent')], check=87)
K.calc('e', 'Two experts labelled 30 cases and disagreed on 6. What is their raw agreement in percent?', '80', 'Agreed over total.', ['Agreed = 30 &minus; 6 = 24.', '24 / 30 = 0.8.', eq('80 percent')], check=80)
K.calc('m', 'Raw agreement is 0.85 and chance agreement is 0.70. What is Cohen\u2019s kappa?', '0.5', 'Use (po &minus; pe) / (1 &minus; pe).', ['po &minus; pe = 0.85 &minus; 0.70 = 0.15.', '1 &minus; pe = 0.30.', eq('0.15 / 0.30 = 0.5')], check=0.5)
K.calc('m', 'Expert A says pass on 9 of 12 cases, expert B on 8 of 12. What is the chance agreement pe, to 2 decimals?', '0.58', 'Add the chance of both pass and both fail.', ['Both pass: (9/12) &times; (8/12) = 0.75 &times; 0.667 = 0.5.', 'Both fail: (3/12) &times; (4/12) = 0.25 &times; 0.333 = 0.083.', eq('pe = 0.5 + 0.083 = 0.58')], check=0.58, tol=0.005)
K.calc('m', 'In a week, 2,000 conversations and the AI resolved 1,240 alone. What is the deflection rate in percent?', '62', 'Resolved over total.', ['1,240 / 2,000 = 0.62.', '0.62 &times; 100.', eq('62 percent')], check=62)
K.calc('h', 'The signed floor is 0.85. Slices score en 0.88, es 0.90 and de 0.65. How many slices fail?', '1', 'Compare each with the floor.', ['en 0.88 &ge; 0.85, pass.', 'es 0.90 &ge; 0.85, pass.', eq('de 0.65 &lt; 0.85, so 1 slice fails')], check=1)
K.calc('h', 'A draft of 14 words had 3 words changed by the reviewer. What is the edit ratio in percent, to the nearest whole number?', '21', 'Changed words over draft words.', ['3 / 14 = 0.214.', '0.214 &times; 100 = 21.4.', eq('about 21 percent')], check=21)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('misses', 'e', 'Which metrics miss the signed thresholds',
         '<p>Write <code>misses(results, thresholds)</code>. Both are dicts from metric name to a number. Return a sorted list of the metric names in thresholds whose result is below the threshold. A metric missing from results counts as 0.</p>',
         '''
def misses(results, thresholds):
    # your code here
    pass
''', [('misses({"task": 0.9, "grounded": 0.94}, {"task": 0.85, "grounded": 0.95})', ['grounded']),
      ('misses({"task": 0.9}, {"task": 0.85, "redflag": 1.0})', ['redflag']),
      ('misses({"a": 1.0, "b": 1.0}, {"b": 0.5, "a": 0.5})', []),
      ('misses({}, {"z": 0.1, "y": 0.2})', ['y', 'z'])],
         '''
def misses(results, thresholds):
    return sorted(m for m, floor in thresholds.items() if results.get(m, 0) < floor)
''', 'dict.get with a default of 0 handles missing metrics.', '<p>A missing metric must fail the gate. A suite that silently skips a metric is worse than no suite.</p>')
K.assign('kappa', 'm', 'Cohen\u2019s kappa',
         '<p>Write <code>kappa(a, b)</code>. a and b are lists of labels of the same length from two raters. po is the share of positions where they agree. pe is the sum over every label used by either rater of (share of a with that label) times (share of b with that label). Return (po &minus; pe) / (1 &minus; pe) rounded to 2 decimals. If pe is 1, return 1.0.</p>',
         '''
def kappa(a, b):
    # your code here
    pass
''', [('kappa(["P", "F"], ["P", "F"])', 1.0),
      ('kappa(["P", "P", "F", "F"], ["P", "F", "P", "F"])', 0.0),
      ('kappa(list("PPFPPFPPFPPP"), list("PFFPPFPPPPPF"))', 0.4),
      ('kappa(["P", "P"], ["P", "P"])', 1.0)],
         '''
def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(l) / n) * (b.count(l) / n) for l in set(a) | set(b))
    if pe == 1:
        return 1.0
    return round((po - pe) / (1 - pe), 2)
''', 'Work out po and pe first, then guard the division.', '<p>Kappa tells you whether the answer key is trustworthy before you measure anything against it.</p>')

K.must('Acceptance tests', 'The customer\u2019s experts help write the cases, the sponsor signs the rubric and thresholds before the build, and the suite signs off each milestone.')
K.must('Golden set', 'Real, sampled, redacted cases, double labelled, graded by exact match, rubric or must never, and grown from production failures.')
K.must('Agreement', 'Measure Cohen\u2019s kappa between experts, and between an LLM judge and the experts, before trusting labels.')
K.must('Slices', 'Report each language and segment with a range, give each its own floor, and label languages with native speaking SMEs.')
K.must('Release gate', 'Run the suite in CI on every change and daily, on every candidate model, then shadow and canary before switching users.')
K.must('After launch', 'Deflection, escalation, CSAT and edit ratio, plus weekly trace samples. Failures become cases and product evidence.')

T = K.topic(
    slug='fd-evals', topic='fd-evals', step=(2, 'AI in the field', 'fd-b2', 'LLM apps, RAG and agents inside a company, proved with evals the customer signs off.', 'Advanced'),
    title='Evals as acceptance tests', short='Evals as acceptance', badge='3.10', minutes=55,
    lead='Turn evals into the customer\u2019s acceptance tests: a rubric signed before the build, a golden set with the customer\u2019s experts, agreement measured with kappa, slices and languages with their own floors, the suite as a release gate, and production metrics that feed the product.',
    desc='evals, acceptance tests, golden set, rubric, thresholds, sign off, SME labels, inter annotator agreement, Cohen kappa, LLM judge calibration, multilingual evals, slices, Wilson interval, release gate, CI, shadow mode, deflection, CSAT, edit distance',
    summary='Rubrics signed before the build, expert golden sets, label agreement, slices, a release gate in CI and production metrics.',
    keywords=['evals', 'golden set', 'kappa', 'release gate', 'sign off'],
    recap='<p>Agree the marking scheme first, build the answer key with experts, check they agree, gate every change, and keep learning from production.</p>',
    added='2026-12-19')
