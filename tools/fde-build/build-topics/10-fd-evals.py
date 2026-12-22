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
{talk('When a builder finishes a house, a surveyor checks it against a list everyone agreed on before the first brick: doors close, taps run, wiring is safe. Nobody argues about whether the house feels nice. An AI system needs the same kind of list. Evals, short for evaluations, are a set of test cases with the expected good behaviour, run automatically, with pass marks the customer agreed before the build. At a customer they become the acceptance tests that sign off each milestone, and the gate every later change must pass. How to build evals is taught in full in other chapters. This chapter is about using them with a customer.')}
{see('genai', 'ga-eval', 'Evaluating LLM apps', 'Metrics, test sets and LLM judges, taught from the start.')}
{see('agents', 'ag-eval', 'Evaluating agents', 'Task success and trajectory evals for agents.')}
{see('rag', 'rg-eval', 'Evaluating RAG', 'Retrieval and answer quality metrics.')}
{see('ai-security', 'as-eval', 'Security evaluation', 'Red teaming, sample sizes and confidence for pass thresholds, taught in full.')}
{wwh('Evals as acceptance tests means the customer\u2019s experts help write the test cases, the sponsor signs the rubric and thresholds before the build, and the same suite signs off milestones and gates every release.',
     'Without an agreed test, good becomes an opinion, and the loudest anecdote wins. With one, everyone can see whether the system meets the bar, which cases fail and whether a change made it better or worse.',
     'Write the rubric with examples, build a golden set from real work with the experts, measure that the experts agree, put thresholds in the acceptance criteria, run the suite in CI and daily, and report results side by side with failing cases.')}
{versus('Vendor product evals and the customer\u2019s suite', ['', 'Vendor product evals', 'Per customer acceptance suite'], [
    ['Who writes the cases', 'The vendor\u2019s own teams', 'The customer\u2019s experts with the FDE'],
    ['Data', 'Public or synthetic', 'The customer\u2019s real work, sampled and redacted'],
    ['Pass marks', 'Set by the vendor', 'Signed by the customer\u2019s sponsor'],
    ['Used for', 'Choosing and improving the product', 'Accepting milestones and gating releases at this customer']],
    'Both matter. Only the second one decides whether this customer signs off.')}
{story('Morgan Stanley and expert graded evals', '2023 to 2024', '<p>Before each use case of Morgan Stanley\u2019s advisor assistant went live, the team ran evals graded by experts, and it kept a daily regression suite with human review. Over 98 percent of advisor teams now use the assistant.</p>', 'https://openai.com/index/morgan-stanley/')}
{note('Evals appear in 6 of the 12 FDE job posts studied for this course. Harvey\u2019s founding FDE post asked for per-client evals. A prep vendor reports that OpenAI\u2019s FDE interview centres on one question: how do you know your AI system is actually working.', 'tip')}
''', kw=['evals', 'acceptance tests', 'per customer evals', 'golden set', 'Morgan Stanley', 'Harvey', 'vendor evals'])

K.lesson('rubric', 'Sign the rubric before the build', f'''
{talk('Before a school exam, the teacher writes the marking scheme, so every pupil is marked the same way and nobody changes the rules after seeing the answers. The FDE does the same with the customer. Before the build starts, the sponsor and the customer\u2019s experts agree what a good answer must do, with one passing and one failing example per point, and the pass marks for each measure. Everyone signs it. Then a later argument about whether the system is good enough becomes a lookup: here is the rubric you signed, here are the numbers.')}
{tmpl('acceptance rubric and thresholds', RUBRIC_TMPL)}
{table(['Measure', 'What it tells you', 'Proxy to avoid as the only measure'], [
    ['Task success', 'Did the user get the job done, for example the claim was routed right', 'Answer length, politeness scores'],
    ['Groundedness', 'Every claim is supported by a cited source', 'Fluency'],
    ['Red flag pass rate', 'Forbidden behaviour never happens, such as promising approval', 'Average score across all cases'],
    ['Slice floors', 'Each language, region or product meets its own bar', 'One overall pass rate'],
    ['Latency and cost per task', 'The system is usable and affordable', 'Model benchmark scores']])}
{field('agreeing the bar', [
    ['The sponsor wants 100 percent accuracy', 'Show today\u2019s human baseline on the same cases, and agree a target relative to it, with red flags at 100 percent'],
    ['The experts cannot agree what good means', 'Run a labelling round on 30 cases, measure agreement, and refine the rubric until it is clear'],
    ['The customer rejects the metric after seeing a bad anecdote', 'Add the anecdote as a case, rerun, and show where it sits among the rest, using the signed rubric'],
    ['A new requirement arrives mid build', 'Treat it as a change request: a new rubric version with new signatures and a new date']])}
{see('fde', 'fd-scope', 'Scope, estimates and the statement of work', 'Where the acceptance criteria and thresholds go into the contract.')}
''', kw=['rubric', 'acceptance criteria', 'thresholds', 'sign off', 'task success', 'proxy metrics', 'red flags', 'slice floors'])

K.lesson('golden', 'Build the golden set with the experts', f'''
{talk('A golden set is a collection of real examples with the right answers, checked by people who know the work. It is the answer key. The best cases come from the customer\u2019s real work, sampled so that common cases, hard cases and rare but dangerous cases are all there. Each case says how it is graded: some fields have one right value, free text is checked against the rubric, and red flag cases test things that must never happen, like promising a payout. The set lives in a file, versioned like code, and runs on every change.')}
{run('golden')}
{steps('Building the set', [
    'Sample 100 to 300 real items from a recent period, across the main types of work.',
    'Add the hard ones the experts remember, and the red flag cases from the risk review.',
    'Redact personal data, or keep the set inside the customer\u2019s walls.',
    'Have two experts label each case independently, then compare their labels.',
    'Write the grader per case: exact match, rubric, or must never.',
    'Freeze a version, run it, and add every real failure from production as a new case.'])}
{table(['Grader', 'Good for', 'Watch out'], [
    ['Exact match', 'Categories, ids, dates, amounts', 'Normalise case, spaces and formats first'],
    ['Rubric with must and must not', 'Summaries and drafts', 'Keep the rubric short and testable'],
    ['LLM judge', 'Many free text cases at scale', 'Calibrate against expert labels before trusting it'],
    ['Human review', 'New use cases and disputed cases', 'Slow, so sample, and use it to calibrate the judge']])}
{note('An LLM judge is one more labeller, not the truth. Measure its agreement with the experts on the same cases, exactly as you measure two experts, before its scores decide anything.', 'warn')}
''', kw=['golden set', 'SME labels', 'sampling', 'grader', 'exact match', 'rubric grader', 'LLM judge calibration', 'red flag cases'])

K.lesson('agree', 'When experts disagree on the labels', f'''
{talk('Ask two doctors to read the same scan and sometimes they disagree. That is not a scandal, it is a signal: either the case is truly hard, or the instructions were unclear. If the answer key itself is unreliable, no model can be measured against it. So before a golden set is trusted, a sample is labelled by two experts on their own, and their agreement is measured. Raw agreement can look high just by luck, especially when most answers are pass. Cohen\u2019s kappa corrects for that: it compares how often they agree with how often they would agree by chance.')}
{viz('fdevalgold')}
{run('kappa')}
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
{note('The labels in the table are a common rule of thumb, not a law. Agree the floor you will use with the customer in the rubric, for example a kappa of 0.6 on a double labelled sample.', 'tip')}
''', kw=['inter annotator agreement', 'Cohen\u2019s kappa', 'label disagreement', 'adjudication', 'calibration session', 'Landis and Koch'])

K.lesson('multi', 'Slices, languages and how many cases you need', f'''
{talk('A school can have a good average mark while one class is failing. An AI system can look fine overall while it fails in Spanish, on scanned forms, or for one product line. So results are reported per slice, the groups the customer cares about, and each slice gets its own floor in the rubric. Languages need extra care: tokenisers, OCR and retrieval all behave differently per language, and only native speakers who know the domain can label the cases. Small slices also give uncertain numbers, so the report shows a range next to each rate.')}
{run('slices')}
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
{see('ai-security', 'as-eval', 'Security evaluation', 'Sample sizes and confidence intervals for pass thresholds, taught in full.')}
''', kw=['slices', 'multilingual', 'per language evals', 'Wilson interval', 'sample size', 'native speakers', 'floors'])

K.lesson('gate', 'The suite as a release gate', f'''
{talk('A train cannot leave the station until the signal turns green. Once the customer has signed the thresholds, the eval suite is that signal. Every change to a prompt, a model, the retrieval or the tools runs the suite in CI, and the release goes ahead only if every signed metric passes. When the provider retires a model, the candidate replacement runs the same suite first. Before switching users, a new version can run in shadow mode, answering real traffic silently next to the old one, with the two answers compared side by side.')}
{viz('fdevalsign')}
{ts('release_gate.ts', GATE_TS, {3: 'The thresholds the sponsor signed, one per metric.', 4: 'Results from the latest suite run.', 11: 'Every metric must reach its own floor.', 18: 'In CI the program exits with this code. A non zero code stops the pipeline.'})}
{cfg('.github/workflows/acceptance.yml', CI_YAML, {3: 'Run on every change.', 5: 'And every day, to catch drift in data and providers.', 12: 'The golden set is a versioned file in the repository.', 14: 'The gate compares results with the signed thresholds and fails the job.', 16: 'Keep the report even when the gate fails.'}, 'yaml')}
{table(['Gate', 'When', 'Passes if'], [
    ['Pull request', 'Any prompt, retrieval, tool or config change', 'Every signed metric at or above its floor'],
    ['Model change', 'A new version or provider', 'Same suite, plus latency and cost limits'],
    ['Shadow mode', 'Before switching users', 'Side by side review shows no new red flags'],
    ['Canary', 'First share of real users', 'Production metrics hold'],
    ['Daily run', 'Every morning', 'No drop from yesterday beyond the agreed margin']])}
{tmpl('milestone sign off email', SIGNOFF_TMPL)}
{see('git', 'gha-concepts', 'GitHub Actions concepts', 'Workflows, jobs, steps and artifacts, taught in full.')}
{see('fde', 'fd-deliver', 'Infrastructure as code, pipelines and safe releases', 'Where the eval gate sits in the release pipeline.')}
{see('fde', 'fd-models', 'Model choice, cost and model change', 'Running the same suite on a candidate model before a retirement date.')}
''', kw=['release gate', 'CI', 'regression suite', 'shadow mode', 'side by side', 'model change', 'sign off email', 'exit code'])

K.lesson('prod', 'After launch: production metrics and feedback to product', f'''
{talk('Passing the driving test does not mean you will never make a mistake on the road. After launch, the suite keeps running, and production adds numbers of its own: how many conversations the AI resolved without a person, deflection, how many it handed on, escalation, what users said in satisfaction surveys, CSAT, and how much people edited the drafts it wrote. Every week, a sample of real traces is reviewed, and new failures become new cases. When a failure is caused by the model or the product rather than the customer\u2019s setup, the cases are the evidence you take to your own product and research teams.')}
{run('prodmetrics')}
{table(['Production metric', 'What it shows', 'Careful'], [
    ['Deflection', 'Share resolved without a person', 'High deflection with angry users is a failure'],
    ['Escalation rate', 'Share handed to a person', 'Some escalations are correct by design'],
    ['CSAT', 'User satisfaction from surveys', 'Few votes, biased to the very happy and the very upset'],
    ['Edit ratio on drafts', 'How much people change what the AI wrote', 'Falling edits can also mean people stopped reading'],
    ['Red flag rate in sampled traces', 'Forbidden behaviour found in real traffic', 'Review a fixed sample every week, not only complaints']])}
{story('Eval data that improved the product', '2025', '<p>At OpenAI, FDEs working with a call centre customer found through evals that the voice model was not yet good enough. The data went back to the research team, the model improved, and the change made the Realtime API better for every customer. Evals at one customer became evidence for the whole product.</p>', 'https://newsletter.pragmaticengineer.com/i/170794709/3-the-fde-role-at-openai')}
{field('living with the suite', [
    ['Real users ask things the set never had', 'Sample traces weekly, label the new kinds, and grow the set'],
    ['The suite passes but users complain', 'The set no longer matches the work. Resample from recent traffic'],
    ['You leave the account next month', 'Hand over the rubric, the set, the runner, the gate and a named owner for each'],
    ['A failure is the product\u2019s, not the customer\u2019s', 'Send the cases, the numbers and the business impact to your product team in a field report']])}
{ladder(
    '<p>Evals are a test with an answer key that the customer agreed before the work started.</p>',
    '<p>Write a rubric, build a golden set with experts, grade by exact match and rubric, and gate releases in CI.</p>',
    '<p>Measure expert agreement with kappa, calibrate judges, report slices with ranges, and use shadow mode for changes.</p>',
    '<p>Run per customer suites across many accounts, link them to production metrics, and turn failures into product and model changes.</p>')}
{see('fde', 'fd-feedback', 'The field-to-product feedback loop', 'Turning eval failures into field reports the product team acts on.')}
''', kw=['production metrics', 'deflection', 'escalation', 'CSAT', 'edit distance', 'trace sampling', 'product feedback', 'handover'])

K.lesson('recap', 'Chapter summary', f'''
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
