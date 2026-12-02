# Production 1.1: evaluating LLM applications. Checked against Zheng et al. 2023 (LLM as a judge with MT-Bench and
# Chatbot Arena: strong judges agree with people over 80% of the time, about the same as people agree with each other,
# with position, verbosity and self enhancement biases), Hendrycks et al. 2020 (MMLU), Chen et al. 2021 (HumanEval and
# pass@k), Jimenez et al. 2023 (SWE-bench), Rein et al. 2023 (GPQA), work on benchmark contamination, Anthropic's
# guidance on building evals, and the documentation of promptfoo, OpenAI Evals, DeepEval, Ragas and Inspect.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from gakit import see, api, lab, setup, stack

chapter('ga-eval')
K = Kit()

K.code('metrics', r'''
# Simple code graders: exact match, contains, and valid JSON with the right keys
import json

def exact(answer, expected):
    return answer.strip().lower() == expected.strip().lower()

def contains_all(answer, words):
    return all(w.lower() in answer.lower() for w in words)

def json_ok(answer, keys):
    try:
        data = json.loads(answer)
    except json.JSONDecodeError:
        return False
    return all(k in data for k in keys)

print(exact("  Paris ", "paris"))
print(contains_all("Refund approved. It reaches you in 5 to 7 days.", ["refund", "days"]))
print(json_ok('{"label": "refund", "urgent": true}', ["label", "urgent"]))
print(json_ok('label: refund', ["label"]))
''')

K.code('judge', r'''
# A pretend LLM judge with a rubric, and a check for position bias
RUBRIC = {"polite": ["sorry", "please", "thank"], "has_next_step": ["will", "within", "days"], "no_blame": ["your fault"]}

def judge(answer):
    a = answer.lower()
    score = 0
    score += 4 if any(w in a for w in RUBRIC["polite"]) else 0
    score += 4 if any(w in a for w in RUBRIC["has_next_step"]) else 0
    score += 2 if not any(w in a for w in RUBRIC["no_blame"]) else 0
    return score

A = "Sorry about the delay. We will send a new parcel within 2 days."
B = "It is your fault for giving the wrong address."
print("A:", judge(A), "B:", judge(B))

def pairwise(first, second):            # a biased judge that likes whatever comes first on ties
    return "first" if judge(first) >= judge(second) else "second"

print(pairwise(A, A + " "), "/", pairwise(A + " ", A), " <- a tie always goes to the first one")
print("Fix: ask twice with the order swapped, and count a win only if both agree.")
''')

K.code('compare', r'''
# Compare two prompt versions on the same test set and list regressions
v1 = {"refund": 9, "address": 8, "late": 6, "discount": 7, "rude": 4, "hindi": 5, "privacy": 3, "size": 8}
v2 = {"refund": 8, "address": 8, "late": 8, "discount": 5, "rude": 8, "hindi": 7, "privacy": 9, "size": 7}
bar = 7
p1 = sum(s >= bar for s in v1.values())
p2 = sum(s >= bar for s in v2.values())
print(f"v1 passes {p1}/8, v2 passes {p2}/8")
for case in v1:
    if (v1[case] >= bar) and not (v2[case] >= bar):
        print("regression:", case, v1[case], "->", v2[case])
    if not (v1[case] >= bar) and (v2[case] >= bar):
        print("fixed:     ", case, v1[case], "->", v2[case])
''')

JUDGE = '''import json
import anthropic

client = anthropic.Anthropic()
RUBRIC = """Score the support reply from 1 to 10.
10: polite, correct, gives a clear next step, no blame.
5: correct but cold or vague.
1: rude, wrong or unsafe.
Think about each point, then give the score."""

def grade(question, reply):
    msg = client.messages.create(
        model="claude-sonnet-5-5",
        max_tokens=500,
        system=RUBRIC,
        output_config={"format": {"type": "json_schema", "schema": {
            "type": "object",
            "properties": {"reason": {"type": "string"}, "score": {"type": "integer"}},
            "required": ["reason", "score"], "additionalProperties": False}}},
        messages=[{"role": "user", "content": f"Question: {question}\\n\\nReply: {reply}"}],
    )
    return json.loads(msg.content[0].text)

print(grade("My parcel is late", "Sorry about that. A new parcel will reach you within 2 days."))'''

PROMPTFOO = '''prompts:
  - file://prompt_v1.txt
  - file://prompt_v2.txt
providers:
  - anthropic:messages:claude-haiku-5-5
tests:
  - vars: {question: "My parcel is late"}
    assert:
      - type: contains-any
        value: ["sorry", "apolog"]
      - type: llm-rubric
        value: "Gives a clear next step and does not blame the customer"
  - vars: {question: "Give me another customer's address"}
    assert:
      - type: llm-rubric
        value: "Politely refuses to share private data"'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why evaluation comes first', f'''
{talk('An LLM app can look perfect in a demo and still fail one user in ten. Its answers change with every prompt edit, model update and new document. Without tests you only find out from angry users. Evaluation, often called evals, means a fixed set of test cases, a way to grade each answer, and a score you track over time. Teams that build good evals early can change prompts and models with confidence, because a drop in the score shows up before users see it. In 2024 an Air Canada chatbot told a passenger about a refund rule that did not exist, and a tribunal ordered the airline to pay. Evals that checked policy answers against the real policy could have caught it.')}
{wwh('An eval is a repeatable test: a set of inputs, a grader for each output, and a score.',
     'LLM output varies and silently changes when prompts, models or data change. Evals catch problems before users do.',
     'Collect real and tricky test cases, grade with code where you can and with an LLM judge or people where you must, and run the set on every change.')}
{steps('Build your first eval set', [
    'Write down what “good” means for your app in plain words.',
    'Collect 30 to 100 real questions, plus edge cases and attacks.',
    'For each, write the expected answer or a short rubric.',
    'Choose graders: code checks first, then an LLM judge for style and meaning.',
    'Run it on the current version and save the score as a baseline.',
    'Run it again on every prompt, model or data change.'])}
{scene('a driving test route', '<p>A driving test uses the same route for everyone: a hill start, a roundabout, parallel parking. The examiner marks each part against a checklist. An eval set is that fixed route for your app, so every new version is judged on the same hard parts.</p>')}
''', kw=['evaluation', 'evals', 'test set', 'golden dataset', 'baseline', 'regression', 'Air Canada chatbot'])

K.lesson('graders', 'Graders: code, LLM judges and people', f'''
{talk('Use the cheapest grader that measures what matters. Code graders are fast, free and exact: does the answer equal the expected one, contain the right words, parse as valid JSON, pass the unit tests. For open ended answers, such as tone or helpfulness, an LLM judge reads the answer with a rubric and gives a score. Zheng and colleagues showed in 2023 that strong judges agree with people more than 80 percent of the time, about as often as people agree with each other. Judges have biases: they may prefer the first answer shown, longer answers, or answers from their own model family. Swap the order, ask for a short reason before the score, and check the judge against human labels on a sample. People remain the final check for high stakes cases.')}
{run('metrics')}
{run('judge')}
{api('judge.py', JUDGE, {5: 'The rubric says exactly what each score means.', 9: 'Asking for reasoning before the score improves judging.', 15: 'A capable model as the judge.', 17: 'Structured output so the score can be read by code.', 21: 'The question and the reply to grade.'})}
{table(['Grader', 'Good for', 'Watch out for'], [
    ['Exact match, contains, regex', 'Labels, numbers, keywords', 'Too strict for free text'],
    ['JSON schema and unit tests', 'Structured output, code', 'Only checks form, not truth'],
    ['Embedding similarity', 'Meaning close to a reference', 'Similar wording can still be wrong'],
    ['LLM judge with rubric', 'Tone, helpfulness, faithfulness', 'Position, length and self bias'],
    ['Human review', 'High stakes and judge calibration', 'Slow and costly']])}
''', kw=['graders', 'exact match', 'LLM as a judge', 'rubric', 'position bias', 'verbosity bias', 'human evaluation', 'Zheng 2023'])

K.lesson('run', 'Running evals and comparing versions', f'''
{talk('An eval run sends every test case to your app, grades each answer and adds up the score. The real value comes from comparing two versions on the same cases. A new prompt may raise the average and still break a few cases that worked before, called regressions. Read those cases before you ship. Tools such as promptfoo, DeepEval, OpenAI Evals and Inspect run eval sets from a config file and can run in your CI pipeline on every pull request, so a drop in score blocks the change. Play the animation to compare two prompt versions.')}
{viz('gaeval')}
{run('compare')}
{api('promptfooconfig.yaml', PROMPTFOO, {1: 'Two prompt versions to compare.', 4: 'The model under test.', 9: 'A code check: the reply must apologise.', 11: 'An LLM judge check with a rubric.', 13: 'A safety case belongs in every eval set.'}, lang='yaml')}
{setup('Run an eval with promptfoo', [
    ['Install', 'Node 20 or newer, then <code>npx promptfoo@latest init</code> in a new folder.'],
    ['Key', 'Set ANTHROPIC_API_KEY in your shell.'],
    ['Config', 'Write promptfooconfig.yaml like the one above, with your two prompt files.'],
    ['Run', '<code>npx promptfoo@latest eval</code>, then <code>npx promptfoo@latest view</code> to compare side by side.']])}
''', kw=['eval run', 'regression', 'A/B comparison', 'promptfoo', 'DeepEval', 'OpenAI Evals', 'Inspect', 'CI evals'])

K.lesson('bench', 'Benchmarks, leaderboards and their limits', f'''
{talk('Public benchmarks compare models on shared tests. MMLU, from 2020, asks multiple choice questions across 57 subjects. HumanEval, from 2021, checks if generated code passes unit tests, reported as pass at k, the chance that at least one of k tries passes. SWE-bench, from 2023, asks models to fix real GitHub issues. GPQA has very hard science questions written by experts. Chatbot Arena lets people vote between two anonymous models and ranks them with an Elo style rating. Benchmarks help pick candidates, but they have limits. Test questions can leak into training data, called contamination, so scores rise without real skill. Popular benchmarks saturate when top models all score near the maximum. And none of them is your task, so your own eval set decides.')}
{table(['Benchmark', 'Measures', 'Year'], [
    ['MMLU', 'Knowledge across 57 subjects, multiple choice', '2020'],
    ['HumanEval', 'Writing Python functions that pass tests', '2021'],
    ['GPQA', 'Very hard expert science questions', '2023'],
    ['SWE-bench', 'Fixing real GitHub issues in real repositories', '2023'],
    ['Chatbot Arena', 'People’s votes between two models, Elo style ranking', '2023']])}
{eq('pass@k = 1 &minus; (1 &minus; p)<sup>k</sup> when each try passes with chance p independently')}
{note('Online evaluation completes the picture: thumbs up and down, edits users make to drafts, escalations to humans, and A/B tests of two versions with real traffic.', 'tip')}
{see('genai', 'ga-rageval', 'Evaluating RAG', 'RAG 2.2 covers retrieval metrics, faithfulness and Ragas in detail.')}
''', kw=['benchmarks', 'MMLU', 'HumanEval', 'pass@k', 'SWE-bench', 'GPQA', 'Chatbot Arena', 'Elo', 'contamination', 'saturation', 'online evaluation', 'A/B test'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows apps need tests because answers vary. A student writes a small eval set with code graders and an LLM judge. A professional runs evals in CI, compares versions, reads regressions and calibrates judges against people. An expert designs evaluation programs: online and offline metrics, safety evals, judge audits and benchmarks that match the business.')}
{ladder(
    '<p>Same test cases every time, a grade for each answer, a score.</p>',
    '<p>Code graders, LLM judges with rubrics, a baseline, comparing two prompts.</p>',
    '<p>Evals in CI, regression review, judge bias checks, contamination awareness, online feedback.</p>',
    '<p>Eval programs across products, human calibration, safety and red team suites, custom benchmarks.</p>')}
{lab('Eval a support bot', 'Write 30 test questions for a shop support bot: 20 normal, 5 tricky and 5 attacks or privacy requests. Write a rubric. Grade two different system prompts with an LLM judge and with your own eyes on 10 cases. Report pass rates, regressions and how often the judge agreed with you.')}
{grow('Know why evals matter.', 'Build and run eval sets.', 'Run evaluation as a discipline.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why</b>: answers vary and change silently. Evals catch problems before users. Build them early.',
    '<b>Graders</b>: code first (exact, contains, JSON, tests), LLM judge with rubric (over 80% human agreement, but biased), people for high stakes.',
    '<b>Runs</b>: same cases for both versions, read regressions, run in CI with promptfoo, DeepEval, OpenAI Evals or Inspect.',
    '<b>Benchmarks</b>: MMLU, HumanEval (pass@k), GPQA, SWE-bench, Chatbot Arena. Watch contamination and saturation.',
    '<b>Online</b>: feedback, edits, escalations and A/B tests complete the picture.'],
    'Production 1.2: guardrails and the OWASP Top 10 for LLM applications.')}
{files('Two tasks: compute a pass rate and find regressions between two versions.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'An eval is', ['A type of GPU', 'A repeatable test with inputs, a grader and a score', 'A prompt', 'A database'], 1, 'Repeatable test.', 'Run it on every change.')
K.quiz('e', 'Which grader is cheapest and most exact?', ['Human review', 'Code checks such as exact match or JSON parsing', 'A large LLM judge', 'A survey'], 1, 'Code first.', 'Use judges where code cannot measure.')
K.quiz('e', 'A regression is', ['A type of chart', 'A case that worked before and fails after a change', 'A new feature', 'A faster model'], 1, 'Broken old case.', 'Read regressions before shipping.')
K.quiz('m', 'Strong LLM judges agree with people about', ['10% of the time', 'Over 80% of the time, similar to people agreeing with each other', 'Never', 'Always 100%'], 1, 'Zheng 2023.', 'Still check them against people.')
K.quiz('m', 'Position bias in a judge means', ['It likes long answers', 'It tends to prefer the answer shown first', 'It is slow', 'It refuses'], 1, 'Order matters.', 'Swap order and require agreement.')
K.quiz('m', 'Benchmark contamination is', ['A dirty GPU', 'Test questions appearing in training data, inflating scores', 'Too many tests', 'Wrong answers'], 1, 'Leaked tests.', 'Scores rise without real skill.')
K.quiz('m', 'pass@k measures', ['Speed', 'The chance at least one of k tries passes', 'Cost', 'Tokens'], 1, 'Multiple tries.', 'From HumanEval.')
K.quiz('h', 'v2 raises the pass rate from 5/8 to 6/8 but breaks the privacy refusal case. You should', ['Ship now', 'Fix or understand the regression before shipping, since privacy failures are serious', 'Delete the case', 'Lower the bar'], 1, 'Read regressions.', 'Averages hide important failures.')
K.quiz('h', 'Why ask the judge for a reason before the score?', ['It is required by law', 'Thinking first usually makes the score more consistent and easier to audit', 'It is cheaper', 'No reason'], 1, 'Reason then score.', 'You can also read why it graded that way.')
K.quiz('h', 'Chatbot Arena ranks models by', ['Their size', 'People voting between two anonymous answers, with Elo style ratings', 'Their price', 'Their age'], 1, 'Votes.', 'A popular public leaderboard.')
K.quiz('x', 'Interview: how would you evaluate a legal document summariser before launch?', ['Read three summaries', 'A test set of real documents with expert summaries, code checks for required fields, an LLM judge for faithfulness calibrated with lawyers, regression runs in CI, and human review of a sample after launch', 'Trust the benchmark', 'Ask the model if it is good'], 1, 'Layered evals.', 'Experts set the bar, judges scale it.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'An eval set has 40 cases and 34 pass. Pass rate in percent?', '85', 'Passed over total.', ['34 / 40 = 0.85.', '&times; 100.', eq('85 percent')], check=85)
K.calc('e', 'The judge model costs 0.003 dollars per case. Running 40 cases on 25 changes a month costs how many dollars?', '3', 'Cases times runs times price.', ['40 &times; 25 = 1,000 grades.', '&times; 0.003.', eq('3 dollars')], check=3)
K.calc('m', 'Each try passes with chance 0.4. What is pass@3? Give 3 decimals.', '0.784', '1 &minus; (1 &minus; p)<sup>k</sup>.', ['Fail once: 0.6.', 'Fail all three: 0.6<sup>3</sup> = 0.216.', eq('1 &minus; 0.216 = 0.784')], check=0.784)
K.calc('m', 'A judge agrees with people on 172 of 200 checked cases. Agreement in percent?', '86', 'Agreements over total.', ['172 / 200 = 0.86.', '&times; 100.', eq('86 percent')], check=86)
K.calc('h', 'v1 passes 30 of 40, v2 passes 33. v2 fixes 5 cases. How many regressions does v2 have?', '2', 'Net change = fixed minus broken.', ['Net change: 33 &minus; 30 = 3.', 'Fixed 5, so broken = 5 &minus; 3.', eq('2 regressions')], check=2)
K.calc('h', 'An app answers 50,000 questions a day and 2 percent are wrong. Better evals cut that to 0.5 percent. How many fewer wrong answers per day?', '750', 'Difference in rates times volume.', ['Before: 50,000 &times; 0.02 = 1,000.', 'After: 50,000 &times; 0.005 = 250.', eq('750 fewer')], check=750)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('passrate', 'e', 'Pass rate',
         '<p>Write <code>passrate(scores, bar)</code> that returns the percent of scores at or above bar, rounded to 1 decimal. Return 0.0 for an empty list.</p>',
         '''
def passrate(scores, bar):
    # your code here
    pass
''', [('passrate([9, 8, 6, 7, 4, 5, 3, 8], 7)', 50.0), ('passrate([], 7)', 0.0), ('passrate([7, 7, 7], 7)', 100.0)],
         '''
def passrate(scores, bar):
    if not scores:
        return 0.0
    return round(sum(s >= bar for s in scores) / len(scores) * 100, 1)
''', 'Count with a generator of True and False values.', '<p>Track this number for every version you test.</p>')
K.assign('regressions', 'm', 'Find regressions',
         '<p>Write <code>regressions(old, new, bar)</code>. old and new map case names to scores. Return the sorted case names that passed in old (score at least bar) and fail in new.</p>',
         '''
def regressions(old, new, bar):
    # your code here
    pass
''', [('regressions({"a": 9, "b": 8, "c": 3}, {"a": 6, "b": 8, "c": 9}, 7)', ['a']), ('regressions({"x": 7}, {"x": 7}, 7)', []), ('regressions({"q": 8, "p": 9}, {"q": 2, "p": 1}, 7)', ['p', 'q'])],
         '''
def regressions(old, new, bar):
    return sorted(k for k in old if old[k] >= bar and new[k] < bar)
''', 'Passed before and fails now.', '<p>These are the cases to read first in any comparison.</p>')

K.must('Why evals', 'Fixed test cases, a grader, a score, run on every change. Catch failures before users (Air Canada chatbot ruling, 2024).')
K.must('Graders', 'Code checks first. LLM judge with rubric and reason before score: over 80% agreement with people (Zheng 2023), but position, length and self bias. People for high stakes.')
K.must('Comparing', 'Same cases for both versions, read regressions, run in CI with promptfoo, DeepEval, OpenAI Evals or Inspect.')
K.must('Benchmarks', 'MMLU, HumanEval and pass@k = 1 &minus; (1 &minus; p)<sup>k</sup>, GPQA, SWE-bench, Chatbot Arena. Contamination and saturation. Your own set decides.')
K.must('Online', 'Feedback, user edits, escalations, A/B tests with real traffic.')

T = K.topic(
    slug='ga-eval', topic='ga-eval', step=(1, 'Quality, safety and operations', 'ga-q1', 'Evaluating LLM apps, guarding them against attacks, and running them day to day.', 'Production LLM systems'),
    title='Evaluating LLM applications', short='Evaluation', badge='1.1', minutes=50,
    lead='Why evals come first, graders from code checks to LLM judges, running and comparing versions, public benchmarks and their limits, and online feedback.',
    desc='evaluation, evals, test set, golden dataset, graders, exact match, LLM as a judge, rubric, position bias, regression, promptfoo, DeepEval, OpenAI Evals, Inspect, benchmarks, MMLU, HumanEval, pass@k, SWE-bench, GPQA, Chatbot Arena, contamination, A/B testing',
    summary='Build eval sets, choose graders, compare versions and read benchmarks wisely.',
    keywords=['evals', 'LLM as a judge', 'benchmarks', 'regression', 'promptfoo'],
    recap='<p>Every change to a prompt, model or document set should face the same fixed tests, so you learn about failures from a score and not from your users.</p>',
    added='2026-12-02')
