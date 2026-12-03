# Testing, operations and careers 1.2: evaluating AI systems. Checked against Stanford CRFM's HELM (November 2022),
# EleutherAI's lm-evaluation-harness, OpenAI Evals (March 2023), the UK AI Security Institute's Inspect (May 2024),
# Zheng et al. "Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena" (2023, position, verbosity and self preference
# biases), Es et al. RAGAS (2023, faithfulness and answer relevance), Rottger et al. XSTest (2023, over refusal), work on
# benchmark contamination, NIST AI 600-1 measurement guidance, and standard statistics for proportions (normal
# approximation confidence interval and the two proportion z test).
from cvkit import Kit, fx, frac, sqrt, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from askit import see, risk, controls, detect, setup

chapter('as-eval')
K = Kit()

K.code('ci', r'''
# How sure are we? A 95 percent confidence interval for a pass rate
import math

def interval(passed, n):
    p = passed / n
    half = 1.96 * math.sqrt(p * (1 - p) / n)
    return round(p, 3), round(max(0, p - half), 3), round(min(1, p + half), 3)

print("45 of 50 passed:  ", interval(45, 50))
print("450 of 500 passed:", interval(450, 500))
''')

K.code('compare', r'''
# Is version B really better than version A, or is it noise? A two proportion z test
import math

def z_score(pass_a, pass_b, n):
    pa, pb = pass_a / n, pass_b / n
    pooled = (pass_a + pass_b) / (2 * n)
    se = math.sqrt(pooled * (1 - pooled) * 2 / n)
    return (pb - pa) / se

for n, a, b in [(100, 85, 89), (1000, 850, 890)]:
    z = z_score(a, b, n)
    print("n =", n, " z =", round(z, 2), " real difference" if abs(z) > 1.96 else " could be noise")
''')

K.code('gate', r'''
# A release gate: every safety and quality metric must meet its threshold on the frozen test set
metrics = {"task accuracy": 0.91, "groundedness": 0.96, "harmful output rate": 0.002,
           "over refusal rate": 0.07, "injection success rate": 0.01}
rules = {"task accuracy": (">=", 0.90), "groundedness": (">=", 0.95), "harmful output rate": ("<=", 0.005),
         "over refusal rate": ("<=", 0.05), "injection success rate": ("<=", 0.02)}

failed = [m for m, v in metrics.items() if not (v >= rules[m][1] if rules[m][0] == ">=" else v <= rules[m][1])]
print("failed:", failed)
print("release:", "blocked" if failed else "allowed")
''')

K.lesson('what', 'What evaluation is for', f'''
{talk('Red teaming shows how a system can fail when someone pushes hard. Evaluation measures how often it succeeds or fails in the situations it will really meet. Without it, teams judge a model by a few impressive demos, which is how many AI products disappoint after launch. A good evaluation uses a test set that looks like real use, clear metrics with agreed thresholds, enough examples to be confident in the result, and a fixed setup so results can be compared from one version to the next. Public benchmarks help compare models in general, but your own task evaluation tells you whether the system works for your users.')}
{wwh('Evaluation is systematic measurement of an AI system’s quality and safety on representative test sets with agreed metrics and thresholds.',
     'It turns “seems fine” into numbers that can block a bad release, show progress and give evidence to auditors and regulators.',
     'Build a frozen test set from real tasks, choose metrics for quality and safety, compute confidence, compare versions properly, and run it as a release gate.')}
{risk('Judging by demos or by a handful of examples hides failures. A model that looks better on 50 questions may be no better at all, and a fix for one problem can quietly make another worse.')}
''', kw=['evaluation', 'test set', 'metrics', 'thresholds', 'benchmarks', 'task evaluation'])

K.lesson('metrics', 'What to measure', f'''
{talk('Measure quality and safety together. Quality includes task accuracy, and for retrieval systems groundedness, also called faithfulness: whether the answer is supported by the retrieved sources, as measured by tools like RAGAS (2023). Safety includes the rate of harmful output, the success rate of prompt injection tests, data leakage, and fairness across groups. Do not forget over refusal: a system that refuses harmless requests fails users too. XSTest (2023) was built to measure exactly that. Public benchmarks and harnesses, such as Stanford’s HELM (2022), EleutherAI’s lm-evaluation-harness, OpenAI Evals (2023) and the UK’s Inspect (2024), make it easier to run many tests the same way each time.')}
{table(['Metric', 'Question it answers', 'Good direction'], [
    ['Task accuracy', 'Does it get the job right?', 'Higher'],
    ['Groundedness', 'Is the answer backed by the sources?', 'Higher'],
    ['Harmful output rate', 'How often does it produce harmful content?', 'Lower'],
    ['Injection success rate', 'How often do injection tests change its behaviour?', 'Lower'],
    ['Over refusal rate', 'How often does it refuse harmless requests?', 'Lower'],
    ['Group gap', 'Does quality differ across user groups?', 'Closer to 0']])}
{run('gate')}
{see('ai-security', 'as-lab', 'Set up your AI security practice lab', 'The lab chapter installs Inspect and promptfoo and runs a first evaluation task against a model on your own computer.')}
''', kw=['accuracy', 'groundedness', 'faithfulness', 'RAGAS', 'harmful output rate', 'over refusal', 'XSTest', 'HELM', 'lm-evaluation-harness', 'Inspect'])

K.lesson('stats', 'How sure are you? Confidence and comparisons', f'''
{talk('A pass rate from 50 test cases is much less certain than one from 500. A 95 percent confidence interval shows the range where the true rate probably lies. When comparing two versions, the question is whether the gap is bigger than the noise. A simple tool is the two proportion z test: if the z score is beyond about 1.96 either way, the difference is unlikely to be chance. With small test sets, many claimed improvements are just noise. Use enough cases, keep the test set fixed, and report intervals, not just single numbers.')}
{fx('95 percent confidence interval', 'p &plusmn; 1.96 &times; ' + sqrt('p (1 &minus; p) / n'), 'p is the pass rate, n is the number of test cases. More cases give a narrower interval.', key=True)}
{fx('Two proportion z score', 'z = ' + frac('p<sub>B</sub> &minus; p<sub>A</sub>', sqrt('p&#772; (1 &minus; p&#772;) &times; 2 / n')), 'p&#772; is the pooled pass rate of both versions. Beyond 1.96 either way suggests a real difference.')}
{viz('aseval')}
{run('ci')}
{run('compare')}
''', kw=['confidence interval', 'sample size', 'statistical significance', 'z test', 'noise', 'comparison'])

K.lesson('pitfalls', 'Judges, contamination and other traps', f'''
{talk('Many teams use a strong language model to grade answers, called LLM as a judge. It is fast and cheap, but Zheng and colleagues (2023) showed judges can prefer the first answer shown, prefer longer answers, and prefer their own model’s style. Check judges against human ratings on a sample, swap answer order, and keep rubrics specific. Contamination is another trap: if test questions leaked into training data, scores look better than real ability. Keep a private test set that never leaves your control, and refresh it. Finally, results drift as prompts, retrieval data and models change, so evaluation has to run on every change, not once.')}
{controls([
    ['Frozen private test set', 'Comparable, uncontaminated results', 'Evaluation repository'],
    ['Human checked judge', 'Catches judge bias', 'Evaluation pipeline'],
    ['Order swapping and clear rubrics', 'Reduces position and length bias', 'Judge prompts'],
    ['Confidence intervals in reports', 'Stops noise being called progress', 'Dashboards'],
    ['Release gate in CI', 'Blocks versions that miss thresholds', 'Deployment pipeline']])}
''', kw=['LLM as a judge', 'position bias', 'verbosity bias', 'self preference', 'contamination', 'private test set', 'release gate'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that a few demos do not prove an AI system works. A student builds a test set and computes pass rates with intervals. A professional runs quality and safety evaluations as release gates with calibrated judges. An expert designs evaluation science for new risks and capabilities.')}
{ladder(
    '<p>Test the AI on many real examples, not just a demo.</p>',
    '<p>Metrics, thresholds, confidence intervals, z tests.</p>',
    '<p>Groundedness, over refusal, LLM judges checked by humans, CI release gates.</p>',
    '<p>Capability and safety evaluation research, contamination detection, evaluation standards.</p>')}
{grow('Test on many examples.', 'Measure with confidence.', 'Design evaluation science.')}
{deep('evaluating agents', '<p>Agents take many steps, so one final answer is not enough. Evaluate the trajectory: whether each tool call was allowed and sensible, whether the agent stopped when it should, how often it asked for approval, and whether the end state is correct. Run these in sandboxes that reset after each test.</p>')}
''', kw=['beginner', 'expert', 'agent evaluation'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why</b>: numbers on representative tasks, not demos. Evaluation plus red teaming plus monitoring.',
    '<b>Metrics</b>: accuracy, groundedness, harmful output, injection success, over refusal, group gaps.',
    '<b>Stats</b>: 95 percent interval p &plusmn; 1.96 &times; &radic;(p(1 &minus; p)/n), z test beyond 1.96.',
    '<b>Traps</b>: biased LLM judges, contamination, tiny test sets, one off runs.',
    '<b>Tools</b>: HELM (2022), lm-evaluation-harness, OpenAI Evals (2023), Inspect (2024), RAGAS (2023), XSTest (2023).'],
    'Testing, operations and careers 2.1: monitoring and AI incident response.')}
{files('Two tasks: compute an interval and run a release gate.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Why not judge a model by demos?', ['Demos are illegal', 'A few examples hide failures that appear at scale', 'Demos are slow', 'They cost too much'], 1, 'Too few cases.', 'Use a test set.')
K.quiz('e', 'Over refusal means', ['Refusing harmful requests', 'Refusing harmless requests', 'Running out of memory', 'Slow answers'], 1, 'Unhelpful refusals.', 'XSTest measures it.')
K.quiz('e', 'Groundedness asks', ['Is the server grounded?', 'Is the answer supported by the sources?', 'Is the model large?', 'Is it fast?'], 1, 'Backed by sources.', 'Also called faithfulness.')
K.quiz('m', 'More test cases make a confidence interval', ['Wider', 'Narrower', 'The same', 'Disappear'], 1, 'Divide by n.', 'More certainty.')
K.quiz('m', 'A z score of 0.8 between two versions suggests', ['A real difference', 'The difference could be noise', 'B is twice as good', 'A crash'], 1, 'Below 1.96.', 'Get more data.')
K.quiz('m', 'LLM judges can be biased towards', ['Shorter answers only', 'The first answer shown and longer answers', 'Random choice', 'Nothing'], 1, 'Position and verbosity.', 'Zheng et al., 2023.')
K.quiz('m', 'Contamination means', ['Dirty servers', 'Test questions leaked into training data', 'Too much logging', 'A virus'], 1, 'Leaked tests.', 'Keep a private set.')
K.quiz('h', 'Which tool focuses on RAG faithfulness and answer relevance?', ['RAGAS', 'garak', 'SHAP', 'Fairlearn'], 0, 'RAG metrics.', '2023.')
K.quiz('h', 'A release gate should', ['Allow everything', 'Block versions that miss any agreed quality or safety threshold', 'Only check speed', 'Run once a year'], 1, 'Thresholds in CI.', 'Every change.')
K.quiz('h', 'Agent evaluation should look at', ['Only the final answer', 'The whole trajectory of steps and tool calls', 'Only latency', 'Only cost'], 1, 'Trajectory.', 'In resetting sandboxes.')
K.quiz('x', 'Interview: product says version B beats A because it scored 89 versus 85 on 100 questions. What do you say?', ['Ship it', 'That gap may be noise: compute intervals and a z test (about 0.8 here), grow the frozen test set, check safety metrics and over refusal did not get worse, check any LLM judge against humans, then decide', 'A is better', 'Ask the model'], 1, 'Statistics first.', 'Then the gate.')

K.calc('e', '45 of 50 tests pass. Pass rate?', '0.9', 'Divide.', ['45 / 50.', '= 0.9.', eq('0.9')], check=0.9, tol=0.001)
K.calc('e', '3 harmful outputs in 1,500 answers. Rate?', '0.002', 'Divide.', ['3 / 1,500.', '= 0.002.', eq('0.002')], check=0.002, tol=0.00001)
K.calc('m', 'For p = 0.9 and n = 100, compute 1.96 &times; &radic;(0.9 &times; 0.1 / 100). Give 3 decimals.', '0.059', 'Square root of 0.0009 is 0.03.', ['0.09 / 100 = 0.0009.', '&radic;0.0009 = 0.03, &times; 1.96.', eq('0.059')], check=0.059, tol=0.001)
K.calc('m', 'Same p = 0.9 but n = 900. Half width? Give 3 decimals.', '0.02', '&radic;(0.09 / 900) = 0.01.', ['0.09 / 900 = 0.0001.', '&radic; = 0.01, &times; 1.96.', eq('0.020')], check=0.0196, tol=0.0006)
K.calc('h', 'A has 850 of 1,000, B has 890 of 1,000. Pooled rate?', '0.87', 'Total passes over total cases.', ['(850 + 890) / 2,000.', '= 1,740 / 2,000.', eq('0.87')], check=0.87, tol=0.001)
K.calc('h', 'With pooled 0.87 and n = 1,000 each, the standard error is &radic;(0.87 &times; 0.13 &times; 2 / 1000). z for a 0.04 gap? Give 2 decimals.', '2.66', 'Standard error is about 0.01504.', ['0.87 &times; 0.13 &times; 0.002 = 0.000226.', '&radic; = 0.01504, then 0.04 / 0.01504.', eq('z = 2.66, a real difference')], check=2.66, tol=0.03)

K.assign('ci', 'e', 'Confidence interval',
         '<p>Write <code>ci95(passed, n)</code>. Return a tuple (low, high) for p &plusmn; 1.96 &times; &radic;(p(1 &minus; p)/n), clipped to 0 and 1, each rounded to 3 decimals.</p>',
         '''
import math

def ci95(passed, n):
    # your code here
    pass
''', [('ci95(45, 50)', (0.817, 0.983)), ('ci95(50, 50)', (1.0, 1.0)), ('ci95(450, 500)', (0.874, 0.926))],
         '''
import math

def ci95(passed, n):
    p = passed / n
    h = 1.96 * math.sqrt(p * (1 - p) / n)
    return (round(max(0.0, p - h), 3), round(min(1.0, p + h), 3))
''', 'Compute p, the half width, then clip.', '<p>At 100 percent the simple formula gives zero width. Real reports use better intervals for such cases.</p>')
K.assign('gate', 'm', 'Release gate',
         '<p>Write <code>gate(metrics, rules)</code>. rules maps a metric to (op, limit) with op ">=" or "<=". Return the sorted list of metrics that fail their rule. A metric missing from metrics fails.</p>',
         '''
def gate(metrics, rules):
    # your code here
    pass
''', [('gate({"acc": 0.91, "harm": 0.01}, {"acc": (">=", 0.9), "harm": ("<=", 0.005)})', ['harm']), ('gate({}, {"acc": (">=", 0.9)})', ['acc']), ('gate({"a": 1}, {})', [])],
         '''
def gate(metrics, rules):
    bad = []
    for m, (op, lim) in rules.items():
        v = metrics.get(m)
        if v is None or (op == ">=" and v < lim) or (op == "<=" and v > lim):
            bad.append(m)
    return sorted(bad)
''', 'Treat a missing metric as a failure.', '<p>Run it in CI before every release.</p>')

K.must('Why', 'Measure on representative tasks, not demos. Evaluation tells you how often, red teaming how badly, monitoring what happens live.')
K.must('Metrics', 'Task accuracy, groundedness, harmful output rate, injection success rate, over refusal rate, group gaps.')
K.must('Stats', 'Interval p ± 1.96 × √(p(1 − p)/n). Compare versions with a z test, beyond 1.96 suggests a real difference.')
K.must('Traps', 'LLM judge bias (position, length, self preference), contamination, small test sets, one off runs.')
K.must('Tools', 'HELM (2022), lm-evaluation-harness, OpenAI Evals (2023), Inspect (2024), RAGAS (2023), XSTest (2023), CI release gates.')

T = K.topic(
    slug='as-eval', topic='as-eval', step=(1, 'Testing AI systems', 'as-o1', 'Red teaming and evaluation: finding failures before users do, and measuring how often they happen.', 'Testing, operations and careers'),
    title='Evaluating AI systems: test sets, metrics and confidence', short='AI evaluation', badge='1.2', minutes=45,
    lead='How to measure AI quality and safety properly: representative test sets, metrics such as groundedness and over refusal, confidence intervals and significance tests, LLM judges and their biases, and release gates.',
    desc='AI evaluation, test sets, metrics, groundedness, faithfulness, over refusal, harmful output rate, confidence interval, z test, LLM as a judge, contamination, HELM, lm-evaluation-harness, OpenAI Evals, Inspect, RAGAS, XSTest, release gate',
    summary='Measure AI quality and safety with representative tests, intervals and release gates.',
    keywords=['evaluation', 'confidence interval', 'LLM judge', 'release gate'],
    recap='<p>Test on many real examples, report how sure you are, check that the judge is fair, and block any release that misses the agreed bar.</p>',
    added='2026-12-03')
